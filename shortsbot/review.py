"""Erzeugt output/review.html, um gerenderte Videos vor der Freigabe anzusehen."""
from __future__ import annotations

import html

from . import config, memes, queue

PAGE = """<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Freigabe</title>
<style>
body{{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:16px}}
h1{{font-size:22px}} .grid{{display:flex;flex-wrap:wrap;gap:16px}}
.card{{background:#1d1d1d;border-radius:12px;padding:12px;width:280px}}
video{{width:100%;border-radius:8px;background:#000}}
code{{background:#333;padding:2px 6px;border-radius:4px;font-size:12px;word-break:break-all}}
.status{{font-size:13px;color:#aaa}} p{{font-size:14px;white-space:pre-wrap}}
</style></head><body>
<h1>Videos zur Freigabe</h1>
<p>Freigeben: <code>python -m shortsbot approve ID</code> &middot; Ablehnen: <code>python -m shortsbot reject ID</code></p>
<div class="grid">{cards}</div></body></html>"""

CARD = """<div class="card"><video src="{file}" controls loop playsinline></video>
<h3>{title}</h3><div class="status">{series} &middot; Status: {status}</div>
<p>{caption}</p><code>{id}</code></div>"""


def build() -> str:
    q = queue.load()
    cards = []
    for meme in memes.load():
        entry = q.get(meme.id)
        if not entry or entry.get("status") not in (queue.RENDERED, queue.APPROVED):
            continue
        cards.append(CARD.format(
            file=html.escape(f"{meme.id}.mp4"), title=html.escape(meme.title),
            series=html.escape(meme.series), status=html.escape(entry["status"]),
            caption=html.escape(meme.full_caption()), id=html.escape(meme.id)))
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    body = "\n".join(cards) or "<p>Keine Videos zur Freigabe. Erst <code>python -m shortsbot render</code> ausfuehren.</p>"
    config.REVIEW_FILE.write_text(PAGE.format(cards=body), encoding="utf-8")
    return str(config.REVIEW_FILE)
