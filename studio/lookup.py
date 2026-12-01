"""studio 检索层：语料分块、四类检索、矩阵路由与引用校验。

接口（后续任务按此消费）：
- chunk_markdown(text) -> list[{"section","content","byte_start","byte_end"}]
- chunk_llms(text) -> 同上（超长节按 200 行窗口切分）
- search(conn, query) -> {"corpus","resources","skills","matrix"}
- matrix_route(conn, text) -> list[dict]（按 workflow_step 升序，无步骤的排最后）
- validate_matrix(conn) -> list[str]（无法解析的引用清单，正常为空）

检索口径（评审实测）：FTS5 trigram 对 <3 字查询 MATCH 必 0 命中，
因此 len(query) < 3 时语料检索回退到 LIKE '%q%'。
"""

import json
import re
import sys
from pathlib import Path

# -I 隔离模式不把脚本目录加进 sys.path，自举 studio 目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

LLMS_WINDOW_LINES = 200


def _line_offsets(text: str):
    """按行保留换行符，返回 (lines, [(byte_start, byte_end)])，UTF-8 字节区间自洽。"""
    lines = text.splitlines(keepends=True)
    offsets = []
    pos = 0
    for line in lines:
        end = pos + len(line.encode("utf-8"))
        offsets.append((pos, end))
        pos = end
    return lines, offsets


def _sectioned(text: str, is_heading):
    lines, offsets = _line_offsets(text)
    sections = []
    start = None
    title = None
    for index, line in enumerate(lines):
        if is_heading(line):
            if start is not None:
                sections.append((title, start, index))
            start = index
            title = line.strip().lstrip("#").strip()
    if start is not None:
        sections.append((title, start, len(lines)))
    return lines, offsets, sections


def _chunk(lines, offsets, title, start, end):
    return {
        "section": title,
        "content": "".join(lines[start:end]),
        "byte_start": offsets[start][0],
        "byte_end": offsets[end - 1][1],
    }


def chunk_markdown(text: str) -> list[dict]:
    """按二级标题（`## `）分块；标题行为块首行，块间不重叠。"""
    lines, offsets, sections = _sectioned(text, lambda line: line.startswith("## "))
    return [_chunk(lines, offsets, title, start, end) for title, start, end in sections]


def _is_llms_heading(line: str) -> bool:
    return re.match(r"^#{1,2} ", line) is not None


def chunk_llms(text: str) -> list[dict]:
    """按一/二级标题分块；超过 200 行的节按 200 行窗口切分。"""
    lines, offsets, sections = _sectioned(text, _is_llms_heading)
    chunks = []
    for title, start, end in sections:
        if end - start <= LLMS_WINDOW_LINES:
            chunks.append(_chunk(lines, offsets, title, start, end))
            continue
        part = 1
        for win_start in range(start, end, LLMS_WINDOW_LINES):
            win_end = min(win_start + LLMS_WINDOW_LINES, end)
            part_title = f"{title} (part {part})"
            chunks.append(_chunk(lines, offsets, part_title, win_start, win_end))
            part += 1
    return chunks


def _snippet(content: str, query: str, limit: int = 180) -> str:
    flat = " ".join(content.split())
    pos = flat.lower().find(query.lower())
    if pos < 0:
        return flat[:limit]
    start = max(0, pos - 40)
    return flat[start : start + limit]


def _like(value: str) -> str:
    return f"%{value}%"


def search(conn, query: str) -> dict:
    """一次返回四类命中：语料块 / 资源 / 技能 / 矩阵条目。"""
    result = {"corpus": [], "resources": [], "skills": [], "matrix": []}
    q = (query or "").strip()
    if not q:
        return result

    base = (
        "SELECT c.id, c.doc_id, c.section, c.content, d.source_path"
        " FROM corpus_chunks c JOIN corpus_docs d ON d.id = c.doc_id"
    )
    if len(q) >= 3:
        fts_query = '"' + q.replace('"', '""') + '"'
        rowids = [
            row[0]
            for row in conn.execute(
                "SELECT rowid FROM corpus_fts WHERE corpus_fts MATCH ? LIMIT 8",
                (fts_query,),
            ).fetchall()
        ]
        rows = []
        if rowids:
            placeholders = ",".join("?" for _ in rowids)
            rows = conn.execute(
                f"{base} WHERE c.id IN ({placeholders}) ORDER BY c.id",
                tuple(rowids),
            ).fetchall()
    else:
        rows = conn.execute(
            f"{base} WHERE c.content LIKE ? ORDER BY c.id LIMIT 8",
            (_like(q),),
        ).fetchall()

    result["corpus"] = [
        {
            "chunk_id": row["id"],
            "doc_id": row["doc_id"],
            "section": row["section"],
            "snippet": _snippet(row["content"], q),
            "source_path": row["source_path"],
        }
        for row in rows
    ]

    result["resources"] = [
        dict(row)
        for row in conn.execute(
            "SELECT id, category_id, name, url, note FROM resources"
            " WHERE name LIKE ? OR note LIKE ? ORDER BY id LIMIT 8",
            (_like(q), _like(q)),
        ).fetchall()
    ]
    result["skills"] = [
        dict(row)
        for row in conn.execute(
            "SELECT id, pack_id, name, title, real_path FROM skills"
            " WHERE id LIKE ? OR name LIKE ? OR title LIKE ? ORDER BY id LIMIT 8",
            (_like(q), _like(q), _like(q)),
        ).fetchall()
    ]
    result["matrix"] = [
        dict(row)
        for row in conn.execute(
            "SELECT id, task, skill, workflow_step FROM matrix_entries"
            " WHERE task LIKE ? OR keywords_json LIKE ? ORDER BY position LIMIT 8",
            (_like(q), _like(q)),
        ).fetchall()
    ]
    return result


def matrix_route(conn, text: str) -> list[dict]:
    """按 keywords 命中需求文本，结果按 workflow_step.number 升序（无步骤排最后）。"""
    needle = (text or "").lower()
    if not needle:
        return []

    routes = []
    for entry in conn.execute("SELECT * FROM matrix_entries ORDER BY position").fetchall():
        keywords = json.loads(entry["keywords_json"] or "[]")
        matched = [kw for kw in keywords if str(kw).lower() in needle]
        if not matched:
            continue
        step = int(entry["workflow_step"]) if entry["workflow_step"] is not None else None
        routes.append(
            {
                "id": entry["id"],
                "task": entry["task"],
                "skill": entry["skill"],
                "workflow_step": step,
                "matched_keywords": matched,
                "sources": json.loads(entry["sources_json"] or "[]"),
            }
        )
    routes.sort(key=lambda route: (route["workflow_step"] is None, route["workflow_step"] or 0, route["id"]))
    return routes


def validate_matrix(conn) -> list[str]:
    """校验矩阵条目的 skill / workflow_step 引用，返回无法解析的引用清单。"""
    skill_names = set()
    for row in conn.execute("SELECT id, name FROM skills").fetchall():
        skill_names.update(value for value in (row["id"], row["name"]) if value)
    step_numbers = {
        row["number"] for row in conn.execute("SELECT number FROM workflow_steps").fetchall()
    }

    errors = []
    for entry in conn.execute("SELECT id, skill, workflow_step FROM matrix_entries").fetchall():
        if entry["skill"] not in skill_names:
            errors.append(f"matrix/{entry['id']}: 技能未入库: {entry['skill']}")
        if entry["workflow_step"] is not None:
            try:
                number = int(entry["workflow_step"])
            except ValueError:
                errors.append(
                    f"matrix/{entry['id']}: workflow_step {entry['workflow_step']} 不是整数"
                )
                continue
            if number not in step_numbers:
                errors.append(
                    f"matrix/{entry['id']}: workflow_step {entry['workflow_step']} 无对应步骤"
                )
    return errors
