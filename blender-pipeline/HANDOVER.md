# HANDOVER — 2026-12-05

## 一、今天做完了什么

### 1. 白膜接单 P1：人评流水线（可运行）
位置：`blender-pipeline/`

- `scan` / `status`：40 道题只读盘点；状态 `complete 4`、`review_partial 1`、`materials 34`、`prompt_only 1`。
- `ingest` / `role` / `render` / `check` / `archive` / `paths`：取件、角色推断、重渲计划、机检、截图路径审计、归档计划。
- 真实素材验证：4 道完整题 `check_submit.py` 0 处待改；截图路径 0 条缺失。
- 单测 28/28 通过。
- 报告：`report/status.md`、`state/inventory.json`。

### 2. 生成段 P2/P3：参考图 → 场景 → 渲染 → QA
位置：`blender-pipeline/bpipeline/gen/`、`generated/`

- `gen prepare/build/render/qa/run` 全链路。
- 样题 `7713887747685846825`（废墟图书馆）：v1 低模 + v2 技能版；`qa.md`/`compare.png`/`solution.py` 已落盘。
- v2 指标：blockout PASS，最终门 FAIL（SSIM 0.4203 / 边缘 0.3298 / 轮廓 0.7382 / 饱和 0.6537 / 亮度 0.8918）。

### 3. 新技能：reference-diorama-reconstruction
位置：`C:\Users\25714\.zcode\skills\reference-diorama-reconstruction`

- `SKILL.md`（179 行）+ 4 个 references + 2 个脚本。
- 七阶段 S0–S6、每阶段硬门、反模式、Prompt 当评分表读。
- 质检：`quick_validate.py` 通过；真实参考图/合成图脚本测试通过；3 个行为 prompt 全过。
- 质检报告：`blender-pipeline/skill_qc/skill-qc-report.md`。

### 4. blender-studio 专业化重做 v3
位置：`blender-pipeline/generated/v3_studio/`

- Production Brief、集合/单位、z-fighting 修复、smart material 试验、AgX vs Standard、5.0 Compositor、asset QA、review_shots。
- 书架 QA：12 对 z-fighting → **0 errors / 13 warnings（pass）**；木箱 pass；窗框仍有 **5 errors**。
- smart material：木件低模过火，已移除；石件保留低强度脏迹。
- AgX：blockout FAIL（太暗/发灰），改用 Standard。
- 最终指标：blockout PASS，最终门 FAIL；与 v2 画面几乎一样。
- 报告：`generated/v3_studio/REPORT.md`；对比：`compare_reference_v2_v3.png`。

## 二、关键结论

1. **技能层是分工，不是合并**：`reference-diorama-reconstruction` 做 S0/S1/S6 参考匹配；`blender-studio-director` 做 S2–S5 生产；`blender-pipeline` 做机械编排；`blender-human-eval` 做人评。
2. **v3 的瓶颈不是 QA**：书架/木箱 QA 已过，画面仍像低模，因为几何是 primitive、没有雕刻/贴图。
3. **blender-studio 的工具有版本/密度前提**：它面向 5.2/5.3、mid-poly；我们的平台题是 Blender 5.0、低模。套用前先测兼容性。
4. **AgX 不是万能**：风格化高饱和参考下，AgX 会发灰；用指标判断，不要凭“专业默认”。
5. **5.0 Compositor 必须用 `scene.compositing_node_group`**；`scene.node_tree` 在 5.0 已废弃，v2 的 Glare 没生效就是这个原因。
6. **v2/v3 的 `solution.py` 独立构建慢**（2912 objects，`bpy.ops` 逐对象创建）；下一步应改数据 API/实例化。

## 三、未完成 / 下一步

按优先级：

1. **窗框 QA**：修 5 个 z-fighting（sill↔pillar、arch 顶、pillar↔arch）；再跑 `qa_check.py --profile render`。
2. **Hero 形体升级**：按 `blender-studio` routing 走 `blender-hardsurface-modeling`（bmesh/bevel/Weighted Normal/Boolean 窗洞）与 `blender-sculpting`；这是画面质变的关键。
3. **材质升级**：mid-poly 上加 `smart_material` curvature wear/grime；低模先加密度或烘曲率图，不要直接套。
4. **渲染**：用 `render_batch.py --preset final` + 5.0 Compositor；灯光按 `blender-lighting-lookdev` 的物理单位/portal/light linking 调。
5. **性能**：builder 改数据 API/实例化，目标是 `solution.py` 独立构建 <2 分钟。
6. **目标决策**：平台题 Blender 5.0 + 轻量管线；个人项目可另装 5.3 用 blender-studio 全套（二选一，不要混）。

## 四、常用命令

```bash
cd C:\Users\25714\Desktop\3D项目\blender-pipeline

# P1 盘点/状态
python -m bpipeline scan
python -m bpipeline status
python -m bpipeline check 7713887831764553535
python -m bpipeline role 7713887831764553535
python -m bpipeline archive 7713887831764553535        # 默认 dry-run
python -m unittest discover -s tests

# 生成段 v2
python -m bpipeline gen run 7713887747685846825

# 参考图/渲染 QA（技能脚本）
python "C:/Users/25714/.zcode/skills/reference-diorama-reconstruction/scripts/analyze_reference.py" --ref ref.png --out analysis.json --crops crops/
python "C:/Users/25714/.zcode/skills/reference-diorama-reconstruction/scripts/silhouette_qa.py" --ref ref.png --render render.png --out qa.json --overlay overlay.png --bg-threshold 0.22

# blender-studio 脚本（先测 5.0 兼容）
export BLENDER_EXE="D:/04_工具/Blender/5.0.0/blender.exe"
python <blender-studio>/skills/pipeline/blender-core/scripts/run_in_blender.py --blend f.blend <script.py> -- ...
```

## 五、坑与注意事项

- **不要写 `白膜接单` 源目录**：只读；输出落 `blender-pipeline/generated/`。
- **不要盲跑 5.2/5.3 脚本**：先 `run_in_blender.py` 小样本测；失败就回 5.0 等价实现。
- **不要对低模直接套 smart_material**：会整面铺开；需 mid-poly 或曲率贴图。
- **不要把 feature 齐全/总分 87 当“像”**：以 silhouette/SSIM/边缘 + 三张裁图为准。
- **借用 blender-studio 脚本/文档**：保留 `COPYRIGHT.md`/MIT 授权。
- **v3 仍不是最终版**：blockout PASS、final FAIL；不要对外称“通过最终门”。

## 六、交接清单

- [x] 代码/技能/报告已落盘
- [x] 真实素材只读验证
- [x] 28 单测通过
- [x] v3 QA 证据（书架 pass、窗框 fail、review_shots）
- [ ] 窗框 5 errors 未修
- [ ] Hero 硬表面/雕刻/贴图未做
- [ ] v3 独立 `solution.py` 未生成/未验证
- [ ] 平台 5.0 vs 个人 5.3 的目标决策未定

## 七、关键文件索引

| 文件 | 路径 |
|---|---|
| 技能 | `C:\Users\25714\.zcode\skills\reference-diorama-reconstruction\SKILL.md` |
| 技能质检 | `blender-pipeline/skill_qc/skill-qc-report.md` |
| P1 状态 | `blender-pipeline/report/status.md` |
| v2 报告 | `blender-pipeline/generated/v2_skill/REPORT.md` |
| v3 报告 | `blender-pipeline/generated/v3_studio/REPORT.md` |
| v3 对比 | `blender-pipeline/generated/v3_studio/compare_reference_v2_v3.png` |
| v3 工程 | `blender-pipeline/generated/v3_studio/v3_final3.blend` |
| v3 渲染 | `blender-pipeline/generated/v3_studio/renders/v3_final_Camera_Hero.png` |
| 书架 QA | `blender-pipeline/generated/v3_studio/qa_check_shelf.json` |
| 多角度 review | `blender-pipeline/generated/v3_studio/review_solid.png` |
