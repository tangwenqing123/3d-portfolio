"""Blockout: low-poly cartoon wooden crate SM_Crate_01 (0.6 m, origin bottom-center).

Closed manifold: each of the 6 faces gets an inset recessed panel (no overlapping shells).
Run: blender -b --factory-startup -P build_crate.py -- --save <out.blend>
"""
import argparse
import json
import sys

import bmesh
import bpy

MARK = "@@JSON@@"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--save", required=True)
    args = p.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)

    # --- 0.6 m cube, then shift mesh so the origin sits at the bottom-center ---
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    ob = bpy.context.active_object
    ob.name = ob.data.name = "SM_Crate_01"
    ob.scale = (0.6, 0.6, 0.6)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for v in ob.data.vertices:
        v.co.z += 0.3

    # --- inset + recessed panel on every face (single continuous shell) ---
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    for f in list(bm.faces):
        bmesh.ops.inset_region(bm, faces=[f], thickness=0.04, depth=-0.02,
                               use_even_offset=True, use_boundary=True)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()

    ob.data.validate()
    bpy.ops.object.shade_smooth()
    bpy.context.view_layer.update()

    report = {
        "ok": True,
        "object": ob.name,
        "tris_base": sum(len(p.vertices) - 2 for p in ob.data.polygons),
        "verts": len(ob.data.vertices),
        "dimensions_m": [round(d, 3) for d in ob.dimensions],
        "min_z": round(min(v.co.z for v in ob.data.vertices), 4),
        "max_z": round(max(v.co.z for v in ob.data.vertices), 4),
        "location": [round(c, 3) for c in ob.location],
        "scale": [round(c, 3) for c in ob.scale],
        "objects": len(bpy.data.objects),
    }
    bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(args.save))
    print(MARK + json.dumps(report))


if __name__ == "__main__":
    main()
