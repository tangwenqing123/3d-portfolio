import bpy
sc = bpy.context.scene
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0.0
# hide all objects so only the world is visible
for ob in sc.objects: ob.hide_render = True
w = bpy.data.worlds.new("W_g"); sc.world = w; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); e = nt.nodes.new("ShaderNodeEmission")
vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY_ADD"; vm.inputs[1].default_value = (0.5,0.5,0.5); vm.inputs[2].default_value = (0.5,0.5,0.5)
nt.links.new(vm.outputs[0], e.inputs["Color"]); nt.links.new(e.outputs[0], out.inputs["Surface"])
tc = nt.nodes.new("ShaderNodeTexCoord"); geo = nt.nodes.new("ShaderNodeNewGeometry")
sc.render.resolution_x, sc.render.resolution_y = 192, 128; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
def lin(v):  # sRGB 0..255 -> linear
    c = v/255.0
    return round(c/12.92 if c <= 0.04045 else ((c+0.055)/1.055)**2.4, 3)
for engine in ("BLENDER_EEVEE", "CYCLES"):
    sc.render.engine = engine
    if engine == "CYCLES": sc.cycles.samples = 4
    for name, src in (("Generated", (tc, "Generated")), ("Object", (tc, "Object")), ("Normal", (tc, "Normal")),
                      ("Window", (tc, "Window")), ("Incoming", (geo, "Incoming"))):
        for l in list(nt.links):
            if l.to_node == vm: nt.links.remove(l)
        nt.links.new(src[0].outputs[src[1]], vm.inputs[0])
        sc.render.filepath = bpy.path.abspath("//probe_gen_%s_%s.png" % (engine[-5:], name))
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(sc.render.filepath)
        import numpy as np
        a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(128, 192, 4)[::-1]  # top row first
        def px(x, y): return tuple(round(float(v), 3) for v in a[y, x, :3] * 2.0 - 1.0)   # undo the *0.5+0.5 (Standard view)
        print("GEN", engine[-5:], name, "TL", px(3, 3), "TR", px(188, 3), "BL", px(3, 124), "BR", px(188, 124), "TC", px(96, 3), "C", px(96, 64), flush=True)
        bpy.data.images.remove(im)
