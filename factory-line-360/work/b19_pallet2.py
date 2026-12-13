"""Delete the single unreferenced board island under the wrapped load."""
import bmesh
import bpy
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    ob = bpy.data.objects.get("SM_Pallets")
    if ob:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        doomed = [v for v in bm.verts
                  if 6.55 < v.co.x < 7.85 and -14.05 < v.co.y < -13.55 and 0.11 < v.co.z < 0.17]
        if doomed:
            bmesh.ops.delete(bm, geom=doomed, context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
