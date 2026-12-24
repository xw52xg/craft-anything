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
def draw_bear(r, world, st, p, shadow=None):
    """world: matrix placing the character root; p: pose dict."""
    W, TT = torso_matrix(world, st, p)
    hands = p["hands"] or rest_hands(st)
    feet = p["feet"] or rest_feet(st)
    hcy = head_cy(st)

    # ground shadow (world space)
    if p["shadow"]:
        sc = p["shadow_scale"]
        r.soft(mul(world, T(p["x"], p["y"])), ellipse(0, -6, 158 * sc, 30 * sc, n=32),
               (96, 70, 54), 62)

    # ---- head space
    HT = mul(TT, T(p["head_dx"], p["head_dy"] + hcy))
    HT = mul(HT, R(p["head_rot"]))
    HT = mul(HT, S(p["head_sq"][0], p["head_sq"][1]))

    hw, hh = st["head_w"], st["head_h"]

    # ---- limb anchors
    sh_l = (-st["sh_dx"], st["sh_dy"])
    sh_r = (st["sh_dx"], st["sh_dy"])
    hip_l = (-st["hip_dx"], st["hip_y"])
    hip_r = (st["hip_dx"], st["hip_y"])

    def arm(side, shoulder, hand, bend):
        hand = clamp_reach(shoulder, hand, st["upper"] + st["fore"] - 1.0)
        el = ik2(shoulder, hand, st["upper"], st["fore"], bend)
        pts = [shoulder, el, hand]
        rad = [st["hand_r"] * 1.02, st["hand_r"] * 0.95, st["hand_r"]]
        r.part(TT, capsule(pts, rad), st["body"], pal.INK, OUT)

    def leg(side, hip, foot, bend):
        foot = clamp_reach(hip, (foot[0], foot[1] - st["foot_ry"] * 0.2), st["thigh"] + st["shin"] - 1.0)
        foot = (foot[0], foot[1] + st["foot_ry"] * 0.2)
        ankle = (foot[0], foot[1] - st["foot_ry"] * 0.35)
        kn = ik2(hip, ankle, st["thigh"], st["shin"], bend)
        pts = [hip, kn, ankle]
        rad = [st["thigh"] * 0.36, st["shin"] * 0.34, st["foot_rx"] * 0.52]
        r.part(W, capsule(pts, rad), st["body"], pal.INK, OUT)
        # foot
        fp = ellipse(foot[0], foot[1], st["foot_rx"], st["foot_ry"], n=28)
        r.part(W, fp, st["foot"], st["foot_outline"], OUT * 0.9)

    def ear(m, side_x, off):
        ex = st["ear_dx"] * (1 if side_x > 0 else -1) + off[0]
        ey = -hh * 0.5 + st["ear_r"] * 0.35 + off[1]
        rr = st["ear_r"]
        r.part(m, ellipse(ex, ey, rr, rr * 1.02, n=30), pal.INK_EAR, pal.INK, OUT * 0.92)
        if st["ear_in"]:
            r.part(m, ellipse(ex + (rr * 0.16 if side_x < 0 else -rr * 0.16), ey + rr * 0.16, rr * 0.60, rr * 0.60, n=26),
                   st["ear_in"])

    # ---------- draw order: back arm, legs, body, head, front arm
    arm("l", sh_l, hands[0], p["arm_bend"][0])
    leg("l", hip_l, feet[0], p["leg_bend"][0])
    leg("r", hip_r, feet[1], p["leg_bend"][1])

    body = blob_body(st["body_w_top"], st["body_w_mid"], st["body_w_bot"],
                     st["body_bot"] - st["body_top"], n=64)
    bcy = (st["body_top"] + st["body_bot"]) * 0.5
    body = [(x, y + bcy) for (x, y) in body]
    r.part(TT, body, st["body"], pal.INK, OUT)

    # ears behind / over head (reference: they overlap the head silhouette)
    ear(HT, -1, p["ear_l"])
    ear(HT, 1, p["ear_r"])

    head = superellipse(0, 0, hw * 0.5, hh * 0.5, p=st["head_p"], n=80)
    r.part(HT, head, st["body"], pal.INK, OUT)

    # blush
    bx, by = st["blush_dx"], hh * st["blush_dy"]
    ba = p["blush_alpha"]
    for sgn in (-1, 1):
        r.part(HT, ellipse(sgn * bx, by, st["blush_rx"], st["blush_ry"], n=30), st["blush"])
        if ba > 1.01:
            pass

    # eyes
    ex, ey = st["eye_dx"], hh * st["eye_dy"]
    for i, sgn in enumerate((-1, 1)):
        draw_eye(r, HT, st, sgn * ex, ey, p["eye_open"][i], p["eye_style"], sgn)

    # mouth
    MT = mul(HT, T(0, hh * st["mouth_dy"]))
    draw_mouth(r, MT, st, p["mouth"], p["mouth_open"])

    # bow tie (一二 only)
    if st["bow"]:
        draw_bow(r, HT, st)

    # front arm
    arm("r", sh_r, hands[1], p["arm_bend"][1])
