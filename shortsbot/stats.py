"""Kennzahlen beider Plattformen abrufen und als Verlauf in data/stats.json speichern."""
from __future__ import annotations

import json

from . import config, queue


def load_history() -> list[dict]:
    if config.STATS_FILE.is_file():
        return json.loads(config.STATS_FILE.read_text(encoding="utf-8"))
    return []


def collect() -> dict:
    """Holt einen Schnappschuss. Fehlt eine Plattform, wird sie uebersprungen."""
    entries = list(queue.load().values())
    snap: dict = {"time": queue.now(), "youtube": None, "instagram": None, "videos": {}}

    yt_ids = {e["youtube_id"]: e["id"] for e in entries if e.get("youtube_id")}
    try:
        from . import youtube

        snap["youtube"] = youtube.channel_stats()
        snap["youtube"]["revenue_28d"] = youtube.revenue_last_28_days()
        for vid, s in youtube.video_stats(list(yt_ids)).items():
            snap["videos"].setdefault(yt_ids[vid], {})["youtube"] = s
    except Exception as exc:
        print(f"YouTube uebersprungen: {exc}")

    ig_ids = {e["instagram_id"]: e["id"] for e in entries if e.get("instagram_id")}
    try:
        from . import instagram

        snap["instagram"] = instagram.account_stats()
        for mid, s in instagram.media_stats(list(ig_ids)).items():
            snap["videos"].setdefault(ig_ids[mid], {})["instagram"] = s
    except Exception as exc:
        print(f"Instagram uebersprungen: {exc}")

    history = load_history()
    history.append(snap)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.STATS_FILE.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
    return snap
