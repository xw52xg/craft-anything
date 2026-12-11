#!/usr/bin/env python3
"""Post-process generated chibi stickers -> 4096x4096 PNG (+caption version), preview sheets."""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT = "/home/user/work/fonts/LXGWWenKai-Medium.ttf"
SIZE = 4096
PINK = (232, 74, 132, 255)
PINK_EDGE = (255, 178, 205, 255)

def load_square(path):
    return Image.open(path).convert("RGB")

def bg_color(im):
    s = im.resize((128, 128), Image.LANCZOS)
    px = s.load()
    cl = [px[2, 2], px[125, 2], px[2, 125], px[125, 125], px[63, 2], px[63, 125]]
    cl.sort(key=lambda c: sum(c))
    c = cl[len(cl) // 2]
    return tuple(int(v) for v in c)

def content_bbox(im):
    s = im.resize((384, 384), Image.LANCZOS)
    px = s.load()
    br, bg_, bb_ = bg_color(im)
    minx, miny, maxx, maxy = 384, 384, -1, -1
    for y in range(384):
        for x in range(384):
            r, g, b = px[x, y]
            if abs(r - br) + abs(g - bg_) + abs(b - bb_) > 42:
                minx = min(minx, x); miny = min(miny, y)
                maxx = max(maxx, x); maxy = max(maxy, y)
    if maxx < 0:
        return (0, 0, im.size[0], im.size[1])
    k = im.size[0] / 384
    pad = int(10 * k)
    return (max(0, int(minx * k) - pad), max(0, int(miny * k) - pad),
            min(im.size[0], int((maxx + 1) * k) + pad), min(im.size[1], int((maxy + 1) * k) + pad))

def compose(im, fill_w=0.94, fill_h=0.90):
    bgc = bg_color(im)
    bb = content_bbox(im)
    sticker = im.crop(bb)
    sw, sh = sticker.size
    scale = min(SIZE * fill_w / sw, SIZE * fill_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    sticker = sticker.resize((nw, nh), Image.LANCZOS)
    canvas = Image.new("RGB", (SIZE, SIZE), bgc)
    x = (SIZE - nw) // 2
    y = int(SIZE * 0.012)
    if y + nh > SIZE:
        y = SIZE - nh
    # feather edges so the pasted content melts into the flat bg
    f = max(8, int(min(nw, nh) * 0.012))
    m = Image.new("L", (nw, nh), 0)
    ImageDraw.Draw(m).rectangle([f, f, nw - f, nh - f], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(f / 2.5))
    canvas.paste(sticker, (x, y), m)
    return canvas

def polish(im):
    im = im.filter(ImageFilter.UnsharpMask(radius=7, percent=48, threshold=2))
    # very subtle vignette-free brightening of background only is skipped; keep colors faithful
    return im

def draw_caption(canvas, text):
    w, h = canvas.size
    base = canvas.convert("RGBA")
    d = ImageDraw.Draw(base)
    fs = 300
    if len(text) >= 5:
        fs = 258
    if len(text) >= 6:
        fs = 232
    font = ImageFont.truetype(FONT, fs)
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = int(fs * 0.55), int(fs * 0.34)
    tag_w, tag_h = tw + pad_x * 2, th + pad_y * 2
    cx = w // 2
    top = h - int(h * 0.022) - tag_h
    box = [cx - tag_w // 2, top, cx + tag_w // 2, top + tag_h]
    # shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [box[0] + 6, box[1] + 16, box[2] + 6, box[3] + 16], radius=tag_h // 2, fill=(150, 105, 120, 70))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle(box, radius=tag_h // 2, fill=(255, 255, 255, 240), outline=PINK_EDGE, width=11)
    tx, ty = cx - tw // 2 - bbox[0], top + pad_y - bbox[1]
    for dx in range(-11, 12, 3):
        for dy in range(-11, 12, 3):
            if dx or dy:
                d.text((tx + dx, ty + dy), text, font=font, fill=(255, 255, 255, 255))
    d.text((tx, ty), text, font=font, fill=PINK)
    return base.convert("RGB")

def preview_sheet(items, out, cols=5, title=None):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    """items: list of (path, label). 4096x2160 canvas."""
    W, H = 4096, 2160
    sheet = Image.new("RGB", (W, H), (255, 253, 251))
    n = len(items)
    rows = (n + cols - 1) // cols
    gap = 30
    head = 150 if title else 0
    tile = min((W - gap * (cols + 1)) // cols, (H - head - gap * (rows + 1)) // rows)
    gw, gh = cols * tile + gap * (cols - 1), rows * tile + gap * (rows - 1)
    x0, y0 = (W - gw) // 2, (H - gh) // 2 + head // 2
    for i, (p, _lab) in enumerate(items):
        r, c = divmod(i, cols)
        im = Image.open(p).convert("RGB").resize((tile, tile), Image.LANCZOS)
        sheet.paste(im, (x0 + c * (tile + gap), y0 + r * (tile + gap)))
    if title:
        d = ImageDraw.Draw(sheet)
        f = ImageFont.truetype(FONT, 104)
        bb = d.textbbox((0, 0), title, font=f)
        d.text(((W - (bb[2] - bb[0])) // 2, y0 - 128), title, font=f, fill=(126, 92, 108))
    sheet.save(out, "PNG", compress_level=4)
    return out

def save(canvas, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    canvas.save(path, "PNG", compress_level=4)

if __name__ == "__main__":
    im = load_square(sys.argv[1])
    c = polish(compose(im))
    txt = sys.argv[2] if len(sys.argv) > 2 else "你好呀"
    save(c, "/home/user/work/out/test_plain.png")
    save(draw_caption(c, txt), "/home/user/work/out/test_text.png")
    print("ok")
