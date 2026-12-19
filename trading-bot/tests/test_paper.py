import numpy as np
import pandas as pd
import pytest

import run_paper
import verify_paper as v
from algo.data import synthetic_panel
from algo.engine import Config, run_backtest
from algo.indicators import rsi
from algo.strategies import RSI2Pullback


def test_rsi2_hand_calculation():
    x = np.array([10.0, 11.0, 10.0, 12.0])
    # moves +1, -1, +2: averages 1/0 -> 0.5/0.5 (RSI 50) -> 1.25/0.25 (RSI 83.33)
    ref = v.rsi_ref(x, 2)
    assert np.isnan(ref[:2]).all() and ref[2] == pytest.approx(50.0) and ref[3] == pytest.approx(100 - 100 / 6)
    eng = rsi(pd.Series(x), 2).to_numpy()
    assert eng[2] == pytest.approx(50.0) and eng[3] == pytest.approx(100 - 100 / 6)


def _setup(seed=11, n=25):
    p = synthetic_panel(n, 9, seed=seed)
    cfg = Config(capital=1_000_000, max_positions=10, start=p.dates[260], min_adv=0)
    return p, cfg


def test_engine_matches_independent_simulator_and_orders_follow_signals():
    p, cfg = _setup()
    st = RSI2Pullback()
    R, M, D = v.signals_ref(p.close.to_numpy(float), p.benchmark.to_numpy(float))
    assert (st.signals(p).desired.to_numpy(bool) == D).all()
    res = run_backtest(p, st, cfg)
    rt, req, _ = v.simulate_ref(p, D, R, cfg)
    key = ["symbol", "entry_date", "exit_date", "shares"]
    m = res.trades[key].merge(rt[key], on=key, how="outer", indicator=True)
    assert len(res.trades) > 100 and (m["_merge"] == "both").all()
    assert float((res.equity - req).abs().max()) < 1e-6
    # orders for the next session on several cut-off days: sells are held stocks without a signal, buys are signalled stocks not held, lowest RSI first
    seen = set()
    syms = list(p.close.columns)
    for cut in range(300, 1400, 7):
        pc = p.slice(end=p.dates[cut])
        r = run_backtest(pc, st, cfg)
        last = D[cut]
        held = set(r.open_positions["symbol"]) if len(r.open_positions) else set()
        o = r.next_orders
        assert set(o[o.side == "SELL"].symbol) == {s for s in held if not last[syms.index(s)]}
        buys = o[o.side == "BUY"]
        assert set(buys.symbol) <= {s for j, s in enumerate(syms) if last[j]} - held and len(buys) <= 10 - len(held) + len(o[o.side == "SELL"])
        assert list(buys.score) == sorted(buys.score, reverse=True) and (buys.est_shares >= 0).all()
        proceeds = sum(row.shares * p.close.ffill().iloc[cut][row.symbol] for row in r.open_positions.itertuples() if row.symbol in set(o[o.side == "SELL"].symbol)) if len(r.open_positions) else 0
        spend = float((buys.est_shares * buys.est_price).sum())
        eq_now = float(r.equity.iloc[-1])
        assert spend <= eq_now * 1.0 and (buys.est_shares.max() * buys.est_price.iloc[buys.est_shares.argmax()] <= eq_now / 10 * 1.0015 + 1 if len(buys) else True)
        seen |= set(o.side)
    assert seen == {"BUY", "SELL"}


def test_ten_percent_cap_and_ten_positions_hold_on_every_trade():
    p, cfg = _setup(seed=5)
    res = run_backtest(p, RSI2Pullback(), cfg)
    prev = res.equity.shift(1).fillna(cfg.capital)
    w = res.trades["entry_price"] * res.trades["shares"] / prev.reindex(pd.to_datetime(res.trades["entry_date"]), method="ffill").to_numpy()
    assert w.max() <= 0.105 and res.n_positions.max() <= 10


def test_repeated_run_is_identical_and_has_no_duplicates():
    p, cfg = _setup(seed=3)
    a, b = run_backtest(p, RSI2Pullback(), cfg), run_backtest(p, RSI2Pullback(), cfg)
    pd.testing.assert_frame_equal(a.trades, b.trades)
    pd.testing.assert_series_equal(a.equity, b.equity)
    assert not a.trades.duplicated(["symbol", "entry_date"]).any()


def test_integrity_check_refuses_duplicates_and_restatement_is_detected():
    p, cfg = _setup(seed=3)
    res = run_backtest(p, RSI2Pullback(), cfg)

    class Dup:
        trades = pd.concat([res.trades.iloc[:1], res.trades.iloc[:1]])
        open_positions = res.open_positions
        equity = res.equity
    with pytest.raises(SystemExit, match="Duplicate"):
        run_paper.check_integrity(Dup)
    txt = res.trades.to_csv(index=False)
    assert run_paper.restated(txt, res.trades) == 0
    assert run_paper.restated(txt, res.trades.iloc[1:]) == 1
    assert run_paper.restated("garbage,,\n1", res.trades) == 0


def test_runner_refuses_stale_data_missing_list_and_changed_settings(monkeypatch, tmp_path):
    monkeypatch.setattr(run_paper, "load_members", lambda i, o: ({"AAA"}, "test"))
    old = pd.bdate_range("2018-01-01", periods=300)
    frame = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0}, index=old)
    monkeypatch.setattr(run_paper, "download_frames", lambda s, w: ({"AAA": frame}, frame))
    with pytest.raises(SystemExit, match="stale"):
        run_paper.main(["--out", str(tmp_path / "a"), "--rehearsal-from", "2026-10-01"])
    assert not (tmp_path / "a" / "summary.md").exists()                       # nothing published on failure
    monkeypatch.undo()
    monkeypatch.setattr(run_paper.nse, "fetch_constituents", lambda i: (pd.DataFrame(), ""))
    monkeypatch.setattr(run_paper, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    with pytest.raises(SystemExit, match="No constituent list"):
        run_paper.load_members("nifty500", tmp_path)
    monkeypatch.setitem(run_paper.STRATEGIES, "rsi2", lambda **k: type("S", (), {"params": lambda self: {"x": 1}})())
    with pytest.raises(AssertionError, match="refusing to run"):
        run_paper.load_registration()


def test_runner_does_nothing_before_the_forward_start(monkeypatch, tmp_path):
    monkeypatch.setattr(run_paper, "date", type("D", (), {"today": staticmethod(lambda: pd.Timestamp("2026-12-19").date())}))
    run_paper.main(["--out", str(tmp_path)])
    assert "Not started" in (tmp_path / "summary.md").read_text()
