"""Stage 2 — conveyor line, engine blocks, overhead light gantry + LED fixtures."""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def get_mat(name, fallback):
    return bpy.data.materials.get(name) or fallback


def materials():
    m = {
        "galv": bpy.data.materials.get("M_Steel_Galv") or C.mat_metal_noise(
            "M_Steel_Galv", (0.42, 0.45, 0.47), (0.55, 0.58, 0.60),
            metallic=0.85, rough_a=0.28, rough_b=0.46, scale=7, bump=0.05),
        "blue": bpy.data.materials.get("M_Industrial_Blue") or C.mat(
            "M_Industrial_Blue", (0.028, 0.105, 0.30), metallic=0.25, rough=0.38),
        "blue_light": bpy.data.materials.get("M_Blue_Light") or C.mat(
            "M_Blue_Light", (0.045, 0.23, 0.52), metallic=0.15, rough=0.42),
        "struct": bpy.data.materials.get("M_Steel_Struct") or C.mat_metal_noise(
            "M_Steel_Struct", (0.045, 0.055, 0.065), (0.085, 0.095, 0.11),
            metallic=0.7, rough_a=0.42, rough_b=0.6, scale=4, bump=0.04),
        "white": bpy.data.materials.get("M_Steel_White") or C.mat_noise(
            "M_Steel_White", (0.56, 0.58, 0.60), (0.66, 0.68, 0.70),
            metallic=0.3, rough_a=0.3, rough_b=0.45, scale=5, bump=0.03),
        "yellow": bpy.data.materials.get("M_Safety_Yellow") or C.mat(
            "M_Safety_Yellow", (0.72, 0.44, 0.03), metallic=0.2, rough=0.45),
        "aluminum": C.mat_metal_noise("M_Aluminum_Cast", (0.50, 0.52, 0.53), (0.66, 0.68, 0.69),
                                      metallic=0.88, rough_a=0.26, rough_b=0.46, scale=8, bump=0.08),
        "engine_dark": C.mat_noise("M_Engine_Dark", (0.035, 0.038, 0.042), (0.075, 0.078, 0.085),
                                   metallic=0.35, rough_a=0.35, rough_b=0.55, scale=6, bump=0.05),
        "rubber": C.mat("M_Rubber_Black", (0.012, 0.012, 0.014), metallic=0.0, rough=0.82),
        "wood": C.mat_noise("M_Wood_Pallet", (0.19, 0.11, 0.05), (0.30, 0.20, 0.10),
                            metallic=0.0, rough_a=0.6, rough_b=0.8, scale=8, bump=0.1),
        "led": C.mat_emit("M_LED_Conveyor", (1.0, 0.965, 0.90), 9.0),
        "sheet_blue": C.mat("M_Blue_Screen", (0.02, 0.08, 0.18), metallic=0.3, rough=0.35),
    }
    return m


def build_conveyor(m):
    c = C.col("conveyor")
    # rollers (one joined mesh, galvanized)
    rb = C.MeshBuilder("SM_Conveyor_Rollers", m["galv"], c)
    y0, y1, pitch = -14.95, 12.45, 0.115
    n = int((y1 - y0) / pitch) + 1
    for i in range(n):
        y = y0 + i * pitch
        rb.cyl(0.040, 1.04, (0, y, 0.84), axis="X", segments=12)
    rb.finish(smooth=True)

    # frame, legs, braces
    fb = C.MeshBuilder("SM_Conveyor_Frame", m["galv"], c)
    for sx in (-1, 1):
        fb.box((0.075, 27.5, 0.15), (sx * 0.545, -1.25, 0.885), bevel=0.008)
        fb.box((0.05, 27.5, 0.05), (sx * 0.545, -1.25, 0.30))
    for i in range(12):
        y = -15.0 + i * 2.5
        for sx in (-1, 1):
            fb.box((0.055, 0.055, 0.80), (sx * 0.52, y, 0.40))
            fb.box((0.16, 0.16, 0.02), (sx * 0.52, y, 0.01))
        fb.box((1.12, 0.06, 0.06), (0, y, 0.30))
        if i < 11:
            y2 = y + 2.5
            fb.beam((0.545, y, 0.31), (-0.545, y2, 0.80), 0.035, 0.035)
            fb.beam((-0.545, y, 0.31), (0.545, y2, 0.80), 0.035, 0.035)
    fb.finish()

    # yellow edge trim strips
    trim = C.MeshBuilder("SM_Conveyor_Trim", m["yellow"], c)
    for sx in (-1, 1):
        trim.box((0.03, 27.5, 0.03), (sx * 0.585, -1.25, 0.965))
    trim.finish()

    # end stops + control box
    eb = C.MeshBuilder("SM_Conveyor_EndStops", m["blue"], c)
    eb.box((1.2, 0.07, 0.28), (0, 12.58, 0.90), bevel=0.01)
    eb.finish()
    cb = C.MeshBuilder("SM_Conveyor_Control", m["struct"], c)
    cb.box((0.34, 0.24, 0.46), (0.82, 11.9, 0.62), bevel=0.02)
    cb.finish()
    btn = C.MeshBuilder("SM_Conveyor_Control_Buttons", m["yellow"], c)
    btn.cyl(0.045, 0.03, (0.82, 11.77, 0.72), axis="Y", segments=12)
    btn.finish(smooth=True)
    estop = C.MeshBuilder("SM_Conveyor_EStop", C.mat_emit("M_EStop_Red", (0.8, 0.02, 0.01), 1.5), c)
    estop.cyl(0.055, 0.05, (0.82, 11.77, 0.56), axis="Y", segments=16)
    estop.finish(smooth=True)


def build_engine(m):
    """One V8-ish engine block assembly; returns the joined object at local origin."""
    parts = []
    al = m["aluminum"]
    dk = m["engine_dark"]
    rub = m["rubber"]
    wood = m["wood"]
    c = C.col("conveyor")
    tmp = C.col("helpers")

    def P(name, builder, mat, smooth=False):
        ob = builder.finish(smooth=smooth, name=name)
        parts.append(ob)
        return ob

    # skid
    P("E_Skid", C.MeshBuilder("E_Skid", wood, tmp).box((0.98, 0.84, 0.10), (0, 0, 0.05), bevel=0.01), wood)
    # crankcase / block
    P("E_Block", C.MeshBuilder("E_Block", al, tmp).box((0.56, 0.84, 0.36), (0, 0, 0.30), bevel=0.035), al)
    P("E_OilPan", C.MeshBuilder("E_OilPan", dk, tmp).box((0.44, 0.68, 0.12), (0, 0, 0.17), bevel=0.02), dk)
    # V banks
    for sx in (-1, 1):
        P(f"E_Bank_{sx}", C.MeshBuilder(f"E_Bank_{sx}", al, tmp).box(
            (0.30, 0.80, 0.22), (sx * 0.13, 0, 0.56), rot=(0, sx * DEG(-32), 0), bevel=0.02), al)
        # valve cover
        P(f"E_Cover_{sx}", C.MeshBuilder(f"E_Cover_{sx}", dk, tmp).box(
            (0.24, 0.84, 0.10), (sx * 0.235, 0, 0.69), rot=(0, sx * DEG(-32), 0), bevel=0.025), dk)
    # intake manifold and throttle body
    P("E_Intake", C.MeshBuilder("E_Intake", dk, tmp).box((0.20, 0.62, 0.16), (0, 0, 0.70), bevel=0.03), dk)
    P("E_Throttle", C.MeshBuilder("E_Throttle", al, tmp).cyl(0.055, 0.09, (0, -0.36, 0.70), axis="Y", segments=16),
      al, smooth=True)
    # timing cover + crank pulley + accessory
    P("E_Timing", C.MeshBuilder("E_Timing", al, tmp).box((0.48, 0.09, 0.46), (0, -0.46, 0.46), bevel=0.02), al)
    P("E_Pulley", C.MeshBuilder("E_Pulley", dk, tmp).cyl(0.11, 0.07, (0, -0.53, 0.40), axis="Y", segments=20), dk, True)
    P("E_Pulley_Hub", C.MeshBuilder("E_Pulley_Hub", al, tmp).cyl(0.045, 0.10, (0, -0.55, 0.40), axis="Y", segments=14), al, True)
    P("E_Alt", C.MeshBuilder("E_Alt", al, tmp).cyl(0.07, 0.15, (0.31, -0.28, 0.46), axis="X", segments=16), al, True)
    # exhaust logs
    for sx in (-1, 1):
        P(f"E_Exhaust_{sx}", C.MeshBuilder(f"E_Exhaust_{sx}", dk, tmp).cyl(
            0.045, 0.62, (sx * 0.32, 0.02, 0.40), axis="Y", segments=12), dk, True)
    # flywheel
    P("E_Flywheel", C.MeshBuilder("E_Flywheel", al, tmp).cyl(0.17, 0.05, (0, 0.485, 0.38), axis="Y", segments=24), al, True)
    # mounts
    for sy in (-1, 1):
        P(f"E_Mount_{sy}", C.MeshBuilder(f"E_Mount_{sy}", dk, tmp).box((0.72, 0.08, 0.08), (0, sy * 0.38, 0.16)), dk)
    # valve cover bolt details
    bb = C.MeshBuilder("E_Bolts", al, tmp)
    for sx in (-1, 1):
        for i in range(4):
            y = -0.30 + i * 0.20
            bb.cyl(0.014, 0.035, (sx * 0.30, y, 0.735), axis="Z", segments=8)
    P("E_Bolts", bb, al, smooth=True)

    ob = C.join_objs(parts, "SM_Engine_Block", c)
    # remove helper leftovers
    for leftover in list(bpy.data.collections["REF_Helpers"].objects):
        bpy.data.objects.remove(leftover, do_unlink=True)
    return ob


def place_engines(m):
    src = build_engine(m)
    c = C.col("conveyor")
    ys = [-12.7, -10.3, -7.9, -5.5, -3.1, 0.5, 2.9, 5.3, 7.7, 10.1]
    rng = random.Random(7)
    for i, y in enumerate(ys):
        ob = src if i == 0 else bpy.data.objects.new(f"SM_Engine_{i + 1:02d}", src.data)
        if ob is not src:
            c.objects.link(ob)
        ob.location = (rng.uniform(-0.06, 0.06), y, 0.878)
        ob.rotation_euler = (0, 0, DEG(rng.uniform(-9, 9)))
        if i == 0:
            ob.name = "SM_Engine_01"


def build_gantry(m):
    c = C.col("conveyor")
    g = C.MeshBuilder("SM_LightGantry", m["white"], c)
    ys = (-15.2, -9, -3, 3, 9, 12)
    for y in ys:
        for sx in (-1, 1):
            g.box((0.09, 0.09, 4.25), (sx * 1.85, y, 2.125), bevel=0.008)
            g.box((0.28, 0.28, 0.05), (sx * 1.85, y, 0.025), bevel=0.008)
        g.box((3.8, 0.09, 0.09), (0, y, 4.25), bevel=0.006)
    for sx in (-1, 1):
        g.beam((sx * 1.85, -15.2, 4.25), (sx * 1.85, 12.05, 4.25), 0.08, 0.08)
    # fixture crossbars + drop rods
    fy = [-13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5]
    for y in fy:
        g.box((3.78, 0.055, 0.055), (0, y, 4.22))
        for xx in (-0.14, 0.14):
            g.box((0.02, 0.02, 0.24), (xx, y, 4.08))
    g.finish()

    hs = C.MeshBuilder("SM_LED_Housings", m["white"], c)
    tu = C.MeshBuilder("SM_LED_Tubes", m["led"], c)
    for y in fy:
        hs.box((0.12, 2.3, 0.055), (0, y, 3.955), bevel=0.006)
        tu.cyl(0.023, 2.08, (0, y, 3.925), axis="Y", segments=12)
    hs.finish()
    tu.finish(smooth=True)


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = materials()
    build_conveyor(m)
    place_engines(m)
    build_gantry(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
