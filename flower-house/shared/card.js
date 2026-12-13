import { FLOWERS, neighbors } from "../data/flowers.js";

function esc(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function poemLines(poem) {
  return poem.lines.map((line) => `<span>${esc(line)}</span>`).join("");
}

function renderCompact(entry) {
  const first = entry.poem.lines[0] || "";
  const second = entry.poem.lines[1] || "";
  return `
    <div class="compact-lead">${esc(entry.language.zh.join(" · "))}</div>
    <div class="compact-poem">
      ${esc(first)}<br />${esc(second)}
      <div class="poem-source">—— ${esc(entry.poem.author)}${entry.poem.kind === "classical" ? `《${esc(entry.poem.title)}》` : " · 原创拟作"}</div>
    </div>
    <div class="compact-actions">
      <a class="enter-btn" href="flower.html?id=${encodeURIComponent(entry.id)}">进入花谱 · 看花的故事 →</a>
    </div>
    <div class="card-foot">${esc(entry.cardNote)}</div>
  `;
}

function renderFull(entry) {
  return `
    <nav class="card-tabs" aria-label="花的档案">
      <button class="tab is-active" data-tab="intro">识</button>
      <button class="tab" data-tab="language">语</button>
      <button class="tab" data-tab="story">事</button>
      <button class="tab" data-tab="poem">诗</button>
      <button class="tab" data-tab="music">音</button>
    </nav>
    <div class="card-body">
      <section class="panel is-active" data-panel="intro">
        <div class="intro-block">
          <span class="field-label">花的样子</span>
          <p>${esc(entry.intro.summary)}</p>
        </div>
        <div class="intro-block">
          <span class="field-label">形态</span>
          <p>${esc(entry.intro.morphology)}</p>
        </div>
        <div class="intro-block">
          <span class="field-label">养它</span>
          <p>${esc(entry.intro.care)}</p>
        </div>
      </section>

      <section class="panel" data-panel="language">
        <div class="lang-tags">
          ${entry.language.zh.map((w) => `<span class="word">${esc(w)}</span>`).join("")}
        </div>
        <div class="lang-en">${esc(entry.language.en.join(" / "))}</div>
        <p class="language-note">${esc(entry.language.note)}</p>
      </section>

      <section class="panel" data-panel="story">
        <h3 class="story-title">${esc(entry.story.title)}</h3>
        <p class="story-body">${esc(entry.story.body)}</p>
        <div class="story-source">来源：${esc(entry.story.source)}</div>
      </section>

      <section class="panel" data-panel="poem">
        <div class="poem-wrap">
          <div class="poem-lines">${poemLines(entry.poem)}</div>
          <div class="poem-side">
            <span class="poem-author">${esc(entry.poem.dynasty)} · ${esc(entry.poem.author)}</span>
            ${entry.poem.kind === "original" ? `<span class="verse-badge">原创拟作</span>` : `<span class="verse-badge">${esc(entry.poem.title)}</span>`}
          </div>
        </div>
        <div class="poem-source">出处：${esc(entry.poem.source)}</div>
      </section>

      <section class="panel" data-panel="music">
        <div class="music-chips">
          <span class="chip">${esc(entry.music.timbre)}</span>
          <span class="chip">${entry.music.tempo} BPM</span>
          <span class="chip">${esc(entry.music.scale)}</span>
          <span class="chip">${Math.round(entry.music.root)} Hz</span>
        </div>
        <div class="play-row">
          <button class="play-btn" data-play>♪ 聆听</button>
          <canvas class="wave" aria-hidden="true"></canvas>
        </div>
        <p class="music-desc">${esc(entry.music.description)}</p>
        <div class="music-note">程序化生成 · Web Audio · 无外部音频</div>
      </section>
    </div>
    <div class="card-foot">${esc(entry.cardNote)}</div>
  `;
}

export function createCard(entry, opts = {}) {
  const mode = opts.mode || "detail";
  const root = document.createElement("article");
  root.className = `flower-card${mode === "house" ? " is-compact" : ""}`;
  root.style.setProperty("--accent", entry.palette.accent);
  root.style.setProperty("--accent-soft", entry.palette.petalDeep);
  root.innerHTML = `
    <div class="card-top">
      <div class="seal">${esc(entry.name)}</div>
      <div class="card-title">
        <h2>${esc(entry.name)}<small>${esc(entry.latin)}</small></h2>
        <p class="card-meta">${esc(entry.family)} · ${esc(entry.season)} · ${esc(entry.bloom)} · ${esc(entry.zoneName)}</p>
      </div>
      ${mode === "house" ? `<button class="card-close" aria-label="关闭">×</button>` : ""}
    </div>
    <div class="card-tags">${entry.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</div>
    ${mode === "house" ? renderCompact(entry) : renderFull(entry)}
  `;

   const cleanup = {
    raf: null,
    audio: opts.audio || null,
    entry,
    mode
  };

  const closeBtn = root.querySelector(".card-close");
  if (closeBtn) {
    closeBtn.addEventListener("click", () => {
      opts.onClose && opts.onClose();
    });
  }

  if (mode === "house") {
    root.querySelector(".enter-btn")?.addEventListener("click", () => {
      opts.onEnter && opts.onEnter(entry);
    });
  }

  if (mode === "detail") {
    const tabs = [...root.querySelectorAll(".tab")];
    const panels = [...root.querySelectorAll(".panel")];
    const activate = (name) => {
      tabs.forEach((t) => t.classList.toggle("is-active", t.dataset.tab === name));
      panels.forEach((p) => p.classList.toggle("is-active", p.dataset.panel === name));
      if (name === "music") drawWave();
    };
    tabs.forEach((tab) => tab.addEventListener("click", () => activate(tab.dataset.tab)));
    root.userDataActivate = activate;

    const playBtn = root.querySelector("[data-play]");
    const canvas = root.querySelector(".wave");
    let playing = false;

    const drawWave = () => {
      if (!canvas || !opts.audio) return;
      const ctx = canvas.getContext("2d");
      const analyser = opts.audio.analyser;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(40, canvas.clientWidth);
      const h = Math.max(20, canvas.clientHeight);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const data = analyser ? new Uint8Array(analyser.frequencyBinCount) : null;

      const draw = () => {
        ctx.clearRect(0, 0, w, h);
        const accent = entry.palette.accent;
        ctx.strokeStyle = accent;
        ctx.fillStyle = accent;
        ctx.globalAlpha = 0.9;
        if (data && analyser) {
          analyser.getByteFrequencyData(data);
          const bars = 34;
          const gap = 2;
          const bw = (w - gap * (bars - 1)) / bars;
          for (let i = 0; i < bars; i += 1) {
            const v = data[Math.floor((i / bars) * data.length)] / 255;
            const bh = Math.max(2, v * h * 0.9);
            ctx.globalAlpha = 0.35 + v * 0.55;
            ctx.fillRect(i * (bw + gap), (h - bh) / 2, bw, bh);
          }
        } else {
          ctx.globalAlpha = 0.3;
          ctx.beginPath();
          ctx.moveTo(0, h / 2);
          for (let x = 0; x <= w; x += 8) {
            ctx.lineTo(x, h / 2 + Math.sin(x * 0.05 + performance.now() * 0.002) * 4);
          }
          ctx.stroke();
        }
        ctx.globalAlpha = 1;
        if (playing) cleanup.raf = requestAnimationFrame(draw);
      };
      draw();
    };

    const updatePlay = () => {
      playBtn.textContent = playing ? "■ 停止" : "♪ 聆听";
      playBtn.classList.toggle("is-playing", playing);
      if (playing) drawWave();
    };

    playBtn?.addEventListener("click", () => {
      if (!opts.audio) return;
      if (playing) {
        opts.audio.stopFlower();
        playing = false;
      } else {
        const state = opts.audio.playFlower(entry);
        playing = state !== "closed";
      }
      updatePlay();
      opts.onAudioChange && opts.onAudioChange(opts.audio.getState());
    });

    cleanup.audioControl = {
      stop() {
        playing = false;
        updatePlay();
      },
      isPlaying() {
        return playing;
      }
    };

    cleanup.drawWave = drawWave;
  }

  cleanup.destroy = () => {
    if (cleanup.raf) cancelAnimationFrame(cleanup.raf);
    if (cleanup.audioControl) cleanup.audioControl.stop();
  };

  root.cardControl = cleanup;
  return root;
}

export function mountCard(container, entry, opts = {}) {
  container.innerHTML = "";
  const card = createCard(entry, opts);
  container.appendChild(card);
  return card;
}

export function nextFlower(entry) {
  return neighbors(entry.id).next;
}

export function prevFlower(entry) {
  return neighbors(entry.id).prev;
}

export { FLOWERS };
