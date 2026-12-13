# -*- coding: utf-8 -*-
"""Multi-angle visual check with the plugin's review_shots.py, one contact sheet per asset group.

    src/run_on.sh work/full.blend src/tools/review_sheets.py [out_dir] [--modes solid random wire material]
                                                               [--groups Console Accumulator ...]

Each sheet shows front / right / back / three-quarter views in Workbench (solid = form,
random = colour per object to spot detached parts, wire = topology, material = material colours).
"""
import importlib.util
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SCRIPTS = os.path.normpath(os.path.join(
    os.path.expanduser("~"), ".zcode", "cli", "plugins", "cache", "blender-studio-local", "blender-studio",
    "1.0.0", "skills", "pipeline", "blender-asset-qa", "scripts"))

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_dir = os.path.abspath(os.path.join(ROOT, argv[0] if argv and not argv[0].startswith("--") else "work/prev"))


def opt(name, default):
    if name in argv:
        i = argv.index(name) + 1
        vals = []
        while i < len(argv) and not argv[i].startswith("--"):
            vals.append(argv[i])
            i += 1
        return vals
    return default


modes = opt("--modes", ["solid", "random", "wire", "material"])
groups = opt("--groups", ["Console", "Accumulator", "Cabin", "Architecture", "Props", "Boulders"])

sys.path.insert(0, SCRIPTS)
spec = importlib.util.spec_from_file_location("review_shots", os.path.join(SCRIPTS, "review_shots.py"))
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)

os.makedirs(out_dir, exist_ok=True)
for g in groups:
    if g == "Boulders":
        names = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("SM_Env_Boulder_")]
    else:
        names = [o.name for o in bpy.data.collections["COL_" + g].all_objects if o.type == "MESH"]
    for mode in modes:
        out = os.path.join(out_dir, f"rev_{g}_{mode}.png")
        r = rs.run(objects=names, out=out, views=["front", "right", "back", "three_quarter"], mode=mode, res=440)
        print("SHEET", g, mode, len(names), "objects ->", os.path.relpath(r["sheet"], ROOT), flush=True)
print("REVIEW_SHEETS_OK", out_dir)
