# 工作流 3/5 · 导出与优化

> 对应 `data/workflow.json` step-3。目标：从 .blend 到 .glb，体积和结构都为 Web 做好准备。

## GLB：Web 端的事实标准

- **glTF**（JSON + 外部 bin/贴图）适合开发期调参；**GLB**（单文件二进制）适合交付——几何、材质、动画、贴图全打包。
- Blender 导出：`File → Export → glTF 2.0 (.glb/.gltf)`，或脚本：

```python
import bpy
bpy.ops.export_scene.gltf(
    filepath="output/model.glb",
    export_format='GLB',
    use_selection=True,          # 只导选中的物体
    export_draco_mesh_compression_enable=True,   # Draco 几何压缩
    export_texopts=None
)
```

脚本化导出（headless：`blender -b file.blend --python export.py`）是批处理管线的核心——city-roam 就是这么产出 2.85MB 城市 GLB 的。

## 导出面板关键选项

| 选项 | 建议 | 原因 |
|---|---|---|
| Include → Selected Objects | 勾选 | 避免把相机/灯光/辅助体带进场景图 |
| Transform → +Y Up | 默认勾选 | 与 Three.js 坐标系一致 |
| Animation | 不需要就关 | 动画数据占体积 |
| Draco 压缩 | 静态模型勾选 | 通常缩 60–90% 体积；Three.js 侧需配 DRACOLoader |
| 贴图 | ≤ 2048px、2 的幂 | GPU 兼容与内存占用 |

## 优化手段清单

1. **Draco**（几何）：顶点级压缩。代价是加载时要解压（配 `DRACOLoader` + 解码器文件）。
2. **LOD**（细节分级）：同一物体导出高/中/低模，Three.js 用 `THREE.LOD` 按距离切换。远景区块 500 面就够。
3. **贴图压缩**：PNG→WebP 可减 30–70%；极致方案 KTX2/basis（GPU 原生格式，免解压上传）。
4. **meshoptimizer**：Blender 4.x 导出器可选 `Meshopt` 压缩，配合 `MeshoptDecoder`，与 Draco 二选一。

## 验证工具

- [gltf.report](https://gltf.report/)：在线分析 GLB 体积构成（几何/贴图占比）、抽查材质。
- three.js 官方编辑器（`https://threejs.org/editor/`）：拖入 GLB 快速目检朝向、材质、动画。
- 自检脚本思路：加载后遍历 `gltf.scene.traverse`，断言无未命名 Mesh、材质无 null、面数达标——parts-showcase 的 `generate_parts.py` 生成端就带了同类几何自检。

## 检查清单

- [ ] GLB 体积 < 5MB（单模型场景参考值；city-roam 整城 2.85MB）
- [ ] Draco/Meshopt 至少启用一个
- [ ] 在 three.js 编辑器或 gltf.report 目检通过
- [ ] 贴图 ≤ 2048、2 的幂
- [ ] 场景图干净：无 Cube.001、无隐藏辅助体
