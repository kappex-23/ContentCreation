"""Meme-Ideen aus memes/ideas.yaml laden und pruefen."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config


@dataclass
class Beat:
    text: str
    clip: str = ""  # Suchbegriff fuer Pexels (Englisch liefert mehr Treffer)
    seconds: float = 4.0


@dataclass
class Meme:
    id: str
    series: str
    title: str
    beats: list[Beat]
    caption: str
    hashtags: list[str] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return sum(b.seconds for b in self.beats)

    def full_caption(self) -> str:
        tags = " ".join(f"#{t.lstrip('#')}" for t in self.hashtags)
        return f"{self.caption}\n\n{tags}".strip()


def load(path: Path = config.MEMES_FILE) -> list[Meme]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    memes, seen = [], set()
    for item in raw:
        meme = Meme(
            id=item["id"],
            series=item.get("series", ""),
            title=item.get("title", item["id"]),
            beats=[Beat(**b) for b in item["beats"]],
            caption=item.get("caption", ""),
            hashtags=item.get("hashtags", []),
        )
        if meme.id in seen:
            raise ValueError(f"Doppelte Meme-ID: {meme.id}")
        if not meme.beats:
            raise ValueError(f"Meme {meme.id} hat keine Szenen (beats)")
        if meme.duration > 60:
            raise ValueError(f"Meme {meme.id} ist laenger als 60 Sekunden")
        seen.add(meme.id)
        memes.append(meme)
    return memes


def by_id(meme_id: str) -> Meme:
    for meme in load():
        if meme.id == meme_id:
            return meme
    raise KeyError(f"Kein Meme mit der ID {meme_id!r} in {config.MEMES_FILE}")
