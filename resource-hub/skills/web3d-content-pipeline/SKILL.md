---
name: web3d-content-pipeline
description: Orchestrator for producing Web 3D content via the local resource hub. Use when the user asks to build, design, or optimize any Three.js/Blender asset, scene, viewer, or web 3D page — routes the request through the dispatch matrix (data/matrix.json): retrieve from the hub database, make design decisions, invoke the matching installed skill, then verify with the workflow checklist.
---

# Web3D 内容生产流水线（检索 → 设计 → 技能 → 工作流 → 交付）

本技能是资源中心的调度入口。收到任何 Web 3D / Blender→Three.js 相关需求时，按以下五步执行，不要跳步。

## 第 1 步 · 检索（查矩阵，不靠记忆）

**先查 studio 库（推荐）**：`python -I studio/cli.py search "<关键词>"` 与 `matrix "<需求>"`；命中自带 `skill` / `workflow_step` / `sources`，并可用 `project new` / `stage start|pass` / `accept` 把决策与验收落库（详见 `studio/README.md`）。库不可用时再走下面的文件检索。

打开调度矩阵 `resource-hub/data/matrix.json`（或 `web/data.json` 的 `web3d_matrix` 字段），
按需求关键词匹配 `keywords` 得到：`skill`（要用的技能）、`workflow_step`（对应教程）、`sources`（语料落点）。
一条需求命中多个条目时，全部列出并按管线顺序排（建模 1 → 材质 2 → 导出 3 → 场景 4 → 部署 5）。

补充检索：
- API 细节 → `grep -n "关键词" resource-hub/external/threejs/llms-full.txt`（官方 r186 语料，优先于记忆）
- 技能正文 → `resource-hub/external/repos/**/<skill>/SKILL.md`（已安装到 `~/.agents/skills/`，可直接触发）

## 第 2 步 · 设计（定预算与选型，写进方案）

按下表先给用户确认关键决策，再动手：

| 决策点 | 依据 | 出处 |
|---|---|---|
| 面数预算 | 主体 5k–50k tris；场景建筑 2k–20k；背景件 <500 | workflow 01 |
| 格式/压缩 | 交付 GLB + Draco 或 Meshopt；贴图 ≤2048、2 的幂 | workflow 03 |
| 材质路线 | 实时 PBR（MeshStandardMaterial）或烘焙 BaseColor/光照 | workflow 02 |
| 性能手段 | InstancedMesh / LOD / 降 pixelRatio / 关后处理阶梯 | workflow 05 |

## 第 3 步 · 技能执行

调用矩阵指定的已安装技能（`~/.agents/skills/<skill>/SKILL.md` 已随安装就位），
按该技能的步骤操作 Blender 或生成 Three.js 代码。写 Three.js 代码时：
- import 用 importmap / 打包器（`three` + `three/addons/`），禁止 r128 时代全局脚本
- 本地验证必须 `python -m http.server`，`file://` 下模块与 fetch 均被 CORS 拦截

## 第 4 步 · 工作流验收

读 `resource-hub/content/workflow/0<step>-*.md`（步骤号来自矩阵命中），执行文末检查清单：
面数达标 / UV 无重叠 / GLB 体积与压缩 / 材质还原 / 拾取交互 / 0 控制台报错（截图留档，沿用本作品集惯例）。

## 第 5 步 · 回写数据集（可选但推荐）

产生了新的可复用资源/结论时，把它登记进 `data/resources.json` 或对应教程，
然后跑 `python -I resource-hub/scripts/build_dataset.py` 重建 `web/data.json`，保持检索库最新。

## 路径速记

- 数据库：`data/*.json`（resources / skills / workflow / matrix）
- 语料：`external/threejs/llms-full.txt`、`external/repos/*/**/SKILL.md`
- 教程：`content/workflow/01..05-*.md`
- 前台：`cd resource-hub/web && python -m http.server 8792`
