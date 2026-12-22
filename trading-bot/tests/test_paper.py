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
    monkeypatch.setattr(run_paper, "market_now", lambda: pd.Timestamp("2026-12-19 18:30", tz="Asia/Kolkata"))
    run_paper.main(["--out", str(tmp_path)])
    assert "Not started" in (tmp_path / "summary.md").read_text()


def _cfg_sec(p, sec=None):
    return Config(capital=1_000_000, max_positions=10, start=p.dates[260], min_adv=0, sectors=sec)


def test_shadow_variants_are_inert_when_their_limits_never_bind():
    from algo.strategies import RSI2SectorCap, RSI2TimeStop
    p = synthetic_panel(40, 9, seed=11)
    base = run_backtest(p, RSI2Pullback(), _cfg_sec(p))
    sec = {str(s).split(".")[0].upper(): f"S{i % 4}" for i, s in enumerate(p.symbols)}
    for strat, cfg in ((RSI2TimeStop(max_hold_sessions=10_000), _cfg_sec(p)), (RSI2SectorCap(max_per_sector=99), _cfg_sec(p, sec))):
        r = run_backtest(p, strat, cfg)
        pd.testing.assert_frame_equal(r.trades, base.trades)
        pd.testing.assert_series_equal(r.equity, base.equity)
    assert RSI2Pullback().params() == {"entry_thr": 10.0, "exit_thr": 65.0, "ma": 200, "rsi_n": 2, "regime": True}   # the registered settings


def test_time_stop_exits_after_five_sessions_and_does_not_reenter_at_once():
    from algo.strategies import RSI2TimeStop
    p = synthetic_panel(40, 9, seed=11)
    r = run_backtest(p, RSI2TimeStop(), _cfg_sec(p))
    di = p.dates
    held = (pd.to_datetime(r.trades.exit_date).map(di.get_loc) - pd.to_datetime(r.trades.entry_date).map(di.get_loc))
    assert held.max() == 5 and (r.trades.reason == "time stop").sum() > 50
    stopped = r.trades[r.trades.reason == "time stop"]
    for s in stopped.itertuples():                      # the same stock is not bought again until its signal has reset
        again = r.trades[(r.trades.symbol == s.symbol) & (pd.to_datetime(r.trades.entry_date) > pd.Timestamp(s.entry_date)) & (pd.to_datetime(r.trades.entry_date) <= pd.Timestamp(s.exit_date) + pd.Timedelta(days=1))]
        assert len(again) == 0


def test_sector_cap_never_holds_more_than_two_per_sector_and_unknown_sectors_are_uncapped():
    from algo.strategies import RSI2SectorCap
    p = synthetic_panel(40, 9, seed=11)
    sec = {str(s).split(".")[0].upper(): f"S{i % 3}" for i, s in enumerate(p.symbols)}
    r = run_backtest(p, RSI2SectorCap(), _cfg_sec(p, sec))
    t = r.trades.assign(entry_date=pd.to_datetime(r.trades.entry_date), exit_date=pd.to_datetime(r.trades.exit_date))
    t["sec"] = t.symbol.map(lambda s: sec[str(s).split(".")[0].upper()])
    worst = 0
    for d in p.dates[260:]:
        live = t[(t.entry_date <= d) & (t.exit_date > d)]
        worst = max(worst, int(live.groupby("sec").size().max()) if len(live) else 0)
    assert worst <= 2 and len(r.trades) > 100
    free = run_backtest(p, RSI2SectorCap(), _cfg_sec(p, {}))          # no sector data: nothing is capped
    pd.testing.assert_frame_equal(free.trades, run_backtest(p, RSI2Pullback(), _cfg_sec(p)).trades)


def test_runner_writes_primary_and_shadow_records_separately(monkeypatch, tmp_path):
    from algo.registry import forward_test
    from algo.strategies import RSI2SectorCap, RSI2TimeStop
    for s in (RSI2Pullback(), RSI2TimeStop(), RSI2SectorCap()):                  # all three are registered with exactly their code's settings
        assert forward_test(s.name, s.params())
    p = synthetic_panel(40, 9, seed=11)

    def members(index, out):
        (out / "members.csv").write_text("Symbol,Industry\n" + "\n".join(f"{str(s).split('.')[0]},S{i % 3}" for i, s in enumerate(p.symbols)) + "\n")
        return set(p.symbols), "test"
    monkeypatch.setattr(run_paper, "load_members", members)
    monkeypatch.setattr(run_paper, "market_now", lambda: p.dates[-1].tz_localize("Asia/Kolkata") + pd.Timedelta(hours=19))
    monkeypatch.setattr(run_paper, "load_panel", lambda reg, m, w, t, **kwargs: (p, {s: 0 for s in p.symbols}))
    monkeypatch.setattr(run_paper, "fetch_close", lambda tk, w: p.benchmark)
    monkeypatch.setattr(run_paper, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    run_paper.main(["--out", str(tmp_path), "--rehearsal-from", str(p.dates[260].date())])
    for sub in ("", "shadow/rsi2_timestop", "shadow/rsi2_sectorcap"):
        d = tmp_path / sub
        assert (d / "trades.csv").exists() and (d / "equity.csv").exists() and (d / "next_orders.csv").exists() and (d / "summary.md").exists()
    assert "SHADOW VARIANT" in (tmp_path / "shadow/rsi2_timestop/summary.md").read_text()
    assert "SHADOW" not in (tmp_path / "summary.md").read_text()
    cmp_ = (tmp_path / "comparison.md").read_text()
    assert cmp_.count("shadow") >= 3 and "registered" in cmp_
    alone = run_backtest(p, RSI2Pullback(), Config(capital=1_000_000, max_positions=10, start=p.dates[260], sectors=run_paper.read_sectors(tmp_path / "members.csv")))
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "trades.csv", parse_dates=["entry_date", "exit_date"]).reset_index(drop=True),
                                  alone.trades.reset_index(drop=True), check_dtype=False, atol=1e-6)      # the shadows leave the registered record untouched


def _first_session_fixture(monkeypatch, end="2026-12-21", now="2026-12-22 14:00", omit=(), regime_missing=False):
    """Real runner/engine, synthetic inputs, exact frozen registration dates."""
    dates = pd.bdate_range(end=end, periods=300)
    dates = dates.difference(pd.to_datetime(list(omit)))
    p = synthetic_panel(3, 2, seed=71)
    frames = {s: pd.DataFrame({c: getattr(p, c)[s].to_numpy()[-len(dates):]
                              for c in ("open", "high", "low", "close", "volume")}, index=dates)
              for s in p.symbols}
    benchmark = pd.Series(p.benchmark.to_numpy()[-len(dates):], index=dates)
    bench_df = pd.DataFrame({"close": benchmark})
    if regime_missing:
        bench_df = bench_df.drop(pd.Timestamp("2026-12-21"), errors="ignore")

    def members(index, out):
        (out / "members.csv").write_text("Symbol,Industry\n" + "\n".join(f"{s},Test" for s in frames) + "\n")
        return set(frames), "synthetic test"

    monkeypatch.setattr(run_paper, "market_now", lambda: pd.Timestamp(now, tz="Asia/Kolkata"))
    monkeypatch.setattr(run_paper, "load_members", members)
    monkeypatch.setattr(run_paper, "download_frames", lambda s, w: (frames, bench_df))
    monkeypatch.setattr(run_paper, "load_known_actions", lambda: pd.DataFrame(columns=["symbol", "date", "type", "note"]))
    monkeypatch.setattr(run_paper, "fetch_close", lambda tk, w: benchmark)
    monkeypatch.setattr(run_paper, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    return benchmark


def test_first_forward_session_rejects_old_prices_even_within_five_days(monkeypatch, tmp_path):
    _first_session_fixture(monkeypatch, end="2026-12-18")
    with pytest.raises(SystemExit, match="No forward-period prices.*2026-12-18"):
        run_paper.main(["--out", str(tmp_path)])
    assert not list(tmp_path.rglob("equity.csv"))
    assert not list(tmp_path.rglob("next_orders.csv"))


def test_first_forward_session_generates_all_three_ledgers_and_excludes_partial_day(monkeypatch, tmp_path):
    # The next day's partial bar is already present, but it is only 14:00 IST.
    _first_session_fixture(monkeypatch, end="2026-12-22")
    run_paper.main(["--out", str(tmp_path)])
    for sub in ("", "shadow/rsi2_timestop", "shadow/rsi2_sectorcap"):
        d = tmp_path / sub
        eq = pd.read_csv(d / "equity.csv", index_col=0)
        assert list(eq.index) == ["2026-12-21"]
        assert eq.iloc[0, 0] == pytest.approx(1_000_000)
        assert (d / "orders/2026-12-21.csv").is_file()
        assert not (d / "orders/2026-12-22.csv").exists()
        assert "no substitution or forward filling" in (d / "summary.md").read_text()
    assert (tmp_path / "comparison.md").is_file()


@pytest.mark.parametrize("defect", ["none", "stale", "nan", "zero", "inf"])
def test_invalid_nifty500_blocks_all_ledgers(monkeypatch, tmp_path, defect):
    idx = _first_session_fixture(monkeypatch)
    if defect == "none":
        bad = None
    elif defect == "stale":
        bad = idx.iloc[:-1]
    else:
        bad = idx.copy()
        bad.iloc[-1] = {"nan": np.nan, "zero": 0, "inf": np.inf}[defect]
    monkeypatch.setattr(run_paper, "fetch_close", lambda tk, w: bad)
    with pytest.raises(SystemExit, match="Nifty 500"):
        run_paper.main(["--out", str(tmp_path)])
    assert not list(tmp_path.rglob("equity.csv"))


def test_missing_regime_index_does_not_use_forward_fill(monkeypatch, tmp_path):
    _first_session_fixture(monkeypatch, regime_missing=True)
    with pytest.raises(SystemExit, match="Nifty 50 regime index missing/invalid close"):
        run_paper.main(["--out", str(tmp_path)])
    assert not list(tmp_path.rglob("equity.csv"))


def test_missing_registered_initial_session_cannot_shift_start(monkeypatch, tmp_path):
    _first_session_fixture(monkeypatch, end="2026-12-22", now="2026-12-22 19:00", omit=("2026-12-21",))
    with pytest.raises(SystemExit, match="Missing registered first session 2026-12-21"):
        run_paper.main(["--out", str(tmp_path)])
    assert not list(tmp_path.rglob("equity.csv"))


@pytest.mark.parametrize(("now", "expected"), [
    ("2026-12-21 12:29+00:00", "2026-12-18"),
    ("2026-12-21 12:30+00:00", "2026-12-21"),
    ("2026-12-21 21:13+00:00", "2026-12-21"),
    ("2026-12-22 12:30+00:00", "2026-12-22"),
    ("2026-12-25 12:30+00:00", "2026-12-24"),
    ("2026-12-27 12:30+00:00", "2026-12-24"),
])
def test_expected_session_uses_ist_cutoff_and_verified_2026_holidays(now, expected):
    assert run_paper.expected_session(pd.Timestamp(now)) == pd.Timestamp(expected)
