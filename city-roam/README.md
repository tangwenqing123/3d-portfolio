# 🌐 城市虚拟漫游 — 外滩+陆家嘴（真实 OSM 数据）

基于 **OpenStreetMap 真实数据**的上海外滩+陆家嘴街区可漫游 3D 场景。三段幂等流水线：
Overpass 下载解析 → Blender headless 建模导出 glTF → Three.js 离线网页。
求职作品集项目一，展示空间数据处理（等距圆柱投影/多边形耳裁剪三角化）、程序化生成与 Web 3D 交互开发。

![昼景](screenshot-day.png)

## 快速开始

```bash
cd city-roam
python -m http.server 8791
# 浏览器打开 http://127.0.0.1:8791
```

无构建工具、无外部请求（three.js r186 已本地化），克隆即用。

## 操作

| 操作 | 效果 |
|---|---|
| 拖拽 / 滚轮 | 环视 / 缩放 |
| 点击建筑 | 信息卡：名称 · 高度+来源徽标（标签/层数×3/估算）· 占地 · 层数 · OSM id |
| 底部时间轴 | 拖动设定时刻（60s/圈自动昼夜循环，⏸ 暂停） |
| **F** | 第一人称（WASD 移动 · 鼠标环视 · 建筑阻挡 · Esc 退出） |
| **P** | 夜景自动巡航（外滩→跨江→陆家嘴环线，约 45s/圈，任意键退出） |

## V2 生动化（2026-11-29）

- 🚗 **交通与行人**：按道路总长动态 80–260 辆汽车（本场景实测 179 辆）沿路网双车道按等级限速行驶（trunk 14 / primary 12 / secondary 8 / tertiary 6 m/s，夜间头灯）、200 名行人沿人行道行走——全部 InstancedMesh，实例坐标来自真实道路网；沿建筑与过江水面的路段已剔除（过江桥段车流进出伪影为此取舍的可感知残余）
- 🏢 **建筑窗格**：程序化窗格贴图（日间格纹 / 夜间 42% 随机亮窗暖光），窗距 3m 在 Blender 构建期烘焙 UV，逐楼偏移去相关
- 🌳 **绿化**：109 块 OSM 真实公园/草地（61.2 万m²）；行道树 = 42 个真实 natural=tree 点位 + 沿次干道程序化补植（OSM 树点不足，已如实注明）
- 🚦 **街道家具**：12 处主干道交叉口斑马线、134 个真实 traffic_signals 红绿灯（红绿黄 18s 循环）、87 个真实公交站（雨棚+站牌）
- 街道家具/车/行人坐标全部来自 city.json（真实数据），几何为页面端程序化生成

![日间街道](screenshot-street.png)
![行人与红绿灯](screenshot-pedestrian.png)
![夜间车流与亮窗](screenshot-night-life.png)

## 重建管线（数据更新时）

```bash
# ① 下载+解析+投影（Python 3.14 仅标准库；Overpass mail.ru 镜像，主站在本网络不可达）
python -I scripts/download_osm.py            # 产出 assets/data/{osm_raw.json, city.json} + 自检报告
python -I scripts/download_osm.py --check    # 仅校验

# ② Blender headless 建模（路径常量在脚本顶部可改）
"<Blender 安装目录>/blender.exe" -b -P scripts/build_city.py -- \
    --in assets/data/city.json --out assets/city.glb --meta assets/city_meta.json
# 构建时取向探针：断言最高建筑沿 Z 轴（防止坐标双重转换导致城市侧躺），失败即退出
# --check（无需 Blender）：断言 glb 节点键集/材质/逐楼三角形>0/总量/体积
```

## 数据与诚实性

- **范围**：bbox (31.2280, 121.4800, 31.2440, 121.5080) ≈ 4.6km²，2026-11-29 实测：**建筑 1140 栋**（含陆家嘴天际线与外滩界面）、地面道路 420 条总长 68.9km（tunnel=yes 已过滤，不渲染沉入江底的隧道）、水系（黄浦江）2.43km²
- **高度三级规则**：`height` 标签 → `building:levels`×3 → 全场景中位数兜底；信息卡以徽标区分来源
- **确定性噪声**：仅对 levels/est 来源建筑施加 ±15% 屋顶变化（按建筑 id 种子），真实测量值不动
- 数据 © OpenStreetMap contributors，ODbL 许可（页面右下角已标注）

## 性能

- GLB 静态 35,838 tris（预算 3M 的 1.2%）；运行时含实例化约 233k tris/帧 ｜ `city.glb` 3.99MB（含窗格 UV 与双材质槽，预算 20MB 的 20%）｜ 页面端实例化：车 179（动态 80–260）+ 行人 200 + 树 650（真实 42 + 补植 608）｜ 本机无头 d3d11 约 68–77fps（非真实 GPU 基准，两次采集见 `qa/QA-REPORT.md`）
- 断网可完整加载（外部请求 0）；控制台 0 error / 0 unhandled rejection

## 验收（V1–V8 全部通过，2026-11-29）

| 项 | 证据 |
|---|---|
| V1 数据自检 | 上方自检报告（≥1000 栋 ✓ 覆盖率 ≥35% ✓） |
| V2 构建自检 | glb 校验报告（键集一致/6 材质/取向探针 ✓） |
| V3–V7 | ![昼](screenshot-day.png) ![夜](screenshot-night.png) ![信息卡](screenshot-info.png) ![第一人称](screenshot-fp.png) ![巡航](screenshot-cruise.png) |
| V8 离线/零错 | 无头 Chrome 拦截全部外部请求后完整加载，0 控制台错误 |
| V2.1–V2.6（生动化） | 街道截图（车 260/行人 200/斑马线 12 处）· 夜间亮窗+头灯 · 绿地 109 块+树 650 · 真实站点/信号灯坐标断言 · 实测 ~165fps · 0 报错 |

后续升级方向（视频导出/交通模拟/真实纹理/移动端/数据修复）见 `docs/superpowers/specs/2026-11-29-city-roam-design.md` §9。
