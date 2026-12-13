"""Stage 4 — CNC equipment area, robot cell, pallet racks, logistics zone,
control room, KPI wall and signage."""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def mats():
    m = {
        "galv": bpy.data.materials.get("M_Steel_Galv") or C.mat_metal_noise(
            "M_Steel_Galv", (0.42, 0.45, 0.47), (0.55, 0.58, 0.60),
            metallic=0.85, rough_a=0.28, rough_b=0.46, scale=7, bump=0.05),
        "white": bpy.data.materials.get("M_Steel_White") or C.mat_noise(
            "M_Steel_White", (0.56, 0.58, 0.60), (0.66, 0.68, 0.70),
            metallic=0.3, rough_a=0.3, rough_b=0.45, scale=5, bump=0.03),
        "struct": bpy.data.materials.get("M_Steel_Struct") or C.mat_metal_noise(
            "M_Steel_Struct", (0.045, 0.055, 0.065), (0.085, 0.095, 0.11),
            metallic=0.7, rough_a=0.42, rough_b=0.6, scale=4, bump=0.04),
        "blue": bpy.data.materials.get("M_Industrial_Blue") or C.mat(
            "M_Industrial_Blue", (0.028, 0.105, 0.30), metallic=0.25, rough=0.38),
        "blue_light": bpy.data.materials.get("M_Blue_Light") or C.mat(
            "M_Blue_Light", (0.045, 0.23, 0.52), metallic=0.15, rough=0.42),
        "yellow": bpy.data.materials.get("M_Safety_Yellow") or C.mat(
            "M_Safety_Yellow", (0.72, 0.44, 0.03), metallic=0.2, rough=0.45),
        "rubber": bpy.data.materials.get("M_Rubber_Black") or C.mat(
            "M_Rubber_Black", (0.012, 0.012, 0.014), metallic=0.0, rough=0.82),
        "aluminum": bpy.data.materials.get("M_Aluminum_Cast") or C.mat_metal_noise(
            "M_Aluminum_Cast", (0.50, 0.52, 0.53), (0.66, 0.68, 0.69),
            metallic=0.88, rough_a=0.26, rough_b=0.46, scale=8, bump=0.08),
        "tote": bpy.data.materials.get("M_Tote_Blue") or C.mat(
            "M_Tote_Blue", (0.025, 0.12, 0.33), metallic=0.05, rough=0.42),
        "screen_dash": bpy.data.materials.get("M_Screen_Dashboard") or C.mat_screen(
            "M_Screen_Dashboard", "dashboard", seed=3),
        "skin": bpy.data.materials["M_Skin"] if bpy.data.materials.get("M_Skin") else C.mat(
            "M_Skin", (0.52, 0.38, 0.29), rough=0.55),
        "machine_body": bpy.data.materials.get("M_Machine_Body") or C.mat_noise(
            "M_Machine_Body", (0.55, 0.56, 0.53), (0.66, 0.67, 0.63),
            metallic=0.2, rough_a=0.28, rough_b=0.42, scale=6, bump=0.02),
        "machine_dark": bpy.data.materials.get("M_Machine_Dark") or C.mat(
            "M_Machine_Dark", (0.055, 0.06, 0.065), metallic=0.45, rough=0.38),
        "machine_glass": bpy.data.materials.get("M_Machine_Glass") or C.mat(
            "M_Machine_Glass", (0.008, 0.012, 0.016), metallic=0.35, rough=0.10),
        "robot": bpy.data.materials.get("M_Robot_Orange") or C.mat(
            "M_Robot_Orange", (0.60, 0.13, 0.015), metallic=0.25, rough=0.36),
        "fence": bpy.data.materials.get("M_Fence_Yellow") or C.mat(
            "M_Fence_Yellow", (0.60, 0.36, 0.02), metallic=0.2, rough=0.42),
        "cardboard": bpy.data.materials.get("M_Cardboard") or C.mat_noise(
            "M_Cardboard", (0.26, 0.16, 0.07), (0.34, 0.22, 0.10),
            metallic=0.0, rough_a=0.7, rough_b=0.88, scale=10, bump=0.08),
        "wood": bpy.data.materials.get("M_Wood_Pallet") or C.mat_noise(
            "M_Wood_Pallet", (0.19, 0.11, 0.05), (0.30, 0.20, 0.10),
            metallic=0.0, rough_a=0.6, rough_b=0.8, scale=8, bump=0.1),
        "wrap": bpy.data.materials.get("M_Stretch_Wrap") or C.mat(
            "M_Stretch_Wrap", (0.60, 0.62, 0.63), metallic=0.0, rough=0.3),
        "agv_dark": bpy.data.materials.get("M_AGV_Dark") or C.mat(
            "M_AGV_Dark", (0.015, 0.02, 0.028), metallic=0.4, rough=0.35),
        "agv_led": bpy.data.materials.get("M_AGV_LED") or C.mat_emit(
            "M_AGV_LED", (0.10, 0.55, 1.0), 6.0),
        "duct": bpy.data.materials.get("M_Duct_Gray") or C.mat_noise(
            "M_Duct_Gray", (0.20, 0.21, 0.22), (0.30, 0.31, 0.32),
            metallic=0.55, rough_a=0.4, rough_b=0.55, scale=4, bump=0.03),
        "pipe_blue": bpy.data.materials.get("M_Air_Pipe_Blue") or C.mat(
            "M_Air_Pipe_Blue", (0.03, 0.15, 0.4), metallic=0.3, rough=0.35),
        "sign_text": bpy.data.materials.get("M_Sign_Text") or C.mat_emit(
            "M_Sign_Text", (0.9, 0.95, 1.0), 1.4),
        "sign_plate": bpy.data.materials.get("M_Sign_Plate") or C.mat(
            "M_Sign_Plate", (0.012, 0.05, 0.12), metallic=0.3, rough=0.35),
        "exit": bpy.data.materials.get("M_Exit_Sign") or C.mat_emit(
            "M_Exit_Sign", (0.1, 0.9, 0.35), 3.0),
        "red": bpy.data.materials.get("M_Fire_Red") or C.mat(
            "M_Fire_Red", (0.42, 0.015, 0.01), metallic=0.2, rough=0.4),
        "paper": bpy.data.materials.get("M_Paper_White") or C.mat(
            "M_Paper_White", (0.72, 0.72, 0.70), metallic=0.0, rough=0.65),
        "glass": bpy.data.materials.get("M_Glass_Clear") or C.mat(
            "M_Glass_Clear", (0.55, 0.62, 0.68), metallic=0.0, rough=0.06),
    }
    return m


# ---------------------------------------------------------------------------
def sign_wall(m, name, body, w, h, z, face, loc_a, size, plate_m=None, text_m=None):
    """Flat wall sign. face E/W/N/S; loc_a = wall coordinate along the face."""
    plate_m = plate_m or m["sign_plate"]
    text_m = text_m or m["sign_text"]
    plate = C.MeshBuilder(name, plate_m, C.col("signage"))
    if face in ("E", "W"):
        wall = 11.0 if face == "E" else -11.0
        x = wall - (0.015 if face == "E" else -0.015) * 0
        plate.box((0.06, w, h), (wall - (0.01 if face == "E" else -0.01), loc_a, z))
        tx = wall - (0.045 if face == "E" else -0.045)
    else:
        wall = 19.0 if face == "N" else -19.0
        plate.box((w, 0.06, h), (loc_a, wall - (0.01 if face == "N" else -0.01), z))
        tx = wall - (0.045 if face == "N" else -0.045)
    plate.finish()
    if face == "E":
        rot, zax = (DEG(90), 0, -DEG(90)), 0
    elif face == "W":
        rot = (DEG(90), 0, DEG(90))
    elif face == "N":
        rot = (DEG(90), 0, 0)
    else:
        rot = (DEG(90), 0, DEG(180))
    if face in ("E", "W"):
        C.text_obj(name + "_Text", body, size, (tx, loc_a, z), text_m, C.col("signage"), rot=rot)
    else:
        C.text_obj(name + "_Text", body, size, (loc_a, tx, z), text_m, C.col("signage"), rot=rot)


def build_cnc(m):
    c = C.col("equipment")
    ys = [-8.5, -3.0, 2.5, 8.0]
    for i, y in enumerate(ys):
        x = 9.35
        n = f"SM_CNC_{i + 1:02d}"
        body = C.MeshBuilder(n + "_Body", m["machine_body"], c)
        body.box((1.5, 2.8, 0.18), (x, y, 0.09), bevel=0.02)
        body.box((1.3, 2.6, 2.2), (x, y, 1.28), bevel=0.04)
        body.box((1.24, 2.5, 0.12), (x, y, 2.44), bevel=0.02)
        body.finish()
        dark = C.MeshBuilder(n + "_Dark", m["machine_dark"], c)
        # front window + door frame (front is -X)
        dark.box((0.05, 1.5, 1.05), (x - 0.66, y, 1.62))
        # side service panels
        dark.box((1.34, 0.05, 1.6), (x, y - 1.31, 1.35))
        dark.box((1.34, 0.05, 1.6), (x, y + 1.31, 1.35))
        # top cap HVAC
        dark.box((0.8, 1.6, 0.18), (x, y, 2.58))
        # chip bin
        dark.box((0.7, 0.6, 0.32), (x + 0.9, y + 1.2, 0.16))
        dark.finish()
        glass = C.MeshBuilder(n + "_Glass", m["machine_glass"], c)
        glass.box((0.02, 1.36, 0.92), (x - 0.685, y, 1.62))
        glass.finish()
        blue = C.MeshBuilder(n + "_Blue", m["blue"], c)
        blue.box((0.045, 1.55, 0.10), (x - 0.675, y, 1.05))
        blue.box((0.045, 0.12, 1.0), (x - 0.675, y - 0.72, 1.62))
        blue.box((0.045, 0.12, 1.0), (x - 0.675, y + 0.72, 1.62))
        # control pedestal
        blue.box((0.42, 0.5, 0.92), (x - 1.0, y - 0.95, 0.61), bevel=0.02)
        blue.finish()
        scr = C.MeshBuilder(n + "_ControlScreen", m["machine_dark"], c)
        scr.box((0.05, 0.5, 0.34), (x - 1.02, y - 0.95, 1.22), bevel=0.01)
        scr.cyl(0.026, 0.35, (x - 1.02, y - 0.95, 1.0), axis="Z", segments=8)
        scr.finish()
        C.plane(n + "_ControlUI", 0.44, 0.29, (x - 1.048, y - 0.95, 1.22), m["screen_dash"], c,
                rot=(0, -DEG(90), 0))
        beacon = C.MeshBuilder(n + "_Beacon", bpy.data.materials.get("M_Andon_Amber") or C.mat_emit(
            "M_Andon_Amber", (1.0, 0.45, 0.02), 1.5), c)
        beacon.cyl(0.055, 0.12, (x - 0.35, y - 1.1, 2.55), axis="Z", segments=12)
        beacon.finish(smooth=True)
        # feed/pipe to wall
        pipe = C.MeshBuilder(n + "_Pipe", m["galv"], c)
        pipe.cyl(0.045, 1.1, (10.0, y + 0.9, 2.75), axis="X", segments=10)
        pipe.cyl(0.045, 1.2, (10.5, y + 0.9, 3.25), axis="Z", segments=10)
        pipe.finish(smooth=True)
        # id plate
        txt = C.text_obj(n + "_ID", f"CNC-{i + 1:02d}", 0.12, (x - 0.68, y + 1.0, 2.2),
                         m["sign_text"], C.col("equipment"),
                         rot=(DEG(90), 0, -DEG(90)))

    sign_wall(m, "SIG_CNC_Equipment", "CNC MACHINING CELL", 0.7, 5.0, 3.2, "E", 0.0, 0.26)


def build_robot_cell(m):
    c = C.col("equipment")
    cx, cy = 8.6, 14.2
    # safety fence
    fence = C.MeshBuilder("SM_RobotCell_Fence", m["fence"], c)
    for dx in (-1.8, 1.8):
        for dy in (-1.6, 1.6):
            fence.box((0.06, 0.06, 1.9), (cx + dx, cy + dy, 0.95))
    for dy in (-1.6, 1.6):
        fence.box((3.6, 0.05, 0.06), (cx, cy + dy, 1.9))
        fence.box((3.6, 0.05, 0.06), (cx, cy + dy, 1.35))
    for dx in (-1.8, 1.8):
        fence.box((0.05, 3.2, 0.06), (cx + dx, cy, 1.9))
        fence.box((0.05, 3.2, 0.06), (cx + dx, cy, 1.35))
    # gate opening on west side
    fence.finish()
    # robot base + arm
    rob = C.MeshBuilder("SM_Robot_Arm", m["robot"], c)
    rob.cyl(0.42, 0.25, (cx, cy, 0.125), axis="Z", segments=24)
    rob.cyl(0.30, 0.55, (cx, cy, 0.55), axis="Z", segments=18)
    rob.sphere(0.26, (cx, cy - 0.05, 0.95), segs=16, rings=10)
    # link 1 up-forward
    rob.beam((cx, cy - 0.05, 1.0), (cx - 0.1, cy - 0.85, 1.65), 0.16, 0.2)
    rob.sphere(0.17, (cx - 0.1, cy - 0.85, 1.68), segs=12, rings=8)
    # forearm forward-down
    rob.beam((cx - 0.1, cy - 0.85, 1.7), (cx - 0.15, cy - 1.55, 1.35), 0.12, 0.14)
    rob.sphere(0.11, (cx - 0.15, cy - 1.58, 1.32), segs=12, rings=8)
    rob.cyl(0.06, 0.16, (cx - 0.15, cy - 1.62, 1.26), axis="Z", segments=10)
    rob.finish(smooth=True)
    ctl = C.MeshBuilder("SM_Robot_Controller", m["machine_body"], c)
    ctl.box((0.55, 0.45, 1.1), (cx + 1.35, cy + 1.2, 0.55), bevel=0.02)
    ctl.finish()
    ctl2 = C.MeshBuilder("SM_Robot_Controller_Dark", m["machine_dark"], c)
    ctl2.box((0.5, 0.4, 0.3), (cx + 1.35, cy + 1.2, 1.2))
    ctl2.finish()


def build_racks(m):
    c = C.col("storage")
    tpl = bpy.data.objects.get("SM_Tote_Blue_Template")
    x_front, x_back = -9.65, -10.75
    y0, y1 = -9.6, 5.4
    levels = [0.33, 1.48, 2.63, 3.55]
    frames = C.MeshBuilder("SM_Rack_Uprights", m["blue"], c)
    for i in range(7):
        y = y0 + i * 2.5
        for x in (x_front, x_back):
            frames.box((0.09, 0.09, 3.9), (x, y, 1.95))
        frames.box((1.24, 0.06, 0.06), (x_front - 0.55, y, 3.85))
    frames.finish()
    beams = C.MeshBuilder("SM_Rack_Beams", m["galv"], c)
    for z in (0.30, 1.45, 2.60, 3.52):
        for x in (x_front, x_back):
            beams.beam((x, y0, z), (x, y1, z), 0.06, 0.11)
    for z in (0.33, 1.48, 2.63):
        beams.box((1.06, y1 - y0, 0.035), ((x_front + x_back) / 2, (y0 + y1) / 2, z))
    beams.finish()

    rng = random.Random(11)
    if tpl:
        for li, z in enumerate(levels[:3]):
            for bi in range(6):
                y = y0 + 1.25 + bi * 2.5
                for row, x in ((0, x_front), (1, x_back)):
                    if (li + bi + row) % 5 == 3:
                        continue
                    ob = bpy.data.objects.new(f"SM_Rack_Tote_{li}_{bi}_{row}", tpl.data)
                    c.objects.link(ob)
                    ob.location = (x, y + rng.uniform(-0.15, 0.15), z + 0.018)
                    ob.rotation_euler = (0, 0, rng.uniform(-0.08, 0.08))
    # boxes on top level
    box_m = m["cardboard"]
    for bi in range(6):
        for row, x in ((0, x_front), (1, x_back)):
            if (bi + row) % 3 == 2:
                continue
            b = C.MeshBuilder(f"SM_Rack_Box_{bi}_{row}", box_m, c)
            y = y0 + 1.3 + bi * 2.5 + rng.uniform(-0.2, 0.2)
            b.box((0.55, 0.42, 0.42), (x, y, 3.55 + 0.21), bevel=0.01)
            b.finish()
            lab = C.plane(f"SM_Rack_Label_{bi}_{row}", 0.3, 0.16, (x + 0.281, y, 3.78),
                          m["paper"], c, rot=(0, DEG(90), 0))

    # compressed air line + drops along west wall
    air = C.MeshBuilder("SM_AirLine_West", m["pipe_blue"], c)
    air.cyl(0.065, 28.6, (-10.5, -2.0, 4.35), axis="Y", segments=14)
    for y in (-12.0, -6.0, 0.0, 6.0, 12.0):
        air.cyl(0.045, 0.9, (-10.5, y, 3.92), axis="Z", segments=10)
        air.box((0.3, 0.18, 0.14), (-10.5, y, 3.4))
        air.cyl(0.09, 0.05, (-10.35, y, 3.47), axis="X", segments=12)
    air.finish(smooth=True)


def build_logistics(m):
    c = C.col("logistics")
    # pallets + boxes
    pallets = C.MeshBuilder("SM_Pallets", m["wood"], c)
    stack_xy = [(-7.4, -15.9), (5.8, -16.8), (-2.2, -17.4), (7.2, -13.8)]
    for (x, y) in stack_xy:
        for layer in range(2):
            z0 = 0.02 + layer * 0.15
            for k in range(3):
                pallets.box((1.18, 0.12, 0.025), (x, y - 0.42 + k * 0.42, z0 + 0.135))
            for k in range(3):
                pallets.box((0.10, 0.95, 0.10), (x - 0.5 + k * 0.5, y, z0 + 0.06))
            for k in range(3):
                pallets.box((1.18, 0.12, 0.02), (x, y - 0.42 + k * 0.42, z0 + 0.011))
    pallets.finish()
    boxm = m["cardboard"]
    wrapm = m["wrap"]
    boxes = C.MeshBuilder("SM_Logistics_Cartons", boxm, c)
    for i, (x, y) in enumerate(stack_xy):
        if i == 3:
            continue
        for layer in range(2):
            for k in range(2):
                boxes.box((0.52, 0.56, 0.42), (x - 0.28 + k * 0.56, y, 0.33 + layer * 0.42), bevel=0.02)
    boxes.finish()
    wraps = C.MeshBuilder("SM_Logistics_Wrapped", wrapm, c)
    for layer in range(3):
        wraps.box((1.1, 0.98, 0.36), (7.2, -13.8, 0.49 + layer * 0.36), bevel=0.03)
    wraps.finish()
    # stretch straps
    strap = C.MeshBuilder("SM_Logistics_Straps", m["blue_light"], c)
    for z in (0.55, 1.0, 1.45):
        strap.box((1.12, 1.0, 0.03), (7.2, -13.8, z + 0.15))
    strap.finish()

    # AGV
    ax, ay = -5.6, -13.9
    agv = C.MeshBuilder("SM_AGV", m["agv_dark"], c)
    agv.box((1.55, 1.05, 0.30), (ax, ay, 0.26), bevel=0.06)
    for lx in (-0.6, 0.6):
        for ly in (-0.4, 0.4):
            agv.cyl(0.11, 0.08, (ax + lx, ay + ly, 0.11), axis="X", segments=16)
    agv.box((1.2, 0.8, 0.04), (ax, ay, 0.43))
    agv.finish(smooth=False)
    led = C.MeshBuilder("SM_AGV_LED", m["agv_led"], c)
    led.box((1.53, 0.04, 0.035), (ax, ay - 0.51, 0.26))
    led.box((0.04, 1.03, 0.035), (ax - 0.74, ay, 0.26))
    led.box((0.04, 1.03, 0.035), (ax + 0.74, ay, 0.26))
    led.finish()
    agv_top = C.MeshBuilder("SM_AGV_Sensor", m["struct"], c)
    agv_top.cyl(0.07, 0.16, (ax + 0.55, ay + 0.35, 0.53), axis="Z", segments=12)
    agv_top.cyl(0.07, 0.16, (ax - 0.55, ay + 0.35, 0.53), axis="Z", segments=12)
    agv_top.cyl(0.05, 0.1, (ax, ay + 0.4, 0.5), axis="Z", segments=10)
    agv_top.finish(smooth=True)
    # pallet on AGV
    if bpy.data.objects.get("SM_Pallets"):
        pass
    agv_p = C.MeshBuilder("SM_AGV_Pallet", m["wood"], c)
    for k in range(3):
        agv_p.box((0.95, 0.12, 0.03), (ax, ay - 0.3 + k * 0.3, 0.57))
    for k in range(2):
        agv_p.box((0.10, 0.8, 0.14), (ax - 0.35 + k * 0.7, ay, 0.50))
    agv_p.finish()
    agv_b = C.MeshBuilder("SM_AGV_Box", m["cardboard"], c)
    agv_b.box((0.75, 0.65, 0.45), (ax, ay, 0.81), bevel=0.02)
    agv_b.box((0.75, 0.65, 0.28), (ax, ay, 1.175), bevel=0.02)
    agv_b.finish()

    # forklift (parked, facing +Y)
    fx, fy = 7.6, -17.6
    fl = C.MeshBuilder("SM_Forklift_Body", m["blue"], c)
    fl.box((1.15, 1.75, 0.72), (fx, fy, 0.62), bevel=0.05)
    fl.box((1.0, 0.55, 0.5), (fx, fy - 0.9, 1.2), bevel=0.04)   # counterweight
    fl.box((0.65, 0.6, 0.3), (fx, fy + 0.2, 1.02), bevel=0.03)  # seat base
    fl.finish()
    wh = C.MeshBuilder("SM_Forklift_Wheels", m["rubber"], c)
    for lx in (-0.48, 0.48):
        wh.cyl(0.26, 0.2, (fx + lx, fy + 0.65, 0.26), axis="X", segments=16)
        wh.cyl(0.19, 0.17, (fx + lx, fy - 0.72, 0.19), axis="X", segments=14)
    wh.finish(smooth=True)
    mast = C.MeshBuilder("SM_Forklift_Mast", m["struct"], c)
    for lx in (-0.34, 0.34):
        mast.box((0.07, 0.09, 2.7), (fx + lx, fy + 1.02, 1.35))
        mast.box((0.07, 0.09, 2.3), (fx + lx, fy + 0.95, 1.25))
    for z in (0.18, 1.0, 2.0, 2.68):
        mast.box((0.75, 0.06, 0.06), (fx, fy + 1.02, z))
    mast.box((0.14, 1.15, 0.05), (fx - 0.38, fy + 1.6, 0.16))
    mast.box((0.14, 1.15, 0.05), (fx + 0.38, fy + 1.6, 0.16))
    for lx in (-0.45, 0.45):
        for ly in (-0.25, 0.55):
            mast.box((0.05, 0.05, 1.9), (fx + lx, fy + ly, 1.75))
    mast.box((1.0, 0.9, 0.05), (fx, fy + 0.15, 2.72))
    mast.finish()
    seat = C.MeshBuilder("SM_Forklift_Seat", m["rubber"], c)
    seat.box((0.55, 0.5, 0.12), (fx, fy + 0.18, 1.23))
    seat.box((0.55, 0.10, 0.55), (fx, fy - 0.1, 1.55))
    seat.finish()
    beacon = C.MeshBuilder("SM_Forklift_Beacon", bpy.data.materials.get("M_Andon_Amber") or C.mat_emit(
        "M_Andon_Amber", (1.0, 0.45, 0.02), 1.5), c)
    beacon.cyl(0.06, 0.13, (fx, fy + 0.45, 2.80), axis="Z", segments=12)
    beacon.finish(smooth=True)


def build_control_room(m):
    c = C.col("stations")
    x0, x1 = -9.8, -4.9
    y0, y1 = 14.4, 18.5
    h = 3.2
    # solid side walls (west + east) and roof
    walls = C.MeshBuilder("SM_ControlRoom_Walls", m["white"], c)
    walls.box((0.12, y1 - y0, h), (x0, (y0 + y1) / 2, h / 2))
    walls.box((0.12, y1 - y0, h), (x1, (y0 + y1) / 2, h / 2))
    walls.box((x1 - x0, 0.12, h), ((x0 + x1) / 2, y1, h / 2))
    walls.box((x1 - x0, 0.18, 0.16), ((x0 + x1) / 2, (y0 + y1) / 2, 0.08))
    walls.box((x1 - x0 + 0.3, y1 - y0 + 0.3, 0.14), ((x0 + x1) / 2, (y0 + y1) / 2, h + 0.07))
    walls.finish()
    # front glass wall
    gl = C.MeshBuilder("SM_ControlRoom_Glass", m["glass"], c)
    gl.box(((x1 - x0) - 0.3, 0.02, h - 0.35), ((x0 + x1) / 2, y0, h / 2 + 0.17))
    gl.finish()
    # mullions
    mul = C.MeshBuilder("SM_ControlRoom_Mullions", m["blue"], c)
    for x in (x0, x1, (x0 + x1) / 2):
        mul.box((0.10, 0.08, h), (x, y0, h / 2))
    mul.box((x1 - x0, 0.08, 0.12), ((x0 + x1) / 2, y0, 0.09))
    mul.box((x1 - x0, 0.08, 0.12), ((x0 + x1) / 2, y0, h - 0.06))
    mul.finish()
    # door in the glass wall (east half)
    door = C.MeshBuilder("SM_ControlRoom_Door", bpy.data.materials.get("M_Door_Blue") or C.mat(
        "M_Door_Blue", (0.022, 0.06, 0.13), metallic=0.2, rough=0.45), c)
    door.box((0.85, 0.05, 2.1), (-5.35, y0 - 0.035, 1.55))
    door.finish()
    # interior desk + monitors
    desk = C.MeshBuilder("SM_ControlRoom_Desk", m["galv"], c)
    desk.box((2.0, 0.75, 0.06), (-7.35, 16.9, 0.76))
    for lx in (-1, 1):
        desk.box((0.05, 0.05, 0.73), (-7.35 + lx * 0.9, 16.55, 0.365))
    desk.finish()
    mon = C.MeshBuilder("SM_ControlRoom_Monitors", m["machine_dark"], c)
    for k in range(3):
        mon.box((0.44, 0.04, 0.30), (-7.95 + k * 0.6, 17.02, 1.2))
        mon.cyl(0.02, 0.36, (-7.95 + k * 0.6, 17.02, 0.97), axis="Z", segments=8)
    mon.finish()
    for k in range(3):
        C.plane(f"SM_ControlRoom_MonitorUI_{k}", 0.4, 0.26, (-7.95 + k * 0.6, 16.998, 1.2),
                m["screen_dash"], c, rot=(DEG(90), 0, 0))
    # interior point light
    C.point_light("LGT_ControlRoom", (-7.35, 16.6, 2.9), 40.0, (1.0, 0.96, 0.9), 0.1)
    # sign above glass
    sign_wall(m, "SIG_Production_Control", "PRODUCTION CONTROL", 0.7, 4.6, h + 0.28, "N", -7.35, 0.2)


def build_north_kpi(m):
    c = C.col("stations")
    # frame on north wall
    fr = C.MeshBuilder("SM_KPI_Frame", m["machine_dark"], c)
    fr.box((6.5, 0.10, 2.6), (0.0, 18.94, 4.0), bevel=0.02)
    fr.finish()
    scr = C.plane("SM_KPI_Screen", 6.24, 2.34, (0.0, 18.875, 4.0), m["screen_dash"], c,
                  rot=(DEG(90), 0, 0))
    # header
    hdr = C.MeshBuilder("SM_KPI_Header", bpy.data.materials["M_Industrial_Blue"], c)
    hdr.box((6.3, 0.024, 0.34), (0.0, 18.866, 5.0))
    hdr.finish()
    C.text_obj("SM_KPI_Title", "SMART FACTORY  |  ASSEMBLY LINE 01", 0.17, (0.0, 18.846, 5.0),
               m["sign_text"], c, rot=(DEG(90), 0, 0))
    for i, (label, value) in enumerate((("OEE", "92.4%"), ("OUTPUT", "128"), ("QUALITY", "99.6%"))):
        x = -2.1 + i * 2.1
        C.text_obj(f"SM_KPI_Label_{i}", label, 0.16, (x, 18.842, 4.55), m["sign_text"], c,
                   rot=(DEG(90), 0, 0))
        C.text_obj(f"SM_KPI_Value_{i}", value, 0.34, (x, 18.842, 4.2), m["sign_text"], c,
                   rot=(DEG(90), 0, 0))
    # bar chart glow bars
    bars = C.MeshBuilder("SM_KPI_Bars", m["blue_light"], c)
    for i in range(12):
        h = 0.18 + (i % 5) * 0.07
        bars.box((0.12, 0.012, h), (-3.2 + i * 0.55, 18.864, 3.15 + h / 2))
    bars.finish()

    # exit sign + north door handled here (green glow)
    ex = C.MeshBuilder("SM_ExitSign_North", m["exit"], C.col("signage"))
    ex.box((0.9, 0.06, 0.28), (6.6, 18.86, 2.95))
    ex.finish()
    C.text_obj("SM_ExitSign_North_Text", "EXIT", 0.16, (6.6, 18.82, 2.95), m["sign_text"],
               C.col("signage"), rot=(DEG(90), 0, 0))


def build_west_sign(m):
    sign_wall(m, "SIG_Assembly_Line", "ASSEMBLY LINE 01", 0.8, 5.0, 4.35, "W", -2.0, 0.28)
    sign_wall(m, "SIG_Logistics", "LOGISTICS DOCK", 0.9, 5.5, 5.6, "S", -4.5, 0.32)


def build_ducts(m):
    c = C.col("equipment")
    d = C.MeshBuilder("SM_Ducts", bpy.data.materials["M_Duct_Gray"], c)
    for x in (-7.2, 7.2):
        d.box((1.0, 35.0, 0.7), (x, 0, 6.65), bevel=0.02)
        for y in range(-15, 16, 6):
            d.box((1.1, 0.16, 0.7), (x, y, 6.65))
            d.box((0.06, 0.06, 0.35), (x, y, 7.0))
    # cable tray above east machines
    for y in range(-12, 13, 6):
        d.box((0.45, 0.08, 0.08), (10.4, y, 3.5))
    d.box((0.5, 30.0, 0.08), (10.4, -1.0, 3.5))
    for y in (-12, -6, 0, 6, 12):
        d.box((0.6, 0.06, 0.06), (10.7, y, 3.5))
    d.finish()


def build_details(m):
    c = C.col("equipment")
    # fire extinguishers at structural columns
    for (x, y) in ((10.6, -6.0), (-10.6, 4.0), (10.6, 6.0), (-10.6, -10.0)):
        ext = C.MeshBuilder(f"SM_Extinguisher_{x}_{y}", m["red"], c)
        ext.cyl(0.085, 0.55, (x, y, 0.275), axis="Z", segments=12)
        ext.cyl(0.035, 0.10, (x, y, 0.585), axis="Z", segments=8)
        ext.finish(smooth=True)
    # wall clock on north wall
    clk = C.MeshBuilder("SM_Clock_North", m["paper"], c)
    clk.cyl(0.24, 0.04, (8.3, 18.945, 6.3), axis="Y", segments=24)
    clk.finish(smooth=True)
    clk2 = C.MeshBuilder("SM_Clock_Rim", m["struct"], c)
    clk2.cyl(0.26, 0.02, (8.3, 18.92, 6.3), axis="Y", segments=24)
    clk2.finish(smooth=True)


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = mats()
    build_cnc(m)
    build_robot_cell(m)
    build_racks(m)
    build_logistics(m)
    build_control_room(m)
    build_north_kpi(m)
    build_west_sign(m)
    build_ducts(m)
    build_details(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
