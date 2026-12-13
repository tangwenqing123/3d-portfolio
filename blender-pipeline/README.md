# blender-pipeline

白膜接单 / Blender 3D 产线的编排层。当前完成 **P1：人评流水线**，即在 `Desktop\白膜接单` 素材上做只读盘点、角色推断、重渲计划、机检、截图路径审计与归档计划。

> 设计原则：**素材只读，不覆盖原件；表单不碰，结论由人定稿。**

## 一、当前能做什么

| 命令 | 作用 | 是否写盘 |
|---|---|---|
| `python -m bpipeline scan` | 扫描所有题目，归一化为 6 种状态 | 写 `state/inventory.json` |
| `python -m bpipeline status` | 生成人可读状态报告 | 写 `report/status.md` + `.json` |
| `python -m bpipeline ingest <题号> --token-dir <token>` | 从 Xpert `task-assets` 取三份 `.blend`，按体积命名 `Z_<KB>k.blend`，记 sha | 写题目录与 `_pipe/ingest.json` |
| `python -m bpipeline role <题号>` | 从 `scene_*.json` 推断 SOTA，并建议 B1；**必须人工确认** | 只读 |
| `python -m bpipeline role <题号> --confirm Z_747k.blend` | 人工确认 B1，写 `_pipe/role.json` | 写题目录 |
| `python -m bpipeline render <题号>` | 打印 B1 全机位重渲命令 | 只读；加 `--run` 才渲染 |
| `python -m bpipeline check <题号>` | 调 `check_submit.py` 机检 + 审计七维正文里的截图绝对路径 | 只读 |
| `python -m bpipeline paths <题号>` | 只审计截图路径是否存在 | 只读 |
| `python -m bpipeline archive <题号>` | 生成归档计划（人评留档/<日期>/<题号>） | 只读；加 `--run` 才复制 |

### 状态字典

| 状态 | 含义 |
|---|---|
| `complete` | `七维正文.md`、`本题事实表.json`、`提交回执.md` 三件齐全 |
| `review_partial` | 三件缺一，需要补 |
| `in_progress` | 已有 `.blend` / `scene_*.json` / `shots`，尚未成稿 |
| `materials` | 只有 Prompt + 页面截图，待领取/开工 |
| `prompt_only` | 只有 Prompt 文本，截图缺失 |
| `empty` | 目录存在但没有可用材料 |

## 二、真实素材盘点结果（2026-12-05 只读扫描）

| 状态 | 数量 |
|---|---|
| complete | 4 |
| review_partial | 1 |
| materials | 34 |
| prompt_only | 1 |
| 合计 | 40 |

- 已完成 4 题：`7713887986097639222`（临水现代展馆）、`7713888543471537970`、`7713888657447456522`（扬州大学立体地图）、`7713887831764553535`（地下拳馆擂台）。
- `7713887848924434212` 是 **review_partial**：有 `七维正文.md` 与 `提交回执.md`，缺 `本题事实表.json` 和 `本题.txt`，不能算完整交付。
- 34 套 `materials` = 17 个未领取单题 + 13 个集合题 + 4 个 12-4 材料目录。
- 4 道已完成题的 `check_submit.py` 均为 **0 处待改**，七维正文里的截图路径 **0 条缺失**（2026-12-05 实测）。

## 三、生成段：素材 → 场景 → 渲染 → 质检（端到端）

这条链路不是"给 B1 换皮"，而是从参考图和 Prompt 重新搭一个场景，再渲染、再质检：

```bash
python -m bpipeline gen prepare 7713887747685846825   # 裁出参考图
python -m bpipeline gen build   7713887747685846825   # scene_spec → final.blend + solution.py
python -m bpipeline gen render  7713887747685846825   # EEVEE 渲染 Camera_Hero
python -m bpipeline gen qa      7713887747685846825   # 几何/构图/图像 + 报告
python -m bpipeline gen run     7713887747685846825   # 上面四步一次跑完
```

输出在 `generated/<题号>/`：

| 文件 | 内容 |
|---|---|
| `refs/ref_01.png` | 从 Xpert 截图自动裁出的原题参考图 |
| `scene_spec.json` | 结构化场景规格（材质/实体/灯光/相机/渲染） |
| `solution.py` | 可独立运行的 Blender 脚本（内联 spec） |
| `output/final.blend` | 生成的工程 |
| `renders/final_Camera_Hero.png` | 最终渲染 |
| `qa_dump.json` | 对象包围盒/材质/标签/相机投影 |
| `qa.json` / `qa.md` | 自动质检结果 |
| `compare.png` | 参考图与生成图并排对照 |

### 已跑通的样题

`7713887747685846825`（废墟图书馆立体场景，1 张参考图）：

| 项 | 结果 |
|---|---|
| 工程规模 | 988 objects / 952 MESH / 5 CURVE / 10 LIGHT / 32 materials |
| 必需特征 | 14/14 齐全（尖拱彩窗、彩窗玻璃、书柜、书、藤蔓、尖刺、花、焦散、石墙、石地面、倒木、地球仪、木箱、苔藓） |
| 几何 | 悬空 0、下陷 0、无材质 0 |
| 构图 | Camera_Hero 主体全入画，覆盖率 0.233 |
| 图像相似 | 0.7804（直方图 0.7473 / 亮度 0.8615 / 对比度 0.8581 / 边缘 0.7945） |
| 自动总分 | **87.2 / 100（pass）** |

`output/final.blend` 与 `solution.py` 均在本机 Blender 5.0.0 实际构建通过；`solution.py` 单独拷到临时目录运行，能生成 `output/final.blend`，不依赖 bpipeline 工程。

> 质量定位：这是低模 blockout 级生成，与参考的真实细节仍有明显差距；自动分只用于筛掉硬缺陷，最终审美仍需人工。

## 四、目录结构

```
blender-pipeline/
├─ bpipeline/
│  ├─ __main__.py    # CLI：scan/status/ingest/role/render/check/archive/paths
│  ├─ discover.py    # 只读盘点与状态分类
│  ├─ roles.py       # SOTA/B1 推断（B1 只给建议）
│  ├─ render.py      # 渲染计划（默认不执行）
│  ├─ commands.py    # 命令构造与截图路径审计
│  ├─ archive.py     # 归档计划
│  ├─ ingest.py      # 工程副本入库
│  ├─ report.py      # 状态报告
│  ├─ config.py      # 默认路径
│  └─ gen/           # 生成段
│     ├─ prepare.py  # 裁参考图
│     ├─ spec.py     # scene_spec 校验
│     ├─ templates.py# 场景模板
│     ├─ blender_build.py / blender_qa_dump.py
│     ├─ pipeline.py # prepare→build→render→qa
│     └─ qa.py       # 图像指标/评分/对照图
├─ tests/            # 28 个 unittest 用例
├─ state/            # inventory.json（生成）
└─ report/           # status.md / status.json（生成）
```

## 五、开发与验证

```bash
cd C:\Users\25714\Desktop\3D项目\blender-pipeline
python -m unittest discover -s tests -v     # 28 tests, all pass
python -m bpipeline scan
python -m bpipeline status
```

TDD 记录：每批功能先写用例并确认 RED（模块缺失/断言失败），再实现；当前 28 个用例全绿。随后在真实素材上做了只读验证（扫描、角色、机检、路径审计、渲染计划、归档计划），并跑了生成段端到端样题。

## 六、边界

- 不自动写七维结论、不填 Xpert 表单、不点暂存/提交；平台自检要求本人独立完成人工检查与结论撰写。
- `render` 默认只打印命令，避免误触发长时间渲染；加 `--run` 才执行。
- `archive` 默认只出计划；加 `--run` 才复制，且不覆盖原件。
- 素材目录中的 `.blend` 来自 Xpert 任务，跨项目复用/外发前需确认平台授权。
- 生成段的质量档是低模 blockout；新题仍需先由 Agent/人根据参考图写 `scene_spec.json`，模板只是加速，不是"任意参考图一键出 SOTA"。
- 自动质检是启发式：特征/落地/覆盖/图像直方图，能筛硬缺陷，不能替代人眼审美判断。

## 七、后续

- **P2 组件库**：从现有 15 个工程抽取可复用对象/材质/灯组/机位，扩充 `scene_spec` 模板。
- **P3 生成产线扩展**：当前只跑通 `ruined_library` 一个模板；下一步可按题目类别增加 `boxing_ring`、`gallery`、`campus_map` 等模板，并把 QA 的构图/材质检查接得更细。
