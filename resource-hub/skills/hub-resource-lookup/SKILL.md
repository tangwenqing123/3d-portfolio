---
name: hub-resource-lookup
description: Consult the local Three.js & Blender resource hub (dataset, skill packs, workflow tutorials, fetched official corpus) when building or debugging Web 3D work. Use when the user asks about Three.js/Blender APIs, glTF export options, PBR mapping, asset pipeline decisions, or wants to find the right skill pack for a Blender→Three.js task.
---

# Resource Hub Lookup（资源中心检索）

本工作区有一个系统化的 Three.js & Blender 资源中心：`resource-hub/`。
在动手写 Three.js/Blender 相关代码前，优先查它而不是凭记忆——尤其 API 细节。

## 数据地图

| 要查什么 | 去哪里 |
|---|---|
| 结构化资源目录（41 条外链：文档/工具/社区） | `resource-hub/data/resources.json` |
| 技能包目录 + 每个技能的真实文件路径 | `resource-hub/data/skills.json`（enriched 版在 `web/data.json`） |
| Blender→Three.js 五步工作流要点 | `resource-hub/data/workflow.json` |
| 中文实战教程（含检查清单） | `resource-hub/content/workflow/01..05-*.md` |
| Three.js 官方完整 API 语料（372KB，AI 适用） | `resource-hub/external/threejs/llms-full.txt` |
| 33 个真实技能包正文（SKILL.md） | `resource-hub/external/repos/*/**/SKILL.md` |

## 检索方法

0. **查库优先（studio 中台）**：`python -I studio/cli.py search <关键词>` 与 `matrix <需求>` 一次返回语料 / 资源 / 技能 / 矩阵命中并带 `source_path` 溯源；库不存在时先 `python -I studio/cli.py ingest`（详见 `studio/README.md`）。以下文件检索法是库不可用时的回退。
1. **API 细节**：先 `grep -n "关键词" external/threejs/llms-full.txt`，命中段落即官方当前写法（r186），避免过时 API。
2. **建模→导出→烘焙问题**：按技能目录匹配——降面查 `threejs-product-lowpoly`、贴图查 `threejs-product-basecolor`、布光查 `threejs-product-lighting`、光影进贴图查 `threejs-product-light-bake`、一键 GLB+查看器查 `threejs-export`（路径见 `data/skills.json` 的 `authored_skills[].real_path`）。
3. **流程性问题**（面数预算/坐标系/压缩选择）：读对应 `content/workflow/0X-*.md`，文末有检查清单。
4. 数据集改动后先跑 `python -I resource-hub/scripts/build_dataset.py` 再引用，保证 `web/data.json` 与源数据一致。

## 原则

- 语料里查到的 API 写法优先于记忆；语料与记忆冲突时以 `llms-full.txt` 为准并提示版本。
- 只读检索；`external/` 是抓取产物，不要手改（重抓用 `scripts/fetch_external.py`）。
