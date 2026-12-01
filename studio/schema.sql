-- studio hub 全量 DDL（schema.sql）
-- 幂等：全部 CREATE TABLE IF NOT EXISTS / CREATE VIRTUAL TABLE IF NOT EXISTS / CREATE INDEX IF NOT EXISTS。
-- 字段与 CHECK 枚举照设计文档 §5 逐字实现（docs/superpowers/specs/2026-11-30-studio-hub-design.md）。
-- 各 *_json 字段为 TEXT，存 JSON 字符串。

-- ============================================================
-- 静态层（知识，ingest 派生，运行期只读）
-- ============================================================

-- 资源目录（resources.json → 6 类 42 条）
CREATE TABLE IF NOT EXISTS resource_categories (
    id       TEXT PRIMARY KEY NOT NULL,
    name     TEXT,
    icon     TEXT,
    position INTEGER
);

CREATE TABLE IF NOT EXISTS resources (
    id          TEXT PRIMARY KEY NOT NULL,
    category_id TEXT NOT NULL REFERENCES resource_categories(id),
    name        TEXT,
    url         TEXT,
    note        TEXT,
    position    INTEGER
);

-- 技能包与技能（skills.json）
CREATE TABLE IF NOT EXISTS skill_packs (
    id       TEXT PRIMARY KEY NOT NULL,
    name     TEXT,
    subtitle TEXT,
    repo     TEXT,
    url      TEXT,
    tag      TEXT
);

CREATE TABLE IF NOT EXISTS skills (
    id             TEXT PRIMARY KEY NOT NULL,
    pack_id        TEXT NOT NULL REFERENCES skill_packs(id),
    name           TEXT,
    title          TEXT,
    real_path      TEXT,
    installed_path TEXT,
    bytes          INTEGER
);

-- 工作流（workflow.json → 6 步）
CREATE TABLE IF NOT EXISTS workflow_steps (
    id              TEXT PRIMARY KEY NOT NULL,
    number          INTEGER,
    title           TEXT,
    goal            TEXT,
    tutorial_path   TEXT,
    tutorial_sha256 TEXT
);

CREATE TABLE IF NOT EXISTS workflow_points (
    id       TEXT PRIMARY KEY NOT NULL,
    step_id  TEXT NOT NULL REFERENCES workflow_steps(id),
    term     TEXT,
    "desc"   TEXT,
    position INTEGER
);

-- 调度矩阵（matrix.json → 26 条；skill/workflow_step 的引用合法性由 ingest 校验）
CREATE TABLE IF NOT EXISTS matrix_entries (
    id            TEXT PRIMARY KEY NOT NULL,
    task          TEXT,
    keywords_json TEXT,
    skill         TEXT,
    workflow_step TEXT,
    sources_json  TEXT,
    position      INTEGER
);

-- 语料库（external/ 33 篇 SKILL.md + llms-full.txt + 教程，分块入库）
CREATE TABLE IF NOT EXISTS corpus_docs (
    id          TEXT PRIMARY KEY NOT NULL,
    kind        TEXT NOT NULL CHECK (kind IN ('skill_md','llms_txt','tutorial','json')),
    source_path TEXT,
    sha256      TEXT,
    bytes       INTEGER,
    mtime       TEXT
);

CREATE TABLE IF NOT EXISTS corpus_chunks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id     TEXT NOT NULL REFERENCES corpus_docs(id),
    section    TEXT,
    ord        INTEGER,
    content    TEXT,
    byte_start INTEGER,
    byte_end   INTEGER
);

-- FTS5 trigram 虚表：与 corpus_chunks 同步重建（中文子串检索）
CREATE VIRTUAL TABLE IF NOT EXISTS corpus_fts USING fts5(content, section, tokenize='trigram');

-- ============================================================
-- 运行层（生产状态，代理工作流写入）
-- ============================================================

CREATE TABLE IF NOT EXISTS projects (
    id           TEXT PRIMARY KEY NOT NULL,
    name         TEXT NOT NULL UNIQUE,
    title        TEXT,
    brief        TEXT,
    brief_path   TEXT,
    status       TEXT NOT NULL CHECK (status IN ('planning','active','done','archived')),
    budgets_json TEXT,
    created_at   TEXT,
    updated_at   TEXT
);

CREATE TABLE IF NOT EXISTS stages (
    id         TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL REFERENCES projects(id),
    step_id    TEXT NOT NULL REFERENCES workflow_steps(id),
    number     INTEGER,
    status     TEXT NOT NULL CHECK (status IN ('pending','active','blocked','passed','failed')),
    gate_json  TEXT,
    started_at TEXT,
    passed_at  TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    stage_id TEXT NOT NULL REFERENCES stages(id),
    title    TEXT,
    detail   TEXT,
    status   TEXT,
    ord      INTEGER
);

CREATE TABLE IF NOT EXISTS assets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL REFERENCES projects(id),
    stage_id   TEXT REFERENCES stages(id),
    kind       TEXT NOT NULL CHECK (kind IN ('model','texture','glb','scene','page','screenshot','doc','data')),
    name       TEXT,
    rel_path   TEXT NOT NULL UNIQUE,
    note       TEXT
);

CREATE TABLE IF NOT EXISTS asset_versions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id    INTEGER NOT NULL REFERENCES assets(id),
    version     INTEGER,
    rel_path    TEXT,
    bytes       INTEGER,
    tris        INTEGER,
    budget_slot TEXT,
    meta_json   TEXT,
    decision_id INTEGER REFERENCES decisions(id),
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS decisions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id   TEXT NOT NULL REFERENCES projects(id),
    topic        TEXT,
    choice       TEXT,
    reason       TEXT,
    sources_json TEXT,
    skill_used   TEXT,
    created_at   TEXT
);

CREATE TABLE IF NOT EXISTS acceptance_records (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    stage_id          TEXT NOT NULL REFERENCES stages(id),
    item              TEXT,
    result            TEXT NOT NULL CHECK (result IN ('pass','fail','skip')),
    evidence_rel_path TEXT,
    detail            TEXT,
    checked_at        TEXT
);

CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id  TEXT REFERENCES projects(id),
    kind        TEXT,
    detail_json TEXT,
    created_at  TEXT
);

-- ============================================================
-- 索引（外键列，全部 IF NOT EXISTS）
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_resources_category ON resources(category_id);
CREATE INDEX IF NOT EXISTS idx_skills_pack ON skills(pack_id);
CREATE INDEX IF NOT EXISTS idx_workflow_points_step ON workflow_points(step_id);
CREATE INDEX IF NOT EXISTS idx_corpus_chunks_doc ON corpus_chunks(doc_id);
CREATE INDEX IF NOT EXISTS idx_stages_project ON stages(project_id);
CREATE INDEX IF NOT EXISTS idx_tasks_stage ON tasks(stage_id);
CREATE INDEX IF NOT EXISTS idx_assets_project ON assets(project_id);
CREATE INDEX IF NOT EXISTS idx_assets_stage ON assets(stage_id);
CREATE INDEX IF NOT EXISTS idx_asset_versions_asset ON asset_versions(asset_id);
CREATE INDEX IF NOT EXISTS idx_decisions_project ON decisions(project_id);
CREATE INDEX IF NOT EXISTS idx_acceptance_records_stage ON acceptance_records(stage_id);
CREATE INDEX IF NOT EXISTS idx_events_project ON events(project_id);
