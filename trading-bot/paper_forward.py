"""Advance the registered paper accounts one session from their published statements."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import run_paper as runner
from algo.engine import Config, run_backtest
from algo.paper_control import account_state, orders_for, require
from algo.risk_limits import SECTOR_CAP
from algo.snapshot import snapshot
from run_platform import archive_equities, archive_index, publication_history, table, timing

BOOT = pd.Timestamp("2026-12-22")
# Every CSV in the original three-account statement, including both dated baskets.
ORIGINAL = "dfd760af9fd1f6cef6077426cee2543964f156d350847d4eff52f423c21cf503"
SOURCE = "70f9668d8af00492bd5cc6d5b8190924d2a85411"
CFG = Config(capital=1_000_000., max_positions=10)


def folders(paper):
    for reg, strategy in runner.load_registrations():
        yield (paper / "shadow" / strategy.name if reg.get("shadow_of") else paper), reg, strategy


def statement(d):
    equity = pd.read_csv(d / "equity.csv", index_col=0, parse_dates=True)["equity"]
    pos, trades = table(d / "positions.csv"), table(d / "trades.csv")
    pf, basis, _, _, issues = account_state(equity, trades, pos, CFG)
    require(not issues, f"unresolved ledger problems {issues}")
    return equity, pos, trades, pf, basis


def rebase(paper):
    """Remove a disallowed, late *replay* entry, never manufacture an exit or change orders."""
    marker = paper / "opening_adjustment.json"
    if marker.exists():
        require(json.loads(marker.read_text())["original"] == ORIGINAL, "wrong opening adjustment")
        return False
    digest = snapshot(paper, [p.relative_to(paper) for p in paper.rglob("*.csv")])["data_hash"]
    require(digest == ORIGINAL, "rebase only the exact 22 Dec replay")
    sectors = runner.read_sectors(paper / "members.csv")
    result = dict(original=digest, source=SOURCE, reason="Late replay only. Pre-open orders unchanged.",
                  accounts={})
    for d, reg, _ in folders(paper):
        eq, positions, trades, pf, basis = statement(d)
        require(eq.index[-1] == BOOT and trades.empty, "unexpected prior account activity")
        used, excluded = {}, []
        # Original rows are in selection order. Never use subsequent returns to select a removal.
        for symbol, value in basis.items():
            sector = sectors[symbol]
            if used.get(sector, 0.) + value > SECTOR_CAP * eq.iloc[0]:
                excluded.append(symbol)
            else:
                used[sector] = used.get(sector, 0.) + value
        audit = dict(before=pf.equity, excluded=excluded, after=pf.equity)
        if excluded:
            remove = positions.symbol.isin(excluded)
            for r in positions[remove].itertuples():
                eq.iloc[-1] += CFG.costs.charges("BUY", basis[r.symbol]) - r.unrealised_pnl
            positions = positions[~remove]
            updated = account_state(eq, trades, positions, CFG)[0]
            require(max(used.values()) <= SECTOR_CAP * updated.equity, "remaining exposure")
            audit["after"] = updated.equity
            positions.to_csv(d / "positions.csv", index=False)
            eq.to_csv(d / "equity.csv")
            (d / "summary.md").write_text(
                f"# {reg['strategy']} corrected paper opening balance\n\n"
                f"22 December 2026 • {len(positions)} holdings • INR {updated.equity:,.2f} equity • "
                f"INR {updated.cash:,.2f} cash.\n\n"
                f"Excluded {', '.join(excluded)} from the late replay under the sector limit. "
                "No sale, performance credit or change to published orders. See opening_adjustment.json.\n")
        result["accounts"][reg["strategy"]] = audit
    marker.write_text(json.dumps(result, indent=2) + "\n")
    return True


def compare(paper):
    md = ["# Raptar paper accounts", "", "Separate paper ledgers. No broker or live orders. "
          "The corrected opening replay does not count as forward execution. See opening_adjustment.json.",
          "", "| Strategy | Through | Holdings | Cash (INR) | Equity (INR) |", "|---|---|---:|---:|---:|"]
    for d, reg, _ in folders(paper):
        eq, pos, _, pf, _ = statement(d)
        md.append(f"| {reg['strategy']} | {eq.index[-1].date()} | {len(pos)} | {pf.cash:.2f} | {pf.equity:.2f} |")
    (paper / "comparison.md").write_text("\n".join(md) + "\n")


def calendar(start, end):
    require(runner.calendar_covers(start) and runner.calendar_covers(end), "unverified calendar")
    return pd.bdate_range(start, end).difference(pd.DatetimeIndex(runner.HOLIDAYS))


def window(day, now):
    require(timing(day, [("proposed", now.isoformat())], now) == "TIMELY",
            "outside publication window, cannot publish a backdated decision")


def step(root, d, reg, strategy, panel, sectors, history, now, index):
    eq, positions, trades, pf, basis = statement(d)
    prev, today = eq.index[-1], panel.dates[-1]
    sessions = calendar(prev, today)
    require(len(sessions) == 2 and sessions[0] == prev and sessions[1] == today
            and panel.dates[-2] == prev, "expected exactly the following market session")
    frozen = d / "orders" / f"{prev.date()}.csv"
    new = d / "orders" / f"{today.date()}.csv"
    require(not new.exists() and frozen.read_bytes() == (d / "next_orders.csv").read_bytes(),
            "missing, altered or previously published basket")
    stamps = history.get(frozen.relative_to(root).as_posix(), [])
    require(timing(prev, stamps, now) == "TIMELY", "previous basket missing, late or revised")
    frame = pd.read_csv(frozen)
    orders_for(frame, prev)
    prior = d / "execution" / f"{prev.date()}.json"
    blocked = [] if prev == BOOT else json.loads(prior.read_text())["blocked"]
    active = sorted(set(basis) | set(frame.symbol))
    # Recheck continuity and refuse stale or malformed execution bars instead of forward filling.
    evidence = {}
    for sym in active:
        o, h, l, c, v = [float(getattr(panel, col).at[today,sym])
                         for col in ("open","high","low","close","volume")]
        require(np.isfinite([o,h,l,c,v]).all() and 0 < l <= min(o,c) <= max(o,c) <= h and v > 0,
                f"invalid execution bar {sym}")
        old = float(panel.close.at[prev,sym])
        expected = (positions.loc[positions.symbol.eq(sym),"last_price"].iloc[0] if sym in basis
                    else frame.loc[frame.symbol.eq(sym),"est_price"].iloc[0])
        require(abs(old-expected) <= .01 and sectors.get(sym), f"revised reference or missing sector {sym}")
        evidence[sym] = dict(open=o, close=c)
    seed = dict(cash=pf.cash, equity=pf.equity, positions=positions, blocked=blocked, orders=frame)
    cfg = Config(start=today, max_positions=10, sectors=sectors, paper_state=seed)
    result = run_backtest(panel, strategy, cfg)
    runner.check_integrity(result)
    eq.loc[today] = result.equity.iloc[-1]
    if not result.trades.empty:
        trades = pd.concat([trades, result.trades], ignore_index=True)
    updated = account_state(eq, trades, result.open_positions, cfg)[0]
    decision = result.next_orders.assign(for_session_after=str(today.date()))
    orders_for(decision, today)
    eq.to_csv(d / "equity.csv")
    trades.to_csv(d / "trades.csv", index=False)
    result.open_positions.to_csv(d / "positions.csv", index=False)
    decision.to_csv(new, index=False, mode="x")
    (d / "next_orders.csv").write_bytes(new.read_bytes())
    proof = dict(session=str(today.date()), decision=str(prev.date()), commit=stamps[0][0],
                 sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(), prices=evidence,
                 blocked=result.blocked_symbols, nifty500_close=float(index.loc[today]))
    prior.parent.mkdir(exist_ok=True)
    with (prior.parent / f"{today.date()}.json").open("x") as f:
        json.dump(proof, f, indent=2, allow_nan=False)
    (d / "summary.md").write_text(
        f"# {reg['strategy']} paper statement for {today.date()}\n\n"
        f"INR {updated.equity:,.2f} equity, INR {updated.cash:,.2f} cash, "
        f"{len(result.open_positions)} holdings, {len(decision)} estimates for the next session.\n\n"
        "Frozen prior decisions, simulated open with 5 bps slippage and delivery charges. "
        "No tax deduction or live orders. Check the integrated review for execution status.\n")


def completed_inputs(members, today, active):
    """Keep signal history and recover missing dated exchange rows without forward filling."""
    frames, benchmark = runner.download_frames(sorted(members), "2025-01-01")
    require(benchmark is not None and not benchmark.empty and active <= set(frames),
            "missing historical benchmark or active securities")
    sessions = calendar(BOOT, today)
    require(len(sessions) and sessions[-1] == today and benchmark.index.is_unique, "invalid history")
    benchmark = benchmark.loc[:today].copy()
    # Price indexes only. Retain daily source hashes alongside each frozen execution proof.
    records, values, restored, earlier = {}, {}, {}, {}
    columns = ["open", "high", "low", "close", "volume"]
    for day in sessions:
        indices, index_source = archive_index(day)
        values[day] = indices["NIFTY 500"]
        if day in benchmark.index:
            require(abs(float(benchmark.at[day, "close"]) - indices["NIFTY 50"]) <= .01,
                    f"Nifty 50 close differs from NSE on {day.date()}")
        else:
            benchmark.loc[day, "close"] = indices["NIFTY 50"]
        eq, stock_source = archive_equities(day)
        eq = eq.loc[eq.SYMBOL.isin(members)].set_index("SYMBOL")
        require(eq.index.is_unique and active <= set(eq.index), f"incomplete NSE rows on {day.date()}")
        records[str(day.date())] = dict(index=index_source, equity=stock_source, prices=indices)
        restored[str(day.date())] = []
        for symbol in sorted(set(frames) & set(eq.index)):
            frame = frames[symbol]
            require(frame.index.is_unique, "duplicate stock history")
            row = eq.loc[symbol]
            op, hi, lo, close, vol = [float(row[k]) for k in
                                     ("OPEN","HIGH","LOW","CLOSE","TOTTRDQTY")]
            if day in frame.index:
                if symbol in active and day in sessions[-2:]:
                    require(abs(float(frame.at[day,"close"])-close) <= .01 and
                            abs(float(frame.at[day,"open"])-op) <= .01,
                            f"unresolved active price or corporate action {day.date()} {symbol}")
                continue
            # Never infer an untraded row or splice missing historical data across
            # a price adjustment. Only add a traded bar on a verified matching basis.
            if not (np.isfinite([op,hi,lo,close,vol]).all() and
                    0 < lo <= min(op,close) <= max(op,close) <= hi and vol > 0):
                require(symbol not in active, f"unusable NSE bar {symbol}")
                continue
            prev = day - pd.offsets.BDay(1)
            while prev in runner.HOLIDAYS:
                prev -= pd.offsets.BDay(1)
            if prev not in frame.index:
                require(symbol not in active, f"no reference price for {symbol}")
                continue
            if prev not in earlier:
                raw, src = archive_equities(prev)
                earlier[prev] = raw.set_index("SYMBOL")
                records[str(day.date())]["reference"] = src
            ref = earlier[prev]
            if (symbol not in ref.index or not ref.index.is_unique or
                    not abs(float(ref.at[symbol, "CLOSE"])-float(frame.at[prev, "close"])) <= .01):
                require(symbol not in active, f"unresolved adjustment for {symbol}")
                continue
            frame.loc[day, columns] = [op, hi, lo, close, vol]
            frames[symbol] = frame.sort_index()
            restored[str(day.date())].append(symbol)
        earlier[day] = eq
    print("Verified NSE sessions and restored equity counts", {k:len(v) for k,v in restored.items()})
    return (frames, benchmark.sort_index()), pd.Series(values).sort_index(), dict(files=records, restored=restored)


def main(root):
    paper = root / "reports/paper"
    now = runner.market_now()
    today = runner.expected_session(now)
    history = publication_history(root)
    changed = rebase(paper)
    last = {statement(d)[0].index[-1] for d, _, _ in folders(paper)}
    require(len(last) == 1, "account sessions differ")
    if last == {today}:
        if changed:
            compare(paper)
        print("Decisions already published. No replacement or additional execution.")
        return
    window(today, now)
    require(len(calendar(next(iter(last)), today)) == 2, "missed session requires separate recovery")
    reg = runner.load_registration()[0]
    members, _ = runner.load_members(reg["universe"], paper)
    sectors = {s:v for s,v in runner.read_sectors(paper / "members.csv").items()
               if v.lower() not in ("unknown", "nan", "none")}
    require(len(members) == len(sectors) == 500, "incomplete or ambiguous sector map")
    active = set()
    for d, _, _ in folders(paper):
        active.update(statement(d)[4])
        active.update(pd.read_csv(d / "next_orders.csv").symbol)
    source, official_index, provenance = completed_inputs(members, today, active)
    panel, _ = runner.load_panel(reg, members, "2025-01-01", today, start=BOOT, target=today, source=source)
    dates = runner.forward_dates(panel, BOOT, today)
    idx = runner.valid_index(official_index, dates, "Nifty 500")
    audit = paper / "execution"
    audit.mkdir(exist_ok=True)
    with (audit / f"sources-{today.date()}.json").open("x") as out:
        json.dump(provenance, out, indent=2, allow_nan=False)
    for d, r, strategy in folders(paper):
        step(root, d, r, strategy, panel, sectors, history, now, idx)
    compare(paper)
    window(today, runner.market_now())


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
