import bpy, bmesh
from collections import Counter
for ob in bpy.data.objects:
    if ob.type != "MESH" or not any(k in ob.name for k in ("Label", "_Text")):
        continue
    bm = bmesh.new(); bm.from_mesh(ob.data)
    directed = Counter((l.vert.index, l.link_loop_next.vert.index) for f in bm.faces for l in f.loops)
    badpairs = [k for k, c in directed.items() if c > 1]
    if not badpairs:
        bm.free(); continue
    print(ob.name, "qa-inconsistent directed pairs:", len(badpairs), "faces", len(bm.faces),
          "degenerate faces", sum(1 for f in bm.faces if f.calc_area() < 1e-10),
          "zero-len edges", sum(1 for e in bm.edges if e.calc_length() < 1e-7),
          "nonmanifold(>2 faces)", sum(1 for e in bm.edges if len(e.link_faces) > 2),
          "boundary", sum(1 for e in bm.edges if len(e.link_faces) == 1))
    shown = 0
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) < 2:
            continue
        dirs = []
        for f in lf:
            lp = list(f.loops)
            for a, b in zip(lp, lp[1:] + [lp[0]]):
                if {a.vert.index, b.vert.index} == {e.verts[0].index, e.verts[1].index}:
                    dirs.append(1 if (a.vert == e.verts[0] and b.vert == e.verts[1]) else -1)
        if len(dirs) >= 2 and len(set(dirs)) == 1:
            shown += 1
            if shown <= 4:
                print("   edge len %.5f  faces %d  normals dot %+.2f  areas %s  loops %s" % (
                    e.calc_length(), len(lf), lf[0].normal.dot(lf[1].normal), [round(f.calc_area(), 7) for f in lf],
                    [len(f.loops) for f in lf]))
    bm.free()
print("PROBE_DONE")
