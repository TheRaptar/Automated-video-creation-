import datetime as dt
import json

import numpy as np

from algo.data import synthetic_panel
from algo.engine import Config, run_backtest
from algo.registry import is_registered
from algo.strategies import STRATEGIES


def test_stock_that_stops_trading_is_written_off():
    p = synthetic_panel()
    base = run_backtest(p, STRATEGIES["momentum"](regime=False), Config(use_stops=False))
    held = base.open_positions["symbol"].iloc[0]
    cut = p.dates[-40]
    for f in (p.open, p.high, p.low, p.close, p.volume):
        f.loc[cut:, held] = np.nan
    res = run_backtest(p, STRATEGIES["momentum"](regime=False), Config(use_stops=False))
    gone = res.trades[(res.trades["symbol"] == held) & (res.trades["reason"] == "delisted")]
    assert len(gone) == 1 and held not in set(res.open_positions["symbol"])
    last = p.close[held].dropna().iloc[-1]
    assert abs(gone["exit_price"].iloc[0] / last - 0.70) < 0.01


def test_register_needs_earlier_date_exact_params_and_untested_strategy(tmp_path):
    f = tmp_path / "h.json"
    entry = {"strategy": "new", "params": {"n": 5}, "rationale": "why", "registered_on": "2026-01-01"}
    f.write_text(json.dumps({"tested_before_register": ["momentum"], "hypotheses": [entry, dict(entry, strategy="momentum")]}))
    day = dt.date(2026, 2, 1)
    assert is_registered("new", {"n": 5}, f, day)
    assert not is_registered("new", {"n": 6}, f, day)
    assert not is_registered("momentum", {"n": 5}, f, day)
    assert not is_registered("new", {"n": 5}, f, dt.date(2026, 1, 1))
