"""Render the short: frame-by-frame, then encode with ffmpeg.

Usage:
    python render.py still 3.2            # one still at t=3.2s -> out/stills/
    python render.py frames 0 2250 2      # frames [0,2250) with 2 workers
    python render.py encode               # assemble out/frames -> out/yiyi_bubu_upgrade.mp4
"""

import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image  # noqa: E402

import draw  # noqa: E402
import scenes  # noqa: E402
import script as S  # noqa: E402

SS = 2
FRAME_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "frames")
TIMINGS = None
SHOTS = None


def load_timings(path):
    global TIMINGS
    if os.path.exists(path):
        with open(path) as f:
            TIMINGS = json.load(f)
    return TIMINGS


def frame_image(gframe):
    t = gframe / S.FPS
    img = Image.new("RGBA", (S.W * SS, S.H * SS), (255, 250, 240, 255))
    r = draw.Renderer(img, SS)
    if t >= S.SCENE_DUR * S.N_SCENES:
        # title card
        k = draw.seg(t, S.SCENE_DUR * S.N_SCENES, S.TOTAL)
        scenes.draw_title(r, k)
    else:
        idx = int(t // S.SCENE_DUR)
        u = (t - idx * S.SCENE_DUR) / S.SCENE_DUR
        local = t - idx * S.SCENE_DUR
        SHOTS[idx].draw(r, u, local, gframe, TIMINGS)
        # 24-frame crossfade between shots keeps cuts soft
        if idx + 1 < S.N_SCENES and local > S.SCENE_DUR - 0.35:
            k = draw.ease_in_out(draw.seg(local, S.SCENE_DUR - 0.35, S.SCENE_DUR)) * 0.55
            r.soft(draw.IDENT, draw.rect(-200, -200, 2200, 1300), (255, 246, 230), 255 * k)
            r.flush()
    out = img.reduce(2).convert("RGB")
    return out


def _worker(args):
    g0, g1, tag = args
    os.makedirs(FRAME_DIR, exist_ok=True)
    t0 = time.time()
    for gf in range(g0, g1):
        im = frame_image(gf)
        im.save(os.path.join(FRAME_DIR, "f%05d.png" % gf), compress_level=3)
    return g0, g1, time.time() - t0


def render_frames(f0, f1, workers=2):
    global SHOTS
    SHOTS = scenes.all_shots()
    load_timings(os.path.join(os.path.dirname(FRAME_DIR), "audio", "timings.json"))
    n = f1 - f0
    chunk = max(1, n // workers)
    jobs = []
    for i in range(workers):
        a = f0 + i * chunk
        b = f1 if i == workers - 1 else f0 + (i + 1) * chunk
        jobs.append((a, b, i))
    t0 = time.time()
    with Pool(workers) as pool:
        for g0, g1_, dt in pool.imap_unordered(_worker, jobs):
            print("  rendered %d..%d in %.1fs" % (g0, g1_, dt), flush=True)
    print("frames done in %.1fs" % (time.time() - t0))


def encode(out_path, audio_path):
    ff = _ffmpeg()
    n = int(round(S.TOTAL * S.FPS))
    cmd = [
        ff, "-y", "-framerate", str(S.FPS), "-start_number", "0",
        "-i", os.path.join(FRAME_DIR, "f%05d.png"),
        "-i", audio_path,
        "-frames:v", str(n),
        "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        out_path,
    ]
    print(" ".join(cmd))
    subprocess.run(cmd, check=True)


def _ffmpeg():
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def still(t, outdir):
    global SHOTS
    SHOTS = scenes.all_shots()
    load_timings(os.path.join(os.path.dirname(FRAME_DIR), "audio", "timings.json"))
    os.makedirs(outdir, exist_ok=True)
    gf = int(round(t * S.FPS))
    im = frame_image(gf)
    path = os.path.join(outdir, "still_%06.2f.png" % t)
    im.save(path)
    print(path)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "still":
        still(float(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "out/stills")
    elif cmd == "frames":
        f0, f1 = int(sys.argv[2]), int(sys.argv[3])
        w = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        render_frames(f0, f1, w)
    elif cmd == "encode":
        root = os.path.dirname(FRAME_DIR)
        deliv = os.path.join(os.path.dirname(root), "deliverable")
        os.makedirs(deliv, exist_ok=True)
        encode(os.path.join(deliv, "yiyi_bubu_upgrade_v2.mp4"),
               os.path.join(root, "audio", "mix.wav"))
    else:
        print(__doc__)
