import * as THREE from "three";
import {
  petalSurfaceMaterial,
  leafSurfaceMaterial,
  leafSimpleMaterial,
  barkMaterial,
  ceramicMaterial,
  soilMaterial,
  mossMaterial,
  waterMaterial,
  stemMaterial,
  brassMaterial
} from "./materials.js";

const TAU = Math.PI * 2;
const WHITE = 0xffffff;
let QUALITY = 1;
function q(high, low) { return QUALITY < 0.8 ? low : high; }

/* ------------------------------------------------------------------ */
/* Deterministic random                                                */
/* ------------------------------------------------------------------ */

function hashSeed(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function rng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

/* ------------------------------------------------------------------ */
/* Parametric petal and leaf surfaces                                  */
/* ------------------------------------------------------------------ */

function buildSurface({
  length = 1,
  width = 1,
  cup = 0.28,
  curl = 0.1,
  twist = 0.06,
  tip = 0.6,
  midrib = 0.025,
  wave = 0,
  serrate = 0,
  uPower = 0.82,
  segmentsU = 12,
  segmentsV = 8,
  thickness = 0
}) {
  const positions = [];
  const uvs = [];
  const indices = [];
  const layers = thickness > 0 ? 2 : 1;
  const grid = (segmentsU + 1) * (segmentsV + 1);

  for (let layer = 0; layer < layers; layer += 1) {
    const zOffset = layer === 0 ? 0 : -thickness;
    for (let iu = 0; iu <= segmentsU; iu += 1) {
      const u = iu / segmentsU;
      const profile = Math.pow(Math.sin(Math.PI * Math.pow(u, uPower)), tip);
      let halfWidth = width * profile;
      if (serrate > 0) halfWidth *= 1 + serrate * Math.sin(u * 34) * (1 - u * 0.4);
      for (let iv = 0; iv <= segmentsV; iv += 1) {
        const v = (iv / segmentsV) * 2 - 1;
        let x = v * halfWidth;
        if (wave > 0) x += wave * Math.sin(6 * Math.PI * u + v * 2) * 0.05 * width;
        const y = u * length;
        const z =
          cup * length * Math.sin(Math.PI * u) * (1 - 0.55 * v * v) +
          curl * length * u * u +
          twist * length * v * u +
          midrib * length * (1 - Math.abs(v)) * Math.sin(Math.PI * u);
        positions.push(x, y, z + zOffset);
        uvs.push(v * 0.5 + 0.5, u);
      }
    }
  }

  for (let iu = 0; iu < segmentsU; iu += 1) {
    for (let iv = 0; iv < segmentsV; iv += 1) {
      const a = iu * (segmentsV + 1) + iv;
      const b = a + 1;
      const c = a + segmentsV + 1;
      const d = c + 1;
      indices.push(a, b, c, b, d, c);
    }
  }

  if (layers === 2) {
    for (let iu = 0; iu < segmentsU; iu += 1) {
      for (let iv = 0; iv < segmentsV; iv += 1) {
        const a = grid + iu * (segmentsV + 1) + iv;
        const b = a + 1;
        const c = a + segmentsV + 1;
        const d = c + 1;
        indices.push(a, c, b, b, c, d);
      }
    }

    // side walls: v = -1 and v = +1
    for (let iu = 0; iu < segmentsU; iu += 1) {
      for (const iv of [0, segmentsV]) {
        const a = iu * (segmentsV + 1) + iv;
        const c = (iu + 1) * (segmentsV + 1) + iv;
        const a2 = grid + a;
        const c2 = grid + c;
        indices.push(a, a2, c, c, a2, c2);
      }
    }
    // tip edge
    for (let iv = 0; iv < segmentsV; iv += 1) {
      const a = segmentsU * (segmentsV + 1) + iv;
      const b = a + 1;
      const a2 = grid + a;
      const b2 = grid + b;
      indices.push(a, b, a2, b, b2, a2);
    }
    // base edge
    for (let iv = 0; iv < segmentsV; iv += 1) {
      const a = iv;
      const b = a + 1;
      const a2 = grid + a;
      const b2 = grid + b;
      indices.push(a, a2, b, b, a2, b2);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function petalUnit(opts = {}) {
  return buildSurface({
    length: 1,
    width: 1,
    cup: opts.cup ?? 0.26,
    curl: opts.curl ?? 0.08,
    twist: opts.twist ?? 0.07,
    tip: opts.tip ?? 0.62,
    midrib: opts.midrib ?? 0.028,
    wave: opts.wave ?? 0.02,
    uPower: opts.uPower ?? 0.82,
    serrate: 0,
    segmentsU: opts.segmentsU ?? 14,
    segmentsV: opts.segmentsV ?? 9
  });
}

function solidPetalUnit(opts = {}) {
  const geo = new THREE.SphereGeometry(1, QUALITY < 0.8 ? 14 : 20, QUALITY < 0.8 ? 9 : 12);
  const pos = geo.attributes.position;
  const cup = opts.cup ?? 0.22;
  const curl = opts.curl ?? 0.04;
  const thickness = opts.thickness ?? 0.14;
  const midrib = opts.midrib ?? 0.02;
  const point = opts.shape === "point";
  for (let i = 0; i < pos.count; i += 1) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const t = (y + 1) * 0.5;
    const sx = point ? x * (0.58 + 0.42 * Math.sin(Math.PI * Math.max(0, Math.min(1, t)))) : x;
    const yy = Math.max(0, Math.min(1, t));
    const zz =
      z * thickness +
      cup * Math.sin(Math.PI * yy) * (1 - 0.55 * x * x) +
      curl * yy * yy +
      midrib * (1 - Math.abs(x)) * Math.sin(Math.PI * yy);
    pos.setXYZ(i, sx, yy, zz);
  }
  geo.computeVertexNormals();
  // UVs: sphere UVs are already a reasonable radial map; keep them.
  return geo;
}

function leafUnit(opts = {}) {
  const geo = new THREE.SphereGeometry(1, QUALITY < 0.8 ? 12 : 16, QUALITY < 0.8 ? 7 : 9);
  const pos = geo.attributes.position;
  const midrib = opts.midrib ?? 0.035;
  for (let i = 0; i < pos.count; i += 1) {
    const x = pos.getX(i);
    const y = pos.getY(i);
    const z = pos.getZ(i);
    const t = Math.max(0, Math.min(1, (y + 1) * 0.5));
    const yy = t;
    const zz = z * 0.075 + midrib * (1 - Math.abs(x)) * Math.sin(Math.PI * yy);
    pos.setXYZ(i, x, yy, zz);
  }
  geo.computeVertexNormals();
  return geo;
}

/* ------------------------------------------------------------------ */
/* Tapered sweep tube (stems, branches, compound leaf rachis)          */
/* ------------------------------------------------------------------ */

function taperedTube(points, radiusStart, radiusEnd, material, opts = {}) {
  const curve = new THREE.CatmullRomCurve3(points, false, "catmullrom", 0.3);
  const segments = opts.segments || 20;
  const radial = opts.radial || 8;
  const frames = curve.computeFrenetFrames(segments, false);
  const positions = [];
  const normals = [];
  const uvs = [];
  const indices = [];

  for (let i = 0; i <= segments; i += 1) {
    const t = i / segments;
    const p = curve.getPointAt(t);
    const r = radiusStart * (1 - t) + radiusEnd * t;
    const N = frames.normals[i];
    const B = frames.binormals[i];
    for (let j = 0; j < radial; j += 1) {
      const a = (j / radial) * TAU;
      const nx = N.x * Math.cos(a) + B.x * Math.sin(a);
      const ny = N.y * Math.cos(a) + B.y * Math.sin(a);
      const nz = N.z * Math.cos(a) + B.z * Math.sin(a);
      positions.push(p.x + nx * r, p.y + ny * r, p.z + nz * r);
      normals.push(nx, ny, nz);
      uvs.push(j / radial, t);
    }
  }
  for (let i = 0; i < segments; i += 1) {
    for (let j = 0; j < radial; j += 1) {
      const a = i * radial + j;
      const b = i * radial + ((j + 1) % radial);
      const c = (i + 1) * radial + j;
      const d = (i + 1) * radial + ((j + 1) % radial);
      indices.push(a, b, c, b, d, c);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  const mesh = new THREE.Mesh(geo, material);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

/* ------------------------------------------------------------------ */
/* Pots                                                                */
/* ------------------------------------------------------------------ */

function makePot({ height = 0.2, top = 0.15, bottom = 0.11, color = "#d8c9b5", band = "#8a6f52" }) {
  const group = new THREE.Group();
  const profile = [
    new THREE.Vector2(0, 0.004),
    new THREE.Vector2(bottom * 0.7, 0.004),
    new THREE.Vector2(bottom * 1.02, 0.02),
    new THREE.Vector2(bottom * 1.1, height * 0.18),
    new THREE.Vector2(top * 1.08, height * 0.48),
    new THREE.Vector2(top * 0.98, height * 0.78),
    new THREE.Vector2(top, height * 0.94),
    new THREE.Vector2(top * 1.04, height * 0.98),
    new THREE.Vector2(top * 0.98, height)
  ];
  const body = new THREE.Mesh(new THREE.LatheGeometry(profile, 48), ceramicMaterial(color));
  body.castShadow = true;
  body.receiveShadow = true;
  group.add(body);

  const rim = new THREE.Mesh(new THREE.TorusGeometry(top * 1.01, 0.010, 8, 40), ceramicMaterial(color, { clearcoat: 0.65 }));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = height * 0.988;
  rim.castShadow = true;
  group.add(rim);

  const glaze = new THREE.Mesh(
    new THREE.TorusGeometry(top * 0.98, 0.0055, 6, 40),
    new THREE.MeshStandardMaterial({ color: band, roughness: 0.4, metalness: 0.08 })
  );
  glaze.rotation.x = Math.PI / 2;
  glaze.position.y = height * 0.84;
  glaze.castShadow = true;
  group.add(glaze);

  const saucer = new THREE.Mesh(
    new THREE.CylinderGeometry(bottom * 1.45, bottom * 1.52, 0.012, 40),
    ceramicMaterial(color)
  );
  saucer.position.y = 0.006;
  saucer.castShadow = true;
  group.add(saucer);

  const soil = new THREE.Mesh(new THREE.CircleGeometry(top * 0.92, 40), soilMaterial());
  soil.rotation.x = -Math.PI / 2;
  soil.position.y = height * 0.955;
  soil.receiveShadow = true;
  group.add(soil);

  const moss = new THREE.Mesh(
    new THREE.SphereGeometry(top * 0.86, 28, 14, 0, TAU, 0, Math.PI / 2),
    mossMaterial()
  );
  moss.scale.y = 0.13;
  moss.position.y = height * 0.945;
  moss.receiveShadow = true;
  group.add(moss);

  return { group, height, top };
}

function makeBowl({ height = 0.10, top = 0.27, color = "#cfd8ce", band = "#7f9a86" }) {
  const group = new THREE.Group();
  const profile = [
    new THREE.Vector2(0, 0.005),
    new THREE.Vector2(top * 0.55, 0.005),
    new THREE.Vector2(top * 0.9, height * 0.2),
    new THREE.Vector2(top * 0.98, height * 0.7),
    new THREE.Vector2(top, height * 0.95),
    new THREE.Vector2(top * 0.97, height)
  ];
  const body = new THREE.Mesh(new THREE.LatheGeometry(profile, 48), ceramicMaterial(color));
  body.castShadow = true;
  body.receiveShadow = true;
  group.add(body);

  const rim = new THREE.Mesh(new THREE.TorusGeometry(top * 0.99, 0.008, 8, 40), ceramicMaterial(color, { clearcoat: 0.65 }));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = height * 0.985;
  rim.castShadow = true;
  group.add(rim);

  const glaze = new THREE.Mesh(new THREE.TorusGeometry(top * 0.965, 0.005, 6, 40), new THREE.MeshStandardMaterial({ color: band, roughness: 0.4, metalness: 0.06 }));
  glaze.rotation.x = Math.PI / 2;
  glaze.position.y = height * 0.84;
  group.add(glaze);

  const water = new THREE.Mesh(new THREE.CircleGeometry(top * 0.93, 40), waterMaterial({ color: 0x9fd0c4 }));
  water.rotation.x = -Math.PI / 2;
  water.position.y = height * 0.965;
  group.add(water);

  return { group, height, top };
}

/* ------------------------------------------------------------------ */
/* Instancing bake                                                     */
/* ------------------------------------------------------------------ */

function bakeInstances(temp, target, shapes) {
  temp.updateMatrixWorld(true);
  const m = new THREE.Matrix4();
  const c = new THREE.Color();
  for (const [kind, shape] of Object.entries(shapes)) {
    const meshes = [];
    temp.traverse((o) => {
      if (o.isMesh && o.userData.instanceKind === kind) meshes.push(o);
    });
    if (!meshes.length) continue;
    const inst = new THREE.InstancedMesh(meshes[0].geometry, shape.material, meshes.length);
    meshes.forEach((mesh, i) => {
      m.copy(mesh.matrixWorld);
      inst.setMatrixAt(i, m);
      c.set(mesh.userData.tint || WHITE);
      inst.setColorAt(i, c);
    });
    inst.instanceMatrix.needsUpdate = true;
    if (inst.instanceColor) inst.instanceColor.needsUpdate = true;
    inst.name = "inst-" + kind;
    inst.userData.kind = kind;
    inst.castShadow = true;
    inst.receiveShadow = false;
    inst.frustumCulled = false;
    target.add(inst);
  }
}

/* ------------------------------------------------------------------ */
/* Botanical parts                                                     */
/* ------------------------------------------------------------------ */

const PETAL_MAT = petalSurfaceMaterial();
const LEAF_MAT = leafSimpleMaterial(false);
const LEAF_GLOSSY = leafSimpleMaterial(true);
const STEM_MAT_GREEN = stemMaterial("#6f8a5c");
const FILAMENT_GEO = new THREE.CylinderGeometry(0.0016, 0.0022, 1, 5, 1);
const ANTHER_GEO = new THREE.SphereGeometry(1, 8, 6);
const PISTIL_GEO = new THREE.CylinderGeometry(0.0035, 0.0055, 1, 6, 1);
const RECEPTACLE_GEO = new THREE.SphereGeometry(1, 8, 6);
const STAMEN_MAT = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5 });
const ANTHER_MAT = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.42, emissive: 0x2a1a00, emissiveIntensity: 0.2 });
const PISTIL_MAT = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5 });
const RECEPTACLE_MAT = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.6 });

function addBlossom(temp, {
  petalGeo,
  sepalGeo,
  x = 0, y = 0, z = 0,
  rx = 0, ry = 0, rz = 0,
  scale = 1,
  petalCount = 5,
  layers = 1,
  len = 0.1,
  width = 0.06,
  tilt = 0.5,
  layerTilt = 0.14,
  colors = [WHITE],
  sepalColor = 0x5f7356,
  stamens = 0,
  stamenLength = 0.045,
  stamenTint = 0xf2d079,
  antherTint = 0xd8923e,
  antherScale = 0.0055,
  centerScale = 0.1,
  centerTint = 0xa3b06e,
  stamenStyle = "anthers",
  centerTuft = 0,
  pistil = true
}) {
  const b = new THREE.Group();
  b.position.set(x, y, z);
  b.rotation.set(rx, ry, rz);
  b.scale.setScalar(scale);
  temp.add(b);

  for (let l = 0; l < layers; l += 1) {
    const layerScale = layers > 1 ? 0.66 + (l / (layers - 1)) * 0.36 : 1;
    for (let i = 0; i < petalCount; i += 1) {
      const pivot = new THREE.Group();
      pivot.rotation.y = (i / petalCount) * TAU + l * 0.38;
      const petal = new THREE.Mesh(petalGeo, PETAL_MAT);
      petal.userData.instanceKind = "petal";
      petal.userData.tint = colors[Math.min(colors.length - 1, l)];
      petal.rotation.x = tilt + l * layerTilt;
      petal.position.y = l * 0.006;
      petal.scale.set(width * layerScale, len * layerScale, len * layerScale);
      pivot.add(petal);
      b.add(pivot);
    }
  }

  if (sepalGeo) {
    for (let i = 0; i < 5; i += 1) {
      const pivot = new THREE.Group();
      pivot.rotation.y = (i / 5) * TAU + 0.28;
      const sepal = new THREE.Mesh(sepalGeo, LEAF_MAT);
      sepal.userData.instanceKind = "sepal";
      sepal.userData.tint = sepalColor;
      sepal.rotation.x = 1.35;
      sepal.position.y = -len * 0.12;
      sepal.scale.set(width * 0.42, len * 0.36, len * 0.36);
      pivot.add(sepal);
      b.add(pivot);
    }
  }

  const receptacle = new THREE.Mesh(RECEPTACLE_GEO, RECEPTACLE_MAT);
  receptacle.userData.instanceKind = "receptacle";
  receptacle.userData.tint = centerTint;
  receptacle.scale.set(len * centerScale, len * centerScale * 0.72, len * centerScale);
  receptacle.position.y = len * 0.06;
  b.add(receptacle);

  if (centerTuft > 0) {
    for (let k = 0; k < centerTuft; k += 1) {
      const pivot = new THREE.Group();
      pivot.rotation.y = k * (TAU / centerTuft) + 0.2;
      const petal = new THREE.Mesh(petalGeo, PETAL_MAT);
      petal.userData.instanceKind = "petal";
      petal.userData.tint = colors[colors.length - 1];
      petal.rotation.x = 0.06;
      petal.position.y = len * 0.02;
      petal.scale.set(width * 0.28, len * 0.34, len * 0.34);
      pivot.add(petal);
      b.add(pivot);
    }
  }

  if (stamens > 0) {
    if (stamenStyle === "filaments") {
      for (let i = 0; i < stamens; i += 1) {
        const a = (i / stamens) * TAU;
        const g = new THREE.Group();
        g.rotation.y = a;
        g.rotation.x = 0.38 + (i % 3) * 0.05;
        const filament = new THREE.Mesh(FILAMENT_GEO, STAMEN_MAT);
        filament.userData.instanceKind = "stamen";
        filament.userData.tint = stamenTint;
        filament.scale.set(1, stamenLength, 1);
        filament.position.y = stamenLength / 2;
        g.add(filament);
        const anther = new THREE.Mesh(ANTHER_GEO, ANTHER_MAT);
        anther.userData.instanceKind = "anther";
        anther.userData.tint = antherTint;
        anther.scale.setScalar(antherScale);
        anther.position.y = stamenLength;
        g.add(anther);
        b.add(g);
      }
    } else {
      // stylized anther cluster: no long white filaments at miniature scale
      for (let i = 0; i < stamens; i += 1) {
        const a = (i / stamens) * TAU + (i % 2) * 0.3;
        const r = len * (0.055 + (i % 3) * 0.018);
        const anther = new THREE.Mesh(ANTHER_GEO, ANTHER_MAT);
        anther.userData.instanceKind = "anther";
        anther.userData.tint = antherTint;
        anther.scale.setScalar(antherScale * (0.85 + (i % 3) * 0.15));
        anther.position.set(Math.cos(a) * r, len * (0.13 + (i % 3) * 0.02), Math.sin(a) * r);
        b.add(anther);
      }
    }
  }

  if (pistil) {
    const p = new THREE.Mesh(PISTIL_GEO, PISTIL_MAT);
    p.userData.instanceKind = "pistil";
    p.userData.tint = 0x9aa56b;
    p.scale.set(0.8, len * 0.55, 0.8);
    p.position.y = len * 0.32;
    b.add(p);
    const stigma = new THREE.Mesh(ANTHER_GEO, PISTIL_MAT);
    stigma.userData.instanceKind = "anther";
    stigma.userData.tint = 0xb7c27b;
    stigma.scale.setScalar(len * 0.11);
    stigma.position.y = len * 0.6;
    b.add(stigma);
  }

  return b;
}

function addRoseBloom(temp, {
  petalGeo,
  sepalGeo,
  x = 0, y = 0, z = 0,
  rx = 0, ry = 0, rz = 0,
  scale = 1,
  count = 24,
  len = 0.12,
  width = 0.07,
  colors = [WHITE]
}) {
  const b = new THREE.Group();
  b.position.set(x, y, z);
  b.rotation.set(rx, ry, rz);
  b.scale.setScalar(scale);
  temp.add(b);

  const golden = 2.399963229728653;
  for (let i = 0; i < count; i += 1) {
    const layer = i / 7;
    const s = 0.75 + Math.min(3, layer) * 0.1;
    const pivot = new THREE.Group();
    pivot.rotation.y = i * golden;
    const petal = new THREE.Mesh(petalGeo, PETAL_MAT);
    petal.userData.instanceKind = "petal";
    petal.userData.tint = colors[Math.min(colors.length - 1, Math.floor(layer))];
    petal.rotation.x = 0.08 + Math.min(3, layer) * 0.18;
    petal.position.y = Math.min(3, layer) * 0.005;
    petal.scale.set(width * s, len * s, len * s);
    pivot.add(petal);
    b.add(pivot);
  }

  if (sepalGeo) {
    for (let i = 0; i < 5; i += 1) {
      const pivot = new THREE.Group();
      pivot.rotation.y = (i / 5) * TAU + 0.2;
      const sepal = new THREE.Mesh(sepalGeo, LEAF_MAT);
      sepal.userData.instanceKind = "sepal";
      sepal.userData.tint = 0x5f7356;
      sepal.rotation.x = 1.0;
      sepal.position.y = -0.008;
      sepal.scale.set(width * 0.5, len * 0.55, len * 0.55);
      pivot.add(sepal);
      b.add(pivot);
    }
  }

  const receptacle = new THREE.Mesh(RECEPTACLE_GEO, RECEPTACLE_MAT);
  receptacle.userData.instanceKind = "receptacle";
  receptacle.userData.tint = colors[colors.length - 1];
  receptacle.scale.set(len * 0.2, len * 0.16, len * 0.2);
  receptacle.position.y = -0.004;
  b.add(receptacle);

  // tight center bud fills the spiral
  for (let k = 0; k < 6; k += 1) {
    const pivot = new THREE.Group();
    pivot.rotation.y = k * 1.05;
    const petal = new THREE.Mesh(petalGeo, PETAL_MAT);
    petal.userData.instanceKind = "petal";
    petal.userData.tint = colors[colors.length - 1];
    petal.rotation.x = 0.04;
    petal.scale.set(width * 0.42, len * 0.45, len * 0.45);
    petal.position.y = 0.004 + k * 0.001;
    pivot.add(petal);
    b.add(pivot);
  }

  return b;
}

function addLeaf(temp, leafGeo, { x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, len = 0.12, width = 0.05, tint = 0x5f7356 }) {
  const leaf = new THREE.Mesh(leafGeo, LEAF_MAT);
  leaf.userData.instanceKind = "leaf";
  leaf.userData.tint = tint;
  leaf.position.set(x, y, z);
  leaf.rotation.set(rx, ry, rz);
  leaf.scale.set(width, len, len);
  temp.add(leaf);
  return leaf;
}

/* ------------------------------------------------------------------ */
/* Shared bloom bake shapes                                            */
/* ------------------------------------------------------------------ */

function bloomShapes(petalGeo, sepalGeo, leafGeo) {
  return {
    petal: { material: PETAL_MAT },
    sepal: { material: LEAF_MAT },
    leaf: { material: LEAF_MAT },
    receptacle: { material: RECEPTACLE_MAT },
    stamen: { material: STAMEN_MAT },
    anther: { material: ANTHER_MAT },
    pistil: { material: PISTIL_MAT }
  };
}

/* ------------------------------------------------------------------ */
/* Plum                                                                */
/* ------------------------------------------------------------------ */

function makePlum(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = makePot({ height: 0.19, top: 0.145, bottom: 0.105, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();
  const rand = rng(hashSeed(entry.id));
  const petalGeo = solidPetalUnit({ shape: "round", cup: 0.24, curl: 0.03, twist: 0.02, midrib: 0.02, thickness: 0.026 });
  const sepalGeo = solidPetalUnit({ shape: "point", cup: 0.1, curl: 0.01, thickness: 0.012 });
  const leafGeo = leafUnit({ cup: 0.04, curl: 0.01, tip: 0.28, serrate: 0.04, segmentsU: 10, segmentsV: 6 });
  const bark = barkMaterial("#5a4434");

  const trunkTop = new THREE.Vector3(0.012, 0.54, 0.008);
  plant.add(taperedTube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.03, 0.13, 0.012),
    new THREE.Vector3(0.008, 0.3, -0.008),
    trunkTop
  ], 0.023, 0.012, bark, { segments: 22, radial: 9 }));

  const branchTips = [];
  const anchors = [
    { a: 0.15, y: 0.18, len: 0.34, lift: 0.38 },
    { a: 1.35, y: 0.26, len: 0.28, lift: 0.33 },
    { a: 2.45, y: 0.33, len: 0.31, lift: 0.30 },
    { a: 3.85, y: 0.4, len: 0.36, lift: 0.27 },
    { a: 5.1, y: 0.34, len: 0.3, lift: 0.29 }
  ];

  for (const b of anchors) {
    const start = new THREE.Vector3(0.01, b.y, 0.005);
    const mid = new THREE.Vector3(Math.cos(b.a) * b.len * 0.45, b.y + b.lift * 0.5, Math.sin(b.a) * b.len * 0.45);
    const end = new THREE.Vector3(Math.cos(b.a) * b.len, b.y + b.lift, Math.sin(b.a) * b.len);
    plant.add(taperedTube([start, mid, end], 0.012, 0.0045, bark, { segments: 16, radial: 7 }));
    branchTips.push(end);

    // side twigs along the main branch, not only at its tip
    for (const along of [0.42, 0.64, 0.84]) {
      const base = start.clone().lerp(end, along);
      for (let k = 0; k < 2; k += 1) {
        const dir = b.a + (k === 0 ? -0.75 : 0.75) + (rand() - 0.5) * 0.5;
        const twigEnd = base.clone().add(new THREE.Vector3(
          Math.cos(dir) * (0.1 + rand() * 0.08),
          0.07 + rand() * 0.08,
          Math.sin(dir) * (0.1 + rand() * 0.08)
        ));
        plant.add(taperedTube([base, base.clone().lerp(twigEnd, 0.55).add(new THREE.Vector3(0, 0.015, 0)), twigEnd], 0.0048, 0.0022, bark, { segments: 9, radial: 5 }));
        const blossoms = q(1 + Math.floor(rand() * 2), 1);
        for (let c = 0; c < blossoms; c += 1) {
          const tPos = base.clone().lerp(twigEnd, 0.65 + rand() * 0.35);
          addBlossom(temp, {
            petalGeo, sepalGeo,
            x: tPos.x, y: tPos.y, z: tPos.z,
            rx: (rand() - 0.5) * 0.3 + 0.05,
            ry: rand() * TAU,
            rz: (rand() - 0.5) * 0.3,
            scale: 0.9 + rand() * 0.2,
            petalCount: 5,
            layers: 1,
            len: 0.062 + rand() * 0.008,
            width: 0.034 + rand() * 0.005,
            tilt: 1.08 + rand() * 0.08,
            colors: [p.petalDeep, p.petal],
            sepalColor: 0x6a4f3f,
            stamens: 11,
            stamenLength: 0.034,
            stamenTint: 0xf2d58a,
            antherTint: 0xd98c35,
            centerScale: 0.05,
            centerTint: 0xe8c86a,
            antherScale: 0.006,
            pistil: false
          });
        }
      }
    }

    // terminal twig
    const term = end.clone().add(new THREE.Vector3((rand() - 0.5) * 0.1, 0.06 + rand() * 0.06, (rand() - 0.5) * 0.1));
    plant.add(taperedTube([end, end.clone().lerp(term, 0.55), term], 0.0045, 0.002, bark, { segments: 8, radial: 5 }));
    for (let c = 0; c < 2; c += 1) {
      const tPos = end.clone().lerp(term, 0.55 + c * 0.4);
      addBlossom(temp, {
        petalGeo, sepalGeo,
        x: tPos.x, y: tPos.y, z: tPos.z,
        rx: (rand() - 0.5) * 0.3,
        ry: rand() * TAU,
        rz: (rand() - 0.5) * 0.3,
        scale: 0.92 + rand() * 0.2,
        petalCount: 5,
        layers: 1,
        len: 0.07,
        width: 0.052,
        tilt: 1.24,
        colors: [p.petalDeep, p.petal],
        sepalColor: 0x6a4f3f,
        stamens: 12,
        stamenLength: 0.028,
        centerScale: 0.05,
        centerTint: 0xe8c86a,
        antherScale: 0.006,
        pistil: false
      });
    }
  }

  // terminal cluster + a few buds
  addBlossom(temp, {
    petalGeo,
    sepalGeo,
    x: trunkTop.x,
    y: trunkTop.y + 0.04,
    z: trunkTop.z,
    ry: 0.5,
    scale: 1.1,
    petalCount: 5,
    layers: 1,
    len: 0.072,
    width: 0.045,
    tilt: 1.08,
    colors: [p.petalDeep, p.petal],
    sepalColor: 0x6a4f3f,
    stamens: 13,
    stamenLength: 0.038,
    pistil: false
  });

  for (let i = 0; i < 8; i += 1) {
    const tip = branchTips[i % branchTips.length];
    const bud = addBlossom(temp, {
      petalGeo,
      sepalGeo,
      x: tip.x + (rand() - 0.5) * 0.13,
      y: tip.y + 0.08 + rand() * 0.1,
      z: tip.z + (rand() - 0.5) * 0.13,
      ry: rand() * TAU,
      scale: 0.55,
      petalCount: 5,
      layers: 1,
      len: 0.06,
      width: 0.04,
      tilt: 0.35,
      colors: [p.petalDeep, p.petal],
      sepalColor: 0x6a4f3f,
      stamens: 0,
      pistil: false
    });
    bud.scale.setScalar(0.55);
  }

  // a few leaves at the base, plum blooms before leaves
  for (let i = 0; i < 3; i += 1) {
    const a = i * 2.1 + 0.4;
    addLeaf(temp, leafGeo, {
      x: Math.cos(a) * 0.04,
      y: 0.06 + i * 0.02,
      z: Math.sin(a) * 0.04,
      rx: -0.9,
      ry: a,
      rz: 0.4,
      len: 0.1,
      width: 0.04,
      tint: 0x71865b
    });
  }

  bakeInstances(temp, plant, bloomShapes(petalGeo, sepalGeo, leafGeo));
  plant.userData.sway = { phase: 0.4, amount: 0.012 };
  return { group, plant, pickables: [] };
}

/* ------------------------------------------------------------------ */
/* Lotus                                                               */
/* ------------------------------------------------------------------ */

function makeLotus(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = makeBowl({ height: 0.10, top: 0.27, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height * 0.96;
  group.add(plant);

  const temp = new THREE.Group();
  const rand = rng(hashSeed(entry.id));
  const petalGeo = solidPetalUnit({ shape: "point", cup: 0.22, curl: 0.26, twist: 0.02, midrib: 0.025, thickness: 0.022 });
  const sepalGeo = solidPetalUnit({ shape: "point", cup: 0.1, curl: 0.02, thickness: 0.012 });
  const leafGeo = leafUnit({ cup: 0.02, curl: 0.0, tip: 0.2, serrate: 0.02, segmentsU: 12, segmentsV: 7 });

  // pads with a notch
  const padShape = new THREE.Shape();
  padShape.moveTo(0, 0);
  padShape.absarc(0, 0, 1, 0.34, TAU - 0.34, false);
  padShape.lineTo(0, 0);
  const padGeo = new THREE.ShapeGeometry(padShape, 40);
  const padMat = leafSurfaceMaterial(false);
  const padBump = new THREE.MeshPhysicalMaterial({ color: p.leaf, roughness: 0.42, clearcoat: 0.25, clearcoatRoughness: 0.4, side: THREE.DoubleSide });
  for (let i = 0; i < 5; i += 1) {
    const pad = new THREE.Mesh(padGeo, padBump);
    const a = (i / 5) * TAU + rand() * 0.7;
    const r = 0.09 + rand() * 0.07;
    pad.position.set(Math.cos(a) * r, 0.007 + i * 0.001, Math.sin(a) * r);
    pad.rotation.x = -Math.PI / 2;
    pad.rotation.z = rand() * TAU;
    pad.scale.setScalar(0.07 + rand() * 0.032);
    pad.castShadow = true;
    plant.add(pad);
  }

  plant.add(taperedTube([
    new THREE.Vector3(0.02, 0.01, 0.01),
    new THREE.Vector3(0.035, 0.2, 0.03),
    new THREE.Vector3(0.0, 0.43, 0.0)
  ], 0.014, 0.009, stemMaterial("#6f9a7e"), { segments: 20, radial: 8 }));

  addBlossom(temp, {
    petalGeo,
    sepalGeo,
    x: 0, y: 0.45, z: 0,
    ry: 0.2,
    scale: 1.15,
    petalCount: q(8, 6),
    layers: q(3, 2),
    len: 0.2,
    width: 0.05,
    tilt: 0.2,
    layerTilt: 0.16,
    colors: [p.petal, p.petal, p.petalDeep, p.petalDeep],
    sepalColor: 0x6f8a5c,
    stamens: q(20, 12),
    stamenLength: 0.065,
    centerScale: 0.03,
    centerTint: 0xb7c27b,
    stamenTint: 0xf3d58a,
    antherTint: 0xdc9a36,
    pistil: false
  });

  // seed pod
  const pod = new THREE.Mesh(
    new THREE.CylinderGeometry(0.030, 0.024, 0.045, 20),
    new THREE.MeshPhysicalMaterial({ color: 0xa3b17b, roughness: 0.45, clearcoat: 0.2 })
  );
  pod.position.set(0, 0.49, 0);
  pod.castShadow = true;
  plant.add(pod);
  const podTop = new THREE.Mesh(new THREE.CylinderGeometry(0.033, 0.030, 0.010, 20), new THREE.MeshStandardMaterial({ color: 0xc6c98a, roughness: 0.6 }));
  podTop.position.set(0, 0.516, 0);
  plant.add(podTop);

  // bud
  plant.add(taperedTube([
    new THREE.Vector3(-0.11, 0.01, 0.08),
    new THREE.Vector3(-0.14, 0.18, 0.1),
    new THREE.Vector3(-0.1, 0.3, 0.07)
  ], 0.009, 0.005, stemMaterial("#6f9a7e"), { segments: 12, radial: 6 }));
  addBlossom(temp, {
    petalGeo,
    sepalGeo,
    x: -0.1,
    y: 0.31,
    z: 0.07,
    ry: 0.8,
    scale: 0.62,
    petalCount: 5,
    layers: 2,
    len: 0.13,
    width: 0.05,
    tilt: 0.16,
    colors: [p.petalDeep, p.petal],
    stamens: 0,
    pistil: false
  });

  // ripples
  const ripples = [];
  for (let i = 0; i < 3; i += 1) {
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.03, 0.034, 36), new THREE.MeshBasicMaterial({ color: 0xeaf7ef, transparent: true, opacity: 0.4, depthWrite: false, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(0.02 + i * 0.03, 0.008 + i * 0.001, 0.03 - i * 0.02);
    ring.userData.phase = i * 1.7;
    plant.add(ring);
    ripples.push(ring);
  }

  bakeInstances(temp, plant, bloomShapes(petalGeo, sepalGeo, leafGeo));
  plant.userData.sway = { phase: 1.1, amount: 0.008 };
  plant.userData.ripples = ripples;
  return { group, plant, pickables: [] };
}

/* ------------------------------------------------------------------ */
/* Rose                                                                */
/* ------------------------------------------------------------------ */

function makeRose(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = makePot({ height: 0.2, top: 0.13, bottom: 0.095, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();
  const rand = rng(hashSeed(entry.id));
  const petalGeo = solidPetalUnit({ shape: "round", cup: 0.26, curl: 0.08, twist: 0.02, midrib: 0.015, thickness: 0.024 });
  const sepalGeo = solidPetalUnit({ shape: "point", cup: 0.1, curl: 0.02, thickness: 0.012 });
  const leafGeo = leafUnit({ cup: 0.03, curl: 0.0, twist: 0.0, tip: 0.7, serrate: 0.008, segmentsU: 10, segmentsV: 6 });

  plant.add(taperedTube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.02, 0.2, 0.02),
    new THREE.Vector3(-0.02, 0.4, 0.01),
    new THREE.Vector3(0.012, 0.57, 0)
  ], 0.010, 0.006, stemMaterial("#6f8a5c"), { segments: 22, radial: 8 }));

  // compound leaves: rachis + 5 leaflets
  const leafNodes = q([0.12, 0.2, 0.28, 0.36, 0.44], [0.14, 0.24, 0.34, 0.44]);
  for (let n = 0; n < leafNodes.length; n += 1) {
    const y = leafNodes[n];
    const a = n * 1.85;
    const start = new THREE.Vector3(0, y, 0);
    const end = new THREE.Vector3(Math.cos(a) * 0.16, y + 0.08, Math.sin(a) * 0.16);
    plant.add(taperedTube([start, start.clone().lerp(end, 0.5), end], 0.004, 0.002, stemMaterial("#6f8a5c"), { segments: 8, radial: 5 }));
    for (let l = 0; l < q(5, 4); l += 1) {
      const t = 0.18 + l * 0.17;
      const pos = start.clone().lerp(end, t);
      addLeaf(temp, leafGeo, {
        x: pos.x,
        y: pos.y,
        z: pos.z,
        rx: -0.75 + (rand() - 0.5) * 0.15,
        ry: a + (l - 2) * 0.4,
        rz: 0.6,
        len: 0.085 + rand() * 0.012,
        width: 0.028,
        tint: l % 2 === 0 ? 0x4f6b46 : 0x5f7d50
      });
    }
  }

  // thorns
  for (let i = 0; i < 6; i += 1) {
    const y = 0.1 + i * 0.07;
    const a = i * 2.2;
    const thorn = new THREE.Mesh(new THREE.ConeGeometry(0.006, 0.03, 6), barkMaterial("#6b4a35"));
    thorn.position.set(Math.cos(a) * 0.012, y, Math.sin(a) * 0.012);
    thorn.rotation.z = Math.cos(a) * 0.7;
    thorn.rotation.x = Math.sin(a) * 0.7;
    thorn.castShadow = true;
    plant.add(thorn);
  }

  // main rose: three concentric rings, clean clay silhouette
  addBlossom(temp, {
    petalGeo,
    sepalGeo,
    x: 0.012, y: 0.59, z: 0,
    ry: 0.3,
    scale: 1.1,
    petalCount: 8,
    layers: 3,
    len: 0.085,
    width: 0.062,
    tilt: 0.24,
    layerTilt: 0.12,
    colors: [p.petal, p.petal, p.petalDeep],
    sepalColor: 0x5f7356,
    stamens: 0,
    centerTuft: 5,
    centerScale: 0.12,
    centerTint: p.petalDeep,
    pistil: false
  });

  // side buds, not open cups
  addBlossom(temp, {
    petalGeo, sepalGeo,
    x: -0.13, y: 0.44, z: 0.12,
    ry: 1.4,
    scale: 0.55,
    petalCount: 6,
    layers: 2,
    len: 0.05,
    width: 0.04,
    tilt: 0.12,
    layerTilt: 0.08,
    colors: [p.petalDeep, p.petalDeep],
    sepalColor: 0x5f7356,
    stamens: 0,
    pistil: false
  });
  addBlossom(temp, {
    petalGeo, sepalGeo,
    x: 0.15, y: 0.36, z: -0.08,
    ry: 2.2,
    scale: 0.42,
    petalCount: 6,
    layers: 2,
    len: 0.045,
    width: 0.035,
    tilt: 0.1,
    layerTilt: 0.08,
    colors: [p.petalDeep, p.petal],
    sepalColor: 0x5f7356,
    stamens: 0,
    pistil: false
  });

  bakeInstances(temp, plant, bloomShapes(petalGeo, sepalGeo, leafGeo));
  plant.userData.sway = { phase: 2.2, amount: 0.009 };
  return { group, plant, pickables: [] };
}

/* ------------------------------------------------------------------ */
/* Camellia                                                            */
/* ------------------------------------------------------------------ */

function makeCamellia(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = makePot({ height: 0.2, top: 0.15, bottom: 0.105, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();
  const rand = rng(hashSeed(entry.id));
  const petalGeo = solidPetalUnit({ shape: "round", cup: 0.22, curl: 0.06, twist: 0.02, midrib: 0.018, thickness: 0.024 });
  const sepalGeo = solidPetalUnit({ shape: "point", cup: 0.1, curl: 0.02, thickness: 0.012 });
  const leafGeo = leafUnit({ cup: 0.03, curl: 0.0, twist: 0.0, tip: 0.7, serrate: 0.008, segmentsU: 10, segmentsV: 6 });
  const bark = barkMaterial("#5f4638");

  plant.add(taperedTube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.02, 0.18, 0.02),
    new THREE.Vector3(0.008, 0.35, 0)
  ], 0.018, 0.010, bark, { segments: 18, radial: 8 }));

  const tips = [];
  for (let b = 0; b < 3; b += 1) {
    const a = b * 2.1 + 0.35;
    const start = new THREE.Vector3(0.008, 0.23 + b * 0.05, 0);
    const end = new THREE.Vector3(Math.cos(a) * 0.22, 0.5 + b * 0.08, Math.sin(a) * 0.22);
    plant.add(taperedTube([start, start.clone().lerp(end, 0.55).add(new THREE.Vector3(0, 0.02, 0)), end], 0.010, 0.0045, bark, { segments: 14, radial: 7 }));
    tips.push(end);

    for (let l = 0; l < q(5, 4); l += 1) {
      const t = 0.25 + l * 0.16;
      const pos = start.clone().lerp(end, t);
      addLeaf(temp, leafGeo, {
        x: pos.x,
        y: pos.y,
        z: pos.z,
        rx: -0.8 + (rand() - 0.5) * 0.15,
        ry: a + (rand() - 0.5) * 0.8,
        rz: 0.55,
        len: 0.12 + rand() * 0.03,
        width: 0.038,
        tint: l % 2 === 0 ? p.leaf : 0x3f5a3f
      });
    }
  }

  for (let f = 0; f < q(4, 3); f += 1) {
    const tip = tips[f % tips.length];
    addBlossom(temp, {
      petalGeo,
      sepalGeo,
      x: tip.x + (f === 1 ? 0.01 : 0),
      y: tip.y + 0.02,
      z: tip.z,
      rx: (rand() - 0.5) * 0.2,
      ry: f * 1.35,
      scale: 1.05 + rand() * 0.15,
      petalCount: q(7, 6),
      layers: q(3, 2),
      len: 0.13,
      width: 0.08,
      tilt: 0.14,
      layerTilt: 0.14,
      colors: [p.petal, p.petal, p.petalDeep, p.petalDeep],
      sepalColor: 0x4f6b46,
      stamens: q(18, 12),
      centerTuft: 5,
      stamenLength: 0.065,
      centerScale: 0.18,
      centerTint: 0xe7c86a,
      stamenTint: 0xf0d174,
      antherTint: 0xe0a83d,
      pistil: false
    });
  }

  // basal leaves
  for (let i = 0; i < 5; i += 1) {
    const a = i * 1.25;
    addLeaf(temp, leafGeo, {
      x: Math.cos(a) * 0.05,
      y: 0.05 + i * 0.012,
      z: Math.sin(a) * 0.05,
      rx: -0.95,
      ry: a,
      rz: 0.35,
      len: 0.13,
      width: 0.05,
      tint: 0x47664a
    });
  }

  const shapes = bloomShapes(petalGeo, sepalGeo, leafGeo);
  shapes.leaf.material = LEAF_GLOSSY;
  bakeInstances(temp, plant, shapes);
  plant.userData.sway = { phase: 3.0, amount: 0.01 };
  return { group, plant, pickables: [] };
}

/* ------------------------------------------------------------------ */
/* Lily                                                                */
/* ------------------------------------------------------------------ */

function makeLily(entry) {
  const group = new THREE.Group();
  const p = entry.palette;
  const pot = makePot({ height: 0.2, top: 0.145, bottom: 0.1, color: p.pot, band: p.accent });
  group.add(pot.group);

  const plant = new THREE.Group();
  plant.position.y = pot.height - 0.005;
  group.add(plant);

  const temp = new THREE.Group();
  const rand = rng(hashSeed(entry.id));
  const petalGeo = petalUnit({ cup: 0.24, curl: 0.48, twist: 0.03, tip: 0.62, midrib: 0.02, wave: 0.0, uPower: 0.78, segmentsU: q(14, 10), segmentsV: q(9, 7) });
  const sepalGeo = solidPetalUnit({ shape: "point", cup: 0.1, curl: 0.02, thickness: 0.012 });
  const leafGeo = leafUnit({ cup: 0.02, curl: 0.0, twist: 0.0, tip: 0.62, serrate: 0.01, segmentsU: 10, segmentsV: 6 });

  plant.add(taperedTube([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0.012, 0.25, 0.008),
    new THREE.Vector3(-0.008, 0.5, 0),
    new THREE.Vector3(0.006, 0.74, 0)
  ], 0.015, 0.008, stemMaterial("#7c9464"), { segments: 24, radial: 8 }));

  for (let i = 0; i < q(6, 5); i += 1) {
    const y = 0.1 + i * 0.1;
    const a = i * 1.55;
    addLeaf(temp, leafGeo, {
      x: 0,
      y,
      z: 0,
      rx: -0.5,
      ry: a,
      rz: 0.7,
      len: 0.18 + i * 0.012,
      width: 0.02,
      tint: 0x5f7f4f
    });
  }

  addBlossom(temp, {
    petalGeo,
    sepalGeo,
    x: 0.006, y: 0.76, z: 0,
    ry: 0.2,
    scale: 1.15,
    petalCount: 3,
    layers: 2,
    len: 0.24,
    width: 0.048,
    tilt: 0.42,
    layerTilt: 0.2,
    colors: [p.petal, p.petalDeep],
    sepalColor: 0x8aa06b,
    stamens: q(8, 6),
    stamenLength: 0.085,
    centerScale: 0.02,
    centerTint: 0xf0d174,
    pistil: true,
    antherScale: 0.0075,
    stamenTint: 0xf2c76a,
    antherTint: 0xb8612d,
    pistil: true
  });

  // second bloom
  plant.add(taperedTube([
    new THREE.Vector3(0.06, 0.02, 0.02),
    new THREE.Vector3(0.1, 0.24, 0.04),
    new THREE.Vector3(0.09, 0.42, 0.02)
  ], 0.009, 0.005, stemMaterial("#7c9464"), { segments: 12, radial: 6 }));
  addBlossom(temp, {
    petalGeo,
    sepalGeo,
    x: 0.09, y: 0.43, z: 0.02,
    ry: 0.7,
    scale: 0.72,
    petalCount: 3,
    layers: 2,
    len: 0.2,
    width: 0.042,
    tilt: 0.38,
    layerTilt: 0.2,
    colors: [p.petal, p.petalDeep],
    sepalColor: 0x8aa06b,
    stamens: 6,
    stamenLength: 0.06,
    antherScale: 0.0065,
    stamenStyle: "filaments",
    stamenTint: 0xf2c76a,
    antherTint: 0xb8612d,
    pistil: true
  });

  // basal leaves
  for (let i = 0; i < 4; i += 1) {
    const a = i * 1.6 + 0.4;
    addLeaf(temp, leafGeo, {
      x: Math.cos(a) * 0.03,
      y: 0.05 + i * 0.012,
      z: Math.sin(a) * 0.03,
      rx: -0.3,
      ry: a,
      rz: 0.8,
      len: 0.16,
      width: 0.04,
      tint: 0x8aa06b
    });
  }

  bakeInstances(temp, plant, bloomShapes(petalGeo, sepalGeo, leafGeo));
  plant.userData.sway = { phase: 1.7, amount: 0.01 };
  return { group, plant, pickables: [] };
}

/* ------------------------------------------------------------------ */
/* Factory registry                                                    */
/* ------------------------------------------------------------------ */

const FACTORIES = {
  branch: makePlum,
  lotus: makeLotus,
  rose: makeRose,
  camellia: makeCamellia,
  lily: makeLily
};

export function createSculptedFlower(entry, opts = {}) {
  QUALITY = opts.quality === "house" ? 0.65 : 1;
  const factory = FACTORIES[entry.model?.archetype] || makePlum;
  const result = factory(entry);
  const scale = opts.scale ?? 1;
  result.group.scale.setScalar(scale);
  result.group.userData.entry = entry;
  result.plant.userData.entry = entry;

  const hit = new THREE.Mesh(
    new THREE.SphereGeometry(0.3, 12, 10),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.set(0, 0.42, 0);
  hit.userData.flowerId = entry.id;
  result.plant.add(hit);
  result.pickables = [hit];
  return result;
}

export { petalUnit, solidPetalUnit, leafUnit, taperedTube, makePot, makeBowl };
