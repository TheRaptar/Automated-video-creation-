import pytest
import numpy as np
import pandas as pd

from algo.acceptance import edge_claim_allowed, evaluate_gates, regime_buckets, rolling_excess_share, verdict
from algo.engine import Config


class R:
    def __init__(self, eq):
        self.equity = eq
        self.trades = pd.DataFrame()
        self.open_positions = pd.DataFrame()


def curves(edge_daily=0.0003, years=11, seed=0):
    idx = pd.bdate_range("2012-01-02", periods=int(252 * years))
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0004, 0.01, len(idx))
    price = pd.Series(100 * np.cumprod(1 + r), index=idx)
    bench = 1_000_000 * price / price.iloc[0]
    strat = bench * np.exp(edge_daily * np.arange(len(idx)))
    return R(strat), bench, price, idx[int(len(idx) * 0.7)]


def gates_for(res, bench, price, cut, **kw):
    return {g.id: g for g in evaluate_gates(res, bench, price, Config(max_adv_pct=0.02), cut, **kw)}


def test_regime_labels_are_causal_and_cover_all_three_buckets():
    _, _, price, _ = curves()
    lab = regime_buckets(price)
    assert set(lab.dropna()) == {"bull", "sideways", "bear"}
    short = regime_buckets(price.iloc[:1500])
    assert (lab.iloc[:1500].fillna("x") == short.fillna("x")).all()


def test_outperformer_passes_gate_1_underperformer_fails():
    res, bench, price, cut = curves(edge_daily=0.0003)
    assert gates_for(res, bench, price, cut)[1].status == "PASS"
    res2, bench2, price2, cut2 = curves(edge_daily=-0.0003)
    assert gates_for(res2, bench2, price2, cut2)[1].status == "FAIL"


def test_gate_5_uses_bonferroni_and_minimum_runs():
    res, bench, price, cut = curves()
    g = gates_for(res, bench, price, cut, null_p=0.004, n_null=1000, ic_t=3.5, n_variants=5)[5]
    assert g.status == "FAIL"                                           # 0.004 > 0.01/5
    assert gates_for(res, bench, price, cut, null_p=0.001, n_null=1000, ic_t=3.5, n_variants=5)[5].status == "PASS"
    assert gates_for(res, bench, price, cut, null_p=0.001, n_null=300, ic_t=3.5, n_variants=5)[5].status == "FAIL"   # too few runs
    assert gates_for(res, bench, price, cut)[5].status == "NOT_EVALUATED"


def test_gate_6_and_7_and_8():
    res, bench, price, cut = curves()
    g = gates_for(res, bench, price, cut)
    assert g[6].status == "NOT_EVALUATED"                               # no sector result supplied
    big = evaluate_gates(res, bench, price, Config(max_adv_pct=0.05), cut)
    assert {x.id: x for x in big}[6].status == "FAIL"
    sweep = pd.DataFrame({"oos_excess_cagr": [0.01] * 9 + [-0.01]})
    assert gates_for(res, bench, price, cut, sweep_df=sweep)[7].status == "PASS"
    assert gates_for(res, bench, price, cut, sweep_df=pd.DataFrame({"oos_excess_cagr": [0.01, -0.01]}))[7].status == "FAIL"
    assert g[8].status == "FAIL"
    assert gates_for(res, bench, price, cut, paper_months=6)[8].status == "FAIL"
    assert gates_for(res, bench, price, cut, paper_months=6, paper_rebalances=6)[8].status == "NOT_EVALUATED"
    assert gates_for(res, bench, price, cut, paper_months=6, paper_rebalances=6, paper_tracking_ok=True)[8].status == "PASS"


def test_no_edge_can_be_claimed_in_phase_2():
    res, bench, price, cut = curves(edge_daily=0.0005)                  # even a strong outperformer
    gates = evaluate_gates(res, bench, price, Config(max_adv_pct=0.02), cut)
    assert not edge_claim_allowed(gates) and verdict(gates).startswith("NOT PASSED")
    assert {g.id: g for g in gates}[2].status == "FAIL" and {g.id: g for g in gates}[4].status in ("PASS", "FAIL")


def test_rolling_windows_need_three_years():
    idx = pd.bdate_range("2020-01-01", periods=500)
    a = pd.Series(np.linspace(100, 120, 500), index=idx)
    assert rolling_excess_share(a, a)[1] == 0


def _fake_result(trades, open_pos=None, days=900, start="2020-01-01", level=1_000_000.0):
    from types import SimpleNamespace
    idx = pd.bdate_range(start, periods=days)
    return SimpleNamespace(equity=pd.Series(level, index=idx), trades=pd.DataFrame(trades),
                           open_positions=pd.DataFrame(open_pos if open_pos is not None else []))


def test_tax_rates_exemption_and_loss_rules():
    from algo.tax import year_tax
    assert year_tax(100_000, 0) == pytest.approx(20_000)
    assert year_tax(0, 225_000) == pytest.approx(0.125 * 100_000)            # Rs 1.25 lakh exempt
    assert year_tax(-50_000, 100_000) == 0                                  # short-term loss offsets a long-term gain
    assert year_tax(100_000, -50_000) == pytest.approx(20_000)              # long-term loss cannot offset a short-term gain
    assert year_tax(0, 225_000, all_short=True) == pytest.approx(45_000)


def test_after_tax_equity_pays_tax_at_year_end_and_gate_compares_to_buy_and_hold():
    from algo.tax import after_tax_equity, tax_gate
    tr = [{"entry_date": pd.Timestamp("2020-02-03"), "exit_date": pd.Timestamp("2020-06-01"), "net_pnl": 100_000.0, "days_held": 120}]
    res = _fake_result(tr)
    at = after_tax_equity(res)
    assert at.iloc[0] == 1_000_000 and at.iloc[-1] < res.equity.iloc[-1]
    bench = pd.Series(1_000_000.0, index=res.equity.index)
    ok, text = tax_gate(res, bench)
    assert isinstance(ok, bool) and "after-tax CAGR" in text


def test_limits_check_flags_concentrated_sector_and_unknown_sectors():
    from algo.risk_limits import limits_check
    idx = pd.bdate_range("2020-01-01", periods=300)
    rows = [{"symbol": f"S{i}.NS", "entry_date": idx[10], "exit_date": idx[200], "shares": 1000, "entry_price": 100.0} for i in range(3)]
    res = _fake_result(rows, days=300)
    ok, ev = limits_check(res, {f"S{i}": "Banks" for i in range(3)})          # 3 x 10% = 30% in one sector
    assert ok is False and "Banks" in ev
    ok, ev = limits_check(res, {"S0": "Banks"})
    assert ok is None and "cannot be checked" in ev
    ok, _ = limits_check(res, {"S0": "A", "S1": "B", "S2": "C"})
    assert ok is True


def test_forward_registration_matches_the_strategy_and_is_exact():
    from algo.registry import forward_test
    from algo.strategies import RSI2Pullback
    h = forward_test("rsi2", RSI2Pullback().params())
    assert h and h["forward_start"] == "2026-12-21" and h["min_paper_months"] == 6
    assert forward_test("rsi2", {**RSI2Pullback().params(), "entry_thr": 5.0}) is None
    assert forward_test("donchian", {}) is None
