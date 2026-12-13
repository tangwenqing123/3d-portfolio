# -*- coding: utf-8 -*-
"""RED: 从 Xpert 截图裁出原题参考图。"""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from bpipeline.gen.prepare import crop_dialog_image, extract_references


class PrepareTest(unittest.TestCase):
    def test_crop_dialog_image_finds_picture_inside_white_dialog(self):
        im = Image.new("RGB", (400, 600), (55, 55, 55))
        draw = ImageDraw.Draw(im)
        # 白色对话框，含标题栏与图片
        draw.rounded_rectangle((50, 100, 350, 420), radius=12, fill=(255, 255, 255))
        draw.rectangle((60, 160, 340, 410), fill=(20, 20, 20))
        rng = np.random.default_rng(1)
        noise = rng.integers(0, 90, (250, 280, 3), dtype=np.uint8)
        im.paste(Image.fromarray(noise), (60, 160))

        crop = crop_dialog_image(im)

        self.assertIsNotNone(crop)
        self.assertGreaterEqual(crop.width, 270)
        self.assertLessEqual(crop.width, 290)
        self.assertGreaterEqual(crop.height, 240)
        self.assertLessEqual(crop.height, 260)

    def test_extract_references_writes_ref_files(self):
        with tempfile.TemporaryDirectory() as td:
            task = Path(td) / "7713887747685846825"
            task.mkdir()
            im = Image.new("RGB", (400, 600), (55, 55, 55))
            draw = ImageDraw.Draw(im)
            draw.rectangle((50, 100, 350, 420), fill=(255, 255, 255))
            draw.rectangle((60, 160, 340, 410), fill=(20, 20, 20))
            rng = np.random.default_rng(0)
            noise = rng.integers(0, 90, (250, 280, 3), dtype=np.uint8)
            im.paste(Image.fromarray(noise), (60, 160))
            im.save(task / "ScreenShot_2026-12-04_134226_914.png")

            refs = extract_references(task, Path(td) / "out")

            self.assertEqual(1, len(refs))
            self.assertTrue(Path(refs[0]).exists())


if __name__ == "__main__":
    unittest.main()
