import json
import shutil
from pathlib import Path

import pytest

from shortsbot import __main__ as cli
from shortsbot import config, dashboard, memes, queue, render, stats


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    for name in ("OUTPUT_DIR", "CACHE_DIR", "DATA_DIR"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(config, "QUEUE_FILE", tmp_path / "data_dir" / "queue.json")
    monkeypatch.setattr(config, "STATS_FILE", tmp_path / "data_dir" / "stats.json")
    monkeypatch.setattr(config, "DASHBOARD_FILE", tmp_path / "output_dir" / "dashboard.html")
    monkeypatch.setattr(config, "REVIEW_FILE", tmp_path / "output_dir" / "review.html")
    monkeypatch.setenv("PEXELS_API_KEY", "")
    return tmp_path


def test_ideas_file_is_valid():
    all_memes = memes.load()
    assert len(all_memes) >= 10
    for m in all_memes:
        assert 0 < m.duration <= 60
        assert m.full_caption()


def test_duplicate_ids_rejected(tmp_path):
    f = tmp_path / "ideas.yaml"
    f.write_text("- {id: a, beats: [{text: x}]}\n- {id: a, beats: [{text: y}]}\n", encoding="utf-8")
    with pytest.raises(ValueError):
        memes.load(f)


def test_shorts_title_adds_tag():
    from shortsbot.youtube import shorts_title
    assert shorts_title("Test").endswith("#shorts")
    assert shorts_title("Test #Shorts") == "Test #Shorts"


def test_overlay_png_has_full_size(tmp_path):
    from PIL import Image
    out = render.text_overlay("Ein sehr langer Meme-Text " * 8, tmp_path / "o.png", "@kanal")
    assert Image.open(out).size == (config.WIDTH, config.HEIGHT)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg fehlt")
def test_render_approve_flow(monkeypatch):
    assert cli.main(["render", "ball-ueber-zaun", "--no-clips"]) == 0
    entry = queue.load()["ball-ueber-zaun"]
    assert entry["status"] == queue.RENDERED
    assert (config.ROOT / entry["file"]).name == "ball-ueber-zaun.mp4"
    assert config.REVIEW_FILE.is_file()
    assert cli.main(["approve", "--all"]) == 0
    assert queue.load()["ball-ueber-zaun"]["status"] == queue.APPROVED


def test_dashboard_from_history():
    config.DATA_DIR.mkdir(parents=True)
    history = [
        {"time": "2026-12-01T10:00:00+00:00", "youtube": {"subscribers": 10, "views": 500, "revenue_28d": None},
         "instagram": {"followers": 20}, "videos": {}},
        {"time": "2026-12-02T10:00:00+00:00", "youtube": {"subscribers": 25, "views": 1500, "revenue_28d": None},
         "instagram": {"followers": 41},
         "videos": {"tippspiel": {"youtube": {"view": 900, "like": 40, "comment": 3},
                                  "instagram": {"views": 1200, "likes": 80, "shares": 9, "saved": 4}}}},
    ]
    config.STATS_FILE.write_text(json.dumps(history), encoding="utf-8")
    page = Path(dashboard.build()).read_text(encoding="utf-8")
    assert "Allein auf den Außenseiter getippt" in page
    assert "<svg" in page and "1.200" in page
