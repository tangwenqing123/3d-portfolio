"""studio gates 测试：检查清单解析、gate 快照、阶段闸门校验。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_gates.py -v
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# -I 隔离模式不把脚本目录/cwd 加进 sys.path，自举 studio 目录供 import。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gates
import hub

REAL_TUTORIAL = Path(__file__).resolve().parents[2] / "resource-hub" / "content" / "workflow" / "01-blender-modeling.md"


class GatesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_gates_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        tutorial_dir = self.repo / "resource-hub" / "content" / "workflow"
        tutorial_dir.mkdir(parents=True)
        shutil.copy(REAL_TUTORIAL, tutorial_dir / REAL_TUTORIAL.name)

        self.db = self.repo / "studio" / "db" / "hub.sqlite"
        self.conn = hub.connect(self.db)
        self.addCleanup(self.conn.close)
        hub.init_db(self.conn)
        self.conn.execute(
            "INSERT INTO workflow_steps (id, number, title, tutorial_path)"
            " VALUES ('step-1-modeling', 1, 'Blender 建模与优化', ?)",
            (f"resource-hub/content/workflow/{REAL_TUTORIAL.name}",),
        )
        self.conn.commit()

    def test_parse_checklist_reads_real_tutorial(self):
        text = REAL_TUTORIAL.read_text(encoding="utf-8")
        items = gates.parse_checklist(text)
        self.assertGreaterEqual(len(items), 4)
        self.assertIn("面数", items[0])
        self.assertFalse(any(item.startswith("- [") for item in items))

    def test_parse_checklist_without_section_returns_empty(self):
        text = "# 无清单教程\n\n## 正文\n\n这里是正文，没有检查清单。\n"
        self.assertEqual(gates.parse_checklist(text), [])

    def test_build_gate_matches_checklist_items(self):
        text = REAL_TUTORIAL.read_text(encoding="utf-8")
        expected = gates.parse_checklist(text)
        gate = gates.build_gate(self.conn, "step-1-modeling")
        self.assertEqual(gate["step_id"], "step-1-modeling")
        self.assertEqual([entry["item"] for entry in gate["items"]], expected)
        self.assertTrue(all(entry["status"] == "pending" for entry in gate["items"]))

    def test_validate_stage_pass_rejects_unchecked_items(self):
        gate = gates.build_gate(self.conn, "step-1-modeling")
        self.conn.execute(
            "INSERT INTO projects (id, name, status) VALUES ('p1', 'demo', 'planning')"
        )
        self.conn.execute(
            "INSERT INTO stages (id, project_id, step_id, number, status, gate_json)"
            " VALUES ('s1', 'p1', 'step-1-modeling', 1, 'active', ?)",
            (json.dumps(gate, ensure_ascii=False),),
        )
        self.conn.commit()

        ok, reasons = gates.validate_stage_pass(self.conn, "s1", self.repo)
        self.assertFalse(ok)
        self.assertGreaterEqual(len(reasons), len(gate["items"]))
        self.assertTrue(all("未验收" in reason for reason in reasons))

    def test_build_gate_rejects_tutorial_without_checklist(self):
        path = self.repo / "resource-hub" / "content" / "workflow" / "no-checklist.md"
        path.write_text("# 无清单\n\n## 正文\n\n这里没有检查清单。\n", encoding="utf-8")
        self.conn.execute(
            "INSERT INTO workflow_steps (id, number, title, tutorial_path)"
            " VALUES ('step-no', 2, '无清单步骤', ?)",
            ("resource-hub/content/workflow/no-checklist.md",),
        )
        self.conn.commit()
        with self.assertRaises(ValueError):
            gates.build_gate(self.conn, "step-no")

    def test_validate_stage_pass_rejects_empty_gate(self):
        self.conn.execute(
            "INSERT INTO projects (id, name, status) VALUES ('p1', 'demo', 'planning')"
        )
        self.conn.execute(
            "INSERT INTO stages (id, project_id, step_id, number, status, gate_json)"
            " VALUES ('s-empty', 'p1', 'step-1-modeling', 1, 'active', ?)",
            (json.dumps({"step_id": "step-1-modeling", "items": []}),),
        )
        self.conn.commit()
        ok, reasons = gates.validate_stage_pass(self.conn, "s-empty", self.repo)
        self.assertFalse(ok)
        self.assertIn("gate 为空", "；".join(reasons))


if __name__ == "__main__":
    unittest.main()
