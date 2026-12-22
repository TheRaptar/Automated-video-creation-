import io
import zipfile

import numpy as np
import pandas as pd
import pytest

from run_quant_data_feasibility import inspect_history, normalized_history, parse_udiff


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
