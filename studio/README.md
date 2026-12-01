# Studio 生产中台（3D 内容生产工作流）

> **定位**：`resource-hub/` 是知识源头（资源目录 / 技能语料 / 教程 / 调度矩阵）；`studio/` 是生产运行时（项目状态 / 阶段闸门 / 产物与验收留痕）。
> 两者通过 `ingest` 单向同步：结论要回写时，改 `resource-hub/data/*.json` 后重建库，不在 studio 里造第二份真相。

主用户是 AI 代理；人只做投喂需求与最终验收（`project done --approved-by`）。

## 快速开始

```bash
# 0) 建库（幂等；db 文件 git 忽略，可随时重建）
python -I studio/cli.py --repo-root . --db studio/db/hub.sqlite ingest

# 1) 检索（一次返回四类命中：语料 / 资源 / 技能 / 矩阵）
python -I studio/cli.py search 材质
python -I studio/cli.py matrix 降面

# 2) 立项（恒建全部阶段；仅立项时可裁剪，必须带理由）
python -I studio/cli.py project new demo --title 演示 --brief studio/projects/demo/brief.md \
  --budgets '{"texture_max":2048}' --skip-step 6 电影扩展不适用

# 3) 阶段：开阶段 → 逐项验收 → 闸门放行
python -I studio/cli.py stage start --project demo --number 1
python -I studio/cli.py accept --project demo --number 1 --item 面数 --result pass --evidence evidence/xx.json
python -I studio/cli.py stage pass --project demo --number 1

# 4) 完工（approved_by 非空；所有现存阶段 passed）
python -I studio/cli.py project done demo --approved-by user
python -I studio/cli.py project status demo
```

全局参 `--db` / `--repo-root` 必须写在子命令**之前**（argparse 子解析器限制）。
所有命令输出 UTF-8 JSON（`ensure_ascii=False, indent=2`）；错误写 stderr JSON 并返回退出码 2。

## 命令速查

| 命令 | 作用 |
|---|---|
| `ingest` | 四源 JSON + 语料/教程幂等入库（sha256 防漂移，FTS5 trigram 重建） |
| `search <q>` | 语料块 / 资源 / 技能 / 矩阵四类检索（<3 字中文自动 LIKE 回退） |
| `matrix <q>` | 调度矩阵路由，按 `workflow_step` 升序 |
| `project new <name>` | 立项：校验五档预算，建全部阶段，裁剪项落 decisions |
| `project status <name>` | 项目 / 阶段 / 验收计数 / 决策数全景 |
| `project done <name> --approved-by` | 完工（全部现存阶段 passed 才允许） |
| `stage start --project P --number N` | 开阶段并快照教程检查清单为 gate |
| `stage pass --project P --number N` | 硬校验闸门 + 预算，通过则 passed 并输出复核摘要 |
| `task add --project P --number N --title T` | 阶段任务登记 |
| `asset add --project P --kind K --name N --path R` | 产物登记（kind: model/texture/glb/scene/page/screenshot/doc/data） |
| `asset version --project P --asset-id I --path R --tris N --slot S` | 版本登记（bytes 实测；预算槽 tris_main/tris_building/tris_background） |
| `decide --project P --topic/--choice/--reason` | 选型决策落库（可带语料 sources / skill_used） |
| `accept --project P --number N --item SUB --result pass/fail/skip` | 逐项验收（pass 带 evidence；fail/skip 带 detail） |

## 闸门语义（硬规则）

- 阶段标记 `passed` 的唯一条件：**无 fail**；`pass + skip` 覆盖全部 gate 项；`skip` 必须带理由；`pass` 的 evidence 文件必须真实存在。
- 预算强制：每个资产取**最新版本**的实测 `tris`，落在对应预算槽区间；超标时 `stage pass` 自动补 fail 记录并拒绝。
- 预算五档词表（`project new` 校验，缺省补全）：
  `tris_main [5000,50000]` / `tris_building [2000,20000]` / `tris_background [0,500]` /
  `texture_max 2048` / `compression draco|meshopt|none`。
- 阶段恒建；`--skip-step N REASON` 仅限立项时，落 `decisions(topic=stage_skip)`；事后无跳过通道。
- 状态迁移全走 api → 同事务写 `events`；每次迁移自动刷新 `manifest.json`（冷备份，入 git）。

## 工作区惯例

```
studio/
├── cli.py / api.py / ingest.py / lookup.py / gates.py / hub.py
├── schema.sql                  # 全部 DDL（18 表 + FTS5 trigram）
├── db/hub.sqlite               # 单文件库（git 忽略，可重建）
└── projects/<name>/
    ├── brief.md                # 需求原文（人写的投喂物）
    ├── manifest.json           # 每次状态迁移自动刷新的全景冷备份（人可读）
    ├── assets/                 # 中间资产（blend/贴图/obj…）
    ├── exports/                # 交付资产（GLB/页面…）
    └── evidence/               # 截图/日志/验收留档
```

库内存相对仓库根的路径。冷库恢复：静态层 `ingest` 重建；运行层以 `projects/<name>/manifest.json` + evidence 文件为准（首期未做 manifest 反向导入命令）。

## 六步工作流

对齐 `resource-hub/data/workflow.json`：1 建模优化 → 2 PBR 材质 → 3 导出压缩 → 4 Three.js 场景 → 5 部署监控 → 6 电影扩展（可按项目裁剪）。

## 端到端演练（drill，2026-12-01）

单三角 GLB + 离线 Three.js 查看器，走完 1–5 阶段；阶段 6 立项时裁剪。

| 阶段 | pass / skip | 结果 | 主要证据 |
|---|---|---|---|
| 1 建模与优化 | 3 / 2 | passed | `triangle_glb.json`（tris=1、bbox、命名） |
| 2 PBR 材质 | 1 / 4 | passed | `triangle_glb.json`（glTF PBR 字段） |
| 3 导出压缩 | 2 / 3 | passed | 体积 848 B、场景图单节点 |
| 4 Three.js 场景 | 4 / 0 | passed | `browser-verify.json` + `viewer.png`（悬停/点击/0 报错/drawCalls=1） |
| 5 部署监控 | 3 / 2 | passed | `serve.json`（8 资源全 200、0×404） |

机械可验证项用 `pass` + evidence；Blender GUI 专属项与无法在 IAB/headless 复测的 fps 项诚实 `skip` 并写理由。闸门拒绝发生在逐项验收之前：`stage pass` 退出码 2，原文存 `evidence/stage1-reject.json`。

交付物：`exports/drill.glb`（848 B，单三角）、`exports/drill.html`（importmap + 本地 three r186，悬停高亮 + 点击信息卡）、`exports/vendor/`（离线 three/GLTFLoader/OrbitControls）。复跑：

```bash
python -I studio/tests/fixtures/drill/triangle_glb.py --output studio/projects/drill/exports/drill.glb
cd studio/projects/drill/exports && python -m http.server 8793
# 浏览器打开 http://127.0.0.1:8793/drill.html
```

### status JSON 节选（完整存档：`evidence/drill-status.json`）

<details>
<summary>展开完整 project status</summary>

```json
{
  "id": "drill",
  "name": "drill",
  "title": "单三角 GLB 端到端演练",
  "status": "done",
  "budgets": {
    "tris_main": [5000, 50000],
    "tris_building": [2000, 20000],
    "tris_background": [0, 500],
    "texture_max": 2048,
    "compression": "draco"
  },
  "stages": [
    {"id": "drill-step-1", "number": 1, "step_id": "step-1-modeling", "status": "passed", "acceptance": {"pass": 3, "fail": 0, "skip": 2}, "tasks": 0},
    {"id": "drill-step-2", "number": 2, "step_id": "step-2-pbr", "status": "passed", "acceptance": {"pass": 1, "fail": 0, "skip": 4}, "tasks": 0},
    {"id": "drill-step-3", "number": 3, "step_id": "step-3-export", "status": "passed", "acceptance": {"pass": 2, "fail": 0, "skip": 3}, "tasks": 0},
    {"id": "drill-step-4", "number": 4, "step_id": "step-4-scene", "status": "passed", "acceptance": {"pass": 4, "fail": 0, "skip": 0}, "tasks": 0},
    {"id": "drill-step-5", "number": 5, "step_id": "step-5-deploy", "status": "passed", "acceptance": {"pass": 3, "fail": 0, "skip": 2}, "tasks": 0}
  ],
  "decisions": 1,
  "acceptance": {"pass": 13, "fail": 0, "skip": 11}
}
```

</details>

完整验收明细见 `projects/drill/manifest.json`（含每个 gate 项、evidence 路径、`approved_by` 与 events 审计流）。

## 终验收记录（设计文档 §10）

| # | 验收项 | 结果 | 证据 |
|---|---|---|---|
| 1 | ingest 幂等 | counts 相同；第二次 `changed=[]`、44 源 unchanged | `evidence/acceptance/idempotency.json` |
| 2 | 中文/英文检索带溯源 | `材质` 8 命中（教程路径）、`draco` 8 命中（SKILL.md 路径） | `evidence/acceptance/search-and-matrix.json` |
| 3 | 矩阵引用全解析 | `validate_matrix == []`（26 条 / 33 技能 + 本地 2） | 同上 |
| 4 | 闸门有效 | 未验收 `stage pass` 退出码 2；fail/缺证据/skip 无理由由单测覆盖 | `evidence/acceptance/gate-rejection.json`、`final-tests.txt` |
| 5 | 演练全景可回放 | 5 阶段 passed、13 pass / 11 skip、project done | `evidence/drill-status.json`、`manifest.json` |
| 6 | 零第三方依赖 | 全部命令 `python -I`；64 测试全绿 | `evidence/acceptance/final-tests.txt` |

## 已知边界

- `asset_versions.budget_slot` 为运行时派生列（设计文档字段清单外的一处补充）；旧库不会自动迁移，删 `db/hub.sqlite` 重建即可。
- `skill_packs` 中 `local` 包是 ingest 从 `resource-hub/skills/` 派生出的合成包（用于矩阵校验），不是 `data/*.json` 的第五个包。
- fps 在 IAB / headless 环境因 rAF 节流无法实测；drill 以 tris=1、drawCalls=1、首屏资源大小记录基线，fps 项诚实 skip。
- evidence 目前只硬校验「仓库内相对路径 + 真实文件」，未存内容哈希；文件被替换不会被发现（评审 deferred，后续加 `evidence_sha256`）。
- `tasks` 只有登记没有状态推进 API；`project status` 已能回放 decisions/assets/acceptance 明细，完整回放以 manifest 为准。
- `05-deploy-monitor.md` 的清单节已统一为 `## 检查清单`（原为 `## 部署清单`），否则该阶段 gate 会为空。
