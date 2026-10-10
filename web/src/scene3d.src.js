// The 3D scene on the processing screen: her clips orbit a phone and are drawn into it as the video is made.
// Source file. Built with `npm run build:3d` (esbuild + three.js, tree-shaken) into web/vendor/scene3d.js.
// Nothing here changes data: it only draws. It is mounted by web/motion.js, never when reduced motion is on, never
// when WebGL is missing, and it stops drawing when the tab or the card is not visible.
import {
  AmbientLight, CanvasTexture, Color, DirectionalLight, DoubleSide, ExtrudeGeometry, Group, HemisphereLight,
  LinearFilter, MathUtils, Mesh, MeshBasicMaterial, MeshPhysicalMaterial, PerspectiveCamera, PlaneGeometry,
  RingGeometry, SRGBColorSpace, Scene, Shape, WebGLRenderer,
} from "three";

const TAU = Math.PI * 2;

function roundedRect(w, h, r) {
  const s = new Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

function cssColor(name, fallback) {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
}

// What is on the phone's screen: a vertical video with caption lines that fill in as the work goes on.
function screenTexture(brand, accent, progress) {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 512;
  const g = c.getContext("2d");
  const grad = g.createLinearGradient(0, 0, 0, 512);
  grad.addColorStop(0, "#0f2236"); grad.addColorStop(1, "#173a58");
  g.fillStyle = grad; g.fillRect(0, 0, 256, 512);
  // a soft "picture": sky and a roof line, in the brand blue
  const sky = g.createLinearGradient(0, 0, 0, 300);
  sky.addColorStop(0, brand); sky.addColorStop(1, "rgba(108,174,223,0)");
  g.globalAlpha = 0.55 + 0.4 * progress; g.fillStyle = sky; g.fillRect(0, 0, 256, 300); g.globalAlpha = 1;
  g.fillStyle = "rgba(255,255,255,.12)";
  g.beginPath(); g.moveTo(24, 330); g.lineTo(128, 250); g.lineTo(232, 330); g.lineTo(232, 400); g.lineTo(24, 400); g.closePath(); g.fill();
  // caption lines: plain white bars, like her captions
  const lines = [0.62, 0.8, 0.5];
  lines.forEach((w, i) => {
    const on = progress > (i + 1) / (lines.length + 1.2);
    g.fillStyle = on ? "rgba(255,255,255,.95)" : "rgba(255,255,255,.22)";
    const bw = 170 * w;
    g.beginPath(); g.roundRect(128 - bw / 2, 420 + i * 22, bw, 11, 5); g.fill();
  });
  // a progress ring in the top corner
  g.lineWidth = 7; g.strokeStyle = "rgba(255,255,255,.2)";
  g.beginPath(); g.arc(214, 42, 20, 0, TAU); g.stroke();
  g.strokeStyle = accent === "#2c76ae" ? "#9fd0f2" : accent;
  g.beginPath(); g.arc(214, 42, 20, -Math.PI / 2, -Math.PI / 2 + TAU * progress); g.stroke();
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace; t.minFilter = LinearFilter; t.generateMipmaps = false;
  return t;
}

function clipTexture(tint, i) {
  const c = document.createElement("canvas");
  c.width = 180; c.height = 320;
  const g = c.getContext("2d");
  const r = 22;
  g.beginPath(); g.roundRect(4, 4, 172, 312, r); g.clip();
  const grad = g.createLinearGradient(0, 0, 180, 320);
  grad.addColorStop(0, tint); grad.addColorStop(1, "#1d4c75");
  g.fillStyle = grad; g.fillRect(0, 0, 180, 320);
  // a different "scene" for each: a roof, a window, a sun
  g.fillStyle = "rgba(255,255,255,.16)";
  if (i % 3 === 0) { g.beginPath(); g.moveTo(20, 230); g.lineTo(90, 150); g.lineTo(160, 230); g.closePath(); g.fill(); g.fillRect(34, 230, 112, 50); }
  else if (i % 3 === 1) { g.fillRect(28, 70, 54, 70); g.fillRect(98, 70, 54, 70); g.fillRect(28, 156, 124, 90); }
  else { g.beginPath(); g.arc(120, 90, 34, 0, TAU); g.fill(); g.fillRect(20, 220, 140, 60); }
  g.fillStyle = "rgba(255,255,255,.92)";
  g.beginPath(); g.moveTo(74, 132); g.lineTo(74, 188); g.lineTo(122, 160); g.closePath(); g.fill();   // the play mark
  g.fillStyle = "rgba(255,255,255,.85)"; g.beginPath(); g.roundRect(40, 286, 100, 9, 4); g.fill();
  g.strokeStyle = "rgba(255,255,255,.55)"; g.lineWidth = 3; g.beginPath(); g.roundRect(4, 4, 172, 312, r); g.stroke();
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  return t;
}

function glowTexture(color) {
  const c = document.createElement("canvas");
  c.width = c.height = 128;
  const g = c.getContext("2d");
  const r = g.createRadialGradient(64, 64, 4, 64, 64, 64);
  r.addColorStop(0, color); r.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  return t;
}

export function supported() {
  try {
    const c = document.createElement("canvas");
    return !!(window.WebGLRenderingContext && (c.getContext("webgl2") || c.getContext("webgl")));
  } catch (_) { return false; }
}

export function mount(container) {
  if (!supported()) return null;
  const brand = cssColor("--brand", "#6caedf"), accent = cssColor("--accent", "#2c76ae");
  let renderer;
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  } catch (_) { return null; }
  renderer.setClearColor(0x000000, 0);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  const canvas = renderer.domElement;
  canvas.style.cssText = "display:block;width:100%;height:100%;touch-action:pan-y";
  container.appendChild(canvas);

  const scene = new Scene();
  const camera = new PerspectiveCamera(30, 1, 0.1, 50);
  camera.position.set(0, 0.05, 5.7);
  scene.add(new HemisphereLight(0xffffff, 0x9bb7cf, 1.1), new AmbientLight(0xffffff, 0.35));
  const key = new DirectionalLight(0xffffff, 2.2); key.position.set(3, 4, 5); scene.add(key);
  const rim = new DirectionalLight(new Color(brand), 1.4); rim.position.set(-4, 1, -3); scene.add(rim);

  // ---- the phone ----
  const phone = new Group();
  const body = new Mesh(
    new ExtrudeGeometry(roundedRect(1.02, 2.0, 0.17), { depth: 0.1, bevelEnabled: true, bevelThickness: 0.035, bevelSize: 0.035, bevelSegments: 4, curveSegments: 12 }),
    new MeshPhysicalMaterial({ color: 0x1b2a3a, metalness: 0.55, roughness: 0.28, clearcoat: 0.8, clearcoatRoughness: 0.2 }));
  body.position.z = -0.05;
  const screenMat = new MeshBasicMaterial({ map: screenTexture(brand, accent, 0) });
  const screen = new Mesh(new PlaneGeometry(0.88, 1.84), screenMat);
  screen.position.z = 0.105;
  const glow = new Mesh(new PlaneGeometry(3.4, 3.4), new MeshBasicMaterial({ map: glowTexture("rgba(108,174,223,.55)"), transparent: true, depthWrite: false, opacity: 0.45 }));
  glow.position.z = -0.4;
  phone.add(body, screen);
  const stage = new Group();
  stage.add(glow, phone);
  scene.add(stage);

  // ---- her clips, orbiting ----
  const tints = [brand, "#7fb8e3", "#4d94c8", "#8fc4ea", "#3b86bd"];
  const N = tints.length;
  const cards = tints.map((tint, i) => {
    const m = new Mesh(new PlaneGeometry(0.62, 1.1),
      new MeshBasicMaterial({ map: clipTexture(tint, i), transparent: true, side: DoubleSide }));
    stage.add(m);
    return { m, i, phase: (i / N) * TAU + 0.4, taken: 0 };
  });
  // a ring that flashes when the video is done
  const flash = new Mesh(new RingGeometry(1.15, 1.2, 64), new MeshBasicMaterial({ color: new Color(brand), transparent: true, opacity: 0, depthWrite: false }));
  flash.position.z = 0.1; stage.add(flash);

  // ---- state ----
  let progress = 0, shown = 0, done = 0, doneAt = 0, visible = true, running = true, raf = 0, last = performance.now();
  let tiltX = 0, tiltY = 0, aimX = 0, aimY = 0, redrawAt = -1;

  function resize() {
    const w = Math.max(1, container.clientWidth), h = Math.max(1, container.clientHeight);
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = w / h < 1.5 ? 36 : 30;
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize); ro.observe(container); resize();

  function onMove(e) {
    const r = container.getBoundingClientRect();
    const p = e.touches && e.touches[0] ? e.touches[0] : e;
    aimY = MathUtils.clamp(((p.clientX - r.left) / r.width - 0.5) * 2, -1, 1) * 0.55;
    aimX = MathUtils.clamp(((p.clientY - r.top) / r.height - 0.5) * 2, -1, 1) * 0.25;
  }
  function onLeave() { aimX = aimY = 0; }
  container.addEventListener("pointermove", onMove);
  container.addEventListener("pointerleave", onLeave);

  const io = new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) kick(); });
  io.observe(container);
  const onVis = () => { if (!document.hidden) kick(); };
  document.addEventListener("visibilitychange", onVis);

  function frame(now) {
    raf = 0;
    if (!running || !visible || document.hidden) return;
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const t = now / 1000;
    shown += (progress - shown) * Math.min(1, dt * 3.2);   // eases towards the real progress
    if (done) { doneAt += dt; }

    tiltX += (aimX - tiltX) * Math.min(1, dt * 5); tiltY += (aimY - tiltY) * Math.min(1, dt * 5);
    const spin = done ? Math.min(1, doneAt / 1.1) : 0;
    const eased = 1 - Math.pow(1 - spin, 3);
    stage.rotation.x = tiltX * 0.8 + Math.sin(t * 0.7) * 0.04;
    stage.rotation.y = tiltY + Math.sin(t * 0.5) * 0.12 + eased * TAU;
    stage.position.y = Math.sin(t * 1.1) * 0.06;
    glow.material.opacity = 0.32 + 0.25 * shown + (done ? 0.25 * Math.sin(Math.min(1, doneAt / 1.2) * Math.PI) : 0);
    glow.rotation.z = -stage.rotation.y;   // keeps the glow facing the camera

    cards.forEach(c => {
      const need = (c.i + 1) / (N + 1);                       // how far along the work must be before this clip is taken in
      const want = done || shown > need + 0.04 ? 1 : 0;
      c.taken += (want - c.taken) * Math.min(1, dt * 4);
      const ang = c.phase + t * 0.5 * (1 - c.taken * 0.6);
      const rad = 1.75 * (1 - c.taken) + 0.05;
      const lift = Math.sin(t * 0.9 + c.i * 1.7) * 0.12 * (1 - c.taken);
      c.m.position.set(Math.cos(ang) * rad, lift, Math.sin(ang) * rad * 0.7 + 0.12 * c.taken);
      c.m.rotation.set(0, Math.sin(ang) * 0.4, 0.06 * Math.cos(t * 0.8 + c.i));   // turned towards the middle, never edge-on
      const s = (0.78 + 0.22 * (Math.sin(ang) * 0.5 + 0.5)) * (1 - 0.8 * c.taken * c.taken);   // nearer ones a touch bigger
      c.m.scale.setScalar(s);
      c.m.visible = c.taken < 0.985;
    });

    flash.material.opacity = done ? Math.max(0, 0.9 - doneAt * 0.75) * (doneAt < 1.2 ? 1 : 0) : 0;
    const k = 1 + (done ? doneAt * 1.6 : 0);
    flash.scale.set(k, k, 1);

    // the phone's screen is redrawn only when the picture would visibly change
    const step = Math.round(shown * 24);
    if (step !== redrawAt) {
      redrawAt = step;
      const old = screenMat.map;
      screenMat.map = screenTexture(brand, accent, Math.min(1, shown));
      screenMat.needsUpdate = true;
      if (old) old.dispose();
    }
    renderer.render(scene, camera);
    raf = requestAnimationFrame(frame);
  }
  function kick() { if (!raf && running) { last = performance.now(); raf = requestAnimationFrame(frame); } }
  kick();

  return {
    setProgress(f) { progress = MathUtils.clamp(+f || 0, 0, 1); },
    setDone() { done = 1; doneAt = 0; progress = 1; },
    dispose() {
      running = false;
      if (raf) cancelAnimationFrame(raf);
      io.disconnect(); ro.disconnect();
      container.removeEventListener("pointermove", onMove);
      container.removeEventListener("pointerleave", onLeave);
      document.removeEventListener("visibilitychange", onVis);
      scene.traverse(o => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) { (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); }
      });
      renderer.dispose();
      if (renderer.forceContextLoss) renderer.forceContextLoss();
      if (canvas.parentNode) canvas.parentNode.removeChild(canvas);
    },
  };
}
