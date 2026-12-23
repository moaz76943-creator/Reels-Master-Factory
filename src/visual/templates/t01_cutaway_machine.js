/**
 * T01 — 3D Mechanical Cutaway Template (Jared-Owen / Zack-D studio style).
 * Reusable via blueprint.json: pressure chamber, sliding cutaway housing shell,
 * toothed gears, brass valve piston, glass gauge, instanced steam/flow particles,
 * 6 visually distinct camera + palette chapters.
 */
import {
  THREE,
  RoundedBoxGeometry,
  createStudioRenderer,
  createStudioWorld,
  makeBrushedMetalTex,
  makeDialGaugeTex,
  makeWarningStripeTex,
  makeCycloramaTexture,
  evalCameraRig,
  drawKineticHeaderAndCaptions,
  smoothstep,
  easeInOutCubic,
} from '/src/visual/threejs_kit.js';

let renderer, camera, world;
let frontShell, valveWeight, springGroup, gaugeNeedle, gearA, gearB, chamberGlow, particles, steamPuffs;
let shotConfigs = [];
let bgTextures = [];
let curWallIdx = -1;

const DUMMY = new THREE.Object3D();

function makeGear(radius, teeth, thickness, color) {
  const grp = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color, roughness: 0.28, metalness: 0.85 });
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, thickness, 28), mat);
  rim.rotation.x = Math.PI / 2;
  rim.castShadow = true;
  grp.add(rim);
  const toothGeo = new THREE.BoxGeometry(radius * 0.24, radius * 0.34, thickness * 0.96);
  for (let i = 0; i < teeth; i++) {
    const a = (i / teeth) * Math.PI * 2;
    const tMesh = new THREE.Mesh(toothGeo, mat);
    tMesh.position.set(Math.cos(a) * (radius + radius * 0.1), Math.sin(a) * (radius + radius * 0.1), 0);
    tMesh.rotation.z = a - Math.PI / 2;
    tMesh.castShadow = true;
    grp.add(tMesh);
  }
  const hub = new THREE.Mesh(
    new THREE.CylinderGeometry(radius * 0.36, radius * 0.36, thickness * 1.4, 20),
    new THREE.MeshStandardMaterial({ color: 0x263244, roughness: 0.35, metalness: 0.8 })
  );
  hub.rotation.x = Math.PI / 2;
  grp.add(hub);
  return grp;
}

export async function init(canvas, state) {
  const bp = state.blueprint || {};
  const themeName = bp.theme || 'warm_studio';
  const dur = state.totalDurationS || 34.0;
  const f = dur / 34.0;

  renderer = createStudioRenderer(canvas);
  camera = new THREE.PerspectiveCamera(40, canvas.width / canvas.height, 0.1, 80);
  world = createStudioWorld(renderer, themeName);

  const shotText = bp.shots || [
    { headline: 'كيف ما تنفجر؟', badge: 'طنجرة الضغط', accent: '#f97316', bg: ['#c9823d', '#f4b56a', '#8c531e'] },
    { headline: 'الغطاء مقفل تماماً', badge: 'حرارة وضغط', accent: '#0ea5e9', bg: ['#10355f', '#1d64a6', '#0c2340'] },
    { headline: 'خلّينا نفتحها!', badge: 'مقطع داخلي', accent: '#10b981', bg: ['#0e6e58', '#1fb592', '#094a3b'] },
    { headline: 'ثِقْل يحرس البخار', badge: 'صمّام الأمان', accent: '#f59e0b', bg: ['#2c180f', '#7a3f1a', '#b85a10'] },
    { headline: 'البخار يهرب بذكاء', badge: 'لحظة التنفيس', accent: '#ef4444', bg: ['#8a1c1c', '#d9483b', '#521010'] },
    { headline: 'سرّها في قطعة', badge: 'ثابت وبسيط', accent: '#ff6b2b', bg: ['#c9823d', '#f4b56a', '#8c531e'] },
  ];

  bgTextures = shotText.map((s) => makeCycloramaTexture(s.bg[0], s.bg[1], s.bg[2], s.accent));

  shotConfigs = [
    { t0: 0.0, t1: 5.0 * f, pos0: [3.2, 3.6, 8.6], pos1: [2.4, 3.0, 7.6], look0: [-0.2, 1.85, 0.0], look1: [-0.15, 1.9, 0.0], fov0: 42, fov1: 40, ...shotText[0] },
    { t0: 5.0 * f, t1: 10.5 * f, pos0: [-2.8, 4.2, 5.9], pos1: [-2.0, 3.6, 5.1], look0: [0.0, 2.35, 0.0], look1: [0.0, 2.45, 0.0], fov0: 38, fov1: 36, ...shotText[1] },
    { t0: 10.5 * f, t1: 16.5 * f, pos0: [0.9, 2.5, 7.8], pos1: [0.2, 2.1, 6.6], look0: [0.0, 1.85, 0.0], look1: [0.0, 1.95, 0.0], fov0: 38, fov1: 36, ...shotText[2] },
    { t0: 16.5 * f, t1: 22.8 * f, pos0: [-1.4, 2.9, 5.4], pos1: [1.0, 2.8, 5.0], look0: [0.0, 2.55, 0.0], look1: [0.0, 2.6, 0.0], fov0: 36, fov1: 35, ...shotText[3] },
    { t0: 22.8 * f, t1: 28.8 * f, pos0: [3.5, 3.2, 6.2], pos1: [2.8, 3.7, 6.9], look0: [0.0, 2.8, 0.0], look1: [0.0, 2.9, 0.0], fov0: 40, fov1: 42, ...shotText[4] },
    { t0: 28.8 * f, t1: dur, pos0: [2.4, 3.0, 7.6], pos1: [3.2, 3.6, 8.6], look0: [-0.15, 1.9, 0.0], look1: [-0.2, 1.85, 0.0], fov0: 40, fov1: 42, ...shotText[5] },
  ];

  const brushed = makeBrushedMetalTex('#d4dce6', 2, 2);
  const darkMetal = makeBrushedMetalTex('#404e61', 2, 2);
  const steelMat = new THREE.MeshStandardMaterial({ map: brushed, roughness: 0.25, metalness: 0.88 });
  const innerChamberMat = new THREE.MeshStandardMaterial({ color: 0x3b4d63, roughness: 0.42, metalness: 0.72, side: THREE.DoubleSide });
  const copperMat = new THREE.MeshStandardMaterial({ color: 0xd9822b, roughness: 0.26, metalness: 0.9 });
  const rubberMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.78, metalness: 0.05 });
  const stripeMat = new THREE.MeshStandardMaterial({ map: makeWarningStripeTex('#f59e0b', '#1e293b'), roughness: 0.45, metalness: 0.1 });

  // Heavy industrial mounting base & caution plate on tabletop.
  const basePlate = new THREE.Mesh(new RoundedBoxGeometry(3.5, 0.34, 2.8, 4, 0.06), new THREE.MeshStandardMaterial({ map: darkMetal, roughness: 0.5, metalness: 0.65 }));
  basePlate.position.set(0, 0.17, 0);
  basePlate.castShadow = true;
  basePlate.receiveShadow = true;
  world.scene.add(basePlate);

  const stripeTrim = new THREE.Mesh(new THREE.BoxGeometry(3.56, 0.14, 0.12), stripeMat);
  stripeTrim.position.set(0, 0.16, 1.42);
  world.scene.add(stripeTrim);

  // Back-half fixed cylindrical vessel shell (open toward viewer).
  const backShellGeo = new THREE.CylinderGeometry(1.18, 1.18, 1.9, 40, 1, false, Math.PI * 0.5, Math.PI);
  const backShell = new THREE.Mesh(backShellGeo, steelMat);
  backShell.position.set(0, 1.29, 0);
  backShell.castShadow = true;
  backShell.receiveShadow = true;
  world.scene.add(backShell);

  // Thick cutaway rim wall bars so the cross-section reads like real machined metal.
  for (const sx of [-1.14, 1.14]) {
    const cutFace = new THREE.Mesh(new RoundedBoxGeometry(0.14, 1.9, 0.22, 2, 0.02), new THREE.MeshStandardMaterial({ color: 0xff6b2b, roughness: 0.38, metalness: 0.25 }));
    cutFace.position.set(sx, 1.29, 0.04);
    cutFace.castShadow = true;
    world.scene.add(cutFace);
  }

  // Interior dark steel cavity + glowing thermal core.
  const cavity = new THREE.Mesh(new THREE.CylinderGeometry(1.04, 1.04, 1.72, 36, 1, false, Math.PI * 0.5, Math.PI), innerChamberMat);
  cavity.position.set(0, 1.29, 0);
  world.scene.add(cavity);

  chamberGlow = new THREE.Mesh(
    new THREE.CylinderGeometry(0.96, 0.96, 0.65, 32),
    new THREE.MeshStandardMaterial({ color: 0xff7b2e, emissive: 0xff5a1f, emissiveIntensity: 0.85, roughness: 0.25, metalness: 0.1 })
  );
  chamberGlow.position.set(0, 0.72, -0.02);
  world.scene.add(chamberGlow);

  // Top bolted flange ring.
  const flange = new THREE.Mesh(new THREE.TorusGeometry(1.24, 0.13, 14, 40), steelMat);
  flange.rotation.x = Math.PI / 2;
  flange.position.set(0, 2.24, 0);
  flange.castShadow = true;
  world.scene.add(flange);

  // 10 real hex bolts around the flange.
  const boltGeo = new THREE.CylinderGeometry(0.08, 0.08, 0.16, 6);
  const boltMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.3, metalness: 0.9 });
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2;
    const b = new THREE.Mesh(boltGeo, boltMat);
    b.position.set(Math.cos(a) * 1.24, 2.36, Math.sin(a) * 1.24);
    b.castShadow = true;
    world.scene.add(b);
  }

  // Front sliding cutaway shell (slides right/back smoothly during cutaway shots!).
  frontShell = new THREE.Group();
  const frontArc = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 1.9, 40, 1, false, -Math.PI * 0.5, Math.PI), steelMat);
  frontArc.position.set(0, 1.29, 0);
  frontArc.castShadow = true;
  frontShell.add(frontArc);
  const rubberBand = new THREE.Mesh(new THREE.TorusGeometry(1.21, 0.055, 10, 36, Math.PI), rubberMat);
  rubberBand.rotation.x = Math.PI / 2;
  rubberBand.position.set(0, 2.15, 0);
  frontShell.add(rubberBand);
  // Decorative side handle on shell.
  const handle = new THREE.Mesh(new RoundedBoxGeometry(0.28, 0.22, 0.85, 3, 0.05), rubberMat);
  handle.position.set(0, 1.45, 1.48);
  handle.castShadow = true;
  frontShell.add(handle);
  world.scene.add(frontShell);

  // Brass valve chimney + rising weighted cap piston.
  const chimney = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 0.58, 28), copperMat);
  chimney.position.set(0, 2.48, 0);
  chimney.castShadow = true;
  world.scene.add(chimney);

  valveWeight = new THREE.Group();
  const weightBody = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.36, 0.62, 28), new THREE.MeshStandardMaterial({ color: 0xef4444, roughness: 0.32, metalness: 0.4 }));
  weightBody.castShadow = true;
  valveWeight.add(weightBody);
  const weightCap = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.44, 0.14, 28), copperMat);
  weightCap.position.y = 0.26;
  valveWeight.add(weightCap);
  const plunger = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.85, 18), steelMat);
  plunger.position.y = -0.55;
  valveWeight.add(plunger);
  valveWeight.position.set(0, 2.95, 0);
  world.scene.add(valveWeight);

  // Coil spring rings around plunger.
  springGroup = new THREE.Group();
  for (let i = 0; i < 6; i++) {
    const coil = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.032, 8, 22), copperMat);
    coil.rotation.x = Math.PI / 2;
    coil.position.y = 1.85 + i * 0.11;
    springGroup.add(coil);
  }
  world.scene.add(springGroup);

  // Mechanical regulator gears mounted on right pillar.
  gearA = makeGear(0.42, 10, 0.16, 0xe5a03c);
  gearA.position.set(1.58, 1.4, -0.3);
  world.scene.add(gearA);
  gearB = makeGear(0.28, 7, 0.16, 0x38bdf8);
  gearB.position.set(1.58, 2.08, -0.3);
  world.scene.add(gearB);

  // Side pressure dial gauge with live animated needle.
  const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.85, 16), copperMat);
  pipe.rotation.z = Math.PI / 2;
  pipe.position.set(-1.5, 1.75, 0.15);
  world.scene.add(pipe);
  const gaugeBody = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.48, 0.24, 32), steelMat);
  gaugeBody.rotation.x = Math.PI / 2;
  gaugeBody.position.set(-1.95, 1.75, 0.22);
  gaugeBody.castShadow = true;
  world.scene.add(gaugeBody);
  const dialFace = new THREE.Mesh(new THREE.CircleGeometry(0.42, 32), new THREE.MeshBasicMaterial({ map: makeDialGaugeTex('BAR', '0', '3.0', true) }));
  dialFace.position.set(-1.95, 1.75, 0.35);
  world.scene.add(dialFace);
  const needlePivot = new THREE.Group();
  needlePivot.position.set(-1.95, 1.75, 0.365);
  const needleMesh = new THREE.Mesh(new THREE.BoxGeometry(0.036, 0.3, 0.02), new THREE.MeshBasicMaterial({ color: 0xdc2626 }));
  needleMesh.position.y = 0.12;
  needlePivot.add(needleMesh);
  gaugeNeedle = needlePivot;
  world.scene.add(needlePivot);

  // Instanced interior rising heat/steam beads (high visual energy & motion!).
  particles = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.075, 10, 10),
    new THREE.MeshStandardMaterial({ color: 0xffe4b5, emissive: 0xff8a3d, emissiveIntensity: 0.7, roughness: 0.2 }),
    44
  );
  world.scene.add(particles);

  // Escaping venting steam puffs out the top safety nozzle.
  steamPuffs = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.14, 12, 12),
    new THREE.MeshStandardMaterial({ color: 0xf8fafc, transparent: true, opacity: 0.78, roughness: 0.9 }),
    26
  );
  world.scene.add(steamPuffs);

  // Foreground prop wrench/cylinder blocks on bench for rich depth parallax.
  const propA = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.65, 6), copperMat);
  propA.position.set(-2.35, 0.32, 1.2);
  propA.castShadow = true;
  world.scene.add(propA);
  const propB = new THREE.Mesh(new RoundedBoxGeometry(0.7, 0.32, 0.45, 3, 0.05), new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.35, metalness: 0.35 }));
  propB.position.set(2.3, 0.16, 1.15);
  propB.rotation.y = -0.35;
  propB.castShadow = true;
  world.scene.add(propB);

  return { webglRenderer: 'Three.js 0.188 PBR Studio' };
}

export function render(t, dur) {
  const { index, shot } = evalCameraRig(camera, shotConfigs, t);
  if (index !== curWallIdx) {
    world.wallMat.map = bgTextures[index];
    world.wallMat.needsUpdate = true;
    world.scene.background.set(shot.bg[1]);
    world.scene.fog.color.set(shot.bg[1]);
    curWallIdx = index;
  }

  const f = dur / 34.0;
  // Slide cutaway housing open from shot 3..5, then smoothly close for loop!
  const openAmt = smoothstep(10.0 * f, 12.2 * f, t) * (1.0 - smoothstep(28.5 * f, 31.8 * f, t));
  frontShell.position.set(openAmt * 2.55, openAmt * 0.25, openAmt * 1.15);
  frontShell.rotation.y = openAmt * 0.48;

  // Pressure wave rises toward peak venting shot.
  const pressure = 0.22 + 0.72 * smoothstep(2.0 * f, 24.0 * f, t) * (1.0 - 0.5 * smoothstep(27.0 * f, 33.5 * f, t)) + 0.06 * Math.sin(t * 7.5);
  const vent = smoothstep(18.5 * f, 22.8 * f, t) * (1.0 - smoothstep(28.8 * f, 31.5 * f, t));

  // Lift brass valve weight & stretch spring.
  const lift = vent * (0.28 + 0.09 * Math.abs(Math.sin(t * 15.0)));
  valveWeight.position.y = 2.95 + lift;
  springGroup.scale.y = 1.0 + lift * 0.65;
  springGroup.position.y = -lift * 1.18;

  // Rotate gears dynamically proportional to pressure.
  gearA.rotation.z = t * (0.9 + pressure * 2.2);
  gearB.rotation.z = -t * (0.9 + pressure * 2.2) * (10 / 7) + 0.25;

  // Gauge needle sweeps smoothly from green into red zone.
  gaugeNeedle.rotation.z = 2.1 - pressure * 4.1;

  // Interior thermal core pulse.
  chamberGlow.material.emissiveIntensity = 0.6 + pressure * 1.45;
  chamberGlow.scale.y = 0.8 + pressure * 0.5;

  // Update 44 swirling steam/heat beads inside chamber.
  for (let i = 0; i < 44; i++) {
    const ph = (t * (0.7 + (i % 5) * 0.14) + i * 0.19) % 1.0;
    const ang = i * 2.399 + t * 1.6;
    const rad = 0.18 + (i % 7) * 0.11;
    DUMMY.position.set(Math.cos(ang) * rad, 0.72 + ph * 1.45, Math.sin(ang) * rad * 0.8 - 0.12);
    const sc = 0.55 + Math.sin(ph * Math.PI) * 0.7;
    DUMMY.scale.setScalar(sc);
    DUMMY.updateMatrix();
    particles.setMatrixAt(i, DUMMY.matrix);
  }
  particles.instanceMatrix.needsUpdate = true;

  // Update 26 escaping steam puffs during vent shot (tucked inside nozzle when closed).
  for (let i = 0; i < 26; i++) {
    const ph = (t * 1.35 + i / 26) % 1.0;
    const vis = vent > 0.05 ? vent : 0.0;
    const spread = ph * 0.85;
    DUMMY.position.set(
      Math.cos(i * 1.7 + t * 2.0) * spread,
      3.15 + ph * 2.2 * vis,
      Math.sin(i * 2.1 + t * 1.5) * spread * 0.6
    );
    const sc = vis * (0.35 + ph * 1.25) * (1.0 - ph * 0.7);
    DUMMY.scale.setScalar(Math.max(0.001, sc));
    DUMMY.updateMatrix();
    steamPuffs.setMatrixAt(i, DUMMY.matrix);
  }
  steamPuffs.instanceMatrix.needsUpdate = true;

  renderer.render(world.scene, camera);
}

export function drawOverlay(ctx, t, dur, state) {
  const { index, shot } = evalCameraRig(camera, shotConfigs, t);
  drawKineticHeaderAndCaptions(ctx, t, dur, state, {
    headline: shot.headline,
    subBadge: shot.badge,
    accent: shot.accent,
    darkText: false,
    shotIndex: index,
    totalShots: shotConfigs.length,
  });
}

export function getShotSchedule(dur) {
  const f = dur / 34.0;
  return [0.0, 5.0 * f, 10.5 * f, 16.5 * f, 22.8 * f, 28.8 * f];
}

export default { init, render, drawOverlay, getShotSchedule };
