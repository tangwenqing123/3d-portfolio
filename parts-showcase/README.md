# 🔧 项目二：机械零件交互式数字展台（Phase 2 完成）

Three.js + 参数化 CAD 模型的可交互零件展台，带 shell 级爆炸拆解与数字孪生模拟。**零依赖安装**——全部资源本地化，本地起个静态服务即可运行。

## 快速开始

```bash
cd parts-showcase
python -m http.server 8777
# 浏览器打开 http://127.0.0.1:8777/
```

## 功能清单

**Phase 1（已验证）**
- 一行展台：10 个零件独立底座 + 自转 + 中文标签（名称/类别/规格）
- 悬停高亮、自由视角（拖拽/缩放）、轴承差速旋转彩蛋

**Phase 2（本阶段，已验证）**
- 💥 **爆炸拆解**：点击已选中的多壳零件 → 各 shell 沿质心方向散开（0.8s 缓动），再点收回；轴承外圈+Y/内圈−Y/9 珠径向，11 壳全部可见分离
- 🔲 **线框 + 转台**：点击已选中的单壳零件 → 线框切换（0.9s 转台一圈精确 2π，期间接管自转）；点击空白收回
- 📋 **详情侧边栏**：shell 构成清单（分组面数）+ 全量元数据 + 实时温度/振动 + 线框状态（取代 Phase 1 信息卡）
- 🌡 **数字孪生模拟**：温度正弦漂移 → >70°C 材质渐红 → 每 5s 随机故障（3s 升至 85~95°C、持续 12s、3s 回落自动恢复）→ 头顶 ⚠ 闪烁（1Hz，复用池）→ 右下温度状态面板（10 行，故障高亮）
- ↺ **重置按钮**：全清故障/温度回基线/清警告，8s 故障冷却期
- 🛡 **降级容错**：sensors.json 缺失 → 面板显示"传感器离线"，Phase 1 功能不受影响

## 数据来源说明（诚实标注）

零件模型为 **参数化程序生成 v1**（`scripts/generate_parts.py`，纯 numpy 建模，无 CSG 依赖），
OBJ 格式与 ABC Dataset 一致，展示层代码与数据来源完全解耦。

真实的 ABC Dataset chunk 0000 OBJ 归档实测 **7.9 GB**（NYU Archive 直链），
后续升级走 `scripts/download_abc_chunk.py`（断点续传 + 7-Zip 解压，OBJ 放入 `assets/models/` 即可无缝替换）。

## 几何质量保证

`generate_parts.py` 逐 shell 自检（失败即退出非零）：水密性（每边恰 2 面）、法线朝向（有向体积>0，自动翻转）、退化剔除、归一化（max-dim=1）。当前 10 件 16,064 三角形全部通过。

## 验收证据（Phase 2）

| 验收项 | 证据 |
|---|---|
| V1 爆炸 11 壳分离/收回 | `screenshot-explode.png` + DOM 断言（shell0Up/shell1Down/ballsDistinctDirs=9） |
| V2 线框切换/转台 | `screenshot-wireframe.png`（needsUpdate 修复后线框渲染实拍）+ 速率比 16.4（理论 2π/0.9s ÷ 基速 = 16.6） |
| V3 过热+预警 | `screenshot-twin.png`（过热红色 + ⚠ 预警 + 面板故障行高亮，混合工况实拍：8 故障 / 2 已自动恢复） |
| V4 重置全清 | `screenshot-reset.png`（面板全"正常"实拍）+ colorsRestored/tempsBackToBase 断言 |
| V5 DOM 断言 | 旧信息卡移除、面板 10 行、侧边栏槽位齐全 |
| V6 控制台 | 全程 0 error / 0 unhandled rejection（错误收集器实测） |
| 泄漏观察 | 60s 含多轮故障恢复：geometries 恒 63、textures 封顶 24（警告精灵一次性上传，池上限 10） |
| 降级容错 | 404 与结构损坏（合法 JSON+错误 schema）均实测：面板"传感器离线"、零白屏、Phase 1 功能完好 |

## 目录结构

```
parts-showcase/
├── index.html                  # 展台页面（Three.js r186, ES Module + importmap）
├── assets/
│   ├── parts.json              # 零件元数据清单
│   ├── sensors.json            # 传感器基线（generate_sensors.py 产出）
│   └── models/*.obj            # 10 个零件模型
├── libs/three/                 # three.js 本地化（three.module.min.js + three.core.js + addons）
├── scripts/
│   ├── generate_parts.py       # 参数化建模 + 几何自检
│   ├── generate_sensors.py     # 传感器基线生成器（--check 自校验）
│   └── download_abc_chunk.py   # 真实 ABC 分块下载通道
├── screenshot-*.png            # 验收截图（全景/交互/爆炸/线框/孪生/重置）
└── README.md
```

## 迭代路线

- [x] 第1步：模型筛选与展台搭建（Phase 1）
- [x] 第2步：交互逻辑开发（爆炸拆解/线框转台/侧边栏）
- [x] 第3步：数字孪生模拟（sensors/故障预警/重置）
- [ ] 数据升级：替换为真实 ABC Dataset OBJ
