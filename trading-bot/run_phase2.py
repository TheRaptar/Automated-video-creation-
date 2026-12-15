#!/usr/bin/env python3
"""
Phase 2 on real (free) data. Research and paper-trading mode only: this script never talks to a broker.

  python run_phase2.py --index nifty50
  python run_phase2.py --index nifty500 --null-runs 300 --no-sweep
Uses data/membership_<index>.csv (built by run_build_membership.py) when present; otherwise the universe is TODAY's
constituents and every report is labelled survivorship-biased.
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from algo import nse
from algo.audit import audit_frames, write_audit_report
from algo.benchmark import load_benchmark_tr
from algo.data import apply_continuity, build_panel, download_frames, fetch_close, load_known_actions
from algo.loader import read_universe
from algo.phase2 import run_universe
from algo.provenance import Manifest
from algo.rates import load_cash_returns
from algo.universe import load_membership_csv

INDEX_NAMES = {"nifty50": "NIFTY 50", "nifty200": "NIFTY 200", "nifty500": "NIFTY 500"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="nifty50", choices=list(INDEX_NAMES))
    ap.add_argument("--universe-file", default="universe_nifty50.txt")
    ap.add_argument("--membership-csv", default=None)
    ap.add_argument("--years", type=float, default=16)
    ap.add_argument("--null-runs", type=int, default=10000)
    ap.add_argument("--no-sweep", action="store_true")
    ap.add_argument("--keep-excluded", action="store_true", help="do not drop symbols the data audit says to exclude")
    ap.add_argument("--no-macro", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = Path(a.out or f"reports/phase2/{a.index}")
    out.mkdir(parents=True, exist_ok=True)
    manifest = Manifest()
    start = (date.today() - timedelta(days=int(a.years * 365.25 + 400))).isoformat()

    df, url = nse.fetch_constituents(a.index)
    if len(df) and "Symbol" in df.columns:
        current_df = df
        current = {s.strip().upper() for s in df["Symbol"]}
        manifest.add(f"universe: current {a.index} list", "VERIFIED", url, note="official list as of today (not point-in-time)")
    elif a.index == "nifty50":
        current = set(read_universe(a.universe_file))
        current_df = pd.DataFrame({"Company Name": sorted(current), "Symbol": sorted(current)})
        manifest.add("universe: current nifty50 list", "ESTIMATED", a.universe_file, note="hand-maintained file; official list could not be downloaded")
    else:
        raise SystemExit(f"Cannot obtain the {a.index} constituent list: nothing to research.")

    mpath = Path(a.membership_csv or f"data/membership_{a.index}.csv")
    member = load_membership_csv(mpath, a.index) if mpath.exists() else None
    needed = set(current)
    if member:
        for k, (st, s, _) in enumerate(member.intervals):
            nxt = member.intervals[k + 1][0] if k + 1 < len(member.intervals) else pd.Timestamp.max
            if nxt >= pd.Timestamp(start):
                needed |= set(s)
    print(f"Downloading {len(needed)} symbols (cached for a day)...")
    frames, bench_df = download_frames(sorted(needed), start)
    if bench_df is None:
        raise SystemExit("Benchmark price index (^NSEI) unavailable.")
    bench_close = bench_df["close"]

    known = load_known_actions()
    frames, applied = apply_continuity(frames, known)
    if applied:
        manifest.add("corporate actions the price source did not adjust", "ESTIMATED", "data/known_corporate_actions.csv (found by the data audit)",
                     note="price made continuous across: " + "; ".join(f"{s} {d} {t}" for s, d, t, _ in applied) + ". Approximation: assumes the demerged value is retained")
    known_dates = {s: set(g["date"]) for s, g in known.groupby("symbol")} if len(known) else {}
    issues, scores, summary = audit_frames(frames, None, bench_close, None, known_dates)
    write_audit_report(out / "data_audit", issues, scores, summary, manifest, title=f"Data audit: {a.index}")
    excl = set(scores[scores["class"] == "EXCLUDE"].symbol)
    if excl and not a.keep_excluded:
        frames = {k: v for k, v in frames.items() if k not in excl}
    review = scores[scores["class"] == "REVIEW"].symbol.tolist()
    clean_share = summary["clean"] / max(1, summary["symbols"])
    cov = len([s for s in current if s in frames]) / max(1, len(current))
    manifest.add(f"daily prices {a.index} (Yahoo, adjusted)", "UNCONFIRMED" if clean_share >= 0.90 and cov >= 0.90 else "INCOMPLETE", "Yahoo Finance via yfinance",
                 note=f"{len(frames)} symbols used; {len(excl)} excluded (confirmed unadjusted splits only); {len(review)} flagged for manual review but kept {review[:8]}; "
                      f"{cov:.0%} of today's list available; {clean_share:.0%} clean; not reconciled with NSE")
    manifest.add("price history of delisted / merged stocks", "UNAVAILABLE", "none free",
                 note="stocks that no longer trade are mostly absent from Yahoo; the coverage figures below show how much is missing")

    macro = None
    if not a.no_macro:
        from algo.macro import download_macro
        macro = download_macro(start)
        manifest.add("macro series (India VIX, USDINR, Brent, US10Y)", "UNCONFIRMED" if macro is not None else "UNAVAILABLE", "Yahoo Finance",
                     note="" if macro is not None else "download failed; the macro-filter variant is skipped")
    panel = build_panel(frames, bench_close, macro=macro)
    if panel.macro is not None:
        panel.macro = panel.macro.reindex(panel.dates).ffill()

    closer = lambda tk: fetch_close(tk, start)
    idx_name = INDEX_NAMES[a.index]
    if a.index == "nifty50":
        tri, st = load_benchmark_tr(panel.benchmark.dropna(), idx_name, manifest, fetch_proxy=closer, proxy_tickers=("NIFTYBEES.NS",))
    else:
        ptk = "^CNX200" if a.index == "nifty200" else "^CRSLDX"
        tri, st = load_benchmark_tr(panel.benchmark.dropna(), idx_name, manifest, fetch_proxy=closer, price_proxy_ticker=ptk, same_index=False,
                                    proxy_note=f"{ptk} price index used as the proxy.")
        if st == "ASSUMED":
            tri, st = load_benchmark_tr(panel.benchmark.dropna(), idx_name, manifest, fetch_proxy=closer, proxy_tickers=("NIFTYBEES.NS",),
                                        proxy_note=f"MISMATCH: the Nifty 50 ETF is the benchmark for a {idx_name} universe.")
    panel.benchmark_tr = tri.reindex(panel.dates).ffill()
    secondary = None
    if a.index != "nifty50":
        nsei = closer("^NSEI")
        if nsei is not None and len(nsei) > 100:
            secondary, _ = load_benchmark_tr(nsei.dropna(), "NIFTY 50", manifest, fetch_proxy=closer, proxy_tickers=("NIFTYBEES.NS",))
    cash, cst = load_cash_returns(panel.dates, manifest, fetch_cash=nse.fetch_cash_index, fetch_proxy=closer)

    start = None
    if member:
        if member.valid_until is not None and member.valid_until < panel.dates[-1]:
            panel = panel.slice(end=member.valid_until)             # membership is unknown after this date: do not research beyond it
            cash = cash.reindex(panel.dates)
        panel.members = member.mask(panel.dates, panel.symbols)
        start = member.intervals[0][0]                              # nothing is eligible before this date
        cov_df = member.coverage(set(frames))
        cov_df.to_csv(out / "membership_coverage.csv", index=False)
        recent = cov_df[pd.to_datetime(cov_df["start"]) >= pd.Timestamp("2009-01-01")]
        ss = member.survivor_share(current)
        ss09 = ss[pd.to_datetime(ss["start"]) >= pd.Timestamp("2009-01-01")]
        manifest.add(f"point-in-time membership {a.index}", "UNCONFIRMED", "NSE inclusion/exclusion log replayed forward (run_build_membership.py)",
                     note="accuracy checks against today's list and an official snapshot are in reports/membership_*/summary.md")
        extra = [f"Point-in-time membership replayed from NSE's official inclusion/exclusion log, with company names mapped to symbols.",
                 f"Since 2009, on average {recent['share'].mean():.0%} of each period's members have prices (lowest {recent['share'].min():.0%}). The missing ones are delisted, merged, renamed or absent from Yahoo: survivorship bias is REDUCED but NOT removed.",
                 f"Share of the earliest 2009-era members still in the index today: {ss09.iloc[0]['share']:.0%} (so a 'current members' universe would have missed the rest)."]
        label = f"{a.index}, point-in-time membership (partial price coverage)"
    else:
        manifest.add(f"point-in-time membership {a.index}", "UNAVAILABLE", "none built", note="run_build_membership.py produced no file; the universe is today's list")
        extra = ["Universe = TODAY's constituents. Stocks that left the index (including delisted ones) are absent: results are SURVIVORSHIP-BIASED and flattering."]
        label = f"{a.index}, CURRENT constituents (survivorship-biased)"
    manifest.save(out / "manifest.json")
    rows = run_universe(panel, manifest, cash, out, label, null_runs=a.null_runs, do_sweep=not a.no_sweep, extra_md="\n\n".join(extra), start=start, secondary=secondary)
    print(f"\nSummary: {out}/PHASE2_SUMMARY.md")
    for r in rows:
        print(f"  {r['strategy']:20s} CAGR {r['cagr']:.1%} vs benchmark {r['bench_cagr']:.1%} | gates {r['passed']}/8 | {r['verdict']}")
    return rows


if __name__ == "__main__":
    main()
