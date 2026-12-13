# probe: does EEVEE honour Light Path "Is Camera Ray" in the world and in object materials?
import bpy, time, sys
sc = bpy.context.scene
# --- world: red for camera rays, blue for everything else
w = bpy.data.worlds.new("W_probe"); sc.world = w; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); lp = nt.nodes.new("ShaderNodeLightPath")
e1 = nt.nodes.new("ShaderNodeEmission"); e1.inputs["Color"].default_value = (0, 0, 1, 1)
e2 = nt.nodes.new("ShaderNodeEmission"); e2.inputs["Color"].default_value = (1, 0, 0, 1)
mx = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(e1.outputs[0], mx.inputs[1]); nt.links.new(e2.outputs[0], mx.inputs[2])
nt.links.new(mx.outputs[0], out.inputs["Surface"])
# --- override every mesh with a white diffuse that is green for camera rays, white otherwise
m = bpy.data.materials.new("M_probe"); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
o = t.nodes.new("ShaderNodeOutputMaterial"); lp2 = t.nodes.new("ShaderNodeLightPath")
d1 = t.nodes.new("ShaderNodeBsdfDiffuse"); d1.inputs["Color"].default_value = (1, 1, 1, 1)
d2 = t.nodes.new("ShaderNodeBsdfDiffuse"); d2.inputs["Color"].default_value = (0, 1, 0, 1)
mx2 = t.nodes.new("ShaderNodeMixShader")
t.links.new(lp2.outputs["Is Camera Ray"], mx2.inputs[0]); t.links.new(d1.outputs[0], mx2.inputs[1]); t.links.new(d2.outputs[0], mx2.inputs[2])
t.links.new(mx2.outputs[0], o.inputs["Surface"])
for ob in sc.objects:
    if ob.type == "MESH":
        ob.data.materials.clear(); ob.data.materials.append(m)
sc.render.resolution_x, sc.render.resolution_y = 192, 128
sc.render.image_settings.file_format = "PNG"
for engine in ("BLENDER_EEVEE", "CYCLES"):
    sc.render.engine = engine
    if engine == "CYCLES":
        sc.cycles.samples = 8; sc.cycles.device = "CPU"
    sc.render.filepath = bpy.path.abspath("//probe_%s.png" % engine)
    t0 = time.time(); bpy.ops.render.render(write_still=True); print("PROBE", engine, "%.1fs" % (time.time() - t0), flush=True)
