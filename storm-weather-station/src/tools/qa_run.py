# -*- coding: utf-8 -*-
"""Run the plugin's mesh QA (qa_check.py, render profile) per asset group on a built .blend.

    src/run_on.sh output/final.blend src/tools/qa_run.py [--out work/qa_full.json] [--profile render]
"""
import argparse
import importlib.util
import json
import os
import sys
import time

import bpy

QA = os.path.normpath(os.path.join(
    os.path.expanduser("~"), ".zcode", "cli", "plugins", "cache", "blender-studio-local", "blender-studio",
    "1.0.0", "skills", "pipeline", "blender-asset-qa", "scripts", "qa_check.py"))

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="work/qa_full.json")
ap.add_argument("--profile", default="render")
ap.add_argument("--groups", nargs="*", default=["Console", "Accumulator", "Cabin", "Architecture", "Props",
                                                "Environment"])
a = ap.parse_args(argv)

spec = importlib.util.spec_from_file_location("qa_check", QA)
qa = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.path.dirname(QA))
spec.loader.exec_module(qa)

result = {"profile": a.profile, "groups": {}}
all_pass = True
for g in a.groups:
    col = bpy.data.collections.get("COL_" + g)
    names = [o.name for o in col.all_objects if o.type == "MESH"]
    t0 = time.time()
    try:
        r = qa.run(objects=names, profile=a.profile)
    except Exception as e:  # noqa: BLE001
        r = {"pass": False, "errors": ["exception: %r" % (e,)], "warnings": []}
    all_pass = all_pass and bool(r.get("pass"))
    result["groups"][g] = {"pass": r.get("pass"), "objects": len(names), "errors": r.get("errors", []),
                           "warnings": r.get("warnings", []), "metrics": r.get("objects", {})}
    print("QA_GROUP %s pass=%s objects=%d errors=%d warnings=%d (%.1fs)" % (
        g, r.get("pass"), len(names), len(r.get("errors", [])), len(r.get("warnings", [])), time.time() - t0),
        flush=True)
    for e in r.get("errors", [])[:25]:
        print("   ERROR", e, flush=True)
    for w in r.get("warnings", [])[:15]:
        print("   warn ", w, flush=True)
result["pass"] = all_pass
out = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), "..", a.out))
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=1, ensure_ascii=False, default=str)
print("QA_ALL pass=%s -> %s" % (all_pass, out), flush=True)
