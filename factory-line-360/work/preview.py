"""Quick headless preview: clay or EEVEE render from the hero framing."""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def get_camera():
    cam = bpy.data.objects.get("CAM_Hero")
    if cam is None:
        cam = C.camera("CAM_Hero", (-1.35, -16.3, 1.68), (0.10, 5.0, 1.15), lens=27.0)
    bpy.context.scene.camera = cam
    return cam


def main():
    out = "//preview.png"
    engine = "WORKBENCH"
    for i, a in enumerate(sys.argv):
        if a == "--out":
            out = sys.argv[i + 1]
        if a == "--engine":
            engine = sys.argv[i + 1]
    sc = bpy.context.scene
    sc.render.resolution_x = 960
    sc.render.resolution_y = 540
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = out
    get_camera()
    if engine == "WORKBENCH":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_shadows = True
        sh.show_cavity = True
        sh.cavity_type = "BOTH"
    else:
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = 32
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", out)


if __name__ == "__main__":
    main()
