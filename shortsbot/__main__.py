"""Kommandozeile: python -m shortsbot <befehl>

  list                 Alle Meme-Ideen mit Status anzeigen
  render [ID ...]      Videos erzeugen (ohne ID: alle noch nicht gerenderten)
  review               Freigabe-Seite output/review.html erzeugen
  approve ID ...|--all Videos freigeben
  reject ID ...        Videos ablehnen
  publish [--limit N]  Freigegebene Videos auf YouTube und Instagram posten
  stats                Kennzahlen abrufen und Dashboard aktualisieren
  dashboard            Nur das Dashboard aus gespeicherten Daten neu bauen
"""
from __future__ import annotations

import argparse
import sys

from . import config, memes, queue


def cmd_list(_args) -> None:
    q = queue.load()
    for m in memes.load():
        status = q.get(m.id, {}).get("status", "neu")
        print(f"{m.id:<24} {status:<16} {m.duration:>4.1f}s  {m.series}: {m.title}")


def _rel(path) -> str:
    """Pfad relativ zum Projekt speichern, damit die Queue auf jedem Rechner passt."""
    try:
        return str(path.relative_to(config.ROOT))
    except ValueError:
        return str(path)


def cmd_render(args) -> None:
    from . import render

    q = queue.load()
    todo = [memes.by_id(i) for i in args.ids] if args.ids else [
        m for m in memes.load() if m.id not in q or args.force]
    if not todo:
        print("Nichts zu rendern. Neue Ideen in memes/ideas.yaml eintragen oder --force nutzen.")
    for m in todo:
        print(f"Rendere {m.id} ...")
        path = render.render(m, watermark=args.watermark, use_clips=not args.no_clips)
        queue.update(m.id, status=queue.RENDERED, file=_rel(path))
        print(f"  fertig: {path}")
    if todo:
        from . import review
        print(f"Zur Freigabe ansehen: {review.build()}")


def cmd_review(_args) -> None:
    from . import review
    print(f"Freigabe-Seite: {review.build()}")


def _set_status(ids: list[str], status: str) -> None:
    q = queue.load()
    for meme_id in ids:
        if q.get(meme_id, {}).get("status") not in (queue.RENDERED, queue.APPROVED, queue.REJECTED):
            print(f"{meme_id}: nicht gerendert oder schon veröffentlicht, übersprungen")
            continue
        queue.update(meme_id, status=status)
        print(f"{meme_id}: {status}")


def cmd_approve(args) -> None:
    ids = [e["id"] for e in queue.with_status(queue.RENDERED)] if args.all else args.ids
    _set_status(ids, queue.APPROVED)


def cmd_reject(args) -> None:
    _set_status(args.ids, queue.REJECTED)


def cmd_publish(args) -> None:
    approved = queue.with_status(queue.APPROVED)[: args.limit]
    if not approved:
        print("Keine freigegebenen Videos. Erst 'render', dann 'approve'.")
        return
    for entry in approved:
        m = memes.by_id(entry["id"])
        video = config.ROOT / entry["file"]
        fields = {}
        if not args.skip_youtube and not entry.get("youtube_id"):
            from . import youtube
            fields["youtube_id"] = youtube.upload(video, m.title, m.full_caption(), m.hashtags)
            print(f"{m.id}: YouTube https://youtube.com/shorts/{fields['youtube_id']}")
            queue.update(m.id, **fields)
        if not args.skip_instagram and not entry.get("instagram_id"):
            from . import instagram
            fields["instagram_id"] = instagram.publish_reel(video, m.full_caption())
            print(f"{m.id}: Instagram-Reel veröffentlicht ({fields['instagram_id']})")
            queue.update(m.id, **fields)
        queue.update(m.id, status=queue.PUBLISHED, published=queue.now())


def cmd_stats(_args) -> None:
    from . import dashboard, stats
    stats.collect()
    print(f"Dashboard: {dashboard.build()}")


def cmd_dashboard(_args) -> None:
    from . import dashboard
    print(f"Dashboard: {dashboard.build()}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shortsbot", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(func=cmd_list)
    p = sub.add_parser("render")
    p.add_argument("ids", nargs="*")
    p.add_argument("--force", action="store_true", help="auch schon gerenderte neu erzeugen")
    p.add_argument("--no-clips", action="store_true", help="ohne Pexels, nur Farbhintergrund")
    p.add_argument("--watermark", default=config.env("WATERMARK"), help="Kanalname unten im Bild (Standard: WATERMARK in .env)")
    p.set_defaults(func=cmd_render)
    sub.add_parser("review").set_defaults(func=cmd_review)
    p = sub.add_parser("approve")
    p.add_argument("ids", nargs="*")
    p.add_argument("--all", action="store_true")
    p.set_defaults(func=cmd_approve)
    p = sub.add_parser("reject")
    p.add_argument("ids", nargs="+")
    p.set_defaults(func=cmd_reject)
    p = sub.add_parser("publish")
    p.add_argument("--limit", type=int, default=1, help="wie viele Videos pro Lauf (Standard 1)")
    p.add_argument("--skip-youtube", action="store_true")
    p.add_argument("--skip-instagram", action="store_true")
    p.set_defaults(func=cmd_publish)
    sub.add_parser("stats").set_defaults(func=cmd_stats)
    sub.add_parser("dashboard").set_defaults(func=cmd_dashboard)
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (RuntimeError, KeyError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
