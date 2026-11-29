// 城市虚拟漫游 — 主模块
// Task 3：glTF 加载 / 环视 / 点击信息卡（Task 4 昼夜、Task 5 控制模式在此基座上扩展）
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// ---- 错误收集（收集器本体在 index.html 内联脚本；这里只挂 console.error） ----
window.__errors = window.__errors || [];
const _origErr = console.error.bind(console);
console.error = (...a) => { window.__errors.push(a.map(String).join(' ')); _origErr(...a); };

// ---- 渲染基座 ----
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9db8d0);              // 白昼基调（Task 4 接管）
scene.fog = new THREE.Fog(0x9db8d0, 1500, 4200);

const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.5, 8000);
camera.position.set(-1200, 750, 900);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.49;

// 光照基座（白昼够看即可；Task 4 改为昼夜驱动）
const hemi = new THREE.HemisphereLight(0xdfeaf5, 0x555b60, 0.9);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(-600, 900, -300);
scene.add(sun);

// ---- 全局状态与窗口接口 ----
const state = {
  buildingMeshes: [],       // bld_ 前缀网格（拾取集）
  buildingBoxes: [],        // {name, box:Box3}（Task 5 碰撞）
  matByName: new Map(),     // 材质名 → THREE.Material（Task 4 昼夜驱动）
  metaByNode: new Map(),    // bld_<id> → 元数据
  selected: null,           // {mesh, origMat, cloneMat}
};
window.__city = { buildings: 0, lamps: 0, roads: 0, water: 0 };

// ---- 信息卡 ----
const card = document.getElementById('infoCard');
const SRC_BADGE = { tag: '标签', levels: '层数×3', est: '估算' };

function fmt(n) { return n.toLocaleString('zh-CN', { maximumFractionDigits: 1 }); }

function showCard(nodeName) {
  const m = state.metaByNode.get(nodeName);
  if (!m) return;
  document.getElementById('icName').textContent = m.name || '未命名建筑';
  const rows = [
    ['高度', `${fmt(m.finalHeightM)} m`, SRC_BADGE[m.heightSrc] || m.heightSrc],
    ['占地面积', `${fmt(m.areaM2)} m²`, null],
    ['层数', m.levels == null ? '—' : fmt(m.levels), null],
    ['OSM id', String(m.osmId), null],
  ];
  document.getElementById('icRows').innerHTML = rows.map(([k, v, badge]) =>
    `<div class="row"><span>${k}</span><b>${v}${badge ? ` <span class="badge">${badge}</span>` : ''}</b></div>`
  ).join('');
  card.classList.add('show');
  highlight(nodeName, true);
}

function closeCard() {
  card.classList.remove('show');
  if (state.selected) highlight(state.selected.name, false);
}

function highlight(nodeName, on) {
  const mesh = state.buildingMeshes.find(m => m.name === nodeName);
  if (!mesh) return;
  if (on) {
    const orig = mesh.material;
    const clone = orig.clone();
    if (clone.emissive) {
      clone.emissive.setHex(0x4cc2ff);
      if ('emissiveIntensity' in clone) clone.emissiveIntensity = Math.max(clone.emissiveIntensity, 0.8);
    }
    mesh.material = clone;
    state.selected = { name: nodeName, mesh, origMat: orig, cloneMat: clone };
  } else if (state.selected && state.selected.name === nodeName) {
    state.selected.mesh.material = state.selected.origMat;
    state.selected.cloneMat.dispose();
    state.selected = null;
  }
}

document.getElementById('infoClose').addEventListener('click', closeCard);

// ---- 拾取 ----
const raycaster = new THREE.Raycaster();
const ndc = new THREE.Vector2();

function pickAt(clientX, clientY) {
  const rect = renderer.domElement.getBoundingClientRect();
  ndc.x = ((clientX - rect.left) / rect.width) * 2 - 1;
  ndc.y = -((clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(ndc, camera);
  const hits = raycaster.intersectObjects(state.buildingMeshes, false);
  return hits.length ? hits[0].object.name : null;
}

renderer.domElement.addEventListener('click', (e) => {
  const name = pickAt(e.clientX, e.clientY);
  if (name) showCard(name);
  else closeCard();
});

window.__pickBuildingAt = (x, y) => pickAt(x, y);

// ---- 加载城市 ----
const loadBar = document.getElementById('loadBar');
const loaderEl = document.getElementById('loader');

function setProgress(p) { if (loadBar) loadBar.style.width = `${Math.round(p * 100)}%`; }

new GLTFLoader().load(
  './assets/city.glb',
  (gltf) => {
    const city = gltf.scene;
    scene.add(city);

    city.updateMatrixWorld(true);
    city.traverse((o) => {
      if (!o.isMesh) return;
      if (o.name.startsWith('bld_')) {
        state.buildingMeshes.push(o);
        state.buildingBoxes.push({ name: o.name, box: new THREE.Box3().setFromObject(o) });
      }
      if (o.material && o.material.name) state.matByName.set(o.material.name, o.material);
    });
    let lamps = 0, roadsN = 0, waterN = 0;
    city.traverse((o) => {
      if (o.name.startsWith('lamp')) lamps++;
      else if (o.name === 'roads') roadsN++;
      else if (o.name === 'water') waterN++;
    });
    window.__city = { buildings: state.buildingMeshes.length, lamps, roads: roadsN, water: waterN };

    fetch('./assets/city_meta.json')
      .then(r => r.json())
      .then(meta => {
        for (const [name, m] of Object.entries(meta.buildings || {})) state.metaByNode.set(name, m);
        // 初始镜头：外滩上空看向陆家嘴（-Z 为北）
        const box = new THREE.Box3().setFromObject(city);
        const c = box.getCenter(new THREE.Vector3());
        controls.target.copy(c).setY(0);
        camera.position.set(c.x - 1150, 820, c.z + 760);
        controls.update();

        loaderEl.classList.add('hide');
        window.__cityReady = true;
      })
      .catch(err => { window.__errors.push('meta: ' + err); window.__cityReady = true; });
  },
  (ev) => { if (ev.total) setProgress(ev.loaded / ev.total); },
  (err) => {
    window.__errors.push('glb: ' + String(err));
    loaderEl.querySelector('div').textContent = '城市加载失败，请重试';
  },
);

// ---- 渲染循环 ----
renderer.setAnimationLoop(() => {
  controls.update();
  renderer.render(scene, camera);
});

window.addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
