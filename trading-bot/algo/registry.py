"""Dated hypothesis register for gate 2. The file's git history is the evidence that an entry predates its test."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "registry" / "hypotheses.json"


def is_registered(strategy: str, params: dict, path: Path = PATH, today: dt.date | None = None) -> bool:
    """True only for a written rationale with these exact settings, dated before today, for a strategy not tested earlier."""
    if not path.exists():
        return False
    reg = json.loads(path.read_text(encoding="utf-8"))
    if strategy in reg.get("tested_before_register", []):
        return False
    today = today or dt.date.today()
    return any(h.get("strategy") == strategy and h.get("params") == params and str(h.get("rationale", "")).strip()
               and dt.date.fromisoformat(h["registered_on"]) < today for h in reg.get("hypotheses", []))


def forward_test(strategy: str, params: dict, path: Path = PATH):
    """The forward-test registration for these exact settings, or None. Evidence counts only from its forward_start date."""
    if not path.exists():
        return None
    for h in json.loads(path.read_text(encoding="utf-8")).get("forward_tests", []):
        if h.get("strategy") == strategy and h.get("params") == params and str(h.get("rationale", "")).strip():
            return h
    return None
