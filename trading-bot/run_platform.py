"""Raptar daily controls. Audit a Git checkout of workflow-reports, read only."""
from __future__ import annotations

import argparse
import hashlib
import io
import math
from concurrent.futures import ThreadPoolExecutor
import requests
import json
from pathlib import Path
import subprocess
import tempfile

import pandas as pd

from algo.acceptance import paper_gate
from algo.data import download_frames
from algo.engine import Config
from algo.ledger import trial_count
from algo.paper_control import (account_state, market_observation, orders_for,
                                reconcile, require, review_basket, sector_status, verify_execution)
from algo.snapshot import snapshot
from run_paper import HOLIDAYS, calendar_covers, expected_session, load_registrations, market_now

ROOT = Path(__file__).resolve().parent
AUDIT = "quant_data/51035509028-1"
PIN = "8224da1c990ecb5f4137d21778f7b44b51506c4e99bcdc93c5b8838c8d15958a"
TZ = "Asia/Kolkata"


def research_status(folder):
    """Verify the exact existing audit. This run cannot approve new strategy tests."""
    manifest = json.loads((folder / "snapshot.json").read_text())
    expected = snapshot(folder, [f["path"] for f in manifest["files"]])
    require(expected == manifest and expected["data_hash"] == PIN, "research snapshot changed")
    coverage = pd.read_csv(folder / "q1_coverage.csv").set_index("ticker")
    sample = pd.read_csv(folder / "q1_nse_sample.csv", parse_dates=["date"])
    # NSE/CML/42873 and 42888. Compare in post-split units on BOTH sides of the change.
    bad = []
    for symbol, ratio in (("NIFTYBEES.NS", 10), ("GOLDBEES.NS", 100)):
        x = sample[sample.ticker.eq(symbol)].set_index("date")
        for date in pd.date_range("2019-12-18", "2019-12-20"):
            row = x.loc[date]
            scale = ratio if date < pd.Timestamp("2019-12-19") else 1
            if (row.nse_status != "ok" or not row.nse_raw_ohlc_valid or
                    not abs(row.nse_raw_close / scale - row.yahoo_close) <= .005):
                bad.append([symbol, str(date.date())])
    events = pd.read_csv(folder / "r1_event_checks.csv")
    return dict(audit=AUDIT, data_hash=PIN, ledger_trial_count=trial_count(),
                Q1=dict(status="BLOCKED", split_window_exceptions=bad,
                        invalid_rows=coverage.invalid_rows.astype(int).to_dict(),
                        needs=["verified TRI and distributions", "raw trading units", "dated fees and tax"]),
                Q2=dict(status="BLOCKED", unresolved_event_candidates=len(events),
                        needs=["point-in-time constituents", "independent prices and entitlements"]),
                Q3=dict(status="WAITING", needs=["Q1 recorded", "point-in-time breadth"]))


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def publication_history(root):
    """Commit timestamps are the earliest *observed* publication, never a backdated filename."""
    require(git(root, "rev-parse", "--is-shallow-repository") == "false", "full report history required")
    require(not git(root, "status", "--porcelain", "--", "reports/paper"), "dirty paper inputs")
    log = git(root, "log", "--reverse", "--format=@%H %cI", "--name-only", "--",
              "reports/paper")
    history = {}
    for line in log.splitlines():
        if line.startswith("@"):
            revision, stamp = line[1:].split()
        elif (("/orders/" in line and line.endswith(".csv"))
              or ("/execution/" in line and line.endswith(".json"))
              or line == "reports/paper/opening_adjustment.json"):
            history.setdefault(line, []).append((revision, stamp))
    return history


def timing(day, changes, as_of):
    if not changes:
        return "MISSING"
    if len(changes) != 1:
        return "REVISED"
    stamp = pd.Timestamp(changes[0][1]).tz_convert(TZ)
    next_day = day + pd.Timedelta(days=1)
    while next_day.weekday() >= 5 or next_day in HOLIDAYS:
        next_day += pd.Timedelta(days=1)
    if not (calendar_covers(day) and calendar_covers(next_day)) or day.weekday() >= 5 or day in HOLIDAYS:
        return "UNVERIFIED_CALENDAR"
    if stamp > as_of or stamp < day.tz_localize(TZ) + pd.Timedelta(hours=18):
        return "INVALID_TIME"
    return "TIMELY" if stamp < next_day.tz_localize(TZ) + pd.Timedelta(hours=9) else "LATE"


def table(path):
    # The unmodified runner writes one newline for an empty trades/positions frame.
    return pd.DataFrame() if path.read_bytes() in (b"\n", b"\r\n") else pd.read_csv(path)


def account(root, reg, history, as_of, sectors, quotes, stop):
    name = reg["strategy"]
    folder = root / "reports/paper"
    if reg.get("shadow_of"):
        folder = folder / "shadow" / name
    equity = pd.read_csv(folder / "equity.csv", index_col=0, parse_dates=True)["equity"]
    start = pd.Timestamp(reg["forward_start"])
    require(len(equity) and equity.index[0] == start, "wrong start or rehearsal")
    last = equity.index[-1]
    target = expected_session(as_of)
    require(last <= target, "future paper session")
    cfg = Config(capital=1_000_000., max_positions=10, start=start)
    positions, trades = table(folder / "positions.csv"), table(folder / "trades.csv")
    pf, basis, fees, fills, issues = account_state(equity, trades, positions, cfg)
    risk = sector_status(positions, sectors, pf.equity)
    if risk["status"] != "PASS":
        issues.append("sector compliance failed on cost, marked value or missing classification")
    prices = {}
    for frame in (positions, trades):
        for row in frame.itertuples():
            prices.setdefault(pd.Timestamp(row.entry_date), {})["BUY", row.symbol] = row.entry_price
            if hasattr(row, "exit_date"):
                prices.setdefault(pd.Timestamp(row.exit_date), {})["SELL", row.symbol] = row.exit_price
    if last != target:
        issues.append(f"stale record through {last.date()}, expected {target.date()}")
    sessions = pd.bdate_range(start, last).difference(pd.DatetimeIndex(HOLIDAYS))
    calendar_ok = calendar_covers(start) and calendar_covers(last) and sessions.equals(equity.index)
    if not calendar_ok:
        issues.append("calendar coverage unverified")
    freeze = stop or bool(issues)
    evidence, count = [], 0
    forward = "PENDING" if last <= pd.Timestamp("2026-12-22") else "MISSING"
    adjusted = (root / "reports/paper/opening_adjustment.json").exists()
    adjustment = history.get("reports/paper/opening_adjustment.json", [])
    transition = timing(pd.Timestamp("2026-12-22"), adjustment, as_of) if adjusted else "ABSENT"
    if adjusted:
        issues.append("22 Dec opening replay corrected, no forward credit")
        if transition != "TIMELY":
            issues.append(f"22 Dec opening balance {transition}, 23 Dec transition only")
    latest = folder / "next_orders.csv"
    orders = orders_for(pd.read_csv(latest), last)
    for i, day in enumerate(equity.index):
        path = folder / "orders" / f"{day.date()}.csv"
        revisions = history.get(path.relative_to(root).as_posix(), [])
        status = timing(day, revisions, as_of) if path.is_file() else "MISSING"
        record = dict(session=str(day.date()), status=status, publications=revisions)
        if status != "TIMELY":
            issues.append(f"{day.date()} {status}")
            freeze |= day == last
        if path.is_file():
            planned = orders_for(pd.read_csv(path), day)
            if day == last:
                require(path.read_bytes() == latest.read_bytes(), "latest decisions differ from frozen copy")
            else:
                comparison = reconcile(planned, fills.get(equity.index[i + 1], {}))
                record.update(comparison)
                if comparison["unexpected"] or comparison["unfilled"] or comparison["quantity_drift"]:
                    issues.append(f"{day.date()} fill differences")
                following = equity.index[i + 1]
                if not calendar_ok or status != "TIMELY":
                    outcome = "INELIGIBLE"
                elif not planned and not fills.get(following):
                    outcome = "NO_TRADES"
                elif not comparison["exact_nonempty"]:
                    outcome = "FILL_MISMATCH"
                else:
                    outcome = verify_execution(folder / "execution" / f"{following.date()}.json",
                              day, following, revisions[0][0], path, fills[following],
                              prices.get(following, {}), quotes, cfg, following == last)
                    if outcome == "PASS" and adjusted:
                        # Frozen instructions by themselves cannot certify the opening statement.
                        execution = folder / "execution" / f"{following.date()}.json"
                        next_file = folder / "orders" / f"{following.date()}.csv"
                        proof_changes = history.get(execution.relative_to(root).as_posix(), [])
                        basket_changes = history.get(next_file.relative_to(root).as_posix(), [])
                        if (len(proof_changes) != 1 or proof_changes != basket_changes
                                or timing(following, proof_changes, as_of) != "TIMELY"):
                            outcome = "UNVERIFIED_PUBLICATION"
                        elif day == pd.Timestamp("2026-12-22") and transition != "TIMELY":
                            outcome = "TRANSITION"
                    # Keep the original exact-match diagnostic for legacy reports only.
                    if outcome == "PASS" or (not adjusted and day < pd.Timestamp("2026-12-22")):
                        count += 1
                record["execution"] = outcome
                if following == last and day >= pd.Timestamp("2026-12-22"):
                    forward = outcome
                    if forward not in ("PASS", "NO_TRADES", "TRANSITION"):
                        issues.append(f"next-session execution {forward}")
                        freeze = True
        evidence.append(record)
    for row in positions.itertuples(index=False):
        q = quotes.get(row.symbol)
        if q and abs(q.last_price - row.last_price) > .01:
            issues.append(f"{row.symbol} mark differs from recorded close")
            freeze = True
    age = (last.year - start.year) * 12 + last.month - start.month
    age -= int(start + pd.DateOffset(months=age) > last)
    # Past timing exceptions stay attached to the affected session only.
    preview = review_basket(orders, pf, basis, sectors, quotes, cfg, freeze=freeze)
    gate = paper_gate(age, count, tracking_ok=None)
    return dict(strategy=name, role="shadow" if reg.get("shadow_of") else "primary",
                through=str(last.date()), equity=pf.equity, cash=pf.cash, fees=fees,
                positions=pf.positions, issues=issues, publications=evidence,
                opening_adjustment_timing=transition, sector_check=risk, publication=evidence[-1]["status"], execution=forward,
                verified_rebalances=count, gate8=vars(gate), basket=preview)


def load_quotes(symbols, day):
    """Use exactly the last 20 completed sessions, never a newer intraday row."""
    if not symbols:
        return {}, []
    if not calendar_covers(day) or day.weekday() >= 5 or day in HOLIDAYS:
        return {}, ["unverified target session"]
    start = day - pd.Timedelta(days=60)
    sessions = pd.bdate_range(start, day).difference(pd.DatetimeIndex(HOLIDAYS))[-20:]
    if len(sessions) != 20 or not calendar_covers(sessions[0]):
        return {}, ["unverified 20-session calendar"]
    # A separate fresh request avoids reusing an incomplete bounded response.
    # Both attempts must contain the exact requested index and equity dates.
    problems = []
    for end in (str((day + pd.Timedelta(days=1)).date()), None):
        with tempfile.TemporaryDirectory() as cache:
            frames, ref = download_frames(sorted(symbols), str(start.date()), end=end, cache_dir=cache)
        span = "empty" if ref is None or ref.empty else str(ref.index[-1].date())
        print(f"Market refresh end={end}, required={day.date()}, last index row={span}")
        if ref is None or ref.empty or not ref.index.is_unique or not ref.index.is_monotonic_increasing:
            problems.append("missing or ambiguous Nifty 50 history")
            continue
        ref = ref.loc[sessions[0]:day]
        if not ref.index.equals(sessions):
            diff = [str(t.date()) for t in sessions.symmetric_difference(ref.index)]
            problems.append(f"Nifty 50 calendar mismatch through {span} {diff}")
            print(problems[-1])
            continue
        closes = pd.to_numeric(ref["close"], errors="coerce")
        if not (closes.gt(0) & closes.lt(float("inf"))).fillna(False).all():
            problems.append("invalid Nifty 50 close")
            continue
        quotes, missing = {}, []
        for sym in sorted(symbols):
            try:
                quotes[sym] = market_observation(frames[sym].loc[:day], sessions)
            except (KeyError, ValueError, TypeError):
                missing.append(sym)
        if not missing or end is None:
            return quotes, missing
        problems.extend(missing)
    return {}, problems


def exchange_indices(raw, day):
    """Require the exact NSE cash-market price index rows. These are not total returns."""
    rows = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig")
    rows.columns = rows.columns.str.strip()
    out = {}
    for name in ("NIFTY 50", "NIFTY 500"):
        matched = rows.loc[rows["Index Name"].astype(str).str.strip().str.upper().eq(name)]
        require(len(matched) == 1, f"missing or duplicate {name}")
        row = matched.iloc[0]
        stamp = str(row["Index Date"]).strip().upper()
        require(stamp in {day.strftime(fmt).upper() for fmt in
                          ("%d-%m-%Y", "%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d")}, f"wrong index date {stamp}")
        op, hi, lo, close = [float(row[field]) for field in
                             ("Open Index Value", "High Index Value", "Low Index Value", "Closing Index Value")]
        require(0 < lo <= min(op, close) <= max(op, close) <= hi < math.inf
                and all(map(math.isfinite, [op, hi, lo, close])), f"invalid {name}")
        out[name] = close
    return out


def archive_bytes(path):
    from run_history_probe import HOSTS, UA
    for host in HOSTS:
        try:
            resp = requests.get(host + path, headers=UA, timeout=20)
            resp.raise_for_status()
            if resp.content and not resp.content.lstrip().startswith(b"<"):
                return resp.content, dict(url=host + path, sha256=hashlib.sha256(resp.content).hexdigest())
        except requests.RequestException:
            continue
    raise ValueError(f"exchange file unavailable {path}")


def archive_index(day):
    raw, source = archive_bytes(f"/content/indices/ind_close_all_{day:%d%m%Y}.csv")
    return exchange_indices(raw, day), source


def archive_equities(day):
    from run_quant_data_feasibility import UDIFF, parse_udiff
    data, source = archive_bytes(UDIFF.format(date=day.strftime("%Y%m%d")).split(".com", 1)[1])
    frame = parse_udiff(data, day)
    eq = frame.loc[frame.SERIES.astype(str).str.strip().eq("EQ")].copy()
    eq["SYMBOL"] = eq.SYMBOL.astype(str).str.strip()
    return eq, source


def exchange_quotes(symbols, day):
    """Independent daily evidence. One official cash bhavcopy per required session for all accounts."""
    sessions = pd.bdate_range(day - pd.Timedelta(days=60), day).difference(pd.DatetimeIndex(HOLIDAYS))[-20:]
    require(len(sessions) == 20 and sessions[-1] == day and calendar_covers(sessions[0]) and calendar_covers(day),
            "unverified exchange calendar")
    indices, index_file = archive_index(day)
    print(f"NSE price index closes {day.date()} {indices}")
    def read_day(d):
        eq, source = archive_equities(d)
        subset = eq[eq.SYMBOL.isin(symbols)].set_index("SYMBOL")
        require(subset.index.is_unique and set(subset.index) == set(symbols),
                f"missing or duplicate NSE equity on {d.date()}")
        return subset, source
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(read_day, sessions))
    quotes = {}
    for name in sorted(symbols):
        bars = pd.DataFrame([frame.loc[name, ["OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY"]].tolist()
                             for frame, _ in records], index=sessions,
                            columns=["open", "high", "low", "close", "volume"])
        quotes[name] = market_observation(bars, sessions)
    print(f"Verified {len(quotes)} NSE equities on all {len(sessions)} sessions")
    return quotes, dict(indices=indices, index_file=index_file,
                        bhavcopies={str(d.date()):row[1] for d,row in zip(sessions,records)})


def build(root, as_of, *, refresh=False, stop=False):
    root = Path(root).resolve()
    history = publication_history(root)
    reports = root / "reports"
    research = research_status(reports / AUDIT)
    regs = load_registrations()
    require(len(regs) == 3 and [reg["strategy"] for reg, _ in regs] ==
            ["rsi2", "rsi2_timestop", "rsi2_sectorcap"], "unexpected registered accounts")
    members = pd.read_csv(reports / "paper/members.csv")
    require(members.Symbol.is_unique and members.Symbol.notna().all(), "duplicate or absent members")
    sectors = {row.Symbol: str(row.Industry).strip() for row in members.itertuples()
               if pd.notna(row.Industry) and str(row.Industry).strip().lower() not in ("", "nan", "unknown")}
    paths, active = [Path("paper/members.csv")], set()
    if (reports / "paper/opening_adjustment.json").exists():
        paths.append(Path("paper/opening_adjustment.json"))
    for reg, strategy in regs:
        require(strategy.params() == reg["params"] and reg["universe"] == "nifty500"
                and bool(reg.get("shadow_of")) == (strategy.name != "rsi2"), "registration mismatch")
        rel = Path("paper") if not reg.get("shadow_of") else Path("paper/shadow") / strategy.name
        paths.extend(rel / f for f in ("equity.csv", "positions.csv", "trades.csv", "next_orders.csv"))
        paths.extend(p.relative_to(reports) for p in (reports / rel / "orders").glob("*.csv"))
        paths.extend(p.relative_to(reports) for p in (reports / rel / "execution").glob("*.json"))
        trades = table(reports / rel / "trades.csv")
        if len(trades):
            # Ledger rows can mix date-only and midnight timestamp strings.
            active.update(trades.loc[trades.exit_date.map(pd.Timestamp).eq(expected_session(as_of)), "symbol"])
        for f in ("positions.csv", "next_orders.csv"):
            active.update(table(reports / rel / f).get("symbol", []))
    require(len(active) <= 60 and active <= set(members.Symbol), "unknown or excessive active universe")
    quotes, missing = {}, sorted(active)
    source, secondary = {}, []
    if refresh:
        # Source of record is the dated exchange archive. Never combine bars or fill a missing date.
        import zipfile
        day = expected_session(as_of)
        try:
            quotes, source = exchange_quotes(active, day)
            missing = []
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
            missing.append(f"NSE archive unavailable ({type(exc).__name__} {str(exc)[:150]})")
        try:
            check, secondary = load_quotes(active, day)
            for sym in sorted(quotes.keys() & check.keys()):
                if (abs(quotes[sym].open_price-check[sym].open_price) > .01 or
                        abs(quotes[sym].last_price-check[sym].last_price) > .01):
                    missing.append(f"{sym} provider disagreement")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            secondary = [f"secondary check unavailable ({type(exc).__name__})"]
    accounts = [account(root, r, history, as_of, sectors, quotes, stop) for r, _ in regs]
    require(len({a["through"] for a in accounts}) == 1, "inconsistent account sessions")
    return dict(schema=1, mode="PAPER_REVIEW_ONLY", live_enabled=False, new_exposure_stop=stop,
                as_of=as_of.isoformat(), expected_session=str(expected_session(as_of).date()),
                reports_commit=git(root, "rev-parse", "HEAD"), paper_inputs=snapshot(reports, paths),
                code_commit=git(ROOT, "rev-parse", "HEAD"),
                rules=snapshot(ROOT, ["registry/hypotheses.json", "research/ledger.csv", "RESEARCH_CHARTER.md"]),
                research=research, accounts=accounts, market_checks=dict(requested=refresh,
                nse=source, secondary_gaps=secondary, unavailable=missing, observations={s: vars(q) for s, q in quotes.items()}))


def summary(result):
    lines = ["# Raptar daily review", "", "Paper only. Live execution disabled.",
             f"Required session {result['expected_session']} • reports commit {result['reports_commit']}",
             "", "| Account | Through | Holdings | Cash (INR) | Fees (INR) | Exact timely rebalances | Gate 8 |",
             "|---|---|---:|---:|---:|---:|---|"]
    for a in result["accounts"]:
        lines.append(f"| {a['strategy']} | {a['through']} | {len(a['positions'])} | {a['cash']:.2f} | "
                     f"{a['fees']:.2f} | {a['verified_rebalances']} | {a['gate8']['status']} |")
    lines += ["", "| Account | Financials at cost | Financials marked | All sectors | Publication | Last execution |",
              "|---|---:|---:|---|---|---|"]
    for a in result["accounts"]:
        r = a["sector_check"]
        lines.append(f"| {a['strategy']} | {r['cost'].get('Financial Services', 0):.3%} | "
                     f"{r['marked'].get('Financial Services', 0):.3%} | {r['status']} | "
                     f"{a['publication']} | {a['execution']} |")
    for a in result["accounts"]:
        issues = a["issues"] + a["basket"]["issues"]
        lines.extend(["", f"**{a['strategy']}** • {a['basket']['held_for_review']} of "
                      f"{len(a['basket']['orders'])} estimates held. " + " / ".join(issues[:6])])
    r = result["research"]
    lines += ["", f"Research audit {r['audit']}. Q1 blocked with {len(r['Q1']['split_window_exceptions'])} "
              f"split-window exceptions. Q2 blocked with {r['Q2']['unresolved_event_candidates']} "
              "unresolved candidates. Q3 awaits Q1.", "",
              "Evidence gaps remain visible. No tracking band has been verified. No capital allocation or orders.",
              "Secondary provider gaps • " + (", ".join(result["market_checks"]["secondary_gaps"]) or "none"),
              "Market checks pending or unavailable • " + (", ".join(result["market_checks"]["unavailable"]) or "none")]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reports-repo", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--refresh", action="store_true", help="Check marks and turnover with free EOD data")
    p.add_argument("--stop", action="store_true", help="Suspend all exposure increases in the preview")
    args = p.parse_args()
    result = build(args.reports_repo, market_now(), refresh=args.refresh, stop=args.stop)
    content = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    md = summary(result)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "review.json").write_text(content + "\n")
    (args.out / "summary.md").write_text(md)
    print(md)
    if any(a["through"] != result["expected_session"] for a in result["accounts"]):
        raise SystemExit("Stale paper session. Review retained. No promotion.")
    if args.refresh and (result["market_checks"]["unavailable"] or
                         any("mark differs" in issue for a in result["accounts"] for issue in a["issues"])):
        raise SystemExit("Missing or inconsistent market data. Review retained.")
    if any(a["sector_check"]["status"] != "PASS" or a["publication"] != "TIMELY"
           or a["execution"] not in {"PENDING", "PASS", "NO_TRADES", "TRANSITION"} for a in result["accounts"]):
        raise SystemExit("Paper control exception. Review retained. No promotion.")


if __name__ == "__main__":
    main()
