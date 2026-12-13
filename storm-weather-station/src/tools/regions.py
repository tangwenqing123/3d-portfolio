# -*- coding: utf-8 -*-
"""Region-wise colour comparison between the reference and a render (768x512 frame coordinates).

    python src/tools/regions.py work/prev/full_eevee.png
Prints mean sRGB per region for reference / render and the difference, plus global stats.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2]
REGIONS = {
    "floor_center": (300, 300, 470, 400),
    "floor_front": (250, 410, 520, 450),
    "plaster_wall": (348, 96, 378, 160),
    "coping_back": (300, 48, 470, 62),
    "coping_front": (250, 470, 520, 500),
    "brick_front": (250, 494, 520, 510),
    "wainscot_back": (330, 182, 372, 196),
    "cabin_shell": (600, 150, 660, 220),
    "console_body": (88, 285, 104, 345),
    "pedestal": (95, 200, 125, 235),
    "door_wood": (400, 120, 435, 185),
    "sky_topleft": (0, 0, 40, 40),
    "sky_topcenter": (430, 0, 470, 12),
    "sky_topright": (700, 0, 740, 14),
    "porthole_A": (176, 100, 206, 158),
    "porthole_B": (272, 96, 302, 154),
    "porthole_C": (520, 100, 550, 158),
    "left_horn": (5, 120, 40, 180),
    "right_horn": (745, 60, 765, 120),
    "boulders_BR": (700, 440, 760, 500),
}


def stats(img):
    a = np.asarray(img.convert("RGB").resize((768, 512), Image.LANCZOS)).astype(np.float64)
    out = {}
    for k, (x0, y0, x1, y1) in REGIONS.items():
        out[k] = a[y0:y1, x0:x1].reshape(-1, 3).mean(0)
    return a, out


def main():
    ref = Image.open(root / "ref/image_1.jpg")
    ren = Image.open(sys.argv[1])
    a, ra = stats(ref)
    b, rb = stats(ren)
    print(f"{'region':18s} {'reference':>16s} {'render':>16s} {'dLum':>6s}  (mean sRGB 0-255)")
    for k in REGIONS:
        r, m = ra[k], rb[k]
        lr, lm = r.mean(), m.mean()
        flag = "  <<" if abs(lm - lr) > 22 else ""
        print(f"{k:18s} {r[0]:5.0f}{r[1]:5.0f}{r[2]:5.0f}   {m[0]:5.0f}{m[1]:5.0f}{m[2]:5.0f}   {lm - lr:+6.1f}{flag}")
    print(f"whole frame  ref mean {a.mean():.1f}  render mean {b.mean():.1f}   "
          f"ref p5/p95 {np.percentile(a.mean(2), 5):.0f}/{np.percentile(a.mean(2), 95):.0f}  "
          f"render p5/p95 {np.percentile(b.mean(2), 5):.0f}/{np.percentile(b.mean(2), 95):.0f}")
    sa = a.reshape(-1, 3).std(0).mean()
    sb = b.reshape(-1, 3).std(0).mean()
    print(f"channel spread (saturation proxy)  ref {sa:.1f}  render {sb:.1f}")


if __name__ == "__main__":
    main()
