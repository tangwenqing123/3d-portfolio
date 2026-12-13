# -*- coding: utf-8 -*-
"""RED: 图像指标为质检提供可比较的数值。"""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from bpipeline.gen.qa import image_stats, compare_images, evaluate, make_contact_sheet


class QaImageTest(unittest.TestCase):
    def test_image_stats_on_solid_gray(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "gray.png"
            Image.new("RGB", (64, 64), (128, 128, 128)).save(p)
            stats = image_stats(p)
            self.assertAlmostEqual(0.5, stats["mean"], delta=0.02)
            self.assertAlmostEqual(0.0, stats["edge_density"], delta=0.01)
            self.assertAlmostEqual(0.0, stats["colorfulness"], delta=0.01)

    def test_compare_identical_images_scores_high(self):
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "a.png"
            p2 = Path(td) / "b.png"
            rng = np.random.default_rng(0)
            arr = rng.integers(0, 255, (64, 64, 3), dtype=np.uint8)
            Image.fromarray(arr).save(p1)
            Image.fromarray(arr.copy()).save(p2)
            result = compare_images(p1, p2)
            self.assertGreater(result["score"], 0.95)

    def test_compare_black_and_white_scores_low(self):
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "black.png"
            p2 = Path(td) / "white.png"
            Image.new("RGB", (64, 64), (0, 0, 0)).save(p1)
            Image.new("RGB", (64, 64), (255, 255, 255)).save(p2)
            result = compare_images(p1, p2)
            self.assertLess(result["score"], 0.2)

    def test_evaluate_flags_missing_feature_and_floating_object(self):
        spec = {
            "ground_z": 0.0,
            "requirements": {"features": ["bookshelf", "gothic_window"]},
        }
        dump = {
            "objects": {
                "shelf": {"type": "MESH", "bbox": {"min": [0, 0, 0], "max": [1, 1, 2]},
                          "materials": ["wood"], "feature": "bookshelf", "grounded": True},
                "rock": {"type": "MESH", "bbox": {"min": [0, 0, 0.8], "max": [1, 1, 1.2]},
                         "materials": ["stone"], "feature": "stone", "grounded": True},
                "window": {"type": "MESH", "bbox": {"min": [0, 0, 0], "max": [2, 0.5, 4]},
                           "materials": ["glass"], "feature": "gothic_window",
                           "grounded": False, "subject": True},
            },
            "cameras": {
                "Camera_Hero": {"subject_ndc": {"coverage": 0.4, "all_inside": True}},
            },
            "counts": {"MESH": 3, "CURVE": 0, "CAMERA": 1, "LIGHT": 1},
            "materials": ["wood", "stone", "glass"],
        }
        compare = {"score": 0.8}
        result = evaluate(spec, dump, compare)

        self.assertEqual(["bookshelf", "gothic_window"], result["features"]["present"])
        self.assertEqual([], result["features"]["missing"])
        self.assertEqual(["rock"], result["grounding"]["floating"])
        self.assertIn("total", result)
        self.assertIn("verdict", result)

    def test_contact_sheet_is_written(self):
        with tempfile.TemporaryDirectory() as td:
            a = Path(td) / "a.png"
            b = Path(td) / "b.png"
            out = Path(td) / "compare.png"
            Image.new("RGB", (320, 180), (40, 40, 40)).save(a)
            Image.new("RGB", (320, 180), (80, 80, 80)).save(b)
            make_contact_sheet(a, b, out)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
