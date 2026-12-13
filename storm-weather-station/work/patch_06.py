# -*- coding: utf-8 -*-
"""One-off batch patch 6: splayed porthole embrasures, accumulator re-measured from the reference,
console sub-panel layout, brighter copper, calmer lanterns, glossy-ray dome boost, leaner bolts."""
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
    ("PORTHOLE_RIVETS = 10\n", "PORTHOLE_RIVETS = 10\nPORTHOLE_EMBRASURE_R = 1.20   # splayed reveal opens to this radius at the outer face\n"),
    ("ACCUM_CYL_TOP = 0.93\nACCUM_DOME_TOP = 1.46\nACCUM_RING_Z = (1.60, 1.88, 2.24, 2.65)   # four copper tori\nACCUM_RING_R = 0.40\nACCUM_SPHERE_Z = 3.56\nACCUM_SPHERE_R = 0.21\n",
     "ACCUM_CYL_TOP = 0.88\nACCUM_DOME_TOP = 1.34\nACCUM_RING_Z = (1.46, 1.79, 2.13, 2.49)   # four copper tori\nACCUM_RING_R = 0.43\nACCUM_SPHERE_Z = 3.42             # sphere centre (reference: image v~70, r~0.25 m)\nACCUM_SPHERE_R = 0.25\n"),
])

# ================= architecture =======================================================
patch("src/sws/architecture.py", [
    ('''    for i, az in enumerate(L.PORTHOLE_AZ):
        fm = face_matrix(polar(L.R_IN, az, L.PORTHOLE_Z), az)
        v, f = cylinder_data(L.PORTHOLE_R_OPEN + 0.02, wall_t + 0.6, 48, z0=-(wall_t + 0.3))
        cutters.append(new_obj(f"CUT_Porthole_{i}", v, f, col))
        transform(cutters[-1], fm)
''', '''    # portholes are splayed embrasures: seen 33 deg off-axis through a 0.92 m wall, a straight
    # tunnel would hide two thirds of the vista (the reference shows almost the full disc)
    ro = L.PORTHOLE_R_RIM_OUT
    embr = [(0.0, 0.40), (ro, 0.40), (ro, 0.0), (L.PORTHOLE_EMBRASURE_R, -wall_t - 0.02),
            (L.PORTHOLE_EMBRASURE_R, -wall_t - 0.40), (0.0, -wall_t - 0.40)]
    for i, az in enumerate(L.PORTHOLE_AZ):
        fm = face_matrix(polar(L.R_IN, az, L.PORTHOLE_Z), az)
        cutters.append(lathe(f"CUT_Porthole_{i}", embr, col, segs=72))
        transform(cutters[-1], fm)
'''),
    ('''    apply_modifiers(tall)
    shade_smooth(tall, 35.0)
''', '''    apply_modifiers(tall)
    _paint_embrasures(tall, wall_t, M["teal"])
    shade_smooth(tall, 35.0)
'''),
    ('''        liner = ring(f"SM_Arch_Porthole_Liner_{n}", col, L.PORTHOLE_R_OPEN, L.PORTHOLE_R_OPEN + 0.035,
                     wall_t + 0.06, segs=64, mats=M["teal"], z0=-(wall_t + 0.03))
        transform(liner, fm)
''', ''),
    ('''        glass = cylinder(f"SM_Arch_Porthole_Glass_{n}", col, L.PORTHOLE_R_OPEN + 0.005, 0.012, segs=48,
                         mats=M["glass"], z0=-0.24)
''', '''        rg = L.PORTHOLE_R_RIM_OUT + (L.PORTHOLE_EMBRASURE_R - L.PORTHOLE_R_RIM_OUT) * 0.31 / wall_t - 0.004
        glass = cylinder(f"SM_Arch_Porthole_Glass_{n}", col, rg, 0.012, segs=72, mats=M["glass"], z0=-0.31)
'''),
    ('''def _dip_rim(objs):''', '''def _paint_embrasures(wall, wall_t, mat):
    """Faces inside the splayed porthole reveals get the teal trim material."""
    names = [m.name if m else "" for m in wall.data.materials]
    if mat.name not in names:
        wall.data.materials.append(mat)
        names.append(mat.name)
    idx = names.index(mat.name)
    inv = [face_matrix(polar(L.R_IN, az, L.PORTHOLE_Z), az).inverted() for az in L.PORTHOLE_AZ]
    for poly in wall.data.polygons:
        c = wall.matrix_world @ poly.center
        for fm in inv:
            p = fm @ c
            if -wall_t - 0.005 < p.z < 0.004 and math.hypot(p.x, p.y) < L.PORTHOLE_EMBRASURE_R - 0.03:
                poly.material_index = idx
                break
    wall.data.update()


def _dip_rim(objs):'''),
])

# ================= accumulator =========================================================
patch("src/sws/accumulator.py", [
    ('''    colu = cylinder("SM_Accumulator_Column", col, 0.085, zc1 - zc0, segs=32, mats=M["copper"], z0=zc0)''',
     '''    colu = cylinder("SM_Accumulator_Column", col, 0.10, zc1 - zc0, segs=32, mats=M["copper"], z0=zc0)'''),
    ('''        t = torus(f"SM_Accumulator_Coil_{i + 1}", col, L.ACCUM_RING_R, 0.068, segs=72, rsegs=16, mats=M["copper"], z=z)''',
     '''        t = torus(f"SM_Accumulator_Coil_{i + 1}", col, L.ACCUM_RING_R, 0.082, segs=72, rsegs=16, mats=M["copper"], z=z)'''),
    ('''    cup = lathe("SM_Accumulator_Cup", [(0.0, zs - 0.33), (0.09, zs - 0.33), (0.15, zs - 0.26), (0.15, zs - 0.195),
                                       (0.125, zs - 0.175), (0.0, zs - 0.175)], col, mats=M["copper"], segs=48)''',
     '''    cup = lathe("SM_Accumulator_Cup", [(0.0, zs - 0.39), (0.09, zs - 0.39), (0.16, zs - 0.32), (0.16, zs - 0.245),
                                       (0.13, zs - 0.22), (0.0, zs - 0.22)], col, mats=M["copper"], segs=48)'''),
    ('''    zcr = zs - 0.075
    cr = torus("SM_Accumulator_Crown_Ring", col, 0.30, 0.018, segs=56, rsegs=10, mats=M["copper"], z=zcr)''',
     '''    zcr = zs - 0.10
    cr = torus("SM_Accumulator_Crown_Ring", col, 0.345, 0.020, segs=56, rsegs=10, mats=M["copper"], z=zcr)'''),
    ('''        arm = poly_tube(f"SM_Accumulator_Crown_Arm_{k + 1}", col, [[d * 0.07 + Vector((0, 0, zcr)), d * 0.305 + Vector((0, 0, zcr))]],
                        0.016, mats=M["copper"], segs=10)''',
     '''        arm = poly_tube(f"SM_Accumulator_Crown_Arm_{k + 1}", col, [[d * 0.08 + Vector((0, 0, zcr)), d * 0.35 + Vector((0, 0, zcr))]],
                        0.018, mats=M["copper"], segs=10)'''),
    ('''                       [[d * 0.30 + Vector((0, 0, zcr - 0.01)), d * 0.30 + Vector((0, 0, zcr + 0.05))]], 0.014,''',
     '''                       [[d * 0.35 + Vector((0, 0, zcr - 0.01)), d * 0.35 + Vector((0, 0, zcr + 0.05))]], 0.015,'''),
    ('''        kn = sphere(f"SM_Accumulator_Crown_Knob_{k + 1}", col, 0.046, segs=20, rings=10, mats=M["copper"])
        transform(kn, at @ Matrix.Translation((d.x * 0.30, d.y * 0.30, zcr + 0.085)))''',
     '''        kn = sphere(f"SM_Accumulator_Crown_Knob_{k + 1}", col, 0.050, segs=20, rings=10, mats=M["copper"])
        transform(kn, at @ Matrix.Translation((d.x * 0.35, d.y * 0.35, zcr + 0.09)))'''),
    ('''        p0 = Vector((d.x * 0.19, d.y * 0.19, zs - 0.09))
        p1 = Vector((d.x * 0.30, d.y * 0.30, zcr + 0.13))''',
     '''        p0 = Vector((d.x * 0.22, d.y * 0.22, zs - 0.11))
        p1 = Vector((d.x * 0.35, d.y * 0.35, zcr + 0.14))'''),
    ('''    specs = [((0.46, 0.06, 1.30), 6, 0.15, 0.0115, 0.0028),    # main: up and to image-right, leaves the frame
             ((-0.66, 0.10, 0.78), 6, 0.17, 0.0090, 0.0025),   # long left
             ((0.62, -0.04, 0.74), 6, 0.18, 0.0080, 0.0025),   # right
             ((-0.40, -0.08, 0.46), 5, 0.19, 0.0065, 0.0022),   # short left
             ((0.10, 0.34, 1.02), 6, 0.19, 0.0070, 0.0022)]     # back''',
     '''    specs = [((0.44, 0.06, 1.45), 5, 0.11, 0.0115, 0.0028),    # main: up and to image-right, leaves the frame
             ((-0.70, 0.10, 0.86), 5, 0.12, 0.0090, 0.0025),   # long left
             ((0.66, -0.04, 0.80), 5, 0.13, 0.0080, 0.0025),   # right
             ((-0.44, -0.08, 0.52), 5, 0.14, 0.0065, 0.0022),   # short left
             ((0.10, 0.34, 1.12), 5, 0.14, 0.0070, 0.0022)]     # back'''),
])

# ================= console =============================================================
patch("src/sws/console.py", [
    ('''    transform(plinth, Matrix.Translation((0.0, 0.0, 0.0)))
''', '''    transform(plinth, Matrix.Translation((0.0, 0.0, 0.0)))
    plinth_top = rounded_box("SM_Console_Plinth_Top", col, (W + 0.06, D + 0.08, 0.05), bevel=0.03, segments=4,
                             mats=M["teal"])
    transform(plinth_top, Matrix.Translation((0.0, 0.0, BASE_H - 0.03)))
    # raised control panel: terracotta outline plate with a cream face plate
    plate("SM_Console_Panel_Outline", 1.52, 1.94, 0.10, -0.02, 1.22, 0.012, 0.10, M["terracotta"])
    plate("SM_Console_Panel", 1.46, 1.88, 0.085, -0.02, 1.22, 0.024, 0.10, M["cream"])
'''),
    ('''    bx, bz = 0.50, 1.40
''', '''    bx, bz = 0.43, 1.27
'''),
    ('''    icon_part("SM_Console_Bolt_Icon", [(bx + x * 0.62, bz + z * 0.62) for (x, z) in bolt], yf(bz) - 0.020,''',
     '''    icon_part("SM_Console_Bolt_Icon", [(bx + x * 0.52, bz + z * 0.52) for (x, z) in bolt], yf(bz) - 0.030,'''),
])
replace_block("src/sws/console.py",
              "    # ------------------------------------------------------------------ display: screen + alarm tile in one bezel\n",
              "    # ------------------------------------------------------------------ alarm bell + copper bolt icon", '''    # ------------------------------------------------------------------ display: screen + alarm tile in one bezel
    zc = 1.80                       # centre height of the flat display assembly
    xc = -0.07
    plate("SM_Console_Bezel", 1.32, 0.60, 0.055, xc, zc, 0.040, 0.13, M["terracotta"])
    plate("SM_Console_Bezel_Trim", 1.13, 0.525, 0.03, xc, zc, 0.050, 0.12, M["copper"])
    scx = xc - 0.195
    plate("SM_Console_Screen", 0.74, 0.46, 0.02, scx, zc, 0.056, 0.11, M["screen"])
    tx, tz = xc + 0.425, zc + 0.02
    plate("SM_Console_Alarm_Tile", 0.28, 0.28, 0.05, tx, tz, 0.058, 0.10, M["tile"])
    # seven-segment "00" + unit "s", all referenced to the display plane
    dz, dw, dh, st = zc + 0.01, 0.26, 0.40, 0.040
    segs = {"a": (0, dh / 2 - st / 2, dw - st * 0.5, st), "d": (0, -dh / 2 + st / 2, dw - st * 0.5, st),
            "f": (-dw / 2 + st / 2, dh / 4, st, dh / 2 - st * 1.05), "b": (-dw / 2 + st / 2, -dh / 4, st, dh / 2 - st * 1.05),
            "e": (dw / 2 - st / 2, dh / 4, st, dh / 2 - st * 1.05), "c": (dw / 2 - st / 2, -dh / 4, st, dh / 2 - st * 1.05)}
    for i, dcx in enumerate((scx - 0.235, scx)):
        parts = [plate(f"SM_Console_Digit_{i + 1}_{s}", w, h, min(w, h) * 0.45, dcx + x, dz + z, 0.062, 0.06,
                       M["emit_seg"], n=4, zref=zc) for s, (x, z, w, h) in segs.items()]
        join(parts, f"SM_Console_Digit_{i + 1}", col)
    label("SM_Console_Label_s", "s", 0.17, scx + 0.215, zc - 0.07, M["emit_seg"], 0.062, bold=True, extrude=0.004, zref=zc)
    label("SM_Console_Label_Cycle", "CYCLE COMPLETE", 0.045, xc, 2.145, M["label"], 0.004, bold=True)
    label("SM_Console_Label_Discharging", "DISCHARGING", 0.055, -0.25, 1.40, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ keypad (1-9, CLEAR, 0) + START
    cols = (-0.595, -0.30, -0.005)
    rows = (1.055, 0.845, 0.635, 0.425)
    keys = (("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("CLEAR", "0", None))
    kw, kh = 0.27, 0.19
    for r, z in enumerate(rows):
        for c, x in enumerate(cols):
            cap = keys[r][c]
            if cap is None:
                continue
            teal = cap == "CLEAR"
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Base", kw + 0.03, kh + 0.03, 0.03, x, z, 0.012, 0.06, M["copper"])
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Cap", kw, kh, 0.026, x, z, 0.040, 0.036, M["teal"] if teal else M["cream"])
            label(f"SM_Console_Key_{r * 3 + c + 1:02d}_Text", cap, 0.05 if teal else 0.125, x, z - 0.004,
                  M["cream"] if teal else M["dark_text"], 0.044, bold=True, extrude=0.0025)
    sx, sz, sr = 0.42, 0.80, 0.24
    disc("SM_Console_Start_Ring", sr + 0.035, sx, sz, 0.030, M["teal"])
    disc("SM_Console_Start_Rim", sr + 0.012, sx, sz, 0.055, M["copper"])
    disc("SM_Console_Start_Button", sr, sx, sz, 0.085, M["orange"], r_top=sr * 0.985)
    label("SM_Console_Label_Start", "START", 0.086, sx, sz, M["dark_text"], 0.090, bold=True)
    label("SM_Console_Label_Manual", "MANUAL", 0.05, sx, sz - sr - 0.07, M["label"], 0.004, bold=True)

''')

# ================= materials ==========================================================
patch("src/sws/materials.py", [
    ('''    pat = b.ramp((n1, "Fac"), [(0.36, srgb("#9a5c38")), (0.64, srgb("#c98452"))])
    b.link(pat, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 1.0)
    rr = b.math("MULTIPLY_ADD", (n1, "Fac"), 0.14, 0.24)''',
     '''    pat = b.ramp((n1, "Fac"), [(0.36, srgb("#a8633c")), (0.64, srgb("#d99566"))])
    b.link(pat, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 1.0)
    rr = b.math("MULTIPLY_ADD", (n1, "Fac"), 0.12, 0.22)'''),
    ('''    relief = b.ramp((lit, "Value"), [(0.02, srgb("#1f2027")), (0.30, srgb("#3b3a40")), (0.62, srgb("#6d675f"))])''',
     '''    relief = b.ramp((lit, "Value"), [(0.02, srgb("#1f2027")), (0.30, srgb("#4a484e")), (0.62, srgb("#6d675f"))])'''),
    ('''emission=(1.0, 0.58, 0.20, 1.0), emit_strength=22.0)''', '''emission=(1.0, 0.58, 0.20, 1.0), emit_strength=9.0)'''),
])

# ================= lighting: brighter dome for glossy rays (Cycles) =====================
patch("src/sws/lighting.py", [
    ('''    bg = node("ShaderNodeBackground", 400, -300)
    bg.inputs["Strength"].default_value = dome
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])

    lp = node("ShaderNodeLightPath", 400, 550)
''', '''    # metals need a brighter room than the storm deck suggests: glossy rays see the dome
    # boosted (Cycles honours "Is Glossy Ray"; EEVEE ignores the branch)
    lp = node("ShaderNodeLightPath", 400, 550)
    boost = node("ShaderNodeMix", 250, -700, data_type="RGBA", blend_type="MULTIPLY")
    boost.inputs[0].default_value = 1.0
    Ab, Bb = [s for s in boost.inputs if s.identifier == "A_Color"][0], [s for s in boost.inputs if s.identifier == "B_Color"][0]
    nt.links.new(ramp.outputs["Color"], Ab)
    Bb.default_value = (2.4, 2.4, 2.4, 1.0)
    lift = node("ShaderNodeMix", 420, -700, data_type="RGBA", blend_type="ADD")
    lift.inputs[0].default_value = 1.0
    Al, Bl = [s for s in lift.inputs if s.identifier == "A_Color"][0], [s for s in lift.inputs if s.identifier == "B_Color"][0]
    nt.links.new([s for s in boost.outputs if s.identifier == "Result_Color"][0], Al)
    Bl.default_value = (0.10, 0.105, 0.12, 1.0)
    gsel = node("ShaderNodeMix", 600, -300, data_type="RGBA", blend_type="MIX")
    Ag, Bg = [s for s in gsel.inputs if s.identifier == "A_Color"][0], [s for s in gsel.inputs if s.identifier == "B_Color"][0]
    nt.links.new(lp.outputs["Is Glossy Ray"], gsel.inputs[0])
    nt.links.new(ramp.outputs["Color"], Ag)
    nt.links.new([s for s in lift.outputs if s.identifier == "Result_Color"][0], Bg)
    bg = node("ShaderNodeBackground", 800, -300)
    bg.inputs["Strength"].default_value = dome
    nt.links.new([s for s in gsel.outputs if s.identifier == "Result_Color"][0], bg.inputs["Color"])
'''),
])
print("patched all")
