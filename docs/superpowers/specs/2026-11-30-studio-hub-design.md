# Studio 生产中台 — 设计文档（数据库 + 端到端工作区）

> 日期：2026-11-30 · 状态：待用户审批 · 路线：A（用户已选定）
> 主用户：AI 代理（ZCode）。人在环中做导演与验收，不做手工操作。

## 1. 意图与背景

**Why**：本仓库已有一个知识层（`resource-hub/`：42 条资源、33 篇技能语料、6 步工作流教程、26 条调度矩阵），以及一个调度入口技能（`web3d-content-pipeline` 五步：检索→设计→技能→验收→回写）。但它是**只读的**：没有项目实例、没有任务进度、没有产物登记、没有验收记录。用户的目标是：

> 投喂内容/需求 → AI 代理按需查询数据库 → 完成设计计划 → 产出**工业化**3D 内容。

"工业化"在此定义为四个可检验的属性：**状态可查**（任何项目/阶段/任务的当前状态）、**过程可信**（每阶段过验收闸门才能放行）、**产物可溯**（哪个技能×哪段语料×哪个决策产出了哪个文件）、**断点续做**（任何时刻可以捡起任何项目继续）。本设计把 resource-hub 从"图书馆"升级为"生产线"。

## 2. 目标 / 非目标 / 反目标

### 目标
- **G1 数据库**：单文件 SQLite（`studio/db/hub.sqlite`），三层结构：静态层（知识）、运行层（生产状态）、溯源层（决策与出处）；FTS5 trigram 全文索引覆盖中文语料检索。零第三方 Python 依赖（标准库 `sqlite3`，本机 3.50.4 支持 trigram）。
- **G2 摄取管道**：`ingest.py` 把 `resource-hub/data/*.json` + `external/` 语料幂等重建入库（语料按标题分块），带计数/sha256 校验。
- **G3 代理接口**：`cli.py`（人/代理共用）+ `api.py`（供代理 import），全部 JSON 输出；覆盖检索、矩阵路由、项目/阶段/任务推进、资产登记、决策记录、验收。
- **G4 工作区惯例**：`studio/projects/<name>/`（brief / assets / exports / evidence），路径入库。
- **G5 管线状态机**：项目 → 6 阶段（对齐 workflow.json）→ 任务；**闸门语义**：阶段标记 passed 的唯一条件 = 该阶段全部检查项 pass（或带理由 skip）且 evidence 文件存在。
- **G6 生态集成**：矩阵查询走 DB；技能触发沿用 `~/.agents/skills/`；可复用结论回写 `resource-hub/data/*.json`（真相源头不变）再重建库；完工后更新 `web3d-content-pipeline` / `hub-resource-lookup` 两个技能文档指向 studio。

### 非目标（本期不做）
- 不做网络服务、多用户、认证；不做 GUI 操作界面。
- 不做实时渲染/DCC GUI 集成（Blender 仅 headless）。
- 不重写 resource-hub 现有前台；只读 web 驾驶舱仅留接口（`export-dashboard`），后期可选。
- 不引入第三方 Python 依赖、不引入构建步骤。

### 反目标（即使技术上跑通也算失败）
- 变成一套需要人手工操作的"管理软件"（主用户是代理）。
- 静态层与 `data/*.json` 出现两份真相漂移而无校验报警。
- 允许无验收记录的阶段被标记完成。
- 检索退回"凭记忆"（语料命中必须带溯源路径）。

## 3. 约束

- 平台：Windows + Git Bash + Python `-I` 运行（仓库既有惯例）。
- 离线可用；最终产物页 0 控制台报错。
- 文档中文；命名沿用仓库惯例（`docs/superpowers/specs|plans/`）。
- 与 resource-hub 并存关系：**resource-hub = 知识源头（真相），studio = 生产运行时（派生+状态）**。静态层只由 ingest 写入，运行层只由代理工作流写入。
- 当前 git 分支为 `city-roam`（有未提交改动）：studio 开工时新建独立分支 `studio-hub`，不混用计划与分支（superpowers 多项目规则）。
- **git 基线**（评审后定的决策）：开工 Phase 0 先把 `resource-hub/` 整目录提交到 `main` 作为干净基线（只提交该路径，不触碰工作区其他未提交改动），再从 main 切出 `studio-hub` 分支开发——保证"真相源头"有版本兜底，G6 回写可回滚。备选（随 studio-hub 一起提交）已被否：基线与开发混史。

## 4. 方案对比（用户已选 A）

| | A. SQLite 生产中台（✅ 选定） | B. JSON+索引层加固 | C. Web 全功能工作台优先 |
|---|---|---|---|
| 状态可查/闸门/溯源 | 全部落库，强 | 散文件模拟，弱 | 可做但重心错位 |
| 中文语料检索 | FTS5 trigram，亚秒 | 只能 grep | 依赖后端 |
| 离线/零依赖惯例 | 完全符合 | 符合 | 需起服务，违背 |
| 投入 | 最大 | 最小 | 大 |
| 为什么 | 主用户是代理，工业属性三要素只有 A 全给 | 过渡方案，漂移风险 | 人要的是产出不是软件 |

C 的合理内核（只读驾驶舱）保留为后期可选项（见 G6 / 非目标）。

## 5. 数据库设计

### 5.1 静态层（知识，ingest 派生，运行期只读）

```sql
-- 资源目录（resources.json → 6 类 42 条）
resource_categories(id TEXT PK, name, icon, position)
resources(id TEXT PK, category_id FK, name, url, note, position)

-- 技能包与技能（skills.json）
skill_packs(id TEXT PK, name, subtitle, repo, url, tag)
skills(id TEXT PK, pack_id FK, name, title, real_path, installed_path, bytes)

-- 工作流（workflow.json → 6 步）
workflow_steps(id TEXT PK, number INT, title, goal, tutorial_path, tutorial_sha256)
workflow_points(id TEXT PK, step_id FK, term, desc, position)

-- 调度矩阵（matrix.json → 26 条）
matrix_entries(id TEXT PK, task, keywords_json, skill, workflow_step, sources_json, position)

-- 语料库（external/ 33 篇 SKILL.md + llms-full.txt，分块入库）
corpus_docs(id TEXT PK, kind TEXT CHECK(kind IN ('skill_md','llms_txt','tutorial')),
            source_path, sha256, bytes, mtime)
corpus_chunks(id INTEGER PK AUTOINCREMENT, doc_id FK, section, ord INT,
              content, byte_start INT, byte_end INT)
-- FTS5 trigram 虚表：corpus_fts(content, section)，与 corpus_chunks 同步重建
```

要点：
- **分块策略**（我的决策）：SKILL.md / 教程按二级标题分块；`llms-full.txt` 按其标题结构分块，超长块再按 200 行滑窗切。每块记录 byte 区间，检索命中可直接定位原文。
- **防漂移**：ingest 时对每个源文件记录 sha256；重复 ingest 先校验，源变了才重建对应表，并输出变更报告。

### 5.2 运行层（生产状态，代理工作流写入）

```sql
projects(id TEXT PK, name TEXT UNIQUE, title, brief, brief_path,
         status TEXT CHECK(status IN ('planning','active','done','archived')),
         budgets_json,          -- {"tris_main":[5000,50000],"texture_max":2048,"compression":"draco",...}
         created_at, updated_at)

stages(id TEXT PK, project_id FK, step_id FK, number INT,
       status TEXT CHECK(status IN ('pending','active','blocked','passed','failed')),
       gate_json,               -- 开阶段时从教程检查清单快照的逐项检查单
       started_at, passed_at)

tasks(id INTEGER PK AUTOINCREMENT, stage_id FK, title, detail, status, ord)

assets(id INTEGER PK AUTOINCREMENT, project_id FK, stage_id FK NULL,
       kind TEXT CHECK(kind IN ('model','texture','glb','scene','page','screenshot','doc','data')),
       name, rel_path UNIQUE, note)

asset_versions(id INTEGER PK AUTOINCREMENT, asset_id FK, version INT,
               rel_path, bytes INT, tris INT NULL, meta_json, decision_id FK NULL, created_at)

decisions(id INTEGER PK AUTOINCREMENT, project_id FK, topic,   -- 面数预算/格式压缩/材质路线/性能手段…
          choice, reason, sources_json,                        -- 语料落点/矩阵条目 id
          skill_used, created_at)

acceptance_records(id INTEGER PK AUTOINCREMENT, stage_id FK, item TEXT,
                   result TEXT CHECK(result IN ('pass','fail','skip')),
                   evidence_rel_path NULL, detail, checked_at)

events(id INTEGER PK AUTOINCREMENT, project_id NULL, kind, detail_json, created_at)
```

要点：
- **闸门实现**：创建 stage 时从对应教程的「检查清单」节解析 `- [ ]` 条目快照进 `gate_json`，并为每项建空 `acceptance_records`。`stage pass` 命令**硬校验**：无 fail、pass+skip=全部、skip 必须带理由、pass 项的 evidence 文件必须存在于磁盘。
- **闸门权威性**（评审后定的决策）：验收由代理执行，但 pass/skip 必须出示**机器可查证据**（截图、实测数值、日志文件）；每阶段 `stage pass` 输出一份供人复核的摘要；`project done` 需要用户在对话中一句话确认，落库记录 `approved_by`。默认节奏最快；用户随时可收紧为逐阶段确认（cli 预留 `--approved-by` 参数位）。
- **阶段裁剪纪律**（评审后定的决策）：项目**恒建 6 阶段**；确不适用的阶段只允许在**立项时**用 `--skip-step <n> --reason <…>` 显式裁剪（落 decisions 表），事后不可补跳、不可静默漏建——防止自动裁剪从后门撕开闸门语义。
- **溯源链**：`decision（选型+语料出处）→ asset_version（产物+实测 tris/体积）→ acceptance_record（逐项验收+截图）`，任一产物可回答"谁、依据什么、怎么做出来的、怎么验的"。
- **预算**：项目级 `budgets_json` 承接 workflow.json 的预算口径，采用**固定五档词表**（`tris_main` / `tris_building` / `tris_background` / `texture_max` / `compression`，即单体 5k–50k / 场景建筑 2k–20k / 背景件 <500 / 贴图 ≤2048 / GLB+Draco 或 Meshopt），`project new` 时校验；`asset_versions.tris` 记实测值，`accept` **自动比对，超标即记 fail**（可带理由 skip 申诉，全程留痕）。

### 5.3 检索语义

`search` 一次返回四类命中（语料块 / 资源条目 / 技能 / 矩阵条目），每条带路径与出处；`matrix <需求>` 只走矩阵路由并按管线阶段排序。中文依赖 trigram 子串匹配（实测 SQLite 3.50.4 支持；3.34+ 即可），不做分词器定制。实现注记（评审实测）：trigram 对**两字**中文词 `MATCH` 不命中，`search` 对 <3 字查询须回退为 FTS 表上的 `LIKE '%…%'`（trigram 索引仍可加速），验收标准 2 据此口径。

## 6. 工作区结构

```
studio/                          # 与 resource-hub 平级，新建
├── cli.py                       # 命令入口（唯一安装面；python -I 运行）
├── api.py                       # 供代理 import 的函数层（cli 的薄封装反转为 api 为主）
├── ingest.py                    # 静态层摄取（幂等）
├── gates.py                     # 教程检查清单解析 + 闸门校验
├── schema.sql                   # 全部 DDL（含索引）
├── db/hub.sqlite                # 单文件库（git 忽略，可随时重建）
└── projects/
    └── <name>/
        ├── brief.md             # 需求原文（人写的投喂物）
        ├── manifest.json        # 状态快照：每次状态迁移自动刷新（运行层冷备份，git 追踪）
        ├── assets/              # 中间资产（blend/贴图/obj…）
        ├── exports/             # 交付资产（GLB/页面…）
        └── evidence/            # 截图/日志/验收留档
```

库内存相对仓库根的路径；`projects/` 内容入 git，`db/*.sqlite` 忽略。
**持久化策略**（评审后定的决策）：静态层可由 ingest 幂等重建；**运行层的持久性由 `projects/<name>/` 承担**——manifest 随每次状态迁移自动刷新（含阶段/验收/决策全景），evidence 文件直接落盘，二者均入 git，库文件损坏时可冷恢复；"从 manifest 重建运行层"的导入命令列为建设者可选项（首期可不做）。平铺脚本风格沿用 `resource-hub/scripts/` 惯例。

## 7. 代理标准工作流（接到需求后的固定动作）

1. **检索**：`matrix <需求>` + `search <关键词>` → 得技能、工作流步骤、语料落点（不靠记忆）。
2. **设计**：定预算与选型 → `decide` 逐条落库（含出处），重大分叉先问用户。
3. **立项**：`project new`（brief 落盘）→ stages 依 workflow.json 生成（**恒 6 阶段**；确不适用者仅限立项时 `--skip-step --reason` 显式裁剪并落 decisions，见 §5.2 裁剪纪律）。
4. **执行**：逐阶段 active → 调用矩阵指定技能干活 → 中间产物 `asset add`。
5. **验收**：逐检查项 `accept`（pass 带 evidence / fail 带 detail → 回到 4 修复）→ 全过后 `stage pass`。
6. **交付与回写**：全部阶段 passed → `project done` → `manifest` 导出 → 新可复用结论回写 `resource-hub/data/*.json` → `ingest` 重建。
7. 全程 `events` 留审计日志；任何时刻可 `status <project>` 查看进度全景。

## 8. 交付物清单

0. **git 基线**：`resource-hub/` 整目录提交入 `main`（只动该路径），从 main 切 `studio-hub` 分支。
1. `studio/` 全套（schema.sql / ingest.py / gates.py / api.py / cli.py）+ 空库初始化。
2. `resource-hub` 两个技能文档更新（指向 studio 运行时层，第 1 步检索改为查库优先）。
3. 端到端演练项目 1 个（小型真实资产，走完 6 步，产物与验收记录入库）。
4. `docs/superpowers/plans/2026-11-30-studio-hub.md`（执行计划，设计批准后另出）。
5. README（studio/ 内，含命令速查与工作区惯例）。

## 9. 留给建设者的决策

- CLI 子命令命名/别名、参数细节；api.py 函数签名。
- corpus_chunks 分块粒度微调（超长块阈值、滑窗步长）。
- `events` 表写入粒度（建议：每次状态迁移一条，成本低，首期实现）。
- ingest 进度输出格式；manifest.json 字段取舍。
- "从 manifest 重建运行层"的导入命令（可选，首期可不做）。
- 演练项目的具体题材（建议小型：单件低模 GLB + 查看器页，可复用 parts-showcase 经验）。

## 10. 本设计的验收标准

1. **幂等**：`ingest` 连跑两遍，静态层行数与各 doc sha256 完全一致。
2. **中文检索**：`search "材质"` 与 `search "draco"` 均命中带溯源路径的语料块。
3. **矩阵路由**：26 条 entries 全部可解析（skill ↔ skills 表、workflow_step ↔ steps 表），沿用 resource-hub 校验口径。
4. **闸门有效**：对含 fail 项的 stage 执行 pass 被拒绝并报原因；evidence 缺失同样拒绝。
5. **端到端**：演练项目走完 6 步，`status` 可完整回放进度/决策/产物/验收。
6. **零依赖**：仅标准库；Windows Git Bash 下 `python -I` 可跑；库重建 < 5 秒。

## 11. 体量评估

一个完整项目的量级（与 resource-hub 本体相当）：数据库+摄取约 40%，API/CLI 约 25%，闸门+状态机约 15%，演练与文档约 20%。执行计划将分 3 个 phase（库+检索 → 管线+闸门 → 演练+集成）。
