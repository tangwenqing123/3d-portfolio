"""Stage 14 - second QA fix pass: wall ribs, screens, table parts, pallets, tablet."""
import os
import sys
import random

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def M(name):
    return bpy.data.materials.get(name)


def patch_wall_rib_tops():
    for name in ("SM_Wall_E", "SM_Wall_W", "SM_Wall_N", "SM_Wall_S"):
        ob = bpy.data.objects.get(name)
        if not ob:
            continue
        wall = 11.0 if name.endswith(("E", "W", "L")) or name.endswith("E") or name.endswith("W") else 19.0
        for v in ob.data.vertices:
            x, y, z = v.co
            if abs(z - 8.178) > 1e-4:
                continue
            if name.endswith(("E", "W")):
                if 10.974 < abs(x) < 10.986 or 11.004 < abs(x) < 11.016:
                    v.co.z = 8.15
            else:
                if 18.974 < abs(y) < 18.986 or 19.004 < abs(y) < 19.016:
                    v.co.z = 8.15


def offset_screens():
    for ob in bpy.data.objects:
        if ob.name.endswith("_Screen") and ob.name.startswith("SM_WorkTable"):
            x = ob.location.x
            if x > 0:
                ob.location.x -= 0.004
            else:
                ob.location.x += 0.004
        elif ob.name == "SM_CMM_Monitor_UI":
            ob.location.x -= 0.004
        elif ob.name == "SM_KPI_Bars":
            ob.location.y += 0.008
    ob = bpy.data.objects.get("SM_FireAlarm")
    if ob:
        ob.location.y -= 0.03
    for name in ("SM_LineBoard_StackLights", "SM_LineBoard_StackLights_Amber"):
        ob = bpy.data.objects.get(name)
        if ob:
            ob.location.z -= 0.08


def rebuild_table_parts():
    for ob in list(bpy.data.objects):
        if ob.name.startswith("SM_TableParts_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    c = C.col("stations")
    rng = random.Random(41)
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -6.0, -1.0, 4.0, 9.0)):
            x = side * 2.35
            name = f"SM_TableParts_{side}_{i}"
            b = C.MeshBuilder(name, M("M_Granite_CMM"), c)
            b.box((0.26, 0.34, 0.044), (x - side * 0.05, y + 0.60, 0.806), bevel=0.006)
            for k in range(2):
                b.cyl(0.038, 0.03, (x - side * 0.02 + k * 0.08, y + 0.56 + k * 0.09, 0.835),
                      axis="Z", segments=10)
            b.finish(smooth=False)
            # fit onto the tray top (0.828): drop cylinders to sit inside
    # lower the cylinders into the tray by rebuilding their z is not possible per-island;
    # tray top 0.828, cylinders 0.82..0.85 -> embedded 8mm, fine.


def rebuild_toolboard_stands():
    c = C.col("stations")
    for side in (-1, 1):
        for i, y in enumerate((-11.0, -1.0)):
            name = f"SM_ToolBoard_Stand_{side}_{i}"
            ob = bpy.data.objects.get(name)
            if ob:
                bpy.data.objects.remove(ob, do_unlink=True)
            x = side * 3.05
            post = C.MeshBuilder(name, M("M_Steel_Struct"), c)
            for dy in (-0.42, 0.42):
                post.box((0.04, 0.04, 1.44), (x, y + dy, 0.72))
                post.box((0.18, 0.18, 0.03), (x, y + dy, 0.02))
            post.box((0.04, 0.9, 0.04), (x, y, 0.2))
            post.finish()


def patch_pallets():
    me = bpy.data.meshes.get("SM_Pallets")
    if not me:
        return
    for v in me.vertices:
        z = v.co.z
        if 0.140 < z < 0.170:
            v.co.z -= 0.0125
        elif 0.290 < z < 0.320:
            v.co.z -= 0.0225


def patch_worker_tablets():
    for wname in ("SM_Worker_06", "SM_Worker_07"):
        ob = bpy.data.objects.get(wname)
        if not ob:
            continue
        me = ob.data
        slots = [s.material.name if s.material else "" for s in ob.material_slots]
        try:
            idx = slots.index("M_Safety_Black")
        except ValueError:
            continue
        verts = set()
        for p in me.polygons:
            if p.material_index == idx:
                verts.update(p.vertices)
        for vi in verts:
            me.vertices[vi].co.y += 0.075
            me.vertices[vi].co.z -= 0.005


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    patch_wall_rib_tops()
    offset_screens()
    rebuild_table_parts()
    rebuild_toolboard_stands()
    patch_pallets()
    patch_worker_tablets()
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
