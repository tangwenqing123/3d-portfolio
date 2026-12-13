"""Remove the two cladding ribs that extend past the wall ends (QA floating)."""
import bmesh
import bpy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    for name in ("SM_Wall_E", "SM_Wall_W"):
        ob = bpy.data.objects.get(name)
        if not ob:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        doomed = [v for v in bm.verts if abs(v.co.y) > 19.0001 and v.co.z > 1.3999]
        if doomed:
            bmesh.ops.delete(bm, geom=doomed, context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons)
               for o in bpy.data.objects if o.type == "MESH")
    print("@@JSON@@" + json.dumps({
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "lights": len([o for o in bpy.data.objects if o.type == "LIGHT"]),
        "cameras": len([o for o in bpy.data.objects if o.type == "CAMERA"]),
        "tris": tris,
        "engine": bpy.context.scene.render.engine,
    }))
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
