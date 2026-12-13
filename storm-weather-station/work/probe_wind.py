import bpy, bmesh
from mathutils import Vector
bad = 0
for ob in bpy.data.objects:
    if ob.type != "MESH":
        continue
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    n = 0
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 2:
            loops = [list(f.loops) for f in lf]
            # direction of this edge in each face
            dirs = []
            for f in lf:
                for a, b in zip(f.loops, list(f.loops)[1:] + [f.loops[0]]):
                    if (a.vert == e.verts[0] and b.vert == e.verts[1]):
                        dirs.append(1)
                    elif (a.vert == e.verts[1] and b.vert == e.verts[0]):
                        dirs.append(-1)
            if len(dirs) == 2 and dirs[0] == dirs[1]:
                n += 1
                if n <= 6 and ob.name == "SM_Cabin_Door_Frame":
                    print("  edge", [tuple(round(c, 3) for c in v.co) for v in e.verts], "faces", [f.index for f in lf], [len(f.loops) for f in lf], [tuple(f.normal) for f in lf])
    if n:
        bad += 1
        print(ob.name, "inconsistent edges", n)
bm.free()
print("objects with inconsistent winding:", bad)
