# -*- coding: utf-8 -*-
"""RED: bpy builder 应能无头构建一个最小场景并保存 .blend。"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from bpipeline.config import DEFAULTS
from bpipeline.gen.spec import validate_spec

BLENDER = Path(DEFAULTS["blender"])
BUILDER = Path(__file__).resolve().parents[1] / "bpipeline" / "gen" / "blender_build.py"


def minimal_spec():
    return {
        "task_id": "test",
        "title": "minimal",
        "ground_z": 0.0,
        "materials": [{"name": "stone", "base_color": [0.2, 0.2, 0.2, 1], "roughness": 0.9}],
        "entities": [{"id": "box", "type": "box", "location": [0, 0, 0.5],
                      "params": {"size": [1, 1, 1]}, "material": "stone",
                      "feature": "stone", "grounded": True, "subject": True}],
        "lights": [{"name": "Key", "type": "AREA", "location": [3, -3, 5],
                    "target": [0, 0, 0.5], "energy": 300, "size": 3,
                    "color": [1, 0.9, 0.8]}],
        "cameras": [{"name": "Camera_Hero", "location": [4, -6, 3],
                     "look_at": [0, 0, 0.5], "lens": 50}],
        "render": {"engine": "BLENDER_EEVEE", "resolution": [320, 240], "samples": 8},
    }


@unittest.skipUnless(BLENDER.exists(), "本机没有 Blender")
class BuilderTest(unittest.TestCase):
    def test_build_minimal_scene(self):
        spec = minimal_spec()
        validate_spec(spec)
        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            out_blend = Path(td) / "out.blend"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")

            proc = subprocess.run(
                [str(BLENDER), "-b", "--factory-startup", "--python", str(BUILDER),
                 "--", str(spec_path), str(out_blend), "--no-export"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
            )

            self.assertEqual(0, proc.returncode, proc.stderr[-2000:])
            self.assertTrue(out_blend.exists())
            self.assertIn("BUILD_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
