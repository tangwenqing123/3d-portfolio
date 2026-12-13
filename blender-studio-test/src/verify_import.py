"""Round-trip check: import an FBX into an empty scene and report meshes/dims/materials.

Run: blender -b --factory-startup -P verify_import.py -- --file <x.fbx>
"""
import argparse
import json
import sys

import bpy

MARK = "@@JSON@@"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--file", required=True)
    p.add_argument("--fmt", default="fbx", choices=["fbx", "glb"])
    args = p.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.fmt == "fbx":
        bpy.ops.import_scene.fbx(filepath=args.file)
    else:
        bpy.ops.import_scene.gltf(filepath=args.file)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    rep = {
        "ok": True,
        "objects": [o.name for o in bpy.data.objects],
        "meshes": {},
        "materials": sorted({m.name for m in bpy.data.materials}),
        "images": sorted(i.name for i in bpy.data.images if i.source == "FILE"),
    }
    for o in meshes:
        rep["meshes"][o.name] = {
            "tris": sum(len(p.vertices) - 2 for p in o.data.polygons),
            "dims_m": [round(d, 4) for d in o.dimensions],
            "location": [round(c, 4) for c in o.location],
            "scale": [round(c, 4) for c in o.scale],
            "materials": [s.material.name if s.material else None for s in o.material_slots],
        }
    print(MARK + json.dumps(rep))


if __name__ == "__main__":
    main()
