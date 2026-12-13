import bpy, math
from mathutils import Vector
for n in sorted(o.name for o in bpy.data.objects if "Shield" in o.name):
    o = bpy.data.objects[n]
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    # distance of bbox centre from the cabin axis
    c = (lo + hi) / 2
    print(n, "r=%.3f" % math.hypot(c.x - 3.48, c.y - 0.91), "z %.3f..%.3f" % (lo.z, hi.z), "mats", [m.name for m in o.data.materials], "polys", len(o.data.polygons), "verts", len(o.data.vertices))
