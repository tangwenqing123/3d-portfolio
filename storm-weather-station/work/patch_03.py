# -*- coding: utf-8 -*-
"""One-off batch patch 3: hero-frame UV scale + far sky, calm copper, console display/keypad
layout on a flat display plane, bell alarm tile, cabin shield depth sign, softer emissives."""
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


# ================= lighting: correct UV scale, plain far sky outside the hero frame ==========
patch("src/sws/lighting.py", [
    ('''    u = math("MULTIPLY_ADD", math("DIVIDE", xa, za, -1000, 300), f_px / (L.REF_RES[0] / 2.0), -800, 300, 0.5)
    v = math("MULTIPLY_ADD", math("DIVIDE", va, za, -1000, -100), f_px / (L.REF_RES[1] / 2.0), -800, -100, 0.5)
''', '''    u = math("MULTIPLY_ADD", math("DIVIDE", xa, za, -1000, 300), f_px / L.REF_RES[0], -800, 300, 0.5)
    v = math("MULTIPLY_ADD", math("DIVIDE", va, za, -1000, -100), f_px / L.REF_RES[1], -800, -100, 0.5)
'''),
    ('''    def image(img, x, y):
        n = node("ShaderNodeTexImage", x, y, interpolation="Linear", extension="MIRROR")
''', '''    # outside the hero frame (other cameras, reflections) fade into a plain storm gradient
    du = math("ABSOLUTE", math("SUBTRACT", u, 0.5, -650, 470), None, -500, 470)
    dv = math("ABSOLUTE", math("SUBTRACT", v, 0.5, -650, 560), None, -500, 560)
    dd = math("MAXIMUM", du, dv, -350, 500)
    inside = node("ShaderNodeMapRange", -200, 500, interpolation_type="SMOOTHSTEP")
    nt.links.new(dd.outputs[0], inside.inputs["Value"])
    inside.inputs["From Min"].default_value = 0.5
    inside.inputs["From Max"].default_value = 0.60
    inside.inputs["To Min"].default_value = 1.0
    inside.inputs["To Max"].default_value = 0.0

    def image(img, x, y):
        n = node("ShaderNodeTexImage", x, y, interpolation="Linear", extension="EXTEND")
'''),
    ('''    add = node("ShaderNodeMix", 150, 200, data_type="RGBA", blend_type="ADD")
''', '''    far_z = node("ShaderNodeSeparateXYZ", -400, -250)
    nt.links.new(view.outputs[0], far_z.inputs["Vector"])
    far = node("ShaderNodeValToRGB", -200, -250)
    fc = far.color_ramp
    fc.elements[0].position, fc.elements[0].color = 0.0, (0.085, 0.09, 0.105, 1.0)     # cloud sea below
    fc.elements[1].position, fc.elements[1].color = 0.45, (0.040, 0.042, 0.053, 1.0)
    e = fc.elements.new(0.8)
    e.color = (0.020, 0.021, 0.029, 1.0)                                                 # dark deck above
    fz = math("MULTIPLY_ADD", far_z.outputs["Z"], 0.5, -350, -250, 0.5)
    nt.links.new(fz.outputs[0], far.inputs[0])
    framed = node("ShaderNodeMix", 150, 420, data_type="RGBA", blend_type="MIX")
    A0, B0 = [s for s in framed.inputs if s.identifier == "A_Color"][0], [s for s in framed.inputs if s.identifier == "B_Color"][0]
    nt.links.new(inside.outputs["Result"], framed.inputs[0])
    nt.links.new(far.outputs["Color"], A0)
    nt.links.new(t_sky.outputs["Color"], B0)
    add = node("ShaderNodeMix", 150, 200, data_type="RGBA", blend_type="ADD")
'''),
    ('''    nt.links.new(t_stk.outputs["Color"], A)
''', '''    stk_m = math("MULTIPLY", t_stk.outputs["Color"], None, -200, 0)
    nt.links.new(inside.outputs["Result"], stk_m.inputs[1])
    nt.links.new(stk_m.outputs[0], A)
'''),
    ('''    nt.links.new(t_sky.outputs["Color"], A2)
''', '''    nt.links.new([s for s in framed.outputs if s.identifier == "Result_Color"][0], A2)
'''),
])

# ================= materials =================================================================
patch("src/sws/materials.py", [
    ('''    n1 = b.noise(14.0, 4.0, 0.6, b.obj_coords())
    pat = b.ramp((n1, "Fac"), [(0.42, srgb("#5a3420")), (0.62, srgb("#c07a4e"))])
    b.link(pat, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 1.0)
    rr = b.math("MULTIPLY_ADD", (n1, "Fac"), 0.22, 0.20)''',
     '''    n1 = b.noise(9.0, 3.0, 0.5, b.obj_coords())
    pat = b.ramp((n1, "Fac"), [(0.36, srgb("#9a5c38")), (0.64, srgb("#c98452"))])
    b.link(pat, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 1.0)
    rr = b.math("MULTIPLY_ADD", (n1, "Fac"), 0.14, 0.24)'''),
    ('''    M["screen"] = _simple("MAT_Screen_Dark", srgb("#0d1417"), rough=0.12, spec=0.6)''',
     '''    M["screen"] = _simple("MAT_Screen_Dark", srgb("#0d1417"), rough=0.12, spec=0.6)
    M["tile"] = _simple("MAT_Alarm_Tile_Dark_Teal", srgb("#1d3a38"), rough=0.40)'''),
    ('''emission=(1.0, 0.52, 0.12, 1.0), emit_strength=11.0)''', '''emission=(1.0, 0.52, 0.12, 1.0), emit_strength=5.0)'''),
    ('''emission=(0.40, 1.0, 0.86, 1.0), emit_strength=7.0)''', '''emission=(0.40, 1.0, 0.86, 1.0), emit_strength=3.0)'''),
])

# ================= cabin: the shield sits on the capsule flank, so -Z (local) is proud =========
patch("src/sws/cabin.py", [
    ('''    rim = new_obj("SM_Cabin_Shield_Rim", *extrude_data(shield(0.205), 0.07, axis="Z", d0=-0.02), col,''',
     '''    # face_matrix +Z points at the ring centre, which here is INTO the pod: negative depth is proud
    rim = new_obj("SM_Cabin_Shield_Rim", *extrude_data(shield(0.205), 0.07, axis="Z", d0=-0.05), col,'''),
    ('''    pl = new_obj("SM_Cabin_Shield_Plate", *extrude_data(shield(0.175), 0.07, axis="Z", d0=-0.01), col,''',
     '''    pl = new_obj("SM_Cabin_Shield_Plate", *extrude_data(shield(0.175), 0.07, axis="Z", d0=-0.06), col,'''),
    ('''                                  0.035, axis="Z", d0=0.03), col, mats=M["ground_sym"])''',
     '''                                  0.035, axis="Z", d0=-0.095), col, mats=M["ground_sym"])'''),
])

# ================= console =====================================================================
patch("src/sws/console.py", [
    ('''    def plate(name, w, h, r, cx, cz, proud, thick, mat, n=6):
        """Rounded-rect plate standing on the panel: front face `proud` metres in front of it."""
        v, f = extrude_data(rounded_rect_pts(w, h, r, n=n, cx=cx, cy=cz), thick, axis="Y", d0=yf(cz) - proud)
        return new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)
''', '''    def plate(name, w, h, r, cx, cz, proud, thick, mat, n=6, zref=None):
        """Rounded-rect plate standing on the panel: front face `proud` m in front of the panel at
        height zref (a whole flat assembly passes the same zref so it cannot sink into a leaning panel)."""
        v, f = extrude_data(rounded_rect_pts(w, h, r, n=n, cx=cx, cy=cz), thick, axis="Y",
                            d0=yf(zref if zref is not None else cz) - proud)
        return new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)
'''),
    ('''    def label(name, body, size, cx, cz, mat, proud, bold=False, extrude=0.003):
        t = text_mesh(name, col, body, size, mats=mat, extrude=extrude, bold=bold)
        transform(t, Matrix.Translation((cx, yf(cz) - proud + extrude - 0.001, cz)) @ rot_x(90))
        return t
''', '''    def label(name, body, size, cx, cz, mat, proud, bold=False, extrude=0.003, zref=None):
        t = text_mesh(name, col, body, size, mats=mat, extrude=extrude, bold=bold)
        transform(t, Matrix.Translation((cx, yf(zref if zref is not None else cz) - proud + extrude - 0.001, cz))
                  @ rot_x(90))
        return t
'''),
])
replace_block("src/sws/console.py",
              "    # ------------------------------------------------------------------ display\n",
              "    # ------------------------------------------------------------------ plinth hardware", '''    # ------------------------------------------------------------------ display: screen + alarm tile in one bezel
    zc = 1.82                       # centre height of the flat display assembly
    xc = -0.10
    plate("SM_Console_Bezel", 1.40, 0.60, 0.055, xc, zc, 0.040, 0.13, M["terracotta"])
    plate("SM_Console_Bezel_Trim", 1.205, 0.525, 0.03, xc, zc, 0.050, 0.12, M["copper"])
    scx = xc - 0.2025
    plate("SM_Console_Screen", 0.80, 0.46, 0.02, scx, zc, 0.056, 0.11, M["screen"])
    tx, tz = xc + 0.4175, zc + 0.02
    plate("SM_Console_Alarm_Tile", 0.30, 0.30, 0.05, tx, tz, 0.058, 0.10, M["tile"])
    # seven-segment "00" + unit "s", all referenced to the display plane
    dz, dw, dh, st = zc + 0.01, 0.26, 0.40, 0.040
    segs = {"a": (0, dh / 2 - st / 2, dw - st * 0.5, st), "d": (0, -dh / 2 + st / 2, dw - st * 0.5, st),
            "f": (-dw / 2 + st / 2, dh / 4, st, dh / 2 - st * 1.05), "b": (-dw / 2 + st / 2, -dh / 4, st, dh / 2 - st * 1.05),
            "e": (dw / 2 - st / 2, dh / 4, st, dh / 2 - st * 1.05), "c": (dw / 2 - st / 2, -dh / 4, st, dh / 2 - st * 1.05)}
    for i, dcx in enumerate((scx - 0.25, scx)):
        parts = [plate(f"SM_Console_Digit_{i + 1}_{s}", w, h, min(w, h) * 0.45, dcx + x, dz + z, 0.062, 0.06,
                       M["emit_seg"], n=4, zref=zc) for s, (x, z, w, h) in segs.items()]
        join(parts, f"SM_Console_Digit_{i + 1}", col)
    label("SM_Console_Label_s", "s", 0.17, scx + 0.235, zc - 0.07, M["emit_seg"], 0.062, bold=True, extrude=0.004, zref=zc)
    label("SM_Console_Label_Cycle", "CYCLE COMPLETE", 0.055, xc, 2.165, M["label"], 0.004, bold=True)
    label("SM_Console_Label_Discharging", "DISCHARGING", 0.062, scx + 0.10, 1.40, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ keypad (1-9, CLEAR, 0) + START
    cols = (-0.686, -0.335, -0.009)
    rows = (1.21, 0.933, 0.658, 0.376)
    keys = (("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("CLEAR", "0", None))
    kw, kh = 0.30, 0.212
    for r, z in enumerate(rows):
        for c, x in enumerate(cols):
            cap = keys[r][c]
            if cap is None:
                continue
            teal = cap == "CLEAR"
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Base", kw + 0.03, kh + 0.03, 0.03, x, z, 0.012, 0.06, M["copper"])
            plate(f"SM_Console_Key_{r * 3 + c + 1:02d}_Cap", kw, kh, 0.028, x, z, 0.040, 0.036, M["teal"] if teal else M["cream"])
            label(f"SM_Console_Key_{r * 3 + c + 1:02d}_Text", cap, 0.052 if teal else 0.135, x, z - 0.004,
                  M["cream"] if teal else M["dark_text"], 0.044, bold=True, extrude=0.0025)
    sx, sz, sr = 0.60, 0.93, 0.29
    disc("SM_Console_Start_Ring", sr + 0.035, sx, sz, 0.030, M["teal"])
    disc("SM_Console_Start_Rim", sr + 0.012, sx, sz, 0.055, M["copper"])
    disc("SM_Console_Start_Button", sr, sx, sz, 0.085, M["orange"], r_top=sr * 0.985)
    label("SM_Console_Label_Start", "START", 0.10, sx, sz, M["dark_text"], 0.090, bold=True)
    label("SM_Console_Label_Manual", "MANUAL", 0.062, sx, sz - sr - 0.075, M["label"], 0.004, bold=True)

    # ------------------------------------------------------------------ alarm bell + copper bolt icon
    def icon_part(name, pts, y, mat, thick=0.014):
        v, f = extrude_data(pts, thick + 0.012, axis="Y", d0=y - thick)
        return new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)

    tile_y = yf(zc) - 0.058
    bell = [(-0.030, 0.130), (0.030, 0.130), (0.038, 0.102), (0.066, 0.078), (0.090, 0.038), (0.100, -0.028),
            (0.118, -0.054), (0.118, -0.082), (-0.118, -0.082), (-0.118, -0.054), (-0.100, -0.028),
            (-0.090, 0.038), (-0.066, 0.078), (-0.038, 0.102)]
    icon_part("SM_Console_Alarm_Bell", [(tx + x, tz + z) for (x, z) in bell], tile_y, M["emit_lock"])
    icon_part("SM_Console_Alarm_Base", rounded_rect_pts(0.25, 0.024, 0.011, n=3, cx=tx, cy=tz - 0.133), tile_y, M["emit_lock"])
    clap = new_obj("SM_Console_Alarm_Clapper", *cylinder_data(0.026, 0.03, segs=24), col, mats=M["emit_lock"], smooth=True)
    transform(clap, Matrix.Translation((tx, tile_y - 0.014, tz - 0.100)) @ rot_x(90))

    bx, bz = 0.50, 1.40
    bolt = [(-0.035, 0.20), (0.075, 0.20), (0.012, 0.062), (0.105, 0.062), (-0.055, -0.20), (-0.005, -0.005), (-0.10, -0.005)]
    icon_part("SM_Console_Bolt_Icon", [(bx + x * 0.62, bz + z * 0.62) for (x, z) in bolt], yf(bz) - 0.020,
              M["emit_bolt_icon"], thick=0.026)

''')
print("patched all")
