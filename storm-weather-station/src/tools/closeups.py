# -*- coding: utf-8 -*-
"""Render the review cameras of a built .blend with EEVEE (materials + lighting on).

    src/run_on.sh work/full.blend src/tools/closeups.py [--cams A B] [--res 960 640] [--samples 64]
                                                                 [--prefix work/prev/rev] [--engine EEVEE|CYCLES]
"""
import argparse
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from sws import render as R  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--cams", nargs="*", default=None)
    ap.add_argument("--res", type=int, nargs=2, default=[960, 640])
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--prefix", default="work/prev/rev")
    ap.add_argument("--engine", default="EEVEE")
    ap.add_argument("--pct", type=int, default=100)
    a = ap.parse_args(argv)
    sc = bpy.context.scene
    R.setup_render(engine=a.engine, res=tuple(a.res), samples=a.samples, bloom=True, pct=a.pct)
    cams = a.cams or [c.name for c in bpy.data.objects if c.type == "CAMERA"]
    root = os.path.abspath(os.path.join(SRC, "..", a.prefix))
    os.makedirs(os.path.dirname(root), exist_ok=True)
    for name in cams:
        t0 = time.time()
        p = R.render_to(root + "_" + name.replace("CAM_", "").lower() + ".png", camera=name)
        print(f"SHOT_OK {p} {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
