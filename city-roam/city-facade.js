// city-facade.js — 程序化建筑窗格（Task V2-2）
// 零贴图文件：日间格纹 map + 夜间随机亮窗 emissiveMap 全部 canvas 生成，共享材质零克隆。
// UV 密度在 Blender 构建期已按 3m 窗距烘焙；此处只做共享材质挂贴图 + 逐楼 UV 偏移去相关化。
import * as THREE from 'three';

const TEX_SIZE = 256;
const WIN = 18, GAP = 14;          // 贴图 256px ≈ 一层楼 24m 窗带（uv 1 单位 = 3m → 8 列窗）

function strHash01(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return ((h >>> 0) % 10000) / 10000;
}

function makeDayCanvas() {
  const c = document.createElement('canvas');
  c.width = c.height = TEX_SIZE;
  const g = c.getContext('2d');
  // 8×8 窗格/贴图（贴图 1 单位 = 24m = 8 个 3m 开间，窗 ~1.5m 宽）
  g.fillStyle = '#ffffff';
  g.fillRect(0, 0, TEX_SIZE, TEX_SIZE);
  for (let y = 7; y < TEX_SIZE - WIN; y += WIN + GAP) {
    for (let x = 7; x < TEX_SIZE - WIN; x += WIN + GAP) {
      const v = 0.75 + Math.random() * 0.15;
      g.fillStyle = `rgb(${Math.round(88 * v)},${Math.round(112 * v)},${Math.round(138 * v)})`;
      g.fillRect(x, y, WIN, WIN);
    }
  }
  return c;
}

function makeNightCanvas() {
  const c = document.createElement('canvas');
  c.width = c.height = TEX_SIZE;
  const g = c.getContext('2d');
  g.fillStyle = '#000000';
  g.fillRect(0, 0, TEX_SIZE, TEX_SIZE);
  for (let y = 7; y < TEX_SIZE - WIN; y += WIN + GAP) {
    for (let x = 7; x < TEX_SIZE - WIN; x += WIN + GAP) {
      if (Math.random() < 0.42) {
        const warm = 195 + Math.round(Math.random() * 60);
        g.fillStyle = `rgb(${warm},${Math.round(warm * 0.8)},${Math.round(warm * 0.52)})`;
        g.fillRect(x, y, WIN, WIN);
      }
    }
  }
  return c;
}

export function applyFacade(matByName, buildingMeshes) {
  const texDay = new THREE.CanvasTexture(makeDayCanvas());
  const texNight = new THREE.CanvasTexture(makeNightCanvas());
  for (const t of [texDay, texNight]) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
  }
  for (const name of ['glass', 'concrete']) {
    const m = matByName.get(name);
    if (!m) continue;
    m.map = texDay;
    m.emissiveMap = texNight;
    if (!m.emissive || m.emissive.getHex() === 0x000000) m.emissive.setHex(0xffd9a0);  // concrete 原生无自发光色，置暖光
    m.needsUpdate = true;
  }
  // Blender 烘焙的 UV 以 3m 为单位 → 贴图 1 单位 = 24m（8 窗）：整体 /8；
  // 逐楼加整数块偏移（保持窗对齐）去相关化夜间图案
  for (const mesh of buildingMeshes) {
    const uv = mesh.geometry.attributes.uv;
    if (!uv) continue;
    const h01 = strHash01(mesh.name);
    const ox = Math.floor(h01 * 8), oy = Math.floor(strHash01(mesh.name + '#') * 8);
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / 8 + ox, uv.getY(i) / 8 + oy);
    uv.needsUpdate = true;
  }
  window.__facadeApplied = true;
  return { texDay, texNight };
}
