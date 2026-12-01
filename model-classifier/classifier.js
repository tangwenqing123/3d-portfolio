// classifier.js — 纯浏览器推理：PointNet-lite 前向（与 scripts/train_pointnet.py 导出 1:1 镜像）
// + OBJ/STL/PLY/OFF 解析 + 表面积加权点采样（与 scripts/pointlib.py 同一规则）。
// 无任何网络请求依赖（权重/清单均为本地文件），上传文件全程本地解析。
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { PLYLoader } from 'three/addons/loaders/PLYLoader.js';

// ---------------------------------------------------------------- 前向（PointNet-lite）

let AI = null;           // { layers, classes, inputPoints, eps, weights }
let bufCache = null;     // 各层输出缓冲

export async function loadAI() {
  const meta = await (await fetch('assets/ai/model.json')).json();
  const bin = new Float32Array(await (await fetch('assets/ai/' + meta.weightsFile)).arrayBuffer());
  for (const l of meta.layers) {
    if (l.W) l._W = bin.subarray(l.W.off, l.W.off + l.W.len);
    if (l.b) l._b = bin.subarray(l.b.off, l.b.off + l.b.len);
    if (l.bn) for (const k of ['gamma', 'beta', 'mean', 'var']) {
      l.bn['_s' + k] = bin.subarray(l.bn[k].off, l.bn[k].off + l.bn[k].len);
    }
    if (l.bn && l.act === 'relu') {   // BN 折叠为 scale/shift（推理专用）
      const n = l.bn._svar.length, scale = new Float32Array(n), shift = new Float32Array(n);
      for (let j = 0; j < n; j++) {
        scale[j] = l.bn._sgamma[j] / Math.sqrt(l.bn._svar[j] + meta.bnEps);
        shift[j] = l.bn._sbeta[j] - l.bn._smean[j] * scale[j];
      }
      l._scale = scale; l._shift = shift;
    }
  }
  AI = meta;
  return meta;
}

function matmul(x, rows, cin, W, b, out, cout) {
  for (let i = 0; i < rows; i++) {
    const xi = i * cin, oi = i * cout;
    for (let j = 0; j < cout; j++) out[oi + j] = b[j];
    for (let k = 0; k < cin; k++) {
      const xv = x[xi + k];
      if (xv === 0) continue;
      const wk = k * cout;
      for (let j = 0; j < cout; j++) out[oi + j] += xv * W[wk + j];
    }
  }
}

function bnRelu(x, rows, l) {
  const c = l._scale.length;
  for (let i = 0; i < rows; i++) {
    const oi = i * c;
    for (let j = 0; j < c; j++) {
      const v = x[oi + j] * l._scale[j] + l._shift[j];
      x[oi + j] = v > 0 ? v : 0;
    }
  }
}

/** points: Float32Array(N*3)，N 必须等于 model.json 的 inputPoints。返回 {probs, ms} */
export function predict(points) {
  if (!AI) throw new Error('AI 权重未加载');
  const t0 = performance.now();
  const N = AI.inputPoints;
  const layers = AI.layers;

  // conv1..3（共享 MLP，逐点）+ maxpool
  let x = points;
  let rows = N;
  for (let li = 0; li < 3; li++) {
    const l = layers[li];
    const out = new Float32Array(rows * l.out);
    matmul(x, rows, l.in, l._W, l._b, out, l.out);
    if (!l._scale) {                  // BN 未折叠（fc 前不折叠场景兜底）
      for (let i = 0; i < rows; i++) for (let j = 0; j < l.out; j++) {
        const s = l.bn._sgamma[j] / Math.sqrt(l.bn._svar[j] + AI.bnEps);
        const v = out[i * l.out + j] * s + (l.bn._sbeta[j] - l.bn._smean[j] * s);
        out[i * l.out + j] = v > 0 ? v : 0;
      }
    } else bnRelu(out, rows, l);
    x = out;
  }
  // maxpool over N 点
  const C = layers[2].out;
  const g = new Float32Array(C);
  for (let i = 0; i < N; i++) {
    const oi = i * C;
    for (let j = 0; j < C; j++) if (x[oi + j] > g[j]) g[j] = x[oi + j];
  }
  // fc1 + BN + ReLU (+ dropout 仅训练期)
  const f1 = layers[4];
  const h = new Float32Array(f1.out);
  matmul(g, 1, f1.in, f1._W, f1._b, h, f1.out);
  { const l = f1, c = l._scale.length;
    for (let j = 0; j < c; j++) {
      const v = h[j] * l._scale[j] + l._shift[j];
      h[j] = v > 0 ? v : 0;
    } }
  // fc2 → softmax
  const f2 = layers[5];
  const logits = new Float32Array(f2.out);
  matmul(h, 1, f2.in, f2._W, f2._b, logits, f2.out);
  let mx = -Infinity;
  for (let j = 0; j < 40; j++) if (logits[j] > mx) mx = logits[j];
  let sum = 0;
  const probs = new Float32Array(40);
  for (let j = 0; j < 40; j++) { probs[j] = Math.exp(logits[j] - mx); sum += probs[j]; }
  for (let j = 0; j < 40; j++) probs[j] /= sum;
  return { probs, ms: performance.now() - t0 };
}

// ---------------------------------------------------------------- 几何 → 点云

/** 表面积加权采样 n 点（与 pointlib.sample_points 同规则；非索引三角形汤输入）。 */
export function samplePoints(soup, n) {
  const m = soup.length / 9;
  const areas = new Float32Array(m);
  let total = 0;
  for (let t = 0; t < m; t++) {
    const o = t * 9;
    const ax = soup[o + 3] - soup[o], ay = soup[o + 4] - soup[o + 1], az = soup[o + 5] - soup[o + 2];
    const bx = soup[o + 6] - soup[o], by = soup[o + 7] - soup[o + 1], bz = soup[o + 8] - soup[o + 2];
    const cx = ay * bz - az * by, cy = az * bx - ax * bz, cz = ax * by - ay * bx;
    const a = 0.5 * Math.sqrt(cx * cx + cy * cy + cz * cz);
    areas[t] = a; total += a;
  }
  if (!(total > 0)) { for (let t = 0; t < m; t++) areas[t] = 1; total = m; }
  const cdf = new Float32Array(m);
  let acc = 0;
  for (let t = 0; t < m; t++) { acc += areas[t] / total; cdf[t] = acc; }
  cdf[m - 1] = 1.000001;
  const out = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const r = Math.random();
    let lo = 0, hi = m - 1;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (cdf[mid] < r) lo = mid + 1; else hi = mid; }
    const o = lo * 9;
    let u = Math.random(), v = Math.random();
    if (u + v > 1) { u = 1 - u; v = 1 - v; }
    const w = 1 - u - v;
    out[i * 3] = w * soup[o] + u * soup[o + 3] + v * soup[o + 6];
    out[i * 3 + 1] = w * soup[o + 1] + u * soup[o + 4] + v * soup[o + 7];
    out[i * 3 + 2] = w * soup[o + 2] + u * soup[o + 5] + v * soup[o + 8];
  }
  return normalizePoints(out);
}

/** 质心归零 + 最大半径归一（与 pointlib.normalize_points 同规则）。 */
export function normalizePoints(pts) {
  let cx = 0, cy = 0, cz = 0;
  const n = pts.length / 3;
  for (let i = 0; i < n; i++) { cx += pts[i * 3]; cy += pts[i * 3 + 1]; cz += pts[i * 3 + 2]; }
  cx /= n; cy /= n; cz /= n;
  let rmax = 0;
  for (let i = 0; i < n; i++) {
    const dx = pts[i * 3] - cx, dy = pts[i * 3 + 1] - cy, dz = pts[i * 3 + 2] - cz;
    const r = Math.sqrt(dx * dx + dy * dy + dz * dz);
    if (r > rmax) rmax = r;
    pts[i * 3] -= cx; pts[i * 3 + 1] -= cy; pts[i * 3 + 2] -= cz;
  }
  if (rmax > 0) for (let i = 0; i < pts.length; i++) pts[i] /= rmax;
  return pts;
}

// ---------------------------------------------------------------- 文件解析（全部本地）

function parseOFF(text) {
  const toks = text.split(/\s+/);
  let nv, nf, after;
  if (toks[0] === 'OFF') { nv = +toks[1]; nf = +toks[2]; after = 3; }
  else if (/^OFF\d+$/.test(toks[0]) && toks.length > 1) {   // ModelNet 变体: OFF<nv> nf ne
    nv = +toks[0].slice(3); nf = +toks[1]; after = 2;
  } else throw new Error('非 OFF 格式');
  // 计数后可能还有边数字段：两种基准都试，按面数自校验
  const bases = (/^\d+$/.test(toks[after] || '')) ? [after + 1, after] : [after];
  let soup = null;
  for (const base of bases) {
    try {
      const s = parseOFFBase(toks, nv, nf, base);
      if (s) { soup = s; break; }
    } catch (e) { /* 换基准重试 */ }
  }
  if (!soup) throw new Error('OFF 解析失败');
  return soup;
}

function parseOFFBase(toks, nv, nf, base) {
  const v = new Float32Array(nv * 3);
  for (let i = 0; i < nv * 3; i++) {
    const val = +toks[base + i];
    if (!isFinite(val)) return null;
    v[i] = val;
  }
  let p = base + nv * 3;
  const soup = [];
  for (let f = 0; f < nf; f++) {
    const k = +toks[p++];
    if (!(k >= 3)) return null;
    const idx = [];
    for (let j = 0; j < k; j++) {
      const vi = +toks[p++];
      if (!(vi >= 0 && vi < nv)) return null;
      idx.push(vi);
    }
    for (let j = 1; j < k - 1; j++) {
      for (const vi of [idx[0], idx[j], idx[j + 1]]) soup.push(v[vi * 3], v[vi * 3 + 1], v[vi * 3 + 2]);
    }
  }
  return new Float32Array(soup);
}

function geomToSoup(geom) {
  if (geom.index) geom = geom.toNonIndexed();
  const arr = geom.getAttribute('position').array;
  const soup = new Float32Array(arr.length);
  soup.set(arr);
  return soup;
}

/** 按扩展名解析上传文件 → { soup: Float32Array 三角形汤, size: [x,y,z] 包围盒 } */
export async function parseUploadedFile(file) {
  const ext = file.name.split('.').pop().toLowerCase();
  let soup;
  if (ext === 'off') {
    soup = parseOFF(await file.text());
  } else if (ext === 'stl') {
    soup = geomToSoup(new STLLoader().parse(await file.arrayBuffer()));
  } else if (ext === 'ply') {
    soup = geomToSoup(new PLYLoader().parse(await file.arrayBuffer()));
  } else if (ext === 'obj') {
    const group = new OBJLoader().parse(await file.text());
    const soups = [];
    group.traverse(o => {
      if (o.isMesh && o.geometry && o.geometry.getAttribute('position')) {
        let g = o.geometry;
        if (g.index) g = g.toNonIndexed();
        soups.push(g.getAttribute('position').array);
      }
    });
    if (!soups.length) throw new Error('OBJ 内没有网格');
    let len = 0;
    for (const s of soups) len += s.length;
    soup = new Float32Array(len);
    let o = 0;
    for (const s of soups) { soup.set(s, o); o += s.length; }
  } else {
    throw new Error('暂只支持 OBJ / STL / PLY / OFF');
  }
  if (soup.length < 9 * 4) throw new Error('三角形太少，无法采样');
  return soup;
}
