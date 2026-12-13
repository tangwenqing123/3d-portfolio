# -*- coding: utf-8 -*-
"""One-off batch patch 5: porthole vista peaks, ridged horns, darker horns/rock, clear glass,
bigger lanterns, warmer plaster/terracotta/wood, lower horizon dome, compositor vignette."""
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


# ================= materials ==========================================================
patch("src/sws/materials.py", [
    ('''    relief = b.ramp((lit, "Value"), [(0.02, srgb("#26272f")), (0.30, srgb("#4c4a4f")), (0.62, srgb("#8f877b"))])''',
     '''    relief = b.ramp((lit, "Value"), [(0.02, srgb("#1f2027")), (0.30, srgb("#3b3a40")), (0.62, srgb("#6d675f"))])'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.32, srgb("#4e4740")), (0.52, srgb("#766d63")), (0.74, srgb("#9c9184"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.32, srgb("#443e38")), (0.52, srgb("#6a6258")), (0.74, srgb("#8d8275"))])'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#ab8d6f")), (0.7, srgb("#cdb396"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#a07d58")), (0.7, srgb("#c29b72"))])'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#8e5f49")), (0.7, srgb("#b07c63"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#8a4d33")), (0.7, srgb("#b06a48"))])'''),
    ('''    groove = b.ramp((frac, "Value"), [(0.0, srgb("#2a150b")), (0.08, srgb("#ffffff")), (0.92, srgb("#ffffff")), (1.0, srgb("#2a150b"))])
    col = b.ramp((grain, "Fac"), [(0.35, srgb("#55301c")), (0.7, srgb("#8a5432"))])''',
     '''    groove = b.ramp((frac, "Value"), [(0.0, srgb("#3a1d10")), (0.08, srgb("#ffffff")), (0.92, srgb("#ffffff")), (1.0, srgb("#3a1d10"))])
    col = b.ramp((grain, "Fac"), [(0.35, srgb("#6a3a22")), (0.7, srgb("#a4653c"))])'''),
    ('''
    gl.inputs["Roughness"].default_value = 0.04
''',
     '''
    gl.inputs["Roughness"].default_value = 0.03          # clear glass
'''),
    ('''
    mx.inputs[0].default_value = 0.10
''',
     '''
    mx.inputs[0].default_value = 0.035
'''),
])

# ================= lighting ===========================================================
patch("src/sws/lighting.py", [
    ('''    cr.elements[0].position, cr.elements[0].color = 0.0, (0.19, 0.185, 0.19, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.25, 0.255, 0.275, 1.0)
    e = cr.elements.new(0.55)
    e.color = (0.52, 0.54, 0.59, 1.0)
    e = cr.elements.new(1.0)
    e.color = (1.38, 1.40, 1.46, 1.0)
''', '''    cr.elements[0].position, cr.elements[0].color = 0.0, (0.16, 0.155, 0.16, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.18, 0.185, 0.20, 1.0)
    e = cr.elements.new(0.55)
    e.color = (0.46, 0.48, 0.53, 1.0)
    e = cr.elements.new(1.0)
    e.color = (1.30, 1.32, 1.38, 1.0)
'''),
    ('''        point(f"LGT_Lantern_{i + 1}", p, 5.0, (1.0, 0.58, 0.24), 0.05)''',
     '''        point(f"LGT_Lantern_{i + 1}", p, 9.0, (1.0, 0.58, 0.24), 0.06)'''),
])

# ================= architecture: bigger wall lanterns ==================================
replace_block("src/sws/architecture.py", "def build_lantern(M, col, fm, idx):", "def build_thermometer(M, col, fm):", '''def build_lantern(M, col, fm, idx, S=1.4):
    """Wall sconce: copper back plate + amber capsule in a 4-bar copper cage (S = scale)."""
    n = f"SM_Arch_Lantern_{idx}"
    plate = rounded_box(n + "_Plate", col, (0.10 * S, 0.17 * S, 0.022 * S), bevel=0.008 * S, mats=M["copper"])
    transform(plate, fm)
    base = fm @ Matrix.Translation((0.0, 0.0, 0.075 * S)) @ LAY
    glow = cylinder(n + "_Glass", col, 0.058 * S, 0.17 * S, segs=24, mats=M["emit_lantern"], z0=-0.085 * S)
    transform(glow, base)
    for name, r, h, zoff, r_top in (("Cap_Top", 0.08, 0.03, 0.083, None), ("Cap_Dome", 0.06, 0.03, 0.113, 0.022),
                                    ("Cap_Bottom", 0.072, 0.028, -0.113, None)):
        c = cylinder(f"{n}_{name}", col, r * S, h * S, segs=24, mats=M["copper"], r_top=r_top * S if r_top else None,
                     z0=zoff * S)
        transform(c, base)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        bar = cylinder(f"{n}_Bar_{k + 1}", col, 0.007 * S, 0.17 * S, segs=8, mats=M["copper"], z0=-0.085 * S)
        transform(bar, base @ Matrix.Translation((0.062 * S * math.cos(a), 0.062 * S * math.sin(a), 0.0)))


''')

# ================= render: gentle photographic vignette ================================
patch("src/sws/render.py", [
    ('''        ng.links.new(last, g.inputs["Image"])
        last = g.outputs["Image"]
    ng.links.new(last, out.inputs[0])
''', '''        ng.links.new(last, g.inputs["Image"])
        last = g.outputs["Image"]
    if vignette > 0.0:
        last = _vignette(ng, last, vignette)
    ng.links.new(last, out.inputs[0])
'''),
    ('''def build_compositor(threshold=1.2, strength=0.22, size=0.62, fog=0.0):''',
     '''def _vignette(ng, src, strength):
    """Multiply the frame by 1 - strength * smoothstep(radius): a light lens fall-off toward the
    corners, as in the reference (its bottom corners sit ~25 % darker than the courtyard)."""
    ic = ng.nodes.new("CompositorNodeImageCoordinates")
    ic.location = (300, -350)
    ng.links.new(src, ic.inputs["Image"])
    ln = ng.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    ln.location = (480, -350)
    ng.links.new(ic.outputs["Uniform"], ln.inputs[0])
    mr = ng.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.location = (640, -350)
    ng.links.new(ln.outputs["Value"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value = 0.62
    mr.inputs["From Max"].default_value = 1.25
    mul = ng.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY_ADD"
    mul.location = (800, -350)
    ng.links.new(mr.outputs["Result"], mul.inputs[0])
    mul.inputs[1].default_value = -strength
    mul.inputs[2].default_value = 1.0
    cc = ng.nodes.new("CompositorNodeCombineColor")
    cc.location = (960, -350)
    for sock in ("Red", "Green", "Blue"):
        ng.links.new(mul.outputs[0], cc.inputs[sock])
    mx = ng.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.blend_type = "MULTIPLY"
    mx.location = (1140, 0)
    mx.inputs[0].default_value = 1.0
    ng.links.new(src, [s for s in mx.inputs if s.identifier == "A_Color"][0])
    ng.links.new(cc.outputs[0], [s for s in mx.inputs if s.identifier == "B_Color"][0])
    out.location = (1400, 0)
    return [s for s in mx.outputs if s.identifier == "Result_Color"][0]


def build_compositor(threshold=1.2, strength=0.22, size=0.62, fog=0.0, vignette=0.22):'''),
])

# ================= sky texture: smaller storm break ====================================
patch("src/sws/skytex.py", [
    ('''FLASHES = [(578, 22, 34, 1.0),''', '''FLASHES = [(578, 22, 25, 0.85),'''),
    ('''fmask += g if fr >= 30.0 else 0.22 * g''', '''fmask += g if fs >= 0.8 else 0.22 * g'''),
])
print("patched all")
