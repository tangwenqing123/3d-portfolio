# -*- coding: utf-8 -*-
"""Hero 2: the storm accumulator (ceramic pedestal, copper coil stack, crowned sphere)
and its electrical discharge: branching lightning bursting upward from the sphere.

Proportions re-measured on reference image_1 (camera model of layout.py): sphere r 0.21 m,
four tight coils (outer r 0.40 m) at z 1.73 .. 2.56, a collar on the column at 2.72 and a
crown ring (R 0.38 m) around the sphere's lower third.
"""
import math

import bpy
from mathutils import Matrix, Vector

from . import layout as L
from .common import (coll, cylinder, empty, lathe, new_obj, poly_tube, revolve_data, rng, ring, rot_x,
                     rounded_profile, shade_flat, shade_smooth, sphere, torus, transform, tube)


def disc_profile(r, z0, z1, rad, n=5):
    """Solid disc with a rounded top edge (lathe profile from the axis up the outside and back)."""
    pts = [(0.0, z0), (r, z0), (r, z1 - rad)]
    for i in range(1, n + 1):
        a = math.radians(90.0 * i / n)
        pts.append((r - rad + rad * math.cos(a), z1 - rad + rad * math.sin(a)))
    pts.append((0.0, z1))
    return pts


def jag(a, b, depth, amp, r, flat=0.35):
    """Midpoint-displacement polyline between a and b (lightning-like)."""
    pts = [Vector(a), Vector(b)]
    for _ in range(depth):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            seg = (q - p).length
            mid = (p + q) / 2 + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) * flat)) * seg * amp
            out += [mid, q]
        pts = out
    return pts


def _dir(deg):
    a = math.radians(deg)
    return Vector((math.cos(a), math.sin(a), 0.0))


def build_accumulator(M):
    col = coll("COL_Accumulator", "COL_StormStation")
    root = empty("GRP_Accumulator", col)
    ax, ay = L.ACCUM_XY
    at = Matrix.Translation((ax, ay, 0.0))
    R = L.ACCUM_PED_R
    zs = L.ACCUM_SPHERE_Z

    # --- ceramic pedestal: teal foot, drum, bulbous cap, teal collar
    foot = lathe("SM_Accumulator_Foot", disc_profile(0.80, 0.0, 0.10, 0.035), col, mats=M["teal"], segs=64)
    transform(foot, at)
    prof = [(0.0, 0.09), (R, 0.09), (R, 0.55), (R * 0.985, L.ACCUM_CYL_TOP)]
    n = 14
    for i in range(1, n + 1):
        s = i / n
        prof.append((0.34 + (R * 0.985 - 0.34) * (1 - s ** 2.3) ** (1 / 2.3), L.ACCUM_CYL_TOP + (L.ACCUM_DOME_TOP - L.ACCUM_CYL_TOP) * s))
    prof.append((0.0, L.ACCUM_DOME_TOP))
    ped = lathe("SM_Accumulator_Pedestal", prof, col, mats=M["cream"], segs=72)
    transform(ped, at)
    collar = lathe("SM_Accumulator_Collar", disc_profile(0.37, L.ACCUM_DOME_TOP - 0.02, L.ACCUM_DOME_TOP + 0.075, 0.03),
                   col, mats=M["teal"], segs=64)
    transform(collar, at)

    # --- copper column: ends inside the cup under the sphere, swells into a collar near the top
    zc0, zc1 = L.ACCUM_DOME_TOP + 0.05, zs - 0.30
    colu = cylinder("SM_Accumulator_Column", col, 0.10, zc1 - zc0, segs=32, mats=M["copper"], z0=zc0)
    transform(colu, at)
    swel = torus("SM_Accumulator_Collar_Top", col, 0.165, 0.068, segs=56, rsegs=16, mats=M["copper"],
                 z=L.ACCUM_COLLAR_Z)
    transform(swel, at)

    # --- coil stack: four tight rings, each tied to the column by three spokes
    rr = L.ACCUM_RING_R
    for i, z in enumerate(L.ACCUM_RING_Z):
        t = torus(f"SM_Accumulator_Coil_{i + 1}", col, rr, 0.078, segs=72, rsegs=16, mats=M["copper"], z=z)
        transform(t, at)
        lines = [[_dir(120.0 * k + 40.0 * i) * 0.07 + Vector((0, 0, z)),
                  _dir(120.0 * k + 40.0 * i) * rr + Vector((0, 0, z))] for k in range(3)]
        sp = poly_tube(f"SM_Accumulator_Coil_{i + 1}_Spokes", col, lines, 0.014, mats=M["copper"], segs=10)
        transform(sp, at)

    # --- cup, sphere and crown
    cup = lathe("SM_Accumulator_Cup", [(0.0, zs - 0.39), (0.09, zs - 0.39), (0.16, zs - 0.32), (0.16, zs - 0.195),
                                       (0.13, zs - 0.17), (0.0, zs - 0.17)], col, mats=M["copper"], segs=48)
    transform(cup, at)
    sph = sphere("SM_Accumulator_Sphere", col, L.ACCUM_SPHERE_R, segs=48, rings=24, mats=M["copper"])
    transform(sph, at @ Matrix.Translation((0, 0, zs)))
    zcr = zs - 0.08
    cr = torus("SM_Accumulator_Crown_Ring", col, 0.38, 0.018, segs=56, rsegs=10, mats=M["copper"], z=zcr)
    transform(cr, at)
    for k in range(4):
        d = _dir(30 + 90 * k)
        post = poly_tube(f"SM_Accumulator_Crown_Post_{k + 1}", col,
                         [[d * 0.09 + Vector((0, 0, L.ACCUM_COLLAR_Z - 0.02)), d * 0.38 + Vector((0, 0, zcr - 0.01))]],
                         0.014, mats=M["copper"], segs=10)
        transform(post, at)
        kn = sphere(f"SM_Accumulator_Crown_Knob_{k + 1}", col, 0.045, segs=20, rings=10, mats=M["copper"])
        transform(kn, at @ Matrix.Translation((d.x * 0.38, d.y * 0.38, zcr + 0.05)))
        # short arc from the sphere to each crown knob (both ends buried in their host)
        p0 = d * 0.15 + Vector((0, 0, zs - 0.09))
        p1 = d * 0.37 + Vector((0, 0, zcr + 0.05))
        arc = jag(p0, p1, 3, 0.16, rng(41 + k), flat=1.0)
        a1 = poly_tube(f"SM_Accumulator_Arc_{k + 1}_Core", col, [arc], 0.0075, mats=M["emit_core"], segs=6)
        transform(a1, at)
        a2 = poly_tube(f"SM_Accumulator_Arc_{k + 1}_Glow", col, [arc], 0.022, mats=M["emit_glow"], segs=8,
                       end_trim=0.0025)
        transform(a2, at)

    # --- discharge: a crown of thin, sharp bolts bursting upward from the sphere
    top = Vector((0.0, 0.0, zs + L.ACCUM_SPHERE_R - 0.05))
    r = rng(771388)

    def bolt(p0, p1, depth, amp, r0, r1):
        pts = jag(p0, p1, depth, amp, r, flat=1.0)
        n = len(pts)
        return pts, [r0 + (r1 - r0) * (i / (n - 1)) ** 0.8 for i in range(n)]

    # (end offset from the sphere top, jag depth, roughness, start radius, tip radius)
    specs = [((-0.60, 0.08, 0.98), 5, 0.11, 0.0095, 0.0025),    # long, up and to image-left
             ((0.56, 0.06, 1.08), 5, 0.11, 0.0095, 0.0025),     # long, up and to image-right
             ((-0.74, -0.06, 0.56), 5, 0.13, 0.0075, 0.0022),   # left
             ((0.72, -0.04, 0.62), 5, 0.13, 0.0075, 0.0022),    # right
             ((0.06, 0.30, 0.92), 5, 0.13, 0.0065, 0.0022)]     # back
    mains = []
    for end, depth, amp, r0, r1 in specs:
        p0 = top + Vector((0.04 * r.gauss(0, 1), 0.04 * r.gauss(0, 1), 0.0))
        mains.append(bolt(p0, top + Vector(end), depth, amp, r0, r1))
    forks = []
    for i, fracs in ((0, (0.40, 0.62)), (1, (0.38, 0.60)), (2, (0.50,)), (3, (0.50,))):
        line = mains[i][0]
        for f in fracs:
            st = line[int(f * (len(line) - 1))]
            forks.append(bolt(st, st + Vector((r.uniform(-0.40, 0.40), r.uniform(-0.10, 0.10), r.uniform(0.14, 0.36))),
                              4, 0.22, 0.0050, 0.0012))
    core_main = poly_tube("SM_Accumulator_Discharge_Main", col, [m[0] for m in mains], 1.0, mats=M["emit_core"],
                          segs=8, radii=[m[1] for m in mains])
    core_br = poly_tube("SM_Accumulator_Discharge_Forks", col, [m[0] for m in forks], 1.0, mats=M["emit_core"],
                        segs=6, radii=[m[1] for m in forks])
    # glow sleeve: ends pulled in so its caps never share a plane with the core's caps
    glow = poly_tube("SM_Accumulator_Discharge_Glow", col, [m[0] for m in mains] + [m[0] for m in forks], 0.013,
                     mats=M["emit_glow"], segs=8, end_trim=0.0025)
    for ob in (core_main, core_br, glow):
        transform(ob, at)

    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    return {"root": root, "sphere_top": Vector((ax, ay, zs + L.ACCUM_SPHERE_R)), "bolt_top": Vector((ax, ay, zs + 1.05))}
