import pandas as pd

from run_pre2015 import frames_from_prices


def test_frames_from_prices_keeps_only_requested_symbols_and_positive_closes():
    d = pd.bdate_range("2008-01-01", periods=3)
    px = pd.DataFrame({"SYMBOL": ["A", "A", "A", "B"], "date": [d[0], d[1], d[1], d[0]], "OPEN": 1.0, "HIGH": 1.0, "LOW": 1.0,
                       "CLOSE": [1.0, 0.0, 2.0, 5.0], "TOTTRDQTY": 10})
    f = frames_from_prices(px, {"A"})
    assert list(f) == ["A"] and list(f["A"].columns) == ["open", "high", "low", "close", "volume"] and len(f["A"]) == 2
