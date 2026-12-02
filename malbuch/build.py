import sys, math
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from shapes import *

AUTHOR = "[AUTORENNAME / PSEUDONYM]"
IMPRESSUM = ["[Name oder Pseudonym]", "c/o [Impressum-Service]", "[Straße Nr.]", "[PLZ Ort]", "[E-Mail]"]
TITLE1, TITLE2 = "Mein großes", "Fußball-Malbuch"

W, H = 8.5 * inch, 11 * inch
CX, CY = W / 2, H / 2 + 30


def caption(c, txt):
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Reg", 20)
    c.drawCentredString(W / 2, 62, txt)


PAGES = [
    ("Der Fußball", lambda c: ball(c, CX, CY, 200)),
    ("Das Tor", lambda c: goal(c, CX, CY, 200)),
    ("Hallo, ich bin Kicki!", lambda c: character(c, CX, CY - 10, 175, "wave")),
    ("Der Pokal", lambda c: trophy(c, CX, CY - 40, 190)),
    ("Das Trikot mit der Nummer 10", lambda c: jersey(c, CX, CY, 220, "10")),
    ("Mandala 1", lambda c: mandala(c, CX, CY, 240, 0)),
    ("Der Fußballschuh", lambda c: boot(c, CX - 20, CY - 40, 190)),
    ("Pfeife und Karten vom Schiri", lambda c: whistle_cards(c, CX, CY, 200)),
    ("Kicki jubelt!", lambda c: character(c, CX, CY - 20, 170, "jump")),
    ("Das Spielfeld", lambda c: pitch(c, CX, CY - 10, 240)),
    ("Mandala 2", lambda c: mandala(c, CX, CY, 240, 1)),
    ("Das Stadion", lambda c: stadium(c, CX, CY - 60, 195)),
    ("Die Goldmedaille", lambda c: medal(c, CX, CY - 10, 210)),
    ("Ballregen", lambda c: ball_rain(c, 60, 110, W - 120, H - 170, 11)),
    ("Die Eckfahne", lambda c: corner_flag(c, CX - 30, CY - 20, 190)),
    ("Mandala 3", lambda c: mandala(c, CX, CY, 240, 2)),
    ("Die Anzeigetafel", lambda c: scoreboard(c, CX, CY - 20, 200)),
    ("Kicki ist der Champion", lambda c: character(c, CX, CY - 40, 170, "crown")),
    ("Der Fan-Schal", lambda c: scarf(c, CX, CY + 20, 210)),
    ("Mandala 4", lambda c: mandala(c, CX, CY, 240, 3)),
    ("Der Wimpel", lambda c: pennant(c, CX, CY - 10, 200)),
    ("Die Taktiktafel", lambda c: tactics(c, CX - 20, CY - 10, 230)),
    ("Mandala 5", lambda c: mandala(c, CX, CY, 240, 4)),
    ("TOOOR!", lambda c: tor(c, CX, CY - 10, 190)),
    ("Gestalte dein eigenes Trikot!", lambda c: jersey(c, CX, CY, 220, None)),
    ("Mandala 6", lambda c: mandala(c, CX, CY, 240, 5)),
    ("Gute Nacht, Kicki", lambda c: character(c, CX, CY - 40, 170, "sleep")),
    ("Noch mehr Bälle", lambda c: ball_rain(c, 60, 110, W - 120, H - 170, 23)),
    ("Mandala 7", lambda c: mandala(c, CX, CY, 240, 6)),
    ("Mandala 8", lambda c: mandala(c, CX, CY, 240, 7)),
]


def title_page(c):
    style(c)
    outline_text(c, TITLE1, W / 2, H - 170, 46, lw=2.4)
    outline_text(c, TITLE2, W / 2, H - 240, fit_size(TITLE2, "Bold", W - 110, 66), lw=3)
    ball(c, W / 2, H / 2 - 40, 170)
    for (x, y, r) in [(120, 520, 18), (490, 540, 22), (110, 200, 15), (500, 180, 20)]:
        star(c, x, y, r)
    c.setFont("Reg", 16)
    c.setFillColorRGB(0, 0, 0)
    c.drawCentredString(W / 2, 110, "30 Motive zum Ausmalen für Kinder von 4 bis 8 Jahren")


def copyright_page(c):
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Reg", 10)
    y = 230
    lines = [f"{TITLE1} {TITLE2}", f"© 2026 {AUTHOR}. Alle Rechte vorbehalten.", "",
             "Kein Teil dieses Buches darf ohne schriftliche Genehmigung vervielfältigt", "oder weiterverbreitet werden. Für den privaten Gebrauch zum Ausmalen.", "",
             "Impressum:"] + IMPRESSUM + ["", "Druck: siehe letzte Seite"]
    for ln in lines:
        c.drawString(72, y, ln)
        y -= 14


def owner_page(c):
    style(c)
    outline_text(c, "Dieses Malbuch gehört:", W / 2, H - 250, 30, lw=2)
    c.setLineWidth(2)
    c.line(110, H - 360, W - 110, H - 360)
    # frame of balls
    n_x, n_y = 6, 8
    for i in range(n_x):
        x = 70 + i * (W - 140) / (n_x - 1)
        ball(c, x, 70, 26, tilt=(i, i * 0.5, 0))
        ball(c, x, H - 70, 26, tilt=(i * 0.3, i, 0))
    for j in range(1, n_y - 1):
        y = 70 + j * (H - 140) / (n_y - 1)
        ball(c, 70, y, 26, tilt=(j, 0.2, j))
        ball(c, W - 70, y, 26, tilt=(0.4, j, j))
    character(c, W / 2, H / 2 - 120, 120, "wave")


def test_page(c):
    style(c)
    outline_text(c, "Teste hier deine Stifte!", W / 2, H - 120, 36, lw=2.2)
    for i in range(5):
        for j in range(5):
            x = 120 + i * 93
            y = H - 220 - j * 105
            if (i + j) % 2:
                star(c, x, y, 38)
            else:
                circle(c, x, y, 36)
    caption(c, "Danke, dass du mit Kicki gemalt hast!")


def build(path, only=None):
    c = canvas.Canvas(path, pagesize=(W, H), initialFontName="Reg")
    c.setTitle(f"{TITLE1} {TITLE2}")
    c.setAuthor(AUTHOR)
    title_page(c); c.showPage()
    copyright_page(c); c.showPage()
    owner_page(c); c.showPage()
    c.showPage()  # blank back
    for i, (cap, fn) in enumerate(PAGES):
        if only is not None and i not in only:
            continue
        style(c)
        fn(c)
        caption(c, cap)
        c.showPage()
        c.showPage()  # blank back so markers don't bleed through
    test_page(c); c.showPage()
    c.showPage()
    c.save()


if __name__ == "__main__":
    build(sys.argv[1])
