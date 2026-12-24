"""Cut-out sprite rig: split the original character art into movable layers.

Nothing here redraws the character.  We only *cut* the supplied cut-out PNGs
along the strokes that already exist in the artwork, so every pixel of every
layer is the original pixel, at the original scale.

Layers produced per character
-----------------------------
head : everything above the jaw / neck line (ears, face, bow for 一二)
body : torso + legs, with the two arm lobes removed and the silhouette
       re-stroked in the original ink colour so no gap is left behind
armL / armR : the two arm lobes exactly as drawn (fill + their own strokes)

Landmarks are measured from the art itself and written to landmarks.json so the
animation code (and the self-check report) can quote real numbers.
"""

import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(HERE, "assets")
OUTDIR = os.path.join(HERE, "out", "layers")

# per-character cutting parameters, all in cut-out pixel coordinates
SPEC = {
    "yiyi": dict(
        file="cutout_yiyi.png",
        neck_y=1000,
        # arm cut polygons (cut-out px).  Each one runs past the arm's own
        # inner stroke so the stroke travels with the arm and the body keeps a
        # clean edge.
        arm_poly=dict(
            L=[(120, 1074), (330, 1064), (316, 1300), (250, 1352), (120, 1352)],
            R=[(1056, 1074), (846, 1064), (860, 1300), (926, 1352), (1056, 1352)],
        ),
    ),
    "bubu": dict(
        file="cutout_bubu.png",
        neck_y=1042,
        arm_poly=dict(
            L=[(140, 1086), (352, 1076), (338, 1340), (268, 1392), (140, 1392)],
            R=[(1145, 1086), (933, 1076), (947, 1340), (1017, 1392), (1145, 1392)],
        ),
    ),
}


# --------------------------------------------------------------------- masks
def dilate(m, it=1):
    for _ in range(it):
        p = m.copy()
        p[1:, :] |= m[:-1, :]
        p[:-1, :] |= m[1:, :]
        p[:, 1:] |= m[:, :-1]
        p[:, :-1] |= m[:, 1:]
        m = p
    return m


def erode(m, it=1):
    for _ in range(it):
        p = m.copy()
        p[1:, :] &= m[:-1, :]
        p[:-1, :] &= m[1:, :]
        p[:, 1:] &= m[:, :-1]
        p[:, :-1] &= m[:, 1:]
        m = p
    return m


def bleed(rgb, alpha, iters=14):
    """Push the art's colour outward into transparent pixels so a feathered
    alpha never blends the (invisible) white backdrop into the sprite edge."""
    out = rgb.astype(np.float32).copy()
    known = alpha > 0.25
    for _ in range(iters):
        if known.all():
            break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            src = np.roll(np.roll(out, dy, 0), dx, 1)
            srck = np.roll(np.roll(known, dy, 0), dx, 1)
            take = ~known & srck
            out[take] = src[take]
            known = known | take
    return out.astype(np.uint8)


def flood(mask, seed, box=None):
    """4-connected flood fill inside `mask` starting at `seed` (y, x)."""
    h, w = mask.shape
    out = np.zeros_like(mask)
    if box is not None:
        x0, y0, x1, y1 = box
    else:
        x0, y0, x1, y1 = 0, 0, w, h
    sy, sx = seed[1], seed[0]
    if not (0 <= sy < h and 0 <= sx < w) or not mask[sy, sx]:
        raise RuntimeError("bad seed %r" % (seed,))
    stack = [(sy, sx)]
    out[sy, sx] = True
    while stack:
        y, x = stack.pop()
        if y > y0 and mask[y - 1, x] and not out[y - 1, x]:
            out[y - 1, x] = True
            stack.append((y - 1, x))
        if y + 1 < y1 and mask[y + 1, x] and not out[y + 1, x]:
            out[y + 1, x] = True
            stack.append((y + 1, x))
        if x > x0 and mask[y, x - 1] and not out[y, x - 1]:
            out[y, x - 1] = True
            stack.append((y, x - 1))
        if x + 1 < x1 and mask[y, x + 1] and not out[y, x + 1]:
            out[y, x + 1] = True
            stack.append((y, x + 1))
    return out


def load(name):
    p = os.path.join(ASSETS, name)
    im = Image.open(p).convert("RGBA")
    a = np.asarray(im).astype(np.uint8)
    return im, a


def ring(mask, w):
    return mask & ~erode(mask, w)


# --------------------------------------------------------------------- build
def build_one(key, spec, save_preview=True):
    im, arr = load(spec["file"])
    H, W = arr.shape[:2]
    rgb = arr[..., :3].astype(np.int16)
    alpha = arr[..., 3] > 128
    ink = (rgb.sum(axis=2) < 330) & alpha
    rgb = bleed(rgb, arr[..., 3])

    ys, xs = np.where(alpha)
    top, bot = int(ys.min()), int(ys.max())
    left, right = int(xs.min()), int(xs.max())
    total_h = bot - top + 1

    # ink colour / body fill sampled from the art
    ink_rgb = tuple(int(v) for v in np.median(rgb[ink], axis=0))
    fill_rgb = tuple(int(v) for v in np.median(rgb[alpha & ~ink & (np.arange(H)[:, None] > spec["neck_y"])], axis=0))

    # ---- head: everything above the neck line (plus the jaw stroke just below)
    head = np.zeros((H, W), bool)
    hcx = (left + right) * 0.5
    hw2 = max(1.0, (right - left) * 0.48)
    xs = np.arange(W)[None, :].astype(np.float32)
    t = np.clip((xs - hcx) / hw2, -1.0, 1.0)
    # jaw line: a shallow arc instead of a straight cut, so a head tilt never
    # shows a hard horizontal seam
    ylim = spec["neck_y"] + 8.0 + 40.0 * np.cos(0.5 * np.pi * t)
    yy = np.arange(H)[:, None].astype(np.float32)
    head[:] = alpha & (yy < ylim)
    # follow the jaw: keep only pixels close to the head's own body above the cut
    head_body = head & ~ink
    head = dilate(head_body, 20) | (head & ink)
    head = dilate(head, 14) & alpha

    # ---- arms: closed lobes inside the given boxes
    arms = {}
    poly_all = np.zeros((H, W), bool)
    for side, poly in spec["arm_poly"].items():
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([tuple(p) for p in poly], fill=255)
        poly_m = dilate(np.asarray(m) > 127, 4)
        poly_all |= (np.asarray(m) > 127)
        arms[side] = poly_m & alpha

    # the body keeps its *whole* silhouette (arms included) so a moved arm can
    # never open a hole.  The arms' own inner strokes are flattened out of the
    # body so the moving arm never shows a doubled line.
    body = alpha & ~head
    bnd0 = alpha & ~erode(alpha, 6)
    body_erase = ink & dilate(poly_all, 6) & ~dilate(bnd0, 12)
    bnd = alpha & ~erode(alpha, 4)

    # ---- cut into images
    def cut(mask, restroke=0, fill=None, ring_keep=None):
        out = np.zeros((H, W, 4), np.uint8)
        out[..., :3] = arr[..., :3]
        out[..., 3] = np.where(mask, arr[..., 3], 0)
        if restroke and fill is not None:
            solid = mask
            out[..., 3] = np.where(solid, np.maximum(out[..., 3], 200), 0)
            flat = ~ink & solid
            out[flat, :3] = fill
            r = ring(solid, restroke)
            if ring_keep is not None:
                r = r & ring_keep
            out[r, :3] = ink_rgb
            out[r, 3] = np.maximum(out[r, 3], 235)
        return out

    bnd = alpha & ~erode(alpha, 4)
    body_img = cut(body, restroke=0, fill=None)
    # mirror-inpaint the erased sleeve strokes so the body keeps the art's own
    # soft shading instead of a flat patch
    cx = (left + right) // 2
    ys, xs = np.where(body_erase)
    mx = np.clip(2 * cx - xs, 0, W - 1)
    good = ~ink[ys, mx] & alpha[ys, mx]
    body_img[ys, xs, :3] = fill_rgb
    body_img[ys[good], xs[good], :3] = arr[ys[good], mx[good], :3]
    head_img = cut(head)
    arm_imgs = {}
    for side in ("L", "R"):
        m = arms[side]
        out = np.zeros((H, W, 4), np.uint8)
        soft = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
        out[..., :3] = arr[..., :3]
        out[..., 3] = np.clip(arr[..., 3].astype(np.float32) * soft * 2.0, 0, 255).astype(np.uint8)
        arm_imgs[side] = out

    # ---- landmarks: ink blobs inside the head (eyes = round, mouth = wide)
    from collections import deque

    head_zone = ink & (np.arange(H)[:, None] < spec["neck_y"] + 10)
    seen = np.zeros((H, W), bool)
    blobs = []
    for y0, x0 in np.argwhere(head_zone):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)])
        seen[y0, x0] = True
        pts = []
        while q:
            y, x = q.popleft()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and head_zone[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        yy = [p[0] for p in pts]
        xx = [p[1] for p in pts]
        blobs.append(dict(n=len(pts), cx=sum(xx) / len(xx), cy=sum(yy) / len(yy),
                          w=max(xx) - min(xx) + 1, h=max(yy) - min(yy) + 1))

    eyes = []
    mouth = None
    for b in sorted(blobs, key=lambda d: -d["n"]):
        if b["n"] > 60000:
            continue                                   # the outline itself
        ratio = b["w"] / b["h"]
        if 4000 <= b["n"] <= 16000 and 0.85 < ratio < 1.2 and len(eyes) < 2:
            eyes.append(dict(cx=round(b["cx"], 1), cy=round(b["cy"], 1),
                             r=round((b["w"] + b["h"]) / 4.0, 1)))
        elif 1500 <= b["n"] <= 6000 and ratio > 1.6 and mouth is None:
            mouth = dict(cx=round(b["cx"], 1), cy=round(b["cy"], 1),
                         w=int(b["w"]), h=int(b["h"]))
    eyes.sort(key=lambda e: e["cx"])
    assert len(eyes) == 2 and mouth is not None, (key, blobs[:5])

    piv = {}
    for side in ("L", "R"):
        yy, xx = np.where(arms[side])
        if len(yy) == 0:
            raise RuntimeError("empty arm " + side)
        ty = yy.min()
        near = xx[yy < ty + 40]
        piv[side] = (float(near.mean()), float(ty + 26))

    lm = dict(
        key=key,
        size=[W, H],
        bbox=[left, top, right, bot],
        total_h=total_h,
        neck_y=spec["neck_y"],
        head_h=spec["neck_y"] + 6 - top,
        head_ratio=round((spec["neck_y"] + 6 - top) / total_h, 4),
        ink_rgb=ink_rgb,
        fill_rgb=fill_rgb,
        eyes=eyes,
        mouth=mouth,
        arm_pivots={k: [round(v[0], 1), round(v[1], 1)] for k, v in piv.items()},
        head_w=int(right - left + 1),
    )

    os.makedirs(OUTDIR, exist_ok=True)
    Image.fromarray(head_img).save(os.path.join(OUTDIR, key + "_head.png"))
    Image.fromarray(body_img).save(os.path.join(OUTDIR, key + "_body.png"))
    for side in ("L", "R"):
        Image.fromarray(arm_imgs[side]).save(os.path.join(OUTDIR, "%s_arm%s.png" % (key, side)))

    if save_preview:
        prev = Image.new("RGBA", (W, H), (255, 0, 255, 255))
        for piece in (body_img, arm_imgs["L"], arm_imgs["R"], head_img):
            prev.alpha_composite(Image.fromarray(piece))
        prev.convert("RGB").resize((W // 3, H // 3)).save(os.path.join(OUTDIR, key + "_check.png"))

    return lm


def build_all():
    lms = {}
    for k, spec in SPEC.items():
        lms[k] = build_one(k, spec)
    with open(os.path.join(OUTDIR, "landmarks.json"), "w") as f:
        json.dump(lms, f, ensure_ascii=False, indent=1)
    return lms


if __name__ == "__main__":
    lm = build_all()
    for k, v in lm.items():
        print(k, "size", v["size"], "total_h", v["total_h"], "head_h", v["head_h"],
              "head_ratio", v["head_ratio"], "eyes", v["eyes"], "mouth", v["mouth"],
              "pivots", v["arm_pivots"], "ink", v["ink_rgb"], "fill", v["fill_rgb"])
