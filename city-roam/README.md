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

## 重建管线（数据更新时）

```bash
# ① 下载+解析+投影（Python 3.14 仅标准库；Overpass mail.ru 镜像，主站在本网络不可达）
python -I scripts/download_osm.py            # 产出 assets/data/{osm_raw.json, city.json} + 自检报告
python -I scripts/download_osm.py --check    # 仅校验

# ② Blender headless 建模（路径常量在脚本顶部可改）
"D:/04_工具/Blender/5.0.0/blender.exe" -b -P scripts/build_city.py -- \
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

- 三角形 217,815（预算 3M 的 7%）｜ `city.glb` 2.63MB（预算 20MB 的 13%）
- 断网可完整加载（外部请求 0）；控制台 0 error / 0 unhandled rejection

## 验收（V1–V8 全部通过，2026-11-29）

| 项 | 证据 |
|---|---|
| V1 数据自检 | 上方自检报告（≥1000 栋 ✓ 覆盖率 ≥35% ✓） |
| V2 构建自检 | glb 校验报告（键集一致/6 材质/取向探针 ✓） |
| V3–V7 | ![昼](screenshot-day.png) ![夜](screenshot-night.png) ![信息卡](screenshot-info.png) ![第一人称](screenshot-fp.png) ![巡航](screenshot-cruise.png) |
| V8 离线/零错 | 无头 Chrome 拦截全部外部请求后完整加载，0 控制台错误 |

后续升级方向（视频导出/交通模拟/真实纹理/移动端/数据修复）见 `docs/superpowers/specs/2026-11-29-city-roam-design.md` §9。
