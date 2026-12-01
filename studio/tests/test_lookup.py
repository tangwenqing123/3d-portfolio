"""studio lookup 测试：语料分块、FTS/LIKE 检索、矩阵路由与校验。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_lookup.py -v
"""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# -I 隔离模式不把脚本目录/cwd 加进 sys.path，自举 studio 目录供 import。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hub
import ingest
import lookup

FIXTURES = Path(__file__).resolve().parent / "fixtures"
MINI = FIXTURES / "mini"
SOURCE_NAMES = ("resources", "skills", "workflow", "matrix")


class LookupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_lookup_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        data_dir = self.repo / "resource-hub" / "data"
        data_dir.mkdir(parents=True)
        for name in SOURCE_NAMES:
            shutil.copy(MINI / f"{name}.json", data_dir / f"{name}.json")
        for md in (MINI / "tutorials").glob("*.md"):
            dst = self.repo / "resource-hub" / "content" / "workflow" / md.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(md, dst)

        # 真实技能语料（对应 skills.json 的 external_dir 布局）。
        skill_dir = (
            self.repo
            / "resource-hub"
            / "external"
            / "repos"
            / "pack-web"
            / "pack-web-main"
            / "skill-real"
        )
        skill_dir.mkdir(parents=True)
        shutil.copy(FIXTURES / "sample_skill.md", skill_dir / "SKILL.md")

        llms_dir = self.repo / "resource-hub" / "external" / "threejs"
        llms_dir.mkdir(parents=True)
        shutil.copy(FIXTURES / "sample_llms.txt", llms_dir / "llms-full.txt")

        self.db = self.tmp / "hub.sqlite"
        self.conn = hub.connect(self.db)
        self.addCleanup(self.conn.close)
        self.report = ingest.ingest_all(self.repo, self.db)

    def _raw_readback(self, text, chunks):
        raw = text.encode("utf-8")
        for chunk in chunks:
            self.assertEqual(
                raw[chunk["byte_start"] : chunk["byte_end"]].decode("utf-8"),
                chunk["content"],
            )

    def test_chunk_markdown_respects_byte_ranges(self):
        text = (FIXTURES / "sample_skill.md").read_bytes().decode("utf-8")
        chunks = lookup.chunk_markdown(text)
        self.assertEqual(len(chunks), 2)
        self._raw_readback(text, chunks)

    def test_chunk_markdown_sections_match_second_level_headings(self):
        text = (FIXTURES / "sample_skill.md").read_bytes().decode("utf-8")
        headings = [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]
        sections = [chunk["section"] for chunk in lookup.chunk_markdown(text)]
        self.assertEqual(sections, headings)

    def test_chunk_llms_windows_long_sections(self):
        text = "# 长节\n" + "".join(f"line {i}\n" for i in range(260))
        chunks = lookup.chunk_llms(text)
        self.assertGreaterEqual(len(chunks), 2)
        self._raw_readback(text, chunks)
        for chunk in chunks:
            self.assertLessEqual(chunk["content"].count("\n"), 200)

    def test_ingest_indexes_corpus_docs_and_chunks(self):
        conn = self.conn
        kinds = {
            row["kind"]: row["n"]
            for row in conn.execute(
                "SELECT kind, COUNT(*) AS n FROM corpus_docs GROUP BY kind"
            ).fetchall()
        }
        self.assertEqual(
            kinds, {"json": 4, "skill_md": 1, "llms_txt": 1, "tutorial": 2}
        )
        chunks = conn.execute("SELECT COUNT(*) FROM corpus_chunks").fetchone()[0]
        fts = conn.execute("SELECT COUNT(*) FROM corpus_fts").fetchone()[0]
        self.assertGreater(chunks, 0)
        self.assertEqual(fts, chunks)

    def test_second_ingest_keeps_corpus_unchanged(self):
        second = ingest.ingest_all(self.repo, self.db)
        self.assertEqual(second["changed"], [])
        self.assertIn("resource-hub/external/threejs/llms-full.txt", second["unchanged"])
        self.assertIn(
            "resource-hub/external/repos/pack-web/pack-web-main/skill-real/SKILL.md",
            second["unchanged"],
        )

    def test_deleted_skill_file_removes_skill_row(self):
        skill_md = (
            self.repo
            / "resource-hub"
            / "external"
            / "repos"
            / "pack-web"
            / "pack-web-main"
            / "skill-real"
            / "SKILL.md"
        )
        skill_md.unlink()
        second = ingest.ingest_all(self.repo, self.db)
        self.assertIsNone(
            self.conn.execute("SELECT 1 FROM skills WHERE id = 'skill-real'").fetchone()
        )
        self.assertIn("skills/skill-real", second["removed"])

    def test_search_two_char_falls_back_to_like(self):
        result = lookup.search(self.conn, "材质")
        self.assertEqual(set(result), {"corpus", "resources", "skills", "matrix"})
        self.assertGreaterEqual(len(result["corpus"]), 1)
        self.assertTrue(all(hit["source_path"] for hit in result["corpus"]))
        self.assertTrue(any("材质" in hit["snippet"] for hit in result["corpus"]))

    def test_search_three_char_uses_fts(self):
        result = lookup.search(self.conn, "compression")
        self.assertGreaterEqual(len(result["corpus"]), 1)
        self.assertTrue(
            any("compression" in hit["snippet"].lower() for hit in result["corpus"])
        )

    def test_matrix_route_sorts_by_workflow_step(self):
        routes = lookup.matrix_route(self.conn, "材质 场景")
        self.assertEqual({route["id"] for route in routes}, {"mini-scene", "mini-material"})
        steps = [route["workflow_step"] for route in routes]
        self.assertEqual(steps[0], 1)
        self.assertIsNone(steps[-1])  # 无步骤条目排在最后

    def test_matrix_route_chinese_keyword(self):
        routes = lookup.matrix_route(self.conn, "降面")
        self.assertEqual(routes[0]["id"], "mini-export")
        self.assertEqual(routes[0]["workflow_step"], 2)

    def test_validate_matrix_clean(self):
        self.assertEqual(lookup.validate_matrix(self.conn), [])

    def test_validate_matrix_reports_unresolved_refs(self):
        self.conn.execute(
            "INSERT INTO matrix_entries"
            " (id, task, keywords_json, skill, workflow_step, sources_json, position)"
            " VALUES ('broken', '坏引用', '[]', 'ghost-skill', '9', '[]', 99)"
        )
        errors = lookup.validate_matrix(self.conn)
        self.assertTrue(any("ghost-skill" in error for error in errors))
        self.assertTrue(any("workflow_step 9" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
