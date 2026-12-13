# QA 修复方案（基于 2026-12-02 质检报告）

> 正式设计：`docs/superpowers/specs/2026-12-02-qa-remediation-design.md`
> 执行计划：`docs/superpowers/plans/2026-12-02-qa-remediation.md`（Task 0–12，逐项勾选）
>
> 当前：**C 级 · 7.36/10**，P1 ×2、P2 ×16、P3 ×10。
> 目标：Phase 1 后 **0 P1 / ≥8.2 B**；Phase 2 后 **P2 ≤ 8**；Phase 3 后 **≥9.0 A**。
> 依据：[QA-REPORT.md](QA-REPORT.md) ｜ [scorecard.json](scorecard.json) ｜ [RUBRIC.md](RUBRIC.md)

## 0. 验收方式

每批修复后固定复跑：

```bash
python -I qa/static_audit.py          # 静态/数据 → qa/out/static.json
python -I qa/runtime_audit.py         # 5 个 Web 项目实测 → qa/out/runtime.json
python -I qa/studio_smoke.py          # 闸门冒烟 → qa/out/studio_smoke.json
python -I qa/score.py                 # 重新评分 → scorecard + 报告
```

通过标准：报告里对应 finding 消失，且 `qa/out/runtime.json` 中该项目加载/控制台/离线检查为 pass。
**不允许**只改报告让分数上涨；文档与实测必须一致。

## 1. 先拍板的三个选择

| # | 决策 | 推荐 | 理由 |
|---|---|---|---|
| A | 城市车数：改文档还是强制 260 | **改文档为 179（动态 80–260）** | 代码按道路长度算密度，避免车道重叠；强塞 260 需重做间距/性能复验 |
| B | 模型训练：文档写 4 epoch 还是重跑 40 | **先按现状写 4 epoch / OA 59.6%**；重跑作为后续增强 | `training_report.json` 只有 4 个 epoch，`status="training"`；重跑纯 numpy CPU 耗时不可控 |
| C | three.js 统一源 | **以 `model-classifier/libs/three` 为 canonical（r186，addons 最全）** | 已实测 r186 可驱动 KG 的 GLTFLoader/OrbitControls；city 可用其全量 addons |

若选 B 重跑：数据已就位（`data_raw/ModelNet40` + 2GB zip），命令为
`python -I scripts/train_pointnet.py --points 512 --epochs 40`；跑完后再用新
`training_report.json` 的 OA/轮次替换文档，**不要先写 40 再训练**。

---

## 2. Phase 1：消 P1 + 高影响 P2（约 4–6h）

### FIX-01 知识图谱 three.js 本地化（P1，KG-CDN）

**文件**
- 新建 `3d-scene-knowledge-graph/web/libs/three/`，从 `model-classifier/libs/three/` 复制：
  `three.core.js`、`three.module.min.js`、`addons/`（至少保留 `loaders/GLTFLoader.js`、
  `controls/OrbitControls.js`；整目录复制最省事）。
- `3d-scene-knowledge-graph/web/index.html:151-152`
- `3d-scene-knowledge-graph/web/preview_person.html:31-32`

**改法**

```json
"imports": {
  "three": "./libs/three/three.module.min.js",
  "three/addons/": "./libs/three/addons/"
}
```

两个页面都改；README 的「纯静态」说明补一句「three.js r186 已本地化，断网可开」。

**验证**
- `python -I qa/runtime_audit.py 3d-scene-knowledge-graph`
- 期望：`D1-RUN-...-offline` pass、`D1-EXT` pass、`ROOT-10` pass；
- 断网手动复核：停掉网络后 `python -m http.server 8080`，打开 `/web/index.html`，
  应看到房间、人物、7 条交互、257 动画下拉。
- 注意：r186 与 r160 的 addon 差异已由 QA 的「CDN→本地替换」实测覆盖；若出现
  GLTFLoader 报错，改用 r160 的本地副本，**不要混用 r160 core + r186 addons**。

### FIX-02 城市车数口径（P1，CITY-CARS）

**推荐 A：文档对齐实测**
- `city-roam/README.md:31`：`260 辆汽车` → `按道路总长动态 80–260 辆（本场景 179 辆）`
- `city-roam/README.md:64`：`车 260` → `车 179（动态 80–260）`
- `README.md:11`：`260 辆车 / 200 名行人` → `179 辆车（动态 80–260）/ 200 名行人`
- 若 `PLAN.md` 或验收脚本文档提到 260，同步。

**可选 B：代码固定 260**
- `city-roam/city-life.js:139` 改为 `const carCount = 260;`
- 必须重新截图检查车道重叠、夜间头灯、fps；不推荐在投递前做。

**验证**：`D2-FEAT-city-life` pass；`CITY-10` pass。

### FIX-03 根 README / 城市 README 数字（P2，ROOT-01/02、CITY-08）

以本次实测为准，并写清口径：

| 位置 | 现在 | 改为 |
|---|---|---|
| `README.md:83` | `331,825 tris、glb 2.85MB` | `GLB 35,838 tris / 运行时约 233k tris/帧、glb 3.99MB` |
| `PLAN.md:46` | `331,825 tris、glb 2.85MB` | 同上（或标注「历史记录，以 qa 报告为准」） |
| `PLAN.md:57-58` | `41 条资源` / `2.85MB` | `42 条资源` / `3.99MB` |
| `city-roam/README.md:64` | `219,518 tris` / `~165fps` | `GLB 35,838 tris，运行时约 233k tris/帧` / `无头 d3d11 约 61–72fps（非真实 GPU 基准）` |

**验证**：`ROOT-01`、`ROOT-02`、`CITY-08` 转 pass；`D3` 分数上升。

### FIX-04 模型 README 诚实化（P2，CLS-04/05/06/10）

`model-classifier/README.md`

| 行 | 现在 | 改为 |
|---|---|---|
| 40 | `共 81,960 参数` | `共 79,656 参数`（以 `model.json.metrics.params` 为准） |
| 45 | `OA **XX.X%**，top-5 **XX.X%**` | `OA 59.6%，top-5 88.5%` |
| 45 附近 | 未说明训练状态 | 补一句：`当前导出权重来自 4 epoch 运行（training_report.status=training），不是 40 epoch 完整训练` |
| 79 | `（约 X 分钟）` | 填本机实测耗时，或删除括号 |
| 83 | `--epochs 40` | 保留为「完整训练建议命令」，并注明当前权重非该配置产物 |

**验证**：`CLS-04/05/06/10` 转 pass。

### FIX-05 补展墙截图（P2，MODEL-SHOT）

```bash
cp qa/out/screenshots/model-wall.png model-classifier/screenshot-wall.png
```

或重拍一张带随机识别结果的（更适合作品集首图）。保持 1280×720 以上。
**验证**：`D6-DOC-links`、`D6-SHOT-model-classifier` pass。

### FIX-06 并发 demo 空引用（P2，MODEL-TWEEN）

`model-classifier/main.js` 的 tween 回调都加「令牌 + 空值」保护：

- `417`：`if (!alive() || !demoMesh) return;`
- `431-432`：`if (!alive() || !demoPoints || !demoMesh) return;`
- `441-449`：回调开头 `if (!alive() || !demoPoints) return;`
- `454`：`if (!alive() || !demoPoints) return;`
- `475-479`：`if (!alive() || !demoPoints || !demoMesh) return;`

根因：`clearStage()` 在 `main.js:290-296` 把 `demoPoints=null`，而上一次 demo 的收尾
tween 仍在跑；`alive()` 只在阶段之间检查，没在 tween 回调内检查。

**验证**：模型页连续「随机测试 → 立刻上传」不再出现 `页面错误 ×N`；
`D1-RUN-model-classifier-console`、`D2-FEAT-cls-upload` 转 pass。

---

## 3. Phase 2：一致性与门禁（约 3–4h）

### FIX-07 统一 three.js 副本（P2，D4-DUP-three）
- 用 canonical `model-classifier/libs/three/{three.core.js,three.module.min.js,addons/}`
  覆盖 `city-roam/libs/three/`；city 需要的 OrbitControls/PointerLockControls/
  GLTFLoader/OBJLoader/BufferGeometryUtils/SkeletonUtils 全部包含。
- 覆盖后跑 `qa/runtime_audit.py city-roam`，确认加载、信息卡、F/P、0 报错。
- 期望：全部 `three.core.js` 同一 sha256；`D4-DUP-three` pass。
- 回滚：先备份 city 旧 `libs/three`。

### FIX-08 最小 CI（P2，D5-CI-01）
新增 `.github/workflows/qa.yml`：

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
  runtime-smoke:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install playwright pillow
      - run: python -m playwright install --with-deps chromium
      - run: python -I qa/runtime_audit.py
```

若 CI 无 Chrome，给 `runtime_audit.py` 的启动加 fallback：
`channel="chrome"` 失败时改用 Playwright 自带 chromium。

### FIX-09 锁定 Python 依赖（P2，D5-DEPS-01）
`3d-scene-knowledge-graph/requirements.txt` 按本机已装版本锁：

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

CPU-only 环境注释：
`# pip install torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu`
（Windows 本机可能是 `2.13.0+cpu`；CI 若解析失败，改用 index-url 方式）。

### FIX-10 知识图谱干净克隆说明（P2，KG-08）
`3d-scene-knowledge-graph/README.md` 的快速开始/数据表补：
> `web/assets/anims/`（约 4.2GB）被 `.gitignore` 排除。干净克隆下动画栏不可用，
> 人物姿态与知识图谱可视化正常；按 AMASS 转换脚本重新生成后恢复。

### FIX-11 动画 manifest 字节修正（P2，D3-DATA-kg-anims）
`web/assets/anims/manifest.json:416` 的 `C3_-_Run_stageii.bytes` 由 `6410700`
改为实际 `10307400`；或重导出该 bin。跑 `D3-DATA-kg-anims` 确认 257/257 匹配。

### FIX-12 资源中心文档一致性（P3，RH-08/09）
- `resource-hub/README.md:21`：`41 条资源` → `42 条资源`。
- `resource-hub/AUDIT.md` 的 1,003KB 与 README 550KB 加口径说明：
  「审计统计含解包后 SKILL.md；stats 的 550KB 为源文件（zip + llms）」。
- `PLAN.md:57` 的 41 → 42。

### FIX-13 绝对路径（P2，D4-PORT-01）
- `city-roam/README.md:49` 的 `"D:/04_工具/Blender/5.0.0/blender.exe"` 改为
  `"<Blender 安装目录>/blender.exe"` 或 `"$BLENDER"`。
- `resource-hub/AUDIT.md` 的 `C:\Users\25714\...` 改为相对路径，或标注「本机审计快照」。

---

## 4. Phase 3：加固与优化（1–2 天）

### FIX-14 可重复回归测试（P2/P3，D5-TEST-*）
- 新增 `qa/tests/test_runtime_smoke.py`：复用 `qa/runtime_audit.py` 的 runner，
  按项目参数化，断言零 fail；CI 的 runtime job 直接跑它。
- 新增 `3d-scene-knowledge-graph/tests/test_interaction_engine.py`：
  KD-Tree 接触判定/高度分带的样本级测试。
- 新增 `model-classifier/tests/test_parity.py`：用 `make_parity_fixture.py` 的
  固定点集比较 numpy 与 JS 前向输出。
- 资源中心：把分区计数/搜索/弹窗断言放进 runtime smoke。
- 验收：5 个项目的 `D5-TEST-*` 由 partial 转 pass。

### FIX-15 城市 draw calls（P3，M-CITY-DRAWCALLS）
现状约 5,237 draw calls/帧。方案：
- 构建期按材质合并建筑，页面端用 `InstancedMesh` 或合并 mesh；
- 维护 `instanceId → buildingId` 映射，`pickAt` 用 `hit.instanceId` 回溯建筑；
- 保留点击信息卡、拾取高亮；
- 验收：draw calls < 1,000，信息卡/F/P 仍通过，截图无明显变化。

### FIX-16 城市建筑计数（P3，M-CITY-COUNTER）
`city-roam/main.js:145-168`：
- 保留 `state.buildingMeshes` 全量用于拾取；
- 另建 `uniqueNames` 集合，`name.replace(/_\\d+$/, '')` 去重；
- `window.__city.buildings` 输出唯一数 1140，`buildingBoxes` 也按唯一数建。
- 验收：`__city.buildings===1140`；点击任一多材质建筑仍出信息卡。

### FIX-17 文档与可访问性收尾（P3）
- 根 README 增加「质检」入口：`qa/QA-REPORT.md` 与复跑命令。
- 图标按钮补 `aria-label`（`#query-clear`、`#infoClose`、`#panelClose`、`#btnReset` 等），
  图片补 `alt`。
- 修 `RH-08/09`、`PLAN.md` 历史数字。

---

## 5. 验证矩阵

| 检查 | 命令 | 通过标准 |
|---|---|---|
| 知识图谱离线 | `qa/runtime_audit.py 3d-scene-knowledge-graph` | load/console/offline 全 pass |
| 城市车数与交互 | `qa/runtime_audit.py city-roam` | `D2-FEAT-city-life` pass；信息卡/F/P 仍 pass |
| 模型并发 | `qa/runtime_audit.py model-classifier` | console 0、upload pass、`errBadge` 空 |
| 展墙截图 | `D6-DOC-links` / `D6-SHOT` | pass |
| three 副本 | `D4-DUP-three` | 单一 sha256 |
| CI/依赖 | `D5-CI-01` / `D5-DEPS-01` | CI 存在；8/8 行有 `==` |
| Studio 闸门 | `python -I qa/studio_smoke.py` | 11/11 pass |
| 总评 | `python -I qa/score.py` | Phase 1 ≥8.2 B；Phase 3 ≥9.0 A |

## 6. 风险与回滚

| 变更 | 风险 | 回滚 |
|---|---|---|
| KG 换 r186 本地库 | addon API 差异 | 保留原 CDN importmap；或换 r160 本地副本 |
| city 换 canonical three | 渲染差异 | 备份 `city-roam/libs/three` 后整目录还原 |
| 强制 260 车 | 车道重叠/fps | 回退公式；优先文档方案 |
| 40 epoch 重训 | CPU 长跑 | 保留现有 weights.bin/training_report 备份 |
| CI runtime job | 环境不稳 | 先只保留 static+pytest，runtime 设为 nightly/可选 |

## 7. 执行顺序与预估

1. **Batch 1（投递前）**：FIX-01 → 02 → 03 → 04 → 05 → 06。约 4–6h。
2. **Batch 2（质量门禁）**：FIX-07 → 08 → 09 → 10 → 11 → 12 → 13。约 3–4h。
3. **Batch 3（加固）**：FIX-14 → 16 → 15 → 17。约 1–2 天。

先做 1、2 两批即可从 **C 7.36 → B（预计 8.6–8.9）**；三批完成并复跑后目标 **A ≥9.0**。
