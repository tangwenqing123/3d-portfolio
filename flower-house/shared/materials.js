import * as THREE from "three";
import { makeCanvasTexture } from "./scene-kit.js";

const cache = new Map();

function memo(key, build) {
  if (!cache.has(key)) cache.set(key, build());
  return cache.get(key);
}

/* ------------------------------------------------------------------ */
/* Procedural textures                                                 */
/* ------------------------------------------------------------------ */

export function woodTexture(base = "#b98a5c", dark = "#7d5736") {
  return memo(`wood:${base}:${dark}`, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      const grad = ctx.createLinearGradient(0, 0, w, 0);
      grad.addColorStop(0.0, "rgba(255,255,255,0.10)");
      grad.addColorStop(0.4, "rgba(0,0,0,0.00)");
      grad.addColorStop(1.0, "rgba(60,35,18,0.16)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);

      for (let i = 0; i < 46; i += 1) {
        const y = (i / 46) * h + Math.sin(i * 2.7) * 6;
        ctx.beginPath();
        ctx.moveTo(0, y);
        for (let x = 0; x <= w; x += 32) {
          ctx.lineTo(x, y + Math.sin(x * 0.035 + i * 1.9) * (2 + (i % 4)));
        }
        ctx.strokeStyle = i % 7 === 0 ? dark : "rgba(88, 58, 34, 0.35)";
        ctx.lineWidth = i % 7 === 0 ? 2 : 1;
        ctx.globalAlpha = i % 7 === 0 ? 0.45 : 0.26;
        ctx.stroke();
      }
      ctx.globalAlpha = 1;

      // small knots
      for (let i = 0; i < 5; i += 1) {
        const x = (0.2 + ((i * 0.17) % 0.65)) * w;
        const y = (0.2 + ((i * 0.23) % 0.6)) * h;
        for (let r = 2; r < 9; r += 2) {
          ctx.beginPath();
          ctx.ellipse(x, y, r * 2.4, r, 0.2, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(72, 45, 26, 0.28)";
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }
    }, { repeat: [2, 2], anisotropy: 4 })
  );
}

export function stoneTexture(base = "#cfc5b4", dark = "#948a78") {
  return memo(`stone:${base}:${dark}`, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 9000; i += 1) {
        const x = Math.random() * w;
        const y = Math.random() * h;
        const a = Math.random() * 0.12;
        ctx.fillStyle = Math.random() < 0.5 ? `rgba(255,255,255,${a})` : `rgba(70,62,50,${a})`;
        ctx.fillRect(x, y, 1.2, 1.2);
      }
      for (let i = 0; i < 8; i += 1) {
        ctx.beginPath();
        let x = Math.random() * w;
        let y = Math.random() * h;
        ctx.moveTo(x, y);
        for (let s = 0; s < 7; s += 1) {
          x += (Math.random() - 0.5) * 60;
          y += (Math.random() - 0.5) * 44;
          ctx.lineTo(x, y);
        }
        ctx.strokeStyle = dark;
        ctx.globalAlpha = 0.18;
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
    }, { repeat: [2, 2] })
  );
}

export function mossTexture(base = "#73865b", dark = "#4e6140") {
  return memo(`moss:${base}:${dark}`, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 18000; i += 1) {
        const x = Math.random() * w;
        const y = Math.random() * h;
        const r = Math.random() * 2.4 + 0.5;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fillStyle = Math.random() < 0.66 ? `rgba(${30 + Math.random() * 30}, ${60 + Math.random() * 40}, ${28 + Math.random() * 26}, 0.35)` : "rgba(190, 200, 150, 0.14)";
        ctx.fill();
      }
      for (let i = 0; i < 10; i += 1) {
        ctx.beginPath();
        ctx.ellipse(Math.random() * w, Math.random() * h, 30 + Math.random() * 50, 18 + Math.random() * 30, Math.random() * Math.PI, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(40, 60, 34, 0.12)";
        ctx.fill();
      }
    }, { repeat: [3, 3] })
  );
}

export function soilTexture(base = "#4b392b", dark = "#2d221a") {
  return memo(`soil:${base}:${dark}`, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 14000; i += 1) {
        const x = Math.random() * w;
        const y = Math.random() * h;
        const r = Math.random() * 2.6 + 0.4;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fillStyle = Math.random() < 0.7 ? `rgba(24, 18, 13, ${0.18 + Math.random() * 0.18})` : `rgba(130, 102, 78, ${0.08 + Math.random() * 0.12})`;
        ctx.fill();
      }
    }, { repeat: [2, 2] })
  );
}

export function linenTexture(base = "#eee5d4", dark = "#c9bca5") {
  return memo(`linen:${base}:${dark}`, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      ctx.globalAlpha = 0.22;
      for (let x = 0; x < w; x += 8) {
        ctx.fillStyle = dark;
        ctx.fillRect(x, 0, 1, h);
      }
      for (let y = 0; y < h; y += 8) {
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, y, w, 1);
      }
      ctx.globalAlpha = 1;
      for (let i = 0; i < 2500; i += 1) {
        ctx.fillStyle = `rgba(120, 104, 82, ${Math.random() * 0.05})`;
        ctx.fillRect(Math.random() * w, Math.random() * h, 2, 1);
      }
    }, { repeat: [6, 4] })
  );
}

export function ceramicTexture(base = "#d8c9b5") {
  return memo(`ceramic:${base}`, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 5000; i += 1) {
        ctx.beginPath();
        const x = Math.random() * w;
        const y = Math.random() * h;
        ctx.arc(x, y, Math.random() * 1.4 + 0.2, 0, Math.PI * 2);
        ctx.fillStyle = Math.random() < 0.5 ? "rgba(255,255,255,0.18)" : "rgba(80,70,55,0.10)";
        ctx.fill();
      }
      ctx.globalAlpha = 0.12;
      const g = ctx.createLinearGradient(0, 0, w, h);
      g.addColorStop(0, "#fff8ea");
      g.addColorStop(1, "#6e5d49");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, w, h);
      ctx.globalAlpha = 1;
    }, { repeat: [1, 1] })
  );
}

export function stoneFloorTexture(base = "#c8bfae", line = "#8f8574") {
  return memo(`floor:${base}:${line}`, () =>
    makeCanvasTexture(1024, 512, (ctx, w, h) => {
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      const cols = 8;
      const rows = 4;
      const cw = w / cols;
      const ch = h / rows;
      for (let r = 0; r < rows; r += 1) {
        for (let c = 0; c < cols; c += 1) {
          if ((r + c) % 2 === 0) {
            ctx.fillStyle = "rgba(255,255,255,0.10)";
            ctx.fillRect(c * cw, r * ch, cw, ch);
          }
          ctx.strokeStyle = line;
          ctx.globalAlpha = 0.4;
          ctx.lineWidth = 2;
          ctx.strokeRect(c * cw + 1, r * ch + 1, cw - 2, ch - 2);
        }
      }
      ctx.globalAlpha = 1;
      for (let i = 0; i < 5000; i += 1) {
        ctx.fillStyle = `rgba(70, 64, 52, ${Math.random() * 0.08})`;
        ctx.fillRect(Math.random() * w, Math.random() * h, 1.5, 1.5);
      }
    }, { repeat: [1, 1], anisotropy: 8 })
  );
}

/* ------------------------------------------------------------------ */
/* Materials                                                           */
/* ------------------------------------------------------------------ */

export function woodMaterial(base = "#b98a5c", opts = {}) {
  const key = `mat:wood:${base}:${opts.roughness ?? 0.62}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      map: woodTexture(base, opts.dark || "#7d5736"),
      roughness: opts.roughness ?? 0.62,
      metalness: opts.metalness ?? 0.02,
      color: opts.tint || 0xffffff
    })
  );
}

export function stoneMaterial(base = "#cfc5b4", opts = {}) {
  const key = `mat:stone:${base}:${opts.roughness ?? 0.78}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      map: stoneTexture(base, opts.dark || "#948a78"),
      roughness: opts.roughness ?? 0.78,
      metalness: 0.0,
      color: opts.tint || 0xffffff
    })
  );
}

export function mossMaterial(base = "#73865b", dark = "#4e6140") {
  const key = `mat:moss:${base}:${dark}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      map: mossTexture(base, dark),
      roughness: 0.96,
      metalness: 0.0
    })
  );
}

export function soilMaterial(base = "#4b392b") {
  const key = `mat:soil:${base}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      map: soilTexture(base),
      roughness: 1.0,
      metalness: 0.0
    })
  );
}

export function linenMaterial(base = "#eee5d4") {
  const key = `mat:linen:${base}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      map: linenTexture(base),
      roughness: 0.92,
      metalness: 0.0
    })
  );
}

export function brassMaterial(opts = {}) {
  const key = `mat:brass:${opts.color || 0xb0864f}:${opts.roughness ?? 0.28}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      color: opts.color || 0xb0864f,
      metalness: 0.9,
      roughness: opts.roughness ?? 0.28,
      envMapIntensity: 1.1
    })
  );
}

export function ceramicMaterial(base = "#d8c9b5", opts = {}) {
  const key = `mat:ceramic:${base}:${opts.clearcoat ?? 0.45}`;
  return memo(key, () =>
    new THREE.MeshPhysicalMaterial({
      map: ceramicTexture(base),
      color: 0xffffff,
      roughness: opts.roughness ?? 0.36,
      metalness: 0.0,
      clearcoat: opts.clearcoat ?? 0.45,
      clearcoatRoughness: 0.25,
      envMapIntensity: 0.9
    })
  );
}

export function glassMaterial(opts = {}) {
  const key = `mat:glass:${opts.color || 0xdfeae5}:${opts.opacity ?? 0.16}:${opts.roughness ?? 0.08}`;
  return memo(key, () =>
    new THREE.MeshPhysicalMaterial({
      color: opts.color || 0xdfeae5,
      map: glassSheenTexture(),
      roughness: opts.roughness ?? 0.08,
      metalness: 0.0,
      transparent: true,
      opacity: opts.opacity ?? 0.16,
      side: THREE.DoubleSide,
      depthWrite: false,
      clearcoat: 1,
      clearcoatRoughness: 0.12,
      envMapIntensity: 2.2
    })
  );
}

export function waterMaterial(opts = {}) {
  const key = `mat:water:${opts.color || 0x8fc7bd}:${opts.opacity ?? 0.88}`;
  return memo(key, () =>
    new THREE.MeshPhysicalMaterial({
      color: opts.color || 0x8fc7bd,
      roughness: 0.1,
      metalness: 0.0,
      transparent: true,
      opacity: opts.opacity ?? 0.88,
      transmission: 0.55,
      thickness: 0.12,
      ior: 1.33,
      side: THREE.DoubleSide,
      depthWrite: false,
      envMapIntensity: 1.2
    })
  );
}

export function petalMaterial(color, opts = {}) {
  const key = `mat:petal:${color}:${opts.roughness ?? 0.5}:${opts.sheen ?? 0.45}`;
  return memo(key, () =>
    new THREE.MeshPhysicalMaterial({
      color,
      roughness: opts.roughness ?? 0.5,
      metalness: 0.0,
      sheen: opts.sheen ?? 0.45,
      sheenColor: new THREE.Color(opts.sheenColor || color).offsetHSL(0, -0.08, 0.18),
      sheenRoughness: 0.65,
      clearcoat: 0.12,
      clearcoatRoughness: 0.42,
      side: THREE.DoubleSide,
      envMapIntensity: 0.85
    })
  );
}

export function leafMaterial(color, opts = {}) {
  const key = `mat:leaf:${color}:${opts.roughness ?? 0.55}:${opts.glossy ? 1 : 0}`;
  return memo(key, () =>
    new THREE.MeshPhysicalMaterial({
      color,
      roughness: opts.roughness ?? 0.55,
      metalness: 0.0,
      clearcoat: opts.glossy ? 0.5 : 0.08,
      clearcoatRoughness: 0.35,
      side: THREE.DoubleSide,
      envMapIntensity: 0.8
    })
  );
}

export function stemMaterial(color, opts = {}) {
  const key = `mat:stem:${color}:${opts.roughness ?? 0.68}`;
  return memo(key, () =>
    new THREE.MeshStandardMaterial({
      color,
      roughness: opts.roughness ?? 0.68,
      metalness: 0.0
    })
  );
}

export function paperMaterial(texture) {
  return new THREE.MeshBasicMaterial({ map: texture, transparent: true, side: THREE.DoubleSide });
}

export function clearMaterialCache() {
  cache.clear();
}

/* ------------------------------------------------------------------ */
/* Sculpted flower surfaces: veins, bump and botanical materials      */
/* ------------------------------------------------------------------ */

export function petalVeinTexture() {
  return memo("tex:petal-vein", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      const base = ctx.createLinearGradient(0, h, 0, 0);
      base.addColorStop(0, "#f7efe7");
      base.addColorStop(0.5, "#fdf9f3");
      base.addColorStop(1, "#fffdf8");
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);

      const cx = w / 2;
      for (let k = 0; k < 9; k += 1) {
        const spread = (k - 4) * 46;
        ctx.beginPath();
        ctx.moveTo(cx + spread * 0.08, h);
        ctx.bezierCurveTo(cx + spread * 0.32, h * 0.68, cx + spread * 0.8, h * 0.34, cx + spread, 0);
        ctx.strokeStyle = k === 4 ? "rgba(150, 110, 110, 0.30)" : "rgba(160, 125, 120, 0.16)";
        ctx.lineWidth = k === 4 ? 1.8 : 1.1;
        ctx.stroke();
      }
      // soft edge tint
      const edge = ctx.createLinearGradient(0, 0, w, 0);
      edge.addColorStop(0, "rgba(180, 120, 120, 0.10)");
      edge.addColorStop(0.18, "rgba(255, 255, 255, 0)");
      edge.addColorStop(0.82, "rgba(255, 255, 255, 0)");
      edge.addColorStop(1, "rgba(180, 120, 120, 0.10)");
      ctx.fillStyle = edge;
      ctx.fillRect(0, 0, w, h);
    }, { repeat: [1, 1], anisotropy: 8 })
  );
}

export function petalBumpTexture() {
  return memo("tex:petal-bump", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = "#808080";
      ctx.fillRect(0, 0, w, h);
      const cx = w / 2;
      for (let k = 0; k < 9; k += 1) {
        const spread = (k - 4) * 46;
        ctx.beginPath();
        ctx.moveTo(cx + spread * 0.08, h);
        ctx.bezierCurveTo(cx + spread * 0.32, h * 0.68, cx + spread * 0.8, h * 0.34, cx + spread, 0);
        ctx.strokeStyle = k === 4 ? "#3f3f3f" : "#5f5f5f";
        ctx.lineWidth = k === 4 ? 2.2 : 1.3;
        ctx.stroke();
      }
      for (let i = 0; i < 9000; i += 1) {
        ctx.fillStyle = Math.random() < 0.5 ? "rgba(255,255,255,0.035)" : "rgba(0,0,0,0.045)";
        ctx.fillRect(Math.random() * w, Math.random() * h, 1.2, 1.2);
      }
    }, { repeat: [1, 1] })
  );
}

export function leafVeinTexture() {
  return memo("tex:leaf-vein", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      const base = ctx.createLinearGradient(0, h, 0, 0);
      base.addColorStop(0, "#e9f0df");
      base.addColorStop(0.55, "#f6faef");
      base.addColorStop(1, "#fbfdf7");
      ctx.fillStyle = base;
      ctx.fillRect(0, 0, w, h);
      const cx = w / 2;
      ctx.beginPath();
      ctx.moveTo(cx, h);
      ctx.lineTo(cx, 0);
      ctx.strokeStyle = "rgba(80, 110, 70, 0.14)";
      ctx.lineWidth = 2.2;
      ctx.stroke();
      for (let k = 0; k < 7; k += 1) {
        const y = h * (0.18 + k * 0.11);
        const side = k % 2 === 0 ? 1 : -1;
        ctx.beginPath();
        ctx.moveTo(cx, y);
        ctx.quadraticCurveTo(cx + side * 70, y - 28, cx + side * 150, y - 92);
        ctx.strokeStyle = "rgba(80, 110, 70, 0.08)";
        ctx.lineWidth = 1.2;
        ctx.stroke();
      }
    }, { repeat: [1, 1], anisotropy: 8 })
  );
}

export function leafBumpTexture() {
  return memo("tex:leaf-bump", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = "#808080";
      ctx.fillRect(0, 0, w, h);
      const cx = w / 2;
      ctx.beginPath();
      ctx.moveTo(cx, h);
      ctx.lineTo(cx, 0);
      ctx.strokeStyle = "#454545";
      ctx.lineWidth = 2.6;
      ctx.stroke();
      for (let k = 0; k < 7; k += 1) {
        const y = h * (0.18 + k * 0.11);
        const side = k % 2 === 0 ? 1 : -1;
        ctx.beginPath();
        ctx.moveTo(cx, y);
        ctx.quadraticCurveTo(cx + side * 70, y - 28, cx + side * 150, y - 92);
        ctx.strokeStyle = "#5a5a5a";
        ctx.lineWidth = 1.4;
        ctx.stroke();
      }
      for (let i = 0; i < 7000; i += 1) {
        ctx.fillStyle = Math.random() < 0.5 ? "rgba(255,255,255,0.04)" : "rgba(0,0,0,0.05)";
        ctx.fillRect(Math.random() * w, Math.random() * h, 1.2, 1.2);
      }
    }, { repeat: [1, 1] })
  );
}

export function barkTexture(color = "#6b4a35") {
  return memo("tex:bark:" + color, () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = color;
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 70; i += 1) {
        const x = (i / 70) * w + Math.sin(i * 3.1) * 5;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        for (let y = 0; y <= h; y += 24) {
          ctx.lineTo(x + Math.sin(y * 0.04 + i * 1.8) * (3 + i % 4), y);
        }
        ctx.strokeStyle = i % 6 === 0 ? "rgba(30, 18, 10, 0.5)" : "rgba(30, 18, 10, 0.22)";
        ctx.lineWidth = i % 6 === 0 ? 2.2 : 1.2;
        ctx.stroke();
      }
      for (let i = 0; i < 6; i += 1) {
        ctx.beginPath();
        ctx.ellipse(Math.random() * w, Math.random() * h, 8 + Math.random() * 14, 4 + Math.random() * 6, 0, 0, Math.PI * 2);
        ctx.strokeStyle = "rgba(25, 15, 8, 0.3)";
        ctx.lineWidth = 1;
        ctx.stroke();
      }
    }, { repeat: [2, 2] })
  );
}

export function barkBumpTexture() {
  return memo("tex:bark-bump", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = "#808080";
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 70; i += 1) {
        const x = (i / 70) * w + Math.sin(i * 3.1) * 5;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        for (let y = 0; y <= h; y += 24) {
          ctx.lineTo(x + Math.sin(y * 0.04 + i * 1.8) * (3 + i % 4), y);
        }
        ctx.strokeStyle = i % 6 === 0 ? "#3a3a3a" : "#5c5c5c";
        ctx.lineWidth = i % 6 === 0 ? 2.4 : 1.4;
        ctx.stroke();
      }
    }, { repeat: [2, 2] })
  );
}

export function ceramicBumpTexture() {
  return memo("tex:ceramic-bump", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      ctx.fillStyle = "#808080";
      ctx.fillRect(0, 0, w, h);
      for (let i = 0; i < 9000; i += 1) {
        ctx.fillStyle = Math.random() < 0.5 ? "rgba(255,255,255,0.05)" : "rgba(0,0,0,0.06)";
        ctx.fillRect(Math.random() * w, Math.random() * h, 1.4, 1.4);
      }
    }, { repeat: [2, 2] })
  );
}

export function petalSurfaceMaterial() {
  return memo("mat:petal-surface", () =>
    new THREE.MeshStandardMaterial({
      color: 0xffffff,
      bumpMap: petalBumpTexture(),
      bumpScale: 0.006,
      roughness: 0.72,
      metalness: 0.0,
      side: THREE.DoubleSide,
      envMapIntensity: 0.45
    })
  );
}

export function leafSurfaceMaterial(glossy = false) {
  return memo("mat:leaf-surface:" + (glossy ? "g" : "m"), () =>
    new THREE.MeshPhysicalMaterial({
      color: 0xffffff,
      map: leafVeinTexture(),
      bumpMap: leafBumpTexture(),
      bumpScale: 0.014,
      roughness: glossy ? 0.32 : 0.56,
      metalness: 0.0,
      clearcoat: glossy ? 0.55 : 0.12,
      clearcoatRoughness: 0.3,
      side: THREE.DoubleSide,
      envMapIntensity: 0.85
    })
  );
}

export function barkMaterial(color = "#6b4a35") {
  return memo("mat:bark:" + color, () =>
    new THREE.MeshStandardMaterial({
      map: barkTexture(color),
      bumpMap: barkBumpTexture(),
      bumpScale: 0.02,
      roughness: 0.82,
      metalness: 0.0
    })
  );
}

export function leafSimpleMaterial(glossy = false) {
  return memo("mat:leaf-simple:" + (glossy ? "g" : "m"), () =>
    new THREE.MeshStandardMaterial({
      color: 0xffffff,
      bumpMap: leafBumpTexture(),
      bumpScale: 0.01,
      roughness: glossy ? 0.5 : 0.74,
      metalness: 0.0,
      side: THREE.DoubleSide,
      envMapIntensity: 0.45
    })
  );
}

export function glassSheenTexture() {
  return memo("tex:glass-sheen", () =>
    makeCanvasTexture(512, 512, (ctx, w, h) => {
      const grad = ctx.createLinearGradient(0, 0, w, h);
      grad.addColorStop(0, "#dfe9e5");
      grad.addColorStop(0.45, "#cfe0da");
      grad.addColorStop(1, "#e9f1ed");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, w, h);
      ctx.globalAlpha = 0.22;
      ctx.fillStyle = "#ffffff";
      for (let i = -2; i < 8; i += 1) {
        ctx.beginPath();
        ctx.moveTo(i * 90, 0);
        ctx.lineTo(i * 90 + 130, h);
        ctx.lineTo(i * 90 + 170, h);
        ctx.lineTo(i * 90 + 40, 0);
        ctx.closePath();
        ctx.fill();
      }
      ctx.globalAlpha = 0.12;
      for (let i = 0; i < 900; i += 1) {
        ctx.fillStyle = Math.random() < 0.5 ? "#ffffff" : "#9fb6ae";
        ctx.fillRect(Math.random() * w, Math.random() * h, 1.2, 1.2);
      }
      ctx.globalAlpha = 1;
    }, { repeat: [2, 2] })
  );
}
