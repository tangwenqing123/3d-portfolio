"""Stage 3 — workstations along the line, inspection station, CMM, andon."""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def mats():
    m = {}
    m["table"] = bpy.data.materials.get("M_Table_Top") or C.mat_noise(
        "M_Table_Top", (0.50, 0.46, 0.37), (0.60, 0.56, 0.46),
        metallic=0.0, rough_a=0.45, rough_b=0.62, scale=8, bump=0.05)
    m["galv"] = bpy.data.materials.get("M_Steel_Galv")
    m["white"] = bpy.data.materials.get("M_Steel_White")
    m["blue"] = bpy.data.materials.get("M_Industrial_Blue")
    m["blue_light"] = bpy.data.materials.get("M_Blue_Light")
    m["struct"] = bpy.data.materials.get("M_Steel_Struct")
    m["aluminum"] = bpy.data.materials.get("M_Aluminum_Cast")
    m["rubber"] = bpy.data.materials.get("M_Rubber_Black")
    m["tote"] = bpy.data.materials.get("M_Tote_Blue") or C.mat(
        "M_Tote_Blue", (0.025, 0.12, 0.33), metallic=0.05, rough=0.42)
    m["tote_dark"] = bpy.data.materials.get("M_Tote_Dark") or C.mat(
        "M_Tote_Dark", (0.015, 0.05, 0.14), metallic=0.05, rough=0.5)
    m["paper"] = C.mat("M_Paper_White", (0.72, 0.72, 0.70), metallic=0.0, rough=0.65)
    m["screen_st"] = C.mat_screen("M_Screen_Station", "station", seed=1)
    m["screen_dash"] = C.mat_screen("M_Screen_Dashboard", "dashboard", seed=3)
    m["screen_dark"] = C.mat("M_Screen_Frame", (0.01, 0.012, 0.015), metallic=0.4, rough=0.3)
    m["green"] = C.mat_emit("M_Andon_Green", (0.05, 0.9, 0.15), 6.0)
    m["amber"] = C.mat_emit("M_Andon_Amber", (1.0, 0.45, 0.02), 1.5)
    m["red"] = C.mat_emit("M_Andon_Red", (0.9, 0.03, 0.02), 0.7)
    m["granite"] = C.mat_noise("M_Granite_CMM", (0.045, 0.045, 0.05), (0.09, 0.09, 0.095),
                               metallic=0.1, rough_a=0.18, rough_b=0.3, scale=12, bump=0.02)
    return m


# ---------------------------------------------------------------------------
def make_tote_template(m):
    """Template tote mesh reused across the hall."""
    b = C.MeshBuilder("SM_Tote_Blue_Template", m["tote"], C.col("stations"))
    b.box((0.46, 0.33, 0.23), (0, 0, 0.115), bevel=0.018)
    b.box((0.42, 0.29, 0.03), (0, 0, 0.245), bevel=0.01)
    ob = b.finish()
    ob.location = (2.0, -11.0, 0.780)
    return ob


def tote_at(tpl, loc, rot=0.0, name="SM_Tote"):
    ob = bpy.data.objects.new(name, tpl.data)
    C.col("stations").objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, rot)
    return ob


def build_tables(m, tpl):
    c = C.col("stations")
    tables = []
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -6.0, -1.0, 4.0, 9.0)):
            x = side * 2.35
            name = f"SM_WorkTable_{'L' if side < 0 else 'R'}{i + 1}"
            b = C.MeshBuilder(name, m["galv"], c)
            b.box((0.95, 2.0, 0.06), (x, y, 0.75), bevel=0.012)
            for lx in (-1, 1):
                for ly in (-1, 1):
                    b.box((0.05, 0.05, 0.72), (x + lx * 0.38, y + ly * 0.90, 0.36))
            b.box((0.86, 0.04, 0.04), (x, y, 0.68))
            b.box((0.05, 1.78, 0.05), (x, y, 0.68))
            b.box((0.88, 1.86, 0.03), (x, y, 0.30))
            b.finish()
            tables.append((side, i, x, y))

            # blue edge band (frame around top)
            band = C.MeshBuilder(name + "_Trim", m["blue"], c)
            band.box((0.97, 0.04, 0.035), (x, y - 0.98, 0.782))
            band.box((0.97, 0.04, 0.035), (x, y + 0.98, 0.782))
            band.box((0.04, 2.0, 0.035), (x - 0.465, y, 0.782))
            band.box((0.04, 2.0, 0.035), (x + 0.465, y, 0.782))
            band.finish()

            # lower-shelf totes
            tote_at(tpl, (x, y - 0.55, 0.315), DEG(90), name + "_ToteA")
            tote_at(tpl, (x, y + 0.55, 0.315), 0, name + "_ToteB")

            # parts tray on top
            tray = C.MeshBuilder(name + "_Parts", m["tote_dark"], c)
            tray.box((0.30, 0.42, 0.06), (x, y - 0.55, 0.81), bevel=0.01)
            for k in range(3):
                tray.cyl(0.055, 0.05, (x, y - 0.70 + k * 0.15, 0.86), axis="Z", segments=20)
            tray.finish(smooth=False)

            # monitor post + display (faces the worker)
            mx = side * 2.82
            post = C.MeshBuilder(name + "_Post", m["struct"], c)
            post.cyl(0.032, 0.48, (mx, y + 0.55, 1.00), axis="Z", segments=10)
            post.box((0.12, 0.12, 0.03), (mx, y + 0.55, 0.76))
            post.finish(smooth=False)
            frame = C.MeshBuilder(name + "_ScreenFrame", m["screen_dark"], c)
            frame.box((0.04, 0.62, 0.40), (mx, y + 0.55, 1.30), bevel=0.01)
            frame.finish()
            scr = C.plane(name + "_Screen", 0.55, 0.34, (mx + (-0.021 if side > 0 else 0.021), y + 0.55, 1.30),
                          m["screen_st"], c, rot=(0, -DEG(90) if side > 0 else DEG(90), 0))

            # station number plate
            plate = C.MeshBuilder(name + "_Plate", m["blue"], c)
            plate.box((0.03, 0.36, 0.13), (x - side * 0.49, y, 0.62))
            plate.finish()
            C.text_obj(name + "_Label", f"ST-{i + 1:02d}", 0.085,
                       (x - side * 0.512, y, 0.62), m["paper"], c,
                       rot=(DEG(90), 0, -DEG(90) if side > 0 else DEG(90)))

            # tool board on two stations per side
            if i in (0, 2):
                board = C.MeshBuilder(name + "_ToolBoard", m["struct"], c)
                board.box((0.035, 0.95, 0.62), (side * 3.05, y, 1.42))
                board.finish()
                tools = C.MeshBuilder(name + "_Tools", m["aluminum"], c)
                for k in range(4):
                    tools.cyl(0.016, 0.26, (side * 3.02, y - 0.34 + k * 0.23, 1.45),
                              axis="Z", segments=8)
                    tools.cyl(0.028, 0.03, (side * 3.02, y - 0.34 + k * 0.23, 1.59),
                              axis="Z", segments=10)
                tools.finish(smooth=True)

    # stools
    rng = random.Random(5)
    for side in (-1, 1):
        for i, (yy) in enumerate((-9.4, -3.6, 6.4)):
            x = side * 1.45
            st = C.MeshBuilder(f"SM_Stool_{side}_{i}", m["struct"], C.col("stations"))
            st.cyl(0.17, 0.055, (x, yy, 0.55), axis="Z", segments=16)
            for k in range(4):
                a = DEG(45 + k * 90)
                st.beam((x + math.cos(a) * 0.14, yy + math.sin(a) * 0.14, 0.53),
                        (x + math.cos(a) * 0.22, yy + math.sin(a) * 0.22, 0.005),
                        0.025, 0.025)
            st.finish(smooth=False)


def build_inspection(m):
    c = C.col("stations")
    # scanner portal
    p = C.MeshBuilder("SM_QCPortal_Frame", m["blue"], c)
    for sx in (-1, 1):
        p.box((0.12, 0.12, 3.05), (sx * 1.35, 11.6, 1.525), bevel=0.01)
        p.box((0.3, 0.3, 0.04), (sx * 1.35, 11.6, 0.02))
    p.box((2.82, 0.14, 0.16), (0, 11.6, 2.98), bevel=0.012)
    p.box((0.9, 0.42, 0.40), (0, 11.6, 2.77), bevel=0.015)
    for sx in (-1, 1):
        p.box((1.0, 0.06, 0.06), (sx * 0.5, 11.6, 2.98))
    p.finish()
    lens = C.MeshBuilder("SM_QCPortal_Lens", m["struct"], c)
    lens.cyl(0.10, 0.06, (0, 11.6, 2.55), axis="Z", segments=20)
    lens.finish(smooth=True)
    glow = C.MeshBuilder("SM_QCPortal_Glow", m["blue_light"], c)
    glow.box((0.76, 0.36, 0.015), (0, 11.6, 2.59))
    glow.finish()
    sensor = C.MeshBuilder("SM_QCPortal_Sensors", m["struct"], c)
    for sx in (-1, 1):
        sensor.box((0.22, 0.22, 0.26), (sx * 1.19, 11.6, 1.55), bevel=0.02)
    sensor.finish()

    # freestanding QC dashboard
    base = C.MeshBuilder("SM_QCDisplay_Stand", m["struct"], c)
    base.cyl(0.05, 1.55, (-2.35, 11.2, 0.775), axis="Z", segments=10)
    base.box((0.5, 0.5, 0.04), (-2.35, 11.2, 0.02))
    base.finish()
    fr = C.MeshBuilder("SM_QCDisplay_Frame", m["screen_dark"], c)
    fr.box((1.15, 0.06, 0.72), (-2.35, 11.2, 1.72), bevel=0.015)
    fr.finish()
    C.plane("SM_QCDisplay_Screen", 1.07, 0.64, (-2.35, 11.167, 1.72), m["screen_dash"], c, rot=(DEG(90), 0, 0))

    # andon tower
    a = C.MeshBuilder("SM_Andon_Pole", m["struct"], c)
    a.cyl(0.035, 3.2, (-1.85, 11.35, 1.6), axis="Z", segments=10)
    a.box((0.24, 0.24, 0.05), (-1.85, 11.35, 0.025))
    a.finish(smooth=True)
    s1 = C.MeshBuilder("SM_Andon_Green", m["green"], c)
    s1.cyl(0.095, 0.17, (-1.85, 11.35, 3.12), axis="Z", segments=16)
    s1.finish(smooth=True)
    s2 = C.MeshBuilder("SM_Andon_Amber", m["amber"], c)
    s2.cyl(0.095, 0.17, (-1.85, 11.35, 2.93), axis="Z", segments=16)
    s2.finish(smooth=True)
    s3 = C.MeshBuilder("SM_Andon_Red", m["red"], c)
    s3.cyl(0.095, 0.17, (-1.85, 11.35, 2.74), axis="Z", segments=16)
    s3.finish(smooth=True)

    # CMM inspection bench
    cm = C.MeshBuilder("SM_CMM_Bench", m["struct"], c)
    cm.box((1.3, 0.9, 0.06), (3.0, 12.6, 0.72))
    for lx in (-1, 1):
        for ly in (-1, 1):
            cm.box((0.06, 0.06, 0.72), (3.0 + lx * 0.56, 12.6 + ly * 0.34, 0.36))
    cm.finish()
    slab = C.MeshBuilder("SM_CMM_Granite", m["granite"], c)
    slab.box((1.14, 0.78, 0.11), (3.0, 12.6, 0.80), bevel=0.01)
    slab.finish()
    bridge = C.MeshBuilder("SM_CMM_Gantry", m["white"], c)
    bridge.box((0.10, 1.02, 0.10), (2.55, 12.6, 1.35))
    bridge.box((1.0, 0.10, 0.10), (3.0, 12.6, 1.52))
    bridge.cyl(0.03, 0.5, (3.0, 12.6, 1.25), axis="Z", segments=10)
    for lx in (-1, 1):
        bridge.cyl(0.04, 0.56, (3.0 + lx * 0.44, 12.6, 1.02), axis="Z", segments=10)
    bridge.finish(smooth=False)
    probe = C.MeshBuilder("SM_CMM_Probe", m["aluminum"], c)
    probe.cyl(0.018, 0.09, (3.0, 12.6, 1.02), axis="Z", segments=8)
    probe.sphere(0.012, (3.0, 12.6, 0.97))
    probe.finish(smooth=True)
    mscreen = C.MeshBuilder("SM_CMM_Monitor", m["screen_dark"], c)
    mscreen.box((0.04, 0.5, 0.34), (3.55, 12.6, 1.35), bevel=0.01)
    mscreen.cyl(0.028, 0.5, (3.55, 12.6, 1.1), axis="Z", segments=8)
    mscreen.finish()
    C.plane("SM_CMM_Monitor_UI", 0.44, 0.28, (3.5285, 12.6, 1.35), m["screen_dash"], c,
            rot=(0, -DEG(90), 0))


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = mats()
    tpl = make_tote_template(m)
    build_tables(m, tpl)
    build_inspection(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
