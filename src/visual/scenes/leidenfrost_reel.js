// leidenfrost_reel.js — R0001 flagship 30-40s scientific reel
// "لماذا تحفظ المقلاة الأشد حرارة قطرة الماء 60 ثانية؟"
// 100% owner-compliant: everyday physics/food science, ZERO living beings/sharp tools/music.
// Frame-0 == Frame-End seamless loop guaranteed mathematically by periodic phases.

import {
  W, H, SAFE, PALETTE,
  clamp, lerp, smoothstep, easeInOutQuint, easeOutBack, easeOutCubic,
  mulberry32, roundRectPath,
  drawStudioBackdrop, drawGlassCard, drawArabicText, drawPillBadge,
  drawDroplet3D, drawPanSurface, drawTimerRing, drawKaraokeCaption,
  drawTopProgressBar,
} from "../engine_core.js";

// Shared dual-pan opening/closing layout so Frame 0 and Frame N match pixel-tightly.
function drawDualPanShowcase(ctx, t, totalDur, alpha, opts = {}) {
  const {
    showHookBadge = true,
    showBenefitBadge = false,
    benefitAlpha = 0,
    closingQuestion = false,
    closingAlpha = 0,
    loopFadeProgress = 0, // 0 at t=0, smoothly cycles back to 0 at end
    timeInLoop = 0,       // exact cyclic time for matching frame 0 and frame N
  } = opts;

  ctx.save();
  ctx.globalAlpha *= alpha;

  const leftX = 282;
  const rightX = 746;
  const panY = 945;
  const panRx = 196;
  const panRy = 62;

  // Cyclic animation clock (integer periods over totalDur so t=0 === t=totalDur!).
  const phase = (timeInLoop / Math.max(0.01, totalDur)) * Math.PI * 2;

  // Subtle metallic specular light sweep moving across both pans (adds lively realism!).
  const sweepA = 0.5 + 0.5 * Math.sin(phase * 10);

  // VS badge between the two pans
  ctx.save();
  const vsGlow = 0.5 + 0.5 * Math.sin(phase * 8);
  ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
  ctx.strokeStyle = `rgba(250, 204, 21, ${0.50 + vsGlow * 0.45})`;
  ctx.lineWidth = 3.2;
  ctx.beginPath();
  ctx.arc(SAFE.centerX, panY - 102, 38, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();
  drawArabicText(ctx, "مقابل", SAFE.centerX, panY - 100, {
    size: 24, weight: 800, color: PALETTE.gold, shadow: false,
  });
  ctx.restore();

  // LEFT: Cooler pan 120°C (droplet flattens, boils aggressively, evaporates fast in 3s).
  drawPanSurface(ctx, leftX, panY, panRx, panRy, 120, timeInLoop, {
    labelTemp: "120°", phase: 0, highlight: sweepA * 0.4,
  });
  const evapCycle = (Math.sin(phase * 6 - Math.PI / 2) + 1) / 2; // faster vivid cycle, matches t=0 & end!
  const dropLeftScale = lerp(1.0, 0.45, evapCycle * 0.85);
  ctx.save();
  ctx.fillStyle = "rgba(0,0,0,0.45)";
  ctx.beginPath();
  ctx.ellipse(leftX, panY - 4, 78 * dropLeftScale, 18 * dropLeftScale, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
  drawDroplet3D(
    ctx,
    leftX + Math.sin(phase * 18) * 5,
    panY - 18 * dropLeftScale,
    72 * dropLeftScale,
    28 * dropLeftScale,
    timeInLoop,
    { wobbleAmp: 0.13, wobbleFreq: 18, heatBounce: 1.0, phase: 0.3 }
  );

  // Vigorous boiling bubbles & rising billowing steam plumes on 120° pan.
  const rngL = mulberry32(120);
  for (let i = 0; i < 24; i++) {
    const u = ((i / 24) + phase / (Math.PI * 2) * 10) % 1;
    const ang = rngL() * Math.PI * 2;
    const rad = rngL() * 78 * dropLeftScale;
    const bx = leftX + Math.cos(ang) * rad + Math.sin(phase * 12 + i) * 10;
    const by = panY - 18 - u * 195;
    const br = (9 + rngL() * 18) * (0.65 + u * 1.15);
    const ba = Math.sin(u * Math.PI) * 0.56;
    ctx.fillStyle = `rgba(226, 242, 255, ${ba})`;
    ctx.beginPath();
    ctx.arc(bx, by, br, 0, Math.PI * 2);
    ctx.fill();
  }

  // Left timer ring: "3 ثوانٍ" (enlarged radius 96 -> zero clipping!)
  drawTimerRing(
    ctx, leftX, 608, 96,
    0.18 + 0.82 * evapCycle,
    "3 ثوانٍ", "تتبخّر فوراً", PALETTE.hotRed
  );

  // RIGHT: Hotter pan 210°C (glossy 3D droplet levitates & glides effortlessly for 60s).
  drawPanSurface(ctx, rightX, panY, panRx, panRy, 210, timeInLoop, {
    labelTemp: "210°", highlight: 0.55 + sweepA * 0.45, phase: 1.2,
  });
  const glideX = rightX + Math.sin(phase * 8) * 76;
  const levY = 22 + Math.sin(phase * 16) * 7;
  // Floating cast shadow on steel surface (shrinks & softens when droplet levitates higher).
  ctx.save();
  const shScale = 1 - levY * 0.011;
  ctx.fillStyle = "rgba(0, 0, 0, 0.44)";
  ctx.beginPath();
  ctx.ellipse(glideX, panY - 2, 58 * shScale, 14 * shScale, 0, 0, Math.PI * 2);
  ctx.fill();
  // Luminous cyan vapor cushion slit directly underneath levitating droplet!
  const vGrad = ctx.createRadialGradient(glideX, panY - 8, 4, glideX, panY - 8, 76);
  vGrad.addColorStop(0, "rgba(224, 247, 255, 0.94)");
  vGrad.addColorStop(0.55, "rgba(56, 189, 248, 0.48)");
  vGrad.addColorStop(1, "rgba(56, 189, 248, 0)");
  ctx.fillStyle = vGrad;
  ctx.beginPath();
  ctx.ellipse(glideX, panY - 9, 76, 18, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // Horizontal gliding motion streaks
  for (let k = 1; k <= 5; k++) {
    const trailPhase = phase * 8 - k * 0.20;
    const tx = rightX + Math.sin(trailPhase) * 76;
    ctx.strokeStyle = `rgba(186, 230, 253, ${0.32 - k * 0.05})`;
    ctx.lineWidth = 4.5 - k * 0.6;
    ctx.beginPath();
    ctx.arc(tx, panY - 50 - levY, 36 - k * 4, 0, Math.PI * 2);
    ctx.stroke();
  }

  drawDroplet3D(
    ctx, glideX, panY - 50 - levY, 60, 52, timeInLoop,
    { wobbleAmp: 0.05, wobbleFreq: 9, heatBounce: 0.95, phase: 1.7 }
  );

  // Subtle upward vapor wisps escaping sideways around the droplet
  for (let i = 0; i < 14; i++) {
    const u = ((i / 14) + phase / (Math.PI * 2) * 8) % 1;
    const side = i % 2 === 0 ? -1 : 1;
    const vx = glideX + side * (28 + u * 64);
    const vy = panY - 14 - u * 80;
    ctx.fillStyle = `rgba(224, 247, 255, ${Math.sin(u * Math.PI) * 0.44})`;
    ctx.beginPath();
    ctx.arc(vx, vy, 7 + u * 9, 0, Math.PI * 2);
    ctx.fill();
  }

  // Right timer ring: "60 ثانية" (enlarged radius 96 -> zero clipping!)
  drawTimerRing(
    ctx, rightX, 608, 96,
    0.15 + 0.85 * ((Math.sin(phase * 4 - Math.PI / 2) + 1) / 2),
    "60 ثانية", "تحفظ القطرة", PALETTE.cyan
  );

  // Clear visual verdict pill beneath both pans (kept well above caption band y=1350!)
  drawGlassCard(ctx, 130, 1105, 768, 122, {
    radius: 28,
    fill: "rgba(10, 17, 32, 0.82)",
    stroke: "rgba(56, 189, 248, 0.36)",
  });
  drawArabicText(ctx, "الأشدّ حرارة تُبقي القطرة أطول بـ 20 مرة!", SAFE.centerX, 1166, {
    size: 34, weight: 800, color: PALETTE.iceWhite,
  });

  // Top hook badge OR closing question (loop-friendly header!)
  if (closingQuestion && closingAlpha > 0.02) {
    drawPillBadge(ctx, "جرّبت اختبار القطرة من قبل؟", SAFE.centerX, 305, {
      size: 42,
      bg: "rgba(15, 23, 42, 0.94)",
      border: PALETTE.gold,
      color: PALETTE.gold,
      padX: 44, padY: 22,
      alpha: closingAlpha,
      glow: "rgba(250, 204, 21, 0.35)",
    });
  } else if (showHookBadge) {
    drawPillBadge(ctx, "مقلاة أبرد تُبخّر الماء فوراً!", SAFE.centerX, 305, {
      size: 42,
      bg: "rgba(15, 23, 42, 0.92)",
      border: PALETTE.cyan,
      color: PALETTE.text,
      padX: 44, padY: 22,
      glow: "rgba(56, 189, 248, 0.32)",
    });
  }

  // Benefit promise pill appearing cleanly within first 3 seconds (t = 1.2..3.5s)
  if (showBenefitBadge && benefitAlpha > 0.02) {
    drawPillBadge(ctx, "سرّ منع التصاق الطعام بالمقلاة", SAFE.centerX, 425, {
      size: 34,
      bg: "rgba(16, 185, 129, 0.18)",
      border: PALETTE.emeraldBright,
      color: PALETTE.emeraldBright,
      padX: 36, padY: 16,
      alpha: benefitAlpha,
      scale: 0.94 + 0.06 * benefitAlpha,
    });
  }

  ctx.restore();
}

// BEAT 2: 3D Macro Cross-Section of the 0.1 mm Vapor Cushion levitating the droplet.
function drawMacroVaporCushion(ctx, t, localP, alpha) {
  ctx.save();
  ctx.globalAlpha *= alpha;

  // Header badge
  drawPillBadge(ctx, "داخل الفجوة المجهرية", SAFE.centerX, 295, {
    size: 40,
    bg: "rgba(15, 23, 42, 0.90)",
    border: PALETTE.hotOrange,
    color: PALETTE.hotOrange,
    padX: 40, padY: 18,
  });

  // Dramatic dolly-in zoom curve inside world space.
  const camZoom = lerp(0.86, 1.06, easeOutCubic(localP));
  ctx.save();
  ctx.translate(SAFE.centerX, 825);
  ctx.scale(camZoom, camZoom);
  ctx.translate(-SAFE.centerX, -825);

  const surfaceY = 1040;
  const gapH = 128 + Math.sin(t * 4.5) * 14; // floating vapor cushion thickness
  const dropletBottomY = surfaceY - gapH;

  // Heated brushed stainless-steel slab (cross-section with glowing thermal bands)
  const metalGrad = ctx.createLinearGradient(0, surfaceY, 0, surfaceY + 185);
  metalGrad.addColorStop(0, "#FF8A3D");
  metalGrad.addColorStop(0.14, "#B45309");
  metalGrad.addColorStop(0.42, "#475569");
  metalGrad.addColorStop(1, "#1E293B");
  ctx.shadowColor = "rgba(255, 100, 30, 0.52)";
  ctx.shadowBlur = 40;
  roundRectPath(ctx, 110, surfaceY, 808, 175, 24);
  ctx.fillStyle = metalGrad;
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.lineWidth = 3;
  ctx.strokeStyle = "#FDBA74";
  ctx.stroke();

  drawArabicText(ctx, "سطح الستانلس: 210 درجة", SAFE.centerX, surfaceY + 95, {
    size: 38, weight: 800, color: "#FFF7ED",
  });

  // Rising infrared heat-wave arrows from hot slab (bouncing off vapor cushion!)
  for (let i = 0; i < 8; i++) {
    const ax = 175 + i * 96;
    const cycle = ((t * 1.85 + i * 0.13) % 1);
    const waveY = lerp(surfaceY - 8, surfaceY - gapH + 14, Math.sin(cycle * Math.PI));
    ctx.strokeStyle = `rgba(255, 122, 41, ${0.46 + 0.48 * Math.sin(cycle * Math.PI)})`;
    ctx.lineWidth = 5.5;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(ax, surfaceY - 4);
    ctx.quadraticCurveTo(
      ax + Math.sin(t * 8 + i) * 16, (surfaceY + waveY) / 2,
      ax, waveY
    );
    ctx.stroke();
    ctx.fillStyle = PALETTE.hotOrange;
    ctx.beginPath();
    ctx.moveTo(ax, waveY - 12);
    ctx.lineTo(ax - 10, waveY + 5);
    ctx.lineTo(ax + 10, waveY + 5);
    ctx.closePath();
    ctx.fill();
  }

  // Organic soft radial vapor cushion cloud (no boxy rectangle edges!)
  const cloudGrad = ctx.createRadialGradient(
    SAFE.centerX, (dropletBottomY + surfaceY) * 0.5, 40,
    SAFE.centerX, (dropletBottomY + surfaceY) * 0.5, 420
  );
  cloudGrad.addColorStop(0, "rgba(224, 247, 255, 0.72)");
  cloudGrad.addColorStop(0.55, "rgba(56, 189, 248, 0.34)");
  cloudGrad.addColorStop(1, "rgba(56, 189, 248, 0)");
  ctx.fillStyle = cloudGrad;
  ctx.beginPath();
  ctx.ellipse(SAFE.centerX, (dropletBottomY + surfaceY) * 0.5, 410, gapH * 0.95, 0, 0, Math.PI * 2);
  ctx.fill();

  // Dynamic vapor micro-particles surging sideways out of the cushion!
  const rng = mulberry32(2100);
  for (let i = 0; i < 56; i++) {
    const dir = i % 2 === 0 ? -1 : 1;
    const speed = 0.70 + rng() * 0.95;
    const u = ((t * speed + rng()) % 1);
    const px = SAFE.centerX + dir * (16 + u * 395);
    const py = surfaceY - 16 - (rng() * (gapH - 18)) - u * u * 72;
    const pr = 8 + rng() * 16;
    const pa = Math.sin(u * Math.PI) * 0.76;
    ctx.fillStyle = `rgba(240, 249, 255, ${pa})`;
    ctx.beginPath();
    ctx.arc(px, py, pr, 0, Math.PI * 2);
    ctx.fill();
  }

  // Giant Hero 3D water droplet suspended smoothly on the vapor cushion!
  const dropCY = dropletBottomY - 184 + Math.sin(t * 4.5) * 9;
  drawDroplet3D(ctx, SAFE.centerX, dropCY, 290, 200, t, {
    wobbleAmp: 0.042, wobbleFreq: 5.5, heatBounce: 1.0, squash: 0.95 + Math.sin(t * 4.5) * 0.035,
  });
  drawArabicText(ctx, "قطرة ماء", SAFE.centerX, dropCY - 12, {
    size: 46, weight: 800, color: "#0B2447", shadow: false,
  });
  drawArabicText(ctx, "مُعلّقة في الهواء", SAFE.centerX, dropCY + 44, {
    size: 30, weight: 700, color: "#0C4A6E", shadow: false,
  });

  // Crisp left-side dimension caliper showing "0.1 ملم" vapor thickness with generous spacing!
  const calX = 122;
  const calPop = easeOutBack(clamp((localP - 0.12) / 0.20));
  if (calPop > 0.02) {
    ctx.save();
    ctx.globalAlpha *= clamp(calPop);
    ctx.strokeStyle = PALETTE.gold;
    ctx.lineWidth = 4.5;
    ctx.beginPath();
    ctx.moveTo(calX, dropletBottomY);
    ctx.lineTo(calX, surfaceY);
    ctx.moveTo(calX - 18, dropletBottomY);
    ctx.lineTo(calX + 18, dropletBottomY);
    ctx.moveTo(calX - 18, surfaceY);
    ctx.lineTo(calX + 18, surfaceY);
    ctx.stroke();

    drawPillBadge(ctx, "0.1 ملم وسادة بخار", SAFE.centerX, (dropletBottomY + surfaceY) / 2, {
      size: 32, bg: "rgba(10, 15, 28, 0.94)", border: PALETTE.gold, color: PALETTE.gold,
      padX: 30, padY: 12, scale: calPop,
    });
    ctx.restore();
  }

  ctx.restore();
  ctx.restore();
}

// BEAT 3: Animated Thermal Conductivity Infographic (24x faster) + Term Reveal AFTER proof.
function drawConductivityInfographic(ctx, t, localP, alpha) {
  ctx.save();
  ctx.globalAlpha *= alpha;

  drawPillBadge(ctx, "لماذا لا تسخن القطرة بسرعة؟", SAFE.centerX, 290, {
    size: 40,
    bg: "rgba(15, 23, 42, 0.92)",
    border: PALETTE.cyan,
    color: PALETTE.iceWhite,
    padX: 40, padY: 18,
  });

  // Dual vertical thermal transfer columns
  const cardTop = 430;
  const cardH = 560;
  const leftCardX = 96;
  const rightCardX = 540;
  const cardW = 392;

  // LEFT CARD: Liquid Water (24x faster heat conduction!)
  drawGlassCard(ctx, leftCardX, cardTop, cardW, cardH, {
    radius: 30, fill: "rgba(15, 23, 42, 0.84)", stroke: "rgba(255, 118, 42, 0.55)",
    glow: "rgba(255, 118, 42, 0.24)",
  });
  drawArabicText(ctx, "ماء سائل", leftCardX + cardW / 2, cardTop + 56, {
    size: 38, weight: 800, color: PALETTE.hotOrange,
  });
  drawArabicText(ctx, "توصيل مباشر", leftCardX + cardW / 2, cardTop + 102, {
    size: 26, weight: 700, color: PALETTE.textMuted,
  });

  // Thermal pipe — fast distinct orange chevron energy pulses rushing straight up!
  const pipeX1 = leftCardX + cardW / 2 - 48;
  const pipeTop = cardTop + 150;
  const pipeH = 294;
  roundRectPath(ctx, pipeX1, pipeTop, 96, pipeH, 24);
  ctx.fillStyle = "rgba(255, 118, 42, 0.14)";
  ctx.fill();
  ctx.strokeStyle = "rgba(255, 140, 66, 0.78)";
  ctx.lineWidth = 3;
  ctx.stroke();

  for (let i = 0; i < 6; i++) {
    const u = ((t * 2.2 + i / 6) % 1);
    const py = pipeTop + pipeH - 22 - u * (pipeH - 44);
    const pa = Math.sin(u * Math.PI);
    ctx.strokeStyle = `rgba(255, 198, 92, ${0.35 + 0.65 * pa})`;
    ctx.lineWidth = 7;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.beginPath();
    ctx.moveTo(pipeX1 + 22, py + 12);
    ctx.lineTo(pipeX1 + 48, py - 10);
    ctx.lineTo(pipeX1 + 74, py + 12);
    ctx.stroke();
  }

  drawPillBadge(ctx, "أسرع 24 مرة", leftCardX + cardW / 2, cardTop + cardH - 58, {
    size: 32, bg: "rgba(255, 92, 34, 0.22)", border: PALETTE.hotOrange, color: "#FDBA74",
    padX: 28, padY: 12,
  });

  // RIGHT CARD: Vapor Cushion (thermal insulator — heat rebounds slowly!)
  drawGlassCard(ctx, rightCardX, cardTop, cardW, cardH, {
    radius: 30, fill: "rgba(15, 23, 42, 0.84)", stroke: "rgba(56, 189, 248, 0.60)",
    glow: "rgba(56, 189, 248, 0.24)",
  });
  drawArabicText(ctx, "طبقة بخار", rightCardX + cardW / 2, cardTop + 56, {
    size: 38, weight: 800, color: PALETTE.cyan,
  });
  drawArabicText(ctx, "عازل حراري", rightCardX + cardW / 2, cardTop + 102, {
    size: 26, weight: 700, color: PALETTE.textMuted,
  });

  const pipeX2 = rightCardX + cardW / 2 - 48;
  roundRectPath(ctx, pipeX2, pipeTop, 96, pipeH, 24);
  ctx.fillStyle = "rgba(224, 247, 255, 0.14)";
  ctx.fill();
  ctx.strokeStyle = "rgba(56, 189, 248, 0.78)";
  ctx.lineWidth = 3;
  ctx.stroke();

  // Vapor insulating barrier lines (gently pulsing)
  for (let b = 0; b < 5; b++) {
    const by = pipeTop + 52 + b * 48;
    const pulseB = 0.28 + 0.18 * Math.sin(t * 3 + b);
    ctx.strokeStyle = `rgba(186, 230, 253, ${pulseB})`;
    ctx.lineWidth = 3.2;
    ctx.setLineDash([12, 10]);
    ctx.beginPath();
    ctx.moveTo(pipeX2 + 12, by);
    ctx.lineTo(pipeX2 + 84, by);
    ctx.stroke();
    ctx.setLineDash([]);
  }
  // Only 1 slow rebounding weak orange pulse trapped near the bottom!
  const uSlow = (Math.sin(t * 2.0 - Math.PI / 2) + 1) / 2;
  const py2 = pipeTop + pipeH - 24 - uSlow * 74;
  const pg2 = ctx.createRadialGradient(pipeX2 + 48, py2, 2, pipeX2 + 48, py2, 28);
  pg2.addColorStop(0, "rgba(255, 200, 110, 0.88)");
  pg2.addColorStop(1, "rgba(255, 120, 40, 0)");
  ctx.fillStyle = pg2;
  ctx.beginPath();
  ctx.arc(pipeX2 + 48, py2, 28, 0, Math.PI * 2);
  ctx.fill();

  drawPillBadge(ctx, "بطيء جداً (مرة واحدة)", rightCardX + cardW / 2, cardTop + cardH - 58, {
    size: 26, bg: "rgba(56, 189, 248, 0.18)", border: PALETTE.cyan, color: PALETTE.cyanBright,
    padX: 22, padY: 12,
  });

  // Animated horizontal comparison ratio bar directly below cards with sweeping shimmer
  const barY = 1045;
  drawGlassCard(ctx, 96, barY, 836, 98, {
    radius: 26, fill: "rgba(10, 17, 32, 0.88)", stroke: "rgba(148, 163, 184, 0.34)",
  });
  const fillP = easeOutCubic(clamp((localP - 0.08) / 0.32));
  drawArabicText(ctx, "نسبة توصيل الحرارة", 895, barY + 26, {
    size: 24, weight: 700, align: "right", color: PALETTE.textMuted, shadow: false,
  });
  roundRectPath(ctx, 132, barY + 52, 760 * fillP, 28, 14);
  const bGrad = ctx.createLinearGradient(132, 0, 892, 0);
  bGrad.addColorStop(0, PALETTE.cyan);
  bGrad.addColorStop(0.08, PALETTE.hotOrange);
  bGrad.addColorStop(1, PALETTE.hotRed);
  ctx.fillStyle = bGrad;
  ctx.fill();
  // Shimmer highlight sweeping rightward across the orange heat bar
  const shimX = 150 + ((t * 320) % 720);
  if (shimX < 132 + 760 * fillP - 40) {
    const sGrad = ctx.createLinearGradient(shimX - 45, 0, shimX + 45, 0);
    sGrad.addColorStop(0, "rgba(255,255,255,0)");
    sGrad.addColorStop(0.5, "rgba(255,255,255,0.45)");
    sGrad.addColorStop(1, "rgba(255,255,255,0)");
    roundRectPath(ctx, shimX - 45, barY + 52, 90, 28, 14);
    ctx.fillStyle = sGrad;
    ctx.fill();
  }
  roundRectPath(ctx, 132, barY + 52, Math.max(30, 760 / 24), 28, 14);
  ctx.fillStyle = PALETTE.cyan;
  ctx.fill();

  // Scientific Term revealed ONLY AFTER phenomenon & ratio proof (localP > 0.50!)
  const termP = easeOutBack(clamp((localP - 0.50) / 0.20));
  if (termP > 0.02) {
    drawPillBadge(ctx, "تأثير لايدنفروست", SAFE.centerX, 1228, {
      size: 46,
      bg: "rgba(250, 204, 21, 0.18)",
      border: PALETTE.gold,
      color: PALETTE.gold,
      padX: 48, padY: 20,
      scale: termP * (1 + 0.025 * Math.sin(t * 5)),
      alpha: clamp(termP),
      glow: "rgba(250, 204, 21, 0.42)",
    });
  }

  ctx.restore();
}

// BEAT 4: Practical Two-State Kitchen Comparison (120° sticky vs 200° glide ready).
function drawKitchenComparison(ctx, t, localP, alpha) {
  ctx.save();
  ctx.globalAlpha *= alpha;

  drawPillBadge(ctx, "اختبار المقلاة العملي", SAFE.centerX, 290, {
    size: 42,
    bg: "rgba(15, 23, 42, 0.92)",
    border: PALETTE.emeraldBright,
    color: PALETTE.iceWhite,
    padX: 44, padY: 18,
  });

  // TOP STATE: 120° (Too cold -> splatters & food sticks)
  const yTop = 430;
  const cw = 840;
  const ch = 372;
  const cx0 = SAFE.centerX - cw / 2;

  drawGlassCard(ctx, cx0, yTop, cw, ch, {
    radius: 32, fill: "rgba(28, 14, 20, 0.84)", stroke: "rgba(255, 69, 58, 0.62)",
    glow: "rgba(255, 69, 58, 0.22)",
  });
  drawPillBadge(ctx, "✗  120° — باردة: يلتصق الطعام", SAFE.centerX, yTop + 62, {
    size: 34, bg: "rgba(255, 69, 58, 0.22)", border: PALETTE.hotRed, color: "#FCA5A5",
    padX: 30, padY: 12,
  });

  roundRectPath(ctx, cx0 + 70, yTop + 266, cw - 140, 32, 16);
  ctx.fillStyle = "#475569";
  ctx.fill();
  const rng = mulberry32(440);
  for (let i = 0; i < 6; i++) {
    const sx = cx0 + 165 + i * 102 + Math.sin(t * 11 + i) * 7;
    const rad = 20 + (i % 3) * 8 + Math.sin(t * 15 + i * 2) * 4;
    drawDroplet3D(ctx, sx, yTop + 248, rad, rad * 0.50, t, {
      wobbleAmp: 0.16, wobbleFreq: 18, heatBounce: 1, phase: i,
    });
    const u = ((t * 2.4 + rng()) % 1);
    ctx.fillStyle = `rgba(252, 165, 165, ${Math.sin(u * Math.PI) * 0.65})`;
    ctx.beginPath();
    ctx.arc(sx, yTop + 232 - u * 105, 8 + u * 11, 0, Math.PI * 2);
    ctx.fill();
  }

  // BOTTOM STATE: 200° (Ready -> single gleaming pearl droplet gliding smoothly!)
  const yBot = 858;
  drawGlassCard(ctx, cx0, yBot, cw, ch, {
    radius: 32, fill: "rgba(8, 30, 32, 0.86)", stroke: "rgba(16, 185, 129, 0.78)",
    glow: "rgba(16, 185, 129, 0.28)",
  });
  drawPillBadge(ctx, "✓  200° — جاهزة: تنزلق القطرة", SAFE.centerX, yBot + 62, {
    size: 34, bg: "rgba(16, 185, 129, 0.24)", border: PALETTE.emeraldBright, color: PALETTE.emeraldBright,
    padX: 30, padY: 12,
  });

  // Rising warm radiant waves beneath the 200° stainless plate
  for (let w = 0; w < 7; w++) {
    const wx = cx0 + 130 + w * 96;
    const phaseW = (t * 2.5 + w * 0.4) % 1;
    ctx.strokeStyle = `rgba(255, 138, 61, ${Math.sin(phaseW * Math.PI) * 0.55})`;
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.arc(wx, yBot + 318 - phaseW * 16, 12 + phaseW * 10, Math.PI * 1.15, Math.PI * 1.85);
    ctx.stroke();
  }

  const pGrad = ctx.createLinearGradient(cx0 + 70, 0, cx0 + cw - 70, 0);
  pGrad.addColorStop(0, "#64748B");
  pGrad.addColorStop(0.5, "#E2E8F0");
  pGrad.addColorStop(1, "#64748B");
  roundRectPath(ctx, cx0 + 70, yBot + 266, cw - 140, 32, 16);
  ctx.fillStyle = pGrad;
  ctx.fill();
  ctx.strokeStyle = PALETTE.hotOrange;
  ctx.lineWidth = 3.2;
  ctx.stroke();

  // Wide sweeping gliding pearl droplet with luminous vapor trail ribbon!
  const glideU = Math.sin(t * 3.1);
  const velSign = Math.cos(t * 3.1) >= 0 ? 1 : -1;
  const gx = SAFE.centerX + glideU * 255;
  const gy = yBot + 206 + Math.sin(t * 6.2) * 6;
  ctx.save();
  const rGrad = ctx.createLinearGradient(gx - velSign * 190, gy, gx, gy);
  rGrad.addColorStop(0, "rgba(110, 231, 183, 0)");
  rGrad.addColorStop(1, "rgba(56, 189, 248, 0.78)");
  ctx.strokeStyle = rGrad;
  ctx.lineWidth = 14;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(gx - velSign * 190, gy + 38);
  ctx.lineTo(gx, gy + 38);
  ctx.stroke();
  ctx.restore();

  drawDroplet3D(ctx, gx, gy, 48, 42, t, {
    wobbleAmp: 0.04, wobbleFreq: 8, heatBounce: 0.95, phase: 2.2,
  });

  ctx.restore();
}

// Master frame renderer called deterministically for frameIdx in [0, totalFrames-1].
export function renderLeidenfrostFrame(ctx, t, totalDur, timingPlan, cues) {
  const beats = (timingPlan && timingPlan.beats && timingPlan.beats.length >= 5)
    ? timingPlan.beats
    : [
        { id: "b1_hook", start_s: 0.0, end_s: totalDur * 0.16 },
        { id: "b2_vapor", start_s: totalDur * 0.16, end_s: totalDur * 0.42 },
        { id: "b3_ratio", start_s: totalDur * 0.42, end_s: totalDur * 0.64 },
        { id: "b4_test", start_s: totalDur * 0.64, end_s: totalDur * 0.84 },
        { id: "b5_loop", start_s: totalDur * 0.84, end_s: totalDur },
      ];

  const b1End = beats[0].end_s;
  const b2End = beats[1].end_s;
  const b3End = beats[2].end_s;
  const b4End = beats[3].end_s;
  const fade = 0.55; // smooth overlapping cross-motion transitions (zero dry cuts!)

  // Determine warm/cool ambient lighting bias per scene.
  let warmBias = 0.5;
  if (t >= b1End && t < b2End) warmBias = 0.85;
  else if (t >= b2End && t < b3End) warmBias = 0.35;
  else if (t >= b3End && t < b4End) warmBias = 0.55;

  drawStudioBackdrop(ctx, t, totalDur, warmBias);

  // Beat 1: Opening hook + benefit promise (0 -> b1End)
  if (t < b1End + fade) {
    const aOut = 1 - smoothstep(b1End - 0.15, b1End + fade, t);
    const benA = smoothstep(1.1, 1.55, t) * (1 - smoothstep(b1End - 0.35, b1End + 0.1, t));
    drawDualPanShowcase(ctx, t, totalDur, aOut, {
      showHookBadge: true,
      showBenefitBadge: true,
      benefitAlpha: benA,
      loopFadeProgress: smoothstep(0, b1End, t),
      timeInLoop: t,
    });
  }

  // Beat 2: 3D Macro Vapor Cushion
  if (t >= b1End - 0.15 && t < b2End + fade) {
    const aIn = smoothstep(b1End - 0.15, b1End + fade, t);
    const aOut = 1 - smoothstep(b2End - 0.15, b2End + fade, t);
    const localP = clamp((t - b1End) / Math.max(0.1, b2End - b1End));
    drawMacroVaporCushion(ctx, t, localP, aIn * aOut);
  }

  // Beat 3: Thermal Conductivity Infographic (24x) + Term reveal AFTER phenomenon
  if (t >= b2End - 0.15 && t < b3End + fade) {
    const aIn = smoothstep(b2End - 0.15, b2End + fade, t);
    const aOut = 1 - smoothstep(b3End - 0.15, b3End + fade, t);
    const localP = clamp((t - b2End) / Math.max(0.1, b3End - b2End));
    drawConductivityInfographic(ctx, t, localP, aIn * aOut);
  }

  // Beat 4: Two-State Practical Kitchen Test (120° vs 200°)
  if (t >= b3End - 0.15 && t < b4End + fade) {
    const aIn = smoothstep(b3End - 0.15, b3End + fade, t);
    const aOut = 1 - smoothstep(b4End - 0.15, b4End + fade, t);
    const localP = clamp((t - b3End) / Math.max(0.1, b4End - b3End));
    drawKitchenComparison(ctx, t, localP, aIn * aOut);
  }

  // Beat 5: Boundary Caution Badge -> Smooth return to EXACT Frame-0 Dual Pan Loop!
  if (t >= b4End - 0.15) {
    const aIn = smoothstep(b4End - 0.15, b4End + fade, t);
    const localP = clamp((t - b4End) / Math.max(0.1, totalDur - b4End));
    // First half displays boundary condition ("فقط لمقلاة الستانلس غير المطلية"),
    // then dissolves cleanly back to exact Frame-0 hook header for seamless loop!
    const warnOut = 1 - smoothstep(0.55, 0.78, localP);
    const closeQ = smoothstep(0.32, 0.48, localP) * (1 - smoothstep(0.84, 0.96, localP));

    drawDualPanShowcase(ctx, t, totalDur, aIn, {
      showHookBadge: localP > 0.86,
      closingQuestion: closeQ > 0.02,
      closingAlpha: closeQ,
      loopFadeProgress: 1 - smoothstep(0.5, 1.0, localP),
      timeInLoop: t,
    });

    if (warnOut > 0.02) {
      drawPillBadge(ctx, "تنبيه: لمقلاة الستانلس غير المطلية فقط", SAFE.centerX, 425, {
        size: 32,
        bg: "rgba(120, 53, 15, 0.90)",
        border: PALETTE.amber,
        color: "#FDE68A",
        padX: 34, padY: 16,
        alpha: aIn * warnOut,
        scale: easeOutBack(clamp(localP / 0.18)),
      });
    }
  }

  // Keep top progress bar + clear RTL Arabic karaoke captions on top of clean lower band.
  drawTopProgressBar(ctx, t / Math.max(0.01, totalDur));
  drawKaraokeCaption(ctx, t, cues);
}
