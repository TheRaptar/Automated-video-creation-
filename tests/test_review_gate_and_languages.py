"""Copyright review gate and single-channel multilingual extras. No network."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Automated-video-creation"))

import multilingual  # noqa: E402
import publish_gate  # noqa: E402
import upload_instagram  # noqa: E402
import upload_youtube  # noqa: E402


@pytest.fixture
def licensed(tmp_path, monkeypatch):
    video = tmp_path / "video.mp4"
    video.write_bytes(b"footage")
    meta = {"title": "t", "licensed_media_addon": True, "description": "Video by Ann (CC BY 4.0)"}
    (tmp_path / "metadata.json").write_text(json.dumps(meta))
    source = {"asset_id": "a", "title": "clip", "verification_status": "approved", "license_code": "CC-BY-4.0",
              "attribution_required": True, "attribution_text": "Video by Ann (CC BY 4.0)"}
    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"entries": [{"record_id": "r", "output_sha256": publish_gate._sha(video),
                                                "video_sources": [source], "audio_sources": []}]}))
    monkeypatch.setenv("LICENSE_LEDGER", str(ledger))
    monkeypatch.setattr(publish_gate, "APPROVALS", tmp_path / "approvals.json")
    return tmp_path, video, meta


def test_original_videos_need_no_approval(tmp_path):
    (tmp_path / "v").write_bytes(b"x")
    assert publish_gate.allowed(tmp_path / "v", {"source": "trend"})[0]


def test_licensed_video_is_held_until_a_person_approves(licensed):
    folder, video, meta = licensed
    assert not publish_gate.allowed(video, meta)[0]
    publish_gate.approve(folder, "owner")
    assert publish_gate.allowed(video, meta)[0]
    video.write_bytes(b"re-rendered")
    assert not publish_gate.allowed(video, meta)[0]


def test_missing_credit_cannot_be_approved(licensed):
    folder, _, meta = licensed
    (folder / "metadata.json").write_text(json.dumps({**meta, "description": "no credit"}))
    with pytest.raises(PermissionError, match="credit"):
        publish_gate.approve(folder, "owner")


def test_both_uploaders_refuse_unapproved_footage(licensed, monkeypatch):
    folder, video, _ = licensed

    def forbidden(*a, **k):
        raise AssertionError("uploaded")

    monkeypatch.setattr(upload_youtube, "start_session", forbidden)
    assert upload_youtube._upload_one(video, folder / "metadata.json", "t", True, {}, 5) is False
    monkeypatch.setattr(upload_instagram, "upload_video", forbidden, raising=False)
    assert upload_instagram._publish_single_reel(video, folder / "metadata.json", "ig", "t", {}, 10) is False


def test_translations_reach_the_single_youtube_video():
    languages = {"en": {"name": "English"}, "ta": {"name": "Tamil"}, "hi": {"name": "Hindi"}}
    found = multilingual.localizations(
        lambda *a, **k: {"ta": {"title": "தலைப்பு", "description": "விவரம்"}, "hi": {"title": ""}},
        "Title", "Text", "en", languages)
    assert list(found) == ["ta"]
    body = upload_youtube.build_body({"title": "Title", "description": "Text", "language": "en",
                                      "localizations": found}, True)
    assert body["localizations"]["ta"]["title"] == "தலைப்பு"
    assert "localizations" not in upload_youtube.build_body({"title": "T", "description": "D"}, True)


def test_subtitles_end_with_the_video(tmp_path):
    multilingual.write_srt(["one", "two"], [2.0, 2.0], 3.0, tmp_path / "c.srt")
    assert "00:00:01,500 --> 00:00:03,000" in (tmp_path / "c.srt").read_text()
