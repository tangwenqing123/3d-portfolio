# 🔧 项目二：机械零件交互式数字展台

Three.js + 参数化 CAD 模型的可交互零件展台。**零依赖安装**——全部资源本地化，本地起个静态服务即可运行。

## 快速开始

```bash
cd parts-showcase
python -m http.server 8777
# 浏览器打开 http://127.0.0.1:8777/
```

## 功能

- **一行展台**：10 个机械零件各自站在独立底座上，缓慢自转（转速各不相同）
- **底部标签**：每个零件下方悬浮中文标签（名称 + 类别 + 规格材料）
- **悬停高亮**：鼠标悬停零件 → 蓝色自发光高亮
- **点击详情**：弹出信息卡片（名称/类别/规格/壳体数/三角面数/文件名）
- **轴承彩蛋**：深沟球轴承的内圈与 9 颗滚珠以不同转速差速旋转（模拟真实运转）
- **自由视角**：拖拽旋转 / 滚轮缩放（OrbitControls + 阻尼）

## 数据来源说明（诚实标注）

零件模型为 **参数化程序生成 v1**（`scripts/generate_parts.py`，纯 numpy 建模，无 CSG 依赖），
OBJ 格式与 ABC Dataset 一致，展示层代码与数据来源完全解耦。

真实的 ABC Dataset chunk 0000 OBJ 归档实测 **7.9 GB**（NYU Archive 直链），
不适合只为取 10 个模型就整块下载。后续作品升级走 `scripts/download_abc_chunk.py`
（断点续传，下载后用 7-Zip 解压，把 OBJ 放进 `assets/models/` 即可无缝替换）。

## 几何质量保证

`generate_parts.py` 内置逐 shell 自检（失败即退出非零）：

| 检查项 | 说明 |
|---|---|
| 水密性 | 每条边恰好被 2 个三角形共享（按位置合并顶点后统计） |
| 法线朝向 | 有向体积 > 0，否则自动翻转 winding |
| 退化剔除 | 零面积三角形自动移除 |
| 归一化 | 每件最大边长 = 1.0，几何中心居中 |

当前 10 件共 16,064 三角形，全部通过。

## 目录结构

```
parts-showcase/
├── index.html                  # 展台页面（Three.js r186, ES Module + importmap）
├── assets/
│   ├── parts.json              # 零件清单（名称/类别/规格/面数元数据）
│   └── models/*.obj            # 10 个零件模型（含法线，flat 外观）
├── libs/three/                 # three.js 本地化（three.module.min.js + three.core.js + addons）
├── scripts/
│   ├── generate_parts.py       # 参数化建模 + 几何自检
│   └── download_abc_chunk.py   # 真实 ABC 分块下载通道（后续升级用）
├── screenshot-overview.png     # 全景截图
└── screenshot-interact.png     # 交互截图（点击齿轮 → 高亮 + 信息卡）
```

## 迭代路线（对齐总计划）

- [ ] 第2步交互：点击零件爆炸拆解动画（轴承已预留分组 shell0/1/2+）
- [ ] 第3步数字孪生：sensors.json 模拟温度/振动、故障预警、重置按钮
- [ ] 数据升级：替换为真实 ABC Dataset OBJ
