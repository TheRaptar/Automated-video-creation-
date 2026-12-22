#!/usr/bin/env python3
"""R1 follow-up and Q1 data feasibility only: no signals, portfolio simulation or trial.

The 2026-12-20 R1 artifact fixes the cohort and Yahoo split candidates. Q1 data
sources and cutoffs are fixed from public product inception dates, not returns.
The audit always leaves Q1 and pre-2006 backtests NOT CLEARED.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from algo.history_audit import symbol_at
from algo.official_names import parse_symbol_changes
from algo.snapshot import snapshot

CUTOFF = "2026-12-19"   # exclusive; no later observations than Dec 18
TICKERS = {
    "NIFTYBEES.NS": "2001-12-28", "GOLDBEES.NS": "2007-03-08", "LIQUIDBEES.NS": "2003-07-08",
    "SPY": "1993-01-22", "GLD": "2004-11-18", "BIL": "2007-05-25",
}
INDIA = tuple(t for t in TICKERS if t.endswith(".NS"))
US = ("SPY", "GLD", "BIL")
R1_HASH = "bcf7491f1fd8889b271eeb2629a992d1425f2395e17be815970739431d824154"
UDIFF = "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{date}_F_0000.csv.zip"
NAV_URL = "https://www.amfiindia.com/spages/NAVAll.txt"


def normalized_history(h):
    h = h.copy()
    h.index = pd.DatetimeIndex(h.index).tz_localize(None).normalize()
    h.index.name = "date"
    return h.sort_index()


REQUIRED_PRICE_COLUMNS = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]


def history_defects(h):
    """Overlapping defect flags for every observation, never repair or fill a row.

    Missing columns are unavailable evidence, not zero defects. The tight
    OHLC check is deliberately unchanged; tiny breaches are separately labelled
    for diagnosis, not silently accepted.
    """
    if h.empty or not set(REQUIRED_PRICE_COLUMNS).issubset(h):
        return None
    v = h[REQUIRED_PRICE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    price = v[REQUIRED_PRICE_COLUMNS[:-1]]
    finite = np.isfinite(price).all(axis=1)
    high = v[["Open", "Low", "Close"]].max(axis=1)
    low = v[["Open", "High", "Close"]].min(axis=1)
    flags = pd.DataFrame({
        "price_nonfinite": ~finite,
        "price_nonpositive": (price <= 0).any(axis=1),
        "volume_invalid": ~np.isfinite(v.Volume) | v.Volume.lt(0),
        "high_below_ohlc": ~v.High.ge(high),
        "low_above_ohlc": ~v.Low.le(low),
    }, index=h.index)
    invalid = flags.any(axis=1)
    # Information only: does NOT change the original invalid-row predicate.
    tiny = finite & price.gt(0).all(axis=1) & ~flags.volume_invalid & invalid
    tiny &= (high - v.High).clip(lower=0).le(high.abs() * 1e-6)
    tiny &= (v.Low - low).clip(lower=0).le(low.abs() * 1e-6)
    flags["invalid"] = invalid
    flags["tiny_ohlc_only"] = tiny
    return flags


def reference_gap_rows(h, reference, inception, cutoff):
    """Label omissions relative to the fixed provider reference (not exchange calendar)."""
    target = reference[(reference >= pd.Timestamp(inception)) & (reference < pd.Timestamp(cutoff))]
    gaps = target.difference(h.index)
    return [(str(day.date()), "no_data" if h.empty else
             "before_first" if day < h.index.min() else
             "after_last" if day > h.index.max() else "internal") for day in gaps]


def inspect_history(h, reference):
    """Report defects, don't drop them or use missing adjusted prices."""
    required = REQUIRED_PRICE_COLUMNS
    if h.empty or not set(required).issubset(h):
        return dict(rows=len(h), first="", last="", invalid_rows=None, duplicates=None,
                    reference_missing=None, distributions=None, splits=None, adjusted_diff=None,
                    source_sha256=hashlib.sha256(h.to_csv().encode()).hexdigest())
    values = h[required].apply(pd.to_numeric, errors="coerce")
    defects = history_defects(h)
    dates = reference[(reference >= h.index.min()) & (reference <= h.index.max())]
    return dict(rows=len(h), first=str(h.index.min().date()), last=str(h.index.max().date()),
                invalid_rows=int(defects.invalid.sum()), duplicates=int(h.index.duplicated().sum()),
                reference_missing=len(dates.difference(h.index)),
                distributions=int(h["Dividends"].fillna(0).ne(0).sum()) if "Dividends" in h else None,
                splits=int(h["Stock Splits"].fillna(0).ne(0).sum()) if "Stock Splits" in h else None,
                adjusted_diff=int((values["Adj Close"] / values["Close"] - 1).abs().gt(1e-6).sum()),
                source_sha256=hashlib.sha256(h.to_csv().encode()).hexdigest())


def parse_udiff(content, day):
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        files = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(files) != 1:
            raise ValueError("unexpected archive members")
        f = pd.read_csv(z.open(files[0]))
    names = {"TckrSymb": "SYMBOL", "SctySrs": "SERIES", "OpnPric": "OPEN",
             "HghPric": "HIGH", "LwPric": "LOW", "ClsPric": "CLOSE",
             "TtlTradgVol": "TOTTRDQTY", "TtlTrfVal": "TOTTRDVAL"}
    if not set(names).issubset(f) or "TradDt" not in f:
        raise ValueError("unrecognized UDiFF schema")
    if not (pd.to_datetime(f["TradDt"], errors="coerce").dt.normalize() == day).all():
        raise ValueError("UDiFF trading date mismatch")
    return f.rename(columns=names)[list(names.values())].assign(date=day)


def q1_audit(out):
    import requests
    import yfinance as yf
    from run_build_history import fetch_day
    from run_history_probe import UA

    history, status = {}, {}
    for ticker, first in TICKERS.items():
        try:
            h = yf.Ticker(ticker).history(start=first, end=CUTOFF, auto_adjust=False, actions=True)
            history[ticker] = normalized_history(h) if len(h) else pd.DataFrame()
            status[ticker] = "downloaded" if len(h) else "empty"
        except Exception as exc:
            history[ticker] = pd.DataFrame()
            status[ticker] = type(exc).__name__
    try:
        ref = yf.Ticker("^NSEI").history(start="2007-03-08", end=CUTOFF, auto_adjust=False)
        india_ref = normalized_history(ref).index if len(ref) else pd.DatetimeIndex([])
    except Exception:
        india_ref = pd.DatetimeIndex([])
    us_ref = history["SPY"].index if len(history["SPY"]) else pd.DatetimeIndex([])
    rows, defect_rows, gap_rows, diagnostic_dates, flags_by_ticker = [], [], [], set(), {}
    for ticker, h in history.items():
        ref = india_ref if ticker in INDIA else us_ref
        stats = inspect_history(h, ref)
        if not len(ref):
            stats["reference_missing"] = None
        # Count missing beginning/end sessions as well, using a fixed intended
        # common-inception reference range (not a window chosen from returns).
        inception = pd.Timestamp("2007-03-08" if ticker in INDIA else "2007-05-25")
        intended = ref[(ref >= inception) & (ref < pd.Timestamp(CUTOFF))]
        stats["missing_from_intended_reference"] = len(intended.difference(h.index)) if len(intended) else None
        stats["outside_requested_range"] = int(((h.index < pd.Timestamp(TICKERS[ticker])) | (h.index >= pd.Timestamp(CUTOFF))).sum()) if len(h) else None
        rows.append({"ticker": ticker, "status": status[ticker], **stats})
        defects = history_defects(h)
        flags_by_ticker[ticker] = defects
        if defects is not None:
            for name in defects.columns:
                marked = defects.index[defects[name]]
                defect_rows.append((ticker, name, len(marked), str(marked.min().date()) if len(marked) else "", str(marked.max().date()) if len(marked) else ""))
            if ticker in INDIA:
                # A deterministic, bounded diagnostic sample: first and last
                # invalid date for each instrument; no price/return selection.
                invalid = defects.index[defects.invalid]
                if len(invalid):
                    diagnostic_dates.update((invalid.min(), invalid.max()))
        for day, kind in reference_gap_rows(h, ref, inception, CUTOFF):
            gap_rows.append((ticker, day, kind))
            if ticker in INDIA and kind == "internal":
                diagnostic_dates.add(pd.Timestamp(day))
    checks = pd.DataFrame(rows)
    checks.to_csv(out / "q1_coverage.csv", index=False)
    defects_df = pd.DataFrame(defect_rows, columns=["ticker", "reason", "count", "first", "last"])
    defects_df.to_csv(out / "q1_defect_reasons.csv", index=False)
    gaps_df = pd.DataFrame(gap_rows, columns=["ticker", "date", "kind"])
    gaps_df.to_csv(out / "q1_reference_gaps.csv", index=False)
    common = []
    for market, assets, reference in (("India", INDIA, india_ref), ("USA", US, us_ref)):
        overlap = pd.DatetimeIndex(history[assets[0]].index) if len(history[assets[0]]) else pd.DatetimeIndex([])
        for a in assets[1:]:
            overlap = overlap.intersection(history[a].index) if len(history[a]) else pd.DatetimeIndex([])
        common.append(dict(market=market, common_rows=len(overlap), first=str(overlap.min().date()) if len(overlap) else "",
                           last=str(overlap.max().date()) if len(overlap) else "",
                           reference_gaps=len(reference[(reference >= overlap.min()) & (reference <= overlap.max())].difference(overlap))
                           if len(overlap) and len(reference) else None,
                           note="Coverage only; not proof of total-return distributions or tradability"))
    common_df = pd.DataFrame(common)
    common_df.to_csv(out / "q1_common_dates.csv", index=False)

    # Fixed sample dates before looking at prices. Yahoo Close can already reflect
    # splits; differences are evidence to investigate, not automatically bad trades.
    days = [d for y in (2008, 2012, 2016, 2020, 2024) for d in pd.bdate_range(f"{y}-01-01", f"{y}-01-15")[:5]]
    days += list(pd.bdate_range("2026-12-14", "2026-12-18"))
    # NSE/CML/42873: confirmed NIFTYBEES 10:1 and GOLDBEES 100:1
    # subdivisions effective 2019-12-19. Inspect both sides, not just ratios.
    days += list(pd.bdate_range("2019-12-18", "2019-12-20"))
    # Bound diagnostics to at most 12 new dates; gaps are still all listed.
    days = sorted(set(days).union(sorted(diagnostic_dates)[:12]))

    def official(day):
        if day.year < 2025:
            return fetch_day(day)
        try:
            r = requests.get(UDIFF.format(date=day.strftime("%Y%m%d")), headers=UA, timeout=30)
            if r.status_code == 404:
                return day, None, "missing"
            r.raise_for_status()
            return day, parse_udiff(r.content, day), "ok"
        except Exception as exc:
            return day, None, "error:" + type(exc).__name__

    official_rows = []
    with ThreadPoolExecutor(4) as workers:
        for day, frame, state in workers.map(official, days):
            for t in INDIA:
                sym = t[:-3]
                matches = frame[(frame["SYMBOL"].astype(str).str.strip() == sym) &
                                (frame["SERIES"].astype(str).str.strip() == "EQ")] if frame is not None else pd.DataFrame()
                y = history[t]
                yc = float(y.at[day, "Close"]) if "Close" in y and y.index.is_unique and day in y.index else np.nan
                flags = flags_by_ticker[t]
                provider_invalid = bool(flags.at[day, "invalid"]) if flags is not None and flags.index.is_unique and day in flags.index else None
                if len(matches) == 1:
                    row = matches.iloc[0]
                    raw = float(row["CLOSE"])
                    o, hi, lo, cl, vol = [float(row[c]) for c in ("OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY")]
                    raw_valid = bool(np.isfinite([o, hi, lo, cl, vol]).all() and min(o, hi, lo, cl) > 0 and vol >= 0
                                     and hi >= max(o, lo, cl) and lo <= min(o, hi, cl))
                    official_rows.append((str(day.date()), t, state, raw, row["TOTTRDQTY"], row["TOTTRDVAL"], yc,
                                          yc / raw if raw > 0 else np.nan, raw_valid, provider_invalid))
                else:
                    official_rows.append((str(day.date()), t, state if frame is None else "absent_or_ambiguous", np.nan, np.nan, np.nan, yc, np.nan, None, provider_invalid))
    sample = pd.DataFrame(official_rows, columns=["date", "ticker", "nse_status", "nse_raw_close", "nse_raw_volume", "nse_raw_value", "yahoo_close", "yahoo_to_nse_ratio", "nse_raw_ohlc_valid", "yahoo_row_invalid"])
    sample.to_csv(out / "q1_nse_sample.csv", index=False)
    # AMFI's current NAV file is used only for scheme identity, not a total-return proxy.
    nav_message = "AMFI unavailable"
    try:
        r = requests.get(NAV_URL, timeout=30)
        r.raise_for_status()
        candidates = [line for line in r.text.splitlines()
                      if "nippon india etf" in line.lower() and any(k in line.lower() for k in ("nifty 50 bees", "gold bees", "liquid bees"))]
        # Do not publish current NAV levels beyond the fixed cutoff, only the identifying fields.
        (out / "amfi_scheme_identity.txt").write_text("\n".join(";".join(x.split(";")[:4]) for x in candidates) + "\n")
        nav_message = f"AMFI current scheme identity rows: {len(candidates)} (metadata only)"
    except Exception as exc:
        nav_message += ": " + type(exc).__name__

    liquid = checks.loc[checks.ticker == "LIQUIDBEES.NS"].iloc[0]
    return ["## Q1: instrument data feasibility, not a strategy trial", "",
            f"Fixed cutoff (exclusive): {CUTOFF}. Yahoo raw-provider OHLCV/adjusted close/events only, hashes retained; no return or strategy selection. Reference dates use Yahoo Nifty 50 and SPY and are not official exchange calendars. reference_missing counts gaps inside observed coverage; missing_from_intended_reference also counts missing edges from the fixed common-inception dates.",
            "", checks.drop(columns="source_sha256").to_markdown(index=False), "", common_df.to_markdown(index=False), "",
            "### Defect diagnosis (overlapping flags; no repairs)", "",
            defects_df.loc[defects_df['count'] > 0].to_markdown(index=False), "",
            "Provider-reference gaps by location (not proof of exchange holidays):", "",
            gaps_df.groupby(["ticker", "kind"]).size().rename("count").reset_index().to_markdown(index=False), "",
            "The exact omitted dates are in q1_reference_gaps.csv. Tiny OHLC-only violations are informational and still invalid. Raw NSE samples include the 2019-12-19 unit subdivisions and up to 12 deterministic defect/gap dates. No data is automatically repaired.", "",
            f"- Official NSE raw close/volume/value sample: {len(sample)} instrument/date attempts; {int(sample.nse_raw_close.notna().sum())} unambiguous raw close rows; {int(sample.yahoo_to_nse_ratio.notna().sum())} provider comparisons.",
            f"- {nav_message}.",
            f"- LIQUIDBEES provider distribution rows: {liquid.distributions}; issuer states daily IDCW is compulsorily reinvested. A close or ordinary NAV is not proof of total return. Source: https://etf.nipponindiaim.com/Funds/details/11 .",
            "- India draft assets: NIFTYBEES, GOLDBEES, LIQUIDBEES; USA proposed replication: SPY, GLD, BIL (USD, no currency translation). Inception dates selected from issuer documents, not returns. Earliest common tradable date and 60 complete returns must be established BEFORE registration; no changing assets after strategy results.",
            "- Sources: https://mf.nipponindiaim.com/FundsAndPerformance/Pages/NipponIndia-ETF-Nifty-50-BeES.aspx ; https://mf.nipponindiaim.com/FundsAndPerformance/Pages/NipponIndia-ETF-Gold-BeES.aspx ; https://www.ssga.com/us/en/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy ; https://www.spdrgoldshares.com/usa/ ; https://www.ssga.com/us/en/individual/etfs/state-street-spdr-bloomberg-1-3-month-t-bill-etf-bil .",
            "- Cost research: equity ETF delivery STT differs from equity shares; gold and liquid ETFs have no STT per broker's public tariff https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/stt-etfs . Treat all charges, product-specific capital gain/distribution taxes and annual tax cash flows separately; provisional equity tax sensitivities are not a verified product tax model."
            "- FULL LIQUIDBEES reinvestment ledger, dated instrument-specific fees/tax sensitivities, raw whole-unit execution/ADV, independently verified benchmark and historical membership still required. AMFI historical NAV batches are available from https://www.amfiindia.com/net-asset-value/nav-download (maximum 90 days at a time); NAV and exchange price are not interchangeable.",
            "**Q1 NOT REGISTERED, NOT TESTED, NOT CLEARED.**"]


def r1_followup(out, prior):
    from run_build_history import fetch_day
    if prior is None or not (prior / "snapshot.json").is_file():
        return ["## R1 follow-up", "", "BLOCKED: prior immutable audit artifact unavailable. No candidates reselected."]
    old = json.loads((prior / "snapshot.json").read_text())
    names = [f["path"] for f in old["files"]]
    if old["data_hash"] != R1_HASH or snapshot(prior, names)["data_hash"] != R1_HASH:
        raise ValueError("prior R1 snapshot mismatch; refusing follow-up")
    cohort = pd.read_csv(prior / "cohort.csv").set_index("seed_symbol")
    events = pd.read_csv(prior / "independent_splits.csv", parse_dates=["date"])
    changes = parse_symbol_changes((prior / "symbolchange.csv").read_bytes())
    actions = pd.read_csv(prior / "nse_actions_raw.csv")
    days = sorted({d for day in events.date for d in pd.bdate_range(day - pd.Timedelta(days=7), day + pd.Timedelta(days=7))})
    with ThreadPoolExecutor(4) as workers:
        got = {d: (f, s) for d, f, s in workers.map(fetch_day, days)}
    rows, gaps = [], []
    for ev in events.itertuples():
        seed = pd.Timestamp(cohort.loc[ev.cohort_symbol, "seed_date"])
        prices = []
        for day in days:
            if abs((day - ev.date).days) > 7:
                continue
            frame, state = got[day]
            symbol = symbol_at(ev.cohort_symbol, seed, day, changes)
            match = frame[(frame["SYMBOL"].astype(str).str.strip() == symbol) &
                          (frame["SERIES"].astype(str).str.strip() == "EQ")] if frame is not None else pd.DataFrame()
            close = float(match.iloc[0]["CLOSE"]) if len(match) == 1 else np.nan
            rows.append((ev.cohort_symbol, str(ev.date.date()), str(day.date()), symbol, state, close))
            if np.isfinite(close) and close > 0:
                prices.append((day, close))
        before = [(d, c) for d, c in prices if d < ev.date]
        after = [(d, c) for d, c in prices if d >= ev.date]
        if before and after:
            a, b = before[-1], after[0]
            ratio = b[1] / a[1]
            consistent = (b[0] - a[0]).days <= 4 and abs(ratio / ev.factor - 1) <= .10
            gaps.append((ev.cohort_symbol, str(ev.date.date()), ev.factor, str(a[0].date()), str(b[0].date()), ratio, "consistent price gap; event unverified" if consistent else "gap not consistent / not adjacent"))
        else:
            gaps.append((ev.cohort_symbol, str(ev.date.date()), ev.factor, "", "", np.nan, "missing surrounding price"))
    pd.DataFrame(rows, columns=["cohort_symbol", "event_date", "session", "historical_symbol", "status", "raw_close"]).to_csv(out / "r1_event_windows.csv", index=False)
    table = pd.DataFrame(gaps, columns=["symbol", "yahoo_event_date", "yahoo_factor", "before", "after", "nse_raw_ratio", "status"])
    table.to_csv(out / "r1_event_checks.csv", index=False)
    return ["## R1 follow-up: exact prior split candidates", "",
            f"Prior snapshot verified: {R1_HASH}. {len(events)} candidates retained without reselection; {len(actions)} earlier official action rows. A price gap near a provider split is NOT independent proof of the corporate action.",
            "", table.to_markdown(index=False), "",
            "Next: reconcile actual issuer/NSE/BSE filing and ISIN for each event; use official listing/delisting status and BSE issuer annual reports for the nine missing independent histories. No zero-loss delisting assumption. Preserve 30% loss base and 100% sensitivity.",
            "**Pre-2006 data still NOT CLEARED for strategy testing.**"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--prior-r1", type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    md = ["# Quantitative research data feasibility — data only", "", "No strategy, signal, return optimisation, backtest, registration, or real order. Free sources only.", ""]
    md += r1_followup(a.out, a.prior_r1) + [""] + q1_audit(a.out)
    manifest = snapshot(a.out, [x.name for x in a.out.iterdir() if x.is_file()])
    (a.out / "snapshot.json").write_text(json.dumps(manifest, indent=2) + "\n")
    md += ["", f"Audit evidence SHA-256: `{manifest['data_hash']}`"]
    (a.out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
