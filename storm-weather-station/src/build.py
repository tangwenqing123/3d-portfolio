# -*- coding: utf-8 -*-
"""Entry point: build the storm weather station scene from scratch.

    blender -b --factory-startup --python-exit-code 1 -P src/build.py -- [--stage blockout|full]
        [--out output/final.blend] [--engine EEVEE|CYCLES|WORKBENCH] [--samples N]
        [--res W H] [--render out.png] [--camera CAM_Hero] [--no-bloom] [--exposure 0.0]
"""
import argparse
import importlib
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402

from sws import architecture, blockout, cameras, common, layout as L, materials, render as R  # noqa: E402


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="full", choices=["blockout", "full"])
    ap.add_argument("--out", default=os.path.join(HERE, "..", "output", "final.blend"))
    ap.add_argument("--engine", default="EEVEE", choices=["EEVEE", "CYCLES", "WORKBENCH"])
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--res", type=int, nargs=2, default=list(L.REF_RES))
    ap.add_argument("--render", default=None, help="render this PNG after building")
    ap.add_argument("--camera", default="CAM_Hero")
    ap.add_argument("--no-bloom", action="store_true")
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--look", default="AgX - Medium High Contrast")
    ap.add_argument("--skip", default="", help="comma list of modules to skip (for debugging)")
    return ap.parse_args(argv)


def finalize():
    """Weld coincident vertices, give every mesh a valid UV layout and drop orphan data."""
    welded = unwrapped = 0
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            welded += 1 if common.weld_coincident(ob) else 0
            unwrapped += 1 if common.smart_unwrap(ob) else 0
            common.prune_material_slots(ob)
    print(f"FINALIZE welded={welded} smart_unwrapped={unwrapped}", flush=True)
    for _ in range(3):
        bpy.data.orphans_purge(do_recursive=True)


def report():
    tris = 0
    meshes = 0
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH":
            meshes += 1
            ob.data.calc_loop_triangles()
            tris += len(ob.data.loop_triangles)
    kinds = {}
    for ob in bpy.context.scene.objects:
        kinds[ob.type] = kinds.get(ob.type, 0) + 1
    return {"objects": kinds, "meshes": meshes, "tris": tris, "materials": len(bpy.data.materials)}


def main():
    a = parse()
    t0 = time.time()
    common.reset_scene()
    M = materials.build_materials()
    skip = set(s for s in a.skip.split(",") if s)
    arch = architecture.build_architecture(M)
    if a.stage == "blockout":
        blockout.build_blockout(M)
    else:
        info = {}
        if "console" not in skip:
            from sws import console
            importlib.reload(console)
            info["console"] = console.build_console(M)
        if "accumulator" not in skip:
            from sws import accumulator
            importlib.reload(accumulator)
            info["accumulator"] = accumulator.build_accumulator(M)
        if "cabin" not in skip:
            from sws import cabin
            importlib.reload(cabin)
            info["cabin"] = cabin.build_cabin(M)
        if "props" not in skip:
            from sws import props
            importlib.reload(props)
            props.build_props(M, info)
        if "environment" not in skip:
            from sws import environment
            importlib.reload(environment)
            environment.build_environment(M)
        if "lighting" not in skip:
            from sws import lighting
            importlib.reload(lighting)
            lighting.build_lighting(M, info)
    cameras.build_cameras()
    finalize()
    R.setup_render(engine=a.engine, res=tuple(a.res), samples=a.samples, look=a.look, exposure=a.exposure,
                   bloom=not a.no_bloom)
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    # F12 / Render Animation in the saved file writes next to the .blend
    bpy.context.scene.render.filepath = "//renders/final.png"
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print("BUILD_OK", out, report(), f"{time.time() - t0:.1f}s", flush=True)
    if a.render:
        t1 = time.time()
        p = R.render_to(a.render, camera=a.camera)
        print(f"RENDER_OK {p} {time.time() - t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
