import { TAU } from "./scene-kit.js";

function impulseBuffer(ctx, seconds = 1.6, decay = 2.4) {
  const rate = ctx.sampleRate;
  const len = Math.floor(rate * seconds);
  const buffer = ctx.createBuffer(2, len, rate);
  for (let ch = 0; ch < 2; ch += 1) {
    const data = buffer.getChannelData(ch);
    for (let i = 0; i < len; i += 1) {
      const t = i / len;
      data[i] = (Math.random() * 2 - 1) * Math.pow(1 - t, decay);
    }
  }
  return buffer;
}

function noiseBuffer(ctx, seconds = 2.0) {
  const rate = ctx.sampleRate;
  const len = Math.floor(rate * seconds);
  const buffer = ctx.createBuffer(1, len, rate);
  const data = buffer.getChannelData(0);
  let last = 0;
  for (let i = 0; i < len; i += 1) {
    const white = Math.random() * 2 - 1;
    last = 0.96 * last + 0.04 * white;
    data[i] = last * 2.2;
  }
  return buffer;
}

export class FlowerAudio {
  constructor() {
    this.ctx = null;
    this.master = null;
    this.analyser = null;
    this.convolver = null;
    this.wet = null;
    this.motifTimer = null;
    this.chimeTimer = null;
    this.dripTimer = null;
    this.ambientNodes = null;
    this.current = null;
    this.muted = false;
    this.ambientOn = false;
  }

  ensure() {
    if (this.ctx) {
      if (this.ctx.state === "suspended") this.ctx.resume();
      return this.ctx;
    }
    const Ctx = window.AudioContext || window.webkitAudioContext;
    this.ctx = new Ctx();
    this.master = this.ctx.createGain();
    this.master.gain.value = 0.2;
    this.analyser = this.ctx.createAnalyser();
    this.analyser.fftSize = 256;
    this.analyser.smoothingTimeConstant = 0.82;

    this.convolver = this.ctx.createConvolver();
    this.convolver.buffer = impulseBuffer(this.ctx, 1.5, 2.5);
    this.wet = this.ctx.createGain();
    this.wet.gain.value = 0.32;

    this.master.connect(this.analyser);
    this.analyser.connect(this.ctx.destination);
    this.master.connect(this.convolver);
    this.convolver.connect(this.wet);
    this.wet.connect(this.ctx.destination);

    this.ctx.resume();
    return this.ctx;
  }

  setMuted(muted) {
    this.muted = muted;
    if (this.master) this.master.gain.value = muted ? 0 : 0.2;
  }

  playNote(freq, when, timbre, gain = 1, duration = 0.9) {
    if (!this.ctx) return;
    const ctx = this.ctx;
    const out = ctx.createGain();
    out.gain.value = gain;
    out.connect(this.master);

    const stopAt = when + duration;
    const nodes = [];

    const addOsc = (type, mult, detune = 0, level = 1) => {
      const osc = ctx.createOscillator();
      osc.type = type;
      osc.frequency.value = freq * mult;
      osc.detune.value = detune;
      const g = ctx.createGain();
      g.gain.value = level;
      osc.connect(g);
      g.connect(out);
      nodes.push({ osc, g });
      return { osc, g };
    };

    if (timbre === "guqin") {
      const { osc, g } = addOsc("triangle", 1, -4, 1);
      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = Math.min(2400, freq * 3.2);
      filter.Q.value = 0.8;
      g.disconnect();
      g.connect(filter);
      filter.connect(out);
      out.gain.setValueAtTime(0.0001, when);
      out.gain.exponentialRampToValueAtTime(gain, when + 0.012);
      out.gain.exponentialRampToValueAtTime(0.0001, when + duration * 1.1);
      osc.start(when);
      osc.stop(when + duration * 1.15);
      // a breath of a higher harmonic
      const h = addOsc("sine", 2.01, 0, 0.18);
      h.osc.start(when + 0.01);
      h.osc.stop(when + duration);
    } else if (timbre === "flute") {
      const { osc, g } = addOsc("sine", 1, 0, 1);
      out.gain.setValueAtTime(0.0001, when);
      out.gain.exponentialRampToValueAtTime(gain, when + 0.09);
      out.gain.setValueAtTime(gain, when + 0.2);
      out.gain.exponentialRampToValueAtTime(0.0001, when + duration);
      const lfo = ctx.createOscillator();
      lfo.type = "sine";
      lfo.frequency.value = 4.6;
      const lfoGain = ctx.createGain();
      lfoGain.gain.value = 7;
      lfo.connect(lfoGain);
      lfoGain.connect(osc.frequency);
      lfo.start(when);
      lfo.stop(when + duration);
      osc.start(when);
      osc.stop(when + duration);
      const h = addOsc("sine", 3.0, 2, 0.08);
      h.osc.start(when);
      h.osc.stop(when + duration);
    } else if (timbre === "strings") {
      const a = addOsc("sawtooth", 1, -5, 0.62);
      const b = addOsc("triangle", 1.01, 4, 0.42);
      const filter = ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = Math.min(1800, freq * 2.6);
      filter.Q.value = 0.7;
      a.g.disconnect();
      b.g.disconnect();
      a.g.connect(filter);
      b.g.connect(filter);
      filter.connect(out);
      out.gain.setValueAtTime(0.0001, when);
      out.gain.exponentialRampToValueAtTime(gain, when + 0.14);
      out.gain.setValueAtTime(gain, when + 0.3);
      out.gain.exponentialRampToValueAtTime(0.0001, when + duration);
      a.osc.start(when);
      a.osc.stop(when + duration);
      b.osc.start(when);
      b.osc.stop(when + duration);
    } else {
      // bell
      const a = addOsc("sine", 1, 0, 0.9);
      const b = addOsc("sine", 2.73, 3, 0.22);
      out.gain.setValueAtTime(0.0001, when);
      out.gain.exponentialRampToValueAtTime(gain, when + 0.01);
      out.gain.exponentialRampToValueAtTime(0.0001, when + duration * 1.2);
      a.osc.start(when);
      a.osc.stop(when + duration * 1.2);
      b.osc.start(when + 0.004);
      b.osc.stop(when + duration);
    }
  }

  playFlower(entry) {
    const ctx = this.ensure();
    this.stopFlower();
    this.current = entry;
    const music = entry.music;
    const step = 60 / Math.max(30, music.tempo) * 0.55;
    const barSeconds = step * music.motif.length;
    const root = music.root;
    const schedule = () => {
      if (!this.ctx || !this.current || this.current.id !== entry.id) return;
      const t0 = this.ctx.currentTime + 0.06;
      music.motif.forEach((semi, i) => {
        const freq = root * Math.pow(2, semi / 12);
        this.playNote(freq, t0 + i * step, music.timbre, 0.9, Math.max(0.4, step * 1.5));
      });
      this.motifTimer = setTimeout(schedule, barSeconds * 1000 - 40);
    };
    schedule();
    return ctx.state;
  }

  stopFlower() {
    if (this.motifTimer) {
      clearTimeout(this.motifTimer);
      this.motifTimer = null;
    }
    this.current = null;
  }

  startAmbient() {
    const ctx = this.ensure();
    if (this.ambientOn) return ctx.state;
    this.ambientOn = true;
    const nodes = [];
    const wind = ctx.createBufferSource();
    wind.buffer = noiseBuffer(ctx, 2.0);
    wind.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 520;
    filter.Q.value = 0.6;
    const gain = ctx.createGain();
    gain.gain.value = 0.09;
    wind.connect(filter);
    filter.connect(gain);
    gain.connect(this.master);
    wind.start();
    nodes.push({ stop: () => wind.stop() });

    const chime = () => {
      if (!this.ambientOn) return;
      const t = ctx.currentTime + 0.05;
      const base = 880 + Math.random() * 620;
      this.playNote(base, t, "bell", 0.18, 1.8);
      this.playNote(base * 0.66, t + 0.4, "bell", 0.1, 2.0);
      this.chimeTimer = setTimeout(chime, 4200 + Math.random() * 3800);
    };
    this.chimeTimer = setTimeout(chime, 2600);

    const drip = () => {
      if (!this.ambientOn) return;
      const t = ctx.currentTime + 0.03;
      this.playNote(320 + Math.random() * 90, t, "bell", 0.12, 0.5);
      this.dripTimer = setTimeout(drip, 3800 + Math.random() * 3600);
    };
    this.dripTimer = setTimeout(drip, 4200);

    this.ambientNodes = nodes;
    return ctx.state;
  }

  stopAmbient() {
    this.ambientOn = false;
    if (this.chimeTimer) clearTimeout(this.chimeTimer);
    if (this.dripTimer) clearTimeout(this.dripTimer);
    this.chimeTimer = null;
    this.dripTimer = null;
    if (this.ambientNodes) {
      this.ambientNodes.forEach((n) => {
        try {
          n.stop();
        } catch (_) {
          /* already stopped */
        }
      });
      this.ambientNodes = null;
    }
  }

  getState() {
    return {
      ctx: this.ctx ? this.ctx.state : "none",
      playing: this.current ? this.current.id : null,
      ambient: this.ambientOn,
      muted: this.muted
    };
  }
}
