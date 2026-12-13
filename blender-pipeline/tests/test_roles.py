# -*- coding: utf-8 -*-
"""RED: 角色推断只给建议，SOTA 按复杂度，B1 按曲线/字体等细节量。"""
import json
import tempfile
import unittest
from pathlib import Path

from bpipeline.roles import infer_roles


def write_scene(path: Path, *, engine, res, samples, mesh, curve, light, font, materials):
    data = {
        "engine": engine,
        "resolution": [res[0], res[1], 100],
        "counts": {"MESH": mesh, "CAMERA": 4, "LIGHT": light, "CURVE": curve, "EMPTY": 0, "FONT": font},
        "materials": [{"name": f"m{i}"} for i in range(materials)],
        "objects": [],
    }
    path.write_text(json.dumps(data), encoding="utf-8")


class RolesTest(unittest.TestCase):
    def test_infer_sota_and_suggest_b1_from_scene_json(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            write_scene(d / "scene_Z_2174k.json", engine="CYCLES", res=(1100, 850), samples=48,
                        mesh=1252, curve=375, light=11, font=7, materials=52)
            write_scene(d / "scene_Z_599k.json", engine="CYCLES", res=(960, 640), samples=32,
                        mesh=607, curve=27, light=14, font=6, materials=45)
            write_scene(d / "scene_Z_747k.json", engine="BLENDER_EEVEE", res=(896, 560), samples=20,
                        mesh=553, curve=91, light=16, font=11, materials=45)

            result = infer_roles(d)

            self.assertEqual("Z_2174k.blend", result["assigned"]["sota"])
            self.assertEqual("Z_747k.blend", result["suggest_b1"])
            self.assertFalse(result["confirmed"])
            self.assertEqual("suggest", result["confidence"])
            self.assertEqual(3, len(result["table"]))

    def test_existing_confirmed_role_is_authoritative(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            original = {"assigned": {"sota": "S.blend", "b1": "B1.blend", "b0": "B0.blend"},
                        "confirmed": True, "confidence": "human", "table": []}
            (d / "role.json").write_text(json.dumps(original), encoding="utf-8")

            result = infer_roles(d)

            self.assertEqual(original["assigned"], result["assigned"])
            self.assertTrue(result["confirmed"])


if __name__ == "__main__":
    unittest.main()
