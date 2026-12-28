"""Learning rules and content safety. No network."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Automated-video-creation"))

import analytics_optimizer  # noqa: E402
import growth_optimizer  # noqa: E402
import make_video  # noqa: E402


def _rec(style, value, days, key="views", **extra):
    ts = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    return {"style": style, "ts": ts, key: value, **extra}


def test_each_platform_is_compared_with_itself():
    state = {"videos": [_rec("horror", 1000, 5) for _ in range(3)] + [_rec("fable", 100, 5) for _ in range(3)],
             "ig_videos": [_rec("horror", 10, 5, "plays") for _ in range(3)] + [_rec("fable", 1, 5, "plays") for _ in range(3)]}
    weights = analytics_optimizer.update_growth_weights(state)["style"]
    assert weights["horror"] > 1.2 > 0.8 > weights["fable"]


def test_a_video_is_scored_once_and_not_before_three_days():
    young = _rec("horror", 5, 1)
    old = _rec("horror", 100, 4)
    state = {"videos": [young, old]}
    analytics_optimizer.update_growth_weights(state, min_samples=1)
    assert "mature_views" not in young and old["mature_views"] == 100
    old["views"] = 9999
    analytics_optimizer.update_growth_weights(state, min_samples=1)
    assert old["mature_views"] == 100


def test_consistently_poor_styles_stop_being_picked():
    state = {"videos": [_rec("good", 1000, 5) for _ in range(8)] + [_rec("bad", 1, 5) for _ in range(6)]}
    weights = analytics_optimizer.update_growth_weights(state)["style"]
    assert weights["bad"] == 0.5
    assert {growth_optimizer.select_bandit_choice(["good", "bad", "new"], weights, 1.0) for _ in range(60)} == {"good", "new"}


def test_no_unattended_health_persona_and_scripts_carry_quality_rules(monkeypatch):
    assert not any("Fitness" in c for c in make_video.DEFAULT_CATEGORIES)
    prompts = []
    monkeypatch.setattr(make_video, "OFFLINE", False)
    monkeypatch.setattr(make_video, "REVIEW", False)
    monkeypatch.setenv("CONTENT_MODE", "story")
    monkeypatch.setattr(make_video, "llm_json", lambda p, **k: prompts.append(p) or {
        "title": "t", "topic": "t", "scenes": [{"text": f"s{i}"} for i in range(8)]})
    for generate in (make_video.generate_short, make_video.generate_story):
        generate("x", [], {}, lang="en")
    assert all("Quality bar" in p for p in prompts) and len(prompts) == 2
