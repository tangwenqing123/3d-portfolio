import * as THREE from "three";
import {
  createStage,
  addStudioLights,
  createOrbit,
  makeContactShadow,
  roundedBoxGeometry,
  makeCanvasTexture
} from "./shared/scene-kit.js";
import { woodMaterial, stoneMaterial, linenMaterial } from "./shared/materials.js";
import { createSculptedFlower } from "./shared/flower-sculpt.js";
import { getFlower } from "./data/flowers.js";

const entry = getFlower(new URLSearchParams(location.search).get("id") || "mei");
document.title = "Shape Study · " + entry.name;
const stage = createStage(document.getElementById("stage"), { fov: 30, exposure: 0.84 });
const { scene, camera, renderer } = stage;
addStudioLights(scene, { hemiIntensity: 0.26, keyIntensity: 3.4, fillIntensity: 0.48, rimIntensity: 1.5 });

const mat = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 2.4), linenMaterial("#e2d5bf"));
mat.rotation.x = -Math.PI / 2;
mat.receiveShadow = true;
scene.add(mat);

const shadow = makeContactShadow(1.8, 1.4, 0.32);
scene.add(shadow);

const plinth = new THREE.Mesh(roundedBoxGeometry(0.9, 0.12, 0.7, 0.05), woodMaterial("#8f6238"));
plinth.position.y = 0.06;
plinth.castShadow = true;
plinth.receiveShadow = true;
scene.add(plinth);

const top = new THREE.Mesh(roundedBoxGeometry(0.84, 0.04, 0.64, 0.04), stoneMaterial("#aea188"));
top.position.y = 0.14;
top.castShadow = true;
top.receiveShadow = true;
scene.add(top);

const backdrop = makeCanvasTexture(1024, 1024, (ctx, w, h) => {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, "#1d2621");
  g.addColorStop(0.42, "#3d4d43");
  g.addColorStop(0.72, "#7f8a6d");
  g.addColorStop(1, "#c7b58e");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  const warm = ctx.createRadialGradient(w * 0.44, h * 0.34, 0, w * 0.44, h * 0.34, w * 0.5);
  warm.addColorStop(0, "rgba(255, 225, 178, 0.45)");
  warm.addColorStop(0.55, "rgba(255, 215, 160, 0.10)");
  warm.addColorStop(1, "rgba(255, 215, 160, 0)");
  ctx.fillStyle = warm;
  ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 4000; i += 1) {
    ctx.fillStyle = Math.random() < 0.5 ? "rgba(255,255,255,0.02)" : "rgba(0,0,0,0.03)";
    ctx.fillRect(Math.random() * w, Math.random() * h, 1.4, 1.4);
  }
});
const backdropMesh = new THREE.Mesh(
  new THREE.PlaneGeometry(4.8, 4.2),
  new THREE.MeshBasicMaterial({ map: backdrop, toneMapped: false })
);
backdropMesh.position.set(0, 1.0, -1.25);
scene.add(backdropMesh);

const flower = createSculptedFlower(entry, { scale: 1.15 });
window.__flower = flower;
flower.group.position.set(0, 0.16, 0);
scene.add(flower.group);

const orbit = createOrbit({
  camera,
  dom: renderer.domElement,
  target: new THREE.Vector3(0, 0.6, 0),
  radius: 3.55,
  theta: 0.38,
  phi: 1.2,
  minRadius: 0.8,
  maxRadius: 4.0
});

window.__setView = (theta, phi, radius, targetY = 0.62) => {
  orbit.focus({
    target: new THREE.Vector3(0, targetY, 0),
    radius,
    theta,
    phi,
    duration: 0.01
  });
  orbit.update(0.02);
};

let tick = 0;
stage.start((dt, t) => {
  orbit.update(dt);
  const sway = flower.plant.userData.sway;
  if (sway) {
    flower.plant.rotation.z = Math.sin(t * 0.55 + sway.phase) * sway.amount;
    flower.plant.rotation.x = Math.sin(t * 0.4 + sway.phase * 1.6) * sway.amount * 0.5;
  }
  tick += 1;
  if (tick % 30 === 0) {
    window.__sceneStats = {
      page: "shape-study",
      triangles: renderer.info.render.triangles,
      calls: renderer.info.render.calls,
      geometries: renderer.info.memory.geometries,
      textures: renderer.info.memory.textures
    };
  }
});

requestAnimationFrame(() => document.getElementById("loading")?.classList.add("is-hidden"));
