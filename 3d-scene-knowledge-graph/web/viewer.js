// ============================================================
// viewer.js —— 3D 人-场景交互知识图谱 可视化主逻辑（第5步）
// ------------------------------------------------------------
// 数据源：web/knowledge.json（第4步产物，纯静态读取，无后端）。
// 职责：
//   1. Three.js 渲染 场景GLB + 人体GLB（按交互边的 pose 切换姿态）；
//   2. 每条交互边在 contact_point 放置彩色标记小球（颜色=交互类型）；
//   3. 侧边栏三面板：物体列表 / 交互关系列表 / 统计条形图（纯CSS）；
//   4. 联动：点击列表项或小球 -> 相机聚焦 + 物体高亮 + 标记脉冲；
//   5. 移动端：侧边栏折叠为底部抽屉。
// ============================================================
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// 交互类型 -> 中文名 + 标记颜色（列表、小球、统计图共用）
const TYPE_META = {
  sitting:  { label: '坐',   color: 0xe67e22 },
  standing: { label: '站',   color: 0x27ae60 },
  leaning:  { label: '靠',   color: 0x9b59b6 },
  touching: { label: '触摸', color: 0x16a085 },
};
const EDGE_FOCUS_DIST = 2.5;           // 聚焦交互接触点时的相机距离(米)
const HIGHLIGHT = { emissive: 0x8a5a00, intensity: 0.6 };  // 选中高亮：琥珀色微光
const HOME = { pos: [3.4, 2.2, 4.2], target: [0.3, 0.9, -0.4] };

// 交互类型 -> 对应动画（第11步：点交互边播放"动作发生"而不是切定格姿态）。
// 没有对应动画的类型（触摸）回退为静态姿态。
const POSE_ANIM = { sit: 'sit_down', stand: 'idle', lean: 'idle', touch: null };
const ANIM_PROC = ['idle', 'walk', 'sit_down', 'stand_up', 'wave', 'squat', 'jump'];

// ---------- 查询词表（第6步：中文自然语言式检索） ----------
// 交互类型关键词：如「坐在沙发上」命中"坐" -> sitting
const TYPE_KEYWORDS = {
  sitting:  ['坐', 'sitting', 'sit'],
  standing: ['站', 'standing', 'stand'],
  leaning:  ['靠', 'leaning', 'lean'],
  touching: ['触摸', '碰', '摸', 'touching', 'touch'],
};
// 物体类别关键词：如「靠墙」命中"墙" -> wall 类的 左墙/后墙/右墙
const CATEGORY_KEYWORDS = {
  floor:   ['地板', '地面'],
  sofa:    ['沙发'],
  wall:    ['墙'],
  table:   ['茶几', '桌'],
  chair:   ['椅子', '椅'],
  shelf:   ['书架'],
  cabinet: ['柜'],
};

// ---------- 全局状态 ----------
let scene, camera, renderer, controls;
let kg = null;                        // 知识图谱数据
let interEdges = [];                  // INTERACTS_WITH 边列表
const objectMeshes = new Map();       // 物体ID -> THREE.Mesh（由GLB节点名对应）
const markers = new Map();            // 交互边下标 -> 标记小球
const personCache = new Map();        // 姿态 -> GLTF 场景
let personGroup = null;
let currentPose = null;
let selectedEdgeIdx = -1;
let selectedObjectId = null;
let searchMatches = null;   // null=未过滤；数组=查询命中的交互边下标

// 人物动画（morph targets 顶点动画，第7步增强）
const ANIM_LABELS = { idle: '呼吸', walk: '走路', sit_down: '坐下', wave: '挥手',
                      squat: '蹲下起立', stand_up: '起身', jump: '跳跃' };
let animManifest = null;
let animName = null, animMesh = null, animMixer = null, animAction = null;
const animCache = new Map();        // 动画名 -> {mesh, mixer, action}（几何体只构建一次）
const clock = new THREE.Clock();
let camAnim = null;
const gltfLoader = new GLTFLoader();

// ---------- 初始化渲染器/相机/灯光 ----------
function init() {
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0xdfeaf2);

  camera = new THREE.PerspectiveCamera(50, innerWidth / innerHeight, 0.05, 80);
  camera.position.set(...HOME.pos);

  renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(innerWidth, innerHeight);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  document.getElementById('canvas-wrap').appendChild(renderer.domElement);
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });

  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8a99, 1.15));
  const sun = new THREE.DirectionalLight(0xffffff, 1.5);
  sun.position.set(4, 7, 3);
  scene.add(sun);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(...HOME.target);
  controls.maxPolarAngle = Math.PI / 2 - 0.02;   // 防止钻到地面以下
  controls.minDistance = 0.35;
  controls.maxDistance = 18;

  // 画布点选（区分"点击"与"拖动旋转"：位移 < 5px 视为点击）
  const down = { x: 0, y: 0 };
  renderer.domElement.addEventListener('pointerdown', e => { down.x = e.clientX; down.y = e.clientY; });
  renderer.domElement.addEventListener('pointerup', e => {
    if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) return;
    pickAt(e.clientX, e.clientY);
  });

  animate();
}

// ---------- 数据加载 ----------
async function loadKnowledge() {
  try {
    kg = await (await fetch('knowledge.json')).json();
  } catch (err) {
    document.getElementById('kg-meta').textContent = 'knowledge.json 加载失败';
    return;
  }
  interEdges = kg.edges.filter(e => e.rel === 'INTERACTS_WITH');

  // 节点查找表：物体中文名等
  kg._nodeById = Object.fromEntries(kg.nodes.map(n => [n.id, n]));

  document.getElementById('kg-meta').textContent =
    `节点 ${kg.nodes.length} · 边 ${kg.edges.length}`;
  addMarkers();
  buildObjectList();
  buildInteractionList();
  buildStats();

  // 默认展示站姿人体
  const poses = Object.keys(poseGlbs());
  if (poses.length) showPose(poses[0]);
}

function personNode() { return kg.nodes.find(n => n.type === 'Person'); }
function poseGlbs() { return personNode().pose_glbs; }
function hexCss(c) { return '#' + c.toString(16).padStart(6, '0'); }

// ---------- 场景 GLB：按节点名建立 物体ID -> Mesh 映射 ----------
function loadSceneGLB() {
  gltfLoader.load('assets/scene.glb', g => {
    g.scene.traverse(o => {
      if (o.isMesh && o.name) {
        // 关键：trimesh 导出的 GLB 中多个物体共享同一份材质（颜色来自顶点色），
        // 若不克隆，高亮一个物体会让全场一起发光
        o.material = o.material.clone();
        objectMeshes.set(o.name, o);
        o.userData.baseEmissive =
          o.material.emissive ? o.material.emissive.getHex() : 0x000000;
      }
    });
    scene.add(g.scene);
    hideLoading();
  });
}

// ---------- 人体：按姿态切换 ----------
function showPose(pose) {
  stopAnim();                        // 播放动画时点击交互 -> 停止动画回到静态
  const url = poseGlbs()[pose];
  if (!url) return;
  const ready = g => {
    if (personGroup) scene.remove(personGroup);
    personGroup = g.scene;
    scene.add(personGroup);
    currentPose = pose;
    document.getElementById('pose-badge').textContent = `姿态: ${pose}`;
    syncInteractionUI();
  };
  if (personCache.has(pose)) ready(personCache.get(pose));
  else gltfLoader.load(url, g => { personCache.set(pose, g); ready(g); });
}

// ---------- 交互标记小球 ----------
function addMarkers() {
  interEdges.forEach((e, i) => {
    const color = (TYPE_META[e.type] || { color: 0x888888 }).color;
    const m = new THREE.Mesh(
      new THREE.SphereGeometry(0.045, 16, 16),
      new THREE.MeshBasicMaterial({ color }));
    m.position.set(...e.contact_point);
    m.userData.edgeIdx = i;
    scene.add(m);
    markers.set(i, m);
  });
}

// ---------- 侧边栏：物体列表 ----------
function buildObjectList() {
  const box = document.getElementById('object-list');
  box.innerHTML = '';
  kg.nodes.filter(n => n.type === 'Object').forEach(n => {
    const div = document.createElement('div');
    div.className = 'item';
    div.dataset.id = n.id;
    div.innerHTML = `<span>${n.label}</span><span class="chip">${n.category}</span>`;
    div.onclick = () => {
      // 再次点击同一项取消高亮
      const turnOn = selectedObjectId !== n.id;
      setListActive(box, div, turnOn);
      setObjectHighlight(selectedObjectId, false);
      setObjectHighlight(n.id, turnOn);
      selectedObjectId = turnOn ? n.id : null;
      if (turnOn) focusOnObject(n);
    };
    box.appendChild(div);
  });
}

// ---------- 查询（第6步核心） ----------
// 解析查询词：拆出 交互类型 / 物体 / 姿态 三个条件维度，
// 命中过哪些维度就要求交互边同时满足哪些维度（AND 组合）；
// 一个维度都没命中时退化为模糊包含匹配（免得空词命中全部）。
function searchEdges(raw) {
  const q = raw.trim().toLowerCase();
  if (!q) return null;
  const types = Object.entries(TYPE_KEYWORDS)
    .filter(([, kws]) => kws.some(k => q.includes(k))).map(([t]) => t);
  const cats = Object.entries(CATEGORY_KEYWORDS)
    .filter(([, kws]) => kws.some(k => q.includes(k))).map(([c]) => c);
  const objIds = kg.nodes
    .filter(n => n.type === 'Object' &&
      (cats.includes(n.category) ||
       q.includes(n.label.toLowerCase()) ||
       q.includes(n.id.toLowerCase())))
    .map(n => n.id);
  const poses = ['stand', 'sit', 'lean'].filter(p => q.includes(p));

  const dimHit = types.length || objIds.length || poses.length;
  const hits = [];
  interEdges.forEach((e, i) => {
    const ok = dimHit
      ? (!types.length || types.includes(e.type)) &&
        (!objIds.length || objIds.includes(e.to)) &&
        (!poses.length || poses.includes(e.pose))
      : (e.object_label && e.object_label.toLowerCase().includes(q)) ||
        e.type.toLowerCase().includes(q) ||
        e.pose.toLowerCase().includes(q) ||
        (TYPE_META[e.type] && TYPE_META[e.type].label.includes(q));
    if (ok) hits.push(i);
  });
  return hits;
}

// 应用查询：列表过滤 + 3D 标记联动（命中的脉冲呼吸，未命中的变灰缩小）
function applySearch(raw) {
  const q = (raw || '').trim();
  document.getElementById('query-clear').style.visibility =
    q ? 'visible' : 'hidden';
  if (!q) { clearSearch(false); return; }
  searchMatches = searchEdges(q);
  buildInteractionList(searchMatches);
  switchTab('interactions');
  updateMarkerFilter();
}

function clearSearch(keepTab = true) {
  searchMatches = null;
  buildInteractionList(null);
  updateMarkerFilter();
  if (keepTab) switchTab('interactions');
}

function updateMarkerFilter() {
  markers.forEach((m, i) => {
    const on = !searchMatches || searchMatches.includes(i);
    const color = (TYPE_META[interEdges[i].type] || { color: 0x888888 }).color;
    m.material.color.setHex(on ? color : 0x999999);
    m.userData.filteredOut = !on;
  });
}

// ---------- 侧边栏：交互关系列表 ----------
function buildInteractionList(matches) {
  const box = document.getElementById('interaction-list');
  box.innerHTML = '';
  const idxList = matches == null ? interEdges.map((_, i) => i) : matches;

  // 查询态：顶部显示命中条数 + 清除按钮
  if (matches != null) {
    const info = document.createElement('div');
    info.className = 'filter-info';
    info.innerHTML =
      `查询命中 <b>${idxList.length}</b> 条` +
      (idxList.length ? '' : ' —— 试试「坐在沙发上」「靠墙」「站在地板上」') +
      ` <button id="clear-search">清除</button>`;
    box.appendChild(info);
    info.querySelector('#clear-search').onclick = () => {
      document.getElementById('query').value = '';
      clearSearch();
    };
  }

  idxList.forEach(i => {
    const e = interEdges[i];
    const t = TYPE_META[e.type] || { label: e.type, color: 0x888888 };
    const obj = kg._nodeById[e.to];
    const div = document.createElement('div');
    div.className = 'item';
    div.dataset.edgeIdx = i;
    div.innerHTML =
      `<span class="tag" style="background:${hexCss(t.color)}">${t.label}</span>` +
      `<span>${obj ? obj.label : e.to}</span>` +
      `<span class="sub">${e.pose} · ${(e.distance * 100).toFixed(1)}cm</span>`;
    div.onclick = () => selectEdge(i);
    box.appendChild(div);
  });
}

// 选中一条交互：切换姿态 + 相机聚焦接触点 + 高亮物体 + 标记脉冲
function selectEdge(i) {
  selectedEdgeIdx = i;
  const e = interEdges[i];
  showPose(e.pose);
  setObjectHighlight(selectedObjectId, false);
  if (selectedObjectId) {
    document.querySelectorAll('#object-list .item.active')
      .forEach(x => x.classList.remove('active'));
  }
  selectedObjectId = e.to;
  setObjectHighlight(e.to, true);
  // 交互->动画联动：有对应动画的类型直接播放"动作发生"过程
  // （如点"坐 沙发"会看到人物缓缓坐下），无动画的类型切静态姿态
  const anim = POSE_ANIM[e.pose];
  if (anim && animManifest && animManifest[anim]) playAnim(anim);
  else showPose(e.pose);
  focusContact(e.contact_point, EDGE_FOCUS_DIST);
  syncInteractionUI();
}

function syncInteractionUI() {
  document.querySelectorAll('#interaction-list .item').forEach(div => {
    div.classList.toggle('active', Number(div.dataset.edgeIdx) === selectedEdgeIdx);
  });
}

// ---------- 侧边栏：统计条形图（纯 CSS） ----------
function buildStats() {
  if (!kg) return;                     // 图谱未就位时跳过（加载完成后会再刷新）
  const counts = {};
  interEdges.forEach(e => { counts[e.type] = (counts[e.type] || 0) + 1; });
  const max = Math.max(1, ...Object.values(counts));
  const box = document.getElementById('stats');
  let html = '';
  for (const [type, meta] of Object.entries(TYPE_META)) {
    const n = counts[type] || 0;
    html += `<div class="bar-row">
      <span class="bar-label">${meta.label}</span>
      <span class="bar-track"><span class="bar-fill"
        style="width:${(n / max) * 100}%;background:${hexCss(meta.color)}"></span></span>
      <span class="bar-num">${n}</span></div>`;
  }
  const nObj = kg.nodes.filter(n => n.type === 'Object').length;
  const contains = kg.edges.filter(e => e.rel === 'CONTAINS').length;
  const nAnim = animManifest ? Object.keys(animManifest).length : 0;
  const nProc = animManifest ? ANIM_PROC.filter(n => animManifest[n]).length : 0;
  html += `<div class="stat-summary">
    物体节点：${nObj} 个<br>
    场景包含关系（CONTAINS）：${contains} 条<br>
    人-场景交互（INTERACTS_WITH）：${interEdges.length} 条<br>
    动画库：${nAnim} 个（程序生成 ${nProc} · AMASS 真实动捕 ${nAnim - nProc}）<br>
    人体模型：${personNode().model === 'smplx' ? 'SMPL-X' : '程序替身'}（${personNode().gender}）</div>`;
  box.innerHTML = html;
}

// ---------- 高亮 / 聚焦 ----------
function setObjectHighlight(id, on) {
  if (!id) return;
  const mesh = objectMeshes.get(id);
  if (mesh && mesh.material.emissive) {
    if (on) {                          // 琥珀色微光：与物体原色区分明显的"选中感"
      mesh.material.emissive.setHex(HIGHLIGHT.emissive);
      mesh.material.emissiveIntensity = HIGHLIGHT.intensity;
    } else {                           // 还原
      mesh.material.emissive.setHex(mesh.userData.baseEmissive);
      mesh.material.emissiveIntensity = 1.0;
    }
  }
}

function focusOnObject(node) {
  const r = Math.max(...node.size) * 0.75 + 0.5;
  focusContact(node.position, r);
}

// 从"观众席锚点"（房间内前部）看向目标：相机停在锚点与目标连线上，
// 距目标约 dist 处。这样机位永远在房间内部——若沿当前视线平移，
// 相机可能飞出墙外（如聚焦书架接触点时被右墙挡住）。
function focusContact(point, dist = 1.6) {
  const anchor = new THREE.Vector3(0.2, 1.2, 1.8);
  const target = new THREE.Vector3(...point);
  const dir = target.clone().sub(anchor);
  const len = Math.max(dir.length(), 0.01);
  dir.multiplyScalar(1 / len);
  const back = Math.min(dist, len * 0.85);   // 保证相机至少留在锚点方向 15% 处
  const camPos = target.clone().sub(dir.clone().multiplyScalar(back));
  camAnim = {
    t0: performance.now(), dur: 800,
    fromT: controls.target.clone(), toT: target,
    fromP: camera.position.clone(), toP: camPos,
  };
}

function goHome() {
  selectedEdgeIdx = -1;
  setObjectHighlight(selectedObjectId, false);
  selectedObjectId = null;
  document.querySelectorAll('.item.active').forEach(x => x.classList.remove('active'));
  focusCamera(HOME.target, 5.5);
  camAnim.toP.set(...HOME.pos);   // 回到默认机位
  syncInteractionUI();
}

// ---------- 画布点选：小球 -> 交互，物体 -> 高亮 ----------
const raycaster = new THREE.Raycaster();
function pickAt(cx, cy) {
  const rect = renderer.domElement.getBoundingClientRect();
  const ndc = new THREE.Vector2(
    ((cx - rect.left) / rect.width) * 2 - 1,
    -((cy - rect.top) / rect.height) * 2 + 1);
  raycaster.setFromCamera(ndc, camera);

  const markerHits = raycaster.intersectObjects([...markers.values()]);
  if (markerHits.length) {
    selectEdge(markerHits[0].object.userData.edgeIdx);
    switchTab('interactions');
    return;
  }
  const objHits = raycaster.intersectObjects([...objectMeshes.values()]);
  if (objHits.length) {
    const id = objHits[0].object.name;
    setObjectHighlight(selectedObjectId, false);
    selectedObjectId = id;
    setObjectHighlight(id, true);
    const list = document.getElementById('object-list');
    [...list.children].forEach(div =>
      div.classList.toggle('active', div.dataset.id === id));
    switchTab('objects');
  }
}

// ---------- 人物动画播放（morph targets 顶点动画） ----------
async function loadAnimManifest() {
  try {
    animManifest = await (await fetch('assets/anims/manifest.json')).json();
  } catch (e) { animManifest = null; }
  buildAnimButtons();
  if (kg) buildStats();                // 动画清单晚于图谱加载时补刷新统计
}

let animFilterText = '';

function buildAnimButtons() {
  const bar = document.getElementById('anim-bar');
  if (!animManifest || !Object.keys(animManifest).length) {
    bar.style.display = 'none';      // 未生成动画时隐藏入口
    return;
  }
  // 下拉分组选择（动画多时比一排按钮清晰）+ 实时筛选框
  const q = animFilterText.trim().toLowerCase();
  const match = n => !q || n.toLowerCase().includes(q)
                  || (ANIM_LABELS[n] || '').toLowerCase().includes(q);
  const procList = ANIM_PROC.filter(n => animManifest[n] && match(n));
  const amassList = Object.keys(animManifest)
    .filter(n => !ANIM_PROC.includes(n) && match(n)).sort();
  bar.innerHTML = '<span class="lbl">动画:</span>';
  const filter = document.createElement('input');
  filter.id = 'anim-filter';
  filter.type = 'text';
  filter.placeholder = '筛选动画…';
  filter.value = animFilterText;
  filter.oninput = e => { animFilterText = e.target.value; buildAnimButtons(); };
  bar.appendChild(filter);
  const sel = document.createElement('select');
  sel.id = 'anim-select';
  if (procList.length) {
    const g1 = document.createElement('optgroup');
    g1.label = '程序生成';
    procList.forEach(n => g1.append(new Option(ANIM_LABELS[n] || n, n)));
    sel.append(g1);
  }
  if (amassList.length) {
    const g2 = document.createElement('optgroup');
    g2.label = `AMASS 真实动捕 (${amassList.length})`;
    amassList.forEach(n => g2.append(new Option(n, n)));
    sel.append(g2);
  }
  if (!procList.length && !amassList.length) {
    sel.append(new Option('（无匹配动画）', ''));
  }
  sel.onchange = () => { if (sel.value) playAnim(sel.value); };
  bar.appendChild(sel);
  const stop = document.createElement('button');
  stop.id = 'anim-stop';
  stop.textContent = '静止';
  stop.onclick = () => stopAnim();
  bar.appendChild(stop);
  syncAnimButtons();
}

function findPersonMesh() {
  let m = null;
  personCache.get('stand').scene.traverse(o => { if (o.isMesh && !m) m = o; });
  return m;
}

function ensurePose(name) {
  return new Promise(res => {
    if (personCache.has(name)) return res();
    gltfLoader.load(poseGlbs()[name], g => { personCache.set(name, g); res(); });
  });
}

async function buildAnim(name) {
  const meta = animManifest[name];
  const src = findPersonMesh();               // 站姿网格作为拓扑模板
  // GLB 加载器可能返回交错属性（InterleavedBufferAttribute），先统一展开成
  // 普通 BufferAttribute，后续才能直接读写 position/normal 数组
  const geom = new THREE.BufferGeometry();
  for (const [attrName, attr] of Object.entries(src.geometry.attributes)) {
    const arr = new Float32Array(attr.count * attr.itemSize);
    for (let i = 0; i < attr.count; i++)
      for (let j = 0; j < attr.itemSize; j++)
        arr[i * attr.itemSize + j] = attr.getComponent(i, j);
    geom.setAttribute(attrName, new THREE.BufferAttribute(arr, attr.itemSize));
  }
  if (src.geometry.index) geom.setIndex(src.geometry.index.clone());
  if (!geom.attributes.normal) geom.computeVertexNormals();  // GLB 无法线时现算
  const buf = new Int16Array(
    await (await fetch(`assets/anims/${name}.bin`)).arrayBuffer());
  const k = meta.scale / 32767;                     // int16 -> 米 的换算系数
  const blk = geom.attributes.position.count * 3;   // 每属性每帧的分量数
  // 第0帧的绝对位置/法线覆盖基础属性（动画自带落位）
  for (let i = 0; i < blk; i++) {
    geom.attributes.position.array[i] = buf[i] * k;
    geom.attributes.normal.array[i] = buf[blk + i] * k;
  }
  // 第1帧起作为 morph target 增量（先初始化数组再 push）
  geom.morphAttributes.position = [];
  geom.morphAttributes.normal = [];
  geom.morphTargetsRelative = true;   // 关键：我们的数据是增量（glTF 同款约定）
  for (let f = 1; f < meta.frames; f++) {
    const off = 2 * f * blk;
    const pd = new Float32Array(blk), nd = new Float32Array(blk);
    for (let i = 0; i < blk; i++) {
      pd[i] = buf[off + i] * k;
      nd[i] = buf[off + blk + i] * k;
    }
    geom.morphAttributes.position.push(new THREE.Float32BufferAttribute(pd, 3));
    geom.morphAttributes.normal.push(new THREE.Float32BufferAttribute(nd, 3));
  }
  geom.attributes.position.needsUpdate = true;
  geom.attributes.normal.needsUpdate = true;
  geom.computeBoundingSphere();
  geom.boundingSphere.radius += 0.7;   // 余量覆盖四肢摆动范围，防止动画帧被视锥剔除

  // 轨道：influence[i](t) = max(0, 1 - |帧i - 当前帧|)，相邻帧交叉淡化
  const dt = 1 / meta.fps;
  const tracks = [];
  for (let i = 0; i < meta.frames; i++) {
    const times = [], vals = [];
    for (let k = 0; k < meta.frames; k++) {
      times.push(k * dt);
      vals.push(Math.max(0, 1 - Math.abs(k - i)));
    }
    tracks.push(new THREE.NumberKeyframeTrack(`.morphTargetInfluences[${i}]`, times, vals));
  }
  const clip = new THREE.AnimationClip(name, (meta.frames - 1) * dt, tracks);
  const mesh = new THREE.Mesh(geom, src.material.clone());
  mesh.updateMorphTargets();     // 注意：这是 Mesh 级方法，按 morphAttributes 生成 influences
  mesh.frustumCulled = false;    // 动画帧会超出静态包围球，直接关闭视锥剔除保渲染
  const mixer = new THREE.AnimationMixer(mesh);
  const action = mixer.clipAction(clip);
  action.setLoop(meta.loop ? THREE.LoopRepeat : THREE.LoopOnce);
  action.clampWhenFinished = !meta.loop;
  return { mesh, mixer, action };
}

async function playAnim(name) {
  if (animName === name) { stopAnim(); return; }   // 再点一次 = 停止
  stopAnim();
  await ensurePose('stand');                       // 动画以站姿网格为拓扑模板
  let entry = animCache.get(name);
  if (!entry) { entry = await buildAnim(name); animCache.set(name, entry); }
  animMesh = entry.mesh; animMixer = entry.mixer; animAction = entry.action;
  scene.add(animMesh);
  if (personGroup) personGroup.visible = false;    // 动画期间隐藏静态人体
  animAction.reset().play();
  animName = name;
  document.getElementById('pose-badge').textContent =
    `动画: ${ANIM_LABELS[name] || name}`;
  syncAnimButtons();
}

function stopAnim() {
  if (animName !== null) {
    if (animMesh) scene.remove(animMesh);
    if (animAction) animAction.stop();
  }
  animMesh = animMixer = animAction = null;
  animName = null;
  if (personGroup) personGroup.visible = true;
  if (currentPose) {
    document.getElementById('pose-badge').textContent = `姿态: ${currentPose}`;
  }
  syncAnimButtons();
}

function syncAnimButtons() {
  const sel = document.getElementById('anim-select');
  if (sel) sel.value = animName || '';           // 下拉框跟随当前播放的动画
  const stop = document.getElementById('anim-stop');
  if (stop) stop.classList.toggle('active', animName === null);
}

// ---------- 一键自动演示（第12步：把整个演示剧本串成一次播放） ----------
let demoRunning = false, demoCancelled = false;
const _sleep = ms => new Promise(r => setTimeout(r, ms));

async function runDemo() {
  if (demoRunning) { demoCancelled = true; return; }   // 再点一次 = 停止
  demoRunning = true; demoCancelled = false;
  const btn = document.getElementById('btn-demo');
  const setBtn = t => { btn.textContent = t; };
  setBtn('■ 停止演示');
  // 分步等待：每步期间检查"停止"标记，随时可打断
  const step = async ms => {
    const t0 = performance.now();
    while (performance.now() - t0 < ms) {
      if (demoCancelled) { demoRunning = false; setBtn('▶️ 自动演示'); return false; }
      await _sleep(80);
    }
    return true;
  };

  goHome(); switchTab('interactions'); stopAnim();
  if (!await step(1800)) return;        // 开场：呼吸待机 + 交互列表
  selectEdge(1);                        // 坐沙发：相机聚焦 + 播放坐下动画
  if (!await step(3800)) return;
  selectEdge(6);                        // 触摸书架：相机飞过去 + 触摸姿态
  if (!await step(3200)) return;
  const q = document.getElementById('query');
  q.value = '靠墙'; q.dispatchEvent(new Event('input'));   // 中文查询联动
  if (!await step(2800)) return;
  q.value = ''; q.dispatchEvent(new Event('input'));
  playAnim('walk');                     // 原地走路
  if (!await step(3000)) return;
  switchTab('stats');                   // 统计面板：类型分布 + 图谱规模
  if (!await step(3200)) return;
  goHome(); stopAnim(); switchTab('objects');
  demoRunning = false; setBtn('▶️ 自动演示');
}

// ---------- UI 杂项 ----------
function switchTab(name) {
  document.querySelectorAll('#tabs .tab').forEach(t =>
    t.classList.toggle('active', t.dataset.tab === name));
  document.querySelectorAll('.panel').forEach(p =>
    p.classList.toggle('active', p.id === `panel-${name}`));
}

function setListActive(box, div, on) {
  [...box.children].forEach(x => x.classList.remove('active'));
  if (on) div.classList.add('active');
}

let pendingLoad = 2;                 // knowledge.json + scene.glb
function hideLoading() {
  if (--pendingLoad <= 0) {
    const el = document.getElementById('loading');
    if (el) el.remove();
  }
}

function bindUI() {
  document.querySelectorAll('#tabs .tab').forEach(t =>
    t.onclick = () => switchTab(t.dataset.tab));
  document.getElementById('btn-home').onclick = goHome;
  document.getElementById('btn-demo').onclick = runDemo;   // 一键自动演示（第12步）
  // 查询框：输入即检索（第6步）
  const q = document.getElementById('query');
  q.addEventListener('input', () => applySearch(q.value));
  document.getElementById('query-clear').onclick = () => {
    q.value = '';
    applySearch('');
    q.focus();
  };
  const toggle = document.getElementById('panel-toggle');
  toggle.onclick = () => {
    const sb = document.getElementById('sidebar');
    const collapsed = sb.classList.toggle('collapsed');
    toggle.textContent = collapsed ? '▲ 展开面板' : '▼ 收起面板';
  };
  // 移动端默认收起
  if (matchMedia('(max-width: 768px)').matches) {
    document.getElementById('sidebar').classList.add('collapsed');
    toggle.textContent = '▲ 展开面板';
  }
}

// ---------- 主循环 ----------
function animate() {
  requestAnimationFrame(animate);
  if (animMixer) animMixer.update(clock.getDelta());   // 推进人物动画
  if (camAnim) {                      // 相机缓动
    const k = Math.min(1, (performance.now() - camAnim.t0) / camAnim.dur);
    const s = k * k * (3 - 2 * k);    // smoothstep
    controls.target.lerpVectors(camAnim.fromT, camAnim.toT, s);
    camera.position.lerpVectors(camAnim.fromP, camAnim.toP, s);
    if (k >= 1) camAnim = null;
  }
  const t = performance.now();
  markers.forEach((m, i) => {         // 查询命中脉冲 / 未命中缩小 / 选中强脉冲
    let s = m.userData.filteredOut ? 0.55 : 1;
    if (searchMatches && searchMatches.includes(i)) s = 1 + 0.18 * Math.sin(t / 200);
    if (i === selectedEdgeIdx) s = 1 + 0.3 * Math.sin(t / 160);
    m.scale.setScalar(s);
  });
  controls.update();
  renderer.render(scene, camera);
}

// ---------- 启动 ----------
init();
bindUI();
loadKnowledge().then(() => { hideLoading(); if (animManifest) buildStats(); });
loadSceneGLB();
loadAnimManifest().then(() => { if (kg) buildStats(); });   // 人物动画（第7步增强）

// 调试句柄（浏览器控制台可用 __viewer 检查状态）
window.__viewer = {
  get state() { return { objects: objectMeshes.size, pose: currentPose,
                         edges: interEdges.length, selected: selectedEdgeIdx }; },
  meshInfo() {
    return [...objectMeshes.entries()].map(([id, m]) => ({
      id, emissive: m.material.emissive.getHexString(),
      intensity: m.material.emissiveIntensity,
      shared: m.material,
    }));
  },
  selectEdge, selectObject: id => setObjectHighlight(id, true),
  applySearch: q => applySearch(q),
  playAnim: n => playAnim(n), stopAnim: () => stopAnim(),
  get animDebug() {
    if (!animMesh) return null;
    const g = animMesh.geometry;
    const inf = animMesh.morphTargetInfluences;
    return {
      influences: inf.slice(0, 4).map(v => +v.toFixed(2)),
      nInfluences: inf.length,
      nonzero: inf.map((v, i) => [i, +v.toFixed(2)]).filter(x => x[1] > 0.01).slice(0, 5),
      actionTime: animAction ? +animAction.time.toFixed(2) : null,
      actionRunning: animAction ? animAction.isRunning() : null,
      paused: animAction ? animAction.paused : null,
      pos0: Array.from(g.attributes.position.array.slice(0, 6)).map(v => +v.toFixed(2)),
      nMorph: g.morphAttributes.position.length,
      relative: g.morphTargetsRelative,
      count: g.attributes.position.count,
      visible: animMesh.visible,
      inScene: animMesh.parent === scene,
    };
  },
};
