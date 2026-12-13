import bpy
from mathutils import Vector
CM = bpy.data.objects["GRP_Console"].matrix_world
inv = CM.inverted()
for name in ("SM_Console_Bezel", "SM_Console_Bezel_Trim", "SM_Console_Screen", "SM_Console_Alarm_Tile", "SM_Console_Alarm_Icon_Shield_1", "SM_Console_Digit_1", "SM_Console_Label_s"):
    ob = bpy.data.objects[name]
    loc = [inv @ (ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    xs = [v.x for v in loc]; ys = [v.y for v in loc]; zs = [v.z for v in loc]
    me = ob.data
    nv = sum(1 for p in me.polygons if p.normal.y < -0.9)
    pv = sum(1 for p in me.polygons if p.normal.y > 0.9)
    print(f"{name:32s} x {min(xs):+.3f}..{max(xs):+.3f}  y {min(ys):+.3f}..{max(ys):+.3f}  z {min(zs):+.3f}..{max(zs):+.3f}  front(-y) faces {nv} back faces {pv}")
m = bpy.data.materials["MAT_Alarm_Tile_Dark_Teal"]
for n in m.node_tree.nodes:
    if n.type == "BSDF_PRINCIPLED":
        for i in n.inputs:
            if i.name in ("Base Color", "Emission Color", "Emission Strength", "Metallic", "Roughness", "Alpha", "Transmission Weight", "Coat Weight", "Specular IOR Level"):
                try:
                    val = tuple(round(x, 4) for x in i.default_value)
                except TypeError:
                    val = round(i.default_value, 4)
                print("  ", i.name, val, "linked" if i.is_linked else "")
    elif n.type not in ("OUTPUT_MATERIAL", "TEX_COORD"):
        print("  node", n.type, n.name)
print("blend_method", getattr(m, "surface_render_method", None))
