"""Append-only experiment ledger (research/ledger.csv). Every experiment is one row, so the number of trials behind any claim is known.
Purposes: exploration (may inform design), confirmation (single look at data the hypothesis was not designed on), forward (paper trading).
A confirmation row is refused unless the hypothesis was registered on an earlier day, and only one is allowed per hypothesis and dataset."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import subprocess
from datetime import date, datetime, timezone
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1] / "research" / "ledger.csv"
REGISTRY = Path(__file__).resolve().parents[1] / "registry" / "hypotheses.json"
FIELDS = ["utc_time", "experiment_id", "family", "hypothesis_id", "purpose", "dataset", "data_hash", "git_commit", "params", "metrics", "note"]
PURPOSES = ("exploration", "confirmation", "forward", "legacy")


class LedgerError(Exception):
    pass


def file_hash(paths) -> str:
    h = hashlib.sha256()
    for p in sorted(map(str, paths)):
        h.update(p.encode())
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def _commit() -> str:
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"][:10]
    try:
        return subprocess.run(["git", "rev-parse", "--short=10", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def rows(path: Path = LEDGER) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def trial_count(family: str | None = None, path: Path = LEDGER) -> int:
    """Number of experiments (legacy rows carry their own count in metrics.trials). Feeds the multiple-testing bar."""
    n = 0
    for r in rows(path):
        if family and r["family"] != family:
            continue
        n += int(json.loads(r["metrics"] or "{}").get("trials", 1)) if r["purpose"] == "legacy" else 1
    return n


def _registered(hypothesis_id: str, today: date, registry: Path) -> bool:
    if not registry.exists():
        return False
    data = json.loads(registry.read_text(encoding="utf-8"))
    for h in data.get("hypotheses", []) + data.get("forward_tests", []):
        if h.get("id") == hypothesis_id and h.get("registered_on") and date.fromisoformat(h["registered_on"]) < today and str(h.get("rationale", "")).strip():
            return True
    return False


def record(experiment_id: str, family: str, hypothesis_id: str, purpose: str, dataset: str, params: dict, metrics: dict, data_hash: str = "", note: str = "",
           path: Path = LEDGER, registry: Path = REGISTRY, today: date | None = None) -> dict:
    today = today or datetime.now(timezone.utc).date()
    if purpose not in PURPOSES:
        raise LedgerError(f"purpose must be one of {PURPOSES}")
    existing = rows(path)
    if any(r["experiment_id"] == experiment_id for r in existing):
        raise LedgerError(f"experiment id {experiment_id} already exists; ledger rows are never changed")
    if purpose == "confirmation":
        if not _registered(hypothesis_id, today, registry):
            raise LedgerError(f"{hypothesis_id} was not registered on an earlier day: a confirmation run is refused")
        if any(r["purpose"] == "confirmation" and r["hypothesis_id"] == hypothesis_id and r["dataset"] == dataset for r in existing):
            raise LedgerError(f"{hypothesis_id} has already had its single look at {dataset}")
    row = {"utc_time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "experiment_id": experiment_id, "family": family, "hypothesis_id": hypothesis_id,
           "purpose": purpose, "dataset": dataset, "data_hash": data_hash, "git_commit": _commit(), "params": json.dumps(params, sort_keys=True),
           "metrics": json.dumps(metrics, sort_keys=True, default=float), "note": note}
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    return row
