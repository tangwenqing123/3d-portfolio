// resource-hub 前台逻辑：数据驱动渲染 + 全局搜索 + 教程弹窗（迷你 md 渲染）+ three.js hero
// 全部离线：数据来自 ./data.json（build_dataset.py 产出），库来自 ./libs/three/ 本地副本。
import * as THREE from 'three';

/* ---------------- 内联 SVG 图标（替代 FontAwesome，离线可用） ---------------- */
const I = {
  cube: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/></svg>',
  book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
  magic: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 4V2m0 14v-2m8-5h2M1 9h2m14.5-4.5L19 3m-4 12 1.5 1.5M4.2 4.2l1.4 1.4"/><circle cx="11" cy="11" r="6"/></svg>',
  tool: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>',
  route: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/></svg>',
  grad: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/></svg>',
  users: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
  external: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>',
  code: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
  chev: '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
};

const CATEGORY_ICONS = { 'official-docs': 'book', 'skills-packs': 'magic', 'tools': 'tool', 'learning': 'grad', 'community': 'users', 'workflow-refs': 'route' };
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const kb = (n) => n >= 1024 ? (n / 1024).toFixed(1) + ' KB' : n + ' B';

function showError(msg) {
  const el = document.getElementById('error-banner');
  el.textContent = msg;
  el.classList.add('show');
}

/* ---------------- 迷你 Markdown 渲染器（标题/列表/表格/代码/引用/加粗/行内码） ---------------- */
function renderMarkdown(src) {
  const lines = src.replace(/\r\n/g, '\n').split('\n');
  let html = '', i = 0;
  const inline = (t) => esc(t)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (m, txt, url) =>
      /^https?:/.test(url) ? `<a href="${esc(url)}" target="_blank" rel="noopener">${txt}</a>` : m);

  while (i < lines.length) {
    const line = lines[i];
    if (/^```/.test(line)) {                        // 围栏代码
      const buf = [];
      i++;
      while (i < lines.length && !/^```/.test(lines[i])) { buf.push(lines[i]); i++; }
      i++; // 跳过结束 ```
      html += `<pre><code>${esc(buf.join('\n'))}</code></pre>`;
      continue;
    }
    const h = /^(#{1,3})\s+(.*)$/.exec(line);       // 标题
    if (h) { html += `<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`; i++; continue; }
    if (/^>\s?/.test(line)) {                       // 引用块
      const buf = [];
      while (i < lines.length && /^>\s?/.test(lines[i])) { buf.push(lines[i].replace(/^>\s?/, '')); i++; }
      html += `<blockquote>${buf.map(inline).join('<br>')}</blockquote>`;
      continue;
    }
    if (/^\|.*\|/.test(line)) {                     // 表格
      const rows = [];
      while (i < lines.length && /^\|.*\|/.test(lines[i])) {
        const cells = lines[i].split('|').slice(1, -1).map((c) => c.trim());
        if (!cells.every((c) => /^:?-{2,}:?$/.test(c))) rows.push(cells);  // 跳过分隔行
        i++;
      }
      if (rows.length) {
        const [head, ...body] = rows;
        html += '<table><thead><tr>' + head.map((c) => `<th>${inline(c)}</th>`).join('') + '</tr></thead><tbody>'
          + body.map((r) => '<tr>' + r.map((c) => `<td>${inline(c)}</td>`).join('') + '</tr>').join('')
          + '</tbody></table>';
      }
      continue;
    }
    if (/^(\s*)[-*]\s+/.test(line) || /^\s*\d+\.\s+/.test(line)) {  // 列表
      const ordered = /^\s*\d+\./.test(line);
      const buf = [];
      while (i < lines.length && (/^\s*[-*]\s+/.test(lines[i]) || /^\s*\d+\.\s+/.test(lines[i]))) {
        buf.push(lines[i].replace(/^\s*(?:[-*]|\d+\.)\s+/, '')); i++;
      }
      html += `<${ordered ? 'ol' : 'ul'}>` + buf.map((t) => `<li>${inline(t)}</li>`).join('') + `</${ordered ? 'ol' : 'ul'}>`;
      continue;
    }
    if (line.trim() === '') { i++; continue; }
    // 普通段落（合并后续非空行）
    const buf = [line];
    i++;
    while (i < lines.length && lines[i].trim() !== '' && !/^(#{1,3}\s|```|>|\||\s*[-*]\s|\s*\d+\.)/.test(lines[i])) {
      buf.push(lines[i]); i++;
    }
    html += `<p>${inline(buf.join(' '))}</p>`;
  }
  return html;
}

/* ---------------- 渲染：官方文档 / 工具 / 学习 / 社区（resources 驱动） ---------------- */
function resourceCard(item) {
  return `<article class="card" data-search="${esc([item.name, item.desc, ...(item.tags || [])].join(' ').toLowerCase())}">
    <div class="card-header">${I[CATEGORY_ICONS[item._cat] || 'book']}<span>${esc(item.name)}</span></div>
    <div class="card-body">
      <div style="margin-bottom:.6rem">${item.badge ? `<span class="badge">${esc(item.badge)}</span>` : ''}</div>
      <p class="card-text">${esc(item.desc)}</p>
      <div class="card-footer">
        <a class="doc-link" href="${esc(item.url)}" target="_blank" rel="noopener">${I.external} 打开链接</a>
        <code class="inline" style="font-size:.72rem">${esc(new URL(item.url).hostname)}</code>
      </div>
    </div>
  </article>`;
}

function renderResourceSection(cat) {
  const host = document.querySelector(`#${cat.id} .grid, #${cat.id} .refs-wrap`);
  if (!host) return;
  host.innerHTML = cat.id === 'workflow-refs' ? cat.items.map((it) => `
    <tr data-search="${esc([it.name, it.desc, ...(it.tags || [])].join(' ').toLowerCase())}">
      <td>${it.badge ? `<span class="badge">${esc(it.badge)}</span>` : ''}</td>
      <td><span class="ref-name">${esc(it.name)}</span>${esc(it.desc)}</td>
      <td><a href="${esc(it.url)}" target="_blank" rel="noopener">打开 →</a></td>
    </tr>`).join('')
    : cat.items.map((it) => resourceCard({ ...it, _cat: cat.id })).join('');
}

/* ---------------- 渲染：技能包 ---------------- */
function packCard(pack) {
  const fetchBadge = pack.fetch?.status === 'ok'
    ? `<span class="fetch-ok">${I.check} 语料已抓取 ${pack.fetch.bytes ? kb(pack.fetch.bytes) : ''}</span>`
    : '<span class="badge gray">本地编写</span>';
  const authored = (pack.authored_skills || []).map((a) => `
    <li><strong>${esc(a.name)}</strong> — ${esc(a.desc)}</li>`).join('');
  const catalog = (pack.catalog || []).map((c) => `
    <div class="catalog-row" data-search="${esc((c.name + ' ' + c.desc).toLowerCase())}">
      <code>${esc(c.name)}</code><span class="cat-desc">${esc(c.desc)}</span><span class="cat-size">${kb(c.bytes)}</span>
    </div>`).join('');
  const codeBlock = pack.code_example ? `
    <div class="code-block"><span class="code-title">// ${esc(pack.code_example.title)}</span><pre><code>${esc(pack.code_example.code)}</code></pre></div>`
    : pack.cli_example ? `
    <div class="code-block"><span class="code-title"># 命令行使用示例</span><pre><code>${esc(pack.cli_example)}</code></pre></div>` : '';
  const repoLink = pack.url ? `
    <a class="doc-link" href="${esc(pack.url)}" target="_blank" rel="noopener">${I.external} ${esc(pack.repo || '访问来源')}</a>` : '';

  return `<article class="card" data-search="${esc([pack.name, pack.subtitle, (pack.authored_skills || []).map((a) => a.name + ' ' + a.desc)].flat().join(' ').toLowerCase())}">
    <div class="card-header">${I.magic}<span>${esc(pack.name)}</span></div>
    <div class="card-body">
      <p class="card-text" style="margin-bottom:.8rem">${esc(pack.subtitle)}${pack.page_claim ? `（页面标注 ${esc(pack.page_claim)}）` : ''}</p>
      <div style="margin-bottom:.9rem">
        <span class="tag ${pack.tag_class === 'blender' ? 'tag-blender' : 'tag-three'}">${esc(pack.tag)}</span>
        ${fetchBadge}
      </div>
      <ul class="skill-list">${authored}</ul>
      ${pack.catalog?.length ? `
      <button class="catalog-toggle" data-pack="${esc(pack.id)}">${I.code} 真实技能目录 ${pack.catalog.length} 个 ${I.chev}</button>
      <div class="catalog" id="catalog-${esc(pack.id)}">${catalog}</div>` : ''}
      ${pack.note ? `<p style="font-size:.8rem;color:#94a3b8;margin-bottom:.6rem">※ ${esc(pack.note)}</p>` : ''}
      ${codeBlock}
      <div class="card-footer">${repoLink}
        ${pack.repo ? `<span style="font-size:.78rem;color:#94a3b8;font-family:var(--mono)">${esc(pack.repo)}</span>` : ''}
      </div>
    </div>
  </article>`;
}

/* ---------------- 渲染：工作流 ---------------- */
function stepCard(step) {
  return `<div class="step" data-search="${esc([step.title, step.goal, ...step.points.map((p) => p.term + ' ' + p.desc)].join(' ').toLowerCase())}">
    <div class="step-number">${step.number}</div>
    <div class="step-content">
      <h3 class="step-title">${esc(step.title)}</h3>
      <p class="step-goal">${esc(step.goal)}</p>
      <ul class="step-points">${step.points.map((p) => `<li><strong>${esc(p.term)}</strong> — ${esc(p.desc)}</li>`).join('')}</ul>
      ${step.code ? `<div class="code-block"><span class="code-title">// ${esc(step.code.title)}</span><pre><code>${esc(step.code.code)}</code></pre></div>` : ''}
      <div class="step-resources">${step.resources.map((r) => `
        <a class="resource-tag" href="${esc(r.url)}" target="_blank" rel="noopener">${I.book} ${esc(r.name)}</a>`).join('')}
      </div>
      ${step.tutorial ? `<button class="tutorial-btn" data-tutorial="${esc(step.tutorial)}" data-title="${esc(step.title)}">${I.book} 阅读中文实战教程</button>` : ''}
    </div>
  </div>`;
}

/* ---------------- 搜索 ---------------- */
function applySearch(query) {
  const q = query.trim().toLowerCase();
  let total = 0;
  document.querySelectorAll('[data-search]').forEach((el) => {
    const hay = el.getAttribute('data-search');
    const hit = !q || hay.includes(q);
    el.classList.toggle('dim', !hit);
    if (hit && q) total++;
  });
  // 区块计数
  document.querySelectorAll('section[id]').forEach((sec) => {
    const cards = sec.querySelectorAll('[data-search]');
    const hits = [...cards].filter((c) => !c.classList.contains('dim')).length;
    let info = sec.querySelector('.match-info');
    if (q) info.textContent = `命中 ${hits}/${cards.length}`;
    else info.textContent = '';
  });
  document.getElementById('no-result').classList.toggle('show', q && total === 0);
}

/* ---------------- 教程弹窗 ---------------- */
function setupModal() {
  const backdrop = document.getElementById('modal-backdrop');
  const body = document.getElementById('modal-body');
  const title = document.getElementById('modal-title');
  const close = () => { backdrop.classList.remove('open'); body.innerHTML = ''; history.replaceState(null, '', location.pathname + location.hash.replace(/#tutorial-.+/, '')); };
  document.querySelector('.modal-close').addEventListener('click', close);
  backdrop.addEventListener('click', (e) => { if (e.target === backdrop) close(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') close(); });

  document.body.addEventListener('click', async (e) => {
    const btn = e.target.closest('.tutorial-btn');
    if (!btn) return;
    const url = btn.getAttribute('data-tutorial');
    title.textContent = btn.getAttribute('data-title') + ' · 实战教程';
    body.innerHTML = '<p style="color:#64748b">加载中…</p>';
    backdrop.classList.add('open');
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      body.innerHTML = `<div class="md">${renderMarkdown(await res.text())}</div>`;
    } catch (err) {
      body.innerHTML = `<p style="color:#b91c1c">教程加载失败：${esc(String(err))}。请确认通过本地服务器访问（python -m http.server）。</p>`;
    }
  });
}

/* ---------------- three.js Hero（本地库，尊重系统减弱动效设置） ---------------- */
function setupHero() {
  const canvas = document.getElementById('hero-canvas');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  } catch { canvas.style.display = 'none'; return; }
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100);
  camera.position.set(0, 0, 7);

  const knot = new THREE.Mesh(
    new THREE.TorusKnotGeometry(2.1, 0.55, 180, 24),
    new THREE.MeshBasicMaterial({ color: 0xbfdbfe, wireframe: true, transparent: true, opacity: 0.5 })
  );
  scene.add(knot);
  const dots = new THREE.Points(
    new THREE.IcosahedronGeometry(3.6, 1),
    new THREE.PointsMaterial({ color: 0x93c5fd, size: 0.05, transparent: true, opacity: 0.8 })
  );
  scene.add(dots);

  function resize() {
    const { clientWidth: w, clientHeight: h } = canvas.parentElement;
    renderer.setSize(w, h, false);
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  addEventListener('resize', resize);

  if (reduced) { renderer.render(scene, camera); return; }

  (function loop(t) {
    requestAnimationFrame(loop);
    knot.rotation.y = t * 0.00012;
    knot.rotation.x = Math.sin(t * 0.0001) * 0.25;
    dots.rotation.y = -t * 0.00008;
    renderer.render(scene, camera);
  })(0);
}

/* ---------------- 主流程 ---------------- */
async function main() {
  document.getElementById('logo-icon').insertAdjacentHTML('afterbegin', I.cube);
  document.getElementById('search-icon').insertAdjacentHTML('afterbegin', I.search);
  setupHero();
  setupModal();
  let data;
  try {
    const res = await fetch('./data.json');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    data = await res.json();
  } catch (err) {
    showError('数据加载失败（' + esc(String(err)) + '）。请用本地服务器打开：python -m http.server 8792，然后访问 http://localhost:8792/');
    return;
  }

  // hero 统计
  const st = data.stats || {};
  document.getElementById('hero-stats').innerHTML = [
    `<strong>${st.resources?.items ?? '—'}</strong>条资源`,
    `<strong>${st.skill_packs ?? '—'}</strong>个技能包 / <strong>${st.skills_real ?? '—'}</strong>个技能`,
    `<strong>${st.workflow_steps ?? '—'}</strong>步工作流`,
    `外部语料 <strong>${kb(st.external?.bytes_total ?? 0)}</strong>`,
  ].map((s) => `<span class="stat-chip">${s}</span>`).join('');
  document.getElementById('footer-stats').textContent =
    `数据集 ${st.resources?.items ?? '—'} 条 · 技能 ${st.skills_real ?? '—'} 个 · 语料 ${kb(st.external?.bytes_total ?? 0)} · 构建于 ${esc(st.generated_at || '—')}`;

  // resources 各分区（官方文档 / 工具 / 学习 / 社区 / 参考）
  const cats = data.resources.categories || [];
  // 分类 id 与页面 section id 对齐：官方文档、工具、学习、社区、参考
  cats.filter((c) => c.id !== 'skills-packs').forEach(renderResourceSection);
  // 技能包分区
  document.getElementById('skills-grid').innerHTML = (data.skills.packs || []).map(packCard).join('');

  // 工作流
  document.getElementById('workflow-steps').innerHTML = (data.workflow.steps || []).map(stepCard).join('');

  // 目录折叠 + 搜索绑定
  document.body.addEventListener('click', (e) => {
    const t = e.target.closest('.catalog-toggle');
    if (!t) return;
    t.classList.toggle('open');
    document.getElementById('catalog-' + t.getAttribute('data-pack')).classList.toggle('open');
  });
  document.getElementById('search-input').addEventListener('input', (e) => applySearch(e.target.value));

  // 导航高亮
  const links = [...document.querySelectorAll('.nav-link')];
  addEventListener('scroll', () => {
    let current = '';
    document.querySelectorAll('section[id]').forEach((sec) => {
      if (scrollY >= sec.offsetTop - 140) current = sec.id;
    });
    links.forEach((l) => l.classList.toggle('active', l.getAttribute('href') === '#' + current));
  }, { passive: true });
}

main();
