"""Stage 8 — polish pass 2: KPI legibility, denser racks, task lights,
better zone cameras and small layout tuning."""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def mats():
    m = {
        "blue": bpy.data.materials.get("M_Industrial_Blue"),
        "screen_frame": bpy.data.materials.get("M_Screen_Frame"),
        "sign_text": bpy.data.materials.get("M_Sign_Text"),
        "tote": bpy.data.materials.get("M_Tote_Blue"),
        "cardboard": bpy.data.materials.get("M_Cardboard"),
        "paper": bpy.data.materials.get("M_Paper_White"),
    }
    m["line"] = C.mat_emit("M_KPI_Accent", (0.1, 0.5, 0.9), 2.0)
    return m


def kpi_legibility(m):
    c = C.col("stations")
    # dark info band over the middle of the KPI screen
    band = C.MeshBuilder("SM_KPI_InfoBand", m["screen_frame"], c)
    band.box((6.2, 0.02, 0.86), (0.0, 18.864, 4.42))
    band.finish()
    edge = C.MeshBuilder("SM_KPI_InfoBand_Edge", m["line"], c)
    edge.box((6.2, 0.012, 0.018), (0.0, 18.862, 4.86))
    edge.box((6.2, 0.012, 0.018), (0.0, 18.862, 3.985))
    edge.finish()
    # lift and enlarge the KPI values
    for i in range(3):
        ob = bpy.data.objects.get(f"SM_KPI_Value_{i}")
        if ob:
            ob.location.z = 4.16
            ob.data.size = 0.40
            ob.location.y = 18.846
    for i in range(3):
        ob = bpy.data.objects.get(f"SM_KPI_Label_{i}")
        if ob:
            ob.location.z = 4.55
            ob.location.y = 18.846


def rack_infill(m):
    c = C.col("storage")
    tpl = bpy.data.objects.get("SM_Tote_Blue_Template")
    if not tpl:
        return
    rng = random.Random(23)
    x_front, x_back = -9.65, -10.75
    y0 = -9.6
    levels = (0.33, 1.48, 2.63)
    for bi in range(6):
        yc = y0 + 1.25 + bi * 2.5
        for li, z in enumerate(levels):
            for row, x in ((0, x_front), (1, x_back)):
                for k, dy in enumerate((-0.78, 0.78)):
                    if (bi + li + row + k) % 7 == 0:
                        continue
                    ob = bpy.data.objects.new(f"SM_Rack_Tote2_{bi}_{li}_{row}_{k}", tpl.data)
                    c.objects.link(ob)
                    ob.location = (x, yc + dy + rng.uniform(-0.06, 0.06), z + 0.018)
                    ob.rotation_euler = (0, 0, rng.uniform(-0.05, 0.05))
    # a few more cartons on top
    for bi in range(6):
        yc = y0 + 1.25 + bi * 2.5
        if bi % 2:
            continue
        for row, x in ((0, x_front), (1, x_back)):
            ob = C.MeshBuilder(f"SM_Rack_Box2_{bi}_{row}", m["cardboard"], c)
            ob.box((0.5, 0.42, 0.4), (x, yc + 0.75, 3.75), bevel=0.01)
            ob.finish()


def task_lights(m):
    c = C.col("lights")
    # CNC front wash lights
    for i, y in enumerate((-8.5, -3.0, 2.5, 8.0)):
        C.area_light(f"LGT_CNC_Front_{i}", (7.35, y, 3.55), (0.7, 1.6), 55,
                     color=(1.0, 0.93, 0.82), rot=(0, -DEG(90), 0), collection=c, size_y=1.6)
    # rack wash lights
    for i, y in enumerate((-5.5, 0.0, 5.5)):
        C.area_light(f"LGT_Rack_Wash_{i}", (-8.55, y, 3.6), (0.65, 2.6), 45,
                     color=(1.0, 0.94, 0.84), rot=(0, DEG(90), 0), collection=c, size_y=2.6)
    # station task light strip above the left tables
    for i, y in enumerate((-8.5, 1.5, 6.5)):
        C.area_light(f"LGT_Station_{i}", (-2.7, y, 3.1), (0.25, 0.9), 35,
                     color=(1.0, 0.95, 0.86), collection=c, size_y=0.9)


def adjust_view_cameras():
    cams = {
        "CAM_View_CNC": ((-5.4, -6.8, 2.7), (8.9, 1.6, 1.35), 30.0),
        "CAM_View_Robot": ((2.4, 9.2, 2.8), (8.6, 14.2, 1.2), 30.0),
        "CAM_View_Storage": ((2.1, 4.7, 2.0), (-9.9, -1.8, 2.1), 30.0),
        "CAM_View_Logistics": ((3.9, -9.2, 2.4), (-7.0, -17.2, 0.9), 28.0),
    }
    for name, (loc, target, lens) in cams.items():
        ob = bpy.data.objects.get(name)
        if not ob:
            continue
        ob.location = loc
        direction = Vector(target) - Vector(loc)
        ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        ob.data.lens = lens


def move_line_board():
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_LineBoard") and "Rods" not in ob.name:
            ob.location.z += 0.22


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = mats()
    kpi_legibility(m)
    rack_infill(m)
    task_lights(m)
    adjust_view_cameras()
    move_line_board()
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
