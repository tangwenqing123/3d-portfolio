import * as THREE from "three";
import {
  createStage,
  addStudioLights,
  createOrbit,
  makeCanvasTexture,
  makeContactShadow,
  makePlaque,
  makeDust,
  updateDust,
  roundedBoxGeometry,
  makeLabelTexture
} from "./shared/scene-kit.js";
import {
  woodMaterial,
  stoneMaterial,
  mossMaterial,
  soilMaterial,
  linenMaterial,
  brassMaterial,
  glassMaterial,
  waterMaterial,
  ceramicMaterial,
  stoneFloorTexture,
  petalMaterial,
  stemMaterial
} from "./shared/materials.js";
import { createSculptedFlower, petalUnit } from "./shared/flower-sculpt.js";
import { createCard } from "./shared/card.js";
import { FlowerAudio } from "./shared/audio.js";
import { FLOWERS, ZONES, PLANNED_FLOWERS, getFlower } from "./data/flowers.js";

const container = document.getElementById("stage");
const stage = createStage(container, { fov: 31, exposure: 0.8 });
const { scene, camera, renderer } = stage;
const lights = addStudioLights(scene, { hemiIntensity: 0.14, keyIntensity: 1.8, fillIntensity: 0.26, rimIntensity: 1.3 });

const audio = new FlowerAudio();
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();

const WOOD = woodMaterial("#4f341e");
const WOOD_DARK = woodMaterial("#332313");
const WOOD_LIGHT = woodMaterial("#7d5432");
const STONE = stoneMaterial("#8a7a64");
const BRASS = brassMaterial();
const GLASS = glassMaterial({ opacity: 0.46, color: 0x9fbfb4, roughness: 0.2 });
const ROOF_GLASS = glassMaterial({ opacity: 0.5, color: 0xc3dbd2, roughness: 0.26 });

/* ------------------------------------------------------------------ */
/* Table, mat, plinth                                                  */
/* ------------------------------------------------------------------ */

const mat = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 4.1), linenMaterial("#b89a78"));
mat.rotation.x = -Math.PI / 2;
mat.receiveShadow = true;
scene.add(mat);

const plinth = new THREE.Mesh(roundedBoxGeometry(3.6, 0.16, 2.6, 0.07), WOOD);
plinth.position.y = 0.09;
plinth.castShadow = true;
plinth.receiveShadow = true;
scene.add(plinth);

const plinthTop = new THREE.Mesh(roundedBoxGeometry(3.46, 0.045, 2.46, 0.05), STONE);
plinthTop.position.y = 0.188;
plinthTop.receiveShadow = true;
plinthTop.castShadow = true;
scene.add(plinthTop);

const backdropTexture = makeCanvasTexture(1024, 768, (ctx, w, h) => {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, "#0f1714");
  g.addColorStop(0.36, "#23332b");
  g.addColorStop(0.7, "#46533f");
  g.addColorStop(1, "#8a6a4a");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  const warm = ctx.createRadialGradient(w * 0.5, h * 0.62, 0, w * 0.5, h * 0.62, w * 0.5);
  warm.addColorStop(0, "rgba(255, 190, 120, 0.35)");
  warm.addColorStop(0.55, "rgba(255, 180, 110, 0.08)");
  warm.addColorStop(1, "rgba(255, 180, 110, 0)");
  ctx.fillStyle = warm;
  ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 36; i += 1) {
    const x = Math.random() * w;
    const y = Math.random() * h * 0.55;
    const r = 1 + Math.random() * 2;
    ctx.fillStyle = "rgba(255, 245, 220," + (0.05 + Math.random() * 0.12) + ")";
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
});
const backdropPlane = new THREE.Mesh(
  new THREE.PlaneGeometry(6.4, 4.4),
  new THREE.MeshBasicMaterial({ map: backdropTexture, toneMapped: false })
);
backdropPlane.position.set(0, 1.55, -2.4);
scene.add(backdropPlane);
const shadow = makeContactShadow(4.2, 3.2, 0.32);
shadow.position.y = 0.003;
scene.add(shadow);

const floorTexture = stoneFloorTexture("#6f5f4e", "#453a2e");
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(2.92, 2.02),
  new THREE.MeshStandardMaterial({ map: floorTexture, roughness: 0.78 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = 0.213;
floor.receiveShadow = true;
scene.add(floor);

/* ------------------------------------------------------------------ */
/* Glasshouse frame                                                   */
/* ------------------------------------------------------------------ */

const house = new THREE.Group();
scene.add(house);

// Tunnel glasshouse: a barrel vault over X, running along Z.
const VAULT = { r: 1.32, baseY: 0.22, halfLen: 1.08, xSeg: 30, zSeg: 2 };

function archPoint(theta, z) {
  return new THREE.Vector3(
    VAULT.r * Math.cos(theta),
    VAULT.baseY + VAULT.r * Math.sin(theta),
    z
  );
}

// glass vault surface
{
  const positions = [];
  const uvs = [];
  const indices = [];
  for (let iz = 0; iz <= VAULT.zSeg; iz += 1) {
    const z = -VAULT.halfLen + (iz / VAULT.zSeg) * (VAULT.halfLen * 2);
    for (let ia = 0; ia <= VAULT.xSeg; ia += 1) {
      const theta = (ia / VAULT.xSeg) * Math.PI;
      const p = archPoint(theta, z);
      positions.push(p.x, p.y, p.z);
      uvs.push(ia / VAULT.xSeg, iz / VAULT.zSeg);
    }
  }
  for (let iz = 0; iz < VAULT.zSeg; iz += 1) {
    for (let ia = 0; ia < VAULT.xSeg; ia += 1) {
      const a = iz * (VAULT.xSeg + 1) + ia;
      const b = a + 1;
      const c = a + VAULT.xSeg + 1;
      const d = c + 1;
      indices.push(a, b, c, b, d, c);
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  const vault = new THREE.Mesh(geo, GLASS);
  vault.renderOrder = 6;
  house.add(vault);
}

// wooden arch ribs
for (const z of [-0.9, -0.3, 0.3, 0.9]) {
  const pts = [];
  for (let i = 0; i <= 26; i += 1) {
    const theta = (i / 26) * Math.PI;
    pts.push(archPoint(theta, z));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  const rib = new THREE.Mesh(new THREE.TubeGeometry(curve, 30, 0.012, 5, false), WOOD);
  rib.castShadow = true;
  rib.receiveShadow = true;
  house.add(rib);
}

// longitudinal purlins follow the arch curve along Z
for (const theta of [0.05, Math.PI - 0.05, Math.PI / 2, 0.42, Math.PI - 0.42]) {
  const pts = [];
  for (let i = 0; i <= 12; i += 1) {
    const z = -VAULT.halfLen + (i / 12) * (VAULT.halfLen * 2);
    pts.push(archPoint(theta, z));
  }
  const purlin = new THREE.Mesh(
    new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 18, 0.020, 6, false),
    theta === Math.PI / 2 ? WOOD_DARK : WOOD
  );
  purlin.castShadow = true;
  house.add(purlin);
}

// base rails
for (const side of [-1, 1]) {
  const rail = new THREE.Mesh(roundedBoxGeometry(0.06, 0.05, VAULT.halfLen * 2 + 0.16, 0.015), WOOD_DARK);
  rail.position.set(side * VAULT.r, VAULT.baseY - 0.02, 0);
  rail.castShadow = true;
  house.add(rail);
}

// back glass wall (arched)
{
  const shape = new THREE.Shape();
  for (let i = 0; i <= 30; i += 1) {
    const theta = (i / 30) * Math.PI;
    const x = VAULT.r * Math.cos(theta);
    const y = VAULT.baseY + VAULT.r * Math.sin(theta);
    if (i === 0) shape.moveTo(x, y);
    else shape.lineTo(x, y);
  }
  shape.lineTo(-VAULT.r, VAULT.baseY - 0.02);
  shape.lineTo(VAULT.r, VAULT.baseY - 0.02);
  const geo = new THREE.ShapeGeometry(shape, 30);
  const back = new THREE.Mesh(geo, GLASS);
  back.position.z = -VAULT.halfLen - 0.005;
  back.renderOrder = 5;
  house.add(back);
}

// front edge is open; the roof ribs end at the front glass edge

/* 花谱墙                                                              */
/* ------------------------------------------------------------------ */

const posterTexture = makeCanvasTexture(1024, 620, (ctx, w, h) => {
  ctx.fillStyle = "#e5d3b8";
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = "rgba(90, 72, 55, 0.35)";
  ctx.lineWidth = 6;
  ctx.strokeRect(16, 16, w - 32, h - 32);

  ctx.fillStyle = "#2f281f";
  ctx.textAlign = "left";
  ctx.font = '600 52px "Noto Serif SC", "Songti SC", "SimSun", serif';
  ctx.fillText("五十花谱", 44, 86);
  ctx.fillStyle = "#9c6451";
  ctx.font = '400 22px "Noto Serif SC", "Songti SC", "SimSun", serif';
  ctx.fillText("P0 · 五朵已开 · 四十五朵待放", 250, 90);

  const cols = 10;
  const rows = 5;
  const startX = 54;
  const startY = 160;
  const cellW = (w - 108) / cols;
  const cellH = (h - 190) / rows;
  const openNames = FLOWERS.map((f) => f.name);
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (let i = 0; i < PLANNED_FLOWERS.length; i += 1) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    const x = startX + col * cellW + cellW / 2;
    const y = startY + row * cellH + cellH / 2;
    const open = openNames.includes(PLANNED_FLOWERS[i]);
    ctx.fillStyle = open ? "#a34f4a" : "rgba(70, 58, 44, 0.42)";
    ctx.font = open
      ? '600 30px "Noto Serif SC", "Songti SC", "SimSun", serif'
      : '400 26px "Noto Serif SC", "Songti SC", "SimSun", serif';
    ctx.fillText(PLANNED_FLOWERS[i], x, y);
    if (open) {
      ctx.beginPath();
      ctx.arc(x - 26, y - 1, 4.5, 0, Math.PI * 2);
      ctx.fillStyle = "#b6505d";
      ctx.fill();
    }
  }
});
const poster = new THREE.Mesh(
  new THREE.PlaneGeometry(1.35, 0.72),
  new THREE.MeshBasicMaterial({ map: posterTexture, toneMapped: false })
);
poster.position.set(0, 1.2, -1.0);
poster.castShadow = false;
house.add(poster);
const posterFrame = new THREE.Mesh(roundedBoxGeometry(1.43, 0.8, 0.035, 0.02), WOOD_LIGHT);
posterFrame.position.set(0, 1.2, -1.025);
posterFrame.castShadow = true;
house.add(posterFrame);

/* ------------------------------------------------------------------ */
/* Beds and flowers                                                    */
/* ------------------------------------------------------------------ */

const BEDS = [
  { id: "mei", x: -0.96, z: -0.06, accent: "#b6505d" },
  { id: "he", x: -0.64, z: 0.8, accent: "#b56d7d" },
  { id: "rose", x: 0.64, z: 0.8, accent: "#a93242" },
  { id: "camellia", x: 0.96, z: -0.06, accent: "#c0575e" },
  { id: "lily", x: 0.0, z: -0.72, accent: "#c39a4f" }
];

const pickables = [];
const flowerInstances = [];
const plaqueStates = [];

for (const bed of BEDS) {
  const entry = getFlower(bed.id);

  const ring = new THREE.Mesh(
    new THREE.CylinderGeometry(0.33, 0.355, 0.12, 36),
    STONE
  );
  ring.position.set(bed.x, 0.268, bed.z);
  ring.castShadow = true;
  ring.receiveShadow = true;
  scene.add(ring);

  const soil = new THREE.Mesh(new THREE.CircleGeometry(0.305, 36), soilMaterial());
  soil.rotation.x = -Math.PI / 2;
  soil.position.set(bed.x, 0.331, bed.z);
  soil.receiveShadow = true;
  scene.add(soil);

  const mossRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.302, 0.017, 6, 36),
    mossMaterial("#667a52")
  );
  mossRing.rotation.x = Math.PI / 2;
  mossRing.position.set(bed.x, 0.333, bed.z);
  mossRing.receiveShadow = true;
  scene.add(mossRing);

  const flower = createSculptedFlower(entry, { scale: 1.1, quality: "house" });
  flower.group.position.set(bed.x, 0.332, bed.z);
  scene.add(flower.group);

  for (const p of flower.pickables) {
    p.userData.flowerId = entry.id;
    pickables.push(p);
  }

  const plaque = makePlaque(entry.name, entry.latin, { accent: entry.palette.accent, width: 0.28, height: 0.095 });
  plaque.position.set(bed.x, 0.375, bed.z + 0.32);
  plaque.rotation.y = 0;
  plaque.scale.setScalar(1);
  scene.add(plaque);
  plaque.userData.hit.userData.flowerId = entry.id;
  pickables.push(plaque.userData.hit);
  plaqueStates.push({ plaque, entry, baseScale: 1 });

  const stake = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.014, 0.22, 8), WOOD_DARK);
  stake.position.set(bed.x, 0.31, bed.z + 0.3);
  stake.castShadow = true;
  scene.add(stake);

  const zoneTag = makePlaque(ZONES[entry.zone].label, "", {
    accent: ZONES[entry.zone].color,
    width: 0.1,
    height: 0.075
  });
  zoneTag.position.set(bed.x + 0.25, 0.37, bed.z + 0.06);
  zoneTag.rotation.y = 0;
  zoneTag.scale.setScalar(0.75);
  scene.add(zoneTag);

  flowerInstances.push({ entry, flower, bed });
}

/* ------------------------------------------------------------------ */
/* Lived-in props                                                      */
/* ------------------------------------------------------------------ */

// central fountain + rabbit keeper
const fountain = new THREE.Group();
fountain.position.set(0, 0.2, 0.02);
scene.add(fountain);

const basin = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.33, 0.11, 36), STONE);
basin.position.y = 0.055;
basin.castShadow = true;
basin.receiveShadow = true;
fountain.add(basin);
const basinWater = new THREE.Mesh(new THREE.CircleGeometry(0.275, 36), waterMaterial({ color: 0xa8d3c6 }));
basinWater.rotation.x = -Math.PI / 2;
basinWater.position.y = 0.115;
fountain.add(basinWater);
const spout = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.026, 0.12, 10), BRASS);
spout.position.y = 0.17;
fountain.add(spout);
const spoutTop = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.018, 12), BRASS);
spoutTop.position.y = 0.235;
fountain.add(spoutTop);

const rabbit = new THREE.Group();
const rabbitBody = new THREE.Mesh(new THREE.SphereGeometry(0.075, 18, 14), ceramicMaterial("#f3eee4"));
rabbitBody.scale.set(1, 1.2, 0.9);
rabbit.add(rabbitBody);
const rabbitHead = new THREE.Mesh(new THREE.SphereGeometry(0.055, 18, 14), ceramicMaterial("#f3eee4"));
rabbitHead.position.set(0.01, 0.105, 0.015);
rabbit.add(rabbitHead);
for (const side of [-1, 1]) {
  const ear = new THREE.Mesh(new THREE.SphereGeometry(0.025, 12, 10), ceramicMaterial("#f3eee4"));
  ear.scale.set(0.7, 2.1, 0.7);
  ear.position.set(side * 0.025, 0.18, 0.0);
  ear.rotation.z = side * 0.18;
  rabbit.add(ear);
}
const eyeMat = new THREE.MeshStandardMaterial({ color: 0x2e2820, roughness: 0.35 });
for (const side of [-1, 1]) {
  const eye = new THREE.Mesh(new THREE.SphereGeometry(0.008, 8, 6), eyeMat);
  eye.position.set(side * 0.026, 0.12, 0.062);
  rabbit.add(eye);
}
const nose = new THREE.Mesh(new THREE.SphereGeometry(0.007, 8, 6), new THREE.MeshStandardMaterial({ color: 0xd69a9a, roughness: 0.5 }));
nose.position.set(0, 0.105, 0.072);
rabbit.add(nose);
const tail = new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 6), ceramicMaterial("#ffffff"));
tail.position.set(0, -0.02, -0.075);
rabbit.add(tail);
const scarf = new THREE.Mesh(new THREE.TorusGeometry(0.040, 0.009, 6, 18), new THREE.MeshStandardMaterial({ color: 0xa34f4a, roughness: 0.55 }));
scarf.position.set(0.01, 0.065, 0.015);
scarf.rotation.x = Math.PI / 2;
rabbit.add(scarf);
rabbit.position.set(0.19, 0.34, 0.1);
rabbit.rotation.y = -0.5;
rabbit.castShadow = true;
scene.add(rabbit);
rabbit.traverse((o) => {
  if (o.isMesh) {
    o.castShadow = true;
    o.receiveShadow = true;
  }
});

// watering can
const can = new THREE.Group();
can.position.set(-1.22, 0.212, 0.62);
scene.add(can);
const canBody = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.085, 0.16, 18), brassMaterial({ color: 0x9f8056 }));
canBody.position.y = 0.08;
can.add(canBody);
const canSpout = new THREE.Mesh(new THREE.TubeGeometry(
  new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.05, 0.1, 0),
    new THREE.Vector3(0.17, 0.16, 0),
    new THREE.Vector3(0.22, 0.23, 0)
  ]), 12, 0.012, 6, false
), brassMaterial({ color: 0x9f8056 }));
can.add(canSpout);
const canHandle = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.012, 6, 12, Math.PI), brassMaterial({ color: 0x9f8056 }));
canHandle.position.set(-0.03, 0.16, 0);
canHandle.rotation.z = Math.PI / 2;
can.add(canHandle);

// stacked pots
for (let i = 0; i < 3; i += 1) {
  const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.095, 0.075, 0.11, 16), ceramicMaterial(i === 1 ? "#c9b29c" : "#d8c9b5"));
  pot.position.set(1.2, 0.268 + i * 0.11, 0.6);
  pot.rotation.y = i * 0.4;
  pot.castShadow = true;
  scene.add(pot);
}

// wooden stool
const stool = new THREE.Group();
stool.position.set(1.12, 0.21, -0.62);
scene.add(stool);
const stoolTop = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.03, 18), WOOD_LIGHT);
stoolTop.position.y = 0.18;
stool.add(stoolTop);
for (let i = 0; i < 3; i += 1) {
  const a = (i / 3) * Math.PI * 2;
  const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.016, 0.18, 6), WOOD_DARK);
  leg.position.set(Math.cos(a) * 0.075, 0.09, Math.sin(a) * 0.075);
  leg.rotation.z = Math.cos(a) * 0.12;
  leg.rotation.x = Math.sin(a) * 0.12;
  stool.add(leg);
}

// small seed boxes
for (let i = 0; i < 4; i += 1) {
  const box = new THREE.Mesh(roundedBoxGeometry(0.11, 0.035, 0.075, 0.008), WOOD_LIGHT);
  box.position.set(-0.85 + i * 0.13, 0.23, -0.72);
  box.rotation.y = i * 0.25;
  box.castShadow = true;
  scene.add(box);
}

// hanging lanterns
const lanterns = [];
for (const [x, z] of [[-1.18, 0.82], [1.18, -0.78], [0.0, -0.95]]) {
  const chain = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.35, 5), brassMaterial({ color: 0x8c6f49 }));
  chain.position.set(x, 1.54, z);
  house.add(chain);
  const lantern = new THREE.Group();
  lantern.position.set(x, 1.34, z);
  const cage = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.12, 8, 1, true), brassMaterial({ color: 0xb08a52 }));
  cage.material.side = THREE.DoubleSide;
  lantern.add(cage);
  const glow = new THREE.Mesh(new THREE.SphereGeometry(0.032, 12, 10), new THREE.MeshBasicMaterial({ color: 0xffd39a }));
  lantern.add(glow);
  const top = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.02, 8), brassMaterial({ color: 0xb08a52 }));
  top.position.y = 0.07;
  lantern.add(top);
  const point = new THREE.PointLight(0xffb36b, 16, 2.4, 2);
  point.position.set(0, 0, 0);
  point.castShadow = false;
  lantern.add(point);
  house.add(lantern);
  lanterns.push({ group: lantern, light: point, base: 16, phase: Math.random() * Math.PI * 2 });
}

// hanging planters
for (const [x, z] of [[-1.12, 0.62], [1.12, -0.55]]) {
  const chain2 = new THREE.Mesh(new THREE.CylinderGeometry(0.0035, 0.0035, 0.2, 5), brassMaterial({ color: 0x8c6f49 }));
  chain2.position.set(x, 1.34, z);
  house.add(chain2);
  const hpot = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.045, 0.1, 14), ceramicMaterial("#d8c9b5"));
  hpot.position.set(x, 1.22, z);
  hpot.castShadow = true;
  house.add(hpot);
  const soil2 = new THREE.Mesh(new THREE.CircleGeometry(0.060, 16), soilMaterial());
  soil2.rotation.x = -Math.PI / 2;
  soil2.position.set(x, 1.272, z);
  house.add(soil2);
  for (let k = 0; k < 6; k += 1) {
    const a = k * 1.1;
    const leaf2 = new THREE.Mesh(new THREE.SphereGeometry(0.022, 7, 5), new THREE.MeshStandardMaterial({ color: 0x6f8a5c, roughness: 0.65, side: THREE.DoubleSide }));
    leaf2.scale.set(0.6, 1.6, 0.35);
    leaf2.position.set(x + Math.cos(a) * 0.045, 1.18 - k * 0.018, z + Math.sin(a) * 0.045);
    leaf2.rotation.z = Math.cos(a) * 0.5;
    leaf2.rotation.x = Math.sin(a) * 0.5;
    house.add(leaf2);
  }
}

// broom in the corner
// central stone path
const pathSlabs = [];
for (let i = 0; i < 7; i += 1) {
  const slab = new THREE.Mesh(roundedBoxGeometry(0.24, 0.025, 0.16, 0.03), STONE);
  slab.position.set(Math.sin(i * 0.35) * 0.045, 0.222 + i * 0.001, 0.44 + i * 0.11);
  slab.rotation.y = (i % 2 === 0 ? 0.06 : -0.05) + i * 0.01;
  slab.receiveShadow = true;
  slab.castShadow = true;
  scene.add(slab);
  pathSlabs.push(slab);
}

// front threshold stone
const threshold = new THREE.Mesh(roundedBoxGeometry(1.1, 0.055, 0.2, 0.04), STONE);
threshold.position.set(0, 0.24, 1.22);
threshold.receiveShadow = true;
threshold.castShadow = true;
scene.add(threshold);

const broom = new THREE.Group();
broom.position.set(1.35, 0.21, 0.93);
broom.rotation.z = -0.18;
scene.add(broom);
const broomHandle = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.014, 0.95, 6), WOOD_DARK);
broomHandle.position.y = 0.5;
broom.add(broomHandle);
const bristles = new THREE.Mesh(new THREE.ConeGeometry(0.09, 0.18, 10), new THREE.MeshStandardMaterial({ color: 0xb89a62, roughness: 0.9 }));
bristles.position.y = 0.06;
bristles.rotation.x = Math.PI;
broom.add(bristles);

/* ------------------------------------------------------------------ */
// a warm pool of light from the crown
{
  const spot = new THREE.SpotLight(0xffc78c, 26, 4.0, Math.PI / 4.6, 0.6, 2);
  spot.position.set(1.0, 2.45, 1.1);
  spot.target.position.set(0.0, 0.25, 0.05);
  scene.add(spot);
  scene.add(spot.target);
}

// round woven rug under the fountain
{
  const rug = new THREE.Mesh(new THREE.CircleGeometry(0.48, 32), new THREE.MeshStandardMaterial({ color: 0xc9a87a, roughness: 0.95, side: THREE.DoubleSide }));
  rug.rotation.x = -Math.PI / 2;
  rug.position.set(0, 0.226, 0.02);
  rug.receiveShadow = true;
  scene.add(rug);
  const rugRing = new THREE.Mesh(new THREE.RingGeometry(0.42, 0.48, 32), new THREE.MeshStandardMaterial({ color: 0x9e7c54, roughness: 0.95, side: THREE.DoubleSide }));
  rugRing.rotation.x = -Math.PI / 2;
  rugRing.position.set(0, 0.228, 0.02);
  scene.add(rugRing);
}

// ground cover, fallen petals, pebbles, grass
{
  const ground = new THREE.Group();
  scene.add(ground);

  for (let i = 0; i < 9; i += 1) {
    const patch = new THREE.Mesh(new THREE.CircleGeometry(1, 12), mossMaterial(i % 2 ? "#667a52" : "#72855a"));
    patch.rotation.x = -Math.PI / 2;
    patch.position.set((Math.random() - 0.5) * 2.2, 0.224 + i * 0.0004, (Math.random() - 0.5) * 1.5);
    patch.scale.set(0.08 + Math.random() * 0.12, 0.05 + Math.random() * 0.09, 1);
    patch.receiveShadow = true;
    ground.add(patch);
  }

  const pebbleGeo = new THREE.IcosahedronGeometry(1, 0);
  const pebbleMat = stoneMaterial("#8f8574");
  const pebbles = new THREE.InstancedMesh(pebbleGeo, pebbleMat, 28);
  const dummy = new THREE.Object3D();
  for (let i = 0; i < 28; i += 1) {
    const a = Math.random() * Math.PI * 2;
    const r = 0.35 + Math.random() * 1.15;
    dummy.position.set(Math.cos(a) * r, 0.228, Math.sin(a) * r * 0.75);
    dummy.rotation.set(Math.random(), Math.random(), Math.random());
    dummy.scale.set(0.008 + Math.random() * 0.016, 0.006 + Math.random() * 0.01, 0.008 + Math.random() * 0.016);
    dummy.updateMatrix();
    pebbles.setMatrixAt(i, dummy.matrix);
  }
  pebbles.instanceMatrix.needsUpdate = true;
  pebbles.castShadow = true;
  pebbles.receiveShadow = true;
  ground.add(pebbles);

  const grassGeo = new THREE.ConeGeometry(1, 1, 4);
  const grassMat = new THREE.MeshStandardMaterial({ color: 0x5f7d50, roughness: 0.8 });
  const grass = new THREE.InstancedMesh(grassGeo, grassMat, 46);
  for (let i = 0; i < 46; i += 1) {
    const a = Math.random() * Math.PI * 2;
    const r = 0.4 + Math.random() * 1.2;
    dummy.position.set(Math.cos(a) * r, 0.27, Math.sin(a) * r * 0.75);
    dummy.rotation.set((Math.random() - 0.5) * 0.3, Math.random() * Math.PI, (Math.random() - 0.5) * 0.3);
    dummy.scale.set(0.012 + Math.random() * 0.008, 0.03 + Math.random() * 0.035, 0.012 + Math.random() * 0.008);
    dummy.updateMatrix();
    grass.setMatrixAt(i, dummy.matrix);
  }
  grass.instanceMatrix.needsUpdate = true;
  grass.castShadow = true;
  ground.add(grass);

  // fallen petals as one instanced draw
  const fallenGeo = petalUnit({ cup: 0.12, curl: 0.02, tip: 0.5, uPower: 1.0, segmentsU: 8, segmentsV: 6 });
  const fallenMat = petalMaterial("#ffffff", { sheen: 0.2, roughness: 0.62 });
  const fallen = new THREE.InstancedMesh(fallenGeo, fallenMat, 26);
  const c = new THREE.Color();
  for (let i = 0; i < 26; i += 1) {
    const a = Math.random() * Math.PI * 2;
    const r = 0.25 + Math.random() * 1.25;
    dummy.position.set(Math.cos(a) * r, 0.232, Math.sin(a) * r * 0.75);
    dummy.rotation.set(-Math.PI / 2 + (Math.random() - 0.5) * 0.2, Math.random() * Math.PI, Math.random() * Math.PI);
    dummy.scale.set(0.014 + Math.random() * 0.018, 0.022 + Math.random() * 0.022, 0.022 + Math.random() * 0.022);
    dummy.updateMatrix();
    fallen.setMatrixAt(i, dummy.matrix);
    c.set(["#e9b7b6", "#d99aa2", "#c88a92", "#f2d7cf"][i % 4]);
    fallen.setColorAt(i, c);
  }
  fallen.instanceMatrix.needsUpdate = true;
  if (fallen.instanceColor) fallen.instanceColor.needsUpdate = true;
  fallen.receiveShadow = true;
  ground.add(fallen);
}

// a small workbench with a book and a cup
{
  const bench = new THREE.Group();
  bench.position.set(-1.05, 0.224, 0.78);
  bench.rotation.y = 0.18;
  scene.add(bench);
  const seat = new THREE.Mesh(roundedBoxGeometry(0.46, 0.035, 0.16, 0.02), WOOD_LIGHT);
  seat.position.y = 0.16;
  seat.castShadow = true;
  seat.receiveShadow = true;
  bench.add(seat);
  for (const side of [-1, 1]) {
    for (const zside of [-1, 1]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.016, 0.16, 6), WOOD_DARK);
      leg.position.set(side * 0.18, 0.08, zside * 0.055);
      leg.castShadow = true;
      bench.add(leg);
    }
  }
  const book = new THREE.Mesh(roundedBoxGeometry(0.12, 0.025, 0.08, 0.008), new THREE.MeshStandardMaterial({ color: 0x7d5a44, roughness: 0.8 }));
  book.position.set(-0.08, 0.187, 0.01);
  book.rotation.y = 0.25;
  bench.add(book);
  const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.016, 0.04, 12), ceramicMaterial("#e7dcc7"));
  cup.position.set(0.12, 0.19, 0.02);
  bench.add(cup);
}

// a cut-flower basket
{
  const basket = new THREE.Group();
  basket.position.set(1.08, 0.224, 0.86);
  scene.add(basket);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.075, 0.08, 12, 1, true), new THREE.MeshStandardMaterial({ color: 0xb58b55, roughness: 0.85, side: THREE.DoubleSide }));
  body.position.y = 0.06;
  body.castShadow = true;
  basket.add(body);
  const base = new THREE.Mesh(new THREE.CircleGeometry(0.075, 12), new THREE.MeshStandardMaterial({ color: 0x8f6b40, roughness: 0.9, side: THREE.DoubleSide }));
  base.rotation.x = -Math.PI / 2;
  base.position.y = 0.025;
  basket.add(base);
  for (let i = 0; i < 3; i += 1) {
    const a = i * 2.1;
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.005, 0.22, 5), stemMaterial("#6f8a5c"));
    stem.position.set(Math.cos(a) * 0.025, 0.17, Math.sin(a) * 0.025);
    stem.rotation.z = Math.cos(a) * 0.2;
    basket.add(stem);
    const bud = new THREE.Mesh(new THREE.SphereGeometry(0.025, 10, 8), petalMaterial(i === 1 ? "#c88a92" : "#e9b7b6"));
    bud.scale.set(0.8, 1.2, 0.8);
    bud.position.set(Math.cos(a) * 0.03, 0.27, Math.sin(a) * 0.03);
    basket.add(bud);
  }
}

/* Dust and ambient                                                    */
/* ------------------------------------------------------------------ */

const dust = makeDust(150, new THREE.Vector3(2.7, 1.65, 1.8), 0xffe8c8);
dust.position.set(0, 0.25, 0);
house.add(dust);

/* ------------------------------------------------------------------ */
/* Camera + interaction                                                */
/* ------------------------------------------------------------------ */

const orbit = createOrbit({
  camera,
  dom: renderer.domElement,
  target: new THREE.Vector3(0, 0.64, 0.03),
  radius: 5.15,
  theta: 0.3,
  phi: 1.4,
  minRadius: 1.3,
  maxRadius: 6.5,
  autoRotate: false,
  autoRotateSpeed: 0.045,
  onTap: (event) => handleTap(event)
});

const tooltip = document.getElementById("tooltip");
let hoveredId = null;
let hoveredPlaque = null;
let activeCard = null;
let activeCardId = null;

function setHover(id, screenX, screenY) {
  if (lastPointer) lastPointer.x = screenX;
  if (lastPointer) lastPointer.y = screenY;
  if (id === hoveredId) {
    if (id && tooltip && lastPointer) {
      tooltip.style.left = `${lastPointer.x + 16}px`;
      tooltip.style.top = `${lastPointer.y + 14}px`;
    }
    return;
  }
  if (hoveredPlaque) {
    const state = plaqueStates.find((p) => p.entry.id === hoveredId);
    if (state) {
      state.plaque.scale.setScalar(state.baseScale);
      const face = state.plaque.userData.face;
      face.material.emissive.setHex(0x000000);
      face.material.emissiveIntensity = 0;
    }
  }
  hoveredId = id;

  const state = plaqueStates.find((p) => p.entry.id === id);
  if (state) {
    hoveredPlaque = state.plaque;
    state.plaque.scale.setScalar(state.baseScale * 1.05);
    const face = state.plaque.userData.face;
    face.material.emissive.setHex(new THREE.Color(state.entry.palette.accent).getHex());
    face.material.emissiveIntensity = 0.16;
  } else {
    hoveredPlaque = null;
  }

  if (id && tooltip) {
    const entry = getFlower(id);
    tooltip.textContent = `${entry.name} · ${entry.language.zh.join(" / ")}`;
    tooltip.classList.add("is-on");
    if (lastPointer) {
      tooltip.style.left = `${lastPointer.x + 16}px`;
      tooltip.style.top = `${lastPointer.y + 14}px`;
    }
  } else if (tooltip) {
    tooltip.classList.remove("is-on");
  }
}

const lastPointer = { x: 0, y: 0 };

function updatePointer(event) {
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
  lastPointer.x = event.clientX;
  lastPointer.y = event.clientY;
}

renderer.domElement.addEventListener("pointermove", (event) => {
  updatePointer(event);
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  if (hits.length) {
    const id = hits[0].object.userData.flowerId;
    setHover(id, event.clientX, event.clientY);
    renderer.domElement.style.cursor = "pointer";
  } else {
    setHover(null, event.clientX, event.clientY);
    renderer.domElement.style.cursor = "grab";
  }
});

renderer.domElement.addEventListener("pointerleave", () => {
  setHover(null, lastPointer.x, lastPointer.y);
  renderer.domElement.style.cursor = "default";
});

function handleTap(event) {
  updatePointer(event);
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(pickables, false);
  if (!hits.length) {
    if (activeCard) closeCard();
    return;
  }
  const id = hits[0].object.userData.flowerId;
  if (id) openFlower(id);
}

const cardMount = document.getElementById("card-mount");

function openFlower(id) {
  const entry = getFlower(id);
  if (activeCardId === id) return;
  closeCard();
  activeCardId = id;
  activeCard = createCard(entry, {
    mode: "house",
    audio,
    onClose: closeCard,
    onEnter: (e) => {
      window.location.href = `flower.html?id=${encodeURIComponent(e.id)}`;
    }
  });
  cardMount.appendChild(activeCard);
  const bed = BEDS.find((b) => b.id === id) || BEDS[0];
  orbit.focus({
    target: new THREE.Vector3(bed.x, 0.62, bed.z),
    radius: 1.75,
    theta: 0.42,
    phi: 1.12,
    duration: 1.25
  });
  window.__activeFlower = id;
  syncAudioState();
}

function closeCard() {
  if (activeCard) {
    activeCard.cardControl?.destroy?.();
    activeCard.remove();
  }
  activeCard = null;
  activeCardId = null;
  window.__activeFlower = null;
  orbit.reset();
  syncAudioState();
}

function syncAudioState() {
  window.__audioState = audio.getState();
}

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeCard();
});

window.__openFlower = openFlower;
window.__closeCard = closeCard;

/* ------------------------------------------------------------------ */
/* Controls                                                            */
/* ------------------------------------------------------------------ */

const btnAmbient = document.getElementById("btn-ambient");
const btnRotate = document.getElementById("btn-rotate");
const btnReset = document.getElementById("btn-reset");

btnAmbient?.addEventListener("click", () => {
  if (audio.ambientOn) {
    audio.stopAmbient();
    btnAmbient.classList.remove("is-on");
  } else {
    audio.startAmbient();
    btnAmbient.classList.add("is-on");
  }
  syncAudioState();
});

btnRotate?.addEventListener("click", () => {
  const on = !btnRotate.classList.contains("is-on");
  orbit.setAutoRotate(on);
  btnRotate.classList.toggle("is-on", on);
});

btnReset?.addEventListener("click", () => {
  closeCard();
  orbit.reset();
});

/* ------------------------------------------------------------------ */
/* Animation                                                           */
/* ------------------------------------------------------------------ */

let statTick = 0;
stage.start((dt, t) => {
  orbit.update(dt);

  for (const item of flowerInstances) {
    const sway = item.flower.plant.userData.sway;
    if (sway) {
      item.flower.plant.rotation.z = Math.sin(t * 0.55 + sway.phase) * sway.amount;
      item.flower.plant.rotation.x = Math.sin(t * 0.42 + sway.phase * 1.4) * sway.amount * 0.5;
    }
    const ripples = item.flower.plant.userData.ripples;
    if (ripples) {
      for (const ring of ripples) {
        const k = (Math.sin(t * 0.8 + ring.userData.phase) + 1) * 0.5;
        ring.scale.setScalar(1 + k * 0.35);
        ring.material.opacity = 0.16 + (1 - k) * 0.35;
      }
    }
  }

  for (const lantern of lanterns) {
    lantern.light.intensity = lantern.base + Math.sin(t * 1.7 + lantern.phase) * 0.08;
  }

  updateDust(dust, t);

  statTick += 1;
  if (statTick % 45 === 0) {
    const info = renderer.info;
    window.__sceneStats = {
      page: "house",
      flowers: FLOWERS.length,
      triangles: info.render.triangles,
      calls: info.render.calls,
      geometries: info.memory.geometries,
      textures: info.memory.textures
    };
  }
});

/* ------------------------------------------------------------------ */
/* Boot                                                                */
/* ------------------------------------------------------------------ */

const loading = document.getElementById("loading");
requestAnimationFrame(() => {
  loading?.classList.add("is-hidden");
  syncAudioState();
  setTimeout(() => {
    renderer.shadowMap.autoUpdate = false;
  }, 1800);
});
