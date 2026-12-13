# -*- coding: utf-8 -*-
"""solution.py 必须是可独立运行的 Python 文件，并内联 spec。"""
import ast
import tempfile
import unittest
from pathlib import Path

from bpipeline.gen.pipeline import generate_solution


SPEC = {
    "task_id": "t",
    "title": "t",
    "ground_z": 0.0,
    "materials": [{"name": "m", "base_color": [0.5, 0.5, 0.5, 1], "roughness": 0.8}],
    "entities": [{"id": "b", "type": "box", "location": [0, 0, 0.5],
                  "params": {"size": [1, 1, 1]}, "material": "m"}],
    "lights": [],
    "cameras": [{"name": "Camera_Hero", "location": [3, -5, 3], "look_at": [0, 0, 0], "lens": 50}],
    "render": {"engine": "BLENDER_EEVEE", "resolution": [320, 240], "samples": 8},
}


class SolutionTest(unittest.TestCase):
    def test_solution_embeds_spec_and_parses(self):
        with tempfile.TemporaryDirectory() as td:
            path = generate_solution(SPEC, Path(td))
            text = path.read_text(encoding="utf-8")
            ast.parse(text)
            self.assertIn("SPEC = ", text)
            self.assertIn('OUT_BLEND = os.path.join(_HERE, "output", "final.blend")', text)
            self.assertIn("main()", text)


if __name__ == "__main__":
    unittest.main()
