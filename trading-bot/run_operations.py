"""Read-only watchdog for the registered paper statements. Never submits orders."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from algo.engine import Config
from algo.paper_control import (account_state, match_money, orders_for, positive, reconcile,
                                require, sector_status, verify_execution)
from algo.risk_gate import Limits
from algo.risk_limits import SECTOR_CAP, STOCK_CAP
from paper_forward import BOOT, calendar
from paper_journal import Journal, encode, stress
from run_paper import expected_session, load_registrations, market_now
from run_platform import TZ, git, publication_history, table, timing

MODES = ("OBSERVE", "REDUCE_ONLY", "HALT")
REMOTE = "https://github.com/TheRaptar/Automated-video-creation-.git"


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def freshness(day, now):
    target = expected_session(now)
    if target == day:
        return "CURRENT"
    require(day < target and len(calendar(day, target)) == 2, "unexpected session or backlog")
    # Alert four hours before the publication deadline. Never treat a pending report as current.
    stamp = now.tz_convert(TZ)
    warning = stamp + pd.Timedelta(hours=4)
    if timing(target, [("clock", warning.isoformat())], warning) == "TIMELY":
        return "WAITING"
    return "OVERDUE"


def preview(orders, pf, risk, sectors, cfg):
    """Reserve buys together at +50 bps. Never spend a planned sale."""
    used = {s: max(w, risk["marked"][s]) * pf.equity for s, w in risk["cost"].items()}
    cash, count, warnings, drag = pf.cash, len(pf.positions), [], 0.
    if len(orders) > Limits().max_orders_per_day:
        warnings.append("order count")
    if pf.equity <= pf.day_start_equity * (1 - Limits().max_daily_loss_pct):
        warnings.append("daily loss")
    for o in orders:
        if o.qty <= 0 or o.symbol not in sectors:
            warnings.append(f"{o.symbol} size or sector")
        if o.side == "SELL":
            require(0 < o.qty <= pf.positions.get(o.symbol, 0), "uncovered sale")
            continue
        value = o.qty * o.price * 1.005
        fee = cfg.costs.charges("BUY", value) if value else 0
        drag += fee + o.qty * o.price * .005
        cash -= value + fee
        count += 1
        sector = sectors.get(o.symbol)
        used[sector] = used.get(sector, 0.) + value
        stressed = pf.equity - drag
        if o.symbol in pf.positions or value > STOCK_CAP * stressed or count > cfg.max_positions:
            warnings.append(f"{o.symbol} concentration or slots")
        if max(used.values()) > SECTOR_CAP * stressed:
            warnings.append(f"{o.symbol} projected sector")
        if cash < cfg.cash_buffer * pf.equity:
            warnings.append("cash buffer")
    return dict(warnings=warnings, estimates=[(o.side, o.symbol, o.qty) for o in orders])


def audit(root, reg, history, now, sectors):
    name = reg["strategy"]
    base = root / "reports/paper"
    folder = base / "shadow" / name if reg.get("shadow_of") else base
    eq = pd.read_csv(folder / "equity.csv", index_col=0, parse_dates=True)["equity"]
    start, last = pd.Timestamp(reg["forward_start"]), eq.index[-1]
    require(eq.index.equals(calendar(start, last)) and last > BOOT, "incomplete session series")
    cfg = Config(capital=1_000_000., max_positions=10, start=start)
    pos, trades = table(folder / "positions.csv"), table(folder / "trades.csv")
    pf, _, fees, fills, issues = account_state(eq, trades, pos, cfg)
    require(not issues, f"{name} {issues}")
    risk = sector_status(pos, sectors, pf.equity)
    require(risk["status"] == "PASS", f"{name} sector risk {risk}")
    adjustment = base / "opening_adjustment.json"
    require(len(history.get(adjustment.relative_to(root).as_posix(), [])) == 1, "adjustment history")
    match_money(json.loads(adjustment.read_text())["accounts"][name]["after"], eq.at[BOOT], "adjustment")

    prices = {}
    for frame in (pos, trades):
        for r in frame.itertuples():
            prices[pd.Timestamp(r.entry_date), "BUY", r.symbol] = float(r.entry_price)
            if hasattr(r, "exit_date"):
                prices[pd.Timestamp(r.exit_date), "SELL", r.symbol] = float(r.exit_price)

    cash, held, checkpoints = cfg.capital, {}, {}
    chain = digest([adjustment.read_text(), name, sectors])
    for day in eq.index[eq.index >= BOOT]:
        key = str(day.date())
        frozen = folder / "orders" / f"{key}.csv"
        revisions = history.get(frozen.relative_to(root).as_posix(), [])
        require(timing(day, revisions, now) == "TIMELY", f"{name} {key} decision publication")
        orders = orders_for(pd.read_csv(frozen), day)
        actual = fills.get(day, {})
        events = [(name, f"{s}/{sym}", sym, s, n, prices[day, s, sym])
                  for (s, sym), n in sorted(actual.items())]
        for _, _, sym, side, qty, px in events:
            sign = 1 if side == "BUY" else -1
            held[sym] = held.get(sym, 0) + sign * qty
            require(held[sym] >= 0, "negative position")
            if held[sym] == 0:
                del held[sym]
            cash -= sign * qty * px + cfg.costs.charges(side, qty * px)
        require(cash >= -.01, "negative cash")
        statement = ""
        if day > BOOT:
            path = folder / "execution" / f"{key}.json"
            require(history.get(path.relative_to(root).as_posix()) == revisions,
                    f"{name} {key} statement publication")
            planned = orders_for(pd.read_csv(previous), prev)
            diff = reconcile(planned, actual)
            require(diff["exact_nonempty"] or (not actual and not planned),
                    f"{name} {key} reconciliation {diff}")
            result = verify_execution(path, prev, day, commit, previous, actual,
                                      {k: prices[(day,) + k] for k in actual}, {}, cfg, False)
            require(result in ("PASS", "NO_TRADES"), f"{name} {key} {result}")
            statement = path.read_text()
            bars = json.loads(statement)["prices"]
            value = sum(n * positive(bars[s]["close"]) for s, n in held.items())
            match_money(cash + value, eq.at[day], f"{name} {key} marked equity")
            if day == last:
                for row in pos.itertuples():
                    match_money(bars[row.symbol]["close"], row.last_price, "holding close")
                execution = "TRANSITION" if prev == BOOT else ("LEDGER_MATCH" if actual else "NO_TRADES")
                drag = {str(b): round(sum(stress(s, n, bars[sym]["open"], b)
                                          for (s, sym), n in actual.items()), 2) for b in (5, 10, 25, 50)}
        chain = digest([chain, revisions, frozen.read_text(), statement, round(float(eq.at[day]), 2),
                        [(a, i, sym, side, n, round(px, 8)) for a, i, sym, side, n, px in events]])
        checkpoints[key] = chain
        prev, previous, commit = day, frozen, revisions[0][0]
    require(held == pf.positions and frozen.read_bytes() == (folder / "next_orders.csv").read_bytes(),
            "positions or latest decisions differ")
    match_money(cash, pf.cash, "rebuilt cash")
    record = dict(session=key, execution=execution, fills=len(events), equity=round(pf.equity, 2),
                  cash=round(cash, 2), cumulative_fees=round(fees, 2),
                  daily_pnl=round(float(eq.iloc[-1] - eq.iloc[-2]), 2),
                  daily_pct=round((eq.iloc[-1] / eq.iloc[-2] - 1) * 100, 4),
                  since_start_pct=round((eq.iloc[-1] / eq.iloc[0] - 1) * 100, 4),
                  max_drawdown_pct=round((eq / eq.cummax() - 1).min() * 100, 4),
                  sector=risk, extra_cost_inr=drag, published=revisions[0][1],
                  next_preview=preview(orders, pf, risk, sectors, cfg))
    return record, events, checkpoints


def inspect(root, history, now, journal, override="", head=None):
    members = pd.read_csv(root / "reports/paper/members.csv")
    require(members.Symbol.is_unique and members.Symbol.notna().all(), "ambiguous members")
    sectors = {r.Symbol: str(r.Industry).strip() for r in members.itertuples()
               if str(r.Industry).strip().lower() not in ("", "none", "nan", "unknown")}
    regs = [reg for reg, _ in load_registrations()]
    names = [reg["strategy"] for reg in regs]
    require(names == ["rsi2", "rsi2_timestop", "rsi2_sectorcap"], "unexpected accounts")
    accounts, events, chains = {}, [], {}
    for reg in regs:
        name = reg["strategy"]
        accounts[name], batch, chains[name] = audit(root, reg, history, now, sectors)
        events.extend(batch)
    day = accounts[names[0]]["session"]
    require(all(a["session"] == day for a in accounts.values()), "split statements")
    health = freshness(pd.Timestamp(day), now)
    fingerprints = {d: digest([chains[n][d] for n in names]) for d in chains[names[0]]}
    mode = max(journal.mode(), override or "OBSERVE", key=MODES.index)
    if head:
        require(head == git(root, "rev-parse", "HEAD") and
                not git(root, "status", "--porcelain", "--", "reports/paper"), "reports changed during scan")
    receipt = journal.save(day, fingerprints[day], accounts, events, fingerprints)
    for a in accounts.values():
        info = a["next_preview"]
        reduce = mode == "REDUCE_ONLY" or info["warnings"]
        for side, symbol, qty in info.pop("estimates"):
            hold = mode == "HALT" or health != "CURRENT" or (side == "BUY" and reduce)
            info.setdefault("orders", []).append([side, symbol, qty, "HOLD" if hold else "OBSERVE_ONLY"])
    return dict(health=health, mode=mode, journal=receipt, checked=now.isoformat(), accounts=accounts,
                evidence="STORED_PAPER_ONLY", depth="UNAVAILABLE", independent_credit=False)


def sync(state):
    """Maintain a dedicated public reports clone, fast-forward only."""
    folder = state / "reports-cache"
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    if not folder.exists():
        with tempfile.TemporaryDirectory(dir=state) as tmp:
            staged = Path(tmp) / "initial"
            subprocess.run(["git", "clone", "--single-branch", "--no-tags", "--branch",
                            "workflow-reports", REMOTE, str(staged)], check=True, timeout=100, env=env)
            staged.rename(folder)
    require(git(folder, "remote", "get-url", "origin") == REMOTE
            and git(folder, "branch", "--show-current") == "workflow-reports"
            and not git(folder, "status", "--porcelain"), "unexpected reports cache")
    subprocess.run(["git", "-C", str(folder), "pull", "--ff-only", "--no-recurse-submodules",
                    "origin", "workflow-reports"], check=True, timeout=100, env=env, stdout=sys.stderr)
    require(git(folder, "rev-parse", "HEAD") == git(folder, "rev-parse", "FETCH_HEAD"), "local changes")
    return folder


def write_status(state, result):
    tmp = state / "status.tmp"
    tmp.write_text(encode(result) + "\n")
    tmp.replace(state / "status.json")


def check_health(state, now):
    saved = json.loads((state / "status.json").read_text())
    age = (now - pd.Timestamp(saved["checked"])).total_seconds()
    require(0 <= age <= 900 and saved["health"] in ("CURRENT", "WAITING")
            and saved["mode"] != "HALT", "stale or unhealthy paper monitor")
    return saved


def run(args):
    state = args.state_dir.resolve()
    state.mkdir(mode=0o700, exist_ok=True, parents=True)
    with (state / "writer.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.health:
            return check_health(state, market_now())
        try:
            journal = Journal(state / "operations.sqlite")
            if args.set_mode:
                journal.control(args.set_mode, args.reason)
                result = dict(health="RECHECK_REQUIRED", mode=journal.mode(), checked=market_now().isoformat())
            else:
                root = sync(state) if args.sync else args.reports_repo.resolve()
                head = git(root, "rev-parse", "HEAD")
                history = publication_history(root)
                result = inspect(root, history, market_now(), journal, os.getenv("RAPTAR_PAPER_MODE", ""), head)
                result["reports_commit"] = head
            write_status(state, result)
            return result
        except Exception as exc:
            write_status(state, dict(health="ERROR", mode="HALT", checked=market_now().isoformat(),
                                     error=str(exc)))
            raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-dir", required=True, type=Path)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--reports-repo", type=Path)
    action.add_argument("--sync", action="store_true")
    action.add_argument("--health", action="store_true")
    action.add_argument("--set-mode", choices=MODES)
    p.add_argument("--reason", default="")
    args = p.parse_args()
    result = run(args)
    print(encode(result))
    if not args.set_mode and (result["health"] == "OVERDUE" or result["mode"] == "HALT"):
        sys.exit(1)


if __name__ == "__main__":
    main()
