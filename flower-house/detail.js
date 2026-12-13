import * as THREE from "three";
import {
  createStage,
  addStudioLights,
  createOrbit,
  makeCanvasTexture,
  makeContactShadow,
  makePlaque,
  roundedBoxGeometry,
  makeDust,
  updateDust
} from "./shared/scene-kit.js";
import {
  woodMaterial,
  stoneMaterial,
  linenMaterial,
  ceramicMaterial,
  brassMaterial,
  petalMaterial
} from "./shared/materials.js";
import { createSculptedFlower } from "./shared/flower-sculpt.js";
import { PETAL_GEO } from "./shared/flower-factory.js";
import { createCard } from "./shared/card.js";
import { FlowerAudio } from "./shared/audio.js";
import { getFlower, neighbors, FLOWERS } from "./data/flowers.js";

const params = new URLSearchParams(window.location.search);
const entry = getFlower(params.get("id") || FLOWERS[0].id);
const nav = neighbors(entry.id);

document.title = `${entry.name} · 花语花房`;
document.documentElement.style.setProperty("--accent", entry.palette.accent);

const brandEl = document.getElementById("detail-brand");
if (brandEl) brandEl.textContent = entry.name;
const subEl = document.getElementById("detail-subtitle");
if (subEl) subEl.textContent = `${entry.zoneName} · ${entry.family} · ${entry.season}`;

const container = document.getElementById("stage");
const stage = createStage(container, { fov: 30, exposure: 1.07 });
const { scene, camera, renderer } = stage;
addStudioLights(scene);

const audio = new FlowerAudio();
window.__audio = audio;

/* ------------------------------------------------------------------ */
/* Mat, plinth, halo                                                   */
/* ------------------------------------------------------------------ */

const mat = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.4), linenMaterial("#eee5d4"));
mat.rotation.x = -Math.PI / 2;
mat.receiveShadow = true;
scene.add(mat);

const shadow = makeContactShadow(2.2, 1.7, 0.3);
shadow.position.y = 0.003;
scene.add(shadow);

const plinth = new THREE.Mesh(roundedBoxGeometry(0.98, 0.13, 0.74, 0.05), woodMaterial("#a97c4e"));
plinth.position.y = 0.07;
plinth.castShadow = true;
plinth.receiveShadow = true;
scene.add(plinth);

const plinthTop = new THREE.Mesh(roundedBoxGeometry(0.92, 0.04, 0.68, 0.04), stoneMaterial("#c9bfae"));
plinthTop.position.y = 0.155;
plinthTop.castShadow = true;
plinthTop.receiveShadow = true;
scene.add(plinthTop);

const haloTexture = makeCanvasTexture(1024, 1024, (ctx, w, h) => {
  const cx = w * 0.5;
  const cy = h * 0.52;
  const g = ctx.createRadialGradient(cx, cy, 10, cx, cy, w * 0.46);
  g.addColorStop(0.0, "rgba(255, 250, 238, 0.85)");
  g.addColorStop(0.28, "rgba(255, 246, 230, 0.42)");
  g.addColorStop(0.62, "rgba(255, 240, 220, 0.12)");
  g.addColorStop(1.0, "rgba(255, 240, 220, 0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = entry.palette.accent;
  ctx.globalAlpha = 0.1;
  ctx.lineWidth = 2;
  for (const r of [w * 0.26, w * 0.32, w * 0.38]) {
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
});
const halo = new THREE.Mesh(
  new THREE.PlaneGeometry(3.6, 3.6),
  new THREE.MeshBasicMaterial({ map: haloTexture, transparent: true, depthWrite: false })
);
halo.position.set(0, 0.95, -0.95);
halo.renderOrder = 0;
scene.add(halo);

/* ------------------------------------------------------------------ */
/* The flower                                                          */
/* ------------------------------------------------------------------ */

const flower = createSculptedFlower(entry, { scale: 1.3, quality: "detail" });
flower.group.position.set(0, 0.175, 0);
scene.add(flower.group);

const plaque = makePlaque(entry.name, entry.latin, { accent: entry.palette.accent, width: 0.3, height: 0.1 });
plaque.position.set(0, 0.23, 0.43);
plaque.rotation.x = -0.12;
scene.add(plaque);

const stake = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.014, 0.12, 8), woodMaterial("#845c35"));
stake.position.set(0, 0.2, 0.42);
scene.add(stake);

/* ------------------------------------------------------------------ */
/* Floating petals                                                     */
/* ------------------------------------------------------------------ */

const floatMat = petalMaterial(entry.palette.petal, { sheen: 0.25, roughness: 0.6 });
const floatPetals = [];
const rand = Math.random;
for (let i = 0; i < 11; i += 1) {
  const petal = new THREE.Mesh(PETAL_GEO, floatMat);
  const a = rand() * Math.PI * 2;
  const r = 0.28 + rand() * 0.55;
  petal.position.set(Math.cos(a) * r, 0.35 + rand() * 0.9, Math.sin(a) * r - 0.1);
  petal.rotation.set(rand() * Math.PI, rand() * Math.PI, rand() * Math.PI);
  petal.scale.set(0.022 + rand() * 0.018, 0.035 + rand() * 0.025, 0.035 + rand() * 0.025);
  petal.userData.phase = rand() * Math.PI * 2;
  petal.userData.speed = 0.02 + rand() * 0.04;
  petal.userData.baseY = petal.position.y;
  scene.add(petal);
  floatPetals.push(petal);
}

const dust = makeDust(90, new THREE.Vector3(1.9, 1.4, 1.2), 0xffe8c8);
dust.position.set(0, 0.2, 0);
scene.add(dust);

/* ------------------------------------------------------------------ */
/* Camera                                                              */
/* ------------------------------------------------------------------ */

const detailPresets = {
  branch: { y: 1.0, r: 2.85, theta: 0.5, phi: 1.16 },
  lotus: { y: 0.42, r: 2.0, theta: 0.5, phi: 1.12 },
  rose: { y: 0.9, r: 2.8, theta: 0.5, phi: 1.12 },
  camellia: { y: 0.8, r: 2.8, theta: 0.5, phi: 1.14 },
  lily: { y: 0.78, r: 2.55, theta: 0.5, phi: 1.12 }
};
const preset = detailPresets[entry.model?.archetype] || detailPresets.branch;

const orbit = createOrbit({
  camera,
  dom: renderer.domElement,
  target: new THREE.Vector3(0, preset.y, 0),
  radius: preset.r,
  theta: preset.theta,
  phi: preset.phi,
  minRadius: 0.5,
  maxRadius: 4.2,
  autoRotate: false,
  autoRotateSpeed: 0.045
});

/* ------------------------------------------------------------------ */
/* Card + navigation                                                   */
/* ------------------------------------------------------------------ */

const cardMount = document.getElementById("card-mount");
const card = createCard(entry, { mode: "detail", audio });
cardMount.appendChild(card);

const prev = document.getElementById("prev-link");
const next = document.getElementById("next-link");
const back = document.getElementById("back-link");
if (prev) {
  prev.href = `flower.html?id=${encodeURIComponent(nav.prev.id)}`;
  prev.textContent = `← ${nav.prev.name}`;
}
if (next) {
  next.href = `flower.html?id=${encodeURIComponent(nav.next.id)}`;
  next.textContent = `${nav.next.name} →`;
}
if (back) back.href = "index.html";

const indexEl = document.getElementById("detail-index");
if (indexEl) indexEl.textContent = `${String(nav.index + 1).padStart(2, "0")} / 05 · P0`;

window.__detail = {
  id: entry.id,
  name: entry.name,
  index: nav.index
};

window.addEventListener("beforeunload", () => {
  audio.stopFlower();
  audio.stopAmbient();
});

/* ------------------------------------------------------------------ */
/* Animation                                                           */
/* ------------------------------------------------------------------ */

let statTick = 0;
stage.start((dt, t) => {
  orbit.update(dt);

  const sway = flower.plant.userData.sway;
  if (sway) {
    flower.plant.rotation.z = Math.sin(t * 0.55 + sway.phase) * sway.amount;
    flower.plant.rotation.x = Math.sin(t * 0.4 + sway.phase * 1.6) * sway.amount * 0.5;
  }

  for (const petal of floatPetals) {
    petal.position.y = petal.userData.baseY + Math.sin(t * 0.4 + petal.userData.phase) * 0.08;
    petal.rotation.x += dt * petal.userData.speed;
    petal.rotation.y += dt * petal.userData.speed * 0.6;
  }

  updateDust(dust, t);

  statTick += 1;
  if (statTick % 45 === 0) {
    const info = renderer.info;
    window.__sceneStats = {
      page: "detail",
      flower: entry.id,
      triangles: info.render.triangles,
      calls: info.render.calls,
      geometries: info.memory.geometries,
      textures: info.memory.textures
    };
  }
});

window.__audioState = audio.getState();

const loading = document.getElementById("loading");
requestAnimationFrame(() => {
  loading?.classList.add("is-hidden");
});
