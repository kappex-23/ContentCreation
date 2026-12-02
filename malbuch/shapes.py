"""Line-art motifs for the football coloring book (reportlab)."""
import math, random
import numpy as np
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Reg", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))

LW = 3.2
INK = (0, 0, 0)
PAPER = (1, 1, 1)


def style(c, lw=LW, ink=INK, paper=PAPER):
    c.setLineWidth(lw)
    c.setLineJoin(1)
    c.setLineCap(1)
    c.setStrokeColorRGB(*ink)
    c.setFillColorRGB(*paper)


def P(cx, cy, s, pts):
    return [(cx + x * s, cy + y * s) for x, y in pts]


def poly(c, pts, fill=1, stroke=1, close=True):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    c.drawPath(p, fill=fill, stroke=stroke)


def circle(c, x, y, r, fill=1, stroke=1):
    c.circle(x, y, r, fill=fill, stroke=stroke)


def polar(cx, cy, r, a):
    return (cx + r * math.cos(a), cy + r * math.sin(a))


def star_pts(cx, cy, r, n=5, inner=0.45, rot=math.pi / 2):
    pts = []
    for i in range(2 * n):
        rr = r if i % 2 == 0 else r * inner
        pts.append(polar(cx, cy, rr, rot + i * math.pi / n))
    return pts


def star(c, cx, cy, r, n=5, inner=0.45, rot=math.pi / 2, fill=1):
    poly(c, star_pts(cx, cy, r, n, inner, rot), fill=fill)


def tube(c, path_fn, width, lw=LW):
    """Draw a path as an outlined tube (black wide stroke + white narrower stroke)."""
    c.saveState()
    c.setLineWidth(width + 2 * lw)
    c.setStrokeColorRGB(*INK)
    p = path_fn()
    c.drawPath(p, stroke=1, fill=0)
    c.setLineWidth(width)
    c.setStrokeColorRGB(*PAPER)
    p = path_fn()
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def outline_text(c, txt, x, y, size, font="Bold", anchor="c", lw=2.4, fillc=PAPER, strokec=INK):
    c.saveState()
    w = pdfmetrics.stringWidth(txt, font, size)
    if anchor == "c":
        x -= w / 2
    elif anchor == "r":
        x -= w
    t = c.beginText()
    t.setTextOrigin(x, y)
    t.setFont(font, size)
    t.setTextRenderMode(2)
    c.setLineWidth(lw)
    c.setStrokeColorRGB(*strokec)
    c.setFillColorRGB(*fillc)
    c.setLineJoin(1)
    t.textOut(txt)
    c.drawText(t)
    c.restoreState()


def fit_size(txt, font, maxw, size):
    w = pdfmetrics.stringWidth(txt, font, size)
    return size if w <= maxw else size * maxw / w


# ---------------------------------------------------------------- ball
def _ti():
    phi = (1 + 5 ** 0.5) / 2
    V = []
    for a in (-1, 1):
        for b in (-phi, phi):
            V += [(0, a, b), (a, b, 0), (b, 0, a)]
    V = np.array(V, float)
    n = len(V)
    E = {(i, j) for i in range(n) for j in range(n) if i != j and abs(np.linalg.norm(V[i] - V[j]) - 2) < 1e-6}
    nb = {i: [j for j in range(n) if (i, j) in E] for i in range(n)}
    F = set()
    for i in range(n):
        for j in nb[i]:
            for k in nb[i]:
                if j < k and (j, k) in E:
                    F.add(tuple(sorted((i, j, k))))

    def pt(i, j):
        q = V[i] + (V[j] - V[i]) / 3
        return q / np.linalg.norm(q)

    faces = []
    for i in range(n):
        ax = V[i] / np.linalg.norm(V[i])
        u = np.cross(ax, [0.3, 0.5, 0.8]); u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        ps = [pt(i, j) for j in nb[i]]
        ps.sort(key=lambda q: math.atan2(q @ w, q @ u))
        faces.append(("p", np.array(ps)))
    for a, b, cc in F:
        faces.append(("h", np.array([pt(a, b), pt(b, a), pt(b, cc), pt(cc, b), pt(cc, a), pt(a, cc)])))
    return V, faces


_V, _FACES = _ti()


def _rotmat(ax, ay, az):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _align(v):
    """rotation taking unit vector v to +z"""
    v = v / np.linalg.norm(v)
    z = np.array([0, 0, 1.0])
    axis = np.cross(v, z)
    s = np.linalg.norm(axis)
    if s < 1e-9:
        return np.eye(3)
    axis /= s
    ang = math.acos(np.clip(v @ z, -1, 1))
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def ball(c, cx, cy, r, tilt=(0.25, -0.3, 0.2), black=False, lw=None):
    lw = lw or (LW if r > 40 else max(1.6, LW * r / 50))
    style(c, lw)
    R = _rotmat(*tilt) @ _align(_V[0])
    circle(c, cx, cy, r)
    c.saveState()
    p = c.beginPath(); p.circle(cx, cy, r)
    c.clipPath(p, stroke=0, fill=0)
    for kind, pts in _FACES:
        q = pts @ R.T
        if q.mean(0)[2] < -0.25:
            continue
        xy = [(cx + x * r, cy + y * r) for x, y, z in q]
        if black and kind == "p":
            c.setFillColorRGB(0.08, 0.08, 0.08)
            poly(c, xy, fill=1)
            c.setFillColorRGB(*PAPER)
        else:
            poly(c, xy, fill=0)
    c.restoreState()
    style(c, lw)
    circle(c, cx, cy, r, fill=0)


# ---------------------------------------------------------------- helpers
def quad_grid(c, p00, p10, p11, p01, nu, nv):
    def lerp(a, b, t):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for i in range(1, nu):
        t = i / nu
        c.line(*lerp(p00, p10, t), *lerp(p01, p11, t))
    for j in range(1, nv):
        t = j / nv
        c.line(*lerp(p00, p01, t), *lerp(p10, p11, t))
    poly(c, [p00, p10, p11, p01], fill=0)


def grass(c, x0, x1, y, n=14, h=14, seed=1):
    rnd = random.Random(seed)
    c.line(x0, y, x1, y)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + rnd.random() * 0.6) / n
        hh = h * (0.6 + rnd.random() * 0.6)
        c.line(x, y, x - 4, y + hh)
        c.line(x + 3, y, x + 5, y + hh * 0.8)


def motion_lines(c, x, y, n=3, length=60, gap=16, ang=math.pi):
    for i in range(n):
        off = (i - (n - 1) / 2) * gap
        sx = x + off * math.cos(ang + math.pi / 2)
        sy = y + off * math.sin(ang + math.pi / 2)
        l = length * (1 - 0.2 * abs(i - (n - 1) / 2))
        c.line(sx, sy, sx + l * math.cos(ang), sy + l * math.sin(ang))


# ---------------------------------------------------------------- motifs
def goal(c, cx, cy, s):
    style(c)
    w, h, d = 2.0 * s, 0.85 * s, 0.55 * s
    gy = cy - 0.45 * s
    x0, x1 = cx - w / 2, cx + w / 2
    FL, FR, FTL, FTR = (x0, gy), (x1, gy), (x0, gy + h), (x1, gy + h)
    BL, BR = (x0 + 0.18 * s, gy + d), (x1 - 0.18 * s, gy + d)
    BTL, BTR = (x0 + 0.18 * s, gy + h + 0.12 * s), (x1 - 0.18 * s, gy + h + 0.12 * s)
    c.setLineWidth(1.6)
    quad_grid(c, BL, BR, BTR, BTL, 16, 7)
    quad_grid(c, FL, BL, BTL, FTL, 3, 7)
    quad_grid(c, BR, FR, FTR, BTR, 3, 7)
    quad_grid(c, FTL, FTR, BTR, BTL, 16, 2)
    style(c)
    t = 0.07 * s
    poly(c, [(x0 - t, gy), (x0, gy), (x0, gy + h), (x1, gy + h), (x1, gy), (x1 + t, gy), (x1 + t, gy + h + t), (x0 - t, gy + h + t)])
    grass(c, cx - 1.25 * s, cx + 1.25 * s, gy, n=22, seed=3)
    ball(c, cx + 0.15 * s, gy - 0.25 * s, 0.28 * s)
    c.line(cx - 1.2 * s, gy - 0.6 * s, cx + 1.2 * s, gy - 0.6 * s)


def trophy(c, cx, cy, s):
    style(c)
    # handles as tubes
    for sg in (-1, 1):
        def hp(sg=sg):
            p = c.beginPath()
            p.moveTo(cx + sg * 0.5 * s, cy + 0.75 * s)
            p.curveTo(cx + sg * 1.0 * s, cy + 0.85 * s, cx + sg * 1.0 * s, cy + 0.25 * s, cx + sg * 0.25 * s, cy + 0.1 * s)
            return p
        tube(c, hp, 0.09 * s)
    style(c)
    p = c.beginPath()
    p.moveTo(cx - 0.62 * s, cy + 0.95 * s)
    p.lineTo(cx + 0.62 * s, cy + 0.95 * s)
    p.curveTo(cx + 0.62 * s, cy + 0.3 * s, cx + 0.3 * s, cy + 0.02 * s, cx + 0.12 * s, cy - 0.02 * s)
    p.lineTo(cx - 0.12 * s, cy - 0.02 * s)
    p.curveTo(cx - 0.3 * s, cy + 0.02 * s, cx - 0.62 * s, cy + 0.3 * s, cx - 0.62 * s, cy + 0.95 * s)
    c.drawPath(p, fill=1, stroke=1)
    c.ellipse(cx - 0.62 * s, cy + 0.88 * s, cx + 0.62 * s, cy + 1.02 * s, fill=1, stroke=1)
    c.rect(cx - 0.08 * s, cy - 0.38 * s, 0.16 * s, 0.36 * s, fill=1, stroke=1)
    c.ellipse(cx - 0.16 * s, cy - 0.24 * s, cx + 0.16 * s, cy - 0.12 * s, fill=1, stroke=1)
    poly(c, P(cx, cy, s, [(-0.35, -0.38), (0.35, -0.38), (0.45, -0.55), (-0.45, -0.55)]))
    c.rect(cx - 0.55 * s, cy - 0.85 * s, 1.1 * s, 0.3 * s, fill=1, stroke=1)
    c.roundRect(cx - 0.35 * s, cy - 0.78 * s, 0.7 * s, 0.16 * s, 4, fill=1, stroke=1)
    star(c, cx, cy + 0.5 * s, 0.22 * s)
    c.line(cx - 0.45 * s, cy + 0.82 * s, cx + 0.45 * s, cy + 0.82 * s)
    for (x, y, r) in [(-0.95, 1.1, 0.1), (0.95, 1.15, 0.13), (-1.0, 0.0, 0.08), (1.0, -0.15, 0.09), (0.0, 1.3, 0.09)]:
        star(c, cx + x * s, cy + y * s, r * s)


def jersey(c, cx, cy, s, number="10"):
    style(c)
    half = [(0.22, 0.85), (0.6, 0.78), (1.02, 0.42), (0.82, 0.16), (0.58, 0.32), (0.58, -0.95)]
    pts = [(-x, y) for x, y in half] + [(x, y) for x, y in reversed(half)]
    poly(c, P(cx, cy, s, pts))
    # collar
    p = c.beginPath()
    p.moveTo(cx - 0.22 * s, cy + 0.85 * s)
    p.curveTo(cx - 0.15 * s, cy + 0.6 * s, cx + 0.15 * s, cy + 0.6 * s, cx + 0.22 * s, cy + 0.85 * s)
    p.curveTo(cx + 0.12 * s, cy + 0.72 * s, cx - 0.12 * s, cy + 0.72 * s, cx - 0.22 * s, cy + 0.85 * s)
    c.drawPath(p, fill=1, stroke=1)
    # sleeve cuffs
    for sg in (-1, 1):
        c.line(cx + sg * 0.95 * s, cy + 0.5 * s, cx + sg * 0.75 * s, cy + 0.24 * s)
    # side stripes
    for sg in (-1, 1):
        c.line(cx + sg * 0.48 * s, cy + 0.38 * s, cx + sg * 0.48 * s, cy - 0.95 * s)
    c.line(cx - 0.58 * s, cy - 0.82 * s, cx + 0.58 * s, cy - 0.82 * s)
    if number:
        outline_text(c, number, cx, cy - 0.45 * s, 0.75 * s, lw=3)
    else:
        c.setDash(6, 6)
        c.roundRect(cx - 0.38 * s, cy - 0.65 * s, 0.76 * s, 0.85 * s, 10, fill=0, stroke=1)
        c.setDash()


def boot(c, cx, cy, s):
    style(c)
    def bp():
        p = c.beginPath()
        p.moveTo(cx - 1.0 * s, cy - 0.3 * s)
        p.lineTo(cx + 0.72 * s, cy - 0.3 * s)
        p.curveTo(cx + 0.98 * s, cy - 0.3 * s, cx + 1.1 * s, cy - 0.2 * s, cx + 1.05 * s, cy - 0.08 * s)
        p.curveTo(cx + 1.0 * s, cy + 0.05 * s, cx + 0.75 * s, cy + 0.12 * s, cx + 0.45 * s, cy + 0.2 * s)
        p.lineTo(cx - 0.25 * s, cy + 0.5 * s)
        p.curveTo(cx - 0.45 * s, cy + 0.58 * s, cx - 0.75 * s, cy + 0.6 * s, cx - 0.9 * s, cy + 0.52 * s)
        p.curveTo(cx - 1.08 * s, cy + 0.3 * s, cx - 1.1 * s, cy - 0.05 * s, cx - 1.0 * s, cy - 0.3 * s)
        return p
    # studs
    for x in (-0.82, -0.55, 0.05, 0.3, 0.55, 0.8):
        c.roundRect(cx + (x - 0.06) * s, cy - 0.45 * s, 0.12 * s, 0.2 * s, 5, fill=1, stroke=1)
    c.drawPath(bp(), fill=1, stroke=1)
    # sole
    c.saveState()
    c.clipPath(bp(), stroke=0, fill=0)
    c.line(cx - 1.2 * s, cy - 0.2 * s, cx + 1.2 * s, cy - 0.2 * s)
    # stripes
    for i in range(3):
        x = cx + (-0.35 + i * 0.16) * s
        poly(c, [(x, cy - 0.2 * s), (x + 0.08 * s, cy - 0.2 * s), (x + 0.3 * s, cy + 0.5 * s), (x + 0.22 * s, cy + 0.5 * s)], fill=0)
    c.restoreState()
    # heel tab and collar
    c.line(cx - 0.9 * s, cy + 0.52 * s, cx - 0.95 * s, cy - 0.2 * s)
    p = c.beginPath()
    p.moveTo(cx - 0.88 * s, cy + 0.5 * s)
    p.curveTo(cx - 0.7 * s, cy + 0.4 * s, cx - 0.45 * s, cy + 0.42 * s, cx - 0.28 * s, cy + 0.48 * s)
    c.drawPath(p, fill=0, stroke=1)
    # laces
    for i in range(5):
        t = i / 4
        x = cx + (0.38 - 0.55 * t) * s
        y = cy + (0.2 + 0.27 * t) * s
        c.line(x - 0.06 * s, y - 0.05 * s, x + 0.07 * s, y + 0.08 * s)
        c.line(x - 0.06 * s, y + 0.06 * s, x + 0.07 * s, y - 0.04 * s)
    ball(c, cx + 0.95 * s, cy + 0.85 * s, 0.3 * s)
    motion_lines(c, cx + 0.55 * s, cy + 0.85 * s, n=3, length=0.35 * s, gap=0.15 * s, ang=math.pi * 0.95)


def whistle_cards(c, cx, cy, s):
    style(c)
    # cards
    for ang, dx, lab in ((-14, -0.55, ""), (12, 0.35, "")):
        c.saveState()
        c.translate(cx + dx * s, cy + 0.45 * s)
        c.rotate(ang)
        c.roundRect(-0.32 * s, -0.48 * s, 0.64 * s, 0.96 * s, 12, fill=1, stroke=1)
        c.roundRect(-0.25 * s, -0.4 * s, 0.5 * s, 0.8 * s, 8, fill=0, stroke=1)
        c.restoreState()
    # cord
    def cord():
        p = c.beginPath()
        p.moveTo(cx - 0.55 * s, cy - 0.45 * s)
        p.curveTo(cx - 1.1 * s, cy - 0.2 * s, cx - 1.0 * s, cy - 1.0 * s, cx - 0.2 * s, cy - 1.0 * s)
        p.curveTo(cx + 0.5 * s, cy - 1.0 * s, cx + 1.1 * s, cy - 0.9 * s, cx + 1.0 * s, cy - 0.5 * s)
        return p
    tube(c, cord, 0.05 * s)
    style(c)
    # whistle body (circle r=.35) with mouthpiece
    r = 0.35 * s
    bx, by = cx - 0.2 * s, cy - 0.45 * s
    yb = by + 0.12 * s
    xr = bx + math.sqrt(r * r - (yb - by) ** 2)
    a0 = math.degrees(math.asin((yb - by) / r))
    p = c.beginPath()
    p.moveTo(bx, by + r)
    p.lineTo(bx + 0.95 * s, by + r)
    p.lineTo(bx + 0.95 * s, yb)
    p.lineTo(xr, yb)
    p.arcTo(bx - r, by - r, bx + r, by + r, startAng=a0, extent=-(360 - 90 + a0))
    p.close()
    c.drawPath(p, fill=1, stroke=1)
    c.rect(bx + 0.12 * s, by + r - 0.06 * s, 0.22 * s, 0.06 * s, fill=1, stroke=1)
    circle(c, bx, by, 0.15 * s)
    c.line(bx + 0.8 * s, by + r, bx + 0.8 * s, yb)
    circle(c, bx - r - 0.06 * s, by, 0.07 * s)


def pitch(c, cx, cy, s):
    style(c)
    w, h = 1.4 * s, 2.0 * s
    x0, y0 = cx - w / 2, cy - h / 2
    c.setLineWidth(1.2)
    c.setDash(3, 5)
    for i in range(1, 10):
        y = y0 + h * i / 10
        c.line(x0, y, x0 + w, y)
    c.setDash()
    style(c)
    c.rect(x0, y0, w, h, fill=0, stroke=1)
    c.line(x0, cy, x0 + w, cy)
    circle(c, cx, cy, 0.18 * s, fill=0)
    circle(c, cx, cy, 4, fill=0)
    for sg in (-1, 1):
        ye = cy + sg * h / 2
        pa_w, pa_h = 0.8 * s, 0.32 * s
        ga_w, ga_h = 0.36 * s, 0.11 * s
        c.rect(cx - pa_w / 2, ye - sg * pa_h if sg > 0 else ye, pa_w, pa_h, fill=0, stroke=1)
        c.rect(cx - ga_w / 2, ye - sg * ga_h if sg > 0 else ye, ga_w, ga_h, fill=0, stroke=1)
        sy = ye - sg * 0.22 * s
        circle(c, cx, sy, 3, fill=0)
        a = 0.18 * s
        # arc outside the penalty area
        lim = ye - sg * pa_h
        dy = abs(lim - sy)
        ang = math.degrees(math.acos(min(1, dy / a)))
        base = -90 if sg > 0 else 90
        p = c.beginPath()
        p.arc(cx - a, sy - a, cx + a, sy + a, startAng=base - ang, extent=2 * ang)
        c.drawPath(p, stroke=1, fill=0)
        # goal box beyond line
        c.rect(cx - 0.12 * s, ye if sg > 0 else ye - 0.06 * s, 0.24 * s, 0.06 * s, fill=0, stroke=1)
    for (x, y, st) in [(x0, y0, 0), (x0 + w, y0, 90), (x0 + w, y0 + h, 180), (x0, y0 + h, 270)]:
        r = 0.05 * s
        p = c.beginPath()
        p.arc(x - r, y - r, x + r, y + r, startAng=st, extent=90)
        c.drawPath(p, stroke=1, fill=0)
        c.line(x, y, x, y + (0.1 * s if y == y0 else -0.1 * s))
        poly(c, [(x, y + (0.1 * s if y == y0 else -0.1 * s)), (x + (0.06 * s if x == x0 else -0.06 * s), y + (0.08 * s if y == y0 else -0.08 * s)), (x, y + (0.06 * s if y == y0 else -0.06 * s))])
    ball(c, cx + 0.2 * s, cy - 0.35 * s, 0.07 * s)


def stadium(c, cx, cy, s):
    style(c)
    # floodlights
    for sg in (-1, 1):
        x = cx + sg * 1.05 * s
        c.rect(x - 0.03 * s, cy - 0.1 * s, 0.06 * s, 1.05 * s, fill=1, stroke=1)
        quad_grid(c, (x - 0.18 * s, cy + 0.95 * s), (x + 0.18 * s, cy + 0.95 * s), (x + 0.18 * s, cy + 1.2 * s), (x - 0.18 * s, cy + 1.2 * s), 3, 2)
        for k in range(3):
            c.line(x - 0.2 * s + k * 0.2 * s, cy + 1.25 * s, x - 0.3 * s + k * 0.3 * s, cy + 1.4 * s)
    # clouds
    for (x, y, r) in [(-0.45, 1.25, 0.11), (0.5, 1.35, 0.09)]:
        for dx, dr in ((-1.2, 0.75), (0, 1), (1.1, 0.8)):
            circle(c, cx + (x + dx * r * 0.9) * s, cy + y * s, r * dr * s)
        c.rect(cx + (x - 0.2) * s, cy + (y - 0.08) * s, 0.4 * s, 0.07 * s, fill=1, stroke=0)
        c.line(cx + (x - 0.2) * s, cy + (y - 0.08) * s, cx + (x + 0.2) * s, cy + (y - 0.08) * s)
    rx, ry = 1.25 * s, 0.75 * s
    # roof + stands
    c.ellipse(cx - rx, cy - ry, cx + rx, cy + ry, fill=1, stroke=1)
    for k in range(1, 7):
        f = 1 - k * 0.07
        c.setLineWidth(LW if k in (1, 6) else 1.4)
        c.ellipse(cx - rx * f, cy - ry * f - k * 0.012 * s, cx + rx * f, cy + ry * f - k * 0.012 * s, fill=0, stroke=1)
    style(c)
    # stairs
    for i in range(12):
        a = 2 * math.pi * i / 12
        p1 = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        p2 = (cx + rx * 0.58 * math.cos(a), cy + ry * 0.58 * math.sin(a) - 0.07 * s)
        c.setLineWidth(1.4)
        c.line(*p1, *p2)
    style(c)
    # pitch
    f = 0.58
    c.ellipse(cx - rx * f, cy - ry * f - 0.07 * s, cx + rx * f, cy + ry * f - 0.07 * s, fill=1, stroke=1)
    py = cy - 0.07 * s
    pw, ph = 0.62 * s, 0.26 * s
    poly(c, [(cx - pw, py - ph), (cx + pw, py - ph), (cx + pw * 0.8, py + ph), (cx - pw * 0.8, py + ph)], fill=0)
    c.line(cx, py - ph, cx, py + ph)
    c.ellipse(cx - 0.1 * s, py - 0.06 * s, cx + 0.1 * s, py + 0.06 * s, fill=0, stroke=1)
    for sg in (-1, 1):
        poly(c, [(cx + sg * pw, py - 0.12 * s), (cx + sg * (pw - 0.12 * s), py - 0.1 * s), (cx + sg * (pw * 0.88 - 0.1 * s), py + 0.1 * s), (cx + sg * pw * 0.86, py + 0.11 * s)], fill=0)
    # flags on roof
    for i, a in enumerate([200, 235, 270, 305, 340]):
        ar = math.radians(a + 180)
        x = cx + rx * math.cos(math.radians(a)) * 0.95
        y = cy + ry * abs(math.sin(math.radians(a))) * 0.97
        c.line(x, y, x, y + 0.22 * s)
        poly(c, [(x, y + 0.22 * s), (x + 0.14 * s, y + 0.18 * s), (x, y + 0.13 * s)])
    # ground
    c.line(cx - 1.4 * s, cy - ry - 0.15 * s, cx + 1.4 * s, cy - ry - 0.15 * s)
    c.ellipse(cx - rx, cy - ry - 0.12 * s, cx + rx, cy + ry - 0.12 * s, fill=0, stroke=1)
    c.line(cx - rx, cy - 0.12 * s, cx - rx, cy)
    c.line(cx + rx, cy - 0.12 * s, cx + rx, cy)


def medal(c, cx, cy, s):
    style(c)
    poly(c, P(cx, cy, s, [(-0.55, 1.15), (-0.2, 1.15), (0.25, -0.05), (-0.1, -0.05)]))
    poly(c, P(cx, cy, s, [(0.55, 1.15), (0.2, 1.15), (-0.25, -0.05), (0.1, -0.05)]))
    for sg in (-1, 1):
        c.line(cx + sg * 0.42 * s, cy + 1.15 * s, cx + sg * 0.0 * s, cy + 0.04 * s)
    c.roundRect(cx - 0.12 * s, cy - 0.12 * s, 0.24 * s, 0.14 * s, 5, fill=1, stroke=1)
    circle(c, cx, cy - 0.55 * s, 0.45 * s)
    circle(c, cx, cy - 0.55 * s, 0.36 * s)
    star(c, cx, cy - 0.53 * s, 0.3 * s, inner=0.48)
    outline_text(c, "1", cx, cy - 0.64 * s, 0.24 * s, lw=2)
    for (x, y, r) in [(-0.85, -0.2, 0.12), (0.85, -0.4, 0.1), (-0.7, -1.05, 0.08), (0.75, 0.55, 0.09)]:
        star(c, cx + x * s, cy + y * s, r * s)


def corner_flag(c, cx, cy, s):
    style(c)
    gy = cy - 0.8 * s
    # ground: goal line (right) and touch line (towards viewer, left-down)
    c.line(cx - 0.2 * s, gy, cx + 1.25 * s, gy)
    c.line(cx - 0.2 * s, gy, cx - 0.95 * s, gy - 0.65 * s)
    p = c.beginPath()
    p.moveTo(cx + 0.35 * s, gy)
    p.curveTo(cx + 0.3 * s, gy - 0.35 * s, cx - 0.35 * s, gy - 0.45 * s, cx - 0.55 * s, gy - 0.29 * s)
    c.drawPath(p, stroke=1, fill=0)
    grass(c, cx - 1.2 * s, cx + 1.2 * s, gy - 0.8 * s, n=24, seed=5)
    c.rect(cx - 0.24 * s, gy, 0.08 * s, 1.7 * s, fill=1, stroke=1)
    p = c.beginPath()
    top = gy + 1.7 * s
    p.moveTo(cx - 0.16 * s, top)
    p.curveTo(cx + 0.2 * s, top + 0.15 * s, cx + 0.45 * s, top - 0.15 * s, cx + 0.85 * s, top)
    p.curveTo(cx + 0.8 * s, top - 0.2 * s, cx + 0.85 * s, top - 0.4 * s, cx + 0.85 * s, top - 0.6 * s)
    p.curveTo(cx + 0.45 * s, top - 0.75 * s, cx + 0.2 * s, top - 0.45 * s, cx - 0.16 * s, top - 0.6 * s)
    p.close()
    c.drawPath(p, fill=1, stroke=1)
    c.saveState()
    p = c.beginPath()
    p.moveTo(cx - 0.16 * s, top)
    p.curveTo(cx + 0.2 * s, top + 0.15 * s, cx + 0.45 * s, top - 0.15 * s, cx + 0.85 * s, top)
    p.curveTo(cx + 0.8 * s, top - 0.2 * s, cx + 0.85 * s, top - 0.4 * s, cx + 0.85 * s, top - 0.6 * s)
    p.curveTo(cx + 0.45 * s, top - 0.75 * s, cx + 0.2 * s, top - 0.45 * s, cx - 0.16 * s, top - 0.6 * s)
    p.close()
    c.clipPath(p, stroke=0, fill=0)
    c.setLineWidth(2)
    for i in range(1, 4):
        x = cx + (-0.16 + i * 0.25) * s
        c.line(x, top + 0.2 * s, x, top - 0.8 * s)
    for j in range(1, 3):
        y = top - j * 0.2 * s
        p = c.beginPath()
        p.moveTo(cx - 0.2 * s, y)
        p.curveTo(cx + 0.2 * s, y + 0.15 * s, cx + 0.45 * s, y - 0.15 * s, cx + 0.9 * s, y)
        c.drawPath(p, stroke=1, fill=0)
    c.restoreState()
    style(c)
    ball(c, cx + 0.55 * s, gy - 0.2 * s, 0.3 * s)


def scoreboard(c, cx, cy, s):
    style(c)
    for sg in (-1, 1):
        c.rect(cx + sg * 0.6 * s - 0.06 * s, cy - 1.2 * s, 0.12 * s, 0.6 * s, fill=1, stroke=1)
    c.roundRect(cx - 1.15 * s, cy - 0.65 * s, 2.3 * s, 1.45 * s, 18, fill=1, stroke=1)
    c.roundRect(cx - 1.05 * s, cy - 0.55 * s, 2.1 * s, 1.25 * s, 12, fill=1, stroke=1)
    for i in range(9):
        circle(c, cx + (-0.8 + i * 0.2) * s, cy + 0.92 * s, 0.06 * s)
    c.line(cx - 1.15 * s, cy + 0.8 * s, cx + 1.15 * s, cy + 0.8 * s)
    outline_text(c, "HEIM", cx - 0.52 * s, cy + 0.45 * s, 0.2 * s, lw=2)
    outline_text(c, "GAST", cx + 0.52 * s, cy + 0.45 * s, 0.2 * s, lw=2)
    for sg, num in ((-1, "2"), (1, "1")):
        c.roundRect(cx + sg * 0.52 * s - 0.32 * s, cy - 0.35 * s, 0.64 * s, 0.7 * s, 10, fill=1, stroke=1)
        outline_text(c, num, cx + sg * 0.52 * s, cy - 0.22 * s, 0.55 * s, lw=2.6)
    circle(c, cx, cy + 0.05 * s, 0.05 * s)
    circle(c, cx, cy - 0.15 * s, 0.05 * s)
    ball(c, cx, cy + 1.25 * s, 0.25 * s)
    for sg in (-1, 1):
        star(c, cx + sg * 0.55 * s, cy + 1.2 * s, 0.11 * s)


def scarf(c, cx, cy, s):
    style(c)
    N = 120
    pts = []
    for i in range(N + 1):
        t = i / N
        x = cx + (-1.1 + 2.2 * t) * s
        y = cy + 0.45 * s * math.sin(t * 2 * math.pi) * (1 - 0.3 * t) + 0.25 * s * (0.5 - t)
        pts.append((x, y))
    w = 0.22 * s
    L, R = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(N, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        nx, ny = -dy / n, dx / n
        L.append((x + nx * w, y + ny * w))
        R.append((x - nx * w, y - ny * w))
    poly(c, L + R[::-1])
    for i in range(0, N + 1, 10):
        if 0 < i < N:
            c.line(*L[i], *R[i])
    for i in (3, 117):
        c.setLineWidth(1.6)
        c.line(*L[i], *R[i])
    style(c)
    for end, sgn in ((0, -1), (N, 1)):
        a, b = L[end], R[end]
        for k in range(8):
            t = k / 7
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            c.line(x, y, x + sgn * 0.14 * s, y - 0.03 * s)
    # little stars on the stripes
    for i in range(15, N, 20):
        x, y = pts[i]
        star(c, x, y, 0.08 * s)
    ball(c, cx, cy - 0.95 * s, 0.32 * s)
    for (x, y) in ((-0.9, -0.85), (0.9, -0.75), (-0.6, 0.85), (0.7, 0.95)):
        star(c, cx + x * s, cy + y * s, 0.1 * s)


def pennant(c, cx, cy, s):
    style(c)
    c.line(cx - 0.75 * s, cy + 0.95 * s, cx, cy + 1.3 * s)
    c.line(cx + 0.75 * s, cy + 0.95 * s, cx, cy + 1.3 * s)
    circle(c, cx, cy + 1.3 * s, 0.05 * s)
    for k in range(9):
        x = cx + (-0.08 + k * 0.02) * s
        c.line(cx, cy - 1.05 * s, x, cy - 1.35 * s)
    circle(c, cx, cy - 1.05 * s, 0.05 * s)
    poly(c, P(cx, cy, s, [(-0.8, 0.9), (0.8, 0.9), (0, -1.05)]))
    poly(c, P(cx, cy, s, [(-0.65, 0.78), (0.65, 0.78), (0, -0.78)]))
    c.roundRect(cx - 0.85 * s, cy + 0.88 * s, 1.7 * s, 0.1 * s, 4, fill=1, stroke=1)
    ball(c, cx, cy + 0.3 * s, 0.25 * s)
    star(c, cx - 0.35 * s, cy + 0.62 * s, 0.07 * s)
    star(c, cx + 0.35 * s, cy + 0.62 * s, 0.07 * s)
    star(c, cx, cy - 0.25 * s, 0.12 * s)


def tactics(c, cx, cy, s):
    style(c)
    c.roundRect(cx - 0.85 * s, cy - 1.15 * s, 1.7 * s, 2.3 * s, 16, fill=1, stroke=1)
    c.roundRect(cx - 0.75 * s, cy - 1.05 * s, 1.5 * s, 2.1 * s, 8, fill=1, stroke=1)
    c.setLineWidth(2)
    x0, y0, w, h = cx - 0.65 * s, cy - 0.95 * s, 1.3 * s, 1.9 * s
    c.rect(x0, y0, w, h, fill=0, stroke=1)
    c.line(x0, cy, x0 + w, cy)
    circle(c, cx, cy, 0.17 * s, fill=0)
    c.rect(cx - 0.35 * s, y0, 0.7 * s, 0.28 * s, fill=0, stroke=1)
    c.rect(cx - 0.35 * s, y0 + h - 0.28 * s, 0.7 * s, 0.28 * s, fill=0, stroke=1)
    style(c)
    team = [(0, -0.82), (-0.42, -0.55), (-0.14, -0.6), (0.14, -0.6), (0.42, -0.55), (-0.3, -0.25), (0, -0.2), (0.3, -0.25), (-0.38, 0.12), (0, 0.2), (0.38, 0.12)]
    for x, y in team:
        circle(c, cx + x * s, cy + y * s, 0.065 * s)
    opp = [(-0.3, 0.45), (0.3, 0.45), (0, 0.6), (-0.15, 0.82), (0.15, 0.82)]
    for x, y in opp:
        X, Y, d = cx + x * s, cy + y * s, 0.05 * s
        c.line(X - d, Y - d, X + d, Y + d)
        c.line(X - d, Y + d, X + d, Y - d)
    c.setDash(8, 7)
    for (a, b) in [((0, 0.2), (0.05, 0.62)), ((-0.38, 0.12), (-0.5, 0.6)), ((0.38, 0.12), (0.2, 0.75))]:
        x1, y1, x2, y2 = cx + a[0] * s, cy + a[1] * s + 0.08 * s, cx + b[0] * s, cy + b[1] * s
        c.line(x1, y1, x2, y2)
        ang = math.atan2(y2 - y1, x2 - x1)
        c.setDash()
        poly(c, [(x2, y2), polar(x2, y2, 14, ang + math.pi - 0.45), polar(x2, y2, 14, ang + math.pi + 0.45)], fill=0)
        c.setDash(8, 7)
    c.setDash()
    ball(c, cx + 0.1 * s, cy + 0.3 * s, 0.05 * s)
    # pen
    c.saveState()
    c.translate(cx + 0.95 * s, cy - 0.5 * s)
    c.rotate(20)
    c.roundRect(-0.05 * s, -0.4 * s, 0.1 * s, 0.75 * s, 6, fill=1, stroke=1)
    poly(c, [(-0.05 * s, -0.4 * s), (0.05 * s, -0.4 * s), (0, -0.55 * s)])
    c.restoreState()


def tor(c, cx, cy, s):
    style(c)
    pts = []
    rnd = random.Random(7)
    n = 18
    for i in range(2 * n):
        rr = (1.15 + rnd.random() * 0.15) * s if i % 2 == 0 else 0.8 * s
        pts.append(polar(cx, cy, rr, math.pi / 2 + i * math.pi / n))
    poly(c, pts)
    pts2 = []
    for i in range(2 * n):
        rr = 0.95 * s if i % 2 == 0 else 0.7 * s
        pts2.append(polar(cx, cy, rr, math.pi / 2 + i * math.pi / n + math.pi / (2 * n)))
    poly(c, pts2)
    size = fit_size("TOOOR!", "Bold", 1.9 * s, 0.6 * s)
    outline_text(c, "TOOOR!", cx, cy - 0.2 * s, size, lw=3.2)
    ball(c, cx + 0.9 * s, cy + 0.95 * s, 0.25 * s)
    motion_lines(c, cx + 0.62 * s, cy + 0.95 * s, n=3, length=0.4 * s, gap=0.13 * s, ang=math.pi * 1.1)
    for (x, y, r) in [(-1.1, 1.15, 0.12), (-1.25, -0.7, 0.1), (1.2, -0.9, 0.13), (0.1, -1.4, 0.09), (-0.5, -1.35, 0.07)]:
        star(c, cx + x * s, cy + y * s, r * s)


# ---------------------------------------------------------------- characters
def _eye(c, x, y, r, look=(0.15, -0.1), closed=False):
    if closed:
        p = c.beginPath()
        p.arc(x - r, y - r, x + r, y + r, startAng=200, extent=140)
        c.drawPath(p, stroke=1, fill=0)
        return
    c.ellipse(x - r * 0.85, y - r * 1.1, x + r * 0.85, y + r * 1.1, fill=1, stroke=1)
    px, py = x + look[0] * r, y + look[1] * r
    c.setFillColorRGB(0, 0, 0)
    circle(c, px, py, r * 0.5, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    circle(c, px + r * 0.18, py + r * 0.22, r * 0.17, stroke=0)
    c.setFillColorRGB(*PAPER)


def _face(c, cx, cy, r, mood="happy"):
    # white face patch so ball lines don't cross the face
    c.saveState()
    c.setStrokeColorRGB(1, 1, 1)
    c.ellipse(cx - 0.62 * r, cy - 0.5 * r, cx + 0.62 * r, cy + 0.42 * r, fill=1, stroke=0)
    c.restoreState()
    style(c)
    closed = mood == "sleep"
    _eye(c, cx - 0.25 * r, cy + 0.12 * r, 0.17 * r, closed=closed)
    _eye(c, cx + 0.25 * r, cy + 0.12 * r, 0.17 * r, closed=closed)
    if mood == "sleep":
        c.ellipse(cx - 0.08 * r, cy - 0.32 * r, cx + 0.08 * r, cy - 0.16 * r, fill=1, stroke=1)
    else:
        p = c.beginPath()
        p.moveTo(cx - 0.3 * r, cy - 0.15 * r)
        p.curveTo(cx - 0.2 * r, cy - 0.5 * r, cx + 0.2 * r, cy - 0.5 * r, cx + 0.3 * r, cy - 0.15 * r)
        p.close()
        c.drawPath(p, fill=1, stroke=1)
        p = c.beginPath()
        p.moveTo(cx - 0.12 * r, cy - 0.36 * r)
        p.curveTo(cx - 0.05 * r, cy - 0.27 * r, cx + 0.05 * r, cy - 0.27 * r, cx + 0.12 * r, cy - 0.36 * r)
        c.drawPath(p, fill=0, stroke=1)
    # cheeks
    c.setLineWidth(1.6)
    for sg in (-1, 1):
        c.ellipse(cx + sg * 0.5 * r - 0.08 * r, cy - 0.12 * r, cx + sg * 0.5 * r + 0.08 * r, cy - 0.02 * r, fill=0, stroke=1)
    style(c)


def _limb(c, x1, y1, x2, y2, bend, w):
    def lp():
        p = c.beginPath()
        mx, my = (x1 + x2) / 2 + bend[0], (y1 + y2) / 2 + bend[1]
        p.moveTo(x1, y1)
        p.curveTo(mx, my, mx, my, x2, y2)
        return p
    tube(c, lp, w)
    style(c)


def _hand(c, x, y, r):
    circle(c, x, y, r)


def _shoe(c, x, y, r, sg=1):
    c.ellipse(x - r * (1.4 if sg < 0 else 0.6), y - r * 0.6, x + r * (1.4 if sg > 0 else 0.6), y + r * 0.6, fill=1, stroke=1)
    c.line(x - r * 0.3 * sg, y - r * 0.6, x - r * 0.3 * sg, y + r * 0.5)


def character(c, cx, cy, s, pose="wave"):
    style(c)
    r = 0.7 * s
    w = 0.07 * s
    by = cy + 0.1 * s
    # legs
    if pose == "jump":
        _limb(c, cx - 0.3 * s, by - 0.55 * s, cx - 0.55 * s, by - 1.0 * s, (-0.15 * s, 0.05 * s), w)
        _limb(c, cx + 0.3 * s, by - 0.55 * s, cx + 0.55 * s, by - 1.0 * s, (0.15 * s, 0.05 * s), w)
        _shoe(c, cx - 0.6 * s, by - 1.05 * s, 0.11 * s, -1)
        _shoe(c, cx + 0.6 * s, by - 1.05 * s, 0.11 * s, 1)
    elif pose == "sleep":
        pass
    else:
        _limb(c, cx - 0.25 * s, by - 0.6 * s, cx - 0.3 * s, by - 1.05 * s, (-0.05 * s, 0), w)
        _limb(c, cx + 0.25 * s, by - 0.6 * s, cx + 0.3 * s, by - 1.05 * s, (0.05 * s, 0), w)
        _shoe(c, cx - 0.33 * s, by - 1.1 * s, 0.12 * s, -1)
        _shoe(c, cx + 0.33 * s, by - 1.1 * s, 0.12 * s, 1)
    # arms
    if pose == "wave":
        _limb(c, cx - 0.65 * s, by, cx - 1.0 * s, by - 0.35 * s, (-0.05 * s, 0.05 * s), w)
        _limb(c, cx + 0.65 * s, by + 0.1 * s, cx + 1.0 * s, by + 0.65 * s, (0.15 * s, -0.05 * s), w)
        _hand(c, cx - 1.02 * s, by - 0.38 * s, 0.1 * s)
        _hand(c, cx + 1.02 * s, by + 0.7 * s, 0.1 * s)
        for k in range(3):
            a = math.radians(30 + k * 30)
            c.line(*polar(cx + 1.02 * s, by + 0.7 * s, 0.17 * s, a), *polar(cx + 1.02 * s, by + 0.7 * s, 0.27 * s, a))
    elif pose == "jump" or pose == "crown":
        _limb(c, cx - 0.62 * s, by + 0.2 * s, cx - 0.95 * s, by + 0.8 * s, (-0.12 * s, 0), w)
        _limb(c, cx + 0.62 * s, by + 0.2 * s, cx + 0.95 * s, by + 0.8 * s, (0.12 * s, 0), w)
        _hand(c, cx - 0.97 * s, by + 0.85 * s, 0.1 * s)
        _hand(c, cx + 0.97 * s, by + 0.85 * s, 0.1 * s)
    if pose == "sleep":
        # pillow
        c.roundRect(cx - 1.15 * s, by - 0.95 * s, 2.3 * s, 0.4 * s, 25, fill=1, stroke=1)
        c.setLineWidth(1.6)
        c.line(cx - 0.9 * s, by - 0.75 * s, cx - 0.6 * s, by - 0.75 * s)
        style(c)
        by -= 0.15 * s
    ball(c, cx, by, r, tilt=(0.6, 0.4, 0.1))
    _face(c, cx, by - 0.05 * r, r, mood="sleep" if pose == "sleep" else "happy")
    if pose == "crown":
        top = by + r * 0.92
        poly(c, [(cx - 0.4 * s, top - 0.05 * s), (cx + 0.4 * s, top - 0.05 * s), (cx + 0.45 * s, top + 0.35 * s), (cx + 0.22 * s, top + 0.15 * s),
                 (cx, top + 0.42 * s), (cx - 0.22 * s, top + 0.15 * s), (cx - 0.45 * s, top + 0.35 * s)])
        for x in (-0.45, 0, 0.45):
            circle(c, cx + x * s, top + (0.42 if x == 0 else 0.35) * s, 0.05 * s)
        circle(c, cx, top + 0.08 * s, 0.06 * s)
        for (x, y) in ((-1.15, 0.2), (1.15, 0.1), (-0.9, 1.25), (0.95, 1.3)):
            star(c, cx + x * s, cy + y * s, 0.1 * s)
    if pose == "jump":
        for (x, y, rr) in ((-1.2, 0.0, 0.12), (1.2, -0.1, 0.1), (-0.7, 1.35, 0.1), (0.7, 1.4, 0.13), (0, 1.55, 0.08)):
            star(c, cx + x * s, cy + y * s, rr * s)
    if pose == "sleep":
        for i, (x, y, sz) in enumerate(((0.75, 0.75, 0.18), (0.98, 1.0, 0.24), (1.25, 1.3, 0.3))):
            outline_text(c, "Z", cx + x * s, cy + y * s, sz * s, lw=2)
        star(c, cx - 1.1 * s, cy + 1.15 * s, 0.22 * s, inner=0.5)
        for (x, y) in ((-0.6, 1.4), (-0.3, 1.2), (0.3, 1.5)):
            star(c, cx + x * s, cy + y * s, 0.07 * s)
    if pose == "wave":
        grass(c, cx - 1.2 * s, cx + 1.2 * s, cy - 1.17 * s, n=20, seed=9)
        star(c, cx - 1.0 * s, cy + 1.1 * s, 0.1 * s)


# ---------------------------------------------------------------- mandalas
def ring_petals(c, cx, cy, r0, r1, n, rot=0, inner=False, pointy=True):
    for i in range(n):
        a = rot + 2 * math.pi * i / n
        w = math.pi / n * 0.95
        p = c.beginPath()
        p.moveTo(*polar(cx, cy, r0, a - w))
        k = 1.0 if pointy else 1.12
        p.curveTo(*polar(cx, cy, r0 + (r1 - r0) * 0.6, a - w * 1.05), *polar(cx, cy, r1 * (0.97 if pointy else k), a - w * (0.3 if pointy else 0.7)), *polar(cx, cy, r1, a))
        p.curveTo(*polar(cx, cy, r1 * (0.97 if pointy else k), a + w * (0.3 if pointy else 0.7)), *polar(cx, cy, r0 + (r1 - r0) * 0.6, a + w * 1.05), *polar(cx, cy, r0, a + w))
        p.close()
        c.drawPath(p, fill=1, stroke=1)
        if inner:
            rr0, rr1 = r0 + (r1 - r0) * 0.15, r0 + (r1 - r0) * 0.7
            w2 = w * 0.45
            p = c.beginPath()
            p.moveTo(*polar(cx, cy, rr0, a - w2))
            p.curveTo(*polar(cx, cy, rr1 * 0.9, a - w2), *polar(cx, cy, rr1, a - w2 * 0.3), *polar(cx, cy, rr1, a))
            p.curveTo(*polar(cx, cy, rr1, a + w2 * 0.3), *polar(cx, cy, rr1 * 0.9, a + w2), *polar(cx, cy, rr0, a + w2))
            c.drawPath(p, fill=0, stroke=1)


def ring_scallops(c, cx, cy, rm, n, rot=0):
    rr = rm * math.sin(math.pi / n) * 1.15
    for i in range(n):
        x, y = polar(cx, cy, rm, rot + 2 * math.pi * i / n)
        circle(c, x, y, rr)
    return rm - rr * 0.3


def ring_balls(c, cx, cy, rm, n, br, rot=0):
    for i in range(n):
        x, y = polar(cx, cy, rm, rot + 2 * math.pi * i / n)
        ball(c, x, y, br, tilt=(i * 0.7, i * 0.3, i))


def ring_stars(c, cx, cy, rm, n, sr, rot=0):
    style(c)
    for i in range(n):
        a = rot + 2 * math.pi * i / n
        x, y = polar(cx, cy, rm, a)
        star(c, x, y, sr, rot=a)


def ring_dots(c, cx, cy, rm, n, dr, rot=0):
    for i in range(n):
        x, y = polar(cx, cy, rm, rot + 2 * math.pi * i / n)
        circle(c, x, y, dr)


def ring_zigzag(c, cx, cy, r0, r1, n, rot=0):
    pts = []
    for i in range(2 * n):
        pts.append(polar(cx, cy, r1 if i % 2 == 0 else r0, rot + math.pi * i / n))
    poly(c, pts)


def ring_boots(c, cx, cy, rm, n, sz, rot=0):
    for i in range(n):
        a = rot + 2 * math.pi * i / n
        x, y = polar(cx, cy, rm, a)
        c.saveState()
        c.translate(x, y)
        c.rotate(math.degrees(a) - 90)
        trophy_mini(c, 0, 0, sz)
        c.restoreState()


def trophy_mini(c, x, y, s):
    style(c, lw=2)
    p = c.beginPath()
    p.moveTo(x - 0.6 * s, y + 0.8 * s)
    p.lineTo(x + 0.6 * s, y + 0.8 * s)
    p.curveTo(x + 0.6 * s, y + 0.1 * s, x + 0.2 * s, y - 0.1 * s, x, y - 0.1 * s)
    p.curveTo(x - 0.2 * s, y - 0.1 * s, x - 0.6 * s, y + 0.1 * s, x - 0.6 * s, y + 0.8 * s)
    c.drawPath(p, fill=1, stroke=1)
    c.rect(x - 0.08 * s, y - 0.5 * s, 0.16 * s, 0.4 * s, fill=1, stroke=1)
    c.rect(x - 0.4 * s, y - 0.75 * s, 0.8 * s, 0.25 * s, fill=1, stroke=1)
    style(c)


def mandala(c, cx, cy, R, variant):
    rnd = random.Random(variant * 31 + 5)
    style(c)
    plans = {
        0: [("petals", 1.0, 0.72, 12, True), ("circle", 0.72), ("balls", 0.6, 10, 0.09), ("circle", 0.48), ("zig", 0.38, 0.48, 16), ("circle", 0.38), ("ball", 0.3)],
        1: [("scallop", 0.9, 16), ("circle", 0.82), ("petals", 0.82, 0.55, 8, True), ("circle", 0.55), ("stars", 0.47, 12, 0.06), ("circle", 0.4), ("ball", 0.32)],
        2: [("petals", 1.0, 0.6, 16, False), ("circle", 0.6), ("dots", 0.54, 24, 0.035), ("circle", 0.48), ("petals", 0.48, 0.34, 10, True), ("ball", 0.3)],
        3: [("zig", 0.85, 1.0, 20), ("circle", 0.85), ("balls", 0.74, 12, 0.08), ("circle", 0.63), ("petals", 0.63, 0.42, 12, True), ("circle", 0.42), ("ball", 0.33)],
        4: [("petals", 1.0, 0.7, 8, True), ("petals", 0.92, 0.6, 8, False, True), ("circle", 0.6), ("trophies", 0.5, 8, 0.07), ("circle", 0.4), ("ball", 0.32)],
        5: [("scallop", 0.92, 24), ("circle", 0.85), ("stars", 0.76, 10, 0.08), ("circle", 0.66), ("zig", 0.56, 0.66, 14), ("circle", 0.56), ("petals", 0.56, 0.38, 14, False), ("ball", 0.3)],
        6: [("petals", 1.0, 0.5, 6, True), ("petals", 0.9, 0.5, 6, True, True), ("circle", 0.5), ("balls", 0.42, 8, 0.07), ("circle", 0.33), ("ball", 0.27)],
        7: [("dots", 0.97, 30, 0.03), ("circle", 0.92), ("petals", 0.92, 0.66, 18, False), ("circle", 0.66), ("scallop", 0.56, 12), ("circle", 0.5), ("stars", 0.43, 8, 0.05), ("ball", 0.34)],
    }
    for step in plans[variant]:
        k = step[0]
        if k == "petals":
            _, r1, r0, n, inn, *off = step
            ring_petals(c, cx, cy, r0 * R, r1 * R, n, rot=(math.pi / n if off else math.pi / 2), inner=inn, pointy=True if inn else False)
        elif k == "circle":
            circle(c, cx, cy, step[1] * R)
        elif k == "balls":
            ring_balls(c, cx, cy, step[1] * R, step[2], step[3] * R, rot=math.pi / 2)
            style(c)
        elif k == "zig":
            ring_zigzag(c, cx, cy, step[1] * R, step[2] * R, step[3], rot=math.pi / 2)
        elif k == "scallop":
            ring_scallops(c, cx, cy, step[1] * R, step[2], rot=math.pi / 2)
        elif k == "stars":
            ring_stars(c, cx, cy, step[1] * R, step[2], step[3] * R, rot=math.pi / 2)
        elif k == "dots":
            ring_dots(c, cx, cy, step[1] * R, step[2], step[3] * R)
        elif k == "trophies":
            ring_boots(c, cx, cy, step[1] * R, step[2], step[3] * R, rot=math.pi / 2)
        elif k == "ball":
            ball(c, cx, cy, step[1] * R, tilt=(variant * 0.4, variant * 0.2, 0.1))
            style(c)


def ball_rain(c, x0, y0, w, h, seed):
    rnd = random.Random(seed)
    placed = []
    tries = 0
    while tries < 4000 and len(placed) < 26:
        tries += 1
        r = rnd.uniform(28, 75) if len(placed) < 14 else rnd.uniform(18, 40)
        x = rnd.uniform(x0 + r, x0 + w - r)
        y = rnd.uniform(y0 + r, y0 + h - r)
        if all(math.hypot(x - a, y - b) > r + rr + 10 for a, b, rr in placed):
            placed.append((x, y, r))
    for x, y, r in placed:
        ball(c, x, y, r, tilt=(rnd.random() * 3, rnd.random() * 3, rnd.random() * 3))
    style(c)
    n = 0
    tries = 0
    while tries < 3000 and n < 30:
        tries += 1
        r = rnd.uniform(9, 18)
        x = rnd.uniform(x0 + r, x0 + w - r)
        y = rnd.uniform(y0 + r, y0 + h - r)
        if all(math.hypot(x - a, y - b) > r + rr + 6 for a, b, rr in placed):
            placed.append((x, y, r))
            star(c, x, y, r, rot=rnd.random())
            n += 1
