"""Stage 9 - move the KPI video wall off the structural column and raise it."""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    moved = []
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_KPI") and ob.type in ("MESH", "FONT", "CURVE"):
            ob.location.y -= 0.34
            ob.location.z += 0.55
            moved.append(ob.name)
    # brackets tying the video wall back to the wall column
    frame_m = bpy.data.materials.get("M_Screen_Frame")
    c = C.col("signage")
    br = C.MeshBuilder("SM_KPI_Brackets", frame_m, c)
    for x in (-2.6, 0.0, 2.6):
        br.box((0.10, 0.42, 0.10), (x, 18.79, 4.7))
    br.finish()
    C.finish_scene()
    print("@@JSON@@" + __import__("json").dumps({"moved": len(moved)}))
    if save_path:
        C.save_blend(save_path)

if __name__ == "__main__":
    main()
