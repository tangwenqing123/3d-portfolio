# 3D 求职作品集 — 执行计划

> 设计已确认（对话中用户确认的三大项目方案），本文件按 superpowers 要求落盘。
> 执行顺序：项目二（零件展台）→ 项目一（城市漫游）→ 项目三（AI 识别）。

## 项目路线图

| 项目 | 数据集 | 目录 | 状态 |
|---|---|---|---|
| 🔧 零件交互展台 | ABC Dataset（真实分块 7.9GB，程序化零件先行） | `parts-showcase/` | ✅ **完成**（Phase 1 + Phase 2，V1–V6 验收通过） |
| 🌐 城市虚拟漫游 | OSM XML（Overpass mail.ru 镜像，实测可用；主站不可达） | `city-roam/` | ✅ **完成**（V1–V8 验收通过，五截图+离线断言） |
| 🤖 3D 物体 AI 分类 | ModelNet40（普林斯顿官网直下） | `model-classifier/` | ✅ **完成**（可运行；仓库权重来自 4 个 epoch，40 epoch 完整训练未跑，测试集 OA 59.6%） |
| 📚 Three.js & Blender 资源中心 | 资源目录 42 条 + 真实技能语料 33 篇（4/4 源）+ 调度矩阵 26 条（35 技能已装 ~/.agents/skills） | `resource-hub/` | ✅ **完成**（数据集校验/前台渲染/交互断言/0×404 全过，双截图） |

## 项目二：零件展台 — 今日任务分解

**目标**：Three.js 场景一行展示 10 个机械零件，带旋转动画 + 底部标签，悬停高亮 + 点击信息卡。

### 数据来源决策（已核实的事实）
- ABC 官方渠道：`https://deep-geometry.github.io/abc-dataset`，chunk 0000 的 OBJ 归档 `abc_0000_obj_v00.7z` 实际大小 **7.9 GB**（NYU Archive 直链），HuggingFace 镜像在本网络不可达。
- **结论**：为取 10 个模型下载 7.9GB 不现实。采用用户指令预留的备选路径："提供下载脚本 **或** 直接给出处理方案"。
- 双轨：① `download_abc_chunk.py` 保留真实数据下载+提取通道（后续作品升级用）；② `generate_parts.py` 用 numpy 参数化建模生成 10 个代表性零件（齿轮/轴承/法兰/六角螺栓/L支架/传动轴/皮带轮/管接头/六角螺母/垫圈），OBJ 格式与 ABC 数据一致，展示代码与数据来源解耦。

### 任务清单
1. [x] 落盘本计划
2. [x] `scripts/download_abc_chunk.py` — 真实 ABC 分块下载脚本（断点续传 + 7z 提取说明）
3. [x] `scripts/generate_parts.py` — 10 个零件参数化生成（含几何自检：封闭性/法线/归一化），输出 `assets/models/*.obj` + `assets/parts.json`
4. [x] three.js 本地化（`libs/three/`，离线可用；注意 r186 需同时保留 `three.core.js`）
5. [x] `index.html` — 一行展台 + 每件自转 + 底部标签 + 悬停高亮 + 点击信息卡（含轴承差速旋转）
6. [x] 本地服务 + 浏览器截图验证（screenshot-overview.png / screenshot-interact.png，0 运行错误）
7. [x] verification-before-completion 逐项核查

### 验收标准
- 打开页面即可看到 10 个零件排成一行，各自缓慢旋转，下方有中文标签
- 悬停高亮、点击显示名称/类别/面数等信息
- 无控制台报错（截图为证）
- 全部资源本地化，双击/本地服务均可打开

## 项目一：城市漫游 — 完成记录（2026-11-29）

**目标**：真实 OSM 数据的外滩+陆家嘴街区漫游：昼夜循环 + 点击建筑信息卡 + WASD 第一人称 + 夜景自动巡航，离线可开，0 控制台报错。

- 设计/计划：`docs/superpowers/specs/2026-11-29-city-roam-design.md`（含实测校准与 builder check）、`docs/superpowers/plans/2026-11-29-city-roam.md`
- 数据事实（已核实）：osmbuildings.org 已失效；overpass-api.de 主站及 kumi/osm.jp 镜像本网络不可达；**maps.mail.ru 镜像可用**。bbox 实测 1140 栋建筑（西扩原因：陆家嘴为大地块低密度 CBD，原候选 bbox 仅 216 栋）
- 管线：`download_osm.py`（下载/解析/投影/自检）→ `build_city.py`（Blender 5.0 headless：挤出/材质/路灯/水面/取向探针）→ Three.js r186 离线页面
- 验收：V1–V8 全过（GLB 35,838 tris / 运行时约 233k tris/帧、glb 3.99MB、断网可开、0 报错；五张截图为证）
- 运行：`cd city-roam && python -m http.server 8791`

### 项目一 V2·生动化（2026-11-29 完成）

四包全做：🚗 交通与行人（179 车（动态 80–260）/200 人实例化沿真实路网，建筑与过江段剔除）· 🏢 程序化窗格（夜 42% 随机亮窗）· 🌳 109 块真实绿地 + 行道树（真实 42 点 + 补植注明）· 🚦 12 处斑马线 + 134 真实红绿灯 + 87 真实公交站。设计/计划：`docs/superpowers/specs|plans/2026-11-29-city-roam-v2*.md`；验收 V2.1–V2.6 全过（本机无头 d3d11 约 61–72fps、0 报错、离线）。
## 项目四：Three.js & Blender 资源中心 — 完成记录（2026-11-30）

**目标**：把 `Three.js & Blender.html` 资源中心页面系统化落地为「数据集 + 语料 + 教程 + 离线前台」四件套。

- 双轨抓取（`scripts/fetch_external.py`）：页面引用的三个 GitHub 技能包仓库**全部真实存在**，zipball 抓取 4/4 成功（含 threejs.org 官方 llms-full.txt 372KB）；manifest.json 记录 URL/大小/sha256 溯源，失败走本地编写回退不阻塞
- 数据集（`data/*.json`）：42 条资源 / 6 分类 · 4 技能包（页面 14 条目 ↔ 真实 33 技能，authored↔real 路径全对齐）· 五步工作流（修正原页 GLTFLoader 示例语法错误）；`build_dataset.py` 校验 schema/URL/教程存在性
- 内容（`content/workflow/`）：6 篇中文实战教程，结合 city-roam（Blender headless/GLB 3.99MB）与 parts-showcase（拾取/信息卡）管线经验，每篇带检查清单
- 前台（`web/`）：数据驱动渲染 + 分区搜索（命中计数）+ 技能目录展开 + 教程弹窗（自写迷你 md 渲染器）+ three.js 线框 hero；Three.js r186 本地化，断网可开
- 技能安装（`skills/`）：`hub-resource-lookup`（教 AI 代理检索本中心）+ `install_skills.py`（19 技能，默认 dry-run）
- 验收：渲染/交互断言全过、教程弹窗 md 完整、服务日志 0×404（favicon 内联）、双截图存档
- 追加（同日）：**调度矩阵**（26 条任务映射）与 **35 个技能**安装至 `~/.agents/skills/`；**电影制作全流程**作为 step-6 扩展环节（教程 06 + Blender Studio 开放电影工程收录），教程 6 篇 / 资源 42 条
- 运行：`cd resource-hub/web && python -m http.server 8792`

## 质检整改（2026-12-02）

- 报告：`qa/QA-REPORT.md`（复评 A 级 9.77/10：P1×0 / P2×3 / P3×3）。整改前的基线是 C 级 7.36/10（P1×2 / P2×16 / P3×10），记录在 `qa/FIX-PLAN.md` 和整改设计文档里
- 设计：`docs/superpowers/specs/2026-12-02-qa-remediation-design.md`（决策 A/B/C、口径与回滚）
- 计划：`docs/superpowers/plans/2026-12-02-qa-remediation.md`（Task 0–12，逐项验收锚点）
- 摘要：`qa/FIX-PLAN.md`
- 状态（2026-12-13 更新）：**Task 1–7、Task 9 和 Task 11 第 1 步已完成**，整改成果已提交。Task 8 只完成了文档部分，验收项 D4-PORT-01（机器相关绝对路径）仍未通过。未做：Task 10（回归测试固化）、Task 11 第 3 步（建筑按材质合并以降低 draw call）；运行时全量复跑仍是 2026-12-02 的结果。
- 历史记录里的 331,825 tris / 2.85MB / 260 车等旧数字，已按 Task 2 更新。

## 2026-12 新增项目（2026-12-13 同步）

| 项目 | 目录 | 状态 | 下一步 |
|---|---|---|---|
| 🌸 花语花房 | `flower-house/` | P0 完成：5 朵花、详情页、档案卡、程序化音乐 | P1：玫瑰 / 山茶形体卡、叶片重做、花房 draw call 577 → ≤300、50 花总览页 |
| 🧩 blender-studio 插件 | `blender-studio/` | v1.0.0，111 个技能 | 脚本面向 Blender 5.2 / 5.3，平台题用的是 5.0，兼容性待验证 |
| 🧪 blender-studio-test | `blender-studio-test/` | 插件流水线试跑样例（木箱） | — |
| 📋 blender-pipeline | `blender-pipeline/` | 人评流水线可用，28 项单测（需 numpy、Pillow、scipy）；生成段 v2 / v3 均 blockout 过、最终门未过 | 窗框 5 个 z-fighting、Hero 形体与材质升级、Blender 5.0 与 5.3 的目标决策（见 `blender-pipeline/HANDOVER.md`） |
| 🏭 工厂流水线 360° | `factory-line-360/` | 已交付（2026-12-05） | — |
| ⛈️ 山地雷暴气象站 | `storm-weather-station/` | 已交付（2026-12-06）；资产 QA 0 error，视觉最终门未过 | — |
| 🐶 宠物医院场景复刻（题号 7713891036998045480） | `work/7713891036998045480/`（未入库） | 进行中 | 交付后再决定是否入库 |

- 入库约定：新目录只入库源码、文档、最终交付物、报告引用的对比图和 QA 结果；过程试渲染、中间 `.blend`、备份文件、平台参考图的原图和裁片留在本机（规则见 `.gitignore`）。入库的对比图里会看到参考图的画面。
- 提交位置：以上内容经分支 `feat/blender-studio-plugin` 合并进了 `all-projects`（2026-12-13），尚未推送到远端。
- 2026-12-13 在已提交内容的干净导出里实测：Studio 64 项单测、blender-pipeline 28 项单测通过；静态质检 109 项里 7 项失败，全部因为知识图谱动画库被 `.gitignore` 排除、干净副本里不存在。
- 质检待办：
  1. 让静态质检在干净克隆里把「被忽略的资产」判为未验证而不是失败（归入 Task 10）。
  2. 让 CI 对 P0 / P1 真正拦截：`static_audit.py` 现在有失败项也返回 0。
  3. 本机绝对路径：D4-PORT-01 在干净导出里计 282 处，大头在 `blender-pipeline` 的 `state/inventory.json`、`report/status.json` 和 `bpipeline/config.py` 的默认值里，`config.example.json` 和 `HANDOVER.md` 也有。
  4. `factory-line-360/`、`storm-weather-station/`、`blender-studio-test/` 根目录没有 README；入口文档分别是 `output/DELIVERY_REPORT.md`、`output/REPORT.md`，以及根 README 的项目总览。
  5. 对外发布前要知道：入库的对比图里带有平台参考图的画面；另有 15 个入库的二进制文件（PNG、FBX、气象站的 `final.blend`）在元数据里带着本机路径（评审的静态统计）。
