# -*- coding: utf-8 -*-
"""One-off batch patch (run from the project root): lighting direction source + dome, flagstone
floor, calm stucco, brighter teal, near-only haze, crown-shaped discharge."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    for a, b in pairs:
        assert a in s, (rel, a[:70])
        s = s.replace(a, b)
    open(path, "w", encoding="utf-8").write(s)
    return s


def replace_block(rel, start_marker, end_marker, new):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    i0 = s.index(start_marker)
    i1 = s.index(end_marker)
    s = s[:i0] + new + s[i1:]
    open(path, "w", encoding="utf-8").write(s)


# ================= lighting ============================================================
patch("src/sws/lighting.py", [
    ('''    tc = node("ShaderNodeTexCoord", -1500, 300)
    za = dot(axis[:], -1250, 100)
    xa = dot(right[:], -1250, 300)
    va = dot(up[:], -1250, -100)
    for d in (za, xa, va):
        nt.links.new(tc.outputs["Generated"], d.inputs[0])
''', '''    # EEVEE gives no usable "Generated" in the world: the ray direction is -Geometry.Incoming
    geo = node("ShaderNodeNewGeometry", -1600, 300)
    view = node("ShaderNodeVectorMath", -1450, 150, operation="SCALE")
    view.inputs["Scale"].default_value = -1.0
    nt.links.new(geo.outputs["Incoming"], view.inputs[0])
    za = dot(axis[:], -1250, 100)
    xa = dot(right[:], -1250, 300)
    va = dot(up[:], -1250, -100)
    for d in (za, xa, va):
        nt.links.new(view.outputs[0], d.inputs[0])
'''),
    ('''    nt.links.new(tc.outputs["Generated"], gsep.inputs["Vector"])
''', '''    nt.links.new(view.outputs[0], gsep.inputs["Vector"])
'''),
    ('''    cr.elements[0].position, cr.elements[0].color = 0.0, (0.150, 0.160, 0.195, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.215, 0.230, 0.280, 1.0)
    e = cr.elements.new(0.56)
    e.color = (0.255, 0.270, 0.320, 1.0)
    e = cr.elements.new(1.0)
    e.color = (0.300, 0.315, 0.370, 1.0)
    nt.links.new(grad.outputs[0], ramp.inputs[0])
    bg = node("ShaderNodeBackground", 400, -300)
    bg.inputs["Strength"].default_value = 0.6 * strength
''', '''    # the lighting dome is the bright overcast the reference implies (a soft box for the
    # metals and the courtyard); only the camera sees the dark painted storm deck
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.24, 0.235, 0.245, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.36, 0.37, 0.40, 1.0)
    e = cr.elements.new(0.55)
    e.color = (0.62, 0.65, 0.71, 1.0)
    e = cr.elements.new(1.0)
    e.color = (0.98, 1.02, 1.10, 1.0)
    nt.links.new(grad.outputs[0], ramp.inputs[0])
    bg = node("ShaderNodeBackground", 400, -300)
    bg.inputs["Strength"].default_value = 1.0 * strength
'''),
    ('''    area("LGT_Key_StormBreak", (-11.0, -6.0, 19.0), (-0.5, 1.0, 0.0), 17.0, 3000.0, (0.86, 0.90, 1.0))
    area("LGT_Fill_Front", (5.0, -24.0, 8.5), (0.0, 0.0, 1.0), 22.0, 650.0, (0.70, 0.78, 1.0), size_y=10.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 900.0, (0.72, 0.82, 1.0), size_y=6.0)
''', '''    area("LGT_Key_StormBreak", (-11.0, -6.0, 19.0), (-0.5, 1.0, 0.0), 17.0, 1300.0, (0.86, 0.90, 1.0))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 1500.0, (0.84, 0.89, 1.0), size_y=12.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 700.0, (0.72, 0.82, 1.0), size_y=6.0)
'''),
])

# ================= materials ==========================================================
replace_block("src/sws/materials.py", "    # --- floor stone (polar tiles)", "    # --- copper ----", '''    # --- floor: irregular flagstones (voronoi slabs, soft joints) ---------------------------------
    mat, b = _new("MAT_Floor_Stone")
    tc = b.coords()
    nz = b.noise(0.8, 2.0, 0.5, b.obj_coords())
    sub = b.node("ShaderNodeVectorMath", operation="SUBTRACT")
    b.nt.links.new(nz.outputs["Color"], sub.inputs[0])
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    sca = b.node("ShaderNodeVectorMath", operation="SCALE")
    b.nt.links.new(sub.outputs[0], sca.inputs[0])
    sca.inputs["Scale"].default_value = 0.55
    add = b.node("ShaderNodeVectorMath", operation="ADD")
    b.link(tc, "Object", add, "Vector")
    b.nt.links.new(sca.outputs[0], add.inputs[1])
    edge = b.node("ShaderNodeTexVoronoi", Feature="DISTANCE_TO_EDGE")
    edge.inputs["Scale"].default_value = 0.62
    b.nt.links.new(add.outputs[0], edge.inputs["Vector"])
    joint = b.ramp((edge, "Distance"), [(0.0, srgb("#000000")), (0.028, srgb("#ffffff"))])
    cells = b.node("ShaderNodeTexVoronoi", Feature="F1")
    cells.inputs["Scale"].default_value = 0.62
    b.nt.links.new(add.outputs[0], cells.inputs["Vector"])
    tint = b.ramp((cells, "Color"), [(0.0, srgb("#b39781")), (1.0, srgb("#d9c0a8"))])
    n1 = b.noise(0.9, 4.0, 0.55, b.obj_coords())
    mott = b.ramp((n1, "Fac"), [(0.35, srgb("#cdbcab")), (0.65, srgb("#fff5e8"))])
    col = b.mix(1.0, (tint, "Color"), (mott, "Color"), blend="MULTIPLY")
    grout = b.mix((joint, "Color"), srgb("#6b5646"), (1.0, 1.0, 1.0, 1.0))
    col2 = b.mix(1.0, (col, "Result"), (grout, "Result"), blend="MULTIPLY")
    b.link(col2, "Result", b.bsdf, "Base Color")
    grain = b.noise(110.0, 3.0, 0.6, b.obj_coords())
    hm = b.math("MULTIPLY_ADD", (grain, "Fac"), 0.05, joint)
    b.bump(hm, strength=0.45, distance=0.02)
    rr = b.math("MULTIPLY_ADD", (joint, "Color"), -0.14, 0.74)
    b.link(rr, "Value", b.bsdf, "Roughness")
    M["floor"] = mat

''')
replace_block("src/sws/materials.py", "    # --- cabin stucco", "    # --- wooden door", '''    # --- cabin stucco (smooth cream, trowel mottling) ------------------------------------------------
    mat, b = _new("MAT_Stucco_Cabin")
    tc = b.coords()
    n1 = b.noise(1.1, 4.0, 0.55, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.3, srgb("#d2bb9f")), (0.7, srgb("#eedcc4"))])
    n1b = b.noise(6.0, 3.0, 0.5, b.obj_coords())
    mott = b.ramp((n1b, "Fac"), [(0.35, srgb("#dccbb6")), (0.65, srgb("#ffffff"))])
    col2 = b.mix(1.0, (col, "Color"), (mott, "Color"), blend="MULTIPLY")
    b.link(col2, "Result", b.bsdf, "Base Color")
    grain = b.noise(160.0, 3.0, 0.6, b.obj_coords())
    n2 = b.noise(14.0, 4.0, 0.6, b.obj_coords())
    hm = b.math("MULTIPLY_ADD", (n2, "Fac"), 0.12, grain)
    b.bump(hm, strength=0.16, distance=0.01)
    b.set("Roughness", 0.78)
    M["stucco"] = mat

''')
patch("src/sws/materials.py", [
    ('''    col = b.ramp((n1, "Fac"), [(0.35, srgb("#2f504d")), (0.7, srgb("#4f7d78"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 0.35)
    b.set("Roughness", 0.40)''',
     '''    col = b.ramp((n1, "Fac"), [(0.35, srgb("#3b6761")), (0.7, srgb("#5d9188"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    b.set("Metallic", 0.20)
    b.set("Roughness", 0.42)'''),
    ('''    haze.inputs["From Max"].default_value = -8.0
''', '''    haze.inputs["From Max"].default_value = -8.0
    # only the cloud sea hugging the summit: the peaks framed by the portholes stay crisp
    flat = b.node("ShaderNodeVectorMath", operation="MULTIPLY")
    b.link(geo, "Position", flat, "Vector")
    flat.inputs[1].default_value = (1.0, 1.0, 0.0)
    rad = b.node("ShaderNodeVectorMath", operation="LENGTH")
    b.nt.links.new(flat.outputs[0], rad.inputs[0])
    near = b.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    b.nt.links.new(rad.outputs["Value"], near.inputs["Value"])
    near.inputs["From Min"].default_value = 11.0
    near.inputs["From Max"].default_value = 16.0
    near.inputs["To Min"].default_value = 1.0
    near.inputs["To Max"].default_value = 0.0
    haze_f = b.math("MULTIPLY", (haze, "Result"), (near, "Result"))
'''),
    ('''    b.link(haze, "Result", mixs, "Fac")''', '''    b.link(haze_f, "Value", mixs, "Fac")'''),
    ('''emission=(0.40, 0.62, 1.0, 1.0), emit_strength=5.0)''', '''emission=(0.36, 0.62, 1.0, 1.0), emit_strength=2.6)'''),
    ('''emission=(0.86, 0.94, 1.0, 1.0), emit_strength=90.0)''', '''emission=(0.86, 0.94, 1.0, 1.0), emit_strength=40.0)'''),
])

# ================= accumulator =========================================================
replace_block("src/sws/accumulator.py", "    # --- discharge:", "    for ob in col.objects:", '''    # --- discharge: a crown of thin, sharp bolts bursting upward from the sphere
    top = Vector((0.0, 0.0, zs + L.ACCUM_SPHERE_R - 0.03))
    r = rng(771388)

    def bolt(p0, p1, depth, amp, r0, r1):
        pts = jag(p0, p1, depth, amp, r, flat=1.0)
        n = len(pts)
        return pts, [r0 + (r1 - r0) * (i / (n - 1)) ** 0.8 for i in range(n)]

    # (end offset from the sphere top, jag depth, roughness, start radius, tip radius)
    specs = [((0.46, 0.06, 1.30), 6, 0.17, 0.0150, 0.0035),    # main: up and to image-right, leaves the frame
             ((-0.66, 0.10, 0.78), 6, 0.20, 0.0110, 0.0030),   # long left
             ((0.62, -0.04, 0.74), 6, 0.21, 0.0100, 0.0030),   # right
             ((-0.40, -0.08, 0.46), 5, 0.22, 0.0080, 0.0025),   # short left
             ((0.10, 0.34, 1.02), 6, 0.22, 0.0085, 0.0025),     # back
             ((0.02, -0.30, 0.92), 5, 0.22, 0.0075, 0.0025)]    # front
    mains = []
    for end, depth, amp, r0, r1 in specs:
        p0 = top + Vector((0.05 * r.gauss(0, 1), 0.05 * r.gauss(0, 1), 0.0))
        mains.append(bolt(p0, top + Vector(end), depth, amp, r0, r1))
    forks = []
    for i, fracs in ((0, (0.30, 0.52, 0.70)), (1, (0.34, 0.60)), (2, (0.40,)), (4, (0.45,))):
        line = mains[i][0]
        for f in fracs:
            st = line[int(f * (len(line) - 1))]
            forks.append(bolt(st, st + Vector((r.uniform(-0.42, 0.42), r.uniform(-0.14, 0.14), r.uniform(0.10, 0.34))),
                              4, 0.24, 0.0060, 0.0015))
    core_main = poly_tube("SM_Accumulator_Discharge_Main", col, [m[0] for m in mains], 1.0, mats=M["emit_core"],
                          segs=8, radii=[m[1] for m in mains])
    core_br = poly_tube("SM_Accumulator_Discharge_Forks", col, [m[0] for m in forks], 1.0, mats=M["emit_core"],
                        segs=6, radii=[m[1] for m in forks])
    glow = poly_tube("SM_Accumulator_Discharge_Glow", col, [m[0] for m in mains] + [m[0] for m in forks], 0.019,
                     mats=M["emit_glow"], segs=8)
    for ob in (core_main, core_br, glow):
        transform(ob, at)

''')
print("patched all")
