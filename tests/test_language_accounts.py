"""Per-language YouTube / Instagram routing. No network."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Automated-video-creation"))

import accounts  # noqa: E402
import analytics_optimizer  # noqa: E402
import make_video  # noqa: E402
import upload_instagram  # noqa: E402
import upload_youtube  # noqa: E402


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    for name in list(__import__("os").environ):
        if name.startswith(("YT_", "IG_", "CLOUDINARY_")):
            monkeypatch.delenv(name)
    for name in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "IG_ACCESS_TOKEN",
                 "CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        monkeypatch.setenv(name, "main-" + name)
    monkeypatch.chdir(tmp_path)


def _outputs(*languages):
    for i, lang in enumerate(languages):
        folder = Path("output") if i == 0 else Path("output") / f"lang_{lang}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "video.mp4").write_bytes(lang.encode())
        (folder / "metadata.json").write_text(json.dumps({"title": lang, "language": lang}))


def test_every_dubbing_language_has_an_account_entry():
    for lang in make_video.LANGUAGES:
        assert accounts.account_for(lang)[0] == lang


def test_unconnected_languages_keep_publishing_to_the_main_account(monkeypatch):
    assert accounts.youtube_route("ta")[0] == "main"
    assert accounts.instagram_route("ta") == ("main", "main-IG_ACCESS_TOKEN", None)
    monkeypatch.setenv("YT_REFRESH_TOKEN_TA", "tamil")
    monkeypatch.setenv("IG_USER_ID_TA", "42")
    assert accounts.youtube_route("ta")[1]["refresh_token"] == "tamil"
    assert accounts.instagram_route("ta") == ("ta", "main-IG_ACCESS_TOKEN", "42")
    assert accounts.youtube_route("hi")[0] == "main"


def test_half_configured_instagram_account_is_not_posted_to_main(monkeypatch):
    monkeypatch.setenv("IG_ACCESS_TOKEN_TA", "tamil")
    with pytest.raises(ValueError):
        accounts.instagram_route("ta")


def test_youtube_sends_each_language_to_its_channel_and_survives_a_broken_one(monkeypatch):
    _outputs("en", "hi", "ta")
    monkeypatch.setenv("YT_REFRESH_TOKEN_TA", "tamil")
    monkeypatch.setenv("YT_REFRESH_TOKEN_HI", "expired")

    def token(creds=None):
        refresh = (creds or {}).get("refresh_token", "main-YT_REFRESH_TOKEN")
        if refresh == "expired":
            sys.exit("invalid_grant")
        return refresh

    sent = []
    monkeypatch.setattr(upload_youtube, "get_access_token", token)
    monkeypatch.setattr(upload_youtube, "_upload_one",
                        lambda v, m, tok, syn, state, cap, account: sent.append((account, tok)) or True)
    with pytest.raises(SystemExit, match="hi"):
        upload_youtube.main()
    assert sent == [("main", "main-YT_REFRESH_TOKEN"), ("ta", "tamil")]


def test_instagram_sends_each_language_to_its_account(monkeypatch):
    _outputs("en", "ta")
    monkeypatch.setenv("IG_USER_ID_TA", "42")
    sent = []
    monkeypatch.setattr(upload_instagram, "get_instagram_account", lambda token, user_id=None: user_id or "1")
    monkeypatch.setattr(upload_instagram, "_publish_single_reel",
                        lambda v, m, ig, tok, state, limit, account: sent.append((account, ig)) or True)
    upload_instagram.main()
    assert sent == [("main", "1"), ("ta", "42")]


def test_insights_are_read_only_for_the_owning_account():
    asked = []

    def get(url, **kwargs):
        asked.append(url)
        raise RuntimeError("offline")

    state = {"ig_videos": [{"media_id": "old"}, {"media_id": "tam", "account": "ta"}]}
    analytics_optimizer.sync_instagram_metrics(state, token="t", http_get=get, account="ta")
    assert asked and all("/tam" in url for url in asked)
