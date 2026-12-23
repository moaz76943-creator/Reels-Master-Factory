/**
 * T04 — Vibrant Editorial Layered Storytelling Template (Kurzgesagt / Vox inspired).
 * Fast native 1080x1920 Canvas2D engine with 6 completely distinct colorful chapters,
 * tactile paper grain, spring physics, architectural depth shadows, and bold Arabic text.
 * Starter story: Why does a stone arch hold tons without a single drop of cement?
 */
let grainCanvas = null;

function ensureGrain() {
  if (grainCanvas) return grainCanvas;
  grainCanvas = document.createElement('canvas');
  grainCanvas.width = 256;
  grainCanvas.height = 256;
  const g = grainCanvas.getContext('2d');
  const img = g.createImageData(256, 256);
  let s = 1337;
  for (let i = 0; i < img.data.length; i += 4) {
    s = (s * 1664525 + 1013904223) >>> 0;
    const v = 120 + ((s >>> 24) % 36);
    img.data[i] = v;
    img.data[i + 1] = v;
    img.data[i + 2] = v;
    img.data[i + 3] = 16;
  }
  g.putImageData(img, 0, 0);
  return grainCanvas;
}

function clamp01(x) { return Math.max(0, Math.min(1, x)); }
function easeOutBack(x) {
  const t = clamp01(x);
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
}
function easeOutCubic(x) { return 1 - Math.pow(1 - clamp01(x), 3); }

function rr(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function drawStoneBlock(ctx, x, y, w, h, fill, stroke, rot = 0) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.fillStyle = 'rgba(0,0,0,0.16)';
  rr(ctx, -w / 2 + 8, -h / 2 + 12, w, h, 14);
  ctx.fill();
  ctx.fillStyle = fill;
  rr(ctx, -w / 2, -h / 2, w, h, 14);
  ctx.fill();
  ctx.lineWidth = 5;
  ctx.strokeStyle = stroke;
  ctx.stroke();
  // Specular top bevel highlight.
  ctx.fillStyle = 'rgba(255,255,255,0.28)';
  rr(ctx, -w / 2 + 10, -h / 2 + 8, w - 20, 14, 7);
  ctx.fill();
  ctx.restore();
}

function drawArchWedge(ctx, cx, cy, rIn, rOut, a0, a1, fill, stroke, offset = 0) {
  const am = 0.5 * (a0 + a1);
  ctx.save();
  ctx.translate(cx + Math.cos(am) * offset, cy + Math.sin(am) * offset);
  ctx.beginPath();
  ctx.arc(0, 0, rOut, a0, a1);
  ctx.arc(0, 0, rIn, a1, a0, true);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.lineWidth = 6;
  ctx.strokeStyle = stroke;
  ctx.stroke();
  // Inner crisp bevel arc.
  ctx.beginPath();
  ctx.arc(0, 0, rOut - 14, a0 + 0.04, a1 - 0.04);
  ctx.strokeStyle = 'rgba(255,255,255,0.34)';
  ctx.lineWidth = 8;
  ctx.stroke();
  ctx.restore();
}

function drawArrow(ctx, x0, y0, x1, y1, color, width = 18) {
  const ang = Math.atan2(y1 - y0, x1 - x0);
  const head = width * 2.1;
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1 - Math.cos(ang) * head * 0.55, y1 - Math.sin(ang) * head * 0.55);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x1 - Math.cos(ang - 0.52) * head, y1 - Math.sin(ang - 0.52) * head);
  ctx.lineTo(x1 - Math.cos(ang + 0.52) * head, y1 - Math.sin(ang + 0.52) * head);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function drawDecorGridAndShapes(ctx, bgA, bgB, orbColor, gridColor, t) {
  const g = ctx.createLinearGradient(0, 0, 0, 1920);
  g.addColorStop(0, bgA);
  g.addColorStop(1, bgB);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 1080, 1920);

  // Parallax geometric studio circles for visual richness.
  ctx.save();
  ctx.fillStyle = orbColor;
  ctx.beginPath();
  ctx.arc(170 + Math.sin(t * 0.7) * 24, 420, 260, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(920 - Math.cos(t * 0.6) * 28, 1280, 310, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Architectural blueprint grid.
  ctx.save();
  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 2;
  for (let x = 0; x <= 1080; x += 90) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 1920); ctx.stroke();
  }
  for (let y = 0; y <= 1920; y += 90) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1080, y); ctx.stroke();
  }
  ctx.restore();
}

export async function init() {
  ensureGrain();
}

export function render(ctx, t, dur, state) {
  const bp = state.blueprint || {};
  const f = dur / 34.0;
  const bounds = [0, 5.2 * f, 10.8 * f, 16.5 * f, 22.8 * f, 28.6 * f, dur + 1];
  let idx = 0;
  for (let i = 0; i < 6; i++) {
    if (t >= bounds[i] && t < bounds[i + 1]) { idx = i; break; }
  }
  const u = clamp01((t - bounds[idx]) / Math.max(0.01, bounds[idx + 1] - bounds[idx]));
  const shotMeta = (bp.shots || [
    { headline: 'كيف ما يطيح؟', badge: 'بلا نقطة إسمنت', accent: '#f97316', dark: false },
    { headline: 'العارضة المستقيمة تنكسر', badge: 'خطر بالمنتصف', accent: '#ef4444', dark: true },
    { headline: 'رتّبها بشكل قوس!', badge: 'حيلة قديمة ذكية', accent: '#06b6d4', dark: true },
    { headline: 'حجر الوسط يضغطهم', badge: 'حجر المفتاح', accent: '#fbbf24', dark: false },
    { headline: 'الوزن يروح للأجناب', badge: 'قوة الضغط', accent: '#10b981', dark: false },
    { headline: 'أقوى كلما ثقل!', badge: 'توازن عبقري', accent: '#ff6b2b', dark: false },
  ])[idx];

  // Distinct rich color worlds per shot (eliminates visual fatigue & repetition!).
  if (idx === 0) {
    // Chapter 0: Warm cream desert stone studio with monumental assembled arch + heavy load block.
    drawDecorGridAndShapes(ctx, '#fff3dc', '#f6c88a', 'rgba(249,115,22,0.16)', 'rgba(120,72,22,0.08)', t);
    // Floor plinth.
    drawStoneBlock(ctx, 540, 1260, 880, 120, '#8d5524', '#3f230e');
    // Left & right support pillars.
    drawStoneBlock(ctx, 185, 1020, 150, 380, '#d97706', '#451a03');
    drawStoneBlock(ctx, 895, 1020, 150, 380, '#d97706', '#451a03');
    // 7 arch stones.
    const cols = ['#f59e0b', '#fbbf24', '#f97316', '#ef4444', '#f97316', '#fbbf24', '#f59e0b'];
    for (let i = 0; i < 7; i++) {
      const a0 = Math.PI + (i / 7) * Math.PI + 0.02;
      const a1 = Math.PI + ((i + 1) / 7) * Math.PI - 0.02;
      const drop = i === 3 ? Math.sin(t * 3.0) * 6 : 0;
      drawArchWedge(ctx, 540, 840, 260, 415, a0, a1, cols[i], '#3b1d0a', drop);
    }
    // Dropping heavy weight icon block on top to create instant silent hook!
    const wy = 340 + easeOutBack(u * 1.4) * 90 + Math.sin(t * 5) * 4;
    drawStoneBlock(ctx, 540, wy, 230, 120, '#334155', '#0f172a');
    ctx.font = '800 44px "CairoLocal"';
    ctx.fillStyle = '#fef08a';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('أطنان!', 540, wy + 2);
  } else if (idx === 1) {
    // Chapter 1: Deep cobalt blueprint where flat beam bends and snaps!
    drawDecorGridAndShapes(ctx, '#12335e', '#1e4e8c', 'rgba(56,189,248,0.18)', 'rgba(186,230,253,0.12)', t);
    drawStoneBlock(ctx, 185, 1110, 150, 380, '#cbd5e1', '#0f172a');
    drawStoneBlock(ctx, 895, 1110, 150, 380, '#cbd5e1', '#0f172a');
    const bend = easeOutCubic(Math.min(1, u * 1.3));
    const snap = u > 0.45 ? (u - 0.45) * 1.6 : 0;
    // Left half breaking down.
    drawStoneBlock(ctx, 360, 895 + snap * 90, 380, 96, '#ef4444', '#450a0a', bend * 0.14 + snap * 0.35);
    // Right half breaking down.
    drawStoneBlock(ctx, 720, 895 + snap * 90, 380, 96, '#ef4444', '#450a0a', -bend * 0.14 - snap * 0.35);
    // Heavy downward force arrow.
    drawArrow(ctx, 540, 480 + bend * 80, 540, 770 + snap * 90, '#fbbf24', 28);
    // Crack zigzag sparkles.
    if (u > 0.4) {
      ctx.strokeStyle = '#fef08a';
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.moveTo(540, 780); ctx.lineTo(505, 860); ctx.lineTo(565, 920); ctx.lineTo(525, 1000);
      ctx.stroke();
    }
  } else if (idx === 2) {
    // Chapter 2: Crisp deep teal radial assembly!
    drawDecorGridAndShapes(ctx, '#0f5c6e', '#0891b2', 'rgba(103,232,249,0.2)', 'rgba(207,250,254,0.12)', t);
    drawStoneBlock(ctx, 185, 1080, 150, 380, '#f1f5f9', '#0f172a');
    drawStoneBlock(ctx, 895, 1080, 150, 380, '#f1f5f9', '#0f172a');
    const cols = ['#38bdf8', '#2dd4bf', '#34d399', '#fbbf24', '#34d399', '#2dd4bf', '#38bdf8'];
    for (let i = 0; i < 7; i++) {
      const a0 = Math.PI + (i / 7) * Math.PI + 0.025;
      const a1 = Math.PI + ((i + 1) / 7) * Math.PI - 0.025;
      const enter = easeOutBack(Math.min(1, u * 1.4 - Math.abs(i - 3) * 0.14));
      const off = (1 - enter) * 280;
      drawArchWedge(ctx, 540, 895, 250, 405, a0, a1, cols[i], '#082f49', off);
    }
    // Blueprint compass circle guide.
    ctx.save();
    ctx.strokeStyle = 'rgba(255,255,255,0.45)';
    ctx.setLineDash([18, 16]);
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(540, 895, 250, Math.PI, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  } else if (idx === 3) {
    // Chapter 3: Bright coral-peach macro zoom on the Keystone wedge locking neighbors!
    drawDecorGridAndShapes(ctx, '#ffeadb', '#ffba92', 'rgba(239,68,68,0.16)', 'rgba(153,27,27,0.08)', t);
    const lock = easeOutBack(Math.min(1, u * 1.45));
    const keyY = 480 + lock * 235;
    // Giant side neighbor wedges hugging tightly.
    drawArchWedge(ctx, 540, 1280, 430, 740, Math.PI * 1.32, Math.PI * 1.455, '#fb923c', '#431407', 0);
    drawArchWedge(ctx, 540, 1280, 430, 740, Math.PI * 1.545, Math.PI * 1.68, '#fb923c', '#431407', 0);
    // Hero golden keystone dropping into exact slot!
    ctx.save();
    ctx.translate(540, keyY);
    ctx.beginPath();
    ctx.moveTo(-148, -170); ctx.lineTo(148, -170); ctx.lineTo(98, 145); ctx.lineTo(-98, 145);
    ctx.closePath();
    ctx.fillStyle = '#fbbf24';
    ctx.fill();
    ctx.lineWidth = 9;
    ctx.strokeStyle = '#78350f';
    ctx.stroke();
    ctx.font = '800 32px "CairoLocal"';
    ctx.fillStyle = '#451a03';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('حجر المفتاح', 0, -24);
    ctx.restore();
    // Side compression arrows reacting to keystone drop.
    const push = 20 * Math.sin(t * 6.0);
    drawArrow(ctx, 390 + push, 710, 180 + push, 790, '#0284c7', 24);
    drawArrow(ctx, 690 - push, 710, 900 - push, 790, '#0284c7', 24);
  } else if (idx === 4) {
    // Chapter 4: Sunlit mint/emerald force-flow diagram showing loads diving cleanly into pillars!
    drawDecorGridAndShapes(ctx, '#e2fcf3', '#8be5c8', 'rgba(16,185,129,0.2)', 'rgba(6,95,70,0.09)', t);
    drawStoneBlock(ctx, 185, 1140, 165, 420, '#065f46', '#022c22');
    drawStoneBlock(ctx, 895, 1140, 165, 420, '#065f46', '#022c22');
    const cols = ['#10b981', '#34d399', '#6ee7b7', '#fbbf24', '#6ee7b7', '#34d399', '#10b981'];
    for (let i = 0; i < 7; i++) {
      const a0 = Math.PI + (i / 7) * Math.PI + 0.02;
      const a1 = Math.PI + ((i + 1) / 7) * Math.PI - 0.02;
      drawArchWedge(ctx, 540, 930, 265, 425, a0, a1, cols[i], '#022c22', 0);
    }
    // Animated glowing force curve flowing left & right down into the ground.
    const prog = (t * 0.9) % 1.0;
    for (const dir of [-1, 1]) {
      ctx.save();
      ctx.strokeStyle = '#ef4444';
      ctx.lineWidth = 18;
      ctx.lineCap = 'round';
      ctx.setLineDash([42, 26]);
      ctx.lineDashOffset = -prog * 140;
      ctx.beginPath();
      ctx.arc(540, 930, 345, Math.PI * 1.5, dir < 0 ? Math.PI : Math.PI * 2, dir < 0);
      ctx.lineTo(dir < 0 ? 195 : 885, 1320);
      ctx.stroke();
      ctx.restore();
    }
    // Top load blocks pulsing gently.
    for (const bx of [370, 540, 710]) {
      drawStoneBlock(ctx, bx, 455 + Math.sin(t * 4 + bx) * 6, 130, 88, '#f97316', '#431407');
    }
  } else {
    // Chapter 5: Crisp celebratory golden-amber loop returning to shot 0 geometry!
    drawDecorGridAndShapes(ctx, '#fff3dc', '#f6c88a', 'rgba(249,115,22,0.16)', 'rgba(120,72,22,0.08)', t);
    drawStoneBlock(ctx, 540, 1260, 880, 120, '#8d5524', '#3f230e');
    drawStoneBlock(ctx, 185, 1020, 150, 380, '#d97706', '#451a03');
    drawStoneBlock(ctx, 895, 1020, 150, 380, '#d97706', '#451a03');
    const cols = ['#f59e0b', '#fbbf24', '#f97316', '#ef4444', '#f97316', '#fbbf24', '#f59e0b'];
    for (let i = 0; i < 7; i++) {
      const a0 = Math.PI + (i / 7) * Math.PI + 0.02;
      const a1 = Math.PI + ((i + 1) / 7) * Math.PI - 0.02;
      drawArchWedge(ctx, 540, 840, 260, 415, a0, a1, cols[i], '#3b1d0a', 0);
    }
    // Stacking miniature bricks demonstrating "stronger under load"!
    const nBricks = Math.min(3, Math.floor(1 + u * 3));
    for (let k = 0; k < nBricks; k++) {
      drawStoneBlock(ctx, 540, 430 - k * 82, 230 - k * 24, 72, k === 2 ? '#10b981' : '#334155', '#0f172a');
    }
  }

  // Tactile paper grain overlay so illustration looks editorial & studio-crafted.
  const pat = ctx.createPattern(ensureGrain(), 'repeat');
  if (pat) {
    ctx.fillStyle = pat;
    ctx.fillRect(0, 0, 1080, 1920);
  }

  // Crisp Arabic Header + Progress + Karaoke Pill.
  ctx.save();
  ctx.direction = 'rtl';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';

  const prog = clamp01(t / Math.max(0.01, dur));
  ctx.fillStyle = shotMeta.dark ? 'rgba(255,255,255,0.22)' : 'rgba(15,23,42,0.14)';
  ctx.fillRect(60, 48, 960, 9);
  ctx.fillStyle = shotMeta.accent;
  ctx.fillRect(60, 48, 960 * prog, 9);

  // Bold editorial headline pill.
  ctx.font = '800 60px "CairoLocal"';
  const hw = Math.min(940, ctx.measureText(shotMeta.headline).width + 92);
  ctx.fillStyle = shotMeta.dark ? 'rgba(10,18,32,0.82)' : 'rgba(255,255,255,0.94)';
  ctx.shadowColor = 'rgba(0,0,0,0.15)';
  ctx.shadowBlur = 20;
  ctx.shadowOffsetY = 8;
  rr(ctx, (1080 - hw) / 2, 98, hw, 106, 28);
  ctx.fill();
  ctx.shadowColor = 'transparent';
  ctx.lineWidth = 5;
  ctx.strokeStyle = shotMeta.accent;
  ctx.stroke();
  ctx.fillStyle = shotMeta.dark ? '#ffffff' : '#0f172a';
  ctx.fillText(shotMeta.headline, 540, 152);

  // Tiny category pill.
  ctx.font = '700 32px "CairoLocal"';
  const bw = Math.min(520, ctx.measureText(shotMeta.badge).width + 52);
  ctx.fillStyle = shotMeta.accent;
  rr(ctx, (1080 - bw) / 2, 224, bw, 56, 28);
  ctx.fill();
  ctx.fillStyle = '#ffffff';
  ctx.fillText(shotMeta.badge, 540, 253);

  // Live karaoke captions.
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
    ctx.fillStyle = 'rgba(11, 18, 32, 0.88)';
    rr(ctx, (1080 - pillW) / 2, yBase - 54, pillW, 108, 28);
    ctx.fill();
    const widths = words.map((w) => ctx.measureText(w.text).width);
    const spaceW = ctx.measureText(' ').width + 6;
    const sumW = widths.reduce((a, b) => a + b, 0) + spaceW * Math.max(0, words.length - 1);
    let cursorX = 540 + sumW / 2;
    ctx.textAlign = 'right';
    words.forEach((w, wi) => {
      const isAct = t >= w.start - 0.04 && t <= w.end + 0.08;
      if (isAct) {
        ctx.fillStyle = shotMeta.accent;
        rr(ctx, cursorX - widths[wi] - 12, yBase - 34, widths[wi] + 24, 68, 14);
        ctx.fill();
        ctx.fillStyle = '#ffffff';
      } else {
        ctx.fillStyle = '#f8fafc';
      }
      ctx.fillText(w.text, cursorX, yBase + 2);
      cursorX -= widths[wi] + spaceW;
    });
  }

  // Shot indicator dots.
  for (let i = 0; i < 6; i++) {
    ctx.beginPath();
    ctx.arc(540 - (5 * 28) / 2 + i * 28, 1715, i === idx ? 9 : 5, 0, Math.PI * 2);
    ctx.fillStyle = i === idx ? shotMeta.accent : (shotMeta.dark ? 'rgba(255,255,255,0.4)' : 'rgba(15,23,42,0.28)');
    ctx.fill();
  }
  ctx.restore();
}

export default { init, render };
