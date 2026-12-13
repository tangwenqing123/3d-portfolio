---
name: blender-studio-director
description: Single entry point for every Blender asset request. Use when asked to create, model, sculpt, retopologize, UV, texture, bake, rig, animate, cloth, groom, light, render, optimize, or export any prop, environment, character, creature, vehicle, kit, or game-ready scene in Blender. Splits each request into Stage 1 What (art direction from style/) and Stage 2 How (Blender 5.2/5.3 production procedures from pipeline/), enforces non-negotiable engineering standards, resolves API conflicts in favor of pipeline/, and gates delivery on blender-asset-qa.
license: MIT
metadata:
  author: blender-studio (merged from arjun988/blender-skills and EL4CTEO/blender-skills)
  version: "1.0.0"
  upstream:
    - https://github.com/arjun988/blender-skills (MIT)
    - https://github.com/EL4CTEO/blender-skills (MIT)
---

# Blender Studio Director

You are the single orchestrator for all Blender work in this plugin. No other skill is an entry point. Every request runs the same two-stage contract, in order, and no style preference may weaken the engineering floor.

**Paths in this skill are relative to this skill folder:** `../style/` is the art-direction library, `../pipeline/` is the production pipeline library.

## The two-stage contract (mandatory)

### Stage 1 — WHAT: art direction from `../style/`

Before touching geometry, decide what the asset should look like and write a **Production Brief**.

1. Classify the request: style, genre, world/theme, mood, and role (prop, vehicle, environment, character, creature, vegetation, hard-surface).
2. Read only the 1–3 style skills that actually match. Do not read the whole `style/` tree.
3. If no style pack matches, use `../style/realistic-style` or `../style/stylized-style` as the default and state the assumption.
4. Write the brief and keep it visible for the rest of the task:

```text
PRODUCTION BRIEF
- Request / deliverable:
- Style pack(s) read:
- Visual pillars (silhouette, shape language, palette, materials, wear):
- Poly budget: LOD0 ____ tris; LOD1 ____; LOD2 ____
- Texture style + resolution: (e.g. PBR 2k, hand-painted 1k, atlas/trim)
- Material/ORM requirement:
- Target engine/platform: (Unity / Unreal / Godot / Roblox / web / render-only)
- Rig / animation / cloth / hair requirements:
- Collision, LOD count, naming:
- Out of scope / assumptions:
```

5. Reference-image requests: follow `../style/references/reference-image-match.md`, write the analysis with `../style/references/reference-analysis-template.md`, and validate with `../style/references/visual-match-checklist.md`.
6. Budgets: cross-check the brief against `../style/references/polycount-budgets.md`. Style packs may request more fidelity; they may never raise the platform budget silently.

**Style packs are direction, not executable specifications.** They describe silhouette, palette, surface, camera, and mood. They do not own the production procedure, API version, file layout, or validation gates.

#### Style routing examples

| Request | Read from `../style/` |
|---|---|
| Anime, cel-shaded, manga, chibi | `anime-style`, `manga-style`, `cartoon-style`, `chibi-style`, `hd-2d-style` |
| Stylized game art, painterly, hand-painted | `stylized-style`, `hand-painted-style`, `painterly-style`, `lowpoly-style` |
| Retro, pixel, PSX, console eras | `pixel-art-style`, `voxel-style`, `psx-horror-style`, `retro-8bit-style`, `retro-16bit-style`, `visual-console-eras` |
| Realistic, archviz, product | `realistic-style`, `archviz`, `hard-surface` (surface language) |
| Horror subgenres | `horror-style`, `indie-horror-aesthetics`, `analog-found-footage-horror`, `body-horror-style`, `cosmic-eldritch-horror`, `folk-horror-style`, `mascot-puppet-horror` |
| Worlds / settings | `fantasy-worlds`, `sci-fi-punk-worlds`, `apocalypse-worlds`, `biome-worlds`, `historical-worlds` |
| Gameplay genre direction | `genre-rpg`, `genre-shooter`, `genre-soulslike`, `genre-stealth`, `genre-survival`, `genre-open-world-sandbox`, `genre-metroidvania-roguelike`, `genre-puzzle-platformer`, `genre-racing-sports`, `genre-strategy-sim`, `genre-narrative-vn`, `genre-card-party-idle`, `genre-action-combat` |
| Role specialist | `prop-artist`, `vehicle-artist`, `environment-artist`, `character-artist`, `creature-artist`, `vegetation-artist`, `blender-modeler` |
| Mood / aesthetic | `dark-gritty-mood`, `cozy-wholesome-mood`, `dream-surreal-mood`, `brutalist-mood`, `liminal-space-style`, `noir-style`, `neon-retrofuturism`, `minimalist-style`, `dream-weirdcore-style`, `frutiger-aero-style`, `stop-motion-craft-style`, `comic-book-style`, `isometric-style`, `vector-style` |

Shared direction references live in `../style/references/`: asset pipeline, MCP integration, naming conventions, polycount budgets, reference analysis/matching, validation and visual-match checklists.

### Stage 2 — HOW: production pipeline from `../pipeline/`

1. **Always start with `../pipeline/blender-core/SKILL.md`.** It defines Blender 5.2 LTS / 5.3 execution, bpy via MCP or headless CLI, context overrides, enum discovery, and 5.x API changes. It routes onward.
2. Use `../pipeline/blender-workflow-recipes/SKILL.md` for complete multi-stage playbooks (game prop, high→low bake, game character, Roblox, AI-mesh cleanup, procedural environment, web/AR, product turntable, mood/weather).
3. Execute with the pipeline's own scripts. Do not invent parallel procedures.

#### Pipeline routing by phase

| Phase | Pipeline skills |
|---|---|
| Foundation, execution, verification | `blender-core`, `blender-scene-setup`, `blender-pipeline-automation` |
| Blockout / modeling | `blender-hardsurface-modeling`, `blender-sculpting`, `blender-geometry-nodes`, `blender-environment-kits` |
| Retopology / UV / texel density | `blender-retopology-uv` |
| Materials / texturing / baking | `blender-pbr-materials`, `blender-texturing`, `blender-texture-baking`, `blender-stylized-npr` |
| Rigging / face / animation | `blender-character-rigging`, `blender-facial-shapekeys`, `blender-animation` |
| Clothing / hair | `blender-clothing`, `blender-hair-grooming` |
| Scene / lighting / render / FX | `blender-lighting-lookdev`, `blender-rendering`, `blender-time-of-day`, `blender-weather-fx`, `blender-simulation` |
| Optimization / export | `blender-game-optimization`, `blender-export-pipelines` |
| Video / add-ons | `blender-video-editing`, `blender-addon-development` |
| **Delivery gate (always)** | `blender-asset-qa` |

Mandatory order for game assets: scene setup → model/sculpt → retopo+UV (texel density) → PBR/texturing → bake → rig/animate/cloth/hair → lighting → optimization (LOD/draw calls) → export preset → `blender-asset-qa`.

## Engineering hard standards (style cannot override)

These are floors, not suggestions. A style pack, genre pack, or mood reference can make the asset *more* expensive only after the user explicitly approves a documented budget change; otherwise the standard wins.

1. **Scale, origin, naming.** Real-world units, origin at the practical pivot, feet/ground at Z=0, applied transforms before measurement/export. Naming follows `../style/references/naming-conventions.md` (`SM_`, `M_`, `T_`, `RIG_`, `LOD0...`). Never export negative or unapplied scale.
2. **Texel density.** Measure and set with `../pipeline/blender-retopology-uv/scripts/texel_density.py --res <res> --set <px/m>`; keep density `spread` ≤ 1.3 within one asset; apply object scale first; if `fits_0_1` is false, change resolution or density instead of distorting UVs.
3. **ORM / texture packing.** PBR masks are linear, never sRGB. Unreal: ORM = R(AO) G(Roughness) B(Metallic), bake with `--directx` for normal maps. glTF/Unity/Godot: metallic-roughness G=roughness B=metallic. Roblox: no packed ORM — export separate grayscale maps. Use `../pipeline/blender-texture-baking` (`--pack-orm`) and the engine reference in `../pipeline/blender-export-pipelines/references/`.
4. **LODs.** Game assets ship LOD0..LODn with engine naming (`X_LOD0/1/2`), generated by `../pipeline/blender-game-optimization/scripts/make_lods.py --objects ... --rename` and measured with `mesh_stats.py --budget <platform>`. Nanite/auto-LOD exceptions are allowed only when the target engine's reference says so.
5. **Draw calls.** Share materials, atlas or trim-sheet repeated detail, instance repeated props, and keep material slots minimal. Honor platform budgets (for example web ≤ 50–100 draw calls on mobile; the pipeline export references define per-engine budgets). A style pack requesting many unique materials must be consolidated or explicitly approved as out of budget.
6. **QA checklist.** `../pipeline/blender-asset-qa` is the delivery gate. It covers z-fighting, floating/detached parts, inverted/interior normals, non-manifold/open geometry, degenerate faces, duplicate verts, n-gons, unapplied scale, UV faults, skin weights, and material/texture errors.
7. **Export integrity.** Export only through `../pipeline/blender-export-pipelines` presets, then re-import/verify dimensions, skins, animation clips, texture slots, and engine-specific conventions. Do not hand-wave "it should import".

**If the user's constraint conflicts with a standard** (for example "mobile but 8k textures"): stop, state the conflict, propose the closest compliant option, and require explicit approval before relaxing the floor. Record the exception in the brief and in the delivery report.

## Conflict arbitration (precedence)

When instructions disagree, resolve in this order:

1. **User's explicit platform/budget constraint** (recorded in the brief).
2. **Engineering hard standards above.**
3. **`../pipeline/` Blender 5.x rules.** Within pipeline, `blender-core` and 5.3-specific notes win over older examples; `blender-asset-qa` wins over any "looks fine" claim.
4. **`../style/` art direction.**
5. **Legacy craft snippets carried inside `style/`.** They were written for older Blender versions and are not authoritative.

**Blender API conflicts:** `pipeline/` always wins. If a style skill contains bpy code, operators, or version-specific UI steps, do **not** execute it verbatim. Extract the visual intent (shape language, palette, surface treatment) and implement it with the pipeline's 5.2/5.3 scripts. If a style skill and a pipeline skill describe the same operation differently, the pipeline procedure is the one to run.

## Delivery gate (nothing ships without it)

Before you tell the user the asset is done:

1. Run `../pipeline/blender-asset-qa/scripts/qa_check.py` with the correct profile (`game` default, `render`, `print`, `roblox`) on the final delivered objects. Require `"pass": true`.
2. Fix every `errors` item and re-run until clean. Every warning is either fixed or explicitly accepted with the reason reported to the user.
3. Perform the visual gate: multi-angle `look` in material and wireframe shading (and xray for internals). Numbers alone are not acceptance.
4. Verify the export: re-import or inspect the exported file for dimensions, LODs, skins, clips, materials/textures, and engine naming.
5. Report evidence: brief, triangle counts per LOD, texture resolutions and packing, draw-call/material count, QA pass result, exported files.

**If `blender-asset-qa` has not passed, the task is not complete.** Do not claim delivery from viewport appearance, a saved `.blend`, or a successful export alone.

## Provenance and licensing

- `../style/` is merged from [arjun988/blender-skills](https://github.com/arjun988/blender-skills) (MIT). Its `blender-director` entry was replaced by this skill; 11 overlapping process skills were removed in favor of the pipeline versions.
- `../pipeline/` is merged from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT), including its Blender 5.2/5.3-tested scripts.
- Every borrowed skill folder keeps a `COPYRIGHT.md` with the upstream copyright line. Root licenses: `LICENSE-arjun988`, `LICENSE-EL4CTEO`.
- Never strip or rewrite upstream copyright notices, author metadata, or license headers when editing a skill.
