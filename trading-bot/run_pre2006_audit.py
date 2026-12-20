#!/usr/bin/env python3
"""R1 evidence-only feasibility audit (free sources; no strategy or gate evaluation).

Predeclared 1996-2005 January weekday samples, plus windows around official split
events for 20 symbols chosen on the first successful January 1996 session.
Missing days, unresolved renames, absent Yahoo history, and source errors are
reported, not filled or passed. This does not establish a complete history.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json

import numpy as np
import pandas as pd

from algo.history_audit import select_cohort, symbol_at, match_splits, return_pairs
from algo.snapshot import snapshot

FIRST, LAST = 1996, 2005


def sampled_days():
    return sorted({d for y in range(FIRST, LAST + 1) for d in pd.bdate_range(f"{y}-01-01", f"{y}-01-31")})


def audit(out: Path):
    import requests
    import yfinance as yf
    from run_build_history import fetch_day, fetch_actions, events_from_actions
    from run_history_probe import HOSTS, UA
    from algo.official_names import parse_symbol_changes

    out.mkdir(parents=True, exist_ok=False)
    md = ["# Pre-2006 NSE feasibility audit — R1", "", "Data audit only; no strategy was tested. January weekdays 1996–2005 plus official split/bonus event windows. Cohort frozen from first available January 1996 EQ session.", ""]
    inputs = []

    def save(name, frame):
        frame.to_csv(out / name, index=False)
        inputs.append(name)

    def download(days):
        with ThreadPoolExecutor(max_workers=4) as pool:
            return {d: (f, s) for d, f, s in pool.map(fetch_day, days)}

    # Fetch the seed first; stop early if NSE is unavailable.
    initial = download(list(pd.bdate_range("1996-01-01", "1996-01-10")))
    seed = min((d for d, (f, s) in initial.items() if s == "ok" and f is not None), default=None)
    if seed is None:
        save("day_status.csv", pd.DataFrame([(d, s) for d, (_, s) in initial.items()], columns=["date", "status"]))
        md.append("**BLOCKED:** No first-window NSE files could be read. No cohort or evidence constructed.")
        return finish(out, md, inputs)
    cohort = select_cohort(initial[seed][0])
    changes, changes_status = [], "unavailable"
    for host in HOSTS:
        try:
            r = requests.get(host + "/content/equities/symbolchange.csv", headers=UA, timeout=30)
            r.raise_for_status()
            changes = parse_symbol_changes(r.content)
            if not changes:
                continue
            (out / "symbolchange.csv").write_bytes(r.content)
            inputs.append("symbolchange.csv")
            changes_status = "official records (symbol identity still unverified where reused)"
            break
        except Exception:
            continue
    try:
        actions, failed_years = fetch_actions(FIRST, LAST)
        events, unread = events_from_actions(actions)
    except Exception:
        actions = pd.DataFrame()
        events = pd.DataFrame(columns=["SYMBOL", "date", "factor", "purpose"])
        failed_years, unread = list(range(FIRST, LAST + 1)), 0
    save("nse_actions_raw.csv", actions)
    # Map each event by the official symbol as-of event date. Collisions are not accepted.
    selected = []
    for e in events.itertuples():
        if pd.isna(e.date) or not seed <= e.date <= pd.Timestamp("2005-12-31"):
            continue
        candidates = [s for s in cohort if symbol_at(s, seed, e.date, changes) == str(e.SYMBOL).strip()]
        if len(candidates) == 1:
            selected.append((candidates[0], e.date, float(e.factor), e.purpose))
    event_frame = pd.DataFrame(selected, columns=["cohort_symbol", "date", "factor", "purpose"])
    save("selected_nse_events.csv", event_frame)
    end = pd.Timestamp("2005-12-31")
    days = set(sampled_days()) | set(initial)
    for day in event_frame["date"]:
        days.update(d for d in pd.bdate_range(day - pd.Timedelta(days=7), day + pd.Timedelta(days=7)) if seed <= d <= end)
    got = initial | download(sorted(days - set(initial)))
    save("day_status.csv", pd.DataFrame([(d, s) for d, (_, s) in sorted(got.items())], columns=["date", "status"]))
    rows, ambiguous = [], 0
    for day, (f, status) in sorted(got.items()):
        if status != "ok" or f is None or day < seed:
            continue
        ids = {s: symbol_at(s, seed, day, changes) for s in cohort}
        f = f.assign(SYMBOL=f["SYMBOL"].astype(str).str.strip(), SERIES=f["SERIES"].astype(str).str.strip())
        for s, market in ids.items():
            match = f[(f["SYMBOL"] == market) & (f["SERIES"] == "EQ")]
            if len(match) > 1 or list(ids.values()).count(market) > 1:
                ambiguous += 1
            elif len(match) == 1:
                x = match.iloc[0]
                rows.append((s, market, day, x["OPEN"], x["HIGH"], x["LOW"], x["CLOSE"], x["TOTTRDQTY"], x["TOTTRDVAL"]))
    prices = pd.DataFrame(rows, columns=["cohort_symbol", "historical_symbol", "date", "OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY", "TOTTRDVAL"])
    save("nse_price_samples.csv", prices)
    cohort_info, other_rows, checks, pair_frames, yahoo_events = [], [], [], [], []
    for s in cohort:
        current = symbol_at(s, seed, pd.Timestamp.today().normalize(), changes)
        own = prices[prices["cohort_symbol"] == s].copy()
        actual = event_frame[event_frame["cohort_symbol"] == s]
        independent = pd.DataFrame(columns=["date", "close"])
        splits = pd.DataFrame(columns=["date", "factor"])
        status = "no independent prices"
        try:
            h = yf.Ticker(current + ".NS").history(start=str(seed.date()), end="2006-01-01", auto_adjust=False, actions=True)
            if len(h) and "Close" in h:
                dates = pd.DatetimeIndex(h.index).tz_localize(None).normalize()
                independent = pd.DataFrame({"date": dates, "close": h["Close"].to_numpy()}).dropna()
                independent = independent[(independent["close"] > 0) & np.isfinite(independent["close"])].drop_duplicates("date")
                if len(independent):
                    status = "independent prices returned; identity not independently proven"
                if "Stock Splits" in h:
                    splits = pd.DataFrame({"date": dates, "factor": h["Stock Splits"].to_numpy()})
                    splits = splits[(splits["factor"] > 0) & (splits["factor"] != 1)].copy()
                    splits["factor"] = 1 / splits["factor"]
        except Exception as exc:
            status = "Yahoo error: " + type(exc).__name__
        other_rows.append(independent.assign(cohort_symbol=s, queried_symbol=current))
        yahoo_events.append(splits.assign(cohort_symbol=s, queried_symbol=current))
        pairs = return_pairs(own, independent, actual) if len(own) and len(independent) else pd.DataFrame()
        if len(pairs):
            pair_frames.append(pairs.assign(cohort_symbol=s))
        # Matching split evidence only for interval covered by independent price series.
        if len(independent):
            lo, hi = independent["date"].min(), independent["date"].max()
            comparable = actual[(actual["date"] >= lo) & (actual["date"] <= hi)]
            splits = splits[(splits["date"] >= lo) & (splits["date"] <= hi)]
            matched, nse_n = match_splits(comparable, splits)
            yahoo_n = len(splits)
        else:
            matched = nse_n = yahoo_n = 0
        overlap = len(set(own["date"]) & set(independent["date"]))
        checks.append((s, len(own), len(independent), overlap, len(pairs),
                       int((pairs["abs_difference"] <= .02).sum()) if len(pairs) else 0,
                       nse_n, yahoo_n, matched, status))
        cohort_info.append((s, current, str(seed.date()), len(own)))
    save("cohort.csv", pd.DataFrame(cohort_info, columns=["seed_symbol", "queried_current_symbol", "seed_date", "nse_rows"]))
    save("independent_prices.csv", pd.concat(other_rows, ignore_index=True))
    save("independent_splits.csv", pd.concat(yahoo_events, ignore_index=True))
    save("return_pairs.csv", pd.concat(pair_frames, ignore_index=True) if pair_frames else pd.DataFrame(columns=["cohort_symbol", "date"]))
    table = pd.DataFrame(checks, columns=["symbol", "nse_rows", "independent_rows", "overlap", "return_pairs", "within_2pp", "comparable_nse_splits", "independent_splits", "matched_splits", "status"])
    save("crosscheck.csv", table)
    ok = sum(s == "ok" for _, s in got.values())
    errors = sum(s == "error" for _, s in got.values())
    comparable = int((table["return_pairs"] >= 20).sum())
    total = int(table["return_pairs"].sum())
    agree = int(table["within_2pp"].sum())
    nse_n, yahoo_n, matched = (int(table[x].sum()) for x in ["comparable_nse_splits", "independent_splits", "matched_splits"])
    invalid_prices = int((~np.isfinite(prices[["OPEN", "HIGH", "LOW", "CLOSE"]].to_numpy(float)) | (prices[["OPEN", "HIGH", "LOW", "CLOSE"]].to_numpy(float) <= 0)).any(axis=1).sum())
    md += [f"- Seed: {seed.date()}, {len(cohort)} symbols selected without conditioning on survival.",
           f"- Sampled weekdays: {len(got)}; read {ok}; explicit fetch errors {errors}; remaining days absent (holidays or gaps, not assumed holidays).",
           f"- Symbol-change source: {changes_status}; ambiguous price rows excluded: {ambiguous}.",
           f"- Corporate-action records: {len(actions)}; failed years: {failed_years or 'none'}; unreadable split/bonus mentions across source: {unread}.",
           f"- Invalid OHLC rows: {invalid_prices}; selected official parsed events: {len(event_frame)}.",
           f"- Stocks with >=20 independent return pairs: {comparable}/{len(cohort)}; return agreement within 2 percentage points: {agree}/{total}.",
           f"- Comparable split events: NSE {nse_n}, independent {yahoo_n}, one-to-one matches {matched}.",
           "", table.to_markdown(index=False), "",
           "**NOT CLEARED for pre-2006 strategy testing.** This limited audit does not prove full daily coverage, point-in-time membership, delisted identity, dividend/right/demerger adjustments, or independent source identity. Missing/empty Yahoo evidence is not a match. All mismatches require investigation; full build and separate approval needed before any one-shot test."]
    return finish(out, md, inputs)


def finish(out, md, inputs):
    manifest = snapshot(out, inputs)
    (out / "snapshot.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    md += ["", f"Evidence snapshot SHA-256: `{manifest['data_hash']}`"]
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    audit(ap.parse_args().out)


if __name__ == "__main__":
    main()
