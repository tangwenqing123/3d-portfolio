# -*- coding: utf-8 -*-
"""RED: CLI 扫描命令应在临时目录上产出 inventory。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


class CliTest(unittest.TestCase):
    def test_scan_writes_inventory_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "白膜接单"
            task = root / "2026-12-5" / "7713887831764553535"
            task.mkdir(parents=True)
            (task / "7713887831764553535.txt").write_text("<image>\n<image>\n", encoding="utf-8")
            (task / "ScreenShot_2026-12-05_084046_596.png").write_bytes(b"png")
            out = Path(td) / "inventory.json"

            proc = subprocess.run(
                [sys.executable, "-m", "bpipeline", "scan", "--root", str(root), "--out", str(out)],
                cwd=PROJECT, capture_output=True, text=True, encoding="utf-8",
            )

            self.assertEqual(0, proc.returncode, proc.stderr)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(1, data["total"])
            self.assertEqual("materials", data["tasks"][0]["state"])


if __name__ == "__main__":
    unittest.main()
