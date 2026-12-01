"""studio CLI：人/代理共用的命令面，全部 JSON 输出。

用法（全局参在子命令之前）：
    python -I studio/cli.py --repo-root . --db studio/db/hub.sqlite ingest
    python -I studio/cli.py search draco
    python -I studio/cli.py matrix 降面
    python -I studio/cli.py project new demo --title 演示 --brief studio/projects/demo/brief.md
    python -I studio/cli.py stage start --project demo --number 1
    python -I studio/cli.py stage pass  --project demo --number 1
    python -I studio/cli.py accept --project demo --number 1 --item 面数 --result pass --evidence evidence/xx.png
    python -I studio/cli.py project done demo --approved-by user

错误统一写 stderr JSON `{"error": ...}` 并返回退出码 2。
"""

import argparse
import json
import sys
from pathlib import Path

# -I 隔离模式不把脚本目录加进 sys.path，自举 studio 目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))

import api
import hub
import ingest
import lookup


class _JsonArgumentParser(argparse.ArgumentParser):
    """argparse 错误也走 JSON stderr（退出码 2），保持代理可解析。"""

    def error(self, message):
        raise ValueError(message)


def _build_parser() -> argparse.ArgumentParser:
    parser = _JsonArgumentParser(prog="studio", description="studio 生产中台 CLI（JSON 输出）")
    parser.add_argument("--db", default=None, help="SQLite 库路径（默认 <repo-root>/studio/db/hub.sqlite）")
    parser.add_argument("--repo-root", default=None, help="仓库根（默认 studio/ 的上一级）")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("ingest", help="静态层摄取（幂等）")

    search = commands.add_parser("search", help="四类检索（语料/资源/技能/矩阵）")
    search.add_argument("query")

    matrix = commands.add_parser("matrix", help="调度矩阵路由")
    matrix.add_argument("query")

    project = commands.add_parser("project", help="项目命令")
    project_commands = project.add_subparsers(dest="project_command", required=True)
    project_new = project_commands.add_parser("new", help="立项（恒建全部阶段，可一次裁剪）")
    project_new.add_argument("name")
    project_new.add_argument("--title", default="")
    project_new.add_argument("--brief", default="")
    project_new.add_argument("--budgets", default="{}", help="预算 JSON，例如 '{\"texture_max\": 2048}'")
    project_new.add_argument(
        "--skip-step",
        nargs=2,
        action="append",
        default=[],
        metavar=("NUMBER", "REASON"),
        help="立项时裁剪阶段：--skip-step 6 电影环节不适用（可重复）",
    )
    project_status = project_commands.add_parser("status", help="项目状态全景")
    project_status.add_argument("name")
    project_done = project_commands.add_parser("done", help="项目完工（需人工批准）")
    project_done.add_argument("name")
    project_done.add_argument("--approved-by", required=True)

    stage = commands.add_parser("stage", help="阶段命令")
    stage_commands = stage.add_subparsers(dest="stage_command", required=True)
    for name, help_text in (("start", "开阶段并快照检查清单"), ("pass", "闸门校验并放行")):
        command = stage_commands.add_parser(name, help=help_text)
        command.add_argument("--project", required=True)
        command.add_argument("--number", type=int, required=True)

    task = commands.add_parser("task", help="任务命令")
    task_commands = task.add_subparsers(dest="task_command", required=True)
    task_add = task_commands.add_parser("add")
    task_add.add_argument("--project", required=True)
    task_add.add_argument("--number", type=int, required=True)
    task_add.add_argument("--title", required=True)
    task_add.add_argument("--detail", default="")

    asset = commands.add_parser("asset", help="资产命令")
    asset_commands = asset.add_subparsers(dest="asset_command", required=True)
    asset_add = asset_commands.add_parser("add")
    asset_add.add_argument("--project", required=True)
    asset_add.add_argument("--kind", required=True)
    asset_add.add_argument("--name", required=True)
    asset_add.add_argument("--path", required=True)
    asset_add.add_argument("--number", type=int, default=None)
    asset_add.add_argument("--note", default="")
    asset_version = asset_commands.add_parser("version")
    asset_version.add_argument("--project", required=True)
    asset_version.add_argument("--asset-id", type=int, required=True)
    asset_version.add_argument("--path", required=True)
    asset_version.add_argument("--tris", type=int, default=None)
    asset_version.add_argument("--slot", default="tris_main")
    asset_version.add_argument("--meta", default="{}")
    asset_version.add_argument("--decision-id", type=int, default=None)

    decide = commands.add_parser("decide", help="决策落库（含语料出处）")
    decide.add_argument("--project", required=True)
    decide.add_argument("--topic", required=True)
    decide.add_argument("--choice", required=True)
    decide.add_argument("--reason", required=True)
    decide.add_argument("--sources", default="[]", help="语料/矩阵出处 JSON 数组")
    decide.add_argument("--skill", default=None)

    accept = commands.add_parser("accept", help="逐项验收")
    accept.add_argument("--project", required=True)
    accept.add_argument("--number", type=int, required=True)
    accept.add_argument("--item", required=True, help="gate 检查项的子串（唯一匹配）")
    accept.add_argument("--result", required=True, choices=("pass", "fail", "skip"))
    accept.add_argument("--evidence", default=None, help="pass 必带，相对仓库根")
    accept.add_argument("--detail", default=None)

    return parser


def _stage_id(conn, project: str, number: int) -> str:
    row = conn.execute(
        "SELECT id FROM stages WHERE project_id = ? AND number = ?", (project, number)
    ).fetchone()
    if row is None:
        raise ValueError(f"阶段不存在: {project} step {number}")
    return row["id"]


def _json_object(value: str, label: str) -> dict:
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError(f"{label} 必须是 JSON 对象")
    return parsed


def _json_array(value: str, label: str) -> list:
    parsed = json.loads(value)
    if not isinstance(parsed, list):
        raise ValueError(f"{label} 必须是 JSON 数组")
    return parsed


def _dispatch(conn, args, repo_root: Path):
    if args.command == "search":
        return lookup.search(conn, args.query)
    if args.command == "matrix":
        return lookup.matrix_route(conn, args.query)

    if args.command == "project":
        if args.project_command == "new":
            budgets = _json_object(args.budgets, "--budgets")
            skip_steps = {int(number): reason for number, reason in args.skip_step}
            title = args.title or args.name
            brief = args.brief or f"studio/projects/{args.name}/brief.md"
            return api.project_new(conn, args.name, title, brief, budgets, skip_steps)
        if args.project_command == "status":
            return api.project_status(conn, args.name)
        return api.project_done(conn, args.name, args.approved_by, repo_root=repo_root)

    if args.command == "stage":
        if args.stage_command == "start":
            return api.stage_start(conn, args.project, args.number)
        return api.stage_pass(conn, _stage_id(conn, args.project, args.number), repo_root)

    if args.command == "task":
        return api.task_add(
            conn, _stage_id(conn, args.project, args.number), args.title, args.detail
        )

    if args.command == "asset":
        if args.asset_command == "add":
            stage_id = _stage_id(conn, args.project, args.number) if args.number is not None else None
            return api.asset_add(
                conn, args.project, args.kind, args.name, args.path, stage_id, args.note
            )
        return api.asset_version_add(
            conn,
            args.asset_id,
            args.path,
            args.tris,
            args.slot,
            _json_object(args.meta, "--meta"),
            args.decision_id,
            repo_root=repo_root,
        )

    if args.command == "decide":
        return api.decide(
            conn,
            args.project,
            args.topic,
            args.choice,
            args.reason,
            _json_array(args.sources, "--sources"),
            args.skill,
        )

    if args.command == "accept":
        return api.accept(
            conn,
            _stage_id(conn, args.project, args.number),
            args.item,
            args.result,
            args.evidence,
            args.detail,
            repo_root=repo_root,
        )

    raise ValueError(f"未知命令: {args.command}")


def _utf8_stream(stream) -> None:
    """-I 隔离模式忽略 PYTHONIOENCODING；强制重定向流按 UTF-8 输出 JSON。"""
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def main(argv: list[str] | None = None) -> int:
    _utf8_stream(sys.stdout)
    _utf8_stream(sys.stderr)
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = _build_parser().parse_args(argv)
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2

    repo_root = Path(args.repo_root) if args.repo_root else Path(__file__).resolve().parents[1]
    db_path = Path(args.db) if args.db else repo_root / "studio" / "db" / "hub.sqlite"

    try:
        if args.command == "ingest":
            result = ingest.ingest_all(repo_root, db_path)
        else:
            conn = hub.connect(db_path)
            try:
                if args.command == "stage" and args.stage_command == "pass":
                    # stage pass 失败时仍要提交自动 fail 留痕（审计要求），不能随异常回滚。
                    try:
                        result = _dispatch(conn, args, repo_root)
                    except Exception:
                        conn.commit()
                        raise
                    conn.commit()
                else:
                    with conn:
                        result = _dispatch(conn, args, repo_root)
            finally:
                conn.close()
    except Exception as exc:  # noqa: BLE001 - CLI 边界统一转 JSON 错误
        print(json.dumps({"error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
