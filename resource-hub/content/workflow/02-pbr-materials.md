# 工作流 2/5 · PBR 材质与贴图

> 对应 `data/workflow.json` step-2。目标：让模型在 Blender 里调好的质感，原样出现在 Three.js 里。

## 映射关系：一条 glTF 链路

Blender 的 **Principled BSDF** 与 Three.js 的 **MeshStandardMaterial** 都是"金属度-粗糙度"PBR 工作流，glTF 2.0 规范是中间的通用语言：

| Blender（Principled BSDF） | glTF 2.0 | Three.js（MeshStandardMaterial） |
|---|---|---|
| Base Color | baseColorFactor / baseColorTexture | `.color` / `.map` |
| Roughness | metallicRoughnessTexture (G 通道) | `.roughness` / `.roughnessMap` |
| Metallic | metallicRoughnessTexture (B 通道) | `.metalness` / `.metalnessMap` |
| Normal Map（非彩色） | normalTexture | `.normalMap` |
| Emission | emissiveFactor / emissiveTexture | `.emissive` / `.emissiveMap` |

注意两点：
- glTF 的 Roughness+Metallic **合并在一张贴图**（G/B 通道）；Blender 导出器会自动合并，不要自己乱接。
- Blender 法线贴图默认是 OpenGL 风格（+Y 向上），与 glTF 一致，**别**在导出面板勾"Flip normal map Y"（除非贴图来自 DirectX 工具链）。

## Three.js 侧代码

```js
const material = new THREE.MeshStandardMaterial({
  color: 0x00ff00,
  roughness: 0.5,   // 0 镜面 → 1 全漫反射
  metalness: 0.8    // 0 非金属 → 1 纯金属；金属颜色来自 color/map
});
```

加载 GLB 时这些参数由加载器自动还原，无需手填。手写材质时注意：**金属度高时把 color 想成"反射率染色"而非固有色**，纯金属 roughness 通常 ≤ 0.4 才有金属感。

## 贴图烘焙（Web 端务实路线）

Web 端加载 4K PBR 全套贴图太重，常见做法是烘焙：

1. **BaseColor 烘焙**：Cycles 里给物体包一个 Emission 材质（把原 BaseColor 接进去），烘焙 Emit 通道 → 得到不受光照影响的纯固有色贴图。对应技能包 `$threejs-product-basecolor`。
2. **光照预烘焙**：同场景烘焙 Combined/Diffuse → 光影直接进贴图，Web 端可用 `MeshBasicMaterial` 跳过实时光照计算，性能收益巨大。对应技能包 `$threejs-product-light-bake`。
3. 烘焙分辨率 1024–2048 起步，2 的幂尺寸。

## 检查清单

- [ ] 材质用 Principled BSDF（别的节点树导出 glTF 会丢）
- [ ] 贴图通道连接正确（BaseColor→Base Color，非 RGB 混到 Roughness）
- [ ] 导出后在 three.js 编辑器或 gltf.report 里抽查材质是否还原
- [ ] 烘焙贴图：UV 无重叠（工作流 1 的前提）、分辨率 ≤ 2048
- [ ] 透明材质：alpha 模式在导出面板选 Blend/Mask，Three.js 侧确认 depthWrite 行为
