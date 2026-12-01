"""studio 运行层 API：立项、阶段推进、任务、决策与状态全景。

接口约定：
- 所有变更函数第一参为 conn，写 events，并在末尾调用 _refresh_manifest。
- project_new 恒建全部工作流阶段，再裁剪 skip_steps（只允许立项时），裁剪落 decisions。
- 预算采用固定五档词表；键超集 / 值型不符 → ValueError。

（Task 8 会把 _refresh_manifest 落盘为 projects/<name>/manifest.json。）
"""

import copy
import json
import re
import sys
from datetime import datetime
from pathlib import Path

# -I 隔离模式不把脚本目录加进 sys.path，自举 studio 目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import gates

BUDGET_DEFAULTS = {
    "tris_main": [5000, 50000],
    "tris_building": [2000, 20000],
    "tris_background": [0, 500],
    "texture_max": 2048,
    "compression": "draco",
}
COMPRESSION_CHOICES = ("draco", "meshopt", "none")
TRI_SLOTS = ("tris_main", "tris_building", "tris_background")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _log_event(conn, project_id: str | None, kind: str, detail: dict) -> None:
    conn.execute(
        "INSERT INTO events (project_id, kind, detail_json, created_at) VALUES (?, ?, ?, ?)",
        (project_id, kind, json.dumps(detail, ensure_ascii=False), _now()),
    )


def _refresh_manifest(conn, project_id: str) -> None:
    """状态迁移后的冷备份刷新；Task 8 实现写盘。"""
    return None


def _normalize_budgets(budgets: dict | None) -> dict:
    if budgets is None:
        budgets = {}
    if not isinstance(budgets, dict):
        raise ValueError("budgets 必须是对象")

    unknown = set(budgets) - set(BUDGET_DEFAULTS)
    if unknown:
        raise ValueError(f"未知预算键: {sorted(unknown)}")

    merged = copy.deepcopy(BUDGET_DEFAULTS)
    for key, value in budgets.items():
        if key in TRI_SLOTS:
            valid = (
                isinstance(value, (list, tuple))
                and len(value) == 2
                and all(isinstance(item, int) and not isinstance(item, bool) for item in value)
                and value[0] <= value[1]
            )
            if not valid:
                raise ValueError(f"预算 {key} 必须是 [min, max] 整数对")
            merged[key] = [value[0], value[1]]
        elif key == "texture_max":
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError("预算 texture_max 必须是正整数")
            merged[key] = value
        else:  # compression
            if value not in COMPRESSION_CHOICES:
                raise ValueError(f"预算 compression 必须是 {COMPRESSION_CHOICES} 之一")
            merged[key] = value
    return merged


def _step_numbers(conn) -> dict[int, str]:
    return {
        row["number"]: row["id"]
        for row in conn.execute("SELECT id, number FROM workflow_steps ORDER BY number").fetchall()
    }


def project_new(
    conn,
    name: str,
    title: str,
    brief_path: str,
    budgets: dict | None,
    skip_steps: dict | None = None,
) -> dict:
    if not name or not re.fullmatch(r"[\w.-]+", name):
        raise ValueError("项目名必须非空且只含字母/数字/中文/下划线/点/连字符")
    if conn.execute("SELECT 1 FROM projects WHERE name = ?", (name,)).fetchone():
        raise ValueError(f"项目已存在: {name}")

    normalized = _normalize_budgets(budgets)
    steps = _step_numbers(conn)
    if not steps:
        raise ValueError("静态层为空：请先 ingest 工作流步骤")

    skip = {}
    for number, reason in (skip_steps or {}).items():
        if isinstance(number, bool) or not isinstance(number, int) or number not in steps:
            raise ValueError(f"skip 步骤不存在: {number}")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"skip 步骤 {number} 必须带裁剪理由")
        skip[number] = reason.strip()

    now = _now()
    conn.execute(
        "INSERT INTO projects"
        " (id, name, title, brief_path, status, budgets_json, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, 'planning', ?, ?, ?)",
        (name, name, title, brief_path, json.dumps(normalized, ensure_ascii=False), now, now),
    )
    for number, step_id in steps.items():
        conn.execute(
            "INSERT INTO stages (id, project_id, step_id, number, status, gate_json)"
            " VALUES (?, ?, ?, ?, 'pending', NULL)",
            (f"{name}-step-{number}", name, step_id, number),
        )

    for number, reason in skip.items():
        conn.execute("DELETE FROM stages WHERE id = ?", (f"{name}-step-{number}",))
        conn.execute(
            "INSERT INTO decisions (project_id, topic, choice, reason, created_at)"
            " VALUES (?, 'stage_skip', ?, ?, ?)",
            (name, str(number), reason, now),
        )

    _log_event(conn, name, "project_new", {"skip_steps": skip, "budgets": normalized})
    _refresh_manifest(conn, name)
    return {
        "id": name,
        "name": name,
        "title": title,
        "status": "planning",
        "budgets": normalized,
        "stages": len(steps) - len(skip),
    }


def stage_start(conn, project_id: str, number: int) -> dict:
    stage = conn.execute(
        "SELECT * FROM stages WHERE project_id = ? AND number = ?", (project_id, number)
    ).fetchone()
    if stage is None:
        raise ValueError(f"阶段不存在: {project_id} step {number}")
    if stage["status"] in ("passed", "blocked"):
        raise ValueError(f"阶段 {stage['id']} 已处于 {stage['status']}，不能重新启动")

    gate = gates.build_gate(conn, stage["step_id"])
    now = _now()
    conn.execute(
        "UPDATE stages SET status = 'active', gate_json = ?,"
        " started_at = COALESCE(started_at, ?), passed_at = NULL WHERE id = ?",
        (json.dumps(gate, ensure_ascii=False), now, stage["id"]),
    )
    conn.execute(
        "UPDATE projects SET status = 'active', updated_at = ?"
        " WHERE id = ? AND status = 'planning'",
        (now, project_id),
    )
    _log_event(conn, project_id, "stage_start", {"stage_id": stage["id"], "number": number})
    _refresh_manifest(conn, project_id)
    return {
        "id": stage["id"],
        "project_id": project_id,
        "number": number,
        "status": "active",
        "gate_items": len(gate["items"]),
    }


def task_add(conn, stage_id: str, title: str, detail: str = "") -> dict:
    stage = conn.execute("SELECT id, project_id FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if stage is None:
        raise ValueError(f"阶段不存在: {stage_id}")
    if not title or not title.strip():
        raise ValueError("任务标题不能为空")

    ord_ = conn.execute(
        "SELECT COALESCE(MAX(ord), 0) + 1 FROM tasks WHERE stage_id = ?", (stage_id,)
    ).fetchone()[0]
    cursor = conn.execute(
        "INSERT INTO tasks (stage_id, title, detail, status, ord)"
        " VALUES (?, ?, ?, 'pending', ?)",
        (stage_id, title.strip(), detail, ord_),
    )
    _log_event(conn, stage["project_id"], "task_add", {"stage_id": stage_id, "title": title})
    _refresh_manifest(conn, stage["project_id"])
    return {"id": cursor.lastrowid, "stage_id": stage_id, "title": title, "status": "pending"}


def decide(
    conn,
    project_id: str,
    topic: str,
    choice: str,
    reason: str,
    sources: list | None = None,
    skill_used: str | None = None,
) -> dict:
    if conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
        raise ValueError(f"项目不存在: {project_id}")
    if not topic or not choice or not reason:
        raise ValueError("决策的 topic / choice / reason 均不能为空")

    cursor = conn.execute(
        "INSERT INTO decisions"
        " (project_id, topic, choice, reason, sources_json, skill_used, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            project_id,
            topic,
            choice,
            reason,
            json.dumps(sources or [], ensure_ascii=False),
            skill_used,
            _now(),
        ),
    )
    _log_event(conn, project_id, "decide", {"decision_id": cursor.lastrowid, "topic": topic})
    _refresh_manifest(conn, project_id)
    return {
        "id": cursor.lastrowid,
        "project_id": project_id,
        "topic": topic,
        "choice": choice,
        "sources": sources or [],
        "skill_used": skill_used,
    }


def project_status(conn, project_id: str) -> dict:
    project = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if project is None:
        raise ValueError(f"项目不存在: {project_id}")

    stages = []
    acceptance_total = {"pass": 0, "fail": 0, "skip": 0}
    for stage in conn.execute(
        "SELECT id, number, step_id, status FROM stages"
        " WHERE project_id = ? ORDER BY number",
        (project_id,),
    ).fetchall():
        acceptance = {"pass": 0, "fail": 0, "skip": 0}
        for row in conn.execute(
            "SELECT result, COUNT(*) AS n FROM acceptance_records"
            " WHERE stage_id = ? GROUP BY result",
            (stage["id"],),
        ).fetchall():
            acceptance[row["result"]] = row["n"]
            acceptance_total[row["result"]] += row["n"]
        tasks = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE stage_id = ?", (stage["id"],)
        ).fetchone()[0]
        stages.append(
            {
                "id": stage["id"],
                "number": stage["number"],
                "step_id": stage["step_id"],
                "status": stage["status"],
                "acceptance": acceptance,
                "tasks": tasks,
            }
        )

    return {
        "id": project["id"],
        "name": project["name"],
        "title": project["title"],
        "status": project["status"],
        "budgets": json.loads(project["budgets_json"] or "{}"),
        "stages": stages,
        "decisions": conn.execute(
            "SELECT COUNT(*) FROM decisions WHERE project_id = ?", (project_id,)
        ).fetchone()[0],
        "acceptance": acceptance_total,
    }
