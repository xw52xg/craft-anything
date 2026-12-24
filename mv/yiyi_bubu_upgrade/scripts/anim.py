"""Animation helpers: idle layers, cycles, easing, IK targets.

The point of this module is that every pose is built from *joint targets*
(where each hand and foot is, how far the body leans, how the head tilts)
instead of moving a finished sprite around.  That is what makes the bears
actually articulate.
"""

import math

import rig
from draw import clamp, ease_in_out, ease_out, lerp, lerp2, mul, seg, window, back_out, IDENT, ap


# --------------------------------------------------------------- idle layers
def blink(t, period=3.3, dur=0.17, phase=0.0, amount=1.0):
    """1 = eyes open, 0 = closed.  A quick blink every `period` seconds."""
    x = ((t + phase) % period)
    if x > dur:
        return 1.0
    k = x / dur
    return 1.0 - amount * math.sin(math.pi * k) ** 0.7


def breathe(t, amp=0.022, rate=0.30, phase=0.0):
    s = math.sin(2 * math.pi * rate * t + phase)
    return (1.0 - amp * s * 0.9, 1.0 + amp * s)


def ear_spring(t, phase=0.0, amp=3.2, rate=1.15):
    """Loose ears lagging behind the head bob."""
    return (
        amp * math.sin(2 * math.pi * rate * t + phase - 0.9),
        amp * 0.75 * math.cos(2 * math.pi * rate * t + phase - 1.3),
    )


def apply_idle(p, st, t, seed=0.0, breath_amp=0.022, head_bob=2.6, blink_period=3.3,
               blink_phase=None, rate=0.30):
    sx, sy = breathe(t, breath_amp, rate, seed)
    p["squash"] = (p["squash"][0] * sx, p["squash"][1] * sy)
    p["head_dy"] += head_bob * math.sin(2 * math.pi * rate * t + seed)
    p["head_dx"] += 0.8 * math.sin(2 * math.pi * rate * 0.5 * t + seed * 1.7)
    p["head_rot"] += 0.012 * math.sin(2 * math.pi * rate * 0.5 * t + seed)
    e = ear_spring(t, seed, amp=3.4, rate=rate * 3.0)
    p["ear_l"] = (p["ear_l"][0] + e[0], p["ear_l"][1] + e[1])
    p["ear_r"] = (p["ear_r"][0] + e[0] * 0.9, p["ear_r"][1] + e[1] * 0.9)
    ph = seed * 2.1 if blink_phase is None else blink_phase
    b = blink(t, blink_period, 0.17, ph)
    p["eye_open"] = (p["eye_open"][0] * b, p["eye_open"][1] * b)
    return p


def add_ear_kick(p, dx, dy, side=0):
    if side in (0, 1):
        p["ear_l"] = (p["ear_l"][0] + dx, p["ear_l"][1] + dy)
    if side in (0, 2):
        p["ear_r"] = (p["ear_r"][0] + dx, p["ear_r"][1] + dy)


# ------------------------------------------------------------------- cycles
def walk(t, rate=1.65, stride=42.0, lift=26.0, arm=34.0, phase=0.0, foot_ry=25.0,
         base_feet=None, base_hands=None):
    """Front-facing cartoon walk: alternating foot lifts + opposite arm swing."""
    ph = 2 * math.pi * rate * t + phase
    out = {}
    lx = stride * math.cos(ph)
    rx = stride * math.cos(ph + math.pi)
    ly = -foot_ry - lift * max(0.0, math.sin(ph))
    ry = -foot_ry - lift * max(0.0, math.sin(ph + math.pi))
    out["feet"] = [(lx, ly), (rx, ry)]
    out["hands"] = [
        (-(base_hands or rig.YIYI["body_w_mid"] * 0.5 + 40) + arm * math.cos(ph + math.pi), -168),
        ((base_hands or rig.YIYI["body_w_mid"] * 0.5 + 40) + arm * math.cos(ph), -168),
    ]
    out["bob"] = -6.0 * abs(math.sin(ph))
    out["lean"] = 0.05
    return out


def run(t, rate=2.5, stride=58.0, lift=44.0, arm=52.0, phase=0.0, foot_ry=25.0, base_hands=100.0):
    out = walk(t, rate, stride, lift, arm, phase, foot_ry, base_hands=base_hands)
    out["lean"] = 0.16
    out["bob"] = -10.0 * abs(math.sin(2 * math.pi * rate * t + phase))
    return out


def jump(t, t0, t1, h=140.0, crouch=0.14, land=0.18):
    """Returns (dy, squash_x, squash_y, airborne) for a jump between t0..t1."""
    if t < t0 - 0.25 or t > t1 + land + 0.1:
        return 0.0, 1.0, 1.0, 0.0
    if t < t0:  # anticipation crouch
        k = ease_in_out(seg(t, t0 - 0.25, t0))
        return 0.0, 1.0 + crouch * 0.55 * k, 1.0 - crouch * k, 0.0
    if t <= t1:
        u = seg(t, t0, t1)
        dy = -h * math.sin(math.pi * u) ** 0.85
        # stretch going up, squash at apex, stretch coming down
        sy = 1.0 + 0.16 * math.sin(math.pi * u) * (1 if u < 0.35 or u > 0.75 else 0.4)
        sx = 1.0 - 0.10 * (sy - 1.0)
        return dy, sx, sy, 1.0
    k = ease_out(seg(t, t1, t1 + land))
    return 0.0, 1.0 + 0.14 * (1 - k), 1.0 - 0.16 * (1 - k), 0.0


def spin(t, t0, t1, turns=1.0):
    """Whole-body spin: returns (angle, squash_x) -- the squash sells the turn."""
    if t < t0 or t > t1:
        return 0.0, 1.0
    u = (t - t0) / (t1 - t0)
    ang = 2 * math.pi * turns * ease_in_out(u)
    sx = 1.0 - 0.16 * abs(math.sin(ang))
    return ang, sx


def squash_bounce(t, t0, t1, amp=0.10, freq=2.0):
    if t < t0 or t > t1:
        return 1.0, 1.0
    u = seg(t, t0, t1)
    env = math.sin(math.pi * u) ** 0.8
    s = math.sin(2 * math.pi * freq * u)
    return 1.0 + amp * env * s, 1.0 - amp * env * s


def crouch(p, st, amount):
    """Lower the hips and bend the legs (feet stay planted)."""
    d = 46.0 * amount
    p["y"] += d
    p["squash"] = (p["squash"][0] * (1 + 0.05 * amount), p["squash"][1] * (1 - 0.06 * amount))
    p["feet"] = [(-56.0 - 6 * amount, -st["foot_ry"]), (56.0 + 6 * amount, -st["foot_ry"])]
    return p


def lean(p, rot, head_extra=0.0):
    p["body_rot"] += rot
    p["head_rot"] += -rot * 0.55 + head_extra
    return p


# ------------------------------------------------------------ hand helpers
def hand_world(st, p, idx):
    """Where a hand is in world space, for connecting two characters."""
    W, TT = rig.torso_matrix(IDENT, st, p)
    hands = p["hands"] or rig.rest_hands(st)
    return ap(TT, hands[idx])


def set_hand_world(st, p, idx, world_pt):
    p["hands"] = list(p["hands"] or rig.rest_hands(st))
    p["hands"][idx] = rig.hand_world_to_torso(IDENT, st, p, world_pt)
    return p


def smooth_to(cur, target, k):
    k = clamp(k)
    return lerp2(cur, target, k)


def wave(t, t0, t1, side=1, base=(120.0, -420.0), amp=(46.0, 30.0), cycles=3.0):
    """Waving hand target (torso space) for one arm."""
    if t < t0:
        return None
    u = clamp((t - t0) / (t1 - t0))
    env = math.sin(math.pi * u) ** 0.5
    a = 2 * math.pi * cycles * u
    return (
        base[0] + amp[0] * 0.9 * env * math.sin(a) * (side if side else 1),
        base[1] + amp[1] * env * math.cos(a) * 0.5,
    )


def reach_curve(t, t0, t1, a, b, ease=ease_in_out):
    if t <= t0:
        return a
    if t >= t1:
        return b
    return lerp2(a, b, ease(seg(t, t0, t1)))
