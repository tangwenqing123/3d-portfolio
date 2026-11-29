# 3D 求职作品集 — 执行计划

> 设计已确认（对话中用户确认的三大项目方案），本文件按 superpowers 要求落盘。
> 执行顺序：项目二（零件展台）→ 项目一（城市漫游）→ 项目三（AI 识别）。

## 项目路线图

| 项目 | 数据集 | 目录 | 状态 |
|---|---|---|---|
| 🔧 零件交互展台 | ABC Dataset（真实分块 7.9GB，程序化零件先行） | `parts-showcase/` | ✅ **完成**（Phase 1 + Phase 2，V1–V6 验收通过） |
| 🌐 城市虚拟漫游 | OSM XML（Overpass mail.ru 镜像，实测可用；主站不可达） | `city-roam/` | ✅ **完成**（V1–V8 验收通过，五截图+离线断言） |
| 🤖 3D 物体 AI 分类 | ModelNet40（普林斯顿官网直下） | `model-classifier/`（待建） | 未开始 |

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
- 验收：V1–V8 全过（331,825 tris、glb 2.85MB、断网可开、0 报错；五张截图为证）
- 运行：`cd city-roam && python -m http.server 8791`

### 项目一 V2·生动化（2026-11-29 完成）

四包全做：🚗 交通与行人（260 车/200 人实例化沿真实路网，建筑与过江段剔除）· 🏢 程序化窗格（夜 42% 随机亮窗）· 🌳 109 块真实绿地 + 行道树（真实 42 点 + 补植注明）· 🚦 12 处斑马线 + 134 真实红绿灯 + 87 真实公交站。设计/计划：`docs/superpowers/specs|plans/2026-11-29-city-roam-v2*.md`；验收 V2.1–V2.6 全过（165fps、0 报错、离线）。
