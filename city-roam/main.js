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
scene.fog = new THREE.Fog(0x9db8d0, 1800, 5600);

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
window.__camSet = (px, py, pz, tx, ty, tz) => {
  camera.position.set(px, py, pz);
  controls.target.set(tx, ty, tz);
  controls.update();
};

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
        // 初始镜头：西南侧高空俯瞰全城，看向陆家嘴（-Z 为北）
        const box = new THREE.Box3().setFromObject(city);
        const c = box.getCenter(new THREE.Vector3());
        controls.target.copy(c).setY(0);
        camera.position.set(c.x - 2100, 1500, c.z + 1900);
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

// ---- 昼夜循环（Task 4）：t∈[0,1)，0=午夜 0.5=正午；唯一时间来源 ----
const DAY_LEN = 60;                       // 60s/圈
const skyNight = new THREE.Color(0x0a1226);
const skyDay = new THREE.Color(0x9db8d0);
const skyDawn = new THREE.Color(0xe08a4a);
const _sky = new THREE.Color();

state.dayTime = 0.5;
state.dayPaused = false;
state.cruiseActive = false;               // Task 5 占位：巡航期间暂停自动循环

function applyDayNight() {
  const t = state.dayTime;
  const elev = Math.sin((t - 0.25) * Math.PI * 2) * 1.0;          // 高度角 [-1,1]，日出=0.25/0.75
  const az = t * Math.PI * 2;
  const R = 2000;
  sun.position.set(Math.cos(az) * R * Math.sqrt(1 - elev * elev), elev * R, Math.sin(az) * R * Math.sqrt(1 - elev * elev));
  const dayF = THREE.MathUtils.clamp(elev / 0.35, 0, 1);          // 0 夜 → 1 昼
  const dawnF = THREE.MathUtils.clamp(1 - Math.abs(elev) / 0.18, 0, 1);

  _sky.copy(skyNight).lerp(skyDay, dayF).lerp(skyDawn, dawnF * 0.55);
  scene.background = _sky;
  scene.fog.color.copy(_sky);

  sun.intensity = 0.05 + 1.6 * dayF;
  hemi.intensity = 0.22 + 0.68 * dayF;

  const lampI = 1 - dayF;                                          // 夜间点亮
  const lamphead = state.matByName.get('lamphead');
  const glass = state.matByName.get('glass');
  if (lamphead && 'emissiveIntensity' in lamphead) lamphead.emissiveIntensity = 2.0 * lampI;
  if (glass && 'emissiveIntensity' in glass) glass.emissiveIntensity = 0.15 + 0.55 * lampI;
}

window.__setDayTime = (t) => {
  state.dayTime = ((t % 1) + 1) % 1;
  applyDayNight();
  syncTimeUI();
};
window.__getDayTime = () => state.dayTime;
window.__dayState = () => ({
  sun: sun.intensity,
  sky: scene.background.getHexString(),
  fog: scene.fog.color.getHexString(),
  lamp: state.matByName.get('lamphead')?.emissiveIntensity ?? null,
  glass: state.matByName.get('glass')?.emissiveIntensity ?? null,
});

const timeSlider = document.getElementById('timeSlider');
const timeLabel = document.getElementById('timeLabel');
const timePause = document.getElementById('timePause');

function clockText(t) {
  const mins = Math.round(t * 24 * 60) % (24 * 60);
  return `${String(Math.floor(mins / 60)).padStart(2, '0')}:${String(mins % 60).padStart(2, '0')}`;
}
function syncTimeUI() {
  timeSlider.value = String(state.dayTime);
  timeLabel.textContent = clockText(state.dayTime);
}
timeSlider.addEventListener('input', () => {
  state.dayPaused = true;
  timePause.textContent = '▶';
  window.__setDayTime(parseFloat(timeSlider.value));
});
timePause.addEventListener('click', () => {
  state.dayPaused = !state.dayPaused;
  timePause.textContent = state.dayPaused ? '▶' : '⏸';
});

// ---- 渲染循环（可见=rAF 全速；后台=1Hz 兜底 + 按需渲染 __renderOnce） ----
let _last = performance.now();
let _rafAlive = 0;
function frame(now) {
  const dt = Math.min((now - _last) / 1000, 0.1);   // 标签页冻结恢复时防止时间跳变
  _last = now;
  if (!state.dayPaused && !state.cruiseActive) {
    state.dayTime = (state.dayTime + dt / DAY_LEN) % 1;
    applyDayNight();
    syncTimeUI();
  }
  controls.update();
  renderer.render(scene, camera);
}
renderer.setAnimationLoop((now) => { _rafAlive = performance.now(); frame(now ?? performance.now()); });
setInterval(() => {                                  // 后台兜底：rAF 冻结时 1Hz 续渲染
  if (performance.now() - _rafAlive > 2000) frame(performance.now());
}, 1000);
window.__renderOnce = () => frame(performance.now());

applyDayNight();
syncTimeUI();

window.addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
