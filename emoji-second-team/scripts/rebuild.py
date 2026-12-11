#!/usr/bin/env python3
"""Restore working PNG sources from the repo's compressed originals,
then rebuild 4K exports for a round.

Usage:  python3 rebuild.py 1
"""
import os, sys, shutil
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = "/home/user/work"

def restore_raw():
    src = os.path.join(REPO, "raw")
    dst = os.path.join(WORK, "raw")
    os.makedirs(dst, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if not f.endswith(".webp"):
            continue
        out = os.path.join(dst, f.replace(".webp", ".png"))
        if not os.path.exists(out):
            Image.open(os.path.join(src, f)).convert("RGB").save(out)
            print("restored", out)

def restore_font():
    fdir = os.path.join(WORK, "fonts")
    os.makedirs(fdir, exist_ok=True)
    target = os.path.join(fdir, "LXGWWenKai-Medium.ttf")
    if not os.path.exists(target):
        print("!! font missing, download LXGWWenKai-Medium.ttf into", fdir)
    return target

if __name__ == "__main__":
    restore_raw()
    restore_font()
    if len(sys.argv) > 1:
        sys.path.insert(0, os.path.join(REPO, "scripts"))
        import build
        build.run(int(sys.argv[1]))
