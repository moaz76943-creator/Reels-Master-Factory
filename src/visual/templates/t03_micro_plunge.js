/**
 * T03 — 3D Macro-to-Microscopic Journey Template (bright emerald botanical studio).
 * Shows real curved leaf surface -> sparkling rolling beads -> dramatic camera plunge
 * into an InstancedMesh forest of hexagonal micro-pillars -> molecular surface-tension
 * cushion -> dirt beads swept off cleanly on a tilted leaf!
 */
import {
  THREE,
  RoundedBoxGeometry,
  createStudioRenderer,
  createStudioWorld,
  makeCycloramaTexture,
  evalCameraRig,
  drawKineticHeaderAndCaptions,
  smoothstep,
} from '/src/visual/threejs_kit.js';

let renderer, camera, world;
let shotConfigs = [];
let bgTextures = [];
let curWallIdx = -1;
let leafGroup, pillarForest, waterDrops, dirtSpecs, forceRings;

const DUMMY = new THREE.Object3D();
const PILLAR_COUNT = 169; // 13x13 hexagonal micro-forest

export async function init(canvas, state) {
  const bp = state.blueprint || {};
  const dur = state.totalDurationS || 34.0;
  const f = dur / 34.0;

  renderer = createStudioRenderer(canvas);
  camera = new THREE.PerspectiveCamera(40, canvas.width / canvas.height, 0.08, 80);
  world = createStudioWorld(renderer, bp.theme || 'emerald_bio');

  const shotText = bp.shots || [
    { headline: 'ليه ما تتّسخ أبداً؟', badge: 'ورقة اللوتس', accent: '#10b981', bg: ['#0b6b50', '#16a078', '#064030'] },
    { headline: 'الطين يقع عليها', badge: 'تجربة سريعة', accent: '#f59e0b', bg: ['#854d0e', '#ca8a04', '#4d2c07'] },
    { headline: 'نغوص تحت السطح!', badge: 'تكبير مجهري', accent: '#38bdf8', bg: ['#0c4a6e', '#0369a1', '#082f49'] },
    { headline: 'غابة أعمدة شمعية', badge: 'نتوءات دقيقة', accent: '#34d399', bg: ['#064e3b', '#047857', '#022c22'] },
    { headline: 'الماء يبقى كالكرة', badge: 'لا يلامس القاع', accent: '#22d3ee', bg: ['#164e63', '#0e7490', '#083344'] },
    { headline: 'يتدحرج ويأخذ الوسخ!', badge: 'تنظيف تلقائي', accent: '#10b981', bg: ['#0b6b50', '#16a078', '#064030'] },
  ];

  bgTextures = shotText.map((s) => makeCycloramaTexture(s.bg[0], s.bg[1], s.bg[2], s.accent));

  shotConfigs = [
    { t0: 0.0, t1: 5.0 * f, pos0: [0.6, 3.6, 6.7], pos1: [0.2, 3.0, 5.9], look0: [0.0, 1.05, 0.0], look1: [0.0, 1.05, 0.0], fov0: 40, fov1: 38, ...shotText[0] },
    { t0: 5.0 * f, t1: 10.6 * f, pos0: [-3.2, 3.0, 5.4], pos1: [-2.4, 2.5, 4.7], look0: [0.0, 1.05, 0.0], look1: [0.1, 1.0, 0.0], fov0: 38, fov1: 36, ...shotText[1] },
    { t0: 10.6 * f, t1: 16.5 * f, pos0: [2.1, 2.25, 4.4], pos1: [1.5, 1.75, 3.4], look0: [0.0, 0.95, 0.0], look1: [0.0, 0.95, 0.0], fov0: 36, fov1: 34, ...shotText[2] },
    { t0: 16.5 * f, t1: 22.8 * f, pos0: [-1.75, 1.65, 3.25], pos1: [1.25, 1.55, 3.1], look0: [0.0, 0.85, 0.0], look1: [0.0, 0.85, 0.0], fov0: 34, fov1: 32, ...shotText[3] },
    { t0: 22.8 * f, t1: 28.6 * f, pos0: [2.6, 1.9, 3.9], pos1: [2.0, 2.0, 3.5], look0: [0.0, 1.05, 0.0], look1: [0.0, 1.05, 0.0], fov0: 36, fov1: 36, ...shotText[4] },
    { t0: 28.6 * f, t1: dur, pos0: [1.6, 3.2, 6.0], pos1: [0.6, 3.6, 6.7], look0: [0.0, 1.05, 0.0], look1: [0.0, 1.05, 0.0], fov0: 38, fov1: 40, ...shotText[5] },
  ];

  // Pedestal base holding the botanical leaf sample slab.
  const stand = new THREE.Mesh(
    new RoundedBoxGeometry(4.4, 0.36, 3.6, 4, 0.08),
    new THREE.MeshStandardMaterial({ color: 0x0f2e26, roughness: 0.5, metalness: 0.3 })
  );
  stand.position.set(0, 0.18, 0);
  stand.receiveShadow = true;
  world.scene.add(stand);

  leafGroup = new THREE.Group();
  leafGroup.position.set(0, 0.52, 0);
  world.scene.add(leafGroup);

  // Rich emerald layered leaf base.
  const leafBase = new THREE.Mesh(
    new RoundedBoxGeometry(3.8, 0.2, 3.0, 4, 0.08),
    new THREE.MeshStandardMaterial({ color: 0x065f46, roughness: 0.45, metalness: 0.12 })
  );
  leafBase.castShadow = true;
  leafBase.receiveShadow = true;
  leafGroup.add(leafBase);

  // Leaf vein ribs for rich macro detail.
  const veinMat = new THREE.MeshStandardMaterial({ color: 0x22c55e, roughness: 0.35, metalness: 0.05 });
  const midVein = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 3.6, 12), veinMat);
  midVein.rotation.z = Math.PI / 2;
  midVein.position.set(0, 0.11, 0);
  leafGroup.add(midVein);
  for (let i = -2; i <= 2; i++) {
    for (const sgn of [-1, 1]) {
      const rv = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.032, 1.35, 8), veinMat);
      rv.position.set(i * 0.65 + 0.15, 0.105, sgn * 0.68);
      rv.rotation.x = Math.PI / 2;
      rv.rotation.z = sgn * 0.36;
      leafGroup.add(rv);
    }
  }

  // Instanced hexagonal hydrophobic micro-pillars forest (rich emerald green!).
  const pGeo = new THREE.CylinderGeometry(0.068, 0.082, 0.34, 6);
  const pMat = new THREE.MeshStandardMaterial({ color: 0x059669, roughness: 0.28, metalness: 0.22 });
  pillarForest = new THREE.InstancedMesh(pGeo, pMat, PILLAR_COUNT);
  pillarForest.castShadow = true;
  pillarForest.receiveShadow = true;
  let k = 0;
  for (let r = -6; r <= 6; r++) {
    for (let c = -6; c <= 6; c++) {
      const ox = (r % 2) * 0.125;
      DUMMY.position.set(c * 0.26 + ox, 0.26, r * 0.21);
      DUMMY.scale.set(1.0, 0.85 + 0.25 * Math.sin(r * 0.9 + c * 1.1), 1.0);
      DUMMY.updateMatrix();
      pillarForest.setMatrixAt(k++, DUMMY.matrix);
    }
  }
  pillarForest.instanceMatrix.needsUpdate = true;
  leafGroup.add(pillarForest);

  // Sparkling glossy sapphire water pearls resting strictly ON TOP of the micro-pillars!
  waterDrops = [];
  const dropSpecs = [
    { x: 0.0, z: 0.0, r: 0.44 },
    { x: -0.95, z: 0.45, r: 0.24 },
    { x: 0.92, z: -0.35, r: 0.22 },
  ];
  const waterMat = new THREE.MeshPhysicalMaterial({
    color: 0x0ea5e9,
    roughness: 0.05,
    metalness: 0.12,
    clearcoat: 1.0,
    clearcoatRoughness: 0.03,
    reflectivity: 1.0,
  });
  for (const ds of dropSpecs) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(ds.r, 32, 24), waterMat);
    m.position.set(ds.x, 0.43 + ds.r * 0.92, ds.z);
    m.castShadow = true;
    leafGroup.add(m);
    waterDrops.push({ mesh: m, ...ds });
  }

  // Luminous air-pocket force rings between pillar tips and hero droplet!
  forceRings = new THREE.Group();
  for (let i = 0; i < 3; i++) {
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.28 + i * 0.18, 0.022, 8, 32),
      new THREE.MeshStandardMaterial({ color: 0x38bdf8, emissive: 0x0ea5e9, emissiveIntensity: 1.25, transparent: true, opacity: 0.85 })
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.set(0, 0.45 + i * 0.03, 0);
    forceRings.add(ring);
  }
  leafGroup.add(forceRings);

  // Amber/brown dust & mud specs (stick to drop, then roll off cleanly!).
  dirtSpecs = new THREE.InstancedMesh(
    new THREE.DodecahedronGeometry(0.068, 0),
    new THREE.MeshStandardMaterial({ color: 0x92400e, roughness: 0.85, metalness: 0.05 }),
    18
  );
  dirtSpecs.castShadow = true;
  leafGroup.add(dirtSpecs);

  return { webglRenderer: 'Three.js 0.188 PBR Bio-Micro Studio' };
}

export function render(t, dur) {
  const { index, shot } = evalCameraRig(camera, shotConfigs, t);
  if (index !== curWallIdx) {
    world.wallMat.map = bgTextures[index];
    world.wallMat.needsUpdate = true;
    world.scene.background.set(shot.bg[0]);
    world.scene.fog.color.set(shot.bg[0]);
    curWallIdx = index;
  }

  const f = dur / 34.0;
  // Tilt the leaf smoothly during self-cleaning final shots, return flat for loop!
  const tilt = smoothstep(23.5 * f, 27.0 * f, t) * (1.0 - smoothstep(30.5 * f, 33.4 * f, t));
  leafGroup.rotation.z = -tilt * 0.24;

  // Water drops bob & roll gently down the slope then reset cleanly.
  const roll = tilt * 1.1;
  waterDrops.forEach((d, idx) => {
    const wob = 1.0 + Math.sin(t * (4.5 + idx)) * 0.05;
    d.mesh.scale.set(wob, 1.0 / wob, wob);
    d.mesh.position.x = d.x + Math.sin(t * 1.4 + idx) * 0.06 + roll * (idx === 0 ? 0.45 : 0.65);
    d.mesh.position.y = 0.44 + d.r * 0.9 + Math.abs(Math.sin(t * 2.5 + idx)) * 0.025;
  });

  // Force rings pulse under hero pearl during micro-plunge.
  const pulse = 0.9 + Math.sin(t * 6.0) * 0.12;
  forceRings.scale.set(pulse, 1.0, pulse);
  forceRings.position.x = waterDrops[0].mesh.position.x;

  // Mud specs sit on surface, cling onto rolling water drop, and ride away cleanly!
  for (let i = 0; i < 18; i++) {
    const a = i * 1.7 + t * 0.5;
    const cling = smoothstep(6.0 * f, 26.0 * f, t);
    const rx = waterDrops[0].mesh.position.x + Math.cos(a) * (0.42 + (i % 3) * 0.18 * (1.0 - cling * 0.5));
    const rz = Math.sin(a) * (0.42 + (i % 3) * 0.14);
    const ry = 0.48 + (i % 4) * 0.09 + cling * 0.22;
    DUMMY.position.set(rx, ry, rz);
    DUMMY.rotation.set(t * 1.5 + i, t + i * 0.7, 0);
    DUMMY.scale.setScalar(0.85 + (i % 3) * 0.22);
    DUMMY.updateMatrix();
    dirtSpecs.setMatrixAt(i, DUMMY.matrix);
  }
  dirtSpecs.instanceMatrix.needsUpdate = true;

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
  return [0.0, 5.0 * f, 10.6 * f, 16.5 * f, 22.8 * f, 28.6 * f];
}

export default { init, render, drawOverlay, getShotSchedule };
