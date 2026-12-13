# -*- coding: utf-8 -*-
"""Hero 1: the countdown console.

Size, position and front layout come from reference image_1: its front-bottom corners were
back-projected through the hero camera (1.70 m front, yaw 23.5 deg, 2.0 m tall) and every front
feature was projected onto that plane. Look (labels, "00 s", person-safe icon, teal bezel) per
image_2.

Built in a local frame (front facing -Y, X = right seen from the front, Z = up) and then rotated
/ translated into the courtyard. The front is one flat cream face: display, keypad, START button,
icons and labels are plates standing on it, each with its own depth so no two front/back faces
share a plane.
"""
import math

import bpy
from mathutils import Matrix, Vector

from . import layout as L
from .common import (coll, cylinder_data, empty, extrude_data, join, new_obj, poly_tube, rot_x, rot_z,
                     rounded_box, rounded_rect_pts, sphere, text_mesh, torus, transform, tube)

Z0 = 0.10          # body base (sunk into the plinth)
BASE_H = 0.15      # top of the terracotta plinth
TAPER_Y = 0.08
SHEAR = 0.045      # the front leans back by this much over the body height


def build_console(M):
    col = coll("COL_Console", "COL_StormStation")
    root = empty("GRP_Console", col)
    W, H, D, TX = L.CONSOLE_W, L.CONSOLE_H, L.CONSOLE_D, L.CONSOLE_TAPER
    HB = H - Z0

    def t_of(z):
        return (z - Z0) / HB

    def yf(z):   # front face y at height z (more negative = towards the viewer)
        t = t_of(z)
        return -(D / 2) * (1 - TAPER_Y * t) + SHEAR * t

    def plate(name, w, h, r, cx, cz, proud, thick, mat, n=6, zref=None):
        """Rounded-rect plate standing on the front face: its face `proud` m in front of the body at
        height zref (a whole flat assembly passes the same zref so it cannot sink into the lean)."""
        v, f = extrude_data(rounded_rect_pts(w, h, r, n=n, cx=cx, cy=cz), thick, axis="Y",
                            d0=yf(zref if zref is not None else cz) - proud)
        return new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)

    def disc(name, r, cx, cz, proud, mat, extra=0.05, r_top=None, segs=64):
        """Round button / knob with its face `proud` of the front (axis along -Y)."""
        ob = new_obj(name, *cylinder_data(r, proud + extra, segs=segs, r_top=r_top), col, mats=mat,
                     smooth=True, sharp_angle=35.0)
        transform(ob, Matrix.Translation((cx, yf(cz) + extra, cz)) @ rot_x(90))
        return ob

    def label(name, body, size, cx, cz, mat, proud, bold=False, extrude=0.003, zref=None, spacing=1.0):
        t = text_mesh(name, col, body, size, mats=mat, extrude=extrude, bold=bold, spacing=spacing)
        transform(t, Matrix.Translation((cx, yf(zref if zref is not None else cz) - proud + extrude - 0.001, cz))
                  @ rot_x(90))
        return t

    def icon_part(name, pts, y, mat, thick=0.014, sink=0.012):
        """Flat icon extruded along -Y from a front face at depth y; its back sits `sink` m inside the host."""
        v, f = extrude_data(pts, thick + sink, axis="Y", d0=y - thick)
        return new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)

    # ------------------------------------------------------------------ body
    base = rounded_box("SM_Console_Base", col, (W + 0.12, D + 0.32, 0.035), bevel=0.012, segments=3, mats=M["teal"])
    plinth = rounded_box("SM_Console_Plinth", col, (W + 0.06, D + 0.24, BASE_H - 0.03), bevel=0.03, segments=4,
                         mats=M["terracotta"])
    transform(plinth, Matrix.Translation((0.0, 0.0, 0.03)))
    body = rounded_box("SM_Console_Body", col, (W, D, HB), bevel=0.085, segments=5, mats=M["cream"],
                       taper_x=TX, taper_y=TAPER_Y, shear_y=SHEAR)
    transform(body, Matrix.Translation((0.0, 0.0, Z0)))

    # ------------------------------------------------------------------ display: screen + alarm tile in one bezel
    zc, xc = 1.51, -0.10                       # bezel centre (reference: z 1.51, 0.10 left of centre)
    plate("SM_Console_Bezel", 1.14, 0.62, 0.06, xc, zc, 0.040, 0.13, M["teal"])
    scx = xc - 0.115                           # screen sits in the trim's left three quarters
    # copper rim only around the screen (image_2): the tile column stays teal like the bezel
    plate("SM_Console_Bezel_Trim", 0.78, 0.52, 0.04, scx, zc, 0.050, 0.12, M["copper"])
    plate("SM_Console_Screen", 0.72, 0.46, 0.03, scx, zc, 0.056, 0.11, M["screen"])
    tx, tz = xc + 0.37, zc + 0.02
    plate("SM_Console_Alarm_Tile", 0.22, 0.22, 0.04, tx, tz, 0.058, 0.10, M["tile"], zref=zc)
    # seven-segment "00" + unit "s", all referenced to the display plane; the six segments of a
    # digit are laid out edge to edge with a hairline gap (overlapping plates would z-fight)
    dz, dw, dh, st, g = zc + 0.01, 0.22, 0.40, 0.040, 0.004
    vh = dh / 2 - st - 2 * g                   # vertical segment length
    segs = {"a": (0, dh / 2 - st / 2, dw - st * 0.5, st), "d": (0, -dh / 2 + st / 2, dw - st * 0.5, st),
            "f": (-dw / 2 + st / 2, (dh / 2 - st) / 2, st, vh), "b": (-dw / 2 + st / 2, -(dh / 2 - st) / 2, st, vh),
            "e": (dw / 2 - st / 2, (dh / 2 - st) / 2, st, vh), "c": (dw / 2 - st / 2, -(dh / 2 - st) / 2, st, vh)}
    for i, dcx in enumerate((scx - 0.165, scx + 0.085)):
        parts = [plate(f"SM_Console_Digit_{i + 1}_{s}", w, h, min(w, h) * 0.22, dcx + x, dz + z, 0.062, 0.06,
                       M["emit_seg"], n=4, zref=zc) for s, (x, z, w, h) in segs.items()]
        join(parts, f"SM_Console_Digit_{i + 1}", col)
    label("SM_Console_Label_s", "s", 0.15, scx + 0.275, zc - 0.08, M["emit_seg"], 0.062, bold=True, extrude=0.004, zref=zc)
    label("SM_Console_Label_Cycle", "CYCLE COMPLETE", 0.030, xc - 0.02, 1.875, M["label"], 0.004, bold=True)
    label("SM_Console_Label_Discharging", "DISCHARGING", 0.030, xc, 1.14, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ keypad (1-9, CLEAR, 0) + START
    cols = (-0.39, -0.12, 0.15)
    rows = (1.00, 0.795, 0.59, 0.385)
    keys = (("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("CLEAR", "0", None))
    kw, kh = 0.22, 0.165
    for r, z in enumerate(rows):
        for c, x in enumerate(cols):
            cap = keys[r][c]
            if cap is None:
                continue
            teal = cap == "CLEAR"
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Base", kw + 0.03, kh + 0.03, 0.026, x, z, 0.012, 0.06, M["copper"])
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Cap", kw, kh, 0.022, x, z, 0.040, 0.036, M["teal"] if teal else M["cream"])
            label(f"SM_Console_Key_{r * 3 + c + 1:02d}_Text", cap, 0.038 if teal else 0.10, x, z - 0.004,
                  M["cream"] if teal else M["dark_text"], 0.044, bold=True, extrude=0.0025, spacing=1.25 if teal else 1.0)
    # START: three nested cylinders, each with its own (hidden) back plane
    sx, sz, sr = 0.55, 0.60, 0.235
    disc("SM_Console_Start_Ring", sr + 0.035, sx, sz, 0.030, M["teal"], extra=0.050)
    disc("SM_Console_Start_Rim", sr + 0.012, sx, sz, 0.055, M["copper"], extra=0.046)
    disc("SM_Console_Start_Button", sr, sx, sz, 0.085, M["orange"], extra=0.030, r_top=sr * 0.985)
    label("SM_Console_Label_Start", "START", 0.082, sx, sz, M["dark_text"], 0.090, bold=True)
    label("SM_Console_Label_Manual", "MANUAL", 0.030, sx - 0.08, sz + sr + 0.07, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ "person safe" tile icon + amber bolt
    tile_front = yf(zc) - 0.058
    # the outline is five bars that abut edge to edge (a ring polygon with a bridge would be
    # re-triangulated across its opening)
    bars = [[(-0.052, 0.082), (0.052, 0.082), (0.052, 0.069), (-0.052, 0.069)],
            [(-0.052, 0.069), (-0.039, 0.069), (-0.039, -0.014), (-0.052, -0.014)],
            [(0.039, 0.069), (0.052, 0.069), (0.052, -0.014), (0.039, -0.014)],
            [(-0.052, -0.014), (0.0, -0.088), (0.0, -0.075), (-0.039, -0.014)],
            [(0.0, -0.088), (0.052, -0.014), (0.039, -0.014), (0.0, -0.075)]]
    for i, pts in enumerate(bars):
        icon_part(f"SM_Console_Alarm_Icon_Shield_{i + 1}", [(tx + x, tz + z) for (x, z) in pts], tile_front,
                  M["emit_lock"], thick=0.012, sink=0.010)
    head = [(tx + 0.021 * math.cos(2 * math.pi * i / 20), tz + 0.034 + 0.021 * math.sin(2 * math.pi * i / 20))
            for i in range(20)]
    icon_part("SM_Console_Alarm_Icon_Head", head, tile_front, M["emit_lock"], thick=0.015, sink=0.009)
    icon_part("SM_Console_Alarm_Icon_Body", rounded_rect_pts(0.046, 0.054, 0.018, n=4, cx=tx, cy=tz - 0.024),
              tile_front, M["emit_lock"], thick=0.015, sink=0.009)
    # earth symbol on the bezel under the tile (image_2); each bar reaches back into the bezel
    for i, (z0, z1, bw) in enumerate(((zc - 0.2045, zc - 0.1955, 0.11), (zc - 0.2285, zc - 0.2195, 0.07),
                                      (zc - 0.2525, zc - 0.2435, 0.03), (zc - 0.196, zc - 0.075, 0.012))):
        pts = [(tx - bw / 2, z0), (tx + bw / 2, z0), (tx + bw / 2, z1), (tx - bw / 2, z1)]
        v, f = extrude_data(pts, (yf(zc) - 0.040) - (tile_front - 0.004) + 0.006, axis="Y", d0=tile_front - 0.004)
        new_obj(f"SM_Console_Alarm_Earth_{i + 1}", v, f, col, mats=M["ground_sym"], smooth=True, sharp_angle=40.0)

    bx, bz, bs = 0.33, 1.00, 0.40                 # between keypad and START, under the display (image_1)
    bolt = [(-0.035, 0.20), (0.075, 0.20), (0.012, 0.062), (0.105, 0.062), (-0.055, -0.20), (-0.005, -0.005), (-0.10, -0.005)]
    icon_part("SM_Console_Bolt_Icon", [(bx + x * bs, bz + z * bs) for (x, z) in bolt], yf(bz) - 0.010,
              M["emit_bolt_icon"], thick=0.010, sink=0.016)

    # ------------------------------------------------------------------ plinth hardware: knobs, foot, earth symbol
    knobs = []
    for i, x in enumerate((-0.70, 0.70)):
        y = -(D / 2) - 0.06                      # on the plinth ledge, in front of the body
        kn = new_obj(f"SM_Console_Knob_{i + 1}", *cylinder_data(0.062, 0.08, segs=28, r_top=0.052), col,
                     mats=M["copper"], smooth=True)
        transform(kn, Matrix.Translation((x, y, BASE_H - 0.01)))
        kb = sphere(f"SM_Console_Knob_{i + 1}_Ball", col, 0.045, segs=20, rings=10, mats=M["copper"])
        transform(kb, Matrix.Translation((x, y, BASE_H + 0.085)))
        knobs.append(Vector((x, y, BASE_H + 0.03)))
    foot = rounded_box("SM_Console_Foot", col, (0.90, 0.22, 0.13), bevel=0.03, segments=4, mats=M["teal"])
    transform(foot, Matrix.Translation((0.0, -(D / 2) - 0.21, 0.0)))
    fx, fy, fz = 0.0, -(D / 2) - 0.32, 0.065
    thick = 0.014
    for i, (dz2, bw) in enumerate(((0.0, 0.17), (-0.021, 0.11), (-0.042, 0.06))):
        v, f = extrude_data(rounded_rect_pts(bw, 0.009, 0.0045, n=3, cx=fx, cy=fz + dz2), thick + 0.012,
                            axis="Y", d0=fy - thick)
        new_obj(f"SM_Console_Foot_Ground_Bar_{i + 1}", v, f, col, mats=M["ground_sym"], smooth=True, sharp_angle=40.0)
    # the stem crosses the top bar a few mm behind the bars' front face: connected, never coplanar
    v, f = extrude_data(rounded_rect_pts(0.014, 0.034, 0.007, n=3, cx=fx, cy=fz + 0.0215), 0.011 + 0.009,
                        axis="Y", d0=fy - 0.011)
    new_obj("SM_Console_Foot_Ground_Stem", v, f, col, mats=M["ground_sym"], smooth=True, sharp_angle=40.0)

    # ------------------------------------------------------------------ grounding cables (console-local space)
    CM = Matrix.Translation((L.CONSOLE_XY[0], L.CONSOLE_XY[1], 0.0)) @ rot_z(L.CONSOLE_YAW)
    to_local = CM.inverted()
    knob_l, knob_r = knobs[0], knobs[1]
    ane = to_local @ Vector((L.ANEMO_XY[0], L.ANEMO_XY[1], 0.024))
    acc = to_local @ Vector((L.ACCUM_XY[0], L.ACCUM_XY[1], 0.024))
    p1 = knob_r + Vector((-0.06, -0.22, 0.0))
    p1.z = 0.024
    mid = (p1 + ane) / 2 + (p1 - ane).normalized().orthogonal() * 0.25
    mid.z = 0.024
    tube("SM_Console_Cable_Right", col, [[knob_r, knob_r + Vector((-0.03, -0.07, -0.045)), p1, mid,
                                          ane + (p1 - ane).normalized() * 0.30]], 0.021, mats=M["copper"], segs=12)
    p2 = knob_l + Vector((-0.12, -0.24, 0.0))
    p2.z = 0.024
    tube("SM_Console_Cable_Left", col, [[knob_l, knob_l + Vector((0, -0.07, -0.06)), p2, p2 - Vector((0.6, 0.1, 0.0)),
                                         acc + (p2 - acc).normalized() * 0.82]], 0.021, mats=M["copper"], segs=12)

    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    root.matrix_world = CM
    return {"root": root, "knob_r": knob_r, "knob_l": knob_l}
