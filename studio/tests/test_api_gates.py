"""studio 验收执行测试：accept / stage pass / 预算强制 / project done。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_api_gates.py -v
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


class ApiGatesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_api_gates_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        (self.repo / "studio" / "projects").mkdir(parents=True)
        (self.repo / "evidence").mkdir()

        self.db = self.repo / "studio" / "db" / "hub.sqlite"
        self.conn = hub.connect(self.db)
        self.addCleanup(self.conn.close)
        hub.init_db(self.conn)
        for number in range(1, 7):
            self.conn.execute(
                "INSERT INTO workflow_steps (id, number, title, tutorial_path)"
                " VALUES (?, ?, ?, ?)",
                (f"step-{number}", number, f"步骤 {number}", str(REAL_TUTORIAL)),
            )
        self.conn.commit()

        (self.repo / "evidence" / "ok.txt").write_text("0 errors\n", encoding="utf-8")

    def _project(self, name="demo", skip_steps=None):
        return api.project_new(
            self.conn,
            name,
            "演示项目",
            f"studio/projects/{name}/brief.md",
            {},
            skip_steps=skip_steps,
        )

    def _gate_items(self, stage_id):
        gate = json.loads(
            self.conn.execute("SELECT gate_json FROM stages WHERE id = ?", (stage_id,)).fetchone()[0]
        )
        return [entry["item"] for entry in gate["items"]]

    def _accept_all(self, stage_id):
        for item in self._gate_items(stage_id):
            api.accept(self.conn, stage_id, item, "pass", evidence="evidence/ok.txt")

    def test_skip_without_reason_rejected(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        with self.assertRaises(ValueError):
            api.accept(self.conn, "demo-step-1", "面数", "skip")

    def test_pass_with_missing_evidence_rejected(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        with self.assertRaises(ValueError):
            api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence/missing.txt")

    def test_accept_requires_active_stage(self):
        self._project()
        with self.assertRaises(ValueError):
            api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence/ok.txt")

    def test_fail_blocks_stage_pass_and_lists_item(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        api.accept(self.conn, "demo-step-1", "面数", "fail", detail="实测面数采集失败")

        with self.assertRaises(ValueError) as ctx:
            api.stage_pass(self.conn, "demo-step-1", self.repo)
        self.assertIn("面数", str(ctx.exception))
        self.assertEqual(
            self.conn.execute("SELECT status FROM stages WHERE id = 'demo-step-1'").fetchone()[0],
            "active",
        )

    def test_over_budget_auto_fails_and_corrected_version_passes(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)

        (self.repo / "evidence" / "drill.glb").write_bytes(b"glb-v1")
        (self.repo / "evidence" / "drill-v2.glb").write_bytes(b"glb-v2")
        asset = api.asset_add(self.conn, "demo", "glb", "演练模型", "evidence/drill.glb", stage_id="demo-step-1")
        version = api.asset_version_add(
            self.conn, asset["id"], "evidence/drill.glb", tris=60000, budget_slot="tris_main"
        )
        self.assertEqual(version["bytes"], len(b"glb-v1"))

        self._accept_all("demo-step-1")
        fail_before = self.conn.execute(
            "SELECT COUNT(*) FROM acceptance_records WHERE stage_id = 'demo-step-1' AND result = 'fail'"
        ).fetchone()[0]
        with self.assertRaises(ValueError) as ctx:
            api.stage_pass(self.conn, "demo-step-1", self.repo)
        self.assertIn("预算超标", str(ctx.exception))
        fail_after = self.conn.execute(
            "SELECT COUNT(*) FROM acceptance_records WHERE stage_id = 'demo-step-1' AND result = 'fail'"
        ).fetchone()[0]
        self.assertEqual(fail_after, fail_before + 1)

        corrected = api.asset_version_add(
            self.conn, asset["id"], "evidence/drill-v2.glb", tris=8000, budget_slot="tris_main"
        )
        self.assertEqual(corrected["version"], 2)
        # 补一条该检查项的 pass（预算自动 fail 落在同一 gate 项上）。
        api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence/ok.txt")

        summary = api.stage_pass(self.conn, "demo-step-1", self.repo)
        self.assertEqual(summary["status"], "passed")
        self.assertGreaterEqual(len(summary["items"]), 4)
        self.assertEqual(
            self.conn.execute("SELECT status FROM stages WHERE id = 'demo-step-1'").fetchone()[0],
            "passed",
        )

    def test_full_flow_project_done(self):
        project = self._project(skip_steps={n: "演练裁剪" for n in range(2, 7)})
        self.assertEqual(project["stages"], 1)
        api.stage_start(self.conn, "demo", 1)
        self._accept_all("demo-step-1")
        summary = api.stage_pass(self.conn, "demo-step-1", self.repo)
        self.assertEqual(summary["status"], "passed")

        with self.assertRaises(ValueError):
            api.project_done(self.conn, "demo", "")

        done = api.project_done(self.conn, "demo", "user")
        self.assertEqual(done["status"], "done")
        status = api.project_status(self.conn, "demo")
        self.assertEqual(status["status"], "done")

    def test_unassigned_over_budget_asset_blocks_stage_pass(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        (self.repo / "evidence" / "big.glb").write_bytes(b"big")
        asset = api.asset_add(self.conn, "demo", "glb", "未挂阶段的大模型", "evidence/big.glb")
        api.asset_version_add(
            self.conn, asset["id"], "evidence/big.glb", tris=60000, budget_slot="tris_background"
        )
        self._accept_all("demo-step-1")
        with self.assertRaises(ValueError) as ctx:
            api.stage_pass(self.conn, "demo-step-1", self.repo)
        self.assertIn("预算超标", str(ctx.exception))

    def test_model_glb_version_requires_tris(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        (self.repo / "evidence" / "no-tris.glb").write_bytes(b"x")
        asset = api.asset_add(
            self.conn, "demo", "glb", "无面数模型", "evidence/no-tris.glb", stage_id="demo-step-1"
        )
        with self.assertRaises(ValueError):
            api.asset_version_add(self.conn, asset["id"], "evidence/no-tris.glb", tris=None)

    def test_accept_rejects_non_file_or_outside_evidence(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        (self.tmp / "outside.txt").write_text("outside\n", encoding="utf-8")

        with self.assertRaises(ValueError):
            api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence")
        with self.assertRaises(ValueError):
            api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="../outside.txt")
        with self.assertRaises(ValueError):
            api.accept(
                self.conn,
                "demo-step-1",
                "面数",
                "pass",
                evidence=str((self.repo / "evidence" / "ok.txt").resolve()),
            )

    def test_stage_restart_clears_acceptance(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence/ok.txt")
        self.assertEqual(
            self.conn.execute(
                "SELECT COUNT(*) FROM acceptance_records WHERE stage_id = 'demo-step-1'"
            ).fetchone()[0],
            1,
        )
        api.stage_start(self.conn, "demo", 1)
        self.assertEqual(
            self.conn.execute(
                "SELECT COUNT(*) FROM acceptance_records WHERE stage_id = 'demo-step-1'"
            ).fetchone()[0],
            0,
        )
        gate = json.loads(
            self.conn.execute("SELECT gate_json FROM stages WHERE id = 'demo-step-1'").fetchone()[0]
        )
        self.assertTrue(all(entry["status"] == "pending" for entry in gate["items"]))

    def test_project_done_rejects_zero_stages(self):
        self._project(skip_steps={number: "全部裁剪" for number in range(1, 7)})
        with self.assertRaises(ValueError):
            api.project_done(self.conn, "demo", "user")

    def test_project_done_revalidates_budget(self):
        self._project(skip_steps={number: "演练裁剪" for number in range(2, 7)})
        api.stage_start(self.conn, "demo", 1)
        self._accept_all("demo-step-1")
        api.stage_pass(self.conn, "demo-step-1", self.repo)

        (self.repo / "evidence" / "late.glb").write_bytes(b"late")
        asset = api.asset_add(self.conn, "demo", "glb", "事后大模型", "evidence/late.glb")
        api.asset_version_add(
            self.conn, asset["id"], "evidence/late.glb", tris=60000, budget_slot="tris_background"
        )
        with self.assertRaises(ValueError) as ctx:
            api.project_done(self.conn, "demo", "user")
        self.assertIn("预算超标", str(ctx.exception))

    def test_project_done_revalidates_evidence(self):
        self._project(skip_steps={number: "演练裁剪" for number in range(2, 7)})
        api.stage_start(self.conn, "demo", 1)
        self._accept_all("demo-step-1")
        api.stage_pass(self.conn, "demo-step-1", self.repo)
        (self.repo / "evidence" / "ok.txt").unlink()
        with self.assertRaises(ValueError):
            api.project_done(self.conn, "demo", "user")

    def test_ambiguous_accept_item_rejected(self):
        self._project()
        api.stage_start(self.conn, "demo", 1)
        # 手工构造两项都含同一子串的 gate，验证多义拒绝与候选列表。
        cursor = self.conn.execute("SELECT gate_json FROM stages WHERE id = 'demo-step-1'").fetchone()
        gate = json.loads(cursor[0])
        gate["items"].append({"item": "面数快照归档", "status": "pending"})
        self.conn.execute(
            "UPDATE stages SET gate_json = ? WHERE id = 'demo-step-1'",
            (json.dumps(gate, ensure_ascii=False),),
        )
        self.conn.commit()
        with self.assertRaises(ValueError) as ctx:
            api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence/ok.txt")
        self.assertIn("面数快照归档", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
