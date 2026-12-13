import importlib.util, os, sys
import bpy
QA = os.path.normpath(os.path.join(os.path.expanduser("~"), ".zcode", "cli", "plugins", "cache", "blender-studio-local", "blender-studio", "1.0.0", "skills", "pipeline", "blender-asset-qa", "scripts", "qa_check.py"))
sys.path.insert(0, os.path.dirname(QA))
spec = importlib.util.spec_from_file_location("qa_check", QA); qa = importlib.util.module_from_spec(spec); spec.loader.exec_module(qa)
import collections
for g in ("Console", "Accumulator", "Cabin", "Architecture", "Props", "Environment"):
    names = [o.name for o in bpy.data.collections["COL_" + g].all_objects if o.type == "MESH"]
    r = qa.run(objects=names, profile="render")
    ws = r.get("warnings", []); es = r.get("errors", [])
    kinds = collections.Counter()
    for w in ws:
        k = "back-to-back (stacked parts)" if "back-to-back" in w else "inconsistent winding" if "winding" in w else "lowest point off z=0" if "lowest point" in w else "zero-area UV" if "zero-area UV" in w else "duplicate verts" if "duplicate verts" in w else "boundary" if "boundary" in w else "non-manifold" if "non-manifold" in w else "OTHER: " + w[:60]
        kinds[k] += 1
    print("GROUP", g, "objects", len(names), "errors", len(es), "warnings", len(ws), dict(kinds))
    for w in ws:
        if "back-to-back" not in w:
            print("    ", w)
    for e in es:
        print("   ERROR", e)
print("LIST_DONE")
