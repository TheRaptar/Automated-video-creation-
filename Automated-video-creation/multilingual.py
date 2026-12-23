"""Extras that let ONE video serve many languages: translated titles/descriptions, subtitles, audio tracks."""
import json
import subprocess
from pathlib import Path


def localizations(llm_json, title: str, description: str, primary: str, languages: dict) -> dict:
    """{lang: {title, description}} for every other supported language; {} if translation fails."""
    targets = {code: info["name"] for code, info in languages.items() if code != primary}
    prompt = (f"Translate this video title and description for these audiences: {json.dumps(targets)}.\n"
              "Use the words viewers in that language would search for. Stay accurate, no clickbait. "
              "Keep links, hashtags and credit lines unchanged.\n"
              f"Title: {json.dumps(title, ensure_ascii=False)}\nDescription: {json.dumps(description, ensure_ascii=False)}\n"
              'Return ONLY JSON: {"<language code>": {"title": "...", "description": "..."}}')
    data = llm_json(prompt, rounds=1, valid=lambda d: isinstance(d, dict) and any(k in d for k in targets))
    out = {}
    for code in targets:
        item = (data or {}).get(code)
        if isinstance(item, dict) and item.get("title") and item.get("description"):
            out[code] = {"title": str(item["title"])[:100].replace("<", "").replace(">", ""),
                         "description": str(item["description"])[:4900].replace("<", "").replace(">", "")}
    return out


def _stamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def write_srt(texts: list, durations: list, total: float, path: Path) -> None:
    """Scene captions, scaled so the last one ends with the video (transitions shorten it)."""
    scale, start, blocks = total / (sum(durations) or 1), 0.0, []
    for i, (text, dur) in enumerate(zip(texts, durations), 1):
        end = start + dur * scale
        blocks.append(f"{i}\n{_stamp(start)} --> {_stamp(end)}\n{text.strip()}\n")
        start = end
    path.write_text("\n".join(blocks), encoding="utf-8")


def studio_track(dub_video: Path, dub_seconds: float, primary_seconds: float, out: Path) -> bool:
    """Audio-only dub fitted to the primary video, for YouTube Studio's multi-language audio."""
    ratio = dub_seconds / primary_seconds
    if not 0.85 <= ratio <= 1.18:  # beyond this the speech sounds wrong
        return False
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(dub_video), "-vn", "-af", f"atempo={ratio:.5f}",
                    "-c:a", "aac", "-b:a", "160k", str(out)], check=True)
    return True
