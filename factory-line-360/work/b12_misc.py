"""Stage 12 - move the hanging line board off the KPI axis."""
import os
import sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_LineBoard"):
            ob.location.x += 0.95
            ob.location.y -= 3.0
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
