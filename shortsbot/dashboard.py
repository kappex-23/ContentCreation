"""Erzeugt output/dashboard.html: alle Kennzahlen beider Plattformen auf einer Seite."""
from __future__ import annotations

import html
from datetime import datetime

from . import config, memes, queue, stats

W, H, PAD_L, PAD_R, PAD_T, PAD_B = 560, 200, 48, 16, 16, 28


def _fmt(n) -> str:
    if n is None:
        return "–"
    if isinstance(n, float):
        return f"{n:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{int(n):,}".replace(",", ".")


def _date(ts: str) -> str:
    return datetime.fromisoformat(ts).strftime("%d.%m.")


def line_chart(points: list[tuple[str, int]], label: str) -> str:
    """Einfaches Liniendiagramm als SVG (eine Reihe, Tooltip per <title>)."""
    if len(points) < 2:
        return f'<p class="muted">{html.escape(label)}: Verlauf erscheint ab dem zweiten Abruf.</p>'
    values = [v for _, v in points]
    lo, hi = 0, max(values) or 1
    n = len(points)
    def x(i): return PAD_L + i * (W - PAD_L - PAD_R) / (n - 1)
    def y(v): return PAD_T + (1 - (v - lo) / (hi - lo)) * (H - PAD_T - PAD_B)
    path = " ".join(f"{'M' if i == 0 else 'L'}{x(i):.1f},{y(v):.1f}" for i, (_, v) in enumerate(points))
    grid = "".join(
        f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{y(t):.1f}" y2="{y(t):.1f}" class="grid"/>'
        f'<text x="{PAD_L - 6}" y="{y(t) + 4:.1f}" class="axis" text-anchor="end">{_fmt(t)}</text>'
        for t in (lo, hi / 2, hi))
    dots = "".join(
        f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="8" class="hit"><title>{_date(t)}: {_fmt(v)}</title></circle>'
        f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="4" class="dot"/>'
        for i, (t, v) in enumerate(points))
    first, last = points[0][0], points[-1][0]
    return (f'<figure><figcaption>{html.escape(label)}</figcaption>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(label)}">{grid}'
            f'<path d="{path}" class="line"/>{dots}'
            f'<text x="{PAD_L}" y="{H - 6}" class="axis">{_date(first)}</text>'
            f'<text x="{W - PAD_R}" y="{H - 6}" class="axis" text-anchor="end">{_date(last)}</text></svg></figure>')


CSS = """
:root{--bg:#f7f7f5;--card:#fff;--ink:#1b1b1b;--muted:#6b6b6b;--line:#e4e4e0;--accent:#2563c9}
@media (prefers-color-scheme:dark){:root{--bg:#141414;--card:#1e1e1e;--ink:#eee;--muted:#9a9a9a;--line:#333;--accent:#6fa0f0}}
*{box-sizing:border-box}body{margin:0;padding:16px;font-family:system-ui,sans-serif;background:var(--bg);color:var(--ink)}
h1{font-size:22px;margin:0 0 4px}.muted{color:var(--muted);font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:16px 0}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.tile b{display:block;font-size:26px;margin-top:4px}.tile span{font-size:13px;color:var(--muted)}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}
figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
figcaption{font-size:14px;font-weight:600;margin-bottom:6px}svg{width:100%;height:auto}
.grid{stroke:var(--line);stroke-width:1}.axis{fill:var(--muted);font-size:11px}
.line{fill:none;stroke:var(--accent);stroke-width:2}.dot{fill:var(--accent);stroke:var(--card);stroke-width:2;pointer-events:none}
.hit{fill:transparent}.hit:hover+.dot{r:6}
.table-wrap{overflow-x:auto;margin-top:16px;background:var(--card);border:1px solid var(--line);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:8px 10px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--muted);font-weight:600}
"""


def build() -> str:
    history = stats.load_history()
    latest = history[-1] if history else {}
    yt = latest.get("youtube") or {}
    ig = latest.get("instagram") or {}
    q = queue.load()

    tiles = [
        ("YouTube-Abonnenten", _fmt(yt.get("subscribers"))),
        ("YouTube-Aufrufe gesamt", _fmt(yt.get("views"))),
        ("Instagram-Follower", _fmt(ig.get("followers"))),
        ("YouTube-Einnahmen (28 Tage)", _fmt(yt.get("revenue_28d"))),
        ("Veröffentlichte Videos", _fmt(sum(1 for e in q.values() if e.get("status") == queue.PUBLISHED))),
    ]
    tiles_html = "".join(f'<div class="tile"><span>{html.escape(k)}</span><b>{v}</b></div>' for k, v in tiles)

    subs = [(s["time"], s["youtube"]["subscribers"]) for s in history if s.get("youtube")]
    foll = [(s["time"], s["instagram"]["followers"]) for s in history if s.get("instagram")]
    charts = line_chart(subs, "YouTube-Abonnenten") + line_chart(foll, "Instagram-Follower")

    titles = {m.id: m.title for m in memes.load()}
    rows = []
    for meme_id, v in sorted((latest.get("videos") or {}).items(),
                             key=lambda kv: -(kv[1].get("youtube", {}).get("view", 0)
                                              + kv[1].get("instagram", {}).get("views", 0))):
        y, i = v.get("youtube", {}), v.get("instagram", {})
        rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in [
            html.escape(titles.get(meme_id, meme_id)), _fmt(y.get("view")), _fmt(y.get("like")),
            _fmt(i.get("views")), _fmt(i.get("likes")), _fmt(i.get("shares")), _fmt(i.get("saved"))]) + "</tr>")
    table = ('<div class="table-wrap"><table><thead><tr><th>Video</th><th>YT Aufrufe</th><th>YT Likes</th>'
             '<th>IG Aufrufe</th><th>IG Likes</th><th>IG Geteilt</th><th>IG Gespeichert</th></tr></thead><tbody>'
             + ("".join(rows) or '<tr><td colspan="7">Noch keine Videodaten.</td></tr>') + "</tbody></table></div>")

    stand = _date(latest["time"]) + latest["time"][:4] if latest else "noch kein Abruf"
    page = (f'<!doctype html><html lang="de"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>Kanal-Dashboard</title>'
            f'<style>{CSS}</style></head><body><h1>Kanal-Dashboard</h1>'
            f'<div class="muted">Stand: {html.escape(stand)} · aktualisieren mit <code>python -m shortsbot stats</code></div>'
            f'<div class="tiles">{tiles_html}</div><div class="charts">{charts}</div>{table}</body></html>')
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    config.DASHBOARD_FILE.write_text(page, encoding="utf-8")
    return str(config.DASHBOARD_FILE)
