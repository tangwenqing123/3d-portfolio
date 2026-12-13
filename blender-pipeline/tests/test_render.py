# -*- coding: utf-8 -*-
"""RED: 渲染计划只构造命令，默认不执行。"""
import json
import tempfile
import unittest
from pathlib import Path

from bpipeline.render import plan_render


class RenderTest(unittest.TestCase):
    def test_plan_picks_b1_blend_and_cameras_from_scene(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            scene = {
                "objects": [
                    {"name": "Camera_Front", "type": "CAMERA"},
                    {"name": "Camera_Left", "type": "CAMERA"},
                    {"name": "Box", "type": "MESH"},
                ]
            }
            (d / "scene_b1.json").write_text(json.dumps(scene), encoding="utf-8")
            (d / "Z_747k.blend").write_bytes(b"blend")
            role = {"assigned": {"b1": "Z_747k.blend"}, "confirmed": True}

            plan = plan_render(d, role, Path("render_named.py"),
                               Path("shots"), "b1", blender=Path("blender.exe"))

            self.assertEqual("Z_747k.blend", plan["blend"])
            self.assertEqual(["Camera_Front", "Camera_Left"], plan["cameras"])
            self.assertEqual("Z_747k.blend", Path(plan["command"][2]).name)
            self.assertEqual("-b", plan["command"][1])


if __name__ == "__main__":
    unittest.main()
