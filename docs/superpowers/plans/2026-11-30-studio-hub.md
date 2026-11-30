# Studio 生产中台 实施计划（数据库 + 端到端工作区）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建成 `studio/` 生产中台——SQLite 三层库（静态/运行/溯源）+ FTS5 中文检索 + 6 阶段闸门状态机 + manifest 冷备份，使 AI 代理可按"检索→设计→执行→验收→回写"完成工业级 3D 生产。

**Architecture:** 平铺 Python 脚本（`hub/ingest/lookup/gates/api/cli`），单文件 SQLite（`studio/db/hub.sqlite`，git 忽略）；静态层由 resource-hub 派生（sha256 防漂移），运行层状态只经 api.py 变更且每次迁移自动刷新 `projects/<name>/manifest.json`（git 追踪，冷备份）。

**Tech Stack:** Python 3 标准库（sqlite3/unittest/argparse/json/hashlib）；SQLite 3.50.4（FTS5 trigram）。零第三方依赖。

**Spec:** `docs/superpowers/specs/2026-11-30-studio-hub-design.md`（执行者须同读；预算口径/闸门语义/溯源链以 spec 为准）

## Global Constraints

- 仅 Python 标准库；所有命令以 `python -I` 运行。`-I` 开启隔离模式（等价 `-P`：脚本目录与 cwd **不进** sys.path），故每个入口/测试文件首行自举：`sys.path.insert(0, str(Path(__file__).resolve().parent))`（测试再补 `parents[1]`）。
- FTS5 用 `tokenize='trigram'`；**<3 字查询 `MATCH` 必 0 命中，一律回退 FTS 表上的 `LIKE '%q%'`**（评审实测口径）。
- 状态枚举逐字固定：projects `planning|active|done|archived`；stages `pending|active|blocked|passed|failed`；acceptance `pass|fail|skip`；asset kinds `model|texture|glb|scene|page|screenshot|doc|data`。
- 预算词表逐字固定：`tris_main`/`tris_building`/`tris_background`（值 `[min,max]` 整数对，默认 `[5000,50000]/[2000,20000]/[0,500]`）、`texture_max`（int，默认 2048）、`compression`（`draco|meshopt|none`）。`project new` 校验：键超集即错、值型不符即错。
- 恒建 6 阶段；`--skip-step N --reason R` 仅限立项时，写入 decisions 表；事后无任何跳过通道。
- `stage pass` 硬校验：无 fail；pass+skip 覆盖全部 gate 项；skip 必须带理由；pass 项 evidence 文件必须存在于磁盘；且所有带实测 `tris` 的 asset_version 落在对应 `budget_slot` 区间内（超出 → 自动补一条 fail 记录并拒绝）。
- `project done` 必须 `approved_by` 非空；且全部阶段 `passed`（立项裁剪的为 `blocked`+裁剪决策）。
- 库内存相对仓库根的路径；`db/*.sqlite` 忽略，`projects/` 与 `tests/` 入 git。
- 提交信息惯例：`feat(studio): …` / `test(studio): …`，每任务一提交。
- 测试框架 unittest；运行：`python -I -m unittest discover -s studio/tests -v`（仓库根执行）。

## Review Focus

1. **两字中文查询 0 命中**：trigram 对 `材质` 这类 2 字词 `MATCH` 不命中——期望 `search("材质")` 有结果。→ Task 4 测试 `test_search_two_char_falls_back_to_like`。
2. **闸门被空 skip 打穿**：skip 无理由、evidence 路径不存在、仍试图 pass——期望被拒绝并报全部原因。→ Task 7 测试 `test_stage_pass_rejects_*` 三连。
3. **静态层与 data/*.json 漂移**：ingest 半途失败后重跑——期望行数与 sha256 完全一致（幂等）。→ Task 3 测试 `test_ingest_idempotent`。
4. **预算超标静默通过**：asset_version 实测 tris 超区间后 stage pass——期望自动 fail 记录 + 拒绝。→ Task 7 测试 `test_stage_pass_auto_fails_over_budget`。
5. **manifest 与 DB 脱节**：任意状态迁移后 manifest 未刷新——期望每次变更后 manifest 与库一致（冷备份可信）。→ Task 8 测试 `test_manifest_refreshed_on_every_mutation`。

---

### Task 1: git 基线 + 骨架 + schema（hub.py）

**Files:**
- Create: `studio/.gitignore`（内容：`db/`、`__pycache__/`）
- Create: `studio/schema.sql`、`studio/hub.py`
- Test: `studio/tests/test_schema.py`

**Interfaces（Produces）:**
- `hub.connect(db_path: Path) -> sqlite3.Connection`（`row_factory=sqlite3.Row`、`PRAGMA foreign_keys=ON`；父目录自动创建）
- `hub.init_db(conn) -> None`（幂等执行 schema.sql；FTS 虚表用 `IF NOT EXISTS` 语义）
- schema.sql 定义全部表：静态层 `resource_categories, resources, skill_packs, skills, workflow_steps, workflow_points, matrix_entries, corpus_docs, corpus_chunks, corpus_fts`；运行层 `projects, stages, tasks, assets, asset_versions, decisions, acceptance_records, events`——字段与 CHECK 枚举照 spec §5 逐字实现；`stages.gate_json TEXT`、`projects.budgets_json TEXT`、各 `*_json` 均 TEXT 存 JSON。

- [ ] **Step 1: 写失败测试**（自举 sys.path 后）：临时目录建库 → `init_db` 断言 18 张表全在（查 `sqlite_master`）；再次 `init_db` 不抛错（幂等）；`INSERT` 非法 stage status 被 ` IntegrityError` 拒绝；`corpus_fts` 为 vtable（`sql LIKE '%fts5%'`）且 `tokenize='trigram'`。
- [ ] **Step 2: 跑测试确认失败**：`python -I -m unittest studio.tests.test_schema -v` → FAIL（module 不存在）
- [ ] **Step 3: 实现** schema.sql + hub.py（签名如上，无多余函数）
- [ ] **Step 4: 跑测试通过**（同 Step 2 命令，Expected: OK）
- [ ] **Step 5: Commit**：`git add studio/ && git commit -m "feat(studio): schema + db helpers"`

### Task 2: git 基线（resource-hub 入 main，切 studio-hub 分支）

无测试任务（git 操作），验证靠命令输出。**先于一切 studio 提交？否——Task 1 的提交在 city-roam 上会随分支走；本任务必须在 Task 1 提交之前执行**（骨架代码属于 studio-hub 分支）。故实际顺序：本任务的 1–4 步先做，Task 1 的 Step 5 提交放在分支建立之后。

- [ ] **Step 1: `git checkout main`**；若被脏跟踪文件（如 PLAN.md）阻止 → `git stash push -- <被阻止的文件>` 后重试
- [ ] **Step 2: `git add resource-hub/ docs/superpowers/specs/2026-11-30-studio-hub-design.md docs/superpowers/plans/2026-11-30-studio-hub.md && git commit -m "feat: resource-hub 基线入库 + studio-hub 设计/计划"`**（只 add 这三路径，不碰工作区其他改动）
- [ ] **Step 3: `git checkout -b studio-hub`**；若 Step 1 有 stash → `git stash pop`（冲突时以 stash 内容即用户原稿为准手工合并）
- [ ] **Step 4: 验证**：`git log --oneline -1` 显示基线提交；`git status` 中 resource-hub 不再是未跟踪；当前分支 studio-hub
- [ ] **Step 5: 把 Task 1 的成果（此时仍是未提交状态）按 Task 1 Step 5 提交**到 studio-hub

### Task 3: ingest.py — JSON 源摄取（幂等 + 防漂移）

**Files:**
- Create: `studio/ingest.py`、`studio/tests/fixtures/mini/{resources,skills,workflow,matrix}.json`（每个 2–3 条的最小合法样本，字段名照 resource-hub 真实文件）
- Test: `studio/tests/test_ingest.py`

**Interfaces:**
- Consumes: `hub.connect/init_db`（Task 1）
- Produces: `ingest_all(repo_root: Path, db_path: Path) -> dict`，返回 `{"counts": {table: n}, "changed": [source...], "unchanged": [...], "seconds": float}`；`corpus_docs` 本任务只登记 data/*.json 四源（sha256），语料块在 Task 4。

- [ ] **Step 1: 写失败测试**：`ingest_all` 两次连跑 → 两次 counts 相等；第二次 `changed == []` 且 `unchanged` 含四源；`resources` 行数 == fixture 条数；篡改 fixture 后重跑 `changed` 含该源（防漂移探测）。
- [ ] **Step 2: 跑** `python -I -m unittest studio.tests.test_ingest -v` → FAIL
- [ ] **Step 3: 实现**：四源各自 parse（`INSERT OR REPLACE` 按 TEXT PK 幂等写入）；每源先比对 `corpus_docs.sha256`，没变则跳过并计入 unchanged。计数来自 `SELECT COUNT(*)` 实测。
- [ ] **Step 4: 跑测试通过**
- [ ] **Step 5: Commit**：`feat(studio): json ingest (idempotent, sha256-guarded)`

### Task 4: 语料分块 + FTS + lookup.py（检索与矩阵路由）

**Files:**
- Create: `studio/lookup.py`、`studio/tests/fixtures/{sample_skill.md,sample_llms.txt}`（含两级标题 + 中文正文 ≥3 字词 + 两字词）
- Modify: `studio/ingest.py`（扩 `ingest_all`：corpus 分块 + FTS 重建）
- Test: `studio/tests/test_lookup.py`

**Interfaces:**
- Produces: `chunk_markdown(text: str) -> list[dict]`（键 `section/content/byte_start/byte_end`，按二级标题切）；`chunk_llms(text: str) -> list[dict]`（按标题切，>200 行块再滑窗）；search/matrix 见下。
- `lookup.search(conn, query: str) -> dict`，四键：`corpus`（chunk id/doc_id/section/snippet/source_path）、`resources`、`skills`、`matrix`；`len(query) < 3` 时 corpus 走 `LIKE`。
- `lookup.matrix_route(conn, text: str) -> list[dict]`：keywords 命中（大小写不敏感）→ 按 workflow_steps.number 升序；`lookup.validate_matrix(conn) -> list[str]`（无法解析的 skill/workflow_step 引用清单，正常为空）。

- [ ] **Step 1: 写失败测试**：①分块回读：每块 `source_bytes[start:end].decode() == content`（UTF-8 字节区间自洽，注意多字节字符边界——按**行**切后再定字节区间）；②`sample_skill.md` 的 section 数 == 二级标题数；③ingest 后 `search("材质")`（2 字）经 LIKE 命中 ≥1；`search("compression")`（≥3 字）走 MATCH 命中；④`matrix_route("降面")` 返回排序正确的条目；⑤`validate_matrix` 返回 `[]`。
- [ ] **Step 2: 跑** → FAIL
- [ ] **Step 3: 实现**（ingest 扩展：corpus_docs 登记 `external/` 全部 SKILL.md + llms-full.txt + 6 教程；corpus_chunks 全量重写；`DELETE FROM corpus_fts` 后重建）
- [ ] **Step 4: 跑测试通过** + 对**真实库**冒烟：`python -I studio/ingest.py --repo-root . --db studio/db/hub.sqlite` 输出 counts 且 `validate_matrix == []`（33 技能 / 26 矩阵条数对上 resource-hub stats.json）
- [ ] **Step 5: Commit**：`feat(studio): corpus chunking + trigram FTS + search/matrix`

### Task 5: gates.py — 检查清单解析与闸门校验

**Files:**
- Create: `studio/gates.py`
- Test: `studio/tests/test_gates.py`

**Interfaces:**
- Produces: `parse_checklist(md_text: str) -> list[str]`（`## 检查清单` 节内 `- [ ]` 条目原文，无该节返回 `[]`）；`build_gate(conn, step_id: str) -> dict`（`{"step_id", "items": [{"item", "status": "pending"}]}`，教程路径来自 `workflow_steps.tutorial_path`，相对 repo_root）；`validate_stage_pass(conn, stage_id: str, repo_root: Path) -> tuple[bool, list[str]]`（违规原因列表；预算校验在 Task 7 并入此函数）。

- [ ] **Step 1: 写失败测试**：对真实教程 `resource-hub/content/workflow/01-blender-modeling.md` 断言 `parse_checklist` 返回 ≥4 条且首条含"面数"；对合成 md（无清单节）返回 `[]`；`build_gate` 产出的 item 集合 == parse 结果；`validate_stage_pass` 对全 pending 阶段返回 `(False, [未验收原因…])`。
- [ ] **Step 2: 跑** → FAIL
- [ ] **Step 3: 实现**
- [ ] **Step 4: 跑通过**
- [ ] **Step 5: Commit**：`feat(studio): checklist gate parsing + validation`

### Task 6: api.py 运行层核心（立项/阶段/任务/决策）

**Files:**
- Create: `studio/api.py`
- Test: `studio/tests/test_api_core.py`

**Interfaces:**
- Consumes: Task 1/3/5；`workflow_steps` 已由 ingest 入库（fixtures 提供步骤与教程路径——测试用 fixture 教程，路径指向 tests/fixtures 内合成 md）
- Produces（全部接受 `conn` 第一参，返回 dict 含主键 id，全部写 events，全部调 `_refresh_manifest`）:
  - `project_new(conn, name, title, brief_path, budgets, skip_steps=None) -> dict`：budgets 按词表校验（键超集/值型错 → `ValueError` 带原因）；恒建 `6 - len(skip_steps)` 条 stage（id = `f"{name}-step-{number}"`，pending，gate_json 暂为 `null`）；每个 skip 写一条 decision(topic=`stage_skip`, choice=str(number), reason)；项目 status=`planning`
  - `stage_start(conn, project_id, number) -> dict`：置 active，gate_json 由 `gates.build_gate` 快照
  - `task_add(conn, stage_id, title, detail="") -> dict`
  - `decide(conn, project_id, topic, choice, reason, sources=None, skill_used=None) -> dict`
  - `project_status(conn, project_id) -> dict`（项目 + 各阶段状态 + 验收计数 + 决策数）

- [ ] **Step 1: 写失败测试**：`project_new` 建出 6 stages；带 `skip_steps={6:"电影环节不适用"}` 建出 5 条且 decisions 含记录；非法 budgets（键 `tris_huge`、值 `"abc"`）各自 `ValueError`；`stage_start` 后 gate_json 项数 == 教程清单条数；重复 `stage_start` 已 passed 阶段被拒；`project_status` 字段齐全。
- [ ] **Step 2: 跑** → FAIL
- [ ] **Step 3: 实现**（stage 建立时先 `INSERT` 全部 6 步再删除被裁者，防漏号）
- [ ] **Step 4: 跑通过**
- [ ] **Step 5: Commit**：`feat(studio): runtime core (projects/stages/tasks/decisions)`

### Task 7: api.py 验收执行（accept / stage pass / 预算强制）

**Files:**
- Modify: `studio/api.py`、`studio/gates.py`（预算校验并入 `validate_stage_pass`）
- Test: `studio/tests/test_api_gates.py`

**Interfaces:**
- Produces:
  - `accept(conn, stage_id, item_sub, result, evidence=None, detail=None) -> dict`：item 按 `item_sub in item` 匹配 gate 项（唯一匹配，多义 → `ValueError` 列出候选）；`pass` 必须 evidence 文件存在（相对 repo_root）；`fail` 必须 detail；`skip` 必须 detail（理由）——任一不满足 `ValueError`
  - `asset_add(conn, project_id, kind, name, rel_path, stage_id=None, note="") -> dict`；`asset_version_add(conn, asset_id, rel_path, tris=None, budget_slot="tris_main", meta=None, decision_id=None) -> dict`（bytes 自动实测落库）
  - `stage_pass(conn, stage_id, repo_root) -> dict`：经 `validate_stage_pass` → 含预算校验：有实测 tris 的 version 超出 budgets[budget_slot] 区间 → 自动补 `fail` 记录（detail 注明实测/区间）并拒绝；通过则置 passed、输出复核摘要 dict（各项 result + evidence 路径）
  - `project_done(conn, project_id, approved_by) -> dict`：`approved_by` 空 → `ValueError`；全部阶段 `passed` 或（立项裁剪 `blocked`）才可 done；status=`done`

- [ ] **Step 1: 写失败测试**（Review Focus 2/4 三连 + 主流程）：①skip 无理由被拒；②evidence 路径不存在被拒；③fail 后 stage_pass 拒绝且摘要列出该项；④tris=60000 vs `[5000,50000]` → stage_pass 拒绝且 acceptance_records 自动多一条 fail；tris 改 8000 后补 pass 再 pass 成功；⑤全流程：立项→start→accept 全 pass（evidence 用 tmp 文件）→stage_pass→done（approved_by="user"）成功。
- [ ] **Step 2: 跑** → FAIL
- [ ] **Step 3: 实现**
- [ ] **Step 4: 跑通过**
- [ ] **Step 5: Commit**：`feat(studio): acceptance execution + budget enforcement`

### Task 8: manifest 冷备份 + 刷新时机

**Files:**
- Modify: `studio/api.py`（`write_manifest(conn, project_id) -> Path` + 每个变更函数末尾调用）
- Test: `studio/tests/test_manifest.py`

**Interfaces:**
- Produces: `write_manifest` 输出 `studio/projects/<name>/manifest.json`：`{"project": {...}, "stages": [{gate/acceptance 全景}..., ], "decisions": [...], "assets": [...], "generated_at"}`——**人可读、含验收明细**，作为运行层唯一冷备份。

- [ ] **Step 1: 写失败测试**（Review Focus 5）：任一变更（project_new / stage_start / accept / stage_pass / decide / asset_version_add / project_done）后读 manifest → 与库内状态一致（至少断言阶段状态、验收记录数、决策数三处）；七种变更逐一触发后 manifest mtime/内容变化。
- [ ] **Step 2: 跑** → FAIL
- [ ] **Step 3: 实现**（`_refresh_manifest` 集中实现，变更函数统一收口调用；失败不阻塞主操作但记 events）
- [ ] **Step 4: 跑通过**
- [ ] **Step 5: Commit**：`feat(studio): manifest cold-backup on every mutation`

### Task 9: cli.py — 命令面（JSON 输出）

**Files:**
- Create: `studio/cli.py`
- Test: `studio/tests/test_cli.py`

**Interfaces:**
- Consumes: ingest/lookup/api 全部函数
- Produces: `main(argv: list[str]) -> int`；全局参 `--db`（默认 `<repo_root>/studio/db/hub.sqlite`）、`--repo-root`（默认自动推断 `parents[1]`）；子命令：`ingest / search <q> / matrix <q> / project new|status|done / stage start|pass / task add / asset add|version / decide / accept`——全部 JSON 到 stdout（`ensure_ascii=False, indent=2`）；错误 → stderr JSON `{"error": ...}` + 退出码 2。

- [ ] **Step 1: 写失败测试**（进程内调 `main`，`contextlib.redirect_stdout` 捕 JSON；用 tmp db）：`ingest`（fixture repo_root）输出 counts；`project new` → JSON 含 id；`stage pass` 对未验收阶段退出码 2 且 stderr 含 error；`search` 输出四键结构。
- [ ] **Step 2: 跑** → FAIL
- [ ] **Step 3: 实现**（argparse 子解析器；除 project new 外命令取 `--project` 名解析 id）
- [ ] **Step 4: 跑通过** + 真库冒烟：`python -I studio/cli.py search draco --db studio/db/hub.sqlite` 命中语料
- [ ] **Step 5: Commit**：`feat(studio): cli surface (json out)`

### Task 10: 端到端演练 + README + 技能文档更新 + 终验收

**Files:**
- Create: `studio/README.md`（命令速查 + 工作区惯例 + 演练记录）；`studio/tests/fixtures/drill/triangle_glb.py`（手写最小合法 GLB 生成器：单三角 ≤500 tris，零依赖，输出 `exports/drill.glb`）
- Modify: `resource-hub/skills/hub-resource-lookup/SKILL.md`、`resource-hub/skills/web3d-content-pipeline/SKILL.md`（第 1 步检索改为"查库优先：`python -I studio/cli.py search|matrix`，库不存在时回退文件检索"）
- Test: 无新增单测（本任务验证 = 演练 + 终验收清单）

**Interfaces:** Consumes 全部前序任务。

- [ ] **Step 1: 演练项目走全流程**（真实库）：`ingest` → `project new drill --budgets {五档默认}` + `--skip-step 6 --reason 电影扩展不适用` → `stage start 1` → 生成 drill.glb（tris=2 记 budget_slot `tris_background`）→ `asset add/version` → 逐项 accept（Blender 专属项诚实 skip 带理由；可机械验证项 pass 带 evidence 日志）→ `stage pass` → 阶段 2–5 同法（scene/page 用最小合法 HTML+GLB 引用页，evidence 为服务日志 0 报错记录）→ `project done --approved-by user` → `project status` 全景回放
- [ ] **Step 2: README 落盘**（含演练输出的 status JSON 存档）
- [ ] **Step 3: 技能文档更新**（两处各 2–4 行，保留原文件其余内容）
- [ ] **Step 4: 终验收（spec §10 六条逐项留证）**：①幂等（ingest 连跑两次 counts/sha256 一致输出）；②`search 材质` 与 `search draco` 均命中带路径；③`validate_matrix == []`；④闸门拒绝（演练中已见 fail 拒绝记录，存 manifest）；⑤演练 status 全景；⑥零第三方依赖（`python -I` 全程）
- [ ] **Step 5: Commit**：`feat(studio): e2e drill + docs + skill integration`，随后跑 verification-before-completion

---

## Self-Review 记录

1. **Spec 覆盖**：G1→Task 1/4；G2→Task 3/4；G3→Task 4/6/7/8/9；G4→Task 1/6/8；G5→Task 5/6/7；G6→Task 10；§10 六条→Task 10 Step 4；git 基线→Task 2。无缺口。
2. **步骤扫描**：每步单一动作；实现步只给签名与判定规则，函数体留给实现者；无 TBD。
3. **类型一致**：`validate_stage_pass(conn, stage_id, repo_root)` 签名 Task 5 定义、Task 7 并入预算校验时复用同名；`accept` 的 item 匹配规则两处一致；manifest 键名 Task 8 定义、演练 Task 10 引用一致。
4. **Review Focus**：五条各归 Task 4/7/3/7/8 的测试，已在上文标注。
5. **比例**：计划以签名/断言/命令为主，无成段函数体转录。
