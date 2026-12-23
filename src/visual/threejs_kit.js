/**
 * Reusable PBR Studio Kit for Reels-Master-Factory Three.js templates.
 * Zero CDN, 100% offline using vendored Three.js 0.188.0 (MIT).
 *
 * Guarantees bright, richly textured studio environments (never dark empty void),
 * crisp ACESFilmic lighting, real shadows, procedural PBR maps, and clean
 * CairoLocal Arabic typography overlays.
 */
import * as THREE from '/assets/vendor/three/three.module.js';
import { RoomEnvironment } from '/assets/vendor/three/RoomEnvironment.js';
import { RoundedBoxGeometry } from '/assets/vendor/three/RoundedBoxGeometry.js';

export { THREE, RoundedBoxGeometry };

export const STUDIO_THEMES = {
  warm_studio: {
    bg: 0xe9dfd1,
    fog: 0xe5d8c6,
    wallTop: '#d7cab7',
    wallMid: '#f2e8da',
    wallBot: '#c6b49d',
    floor: 'wood',
    keyColor: 0xfff3de,
    keyIntensity: 2.8,
    fillColor: 0xaad4ff,
    fillIntensity: 1.1,
    rimColor: 0xffa652,
    rimIntensity: 1.8,
    hemiSky: 0xfff8ee,
    hemiGround: 0x8f7458,
    accent: '#ff6b2b',
    accent2: '#0ea5e9',
    textDark: '#1b2230',
  },
  clean_lab: {
    bg: 0xdcebf4,
    fog: 0xd7e7f2,
    wallTop: '#c4dced',
    wallMid: '#eef6fc',
    wallBot: '#b6d0e3',
    floor: 'tile_slate',
    keyColor: 0xffffff,
    keyIntensity: 2.9,
    fillColor: 0xffdeb8,
    fillIntensity: 1.0,
    rimColor: 0x22d3ee,
    rimIntensity: 1.7,
    hemiSky: 0xf4faff,
    hemiGround: 0x6f8496,
    accent: '#f97316',
    accent2: '#0284c7',
    textDark: '#102033',
  },
  cobalt_workshop: {
    bg: 0x1d406b,
    fog: 0x234c7d,
    wallTop: '#163459',
    wallMid: '#2a5a91',
    wallBot: '#1b3e68',
    floor: 'slate',
    keyColor: 0xfff1dc,
    keyIntensity: 3.1,
    fillColor: 0x6cc4ff,
    fillIntensity: 1.2,
    rimColor: 0xffae42,
    rimIntensity: 2.1,
    hemiSky: 0x99d0ff,
    hemiGround: 0x2c3c52,
    accent: '#ffb703',
    accent2: '#38bdf8',
    textDark: '#ffffff',
  },
  emerald_bio: {
    bg: 0xd1efe6,
    fog: 0xcbe9df,
    wallTop: '#7cc7b2',
    wallMid: '#d9f5ec',
    wallBot: '#9fd7c5',
    floor: 'botanic_stone',
    keyColor: 0xfffbe8,
    keyIntensity: 2.9,
    fillColor: 0x99f6e4,
    fillIntensity: 1.15,
    rimColor: 0x10b981,
    rimIntensity: 1.8,
    hemiSky: 0xf0fdf9,
    hemiGround: 0x3b7a69,
    accent: '#059669',
    accent2: '#0284c7',
    textDark: '#0b2e26',
  },
};

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

export function seededRand(seed = 1) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function makeCycloramaTexture(top, mid, bot, stripeAccent = null) {
  const c = makeCanvas(512, 512);
  const g = c.getContext('2d');
  const grad = g.createLinearGradient(0, 0, 0, 512);
  grad.addColorStop(0.0, top);
  grad.addColorStop(0.52, mid);
  grad.addColorStop(1.0, bot);
  g.fillStyle = grad;
  g.fillRect(0, 0, 512, 512);

  // Subtle architectural grid ribs so background always has tasteful depth detail.
  g.strokeStyle = 'rgba(255,255,255,0.16)';
  g.lineWidth = 1.5;
  for (let x = 0; x <= 512; x += 64) {
    g.beginPath();
    g.moveTo(x, 0);
    g.lineTo(x, 512);
    g.stroke();
  }
  for (let y = 0; y <= 512; y += 64) {
    g.beginPath();
    g.moveTo(0, y);
    g.lineTo(512, y);
    g.stroke();
  }
  // Soft radial studio hotspot.
  const rad = g.createRadialGradient(256, 210, 20, 256, 210, 290);
  rad.addColorStop(0, 'rgba(255,255,255,0.34)');
  rad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = rad;
  g.fillRect(0, 0, 512, 512);

  if (stripeAccent) {
    g.fillStyle = stripeAccent;
    g.globalAlpha = 0.22;
    g.fillRect(0, 392, 512, 18);
    g.globalAlpha = 1.0;
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeWoodBenchTex(repeatX = 2, repeatY = 2) {
  const c = makeCanvas(512, 512);
  const g = c.getContext('2d');
  const rng = seededRand(42);
  g.fillStyle = '#c89b6e';
  g.fillRect(0, 0, 512, 512);
  const planks = 8;
  const ph = 512 / planks;
  for (let p = 0; p < planks; p++) {
    const shade = Math.round((rng() - 0.5) * 26);
    g.fillStyle = `rgb(${202 + shade}, ${156 + shade}, ${112 + Math.round(shade * 0.7)})`;
    g.fillRect(0, p * ph, 512, ph - 2);
    for (let i = 0; i < 42; i++) {
      const y = p * ph + rng() * (ph - 4);
      g.strokeStyle = rng() > 0.4 ? 'rgba(110,68,36,0.18)' : 'rgba(250,224,186,0.2)';
      g.lineWidth = 1 + rng() * 2.2;
      g.beginPath();
      g.moveTo(0, y);
      g.bezierCurveTo(170, y + (rng() - 0.5) * 8, 340, y + (rng() - 0.5) * 8, 512, y);
      g.stroke();
    }
    g.fillStyle = 'rgba(72,44,20,0.45)';
    g.fillRect(0, (p + 1) * ph - 2, 512, 2);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeBrushedMetalTex(baseHex = '#cfd6de', repeatX = 2, repeatY = 2) {
  const c = makeCanvas(512, 512);
  const g = c.getContext('2d');
  const rng = seededRand(101);
  g.fillStyle = baseHex;
  g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 1800; i++) {
    const y = rng() * 512;
    const x = rng() * 512;
    const len = 40 + rng() * 140;
    const bright = rng() > 0.5;
    g.strokeStyle = bright ? 'rgba(255,255,255,0.20)' : 'rgba(40,52,68,0.16)';
    g.lineWidth = 0.8 + rng() * 1.4;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x + len, y + (rng() - 0.5) * 1.2);
    g.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeTileBacksplashTex(tileA = '#f4f9fc', tileB = '#dfedf7', grout = '#9ab6cc', repeatX = 3, repeatY = 2) {
  const c = makeCanvas(512, 512);
  const g = c.getContext('2d');
  const rng = seededRand(77);
  g.fillStyle = grout;
  g.fillRect(0, 0, 512, 512);
  const rows = 8;
  const cols = 4;
  const tw = 512 / cols;
  const th = 512 / rows;
  for (let r = 0; r < rows; r++) {
    const off = (r % 2) * (tw * 0.5);
    for (let col = -1; col <= cols; col++) {
      const x = col * tw + off + 3;
      const y = r * th + 3;
      g.fillStyle = rng() > 0.35 ? tileA : tileB;
      g.fillRect(x, y, tw - 6, th - 6);
      // Soft top sheen bevel.
      g.fillStyle = 'rgba(255,255,255,0.45)';
      g.fillRect(x, y, tw - 6, 4);
      g.fillStyle = 'rgba(0,30,60,0.06)';
      g.fillRect(x, y + th - 10, tw - 6, 4);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeSlateBenchTex(base = '#55657a', repeatX = 2, repeatY = 2) {
  const c = makeCanvas(512, 512);
  const g = c.getContext('2d');
  const rng = seededRand(202);
  g.fillStyle = base;
  g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 1600; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const r = 1 + rng() * 5;
    g.fillStyle = rng() > 0.5 ? 'rgba(255,255,255,0.08)' : 'rgba(15,23,42,0.12)';
    g.beginPath();
    g.arc(x, y, r, 0, Math.PI * 2);
    g.fill();
  }
  // Clean workshop measurement grid.
  g.strokeStyle = 'rgba(220,240,255,0.16)';
  g.lineWidth = 2;
  for (let i = 0; i <= 512; i += 64) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i, 512); g.stroke();
    g.beginPath(); g.moveTo(0, i); g.lineTo(512, i); g.stroke();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeWarningStripeTex(colorA = '#f59e0b', colorB = '#1e293b') {
  const c = makeCanvas(256, 64);
  const g = c.getContext('2d');
  g.fillStyle = colorB;
  g.fillRect(0, 0, 256, 64);
  g.fillStyle = colorA;
  for (let x = -64; x < 320; x += 48) {
    g.beginPath();
    g.moveTo(x, 64);
    g.lineTo(x + 24, 64);
    g.lineTo(x + 56, 0);
    g.lineTo(x + 32, 0);
    g.closePath();
    g.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(4, 1);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeDialGaugeTex(label = 'BAR', minLabel = '0', maxLabel = '100', hotZone = true) {
  const c = makeCanvas(256, 256);
  const g = c.getContext('2d');
  g.fillStyle = '#faf7f2';
  g.beginPath(); g.arc(128, 128, 124, 0, Math.PI * 2); g.fill();
  g.strokeStyle = '#1e293b'; g.lineWidth = 8;
  g.stroke();

  const a0 = Math.PI * 0.75;
  const a1 = Math.PI * 2.25;
  if (hotZone) {
    g.strokeStyle = '#22c55e'; g.lineWidth = 14;
    g.beginPath(); g.arc(128, 128, 94, a0, a0 + (a1 - a0) * 0.55); g.stroke();
    g.strokeStyle = '#f59e0b';
    g.beginPath(); g.arc(128, 128, 94, a0 + (a1 - a0) * 0.55, a0 + (a1 - a0) * 0.8); g.stroke();
    g.strokeStyle = '#ef4444';
    g.beginPath(); g.arc(128, 128, 94, a0 + (a1 - a0) * 0.8, a1); g.stroke();
  }
  for (let i = 0; i <= 10; i++) {
    const a = a0 + (a1 - a0) * (i / 10);
    const rIn = i % 2 === 0 ? 74 : 84;
    g.strokeStyle = '#0f172a';
    g.lineWidth = i % 2 === 0 ? 5 : 2.5;
    g.beginPath();
    g.moveTo(128 + Math.cos(a) * rIn, 128 + Math.sin(a) * rIn);
    g.lineTo(128 + Math.cos(a) * 106, 128 + Math.sin(a) * 106);
    g.stroke();
  }
  g.fillStyle = '#0f172a';
  g.font = 'bold 28px sans-serif';
  g.textAlign = 'center';
  g.fillText(label, 128, 178);
  g.font = 'bold 18px sans-serif';
  g.fillText(minLabel, 72, 200);
  g.fillText(maxLabel, 184, 200);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createStudioRenderer(canvas) {
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
    alpha: false,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(canvas.width, canvas.height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.90;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  return renderer;
}

export function createStudioWorld(renderer, themeName = 'warm_studio') {
  const theme = STUDIO_THEMES[themeName] || STUDIO_THEMES.warm_studio;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(theme.bg);
  scene.fog = new THREE.Fog(theme.fog, 14, 34);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  pmrem.dispose();

  // Studio 3-point + hemisphere lighting.
  const hemi = new THREE.HemisphereLight(theme.hemiSky, theme.hemiGround, 0.70);
  scene.add(hemi);

  const key = new THREE.DirectionalLight(theme.keyColor, theme.keyIntensity);
  key.position.set(5.5, 9.5, 6.2);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.near = 1.0;
  key.shadow.camera.far = 28.0;
  const d = 6.5;
  key.shadow.camera.left = -d;
  key.shadow.camera.right = d;
  key.shadow.camera.top = d;
  key.shadow.camera.bottom = -d;
  key.shadow.bias = -0.0005;
  scene.add(key);

  const fill = new THREE.DirectionalLight(theme.fillColor, theme.fillIntensity);
  fill.position.set(-6.0, 4.5, 4.5);
  scene.add(fill);

  const rim = new THREE.DirectionalLight(theme.rimColor, theme.rimIntensity);
  rim.position.set(-2.5, 5.5, -6.5);
  scene.add(rim);

  // Textured tabletop floor.
  let floorMap;
  let floorRough = 0.52;
  if (theme.floor === 'wood') {
    floorMap = makeWoodBenchTex(3, 3);
    floorRough = 0.62;
  } else if (theme.floor === 'tile_slate') {
    floorMap = makeSlateBenchTex('#607288', 3, 3);
    floorRough = 0.48;
  } else if (theme.floor === 'slate') {
    floorMap = makeSlateBenchTex('#3f5573', 3, 3);
    floorRough = 0.44;
  } else {
    floorMap = makeSlateBenchTex('#4c8d7c', 3, 3);
    floorRough = 0.55;
  }
  const floorMat = new THREE.MeshStandardMaterial({
    map: floorMap,
    roughness: floorRough,
    metalness: 0.08,
  });
  const floor = new THREE.Mesh(new THREE.BoxGeometry(22, 0.5, 16), floorMat);
  floor.position.set(0, -0.25, 0);
  floor.receiveShadow = true;
  scene.add(floor);

  // Textured studio backdrop wall (never dark void!).
  const wallTex =
    theme.floor === 'tile_slate'
      ? makeTileBacksplashTex('#eef7fc', '#d5e9f7', '#89adc7', 4, 2)
      : makeCycloramaTexture(theme.wallTop, theme.wallMid, theme.wallBot, theme.accent);
  const wallMat = new THREE.MeshStandardMaterial({
    map: wallTex,
    roughness: 0.72,
    metalness: 0.04,
  });
  const backWall = new THREE.Mesh(new THREE.CylinderGeometry(12.5, 12.5, 18, 40, 1, true, Math.PI * 0.55, Math.PI * 0.9), wallMat);
  backWall.material.side = THREE.BackSide;
  backWall.position.set(0, 7.5, 1.5);
  scene.add(backWall);

  // Subtle decorative horizontal studio trim rail behind bench.
  const trim = new THREE.Mesh(
    new THREE.BoxGeometry(24, 0.16, 0.35),
    new THREE.MeshStandardMaterial({ color: theme.accent, roughness: 0.35, metalness: 0.2 })
  );
  trim.position.set(0, 0.08, -4.6);
  scene.add(trim);

  return { scene, theme, key, fill, rim, hemi, floor, backWall, wallMat, floorMat };
}

export function smoothstep(a, b, x) {
  const t = Math.max(0, Math.min(1, (x - a) / Math.max(1e-6, b - a)));
  return t * t * (3 - 2 * t);
}

export function easeOutCubic(x) {
  const t = Math.max(0, Math.min(1, x));
  return 1 - Math.pow(1 - t, 3);
}

export function easeInOutCubic(x) {
  const t = Math.max(0, Math.min(1, x));
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

export function evalCameraRig(camera, shots, t) {
  let active = shots[0];
  let idx = 0;
  for (let i = 0; i < shots.length; i++) {
    if (t >= shots[i].t0 && t < shots[i].t1) {
      active = shots[i];
      idx = i;
      break;
    }
    if (t >= shots[shots.length - 1].t1) {
      active = shots[shots.length - 1];
      idx = shots.length - 1;
    }
  }
  const u = Math.max(0, Math.min(1, (t - active.t0) / Math.max(1e-5, active.t1 - active.t0)));
  const e = active.ease === 'linear' ? u : easeInOutCubic(u);
  const px = active.pos0[0] + (active.pos1[0] - active.pos0[0]) * e;
  const py = active.pos0[1] + (active.pos1[1] - active.pos0[1]) * e;
  const pz = active.pos0[2] + (active.pos1[2] - active.pos0[2]) * e;
  const lx = active.look0[0] + (active.look1[0] - active.look0[0]) * e;
  const ly = active.look0[1] + (active.look1[1] - active.look0[1]) * e;
  const lz = active.look0[2] + (active.look1[2] - active.look0[2]) * e;
  camera.position.set(px, py, pz);
  if (active.fov0 && active.fov1) {
    camera.fov = active.fov0 + (active.fov1 - active.fov0) * e;
    camera.updateProjectionMatrix();
  }
  camera.lookAt(lx, ly, lz);
  return { index: idx, shot: active, localU: u };
}

export function project3DToStage(worldVec, camera, stageW = 1080, stageH = 1920) {
  const v = worldVec.clone().project(camera);
  return {
    x: (v.x * 0.5 + 0.5) * stageW,
    y: (-v.y * 0.5 + 0.5) * stageH,
    visible: v.z >= -1 && v.z <= 1,
  };
}

function drawRoundedRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

export function drawKineticHeaderAndCaptions(ctx, t, dur, state, opts = {}) {
  const {
    headline = '',
    subBadge = '',
    accent = '#ff6b2b',
    darkText = false,
    shotIndex = 0,
    totalShots = 6,
  } = opts;

  ctx.save();
  ctx.direction = 'rtl';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';

  // Top progress rail (ultra clean, shows story velocity).
  const prog = Math.max(0, Math.min(1, t / Math.max(0.01, dur)));
  ctx.fillStyle = darkText ? 'rgba(15,23,42,0.16)' : 'rgba(255,255,255,0.22)';
  ctx.fillRect(60, 48, 960, 8);
  ctx.fillStyle = accent;
  ctx.fillRect(60, 48, 960 * prog, 8);

  // Clean punchy top headline pill (max 4-5 words!).
  if (headline) {
    ctx.font = '800 58px "CairoLocal"';
    const hw = Math.min(940, ctx.measureText(headline).width + 86);
    const hx = (1080 - hw) / 2;
    const hy = 98;
    ctx.fillStyle = darkText ? 'rgba(255,255,255,0.92)' : 'rgba(12,18,32,0.78)';
    ctx.shadowColor = 'rgba(0,0,0,0.18)';
    ctx.shadowBlur = 22;
    ctx.shadowOffsetY = 8;
    drawRoundedRect(ctx, hx, hy, hw, 102, 26);
    ctx.fill();
    ctx.shadowColor = 'transparent';
    ctx.lineWidth = 4;
    ctx.strokeStyle = accent;
    ctx.stroke();

    ctx.fillStyle = darkText ? '#0f172a' : '#ffffff';
    ctx.fillText(headline, 540, hy + 52);
  }

  // Optional tiny floating micro-tag (max 2-3 words, NEVER cluttered stat cards).
  if (subBadge) {
    ctx.font = '700 32px "CairoLocal"';
    const bw = Math.min(540, ctx.measureText(subBadge).width + 52);
    const bx = (1080 - bw) / 2;
    const by = 222;
    ctx.fillStyle = accent;
    drawRoundedRect(ctx, bx, by, bw, 56, 28);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.fillText(subBadge, 540, by + 29);
  }

  // Bottom RTL word-highlight karaoke pill (strictly driven by cues_karaoke.json).
  const cues = state.cues || [];
  const activeCue = cues.find((c) => t >= c.start && t <= c.end + 0.08);
  if (activeCue) {
    const words = Array.isArray(activeCue.words) && activeCue.words.length
      ? activeCue.words
      : String(activeCue.text || '').split(/\s+/).filter(Boolean).map((w) => ({ text: w, start: activeCue.start, end: activeCue.end }));
    const yBase = 1560;
    ctx.font = '800 50px "CairoLocal"';
    const totalText = words.map((w) => w.text).join(' ');
    const pillW = Math.min(960, ctx.measureText(totalText).width + 88);
    ctx.fillStyle = 'rgba(11, 18, 32, 0.86)';
    drawRoundedRect(ctx, (1080 - pillW) / 2, yBase - 54, pillW, 108, 28);
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = 'rgba(255,255,255,0.22)';
    ctx.stroke();

    // Draw words RTL manually with exact spacing so active word pops in accent color.
    const widths = words.map((w) => ctx.measureText(w.text).width);
    const spaceW = ctx.measureText(' ').width + 6;
    const sumW = widths.reduce((a, b) => a + b, 0) + spaceW * Math.max(0, words.length - 1);
    let cursorX = 540 + sumW / 2;
    ctx.textAlign = 'right';
    words.forEach((w, wi) => {
      const isActive = t >= w.start - 0.04 && t <= w.end + 0.08;
      if (isActive) {
        ctx.fillStyle = accent;
        drawRoundedRect(ctx, cursorX - widths[wi] - 12, yBase - 34, widths[wi] + 24, 68, 14);
        ctx.fill();
        ctx.fillStyle = '#ffffff';
      } else {
        ctx.fillStyle = '#f8fafc';
      }
      ctx.fillText(w.text, cursorX, yBase + 2);
      cursorX -= widths[wi] + spaceW;
    });
  } else if (state.previewCaption) {
    // Stills-only preview caption pill (so contact sheets show exact final phone framing).
    const cap = state.previewCaption;
    ctx.font = '800 46px "CairoLocal"';
    const pw = Math.min(940, ctx.measureText(cap).width + 78);
    ctx.fillStyle = 'rgba(11, 18, 32, 0.84)';
    drawRoundedRect(ctx, (1080 - pw) / 2, 1510, pw, 98, 24);
    ctx.fill();
    ctx.fillStyle = '#f8fafc';
    ctx.fillText(cap, 540, 1560);
  }

  // Subtle shot indicator dots bottom corner.
  const dotSpacing = 28;
  const startX = 540 - ((totalShots - 1) * dotSpacing) / 2;
  for (let i = 0; i < totalShots; i++) {
    ctx.beginPath();
    ctx.arc(startX + i * dotSpacing, 1715, i === shotIndex ? 8 : 5, 0, Math.PI * 2);
    ctx.fillStyle = i === shotIndex ? accent : (darkText ? 'rgba(15,23,42,0.28)' : 'rgba(255,255,255,0.35)');
    ctx.fill();
  }

  ctx.restore();
}
