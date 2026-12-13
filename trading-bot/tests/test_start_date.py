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
