"""Render selected cameras headless and report written files as JSON."""
import json
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def parse():
    a = sys.argv
    opts = {"camera": "CAM_Hero", "out": "//render.png", "res": None, "engine": None,
            "samples": None, "percent": 100, "exposure": None}
    for i, token in enumerate(a):
        if token == "--camera":
            opts["camera"] = a[i + 1]
        elif token == "--out":
            opts["out"] = a[i + 1]
        elif token == "--res":
            opts["res"] = (int(a[i + 1]), int(a[i + 2]))
        elif token == "--engine":
            opts["engine"] = a[i + 1]
        elif token == "--samples":
            opts["samples"] = int(a[i + 1])
        elif token == "--percent":
            opts["percent"] = int(a[i + 1])
        elif token == "--exposure":
            opts["exposure"] = float(a[i + 1])
    return opts


def main():
    o = parse()
    sc = bpy.context.scene
    cam = bpy.data.objects.get(o["camera"])
    if cam is None:
        print(json.dumps({"ok": False, "error": f"camera {o['camera']} not found"}))
        return
    sc.camera = cam
    if o["res"]:
        sc.render.resolution_x, sc.render.resolution_y = o["res"]
    sc.render.resolution_percentage = o["percent"]
    if o["engine"]:
        sc.render.engine = o["engine"]
    if o["engine"] == "BLENDER_EEVEE":
        sc.eevee.taa_render_samples = o["samples"] or 32
        try:
            sc.eevee.use_raytracing = True
        except Exception:
            pass
    elif o["engine"] == "CYCLES" or not o["engine"]:
        if o["samples"]:
            sc.cycles.samples = o["samples"]
    if o["exposure"] is not None:
        sc.view_settings.exposure = o["exposure"]
    os.makedirs(os.path.dirname(bpy.path.abspath(o["out"])), exist_ok=True)
    sc.render.filepath = o["out"]
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print("@@JSON@@" + json.dumps({"ok": True, "file": bpy.path.abspath(o["out"]),
                                   "camera": o["camera"], "engine": sc.render.engine,
                                   "seconds": round(dt, 1),
                                   "res": [sc.render.resolution_x, sc.render.resolution_y]}))


if __name__ == "__main__":
    main()
