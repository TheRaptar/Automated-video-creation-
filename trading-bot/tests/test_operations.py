"""Offline failure drills. All quotes and ledgers here are synthetic fixtures."""
import hashlib
import json

import pandas as pd
import pytest

from algo.risk_gate import Order, Portfolio
from paper_journal import Journal, book_estimate, stress
import run_operations as ops


DAY = "2026-12-24"
NOW = pd.Timestamp("2026-12-26 12:00", tz=ops.TZ)
QUOTE = DAY + "T09:20:00+05:30"
EVENT = ("test", "BUY/X", "X", "BUY", 10, 100.05)


def estimate(**kw):
    args = dict(order=Order("X", "BUY", 10, 101), day=DAY, observed=QUOTE, received=QUOTE,
                bids=[[99.95, 8], [99.9, 9]], asks=[[100.05, 4], [100.10, 3], [101, 5]],
                tick=.05, limit=100.10, opening=100)
    return book_estimate(**{**args, **kw})


def test_walk_partial_limit_and_no_fill():
    out = estimate()
    assert out["shares"] == 7 and out["unfilled"] == 3
    assert out["vwap"] == pytest.approx(700.5 / 7)
    assert out["adverse_bps"] == pytest.approx(50 / 7)
    assert out["fees"] > 0 and out["kind"] == "DEPTH_ESTIMATE_ONLY"
    missed = estimate(limit=100)
    assert missed["vwap"] is None and missed["fees"] == 0 and missed["unfilled"] == 10
    sold = estimate(order=Order("X", "SELL", 10, 99.9), limit=99.9)
    assert sold["shares"] == 10 and sold["adverse_bps"] == pytest.approx(6)


@pytest.mark.parametrize("bad", [
    dict(bids=[]), dict(asks=[[99, 8]]), dict(bids=[[99.91, 1]]), dict(asks=[[101, -2]]),
    dict(asks=[[101, 1], [100, 1]]), dict(tick=0), dict(opening=float("nan")),
    dict(observed=DAY + " 09:21"), dict(received=pd.Timestamp(QUOTE) + pd.Timedelta(seconds=6)),
    dict(observed=pd.Timestamp(QUOTE) + pd.Timedelta(seconds=1)),
    dict(observed=QUOTE.replace("09:20", "09:15"), received=QUOTE.replace("09:20", "09:15")),
    dict(day="2026-12-25", received=QUOTE.replace("-24", "-25"), observed=QUOTE.replace("-24", "-25"))
])
def test_unusable_depth(bad):
    with pytest.raises(ValueError):
        estimate(**bad)


def test_stress_includes_directional_cost_change():
    assert stress("SELL", 60, 1674, 5) == 0
    assert 200 < stress("SELL", 60, 1674, 25) < 200.88
    assert stress("BUY", 60, 1674, 25) > 200.88
    with pytest.raises(ValueError):
        stress("BUY", 0, 1674, 50)


def test_restart_duplicates_conflicts_and_manual_reset(tmp_path):
    path = tmp_path / "paper.db"
    journal = Journal(path)
    journal.control("REDUCE_ONLY", "drill")
    assert journal.save(DAY, "a", {}, [EVENT, EVENT]) == "RECORDED"
    journal.db.close()
    j = Journal(path)
    assert j.mode() == "REDUCE_ONLY"
    assert j.save(DAY, "a", {}, [EVENT]) == "REPLAY"
    with pytest.raises(ValueError, match="conflicting"):
        j.save(DAY, "a", {}, [EVENT[:-1] + (101,)])
    assert Journal(path).mode() == "HALT"
    assert j.db.execute("select qty,price from fills").fetchall() == [(10, 100.05)]
    with pytest.raises(ValueError):
        j.control("OBSERVE", "")
    j.control("OBSERVE", "reviewed original ledger")
    assert j.mode() == "OBSERVE"


@pytest.mark.parametrize("day,prior", [("2026-12-23", {}), ("2026-12-28", {DAY: "b"}), (DAY, {})])
def test_rewrite_missing_fill_or_rollback(day, prior):
    j = Journal(":memory:")
    j.save(DAY, "a", {}, [EVENT])
    with pytest.raises(ValueError):
        j.save(day, "a", {}, [], prior)
    assert j.mode() == "HALT"


def test_atomic_recovery():
    j = Journal(":memory:")
    with pytest.raises(ValueError):
        j.save(DAY, "a", {}, [EVENT, EVENT[:-2] + (0, 100)])
    assert j.db.execute("select count(*) from fills").fetchone()[0] == 0
    j.save(DAY, "a", {}, [EVENT])
    j.save("2026-12-28", "b", {}, [], {DAY: "a"})
    assert j.mode() == "HALT"


def test_ist_alert_and_stale_heartbeat(tmp_path):
    last = pd.Timestamp(DAY)
    assert ops.freshness(last, NOW) == "CURRENT"
    for stamp, status in [("28 18:00", "WAITING"), ("29 04:59", "WAITING"), ("29 05:00", "OVERDUE")]:
        assert ops.freshness(last, pd.Timestamp("2026-12-" + stamp, tz=ops.TZ)) == status
    with pytest.raises(ValueError):
        ops.freshness(last, pd.Timestamp("2026-12-29 18:01", tz=ops.TZ))
    ops.write_status(tmp_path, dict(mode="OBSERVE", health="CURRENT", checked=NOW.isoformat()))
    assert ops.check_health(tmp_path, NOW)
    with pytest.raises(ValueError):
        ops.check_health(tmp_path, NOW + pd.Timedelta(minutes=16))


def test_joint_buys_do_not_release_sales_or_marked_sector_capacity():
    pf = Portfolio(98000, 18000, 100000, {"X": 100})
    orders = [Order("X", "SELL", 100, 100), Order("Y", "BUY", 90, 100), Order("Z", "BUY", 90, 100)]
    risk = {"cost": {"F": .01}, "marked": {"F": .10}}
    out = ops.preview(orders, pf, risk, dict(X="F", Y="F", Z="F"), ops.Config())
    assert set(out["warnings"]) == {"Z projected sector", "cash buffer", "daily loss"}
    with pytest.raises(ValueError):
        ops.preview([Order("X", "SELL", 101, 100)], pf, risk, dict(X="F"), ops.Config())


@pytest.fixture
def reports(tmp_path):
    base = tmp_path / "reports/paper"
    base.mkdir(parents=True)
    history, adjustments = {}, {}
    (base / "members.csv").write_text("Symbol,Industry\nX,Tech\n")
    header = "side,symbol,est_shares,est_price,for_session_after\n"
    for reg, _ in ops.load_registrations():
        name = reg["strategy"]
        d = base / "shadow" / name if reg.get("shadow_of") else base
        adjustments[name] = {"after": 1000000}
        (d / "orders").mkdir(parents=True)
        (d / "execution").mkdir()
        (d / "equity.csv").write_text("Date,equity\n" + "".join(
            f"2026-12-{n},1000000\n" for n in range(21, 25)))
        for file in ("positions.csv", "trades.csv"):
            (d / file).write_text("\n")
        for n in range(22, 25):
            day = f"2026-12-{n}"
            orders = d / "orders" / f"{day}.csv"
            orders.write_text(header + (f"BUY,X,1,100,{day}\n" if n == 24 else ""))
            history[orders.relative_to(tmp_path).as_posix()] = stamp = [(str(n), day + "T14:00:00Z")]
            if n > 22:
                path = d / "execution" / f"{day}.json"
                path.write_text(json.dumps(dict(session=day, decision=f"2026-12-{n-1}", prices={},
                                               commit=str(n-1), sha256=hashlib.sha256(header.encode()).hexdigest())))
                history[path.relative_to(tmp_path).as_posix()] = stamp
        (d / "next_orders.csv").write_bytes(orders.read_bytes())
    (base / "opening_adjustment.json").write_text(json.dumps({"accounts": adjustments}))
    history["reports/paper/opening_adjustment.json"] = [("fix", "2026-12-23T06:35:02Z")]
    return tmp_path, history


def test_empty_never_proves_execution_and_controls_only_restrict(reports):
    j = Journal(":memory:")
    for mode in ("OBSERVE", "REDUCE_ONLY", "HALT"):
        result = ops.inspect(*reports, NOW, j, mode)
        assert not result["independent_credit"] and len(result["accounts"]) == 3
        for a in result["accounts"].values():
            assert a["execution"] == "NO_TRADES"
            assert a["next_preview"]["orders"][0][-1] == ("OBSERVE_ONLY" if mode == "OBSERVE" else "HOLD")
    j.control("HALT", "drill")
    assert ops.inspect(*reports, NOW, j, "OBSERVE")["mode"] == "HALT"
    with pytest.raises(ValueError):
        ops.inspect(*reports, NOW, j, "LIVE")


@pytest.mark.parametrize("fault", ["partial", "late", "revised", "publication", "next", "balance"])
def test_bad_account_stops_whole_batch(reports, fault):
    root, history = reports
    d = root / "reports/paper/shadow/rsi2_sectorcap"
    order = d / "orders/2026-12-23.csv"
    if fault == "partial":
        with order.open("a") as f:
            f.write("BUY,X,1,100,2026-12-23\n")
    elif fault in ("late", "revised"):
        key = order.relative_to(root).as_posix()
        history[key] = history[key] * 2 if fault == "revised" else [("23", DAY + "T03:30:00Z")]
    elif fault == "publication":
        history.pop((d / "execution/2026-12-24.json").relative_to(root).as_posix())
    elif fault == "next":
        (d / "next_orders.csv").write_text("different")
    else:
        (d / "equity.csv").write_text((d / "equity.csv").read_text().replace("24,1000000", "24,900000"))
    j = Journal(":memory:")
    with pytest.raises(ValueError):
        ops.inspect(root, history, NOW, j)
    assert j.db.execute("select count(*) from sessions").fetchone()[0] == 0


def test_exact_fill_previous_close_and_transition(reports):
    root, history = reports
    d = root / "reports/paper"
    reg = ops.load_registrations()[0][0]
    sectors = {"X": "Tech"}
    frozen = d / "orders/2026-12-22.csv"
    with frozen.open("a") as f:
        f.write("BUY,X,10,100,2026-12-22\n")
    (d / "orders/2026-12-24.csv").unlink()
    (d / "positions.csv").write_text("symbol,entry_date,shares,entry_price,last_price,unrealised_pnl\n"
                                     "X,2026-12-23,10,100.05,100,-0.50\n")
    path = d / "execution/2026-12-23.json"
    proof = json.loads(path.read_text())
    proof.update(prices={"X": {"open": 100., "close": 100.}},
                 sha256=hashlib.sha256(frozen.read_bytes()).hexdigest())
    path.write_text(json.dumps(proof))
    equity = 1e6 - .5 - ops.Config().costs.charges("BUY", 1000.50)
    eq = d / "equity.csv"
    eq.write_text(f"Date,equity\n2026-12-21,1000000\n2026-12-22,1000000\n2026-12-23,{equity}\n")
    (d / "next_orders.csv").write_bytes((d / "orders/2026-12-23.csv").read_bytes())
    result, events, _ = ops.audit(root, reg, history, NOW, sectors)
    assert result["execution"] == "TRANSITION" and events[0][4:] == (10, 100.05)
    assert result["extra_cost_inr"]["25"] == 2.
    proof["prices"]["X"]["open"] = 101
    path.write_text(json.dumps(proof))
    with pytest.raises(ValueError, match="PRICE_MISMATCH"):
        ops.audit(root, reg, history, NOW, sectors)
    proof["prices"]["X"] = dict(open=100, close=102)
    path.write_text(json.dumps(proof))
    with pytest.raises(ValueError, match="marked equity"):
        ops.audit(root, reg, history, NOW, sectors)
