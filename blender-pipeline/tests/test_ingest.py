# -*- coding: utf-8 -*-
"""RED: 从 Xpert token 目录取三份工程副本，按体积命名并保留 sha。"""
import hashlib
import tempfile
import unittest
from pathlib import Path

from bpipeline.ingest import plan_ingest, apply_ingest


class IngestTest(unittest.TestCase):
    def test_plan_names_by_kb_and_records_sha(self):
        with tempfile.TemporaryDirectory() as td:
            token = Path(td) / "token"
            assets = token / "task-assets"
            assets.mkdir(parents=True)
            (assets / "aaa.blend").write_bytes(b"a" * 1024)
            (assets / "bbb.blend").write_bytes(b"b" * 2048)

            plan = plan_ingest(token, Path(td) / "task")

            self.assertEqual(2, len(plan))
            self.assertEqual("Z_1k.blend", plan[0]["file"])
            self.assertEqual("Z_2k.blend", plan[1]["file"])
            self.assertEqual(hashlib.sha256(b"a" * 1024).hexdigest()[:8],
                             plan[0]["sha8"])

    def test_apply_copies_files_and_writes_ingest_json(self):
        with tempfile.TemporaryDirectory() as td:
            token = Path(td) / "token"
            assets = token / "task-assets"
            assets.mkdir(parents=True)
            (assets / "aaa.blend").write_bytes(b"a" * 1024)
            task = Path(td) / "task"
            task.mkdir()

            apply_ingest(plan_ingest(token, task), task)

            self.assertTrue((task / "Z_1k.blend").exists())
            self.assertTrue((task / "_pipe" / "ingest.json").exists())


if __name__ == "__main__":
    unittest.main()
