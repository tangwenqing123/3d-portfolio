# -*- coding: utf-8 -*-
"""One-off batch patch 7: console re-measured (2.05 x 1.85 m, yaw 12 deg) with a leaning sub-panel,
fan-shaped discharge, cabin bed/emblem, taller porthole peaks, Cycles light levels."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    for a, b in pairs:
        assert a in s, (rel, a[:70])
        s = s.replace(a, b)
    open(path, "w", encoding="utf-8").write(s)


def replace_block(rel, start_marker, end_marker, new):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    i0 = s.index(start_marker)
    i1 = s.index(end_marker)
    s = s[:i0] + new + s[i1:]
    open(path, "w", encoding="utf-8").write(s)


# ================= layout ==============================================================
patch("src/sws/layout.py", [
    ("CONSOLE_XY = (-3.50, -1.75)\nCONSOLE_YAW = 30.0", "CONSOLE_XY = (-3.26, -1.66)\nCONSOLE_YAW = 12.0"),
    ("CONSOLE_W = 2.00\nCONSOLE_H = 2.20        # body top above the floor\nCONSOLE_D = 0.50\nCONSOLE_TAPER = 0.15    # fractional narrowing at the top\n",
     "CONSOLE_W = 2.05\nCONSOLE_H = 1.90        # body top above the floor (reference: image v~235 at the top edge)\nCONSOLE_D = 0.45\nCONSOLE_TAPER = 0.06    # fractional narrowing at the top\n"),
])

# ================= console =============================================================
patch("src/sws/console.py", [
    ("Z0 = 0.20          # body base (sunk into the plinth)\nBASE_H = 0.26      # terracotta plinth height\nTAPER_Y = 0.08\nSHEAR = 0.05       # the panel leans back by this much over the body height\n",
     "Z0 = 0.10          # body base (sunk into the plinth)\nBASE_H = 0.15      # plinth height\nTAPER_Y = 0.08\nSHEAR = 0.035      # the panel leans back by this much over the body height\n"),
    ('''        kn = new_obj(f"SM_Console_Knob_{i + 1}", *cylinder_data(0.072, 0.13, segs=28, r_top=0.062), col,
                     mats=M["copper"], smooth=True)
        transform(kn, Matrix.Translation((x, y, BASE_H - 0.06)))
        kb = sphere(f"SM_Console_Knob_{i + 1}_Ball", col, 0.052, segs=20, rings=10, mats=M["copper"])
        transform(kb, Matrix.Translation((x, y, BASE_H + 0.075)))
    foot = rounded_box("SM_Console_Foot", col, (1.16, 0.26, 0.17), bevel=0.05, segments=4, mats=M["teal"])
    transform(foot, Matrix.Translation((0.13, -(D / 2 + 0.06) - 0.12, 0.0)))
    ground_symbol("SM_Console_Foot_Ground", 0.13, 0.085, 0.20, -(D / 2 + 0.06) - 0.25, M["ground_sym"])
''', '''        kn = new_obj(f"SM_Console_Knob_{i + 1}", *cylinder_data(0.062, 0.10, segs=28, r_top=0.052), col,
                     mats=M["copper"], smooth=True)
        transform(kn, Matrix.Translation((x, y, BASE_H - 0.045)))
        kb = sphere(f"SM_Console_Knob_{i + 1}_Ball", col, 0.045, segs=20, rings=10, mats=M["copper"])
        transform(kb, Matrix.Translation((x, y, BASE_H + 0.062)))
    foot = rounded_box("SM_Console_Foot", col, (1.00, 0.22, 0.13), bevel=0.04, segments=4, mats=M["teal"])
    transform(foot, Matrix.Translation((0.13, -(D / 2 + 0.06) - 0.10, 0.0)))
    ground_symbol("SM_Console_Foot_Ground", 0.13, 0.062, 0.17, -(D / 2 + 0.06) - 0.21, M["ground_sym"])
'''),
])
replace_block("src/sws/console.py",
              "    # ------------------------------------------------------------------ body\n",
              "    # ------------------------------------------------------------------ plinth hardware", '''    # ------------------------------------------------------------------ body
    k_lean = ((D / 2) * TAPER_Y + SHEAR) / HB          # the panel leans back by this many m per m of height
    plinth = rounded_box("SM_Console_Plinth", col, (W + 0.10, D + 0.12, BASE_H), bevel=0.05, segments=4,
                         mats=M["terracotta"])
    plinth_top = rounded_box("SM_Console_Plinth_Top", col, (W + 0.06, D + 0.08, 0.04), bevel=0.02, segments=3,
                             mats=M["teal"])
    transform(plinth_top, Matrix.Translation((0.0, 0.0, BASE_H - 0.02)))
    body = rounded_box("SM_Console_Body", col, (W, D, HB), bevel=0.085, segments=5, mats=M["cream"],
                       taper_x=TX, taper_y=TAPER_Y, shear_y=SHEAR)
    transform(body, Matrix.Translation((0.0, 0.0, Z0)))
    # raised control panel: terracotta outline plate with a cream face plate, leaning with the body
    pz = 1.025
    for name, pw, ph, proud, bevel, mat in (("SM_Console_Panel_Outline", 1.82, 1.73, 0.012, 0.09, M["terracotta"]),
                                            ("SM_Console_Panel", 1.76, 1.67, 0.024, 0.085, M["cream"])):
        pl = rounded_box(name, col, (pw, 0.07, ph), bevel=bevel, segments=4, mats=mat, shear_y=k_lean * ph)
        transform(pl, Matrix.Translation((-0.02, yf(pz) - proud + 0.035, pz - ph / 2)))
    top_w = W * (1 - TX)
    top_y = yf(H)
    bar = new_obj("SM_Console_Top_Bar", *cylinder_data(0.034, top_w + 0.02, segs=24), col, mats=M["copper"],
                  smooth=True)
    transform(bar, Matrix.Translation((-top_w / 2 - 0.01, top_y + 0.030, H - 0.010)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    for i, sx in enumerate((-1, 1)):
        e = sphere(f"SM_Console_Top_Bar_End_{i + 1}", col, 0.034, segs=16, rings=8, mats=M["copper"])
        transform(e, Matrix.Translation((sx * (top_w / 2 + 0.01), top_y + 0.030, H - 0.010)))

    # ------------------------------------------------------------------ display: screen + alarm tile in one bezel
    zc = 1.33                       # centre height of the flat display assembly
    xc = -0.15
    plate("SM_Console_Bezel", 1.13, 0.63, 0.05, xc, zc, 0.040, 0.13, M["terracotta"])
    plate("SM_Console_Bezel_Trim", 0.97, 0.55, 0.03, xc, zc, 0.050, 0.12, M["copper"])
    scx = xc - 0.17
    plate("SM_Console_Screen", 0.63, 0.48, 0.02, scx, zc, 0.056, 0.11, M["screen"])
    tx, tz = xc + 0.365, zc + 0.02
    plate("SM_Console_Alarm_Tile", 0.24, 0.24, 0.04, tx, tz, 0.058, 0.10, M["tile"])
    # seven-segment "00" + unit "s", all referenced to the display plane
    dz, dw, dh, st = zc + 0.01, 0.22, 0.36, 0.036
    segs = {"a": (0, dh / 2 - st / 2, dw - st * 0.5, st), "d": (0, -dh / 2 + st / 2, dw - st * 0.5, st),
            "f": (-dw / 2 + st / 2, dh / 4, st, dh / 2 - st * 1.05), "b": (-dw / 2 + st / 2, -dh / 4, st, dh / 2 - st * 1.05),
            "e": (dw / 2 - st / 2, dh / 4, st, dh / 2 - st * 1.05), "c": (dw / 2 - st / 2, -dh / 4, st, dh / 2 - st * 1.05)}
    for i, dcx in enumerate((scx - 0.19, scx + 0.04)):
        parts = [plate(f"SM_Console_Digit_{i + 1}_{s}", w, h, min(w, h) * 0.45, dcx + x, dz + z, 0.062, 0.06,
                       M["emit_seg"], n=4, zref=zc) for s, (x, z, w, h) in segs.items()]
        join(parts, f"SM_Console_Digit_{i + 1}", col)
    label("SM_Console_Label_s", "s", 0.14, scx + 0.225, zc - 0.06, M["emit_seg"], 0.062, bold=True, extrude=0.004, zref=zc)
    label("SM_Console_Label_Cycle", "CYCLE COMPLETE", 0.04, xc, 1.72, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ keypad (1-9, CLEAR, 0) + START
    cols = (-0.393, -0.048, 0.297)
    rows = (0.925, 0.71, 0.495, 0.28)
    keys = (("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("CLEAR", "0", None))
    kw, kh = 0.29, 0.17
    for r, z in enumerate(rows):
        for c, x in enumerate(cols):
            cap = keys[r][c]
            if cap is None:
                continue
            teal = cap == "CLEAR"
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Base", kw + 0.03, kh + 0.03, 0.03, x, z, 0.012, 0.06, M["copper"])
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Cap", kw, kh, 0.026, x, z, 0.040, 0.036, M["teal"] if teal else M["cream"])
            label(f"SM_Console_Key_{r * 3 + c + 1:02d}_Text", cap, 0.045 if teal else 0.115, x, z - 0.004,
                  M["cream"] if teal else M["dark_text"], 0.044, bold=True, extrude=0.0025)
    sx, sz, sr = 0.55, 0.70, 0.235
    disc("SM_Console_Start_Ring", sr + 0.035, sx, sz, 0.030, M["teal"])
    disc("SM_Console_Start_Rim", sr + 0.012, sx, sz, 0.055, M["copper"])
    disc("SM_Console_Start_Button", sr, sx, sz, 0.085, M["orange"], r_top=sr * 0.985)
    label("SM_Console_Label_Start", "START", 0.082, sx, sz, M["dark_text"], 0.090, bold=True)
    label("SM_Console_Label_Manual", "MANUAL", 0.04, sx, sz - sr - 0.065, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ alarm bell + copper bolt icon
    def icon_part(name, pts, y, mat, thick=0.014):
        v, f = extrude_data(pts, thick + 0.012, axis="Y", d0=y - thick)
        return new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)

    tile_y = yf(zc) - 0.058
    bell = [(-0.030, 0.130), (0.030, 0.130), (0.038, 0.102), (0.066, 0.078), (0.090, 0.038), (0.100, -0.028),
            (0.118, -0.054), (0.118, -0.082), (-0.118, -0.082), (-0.118, -0.054), (-0.100, -0.028),
            (-0.090, 0.038), (-0.066, 0.078), (-0.038, 0.102)]
    icon_part("SM_Console_Alarm_Bell", [(tx + x * 0.8, tz + z * 0.8) for (x, z) in bell], tile_y, M["emit_lock"])
    icon_part("SM_Console_Alarm_Base", rounded_rect_pts(0.20, 0.02, 0.009, n=3, cx=tx, cy=tz - 0.106), tile_y, M["emit_lock"])
    clap = new_obj("SM_Console_Alarm_Clapper", *cylinder_data(0.021, 0.03, segs=24), col, mats=M["emit_lock"], smooth=True)
    transform(clap, Matrix.Translation((tx, tile_y - 0.014, tz - 0.080)) @ rot_x(90))

    bx, bz = 0.44, 1.13
    bolt = [(-0.035, 0.20), (0.075, 0.20), (0.012, 0.062), (0.105, 0.062), (-0.055, -0.20), (-0.005, -0.005), (-0.10, -0.005)]
    icon_part("SM_Console_Bolt_Icon", [(bx + x * 0.45, bz + z * 0.45) for (x, z) in bolt], yf(bz) - 0.030,
              M["emit_bolt_icon"], thick=0.024)

''')

# ================= accumulator: fan of bolts, no central trunk ==========================
patch("src/sws/accumulator.py", [
    ('''    specs = [((0.44, 0.06, 1.45), 5, 0.11, 0.0115, 0.0028),    # main: up and to image-right, leaves the frame
             ((-0.70, 0.10, 0.86), 5, 0.12, 0.0090, 0.0025),   # long left
             ((0.66, -0.04, 0.80), 5, 0.13, 0.0080, 0.0025),   # right
             ((-0.44, -0.08, 0.52), 5, 0.14, 0.0065, 0.0022),   # short left
             ((0.10, 0.34, 1.12), 5, 0.14, 0.0070, 0.0022)]     # back''',
     '''    specs = [((-0.60, 0.08, 0.98), 5, 0.11, 0.0095, 0.0025),    # long, up and to image-left
             ((0.56, 0.06, 1.08), 5, 0.11, 0.0095, 0.0025),     # long, up and to image-right
             ((-0.74, -0.06, 0.56), 5, 0.13, 0.0075, 0.0022),   # left
             ((0.72, -0.04, 0.62), 5, 0.13, 0.0075, 0.0022),    # right
             ((0.06, 0.30, 0.92), 5, 0.13, 0.0065, 0.0022)]     # back'''),
    ('''    for i, fracs in ((0, (0.42,)), (1, (0.38, 0.64)), (2, (0.46,))):''',
     '''    for i, fracs in ((0, (0.40, 0.62)), (1, (0.38, 0.60)), (2, (0.50,)), (3, (0.50,))):'''),
])

# ================= cabin: higher bed, bigger grounding shield ============================
patch("src/sws/cabin.py", [
    ('''    plat = rounded_box("SM_Cabin_Bed_Platform", col, (0.86, 0.58, 0.22), bevel=0.03, mats=M["cream"])
    transform(plat, DM @ Matrix.Translation((0.0, -0.40, ZB + 0.01)))
    cush = rounded_box("SM_Cabin_Cushion", col, (0.80, 0.50, 0.17), bevel=0.07, segments=4, mats=M["cushion"])
    transform(cush, DM @ Matrix.Translation((0.0, -0.40, ZB + 0.21)))''',
     '''    plat = rounded_box("SM_Cabin_Bed_Platform", col, (0.86, 0.58, 0.36), bevel=0.03, mats=M["cream"])
    transform(plat, DM @ Matrix.Translation((0.0, -0.40, ZB + 0.01)))
    cush = rounded_box("SM_Cabin_Cushion", col, (0.80, 0.50, 0.18), bevel=0.07, segments=4, mats=M["cushion"])
    transform(cush, DM @ Matrix.Translation((0.0, -0.40, ZB + 0.35)))'''),
    ('''extrude_data(shield(0.205), 0.07, axis="Z", d0=-0.05)''', '''extrude_data(shield(0.27), 0.07, axis="Z", d0=-0.05)'''),
    ('''extrude_data(shield(0.175), 0.07, axis="Z", d0=-0.06)''', '''extrude_data(shield(0.232), 0.07, axis="Z", d0=-0.06)'''),
    ('''    for i, (dz, w, h) in enumerate(((0.075, 0.02, 0.13), (0.01, 0.20, 0.022), (-0.035, 0.135, 0.022), (-0.08, 0.07, 0.022))):''',
     '''    for i, (dz, w, h) in enumerate(((0.098, 0.024, 0.17), (0.013, 0.26, 0.026), (-0.046, 0.176, 0.026), (-0.104, 0.091, 0.026))):'''),
])

# ================= environment: taller porthole peaks ====================================
patch("src/sws/environment.py", [
    ("    (-4.27, 17.5, -3.95, 2.0, -9.0), (-4.76, 23.5, -5.75, 2.8, -14.0), (-5.20, 29.0, -6.9, 3.2, -17.0),\n",
     "    (-4.27, 17.5, -3.45, 2.0, -9.0), (-4.76, 23.5, -5.15, 2.8, -14.0), (-5.20, 29.0, -6.6, 3.2, -17.0),\n"),
    ("    (-2.10, 18.0, -4.35, 1.8, -9.0), (-2.40, 23.8, -5.9, 2.6, -14.0), (-2.62, 29.0, -7.3, 3.0, -17.0),\n",
     "    (-2.10, 18.0, -3.45, 1.8, -9.0), (-2.40, 23.8, -5.15, 2.6, -14.0), (-2.62, 29.0, -6.6, 3.0, -17.0),\n"),
    ("    (3.36, 18.5, -4.45, 2.0, -9.0), (3.71, 24.0, -5.95, 2.6, -14.0), (4.05, 29.5, -7.3, 3.2, -17.0),\n",
     "    (3.36, 18.5, -3.90, 2.0, -9.0), (3.71, 24.0, -5.35, 2.6, -14.0), (4.05, 29.5, -6.8, 3.2, -17.0),\n"),
])

# ================= materials / sky ====================================================
patch("src/sws/materials.py", [
    ('''    lit.inputs[1].default_value = (-0.62, -0.42, 0.66)      # storm break: upper left-front''',
     '''    lit.inputs[1].default_value = (-0.78, -0.18, 0.60)      # storm break: upper left, not from the camera'''),
])
patch("src/sws/skytex.py", [
    ("    lum = top * (1.0 - wv) + 0.31 * wv\n", "    lum = top * (1.0 - wv) + 0.255 * wv\n"),
])

# ================= lighting: levels for Cycles (its bounce light adds ~15 %) =============
patch("src/sws/lighting.py", [
    ("    build_world(sc)\n", "    build_world(sc, dome=0.86)\n"),
    ('''    area("LGT_Key_StormBreak", (-5.5, -3.0, 22.0), (-0.5, 1.0, 0.0), 16.0, 1700.0, (1.0, 0.95, 0.88))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 480.0, (0.86, 0.90, 1.0), size_y=12.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 600.0, (0.74, 0.82, 1.0), size_y=6.0)
''', '''    area("LGT_Key_StormBreak", (-5.5, -3.0, 22.0), (-0.5, 1.0, 0.0), 16.0, 1450.0, (1.0, 0.95, 0.88))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 400.0, (0.86, 0.90, 1.0), size_y=12.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 500.0, (0.74, 0.82, 1.0), size_y=6.0)
'''),
])
print("patched all")
