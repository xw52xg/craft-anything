"""Background / prop drawing kit -- buttery flat pastel shapes, same
deep-brown contour language as the characters, so everything belongs to the
same sticker-style picture book.
"""

import math

import palette as pal
from draw import (
    IDENT,
    radial_sprite,
    T,
    arc_pts,
    bez,
    capsule,
    ellipse,
    mul,
    offset_poly,
    superellipse,
)

LINE = 5.0  # prop outline width (thinner than the characters' 6.8)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def band(r, m, y0, y1, fill, x0=-260, x1=2180):
    r.poly(m, rect(x0, y0, x1, y1), fill)


def sky_stack(r, m, stops, y0=-300, y1=900):
    """Flat horizontal colour bands (no gradients -- keeps the sticker look)."""
    n = len(stops)
    for i, c in enumerate(stops):
        a = y0 + (y1 - y0) * i / n
        b = y0 + (y1 - y0) * (i + 1) / n
        band(r, m, a, b + 1, c)


def hill(r, m, cx, ybase, w, h, fill, outline=None, ow=0.0):
    pts = [(cx - w * 0.5, ybase)]
    pts += bez((cx - w * 0.5, ybase), (cx - w * 0.34, ybase - h * 1.18),
               (cx + w * 0.34, ybase - h * 1.18), (cx + w * 0.5, ybase), 22)
    pts += [(cx + w * 0.5, ybase + h * 0.6), (cx - w * 0.5, ybase + h * 0.6)]
    r.part(m, pts, fill, outline, ow)


def grass_edge(r, m, ybase, amp, color, x0=-200, x1=2120, step=90, phase=0.0, bottom=1200):
    pts = []
    x = x0
    while x <= x1:
        pts.append((x, ybase + amp * math.sin(x * 0.004 + phase) + amp * 0.4 * math.sin(x * 0.013 + phase * 2)))
        x += step
    pts += [(x1, bottom), (x0, bottom)]
    r.poly(m, pts, color)


def cloud(r, m, cx, cy, s, fill, alpha=255):
    for (dx, dy, rr) in ((-0.9, 0.15, 0.62), (-0.25, -0.28, 0.85), (0.5, 0.02, 0.70), (1.05, 0.22, 0.5)):
        p = ellipse(cx + dx * s, cy + dy * s, rr * s, rr * s * 0.86, n=30)
        if alpha >= 255:
            r.poly(m, p, fill)
        else:
            r.soft(m, p, fill, alpha)


def sun_disc(r, m, cx, cy, rad, fill, halo=0.0, halo_col=(255, 236, 170), halo_a=60):
    if halo > 0:
        for i, k in enumerate((3.4, 2.2, 1.5)):
            r.soft(m, ellipse(cx, cy, rad * k, rad * k, n=40), halo_col, halo_a / (i + 1))
    r.poly(m, ellipse(cx, cy, rad, rad, n=40), fill)


def moon(r, m, cx, cy, rad, fill, glow=True):
    if glow:
        r.soft(m, ellipse(cx, cy, rad * 2.8, rad * 2.8, n=40), (255, 244, 200), 40)
    r.poly(m, ellipse(cx, cy, rad, rad, n=36), fill)


def star4(r, m, x, y, s, fill, alpha=255):
    pts = [(x, y - s * 1.35), (x + s * 0.30, y - s * 0.30), (x + s * 1.35, y),
           (x + s * 0.30, y + s * 0.30), (x, y + s * 1.35), (x - s * 0.30, y + s * 0.30),
           (x - s * 1.35, y), (x - s * 0.30, y - s * 0.30)]
    if alpha >= 255:
        r.poly(m, pts, fill)
    else:
        r.soft(m, pts, fill, alpha)


def star5(r, m, x, y, s, fill, rot=0.0, alpha=255):
    pts = []
    for i in range(10):
        a = rot - math.pi / 2 + i * math.pi / 5
        rr = s if i % 2 == 0 else s * 0.45
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    if alpha >= 255:
        r.poly(m, pts, fill)
    else:
        r.soft(m, pts, fill, alpha)


def tree(r, m, x, ybase, s, leaf, leaf_d, trunk=pal.WOOD_D):
    t = rect(x - s * 0.09, ybase - s * 0.95, x + s * 0.09, ybase)
    r.part(m, t, trunk, pal.INK, LINE * 0.9)
    for (dx, dy, rr) in ((0, -1.28, 0.62), (-0.42, -1.02, 0.46), (0.44, -1.05, 0.44), (0.02, -0.86, 0.5)):
        r.part(m, ellipse(x + dx * s, ybase + dy * s, rr * s, rr * s * 0.94, n=30),
               leaf, pal.INK, LINE * 0.9)


def bush(r, m, x, ybase, s, fill, outline=pal.INK, ow=LINE * 0.8):
    polys = [ellipse(x, ybase - s * 0.52, s * 0.95, s * 0.62, n=28),
             ellipse(x - s * 0.62, ybase - s * 0.34, s * 0.58, s * 0.44, n=24),
             ellipse(x + s * 0.62, ybase - s * 0.36, s * 0.6, s * 0.46, n=24),
             ellipse(x, ybase - s * 0.82, s * 0.52, s * 0.4, n=24)]
    r.part(m, polys, fill, outline, ow if outline else 0)


def grass_tuft(r, m, x, ybase, s, fill, n=5):
    """A clump of thin blades -- reads as grass instead of green fingers."""
    for i in range(n):
        t = (i / max(1, n - 1) - 0.5)
        bx = x + t * s * 0.62
        lean = t * s * 0.85 + (6 if i % 2 else -6)
        tipy = ybase - s * (0.72 + 0.30 * math.cos(t * 2.4))
        pts = bez((bx, ybase), (bx + lean * 0.25, ybase - (ybase - tipy) * 0.55),
                  (bx + lean * 0.85, tipy + s * 0.12), (bx + lean, tipy), 7)
        r.part(m, capsule(pts, [s * 0.048] * len(pts)), fill)


def flower(r, m, x, y, s, petal, core):
    for i in range(5):
        a = i * 2 * math.pi / 5
        r.poly(m, ellipse(x + math.cos(a) * s * 0.62, y + math.sin(a) * s * 0.62, s * 0.52, s * 0.52, n=18), petal)
    r.poly(m, ellipse(x, y, s * 0.4, s * 0.4, n=16), core)


def flower_plant(r, m, x, ybase, s, petal, core, stem=pal.LEAF_D):
    stem_pts = bez((x, ybase), (x - s * 0.2, ybase - s * 0.6), (x + s * 0.25, ybase - s * 1.0), (x + s * 0.1, ybase - s * 1.4), 8)
    r.part(m, capsule(stem_pts, [s * 0.075] * len(stem_pts)), stem)
    flower(r, m, x + s * 0.1, ybase - s * 1.52, s * 0.78, petal, core)


def planks(r, m, y0, y1, fill, sep, n=9, x0=-200, x1=2120, vertical=True):
    r.poly(m, rect(x0, y0, x1, y1), fill)
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        if vertical:
            r.poly(m, rect(x - 2, y0, x + 2, y1), sep)
        else:
            y = y0 + (y1 - y0) * i / n
            r.poly(m, rect(x0, y - 2, x1, y + 2), sep)


def window(r, m, x0, y0, x1, y1, sky, frame, sun=None, sill=None):
    r.part(m, rect(x0, y0, x1, y1), sky, frame, LINE * 2.2)
    if sun:
        sun_disc(r, m, sun[0], sun[1], sun[2], sun[3], halo=1.0, halo_a=90)
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    r.part(m, rect(cx - 7, y0, cx + 7, y1), frame)
    r.part(m, rect(x0, cy - 7, x1, cy + 7), frame)
    if sill:
        r.part(m, rect(x0 - 34, y1, x1 + 34, y1 + 26), sill, pal.INK, LINE)


def curtain(r, m, inner_x, y0, y1, w, dirn, fill, shade, open_amt=0.0):
    """Panel hanging from a rod; `inner_x` is the window-facing edge.

    dirn = -1 -> panel hangs to the left of inner_x, +1 -> to the right.
    open_amt 0..1 gathers the panel away from the window.
    """
    w_eff = w * (1.0 - 0.34 * open_amt)
    x_in = inner_x + dirn * open_amt * w * 0.55
    x_out = x_in + dirn * w_eff
    top_in = (x_in, y0)
    top_out = (x_out, y0 + 6)
    # outer edge bows slightly, bottom has two soft scallops
    outer_pts = bez(top_out, (x_out + dirn * w_eff * 0.20, y0 + (y1 - y0) * 0.45),
                    (x_out - dirn * w_eff * 0.05, y0 + (y1 - y0) * 0.78), (x_out + dirn * w_eff * 0.10, y1), 12)
    bot = bez((x_out + dirn * w_eff * 0.10, y1), (x_out - dirn * w_eff * 0.30, y1 - w_eff * 0.30),
              (x_in + dirn * w_eff * 0.30, y1 - w_eff * 0.30), (x_in, y1 - 4), 12)
    inner_pts = bez((x_in, y1 - 4), (x_in - dirn * w_eff * 0.16, y0 + (y1 - y0) * 0.55),
                    (x_in + dirn * w_eff * 0.06, y0 + (y1 - y0) * 0.25), top_in, 12)
    r.part(m, outer_pts + bot[1:] + inner_pts[1:], fill, pal.INK, LINE)
    for k in (0.30, 0.58):
        xa = x_in + dirn * w_eff * k
        r.part(m, capsule([(xa, y0 + 14), (xa + dirn * 6 * math.sin(k * 9), y1 - 20)], [3.0, 3.0]), shade)


def rug(r, m, cx, cy, rx, ry, fill, ring):
    r.poly(m, ellipse(cx, cy, rx, ry, n=44), fill)
    r.poly(m, ellipse(cx, cy, rx * 0.74, ry * 0.74, n=44), ring)


def rr(x0, y0, x1, y1, c=18.0, n=6):
    """Rounded rectangle polygon (proper straight edges + circular corners)."""
    c = min(c, abs(x1 - x0) * 0.5, abs(y1 - y0) * 0.5)
    pts = []
    for (cx, cy), a0, a1 in (
        ((x1 - c, y0 + c), -90.0, 0.0),
        ((x1 - c, y1 - c), 0.0, 90.0),
        ((x0 + c, y1 - c), 90.0, 180.0),
        ((x0 + c, y0 + c), 180.0, 270.0),
    ):
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append((cx + c * math.cos(a), cy + c * math.sin(a)))
    return pts


def bed(r, m, x0, x1, ybase, frame, blanket, sheet, pillow):
    """Side-view bed: headboard, frame, mattress, plump pillow, folded blanket."""
    top = ybase - 120.0
    # headboard
    r.part(m, rr(x0 - 36, ybase - 226, x0 + 30, ybase - 60, 26), frame, pal.INK, LINE)
    # frame
    r.part(m, rr(x0 - 10, ybase - 66, x1 - 16, ybase, 22), frame, pal.INK, LINE)
    for lx in (x0 + 74, x1 - 74):
        r.part(m, capsule([(lx, ybase - 4), (lx, ybase + 6)], [16, 16]), frame, pal.INK, LINE * 0.85)
    # mattress
    r.part(m, rr(x0 - 6, top, x1 - 22, top + 70, 28), sheet, pal.INK, LINE)
    # plump pillow
    r.part(m, superellipse(x0 + 128, top - 8, 104, 42, p=2.6, n=40), pillow, pal.INK, LINE)
    # folded blanket over the right half
    bx0 = x0 + 250
    pts = [(bx0, top + 6)]
    pts += bez((bx0, top + 6), (bx0 + 90, top - 26), (x1 - 210, top - 20), (x1 - 22, top + 10), 14)
    pts += [(x1 - 22, top + 96), (x1 - 60, top + 118)]
    pts += bez((x1 - 60, top + 118), (x1 - 230, top + 132), (bx0 + 90, top + 128), (bx0 - 6, top + 96), 14)
    r.part(m, pts, blanket, pal.INK, LINE)
    for i in range(3):
        r.part(m, ellipse(bx0 + 130 + i * 116, top + 44, 13, 13, n=14), (255, 255, 255))


def wood_counter(r, m, x0, x1, ytop, ybase, top_col, front, edge):
    r.part(m, rect(x0, ytop, x1, ybase), front, pal.INK, LINE)
    r.part(m, rect(x0 - 18, ytop - 26, x1 + 18, ytop + 10), top_col, pal.INK, LINE)
    r.part(m, rect(x0 - 18, ytop - 26, x1 + 18, ytop - 12), edge)


def bowl(r, m, cx, cy, w, h, fill, inner):
    pts = [(cx - w, cy - h * 0.5)] + bez((cx - w, cy - h * 0.5), (cx - w * 0.8, cy + h * 0.72),
                                        (cx + w * 0.8, cy + h * 0.72), (cx + w, cy - h * 0.5), 16)[1:]
    r.part(m, pts, fill, pal.INK, LINE)
    r.part(m, ellipse(cx, cy - h * 0.5, w, h * 0.32, n=30), inner)


def cake_stand(r, m, cx, ybase, s, plate_col, cake_col, cream):
    r.part(m, rect(cx - s * 0.14, ybase - s * 0.42, cx + s * 0.14, ybase), plate_col, pal.INK, LINE)
    r.part(m, ellipse(cx, ybase, s * 0.52, s * 0.16, n=28), plate_col, pal.INK, LINE)
    r.part(m, rect(cx - s * 0.44, ybase - s * 1.02, cx + s * 0.44, ybase - s * 0.40), cake_col, pal.INK, LINE)
    # cream top + drips
    r.part(m, ellipse(cx, ybase - s * 1.02, s * 0.45, s * 0.17, n=26), cream, pal.INK, LINE)
    for k in (-0.30, 0.0, 0.30):
        r.part(m, ellipse(cx + k * s, ybase - s * 0.98, s * 0.09, s * 0.13, n=14), cream)


def strawberry(r, m, x, y, s, body=(240, 108, 108), leaf=(140, 196, 140)):
    r.part(m, ellipse(x, y, s, s * 1.08, n=20), body, pal.INK, LINE * 0.55)
    for k in (-0.5, 0, 0.5):
        r.part(m, ellipse(x + k * s * 0.5, y - s * 0.95, s * 0.32, s * 0.20, n=12), leaf)


def plate(r, m, cx, cy, s, fill):
    r.part(m, ellipse(cx, cy, s, s * 0.32, n=34), fill, pal.INK, LINE)
    r.part(m, ellipse(cx, cy - s * 0.03, s * 0.76, s * 0.22, n=30), (255, 253, 248))
    r.part(m, ellipse(cx, cy - s * 0.03, s * 0.50, s * 0.14, n=26), fill)


def jar(r, m, x, ybase, s, fill, lid):
    r.part(m, rect(x - s * 0.55, ybase - s * 1.7, x + s * 0.55, ybase), fill, pal.INK, LINE)
    r.part(m, rect(x - s * 0.62, ybase - s * 1.95, x + s * 0.62, ybase - s * 1.66), lid, pal.INK, LINE)


def hanging_pan(r, m, x, y, s, fill):
    r.part(m, capsule([(x, y - s * 1.6), (x, y - s * 0.6)], [3, 3]), pal.INK)
    r.part(m, ellipse(x, y, s, s * 0.78, n=26), fill, pal.INK, LINE)
    r.part(m, rect(x - s * 1.25, y - s * 0.12, x - s * 0.9, y + s * 0.12), fill, pal.INK, LINE)


def paper_boat(r, m, x, y, s, fill, sail):
    hull = [(x - s, y - s * 0.28), (x + s, y - s * 0.28), (x + s * 0.62, y + s * 0.52), (x - s * 0.62, y + s * 0.52)]
    r.part(m, hull, fill, pal.INK, LINE)
    r.part(m, [(x - s * 0.62, y - s * 0.30), (x + s * 0.62, y - s * 0.30), (x + s * 0.3, y - s * 0.72), (x - s * 0.3, y - s * 0.72)],
           sail, pal.INK, LINE)
    r.part(m, [(x, y - s * 0.7), (x, y - s * 1.35), (x + s * 0.5, y - s * 0.7)], sail, pal.INK, LINE)


def stone(r, m, x, y, rx, ry, fill, rot=0.0):
    r.part(m, ellipse(x, y, rx, ry, rot=rot, n=24), fill, pal.INK, LINE * 0.8)


def stream_poly(x0, y0, x1, y1, w0, w1, bend):
    top, bot = [], []
    n = 26
    for i in range(n + 1):
        t = i / n
        cx = x0 + (x1 - x0) * t
        cy = y0 + (y1 - y0) * t + bend * math.sin(math.pi * t)
        w = w0 + (w1 - w0) * t
        top.append((cx, cy - w * 0.5))
        bot.append((cx, cy + w * 0.5))
    return top + bot[::-1]


def tent(r, m, cx, ybase, w, h, fill, shade, flap, glow_a=0):
    body = [(cx - w * 0.5, ybase), (cx, ybase - h), (cx + w * 0.5, ybase)]
    r.part(m, body, fill, pal.INK, LINE * 1.4)
    r.part(m, [(cx - w * 0.5, ybase), (cx - w * 0.16, ybase), (cx, ybase - h * 0.62), (cx - w * 0.06, ybase - h * 0.98)],
           shade)
    # door opening with warm light inside
    door = [(cx - w * 0.17, ybase), (cx, ybase - h * 0.62), (cx + w * 0.18, ybase)]
    r.part(m, door, (255, 236, 196), pal.INK, LINE)
    if glow_a:
        inner = [(cx - w * 0.11, ybase - 6), (cx, ybase - h * 0.54), (cx + w * 0.12, ybase - 6)]
        r.part(m, inner, (255, 214, 148))
        r.soft(m, inner, (255, 226, 170), glow_a)
    # rolled-up flap on one side
    r.part(m, [(cx + w * 0.06, ybase), (cx + w * 0.18, ybase), (cx + w * 0.15, ybase - h * 0.30)],
           shade, pal.INK, LINE * 0.8)
    # pole + pennant
    r.part(m, capsule([(cx, ybase - h), (cx, ybase - h - 46)], [4, 4]), pal.INK)
    r.part(m, [(cx, ybase - h - 46), (cx + 52, ybase - h - 32), (cx, ybase - h - 18)], flap, pal.INK, LINE * 0.8)


def fence(r, m, x0, x1, ybase, h, fill):
    for x in range(int(x0), int(x1), 96):
        r.part(m, rect(x - 12, ybase - h, x + 12, ybase), fill, pal.INK, LINE)
    r.part(m, rect(x0 - 20, ybase - h * 0.82, x1 + 20, ybase - h * 0.66), fill, pal.INK, LINE)
    r.part(m, rect(x0 - 20, ybase - h * 0.38, x1 + 20, ybase - h * 0.22), fill, pal.INK, LINE)


def beam(r, m, x0, y0, x1, y1, w, alpha=40, color=(255, 248, 214)):
    p = [(x0 - w * 0.5, y0), (x0 + w * 0.5, y0), (x1 + w * 0.9, y1), (x1 - w * 0.9, y1)]
    r.soft(m, p, color, alpha)


def rainbow_arc(r, m, cx, cy, rad, width, colors, a0=math.pi, a1=2 * math.pi, alpha=70):
    for i, c in enumerate(colors):
        rr = rad + i * width
        pts = arc_pts(cx, cy, rr + width * 0.5, rr + width * 0.5, a0, a1, 40)
        pts += arc_pts(cx, cy, rr - width * 0.5, rr - width * 0.5, a1, a0, 40)
        r.soft(m, pts, c, alpha)


_GLOW = {}


def glow(r, m, x, y, rad, color=(255, 240, 190), alpha=120):
    """Smooth radial glow (cached sprite) -- no hard polygon edges."""
    key = (color,)
    spr = _GLOW.get(key)
    if spr is None:
        spr = radial_sprite(96, color)
        _GLOW[key] = spr
    r.sprite(m, spr, x, y, scale=rad * 2.0 / 96.0, alpha=alpha / 255.0)


def vignette_wash(r, alpha=10, color=(255, 244, 220)):
    """Very light colour wash that ties the shot together."""
    if alpha <= 0:
        return
    r.soft(IDENT, rect(-200, -200, 2120, 1280), color, alpha)
