// main.js — 3D 物体 AI 识别展示系统
// 展墙（40 类 × 8×5 网格）+ 中央演示台 + 纯浏览器 PointNet-lite 推理。
// 演示流程：模型浮现 → 点云化 → 特征扫描 → 神经网络推断 → 概率条形图 → 飞向展墙命中格。
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { loadAI, predict, samplePoints, parseUploadedFile } from './classifier.js?v=2';

// ---------------------------------------------------------------- 常量与全局
const COLS = 10, ROWS = 4, PITCH_X = 3.3, PITCH_Y = 4.5, ROW_Y0 = 1.05;
const ACCENT = new THREE.Color(0x4cc2ff);
const COLD = new THREE.Color(0x1f3f61), HOT = new THREE.Color(0x5cc8ff);
const VIEW_WALL = { pos: [0, 8.3, 30.5], tgt: [0, 7.9, 0] };
const VIEW_STAGE = { pos: [0, 5.0, 20], tgt: [0, 1.9, 11] };

let scene, camera, renderer, controls, clock;
let manifest, pointsAll, gltfLoader;
const cells = [];           // { ci, group, holder, label, ring, item, testItem, hitbox, mat }
const wallMeshes = [];      // 演示台外逐帧自转的 holder
let stageHolder = null, stageTagEl, demoToken = 0;
let hits = 0, tries = 0;
const errs = [];
const gltfCache = new Map();

// ---------------------------------------------------------------- 工具
const $ = id => document.getElementById(id);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const ease = t => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);

function tween(ms, fn) {
  // rAF 驱动为主；后台/遮挡导致 rAF 停摆时由 300ms 定时器兜底推进（k 由真实时钟计算，幂等）
  return new Promise(res => {
    const t0 = performance.now();
    let done = false;
    const step = () => {
      if (done) return;
      const k = Math.min(1, (performance.now() - t0) / ms);
      fn(ease(k), k);
      if (k >= 1) { done = true; clearInterval(iv); cancelAnimationFrame(raf); res(); }
    };
    let raf = requestAnimationFrame(function loop() { step(); if (!done) raf = requestAnimationFrame(loop); });
    const iv = setInterval(step, 300);
  });
}

function flyTo(pos, tgt, ms = 1000) {
  const p0 = camera.position.clone(), t0 = controls.target.clone();
  const p1 = new THREE.Vector3(...pos), t1 = new THREE.Vector3(...tgt);
  return tween(ms, k => {
    camera.position.lerpVectors(p0, p1, k);
    controls.target.lerpVectors(t0, t1, k);
  });
}

function setStageTag(text, warn = false) {
  stageTagEl.textContent = text;
  stageTagEl.style.display = text ? 'block' : 'none';
  stageTagEl.style.color = warn ? 'var(--warn)' : 'var(--accent)';
  stageTagEl.style.borderColor = warn ? 'rgba(245,176,65,.4)' : 'rgba(76,194,255,.4)';
}

// ---------------------------------------------------------------- 错误探针
window.addEventListener('error', e => {
  errs.push((e.message || 'unknown') + ' @ ' + (e.filename || '') + ':' + (e.lineno || 0));
  window.__errs = errs;
  const b = $('errBadge');
  b.style.display = 'block';
  b.textContent = `页面错误 ×${errs.length}（详见 console）`;
});
window.addEventListener('unhandledrejection', e => {
  errs.push('promise: ' + (e.reason && (e.reason.stack || e.reason.message) || String(e.reason)));
  window.__errs = errs;
  const b = $('errBadge');
  b.style.display = 'block';
  b.textContent = `页面错误 ×${errs.length}（详见 console）`;
});

// ---------------------------------------------------------------- 场景搭建
function buildScene() {
  renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(innerWidth, innerHeight);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  document.body.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b0e14);
  scene.fog = new THREE.FogExp2(0x0b0e14, 0.011);

  camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.1, 300);
  camera.position.set(0, 3.2, 38);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.enablePan = false;
  controls.minDistance = 6;
  controls.maxDistance = 70;
  controls.maxPolarAngle = 1.52;
  controls.target.set(...VIEW_WALL.tgt);

  scene.add(new THREE.HemisphereLight(0x9db8d9, 0x141821, 0.55));
  const key = new THREE.DirectionalLight(0xffffff, 1.5);
  key.position.set(20, 34, 26);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, far: 90 });
  key.shadow.camera.updateProjectionMatrix();
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x8fb6d9, 0.35);
  fill.position.set(-16, 10, 30);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0x4cc2ff, 0.5);
  rim.position.set(-18, 22, -16);
  scene.add(rim);

  // 地面（程序化网格纹理）
  const cnv = document.createElement('canvas');
  cnv.width = cnv.height = 512;
  const c = cnv.getContext('2d');
  c.fillStyle = '#0d1118';
  c.fillRect(0, 0, 512, 512);
  c.strokeStyle = 'rgba(255,255,255,.05)';
  for (let i = 0; i <= 8; i++) {
    c.beginPath(); c.moveTo(i * 64, 0); c.lineTo(i * 64, 512); c.stroke();
    c.beginPath(); c.moveTo(0, i * 64); c.lineTo(512, i * 64); c.stroke();
  }
  const gtex = new THREE.CanvasTexture(cnv);
  gtex.wrapS = gtex.wrapT = THREE.RepeatWrapping;
  gtex.repeat.set(30, 30);
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(320, 320),
    new THREE.MeshStandardMaterial({ map: gtex, roughness: 0.9, metalness: 0 }));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  buildWall();
  buildStage();

  stageTagEl = $('stageTag');
  clock = new THREE.Clock();
  renderer.setAnimationLoop(tick);
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });
}

// ---------------------------------------------------------------- 展墙
function makeLabel(zh, en, idx) {
  const cnv = document.createElement('canvas');
  cnv.width = 512; cnv.height = 160;
  const c = cnv.getContext('2d');
  c.textAlign = 'center';
  c.fillStyle = '#e8eef6';
  c.font = 'bold 62px "Microsoft YaHei"';
  c.fillText(zh, 256, 74);
  c.fillStyle = '#7f93a8';
  c.font = '30px Consolas, monospace';
  c.fillText(`${String(idx + 1).padStart(2, '0')} · ${en}`, 256, 126);
  const tex = new THREE.CanvasTexture(cnv);
  tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  sp.scale.set(3.05, 0.95, 1);
  return sp;
}

function buildWall() {
  const classes = manifest.classes;
  const pedGeo = new THREE.BoxGeometry(2.5, 0.3, 2.5);
  const topGeo = new THREE.BoxGeometry(2.5, 0.05, 2.5);
  const hitGeo = new THREE.BoxGeometry(2.75, 3.3, 2.75);
  const ringGeo = new THREE.RingGeometry(1.55, 1.8, 48);

  for (let ci = 0; ci < 40; ci++) {
    const items = manifest.items.filter(it => it.class === classes[ci].en);
    const item = items.find(x => x.split === 'train') || items[0];
    const testItem = items.find(x => x.split === 'test') || items[1] || item;
    const col = ci % COLS, row = Math.floor(ci / COLS);
    const cx = (col - (COLS - 1) / 2) * PITCH_X;
    const cy = ROW_Y0 + row * PITCH_Y;

    const group = new THREE.Group();
    group.position.set(cx, cy, 0);

    const ped = new THREE.Mesh(pedGeo,
      new THREE.MeshStandardMaterial({ color: 0x161c26, roughness: 0.55, metalness: 0.1 }));
    ped.position.y = -0.15;
    ped.castShadow = ped.receiveShadow = true;
    group.add(ped);

    const mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color().setHSL(((198 + (ci % 8) * 8) % 360) / 360, 0.36, 0.58),
      roughness: 0.38, metalness: 0.18, transparent: true });
    const holder = new THREE.Group();
    holder.position.y = 0.03;
    holder.userData.spin = 0.32 + (ci % 5) * 0.05;
    group.add(holder);

    const label = makeLabel(classes[ci].zh, classes[ci].en, ci);
    label.position.y = -0.85;
    group.add(label);

    const ring = new THREE.Mesh(ringGeo,
      new THREE.MeshBasicMaterial({ color: ACCENT, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.04;
    group.add(ring);

    const hitbox = new THREE.Mesh(hitGeo, new THREE.MeshBasicMaterial({ visible: false }));
    hitbox.position.y = 1.0;
    hitbox.userData.ci = ci;
    group.add(hitbox);

    scene.add(group);
    cells.push({ ci, group, holder, label, ring, mat, item, testItem, hitbox });
    loadCellMesh(ci, item);
  }
}

async function loadCellMesh(ci, item) {
  let geom = gltfCache.get(item.glb);
  if (!geom) {
    const gltf = await gltfLoader.loadAsync('assets/' + item.glb).catch(() => null);
    if (!gltf) return;
    geom = null;
    gltf.scene.traverse(o => { if (o.isMesh && o.geometry && !geom) geom = o.geometry; });
    if (!geom) return;
    fitGeometry(geom, 1.8);
    gltfCache.set(item.glb, geom);
  }
  const cell = cells[ci];
  const mesh = new THREE.Mesh(geom, cell.mat);
  mesh.castShadow = true;
  cell.holder.add(mesh);
  wallMeshes.push(cell.holder);
  loaderStep();
}

function fitGeometry(geom, maxDim) {
  geom.computeBoundingBox();
  const bb = geom.boundingBox;
  const size = new THREE.Vector3();
  bb.getSize(size);
  const s = maxDim / Math.max(size.x, size.y, size.z, 1e-6);
  geom.translate(-bb.min.x - size.x / 2, -bb.min.y, -bb.min.z - size.z / 2);
  geom.scale(s, s, s);
}

// ---------------------------------------------------------------- 演示台
let demoMesh = null, demoPoints = null, demoRingT = 0;

function buildStage() {
  const stage = new THREE.Group();
  stage.position.set(0, 0, 11);
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 3.7, 0.3, 64),
    new THREE.MeshStandardMaterial({ color: 0x131923, roughness: 0.5, metalness: 0.15 }));
  disc.position.y = 0.15;
  disc.receiveShadow = true;
  stage.add(disc);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(3.4, 0.035, 12, 96),
    new THREE.MeshBasicMaterial({ color: ACCENT, transparent: true, opacity: 0.5 }));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.31;
  stage.add(rim);
  scene.add(stage);
  stageHolder = new THREE.Group();
  stageHolder.position.set(0, 1.7, 11);
  scene.add(stageHolder);
}

function makePointsObj(pts) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pts, 3));
  const colors = new Float32Array(pts.length);
  for (let i = 0; i < pts.length / 3; i++) {
    colors[i * 3] = COLD.r; colors[i * 3 + 1] = COLD.g; colors[i * 3 + 2] = COLD.b;
  }
  g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const m = new THREE.PointsMaterial({ size: 0.055, vertexColors: true, transparent: true,
    opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
  return new THREE.Points(g, m);
}

function clearStage() {
  for (const ch of [...stageHolder.children]) {
    stageHolder.remove(ch);
    if (ch.geometry && !gltfCache.has(ch.userData?.glb)) ch.geometry?.dispose?.();
    if (ch.material && ch.material !== cells[0]?.mat) ch.material?.dispose?.();
  }
  demoMesh = null; demoPoints = null;
}

// ---------------------------------------------------------------- 结果面板
function showResult(res, ctx) {
  const classes = manifest.classes;
  let best = 0;
  for (let i = 1; i < 40; i++) if (res.probs[i] > res.probs[best]) best = i;
  $('predZh').textContent = classes[best].zh;
  $('predEn').textContent = classes[best].en;
  $('predConf').textContent = `置信度 ${(res.probs[best] * 100).toFixed(1)}% · 推断 ${res.ms.toFixed(0)} ms`;
  const truth = $('truthRow');
  if (ctx.truthCi != null) {
    truth.style.display = 'block';
    const ok = ctx.truthCi === best;
    truth.className = ok ? 'ok' : 'bad';
    truth.textContent = ok ? `✓ 判断正确：真实类别就是 ${classes[ctx.truthCi].zh}`
      : `✗ 真实类别是 ${classes[ctx.truthCi].zh}（${classes[ctx.truthCi].en}）——轻量模型识别失误`;
    if (ctx.scored) { tries++; if (ok) hits++; }
    $('scoreRow').innerHTML = `演示命中率 <b>${hits}/${tries}</b>（本页会话累计）`;
  } else {
    truth.style.display = 'none';
    $('scoreRow').innerHTML = '';
  }
  const order = [...Array(40).keys()].sort((a, b) => res.probs[b] - res.probs[a]);
  const t5 = $('top5');
  t5.innerHTML = '';
  order.slice(0, 5).forEach((i, r) => {
    const row = document.createElement('div');
    row.className = 'barRow';
    row.innerHTML = `<div class="nm">${classes[i].zh}<small>${classes[i].en}</small></div>
      <div class="bg"><i style="transition-delay:${r * 90}ms"></i></div>
      <div class="pv">${(res.probs[i] * 100).toFixed(1)}%</div>`;
    t5.appendChild(row);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      row.querySelector('i').style.width = `${Math.max(res.probs[i] * 100, 1.5)}%`;
    }));
  });
  const strip = $('stripAll');
  strip.innerHTML = '';
  order.forEach(i => {
    const b = document.createElement('i');
    b.style.height = `${4 + res.probs[i] * 44}px`;
    if (i === best) b.className = 'win';
    if (ctx.truthCi === i) b.classList.add('truth');
    strip.appendChild(b);
  });
  $('metaRow').innerHTML =
    `输入 <b>1024</b> 点（表面积加权采样） · 网络 <b>PointNet-lite</b> 纯 JS 前向<br>来源：<b>${ctx.source}</b>`;
  $('panel').classList.add('show');
  return best;
}

function pulseCell(ci) {
  const cell = cells[ci];
  const ring = cell.ring;
  tween(1300, k => {
    const kk = k < 0.5 ? k * 2 : 2 - k * 2;
    ring.material.opacity = kk * 0.85;
    ring.scale.setScalar(0.6 + kk * 0.8);
  }).then(() => { ring.material.opacity = 0; });
  cell.mat.emissive = new THREE.Color(0x1a4a66);
  setTimeout(() => { cell.mat.emissive = new THREE.Color(0x000000); }, 2600);
}

// ---------------------------------------------------------------- 演示状态机
function itemPoints(item, n) {
  const off = item.pOff * manifest.pointN * 3;
  const src = pointsAll.subarray(off, off + manifest.pointN * 3);
  if (n === manifest.pointN) return src.slice();
  const out = new Float32Array(n * 3);
  const stride = manifest.pointN / n;
  for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) out[i * 3 + j] = src[(i * stride) * 3 + j];
  return out;
}

async function getDemoMesh(item) {
  let geom = gltfCache.get(item.glb);
  if (!geom) {
    const gltf = await gltfLoader.loadAsync('assets/' + item.glb).catch(() => null);
    if (!gltf) return null;
    gltf.scene.traverse(o => { if (o.isMesh && o.geometry && !geom) geom = o.geometry; });
    if (!geom) return null;
    fitGeometry(geom, 2.2);
    gltfCache.set(item.glb, geom);
  }
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color().setHSL(0.58, 0.3, 0.6), roughness: 0.38, metalness: 0.2, transparent: true });
  const mesh = new THREE.Mesh(geom, mat);
  mesh.castShadow = true;
  return mesh;
}

async function demoClassify(item, upload = null) {
  const myTok = ++demoToken;
  const alive = () => myTok === demoToken;
  const classes = manifest.classes;
  const ci = item ? classes.findIndex(c => c.en === item.class) : -1;
  clearStage();
  $('panel').classList.remove('show');

  setStageTag('⏳ 准备演示 …');
  await flyTo(VIEW_STAGE.pos, VIEW_STAGE.tgt, 850);
  if (!alive()) return;

  // ① 模型浮现
  let mesh, pts2048;
  if (upload) {
    mesh = upload.mesh; pts2048 = upload.pts;
  } else {
    setStageTag(`⏳ 载入模型 ${item.id.slice(0, 10)}…`);
    mesh = await getDemoMesh(item);
    if (!alive()) return;
    if (!mesh) { setStageTag('模型载入失败', true); return; }
    pts2048 = itemPoints(item, manifest.pointN);
  }
  demoMesh = mesh;
  demoMesh.userData = { glb: upload ? null : item.glb };
  demoMesh.scale.setScalar(0.01);
  stageHolder.add(demoMesh);
  setStageTag(upload ? `📤 识别上传模型：${upload.name}` : `🧊 样本：${classes[ci].zh} · ${item.split} 集 · ${item.id.slice(0, 12)}…`);
  await tween(600, k => { if (!alive() || !demoMesh) return; demoMesh.scale.setScalar(k); });
  if (!alive()) return;
  await sleep(300);
  if (!alive()) return;

  // ② 点云化（AI 看到的输入）
  demoPoints = makePointsObj(pts2048);
  stageHolder.add(demoPoints);
  demoPoints.geometry.computeBoundingBox();
  const bb = demoPoints.geometry.boundingBox;
  const posAttr = demoPoints.geometry.getAttribute('position');
  const colAttr = demoPoints.geometry.getAttribute('color');
  await Promise.all([
    tween(500, k => {
      if (!alive() || !demoPoints || !demoMesh) return;
      demoMesh.material.opacity = 1 - k;
      demoPoints.material.opacity = k * 0.95;
    }),
  ]);
  demoMesh.visible = false;
  if (!alive()) return;

  // ③ 特征扫描（扫描面掠过，点云着色）
  setStageTag('🔍 特征提取：扫描面掠过点云 …');
  const y0 = bb.min.y - 0.15, y1 = bb.max.y + 0.15;
  await tween(1000, k => {
    if (!alive() || !demoPoints) return;
    const sy = y0 + (y1 - y0) * k;
    demoPoints.material.opacity = 0.95;
    for (let i = 0; i < posAttr.count; i++) {
      const hot = posAttr.getY(i) < sy;
      colAttr.setXYZ(i, hot ? HOT.r : COLD.r, hot ? HOT.g : COLD.g, hot ? HOT.b : COLD.b);
    }
    colAttr.needsUpdate = true;
  });
  if (!alive()) return;

  // ④ 推断（真实前向）
  setStageTag('🧠 神经网络推断中（逐点特征 → max-pool → 全连接）…');
  await tween(420, k => {
    if (!alive() || !demoPoints) return;
    demoPoints.material.size = 0.055 + Math.sin(k * Math.PI) * 0.05;
  });
  await sleep(60);
  const pts1024 = new Float32Array(1024 * 3);
  for (let i = 0; i < 1024; i++) for (let j = 0; j < 3; j++) pts1024[i * 3 + j] = pts2048[(i * 2) * 3 + j];
  let res;
  try {
    res = predict(pts1024);
  } catch (err) {
    setStageTag(`推断失败：${err.message}`, true);
    throw err;
  }
  if (!alive()) return;

  // ⑤ 结果 + 揭示
  const best = showResult(res, {
    truthCi: upload ? null : ci,
    scored: !upload,
    source: upload ? upload.name : `${item.class}/${item.split}/${item.id.slice(0, 14)}…`,
  });
  setStageTag(`🧠 AI 判断：${classes[best].zh}（置信 ${(res.probs[best] * 100).toFixed(1)}%）`,
    upload ? false : best !== ci);
  await tween(450, k => {
    if (!alive() || !demoPoints || !demoMesh) return;
    demoPoints.material.opacity = 0.95 * (1 - k);
    demoMesh.visible = true;
    demoMesh.material.opacity = k;
  });
  pulseCell(best);
  await sleep(1300);
  if (!alive()) return;
  const cell = cells[ci >= 0 ? ci : best];
  await flyTo([cell.group.position.x, cell.group.position.y + 2.4, 9.8],
    [cell.group.position.x, cell.group.position.y + 1.0, 0], 950);
  if (!alive()) return;
  setStageTag(upload
    ? `📤 上传模型「${upload.name}」 · AI 判断 ${classes[best].zh}`
    : `📦 ${classes[ci].zh} · 样本 ${item.split} 集 · AI 判断 ${classes[best].zh}`);
}

function randomDemo() {
  const it = manifest.items[Math.floor(Math.random() * manifest.items.length)];
  demoClassify(it);
}

// ---------------------------------------------------------------- 上传
async function handleFile(file) {
  try {
    setStageTag(`⏳ 解析 ${file.name} …`);
    const soup = await parseUploadedFile(file);
    const pts = samplePoints(soup, 2048);
    const geom = new THREE.BufferGeometry();
    geom.setAttribute('position', new THREE.BufferAttribute(soup, 3));
    geom.computeVertexNormals();
    fitGeometry(geom, 2.2);
    const mesh = new THREE.Mesh(geom, new THREE.MeshStandardMaterial({
      color: new THREE.Color().setHSL(0.07, 0.25, 0.62), roughness: 0.42, metalness: 0.15, transparent: true }));
    mesh.castShadow = true;
    demoClassify(null, { mesh, pts, name: file.name });  // upload 模式：无真实类别
  } catch (e) {
    setStageTag(`解析失败：${e.message}`, true);
    setTimeout(() => setStageTag(''), 3500);
  }
}

// ---------------------------------------------------------------- 交互
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let hoverCi = -1;
let downXY = [0, 0];

function bindInteractions() {
  const hitboxes = cells.map(c => c.hitbox);
  renderer.domElement.addEventListener('pointermove', e => {
    pointer.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObjects(hitboxes, false)[0];
    const tip = $('tooltip');
    if (hit) {
      const ci = hit.object.userData.ci;
      if (ci !== hoverCi) {
        hoverCi = ci;
        renderer.domElement.style.cursor = 'pointer';
      }
      const cls = manifest.classes[ci];
      const cell = cells[ci];
      tip.innerHTML = `<b>${cls.zh}</b> <span>${cls.en} · train ${cell.item.tris} tri</span>`;
      tip.style.display = 'block';
      tip.style.left = `${Math.min(e.clientX + 14, innerWidth - 190)}px`;
      tip.style.top = `${e.clientY + 14}px`;
    } else {
      hoverCi = -1;
      renderer.domElement.style.cursor = '';
      tip.style.display = 'none';
    }
  });
  renderer.domElement.addEventListener('pointerdown', e => { downXY = [e.clientX, e.clientY]; });
  renderer.domElement.addEventListener('click', e => {
    if (Math.hypot(e.clientX - downXY[0], e.clientY - downXY[1]) > 6) return;  // 拖拽后不算点击
    pointer.set(e.clientX / innerWidth * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
    raycaster.setFromCamera(pointer, camera);
    const hit = raycaster.intersectObjects(hitboxes, false)[0];
    if (hit) openClassModal(hit.object.userData.ci);
  });

  // 上传
  $('btnUpload').onclick = () => $('fileInput').click();
  $('fileInput').onchange = e => { if (e.target.files[0]) handleFile(e.target.files[0]); e.target.value = ''; };
  const drop = $('dropOverlay');
  addEventListener('dragover', e => { e.preventDefault(); drop.classList.add('show'); });
  addEventListener('dragleave', e => { if (e.target === drop) drop.classList.remove('show'); });
  addEventListener('drop', e => {
    e.preventDefault();
    drop.classList.remove('show');
    if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
  });

  // 演示与弹窗
  $('btnRandom').onclick = randomDemo;
  $('btnAgain').onclick = randomDemo;
  $('panelClose').onclick = () => $('panel').classList.remove('show');
  $('btnAbout').onclick = () => $('aboutMask').classList.add('show');
  $('aboutClose').onclick = () => $('aboutMask').classList.remove('show');
  $('modalClose').onclick = () => $('modalMask').classList.remove('show');
  $('modalMask').onclick = e => { if (e.target === $('modalMask')) $('modalMask').classList.remove('show'); };
  $('aboutMask').onclick = e => { if (e.target === $('aboutMask')) $('aboutMask').classList.remove('show'); };
  addEventListener('keydown', e => {
    if (e.key === 'Escape') { $('modalMask').classList.remove('show'); $('aboutMask').classList.remove('show'); }
    if (e.key.toLowerCase() === 'r') flyTo(VIEW_WALL.pos, VIEW_WALL.tgt, 900);
  });
}

function openClassModal(ci) {
  const cls = manifest.classes[ci];
  const cell = cells[ci];
  $('mTitle').innerHTML = `${cls.zh} <small>${cls.en} · 展墙第 ${ci + 1} 格</small>`;
  $('mSub').textContent = 'ModelNet40 官方数据集类别。每格展示训练集代表样本，另附测试集样本（AI 未在训练中见过划分差异，此处仅来源标注）。';
  const card = it => `
    <div class="itemCard">
      <b>${it.id.slice(0, 18)}…</b><span class="tag">${it.split === 'train' ? '训练集' : '测试集'}</span>
      <br>三角面 ${it.tris.toLocaleString()} · 顶点 ${it.verts.toLocaleString()}${it.decimated ? ' · 展示用减面' : ''} · 采样 ${it.pCount} 点
      <div class="row2"><span>GLB: ${it.glb.split('/').pop()}</span>
      <button class="btn" data-demo="${it.i}">▶ AI 识别演示</button></div>
    </div>`;
  $('mItems').innerHTML = card(cell.item) + card(cell.testItem);
  $('mItems').querySelectorAll('button[data-demo]').forEach(b => {
    b.onclick = () => {
      $('modalMask').classList.remove('show');
      demoClassify(manifest.items[+b.dataset.demo]);
    };
  });
  $('modalMask').classList.add('show');
}

// ---------------------------------------------------------------- 主循环
function tick() {
  const dt = clock.getDelta();
  for (const h of wallMeshes) h.rotation.y += dt * h.userData.spin;
  if (stageHolder) stageHolder.rotation.y += dt * 0.3;
  controls.update();
  renderer.render(scene, camera);
}

// ---------------------------------------------------------------- 启动
let loadTotal = 41, loadDone = 0;
function loaderStep() {
  loadDone++;
  $('loadBar').style.width = `${loadDone / loadTotal * 100}%`;
}

async function boot() {
  gltfLoader = new GLTFLoader();
  $('loadTip').textContent = '加载 AI 权重与点云包 …';
  const [man, bin, ai] = await Promise.all([
    fetch('assets/manifest.json').then(r => r.json()),
    fetch('assets/showcase_points.bin').then(r => r.arrayBuffer()),
    loadAI().catch(e => { console.error('loadAI 失败:', e); return null; }),
  ]);
  manifest = man;
  pointsAll = new Float32Array(bin);
  loaderStep();

  buildScene();
  bindInteractions();

  const mj = ai || await fetch('assets/ai/model.json').then(r => r.json());
  const oa = $('oaBadge');
  if (mj.metrics && mj.metrics.testOA != null) {
    oa.textContent = `测试集 OA ${(mj.metrics.testOA * 100).toFixed(1)}% · top5 ${(mj.metrics.testTop5 * 100).toFixed(1)}%`;
    oa.classList.remove('pending');
  } else {
    oa.textContent = '⚠ 演示权重（训练完成后自动更新）';
  }

  $('loadTip').textContent = '加载 40 个展墙模型 …';
  // loadCellMesh 完成时会 loaderStep；等待全部就位
  const t0 = Date.now();
  await new Promise(res => {
    const iv = setInterval(() => {
      const loaded = cells.filter(c => c.holder.children.length).length;
      if (loaded >= 40 || Date.now() - t0 > 30000) { clearInterval(iv); res(); }
    }, 120);
  });
  $('loader').classList.add('hide');
  flyTo(VIEW_WALL.pos, VIEW_WALL.tgt, 1600);
}

window.__predictPoints = predict;   // 供 numpy↔JS 前向一致性核验（不影响页面行为）
window.__cells = cells;             // 调试钩子：展格状态检查
boot();
