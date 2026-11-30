"""studio hub：SQLite 生产中台的连接与建库助手。

接口（后续任务按此消费）：
- connect(db_path: Path) -> sqlite3.Connection
    row_factory=sqlite3.Row；PRAGMA foreign_keys=ON；库文件父目录自动创建。
- init_db(conn: sqlite3.Connection) -> None
    幂等执行 schema.sql（全部 IF NOT EXISTS）。
"""

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def connect(db_path: Path) -> sqlite3.Connection:
    """打开（或创建）SQLite 库连接；父目录不存在则自动创建。"""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """幂等执行 schema.sql，建齐全部表与索引。"""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
