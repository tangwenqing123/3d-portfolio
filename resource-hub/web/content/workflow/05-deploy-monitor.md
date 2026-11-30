# 工作流 5/5 · 部署与性能监控

> 对应 `data/workflow.json` step-5。目标：站点上线后依然 60fps，且有一套可量化的验收习惯。

## 响应式

```js
addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));  // 移动端别开满像素比
});
```

移动端额外考虑：触控 OrbitControls 默认支持；性能弱时降级（下文渐进增强）。

## 加载优化

- **懒加载**：非首屏模型/贴图进 `IntersectionObserver` 回调再 fetch。
- **预加载**：`<link rel="preload" as="fetch">` 关键 GLB；配合 GLTFLoader 进度回调做加载 UI（百分比条）。
- **CDN**：静态资产走 CDN；Three.js 库本体若用打包器则随构建产物指纹化缓存。
- **压缩传输**：服务器开 gzip/brotli——GLB 虽已含 Draco 压缩，JSON 类资产（如本站的 data/*.json）收益明显。

## 性能监控

```js
// 每秒采样一次
setInterval(() => {
  console.log({
    fps: frames,                        // rAF 计数 / 间隔秒
    calls: renderer.info.render.calls,  // draw call 数
    tris: renderer.info.render.triangles,
    geometries: renderer.info.memory.geometries,
    textures: renderer.info.memory.textures
  });
  frames = 0;
}, 1000);
```

验收基线参考（本作品集实测）：city-roam 165fps / 33 万 tris / GLB 2.85MB。**任何优化都要有前后数字**，不要凭感觉。

## 渐进增强（低性能设备降级阶梯）

按代价从小到大依次降：

1. 关阴影（`renderer.shadowMap.enabled = false`）→ 2. 降 pixelRatio 至 1 → 3. 关后处理 → 4. 换低模 GLB（LOD 档）→ 5. 减实例化数量（交通/行人减半）。

检测手段：首帧渲染耗时 > 33ms 即降一档；或按 `navigator.hardwareConcurrency` / `deviceMemory` 预判。

## 部署清单

- [ ] 本地验收：`python -m http.server` 起服，控制台 0 报错（截图留档）
- [ ] 断网可用：所有依赖本地化（本作品集惯例：libs/three 离线副本）
- [ ] 性能基线有数字：fps / tris / draw calls / 首屏加载时长
- [ ] 降级阶梯已接好，弱机有兜底
- [ ] CI 或脚本化冒烟：加载→渲染→交互三步断言（可参考 city-roam 的离线断言验收法）

## 五步工作流回顾

建模定预算 → PBR 走 glTF → 导出上压缩 → 场景控 draw call → 上线盯数字。每一步的检查清单都过了，Web 3D 项目就不会在最后阶段崩盘。
