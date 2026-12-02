"""Status jedes Memes: gerendert -> freigegeben -> veroeffentlicht."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from . import config

RENDERED, APPROVED, REJECTED, PUBLISHED = "gerendert", "freigegeben", "abgelehnt", "veroeffentlicht"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load() -> dict:
    if config.QUEUE_FILE.is_file():
        return json.loads(config.QUEUE_FILE.read_text(encoding="utf-8"))
    return {}


def save(queue: dict) -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.QUEUE_FILE.write_text(json.dumps(queue, indent=2, ensure_ascii=False), encoding="utf-8")


def update(meme_id: str, **fields) -> dict:
    queue = load()
    entry = queue.setdefault(meme_id, {"id": meme_id})
    entry.update(fields, updated=now())
    save(queue)
    return entry


def with_status(status: str) -> list[dict]:
    return [e for e in load().values() if e.get("status") == status]
