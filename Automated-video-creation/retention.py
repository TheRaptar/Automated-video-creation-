"""
Daily analytics: audience retention, watch time, subscribers and followers, saved into state.json.

Publishes nothing. YouTube needs the yt-analytics.readonly scope; Instagram needs
instagram_manage_insights. Run: python retention.py
"""
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests

import analytics_optimizer

STATE = Path(__file__).with_name("state.json")
YT_REPORTS = "https://youtubeanalytics.googleapis.com/v2/reports"
YT_DATA = "https://www.googleapis.com/youtube/v3"


def _get(http, url, params, token=None):
    r = http(url, params=params, headers={"Authorization": f"Bearer {token}"} if token else {}, timeout=45)
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.json().get('error', {}).get('message')}")
    return r.json()


def _age(rec) -> float:
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(rec["ts"])).total_seconds() / 86400
    except (KeyError, ValueError, TypeError):
        return 0.0


def _snapshot(state, **values) -> None:
    """One row per day; earlier days are never touched."""
    state.setdefault("channel_history", {}).setdefault(str(date.today()), {}).update(values)


def sync_youtube(state: dict, token: str, http=requests.get) -> int:
    records = {v["id"]: v for v in state.get("videos", []) if v.get("id")}
    if not records:
        return 0
    start = min((v.get("ts", "")[:10] for v in records.values() if v.get("ts")), default=str(date.today()))
    span = {"ids": "channel==MINE", "startDate": start, "endDate": str(date.today())}
    ids = list(records)[-200:]
    report = _get(http, YT_REPORTS, {**span, "dimensions": "video", "filters": "video==" + ",".join(ids),
                                     "sort": "-views", "maxResults": 200, "metrics":
                                     "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,shares"}, token)
    names = [c["name"] for c in report.get("columnHeaders", [])]
    updated, curves = 0, 0
    for row in report.get("rows") or []:
        data = dict(zip(names, row))
        rec = records.get(data.get("video"))
        if rec is None:
            continue
        stats = {"views": data.get("views", 0), "watch_minutes": data.get("estimatedMinutesWatched", 0),
                 "avg_view_sec": data.get("averageViewDuration", 0), "retention_pct": data.get("averageViewPercentage", 0),
                 "subs_gained": data.get("subscribersGained", 0), "shares": data.get("shares", 0)}
        rec["analytics"] = {**stats, "updated": str(date.today())}
        updated += 1
        # Analytics data arrives 2-3 days late, so the number used for learning is frozen at day 4
        if _age(rec) >= 4 and "mature_analytics" not in rec and stats["views"]:
            rec["mature_analytics"] = stats
        if "mature_analytics" in rec and "retention_curve" not in rec and curves < 25:
            curves += 1
            try:
                curve = _get(http, YT_REPORTS, {**span, "dimensions": "elapsedVideoTimeRatio",
                                                "filters": f"video=={rec['id']}", "metrics": "audienceWatchRatio"}, token)
                points = curve.get("rows") or []
                if points:  # share of viewers still watching at 10%, 50% and the end of the video
                    rec["retention_curve"] = {label: min(points, key=lambda p: abs(p[0] - at))[1]
                                              for label, at in (("hook", 0.1), ("middle", 0.5), ("end", 1.0))}
            except RuntimeError as exc:
                print(f"  retention curve unavailable: {exc}")
    channel = _get(http, f"{YT_DATA}/channels", {"part": "statistics", "mine": "true"}, token).get("items")
    if channel:
        s = channel[0]["statistics"]
        _snapshot(state, youtube_subscribers=int(s.get("subscriberCount", 0)), youtube_views=int(s.get("viewCount", 0)))
    return updated


def sync_instagram(state: dict, token: str, user_id: str, http=requests.get) -> int:
    base = analytics_optimizer.IG_GRAPH_BASE
    updated, refused = 0, []
    for rec in state.get("ig_videos", []):
        if not rec.get("media_id"):
            continue
        try:
            payload = _get(http, f"{base}/{rec['media_id']}/insights", {
                "metric": "views,reach,likes,comments,shares,saved,ig_reels_avg_watch_time", "access_token": token})
        except RuntimeError as exc:
            refused.append(str(exc))
            continue
        m = analytics_optimizer._parse_ig_insights(payload)
        if "views" not in m:
            continue
        seconds = m.get("ig_reels_avg_watch_time", 0) / 1000
        length = float(rec.get("duration_sec") or 0)
        stats = {"views": m["views"], "reach": m.get("reach", 0), "avg_view_sec": round(seconds, 2),
                 "retention_pct": round(100 * seconds / length, 1) if length else 0,
                 "shares": m.get("shares", 0), "saves": m.get("saved", 0)}
        rec.update(plays=m["views"], likes=m.get("likes", 0), comments=m.get("comments", 0),
                   shares=stats["shares"], saves=stats["saves"], avg_watch_ms=m.get("ig_reels_avg_watch_time", 0))
        rec["analytics"] = {**stats, "updated": str(date.today())}
        if _age(rec) >= 3 and "mature_analytics" not in rec:
            rec["mature_analytics"] = stats
        updated += 1
    if refused:
        print(f"  Instagram refused insights for {len(refused)} posts, e.g. {refused[0]}")
    if refused and not updated:
        raise RuntimeError(refused[0])
    profile = _get(http, f"{base}/{user_id}", {"fields": "followers_count", "access_token": token})
    _snapshot(state, instagram_followers=profile.get("followers_count", 0))
    return updated


def main() -> None:
    import upload_instagram
    import upload_youtube

    state = json.loads(STATE.read_text(encoding="utf-8"))
    failed = []
    for name, job in (
        ("YouTube", lambda: sync_youtube(state, upload_youtube.get_access_token())),
        ("Instagram", lambda: sync_instagram(state, upload_instagram.get_token(), upload_instagram.IG_USER_ID)),
    ):
        try:
            print(f"::notice title={name}::analytics saved for {job()} videos")
        except (Exception, SystemExit) as exc:  # one platform failing must not lose the other's data
            text = str(exc).replace(os.environ.get("IG_ACCESS_TOKEN") or "\0", "***")[:300]
            print(f"::error title={name}::analytics sync failed: {text}")
            failed.append(name)
    analytics_optimizer.update_growth_weights(state)
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
