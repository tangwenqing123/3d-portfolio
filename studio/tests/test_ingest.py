"""studio ingest 测试：四源摄取、幂等、sha256 防漂移。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_ingest.py -v
"""

import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# -I 隔离模式不把脚本目录/cwd 加进 sys.path，自举 studio 目录供 import。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hub
import ingest

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mini"
SOURCE_NAMES = ("resources", "skills", "workflow", "matrix")
SOURCE_PATHS = [f"resource-hub/data/{name}.json" for name in SOURCE_NAMES]

EXPECTED_COUNTS = {
    "resource_categories": 2,
    "resources": 3,
    "skill_packs": 2,
    "skills": 3,
    "workflow_steps": 2,
    "workflow_points": 5,
    "matrix_entries": 3,
    # 四源 JSON + 2 篇教程（Task 4 起 ingest 同时登记语料文档）。
    "corpus_docs": 6,
}


class IngestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_ingest_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        data_dir = self.repo / "resource-hub" / "data"
        data_dir.mkdir(parents=True)
        for name in SOURCE_NAMES:
            shutil.copy(FIXTURES / f"{name}.json", data_dir / f"{name}.json")
        tutorial_dir = self.repo / "resource-hub" / "content" / "workflow"
        tutorial_dir.mkdir(parents=True)
        for md in (FIXTURES / "tutorials").glob("*.md"):
            shutil.copy(md, tutorial_dir / md.name)
        self.db = self.tmp / "hub.sqlite"

    def _ingest(self):
        return ingest.ingest_all(self.repo, self.db)

    def _rows(self, sql, params=()):
        conn = hub.connect(self.db)
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    def test_ingest_twice_is_idempotent(self):
        first = self._ingest()
        second = self._ingest()

        self.assertEqual(first["counts"], second["counts"])
        self.assertEqual(second["changed"], [])
        # Task 4 起 changed/unchanged 还覆盖语料源，四源必须仍在 unchanged 中。
        self.assertTrue(set(SOURCE_PATHS) <= set(second["unchanged"]))
        self.assertGreaterEqual(second["seconds"], 0.0)

    def test_counts_match_fixture(self):
        result = self._ingest()
        for table, expected in EXPECTED_COUNTS.items():
            self.assertEqual(result["counts"][table], expected, table)

    def test_tampered_source_is_detected(self):
        self._ingest()

        data_path = self.repo / "resource-hub" / "data" / "resources.json"
        doc = json.loads(data_path.read_text(encoding="utf-8"))
        doc["categories"][0]["items"].append(
            {
                "id": "mini-new",
                "name": "新增条目",
                "url": "https://example.com/new",
                "badge": "新增",
                "desc": "防漂移探测用",
                "tags": ["drift"],
            }
        )
        data_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

        second = self._ingest()
        self.assertIn("resource-hub/data/resources.json", second["changed"])
        self.assertNotIn("resource-hub/data/skills.json", second["changed"])
        self.assertEqual(second["counts"]["resources"], 4)

    def test_json_sources_registered_with_sha256(self):
        self._ingest()
        rows = self._rows("SELECT * FROM corpus_docs WHERE kind = 'json' ORDER BY id")
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["kind"], "json")
            path = self.repo / row["source_path"]
            self.assertEqual(row["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(row["bytes"], path.stat().st_size)

    def test_tutorial_sha256_recorded(self):
        self._ingest()
        row = self._rows("SELECT tutorial_sha256 FROM workflow_steps WHERE id = ?", ("step-1-modeling",))[0]
        tutorial = self.repo / "resource-hub" / "content" / "workflow" / "mini-01.md"
        self.assertEqual(row["tutorial_sha256"], hashlib.sha256(tutorial.read_bytes()).hexdigest())

    def test_removed_resource_item_is_deleted(self):
        self._ingest()
        data_path = self.repo / "resource-hub" / "data" / "resources.json"
        doc = json.loads(data_path.read_text(encoding="utf-8"))
        doc["categories"][0]["items"] = doc["categories"][0]["items"][:1]
        data_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

        second = self._ingest()
        self.assertEqual(second["counts"]["resources"], 2)
        self.assertIn("resources/mini-blender", second["removed"])

    def test_removed_matrix_entry_is_deleted(self):
        self._ingest()
        data_path = self.repo / "resource-hub" / "data" / "matrix.json"
        doc = json.loads(data_path.read_text(encoding="utf-8"))
        doc["entries"] = doc["entries"][1:]
        data_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

        second = self._ingest()
        self.assertEqual(second["counts"]["matrix_entries"], 2)
        self.assertIn("matrix_entries/mini-scene", second["removed"])

    def test_deleted_tutorial_removes_corpus_docs(self):
        self._ingest()
        (self.repo / "resource-hub" / "content" / "workflow" / "mini-02.md").unlink()

        second = self._ingest()
        self.assertEqual(second["counts"]["corpus_docs"], 5)
        self.assertIn(
            "corpus_docs/resource-hub/content/workflow/mini-02.md", second["removed"]
        )

    def test_tutorial_sha_refreshed_when_body_changes(self):
        self._ingest()
        tutorial = self.repo / "resource-hub" / "content" / "workflow" / "mini-01.md"
        tutorial.write_text(tutorial.read_text(encoding="utf-8") + "\n补充说明\n", encoding="utf-8")

        self._ingest()
        row = self._rows("SELECT tutorial_sha256 FROM workflow_steps WHERE id = ?", ("step-1-modeling",))[0]
        self.assertEqual(row["tutorial_sha256"], hashlib.sha256(tutorial.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
