"""Zentrale Einstellungen aus der .env-Datei und feste Pfade."""
from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # python-dotenv ist optional
    load_dotenv = None

ROOT = Path(__file__).resolve().parent.parent
if load_dotenv:
    load_dotenv(ROOT / ".env")

MEMES_FILE = ROOT / "memes" / "ideas.yaml"
OUTPUT_DIR = ROOT / "output"
CACHE_DIR = ROOT / "cache"
DATA_DIR = ROOT / "data"
QUEUE_FILE = DATA_DIR / "queue.json"
STATS_FILE = DATA_DIR / "stats.json"
DASHBOARD_FILE = OUTPUT_DIR / "dashboard.html"
REVIEW_FILE = OUTPUT_DIR / "review.html"

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


FONT_CANDIDATES = [
    env("FONT_FILE"),
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",  # macOS
    "C:/Windows/Fonts/arialbd.ttf",  # Windows
    "C:/Windows/Fonts/impact.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def font_file() -> str | None:
    for candidate in FONT_CANDIDATES:
        if candidate and Path(candidate).is_file():
            return candidate
    return None
