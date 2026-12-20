import pathlib

import pandas as pd

import analyze_rsi2 as a
from algo.data import synthetic_panel


def test_analysis_runs_end_to_end_and_reconciles(monkeypatch, tmp_path):
    p = synthetic_panel(30, 10, seed=11)
    monkeypatch.setattr(a, "load_members", lambda i, o: (set(p.symbols), "test"))
    monkeypatch.setattr(a, "load_panel", lambda reg, m, w, t: (p, {s: 0 for s in p.symbols}))
    monkeypatch.setattr(a.nse, "fetch_constituents", lambda i: (pd.DataFrame({"Symbol": list(p.symbols), "Industry": [f"S{k % 4}" for k in range(len(p.symbols))]}), ""))
    a.main(["--out", str(tmp_path), "--window-from", str(p.dates[1800].date()), "--long-from", str(p.dates[600].date())])
    text = (tmp_path / "analysis.md").read_text()
    for h in ("### 1. Gross versus net", "### 2. Cost breakdown", "### 3. Counterfactual", "### 10. Market conditions", "year by year"):
        assert h in text
    t = pd.read_csv(tmp_path / "trades_enriched_2026.csv")
    assert abs((t["raw_pnl"] - t["slippage"] - t["costs"] - t["net_pnl"]).abs().max()) < 1e-6      # raw - slippage - charges = net, trade by trade
    assert {"exit_cause", "market", "sector"} <= set(t.columns)
