import bpy
ng = bpy.data.node_groups.new("probe_comp2", "CompositorNodeTree")
for t in ("CompositorNodeImageCoordinates", "ShaderNodeVectorMath", "ShaderNodeMapRange", "ShaderNodeValToRGB"):
    try:
        n = ng.nodes.new(t)
        print("OK", t, "IN", [(s.identifier, s.type) for s in n.inputs][:8], "OUT", [(s.identifier, s.type) for s in n.outputs])
    except Exception as e:
        print("NO", t, e)
