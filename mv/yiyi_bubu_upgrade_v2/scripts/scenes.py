"""The six shots (12 s each) + the end title card.

Every shot provides:
    bg()      background layers (sky / far / mid / ground) with parallax
    actors()  the two bears, posed from joint targets, plus mid-depth props
    fg()      foreground props + particles
    camera(u) ONE slow move per shot, never more
"""

import math
import os

import anim
import bgkit as bg
import palette as pal
import rig
import script as S
from draw import (
    IDENT,
    R,
    S as SC,
    T,
    ap,
    arc_pts,
    bez,
    capsule,
    clamp,
    ease_in_out,
    ease_out,
    ellipse,
    lerp,
    lerp2,
    mul,
    rect,
    seg,
    superellipse,
    window,
)

W, H = 1920, 1080
YI, BU = rig.YIYI, rig.BUBU
FONT_CANDIDATES = [
    "/home/user/craft-anything/.venv/lib/python3.11/site-packages/chineseize_matplotlib/fonts/simhei.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

GROUND = 900.0  # default foot line


def cam_matrix(cam, depth):
    p = 0.32 + 0.68 * depth
    z = 1.0 + (cam["zoom"] - 1.0) * (0.35 + 0.65 * depth)
    cx = W * 0.5 + cam.get("x", 0.0) * p
    cy = H * 0.5 + cam.get("y", 0.0) * p
    return mul(T(W * 0.5, H * 0.5), mul(SC(z, z), T(-cx, -cy)))


def make_cam(kind, amount, u):
    e = ease_in_out(u)
    if kind == "push_in":
        return dict(zoom=1.0 + amount * e, x=0.0, y=0.0)
    if kind == "pan_right":
        return dict(zoom=1.02, x=-amount * e, y=0.0)
    if kind == "truck_left":
        return dict(zoom=1.02, x=amount * e, y=0.0)
    if kind == "tilt_up":
        return dict(zoom=1.02, x=0.0, y=-amount * e)
    return dict(zoom=1.0, x=0.0, y=0.0)


def mouth_for(timings, who, gframe, default="w"):
    if not timings:
        return default, 0.0
    v = timings["mouth"][who][min(gframe, len(timings["mouth"][who]) - 1)]
    return "open", v


class Shot:
    name = ""
    wash = ((255, 246, 224), 10)

    def __init__(self, spec):
        self.spec = spec
        self.idx = spec["idx"]

    def camera(self, u):
        return make_cam(self.spec["cam"]["kind"], self.spec["cam"]["amount"], u)

    def bg(self, r, cam, u, t):
        pass

    def actors(self, r, cam, u, t, gframe, timings):
        pass

    def fg(self, r, cam, u, t):
        pass

    def draw(self, r, u, t, gframe=0, timings=None):
        cam = self.camera(u)
        self.bg(r, cam, u, t)
        r.flush()
        self.actors(r, cam, u, t, gframe, timings)
        r.flush()
        self.fg(r, cam, u, t)
        r.flush()
        col, a = self.wash
        bg.vignette_wash(r, a, col)
        r.flush()


def bear(r, cam, p, st):
    rig.draw_bear(r, cam_matrix(cam, 0.85), st, p)


def glass_window(r, m, x0, y0, x1, y1, sky, frame, sun=None, sun_rad=52, glow_a=95):
    r.part(m, rect(x0, y0, x1, y1), sky, frame, 10.0)
    if sun:
        bg.glow(r, m, sun[0], sun[1], sun_rad * 3.4, (255, 232, 160), glow_a)
        r.poly(m, ellipse(sun[0], sun[1], sun_rad, sun_rad, n=36), (255, 240, 190))
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    r.poly(m, rect(cx - 8, y0, cx + 8, y1), frame)
    r.poly(m, rect(x0, cy - 8, x1, cy + 8), frame)
    r.part(m, rect(x0 - 30, y1 - 6, x1 + 30, y1 + 26), (240, 208, 172), pal.INK, 5)


# ==========================================================================
# 1. 晨光小屋
# ==========================================================================
class MorningRoom(Shot):
    name = "晨光小屋"
    wash = ((255, 244, 212), 12)

    def curtain_open(self, u):
        return ease_in_out(seg(u, 5.4, 7.2))

    def bg(self, r, cam, u, t):
        mf = cam_matrix(cam, 0.10)
        r.poly(mf, rect(-300, -300, 2200, 846), (255, 240, 220))
        for i in range(8):
            for j in range(3):
                bg.star4(r, mf, 90 + i * 250, 130 + j * 240, 8, (255, 246, 232), 190)

        mm = cam_matrix(cam, 0.42)
        glass_window(r, mm, 1090, 128, 1650, 580, (206, 233, 247), (255, 250, 238),
                     sun=(1530, 232, 52), sun_rad=52)
        bg.cloud(r, mm, 1220, 360, 44, (255, 255, 255), 240)
        bg.cloud(r, mm, 1420, 300, 32, (255, 255, 255), 210)
        # curtain rod
        r.part(mm, capsule([(1052, 104), (1692, 104)], [7, 7]), pal.WOOD_D, pal.INK, 4)
        op = self.curtain_open(u)
        bg.curtain(r, mm, 1150, 112, 660, 104, -1, pal.PEACH, (228, 154, 136), op)
        bg.curtain(r, mm, 1592, 112, 660, 104, 1, pal.PEACH, (228, 154, 136), op)
        # wall picture
        r.part(mm, rect(700, 200, 900, 360), (255, 250, 236), pal.INK, 5)
        r.part(mm, rect(714, 214, 886, 346), (198, 232, 240))
        bg.star4(r, mm, 800, 280, 24, (255, 228, 150))
        # floor + skirting
        mg = cam_matrix(cam, 0.85)
        r.poly(mg, rect(-300, 846, 2200, 850), (214, 160, 116))
        bg.planks(r, mg, 850, 1280, (233, 184, 138), (208, 156, 112), n=10)
        bg.rug(r, mg, 1130, 1046, 300, 54, (255, 222, 204), (255, 240, 226))
        # bed
        bg.bed(r, mg, 100, 720, 852, pal.WOOD, (255, 200, 194), (255, 250, 242), (255, 255, 255))
        # potted plant on the floor at the right
        r.part(mg, capsule([(1844, 1020), (1840, 940)], [5, 5]), pal.LEAF_D)
        for dx, dy, rr in ((-44, -44, 38), (42, -30, 34), (0, -96, 42)):
            r.part(mg, ellipse(1840 + dx, 930 + dy, rr, rr * 0.86, n=26), pal.LEAF, pal.INK, 4.5)
        r.part(mg, [(1790, 1012), (1890, 1012), (1874, 1092), (1806, 1092)], (232, 176, 132), pal.INK, 5)

    def actors(self, r, cam, u, t, gframe, timings):
        # sunlight shafts from the window onto the floor (behind the two)
        ms = cam_matrix(cam, 0.92)
        for i, (x0, w, a) in enumerate(((1150, 120, 22), (1300, 96, 16), (1430, 74, 12))):
            bg.beam(r, ms, x0, 150, x0 + 300 - i * 20, 1010, w, a, (255, 246, 202))

        # ---- 一二 : sits on the bed -> big stretch -> hops down -> waves
        hop_dy, jx, jy, air = anim.jump(t, 2.35, 3.30, h=80.0)
        y_root = 816.0
        if t > 2.30:
            y_root = lerp(816.0, GROUND, ease_out(seg(t, 2.35, 3.40)))
        p = rig.defaults(YI)
        p.update(x=398.0 + 96 * ease_in_out(seg(t, 2.4, 4.2)), y=y_root + hop_dy * 0.5)

        stretch = window(t, 0.25, 2.20, 0.6)
        hands = [(-150.0, -300.0), (150.0, -300.0)]
        up = [(-196.0, -372.0), (196.0, -372.0)]
        p["hands"] = [lerp2(hands[0], up[0], stretch), lerp2(hands[1], up[1], stretch)]
        sit = 1.0 - seg(t, 2.2, 2.7)
        feet = [(-58.0, -25.0), (58.0, -25.0)]
        if sit > 0:
            feet = [lerp2(feet[0], (-78.0, -86.0), sit), lerp2(feet[1], (78.0, -86.0), sit)]
        p["feet"] = feet
        p["squash"] = (p["squash"][0] * (1 - 0.05 * stretch), p["squash"][1] * (1 + 0.07 * stretch))
        if air > 0:
            p["squash"] = (jx, jy)
        land = window(t, 3.30, 3.80, 0.2)
        if land > 0:
            p["squash"] = (p["squash"][0] * (1 + 0.13 * land), p["squash"][1] * (1 - 0.13 * land))
        b = math.sin((t - 3.8) * 7.0) * 0.02 * window(t, 3.8, 6.2, 0.4)
        p["squash"] = (p["squash"][0] + b, p["squash"][1] - b)
        if t > 4.7:
            w = anim.wave(t, 4.7, 6.6, side=1, base=(205.0, -372.0), amp=(26.0, 34.0), cycles=2.3)
            if w:
                p["hands"][1] = w
        p["mouth"] = "u" if t < 4.4 else "open"
        p["mouth_open"] = 0.35
        if t > 0.9:
            style, mv = mouth_for(timings, "yiyi", gframe)
            if t < 4.4:
                p["mouth"], p["mouth_open"] = style, 0.28 + 0.55 * mv
        if 9.4 < t < 10.8:
            p["eye_style"] = "happy"
            p["mouth"] = "u"
            p["mouth_open"] = 0.5
        if air > 0:
            p["eye_style"] = "happy"
        p["head_rot"] += 0.05 * stretch
        anim.apply_idle(p, YI, t, seed=0.4)
        bear(r, cam, p, YI)

        # ---- 布布 : rubs his eyes, walks over, opens the curtains
        bx = lerp(1250.0, 1520.0, ease_in_out(seg(t, 2.6, 4.9)))
        pb = rig.defaults(BU)
        pb.update(x=bx, y=GROUND)
        rub = window(t, 0.5, 2.5, 0.5)
        if rub > 0:
            a = t * 10.0
            rub_h = (86.0 + 20 * math.cos(a), -430.0 + 16 * math.sin(a))
            pb["hands"] = [pb["hands"][0], lerp2(pb["hands"][1], rub_h, rub)]
        wmix = window(t, 2.6, 4.9, 0.35)
        if wmix > 0:
            w = anim.walk(t, rate=1.7, stride=30.0, lift=20.0, arm=18.0, foot_ry=BU["foot_ry"])
            pb["feet"] = [lerp2(f, wf, wmix) for f, wf in zip(pb["feet"], w["feet"])]
            pb["y"] += w["bob"] * wmix
            pb["body_rot"] += 0.05 * wmix
        op = self.curtain_open(u)
        reach = window(t, 5.0, 7.5, 0.6)
        if reach > 0:
            target = (150.0 - 26.0 * op, -600.0 - 30.0 * op)
            pb["hands"][1] = lerp2(pb["hands"][1], target, reach)
            pb["head_rot"] += -0.12 * reach
            pb["body_rot"] += -0.05 * reach
            pb["feet"][1] = lerp2(pb["feet"][1], (64.0, -26.0 - 24.0 * reach), reach)
        pb["mouth"] = "w"
        if t > 5.6:
            style, mv = mouth_for(timings, "bubu", gframe)
            if t < 9.6:
                pb["mouth"], pb["mouth_open"] = style, 0.2 + 0.5 * mv
        if 9.6 < t < 11.4:
            pb["eye_style"] = "happy"
            pb["mouth"] = "w"
        anim.apply_idle(pb, BU, t, seed=1.9, head_bob=3.0)
        bear(r, cam, pb, BU)


    def fg(self, r, cam, u, t):
        m = cam_matrix(cam, 1.0)
        for i in range(20):
            ph = i * 1.71
            x = 1120 + (i * 97 % 560) + 22 * math.sin(t * 0.5 + ph)
            y = 240 + (i * 61 % 600) - (t * 10 + ph * 16) % 600
            s = 1.6 + 1.2 * (0.5 + 0.5 * math.sin(t * 2.2 + ph))
            bg.glow(r, m, x, y, s * 5, (255, 250, 214), 60)
            r.poly(m, ellipse(x, y, s, s, n=10), (255, 253, 236))


# ==========================================================================
# 2. 厨房草莓蛋糕
# ==========================================================================
class Kitchen(Shot):
    name = "厨房草莓蛋糕"
    wash = ((255, 246, 224), 10)
    COUNTER_TOP = 806.0

    def bg(self, r, cam, u, t):
        mf = cam_matrix(cam, 0.10)
        r.poly(mf, rect(-300, -300, 2200, 1200), (255, 246, 232))
        mm = cam_matrix(cam, 0.42)
        # tile band
        for i in range(14):
            for j in range(2):
                r.part(mm, rect(30 + i * 140, 360 + j * 96, 158 + i * 140, 442 + j * 96),
                       (255, 252, 244), (247, 220, 202), 3)
        glass_window(r, mm, 1360, 112, 1810, 462, (206, 233, 247), (255, 250, 238),
                     sun=(1700, 200, 44), sun_rad=44)
        bg.jar(r, mm, 1430, 470, 26, (250, 236, 220), pal.WOOD_D)
        bg.flower_plant(r, mm, 1560, 470, 34, (255, 214, 226), (255, 208, 120))
        # shelf with jars
        r.part(mm, rect(80, 250, 600, 274), pal.WOOD, pal.INK, 5)
        bg.jar(r, mm, 160, 248, 32, (250, 232, 214), pal.WOOD_D)
        bg.jar(r, mm, 264, 248, 28, (236, 246, 236), pal.WOOD_D)
        bg.jar(r, mm, 360, 248, 24, (252, 226, 232), pal.WOOD_D)
        # hanging pans on a rail
        r.part(mm, capsule([(660, 96), (960, 96)], [5, 5]), pal.WOOD_D, pal.INK, 4)
        for (px, pr, col) in ((710, 50, (214, 230, 238)), (860, 38, (244, 214, 202))):
            r.part(mm, capsule([(px, 100), (px, 132)], [3.5, 3.5]), pal.INK)
            r.part(mm, ellipse(px, 132 + pr * 0.9, pr, pr * 0.9, n=26), col, pal.INK, 5)
            r.part(mm, ellipse(px, 132 + pr * 0.9, pr * 0.52, pr * 0.46, n=20), (255, 255, 255))

    def fg_counter(self, r, cam):
        m = cam_matrix(cam, 0.95)
        top = self.COUNTER_TOP
        r.part(m, rect(-200, top, 2120, 1300), (226, 172, 122), pal.INK, 6)
        r.part(m, rect(-200, top - 24, 2120, top + 8), (246, 200, 152), pal.INK, 6)
        # drawers + a hanging towel on the counter face
        for i in range(3):
            x0 = 260 + i * 520
            r.part(m, rect(x0, top + 60, x0 + 380, top + 170), (236, 186, 136), pal.INK, 5)
            r.part(m, capsule([(x0 + 170, top + 112), (x0 + 210, top + 112)], [9, 9]), pal.WOOD_D, pal.INK, 3)
        r.part(m, rect(1460, top + 50, 1600, top + 190), (255, 226, 220), pal.INK, 5)
        r.part(m, rect(1460, top + 150, 1600, top + 196), (255, 244, 240), pal.INK, 4)

    def actors(self, r, cam, u, t, gframe, timings):
        py = 966.0
        # ---------------- 一二 : tiptoe, place the strawberry, hop, laugh
        p = rig.defaults(YI)
        p.update(x=610.0, y=py)
        tiptoe = window(t, 2.3, 5.2, 0.5)
        p["y"] -= 24.0 * tiptoe
        p["feet"] = [(-56.0, -25.0 - 28.0 * tiptoe), (56.0, -25.0 - 28.0 * tiptoe)]
        place = window(t, 3.0, 5.3, 0.7)
        base = list(rig.rest_hands(YI))
        target = (390.0, -560.0 - 24 * tiptoe)
        p["hands"] = [lerp2(base[0], target, place * 0.9),
                      lerp2(base[1], (250.0, -470.0 - 24 * tiptoe), place * 0.7)]
        p["head_rot"] += 0.05 * place
        p["squash"] = (p["squash"][0] * (1 - 0.04 * tiptoe), p["squash"][1] * (1 + 0.05 * tiptoe))
        p["mouth"] = "w"
        if t > 5.7:
            up, jx, jy, air = anim.jump(t, 5.75, 6.3, h=40.0)
            p["y"] += up
            if air > 0:
                p["squash"] = (jx, jy)
                p["eye_style"] = "happy"
            p["mouth"] = "u"
            p["mouth_open"] = 0.5
        if t > 6.6:
            style, mv = mouth_for(timings, "yiyi", gframe)
            if t > 7.9:
                p["mouth"], p["mouth_open"] = style, 0.3 + 0.55 * mv
        if 7.9 < t < 10.6:
            p["eye_style"] = "happy"
            b = math.sin((t - 7.9) * 6.4) * 0.02
            p["squash"] = (p["squash"][0] + b, p["squash"][1] - b)
        anim.apply_idle(p, YI, t, seed=0.9)
        bear(r, cam, p, YI)
        cream = seg(t, 6.4, 6.95)
        if cream > 0:
            self._cream(r, cam, p, YI, cream, side=1)

        # ---------------- 布布 : holds the plate, one spin, then laughs
        pb = rig.defaults(BU)
        pb.update(x=1240.0, y=py)
        spin_ang, spin_sx = anim.spin(t, 3.9, 5.6, turns=1.0)
        pb["spin"] = spin_ang
        pb["squash"] = (pb["squash"][0] * spin_sx, pb["squash"][1])
        pb["y"] -= 14.0 * abs(math.sin(spin_ang))
        hold = window(t, 1.1, 6.5, 0.6)
        hb = list(rig.rest_hands(BU))
        pb["hands"] = [lerp2(hb[0], (-150.0, -300.0), hold), lerp2(hb[1], (150.0, -300.0), hold)]
        pb["head_rot"] += -0.07 * hold
        pb["mouth"] = "w"
        if t > 1.3:
            style, mv = mouth_for(timings, "bubu", gframe)
            if t < 3.9 or t > 5.7:
                pb["mouth"], pb["mouth_open"] = style, 0.2 + 0.5 * mv
        if 7.9 < t < 10.6:
            pb["eye_style"] = "happy"
            pb["mouth"] = "w"
            b = math.sin((t - 7.9) * 6.2 + 1.0) * 0.022
            pb["squash"] = (pb["squash"][0] + b, pb["squash"][1] - b)
        anim.apply_idle(pb, BU, t, seed=2.6, head_bob=3.0)
        bear(r, cam, pb, BU)
        cream_b = seg(t, 6.6, 7.15)
        if cream_b > 0:
            self._cream(r, cam, pb, BU, cream_b, side=0)

        # ---- mid-depth props: cake stand + strawberries
        m = cam_matrix(cam, 0.88)
        top = self.COUNTER_TOP
        bg.bowl(r, m, 420, top - 40, 90, 64, (255, 250, 242), (246, 232, 214))
        for dx, dy in ((-34, -6), (16, -2), (0, -30), (44, -14)):
            bg.strawberry(r, m, 420 + dx, top - 52 + dy, 18)
        bg.cake_stand(r, m, 960, top, 168, (255, 250, 242), pal.PINK_BAKE, (255, 254, 250))
        for i, (dx, dy) in enumerate(((-52, -8), (46, -4), (0, -14))):
            bg.strawberry(r, m, 960 + dx, top - 168 * 1.02 - 8 + dy, 17)
        if t > 4.3:
            k = ease_out(seg(t, 4.3, 4.8))
            bg.strawberry(r, m, 960, top - 168 * 1.02 - 26, 23 * k)
        # plate in 布布's hands
        if hold > 0.05:
            a = anim.hand_world(BU, pb, 0)
            b2 = anim.hand_world(BU, pb, 1)
            mx, my = (a[0] + b2[0]) * 0.5, max(a[1], b2[1]) + 26
            # the cut-out figure is shorter than the old vector rig, so the plate
            # has to come down towards the feet or it covers 布布's chin
            mx = pb["x"] + (mx - pb["x"]) * 0.80
            my = pb["y"] + (my - pb["y"]) * 0.80 + 10
            bg.plate(r, m, mx, my, 122 * hold, (255, 252, 246))
            r.part(m, ellipse(mx, my - 10, 48 * hold, 13 * hold, n=24), (255, 255, 255))

    def _cream(self, r, cam, p, st, k, side=1):
        m = mul(cam_matrix(cam, 0.85), T(p["x"], p["y"]))
        m = mul(m, T(p["head_dx"], p["head_dy"] + st["head_cy"]))
        m = mul(m, R(p["head_rot"]))
        x = side * st["head_w"] * 0.30
        y = st["head_h"] * 0.26
        s = 25 * ease_out(k)
        r.part(m, ellipse(x, y, s, s * 0.82, n=18), (255, 254, 250), pal.INK, 3.2)
        r.part(m, ellipse(x - s * 0.22, y - s * 0.28, s * 0.32, s * 0.24, n=12), (255, 255, 255))

    def fg(self, r, cam, u, t):
        m = cam_matrix(cam, 0.95)
        for i in range(18):
            ph = i * 2.31
            x = 220 + (i * 173 % 1480) + 16 * math.sin(t * 0.8 + ph)
            y = 320 + (i * 97 % 420) + 34 * math.sin(t * 0.6 + ph * 1.3)
            s = 2.0 + 1.4 * (0.5 + 0.5 * math.sin(t * 1.9 + ph))
            bg.star4(r, m, x, y, s * 1.7, (255, 252, 236), 190)
        self.fg_counter(r, cam)


# ==========================================================================
# 3. 花园吹泡泡
# ==========================================================================
class Garden(Shot):
    name = "花园吹泡泡"
    wash = ((255, 248, 224), 12)

    def bg(self, r, cam, u, t):
        mf = cam_matrix(cam, 0.10)
        bg.sky_stack(r, mf, [(196, 232, 246), (212, 238, 246), (228, 244, 236)], y0=-300, y1=800)
        bg.glow(r, mf, 1600, 190, 300, (255, 240, 180), 80)
        r.poly(mf, ellipse(1600, 190, 82, 82, n=40), (255, 242, 184))
        bg.cloud(r, mf, 360, 250, 74, (255, 255, 255), 240)
        bg.cloud(r, mf, 1120, 180, 56, (255, 255, 255), 210)
        bg.cloud(r, mf, 1420, 360, 44, (255, 255, 255), 190)
        m1 = cam_matrix(cam, 0.30)
        bg.hill(r, m1, 400, 800, 1500, 150, (196, 224, 198))
        bg.hill(r, m1, 1180, 812, 1300, 120, (188, 220, 194))
        bg.hill(r, m1, 1640, 826, 1200, 160, (178, 214, 186))
        mg = cam_matrix(cam, 0.72)
        bg.grass_edge(r, mg, 820, 14, (176, 219, 156), phase=1.0)
        # hedge row with flowers
        bg.bush(r, mg, 210, 828, 118, pal.LEAF)
        bg.bush(r, mg, 690, 834, 96, pal.LEAF_D)
        bg.bush(r, mg, 1710, 830, 124, pal.LEAF)
        bg.bush(r, mg, 1350, 838, 86, pal.LEAF_D)
        for i, x in enumerate((150, 330, 560, 790, 1010, 1230, 1460, 1690, 1850)):
            bg.flower_plant(r, mg, x, 842, 26 + (i % 3) * 6,
                            (255, 214, 226) if i % 2 else (255, 236, 186), (255, 208, 120))

    def bubbles(self, t):
        out = []
        for i in range(8):
            ph = i * 1.37
            spd = 40 + (i % 3) * 18
            x = 640 + (i * 151 % 520) + 36 * math.sin(t * 0.7 + ph)
            y = 780 - ((t * spd + i * 94) % 640)
            out.append((x, y, 22 + (i % 4) * 12))
        return out

    def actors(self, r, cam, u, t, gframe, timings):
        # ---------------- 一二 : blows bubbles, chases them, then spins
        p = rig.defaults(YI)
        x = 600.0 + 130 * ease_in_out(seg(t, 3.2, 7.0))
        p.update(x=x, y=940.0)
        runmix = window(t, 3.2, 7.2, 0.35)
        if runmix > 0:
            w = anim.run(t, rate=2.3, stride=40.0, lift=34.0, arm=26.0, foot_ry=YI["foot_ry"])
            p["feet"] = [lerp2(f, wf, runmix) for f, wf in zip(p["feet"], w["feet"])]
            p["y"] += w["bob"] * runmix
            p["body_rot"] += w["lean"] * runmix
            p["hands"] = [lerp2(rig.rest_hands(YI)[0], w["hands"][0], runmix),
                          lerp2(rig.rest_hands(YI)[1], w["hands"][1], runmix)]
        blow = window(t, 0.6, 3.0, 0.5)
        if blow > 0:
            p["hands"] = [lerp2(p["hands"][0], (110.0, -470.0), blow),
                          lerp2(p["hands"][1], (200.0, -420.0), blow * 0.7)]
            p["head_rot"] += 0.06 * blow
            p["mouth"] = "open"
            p["mouth_open"] = 0.4
        if 1.0 < t < 3.2:
            style, mv = mouth_for(timings, "yiyi", gframe)
            p["mouth"], p["mouth_open"] = style, 0.3 + 0.55 * mv
        spin_ang, spin_sx = anim.spin(t, 9.4, 11.2, turns=1.0)
        if spin_ang:
            p["spin"] = spin_ang
            p["squash"] = (p["squash"][0] * spin_sx, p["squash"][1])
            p["hands"] = [(-190.0, -420.0), (190.0, -420.0)]
            p["eye_style"] = "happy"
            p["mouth"] = "u"
            p["mouth_open"] = 0.45
        if 7.4 < t < 9.3:
            p["eye_style"] = "happy"
        anim.apply_idle(p, YI, t, seed=0.2)
        bear(r, cam, p, YI)

        # ---------------- 布布 : crouches, jumps, pats a bubble
        pb = rig.defaults(BU)
        pb.update(x=1240.0, y=940.0)
        wm = window(t, 1.4, 3.6, 0.4)
        if wm > 0:
            w = anim.walk(t, rate=1.6, stride=26.0, lift=18.0, arm=20.0, foot_ry=BU["foot_ry"])
            pb["feet"] = [lerp2(f, wf, wm) for f, wf in zip(pb["feet"], w["feet"])]
            pb["y"] += w["bob"] * wm
        anim.crouch(pb, BU, window(t, 4.5, 5.4, 0.35))
        jdy, jx, jy, air = anim.jump(t, 5.35, 6.3, h=104.0)
        pb["y"] += jdy
        if air > 0:
            pb["squash"] = (jx, jy)
        pat = window(t, 5.2, 6.5, 0.4)
        if pat > 0:
            pb["hands"] = [pb["hands"][0], lerp2(pb["hands"][1], (150.0, -640.0), ease_out(pat))]
            pb["body_rot"] += 0.10 * pat
        pb["mouth"] = "w"
        if t > 1.4:
            style, mv = mouth_for(timings, "bubu", gframe)
            if t < 4.6 or 6.4 < t < 8.2:
                pb["mouth"], pb["mouth_open"] = style, 0.2 + 0.5 * mv
        if 6.1 < t < 9.6:
            pb["eye_style"] = "happy"
            pb["mouth"] = "u"
            pb["mouth_open"] = 0.5
            b = math.sin((t - 6.1) * 6.6) * 0.022
            pb["squash"] = (pb["squash"][0] + b, pb["squash"][1] - b)
        anim.apply_idle(pb, BU, t, seed=2.1, head_bob=3.0)
        bear(r, cam, pb, BU)

    def fg(self, r, cam, u, t):
        m = cam_matrix(cam, 0.95)
        for (x, y, rad) in self.bubbles(t):
            r.soft(m, ellipse(x, y, rad * 1.1, rad * 1.1, n=24), (255, 255, 255), 32)
            r.line_soft(m, arc_pts(x, y, rad, rad, 0.15, 6.1, 30), (255, 255, 255), 170, 2.6)
            r.line_soft(m, arc_pts(x, y, rad * 0.86, rad * 0.86, 3.4, 5.4, 14), (255, 238, 246), 130, 3.0)
            r.soft(m, ellipse(x - rad * 0.34, y - rad * 0.36, rad * 0.26, rad * 0.22, n=14), (255, 255, 255), 220)
        # the bubble 布布 pats, popping into stars
        pop = 6.28
        if t < pop:
            k = clamp((t - 4.6) / 1.7)
            bx, by = 1385.0, lerp(800.0, 500.0, k)
            rad = 42 + 3 * math.sin(t * 5)
            if k > 0:
                r.line_soft(m, arc_pts(bx, by, rad, rad, 0.15, 6.1, 30), (255, 255, 255), 180, 3.2)
                r.soft(m, ellipse(bx, by, rad * 1.1, rad * 1.1, n=24), (255, 255, 255), 26)
        else:
            k = clamp((t - pop) / 0.9)
            for i in range(9):
                a = i * math.pi * 2 / 9 + 0.3
                d = 20 + 120 * ease_out(k)
                sx = 1385 + math.cos(a) * d
                sy = 500 + math.sin(a) * d * 0.9
                s = (15 - 9 * k)
                bg.star4(r, m, sx, sy, s, (255, 246, 196), int(235 * (1 - k)))
        for i in range(8):
            x = -60 + i * 270 + 18 * math.sin(i * 1.7)
            bg.grass_tuft(r, m, x, 1140, 96 + (i % 3) * 22, pal.GRASS_D)
        for i in range(7):
            bg.grass_tuft(r, m, 120 + i * 260, 1010, 44, (150, 194, 138))
        for i in range(4):
            x = 260 + i * 420 + 40 * math.sin(t * 0.9 + i)
            y = 250 + 80 * math.sin(t * 0.7 + i * 2.1)
            bg.star4(r, m, x, y, 6 + 1.6 * math.sin(t * 3 + i), (255, 250, 224), 120)


# ==========================================================================
# 4. 小溪纸船
# ==========================================================================
class Creek(Shot):
    name = "小溪纸船"
    wash = ((238, 250, 242), 14)
    BANK = 660.0

    def bg(self, r, cam, u, t):
        mf = cam_matrix(cam, 0.10)
        bg.sky_stack(r, mf, [(206, 236, 246), (216, 240, 244), (226, 244, 238)], y0=-300, y1=720)
        bg.glow(r, mf, 320, 200, 280, (255, 244, 190), 80)
        r.poly(mf, ellipse(320, 200, 66, 66, n=36), (255, 244, 194))
        bg.cloud(r, mf, 1240, 200, 64, (255, 255, 255), 235)
        bg.cloud(r, mf, 760, 150, 44, (255, 255, 255), 195)
        bg.cloud(r, mf, 1660, 320, 38, (255, 255, 255), 175)
        m1 = cam_matrix(cam, 0.28)
        bg.hill(r, m1, 300, 700, 1300, 170, (198, 226, 200))
        bg.hill(r, m1, 1100, 712, 1400, 200, (186, 218, 190))
        bg.hill(r, m1, 1720, 706, 1100, 150, (176, 212, 184))
        mm = cam_matrix(cam, 0.52)
        bg.tree(r, mm, 170, 760, 150, pal.LEAF, pal.LEAF_D)
        bg.tree(r, mm, 1790, 770, 175, pal.LEAF, pal.LEAF_D)
        bg.tree(r, mm, 1560, 752, 112, (168, 212, 176), pal.LEAF_D)
        bg.bush(r, mm, 1060, 790, 96, pal.LEAF_D)
        # bank (sand) with a grass lip on top
        mg = cam_matrix(cam, 0.80)
        r.poly(mg, rect(-300, 700, 2300, 1010), pal.SANDY)
        r.poly(mg, rect(-300, 800, 2300, 1010), (246, 216, 166))
        bg.grass_edge(r, mg, 704, 14, (176, 219, 156), phase=0.4)
        for i, x in enumerate((120, 380, 700, 1180, 1460, 1820)):
            bg.grass_tuft(r, mg, x, 716, 42, (150, 194, 138))
        for (x, y, rx, ry) in ((470, 900, 54, 24), (760, 940, 40, 18), (1440, 910, 58, 24),
                               (1660, 880, 36, 18), (280, 950, 40, 18), (1240, 960, 34, 16)):
            bg.stone(r, mg, x, y, rx, ry, (208, 202, 216), rot=0.1)
        for x in (150, 240, 1600, 1690):
            pts = bez((x, 830), (x - 12, 790), (x + 16, 762), (x + 4, 728), 8)
            r.part(mg, capsule(pts, [4] * len(pts)), pal.LEAF_D)

    def boat_pos(self, t):
        k = ease_out(seg(t, 3.4, 12.0))
        return lerp(560.0, 1760.0, k), 1012 + 5 * math.sin(t * 2.4)

    def actors(self, r, cam, u, t, gframe, timings):
        crouch_m = window(t, 0.7, 4.8, 0.55)
        # ---------------- 一二 : kneels, pushes the boat off, waves, dodges the splash
        p = rig.defaults(YI)
        p.update(x=600.0, y=922.0)
        anim.crouch(p, YI, crouch_m * 0.95)
        place = window(t, 2.7, 4.2, 0.5)
        if place > 0:
            p["hands"] = [p["hands"][0], lerp2(p["hands"][1], (300.0, -250.0), ease_in_out(place))]
            p["body_rot"] += 0.12 * place
            p["head_rot"] += 0.06 * place
        wave_amt = window(t, 5.0, 7.7, 0.6)
        if wave_amt > 0:
            w = anim.wave(t, 5.0, 8.0, side=1, base=(230.0, -540.0), amp=(50.0, 26.0), cycles=3.0)
            p["hands"] = [p["hands"][0], lerp2(p["hands"][1], w, wave_amt)]
        dodge = window(t, 8.0, 9.2, 0.35)
        if dodge > 0:
            anim.lean(p, -0.16 * dodge)
            p["hands"] = [(-160.0, -400.0), (160.0, -400.0)]
            p["eye_style"] = "happy"
        if 8.3 < t < 12:
            p["eye_style"] = "happy"
            p["mouth"] = "u"
            p["mouth_open"] = 0.55
            b = math.sin((t - 8.3) * 6.8) * 0.022
            p["squash"] = (p["squash"][0] + b, p["squash"][1] - b)
        if 1.2 < t < 8.1:
            style, mv = mouth_for(timings, "yiyi", gframe)
            p["mouth"], p["mouth_open"] = style, 0.3 + 0.55 * mv
        anim.apply_idle(p, YI, t, seed=1.1)
        bear(r, cam, p, YI)

        # ---------------- 布布
        pb = rig.defaults(BU)
        pb.update(x=1000.0, y=922.0)
        anim.crouch(pb, BU, window(t, 1.0, 5.0, 0.55) * 0.95)
        place_b = window(t, 3.1, 4.4, 0.5)
        if place_b > 0:
            pb["hands"] = [lerp2(pb["hands"][0], (-20.0, -250.0), place_b),
                           lerp2(pb["hands"][1], (180.0, -240.0), place_b)]
            pb["body_rot"] += 0.10 * place_b
        wave_b = window(t, 5.2, 7.7, 0.6)
        if wave_b > 0:
            w = anim.wave(t, 5.2, 8.0, side=-1, base=(-240.0, -520.0), amp=(46.0, 24.0), cycles=2.6)
            pb["hands"] = [lerp2(pb["hands"][0], w, wave_b), pb["hands"][1]]
        dodge_b = window(t, 8.1, 9.3, 0.35)
        if dodge_b > 0:
            anim.lean(pb, -0.14 * dodge_b)
            pb["hands"] = [(-165.0, -405.0), (165.0, -405.0)]
            pb["eye_style"] = "happy"
        if 8.4 < t < 12:
            pb["eye_style"] = "happy"
            pb["mouth"] = "u"
            pb["mouth_open"] = 0.5
        if 1.4 < t < 8.2:
            style, mv = mouth_for(timings, "bubu", gframe)
            pb["mouth"], pb["mouth_open"] = style, 0.2 + 0.5 * mv
        anim.apply_idle(pb, BU, t, seed=2.9, head_bob=3.0)
        bear(r, cam, pb, BU)

    def fg(self, r, cam, u, t):
        m = cam_matrix(cam, 0.92)
        # the stream itself, in front of the bank
        top = [(x, 948 + 12 * math.sin(x * 0.006 + 1.2)) for x in range(-300, 2300, 60)]
        r.poly(m, top + [(2300, 1300), (-300, 1300)], pal.WATER)
        r.line_soft(m, top, (255, 255, 255), 130, 4)
        for i in range(5):
            pts = [(x, 990 + i * 40 + 8 * math.sin(x * 0.004 + i * 2 + t * 0.8)) for x in range(-300, 2300, 80)]
            r.line_soft(m, pts, (255, 255, 255), 110 - i * 14, 3.2)
        for i in range(12):
            x = 200 + (i * 173 % 1500) + 20 * math.sin(t * 1.4 + i)
            y = 1010 + (i * 41 % 110)
            s = 3 + 2.0 * math.sin(t * 2.4 + i * 1.7)
            r.soft(m, ellipse(x, y, s * 3.4, s * 1.6, n=12), (255, 255, 255), 140)
        # paper boat drifting away (foreground water)
        if t > 2.9:
            bx, by = self.boat_pos(t)
            mb = mul(m, mul(T(bx, by), R(0.08 * math.sin(t * 2.6))))
            bg.paper_boat(r, mb, 0, 0, 66, (255, 252, 242), (255, 234, 208))
            r.soft(m, ellipse(bx, by + 40, 86, 12, n=20), (255, 255, 255), 90)
        # splash
        sp = window(t, 7.8, 9.6, 0.25)
        if sp > 0:
            for i in range(16):
                a = -math.pi * 0.92 + i * 0.19
                d = 30 + 120 * ease_out(clamp((t - 7.8) / 0.7))
                x = 1180 + math.cos(a) * d
                y = 978 + math.sin(a) * d * 0.8 + 120 * (t - 7.8) ** 2
                s = 9 * (1 - 0.6 * clamp((t - 7.8) / 0.9))
                if s > 0.6:
                    bg.glow(r, m, x, y, s * 3.2, (255, 255, 255), 100)
                    r.poly(m, ellipse(x, y, s, s, n=10), (255, 255, 255))
        for (x, y, rx, ry) in ((110, 1120, 90, 44), (1840, 1130, 104, 50)):
            bg.stone(r, m, x, y, rx, ry, (204, 198, 214))


# ==========================================================================
# 5. 傍晚小山坡
# ==========================================================================
class SunsetHill(Shot):
    name = "傍晚小山坡"
    wash = ((255, 218, 198), 16)

    def ground_y(self, x):
        return 1010.0 - 0.235 * clamp(x, -300, 2200)

    def bg(self, r, cam, u, t):
        mf = cam_matrix(cam, 0.10)
        bg.sky_stack(r, mf, [(255, 228, 190), (255, 210, 188), (247, 192, 202), (228, 188, 216)],
                     y0=-320, y1=860)
        bg.glow(r, mf, 1290, 520, 460, (255, 214, 150), 90)
        r.poly(mf, ellipse(1290, 520, 92, 92, n=40), (255, 226, 160))
        bg.cloud(r, mf, 420, 280, 80, (255, 238, 226), 230)
        bg.cloud(r, mf, 1520, 240, 62, (255, 234, 222), 210)
        bg.cloud(r, mf, 980, 160, 50, (255, 242, 232), 180)
        m1 = cam_matrix(cam, 0.24)
        bg.hill(r, m1, 620, 900, 1800, 300, (210, 184, 204))
        bg.hill(r, m1, 1560, 920, 1500, 250, (200, 176, 200))
        m2 = cam_matrix(cam, 0.46)
        bg.hill(r, m2, 420, 1010, 1700, 240, (168, 192, 178))
        bg.hill(r, m2, 1440, 1030, 1600, 200, (158, 184, 172))
        # the slope
        mg = cam_matrix(cam, 0.80)
        g0, g1 = self.ground_y(-320), self.ground_y(2240)
        slope = [(-320, g0), (2240, g1), (2240, 1300), (-320, 1300)]
        r.poly(mg, slope, (178, 208, 158))
        band = [(x, self.ground_y(x) + 22) for x in range(-320, 2300, 120)]
        r.poly(mg, band + [(2240, 1300), (-320, 1300)], (160, 194, 148))
        for x in (140, 380, 660, 940, 1240, 1520, 1820):
            bg.grass_tuft(r, mg, x, self.ground_y(x) + 6, 44, (146, 184, 138))
        for x in (300, 820, 1380, 1840):
            bg.flower_plant(r, mg, x, self.ground_y(x), 22, (255, 232, 196), (250, 180, 150))

    def actors(self, r, cam, u, t, gframe, timings):
        walk_u = ease_in_out(seg(t, 0.4, 4.6))
        x1 = lerp(430.0, 640.0, walk_u)
        x2 = lerp(820.0, 1030.0, walk_u)
        roll = window(t, 4.9, 7.5, 0.5)
        roll_ang = 2 * math.pi * ease_in_out(seg(t, 5.0, 7.4)) * roll
        lie = ease_in_out(seg(t, 7.8, 9.6))

        p = rig.defaults(YI)
        pb = rig.defaults(BU)
        p.update(x=x1, y=self.ground_y(x1))
        pb.update(x=x2, y=self.ground_y(x2))

        drift = 130 * ease_in_out(seg(t, 5.0, 7.4))
        p["x"] = x1 + drift - 70 * roll
        pb["x"] = x2 + drift + 150 * roll
        if roll > 0:
            p["y"] = self.ground_y(p["x"])
            pb["y"] = self.ground_y(pb["x"])
            p["spin"] = roll_ang
            pb["spin"] = roll_ang * 0.94
            p["root_piv"] = (0.0, -240.0)
            pb["root_piv"] = (0.0, -250.0)
            p["hands"] = [(-110.0, -330.0), (110.0, -330.0)]
            pb["hands"] = [(-115.0, -340.0), (115.0, -340.0)]
            p["eye_style"] = "happy"
            pb["eye_style"] = "happy"
            p["mouth"] = "u"
            pb["mouth"] = "u"
        if lie > 0:
            # lie down on the grass, heads together, looking up at the sunset
            p["x"] = lerp(p["x"], 905.0, lie)
            pb["x"] = lerp(pb["x"], 1035.0, lie)
            p["y"] = lerp(p["y"], self.ground_y(p["x"]) + 62.0, lie)
            pb["y"] = lerp(pb["y"], self.ground_y(pb["x"]) + 58.0, lie)
            p["root_rot"] = lerp(0.0, 1.45, lie)
            pb["root_rot"] = lerp(0.0, -1.45, lie)
            p["root_piv"] = (0.0, -150.0)
            pb["root_piv"] = (0.0, -150.0)
            p["feet"] = [(-28.0, 2.0), (40.0, 2.0)]
            pb["feet"] = [(-40.0, 2.0), (28.0, 2.0)]
            p["hands"] = [(-60.0, -250.0), (40.0, -210.0)]
            pb["hands"] = [(-40.0, -210.0), (60.0, -250.0)]
            p["eye_style"] = "happy"
            pb["eye_style"] = "dot"
            p["mouth"] = "smile"
            pb["mouth"] = "w"
            if lie > 0.75:
                p["shadow"] = False
                pb["shadow"] = False
        wm = window(t, 0.3, 4.6, 0.4) * (1 - roll)
        if wm > 0:
            for pp, st, phase in ((p, YI, 0.0), (pb, BU, 1.9)):
                w = anim.walk(t, rate=1.35, stride=28.0, lift=20.0, arm=14.0, phase=phase,
                              foot_ry=st["foot_ry"])
                pp["feet"] = [lerp2(f, wf, wm) for f, wf in zip(pp["feet"], w["feet"])]
                pp["y"] += w["bob"] * wm
                pp["body_rot"] += 0.05 * wm
        join = window(t, 0.6, 4.7, 0.5) * (1 - roll) * (1 - lie)
        if join > 0:
            mid = ((p["x"] + pb["x"]) * 0.5, min(p["y"], pb["y"]) - 330.0)
            mid = (mid[0], mid[1] + 14 * math.sin(t * 3.2))
            for pp, st, idx in ((p, YI, 1), (pb, BU, 0)):
                cur = pp["hands"][idx]
                target = rig.hand_world_to_torso(IDENT, st, pp, mid)
                hs = list(pp["hands"])
                hs[idx] = lerp2(cur, target, join)
                pp["hands"] = hs
            p["body_rot"] += 0.05 * join
            pb["body_rot"] += -0.05 * join
        if 1.0 < t < 4.4:
            style, mv = mouth_for(timings, "bubu", gframe)
            pb["mouth"], pb["mouth_open"] = style, 0.2 + 0.5 * mv
        if 5.5 < t < 8.2:
            style, mv = mouth_for(timings, "yiyi", gframe)
            p["mouth"], p["mouth_open"] = style, 0.3 + 0.55 * mv
        anim.apply_idle(p, YI, t, seed=0.6, breath_amp=0.03)
        anim.apply_idle(pb, BU, t, seed=2.4, breath_amp=0.03, head_bob=3.0)
        bear(r, cam, p, YI)
        bear(r, cam, pb, BU)

    def fg(self, r, cam, u, t):
        m = cam_matrix(cam, 0.97)
        for i in range(14):
            ph = i * 1.9
            x = 220 + (i * 211 % 1480) + 54 * math.sin(t * 0.5 + ph)
            y = 680 + (i * 137 % 360) + 36 * math.sin(t * 0.8 + ph * 1.4)
            s = 2.6 + 1.6 * (0.5 + 0.5 * math.sin(t * 2.6 + ph))
            bg.glow(r, m, x, y, s * 7, (255, 240, 170), 110)
            r.poly(m, ellipse(x, y, s, s, n=10), (255, 250, 200))
        for i in range(6):
            bg.grass_tuft(r, m, -60 + i * 340, 1200, 98 + (i % 3) * 20, (146, 180, 138))


# ==========================================================================
# 6. 星空帐篷
# ==========================================================================
class StarryTent(Shot):
    name = "星空帐篷"
    wash = ((74, 84, 148), 40)

    def bg(self, r, cam, u, t):
        mf = cam_matrix(cam, 0.10)
        bg.sky_stack(r, mf, [pal.NIGHT, (52, 56, 96), (64, 66, 110), (80, 80, 126)],
                     y0=-320, y1=900)
        for i in range(66):
            x = (i * 233 % 2000) - 40
            y = (i * 137 % 620) + 10
            tw = 0.55 + 0.45 * math.sin(t * (1.2 + (i % 5) * 0.3) + i)
            s = (2.0 + (i % 4) * 1.3) * tw
            bg.star4(r, mf, x, y, s, pal.STAR, int(140 + 100 * tw))
            if i % 9 == 0:
                bg.glow(r, mf, x, y, 26 * tw, (255, 246, 210), 90)
        bg.glow(r, mf, 1450, 200, 300, (255, 244, 200), 70)
        bg.moon(r, mf, 1450, 200, 62, pal.MOON, glow=False)
        k = ((t + 1.4) % 7.5) / 1.2
        if k < 1.0:
            x, y = 280 + 820 * k, 140 + 170 * k
            r.line_soft(mf, [(x - 140, y - 30), (x, y)], (255, 250, 224), int(210 * (1 - k)), 5)
            bg.glow(r, mf, x, y, 40 * (1 - k) + 10, (255, 250, 230), 160)
        m1 = cam_matrix(cam, 0.30)
        bg.hill(r, m1, 480, 990, 1600, 250, (54, 62, 88))
        bg.hill(r, m1, 1500, 1000, 1500, 210, (48, 56, 80))
        mg = cam_matrix(cam, 0.74)
        r.poly(mg, rect(-300, 985, 2240, 1300), (60, 70, 92))
        bg.grass_edge(r, mg, 986, 12, (74, 86, 106), phase=0.9)
        # tent
        bg.tent(r, mg, 1330, 990, 720, 560, pal.TENT, pal.TENT_D, pal.PEACH, glow_a=110)
        # lantern standing between the two of them
        r.part(mg, capsule([(965, 1000), (965, 926)], [4, 4]), pal.INK)
        r.part(mg, rect(927, 886, 1003, 946), (255, 240, 190), pal.INK, 4)
        r.part(mg, capsule([(927, 916), (1003, 916)], [3, 3]), pal.WOOD_D)
        bg.glow(r, mg, 965, 916, 220, (255, 226, 158), 120)

    def actors(self, r, cam, u, t, gframe, timings):
        p = rig.defaults(YI)
        pb = rig.defaults(BU)
        p.update(x=740.0, y=1010.0)
        pb.update(x=1130.0, y=1010.0)
        for pp, st in ((p, YI), (pb, BU)):
            anim.crouch(pp, st, 0.72)
            pp["feet"] = [(-110.0, -50.0), (110.0, -50.0)]

        point = window(t, 0.9, 3.9, 0.6)
        if point > 0:
            pb["hands"] = [pb["hands"][0],
                           lerp2(rig.rest_hands(BU)[1], (240.0, -600.0), ease_out(point))]
            pb["body_rot"] += 0.06 * point
            pb["head_rot"] += -0.12 * point
        lean = window(t, 4.2, 7.6, 0.8)
        if lean > 0:
            anim.lean(p, 0.20 * lean)
            p["x"] += 74 * lean
            p["head_rot"] += 0.14 * lean
            p["hands"] = [(-70.0, -300.0), (130.0, -330.0)]
        yawn = window(t, 6.8, 8.6, 0.35)
        if yawn > 0:
            p["mouth"] = "yawn"
            p["mouth_open"] = 0.5 + 0.5 * math.sin(math.pi * clamp((t - 6.8) / 1.5))
            p["eye_style"] = "happy"
        hug = window(t, 8.7, 10.7, 0.7)
        if hug > 0:
            p["x"] = lerp(p["x"], 985.0, hug)
            pb["x"] = lerp(1260.0, 1222.0, hug)
            p["hands"] = [lerp2(p["hands"][0], (216.0, -306.0), hug),
                          lerp2(p["hands"][1], (150.0, -176.0), hug)]
            pb["hands"] = [lerp2(pb["hands"][0], (-222.0, -312.0), hug),
                           lerp2(pb["hands"][1], (-150.0, -172.0), hug)]
            sq = 1.0 + 0.05 * math.sin(math.pi * hug)
            p["squash"] = (p["squash"][0] * sq, p["squash"][1] * (2 - sq))
            pb["squash"] = (pb["squash"][0] * (2 - sq), pb["squash"][1] * sq)
            p["eye_style"] = "happy"
            pb["eye_style"] = "happy"
            p["head_rot"] += 0.10 * hug
            pb["head_rot"] += -0.08 * hug
        if 1.2 < t < 3.9 and yawn < 0.1:
            style, mv = mouth_for(timings, "yiyi", gframe)
            p["mouth"], p["mouth_open"] = style, 0.3 + 0.5 * mv
        if 5.8 < t < 8.5:
            style, mv = mouth_for(timings, "bubu", gframe)
            pb["mouth"], pb["mouth_open"] = style, 0.2 + 0.5 * mv
        if hug > 0.6:
            p["mouth"] = "u"
            pb["mouth"] = "w"
        anim.apply_idle(p, YI, t, seed=0.8, breath_amp=0.026)
        anim.apply_idle(pb, BU, t, seed=2.2, breath_amp=0.026, head_bob=3.2)
        bear(r, cam, p, YI)
        bear(r, cam, pb, BU)
        fade = seg(t, 11.1, 12.0)
        if fade > 0:
            r.soft(IDENT, rect(-400, -400, 2400, 1500), (255, 245, 230), 255 * ease_in_out(fade) ** 0.9)

    def fg(self, r, cam, u, t):
        m = cam_matrix(cam, 0.95)
        for i in range(12):
            ph = i * 2.1
            x = 200 + (i * 197 % 1500) + 44 * math.sin(t * 0.4 + ph)
            y = 640 + (i * 111 % 300) + 30 * math.sin(t * 0.7 + ph)
            s = 2.6 + 1.6 * (0.5 + 0.5 * math.sin(t * 2.2 + ph))
            bg.glow(r, m, x, y, s * 8, (255, 240, 170), 110)
            r.poly(m, ellipse(x, y, s, s, n=10), (255, 250, 200))
        for i in range(8):
            bg.grass_tuft(r, m, -80 + i * 270, 1210, 92 + (i % 3) * 20, (50, 60, 80))


SHOT_CLASSES = [MorningRoom, Kitchen, Garden, Creek, SunsetHill, StarryTent]


def all_shots():
    return [cls(spec) for cls, spec in zip(SHOT_CLASSES, S.SCENES)]


# ==========================================================================
# title card
# ==========================================================================
def load_font(size):
    from PIL import ImageFont

    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def draw_title(r, k):
    from PIL import ImageDraw

    ss = r.ss
    r.poly(IDENT, rect(-200, -200, 2120, 1280), (255, 247, 232))
    r.soft(IDENT, ellipse(960, 430, 940, 470, n=60), (255, 232, 200), 40)
    r.soft(IDENT, ellipse(960, 430, 700, 330, n=60), (255, 226, 188), 34)
    for i in range(12):
        x = 420 + (i * 137 % 1080)
        y = 250 + (i * 71 % 400)
        bg.star4(r, IDENT, x, y, 9 + (i % 3) * 4, (255, 232, 172), 210)
    r.flush()

    p = rig.defaults(YI)
    p.update(x=700, y=905, scale=0.44, hands=[(-190, -360), (196, -404)])
    p["mouth"] = "u"
    p["mouth_open"] = 0.5
    p["eye_style"] = "happy"
    pb = rig.defaults(BU)
    pb.update(x=1210, y=905, scale=0.47, hands=[(-200, -408), (192, -364)])
    pb["mouth"] = "w"
    pb["eye_style"] = "happy"
    rig.draw_bear(r, IDENT, YI, p)
    rig.draw_bear(r, IDENT, BU, pb)
    r.flush()

    d = ImageDraw.Draw(r.img)
    font = load_font(int(104 * ss))
    font2 = load_font(int(44 * ss))
    font3 = load_font(int(32 * ss))
    title = S.TITLE

    def shadow_text(pos, text, fnt, fill, sh):
        x, y = int(pos[0] * ss), int(pos[1] * ss)
        d.text((x + 5 * ss, y + 6 * ss), text, font=fnt, fill=sh, anchor="mm")
        d.text((x, y), text, font=fnt, fill=fill, anchor="mm")

    shadow_text((960, 286), title["main"], font, (86, 48, 39), (255, 214, 174))
    shadow_text((960, 388), title["sub"], font2, (150, 102, 84), (255, 226, 196))
    d.text((960 * ss, 1030 * ss), title["small"], font=font3, fill=(186, 146, 124), anchor="mm")
    r.flush()
