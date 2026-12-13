# -*- coding: utf-8 -*-
"""One-off batch patch 9 (round-2 trims): horn light direction, START/key spacing, flatter porthole
rims, calmer teal, floor tint."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    for a, b in pairs:
        assert a in s, (rel, a[:70])
        s = s.replace(a, b)
    open(path, "w", encoding="utf-8").write(s)


patch("src/sws/materials.py", [
    ('''    lit.inputs[1].default_value = (-0.78, -0.18, 0.60)      # storm break: upper left, not from the camera''',
     '''    lit.inputs[1].default_value = (-0.55, -0.60, 0.58)      # storm break: front-left, above the camera'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.35, srgb("#3b6761")), (0.7, srgb("#5d9188"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.35, srgb("#44655f")), (0.7, srgb("#6b8c84"))])'''),
    ('''    tint = b.ramp((cells, "Color"), [(0.0, srgb("#b88f69")), (1.0, srgb("#d6ad87"))])''',
     '''    tint = b.ramp((cells, "Color"), [(0.0, srgb("#b89070")), (1.0, srgb("#d4ad8a"))])'''),
    ('''    mott = b.ramp((n1, "Fac"), [(0.35, srgb("#c8ac90")), (0.65, srgb("#fff0dc"))])''',
     '''    mott = b.ramp((n1, "Fac"), [(0.35, srgb("#c4a892")), (0.65, srgb("#fceedc"))])'''),
])
patch("src/sws/console.py", [
    ("    cols = (-0.393, -0.048, 0.297)\n", "    cols = (-0.433, -0.088, 0.257)\n"),
    ("    sx, sz, sr = 0.55, 0.70, 0.235\n", "    sx, sz, sr = 0.58, 0.70, 0.235\n"),
    ("    bx, bz = 0.44, 1.13\n", "    bx, bz = 0.47, 1.13\n"),
])
patch("src/sws/layout.py", [
    ("PORTHOLE_R_RIM_IN = 0.62\nPORTHOLE_R_RIM_OUT = 0.84\n", "PORTHOLE_R_RIM_IN = 0.655\nPORTHOLE_R_RIM_OUT = 0.82\n"),
])
patch("src/sws/architecture.py", [
    ("    ro = L.PORTHOLE_R_RIM_OUT\n    embr = [(0.0, 0.40), (ro, 0.40), (ro, 0.0),",
     "    ro = L.PORTHOLE_R_RIM_IN + 0.012\n    embr = [(0.0, 0.40), (ro, 0.40), (ro, 0.0),"),
    ('''        rg = L.PORTHOLE_R_RIM_OUT + (L.PORTHOLE_EMBRASURE_R - L.PORTHOLE_R_RIM_OUT) * 0.31 / wall_t - 0.004
''',
     '''        rf = L.PORTHOLE_R_RIM_IN + 0.012
        rg = rf + (L.PORTHOLE_EMBRASURE_R - rf) * 0.31 / wall_t - 0.004
'''),
    ('''                    rounded_profile(L.PORTHOLE_R_RIM_IN, L.PORTHOLE_R_RIM_OUT, -0.06, 0.095, 0.028),
                    col, mats=M["teal"], segs=72)''',
     '''                    rounded_profile(L.PORTHOLE_R_RIM_IN, L.PORTHOLE_R_RIM_OUT, -0.03, 0.05, 0.016),
                    col, mats=M["teal"], segs=72)'''),
    ('''            pos = fm @ Vector((0.74 * math.cos(a), 0.74 * math.sin(a), 0.095))''',
     '''            pos = fm @ Vector((0.7375 * math.cos(a), 0.7375 * math.sin(a), 0.05))'''),
    ('''                riv = sphere(name, col, 0.027, segs=16, rings=8, mats=M["copper"])''',
     '''                riv = sphere(name, col, 0.023, segs=16, rings=8, mats=M["copper"])'''),
])
print("patched all")
