"""Stage 7 — polish: clutter, hanging line-status board, CNC accent lights,
floor joints, safety cones, material tweaks."""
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
        "galv": bpy.data.materials.get("M_Steel_Galv"),
        "white": bpy.data.materials.get("M_Steel_White"),
        "struct": bpy.data.materials.get("M_Steel_Struct"),
        "blue": bpy.data.materials.get("M_Industrial_Blue"),
        "blue_light": bpy.data.materials.get("M_Blue_Light"),
        "yellow": bpy.data.materials.get("M_Safety_Yellow"),
        "rubber": bpy.data.materials.get("M_Rubber_Black"),
        "cardboard": bpy.data.materials.get("M_Cardboard"),
        "wood": bpy.data.materials.get("M_Wood_Pallet"),
        "paper": bpy.data.materials.get("M_Paper_White"),
        "screen_dash": bpy.data.materials.get("M_Screen_Dashboard"),
        "sign_text": bpy.data.materials.get("M_Sign_Text"),
        "tote": bpy.data.materials.get("M_Tote_Blue"),
        "tote_dark": bpy.data.materials.get("M_Tote_Dark"),
        "glass": bpy.data.materials.get("M_Glass_Clear"),
        "granite": bpy.data.materials.get("M_Granite_CMM"),
    }
    m["joint"] = C.mat("M_Floor_Joint", (0.055, 0.052, 0.048), metallic=0.0, rough=0.75)
    m["red"] = bpy.data.materials.get("M_Fire_Red") or C.mat(
        "M_Fire_Red", (0.42, 0.015, 0.01), metallic=0.2, rough=0.4)
    m["green"] = bpy.data.materials.get("M_Bin_Green") or C.mat(
        "M_Bin_Green", (0.03, 0.20, 0.09), metallic=0.05, rough=0.45)
    m["orange"] = bpy.data.materials.get("M_Cone_Orange") or C.mat(
        "M_Cone_Orange", (0.62, 0.16, 0.01), metallic=0.0, rough=0.55)
    m["cnc_gaplight"] = C.mat_emit("M_CNC_Accent", (0.1, 0.55, 1.0), 4.0)
    return m


def lighten_engine_material():
    m = bpy.data.materials.get("M_Engine_Dark")
    if not m:
        return
    b = C._bsdf(m)
    b.inputs["Base Color"].default_value = (0.11, 0.115, 0.12, 1.0)
    b.inputs["Metallic"].default_value = 0.55
    b.inputs["Roughness"].default_value = 0.42
    # calm the procedural variation
    for n in m.node_tree.nodes:
        if n.type == "TEX_NOISE":
            n.inputs["Scale"].default_value = 10
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color = (0.09, 0.095, 0.10, 1.0)
            n.color_ramp.elements[1].color = (0.14, 0.145, 0.15, 1.0)


def build_cnc_accents(m):
    c = C.col("equipment")
    glow = C.MeshBuilder("SM_CNC_AccentLights", m["cnc_gaplight"], c)
    for y in (-8.5, -3.0, 2.5, 8.0):
        # thin blue LED strips beside the front window
        glow.box((0.02, 0.03, 0.9), (8.655, y - 0.78, 1.62))
        glow.box((0.02, 0.03, 0.9), (8.655, y + 0.78, 1.62))
        glow.box((0.02, 1.55, 0.02), (8.655, y, 2.10))
    glow.finish()
    ok = C.MeshBuilder("SM_CNC_StatusLights", bpy.data.materials.get("M_Andon_Green"), c)
    for y in (-8.5, -3.0, 2.5, 8.0):
        ok.box((0.03, 0.10, 0.05), (8.66, y + 0.55, 2.36))
    ok.finish()


def build_hanging_board(m):
    c = C.col("signage")
    frame = C.MeshBuilder("SM_LineBoard_Frame", bpy.data.materials.get("M_Screen_Frame"), c)
    frame.box((2.45, 0.08, 0.72), (0, -3.0, 3.10), bevel=0.01)
    frame.finish()
    scr = C.plane("SM_LineBoard_UI", 2.3, 0.60, (0, -3.043, 3.10), m["screen_dash"], c,
                  rot=(DEG(90), 0, 0))
    # status text overlay
    C.text_obj("SM_LineBoard_Text", "LINE 01   OEE 92.4%   TAKT 84s", 0.095, (0, -3.050, 3.10),
               m["sign_text"], c, rot=(DEG(90), 0, 0))
    # hanging rods to gantry crossbar
    rods = C.MeshBuilder("SM_LineBoard_Rods", m["struct"], c)
    for x in (-0.9, 0.9):
        rods.box((0.025, 0.025, 0.80), (x, -3.0, 3.82))
    rods.finish()
    # small stack lights on the board
    gl = C.MeshBuilder("SM_LineBoard_StackLights", m["green"], c)
    gl.cyl(0.045, 0.06, (-1.05, -3.08, 3.52), axis="Y", segments=10)
    gl.finish(smooth=True)
    am = C.MeshBuilder("SM_LineBoard_StackLights_Amber", bpy.data.materials.get("M_Andon_Amber"), c)
    am.cyl(0.045, 0.06, (-0.9, -3.08, 3.52), axis="Y", segments=10)
    am.finish(smooth=True)


def build_clutter(m):
    c = C.col("stations")
    # rolling tool cabinets
    for i, (x, y, rot) in enumerate(((-4.35, -8.2, 0), (4.55, -0.9, 180), (-4.15, 6.2, 0))):
        cab = C.MeshBuilder(f"SM_ToolCart_{i}", m["blue"], c)
        cab.box((0.62, 1.05, 0.92), (x, y, 0.55), bevel=0.03)
        cab.finish()
        handle = C.MeshBuilder(f"SM_ToolCart_{i}_Handle", m["struct"], c)
        handle.box((0.60, 0.05, 0.05), (x, y + 0.535, 1.0))
        handle.box((0.05, 0.05, 0.5), (x, y + 0.535, 1.2))
        handle.finish()
        wheels = C.MeshBuilder(f"SM_ToolCart_{i}_Wheels", m["rubber"], c)
        for lx in (-1, 1):
            for ly in (-1, 1):
                wheels.cyl(0.07, 0.05, (x + lx * 0.24, y + ly * 0.44, 0.07), axis="X", segments=12)
        wheels.finish(smooth=True)

    # drums near the racks
    for i, (x, y) in enumerate(((-8.5, -7.4), (-8.45, 1.6), (-8.5, 8.6))):
        drum = C.MeshBuilder(f"SM_Drum_{i}", m["blue"], c)
        drum.cyl(0.29, 0.88, (x, y, 0.44), axis="Z", segments=20)
        drum.finish(smooth=True)
        band = C.MeshBuilder(f"SM_Drum_{i}_Band", m["tote_dark"], c)
        band.cyl(0.30, 0.05, (x, y, 0.18), axis="Z", segments=20)
        band.finish(smooth=True)

    # cartons stacked near racks / dock
    for i, (x, y) in enumerate(((-8.6, -11.8), (-8.5, 10.4), (4.9, -15.6))):
        st = C.MeshBuilder(f"SM_CartonStack_{i}", m["cardboard"], c)
        for k in range(3):
            st.box((0.52, 0.48, 0.38), (x, y, 0.19 + k * 0.38), bevel=0.02)
        st.finish()
        lbl = C.MeshBuilder(f"SM_CartonStack_{i}_Label", m["paper"], c)
        lbl.box((0.28, 0.02, 0.14), (x, y - 0.25, 0.98))
        lbl.finish()

    # safety cones
    for i, (x, y) in enumerate(((-2.9, 10.3), (5.6, -12.7), (0.6, 14.0))):
        cone = C.MeshBuilder(f"SM_Cone_{i}", m["orange"], c)
        cone.cyl(0.17, 0.55, (x, y, 0.30), axis="Z", segments=16, r2=0.03)
        cone.finish(smooth=True)
        base = C.MeshBuilder(f"SM_Cone_{i}_Base", m["rubber"], c)
        base.box((0.34, 0.34, 0.03), (x, y, 0.015))
        base.finish()
        band = C.MeshBuilder(f"SM_Cone_{i}_Band", m["paper"], c)
        band.cyl(0.105, 0.07, (x, y, 0.38), axis="Z", segments=16, r2=0.085)
        band.finish(smooth=True)

    # extra small clutter on work tables
    rng = random.Random(19)
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -6.0, -1.0, 4.0, 9.0)):
            x = side * 2.35
            tray = C.MeshBuilder(f"SM_TableParts_{side}_{i}", m["granite"], c)
            for k in range(2):
                tray.cyl(0.035 + rng.random() * 0.02, 0.03,
                         (x + rng.uniform(-0.25, 0.25), y + 0.62 + k * 0.2, 0.795),
                         axis="Z", segments=10)
            tray.box((0.24, 0.32, 0.05), (x + 0.18, y + 0.66, 0.805), bevel=0.008)
            tray.finish(smooth=False)
            paper = C.plane(f"SM_TablePaper_{side}_{i}", 0.26, 0.35, (x - 0.2, y - 0.55, 0.784),
                            m["paper"], c, rot=(0, 0, DEG(rng.uniform(-20, 20))))
            if i == 1:
                bin_g = C.MeshBuilder(f"SM_TableGreenBin_{side}_{i}", m["green"], c)
                bin_g.box((0.34, 0.28, 0.18), (x - 0.25, y + 0.35, 0.87), bevel=0.01)
                bin_g.finish()

    # red bin at QC
    rbin = C.MeshBuilder("SM_QCRedBin", m["red"], c)
    rbin.box((0.42, 0.34, 0.30), (3.9, 12.9, 0.15), bevel=0.015)
    rbin.finish()


def build_floor_joints(m):
    c = C.col("signage")
    j = m["joint"]
    for y in (-15.0, -9.0, -3.0, 3.0, 9.0, 15.0):
        C.plane(f"SM_FloorJoint_{y}", 22.0, 0.018, (0, y, 0.0022), j, c)
    # (longitudinal joints omitted to avoid coplanar crossing planes)


def build_wall_extras(m):
    c = C.col("signage")
    # small notices on columns
    for i, (x, y) in enumerate(((10.96, 0.0), (-10.96, -2.2), (10.96, 7.1))):
        plate = C.MeshBuilder(f"SM_Notice_{i}", m["paper"], c)
        plate.box((0.03, 0.28, 0.40), (x, y, 1.75))
        plate.finish()
    # red fire alarm call point at dock
    box = C.MeshBuilder("SM_FireAlarm", m["red"], c)
    box.box((0.16, 0.06, 0.22), (-7.2, -18.96, 1.4))
    box.finish()


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = mats()
    lighten_engine_material()
    build_cnc_accents(m)
    build_hanging_board(m)
    build_clutter(m)
    build_floor_joints(m)
    build_wall_extras(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
