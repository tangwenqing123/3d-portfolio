# -*- coding: utf-8 -*-
"""One-off batch patch 8: right/left horns placed clear of the porthole sight lines, final light
trim for Cycles, amber lanterns, darker door glass, saturated coping."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    for a, b in pairs:
        assert a in s, (rel, a[:70])
        s = s.replace(a, b)
    open(path, "w", encoding="utf-8").write(s)


patch("src/sws/environment.py", [
    ("    (-6.0, 2.2, 2.2, 2.0, -1.5), (-6.3, 4.6, 1.9, 2.6, -2.5), (-5.85, 7.0, 1.15, 2.2, -3.5),\n",
     "    (-6.0, 2.2, 2.2, 2.0, -1.5), (-6.3, 4.6, 2.2, 2.6, -2.5), (-5.85, 7.0, 1.35, 2.2, -3.5),\n"),
    ("    (6.23, 9.0, 0.4, 2.4, -4.5), (5.0, 11.2, 0.25, 2.4, -5.5), (5.9, 30.0, -5.1, 2.2, -11.0),\n",
     "    (6.23, 9.0, 0.4, 2.4, -4.5), (5.0, 11.2, 0.0, 2.4, -5.5), (7.0, 60.0, -14.9, 5.0, -30.0),\n"),
])
patch("src/sws/lighting.py", [
    ("    build_world(sc, dome=0.86)\n", "    build_world(sc, dome=0.80)\n"),
    ('''    area("LGT_Key_StormBreak", (-5.5, -3.0, 22.0), (-0.5, 1.0, 0.0), 16.0, 1450.0, (1.0, 0.95, 0.88))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 400.0, (0.86, 0.90, 1.0), size_y=12.0)
''', '''    area("LGT_Key_StormBreak", (-5.5, -3.0, 22.0), (-0.5, 1.0, 0.0), 16.0, 1330.0, (1.0, 0.95, 0.88))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 370.0, (0.86, 0.90, 1.0), size_y=12.0)
'''),
])
patch("src/sws/materials.py", [
    ('''emission=(1.0, 0.58, 0.20, 1.0), emit_strength=9.0)''', '''emission=(1.0, 0.50, 0.15, 1.0), emit_strength=5.0)'''),
    ('''    M["glass_blue"] = _simple("MAT_Glass_Opaque_Blue", srgb("#9fb4c2"), rough=0.08, spec=0.7, coat=0.5)''',
     '''    M["glass_blue"] = _simple("MAT_Glass_Opaque_Blue", srgb("#5f7786"), rough=0.06, spec=0.7, coat=0.5)'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#8a4d33")), (0.7, srgb("#b06a48"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#8a4026")), (0.7, srgb("#b0603a"))])'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.32, srgb("#443e38")), (0.52, srgb("#6a6258")), (0.74, srgb("#8d8275"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.32, srgb("#3e3833")), (0.52, srgb("#625a51")), (0.74, srgb("#82786c"))])'''),
    ('''    relief = b.ramp((lit, "Value"), [(0.02, srgb("#1f2027")), (0.30, srgb("#4a484e")), (0.62, srgb("#6d675f"))])''',
     '''    relief = b.ramp((lit, "Value"), [(0.02, srgb("#22232b")), (0.30, srgb("#55535a")), (0.62, srgb("#787169"))])'''),
])
patch("src/sws/skytex.py", [
    ("    ([(282, 82), (287, 97), (284, 108), (292, 121), (289, 136), (293, 147)], 1.15, 0.95),\n",
     "    ([(277, 84), (280, 98), (277, 109), (283, 120), (281, 134), (284, 145)], 1.0, 0.9),\n"),
    ("    ([(286, 99), (277, 110), (275, 119)], 0.7, 0.6),\n", "    ([(279, 100), (287, 111), (289, 120)], 0.7, 0.6),\n"),
    ("           (192, 90, 14, 0.6), (287, 88, 14, 0.6), (536, 90, 14, 0.6), (46, 62, 12, 0.4)]",
     "           (192, 90, 14, 0.6), (281, 90, 12, 0.45), (536, 90, 14, 0.6), (46, 62, 12, 0.4)]"),
])
print("patched all")
