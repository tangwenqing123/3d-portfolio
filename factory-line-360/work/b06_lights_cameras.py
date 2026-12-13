"""Stage 6 — lighting rig, cameras, world and render/compositor settings."""
import json
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

DEG = math.radians


def clean_previous():
    for cname in ("LTG_Lights", "CAM_Cameras"):
        c = bpy.data.collections.get(cname)
        if c:
            for ob in list(c.objects):
                bpy.data.objects.remove(ob, do_unlink=True)


def build_fixtures():
    """Visible high-bay LED panels under the roof trusses."""
    c = C.col("lights")
    m_led = bpy.data.materials.get("M_LED_Highbay") or C.mat_emit("M_LED_Highbay", (0.92, 0.96, 1.0), 5.0)
    hous = C.MeshBuilder("SM_Highbay_Housings", bpy.data.materials.get("M_Steel_White"), c)
    glow = C.MeshBuilder("SM_Highbay_Panels", m_led, c)
    rods = C.MeshBuilder("SM_Highbay_Rods", bpy.data.materials.get("M_Steel_Struct"), c)
    for sx in (-6.2, 6.2):
        for y in (-16, -10, -4, 4, 10, 16):
            hous.box((0.95, 0.32, 0.10), (sx, y, 7.0), bevel=0.01)
            glow.box((0.86, 0.24, 0.03), (sx, y, 6.94))
            for dy in (-0.32, 0.32):
                rods.box((0.04, 0.04, 0.16), (sx, y + dy, 7.1))
    hous.finish()
    glow.finish()
    rods.finish()


def build_lights():
    c = C.col("lights")
    # skylight daylight
    sky = [((0, -9.0), 5.4, 2.6, 900), ((0, 0.0), 5.4, 2.6, 900), ((0, 9.0), 5.4, 2.6, 900),
           ((7.2, -13.0), 2.8, 2.0, 600), ((-7.2, 13.0), 2.8, 2.0, 600)]
    for i, ((x, y), sx, sy, energy) in enumerate(sky):
        C.area_light(f"LGT_Skylight_{i}", (x, y, 8.04), (sx, sy), energy,
                     color=(0.82, 0.90, 1.0), collection=c, size_y=sy)
    # conveyor linear task lights
    fy = [-13.5, -10.5, -7.5, -4.5, -1.5, 1.5, 4.5, 7.5, 10.5]
    for i, y in enumerate(fy):
        C.area_light(f"LGT_Line_{i}", (0, y, 3.79), (0.16, 2.05), 65,
                     color=(1.0, 0.965, 0.91), collection=c, size_y=2.05)
    # high bays
    for i, (x, y) in enumerate([(sx, y) for sx in (-6.2, 6.2) for y in (-16, -10, -4, 4, 10, 16)]):
        C.area_light(f"LGT_Highbay_{i}", (x, y, 6.9), (0.8, 0.3), 140,
                     color=(0.90, 0.95, 1.0), collection=c, size_y=0.3)
    # east window fill
    for i, y in enumerate((-11.0, -6.6, -2.2, 2.2, 6.6, 11.0)):
        C.area_light(f"LGT_Window_E{i}", (10.80, y, 4.75), (2.35, 1.35), 140,
                     color=(0.80, 0.90, 1.0), rot=(0, DEG(90), 0), collection=c, size_y=1.35)
    # west clerestory fill
    for i, y in enumerate((-12.0, -4.0, 4.0, 12.0)):
        C.area_light(f"LGT_Window_W{i}", (-10.80, y, 5.55), (1.95, 1.0), 110,
                     color=(0.80, 0.90, 1.0), rot=(0, -DEG(90), 0), collection=c, size_y=1.0)
    # north + south windows
    C.area_light("LGT_Window_N", (8.3, 18.78, 4.9), (3.8, 1.3), 160,
                 color=(0.80, 0.90, 1.0), rot=(DEG(-90), 0, 0), collection=c, size_y=1.3)
    for i, x in enumerate((-8.3, 8.3)):
        C.area_light(f"LGT_Window_S{i}", (x, -18.78, 5.3), (2.7, 1.0), 110,
                     color=(0.80, 0.90, 1.0), rot=(DEG(90), 0, 0), collection=c, size_y=1.0)
    # machine interiors
    for i, y in enumerate((-8.5, -3.0, 2.5, 8.0)):
        C.point_light(f"LGT_CNC_Inner_{i}", (8.95, y, 1.7), 9.0, (1.0, 0.85, 0.65), 0.25, c)
    C.point_light("LGT_RobotCell", (8.6, 14.0, 2.8), 25.0, (1.0, 0.92, 0.82), 0.3, c)
    C.point_light("LGT_Dock", (-4.5, -17.0, 4.6), 55.0, (0.95, 0.95, 0.85), 0.3, c)


def build_cameras():
    c = C.col("cameras")
    C.camera("CAM_Hero", (-0.95, -16.6, 1.66), (0.15, 4.0, 1.35), lens=27.0, collection=c)
    C.camera("CAM_RefMatch", (-0.85, -15.7, 1.64), (0.10, 3.5, 1.35), lens=30.0, collection=c)
    C.camera("CAM_Pano", (0.0, -1.8, 2.45), (0.0, 4.2, 2.45), lens=8.0, pano=True, collection=c)
    C.camera("CAM_View_Assembly", (-0.9, -13.6, 1.75), (0.1, 3.5, 1.2), lens=30.0, collection=c)
    C.camera("CAM_View_CNC", (-2.6, -2.0, 1.8), (9.2, 1.6, 1.55), lens=32.0, collection=c)
    C.camera("CAM_View_Storage", (1.5, 2.0, 1.75), (-10.0, -2.0, 2.0), lens=30.0, collection=c)
    C.camera("CAM_View_Logistics", (2.6, -8.8, 2.0), (-4.8, -16.8, 1.0), lens=30.0, collection=c)
    C.camera("CAM_View_Inspection", (0.6, 5.2, 1.85), (0.7, 12.3, 1.6), lens=34.0, collection=c)
    C.camera("CAM_View_North", (0.3, 5.0, 1.9), (0.3, 18.3, 3.6), lens=36.0, collection=c)
    C.camera("CAM_View_Robot", (-1.5, 9.5, 2.0), (8.8, 14.4, 1.4), lens=30.0, collection=c)


def build_world():
    sc = bpy.context.scene
    world = bpy.data.worlds.get("W_Factory") or bpy.data.worlds.new("W_Factory")
    sc.world = world
    nt = world.node_tree
    if nt is None:
        world.use_nodes = True
        nt = world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = nt.nodes.new("ShaderNodeBackground")
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Color"].default_value = (0.035, 0.045, 0.060, 1.0)
    bg.inputs["Strength"].default_value = 0.35


def setup_render():
    sc = bpy.context.scene
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x = 2048
    r.resolution_y = 1152
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.film_transparent = False
    sc.cycles.samples = 160
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 3
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.sample_clamp_indirect = 10.0
    sc.cycles.use_light_tree = True
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            sc.view_settings.look = "None"
        except Exception:
            pass
    try:
        sc.view_settings.exposure = 0.7
    except Exception:
        pass
    sc.render.use_compositing = True

    # bloom for LEDs/screens (5.x compositor node group)
    try:
        ng = bpy.data.node_groups.get("NG_FactoryComp") or bpy.data.node_groups.new(
            "NG_FactoryComp", "CompositorNodeTree")
        for n in list(ng.nodes):
            ng.nodes.remove(n)
        try:
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        except Exception:
            pass
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        rl.location = (-500, 300)
        gl.location = (-200, 300)
        out.location = (100, 300)
        try:
            gl.inputs["Type"].default_value = "Fog Glow"
        except Exception:
            try:
                gl.glare_type = "FOG_GLOW"
            except Exception:
                pass
        try:
            gl.inputs["Quality"].default_value = "High"
        except Exception:
            pass
        for name, value in (("Threshold", 1.2), ("Strength", 0.35), ("Size", 0.6)):
            try:
                gl.inputs[name].default_value = value
            except Exception:
                pass
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs[0])
        sc.compositing_node_group = ng
    except Exception as e:
        print("COMP_FAIL", e)


def summary():
    tris = 0
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("@@JSON@@" + json.dumps({
        "objects": len(bpy.data.objects),
        "meshes": len(bpy.data.meshes),
        "materials": len(bpy.data.materials),
        "lights": len([o for o in bpy.data.objects if o.type == "LIGHT"]),
        "cameras": len([o for o in bpy.data.objects if o.type == "CAMERA"]),
        "tris": tris,
        "collections": [c.name for c in bpy.data.collections],
    }))


def main():
    save_path = None
    if "--save" in sys.argv:
        save_path = sys.argv[sys.argv.index("--save") + 1]
    C.ensure_root()
    clean_previous()
    build_fixtures()
    build_lights()
    build_cameras()
    build_world()
    setup_render()
    bpy.context.scene.camera = bpy.data.objects["CAM_Hero"]
    summary()
    if save_path:
        C.save_blend(save_path)


if __name__ == "__main__":
    main()
