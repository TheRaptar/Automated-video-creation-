#!/usr/bin/env python3
"""
Build split/bonus-adjusted daily equity prices from NSE's own files, including stocks that later stopped trading.
Not adjusted: dividends, rights issues, demergers, mergers. Nothing here is used by any strategy yet.
Output: data_history/ (yearly prices, corporate actions) and reports/history_build.md.
"""
from __future__ import annotations

import argparse
import io
import re
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from algo.official_names import BASE, parse_symbol_changes
from run_history_probe import HOSTS, UA

KEEP = ["SYMBOL", "SERIES", "OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY", "TOTTRDVAL"]
NUM = r"(\d+(?:\.\d+)?)"
BONUS = re.compile(r"bonus[^0-9]*(\d+)\s*:\s*(\d+)", re.I)
SPLIT = re.compile(rf"(?:split|sub-?division|splt|spl)\D*?(?:rs\.?|re\.?)?\s*{NUM}\D*?to\D*?(?:rs\.?|re\.?)?\s*{NUM}", re.I)


def adjustment_factor(purpose: str):
    """Multiplier for prices BEFORE the ex-date, or None if the text holds no readable split or bonus."""
    f, found = 1.0, False
    m = BONUS.search(purpose)
    if m and int(m[1]) > 0 and int(m[2]) > 0:
        f, found = f * int(m[2]) / (int(m[1]) + int(m[2])), True
    m = SPLIT.search(purpose)
    if m and 0 < float(m[2]) < float(m[1]):
        f, found = f * float(m[2]) / float(m[1]), True
    return f if found else None


def fetch_day(day: pd.Timestamp):
    mon = day.strftime("%b").upper()
    path = f"/content/historical/EQUITIES/{day.year}/{mon}/cm{day.day:02d}{mon}{day.year}bhav.csv.zip"
    status = "missing"
    for host in HOSTS:
        for attempt in range(3):
            try:
                r = requests.get(host + path, headers=UA, timeout=30)
                if r.status_code == 404:
                    break
                r.raise_for_status()
                z = zipfile.ZipFile(io.BytesIO(r.content))
                df = pd.read_csv(z.open(z.namelist()[0]))
                df.columns = [c.strip().upper() for c in df.columns]
                df = df[df["SERIES"].astype(str).str.strip().isin(["EQ", "BE"])][KEEP].assign(date=day)
                return day, df, "ok"
            except Exception:
                status = "error"
                time.sleep(2 * (attempt + 1))
    return day, None, status


def apply_renames(df: pd.DataFrame, changes: list) -> pd.DataFrame:
    """Give history the symbol used after each rename, applying renames in date order."""
    for d, old, new, _ in changes:
        df.loc[(df["SYMBOL"] == old) & (df["date"] < d), "SYMBOL"] = new
    return df


def fetch_actions(first: int, last: int) -> tuple:
    s, rows, failed = requests.Session(), [], []
    s.get("https://www.nseindia.com/companies-listing/corporate-filings-actions", headers=UA, timeout=30)
    for y in range(first, last + 1):
        try:
            r = s.get("https://www.nseindia.com/api/corporates-corporateActions", headers=UA, timeout=60,
                      params={"index": "equities", "from_date": f"01-01-{y}", "to_date": f"31-12-{y}"})
            r.raise_for_status()
            rows += r.json()
        except Exception:
            failed.append(y)
    return pd.DataFrame(rows), failed


def events_from_actions(actions: pd.DataFrame) -> tuple:
    """(events[SYMBOL, date, factor, purpose], rows that mention a split or bonus but could not be read)."""
    if actions.empty:
        return pd.DataFrame(columns=["SYMBOL", "date", "factor", "purpose"]), 0
    text = actions["subject" if "subject" in actions else "purpose"].fillna("").astype(str)
    ev = pd.DataFrame({"SYMBOL": actions["symbol"], "date": pd.to_datetime(actions["exDate"], format="%d-%b-%Y", errors="coerce"),
                       "factor": text.map(adjustment_factor), "purpose": text})
    wanted = text.str.contains(r"bonus|split|sub-?division|splt", case=False, regex=True)
    unread = int((wanted & (ev["factor"].isna() | ev["date"].isna())).sum())
    return ev.dropna(subset=["factor", "date"]).drop_duplicates(["SYMBOL", "date", "factor"]), unread


def adjust(prices: pd.DataFrame, events: pd.DataFrame) -> tuple:
    """Apply factors to earlier rows, and check each against the raw price gap on its ex-date."""
    prices = prices.sort_values(["SYMBOL", "date"]).reset_index(drop=True)
    mult = np.ones(len(prices))
    where = prices.groupby("SYMBOL").indices
    close, dates = prices["CLOSE"].to_numpy(float), prices["date"].to_numpy()
    checks = []
    for e in events.itertuples():
        idx = where.get(e.SYMBOL)
        if idx is None:
            continue
        k = int(np.searchsorted(dates[idx], np.datetime64(e.date)))
        if k == 0 or k >= len(idx):
            continue
        gap = close[idx[k]] / close[idx[k - 1]]
        ok = abs(np.log(gap / e.factor)) < abs(np.log(gap))          # the raw jump is nearer the factor than "no change"
        checks.append((e.SYMBOL, e.date.date(), round(e.factor, 4), round(float(gap), 4), bool(ok), e.purpose))
        if ok:
            mult[idx[:k]] *= e.factor
    for c in ("OPEN", "HIGH", "LOW", "CLOSE"):
        prices[c] = (prices[c] * mult).round(4)
    prices["TOTTRDQTY"] = prices["TOTTRDQTY"] / mult
    return prices, pd.DataFrame(checks, columns=["symbol", "ex_date", "factor", "raw_gap", "applied", "purpose"])


CLEAN = sorted({round(1 / n, 4) for n in (2, 3, 4, 5, 6, 8, 10, 20, 25, 50, 100)} |
               {round(k / (k + m), 4) for k in range(1, 6) for m in range(1, 6)})        # splits 1/n and bonuses k:m -> m/(k+m)


def detect_splits(prices: pd.DataFrame, window: int = 10, max_factor: float = 0.5) -> pd.DataFrame:
    """
    Splits/bonuses seen in prices alone: a one-day drop to a clean ratio, a level shift in the 10-day medians to the same ratio,
    and share volume rising by the opposite amount. A crash does not match all three, so it is left alone.
    Only factors up to `max_factor` (a halving or more): the first check against Yahoo showed milder "splits" (ratios of 0.6 to 0.9)
    were mostly ordinary market falls, with 7% confirmed.
    """
    out = []
    p = prices.sort_values(["SYMBOL", "date"])
    for sym, g in p.groupby("SYMBOL", sort=False):
        c, q, d = g["CLOSE"].to_numpy(float), g["TOTTRDQTY"].to_numpy(float), g["date"].to_numpy("datetime64[D]")
        if len(g) < 2 * window + 1:
            continue
        r = c[1:] / np.where(c[:-1] > 0, c[:-1], np.nan)
        for k in np.flatnonzero((r < max_factor * 1.08) & ((d[1:] - d[:-1]).astype(int) <= 7)) + 1:
            if k < window or k + window > len(g):
                continue
            f = min((x for x in CLEAN if x <= max_factor), key=lambda x: abs(np.log(r[k - 1] / x)))
            mc0, mc1 = np.median(c[k - window:k]), np.median(c[k:k + window])
            mq0, mq1 = np.median(q[k - window:k]), np.median(q[k:k + window])
            if mq0 > 0 and abs(r[k - 1] / f - 1) < 0.08 and abs(mc1 / mc0 / f - 1) < 0.12 and 0.5 < (mq1 / mq0) * f < 2.0:
                out.append((sym, pd.Timestamp(d[k]), f, "detected from prices"))
    return pd.DataFrame(out, columns=["SYMBOL", "date", "factor", "purpose"])


def merge_events(api: pd.DataFrame, found: pd.DataFrame, days: int = 3) -> tuple:
    """API events first; a price-detected event is added only when no API event of that symbol lies within `days`."""
    if api.empty or found.empty:
        return pd.concat([api, found], ignore_index=True), 0
    near = {s: g["date"].to_numpy("datetime64[D]") for s, g in api.groupby("SYMBOL")}
    keep = [not (r.SYMBOL in near and np.abs(near[r.SYMBOL] - np.datetime64(r.date, "D")).astype(int).min() <= days) for r in found.itertuples()]
    return pd.concat([api, found[keep]], ignore_index=True), int(sum(keep))


def diagnostics(prices: pd.DataFrame, actions: pd.DataFrame, events: pd.DataFrame, checks: pd.DataFrame) -> list:
    """Why events are missing and what the large moves left in the data are."""
    md = ["", "## Diagnostics"]
    if not actions.empty:
        col = "subject" if "subject" in actions else "purpose"
        text = actions[col].fillna("").astype(str)
        hint = text.str.contains(r"bon|spl|sub.?div|face|fv\b|f\.v", case=False, regex=True)
        missed = text[hint & text.map(adjustment_factor).isna()]
        year = pd.to_datetime(actions["exDate"], format="%d-%b-%Y", errors="coerce").dt.year
        md += ["", f"Record fields: {list(actions.columns)}", f"Records by year: {year.value_counts().sort_index().to_dict()}",
               f"Events read by year: {events['date'].dt.year.value_counts().sort_index().to_dict() if len(events) else {}}",
               "", f"Possible splits/bonuses NOT read: {len(missed)}. Most common wordings:"]
        md += [f"- {n} x {t!r}" for t, n in missed.str.replace(r"\d+", "#", regex=True).value_counts().head(25).items()]
    g = prices.sort_values(["SYMBOL", "date"]).copy()
    by = g.groupby("SYMBOL")
    g["move"], g["gap_days"], g["prev"] = by["CLOSE"].pct_change(), by["date"].diff().dt.days, by["CLOSE"].shift()
    big = g[g["move"].abs() > 0.4]
    pause, penny = big["gap_days"] > 30, big["prev"] < 10
    rest = big[~pause & ~penny]
    Path("data_history").mkdir(exist_ok=True)
    rest.assign(prev_close=rest["prev"]).drop(columns=["prev"]).to_csv(Path("data_history") / "unexplained_drops.csv", index=False)
    md += ["", f"Moves above 40%: {len(big)}. After a break of over 30 days: {int(pause.sum())}; other, previous price under Rs 10: "
           f"{int((penny & ~pause).sum())}; the rest: {len(rest)} (down {int((rest['move'] < 0).sum())}, up {int((rest['move'] > 0).sum())}).",
           "", "Most traded of the rest (symbol, date, previous close, close, series):"]
    md += [f"- {r.SYMBOL} {r.date.date()} {r.prev:.2f} -> {r.CLOSE:.2f} {r.SERIES}" for r in rest.nlargest(20, "TOTTRDVAL").itertuples()]
    md += ["", "Events not confirmed by price:"]
    md += [f"- {r.symbol} {r.ex_date} factor {r.factor} raw gap {r.raw_gap} {r.purpose!r}" for r in checks[~checks["applied"]].itertuples()]
    return md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", type=int, default=1996)
    ap.add_argument("--last", type=int, default=2014)
    ap.add_argument("--use-detected", action="store_true", help="also apply price-detected splits (only 43% confirmed by Yahoo; off by default)")
    a = ap.parse_args()
    out = Path("data_history")
    out.mkdir(exist_ok=True)
    days = pd.bdate_range(f"{a.first}-01-01", f"{a.last}-12-31")
    with ThreadPoolExecutor(6) as pool:
        got = list(pool.map(fetch_day, days))
    frames = [f for _, f, s in got if s == "ok"]
    md = ["# Pre-2015 price build", "", "| year | days downloaded | not found (holiday or gap) | errors |", "|---|---|---|---|"]
    for y in range(a.first, a.last + 1):
        n = [s for d, _, s in got if d.year == y]
        md.append(f"| {y} | {n.count('ok')} | {n.count('missing')} | {n.count('error')} |")
    if not frames:
        md.append("\n**No price files could be downloaded.**")
    else:
        prices = pd.concat(frames, ignore_index=True)
        prices["SYMBOL"] = prices["SYMBOL"].astype(str).str.strip()
        r = requests.get(BASE + "symbolchange.csv", headers=UA, timeout=60)
        changes = parse_symbol_changes(r.content) if r.ok else []
        prices = apply_renames(prices, changes).drop_duplicates(["SYMBOL", "date"])
        actions, failed = fetch_actions(a.first, a.last)
        actions.to_csv(out / "corporate_actions_raw.csv", index=False)
        if not actions.empty:
            actions = apply_renames(actions.assign(SYMBOL=actions["symbol"], date=pd.to_datetime(actions["exDate"], format="%d-%b-%Y", errors="coerce")), changes)
            actions["symbol"] = actions["SYMBOL"]
        api_events, unread = events_from_actions(actions)
        found = detect_splits(prices)
        _, added = merge_events(api_events, found)
        recall = (sum(((found["SYMBOL"] == e.SYMBOL) & ((found["date"] - e.date).abs() <= pd.Timedelta(days=3))).any() for e in api_events.itertuples())
                  if len(found) else 0)
        events, _ = merge_events(api_events, found)
        used = events if a.use_detected else events[events["purpose"] != "detected from prices"]
        events.assign(source=np.where(events["purpose"] == "detected from prices", "detected", "nse")).to_csv(out / "events_all.csv", index=False)
        prices, checks = adjust(prices, used)
        checks.to_csv(out / "adjustment_checks.csv", index=False)
        for y, g in prices.groupby(prices["date"].dt.year):
            g.to_csv(out / f"prices_{y}.csv.gz", index=False)
        last = prices.groupby("SYMBOL")["date"].max()
        left = (prices.sort_values("date").groupby("SYMBOL")["CLOSE"].pct_change().abs() > 0.4).sum()
        md += ["", f"Symbols: {len(last)}; stopped trading before {a.last}-12-01: {int((last < f'{a.last}-12-01').sum())}.",
               f"Symbol renames read: {len(changes)}. Corporate-action records: {len(actions)}; years that failed: {failed or 'none'}.",
               "Applied: " + ("NSE records plus price-detected events." if a.use_detected else "NSE-record events only."),
               f"Split/bonus events read from NSE records: {len(api_events)}; mentioned but unreadable: {unread}.",
               f"Detected from prices alone: {len(found)}; of the NSE-record events, {recall} were also detected ({recall / max(1, len(api_events)):.0%}); "
               f"detected events with no NSE record, added: {added}.",
               f"Events matched to prices: {len(checks)}; confirmed by the price gap and applied: {int(checks['applied'].sum())}; "
               f"not confirmed (not applied): {int((~checks['applied']).sum())}.",
               f"Daily moves above 40% remaining after adjustment: {int(left)}.",
               "", "Not adjusted: dividends, rights, demergers, mergers. Unverified against a second source."]
        md += diagnostics(prices, actions, events, checks)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/history_build.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
