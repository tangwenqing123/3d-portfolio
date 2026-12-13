"""Stage 10 - brighter, airier daylight grading closer to the reference."""
import json
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C


def set_ramp(name, c0, c1):
    m = bpy.data.materials.get(name)
    if not m:
        return
    for n in m.node_tree.nodes:
        if n.type == "VALTORGB":
            n.color_ramp.elements[0].color = (*c0, 1.0)
            n.color_ramp.elements[1].color = (*c1, 1.0)


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    set_ramp("M_Concrete_Floor", (0.230, 0.210, 0.180), (0.370, 0.340, 0.290))
    set_ramp("M_Wall_Cladding", (0.520, 0.540, 0.560), (0.660, 0.680, 0.700))
    set_ramp("M_Ceiling_Steel", (0.160, 0.170, 0.185), (0.260, 0.270, 0.290))
    sc = bpy.context.scene
    for ob in bpy.data.objects:
        if ob.type != "LIGHT":
            continue
        if ob.name.startswith(("LGT_Skylight", "LGT_Highbay")):
            ob.data.energy *= 1.25
        elif ob.name.startswith("LGT_Window"):
            ob.data.energy *= 1.12
    w = bpy.data.worlds.get("W_Factory")
    if w:
        bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs["Strength"].default_value = 0.45
    sc.view_settings.exposure = 0.85
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        pass
    C.finish_scene()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
