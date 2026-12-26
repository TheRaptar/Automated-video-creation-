"""Paper trading (no broker, no orders): replays the pre-registered forward-test strategy over fresh prices from its forward_start.
It re-runs the same engine as the backtests on all data up to today, so a day's decision uses only data up to that day.
Outputs go to reports/paper/: summary.md, equity.csv, trades.csv, positions.csv, next_orders.csv, orders/<date>.csv (frozen copy), members.csv."""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

from algo import nse
from algo.data import apply_continuity, build_panel, download_frames, fetch_close, load_known_actions
from algo.engine import Config, run_backtest
from algo.registry import PATH as REGISTRY
from algo.strategies import STRATEGIES, Strategy

BASE = "https://raw.githubusercontent.com/TheRaptar/Automated-video-creation-/workflow-reports/reports/paper"
SAVED = BASE + "/members.csv"
TRADE_KEY = ["symbol", "entry_date", "exit_date", "shares"]
# Exchange circular NSE/CMTR/71775 (2025-12-12), capital-market holidays in 2026.
# https://archives.nseindia.com/content/circulars/CMTR71775.pdf
HOLIDAYS_2026 = set(pd.to_datetime([
    "2026-01-26", "2026-03-03", "2026-03-26", "2026-03-31", "2026-04-03",
    "2026-04-14", "2026-05-01", "2026-05-28", "2026-06-26", "2026-09-14",
    "2026-10-02", "2026-10-20", "2026-11-10", "2026-11-24", "2026-12-25",
]))


# NSE/CMTR/78111 (22 Dec 2026). Regular cash sessions only.
# https://nsearchives.nseindia.com/content/circulars/CMTR78111.pdf
# Stop before 29 Oct Muhurat trading until the special timetable is verified.
HOLIDAYS = HOLIDAYS_2026 | set(pd.to_datetime([
    "2027-01-26", "2027-03-10", "2027-03-22", "2027-03-26", "2027-04-14",
    "2027-04-15", "2027-04-19", "2027-05-17", "2027-06-16", "2027-10-29",
]))


def calendar_covers(day):
    return pd.Timestamp("2026-01-01") <= day <= pd.Timestamp("2027-10-28")


def market_now():
    return pd.Timestamp.now(tz="Asia/Kolkata")


def expected_session(now, *, rehearsal=False):
    """Latest scheduled weekday after the 18:00 IST data cutoff, not UTC midnight.
    A missing bar on an unverified holiday/outage is NOT treated as a confirmed closure.
    """
    local = now.tz_convert("Asia/Kolkata")
    day = local.tz_localize(None).normalize()
    if local.hour < 18:
        day -= pd.Timedelta(days=1)
    if not rehearsal and not calendar_covers(day):
        raise ValueError("unverified calendar")
    while day.weekday() >= 5 or day in HOLIDAYS:
        day -= pd.Timedelta(days=1)
    return day


def valid_index(raw, dates, name):
    """A real, positive index close on every requested session; never fill or substitute."""
    if raw is None or raw.empty or not raw.index.is_unique:
        raise SystemExit(f"{name} prices unavailable or ambiguous. No paper record published.")
    aligned = raw.reindex(dates)
    values = pd.to_numeric(aligned, errors="coerce").to_numpy(dtype=float)
    bad = ~np.isfinite(values) | (values <= 0)
    if bad.any():
        first = dates[bad][0]
        raise SystemExit(f"{name} missing/invalid close for {first.date()} ({int(bad.sum())} sessions). No paper record published.")
    return aligned.astype(float)


def forward_dates(panel, start, target, rehearsal=False):
    dates = panel.dates[(panel.dates >= start) & (panel.dates <= target)]
    if dates.empty:
        raise SystemExit(f"No forward-period prices from {start.date()} through {target.date()}; latest stock date {panel.dates[-1].date()}. No paper record published.")
    if dates[-1] != target:
        raise SystemExit(f"Missing/stale stock prices for required session {target.date()}; latest {dates[-1].date()}. No paper record published.")
    if not rehearsal:
        if dates[0] != start:
            raise SystemExit(f"Missing registered first session {start.date()}; first available {dates[0].date()}. No paper record published.")
        if not (calendar_covers(start) and calendar_covers(target)):
            raise SystemExit("Unverified calendar. No paper record published.")
        known = pd.bdate_range(start, target).difference(pd.DatetimeIndex(HOLIDAYS))
        missing = known.difference(dates)
        if len(missing):
            raise SystemExit(f"Missing registered session {missing[0].date()}. No paper record published.")
        if not dates.equals(known):
            raise SystemExit("Unexpected registered session. No paper record published.")
    return dates



def load_registrations():
    """Every forward-test registration (the registered RSI(2) first, then its shadow variants), each checked against its code."""
    out = []
    for reg in json.loads(REGISTRY.read_text(encoding="utf-8"))["forward_tests"]:
        strat: Strategy = STRATEGIES[reg["strategy"]](**reg["params"])
        assert strat.params() == reg["params"], "settings differ from the registration: refusing to run"
        out.append((reg, strat))
    return out


def load_registration():
    return load_registrations()[0]


def read_sectors(path: Path) -> dict:
    sectors = {}
    if path.exists():
        for line in path.read_text().splitlines()[1:]:
            parts = line.split(",", 1)
            if len(parts) == 2 and parts[1].strip():
                sectors[parts[0].strip().upper()] = parts[1].strip()
    return sectors


def load_members(index: str, out: Path) -> tuple[set, str]:
    df, url = nse.fetch_constituents(index)
    if len(df) and "Symbol" in df.columns:
        syms = {s.strip().upper() for s in df["Symbol"]}
        ind = dict(zip(df["Symbol"].str.strip().str.upper(), df["Industry"].astype(str).str.replace(",", " "))) if "Industry" in df.columns else {}
        (out / "members.csv").write_text("Symbol,Industry\n" + "\n".join(f"{x},{ind.get(x, '')}" for x in sorted(syms)) + "\n")
        return syms, f"official list ({url})"
    try:
        text = urlopen(SAVED, timeout=30).read().decode()
        syms = {ln.split(",")[0].strip().upper() for ln in text.splitlines()[1:] if ln.strip()}
        (out / "members.csv").write_text(text)
        return syms, "last saved list (NSE list unavailable today)"
    except Exception as e:
        raise SystemExit(f"No constituent list available (NSE failed, no saved copy: {e}). Nothing was changed.")


def load_panel(reg: dict, members: set, warmup_from: str, today: pd.Timestamp, *, start=None, target=None, source=None):
    frames, bench_df = download_frames(sorted(members), warmup_from) if source is None else source
    if bench_df is None or not frames:
        raise SystemExit("Prices unavailable (Yahoo). Nothing was changed.")
    if target is not None:
        # Never use a partially formed later-day bar or corporate action to revise this run.
        frames = {s: f.loc[:target].copy() for s, f in frames.items()}
        bench_df = bench_df.loc[:target]
    frames, _ = apply_continuity(frames, load_known_actions())
    try:
        panel = build_panel(frames, bench_df["close"])
    except ValueError as e:
        raise SystemExit(f"No usable stock prices: {e}. No paper record published.") from e
    if panel.dates.empty:
        raise SystemExit("No usable stock sessions. No paper record published.")
    if target is not None:
        dates = panel.dates[(panel.dates >= start) & (panel.dates <= target)]
        actual = bench_df["close"].loc[start:target].dropna().index
        if len(actual.difference(dates)):
            raise SystemExit(f"Stock panel missing market session {actual.difference(dates)[0].date()}. No paper record published.")
        if len(dates):
            valid_index(bench_df["close"], dates, "Nifty 50 regime index")
    if (today - panel.dates[-1]).days > 5:
        raise SystemExit(f"Latest price date {panel.dates[-1].date()} is stale. Nothing was changed.")
    return panel, frames


def check_integrity(res) -> None:
    """Refuse to publish a ledger with duplicate trades or a stock held twice."""
    t, o = res.trades, res.open_positions
    if len(t) and t.duplicated(["symbol", "entry_date"]).any():
        raise SystemExit("Duplicate trade records found: refusing to publish.")
    if len(o) and o["symbol"].duplicated().any():
        raise SystemExit("A stock is held twice: refusing to publish.")


def restated(prev_text: str, new: pd.DataFrame) -> int:
    """How many trades published earlier are missing or different now (a data revision would change history)."""
    try:
        prev = pd.read_csv(io.StringIO(prev_text), parse_dates=["entry_date", "exit_date"])
    except Exception:
        return 0
    if not len(prev):
        return 0
    cur = new.assign(entry_date=pd.to_datetime(new["entry_date"]), exit_date=pd.to_datetime(new["exit_date"])) if len(new) else prev.iloc[0:0]
    merged = prev[TRADE_KEY].merge(cur[TRADE_KEY], on=TRADE_KEY, how="left", indicator=True)
    return int((merged["_merge"] == "left_only").sum())


def run_one(reg, strat, panel, frames, members, src, sectors, out: Path, fstart, rehearsal: bool, idx, observed_at, shadow: bool):
    out.mkdir(parents=True, exist_ok=True)
    last = panel.dates[-1]
    cfg = Config(capital=1_000_000.0, max_positions=10, start=fstart, sectors=sectors)
    res = run_backtest(panel, strat, cfg)
    check_integrity(res)
    eq = res.equity.loc[fstart:]
    if eq.empty or not eq.index.equals(idx.index) or not np.isfinite(eq.to_numpy()).all() or (eq <= 0).any():
        raise SystemExit("Invalid or misaligned paper equity. No paper record published.")
    idx_eq = idx / idx.iloc[0] * eq.iloc[0]
    eq.rename("equity").to_csv(out / "equity.csv")
    res.trades.to_csv(out / "trades.csv", index=False)
    res.open_positions.to_csv(out / "positions.csv", index=False)
    orders = res.next_orders.assign(for_session_after=str(last.date()))
    orders.to_csv(out / "next_orders.csv", index=False)
    (out / "orders").mkdir(exist_ok=True)
    orders.to_csv(out / "orders" / f"{last.date()}.csv", index=False)
    changed = 0
    if not rehearsal:
        try:
            url = BASE + (f"/shadow/{reg['strategy']}" if shadow else "") + "/trades.csv"
            changed = restated(urlopen(url, timeout=30).read().decode(), res.trades)
        except Exception:
            changed = 0
    dd = float((eq / eq.cummax() - 1).min())
    days = (eq.index[-1] - fstart).days
    held = len(res.open_positions)
    tag = f"SHADOW VARIANT of {reg['shadow_of']} (not the registered strategy): " if shadow else ""
    md = [f"# {'REHEARSAL, NOT EVIDENCE: ' if rehearsal else ''}{tag}Paper trading: {reg['strategy']} on {reg['universe']} (NO real orders, NO broker)", "",
          f"- Start {fstart.date()}; last price date {last.date()}; {days} days elapsed; earliest review {(fstart + pd.DateOffset(months=reg['min_paper_months'])).date()}.",
          f"- Run timestamp (IST): {observed_at.isoformat()}; benchmark: actual Nifty 500 (^CRSLDX) closes, no substitution or forward filling.",
          "- Replay from registration: output is reconstructed from prices available at this run. Missed earlier publications do not count as timely frozen decisions.",
          f"- Universe: {len(panel.symbols)} of {len(members)} current members had usable price histories ({src}).",
          f"- Paper account: start {eq.iloc[0]:,.0f}, now {eq.iloc[-1]:,.0f} ({eq.iloc[-1] / eq.iloc[0] - 1:+.2%}); Nifty 500 price index over the same days {idx_eq.iloc[-1] / idx_eq.iloc[0] - 1:+.2%}.",
          f"- Largest fall so far {dd:.1%}; closed trades {len(res.trades)}; open positions {held}.",
          f"- Orders for the next session: {int((orders['side'] == 'BUY').sum())} buys, {int((orders['side'] == 'SELL').sum())} sells (next_orders.csv; frozen copy in orders/{last.date()}.csv).",
          f"- Earlier published trades that changed after a data revision: {changed}." + (" **Investigate before trusting the history.**" if changed else ""),
          "- Costs (Zerodha delivery rates), 5 bps slippage and the 2% of daily traded value limit are the backtest's. Tax is not deducted here.", "",
          "This is evidence only after 6 months; it says nothing about live trading approval (see RESEARCH_CHARTER.md)."]
    (out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return {"strategy": reg["strategy"], "start": eq.iloc[0], "now": eq.iloc[-1], "index": idx_eq.iloc[-1] / idx_eq.iloc[0] - 1, "drawdown": dd,
            "trades": len(res.trades), "open": held, "charges": float(res.trades["costs"].sum()) if len(res.trades) else 0.0, "md": "\n".join(md)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/paper")
    ap.add_argument("--warmup-from", default="2025-01-01")
    ap.add_argument("--rehearsal-from", default=None, help="TEST ONLY: replay from this earlier date; output is labelled a rehearsal")
    a = ap.parse_args(argv)
    regs = load_registrations()
    reg = regs[0][0]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fstart = pd.Timestamp(a.rehearsal_from or reg["forward_start"])
    observed_at = market_now()
    today = observed_at.tz_localize(None).normalize()
    target = expected_session(observed_at, rehearsal=bool(a.rehearsal_from))
    if today < fstart:
        (out / "summary.md").write_text(f"# Paper trading: {reg['strategy']} on {reg['universe']}\n\nNot started: forward_start is {reg['forward_start']}.\n")
        print("not started")
        return
    if target < fstart:
        raise SystemExit(f"First registered session {fstart.date()} has not reached the 18:00 IST data cutoff. No paper record published.")
    members, src = load_members(reg["universe"], out)
    sectors = read_sectors(out / "members.csv")
    panel, frames = load_panel(reg, members, a.warmup_from, today, start=fstart, target=target)
    # Validate before writing any primary or shadow ledger; all use the same observations.
    dates = forward_dates(panel, fstart, target, rehearsal=bool(a.rehearsal_from))
    raw_idx = fetch_close("^CRSLDX", a.warmup_from)
    idx = valid_index(raw_idx, dates, "Nifty 500")
    extra = raw_idx.loc[fstart:target].dropna().index.difference(dates)
    if len(extra):
        raise SystemExit(f"Stock panel missing Nifty 500 session {extra[0].date()}. No paper record published.")
    rows = []
    for k, (r, strat) in enumerate(regs):
        rows.append(run_one(r, strat, panel, frames, members, src, sectors, out if k == 0 else out / "shadow" / r["strategy"], fstart, bool(a.rehearsal_from), idx, observed_at, k > 0))
        print(rows[-1]["md"] if k == 0 else f"[shadow {r['strategy']}] account {rows[-1]['now']:,.0f}")
    cmp_ = ["# " + ("REHEARSAL, NOT EVIDENCE: " if a.rehearsal_from else "") + "Registered RSI(2) and its shadow variants (paper accounts, no real orders)", "",
            "| Strategy | Role | Account now | Return | Nifty 500 | Largest fall | Closed trades | Open | Charges |", "|---|---|---|---|---|---|---|---|---|"]
    for k, x in enumerate(rows):
        cmp_.append(f"| {x['strategy']} | {'registered' if k == 0 else 'shadow'} | {x['now']:,.0f} | {x['now'] / x['start'] - 1:+.2%} | {x['index']:+.2%} | {x['drawdown']:.1%} | {x['trades']} | {x['open']} | {x['charges']:,.0f} |")
    cmp_ += ["", "The shadows are exploratory side tests. They never feed into the registered RSI(2) record (see the Charter amendment of 2026-12-20)."]
    (out / "comparison.md").write_text("\n".join(cmp_) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
