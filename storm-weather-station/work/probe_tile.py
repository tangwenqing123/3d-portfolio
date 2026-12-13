import bpy
for ob in bpy.data.objects:
    if ob.name.startswith("SM_Console_Alarm") or ob.name in ("SM_Console_Label_s", "SM_Console_Bezel_Trim", "SM_Console_Screen"):
        me = ob.data
        bb = [ob.matrix_world @ __import__("mathutils").Vector(c) for c in ob.bound_box]
        zs = sorted(set(round(v.z, 3) for v in bb))
        print(ob.name, [m.name if m else None for m in me.materials], "slots", len(me.materials), "polys", len(me.polygons),
              "idx", sorted(set(p.material_index for p in me.polygons)), "z", zs[0], zs[-1])
for name in ("MAT_Alarm_Tile_Dark_Teal", "MAT_Emit_Lock", "MAT_Emit_Seg"):
    m = bpy.data.materials.get(name)
    if not m:
        continue
    print(name, [(n.type, getattr(n, "operation", ""), [ (i.name, (tuple(i.default_value) if hasattr(i.default_value, "__len__") else i.default_value)) for i in n.inputs if i.name in ("Base Color", "Emission Color", "Emission Strength", "Roughness", "Color", "Strength")]) for n in m.node_tree.nodes if n.type in ("BSDF_PRINCIPLED", "EMISSION")])
print([m.name for m in bpy.data.materials if "Emit" in m.name or "Lock" in m.name or "Seg" in m.name])
