import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from run_quant_data_feasibility import (history_defects, inspect_history,
                                       normalized_history, parse_udiff, reference_gap_rows)


def test_data_inspection_reports_missing_invalid_and_duplicate_rows():
    days = pd.to_datetime(["2026-12-14", "2026-12-16", "2026-12-16"])
    h = pd.DataFrame({"Open": [10., 10., 10.], "High": [11., 11., 11.],
                      "Low": [9., 9., 9.], "Close": [10., 10., 10.],
                      "Adj Close": [9., np.nan, 10.], "Volume": [100., 100., 100.],
                      "Dividends": [1., 0., 0.], "Stock Splits": [0., 0., 0.]}, index=days)
    ref = pd.bdate_range("2026-12-14", "2026-12-16")
    stat = inspect_history(normalized_history(h), ref)
    assert stat["invalid_rows"] == stat["duplicates"] == stat["reference_missing"] == 1
    assert stat["adjusted_diff"] == 1 and stat["distributions"] == 1
    assert len(stat["source_sha256"]) == 64


def test_missing_adjusted_prices_are_not_treated_as_valid():
    h = pd.DataFrame({"Close": [10.]}, index=pd.to_datetime(["2026-12-14"]))
    stat = inspect_history(h, h.index)
    assert stat["invalid_rows"] is None and stat["first"] == ""
    assert history_defects(h) is None


def test_defects_preserve_strict_price_validation_and_diagnose_tiny_breach():
    days = pd.date_range("2026-12-01", periods=5)
    h = pd.DataFrame({"Open": [10., 10., 10., 10., 10.],
                      "High": [11., 9.999999, 8., 11., 11.], "Low": [9., 9., 9., 9., 9.],
                      "Close": [10., 10., 10., 10., 10.], "Adj Close": [10., 10., 10., np.nan, 10.],
                      "Volume": [100., 100., 100., 100., -1.]}, index=days)
    flags = history_defects(h)
    assert flags.invalid.tolist() == [False, True, True, True, True]
    assert flags.tiny_ohlc_only.tolist() == [False, True, False, False, False]
    assert flags.high_below_ohlc.sum() == 2 and flags.low_above_ohlc.sum() == 1
    assert flags.price_nonfinite.sum() == 1 and flags.volume_invalid.sum() == 1
    assert inspect_history(h, days)["invalid_rows"] == 4
    assert h.loc[days[1], "High"] == 9.999999


def test_reference_gaps_include_edges_but_never_cross_cutoff():
    ref = pd.bdate_range("2026-12-14", "2026-12-22")
    h = pd.DataFrame({"Close": [1., 1.]}, index=pd.to_datetime(["2026-12-15", "2026-12-17"]))
    assert reference_gap_rows(h, ref, "2026-12-14", "2026-12-19") == [
        ("2026-12-14", "before_first"), ("2026-12-16", "internal"), ("2026-12-18", "after_last")]
    assert reference_gap_rows(pd.DataFrame(), ref, "2026-12-18", "2026-12-19") == [("2026-12-18", "no_data")]


def udiff(reported_date="2026-12-18"):
    csv = ("TradDt,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol,TtlTrfVal\n"
           f"{reported_date},NIFTYBEES,EQ,100,101,99,100,123,12300\n")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("daily.csv", csv)
    return b.getvalue()


def test_udiff_exact_date_and_raw_columns():
    f = parse_udiff(udiff(), pd.Timestamp("2026-12-18"))
    assert f.iloc[0]["SYMBOL"] == "NIFTYBEES" and f.iloc[0]["CLOSE"] == 100
    assert f.iloc[0]["TOTTRDQTY"] == 123 and f.iloc[0]["TOTTRDVAL"] == 12300
    with pytest.raises(ValueError, match="date mismatch"):
        parse_udiff(udiff("2026-12-17"), pd.Timestamp("2026-12-18"))
