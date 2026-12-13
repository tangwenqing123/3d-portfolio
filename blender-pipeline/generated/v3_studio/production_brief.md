# Production Brief — 废墟图书馆 v3（blender-studio 专业化版）

## Request / deliverable
- 单张 hero 参考图复刻：废墟哥特图书馆立体小景。
- 交付：可编辑 `.blend`、一张最终渲染、QA 报告。
- 目标：**reference match + render-only**，不是游戏资产导出。

## Style packs read
- `stylized-style`：形状语言、有限色板、剪影清晰、细节放在纹理而非微几何。
- `painterly-style` / `hand-painted-style`：手绘感表面、边缘磨损、脏迹、色差。
- `dark-gritty-mood`：暗色废墟基调、暖窗光、强对比、体积感。

## Visual pillars
- Silhouette：悬浮岛 + 左书柜 + 右尖拱窗 + 地面焦散。
- Shape language：石=方/不规则，木=圆角/线脚，藤=曲线，窗=尖拱。
- Palette：暗背景 `#2d2827`、木 `#534632`、暖亮 `#daba78`、玻璃红/黄/绿/蓝/琥珀、苔绿/花红白。
- Materials：石粗糙 + 缝隙脏迹；木纹 + 边缘磨损；玻璃自亮 + 铅条；苔藓/叶湿度感。
- Wear：石/木轻-中磨损（0.2–0.4），不做到“废弃 0.7+”。

## Budget
- Render-only：目标 ≤1.5M tris、≤3,000 objects；优先实例/合并，不追 LOD。
- 贴图：程序化 PBR，2k 等效；不下载外部贴图（题目允许程序化等效）。
- 材质槽：8–12 个共享材质；避免每对象一材质。

## Target
- Blender **5.0.0**（平台任务约束）。
- `blender-studio` 的 5.2/5.3 脚本只在 5.0 兼容时使用；不兼容时用 5.0 API 等价实现。
- 渲染：EEVEE，AgX，exposure 控制整体亮度；Compositor 5.0 API + Glare。
- 无 rig/animation/cloth/hair；无引擎导出。

## Naming / collections
- 目标命名：`SM_*` 网格、`MAT_*` 材质、`CAM_*` 相机、`LGT_*` 灯光。
- 集合：`COL_Geo_Hero`、`COL_Geo_Supporting`、`COL_Lights`、`COL_Cameras`、`COL_Ref`。
- 1 unit = 1 m；不导出负缩放/未应用缩放（render-only 可接受 warning，但要记录）。

## QA gates
- `qa_check.py --profile render`：z-fighting/floating/inverted 必须修；scale/UV 警告可接受并记录。
- `review_shots.py`：solid + wire 多角度接触表，人工看轮廓/断开/穿插。
- `silhouette_qa.py`：blockout 门 + 最终门（SSIM/边缘/轮廓/调色板/饱和度/亮度）。
- 视觉匹配清单：相机/轮廓/深度/材质/灯光/调色，≥8/10 Match/Close 才算 visual pass。

## Out of scope
- 书柜背面/柜内被挡层板、窗外景物、房间后墙/天花板、拱窗背面。
- 游戏 LOD/ORM/texel density/引擎导出（除非后续转 glTF）。
- 商业素材库/原始贴图。
