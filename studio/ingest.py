"""studio 静态层摄取：resource-hub/data/*.json 四源 + 教程指纹。

接口（后续任务按此消费）：
- ingest_all(repo_root: Path, db_path: Path) -> dict
    {"counts": {table: n}, "changed": [source], "unchanged": [source], "seconds": float}
    source 为相对仓库根的路径；四源按其 sha256 比对 corpus_docs，未变则跳过解析。
"""

import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

# -I 隔离模式不把脚本目录加进 sys.path，自举 studio 目录供 import hub。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import hub

DATA_DIR = "resource-hub/data"
TUTORIAL_DIR = "resource-hub/content/workflow"
COUNT_TABLES = (
    "resource_categories",
    "resources",
    "skill_packs",
    "skills",
    "workflow_steps",
    "workflow_points",
    "matrix_entries",
    "corpus_docs",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mtime(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")


def _upsert(conn, sql: str, params: tuple) -> None:
    conn.execute(sql, params)


def _ingest_resources(conn, doc: dict) -> None:
    for cat_pos, cat in enumerate(doc.get("categories", [])):
        _upsert(
            conn,
            "INSERT INTO resource_categories (id, name, icon, position) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET name=excluded.name, icon=excluded.icon,"
            " position=excluded.position",
            (cat["id"], cat.get("name"), cat.get("icon"), cat_pos),
        )
        for item_pos, item in enumerate(cat.get("items", [])):
            _upsert(
                conn,
                "INSERT INTO resources (id, category_id, name, url, note, position)"
                " VALUES (?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET category_id=excluded.category_id,"
                " name=excluded.name, url=excluded.url, note=excluded.note,"
                " position=excluded.position",
                (
                    item["id"],
                    cat["id"],
                    item.get("name"),
                    item.get("url"),
                    item.get("desc"),
                    item_pos,
                ),
            )


def _ingest_skills(conn, doc: dict) -> None:
    for pack in doc.get("packs", []):
        _upsert(
            conn,
            "INSERT INTO skill_packs (id, name, subtitle, repo, url, tag)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET name=excluded.name, subtitle=excluded.subtitle,"
            " repo=excluded.repo, url=excluded.url, tag=excluded.tag",
            (
                pack["id"],
                pack.get("name"),
                pack.get("subtitle"),
                pack.get("repo"),
                pack.get("url"),
                pack.get("tag"),
            ),
        )
        for skill in pack.get("authored_skills", []):
            _upsert(
                conn,
                "INSERT INTO skills (id, pack_id, name, title, real_path, installed_path, bytes)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET pack_id=excluded.pack_id,"
                " name=excluded.name, title=excluded.title,"
                " real_path=COALESCE(excluded.real_path, skills.real_path),"
                " installed_path=COALESCE(excluded.installed_path, skills.installed_path),"
                " bytes=COALESCE(excluded.bytes, skills.bytes)",
                (
                    skill["id"],
                    pack["id"],
                    skill.get("name"),
                    skill.get("desc"),
                    skill.get("real_path"),
                    skill.get("installed_path"),
                    skill.get("bytes"),
                ),
            )


def _tutorial_path(repo_root: Path, tutorial: str | None) -> Path | None:
    if not tutorial:
        return None
    path = repo_root / "resource-hub" / tutorial.removeprefix("./")
    return path if path.exists() else None


def _ingest_workflow(conn, doc: dict, repo_root: Path) -> None:
    for step in doc.get("steps", []):
        tutorial = _tutorial_path(repo_root, step.get("tutorial"))
        tutorial_sha = _sha256(tutorial) if tutorial else None
        _upsert(
            conn,
            "INSERT INTO workflow_steps"
            " (id, number, title, goal, tutorial_path, tutorial_sha256)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET number=excluded.number,"
            " title=excluded.title, goal=excluded.goal,"
            " tutorial_path=excluded.tutorial_path,"
            " tutorial_sha256=excluded.tutorial_sha256",
            (
                step["id"],
                step.get("number"),
                step.get("title"),
                step.get("goal"),
                step.get("tutorial"),
                tutorial_sha,
            ),
        )
        for point_pos, point in enumerate(step.get("points", [])):
            _upsert(
                conn,
                "INSERT INTO workflow_points (id, step_id, term, \"desc\", position)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET step_id=excluded.step_id,"
                " term=excluded.term, \"desc\"=excluded.\"desc\","
                " position=excluded.position",
                (
                    f"{step['id']}-point-{point_pos + 1}",
                    step["id"],
                    point.get("term"),
                    point.get("desc"),
                    point_pos,
                ),
            )


def _ingest_matrix(conn, doc: dict) -> None:
    for pos, entry in enumerate(doc.get("entries", [])):
        step = entry.get("workflow_step")
        _upsert(
            conn,
            "INSERT INTO matrix_entries"
            " (id, task, keywords_json, skill, workflow_step, sources_json, position)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET task=excluded.task,"
            " keywords_json=excluded.keywords_json, skill=excluded.skill,"
            " workflow_step=excluded.workflow_step, sources_json=excluded.sources_json,"
            " position=excluded.position",
            (
                entry["id"],
                entry.get("task"),
                json.dumps(entry.get("keywords", []), ensure_ascii=False),
                entry.get("skill"),
                None if step is None else str(step),
                json.dumps(entry.get("sources", []), ensure_ascii=False),
                pos,
            ),
        )


def _sync_source(conn, repo_root: Path, source_path: str, ingest_fn, result: dict) -> None:
    path = repo_root / source_path
    digest = _sha256(path)
    row = conn.execute("SELECT sha256 FROM corpus_docs WHERE id = ?", (source_path,)).fetchone()
    if row is not None and row["sha256"] == digest:
        result["unchanged"].append(source_path)
        return

    ingest_fn(conn, json.loads(path.read_text(encoding="utf-8")))
    _upsert(
        conn,
        "INSERT INTO corpus_docs (id, kind, source_path, sha256, bytes, mtime)"
        " VALUES (?, 'json', ?, ?, ?, ?)"
        " ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,"
        " source_path=excluded.source_path, sha256=excluded.sha256,"
        " bytes=excluded.bytes, mtime=excluded.mtime",
        (source_path, source_path, digest, path.stat().st_size, _mtime(path)),
    )
    result["changed"].append(source_path)


def ingest_all(repo_root: Path, db_path: Path) -> dict:
    """把 resource-hub 四源 JSON 幂等重建进静态层，返回变更报告与实测计数。"""
    started = time.perf_counter()
    repo_root = Path(repo_root)
    result = {"counts": {}, "changed": [], "unchanged": [], "seconds": 0.0}

    conn = hub.connect(Path(db_path))
    try:
        hub.init_db(conn)
        sources = (
            (f"{DATA_DIR}/resources.json", _ingest_resources),
            (f"{DATA_DIR}/skills.json", _ingest_skills),
            (f"{DATA_DIR}/workflow.json", lambda c, d: _ingest_workflow(c, d, repo_root)),
            (f"{DATA_DIR}/matrix.json", _ingest_matrix),
        )
        with conn:
            for source_path, ingest_fn in sources:
                _sync_source(conn, repo_root, source_path, ingest_fn, result)
            for table in COUNT_TABLES:
                result["counts"][table] = conn.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]
    finally:
        conn.close()

    result["seconds"] = round(time.perf_counter() - started, 3)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="studio 静态层摄取")
    parser.add_argument("--repo-root", default=".", help="仓库根（默认当前目录）")
    parser.add_argument("--db", required=True, help="SQLite 库路径")
    args = parser.parse_args()
    report = ingest_all(Path(args.repo_root), Path(args.db))
    print(json.dumps(report, ensure_ascii=False, indent=2))
