# v3 — blender-studio 专业化重做报告

## 目标
在 v2 基础上，按 `blender-studio-director` 的专业化角度重做：Production Brief → 场景卫生 → 材质/贴图 → 灯光/渲染 → asset QA。目标仍是单张 hero 渲染，不是游戏资产导出。

- Production Brief：[production_brief.md](production_brief.md)
- 最终工程：[v3_final3.blend](v3_final3.blend)
- 最终渲染：[v3_final_Camera_Hero.png](renders/v3_final_Camera_Hero.png)
- 对比：[compare_reference_v2_v3.png](compare_reference_v2_v3.png)

## 1. Production Brief（WHAT）
读了 `stylized-style`、`painterly-style`/`hand-painted`、`dark-gritty-mood`；写明：
- reference match + render-only；Blender 5.0.0；
- 预算：≤1.5M tris、≤3,000 objects、8–12 共享材质、程序化 PBR；
- 命名/集合/单位/QA 门；
- 不建背面/内部；不做 LOD/ORM/引擎导出。

## 2. 场景卫生与集合
- 建立 `COL_Geo_Hero`（1747）、`COL_Geo_Supporting`（1153）、`COL_Lights`（10）、`COL_Cameras`（2）、`COL_Ref`。
- 单位 Metric / 1.0；1 unit = 1 m。
- 修正 z-fighting：书架 plinth/cornice/pilaster/side 微调；最终删除 plinth（装饰件，避免新的 coplanar 面）。
- 结果：书架结构 QA **0 errors / 13 warnings**（warnings 为 render-only 可接受的未应用缩放）。

## 3. Asset QA（blender-asset-qa）
用 `qa_check.py --profile render`：

| 组 | 结果 | 说明 |
|---|---|---|
| 书架结构 | **pass**（0 errors） | 初始 12 对 z-fighting → 0；plinth 删除 |
| 木箱 | **pass**（0 errors） | 4 warnings（scale） |
| 窗框（当前子集） | **fail**（5 errors） | sill↔pillar、两侧 arch 顶、pillar↔arch 仍有 coplanar 重叠；下一轮修 |

多角度接触表：[review_solid.png](review_solid.png)（front / right / three_quarter）。它直接暴露了剩余问题：**hero 形体仍偏方盒**，这不是 QA 能修的，是建模方式问题。

## 4. Smart Material（blender-texturing）
- 用 `smart_material.py` 给 18 个木构件、440 个石构件加 wear/grime/dust/roughness breakup。
- **发现**：木构件是低模盒，`low vertex density` 警告成立；wear 在整面铺开，书架被涂成“烧焦木条”，不可接受。
- 处理：**移除木构件的 smart material**，保留石块的低强度 wear/grime；最终书架恢复原木色，石块有轻微脏迹。
- 结论：专业材质工具需要 **mid-poly 密度/曲率贴图**；低模直接套会过火。这正是插件 `note` 提醒的内容。

## 5. AgX vs Standard（rendering/lookdev）
- 先按插件默认走 AgX + exposure 0.6 + Punchy：
  - 指标：saturation 0.425、brightness 0.693、silhouette 0.498、blockout **FAIL**（太暗、玻璃发灰）。
- 判定：**AgX 不适合这张高饱和风格化参考**；改用 **Standard + exposure 0**。
  - 最终：saturation 0.654、brightness 0.892、blockout **PASS**。
- 这不是“AgX 不好”，是“参考是 stylized/painterly，颜色优先”。

## 6. Compositor 5.0 API
- 插件 `blender-rendering` 指出 5.0 正确写法是 `scene.compositing_node_group`，不是 `scene.node_tree` + `Composite`。
- 已改成 5.0 API：Render Layers → Glare → Group Output；Glare 生效。
- 这解释了 v2 里“设了 Glare 但没效果”的原因。

## 7. 最终 QA（v2 vs v3）

| 指标 | V2 | V3（专业化） | 最终门 | 结果 |
|---|---|---|---|---|
| SSIM | 0.4203 | 0.4198 | ≥0.55 | 不过 |
| 边缘 IoU | 0.3282 | 0.3298 | ≥0.45 | 不过 |
| 调色板 | 0.7083 | 0.7070 | ≥0.70 | 过 |
| 轮廓 IoU | 0.7437 | 0.7382 | ≥0.80 | 不过 |
| 高饱和比 | 0.6532 | 0.6537 | 0.7–1.3 | 略低 |
| 平均亮度比 | 0.8804 | 0.8918 | 0.9–1.1 | 略低 |
| Blockout 门 | PASS | **PASS** | — | 过 |
| 最终门 | FAIL | **FAIL** | — | 未过 |

**结论：专业化角度修的是工程/QA，不是画面细节。** 图像指标几乎不变，因为瓶颈在“primitive 建模 + 无贴图/雕刻”，不在 z-fighting/材质层。

## 8. 插件给的下一条正确路径

按 `blender-studio` 的 routing，v3 之后不该继续堆 spec，而应：

1. `blender-hardsurface-modeling`：bmesh 不规则岩块、倒角、Weighted Normal、Boolean 窗洞；把“方盒”换掉。
2. `blender-sculpting`：岩石/木雕细节高模；hero 资产高→低烘焙。
3. `blender-texturing` + `blender-pbr-materials`：mid-poly 上做 curvature wear/grime；低模先加密度或烘曲率图。
4. `blender-lighting-lookdev`：窗洞 portal/light linking、物理光单位、AgX/Standard 按风格二选一。
5. `blender-rendering`：`render_batch.py --preset final`；Compositor 5.0 + Glare。
6. `blender-asset-qa`：书架/木箱已 pass；窗框 5 errors 下一轮修。

## 9. 结论

- 插件确实有专业化价值：**Production Brief、QA 门、z-fighting/scale 检查、smart material、5.0 Compositor、review_shots** 都是我们缺的。
- 但它的专业工具对 **mid-poly** 才有效；我们 v3 仍是低模 primitive，所以“专业后处理”只能修正确性，不能把方块变成参考图。
- 下一版要提升画面，必须进 `blender-hardsurface-modeling` / `blender-sculpting` / `blender-texturing`，而不是继续在 spec 里加参数。

## 文件

| 文件 | 说明 |
|---|---|
| [production_brief.md](production_brief.md) | 专业化 brief |
| [v3_final3.blend](v3_final3.blend) | 最终工程（集合/QA 后） |
| [v3_final_Camera_Hero.png](renders/v3_final_Camera_Hero.png) | 最终渲染 |
| [compare_reference_v2_v3.png](compare_reference_v2_v3.png) | 参考 vs V2 vs V3 |
| [qa.json](qa.json) | silhouette QA 指标/门 |
| [overlay.png](overlay.png) | 参考/生成/混合/边缘叠图 |
| [qa_check_shelf.json](qa_check_shelf.json) | 书架 QA pass 证据 |
| [review_solid.png](review_solid.png) | 多角度 solid 接触表 |
