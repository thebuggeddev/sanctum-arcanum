import * as THREE from 'three/webgpu';
import {
  pass,
  uniform,
  screenUV,
  length,
  smoothstep,
  float,
  color,
  vec4,
  sin,
  atan,
} from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

import {
  shaderUniforms,
  createSanctumEnvironment,
  loadMaterialLibrary,
} from './materials.js';
import {
  createSlingPortal,
  createPlayerMandalas,
  createMirrorPrisms,
} from './vfx.js';
import {
  buildSanctumRealm,
  buildKyratRealm,
  buildDockyardRealm,
  buildRooftopRealm,
} from './realms.js';
import { RiftGameplay } from './gameplay.js';
import { SanctumAudio } from './audio.js';

const MODEL_LIST = [
  // Sanctum Arcanum
  'rotunda', 'seal_window', 'bookshelf_a', 'bookshelf_b', 'entrance_doors',
  'armillary', 'globe_stand', 'vitrine_eye', 'vitrine_orrery', 'vitrine_cloak',
  'vitrine_monolith', 'lectern', 'candle', 'book_stack', 'sconce',
  'sanctum_rug', 'sanctum_chandelier', 'sanctum_brazier',
  // Kyrat Sky-Shrine (Far Cry 4-inspired)
  'kyrat_terrain', 'kyrat_stupa', 'kyrat_watchtower', 'kyrat_pine',
  'kyrat_rock', 'kyrat_pole', 'kyrat_fence',
  // Harbor Dockyard (CoD Shipment-inspired)
  'cod_container', 'cod_crane', 'cod_floodlight',
  'cod_barrier', 'cod_crate', 'cod_barrel', 'cod_pallet',
  // Midtown Rooftop (Spider-Man-inspired)
  'nyc_rooftop', 'nyc_watertower', 'nyc_hvac', 'nyc_skylight',
  'nyc_bulkhead', 'nyc_vent', 'nyc_skyscrapers',
];

const canvas = document.getElementById('scene-canvas');
const loadingScreen = document.getElementById('loading-screen');
const loadingBar = document.getElementById('loading-bar');
const loadingDetail = document.getElementById('loading-detail');
const titleScreen = document.getElementById('title-screen');
const endScreen = document.getElementById('end-screen');
const endTitle = document.getElementById('end-title');
const endSubtitle = document.getElementById('end-subtitle');
const hud = document.getElementById('hud');
const backendBadge = document.getElementById('backend-badge');
const perfReadout = document.getElementById('perf-readout');
const objectiveLabel = document.getElementById('objective-label');
const objectiveCount = document.getElementById('objective-count');
const integrityWrap = document.getElementById('integrity-wrap');
const integrityBar = document.getElementById('integrity-bar');
const currentRealmLabel = document.getElementById('current-realm-label');
const portalRealmLabel = document.getElementById('portal-realm-label');
const portalPrompt = document.getElementById('portal-prompt');
const reticle = document.getElementById('reticle');
const relicBanner = document.getElementById('relic-banner');
const relicNameEl = document.getElementById('relic-name');
const relicDescEl = document.getElementById('relic-desc');
const toastEl = document.getElementById('toast');
const screenFx = document.getElementById('screen-fx');
const warpFlash = document.getElementById('warp-flash');
const btnCamMode = document.getElementById('btn-cam-mode');
const btnAudio = document.getElementById('btn-audio');
const realmBtns = [
  document.getElementById('btn-realm-0'),
  document.getElementById('btn-realm-1'),
  document.getElementById('btn-realm-2'),
  document.getElementById('btn-realm-3'),
];
const spellEls = {
  bolt: document.getElementById('spell-bolt'),
  shield: document.getElementById('spell-shield'),
  portal: document.getElementById('spell-portal'),
  warp: document.getElementById('spell-warp'),
  mirror: document.getElementById('spell-mirror'),
  chrono: document.getElementById('spell-chrono'),
};

function setProgress(pct, detail) {
  loadingBar.style.width = `${Math.round(pct * 100)}%`;
  if (detail) loadingDetail.textContent = detail;
}

let toastTimer = null;
function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add('hidden'), 3400);
}

function detectSoftwareGPU() {
  try {
    const c = document.createElement('canvas');
    const gl = c.getContext('webgl2') || c.getContext('webgl');
    if (!gl) return true;
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    if (!dbg) return false;
    const str = String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) || '');
    return /SwiftShader|llvmpipe|Software|Subzero|Microsoft Basic Render/i.test(str);
  } catch {
    return false;
  }
}

async function boot() {
  const params = new URLSearchParams(window.location.search);
  const startRealmParam = params.get('realm'); // sanctum | kyrat | dockyard | rooftop
  const startModeParam = params.get('mode');   // title | roam | rifts | mirror | chrono
  const forcedQuality = params.get('quality'); // ultra | balanced
  const staticShot = params.get('static') === '1';

  setProgress(0.04, 'Initializing WebGPU renderer');
  const isSoftware = detectSoftwareGPU();
  const isUltra = forcedQuality ? forcedQuality === 'ultra' : !isSoftware;

  const renderer = new THREE.WebGPURenderer({
    canvas,
    antialias: isUltra,
    powerPreference: 'high-performance',
  });
  renderer.setPixelRatio(isUltra ? Math.min(window.devicePixelRatio || 1, 1.75) : 1.0);
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false; // Static baked shadow map updated cleanly on realm switch!

  await renderer.init();
  const isWebGPU = !!renderer.backend?.isWebGPUBackend;
  const backendLabel = `${isWebGPU ? 'WebGPU' : 'WebGL2'} · ${isUltra ? 'Ultra' : 'Balanced'}`;
  backendBadge.textContent = `${backendLabel} · 38 Blender GLBs · 4 Realms`;
  const maxAniso = isUltra ? (renderer.getMaxAnisotropy ? renderer.getMaxAnisotropy() : 8) : 4;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x100a07);
  scene.fog = new THREE.FogExp2(0x1a110b, 0.022);

  const camera = new THREE.PerspectiveCamera(58, window.innerWidth / window.innerHeight, 0.08, 220);
  scene.add(camera);

  // 1. Load paired PBR textures & shared TSL NodeMaterials
  setProgress(0.08, 'Loading PBR maps & TSL shaders');
  const { materials, textures } = await loadMaterialLibrary(
    scene,
    maxAniso,
    (p) => setProgress(0.08 + p * 0.36, 'Loading PBR maps & TSL shaders'),
    { enableReflector: isUltra },
  );

  // 2. Load all 38 Blender GLB assets
  setProgress(0.45, 'Streaming 38 Blender 3D models');
  const gltfLoader = new GLTFLoader();
  const models = {};
  let loaded = 0;
  await Promise.all(
    MODEL_LIST.map(
      (name) =>
        new Promise((resolve, reject) => {
          gltfLoader.load(
            `./models/${name}.glb`,
            (gltf) => {
              models[name] = gltf;
              loaded += 1;
              setProgress(0.45 + (loaded / MODEL_LIST.length) * 0.42, `Loading ${name}.glb`);
              resolve();
            },
            undefined,
            (err) => {
              console.error(`Failed loading ${name}.glb`, err);
              reject(err);
            },
          );
        }),
    ),
  );

  // 3. Generate tailored PMREM environment maps for all 4 realms
  setProgress(0.89, 'Baking environment reflections');
  const envMaps = {
    sanctum: createSanctumEnvironment(renderer, 'sanctum'),
    kyrat: createSanctumEnvironment(renderer, 'kyrat'),
    dockyard: createSanctumEnvironment(renderer, 'dockyard'),
    rooftop: createSanctumEnvironment(renderer, 'rooftop'),
  };

  // 4. Assemble all 4 playable 3D worlds
  setProgress(0.93, 'Constructing four linked realms');
  const sanctum = buildSanctumRealm(models, materials, textures, isUltra);
  const kyrat = buildKyratRealm(models, materials, textures, isUltra);
  const dockyard = buildDockyardRealm(models, materials, textures, isUltra);
  const rooftop = buildRooftopRealm(models, materials, textures, isUltra);
  const realms = [sanctum, kyrat, dockyard, rooftop];
  const realmById = { sanctum, kyrat, dockyard, rooftop };
  realms.forEach((r) => scene.add(r.group));

  // 5. Global cross-realm VFX (the Sling-Ring Portal, Player Mandalas, Mirror Prisms)
  setProgress(0.97, 'Igniting Sling-Ring portal');
  const portal = createSlingPortal(scene, textures, isUltra ? 760 : 380);
  const mandalas = createPlayerMandalas(camera, textures.rune_mandala);
  const mirrorPrisms = createMirrorPrisms(scene, isUltra ? 26 : 16);

  // 6. WebGPU RenderPipeline with HDR Bloom on Ultra / hardware GPUs
  const uMirrorPulse = uniform(0);
  const uChronoFx = uniform(0);
  let renderPipeline = null;
  if (isUltra || params.get('bloom') === '1') {
    try {
      renderPipeline = new THREE.RenderPipeline(renderer);
      const scenePass = pass(scene, camera);
      const sceneColor = scenePass.getTextureNode('output');
      const bloomNode = bloom(sceneColor, 0.34, 0.48, 0.80);
      const uvC = screenUV.sub(0.5);
      const rDist = length(uvC);
      const vignette = smoothstep(1.02, 0.34, rDist).mul(0.24).add(0.76);
      const angS = atan(uvC.y, uvC.x);
      const facet = sin(angS.mul(6.0).add(shaderUniforms.uTime.mul(1.2))).mul(0.5).add(0.5);
      const mirrorRim = smoothstep(0.32, 0.78, rDist).mul(uMirrorPulse).mul(facet.mul(0.55).add(0.45));
      const chronoRim = smoothstep(0.36, 0.80, rDist).mul(uChronoFx);
      const composed = sceneColor.rgb
        .add(bloomNode.rgb)
        .mul(vignette)
        .add(color(0x52c8ff).mul(mirrorRim).mul(0.18))
        .add(color(0x1eff88).mul(chronoRim).mul(0.16));
      renderPipeline.outputNode = vec4(composed, float(1.0));
    } catch (err) {
      console.warn('RenderPipeline unavailable, using direct render:', err);
      renderPipeline = null;
    }
  }

  // 7. Audio & State
  const audio = new SanctumAudio();
  let appMode = 'title'; // 'title' | 'rifts' | 'roam'
  let camMode = 'fp';    // 'fp' | 'orbit'
  let activeRealm = sanctum;
  let mirrorActive = false;
  let mirrorMix = 0;
  let chronoActive = false;
  let chronoMix = 0;
  let chronoTimer = 0;
  let shieldActive = false;
  let portalCooldown = 0;
  let warpCooldown = 0;
  let isWarping = false;
  let hudHidden = false;
  let fovKick = 0;

  let screenFxTimer = null;
  const syncPersistentScreenFx = () => {
    if (chronoActive) screenFx.className = 'screen-fx fx-chrono';
    else if (mirrorActive) screenFx.className = 'screen-fx fx-mirror';
    else screenFx.className = 'screen-fx';
  };
  const flashScreenFx = (cls, ms = 320) => {
    screenFx.className = `screen-fx ${cls}`;
    clearTimeout(screenFxTimer);
    if (ms > 0) screenFxTimer = setTimeout(syncPersistentScreenFx, ms);
  };

  const gameplay = new RiftGameplay(scene, textures.rune_mandala, audio, {
    onHud({ mode, sealed, total, integrity, realmCounts }) {
      if (mode === 'rifts') {
        objectiveLabel.textContent = 'Multiverse Rifts';
        objectiveCount.textContent = `${sealed} / ${total}`;
        integrityWrap.classList.remove('hidden');
        integrityBar.style.width = `${integrity}%`;
        integrityBar.style.background = integrity < 35 ? 'var(--ink-crimson)' : 'var(--ink-brass)';
        realms.forEach((r, i) => {
          const info = realmCounts?.[r.id];
          realmBtns[i].classList.toggle('is-cleared', !!info && info.remaining === 0);
        });
      } else {
        objectiveLabel.textContent = 'Explore Realms';
        objectiveCount.textContent = activeRealm.subtitle;
        integrityWrap.classList.add('hidden');
        realmBtns.forEach((b) => b.classList.remove('is-cleared'));
      }
    },
    onToast: showToast,
    onDeflect() {
      mandalas.flashDeflect();
      sanctum.floorSeal?.triggerPulse(0.75);
      showToast('Deflected');
    },
    onHit() { flashScreenFx('fx-hit', 340); },
    onSeal() { sanctum.floorSeal?.triggerPulse(1.0); },
    onRealmClear(nextRealmId) {
      const nextR = realmById[nextRealmId];
      if (nextR) {
        portal.setDestIndex(nextR.index, false);
        updateRealmChips();
      }
    },
    onEnd(victory) {
      if (document.pointerLockElement === canvas) document.exitPointerLock();
      endTitle.textContent = victory ? 'THE MULTIVERSE HOLDS' : 'WARD SHATTERED';
      endSubtitle.textContent = victory
        ? 'All eight astral fractures have been sealed across the four realms.'
        : 'The rifts overwhelmed your ward. Cast again.';
      endScreen.classList.add('visible');
    },
  });
  gameplay.registerRealms(realms);

  // 8. Controls (First-Person + seamless drag-look + Orbit toggle)
  const orbit = new OrbitControls(camera, canvas);
  orbit.enableDamping = true;
  orbit.dampingFactor = 0.06;
  orbit.minDistance = 1.6;
  orbit.maxDistance = 18.0;
  orbit.maxPolarAngle = Math.PI * 0.56;
  orbit.minPolarAngle = Math.PI * 0.14;
  orbit.enabled = false;

  const fpEuler = new THREE.Euler(0, 0, 0, 'YXZ');
  const fpPos = new THREE.Vector3();
  const keys = new Set();
  let isDragging = false;
  let lastPtrX = 0;
  let lastPtrY = 0;
  let dragMoved = 0;

  function setCameraPose(pos, look) {
    fpPos.copy(pos);
    camera.position.copy(pos);
    camera.lookAt(look);
    fpEuler.setFromQuaternion(camera.quaternion, 'YXZ');
    orbit.target.copy(look);
  }

  function updateRealmChips() {
    const destId = portal.getDestId();
    realms.forEach((r, i) => {
      realmBtns[i].classList.toggle('active', r.id === activeRealm.id);
      realmBtns[i].classList.toggle('is-dest', r.id === destId && r.id !== activeRealm.id);
    });
    currentRealmLabel.textContent = activeRealm.name;
    portalRealmLabel.innerHTML = `Portal &rarr; ${portal.getRealmName()} <kbd>R</kbd> <kbd>F</kbd>`;
    portalPrompt.innerHTML = `Step Through &middot; ${portal.getRealmName()} <kbd>F</kbd>`;
  }

  function applyRealmImmediate(realm, prevRealmId = null, snapPortal = false) {
    realms.forEach((r) => { r.group.visible = r.id === realm.id; });
    activeRealm = realm;
    scene.environment = envMaps[realm.id];
    scene.environmentIntensity = realm.id === 'sanctum' ? 0.95 : 0.85;
    scene.background.copy(realm.bgColor);
    scene.fog.color.copy(realm.fogColor);
    scene.fog.density = realm.fogDensity;
    renderer.toneMappingExposure = realm.exposure;
    shaderUniforms.uRainMix.value = realm.rainMix;
    shaderUniforms.uPuddleTint.value.copy(realm.puddleTint);

    setCameraPose(realm.spawn, realm.lookAt);

    // Dial the return/next portal destination cleanly so it never points at the room you're already in
    if (prevRealmId && prevRealmId !== realm.id) {
      portal.setDestIndex(realmById[prevRealmId].index, true);
    } else if (portal.getDestId() === realm.id) {
      portal.setDestIndex((realm.index + 1) % realms.length, true);
    }

    portal.summonAt(realm.defaultPortalPos, realm.defaultPortalLook);
    if (snapPortal) portal.snapOpen();

    gameplay.setCurrentRealm(realm.id);
    audio.setRealm(realm.id);
    if (appMode === 'roam') objectiveCount.textContent = realm.subtitle;
    updateRealmChips();
    renderer.shadowMap.needsUpdate = true; // Bake static shadows once for the newly entered realm!
  }

  function warpToRealm(targetId) {
    if (isWarping || targetId === activeRealm.id || !realmById[targetId]) return;
    isWarping = true;
    warpCooldown = 2.4;
    const prevId = activeRealm.id;
    audio.playDimensionWarp();
    fovKick = 24.0;
    warpFlash.classList.add('active');
    setTimeout(() => {
      applyRealmImmediate(realmById[targetId], prevId, false);
      showToast(`Entered ${activeRealm.name}`);
      setTimeout(() => {
        warpFlash.classList.remove('active');
        isWarping = false;
      }, 220);
    }, 210);
  }

  function dialAndOpenRealm(idx) {
    if (appMode === 'title') return;
    const target = realms[idx];
    if (!target) return;
    if (target.id === activeRealm.id) {
      showToast(`Already in ${target.name}`);
      return;
    }
    // If already dialed as the active portal destination, step right through!
    if (portal.getDestId() === target.id && portal.group.visible) {
      warpToRealm(target.id);
      return;
    }
    portal.setDestIndex(idx, false);
    updateRealmChips();
    triggerPortal();
    showToast(`Portal opened → ${target.name} · Walk in or press [F]`);
  }

  function triggerPortal() {
    if (portalCooldown > 0 || appMode === 'title') return;
    portalCooldown = 0.85;
    if (portal.getDestId() === activeRealm.id) {
      portal.cycleRealm(activeRealm.id);
    }
    const fwd = new THREE.Vector3();
    camera.getWorldDirection(fwd);
    fwd.y = 0;
    if (fwd.lengthSq() < 0.001) fwd.set(0, 0, -1);
    fwd.normalize();
    const target = camera.position.clone().addScaledVector(fwd, 3.35);
    target.y = 1.82;
    activeRealm.clampPos(target);
    portal.summonAt(target, camera.position);
    audio.playPortalOpen();
    sanctum.floorSeal?.triggerPulse(0.9);
    gameplay.damageRiftsNear(target, 2.5, mirrorActive);
    updateRealmChips();
  }

  function cyclePortalRealm() {
    if (appMode === 'title') return;
    const next = portal.cycleRealm(activeRealm.id);
    audio.playPortalOpen();
    updateRealmChips();
    showToast(`Portal dialed → ${next.name}`);
  }

  function stepThroughPortal() {
    if (appMode === 'title' || isWarping) return;
    if (portal.getDestId() === activeRealm.id) portal.cycleRealm(activeRealm.id);
    warpToRealm(portal.getDestId());
  }

  function toggleMirror() {
    if (appMode === 'title') return;
    mirrorActive = !mirrorActive;
    audio.playMirrorShift();
    sanctum.floorSeal?.triggerPulse(0.95);
    spellEls.mirror.classList.toggle('active-mirror', mirrorActive);
    syncPersistentScreenFx();
    showToast(mirrorActive ? 'Mirror Dimension' : activeRealm.name);
  }

  function triggerChrono() {
    if (appMode === 'title') return;
    if (chronoActive) {
      chronoActive = false;
      chronoTimer = 0;
      audio.playChrono(false);
    } else {
      chronoActive = true;
      chronoTimer = 7.0;
      audio.playChrono(true);
      sanctum.floorSeal?.triggerPulse(1.0);
      showToast('Chrono Seal · Time Suspended');
    }
    spellEls.chrono.classList.toggle('active-chrono', chronoActive);
    syncPersistentScreenFx();
  }

  function setCameraMode(mode) {
    camMode = mode;
    orbit.enabled = mode === 'orbit' && appMode !== 'title';
    btnCamMode.textContent = mode === 'fp' ? 'First-Person' : 'Orbit';
    reticle.classList.toggle('hidden', mode !== 'fp');
    if (mode === 'orbit') {
      if (document.pointerLockElement === canvas) document.exitPointerLock();
      const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
      orbit.target.copy(camera.position).addScaledVector(fwd, 4.2);
      orbit.update();
    } else {
      fpPos.copy(camera.position);
      fpPos.y = 1.82;
      activeRealm.clampPos(fpPos);
      fpEuler.setFromQuaternion(camera.quaternion, 'YXZ');
    }
  }

  function enterMode(mode, realmId = 'sanctum', snapPortal = false) {
    audio.init();
    appMode = mode;
    hudHidden = false;
    mirrorActive = false;
    chronoActive = false;
    chronoTimer = 0;
    spellEls.mirror.classList.remove('active-mirror');
    spellEls.chrono.classList.remove('active-chrono');
    syncPersistentScreenFx();
    titleScreen.classList.remove('visible');
    endScreen.classList.remove('visible');
    hud.classList.remove('hidden');
    applyRealmImmediate(realmById[realmId] || sanctum, null, snapPortal);
    setCameraMode('fp');
    gameplay.startMode(mode, realmId);
    if (mode === 'roam') {
      showToast('Walk into the blazing portal or press [1–4] to visit all four realms');
    }
  }

  function returnToTitle() {
    if (document.pointerLockElement === canvas) document.exitPointerLock();
    appMode = 'title';
    orbit.enabled = false;
    shieldActive = false;
    mirrorActive = false;
    chronoActive = false;
    syncPersistentScreenFx();
    gameplay.startMode('title', 'sanctum');
    hud.classList.add('hidden');
    endScreen.classList.remove('visible');
    titleScreen.classList.add('visible');
    portal.setDestIndex(1, true); // Frame Kyrat Sky-Shrine inside the opening Sanctum portal!
    applyRealmImmediate(sanctum, null, true);
  }

  // Event wiring
  document.getElementById('btn-play-rifts').addEventListener('click', () => enterMode('rifts', 'sanctum'));
  document.getElementById('btn-play-roam').addEventListener('click', () => enterMode('roam', 'sanctum'));
  document.getElementById('btn-replay').addEventListener('click', () => enterMode('rifts', 'sanctum'));
  document.getElementById('btn-continue-roam').addEventListener('click', () => enterMode('roam', activeRealm.id));
  document.getElementById('btn-menu').addEventListener('click', returnToTitle);
  portalPrompt.addEventListener('click', stepThroughPortal);
  btnCamMode.addEventListener('click', () => setCameraMode(camMode === 'fp' ? 'orbit' : 'fp'));
  btnAudio.addEventListener('click', () => {
    audio.init();
    audio.setMuted(!audio.muted);
    btnAudio.textContent = audio.muted ? 'Sound Off' : 'Sound On';
  });
  realmBtns.forEach((b, i) => b.addEventListener('click', () => dialAndOpenRealm(i)));

  spellEls.bolt.addEventListener('click', () => {
    const d = new THREE.Vector3();
    camera.getWorldDirection(d);
    gameplay.fireBolt(camera.position, d);
  });
  spellEls.shield.addEventListener('pointerdown', () => { shieldActive = true; });
  spellEls.shield.addEventListener('pointerup', () => { shieldActive = false; });
  spellEls.shield.addEventListener('pointerleave', () => { shieldActive = false; });
  spellEls.portal.addEventListener('click', triggerPortal);
  spellEls.warp.addEventListener('click', stepThroughPortal);
  spellEls.mirror.addEventListener('click', toggleMirror);
  spellEls.chrono.addEventListener('click', triggerChrono);

  window.addEventListener('keydown', (e) => {
    const k = e.code;
    keys.add(k);
    if (k === 'Escape' && appMode !== 'title' && document.pointerLockElement !== canvas) {
      returnToTitle();
      return;
    }
    if (appMode === 'title') {
      if (k === 'Enter' || k === 'Space') enterMode('roam', 'sanctum');
      return;
    }
    if (k === 'KeyE' || k === 'KeyQ') triggerPortal();
    else if (k === 'KeyR') cyclePortalRealm();
    else if (k === 'KeyF') stepThroughPortal();
    else if (k === 'KeyM') toggleMirror();
    else if (k === 'KeyT') triggerChrono();
    else if (k === 'KeyC') setCameraMode(camMode === 'fp' ? 'orbit' : 'fp');
    else if (k === 'KeyV') {
      audio.init();
      audio.setMuted(!audio.muted);
      btnAudio.textContent = audio.muted ? 'Sound Off' : 'Sound On';
    } else if (k === 'KeyH') {
      hudHidden = !hudHidden;
      hud.classList.toggle('hidden', hudHidden);
    } else if (k === 'Digit1') dialAndOpenRealm(0);
    else if (k === 'Digit2') dialAndOpenRealm(1);
    else if (k === 'Digit3') dialAndOpenRealm(2);
    else if (k === 'Digit4') dialAndOpenRealm(3);
  });
  window.addEventListener('keyup', (e) => keys.delete(e.code));

  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    if (appMode === 'title') return;
    audio.init();
    if (e.button === 2) {
      shieldActive = true;
      spellEls.shield.classList.add('active');
      return;
    }
    if (e.button === 0) {
      isDragging = true;
      dragMoved = 0;
      lastPtrX = e.clientX;
      lastPtrY = e.clientY;
    }
  });
  canvas.addEventListener('dblclick', () => {
    if (appMode !== 'title' && camMode === 'fp' && canvas.requestPointerLock) {
      canvas.requestPointerLock().catch?.(() => {});
    }
  });
  window.addEventListener('pointermove', (e) => {
    if (appMode === 'title' || camMode !== 'fp') return;
    if (document.pointerLockElement === canvas) {
      fpEuler.y -= e.movementX * 0.0022;
      fpEuler.x = THREE.MathUtils.clamp(fpEuler.x - e.movementY * 0.0022, -0.78, 1.05);
    } else if (isDragging) {
      const dx = e.clientX - lastPtrX;
      const dy = e.clientY - lastPtrY;
      lastPtrX = e.clientX;
      lastPtrY = e.clientY;
      dragMoved += Math.hypot(dx, dy);
      fpEuler.y -= dx * 0.0042;
      fpEuler.x = THREE.MathUtils.clamp(fpEuler.x - dy * 0.0042, -0.78, 1.05);
    }
  });
  window.addEventListener('pointerup', (e) => {
    if (e.button === 2) {
      shieldActive = false;
      spellEls.shield.classList.remove('active');
    }
    if (e.button === 0 && isDragging) {
      isDragging = false;
      if (appMode !== 'title' && (dragMoved < 6 || document.pointerLockElement === canvas)) {
        const d = new THREE.Vector3();
        camera.getWorldDirection(d);
        gameplay.fireBolt(camera.position, d);
      }
    }
  });
  document.addEventListener('pointerlockchange', () => {
    document.body.classList.toggle('pointer-locked', document.pointerLockElement === canvas);
  });
  window.addEventListener('resize', () => {
    const w = window.innerWidth, h = window.innerHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  });

  // Initial state (honors optional URL params for quick deep-link inspection!)
  const initRealmId = startRealmParam && realmById[startRealmParam] ? startRealmParam : 'sanctum';
  portal.setDestIndex(initRealmId === 'sanctum' ? 1 : 0, true);
  if (startModeParam && startModeParam !== 'title') {
    const m = startModeParam === 'rifts' ? 'rifts' : 'roam';
    enterMode(m, initRealmId, true);
    if (startModeParam === 'mirror') {
      mirrorActive = true;
      mirrorMix = 1.0;
      shaderUniforms.uMirrorMix.value = 1.0;
      spellEls.mirror.classList.add('active-mirror');
      syncPersistentScreenFx();
    } else if (startModeParam === 'chrono') {
      chronoActive = true;
      chronoTimer = 30.0;
      chronoMix = 1.0;
      spellEls.chrono.classList.add('active-chrono');
      syncPersistentScreenFx();
    }
    if (params.get('shield') === '1') shieldActive = true;
    if (params.get('rear') === '1' && initRealmId === 'sanctum') {
      setCameraPose(new THREE.Vector3(0, 1.85, -1.2), new THREE.Vector3(0, 1.95, 6.8));
    }
    if (params.get('hud') === '0') {
      hudHidden = true;
      hud.classList.add('hidden');
    }
  } else {
    applyRealmImmediate(realmById[initRealmId], null, true);
    setTimeout(() => {
      titleScreen.classList.add('visible');
    }, 180);
  }

  setProgress(1.0, 'Ready');
  setTimeout(() => loadingScreen.classList.remove('visible'), 160);

  // Non-starving animation loop: uncapped rAF on real GPUs; yields cleanly between slow software frames!
  let lastNow = performance.now();
  let realTime = 0;
  let simTime = 0;
  let fpsAcc = 0;
  let fpsFrames = 0;
  let lastRelicName = '';
  let framesRendered = 0;

  const moveFwd = new THREE.Vector3();
  const moveRight = new THREE.Vector3();
  const moveVec = new THREE.Vector3();
  const targetBg = new THREE.Color();
  const targetFog = new THREE.Color();
  const mirrorBg = new THREE.Color(0x061626);

  function tick() {
    const frameStart = performance.now();
    const dt = Math.min(0.05, Math.max(0.001, (frameStart - lastNow) / 1000));
    lastNow = frameStart;
    realTime += dt;

    if (chronoActive) {
      chronoTimer -= dt;
      if (chronoTimer <= 0) {
        chronoActive = false;
        audio.playChrono(false);
        spellEls.chrono.classList.remove('active-chrono');
        syncPersistentScreenFx();
      }
    }
    chronoMix += ((chronoActive ? 1.0 : 0.0) - chronoMix) * Math.min(1, dt * 4.5);
    const simDt = dt * THREE.MathUtils.lerp(1.0, 0.05, chronoMix);
    simTime += simDt;

    mirrorMix += ((mirrorActive ? 1.0 : 0.0) - mirrorMix) * Math.min(1, dt * 3.2);
    shaderUniforms.uTime.value = realTime;
    shaderUniforms.uSimTime.value = simTime;
    shaderUniforms.uChronoMix.value = chronoMix;
    shaderUniforms.uMirrorMix.value = mirrorMix;
    uChronoFx.value = chronoMix;
    uMirrorPulse.value = mirrorMix;

    // Smooth subtle fog/background shift in Mirror Dimension
    targetBg.copy(activeRealm.bgColor).lerp(mirrorBg, mirrorMix * 0.55);
    targetFog.copy(activeRealm.fogColor).lerp(new THREE.Color(0x0c2438), mirrorMix * 0.55);
    scene.background.lerp(targetBg, Math.min(1, dt * 3.0));
    scene.fog.color.lerp(targetFog, Math.min(1, dt * 3.0));

    // Dimensional warp FOV surge
    fovKick += (0 - fovKick) * Math.min(1, dt * 5.2);
    const desiredFov = 58 + fovKick;
    if (Math.abs(camera.fov - desiredFov) > 0.05) {
      camera.fov = desiredFov;
      camera.updateProjectionMatrix();
    }

    let moving = false;
    let sprinting = false;
    if (appMode === 'title' && !staticShot) {
      camera.position.set(
        activeRealm.spawn.x + Math.sin(realTime * 0.16) * 0.42,
        activeRealm.spawn.y + Math.sin(realTime * 0.24) * 0.07,
        activeRealm.spawn.z + Math.cos(realTime * 0.14) * 0.20,
      );
      camera.lookAt(activeRealm.lookAt.x + Math.sin(realTime * 0.11) * 0.12, activeRealm.lookAt.y, activeRealm.lookAt.z);
    } else if (camMode === 'fp' && appMode !== 'title') {
      camera.quaternion.setFromEuler(fpEuler);
      moveVec.set(0, 0, 0);
      moveFwd.set(0, 0, -1).applyEuler(new THREE.Euler(0, fpEuler.y, 0));
      moveRight.set(1, 0, 0).applyEuler(new THREE.Euler(0, fpEuler.y, 0));
      if (keys.has('KeyW') || keys.has('ArrowUp')) moveVec.add(moveFwd);
      if (keys.has('KeyS') || keys.has('ArrowDown')) moveVec.sub(moveFwd);
      if (keys.has('KeyD') || keys.has('ArrowRight')) moveVec.add(moveRight);
      if (keys.has('KeyA') || keys.has('ArrowLeft')) moveVec.sub(moveRight);
      if (moveVec.lengthSq() > 0) {
        moving = true;
        sprinting = keys.has('ShiftLeft') || keys.has('ShiftRight');
        moveVec.normalize();
        const spd = activeRealm.id === 'sanctum' ? (sprinting ? 4.6 : 2.8) : (sprinting ? 6.4 : 4.1);
        fpPos.addScaledVector(moveVec, spd * dt);
        activeRealm.clampPos(fpPos);
      }
      const bob = moving ? Math.sin(realTime * (sprinting ? 11.5 : 7.8)) * 0.042 : Math.sin(realTime * 1.4) * 0.008;
      camera.position.set(fpPos.x, 1.82 + bob, fpPos.z);

      // Walk straight through the blazing Sling-Ring Portal to jump into the destination realm!
      warpCooldown = Math.max(0, warpCooldown - dt);
      const dxP = portal.group.position.x - fpPos.x;
      const dzP = portal.group.position.z - fpPos.z;
      const dp = Math.hypot(dxP, dzP);
      const facingPortal = dp > 0.01 ? ((dxP * moveFwd.x + dzP * moveFwd.z) / dp) > 0.25 : true;
      portalPrompt.classList.toggle('hidden', !portal.group.visible || dp > 3.6 || !facingPortal || hudHidden || isWarping);
      if (warpCooldown <= 0 && !isWarping && portal.group.visible && dp < 0.85) {
        stepThroughPortal();
      }
    } else if (camMode === 'orbit') {
      orbit.update();
      portalPrompt.classList.add('hidden');
    }

    activeRealm.update(dt, realTime, simTime, mirrorMix, chronoMix);
    portalCooldown = Math.max(0, portalCooldown - dt);
    spellEls.portal.classList.toggle('cooling', portalCooldown > 0);
    spellEls.shield.classList.toggle('active', shieldActive);
    portal.update(dt, realTime, simTime);
    mandalas.update(dt, realTime, shieldActive, chronoMix, appMode !== 'title');
    mirrorPrisms.update(simTime, mirrorMix);

    const aimed = gameplay.update(dt, simDt, simTime, camera, camera.position, { shieldActive, mirrorMix });
    reticle.classList.toggle('locked', aimed);

    // Proximity relic / landmark whisper
    if (appMode === 'roam') {
      let best = null, bestD = Infinity;
      for (const rel of activeRealm.relics || []) {
        const d = camera.position.distanceTo(rel.pos);
        if (d < rel.radius && d < bestD) { best = rel; bestD = d; }
      }
      if (best && best.name !== lastRelicName) {
        lastRelicName = best.name;
        relicNameEl.textContent = best.name;
        relicDescEl.textContent = best.desc;
        relicBanner.classList.remove('hidden');
      } else if (!best && lastRelicName) {
        lastRelicName = '';
        relicBanner.classList.add('hidden');
      }
    } else if (lastRelicName) {
      lastRelicName = '';
      relicBanner.classList.add('hidden');
    }

    const distPortal = camera.position.distanceTo(portal.group.position);
    audio.updateAmbience(Math.max(0, 1 - distPortal / 8.5), chronoActive, mirrorActive);
    audio.playFootstep(dt, moving, sprinting);

    if (renderPipeline) {
      try {
        renderPipeline.render();
      } catch (err) {
        console.warn('RenderPipeline fallback:', err);
        renderPipeline = null;
        renderer.render(scene, camera);
      }
    } else {
      renderer.render(scene, camera);
    }

    framesRendered += 1;
    const frameMs = performance.now() - frameStart;
    fpsAcc += dt;
    fpsFrames += 1;
    if (fpsAcc >= 0.5) {
      perfReadout.textContent = `${backendLabel} · ${Math.round(fpsFrames / fpsAcc)} FPS`;
      fpsAcc = 0;
      fpsFrames = 0;
    }

    if (staticShot && framesRendered >= 4) {
      // Stop loop after 4 settled frames only when ?static=1 inspection flag is explicitly passed
      document.body.dataset.shotReady = '1';
      return;
    }

    if (isSoftware && frameMs > 45) {
      setTimeout(() => requestAnimationFrame(tick), 68);
    } else {
      requestAnimationFrame(tick);
    }
  }

  requestAnimationFrame(tick);
}

boot().catch((err) => {
  console.error('Sanctum boot failed:', err);
  loadingDetail.textContent = `Renderer error: ${err?.message || err}`;
});
