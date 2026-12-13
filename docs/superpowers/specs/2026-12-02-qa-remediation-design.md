# 质检整改 — 设计文档（QA Remediation）

> 日期：2026-12-02 · 状态：待执行 · 依据：[qa/QA-REPORT.md](../../../qa/QA-REPORT.md)（C 级 7.36/10）
> 执行计划：[docs/superpowers/plans/2026-12-02-qa-remediation.md](../plans/2026-12-02-qa-remediation.md)
> 高层摘要：[qa/FIX-PLAN.md](../../../qa/FIX-PLAN.md)

## 1. 意图与背景

**Why**：2026-12-02 的系统质检覆盖 6 个项目 + Studio，共 178 项检查（109 静态/数据、52 运行时、
11 Studio 闸门冒烟、6 人工）。结论是「能跑、能演示，但宣称与实测有缺口」：2 个 P1（知识图谱断网
不可用、城市车数宣称 260/实测 179），16 个 P2（根 README 数字过期、模型 README 占位符、并发 demo
异常、缺截图、three.js 副本漂移、无 CI 等），10 个 P3。

**本设计的唯一目标**：把已发现的缺口逐条关闭，使「文档数字 = 实测数字」，并让回归可重复。
不新增功能、不重做视觉、不改变作品集的项目范围。

## 2. 目标 / 非目标 / 反目标

### 目标
- **G1 消除 P1**：知识图谱 5 个 Web 项目断网可开；城市车数与文档一致。
- **G2 宣称可核验**：根 README、项目 README、PLAN 中的三角面/体积/车数/OA/参数量/轮次与产物一致，
  并写清静态 GLB 与运行时统计口径。
- **G3 质量门禁**：最小 CI 覆盖 pytest + 静态检查；Python 依赖可复现；three.js 副本单一版本。
- **G4 回归可重复**：5 个 Web 项目的关键交互从「一次性截图」升级为可重复运行时断言；
  KG 接触判定与模型 numpy↔JS 一致性有单测。
- **G5 性能可解释**：城市 draw call 有基线、有优化路径；调试计数器不重复计数。

### 非目标
- 不做多用户/网络服务/认证；不引入 npm 或构建步骤。
- 不重写 Viewer 视觉，不新增项目，不做移动端专项适配。
- 不把 QA 报告改“漂亮”而不修实现；不允许用截图替代证据。

### 反目标（即使分数上涨也算失败）
- 把 260 辆车硬塞进现有车道，造成重叠/fps 崩坏，只为让文档数字成立。
- 把 40 epoch 写进 README 而权重仍是 4 epoch。
- 用「历史记录」保留过期数字，不给出当前口径。
- CI 只跑文档检查，不跑 Studio 测试。

## 3. 已拍板决策

| # | 决策 | 选择 | 依据 |
|---|---|---|---|
| A | 城市车数 260 vs 179 | **文档对齐实测 179（动态 80–260）** | `city-life.js:139` 按道路总长计算密度，避免车道重叠；强改需重做间距与性能复验 |
| B | 模型 40 epoch vs 4 epoch | **先如实写 4 epoch / OA 59.6%**；重跑作为后续增强 | `training_report.json` 仅 4 个 epoch、`status="training"`；重跑工时不稳 |
| C | three.js 统一源 | **`model-classifier/libs/three` 为 canonical（r186，addons 最全）** | QA 已用该库本地替换 CDN，KG 的 GLTFLoader/OrbitControls 功能实测通过 |

## 4. 设计

### 4.1 知识图谱 three.js 本地化（P1 · KG-CDN）

**现状**：`web/index.html:151-152` 与 `web/preview_person.html:31-32` 的 importmap 指向
`cdn.jsdelivr.net/npm/three@0.160.0`，断网时模块加载失败；根 README「全部前端资源本地化」不成立。

**设计**：
- 新建 `3d-scene-knowledge-graph/web/libs/three/`，整目录复制 canonical（`three.core.js`、
  `three.module.min.js`、`addons/`）。Viewer 只依赖 GLTFLoader/OrbitControls，整目录复制便于后续扩展。
- 两个页面的 importmap 改为 `./libs/three/three.module.min.js` 与 `./libs/three/addons/`。
- 若 r186 与 Viewer 的 API 出现不可兼容（当前实测无），回退到 r160 的本地完整副本；
  **禁止** r160 core + r186 addons 混用。
- 项目 README 明确「three.js r186 本地化；动画目录仍受 gitignore 影响」。

**验收**：`D1-EXT-3d-scene-knowledge-graph`、`D1-RUN-...-offline`、`ROOT-10` 转 pass；
断网手动打开能看到房间/人物/7 交互/257 动画。

### 4.2 城市数字口径（P1 · CITY-CARS / P2 · ROOT-01/02 / P3 · CITY-08）

**设计**：
- 车数：README 改为「按道路总长动态 80–260 辆，本场景 179 辆」；根 README 同步。
- 三角面：区分两个口径——
  - **GLB 静态**：35,838 tris（`trimesh` 与 GLB accessor 双算一致）；
  - **运行时**：约 233,252 tris/帧（含实例化与全部 draw；无头 d3d11 采样）。
- 体积：`city.glb` 3,987,128 B ≈ 3.99 MB。
- 帧率：去掉「~165fps」这种跨机器断言，改为「本机无头 d3d11 约 61–72fps，仅作参考」。
- `PLAN.md` 的历史验收数字加「历史记录」标注或同步为当前口径。

**不晚于 Phase 3**：`__city.buildings` 计数器按 base name 去重（2280→1140），
`buildingMeshes` 仍保留全量 mesh 用于拾取，`buildingBoxes` 按唯一建筑建。

### 4.3 模型诚实性与并发修复（P2 · CLS-04/05/06/10、MODEL-TWEEN、MODEL-SHOT）

**文档**：
- 参数量以 `model.json.metrics.params=79,656` 为准。
- OA/top5 以 `metrics.testOA=59.6%`、`testTop5=88.5%` 为准，并注明「当前权重来自 4 epoch，
  `status=training`，非 40 epoch 完整训练」。
- 删除「约 X 分钟」占位符；`--epochs 40` 保留为完整训练建议，不作为现状描述。
- 用 `qa/out/screenshots/model-wall.png` 补 `screenshot-wall.png`。

**并发 tween**：`demoClassify` 的 tween 回调在 `clearStage()` 置空 `demoPoints/demoMesh` 后仍会执行
（`main.js:290-296` vs `417/431/441/454/475`）。设计为回调内统一守卫：
```js
if (!alive() || !demoPoints || !demoMesh) return;
```
保留 `alive()` 令牌语义，不引入新的取消框架。

### 4.4 three.js 副本统一（P2 · D4-DUP-three）

**现状**：5 份 `three.core.js` 中 4 份同哈希（9edde…），city-roam 独有（8bf68…）；同 r186 但内容不同。
**设计**：以 canonical 覆盖 `city-roam/libs/three/`，覆盖后跑 city 运行时全交互回归。
回滚：整目录备份还原。验收：所有 `three.core.js` 单一 sha256。

### 4.5 质量门禁（P2 · D5-CI-01、D5-DEPS-01）

- 新增 `.github/workflows/qa.yml`：`static-and-tests`（pytest + `qa/static_audit.py`）必跑；
  `runtime-smoke`（Playwright + `qa/runtime_audit.py`）作为第二 job。
- `runtime_audit.py` 在 CI 无 `channel=chrome` 时回退 Playwright 自带 chromium。
- `3d-scene-knowledge-graph/requirements.txt` 全部锁 `==`（本机已装版本）；torch CPU 索引单独注释。
- Studio 的 64 项 pytest 与闸门冒烟继续作为硬门禁。

### 4.6 数据一致性（P2 · D3-DATA-kg-anims、KG-08、RH-08/09、D4-PORT-01）

- `web/assets/anims/manifest.json` 的 `C3_-_Run_stageii.bytes` 改为实际 10,307,400（或重导出）。
- 项目 README 明示动画目录被 gitignore（约 4.2GB）及干净克隆降级。
- 资源中心 41→42；AUDIT 1,003KB 与 stats 550KB 标明统计范围。
- 文档中的本机绝对路径改为占位符/相对路径。

### 4.7 回归与性能（P2/P3 · D5-TEST-*、M-CITY-DRAWCALLS）

- 复用 `qa/runtime_audit.py` 的 runner，新增 `qa/tests/test_runtime_smoke.py`，按项目断言零 fail。
- KG 新增 `tests/test_interaction_engine.py`；模型新增 `tests/test_parity.py`（固定点集 numpy↔JS）。
- 城市 draw calls 优化：合并同材质建筑 + `instanceId→buildingId` 拾取映射；目标是 <1,000 draw calls/帧，
  同时保留点击信息卡。此项为 Phase 3，不阻塞投递。

## 5. 验收标准

| 阶段 | 硬条件 | 分数目标 |
|---|---|---|
| Phase 1 | 0 P1；5 个 Web 项目断网 pass；城市/模型文档与实测一致；模型 console 0 | ≥8.2 B |
| Phase 2 | `D4-DUP-three`/`D5-CI`/`D5-DEPS` pass；P2 ≤ 8 | ≥8.6 B |
| Phase 3 | 5 个项目有可重复回归；`M-CITY-COUNTER` pass；P2 ≤ 3 | ≥9.0 A |

复跑命令与期望见 plan 的每个 task；最终以 `qa/score.py` 输出为准，不以手写结论为准。

## 6. 风险与回滚

| 变更 | 风险 | 回滚 |
|---|---|---|
| KG 换 r186 本地库 | addon API 差异 | 保留原 CDN importmap 或换 r160 本地副本 |
| city 换 canonical three | 渲染差异 | 备份 `city-roam/libs/three` 整目录还原 |
| 强制 260 车 | 车道重叠/fps | 默认不采用；若采用需截图复验并保留原文 |
| 40 epoch 重训 | CPU 长跑 | 保留现有 `weights.bin` / `training_report.json` |
| CI runtime job | 环境不稳 | 先只保留 static+pytest，runtime 设 nightly |

## 7. 范围外

- 新增业务功能、移动端专项、真实 GPU 基线、屏幕阅读器全量审计、>60s 内存泄漏；
- 视觉重设计、贴图/材质升级、真实 ABC/ModelNet 替换；
- 将 QA 框架做成 Web 仪表盘。
