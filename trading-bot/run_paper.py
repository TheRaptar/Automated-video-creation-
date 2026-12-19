"""Paper trading (no broker, no orders): replays the pre-registered forward-test strategy over fresh prices from its forward_start.
It re-runs the same engine as the backtests on all data up to today, so a day's decision uses only data up to that day.
Outputs go to reports/paper/: summary.md, equity.csv, trades.csv, positions.csv, tomorrow.csv."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

from algo import nse
from algo.data import apply_continuity, build_panel, download_frames, fetch_close, load_known_actions
from algo.engine import Config, run_backtest
from algo.registry import PATH as REGISTRY
from algo.strategies import STRATEGIES, Strategy

SAVED = "https://raw.githubusercontent.com/TheRaptar/Automated-video-creation-/workflow-reports/reports/paper/members.csv"


def load_members(index: str, out: Path) -> tuple[set, str]:
    df, url = nse.fetch_constituents(index)
    if len(df) and "Symbol" in df.columns:
        out.joinpath("members.csv").write_text("Symbol\n" + "\n".join(sorted({s.strip().upper() for s in df["Symbol"]})) + "\n")
        return {s.strip().upper() for s in df["Symbol"]}, f"official list ({url})"
    try:
        text = urlopen(SAVED, timeout=30).read().decode()
        syms = {s.strip().upper() for s in text.split()[1:] if s.strip()}
        out.joinpath("members.csv").write_text(text)
        return syms, "last saved list (NSE list unavailable today)"
    except Exception as e:
        raise SystemExit(f"No constituent list available (NSE failed, no saved copy: {e}). Nothing was changed.")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/paper")
    ap.add_argument("--warmup-from", default="2025-01-01")
    ap.add_argument("--rehearsal-from", default=None, help="TEST ONLY: replay from this earlier date; output is labelled a rehearsal")
    a = ap.parse_args(argv)
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))["forward_tests"][0]
    strat: Strategy = STRATEGIES[reg["strategy"]](**reg["params"])
    assert strat.params() == reg["params"], "settings differ from the registration: refusing to run"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fstart = pd.Timestamp(a.rehearsal_from or reg["forward_start"])
    if pd.Timestamp(date.today()) < fstart:
        (out / "summary.md").write_text(f"# Paper trading: {reg['strategy']} on {reg['universe']}\n\nNot started: forward_start is {reg['forward_start']}.\n")
        print("not started")
        return
    members, src = load_members(reg["universe"], out)
    frames, bench_df = download_frames(sorted(members), a.warmup_from)
    if bench_df is None or not frames:
        raise SystemExit("Prices unavailable (Yahoo). Nothing was changed.")
    frames, _ = apply_continuity(frames, load_known_actions())
    panel = build_panel(frames, bench_df["close"])
    last = panel.dates[-1]
    if (pd.Timestamp(date.today()) - last).days > 5:
        raise SystemExit(f"Latest price date {last.date()} is stale. Nothing was changed.")
    cfg = Config(capital=1_000_000.0, max_positions=10, start=fstart)
    res = run_backtest(panel, strat, cfg)
    eq = res.equity.loc[fstart:]
    idx = fetch_close("^CRSLDX", a.warmup_from)
    idx = idx.reindex(panel.dates).ffill().loc[fstart:] if idx is not None else panel.benchmark.loc[fstart:]
    idx_eq = idx / idx.iloc[0] * eq.iloc[0]
    eq.rename("equity").to_csv(out / "equity.csv")
    res.trades.to_csv(out / "trades.csv", index=False)
    res.open_positions.to_csv(out / "positions.csv", index=False)
    held = set(res.open_positions["symbol"]) if len(res.open_positions) else set()
    pd.DataFrame({"symbol": sorted(held)}).to_csv(out / "tomorrow.csv", index=False)
    dd = float((eq / eq.cummax() - 1).min())
    days = (eq.index[-1] - fstart).days
    md = [f"# {'REHEARSAL, NOT EVIDENCE: ' if a.rehearsal_from else ''}Paper trading: {reg['strategy']} on {reg['universe']} (NO real orders, NO broker)", "",
          f"- Forward start {reg['forward_start']}; last price date {last.date()}; {days} days elapsed; earliest review {(fstart + pd.DateOffset(months=reg['min_paper_months'])).date()}.",
          f"- Universe: {len(frames)} of {len(members)} current members had prices ({src}).",
          f"- Paper account: start {eq.iloc[0]:,.0f}, now {eq.iloc[-1]:,.0f} ({eq.iloc[-1] / eq.iloc[0] - 1:+.2%}); Nifty 500 price index over the same days {idx_eq.iloc[-1] / idx_eq.iloc[0] - 1:+.2%}.",
          f"- Largest fall so far {dd:.1%}; closed trades {len(res.trades)}; open positions {len(held)}.",
          "- Costs, slippage and the 2% daily-volume limit are the backtest's. Tax is not deducted here.", "",
          "This is evidence only after 6 months; it says nothing about live trading approval (see RESEARCH_CHARTER.md)."]
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
