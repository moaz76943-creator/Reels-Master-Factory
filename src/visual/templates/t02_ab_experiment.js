/**
 * T02 — 3D Live A/B Physics Experiment Template (bright ceramic-tile kitchen/lab bench).
 * Replaces the old dark void R0001 v3 blob with two real 3D stainless pans, riveted
 * handles, burner grates, heat coils, physical thermometer dials, dancing droplets,
 * splash beads, and volumetric rising steam across 6 visually distinct chapters.
 */
import {
  THREE,
  RoundedBoxGeometry,
  createStudioRenderer,
  createStudioWorld,
  makeBrushedMetalTex,
  makeTileBacksplashTex,
  makeDialGaugeTex,
  evalCameraRig,
  drawKineticHeaderAndCaptions,
  smoothstep,
} from '/src/visual/threejs_kit.js';

let renderer, camera, world;
let shotConfigs = [];
let bgTextures = [];
let curWallIdx = -1;
let hotPearl, coldPuddle, steamMesh, splashMesh, vaporCushion, needleCold, needleHot, dialHotGroup, cutRingLeft, cutRingRight;

const DUMMY = new THREE.Object3D();

function buildPan(steelMat, handleMat, glowColor, xPos) {
  const pan = new THREE.Group();
  pan.position.set(xPos, 0.42, 0);

  // Cast-iron burner grate below pan.
  const grate = new THREE.Mesh(
    new THREE.TorusGeometry(0.95, 0.06, 8, 28),
    new THREE.MeshStandardMaterial({ color: 0x1f2937, roughness: 0.78, metalness: 0.35 })
  );
  grate.rotation.x = Math.PI / 2;
  grate.position.y = -0.18;
  pan.add(grate);

  // Glowing induction/electric burner coil.
  const coil = new THREE.Mesh(
    new THREE.TorusGeometry(0.72, 0.075, 10, 32),
    new THREE.MeshStandardMaterial({ color: glowColor, emissive: glowColor, emissiveIntensity: 1.4, roughness: 0.3 })
  );
  coil.rotation.x = Math.PI / 2;
  coil.position.y = -0.22;
  pan.add(coil);

  // Flat heavy steel bottom.
  const floor = new THREE.Mesh(new THREE.CylinderGeometry(1.16, 1.1, 0.14, 40), steelMat);
  floor.castShadow = true;
  floor.receiveShadow = true;
  pan.add(floor);

  // Sloped pan rim wall.
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(1.28, 1.16, 0.38, 40, 1, true), steelMat);
  rim.material = steelMat.clone();
  rim.material.side = THREE.DoubleSide;
  rim.position.y = 0.24;
  rim.castShadow = true;
  pan.add(rim);

  const lip = new THREE.Mesh(new THREE.TorusGeometry(1.28, 0.045, 10, 40), steelMat);
  lip.rotation.x = Math.PI / 2;
  lip.position.y = 0.43;
  pan.add(lip);

  // Angled riveted handle angled back-sideways for depth silhouette.
  const dir = xPos < 0 ? -1 : 1;
  const hGrp = new THREE.Group();
  hGrp.position.set(dir * 1.24, 0.36, -0.35);
  hGrp.rotation.y = dir * 0.28;
  hGrp.rotation.z = dir * -0.22;
  const bar = new THREE.Mesh(new RoundedBoxGeometry(1.25, 0.12, 0.2, 3, 0.04), handleMat);
  bar.position.x = dir * 0.62;
  bar.castShadow = true;
  hGrp.add(bar);
  pan.add(hGrp);

  return pan;
}

export async function init(canvas, state) {
  const bp = state.blueprint || {};
  const dur = state.totalDurationS || 34.0;
  const f = dur / 34.0;

  renderer = createStudioRenderer(canvas);
  camera = new THREE.PerspectiveCamera(41, canvas.width / canvas.height, 0.1, 80);
  world = createStudioWorld(renderer, bp.theme || 'clean_lab');

  const shotText = bp.shots || [
    { headline: 'ليش الأكل يلزق؟', badge: 'تجربة بمقلاتين', accent: '#f97316', bg: ['#1d4f78', '#2f7ab5', '#153a59'], dark: true },
    { headline: 'الأبرد تحرقه فوراً!', badge: 'غليان وتبخر', accent: '#38bdf8', bg: ['#0f2d5e', '#1e50a2', '#0a1f42'], dark: true },
    { headline: 'الأسخن ترفعه بلؤلؤة', badge: 'طفو حقيقي', accent: '#f59e0b', bg: ['#7c2d12', '#c2410c', '#431407'], dark: true },
    { headline: 'وسادة بخار مخفية', badge: 'سرّ القطرة', accent: '#22d3ee', bg: ['#0d4e5c', '#0e7490', '#083344'], dark: true },
    { headline: 'البخار يعزل الحرارة', badge: 'مقارنة مباشرة', accent: '#fbbf24', bg: ['#713f12', '#a16207', '#422006'], dark: true },
    { headline: 'جرّب اختبار القطرة', badge: 'قبل الطبخ', accent: '#34d399', bg: ['#065f46', '#047857', '#022c22'], dark: true },
  ];

  bgTextures = shotText.map((s) => makeTileBacksplashTex(s.bg[1], s.bg[0], s.bg[2], 4, 2));

  shotConfigs = [
    { t0: 0.0, t1: 5.2 * f, pos0: [0.0, 4.6, 10.6], pos1: [0.0, 4.0, 9.6], look0: [0.0, 1.15, 0.0], look1: [0.0, 1.1, 0.0], fov0: 42, fov1: 40, ...shotText[0] },
    { t0: 5.2 * f, t1: 10.8 * f, pos0: [-2.8, 3.1, 5.2], pos1: [-2.2, 2.7, 4.6], look0: [-1.45, 0.95, 0.0], look1: [-1.45, 1.0, 0.0], fov0: 38, fov1: 36, ...shotText[1] },
    { t0: 10.8 * f, t1: 16.5 * f, pos0: [2.8, 2.8, 5.0], pos1: [2.1, 2.4, 4.3], look0: [1.45, 1.0, 0.0], look1: [1.45, 1.0, 0.0], fov0: 38, fov1: 36, ...shotText[2] },
    { t0: 16.5 * f, t1: 22.8 * f, pos0: [1.45, 1.72, 2.85], pos1: [1.45, 1.55, 2.45], look0: [1.45, 0.85, 0.0], look1: [1.45, 0.82, 0.0], fov0: 34, fov1: 32, ...shotText[3] },
    { t0: 22.8 * f, t1: 28.8 * f, pos0: [0.0, 3.8, 8.8], pos1: [0.0, 3.3, 8.2], look0: [0.0, 1.1, 0.0], look1: [0.0, 1.1, 0.0], fov0: 42, fov1: 40, ...shotText[4] },
    { t0: 28.8 * f, t1: dur, pos0: [0.4, 4.0, 9.6], pos1: [0.0, 4.6, 10.6], look0: [0.0, 1.1, 0.0], look1: [0.0, 1.15, 0.0], fov0: 40, fov1: 42, ...shotText[5] },
  ];

  const steel = new THREE.MeshStandardMaterial({ map: makeBrushedMetalTex('#c8d4e3', 2, 2), roughness: 0.24, metalness: 0.88 });
  const handle = new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.65, metalness: 0.15 });

  // Twin real stainless frying pans mounted on raised dark stove slabs.
  const stovePad = new THREE.Mesh(new RoundedBoxGeometry(6.6, 0.28, 3.4, 4, 0.08), new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.35, metalness: 0.45 }));
  stovePad.position.set(0, 0.14, 0);
  stovePad.receiveShadow = true;
  world.scene.add(stovePad);

  world.scene.add(buildPan(steel, handle, 0x0ea5e9, -1.45));
  world.scene.add(buildPan(steel, handle, 0xff5a1f, 1.45));

  // Two physical thermometer dials standing behind pans.
  const mkDial = (x, label, minL, maxL, hot) => {
    const g = new THREE.Group();
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.35, 14), steel);
    stem.position.set(x, 0.9, -1.25);
    g.add(stem);
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.46, 0.16, 32), steel);
    body.rotation.x = Math.PI / 2;
    body.position.set(x, 1.62, -1.25);
    body.castShadow = true;
    g.add(body);
    const face = new THREE.Mesh(new THREE.CircleGeometry(0.41, 32), new THREE.MeshBasicMaterial({ map: makeDialGaugeTex(label, minL, maxL, hot) }));
    face.position.set(x, 1.62, -1.16);
    g.add(face);
    const piv = new THREE.Group();
    piv.position.set(x, 1.62, -1.145);
    const ndl = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.28, 0.02), new THREE.MeshBasicMaterial({ color: 0xdc2626 }));
    ndl.position.y = 0.11;
    piv.add(ndl);
    g.add(piv);
    world.scene.add(g);
    return { piv, group: g };
  };
  needleCold = mkDial(-1.45, 'دافئة', '50', '150', false).piv;
  const hotDial = mkDial(1.45, 'ساخنة', '100', '260', true);
  needleHot = hotDial.piv;
  dialHotGroup = hotDial.group;

  // Left pan flat boiling water puddle (vivid blue for crystal clarity!).
  coldPuddle = new THREE.Mesh(
    new THREE.CylinderGeometry(0.58, 0.65, 0.09, 32),
    new THREE.MeshPhysicalMaterial({ color: 0x0284c7, roughness: 0.14, metalness: 0.08, clearcoat: 1.0 })
  );
  coldPuddle.position.set(-1.45, 0.52, 0);
  world.scene.add(coldPuddle);

  // Right pan hovering sapphire-crystal water pearl (never bleached white!).
  hotPearl = new THREE.Mesh(
    new THREE.SphereGeometry(0.36, 32, 24),
    new THREE.MeshPhysicalMaterial({
      color: 0x0ea5e9,
      roughness: 0.06,
      metalness: 0.12,
      clearcoat: 1.0,
      clearcoatRoughness: 0.03,
      reflectivity: 1.0,
    })
  );
  hotPearl.scale.set(1.22, 0.72, 1.18);
  hotPearl.position.set(1.45, 0.94, 0);
  hotPearl.castShadow = true;
  world.scene.add(hotPearl);

  // Luminous cyan vapor cushion ring strictly under the levitating right pearl!
  vaporCushion = new THREE.Mesh(
    new THREE.CylinderGeometry(0.42, 0.48, 0.11, 32),
    new THREE.MeshStandardMaterial({ color: 0x22d3ee, emissive: 0x06b6d4, emissiveIntensity: 1.4, transparent: true, opacity: 0.9 })
  );
  vaporCushion.position.set(1.45, 0.56, 0);
  world.scene.add(vaporCushion);

  // Heat wave rings above left vs right during comparison shot.
  cutRingLeft = new THREE.Mesh(new THREE.TorusGeometry(0.58, 0.035, 10, 32), new THREE.MeshBasicMaterial({ color: 0x2563eb }));
  cutRingLeft.rotation.x = Math.PI / 2;
  cutRingLeft.position.set(-1.45, 0.62, 0);
  world.scene.add(cutRingLeft);

  cutRingRight = new THREE.Mesh(new THREE.TorusGeometry(0.58, 0.035, 10, 32), new THREE.MeshBasicMaterial({ color: 0xf97316 }));
  cutRingRight.rotation.x = Math.PI / 2;
  cutRingRight.position.set(1.45, 0.62, 0);
  world.scene.add(cutRingRight);

  // Rising steam puffs above left pan.
  steamMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.11, 10, 10),
    new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.82, roughness: 0.9 }),
    30
  );
  world.scene.add(steamMesh);

  // Sparkling splash droplets jumping around left puddle.
  splashMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.055, 10, 10),
    new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.1, metalness: 0.1 }),
    24
  );
  world.scene.add(splashMesh);

  return { webglRenderer: 'Three.js 0.188 PBR Kitchen Lab' };
}

export function render(t) {
  const { index, shot } = evalCameraRig(camera, shotConfigs, t);
  if (index !== curWallIdx) {
    world.wallMat.map = bgTextures[index];
    world.wallMat.needsUpdate = true;
    world.scene.background.set(shot.bg[0]);
    world.scene.fog.color.set(shot.bg[0]);
    curWallIdx = index;
  }
  if (dialHotGroup) dialHotGroup.visible = (index !== 3);

  // Dial needles oscillate near realistic temperatures.
  needleCold.rotation.z = 0.65 + Math.sin(t * 2.0) * 0.05;
  needleHot.rotation.z = -1.55 + Math.sin(t * 3.1) * 0.04;

  // Right pearl glides smoothly in a figure-8 cushion with subtle squash/stretch.
  const glide = 0.24;
  hotPearl.position.x = 1.45 + Math.sin(t * 1.9) * glide;
  hotPearl.position.z = Math.sin(t * 3.8) * 0.12;
  const bounce = Math.abs(Math.sin(t * 4.2)) * 0.09;
  hotPearl.position.y = 0.81 + bounce;
  const sq = 1.0 + Math.sin(t * 8.4) * 0.07;
  hotPearl.scale.set(1.22 * sq, 0.72 / sq, 1.18 * sq);

  vaporCushion.position.x = hotPearl.position.x;
  vaporCushion.position.z = hotPearl.position.z;
  vaporCushion.material.opacity = 0.72 + Math.sin(t * 10.0) * 0.2;
  vaporCushion.scale.setScalar(0.95 + Math.sin(t * 7.0) * 0.08);

  // Left puddle violently boils and flattens.
  const boil = 1.0 + Math.sin(t * 16.0) * 0.08;
  coldPuddle.scale.set(boil, 1.0 + Math.cos(t * 19.0) * 0.2, 2.0 - boil);

  // Subtle comparison pulse rings.
  const ringS = 1.0 + ((t * 0.9) % 1.0) * 0.55;
  cutRingLeft.scale.setScalar(ringS);
  cutRingRight.scale.setScalar(1.0 + (((t * 0.9) + 0.5) % 1.0) * 0.55);

  for (let i = 0; i < 30; i++) {
    const ph = (t * 0.85 + i / 30) % 1.0;
    const ang = i * 2.1 + t;
    DUMMY.position.set(
      -1.45 + Math.cos(ang) * (0.15 + ph * 0.55),
      0.66 + ph * 1.95,
      Math.sin(ang) * (0.15 + ph * 0.45)
    );
    DUMMY.scale.setScalar((0.35 + ph * 1.15) * (1.0 - ph * 0.65));
    DUMMY.updateMatrix();
    steamMesh.setMatrixAt(i, DUMMY.matrix);
  }
  steamMesh.instanceMatrix.needsUpdate = true;

  for (let i = 0; i < 24; i++) {
    const ph = (t * 1.65 + i * 0.27) % 1.0;
    const arc = Math.sin(ph * Math.PI);
    const a = i * 1.37;
    const r = 0.22 + ph * 0.68;
    DUMMY.position.set(-1.45 + Math.cos(a) * r, 0.54 + arc * (0.35 + (i % 4) * 0.14), Math.sin(a) * r);
    DUMMY.scale.setScalar(0.6 + arc * 0.6);
    DUMMY.updateMatrix();
    splashMesh.setMatrixAt(i, DUMMY.matrix);
  }
  splashMesh.instanceMatrix.needsUpdate = true;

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
  return [0.0, 5.2 * f, 10.8 * f, 16.5 * f, 22.8 * f, 28.8 * f];
}

export default { init, render, drawOverlay, getShotSchedule };
