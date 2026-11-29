# 项目二 Phase 2（爆炸拆解 + 数字孪生）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为已验证的 Phase 1 展台补齐原方案第 2、3 步：shell 级爆炸拆解/线框转台交互 + 侧边栏详情，以及纯前端数字孪生模拟（温度漂移/故障预警/状态面板/重置）。

**Architecture:** 单页面 ES Module 持续演进：新增 `generate_sensors.py`（传感器基线生成器，自带校验）产出 `sensors.json`；`index.html` 内按"爆炸状态机 / 单壳交互状态机 / 孪生模拟循环"三个内聚块扩展，侧边栏取代信息卡，状态面板右下常驻。所有动画手写缓动，不引依赖。

**Tech Stack:** three.js r186（本地化）、原生 ES Module、Python 3.14 + numpy（生成器）、交互式浏览器验收（无测试框架）。

**Spec:** `docs/superpowers/specs/2026-11-29-parts-showcase-phase2-design.md`（含 §8 评审记录，6 项决议已回写）

## Global Constraints

- 纯静态站点：`python -m http.server 8777` 即运行；不新增任何 npm/pip 依赖
- three.js r186 本地化路径不变（`libs/three/three.module.min.js` + `three.core.js` + addons）
- 全中文 UI；新 UI 控件样式沿用 `:root` 变量（--panel/--line/--accent）
- 不破坏 Phase 1：一行展示/底部标签/悬停高亮/点击查看详情能力/轴承差速
- 控制台 0 error / 0 unhandled rejection；⚠ sprite 与故障材质必须复用/回收，禁止每帧新增对象分配
- 阈值常量以设计文档为准：过热线 70°C、故障注入 3s 升至 85~95°C、故障持续 12s 自动恢复、故障注入周期 5s、重置冷却 8s、爆炸幅度 0.35、缓动 ~0.8s

## Review Focus

1. **快速连点同一零件**（爆炸中途反向、线框连点）→ 状态机幂等，最终状态 = 最后一次点击目标；测试见 Task 3 Step A3 / Task 4 Step A3
2. **极端工况**：10 件同时故障全红 → 不崩溃、重置全清；测试见 Task 5 Step A2
3. **sensors.json 缺失/损坏** → 页面降级（Phase 1 功能完好 + 面板显示"传感器离线"），不白屏；测试见 Task 5 Step A3
4. **点击 UI 控件/空白** → 不触发射线拾取；空白=收线框+关侧边栏不报错；测试见 Task 4 Step A4
5. **长时间运行泄漏** → ⚠ sprite 复用池、恢复后回收；测试见 Task 6 Step A1（renderer.info 计数不增长）

---

### Task 0: 仓库初始化（git）

**Files:**
- Create: `C:\Users\25714\Desktop\3D项目\.gitignore`

**Interfaces:**
- Produces: git 仓库（后续每任务末尾 commit 步骤依赖）

- [ ] **Step 1:** 写 `.gitignore`：`__pycache__/`、`*.pyc`、`abc_data/`、`*.log`、`Thumbs.db`
- [ ] **Step 2:** `git init && git add -A && git commit -m "chore: phase 1 baseline (verified showcase)"`；Run: `git log --oneline`，Expected: 1 条提交
- [ ] **Step 3:** 若 git 不可用（未安装），在 PLAN.md 记录并跳过所有后续 commit 步骤（不阻塞主流程）

### Task 1: 传感器基线生成器 generate_sensors.py

**Files:**
- Create: `parts-showcase/scripts/generate_sensors.py`
- Create(生成): `parts-showcase/assets/sensors.json`

**Interfaces:**
- Consumes: `parts-showcase/assets/parts.json` 的 `parts[].id`（10 个固定 id）
- Produces: `assets/sensors.json`，结构 `{version:1, hotThreshold:70, parts:[{id, baseTemp, tempAmp, tempPeriod, vibBase, vibSpike}]}`；Task 5 的 JS `fetch('./assets/sensors.json')` 按 `id` 建 Map 消费；`--check` 子命令供验收复跑

- [ ] **Step 1: 写校验器（测试先行）** 在 `generate_sensors.py` 实现 `check(path, parts_ids)`：文件存在、10 个 id 与 parts.json 完全一致无多余、`baseTemp∈[38,55]`（保证预警态可达但基线不过热）、`tempAmp∈[3,8]`、`hotThreshold==70`、`vibBase∈[1.0,3.5]`、`vibSpike∈[6,10]`
- [ ] **Step 2: 跑校验确认 FAIL** Run: `python -I scripts/generate_sensors.py --check`，Expected: FAIL（sensors.json 不存在）
- [ ] **Step 3: 实现生成器** `main()`：读 parts.json，按确定性伪随机（`random.Random(id)` 种子）生成各字段写 JSON；`--check` 走 Step 1 校验
- [ ] **Step 4: 跑校验 PASS** Run: `python -I scripts/generate_sensors.py --check`，Expected: PASS（10 件全部通过）
- [ ] **Step 5: Commit** `git add -A && git commit -m "feat: sensors baseline generator with self-check"`

### Task 2: 侧边栏取代信息卡

**Files:**
- Modify: `parts-showcase/index.html`（DOM: `<div id="info">` 整块替换为 `<div id="sidebar">`；CSS 新增 sidebar 样式；JS: `showInfo()` 改造为 `openSidebar(i)`，新增 `closeSidebar()`、`updateSidebarStatic(i)`；click 处理器里 `showInfo(idx)` → `openSidebar(idx)`；`#infoClose` 逻辑并入 `closeSidebar()`）

**Interfaces:**
- Consumes: `partEntries[i].meta`（Task 已存在于 Phase 1）与 `pickables`
- Produces: DOM 锚点 `#sidebar`(含 `#sbName/#sbEn/#sbCat/#sbSpec/#sbShells/#sbTris/#sbFile/#sbShellList/#sbSensors`)；JS `openSidebar(i)`/`closeSidebar()`/`refreshSidebarShellList(i)`（Task 3/4/5 调用）；侧边栏打开时写入 `sidebarOpenIndex`（-1 表示关）

- [ ] **Step A1: 断言先行（浏览器 evaluate，应 FAIL）** `!document.getElementById('sidebar') && !!document.getElementById('info')` 为 true（旧结构仍在）；Expected: FAIL 表达式（即 sidebar 不存在）
- [ ] **Step A2: 实现** 替换 DOM/CSS/JS；shell 清单由 OBJ 分组名聚合：`entry.meshes.map(m => m.name)` 分组计三角形数（`geometry.attributes.position.count/3`，非索引）
- [ ] **Step A3: 断言 PASS** 点击零件后 evaluate：`document.getElementById('sidebar').classList.contains('show') && !document.getElementById('info')` → true；`sbShellList` 子项数 = 该件 shell 数；点 `#sbClose` → `.show` 移除
- [ ] **Step A4: Phase 1 回归** 悬停高亮、旋转动画、底部标签仍工作（截图比对）；Commit `feat: sidebar replaces info card`

### Task 3: 多 shell 爆炸拆解状态机

**Files:**
- Modify: `parts-showcase/index.html`（新增代码块 `/* ---- 爆炸拆解 */`；click 处理器：已选中零件且 `shells>1` → `setExploded(i, !entry.exploded)`）

**Interfaces:**
- Consumes: `partEntries[i]`（含 `holder.children` = shell 子对象、`meta.shells`）、Task 2 的 `openSidebar/closeSidebar`
- Produces: `computeExplodeDirs(entry)` → `THREE.Vector3[]`（按 shell 子对象顺序；零向量回退 `(0,1,0)`；**bearing 特例**：shell0=+Y、shell1=−Y、其余=径向）；`setExploded(i, target:boolean)`（easeInOutCubic ~0.8s，连点时以最新 target 为准、当前值起点的平滑反向）；`entry.exploded`/`entry.explodeAnim={from,to,start}`；`EASE = easeInOutCubic`

- [ ] **Step A1: 断言先行** evaluate `(typeof computeExplodeDirs)` → `'undefined'`；Expected: FAIL（未实现）
- [ ] **Step A2: 实现** 加载后预计算并缓存每零件 `entry.explodeDirs`（禁止每帧分配 Vector3）；动画在 `animate()` 中按 `performance.now()` 驱动 shell `position = basePos + dir * 0.35 * ease(t)`
- [ ] **Step A3: 断言 PASS** ① 点击轴承后 1.2s evaluate：全部 shell 子对象 `position.length()>0.05` 且互不相同（外圈/内圈 Y 方向相反）；② 1s 内连点 3 次后最终 `entry.exploded === false` 且动画平滑收敛不跳变；③ 再点一次恢复原位 `position≈0`
- [ ] **Step A4: 回归** 爆炸中悬停高亮/信息卡仍正常；Commit `feat: shell explode state machine`

### Task 4: 单壳零件交互（线框 + 转台）

**Files:**
- Modify: `parts-showcase/index.html`（代码块 `/* ---- 单壳交互 */`；click 处理器分支：已选中且 `shells===1` → `toggleWireframe(i)`）

**Interfaces:**
- Consumes: `entry.mat`（每零件共享材质）、`entry.speed`（Phase 1 自转）、Task 2 侧边栏
- Produces: `toggleWireframe(i)`（关→开：`mat.wireframe=true` + `spinOnce(i)`；开→关：仅关）；`spinOnce(i)`（0.9s 内额外旋转 `2π`，期间该零件 Phase 1 自转暂停，结束恢复）；`entry.wireframeOn`/`entry.spinUntil`/`entry.baseSpeed`

- [ ] **Step A1: 断言先行** evaluate `typeof toggleWireframe` → `'undefined'`；Expected: FAIL
- [ ] **Step A2: 实现** 转台用 `entry.spinUntil = now + 900`，`animate()` 中自转速度改为 `spinUntil > now ? SPIN_RPM(2π/0.9s) : baseSpeed`；线框状态写入侧边栏标记
- [ ] **Step A3: 断言 PASS** ① 点齿轮后 evaluate `mat.wireframe===true` 且 0.9s 内 `rotation.y` 增量 ≈ 2π±0.2，结束后自转恢复（连续两次采样差 ≈ baseSpeed）；② 再点一次 `wireframe===false`；③ 连点 3 次 → 状态 = 单次 toggle 结果（幂等收敛）
- [ ] **Step A4: 空白/控件隔离** evaluate 点击画布空白区（坐标 800,120）→ 线框收起、侧边栏关闭、无异常；点击 `#badge`/`#hint` 等控件不触发射线拾取（click 处理器 `closest('#info,#sidebar,#panel,#badge,#hint,#loader')` 早退）；Commit `feat: single-shell wireframe + turntable`

### Task 5: 数字孪生模拟循环

**Files:**
- Modify: `parts-showcase/index.html`（代码块 `/* ---- 数字孪生 */`；DOM: 右下 `#panel`（10 行温度条+状态）与左下 `#btnReset`；加载序列追加 sensors.json fetch）
- Modify: `parts-showcase/index.html` 侧边栏 `#sbSensors` 填充逻辑（温度/振动实时一行）

**Interfaces:**
- Consumes: Task 1 `assets/sensors.json`；`partEntries[i].mat`；Task 2 `#sbSensors`
- Produces: `twinState[i] = {temp, vib, faulted, faultUntil, baseTemp, tempAmp, tempPeriod, vibBase, vibSpike}`；`startTwin()`/`resetTwin()`/`injectFault(i)`；`setPartTemp(i, temp)`（材质按 70°C 超出量 lerp 红，需与悬停高亮共存：高亮只改 emissive，热色只改 color，互不覆盖对方通道）；⚠ sprite 复用池 `getWarningSprite(i)`（canvas 三角，1Hz 闪烁，仅故障零件头顶挂载）

- [ ] **Step A1: 断言先行** evaluate `typeof startTwin` → `'undefined'`；Expected: FAIL
- [ ] **Step A2: 实现** 主循环每帧：`temp = base + A·sin(t/τ+φ) + noise(±0.5)`；注入器每 5s 随机选一未故障零件 → 3s 升至 85~95 → 持续 12s → 3s 回落；面板行 = id+名称+温度+状态色；重置 = 全部 faulted=false、⚠ 回池、温度瞬回基线、冷却期 `cooldownUntil = now+8000`
- [ ] **Step A3: 降级与极端断言 PASS** ① 临时把 fetch URL 改为 404 → 面板显示"传感器离线"、Phase 1 全功能正常（改回后恢复）；② evaluate 连续 `injectFault` 全部 10 件 → 全红+10 行高亮+10 个 ⚠，无异常；③ `resetTwin()` → 全清 + 冷却 8s 内注入器不动作（连跑两次 reset 也幂等）
- [ ] **Step A4: 侧边栏实时** 选中任一零件，`#sbSensors` 文本每秒变化含 `°C` 与 `mm/s`；Commit `feat: digital-twin simulation loop`

### Task 6: 终验 + 文档收口

**Files:**
- Create: `parts-showcase/screenshot-explode.png`、`screenshot-twin.png`、`screenshot-reset.png`
- Modify: `parts-showcase/README.md`（功能清单 + 新截图）、`PLAN.md`（项目二标记完成）

- [ ] **Step A1: 泄漏观察** evaluate 记录 `renderer.info.memory`（geometries/textures）与场景 `⚠` sprite 数，运行 60s（含 2 轮故障恢复）后计数不增长
- [ ] **Step A2: V1–V6 全量验收** 按设计文档 §7 执行：三张截图（爆炸态/过热+预警态/重置后）+ V5 DOM 断言（侧边栏展开含温度振动、`#info` 不存在、面板 10 行、故障标记正确）+ V6 错误收集器 0 条
- [ ] **Step A3: 文档更新 + Commit** `docs: phase 2 acceptance evidence`；汇报含截图
