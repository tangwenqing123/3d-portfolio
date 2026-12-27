# 🧪 blender-studio-test — 插件流水线试跑样例

blender-studio 插件流水线的端到端试跑样例：木箱 `SM_Crate_01` 的建模、PBR 贴图、LOD、导出与审图全流程验证。作为 crate 冒烟测试入库（`test(blender-studio): crate smoke test`）。

## 跑法

| 脚本（`src/`） | 作用 |
|---|---|
| `build_crate.py` | 参数化建模木箱 |
| `make_textures.py` | 生成 PBR 贴图（`textures/`：`T_Crate_01_BC/N/AO`） |
| `render_look.py` | 渲染审图（`review/`：look / material 两组 × 多角度共 9 张） |
| `test_export_visibility.py` | 导出可见性测试（防隐藏 LOD 混入、UV 修复、视口材质色同步） |
| `verify_import.py` | 导入校验 |

## 产物

- `export/SM_Crate_01.fbx` / `export/SM_Crate_01.glb` — 交付导出物
- `review/` — look（三关节前/右/顶等）与 material 审图，交付前目检用

## 验收口径

- 作为 blender-studio 插件管线的冒烟测试：建模 → PBR → LOD → 导出 → 审图全链路可复跑
- 导出可见性与导入校验脚本通过（对应插件缺陷修复「export hidden LODs, repair decimated UVs, sync viewport material color」的回归样例）

## 已知未过项 / 边界

- `work/` 下的中间 .blend 按仓库约定不入库（脚本、贴图、导出与审图入库）
- 本目录是**验证样例**，不是面向展示的项目；插件本身见 `blender-studio/`（2026-12-25 起停用中，恢复后第一入口 `blender-studio-director`）
