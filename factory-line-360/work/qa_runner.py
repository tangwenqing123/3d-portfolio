"""Run blender-asset-qa on scene groups and print a compact JSON report."""
import json
import os
import sys

import bpy

QA_DIR = r"C:/Users/25714/.zcode/cli/plugins/cache/blender-studio-local/blender-studio/1.0.0/skills/pipeline/blender-asset-qa/scripts"
sys.path.insert(0, QA_DIR)
import qa_check  # noqa: E402

GROUPS = {
    "conveyor": ("SM_Conveyor", "SM_Engine", "SM_LED", "SM_LightGantry"),
    "stations": ("SM_WorkTable", "SM_Stool", "SM_ToolBoard", "SM_Tote", "SM_TableParts",
                 "SM_TablePaper", "SM_TableGreenBin", "SM_QCPortal", "SM_QCDisplay",
                 "SM_Andon", "SM_CMM", "SM_QCRedBin", "SM_ToolCart", "SM_Drum",
                 "SM_CartonStack", "SM_Cone"),
    "equipment": ("SM_CNC", "SM_Robot", "SM_Ducts", "SM_Extinguisher", "SM_FireAlarm",
                  "SM_Clock", "SM_KPI", "SM_ControlRoom"),
    "storage": ("SM_Rack", "SM_AirLine"),
    "logistics": ("SM_Pallets", "SM_Logistics", "SM_AGV", "SM_Forklift", "SM_Bollard"),
    "shell": ("SM_Wall", "SM_Floor_Main", "SM_Roof", "SM_Skylight", "SM_Window",
              "SM_DockDoor", "SM_Door", "SM_Columns"),
    "figures": ("SM_Worker",),
    "misc": ("SM_LineBoard", "SM_Poster", "SM_Notice", "SM_FloorJoint"),
}


def main():
    out_path = None
    for i, a in enumerate(sys.argv):
        if a == "--out":
            out_path = sys.argv[i + 1]
    report = {}
    for group, prefixes in GROUPS.items():
        names = [o.name for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(prefixes)]
        if group != "shell" and bpy.data.objects.get("SM_Floor_Main"):
            names.append("SM_Floor_Main")
        extra_walls = {"misc": ("SM_Wall_E", "SM_Wall_W"),
                       "equipment": ("SM_Wall_S", "SM_Wall_N"),
                       "storage": ("SM_Wall_W",),
                       "logistics": ("SM_Wall_S",),
                       "figures": ("SM_Floor_Main",)}
        for wn in extra_walls.get(group, ()):
            if bpy.data.objects.get(wn) and wn not in names:
                names.append(wn)
        if not names:
            continue
        try:
            res = qa_check.run(objects=names, profile="render", eps=0.002, tol=0.006,
                               max_tris=400000)
            errs = res.get("errors", [])
            warns = res.get("warnings", [])
            report[group] = {"pass": res.get("pass"), "errors": errs[:40], "warnings": warns[:25],
                             "n_errors": len(errs), "n_warnings": len(warns)}
        except Exception as e:
            report[group] = {"pass": False, "exception": str(e)}
    print("@@JSON@@" + json.dumps(report))
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print("QA_REPORT_WRITTEN", out_path)


if __name__ == "__main__":
    main()
