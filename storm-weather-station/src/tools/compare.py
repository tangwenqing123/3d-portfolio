# -*- coding: utf-8 -*-
"""Reference vs render: side-by-side, 50% blend, red/green edge overlay + key-point readout.

usage: python src/tools/compare.py <render.png> <out_prefix> [--ref ref/image_1.jpg]
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2]


def load(p, size):
    im = Image.open(p).convert("RGB")
    if im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    return im


def edges(rgb):
    g = (rgb.mean(2) * 255).astype(np.uint8)
    return cv2.Canny(g, 50, 140)


def main():
    render = sys.argv[1]
    out = Path(sys.argv[2])
    ref = root / "ref/image_1.jpg"
    if "--ref" in sys.argv:
        ref = Path(sys.argv[sys.argv.index("--ref") + 1])
    R = load(ref, (768, 512))
    G = load(root / render if not Path(render).is_absolute() else render, (768, 512))
    ra, ga = np.asarray(R).astype(np.float32), np.asarray(G).astype(np.float32)
    blend = ((ra + ga) / 2).astype(np.uint8)
    er, eg = edges(ra), edges(ga)
    ov = np.zeros_like(ra)
    ov[:] = ra * 0.35
    ov[er > 0] = [255, 40, 40]
    ov[eg > 0] = [40, 255, 80]
    ov[(er > 0) & (eg > 0)] = [255, 255, 0]
    h = 512
    panels = [R, G, Image.fromarray(blend), Image.fromarray(ov.astype(np.uint8))]
    W = sum(p.width for p in panels) + 30
    canvas = Image.new("RGB", (W, h + 24), (18, 18, 20))
    x = 0
    d = ImageDraw.Draw(canvas)
    for label, p in zip(("REFERENCE", "RENDER", "BLEND 50%", "EDGES ref=red render=green both=yellow"), panels):
        canvas.paste(p, (x, 24))
        d.text((x + 6, 6), label, fill=(230, 230, 230))
        x += p.width + 10
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out.with_suffix(".png"))
    # 2x zoom of the blend with a grid for reading offsets
    big = Image.fromarray(blend).resize((1536, 1024), Image.LANCZOS)
    dd = ImageDraw.Draw(big)
    for x in range(0, 769, 64):
        dd.line([(x * 2, 0), (x * 2, 1024)], fill=(255, 255, 0), width=1)
        dd.text((x * 2 + 2, 2), str(x), fill=(255, 255, 0))
    for y in range(0, 513, 64):
        dd.line([(0, y * 2), (1536, y * 2)], fill=(255, 255, 0), width=1)
        dd.text((2, y * 2 + 2), str(y), fill=(255, 255, 0))
    big.save(out.with_name(out.name + "_blend2x.png"))
    print("wrote", out.with_suffix(".png"))


if __name__ == "__main__":
    main()
