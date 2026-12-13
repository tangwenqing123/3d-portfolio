# -*- coding: utf-8 -*-
"""Zoomed reference-vs-render comparison of one region (768x512 frame coordinates).

    python src/tools/zoomcmp.py render.png x0 y0 x1 y1 out.png [scale]
"""
import sys
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[2]
ren = Image.open(sys.argv[1]).convert("RGB").resize((768, 512), Image.LANCZOS)
ref = Image.open(root / "ref/image_1.jpg").convert("RGB")
x0, y0, x1, y1 = (int(v) for v in sys.argv[2:6])
s = float(sys.argv[7]) if len(sys.argv) > 7 else 3.0
size = (int((x1 - x0) * s), int((y1 - y0) * s))
a = ref.crop((x0, y0, x1, y1)).resize(size, Image.LANCZOS)
b = ren.crop((x0, y0, x1, y1)).resize(size, Image.LANCZOS)
c = Image.new("RGB", (size[0], size[1] * 2 + 6), (24, 24, 24))
c.paste(a, (0, 0))
c.paste(b, (0, size[1] + 6))
c.save(sys.argv[6])
print("saved", sys.argv[6], c.size)
