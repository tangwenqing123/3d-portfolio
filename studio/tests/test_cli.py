"""studio CLI 测试：JSON 输出、退出码 2 错误路径、命令覆盖。

运行（仓库根，隔离模式）：
    python -I -m unittest discover -s studio/tests -p test_cli.py -v
"""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# -I 隔离模式不把脚本目录/cwd 加进 sys.path，自举 studio 目录供 import。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cli

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mini"


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio_cli_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        data_dir = self.repo / "resource-hub" / "data"
        data_dir.mkdir(parents=True)
        for name in ("resources", "skills", "workflow", "matrix"):
            shutil.copy(FIXTURES / f"{name}.json", data_dir / f"{name}.json")
        for md in (FIXTURES / "tutorials").glob("*.md"):
            dst = self.repo / "resource-hub" / "content" / "workflow" / md.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(md, dst)
        self.db = self.repo / "studio" / "db" / "hub.sqlite"

    def _run(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(["--repo-root", str(self.repo), "--db", str(self.db), *argv])
        return rc, out.getvalue(), err.getvalue()

    def _json_out(self, *argv):
        rc, out, err = self._run(*argv)
        self.assertEqual(rc, 0, err)
        return json.loads(out)

    def test_ingest_outputs_counts(self):
        result = self._json_out("ingest")
        self.assertIn("counts", result)
        self.assertEqual(result["counts"]["resources"], 3)
        self.assertEqual(result["counts"]["workflow_steps"], 2)

    def test_search_outputs_four_sections(self):
        self._json_out("ingest")
        result = self._json_out("search", "材质")
        self.assertEqual(set(result), {"corpus", "resources", "skills", "matrix"})
        self.assertGreaterEqual(len(result["corpus"]), 1)
        self.assertTrue(result["corpus"][0]["source_path"])

    def test_matrix_route_outputs_list(self):
        self._json_out("ingest")
        routes = self._json_out("matrix", "降面")
        self.assertEqual(routes[0]["id"], "mini-export")

    def test_project_new_and_stage_flow_error_paths(self):
        self._json_out("ingest")
        project = self._json_out(
            "project", "new", "demo", "--title", "演示", "--brief", "studio/projects/demo/brief.md"
        )
        self.assertEqual(project["id"], "demo")

        started = self._json_out("stage", "start", "--project", "demo", "--number", "1")
        self.assertEqual(started["status"], "active")

        rc, out, err = self._run("stage", "pass", "--project", "demo", "--number", "1")
        self.assertEqual(rc, 2)
        self.assertEqual(out, "")
        error = json.loads(err)
        self.assertIn("error", error)
        self.assertIn("未验收", error["error"])

    def test_project_status_and_decide(self):
        self._json_out("ingest")
        self._json_out("project", "new", "demo")
        self._json_out("stage", "start", "--project", "demo", "--number", "1")
        self._json_out(
            "decide", "--project", "demo", "--topic", "compression", "--choice", "draco",
            "--reason", "体积优先", "--sources", '["external/threejs/llms-full.txt"]',
        )
        status = self._json_out("project", "status", "demo")
        self.assertEqual(status["id"], "demo")
        self.assertEqual(status["decisions"], 1)

    def test_cli_stdout_is_utf8_under_isolated_mode(self):
        # -I 会忽略 PYTHONIOENCODING；CLI 必须自行把重定向流设为 UTF-8。
        self._json_out("ingest")
        cli_path = Path(__file__).resolve().parents[1] / "cli.py"
        out_path = self.tmp / "utf8.json"
        with out_path.open("wb") as handle:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(cli_path),
                    "--repo-root",
                    str(self.repo),
                    "--db",
                    str(self.db),
                    "project",
                    "new",
                    "utf8demo",
                    "--title",
                    "中文标题",
                ],
                stdout=handle,
                stderr=subprocess.PIPE,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace"))
        text = out_path.read_bytes().decode("utf-8")  # 非 UTF-8 会在这里抛 UnicodeDecodeError
        self.assertIn("中文标题", text)


if __name__ == "__main__":
    unittest.main()
