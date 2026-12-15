import pandas as pd

from run_build_history import adjust, adjustment_factor, apply_renames


def test_split_and_bonus_text():
    assert adjustment_factor("Bonus 1:1") == 0.5
    assert adjustment_factor("Face Value Split From Rs 10/- To Rs 2/-") == 0.2
    assert adjustment_factor("Fv Splt Frm Rs10 To Re1") == 0.1
    assert adjustment_factor("Annual General Meeting/Dividend - 40%") is None


def test_only_price_confirmed_events_are_applied():
    d = pd.bdate_range("2005-01-03", periods=4)
    px = pd.DataFrame({"SYMBOL": "A", "date": d, "OPEN": [100, 100, 50, 50], "HIGH": [100, 100, 50, 50],
                       "LOW": [100, 100, 50, 50], "CLOSE": [100.0, 100, 50, 50], "TOTTRDQTY": [10, 10, 20, 20]})
    ev = pd.DataFrame({"SYMBOL": ["A", "A"], "date": [d[2], d[3]], "factor": [0.5, 0.5], "purpose": ["Bonus 1:1", "wrong"]})
    out, checks = adjust(px, ev)
    assert list(out["CLOSE"]) == [50, 50, 50, 50] and list(checks["applied"]) == [True, False]


def test_renames_give_history_the_later_symbol():
    df = pd.DataFrame({"SYMBOL": ["OLD", "OLD"], "date": pd.to_datetime(["2001-01-01", "2012-01-01"])})
    out = apply_renames(df, [(pd.Timestamp("2005-01-01"), "OLD", "NEW", "x")])
    assert list(out["SYMBOL"]) == ["NEW", "OLD"]
