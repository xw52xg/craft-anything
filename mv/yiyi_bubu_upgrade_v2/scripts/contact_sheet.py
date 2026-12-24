"""Build a keyframe contact sheet: one frame every 2 s (0,2,...,74) + timestamps.

Usage:  python scripts/contact_sheet.py [step] [cols]
Writes: docs/keyframes_contact_sheet.jpg
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(HERE, "out", "frames")
FONT_PATH = "/home/user/craft-anything/.venv/lib/python3.11/site-packages/chineseize_matplotlib/fonts/simhei.ttf"
TOTAL = 75.0

step = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 5

times = []
t = 0.0
while t < TOTAL - 1e-6:
    times.append(round(t, 2))
    t += step

tw, th = 384, 216
pad, cap = 8, 26
rows = (len(times) + cols - 1) // cols
W = cols * tw + pad * (cols + 1)
H = rows * (th + cap) + pad * (rows + 1) + 46
sheet = Image.new("RGB", (W, H), (28, 24, 26))
d = ImageDraw.Draw(sheet)
try:
    f_title = ImageFont.truetype(FONT_PATH, 26)
    f_cap = ImageFont.truetype(FONT_PATH, 18)
except Exception:  # pragma: no cover
    f_title = f_cap = ImageFont.load_default()

d.text((pad, 12), "一二布布升级版 · 关键帧表（每 2 秒一格） 1920×1080 / 30fps / 75.0s",
       font=f_title, fill=(255, 240, 222))

for i, tt in enumerate(times):
    gf = int(round(tt * 30))
    gf = min(gf, int(TOTAL * 30) - 1)
    p = os.path.join(FRAMES, "f%05d.png" % gf)
    r, c = divmod(i, cols)
    x = pad + c * (tw + pad)
    y = 46 + pad + r * (th + cap + pad)
    if os.path.exists(p):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
    else:
        im = Image.new("RGB", (tw, th), (60, 50, 52))
    sheet.paste(im, (x, y))
    mm = int(tt // 60)
    ss = tt - mm * 60
    d.text((x + 2, y + th + 4), "%d:%05.2f  (f%04d)" % (mm, ss, gf), font=f_cap,
           fill=(255, 214, 180))

out = os.path.join(HERE, "docs", "keyframes_contact_sheet.jpg")
sheet.save(out, quality=90, subsampling=1, optimize=True)
print("wrote", out, sheet.size, "%.1f MB" % (os.path.getsize(out) / 1e6))
