# -*- coding: utf-8 -*-
"""状态汇总与 Markdown 报告。"""
from collections import Counter
from datetime import datetime

from .model import Task

STATE_LABELS = {
    "complete": "已完成",
    "review_partial": "待复核",
    "in_progress": "制作中",
    "materials": "仅有材料",
    "prompt_only": "仅有 Prompt",
    "empty": "空目录",
}


def summarize(tasks: list[Task]) -> dict:
    by_state = Counter(t.state for t in tasks)
    by_group = Counter(t.group for t in tasks)
    by_grade = Counter(t.grade for t in tasks if t.grade is not None)
    return {
        "total": len(tasks),
        "by_state": dict(by_state),
        "by_group": dict(by_group),
        "by_grade": dict(by_grade),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tasks": [t.to_dict() for t in tasks],
    }


def render_status_markdown(summary: dict) -> str:
    lines = [
        "# 白膜接单产线状态",
        "",
        f"生成时间：{summary['generated_at']}　总计：{summary['total']} 题",
        "",
        "## 状态总览",
        "",
        "| 状态 | 数量 |",
        "|---|---|",
    ]
    for state, count in summary["by_state"].items():
        lines.append(f"| {state} | {count} |")

    lines += ["", "## 分组", "", "| 分组 | 数量 |", "|---|---|"]
    for group, count in summary["by_group"].items():
        lines.append(f"| {group or '(根)'} | {count} |")

    lines += [
        "",
        "## 逐题状态",
        "",
        "| 分组 | 题号 | 状态 | 参考视图 | 截图 | 工程 | 重渲图 | 总评 | 标题 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for t in summary["tasks"]:
        lines.append(
            f"| {t['group']} | {t['id']} | {t['state']} | {t['ref_views']} | "
            f"{t['screenshots']} | {len(t['blends'])} | {t['shots']} | "
            f"{t['grade'] or '-'} | {t['title'] or '-'} |"
        )

    if summary["by_grade"]:
        lines += ["", "## 总评分布", "", "| 总评 | 数量 |", "|---|---|"]
        for grade, count in summary["by_grade"].items():
            lines.append(f"| {grade} | {count} |")

    return "\n".join(lines) + "\n"
