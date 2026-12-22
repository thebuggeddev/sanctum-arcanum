import * as THREE from 'three/webgpu';
import {
  clamp,
  color,
  float,
  length,
  pow,
  sin,
  uv,
  positionLocal,
  positionWorld,
  vec3,
} from 'three/tsl';
import { bindMaterials, shaderUniforms } from './materials.js';
import {
  createGodRays,
  createDustMotes,
  createCandleSystem,
  createFloorRuneSeal,
  createSkyDome,
  createBrazierFlames,
  createPrayerFlagLines,
  createRainSystem,
  createSnowSystem,
  createSteamPlumes,
  createVolumetricCone,
} from './vfx.js';

const N_BAYS = 10;
const BAY_ANGLE = (Math.PI * 2) / N_BAYS;
const R_PILASTER = 6.8;
const R_WALL = 7.12;

function bToT(bx, by, bz) {
  return new THREE.Vector3(bx, bz, -by);
}
function bayAngleBlender(bayIdx) {
  return Math.PI * 0.5 - bayIdx * BAY_ANGLE;
}
function placeInBay(obj, bayIdx, radius, y = 0) {
  const ang = bayAngleBlender(bayIdx);
  obj.position.set(Math.cos(ang) * radius, y, -Math.sin(ang) * radius);
  obj.lookAt(0, y, 0);
}

function pushOutOfBoxes(v, boxes, pad = 0.58) {
  for (const b of boxes) {
    if (v.x > b.minX - pad && v.x < b.maxX + pad && v.z > b.minZ - pad && v.z < b.maxZ + pad) {
      const dxL = Math.abs(v.x - (b.minX - pad));
      const dxR = Math.abs(b.maxX + pad - v.x);
      const dzF = Math.abs(v.z - (b.minZ - pad));
      const dzB = Math.abs(b.maxZ + pad - v.z);
      const mn = Math.min(dxL, dxR, dzF, dzB);
      if (mn === dxL) v.x = b.minX - pad;
      else if (mn === dxR) v.x = b.maxX + pad;
      else if (mn === dzF) v.z = b.minZ - pad;
      else v.z = b.maxZ + pad;
    }
  }
}

/**
 * 1. SANCTUM ARCANUM — Upgraded grand mystic dome rotunda with ornate crimson-gold medallion rug,
 *    grand spinning brass gyroscope chandelier, 4 blazing tripod fire braziers, luminous seal window,
 *    8 packed 3D bookshelves, spinning armillary, and 4 glowing relic vitrines!
 */
export function buildSanctumRealm(models, materials, textures, isUltra) {
  const group = new THREE.Group();

  // Rich moody theatrical warm-vs-cool lighting (dramatic shadows, zero floor washout!)
  const hemi = new THREE.HemisphereLight(0xffddb0, 0x24140a, 0.46);
  group.add(hemi);

  const sun = new THREE.SpotLight(0xffd088, 48, 22, Math.PI * 0.44, 0.65, 1.55);
  sun.position.set(1.2, 4.6, -9.2);
  sun.target.position.set(-0.9, 0.2, 1.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(isUltra ? 2048 : 1024, isUltra ? 2048 : 1024);
  sun.shadow.camera.near = 1.5;
  sun.shadow.camera.far = 20.0;
  sun.shadow.bias = -0.0005;
  sun.shadow.normalBias = 0.025;
  group.add(sun, sun.target);

  const keyDir = new THREE.DirectionalLight(0xffd28e, 0.62);
  keyDir.position.set(2.0, 5.4, -8.5);
  group.add(keyDir);

  // Subtle cool sapphire rim fill from rear entrance transom for warm-vs-cool cinema contrast
  const coolRim = new THREE.DirectionalLight(0x5282c8, 0.38);
  coolRim.position.set(-3.0, 4.0, 7.5);
  group.add(coolRim);

  // Grand overhead chandelier light + 4 perimeter warm candle pools
  const chandelierLight = new THREE.PointLight(0xffb454, 13.5, 15, 1.55);
  chandelierLight.position.set(0, 5.05, 0);
  group.add(chandelierLight);

  const candleLights = [];
  [
    [-3.9, 3.6, -2.5],
    [3.9, 3.6, -2.5],
    [-4.1, 3.3, 2.8],
    [4.1, 3.3, 2.8],
  ].forEach(([x, y, z], i) => {
    const pl = new THREE.PointLight(0xff9c3e, 8.2, 12.5, 1.65);
    pl.position.set(x, y, z);
    pl.userData = { phase: i * 1.9 };
    group.add(pl);
    candleLights.push(pl);
  });

  // Relic jewel accent pools (emerald eye, amber orrery, vivid crimson mantle!)
  const eyeLight = new THREE.PointLight(0x22ff8c, 5.2, 4.6, 1.75);
  eyeLight.position.set(-4.35, 1.65, -3.18);
  const orreryLight = new THREE.PointLight(0xffa838, 4.6, 4.6, 1.75);
  orreryLight.position.set(4.35, 1.65, -3.18);
  const cloakLight = new THREE.PointLight(0xff4a32, 6.2, 4.8, 1.65);
  cloakLight.position.set(-4.85, 2.15, 1.65);
  group.add(eyeLight, orreryLight, cloakLight);

  // Rotunda architecture
  bindMaterials(models.rotunda.scene, materials, { castShadow: true, receiveShadow: true });
  models.rotunda.scene.traverse((o) => {
    if (o.isMesh && (o.name.includes('Floor') || o.name.includes('Shell'))) o.castShadow = false;
  });
  group.add(models.rotunda.scene);

  // Ornate crimson-gold circular medallion rug centered on parquet!
  bindMaterials(models.sanctum_rug.scene, materials, { castShadow: false, receiveShadow: true });
  group.add(models.sanctum_rug.scene);

  // Grand suspended rotating brass gyroscope chandelier hanging from oculus apex!
  bindMaterials(models.sanctum_chandelier.scene, materials, { castShadow: false, receiveShadow: false });
  models.sanctum_chandelier.scene.position.set(0, 5.45, 0);
  group.add(models.sanctum_chandelier.scene);
  const gyroA = models.sanctum_chandelier.scene.getObjectByName('Chandelier_GyroA');
  const gyroB = models.sanctum_chandelier.scene.getObjectByName('Chandelier_GyroB');
  const chWheel = models.sanctum_chandelier.scene.getObjectByName('Chandelier_Wheel');

  // 4 blazing standing bronze tripod fire braziers framing the rug wide of the portal!
  bindMaterials(models.sanctum_brazier.scene, materials);
  const brazierCoords = [
    [-3.95, -2.55],
    [3.95, -2.55],
    [-3.55, 2.95],
    [3.55, 2.95],
  ];
  const brazierFlamePts = [];
  brazierCoords.forEach(([x, z], i) => {
    const br = models.sanctum_brazier.scene.clone(true);
    br.position.set(x, 0, z);
    br.rotation.y = i * 1.1;
    group.add(br);
    brazierFlamePts.push(new THREE.Vector3(x, 1.48, z));
    const bl = new THREE.PointLight(0xff7818, 9.2, 6.8, 1.75);
    bl.position.set(x, 1.65, z);
    bl.userData = { phase: i * 2.3 + 0.7 };
    group.add(bl);
    candleLights.push(bl);
  });
  createBrazierFlames(group, brazierFlamePts);

  // Hero Circular Seal Window (casts iconic rose-lattice shadow!)
  bindMaterials(models.seal_window.scene, materials, { castShadow: true, receiveShadow: false });
  models.seal_window.scene.position.set(0, 2.88, -7.55);
  group.add(models.seal_window.scene);

  // Grand Double Entrance Doors (Bay 5) — 10-gon chord apothem is R_WALL * cos(18°) ≈ 6.77m, so sit cleanly inward at 6.48m!
  bindMaterials(models.entrance_doors.scene, materials);
  const apothem = R_WALL * Math.cos(BAY_ANGLE * 0.5);
  placeInBay(models.entrance_doors.scene, 5, apothem - 0.24, 0);
  group.add(models.entrance_doors.scene);

  // 8 Tall Mahogany Bookshelves flush inside the flat 10-gon wall chords
  bindMaterials(models.bookshelf_a.scene, materials);
  bindMaterials(models.bookshelf_b.scene, materials);
  [1, 2, 3, 4, 6, 7, 8, 9].forEach((bayIdx, i) => {
    const shelf = (i % 2 === 0 ? models.bookshelf_a.scene : models.bookshelf_b.scene).clone(true);
    placeInBay(shelf, bayIdx, apothem - 0.34, 0);
    group.add(shelf);
  });

  // Hero Spinning Armillary Sphere & Globe
  bindMaterials(models.armillary.scene, materials);
  models.armillary.scene.position.copy(bToT(2.15, 5.15, 0));
  models.armillary.scene.rotation.y = -0.55;
  group.add(models.armillary.scene);
  const armOuter = models.armillary.scene.getObjectByName('RingOuter');
  const armMid = models.armillary.scene.getObjectByName('RingMid');
  const armInner = models.armillary.scene.getObjectByName('RingInner');

  bindMaterials(models.globe_stand.scene, materials);
  models.globe_stand.scene.position.copy(bToT(-2.25, 5.35, 0));
  group.add(models.globe_stand.scene);
  const globeSphere = models.globe_stand.scene.getObjectByName('Globe_Sphere');

  // 4 Hero Relic Vitrines
  const animatedRelics = [];
  const placeVitrine = (gltf, angDeg, radius, spinSpeed, bobAmp) => {
    bindMaterials(gltf.scene, materials);
    const a = THREE.MathUtils.degToRad(90 - angDeg);
    gltf.scene.position.set(Math.cos(a) * radius, 0, -Math.sin(a) * radius);
    gltf.scene.lookAt(0, 0, 0);
    group.add(gltf.scene);
    const hero = gltf.scene.getObjectByName('Relic_Hero');
    if (hero) animatedRelics.push({ obj: hero, baseY: hero.position.y, spinSpeed, bobAmp, phase: angDeg * 0.05 });
  };
  placeVitrine(models.vitrine_eye, -54, 5.38, 0.55, 0.035);
  placeVitrine(models.vitrine_orrery, 54, 5.38, 0.42, 0.0);
  placeVitrine(models.vitrine_cloak, -108, 5.38, 0.14, 0.03);
  placeVitrine(models.vitrine_monolith, 108, 5.38, 0.65, 0.045);

  // 2 Grimoire Lecterns
  bindMaterials(models.lectern.scene, materials);
  [-144, 144].forEach((deg) => {
    const l = models.lectern.scene.clone(true);
    const a = THREE.MathUtils.degToRad(90 - deg);
    l.position.set(Math.cos(a) * 5.22, 0, -Math.sin(a) * 5.22);
    l.lookAt(0, 0, 0);
    group.add(l);
  });

  // Floor Book Stacks
  bindMaterials(models.book_stack.scene, materials);
  [[-1.95, 5.95, 0.4], [1.55, 5.92, -0.9], [-5.35, 2.25, 1.2], [5.28, -2.55, -0.5]].forEach(([bx, by, ry]) => {
    const st = models.book_stack.scene.clone(true);
    st.position.copy(bToT(bx, by, 0));
    st.rotation.y = ry;
    group.add(st);
  });

  // Wall Sconces + collect flame tips (plus 12 chandelier candle tips!)
  bindMaterials(models.sconce.scene, materials);
  const extraFlames = [];
  for (const k of [0, 1, 2, 4, 6, 8]) {
    const ang = bayAngleBlender(k) + BAY_ANGLE * 0.5;
    const sc = models.sconce.scene.clone(true);
    const rMount = R_PILASTER - 0.21;
    sc.position.set(Math.cos(ang) * rMount, 2.38, -Math.sin(ang) * rMount);
    sc.lookAt(0, 2.38, 0);
    group.add(sc);
    sc.updateMatrixWorld(true);
    for (const sx of [-0.16, 0.16]) {
      extraFlames.push(new THREE.Vector3(sx, 0.30, 0.24).applyMatrix4(sc.matrixWorld));
    }
  }
  for (let k = 0; k < 12; k++) {
    const a = (k * Math.PI) / 6;
    extraFlames.push(new THREE.Vector3(Math.cos(a) * 1.83, 5.45 + 0.24, Math.sin(a) * 1.83));
  }

  // Sanctum VFX
  const godRays = createGodRays(group);
  createDustMotes(group, isUltra ? 540 : 290);
  bindMaterials(models.candle.scene, materials, { castShadow: false, receiveShadow: false });
  const candles = createCandleSystem(group, models.candle, extraFlames);
  const floorSeal = createFloorRuneSeal(group, textures.rune_mandala);

  return {
    id: 'sanctum',
    index: 0,
    name: 'Sanctum Arcanum',
    subtitle: 'Keeper’s Rotunda',
    group,
    spawn: new THREE.Vector3(0.35, 1.82, 4.45),
    lookAt: new THREE.Vector3(-0.15, 2.45, -5.8),
    defaultPortalPos: new THREE.Vector3(-1.82, 1.82, -2.05),
    defaultPortalLook: new THREE.Vector3(0.4, 1.82, 4.4),
    bgColor: new THREE.Color(0x100a07),
    fogColor: new THREE.Color(0x1a110b),
    fogDensity: 0.022,
    exposure: 0.96,
    rainMix: 0.0,
    puddleTint: new THREE.Color(0xffb86c),
    floorSeal,
    riftSpots: [
      { pos: new THREE.Vector3(2.95, 2.45, -1.85), mirrorOnly: false },
      { pos: new THREE.Vector3(-2.85, 2.65, 1.25), mirrorOnly: true },
    ],
    relics: [
      { name: 'Celestial Armillary Sphere', desc: 'Tracks the convergence of the four connected realms.', pos: new THREE.Vector3(2.15, 1.4, -5.15), radius: 2.3 },
      { name: 'Eye of Chronos', desc: 'Emerald temporal relic. Press T to freeze time across any realm.', pos: new THREE.Vector3(-4.35, 1.5, -3.18), radius: 2.2 },
      { name: 'Grand Solar Orrery', desc: 'A clockwork cosmos forged to detect dimensional fractures.', pos: new THREE.Vector3(4.35, 1.5, -3.18), radius: 2.2 },
      { name: 'Mantle of the Veil', desc: 'Woven crimson damask said to choose its own keeper.', pos: new THREE.Vector3(-5.12, 1.6, 1.68), radius: 2.3 },
      { name: 'Obsidian Threshold Shard', desc: 'Carved from the fractured boundary of the Mirror Dimension.', pos: new THREE.Vector3(5.12, 1.6, 1.68), radius: 2.2 },
      { name: 'Codex of the Threshold', desc: 'Illuminated Sling-Ring diagrams. Press R to dial a realm, E to conjure.', pos: new THREE.Vector3(-3.05, 1.3, 4.25), radius: 2.2 },
    ],
    clampPos(v) {
      const r = Math.hypot(v.x, v.z);
      if (r > 4.65) {
        v.x = (v.x / r) * 4.65;
        v.z = (v.z / r) * 4.65;
      }
      // Keep out of 4 standing braziers
      for (const [bx, bz] of brazierCoords) {
        const dx = v.x - bx, dz = v.z - bz, d = Math.hypot(dx, dz);
        if (d < 0.78 && d > 0.001) {
          v.x = bx + (dx / d) * 0.78;
          v.z = bz + (dz / d) * 0.78;
        }
      }
    },
    update(dt, realTime, simTime, mirrorMix, chronoMix) {
      shaderUniforms.uWindowTint.value.setHex(0xffdf9e).lerp(new THREE.Color(0x70dcff), mirrorMix);
      shaderUniforms.uWindowStrength.value = 2.65 - mirrorMix * 0.35;
      godRays.uIntensity.value = 0.28 + mirrorMix * 0.08;
      sun.color.setHex(0xffd088).lerp(new THREE.Color(0x78d8ff), mirrorMix);
      keyDir.color.setHex(0xffd28e).lerp(new THREE.Color(0x78d8ff), mirrorMix);

      for (const cl of candleLights) {
        const f = 0.90 + Math.sin(realTime * 7.4 + cl.userData.phase) * 0.07 + Math.sin(realTime * 13.7 + cl.userData.phase) * 0.04;
        cl.intensity = (cl.distance < 8 ? 9.2 : 8.2) * f;
      }
      chandelierLight.intensity = 13.5 * (0.95 + Math.sin(realTime * 5.2) * 0.05);

      if (gyroA) { gyroA.rotation.y = simTime * 0.28; gyroA.rotation.x = Math.sin(simTime * 0.4) * 0.18; }
      if (gyroB) { gyroB.rotation.y = -simTime * 0.62; gyroB.rotation.z = simTime * 0.35; }
      if (chWheel) chWheel.rotation.y = simTime * 0.04;
      if (armOuter) armOuter.rotation.y = simTime * 0.24;
      if (armMid) { armMid.rotation.x = simTime * 0.36; armMid.rotation.z = simTime * 0.19; }
      if (armInner) armInner.rotation.y = -simTime * 0.58;
      if (globeSphere) globeSphere.rotation.y = simTime * 0.15;
      for (const rel of animatedRelics) {
        rel.obj.rotation.y = simTime * rel.spinSpeed;
        if (rel.bobAmp > 0) rel.obj.position.y = rel.baseY + Math.sin(simTime * 1.8 + rel.phase) * rel.bobAmp;
      }
      candles.update(simTime);
      floorSeal.update(dt, simTime, mirrorMix, chronoMix);
    },
  };
}

/**
 * 2. KYRAT SKY-SHRINE (Far Cry 4–inspired Himalayan Mountain Cliffside Outpost!)
 */
export function buildKyratRealm(models, materials, textures, isUltra) {
  const group = new THREE.Group();
  group.visible = false;

  createSkyDome(group, {
    topHex: 0x3b6fa8,
    midHex: 0xc2d4e3,
    botHex: 0xffe2ba,
    sunDir: new THREE.Vector3(-0.32, 0.24, -0.92),
    sunHex: 0xffd796,
    sunSize: 0.055,
    cloudStrength: 0.42,
    cloudTint: 0xfff3e0,
  });

  // Crisp golden-hour Himalayan sunrise lighting
  const hemi = new THREE.HemisphereLight(0xb8d8f8, 0x4d4336, 1.05);
  group.add(hemi);

  const sun = new THREE.DirectionalLight(0xffd79a, 3.6);
  sun.position.set(-16, 14, -22);
  sun.castShadow = true;
  sun.shadow.mapSize.set(isUltra ? 2048 : 1024, isUltra ? 2048 : 1024);
  sun.shadow.camera.left = -16;
  sun.shadow.camera.right = 16;
  sun.shadow.camera.top = 16;
  sun.shadow.camera.bottom = -16;
  sun.shadow.camera.near = 2;
  sun.shadow.camera.far = 65;
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.04;
  group.add(sun);

  const bounce = new THREE.DirectionalLight(0x8bb8e8, 0.85);
  bounce.position.set(14, 6, 18);
  group.add(bounce);

  // Terrain plateau + towering 360° snow-capped Himalayan mountain range (smooth TSL rock-to-snow blend!)
  bindMaterials(models.kyrat_terrain.scene, materials, { castShadow: false, receiveShadow: true });
  models.kyrat_terrain.scene.traverse((o) => {
    if (o.isMesh && o.name.includes('Mountains')) {
      o.material = materials.Mat_MountainBlend;
    }
  });
  group.add(models.kyrat_terrain.scene);

  // Hero Carved Stone Stupa (left-of-center overlooking the misty valley, matching preview!)
  bindMaterials(models.kyrat_stupa.scene, materials);
  models.kyrat_stupa.scene.position.set(-4.2, -0.05, -2.4);
  models.kyrat_stupa.scene.rotation.y = 0.52;
  group.add(models.kyrat_stupa.scene);
  const lampGlow = new THREE.PointLight(0xffa438, 9.5, 6.5, 1.6);
  lampGlow.position.set(-3.4, 1.45, -1.2);
  group.add(lampGlow);

  // Rugged 2-Story Far Cry Outpost Watchtower (right-of-center overlooking trail!)
  bindMaterials(models.kyrat_watchtower.scene, materials);
  models.kyrat_watchtower.scene.position.set(4.85, -0.05, -1.85);
  models.kyrat_watchtower.scene.rotation.y = -0.46;
  group.add(models.kyrat_watchtower.scene);

  // Multi-tier 3D Himalayan Deodar Pine Trees (real curved branching trunks + 68 curved bough cards each!)
  bindMaterials(models.kyrat_pine.scene, materials, { castShadow: true, receiveShadow: true });
  const pineSpecs = [
    [-9.2, -0.2, -4.5, 1.18, 0.2],
    [-8.6, 0.0, 2.2, 0.96, 1.7],
    [-6.8, 0.2, 7.6, 1.12, 2.8],
    [9.4, 0.0, -3.8, 1.24, 0.9],
    [8.8, 0.1, 3.4, 1.05, 3.4],
    [5.8, 0.4, 8.8, 1.15, 1.1],
    [-1.4, 0.8, 10.6, 1.28, 4.1],
    [-11.4, -2.2, -10.5, 1.08, 0.5],
    [11.8, -1.8, -9.8, 1.16, 2.2],
    [-1.6, -4.6, -11.2, 0.92, 3.9],
  ];
  pineSpecs.forEach(([x, y, z, s, ry]) => {
    const p = models.kyrat_pine.scene.clone(true);
    p.position.set(x, y, z);
    p.scale.setScalar(s);
    p.rotation.y = ry;
    group.add(p);
  });

  // Mossy Sculpted Cliff Boulders
  bindMaterials(models.kyrat_rock.scene, materials);
  [
    [7.4, -0.1, 1.8, 1.4, 0.4],
    [6.6, -0.1, -6.2, 1.8, 2.1],
    [-7.8, -0.1, -6.4, 1.65, 1.3],
    [-7.4, 0.0, -0.4, 1.05, 3.0],
    [2.2, -0.2, 6.8, 0.95, 0.8],
    [-4.6, 0.1, 6.2, 1.2, 4.2],
  ].forEach(([x, y, z, s, ry]) => {
    const r = models.kyrat_rock.scene.clone(true);
    r.position.set(x, y, z);
    r.scale.setScalar(s);
    r.rotation.y = ry;
    group.add(r);
  });

  // Tall Timber Prayer-Flag Poles + Vibrant Fluttering 5-Color Prayer Flag Lines!
  bindMaterials(models.kyrat_pole.scene, materials);
  const polePts = [
    new THREE.Vector3(-1.1, 0, -5.8),
    new THREE.Vector3(-7.6, 0, -3.2),
    new THREE.Vector3(7.2, 0, -5.2),
    new THREE.Vector3(-6.2, 0, 3.6),
    new THREE.Vector3(6.8, 0, 4.2),
  ];
  polePts.forEach((p, i) => {
    const po = models.kyrat_pole.scene.clone(true);
    po.position.copy(p);
    po.rotation.set((i % 2 ? 0.05 : -0.04), i * 1.2, (i % 3 ? -0.04 : 0.03));
    group.add(po);
  });

  const towerTop = new THREE.Vector3(4.85, 5.15, -1.85);
  const stupaTip = new THREE.Vector3(-4.2, 4.65, -2.4);
  createPrayerFlagLines(group, [
    { a: new THREE.Vector3(-1.1, 5.7, -5.8), b: towerTop, sag: 0.95, count: 22 },
    { a: new THREE.Vector3(-1.1, 4.9, -5.8), b: new THREE.Vector3(7.2, 5.5, -5.2), sag: 1.1, count: 24 },
    { a: new THREE.Vector3(-1.1, 5.6, -5.8), b: new THREE.Vector3(-7.6, 5.5, -3.2), sag: 0.85, count: 20 },
    { a: stupaTip, b: new THREE.Vector3(-6.2, 5.6, 3.6), sag: 0.9, count: 18 },
    { a: towerTop, b: new THREE.Vector3(6.8, 5.6, 4.2), sag: 0.85, count: 18 },
    { a: new THREE.Vector3(-1.1, 5.4, -5.8), b: new THREE.Vector3(6.8, 4.9, 4.2), sag: 1.35, count: 26 },
  ]);

  // Cliffside rustic rope-and-post railing along the north edge
  bindMaterials(models.kyrat_fence.scene, materials);
  [[-0.4, -6.9, 0.12], [2.1, -7.2, -0.08], [4.6, -6.9, -0.25], [-2.9, -6.6, 0.22]].forEach(([x, z, ry]) => {
    const fn = models.kyrat_fence.scene.clone(true);
    fn.position.set(x, -0.04, z);
    fn.rotation.y = ry;
    group.add(fn);
  });

  // True tapered multi-blade 3D curved alpine grass tufts (7 narrow curved blades fanning out per clump!)
  const makeGrassTuftGeo = () => {
    const pos = [];
    const uvs = [];
    const blades = 7;
    for (let b = 0; b < blades; b++) {
      const a = (b / blades) * Math.PI * 2 + (b % 2) * 0.35;
      const lean = 0.14 + (b % 3) * 0.06;
      const h = 0.24 + (b % 4) * 0.07;
      const w0 = 0.024;
      const w1 = 0.011;
      const ca = Math.cos(a), sa = Math.sin(a);
      const tx = -sa, tz = ca;
      const rx = ca * 0.04, rz = sa * 0.04;
      const mx = rx + ca * lean * 0.42, mz = rz + sa * lean * 0.42, my = h * 0.52;
      const ex = rx + ca * lean, ez = rz + sa * lean, ey = h;
      // Lower quad (2 tris)
      pos.push(
        rx - tx * w0, 0, rz - tz * w0,  rx + tx * w0, 0, rz + tz * w0,  mx + tx * w1, my, mz + tz * w1,
        rx - tx * w0, 0, rz - tz * w0,  mx + tx * w1, my, mz + tz * w1,  mx - tx * w1, my, mz - tz * w1,
      );
      uvs.push(0, 0, 1, 0, 1, 0.5, 0, 0, 1, 0.5, 0, 0.5);
      // Tapered pointed tip triangle
      pos.push(mx - tx * w1, my, mz - tz * w1,  mx + tx * w1, my, mz + tz * w1,  ex, ey, ez);
      uvs.push(0, 0.5, 1, 0.5, 0.5, 1);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.computeVertexNormals();
    return g;
  };
  const gGeo = makeGrassTuftGeo();
  const gMat = new THREE.MeshStandardNodeMaterial({ color: 0x62703c, roughness: 0.9, side: THREE.DoubleSide });
  const gWave = sin(shaderUniforms.uSimTime.mul(2.8).add(positionWorld.x).add(positionWorld.z)).mul(0.06).mul(uv().y);
  gMat.positionNode = positionLocal.add(vec3(gWave, float(0), float(0)));
  const gCount = isUltra ? 340 : 190;
  const gInst = new THREE.InstancedMesh(gGeo, gMat, gCount);
  const dummy = new THREE.Object3D();
  for (let i = 0; i < gCount; i++) {
    const a = i * 2.39996;
    const r = 4.2 + (((i * 19) % 100) / 100) * 5.6;
    const gx = Math.cos(a) * r;
    const gz = Math.sin(a) * r * 0.78 - 0.8;
    const onSpawn = Math.hypot(gx + 0.3, gz - 5.2) < 2.6;
    const onPath = Math.abs(gx) < 1.35 && gz > -3.5 && gz < 5.5;
    if (onSpawn || onPath || Math.hypot(gx + 4.2, gz + 2.4) < 2.45 || Math.hypot(gx - 4.85, gz + 1.85) < 2.35) {
      dummy.scale.setScalar(0.001);
    } else {
      dummy.position.set(gx, -0.02, gz);
      dummy.rotation.set(0, a * 3, 0);
      dummy.scale.setScalar(0.75 + (i % 5) * 0.22);
    }
    dummy.updateMatrix();
    gInst.setMatrixAt(i, dummy.matrix);
  }
  gInst.instanceMatrix.needsUpdate = true;
  group.add(gInst);

  // Soft drifting Himalayan valley mist clouds floating BELOW the cliff edge!
  const cloudMat = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false });
  const cd = length(uv().sub(0.5)).mul(2.0);
  cloudMat.colorNode = color(0xe8eff5);
  cloudMat.opacityNode = pow(clamp(float(1.0).sub(cd), 0.0, 1.0), 1.9).mul(0.28);
  const valleyClouds = [];
  for (let i = 0; i < 16; i++) {
    const sp = new THREE.Sprite(cloudMat);
    const a = (i / 16) * Math.PI * 2;
    const r = 24 + (i % 3) * 18;
    sp.position.set(Math.cos(a) * r, -7 - (i % 4) * 3.2, Math.sin(a) * r - 12);
    sp.scale.set(32 + (i % 3) * 14, 11 + (i % 2) * 5, 1);
    group.add(sp);
    valleyClouds.push({ sp, baseX: sp.position.x, spd: 0.4 + (i % 4) * 0.25, ph: i });
  }

  createSnowSystem(group, isUltra ? 420 : 220);

  const colliders = [
    { minX: -6.1, maxX: -2.2, minZ: -4.4, maxZ: -0.4 }, // stupa
    { minX: 2.9, maxX: 6.8, minZ: -3.7, maxZ: 0.4 },    // watchtower
  ];

  return {
    id: 'kyrat',
    index: 1,
    name: 'Kyrat Sky-Shrine',
    subtitle: 'Himalayan Overlook · 3,400 m',
    group,
    spawn: new THREE.Vector3(-0.3, 1.82, 5.8),
    lookAt: new THREE.Vector3(0.1, 2.35, -6.0),
    defaultPortalPos: new THREE.Vector3(0.2, 1.82, -4.15),
    defaultPortalLook: new THREE.Vector3(-0.3, 1.82, 5.8),
    bgColor: new THREE.Color(0x9ab8d4),
    fogColor: new THREE.Color(0xc2d0de),
    fogDensity: 0.0052,
    exposure: 1.04,
    rainMix: 0.0,
    puddleTint: new THREE.Color(0xffe0b2),
    riftSpots: [
      { pos: new THREE.Vector3(0.4, 2.85, -5.2), mirrorOnly: false },
      { pos: new THREE.Vector3(-4.2, 5.85, -2.4), mirrorOnly: false },
    ],
    relics: [
      { name: 'Ancient Bell-Stupa', desc: 'Carved sandstone shrine glowing with brass butter lamps.', pos: new THREE.Vector3(-4.2, 1.8, -2.4), radius: 3.6 },
      { name: 'Outpost Watchtower', desc: 'A weathered mountain lookout straddling the northern ridge.', pos: new THREE.Vector3(4.85, 2.0, -1.85), radius: 3.6 },
    ],
    clampPos(v) {
      v.x = THREE.MathUtils.clamp(v.x, -8.2, 8.2);
      v.z = THREE.MathUtils.clamp(v.z, -5.9, 7.6);
      pushOutOfBoxes(v, colliders, 0.55);
    },
    update(dt, realTime, simTime, mirrorMix) {
      sun.color.setHex(0xffd79a).lerp(new THREE.Color(0x7cd8ff), mirrorMix * 0.75);
      lampGlow.intensity = 9.5 * (0.9 + Math.sin(realTime * 11.2) * 0.1);
      for (const vc of valleyClouds) {
        vc.sp.position.x = vc.baseX + Math.sin(simTime * 0.08 * vc.spd + vc.ph) * 6.5;
      }
    },
  };
}

/**
 * 3. HARBOR DOCKYARD (Call of Duty: Shipment–inspired Rainy Dusk Cargo Yard!)
 */
export function buildDockyardRealm(models, materials, textures, isUltra) {
  const group = new THREE.Group();
  group.visible = false;

  createSkyDome(group, {
    topHex: 0x101c28,
    midHex: 0x263848,
    botHex: 0x3b4d5c,
    sunDir: new THREE.Vector3(0.4, 0.18, -0.88),
    sunHex: 0x86aac4,
    sunSize: 0.03,
    cloudStrength: 0.55,
    cloudTint: 0x455868,
  });

  // Moody twilight harbor lighting + bright cool-white & warm sodium-amber floodlights!
  const hemi = new THREE.HemisphereLight(0x6e90b0, 0x1b2228, 0.85);
  group.add(hemi);

  const moon = new THREE.DirectionalLight(0x98bddb, 1.85);
  moon.position.set(16, 22, -14);
  moon.castShadow = true;
  moon.shadow.mapSize.set(isUltra ? 2048 : 1024, isUltra ? 2048 : 1024);
  moon.shadow.camera.left = -22;
  moon.shadow.camera.right = 22;
  moon.shadow.camera.top = 22;
  moon.shadow.camera.bottom = -22;
  moon.shadow.bias = -0.0006;
  moon.shadow.normalBias = 0.04;
  group.add(moon);

  // Rain-slicked cracked asphalt ground slab with TSL mirror puddles & animated raindrop ripples!
  const gGeo = new THREE.PlaneGeometry(76, 76);
  const gUV = gGeo.attributes.uv;
  for (let i = 0; i < gUV.count; i++) gUV.setXY(i, gUV.getX(i) * 18, gUV.getY(i) * 18);
  const ground = new THREE.Mesh(gGeo, materials.Mat_WetAsphalt);
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  group.add(ground);

  // Subtle faded painted dockyard parking lane markings
  const stripeMat = new THREE.MeshBasicMaterial({ color: 0x8a8474, transparent: true, opacity: 0.28, depthWrite: false });
  [
    [0, 0.015, 0, 0.16, 26],
    [-6.2, 0.015, 0, 0.14, 24],
    [6.2, 0.015, 0, 0.14, 24],
    [0, 0.015, -7.2, 24, 0.14],
    [0, 0.015, 7.2, 24, 0.14],
  ].forEach(([x, y, z, w, d]) => {
    const sm = new THREE.Mesh(new THREE.PlaneGeometry(w, d), stripeMat);
    sm.rotation.x = -Math.PI / 2;
    sm.position.set(x, y, z);
    group.add(sm);
  });

  // 26 High-Detail Stacked 3D Corrugated Shipping Containers (iconic Shipment-style tactical lanes!)
  bindMaterials(models.cod_container.scene, materials);
  const tints = materials.containerTints;
  const colliders = [];
  const H_C = 2.59;
  const placeContainer = (x, tier, z, rotY, colorIdx) => {
    const c = models.cod_container.scene.clone(true);
    const tintMat = tints[colorIdx % tints.length];
    c.traverse((o) => {
      if (o.isMesh) {
        if (Array.isArray(o.material)) {
          o.material = o.material.map((mm) => (mm === materials.Mat_ContainerPaint ? tintMat : mm));
        } else if (o.material === materials.Mat_ContainerPaint) {
          o.material = tintMat;
        }
      }
    });
    c.position.set(x, tier * H_C, z);
    c.rotation.y = rotY;
    group.add(c);
    if (tier === 0) {
      const alongZ = Math.abs(Math.sin(rotY)) > 0.5;
      const hx = alongZ ? 1.24 : 3.04;
      const hz = alongZ ? 3.04 : 1.24;
      colliders.push({ minX: x - hx, maxX: x + hx, minZ: z - hz, maxZ: z + hz });
    }
  };

  const layout = [
    // Center flanking stacks framing a crisp central shooting lane (matching concept preview!)
    [-4.6, 0, -4.4, 0, 0], [-4.6, 1, -4.4, 0, 3], [-4.6, 2, -4.4, 0, 0],
    [-4.6, 0, -7.0, 0, 1], [-4.6, 1, -7.0, 0, 2],
    [4.6, 0, -4.4, 0, 1], [4.6, 1, -4.4, 0, 2], [4.6, 2, -4.4, 0, 0],
    [4.6, 0, -7.0, 0, 3], [4.6, 1, -7.0, 0, 4],
    // Mid-side Shipment wings
    [-9.8, 0, 0.8, Math.PI / 2, 1], [-9.8, 1, 0.8, Math.PI / 2, 0],
    [9.8, 0, 0.8, Math.PI / 2, 2], [9.8, 1, 0.8, Math.PI / 2, 3], [9.8, 2, 0.8, Math.PI / 2, 0],
    // Far back skyline stacks (forming dramatic canyon framing the looming gantry cranes!)
    [0.0, 0, -13.4, 0, 2], [0.0, 1, -13.4, 0, 0],
    [-7.2, 0, -13.4, 0, 3], [-7.2, 1, -13.4, 0, 1],
    [7.2, 0, -13.4, 0, 4], [7.2, 1, -13.4, 0, 2],
    // Rear perimeter stacks behind spawn
    [-6.6, 0, 10.2, 0, 0], [-6.6, 1, 10.2, 0, 3],
    [6.6, 0, 10.2, 0, 1], [6.6, 1, 10.2, 0, 2],
    [0.0, 0, 13.8, 0, 3],
  ];
  layout.forEach((args) => placeContainer(...args));

  // Towering Port Gantry Cranes looming in the misty twilight harbor!
  bindMaterials(models.cod_crane.scene, materials, { castShadow: false, receiveShadow: false });
  [
    [-19, 0, -25, 0.42, 1.05],
    [18, 0, -29, -0.58, 1.15],
    [2, 0, -39, 0.12, 1.25],
    [-26, 0, 16, 1.8, 1.0],
  ].forEach(([x, y, z, ry, s]) => {
    const cr = models.cod_crane.scene.clone(true);
    cr.position.set(x, y, z);
    cr.rotation.y = ry;
    cr.scale.setScalar(s);
    group.add(cr);
  });

  // 4 Tall Stadium Floodlight Masts + Volumetric Cool-White & Warm-Amber Light Cones!
  bindMaterials(models.cod_floodlight.scene, materials, { castShadow: false, receiveShadow: false });
  const masts = [
    { pos: new THREE.Vector3(-12.5, 0, -10.5), tgt: new THREE.Vector3(-2, 0, -1), hex: 0xc2e2ff, intensity: 0.24 },
    { pos: new THREE.Vector3(12.5, 0, -10.5), tgt: new THREE.Vector3(2, 0, -1), hex: 0xffc070, intensity: 0.22 },
    { pos: new THREE.Vector3(-12.5, 0, 12.5), tgt: new THREE.Vector3(-1, 0, 2), hex: 0xffb862, intensity: 0.20 },
    { pos: new THREE.Vector3(12.5, 0, 12.5), tgt: new THREE.Vector3(1, 0, 2), hex: 0xbce0ff, intensity: 0.22 },
  ];
  masts.forEach((ms) => {
    const fl = models.cod_floodlight.scene.clone(true);
    fl.position.copy(ms.pos);
    fl.lookAt(ms.tgt.x, 0, ms.tgt.z);
    group.add(fl);
    const head = ms.pos.clone().setY(11.1);
    createVolumetricCone(group, head, ms.tgt, 0.9, 6.2, ms.hex, ms.intensity);
    const pl = new THREE.PointLight(ms.hex, 85, 28, 1.5);
    pl.position.copy(head).lerp(ms.tgt, 0.2);
    group.add(pl);
  });

  // Tactical cover props: concrete Jersey barriers, wooden crates, rusted barrels, pallets
  bindMaterials(models.cod_barrier.scene, materials);
  [[-2.8, 0, 1.6, 0.12], [2.9, 0, 1.8, -0.18], [-2.6, 0, -9.8, 0.08], [3.2, 0, -9.6, -0.1], [-7.2, 0, 4.8, 1.48], [7.2, 0, 4.6, 1.62]].forEach(([x, y, z, ry]) => {
    const b = models.cod_barrier.scene.clone(true);
    b.position.set(x, y, z);
    b.rotation.y = ry;
    group.add(b);
  });
  bindMaterials(models.cod_crate.scene, materials);
  [[-5.8, 0, 4.2, 0.2], [-5.8, 1.04, 4.2, -0.1], [5.9, 0, 4.4, 0.4], [1.9, 0, -10.8, 0.15], [-2.1, 0, -10.9, 0.5]].forEach(([x, y, z, ry]) => {
    const c = models.cod_crate.scene.clone(true);
    c.position.set(x, y, z);
    c.rotation.y = ry;
    group.add(c);
  });
  bindMaterials(models.cod_barrel.scene, materials);
  [[4.2, 0, 2.5], [4.85, 0, 2.15], [4.45, 0, 3.05], [-4.8, 0, -1.8], [-5.4, 0, -2.1], [5.1, 0, -1.7]].forEach(([x, y, z], i) => {
    const br = models.cod_barrel.scene.clone(true);
    br.position.set(x, y, z);
    br.rotation.y = i * 1.3;
    group.add(br);
  });
  bindMaterials(models.cod_pallet.scene, materials);
  [[6.4, 0, 2.8, 0.3], [-6.6, 0, 2.6, -0.2], [2.4, 0, 5.2, 0.1]].forEach(([x, y, z, ry]) => {
    const p = models.cod_pallet.scene.clone(true);
    p.position.set(x, y, z);
    p.rotation.y = ry;
    group.add(p);
  });

  // 1,000+ GPU-animated slanting rain streaks!
  createRainSystem(group, isUltra ? 1100 : 620);

  return {
    id: 'dockyard',
    index: 2,
    name: 'Harbor Dockyard',
    subtitle: 'Sector 04 · Rainy Dusk',
    group,
    spawn: new THREE.Vector3(-2.35, 1.82, 8.15),
    lookAt: new THREE.Vector3(0.85, 2.35, -6.2),
    defaultPortalPos: new THREE.Vector3(0.0, 1.82, -4.6),
    defaultPortalLook: new THREE.Vector3(-2.2, 1.82, 8.1),
    bgColor: new THREE.Color(0x16222e),
    fogColor: new THREE.Color(0x1a2735),
    fogDensity: 0.017,
    exposure: 1.02,
    rainMix: 1.0,
    puddleTint: new THREE.Color(0x3a5a78),
    riftSpots: [
      { pos: new THREE.Vector3(0.0, 2.45, -1.2), mirrorOnly: false },
      { pos: new THREE.Vector3(-0.6, 3.1, -9.5), mirrorOnly: false },
    ],
    relics: [
      { name: 'Contested Cargo Lane', desc: 'Try pressing T (Chrono Seal) to freeze the entire rainstorm mid-air!', pos: new THREE.Vector3(0, 1.8, 0), radius: 2.8 },
    ],
    clampPos(v) {
      v.x = THREE.MathUtils.clamp(v.x, -11.8, 11.8);
      v.z = THREE.MathUtils.clamp(v.z, -11.6, 11.8);
      pushOutOfBoxes(v, colliders, 0.62);
    },
    update() {},
  };
}

/**
 * 4. MIDTOWN ROOFTOP (Spider-Man–inspired Rainy Golden-Hour Sunset NYC Rooftop!)
 */
export function buildRooftopRealm(models, materials, textures, isUltra) {
  const group = new THREE.Group();
  group.visible = false;

  createSkyDome(group, {
    topHex: 0x261f42,
    midHex: 0x9c5664,
    botHex: 0xffa85c,
    sunDir: new THREE.Vector3(-0.26, 0.14, -0.95),
    sunHex: 0xffb964,
    sunSize: 0.072,
    cloudStrength: 0.48,
    cloudTint: 0xffba85,
  });

  // Dramatic golden-hour coral-amber sunset vs cool twilight-violet fill!
  const hemi = new THREE.HemisphereLight(0xffb48a, 0x2b2438, 1.0);
  group.add(hemi);

  const sun = new THREE.DirectionalLight(0xffa652, 3.8);
  sun.position.set(-14, 9.5, -24);
  sun.castShadow = true;
  sun.shadow.mapSize.set(isUltra ? 2048 : 1024, isUltra ? 2048 : 1024);
  sun.shadow.camera.left = -14;
  sun.shadow.camera.right = 14;
  sun.shadow.camera.top = 14;
  sun.shadow.camera.bottom = -14;
  sun.shadow.bias = -0.0005;
  sun.shadow.normalBias = 0.03;
  group.add(sun);

  const coolFill = new THREE.DirectionalLight(0x7c86c4, 0.9);
  coolFill.position.set(14, 12, 18);
  group.add(coolFill);

  // Hero Wet Brick Rooftop
  bindMaterials(models.nyc_rooftop.scene, materials, { castShadow: true, receiveShadow: true });
  models.nyc_rooftop.scene.traverse((o) => {
    if (o.isMesh && o.name.includes('RoofDeck')) {
      o.castShadow = false;
      o.position.y = 0.04;
      o.material = materials.Mat_WetAsphalt;
    }
  });
  group.add(models.nyc_rooftop.scene);

  // Iconic Cedar-Wood Water Tower on Steel Lattice Legs (left-midground, matching preview!)
  bindMaterials(models.nyc_watertower.scene, materials);
  models.nyc_watertower.scene.position.set(-5.8, 0, -2.8);
  models.nyc_watertower.scene.rotation.y = 0.35;
  group.add(models.nyc_watertower.scene);

  // Industrial Dual-Fan HVAC Units
  bindMaterials(models.nyc_hvac.scene, materials);
  const h1 = models.nyc_hvac.scene;
  h1.position.set(-3.4, 0, 1.2);
  h1.rotation.y = 0.08;
  group.add(h1);
  const h2 = h1.clone(true);
  h2.position.set(6.8, 0, 4.6);
  h2.rotation.y = Math.PI * 0.5;
  group.add(h2);

  // Pitched Glowing Glass-and-Iron Skylight (right-foreground!)
  bindMaterials(models.nyc_skylight.scene, materials);
  models.nyc_skylight.scene.position.set(3.2, 0, 1.6);
  models.nyc_skylight.scene.rotation.y = -0.12;
  group.add(models.nyc_skylight.scene);
  const skyLight = new THREE.PointLight(0xffbe68, 12, 8.5, 1.6);
  skyLight.position.set(3.2, 1.65, 1.6);
  group.add(skyLight);

  // Red-Brick Stairwell Access Bulkhead w/ glowing caged amber lamp
  bindMaterials(models.nyc_bulkhead.scene, materials);
  models.nyc_bulkhead.scene.position.set(1.6, 0, -5.8);
  models.nyc_bulkhead.scene.rotation.y = 0.0;
  group.add(models.nyc_bulkhead.scene);
  const bulkLamp = new THREE.PointLight(0xffa942, 10, 7.5, 1.6);
  bulkLamp.position.set(2.15, 2.2, -3.9);
  group.add(bulkLamp);

  // Exhaust Vents + Billowing Rising Soft White Steam Plumes!
  bindMaterials(models.nyc_vent.scene, materials);
  const vents = [
    new THREE.Vector3(-1.4, 0, -6.2),
    new THREE.Vector3(7.6, 0, -4.4),
    new THREE.Vector3(-8.2, 0, 4.2),
    new THREE.Vector3(8.2, 0, 1.8),
  ];
  vents.forEach((vp) => {
    const v = models.nyc_vent.scene.clone(true);
    v.position.copy(vp);
    group.add(v);
  });
  createSteamPlumes(group, vents.map((v) => v.clone().setY(1.45)));

  // Sweeping Towering Manhattan-Style Skyline (64 Art-Deco & pre-war towers w/ glowing amber windows!)
  bindMaterials(models.nyc_skyscrapers.scene, materials, { castShadow: false, receiveShadow: false });
  const variants = ['Tower_A', 'Tower_B', 'Tower_C', 'Tower_D']
    .map((n) => models.nyc_skyscrapers.scene.getObjectByName(n))
    .filter(Boolean);

  if (variants.length) {
    // Hero Empire-State-style stepped Art-Deco spire tower right-of-center (matching preview!)
    const heroTower = variants[0].clone(true);
    heroTower.position.set(16, -24, -46);
    heroTower.scale.set(1.28, 1.25, 1.28);
    heroTower.rotation.y = 0.14;
    group.add(heroTower);

    const rng = (() => {
      let s = 9001;
      return () => ((s = (s * 16807) % 2147483647) / 2147483647);
    })();
    for (let i = 0; i < 62; i++) {
      const a = (i / 62) * Math.PI * 2 + (rng() - 0.5) * 0.08;
      // Leave a lush golden sunset gap right behind the left-center water tower!
      const isSunsetGap = Math.abs(Math.atan2(Math.sin(a + Math.PI * 0.58), Math.cos(a + Math.PI * 0.58))) < 0.22;
      const ring = i % 3;
      const r = (isSunsetGap ? 62 : 28) + ring * 26 + rng() * 14;
      const tv = variants[Math.floor(rng() * variants.length)].clone(true);
      const sx = 0.72 + rng() * 0.85;
      const sy = (isSunsetGap ? 0.42 : 0.55) + rng() * 0.95 + (ring === 1 ? 0.25 : 0);
      tv.position.set(Math.cos(a) * r, -30 - rng() * 8, Math.sin(a) * r);
      tv.scale.set(sx, sy, sx);
      tv.rotation.y = Math.floor(rng() * 4) * (Math.PI * 0.5) + (rng() - 0.5) * 0.1;
      group.add(tv);
    }
  }

  const colliders = [
    { minX: -7.6, maxX: -4.0, minZ: -4.6, maxZ: -1.0 }, // water tower
    { minX: -4.8, maxX: -2.0, minZ: 0.3, maxZ: 2.1 },   // hvac 1
    { minX: 1.0, maxX: 5.4, minZ: 0.2, maxZ: 3.0 },     // skylight
    { minX: -0.2, maxX: 3.4, minZ: -7.3, maxZ: -4.3 },  // bulkhead
  ];

  return {
    id: 'rooftop',
    index: 3,
    name: 'Midtown Rooftop',
    subtitle: 'Bleecker Spire · Sunset',
    group,
    spawn: new THREE.Vector3(1.15, 2.15, 7.65),
    lookAt: new THREE.Vector3(-0.9, 2.65, -8.5),
    defaultPortalPos: new THREE.Vector3(-1.35, 1.82, -2.1),
    defaultPortalLook: new THREE.Vector3(1.15, 2.0, 7.65),
    bgColor: new THREE.Color(0x52344a),
    fogColor: new THREE.Color(0x9e5e52),
    fogDensity: 0.0072,
    exposure: 1.04,
    rainMix: 0.0,
    puddleTint: new THREE.Color(0xff9c52),
    riftSpots: [
      { pos: new THREE.Vector3(-1.4, 3.2, -3.2), mirrorOnly: false },
      { pos: new THREE.Vector3(5.6, 2.8, -2.4), mirrorOnly: true },
    ],
    relics: [
      { name: 'Midtown Skyline Overlook', desc: 'Step back through your portal [R / E] to return to any of the four realms.', pos: new THREE.Vector3(-0.2, 1.8, -7.2), radius: 2.8 },
    ],
    clampPos(v) {
      v.x = THREE.MathUtils.clamp(v.x, -9.8, 9.8);
      v.z = THREE.MathUtils.clamp(v.z, -7.8, 7.8);
      pushOutOfBoxes(v, colliders, 0.55);
    },
    update(dt, realTime, simTime, mirrorMix) {
      sun.color.setHex(0xffa652).lerp(new THREE.Color(0x6fd4ff), mirrorMix * 0.72);
    },
  };
}
