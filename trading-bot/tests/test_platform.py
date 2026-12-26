"""Control tests. All prices and events in this file are synthetic."""
from datetime import time
import json
from pathlib import Path
import subprocess

import numpy as np
import pandas as pd
import pytest

from algo.acceptance import Gate, edge_claim_allowed, paper_gate
from algo.engine import Config
from algo.paper_control import (account_state, market_observation, orders_for,
                                reconcile, review_basket)
from algo.risk_gate import Limits, Market, Order, Portfolio, check_order
import run_platform as platform


DATES = pd.to_datetime(["2026-12-21", "2026-12-22"])
ASOF = pd.Timestamp("2026-12-22 23:20", tz="Asia/Kolkata")
CFG = Config()


def test_review_requests_sold_symbols_with_mixed_exit_dates(tmp_path, monkeypatch):
    monkeypatch.setattr(platform, "publication_history", lambda root: {})
    monkeypatch.setattr(platform, "research_status", lambda folder: {})
    paper = tmp_path / "reports/paper"
    for rel, symbol, suffix in [("", "A", ""), ("shadow/rsi2_timestop", "B", " 00:00:00"),
                                ("shadow/rsi2_sectorcap", "C", " 00:00:00")]:
        folder = paper / rel
        folder.mkdir(parents=True)
        (folder / "trades.csv").write_text(
            f"symbol,exit_date\nOLD,2026-12-23\n{symbol},2026-12-24{suffix}\n")
        for name in ("positions.csv", "next_orders.csv"):
            (folder / name).write_text("\n")
    (paper / "members.csv").write_text(
        "Symbol,Industry\nOLD,Realty\nA,Realty\nB,Realty\nC,Realty\n")
    monkeypatch.setattr(platform, "account", lambda *args: {"through": "2026-12-24"})
    monkeypatch.setattr(platform, "snapshot", lambda *args: {})
    monkeypatch.setattr(platform, "git", lambda *args: "test")
    as_of = pd.Timestamp("2026-12-25 00:47", tz="Asia/Kolkata")
    result = platform.build(tmp_path, as_of)
    assert result["market_checks"]["unavailable"] == ["A", "B", "C"]


@pytest.mark.parametrize("stamp,expected", [
    ("2026-12-21T12:29:59Z", "INVALID_TIME"),
    ("2026-12-21T12:30:00Z", "TIMELY"),
    ("2026-12-22T03:29:59Z", "TIMELY"),
    ("2026-12-22T03:30:00Z", "LATE"),
    ("2026-12-22T09:35:27Z", "LATE"),
    ("2026-12-23T06:00:00Z", "INVALID_TIME")])
def test_timing_uses_ist_and_commit_time(stamp, expected):
    assert platform.timing(DATES[0], [("commit", stamp)], ASOF) == expected


def test_timing_missing_revised_and_holidays():
    assert platform.timing(DATES[0], [], ASOF) == "MISSING"
    assert platform.timing(DATES[0], [1, 2], ASOF) == "REVISED"
    now = pd.Timestamp("2026-12-28 10:00", tz="Asia/Kolkata")
    assert platform.timing(pd.Timestamp("2026-12-24"), [("x", "2026-12-27T00:00Z")], now) == "TIMELY"
    assert platform.timing(pd.Timestamp("2026-12-31"), [("x", "2026-12-31T14:00Z")],
                           now + pd.Timedelta(days=5)) == "TIMELY"
    for date in ("2027-01-26", "2027-10-28", "2027-12-31"):
        stamp = pd.Timestamp(date + " 19:00", tz="Asia/Kolkata")
        assert platform.timing(pd.Timestamp(date), [("x", stamp.isoformat())], stamp) == "UNVERIFIED_CALENDAR"


def test_exchange_window_across_year_end(monkeypatch):
    seen = set()
    def equities(day):
        seen.add(day)
        return pd.DataFrame({"SYMBOL": []}), {}
    monkeypatch.setattr(platform, "archive_index", lambda day: ({}, {}))
    monkeypatch.setattr(platform, "archive_equities", equities)
    platform.exchange_quotes(set(), pd.Timestamp("2027-01-01"))
    assert len(seen) == 20 and max(seen) == pd.Timestamp("2027-01-01")
    assert pd.Timestamp("2026-12-31") in seen and pd.Timestamp("2026-12-25") not in seen


def test_paper_evidence_requires_complete_unique_gates():
    assert paper_gate(6, 5, True).status == "FAIL"
    assert paper_gate(6, 6, False).status == "FAIL"
    assert paper_gate(6, 6).status == "NOT_EVALUATED"
    assert paper_gate(np.inf, 6, True).status != "PASS"
    assert paper_gate(6, 6, "yes").status != "PASS"
    gates = [Gate(i, "", "PASS", "test") for i in range(1, 9)]
    assert edge_claim_allowed(gates)
    assert not edge_claim_allowed(gates[:-1] + [gates[0]])


def test_match_fills_and_zero_estimates():
    buy = Order("A", "BUY", 3, 100)
    assert reconcile([buy], {("BUY", "A"): 3})["exact_nonempty"]
    for fill in [{}, {("BUY", "A"): 4}, {("SELL", "A"): 3}]:
        assert not reconcile([buy], fill)["exact_nonempty"]
    assert not reconcile([], {})["exact_nonempty"]
    assert not reconcile([Order("A", "BUY", 0, 100)], {})["exact_nonempty"]


def test_closed_and_open_cash_and_costs():
    fee = CFG.costs.charges("BUY", 10000)
    sale = CFG.costs.charges("SELL", 11000)
    pnl = 1000 - fee - sale
    trades = pd.DataFrame([dict(symbol="A", entry_date=DATES[1], exit_date=DATES[1], shares=100,
                                entry_price=100., exit_price=110., gross_pnl=1000,
                                costs=fee+sale, net_pnl=pnl, reason="stop")])
    held = pd.DataFrame([dict(symbol="B", entry_date=DATES[1], shares=50, entry_price=200.,
                              last_price=201., unrealised_pnl=50)])
    eq = pd.Series([1e6, 1e6+pnl+50-fee], index=DATES)
    pf, basis, fees, fills, issues = account_state(eq, trades, held, CFG)
    assert pf.cash == pytest.approx(1e6+pnl-10000-fee)
    assert basis == {"B": 10000} and fees == pytest.approx(2*fee+sale)
    assert fills[DATES[1]] == {("BUY","A"): 100, ("BUY","B"): 50} and issues
    with pytest.raises(ValueError, match="closing equity"):
        account_state(eq + [0, 1], trades, held, CFG)
    with pytest.raises(ValueError, match="fees"):
        account_state(eq, trades.assign(costs=0), held, CFG)
    with pytest.raises(ValueError, match="duplicate"):
        account_state(eq, trades, pd.concat([held, held]), CFG)
    with pytest.raises(ValueError):
        account_state(eq, trades, held.assign(shares=22.5), CFG)


def test_basket_reserves_cash_and_sector_across_orders():
    orders = [Order(s, "BUY", 90, 1000) for s in "ABC"]
    quotes = {s: Market(1000, 1e8) for s in "ABC"}
    sectors = dict.fromkeys("ABC", "tech")
    pf = Portfolio(1e6, 1e6, 1e6)
    audit = review_basket(orders, pf, {}, sectors, quotes, CFG)
    assert audit["held_for_review"] == 1 and "sector" in str(audit["orders"][2]["reasons"])
    assert pf.positions == {} and pf.cash == 1e6
    funded = review_basket(orders, Portfolio(1e6, 125000, 1e6), {}, sectors, quotes, CFG)
    assert funded["held_for_review"] == 2 and "cash" in str(funded["orders"][1]["reasons"])
    assert review_basket(orders, pf, {}, sectors, quotes, CFG, freeze=True)["held_for_review"] == 3
    assert review_basket(orders, pf, {}, sectors, {}, CFG)["held_for_review"] == 3


def test_pending_sell_never_funds_buy_and_stop_keeps_exit_reviewable():
    orders = [Order("A", "SELL", 100, 1000), Order("B", "BUY", 50, 1000)]
    pf = Portfolio(1e6, 20000, 1e6, {"A": 100})
    for stop in [False, True]:
        r = review_basket(orders, pf, {"A": 100000}, {"A":"x", "B":"y"},
                          {s: Market(1000, 1e8) for s in "AB"}, CFG, freeze=stop)
        assert [x["disposition"] for x in r["orders"]] == ["REVIEW_ONLY", "HOLD"]
        assert r["remaining_cash"] == 20000


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -1, 0])
def test_risk_checks_bad_prices_or_turnover(invalid):
    pf = Portfolio(1e6, 1e6, 1e6)
    for quote in [Market(invalid, 1e8), Market(1000, invalid)]:
        assert not check_order(Order("A", "BUY", 1, 1000), pf, quote, Limits(), time(10)).allowed
    assert not check_order(Order("A", "BUY", True, 1000), pf, Market(1000, 1e8), Limits(), time(10)).allowed


def test_market_window_rejects_missing_or_bad_bars():
    dates = pd.bdate_range(end=DATES[1], periods=20)
    frame = pd.DataFrame(dict(open=100., high=101., low=99., close=100., volume=1e6), index=dates)
    assert market_observation(frame, dates).adv_value == 1e8
    for bad in [frame.iloc[1:], frame.assign(high=98), frame.assign(volume=0), frame.assign(close=np.nan)]:
        with pytest.raises(ValueError):
            market_observation(bad, dates)


def test_research_integrity_fails_on_modified_bytes(tmp_path, monkeypatch):
    from algo.snapshot import snapshot
    p = tmp_path / "q1_coverage.csv"
    p.write_text("original")
    snap = snapshot(tmp_path, [p])
    (tmp_path/"snapshot.json").write_text(json.dumps(snap))
    monkeypatch.setattr(platform, "PIN", snap["data_hash"])
    p.write_text("changed")
    with pytest.raises(ValueError, match="snapshot changed"):
        platform.research_status(tmp_path)


def test_account_history_and_revisions(tmp_path):
    def commit(stamp):
        import os
        env = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        for args in [["add","."], ["-c","user.name=Test","-c","user.email=test@example.invalid",
                                   "commit","-qm","paper fixture"]]:
            subprocess.run(["git", *args], cwd=tmp_path, env=env, check=True)
    subprocess.run(["git","init","-q"], cwd=tmp_path, check=True)
    d = tmp_path/"reports/paper"
    (d/"orders").mkdir(parents=True)
    header = "side,symbol,est_price,est_shares,for_session_after\n"
    frozen = d/"orders/2026-12-21.csv"
    frozen.write_text(header + "BUY,A,100,10,2026-12-21\n")
    commit("2026-12-21T15:00:00Z")
    (d/"trades.csv").write_text("\n")
    value = 1e6 - CFG.costs.charges("BUY",1000)
    pd.Series([1e6,value],index=DATES,name="equity").to_csv(d/"equity.csv")
    (d/"positions.csv").write_text("symbol,entry_date,entry_price,shares,last_price,unrealised_pnl\nA,2026-12-22,100,10,100,0\n")
    (d/"orders/2026-12-22.csv").write_text(header)
    (d/"next_orders.csv").write_text(header)
    commit("2026-12-22T14:00:00Z")
    def inspect():
        return platform.account(tmp_path,dict(strategy="rsi2",forward_start="2026-12-21"),
                                platform.publication_history(tmp_path), ASOF, {"A":"tech"},
                                {"A":Market(100.,1e8)},False)
    a = inspect()
    assert a["verified_rebalances"] == 1 and a["gate8"]["status"] == "FAIL"
    frozen.write_text(header + "BUY,A,105,10,2026-12-21\n")
    with pytest.raises(ValueError,match="dirty"):
        inspect()
    commit("2026-12-22T15:00:00Z")
    assert inspect()["verified_rebalances"] == 0
    assert inspect()["publications"][0]["status"] == "REVISED"
    with pytest.raises(ValueError,match="wrong decision"):
        orders_for(pd.read_csv(frozen), DATES[1])
