"""
Routes each language to its own YouTube channel and Instagram account.

accounts.json groups languages into audiences (one key may hold several, e.g. ["es", "pt"]).
Credentials never go in that file. They are environment variables / GitHub secrets suffixed
with the account key in upper case:
  YouTube:   YT_REFRESH_TOKEN_TA  (YT_CLIENT_ID_TA + YT_CLIENT_SECRET_TA only if it has its own OAuth app)
  Instagram: IG_USER_ID_TA        (IG_ACCESS_TOKEN_TA only if the main token cannot reach it)
A language with no connected account publishes to the main account, so nothing stops publishing.

Run `python accounts.py` to see where each language goes and how it performs.
"""
import json
import os
from pathlib import Path

MAIN = "main"
CONFIG = Path(__file__).with_name("accounts.json")


def load_accounts() -> dict:
    # a broken file must stop publishing: guessing would post to the wrong audience
    return json.loads(CONFIG.read_text(encoding="utf-8"))["accounts"]


def account_for(language: str):
    """(key, settings) of the account that lists this language, else (MAIN, {})."""
    for key, settings in load_accounts().items():
        if language in settings.get("languages", []):
            return key, settings
    return MAIN, {}


def _env(name: str, key: str) -> str:
    return os.environ.get(f"{name}_{key.upper()}", "").strip()


def youtube_route(language: str):
    """(account, {"refresh_token", "client_id", "client_secret"})."""
    key, _ = account_for(language)
    own = key != MAIN and bool(_env("YT_REFRESH_TOKEN", key))
    creds = {}
    for field, name in (("refresh_token", "YT_REFRESH_TOKEN"), ("client_id", "YT_CLIENT_ID"),
                        ("client_secret", "YT_CLIENT_SECRET")):
        creds[field] = (_env(name, key) if own else "") or os.environ.get(name, "")
    return (key if own else MAIN), creds


def instagram_route(language: str):
    """(account, token, user_id). user_id is None for the main account."""
    key, _ = account_for(language)
    main_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if key == MAIN:
        return MAIN, main_token, None
    user_id, token = _env("IG_USER_ID", key), _env("IG_ACCESS_TOKEN", key)
    if user_id:
        return key, token or main_token, user_id
    if token:
        raise ValueError(f"IG_ACCESS_TOKEN_{key.upper()} is set but IG_USER_ID_{key.upper()} is missing")
    return MAIN, main_token, None


def configured_instagram_ids() -> set:
    return {_env("IG_USER_ID", key) for key in load_accounts()} - {""}


def overview(state: dict) -> str:
    lines = [f"{'language':<9}{'audience':<28}{'YouTube':<9}{'Instagram':<11}{'videos':>7}{'views':>9}{'reels':>7}"]
    for key, settings in load_accounts().items():
        for lang in settings.get("languages", []):
            videos = [v for v in state.get("videos", []) if v.get("language") == lang]
            reels = [r for r in state.get("ig_videos", []) if r.get("language") == lang]
            try:
                ig = instagram_route(lang)[0]
            except ValueError:
                ig = "ERROR"
            lines.append(f"{lang:<9}{settings.get('audience', ''):<28}{youtube_route(lang)[0]:<9}{ig:<11}"
                         f"{len(videos):>7}{sum(v.get('views') or 0 for v in videos):>9}{len(reels):>7}")
    return "\n".join(lines)


if __name__ == "__main__":
    state_file = Path(__file__).with_name("state.json")
    print(overview(json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}))
