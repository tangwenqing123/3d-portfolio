# 交付报告 — 山地雷暴气象站（题目 7713887848924434212）

日期 2026-12-06 · Blender 5.2.2 LTS · 全部内容由 `src/build.py` 程序化从零生成（未复制参考目录内任何工程或资产）

## 1. 交付物

| 文件 | 内容 |
|---|---|
| `output/final.blend` | 完整场景，5.91 MB。Cycles CPU / 2304×1536 / 256 采样 / 自适应 + 降噪；AgX「Medium High Contrast」；合成器辉光 + 暗角；场景相机 `CAM_Hero`，另有 5 台 `CAM_Review_*` 审图相机。两张 3072×2048 雷暴天空贴图已打包，无外链文件。 |
| `output/renders/final.png` | 成图，2304×1536，渲染耗时 278 s（CPU）。 |
| `reference-brief.md` | 目标简报（题目要求 + 参考图量取值）。 |
| `work/` | 过程证据：QA JSON、审图、对比图（见第 5、6 节）。 |

重开核验（`src/tools/verify_final.py` 读取交付文件本身）：567 个网格 + 6 个空物体 + 8 盏灯 + 6 台相机；37 个材质；213,076 三角面；所有物体符合 `SM_`/`GRP_`/`LGT_`/`CAM_`/`COL_` 命名；世界缩放均为 1、网格变换全部烘焙进顶点（location/rotation/scale 均为 0/0/1）；单位公制、1 单位 = 1 m；`missing_files = []`。

## 2. 题目要求对应

| 要求 | 落实 |
|---|---|
| 山地雷暴环境 | 程序化生成的岩顶山体（极坐标高度场，含两侧近处岩角与舷窗内远景尖峰）、墙脚石堆、雷暴云天空贴图 + 多处远处闪电、顶部「云层裂口」主光。 |
| 控制台 | 院内前左 (-3.46, -1.49)，1.70 × 2.00 × 0.50 m，朝前右转 23.5°。外观按 image_2：青绿边框显示屏、暖白 7 段数显、青绿「人在舱内安全」盾牌 + 接地符号、DISCHARGING、1–9/CLEAR/0 键盘、橙色 START、MANUAL、琥珀闪电、赤陶底带 + 青底板、接地脚踏、两个铜旋钮与接地电缆。布局/位置按 image_1 反投影。 |
| 雷暴蓄能器 | 左后 (-4.10, 1.26)：骨白陶瓷座 + 穹顶、4 道带辐条铜环、铜球 + 四珠冠；球顶向上分叉的放电电弧（自发光核心 + 冷蓝辉光 + 两盏放电灯）。 |
| 法拉第舱 | 右侧 (3.48, 0.91)：胶囊舱体，带铆钉的青绿拱门框（门朝向镜头左前，舱内可见）、舱内顶灯与坐垫、跨拱铜管、接地盾牌、两级台基。 |
| 倒计时结束的静态关键状态 | 控制台显示「00 s」+ CYCLE COMPLETE + DISCHARGING，蓄能器放电，法拉第舱在站内可见。 |
| 整体 look / 布局按 image_1 | 相机反解后逐件反投影：环墙、3 舷窗、木拱门、2 壁灯、温度计、气压钟、风向袋、风速计、绝缘子、铜轨位置与参考叠加重合（见 6.1）。 |

## 3. 规模

| 集合 | 网格数 | 三角面 |
|---|---|---|
| COL_Console | 73 | 13,560 |
| COL_Accumulator | 35 | 30,312 |
| COL_Cabin | 38 | 22,424 |
| COL_Architecture | 134 | 56,588 |
| COL_Props | 68 | 28,056 |
| COL_Environment | 219 | 62,136 |
| **合计** | **567** | **213,076** |

材质 37 个，全部为程序化节点材质（Principled BSDF，无贴图；天空为唯一贴图且已打包）。灯光 8 盏：`LGT_Key_StormBreak`、`LGT_Fill_Front`、`LGT_Rim_BackRight`、`LGT_Lantern_1/2`、`LGT_Cabin_Interior`、`LGT_Discharge_Core/Bolt`。

## 4. QA 门禁（插件 `qa_check.py --profile render`，运行在交付文件 `output/final.blend` 上）

结果文件：`work/qa_final.json`、`work/qa_final.txt`。

| 集合 | 物体 | errors | warnings | pass |
|---|---|---|---|---|
| Console | 73 | 0 | 26 | True |
| Accumulator | 35 | 0 | 0 | True |
| Cabin | 38 | 0 | 7 | True |
| Architecture | 134 | 0 | 16 | True |
| Props | 68 | 0 | 1 | True |
| Environment | 219 | 0 | 2 | True |

**QA_ALL pass=True**（z-fighting、悬浮/脱离部件、法线内翻、非流形、退化面、未应用缩放、UV、材质等检查项 0 error）。另有自写探针确认全场景无绕向不一致的边（除下列 5 个文字网格的「捏合边」）。

### 52 条 warning 的处置（全部为有意保留，原因如下）

| 类别 | 数量 | 原因 |
|---|---|---|
| hidden back-to-back faces（叠放零件的背面相对） | 42 | 铭牌/按键/屏/图标都是嵌在宿主上的独立闭合实体，它们的背面与宿主正面贴合。这是让「悬浮部件」检查有意义的前提；隐藏面占比极小。 |
| inconsistent face winding（5 个文字网格：`SM_Console_Label_s`、`_Label_Cycle`、`_Label_Manual`、`_Key_04_Text`、`_Key_09_Text`，共 20 条边） | 5 | 字形轮廓自相接触处（4 的尖顶、9 的交接、s 的两端）在文字转网格时天然形成 >2 面共边的「捏合边」。无视觉影响；若不焊接这些点则变成数百个重复顶点告警，权衡后保留焊接。 |
| asset lowest point 不在 z=0 | 4 | 设计如此：控制台底板/脚踏沉入地面 4.7 cm；塔基埋入山体到 −3.2 m；接地铜带沿外墙下到 −0.5 m；山体裙边没入云海到 −190 m。 |
| zero-area UV faces（`SM_Env_Summit` 1 面） | 1 | 山体网格 Smart UV 展开后残留 1 个零面积 UV 面，材质不使用 UV。 |

UV 说明：全部 567 个网格在收尾阶段做了重合顶点焊接（183 个网格有改动）+ Smart UV Project 展开并打包到 0–1。告警总数由收尾前的 335 条降到 52 条，UV 重叠/零面积 UV 告警只剩 1 条。

## 5. 视觉门禁（多角度）

均基于交付文件渲染，存于 `work/review_final/`：

- Workbench 审图（插件 `review_shots.py`）：6 组 × 4 模式（solid / random 配色 / wire 拓扑 / material 材质色）× 4 视角（前 / 右 / 后 / 四分之三）= 24 张联排图，`rev_<组>_<模式>.png`。结论：无脱离部件、无破面、无穿插外露；蓄能器线圈/冠/球/电弧、舱体门框铆钉与跨拱铜管、控制台面板各件连接正确。
- Cycles 特写：`close_sheet.png`（控制台、蓄能器放电、法拉第舱、四分之三全景、背面外墙与舷窗外观）。

## 6. 参考还原度

### 6.1 构图 / 结构（`silhouette_qa.py`，参考 vs 成图缩到 768×512）

| 指标 | 数值 | 门槛 | 结果 |
|---|---|---|---|
| silhouette IoU | 0.866 | ≥ 0.80 | 过 |
| 主体中心偏移 | 0.0 | ≤ 0.05 | 过 |
| 面积比 | 1.00 | 0.85–1.15 | 过 |
| 调色板相似度 | 0.877 | ≥ 0.70 | 过 |
| 饱和度比 / 亮度比 | 0.92 / 1.04 | 0.7–1.3 / 0.9–1.1 | 过 |
| SSIM（全分辨率灰度） | **0.33** | ≥ 0.55 | **未过** |
| edge IoU（Canny） | **0.34** | ≥ 0.45 | **未过** |

**blockout 门 PASS，final 门 FAIL**（卡在 SSIM 与 edge IoU 两项）。这两项逐像素比较细纹理：参考图是绘制的云层细节、岩石棱面和地面不规则板缝，从零程序化重建只能在构图、体块、配色层面对齐，无法逐像素重合，所以数值偏低；按 8×8 分块统计，构图对齐良好的庭院中心分块 SSIM 最高约 0.73，控制台数显/键盘所在分块最低约 0.07。

叠加图 `work/prev/final_blend50.png`（50% 混合）显示环墙、舷窗、门、壁灯、温度计、钟、控制台、蓄能器、法拉第舱、风速计、绝缘子、铜轨与参考重合；后墙压顶顶线在 19 个取样列上与参考相差 0–2 px（平均 1.1 px）。

### 6.2 调色（`regions.py`，成图 vs 参考，sRGB 0–255 亮度差）

整帧均值 91.6 vs 88.3。20 个取样区里 19 个在 ±14 以内，例如：地面中心 +3.7、门前地板 −6.4、内墙灰泥 +5.3、后压顶 +8.9、舱体 −8.5、木门 −1.2、舷窗 A −4.9 / B −14.0 / C +10.5、左侧岩角 −5.9、右侧岩角 +6.4、右下石堆 −6.6、左上天空 −7.1、顶部中央 +5.7、右上天空 −13.5、陶瓷座 +12.0。

例外：`console_body` 取样框（x 88–104, y 285–345）落在参考里控制台的**深褐色暗侧板**上（57,42,28），而本作该处是受光的奶白侧面（145,118,97），差 +77。原因见 6.3 第 1 条。

### 6.3 已知偏差（如实列出）

1. **控制台左侧板亮度**：image_1 里该侧面处于深阴影呈深褐色；image_2 里控制台通体奶白。题目指定控制台外观按 image_2，故保留奶白，未用改灯光或涂色去伪造 image_1 的暗面。
2. **像素级纹理不同**：云层形状、岩石棱面、地面板缝（本作为 2.3 × 1.9 m 规整错缝，参考为不规则大板）与参考不一致——即 6.1 中 SSIM / edge IoU 未过的直接原因。
3. **数显内容**：参考 image_1 显示橙色「12 s」，本作为暖白「00 s」（倒计时已结束的状态，外观按 image_2）。
4. **舷窗内远山**：为剪影式低面数尖峰，B 窗偏暗、C 窗偏亮（±10–14）；天空右上比参考暗 13.5；陶瓷座比参考偏亮偏白 12。
5. **细节位似而非形似**：键盘字体、壁灯/温度计/钟的纹样、石块分布为程序化近似，不是逐件照描。
6. 文字网格的 20 条「捏合边」告警（见第 4 节）。

## 7. 重建方法

```
# 生成 final.blend 并渲染（约 30 s 建场景 + 5–6 min CPU 渲染）
src/run_blender.sh src/build.py --engine CYCLES --samples 256 --res 2304 1536 \
    --out output/final.blend --render output/renders/final.png
# QA 门禁
src/run_on.sh output/final.blend src/tools/qa_run.py --out work/qa_final.json
# 重开核验 / 审图 / 对比
src/run_on.sh output/final.blend src/tools/verify_final.py work/final_info.json
src/run_on.sh output/final.blend src/tools/review_sheets.py work/review_final
python src/tools/regions.py output/renders/final.png
```

源码：`src/build.py`（入口）、`src/sws/layout.py`（全部尺寸/位置的唯一来源）、`architecture.py` / `console.py` / `accumulator.py` / `cabin.py` / `props.py` / `environment.py` / `materials.py` / `skytex.py` / `lighting.py` / `cameras.py` / `render.py` / `common.py`，工具在 `src/tools/`。构建是确定性的（固定随机种子），同一份代码重建结果一致。

## 8. 约束遵守

- 参考目录 `白膜接单\2026-12-4\7713887848924434212` 只读，未删除、未覆盖其中任何文件；`ref/image_1.jpg`、`ref/image_2.jpg` 是读入项目的工作副本。
- 未复制目录内已有 `.blend` 工程；所有几何、材质、天空贴图均由本项目代码生成。
