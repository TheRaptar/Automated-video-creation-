"""Offline/synthetic tests; no market research trial is consumed."""
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path

import numpy as np
import pandas as pd

from algo.costs import DeliveryCosts
from algo.history_audit import match_splits, return_pairs, select_cohort, symbol_at
from algo.monthly_portfolio import simulate_monthly, volatility_weights
from algo.snapshot import snapshot
from run_pre2006_audit import audit


class ResearchInfraTests(unittest.TestCase):
    def test_snapshot_stability_and_mutation(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for root in map(Path, (a, b)):
                (root / "a").write_bytes(b"alpha")
                (root / "b").write_bytes(b"beta")
            x = snapshot(Path(a), ["a", "b"])
            self.assertEqual(x, snapshot(Path(b), ["b", "a"]))
            self.assertEqual(len(x["data_hash"]), 64)
            (Path(b) / "a").write_bytes(b"changed")
            self.assertNotEqual(x["data_hash"], snapshot(Path(b), ["a", "b"])["data_hash"])
            with self.assertRaises(ValueError):
                snapshot(Path(a), ["a", "a"])
            with self.assertRaises(ValueError):
                snapshot(Path(a), [Path(b) / "a"])

    def test_inverse_vol_and_risk_scale(self):
        index = pd.bdate_range("2020-01-01", periods=61)
        r = np.tile([.02, -.02], 30)
        close = pd.DataFrame({"A": np.r_[100, 100 * np.cumprod(1 + r)], "B": np.r_[100, 100 * np.cumprod(1 + r / 2)], "C": 100.0}, index=index)
        w = volatility_weights(close, ["A", "B"], "C")
        self.assertAlmostEqual(w["B"] / w["A"], 2, places=8)
        self.assertAlmostEqual(w.sum(), 1)
        self.assertGreater(w["C"], 0)
        cov = close[["A", "B"]].pct_change().dropna().cov().to_numpy() * 252
        self.assertAlmostEqual(np.sqrt(w[["A", "B"]].to_numpy() @ cov @ w[["A", "B"]].to_numpy()), .10)
        with self.assertRaises(ValueError):
            volatility_weights(close.iloc[:30], ["A", "B"], "C")

    def test_monthly_next_open_no_future_data_and_cash(self):
        dates = pd.to_datetime(["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-28", "2020-03-02", "2020-03-31"])
        op = pd.DataFrame({"A": [100, 100, 120, 120, 80, 80], "B": 100.0}, index=dates)
        cl = op.copy()
        seen = []
        def target(history):
            seen.append(history.index[-1])
            return {"A": .6, "B": .4} if history.index[-1].month == 1 else {"A": .2, "B": .8}
        result = simulate_monthly(op, cl, target, warmup=1)
        self.assertEqual(seen, [dates[1], dates[3]])
        self.assertEqual(result.trades.iloc[0]["date"], dates[2])
        self.assertAlmostEqual(result.trades.iloc[0]["fill"], 120 * 1.0005)
        self.assertEqual(result.units.loc[dates[1]].sum(), 0)
        self.assertTrue((result.cash >= 0).all())
        self.assertTrue((result.units >= -1e-9).all().all())
        self.assertTrue(np.allclose(result.equity, result.cash + (result.units * cl).sum(axis=1)))
        self.assertTrue((result.trades["charges"] > 0).all())
        self.assertAlmostEqual(result.trades.iloc[0]["charges"], DeliveryCosts().charges("BUY", result.trades.iloc[0]["fill"] * result.trades.iloc[0]["units"]))
        self.assertLessEqual(result.equity_tax_sensitivity, result.liquidation_value)
        self.assertLessEqual(result.all_short_tax_sensitivity, result.liquidation_value)
        changed = cl.copy()
        changed.loc[dates[4]:, "A"] = 999
        again = simulate_monthly(op, changed, target, warmup=1)
        pd.testing.assert_series_equal(result.equity.loc[:dates[3]], again.equity.loc[:dates[3]])
        pd.testing.assert_frame_equal(result.trades[result.trades.date <= dates[3]], again.trades[again.trades.date <= dates[3]])

    def test_terminal_tax_sensitivity_not_debited_during_simulation(self):
        class NoCosts:
            def charges(self, side, value):
                return 0.0
        dates = pd.to_datetime(["2020-01-31", "2020-02-03", "2020-02-28"])
        frame = pd.DataFrame({"A": [100., 100., 120.]}, index=dates)
        result = simulate_monthly(frame, frame, lambda _: {"A": 1.0}, warmup=1, slippage=0, costs=NoCosts())
        self.assertAlmostEqual(result.equity.iloc[-1], 1_200_000.)
        self.assertAlmostEqual(result.liquidation_value, 1_200_000.)
        self.assertAlmostEqual(result.all_short_tax_sensitivity, 1_160_000.)
        self.assertEqual(len(result.trades), 1)  # hypothetical final sale is not a historical fill

    def test_bad_prices_and_invalid_target_refused(self):
        dates = pd.to_datetime(["2020-01-31", "2020-02-03"])
        frame = pd.DataFrame({"A": [10.0, 11.0]}, index=dates)
        with self.assertRaises(ValueError):
            simulate_monthly(frame, frame, lambda _: {"A": 1.1}, warmup=1)
        bad = frame.copy()
        bad.iloc[1, 0] = np.nan
        with self.assertRaises(ValueError):
            simulate_monthly(frame, bad, lambda _: {"A": 1}, warmup=1)

    def test_cohort_and_symbol_changes_asof(self):
        frame = pd.DataFrame({"SYMBOL": [f"S{i:02d}" for i in range(40)], "SERIES": "EQ", "TOTTRDVAL": range(1, 41)})
        got = select_cohort(frame)
        self.assertEqual(len(set(got)), 20)
        self.assertEqual(got[0], "S39")
        self.assertEqual(got[-1], "S00")
        changes = [(pd.Timestamp("1997-01-01"), "ABC", "XYZ", "name"), (pd.Timestamp("2002-01-01"), "XYZ", "NEW", "name")]
        self.assertEqual(symbol_at("ABC", "1996-01-01", "1996-12-31", changes), "ABC")
        self.assertEqual(symbol_at("ABC", "1996-01-01", "2000-01-01", changes), "XYZ")
        self.assertEqual(symbol_at("ABC", "1996-01-01", "2005-01-01", changes), "NEW")

    def test_audit_fail_closed_with_unavailable_source(self):
        def fetch(day):
            return day, None, "error"
        modules = {
            "requests": SimpleNamespace(),
            "yfinance": SimpleNamespace(),
            "run_build_history": SimpleNamespace(fetch_day=fetch, fetch_actions=None, events_from_actions=None),
            "run_history_probe": SimpleNamespace(HOSTS=[], UA={}),
            "algo.official_names": SimpleNamespace(parse_symbol_changes=None),
        }
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules", modules):
            out = Path(tmp) / "audit"
            audit(out)
            self.assertIn("BLOCKED", (out / "summary.md").read_text())
            self.assertTrue((out / "snapshot.json").exists())
            self.assertFalse((out / "cohort.csv").exists())

    def test_audit_sample_with_available_mock_data(self):
        dates = pd.bdate_range("1996-01-01", "1996-01-10")
        def fetch(day):
            f = pd.DataFrame({"SYMBOL": [f"S{i:02d}" for i in range(30)], "SERIES": "EQ",
                              "TOTTRDVAL": list(range(1, 31)), "OPEN": 100., "HIGH": 101., "LOW": 99., "CLOSE": 100., "TOTTRDQTY": 100.})
            return day, f, "ok"
        def history(**kwargs):
            return pd.DataFrame({"Close": 100., "Stock Splits": 0.}, index=dates)
        response = SimpleNamespace(content=b"rename", raise_for_status=lambda: None)
        modules = {
            "requests": SimpleNamespace(get=lambda *a, **k: response),
            "yfinance": SimpleNamespace(Ticker=lambda s: SimpleNamespace(history=history)),
            "run_build_history": SimpleNamespace(fetch_day=fetch, fetch_actions=lambda *_: (pd.DataFrame(), []),
                events_from_actions=lambda _: (pd.DataFrame(columns=["SYMBOL", "date", "factor", "purpose"]), 0)),
            "run_history_probe": SimpleNamespace(HOSTS=["https://example.invalid"], UA={}),
            "algo.official_names": SimpleNamespace(parse_symbol_changes=lambda _: [(pd.Timestamp("1998-01-01"), "S29", "OTHER", "name")]),
        }
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules", modules), patch("run_pre2006_audit.sampled_days", return_value=list(dates)), patch.object(pd.DataFrame, "to_markdown", return_value="mock markdown"):
            out = Path(tmp) / "audit"
            audit(out)
            self.assertIn("NOT CLEARED", (out / "summary.md").read_text())
            table = pd.read_csv(out / "crosscheck.csv")
            self.assertEqual(len(table), 20)
            self.assertTrue((table["overlap"] == len(dates)).all())
            self.assertTrue((table["within_2pp"] == table["return_pairs"]).all())
            self.assertTrue((out / "snapshot.json").exists())

    def test_splits_and_return_crosscheck(self):
        dates = pd.to_datetime(["2000-01-03", "2000-01-04", "2000-06-01"])
        nse = pd.DataFrame({"date": dates, "CLOSE": [100.0, 50.0, 100.0]})
        independent = pd.DataFrame({"date": dates, "close": [50.0, 50.0, 100.0]})
        events = pd.DataFrame({"date": [dates[1]], "factor": [.5]})
        pairs = return_pairs(nse, independent, events)
        self.assertEqual(len(pairs), 1)  # no comparison across sampled months
        self.assertTrue(pairs.iloc[0]["applied"])
        self.assertAlmostEqual(pairs.iloc[0]["abs_difference"], 0.0)
        dup = pd.concat([events, events], ignore_index=True)
        self.assertEqual(match_splits(dup, events), (1, 2))


if __name__ == "__main__":
    unittest.main()
