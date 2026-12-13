"""Stage 15 - final touch-ups before rendering: small contact fixes, finals setup."""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def M(name):
    return bpy.data.materials.get(name)


def rebuild_toolboard_stands(m):
    c = C.col("stations")
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -1.0)):
            name = f"SM_ToolBoard_Stand_{side}_{i}"
            ob = bpy.data.objects.get(name)
            if ob:
                bpy.data.objects.remove(ob, do_unlink=True)
            x = side * 3.05
            post = C.MeshBuilder(name, M("M_Steel_Struct"), c)
            for dy in (-0.42, 0.42):
                post.box((0.04, 0.04, 1.44), (x, y + dy, 0.72))
                post.box((0.18, 0.18, 0.03), (x, y + dy, 0.02))
            post.box((0.036, 0.9, 0.036), (x, y, 0.2))
            post.finish()


def rebuild_toolcart_handles(m):
    c = C.col("stations")
    carts = ((-4.35, -8.2), (4.55, -0.9), (-4.15, 6.2))
    for i, (x, y) in enumerate(carts):
        name = f"SM_ToolCart_{i}_Handle"
        ob = bpy.data.objects.get(name)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)
        h = C.MeshBuilder(name, M("M_Steel_Struct"), c)
        h.box((0.60, 0.052, 0.05), (x, y + 0.535, 1.0))
        h.box((0.046, 0.048, 0.5), (x, y + 0.535, 1.2))
        h.finish()


def small_contact_fixes():
    # green bins clear of parts trays
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_TableGreenBin_"):
            ob.location.y -= 0.10
    # end stop narrower than the trim
    ob = bpy.data.objects.get("SM_Conveyor_EndStops")
    if ob:
        for v in ob.data.vertices:
            if abs(abs(v.co.x) - 0.6) < 1e-4:
                v.co.x *= 0.98
    # lower wrapped load + straps onto the pallet deck
    for name in ("SM_Logistics_Wrapped", "SM_Logistics_Straps"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.location.z -= 0.1425


def final_settings():
    sc = bpy.context.scene
    sc.camera = bpy.data.objects.get("CAM_Hero")
    sc.render.engine = "CYCLES"
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1280
    sc.render.resolution_percentage = 100
    sc.cycles.samples = 128
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.view_settings.exposure = 0.85
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.filepath = "//renders/final.png"


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    rebuild_toolboard_stands(M("M_Steel_Struct"))
    rebuild_toolcart_handles(M("M_Steel_Struct"))
    small_contact_fixes()
    final_settings()
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
