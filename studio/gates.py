"""studio 闸门：教程检查清单解析、gate 快照与阶段通过校验。

接口（后续任务按此消费）：
- parse_checklist(md_text) -> list[str]：`## 检查清单` 节内的 `- [ ]` 条目原文。
- build_gate(conn, step_id, repo_root=None) -> {"step_id", "items": [{"item","status"}]}。
  repo_root 省略时从 SQLite 库路径推断（studio/db/hub.sqlite → 仓库根）。
- validate_stage_pass(conn, stage_id, repo_root) -> (bool, list[str])：
  无 fail；pass+skip 覆盖全部 gate 项；skip 必须带理由；pass 项 evidence 必须存在。
  （预算校验在 Task 7 并入本函数。）
"""

import json
import sys
from pathlib import Path

# -I 隔离模式不把脚本目录加进 sys.path，自举 studio 目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

CHECKLIST_HEADING = "## 检查清单"
ITEM_PREFIXES = ("- [ ]", "* [ ]")


def parse_checklist(md_text: str) -> list[str]:
    """返回检查清单节的未勾选条目；无该节返回空列表。"""
    items = []
    in_section = False
    for line in md_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            if stripped.startswith(CHECKLIST_HEADING):
                in_section = True
                continue
            if in_section:
                break
            continue
        if not in_section:
            continue
        for prefix in ITEM_PREFIXES:
            if stripped.startswith(prefix):
                item = stripped[len(prefix) :].strip()
                if item:
                    items.append(item)
                break
    return items


def _repo_root_from_conn(conn) -> Path:
    row = conn.execute("PRAGMA database_list").fetchone()
    db_file = row[2] if row is not None and len(row) > 2 else ""
    if db_file:
        path = Path(db_file).resolve()
        if path.parent.name == "db" and path.parent.parent.name == "studio":
            return path.parents[2]
    return Path.cwd()


def _tutorial_file(conn, tutorial: str | None, repo_root: Path | None) -> Path | None:
    if not tutorial:
        return None
    candidate = Path(tutorial)
    if candidate.is_absolute():
        return candidate
    root = Path(repo_root) if repo_root is not None else _repo_root_from_conn(conn)
    for path in (root / tutorial, root / "resource-hub" / tutorial.removeprefix("./")):
        if path.exists():
            return path
    return root / tutorial


def build_gate(conn, step_id: str, repo_root: Path | None = None) -> dict:
    """从教程检查清单快照开阶段检查单；无清单/教程缺失时明确报错，不静默开空闸。"""
    step = conn.execute(
        "SELECT id, tutorial_path FROM workflow_steps WHERE id = ?", (step_id,)
    ).fetchone()
    if step is None:
        raise ValueError(f"工作流步骤不存在: {step_id}")
    if not step["tutorial_path"]:
        raise ValueError(f"步骤 {step_id} 未配置教程，无法开阶段")

    tutorial = _tutorial_file(conn, step["tutorial_path"], repo_root)
    if tutorial is None or not tutorial.exists():
        raise FileNotFoundError(f"教程文件不存在: {tutorial}")
    items = parse_checklist(tutorial.read_text(encoding="utf-8"))
    if not items:
        raise ValueError(f"教程缺少可验收的检查清单项: {step_id}")
    return {
        "step_id": step_id,
        "items": [{"item": item, "status": "pending"} for item in items],
    }


def evidence_path(repo_root: Path, evidence_rel_path: str | None) -> Path | None:
    """evidence 必须是仓库内的相对路径且指向真实文件；否则返回 None。"""
    if not evidence_rel_path:
        return None
    raw = Path(evidence_rel_path)
    if raw.is_absolute():
        return None
    root = Path(repo_root).resolve()
    candidate = (root / raw).resolve()
    if not candidate.is_relative_to(root):
        return None
    return candidate if candidate.is_file() else None


def _evidence_exists(repo_root: Path, evidence_rel_path: str | None) -> bool:
    return evidence_path(repo_root, evidence_rel_path) is not None


def latest_asset_versions(conn, stage_id: str) -> list:
    """项目内全部资产的最新版本（每资产取 version 最大者），预算校验按项目作用域。"""
    stage = conn.execute("SELECT project_id FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if stage is None:
        return []
    rows = conn.execute(
        "SELECT a.id AS asset_id, a.name AS asset_name, a.stage_id AS asset_stage_id,"
        " v.id AS version_id, v.version, v.tris, v.budget_slot"
        " FROM assets a JOIN asset_versions v ON v.asset_id = a.id"
        " WHERE a.project_id = ? AND v.tris IS NOT NULL"
        " ORDER BY a.id, v.version",
        (stage["project_id"],),
    ).fetchall()
    latest = {}
    for row in rows:
        latest[row["asset_id"]] = row
    return list(latest.values())


def budget_violations(conn, stage_id: str) -> list[dict]:
    """返回本阶段最新资产版本中超出项目预算区间的清单。"""
    stage = conn.execute("SELECT project_id FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if stage is None:
        return []
    project = conn.execute(
        "SELECT budgets_json FROM projects WHERE id = ?", (stage["project_id"],)
    ).fetchone()
    if project is None or not project["budgets_json"]:
        return []

    budgets = json.loads(project["budgets_json"])
    violations = []
    for row in latest_asset_versions(conn, stage_id):
        slot = row["budget_slot"] or "tris_main"
        interval = budgets.get(slot)
        if not (isinstance(interval, list) and len(interval) == 2):
            continue
        low, high = interval
        if not low <= row["tris"] <= high:
            violations.append(
                {
                    "asset_id": row["asset_id"],
                    "asset_name": row["asset_name"],
                    "version_id": row["version_id"],
                    "version": row["version"],
                    "tris": row["tris"],
                    "budget_slot": slot,
                    "interval": [low, high],
                }
            )
    return violations


def validate_stage_pass(
    conn, stage_id: str, repo_root: Path, require_active: bool = True
) -> tuple[bool, list[str]]:
    """硬校验阶段能否放行，返回 (是否通过, 违规原因列表)。

    require_active=False 供 project_done 复核已 passed 阶段（evidence 与预算仍硬校验）。
    """
    stage = conn.execute("SELECT * FROM stages WHERE id = ?", (stage_id,)).fetchone()
    if stage is None:
        return False, [f"阶段不存在: {stage_id}"]
    if require_active and stage["status"] != "active":
        return False, [f"阶段状态为 {stage['status']}，只有 active 阶段可验收"]
    if stage["gate_json"] is None:
        return False, ["阶段未启动：gate 快照为空"]

    gate = json.loads(stage["gate_json"])
    items = [entry["item"] for entry in gate.get("items", [])]
    if not items:
        return False, [f"gate 为空：阶段 {stage_id} 没有可验收的检查项"]

    records = conn.execute(
        "SELECT * FROM acceptance_records WHERE stage_id = ? ORDER BY id", (stage_id,)
    ).fetchall()
    latest = {record["item"]: record for record in records}

    reasons = []
    for item in items:
        record = latest.get(item)
        if record is None:
            reasons.append(f"未验收: {item}")
            continue
        if record["result"] == "fail":
            detail = record["detail"] or "无明细"
            reasons.append(f"验收失败: {item}（{detail}）")
        elif record["result"] == "pass" and not _evidence_exists(repo_root, record["evidence_rel_path"]):
            reasons.append(f"pass 缺证据或证据不是仓库内文件: {item}")
        elif record["result"] == "skip" and not (record["detail"] or "").strip():
            reasons.append(f"skip 缺理由: {item}")

    for violation in budget_violations(conn, stage_id):
        reasons.append(
            f"预算超标: {violation['asset_name']} tris={violation['tris']}"
            f" 不在 {violation['budget_slot']} {violation['interval']}"
        )

    return (not reasons, reasons)
