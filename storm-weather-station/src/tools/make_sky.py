# -*- coding: utf-8 -*-
"""Generate the storm-sky textures (gnomonic, hero frame) into src/sws/tex/ and a preview.

    python src/tools/make_sky.py [width]
"""
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from sws import skytex  # noqa: E402

w = int(sys.argv[1]) if len(sys.argv) > 1 else 3072
h = w * 512 // 768
t0 = time.time()
sky, streak = skytex.make_sky(w, h)
tex = os.path.join(SRC, "sws", "tex")
os.makedirs(tex, exist_ok=True)
Image.fromarray((sky * 255.0 + 0.5).astype(np.uint8), "RGB").save(os.path.join(tex, "sky_storm.png"), optimize=True)
Image.fromarray((streak * 255.0 + 0.5).astype(np.uint8), "L").save(os.path.join(tex, "sky_storm_streak.png"), optimize=True)
# preview: what the camera ray sees once the streak is added as HDR (roughly x4 then clipped)
prev = os.path.join(SRC, "..", "work", "prev")
os.makedirs(prev, exist_ok=True)
comp = np.clip(sky + streak[..., None] * np.array([0.85, 0.92, 1.0], np.float32) * 3.2, 0.0, 1.0)
Image.fromarray((comp * 255.0 + 0.5).astype(np.uint8), "RGB").resize((1152, 768), Image.LANCZOS).save(os.path.join(prev, "sky_preview.png"))
print(f"sky {w}x{h} in {time.time() - t0:.1f}s -> {tex}")
