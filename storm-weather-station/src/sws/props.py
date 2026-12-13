# -*- coding: utf-8 -*-
"""Supporting props: inlaid copper track with clamps, windsock, cup anemometer, insulator
and the copper grounding straps that tie everything to the ring wall."""
import math

import bpy
from mathutils import Matrix, Vector

from . import layout as L
from .common import (coll, cylinder, empty, lathe, new_obj, polar, revolve_data, ring, rot_x, rot_y, rot_z,
                     rounded_box, rounded_profile, shade_smooth, sphere, torus, transform, tube)


def disc_profile(r, z0, z1, rad, n=5):
    pts = [(0.0, z0), (r, z0), (r, z1 - rad)]
    for i in range(1, n + 1):
        a = math.radians(90.0 * i / n)
        pts.append((r - rad + rad * math.cos(a), z1 - rad + rad * math.sin(a)))
    pts.append((0.0, z1))
    return pts


def build_props(M, info=None):
    col = coll("COL_Props", "COL_StormStation")
    root = empty("GRP_Props", col)
    out = {}

    # ------------------------------------------------------------------ copper track + clamps
    r0, r1 = L.TRACK_R - L.TRACK_W / 2, L.TRACK_R + L.TRACK_W / 2
    track = lathe("SM_Prop_Track", rounded_profile(r0, r1, -0.012, 0.007, 0.006), col, mats=M["copper"],
                  segs=192, sharp_angle=50.0)
    transform(track, Matrix.Translation((0.0, L.TRACK_CY, 0.0)))
    for k in range(12):
        a = 15.0 + 30.0 * k
        p = polar(L.TRACK_R, a, 0.0) + Vector((0.0, L.TRACK_CY, 0.0))
        cl = rounded_box(f"SM_Prop_Track_Clamp_{k + 1:02d}", col, (0.13, 0.27, 0.024), bevel=0.008, mats=M["teal"])
        transform(cl, Matrix.Translation((p.x, p.y, -0.006)) @ rot_z(-a))
        for j, s in enumerate((-1, 1)):
            rv = sphere(f"SM_Prop_Track_Clamp_{k + 1:02d}_Rivet_{j + 1}", col, 0.014, segs=12, rings=6, mats=M["copper"])
            q = rot_z(-a) @ Vector((0.0, s * 0.095, 0.0))
            transform(rv, Matrix.Translation((p.x + q.x, p.y + q.y, 0.015)))

    # ------------------------------------------------------------------ windsock
    wx, wy = L.WINDSOCK_XY
    base = lathe("SM_Prop_Windsock_Base", disc_profile(0.175, 0.0, 0.05, 0.022), col, mats=M["copper"], segs=40)
    transform(base, Matrix.Translation((wx, wy, 0.0)))
    collar = lathe("SM_Prop_Windsock_Collar", disc_profile(0.078, 0.045, 0.17, 0.02), col, mats=M["teal"], segs=32)
    transform(collar, Matrix.Translation((wx, wy, 0.0)))
    pole = cylinder("SM_Prop_Windsock_Pole", col, 0.024, 0.88, segs=20, mats=M["copper"], z0=0.15)
    transform(pole, Matrix.Translation((wx, wy, 0.0)))
    piv = sphere("SM_Prop_Windsock_Pivot", col, 0.056, segs=24, rings=12, mats=M["copper"])
    transform(piv, Matrix.Translation((wx, wy, 1.035)))
    d = Vector((0.94, -0.12, 0.26)).normalized()      # the sock streams towards image-right (reference)
    Lc = 0.74
    sock_prof = [(0.062, Lc), (0.168, 0.0), (0.152, 0.0), (0.048, Lc)]
    sock = lathe("SM_Prop_Windsock_Sock", sock_prof, col, mats=M["windsock"], segs=40, sharp_angle=60.0)
    shade_smooth(sock, 80.0)
    SM = Matrix.Translation((wx, wy, 1.045)) @ d.to_track_quat("X", "Z").to_matrix().to_4x4() @ rot_y(90.0)
    transform(sock, SM @ Matrix.Translation((0.0, 0.05, 0.0)))
    hoop = torus("SM_Prop_Windsock_Hoop", col, 0.165, 0.013, segs=40, rsegs=8, mats=M["copper"])
    transform(hoop, SM @ Matrix.Translation((0.0, 0.05, 0.0)))
    link = cylinder("SM_Prop_Windsock_Link", col, 0.012, 0.07, segs=10, mats=M["copper"], z0=0.0)
    transform(link, SM @ Matrix.Translation((0.0, 0.0, -0.02)) @ rot_x(90))

    # ------------------------------------------------------------------ cup anemometer
    ax, ay = L.ANEMO_XY
    b1 = lathe("SM_Prop_Anemometer_Base", [(0.0, 0.0), (0.27, 0.0), (0.27, 0.06), (0.245, 0.075), (0.215, 0.075),
                                           (0.215, 0.14), (0.195, 0.155), (0.0, 0.155)], col, mats=M["cream"], segs=48)
    transform(b1, Matrix.Translation((ax, ay, 0.0)))
    dome_prof = [(0.0, 0.15), (0.175, 0.15)] + [(0.175 * math.cos(math.pi / 2 * i / 8), 0.15 + 0.13 * math.sin(math.pi / 2 * i / 8))
                                                for i in range(1, 8)] + [(0.0, 0.28)]
    dome = lathe("SM_Prop_Anemometer_Dome", dome_prof, col, mats=M["teal"], segs=48)
    transform(dome, Matrix.Translation((ax, ay, 0.0)))
    shaft = cylinder("SM_Prop_Anemometer_Shaft", col, 0.022, 0.36, segs=16, mats=M["copper"], z0=0.26)
    transform(shaft, Matrix.Translation((ax, ay, 0.0)))
    hub = sphere("SM_Prop_Anemometer_Hub", col, 0.042, segs=20, rings=10, mats=M["copper"])
    transform(hub, Matrix.Translation((ax, ay, 0.62)))
    cup_prof = [(0.0, 0.0)] + [(0.098 * math.sin(math.pi / 2 * i / 8), 0.098 * math.cos(math.pi / 2 * i / 8)) for i in range(1, 8)] + \
               [(0.098, 0.0), (0.084, 0.0)] + [(0.084 * math.sin(math.pi / 2 * i / 8), 0.084 * math.cos(math.pi / 2 * i / 8))
                                               for i in range(7, 0, -1)] + [(0.0, 0.084)]
    for k, az in enumerate((18.0, 138.0, 258.0)):
        u = polar(1.0, az)
        arm = new_obj(f"SM_Prop_Anemometer_Arm_{k + 1}",
                      *revolve_data([(0.0, 0.03), (0.012, 0.03), (0.012, 0.30), (0.0, 0.30)], segs=12)[:2], col,
                      mats=M["copper"], smooth=True)
        transform(arm, Matrix.Translation((ax, ay, 0.62)) @ u.to_track_quat("Z", "Y").to_matrix().to_4x4())
        cup = lathe(f"SM_Prop_Anemometer_Cup_{k + 1}", cup_prof, col, mats=M["teal"], segs=32)
        tang = Vector((math.cos(math.radians(az)), -math.sin(math.radians(az)), 0.0))
        # cup opening faces along the tangent (scoops the wind)
        transform(cup, Matrix.Translation((ax + u.x * 0.30, ay + u.y * 0.30, 0.62)) @ (-tang).to_track_quat("Z", "Y").to_matrix().to_4x4())

    # ------------------------------------------------------------------ insulator on a pad
    ix, iy = L.INSULATOR_XY
    pad = lathe("SM_Prop_Insulator_Pad", disc_profile(0.36, 0.0, 0.07, 0.028), col, mats=M["terracotta"], segs=48)
    transform(pad, Matrix.Translation((ix, iy, 0.0)))
    ibase = lathe("SM_Prop_Insulator_Base", [(0.0, 0.065), (0.27, 0.065), (0.26, 0.14), (0.21, 0.21), (0.155, 0.25),
                                             (0.0, 0.25)], col, mats=M["cream"], segs=48)
    transform(ibase, Matrix.Translation((ix, iy, 0.0)))
    iring = ring("SM_Prop_Insulator_Ring", col, 0.10, 0.185, 0.05, segs=40, mats=M["teal"], z0=0.235)
    transform(iring, Matrix.Translation((ix, iy, 0.0)))
    post = cylinder("SM_Prop_Insulator_Post", col, 0.034, 0.66, segs=16, mats=M["copper"], z0=0.26)
    transform(post, Matrix.Translation((ix, iy, 0.0)))
    for k in range(5):
        dsc = lathe(f"SM_Prop_Insulator_Disc_{k + 1}", disc_profile(0.185, 0.40 + 0.095 * k, 0.455 + 0.095 * k, 0.022),
                    col, mats=M["cream"], segs=48)
        transform(dsc, Matrix.Translation((ix, iy, 0.0)))
    # copper loop around the post: a 200 deg hoop in the vertical plane, its bottom buried in the
    # post and the lowest skirt (z = 0 is the torus plane; 170 deg turns the opening upwards)
    hoop2 = torus("SM_Prop_Insulator_Loop", col, 0.215, 0.013, segs=40, rsegs=8, mats=M["copper"], arc=200.0)
    transform(hoop2, Matrix.Translation((ix, iy, 0.72)) @ rot_x(90.0) @ rot_z(170.0))
    cap = sphere("SM_Prop_Insulator_Cap", col, 0.05, segs=16, rings=8, mats=M["copper"])
    transform(cap, Matrix.Translation((ix, iy, 0.925)))

    # ------------------------------------------------------------------ grounding straps
    if info and "cabin" in info:
        s0 = info["cabin"]["strap_start"]
        a, b = Vector((ix, iy, 0.0)), Vector(s0)
        m1 = a + (b - a).normalized() * 0.30
        m1.z = 0.27
        m2 = a + (b - a).normalized() * 0.62
        m2.z = 0.135
        tube("SM_Prop_Strap_Cabin_Insulator", col, [[b, m2, m1, a + Vector((0.0, 0.0, 0.10))]], 0.02, mats=M["copper"], segs=10)
        # insulator -> over the parapet -> down the outer face
        u = Vector((ix, iy, 0.0)).normalized()
        t = Vector((-u.y, u.x, 0.0))
        p_in = u * (L.PARA_R_IN + 0.02)
        p_top = u * ((L.PARA_R_IN + L.R_OUT) / 2) + Vector((0, 0, L.PARA_TOP_H + 0.012))
        p_out = u * (L.R_OUT + 0.012) + Vector((0, 0, L.PARA_TOP_H - 0.10))
        p_dn = u * (L.R_OUT + 0.012) + Vector((0, 0, -0.5))
        tube("SM_Prop_Strap_Insulator_Wall", col,
             [[a + Vector((0, 0, 0.09)), Vector((ix, iy, 0.03)) + u * 0.5, p_in + Vector((0, 0, 0.03)),
               p_top, p_out, p_dn]], 0.02, mats=M["copper"], segs=10)
        # anemometer -> parapet -> down the outer face (copper tab seen at the front)
        au = Vector((ax, ay, 0.0)).normalized()
        q_in = au * (L.PARA_R_IN + 0.02) + Vector((0, 0, 0.024))
        q_top = au * ((L.PARA_R_IN + L.R_OUT) / 2) + Vector((0, 0, L.PARA_TOP_H + 0.012))
        q_out = au * (L.R_OUT + 0.012) + Vector((0, 0, L.PARA_TOP_H - 0.12))
        q_dn = au * (L.R_OUT + 0.012) + Vector((0, 0, -0.45))
        tube("SM_Prop_Strap_Anemometer_Wall", col,
             [[Vector((ax, ay, 0.03)) + au * 0.22, q_in, q_top, q_out, q_dn]], 0.02, mats=M["copper"], segs=10)

    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    return out
