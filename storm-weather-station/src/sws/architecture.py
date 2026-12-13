# -*- coding: utf-8 -*-
"""Station shell: ring wall (tall back wall + low front parapet), copings, floor, wainscot,
portholes, back door, wall lanterns, thermometer and the barometer clock.

Wall-mounted parts use face_matrix(): local X = right (seen from inside), Y = up,
Z = towards the ring centre, so +Z is proud of the plaster and -Z is recessed into the wall.
"""
import math

import bpy
from mathutils import Matrix, Vector

from . import layout as L
from .common import (arch_band_pts, arch_pts, apply_modifiers, arc_sweep, box, coll, cylinder,
                     cylinder_data, empty, extrude_data, face_matrix, lathe, new_obj, polar,
                     ring, rounded_box, rounded_profile, rounded_rect_pts, semi_ellipse_profile,
                     shade_flat, shade_smooth, sphere, torus, transform, tube)

LAY = Matrix.Rotation(-math.pi / 2, 4, "X")   # box height (local Z) -> up (local Y)


def _inner_face_rule(r_in):
    return lambda p0, p1: 1 if (abs(p0[0] - r_in) < 1e-6 and abs(p1[0] - r_in) < 1e-6) else 0


def _paint_embrasures(wall, wall_t, mat):
    """Faces inside the splayed porthole reveals get the teal trim material.

    A face counts when every one of its vertices lies strictly between the two wall faces and
    inside the embrasure cone (vertex coordinates only: polygon centres are not reliable on a
    mesh that was just replaced by a boolean).
    """
    me = wall.data
    names = [m.name if m else "" for m in me.materials]
    if mat.name not in names:
        me.materials.append(mat)
        names.append(mat.name)
    idx = names.index(mat.name)
    inv = [face_matrix(polar(L.R_IN, az, L.PORTHOLE_Z), az).inverted() for az in L.PORTHOLE_AZ]
    co = [v.co for v in me.vertices]
    rmax = L.PORTHOLE_EMBRASURE_R + 0.01
    for poly in me.polygons:
        for fm in inv:
            inside = True
            for vi in poly.vertices:
                p = fm @ co[vi]
                if not (-wall_t + 0.003 < p.z < -0.003 and math.hypot(p.x, p.y) < rmax):
                    inside = False
                    break
            if inside:
                poly.material_index = idx
                break
    me.update()


def _dip_rim(objs):
    """Lower the top of the tall wall toward both of its ends, as fitted on the reference
    (-0.26 m at the left end, -0.21 m at the right, plus a steeper drop over the last degrees).
    Only the upper part bends, so the wall below and every wall-mounted part keep their
    measured positions."""
    for ob in objs:
        for v in ob.data.vertices:
            x, y, z = v.co
            az = math.degrees(math.atan2(x, y))
            side = 0 if az < 0.0 else 1
            t = min(max((abs(az) - L.RIM_DIP_START[side]) / L.RIM_DIP_SPAN[side], 0.0), 1.0)
            s = min(max((abs(az) - L.RIM_END[side][1]) / L.RIM_END[side][2], 0.0), 1.0)
            if t <= 0.0 and s <= 0.0:
                continue
            w = min(max((z - 1.3) / (L.WALL_BODY_H - 1.3), 0.0), 1.0)
            drop = L.RIM_DIP[side] * t ** L.RIM_DIP_POW[side] + L.RIM_END[side][0] * s * s * (3.0 - 2.0 * s)
            v.co.z = z - drop * w
        ob.data.update()


def build_architecture(M):
    col = coll("COL_Architecture", "COL_StormStation")
    root = empty("GRP_Station", col)

    # ------------------------------------------------------------------ tower shell
    # The parapet and its coping stop exactly at the tall wall's end planes (face-to-face, no
    # coplanar overlap); the tall coping overhangs the wall ends by 0.3 deg; the wainscot stops
    # 0.3 deg short of them, so no two visible faces share a plane.
    tall_prof = [(L.R_IN, L.BASE_Z), (L.R_OUT, L.BASE_Z), (L.R_OUT, L.WALL_BODY_H), (L.R_IN, L.WALL_BODY_H)]
    tall = arc_sweep("SM_Arch_Wall_Tall", tall_prof, L.TALL_AZ[0], L.TALL_AZ[1], col,
                     mats=[M["wall"], M["plaster"]], edge_rule=_inner_face_rule(L.R_IN), segs=192, cap_mat=0)
    para_prof = [(L.PARA_R_IN, L.BASE_Z), (L.R_OUT, L.BASE_Z), (L.R_OUT, L.PARA_BODY_H), (L.PARA_R_IN, L.PARA_BODY_H)]
    para = arc_sweep("SM_Arch_Parapet", para_prof, L.TALL_AZ[1], L.TALL_AZ[0] + 360.0, col,
                     mats=[M["wall"], M["plaster"]], edge_rule=_inner_face_rule(L.PARA_R_IN), segs=192)
    mid = (L.R_IN + L.R_OUT) / 2
    coping = arc_sweep("SM_Arch_Coping_Tall",
                       semi_ellipse_profile(mid, (L.R_OUT - L.R_IN) / 2 + 0.05, L.WALL_BODY_H - 0.05, L.COPING_RISE),
                       L.TALL_AZ[0] - 0.3, L.TALL_AZ[1] + 0.3, col, mats=M["terracotta"], segs=192)
    pmid = (L.PARA_R_IN + L.R_OUT) / 2
    pcoping = arc_sweep("SM_Arch_Coping_Parapet",
                        semi_ellipse_profile(pmid, (L.R_OUT - L.PARA_R_IN) / 2 + 0.05, L.PARA_BODY_H - 0.01,
                                             L.PARA_TOP_H - L.PARA_BODY_H + 0.01),
                        L.TALL_AZ[1], L.TALL_AZ[0] + 360.0, col, mats=M["terracotta"], segs=192)
    _dip_rim((tall, coping))
    floor = cylinder("SM_Arch_Floor", col, L.PARA_R_IN + 0.06, 0.5, segs=160, mats=M["floor"], z0=-0.5)
    shade_flat(floor)

    # wainscot band + copper rail (two arcs, interrupted by the door)
    half_door_az = math.degrees((L.DOOR_R_OUT + 0.01) / L.R_IN)
    wain_prof = rounded_profile(L.R_IN - L.WAINSCOT_PROUD, L.R_IN + 0.03, -0.01, L.WAINSCOT_H, 0.012)
    for i, (a0, a1) in enumerate(((L.TALL_AZ[0] + 0.3, L.DOOR_AZ - half_door_az),
                                  (L.DOOR_AZ + half_door_az, L.TALL_AZ[1] - 0.3))):
        arc_sweep(f"SM_Arch_Wainscot_{i + 1}", wain_prof, a0, a1, col, mats=M["wainscot"], segs=192)
        rr = L.R_IN - 0.055
        pts = [polar(rr, a0 + (a1 - a0) * k / 48, L.WAINSCOT_H + 0.012) for k in range(49)]
        tube(f"SM_Arch_Wainscot_Rail_{i + 1}", col, [pts], 0.022, mats=M["copper"], segs=12)

    # ------------------------------------------------------------------ openings (boolean)
    wall_t = L.R_OUT - L.R_IN
    cutters = []
    # portholes are splayed embrasures: seen 33 deg off-axis through a 0.92 m wall, a straight
    # tunnel would hide two thirds of the vista (the reference shows almost the full disc)
    ro = L.PORTHOLE_R_RIM_IN + 0.012
    embr = [(0.0, 0.40), (ro, 0.40), (ro, 0.0), (L.PORTHOLE_EMBRASURE_R, -wall_t - 0.02),
            (L.PORTHOLE_EMBRASURE_R, -wall_t - 0.40), (0.0, -wall_t - 0.40)]
    for i, az in enumerate(L.PORTHOLE_AZ):
        fm = face_matrix(polar(L.R_IN, az, L.PORTHOLE_Z), az)
        cutters.append(lathe(f"CUT_Porthole_{i}", embr, col, segs=72))
        transform(cutters[-1], fm)
    door_fm = face_matrix(polar(L.R_IN, L.DOOR_AZ, 0.0), L.DOOR_AZ)
    dpts = [(x, z - 0.3) for (x, z) in arch_pts(L.DOOR_R_OUT - L.DOOR_BAND + 0.02, L.DOOR_SPRING)]
    # right through the wall (the doorway is 0.12 m larger all round than the leaf)
    door_cut = new_obj("CUT_Door", *extrude_data(dpts, wall_t + 0.30, axis="Z", d0=-(wall_t + 0.10)), col)
    transform(door_cut, door_fm)
    for c in cutters + [door_cut]:
        md = tall.modifiers.new("Bool_" + c.name, "BOOLEAN")
        md.operation = "DIFFERENCE"
        md.object = c
        md.solver = "EXACT"
    bpy.context.view_layer.update()
    apply_modifiers(tall)
    _paint_embrasures(tall, wall_t, M["teal"])
    shade_smooth(tall, 35.0)
    for c in cutters + [door_cut]:
        d = c.data
        bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.meshes.remove(d)

    # ------------------------------------------------------------------ portholes
    for i, az in enumerate(L.PORTHOLE_AZ):
        n = f"{i + 1}"
        fm = face_matrix(polar(L.R_IN, az, L.PORTHOLE_Z), az)
        rim = lathe(f"SM_Arch_Porthole_Rim_{n}",
                    rounded_profile(L.PORTHOLE_R_RIM_IN, L.PORTHOLE_R_RIM_OUT, -0.03, 0.05, 0.016),
                    col, mats=M["teal"], segs=72)
        transform(rim, fm)
        # one baked rivet per position (a linked copy of a baked mesh would add the offset twice)
        for k in range(L.PORTHOLE_RIVETS):
            a = math.radians(360.0 * k / L.PORTHOLE_RIVETS + 18.0)
            pos = fm @ Vector((0.7375 * math.cos(a), 0.7375 * math.sin(a), 0.05))
            riv = sphere(f"SM_Arch_Porthole_{n}_Rivet_{k + 1:02d}", col, 0.023, segs=16, rings=8,
                         mats=M["copper"])
            transform(riv, Matrix.Translation(pos))
        rf = L.PORTHOLE_R_RIM_IN + 0.012
        rg = rf + (L.PORTHOLE_EMBRASURE_R - rf) * 0.31 / wall_t - 0.004
        glass = cylinder(f"SM_Arch_Porthole_Glass_{n}", col, rg, 0.012, segs=72, mats=M["glass"], z0=-0.31)
        transform(glass, fm)

    # ------------------------------------------------------------------ back door
    frame = new_obj("SM_Arch_Door_Frame",
                    *extrude_data(arch_band_pts(L.DOOR_R_OUT, L.DOOR_BAND, L.DOOR_SPRING), 0.175, axis="Z", d0=-0.10),
                    col, mats=M["teal"], smooth=True, sharp_angle=35.0)
    transform(frame, door_fm)
    LF = -0.10  # leaf front plane (recessed 10 cm)
    leaf = new_obj("SM_Arch_Door_Leaf",
                   *extrude_data(arch_pts(L.DOOR_R_OUT - L.DOOR_BAND - 0.006, L.DOOR_SPRING), 0.07, axis="Z",
                                 d0=LF - 0.07),
                   col, mats=M["wood"], smooth=True, sharp_angle=35.0)
    transform(leaf, door_fm)
    rb = L.DOOR_R_OUT - L.DOOR_BAND / 2
    rivets = [(rb * math.cos(a), L.DOOR_SPRING + rb * math.sin(a))
              for a in (math.pi / 2, math.pi / 4, 3 * math.pi / 4, math.pi * 0.2, math.pi * 0.8)]
    rivets += [(sx * rb, z) for z in (0.25, 0.75, 1.25) for sx in (-1, 1)]
    for k, (x, z) in enumerate(rivets):
        r = sphere(f"SM_Arch_Door_Rivet_{k + 1:02d}", col, 0.024, segs=16, rings=8, mats=M["copper"])
        transform(r, Matrix.Translation(door_fm @ Vector((x, z, 0.075))))
    win = torus("SM_Arch_Door_Window_Rim", col, 0.105, 0.022, segs=40, rsegs=10, mats=M["teal"])
    transform(win, door_fm @ Matrix.Translation((0.0, 1.52, LF)))
    wg = cylinder("SM_Arch_Door_Window_Glass", col, 0.092, 0.012, segs=32, mats=M["glass_blue"], z0=0.0)
    transform(wg, door_fm @ Matrix.Translation((0.0, 1.52, LF)))
    rose = cylinder("SM_Arch_Door_Handle_Rose", col, 0.048, 0.02, segs=24, mats=M["copper"], z0=0.0)
    transform(rose, door_fm @ Matrix.Translation((0.27, 1.02, LF)))
    lever = rounded_box("SM_Arch_Door_Handle_Lever", col, (0.17, 0.034, 0.034), bevel=0.014, mats=M["copper"])
    transform(lever, door_fm @ Matrix.Translation((0.195, 1.02, LF + 0.01)))
    knob = sphere("SM_Arch_Door_Handle_Knob", col, 0.03, segs=18, rings=10, mats=M["copper"])
    transform(knob, Matrix.Translation(door_fm @ Vector((0.105, 1.02, LF + 0.027))))
    keyp = rounded_box("SM_Arch_Door_Keyplate", col, (0.05, 0.11, 0.012), bevel=0.005, mats=M["copper"])
    transform(keyp, door_fm @ Matrix.Translation((0.27, 0.86, LF)))
    for k, z in enumerate((0.45, 1.25)):
        h = rounded_box(f"SM_Arch_Door_Hinge_{k + 1}", col, (0.09, 0.028, 0.05), bevel=0.008, mats=M["copper"])
        transform(h, door_fm @ Matrix.Translation((-0.365, z - 0.014, LF)))
    # sill and mat start a few mm below the floor top: nothing rests on a coincident face
    sill = rounded_box("SM_Arch_Door_Sill", col, (1.18, 0.28, 0.051), bevel=0.012, mats=M["teal"])
    transform(sill, door_fm @ Matrix.Translation((0.0, -0.006, 0.12)) @ LAY)
    mat = rounded_box("SM_Arch_Door_Mat", col, (0.80, 0.44, 0.023), bevel=0.008, mats=M["mat"])
    transform(mat, door_fm @ Matrix.Translation((0.0, -0.003, 0.50)) @ LAY)

    # ------------------------------------------------------------------ lanterns
    for i, az in enumerate(L.LANTERN_AZ):
        build_lantern(M, col, face_matrix(polar(L.R_IN, az, L.LANTERN_Z[i]), az), i + 1)

    # ------------------------------------------------------------------ thermometer
    build_thermometer(M, col, face_matrix(polar(L.R_IN, L.THERMO_AZ, 1.125), L.THERMO_AZ))

    # ------------------------------------------------------------------ barometer clock
    build_clock(M, col, L.CLOCK_XY)

    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    return {"root": root, "tall": tall, "para": para, "floor": floor}


def build_lantern(M, col, fm, idx, S=1.4):
    """Wall sconce: copper back plate + amber capsule in a 4-bar copper cage (S = scale).

    Heights are metres from the plate centre. The end caps bite a few mm into the plate and the
    cage bars / glass end inside the caps, so no two parts meet on a coincident face.
    """
    n = f"SM_Arch_Lantern_{idx}"
    hp = 0.085 * S                                   # plate half-height
    plate = rounded_box(n + "_Plate", col, (0.10 * S, 0.17 * S, 0.022 * S), bevel=0.008 * S, mats=M["copper"])
    transform(plate, fm @ Matrix.Translation((0.0, 0.0, -0.003)))       # back face sunk into the plaster
    base = fm @ Matrix.Translation((0.0, 0.0, 0.075 * S)) @ LAY
    glow = cylinder(n + "_Glass", col, 0.058 * S, 2.0 * hp, segs=24, mats=M["emit_lantern"], z0=-hp + 0.002)
    transform(glow, base)
    for name, r, za, zb, r_top in (("Cap_Bottom", 0.072, -hp - 0.032, -hp + 0.007, None),
                                   ("Cap_Top", 0.08, hp - 0.003, hp + 0.039, None),
                                   ("Cap_Dome", 0.06, hp + 0.039, hp + 0.081, 0.022)):
        c = cylinder(f"{n}_{name}", col, r * S, zb - za, segs=24, mats=M["copper"],
                     r_top=r_top * S if r_top else None, z0=za)
        transform(c, base)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        bar = cylinder(f"{n}_Bar_{k + 1}", col, 0.007 * S, 2.0 * hp + 0.008, segs=8, mats=M["copper"],
                       z0=-hp - 0.003)
        transform(bar, base @ Matrix.Translation((0.062 * S * math.cos(a), 0.062 * S * math.sin(a), 0.0)))


def build_thermometer(M, col, fm):
    def plate(name, w, h, r, front, thick, mat):
        v, f = extrude_data(rounded_rect_pts(w, h, r, n=6), thick, axis="Z", d0=front - thick)
        ob = new_obj(name, v, f, col, mats=mat, smooth=True, sharp_angle=40.0)
        transform(ob, fm)
        return ob
    plate("SM_Arch_Thermo_Plaque", 0.47, 1.97, 0.20, 0.032, 0.117, M["terracotta"])
    plate("SM_Arch_Thermo_Frame", 0.25, 1.22, 0.12, 0.052, 0.030, M["teal"])
    FF = 0.070
    plate("SM_Arch_Thermo_Face", 0.205, 1.15, 0.10, FF, 0.030, M["thermo_face"])
    for k in range(15):
        z = -0.42 + 0.06 * k
        t = box(f"SM_Arch_Thermo_Tick_{k + 1:02d}", col, (0.055 if k % 5 == 0 else 0.035, 0.007, 0.006),
                mats=M["blue"], z0=0.0)
        transform(t, fm @ Matrix.Translation((0.045, z, FF - 0.002)))
    colm = rounded_box("SM_Arch_Thermo_Column", col, (0.028, 0.014, 0.64), bevel=0.005, mats=M["red"])
    transform(colm, fm @ Matrix.Translation((-0.025, -0.34, FF - 0.004)) @ LAY)
    bulb = sphere("SM_Arch_Thermo_Bulb", col, 0.044, segs=20, rings=10, mats=M["red"])
    transform(bulb, Matrix.Translation(fm @ Vector((-0.025, -0.40, FF + 0.004))))


def build_clock(M, col, xy):
    x, y = xy
    at = Matrix.Translation((x, y, 0.0))
    step = cylinder("SM_Arch_Clock_Step", col, 0.37, 0.07, segs=48, mats=M["terracotta"], r_top=0.35)
    transform(step, at)
    prof = [(0.0, 0.07), (0.26, 0.07), (0.26, 0.13), (0.21, 0.17), (0.155, 0.30), (0.16, 0.50),
            (0.205, 0.62), (0.205, 0.66), (0.0, 0.66)]
    ped = lathe("SM_Arch_Clock_Pedestal", prof, col, mats=M["cream"], segs=48)
    transform(ped, at)
    tr = torus("SM_Arch_Clock_Collar", col, 0.19, 0.03, segs=48, rsegs=10, mats=M["teal"], z=0.675)
    transform(tr, at)
    # head: short cylinder whose local +Z (face normal) points at the hero camera
    d = Vector((L.CAM_POS[0] - x, L.CAM_POS[1] - y, 0.0)).normalized()
    fm = Matrix.Translation((x, y, 1.0)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    head_prof = [(0.0, -0.06), (0.235, -0.06), (0.262, -0.03), (0.262, 0.03), (0.245, 0.058),
                 (0.216, 0.058), (0.216, 0.046), (0.0, 0.046)]
    head = lathe("SM_Arch_Clock_Head", head_prof, col, mats=M["teal"], segs=64)
    transform(head, fm)
    face_disc = cylinder("SM_Arch_Clock_Face", col, 0.22, 0.012, segs=64, mats=M["thermo_face"], z0=0.040)
    transform(face_disc, fm)
    for k in range(12):
        a = math.radians(30 * k)
        t = box(f"SM_Arch_Clock_Tick_{k + 1:02d}", col, (0.022, 0.05 if k % 3 == 0 else 0.03, 0.006),
                mats=M["black"], z0=0.0)
        transform(t, fm @ Matrix.Translation((0.165 * math.cos(a), 0.165 * math.sin(a), 0.050))
                  @ Matrix.Rotation(a - math.pi / 2, 4, "Z"))
    needle = rounded_box("SM_Arch_Clock_Needle", col, (0.022, 0.19, 0.008), bevel=0.003, mats=M["black"])
    transform(needle, fm @ Matrix.Translation((0.0, 0.0, 0.057)) @ Matrix.Rotation(math.radians(235.0), 4, "Z")
              @ Matrix.Translation((0.0, -0.085, 0.0)))
    pin = cylinder("SM_Arch_Clock_Pin", col, 0.022, 0.016, segs=16, mats=M["copper"], z0=0.050)
    transform(pin, fm)
