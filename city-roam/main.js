// 城市虚拟漫游 — 主模块
// Task 3：glTF 加载 / 环视 / 点击信息卡（Task 4 昼夜、Task 5 控制模式在此基座上扩展）
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { applyFacade } from './city-facade.js';
import { startCityLife, updateCityLife, setCityLifeNight } from './city-life.js';
import { buildFurniture, updateFurniture } from './city-furniture.js';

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
  const mesh = state.buildingMeshes.find(m => m.name === nodeName || m.name.startsWith(nodeName));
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
  if (!hits.length) return null;
  let name = hits[0].object.name;
  // GLTFLoader 对多材质组 mesh 派生 name_1/name_2 子网格（顶盖基本体）：剥后缀回到元数据键
  if (!state.metaByNode.has(name) && /_\d+$/.test(name)) {
    const base = name.replace(/_\d+$/, '');
    if (state.metaByNode.has(base)) name = base;
  }
  return name;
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
    const uniqueBldNames = new Set();
    city.traverse((o) => {
      if (!o.isMesh) return;
      if (o.name.startsWith('bld_')) {
        state.buildingMeshes.push(o);
        // GLTFLoader 会把多材质组派生为 name_1/name_2；统计按 base name 去重
        uniqueBldNames.add(o.name.replace(/_\d+$/, ''));
        state.buildingBoxes.push({ name: o.name, box: new THREE.Box3().setFromObject(o) });
      }
      if (o.material && o.material.name) {
        if (o.material.name === 'water') {
          // 水面与地面在远距离深度精度下 z-fighting：深度偏移让水面稳定取胜（全距离生效）
          o.material.polygonOffset = true;
          o.material.polygonOffsetFactor = -2;
          o.material.polygonOffsetUnits = -4;
        }
        state.matByName.set(o.material.name, o.material);
      }
    });
    applyFacade(state.matByName, state.buildingMeshes);
    let lamps = 0, roadsN = 0, waterN = 0;
    city.traverse((o) => {
      if (o.name.startsWith('lamp')) lamps++;
      else if (o.name === 'roads') roadsN++;
      else if (o.name === 'water') waterN++;
    });
    window.__city = { buildings: uniqueBldNames.size, lamps, roads: roadsN, water: waterN };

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

    // V2：交通与行人（city.json 道路网 + 建筑盒剔除）
    fetch('./assets/data/city.json')
      .then(r => r.json())
      .then(cityData => {
        startCityLife(cityData.roads || [], state.buildingBoxes, scene);
        buildFurniture(cityData, cityData.roads || [], scene);
      })
      .catch(err => window.__errors.push('life: ' + err));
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
  for (const name of ['glass', 'concrete']) {                      // 两种立面材质同步昼夜驱动
    const m = state.matByName.get(name);
    if (m && 'emissiveIntensity' in m) m.emissiveIntensity = 0.04 + 0.66 * lampI;
  }
  if (lamphead && 'emissiveIntensity' in lamphead) lamphead.emissiveIntensity = 2.0 * lampI;
  setCityLifeNight(lampI > 0.5);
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

// ---- 控制模式（Task 5）：F 第一人称 / P 夜景巡航 / Esc 退出 ----
const hint = document.getElementById('modeHint');
const fp = { active: false, keys: {}, dragging: false, lastX: 0, lastY: 0, saved: null, lookEuler: new THREE.Euler(0, 0, 0, 'YXZ') };
const cruise = { active: false, elapsed: 0, dur: 45, savedTime: 0.5, savedPaused: false, savedCam: null, savedTarget: null, curve: null };

Object.defineProperty(window, '__fpActive', { get: () => fp.active });
Object.defineProperty(window, '__cruiseActive', { get: () => cruise.active });

const _fwd = new THREE.Vector3(), _right = new THREE.Vector3(), _move = new THREE.Vector3(), _UP = new THREE.Vector3(0, 1, 0);

function blockedAt(x, z) {
  for (const { box } of state.buildingBoxes) {
    if (box.max.y < 2.0) continue;
    if (x > box.min.x - 0.5 && x < box.max.x + 0.5 && z > box.min.z - 0.5 && z < box.max.z + 0.5) return true;
  }
  return false;
}

function enterFP() {
  if (cruise.active) stopCruise();
  if (fp.active) return;
  fp.saved = { cam: camera.position.clone(), target: controls.target.clone() };
  let px = camera.position.x, pz = camera.position.z;
  if (blockedAt(px, pz)) {                      // 出生点卡楼：螺旋外推找空位
    outer: for (let d = 2; d <= 300; d += 2) {
      for (let a = 0; a < Math.PI * 2; a += Math.PI / 8) {
        const x = px + Math.cos(a) * d, z = pz + Math.sin(a) * d;
        if (!blockedAt(x, z)) { px = x; pz = z; break outer; }
      }
    }
  }
  camera.position.set(px, 1.7, pz);
  controls.enabled = false;
  fp.active = true;
  try {
    const pl = renderer.domElement.requestPointerLock?.();   // 自动化/无手势环境会拒绝 → 降级拖拽环视
    if (pl && typeof pl.catch === 'function') pl.catch(() => {});
  } catch (_) { /* 同上 */ }
  hint.textContent = '第一人称：WASD 移动 · 鼠标环视（指针锁定失败时按住拖拽） · Esc 退出';
}

function exitFP() {
  if (!fp.active) return;
  if (document.pointerLockElement) document.exitPointerLock?.();
  fp.active = false;
  fp.keys = {};
  camera.position.copy(fp.saved.cam);
  controls.target.copy(fp.saved.target);
  controls.enabled = true;
  controls.update();
  hint.textContent = '拖拽环视 · 滚轮缩放 · 点击建筑查看信息 · F 第一人称 / P 夜景巡航';
}

function startCruise() {
  if (cruise.active) return;
  if (fp.active) exitFP();
  cruise.savedTime = state.dayTime;
  cruise.savedPaused = state.dayPaused;
  cruise.savedCam = camera.position.clone();
  cruise.savedTarget = controls.target.clone();
  if (!cruise.curve) {
    cruise.curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-310, 55, 340), new THREE.Vector3(-320, 60, 0), new THREE.Vector3(-310, 62, -380),
      new THREE.Vector3(-140, 95, -620), new THREE.Vector3(320, 150, -560),
      new THREE.Vector3(760, 230, -430), new THREE.Vector3(950, 200, -40), new THREE.Vector3(640, 150, 280),
      new THREE.Vector3(120, 80, 430),
    ], true, 'catmullrom', 0.5);
  }
  cruise.elapsed = 0;
  state.dayPaused = true;                       // 暂停自动昼夜
  window.__setDayTime(0.02);                    // 强制夜间
  controls.enabled = false;
  cruise.active = true;
  hint.textContent = '夜景巡航中 · 任意键/点击退出';
}

function stopCruise() {
  if (!cruise.active) return;
  cruise.active = false;
  window.__setDayTime(cruise.savedTime);        // 恢复时段
  state.dayPaused = cruise.savedPaused;         // 恢复循环
  timePause.textContent = state.dayPaused ? '▶' : '⏸';
  camera.position.copy(cruise.savedCam);
  controls.target.copy(cruise.savedTarget);
  controls.enabled = true;
  controls.update();
  hint.textContent = '拖拽环视 · 滚轮缩放 · 点击建筑查看信息 · F 第一人称 / P 夜景巡航';
}

window.__enterFP = enterFP;
window.__exitFP = exitFP;
window.__startCruise = startCruise;
window.__stopCruise = stopCruise;

window.addEventListener('keydown', (e) => {
  if (cruise.active) { if (!e.repeat) stopCruise(); return; }      // 任意键退出巡航
  if (e.key === 'f' || e.key === 'F') { fp.active ? exitFP() : enterFP(); return; }
  if (e.key === 'p' || e.key === 'P') { startCruise(); return; }
  if (e.key === 'Escape') { if (fp.active) exitFP(); return; }
  fp.keys[e.code] = true;
});
window.addEventListener('keyup', (e) => { fp.keys[e.code] = false; });

renderer.domElement.addEventListener('mousedown', (e) => {
  if (cruise.active) { stopCruise(); return; }
  if (fp.active && document.pointerLockElement !== renderer.domElement) {
    fp.dragging = true; fp.lastX = e.clientX; fp.lastY = e.clientY;
  }
});
window.addEventListener('mouseup', () => { fp.dragging = false; });
window.addEventListener('mousemove', (e) => {
  if (!fp.active) return;
  if (document.pointerLockElement === renderer.domElement) {
    lookBy(e.movementX, e.movementY);
  } else if (fp.dragging) {
    lookBy((e.clientX - fp.lastX) * 1.6, (e.clientY - fp.lastY) * 1.6);
    fp.lastX = e.clientX; fp.lastY = e.clientY;
  }
});

function lookBy(dx, dy) {
  fp.lookEuler.setFromQuaternion(camera.quaternion);
  fp.lookEuler.y -= dx * 0.0022;
  fp.lookEuler.x = THREE.MathUtils.clamp(fp.lookEuler.x - dy * 0.0022, -1.45, 1.45);
  camera.quaternion.setFromEuler(fp.lookEuler);
}

function updateFP(dtSec) {
  _move.set(0, 0, 0);
  camera.getWorldDirection(_fwd); _fwd.y = 0;
  if (_fwd.lengthSq() < 1e-8) _fwd.set(0, 0, -1); else _fwd.normalize();
  _right.crossVectors(_fwd, _UP);               // fwd × up = 相机右侧（验证：面朝 -Z 时得 +X）
  if (fp.keys['KeyW']) _move.add(_fwd);
  if (fp.keys['KeyS']) _move.sub(_fwd);
  if (fp.keys['KeyD']) _move.add(_right);
  if (fp.keys['KeyA']) _move.sub(_right);
  if (_move.lengthSq() > 0) {
    _move.normalize().multiplyScalar(6 * dtSec);
    const p = camera.position;
    const nx = p.x + _move.x, nz = p.z + _move.z;
    if (!blockedAt(nx, nz)) { p.x = nx; p.z = nz; }
    else if (!blockedAt(nx, p.z)) p.x = nx;      // 滑墙：仅 X
    else if (!blockedAt(p.x, nz)) p.z = nz;      // 滑墙：仅 Z
  }
  camera.position.y = 1.7;
}

function updateCruise(dtSec) {
  cruise.elapsed += dtSec;
  const u = (cruise.elapsed / cruise.dur) % 1;
  const pos = cruise.curve.getPointAt(u);
  const ahead = cruise.curve.getPointAt((u + 0.02) % 1);
  camera.position.copy(pos);
  camera.lookAt(ahead);
}

// ---- 渲染循环（可见=rAF 全速；后台=1Hz 兜底 + 按需渲染 __renderOnce） ----
let _last = performance.now();
let _rafAlive = 0;
function frame(now) {
  const raw = Math.min((now - _last) / 1000, 2.0);  // 后台兜底帧按真实步长驱动移动/巡航
  const dt = Math.min(raw, 0.1);                    // 昼夜循环仍钳制，防时间跳变
  _last = now;
  if (!state.dayPaused && !state.cruiseActive) {
    state.dayTime = (state.dayTime + dt / DAY_LEN) % 1;
    applyDayNight();
    syncTimeUI();
  }
  if (fp.active) updateFP(raw);
  if (cruise.active) updateCruise(raw);
  updateCityLife(raw);
  updateFurniture(raw);
  if (fp.active || cruise.active) {
    renderer.render(scene, camera);   // 控制模式下直接渲染（OrbitControls 关闭）
    return;
  }
  controls.update();
  renderer.render(scene, camera);
}
renderer.setAnimationLoop((now) => { _rafAlive = performance.now(); frame(now ?? performance.now()); });
setInterval(() => {                                  // 后台兜底：rAF 冻结时 1Hz 续渲染
  if (performance.now() - _rafAlive > 2000) frame(performance.now());
}, 1000);
window.__renderOnce = () => frame(performance.now());
window.__metaCount = () => state.metaByNode.size;
window.__glassState = () => {
  const g = state.matByName.get('glass');
  return { ei: g.emissiveIntensity, hasEmMap: !!g.emissiveMap, hasMap: !!g.map, emHex: g.emissive.getHexString(), colorHex: g.color.getHexString() };
};
window.__insideBuilding = (x, z) => blockedAt(x, z);   // 调试读回：与移动共用同一阻挡判定
window.__setNodeVisible = (prefix, visible) => {        // 调试：按名称前缀显隐节点
  let n = 0;
  scene.traverse((o) => { if (o.name.startsWith(prefix)) { o.visible = visible; n++; } });
  return n;
};
window.__scanNaN = () => {                              // 诊断：找 position 含 NaN 的网格（含实例矩阵）
  const bad = [];
  scene.traverse((o) => {
    const p = o.geometry?.attributes?.position;
    if (p) {
      let idx = -1, cnt = 0;
      for (let i = 0; i < p.count; i++) {
        if (Number.isNaN(p.getX(i)) || Number.isNaN(p.getY(i)) || Number.isNaN(p.getZ(i))) { if (idx < 0) idx = i; cnt++; }
      }
      if (idx >= 0) bad.push({ name: o.name || o.type, firstNaN: idx, nanCount: cnt, verts: p.count, instanced: o.isInstancedMesh === true });
    }
    if (o.isInstancedMesh) {
      const m = o.instanceMatrix.array;
      let badMat = 0;
      for (let i = 0; i < m.length; i++) if (Number.isNaN(m[i])) badMat++;
      if (badMat) bad.push({ name: o.name || o.type, instanceMatrixNaN: badMat });
    }
  });
  return bad;
};
window.__camInfo = () => ({
  pos: camera.position.toArray(),
  look: camera.getWorldDirection(new THREE.Vector3()).toArray(),
});

applyDayNight();
syncTimeUI();

window.addEventListener('resize', () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
