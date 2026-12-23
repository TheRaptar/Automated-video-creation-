"""Checks the real integrations without publishing anything: python preflight.py [accounts|render]"""
import json
import os
import subprocess
import sys
from pathlib import Path

import requests


def note(name: str, ok: bool, detail: str = "") -> None:
    text = f"{'PASS' if ok else 'FAIL'} {name}: {detail}".replace("%", "%25").replace("\n", " ")[:900]
    print(f"::{'notice' if ok else 'error'} title={name}::{text}")


def check(name, fn):
    try:
        note(name, True, str(fn()))
    except BaseException as exc:  # the upload modules report problems through sys.exit
        note(name, False, f"{type(exc).__name__}: {exc}")


def youtube():
    import upload_youtube
    token = upload_youtube.get_access_token()
    info = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": token}, timeout=30).json()
    scopes = " ".join(s.rsplit("/", 1)[-1] for s in info.get("scope", "").split())
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet,statistics,status", "mine": "true"},
                     headers={"Authorization": f"Bearer {token}"}, timeout=30).json()
    if r.get("items"):
        c = r["items"][0]
        s = c.get("statistics", {})
        channel = f"{c['snippet']['title']} subs={s.get('subscriberCount')} views={s.get('viewCount')} videos={s.get('videoCount')}"
    else:
        channel = "channel not readable: " + str(r.get("error", {}).get("message"))
    return f"token ok; scopes=[{scopes}]; {channel}"


def youtube_public():
    """Channel totals through the API key, which works without extra OAuth scopes."""
    state = json.loads(Path("state.json").read_text(encoding="utf-8"))
    base, key = "https://www.googleapis.com/youtube/v3", os.environ["YT_API_KEY"]
    video = requests.get(f"{base}/videos", params={"part": "snippet", "id": state["videos"][-1]["id"], "key": key}, timeout=30).json()
    channel = video["items"][0]["snippet"]["channelId"]
    c = requests.get(f"{base}/channels", params={"part": "snippet,statistics", "id": channel, "key": key}, timeout=30).json()["items"][0]
    s = c["statistics"]
    return f"{c['snippet']['title']}: subscribers={s.get('subscriberCount')} total_views={s.get('viewCount')} videos={s.get('videoCount')}"


def instagram():
    import upload_instagram as ig
    import analytics_optimizer as an
    token = ig.get_token()
    account = ig.get_instagram_account(token)
    base = ig.GRAPH_BASE
    profile = requests.get(f"{base}/{account}", params={"fields": "username,followers_count,media_count", "access_token": token}, timeout=30).json()
    media = requests.get(f"{base}/{account}/media", params={"fields": "id", "limit": 3, "access_token": token}, timeout=30).json()
    note("Instagram account", "username" in profile, json.dumps({k: v for k, v in profile.items() if k != "id"}))
    if not media.get("data"):
        raise RuntimeError(f"no readable media: {media.get('error', {}).get('message')}")
    r = requests.get(f"{base}/{media['data'][0]['id']}/insights",
                     params={"metric": "views,reach,shares,saved", "access_token": token}, timeout=30)
    if not r.ok:
        raise RuntimeError(f"insights refused: {r.json().get('error', {}).get('message')}")
    return f"insights readable: {an._parse_ig_insights(r.json())}"


def cloudinary():
    r = requests.get(f"https://api.cloudinary.com/v1_1/{os.environ['CLOUDINARY_CLOUD_NAME']}/ping",
                     auth=(os.environ["CLOUDINARY_API_KEY"], os.environ["CLOUDINARY_API_SECRET"]), timeout=30)
    r.raise_for_status()
    return r.json().get("status")


def render():
    proc = subprocess.run([sys.executable, "make_video.py", "--format", "short", "--lang", "en", "--dub", "hi"],
                          capture_output=True, text=True, timeout=1500)
    log = proc.stdout + proc.stderr
    print(log)
    warnings = [l.strip() for l in log.splitlines() if any(w in l.lower() for w in ("fallback", "fail", "skipping", "error"))]
    note("Render warnings", True, " | ".join(warnings[:8]) or "none")
    if proc.returncode:
        raise RuntimeError(log[-600:])
    meta = json.loads(Path("output/metadata.json").read_text(encoding="utf-8"))
    for video in [Path("output/video.mp4"), *Path("output").glob("lang_*/video.mp4")]:
        bad = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-f", "null", "-"], capture_output=True, text=True).stderr
        if bad:
            raise RuntimeError(f"{video} is corrupt: {bad[:200]}")
    return (f"title={meta['title']!r} translations={len(meta.get('localizations') or {})} "
            f"seconds={meta.get('duration_sec')} ai_clips={meta.get('ai_video_clips')} "
            f"dubs={[p.parent.name for p in Path('output').glob('lang_*/video.mp4')]} "
            f"studio={sorted(p.name for p in Path('output/studio').glob('*'))}")


if __name__ == "__main__":
    if "render" in sys.argv:
        check("Render with dub", render)
    else:
        check("YouTube", youtube)
        check("YouTube channel", youtube_public)
        check("Instagram", instagram)
        check("Cloudinary", cloudinary)
