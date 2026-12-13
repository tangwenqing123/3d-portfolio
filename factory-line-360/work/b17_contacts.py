"""Eliminate the last reported floating islands: first KPI bar, pallet decks."""
import os
import sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    ob = bpy.data.objects.get("SM_KPI_Bars")
    if ob:
        ob.location.x += 0.18
    me = bpy.data.meshes.get("SM_Pallets")
    if me:
        for v in me.vertices:
            z = v.co.z
            if 0.130 <= z <= 0.170:
                v.co.z -= 0.006
            elif 0.270 <= z <= 0.310:
                v.co.z -= 0.006
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
