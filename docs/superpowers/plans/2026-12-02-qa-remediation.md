# 质检整改 实施计划（QA Remediation）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按 [质检报告](../../../qa/QA-REPORT.md) 关闭 2 个 P1、16 个 P2、10 个 P3，
把总评从 **C 7.36** 提升到 **B ≥8.6**（Phase 1–2），再通过回归测试与性能优化冲 **A ≥9.0**（Phase 3）。

**Architecture:** 不新增功能。以「文档=实测」为硬约束：先本地化 KG 的 three.js、对齐城市/模型数字，
再统一 three.js 副本与质量门禁，最后把 QA 运行时断言固化为测试。所有改动以 QA check id 为验收锚点。

**Tech Stack:** 现有纯静态 Three.js + Python 标准库 + Playwright（QA）。不引入 npm、构建步骤或后端。

**Spec:** `docs/superpowers/specs/2026-12-02-qa-remediation-design.md`（执行者须同读；
决策 A/B/C、口径定义、风险回滚以 spec 为准）

## Global Constraints

- 从 `all-projects` 新建分支 `qa-remediation`；`qa/` 与 `docs/superpowers/` 随首个提交入库。
- 所有命令在仓库根用 `python -I` 执行（隔离模式，不加载脚本目录/用户 site-packages）。
- 文档改动必须同步 `qa/static_audit.py` 内的「宣称基线」（statement/expected），否则分数不可信；
  **禁止**改 `qa/QA-REPORT.md` 或 `scorecard.json` 来制造通过。
- 替换 `libs/three` 时整目录替换，禁止手工混搭不同版本的 core/module/addons。
- 每完成一个 Task 跑该 Task 的 Verification；每个 Task 一次提交，提交信息用
  `fix(qa): …` / `docs(qa): …` / `test(qa): …` / `ci(qa): …`。
- 不修改 `qa/out/` 里的历史证据；重跑会覆盖，属预期。
- 所有 UI 改动以 `qa/runtime_audit.py` 的对应断言为准，不以目测截图为准（截图只作补充证据）。

## Review Focus

1. **KG 断网真能开**：换本地 three.js 后，`runtime_audit.py 3d-scene-knowledge-graph`
   的 offline/load/console 三项必须全 pass；不能只看 importmap 改了。
2. **城市数字同源**：README 的 179 车、35,838 GLB tris、233k 运行时 tris 与
   `runtime_audit.py city-roam` 的 `__cityLife`/GL 采样一致；不允许“约”到看不出差异。
3. **模型 0 报错**：随机测试后立刻上传，`errBadge` 必须为空；`D1-RUN-model-classifier-console` pass。
4. **three.js 单哈希**：5 个 Web 项目 + drill vendor 的 `three.core.js` 只能有一个 sha256。
5. **CI 真跑测试**：workflow 必须执行 `studio/tests` 与 `qa/static_audit.py`，不是只 checkout。

---

### Task 0: 分支与基线（文档/框架入库）

**Files:**
- Add: `qa/**`、`docs/superpowers/specs/2026-12-02-qa-remediation-design.md`、
  `docs/superpowers/plans/2026-12-02-qa-remediation.md`
- Modify: `PLAN.md`（追加整改入口）

- [ ] **Step 1:** `git checkout -b qa-remediation`（当前工作区除 `qa/` 外应干净）。
- [ ] **Step 2:** 更新 `PLAN.md` 末尾追加：

```markdown
## 质检整改（2026-12-02）

- 报告：`qa/QA-REPORT.md`（C 7.36/10，P1×2 / P2×16 / P3×10）
- 设计：`docs/superpowers/specs/2026-12-02-qa-remediation-design.md`
- 计划：`docs/superpowers/plans/2026-12-02-qa-remediation.md`
- 摘要：`qa/FIX-PLAN.md`
```

- [ ] **Step 3:** `git add qa/ docs/superpowers/ PLAN.md && git commit -m "docs(qa): QA framework + remediation spec/plan"`。
- [ ] **Step 4: Baseline 复核**：`python -I qa/score.py`，Expected：`7.36 C`、P1=2。
- [ ] **Step 5:** `git status` clean。

---

### Task 1: 知识图谱 three.js 本地化（P1 · KG-CDN）

**Files:**
- Create: `3d-scene-knowledge-graph/web/libs/three/`（整目录复制 `model-classifier/libs/three/`）
- Modify: `3d-scene-knowledge-graph/web/index.html:151-152`
- Modify: `3d-scene-knowledge-graph/web/preview_person.html:31-32`
- Modify: `3d-scene-knowledge-graph/README.md`（快速开始/数据说明）

**Interfaces:**
- Consumes: canonical `model-classifier/libs/three/{three.core.js,three.module.min.js,addons/}`
- Produces: KG 两个页面断网可加载；`window.__viewer.state.objects=9`、`edges=7`、257 动画下拉。

- [ ] **Step 1:** 复制库：
  `cp -r model-classifier/libs/three 3d-scene-knowledge-graph/web/libs/three`
  （Windows Git Bash 可用；确保 `addons/loaders/GLTFLoader.js`、`addons/controls/OrbitControls.js` 存在）。
- [ ] **Step 2:** 两个 importmap 改为相对路径：
```json
"three": "./libs/three/three.module.min.js",
"three/addons/": "./libs/three/addons/"
```
- [ ] **Step 3:** README 补一句：`three.js r186 已本地化；断网可开。动画目录仍受 .gitignore 影响。`
- [ ] **Step 4: Verification:**
  `python -I qa/runtime_audit.py 3d-scene-knowledge-graph`
  Expected：`D1-RUN-...-load`、`D1-RUN-...-console`、`D1-RUN-...-offline` 全 pass；
  `D1-EXT` / `ROOT-10`（静态层）pass。
- [ ] **Step 5: 手动断网复核（可选但建议）：** 断开网络 → `python -m http.server 8080` →
  `http://127.0.0.1:8080/web/index.html` 能看到房间、人物、7 条交互、257 动画。
- [ ] **Step 6: Commit:** `fix(qa): localize three.js for knowledge graph (offline)`。

---

### Task 2: 城市车数与根/城市 README 数字（P1/P2）

**Files:**
- Modify: `city-roam/README.md:31,64`
- Modify: `README.md:11,83`
- Modify: `PLAN.md:46,57,58`

**设计口径（spec §4.2）：** 179 车（动态 80–260）；GLB 35,838 tris；运行时约 233,252 tris/帧；
`city.glb` 3.99MB；帧率不再写跨机器绝对值。

- [ ] **Step 1:** `city-roam/README.md:31`：
  `260 辆汽车` → `按道路总长动态 80–260 辆（本场景 179 辆）`。
- [ ] **Step 2:** `city-roam/README.md:64`：
  `三角形 219,518（预算 3M 的 7%）` → `GLB 35,838 tris，运行时约 233k tris/帧（含实例化）`；
  `车 260` → `车 179（动态 80–260）`；
  `~165fps` → `本机无头 d3d11 约 61–72fps（非真实 GPU 基准）`。
- [ ] **Step 3:** `README.md:11`：`260 辆车 / 200 名行人` → `179 辆车（动态 80–260）/ 200 名行人`。
- [ ] **Step 4:** `README.md:83`：`331,825 tris、glb 2.85MB` →
  `GLB 35,838 tris / 运行时约 233k tris/帧、glb 3.99MB`。
- [ ] **Step 5:** `PLAN.md:46` 同步；`:58` 的 `GLB 2.85MB` → `3.99MB`；
  `:57` 的 `41 条资源` → `42 条资源`（与 Task 8 一起）。
- [ ] **Step 6: Verification:** `python -I qa/runtime_audit.py city-roam` →
  `D2-FEAT-city-life` pass；`__cityLife` 车 179/人 200。
- [ ] **Step 7: Commit:** `docs(qa): align city counts and triangle/GLB claims with runtime`。

---

### Task 3: 模型 README 诚实化 + 展墙截图（P2）

**Files:**
- Modify: `model-classifier/README.md:40,45,79,83`
- Create: `model-classifier/screenshot-wall.png`

- [ ] **Step 1:** 参数量 `81,960` → `79,656`（以 `assets/ai/model.json.metrics.params` 为准）。
- [ ] **Step 2:** OA 占位符 → `OA 59.6%，top-5 88.5%`；补一句：
  `当前导出权重来自 4 epoch 运行（training_report.status="training"），不是 40 epoch 完整训练。`
- [ ] **Step 3:** 删除 `（约 X 分钟）` 占位；`--epochs 40` 保留为「完整训练建议」，并注明现状 4 epoch。
- [ ] **Step 4:** `cp qa/out/screenshots/model-wall.png model-classifier/screenshot-wall.png`
  （或重拍带预测面板的版本，≥1280×720）。
- [ ] **Step 5: Verification:** `python -I qa/static_audit.py` →
  `CLS-04/05/06` 与 `D6-DOC-links`、`D6-SHOT-model-classifier` 转 pass。
- [ ] **Step 6: Commit:** `docs(qa): correct model metrics and add wall screenshot`。

---

### Task 4: 并发 demo 空引用修复（P2 · MODEL-TWEEN）

**Files:**
- Modify: `model-classifier/main.js:417,431-432,441-449,454,475-479`

**Interfaces:**
- `demoToken`/`alive()` 语义不变；tween 回调统一增加「令牌 + 空值」守卫。
- 验收：随机测试后立即上传，`errBadge` 为空、`predMain` 更新、stageTag 含 `AI 判断`。

- [ ] **Step 1:** 在 5 处 tween 回调开头加：
```js
if (!alive() || !demoPoints || !demoMesh) return;
```
（`417` 可只判 `demoMesh`；`431-432`、`441-449`、`454`、`475-479` 判 `demoPoints` + `demoMesh`。）
- [ ] **Step 2:** 不改 `clearStage()` 的置空逻辑（避免误伤新 demo 的 token）。
- [ ] **Step 3: Verification:** `python -I qa/runtime_audit.py model-classifier` →
  `D1-RUN-model-classifier-console` pass、`D2-FEAT-cls-upload` pass、pageerrors=0。
- [ ] **Step 4:** 手动快速连点「随机测试 → 上传」3 轮，确认页内错误徽标不出现。
- [ ] **Step 5: Commit:** `fix(qa): guard demo tweens against cleared demoPoints`。

---

### Task 5: three.js 副本统一（P2 · D4-DUP-three）

**Files:**
- Replace: `city-roam/libs/three/{three.core.js,three.module.min.js,addons/}`
- Backup: `city-roam/libs/three.bak/`（提交前删除）

- [ ] **Step 1:** `cp -r city-roam/libs/three city-roam/libs/three.bak`。
- [ ] **Step 2:** 用 canonical 覆盖：`cp -r model-classifier/libs/three/* city-roam/libs/three/`。
- [ ] **Step 3: Verification:** `python -I qa/runtime_audit.py city-roam` →
  load/console/offline、信息卡、F/P、cruise 全 pass；`D4-DUP-three` pass（单一哈希）。
- [ ] **Step 4:** 目测 `qa/out/screenshots/city-day.png` / `city-night.png` 无材质异常。
- [ ] **Step 5:** 删除 `city-roam/libs/three.bak`；`git add` 替换文件。
- [ ] **Step 6: Commit:** `fix(qa): unify three.js r186 vendor copies`。

> 回滚：`git checkout -- city-roam/libs/three` 或从备份恢复。

---

### Task 6: KG 数据一致性 + 干净克隆说明（P2）

**Files:**
- Modify: `3d-scene-knowledge-graph/web/assets/anims/manifest.json`（`C3_-_Run_stageii.bytes`）
- Modify: `3d-scene-knowledge-graph/README.md`（快速开始/数据表）

- [ ] **Step 1:** 将 `C3_-_Run_stageii.bytes` 从 `6410700` 改为实际 `10307400`
  （用 `python -I` 读 manifest + `os.path.getsize` 写入，保持其余字段/缩进）。
- [ ] **Step 2:** README 增加：
  `web/assets/anims/`（约 4.2GB）被 `.gitignore` 排除；干净克隆下动画栏不可用，
  人物姿态与知识图谱可视化正常；按 AMASS 转换脚本重新生成后恢复。
- [ ] **Step 3: Verification:** `python -I qa/static_audit.py` →
  `D3-DATA-kg-anims`、`KG-08` 转 pass。
- [ ] **Step 4: Commit:** `docs(qa): disclose ignored anim assets; fix manifest bytes`。

---

### Task 7: CI + 依赖锁定（P2 · D5-CI-01 / D5-DEPS-01）

**Files:**
- Create: `.github/workflows/qa.yml`
- Modify: `3d-scene-knowledge-graph/requirements.txt`
- Modify: `qa/runtime_audit.py`（Chromium fallback，可选但建议）

- [ ] **Step 1:** 新增 workflow：

```yaml
name: qa
on: [push, pull_request]
jobs:
  static-and-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install pytest
      - run: python -m pytest studio/tests -q
      - run: python -I qa/static_audit.py
      - uses: actions/upload-artifact@v4
        if: always()
        with: { name: qa-static, path: qa/out/static.json }
```

- [ ] **Step 2（可选）:** 第二 job `runtime-smoke`：安装 `playwright pillow` +
  `python -m playwright install --with-deps chromium` → `python -I qa/runtime_audit.py`。
- [ ] **Step 3:** `runtime_audit.py` 启动加 fallback：`channel="chrome"` 失败时用
  `p.chromium.launch(...)`（CI 无 Chrome 时仍可跑）。
- [ ] **Step 4:** 锁依赖（本机已装版本）：

```
numpy==2.4.6
scipy==1.17.1
trimesh==5.1.0
pillow==12.3.0
pyyaml==6.0.3
requests==2.34.2
smplx==0.1.28
torch==2.13.0
```

CPU 安装注释放到文件头：`# pip install torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu`。
- [ ] **Step 5: Verification:** `python -I qa/static_audit.py` →
  `D5-CI-01`、`D5-DEPS-01` pass。
- [ ] **Step 6: Commit:** `ci(qa): add static+tests workflow; pin KG deps`。

---

### Task 8: 资源中心与绝对路径（P2/P3）

**Files:**
- Modify: `resource-hub/README.md:21,70`
- Modify: `resource-hub/AUDIT.md`（统计口径）
- Modify: `city-roam/README.md:49`
- Modify: `PLAN.md:57`

- [ ] **Step 1:** `resources.json` 注释 `41 条` → `42 条`；`PLAN.md:57` 同步。
- [ ] **Step 2:** README 外部语料 `550KB` 与 AUDIT `1,003KB` 加口径：
  `审计统计含解包后 SKILL.md；stats 550KB 为源文件（zip + llms）。`
- [ ] **Step 3:** `city-roam/README.md:49` 的 `"<Blender 安装目录>/blender.exe"` →
  `"<Blender 安装目录>/blender.exe"`（或 `$BLENDER`）。
- [ ] **Step 4:** `resource-hub/AUDIT.md` 绝对路径改相对路径或标注「本机审计快照」。
- [ ] **Step 5: Verification:** `python -I qa/static_audit.py` →
  `RH-08`/`RH-09`/`D4-PORT-01` 转 pass。
- [ ] **Step 6: Commit:** `docs(qa): fix resource counts, scope, and absolute paths`。

---

### Task 9: 同步 QA 框架的「宣称基线」（关键，否则分数失真）

**Files:**
- Modify: `qa/static_audit.py`（CITY-08、CITY-10、ROOT-01/02、CLS-04/05/06、KG-08、RH-08/09）
- Modify: `qa/manual_review.json`（移除已修复的 CLS-10 / 已通过的检查）

**为什么必须做**：QA 的 claim 检查是「硬编码当前 README 宣称」。文档修好后，旧基线仍会报
「不符」，导致误判。它是测试，必须跟着新口径更新。

- [ ] **Step 1:** 逐条更新 `claim(...)` 的 statement/expected：
  - `CITY-08` → 期望「运行时约 233,252 tris/帧」，actual 取 runtime；
  - `CITY-10` → 期望「车 179 / 人 200」；
  - `ROOT-01` → 期望「运行时约 233,252 tris/帧」；
  - `ROOT-02` → 期望 `3.99`；
  - `CLS-04` → `79656`；`CLS-05` → `59.6% / 88.5%`；`CLS-06` → `4`；
  - `KG-08` → 期望「README 已标注 gitignore/降级」；
  - `RH-08` → 期望 `42`（README 注释已是 42）。
- [ ] **Step 2:** 删除 `qa/manual_review.json` 的 `CLS-10`（占位符已修复）。
- [ ] **Step 3: Verification:** `python -I qa/static_audit.py`；Expected：
  `CITY-08` partial/pass、`CITY-10` pass、`ROOT-01/02` pass、`CLS-04/05/06` pass、
  `KG-08` pass、`RH-08` pass；`findings` 中 P1 仅剩 0。
- [ ] **Step 4:** `python -I qa/score.py`；Expected：**≥8.2 B、0 P1**。
- [ ] **Step 5: Commit:** `test(qa): sync claim baselines with corrected docs`。

---

### Task 10: 回归测试固化（P2/P3 · D5-TEST-*）

**Files:**
- Create: `qa/tests/test_runtime_smoke.py`
- Create: `3d-scene-knowledge-graph/tests/test_interaction_engine.py`
- Create: `model-classifier/tests/test_parity.py`
- Modify: `qa/runtime_audit.py`（提取可复用 runner，给测试 import）

**设计**：`runtime_audit.py` 的 `run_city/run_parts/run_model/run_kg/run_rh` 已返回 checks；
抽成 `run_project(name, browser, port) -> dict`，`main()` 只负责服务与 JSON 输出。
测试用 pytest 启动服务 + browser，逐项目断言 `status != fail`。

- [ ] **Step 1:** 重构 runner（不改变现有 JSON 格式/check id）。
- [ ] **Step 2:** `qa/tests/test_runtime_smoke.py`：5 项目参数化；断言
  load/console/offline/关键交互；标记 `@pytest.mark.slow`，CI 第二 job 跑。
- [ ] **Step 3:** KG 单测：合成场景 KD-Tree 接触判定（坐/靠/站/触摸各 1 例），断言
  `interactions.json` 的 7 条边与阈值边界。
- [ ] **Step 4:** 模型 parity：固定 8×3 点集 → numpy 前向 → 浏览器 `__predictPoints`
  比对 top-1 与概率误差 <1e-4（Playwright）。
- [ ] **Step 5: Verification:** `python -I -m pytest qa/tests -q`、`python -I qa/runtime_audit.py`
  全 pass；`D5-TEST-*` 5 项转 pass。
- [ ] **Step 6: Commit:** `test(qa): lock runtime + interaction + parity regressions`。

---

### Task 11: 城市计数器与 draw calls（P3）

**Files:**
- Modify: `city-roam/main.js:145-168`（唯一计数）
- Modify: `city-roam/scripts/build_city.py` + `city-roam/main.js`（draw call 优化，Phase 3 可选）

- [ ] **Step 1:** 保持 `state.buildingMeshes` 全量（拾取用），新增 `uniqueNames` Set：
  `base = o.name.replace(/_\\d+$/, '')`；`window.__city.buildings = uniqueNames.size`；
  `state.buildingBoxes` 只按唯一 base 建一次。
- [ ] **Step 2: Verification:** `__city.buildings===1140`；任一点击多材质建筑仍出信息卡。
- [ ] **Step 3（可选，大工程）:** 按材质合并建筑 + `instanceId→buildingId` 映射，
  目标 draw calls <1,000；保留点击/F/P；跑 `qa/runtime_audit.py city-roam` + 截图对比。
- [ ] **Step 4: Commit:** `fix(qa): dedupe city building counter`（优化另起提交）。

---

### Task 12: 最终复跑与文档收口

**Files:**
- Modify: `README.md`（加 QA 入口与当前验收数字）
- Regenerate: `qa/QA-REPORT.md`、`qa/scorecard.json`、`qa/out/*`

- [ ] **Step 1:** 根 README 增加：
  `质检：qa/QA-REPORT.md；复跑：python -I qa/static_audit.py / runtime_audit.py / studio_smoke.py / score.py`。
- [ ] **Step 2:** 全量复跑：
```bash
python -I qa/static_audit.py
python -I qa/runtime_audit.py
python -I qa/studio_smoke.py
python -I qa/score.py
```
- [ ] **Step 3:** Expected：0 P1；P2 ≤3；总评 ≥9.0 A；Studio 64 tests + 11 冒烟 pass。
- [ ] **Step 4:** 检查 `git status`，确认无临时项目/临时 sqlite；提交
  `docs(qa): final QA report after remediation`。

## Verification Matrix（最终）

| 检查 | 命令 | 期望 |
|---|---|---|
| KG 断网 | `python -I qa/runtime_audit.py 3d-scene-knowledge-graph` | offline/load/console pass |
| 城市数字 | `python -I qa/runtime_audit.py city-roam` | 179 车；`CITY-10` pass |
| 模型并发 | `python -I qa/runtime_audit.py model-classifier` | pageerrors=0；upload pass |
| 截图/链接 | `python -I qa/static_audit.py` | `D6-*` pass |
| three 统一 | 同上 | `D4-DUP-three` pass |
| CI/依赖 | 同上 | `D5-CI-01`/`D5-DEPS-01` pass |
| Studio 闸门 | `python -I qa/studio_smoke.py` | 11/11 pass |
| 总评 | `python -I qa/score.py` | Phase 1 ≥8.2 B；Phase 3 ≥9.0 A |

## 风险提示

- **不要**为了让 `CITY-10` 通过而把车数硬改成 260；默认按 spec 决策 A。
- **不要**在文档里写 40 epoch 而权重仍是 4 epoch；重训完成后再改。
- **不要**手工混搭 three.js 版本；整目录替换，跑运行时回归。
- CI runtime job 若在 GitHub 无 Chrome，使用 Playwright 自带 chromium fallback。
