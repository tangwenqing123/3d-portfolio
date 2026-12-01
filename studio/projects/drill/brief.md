# 演练需求：单三角 GLB 端到端交付（drill）

> 投喂物原文（人写的需求，供 `project new --brief` 引用）。

## 需求

用 **零依赖脚本** 生成一个最小合法 GLB（单三角、glTF PBR 材质），
再交付一个离线可开的 Three.js 查看器页，并走完 studio 六阶段管线：

1. 建模与优化：单三角 ≤ 500 tris（`tris_background` 预算槽）
2. PBR 材质：glTF `pbrMetallicRoughness`（无贴图、不透明）
3. 导出：单个 GLB，体积 < 5MB，场景图无冗余节点
4. Three.js 场景：importmap 引入本地 three r186，悬停高亮 + 点击信息卡
5. 部署：本地服务器 200、控制台 0 报错、资源全本地
6. 电影扩展：不适用（立项时裁剪）

## 验收口径

- 机械可验证项必须有 evidence 文件（GLB 结构自检日志、HTTP 服务日志、浏览器截图/状态 JSON）
- Blender GUI 专属项诚实 `skip` 并写理由，不伪造 pass
- `project done` 需人工批准（`approved_by: user`）
