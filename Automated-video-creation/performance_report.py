"""Which languages and topics perform: python performance_report.py  (platforms are never mixed)."""
import json
from pathlib import Path
from statistics import median


def report(state: dict) -> str:
    lines = []
    for platform, key, metric in (("YouTube views", "videos", "views"), ("Instagram plays", "ig_videos", "plays")):
        rows = [r for r in state.get(key, []) if r.get(metric)]
        lines.append(f"\n== {platform}: {len(rows)} measured of {len(state.get(key, []))} published ==")
        for dim in ("language", "category", "style"):
            groups = {}
            for r in rows:
                groups.setdefault(r.get(dim) or "unknown", []).append(r[metric])
            for name, values in sorted(groups.items(), key=lambda kv: -median(kv[1])):
                note = "  (too few to judge)" if len(values) < 5 else ""
                lines.append(f"{dim:<9}{name:<22}videos={len(values):<4}median={median(values):g}{note}")
    history = state.get("channel_history", {})
    for day in sorted(history)[-7:]:
        lines.append(f"{day}  " + "  ".join(f"{k}={v}" for k, v in sorted(history[day].items())))
    kept = [v["analytics"]["retention_pct"] for v in state.get("videos", []) if v.get("analytics", {}).get("retention_pct")]
    if kept:
        lines.append(f"YouTube median retention: {median(kept):g}% across {len(kept)} videos")
    return "\n".join(lines)


if __name__ == "__main__":
    path = Path(__file__).with_name("state.json")
    print(report(json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}))
