# -*- coding: utf-8 -*-
"""Overlay a labeled pixel grid (in ORIGINAL image coordinates) on an upscaled reference."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[2]
src = sys.argv[1] if len(sys.argv) > 1 else "ref/image_1.jpg"
step = int(sys.argv[2]) if len(sys.argv) > 2 else 32
scale = int(sys.argv[3]) if len(sys.argv) > 3 else 2
im = Image.open(root / src).convert("RGB")
W, H = im.size
big = im.resize((W * scale, H * scale), Image.LANCZOS)
d = ImageDraw.Draw(big)
for x in range(0, W + 1, step):
    major = x % (step * 4) == 0
    d.line([(x * scale, 0), (x * scale, H * scale)], fill=(255, 255, 0) if major else (0, 255, 255), width=1)
    if major:
        d.text((x * scale + 2, 2), str(x), fill=(255, 255, 0))
        d.text((x * scale + 2, H * scale - 12), str(x), fill=(255, 255, 0))
for y in range(0, H + 1, step):
    major = y % (step * 4) == 0
    d.line([(0, y * scale), (W * scale, y * scale)], fill=(255, 255, 0) if major else (0, 255, 255), width=1)
    if major:
        d.text((2, y * scale + 2), str(y), fill=(255, 255, 0))
        d.text((W * scale - 28, y * scale + 2), str(y), fill=(255, 255, 0))
out = root / "work/ref_crops" / (Path(src).stem + "_grid.png")
big.save(out)
print(out)
