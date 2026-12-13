# -*- coding: utf-8 -*-
"""Explain the plugin QA's z-fighting / floating verdicts for a few objects.

    src/run_on.sh work/full.blend src/tools/qa_pairs.py -- --objects A B [C ...]   # coplanar pairs
    src/run_on.sh work/full.blend src/tools/qa_pairs.py -- --near NAME [tol]      # nearest foreign tris
"""
import argparse
import importlib.util
import os
import sys
from collections import Counter

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

QA = os.path.normpath(os.path.join(
    os.path.expanduser("~"), ".zcode", "cli", "plugins", "cache", "blender-studio-local", "blender-studio",
    "1.0.0", "skills", "pipeline", "blender-asset-qa", "scripts", "qa_check.py"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--objects", nargs="*", default=[])
ap.add_argument("--near", nargs="*", default=[])
ap.add_argument("--eps", type=float, default=0.001)
a = ap.parse_args(argv)

spec = importlib.util.spec_from_file_location("qa_check", QA)
qa = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.path.dirname(QA))
spec.loader.exec_module(qa)


def tris_of(names):
    verts, tris, meta = [], [], []
    for name in names:
        ob = bpy.data.objects[name]
        bm = qa._mesh_world(ob, True)
        base = len(verts)
        verts.extend(v.co.copy() for v in bm.verts)
        bmesh_tri = bm.copy()
        import bmesh
        bmesh.ops.triangulate(bmesh_tri, faces=bmesh_tri.faces[:])
        for f in bmesh_tri.faces:
            tris.append(tuple(base + v.index for v in f.verts))
            meta.append((name, f.normal.copy()))
        bmesh_tri.free()
        bm.free()
    return verts, tris, meta


def fmt(v):
    return "(%.4f, %.4f, %.4f)" % (v.x, v.y, v.z)


if a.objects:
    verts, tris, meta = tris_of(a.objects)
    bvh = BVHTree.FromPolygons(verts, tris, epsilon=0.0)
    tsets = [set(t) for t in tris]
    seen = set()
    for ti, t in enumerate(tris):
        p0, p1, p2 = (verts[i] for i in t)
        n = meta[ti][1]
        cen = (p0 + p1 + p2) / 3
        for p in (cen, cen.lerp(p0, .6), cen.lerp(p1, .6), cen.lerp(p2, .6)):
            for _, _, tj, _ in bvh.find_nearest_range(p, a.eps):
                if tj is None or tj == ti or (meta[ti][0] == meta[tj][0]) or (tsets[ti] & tsets[tj]):
                    continue
                n2 = meta[tj][1]
                d = n.dot(n2)
                if abs(d) < 0.999:
                    continue
                q0, q1, q2 = (verts[i] for i in tris[tj])
                q = p - n2 * n2.dot(p - q0)
                if not qa._point_in_tri(q, q0, q1, q2, n2):
                    continue
                key = (min(ti, tj), max(ti, tj))
                if key in seen:
                    continue
                seen.add(key)
                other = [tris[tj][0], tris[tj][1], tris[tj][2]]
                oc = (verts[other[0]] + verts[other[1]] + verts[other[2]]) / 3
                kind = "ZF" if d > 0 else "B2B"
                print("PAIR %s %s c=%s n=%s  <->  %s c=%s n=%s" % (
                    kind, meta[ti][0], fmt(cen), fmt(n), meta[tj][0], fmt(oc), fmt(n2)), flush=True)


if a.near:
    name = a.near[0]
    tol = float(a.near[1]) if len(a.near) > 1 else 0.05
    others = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name != name
              and o.users_collection[0].name == bpy.data.objects[name].users_collection[0].name]
    verts, tris, meta = tris_of([name] + others)
    bvh = BVHTree.FromPolygons(verts, tris, epsilon=0.0)
    n_own = len(bpy.data.objects[name].data.vertices)
    best = {}
    for vi, v in enumerate(verts):
        if vi >= n_own:   # own verts come first
            break
        for _, _, tj, dist in bvh.find_nearest_range(v, tol):
            if tj is None or meta[tj][0] == name:
                continue
            o = meta[tj][0]
            if o not in best or dist < best[o]:
                best[o] = dist
    print("NEAR %s:" % name)
    for o, ddist in sorted(best.items(), key=lambda kv: kv[1])[:8]:
        print("   %-40s d=%.4f" % (o, ddist))
