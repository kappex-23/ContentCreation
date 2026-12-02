import sys
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from shapes import *

pages = int(sys.argv[2])
spine = pages * 0.002252 * inch
bleed = 0.125 * inch
TW, TH = 8.5 * inch, 11 * inch
CW, CH = 2 * TW + spine + 2 * bleed, TH + 2 * bleed
c = canvas.Canvas(sys.argv[1], pagesize=(CW, CH), initialFontName="Reg")
G1, G2, DK = HexColor("#2E9E4F"), HexColor("#27894A"), HexColor("#123D24")
YEL = (1.0, 0.84, 0.2)
# striped grass background over full cover
n = 24
for i in range(n):
    c.setFillColor(G1 if i % 2 == 0 else G2)
    c.rect(i * CW / n, 0, CW / n + 1, CH, fill=1, stroke=0)
fx0 = bleed + TW + spine  # front trim left
fcx = fx0 + TW / 2
# spine
c.setFillColor(DK); c.rect(bleed + TW, 0, spine, CH, fill=1, stroke=0)
# ---- front
outline_text(c, "Mein großes", fcx, CH - 1.55 * inch, 50, lw=5, fillc=(1, 1, 1), strokec=(0.07, 0.24, 0.14))
t = "Fußball-Malbuch"
outline_text(c, t, fcx, CH - 2.55 * inch, fit_size(t, "Bold", TW - 1.0 * inch, 80), lw=7, fillc=YEL, strokec=(0.07, 0.24, 0.14))
# white rings behind ball
c.setFillColorRGB(1, 1, 1); c.setFillAlpha(0.12); circle(c, fcx, CH / 2 - 0.3 * inch, 3.5 * inch, stroke=0)
circle(c, fcx, CH / 2 - 0.3 * inch, 3.0 * inch, stroke=0)
c.setFillAlpha(1)
character(c, fcx, CH / 2 - 0.55 * inch, 2.0 * inch, "jump")
# subtitle banner
c.setFillColorRGB(1, 1, 1); c.setStrokeColor(DK); c.setLineWidth(3)
c.roundRect(fx0 + 0.75 * inch, bleed + 0.6 * inch, TW - 1.5 * inch, 1.05 * inch, 22, fill=1, stroke=1)
c.setFillColor(DK)
c.setFont("Bold", 25); c.drawCentredString(fcx, bleed + 1.18 * inch, "30 Motive zum Ausmalen")
c.setFont("Reg", 17); c.drawCentredString(fcx, bleed + 0.85 * inch, "für Kinder von 4 bis 8 Jahren")
# ---- back
bcx = bleed + TW / 2
c.setFillColor(DK)
c.roundRect(bleed + 0.6 * inch, CH - 4.3 * inch, TW - 1.2 * inch, 3.6 * inch, 20, fill=1, stroke=0)
c.setFillColorRGB(1, 1, 1)
c.setFont("Bold", 26); c.drawCentredString(bcx, CH - 1.35 * inch, "Anpfiff zum Ausmalen!")
lines = ["Kicki, der fröhlichste Fußball der Welt, nimmt dich mit",
         "auf eine Reise durch Stadion, Torjubel und Pokalfeier.",
         "",
         "• 30 große Motive mit kräftigen Linien",
         "• Fußball-Mandalas, Trikots, Pokal, Stadion und mehr",
         "• Einseitig bedruckt: nichts drückt durch",
         "• Mit Seite zum eigenen Trikot-Design"]
c.setFont("Reg", 15)
y = CH - 1.95 * inch
for ln in lines:
    c.drawString(bleed + 1.0 * inch, y, ln); y -= 23
# thumbnails
thumbs = [lambda c, x, y: trophy(c, x, y - 10, 62), lambda c, x, y: jersey(c, x, y, 70, "10"),
          lambda c, x, y: mandala(c, x, y, 75, 0), lambda c, x, y: goal(c, x, y + 10, 62)]
for i, fn in enumerate(thumbs):
    x = bcx + (-1.3 if i % 2 == 0 else 1.3) * inch
    yy = CH - 5.7 * inch - (i // 2) * 2.45 * inch
    c.setFillColorRGB(1, 1, 1); c.setStrokeColor(DK); c.setLineWidth(3)
    c.roundRect(x - 1.1 * inch, yy - 1.1 * inch, 2.2 * inch, 2.2 * inch, 14, fill=1, stroke=1)
    style(c, lw=1.6); fn(c, x, yy)
    import shapes
# barcode area (KDP places barcode here)
c.setFillColorRGB(1, 1, 1)
c.rect(bleed + TW - 0.25 * inch - 2.0 * inch, bleed + 0.25 * inch, 2.0 * inch, 1.2 * inch, fill=1, stroke=0)
c.save()
print("cover size in:", CW / inch, CH / inch, "spine in:", spine / inch)
