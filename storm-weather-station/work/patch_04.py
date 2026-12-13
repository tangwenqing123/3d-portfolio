# -*- coding: utf-8 -*-
"""One-off batch patch 4: top-down key light, warmer albedos, brighter sky emission."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    s = open(path, encoding="utf-8").read()
    for a, b in pairs:
        assert a in s, (rel, a[:70])
        s = s.replace(a, b)
    open(path, "w", encoding="utf-8").write(s)


patch("src/sws/lighting.py", [
    ('''    area("LGT_Key_StormBreak", (-11.0, -6.0, 19.0), (-0.5, 1.0, 0.0), 17.0, 1300.0, (0.86, 0.90, 1.0))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 1500.0, (0.84, 0.89, 1.0), size_y=12.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 700.0, (0.72, 0.82, 1.0), size_y=6.0)
''', '''    # the reference is lit top-down: the floor is the brightest zone, vertical faces sit ~35 % darker
    area("LGT_Key_StormBreak", (-5.5, -3.0, 22.0), (-0.5, 1.0, 0.0), 16.0, 1700.0, (1.0, 0.95, 0.88))
    area("LGT_Fill_Front", (0.5, -18.0, 9.0), (0.0, 4.74, 1.2), 26.0, 480.0, (0.86, 0.90, 1.0), size_y=12.0)
    area("LGT_Rim_BackRight", (12.0, 14.0, 11.0), (0.5, 0.5, 1.4), 9.0, 600.0, (0.74, 0.82, 1.0), size_y=6.0)
'''),
    ('''    cr.elements[0].position, cr.elements[0].color = 0.0, (0.24, 0.235, 0.245, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.36, 0.37, 0.40, 1.0)
    e = cr.elements.new(0.55)
    e.color = (0.62, 0.65, 0.71, 1.0)
    e = cr.elements.new(1.0)
    e.color = (0.98, 1.02, 1.10, 1.0)
''', '''    cr.elements[0].position, cr.elements[0].color = 0.0, (0.19, 0.185, 0.19, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.47, (0.25, 0.255, 0.275, 1.0)
    e = cr.elements.new(0.55)
    e.color = (0.52, 0.54, 0.59, 1.0)
    e = cr.elements.new(1.0)
    e.color = (1.38, 1.40, 1.46, 1.0)
'''),
    ('''def build_world(sc, strength=1.0, streak=4.5):''', '''def build_world(sc, strength=1.25, streak=4.5, dome=1.0):'''),
    ('''    bg.inputs["Strength"].default_value = 1.0 * strength
''', '''    bg.inputs["Strength"].default_value = dome
'''),
])

patch("src/sws/materials.py", [
    ('''    col = b.ramp((n1, "Fac"), [(0.35, srgb("#c9b7a3")), (0.7, srgb("#e4d5c3"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    grain = b.noise(220.0, 2.0, 0.5, b.obj_coords())
    b.bump((grain, "Fac"), strength=0.06, distance=0.004)
    b.set("Roughness", 0.50)''',
     '''    col = b.ramp((n1, "Fac"), [(0.35, srgb("#b39374")), (0.7, srgb("#d4b593"))])
    b.link(col, "Color", b.bsdf, "Base Color")
    grain = b.noise(220.0, 2.0, 0.5, b.obj_coords())
    b.bump((grain, "Fac"), strength=0.06, distance=0.004)
    b.set("Roughness", 0.50)'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#d2bb9f")), (0.7, srgb("#eedcc4"))])
    n1b = b.noise(6.0, 3.0, 0.5, b.obj_coords())
    mott = b.ramp((n1b, "Fac"), [(0.35, srgb("#dccbb6")), (0.65, srgb("#ffffff"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#c4a684")), (0.7, srgb("#e2c8a6"))])
    n1b = b.noise(6.0, 3.0, 0.5, b.obj_coords())
    mott = b.ramp((n1b, "Fac"), [(0.35, srgb("#d9c3a8")), (0.65, srgb("#fff6ea"))])'''),
    ('''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#b79f88")), (0.7, srgb("#d4bfab"))])''',
     '''    col = b.ramp((n1, "Fac"), [(0.3, srgb("#ab8d6f")), (0.7, srgb("#cdb396"))])'''),
    ('''    tint = b.ramp((cells, "Color"), [(0.0, srgb("#b39781")), (1.0, srgb("#d9c0a8"))])''',
     '''    tint = b.ramp((cells, "Color"), [(0.0, srgb("#b88f69")), (1.0, srgb("#d6ad87"))])'''),
    ('''    mott = b.ramp((n1, "Fac"), [(0.35, srgb("#cdbcab")), (0.65, srgb("#fff5e8"))])''',
     '''    mott = b.ramp((n1, "Fac"), [(0.35, srgb("#c8ac90")), (0.65, srgb("#fff0dc"))])'''),
    ('''    joint = b.ramp((edge, "Distance"), [(0.0, srgb("#5a5048")), (0.016, srgb("#ffffff"))])''',
     '''    joint = b.ramp((edge, "Distance"), [(0.0, srgb("#6f6156")), (0.009, srgb("#ffffff"))])'''),
    ('''    grout = b.mix((joint, "Color"), srgb("#a08c7a"), (1.0, 1.0, 1.0, 1.0))''',
     '''    grout = b.mix((joint, "Color"), srgb("#a88c72"), (1.0, 1.0, 1.0, 1.0))'''),
    ('''    n1 = b.noise(1.6, 6.0, 0.62, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.32, srgb("#5d554c")), (0.52, srgb("#8b8276")), (0.74, srgb("#b9ae9f"))])''',
     '''    n1 = b.noise(1.6, 6.0, 0.62, b.obj_coords())
    col = b.ramp((n1, "Fac"), [(0.32, srgb("#4e4740")), (0.52, srgb("#766d63")), (0.74, srgb("#9c9184"))])'''),
])
print("patched all")
