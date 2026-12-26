"""Synthetic execution fixtures. No generated prices become forward evidence."""
import json
from pathlib import Path

import pandas as pd
import pytest

from algo.data import Panel
from algo.engine import Config, run_backtest
from algo.paper_control import sector_status
from algo.risk_gate import Market
from algo.strategies import Signals, Strategy
import paper_forward as f
import run_platform as review
import run_paper as runner


DAY = pd.Timestamp("2026-12-23")
NOW = pd.Timestamp("2026-12-23 19:00", tz="Asia/Kolkata")
STAMP = [("frozen", "2026-12-22T17:31:07Z")]
SEC = dict.fromkeys("ABC", "Financial Services")


def panel():
    x = pd.DataFrame(100., index=pd.bdate_range(end=DAY, periods=260), columns=list("ABC"))
    return Panel(x.copy(), x+1, x-1, x.copy(), x*10000, x.A)


def decisions():
    return pd.DataFrame([dict(side="BUY", symbol=s, est_shares=990, est_price=100.,
                             reason="signal", for_session_after="2026-12-22") for s in SEC])


class All(Strategy):
    stop_atr_mult = None

    def signals(self, p):
        return Signals(p.close > 0, p.close)


def simulate(prior, sectors=SEC, data=None):
    seed = dict(cash=1e6, equity=1e6, positions=pd.DataFrame(), blocked=[], orders=prior)
    return run_backtest(data or panel(), All(), Config(paper_state=seed, sectors=sectors, start=DAY))


def test_ranked_sector_guard_before_publication_and_again_at_open():
    assert simulate(decisions().iloc[:0]).next_orders.symbol.tolist() == ["A", "B"]
    r = simulate(decisions())
    assert r.open_positions.symbol.tolist() == ["A", "B"]
    assert r.next_orders.empty
    assert sector_status(r.open_positions, SEC, r.equity.iloc[0])["status"] == "PASS"
    assert sector_status(r.open_positions, {}, r.equity.iloc[0])["status"] == "FAIL"
    with pytest.raises(ValueError, match="classification"):
        simulate(decisions(), {})


def test_price_drift_triggers_reduction_and_blocks_buys_without_lookahead():
    p = panel()
    p.close.loc[DAY, ["A","B"]] = 150.
    p.high.loc[DAY, ["A","B"]] = 151.
    r = simulate(decisions(), data=p)
    assert r.open_positions.symbol.tolist() == ["A","B"]
    assert sector_status(r.open_positions, SEC, r.equity.iloc[0])["status"] == "FAIL"
    assert r.next_orders[["side","symbol","reason"]].values.tolist() == [["SELL","B","sector risk"]]


def test_price_gap_never_increases_a_frozen_quantity():
    p = panel()
    p.open.loc[DAY,"A"] = 90.
    p.low.loc[DAY,"A"] = 90.
    r = simulate(decisions().iloc[:1], data=p)
    assert r.open_positions.iloc[0].shares == 990
    assert r.open_positions.iloc[0].entry_price == pytest.approx(90*1.0005)


def test_no_late_publish_or_unverified_calendar():
    f.window(f.BOOT, pd.Timestamp("2026-12-23 08:59:59+05:30"))
    with pytest.raises(ValueError, match="outside publication"):
        f.window(f.BOOT, pd.Timestamp("2026-12-23 09:00+05:30"))
    with pytest.raises(ValueError, match="calendar"):
        f.calendar(f.BOOT, pd.Timestamp("2027-10-29"))


def test_rollover_and_republic_day():
    dec, jan = pd.to_datetime(["2026-12-31", "2027-01-01"])
    assert list(f.calendar(dec, jan)) == [dec, jan]
    f.window(dec, pd.Timestamp("2027-01-01 08:59:59+05:30"))
    with pytest.raises(ValueError, match="outside publication"):
        f.window(dec, pd.Timestamp("2027-01-01 09:00+05:30"))
    assert runner.expected_session(pd.Timestamp("2027-01-01 17:59+05:30")) == dec
    assert runner.expected_session(pd.Timestamp("2027-01-01 18:00+05:30")) == jan
    prior = pd.Timestamp("2027-01-25")
    assert runner.expected_session(pd.Timestamp("2027-01-26 19:00+05:30")) == prior
    f.window(prior, pd.Timestamp("2027-01-27 08:59+05:30"))
    with pytest.raises(ValueError, match="outside publication"):
        f.window(prior, pd.Timestamp("2027-01-27 09:00+05:30"))
    with pytest.raises(ValueError, match="calendar"):
        runner.expected_session(pd.Timestamp("2027-10-29 19:00+05:30"))


@pytest.mark.parametrize("reg,strat", runner.load_registrations())
def test_three_accounts_exact_fills_and_tamper_detection(tmp_path, reg, strat):
    paper = tmp_path/"reports/paper"
    paper.mkdir(parents=True)
    (paper/"opening_adjustment.json").write_text("{}")
    d = paper / "shadow" / strat.name if reg.get("shadow_of") else paper
    (d/"orders").mkdir(parents=True)
    old = d/"orders/2026-12-22.csv"
    pd.Series([1e6,1e6], index=pd.to_datetime(["2026-12-21","2026-12-22"]), name="equity").to_csv(d/"equity.csv")
    for p in ["trades.csv","positions.csv"]:
        (d/p).write_text("\n")
    decisions().iloc[:2].to_csv(old,index=False)
    initial = old.read_bytes()
    (d/"next_orders.csv").write_bytes(initial)
    key = old.relative_to(tmp_path).as_posix()
    history = {key:STAMP, "reports/paper/opening_adjustment.json":STAMP}
    data = panel()
    def advance():
        f.step(tmp_path,d,reg,strat,data,SEC,history,NOW,data.benchmark)
    history[key] = [("late","2026-12-23T03:30Z")]
    with pytest.raises(ValueError,match="late"):
        advance()
    history[key] = STAMP
    advance()
    assert old.read_bytes() == initial
    history[key.replace("22.csv","23.csv")] = [("new","2026-12-23T12:45Z")]
    proof_key = (d / "execution/2026-12-23.json").relative_to(tmp_path).as_posix()
    history[proof_key] = history[key.replace("22.csv","23.csv")]
    def inspect(price=100.):
        return review.account(tmp_path,reg,history,NOW,SEC,
                              {s:Market(100.,1e8,price) for s in SEC},False)
    a = inspect()
    assert (a["sector_check"]["status"], a["publication"], a["execution"]) == ("PASS","TIMELY","PASS")
    assert a["verified_rebalances"] == 1 and a["gate8"]["status"] == "FAIL"
    history["reports/paper/opening_adjustment.json"] = [("adjust","2026-12-23T06:35:02Z")]
    assert inspect()["execution"] == "TRANSITION"
    assert inspect()["verified_rebalances"] == 0
    history["reports/paper/opening_adjustment.json"] = STAMP
    history[proof_key] = STAMP
    assert inspect()["execution"] == "UNVERIFIED_PUBLICATION"
    history[proof_key] = history[key.replace("22.csv","23.csv")]
    assert inspect(101.)["execution"] == "OPEN_MISMATCH"
    proof_path = d/"execution/2026-12-23.json"
    proof = json.loads(proof_path.read_text())
    proof["prices"]["A"]["open"] = 99
    proof_path.write_text(json.dumps(proof))
    assert inspect()["execution"] == "PRICE_MISMATCH"
    assert inspect()["verified_rebalances"] == 0
    proof_path.unlink()
    assert inspect()["execution"] == "MISSING_PROOF"
    with pytest.raises(ValueError,match="following"):
        advance()


def test_adjustment_rejects_unrelated_or_changed_inputs(tmp_path):
    (tmp_path/"positions.csv").write_text("invalid")
    with pytest.raises(ValueError,match="exact 22 Dec"):
        f.rebase(tmp_path)


@pytest.mark.parametrize("first", ["partial", "stale", "missing", "invalid", "duplicate"])
def test_refresh_is_as_of_the_required_close(monkeypatch, first):
    dates = pd.bdate_range(end=DAY, periods=21)
    bars = pd.DataFrame(dict(open=100.,high=105.,low=95.,close=101.,volume=1000000.),index=dates)
    bars.loc[DAY, "close"] = 999.  # unusable next-day row must never reach the prior close
    calls = []
    def download(symbols, start, end, cache_dir):
        calls.append((end,cache_dir))
        ref = bars.copy()
        if end is not None:
            if first == "stale":
                ref = ref.iloc[:-2]
            if first == "missing":
                ref = None
            if first == "invalid":
                ref.loc[f.BOOT,"close"] = float("inf")
            if first == "duplicate":
                ref = pd.concat([ref, ref.tail(1)])
        return {"A":bars}, ref
    monkeypatch.setattr(review,"download_frames",download)
    quotes, missing = review.load_quotes({"A"}, f.BOOT)
    assert not missing and quotes["A"].last_price == 101.
    assert len(calls) == (1 if first == "partial" else 2)
    assert len(set(i[1] for i in calls)) == len(calls)


def test_refresh_never_substitutes_a_missing_day(monkeypatch):
    dates = pd.bdate_range(end=DAY, periods=23).drop(f.BOOT)
    ref = pd.DataFrame({"close":100.}, index=dates)
    monkeypatch.setattr(review,"download_frames",lambda *a, **kw: ({"A":ref},ref))
    quotes, missing = review.load_quotes({"A"}, f.BOOT)
    assert quotes == {} and "calendar mismatch" in missing[-1]


def test_independent_price_indices_require_exact_valid_rows():
    head = b"Index Name,Index Date,Open Index Value,High Index Value,Low Index Value,Closing Index Value\n"
    a = b"Nifty 50,23-12-2026,200,203,198,202\n"
    b = b"Nifty 500,23-12-2026,300,305,295,301\n"
    assert review.exchange_indices(head+a+b, DAY) == {"NIFTY 50":202., "NIFTY 500":301.}
    for bad in [a, a+a+b, (a+b).replace(b"23-12", b"22-12"), a+b.replace(b"301",b"306")]:
        with pytest.raises(ValueError):
            review.exchange_indices(head+bad, DAY)


def test_bhavcopy_crosscheck_needs_twenty_distinct_bars(monkeypatch):
    import run_quant_data_feasibility as audit
    class Response:
        content = b"fixture"
        def raise_for_status(self):
            pass
    monkeypatch.setattr(review.requests, "get", lambda *a, **kw:Response())
    monkeypatch.setattr(review, "exchange_indices", lambda *a:{"NIFTY 50":1,"NIFTY 500":1})
    dates = set()
    def read(raw, day):
        dates.add(day)
        return pd.DataFrame([dict(SYMBOL="A",SERIES="EQ",OPEN=200,HIGH=203,LOW=199,CLOSE=202,TOTTRDQTY=1e6)])
    monkeypatch.setattr(audit, "parse_udiff", read)
    quotes, evidence = review.exchange_quotes({"A"}, DAY)
    assert len(dates) == len(evidence["bhavcopies"]) == 20 and max(dates)==DAY
    assert quotes["A"].open_price == 200
    with pytest.raises(ValueError,match="missing or duplicate"):
        review.exchange_quotes({"A", "B"}, DAY)


@pytest.mark.parametrize("defect", ["none", "stale_index", "changed_basis", "duplicate", "bad_bar", "active_conflict"])
def test_paper_recovers_only_verified_missing_rows(monkeypatch, defect):
    previous = f.BOOT - pd.Timedelta(days=1)
    df = pd.DataFrame(dict(open=100.,high=101.,low=98.,close=100.,volume=1e6),
                      index=pd.DatetimeIndex([previous,DAY]))
    idx = pd.DataFrame(dict(close=[120.,120.]),index=df.index)
    if defect=="stale_index":
        idx.at[DAY,"close"]=119.
    if defect=="active_conflict":
        df.at[DAY,"open"] = 99.
    monkeypatch.setattr(runner,"download_frames",lambda *a:({"A":df.copy()}, idx))
    monkeypatch.setattr(f,"archive_index",lambda day:({"NIFTY 50":120., "NIFTY 500":200.}, {}))
    def exchange(day):
        close = 50. if day==previous and defect=="changed_basis" else 100.
        vol = 0 if day==f.BOOT and defect=="bad_bar" else 1e6
        row = dict(SYMBOL="A",OPEN=100.,HIGH=101.,LOW=98.,CLOSE=close,TOTTRDQTY=vol)
        return pd.DataFrame([row]*(2 if defect=="duplicate" else 1)), {}
    monkeypatch.setattr(f,"archive_equities",exchange)
    if defect != "none":
        with pytest.raises(ValueError):
            f.completed_inputs({"A"}, DAY, {"A"})
        return
    (data, ref), index, provenance = f.completed_inputs({"A"}, DAY, {"A"})
    assert data["A"].index.tolist()==[previous,f.BOOT,DAY]
    assert ref.at[f.BOOT,"close"]==120. and index.at[f.BOOT]==200.
    assert provenance["restored"]=={"2026-12-22":["A"], "2026-12-23":[]}
