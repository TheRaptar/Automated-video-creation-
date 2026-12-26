"""Read-only credential check. Logs are public, so only pass/fail and counts are printed."""
import copy
import json
import os
from datetime import date, timedelta

import requests

SECRETS = [v for k, v in os.environ.items() if v and any(w in k for w in ("TOKEN", "SECRET", "KEY"))]


def note(name, ok, detail):
    if not name.startswith(("IG 4", "IG 5")) and ok:
        return
    text = str(detail)
    for s in SECRETS:
        text = text.replace(s, "***")
    text = text.replace("%", "%25").replace("\n", " ")[:600]
    print(f"::{'notice' if ok else 'error'} title={name}::{'PASS' if ok else 'FAIL'} {text}")


def check(name, fn):
    try:
        note(name, True, fn())
    except BaseException as exc:
        note(name, False, f"{type(exc).__name__}: {exc}")


def get(url, token=None, **params):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    r = requests.get(url, params=params, headers=headers, timeout=45)
    body = r.json()
    if not r.ok:
        e = body.get("error", {})
        raise RuntimeError(f"HTTP {r.status_code} code={e.get('code')} {e.get('message') if isinstance(e, dict) else e}")
    return body


def youtube():
    import upload_youtube
    try:
        token = upload_youtube.get_access_token()
    except BaseException as exc:
        note("YT 1 refresh token", False, exc)
        return
    note("YT 1 refresh token", True, "access token issued")
    scopes = {s.rsplit("/", 1)[-1] for s in get("https://oauth2.googleapis.com/tokeninfo", access_token=token).get("scope", "").split()}
    wanted = ["youtube.upload", "youtube.readonly", "youtube.force-ssl", "yt-analytics.readonly"]
    note("YT 2 scopes", set(wanted) <= scopes, f"granted={sorted(scopes)} missing={sorted(set(wanted) - scopes)}")
    data = "https://www.googleapis.com/youtube/v3"
    check("YT 2 channel read", lambda: f"channels returned={len(get(data + '/channels', token, part='statistics', mine='true').get('items', []))}")
    span = {"ids": "channel==MINE", "startDate": str(date.today() - timedelta(days=90)), "endDate": str(date.today()),
            "metrics": "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained"}
    api = "https://youtubeanalytics.googleapis.com/v2/reports"

    def report(**extra):
        r = get(api, token, **span, **extra)
        return f"rows={len(r.get('rows') or [])} columns={[c['name'] for c in r.get('columnHeaders', [])]}"

    check("YT 3 channel analytics", report)
    check("YT 3 per-video analytics", lambda: report(dimensions="video", sort="-views", maxResults=50))


def youtube_saving():
    import analytics_optimizer
    state = json.load(open("state.json", encoding="utf-8"))
    saved = sum("views" in v for v in state.get("videos", []))
    trial = copy.deepcopy(state)
    updated = analytics_optimizer.sync_youtube_metrics(trial, api_key=os.environ["YT_API_KEY"], force=True)
    if not updated:
        raise RuntimeError("sync updated nothing")
    fields = sorted({k for v in state.get("videos", []) for k in v if k in ("views", "likes", "comments", "watch_time", "retention")})
    return f"saved in repo for {saved}/{len(state.get('videos', []))} videos, fields={fields}, last sync={state.get('yt_metrics_synced_date')}; trial sync updated {updated}"


def instagram():
    import upload_instagram as ig
    token = ig.get_token()
    base = ig.IG_API
    check("IG 1 token", lambda: f"valid, identity readable={bool(get(base + '/me', access_token=token).get('id'))}")

    def debug():
        d = get(base + "/debug_token", input_token=token, access_token=token)["data"]
        return f"valid={d.get('is_valid')} type={d.get('type')} expires_at={d.get('expires_at')} scopes={d.get('scopes')}"

    check("IG 1 token details", debug)
    wanted = ["instagram_basic", "instagram_content_publish", "instagram_manage_insights", "instagram_manage_comments",
              "pages_show_list", "pages_read_engagement"]
    try:
        granted = [p["permission"] for p in get(base + "/me/permissions", access_token=token)["data"] if p["status"] == "granted"]
        note("IG 2-3 permissions", set(wanted) <= set(granted), f"granted={sorted(granted)} missing={sorted(set(wanted) - set(granted))}")
    except Exception as exc:
        note("IG 2-3 permissions", False, exc)
    def edge(path, fields):
        check("IG probe " + path, lambda: "count=%d with_ig=%d configured_id_listed=%s" % probe(path, fields))

    def probe(path, fields):
        rows = get(f"{base}/{path}", fields=fields, limit=50, access_token=token).get("data", [])
        ids = [(r.get("instagram_business_account") or {}).get("id") or (r.get("id") if "instagram" in path else None) for r in rows]
        return len(rows), len([i for i in ids if i]), ig.IG_USER_ID in ids

    edge("me/assigned_instagram_accounts", "id")
    edge("me/assigned_pages", "id,instagram_business_account")
    edge("me/accounts", "id,instagram_business_account")
    check("IG probe direct read of configured account", lambda: f"readable={'username' in get(f'{base}/{ig.IG_USER_ID}', fields='username', access_token=token)}, secret set={bool(os.environ.get('IG_USER_ID'))}")
    try:
        account = ig.get_instagram_account(token)
        note("IG publish account lookup", True, f"account found, is configured id={account == ig.IG_USER_ID}")
    except BaseException as exc:
        note("IG publish account lookup", False, exc)
        account = ig.IG_USER_ID  # still try the read-only calls directly
    check("IG publish permission", lambda: f"quota readable={bool(get(f'{base}/{account}/content_publishing_limit', access_token=token).get('data'))}")
    check("IG 4 account insights", lambda: "metrics=" + str([m["name"] for m in get(
        f"{base}/{account}/insights", metric="reach", period="day", access_token=token)["data"]]))
    try:
        media = get(f"{base}/{account}/media", fields="id,comments_count", limit=25, access_token=token)["data"]
    except Exception as exc:
        note("IG 4 media list", False, exc)
        return
    check("IG 4 media insights", lambda: "metrics=" + str([m["name"] for m in get(
        f"{base}/{media[0]['id']}/insights", metric="views,reach,shares,saved", access_token=token)["data"]]))
    target = max(media, key=lambda m: m.get("comments_count", 0))
    check("IG 5 read comments", lambda: f"request accepted, comments returned={len(get(base + '/' + target['id'] + '/comments', fields='id', access_token=token)['data'])} (media reports {target.get('comments_count', 0)})")


if __name__ == "__main__":
    instagram()
