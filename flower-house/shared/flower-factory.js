import * as THREE from "three";
import {
  petalMaterial,
  leafMaterial,
  stemMaterial,
  ceramicMaterial,
  soilMaterial,
  mossMaterial,
  waterMaterial,
  brassMaterial
} from "./materials.js";

const TAU = Math.PI * 2;
const WHITE = 0xffffff;

/* ------------------------------------------------------------------ */
/* Small utilities                                                     */
/* ------------------------------------------------------------------ */

function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function hashSeed(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function tube(points, radius, color, segments = 24, radial = 7) {
  const curve = new THREE.CatmullRomCurve3(points);
  const geo = new THREE.TubeGeometry(curve, segments, radius, radial, false);
  const mesh = new THREE.Mesh(geo, stemMaterial(color));
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

function potMesh({ height = 0.2, top = 0.15, bottom = 0.11, color = "#d8c9b5", water = false, band = "#8a6f52" }) {
  const group = new THREE.Group();
  const profile = [
    new THREE.Vector2(bottom * 0.86, 0.004),
    new THREE.Vector2(bottom, height * 0.16),
    new THREE.Vector2(top * 0.9, height * 0.86),
    new THREE.Vector2(top, height * 0.97),
    new THREE.Vector2(top * 0.96, height * 1.01)
  ];
  const bowl = new THREE.Mesh(new THREE.LatheGeometry(profile, 36), ceramicMaterial(color));
  bowl.castShadow = true;
  bowl.receiveShadow = true;
  group.add(bowl);

  const rim = new THREE.Mesh(
    new THREE.TorusGeometry(top * 0.985, 0.011, 8, 36),
    ceramicMaterial(color, { clearcoat: 0.6 })
  );
  rim.rotation.x = Math.PI / 2;
  rim.position.y = height * 0.985;
  rim.castShadow = true;
  group.add(rim);

  const glaze = new THREE.Mesh(
    new THREE.TorusGeometry(top * 0.975, 0.0055, 6, 36),
    new THREE.MeshStandardMaterial({ color: band, roughness: 0.42, metalness: 0.08 })
  );
  glaze.rotation.x = Math.PI / 2;
  glaze.position.y = height * 0.9;
  glaze.castShadow = true;
  group.add(glaze);

  const soil = new THREE.Mesh(
    new THREE.CircleGeometry(top * 0.91, 32),
    soilMaterial()
  );
  soil.rotation.x = -Math.PI / 2;
  soil.position.y = height * 0.93;
  soil.receiveShadow = true;
  group.add(soil);

  if (water) {
    const surface = new THREE.Mesh(
      new THREE.CircleGeometry(top * 0.88, 36),
      waterMaterial()
    );
    surface.rotation.x = -Math.PI / 2;
    surface.position.y = height * 0.96;
    group.add(surface);
  } else {
    const moss = new THREE.Mesh(
      new THREE.SphereGeometry(top * 0.86, 24, 12, 0, TAU, 0, Math.PI / 2),
      mossMaterial()
    );
    moss.scale.y = 0.14;
    moss.position.y = height * 0.925;
    moss.receiveShadow = true;
    group.add(moss);
  }

  return { group, height, top };
}

/* ------------------------------------------------------------------ */
/* Normalized petal / leaf geometry                                   */
/* ------------------------------------------------------------------ */

function petalGeometry(cup = 0.24, curl = 0.0, depth = 0.022) {
  const shape = new THREE.Shape();
  shape.moveTo(0, 0);
  shape.bezierCurveTo(1.02, 0.16, 0.86, 0.72, 0, 1);
  shape.bezierCurveTo(-0.86, 0.72, -1.02, 0.16, 0, 0);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: true,
    bevelSize: depth * 0.55,
    bevelThickness: depth * 0.55,
    bevelSegments: 2,
    curveSegments: 9,
    steps: 1
  });
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i += 1) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const t = Math.max(0, Math.min(1, y));
    const bend = cup * Math.sin(Math.PI * t) + curl * t * t;
    pos.setZ(i, z + bend + Math.abs(x) * 0.035 * Math.sin(Math.PI * t));
  }
  geo.computeVertexNormals();
  return geo;
}

const PETAL_GEO = petalGeometry(0.24, 0.0, 0.022);
const LEAF_GEO = (() => {
  const shape = new THREE.Shape();
  shape.moveTo(0, 0);
  shape.bezierCurveTo(0.8, 0.18, 0.62, 0.72, 0, 1);
  shape.bezierCurveTo(-0.62, 0.72, -0.8, 0.18, 0, 0);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.01,
    bevelEnabled: true,
    bevelSize: 0.005,
    bevelThickness: 0.005,
    bevelSegments: 1,
    curveSegments: 8,
    steps: 1
  });
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i += 1) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const t = Math.max(0, Math.min(1, y));
    pos.setZ(i, z + 0.09 * Math.sin(Math.PI * t) + Math.abs(x) * 0.02 * t);
  }
  geo.computeVertexNormals();
  return geo;
})();

const PETAL_MAT = petalMaterial(WHITE, { sheen: 0.38, roughness: 0.52 });
const LEAF_MAT = leafMaterial(WHITE, { roughness: 0.58 });
const LEAF_MAT_GLOSSY = leafMaterial(WHITE, { roughness: 0.34, glossy: true });

/* ------------------------------------------------------------------ */
/* Instancing from temporary authored meshes                          */
/* ------------------------------------------------------------------ */

function instancedFromTemp(tempRoot, material, kind = "petal") {
  const meshes = [];
  tempRoot.updateMatrixWorld(true);
  tempRoot.traverse((o) => {
    if (o.isMesh && o.userData.instanceKind === kind) meshes.push(o);
  });
  if (!meshes.length) return null;
  const inst = new THREE.InstancedMesh(meshes[0].geometry, material, meshes.length);
  const m = new THREE.Matrix4();
  const c = new THREE.Color();
  meshes.forEach((mesh, i) => {
    m.copy(mesh.matrixWorld);
    inst.setMatrixAt(i, m);
    c.set(mesh.userData.tint || WHITE);
    inst.setColorAt(i, c);
  });
  inst.instanceMatrix.needsUpdate = true;
  if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
  inst.castShadow = true;
  inst.receiveShadow = false;
  inst.frustumCulled = false;
  return inst;
}

/* ------------------------------------------------------------------ */
/* Authored blossom / leaf helpers                                     */
/* ------------------------------------------------------------------ */

function addBlossom(tempRoot, {
  x = 0, y = 0, z = 0,
  rx = 0, ry = 0, rz = 0,
  scale = 1,
  petalCount = 5,
  layers = 1,
  len = 0.045,
  width = 0.028,
  cup = 0.24,
  tilt = 0.55,
  colors = [WHITE],
  centerColor = 0xf3c85a,
  stamens = 0
}) {
  const blossom = new THREE.Group();
  blossom.position.set(x, y, z);
  blossom.rotation.set(rx, ry, rz);
  blossom.scale.setScalar(scale);

  for (let l = 0; l < layers; l += 1) {
    const count = petalCount;
    const layerTilt = tilt + l * 0.16;
    const s = 1 - l * 0.1;
    for (let i = 0; i < count; i += 1) {
      const pivot = new THREE.Group();
      pivot.rotation.y = (i / count) * TAU + l * 0.28;
      const petal = new THREE.Mesh(PETAL_GEO, PETAL_MAT);
      petal.userData.instanceKind = "petal";
      petal.userData.tint = colors[(l + i) % colors.length];
      petal.rotation.x = layerTilt;
      petal.position.y = l * 0.0025;
      petal.scale.set(width * s, len * s, len * s);
      pivot.add(petal);
      blossom.add(pivot);
    }
  }

  if (stamens > 0) {
    const stamenMat = new THREE.MeshStandardMaterial({
      color: centerColor,
      roughness: 0.5,
      emissive: centerColor,
      emissiveIntensity: 0.2
    });
    for (let i = 0; i < stamens; i += 1) {
      const a = (i / stamens) * TAU;
      const s = new THREE.Mesh(new THREE.CylinderGeometry(0.0015, 0.0022, len * 0.55, 5), stamenMat);
      s.position.set(Math.cos(a) * len * 0.18, len * 0.22, Math.sin(a) * len * 0.18);
      s.rotation.z = Math.cos(a) * 0.45;
      s.rotation.x = Math.sin(a) * 0.45;
      s.castShadow = true;
      blossom.add(s);
    }
    const core = new THREE.Mesh(
      new THREE.SphereGeometry(len * 0.16, 10, 8),
      stamenMat
    );
    core.position.y = len * 0.05;
    core.scale.y = 0.65;
    core.castShadow = true;
    blossom.add(core);
  }

  tempRoot.add(blossom);
  return blossom;
}

function addLeaf(tempRoot, {
  x = 0, y = 0, z = 0,
  rx = 0, ry = 0, rz = 0,
  len = 0.12, width = 0.05, tint = 0x5f7356
}) {
  const leaf = new THREE.Mesh(LEAF_GEO, LEAF_MAT);
  leaf.userData.instanceKind = "leaf";
  leaf.userData.tint = tint;
  leaf.position.set(x, y, z);
  leaf.rotation.set(rx, ry, rz);
  leaf.scale.set(width, len, len);
  tempRoot.add(leaf);
  return leaf;
}

/* ------------------------------------------------------------------ */
/* Flower factories                                                    */
/* ------------------------------------------------------------------ */

function makePlum(entry) {
  const group = new THREE.Group();
  const pot = potMesh({ height: 0.19, top: 0.145, bottom: 0.105, color: entry.palette.pot, band: entry.palette.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const rand = rng(hashSeed(entry.id));
  const temp = new THREE.Group();
  const p = entry.palette;

  const trunkTop = new THREE.Vector3(0.015, 0.52, 0.01);
  plant.add(tube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.03, 0.16, 0.01),
    new THREE.Vector3(0.01, 0.33, -0.01),
    trunkTop
  ], 0.018, p.branch, 20, 7));

  const branchTips = [];
  const anchors = [
    { a: 0, y: 0.2, len: 0.32, lift: 0.34 },
    { a: 2.2, y: 0.3, len: 0.3, lift: 0.3 },
    { a: 4.1, y: 0.38, len: 0.34, lift: 0.26 }
  ];
  for (let i = 0; i < anchors.length; i += 1) {
    const b = anchors[i];
    const start = new THREE.Vector3(0.01, b.y, 0.0);
    const mid = new THREE.Vector3(Math.cos(b.a) * b.len * 0.55, b.y + b.lift * 0.55, Math.sin(b.a) * b.len * 0.55);
    const end = new THREE.Vector3(Math.cos(b.a) * b.len, b.y + b.lift, Math.sin(b.a) * b.len);
    plant.add(tube([start, mid, end], 0.010, p.branch, 14, 6));
    branchTips.push(end);

    // twigs and blossoms
    for (let t = 0; t < 4; t += 1) {
      const twigEnd = end.clone().add(new THREE.Vector3(
        (rand() - 0.5) * 0.18,
        0.08 + rand() * 0.1,
        (rand() - 0.5) * 0.18
      ));
      plant.add(tube([end, end.clone().lerp(twigEnd, 0.55).add(new THREE.Vector3(0, 0.02, 0)), twigEnd], 0.0055, p.branch, 10, 5));
      const count = 3 + Math.floor(rand() * 3);
      for (let c = 0; c < count; c += 1) {
        const tPos = end.clone().lerp(twigEnd, 0.45 + rand() * 0.55);
        const blossom = addBlossom(temp, {
          x: tPos.x,
          y: tPos.y,
          z: tPos.z,
          rx: (rand() - 0.5) * 0.5,
          ry: rand() * TAU,
          rz: (rand() - 0.5) * 0.4,
          scale: 0.95 + rand() * 0.35,
          petalCount: 5,
          layers: 2,
          len: 0.058 + rand() * 0.016,
          width: 0.038 + rand() * 0.008,
          tilt: 0.6 + rand() * 0.2,
          colors: [p.petal, p.petalDeep],
          centerColor: 0xeac66f,
          stamens: 0
        });
        blossom.userData.phase = rand() * TAU;
      }
    }
  }

  // terminal blossoms
  addBlossom(temp, {
    x: trunkTop.x,
    y: trunkTop.y + 0.03,
    z: trunkTop.z,
    ry: 0.4,
    scale: 1.1,
    petalCount: 5,
    layers: 2,
    len: 0.062,
    width: 0.040,
    tilt: 0.62,
    colors: [p.petal, p.petalDeep],
    stamens: 0
  });

  const petals = instancedFromTemp(temp, PETAL_MAT, "petal");
  if (petals) plant.add(petals);

  // buds
  const budMat = new THREE.MeshPhysicalMaterial({
    color: p.petalDeep,
    roughness: 0.48,
    clearcoat: 0.2,
    clearcoatRoughness: 0.5
  });
  for (let i = 0; i < 10; i += 1) {
    const bud = new THREE.Mesh(new THREE.SphereGeometry(0.014, 10, 8), budMat);
    const tip = branchTips[i % branchTips.length];
    bud.position.set(tip.x + (rand() - 0.5) * 0.12, tip.y + 0.06 + rand() * 0.1, tip.z + (rand() - 0.5) * 0.12);
    bud.scale.set(0.8, 1.3, 0.8);
    bud.castShadow = true;
    plant.add(bud);
  }

  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.3, 12, 10),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.set(0, 0.45, 0);
  hit.userData.flowerId = entry.id;
  plant.add(hit);

  plant.userData.sway = { phase: 0.4, amount: 0.012 };
  return { group, pickables: [hit], plant };
}

function makeLotus(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = potMesh({ height: 0.095, top: 0.27, bottom: 0.21, color: p.pot, water: true, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height * 0.96;
  group.add(plant);

  const rand = rng(hashSeed(entry.id));
  const temp = new THREE.Group();

  // lily pads
  const padShape = new THREE.Shape();
  padShape.moveTo(0, 0);
  padShape.absarc(0, 0, 1, 0.34, TAU - 0.34, false);
  padShape.lineTo(0, 0);
  const padGeo = new THREE.ShapeGeometry(padShape, 32);
  const padMat = new THREE.MeshPhysicalMaterial({
    color: p.leaf,
    roughness: 0.42,
    clearcoat: 0.25,
    clearcoatRoughness: 0.4,
    side: THREE.DoubleSide
  });
  for (let i = 0; i < 5; i += 1) {
    const pad = new THREE.Mesh(padGeo, padMat);
    const a = (i / 4) * TAU + rand() * 0.6;
    const r = 0.09 + rand() * 0.06;
    pad.position.set(Math.cos(a) * r, 0.006 + i * 0.001, Math.sin(a) * r);
    pad.rotation.x = -Math.PI / 2;
    pad.rotation.z = rand() * TAU;
    pad.scale.setScalar(0.075 + rand() * 0.03);
    pad.castShadow = true;
    pad.receiveShadow = true;
    plant.add(pad);
  }

  // stem and flower
  plant.add(tube([
    new THREE.Vector3(0.02, 0.01, 0.01),
    new THREE.Vector3(0.03, 0.2, 0.03),
    new THREE.Vector3(0.0, 0.42, 0.0)
  ], 0.012, p.branch, 18, 6));

  addBlossom(temp, {
    x: 0.0,
    y: 0.44,
    z: 0.0,
    ry: 0.2,
    scale: 1.15,
    petalCount: 9,
    layers: 4,
    len: 0.17,
    width: 0.058,
    tilt: 0.5,
    colors: [p.petalDeep, p.petal, p.petal, p.petalDeep],
    centerColor: 0xd8b25c,
    stamens: 0
  });

  // seed pod
  const pod = new THREE.Mesh(
    new THREE.CylinderGeometry(0.027, 0.022, 0.042, 18),
    new THREE.MeshPhysicalMaterial({ color: 0x9fae7a, roughness: 0.5, clearcoat: 0.2 })
  );
  pod.position.set(0, 0.47, 0);
  pod.castShadow = true;
  plant.add(pod);
  const podTop = new THREE.Mesh(
    new THREE.CylinderGeometry(0.030, 0.027, 0.009, 18),
    new THREE.MeshStandardMaterial({ color: 0xc3c78a, roughness: 0.6 })
  );
  podTop.position.set(0, 0.494, 0);
  plant.add(podTop);

  // stamens
  const stamenMat = new THREE.MeshStandardMaterial({ color: 0xf2cf74, roughness: 0.45 });
  for (let i = 0; i < 14; i += 1) {
    const a = (i / 14) * TAU;
    const s = new THREE.Mesh(new THREE.CylinderGeometry(0.0012, 0.0018, 0.05, 5), stamenMat);
    s.position.set(Math.cos(a) * 0.042, 0.49, Math.sin(a) * 0.042);
    s.rotation.z = Math.cos(a) * 0.55;
    s.rotation.x = Math.sin(a) * 0.55;
    s.castShadow = true;
    plant.add(s);
  }

  // bud
  plant.add(tube([
    new THREE.Vector3(-0.12, 0.01, 0.08),
    new THREE.Vector3(-0.14, 0.18, 0.1),
    new THREE.Vector3(-0.1, 0.3, 0.07)
  ], 0.008, p.branch, 12, 5));
  addBlossom(temp, {
    x: -0.1,
    y: 0.31,
    z: 0.07,
    ry: 0.8,
    scale: 0.65,
    petalCount: 5,
    layers: 2,
    len: 0.13,
    width: 0.04,
    tilt: 0.16,
    colors: [p.petalDeep, p.petal],
    stamens: 0
  });

  const petals = instancedFromTemp(temp, PETAL_MAT, "petal");
  if (petals) plant.add(petals);

  // ripples
  const ripples = [];
  const rippleMat = new THREE.MeshBasicMaterial({
    color: 0xeaf7ef,
    transparent: true,
    opacity: 0.5,
    depthWrite: false,
    side: THREE.DoubleSide
  });
  for (let i = 0; i < 3; i += 1) {
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.03, 0.034, 32), rippleMat.clone());
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(0.02 + i * 0.03, 0.007 + i * 0.001, 0.03 - i * 0.02);
    ring.userData.phase = i * 1.7;
    plant.add(ring);
    ripples.push(ring);
  }

  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.32, 12, 10),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.set(0, 0.3, 0);
  hit.userData.flowerId = entry.id;
  plant.add(hit);

  plant.userData.sway = { phase: 1.1, amount: 0.008 };
  plant.userData.ripples = ripples;
  return { group, pickables: [hit], plant };
}

function makeRose(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = potMesh({ height: 0.2, top: 0.14, bottom: 0.1, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();

  plant.add(tube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.02, 0.22, 0.02),
    new THREE.Vector3(-0.02, 0.4, 0.01),
    new THREE.Vector3(0.01, 0.56, 0)
  ], 0.013, p.branch, 20, 6));

  // leaves on the stem
  const leafSpots = [0.12, 0.19, 0.26, 0.33, 0.4, 0.47, 0.53];
  for (let i = 0; i < leafSpots.length; i += 1) {
    const y = leafSpots[i];
    const a = i * 1.9;
    addLeaf(temp, {
      x: Math.cos(a) * 0.02,
      y,
      z: Math.sin(a) * 0.02,
      rx: -0.9,
      ry: a,
      rz: 0.35,
      len: 0.12 + (i % 2) * 0.01,
      width: 0.05,
      tint: i % 2 === 0 ? 0x6f8a5c : p.leaf
    });
  }

  // basal foliage
  for (let i = 0; i < 5; i += 1) {
    const a = i * 1.35;
    addLeaf(temp, {
      x: Math.cos(a) * 0.035,
      y: 0.05 + i * 0.012,
      z: Math.sin(a) * 0.035,
      rx: -0.55,
      ry: a,
      rz: 0.55,
      len: 0.13,
      width: 0.05,
      tint: 0x7d9a6a
    });
  }

  // side buds
  for (let i = 0; i < 2; i += 1) {
    const a = 0.7 + i * 2.8;
    const start = new THREE.Vector3(0.0, 0.36 + i * 0.04, 0);
    const end = new THREE.Vector3(Math.cos(a) * 0.13, 0.5 + i * 0.05, Math.sin(a) * 0.13);
    plant.add(tube([start, start.clone().lerp(end, 0.6), end], 0.007, p.branch, 10, 5));
    addBlossom(temp, {
      x: end.x,
      y: end.y,
      z: end.z,
      ry: a,
      scale: 0.78,
      petalCount: 6,
      layers: 3,
      len: 0.1,
      width: 0.055,
      tilt: 0.3,
      colors: [p.petalDeep, p.petal],
      stamens: 0
    });
  }

  // main rose
  addBlossom(temp, {
    x: 0.01,
    y: 0.58,
    z: 0,
    ry: 0.3,
    scale: 1.15,
    petalCount: 8,
    layers: 4,
    len: 0.12,
    width: 0.066,
    tilt: 0.24,
    colors: [p.petalDeep, p.petalDeep, p.petal, p.petal],
    centerColor: 0x8f3d3d,
    stamens: 0
  });

  const petals = instancedFromTemp(temp, PETAL_MAT, "petal");
  if (petals) plant.add(petals);
  const leaves = instancedFromTemp(temp, LEAF_MAT, "leaf");
  if (leaves) plant.add(leaves);

  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.28, 12, 10),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.set(0, 0.45, 0);
  hit.userData.flowerId = entry.id;
  plant.add(hit);

  plant.userData.sway = { phase: 2.2, amount: 0.009 };
  return { group, pickables: [hit], plant };
}

function makeCamellia(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = potMesh({ height: 0.2, top: 0.16, bottom: 0.11, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();
  const rand = rng(hashSeed(entry.id));

  plant.add(tube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.02, 0.2, 0.02),
    new THREE.Vector3(0.01, 0.36, 0)
  ], 0.016, p.branch, 16, 7));

  const tips = [];
  for (let b = 0; b < 3; b += 1) {
    const a = b * 2.1 + 0.4;
    const start = new THREE.Vector3(0.01, 0.24 + b * 0.05, 0);
    const end = new THREE.Vector3(Math.cos(a) * 0.2, 0.5 + b * 0.07, Math.sin(a) * 0.2);
    plant.add(tube([start, start.clone().lerp(end, 0.55), end], 0.009, p.branch, 12, 6));
    tips.push(end);

    for (let l = 0; l < 4; l += 1) {
      const t = 0.35 + l * 0.22;
      const pos = start.clone().lerp(end, t);
      addLeaf(temp, {
        x: pos.x,
        y: pos.y,
        z: pos.z,
        rx: -0.8 + rand() * 0.2,
        ry: a + (rand() - 0.5) * 0.6,
        rz: 0.3,
        len: 0.13 + rand() * 0.03,
        width: 0.05,
        tint: p.leaf
      });
    }
  }

  // three flowers
  for (let f = 0; f < 4; f += 1) {
    const tip = tips[f % tips.length];
    addBlossom(temp, {
      x: tip.x + (f === 1 ? 0.01 : 0),
      y: tip.y + 0.02,
      z: tip.z,
      rx: (rand() - 0.5) * 0.2,
      ry: f * 1.4,
      scale: 1.0 + rand() * 0.2,
      petalCount: 8,
      layers: 4,
      len: 0.125,
      width: 0.075,
      tilt: 0.42,
      colors: [p.petalDeep, p.petal, p.petal, p.petalDeep],
      centerColor: 0xe6c36b,
      stamens: 7
    });
  }

  const petals = instancedFromTemp(temp, PETAL_MAT, "petal");
  if (petals) plant.add(petals);
  const leaves = instancedFromTemp(temp, LEAF_MAT_GLOSSY, "leaf");
  if (leaves) plant.add(leaves);

  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.3, 12, 10),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.set(0, 0.5, 0);
  hit.userData.flowerId = entry.id;
  plant.add(hit);

  plant.userData.sway = { phase: 3.0, amount: 0.01 };
  return { group, pickables: [hit], plant };
}

function makeLily(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = potMesh({ height: 0.2, top: 0.15, bottom: 0.105, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();

  plant.add(tube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.015, 0.24, 0.01),
    new THREE.Vector3(-0.01, 0.5, 0),
    new THREE.Vector3(0.005, 0.74, 0)
  ], 0.013, p.branch, 22, 6));

  // lance leaves
  for (let i = 0; i < 6; i += 1) {
    const y = 0.11 + i * 0.1;
    const a = i * 1.6;
    addLeaf(temp, {
      x: 0,
      y,
      z: 0,
      rx: -0.25,
      ry: a,
      rz: 0.9,
      len: 0.19 + i * 0.01,
      width: 0.035,
      tint: p.leaf
    });
  }

  // basal leaves
  for (let i = 0; i < 4; i += 1) {
    const a = i * 1.6 + 0.4;
    addLeaf(temp, {
      x: Math.cos(a) * 0.03,
      y: 0.05 + i * 0.01,
      z: Math.sin(a) * 0.03,
      rx: -0.35,
      ry: a,
      rz: 0.85,
      len: 0.15,
      width: 0.04,
      tint: 0x7c9464
    });
  }

  // main lily
  addBlossom(temp, {
    x: 0.005,
    y: 0.76,
    z: 0,
    ry: 0.2,
    scale: 1.1,
    petalCount: 3,
    layers: 2,
    len: 0.22,
    width: 0.065,
    tilt: 0.6,
    colors: [p.petal, p.petalDeep, p.petal],
    centerColor: 0xf4c66a,
    stamens: 0
  });

  // stamens
  const stamenMat = new THREE.MeshStandardMaterial({ color: 0xf0b451, roughness: 0.5 });
  for (let i = 0; i < 6; i += 1) {
    const a = (i / 6) * TAU;
    const filament = new THREE.Mesh(new THREE.CylinderGeometry(0.0015, 0.002, 0.085, 5), stamenMat);
    filament.position.set(Math.cos(a) * 0.035, 0.82, Math.sin(a) * 0.035);
    filament.rotation.z = Math.cos(a) * 0.65;
    filament.rotation.x = Math.sin(a) * 0.65;
    filament.castShadow = true;
    plant.add(filament);
    const anther = new THREE.Mesh(new THREE.SphereGeometry(0.006, 8, 6), new THREE.MeshStandardMaterial({ color: 0xb8612d, roughness: 0.45 }));
    anther.position.set(Math.cos(a) * 0.075, 0.85, Math.sin(a) * 0.075);
    plant.add(anther);
  }
  const pistil = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.006, 0.09, 8), new THREE.MeshStandardMaterial({ color: 0x9aa56b, roughness: 0.5 }));
  pistil.position.set(0, 0.82, 0);
  plant.add(pistil);

  // side bud
  plant.add(tube([
    new THREE.Vector3(0.06, 0.02, 0.02),
    new THREE.Vector3(0.1, 0.24, 0.04),
    new THREE.Vector3(0.08, 0.4, 0.02)
  ], 0.007, p.branch, 12, 5));
  addBlossom(temp, {
    x: 0.08,
    y: 0.41,
    z: 0.02,
    ry: 0.7,
    scale: 0.7,
    petalCount: 3,
    layers: 2,
    len: 0.18,
    width: 0.05,
    tilt: 0.5,
    colors: [p.petal, p.petalDeep],
    stamens: 0
  });

  const petals = instancedFromTemp(temp, PETAL_MAT, "petal");
  if (petals) plant.add(petals);
  const leaves = instancedFromTemp(temp, LEAF_MAT, "leaf");
  if (leaves) plant.add(leaves);

  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.3, 12, 10),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.set(0, 0.55, 0);
  hit.userData.flowerId = entry.id;
  plant.add(hit);

  plant.userData.sway = { phase: 1.7, amount: 0.011 };
  return { group, pickables: [hit], plant };
}

const FACTORIES = {
  branch: makePlum,
  lotus: makeLotus,
  rose: makeRose,
  camellia: makeCamellia,
  lily: makeLily
};

export function createFlower(entry, opts = {}) {
  const factory = FACTORIES[entry.model?.archetype] || makePlum;
  const result = factory(entry);
  const scale = opts.scale ?? 1;
  result.group.scale.setScalar(scale);
  result.group.userData.entry = entry;
  result.plant.userData.entry = entry;
  return result;
}

export { PETAL_GEO, LEAF_GEO };
