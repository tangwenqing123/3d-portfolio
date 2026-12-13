# -*- coding: utf-8 -*-
"""One-off batch patch 2: subtle floor joints, blended glass, normal-ramped mountains, leaner discharge."""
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


patch("src/sws/materials.py", [
    ('''    joint = b.ramp((edge, "Distance"), [(0.0, srgb("#000000")), (0.028, srgb("#ffffff"))])''',
     '''    joint = b.ramp((edge, "Distance"), [(0.0, srgb("#5a5048")), (0.016, srgb("#ffffff"))])'''),
    ('''    grout = b.mix((joint, "Color"), srgb("#6b5646"), (1.0, 1.0, 1.0, 1.0))''',
     '''    grout = b.mix((joint, "Color"), srgb("#a08c7a"), (1.0, 1.0, 1.0, 1.0))'''),
    ('''    hm = b.math("MULTIPLY_ADD", (grain, "Fac"), 0.05, joint)
    b.bump(hm, strength=0.45, distance=0.02)
    rr = b.math("MULTIPLY_ADD", (joint, "Color"), -0.14, 0.74)''',
     '''    hm = b.math("MULTIPLY_ADD", (grain, "Fac"), 0.06, joint)
    b.bump(hm, strength=0.30, distance=0.012)
    rr = b.math("MULTIPLY_ADD", (joint, "Color"), -0.10, 0.74)'''),
    ('''    mat2 = mat.copy()
    mat2.name = "MAT_Glass_Porthole_Inner"
    return mat, mat2''',
     '''    mat2 = mat.copy()
    mat2.name = "MAT_Glass_Porthole_Inner"
    for m in (mat, mat2):                 # EEVEE: smooth (non-dithered) transparency, light passes through
        m.surface_render_method = "BLENDED"
        m.use_transparent_shadow = True
        m.use_backface_culling = False
    return mat, mat2'''),
])

replace_block("src/sws/materials.py", "    # --- dark storm horns", "    # --- simple materials", '''    # --- dark storm horns (blue-grey rock; relief painted by normal direction, feet in the cloud sea) --
    mat, b = _new("MAT_Mountain")
    tc = b.coords()
    geo = b.node("ShaderNodeNewGeometry")
    lit = b.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    b.link(geo, "Normal", lit, "Vector")
    lit.inputs[1].default_value = (-0.62, -0.42, 0.66)      # storm break: upper left-front
    relief = b.ramp((lit, "Value"), [(0.02, srgb("#26272f")), (0.30, srgb("#4c4a4f")), (0.62, srgb("#8f877b"))])
    n1 = b.noise(0.9, 6.0, 0.6, b.obj_coords())
    var = b.ramp((n1, "Fac"), [(0.3, srgb("#b9b4ae")), (0.7, srgb("#ffffff"))])
    col = b.mix(1.0, (relief, "Color"), (var, "Color"), blend="MULTIPLY")
    b.link(col, "Result", b.bsdf, "Base Color")
    b.set("Roughness", 0.95)
    sep = b.node("ShaderNodeSeparateXYZ")
    b.link(geo, "Position", sep, "Vector")
    haze = b.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    b.link(sep, "Z", haze, "Value")
    haze.inputs["From Min"].default_value = -3.0
    haze.inputs["From Max"].default_value = -8.0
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
    em = b.node("ShaderNodeEmission")
    haze_col = b.mix(1.0, (0.085, 0.09, 0.105, 1.0), (0.135, 0.14, 0.16, 1.0), blend="MIX")
    n3 = b.noise(0.25, 3.0, 0.5, b.obj_coords())
    b.nt.links.new(n3.outputs["Fac"], haze_col.inputs[0])
    b.link(haze_col, "Result", em, "Color")
    mixs = b.node("ShaderNodeMixShader")
    b.link(haze_f, "Value", mixs, "Fac")
    b.nt.links.new(b.bsdf.outputs[0], mixs.inputs[1])
    b.nt.links.new(em.outputs[0], mixs.inputs[2])
    b.nt.links.new(mixs.outputs[0], b.out.inputs["Surface"])
    M["mountain"] = mat

''')

patch("src/sws/accumulator.py", [
    ('''    specs = [((0.46, 0.06, 1.30), 6, 0.17, 0.0150, 0.0035),    # main: up and to image-right, leaves the frame
             ((-0.66, 0.10, 0.78), 6, 0.20, 0.0110, 0.0030),   # long left
             ((0.62, -0.04, 0.74), 6, 0.21, 0.0100, 0.0030),   # right
             ((-0.40, -0.08, 0.46), 5, 0.22, 0.0080, 0.0025),   # short left
             ((0.10, 0.34, 1.02), 6, 0.22, 0.0085, 0.0025),     # back
             ((0.02, -0.30, 0.92), 5, 0.22, 0.0075, 0.0025)]    # front
''', '''    specs = [((0.46, 0.06, 1.30), 6, 0.15, 0.0115, 0.0028),    # main: up and to image-right, leaves the frame
             ((-0.66, 0.10, 0.78), 6, 0.17, 0.0090, 0.0025),   # long left
             ((0.62, -0.04, 0.74), 6, 0.18, 0.0080, 0.0025),   # right
             ((-0.40, -0.08, 0.46), 5, 0.19, 0.0065, 0.0022),   # short left
             ((0.10, 0.34, 1.02), 6, 0.19, 0.0070, 0.0022)]     # back
'''),
    ('''    for i, fracs in ((0, (0.30, 0.52, 0.70)), (1, (0.34, 0.60)), (2, (0.40,)), (4, (0.45,))):''',
     '''    for i, fracs in ((0, (0.42,)), (1, (0.38, 0.64)), (2, (0.46,))):'''),
    ('''            forks.append(bolt(st, st + Vector((r.uniform(-0.42, 0.42), r.uniform(-0.14, 0.14), r.uniform(0.10, 0.34))),
                              4, 0.24, 0.0060, 0.0015))''',
     '''            forks.append(bolt(st, st + Vector((r.uniform(-0.40, 0.40), r.uniform(-0.10, 0.10), r.uniform(0.14, 0.36))),
                              4, 0.22, 0.0050, 0.0012))'''),
    ('''0.019,
                     mats=M["emit_glow"], segs=8)''', '''0.013,
                     mats=M["emit_glow"], segs=8)'''),
])
patch("src/sws/materials.py", [
    ('''emission=(0.36, 0.62, 1.0, 1.0), emit_strength=2.6)''', '''emission=(0.36, 0.62, 1.0, 1.0), emit_strength=1.7)'''),
])
print("patched all")
