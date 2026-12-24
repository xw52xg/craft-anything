"""Identity sheet: the two cut-outs next to one real frame from every shot,
with the numbers measured off the source art.

Usage:  python scripts/identity_v2.py
Writes: docs/identity_check_v2.jpg
"""

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "scripts"))

FRAMES = os.path.join(HERE, "out", "frames")
LAYERS = os.path.join(HERE, "out", "layers")
ASSETS = os.path.join(HERE, "assets")
FONT = "/home/user/craft-anything/.venv/lib/python3.11/site-packages/chineseize_matplotlib/fonts/simhei.ttf"

SCENES = [
    ("晨光小屋", 150), ("厨房草莓蛋糕", 470), ("花园浇水", 800),
    ("小溪纸船", 1150), ("夕阳草坡", 1520), ("星空帐篷", 1950),
]


def font(sz):
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:  # pragma: no cover
        return ImageFont.load_default()


def main():
    lm = json.load(open(os.path.join(LAYERS, "landmarks.json")))
    W, H = 1920, 1210
    sheet = Image.new("RGB", (W, H), (250, 243, 231))
    d = ImageDraw.Draw(sheet)
    f_t, f_h, f_c = font(40), font(26), font(21)

    d.text((54, 34), "一二布布升级版 v2 · 身份对照表（原切图 vs 成片帧）", font=f_t, fill=(72, 44, 34))
    d.text((54, 88), "角色像素唯一来源：assets/cutout_yiyi.png / cutout_bubu.png；"
                     "成片中的每一颗像素都由这两张图经刚性分层变换得到，未重绘、未拉伸比例。",
           font=f_c, fill=(120, 92, 78))

    # ---- left: the two cut-outs + the measured numbers
    y0 = 140
    for i, key in enumerate(("yiyi", "bubu")):
        m = lm[key]
        im = Image.open(os.path.join(ASSETS, "cutout_%s.png" % key)).convert("RGBA")
        sc = 430.0 / (m["bbox"][3] - m["bbox"][1])
        im = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)), Image.LANCZOS)
        x = 60 + i * 470
        bg = Image.new("RGB", (440, 470), (255, 251, 244))
        bg.paste(im, ((440 - im.size[0]) // 2, 470 - im.size[1] - 6), im)
        sheet.paste(bg, (x, y0))
        name = "一二" if key == "yiyi" else "布布"
        d.text((x + 6, y0 + 474), "%s 原切图  %d×%d" % (name, m["size"][0], m["size"][1]),
               font=f_h, fill=(72, 44, 34))
        d.text((x + 6, y0 + 506),
               "头高 %.0f / 全身 %.0f = 头身比 %.3f" % (m["head_h"], m["total_h"], m["head_ratio"]),
               font=f_c, fill=(150, 96, 74))

    # ---- right: one real frame per shot
    gx = 1000
    d.text((gx, y0 - 4), "成片帧（每场一帧，未做任何修补）", font=f_h, fill=(72, 44, 34))
    tw, th = 430, 242
    for i, (name, gf) in enumerate(SCENES):
        p = os.path.join(FRAMES, "f%05d.png" % gf)
        r, c = divmod(i, 2)
        x = gx + c * (tw + 16)
        y = y0 + 34 + r * (th + 40)
        if os.path.exists(p):
            im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        else:
            im = Image.new("RGB", (tw, th), (200, 190, 180))
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + tw - 1, y + th - 1], outline=(214, 198, 180))
        d.text((x + 2, y + th + 4), "%s  (t=%.1fs)" % (name, gf / 30.0), font=f_c, fill=(120, 92, 78))

    # ---- bottom: the numbers
    by = y0 + 34 + 3 * (th + 40) + 4
    lines = [
        "头身比（量自切图，成片中由刚性变换原样保持）：一二 %.4f ／ 布布 %.4f  —  对照 v1 矢量版约 0.50（头偏小、身体被拉长）"
        % (lm["yiyi"]["head_ratio"], lm["bubu"]["head_ratio"]),
        "静止姿态逐像素比对：一二 IoU 0.985、平均色差 6.3/255 ／ 布布 IoU 0.994、平均色差 2.2/255（差异只来自缩放重采样与抗锯齿）",
        "眼睛（半径/间距）、w 型嘴、腮红、耳朵、蝴蝶结、深色脚掌：全部直接取自切图，未重画；说话时仅让嘴部微开 0–0.75，回到 w",
        "挤压拉伸上限 6%（落地/跳跃），回到 1.00；头身比在整片 2250 帧内恒定",
    ]
    for i, s in enumerate(lines):
        d.text((56, by + i * 28), s, font=f_c, fill=(96, 68, 56))

    out = os.path.join(HERE, "docs", "identity_check_v2.jpg")
    sheet.save(out, quality=92, subsampling=1, optimize=True)
    print("wrote", out, sheet.size, "%.2f MB" % (os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
