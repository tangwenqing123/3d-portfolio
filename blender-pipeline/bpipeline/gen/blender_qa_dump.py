# -*- coding: utf-8 -*-
"""Blender 侧 QA 数据导出：对象包围盒、材质、自定义标签、相机投影。"""
import json
import os
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0]


def world_bbox(obj):
    try:
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    except Exception:
        return None
    if not pts:
        return None
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return {"min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
            "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)]}


def main():
    scene = bpy.context.scene
    objects = {}
    subject_pts = []
    for obj in bpy.data.objects:
        if obj.type not in ("MESH", "CURVE"):
            continue
        box = world_bbox(obj)
        mats = [slot.material.name for slot in obj.material_slots if slot.material]
        entry = {
            "type": obj.type,
            "bbox": box,
            "materials": mats,
            "feature": obj.get("bp_feature"),
            "grounded": bool(obj.get("bp_grounded", False)),
            "subject": bool(obj.get("bp_subject", False)),
            "parent": obj.parent.name if obj.parent else None,
        }
        objects[obj.name] = entry
        if entry["subject"] and box:
            subject_pts.extend(box["min"])
            subject_pts.extend(box["max"])

    if subject_pts:
        xs, ys, zs = subject_pts[0::3], subject_pts[1::3], subject_pts[2::3]
        subject_box = {"min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]}
        corners = [(x, y, z) for x in (subject_box["min"][0], subject_box["max"][0])
                   for y in (subject_box["min"][1], subject_box["max"][1])
                   for z in (subject_box["min"][2], subject_box["max"][2])]
    else:
        subject_box, corners = None, []

    cameras = {}
    for obj in bpy.data.objects:
        if obj.type != "CAMERA":
            continue
        ndc = None
        if corners:
            coords = [world_to_camera_view(scene, obj, Vector(c)) for c in corners]
            xs = [c.x for c in coords]
            ys = [c.y for c in coords]
            x0, x1 = max(0.0, min(1.0, min(xs))), max(0.0, min(1.0, max(xs)))
            y0, y1 = max(0.0, min(1.0, min(ys))), max(0.0, min(1.0, max(ys)))
            inside = all(0.0 <= c.x <= 1.0 and 0.0 <= c.y <= 1.0 for c in coords)
            ndc = {"max": [round(max(xs), 3), round(max(ys), 3)],
                   "min": [round(min(xs), 3), round(min(ys), 3)],
                   "coverage": round((x1 - x0) * (y1 - y0), 4),
                   "all_inside": bool(inside)}
        cameras[obj.name] = {
            "loc": [round(v, 3) for v in obj.location],
            "rot": [round(v, 4) for v in obj.rotation_euler],
            "lens": obj.data.lens,
            "subject_ndc": ndc,
        }

    counts = {t: len([o for o in bpy.data.objects if o.type == t])
              for t in ("MESH", "CURVE", "CAMERA", "LIGHT", "EMPTY", "FONT")}
    data = {
        "file": bpy.data.filepath,
        "engine": scene.render.engine,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
        "counts": counts,
        "materials": [m.name for m in bpy.data.materials],
        "subject_box": subject_box,
        "objects": objects,
        "cameras": cameras,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("QA_DUMP_OK", OUT)


if __name__ == "__main__":
    main()
