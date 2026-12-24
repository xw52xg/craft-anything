"""Sprite puppet: jointed animation built from the untouched cut-out art.

Every visible pixel comes from assets/cutout_*.png.  The rig only moves the
pre-cut layers (head / body / two arms) with rigid transforms plus a very small
squash-stretch, so the head-to-body proportion cannot drift.

Pose dictionary (1080p design pixels, y down, root = centre of the feet):

    x, y        root position (on the ground)
    h           on-screen height of the character
    rot         whole-puppet rotation about the hip (rad, + = clockwise)
    sx, sy      squash / stretch about the root (kept to 0.94..1.06)
    head_rot, head_dx, head_dy   head tilt / offset about the neck
    armL, armR  arm rotation about its shoulder pivot (rad)
    face        'open' | 'happy' | 'closed'
    mouth       mouth opening 0..1
    shadow      contact shadow on/off
"""

import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYERS = os.path.join(HERE, "out", "layers")


class Puppet:
    def __init__(self, key, lm):
        self.key = key
        self.lm = lm
        self.parts = {}
        for name in ("body", "armL", "armR", "head"):
            img = Image.open(os.path.join(LAYERS, "%s_%s.png" % (key, name))).convert("RGBA")
            bb = img.getchannel("A").getbbox()
            self.parts[name] = (img.crop(bb), bb[0], bb[1])
        self.cw, self.ch = lm["size"]
        self.top = lm["bbox"][1]
        self.bottom = lm["bbox"][3]
        self.cx = (lm["bbox"][0] + lm["bbox"][2]) * 0.5
        piv = {k: tuple(v) for k, v in lm["arm_pivots"].items()}
        self.piv = {"armL": piv["L"], "armR": piv["R"]}
        self.neck = (self.cx, lm["neck_y"])
        self.hip = (self.cx, self.bottom - 0.24 * (self.bottom - self.top))
        self._head_cache = {}
        self._tile_cache = {}

    # ------------------------------------------------------------------ face
    def head_image(self, face, mouth):
        key = (face, round(mouth, 2))
        hit = self._head_cache.get(key)
        if hit is not None:
            return hit
        img = self.parts["head"][0].copy()
        ox, oy = self.parts["head"][1], self.parts["head"][2]
        d = ImageDraw.Draw(img)
        ink = tuple(int(v) for v in self.lm["ink_rgb"])
        fill = tuple(int(v) for v in self.lm["fill_rgb"])
        stroke = max(9, int(self.lm["head_h"] * 0.017))
        for e in self.lm["eyes"]:
            cx, cy, r = e["cx"] - ox, e["cy"] - oy, e["r"]
            if face in ("happy", "closed"):
                d.ellipse([cx - r * 1.3, cy - r * 1.3, cx + r * 1.3, cy + r * 1.3], fill=fill)
                ah = r * (1.05 if face == "happy" else 0.5)
                d.arc([cx - r * 1.3, cy - ah * 1.7, cx + r * 1.3, cy + ah * 1.7],
                      200, 340, fill=ink, width=stroke)
        m = self.lm["mouth"]
        if m and mouth > 0.02:
            mcx, mcy, mw = m["cx"] - ox, m["cy"] - oy, m["w"]
            ry = 10 + 40 * mouth
            top = mcy + m["h"] * 0.35
            d.ellipse([mcx - mw * 0.26, top, mcx + mw * 0.26, top + ry], fill=ink)
        self._head_cache[key] = img
        return img

    # ------------------------------------------------------------------ tiles
    def _tile(self, name, img, crop_o, ang, piv, d, k, anchor, origin, ss):
        key = (name, round(ang * 80), round(d[0] * 0.4), round(d[1] * 0.4),
               round(k * 500), round(mouth_key(img)))
        hit = self._tile_cache.get(key)
        if hit is not None:
            return hit
        w, h = img.size
        ca, sa = math.cos(ang), math.sin(ang)
        Rm = np.array([[ca, -sa], [sa, ca]])
        Rn = np.array([[ca, sa], [-sa, ca]])
        # forward: crop px -> buffer px
        def fwd(p):
            q = Rm.dot(np.asarray(p, float) - np.array(piv)) + np.array(piv) + np.array(d)
            return (q - np.array(origin)) * k + np.array(anchor)
        corners = np.array([[0, 0], [w, 0], [0, h], [w, h]], float) + np.array(crop_o)
        buf = np.array([fwd(c) for c in corners])
        X0, Y0 = np.floor(buf.min(axis=0)).astype(int) - 2
        X1, Y1 = np.ceil(buf.max(axis=0)).astype(int) + 2
        A = Rn / k
        b = A.dot(np.array([X0, Y0]) - np.array(anchor)) \
            + Rn.dot(np.array(origin) - np.array(piv) - np.array(d)) + np.array(piv) - np.array(crop_o)
        coeffs = (A[0, 0], A[0, 1], b[0], A[1, 0], A[1, 1], b[1])
        tile = img.transform((int(X1 - X0), int(Y1 - Y0)), Image.AFFINE, coeffs,
                             resample=Image.BILINEAR)
        res = (tile, X0, Y0)
        self._tile_cache[key] = res
        return res

    # ------------------------------------------------------------------ draw
    def render(self, pose, ss=2):
        h = float(pose.get("h", 720.0))
        k = h * ss / (self.bottom - self.top)
        rot = float(pose.get("rot", 0.0))
        sx, sy = float(pose.get("sx", 1.0)), float(pose.get("sy", 1.0))
        span_w = (self.lm["bbox"][2] - self.lm["bbox"][0]) * k
        span_h = (self.bottom - self.top) * k
        # margin so a roll / lie-down can never clip the sprite
        m = int((0.55 if abs(rot) > 0.6 else 0.15) * span_h)
        bw = int(span_w) + 2 * m
        bh = int(span_h) + 2 * m
        anchor = (bw * 0.5, bh - m)
        origin = (self.cx, self.bottom)
        buf = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))

        def place(name, ang, d):
            img, ox, oy = self.parts[name]
            tile, X0, Y0 = self._tile(name, img, (ox, oy), ang, self.piv.get(name, (0, 0)),
                                      d, k, anchor, origin, ss)
            buf.alpha_composite(tile, (X0, Y0))

        bimg = self.parts["body"][0]
        tile, X0, Y0 = self._tile("body", bimg, (self.parts["body"][1], self.parts["body"][2]),
                                  0.0, self.piv.get("body", (0, 0)), (0.0, 0.0), k, anchor, origin, ss)
        buf.alpha_composite(tile, (X0, Y0))
        # arms ride on top of the complete torso, so a swing slides the sleeve
        # over a flat patch instead of opening a hole
        for side in ("armL", "armR"):
            a = float(pose.get(side, 0.0))
            place(side, a, (0.0, -abs(a) * 22.0))
        # head (its own image variant)
        hk = ("head", round(pose.get("head_rot", 0.0) * 80), round(pose.get("head_dx", 0.0) * 0.4),
              round(pose.get("head_dy", 0.0) * 0.4), round(k * 500),
              pose.get("face", "open"), round(pose.get("mouth", 0.0), 2))
        hit = self._tile_cache.get(hk)
        if hit is None:
            himg = self.head_image(pose.get("face", "open"), pose.get("mouth", 0.0))
            tile = self._tile("head", himg, (self.parts["head"][1], self.parts["head"][2]),
                              pose.get("head_rot", 0.0), self.neck,
                              (pose.get("head_dx", 0.0), pose.get("head_dy", 0.0)),
                              k, anchor, origin, ss)
            self._tile_cache[hk] = tile
            hit = tile
        buf.alpha_composite(hit[0], (hit[1], hit[2]))

        if abs(rot) > 1e-4 or abs(sx - 1) > 1e-4 or abs(sy - 1) > 1e-4:
            piv_buf = (bw * 0.5, (bh - m) - (self.bottom - self.hip[1]) * k)
            root_buf = (bw * 0.5, bh - m)
            ca, sa = math.cos(-rot), math.sin(-rot)
            A = np.array([[ca, -sa], [sa, ca]])
            b = np.array(piv_buf) - A.dot(np.array(piv_buf))
            Sq = np.array([[1.0 / sx, 0.0], [0.0, 1.0 / sy]])
            A2 = Sq.dot(A)
            b2 = Sq.dot(b - np.array(root_buf)) + np.array(root_buf)
            coeffs = (A2[0, 0], A2[0, 1], b2[0], A2[1, 0], A2[1, 1], b2[1])
            buf = buf.transform((bw, bh), Image.AFFINE, coeffs, resample=Image.BILINEAR)
        return buf, bw, bh, m

    def shadow(self, r, m, pose):
        import draw as D
        x, y = D.ap(m, (pose["x"], pose["y"]))
        h = pose.get("h", 720.0)
        rx = 0.30 * h * (abs(pose.get("sx", 1.0)) ** 0.5) * pose.get("shadow_scale", 1.0)
        r.soft(m, [(x - rx, y + 4), (x - rx * 0.5, y - 12), (x, y - 16), (x + rx * 0.5, y - 12),
                   (x + rx, y + 4), (x + rx * 0.4, y + 16), (x, y + 18), (x - rx * 0.4, y + 16)],
               (86, 64, 58), 46)

    def draw(self, r, m, pose):
        import draw as D
        buf, bw, bh, mo = self.render(pose, r.ss)
        dx, dy = D.ap(m, (pose["x"], pose["y"]))
        ss = r.ss
        if pose.get("shadow", True):
            self.shadow(r, m, pose)
        r.img.alpha_composite(buf, (int(round(dx * ss - bw * 0.5)), int(round(dy * ss - (bh - mo)))))


def mouth_key(img):
    return 0


def load(key):
    with open(os.path.join(LAYERS, "landmarks.json")) as f:
        lms = json.load(f)
    return Puppet(key, lms[key])
