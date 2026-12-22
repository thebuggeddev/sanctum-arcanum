import * as THREE from 'three/webgpu';
import {
  abs,
  atan,
  attribute,
  cameraPosition,
  clamp,
  color,
  cos,
  dot,
  float,
  fract,
  length,
  mix,
  mx_fractal_noise_float,
  mx_noise_float,
  normalWorld,
  normalize,
  positionLocal,
  positionWorld,
  pow,
  sin,
  smoothstep,
  texture,
  uniform,
  uv,
  vec2,
  vec3,
} from 'three/tsl';
import { shaderUniforms } from './materials.js';

/**
 * 1. Layered Volumetric Golden God-Ray Shafts pouring diagonally from the Hero Seal Window.
 */
export function createGodRays(scene) {
  const group = new THREE.Group();
  const uIntensity = uniform(0.42);

  // Soft additive shaft shader with Fresnel edge fade + drifting noise streak curtains
  const viewDir = normalize(cameraPosition.sub(positionWorld));
  const ndotv = abs(dot(normalWorld, viewDir));
  const edgeFade = pow(clamp(ndotv, 0.0, 1.0), 1.85);
  const vUV = uv();
  // vUV.y = 1 near window top, 0 near floor
  const axialFade = smoothstep(0.0, 0.42, vUV.y).mul(smoothstep(1.0, 0.82, vUV.y));
  const streakCoord = vec3(vUV.x.mul(14.0), vUV.y.mul(1.8), shaderUniforms.uSimTime.mul(0.08));
  const streaks = mx_noise_float(streakCoord).mul(0.5).add(0.5);
  const streakMask = mix(float(0.48), float(1.18), pow(streaks, 1.6));

  const shaftMat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  shaftMat.colorNode = shaderUniforms.uWindowTint
    .mul(edgeFade)
    .mul(axialFade)
    .mul(streakMask)
    .mul(uIntensity);
  shaftMat.opacityNode = float(1.0);

  // Main sweeping diagonal window cone + 4 nested offset sunbeam ribbons
  const configs = [
    { ox: 0.0, oy: 0.0, rTop: 1.55, rBot: 3.15, len: 8.6, op: 1.0 },
    { ox: -0.45, oy: 0.35, rTop: 0.68, rBot: 1.55, len: 8.2, op: 0.72 },
    { ox: 0.52, oy: 0.25, rTop: 0.62, rBot: 1.45, len: 8.0, op: 0.68 },
    { ox: -0.15, oy: -0.42, rTop: 0.74, rBot: 1.65, len: 7.4, op: 0.58 },
    { ox: 0.18, oy: 0.58, rTop: 0.52, rBot: 1.32, len: 8.8, op: 0.55 },
  ];

  // Angled slightly from upper-right window toward lower-left-center floor (matches concept preview!)
  const origin = new THREE.Vector3(0.0, 2.88, -7.15);
  const dir = new THREE.Vector3(-0.34, -0.42, 0.84).normalize();
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir);

  configs.forEach((c) => {
    const geo = new THREE.CylinderGeometry(c.rTop, c.rBot, c.len, 28, 1, true);
    const mesh = new THREE.Mesh(geo, shaftMat);
    mesh.position.copy(origin)
      .add(new THREE.Vector3(c.ox, c.oy, 0))
      .addScaledVector(dir, c.len * 0.5);
    mesh.quaternion.copy(q);
    mesh.renderOrder = 4;
    mesh.frustumCulled = false;
    group.add(mesh);
  });

  // Soft warm glow bloom halo pinned right over the center of the window lattice
  const glowMat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const gd = length(uv().sub(0.5)).mul(2.0);
  glowMat.colorNode = shaderUniforms.uWindowTint
    .mul(pow(clamp(float(1.0).sub(gd), 0.0, 1.0), 2.8))
    .mul(uIntensity.mul(1.8));
  const glowDisc = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 5.2), glowMat);
  glowDisc.position.set(0, 2.88, -7.18);
  glowDisc.renderOrder = 4;
  group.add(glowDisc);

  scene.add(group);
  return { group, uIntensity };
}

/**
 * 2. 520 Drifting Golden Dust Motes (instanced billboards driven on CPU-free TSL time,
 * so they cleanly freeze in mid-air when Chrono Seal [T] triggers!).
 */
export function createDustMotes(scene, count = 520) {
  const geo = new THREE.PlaneGeometry(1, 1);
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = geo.index;
  inst.attributes.position = geo.attributes.position;
  inst.attributes.uv = geo.attributes.uv;

  const seeds = new Float32Array(count * 4);
  const bases = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    // Bias 55% of motes inside the front sunbeam corridor for lush cinematic depth
    const inBeam = i < count * 0.55;
    let x, y, z;
    if (inBeam) {
      const t = Math.random();
      x = -0.34 * t * 7.2 + (Math.random() - 0.5) * (2.6 + t * 2.4);
      y = 0.25 + (1 - t * 0.7) * 4.4 * Math.random() + 0.4;
      z = -6.6 + t * 7.8 + (Math.random() - 0.5) * 1.4;
    } else {
      const a = Math.random() * Math.PI * 2;
      const r = Math.sqrt(Math.random()) * 5.8;
      x = Math.cos(a) * r;
      y = 0.4 + Math.random() * 6.0;
      z = Math.sin(a) * r;
    }
    bases[i * 3] = x;
    bases[i * 3 + 1] = y;
    bases[i * 3 + 2] = z;
    seeds[i * 4] = Math.random() * Math.PI * 2; // phase
    seeds[i * 4 + 1] = 0.55 + Math.random() * 1.15; // size
    seeds[i * 4 + 2] = 0.18 + Math.random() * 0.35; // drift speed
    seeds[i * 4 + 3] = inBeam ? 1.0 : 0.48; // brightness weight
  }
  inst.setAttribute('aBase', new THREE.InstancedBufferAttribute(bases, 3));
  inst.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
  inst.instanceCount = count;

  const mat = new THREE.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });

  const aBase = attribute('aBase', 'vec3');
  const aSeed = attribute('aSeed', 'vec4');
  const ph = aSeed.x;
  const sz = aSeed.y;
  const spd = aSeed.z;
  const wt = aSeed.w;
  const t = shaderUniforms.uSimTime.mul(spd).add(ph);

  const offset = vec3(
    sin(t.mul(1.1)).mul(0.28),
    cos(t.mul(0.85)).mul(0.22),
    sin(t.mul(0.95).add(1.7)).mul(0.28),
  );
  mat.positionNode = aBase.add(offset);
  mat.scaleNode = sz.mul(0.046);

  const d = length(uv().sub(0.5)).mul(2.0);
  const soft = pow(clamp(float(1.0).sub(d), 0.0, 1.0), 2.5);
  const twinkle = sin(shaderUniforms.uSimTime.mul(2.4).add(ph.mul(3.0))).mul(0.32).add(0.75);
  const baseCol = mix(shaderUniforms.uWindowTint, color(0x4dff9e), shaderUniforms.uChronoMix.mul(0.75));
  mat.colorNode = baseCol.mul(soft).mul(twinkle).mul(wt).mul(0.95);

  const mesh = new THREE.Mesh(inst, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 5;
  scene.add(mesh);
  return mesh;
}

/**
 * 3. Hero Blazing Sling-Ring Portal:
 *    - Custom TSL parallax-depth live vista disc (cycles 3 realms!)
 *    - Swirling white-hot / amber-gold / crimson fiery vortex corona ring
 *    - 720 GPU-animated tangential sparks flinging off like a grinding wheel
 *    - Flickering dynamic warm orange PointLight
 */
export function createSlingPortal(scene, textures, sparkCount = 720) {
  const group = new THREE.Group();
  const RADIUS = 1.18;

  const uOpen = uniform(0.0);
  const uRealm = uniform(1.0); // 0=Sanctum, 1=Kyrat, 2=Dockyard, 3=Rooftop

  // A. Inner parallax-depth portal window disc showing the live target realm!
  const innerMat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const iUV = uv();
  const centered = iUV.sub(0.5).mul(2.0);
  const rad = length(centered);
  const ang = atan(centered.y, centered.x);

  // Subtle view-dependent parallax shift giving unmistakable depth as you walk past the portal!
  const toCam = normalize(cameraPosition.sub(positionWorld));
  const parallax = vec2(toCam.x, toCam.y).mul(0.14);
  const heatRipple = vec2(
    sin(ang.mul(8.0).add(shaderUniforms.uSimTime.mul(6.0))),
    cos(ang.mul(7.0).sub(shaderUniforms.uSimTime.mul(5.2))),
  ).mul(smoothstep(0.65, 1.0, rad)).mul(0.025);
  // Fit 16:9 vista cleanly centered inside the circular disc with slight zoom for parallax
  const centeredAspect = vec2(iUV.x.sub(0.5).mul(0.68).add(0.5), iUV.y.sub(0.5).mul(0.92).add(0.5));
  const sampleUV = clamp(centeredAspect.add(parallax).add(heatRipple), vec2(0.01), vec2(0.99));

  const tex0 = textures.portal_sanctum ? texture(textures.portal_sanctum, sampleUV).rgb : vec3(0.45, 0.25, 0.12);
  const tex1 = textures.portal_kyrat ? texture(textures.portal_kyrat, sampleUV).rgb : vec3(0.55, 0.72, 0.88);
  const tex2 = textures.portal_dockyard ? texture(textures.portal_dockyard, sampleUV).rgb : vec3(0.18, 0.28, 0.38);
  const tex3 = textures.portal_rooftop ? texture(textures.portal_rooftop, sampleUV).rgb : vec3(0.92, 0.52, 0.34);

  const w1 = smoothstep(0.25, 0.75, uRealm);
  const w2 = smoothstep(1.25, 1.75, uRealm);
  const w3 = smoothstep(2.25, 2.75, uRealm);
  const vista = mix(mix(mix(tex0, tex1, w1), tex2, w2), tex3, w3);

  // Soft fiery edge rim vignette blending the vista cleanly into the spark ring
  const edgeHeat = smoothstep(0.76, 0.99, rad);
  const innerAlpha = smoothstep(1.0, 0.88, rad).mul(smoothstep(0.15, 0.85, uOpen)).mul(0.96);
  innerMat.colorNode = mix(vista.mul(0.92), color(0xffc966).mul(2.4), edgeHeat);
  innerMat.opacityNode = innerAlpha;

  const innerDisc = new THREE.Mesh(new THREE.CircleGeometry(RADIUS * 0.96, 64), innerMat);
  innerDisc.renderOrder = 6;
  group.add(innerDisc);

  // B. Swirling incandescent fiery ring corona (additive)
  const ringMat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const rUV = uv().sub(0.5).mul(2.0);
  const rr = length(rUV);
  const ra = atan(rUV.y, rUV.x);
  // Target ring sits at rr = 0.68 inside the 3.4m quad so outer fiery tendrils have plenty of breathing room
  const distFromRim = abs(rr.sub(0.68));
  const swirl1 = mx_noise_float(vec3(cos(ra.mul(4.0).add(shaderUniforms.uSimTime.mul(4.2))),
    sin(ra.mul(4.0).add(shaderUniforms.uSimTime.mul(4.2))), rr.mul(8.0))).mul(0.5).add(0.5);
  const swirl2 = mx_noise_float(vec3(cos(ra.mul(10.0).sub(shaderUniforms.uSimTime.mul(7.5))),
    sin(ra.mul(10.0).sub(shaderUniforms.uSimTime.mul(7.5))), rr.mul(14.0).sub(shaderUniforms.uSimTime.mul(3.0)))).mul(0.5).add(0.5);
  const wobble = (swirl1.sub(0.5)).mul(0.055).add((swirl2.sub(0.5)).mul(0.032));
  const dRim = abs(rr.sub(float(0.68).add(wobble)));

  const hotCore = pow(clamp(float(1.0).sub(dRim.div(0.045)), 0.0, 1.0), 3.4);
  const midFlame = pow(clamp(float(1.0).sub(dRim.div(0.135)), 0.0, 1.0), 2.5).mul(swirl2.mul(0.95).add(0.25));
  const outerHalo = pow(clamp(float(1.0).sub(distFromRim.div(0.24)), 0.0, 1.0), 3.4).mul(0.32);

  const flameCol = color(0xd83204).mul(outerHalo)
    .add(color(0xff740c).mul(midFlame).mul(1.45))
    .add(color(0xffe6a0).mul(hotCore).mul(2.15));
  ringMat.colorNode = flameCol.mul(smoothstep(0.0, 0.25, uOpen));

  const ringQuad = new THREE.Mesh(new THREE.PlaneGeometry(RADIUS * 2.94, RADIUS * 2.94), ringMat);
  ringQuad.renderOrder = 7;
  group.add(ringQuad);

  // Second subtle offset tilted fiery wispy ring for parallax richness when viewed from the side!
  const ringQuad2 = new THREE.Mesh(new THREE.PlaneGeometry(RADIUS * 2.88, RADIUS * 2.88), ringMat);
  ringQuad2.position.z = 0.025;
  ringQuad2.rotation.z = 1.7;
  ringQuad2.renderOrder = 7;
  group.add(ringQuad2);

  // C. 720 GPU-instanced tangential sparks shooting off the spinning rim like a sparkler!
  const SPARKS = sparkCount;
  const sGeo = new THREE.PlaneGeometry(0.022, 0.22);
  const sInst = new THREE.InstancedBufferGeometry();
  sInst.index = sGeo.index;
  sInst.attributes.position = sGeo.attributes.position;
  sInst.attributes.uv = sGeo.attributes.uv;
  const sData = new Float32Array(SPARKS * 4);
  const sData2 = new Float32Array(SPARKS * 2);
  for (let i = 0; i < SPARKS; i++) {
    sData[i * 4] = Math.random() * Math.PI * 2;     // spawn angle
    sData[i * 4 + 1] = Math.random();                // life phase offset
    sData[i * 4 + 2] = 0.9 + Math.random() * 1.9;    // life speed
    sData[i * 4 + 3] = 0.32 + Math.random() * 0.95;  // fly-out distance / tangential velocity
    sData2[i * 2] = (Math.random() - 0.5) * 0.22;    // z jitter
    sData2[i * 2 + 1] = 0.45 + Math.random() * 1.35; // length scale
  }
  sInst.setAttribute('aSpark', new THREE.InstancedBufferAttribute(sData, 4));
  sInst.setAttribute('aSpark2', new THREE.InstancedBufferAttribute(sData2, 2));
  sInst.instanceCount = SPARKS;

  const sparkMat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });

  const aSpark = attribute('aSpark', 'vec4');
  const aSpark2 = attribute('aSpark2', 'vec2');
  const life = fract(shaderUniforms.uSimTime.mul(aSpark.z).add(aSpark.y));
  const spinAng = aSpark.x.add(shaderUniforms.uSimTime.mul(1.8));
  const ca = cos(spinAng);
  const sa = sin(spinAng);
  // Radial & tangential unit vectors in portal-local XY
  const radial = vec3(ca, sa, float(0.0));
  const tangent = vec3(sa.negate(), ca, float(0.0));
  const rJitter = float(RADIUS).add(sin(aSpark.x.mul(19.0)).mul(0.055));
  const fly = aSpark.w.mul(life);
  const grav = vec3(0.0, life.mul(life).mul(-0.42), 0.0);
  const centerPos = radial.mul(rJitter.add(fly.mul(0.28)))
    .add(tangent.mul(fly.mul(0.88)))
    .add(vec3(0.0, 0.0, aSpark2.x.mul(life.mul(1.4).add(0.25))))
    .add(grav);

  // Align elongated spark streak along its velocity vector
  const streakDir = normalize(tangent.mul(0.88).add(radial.mul(0.28)).add(vec3(0.0, life.mul(-0.5), 0.0)));
  const streakSide = vec3(streakDir.y.negate(), streakDir.x, float(0.0));
  const shrink = float(1.0).sub(life).mul(smoothstep(0.0, 0.08, life));
  const lp = positionLocal;
  sparkMat.positionNode = centerPos
    .add(streakSide.mul(lp.x.mul(shrink.mul(1.25).add(0.2))))
    .add(streakDir.mul(lp.y.mul(aSpark2.y).mul(shrink.mul(1.3).add(0.25))));

  const su = uv();
  const sFade = smoothstep(0.0, 0.25, su.y).mul(smoothstep(1.0, 0.35, su.y))
    .mul(smoothstep(0.0, 0.45, su.x)).mul(smoothstep(1.0, 0.55, su.x));
  const sCol = mix(color(0xfff4c8), color(0xff5e08), pow(life, 0.85));
  sparkMat.colorNode = sCol.mul(sFade).mul(shrink).mul(4.5).mul(smoothstep(0.02, 0.3, uOpen));

  const sparkMesh = new THREE.Mesh(sInst, sparkMat);
  sparkMesh.renderOrder = 8;
  sparkMesh.frustumCulled = false;
  group.add(sparkMesh);

  // D. Warm flickering dynamic PointLight casting golden-orange bounce across the room & parquet
  const light = new THREE.PointLight(0xff8c24, 24, 13.5, 1.55);
  light.position.set(0, 0.0, 0.25);
  light.castShadow = false;
  group.add(light);

  // State & helper API
  let targetOpen = 1.0;
  let openVal = 0.0;
  let realmIndex = 1; // Default destination from Sanctum -> Kyrat Sky-Shrine!
  let realmBlend = 1.0;
  const realmDefs = [
    { id: 'sanctum', name: 'Sanctum Arcanum' },
    { id: 'kyrat', name: 'Kyrat Sky-Shrine' },
    { id: 'dockyard', name: 'Harbor Dockyard' },
    { id: 'rooftop', name: 'Midtown Rooftop' },
  ];

  group.position.set(-1.72, 1.82, -2.15);
  group.rotation.y = 0.34;
  group.scale.setScalar(0.001);
  scene.add(group);

  return {
    group,
    light,
    radius: RADIUS,
    getRealmName: () => realmDefs[realmIndex].name,
    getDestId: () => realmDefs[realmIndex].id,
    getDestIndex: () => realmIndex,
    setDestIndex(idx, snap = false) {
      realmIndex = ((idx % realmDefs.length) + realmDefs.length) % realmDefs.length;
      if (snap) {
        realmBlend = realmIndex;
        uRealm.value = realmIndex;
      }
      return realmDefs[realmIndex];
    },
    cycleRealm(skipId = null) {
      do {
        realmIndex = (realmIndex + 1) % realmDefs.length;
      } while (skipId && realmDefs[realmIndex].id === skipId);
      return realmDefs[realmIndex];
    },
    summonAt(pos, lookTarget) {
      group.position.copy(pos);
      if (lookTarget) {
        const flat = new THREE.Vector3(lookTarget.x, pos.y, lookTarget.z);
        group.lookAt(flat);
      }
      openVal = 0.02;
      targetOpen = 1.0;
      shaderUniforms.uPortalPos.value.copy(pos);
    },
    setOpen(isOpen) {
      targetOpen = isOpen ? 1.0 : 0.0;
    },
    snapOpen() {
      targetOpen = 1.0;
      openVal = 1.0;
      uOpen.value = 1.0;
      group.scale.setScalar(1.0);
      group.visible = true;
    },
    update(dt, realTime, simTime) {
      const rate = targetOpen > openVal ? 3.2 : 4.5;
      openVal += (targetOpen - openVal) * Math.min(1, dt * rate);
      uOpen.value = openVal;
      const sc = Math.max(0.001, THREE.MathUtils.smoothstep(openVal, 0, 1));
      group.scale.setScalar(sc);
      group.visible = openVal > 0.008;

      realmBlend += (realmIndex - realmBlend) * Math.min(1, dt * 3.8);
      uRealm.value = realmBlend;

      // Subtle living ring breathe & fire flicker
      const flicker =
        0.92 +
        Math.sin(realTime * 17.3) * 0.06 +
        Math.sin(realTime * 29.7) * 0.04 +
        Math.cos(realTime * 11.1) * 0.03;
      light.intensity = 15.5 * sc * flicker;
      shaderUniforms.uPortalEnergy.value = sc * flicker;
      shaderUniforms.uPortalPos.value.copy(group.position);
      innerDisc.rotation.z = Math.sin(simTime * 0.6) * 0.04;
    },
  };
}

/**
 * 4. Animated Floating Wax Candles & Sconce Flames (teardrop TSL flame + warm additive halo).
 */
export function createCandleSystem(scene, candleGltf, sconceFlameWorldPositions) {
  // Hand-curated graceful soaring arcs matching our Sanctum concept preview (34 floating candles)
  const floatData = [];
  const rng = (() => {
    let s = 4242;
    return () => ((s = (s * 16807) % 2147483647) / 2147483647);
  })();
  for (let i = 0; i < 34; i++) {
    const a = (i / 34) * Math.PI * 2 + (rng() - 0.5) * 0.14;
    // Keep right in front of the circular seal window center slightly open for clean framing
    const normA = Math.atan2(Math.sin(a), Math.cos(a)); // -Z is -pi/2
    const nearWindow = Math.abs(normA + Math.PI / 2) < 0.28;
    const r = 3.25 + rng() * 2.15;
    const y = (nearWindow ? 4.35 : 3.25) + rng() * 2.55;
    const scale = 0.85 + rng() * 0.68;
    floatData.push({ x: Math.cos(a) * r, y, z: Math.sin(a) * r, scale, phase: rng() * Math.PI * 2 });
  }

  // Instance wax candle GLB meshes (2 submeshes: wax body + iron wick)
  const candleMeshes = [];
  candleGltf.scene.traverse((o) => {
    if (o.isMesh) {
      const im = new THREE.InstancedMesh(o.geometry, o.material, floatData.length);
      im.castShadow = false;
      im.receiveShadow = false;
      scene.add(im);
      candleMeshes.push(im);
    }
  });

  // Shared teardrop flame billboard sprites (for floating candles + wall sconces!)
  const totalFlames = floatData.length + sconceFlameWorldPositions.length;
  const fGeo = new THREE.PlaneGeometry(1, 1);
  const fInst = new THREE.InstancedBufferGeometry();
  fInst.index = fGeo.index;
  fInst.attributes.position = fGeo.attributes.position;
  fInst.attributes.uv = fGeo.attributes.uv;
  const fPos = new Float32Array(totalFlames * 3);
  const fPhase = new Float32Array(totalFlames);
  for (let i = 0; i < floatData.length; i++) {
    fPos[i * 3] = floatData[i].x;
    fPos[i * 3 + 1] = floatData[i].y + 0.44 * floatData[i].scale;
    fPos[i * 3 + 2] = floatData[i].z;
    fPhase[i] = floatData[i].phase;
  }
  sconceFlameWorldPositions.forEach((p, idx) => {
    const i = floatData.length + idx;
    fPos[i * 3] = p.x;
    fPos[i * 3 + 1] = p.y;
    fPos[i * 3 + 2] = p.z;
    fPhase[i] = idx * 1.37;
  });
  const fPosAttr = new THREE.InstancedBufferAttribute(fPos, 3);
  fInst.setAttribute('aFPos', fPosAttr);
  fInst.setAttribute('aFPhase', new THREE.InstancedBufferAttribute(fPhase, 1));
  fInst.instanceCount = totalFlames;

  const flameMat = new THREE.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const aFPos = attribute('aFPos', 'vec3');
  const aFPhase = attribute('aFPhase', 'float');
  const flick = sin(shaderUniforms.uSimTime.mul(13.0).add(aFPhase.mul(7.0)))
    .mul(0.08)
    .add(sin(shaderUniforms.uSimTime.mul(23.0).add(aFPhase.mul(3.0))).mul(0.05))
    .add(1.0);
  flameMat.positionNode = aFPos;
  flameMat.scaleNode = vec2(float(0.16), float(0.28).mul(flick));

  const fu = uv();
  const fx = fu.x.sub(0.5).mul(2.0);
  const fy = fu.y;
  // Sway tip gently with time
  const sway = sin(shaderUniforms.uSimTime.mul(9.0).add(aFPhase)).mul(0.14).mul(fy);
  const tear = length(vec2(fx.sub(sway).div(mix(float(0.45), float(0.10), fy)), fy.sub(0.36).div(0.42)));
  const core = smoothstep(0.65, 0.0, tear);
  const halo = pow(clamp(float(1.0).sub(length(fu.sub(vec2(0.5, 0.4))).mul(2.0)), 0.0, 1.0), 2.6);
  flameMat.colorNode = color(0xff7718).mul(halo).mul(1.15)
    .add(color(0xffc952).mul(core).mul(2.2))
    .add(color(0xfffbe0).mul(pow(core, 3.0)).mul(2.8));

  const flameMesh = new THREE.Mesh(fInst, flameMat);
  flameMesh.frustumCulled = false;
  flameMesh.renderOrder = 6;
  scene.add(flameMesh);

  const dummy = new THREE.Object3D();
  const update = (simTime) => {
    for (let i = 0; i < floatData.length; i++) {
      const c = floatData[i];
      const bob = Math.sin(simTime * 0.95 + c.phase) * 0.11;
      dummy.position.set(c.x, c.y + bob, c.z);
      dummy.rotation.set(
        Math.sin(simTime * 0.6 + c.phase) * 0.04,
        c.phase,
        Math.cos(simTime * 0.55 + c.phase) * 0.04,
      );
      dummy.scale.set(c.scale * 0.95, c.scale, c.scale * 0.95);
      dummy.updateMatrix();
      for (const im of candleMeshes) im.setMatrixAt(i, dummy.matrix);
      fPos[i * 3 + 1] = c.y + bob + 0.46 * c.scale;
    }
    for (const im of candleMeshes) im.instanceMatrix.needsUpdate = true;
    fPosAttr.needsUpdate = true;
  };
  update(0);
  return { update };
}

/**
 * 5. Subtle Concentric Glowing Rune Mandala inlaid on the center parquet floor.
 */
export function createFloorRuneSeal(scene, mandalaTex) {
  const group = new THREE.Group();
  const uGlow = uniform(0.14);
  const uTint = uniform(new THREE.Color(0xffb84d));

  const makeDisc = (radius, opacityMul) => {
    const mat = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const mTex = mandalaTex ? texture(mandalaTex, uv()) : color(0xffc966);
    mat.colorNode = mTex.rgb.mul(uTint).mul(mTex.a).mul(uGlow).mul(opacityMul);
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2, radius * 2), mat);
    mesh.rotation.x = -Math.PI / 2;
    mesh.renderOrder = 2;
    return mesh;
  };

  const outer = makeDisc(4.32, 0.72);
  outer.position.y = 0.026;
  const inner = makeDisc(2.06, 1.0);
  inner.position.y = 0.030;
  group.add(outer, inner);
  scene.add(group);

  let pulse = 0;
  return {
    group,
    triggerPulse(amount = 0.95) {
      pulse = Math.max(pulse, amount);
    },
    update(dt, simTime, mirrorMix, chronoMix) {
      pulse = Math.max(0, pulse - dt * 1.15);
      outer.rotation.z = simTime * 0.045;
      inner.rotation.z = -simTime * 0.095;
      const base = 0.055 + mirrorMix * 0.48 + chronoMix * 0.58 + pulse;
      uGlow.value = base;
      uTint.value
        .setHex(0xffb347)
        .lerp(new THREE.Color(0x52ccff), mirrorMix)
        .lerp(new THREE.Color(0x28ff8c), chronoMix);
    },
  };
}

/**
 * 6. First-Person Conjured Eldritch Mandala Shields (RMB) + Emerald Chrono Mandala (T).
 */
export function createPlayerMandalas(camera, mandalaTex) {
  const makeShield = (size, tintHex) => {
    const uAlpha = uniform(0);
    const uTint = uniform(new THREE.Color(tintHex));
    const mat = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
    });
    const t = mandalaTex ? texture(mandalaTex, uv()) : color(tintHex);
    mat.colorNode = t.rgb.mul(uTint).mul(t.a).mul(uAlpha).mul(2.4);
    const g = new THREE.Group();
    const m1 = new THREE.Mesh(new THREE.PlaneGeometry(size, size), mat);
    const m2 = new THREE.Mesh(new THREE.PlaneGeometry(size * 0.62, size * 0.62), mat);
    m2.position.z = 0.04;
    g.add(m1, m2);
    g.renderOrder = 10;
    camera.add(g);
    return { g, m1, m2, uAlpha, uTint };
  };

  const shieldL = makeShield(0.56, 0xffa62b);
  shieldL.g.position.set(-0.46, -0.22, -1.02);
  shieldL.g.rotation.y = 0.34;

  const shieldR = makeShield(0.56, 0xffa62b);
  shieldR.g.position.set(0.46, -0.22, -1.02);
  shieldR.g.rotation.y = -0.34;

  const shieldCenter = makeShield(0.84, 0xffc14d);
  shieldCenter.g.position.set(0.0, -0.06, -1.32);

  const chronoRing = makeShield(1.38, 0x24ff86);
  chronoRing.g.position.set(0.0, -0.04, -1.28);

  let shieldAmt = 0;
  let flashAmt = 0;
  return {
    flashDeflect() {
      flashAmt = 1.0;
    },
    update(dt, realTime, shieldActive, chronoMix, activePlay) {
      const target = activePlay && shieldActive ? 1.0 : 0.0;
      shieldAmt += (target - shieldAmt) * Math.min(1, dt * 11.0);
      flashAmt = Math.max(0, flashAmt - dt * 3.8);

      const s = shieldAmt;
      const sc = Math.max(0.001, 0.25 + s * 0.75 + flashAmt * 0.14);
      [shieldL, shieldR, shieldCenter].forEach((sh, idx) => {
        sh.g.visible = s > 0.01;
        sh.g.scale.setScalar(sc);
        sh.m1.rotation.z = realTime * (idx === 1 ? -1.4 : 1.4);
        sh.m2.rotation.z = realTime * (idx === 1 ? 2.6 : -2.6);
        sh.uAlpha.value = s * (idx === 2 ? 0.24 : 0.62) + flashAmt * 0.55;
      });

      const cs = activePlay ? chronoMix : 0;
      chronoRing.g.visible = cs > 0.02;
      chronoRing.g.scale.setScalar(Math.max(0.001, 0.65 + cs * 0.45));
      chronoRing.m1.rotation.z = -realTime * 0.65;
      chronoRing.m2.rotation.z = realTime * 1.15;
      chronoRing.uAlpha.value = cs * 0.36;
    },
  };
}

/**
 * 7. Mirror Dimension Floating Fractal Geometric Prisms (levitate & shimmer when M is active).
 */
export function createMirrorPrisms(scene, count = 26) {
  const group = new THREE.Group();
  const viewDir = normalize(cameraPosition.sub(positionWorld));
  const fres = pow(float(1.0).sub(clamp(abs(dot(normalWorld, viewDir)), 0.0, 1.0)), 2.0);
  const prismMat = new THREE.MeshPhysicalNodeMaterial({
    color: 0x9edcff,
    roughness: 0.08,
    metalness: 0.25,
    transparent: true,
    depthWrite: false,
    clearcoat: 1.0,
    envMapIntensity: 1.8,
  });
  prismMat.opacityNode = mix(float(0.18), float(0.78), fres).mul(shaderUniforms.uMirrorMix);
  prismMat.emissiveNode = mix(color(0x38b6ff), color(0xffc971), fres)
    .mul(fres.add(0.2))
    .mul(shaderUniforms.uMirrorMix)
    .mul(1.65);

  const wireMat = new THREE.MeshBasicNodeMaterial({
    color: 0x9ee8ff,
    wireframe: true,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  wireMat.opacityNode = shaderUniforms.uMirrorMix.mul(0.55);

  const geos = [
    new THREE.OctahedronGeometry(0.32, 0),
    new THREE.IcosahedronGeometry(0.28, 0),
    new THREE.TorusGeometry(0.42, 0.025, 6, 6),
    new THREE.TetrahedronGeometry(0.34, 0),
  ];

  const items = [];
  for (let i = 0; i < count; i++) {
    const g = geos[i % geos.length];
    const m = new THREE.Mesh(g, prismMat);
    const w = new THREE.Mesh(g, wireMat);
    w.scale.setScalar(1.04);
    m.add(w);
    const a = (i / count) * Math.PI * 2;
    const r = 3.0 + (i % 4) * 0.75;
    const y = 1.4 + ((i * 1.37) % 4.6);
    m.position.set(Math.cos(a) * r, y, Math.sin(a) * r);
    const baseScale = 0.55 + (i % 5) * 0.24;
    items.push({ mesh: m, baseY: y, baseScale, phase: i * 0.91, spd: 0.35 + (i % 3) * 0.22 });
    group.add(m);
  }
  scene.add(group);

  return {
    update(simTime, mirrorMix) {
      group.visible = mirrorMix > 0.01;
      if (!group.visible) return;
      for (const it of items) {
        it.mesh.scale.setScalar(Math.max(0.001, it.baseScale * mirrorMix));
        it.mesh.position.y = it.baseY + Math.sin(simTime * it.spd + it.phase) * 0.45 * mirrorMix;
        it.mesh.rotation.x = simTime * it.spd + it.phase;
        it.mesh.rotation.y = simTime * it.spd * 1.3;
      }
    },
  };
}

/**
 * 8. Procedural TSL Atmospheric Sky Dome (gradient + sun disc + Mie halo + drifting fractal clouds).
 */
export function createSkyDome(parent, {
  topHex,
  midHex,
  botHex,
  sunDir = new THREE.Vector3(0.3, 0.25, -0.9),
  sunHex = 0xffe0a8,
  sunSize = 0.045,
  cloudStrength = 0.38,
  cloudTint = 0xfff0dc,
  radius = 165,
}) {
  const mat = new THREE.MeshBasicNodeMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
  });
  const dir = normalize(positionLocal);
  const h = dir.y;
  const cTop = color(topHex);
  const cMid = color(midHex);
  const cBot = color(botHex);
  const grad = mix(
    mix(cBot, cMid, smoothstep(-0.18, 0.08, h)),
    cTop,
    smoothstep(0.06, 0.68, h),
  );

  // Subtle Mirror-Dimension cyan-sapphire sky tint
  const skyMirror = mix(grad, mix(color(0x0c243b), color(0x4bc6ff), smoothstep(-0.1, 0.45, h)), shaderUniforms.uMirrorMix.mul(0.55));

  const sd = sunDir.clone().normalize();
  const sVec = vec3(sd.x, sd.y, sd.z);
  const sDot = clamp(dot(dir, sVec), 0.0, 1.0);
  const sunDisc = smoothstep(1.0 - sunSize * sunSize, 1.0 - sunSize * sunSize * 0.22, sDot);
  const sunHalo = pow(sDot, 10.0).mul(0.65).add(pow(sDot, 48.0).mul(1.2));
  const sunCol = color(sunHex).mul(sunDisc.mul(3.4).add(sunHalo));

  // Drifting animated high-altitude wispy clouds
  const cloudUV = vec3(
    dir.x.div(clamp(h.add(0.18), 0.14, 1.2)).mul(1.15).add(shaderUniforms.uSimTime.mul(0.012)),
    dir.z.div(clamp(h.add(0.18), 0.14, 1.2)).mul(1.15),
    float(2.4),
  );
  const cn = mx_fractal_noise_float(cloudUV, 3, 2.1, 0.5).mul(0.5).add(0.5);
  const cloudMask = smoothstep(0.46, 0.78, cn).mul(smoothstep(0.0, 0.24, h)).mul(float(cloudStrength));
  const cloudLit = mix(color(cloudTint), color(sunHex), pow(sDot, 4.0).mul(0.7));

  mat.colorNode = mix(skyMirror.add(sunCol), cloudLit, cloudMask);
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 20), mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  parent.add(mesh);
  return mesh;
}

/**
 * 9. Roaring Animated TSL Fire Plumes for the 4 Sanctum Standing Braziers.
 */
export function createBrazierFlames(parent, positions) {
  const mat = new THREE.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const aPos = attribute('aPos', 'vec3');
  const aPh = attribute('aPh', 'float');
  const flick = sin(shaderUniforms.uSimTime.mul(14.0).add(aPh.mul(5.0))).mul(0.12).add(1.0);
  mat.positionNode = aPos;
  mat.scaleNode = vec2(float(0.62), float(0.95).mul(flick));

  const u = uv();
  const nx = mx_noise_float(vec3(u.x.mul(5.0), u.y.mul(6.0).sub(shaderUniforms.uSimTime.mul(6.5)), aPh)).mul(0.28);
  const cx = u.x.sub(0.5).mul(2.0).add(nx.mul(u.y));
  const shape = length(vec2(cx.div(mix(float(0.75), float(0.14), u.y)), u.y.sub(0.32).div(0.62)));
  const fire = smoothstep(0.85, 0.0, shape);
  const col = mix(color(0xff3806), color(0xff9e1b), smoothstep(0.15, 0.65, fire))
    .add(color(0xfff4c2).mul(pow(fire, 3.0)).mul(2.4));
  mat.colorNode = col.mul(fire).mul(2.1);

  const count = positions.length;
  const base = new THREE.PlaneGeometry(1, 1);
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = base.index;
  inst.attributes.position = base.attributes.position;
  inst.attributes.uv = base.attributes.uv;
  const pa = new Float32Array(count * 3);
  const ph = new Float32Array(count);
  positions.forEach((p, i) => {
    pa[i * 3] = p.x;
    pa[i * 3 + 1] = p.y;
    pa[i * 3 + 2] = p.z;
    ph[i] = i * 2.13;
  });
  inst.setAttribute('aPos', new THREE.InstancedBufferAttribute(pa, 3));
  inst.setAttribute('aPh', new THREE.InstancedBufferAttribute(ph, 1));
  inst.instanceCount = count;
  const m = new THREE.Mesh(inst, mat);
  m.frustumCulled = false;
  m.renderOrder = 6;
  parent.add(m);
  return m;
}

/**
 * 10. Vibrant 5-Color Himalayan Prayer Flags fluttering in the mountain breeze (TSL wind shader!).
 */
export function createPrayerFlagLines(parent, lines) {
  const colors = [0x2f5382, 0xd8cfc0, 0x99352b, 0x356443, 0xba8f2e];
  const ropeMat = new THREE.MeshBasicMaterial({ color: 0x3b3126 });

  const flagMats = colors.map((hex, cIdx) => {
    const m = new THREE.MeshStandardNodeMaterial({
      color: hex,
      roughness: 0.92,
      metalness: 0.0,
      side: THREE.DoubleSide,
    });
    // Pin top edge (uv.y = 1), ripple and billow bottom edge (uv.y = 0) with uSimTime!
    const hang = float(1.0).sub(uv().y);
    const wave = sin(shaderUniforms.uSimTime.mul(6.8).add(positionWorld.x.mul(2.4)).add(positionWorld.z.mul(1.8)).add(float(cIdx)))
      .mul(0.085)
      .mul(hang);
    const flutter = cos(shaderUniforms.uSimTime.mul(13.5).add(uv().x.mul(6.0)).add(positionWorld.x.mul(5.0)))
      .mul(0.025)
      .mul(hang);
    m.positionNode = positionLocal.add(vec3(flutter, float(0.0), wave.add(hang.mul(0.055))));
    return m;
  });

  const flagGeo = new THREE.PlaneGeometry(0.28, 0.34, 2, 3);
  flagGeo.translate(0, -0.17, 0); // pivot along top rope edge!

  const perColorMatrices = colors.map(() => []);
  const dummy = new THREE.Object3D();

  for (const { a, b, sag = 0.85, count = 20 } of lines) {
    // Catenary rope
    const pts = [];
    for (let i = 0; i <= 18; i++) {
      const t = i / 18;
      const p = new THREE.Vector3().lerpVectors(a, b, t);
      p.y -= Math.sin(t * Math.PI) * sag;
      pts.push(p);
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const rope = new THREE.Mesh(new THREE.TubeGeometry(curve, 20, 0.014, 5, false), ropeMat);
    parent.add(rope);

    const yaw = Math.atan2(b.z - a.z, b.x - a.x);
    for (let i = 1; i < count; i++) {
      const t = i / count;
      const p = curve.getPointAt(t);
      dummy.position.copy(p);
      dummy.rotation.set(0, -yaw, 0);
      dummy.scale.setScalar(0.92 + ((i * 37) % 10) * 0.02);
      dummy.updateMatrix();
      perColorMatrices[i % colors.length].push(dummy.matrix.clone());
    }
  }

  perColorMatrices.forEach((matsArr, ci) => {
    if (!matsArr.length) return;
    const im = new THREE.InstancedMesh(flagGeo, flagMats[ci], matsArr.length);
    matsArr.forEach((mx, k) => im.setMatrixAt(k, mx));
    im.instanceMatrix.needsUpdate = true;
    parent.add(im);
  });
}

/**
 * 11. GPU-Animated Slanting Rainstorm (CoD Dockyard) — freezes dead in mid-air on Chrono Seal [T]!
 */
export function createRainSystem(parent, count = 900) {
  const base = new THREE.PlaneGeometry(1, 1);
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = base.index;
  inst.attributes.position = base.attributes.position;
  inst.attributes.uv = base.attributes.uv;

  const seeds = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    seeds[i * 4] = (Math.random() - 0.5) * 32.0;   // x
    seeds[i * 4 + 1] = Math.random();               // phase y
    seeds[i * 4 + 2] = (Math.random() - 0.5) * 32.0;// z
    seeds[i * 4 + 3] = 0.85 + Math.random() * 0.65; // speed mul
  }
  inst.setAttribute('aRain', new THREE.InstancedBufferAttribute(seeds, 4));
  inst.instanceCount = count;

  const mat = new THREE.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const aR = attribute('aRain', 'vec4');
  const fall = fract(aR.y.sub(shaderUniforms.uSimTime.mul(1.55).mul(aR.w)));
  const yPos = fall.mul(16.0);
  const windX = float(1.0).sub(fall).mul(2.1);
  mat.positionNode = vec3(aR.x.add(windX), yPos, aR.z);
  mat.scaleNode = vec2(float(0.026), float(0.88));
  mat.rotationNode = float(0.14);

  const u = uv();
  const streak = smoothstep(0.0, 0.35, u.y).mul(smoothstep(1.0, 0.65, u.y))
    .mul(smoothstep(0.0, 0.45, u.x)).mul(smoothstep(1.0, 0.55, u.x));
  const rainCol = mix(color(0xaad0ee), color(0x4dff9e), shaderUniforms.uChronoMix.mul(0.55));
  mat.colorNode = rainCol.mul(streak).mul(0.58);

  const mesh = new THREE.Mesh(inst, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = 5;
  parent.add(mesh);
  return mesh;
}

/**
 * 12. Drifting Golden-Lit Himalayan Snow / Mountain Pollen Flakes (Kyrat Sky-Shrine).
 */
export function createSnowSystem(parent, count = 340) {
  const base = new THREE.PlaneGeometry(1, 1);
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = base.index;
  inst.attributes.position = base.attributes.position;
  inst.attributes.uv = base.attributes.uv;
  const seeds = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    seeds[i * 4] = (Math.random() - 0.5) * 28.0;
    seeds[i * 4 + 1] = Math.random();
    seeds[i * 4 + 2] = (Math.random() - 0.5) * 28.0;
    seeds[i * 4 + 3] = 0.45 + Math.random() * 0.9;
  }
  inst.setAttribute('aSn', new THREE.InstancedBufferAttribute(seeds, 4));
  inst.instanceCount = count;

  const mat = new THREE.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const aS = attribute('aSn', 'vec4');
  const t = shaderUniforms.uSimTime;
  const fy = fract(aS.y.sub(t.mul(0.065).mul(aS.w))).mul(11.0);
  const fx = aS.x.add(sin(t.mul(0.9).add(aS.z)).mul(0.85)).add(t.mul(0.45));
  const wrapX = fract(fx.div(28.0).add(0.5)).sub(0.5).mul(28.0);
  mat.positionNode = vec3(wrapX, fy, aS.z);
  mat.scaleNode = aS.w.mul(0.055);
  const d = length(uv().sub(0.5)).mul(2.0);
  mat.colorNode = color(0xfff4df).mul(pow(clamp(float(1.0).sub(d), 0.0, 1.0), 2.2)).mul(0.82);
  const m = new THREE.Mesh(inst, mat);
  m.frustumCulled = false;
  m.renderOrder = 5;
  parent.add(m);
  return m;
}

/**
 * 13. Billowing Soft Translucent Steam Plumes rising from NYC Rooftop Vents.
 */
export function createSteamPlumes(parent, ventPositions) {
  const perVent = 14;
  const count = ventPositions.length * perVent;
  const base = new THREE.PlaneGeometry(1, 1);
  const inst = new THREE.InstancedBufferGeometry();
  inst.index = base.index;
  inst.attributes.position = base.attributes.position;
  inst.attributes.uv = base.attributes.uv;
  const aV = new Float32Array(count * 4);
  ventPositions.forEach((vp, vi) => {
    for (let k = 0; k < perVent; k++) {
      const i = vi * perVent + k;
      aV[i * 4] = vp.x;
      aV[i * 4 + 1] = vp.y;
      aV[i * 4 + 2] = vp.z;
      aV[i * 4 + 3] = (k / perVent) + Math.random() * 0.06;
    }
  });
  inst.setAttribute('aVent', new THREE.InstancedBufferAttribute(aV, 4));
  inst.instanceCount = count;

  const mat = new THREE.SpriteNodeMaterial({
    transparent: true,
    depthWrite: false,
  });
  const av = attribute('aVent', 'vec4');
  const life = fract(shaderUniforms.uSimTime.mul(0.28).add(av.w));
  const rise = life.mul(3.4);
  const driftX = life.mul(1.15).add(sin(shaderUniforms.uSimTime.mul(1.5).add(av.w.mul(12.0))).mul(0.22).mul(life));
  mat.positionNode = vec3(av.x.add(driftX), av.y.add(rise), av.z.add(life.mul(0.45)));
  mat.scaleNode = mix(float(0.55), float(2.35), life);
  const d = length(uv().sub(0.5)).mul(2.0);
  const puff = pow(clamp(float(1.0).sub(d), 0.0, 1.0), 2.1);
  const fade = smoothstep(0.0, 0.2, life).mul(smoothstep(1.0, 0.35, life));
  mat.colorNode = color(0xf5d6bf);
  mat.opacityNode = puff.mul(fade).mul(0.24);
  const m = new THREE.Mesh(inst, mat);
  m.frustumCulled = false;
  m.renderOrder = 5;
  parent.add(m);
  return m;
}

/**
 * 14. Soft Additive Fresnel-Faded Volumetric Floodlight Cone (CoD Dockyard).
 */
export function createVolumetricCone(parent, origin, target, rTop, rBot, hex, intensity = 0.26) {
  const dir = target.clone().sub(origin);
  const len = dir.length();
  const geo = new THREE.CylinderGeometry(rTop, rBot, len, 24, 1, true);
  const mat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });
  const viewDir = normalize(cameraPosition.sub(positionWorld));
  const edge = pow(clamp(abs(dot(normalWorld, viewDir)), 0.0, 1.0), 2.0);
  const axial = smoothstep(0.0, 0.65, uv().y).mul(smoothstep(1.0, 0.85, uv().y));
  mat.colorNode = color(hex).mul(edge).mul(axial).mul(float(intensity));
  const m = new THREE.Mesh(geo, mat);
  m.position.copy(origin).addScaledVector(dir, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir.normalize());
  m.renderOrder = 4;
  m.frustumCulled = false;
  parent.add(m);
  return m;
}
