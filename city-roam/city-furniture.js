// city-furniture.js — 街道家具（Task V2-4）：斑马线 / 红绿灯 / 公交站
// 全部页面端程序化生成，坐标来自 city.json 真实数据（signals/busStops）与道路网交叉探测。
// 红绿灯 real-only（实测 134 个 traffic_signals，无合成兜底——台账 Ruling）。
import * as THREE from 'three';

// 手写几何合并（绕开 mergeGeometries：实测其输出对本案出现全 NaN，根因未明——台账记录）
function mergeSimple(geos) {
  let vc = 0;
  const parts = geos.map(g => (g.index ? g.toNonIndexed() : g));
  for (const ng of parts) vc += ng.attributes.position.count;
  const pos = new Float32Array(vc * 3), nor = new Float32Array(vc * 3), uv = new Float32Array(vc * 2);
  let o = 0;
  for (const ng of parts) {
    pos.set(ng.attributes.position.array, o * 3);
    nor.set(ng.attributes.normal.array, o * 3);
    if (ng.attributes.uv) uv.set(ng.attributes.uv.array, o * 2);
    o += ng.attributes.position.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return g;
}

const CROSS_CLASSES = ['trunk', 'primary'];
const state = { lightMesh: null, phases: [], elapsed: 0 };

// ---------- 2D 线段求交 ----------
function segIntersect(a1, a2, b1, b2) {
  const d1x = a2[0] - a1[0], d1y = a2[1] - a1[1];
  const d2x = b2[0] - b1[0], d2y = b2[1] - b1[1];
  const den = d1x * d2y - d1y * d2x;
  if (Math.abs(den) < 1e-9) return null;
  const t = ((b1[0] - a1[0]) * d2y - (b1[1] - a1[1]) * d2x) / den;
  const u = ((b1[0] - a1[0]) * d1y - (b1[1] - a1[1]) * d1x) / den;
  if (!Number.isFinite(t) || !Number.isFinite(u)) return null;               // 平行共线 0/0=NaN 穿透守卫
  if (t < -1e-6 || t > 1 + 1e-6 || u < -1e-6 || u > 1 + 1e-6) return null;   // 允许丁字/转角（端点相接）
  const x = a1[0] + t * d1x, y = a1[1] + t * d1y;
  return { x, y, t, u, d1: [d1x, d1y], d2: [d2x, d2y] };
}

function detectCrossings(roads) {
  const mains = roads.filter(r => CROSS_CLASSES.includes(r.class));
  const found = [];
  for (let i = 0; i < mains.length; i++) {
    for (let j = i + 1; j < mains.length; j++) {
      const A = mains[i], B = mains[j];
      for (let a = 0; a < A.points.length - 1; a++) {
        for (let b = 0; b < B.points.length - 1; b++) {
          const hit = segIntersect(A.points[a], A.points[a + 1], B.points[b], B.points[b + 1]);
          if (!hit) continue;
          const la = Math.hypot(hit.d1[0], hit.d1[1]), lb = Math.hypot(hit.d2[0], hit.d2[1]);
          const cos = (hit.d1[0] * hit.d2[0] + hit.d1[1] * hit.d2[1]) / (la * lb);
          if (Math.abs(cos) > 0.87) continue;                       // 夹角 <30° 不算路口
          found.push({
            x: hit.x, y: hit.y,
            dirA: [hit.d1[0] / la, hit.d1[1] / la], dirB: [hit.d2[0] / lb, hit.d2[1] / lb],
            wA: A.class === 'trunk' ? 12 : 10, wB: B.class === 'trunk' ? 12 : 10,
          });
        }
      }
    }
  }
  // 去重：<18m 的交点合并
  const out = [];
  for (const f of found) {
    if (!out.some(o => Math.hypot(o.x - f.x, o.y - f.y) < 18)) out.push(f);
    if (out.length >= 40) break;
  }
  return out;
}

// 白条带几何（一次合并）：across A（行人穿 A，条纹沿 dirA 排列于 dirB 轴）
function pushCrosswalk(geos, cross, along, across, roadW) {
  const cz = -cross.y;                     // 城市 y=北 → three.js Z=-北（此前的漏转换正是 NaN 根因）
  const dirL = new THREE.Vector3(along[0], 0, -along[1]).normalize();
  const dirC = new THREE.Vector3(across[0], 0, -across[1]).normalize();
  const lanes = Math.max(3, Math.round((roadW * 0.82) / 1.1));
  for (let k = 0; k < lanes; k++) {
    // 终审 #4：局部 Z 对齐车行方向 → 长边 2.3m 必须在 Z（沿 dirL），0.55 宽在堆叠轴
    const bar = new THREE.BoxGeometry(0.55, 0.03, 2.3);
    const offC = (k - (lanes - 1) / 2) * 1.15;
    const m = new THREE.Matrix4()
      .makeRotationY(Math.atan2(dirL.x, dirL.z))
      .setPosition(cross.x + dirC.x * offC, 0.06, cz + dirC.z * offC);
    bar.applyMatrix4(m);
    const pos = bar.attributes.position;
    let bad = false;
    for (let i = 0; i < pos.count; i++) if (Number.isNaN(pos.getX(i))) { bad = true; break; }
    if (bad) {
      console.warn('cw NaN bar:', JSON.stringify({ cross, along, across, roadW, k }));
      continue;                                  // 跳过坏条带（装饰件，宁缺毋滥）
    }
    geos.push(bar);
  }
}

function pushBusStop(geos, stop) {
  const parts = [];
  const roof = new THREE.BoxGeometry(2.8, 0.12, 1.5); roof.translate(0, 2.7, 0); parts.push(roof);
  const p1 = new THREE.CylinderGeometry(0.06, 0.06, 2.7, 6); p1.translate(-1.2, 1.35, 0); parts.push(p1);
  const p2 = new THREE.CylinderGeometry(0.06, 0.06, 2.7, 6); p2.translate(1.2, 1.35, 0); parts.push(p2);
  const sign = new THREE.BoxGeometry(0.5, 0.7, 0.08); sign.translate(1.45, 2.2, 0); parts.push(sign);
  for (const g of parts) {
    g.applyMatrix4(new THREE.Matrix4().setPosition(stop.x, 0, -stop.y));
    geos.push(g);
  }
}

export function buildFurniture(city, roads, scene) {
  window.__furniture = window.__furniture || { crosswalks: 0, lights: 0, stops: 0 };
  const crossings = detectCrossings(roads);

  // ---------- 斑马线（单网格合并） ----------
  const cwGeos = [];
  for (const c of crossings) {
    pushCrosswalk(cwGeos, c, c.dirA, c.dirB, c.wA);
    pushCrosswalk(cwGeos, c, c.dirB, c.dirA, c.wB);
  }
  let crosswalkCount = 0;
  if (cwGeos.length) {
    const mesh = new THREE.Mesh(mergeSimple(cwGeos),
      new THREE.MeshStandardMaterial({ color: 0xd8d8d2, roughness: 0.9 }));
    mesh.name = 'crosswalks';
    scene.add(mesh);
    crosswalkCount = crossings.length;
  }

  // ---------- 红绿灯（真实 signals 点位；杆合并 + 灯头实例化三态循环） ----------
  const poleGeos = [];
  const headPos = [];
  for (const s of city.signals || []) {
    const pole = new THREE.CylinderGeometry(0.09, 0.12, 5.4, 6);
    pole.translate(0, 2.7, 0);
    pole.applyMatrix4(new THREE.Matrix4().setPosition(s.x, 0, -s.y));
    poleGeos.push(pole);
    headPos.push([s.x, 5.5, -s.y]);
  }
  if (poleGeos.length) {
    const poleMesh = new THREE.Mesh(mergeSimple(poleGeos),
      new THREE.MeshStandardMaterial({ color: 0x1c2126, roughness: 0.7 }));
    poleMesh.name = 'lightpoles';
    scene.add(poleMesh);
    const headGeo = new THREE.SphereGeometry(0.32, 10, 8);
    state.lightMesh = new THREE.InstancedMesh(headGeo,
      new THREE.MeshBasicMaterial({ color: 0xffffff }), headPos.length);   // Basic：夜间也鲜亮
    state.lightMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const dummy = new THREE.Object3D();
    state.phases = headPos.map((p, i) => ({ pos: p, phase: (i * 0.618) % 1 }));
    headPos.forEach((p, i) => {
      dummy.position.set(p[0], p[1], p[2]); dummy.updateMatrix();
      state.lightMesh.setMatrixAt(i, dummy.matrix);
    });
    state.lightMesh.instanceMatrix.needsUpdate = true;
    scene.add(state.lightMesh);
  }

  // ---------- 公交站（单网格合并） ----------
  const stopGeos = [];
  for (const s of city.busStops || []) pushBusStop(stopGeos, s);
  if (stopGeos.length) {
    const stopMesh = new THREE.Mesh(mergeSimple(stopGeos),
      new THREE.MeshStandardMaterial({ color: 0x3a4750, roughness: 0.6, metalness: 0.3 }));
    stopMesh.name = 'busstops';
    scene.add(stopMesh);
  }

  // ---------- 行道树（真实 natural=tree 优先；<200 则沿次干道程序化补植，README 注明） ----------
  const treePos = (city.trees || []).map(t => [t.x, -t.y]);
  if (treePos.length < 200) {
    for (const r of roads) {
      if (r.class !== 'secondary' && r.class !== 'tertiary') continue;
      const w = (r.class === 'secondary' ? 8 : 6) / 2 + 2.5;
      let acc = 0, side = 1;
      for (let i = 0; i < r.points.length - 1; i++) {
        const p1 = r.points[i], p2 = r.points[i + 1];
        const segL = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
        if (segL < 1e-6) continue;
        const dx = (p2[0] - p1[0]) / segL, dy = (p2[1] - p1[1]) / segL;
        const nx = -dy, ny = dx;
        let t = (45 - (acc % 45)) % 45;
        while (t <= segL) {
          const x = p1[0] + dx * t + nx * w * side, y = p1[1] + dy * t + ny * w * side;
          treePos.push([x, -y]);
          side = -side;
          t += 45;
        }
        acc += segL;
      }
      if (treePos.length >= 650) break;
    }
  }
  if (treePos.length) {
    const trunkG = new THREE.CylinderGeometry(0.14, 0.18, 2.2, 6); trunkG.translate(0, 1.1, 0);
    const crownG = new THREE.ConeGeometry(1.5, 3.4, 7); crownG.translate(0, 3.6, 0);
    const tree = mergeSimple([trunkG, crownG]);
    const trees = new THREE.InstancedMesh(tree,
      new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.95 }), treePos.length);
    const d = new THREE.Object3D();
    const greens = [0x3f7a3a, 0x4a8a42, 0x356d33];
    treePos.forEach((p, i) => {
      d.position.set(p[0], 0, p[1]);
      d.rotation.y = (i * 2.399) % (Math.PI * 2);
      const s = 0.8 + ((i * 0.618) % 1) * 0.5;
      d.scale.set(s, s, s);
      d.updateMatrix();
      trees.setMatrixAt(i, d.matrix);
      trees.setColorAt(i, new THREE.Color(greens[i % greens.length]));
    });
    trees.instanceMatrix.needsUpdate = true;
    if (trees.instanceColor) trees.instanceColor.needsUpdate = true;
    scene.add(trees);
    window.__furniture.trees = treePos.length;
    window.__furniture.treesReal = (city.trees || []).length;
  }

  window.__furniture.crosswalks = crosswalkCount;
  window.__furniture.lights = headPos.length;
  window.__furniture.stops = (city.busStops || []).length;
  window.__lightState = (i) => phaseColor((state.elapsed / 18 + state.phases[i % state.phases.length].phase) % 1);
  return { crossings };
}

function phaseColor(f) {
  if (f < 0.33) return 'green';
  if (f < 0.44) return 'yellow';
  return 'red';
}

const _cGreen = new THREE.Color(0x35e06a);
const _cYellow = new THREE.Color(0xf5c542);
const _cRed = new THREE.Color(0xf5483c);
const _cOff = new THREE.Color(0x2a2d31);

export function updateFurniture(dt) {
  if (!state.lightMesh) return;
  state.elapsed += dt;
  const dummy = new THREE.Object3D();
  for (let i = 0; i < state.phases.length; i++) {
    const f = (state.elapsed / 18 + state.phases[i].phase) % 1;
    const st = phaseColor(f);
    const dim = state.phases[i].dim ?? (state.phases[i].dim = new THREE.Object3D());
    dummy.position.set(state.phases[i].pos[0], state.phases[i].pos[1], state.phases[i].pos[2]);
    dummy.updateMatrix();
    state.lightMesh.setMatrixAt(i, dummy.matrix);
    // 三灯杆只点亮当前态（灯头=单球抽象，色彩即状态）
    state.lightMesh.setColorAt(i, st === 'green' ? _cGreen : st === 'yellow' ? _cYellow : _cRed);
  }
  state.lightMesh.instanceMatrix.needsUpdate = true;
  if (state.lightMesh.instanceColor) state.lightMesh.instanceColor.needsUpdate = true;
}
