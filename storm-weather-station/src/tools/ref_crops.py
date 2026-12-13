# -*- coding: utf-8 -*-
"""Crop + upscale regions of the reference images for visual analysis."""
import sys
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[2]
regions_1 = {
    "console_accum": (50, 30, 290, 400),
    "backdoor": (290, 50, 540, 270),
    "cabin": (490, 80, 768, 420),
    "portholes": (120, 50, 330, 220),
    "floor": (180, 170, 720, 470),
    "parapet": (0, 370, 768, 512),
    "sky": (0, 0, 768, 150),
    "props": (380, 180, 768, 400),
}
regions_2 = {
    "panel": (120, 30, 430, 440),
    "keys": (150, 180, 430, 420),
    "bg": (400, 0, 768, 300),
}
im1 = Image.open(root / "ref/image_1.jpg").convert("RGB")
im2 = Image.open(root / "ref/image_2.jpg").convert("RGB")
out = root / "work/ref_crops"
scale = float(sys.argv[1]) if len(sys.argv) > 1 else 3.0
for name, box in regions_1.items():
    c = im1.crop(box)
    c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS)
    c.save(out / f"r1_{name}.png")
for name, box in regions_2.items():
    c = im2.crop(box)
    s = min(scale, 1400 / c.width)
    c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    c.save(out / f"r2_{name}.png")
# upscaled full refs
im1.resize((1536, 1024), Image.LANCZOS).save(out / "r1_full_2x.png")
im2.resize((1536, 1152), Image.LANCZOS).save(out / "r2_full_2x.png")
print("ok", sorted(p.name for p in out.iterdir()))
