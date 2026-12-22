// engine_core.js — Offline deterministic studio Canvas2D / 3D-projected motion engine
// Zero external dependencies, zero CDN calls. 1080x1920 vertical 9:16 safe-zone aware.

export const W = 1080;
export const H = 1920;
export const SAFE = {
  top: 205,
  bottom: 1510,
  left: 72,
  right: 956,      // clears right-side Reels/Shorts action buttons
  centerX: 514,    // visual center balanced inside safe area
  captionY: 1418,  // y = 73.8%, strictly inside y69-78% clear band
  stageTop: 380,
  stageBottom: 1300,
  stageCenterY: 840,
};

export const PALETTE = {
  bgDeep: "#070C17",
  bgMid: "#0E1729",
  bgGlowCool: "rgba(56, 189, 248, 0.18)",
  bgGlowWarm: "rgba(255, 118, 42, 0.22)",
  cyan: "#38BDF8",
  cyanBright: "#BAE6FD",
  iceWhite: "#F0F9FF",
  amber: "#F59E0B",
  gold: "#FACC15",
  hotOrange: "#FF7A29",
  hotRed: "#FF453A",
  emerald: "#10B981",
  emeraldBright: "#6EE7B7",
  steelLight: "#CBD5E1",
  steelMid: "#64748B",
  steelDark: "#1E293B",
  text: "#F8FAFC",
  textMuted: "#94A3B8",
};

// Deterministic PRNG (mulberry32) so every frame render is 100% reproducible.
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function clamp(v, lo = 0, hi = 1) {
  return Math.max(lo, Math.min(hi, v));
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / Math.max(1e-6, edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

export function easeOutCubic(t) {
  const u = 1 - clamp(t);
  return 1 - u * u * u;
}

export function easeInOutQuint(t) {
  const x = clamp(t);
  return x < 0.5 ? 16 * x * x * x * x * x : 1 - Math.pow(-2 * x + 2, 5) / 2;
}

export function easeOutBack(t, overshoot = 1.4) {
  const x = clamp(t);
  const c3 = overshoot + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + overshoot * Math.pow(x - 1, 2);
}

export function roundRectPath(ctx, x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

// Studio backdrop with continuous volumetric thermal waves & parallax technical grid.
export function drawStudioBackdrop(ctx, t, totalDur, warmBias = 0.5) {
  const baseGrad = ctx.createLinearGradient(0, 0, 0, H);
  baseGrad.addColorStop(0, "#050912");
  baseGrad.addColorStop(0.42, "#0B152A");
  baseGrad.addColorStop(0.75, "#0E1A33");
  baseGrad.addColorStop(1, "#05080F");
  ctx.fillStyle = baseGrad;
  ctx.fillRect(0, 0, W, H);

  // Cyclic ambient phase so t=0 and t=totalDur match perfectly!
  const phase = (t / Math.max(0.01, totalDur)) * Math.PI * 2;
  const cx1 = 260 + Math.sin(phase * 3) * 190;
  const cy1 = 680 + Math.cos(phase * 2) * 150;
  const coolGlow = ctx.createRadialGradient(cx1, cy1, 30, cx1, cy1, 860);
  coolGlow.addColorStop(0, `rgba(56, 189, 248, ${0.26 + 0.12 * (1 - warmBias)})`);
  coolGlow.addColorStop(0.5, `rgba(14, 116, 144, ${0.10 + 0.06 * (1 - warmBias)})`);
  coolGlow.addColorStop(1, "rgba(56, 189, 248, 0)");
  ctx.fillStyle = coolGlow;
  ctx.fillRect(0, 0, W, H);

  const cx2 = 810 - Math.sin(phase * 3) * 190;
  const cy2 = 960 + Math.sin(phase * 4) * 140;
  const warmGlow = ctx.createRadialGradient(cx2, cy2, 30, cx2, cy2, 840);
  warmGlow.addColorStop(0, `rgba(255, 118, 42, ${0.24 + 0.18 * warmBias})`);
  warmGlow.addColorStop(0.5, `rgba(194, 65, 12, ${0.10 + 0.08 * warmBias})`);
  warmGlow.addColorStop(1, "rgba(255, 69, 58, 0)");
  ctx.fillStyle = warmGlow;
  ctx.fillRect(0, 0, W, H);

  // Sweeping thermal convection energy bands (cyclic vertical drift = alive dark-studio aesthetic).
  ctx.save();
  for (let b = 0; b < 5; b++) {
    const bandY = ((b / 5) * H - (phase / (Math.PI * 2)) * H * 4) % H;
    const yy = bandY < 0 ? bandY + H : bandY;
    const bGrad = ctx.createLinearGradient(0, yy - 130, 0, yy + 130);
    const col = b % 2 === 0 ? "56, 189, 248" : "255, 138, 61";
    bGrad.addColorStop(0, `rgba(${col}, 0)`);
    bGrad.addColorStop(0.5, `rgba(${col}, 0.075)`);
    bGrad.addColorStop(1, `rgba(${col}, 0)`);
    ctx.fillStyle = bGrad;
    ctx.beginPath();
    ctx.moveTo(0, yy - 130);
    for (let x = 0; x <= W; x += 90) {
      ctx.lineTo(x, yy - 90 + Math.sin(phase * 6 + x * 0.008 + b * 1.3) * 42);
    }
    ctx.lineTo(W, yy + 130);
    for (let x = W; x >= 0; x -= 90) {
      ctx.lineTo(x, yy + 90 + Math.sin(phase * 6 + x * 0.008 + b * 1.3) * 42);
    }
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();

  // Parallax laboratory micro-grid (cyclic drift, crisp depth cues).
  ctx.save();
  ctx.strokeStyle = "rgba(148, 163, 184, 0.085)";
  ctx.lineWidth = 1.4;
  const step = 76;
  const ox = ((Math.sin(phase * 2) * 38) % step + step) % step;
  const oy = (((-phase / (Math.PI * 2)) * step * 16) % step + step) % step;
  ctx.beginPath();
  for (let x = -step + ox; x < W + step; x += step) {
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
  }
  for (let y = -step + oy; y < H + step; y += step) {
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
  }
  ctx.stroke();
  ctx.restore();

  // Ambient microscopic floating energy motes (deterministic, cyclic loop!).
  const rng = mulberry32(9001);
  ctx.save();
  for (let i = 0; i < 48; i++) {
    const bx = rng() * W;
    const by = rng() * H;
    const r = 2.0 + rng() * 4.2;
    const freqY = 2 + Math.floor(rng() * 4);
    const phi = rng() * Math.PI * 2;
    const px = bx + Math.sin(phase * (2 + (i % 3)) + phi) * (24 + rng() * 38);
    const rawY = (by - (phase / (Math.PI * 2)) * H * freqY) % H;
    const py = rawY < 0 ? rawY + H : rawY;
    const a = 0.16 + 0.28 * (0.5 + 0.5 * Math.sin(phase * 5 + phi));
    ctx.fillStyle = i % 3 === 0 ? `rgba(255, 196, 120, ${a})` : `rgba(186, 230, 253, ${a})`;
    ctx.beginPath();
    ctx.arc(px, py, r, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();
}

// Glassmorphism card with specular border & soft shadow.
export function drawGlassCard(ctx, x, y, w, h, opts = {}) {
  const {
    radius = 30,
    fill = "rgba(13, 22, 39, 0.72)",
    stroke = "rgba(148, 163, 184, 0.24)",
    strokeWidth = 2,
    glow = null,
    alpha = 1,
  } = opts;
  ctx.save();
  ctx.globalAlpha *= alpha;
  if (glow) {
    ctx.shadowColor = glow;
    ctx.shadowBlur = 32;
  } else {
    ctx.shadowColor = "rgba(0, 0, 0, 0.52)";
    ctx.shadowBlur = 28;
    ctx.shadowOffsetY = 12;
  }
  roundRectPath(ctx, x, y, w, h, radius);
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;

  // Inner top sheen highlight
  const sheen = ctx.createLinearGradient(x, y, x, y + h * 0.42);
  sheen.addColorStop(0, "rgba(255, 255, 255, 0.08)");
  sheen.addColorStop(1, "rgba(255, 255, 255, 0)");
  roundRectPath(ctx, x + 2, y + 2, w - 4, h * 0.42, radius);
  ctx.fillStyle = sheen;
  ctx.fill();

  roundRectPath(ctx, x, y, w, h, radius);
  ctx.lineWidth = strokeWidth;
  ctx.strokeStyle = stroke;
  ctx.stroke();
  ctx.restore();
}

// RTL Arabic text helper with crisp Cairo Bold font and optional shadow.
export function drawArabicText(ctx, text, x, y, opts = {}) {
  const {
    size = 48,
    weight = 800,
    color = PALETTE.text,
    align = "center",
    baseline = "middle",
    shadow = true,
    alpha = 1,
    maxWidth = null,
  } = opts;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.direction = "rtl";
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.font = `${weight} ${size}px "CairoLocal", "Noto Sans Arabic", sans-serif`;
  if (shadow) {
    ctx.shadowColor = "rgba(0, 0, 0, 0.72)";
    ctx.shadowBlur = 12;
    ctx.shadowOffsetY = 4;
  }
  ctx.fillStyle = color;
  if (maxWidth) {
    ctx.fillText(text, x, y, maxWidth);
  } else {
    ctx.fillText(text, x, y);
  }
  ctx.restore();
}

// Crisp pill badge with RTL Arabic text.
export function drawPillBadge(ctx, text, cx, cy, opts = {}) {
  const {
    size = 38,
    weight = 800,
    bg = "rgba(15, 23, 42, 0.88)",
    border = PALETTE.cyan,
    color = PALETTE.text,
    padX = 36,
    padY = 18,
    scale = 1,
    alpha = 1,
    glow = null,
  } = opts;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.translate(cx, cy);
  ctx.scale(scale, scale);
  ctx.direction = "rtl";
  ctx.font = `${weight} ${size}px "CairoLocal", "Noto Sans Arabic", sans-serif`;
  const metrics = ctx.measureText(text);
  const bw = Math.min(W - 140, metrics.width + padX * 2);
  const bh = size * 1.38 + padY;
  if (glow) {
    ctx.shadowColor = glow;
    ctx.shadowBlur = 26;
  } else {
    ctx.shadowColor = "rgba(0,0,0,0.55)";
    ctx.shadowBlur = 20;
    ctx.shadowOffsetY = 8;
  }
  roundRectPath(ctx, -bw / 2, -bh / 2, bw, bh, bh / 2);
  ctx.fillStyle = bg;
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;
  ctx.lineWidth = 2.6;
  ctx.strokeStyle = border;
  ctx.stroke();

  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillStyle = color;
  ctx.fillText(text, 0, 2);
  ctx.restore();
}

// Glossy 3D water droplet with capillary surface wobble, warm bottom bounce, specular key-light.
export function drawDroplet3D(ctx, cx, cy, rx, ry, t, opts = {}) {
  const {
    wobbleAmp = 0.045,
    wobbleFreq = 5.2,
    heatBounce = 0.8,
    alpha = 1,
    phase = 0,
    squash = 1,
  } = opts;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.translate(cx, cy);
  const sX = 1 / Math.sqrt(Math.max(0.5, squash));
  const sY = squash;
  ctx.scale(sX, sY);

  // Build smooth organic wobble contour using harmonic Fourier lobes.
  const pts = 48;
  ctx.beginPath();
  for (let i = 0; i <= pts; i++) {
    const a = (i / pts) * Math.PI * 2;
    const wob =
      1 +
      wobbleAmp * Math.sin(a * 2 + t * wobbleFreq + phase) +
      wobbleAmp * 0.55 * Math.cos(a * 3 - t * wobbleFreq * 1.35 + phase);
    // Flatten underside slightly from vapor cushion pressure.
    const flatY = Math.sin(a) > 0.25 ? 0.88 : 1.04;
    const px = Math.cos(a) * rx * wob;
    const py = Math.sin(a) * ry * wob * flatY;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.closePath();

  // Outer cool glow aura
  ctx.save();
  ctx.shadowColor = "rgba(56, 189, 248, 0.55)";
  ctx.shadowBlur = 32;
  const bodyGrad = ctx.createRadialGradient(-rx * 0.30, -ry * 0.34, rx * 0.08, 0, 0, Math.max(rx, ry) * 1.15);
  bodyGrad.addColorStop(0, "#FFFFFF");
  bodyGrad.addColorStop(0.24, "#CFFAFE");
  bodyGrad.addColorStop(0.56, "#38BDF8");
  bodyGrad.addColorStop(0.84, "#0284C7");
  bodyGrad.addColorStop(1, "#0C4A6E");
  ctx.fillStyle = bodyGrad;
  ctx.fill();
  ctx.restore();

  // Clip interior for warm bottom bounce light & glossy specular reflections.
  ctx.save();
  ctx.clip();
  // Warm thermal bounce from heated stainless steel below.
  const bounce = ctx.createLinearGradient(0, ry * 0.1, 0, ry);
  bounce.addColorStop(0, "rgba(255, 140, 42, 0)");
  bounce.addColorStop(1, `rgba(255, 128, 38, ${0.42 * heatBounce})`);
  ctx.fillStyle = bounce;
  ctx.fillRect(-rx * 1.5, -ry * 1.5, rx * 3, ry * 3);

  // Soft internal caustic arc
  ctx.strokeStyle = "rgba(224, 247, 255, 0.45)";
  ctx.lineWidth = Math.max(2, rx * 0.08);
  ctx.beginPath();
  ctx.arc(rx * 0.1, ry * 0.18, rx * 0.62, Math.PI * 0.12, Math.PI * 0.65);
  ctx.stroke();

  // Crisp studio key-light specular pill (top-left)
  ctx.save();
  ctx.translate(-rx * 0.33, -ry * 0.34);
  ctx.rotate(-0.55);
  ctx.fillStyle = "rgba(255, 255, 255, 0.92)";
  ctx.beginPath();
  ctx.ellipse(0, 0, rx * 0.24, ry * 0.11, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Secondary micro specular glint
  ctx.fillStyle = "rgba(255, 255, 255, 0.78)";
  ctx.beginPath();
  ctx.arc(-rx * 0.10, -ry * 0.50, Math.max(3, rx * 0.055), 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Rim light outline
  ctx.lineWidth = 2.2;
  ctx.strokeStyle = "rgba(224, 247, 255, 0.72)";
  ctx.stroke();
  ctx.restore();
}

// Brushed stainless-steel hot pan surface in isometric/3D perspective.
export function drawPanSurface(ctx, cx, cy, rx, ry, tempC, t, opts = {}) {
  const { highlight = 0, labelTemp = null, phase = 0 } = opts;
  const hotness = clamp((tempC - 90) / 140, 0, 1);
  ctx.save();

  // Ambient thermal glow underneath pan.
  const heatGlow = ctx.createRadialGradient(cx, cy + 16, rx * 0.15, cx, cy + 20, rx * 1.18);
  heatGlow.addColorStop(
    0,
    hotness > 0.5
      ? `rgba(255, 92, 34, ${0.42 + 0.10 * Math.sin(t * 4 + phase)})`
      : `rgba(245, 158, 11, ${0.22 + 0.05 * Math.sin(t * 2 + phase)})`
  );
  heatGlow.addColorStop(1, "rgba(255, 69, 58, 0)");
  ctx.fillStyle = heatGlow;
  ctx.beginPath();
  ctx.ellipse(cx, cy + 28, rx * 1.25, ry * 1.9, 0, 0, Math.PI * 2);
  ctx.fill();

  // Metallic thick pan rim wall (3D extrusion)
  const rimH = Math.max(24, ry * 0.42);
  const sideGrad = ctx.createLinearGradient(cx - rx, cy, cx + rx, cy);
  sideGrad.addColorStop(0, "#1E293B");
  sideGrad.addColorStop(0.25, "#64748B");
  sideGrad.addColorStop(0.55, "#334155");
  sideGrad.addColorStop(0.82, "#94A3B8");
  sideGrad.addColorStop(1, "#0F172A");
  ctx.fillStyle = sideGrad;
  ctx.beginPath();
  ctx.ellipse(cx, cy + rimH, rx, ry, 0, 0, Math.PI);
  ctx.lineTo(cx - rx, cy);
  ctx.ellipse(cx, cy, rx, ry, 0, Math.PI, 0, true);
  ctx.closePath();
  ctx.fill();

  // Top stainless surface disc with radial brushed sheen + subtle heat tint
  const topGrad = ctx.createRadialGradient(cx - rx * 0.25, cy - ry * 0.25, 10, cx, cy, rx);
  topGrad.addColorStop(0, hotness > 0.6 ? "#9CA3AF" : "#CBD5E1");
  topGrad.addColorStop(0.55, hotness > 0.6 ? "#6B5E58" : "#64748B");
  topGrad.addColorStop(1, hotness > 0.6 ? "#3F2620" : "#1E293B");
  ctx.fillStyle = topGrad;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.fill();

  // Brushed concentric rings
  ctx.strokeStyle = "rgba(255,255,255,0.08)";
  ctx.lineWidth = 1.2;
  for (let k = 0.35; k <= 0.85; k += 0.22) {
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx * k, ry * k, 0, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Rim highlight
  ctx.lineWidth = 3 + highlight * 2;
  ctx.strokeStyle =
    hotness > 0.6
      ? `rgba(255, 140, 66, ${0.72 + highlight * 0.25})`
      : `rgba(148, 163, 184, ${0.65 + highlight * 0.25})`;
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.stroke();

  // Temperature readout badge below pan rim.
  if (labelTemp) {
    const col = hotness > 0.6 ? "#FF8C42" : "#FBBF24";
    drawPillBadge(ctx, labelTemp, cx, cy + rimH + 54, {
      size: 38,
      color: col,
      bg: "rgba(10, 15, 28, 0.90)",
      border: col,
      padX: 28,
      padY: 12,
    });
  }
  ctx.restore();
}

// Live circular timer ring showing seconds elapsing (3s vs 60s).
export function drawTimerRing(ctx, cx, cy, radius, progress, labelTop, labelSub, color) {
  ctx.save();
  ctx.shadowColor = color;
  ctx.shadowBlur = 22;
  ctx.fillStyle = "rgba(7, 12, 23, 0.90)";
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.shadowBlur = 0;

  ctx.strokeStyle = "rgba(148, 163, 184, 0.24)";
  ctx.lineWidth = 11;
  ctx.beginPath();
  ctx.arc(cx, cy, radius - 8, 0, Math.PI * 2);
  ctx.stroke();

  ctx.strokeStyle = color;
  ctx.lineCap = "round";
  ctx.lineWidth = 11;
  ctx.beginPath();
  ctx.arc(cx, cy, radius - 8, -Math.PI / 2, -Math.PI / 2 + clamp(progress) * Math.PI * 2);
  ctx.stroke();

  drawArabicText(ctx, labelTop, cx, cy - 12, { size: 32, color, shadow: false, maxWidth: radius * 1.48 });
  if (labelSub) {
    drawArabicText(ctx, labelSub, cx, cy + 28, { size: 22, weight: 700, color: PALETTE.textMuted, shadow: false, maxWidth: radius * 1.42 });
  }
  ctx.restore();
}

// Synchronized RTL Arabic Karaoke Caption renderer strictly inside clear band y=73.8%.
export function drawKaraokeCaption(ctx, t, cues) {
  if (!cues || !cues.length) return;
  let active = null;
  for (let i = 0; i < cues.length; i++) {
    const c = cues[i];
    if (t >= c.start - 0.04 && t <= c.end + 0.05) {
      active = c;
      break;
    }
  }
  if (!active) return;
  const words = (active.words && active.words.length)
    ? active.words
    : active.text.split(/\s+/).map((w) => ({ text: w, start: active.start, end: active.end }));

  // Determine live active word index from spoken timestamps.
  let actIdx = 0;
  for (let i = 0; i < words.length; i++) {
    if (t >= words[i].start - 0.03) actIdx = i;
  }

  ctx.save();
  const fontSize = 52;
  ctx.font = `800 ${fontSize}px "CairoLocal", "Noto Sans Arabic", sans-serif`;
  ctx.direction = "rtl";
  const gap = 24;
  const widths = words.map((w) => ctx.measureText(w.text).width);
  const totalW = widths.reduce((a, b) => a + b, 0) + gap * Math.max(0, words.length - 1);
  const padX = 40;
  const pillW = Math.min(W - 140, totalW + padX * 2);
  const pillH = 98;
  const px = SAFE.centerX - pillW / 2;
  const py = SAFE.captionY - pillH / 2;

  // Fade/pop smoothly on cue entry.
  const entry = smoothstep(active.start - 0.04, active.start + 0.10, t);
  ctx.globalAlpha = 0.85 + 0.15 * entry;

  ctx.shadowColor = "rgba(0, 0, 0, 0.70)";
  ctx.shadowBlur = 24;
  ctx.shadowOffsetY = 8;
  roundRectPath(ctx, px, py, pillW, pillH, 28);
  ctx.fillStyle = "rgba(6, 11, 22, 0.88)";
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;
  ctx.lineWidth = 2.4;
  ctx.strokeStyle = "rgba(56, 189, 248, 0.42)";
  ctx.stroke();

  // Draw RTL: word 0 on the right, advancing leftwards.
  let cursorRight = SAFE.centerX + totalW / 2;
  const textY = SAFE.captionY + 2;
  for (let i = 0; i < words.length; i++) {
    const ww = widths[i];
    const wCenter = cursorRight - ww / 2;
    const isAct = i === actIdx;
    if (isAct) {
      roundRectPath(ctx, wCenter - ww / 2 - 12, py + 12, ww + 24, pillH - 24, 18);
      ctx.fillStyle = "rgba(250, 204, 21, 0.22)";
      ctx.fill();
      ctx.strokeStyle = "rgba(250, 204, 21, 0.85)";
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = isAct ? PALETTE.gold : PALETTE.text;
    ctx.fillText(words[i].text, wCenter, textY);
    cursorRight -= ww + gap;
  }
  ctx.restore();
}

// Top progress bar sitting safely above title badge.
export function drawTopProgressBar(ctx, progress) {
  const x = SAFE.left;
  const y = 186;
  const w = SAFE.right - SAFE.left;
  ctx.save();
  roundRectPath(ctx, x, y, w, 6, 3);
  ctx.fillStyle = "rgba(148, 163, 184, 0.22)";
  ctx.fill();
  const pw = Math.max(12, w * clamp(progress));
  const grad = ctx.createLinearGradient(x, y, x + w, y);
  grad.addColorStop(0, PALETTE.cyan);
  grad.addColorStop(1, PALETTE.gold);
  roundRectPath(ctx, x, y, pw, 6, 3);
  ctx.fillStyle = grad;
  ctx.fill();
  ctx.restore();
}
