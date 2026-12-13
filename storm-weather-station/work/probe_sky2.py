import bpy, numpy as np
sc = bpy.context.scene
w = sc.world; nt = w.node_tree
out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
emit = next(n for n in nt.nodes if n.type == "EMISSION")
for img in bpy.data.images:
    if img.name.startswith("TEX_"):
        a = np.empty(len(img.pixels), np.float32); img.pixels.foreach_get(a)
        print("IMG", img.name, img.size[:], "cs", img.colorspace_settings.name, "mean", a.reshape(-1,4)[:,:3].mean(0).round(4), "packed", img.packed_file is not None)
print("NODES", sorted((n.type, n.name) for n in nt.nodes))
nt.links.new(emit.outputs[0], out.inputs["Surface"])          # camera sees the texture directly
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 384, 256; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.use_compositing = False
sc.render.filepath = bpy.path.abspath("//probe_sky2.png")
bpy.ops.render.render(write_still=True)
# dump U,V as colour
comb = next(n for n in nt.nodes if n.type == "COMBINEXYZ")
e3 = nt.nodes.new("ShaderNodeEmission"); nt.links.new(comb.outputs[0], e3.inputs["Color"]); nt.links.new(e3.outputs[0], out.inputs["Surface"])
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.render.filepath = bpy.path.abspath("//probe_sky2_uv.png")
bpy.ops.render.render(write_still=True)
