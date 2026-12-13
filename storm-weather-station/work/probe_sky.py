import bpy, time
sc = bpy.context.scene
w = sc.world; nt = w.node_tree
out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
emit = next(n for n in nt.nodes if n.type == "EMISSION")
lp = next(n for n in nt.nodes if n.type == "LIGHT_PATH")
print("LINKS", [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in nt.links if l.to_node == out])
for img in bpy.data.images: print("IMG", img.name, img.size[:], img.packed_file is not None, img.colorspace_settings.name, img.source, img.filepath)
# 1) raw gnomonic mapping, no light-path mix, emission strength 1
nt.links.new(emit.outputs[0], out.inputs["Surface"])
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 384, 256; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = bpy.path.abspath("//probe_sky_nomix.png")
t0 = time.time(); bpy.ops.render.render(write_still=True); print("R1 %.1fs" % (time.time() - t0), flush=True)
# 2) show the Generated coordinate itself as colour
tc = next(n for n in nt.nodes if n.type == "TEX_COORD")
e3 = nt.nodes.new("ShaderNodeEmission"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"
vm.inputs[1].default_value = (0.5, 0.5, 0.5); vm.inputs[2].default_value = (0.5, 0.5, 0.5)
nt.links.new(tc.outputs["Generated"], vm.inputs[0]); nt.links.new(vm.outputs[0], e3.inputs["Color"])
nt.links.new(e3.outputs[0], out.inputs["Surface"])
sc.render.filepath = bpy.path.abspath("//probe_sky_gen.png")
bpy.ops.render.render(write_still=True)
