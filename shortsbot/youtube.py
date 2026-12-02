"""YouTube: Shorts hochladen und Kennzahlen abrufen (YouTube Data API v3).

Beim ersten Aufruf oeffnet sich ein Browserfenster fuer die Anmeldung. Danach
wird der Zugang in token_youtube.json gespeichert (nie hochladen!).
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from . import config

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
]
TOKEN_FILE = config.ROOT / "token_youtube.json"


def _credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if TOKEN_FILE.is_file():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        secret = config.ROOT / config.env("YOUTUBE_CLIENT_SECRET_FILE", "client_secret.json")
        if not secret.is_file():
            raise RuntimeError(f"OAuth-Datei fehlt: {secret}. Siehe README, Abschnitt YouTube.")
        creds = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES).run_local_server(port=0)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _service(name: str = "youtube", version: str = "v3"):
    from googleapiclient.discovery import build

    return build(name, version, credentials=_credentials(), cache_discovery=False)


def shorts_title(title: str) -> str:
    title = title.strip()
    if "#shorts" not in title.lower():
        title = f"{title} #shorts"
    return title[:100]


def upload(video: Path, title: str, description: str, tags: list[str]) -> str:
    """Laedt ein Video hoch und gibt die YouTube-Video-ID zurueck."""
    from googleapiclient.http import MediaFileUpload

    body = {
        "snippet": {
            "title": shorts_title(title),
            "description": description,
            "tags": [t.lstrip("#") for t in tags][:15],
            "categoryId": "23",  # Comedy
            "defaultLanguage": "de",
        },
        "status": {
            "privacyStatus": config.env("YOUTUBE_PRIVACY", "private"),
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": False,
        },
    }
    request = _service().videos().insert(
        part="snippet,status", body=body,
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", resumable=True, chunksize=8 << 20),
    )
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


def channel_stats() -> dict:
    items = _service().channels().list(part="statistics,snippet", mine=True).execute().get("items", [])
    if not items:
        return {}
    s = items[0]["statistics"]
    return {
        "name": items[0]["snippet"]["title"],
        "subscribers": int(s.get("subscriberCount", 0)),
        "views": int(s.get("viewCount", 0)),
        "videos": int(s.get("videoCount", 0)),
    }


def video_stats(video_ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    yt = _service()
    for i in range(0, len(video_ids), 50):
        resp = yt.videos().list(part="statistics", id=",".join(video_ids[i:i + 50])).execute()
        for item in resp.get("items", []):
            s = item["statistics"]
            out[item["id"]] = {k: int(s.get(f"{k}Count", 0)) for k in ("view", "like", "comment")}
    return out


def revenue_last_28_days() -> float | None:
    """Geschaetzte Einnahmen; erst verfuegbar, wenn der Kanal im Partnerprogramm ist."""
    try:
        end = date.today()
        resp = _service("youtubeAnalytics", "v2").reports().query(
            ids="channel==MINE", startDate=str(end - timedelta(days=28)), endDate=str(end),
            metrics="estimatedRevenue",
        ).execute()
        rows = resp.get("rows") or [[0]]
        return float(rows[0][0])
    except Exception:
        return None
