import pandas as pd

from algo.benchmark import load_benchmark_tr
from algo.data import synthetic_panel
from algo.engine import Config, run_backtest
from algo.provenance import Manifest
from algo.strategies import STRATEGIES


def test_start_date_limits_trading_and_keeps_warmup():
    p = synthetic_panel()
    start = p.dates[len(p.dates) // 2]
    res = run_backtest(p, STRATEGIES["momentum"](regime=False), Config(start=start))
    assert res.equity.index[0] == start and res.equity.index[-1] == p.dates[-1]
    assert len(res.trades) and res.trades["entry_date"].min() > start
    assert res.n_positions.loc[:p.dates[len(p.dates) // 2 + 40]].max() > 0      # no fresh indicator warm-up after the start


def test_rejected_benchmark_proxy_is_explained():
    d = pd.bdate_range("2015-01-01", periods=300)
    price = pd.Series(range(100, 400), index=d, dtype=float)
    empty = lambda *a: pd.DataFrame()
    m = Manifest()
    _, status = load_benchmark_tr(price, "NIFTY 50", m, fetch_tri=empty, fetch_dy=lambda *a: pd.Series(dtype=float),
                                  fetch_proxy=lambda t: None, proxy_tickers=("NIFTYBEES.NS",))
    assert status == "ASSUMED" and "NIFTYBEES.NS: download failed" in m.to_markdown()


def test_bad_etf_prints_are_dropped_from_the_benchmark_proxy():
    d = pd.bdate_range("2015-01-01", periods=600)
    price = pd.Series([100 * 1.02 ** (i % 2) * 1.0003 ** i for i in range(600)], index=d)
    etf = price * 0.1 * pd.Series([1.00005 ** i for i in range(600)], index=d)
    etf.iloc[[200, 201, 400]] *= [0.1, 0.1, 1.15]
    m = Manifest()
    level, status = load_benchmark_tr(price, "NIFTY 50", m, fetch_tri=lambda *a: pd.DataFrame(), fetch_dy=lambda *a: pd.Series(dtype=float),
                                      fetch_proxy=lambda t: etf, proxy_tickers=("NIFTYBEES.NS",))
    assert status == "UNCONFIRMED" and "3 bad price days dropped" in m.to_markdown()
    assert level.pct_change().abs().max() < 0.05


def test_secondary_benchmark_is_reported_against_each_strategy():
    from algo.phase2 import secondary_markdown
    d = pd.bdate_range("2015-01-01", periods=600)
    nifty = pd.Series([100 * 1.0004 ** i for i in range(600)], index=d)
    md = secondary_markdown(nifty, [{"strategy": "momentum", "cagr": 0.0, "oos_cagr": 0.0}], d[420], 0.06)
    assert "not used by the gates" in md and "| momentum | -" in md
