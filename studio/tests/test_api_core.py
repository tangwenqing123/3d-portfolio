"""studio api 核心测试：立项 / 阶段 / 任务 / 决策 / 状态全景。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_api_core.py -v
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# -I 隔离模式不把脚本目录/cwd 加进 sys.path，自举 studio 目录供 import。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import api
import gates
import hub

REAL_TUTORIAL = Path(__file__).resolve().parents[2] / "resource-hub" / "content" / "workflow" / "01-blender-modeling.md"


class ApiCoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_api_core_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        (self.repo / "studio" / "projects").mkdir(parents=True)

        self.db = self.repo / "studio" / "db" / "hub.sqlite"
        self.conn = hub.connect(self.db)
        self.addCleanup(self.conn.close)
        hub.init_db(self.conn)

        # 六个工作流步骤（夹具教程用真实教程的绝对路径，避免路径推断依赖）。
        for number in range(1, 7):
            self.conn.execute(
                "INSERT INTO workflow_steps (id, number, title, tutorial_path)"
                " VALUES (?, ?, ?, ?)",
                (f"step-{number}", number, f"步骤 {number}", str(REAL_TUTORIAL)),
            )
        self.conn.commit()

    def _project(self, name="demo", budgets=None, skip_steps=None):
        return api.project_new(
            self.conn,
            name,
            "演示项目",
            f"studio/projects/{name}/brief.md",
            budgets if budgets is not None else {},
            skip_steps=skip_steps,
        )

    def test_project_new_creates_six_pending_stages(self):
        project = self._project()
        self.assertEqual(project["id"], "demo")
        self.assertEqual(project["status"], "planning")

        stages = self.conn.execute(
            "SELECT id, number, status, gate_json FROM stages"
            " WHERE project_id = 'demo' ORDER BY number"
        ).fetchall()
        self.assertEqual(len(stages), 6)
        self.assertEqual([row["id"] for row in stages], [f"demo-step-{n}" for n in range(1, 7)])
        self.assertTrue(all(row["status"] == "pending" for row in stages))
        self.assertTrue(all(row["gate_json"] is None for row in stages))

        budgets = json.loads(
            self.conn.execute("SELECT budgets_json FROM projects WHERE id = 'demo'").fetchone()[0]
        )
        self.assertEqual(budgets["tris_main"], [5000, 50000])
        self.assertEqual(budgets["texture_max"], 2048)
        self.assertEqual(budgets["compression"], "draco")

    def test_project_new_skip_step_records_decision(self):
        project = self._project(skip_steps={6: "电影环节不适用"})
        stages = self.conn.execute("SELECT number FROM stages ORDER BY number").fetchall()
        self.assertEqual([row["number"] for row in stages], [1, 2, 3, 4, 5])

        decisions = self.conn.execute(
            "SELECT topic, choice, reason FROM decisions WHERE project_id = 'demo'"
        ).fetchall()
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0]["topic"], "stage_skip")
        self.assertEqual(decisions[0]["choice"], "6")
        self.assertIn("不适用", decisions[0]["reason"])

    def test_invalid_budget_key_rejected(self):
        with self.assertRaises(ValueError):
            self._project(name="bad-key", budgets={"tris_huge": 1})

    def test_invalid_budget_value_rejected(self):
        with self.assertRaises(ValueError):
            self._project(name="bad-value", budgets={"texture_max": "abc"})

        with self.assertRaises(ValueError):
            self._project(name="bad-range", budgets={"tris_main": [50000, 5000]})

    def test_stage_start_snapshots_gate_from_tutorial(self):
        self._project()
        stage = api.stage_start(self.conn, "demo", 1)

        self.assertEqual(stage["status"], "active")
        gate = json.loads(
            self.conn.execute("SELECT gate_json FROM stages WHERE id = 'demo-step-1'").fetchone()[0]
        )
        expected = gates.parse_checklist(REAL_TUTORIAL.read_text(encoding="utf-8"))
        self.assertEqual([entry["item"] for entry in gate["items"]], expected)

        project = self.conn.execute("SELECT status FROM projects WHERE id = 'demo'").fetchone()
        self.assertEqual(project["status"], "active")

    def test_stage_start_rejects_passed_stage(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        self.conn.execute("UPDATE stages SET status = 'passed' WHERE id = 'demo-step-1'")
        self.conn.commit()
        with self.assertRaises(ValueError):
            api.stage_start(self.conn, "demo", 1)

    def test_task_add_and_decide_write_events(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)

        task = api.task_add(self.conn, "demo-step-1", "导出首版 GLB", "面数 ≤ 50k")
        self.assertEqual(task["stage_id"], "demo-step-1")
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM tasks WHERE stage_id = 'demo-step-1'").fetchone()[0],
            1,
        )

        decision = api.decide(
            self.conn,
            "demo",
            "compression",
            "draco",
            "GLB 体积优先",
            sources=["resource-hub/external/threejs/llms-full.txt"],
            skill_used="blender-toolkit",
        )
        self.assertEqual(decision["topic"], "compression")
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM decisions WHERE project_id = 'demo'").fetchone()[0],
            1,
        )
        self.assertGreater(
            self.conn.execute("SELECT COUNT(*) FROM events WHERE project_id = 'demo'").fetchone()[0],
            0,
        )

    def test_project_name_path_traversal_rejected(self):
        for name in (".", ".."):
            with self.assertRaises(ValueError):
                api.project_new(
                    self.conn, name, "非法名", f"studio/projects/{name}/brief.md", {}
                )

    def test_project_status_has_full_shape(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        status = api.project_status(self.conn, "demo")

        self.assertEqual(
            set(status),
            {
                "id", "name", "title", "status", "budgets", "stages",
                "decisions", "decisions_detail", "assets", "acceptance",
                "acceptance_records",
            },
        )
        self.assertEqual(status["status"], "active")
        self.assertEqual(len(status["stages"]), 6)
        self.assertEqual(status["stages"][0]["status"], "active")
        self.assertEqual(set(status["stages"][0]), {"id", "number", "step_id", "status", "acceptance", "tasks"})
        self.assertEqual(status["acceptance"], {"pass": 0, "fail": 0, "skip": 0})
        self.assertEqual(status["decisions"], 0)
        self.assertEqual(status["decisions_detail"], [])
        self.assertEqual(status["assets"], [])
        self.assertEqual(status["acceptance_records"], [])


if __name__ == "__main__":
    unittest.main()
