# Three.js & Blender 全流程资源中心（resource-hub）

> 源自 `Three.js & Blender.html` 资源中心页面的系统化落地：**结构化数据集 + 真实抓取的技能语料 + 中文实战教程 + 数据驱动的离线前台**。
> 与本作品集其他项目（parts-showcase / city-roam / model-classifier）同一惯例：本地服务器打开，离线可用，0 控制台报错。

## 快速开始

```bash
cd resource-hub/web
python -m http.server 8792
# 浏览器打开 http://localhost:8792/
```

必须走本地服务器：ES 模块与 `fetch` 在 `file://` 下被 CORS 拦截（见教程 05）。

## 目录结构

```
resource-hub/
├── data/                      # ★ 数据集（人工整理的源数据，schema 校验由构建器执行）
│   ├── resources.json         #   42 条资源目录 / 6 分类（官方文档·技能包·工具·学习·社区·工作流参考）
│   ├── skills.json            #   4 个 AI 技能包条目（页面原文 14 个技能 + 包级元数据）
│   ├── workflow.json          #   六步工作流（要点/代码/资源/教程链接；已修正原页面代码错误；step-6 电影全流程）
│   ├── matrix.json            #   调度矩阵：23+3 条任务→技能→工作流→语料映射（配合已装技能）
│   └── stats.json             #   构建统计（build_dataset.py 产出）
├── content/workflow/          # ★ 中文实战教程 5 篇（结合 city-roam / parts-showcase 管线经验）
│   ├── 01-blender-modeling.md     # 建模预算/UV/坐标系/命名
│   ├── 02-pbr-materials.md        # Principled BSDF ↔ MeshStandardMaterial 映射表 + 烘焙
│   ├── 03-export-optimize.md      # GLB/Draco/LOD/贴图压缩 + 导出面板逐项
│   ├── 04-threejs-scene.md        # importmap/加载/拾取/性能四板斧
│   ├── 05-deploy-monitor.md       # 监控指标/降级阶梯/部署清单
│   └── 06-film-production.md      # 电影制作全流程（分镜→绑定→渲染→合成→剪辑）
├── external/                  # ★ 真实语料（fetch_external.py 抓取，勿手改）
│   ├── manifest.json          #   溯源清单（URL/大小/sha256/时间/状态）
│   ├── threejs/llms-full.txt  #   Three.js 官方 LLM 参考（372KB，r186）
│   └── repos/                 #   三个技能包仓库解包（33 个 SKILL.md，398KB）
├── skills/                    # ★ 可安装技能
│   ├── hub-resource-lookup/   #   自写技能：教 AI 代理检索本资源中心
│   └── install_skills.py      #   安装器（默认 dry-run，--install 写入 ~/.agents/skills）
├── scripts/
│   ├── fetch_external.py      # 双轨抓取（--check 只探测；失败记录进 manifest，不阻塞构建）
│   └── build_dataset.py       # 校验 + 语料提炼 + 合并 → web/data.json + 教程副本 + 统计
└── web/                       # 前台（纯静态，无构建步骤）
    ├── index.html             # importmap + 骨架
    ├── app.js                 # 数据驱动渲染 / 搜索 / 迷你 md 渲染器 / three.js hero
    ├── styles.css
    ├── data.json              # 构建产物（前台单文件数据包）
    ├── content/workflow/*.md  # 构建产物（教程副本，供弹窗 fetch）
    └── libs/three/            # Three.js r186 本地化副本（同 parts-showcase）
```

## 常用命令

```bash
python -I scripts/fetch_external.py      # 重新抓取外部语料（断网时走回退，不阻塞）
python -I scripts/fetch_external.py --check  # 只探测外链可达性
python -I scripts/build_dataset.py       # 校验数据集并重建 web/data.json（改动 data/ 后必跑）
python -I skills/install_skills.py       # 预览可安装技能（19 个）
python -I skills/install_skills.py --install  # 实际安装到 ~/.agents/skills/
```

## 数据集口径（stats.json）

| 指标 | 值 |
|---|---|
| 资源条目 | 42 条 / 6 分类 |
| 技能包 | 4 包（页面条目 14，真实技能 **33** 个 / 398KB） |
| 工作流 | 6 步 + 教程 6 篇（含电影全流程扩展） |
| 调度矩阵 | 26 条任务映射（技能引用全部可解析） |
| 外部语料 | 4/4 源成功，共 550KB（源文件 zip+llms；AUDIT 的 1,003KB 含解包后 SKILL.md） |

## 验收记录（2026-11-30）

- 渲染断言：官方文档 12 卡 / 技能包 4 卡（3 个真实目录 13+4+16 行）/ 工作流 6 步 / 工具 6 / 学习 5 / 社区 8 / 参考速查 7 行，全部由 `web/data.json` 驱动渲染 ✅
- 交互断言：搜索"draco"分区命中计数正确、清空恢复 0 dim；目录展开 13 行；教程弹窗 md 渲染（标题/表格/引用/加粗）✅
- 网络断言：服务日志 0 个 404（favicon 已内联）；前台所有依赖本地化，断网可开 ✅
- 截图：`screenshot-hero.png`（three.js 线框背景）、`screenshot-skills.png`（目录展开）

## 已修正的原页面问题

1. 工作流第 4 步 GLTFLoader 示例存在语法错误（进度回调行残缺）——`workflow.json` 内为修正版并注明。
2. `threejsfundamentals.org` 等旧链接已并入官方手册——条目描述中注明跳转行为。
3. 页面声称 threejs-skills 有"10 个技能"，实际仓库含 13 个；blender-skills 页面仅引用 1 个，实际含 16 个——数据集以真实抓取为准并保留页面原文标注。

## 与 AI 编程助手配合（已安装，2026-11-30）

- **35 个技能已安装至 `~/.agents/skills/`**（33 真实技能 + `hub-resource-lookup` 检索技能 + `web3d-content-pipeline` 调度技能）。
- **调度矩阵** `data/matrix.json`（23 条映射）：需求关键词 → 技能 → 工作流步骤 → 语料落点。
- **用法**：直接说需求（如"把这个模型降面导出网页查看器"），`web3d-content-pipeline` 会自动触发：查矩阵 → 检索数据库/llms-full.txt → 定预算选型 → 调用对应技能 → 按教程检查清单验收。
- 手动触发：`/web3d-content-pipeline`（全流程）或 `/threejs-product-lowpoly` 等单技能。
- 33 个技能包正文安装后可直接触发：降面 `$threejs-product-lowpoly`、烘焙 `$threejs-product-basecolor`、一键 GLB 查看器 `threejs-export` 等。
