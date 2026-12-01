"""studio 运行层 API：立项、阶段推进、任务、决策与状态全景。

接口约定：
- 所有变更函数第一参为 conn，写 events，并在末尾调用 _refresh_manifest。
- project_new 恒建全部工作流阶段，再裁剪 skip_steps（只允许立项时），裁剪落 decisions。
- 预算采用固定五档词表；键超集 / 值型不符 → ValueError。

（Task 8 会把 _refresh_manifest 落盘为 projects/<name>/manifest.json。）
"""

import copy
import json
import os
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
ASSET_KINDS = ("model", "texture", "glb", "scene", "page", "screenshot", "doc", "data")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _log_event(conn, project_id: str | None, kind: str, detail: dict) -> None:
    conn.execute(
        "INSERT INTO events (project_id, kind, detail_json, created_at) VALUES (?, ?, ?, ?)",
        (project_id, kind, json.dumps(detail, ensure_ascii=False), _now()),
    )


def write_manifest(conn, project_id: str) -> Path:
    """把项目运行层全景写入 studio/projects/<name>/manifest.json（人可读冷备份）。"""
    project = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if project is None:
        raise ValueError(f"项目不存在: {project_id}")

    stages = []
    for stage in conn.execute(
        "SELECT * FROM stages WHERE project_id = ? ORDER BY number", (project_id,)
    ).fetchall():
        acceptance = [
            {
                "id": row["id"],
                "item": row["item"],
                "result": row["result"],
                "evidence_rel_path": row["evidence_rel_path"],
                "detail": row["detail"],
                "checked_at": row["checked_at"],
            }
            for row in conn.execute(
                "SELECT * FROM acceptance_records WHERE stage_id = ? ORDER BY id",
                (stage["id"],),
            ).fetchall()
        ]
        tasks = [
            {
                "id": row["id"],
                "title": row["title"],
                "detail": row["detail"],
                "status": row["status"],
                "ord": row["ord"],
            }
            for row in conn.execute(
                "SELECT * FROM tasks WHERE stage_id = ? ORDER BY ord", (stage["id"],)
            ).fetchall()
        ]
        stages.append(
            {
                "id": stage["id"],
                "number": stage["number"],
                "step_id": stage["step_id"],
                "status": stage["status"],
                "gate": json.loads(stage["gate_json"]) if stage["gate_json"] else None,
                "started_at": stage["started_at"],
                "passed_at": stage["passed_at"],
                "acceptance": acceptance,
                "tasks": tasks,
            }
        )

    decisions = [
        {
            "id": row["id"],
            "topic": row["topic"],
            "choice": row["choice"],
            "reason": row["reason"],
            "sources": json.loads(row["sources_json"] or "[]"),
            "skill_used": row["skill_used"],
            "created_at": row["created_at"],
        }
        for row in conn.execute(
            "SELECT * FROM decisions WHERE project_id = ? ORDER BY id", (project_id,)
        ).fetchall()
    ]

    assets = []
    for asset in conn.execute(
        "SELECT * FROM assets WHERE project_id = ? ORDER BY id", (project_id,)
    ).fetchall():
        versions = [
            {
                "id": row["id"],
                "version": row["version"],
                "rel_path": row["rel_path"],
                "bytes": row["bytes"],
                "tris": row["tris"],
                "budget_slot": row["budget_slot"],
                "meta": json.loads(row["meta_json"] or "{}"),
                "decision_id": row["decision_id"],
                "created_at": row["created_at"],
            }
            for row in conn.execute(
                "SELECT * FROM asset_versions WHERE asset_id = ? ORDER BY version", (asset["id"],)
            ).fetchall()
        ]
        assets.append(
            {
                "id": asset["id"],
                "stage_id": asset["stage_id"],
                "kind": asset["kind"],
                "name": asset["name"],
                "rel_path": asset["rel_path"],
                "note": asset["note"],
                "versions": versions,
            }
        )

    done_event = conn.execute(
        "SELECT detail_json FROM events WHERE project_id = ? AND kind = 'project_done'"
        " ORDER BY id DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    approved_by = (
        json.loads(done_event["detail_json"]).get("approved_by") if done_event else None
    )
    events = [
        {
            "id": row["id"],
            "kind": row["kind"],
            "detail": json.loads(row["detail_json"] or "{}"),
            "created_at": row["created_at"],
        }
        for row in conn.execute(
            "SELECT * FROM events WHERE project_id = ? ORDER BY id", (project_id,)
        ).fetchall()
    ]

    manifest = {
        "project": {
            "id": project["id"],
            "name": project["name"],
            "title": project["title"],
            "status": project["status"],
            "brief_path": project["brief_path"],
            "budgets": json.loads(project["budgets_json"] or "{}"),
            "approved_by": approved_by,
            "created_at": project["created_at"],
            "updated_at": project["updated_at"],
        },
        "stages": stages,
        "decisions": decisions,
        "assets": assets,
        "events": events,
        "generated_at": _now(),
    }

    path = (
        gates._repo_root_from_conn(conn)
        / "studio"
        / "projects"
        / project["name"]
        / "manifest.json"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(path.name + ".tmp")
    tmp_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp_path, path)
    return path


def _refresh_manifest(conn, project_id: str) -> None:
    """状态迁移后的冷备份刷新；写盘失败不阻塞主操作，仅记事件。"""
    try:
        write_manifest(conn, project_id)
    except Exception as exc:  # noqa: BLE001 - 冷备份失败不能回滚主操作
        try:
            _log_event(conn, project_id, "manifest_error", {"error": str(exc)})
        except Exception:
            pass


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
    if name in (".", "..") or Path(name).name != name:
        raise ValueError("项目名不能是路径片段")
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
    if stage["status"] == "active":
        # 重启 active 阶段 = 新快照 + 重新验收；旧的记录不得与新 gate 混淆。
        conn.execute("DELETE FROM acceptance_records WHERE stage_id = ?", (stage["id"],))
        _log_event(conn, project_id, "stage_restart", {"stage_id": stage["id"]})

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

    decisions_detail = [
        {
            "id": row["id"],
            "topic": row["topic"],
            "choice": row["choice"],
            "reason": row["reason"],
            "sources": json.loads(row["sources_json"] or "[]"),
            "skill_used": row["skill_used"],
            "created_at": row["created_at"],
        }
        for row in conn.execute(
            "SELECT * FROM decisions WHERE project_id = ? ORDER BY id", (project_id,)
        ).fetchall()
    ]

    assets = []
    for asset in conn.execute(
        "SELECT id, stage_id, kind, name, rel_path, note FROM assets"
        " WHERE project_id = ? ORDER BY id",
        (project_id,),
    ).fetchall():
        versions = [
            {
                "version": row["version"],
                "rel_path": row["rel_path"],
                "bytes": row["bytes"],
                "tris": row["tris"],
                "budget_slot": row["budget_slot"],
                "decision_id": row["decision_id"],
            }
            for row in conn.execute(
                "SELECT * FROM asset_versions WHERE asset_id = ? ORDER BY version",
                (asset["id"],),
            ).fetchall()
        ]
        assets.append({**dict(asset), "versions": versions})

    acceptance_records = [
        {
            "stage_id": row["stage_id"],
            "item": row["item"],
            "result": row["result"],
            "evidence_rel_path": row["evidence_rel_path"],
            "detail": row["detail"],
            "checked_at": row["checked_at"],
        }
        for row in conn.execute(
            "SELECT r.* FROM acceptance_records r JOIN stages s ON s.id = r.stage_id"
            " WHERE s.project_id = ? ORDER BY r.id",
            (project_id,),
        ).fetchall()
    ]

    return {
        "id": project["id"],
        "name": project["name"],
        "title": project["title"],
        "status": project["status"],
        "budgets": json.loads(project["budgets_json"] or "{}"),
        "stages": stages,
        "decisions": len(decisions_detail),
        "decisions_detail": decisions_detail,
        "assets": assets,
        "acceptance": acceptance_total,
        "acceptance_records": acceptance_records,
    }


# ------------------------------------------------------------------ 验收与产物


def _root(conn, repo_root=None) -> Path:
    return Path(repo_root) if repo_root is not None else gates._repo_root_from_conn(conn)


def _set_gate_item_status(conn, stage_id: str, item: str, status: str) -> None:
    row = conn.execute("SELECT gate_json FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if row is None or row["gate_json"] is None:
        return
    gate = json.loads(row["gate_json"])
    for entry in gate.get("items", []):
        if entry["item"] == item:
            entry["status"] = status
    conn.execute(
        "UPDATE stages SET gate_json = ? WHERE id = ?",
        (json.dumps(gate, ensure_ascii=False), stage_id),
    )


def accept(
    conn,
    stage_id: str,
    item_sub: str,
    result: str,
    evidence: str | None = None,
    detail: str | None = None,
    repo_root: Path | None = None,
) -> dict:
    """按 item_sub 子串唯一匹配 gate 项，写入验收记录并回写 gate 状态。"""
    if result not in ("pass", "fail", "skip"):
        raise ValueError(f"验收结果必须是 pass/fail/skip: {result}")

    stage = conn.execute("SELECT * FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if stage is None:
        raise ValueError(f"阶段不存在: {stage_id}")
    if stage["status"] != "active":
        raise ValueError(f"阶段 {stage_id} 状态为 {stage['status']}，只有 active 阶段可验收")
    if stage["gate_json"] is None:
        raise ValueError(f"阶段 {stage_id} 尚未启动（gate 快照为空）")

    gate = json.loads(stage["gate_json"])
    matches = [entry["item"] for entry in gate.get("items", []) if item_sub in entry["item"]]
    if not matches:
        raise ValueError(f"检查项未找到: {item_sub}")
    if len(matches) > 1:
        raise ValueError(f"检查项多义: {item_sub} → 候选 {matches}")
    item = matches[0]

    if result == "pass":
        if not evidence:
            raise ValueError("pass 必须带 evidence 文件路径")
        if gates.evidence_path(_root(conn, repo_root), evidence) is None:
            raise ValueError(f"evidence 必须是仓库内存在的文件（相对路径）: {evidence}")
    elif result in ("fail", "skip") and not (detail or "").strip():
        raise ValueError(f"{result} 必须带 detail 说明")

    now = _now()
    cursor = conn.execute(
        "INSERT INTO acceptance_records"
        " (stage_id, item, result, evidence_rel_path, detail, checked_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (stage_id, item, result, evidence, detail, now),
    )
    _set_gate_item_status(conn, stage_id, item, result)
    project_id = conn.execute(
        "SELECT project_id FROM stages WHERE id = ?", (stage_id,)
    ).fetchone()[0]
    _log_event(
        conn,
        project_id,
        "accept",
        {"stage_id": stage_id, "item": item, "result": result, "evidence": evidence},
    )
    _refresh_manifest(conn, project_id)
    return {
        "id": cursor.lastrowid,
        "stage_id": stage_id,
        "item": item,
        "result": result,
        "evidence": evidence,
        "detail": detail,
    }


def asset_add(
    conn,
    project_id: str,
    kind: str,
    name: str,
    rel_path: str,
    stage_id: str | None = None,
    note: str = "",
) -> dict:
    if kind not in ASSET_KINDS:
        raise ValueError(f"资产类型必须是 {ASSET_KINDS} 之一: {kind}")
    if conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
        raise ValueError(f"项目不存在: {project_id}")
    if stage_id is not None:
        stage = conn.execute(
            "SELECT project_id FROM stages WHERE id = ?", (stage_id,)
        ).fetchone()
        if stage is None or stage["project_id"] != project_id:
            raise ValueError(f"阶段不属于该项目: {stage_id}")

    cursor = conn.execute(
        "INSERT INTO assets (project_id, stage_id, kind, name, rel_path, note)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (project_id, stage_id, kind, name, rel_path, note),
    )
    _log_event(
        conn, project_id, "asset_add", {"asset_id": cursor.lastrowid, "kind": kind, "rel_path": rel_path}
    )
    _refresh_manifest(conn, project_id)
    return {
        "id": cursor.lastrowid,
        "project_id": project_id,
        "stage_id": stage_id,
        "kind": kind,
        "name": name,
        "rel_path": rel_path,
        "note": note,
    }


def asset_version_add(
    conn,
    asset_id: int,
    rel_path: str,
    tris: int | None = None,
    budget_slot: str = "tris_main",
    meta: dict | None = None,
    decision_id: int | None = None,
    repo_root: Path | None = None,
) -> dict:
    asset = conn.execute(
        "SELECT id, project_id, kind FROM assets WHERE id = ?", (asset_id,)
    ).fetchone()
    if asset is None:
        raise ValueError(f"资产不存在: {asset_id}")
    if asset["kind"] in ("model", "glb") and tris is None:
        raise ValueError(f"{asset['kind']} 资产版本必须记录实测 tris")
    if budget_slot not in TRI_SLOTS:
        raise ValueError(f"budget_slot 必须是 {TRI_SLOTS} 之一: {budget_slot}")
    if tris is not None and (isinstance(tris, bool) or not isinstance(tris, int) or tris < 0):
        raise ValueError(f"tris 必须是非负整数: {tris}")

    path = Path(rel_path)
    full_path = path if path.is_absolute() else _root(conn, repo_root) / path
    if not full_path.exists():
        raise ValueError(f"产物文件不存在: {rel_path}")
    bytes_ = full_path.stat().st_size

    version = conn.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 FROM asset_versions WHERE asset_id = ?", (asset_id,)
    ).fetchone()[0]
    if decision_id is not None and conn.execute(
        "SELECT 1 FROM decisions WHERE id = ?", (decision_id,)
    ).fetchone() is None:
        raise ValueError(f"决策不存在: {decision_id}")

    cursor = conn.execute(
        "INSERT INTO asset_versions"
        " (asset_id, version, rel_path, bytes, tris, budget_slot, meta_json, decision_id, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            asset_id,
            version,
            rel_path,
            bytes_,
            tris,
            budget_slot,
            json.dumps(meta or {}, ensure_ascii=False),
            decision_id,
            _now(),
        ),
    )
    _log_event(
        conn,
        asset["project_id"],
        "asset_version_add",
        {"asset_id": asset_id, "version": version, "tris": tris, "bytes": bytes_},
    )
    _refresh_manifest(conn, asset["project_id"])
    return {
        "id": cursor.lastrowid,
        "asset_id": asset_id,
        "version": version,
        "rel_path": rel_path,
        "bytes": bytes_,
        "tris": tris,
        "budget_slot": budget_slot,
    }


def _budget_target(gate: dict) -> str:
    items = [entry["item"] for entry in gate.get("items", [])]
    for item in items:
        if "面数" in item or "预算" in item:
            return item
    return items[0] if items else "预算校验"


def stage_pass(conn, stage_id: str, repo_root: Path) -> dict:
    """预算超标时自动补 fail 记录并拒绝；全过则置 passed 并返回复核摘要。"""
    stage = conn.execute("SELECT * FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if stage is None:
        raise ValueError(f"阶段不存在: {stage_id}")
    if stage["status"] != "active":
        raise ValueError(f"阶段 {stage_id} 状态为 {stage['status']}，只有 active 阶段可验收")

    violations = gates.budget_violations(conn, stage_id)
    if violations:
        gate = json.loads(stage["gate_json"] or "{}")
        target = _budget_target(gate)
        now = _now()
        for violation in violations:
            detail = (
                f"实测 tris={violation['tris']}，预算 {violation['budget_slot']}"
                f"=[{violation['interval'][0]}, {violation['interval'][1]}]"
            )
            conn.execute(
                "INSERT INTO acceptance_records"
                " (stage_id, item, result, detail, checked_at)"
                " VALUES (?, ?, 'fail', ?, ?)",
                (stage_id, target, detail, now),
            )
        _set_gate_item_status(conn, stage_id, target, "fail")
        _log_event(
            conn,
            stage["project_id"],
            "budget_fail",
            {"stage_id": stage_id, "violations": violations},
        )

    ok, reasons = gates.validate_stage_pass(conn, stage_id, repo_root)
    if not ok:
        raise ValueError("阶段不能通过：" + "；".join(reasons))

    now = _now()
    conn.execute(
        "UPDATE stages SET status = 'passed', passed_at = ? WHERE id = ?", (now, stage_id)
    )
    _log_event(conn, stage["project_id"], "stage_pass", {"stage_id": stage_id})
    _refresh_manifest(conn, stage["project_id"])

    gate = json.loads(
        conn.execute("SELECT gate_json FROM stages WHERE id = ?", (stage_id,)).fetchone()[0]
    )
    records = conn.execute(
        "SELECT item, result, evidence_rel_path FROM acceptance_records"
        " WHERE stage_id = ? ORDER BY id",
        (stage_id,),
    ).fetchall()
    latest = {record["item"]: record for record in records}
    items = []
    for entry in gate.get("items", []):
        record = latest.get(entry["item"])
        items.append(
            {
                "item": entry["item"],
                "result": record["result"] if record else "missing",
                "evidence": record["evidence_rel_path"] if record else None,
            }
        )
    return {
        "stage_id": stage_id,
        "status": "passed",
        "passed_at": now,
        "items": items,
    }


def project_done(conn, project_id: str, approved_by: str, repo_root: Path | None = None) -> dict:
    if not (approved_by or "").strip():
        raise ValueError("project done 必须带 approved_by（人工批准记录）")
    if conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
        raise ValueError(f"项目不存在: {project_id}")

    stages = conn.execute(
        "SELECT id, status FROM stages WHERE project_id = ? ORDER BY number", (project_id,)
    ).fetchall()
    if not stages:
        raise ValueError("项目没有可验收阶段（全部被裁剪），不能 done")
    not_passed = [stage["id"] for stage in stages if stage["status"] != "passed"]
    if not_passed:
        raise ValueError(f"以下阶段未通过，项目不能 done: {not_passed}")

    # done 是最后一道闸：重新核验 evidence 与项目级预算，不信任历史 passed 状态。
    reasons = []
    root = _root(conn, repo_root)
    for stage in stages:
        ok, stage_reasons = gates.validate_stage_pass(
            conn, stage["id"], root, require_active=False
        )
        if not ok:
            reasons.append(f"{stage['id']}: " + "；".join(stage_reasons))
    if reasons:
        raise ValueError("项目不能 done：" + "；".join(reasons))

    conn.execute(
        "UPDATE projects SET status = 'done', updated_at = ? WHERE id = ?",
        (_now(), project_id),
    )
    _log_event(conn, project_id, "project_done", {"approved_by": approved_by.strip()})
    _refresh_manifest(conn, project_id)
    return {
        "id": project_id,
        "status": "done",
        "approved_by": approved_by.strip(),
        "stages": len(stages),
    }
