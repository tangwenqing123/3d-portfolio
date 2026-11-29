// city-life.js — 交通与行人（Task V2-3）
// InstancedMesh + instanceColor；帧循环零对象分配（复用临时向量）。
// 车辆只在有沥青路面的 4 等级行驶；行人含 residential（宽按 5m）；含建筑段不生成（台账 Ruling）。
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const SPEED = { trunk: 14, primary: 12, secondary: 8, tertiary: 6 };
const WIDTH = { trunk: 12, primary: 10, secondary: 8, tertiary: 6, residential: 5 };
const CAR_CLASSES = ['trunk', 'primary', 'secondary', 'tertiary'];
const PED_CLASSES = ['trunk', 'primary', 'secondary', 'tertiary', 'residential'];
const EXPAND = 0.8;

const state = {
  cars: null, carCount: 0, carStates: [],
  peds: null, pedCount: 0, pedStates: [],
  nightMat: null, dayMat: null,
  _v1: new THREE.Vector3(), _v2: new THREE.Vector3(),
};

function insideBuilding(x, z, boxes) {
  for (const { box } of boxes) {
    if (box.max.y < 1.5) continue;
    if (x > box.min.x - EXPAND && x < box.max.x + EXPAND && z > box.min.z - EXPAND && z < box.max.z + EXPAND) return true;
  }
  return false;
}

// 折线按"穿越建筑段"切断成子路径（Review Focus #3）：段内每 ~8m 采样，任一点入建筑即整段视为阻断
function segBlocked(a, b, boxes) {
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const steps = Math.max(1, Math.ceil(L / 8));
  for (let s = 0; s <= steps; s++) {
    const t = s / steps;
    if (insideBuilding(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, boxes)) return true;
  }
  return false;
}

function splitPaths(points, boxes) {
  const subs = [[points[0]]];
  for (let i = 0; i < points.length - 1; i++) {
    const a = points[i], b = points[i + 1];
    if (segBlocked(a, b, boxes)) {
      if (subs[subs.length - 1].length > 1) subs.push([b]);
      else subs[subs.length - 1] = [b];
    } else {
      subs[subs.length - 1].push(b);
    }
  }
  // 端点修剪：切断点本身可能落在建筑外扩区内，首尾向内收缩直至脱离
  for (const s of subs) {
    while (s.length > 2 && insideBuilding(s[0][0], s[0][1], boxes)) s.shift();
    while (s.length > 2 && insideBuilding(s[s.length - 1][0], s[s.length - 1][1], boxes)) s.pop();
  }
  return subs.filter(s => s.length >= 2);
}

// 折线横向偏移（顶点 miter 平滑）
function offsetPolyline(pts, off) {
  const n = [];
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i];
    let nx = 0, ny = 0, k = 0;
    if (i > 0) {
      const q = pts[i - 1], dx = p[0] - q[0], dy = p[1] - q[1], L = Math.hypot(dx, dy) || 1;
      nx += -dy / L; ny += dx / L; k++;
    }
    if (i < pts.length - 1) {
      const q = pts[i + 1], dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy) || 1;
      nx += -dy / L; ny += dx / L; k++;
    }
    if (k === 0) { nx = 1; ny = 0; k = 1; }
    n.push([p[0] + (nx / k) * off, p[1] + (ny / k) * off]);
  }
  return n;
}

// 子路径 → 可采样路径 {v2 点列, cum 累计弧长, total, cls 道路等级}
function toPath(pts, cls) {
  const v = pts.map(p => new THREE.Vector2(p[0], p[1]));
  const cum = [0];
  for (let i = 1; i < v.length; i++) cum.push(cum[i - 1] + v[i].distanceTo(v[i - 1]));
  return { v, cum, total: cum[cum.length - 1], cls };
}

function pointAt(path, dist, out) {
  const d = ((dist % path.total) + path.total) % path.total;
  let i = 0;
  while (i < path.cum.length - 2 && path.cum[i + 1] < d) i++;
  const t = (d - path.cum[i]) / Math.max(path.cum[i + 1] - path.cum[i], 1e-6);
  out.copy(path.v[i]).lerp(path.v[i + 1], THREE.MathUtils.clamp(t, 0, 1));
  return out;
}

function carGeometry() {
  const body = new THREE.BoxGeometry(1.9, 0.85, 4.4); body.translate(0, 0.65, 0);
  const cabin = new THREE.BoxGeometry(1.6, 0.7, 2.0); cabin.translate(0, 1.35, -0.3);
  return mergeGeometries([body, cabin]);
}

export function startCityLife(roads, buildingBoxes, scene) {
  // ---------- 路径预构建（入口即转换坐标：城市 y=北 → three.js Z=-北） ----------
  const carPaths = [], pedPaths = [];
  for (const r of roads) {
    const cls = r.class, w = WIDTH[cls] ?? 5;
    const pts = r.points.map(p => [p[0], -p[1]]);
    for (const sub of splitPaths(pts, buildingBoxes)) {
      if (sub.length < 2) continue;
      if (CAR_CLASSES.includes(cls)) {
        const lane = Math.max(w / 2 - 1.1, 1.0);
        // 终审修复补充：剔除检测必须针对偏移后的车道线本身（中线干净≠车道干净）
        for (const off of [lane, -lane]) {
          for (const laneSub of splitPaths(offsetPolyline(sub, off), buildingBoxes)) {
            if (laneSub.length >= 2) carPaths.push(toPath(laneSub, cls));
          }
        }
      }
      if (PED_CLASSES.includes(cls)) {
        const sw = w / 2 + 1.2;
        for (const off of [sw, -sw]) {
          for (const pedSub of splitPaths(offsetPolyline(sub, off), buildingBoxes)) {
            if (pedSub.length >= 2) pedPaths.push(toPath(pedSub, cls));
          }
        }
      }
    }
  }
  const carLaneTotal = carPaths.reduce((s, p) => s + p.total, 0);
  // 短桩路径过滤：切断产生的小环会让车原地打转
  const carPathsOk = carPaths.filter(p => p.total >= 60);
  const pedPathsOk = pedPaths.filter(p => p.total >= 30);

  // ---------- 车辆 ----------
  state.dayMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5, metalness: 0.3 });
  state.nightMat = new THREE.MeshStandardMaterial({
    color: 0x202830, roughness: 0.4, metalness: 0.3,
    emissive: 0xfff2c8, emissiveIntensity: 1.6,
  });
  const carCount = Math.max(80, Math.min(260, Math.round(carLaneTotal / 1000 * 2.2)));
  state.carCount = carCount;
  state.cars = new THREE.InstancedMesh(carGeometry(), state.dayMat, carCount);
  state.cars.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const carColors = [0xc8443c, 0x3c66c8, 0xe8e8ea, 0x2e2e34, 0xd8b13c, 0x4c8f4c];
  state.carStates = [];
  const dummy = new THREE.Object3D();
  for (let i = 0; i < carCount; i++) {
    const path = carPathsOk[Math.floor(Math.random() * carPathsOk.length)];
    const dir = Math.random() < 0.5 ? 1 : -1;
    state.carStates.push({
      path, dist: Math.random() * path.total, dir,
      speed: (SPEED[path.cls] ?? 8) * (0.85 + Math.random() * 0.3),   // 终审 #3：按所绑道路等级限速
    });
    dummy.position.set(0, -50, 0); dummy.updateMatrix();
    state.cars.setMatrixAt(i, dummy.matrix);
    state.cars.setColorAt(i, new THREE.Color(carColors[i % carColors.length]));
  }
  scene.add(state.cars);

  // ---------- 行人 ----------
  const pedCount = Math.min(320, Math.max(200, Math.round(pedPaths.reduce((s, p) => s + p.total, 0) / 900)));
  state.pedCount = pedCount;
  const pedGeo = new THREE.CapsuleGeometry(0.26, 1.05, 3, 8); pedGeo.translate(0, 0.85, 0);
  state.peds = new THREE.InstancedMesh(pedGeo, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9 }), pedCount);
  state.peds.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const pedColors = [0xc94f4f, 0x4f74c9, 0x4fc98a, 0xc9a44f, 0x9a5fc9, 0xdadade, 0x555c66];
  state.pedStates = [];
  for (let i = 0; i < pedCount; i++) {
    const path = pedPathsOk[Math.floor(Math.random() * pedPathsOk.length)];
    state.pedStates.push({
      path, dist: Math.random() * path.total, dir: Math.random() < 0.5 ? 1 : -1,
      speed: 1.2 + Math.random() * 0.4,
    });
    dummy.position.set(0, -50, 0); dummy.updateMatrix();
    state.peds.setMatrixAt(i, dummy.matrix);
    state.peds.setColorAt(i, new THREE.Color(pedColors[i % pedColors.length]));
  }
  scene.add(state.peds);

  window.__cityLife = { cars: carCount, peds: pedCount };
  window.__lifeProbe = (i) => {
    const st = state.carStates[i % state.carStates.length];
    pointAt(st.path, st.dist * st.dir, state._v1);
    return { pos: [state._v1.x, 0, state._v1.y] };
  };
  window.__carNightMode = () => state.cars.material === state.nightMat;   // 调试读回（验收 A4）
  window.__pedProbe = (i) => {
    const st = state.pedStates[i % state.pedStates.length];
    pointAt(st.path, st.dist * st.dir, state._v1);
    return { pos: [state._v1.x, 0, state._v1.y] };
  };
}

export function updateCityLife(dt) {
  if (!state.cars) return;
  const dummy = new THREE.Object3D();
  const _prev = new THREE.Vector2();
  for (let i = 0; i < state.carCount; i++) {
    const st = state.carStates[i];
    pointAt(st.path, st.dist * st.dir, state._v1);
    st.dist += st.speed * dt;
    pointAt(st.path, st.dist * st.dir, state._v2);
    dummy.position.set(state._v2.x, 0.02, state._v2.y);
    // 终审 #2：lookAt 使 +Z 指向目标（车头=+Z）；不得再乘 dir，否则对向车道全部倒行
    dummy.lookAt(state._v2.x + (state._v2.x - state._v1.x) * 10, 0.02, state._v2.y + (state._v2.y - state._v1.y) * 10);
    dummy.updateMatrix();
    state.cars.setMatrixAt(i, dummy.matrix);
  }
  state.cars.instanceMatrix.needsUpdate = true;
  for (let i = 0; i < state.pedCount; i++) {
    const st = state.pedStates[i];
    st.dist += st.speed * dt;
    pointAt(st.path, st.dist * st.dir, state._v2);
    dummy.position.set(state._v2.x, 0, state._v2.y);
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    state.peds.setMatrixAt(i, dummy.matrix);
  }
  state.peds.instanceMatrix.needsUpdate = true;
}

export function setCityLifeNight(isNight) {
  if (!state.cars) return;
  state.cars.material = isNight ? state.nightMat : state.dayMat;
}
