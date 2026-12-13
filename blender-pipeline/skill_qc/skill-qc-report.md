# 技能质检报告 — reference-diorama-reconstruction

- 质检日期：2026-12-05
- 技能路径：`C:\Users\25714\.zcode\skills\reference-diorama-reconstruction`
- 结论：**可用**。结构校验通过，脚本在真实参考图上跑通，3/3 行为测试通过；发现 6 个问题并已修复。
- 定位：单张 hero 参考图 → 3D 小景复刻的方法论与 QA 纪律；不覆盖雕刻/UV/绑定/人评写作。

## 一、结构

| 项 | 结果 |
|---|---|
| `SKILL.md` | 179 行，frontmatter `name`/`description` 合法 |
| 触发词 | 复刻、还原、对标、白膜、不像、方块、Blender 等 |
| references | 4 个（参考分析、技术配方、QA 门、题目 rubric） |
| scripts | 2 个（analyze_reference.py、silhouette_qa.py），均 `py_compile` 通过 |
| 目录位置 | 用户级 `.zcode/skills`，已被 ZCode 发现 |

## 二、静态校验

```text
quick_validate.py -> Skill is valid!
py_compile analyze_reference.py / silhouette_qa.py -> ok
references 链接 -> 全部存在
```

## 三、脚本实测

### 1. 参考图分析

`analyze_reference.py` 在真实参考图上：

| 指标 | 值 |
|---|---|
| 尺寸 / 比例 | 921×541 / 1.7024（landscape） |
| 平均亮度 | 0.311 |
| 平均饱和度 | 0.283 |
| 高饱和像素占比 | 0.2395 |
| 暗部占比 | 0.2027 |
| 边缘密度 | 0.1316 |
| 主色 | `#2d2827`（54%）、`#534632`、`#796648`、`#daba78`、`#a88c5f`、`#e8ddba` |
| 九宫格裁图 | 9 张，正常输出 |

### 2. 参考 vs 当前生成图

`silhouette_qa.py`：

| 指标 | 值 | 判决 |
|---|---|---|
| SSIM | 0.4417 | 最终门 ≥0.55 → 不过 |
| 边缘 IoU | 0.2746 | 最终门 ≥0.45 → 不过 |
| 调色板相似度 | 0.7449 | 过 |
| 轮廓 IoU | 0.6529 | blockout 门 ≥0.65 → 过 |
| 主体中心偏移 | 0.0016 | 过 |
| 主体占比比 | 0.8669 | 过（0.85–1.15） |
| 高饱和比 | 0.3063 | 最终门 0.7–1.3 → 不过 |
| 平均亮度比 | 0.7774 | 最终门 0.9–1.1 → 不过 |

**结论：blockout 门 PASS，最终门 FAIL。** 这正是我们之前判断的“构图大致对、结构/饱和/明暗差距大”；技能没有误判为通过。

### 3. 门逻辑自检

| 用例 | 结果 |
|---|---|
| 合成图与自身比较 | blockout PASS / final PASS（SSIM=1、IoU=1、palette=1） |
| 合成图整体平移 60px | blockout FAIL / final FAIL（center_offset=0.0938） |
| 两个不连通主体 | mask 保留两个组件，bbox 覆盖两者 |

## 四、行为测试（3 个真实 prompt）

| # | Prompt 类型 | 结果 | 观察 |
|---|---|---|---|
| 1 | “给我 S0/S1 拆解和验收门，不要开始建模” | **通过** | 输出六层参考 brief、3 个 hero、S1 三门；明确“不开 Blender、不建细节” |
| 2 | “上一版像一堆方块，按参考图方法分析并给整改顺序” | **通过** | 按 S1 相机→S2 形体→S3 细节→S4/S5 表面分层诊断；列反模式；拒绝在原场景打补丁 |
| 3 | “把长 Prompt 拆成 hero/supporting/background、时间预算、QA 表” | **通过** | 识别窗组/藤蔓/书柜为 hero，给出 60/30/10 和分阶段门；没有复述 Prompt |

**一致性问题：** 前两次测试读到旧文档里的 `--bg-threshold 0.15`，与脚本新默认值 0.22 不一致。已修正文档并让两个 agent 重跑确认；修正后均使用 0.22。

## 五、发现并修复的问题

| # | 问题 | 修复 |
|---|---|---|
| 1 | `silhouette_qa.py` 中 `float(max(a,b), 4)` 抛 TypeError | 改为 `round(float(max(a,b)), 4)` |
| 2 | 参考图白边/水印导致 mask 覆盖全图 | 默认忽略 5% 边框 + mask 覆盖 >85% 时警告 |
| 3 | 默认阈值 0.15 会把暗背景/暗书柜混在一起 | 默认改为 0.22，文档同步 |
| 4 | 只保留最大连通域会丢掉分离的 hero | 改为保留所有面积 >0.5% 的连通域 |
| 5 | 主色 k-means 出现 0 share 空簇 | 过滤空簇 |
| 6 | 文档写“Pointiness/AO”未区分引擎 | 注明 Cycles 用 Pointiness，EEVEE 用 AO/曲率/手绘遮罩 |

## 六、剩余限制

- 参考图若带白边/水印，mask 仍可能不稳；需要调 `--bg-threshold` / `--border-margin` 或手绘 mask。
- 阈值是风格相关起点；低模/写实要各自校准，不能靠调低阈值通过。
- 技能是方法论与 QA 纪律，不是自动生成器；仍需要 Blender 执行和人工审美判断。
- 不覆盖雕刻、UV、烘焙、绑定、动画；这些走 `blender-studio-director`。
- 不用于平台七维人评正文；那走 `blender-human-eval`。

## 七、证据文件

- 技能：[SKILL.md](C:/Users/25714/.zcode/skills/reference-diorama-reconstruction/SKILL.md)
- 参考分析：[analysis.json](analysis.json)
- 真实 QA：[qa.json](qa.json)
- 叠图：[overlay.png](overlay.png)
- 合成自检：[synthetic_qa.json](synthetic_qa.json)、[synthetic_shift_qa.json](synthetic_shift_qa.json)
- 汇总：[summary.json](summary.json)
