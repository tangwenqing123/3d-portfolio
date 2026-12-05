# Blender Studio (`blender-studio`)

一个合并版 Blender 技能插件：把 **美术方向（What）** 与 **生产工序（How）** 拆成两层，由唯一总入口 `blender-studio-director` 仲裁，并以 `blender-asset-qa` 作为不可跳过的交付门禁。

- **version**: 1.0.0
- **license**: MIT（上游双 MIT，见文末）
- **total skills**: 111 = 1 总入口 + 82 style + 28 pipeline
- **执行端**: 需另装官方 Blender 插件 / Blender MCP（见下方“执行端”）

## 这是什么

| 层 | 来源 | 数量 | 职责 |
|---|---|---|---|
| `skills/blender-studio-director/` | 本项目新写 | 1 | 唯一入口；先产出 Production Brief，再按 pipeline 执行；硬标准仲裁；交付门禁 |
| `skills/style/` | [arjun988/blender-skills](https://github.com/arjun988/blender-skills)（MIT） | 82 | 画风、恐怖、题材世界、氛围、玩法类型、岗位技能，以及少量非重叠的通用工艺参考 |
| `skills/pipeline/` | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills)（MIT） | 28 | Blender 5.2/5.3 生产工序：建模、UV、贴图、烘焙、绑定、动画、服装、毛发、环境、优化、导出、渲染、QA |

`skills/style/references/` 保留 arjun988 的共享参考：面数预算、命名规范、资产管线、参考图匹配、验证清单等。

## 目录结构

```text
blender-studio/
├── .claude-plugin/
│   ├── plugin.json            # 插件清单 name/version/skills
│   └── marketplace.json       # 自带本地市场清单（可直接添加本目录为市场）
├── .zcode-plugin/
│   └── plugin.json            # ZCode 原生清单位置（与上者一致）
├── LICENSE-arjun988           # 上游 MIT 原文
├── LICENSE-EL4CTEO            # 上游 MIT 原文
├── README.md
└── skills/
    ├── blender-studio-director/
    │   └── SKILL.md           # 两段式总入口 + 硬标准 + 仲裁 + QA 门禁
    ├── style/                 # 82 个技能 + references/ + 每技能 COPYRIGHT.md
    └── pipeline/              # 28 个技能 + 每技能 COPYRIGHT.md
```

## 总入口规则（摘要）

`blender-studio-director` 强制每个资产请求走两段：

1. **① What —— 读 `style/`**：选 1–3 个匹配的风格包，先写 Production Brief（风格、面数预算、贴图风格/分辨率、目标引擎、LOD/碰撞/命名）。
2. **② How —— 走 `pipeline/`**：从 `blender-core`（Blender 5.2/5.3 API 规则）开始，按 `blender-workflow-recipes` 或分阶段路由执行。

不可被风格规则覆盖的工程硬标准：

- 真实比例、原点/落地、应用变换、统一命名
- **Texel density**：`texel_density.py` 测量/设置，同一资产 `spread ≤ 1.3`，先应用缩放
- **ORM 打包**：线性空间；Unreal `R=AO / G=Roughness / B=Metallic`，法线 `--directx`；glTF `G=roughness / B=metallic`；Roblox 分开灰度图
- **LOD**：`LOD0..N` 命名，`mesh_stats.py --budget` + `make_lods.py`
- **Draw calls**：共享材质、图集、trim sheet、实例化；按平台预算
- **QA 清单**：交付前必须 `blender-asset-qa` 的 `qa_check.py` 返回 `"pass": true`，并做多角度 material + wireframe 目检

冲突优先级：**用户明确平台约束 > 工程硬标准 > pipeline 5.x > style 美术方向 > style 里的旧版工艺片段**。凡 style 技能里的 bpy/旧版 API 写法，一律不直接执行，改由 pipeline 的 5.x 脚本实现。**API 冲突永远以 pipeline 为准。**

## 合并与去重决策

- 不搬运 arjun988 的 `blender-director`，入口由本插件新写的 director 取代。
- 删除 arjun988 中与 EL4CTEO 工序重叠的 11 个技能，只保留 `pipeline/` 版本：

| 删除的 arjun988 技能 | 保留的 pipeline 技能 |
|---|---|
| `rigging` | `blender-character-rigging` |
| `hair-groom` | `blender-hair-grooming` |
| `retopology`, `uv-workflow` | `blender-retopology-uv` |
| `texture-workflow` | `blender-texturing`（+ `blender-texture-baking`） |
| `asset-optimization`, `lod-pipeline` | `blender-game-optimization` |
| `export-pipeline`, `unity-export`, `unreal-export`, `godot-export` | `blender-export-pipelines` |

- style 技能名不带 `blender-` 前缀，pipeline 技能名统一带 `blender-` 前缀，最终 **无同名冲突**。
- 每个上游技能文件夹内保留 `COPYRIGHT.md`（原作者版权行）；插件根目录保留两份上游 MIT 原文。**编辑技能时不得删除版权声明。**

## style 分类清单（82）

| 分类 | 数量 | 技能 |
|---|---|---|
| 画风/美术风格 | 25 | anime-style, cartoon-style, chibi-style, comic-book-style, dream-weirdcore-style, frutiger-aero-style, hand-painted-style, hd-2d-style, isometric-style, liminal-space-style, lowpoly-style, manga-style, minimalist-style, noir-style, painterly-style, pixel-art-style, retro-16bit-style, retro-8bit-style, stop-motion-craft-style, stylized-style, vector-style, voxel-style, realistic-style, neon-retrofuturism, visual-console-eras |
| 恐怖风格包 | 8 | analog-found-footage-horror, body-horror-style, cosmic-eldritch-horror, folk-horror-style, horror-style, indie-horror-aesthetics, mascot-puppet-horror, psx-horror-style |
| 题材/世界包 | 6 | apocalypse-worlds, biome-worlds, fantasy-worlds, historical-worlds, sci-fi-punk-worlds, archviz |
| 氛围/美学包 | 4 | brutalist-mood, cozy-wholesome-mood, dark-gritty-mood, dream-surreal-mood |
| 玩法类型包 | 13 | genre-action-combat, genre-card-party-idle, genre-metroidvania-roguelike, genre-narrative-vn, genre-open-world-sandbox, genre-puzzle-platformer, genre-racing-sports, genre-rpg, genre-shooter, genre-soulslike, genre-stealth, genre-strategy-sim, genre-survival |
| 岗位技能 | 9 | blender-modeler, character-archetypes, character-artist, creature-artist, environment-artist, prop-artist, vegetation-artist, vehicle-artist, hard-surface |
| 保留的通用工艺参考 | 17 | animation, camera-cinematography, cloth-sim, collision-proxy, compositing, geometry-nodes, lighting, lookdev, materials, physics-sim, procedural-modeling, qa-review, rendering, scene-assembly, sculpting, set-dressing, vfx-fx |

## pipeline 清单（28）

`blender-addon-development`, `blender-animation`, `blender-asset-qa`, `blender-character-rigging`, `blender-clothing`, `blender-core`, `blender-environment-kits`, `blender-export-pipelines`, `blender-facial-shapekeys`, `blender-game-optimization`, `blender-geometry-nodes`, `blender-hair-grooming`, `blender-hardsurface-modeling`, `blender-lighting-lookdev`, `blender-pbr-materials`, `blender-pipeline-automation`, `blender-rendering`, `blender-retopology-uv`, `blender-scene-setup`, `blender-sculpting`, `blender-simulation`, `blender-stylized-npr`, `blender-texture-baking`, `blender-texturing`, `blender-time-of-day`, `blender-video-editing`, `blender-weather-fx`, `blender-workflow-recipes`

## 安装方式

### 方式 A：作为本地插件安装（推荐，保留插件身份）

本目录自带 `.claude-plugin/marketplace.json`，可直接把整个 `blender-studio` 目录当作本地插件市场：

1. 打开 **插件市场 / Plugin Marketplace**。
2. 点击 **添加 → 添加插件市场**，选择或粘贴绝对路径：
   `C:\Users\25714\Desktop\3D项目\blender-studio`
3. 在 **个人** 页找到 **Blender Studio**，点击 **安装**。
4. 安装后在 **设置 → 插件** 确认已启用；**新建任务**后技能才会进入可用列表。

> 源码、市场清单、已安装副本是三个不同位置；修改源码后需要在市场里刷新并执行“更新”。

### 方式 B：复制技能到个人技能目录

适合不想走市场安装、只想让技能全局可用：

```bash
cp -r "/c/Users/25714/Desktop/3D项目/blender-studio/skills/"* ~/.zcode/skills/
```

复制后 `~/.zcode/skills/` 下会得到：

```text
~/.zcode/skills/
├── blender-studio-director/
├── style/     (82 skills + references/)
└── pipeline/  (28 skills)
```

ZCode 会递归扫描 `SKILL.md`（深度上限 8），嵌套的 `style/`、`pipeline/` 可以被发现。**新建任务**后生效。若以后不再需要，删除上述三个目录即可。

### 触发方式

新任务里直接用自然语言提出资产请求即可，例如：

> 做一个低模卡通风格的宝箱，Unity 用，LOD0 不超过 3k 三角面，贴图 1024 PBR。

总入口会先读 style 风格包写 brief，再走 pipeline 工序，最后强制 `blender-asset-qa`。

## 执行端（必须另装）

**本插件只提供技能、工序知识与脚本，不包含 Blender 执行端。** 还需要在插件市场手动安装官方 Blender 插件（**Blender Lab MCP** / 官方 `blender` 插件），由其提供 Blender CLI / MCP 执行能力。

- Live MCP 路径：由 `blender-mcp` 提供 `execute_blender_code` 等工具，pipeline 的 `blender-core` 会按 live 模式调用。
- Headless 路径：本机已安装 Blender 时，可直接用
  `pipeline/blender-core/scripts/run_in_blender.py --blend <file.blend> <script.py> -- ...`。
- 没有执行端时，技能只能产出方案与脚本，不能实际建模/渲染/导出。

## 自检结果

```text
style skills        82
pipeline skills     28
director skills      1
total skills       111
duplicate skill names  0
plugin.json        valid JSON, name=blender-studio, version=1.0.0
```

复核命令：

```bash
find blender-studio/skills/style -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l    # 82
find blender-studio/skills/pipeline -mindepth 2 -maxdepth 2 -name SKILL.md | wc -l # 28
python -c "import json;json.load(open('blender-studio/.claude-plugin/plugin.json'))"
```

## 许可与版权

- `skills/style/`：合并自 **arjun988/blender-skills**，MIT，Copyright (c) 2026 blender-skills contributors。
- `skills/pipeline/`：合并自 **EL4CTEO/blender-skills**，MIT，Copyright (c) 2026 EL4CTEO。
- 本插件的新增总入口与合并编排：MIT（`LICENSE`，Copyright (c) 2026 blender-studio contributors）。
- 完整许可原文见 `LICENSE-arjun988`、`LICENSE-EL4CTEO` 与根目录 `LICENSE`；每个技能目录内的 `COPYRIGHT.md` 为对应上游版权声明行。
