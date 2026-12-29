"""Retention analytics and retention-based learning. No network."""
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Automated-video-creation"))

import analytics_optimizer  # noqa: E402
import make_video  # noqa: E402
import retention  # noqa: E402


def _ts(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


class _Reply:
    ok, status_code = True, 200

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


def _youtube(url, params, **kwargs):
    if "channels" in url:
        return _Reply({"items": [{"statistics": {"subscriberCount": "7", "viewCount": "900"}}]})
    if params["dimensions"] == "elapsedVideoTimeRatio":
        return _Reply({"rows": [[0.1, 0.9], [0.5, 0.6], [1.0, 0.3]]})
    names = ["video", "views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage",
             "subscribersGained", "shares"]
    return _Reply({"columnHeaders": [{"name": n} for n in names], "rows": [["old", 100, 50, 30, 62.5, 2, 1],
                                                                         ["new", 5, 1, 9, 20.0, 0, 0]]})


def test_youtube_retention_is_saved_and_frozen_after_four_days():
    state = {"videos": [{"id": "old", "ts": _ts(6), "title": "keep"}, {"id": "new", "ts": _ts(1)}],
             "channel_history": {"2000-01-01": {"youtube_subscribers": 1}}}
    assert retention.sync_youtube(state, "t", _youtube) == 2
    old, new = state["videos"]
    assert old["title"] == "keep" and old["mature_analytics"]["retention_pct"] == 62.5
    assert old["retention_curve"] == {"hook": 0.9, "middle": 0.6, "end": 0.3}
    assert new["analytics"]["retention_pct"] == 20.0 and "mature_analytics" not in new
    assert state["channel_history"]["2000-01-01"] == {"youtube_subscribers": 1}
    assert state["channel_history"][str(date.today())]["youtube_subscribers"] == 7


def test_instagram_watch_time_becomes_retention_and_followers_are_saved():
    def get(url, params, **kwargs):
        if url.endswith("/insights"):
            values = {"views": 40, "ig_reels_avg_watch_time": 9000, "saved": 1}
            return _Reply({"data": [{"name": k, "values": [{"value": v}]} for k, v in values.items()]})
        return _Reply({"followers_count": 12})

    state = {"ig_videos": [{"media_id": "1", "ts": _ts(5), "duration_sec": 45}]}
    assert retention.sync_instagram(state, "t", "u", get) == 1
    assert state["ig_videos"][0]["mature_analytics"]["retention_pct"] == 20.0
    assert state["channel_history"][str(date.today())]["instagram_followers"] == 12


def test_equal_views_but_longer_watching_wins():
    def rec(style, pct):
        return {"style": style, "ts": _ts(6), "views": 100, "mature_analytics": {"retention_pct": pct}}

    state = {"videos": [rec("held", 80) for _ in range(3)] + [rec("lost", 20) for _ in range(3)]}
    weights = analytics_optimizer.update_growth_weights(state)["style"]
    assert weights["held"] > 1 > weights["lost"]


def test_writer_is_told_which_openings_held_viewers():
    videos = [{"opening": f"line{i}", "mature_analytics": {"retention_pct": i * 10}} for i in range(1, 7)]
    hint = make_video._winners_hint({"videos": videos})
    assert "line6" in hint.split("lost viewers")[0] and "line1" in hint.split("lost viewers")[1]


def test_videos_are_short_and_dubs_do_not_keep_the_primary_headline(monkeypatch):
    monkeypatch.delenv("VIDEO_SECONDS", raising=False)
    prompts = []
    monkeypatch.setattr(make_video, "OFFLINE", False)
    monkeypatch.setattr(make_video, "REVIEW", False)
    monkeypatch.setenv("CONTENT_MODE", "story")
    monkeypatch.setattr(make_video, "llm_json", lambda p, **k: prompts.append(p) or {
        "title": "t", "topic": "t", "hook_text": "Who moved it?", "scenes": [{"text": f"s{i}"} for i in range(8)]})
    script = make_video.generate_short("x", [], {}, lang="en")
    assert script["hook_text"] == "Who moved it?" and "hook_text" in prompts[0]
    agent = make_video.RaptarAgent()
    monkeypatch.setattr(agent, "reason_json", lambda *a, **k: None)
    assert "hook_text" not in agent.translate_script(script, "ta")


def test_placeholder_videos_are_never_published(tmp_path):
    import publish_gate
    (tmp_path / "v").write_bytes(b"x")
    assert not publish_gate.allowed(tmp_path / "v", {"placeholder_scenes": 2})[0]
    assert publish_gate.allowed(tmp_path / "v", {"placeholder_scenes": 0})[0]


def test_dead_air_is_trimmed(tmp_path):
    import subprocess
    wav = tmp_path / "v.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=1", "-af", "adelay=600:all=1,apad=pad_dur=0.9",
                    str(wav)], check=True)
    make_video.trim_silence(wav)
    assert 0.9 < make_video.media_duration(wav) < 1.25


def test_scheduled_shorts_are_fact_checked_explainers(monkeypatch):
    prompts = []

    def llm(prompt, **kwargs):
        prompts.append(prompt)
        scenes = [{"text": f"s{i}", "search_terms": ["octopus"]} for i in range(7)]
        if "fact checker" in prompt:
            return {"scenes": [f"checked{i}" for i in range(7)]}
        return {"title": "t", "topic": "t", "subject": "octopus", "scenes": scenes}

    monkeypatch.delenv("CONTENT_MODE", raising=False)
    monkeypatch.setattr(make_video, "narration_seconds", lambda scenes, profile: 25.0)
    monkeypatch.setattr(make_video, "OFFLINE", False)
    monkeypatch.setattr(make_video, "llm_json", llm)
    script = make_video.generate_short(None, [], {}, lang="en")
    assert script["style"] == "fact" and script["subject"] == "octopus"
    assert script["_already_reviewed"] is True
    assert script["scenes"][0]["text"] == "checked0" and len(prompts) == 2


def test_near_black_footage_is_rejected(tmp_path):
    import subprocess
    for colour, usable in (("black", False), ("gray", True)):
        clip = tmp_path / f"{colour}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={colour}:s=64x64:d=2", "-pix_fmt", "yuv420p",
                        str(clip)], check=True)
        assert make_video.bright_enough(clip) is usable


def test_footage_that_describes_the_search_ranks_first(monkeypatch):
    monkeypatch.setattr(make_video, "CLIP_SUBJECT", ["crater"])
    clips = ["/video/waterfall-in-iceland-1/", "/video/burning-gas-crater-2/"]
    assert make_video.rank_by_match(clips, str, "gas fire")[0].endswith("crater-2/")


def test_long_narration_is_cut_to_length_keeping_opening_and_payoff(monkeypatch):
    scenes = [{"text": f"s{i}", "search_terms": ["x"]} for i in range(9)]
    monkeypatch.setattr(make_video, "narration_seconds", lambda s, p: 6.0 * len(s))
    monkeypatch.setattr(make_video, "llm_json", lambda *a, **k: None)
    cut = make_video.fit_narration(scenes, {}, 30, "Tamil")
    assert len(cut) == 5 and cut[0]["text"] == "s0" and cut[-1]["text"] == "s8"


def test_writer_hashtags_are_not_mixed_with_title_fragments():
    import growth_optimizer
    tags = growth_optimizer.clean_niche_hashtags(["#Aviation", "#AirplaneWindow", "#Engineering"],
                                                 "Trou dans le hublot", "Trou dans le hublot", "fact", "", "fr")
    assert tags == ["#Aviation", "#AirplaneWindow", "#Engineering"]
