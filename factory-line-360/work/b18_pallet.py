"""Add a pallet base under the wrapped load so the last island is supported."""
import os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    c = C.col("logistics")
    b = C.MeshBuilder("SM_Wrapped_PalletBase", bpy.data.materials.get("M_Wood_Pallet"), c)
    b.box((1.12, 1.0, 0.18), (7.2, -13.8, 0.09), bevel=0.01)
    b.finish()
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
