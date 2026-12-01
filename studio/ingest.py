"""studio 静态层摄取：resource-hub/data/*.json 四源 + 教程指纹。

接口（后续任务按此消费）：
- ingest_all(repo_root: Path, db_path: Path) -> dict
    {"counts": {table: n}, "changed": [source], "unchanged": [source], "seconds": float}
    source 为相对仓库根的路径；四源按其 sha256 比对 corpus_docs，未变则跳过解析。
"""

import hashlib
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

# -I 隔离模式不把脚本目录加进 sys.path，自举 studio 目录供 import hub。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import hub
import lookup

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
    "corpus_chunks",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mtime(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")


def _upsert(conn, sql: str, params: tuple) -> None:
    conn.execute(sql, params)


def _ingest_resources(conn, doc: dict, result: dict) -> None:
    category_ids = set()
    item_ids = set()
    for cat_pos, cat in enumerate(doc.get("categories", [])):
        category_ids.add(cat["id"])
        _upsert(
            conn,
            "INSERT INTO resource_categories (id, name, icon, position) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET name=excluded.name, icon=excluded.icon,"
            " position=excluded.position",
            (cat["id"], cat.get("name"), cat.get("icon"), cat_pos),
        )
        for item_pos, item in enumerate(cat.get("items", [])):
            item_ids.add(item["id"])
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

    for row in conn.execute("SELECT id FROM resources").fetchall():
        if row["id"] not in item_ids:
            conn.execute("DELETE FROM resources WHERE id = ?", (row["id"],))
            result["removed"].append(f"resources/{row['id']}")
    for row in conn.execute("SELECT id FROM resource_categories").fetchall():
        if row["id"] not in category_ids:
            conn.execute("DELETE FROM resource_categories WHERE id = ?", (row["id"],))
            result["removed"].append(f"resource_categories/{row['id']}")


def _ingest_skills(conn, doc: dict, result: dict) -> None:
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


def _ingest_workflow(conn, doc: dict, repo_root: Path, result: dict) -> None:
    step_ids = set()
    point_ids = set()
    for step in doc.get("steps", []):
        step_ids.add(step["id"])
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
            point_id = f"{step['id']}-point-{point_pos + 1}"
            point_ids.add(point_id)
            _upsert(
                conn,
                "INSERT INTO workflow_points (id, step_id, term, \"desc\", position)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(id) DO UPDATE SET step_id=excluded.step_id,"
                " term=excluded.term, \"desc\"=excluded.\"desc\","
                " position=excluded.position",
                (
                    point_id,
                    step["id"],
                    point.get("term"),
                    point.get("desc"),
                    point_pos,
                ),
            )

    for row in conn.execute("SELECT id FROM workflow_points").fetchall():
        if row["id"] not in point_ids:
            conn.execute("DELETE FROM workflow_points WHERE id = ?", (row["id"],))
            result["removed"].append(f"workflow_points/{row['id']}")

    referenced = {
        row["step_id"] for row in conn.execute("SELECT DISTINCT step_id FROM stages").fetchall()
    }
    for row in conn.execute("SELECT id FROM workflow_steps").fetchall():
        step_id = row["id"]
        if step_id in step_ids:
            continue
        if step_id in referenced:
            result["warnings"].append(
                f"workflow_steps/{step_id} 在源中已删除，但仍有阶段引用，保留未删"
            )
            continue
        conn.execute("DELETE FROM workflow_steps WHERE id = ?", (step_id,))
        result["removed"].append(f"workflow_steps/{step_id}")


def _ingest_matrix(conn, doc: dict, result: dict) -> None:
    entry_ids = set()
    for pos, entry in enumerate(doc.get("entries", [])):
        entry_ids.add(entry["id"])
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

    for row in conn.execute("SELECT id FROM matrix_entries").fetchall():
        if row["id"] not in entry_ids:
            conn.execute("DELETE FROM matrix_entries WHERE id = ?", (row["id"],))
            result["removed"].append(f"matrix_entries/{row['id']}")


def _parse_frontmatter(text: str) -> dict:
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    if not match:
        return {}
    fields = {}
    for line in match.group(1).splitlines():
        km = re.match(r"(name|description):\s*(.*)$", line)
        if km:
            fields[km.group(1)] = km.group(2).strip().strip('"').strip("'")
    return fields


def _skill_sources(repo_root: Path) -> list[tuple[Path, str]]:
    """真实技能文件清单：(SKILL.md 绝对路径, 所属技能包 id)。"""
    sources = []
    skills_json = repo_root / DATA_DIR / "skills.json"
    if skills_json.exists():
        doc = json.loads(skills_json.read_text(encoding="utf-8"))
        for pack in doc.get("packs", []):
            external_dir = pack.get("external_dir")
            if not external_dir:
                continue
            base = repo_root / "resource-hub" / external_dir
            if not base.exists():
                continue
            for md in sorted(base.rglob("SKILL.md")):
                sources.append((md, pack["id"]))
    local_dir = repo_root / "resource-hub" / "skills"
    if local_dir.exists():
        for md in sorted(local_dir.glob("*/SKILL.md")):
            sources.append((md, "local"))
    return sources


def _sync_real_skills(conn, repo_root: Path, result: dict) -> None:
    """从 external/ 与 resource-hub/skills/ 派生真实技能行，并对账删除源中已消失的技能。"""
    sources = _skill_sources(repo_root)
    skills_json = repo_root / DATA_DIR / "skills.json"
    packs = json.loads(skills_json.read_text(encoding="utf-8")).get("packs", []) if skills_json.exists() else []
    pack_ids = {pack["id"] for pack in packs}
    authored_ids = {
        skill["id"]
        for pack in packs
        for skill in pack.get("authored_skills", [])
        if skill.get("id")
    }
    local_used = any(pack_id == "local" for _, pack_id in sources)
    if local_used:
        conn.execute(
            "INSERT INTO skill_packs (id, name, subtitle, repo, url, tag)"
            " VALUES ('local', '本地技能', 'resource-hub/skills 下的工作流入口技能',"
            " NULL, NULL, '本地')"
            " ON CONFLICT(id) DO NOTHING"
        )
    for md, pack_id in sources:
        text = md.read_bytes().decode("utf-8", errors="replace")
        frontmatter = _parse_frontmatter(text)
        skill_id = md.parent.name
        rel_path = md.relative_to(repo_root).as_posix()
        conn.execute(
            "INSERT INTO skills (id, pack_id, name, title, real_path, installed_path, bytes)"
            " VALUES (?, ?, ?, ?, ?, NULL, ?)"
            " ON CONFLICT(id) DO UPDATE SET pack_id=excluded.pack_id,"
            " real_path=excluded.real_path, bytes=excluded.bytes,"
            " name=COALESCE(skills.name, excluded.name),"
            " title=COALESCE(skills.title, excluded.title)",
            (
                skill_id,
                pack_id,
                frontmatter.get("name") or skill_id,
                frontmatter.get("description"),
                rel_path,
                md.stat().st_size,
            ),
        )

    allowed_skills = authored_ids | {md.parent.name for md, _ in sources}
    for row in conn.execute("SELECT id FROM skills").fetchall():
        if row["id"] not in allowed_skills:
            conn.execute("DELETE FROM skills WHERE id = ?", (row["id"],))
            result["removed"].append(f"skills/{row['id']}")

    allowed_packs = pack_ids | ({"local"} if local_used else set())
    for row in conn.execute("SELECT id FROM skill_packs").fetchall():
        if row["id"] not in allowed_packs:
            conn.execute("DELETE FROM skill_packs WHERE id = ?", (row["id"],))
            result["removed"].append(f"skill_packs/{row['id']}")


def _discover_corpus(repo_root: Path) -> list[tuple[str, str, object]]:
    """语料文档清单：(相对路径, kind, 分块函数)。kind 口径 = external 33 篇 + llms + 6 教程。"""
    docs = []
    for md, pack_id in _skill_sources(repo_root):
        if pack_id == "local":
            continue
        docs.append((md.relative_to(repo_root).as_posix(), "skill_md", lookup.chunk_markdown))
    llms = repo_root / "resource-hub" / "external" / "threejs" / "llms-full.txt"
    if llms.exists():
        docs.append((llms.relative_to(repo_root).as_posix(), "llms_txt", lookup.chunk_llms))
    tutorial_dir = repo_root / TUTORIAL_DIR
    if tutorial_dir.exists():
        for md in sorted(tutorial_dir.glob("*.md")):
            docs.append((md.relative_to(repo_root).as_posix(), "tutorial", lookup.chunk_markdown))
    return docs


def _sync_corpus(conn, repo_root: Path, result: dict) -> None:
    """按 sha256 增量重建语料块；源文件删除时清理 ghost doc/chunk；FTS 按块数对账。"""
    any_changed = False
    discovered_ids = set()
    for source_path, kind, chunker in _discover_corpus(repo_root):
        discovered_ids.add(source_path)
        path = repo_root / source_path
        digest = _sha256(path)
        row = conn.execute("SELECT sha256 FROM corpus_docs WHERE id = ?", (source_path,)).fetchone()
        if row is not None and row["sha256"] == digest:
            chunk_count = conn.execute(
                "SELECT COUNT(*) FROM corpus_chunks WHERE doc_id = ?", (source_path,)
            ).fetchone()[0]
            if chunk_count > 0:
                result["unchanged"].append(source_path)
                continue

        text = path.read_bytes().decode("utf-8")
        chunks = chunker(text)
        # 先 upsert 文档行（corpus_chunks.doc_id 外键依赖），再重建块。
        conn.execute(
            "INSERT INTO corpus_docs (id, kind, source_path, sha256, bytes, mtime)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,"
            " source_path=excluded.source_path, sha256=excluded.sha256,"
            " bytes=excluded.bytes, mtime=excluded.mtime",
            (source_path, kind, source_path, digest, path.stat().st_size, _mtime(path)),
        )
        conn.execute("DELETE FROM corpus_chunks WHERE doc_id = ?", (source_path,))
        for ord_, chunk in enumerate(chunks):
            conn.execute(
                "INSERT INTO corpus_chunks"
                " (doc_id, section, ord, content, byte_start, byte_end)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (
                    source_path,
                    chunk["section"],
                    ord_,
                    chunk["content"],
                    chunk["byte_start"],
                    chunk["byte_end"],
                ),
            )
        result["changed"].append(source_path)
        any_changed = True

    for row in conn.execute("SELECT id FROM corpus_docs WHERE kind != 'json'").fetchall():
        doc_id = row["id"]
        if doc_id in discovered_ids:
            continue
        conn.execute("DELETE FROM corpus_chunks WHERE doc_id = ?", (doc_id,))
        conn.execute("DELETE FROM corpus_docs WHERE id = ?", (doc_id,))
        result["removed"].append(f"corpus_docs/{doc_id}")
        any_changed = True

    fts_rows = conn.execute("SELECT COUNT(*) FROM corpus_fts").fetchone()[0]
    chunk_rows = conn.execute("SELECT COUNT(*) FROM corpus_chunks").fetchone()[0]
    if any_changed or fts_rows != chunk_rows:
        conn.execute("DELETE FROM corpus_fts")
        conn.execute(
            "INSERT INTO corpus_fts (rowid, content, section)"
            " SELECT id, content, section FROM corpus_chunks"
        )


def _refresh_tutorial_hashes(conn, repo_root: Path) -> None:
    """教程正文变化即使 workflow.json 未变，也刷新 workflow_steps.tutorial_sha256。"""
    for step in conn.execute(
        "SELECT id, tutorial_path FROM workflow_steps ORDER BY number"
    ).fetchall():
        path = _tutorial_path(repo_root, step["tutorial_path"])
        digest = _sha256(path) if path else None
        conn.execute(
            "UPDATE workflow_steps SET tutorial_sha256 = ? WHERE id = ?",
            (digest, step["id"]),
        )


def _sync_source(conn, repo_root: Path, source_path: str, ingest_fn, result: dict) -> None:
    path = repo_root / source_path
    digest = _sha256(path)
    row = conn.execute("SELECT sha256 FROM corpus_docs WHERE id = ?", (source_path,)).fetchone()
    if row is not None and row["sha256"] == digest:
        result["unchanged"].append(source_path)
        return

    ingest_fn(conn, json.loads(path.read_text(encoding="utf-8")), result)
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
    """把 resource-hub 静态层（四源 JSON + 语料）幂等重建，返回变更报告与实测计数。"""
    started = time.perf_counter()
    repo_root = Path(repo_root)
    result = {"counts": {}, "changed": [], "unchanged": [], "removed": [], "warnings": [], "seconds": 0.0}

    conn = hub.connect(Path(db_path))
    try:
        hub.init_db(conn)
        sources = (
            (f"{DATA_DIR}/resources.json", _ingest_resources),
            (f"{DATA_DIR}/skills.json", _ingest_skills),
            (
                f"{DATA_DIR}/workflow.json",
                lambda c, d, r: _ingest_workflow(c, d, repo_root, r),
            ),
            (f"{DATA_DIR}/matrix.json", _ingest_matrix),
        )
        with conn:
            for source_path, ingest_fn in sources:
                _sync_source(conn, repo_root, source_path, ingest_fn, result)
            _sync_real_skills(conn, repo_root, result)
            _refresh_tutorial_hashes(conn, repo_root)
            _sync_corpus(conn, repo_root, result)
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
