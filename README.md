# 3D 求职作品集 · 六个 3D 项目

> **Three.js × Blender × 3D AI** —— 6 个可离线运行的 3D 项目，覆盖真实地理数据建模、参数化 CAD 交互、浏览器内神经网络推理、人-场景交互知识图谱、3D 内容生产工作流与资源中心。全部前端资源本地化，无需 npm、无需构建工具。

![城市虚拟漫游 · 外滩+陆家嘴昼景](city-roam/screenshot-day.png)

## 项目总览

| # | 项目 | 核心内容 | 技术关键词 | 目录 | 状态 |
|---|---|---|---|---|---|
| 1 | 🌐 **城市虚拟漫游** | 上海外滩+陆家嘴真实 OSM 街区：1140 栋建筑、昼夜循环、第一人称漫游、夜景自动巡航；179 辆车（动态 80–260）/ 200 名行人沿真实路网运动，109 块绿地、134 个红绿灯、87 个公交站 | OSM / Overpass · Blender 5.0 headless · glTF · Three.js r186 | [`city-roam/`](city-roam/) | ✅ |
| 2 | 🔧 **机械零件交互展台** | 10 个参数化机械零件一行展示：自转、悬停高亮、点击信息侧栏；爆炸拆解、线框+转台、数字孪生温度漂移与随机故障模拟 | numpy 参数化建模 · OBJ · Three.js r186 | [`parts-showcase/`](parts-showcase/) | ✅ |
| 3 | 🤖 **3D 物体 AI 识别** | 拖入任意 OBJ/STL/PLY/OFF，浏览器内纯 JS 推理 40 类 ModelNet40 物体；展墙同步高亮命中类别并给出概率分布 | PointNet-lite · numpy 手写训练 · 纯 JS 前向推理 | [`model-classifier/`](model-classifier/) | ✅ |
| 4 | 🧠 **人-场景交互知识图谱** | SMPL-X 参数化人体 + 7 个程序动作 + 250 段 AMASS 真实动捕（共 257 个动画）；KD-Tree 接触判定生成三元组，支持「坐在沙发上」「靠墙」等中文查询并联动 3D | SMPL-X · AMASS ACCAD · KD-Tree · 知识图谱 · Three.js | [`3d-scene-knowledge-graph/`](3d-scene-knowledge-graph/) | ✅ |
| 5 | 📚 **Three.js & Blender 资源中心** | 42 条资源 / 6 分类、33 篇真实技能语料、6 篇中文实战教程、26 条任务→技能调度矩阵；数据驱动的离线前台 | 静态站点 · 技能语料 · 分区检索 · 迷你 Markdown 渲染 | [`resource-hub/`](resource-hub/) | ✅ |
| 6 | 🏭 **Studio 生产中台** | 3D 内容生产运行时：项目/阶段/任务/决策、闸门与预算、验收证据留痕、SQLite FTS5 全文检索；全命令输出 UTF-8 JSON | Python 3.14 stdlib · SQLite FTS5 · JSON CLI | [`studio/`](studio/) | ✅ |

## 快速开始

所有网页项目都是**纯静态**的，起一个本地 HTTP 服务即可；知识图谱首次运行需要先跑一次 Python 数据管线。

```bash
# 1) 城市虚拟漫游（真实 OSM 数据）
cd city-roam && python -m http.server 8791
# http://127.0.0.1:8791

# 2) 机械零件交互展台
cd parts-showcase && python -m http.server 8777
# http://127.0.0.1:8777

# 3) 3D 物体 AI 识别
cd model-classifier && python -m http.server 8793
# http://127.0.0.1:8793

# 4) Three.js & Blender 资源中心
cd resource-hub/web && python -m http.server 8792
# http://127.0.0.1:8792

# 5) 人-场景交互知识图谱
cd 3d-scene-knowledge-graph
pip install -r requirements.txt
python src/main.py                 # 场景 -> 人体 -> 交互 -> 知识图谱
python -m http.server 8080         # http://localhost:8080/web/index.html

# 6) Studio 生产中台（零第三方依赖）
python -I studio/cli.py --repo-root . --db studio/db/hub.sqlite ingest
python -I studio/cli.py search 材质
python -I studio/cli.py matrix 降面
```

> Studio 的全局参数 `--db` / `--repo-root` 必须写在子命令之前。

## 技术栈

- **Web 3D**：Three.js r186（全部本地化，断网可开）、原生 ES Modules、WebGL、实例化渲染
- **建模**：Blender 5.0 headless（bpy 脚本化挤出 / 材质 / 导出 glTF）、numpy 参数化 CAD
- **数据**：OpenStreetMap / Overpass、ABC Dataset、ModelNet40、SMPL-X、AMASS ACCAD
- **算法**：等距圆柱投影、多边形耳裁剪三角化、KD-Tree 接触检测、PointNet-lite 前向推理
- **工程**：Python 3.14 标准库、SQLite FTS5、JSON CLI、验收证据留档、64 项单元测试

## 数据与资产说明

仓库只提交**源码、文档与小体积资产**，以下大体积原始/派生数据已通过 `.gitignore` 排除，可在本地按各项目 README 重新生成：

| 目录 | 体积 | 内容 |
|---|---|---|
| `3d-scene-knowledge-graph/data/raw/` | ~2.2 GB | AMASS 原始动捕数据 |
| `3d-scene-knowledge-graph/web/assets/anims/` | ~4.2 GB | 257 段烘焙动画 |
| `model-classifier/data_raw/` | ~12 GB | ModelNet40 原始数据集 |

- 城市漫游、零件展台、物体识别、资源中心、Studio 克隆后即可运行；
- 知识图谱的**动画栏**依赖本地烘焙动画库，缺失时人物姿态与知识图谱可视化仍正常，仅动画播放不可用。

## 分支说明

| 分支 | 用途 |
|---|---|
| `all-projects`（默认） | 6 个项目全集，推荐使用 |
| `main` / `city-roam` / `studio-hub` | 阶段性开发分支，保留完整提交历史 |

## 验收记录

- 城市漫游 V1–V8 全过：GLB 35,838 tris / 运行时约 233k tris/帧、glb 3.99MB、断网可开、0 控制台报错；
- 零件展台 Phase 1 + Phase 2 验收 V1–V6 全过；
- Studio：64 项单元测试全绿，5 阶段端到端演练通过。

## 质检

- 报告：[`qa/QA-REPORT.md`](qa/QA-REPORT.md) ｜ 评分卡：[`qa/scorecard.json`](qa/scorecard.json)
- 框架：[`qa/RUBRIC.md`](qa/RUBRIC.md)（六维 / P0–P3 / 证据规则）
- 整改设计与计划：[`docs/superpowers/specs/2026-12-02-qa-remediation-design.md`](docs/superpowers/specs/2026-12-02-qa-remediation-design.md)、[`docs/superpowers/plans/2026-12-02-qa-remediation.md`](docs/superpowers/plans/2026-12-02-qa-remediation.md)
- 复跑：`python -I qa/static_audit.py` → `qa/runtime_audit.py` → `qa/studio_smoke.py` → `qa/score.py`
