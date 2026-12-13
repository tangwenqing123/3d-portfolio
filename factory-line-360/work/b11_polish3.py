"""Stage 11 - rack density, tool-board stands, engine detail kits, minor fixes."""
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
    return {
        "galv": bpy.data.materials.get("M_Steel_Galv"),
        "struct": bpy.data.materials.get("M_Steel_Struct"),
        "tote": bpy.data.materials.get("M_Tote_Blue"),
        "cardboard": bpy.data.materials.get("M_Cardboard"),
        "aluminum": bpy.data.materials.get("M_Aluminum_Cast"),
        "engine_dark": bpy.data.materials.get("M_Engine_Dark"),
        "rubber": bpy.data.materials.get("M_Rubber_Black"),
        "red": bpy.data.materials.get("M_Fire_Red"),
    }


def rack_density():
    c = C.col("storage")
    tpl = bpy.data.objects.get("SM_Tote_Blue_Template")
    if not tpl:
        return
    rng = random.Random(31)
    x_front, x_back = -9.65, -10.75
    y0 = -9.6
    for bi in range(6):
        yc = y0 + 1.25 + bi * 2.5
        for li, z in enumerate((0.33, 1.48, 2.63)):
            for row, x in ((0, x_front), (1, x_back)):
                if (bi + li + row) % 4 == 2:
                    continue
                ob = bpy.data.objects.new(f"SM_Rack_ToteTop_{bi}_{li}_{row}", tpl.data)
                c.objects.link(ob)
                ob.location = (x, yc + rng.uniform(-0.05, 0.05), z + 0.018 + 0.245)
    # cartons across the whole top level
    for bi in range(6):
        yc = y0 + 1.25 + bi * 2.5
        for row, x in ((0, x_front), (1, x_back)):
            ob = C.MeshBuilder(f"SM_Rack_Box3_{bi}_{row}", mats()["cardboard"], c)
            ob.box((0.52, 0.44, 0.42), (x, yc - 0.55, 3.76), bevel=0.01)
            ob.finish()


def tool_board_stands(m):
    c = C.col("stations")
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -1.0)):
            x = side * 3.05
            post = C.MeshBuilder(f"SM_ToolBoard_Stand_{side}_{i}", m["struct"], c)
            for dy in (-0.42, 0.42):
                post.box((0.04, 0.04, 1.42), (x, y + dy, 0.71))
                post.box((0.18, 0.18, 0.03), (x, y + dy, 0.015))
            post.box((0.04, 0.9, 0.04), (x, y, 0.2))
            post.finish()


def engine_details(m):
    engines = sorted([ob for ob in bpy.data.objects if ob.name.startswith("SM_Engine_")],
                     key=lambda o: o.location.y)
    if not engines:
        return
    c = C.col("conveyor")
    al, dk, rub = m["aluminum"], m["engine_dark"], m["rubber"]
    A = C.MeshBuilder("SM_EngineDetail_Src_Al", al, c)
    D = C.MeshBuilder("SM_EngineDetail_Src_Dk", dk, c)
    R = C.MeshBuilder("SM_EngineDetail_Src_Rubber", rub, c)
    # intake runners
    for sy in (-1, 1):
        for y in (-0.30, -0.10, 0.10, 0.30):
            A.tube((sy * 0.10, y, 0.695), (sy * 0.20, y, 0.590), 0.026, segments=8)
    # exhaust runners
    for sy in (-1, 1):
        for y in (-0.26, 0.0, 0.26):
            D.tube((sy * 0.27, y, 0.50), (sy * 0.365, y, 0.40), 0.030, segments=8)
    # block side ribs
    for sy in (-1, 1):
        for z in (0.22, 0.31, 0.40):
            A.beam((sy * 0.285, -0.34, z), (sy * 0.285, 0.34, z), 0.018, 0.035)
    # accessory pulleys + belt ring
    A.cyl(0.055, 0.05, (0.16, -0.47, 0.50), axis="Y", segments=12)
    A.cyl(0.045, 0.045, (0.235, -0.43, 0.44), axis="Y", segments=12)
    R.cyl(0.096, 0.018, (0.0, -0.487, 0.36), axis="Y", segments=20)
    # timing cover detail
    D.box((0.40, 0.015, 0.36), (0, -0.508, 0.46), bevel=0.005)
    # head ribs on the banks
    for sy in (-1, 1):
        for i in range(3):
            A.box((0.22, 0.012, 0.035), (sy * 0.235, -0.25 + i * 0.25, 0.755),
                  rot=(0, sy * DEG(-32), 0))
    src_al = A.finish(smooth=True)
    src_dk = D.finish(smooth=True)
    src_rub = R.finish(smooth=True)
    for i, eng in enumerate(engines):
        for tag, src in (("Al", src_al), ("Dk", src_dk), ("Rubber", src_rub)):
            ob = bpy.data.objects.new(f"SM_EngineDetail_{i + 1:02d}_{tag}", src.data)
            c.objects.link(ob)
            ob.location = eng.location
            ob.rotation_euler = eng.rotation_euler
    for src in (src_al, src_dk, src_rub):
        bpy.data.objects.remove(src, do_unlink=True)


def extinguishers(m):
    c = C.col("equipment")
    # remove west-side ones embedded in the rack
    for name in ("SM_Extinguisher_-10.6_4.0", "SM_Extinguisher_-10.6_-10.0"):
        ob = bpy.data.objects.get(name)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)
    for i, (x, y) in enumerate(((-10.55, 7.4), (-10.55, -12.4))):
        ext = C.MeshBuilder(f"SM_Extinguisher_W{i}", m["red"], c)
        ext.cyl(0.085, 0.55, (x, y, 0.275), axis="Z", segments=12)
        ext.cyl(0.035, 0.10, (x, y, 0.585), axis="Z", segments=8)
        ext.finish(smooth=True)


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = mats()
    rack_density()
    tool_board_stands(m)
    engine_details(m)
    extinguishers(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
