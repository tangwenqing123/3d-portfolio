# -*- coding: utf-8 -*-
"""Re-open a delivered .blend and report what is actually in it (delivery evidence).

    src/run_on.sh output/final.blend src/tools/verify_final.py [out.json]
"""
import json
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0] if argv else None
sc = bpy.context.scene

kinds = {}
bad_names, bad_scale, xform = [], [], {"loc": 0, "rot": 0, "scale": 0}
tris = 0
for ob in sc.objects:
    kinds[ob.type] = kinds.get(ob.type, 0) + 1
    if not ob.name.startswith(("SM_", "GRP_", "LGT_", "CAM_", "COL_")):
        bad_names.append(ob.name)
    if ob.type == "MESH":
        ob.data.calc_loop_triangles()
        tris += len(ob.data.loop_triangles)
        s = ob.matrix_world.to_scale()
        if max(abs(v - 1.0) for v in s) > 1e-6:
            bad_scale.append(ob.name)
        if any(abs(v) > 1e-9 for v in ob.location):
            xform["loc"] += 1
        if any(abs(v) > 1e-9 for v in ob.rotation_euler):
            xform["rot"] += 1
        if any(abs(v - 1.0) > 1e-9 for v in ob.scale):
            xform["scale"] += 1

groups = {}
for c in bpy.data.collections:
    if c.name.startswith("COL_") and c.name != "COL_StormStation":
        meshes = [o for o in c.all_objects if o.type == "MESH"]
        t = 0
        for o in meshes:
            o.data.calc_loop_triangles()
            t += len(o.data.loop_triangles)
        groups[c.name] = {"meshes": len(meshes), "tris": t}

r = sc.render
cy = sc.cycles
info = {
    "file": bpy.data.filepath,
    "size_mb": round(os.path.getsize(bpy.data.filepath) / 1048576.0, 2),
    "blender": bpy.app.version_string,
    "objects": kinds,
    "tris": tris,
    "materials": len(bpy.data.materials),
    "material_names": sorted(m.name for m in bpy.data.materials),
    "groups": groups,
    "images": [{"name": i.name, "packed": i.packed_file is not None, "size": list(i.size)} for i in bpy.data.images
               if i.name not in ("Render Result", "Viewer Node")],
    "external_files": sorted({b.filepath for b in bpy.data.libraries}),
    "missing_files": [i.filepath for i in bpy.data.images if i.source == "FILE" and not i.packed_file
                      and not os.path.exists(bpy.path.abspath(i.filepath))],
    "cameras": sorted(o.name for o in sc.objects if o.type == "CAMERA"),
    "scene_camera": sc.camera.name if sc.camera else None,
    "lights": sorted(o.name for o in sc.objects if o.type == "LIGHT"),
    "render": {"engine": r.engine, "res": [r.resolution_x, r.resolution_y], "pct": r.resolution_percentage,
               "filepath": r.filepath, "format": r.image_settings.file_format},
    "cycles": {"device": cy.device, "samples": cy.samples, "adaptive": cy.use_adaptive_sampling,
               "denoise": cy.use_denoising},
    "color": {"view_transform": sc.view_settings.view_transform, "look": sc.view_settings.look,
              "exposure": sc.view_settings.exposure},
    "compositor": sc.compositing_node_group.name if sc.compositing_node_group else None,
    "world": sc.world.name if sc.world else None,
    "unit": {"system": sc.unit_settings.system, "scale_length": sc.unit_settings.scale_length},
    "bad_names": bad_names,
    "non_unit_world_scale": bad_scale,
    "meshes_with_own_transform": xform,
    "frame": [sc.frame_start, sc.frame_end, sc.frame_current],
}
print(json.dumps(info, indent=1, ensure_ascii=False))
if out:
    with open(out, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, ensure_ascii=False)
print("VERIFY_OK")
