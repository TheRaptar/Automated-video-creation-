"""Remembers, beside each rendered video, where it has already been published."""
import hashlib
import json
from pathlib import Path


def _digest(video: Path) -> str:
    h = hashlib.sha256()
    with open(video, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(video: Path) -> dict:
    try:
        return json.loads((video.parent / "published.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def published(video: Path, platform: str):
    """The platform's id if this exact file was already published there, else None."""
    return _load(video).get(_digest(video), {}).get(platform)


def record(video: Path, platform: str, media_id: str) -> None:
    data = _load(video)
    data.setdefault(_digest(video), {})[platform] = str(media_id)
    (video.parent / "published.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
