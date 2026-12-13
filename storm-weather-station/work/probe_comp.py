import bpy
ng = bpy.data.node_groups.new("probe_comp", "CompositorNodeTree")
for t in ("CompositorNodeEllipseMask", "CompositorNodeBlur", "CompositorNodeMixRGB", "CompositorNodeMix", "ShaderNodeMix",
          "ShaderNodeMath", "ShaderNodeCombineXYZ", "CompositorNodeCombineColor", "CompositorNodeMath", "CompositorNodeLensdist"):
    try:
        n = ng.nodes.new(t)
        print("OK", t, "IN", [(s.identifier, s.type) for s in n.inputs], "OUT", [s.identifier for s in n.outputs],
              "PROPS", [p.identifier for p in n.bl_rna.properties if not p.is_readonly and p.identifier not in
                        ("name", "label", "location", "width", "height", "color", "select", "hide", "mute", "show_options",
                         "show_preview", "show_texture", "use_custom_color", "parent", "warning_propagation", "location_absolute")])
    except Exception as e:
        print("NO", t, e)
