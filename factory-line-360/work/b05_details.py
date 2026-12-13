"""Stage 5 — workers, floor markings, dock bollards and wall posters."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def mats():
    m = {
        "uniform": bpy.data.materials.get("M_Uniform_Blue") or C.mat_noise(
            "M_Uniform_Blue", (0.025, 0.10, 0.28), (0.045, 0.16, 0.38),
            metallic=0.0, rough_a=0.55, rough_b=0.72, scale=14, bump=0.03),
        "pants": bpy.data.materials.get("M_Work_Pants") or C.mat(
            "M_Work_Pants", (0.012, 0.022, 0.045), metallic=0.0, rough=0.7),
        "skin": bpy.data.materials.get("M_Skin") or C.mat(
            "M_Skin", (0.52, 0.38, 0.29), metallic=0.0, rough=0.55),
        "cap": bpy.data.materials.get("M_Work_Cap") or C.mat(
            "M_Work_Cap", (0.025, 0.075, 0.20), metallic=0.0, rough=0.55),
        "shoe": bpy.data.materials.get("M_Work_Shoe") or C.mat(
            "M_Work_Shoe", (0.015, 0.015, 0.017), metallic=0.0, rough=0.7),
        "yellow": bpy.data.materials.get("M_Safety_Yellow") or C.mat(
            "M_Safety_Yellow", (0.72, 0.44, 0.03), metallic=0.2, rough=0.45),
        "blue": bpy.data.materials.get("M_Industrial_Blue") or C.mat(
            "M_Industrial_Blue", (0.028, 0.105, 0.30), metallic=0.25, rough=0.38),
        "white": bpy.data.materials.get("M_Paper_White") or C.mat(
            "M_Paper_White", (0.72, 0.72, 0.70), metallic=0.0, rough=0.65),
        "black": bpy.data.materials.get("M_Safety_Black") or C.mat(
            "M_Safety_Black", (0.008, 0.008, 0.009), metallic=0.0, rough=0.6),
        "screen": bpy.data.materials.get("M_Screen_Station"),
        "sign_plate": bpy.data.materials.get("M_Sign_Plate"),
        "sign_text": bpy.data.materials.get("M_Sign_Text"),
    }
    return m


# ---------------------------------------------------------------------------
def build_worker(name, x, y, yaw, pose, m, collection):
    """Local forward is -Y. Feet at z=0."""
    parts = []
    uni, pants, skin, cap, shoes = (C.MeshBuilder(name + "_U", m["uniform"], collection),
                                    C.MeshBuilder(name + "_P", m["pants"], collection),
                                    C.MeshBuilder(name + "_S", m["skin"], collection),
                                    C.MeshBuilder(name + "_C", m["cap"], collection),
                                    C.MeshBuilder(name + "_H", m["shoe"], collection))
    leg = 0.09 if pose == "walk" else 0.0
    # shoes
    shoes.box((0.11, 0.27, 0.07), (0.105, -0.055, 0.035), bevel=0.018)
    shoes.box((0.11, 0.27, 0.07), (-0.105, 0.055 if pose == "walk" else -0.055, 0.035), bevel=0.018)
    # legs
    pants.tube((0.105, -0.03, 0.06), (0.105, -0.10 if pose == "walk" else -0.02, 0.50), 0.068)
    pants.tube((-0.105, 0.09 if pose == "walk" else -0.02, 0.06), (-0.105, 0.06 if pose == "walk" else -0.02, 0.50), 0.068)
    pants.sphere(0.072, (0.105, -0.02, 0.50), segs=12, rings=8)
    pants.sphere(0.072, (-0.105, -0.02, 0.50), segs=12, rings=8)
    pants.tube((0.105, -0.02, 0.51), (0.10, 0.02, 0.93), 0.082)
    pants.tube((-0.105, -0.02, 0.51), (-0.10, 0.02, 0.93), 0.082)
    # hips + torso
    lean = 0.05 if pose == "lean" else 0.0
    pants.box((0.34, 0.24, 0.20), (0, 0, 1.00), bevel=0.045)
    uni.box((0.43, 0.26, 0.50), (0, -lean, 1.30), bevel=0.05)
    uni.box((0.47, 0.23, 0.16), (0, -lean, 1.50), bevel=0.04)
    # neck + head + cap
    skin.tube((0, -lean - 0.01, 1.55), (0, -lean - 0.01, 1.63), 0.058)
    skin.sphere(0.105, (0, -lean - 0.01, 1.70), segs=16, rings=10, scale=(0.9, 1.0, 1.12))
    cap.cyl(0.113, 0.065, (0, -lean - 0.01, 1.795), axis="Z", segments=16)
    cap.box((0.20, 0.09, 0.018), (0, -lean - 0.115, 1.775))
    # arms per pose
    if pose in ("lean", "operate"):
        el = (0.27, -0.22, 1.24)
        ha = (0.17, -0.47, 1.04)
    elif pose == "inspect":
        el = (0.26, -0.15, 1.22)
        ha = (0.13, -0.30, 1.02)
    elif pose == "walk":
        el = (0.28, -0.06, 1.18)
        ha = (0.27, 0.10, 0.94)
    else:
        el = (0.27, 0.0, 1.18)
        ha = (0.28, 0.02, 0.94)
    for sx in (1, -1):
        shoulder = (sx * 0.235, -lean, 1.48)
        elbow = (sx * el[0], el[1], el[2])
        hand = (sx * ha[0], ha[1], ha[2])
        uni.tube(shoulder, elbow, 0.062)
        uni.sphere(0.065, elbow, segs=12, rings=8)
        uni.tube(elbow, hand, 0.055)
        skin.sphere(0.058, hand, segs=12, rings=8)

    if pose == "inspect":
        tablet = C.MeshBuilder(name + "_T", m["black"], collection)
        tablet.box((0.26, 0.02, 0.18), (0, -0.40, 1.03), rot=(DEG(-18), 0, 0))
        parts.append(tablet.finish())
    for b in (uni, pants, skin, cap, shoes):
        parts.append(b.finish(smooth=True))
    ob = C.join_objs(parts, name, collection)
    ob.location = (x, y, 0)
    ob.rotation_euler = (0, 0, DEG(yaw))
    return ob


def build_workers(m):
    c = C.col("figures")
    people = [
        ("SM_Worker_01", -1.62, -11.2, 90, "lean"),
        ("SM_Worker_02", 1.62, -6.2, -90, "operate"),
        ("SM_Worker_03", -1.62, -1.2, 90, "lean"),
        ("SM_Worker_04", 1.62, 3.8, -90, "operate"),
        ("SM_Worker_05", -1.62, 8.8, 90, "lean"),
        ("SM_Worker_06", 2.30, 11.9, -45, "inspect"),
        ("SM_Worker_07", -1.15, 10.75, 180, "inspect"),
        ("SM_Worker_08", 7.5, 2.3, 80, "operate"),
        ("SM_Worker_09", -3.2, -15.0, 0, "walk"),
    ]
    for name, x, y, yaw, pose in people:
        build_worker(name, x, y, yaw, pose, m, c)


# ---------------------------------------------------------------------------
def flat_plane(name, w, h, loc, mat, rot_z=0.0):
    return C.plane(name, w, h, (loc[0], loc[1], 0.004), mat, C.col("signage"), rot=(0, 0, rot_z))


def rect_outline(prefix, x0, x1, y0, y1, t, mat, z=0.004):
    objs = []
    objs.append(flat_plane(prefix + "_S", x1 - x0, t, ((x0 + x1) / 2, y0, z), mat))
    objs.append(flat_plane(prefix + "_N", x1 - x0, t, ((x0 + x1) / 2, y1, z), mat))
    objs.append(flat_plane(prefix + "_W", t, y1 - y0, (x0, (y0 + y1) / 2, z), mat))
    objs.append(flat_plane(prefix + "_E", t, y1 - y0, (x1, (y0 + y1) / 2, z), mat))
    return objs


def arrow(name, x, y, rot, mat, length=1.1, width=0.42, z=0.006):
    verts = [(-width / 3, -length / 2), (width / 3, -length / 2), (width / 3, length / 2 - 0.32),
             (width / 2, length / 2 - 0.32), (0, length / 2), (-width / 2, length / 2 - 0.32),
             (-width / 3, length / 2 - 0.32)]
    me = bpy.data.meshes.new(name)
    me.from_pydata([(vx, vy, 0) for vx, vy in verts], [], [tuple(range(7))])
    me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    C.col("signage").objects.link(ob)
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, rot)
    return ob


def build_markings(m):
    c = C.col("signage")
    yellow, blue, white, black = m["yellow"], m["blue"], m["white"], m["black"]
    objs = []
    # conveyor safety lines
    for sx in (-1, 1):
        objs.append(flat_plane(f"SM_Line_Conv_{sx}", 0.10, 27.0, (sx * 3.45, -1.25, 0), yellow))
    # workstation blue footprints
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -6.0, -1.0, 4.0, 9.0)):
            x0, x1 = sorted((side * 1.45, side * 3.30))
            objs += rect_outline(f"SM_Mark_Station_{side}_{i}", x0, x1, y - 1.15, y + 1.15, 0.045, blue)
    # logistics walkway band + dashed white edges + arrows
    walk = flat_plane("SM_Mark_Walkway", 20.0, 1.15, (0.0, -13.75, 0), blue)
    objs.append(walk)
    for sx in (-9.4, -6.2, -2.9, 0.4, 3.7, 6.9, 9.4):
        arrow(f"SM_Mark_Arrow_{sx}", sx, -13.75, 0 if sx < 0 else DEG(180), white)
    for i in range(14):
        x = -9.6 + i * 1.45
        objs.append(flat_plane(f"SM_Mark_WalkEdge_S{i}", 0.6, 0.04, (x, -14.38, 0), white))
        objs.append(flat_plane(f"SM_Mark_WalkEdge_N{i}", 0.6, 0.04, (x, -13.12, 0), white))
    # QC zone outline
    objs += rect_outline("SM_Mark_QCZone", -3.3, 4.4, 10.7, 13.2, 0.10, yellow)
    # CNC hazard boundary + black dashes
    objs.append(flat_plane("SM_Mark_CNC_Line", 0.14, 23.0, (6.85, 0.0, 0), yellow))
    for i in range(16):
        y = -11.0 + i * 1.45
        objs.append(flat_plane(f"SM_Mark_CNC_Dash{i}", 0.14, 0.65, (6.85, y, 0.008), black))
    # robot cell hazard border
    objs += rect_outline("SM_Mark_RobotZone", 6.55, 10.55, 12.35, 15.95, 0.12, yellow)
    for i in range(6):
        x = 6.8 + i * 0.6
        objs.append(flat_plane(f"SM_Mark_RobotDash{i}", 0.3, 0.12, (x, 12.35, 0.008), black))
    # dock hazard band
    objs.append(flat_plane("SM_Mark_DockBand", 5.5, 0.14, (-4.5, -18.0, 0), yellow))
    for i in range(8):
        x = -7.0 + i * 0.68
        objs.append(flat_plane(f"SM_Mark_DockDash{i}", 0.34, 0.14, (x, -18.0, 0.008), black))
    # floor text
    C.text_obj("SM_FloorText_QC", "INSPECTION", 0.55, (0.0, 13.65, 0.008), white, c)
    C.text_obj("SM_FloorText_Line", "ASSEMBLY LINE 01", 0.5, (-1.6, -15.9, 0.008), white, c)
    C.text_obj("SM_FloorText_Logistics", "LOGISTICS", 0.5, (-4.5, -16.4, 0.008), white, c)

    # posters on north wall
    for i, (body, px) in enumerate((("SAFETY FIRST", 4.55), ("QUALITY FIRST", -4.55))):
        plate = C.MeshBuilder(f"SM_Poster_{i}", blue, c)
        plate.box((1.5, 0.05, 1.0), (px, 18.96, 3.4), bevel=0.01)
        plate.finish()
        border = C.MeshBuilder(f"SM_Poster_{i}_Border", white, c)
        border.box((1.34, 0.02, 0.84), (px, 18.925, 3.4))
        border.finish()
        C.text_obj(f"SM_Poster_{i}_Text", body, 0.19, (px, 18.91, 3.4), white, c,
                   rot=(DEG(90), 0, 0))

    # dock bollards
    for x in (-7.3, -1.7):
        for y in (-17.9,):
            b = C.MeshBuilder(f"SM_Bollard_{x}", yellow, c)
            b.cyl(0.10, 0.9, (x, y, 0.45), axis="Z", segments=12)
            b.finish(smooth=True)
            st = C.MeshBuilder(f"SM_Bollard_{x}_Band", black, c)
            st.cyl(0.105, 0.10, (x, y, 0.72), axis="Z", segments=12)
            st.finish(smooth=True)


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    m = mats()
    build_workers(m)
    build_markings(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
