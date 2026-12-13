"""Stage 1 — hall shell: floor, cladding walls, columns, roof deck, trusses,
skylights, windows and doors. Saves to --save path."""
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def wipe():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.images):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def build_materials():
    m = {}
    m["floor"] = C.mat_concrete()
    m["cladding"] = C.mat_cladding()
    m["wainscot"] = C.mat_noise("M_Wainscot", (0.16, 0.17, 0.18), (0.24, 0.25, 0.27),
                                metallic=0.2, rough_a=0.5, rough_b=0.68, scale=4, bump=0.08)
    m["struct"] = C.mat_metal_noise("M_Steel_Struct", (0.045, 0.055, 0.065), (0.085, 0.095, 0.11),
                                    metallic=0.7, rough_a=0.42, rough_b=0.6, scale=4, bump=0.04)
    m["galv"] = C.mat_metal_noise("M_Steel_Galv", (0.42, 0.45, 0.47), (0.55, 0.58, 0.60),
                                  metallic=0.85, rough_a=0.28, rough_b=0.46, scale=7, bump=0.05)
    m["white_steel"] = C.mat_noise("M_Steel_White", (0.56, 0.58, 0.60), (0.66, 0.68, 0.70),
                                   metallic=0.3, rough_a=0.3, rough_b=0.45, scale=5, bump=0.03)
    m["blue"] = C.mat("M_Industrial_Blue", (0.028, 0.105, 0.30), metallic=0.25, rough=0.38)
    m["blue_light"] = C.mat("M_Blue_Light", (0.045, 0.23, 0.52), metallic=0.15, rough=0.42)
    m["ceiling"] = C.mat_noise("M_Ceiling_Steel", (0.09, 0.10, 0.112), (0.17, 0.18, 0.195),
                               metallic=0.55, rough_a=0.55, rough_b=0.72, scale=3, bump=0.05)
    m["window_glow"] = C.mat_emit("M_Window_Glow", (0.72, 0.84, 1.0), 2.4)
    m["skylight"] = C.mat_emit("M_Skylight_Glow", (0.86, 0.93, 1.0), 3.0)
    m["glass"] = C.mat("M_Glass_Clear", (0.55, 0.62, 0.68), metallic=0.0, rough=0.06)
    g = m["glass"]
    b = C._bsdf(g)
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["IOR"].default_value = 1.45
    m["yellow"] = C.mat("M_Safety_Yellow", (0.72, 0.44, 0.03), metallic=0.2, rough=0.45)
    m["door_gray"] = C.mat_noise("M_Dock_Door", (0.30, 0.32, 0.34), (0.42, 0.44, 0.46),
                                 metallic=0.35, rough_a=0.4, rough_b=0.55, scale=6, bump=0.03)
    m["dark_blue"] = C.mat("M_Door_Blue", (0.022, 0.06, 0.13), metallic=0.2, rough=0.45)
    m["white_paint"] = C.mat("M_White_Paint", (0.75, 0.76, 0.76), metallic=0.05, rough=0.4)
    return m


def build_shell(m):
    shell = C.col("shell")

    # floor
    floor = C.MeshBuilder("SM_Floor_Main", m["floor"], shell)
    floor.box((22.0, 38.0, 0.20), (0, 0, -0.10))
    floor.finish()

    # walls (base slabs + vertical cladding ribs + wainscot + blue stripe)
    thickness = 0.20
    h = 8.2
    walls = {
        "E": ((11.0 + thickness / 2, 0, h / 2), (thickness, 38.0, h), "Y"),
        "W": ((-11.0 - thickness / 2, 0, h / 2), (thickness, 38.0, h), "Y"),
        "N": ((0, 19.0 + thickness / 2, h / 2), (22.0, thickness, h), "X"),
        "S": ((0, -19.0 - thickness / 2, h / 2), (22.0, thickness, h), "X"),
    }
    for key, (loc, size, run) in walls.items():
        b = C.MeshBuilder(f"SM_Wall_{key}", m["cladding"], shell)
        b.box(size, loc)
        # vertical ribs above the wainscot
        if key in ("E", "W"):
            sign = 1 if key == "E" else -1
            xs = sign * (11.0 - 0.005)
            for i in range(85):
                y = -18.9 + i * 0.45 + 0.225
                b.box((0.03, 0.055, h - 1.4), (xs, y, 1.4 + (h - 1.4) / 2))
        else:
            sign = 1 if key == "N" else -1
            ys = sign * (19.0 - 0.005)
            for i in range(49):
                x = -10.9 + i * 0.45 + 0.225
                b.box((0.055, 0.03, h - 1.4), (x, ys, 1.4 + (h - 1.4) / 2))
        b.finish(name=f"SM_Wall_{key}")

    # wainscot + blue stripe bands
    for key in ("E", "W", "N", "S"):
        band = C.MeshBuilder(f"SM_WallBand_{key}", m["wainscot"], shell)
        stripe = C.MeshBuilder(f"SM_WallStripe_{key}", m["blue"], shell)
        if key in ("E", "W"):
            sign = 1 if key == "E" else -1
            x0 = sign * (11.0 - 0.028)
            band.box((0.07, 38.0, 1.18), (sign * (11.0 - 0.005), 0, 0.59))
            stripe.box((0.07, 38.0, 0.22), (sign * (11.0 - 0.005), 0, 1.27))
        else:
            sign = 1 if key == "N" else -1
            y0 = sign * (19.0 - 0.028)
            band.box((22.0, 0.07, 1.18), (0, sign * (19.0 - 0.005), 0.59))
            stripe.box((22.0, 0.07, 0.22), (0, sign * (19.0 - 0.005), 1.27))
        band.finish(name=f"SM_WallBand_{key}")
        stripe.finish(name=f"SM_WallStripe_{key}")

    # structural columns (I-profile) along all four walls
    b = C.MeshBuilder("SM_Columns_Hall", m["struct"], shell)
    for side in (-1, 1):
        for i in range(10):
            y = -18 + i * 4.0
            x = side * 10.84
            b.box((0.055, 0.24, 8.2), (x, y, 4.1))
            b.box((0.24, 0.045, 8.2), (x - 0.075, y, 4.1))
            b.box((0.24, 0.045, 8.2), (x + 0.075, y, 4.1))
            b.box((0.42, 0.42, 0.06), (x, y, 0.03))
    for side in (-1, 1):
        for i in range(5):
            x = -8.8 + i * 4.4
            y = side * 18.84
            b.box((0.24, 0.055, 8.2), (x, y, 4.1))
            b.box((0.045, 0.24, 8.2), (x, y - 0.075, 4.1))
            b.box((0.045, 0.24, 8.2), (x, y + 0.075, 4.1))
            b.box((0.42, 0.42, 0.06), (x, y, 0.03))
    b.finish()

    # roof deck + underside ribs
    roof = C.MeshBuilder("SM_Roof_Deck", m["ceiling"], shell)
    roof.box((22.4, 38.4, 0.20), (0, 0, 8.30))
    for i in range(49):
        x = -10.8 + i * 0.45
        roof.box((0.06, 38.2, 0.045), (x, 0, 8.19))
    roof.finish()

    # roof trusses (9 bays) + purlins
    truss = C.MeshBuilder("SM_Roof_Trusses", m["struct"], shell)
    for i in range(9):
        y = -18 + i * 4.5
        xa, xb = -10.9, 10.9
        truss.beam((xa, y, 7.05), (xb, y, 7.05), 0.16, 0.22)          # bottom chord
        truss.beam((xa, y, 8.02), (xb, y, 8.02), 0.14, 0.16)          # top chord
        for j in range(7):
            x = -10.9 + j * (21.8 / 6)
            truss.beam((x, y, 7.05), (x, y, 8.02), 0.10, 0.10)        # vertical
        for j in range(6):
            x_a = -10.9 + j * (21.8 / 6)
            x_b = -10.9 + (j + 1) * (21.8 / 6)
            if j % 2 == 0:
                truss.beam((x_a, y, 7.05), (x_b, y, 8.02), 0.075, 0.09)
            else:
                truss.beam((x_a, y, 8.02), (x_b, y, 7.05), 0.075, 0.09)
    for x in (-8, -4, 0, 4, 8):
        truss.beam((x, -18.9, 8.13), (x, 18.9, 8.13), 0.07, 0.14)
    truss.finish()

    # skylights: 3 large central + 2 side
    frames = C.MeshBuilder("SM_Skylight_Frames", m["struct"], shell)
    glass = C.MeshBuilder("SM_Skylight_Panels", m["skylight"], shell)
    skylights = [((0, -9.0), 5.6, 2.8), ((0, 0.0), 5.6, 2.8), ((0, 9.0), 5.6, 2.8),
                 ((7.2, -13.0), 3.0, 2.2), ((-7.2, 13.0), 3.0, 2.2)]
    for (cx, cy), sx, sy in skylights:
        z = 8.16
        frames.box((sx + 0.24, 0.12, 0.22), (cx, cy + sy / 2 + 0.06, z), bevel=0.01)
        frames.box((sx + 0.24, 0.12, 0.22), (cx, cy - sy / 2 - 0.06, z), bevel=0.01)
        frames.box((0.12, sy, 0.22), (cx + sx / 2 + 0.06, cy, z), bevel=0.01)
        frames.box((0.12, sy, 0.22), (cx - sx / 2 - 0.06, cy, z), bevel=0.01)
        glass.box((sx + 0.03, sy + 0.03, 0.025), (cx, cy, z))
    frames.finish()
    glass.finish()

    # windows: east band (6), west clerestory (4), north (2), south (2)
    frame_b = C.MeshBuilder("SM_Window_Frames", m["white_steel"], shell)
    glass_b = C.MeshBuilder("SM_Window_Panels", m["window_glow"], shell)

    def window(face, a, b, zc, w, h):
        """face E/W: a=y center, b=x plane. face N/S: a=x center, b=y plane."""
        if face in ("E", "W"):
            x = b
            # outer frame
            frame_b.box((0.10, w + 0.16, 0.10), (x, a, zc + h / 2 + 0.03))
            frame_b.box((0.10, w + 0.16, 0.10), (x, a, zc - h / 2 - 0.03))
            frame_b.box((0.10, 0.10, h), (x, a - w / 2 - 0.03, zc))
            frame_b.box((0.10, 0.10, h), (x, a + w / 2 + 0.03, zc))
            frame_b.box((0.07, 0.045, h), (x, a, zc))  # mullion
            glass_b.box((0.02, w + 0.04, h + 0.04), (x + (-0.02 if x > 0 else 0.02), a, zc))
        else:
            y = b
            frame_b.box((w + 0.16, 0.10, 0.10), (a, y, zc + h / 2 + 0.03))
            frame_b.box((w + 0.16, 0.10, 0.10), (a, y, zc - h / 2 - 0.03))
            frame_b.box((0.10, 0.10, h), (a - w / 2 - 0.03, y, zc))
            frame_b.box((0.10, 0.10, h), (a + w / 2 + 0.03, y, zc))
            frame_b.box((0.045, 0.07, h), (a, y, zc))
            glass_b.box((w + 0.04, 0.02, h + 0.04), (a, y + (-0.02 if y > 0 else 0.02), zc))

    for y in (-11.0, -6.6, -2.2, 2.2, 6.6, 11.0):
        window("E", y, 11.0 - 0.03, 4.75, 2.6, 1.5)
    for y in (-12.0, -4.0, 4.0, 12.0):
        window("W", y, -11.0 + 0.03, 5.55, 2.2, 1.15)
    for x in (8.3,):
        window("N", x, 19.0 - 0.03, 4.9, 4.2, 1.5)
    for x in (-8.3, 8.3):
        window("S", x, -19.0 + 0.03, 5.3, 3.0, 1.15)
    frame_b.finish()
    glass_b.finish()

    build_doors(m)


def build_doors(m):
    shell = C.col("shell")

    # south logistics dock door
    d = C.MeshBuilder("SM_DockDoor_South", m["door_gray"], shell)
    d.box((5.0, 0.12, 4.5), (-4.5, -18.95, 2.25), bevel=0.02)
    for i in range(6):
        z = 0.55 + i * 0.72
        d.box((5.02, 0.05, 0.06), (-4.5, -18.90, z))
    d.finish()
    f = C.MeshBuilder("SM_DockDoor_Frame", m["yellow"], shell)
    f.box((0.14, 0.16, 4.8), (-7.08, -18.92, 2.4))
    f.box((0.14, 0.16, 4.8), (-1.92, -18.92, 2.4))
    f.box((5.4, 0.16, 0.16), (-4.5, -18.92, 4.78))
    f.finish()

    # north double personnel door
    d = C.MeshBuilder("SM_Door_North", m["dark_blue"], shell)
    d.box((1.15, 0.10, 2.45), (6.0, 18.96, 1.225), bevel=0.02)
    d.box((1.15, 0.10, 2.45), (7.22, 18.96, 1.225), bevel=0.02)
    d.finish()
    gl = C.MeshBuilder("SM_Door_North_Glass", m["glass"], shell)
    gl.box((0.55, 0.04, 0.6), (6.0, 18.99, 1.85))
    gl.box((0.55, 0.04, 0.6), (7.22, 18.99, 1.85))
    gl.finish()
    f = C.MeshBuilder("SM_Door_North_Frame", m["white_steel"], shell)
    f.box((0.08, 0.12, 2.62), (5.38, 18.90, 1.31))
    f.box((0.08, 0.12, 2.62), (7.84, 18.90, 1.31))
    f.box((2.54, 0.12, 0.10), (6.61, 18.90, 2.58))
    f.finish()

    # west service door
    d = C.MeshBuilder("SM_Door_West", m["dark_blue"], shell)
    d.box((0.10, 1.05, 2.2), (-10.96, -14.2, 1.1), bevel=0.02)
    d.finish()
    f = C.MeshBuilder("SM_Door_West_Frame", m["white_steel"], shell)
    f.box((0.12, 0.08, 2.36), (-10.92, -14.78, 1.18))
    f.box((0.12, 0.08, 2.36), (-10.92, -13.62, 1.18))
    f.box((0.12, 1.25, 0.10), (-10.92, -14.2, 2.31))
    f.finish()


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    wipe()
    C.set_units()
    C.ensure_root()
    m = build_materials()
    build_shell(m)
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
