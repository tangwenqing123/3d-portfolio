# 项目一·城市虚拟漫游 设计文档 — 真实 OSM 数据 + Blender 流水线

- 日期: 2026-11-29
- 状态: 待评审（用户方向已批准：路线=Blender headless 流水线；城市=上海·外滩+陆家嘴；视频导出以自动巡航替代）
- 上游: `PLAN.md`（三项目路线图）、用户确认的原三大项目方案（GLM 规划稿）
- 前序交付: `parts-showcase/` 项目二已完成（Phase 1 + Phase 2 验收通过），其工程模式（纯静态 + 本地化 Three.js r186 + 截图验收）为本文基准

## 1. 意图与动机

求职作品集项目一。基于**真实 OpenStreetMap 数据**构建上海外滩+陆家嘴街区的可漫游 3D 场景，展示空间数据处理（投影/解析/提取）、程序化生成、Blender 自动化流水线与 Three.js 交互开发的复合能力。与项目二共用一个作品集仓库与工程风格；本次数据路径已实测可用，**使用真实数据，不做程序化假城市兜底**。

## 2. 目标 / 非目标 / 反目标

**目标**
- G1 数据管线：`scripts/download_osm.py` 从 Overpass（mail.ru 镜像）下载外滩+陆家嘴 bbox 的建筑/道路/水系 → 解析投影 → `assets/data/city.json`（含每栋建筑元数据），**一键可重跑**
- G2 Blender 构建：`blender -b -P scripts/build_city.py`（headless，全自动）挤出建筑、按面积分配材质、主干道路灯、黄浦江水面 → 导出 `assets/city.glb` + 元数据
- G3 网页交互：glTF 加载 + 昼夜循环（60s/圈，太阳/环境光/雾/路灯联动）+ 点击建筑信息卡 + WASD 第一人称 + 自动漫游夜景巡航
- G4 离线可用：three.js r186 本地化拷贝至 `city-roam/libs/three/`，本地服务即可打开
- G5 数据诚实性：信息卡区分高度来源（标签值/层数×3m/中位数估算）；页脚标注 © OpenStreetMap contributors (ODbL)
- G6 验收：0 控制台报错 + 截图集（昼景总览/夜景/信息卡/第一人称/自动巡航）

**非目标（V1 不做，全部保留为升级路线图候选，见 §9）**
- 视频文件导出（V1 以自动巡航相机路径替代，导出能力放升级阶段）
- 交通/行人/车辆模拟
- 真实纹理贴图与照片级渲染（V1 用程序化材质：白膜+夜景发光风格）
- 移动端适配、建筑内部可进入
- OSM 数据修复/完善（V1 数据 as-is 使用）

**反目标（出现即失败）**
- 用程序化假数据替代真实 OSM 街区格局（程序化只允许作用于：无标签高度兜底、非标签建筑屋顶噪声±15%、材质、路灯；不得改变路网/水系/建筑轮廓）
- 页面依赖网络资源（CDN/在线瓦片）才能打开
- 需要手动 Blender GUI 步骤（一切 Blender 操作必须 headless 一键重跑）
- 破坏仓库既有内容（`parts-showcase/` 不可改动）

## 3. 约束

- 纯静态站点：`python -m http.server` 即可运行（同展台）
- 本网络实测（2026-11-29）：overpass-api.de 主站及 kumi/private.coffee/osm.jp 镜像**不可达**；**maps.mail.ru 镜像可用**（实测查询成功，数据基线新鲜）。脚本须含超时与重试
- Blender 5.0.0：`D:\04_工具\Blender\5.0.0\blender.exe`（另有 5.2；路径作为脚本顶部常量可改）；glTF 导出器内置
- Python 3.14.4，**无 Node**；Python 仅用标准库
- three.js r186 本地化（`three.module.min.js` + `three.core.js` 自 `parts-showcase/libs/three/` 拷贝）；**注意**：本地 addons 现仅有 OrbitControls/OBJLoader，本项目所需的 **GLTFLoader 与 PointerLockControls 需构建时一次性 vendor**（unpkg / jsdelivr / raw.githubusercontent 三源实测均可达，取 `three@0.186.0/examples/jsm` 对应文件），vendor 后页面完全离线
- 性能预算：约 1.2 千栋建筑（bbox 实测 1167）、三角形 ≤ 3M、加载秒级（合批/实例化策略由构建者定）
- 全中文 UI

## 4. 方案取舍（用户已确认）

**技术路线**
- A. 纯 Python + Three.js 运行时挤出（否决）：链路最短，但简历不体现 Blender 能力
- B. Blender headless 流水线（**采用**）：用户确认本机有 Blender 5.0/5.2；贴合其职业工具链（白膜产线背景）；简历呈现 OSM→Blender→glTF→Three.js 全链路；headless 保留全自动可验证性
- C. A 主线 + Blender 附件脚本（否决）：附件未经运行验证，有诚实性风险（Blender 既已存在，此折中无必要）

**数据源**
- osmbuildings.org/data（否决：403 实测失效）
- overpass-api.de 主站 / kumi / osm.jp 镜像（否决：本网络不可达）
- **maps.mail.ru 镜像（采用）**：实测执行查询成功

**城市区块**：上海·外滩+陆家嘴（用户选定；跨黄浦江，真实高度标签密度高，昼夜与天际线效果最佳）

## 5. 已定实现决策

| 决策点 | 结论 |
|---|---|
| Overpass 查询 | 端点 `https://maps.mail.ru/osm/tools/overpass/api/interpreter`（2026-11-29 实测可用，主站不可达）；`[out:json]` + `out geom`（几何内联，免解引用节点表）；bbox 内 `way[building]` + 道路（highway 主干层级）+ 水系（natural=water / riverbank）+ 水系相关 relation；是否纳入 building multipolygon relation 由构建者按实测决定 |
| bbox 起点 | **(31.2280, 121.4800, 31.2440, 121.5080) ≈ 4.6km²**（2026-11-29 实测：建筑 1140 way + 27 relation = **1167 栋**，高度标签覆盖率 39.2%）。比原计划大：原候选 bbox（外滩条带+江面+陆家嘴嘴尖）实测仅 216 栋——陆家嘴为大地块低密度 CBD，且江面占比高，单独使用城市体量感不足，故向西扩入外滩西侧老城。性能预算不受影响（见 §3）。构建者可微调，**最终值与实测计数须记录在 README** |
| 投影 | 局部米制：以 bbox 中心为原点的等距圆柱近似（x=Δlon·cos(lat0)·111320，y=Δlat·110540）或 UTM 51N，构建者二选一；场景 Y-up，地面/江面为 y=0 |
| 高度规则 | `height` 标签(解析为米) → `building:levels`×3 → 中位数兜底；来源字段 `tag/levels/est` 直通信息卡。脚本须打印**高度标签覆盖率**报告 |
| 屋顶噪声 | Simplex ±15% 仅作用于 `levels/est` 来源建筑；`tag` 来源建筑高度**不动**（对原方案的诚实性修正：真实测量值不得篡改）。Python 标准库无 Simplex——用轻量 value noise 或哈希噪声替代，构建者实现 |
| 材质分配 | 占地面积 >2000m² → 玻璃（半透明+金属度）；≤2000m² → 混凝土；另有路面/水面/灯杆/灯头材质，共约 6 种。夜景发光由页面端驱动 emissive，不改 glTF 基色 |
| 路灯 | 沿主干道折线每 ~30m 采样，灯杆（细圆柱）+灯头（发光小球），实例化；夜间 emissive 亮起 |
| 信息卡 | 点击建筑显示：名称（无则"未命名建筑"）/高度+来源徽标（标签·层数·估算）/占地面积/层数（如有）/OSM id。实现载体（glTF node extras vs sidecar JSON 按 node name 映射）构建者定 |
| 昼夜循环 | 60s 一圈：太阳方位/高度驱动平行光，天色/雾色插值，夜晚路灯与玻璃 emissive 渐亮。**附时间轴滑杆+暂停键**（演示与截图验收可复现任意时刻） |
| 控制模式 | 默认 OrbitControls 环视；F = WASD+PointerLock 第一人称（贴地行走，建筑外扩 0.5m 的简单阻挡）；P = 夜景自动巡航（相机样条：外滩沿线→跨江→陆家嘴环线，~45s/圈，期间强制夜间时段，任意键退出） |
| 文件布局 | `city-roam/{index.html, main.js, libs/three/*, assets/{city.glb, city_meta.json, data/{osm_raw.json, city.json}}, scripts/{download_osm.py, build_city.py}, README.md}`；osm_raw.json >5MB 则加入 .gitignore。**脚本边界**：download_osm.py = 下载+解析+投影 → 产出 `city.json`（重跑不依赖 Blender）；build_city.py = 读 city.json → glb + meta（需 Blender headless） |
| 验收方式 | 沿用展台先例：本地服务 + 交互式浏览器截图 + DOM 断言（evaluate），不引入测试框架（无 Node 约束延伸到验收工具） |
| 产物入库 | 用户确认：`city.glb` + `city_meta.json` 提交仓库，glb 预算 **≤20MB**——克隆/分享后零工具即可打开页面；重建产生的二进制历史日后可用 LFS/清理治理 |

## 6. 留给构建者的决定

bbox 最终取值（按实测调优）、投影具体实现、Overpass QL 细节（multipolygon 取舍、道路层级筛选）、路面网格生成方式（折线条带 vs Blender 曲线）、glTF extras vs sidecar 载体、相机样条控制点、材质参数微调、加载进度 UI、噪声函数选型。

## 7. 验收标准

- V1 数据：`download_osm.py` 一键重跑成功并打印自检报告（建筑数/高度覆盖率/道路总长/水系面积）；建筑数 ≥1000 且真实高度标签覆盖率 ≥35%（两项均有 2026-11-29 实测先例：1167 栋 / 39.2%；不达标则调整 bbox 并记录最终值）。**门禁语义**：这是首次构建的健全性检查，bbox 基线已实测达标；后续因 OSM 数据漂移导致轻微不达标时，记录实际值到 README 并继续，不阻塞构建
- V2 构建：`blender -b -P build_city.py` 一键成功导出 `city.glb`，打印对象数/材质数/三角形数，断言三角形 ≤3M 且文件体积 ≤20MB，0 traceback
- V3 昼景总览：建筑/道路/江面/路灯可见（截图）
- V4 夜景：经时间轴滑杆切至夜间，路灯+玻璃发光、天色变化可复现（截图）
- V5 信息卡：点击任一命名人楼（如上海中心/东方明珠，若标签存在）显示名称+高度+来源徽标（截图 + DOM 断言）
- V6 第一人称：F 进入后视点位于街道高度，WASD 可移动（截图 + DOM 断言模式指示）
- V7 自动巡航：P 进入夜景巡航，画面沿江移动，任意键退出（截图）
- V8 控制台 0 error / 0 unhandled rejection；断网状态下刷新可正常加载（无外部请求）

## 8. 评审记录（builder check 2026-11-29）

独立评审代理提出 5 问，分拣结果：4 问已由勘察/文档修正解决（答案已写入上文），1 问提交用户：

| # | 问题 | 归属 | 结论 |
|---|---|---|---|
| 1 | 本地 addons 缺 GLTFLoader/PointerLockControls，r186 来源？ | 勘察解决 | unpkg/jsdelivr/raw.github 三源实测 200，构建时一次性 vendor，页面保持离线（§3） |
| 2 | `city.glb`/`city_meta.json` 是否入库 + 体积上限 | **用户** | 已确认：产物入库，glb 预算 ≤20MB（§5 产物入库行 / V2） |
| 3 | `city.json` 未出现在文件布局，脚本边界不清 | 文档笔误 | download_osm.py 产出 city.json（重跑不需 Blender），已补入 §5 布局行 |
| 4 | V1 双门禁（数量/覆盖率）冲突时何者优先 | 构建者拍板 | 门禁=首次构建健全性检查，基线已实测达标；OSM 漂移后不达标→记录并继续（§7 V1） |
| 5 | mail.ru 可用端点 URL 未记录 | 勘察解决 | 精确 URL 已写入 §5 查询行 |

## 9. 后续升级路线图（V1 通过验收后的候选，不阻塞本次评审）

用户确认：以下五项全部保留为升级方向，V1 架构须为其留好接口（事实上已满足）。

| 升级项 | 在 V1 架构上的升级路径 |
|---|---|
| 视频文件导出 | 自动漫游相机路径（P 键）已存在 → 挂 MediaRecorder 录制 canvas → webm 导出，零管线改动 |
| 交通/行人/车辆模拟 | city.json 已含道路等级折线 → 实例化车辆沿路网移动（日间时段） |
| 真实纹理/照片级渲染 | glTF 材质槽可直接升级为贴图/PBR 材质；或页面端程序化增强 |
| 移动端适配 | 触摸控制替代 PointerLock + UI 响应式 |
| OSM 数据修复/完善 | city.json 是单一数据源、管线幂等 → 修数据后重跑 download_osm.py 即可 |
