# -*- coding: utf-8 -*-
"""Shared geometry / scene helpers for the storm weather station build (Blender 5.2).

Conventions: 1 unit = 1 m, Z up, ring centre at the origin, +Y = back (away from the hero camera).
Azimuths are measured from +Y towards +X (0 = back, 90 = right, -90 = left, 180 = front).
All geometry is baked into mesh data (object scale stays 1) unless it is an intentional instance.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

TAU = 2.0 * math.pi


# ----------------------------------------------------------------------------- scene / collections
def reset_scene():
    """Wipe the factory scene down to an empty file."""
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights,
                   bpy.data.cameras, bpy.data.node_groups, bpy.data.worlds, bpy.data.images,
                   bpy.data.textures, bpy.data.actions):
        for b in list(blocks):
            if b.name in ("Render Result", "Viewer Node"):
                continue
            try:
                blocks.remove(b)
            except Exception:
                pass
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"
    return sc


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
    p = bpy.context.scene.collection if parent is None else coll(parent)
    if c.name not in p.children and c is not p:
        p.children.link(c)
    return c


# ------------------------------------------------------------------------------------------ meshes
def signed_volume(verts, faces):
    v = 0.0
    for f in faces:
        a = Vector(verts[f[0]])
        for i in range(1, len(f) - 1):
            v += a.dot(Vector(verts[f[i]]).cross(Vector(verts[f[i + 1]]))) / 6.0
    return v


def new_obj(name, verts, faces, col, mats=None, face_mats=None, smooth=False,
            sharp_angle=None, fix_orientation=True, parent=None, uvs=None):
    """Create a mesh object from pydata (closed meshes get outward-facing normals)."""
    if fix_orientation and signed_volume(verts, faces) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate(verbose=False)
    me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        flat = []
        for poly in me.polygons:
            for li in poly.loop_indices:
                flat.extend(uvs[me.loops[li].vertex_index])
        lay.data.foreach_set("uv", flat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if mats:
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
            me.materials.append(m)
    if face_mats is not None:
        me.polygons.foreach_set("material_index", list(face_mats))
    if smooth:
        shade_smooth(ob, sharp_angle if sharp_angle is not None else 35.0)
    if parent is not None:
        ob.parent = parent
    return ob


def shade_smooth(ob, angle_deg=35.0):
    """Smooth faces with sharp edges above `angle_deg` (replaces old auto-smooth)."""
    me = ob.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(angle_deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()
    me.update()


def shade_flat(ob):
    ob.data.polygons.foreach_set("use_smooth", [False] * len(ob.data.polygons))
    ob.data.update()


def transform(ob, mat):
    """Bake a 4x4 matrix into the mesh data (object transform stays identity)."""
    ob.data.transform(mat)
    ob.data.update()


def rot_z(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def rot_y(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def place(ob, x, y, z=0.0, yaw=0.0):
    transform(ob, Matrix.Translation((x, y, z)) @ rot_z(yaw))


def join(objs, name, col=None):
    """Merge mesh objects (world space) into one new object; sources are removed."""
    bm = bmesh.new()
    mats = []
    for ob in objs:
        me = ob.data
        remap = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(ob.matrix_world)
        for f in tmp.faces:
            f.material_index = remap[f.material_index] if remap else 0
        me2 = bpy.data.meshes.new("_tmp")
        tmp.to_mesh(me2)
        tmp.free()
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob_new = bpy.data.objects.new(name, me)
    (col or objs[0].users_collection[0]).objects.link(ob_new)
    for m in mats:
        me.materials.append(m)
    for ob in objs:
        d = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if d.users == 0:
            bpy.data.meshes.remove(d)
    return ob_new


# ------------------------------------------------------------------------------- revolve / sweep
def revolve_data(profile, segs=48, az0=0.0, az1=360.0, caps=False, loop=False):
    """Revolve a (r, z) profile around Z between two azimuths (degrees).

    loop: profile is a closed loop (torus-like, no caps).
    caps: fan caps at both ends of a partial arc.
    Returns (verts, faces, quad_edge_index, uvs): quad_edge_index lists the profile edge j for
    every swept quad; uvs are per-vertex (arc length at uv_radius, z).
    """
    r_mean = sum(p[0] for p in profile) / len(profile)
    full = abs((az1 - az0) - 360.0) < 1e-6
    nseg = segs if full else max(2, int(round(segs * abs(az1 - az0) / 360.0)))
    n = len(profile)
    verts, faces, qidx, uvs = [], [], [], []
    steps = nseg if full else nseg + 1
    for k in range(steps):
        a_deg = az0 + (az1 - az0) * k / nseg
        a = math.radians(a_deg)
        s, c = math.sin(a), math.cos(a)
        for (r, z) in profile:
            verts.append((r * s, r * c, z))
            uvs.append((math.radians(a_deg) * r_mean, z))
    m = n if loop else n - 1
    for k in range(nseg):
        k2 = (k + 1) % steps if full else k + 1
        for j in range(m):
            j2 = (j + 1) % n
            a, b = k * n + j, k * n + j2
            c_, d = k2 * n + j2, k2 * n + j
            r0, r1 = profile[j][0], profile[j2][0]
            if r0 < 1e-9 and r1 < 1e-9:
                continue
            if r0 < 1e-9:
                faces.append((a, b, c_))      # (axis, rim, next rim): the bottom cap
            elif r1 < 1e-9:
                faces.append((a, b, d))
            else:
                faces.append((a, b, c_, d))
            qidx.append(j)

    def fan(k):
        base = k * n
        cx = sum(verts[base + j][0] for j in range(n)) / n
        cy = sum(verts[base + j][1] for j in range(n)) / n
        cz = sum(verts[base + j][2] for j in range(n)) / n
        cu = sum(uvs[base + j][0] for j in range(n)) / n
        cv = sum(uvs[base + j][1] for j in range(n)) / n
        ci = len(verts)
        verts.append((cx, cy, cz))
        uvs.append((cu, cv))
        # wound against the swept quads (the sweep direction x the CCW profile is outward)
        return [(base + (j + 1) % n, base + j, ci) for j in range(n)]

    if caps and not full:
        faces += fan(0)
        faces += [tuple(reversed(f)) for f in fan(steps - 1)]
    return verts, faces, qidx, uvs


def lathe(name, profile, col, mats=None, segs=48, smooth=True, sharp_angle=35.0, uv=False, **kw):
    v, f, _, uvs = revolve_data(profile, segs=segs, **kw)
    return new_obj(name, v, f, col, mats=mats, smooth=smooth, sharp_angle=sharp_angle,
                   uvs=uvs if uv else None)


def arc_sweep(name, profile, az0, az1, col, mats=None, edge_rule=None, cap_mat=0, segs=96,
              smooth=True, sharp_angle=35.0, caps=True, uv=True):
    """Sweep a closed (r, z) polygon along an arc. edge_rule(p0, p1) -> material index."""
    full = abs((az1 - az0) - 360.0) < 1e-6
    v, f, qidx, uvs = revolve_data(profile, segs=segs, az0=az0, az1=az1, caps=caps, loop=True)
    n = len(profile)
    face_mats = None
    if edge_rule:
        em = [edge_rule(profile[j], profile[(j + 1) % n]) for j in range(n)]
        face_mats = [em[j] for j in qidx]
        if caps and not full:
            face_mats += [cap_mat] * (2 * n)
    return new_obj(name, v, f, col, mats=mats, face_mats=face_mats, smooth=smooth,
                   sharp_angle=sharp_angle, uvs=uvs if uv else None)


# ------------------------------------------------------------------------------------ primitives
def rounded_box_data(sx, sy, sz, bevel=0.02, segments=3, taper_x=0.0, taper_y=0.0, shear_y=0.0):
    """Box centred on XY with its base at z=0. taper_*: fractional shrink at the top."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z = (v.co.z + 0.5) * sz
        t = v.co.z / sz
        v.co.x *= 1.0 - taper_x * t
        v.co.y *= 1.0 - taper_y * t
        v.co.y += shear_y * t
    b = min(bevel, 0.49 * min(sx, sy, sz))
    if b > 1e-6:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=b, segments=segments,
                        affect="EDGES", profile=0.5, clamp_overlap=True)
    verts = [v.co.copy() for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return verts, faces


def rounded_box(name, col, size, bevel=0.02, segments=3, mats=None, smooth=True, **kw):
    v, f = rounded_box_data(*size, bevel=bevel, segments=segments, **kw)
    return new_obj(name, v, f, col, mats=mats, smooth=smooth, sharp_angle=40.0)


def box_data(sx, sy, sz, z0=0.0):
    x, y = sx / 2, sy / 2
    verts = [(-x, -y, z0), (x, -y, z0), (x, y, z0), (-x, y, z0),
             (-x, -y, z0 + sz), (x, -y, z0 + sz), (x, y, z0 + sz), (-x, y, z0 + sz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return verts, faces


def box(name, col, size, mats=None, z0=0.0):
    """Axis-aligned box of `size` (sx, sy, sz); base centre at (0,0,z0)."""
    v, f = box_data(*size, z0=z0)
    return new_obj(name, v, f, col, mats=mats)


def cylinder_data(r, h, segs=32, r_top=None, z0=0.0):
    rt = r if r_top is None else r_top
    return revolve_data([(0.0, z0), (r, z0), (rt, z0 + h), (0.0, z0 + h)], segs=segs)[:2]


def cylinder(name, col, r, h, segs=32, mats=None, r_top=None, z0=0.0, smooth=True, **kw):
    v, f = cylinder_data(r, h, segs=segs, r_top=r_top, z0=z0)
    return new_obj(name, v, f, col, mats=mats, smooth=smooth, sharp_angle=35.0, **kw)


def ring_data(r_in, r_out, h, segs=48, z0=0.0):
    """Closed annular solid (tube with rectangular section)."""
    prof = [(r_in, z0), (r_out, z0), (r_out, z0 + h), (r_in, z0 + h)]
    return revolve_data(prof, segs=segs, loop=True)[:2]


def ring(name, col, r_in, r_out, h, segs=48, mats=None, z0=0.0, smooth=True, **kw):
    v, f = ring_data(r_in, r_out, h, segs, z0)
    return new_obj(name, v, f, col, mats=mats, smooth=smooth, sharp_angle=35.0, **kw)


def sphere_data(r, segs=24, rings=12):
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    return revolve_data(prof, segs=segs)[:2]


def sphere(name, col, r, segs=24, rings=12, mats=None, **kw):
    v, f = sphere_data(r, segs, rings)
    return new_obj(name, v, f, col, mats=mats, smooth=True, **kw)


def torus_data(R, r, segs=48, rsegs=12, arc=360.0, z=0.0):
    prof = [(R + r * math.cos(TAU * i / rsegs), z + r * math.sin(TAU * i / rsegs)) for i in range(rsegs)]
    return revolve_data(prof, segs=segs, az1=arc, caps=arc < 360.0, loop=True)[:2]


def torus(name, col, R, r, segs=48, rsegs=12, mats=None, arc=360.0, z=0.0):
    v, f = torus_data(R, r, segs, rsegs, arc, z)
    return new_obj(name, v, f, col, mats=mats, smooth=True)


def extrude_data(pts2d, depth, axis="Y", d0=0.0):
    """Prism from a 2D polygon (counter-clockwise in its plane), spanning d0..d0+depth.

    pts2d are (u, v): axis Y -> (x, z); axis Z -> (x, y); axis X -> (y, z).
    """
    def to3d(u, v, d):
        if axis == "Y":
            return (u, d, v)
        if axis == "Z":
            return (u, v, d)
        return (d, u, v)
    n = len(pts2d)
    verts = [to3d(u, v, d0) for (u, v) in pts2d] + [to3d(u, v, d0 + depth) for (u, v) in pts2d]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
    return verts, faces


def arch_pts(hw, z_spring, n=24):
    """Round-arched outline: straight jambs up to z_spring, semicircle on top, base at z=0."""
    pts = [(-hw, 0.0), (-hw, z_spring)]
    pts += [(hw * math.cos(a), z_spring + hw * math.sin(a)) for a in [math.pi - math.pi * i / n for i in range(1, n)]]
    pts += [(hw, z_spring), (hw, 0.0)]
    return pts


def arch_band_pts(r_out, band, z_spring, n=24):
    """Closed polygon of an arch frame band (outer arch minus inner arch); base at z=0."""
    r_in = r_out - band
    pts = [(-r_out, 0.0), (-r_out, z_spring)]
    pts += [(r_out * math.cos(a), z_spring + r_out * math.sin(a)) for a in [math.pi - math.pi * i / n for i in range(1, n)]]
    pts += [(r_out, z_spring), (r_out, 0.0), (r_in, 0.0), (r_in, z_spring)]
    pts += [(r_in * math.cos(a), z_spring + r_in * math.sin(a)) for a in [math.pi * i / n for i in range(1, n)]]
    pts += [(-r_in, z_spring), (-r_in, 0.0)]
    return pts


def rounded_rect_pts(w, h, r, n=6, cx=0.0, cy=0.0):
    """Rounded rectangle polygon centred at (cx, cy) in 2D."""
    pts = []
    cs = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
          (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for (ccx, ccy, a0) in cs:
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cx + ccx + r * math.cos(a), cy + ccy + r * math.sin(a)))
    return pts


def poly_tube_data(pts, r, segs=8, radii=None, max_miter=2.5, end_trim=0.0):
    """Mitered round tube along a polyline (closed, capped).

    end_trim: pull both end points in by this many metres along the path (a glow sleeve around a
    core tube must not share the core's end-cap plane).
    """
    P = [Vector(p) for p in pts]
    if len(P) < 2:
        return [], []
    T = []
    for i in range(len(P)):
        if i == 0:
            t = P[1] - P[0]
        elif i == len(P) - 1:
            t = P[-1] - P[-2]
        else:
            t = P[i + 1] - P[i - 1]
        if t.length < 1e-9:
            t = Vector((0, 0, 1))
        T.append(t.normalized())
    if end_trim > 0.0:
        P[0] = P[0] + T[0] * end_trim
        P[-1] = P[-1] - T[-1] * end_trim
    nrm = T[0].orthogonal().normalized()
    frames = []
    for i in range(len(P)):
        t = T[i]
        nrm = nrm - t * nrm.dot(t)
        if nrm.length < 1e-6:
            nrm = t.orthogonal()
        nrm.normalize()
        binrm = t.cross(nrm)
        scale = 1.0
        if 0 < i < len(P) - 1:
            t0 = (P[i] - P[i - 1]).normalized()
            scale = min(max_miter, 1.0 / math.sqrt(max(1e-3, (1.0 + t0.dot(t)) / 2.0)))
        frames.append((nrm, binrm, scale))
    verts, faces = [], []
    for i, (a, b, s) in enumerate(frames):
        rr = r * (radii[i] if radii else 1.0)
        for k in range(segs):
            ang = TAU * k / segs
            verts.append(P[i] + (a * math.cos(ang) + b * math.sin(ang)) * (rr * s))
    for i in range(len(P) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((i * segs + k, i * segs + k2, (i + 1) * segs + k2, (i + 1) * segs + k))
    c0 = len(verts)
    verts.append(P[0])
    for k in range(segs):
        faces.append((c0, (k + 1) % segs, k))
    c1 = len(verts)
    verts.append(P[-1])
    base = (len(P) - 1) * segs
    for k in range(segs):
        faces.append((c1, base + k, base + (k + 1) % segs))
    return [tuple(v) for v in verts], faces


def poly_tube(name, col, lines, r, mats=None, segs=8, radii=None, smooth=True, parent=None, end_trim=0.0):
    """One mesh containing a mitered tube per polyline."""
    V, F = [], []
    for li, pts in enumerate(lines):
        v, f = poly_tube_data(pts, r, segs=segs, radii=radii[li] if radii else None, end_trim=end_trim)
        if not v:
            continue
        off = len(V)
        V += v
        F += [tuple(i + off for i in face) for face in f]
    return new_obj(name, V, F, col, mats=mats, smooth=smooth, sharp_angle=60.0,
                   fix_orientation=False, parent=parent)


def tube(name, col, lines, radius, mats=None, segs=8, radii=None, smooth=True, resolution=8, parent=None):
    """Smooth round tubes along BEZIER (auto-handle) curves, converted to mesh.

    lines: list of point lists. radii: optional per-line per-point radius multipliers.
    """
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = max(0, segs // 4 - 1)
    cu.resolution_u = resolution
    cu.use_fill_caps = True
    for li, pts in enumerate(lines):
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            bp = sp.bezier_points[i]
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
            if radii:
                bp.radius = radii[li][i]
    tmp = bpy.data.objects.new(name + "_cu", cu)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if mats:
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
            me.materials.append(m)
    if smooth:
        shade_smooth(ob, 60.0)
    if parent is not None:
        ob.parent = parent
    return ob


def text_mesh(name, col, body, size, mats=None, extrude=0.004, align_x="CENTER", align_y="CENTER",
              bold=False, spacing=1.0):
    """Text converted to mesh. Lies in local XY (reads along +X, up = +Y), faces +Z.

    spacing: character spacing factor (bold widening makes tight capitals overlap).
    """
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align_x
    cu.align_y = align_y
    cu.resolution_u = 5
    cu.space_character = spacing
    if bold:
        cu.offset = size * 0.035
    tmp = bpy.data.objects.new(name + "_tx", cu)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cu)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if mats:
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
            me.materials.append(m)
    return ob


# ------------------------------------------------------------------------------------- modifiers
def apply_modifiers(ob):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me_new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me_new
    me_new.name = old.name
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return ob


def boolean(ob, cutters, operation="DIFFERENCE", solver="EXACT"):
    for i, c in enumerate(cutters):
        md = ob.modifiers.new(f"Bool_{i}", "BOOLEAN")
        md.operation = operation
        md.object = c
        md.solver = solver
    apply_modifiers(ob)
    for c in cutters:
        d = c.data
        bpy.data.objects.remove(c, do_unlink=True)
        if d.users == 0:
            bpy.data.meshes.remove(d)
    return ob


def prune_material_slots(ob):
    """Drop material slots no polygon uses (boolean results tend to collect them).

    Clearing a mesh's slots resets every face to slot 0, so the indices are written back only
    after the kept materials are in place.
    """
    me = ob.data
    if not me.materials or not me.polygons:
        return
    idx = [0] * len(me.polygons)
    me.polygons.foreach_get("material_index", idx)
    used = set(idx)
    if len(used) == len(me.materials):
        return
    keep = [i for i in range(len(me.materials)) if i in used]
    remap = {old: new for new, old in enumerate(keep)}
    mats = [me.materials[i] for i in keep]
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", [remap[i] for i in idx])
    me.update()


def bevel_mod(ob, width=0.01, segments=2, angle=30.0, harden=False):
    md = ob.modifiers.new("Bevel", "BEVEL")
    md.width = width
    md.segments = segments
    md.limit_method = "ANGLE"
    md.angle_limit = math.radians(angle)
    md.use_clamp_overlap = True
    md.harden_normals = harden
    return md


def displace_noise(ob, scale=1.0, strength=0.1, seed=0.0, octaves=3):
    """Randomise vertices along their normals with fractal noise (rock-like)."""
    me = ob.data
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for v in me.vertices:
        p = v.co.copy()
        nv = noise.fractal(p * scale + off, 0.55, 2.0, octaves, noise_basis=noise.PERLIN_ORIGINAL)
        v.co = p + v.normal * (nv * strength)
    me.update()


# ---------------------------------------------------------------------------------- instancing
def instance(src, name, col, matrix, parent=None):
    """Linked-data instance of a mesh object (shares mesh data)."""
    ob = bpy.data.objects.new(name, src.data)
    col.objects.link(ob)
    ob.matrix_world = matrix
    if parent is not None:
        ob.parent = parent
    return ob


def copy_placed(src, name, col, matrix):
    """Copy with the matrix baked into the mesh (unique data, identity transform)."""
    me = src.data.copy()
    me.name = name
    me.transform(matrix)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def empty(name, col, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.3
    e.location = loc
    col.objects.link(e)
    return e


def az_dir(az_deg):
    a = math.radians(az_deg)
    return Vector((math.sin(a), math.cos(a), 0.0))


def polar(r, az_deg, z=0.0):
    a = math.radians(az_deg)
    return Vector((r * math.sin(a), r * math.cos(a), z))


def face_matrix(origin, az_deg, tilt_deg=0.0):
    """Local frame for an object mounted on a wall at `az_deg` (inner face, facing the ring centre).

    Local axes: X = tangential (to the right when looking at the wall from inside),
    Y = up, Z = out of the wall towards the centre. The wall inward normal is -az_dir(az).
    """
    a = math.radians(az_deg)
    tang = Vector((math.cos(a), -math.sin(a), 0.0))      # +az direction
    inward = Vector((-math.sin(a), -math.cos(a), 0.0))    # towards the ring centre
    m = Matrix(((tang.x, 0.0, inward.x, origin[0]),
                (tang.y, 0.0, inward.y, origin[1]),
                (0.0, 1.0, 0.0, origin[2]),
                (0.0, 0.0, 0.0, 1.0)))
    if tilt_deg:
        m = m @ rot_x(tilt_deg)
    return m


def rng(seed):
    return random.Random(seed)


# --------------------------------------------------------------------------------------------- UVs
def box_project_uv(ob, scale=1.0):
    """Cheap per-face planar projection (dominant normal axis) for meshes without UVs."""
    me = ob.data
    if me.uv_layers:
        return
    lay = me.uv_layers.new(name="UVMap")
    co = [0.0] * (len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    flat = []
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        a, b = [(1, 2), (0, 2), (0, 1)][ax]
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            flat.extend((co[vi * 3 + a] * scale, co[vi * 3 + b] * scale))
    lay.data.foreach_set("uv", flat)


def weld_coincident(ob, dist=1e-6):
    """Merge vertices that sit on the same spot (the ring of axis vertices every lathe profile
    point creates, the three shells of a converted text) and drop whatever collapses by it. Leaves
    shading flags, material indices and the surface itself untouched. Returns True when the mesh
    changed. Glyph outlines that touch themselves (apex of "4", the terminals of "s") become
    shared "pinch" edges, which the plugin QA reports as inconsistent winding."""
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    before = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=dist)
    if len(bm.verts) == before:
        bm.free()
        return False
    bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=bm.edges[:])
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()
    return True


def smart_unwrap(ob, margin=0.02):
    """Replace the UV layout by a non-overlapping Smart UV Project (no material here uses UVs:
    the layout only has to be valid for the QA and for anyone who bakes or paints later).
    Falls back to the box projection when the operator is unavailable."""
    me = ob.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    try:
        for other in bpy.context.selected_objects:
            other.select_set(False)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=margin, correct_aspect=True,
                                 scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)
    except (RuntimeError, AttributeError):
        if ob.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        ob.select_set(False)
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        box_project_uv(ob)
        return False
    return True


def rounded_profile(r0, r1, z0, z1, rad, n=5):
    """Closed (r, z) polygon: rectangle with rounded corners (for lathe / sweep)."""
    rad = min(rad, 0.49 * (r1 - r0), 0.49 * (z1 - z0))
    pts = []
    for (cr, cz, a0) in ((r1 - rad, z0 + rad, -90), (r1 - rad, z1 - rad, 0),
                         (r0 + rad, z1 - rad, 90), (r0 + rad, z0 + rad, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cr + rad * math.cos(a), cz + rad * math.sin(a)))
    return pts


def semi_ellipse_profile(r_mid, half_w, z_base, rise, n=16):
    """Closed (r, z) polygon: semi-ellipse bump on a flat base (coping / cap)."""
    pts = [(r_mid + half_w * math.cos(math.pi * i / n), z_base + rise * math.sin(math.pi * i / n))
           for i in range(n + 1)]
    return pts
