# ⛈️ 山地雷暴气象站 — 双参考图复刻场景

按两张参考图复刻的山地雷暴环境气象站（控制台、雷暴蓄能器、法拉第舱；倒计时结束的静态关键状态）：567 个网格、213,076 三角面，`src/build.py` 全程序化从零生成，Cycles CPU 出图。Blender 5.2.2 LTS。

![成图](output/renders/final.png)

## 快速开始

- 用 Blender 5.2 打开 [`output/final.blend`](output/final.blend)（主相机 `CAM_Hero`，另有 5 台 `CAM_Review_*` 审图相机）
- 重开核验（读交付文件本身）：`python src/tools/verify_final.py` → 网格/材质/命名/单位/缺失文件自检
- 目标与参考图量取：[`reference-brief.md`](reference-brief.md)；交付与测量值全量记录：[`output/REPORT.md`](output/REPORT.md)

## 交付物

| 文件 | 内容 |
|---|---|
| `output/final.blend` | 完整场景 5.91 MB；Cycles CPU / 2304×1536 / 256 采样 + 自适应降噪；AgX；两张 3072×2048 雷暴天空贴图已打包，无外链 |
| `output/renders/final.png` | 成图 2304×1536（CPU 渲染 278 s） |
| `reference-brief.md` | 目标简报（题目要求 + 参考图反投影量取） |
| `output/REPORT.md` | 交付报告（逐件对应、规模、QA、复核） |

## 规模与规范

- 567 网格 / 213,076 三角面 / 37 个程序化材质（唯一贴图为打包天空）/ 8 盏灯 / 6 台相机
- 所有物体符合 `SM_`/`GRP_`/`LGT_`/`CAM_`/`COL_` 命名；世界缩放 1、变换烘焙进顶点；公制 1 单位 = 1 m；`missing_files = []`

## 验收口径（2026-12-06 交付）

- 资产 QA：**0 error / 52 warning**
- 参考匹配：轮廓 IoU **0.866 过线**
- **视觉最终门未过：SSIM 0.33、边缘 IoU 0.34 低于门槛**——根 README 如实标注，口径不改

## 已知未过项 / 边界

- 视觉最终门未过（同上）——这是当前最大的诚实边界，复刻方向性/构图/色彩达标，像素级相似度未达标
- 平台参考图（`ref/`）与过程 .blend、审图（`work/`）按仓库约定不入库；`work/review_final/` 与 `prev/` 各保留 1 张入库例外
