"""Render the final deliverable: Cycles hero + portrait + 360 pano, EEVEE reviews."""
import json
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ROOT = "C:/Users/25714/Desktop/3D项目/factory-line-360/output"


def add_overview():
    if "CAM_View_Overview" not in bpy.data.objects:
        C.camera("CAM_View_Overview", (-7.6, -17.5, 9.6), (0.0, 0.5, 0.9), lens=26.0)


def render_one(cam_name, res, samples, out, engine):
    sc = bpy.context.scene
    cam = bpy.data.objects[cam_name]
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    if engine == "CYCLES":
        sc.render.engine = "CYCLES"
        sc.cycles.samples = samples
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.02
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.device = "CPU"
    else:
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
        try:
            sc.eevee.use_raytracing = True
        except Exception:
            pass
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sc.render.filepath = out
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("@@JSON@@" + json.dumps({"file": out, "camera": cam_name, "engine": engine,
                                   "res": list(res), "seconds": round(time.time() - t0, 1)}))


def main():
    add_overview()
    shots = [
        ("CAM_Hero", (1920, 1280), 128, ROOT + "/renders/final.png", "EEVEE"),
        ("CAM_RefMatch", (1080, 1440), 128, ROOT + "/renders/ref_match_portrait.png", "EEVEE"),
        ("CAM_Pano", (2048, 1024), 128, ROOT + "/renders/panorama_360.png", "EEVEE"),
    ]
    for cam, res, samples, out, engine in shots:
        render_one(cam, res, samples, out, engine)
    views = [
        ("CAM_View_Overview", ROOT + "/renders/views/view_overview.png"),
        ("CAM_View_Assembly", ROOT + "/renders/views/view_assembly.png"),
        ("CAM_View_CNC", ROOT + "/renders/views/view_cnc.png"),
        ("CAM_View_Storage", ROOT + "/renders/views/view_storage.png"),
        ("CAM_View_Logistics", ROOT + "/renders/views/view_logistics.png"),
        ("CAM_View_Inspection", ROOT + "/renders/views/view_inspection.png"),
        ("CAM_View_Robot", ROOT + "/renders/views/view_robot.png"),
        ("CAM_View_North", ROOT + "/renders/views/view_north.png"),
    ]
    for cam, out in views:
        render_one(cam, (1280, 720), 128, out, "EEVEE")
    # restore delivery settings and save
    sc = bpy.context.scene
    sc.camera = bpy.data.objects["CAM_Hero"]
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 128
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1280
    sc.render.filepath = "//renders/final.png"
    C.save_blend(ROOT + "/final.blend")
    print("@@JSON@@{\"done\": true}")


if __name__ == "__main__":
    main()
