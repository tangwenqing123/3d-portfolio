"""studio manifest 测试：七类变更后冷备份与库内状态一致。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_manifest.py -v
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


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_manifest_test_"))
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
        (self.repo / "evidence" / "drill.glb").write_bytes(b"glb-drill")

    def _path(self, name="demo"):
        return self.repo / "studio" / "projects" / name / "manifest.json"

    def _read(self, name="demo"):
        return json.loads(self._path(name).read_text(encoding="utf-8"))

    def _db_facts(self, name="demo"):
        stage_status = [
            row[0]
            for row in self.conn.execute(
                "SELECT status FROM stages WHERE project_id = ? ORDER BY number", (name,)
            ).fetchall()
        ]
        acceptance = self.conn.execute(
            "SELECT COUNT(*) FROM acceptance_records r JOIN stages s ON s.id = r.stage_id"
            " WHERE s.project_id = ?",
            (name,),
        ).fetchone()[0]
        decisions = self.conn.execute(
            "SELECT COUNT(*) FROM decisions WHERE project_id = ?", (name,)
        ).fetchone()[0]
        assets = self.conn.execute(
            "SELECT COUNT(*) FROM assets WHERE project_id = ?", (name,)
        ).fetchone()[0]
        return stage_status, acceptance, decisions, assets

    def test_manifest_refreshed_on_every_mutation(self):
        project = api.project_new(
            self.conn,
            "demo",
            "演练项目",
            "studio/projects/demo/brief.md",
            {},
            skip_steps={n: "演练裁剪" for n in range(2, 7)},
        )
        previous = self._path().read_text(encoding="utf-8")
        self.assertEqual(self._read()["project"]["status"], "planning")

        def assert_in_sync(label):
            nonlocal previous
            manifest = self._path().read_text(encoding="utf-8")
            self.assertNotEqual(manifest, previous, f"{label} 后 manifest 未刷新")
            previous = manifest
            data = json.loads(manifest)
            stage_status, acceptance, decisions, assets = self._db_facts()
            self.assertEqual(
                [stage["status"] for stage in data["stages"]], stage_status
            )
            self.assertEqual(
                sum(len(stage["acceptance"]) for stage in data["stages"]), acceptance
            )
            self.assertEqual(len(data["decisions"]), decisions)
            self.assertEqual(len(data["assets"]), assets)

        api.stage_start(self.conn, "demo", 1)
        assert_in_sync("stage_start")

        api.decide(self.conn, "demo", "compression", "draco", "体积优先")
        assert_in_sync("decide")

        asset = api.asset_add(self.conn, "demo", "glb", "演练模型", "evidence/drill.glb", stage_id="demo-step-1")
        assert_in_sync("asset_add")

        api.asset_version_add(self.conn, asset["id"], "evidence/drill.glb", tris=2, budget_slot="tris_background")
        assert_in_sync("asset_version_add")

        gate_items = [
            entry["item"]
            for entry in json.loads(
                self.conn.execute("SELECT gate_json FROM stages WHERE id = 'demo-step-1'").fetchone()[0]
            )["items"]
        ]
        for item in gate_items:
            api.accept(self.conn, "demo-step-1", item, "pass", evidence="evidence/ok.txt")
        assert_in_sync("accept")

        api.stage_pass(self.conn, "demo-step-1", self.repo)
        assert_in_sync("stage_pass")

        api.project_done(self.conn, "demo", "user")
        assert_in_sync("project_done")

        data = self._read()
        self.assertEqual(data["project"].get("approved_by"), "user")
        self.assertTrue(any(event["kind"] == "project_done" for event in data["events"]))

    def test_manifest_contains_acceptance_details(self):
        api.project_new(
            self.conn,
            "demo",
            "演练项目",
            "studio/projects/demo/brief.md",
            {},
            skip_steps={n: "演练裁剪" for n in range(2, 7)},
        )
        api.stage_start(self.conn, "demo", 1)
        api.accept(self.conn, "demo-step-1", "面数", "pass", evidence="evidence/ok.txt")

        manifest = self._read()
        stage = manifest["stages"][0]
        self.assertIn("gate", stage)
        self.assertTrue(stage["gate"]["items"])
        self.assertEqual(stage["acceptance"][0]["result"], "pass")
        self.assertEqual(stage["acceptance"][0]["evidence_rel_path"], "evidence/ok.txt")


if __name__ == "__main__":
    unittest.main()
