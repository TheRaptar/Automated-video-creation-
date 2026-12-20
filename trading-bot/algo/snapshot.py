"""Content-addressed research inputs. No credentials, network calls or machine-specific paths."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def snapshot(root: Path, paths) -> dict:
    """Return a canonical SHA-256 manifest of explicit files relative to root."""
    root = Path(root).resolve(strict=True)
    entries = {}
    for path in paths:
        p = (root / path).resolve(strict=True)
        name = p.relative_to(root).as_posix()
        if not p.is_file() or name in entries:
            raise ValueError(f"not a unique regular input file: {path}")
        h = hashlib.sha256()
        size = 0
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
                size += len(chunk)
        entries[name] = {"path": name, "bytes": size, "sha256": h.hexdigest()}
    if not entries:
        raise ValueError("cannot snapshot an empty input set")
    files = [entries[name] for name in sorted(entries)]
    canonical = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    return {"schema": 1, "data_hash": hashlib.sha256(canonical).hexdigest(), "files": files}
