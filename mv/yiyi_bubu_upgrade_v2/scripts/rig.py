"""The two bears, rebuilt as a jointed 2-D rig from the beach reference sheet.

Identity rules baked into this file (do not change casually):
  * 一二   white body, solid deep-brown round ears, pink blush, black dot eyes
          sitting low on the face, small deep-brown bow tie under the chin,
          deep-brown oval feet.  Mouth: w by default, U + tongue when happy.
  * 布布   light-brown body, brown ears with a darker inner disc, yellow blush,
          black dot eyes, NO bow tie, slightly bigger than 一二.
          Mouth: w.
  * No eyebrows, no noses, no eye highlights; eye size never changes
    (only a blink collapses the dot into a ∩ lid).
  * Big head, small body, short thick limbs, very short legs,
    thick deep-brown contour, flat sticker shading only.

Local coordinates: origin on the ground between the feet, y grows downward
(so "up" is negative).  Every limb is solved with 2-bone IK, which is what
lets the arms and legs articulate instead of the whole sprite wobbling.
"""

import math

import palette as pal
from draw import (
    IDENT,
    R,
    S,
    T,
    ap,
    arc_pts,
    bez,
    blob_body,
    capsule,
    ellipse,
    inv,
    mul,
    superellipse,
)

OUT = 6.8  # outline width in design pixels

YIYI = dict(
    name="yiyi",
    head_w=320.0,
    head_h=350.0,
    head_p=2.62,
    head_cy=-520.0,
    eye_r=15.0,
    eye_dx=58.0,
    eye_dy=0.10,
    mouth_w=34.0,
    mouth_dy=0.165,
    ear_r=37.0,
    ear_dx=114.0,
    ear_dy=0.40,
    blush_rx=42.0,
    blush_ry=34.0,
    blush_dx=107.0,
    blush_dy=0.175,
    body_top=-372.0,
    body_bot=-96.0,
    body_w_top=150.0,
    body_w_mid=186.0,
    body_w_bot=204.0,
    body=pal.YI_BODY,
    ear_in=None,
    foot=pal.INK_EAR,
    foot_outline=pal.INK,
    blush=pal.YI_BLUSH,
    bow=True,
    hip_y=-150.0,
    sh_dx=86.0,
    sh_dy=-300.0,
    upper=68.0,
    fore=58.0,
    hand_r=32.0,
    thigh=58.0,
    shin=52.0,
    foot_rx=44.0,
    foot_ry=25.0,
    hip_dx=46.0,
    lingers=False,
)

BUBU = dict(
    name="bubu",
    head_w=344.0,
    head_h=356.0,
    head_p=2.42,
    head_cy=-534.0,
    eye_r=16.0,
    eye_dx=63.0,
    eye_dy=0.10,
    mouth_w=36.0,
    mouth_dy=0.15,
    ear_r=36.0,
    ear_dx=124.0,
    ear_dy=0.36,
    blush_rx=45.0,
    blush_ry=36.0,
    blush_dx=116.0,
    blush_dy=0.185,
    body_top=-404.0,
    body_bot=-94.0,
    body_w_top=160.0,
    body_w_mid=200.0,
    body_w_bot=216.0,
    body=pal.BU_BODY,
    ear_in=pal.BU_EAR,
    foot=pal.BU_BODY,
    foot_outline=pal.INK,
    blush=pal.BU_BLUSH,
    bow=False,
    hip_y=-152.0,
    sh_dx=92.0,
    sh_dy=-304.0,
    upper=70.0,
    fore=60.0,
    hand_r=34.0,
    thigh=60.0,
    shin=54.0,
    foot_rx=47.0,
    foot_ry=26.0,
    hip_dx=50.0,
    lingers=True,
)

def head_cy(st):
    return st["head_cy"]


def defaults(st):
    return dict(
        x=0.0,
        y=0.0,
        scale=1.0,
        flip=1.0,
        root_rot=0.0,
        root_piv=(0.0, -420.0),
        body_rot=0.0,
        squash=(1.0, 1.0),
        head_dx=0.0,
        head_dy=0.0,
        head_rot=0.0,
        head_sq=(1.0, 1.0),
        hands=list(rest_hands(st)),
        feet=list(rest_feet(st)),
        eye_open=(1.0, 1.0),
        eye_style="dot",
        mouth="w",
        mouth_open=0.0,
        ear_l=(0.0, 0.0),
        ear_r=(0.0, 0.0),
        blush_alpha=1.0,
        arm_bend=(1.0, -1.0),
        leg_bend=(-1.0, -1.0),
        shadow=True,
        shadow_scale=1.0,
        extra=None,
    )


def rest_hands(st):
    """Hand targets in torso space when the arms just hang politely."""
    return [
        (-(st["body_w_mid"] * 0.5 + 56.0), -158.0),
        (st["body_w_mid"] * 0.5 + 56.0, -158.0),
    ]


def rest_feet(st):
    return [(-56.0, -st["foot_ry"]), (56.0, -st["foot_ry"])]


def torso_matrix(world, st, p):
    """character-world -> torso space (hips, body, head, arms live here)."""
    hp = (0.0, st["hip_y"])
    w = mul(world, T(p["x"], p["y"]))
    w = mul(w, R(p["root_rot"], *p["root_piv"]))
    w = mul(w, S(p["scale"] * p["flip"], p["scale"]))
    sx, sy = p["squash"]
    return w, mul(w, mul(T(hp[0], hp[1]), mul(R(p["body_rot"]), mul(S(sx, sy), T(-hp[0], -hp[1])))))


def hand_world_to_torso(world, st, p, world_pt):
    _, TT = torso_matrix(world, st, p)
    return ap(inv(TT), world_pt)


def foot_world_to_local(world, st, p, world_pt):
    w, _ = torso_matrix(world, st, p)
    return ap(inv(w), world_pt)


def hand_local(st, p, world):
    """current hand positions in character-local space (useful for prop attach)."""
    w, TT = torso_matrix(world, st, p)
    hands = p["hands"] or rest_hands(st)
    return [ap(TT, h) for h in hands]


def clamp_reach(root, target, maxlen):
    """Never let a joint target run further than the limb can actually go."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = math.hypot(dx, dy)
    if d <= maxlen or d < 1e-6:
        return target
    k = maxlen / d
    return (root[0] + dx * k, root[1] + dy * k)


def ik2(root, target, l1, l2, bend=1.0):
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = math.hypot(dx, dy)
    d = max(abs(l1 - l2) + 1e-3, min(l1 + l2 - 1e-3, d))
    a = math.atan2(dy, dx)
    cb = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(max(-1.0, min(1.0, cb)))
    ang = a + bend * b
    return (root[0] + l1 * math.cos(ang), root[1] + l1 * math.sin(ang))


# ---------------------------------------------------------------- face bits
def draw_eye(r, m, st, cx, cy, open_amt, style, side):
    er = st["eye_r"]
    if style == "happy" or open_amt < 0.45:
        # closed / blinking: a small upward ∩ lid, no lashes, no white
        w = er * 1.15
        h = er * 0.95
        pts = arc_pts(cx, cy + h * 0.42, w, h, math.pi * 1.06, math.pi * 1.94, 12)
        r.part(m, capsule(pts, [er * 0.30] * len(pts)), pal.EYE)
        return
    ry = er * max(0.55, open_amt)
    r.part(m, ellipse(cx, cy, er, ry, n=28), pal.EYE)


def draw_mouth(r, m, st, shape, openness):
    mw = st["mouth_w"]
    mh = mw * 0.52
    thick = 5.6
    ink = pal.INK
    if shape == "w":
        # two little ⌣ humps joined in the middle -- the default bear mouth
        pts = (
            bez((-mw, -mh * 0.12), (-mw * 0.62, mh * 1.02), (-mw * 0.30, mh * 0.92), (-mw * 0.02, mh * 0.02), 7)
            + bez((mw * 0.02, mh * 0.02), (mw * 0.30, mh * 0.92), (mw * 0.62, mh * 1.02), (mw, -mh * 0.12), 7)[1:]
        )
        r.part(m, capsule(pts, [thick] * len(pts)), ink)
    elif shape == "smile":
        pts = arc_pts(0, -mh * 0.25, mw * 0.62, mh * 0.95, math.pi * 0.12, math.pi * 0.88, 12)
        r.part(m, capsule(pts, [thick] * len(pts)), ink)
    elif shape == "flat":
        pts = [(-mw * 0.42, 0.0), (mw * 0.42, 0.0)]
        r.part(m, capsule(pts, [thick * 0.9] * 2), ink)
    elif shape == "u":
        # happy open mouth with the tongue poking out, exactly like the sheet
        tw = mw * 0.52
        th = mh * 1.15
        r.part(m, ellipse(0, mh * 0.52, tw, th, n=22), pal.TONGUE, ink, thick * 0.75)
        r.part(m, capsule([(0, mh * 0.42), (0, mh * 1.0)], [2.0, 2.0]), (198, 100, 96))
        pts = arc_pts(0, mh * 0.10, mw * 0.86, mh * 0.95, math.pi * 1.02, math.pi * 1.98, 14)
        r.part(m, capsule(pts, [thick] * len(pts)), ink)
    elif shape in ("open", "yawn"):
        op = max(0.10, min(1.0, openness))
        rx = mw * (0.42 + 0.16 * op)
        ry = mh * (0.30 + 1.30 * op)
        r.part(m, ellipse(0, mh * 0.24 + ry * 0.10, rx, ry, n=26), (86, 44, 40))
        r.part(m, ellipse(0, mh * 0.24 + ry * 0.62, rx * 0.74, ry * 0.42, n=22), pal.TONGUE)
        r.part(m, ellipse(0, mh * 0.24 + ry * 0.10, rx, ry, n=26), None, ink, thick * 0.8) if False else None
        r.part(m, capsule(arc_pts(0, mh * 0.24 + ry * 0.10, rx, ry, 0, 2 * math.pi, 30), [thick * 0.62] * 31), ink)


def draw_bow(r, m, st):
    """一二 only: small deep-brown bow tie under the chin."""
    y = st["head_h"] * 0.492
    m = mul(m, T(0.0, y))
    w = st["head_w"] * 0.080
    h = st["head_w"] * 0.048
    for sgn in (-1, 1):
        pts = [
            (sgn * w * 0.28, 0.0),
            (sgn * w * 1.02, -h),
            (sgn * w * 1.10, h * 0.55),
            (sgn * w * 0.30, h * 0.85),
        ]
        r.part(m, pts, pal.INK_EAR, pal.INK, OUT * 0.55)
    r.part(m, ellipse(0, 0, w * 0.34, h * 0.72, n=20), pal.INK_EAR, pal.INK, OUT * 0.5)


# ------------------------------------------------------------------- the bear
import puppet

ARM_MAX = 0.10          # the sleeve art is short: only a hint of a swing
CHAR_H = 0.78           # global character height factor for framing
_CACHE = {}


def _puppet(name):
    if name not in _CACHE:
        _CACHE[name] = puppet.load(name)
    return _CACHE[name]


def total_h(st):
    """Full figure height in the rig's own units (feet at y=0)."""
    return -(st["head_cy"] - st["head_h"] * 0.5)


def draw_bear(r, world, st, p, shadow=None):
    """Draw the cut-out puppet.  Same pose dict as the old vector rig, so every
    shot in scenes.py keeps working; only the pixels are new."""
    P = _puppet(st["name"])
    h = total_h(st) * p.get("scale", 1.0) * CHAR_H
    hands = p["hands"] or rest_hands(st)
    rest = rest_hands(st)
    sh = [(-st["sh_dx"], st["sh_dy"]), (st["sh_dx"], st["sh_dy"])]

    arms = []
    for i in (0, 1):
        vx, vy = hands[i][0] - sh[i][0], -(hands[i][1] - sh[i][1])
        rx, ry = rest[i][0] - sh[i][0], -(rest[i][1] - sh[i][1])
        d = math.atan2(vy, vx) - math.atan2(ry, rx)
        d = (d + math.pi) % (2 * math.pi) - math.pi
        arms.append(max(-ARM_MAX, min(ARM_MAX, d)))

    if p["eye_style"] == "happy":
        face = "happy"
    elif p["eye_open"][0] < 0.45:
        face = "closed"
    else:
        face = "open"

    sx, sy = p["squash"][0], p["squash"][1]
    rot = p["root_rot"] + p["body_rot"]
    x, y = p["x"], p["y"]
    # a full turn is played as a card-flip spin (squash through the vertical
    # axis) instead of a somersault: the head is 65% of the figure, so a real
    # 360 degree rotation would bury it under the ground line.
    spin = float(p.get("spin", 0.0))
    if spin:
        # one full turn is played as a hop with a squeeze-through, never as a
        # somersault: a 65%-head figure would put its head under the ground.
        sn = abs(math.sin(spin))
        rot = 0.0          # never somersault: the head is 65% of the figure
        y = y - 0.16 * h * sn

    pose = dict(
        x=x, y=y, h=h,
        rot=rot,
        sx=sx, sy=sy,
        head_rot=p["head_rot"],
        head_dx=p["head_dx"], head_dy=p["head_dy"],
        armL=arms[0], armR=arms[1],
        face=face,
        mouth=min(0.75, max(0.0, p["mouth_open"])),
        shadow=p["shadow"],
        shadow_scale=p["shadow_scale"],
    )
    P.draw(r, world, pose)
