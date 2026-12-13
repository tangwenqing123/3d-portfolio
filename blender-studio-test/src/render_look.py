"""Quick look-dev render (Cycles CPU) of the crate with its PBR material: 4 views."""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector

MARK = "@@JSON@@"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--objects", nargs="*", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--res", type=int, default=640)
    p.add_argument("--samples", type=int, default=32)
    args = p.parse_args(argv)

    sc = bpy.context.scene
    obs = [bpy.data.objects[n] for n in args.objects]

    # floor
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -0.0005))
    floor = bpy.context.object
    floor.name = "QA_Floor"
    fm = bpy.data.materials.new("QA_Floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.18, 0.18, 0.18, 1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    floor.data.materials.append(fm)

    # world
    world = bpy.data.worlds.get("QA_World") or bpy.data.worlds.new("QA_World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.055, 0.06, 0.07, 1)
    bg.inputs[1].default_value = 1.0

    # 3-point lighting
    def light(name, kind, loc, energy, size=2.0):
        ld = bpy.data.lights.new(name, kind)
        ld.energy = energy
        if kind == "AREA":
            ld.size = size
        ob = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(ob)
        ob.location = loc
        d = (Vector((0, 0, 0.3)) - Vector(loc)).normalized()
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return ob

    light("QA_Key", "AREA", (2.2, -2.2, 2.6), 180, 2.5)
    light("QA_Fill", "AREA", (-2.5, -1.2, 1.4), 60, 3.0)
    light("QA_Rim", "AREA", (0.5, 2.6, 2.0), 110, 1.5)

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_data.lens = 60
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = False
    sc.render.resolution_x = sc.render.resolution_y = args.res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"

    center = Vector((0, 0, 0.3))
    radius = 0.55
    views = {"three_quarter": (1, -1, 0.55), "front": (0, -1, 0.18),
             "right": (1, 0, 0.18), "top": (0, -0.01, 1)}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    paths = []
    fov = 2 * math.atan(cam_data.sensor_width / (2 * cam_data.lens))
    dist = radius / math.sin(fov / 2) * 1.15
    for name, d in views.items():
        d = Vector(d).normalized()
        cam.location = center + d * dist
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        path = os.path.splitext(args.out)[0] + f"_{name}.png"
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    print(MARK + json.dumps({"ok": True, "views": paths, "engine": "CYCLES", "samples": args.samples}))


if __name__ == "__main__":
    main()
