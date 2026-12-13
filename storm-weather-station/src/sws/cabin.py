# -*- coding: utf-8 -*-
"""Hero 3: the Faraday cabin — a capsule pod on a two-step podium with a tall arched doorway
(teal frame with rivets), warm interior, copper pipe over the arch and a grounding shield."""
import math

import bpy
from mathutils import Matrix, Vector

from . import layout as L
from .common import (arch_pts, boolean, coll, cylinder, cylinder_data, empty, extrude_data,
                     face_matrix, lathe, new_obj, polar, revolve_data, ring, rot_z, rounded_box, shade_smooth,
                     sphere, torus, transform, tube)

T = 0.10   # shell thickness


def disc_profile(r, z0, z1, rad, n=5):
    pts = [(0.0, z0), (r, z0), (r, z1 - rad)]
    for i in range(1, n + 1):
        a = math.radians(90.0 * i / n)
        pts.append((r - rad + rad * math.cos(a), z1 - rad + rad * math.sin(a)))
    pts.append((0.0, z1))
    return pts


def build_cabin(M):
    col = coll("COL_Cabin", "COL_StormStation")
    root = empty("GRP_Cabin", col)
    cx, cy = L.CABIN_XY
    R, ZB, ZS, ZA = L.CABIN_R, L.CABIN_BASE_H, L.CABIN_DOME_SPRING, L.CABIN_APEX_Z
    at = Matrix.Translation((cx, cy, 0.0))

    # ------------------------------------------------------------------ podium (clipped at the ring wall)
    r_low, r_high = L.CABIN_PODIUM_R
    low = lathe("SM_Cabin_Podium_Low", disc_profile(r_low, 0.0, 0.13, 0.03), col, mats=M["teal"], segs=112)
    high = lathe("SM_Cabin_Podium_High", disc_profile(r_high, 0.12, ZB, 0.03), col, mats=M["copper"], segs=112)
    for ob in (low, high):
        transform(ob, at)
    bpy.context.view_layer.update()
    for ob in (low, high):
        clip = ring("CUT_Podium_Clip", col, L.R_IN - 0.012, L.R_IN + 3.0, 1.0, segs=160, z0=-0.2)
        boolean(ob, [clip])
        shade_smooth(ob, 40.0)

    # ------------------------------------------------------------------ capsule shell (stucco outside, warm plaster inside)
    n = 20
    prof = [(R, ZB - 0.03), (R, ZS)]
    prof += [(R * math.cos(math.pi / 2 * i / n), ZS + (ZA - ZS) * math.sin(math.pi / 2 * i / n)) for i in range(1, n + 1)]
    prof += [((R - T) * math.cos(math.pi / 2 * i / n), ZS + (ZA - T - ZS) * math.sin(math.pi / 2 * i / n))
             for i in range(n, 0, -1)]
    prof += [(R - T, ZS), (R - T, ZB - 0.03)]
    v, f, qidx, _ = revolve_data(prof, segs=128, loop=True)
    face_mats = [1 if (n + 2) <= j <= (2 * n + 2) else 0 for j in qidx]
    shell = new_obj("SM_Cabin_Shell", v, f, col, mats=[M["stucco"], M["interior"]], face_mats=face_mats,
                    smooth=True, sharp_angle=50.0)
    transform(shell, at)
    band = ring("SM_Cabin_Base_Band", col, R - 0.02, R + 0.028, 0.174, segs=128, mats=M["teal"], z0=ZB - 0.024)
    transform(band, at)
    floor = cylinder("SM_Cabin_Floor", col, R - T + 0.004, 0.035, segs=96, mats=M["cabin_floor"], z0=ZB - 0.02)
    transform(floor, at)

    # door frame: local +Y = outward (cabin door azimuth), X = tangential, Z = up
    DM = at @ rot_z(-L.CABIN_DOOR_AZ)
    hw_out, band_w, sp = L.CABIN_DOOR_R_OUT, L.CABIN_DOOR_BAND, L.CABIN_SPRING
    hw_in = hw_out - band_w
    # the reveal sits 12 mm inside the band: a flush reveal would share the band's inner face plane
    cut_pts = [(x, z - 0.08) for (x, z) in arch_pts(hw_in + 0.012, sp)]
    cutter = new_obj("CUT_Cabin_Door", *extrude_data(cut_pts, 1.5, axis="Y", d0=0.25), col)
    transform(cutter, DM)
    bpy.context.view_layer.update()
    boolean(shell, [cutter])
    shade_smooth(shell, 50.0)

    def on_capsule(u, z, Rs):
        """Front-view (u, z) projected along the door axis onto a coaxial capsule of radius Rs."""
        if z <= ZS:
            return (u, math.sqrt(max(Rs * Rs - u * u, 1e-4)), z)
        return (u, math.sqrt(max(Rs * Rs - u * u - (z - ZS) ** 2, 1e-4)), z)

    # frame band bent onto the capsule (front 9 cm proud, back 6 cm recessed), built as a closed
    # segmented tube. One curved n-gon per face would triangulate into slanted sheets cutting
    # 3-5 cm inside the intended surface (and leave the jamb rivets hanging in the air).
    rb = hw_out - band_w / 2
    n_jamb, n_arch = 8, 28
    stations = [(-rb, 0.02 + (sp - 0.02) * i / n_jamb, -1.0, 0.0) for i in range(n_jamb + 1)]
    for i in range(1, n_arch):
        a = math.pi - math.pi * i / n_arch
        stations.append((rb * math.cos(a), sp + rb * math.sin(a), math.cos(a), math.sin(a)))
    stations += [(rb, sp - (sp - 0.02) * i / n_jamb, 1.0, 0.0) for i in range(n_jamb + 1)]
    fv, ff = [], []
    for (uc, zc, nu, nz) in stations:
        for (s, rs) in ((-1.0, R + 0.09), (1.0, R + 0.09), (1.0, R - 0.06), (-1.0, R - 0.06)):
            fv.append(on_capsule(uc + s * band_w / 2 * nu, zc + s * band_w / 2 * nz, rs))
    ns = len(stations)
    for i in range(ns - 1):
        for k in range(4):
            k2 = (k + 1) % 4
            a0, a1 = i * 4, (i + 1) * 4
            ff.append((a0 + k, a0 + k2, a1 + k2, a1 + k))
    ff.append((3, 2, 1, 0))                                 # both feet face down (inside the podium)
    e = (ns - 1) * 4
    ff.append((e, e + 1, e + 2, e + 3))
    frame = new_obj("SM_Cabin_Door_Frame", fv, ff, col, mats=M["teal"], smooth=True, sharp_angle=40.0)
    transform(frame, DM)
    rb = hw_out - band_w / 2
    rivets = [(rb * math.cos(a), sp + rb * math.sin(a))
              for a in (math.pi / 2, math.pi * 0.33, math.pi * 0.67, math.pi * 0.12, math.pi * 0.88)]
    rivets += [(sx * rb, z) for z in (0.42, 0.95, 1.50) for sx in (-1, 1)]
    for k, (u, z) in enumerate(rivets):
        rv = sphere(f"SM_Cabin_Door_Rivet_{k + 1:02d}", col, 0.028, segs=16, rings=8, mats=M["copper"])
        transform(rv, DM @ Matrix.Translation(on_capsule(u, z, R + 0.10)))

    # ------------------------------------------------------------------ interior: platform, cushion, lamp
    plat = rounded_box("SM_Cabin_Bed_Platform", col, (0.86, 0.58, 0.36), bevel=0.03, mats=M["cream"])
    transform(plat, DM @ Matrix.Translation((0.0, -0.40, ZB + 0.01)))
    cush = rounded_box("SM_Cabin_Cushion", col, (0.80, 0.50, 0.18), bevel=0.07, segments=4, mats=M["cushion"])
    transform(cush, DM @ Matrix.Translation((0.0, -0.40, ZB + 0.35)))
    thr = rounded_box("SM_Cabin_Threshold", col, (1.0, 0.26, 0.03), bevel=0.01, mats=M["copper"])
    transform(thr, DM @ Matrix.Translation((0.0, R - 0.02, ZB)))
    lamp_y = 0.74
    cap = cylinder("SM_Cabin_Lamp_Cap", col, 0.062, 0.03, segs=20, mats=M["copper"], r_top=0.03, z0=0.0)
    transform(cap, DM @ Matrix.Translation((0.0, lamp_y, 2.40)))
    glow = cylinder("SM_Cabin_Lamp_Glass", col, 0.046, 0.11, segs=20, mats=M["emit_cabin"], z0=0.0)
    transform(glow, DM @ Matrix.Translation((0.0, lamp_y, 2.29)))
    bot = cylinder("SM_Cabin_Lamp_Bottom", col, 0.052, 0.022, segs=20, mats=M["copper"], z0=0.0)
    transform(bot, DM @ Matrix.Translation((0.0, lamp_y, 2.268)))
    stem = cylinder("SM_Cabin_Lamp_Stem", col, 0.011, 0.45, segs=10, mats=M["copper"], z0=0.0)
    transform(stem, DM @ Matrix.Translation((0.0, lamp_y, 2.42)))          # up into the dome apex (2.85)

    # ------------------------------------------------------------------ finial + copper pipe over the arch
    fbase = cylinder("SM_Cabin_Finial_Base", col, 0.135, 0.03, segs=32, mats=M["teal"], z0=ZA - 0.012)
    transform(fbase, at)
    fstem = cylinder("SM_Cabin_Finial_Stem", col, 0.035, 0.05, segs=16, mats=M["copper"], z0=ZA + 0.015)
    transform(fstem, at)
    fknob = sphere("SM_Cabin_Finial_Knob", col, 0.075, segs=24, rings=12, mats=M["copper"])
    transform(fknob, at @ Matrix.Translation((0, 0, ZA + 0.10)) @ Matrix.Diagonal((1.0, 1.0, 0.85, 1.0)))
    Rs = R + 0.027
    rr = hw_out + 0.062
    path = [(0.0, 0.07, ZA + 0.09), on_capsule(0.0, ZA - 0.012, Rs), on_capsule(0.0, ZA - 0.05, Rs),
            on_capsule(0.0, ZA - 0.09, Rs)]
    for deg in range(84, 172, 11):
        a = math.radians(deg)
        path.append(on_capsule(rr * math.cos(a), sp + rr * math.sin(a), Rs))   # over the top to image-right
    for z in (2.10, 1.92, 1.80):
        path.append(on_capsule(-rr, z, Rs))
    pipe = tube("SM_Cabin_Pipe", col, [path], 0.027, mats=M["copper"], segs=12, resolution=10)
    transform(pipe, DM)
    end = sphere("SM_Cabin_Pipe_End", col, 0.04, segs=16, rings=8, mats=M["copper"])
    transform(end, DM @ Matrix.Translation(on_capsule(-rr, 1.80, Rs)))
    for k, idx in enumerate((7, 9, 11)):
        p = Vector(path[idx])
        d = (Vector(path[idx + 1]) - Vector(path[idx - 1])).normalized()
        c = torus(f"SM_Cabin_Pipe_Collar_{k + 1}", col, 0.036, 0.012, segs=20, rsegs=8, mats=M["teal"])
        transform(c, DM @ Matrix.Translation(p) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())

    # ------------------------------------------------------------------ grounding shield on the flank
    fm = face_matrix(Vector((cx, cy, 0.0)) + Vector(polar(R, L.CABIN_PLAQUE_AZ, 1.47)), L.CABIN_PLAQUE_AZ)

    def shield(r):
        pts = [(0.0, -1.55 * r), (r, -0.1 * r)]
        pts += [(r * math.cos(math.radians(-10 + 200 * i / 20)), 0.18 * r + r * math.sin(math.radians(-10 + 200 * i / 20)))
                for i in range(1, 20)]
        pts += [(-r, -0.1 * r)]
        return pts
    # face_matrix +Z points at the ring centre, which here is INTO the pod: negative depth is proud
    rim = new_obj("SM_Cabin_Shield_Rim", *extrude_data(shield(0.27), 0.07, axis="Z", d0=-0.05), col,
                  mats=M["copper"], smooth=True, sharp_angle=40.0)
    transform(rim, fm)
    pl = new_obj("SM_Cabin_Shield_Plate", *extrude_data(shield(0.232), 0.07, axis="Z", d0=-0.06), col,
                 mats=M["teal"], smooth=True, sharp_angle=40.0)
    transform(pl, fm)
    for i, (dz, w, h) in enumerate(((0.098, 0.024, 0.17), (0.013, 0.26, 0.026), (-0.046, 0.176, 0.026), (-0.104, 0.091, 0.026))):
        b = new_obj(f"SM_Cabin_Shield_Symbol_{i + 1}",
                    *extrude_data([(-w / 2, dz - h / 2), (w / 2, dz - h / 2), (w / 2, dz + h / 2), (-w / 2, dz + h / 2)],
                                  0.035, axis="Z", d0=-0.095), col, mats=M["ground_sym"])
        transform(b, fm)

    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    return {"root": root, "door_m": DM, "lamp": DM @ Vector((0.0, lamp_y, 2.33)),
            "strap_start": DM @ Vector((-0.62, 1.10, ZB + 0.10))}
