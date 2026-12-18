#!/usr/bin/env python3
"""
Runs the four existing strategies, UNCHANGED, on NSE's own pre-2015 prices (data_history/) with the backward-rebuilt membership.
Research only. Nothing here talks to a broker, and no setting was changed after looking at these data.
"""
import argparse
from pathlib import Path

import pandas as pd

from algo import nse
from algo.risk_limits import sector_map
from algo.benchmark import load_universe_benchmarks
from algo.data import build_panel, fetch_close
from algo.phase2 import run_universe
from algo.provenance import Manifest
from algo.rates import load_cash_returns
from algo.universe import load_membership_csv

NAMES = {"nifty50": "NIFTY 50", "nifty200": "NIFTY 200", "nifty500": "NIFTY 500"}


def frames_from_prices(prices: pd.DataFrame, symbols: set) -> dict:
    p = prices[prices["SYMBOL"].isin(symbols) & (prices["CLOSE"] > 0)]
    out = {}
    for sym, g in p.groupby("SYMBOL"):
        f = g.set_index("date")[["OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY"]].rename(columns=str.lower).rename(columns={"tottrdqty": "volume"})
        f = f[~f.index.duplicated()].sort_index()
        out[sym] = f
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default="nifty50", choices=list(NAMES))
    ap.add_argument("--membership-csv", required=True)
    ap.add_argument("--null-runs", type=int, default=10000)
    a = ap.parse_args()
    out = Path(f"reports/pre2015/{a.index}")
    out.mkdir(parents=True, exist_ok=True)
    manifest = Manifest()
    member = load_membership_csv(Path(a.membership_csv), a.index)
    prices = pd.concat((pd.read_csv(f, parse_dates=["date"]) for f in sorted(Path("data_history").glob("prices_*.csv.gz"))), ignore_index=True)
    names = set().union(*(s for _, s, _ in member.intervals))
    frames = frames_from_prices(prices, names)
    manifest.add("daily prices (NSE bhavcopy, split/bonus adjusted from NSE records)", "UNCONFIRMED", "archives.nseindia.com",
                 note="2006-2014; 93% of Yahoo-listed splits recovered and 85% of events confirmed in a survivor sample; dividends, rights, mergers and demergers NOT adjusted")
    start_px = prices["date"].min().date().isoformat()
    nsei = fetch_close("^NSEI", start_px)
    if nsei is None or len(nsei) < 300:
        raise SystemExit("Benchmark price index (^NSEI) unavailable.")
    panel = build_panel(frames, nsei.dropna())
    panel = panel.slice(end="2014-12-31")
    closer = lambda tk: fetch_close(tk, start_px)
    tri, secondary = load_universe_benchmarks(a.index, NAMES[a.index], panel.benchmark.dropna(), manifest, closer)
    panel.benchmark_tr = tri.reindex(panel.dates).ffill()
    cash, _ = load_cash_returns(panel.dates, manifest, fetch_cash=nse.fetch_cash_index, fetch_proxy=closer)
    panel.members = member.mask(panel.dates, panel.symbols)
    start = max(member.intervals[0][0], nsei.dropna().index[0] + pd.Timedelta(days=300))     # the regime filter needs 200 sessions of index history
    cov = member.coverage(set(frames))
    cov = cov[pd.to_datetime(cov["start"]) >= start - pd.Timedelta(days=60)]
    manifest.add("point-in-time membership (rebuilt backwards from the April 2013 list)", "UNCONFIRMED", "NSE inclusion/exclusion log",
                 note="no second official list to check the older periods against")
    extra = ["**NEW-DATA TEST on 2006-2014 NSE prices. Strategies and settings are exactly those of Phase 2 (nothing re-tuned). "
             "They were designed after seeing later data and were never registered, so gate 2 cannot pass; the figures show how they behave on data they were not built on.**",
             f"Price coverage: on average {cov['share'].mean():.0%} of each period's members have prices (lowest {cov['share'].min():.0%}).",
             "The macro-filter variant is not run (no India VIX history here), so there are fewer variants. The delisting loss (30%) is an assumption.",
             f"The regime filter and trading calendar use Yahoo ^NSEI, which starts {nsei.dropna().index[0].date()}, so earlier months cannot be measured. The benchmark source is listed under Data status."]
    manifest.save(out / "manifest.json")
    rows = run_universe(panel, manifest, cash, out, f"{a.index}, NSE prices 2006-2014 (new-data test)", null_runs=a.null_runs,
                        do_sweep=True, extra_md="\n\n".join(extra), start=start, secondary=secondary,
                        sectors=sector_map(nse.fetch_constituents(a.index)[0]))
    for r in rows:
        print(f"  {r['strategy']:20s} CAGR {r['cagr']:.1%} vs benchmark {r['bench_cagr']:.1%} | gates {r['passed']}/8")


if __name__ == "__main__":
    main()
