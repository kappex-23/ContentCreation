"""Lizenzfreie Hintergrund-Clips von Pexels holen (mit Cache).

Ohne PEXELS_API_KEY oder ohne Treffer wird ein farbiger Hintergrund erzeugt,
damit das Rendern trotzdem funktioniert.
"""
from __future__ import annotations

import hashlib
import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw

from . import config

PEXELS_SEARCH = "https://api.pexels.com/videos/search"

PALETTES = [
    ((20, 120, 60), (5, 40, 20)),  # Rasengruen
    ((25, 60, 140), (5, 15, 45)),  # Flutlichtblau
    ((150, 30, 40), (40, 5, 10)),  # Vereinsrot
    ((60, 60, 70), (15, 15, 20)),  # Asphaltgrau
]


def _cache_name(query: str) -> str:
    return hashlib.sha1(query.lower().encode()).hexdigest()[:12]


def _pick_file(video: dict) -> dict | None:
    files = [f for f in video.get("video_files", []) if f.get("width") and f.get("height")]
    portrait = [f for f in files if f["height"] >= f["width"]] or files
    if not portrait:
        return None
    # Am naechsten an 1080 px Breite, aber keine riesigen 4K-Dateien
    return min(portrait, key=lambda f: abs(f["width"] - config.WIDTH))


def fetch_clip(query: str, min_seconds: float, session: requests.Session | None = None) -> Path | None:
    """Laedt einen passenden Clip und gibt den lokalen Pfad zurueck (oder None)."""
    api_key = config.env("PEXELS_API_KEY")
    if not query or not api_key:
        return None
    target = config.CACHE_DIR / "clips" / f"{_cache_name(query)}.mp4"
    if target.is_file():
        return target
    http = session or requests.Session()
    resp = http.get(
        PEXELS_SEARCH,
        headers={"Authorization": api_key},
        params={"query": query, "orientation": "portrait", "per_page": 10},
        timeout=30,
    )
    resp.raise_for_status()
    videos = [v for v in resp.json().get("videos", []) if v.get("duration", 0) >= min_seconds]
    if not videos:
        return None
    chosen = _pick_file(videos[0])
    if not chosen:
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    with http.get(chosen["link"], stream=True, timeout=120) as dl:
        dl.raise_for_status()
        tmp = target.with_suffix(".part")
        with tmp.open("wb") as fh:
            for chunk in dl.iter_content(1 << 16):
                fh.write(chunk)
        tmp.replace(target)
    return target


def fallback_background(seed: str) -> Path:
    """Erzeugt ein Verlaufsbild als Hintergrund, falls kein Clip verfuegbar ist."""
    target = config.CACHE_DIR / "backgrounds" / f"{_cache_name(seed)}.png"
    if target.is_file():
        return target
    top, bottom = random.Random(seed).choice(PALETTES)
    img = Image.new("RGB", (config.WIDTH, config.HEIGHT))
    draw = ImageDraw.Draw(img)
    for y in range(config.HEIGHT):
        t = y / (config.HEIGHT - 1)
        color = tuple(int(a + (b - a) * t) for a, b in zip(top, bottom))
        draw.line([(0, y), (config.WIDTH, y)], fill=color)
    target.parent.mkdir(parents=True, exist_ok=True)
    img.save(target)
    return target
