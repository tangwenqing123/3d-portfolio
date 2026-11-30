# 工作流 4/5 · Three.js 场景搭建

> 对应 `data/workflow.json` step-4。目标：GLB 进浏览器，交互与性能都要有。

## 场景四件套 + 加载

```html
<script type="importmap">
{ "imports": {
    "three": "./libs/three/three.module.min.js",
    "three/addons/": "./libs/three/addons/"
} }
</script>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, innerWidth/innerHeight, 0.1, 2000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
scene.add(new THREE.HemisphereLight(0xffffff, 0x444466, 1.0));

new GLTFLoader().load('model.glb', (gltf) => {
  scene.add(gltf.scene);
  // 居中：把包围盒中心挪到原点
  const box = new THREE.Box3().setFromObject(gltf.scene);
  box.getCenter(gltf.scene.position).multiplyScalar(-1);
});

(function loop(){ requestAnimationFrame(loop); controls.update(); renderer.render(scene, camera); })();
</script>
```

注意：必须走本地服务器（`python -m http.server`）。ES 模块和 `fetch` 在 `file://` 下被 CORS 拦截——这是官方手册《How to run things locally》的主题，也是本资源中心前台自己的运行方式。

## 交互：拾取

```js
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
addEventListener('pointermove', (e) => {
  pointer.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(scene.children, true);
  // hits[0].object → 悬停高亮 / 点击信息卡
});
```

按「材质名__零件名」约定命名的模型，这里直接 `object.name` 就能映射到信息卡数据。

## 性能四板斧

1. **InstancedMesh 实例化**：N 个相同物体 1 次 draw call。city-roam 的 260 辆车 + 200 行人全靠它；`setMatrixAt` 每帧更新位姿。
2. **视锥体裁剪**：Three.js 默认开启，别手动关 `frustumCulled`，除非知道自己在做什么。
3. **纹理压缩**：见工作流 3；加载侧 `texture.anisotropy` 按需开。
4. **draw call 预算**：桌面 < 1000，移动 < 300；用 `renderer.info.render.calls` 实测。

## 实战参考（本作品集）

- `parts-showcase/index.html`：单行展台 + 悬停高亮 + 点击信息卡——Raycaster 拾取的完整落地。
- `city-roam/`：GLB 城市 + 实例化交通/行人 + 昼夜循环 + 第一人称控制，165fps 的性能实测记录。

## 检查清单

- [ ] importmap 或打包器引入，无过时全局脚本版 three.min.js
- [ ] 本地服务器运行，控制台 0 报错
- [ ] 拾取交互工作正常（悬停/点击）
- [ ] renderer.info 面板确认 draw call 在预算内
