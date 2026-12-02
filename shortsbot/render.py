"""Meme-Videos im Format 9:16 rendern (Pillow fuer Text, ffmpeg fuer Video)."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import clips, config
from .memes import Meme

MARGIN = 70
BOX_TOP = 260
TEXT_SIZE = 74
WATERMARK_SIZE = 40


def _font(size: int) -> ImageFont.ImageFont:
    path = config.font_file()
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def _wrap(text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    """Bricht den Text so um, dass jede Zeile in max_width passt."""
    for width in range(32, 5, -1):
        lines = textwrap.wrap(text, width=width) or [""]
        if all(font.getlength(line) <= max_width for line in lines):
            return lines
    return textwrap.wrap(text, width=6)


def text_overlay(text: str, out: Path, watermark: str = "") -> Path:
    """Transparentes PNG mit weisser Meme-Box und schwarzem Text oben im Bild."""
    img = Image.new("RGBA", (config.WIDTH, config.HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    size = TEXT_SIZE
    while True:
        font = _font(size)
        lines = _wrap(text, font, config.WIDTH - 4 * MARGIN)
        line_h = int(size * 1.25)
        if len(lines) * line_h <= 620 or size <= 44:
            break
        size -= 6
    box_h = len(lines) * line_h + 2 * MARGIN // 2 + 40
    draw.rounded_rectangle(
        [MARGIN, BOX_TOP, config.WIDTH - MARGIN, BOX_TOP + box_h], radius=36, fill=(255, 255, 255, 240)
    )
    y = BOX_TOP + 55
    for line in lines:
        w = font.getlength(line)
        draw.text(((config.WIDTH - w) / 2, y), line, font=font, fill=(10, 10, 10, 255))
        y += line_h
    if watermark:
        wfont = _font(WATERMARK_SIZE)
        w = wfont.getlength(watermark)
        draw.text(
            ((config.WIDTH - w) / 2, config.HEIGHT - 330),
            watermark,
            font=wfont,
            fill=(255, 255, 255, 200),
            stroke_width=2,
            stroke_fill=(0, 0, 0, 160),
        )
    img.save(out)
    return out


def _ffmpeg(*args: str) -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg ist nicht installiert. Siehe README, Abschnitt Installation.")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


SCALE = (
    f"scale={config.WIDTH}:{config.HEIGHT}:force_original_aspect_ratio=increase,"
    f"crop={config.WIDTH}:{config.HEIGHT},setsar=1,fps={config.FPS}"
)
ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"]


def render_beat(background: Path, overlay: Path, seconds: float, out: Path) -> Path:
    is_image = background.suffix.lower() in {".png", ".jpg", ".jpeg"}
    bg_input = ["-loop", "1", "-t", f"{seconds}", "-i", str(background)] if is_image else [
        "-stream_loop", "-1", "-t", f"{seconds}", "-i", str(background)]
    _ffmpeg(
        *bg_input,
        "-i", str(overlay),
        "-f", "lavfi", "-t", f"{seconds}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-filter_complex", f"[0:v]{SCALE}[bg];[bg][1:v]overlay=0:0[v]",
        "-map", "[v]", "-map", "2:a", "-t", f"{seconds}", *ENCODE, str(out),
    )
    return out


def render(meme: Meme, watermark: str = "", use_clips: bool = True) -> Path:
    """Rendert ein Meme nach output/<id>.mp4 und gibt den Pfad zurueck."""
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    final = config.OUTPUT_DIR / f"{meme.id}.mp4"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        parts = []
        for i, beat in enumerate(meme.beats):
            background = None
            if use_clips:
                try:
                    background = clips.fetch_clip(beat.clip, beat.seconds)
                except Exception as exc:  # Netzwerkfehler sollen das Rendern nicht stoppen
                    print(f"  Hinweis: Clip fuer '{beat.clip}' nicht geladen ({exc}), nutze Hintergrund.")
            background = background or clips.fallback_background(f"{meme.id}-{i}")
            overlay = text_overlay(beat.text, tmp / f"overlay{i}.png", watermark)
            parts.append(render_beat(background, overlay, beat.seconds, tmp / f"part{i}.mp4"))
        listing = tmp / "parts.txt"
        listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
        _ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                "-movflags", "+faststart", str(final))
    return final
