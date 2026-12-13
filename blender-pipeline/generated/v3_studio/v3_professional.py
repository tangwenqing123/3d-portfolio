# -*- coding: utf-8 -*-
"""v3 professional pass: collections, z-fight nudges, AgX, EEVEE raytracing, 5.0 compositor."""
import json
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "v3.blend"

HERO_PREFIXES = ("shelf_", "window_", "chest_", "globe_", "vine_", "tracery_")
SUPPORT_PREFIXES = ("platform", "floor_", "rim_", "wall_", "arch_rocks", "caustic_",
                    "moss_", "beam_", "book_floor_", "open_book", "sill_rocks")


def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
    if parent:
        if col.name not in parent.children:
            parent.children.link(col)
    else:
        if col.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(col)
    return col


def move_to(obj, target):
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    target.objects.link(obj)


def main():
    scene = bpy.context.scene
    root = collection("COL_Diorama")
    hero = collection("COL_Geo_Hero", root)
    support = collection("COL_Geo_Supporting", root)
    lights = collection("COL_Lights", root)
    cameras = collection("COL_Cameras", root)
    ref = collection("COL_Ref", root)

    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            move_to(obj, lights)
        elif obj.type == "CAMERA":
            move_to(obj, cameras)
        elif obj.name.startswith(HERO_PREFIXES):
            move_to(obj, hero)
        elif obj.name.startswith(SUPPORT_PREFIXES):
            move_to(obj, support)
        else:
            move_to(obj, support)

    # z-fighting nudges found by blender-asset-qa (render profile)
    nudges = {
        "shelf_plinth": (0, 0, -0.012),
        "shelf_cornice": (0, -0.012, 0.01),
        "shelf_pilaster_-1": (-0.012, 0, 0),
        "shelf_pilaster_1": (0.012, 0, 0),
        "shelf_side_-1": (-0.006, 0, 0),
        "shelf_side_1": (0.006, 0, 0),
        "chest_band": (0, 0, 0.004),
        "chest_lid": (0, 0.006, 0.004),
    }
    for name, (dx, dy, dz) in nudges.items():
        obj = bpy.data.objects.get(name)
        if obj:
            obj.location.x += dx
            obj.location.y += dy
            obj.location.z += dz

    # scene hygiene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 940
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.eevee.taa_render_samples = 64
        scene.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "AgX"
        for look in ("AgX - Punchy", "AgX - Medium High Contrast", "None"):
            try:
                scene.view_settings.look = look
                break
            except Exception:
                continue
        scene.view_settings.exposure = 0.6
    except Exception:
        pass

    # 5.0 compositor: scene.compositing_node_group (no scene.node_tree, no Composite node)
    try:
        ng = bpy.data.node_groups.new("BP_Comp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        scene.compositing_node_group = ng
        rl = ng.nodes.new("CompositorNodeRLayers")
        glare = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
        ng.links.new(glare.outputs["Image"], out.inputs[0])
        for attr, val in (("glare_type", "FOG_GLOW"), ("quality", "HIGH"),
                          ("threshold", 0.8), ("size", 7), ("mix", 0.0)):
            try:
                setattr(glare, attr, val)
            except Exception:
                pass
        for socket_name, val in (("Threshold", 0.8), ("Strength", 0.25), ("Size", 0.7)):
            sock = glare.inputs.get(socket_name)
            if sock is not None:
                try:
                    sock.default_value = val
                except Exception:
                    pass
        compositor_ok = True
    except Exception as exc:
        compositor_ok = f"failed: {exc}"

    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print(json.dumps({
        "saved": OUT,
        "collections": {c.name: len(c.objects) for c in (hero, support, lights, cameras, ref)},
        "compositor": compositor_ok,
        "view": [scene.view_settings.view_transform, scene.view_settings.look,
                 scene.view_settings.exposure],
        "render": [scene.render.resolution_x, scene.render.resolution_y],
    }, ensure_ascii=False))


main()
