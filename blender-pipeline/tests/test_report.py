# -*- coding: utf-8 -*-
"""RED: 状态报告应给出可读的总览与逐题表。"""
import tempfile
import unittest
from pathlib import Path

from bpipeline.model import Task
from bpipeline.report import summarize, render_status_markdown


def make_task(task_id, state, grade=None):
    return Task(id=task_id, path=Path(f"/tmp/{task_id}"), group="2026-12-5",
                state=state, grade=grade, title="示例")


class ReportTest(unittest.TestCase):
    def test_summarize_counts_states_and_groups(self):
        tasks = [
            make_task("1", "complete", "0"),
            make_task("2", "materials"),
            make_task("3", "materials"),
        ]
        summary = summarize(tasks)
        self.assertEqual(3, summary["total"])
        self.assertEqual(1, summary["by_state"]["complete"])
        self.assertEqual(2, summary["by_state"]["materials"])
        self.assertEqual(1, summary["by_grade"]["0"])

    def test_markdown_contains_state_table_and_task_rows(self):
        tasks = [make_task("7713887831764553535", "materials")]
        md = render_status_markdown(summarize(tasks))
        self.assertIn("| 状态 | 数量 |", md)
        self.assertIn("7713887831764553535", md)
        self.assertIn("materials", md)


if __name__ == "__main__":
    unittest.main()
