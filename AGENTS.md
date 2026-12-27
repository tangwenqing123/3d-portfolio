# 3D项目 · 工作区规则

最后更新：2026-12-21　上游：`C:\Users\25714\.zcode\AGENTS.md`（ZCode 全局）、`D:\03_账\00_生命周期管理\21_智能体规则-v1.md`

## 一、这是什么

3D 求职作品集仓库（git，分支 `all-projects`）：12 个子项目各占一个目录，前端资源全部本地化，离线可跑。根 `README.md` 是项目总览，根 `PLAN.md` 是执行计划（按 superpowers 要求落盘）。

## 二、规矩

1. 索引同步：新增子项目、子项目状态变化、验收结论变化，都在同一次提交里更新根 `README.md` 与 `PLAN.md` 的对应行。
2. 每个子项目自带 `README.md`，写清跑法、验收口径、已知未过项。
3. 提交用 Conventional Commits，英文主题，带范围：`feat(blender-pipeline): …`、`fix(qa): …`、`docs: …`、`test(blender-studio): …`；合并提交写 `merge: …`。
4. 提交前跑该子项目的测试。`blender-pipeline`：目录内 `python -m unittest discover -s tests`（根 README「快速开始」第 8 条）；其余项目按根 README「快速开始」与各自的 README。
5. 大体积数据不入库（`.gitignore` 已列：原始数据集、烘焙动画、过程渲染、中间 .blend、平台参考图裁片）。仓库只放源码、文档、小体积资产，以及报告引用的成图。
6. 验收留痕：交付结论要有 `qa` 目录的报告或项目内 `qa\out` 的证据；最终门没过就写没过，不改口径。
7. 新功能先在 `docs\superpowers` 落设计与计划，再实现。
8. 按参考图复刻场景：第一入口是 `reference-diorama-reconstruction`；机械底座在 `blender-pipeline\bpipeline\gen`（`blender_build.py`、`qa.py`）。
9. `blender-studio` 目录是 ZCode 本地插件 blender-studio-local 的来源。ZCode 实际加载的是 `C:\Users\25714\.zcode\cli\plugins\cache\blender-studio-local` 里的副本：改了源码后，要在 设置 → 插件管理 里更新插件才生效。
