# 3D 作品集 · 系统质检报告

> 生成时间：2026-12-02 19:38 中国标准时间 ｜ 提交：`8f61851` ｜ 框架：`qa/RUBRIC.md`

## 结论：**A 级 · 9.77/10**

- 六个项目均可启动；5 个 Web 项目断网可开（知识图谱 three.js 已本地化）；Studio 64 项单测与闸门冒烟全绿。
- **0 个 P1**：无阻断项。
- **3 个 P2**：人-场景知识图谱/自动化回归测试、城市虚拟漫游/自动化回归测试、机械零件展台/自动化回归测试。
- **3 个 P3**：3D 物体 AI 识别/自动化回归测试、资源中心/自动化回归测试、城市虚拟漫游/城市每帧约 5,237 draw calls，性能余…。

### 总览

| 维度 | 得分 | 证据覆盖率 | 检查（通过/部分/不符/未验） | 封顶原因 |
| --- | --- | --- | --- | --- |
| D1 可运行性与完整性 | 10.0/10 | 100% | 42/0/0/0 | — |
| D2 功能符合性 | 10.0/10 | 100% | 26/0/0/0 | — |
| D3 数据与资产真实性 | 10.0/10 | 99% | 59/0/0/1 | — |
| D4 工程质量 | 9.5/10 | 96% | 15/0/0/1 | 存在 P3，封顶 9.5 |
| D5 测试与流程 | 8.96/10 | 100% | 16/5/0/0 | 存在 P2，封顶 9.0 |
| D6 文档与呈现 | 10.0/10 | 100% | 12/0/0/0 | — |

| 项目 | 得分 | 等级 | 通过 | 部分 | 不符 | P1 | P2 | P3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 全仓 / 根 README | 9.77/10 | A | 170 | 5 | 0 | 0 | 3 | 3 |
| 城市虚拟漫游 | 9.18/10 | A | 33 | 1 | 0 | 0 | 1 | 1 |
| 机械零件展台 | 9.25/10 | A | 24 | 1 | 0 | 0 | 1 | 0 |
| 3D 物体 AI 识别 | 9.25/10 | A | 26 | 1 | 0 | 0 | 0 | 1 |
| 人-场景知识图谱 | 9.62/10 | A | 27 | 1 | 0 | 0 | 1 | 0 |
| 资源中心 | 9.25/10 | A | 25 | 1 | 0 | 0 | 0 | 1 |
| Studio 生产中台 | 10.0/10 | A | 17 | 0 | 0 | 0 | 0 | 0 |

> 项目分只计该项目内的检查；全仓行是跨项目聚合。跨项目问题（CI、根 README）不会摊到各项目头上。

## 必须修复（P0 / P1）

本次未发现 P0 阻断项。

## 分维度详情

### D1 可运行性与完整性 — 10.0/10

通过 42 / 部分 0 / 不符 0 / 未验证 0；证据覆盖率 100%。

- 本维度无未关闭问题。

### D2 功能符合性 — 10.0/10

通过 26 / 部分 0 / 不符 0 / 未验证 0；证据覆盖率 100%。

- 本维度无未关闭问题。

### D3 数据与资产真实性 — 10.0/10

通过 59 / 部分 0 / 不符 0 / 未验证 1；证据覆盖率 99%。

- 本维度无未关闭问题。
- 另有 1 项未验证（不计入分母，见 scorecard）。

### D4 工程质量 — 9.5/10

通过 15 / 部分 0 / 不符 0 / 未验证 1；证据覆盖率 96%。

- **[P3] 城市每帧约 5,237 draw calls，性能余量偏紧**（city-roam）— qa/out/runtime.json：city-roam metrics.draw_calls_per_frame≈5237，fps≈68（无头 d3d11）；1140 栋建筑按多材质拆成 2280 个 mesh，逐个 draw
- 另有 1 项未验证（不计入分母，见 scorecard）。

### D5 测试与流程 — 8.96/10

通过 16 / 部分 5 / 不符 0 / 未验证 0；证据覆盖率 100%。

- **[P2] 自动化回归测试**（3d-scene-knowledge-graph）— 无测试目录；KD-Tree 接触判定、图谱生成、257 动画加载均无自动断言
- **[P2] 自动化回归测试**（city-roam）— 无 test runner；验收依赖 V1–V8 截图与 __city*/__furniture 调试断言，每次需人工重跑
- **[P2] 自动化回归测试**（parts-showcase）— 无 test runner；Phase 2 的 DOM 断言与截图是验收期一次性执行
- **[P3] 自动化回归测试**（model-classifier）— 有 train_pointnet.py --eval、build_dataset --check、make_parity_fixture.py，但无浏览器推理的单测/CI
- **[P3] 自动化回归测试**（resource-hub）— build_dataset --check/audit_downloads 可校验数据，但无前端渲染/搜索的单测

### D6 文档与呈现 — 10.0/10

通过 12 / 部分 0 / 不符 0 / 未验证 0；证据覆盖率 100%。

- 本维度无未关闭问题。

## 宣称 ↔ 实测对照

| 项目 | 来源 | 宣称 | 期望 | 实测 | 结论 |
| --- | --- | --- | --- | --- | --- |
| city-roam | README.md | 建筑 1,140 栋 | 1140 | 1140 | ✅ 通过 |
| city-roam | README.md | 地面道路 420 条 | 420 | 420 | ✅ 通过 |
| city-roam | README.md | 绿地 109 块 | 109 | 109 | ✅ 通过 |
| city-roam | README.md | 真实树木 42 点 | 42 | 42 | ✅ 通过 |
| city-roam | README.md | 红绿灯 134 个 | 134 | 134 | ✅ 通过 |
| city-roam | README.md | 公交站 87 个 | 87 | 87 | ✅ 通过 |
| city-roam | README.md | city.glb 3.99MB | 3.99 | 3.99 | ✅ 通过 |
| city-roam | README.md | 运行时约 233k tris/帧（含实例化） | 233252 | 233,252 三角面/帧（运行时） | ✅ 通过 |
| city-roam | README.md | 树 650（42 真实 + 608 补植） | 650 | trees=650 / real=42 | ✅ 通过 |
| city-roam | README.md | 车 179（动态 80–260）/ 行人 200 | 179 / 200 | 车 179 / 人 200 | ✅ 通过 |
| city-roam | README.md | 帧率仅作本机参考（不写跨机器绝对值） | 已标注 | 76.8 fps（已标注仅参考） | ✅ 通过 |
| city-roam | README.md | 0 控制台错误 / 外部请求 0 | 0 / 0 | console 0 / external 0 | ✅ 通过 |
| parts-showcase | README.md | 10 个零件 | 10 | 10 | ✅ 通过 |
| parts-showcase | README.md | 16,064 三角形 | 16064 | 16064 | ✅ 通过 |
| parts-showcase | README.md | 轴承 11 壳全部可分离 | 11 | 11 | ✅ 通过 |
| parts-showcase | README.md | 0 error / 0 unhandled rejection | 0 / 0 | console 0 / unhandled 0 | ✅ 通过 |
| model-classifier | README.md | 40 类 ModelNet40 | 40 | 40 | ✅ 通过 |
| model-classifier | README.md | 80 个展示样本 | 80 | 80 | ✅ 通过 |
| model-classifier | README.md | 每样本 2048 点 | 2048 | 2048 | ✅ 通过 |
| model-classifier | README.md | 79,656 参数 | 79656 | 79656 | ✅ 通过 |
| model-classifier | README.md | 测试集 OA 59.6% / top5 88.5% | 59.6% / 88.5% | 59.6% / 88.5% | ✅ 通过 |
| model-classifier | README.md | 当前权重来自 4 epoch（status=training） | 4 | 4 | ✅ 通过 |
| model-classifier | README.md | 官方 test 2,468 样本 | 2468 | 本地无 data_raw | ◻️ 未验证 |
| model-classifier | README.md | weights.bin 已就位 | 存在 | 327840 B | ✅ 通过 |
| model-classifier | README.md | 0 外部请求 / 离线推理 | 0 | external 0；预测可用 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 257 个动画 | 257 | 257 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 250 段 AMASS 动捕 | 250 | 250 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 7 个程序动作 | 7 | 7 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 33,234 帧 | 33234 | 33234 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 动画资产约 4.2GB | 4.2 | 4.18 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 图谱 11 节点 / 16 边 | 11 / 16 | 11 / 16 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 7 条交互 | 7 | 7 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 干净克隆动画目录缺失已标注 | 已标注 | 已标注 | ✅ 通过 |
| 3d-scene-knowledge-graph | README.md | 0 报错加载 | 0 | 本地 three.js 下断网加载 0 JS 错误 | ✅ 通过 |
| resource-hub | README.md | 42 条资源 / 6 分类 | 42 / 6 | 42 / 6 | ✅ 通过 |
| resource-hub | README.md | 调度矩阵 26 条 | 26 | 26 | ✅ 通过 |
| resource-hub | README.md | 六步工作流 | 6 | 6 | ✅ 通过 |
| resource-hub | README.md | 6 篇中文教程 | 6 | 6 | ✅ 通过 |
| resource-hub | README.md | 真实技能 33 个 | 33 | 33 | ✅ 通过 |
| resource-hub | README.md | 已安装 35 个技能 | 35/35 | 35/35 | ✅ 通过 |
| resource-hub | README.md | 外部语料 550KB | 550 | 550 | ✅ 通过 |
| resource-hub | README.md | 目录结构注释写 42 条资源 | 42 | 42 | ✅ 通过 |
| resource-hub | AUDIT.md | 语料统计口径已说明 | 已说明 | 已说明 | ✅ 通过 |
| portfolio | README.md | 城市运行时约 233k tris/帧 | 233252 | 233,252 三角面/帧（运行时） | ✅ 通过 |
| portfolio | README.md | city.glb 3.99MB | 3.99 | 3.99 | ✅ 通过 |
| portfolio | README.md | 1140 栋建筑 | 1140 | 1140 | ✅ 通过 |
| portfolio | README.md | 40 类 ModelNet40 | 40 | 40 | ✅ 通过 |
| portfolio | README.md | 250 AMASS + 7 程序 = 257 动画 | 257 | 257 | ✅ 通过 |
| portfolio | README.md | 42 条资源 / 6 分类 | 42 | 42 | ✅ 通过 |
| portfolio | README.md | 26 条调度矩阵 | 26 | 26 | ✅ 通过 |
| portfolio | README.md | 64 项单元测试全绿 | 64 | 64 passed | ✅ 通过 |
| portfolio | README.md | 无需 npm / 无需构建工具 | 无 package.json | 无 | ✅ 通过 |
| portfolio | README.md | 全部前端资源本地化 / 断网可开 | 0 外部请求 | 0 外链依赖 | ✅ 通过 |

## 运行时证据

| 项目 | 初始化 | JS 错误 | 外链 | fps* | 三角面/帧 | draw calls/帧 | 截图 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| city-roam | ✅ | 0 | 0 | 76.8 | 233252 | 5237.0 | 3 |
| parts-showcase | ✅ | 0 | 0 | 166.0 | 48662 | 113.0 | 4 |
| model-classifier | ✅ | 0 | 0 | 233.5 | 327692 | 201.8 | 2 |
| resource-hub | ✅ | 0 | 0 | — | — | — | 1 |
| 3d-scene-knowledge-graph | ✅ | 0 | 0 | 166.0 | 24520 | 17.0 | 1 |

*fps 为无头 Chrome（d3d11/SwiftShader）采样，只作横向对比，不代表真实 GPU。*

## 数据与资产核验（节选）

| 项 | 实测 |
| --- | --- |
| city.json 建筑 | 1140 |
| 道路 | 420 |
| 绿地 | 109 |
| 红绿灯 | 134 |
| 公交站 | 87 |
| city.glb 字节 | 3987128 |
| GLB 三角面 | 35838 |
| 零件数 | 10 |
| 零件三角面合计 | 16064 |
| 分类类别 | 40 |
| 展格样本 | 80 |
| 测试集 OA | 59.64% |
| 动画数 | 257 |
| 图谱节点 | 11 |
| 图谱边 | 16 |
| 人-场景交互 | 7 |
| 资源条目 | 42 |
| 调度矩阵 | 26 |
| 教程 | 6 |
| Studio 单测通过 | 64 |

## P2 / P3 全量清单

### P2（3 项）

| ID | 项目 | 问题 | 证据 | 修复 |
| --- | --- | --- | --- | --- |
| D5-TEST-3d-scene-knowledge-graph | 人-场景知识图谱 | 自动化回归测试 | 无测试目录；KD-Tree 接触判定、图谱生成、257 动画加载均无自动断言 | 为 interaction_engine/knowledge_graph 增加样本级 pytest，为 viewer 增加查询/播放断言 |
| D5-TEST-city-roam | 城市虚拟漫游 | 自动化回归测试 | 无 test runner；验收依赖 V1–V8 截图与 __city*/__furniture 调试断言，每次需人工重跑 | 把 V1–V8 与本报告运行时断言固化为 Playwright 用例，纳入 CI |
| D5-TEST-parts-showcase | 机械零件展台 | 自动化回归测试 | 无 test runner；Phase 2 的 DOM 断言与截图是验收期一次性执行 | 把 __showcase 断言整理为 Playwright 用例（本报告已有可复用版本） |

### P3（3 项）

| ID | 项目 | 问题 | 证据 | 修复 |
| --- | --- | --- | --- | --- |
| D5-TEST-model-classifier | 3D 物体 AI 识别 | 自动化回归测试 | 有 train_pointnet.py --eval、build_dataset --check、make_parity_fixture.py，但无浏览器推理的单测/CI | 把 parity fixture 与上传解析纳入 pytest/Playwright |
| D5-TEST-resource-hub | 资源中心 | 自动化回归测试 | build_dataset --check/audit_downloads 可校验数据，但无前端渲染/搜索的单测 | 把分区计数/搜索/弹窗断言固化为 Playwright 用例 |
| M-CITY-DRAWCALLS | 城市虚拟漫游 | 城市每帧约 5,237 draw calls，性能余量偏紧 | qa/out/runtime.json：city-roam metrics.draw_calls_per_frame≈5237，fps≈68（无头 d3d11）；1140 栋建筑按多材质拆成 2280… | 将同材质建筑合并为少量大 mesh + 拾取映射表，或用 InstancedMesh 存几何、单独维护拾取索引。 |

## 修复路线图

**本轮已关闭（2026-12-02）**

- 知识图谱 three.js/addons 本地化，5 个 Web 项目断网可开。
- 城市车数改为「动态 80–260，本场景 179」，根 README 同步。
- city.glb 3.99MB、GLB 静态 35,838 tris / 运行时约 233k tris/帧 口径统一。
- 模型 README 改为 79,656 参数 / OA 59.6% / 4 epoch，并补展墙截图。
- 并发 demo 的 tween 空引用已加 `alive()+空值` 守卫，pageerror 归零。
- three.js 副本统一为 canonical（单一 sha256），CI 与依赖锁定落地。
- 动画 manifest bytes、干净克隆说明、绝对路径、41→42、计数去重均已修。

**剩余 P2**

- 人-场景知识图谱 · 自动化回归测试 —— 为 interaction_engine/knowledge_graph 增加样本级 pytest，为 viewer 增加查询/播放断言
- 城市虚拟漫游 · 自动化回归测试 —— 把 V1–V8 与本报告运行时断言固化为 Playwright 用例，纳入 CI
- 机械零件展台 · 自动化回归测试 —— 把 __showcase 断言整理为 Playwright 用例（本报告已有可复用版本）

**剩余 P3**

- 3D 物体 AI 识别 · 自动化回归测试 —— 把 parity fixture 与上传解析纳入 pytest/Playwright
- 资源中心 · 自动化回归测试 —— 把分区计数/搜索/弹窗断言固化为 Playwright 用例
- 城市虚拟漫游 · 城市每帧约 5,237 draw calls，性能余量偏紧 —— 将同材质建筑合并为少量大 mesh + 拾取映射表，或用 InstancedMesh 存几何、单独维护拾取索引。

**建议下一轮**：按 `docs/superpowers/plans/2026-12-02-qa-remediation.md` 的 Task 10（回归测试固化）与 Task 11（城市 draw calls 优化）继续。

## 方法与限制

- 静态层：109 项检查（引用/JSON/清单/sha256/宣称/安全模式/链接/命令/测试/证据链）。
- 运行时：5 个项目起本地 HTTP 服务，Chrome headless（1280×720）加载、交互、截图；默认拦截全部非 127.0.0.1 请求模拟断网。
- 知识图谱已本地化 three.js（`web/libs/three/`），断网场景直接实测通过，不再依赖 CDN 替换。
- 未做：真实 GPU 帧率、移动端真机、屏幕阅读器、长期内存泄漏（>60s）、浏览器兼容矩阵。这些项在报告中不冒充通过。
- 评分与证据均可复核：`qa/out/static.json`、`qa/out/runtime.json`、`qa/out/studio_smoke.json`、`qa/out/screenshots/`。

## 附录

- 评分卡：`qa/scorecard.json`
- 框架：`qa/RUBRIC.md`；复现：`python -I qa/static_audit.py` / `qa/runtime_audit.py` / `qa/studio_smoke.py` / `qa/score.py`
- 截图：`qa/out/screenshots/`
