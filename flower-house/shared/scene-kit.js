import * as THREE from "three";

export const TAU = Math.PI * 2;

export function clamp(v, a, b) {
  return Math.max(a, Math.min(b, v));
}

export function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

/* ------------------------------------------------------------------ */
/* Canvas textures                                                     */
/* ------------------------------------------------------------------ */

export function makeCanvasTexture(w, h, draw, opts = {}) {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  draw(ctx, w, h);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = opts.linear ? THREE.LinearSRGBColorSpace : THREE.SRGBColorSpace;
  texture.anisotropy = opts.anisotropy || 4;
  if (opts.repeat) {
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(opts.repeat[0], opts.repeat[1]);
  }
  return texture;
}

export function createEnvironment(renderer) {
  const source = makeCanvasTexture(1024, 512, (ctx, w, h) => {
    const sky = ctx.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0.0, "#fff6e6");
    sky.addColorStop(0.35, "#f3ead8");
    sky.addColorStop(0.62, "#dfe7dd");
    sky.addColorStop(1.0, "#9fb3ab");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    // warm window light, upper left
    const warm = ctx.createRadialGradient(w * 0.24, h * 0.28, 0, w * 0.24, h * 0.28, w * 0.3);
    warm.addColorStop(0, "rgba(255, 235, 196, 0.95)");
    warm.addColorStop(0.45, "rgba(255, 226, 176, 0.35)");
    warm.addColorStop(1, "rgba(255, 226, 176, 0)");
    ctx.fillStyle = warm;
    ctx.fillRect(0, 0, w, h);

    // cool bounce from the right
    const cool = ctx.createRadialGradient(w * 0.78, h * 0.62, 0, w * 0.78, h * 0.62, w * 0.34);
    cool.addColorStop(0, "rgba(206, 228, 226, 0.75)");
    cool.addColorStop(1, "rgba(206, 228, 226, 0)");
    ctx.fillStyle = cool;
    ctx.fillRect(0, 0, w, h);

    // soft cloud bands
    ctx.globalAlpha = 0.18;
    ctx.fillStyle = "#ffffff";
    for (let i = 0; i < 5; i += 1) {
      ctx.beginPath();
      ctx.ellipse(w * (0.15 + i * 0.17), h * (0.16 + (i % 2) * 0.05), w * 0.22, h * 0.05, 0, 0, TAU);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  });
  source.mapping = THREE.EquirectangularReflectionMapping;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const target = pmrem.fromEquirectangular(source);
  pmrem.dispose();
  source.dispose();
  return target.texture;
}

/* ------------------------------------------------------------------ */
/* Stage                                                               */
/* ------------------------------------------------------------------ */

export function createStage(container, opts = {}) {
  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    powerPreference: "high-performance"
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = opts.exposure ?? 1.06;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.domElement.style.display = "block";
  renderer.domElement.style.width = "100%";
  renderer.domElement.style.height = "100%";
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.environment = createEnvironment(renderer);

  const camera = new THREE.PerspectiveCamera(
    opts.fov ?? 32,
    container.clientWidth / Math.max(1, container.clientHeight),
    0.05,
    60
  );

  const clock = new THREE.Clock();
  let onResize = null;
  const resize = () => {
    const w = container.clientWidth;
    const h = Math.max(1, container.clientHeight);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    if (onResize) onResize(w, h);
  };
  window.addEventListener("resize", resize);

  return {
    renderer,
    scene,
    camera,
    clock,
    resize,
    onResize(fn) {
      onResize = fn;
    },
    start(frame) {
      renderer.setAnimationLoop(() => {
        const dt = Math.min(0.05, clock.getDelta());
        const t = clock.elapsedTime;
        frame(dt, t);
        renderer.render(scene, camera);
      });
    },
    dispose() {
      window.removeEventListener("resize", resize);
      renderer.dispose();
    }
  };
}

/* ------------------------------------------------------------------ */
/* Lights                                                              */
/* ------------------------------------------------------------------ */

export function addStudioLights(scene, opts = {}) {
  const hemi = new THREE.HemisphereLight(opts.sky ?? 0xfff2df, opts.ground ?? 0x8ea49d, opts.hemiIntensity ?? 0.95);
  scene.add(hemi);

  const key = new THREE.DirectionalLight(opts.keyColor ?? 0xffe3bd, opts.keyIntensity ?? 2.35);
  key.position.set(2.6, 4.2, 2.4);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.camera.near = 0.5;
  key.shadow.camera.far = 12;
  key.shadow.camera.left = -3.2;
  key.shadow.camera.right = 3.2;
  key.shadow.camera.top = 3.2;
  key.shadow.camera.bottom = -3.2;
  key.shadow.bias = -0.00018;
  key.shadow.normalBias = 0.022;
  scene.add(key);

  const fill = new THREE.DirectionalLight(opts.fillColor ?? 0xcfe2ea, opts.fillIntensity ?? 0.55);
  fill.position.set(-3.4, 2.1, -2.6);
  scene.add(fill);

  const rim = new THREE.DirectionalLight(opts.rimColor ?? 0xffd2a0, opts.rimIntensity ?? 0.65);
  rim.position.set(1.2, 2.8, -3.2);
  scene.add(rim);

  return { hemi, key, fill, rim };
}

/* ------------------------------------------------------------------ */
/* Orbit interaction                                                   */
/* ------------------------------------------------------------------ */

export function createOrbit({
  camera,
  dom,
  target,
  radius,
  theta,
  phi,
  minRadius = 1.2,
  maxRadius = 6.5,
  onTap,
  autoRotate = false,
  autoRotateSpeed = 0.05
}) {
  const start = {
    target: target.clone(),
    radius,
    theta,
    phi
  };
  const state = {
    target: target.clone(),
    radius,
    theta,
    phi
  };
  const goal = {
    target: target.clone(),
    radius,
    theta,
    phi
  };

  let tween = null;
  let auto = autoRotate;
  let lastInteraction = 0;
  const pointers = new Map();
  let moved = 0;
  let downAt = 0;
  let lastPinch = 0;

  const capture = (e) => {
    try {
      dom.setPointerCapture(e.pointerId);
    } catch (_) {
      /* ignore */
    }
  };

  const onDown = (e) => {
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 1) {
      moved = 0;
      downAt = performance.now();
    }
    capture(e);
    lastInteraction = performance.now();
  };

  const onMove = (e) => {
    const p = pointers.get(e.pointerId);
    if (!p) return;
    const dx = e.clientX - p.x;
    const dy = e.clientY - p.y;
    p.x = e.clientX;
    p.y = e.clientY;
    lastInteraction = performance.now();

    if (pointers.size === 2) {
      const pts = [...pointers.values()];
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      if (lastPinch > 0) {
        goal.radius *= lastPinch / Math.max(1, dist);
        goal.radius = clamp(goal.radius, minRadius, maxRadius);
      }
      lastPinch = dist;
      return;
    }

    if (e.buttons === 0 && e.pointerType === "mouse") return;
    moved += Math.abs(dx) + Math.abs(dy);
    goal.theta -= dx * 0.006;
    goal.phi -= dy * 0.006;
    goal.phi = clamp(goal.phi, 0.28, 1.44);
  };

  const onUp = (e) => {
    const had = pointers.size;
    pointers.delete(e.pointerId);
    if (pointers.size < 2) lastPinch = 0;
    if (had === 1 && moved < 7 && performance.now() - downAt < 500) {
      onTap && onTap(e);
    }
  };

  const onWheel = (e) => {
    e.preventDefault();
    goal.radius *= 1 + e.deltaY * 0.0012;
    goal.radius = clamp(goal.radius, minRadius, maxRadius);
    lastInteraction = performance.now();
  };

  const onDouble = () => reset();

  dom.style.touchAction = "none";
  dom.addEventListener("pointerdown", onDown);
  dom.addEventListener("pointermove", onMove);
  dom.addEventListener("pointerup", onUp);
  dom.addEventListener("pointercancel", onUp);
  dom.addEventListener("wheel", onWheel, { passive: false });
  dom.addEventListener("dblclick", onDouble);

  function apply() {
    const spherical = new THREE.Spherical(state.radius, state.phi, state.theta);
    const position = new THREE.Vector3().setFromSpherical(spherical).add(state.target);
    camera.position.copy(position);
    camera.lookAt(state.target);
  }

  function reset() {
    goal.radius = start.radius;
    goal.theta = start.theta;
    goal.phi = start.phi;
    goal.target.copy(start.target);
    tween = {
      t: 0,
      duration: 1.2,
      from: { radius: state.radius, theta: state.theta, phi: state.phi, target: state.target.clone() },
      to: { radius: start.radius, theta: start.theta, phi: start.phi, target: start.target.clone() }
    };
  }

  function focus({ target: t, radius: r, theta: th, phi: ph, duration = 1.35 }) {
    goal.radius = r;
    goal.theta = th;
    goal.phi = ph;
    goal.target.copy(t);
    tween = {
      t: 0,
      duration,
      from: { radius: state.radius, theta: state.theta, phi: state.phi, target: state.target.clone() },
      to: { radius: r, theta: th, phi: ph, target: t.clone() }
    };
  }

  function update(dt) {
    if (tween) {
      tween.t += dt / tween.duration;
      const k = easeInOutCubic(Math.min(1, tween.t));
      state.radius = lerp(tween.from.radius, tween.to.radius, k);
      state.theta = lerp(tween.from.theta, tween.to.theta, k);
      state.phi = lerp(tween.from.phi, tween.to.phi, k);
      state.target.lerpVectors(tween.from.target, tween.to.target, k);
      if (tween.t >= 1) tween = null;
    } else {
      const k = 1 - Math.exp(-9 * dt);
      state.radius = lerp(state.radius, goal.radius, k);
      state.theta = lerp(state.theta, goal.theta, k);
      state.phi = lerp(state.phi, goal.phi, k);
      state.target.lerp(goal.target, k);

      if (auto && performance.now() - lastInteraction > 2200) {
        goal.theta += autoRotateSpeed * dt;
      }
    }
    apply();
  }

  apply();

  return {
    update,
    reset,
    focus,
    setAutoRotate(on) {
      auto = on;
    },
    getState() {
      return { ...state, target: state.target.clone() };
    },
    dispose() {
      dom.removeEventListener("pointerdown", onDown);
      dom.removeEventListener("pointermove", onMove);
      dom.removeEventListener("pointerup", onUp);
      dom.removeEventListener("pointercancel", onUp);
      dom.removeEventListener("wheel", onWheel);
      dom.removeEventListener("dblclick", onDouble);
    }
  };
}

/* ------------------------------------------------------------------ */
/* Geometry helpers                                                    */
/* ------------------------------------------------------------------ */

export function roundedRectShape(w, h, r) {
  const s = new THREE.Shape();
  const x = -w / 2;
  const y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y);
  s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h);
  s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r);
  s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

export function roundedBoxGeometry(w, h, d, r = 0.03, bevel = true) {
  const shape = roundedRectShape(w, h, Math.min(r, Math.min(w, h) / 2 - 0.0005));
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(0.001, d - (bevel ? r * 0.4 : 0)),
    bevelEnabled: bevel,
    bevelSize: r * 0.35,
    bevelThickness: r * 0.35,
    bevelSegments: 3,
    curveSegments: 8,
    steps: 1
  });
  geo.center();
  return geo;
}

/* ------------------------------------------------------------------ */
/* Labels and plaques                                                  */
/* ------------------------------------------------------------------ */

export function makeLabelTexture(title, subtitle, opts = {}) {
  const w = opts.width || 512;
  const h = opts.height || 160;
  return makeCanvasTexture(w, h, (ctx) => {
    const bg = opts.bg || "#f8f2e5";
    const ink = opts.ink || "#3c3329";
    const accent = opts.accent || "#9d5e4f";
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = "rgba(90, 72, 55, 0.28)";
    ctx.lineWidth = 4;
    ctx.strokeRect(7, 7, w - 14, h - 14);

    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = ink;
    const mainSize = opts.mainSize || Math.round(h * 0.36);
    ctx.font = `600 ${mainSize}px "Noto Serif SC", "Songti SC", "STSong", serif`;
    ctx.fillText(title, w / 2, h * 0.42);

    if (subtitle) {
      ctx.fillStyle = accent;
      const subSize = opts.subSize || Math.round(h * 0.16);
      ctx.font = `400 italic ${subSize}px "Georgia", "Times New Roman", serif`;
      ctx.fillText(subtitle, w / 2, h * 0.72);
    }
  });
}

export function makePlaque(title, subtitle, opts = {}) {
  const group = new THREE.Group();
  const w = opts.width || 0.3;
  const h = opts.height || 0.1;

  const frame = new THREE.Mesh(
    roundedBoxGeometry(w + 0.016, h + 0.016, 0.012, 0.008),
    new THREE.MeshStandardMaterial({
      color: 0xb0864f,
      metalness: 0.86,
      roughness: 0.32
    })
  );
  frame.position.z = -0.004;
  frame.castShadow = true;
  group.add(frame);

  const texture = makeLabelTexture(title, subtitle, {
    accent: opts.accent,
    width: 768,
    height: 256
  });
  const face = new THREE.Mesh(
    new THREE.PlaneGeometry(w, h),
    new THREE.MeshStandardMaterial({
      map: texture,
      roughness: 0.72,
      metalness: 0.02,
      transparent: false
    })
  );
  face.position.z = 0.0035;
  group.add(face);

  const hit = new THREE.Mesh(
    new THREE.PlaneGeometry(w + 0.05, h + 0.05),
    new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })
  );
  hit.position.z = 0.01;
  group.add(hit);
  group.userData.hit = hit;
  group.userData.face = face;
  group.userData.frame = frame;
  return group;
}

/* ------------------------------------------------------------------ */
/* Grounding                                                           */
/* ------------------------------------------------------------------ */

export function makeContactShadow(width, depth, opacity = 0.32) {
  const texture = makeCanvasTexture(256, 256, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, w * 0.05, w / 2, h / 2, w * 0.5);
    g.addColorStop(0, "rgba(30, 22, 16, 0.55)");
    g.addColorStop(0.45, "rgba(30, 22, 16, 0.22)");
    g.addColorStop(1, "rgba(30, 22, 16, 0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
  });
  const mesh = new THREE.Mesh(
    new THREE.PlaneGeometry(width, depth),
    new THREE.MeshBasicMaterial({
      map: texture,
      transparent: true,
      opacity,
      depthWrite: false,
      color: 0x000000
    })
  );
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.002;
  mesh.renderOrder = 1;
  return mesh;
}

/* ------------------------------------------------------------------ */
/* Dust motes                                                          */
/* ------------------------------------------------------------------ */

export function makeDust(count, bounds, color = 0xffe8c8) {
  const positions = new Float32Array(count * 3);
  for (let i = 0; i < count; i += 1) {
    positions[i * 3 + 0] = (Math.random() - 0.5) * bounds.x;
    positions[i * 3 + 1] = Math.random() * bounds.y;
    positions[i * 3 + 2] = (Math.random() - 0.5) * bounds.z;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const mat = new THREE.PointsMaterial({
    color,
    size: 0.012,
    transparent: true,
    opacity: 0.45,
    depthWrite: false,
    sizeAttenuation: true
  });
  const points = new THREE.Points(geo, mat);
  points.userData.base = positions.slice();
  points.userData.bounds = bounds;
  return points;
}

export function updateDust(points, t) {
  const attr = points.geometry.attributes.position;
  const base = points.userData.base;
  for (let i = 0; i < attr.count; i += 1) {
    const x = base[i * 3 + 0];
    const y = base[i * 3 + 1];
    const z = base[i * 3 + 2];
    attr.array[i * 3 + 0] = x + Math.sin(t * 0.35 + i * 1.7) * 0.02;
    attr.array[i * 3 + 1] = y + Math.sin(t * 0.22 + i * 2.1) * 0.015;
    attr.array[i * 3 + 2] = z + Math.cos(t * 0.3 + i * 1.3) * 0.02;
  }
  attr.needsUpdate = true;
}
