"""Tiny 2-D flat-vector drawing kit on top of Pillow.

Everything is authored in 1920x1080 "design" pixels.  Frames are rendered at
SS x supersampling and reduced back down, which gives clean anti-aliased
edges (the reference art is flat sticker style, so this is all we need).

Shapes are emitted as polygons, transformed by an affine matrix and drawn.
Each "part" is drawn twice: once expanded by the outline width in the ink
colour, then once with the flat fill colour -- that produces the thick
deep-brown contour of the reference sheet.
"""

import math

from PIL import Image

IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)  # a,b,c,d,e,f  ->  x'=ax+cy+e, y'=bx+dy+f


def mul(A, B):
    """A after B."""
    a1, b1, c1, d1, e1, f1 = A
    a2, b2, c2, d2, e2, f2 = B
    return (
        a1 * a2 + c1 * b2,
        b1 * a2 + d1 * b2,
        a1 * c2 + c1 * d2,
        b1 * c2 + d1 * d2,
        a1 * e2 + c1 * f2 + e1,
        b1 * e2 + d1 * f2 + f1,
    )


def T(dx, dy):
    return (1.0, 0.0, 0.0, 1.0, dx, dy)


def R(ang, cx=0.0, cy=0.0):
    c, s = math.cos(ang), math.sin(ang)
    m = (c, s, -s, c, 0.0, 0.0)
    return mul(T(cx, cy), mul(m, T(-cx, -cy)))


def S(sx, sy, cx=0.0, cy=0.0):
    return mul(T(cx, cy), mul((sx, 0.0, 0.0, sy, 0.0, 0.0), T(-cx, -cy)))


def ap(m, p):
    return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])


def inv(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    if abs(det) < 1e-9:
        det = 1e-9
    ia, ib, ic, id_ = d / det, -b / det, -c / det, a / det
    ie = -(ia * e + ic * f)
    iff = -(ib * e + id_ * f)
    return (ia, ib, ic, id_, ie, iff)


# --------------------------------------------------------------------------
# polygon builders (local space)
# --------------------------------------------------------------------------
def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ellipse(cx, cy, rx, ry, rot=0.0, n=48):
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def superellipse(cx, cy, rx, ry, p=3.0, n=72, rot=0.0):
    """Squarish-round blob: the reference heads are rounded squares."""
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        x = rx * math.copysign(abs(ca) ** (2.0 / p), ca)
        y = ry * math.copysign(abs(sa) ** (2.0 / p), sa)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def capsule(pts, radii):
    """Chain of joints -> list of polygons (quads + round caps)."""
    out = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1e-6
        nx, ny = -dy / L, dx / L
        r0, r1 = radii[i], radii[i + 1]
        out.append([
            (x0 + nx * r0, y0 + ny * r0),
            (x1 + nx * r1, y1 + ny * r1),
            (x1 - nx * r1, y1 - ny * r1),
            (x0 - nx * r0, y0 - ny * r0),
        ])
    for p, r in zip(pts, radii):
        out.append(ellipse(p[0], p[1], r, r, n=max(16, int(r * 1.4))))
    return out


def bez(p0, p1, p2, p3, n=16):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0]
        y = u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]
        pts.append((x, y))
    return pts


def arc_pts(cx, cy, rx, ry, a0, a1, n=18):
    return [
        (cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n))
        for i in range(n + 1)
    ]


def blob_body(w_top, w_mid, w_bot, h, n=64):
    """Rounded pear-shaped torso: soft shoulders, slightly wider hips.

    Returns a closed polygon centred on the origin (y in -h/2 .. +h/2).
    """
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        ux = math.copysign(abs(ca) ** (2.0 / 2.35), ca)
        uy = math.copysign(abs(sa) ** (2.0 / 2.35), sa)
        if uy < 0:
            w = w_top + (w_mid - w_top) * math.sin((-uy) * math.pi / 2)
        else:
            w = w_mid + (w_bot - w_mid) * math.sin(uy * math.pi / 2)
        pts.append((ux * w * 0.5, uy * h * 0.5))
    return pts


# --------------------------------------------------------------------------
# outline expansion
# --------------------------------------------------------------------------
def _signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return s * 0.5


def offset_poly(pts, d):
    """Push a closed polygon outward by d (used to fake a centred stroke)."""
    n = len(pts)
    if n < 3 or d == 0:
        return pts
    sign = 1.0 if _signed_area(pts) > 0 else -1.0
    out = []
    for i in range(n):
        px, py = pts[i - 1]
        cx, cy = pts[i]
        nx, ny = pts[(i + 1) % n]
        e0x, e0y = cx - px, cy - py
        e1x, e1y = nx - cx, ny - cy
        l0 = math.hypot(e0x, e0y) or 1e-6
        l1 = math.hypot(e1x, e1y) or 1e-6
        # outward normal for this winding
        ax, ay = sign * e0y / l0, -sign * e0x / l0
        bx, by = sign * e1y / l1, -sign * e1x / l1
        vx, vy = ax + bx, ay + by
        lv = math.hypot(vx, vy) or 1e-6
        # miter length correction
        dot = max(-1.0, min(1.0, (vx / lv) * ax + (vy / lv) * ay))
        scale = 1.0 / max(0.35, dot)
        out.append((cx + vx / lv * d * scale, cy + vy / lv * d * scale))
    return out


# --------------------------------------------------------------------------
# renderer
# --------------------------------------------------------------------------
class Renderer:
    """Draws into an RGBA image at SS x supersampling.

    Soft/translucent shapes (light, water shine, shadows) are accumulated in a
    single overlay layer that is composited once per frame -- cheap enough for
    a 2250-frame render on two cores.
    """

    def __init__(self, img, ss=2):
        from PIL import Image, ImageDraw

        self.img = img
        self.ss = ss
        self.dr = ImageDraw.Draw(img)
        self.ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.ovd = ImageDraw.Draw(self.ov)

    def clear_overlay(self):
        self.ov.paste((0, 0, 0, 0), (0, 0, self.ov.size[0], self.ov.size[1]))

    def flush(self):
        self.img.alpha_composite(self.ov)
        self.clear_overlay()

    def _dev(self, m, pts):
        ss = self.ss
        out = []
        for p in pts:
            x, y = ap(m, p)
            out.append((x * ss, y * ss))
        return out

    def poly(self, m, pts, fill):
        if len(pts) < 3:
            return
        self.dr.polygon(self._dev(m, pts), fill=fill)

    def part(self, m, polys, fill, outline=None, w=0.0):
        if isinstance(polys, list) and polys and isinstance(polys[0], tuple):
            polys = [polys]
        if outline is not None and w > 0:
            for pg in polys:
                self.poly(m, offset_poly(pg, w), outline)
        for pg in polys:
            self.poly(m, pg, fill)

    def shape(self, m, pts, fill, outline=None, w=0.0):
        self.part(m, pts, fill, outline, w)

    def soft(self, m, pts, color, alpha):
        """Translucent fill, accumulated in the overlay layer."""
        if alpha <= 0 or len(pts) < 3:
            return
        a = max(0, min(255, int(alpha)))
        self.ovd.polygon(self._dev(m, pts), fill=(int(color[0]), int(color[1]), int(color[2]), a))

    def line_soft(self, m, pts, color, alpha, width):
        if alpha <= 0 or len(pts) < 2:
            return
        a = max(0, min(255, int(alpha)))
        self.ovd.line(self._dev(m, pts), fill=(int(color[0]), int(color[1]), int(color[2]), a),
                      width=int(width * self.ss), joint="curve")

    def sprite(self, m, sprite, x, y, scale=1.0, alpha=1.0):
        """Composite a pre-rendered RGBA sprite in design space."""
        ss = self.ss
        dx, dy = ap(m, (x, y))
        s = max(1, int(round(sprite.size[0] * scale * ss / sprite.size[0])))
        img = sprite if abs(scale - 1.0) < 1e-3 else sprite.resize(
            (max(1, int(sprite.size[0] * scale)), max(1, int(sprite.size[1] * scale))), Image.BILINEAR)
        if alpha < 1.0:
            a = img.getchannel("A").point(lambda v: int(v * alpha))
            img = img.copy()
            img.putalpha(a)
        self.img.alpha_composite(img, (int(dx * ss - img.size[0] / 2), int(dy * ss - img.size[1] / 2)))


def radial_sprite(size=64, color=(255, 255, 255), hard=0.0):
    """Soft round glow sprite used for particles, bubbles and light dots."""
    from PIL import Image

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    c = size / 2.0
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c) / c
            if d > 1.0:
                continue
            a = 1.0 if d < hard else max(0.0, (1.0 - d) / (1.0 - hard + 1e-6)) ** 1.6
            px[x, y] = (color[0], color[1], color[2], int(255 * a))
    return img


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = max(0.0, min(1.0, x))
    return x ** 3


def back_out(x, s=1.70158):
    x = max(0.0, min(1.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(t, t0, t1):
    """0..1 progress of t inside [t0,t1]."""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))


def window(t, t0, t1, fade=0.3):
    """1 inside the window, smooth ramps at both ends."""
    return ease_in_out(seg(t, t0, t0 + fade)) * (1 - ease_in_out(seg(t, t1 - fade, t1)))
