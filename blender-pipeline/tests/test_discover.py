# -*- coding: utf-8 -*-
"""RED: discover 应能对白膜接单目录做只读盘点。"""
import tempfile
import unittest
from pathlib import Path

from bpipeline.discover import scan_root


class DiscoverTest(unittest.TestCase):
    def make_task(self, root: Path, group: str, task_id: str, *, views=4, complete=False):
        task = root / group / task_id
        task.mkdir(parents=True)
        (task / f"{task_id}.txt").write_text(
            f"{task_id}\n" + "<image>\n" * views + "\nWrite a Blender script.\n",
            encoding="utf-8",
        )
        for i in range(2):
            (task / f"ScreenShot_2026-12-05_00000{i}.png").write_bytes(b"png")
        if complete:
            (task / "七维正文.md").write_text(
                f"# {task_id} 地下拳馆擂台场景复刻・B1 人评正文\n\n## 总评：0\n",
                encoding="utf-8",
            )
            (task / "本题事实表.json").write_text('{"allowed": [], "facts": {}}', encoding="utf-8")
            (task / "本题.txt").write_text("【P1】…", encoding="utf-8")
            (task / "提交回执.md").write_text("# 提交回执", encoding="utf-8")
            (task / "Z_747k.blend").write_bytes(b"blend")
            (task / "shots").mkdir()
            (task / "shots" / "b1_Camera_Front.png").write_bytes(b"png")
        return task

    def test_scan_classifies_material_and_complete_tasks(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.make_task(root, "2026-12-5", "7713887831764553535", views=4)
            self.make_task(root, "2026-12-5", "7713889185422151487", views=3, complete=True)
            self.make_task(root, "未领取/集合", "7713887522531184426", views=5)

            tasks = scan_root(root)

            by_id = {t.id: t for t in tasks}
            self.assertEqual(3, len(tasks))
            self.assertEqual("materials", by_id["7713887831764553535"].state)
            self.assertEqual(4, by_id["7713887831764553535"].ref_views)
            self.assertEqual("complete", by_id["7713889185422151487"].state)
            self.assertEqual("0", by_id["7713889185422151487"].grade)
            self.assertEqual("未领取/集合", by_id["7713887522531184426"].group)
            self.assertEqual(5, by_id["7713887522531184426"].ref_views)

    def test_prompt_text_reference_count(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task = root / "2026-12-4" / "7713887848924434212"
            task.mkdir(parents=True)
            (task / "7713887848924434212.txt").write_text(
                "输入附有 2 张参考图，按输入顺序依次命名为 image_1、image_2。", encoding="utf-8"
            )

            tasks = scan_root(root)

            self.assertEqual(2, tasks[0].ref_views)

    def test_prompt_only_is_not_empty(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task = root / "2026-12-4" / "7713888656641019663"
            task.mkdir(parents=True)
            (task / "7713888656641019663.txt").write_text("唯一成品主图 <image>", encoding="utf-8")

            tasks = scan_root(root)

            self.assertEqual("prompt_only", tasks[0].state)

    def test_complete_task_reports_title_and_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task = self.make_task(root, "2026-12-4", "7713887986097639222", complete=True)

            tasks = scan_root(root)
            t = tasks[0]

            self.assertIn("地下拳馆", t.title)
            self.assertTrue(t.artifacts["七维正文.md"])
            self.assertTrue(t.artifacts["提交回执.md"])
            self.assertEqual(1, t.shots)
            self.assertEqual(1, len(t.blends))


if __name__ == "__main__":
    unittest.main()
