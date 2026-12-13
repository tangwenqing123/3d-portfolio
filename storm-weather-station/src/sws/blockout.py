# -*- coding: utf-8 -*-
"""Coarse massing for the S1 camera / silhouette gate (replaced by the detailed assets)."""
import bpy
from mathutils import Matrix

from . import layout as L
from .common import coll, cylinder, empty, place, rounded_box, shade_smooth, sphere, transform


def build_blockout(M):
    col = coll("COL_Blockout", "COL_StormStation")
    root = empty("GRP_Blockout", col)
    # console
    c = rounded_box("SM_Blockout_Console", col, (L.CONSOLE_W, L.CONSOLE_D, L.CONSOLE_H), bevel=0.08,
                    mats=M["cream"], taper_x=L.CONSOLE_TAPER, taper_y=0.08, shear_y=0.06)
    place(c, L.CONSOLE_XY[0], L.CONSOLE_XY[1], 0.0, L.CONSOLE_YAW)
    # accumulator
    ax, ay = L.ACCUM_XY
    p = cylinder("SM_Blockout_Accumulator_Pedestal", col, L.ACCUM_PED_R, L.ACCUM_DOME_TOP, segs=48, mats=M["cream"])
    place(p, ax, ay)
    st = cylinder("SM_Blockout_Accumulator_Stack", col, L.ACCUM_RING_R, L.ACCUM_SPHERE_Z - L.ACCUM_DOME_TOP,
                  segs=32, mats=M["copper"], z0=L.ACCUM_DOME_TOP)
    place(st, ax, ay)
    sp = sphere("SM_Blockout_Accumulator_Sphere", col, L.ACCUM_SPHERE_R, segs=24, rings=12, mats=M["copper"])
    transform(sp, Matrix.Translation((ax, ay, L.ACCUM_SPHERE_Z)))
    # cabin
    cx, cy = L.CABIN_XY
    r = L.CABIN_R
    for name, rr, z0, h, mat in (("Podium_Low", L.CABIN_PODIUM_R[0], 0.0, 0.13, M["teal"]),
                                 ("Podium_High", L.CABIN_PODIUM_R[1], 0.13, 0.14, M["terracotta"]),
                                 ("Body", r, L.CABIN_BASE_H, L.CABIN_DOME_SPRING - L.CABIN_BASE_H, M["stucco"])):
        ob = cylinder(f"SM_Blockout_Cabin_{name}", col, rr, h, segs=64, mats=mat, z0=z0)
        place(ob, cx, cy)
    dome = sphere("SM_Blockout_Cabin_Dome", col, r, segs=48, rings=24, mats=M["stucco"])
    shade_smooth(dome)
    transform(dome, Matrix.Translation((cx, cy, L.CABIN_DOME_SPRING))
              @ Matrix.Diagonal((1.0, 1.0, (L.CABIN_APEX_Z - L.CABIN_DOME_SPRING) / r, 1.0)))
    # props as stubs
    for name, (x, y), rr, h in (("Windsock", L.WINDSOCK_XY, 0.17, 1.0), ("Anemometer", L.ANEMO_XY, 0.26, 0.75),
                                ("Insulator", L.INSULATOR_XY, 0.35, 0.8), ("Clock", L.CLOCK_XY, 0.37, 1.2)):
        ob = cylinder(f"SM_Blockout_Prop_{name}", col, rr, h, segs=24, mats=M["cream"])
        place(ob, x, y)
    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    return root
