"""studio schema + hub 建库助手测试。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_schema.py -v
"""

import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

# -I 隔离模式不把脚本目录/cwd 加进 sys.path，自举 studio 目录供 import hub。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hub

# 18 张表：静态层 10 + 运行层 8（不含 sqlite 内部表；FTS shadow 表名不在此列）。
EXPECTED_TABLES = {
    # 静态层
    "resource_categories",
    "resources",
    "skill_packs",
    "skills",
    "workflow_steps",
    "workflow_points",
    "matrix_entries",
    "corpus_docs",
    "corpus_chunks",
    "corpus_fts",
    # 运行层
    "projects",
    "stages",
    "tasks",
    "assets",
    "asset_versions",
    "decisions",
    "acceptance_records",
    "events",
}


class SchemaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_hub_test_"))
        self.conn = hub.connect(self.tmp / "hub.sqlite")
        hub.init_db(self.conn)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _table_names(self):
        rows = self.conn.execute(
            "SELECT name FROM sqlite_master"
            " WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        return {row["name"] for row in rows}

    def test_connect_creates_parent_dir_and_sets_defaults(self):
        # 接口契约：row_factory=Row、PRAGMA foreign_keys=ON、父目录自动创建。
        conn = hub.connect(self.tmp / "sub" / "dir" / "nested.sqlite")
        try:
            self.assertIs(conn.row_factory, sqlite3.Row)
            fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            self.assertEqual(fk, 1)
            self.assertTrue((self.tmp / "sub" / "dir" / "nested.sqlite").exists())
        finally:
            conn.close()

    def test_init_db_creates_all_18_tables(self):
        # 只断言 18 个名字全部在集合中（FTS shadow 表不计入）。
        missing = EXPECTED_TABLES - self._table_names()
        self.assertEqual(missing, set())

    def test_init_db_is_idempotent(self):
        hub.init_db(self.conn)  # 第二次执行不得抛错
        self.assertEqual(EXPECTED_TABLES - self._table_names(), set())

    def test_stage_status_enum_rejects_invalid(self):
        # 合法前置行：project + workflow_step（foreign_keys=ON）。
        self.conn.execute(
            "INSERT INTO projects (id, name, status) VALUES ('p1', 'demo', 'planning')"
        )
        self.conn.execute(
            "INSERT INTO workflow_steps (id, number, title) VALUES ('step-1', 1, '检索')"
        )
        self.conn.execute(
            "INSERT INTO stages (id, project_id, step_id, number, status)"
            " VALUES ('s1', 'p1', 'step-1', 1, 'pending')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO stages (id, project_id, step_id, number, status)"
                " VALUES ('s2', 'p1', 'step-1', 2, 'bogus')"
            )

    def test_corpus_fts_is_fts5_trigram_vtable(self):
        row = self.conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='corpus_fts'"
        ).fetchone()
        self.assertIsNotNone(row)
        sql = row["sql"]
        self.assertIn("fts5", sql.lower())
        self.assertIn("tokenize='trigram'", sql)


if __name__ == "__main__":
    unittest.main()
