"""Stage 13 - geometry fixes for QA: hidden coplanar faces, floating parts."""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def M(name):
    return bpy.data.materials.get(name)


def delete(names):
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)


def delete_prefix(prefixes):
    for ob in list(bpy.data.objects):
        if ob.name.startswith(prefixes):
            bpy.data.objects.remove(ob, do_unlink=True)


def patch_wall_tops():
    for name in ("SM_Wall_E", "SM_Wall_W", "SM_Wall_N", "SM_Wall_S"):
        ob = bpy.data.objects.get(name)
        if not ob:
            continue
        for v in ob.data.vertices:
            if abs(v.co.z - 8.2) < 1e-4:
                v.co.z = 8.178


def rebuild_columns():
    delete(["SM_Columns_Hall"])
    c = C.col("shell")
    b = C.MeshBuilder("SM_Columns_Hall", M("M_Steel_Struct"), c)
    for side in (-1, 1):
        for i in range(10):
            y = -18 + i * 4.0
            x = side * 10.84
            b.box((0.055, 0.24, 8.18), (x, y, 4.09))
            for sy in (-1, 1):
                b.box((0.24, 0.03, 8.18), (x, y + sy * 0.115, 4.085))
            b.box((0.42, 0.42, 0.06), (x, y, 0.03))
    for side in (-1, 1):
        for i in range(5):
            x = -8.8 + i * 4.4
            y = side * 18.84
            b.box((0.24, 0.055, 8.18), (x, y, 4.09))
            for sx in (-1, 1):
                b.box((0.03, 0.24, 8.18), (x + sx * 0.115, y, 4.085))
            b.box((0.42, 0.42, 0.06), (x, y, 0.03))
    b.finish()


def rebuild_bands():
    shell = C.col("shell")
    for key in ("E", "W", "N", "S"):
        delete([f"SM_WallBand_{key}", f"SM_WallStripe_{key}"])
        band = C.MeshBuilder(f"SM_WallBand_{key}", M("M_Wainscot"), shell)
        stripe = C.MeshBuilder(f"SM_WallStripe_{key}", M("M_Industrial_Blue"), shell)
        if key in ("E", "W"):
            sign = 1 if key == "E" else -1
            band.box((0.07, 37.96, 1.18), (sign * (11.0 - 0.005), 0, 0.59))
            stripe.box((0.07, 37.96, 0.22), (sign * (11.0 - 0.005), 0, 1.27))
        else:
            sign = 1 if key == "N" else -1
            band.box((21.96, 0.07, 1.18), (0, sign * (19.0 - 0.005), 0.59))
            stripe.box((21.96, 0.07, 0.22), (0, sign * (19.0 - 0.005), 1.27))
        band.finish()
        stripe.finish()


def rebuild_windows():
    delete(["SM_Window_Frames"])
    shell = C.col("shell")
    frame_b = C.MeshBuilder("SM_Window_Frames", M("M_Steel_White"), shell)

    def window(face, a, plane, zc, w, h):
        if face in ("E", "W"):
            x = plane
            frame_b.box((0.10, w + 0.16, 0.10), (x, a, zc + h / 2 + 0.03))
            frame_b.box((0.10, w + 0.16, 0.10), (x, a, zc - h / 2 - 0.03))
            frame_b.box((0.08, 0.10, h), (x, a - w / 2 - 0.03, zc))
            frame_b.box((0.08, 0.10, h), (x, a + w / 2 + 0.03, zc))
            frame_b.box((0.07, 0.045, h), (x, a, zc))
        else:
            y = plane
            frame_b.box((w + 0.16, 0.10, 0.10), (a, y, zc + h / 2 + 0.03))
            frame_b.box((w + 0.16, 0.10, 0.10), (a, y, zc - h / 2 - 0.03))
            frame_b.box((0.10, 0.08, h), (a - w / 2 - 0.03, y, zc))
            frame_b.box((0.10, 0.08, h), (a + w / 2 + 0.03, y, zc))
            frame_b.box((0.045, 0.07, h), (a, y, zc))

    for y in (-11.0, -6.6, -2.2, 2.2, 6.6, 11.0):
        window("E", y, 11.0 - 0.03, 4.75, 2.6, 1.5)
    for y in (-12.0, -4.0, 4.0, 12.0):
        window("W", y, -11.0 + 0.03, 5.55, 2.2, 1.15)
    window("N", 8.3, 19.0 - 0.03, 4.9, 4.2, 1.5)
    for x in (-8.3, 8.3):
        window("S", x, -19.0 + 0.03, 5.3, 3.0, 1.15)
    frame_b.finish()


def rebuild_doors():
    shell = C.col("shell")
    delete(["SM_DockDoor_South", "SM_DockDoor_Frame"])
    d = C.MeshBuilder("SM_DockDoor_South", M("M_Dock_Door"), shell)
    d.box((5.0, 0.10, 4.5), (-4.5, -18.945, 2.25), bevel=0.02)
    for i in range(6):
        z = 0.55 + i * 0.72
        d.box((5.02, 0.05, 0.06), (-4.5, -18.90, z))
    d.finish()
    f = C.MeshBuilder("SM_DockDoor_Frame", M("M_Safety_Yellow"), shell)
    f.box((0.14, 0.14, 4.8), (-7.08, -18.94, 2.4))
    f.box((0.14, 0.14, 4.8), (-1.92, -18.94, 2.4))
    f.box((5.4, 0.14, 0.16), (-4.5, -18.94, 4.78))
    f.finish()


def rebuild_gantry():
    delete(["SM_LightGantry"])
    c = C.col("conveyor")
    g = C.MeshBuilder("SM_LightGantry", M("M_Steel_White"), c)
    for y in (-15.2, -9, -3, 3, 9, 12):
        for sx in (-1, 1):
            g.box((0.09, 0.09, 4.245), (sx * 1.85, y, 2.1275), bevel=0.008)
            g.box((0.28, 0.28, 0.03), (sx * 1.85, y, 0.015), bevel=0.008)
        g.box((3.8, 0.09, 0.09), (0, y, 4.25), bevel=0.006)
    for sx in (-1, 1):
        g.beam((sx * 1.85, -15.2, 4.25), (sx * 1.85, 12.05, 4.25), 0.08, 0.08)
    fy = [-13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5]
    for y in fy:
        g.box((3.72, 0.055, 0.055), (0, y, 4.22))
        for xx in (-0.14, 0.14):
            g.box((0.02, 0.02, 0.24), (xx, y, 4.08))
    g.finish()


def rebuild_conveyor_frame():
    delete(["SM_Conveyor_Frame", "SM_Conveyor_EndStops"])
    c = C.col("conveyor")
    fb = C.MeshBuilder("SM_Conveyor_Frame", M("M_Steel_Galv"), c)
    for sx in (-1, 1):
        fb.box((0.075, 27.5, 0.15), (sx * 0.545, -1.25, 0.885), bevel=0.008)
        fb.box((0.05, 27.5, 0.05), (sx * 0.545, -1.25, 0.30))
    for i in range(12):
        y = -15.0 + i * 2.5
        for sx in (-1, 1):
            fb.box((0.055, 0.055, 0.88), (sx * 0.52, y, 0.41))
            fb.box((0.16, 0.16, 0.025), (sx * 0.52, y, 0.0125))
        fb.box((1.12, 0.06, 0.06), (0, y, 0.30))
        if i < 11:
            y2 = y + 2.5
            fb.beam((0.545, y, 0.31), (-0.545, y2, 0.80), 0.035, 0.035)
            fb.beam((-0.545, y, 0.31), (0.545, y2, 0.80), 0.035, 0.035)
    fb.finish()
    eb = C.MeshBuilder("SM_Conveyor_EndStops", M("M_Industrial_Blue"), c)
    eb.box((1.2, 0.07, 0.28), (0, 12.51, 0.90), bevel=0.01)
    eb.finish()


def patch_engine_mesh():
    me = bpy.data.meshes.get("SM_Engine_Block")
    if not me:
        return
    for v in me.vertices:
        x, y, z = v.co
        if abs(x) < 0.20 and 0.445 < y < 0.53 and 0.20 < z < 0.56:
            v.co.y -= 0.05
        if 0.30 < abs(x) < 0.37 and 0.32 < abs(y) < 0.43 and 0.10 < z < 0.21:
            v.co.z += 0.008


def rebuild_engine_dk_detail():
    engines = [ob for ob in bpy.data.objects if ob.name.startswith("SM_Engine_")]
    engines = [e for e in engines if not e.name.startswith("SM_EngineDetail") and e.type == "MESH"]
    engines.sort(key=lambda o: o.location.y)
    if not engines:
        return
    delete_prefix(("SM_EngineDetail_",))
    c = C.col("conveyor")
    D = C.MeshBuilder("SM_EngineDetail_Src_Dk", M("M_Engine_Dark"), c)
    for sy in (-1, 1):
        for y in (-0.26, 0.0, 0.26):
            D.tube((sy * 0.27, y, 0.50), (sy * 0.365, y, 0.40), 0.030, segments=8)
    src = D.finish(smooth=True)
    for i, eng in enumerate(engines):
        ob = bpy.data.objects.new(f"SM_EngineDetail_{i + 1:02d}_Dk", src.data)
        c.objects.link(ob)
        ob.location = eng.location
        ob.rotation_euler = eng.rotation_euler
    bpy.data.objects.remove(src, do_unlink=True)


def flat_frame(name, x0, x1, y0, y1, t, z, material, collection):
    verts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z),
             (x0 + t, y0 + t, z), (x1 - t, y0 + t, z), (x1 - t, y1 - t, z), (x0 + t, y1 - t, z)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def table_fixes():
    c = C.col("stations")
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -6.0, -1.0, 4.0, 9.0)):
            name = f"SM_WorkTable_{'L' if side < 0 else 'R'}{i + 1}"
            delete([name + "_Trim"])
            x0, x1 = sorted((side * 2.35 - 0.465, side * 2.35 + 0.465))
            flat_frame(name + "_Trim", x0, x1, y - 0.98, y + 0.98, 0.035, 0.786,
                       M("M_Industrial_Blue"), c)
            plate = bpy.data.objects.get(name + "_Plate")
            if plate:
                plate.location.z += 0.06
            label = bpy.data.objects.get(name + "_Label")
            if label:
                label.location.z += 0.06
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_TableParts_"):
            ob.location.z += 0.004
        elif ob.name.startswith("SM_TableGreenBin_"):
            ob.location.z += 0.004


def rebuild_portal():
    c = C.col("stations")
    delete(["SM_QCPortal_Frame"])
    p = C.MeshBuilder("SM_QCPortal_Frame", M("M_Industrial_Blue"), c)
    for sx in (-1, 1):
        p.box((0.12, 0.12, 3.04), (sx * 1.35, 11.6, 1.53), bevel=0.01)
        p.box((0.30, 0.30, 0.04), (sx * 1.35, 11.6, 0.02))
    p.box((2.82, 0.14, 0.16), (0, 11.6, 2.98), bevel=0.012)
    p.box((0.9, 0.42, 0.40), (0, 11.6, 2.77), bevel=0.015)
    for sx in (-1, 1):
        p.box((1.0, 0.06, 0.06), (sx * 0.5, 11.6, 2.98))
    p.finish()


def rebuild_andon_stand():
    c = C.col("stations")
    delete(["SM_Andon_Pole"])
    a = C.MeshBuilder("SM_Andon_Pole", M("M_Steel_Struct"), c)
    a.cyl(0.035, 3.19, (-1.85, 11.35, 1.605), axis="Z", segments=10)
    a.box((0.24, 0.24, 0.04), (-1.85, 11.35, 0.02))
    a.finish(smooth=True)
    delete(["SM_QCDisplay_Stand"])
    b = C.MeshBuilder("SM_QCDisplay_Stand", M("M_Steel_Struct"), c)
    b.cyl(0.05, 1.54, (-2.35, 11.2, 0.78), axis="Z", segments=10)
    b.box((0.50, 0.50, 0.04), (-2.35, 11.2, 0.02))
    b.finish()


def rebuild_cmm_gantry():
    c = C.col("stations")
    delete(["SM_CMM_Gantry"])
    bridge = C.MeshBuilder("SM_CMM_Gantry", M("M_Steel_White"), c)
    bridge.box((0.10, 1.02, 0.10), (2.55, 12.6, 1.35))
    bridge.box((1.0, 0.10, 0.10), (3.0, 12.6, 1.52))
    bridge.cyl(0.03, 0.5, (3.0, 12.6, 1.25), axis="Z", segments=10)
    for lx in (-1, 1):
        bridge.cyl(0.04, 0.60, (3.0 + lx * 0.44, 12.6, 1.04), axis="Z", segments=10)
    bridge.finish()


def rebuild_toolboard_stands():
    c = C.col("stations")
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -1.0)):
            name = f"SM_ToolBoard_Stand_{side}_{i}"
            delete([name])
            x = side * 3.05
            post = C.MeshBuilder(name, M("M_Steel_Struct"), c)
            for dy in (-0.42, 0.42):
                post.box((0.04, 0.04, 1.44), (x, y + dy, 0.72))
                post.box((0.18, 0.18, 0.03), (x, y + dy, 0.017))
            post.box((0.04, 0.9, 0.04), (x, y, 0.2))
            post.finish()


def rebuild_ducts():
    delete(["SM_Ducts"])
    c = C.col("equipment")
    d = C.MeshBuilder("SM_Ducts", M("M_Duct_Gray"), c)
    for x in (-7.2, 7.2):
        d.box((1.0, 35.0, 0.70), (x, 0, 6.65), bevel=0.02)
        for y in range(-15, 16, 6):
            d.box((1.12, 0.18, 0.72), (x, y, 6.65))
            d.box((0.06, 0.06, 0.34), (x, y, 7.0))
    for y in range(-12, 13, 6):
        d.box((0.45, 0.08, 0.055), (10.4, y, 3.5))
    d.box((0.5, 30.0, 0.08), (10.4, -1.0, 3.5))
    for y in (-12, -6, 0, 6, 12):
        d.box((0.6, 0.06, 0.05), (10.7, y, 3.5))
    d.finish()


def rebuild_mullions():
    delete(["SM_ControlRoom_Mullions"])
    c = C.col("stations")
    x0, x1 = -9.8, -4.9
    y0 = 14.4
    h = 3.2
    mul = C.MeshBuilder("SM_ControlRoom_Mullions", M("M_Industrial_Blue"), c)
    for x in (x0 + 0.03, (x0 + x1) / 2, x1 - 0.03):
        mul.box((0.10, 0.07, h), (x, y0, h / 2))
    mul.box((x1 - x0 - 0.06, 0.06, 0.12), ((x0 + x1) / 2, y0, 0.09))
    mul.box((x1 - x0 - 0.06, 0.06, 0.12), ((x0 + x1) / 2, y0, h - 0.06))
    mul.finish()


def rebuild_straps():
    delete(["SM_Logistics_Straps"])
    c = C.col("logistics")
    s = C.MeshBuilder("SM_Logistics_Straps", M("M_Blue_Light"), c)
    for z in (0.70, 1.00, 1.30):
        s.box((1.12, 1.0, 0.03), (7.2, -13.8, z))
    s.finish()


def small_fixes():
    ob = bpy.data.objects.get("SM_KPI_InfoBand_Edge")
    if ob:
        ob.location.y -= 0.017
    ob = bpy.data.objects.get("SM_CNC_StatusLights")
    if ob:
        ob.location.x += 0.03
    for name, dx in (("SM_Notice_0", 0.03), ("SM_Notice_1", -0.03), ("SM_Notice_2", 0.03)):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.location.x += dx
    ob = bpy.data.objects.get("SM_FireAlarm")
    if ob:
        ob.location.y -= 0.02
    for name in ("SM_LineBoard_StackLights", "SM_LineBoard_StackLights_Amber"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.location.y += 0.03
    for ob in bpy.data.objects:
        if ob.name.startswith("SM_Rack_ToteTop_"):
            ob.location.z += 0.004
        elif ob.name.startswith("SM_Rack_Label_"):
            ob.location.x -= 0.003
    c = C.col("equipment")
    for i, y in enumerate((-8.5, -3.0, 2.5, 8.0)):
        pl = C.MeshBuilder(f"SM_CNC_{i + 1:02d}_PedestalBase", M("M_Machine_Dark"), c)
        pl.box((0.50, 0.58, 0.16), (8.35, y - 0.95, 0.08), bevel=0.01)
        pl.finish()
    c2 = C.col("storage")
    br = C.MeshBuilder("SM_AirLine_Brackets", M("M_Steel_Struct"), c2)
    for y in (-12.0, -6.0, 0.0, 6.0, 12.0):
        br.box((0.50, 0.06, 0.06), (-10.75, y, 4.35))
    br.finish()


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    patch_wall_tops()
    rebuild_columns()
    rebuild_bands()
    rebuild_windows()
    rebuild_doors()
    rebuild_gantry()
    rebuild_conveyor_frame()
    patch_engine_mesh()
    rebuild_engine_dk_detail()
    table_fixes()
    rebuild_portal()
    rebuild_andon_stand()
    rebuild_cmm_gantry()
    rebuild_toolboard_stands()
    rebuild_ducts()
    rebuild_mullions()
    rebuild_straps()
    small_fixes()
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
