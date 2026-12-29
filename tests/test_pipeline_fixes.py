"""Regression tests for video pipeline bugs. Offline; needs ffmpeg."""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Automated-video-creation"
sys.path.insert(0, str(APP))

import make_video  # noqa: E402
import upload_youtube  # noqa: E402


def test_workflow_save_step_stages_history_without_ig_token(tmp_path):
    workflow = (ROOT / ".github/workflows/daily.yml").read_text(encoding="utf-8")
    command = re.search(r"^ +(git add .*)$", workflow, re.M).group(1)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    for name in ("history.json", "state.json"):
        (tmp_path / name).write_text("{}")
    subprocess.run(["bash", "-c", command], cwd=tmp_path)
    staged = subprocess.run(["git", "diff", "--staged", "--name-only"], cwd=tmp_path,
                            capture_output=True, text=True).stdout.split()
    assert sorted(staged) == ["history.json", "state.json"]


def test_failed_dub_does_not_fail_the_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(make_video, "OFFLINE", True)
    monkeypatch.setattr(sys, "argv", ["make_video.py", "--format", "short", "--lang", "en", "--dub", "ta"])

    def boom(*args, **kwargs):
        sys.exit("Voice generation failed (edge-tts).")

    monkeypatch.setattr(make_video, "_render_language_variant", boom)
    make_video.main()
    assert (tmp_path / "output/video.mp4").exists()
    assert not (tmp_path / "output/lang_ta").exists()


def test_untranslated_dub_is_skipped(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(make_video, "OFFLINE", False)
    agent = make_video.RaptarAgent()
    monkeypatch.setattr(agent, "reason_json", lambda *a, **k: None)
    script = {"language": "en", "title": "t", "scenes": [{"text": "hello"}]}
    assert agent.translate_script(script, "ta").get("_translation_failed") is True


def test_thumbnail_is_written_beside_its_own_video(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make_video.WORK.mkdir()
    make_video.OUT.mkdir()
    dub = make_video.OUT / "lang_ta"
    dub.mkdir()
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=s=1280x720:d=2", "-pix_fmt", "yuv420p",
                    str(dub / "video.mp4")], check=True, capture_output=True)
    make_video.make_thumbnail(dub / "video.mp4", "Title", make_video.find_font("en"))
    assert (dub / "thumbnail.jpg").exists()
    assert not (make_video.OUT / "thumbnail.jpg").exists()


def test_localized_voice_never_falls_back_to_english(tmp_path, monkeypatch):
    voices = []

    async def fail(text, path, voice=None, rate=None):
        voices.append(voice)
        raise RuntimeError("temporary")

    monkeypatch.setattr(make_video, "OFFLINE", False)
    monkeypatch.setattr(make_video, "_tts", fail)
    monkeypatch.setattr(make_video.time, "sleep", lambda s: None)
    try:
        make_video.make_voice("வணக்கம்", tmp_path / "v.mp3", {"voice": "ta-IN-ValluvarNeural"})
    except SystemExit:
        pass
    assert set(voices) == {"ta-IN-ValluvarNeural"}


def test_model_cannot_override_the_narration_voice(monkeypatch):
    data = {"title": "t", "topic": "t", "voice_profile": {"voice": "made-up-voice", "rate": "fast"},
            "scenes": [{"text": f"scene {i}"} for i in range(7)]}
    monkeypatch.setattr(make_video, "OFFLINE", False)
    monkeypatch.setattr(make_video, "REVIEW", False)
    monkeypatch.setenv("CONTENT_MODE", "story")
    for generate in (make_video.generate_short, make_video.generate_story):
        monkeypatch.setattr(make_video, "llm_json", lambda *a, **k: {**data, "scenes": [dict(s) for s in data["scenes"]]})
        script = generate("x", [], {}, lang="ta")
        assert script["voice_profile"]["voice"].startswith("ta-")
