"""Runs the real-data orchestrator end to end with every network call replaced by fakes (the previous version's glue was untested)."""
import numpy as np
import pandas as pd

import run_phase2
from algo.data import synthetic_panel
from algo.universe import Membership, save_membership_csv


def fake_world(monkeypatch, tri_ok=False):
    p = synthetic_panel(24, 9, seed=11)
    syms = p.symbols
    frames = {s: pd.DataFrame({"open": p.open[s], "high": p.high[s], "low": p.low[s], "close": p.close[s], "volume": p.volume[s]}) for s in syms}
    bench = pd.DataFrame({"close": p.benchmark})
    monkeypatch.setattr(run_phase2.nse, "fetch_constituents", lambda key, session=None: (pd.DataFrame({"Company Name": [f"{s} Ltd." for s in syms], "Symbol": syms}), "fake://list"))
    monkeypatch.setattr(run_phase2, "download_frames", lambda symbols, start, **k: ({s: frames[s] for s in symbols if s in frames}, bench))
    monkeypatch.setattr(run_phase2.nse, "fetch_tri", lambda *a, **k: pd.DataFrame())
    monkeypatch.setattr(run_phase2.nse, "fetch_dividend_yield", lambda *a, **k: pd.Series(dtype=float))
    monkeypatch.setattr(run_phase2.nse, "fetch_cash_index", lambda *a, **k: (pd.DataFrame(), None))
    etf = p.benchmark * (1.00004 ** np.arange(len(p.dates)))
    cash_etf = pd.Series(1000 * 1.05 ** (np.arange(len(p.dates)) / 252), index=p.dates)
    monkeypatch.setattr(run_phase2, "fetch_close", lambda tk, start: cash_etf if "LIQUID" in tk else etf)
    import algo.macro as macro
    monkeypatch.setattr(macro, "download_macro", lambda start, end=None, cache_dir="data_cache": p.macro)
    return p


def test_orchestrator_end_to_end_without_membership(monkeypatch, tmp_path):
    p = fake_world(monkeypatch)
    rows = run_phase2.main(["--index", "nifty50", "--null-runs", "10", "--no-sweep", "--out", str(tmp_path), "--membership-csv", str(tmp_path / "none.csv")])
    text = (tmp_path / "PHASE2_SUMMARY.md").read_text()
    assert len(rows) == 5 and all(not r["edge"] for r in rows)
    assert "survivorship" in text.lower() and "UNCONFIRMED" in text                   # ETF proxies were used, and are labelled as such
    assert "ASSUMED" not in text.split("## Results")[0] or "cash" not in text.split("## Results")[0].split("ASSUMED")[0][-80:]
    assert (tmp_path / "data_audit" / "summary.md").exists() and (tmp_path / "manifest.json").exists()


def test_orchestrator_with_point_in_time_membership(monkeypatch, tmp_path):
    p = fake_world(monkeypatch)
    syms = p.symbols
    m = Membership("nifty50", [(pd.Timestamp("2005-01-01"), frozenset(syms[:14]), "RECONSTRUCTED"), (pd.Timestamp("2016-01-04"), frozenset(syms[8:22]), "RECONSTRUCTED")])
    save_membership_csv(m, tmp_path / "m.csv")
    rows = run_phase2.main(["--index", "nifty50", "--null-runs", "10", "--no-sweep", "--out", str(tmp_path / "o"), "--membership-csv", str(tmp_path / "m.csv")])
    text = (tmp_path / "o" / "PHASE2_SUMMARY.md").read_text()
    assert "point-in-time membership" in text and "REDUCED but NOT removed" in text and (tmp_path / "o" / "membership_coverage.csv").exists()
    assert len(rows) == 5
