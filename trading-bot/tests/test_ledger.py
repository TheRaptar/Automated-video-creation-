from datetime import date

import pytest

from algo import ledger as L


def _reg(tmp_path, hid="Q1", on="2026-12-21"):
    p = tmp_path / "reg.json"
    p.write_text('{"hypotheses": [{"id": "%s", "registered_on": "%s", "rationale": "x"}]}' % (hid, on))
    return p


def test_ledger_is_append_only_and_counts_trials(tmp_path):
    p = tmp_path / "l.csv"
    L.record("e1", "fam", "-", "exploration", "d", {"a": 1}, {"sharpe": 0.4}, path=p)
    L.record("e2", "fam", "-", "exploration", "d", {"a": 2}, {"sharpe": 0.5}, path=p)
    L.record("e3", "other", "-", "legacy", "d", {}, {"trials": 10}, path=p)
    assert L.trial_count(path=p) == 12 and L.trial_count("fam", path=p) == 2
    with pytest.raises(L.LedgerError, match="never changed"):
        L.record("e1", "fam", "-", "exploration", "d", {}, {}, path=p)


def test_confirmation_needs_earlier_registration_and_only_one_look(tmp_path):
    p, reg = tmp_path / "l.csv", _reg(tmp_path)
    with pytest.raises(L.LedgerError, match="not registered"):
        L.record("c0", "f", "Q9", "confirmation", "pre2006", {}, {}, path=p, registry=reg, today=date(2026, 12, 25))
    with pytest.raises(L.LedgerError, match="not registered"):                           # registered the same day: too late
        L.record("c1", "f", "Q1", "confirmation", "pre2006", {}, {}, path=p, registry=reg, today=date(2026, 12, 21))
    L.record("c2", "f", "Q1", "confirmation", "pre2006", {}, {"cagr": 0.1}, path=p, registry=reg, today=date(2026, 12, 22))
    with pytest.raises(L.LedgerError, match="single look"):
        L.record("c3", "f", "Q1", "confirmation", "pre2006", {}, {}, path=p, registry=reg, today=date(2026, 12, 23))
    L.record("c4", "f", "Q1", "confirmation", "us_markets", {}, {}, path=p, registry=reg, today=date(2026, 12, 23))   # a different dataset is a different look


def test_repository_ledger_has_legacy_counts():
    assert L.trial_count() >= 82 and L.rows()[0]["purpose"] == "legacy"
