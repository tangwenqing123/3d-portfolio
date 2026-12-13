# -*- coding: utf-8 -*-
"""RED: 命令构造、截图路径审计、归档计划都应可独立测试。"""
import tempfile
import unittest
from pathlib import Path

from bpipeline.commands import build_render_command, find_screenshot_paths
from bpipeline.archive import build_archive_plan


class CommandsTest(unittest.TestCase):
    def test_render_command_matches_skill_script_contract(self):
        cmd = build_render_command(
            blender=Path("blender.exe"),
            blend=Path("Z_747k.blend"),
            script=Path("render_named.py"),
            out_dir=Path("shots"),
            prefix="b1",
            cameras=["Camera_Front", "Camera_Left"],
        )
        self.assertEqual([
            "blender.exe", "-b", "Z_747k.blend",
            "--python", "render_named.py", "--", "shots", "b1",
            "Camera_Front", "Camera_Left",
        ], [str(x) for x in cmd])

    def test_find_screenshot_paths_extracts_existing_absolute_windows_paths(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "b1_Camera_Front.png"
            f.write_bytes(b"png")
            real = str(f).replace("/", "\\")
            text = (
                "上传截图（本维，按顺序）：\n\n"
                f"①{real} —— 说明\n"
                "②C:\\Users\\25714\\Desktop\\missing.png —— 说明\n"
                "③C:\\Users\\25714\\Desktop\\shots\\b1_Camera_Back.png —— 说明\n"
            )
            paths = find_screenshot_paths(text)

            self.assertEqual(3, len(paths))
            self.assertTrue(paths[0]["exists"])
            self.assertFalse(paths[1]["exists"])
            self.assertIn("missing.png", paths[1]["path"])

    def test_archive_plan_renames_prompt_and_excludes_screenshots(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "2026-12-4" / "7713887986097639222"
            src.mkdir(parents=True)
            (src / "7713887986097639222.txt").write_text("prompt", encoding="utf-8")
            (src / "七维正文.md").write_text("x", encoding="utf-8")
            (src / "ScreenShot_2026-12-04_120000_000.png").write_bytes(b"png")
            (src / "_pipe").mkdir()
            (src / "_pipe" / "role.json").write_text("{}", encoding="utf-8")
            (src / "shots").mkdir()
            (src / "shots" / "b1_Camera_Front.png").write_bytes(b"png")

            plan = build_archive_plan(src, Path(td) / "archive")

            self.assertEqual("7713887986097639222", plan["task_id"])
            self.assertEqual("2026-12-04", plan["date"])
            self.assertIn("题目Prompt.txt", [Path(x["dst"]).name for x in plan["files"]])
            names = [Path(x["dst"]).name for x in plan["files"]]
            self.assertNotIn("ScreenShot_2026-12-04_120000_000.png", names)
            self.assertNotIn("role.json", names)


if __name__ == "__main__":
    unittest.main()
