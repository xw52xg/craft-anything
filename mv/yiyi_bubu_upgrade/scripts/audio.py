"""Audio: Kokoro neural TTS (Chinese) for the two characters + an original
music-box BGM, with the BGM ducked under the dialogue.

Voice design (no real person is cloned, no reference audio is used):
  一二 -> Kokoro `zf_xiaoni` (young, bright female), speed 1.06, bright shelf
  布布 -> Kokoro `zm_yunxi`  (warm, gentle male),      speed 0.97, warm shelf
Both are generated from a 82M-parameter neural model running locally on
onnxruntime, then shaped with a light shelf EQ + a short room reverb so that
they sit in the same warm "picture-book" space.
"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script as S  # noqa: E402

SR = 48000
TTS_SR = 24000


# --------------------------------------------------------------------- utils
def db(x):
    return 20 * np.log10(max(1e-9, x))


def lowpass(x, sr, fc, order=2):
    a = np.exp(-2 * np.pi * fc / sr)
    y = x.copy()
    for _ in range(order):
        out = np.empty_like(y)
        acc = 0.0
        for i in range(len(y)):
            acc = (1 - a) * y[i] + a * acc
            out[i] = acc
        y = out
    return y


def lowpass_fast(x, sr, fc):
    """FFT brickwall-ish lowpass (cheap, fine for 1-D audio beds)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    Hf = 1.0 / (1.0 + (f / fc) ** 4)
    return np.fft.irfft(X * Hf, n=len(x))


def resample(x, sr_in, sr_out):
    if sr_in == sr_out:
        return x
    n_out = int(round(len(x) * sr_out / sr_in))
    t_in = np.arange(len(x)) / sr_in
    t_out = np.arange(n_out) / sr_out
    return np.interp(t_out, t_in, x).astype(np.float32)


def eq_shelf(x, sr, kind):
    lp = lowpass_fast(x, sr, 1400.0)
    hp = x - lp
    if kind == "bright":
        return (x + 0.42 * hp - 0.10 * lp).astype(np.float32)
    if kind == "warm":
        return (x - 0.30 * hp + 0.26 * lp).astype(np.float32)
    return x


def reverb(x, sr, wet=0.20, decay=0.30, preset="room"):
    """Tiny Schroeder reverb: 4 combs + 2 allpass."""
    combs = [0.0297, 0.0371, 0.0411, 0.0437] if preset == "room" else [0.06, 0.071, 0.083, 0.089]
    out = np.zeros(len(x) + sr, dtype=np.float32)
    acc = np.zeros(len(x) + sr, dtype=np.float32)
    for c in combs:
        d = int(c * sr)
        buf = np.zeros(d, dtype=np.float32)
        y = np.zeros(len(x) + sr, dtype=np.float32)
        g = decay
        for i in range(len(x) + sr):
            v = x[i] if i < len(x) else 0.0
            o = buf[i % d]
            buf[i % d] = v + o * g
            y[i] = o
        acc += y
    acc /= len(combs)
    for dly, g in ((0.0050, 0.6), (0.0017, 0.5)):
        d = int(dly * sr)
        buf = np.zeros(d, dtype=np.float32)
        y = np.zeros(len(acc), dtype=np.float32)
        for i in range(len(acc)):
            v = acc[i]
            o = buf[i % d]
            buf[i % d] = v + o * g
            y[i] = o - g * v
        acc = y
    out[: len(acc)] += acc
    return (x * (1 - wet) + out[: len(x)] * wet).astype(np.float32)


def fade(x, sr, a=0.008, b=0.02):
    n = len(x)
    na, nb = int(a * sr), int(b * sr)
    if na:
        x[:na] *= np.linspace(0, 1, na) ** 1.5
    if nb:
        x[-nb:] *= np.linspace(1, 0, nb) ** 1.5
    return x


# ----------------------------------------------------------------------- TTS
def build_tts():
    import kokoro_onnx
    import vrp_kokoro_model
    import vrp_kokoro_voices
    from misaki import zh

    model = os.path.join(os.path.dirname(vrp_kokoro_model.__file__), "kokoro-v1.0.int8.onnx")
    voices = os.path.join(os.path.dirname(vrp_kokoro_voices.__file__), "voices-v1.0.bin")
    k = kokoro_onnx.Kokoro(model, voices)
    g2p = zh.ZHG2P()  # IPA + tone arrows, exactly the phone set Kokoro v1.0 was trained on
    return k, g2p


def synth_lines(outdir):
    os.makedirs(outdir, exist_ok=True)
    k, g2p = build_tts()
    meta = []
    for i, ln in enumerate(S.LINES):
        cfg = S.VOICES[ln["who"]]
        ph, _ = g2p(ln["text"].replace("！", "。").replace("？", "。"))
        audio, sr = k.create(ph, voice=cfg["voice"], speed=cfg["speed"], is_phonemes=True)
        a = np.asarray(audio, dtype=np.float32).reshape(-1)
        if a.size < 200:
            raise RuntimeError("TTS produced nothing for line %d" % i)
        a = a / (np.abs(a).max() + 1e-9) * 0.85
        a = resample(a, sr, SR)
        a = eq_shelf(a, SR, cfg["eq"])
        a = reverb(a, SR, wet=0.14, decay=0.26)
        a = fade(a, SR)
        a = a / (np.abs(a).max() + 1e-9) * 0.92
        path = os.path.join(outdir, "line_%02d_%s.wav" % (i, ln["who"]))
        write_wav(path, a, SR)
        meta.append(dict(idx=i, scene=ln["scene"], who=ln["who"], text=ln["text"],
                         file=os.path.basename(path), dur=len(a) / SR,
                         peak=float(np.abs(a).max()), rms=float(np.sqrt((a ** 2).mean()))))
        print("  line %02d %s %5.2fs  %s" % (i, ln["who"], len(a) / SR, ln["text"]))
    return meta


def write_wav(path, x, sr):
    import wave

    x = np.asarray(x)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def read_wav(path):
    import wave

    with wave.open(path, "rb") as w:
        n = w.getnframes()
        ch = w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768.0
    if ch == 2:
        data = data.reshape(-1, 2)
    return data


# ----------------------------------------------------------------------- BGM
def bell(freq, dur, sr, amp=1.0, bright=1.0):
    n = int(dur * sr)
    t = np.arange(n) / sr
    parts = [(1.0, 1.0, 1.6), (2.0, 0.42 * bright, 0.9), (3.01, 0.18 * bright, 0.55),
             (4.2, 0.10 * bright, 0.35), (5.4, 0.05 * bright, 0.22)]
    y = np.zeros(n, dtype=np.float32)
    for mult, a, dcy in parts:
        y += (a * np.exp(-t / (dcy * 0.55)) * np.sin(2 * np.pi * freq * mult * t)).astype(np.float32)
    att = np.minimum(1.0, t / 0.004)
    return (y * att * amp * 0.35).astype(np.float32)


def note(name):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    p, octv = name[:-1], int(name[-1])
    midi = 12 * (octv + 1) + names[p]
    return 440.0 * 2 ** ((midi - 69) / 12)


def make_bgm(total, sr, seed=7):
    rng = np.random.default_rng(seed)
    n = int(total * sr)
    out = np.zeros(n + sr * 3, dtype=np.float32)
    pad = np.zeros_like(out)

    # Original 3/4 music-box waltz, one variation per scene --------------------
    # chord roots per bar (C major family), 4-bar loop, 18 bars per scene block
    prog = [("C", 0), ("A", 1), ("F", 2), ("G", 3)]
    chord_notes = {
        "C": ["C4", "E4", "G4", "C5"],
        "A": ["A3", "C4", "E4", "A4"],
        "F": ["F3", "A3", "C4", "F4"],
        "G": ["G3", "B3", "D4", "G4"],
    }
    section_tempo = [96, 104, 100, 92, 88, 74]     # bpm per scene
    section_transpose = [0, 2, 5, 0, -3, -5]       # semitone lift per scene
    section_density = [1.0, 1.15, 1.2, 0.95, 0.85, 0.6]

    t = 0.0
    for sc in range(S.N_SCENES):
        bpm = section_tempo[sc]
        beat = 60.0 / bpm
        bar = 3 * beat
        bars = int(np.ceil(S.SCENE_DUR / bar)) + 1
        base = sc * S.SCENE_DUR
        for b in range(bars):
            root, ci = prog[b % 4]
            tr = section_transpose[sc]
            t0 = base + b * bar
            if t0 > base + S.SCENE_DUR + 0.5:
                break
            chord = chord_notes[root]
            # bass on beat 1 (low bell), chord arpeggio on beats 2 & 3
            hits = [(0.0, chord[0], 0.55), (0.0, chord[2], 0.22)]
            hits += [(beat * 1.0, chord[1], 0.40), (beat * 1.5, chord[2], 0.26),
                     (beat * 2.0, chord[3], 0.40), (beat * 2.5, chord[1], 0.24)]
            if rng.random() < 0.55 * section_density[sc]:
                hits.append((beat * (2.75 + 0.1 * rng.random()), chord[2], 0.18))
            for off, nm, amp in hits:
                ht = t0 + off
                if ht >= total:
                    continue
                f = note(nm) * 2 ** (tr / 12)
                y = bell(f, 2.6, sr, amp * (0.9 + 0.2 * rng.random()), bright=1.0)
                i0 = int(ht * sr)
                if i0 + len(y) < len(out):
                    pan = 0.5 + 0.25 * np.sin(b * 1.7 + off)
                    out[i0:i0 + len(y)] += y * (0.6 + 0.8 * (1 - pan))
            # soft pad underneath (very quiet, keeps the picture warm)
            for nm in chord[:3]:
                f = note(nm) / 2 * 2 ** (tr / 12)
                ln = int(bar * sr)
                tt = np.arange(ln) / sr
                envl = np.minimum(1.0, tt / (0.6 * bar)) * np.exp(-tt / (1.1 * bar))
                i0 = int(t0 * sr)
                if i0 + ln < len(out):
                    pad[i0:i0 + ln] += (0.035 * envl * np.sin(2 * np.pi * f * tt)).astype(np.float32)

    music = out[: int(total * sr)]
    pad = pad[: len(music)]
    music = music + pad
    # gentle air + stereo
    music = reverb(music, sr, wet=0.26, decay=0.42, preset="hall")
    music = lowpass_fast(music, sr, 9000)
    left = music
    right = np.concatenate([np.zeros(int(0.011 * sr), dtype=np.float32), music])[: len(music)]
    stereo = np.stack([left, right], axis=1)
    stereo *= 0.9 / (np.abs(stereo).max() + 1e-9)
    return stereo.astype(np.float32)


# --------------------------------------------------------------------- build
def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    print("[audio] synthesising dialogue with Kokoro (Chinese G2P: misaki zh)")
    meta = synth_lines(outdir)

    # ---- place the lines on the master timeline (no overlaps, inside the scene)
    placed = []
    for m in meta:
        scene_start = m["scene"] * S.SCENE_DUR
        cursor = scene_start
        for p in placed:
            if p["scene"] == m["scene"]:
                cursor = max(cursor, p["end"] + 0.45)
        start = scene_start + max(m.get("cue", 0.0), 0.0)
        # find the line's cue from the script, then push it if it would collide
        cue = next(l["start"] for l in S.LINES if l["text"] == m["text"])
        start = max(scene_start + cue, cursor)
        end = start + m["dur"]
        limit = scene_start + S.SCENE_DUR - 0.25
        if end > limit:
            start = max(scene_start + 0.4, start - (end - limit))
            end = start + m["dur"]
        placed.append(dict(m, start=start, end=end))

    total_n = int(S.TOTAL * SR)
    voice = np.zeros((total_n, 2), dtype=np.float32)
    for p in placed:
        a = read_wav(os.path.join(outdir, p["file"]))
        i0 = int(p["start"] * SR)
        seg = a[: max(0, min(len(a), total_n - i0))]
        voice[i0:i0 + len(seg)] += seg

    print("[audio] building original music-box BGM")
    bgm = make_bgm(S.TOTAL, SR)

    # ---- sidechain duck the BGM under the dialogue
    mono = np.abs(voice).mean(axis=1)
    win = int(0.02 * SR)
    kern = np.ones(win, dtype=np.float32) / win
    env = np.convolve(mono, kern, mode="same")
    env = env / (env.max() + 1e-9)
    att, rel = 0.030, 0.30
    smooth = np.zeros_like(env)
    acc = 0.0
    ca = np.exp(-1 / (att * SR))
    cr = np.exp(-1 / (rel * SR))
    for i in range(len(env)):
        c = ca if env[i] > acc else cr
        acc = c * acc + (1 - c) * env[i]
        smooth[i] = acc
    duck = 1.0 - 0.66 * np.clip(smooth * 3.2, 0, 1)
    duck = np.convolve(duck, np.ones(240) / 240, mode="same")
    bgm_ducked = bgm * duck[:, None]

    # ---- final mix
    vpeak = np.abs(voice).max() + 1e-9
    bpeak = np.abs(bgm_ducked).max() + 1e-9
    mixv = voice / vpeak * 0.88
    mixb = bgm_ducked / bpeak * 0.40
    mix = mixv + mixb
    # master: soft knee + normalise
    mix = np.tanh(mix * 1.06) / np.tanh(1.06)
    mix *= 0.94 / (np.abs(mix).max() + 1e-9)
    fi = int(0.8 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None] ** 0.7
    fo = int(2.4 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.3

    write_wav(os.path.join(outdir, "mix.wav"), mix, SR)
    write_wav(os.path.join(outdir, "voice_only.wav"), voice, SR)
    write_wav(os.path.join(outdir, "bgm_only.wav"), bgm_ducked, SR)

    # ---- per-frame mouth envelopes for lip flap
    nframes = int(round(S.TOTAL * S.FPS))
    mouth = {"yiyi": [0.0] * nframes, "bubu": [0.0] * nframes}
    for p in placed:
        i0 = int(p["start"] * SR)
        a = read_wav(os.path.join(outdir, p["file"]))[:, 0]
        f0 = int(round(p["start"] * S.FPS))
        for fi_ in range(int(np.ceil(len(a) / SR * S.FPS)) + 1):
            s0 = int(fi_ / S.FPS * SR)
            s1 = int((fi_ + 1) / S.FPS * SR)
            seg = a[s0:s1]
            r = float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0
            gi = f0 + fi_
            if 0 <= gi < nframes:
                mouth[p["who"]][gi] = max(mouth[p["who"]][gi], r)
    for who in mouth:
        v = np.array(mouth[who], dtype=np.float32)
        v = v / (v.max() + 1e-9)
        v = np.clip((v - 0.05) * 2.6, 0, 1) ** 0.85
        # smooth so the flap reads as animation, not jitter
        k = np.ones(5) / 5
        v = np.convolve(v, k, mode="same")
        mouth[who] = [round(float(x), 4) for x in v]

    timings = dict(
        fps=S.FPS, total=S.TOTAL, sr=SR,
        lines=[dict(idx=p["idx"], scene=p["scene"], who=p["who"], text=p["text"],
                    start=round(p["start"], 3), end=round(p["end"], 3),
                    dur=round(p["dur"], 3)) for p in placed],
        mouth=mouth,
    )
    with open(os.path.join(outdir, "timings.json"), "w") as f:
        json.dump(timings, f, ensure_ascii=False, indent=1)
    print("[audio] wrote mix.wav (%.1fs) + timings.json" % (len(mix) / SR))
    return timings


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "out/audio"
    build(out)
