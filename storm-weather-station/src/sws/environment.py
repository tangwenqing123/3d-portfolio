# -*- coding: utf-8 -*-
"""Environment: the rock summit the station stands on, the boulders around its foot, the dark
horns that flank it and the low peaks seen through the portholes.

All hero-camera rays point 18-29 degrees downwards, so the "sky" of the reference is a cloud
sea far BELOW the station. Everything is one faceted height-field in polar rings:
    z = max(crag(r), cone_i(x, y)) + noise
Each cone is a rock horn (sharp, linear falloff); the max() gives natural ridge creases.
Distant lightning and the storm clouds are painted into the gnomonic sky textures (skytex.py).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from . import layout as L
from .common import coll, empty, new_obj, revolve_data, rng, rot_z, shade_flat, transform

# radial base profile of the summit: (radius, z)
CRAG = [(5.40, -0.60), (6.0, -0.85), (6.8, -1.6), (7.8, -2.8), (9.0, -4.4), (10.5, -6.3), (12.5, -8.8),
        (15.0, -12.2), (18.5, -16.8), (23.0, -22.5), (29.0, -29.5), (36.0, -37.0), (45.0, -45.0),
        (56.0, -53.0), (70.0, -61.0), (86.0, -69.0)]

# rock horns: (x, y, summit z, base radius, base z) -> z = top - (top - base_z) * d / base_r
CONES = [
    # left: dark horns hugging the wall's left end and rising behind the accumulator
    (-6.0, 2.2, 2.2, 2.0, -1.5), (-6.3, 4.6, 2.2, 2.6, -2.5), (-5.85, 7.0, 1.35, 2.2, -3.5),
    (-6.0, 12.0, 0.45, 3.6, -6.5), (-5.6, 13.5, -2.2, 4.2, -9.0), (-4.6, 17.5, -3.8, 5.0, -12.0),
    (-3.5, 25.0, -7.0, 7.0, -19.0),
    # right: three horns above the right wall (their feet stay clear of porthole C's sight line);
    # the first tops out at the hero frame's right edge, like the reference's rightmost peak
    (7.0, 9.0, 0.9, 2.4, -4.5), (5.0, 11.2, 0.0, 2.4, -5.5), (6.2, 20.5, -2.8, 2.6, -12.0),
    (7.0, 60.0, -14.9, 5.0, -30.0),
    (6.8, 14.5, -1.8, 3.4, -8.5), (5.0, 25.0, -5.0, 5.0, -16.0), (2.6, 42.0, -12.5, 10.0, -24.0),
    # low peaks framed by porthole A / B / C: the sight lines run almost straight along +Y and
    # drop 0.37 m per metre, so each peak tops out just under the centre of its window
    (-4.27, 17.5, -3.45, 2.0, -9.0), (-4.76, 23.5, -5.15, 2.8, -14.0), (-5.20, 29.0, -6.6, 3.2, -17.0),
    (-2.90, 21.0, -7.0, 1.5, -13.0), (-6.80, 22.0, -6.4, 1.8, -14.0),
    (-2.10, 18.0, -3.45, 1.8, -9.0), (-2.40, 23.8, -5.15, 2.6, -14.0), (-2.62, 29.0, -6.6, 3.0, -17.0),
    (-0.90, 22.0, -6.6, 1.4, -13.0), (-4.00, 25.0, -6.9, 1.6, -14.0),
    (3.36, 18.5, -3.55, 2.0, -9.0), (3.71, 24.0, -5.35, 2.6, -14.0), (4.05, 29.5, -6.8, 3.2, -17.0),
    (5.40, 22.0, -6.6, 1.5, -13.0), (1.90, 24.0, -6.8, 1.6, -14.0),
    (0.5, 30.0, -7.3, 4.0, -18.0), (-9.0, 31.0, -9.5, 5.0, -19.0), (8.5, 33.0, -10.0, 5.0, -19.0),
]
# from this index on the cones are the low peaks framed by the portholes (dark silhouettes in the
# reference); the horns that flank the wall keep the full painted light
FAR_CONE_FROM = 14


def _crag_z(r):
    for (r0, z0), (r1, z1) in zip(CRAG, CRAG[1:]):
        if r <= r1:
            return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return CRAG[-1][1] - 1.2 * (r - CRAG[-1][0])


def _cone_z(x, y):
    """(height, cone index) of the rock horns; one shared noise field warps their distance so ridges
    and spurs run through them instead of reading as clean cones."""
    best, bi = -1e9, 0
    ridge = 1.0 + 0.16 * noise.fractal(Vector((x * 0.45, y * 0.45, 2.0)), 0.6, 2.1, 3,
                                        noise_basis="PERLIN_ORIGINAL")
    for i, (cx, cy, top, br, bz) in enumerate(CONES):
        z = top - (top - bz) * math.hypot(x - cx, y - cy) * ridge / br
        if z > best:
            best, bi = z, i
    return best, bi


def terrain_h(x, y):
    """(height, cone dominance, far flag) of the summit at world (x, y)."""
    r = math.hypot(x, y)
    zc = _crag_z(r)
    zm, ci = _cone_z(x, y)
    amp = (0.03 + 0.011 * max(r - 6.0, 0.0)) * (1.9 if zm > zc else 1.0)
    n = noise.fractal(Vector((x, y, 0.37)), 0.55, 2.1, 4, noise_basis="PERLIN_ORIGINAL") * amp
    n += noise.noise(Vector((x * 0.3, y * 0.3, 5.0)), noise_basis="PERLIN_ORIGINAL") * min(0.35, 0.05 * (r - 5.4))
    return max(zc, zm) + n, zm - zc, 1.0 if ci >= FAR_CONE_FROM else 0.0


def _boulder_variants(col, M):
    variants = []
    for vi in range(10):
        r_ = rng(900 + vi)
        prof = [(0.0, -0.5)]
        m = 7
        for i in range(1, m):
            t = i / m
            prof.append((math.sin(math.pi * t) ** 0.7 * (0.9 + 0.2 * r_.random()), -0.5 * math.cos(math.pi * t)))
        prof.append((0.0, 0.5))
        v, f = revolve_data(prof, segs=9)[:2]
        vv = []
        for p in v:
            q = Vector(p)
            q += q.normalized() * noise.fractal(q * 1.7 + Vector((vi * 5.3, 0, 0)), 0.6, 2.0, 3,
                                                noise_basis="PERLIN_ORIGINAL") * 0.24
            q.x *= 0.8 + 0.5 * r_.random()
            q.y *= 0.8 + 0.5 * r_.random()
            q.z *= 0.55 + 0.4 * r_.random()
            vv.append((q.x, q.y, q.z))
        ob = new_obj(f"SM_Env_Boulder_{vi + 1:03d}", vv, f, col, mats=M["rock"])
        shade_flat(ob)
        variants.append(ob)
    return variants


def _in_tri(p, a, b, c, n):
    for u, v in ((a, b), (b, c), (c, a)):
        if (v - u).cross(p - u).dot(n) < -1e-9:
            return False
    return True


def _coplanar_hits(ca, cb, eps=0.001):
    """True when a sample point of any triangle in `ca` lies within eps of a parallel, same-facing
    triangle of `cb` and inside it (one direction of the QA's z-fighting rule)."""
    ci, ti, ni, bi = ca[:4]
    cj, tj, nj, bj = cb[:4]
    for k, t in enumerate(ti):
        if ni[k].length < 0.5:
            continue
        a, b, c = ci[t[0]], ci[t[1]], ci[t[2]]
        cen = (a + b + c) / 3.0
        for p in (cen, cen.lerp(a, 0.6), cen.lerp(b, 0.6), cen.lerp(c, 0.6)):
            for _, _, m, _ in bj.find_nearest_range(p, eps):
                if m is None or abs(ni[k].dot(nj[m])) < 0.999:
                    continue
                q = p - nj[m] * nj[m].dot(p - cj[tj[m][0]])
                if _in_tri(q, cj[tj[m][0]], cj[tj[m][1]], cj[tj[m][2]], nj[m]):
                    return True
    return False


def _coplanar_pairs(objs, cache, eps=0.001):
    """Pairs of objects that share a same-facing plane with overlapping area (the plugin QA's
    z-fighting rule, both directions). `cache` holds (verts, tris, normals, bvh, lo, hi) per object,
    rebuilt when absent."""
    from mathutils.bvhtree import BVHTree
    for ob in objs:
        if ob.name in cache:
            continue
        # triangulated exactly like the QA (bmesh BEAUTY), so both see the same sample points
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        co = [v.co.copy() for v in bm.verts]
        tris = [tuple(v.index for v in f.verts) for f in bm.faces]
        nrm = [f.normal.copy() for f in bm.faces]
        bm.free()
        lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
        hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        cache[ob.name] = (co, tris, nrm, BVHTree.FromPolygons(co, tris, epsilon=0.0), lo, hi)
    out = []
    for i in range(len(objs)):
        ci = cache[objs[i].name]
        for j in range(i + 1, len(objs)):
            cj = cache[objs[j].name]
            # bounding boxes only: facets may coincide without the two rocks actually crossing
            if (ci[4].x > cj[5].x + eps or cj[4].x > ci[5].x + eps or ci[4].y > cj[5].y + eps
                    or cj[4].y > ci[5].y + eps or ci[4].z > cj[5].z + eps or cj[4].z > ci[5].z + eps):
                continue
            if _coplanar_hits(ci, cj, eps) or _coplanar_hits(cj, ci, eps):
                out.append((i, j))
    return out


def build_environment(M):
    col = coll("COL_Environment", "COL_StormStation")
    root = empty("GRP_Environment", col)

    # ------------------------------------------------------------------ summit height-field (polar rings)
    radii = [5.40]
    r = 5.40
    while r < 86.0:
        r += 0.22 if r < 8.0 else 0.32 if r < 12.0 else 0.55 if r < 18.0 else 1.0 if r < 26.0 else 1.8 if r < 40.0 else 3.5
        radii.append(r)
    segs = 288
    r_ = rng(31337)
    verts, dom, farv, rings = [], [], [], []
    for ri, rad in enumerate(radii):
        dr = (radii[ri + 1] - rad) if ri + 1 < len(radii) else 3.5
        ring = []
        for k in range(segs):
            a = math.radians(360.0 * k / segs)
            if ri > 0:
                a += r_.uniform(-0.38, 0.38) * 2.0 * math.pi / segs
            rr = rad if ri == 0 else rad + r_.uniform(-0.38, 0.38) * dr
            x, y = rr * math.sin(a), rr * math.cos(a)
            z, d, fv = terrain_h(x, y)
            ring.append(len(verts))
            verts.append((x, y, z))
            dom.append(d)
            farv.append(fv)
        rings.append(ring)
    faces, fmat = [], []
    for ri in range(len(rings) - 1):
        a_ring, b_ring = rings[ri], rings[ri + 1]
        for k in range(segs):
            k2 = (k + 1) % segs
            a, b, c, d = a_ring[k], a_ring[k2], b_ring[k2], b_ring[k]
            tris = [(a, b, d), (b, c, d)] if (ri + k) % 2 else [(a, b, c), (a, c, d)]
            for tri in tris:
                faces.append(tri)
                mountain = min(dom[i] for i in tri) > 0.35 and min(math.hypot(*verts[i][:2]) for i in tri) > 6.3
                fmat.append((2 if min(farv[i] for i in tri) > 0.5 else 1) if mountain else 0)
    # skirt: the island drops away into the cloud sea
    for rad, z in ((92.0, -95.0), (104.0, -190.0)):
        ring = []
        for k in range(segs):
            a = math.radians(360.0 * k / segs)
            ring.append(len(verts))
            verts.append((rad * math.sin(a), rad * math.cos(a), z))
            dom.append(0.0)
            farv.append(0.0)
        a_ring, b_ring = rings[-1], ring
        for k in range(segs):
            faces.append((a_ring[k], a_ring[(k + 1) % segs], b_ring[(k + 1) % segs], b_ring[k]))
            fmat.append(0)
        rings.append(ring)
    terrain = new_obj("SM_Env_Summit", verts, faces, col, mats=[M["rock"], M["mountain"], M["mountain_far"]],
                      face_mats=fmat, fix_orientation=False)
    shade_flat(terrain)
    terrain.data.update()

    # ------------------------------------------------------------------ boulders piled around the wall foot
    # Templates are never transformed themselves: every boulder is a baked copy placed by its own
    # matrix, and set down on the real triangulated surface (ray cast), sunk according to the slope.
    variants = _boulder_variants(col, M)
    r_ = rng(4242)
    bpy.context.view_layer.update()

    def surface(x, y):
        hit, loc, nrm, _ = terrain.ray_cast(Vector((x, y, 50.0)), Vector((0.0, 0.0, -1.0)), distance=200.0)
        if not hit:
            hit, loc, nrm, _ = terrain.ray_cast(Vector((x, y, -200.0)), Vector((0.0, 0.0, 1.0)), distance=300.0)
        return (loc.z, nrm.z) if hit else (_crag_z(math.hypot(x, y)), 1.0)

    def place(src, name, mat, x, y, z_bottom, target_col, parent=None):
        me = src.data.copy()
        me.name = name
        me.transform(mat)
        zmin = min(v.co.z for v in me.vertices)
        me.transform(Matrix.Translation((x, y, z_bottom - zmin)))
        ob = bpy.data.objects.new(name, me)
        target_col.objects.link(ob)
        ob.parent = parent
        return ob

    placements = []
    for k in range(74):                               # row 1: wedged against the wall foot
        s = r_.uniform(0.22, 0.55)
        placements.append((r_.uniform(0.0, 360.0), L.R_OUT + 0.10 + 0.80 * s, s))
    for k in range(58):                               # row 2
        s = r_.uniform(0.24, 0.66)
        placements.append((r_.uniform(0.0, 360.0), L.R_OUT + 0.62 + 0.95 * s + r_.uniform(0.0, 0.25), s))
    for k in range(64):                               # scattered further down the slope
        s = r_.uniform(0.3, 0.85)
        placements.append((r_.uniform(0.0, 360.0), r_.uniform(8.0, 13.0), s))
    for k in range(22):                               # big blocks at the two front corners (reference)
        s = r_.uniform(0.65, 1.15)
        az = r_.uniform(205.0, 250.0) if k % 2 else r_.uniform(112.0, 156.0)
        placements.append((az, r_.uniform(L.R_OUT + 0.12, L.R_OUT + 1.7), s))
    boulders = []
    for k, (az, rad, s) in enumerate(placements):
        x, y = rad * math.sin(math.radians(az)), rad * math.cos(math.radians(az))
        zs, nz = surface(x, y)
        slope = math.sqrt(max(0.0, 1.0 - nz * nz)) / max(nz, 0.2)
        mat = (rot_z(r_.uniform(0, 360))
               @ Matrix.Diagonal((s * r_.uniform(0.85, 1.2), s * r_.uniform(0.85, 1.2), s * r_.uniform(0.7, 1.0), 1.0)))
        tmp = variants[k % len(variants)].data.copy()
        tmp.transform(mat)
        h = max(v.co.z for v in tmp.vertices) - min(v.co.z for v in tmp.vertices)
        bpy.data.meshes.remove(tmp)
        embed = h * (0.22 + 0.30 * max(0.0, slope - 0.6))
        boulders.append(place(variants[k % len(variants)], f"SM_Env_Boulder_{k + 1:03d}", mat, x, y, zs - embed,
                              col, root))
    # piled rocks interpenetrate by design; tilt any whose facets happen to lie flat on a neighbour's
    cache = {}
    for _ in range(8):
        pairs = _coplanar_pairs([terrain] + boulders, cache)
        print("BOULDER_COPLANAR", len(pairs), [int(j) for _, j in pairs][:12], flush=True)
        if not pairs:
            break
        for i, j in pairs:
            me = boulders[j - 1].data
            c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
            axis = Vector((r_.uniform(-1.0, 1.0), r_.uniform(-1.0, 1.0), 0.0)).normalized()
            tilt = Matrix.Translation(c) @ Matrix.Rotation(math.radians(r_.uniform(3.0, 9.0)), 4, axis) \
                @ Matrix.Translation(-c)
            me.transform(tilt)
            me.update()
            cache.pop(boulders[j - 1].name, None)

    # ------------------------------------------------------------------ dark rubble inside the ring (left wall)
    # It rests on the courtyard floor, so it belongs to (and is checked with) the architecture.
    acol = coll("COL_Architecture", "COL_StormStation")
    aroot = bpy.data.objects.get("GRP_Station")
    for k, (az, s) in enumerate(((-80.0, 0.30), (-85.0, 0.42), (-91.0, 0.36), (-97.0, 0.46), (-103.0, 0.34),
                                 (-108.0, 0.40), (-112.0, 0.28), (-87.5, 0.22), (-100.0, 0.24))):
        rad = L.R_IN - 0.62 * s
        x, y = rad * math.sin(math.radians(az)), rad * math.cos(math.radians(az))
        src = variants[(k * 3 + 1) % len(variants)]
        ob = place(src, f"SM_Arch_Rubble_{k + 1:02d}", rot_z(k * 47.0) @ Matrix.Diagonal((s, s * 0.9, s * 0.8, 1.0)),
                   x, y, -0.08 * s, acol, aroot)
        ob.data.materials.clear()
        ob.data.materials.append(M["mountain"])
    for ob in variants:                               # templates are not part of the scene
        d = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if d.users == 0:
            bpy.data.meshes.remove(d)

    for ob in col.objects:
        if ob.parent is None and ob is not root:
            ob.parent = root
    return {"root": root, "terrain": terrain}
