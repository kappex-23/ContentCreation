"""Instagram: Reels veroeffentlichen und Kennzahlen abrufen.

Nutzt die "Instagram API mit Instagram-Login" (graph.instagram.com). Dafuer
braucht es ein Creator- oder Business-Konto und einen langlebigen Access-Token.
Videos werden direkt per "resumable upload" hochgeladen, ein eigener Webserver
ist nicht noetig.
"""
from __future__ import annotations

import time
from pathlib import Path

import requests

from . import config

GRAPH = "https://graph.instagram.com"


def _token() -> str:
    token = config.env("INSTAGRAM_ACCESS_TOKEN")
    if not token:
        raise RuntimeError("INSTAGRAM_ACCESS_TOKEN fehlt in .env. Siehe README, Abschnitt Instagram.")
    return token


def _url(path: str) -> str:
    return f"{GRAPH}/{config.env('INSTAGRAM_API_VERSION', 'v23.0')}/{path.lstrip('/')}"


def _user_id() -> str:
    return config.env("INSTAGRAM_USER_ID") or "me"


def _check(resp: requests.Response) -> dict:
    data = resp.json() if resp.content else {}
    if resp.status_code >= 400 or "error" in data:
        msg = data.get("error", {}).get("message", resp.text)
        raise RuntimeError(f"Instagram-Fehler ({resp.status_code}): {msg}")
    return data


def publish_reel(video: Path, caption: str, timeout_s: int = 600) -> str:
    """Laedt ein Reel hoch, wartet auf die Verarbeitung und veroeffentlicht es."""
    token = _token()
    container = _check(requests.post(
        _url(f"{_user_id()}/media"),
        data={"media_type": "REELS", "upload_type": "resumable", "caption": caption,
              "share_to_feed": "true", "access_token": token},
        timeout=60,
    ))
    container_id = container["id"]
    upload_uri = container.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{config.env('INSTAGRAM_API_VERSION', 'v23.0')}/{container_id}"
    data = video.read_bytes()
    _check(requests.post(
        upload_uri,
        headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))},
        data=data, timeout=600,
    ))
    deadline = time.time() + timeout_s
    while True:
        status = _check(requests.get(_url(container_id),
                                     params={"fields": "status_code,status", "access_token": token}, timeout=30))
        code = status.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise RuntimeError(f"Reel-Verarbeitung fehlgeschlagen: {status}")
        time.sleep(10)
    published = _check(requests.post(
        _url(f"{_user_id()}/media_publish"),
        data={"creation_id": container_id, "access_token": token}, timeout=60,
    ))
    return published["id"]


def account_stats() -> dict:
    data = _check(requests.get(
        _url(_user_id()),
        params={"fields": "username,followers_count,media_count", "access_token": _token()}, timeout=30,
    ))
    return {"name": data.get("username", ""), "followers": data.get("followers_count", 0),
            "posts": data.get("media_count", 0)}


REEL_METRICS = ["views", "reach", "likes", "comments", "shares", "saved"]


def media_stats(media_ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for media_id in media_ids:
        try:
            data = _check(requests.get(
                _url(f"{media_id}/insights"),
                params={"metric": ",".join(REEL_METRICS), "access_token": _token()}, timeout=30,
            ))
        except RuntimeError as exc:
            print(f"  Hinweis: Keine Insights fuer {media_id} ({exc})")
            continue
        out[media_id] = {m["name"]: (m.get("values") or [{}])[0].get("value", 0) for m in data.get("data", [])}
    return out
