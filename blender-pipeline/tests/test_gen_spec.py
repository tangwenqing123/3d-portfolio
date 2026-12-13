# -*- coding: utf-8 -*-
"""RED: scene_spec 必须有统一结构，实体类型与材质引用要可校验。"""
import unittest

from bpipeline.gen.spec import validate_spec, feature_tags


def base_spec():
    return {
        "task_id": "7713887747685846825",
        "title": "废墟图书馆立体场景",
        "ground_z": 0.0,
        "requirements": {"features": ["bookshelf", "gothic_window", "vine", "caustic"]},
        "materials": [
            {"name": "stone", "base_color": [0.2, 0.2, 0.2, 1], "roughness": 0.9},
            {"name": "wood", "base_color": [0.3, 0.15, 0.08, 1], "roughness": 0.8},
        ],
        "entities": [
            {"id": "shelf", "type": "bookshelf", "location": [0, 0, 0],
             "params": {"width": 2, "height": 2.5, "depth": 0.7},
             "material": "wood", "feature": "bookshelf", "grounded": True},
        ],
        "lights": [],
        "cameras": [{"name": "Camera_Hero", "location": [6, -8, 4], "look_at": [0, 0, 1.5], "lens": 50}],
        "render": {"engine": "BLENDER_EEVEE", "resolution": [1280, 720], "samples": 32},
    }


class SpecTest(unittest.TestCase):
    def test_valid_spec_passes(self):
        validate_spec(base_spec())

    def test_unknown_entity_type_is_rejected(self):
        spec = base_spec()
        spec["entities"][0]["type"] = "magic_portal"
        with self.assertRaises(ValueError):
            validate_spec(spec)

    def test_missing_material_reference_is_rejected(self):
        spec = base_spec()
        spec["entities"][0]["material"] = "missing"
        with self.assertRaises(ValueError):
            validate_spec(spec)

    def test_feature_tags_collects_entity_features(self):
        spec = base_spec()
        spec["entities"].append({"id": "win", "type": "arch_frame", "location": [2, 0, 2],
                                 "params": {"width": 2, "height": 4}, "material": "stone",
                                 "feature": "gothic_window"})
        tags = feature_tags(spec)
        self.assertEqual(["bookshelf", "gothic_window"], tags)


if __name__ == "__main__":
    unittest.main()
