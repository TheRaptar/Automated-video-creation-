"""
Copyright review gate. Original videos from make_video.py pass straight through.
Videos built from third-party footage need a license record AND a human approval.

  python publish_gate.py check  <folder with video.mp4 + metadata.json>
  python publish_gate.py approve <folder> --by "Your name"

This checks records, not the footage itself: it cannot predict every Content ID claim.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
APPROVALS = HERE / "approvals.json"
ALTERNATIVES = [
    "Use footage you recorded yourself, including your own gameplay where the publisher's video policy allows it.",
    "Use CC0, public-domain, Pexels or Pixabay clips, and the built-in procedural music.",
    "Ask the owner for written permission and record it as proof_ref in the permission manifest.",
    "Cover the trending topic with original animation and narration (make_video.py).",
]


def _sha(video: Path) -> str:
    h = hashlib.sha256()
    with open(video, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def is_third_party(meta: dict) -> bool:
    return bool(meta.get("licensed_media_addon")) or meta.get("source") == "licensed_media"


def assess(video: Path, meta: dict) -> dict:
    report = {"third_party": is_third_party(meta), "blockers": [], "warnings": []}
    if not report["third_party"]:
        return report
    ledger = _read(Path(os.environ.get("LICENSE_LEDGER") or HERE / "licensed_media_ledger.json"), {})
    digest = _sha(video)
    entry = next((e for e in ledger.get("entries", []) if e.get("output_sha256") == digest), None)
    if entry is None:
        report["blockers"].append("No license record matches this exact video file.")
        return report
    report["record_id"] = entry.get("record_id")
    description = str(meta.get("description", ""))
    sources = entry.get("video_sources", []) + entry.get("audio_sources", [])
    if not entry.get("video_sources"):
        report["blockers"].append("The license record lists no video sources.")
    for src in sources:
        name = src.get("title") or src.get("asset_id")
        if src.get("verification_status") != "approved":
            report["blockers"].append(f"Source not license-approved: {name}")
        if src.get("permission_type") and not src.get("proof_ref"):
            report["blockers"].append(f"Permission without proof: {name}")
        if src.get("attribution_required") and str(src.get("attribution_text", "")) not in description:
            report["blockers"].append(f"Required credit missing from the description: {name}")
        if "SA" in str(src.get("license_code", "")).upper().split("-"):
            report["warnings"].append(f"Share-alike license, your video may need the same license: {name}")
    if len(entry.get("video_sources", [])) < 2:
        report["warnings"].append("Single source clip: higher risk of being treated as reused content.")
    report["warnings"].append("Licensed material can still receive Content ID claims; keep the proof to dispute them.")
    return report


def allowed(video: Path, meta: dict):
    if meta.get("placeholder_scenes"):
        return False, f"quality: {meta['placeholder_scenes']} scene(s) have only a placeholder picture"
    report = assess(video, meta)
    if not report["third_party"]:
        return True, "original content"
    if report["blockers"]:
        return False, "; ".join(report["blockers"])
    if _sha(video) not in _read(APPROVALS, {}):
        return False, "waiting for human approval (python publish_gate.py approve <folder>)"
    return True, "approved"


def approve(folder: Path, by: str) -> dict:
    video = folder / "video.mp4"
    report = assess(video, _read(folder / "metadata.json", {}))
    if report["blockers"]:
        raise PermissionError("; ".join(report["blockers"]))
    data = _read(APPROVALS, {})
    data[_sha(video)] = {"approved_by": by, "approved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         "record_id": report.get("record_id"), "warnings": report["warnings"]}
    APPROVALS.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return report


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["check", "approve"])
    p.add_argument("folder", type=Path)
    p.add_argument("--by", default="")
    args = p.parse_args()
    if args.action == "approve":
        if not args.by:
            sys.exit("--by is required so the record shows who approved it")
        report = approve(args.folder, args.by)
    else:
        report = assess(args.folder / "video.mp4", _read(args.folder / "metadata.json", {}))
    if report["third_party"]:
        report["safer_alternatives"] = ALTERNATIVES
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
