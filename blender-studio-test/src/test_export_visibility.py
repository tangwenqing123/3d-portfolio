"""In-process test: export_asset must unhide hidden LODs, export them, then restore visibility."""
import importlib
import json
import os
import sys

import bpy

PIPE = os.environ["PIPE_DIR"]
sys.path.insert(0, os.path.join(PIPE, "blender-export-pipelines", "scripts"))
import export_asset  # noqa: E402
importlib.reload(export_asset)

objs = ["SM_Crate_01_LOD0", "SM_Crate_01_LOD1", "SM_Crate_01_LOD2"]
before = {n: [bpy.data.objects[n].hide_get(), bpy.data.objects[n].hide_render] for n in objs}
res = export_asset.run(preset="gltf", objects=objs, out=os.environ["OUT_GLB"])
after = {n: [bpy.data.objects[n].hide_get(), bpy.data.objects[n].hide_render] for n in objs}
print("@@JSON@@" + json.dumps({
    "export_ok": res["ok"], "summary": res["files"][0].get("summary"),
    "before_hidden": before, "after_hidden": after, "warnings": res["warnings"],
}))
