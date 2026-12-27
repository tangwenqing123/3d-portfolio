# 🏭 工厂流水线 360° — 发动机总装车间场景重建

按参考图重建的现代化发动机总装车间：727 个对象、约 99,500 三角面、55 盏灯，交付成图、360° 全景与 8 区域拼图。Blender 5.2 headless + bpy 分阶段构建，全程序化 PBR 材质。

![主渲染](output/renders/final.png)

## 快速开始

用 Blender 5.2 打开 [`output/final.blend`](output/final.blend)（主相机 `CAM_Hero`）。重渲：打开工程按 **F12**，即按 EEVEE 光线追踪 128 TAA、1920×1280 输出到 `renders/final.png`。

## 交付物

| 文件 | 内容 |
|---|---|
| `output/final.blend` | 可编辑工程（同时保留 Cycles 设置供高质量重渲） |
| `output/renders/final.png` | 最终渲染（1920×1280，EEVEE 128 TAA） |
| `output/renders/panorama_360.png` | 360° 等距柱状全景 |
| `output/renders/contact_sheet.png` | 8 个区域视图拼接 |
| `output/renders/ref_match_portrait.png` | 参考构图对照 |
| `output/DELIVERY_REPORT.md` | 交付报告（空间/规格/QA/参考匹配自评全量记录） |

## 技术规格

- Blender 5.2.2 LTS；厂房 22 × 38 × 8.2 m，1 BU = 1 m
- 27 m 滚筒输送线（10 台 V8 总成）+ 装配/质检/设备/仓储/物流五区；KPI 大屏、工位屏、安灯、机器人码垛、AGV
- 727 对象 / 473 网格 / 61 材质 / ~99,500 三角面 / 55 盏灯；全程序化 PBR，无外部贴图
- 色彩管理 AgX + 轻微 Bloom；主相机 27 mm，3:2

## 验收口径（2026-12-05 交付）

- `qa_check.py --profile render` 覆盖 9 组 727 对象：**悬空/脱离部件 0**；无反向法线、材质缺失、错误 UV、负缩放等 error（完整报告 `output/qa_report_final.json`）
- 视觉检查：8 区域视图 + 360° 全景 + 参考构图视图，未见悬空、穿插、法线异常或贴图缺失

## 已知未过项 / 边界

- 剩余 **57 条 error 均为复合构件内部隐藏共面三角**（墙板/肋、工字柱腹板、桁架、发动机内部、人物关节等），在 360° 多角度渲染中不可见、无闪烁——作为静态渲染场景的可接受项记录，口径不放宽也不隐瞒
- 614 条 warning 主要为无 UV（单色程序材质无需）与隐藏背面
- 本场景为渲染交付，非游戏资产：无 LOD、无碰撞；参考为真实车间杂物密度，本场景为现代化演绎（保留主要叙事元素）
- 过程试渲染与中间 .blend（`work/`、`output/renders/views/`、`final_v*.blend`）按仓库约定不入库
