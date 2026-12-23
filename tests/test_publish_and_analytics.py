"""Duplicate-upload, analytics and hashtag regressions. No network."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Automated-video-creation"))

import analytics_optimizer  # noqa: E402
import growth_optimizer  # noqa: E402
import upload_instagram  # noqa: E402
import upload_youtube  # noqa: E402


def _video(tmp_path, content=b"video-one"):
    (tmp_path / "video.mp4").write_bytes(content)
    (tmp_path / "metadata.json").write_text('{"title": "t"}')
    return tmp_path / "video.mp4", tmp_path / "metadata.json"


def test_youtube_does_not_upload_the_same_file_twice(tmp_path, monkeypatch):
    import publish_ledger
    video, meta = _video(tmp_path)
    publish_ledger.record(video, "youtube", "abc")
    monkeypatch.setattr(upload_youtube, "start_session", lambda *a: (_ for _ in ()).throw(AssertionError("uploaded")))
    assert upload_youtube._upload_one(video, meta, "tok", True, {}, 5) is True
    assert publish_ledger.published(video, "instagram") is None
    video.write_bytes(b"a new render")
    assert publish_ledger.published(video, "youtube") is None


def test_instagram_does_not_post_the_same_file_twice(tmp_path):
    import publish_ledger
    video, meta = _video(tmp_path)
    publish_ledger.record(video, "instagram", "123")
    assert upload_instagram._publish_single_reel(video, meta, "ig", "tok", {}, 10) is True


class _Response:
    def __init__(self, ok, body):
        self.ok, self.status_code, self.text, self._body = ok, 200 if ok else 400, str(body), body

    def json(self):
        return self._body


def test_unavailable_insights_are_not_recorded_as_zero_views():
    def get(url, **kwargs):
        if url.endswith("/insights"):
            return _Response(False, {"error": {"message": "missing permission"}})
        return _Response(True, {"like_count": 0, "comments_count": 0})

    record = {"media_id": "1", "ts": "2026-01-01T00:00:00+00:00"}
    analytics_optimizer.sync_instagram_metrics({"ig_videos": [record]}, token="t", http_get=get, force=True)
    assert "plays" not in record and "engagement_score" not in record


def test_hashtags_do_not_split_accented_words():
    tags = growth_optimizer.clean_niche_hashtags(
        ["#Danse"], "Le génie caché", "Le génie caché", "animated_comedy", "", "fr")
    assert "#Danse" in tags
    assert not {"#Nie", "#Cach", "#Le"} & set(tags)
