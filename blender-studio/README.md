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

一行一个技能，组内按字母序。“说明”摘自各技能 `SKILL.md` 的 description，过长的已精简。

| 分类 | 技能 | 说明 |
|---|---|---|
| **画风/美术风格**（25） | `anime-style` | Anime and cel-shaded art direction for Blender with hard color breaks, toon shaders, clean silhouettes, and anime proportion language |
|  | `cartoon-style` | Cartoon art direction for Blender with squash-stretch readable shapes, bold colors, and graphic silhouettes for games and animation |
|  | `chibi-style` | Chibi and SD proportion art direction for Blender characters with oversized heads, simplified anatomy, and cute silhouette rules |
|  | `comic-book-style` | Comic book and graphic-novel art direction for Blender with ink-line emphasis, halftone cues, and high-contrast framing |
|  | `dream-weirdcore-style` | Dreamcore, weirdcore, and traumacore-inspired art direction for Blender with nostalgic wrongness, liminal nostalgia, and surreal childhood spaces |
|  | `frutiger-aero-style` | Frutiger Aero art direction for Blender with glossy skeuomorphism, aqua UI cues, nature-tech optimism, and mid-2000s futurism |
|  | `hand-painted-style` | Hand-painted texture art direction for Blender with brushwork albedo, soft value transitions, and stylized PBR restraint |
|  | `hd-2d-style` | HD-2D art direction combining pixel characters/sprites with 3D environments, depth of field, and theatrical lighting |
|  | `isometric-style` | Isometric and strategy-game art direction for Blender including diorama framing, true-iso camera setup, readable silhouettes, and tile asset rules |
|  | `liminal-space-style` | Liminal space and Backrooms art direction for Blender with empty transitional architecture, wrong familiarity, and endless repetition |
|  | `lowpoly-style` | Low-poly art direction for Blender inspired by PS1/PS2, Lethal Company, Mouthwashing, and Fear to Fathom |
|  | `manga-style` | Manga-inspired art direction for Blender emphasizing monochrome value design, speed lines, screentone feel, and manga panel staging |
|  | `minimalist-style` | Minimalist and abstract-leaning art direction for Blender with reduced forms, limited palettes, and negative space |
|  | `neon-retrofuturism` | Neon, vaporwave, synthwave, and retrofuturistic mood/art direction for Blender with grid horizons, chrome, and dusk palettes |
|  | `noir-style` | Noir art direction for Blender with high-contrast lighting, wet streets, silhouettes, and monochrome or limited-color grading |
|  | `painterly-style` | Painterly art direction spanning watercolor and oil-painting looks for Blender using soft edges, pigment texture, and illustrative lighting |
|  | `pixel-art-style` | Pixel-art and texel-constrained art direction for Blender assets destined for pixel rendering, low-res textures, or HD-2D-adjacent pixel reads |
|  | `realistic-style` | Photorealistic AAA art direction for Blender including photogrammetry cleanup, real-world scale, high-poly workflows, PBR accuracy, and scan optimization |
|  | `retro-16bit-style` | Retro 16-bit art direction for Blender-assisted SNES/Genesis-era color richness, dither cues, and sprite-like clarity |
|  | `retro-8bit-style` | Retro 8-bit art direction for Blender-assisted pixel/low-res aesthetics inspired by NES-era constraints |
|  | `stop-motion-craft-style` | Stop-motion and craft aesthetics for Blender including claymation, paper craft, and handmade physical-material cues |
|  | `stylized-style` | Stylized art direction for Blender with shape language, exaggeration, color harmony, NPR rendering, and hand-painted asset workflows |
|  | `vector-style` | Vector-clean art direction for Blender with flat fills, sharp silhouettes, and UI-like graphic clarity |
|  | `visual-console-eras` | Visual era art direction for Blender covering PS1–PS5 stylistic cues, retro arcade, DOS, CRT, VHS, and film-grain presentation |
|  | `voxel-style` | Voxel and Minecraft-adjacent art direction for Blender with block grid modeling, limited palettes, and chunk-friendly assets |
| **恐怖风格包**（8） | `analog-found-footage-horror` | Analog, VHS, CRT, and found-footage horror aesthetics for Blender shots including camera imperfections and documentary framing |
|  | `body-horror-style` | Body horror art direction for Blender focusing on flesh wrongness, mutation, fusion, and visceral material storytelling |
|  | `cosmic-eldritch-horror` | Cosmic, eldritch, and Lovecraftian horror art direction for Blender with non-Euclidean cues, impossible scale, and incomprehensible forms |
|  | `folk-horror-style` | Folk horror art direction for Blender with rural ritual uncanny, pastoral daylight dread, and community-wrongness storytelling |
|  | `horror-style` | Psychological horror art direction for Blender assets inspired by Silent Hill, Resident Evil, Chilla's Art, Fear to Fathom, and Iron Lung |
|  | `indie-horror-aesthetics` | Indie horror aesthetic pack for Blender covering Silent Hill, Fear to Fathom, Puppet Combo, corporate horror, cabin/forest/hospital horror, and related looks |
|  | `mascot-puppet-horror` | Mascot and puppet horror art direction for Blender with cheerful brand characters made wrong, felt/foam materials, and uncanny performance |
|  | `psx-horror-style` | PS1/PSX-era horror art direction combining low-poly affine textures, limited color depth, fog, and psychological horror staging for Blender assets |
| **题材/世界包**（6） | `apocalypse-worlds` | Apocalyptic and dystopian world art direction for Blender including post-apocalyptic, zombie, alien invasion, post-human, dystopian, and utopian contrast sets |
|  | `archviz` | Architectural visualization in Blender for interiors/exteriors with real-world scale, camera composition, PBR materials, and still/animation delivery via MCP |
|  | `biome-worlds` | Biome and setting art direction for Blender covering underwater, desert, arctic, jungle, underground, and floating-island environments |
|  | `fantasy-worlds` | Fantasy world-building art direction for Blender covering medieval, high fantasy, dark fantasy, and urban fantasy asset language |
|  | `historical-worlds` | Historical and period world art direction for Blender including Western, pirate, samurai/ninja, Viking, ancient Egypt/Greece/Rome, Victorian, modern, and military eras |
|  | `sci-fi-punk-worlds` | Sci-fi and punk world art direction for Blender including hard sci-fi, space, cyberpunk, steampunk, dieselpunk, atompunk, solarpunk, biopunk, and clockpunk |
| **氛围/美学包**（4） | `brutalist-mood` | Brutalist and concrete-monument mood direction for Blender architecture and scenes with raw concrete, monumental scale, and austere composition |
|  | `cozy-wholesome-mood` | Cozy, cute, wholesome, relaxing, and peaceful mood direction for Blender assets and scenes |
|  | `dark-gritty-mood` | Dark, grim, gritty, rusty, abandoned, decayed, industrial, lonely, and melancholic mood direction for Blender |
|  | `dream-surreal-mood` | Dreamlike, surreal, mysterious, mystical, hopeful, and chaotic mood direction for Blender scenes |
| **玩法类型包**（13） | `genre-action-combat` | Art direction for action, hack-and-slash, beat 'em up, and fighting-game readable combat spaces and prop language in Blender |
|  | `genre-card-party-idle` | Art direction for card games, deck builders, party games, idle/incremental, educational, and rhythm game presentational spaces in Blender |
|  | `genre-metroidvania-roguelike` | Art direction for metroidvania, roguelike, and roguelite games in Blender with biome gates, room modules, and run-readable props |
|  | `genre-narrative-vn` | Art direction for visual novel, interactive movie, walking simulator, and story-driven presentation spaces in Blender |
|  | `genre-open-world-sandbox` | Art direction for open world and sandbox games in Blender with biome landmarks, traversable scale, and discovery props |
|  | `genre-puzzle-platformer` | Art direction for puzzle and platformer games in Blender with readable interactables, jump volumes, and clear hazard language |
|  | `genre-racing-sports` | Art direction for racing and sports games in Blender with track landmarks, stadium kits, and high-speed readability |
|  | `genre-rpg` | Art direction for RPG, JRPG, CRPG, ARPG, and MMORPG worlds in Blender including loot rarity reads and region identity |
|  | `genre-shooter` | Art direction for FPS, TPS, shooter, battle royale, and extraction-shooter maps and props in Blender with sightline and cover language |
|  | `genre-soulslike` | Art direction for soulslike games in Blender with monumental melancholy spaces, fog gates, bonfire landmarks, and lethal readability |
|  | `genre-stealth` | Art direction for stealth-game spaces in Blender with shadow volumes, patrol-friendly layouts, and concealment materials |
|  | `genre-strategy-sim` | Art direction for strategy, RTS, turn-based strategy, tower defense, MOBA, city builder, colony sim, and simulation games in Blender |
|  | `genre-survival` | Art direction for survival and survival-horror gameplay spaces in Blender emphasizing resource props, crafting readability, and tension routes |
| **岗位技能**（9） | `blender-modeler` | Core Blender modeling specialist for Edit Mode, modifiers, collections, precision modeling, and scene organization |
|  | `character-archetypes` | Character archetype art direction for Blender covering fantasy races, horror creatures, roles (knight, assassin, detective), and body types (mecha, android, chibi, etc.) |
|  | `character-artist` | AAA character modeling for human anatomy, stylization, facial topology, clothing, hair, and animation-ready meshes |
|  | `creature-artist` | AAA creature modeling for fantasy, aliens, monsters, and organic creature design with believable anatomy and movement |
|  | `environment-artist` | AAA environment art for modular kits, buildings, terrain, vegetation, architecture, and scene composition |
|  | `hard-surface` | AAA hard surface modeling for sci-fi, industrial, military, vehicles, weapons, robotics, and mechanical props |
|  | `prop-artist` | Everyday and hero prop modeling for furniture, tools, household objects, kitbash parts, and readable game props |
|  | `vegetation-artist` | Vegetation and foliage authoring for Blender including trees, plants, grass cards, canopy LODs, and game-friendly leaf atlases via MCP |
|  | `vehicle-artist` | Dedicated vehicle modeling for cars, trucks, aircraft, ships, boats, mechs, and transit assets with proportion, panel flow, and game LOD awareness in Blender via MCP |
| **保留的通用工艺参考**（17） | `animation` | Game-ready animation in Blender including walk/run/idle cycles, combat, mechanical animation, camera animation, constraints, Graph Editor, and NLA workflows via MCP |
|  | `camera-cinematography` | Cinematic camera work in Blender including framing, lenses, composition, camera animation, and shot language beyond basic rendering setup via MCP |
|  | `cloth-sim` | Garment blockout, cloth simulation, pin groups, and bake to shape keys or caches for characters and props in Blender via MCP |
|  | `collision-proxy` | Collision proxy authoring for games including UCX/UHX naming, convex hulls, capsules, and simple collider meshes in Blender via MCP |
|  | `compositing` | Blender compositor workflows for beauty stacks, render passes, color grade, glare, and delivery outputs via MCP |
|  | `geometry-nodes` | Blender Geometry Nodes for procedural modeling, scatter systems, vegetation, buildings, pipes, cables, and reusable node groups |
|  | `lighting` | Cinematic and game lighting in Blender including three-point lighting, HDRI, horror lighting, volumetrics, rim lighting, and mood-driven illumination |
|  | `lookdev` | Look development loop for Blender assets combining materials, lighting, camera, and screenshot comparison until shading reads correctly via MCP |
|  | `materials` | Blender PBR and stylized material creation for metal, wood, concrete, fabric, glass, dirt, rust, and procedural shaders |
|  | `physics-sim` | Rigid body, soft body, and destruction setups in Blender including constraints, cell fracture debris, and baked caches via MCP |
|  | `procedural-modeling` | Procedural asset creation for rocks, buildings, vegetation, roads, terrain, pipes, cables, and sci-fi panels using Geometry Nodes and modifier-based workflows in Blender via MCP |
|  | `qa-review` | Production QA gate for Blender assets using viewport screenshots, validation checklists, naming audits, and ship/no-ship verdicts via MCP |
|  | `rendering` | Blender rendering with Cycles and Eevee including sampling, denoising, camera setup, render passes, color management, and render optimization |
|  | `scene-assembly` | Large scene layout in Blender with collections, linking, overrides, streaming-friendly organization, and set assembly via MCP |
|  | `sculpting` | Blender sculpting for organic and hard surface detail using Dyntopo, multiresolution, brushes, alpha workflow, wrinkles, and damage |
|  | `set-dressing` | Set dressing and environmental storytelling placement for interiors and exteriors using prop density, narrative clusters, and readability rules via MCP |
|  | `vfx-fx` | Cinematic and game VFX in Blender including smoke, fire, particles, trails, and Geometry Nodes FX setups via MCP |

## pipeline 清单（28）

分组沿用总入口 `blender-studio-director` 的阶段路由（Pipeline routing by phase），组内按字母序。“说明”同样精简自各技能的 description。

| 阶段 | 技能 | 说明 |
|---|---|---|
| **基础 / 执行 / 编排**（4） | `blender-core` | Foundation for any Blender 5.2+ task an agent drives — use first for any Blender, bpy, .blend or 3D-asset request; routes to the specialized blender-\* skills |
|  | `blender-pipeline-automation` | Automate Blender 5.3 at scale — use for batch jobs, format conversion, library maintenance and pipeline tooling |
|  | `blender-scene-setup` | Set up and audit Blender scenes the way studios do — use when starting a project, organizing a .blend, or before handoff/export |
|  | `blender-workflow-recipes` | End-to-end Blender 5.3 playbooks chaining the blender-\* skills with QA gates — use for complete multi-stage asset requests |
| **白膜 / 建模**（4） | `blender-environment-kits` | Game environments in Blender 5.3 — use for levels, landscapes, forests, modular buildings, dungeons |
|  | `blender-geometry-nodes` | Geometry Nodes in Blender 5.3 — use for scattering, procedural assets/environments, parametric tools and modifier inputs |
|  | `blender-hardsurface-modeling` | Hard-surface and prop modeling in Blender 5.3 — use for weapons, vehicles, props, architecture, mechanical parts |
|  | `blender-sculpting` | Sculpting in Blender 5.3 — use for organic models, characters, creatures, rocks and bake sources |
| **重拓扑 / UV / Texel density**（1） | `blender-retopology-uv` | Retopology and UVs in Blender 5.3 — use to turn sculpts/scans/AI meshes into game meshes or prep UVs for texturing/baking |
| **材质 / 贴图 / 烘焙**（4） | `blender-pbr-materials` | Physically based materials in Blender 5.3 — use when creating, fixing, or exporting materials and textures |
|  | `blender-stylized-npr` | Stylized / NPR looks in Blender 5.3 — use for anime, cartoon, comic, cel-shaded or outlined styles |
|  | `blender-texture-baking` | Bake texture maps in Blender 5.3 Cycles — use when transferring sculpt or high-poly detail to game meshes or converting procedural materials to textures |
|  | `blender-texturing` | Texture authoring in Blender 5.3 — use when a material needs wear, dirt, a decal, trims or hand painting, not just wiring |
| **绑定 / 表情 / 动画**（3） | `blender-animation` | Animation in Blender 5.3 — use for any keyframe, action, NLA, mocap, or animation-export task |
|  | `blender-character-rigging` | Character rigging in Blender 5.3 — use for armature, skinning or weights tasks |
|  | `blender-facial-shapekeys` | Facial rigs and shape keys in Blender 5.3 — use for faces, expressions, lip-sync, or any shape-key work |
| **服装 / 毛发**（2） | `blender-clothing` | Game clothing in Blender 5.3 — use for shirts, pants, armor, outfits, layered or swappable clothing |
|  | `blender-hair-grooming` | Hair and fur in Blender 5.3 — use for hair, fur, beards, eyebrows, grass tufts |
| **场景 / 灯光 / 渲染 / 特效**（5） | `blender-lighting-lookdev` | Lighting, cameras and look-dev in Blender 5.3 — use when presenting assets, setting up scenes for rendering, or judging materials under consistent light |
|  | `blender-rendering` | Render with Blender 5.3 Cycles/EEVEE/Workbench — use for any still, animation or turntable render |
|  | `blender-simulation` | Physics in Blender 5.3 — use for destruction, drapes, flags, falling objects, liquids, smoke, hair motion |
|  | `blender-time-of-day` | Time of day and atmosphere in Blender 5.3 — use for any day/night, sunset, foggy or mood lighting scene |
|  | `blender-weather-fx` | Weather effects in Blender 5.3 — use for rain, storm, snow, wet street, puddle, dust or ember scenes |
| **优化 / 导出**（2） | `blender-export-pipelines` | Export from Blender 5.3 with verified presets — use whenever an asset leaves Blender |
|  | `blender-game-optimization` | Optimize Blender assets for real-time engines — use when an asset is too heavy, before export, or when targeting a platform budget |
| **视频 / 插件开发**（2） | `blender-addon-development` | Write Blender 5.3 add-ons as extensions — use when creating or fixing a Blender add-on, tool, or UI |
|  | `blender-video-editing` | Video in Blender 5.3 — use to cut renders/footage together or match-move a camera |
| **交付门禁（必过）**（1） | `blender-asset-qa` | Mandatory review gate for any mesh or asset created or edited in Blender |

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
