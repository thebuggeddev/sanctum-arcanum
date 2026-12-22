import * as THREE from 'three/webgpu';
import {
  color,
  float,
  mix,
  normalWorld,
  positionLocal,
  positionWorld,
  cameraPosition,
  normalize,
  dot,
  pow,
  abs,
  sin,
  cos,
  fract,
  floor,
  clamp,
  texture,
  uv,
  reflector,
  uniform,
  vec2,
  vec3,
  vec4,
  smoothstep,
  length,
  mx_noise_float,
} from 'three/tsl';

/**
 * Shared live TSL uniforms driven by atmosphere presets, Mirror Dimension, and Chrono Seal.
 */
export const shaderUniforms = {
  uTime: uniform(0),
  uSimTime: uniform(0),
  uWindowTint: uniform(new THREE.Color(1.0, 0.87, 0.62)),
  uWindowStrength: uniform(3.15),
  uMirrorMix: uniform(0),
  uChronoMix: uniform(0),
  uPortalEnergy: uniform(1.0),
  uPortalPos: uniform(new THREE.Vector3(-1.85, 1.82, -2.15)),
  uFloorReflectStrength: uniform(0.32),
  uRainMix: uniform(0.0),
  uPuddleTint: uniform(new THREE.Color(0x88b4dc)),
};

/**
 * Creates a tailored procedural PMREM environment texture for each realm so brass,
 * polished parquet, wet asphalt puddles, shipping containers, and glass catch realistic reflections.
 */
export function createSanctumEnvironment(renderer, realmId = 'sanctum') {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();

  if (realmId === 'kyrat') {
    envScene.background = new THREE.Color(0x6d99c7);
    const sun = new THREE.Mesh(
      new THREE.CircleGeometry(4.2, 24),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(8.0, 6.2, 3.8) }),
    );
    sun.position.set(12, 8, -14);
    sun.lookAt(0, 0, 0);
    envScene.add(sun);
    const horiz = new THREE.Mesh(
      new THREE.CylinderGeometry(16, 16, 8, 24, 1, true),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(1.35, 1.18, 0.96), side: THREE.BackSide }),
    );
    envScene.add(horiz);
    const gnd = new THREE.Mesh(
      new THREE.CircleGeometry(16, 20),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(0.36, 0.34, 0.30) }),
    );
    gnd.rotation.x = -Math.PI / 2;
    gnd.position.y = -4;
    envScene.add(gnd);
  } else if (realmId === 'dockyard') {
    envScene.background = new THREE.Color(0x1b2938);
    const lights = [
      [10, 9, -10, new THREE.Color(6.0, 7.5, 9.0)],
      [-10, 9, -8, new THREE.Color(7.5, 5.2, 2.8)],
      [8, 8, 10, new THREE.Color(5.5, 7.0, 8.5)],
      [-9, 8, 10, new THREE.Color(6.5, 4.6, 2.4)],
    ];
    for (const [x, y, z, col] of lights) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(4.5, 2.5), new THREE.MeshBasicMaterial({ color: col }));
      m.position.set(x, y, z);
      m.lookAt(0, 0, 0);
      envScene.add(m);
    }
  } else if (realmId === 'rooftop') {
    envScene.background = new THREE.Color(0x3a2d4c);
    const sun = new THREE.Mesh(
      new THREE.CircleGeometry(6.5, 24),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(7.2, 3.8, 1.6) }),
    );
    sun.position.set(-4, 4, -15);
    sun.lookAt(0, 0, 0);
    envScene.add(sun);
    const glow = new THREE.Mesh(
      new THREE.CylinderGeometry(16, 16, 7, 24, 1, true),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(1.45, 0.72, 0.42), side: THREE.BackSide }),
    );
    envScene.add(glow);
  } else {
    // Rich warm candlelit Sanctum rotunda
    envScene.background = new THREE.Color(0x140d09);
    const winDisc = new THREE.Mesh(
      new THREE.CircleGeometry(4.2, 32),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(6.8, 5.4, 3.3) }),
    );
    winDisc.position.set(0, 3.0, -9.5);
    envScene.add(winDisc);

    const portalRing = new THREE.Mesh(
      new THREE.RingGeometry(1.1, 1.75, 32),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(7.0, 3.2, 0.7) }),
    );
    portalRing.position.set(-4.2, 2.2, -5.8);
    portalRing.lookAt(0, 1.5, 0);
    envScene.add(portalRing);

    const candleMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.9, 1.75, 0.8) });
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      const strip = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.7), candleMat);
      strip.position.set(Math.cos(a) * 8.5, 4.8 + (i % 2) * 1.4, Math.sin(a) * 8.5);
      strip.lookAt(0, 2.0, 0);
      envScene.add(strip);
    }

    const floorBounce = new THREE.Mesh(
      new THREE.CircleGeometry(10, 24),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(0.85, 0.46, 0.22) }),
    );
    floorBounce.rotation.x = -Math.PI / 2;
    floorBounce.position.y = -3.0;
    envScene.add(floorBounce);

    const skyFill = new THREE.Mesh(
      new THREE.CircleGeometry(9, 24),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(0.42, 0.50, 0.68) }),
    );
    skyFill.rotation.x = Math.PI / 2;
    skyFill.position.y = 9.0;
    envScene.add(skyFill);
  }

  const envRT = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return envRT.texture;
}

/**
 * Loads all paired PBR texture maps and builds shared Three.js WebGPU
 * NodeMaterials keyed by the exact Blender material names inside our GLBs.
 */
export async function loadMaterialLibrary(
  scene,
  maxAnisotropy = 8,
  onProgress = () => {},
  { enableReflector = true } = {},
) {
  const loader = new THREE.TextureLoader();
  const base = './textures/';

  const loadTex = (file, { srgb = false, repeat = true, flipY = false } = {}) =>
    new Promise((resolve) => {
      loader.load(
        base + file,
        (tex) => {
          tex.flipY = flipY;
          tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
          tex.wrapS = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
          tex.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
          tex.anisotropy = Math.min(8, maxAnisotropy || 4);
          tex.needsUpdate = true;
          resolve(tex);
        },
        undefined,
        () => resolve(null),
      );
    });

  const files = [
    // Sanctum
    ['parquet_albedo', 'parquet_albedo.jpg', { srgb: true }],
    ['parquet_normal', 'parquet_normal.png', {}],
    ['parquet_rough', 'parquet_roughness.jpg', {}],
    ['parquet_ao', 'parquet_ao.jpg', {}],
    ['planks_albedo', 'mahogany_planks_albedo.jpg', { srgb: true }],
    ['planks_normal', 'mahogany_planks_normal.png', {}],
    ['planks_rough', 'mahogany_planks_roughness.jpg', {}],
    ['planks_ao', 'mahogany_planks_ao.jpg', {}],
    ['walnut_albedo', 'walnut_albedo.jpg', { srgb: true }],
    ['walnut_normal', 'walnut_normal.png', {}],
    ['walnut_rough', 'walnut_roughness.jpg', {}],
    ['walnut_ao', 'walnut_ao.jpg', {}],
    ['brass_albedo', 'brass_albedo.jpg', { srgb: true }],
    ['brass_normal', 'brass_normal.png', {}],
    ['brass_rough', 'brass_roughness.jpg', {}],
    ['brass_ao', 'brass_ao.jpg', {}],
    ['velvet_albedo', 'crimson_velvet_albedo.jpg', { srgb: true }],
    ['velvet_normal', 'crimson_velvet_normal.png', {}],
    ['velvet_rough', 'crimson_velvet_roughness.jpg', {}],
    ['sanctum_rug', 'sanctum_rug.png', { srgb: true, repeat: false }],
    ['sanctum_rug_normal', 'sanctum_rug_normal.png', { repeat: false }],
    ['book_albedo', 'book_spines_albedo.jpg', { srgb: true, repeat: false }],
    ['book_normal', 'book_spines_normal.png', { repeat: false }],
    ['stained_glass', 'stained_glass.jpg', { srgb: true, repeat: false }],
    ['grimoire_page', 'grimoire_page.jpg', { srgb: true, repeat: false }],
    ['rune_mandala', 'rune_mandala.png', { srgb: true, repeat: false, flipY: true }],

    // Kyrat (Far Cry 4-inspired)
    ['dirt_albedo', 'alpine_dirt_albedo.jpg', { srgb: true }],
    ['dirt_normal', 'alpine_dirt_normal.png', {}],
    ['dirt_rough', 'alpine_dirt_roughness.jpg', {}],
    ['rock_albedo', 'moss_rock_albedo.jpg', { srgb: true }],
    ['rock_normal', 'moss_rock_normal.png', {}],
    ['rock_rough', 'moss_rock_roughness.jpg', {}],
    ['stone_albedo', 'carved_stone_albedo.jpg', { srgb: true }],
    ['stone_normal', 'carved_stone_normal.png', {}],
    ['stone_rough', 'carved_stone_roughness.jpg', {}],
    ['pine_bough', 'pine_bough.png', { srgb: true, repeat: false }],

    // Dockyard (CoD-inspired) & Rooftop (Spider-Man-inspired)
    ['asphalt_albedo', 'asphalt_albedo.jpg', { srgb: true }],
    ['asphalt_normal', 'asphalt_normal.png', {}],
    ['asphalt_rough', 'asphalt_roughness.jpg', {}],
    ['rust_albedo', 'rust_metal_albedo.jpg', { srgb: true }],
    ['rust_normal', 'rust_metal_normal.png', {}],
    ['rust_rough', 'rust_metal_roughness.jpg', {}],
    ['concrete_albedo', 'concrete_albedo.jpg', { srgb: true }],
    ['concrete_normal', 'concrete_normal.png', {}],
    ['concrete_rough', 'concrete_roughness.jpg', {}],
    ['brick_albedo', 'red_brick_albedo.jpg', { srgb: true }],
    ['brick_normal', 'red_brick_normal.png', {}],
    ['brick_rough', 'red_brick_roughness.jpg', {}],
    ['nyc_facade_albedo', 'nyc_facade_albedo.jpg', { srgb: true }],
    ['nyc_facade_emissive', 'nyc_facade_emissive.jpg', { srgb: true }],
    ['nyc_facade_normal', 'nyc_facade_normal.png', {}],

    // 4 Live Portal Destination Vistas (matching all 4 3D worlds!)
    ['portal_sanctum', 'portal_sanctum.jpg', { srgb: true, repeat: false, flipY: true }],
    ['portal_kyrat', 'portal_kyrat.jpg', { srgb: true, repeat: false, flipY: true }],
    ['portal_dockyard', 'portal_dockyard.jpg', { srgb: true, repeat: false, flipY: true }],
    ['portal_rooftop', 'portal_rooftop.jpg', { srgb: true, repeat: false, flipY: true }],
  ];

  const T = {};
  let done = 0;
  await Promise.all(
    files.map(async ([key, fname, opts]) => {
      T[key] = await loadTex(fname, opts);
      done += 1;
      onProgress(done / files.length);
    }),
  );

  // Subtle Mirror-Dimension geometric crystalline Fresnel sheen shared by woodwork
  const viewDir = normalize(cameraPosition.sub(positionWorld));
  const fresnel = pow(float(1.0).sub(clamp(abs(dot(normalWorld, viewDir)), 0.0, 1.0)), 3.2);
  const mirrorEdgeGlow = color(0x4fc8ff)
    .mul(fresnel)
    .mul(shaderUniforms.uMirrorMix)
    .mul(0.55);

  const makeWood = (albedo, normal, rough, ao, opts = {}) => {
    const m = new THREE.MeshStandardNodeMaterial({
      color: opts.tint ?? 0xffffff,
      map: albedo,
      normalMap: normal,
      normalScale: new THREE.Vector2(opts.nScale ?? 0.9, opts.nScale ?? 0.9),
      roughnessMap: rough,
      roughness: opts.roughness ?? 1.0,
      metalness: 0.0,
      aoMap: ao || null,
      aoMapIntensity: opts.aoIntensity ?? 0.72,
      envMapIntensity: opts.envIntensity ?? 0.85,
      side: opts.doubleSided ? THREE.DoubleSide : THREE.FrontSide,
    });
    m.emissiveNode = mirrorEdgeGlow;
    return m;
  };

  // Real-time planar TSL reflector for the satin-glossy Versailles parquet floor (enabled on real GPUs)
  let floorReflection = null;
  if (enableReflector) {
    try {
      floorReflection = reflector({ resolutionScale: 0.42, bounces: false, generateMipmaps: false });
      floorReflection.target.rotateX(-Math.PI / 2);
      floorReflection.target.position.y = 0.004;
      scene.add(floorReflection.target);
    } catch (err) {
      console.warn('Planar reflector unavailable, continuing with PBR env reflections:', err);
      floorReflection = null;
    }
  }

  // 1. Hero Versailles Parquet Floor (with TSL roughness-modulated planar reflection + window/portal bounce pools!)
  const parquetMat = new THREE.MeshPhysicalNodeMaterial({
    color: 0xc2a284,
    map: T.parquet_albedo,
    normalMap: T.parquet_normal,
    normalScale: new THREE.Vector2(1.05, 1.05),
    roughnessMap: T.parquet_rough,
    roughness: 0.84,
    metalness: 0.02,
    aoMap: T.parquet_ao,
    aoMapIntensity: 0.85,
    clearcoat: 0.24,
    clearcoatRoughness: 0.36,
    envMapIntensity: 0.42,
  });

  const floorFresnel = pow(float(1.0).sub(clamp(dot(vec3(0, 1, 0), viewDir), 0.0, 1.0)), 2.4);
  const roughSample = T.parquet_rough ? texture(T.parquet_rough, uv()).r : float(0.45);
  const smoothness = clamp(float(1.0).sub(roughSample), 0.1, 1.0);
  // Distance-attenuated warm bounce pool beneath the active Sling-Ring Portal
  const toPortal = positionWorld.xz.sub(shaderUniforms.uPortalPos.xz);
  const portalPool = pow(clamp(float(1.0).sub(length(toPortal).div(4.6)), 0.0, 1.0), 2.3)
    .mul(shaderUniforms.uPortalEnergy)
    .mul(smoothness.mul(0.8).add(0.2));
  const portalBounceCol = color(0xff7d1a).mul(portalPool).mul(0.28);

  // Subtle sunlit specular sheen stretching inward from the Hero Circular Seal Window across the wood planks
  const winCenterXZ = vec2(float(-0.4), float(-2.2));
  const winDelta = positionWorld.xz.sub(winCenterXZ).div(vec2(float(3.0), float(5.0)));
  const winPool = pow(clamp(float(1.0).sub(length(winDelta)), 0.0, 1.0), 2.4)
    .mul(smoothness.mul(0.85).add(0.15))
    .mul(floorFresnel.mul(0.65).add(0.35));
  const winBounceCol = shaderUniforms.uWindowTint.mul(winPool).mul(shaderUniforms.uWindowStrength).mul(0.055);

  if (floorReflection) {
    const reflMask = smoothness
      .mul(floorFresnel.mul(0.72).add(0.28))
      .mul(shaderUniforms.uFloorReflectStrength);
    parquetMat.emissiveNode = floorReflection.rgb
      .mul(reflMask)
      .add(portalBounceCol)
      .add(winBounceCol.mul(0.55))
      .add(mirrorEdgeGlow.mul(0.65));
  } else {
    parquetMat.emissiveNode = portalBounceCol.add(winBounceCol).add(mirrorEdgeGlow.mul(0.65));
  }

  // 2. Hero Backlit Leaded Stained Glass (glowing sunlit ivory-gold center + TSL mood shift)
  const stainedGlassMat = new THREE.MeshBasicNodeMaterial({
    side: THREE.DoubleSide,
  });
  const sgUV = uv();
  const sgTex = T.stained_glass ? texture(T.stained_glass, sgUV).rgb : vec3(1.0, 0.9, 0.7);
  const sgDist = length(sgUV.sub(0.5)).mul(2.0);
  const sgCoreHotspot = smoothstep(1.15, 0.0, sgDist).mul(1.15).add(0.55);
  const sgSunCore = smoothstep(0.32, 0.0, sgDist).mul(0.85);
  stainedGlassMat.colorNode = sgTex
    .mul(shaderUniforms.uWindowTint)
    .mul(sgCoreHotspot.add(sgSunCore))
    .mul(shaderUniforms.uWindowStrength);

  // 3. Vitrine Clear Museum Glass (TSL Fresnel so interior relics remain crystal sharp!)
  const glassMat = new THREE.MeshPhysicalNodeMaterial({
    color: 0xeaf4fa,
    roughness: 0.06,
    metalness: 0.08,
    transparent: true,
    depthWrite: false,
    clearcoat: 1.0,
    clearcoatRoughness: 0.05,
    envMapIntensity: 1.45,
    side: THREE.DoubleSide,
  });
  const gFres = pow(float(1.0).sub(clamp(abs(dot(normalWorld, viewDir)), 0.0, 1.0)), 2.8);
  glassMat.opacityNode = mix(float(0.065), float(0.42), gFres);
  glassMat.emissiveNode = color(0xffe6c0).mul(gFres).mul(0.16);

  // 4. Illuminated Open Grimoire Spread (soft warm golden rune shimmer)
  const grimoireMat = new THREE.MeshStandardNodeMaterial({
    map: T.grimoire_page,
    roughness: 0.78,
    metalness: 0.04,
    envMapIntensity: 0.6,
  });
  const gPulse = sin(shaderUniforms.uTime.mul(1.8)).mul(0.05).add(0.10);
  grimoireMat.emissiveNode = (T.grimoire_page ? texture(T.grimoire_page, uv()).rgb : vec3(0.9, 0.7, 0.3))
    .mul(color(0xffc966))
    .mul(gPulse);

  // 5. Glowing Emerald Chrono Gem (flares intensely during Chrono Seal!)
  const emeraldMat = new THREE.MeshPhysicalNodeMaterial({
    color: 0x0ed468,
    roughness: 0.1,
    metalness: 0.1,
    clearcoat: 1.0,
    envMapIntensity: 1.6,
  });
  const emPulse = sin(shaderUniforms.uTime.mul(3.1)).mul(0.35).add(1.85);
  emeraldMat.emissiveNode = color(0x18ff82).mul(emPulse.add(shaderUniforms.uChronoMix.mul(3.2)));

  // 6. Glowing Amber Orrery Sun / Relic Halo
  const amberMat = new THREE.MeshStandardNodeMaterial({
    color: 0xffb347,
    roughness: 0.15,
    metalness: 0.2,
  });
  amberMat.emissiveNode = color(0xff9c2a).mul(sin(shaderUniforms.uTime.mul(2.4)).mul(0.3).add(2.0));

  // 7. Wax Candle (warm antique beeswax with subtle tip glow)
  const waxMat = new THREE.MeshStandardNodeMaterial({
    color: 0xd8c196,
    roughness: 0.56,
    metalness: 0.0,
    envMapIntensity: 0.45,
  });
  waxMat.emissiveNode = color(0xff9030).mul(sin(shaderUniforms.uTime.mul(7.0)).mul(0.025).add(0.065));

  const materials = {
    Mat_Parquet: parquetMat,
    Mat_ParquetBorder: makeWood(T.walnut_albedo, T.walnut_normal, T.walnut_rough, T.walnut_ao, {
      tint: 0x9b7a62, nScale: 0.65, roughness: 0.72, envIntensity: 0.95,
    }),
    Mat_MahoganyPlanks: makeWood(T.planks_albedo, T.planks_normal, T.planks_rough, T.planks_ao, {
      tint: 0xdcc5b0, nScale: 1.05, roughness: 0.95, envIntensity: 0.72, doubleSided: true,
    }),
    Mat_Walnut: makeWood(T.walnut_albedo, T.walnut_normal, T.walnut_rough, T.walnut_ao, {
      tint: 0xe2ccb8, nScale: 0.85, roughness: 0.82, envIntensity: 0.88,
    }),
    Mat_WalnutDark: makeWood(T.walnut_albedo, T.walnut_normal, T.walnut_rough, T.walnut_ao, {
      tint: 0x9e816b, nScale: 0.75, roughness: 0.76, envIntensity: 0.92,
    }),
    Mat_Brass: new THREE.MeshStandardNodeMaterial({
      color: 0xe6c88a,
      map: T.brass_albedo,
      normalMap: T.brass_normal,
      normalScale: new THREE.Vector2(0.55, 0.55),
      roughnessMap: T.brass_rough,
      roughness: 0.78,
      metalness: 0.92,
      aoMap: T.brass_ao,
      aoMapIntensity: 0.55,
      envMapIntensity: 1.45,
    }),
    Mat_BrassBright: new THREE.MeshStandardNodeMaterial({
      color: 0xffdf9e,
      map: T.brass_albedo,
      normalMap: T.brass_normal,
      normalScale: new THREE.Vector2(0.35, 0.35),
      roughnessMap: T.brass_rough,
      roughness: 0.55,
      metalness: 0.96,
      envMapIntensity: 1.75,
    }),
    Mat_IronDark: new THREE.MeshStandardNodeMaterial({
      color: 0x3b3836,
      normalMap: T.brass_normal,
      normalScale: new THREE.Vector2(0.45, 0.45),
      roughness: 0.52,
      metalness: 0.86,
      envMapIntensity: 1.1,
    }),
    Mat_CrimsonVelvet: new THREE.MeshPhysicalNodeMaterial({
      color: 0xd8b2b2,
      map: T.velvet_albedo,
      normalMap: T.velvet_normal,
      normalScale: new THREE.Vector2(0.65, 0.65),
      roughnessMap: T.velvet_rough,
      roughness: 0.95,
      metalness: 0.08,
      sheen: 0.85,
      sheenRoughness: 0.55,
      sheenColor: new THREE.Color(0xc43b3b),
      envMapIntensity: 0.75,
    }),
    Mat_BookSpines: new THREE.MeshStandardNodeMaterial({
      color: 0xf4e8d8,
      map: T.book_albedo,
      normalMap: T.book_normal,
      normalScale: new THREE.Vector2(0.95, 0.95),
      roughness: 0.62,
      metalness: 0.14,
      envMapIntensity: 0.82,
    }),
    Mat_BookPages: new THREE.MeshStandardNodeMaterial({
      color: 0xcab892,
      roughness: 0.9,
      metalness: 0.0,
      envMapIntensity: 0.45,
    }),
    Mat_Parchment: new THREE.MeshStandardNodeMaterial({
      color: 0xd8c398,
      roughness: 0.86,
      metalness: 0.0,
      envMapIntensity: 0.5,
    }),
    Mat_Obsidian: new THREE.MeshPhysicalNodeMaterial({
      color: 0x0f121a,
      roughness: 0.09,
      metalness: 0.22,
      clearcoat: 1.0,
      clearcoatRoughness: 0.06,
      envMapIntensity: 1.65,
    }),
    Mat_Lapis: new THREE.MeshPhysicalNodeMaterial({
      color: 0x162f64,
      normalMap: T.brass_normal,
      normalScale: new THREE.Vector2(0.18, 0.18),
      roughness: 0.28,
      metalness: 0.18,
      clearcoat: 0.45,
      envMapIntensity: 1.25,
    }),
    Mat_StainedGlass: stainedGlassMat,
    Mat_Glass: glassMat,
    Mat_GrimoirePage: grimoireMat,
    Mat_Emerald: emeraldMat,
    Mat_AmberOrb: amberMat,
    Mat_Wax: waxMat,

    // --- Sanctum Ornate Crimson-Gold Medallion Rug ---
    Mat_SanctumRug: new THREE.MeshStandardNodeMaterial({
      color: 0xb8967c,
      map: T.sanctum_rug,
      normalMap: T.sanctum_rug_normal,
      normalScale: new THREE.Vector2(0.5, 0.5),
      transparent: true,
      alphaTest: 0.25,
      roughness: 0.92,
      metalness: 0.04,
      envMapIntensity: 0.35,
    }),

    // --- Kyrat (Far Cry 4-inspired) ---
    Mat_AlpineDirt: makeWood(T.dirt_albedo, T.dirt_normal, T.dirt_rough, null, {
      tint: 0xdccbb4, nScale: 1.05, roughness: 0.96, envIntensity: 0.42,
    }),
    Mat_MossRock: makeWood(T.rock_albedo, T.rock_normal, T.rock_rough, null, {
      tint: 0xc2c8c4, nScale: 1.15, roughness: 0.92, envIntensity: 0.48,
    }),
    Mat_CarvedStone: makeWood(T.stone_albedo, T.stone_normal, T.stone_rough, null, {
      tint: 0xe6dcc8, nScale: 1.1, roughness: 0.88, envIntensity: 0.5,
    }),
    Mat_Snow: new THREE.MeshStandardNodeMaterial({
      color: 0xeef4fb,
      normalMap: T.concrete_normal,
      normalScale: new THREE.Vector2(0.25, 0.25),
      roughness: 0.54,
      metalness: 0.02,
      envMapIntensity: 0.95,
    }),
    Mat_Timber: makeWood(T.planks_albedo, T.planks_normal, T.planks_rough, null, {
      tint: 0xd8c0a2, nScale: 0.95, roughness: 0.88, envIntensity: 0.45,
    }),
    Mat_Burlap: new THREE.MeshStandardNodeMaterial({
      color: 0xa6906c,
      normalMap: T.velvet_normal,
      normalScale: new THREE.Vector2(0.55, 0.55),
      roughness: 0.95,
      metalness: 0.0,
    }),
    Mat_RustTin: new THREE.MeshStandardNodeMaterial({
      color: 0x9b664b,
      map: T.rust_albedo,
      normalMap: T.rust_normal,
      normalScale: new THREE.Vector2(0.95, 0.95),
      roughnessMap: T.rust_rough,
      roughness: 0.82,
      metalness: 0.62,
      envMapIntensity: 0.95,
    }),
    Mat_RedBarrel: new THREE.MeshStandardNodeMaterial({
      color: 0xc92c22,
      map: T.rust_albedo,
      normalMap: T.rust_normal,
      normalScale: new THREE.Vector2(0.75, 0.75),
      roughnessMap: T.rust_rough,
      roughness: 0.72,
      metalness: 0.48,
      envMapIntensity: 1.1,
    }),
    Mat_PineBough: (() => {
      const m = new THREE.MeshStandardNodeMaterial({
        color: 0x9fc49a,
        map: T.pine_bough,
        alphaTest: 0.28,
        roughness: 0.76,
        metalness: 0.0,
        side: THREE.DoubleSide,
        envMapIntensity: 0.55,
      });
      // Gentle TSL Himalayan mountain wind sway driven by uSimTime (freezes in Chrono Seal!)
      const swayAmt = clamp(positionWorld.y.div(8.5), 0.0, 1.2).mul(0.095);
      const wave = sin(shaderUniforms.uSimTime.mul(1.9).add(positionWorld.x.mul(0.7)).add(positionWorld.z.mul(0.5)));
      m.positionNode = positionLocal.add(vec3(wave.mul(swayAmt), float(0.0), cos(wave).mul(swayAmt.mul(0.45))));
      return m;
    })(),

    // --- CoD Dockyard & NYC Rooftop ---
    Mat_ContainerPaint: new THREE.MeshStandardNodeMaterial({
      color: 0x9a9c9e,
      map: T.rust_albedo,
      normalMap: T.rust_normal,
      normalScale: new THREE.Vector2(0.85, 0.85),
      roughnessMap: T.rust_rough,
      roughness: 0.78,
      metalness: 0.52,
      envMapIntensity: 1.15,
    }),
    Mat_SteelDark: new THREE.MeshStandardNodeMaterial({
      color: 0x3b4147,
      map: T.rust_albedo,
      normalMap: T.rust_normal,
      normalScale: new THREE.Vector2(0.6, 0.6),
      roughness: 0.48,
      metalness: 0.84,
      envMapIntensity: 1.25,
    }),
    Mat_Concrete: makeWood(T.concrete_albedo, T.concrete_normal, T.concrete_rough, null, {
      tint: 0xc2c6c8, nScale: 0.85, roughness: 0.9, envIntensity: 0.52,
    }),
    Mat_RedBrick: makeWood(T.brick_albedo, T.brick_normal, T.brick_rough, null, {
      tint: 0xdcc4b8, nScale: 1.15, roughness: 0.92, envIntensity: 0.45,
    }),
    Mat_LampCool: (() => {
      const m = new THREE.MeshBasicNodeMaterial({ color: 0xe6f4ff });
      m.colorNode = color(0xdaf0ff).mul(5.2);
      return m;
    })(),
    Mat_BeaconRed: (() => {
      const m = new THREE.MeshBasicNodeMaterial({ color: 0xff2218 });
      m.colorNode = color(0xff2418).mul(sin(shaderUniforms.uSimTime.mul(3.4)).mul(0.45).add(0.55)).mul(4.8);
      return m;
    })(),
    Mat_SkylightGlow: (() => {
      const m = new THREE.MeshBasicNodeMaterial({ color: 0xe6953e });
      const grad = mix(color(0x5e3010), color(0xf0a94d), smoothstep(0.0, 1.0, uv().y));
      m.colorNode = grad.mul(sin(shaderUniforms.uTime.mul(0.9)).mul(0.05).add(0.68));
      return m;
    })(),
    Mat_MountainBlend: (() => {
      // Silky TSL height + slope + fractal noise rock-to-snow blend (eliminates blocky per-quad snow seams!)
      const m = new THREE.MeshStandardNodeMaterial({
        roughness: 0.86,
        metalness: 0.0,
        envMapIntensity: 0.55,
      });
      const rTex = T.rock_albedo ? texture(T.rock_albedo, positionWorld.xz.mul(0.06)).rgb : vec3(0.28, 0.31, 0.34);
      const rockCol = rTex.mul(color(0x7c8a98));
      const snowCol = color(0xeaf1f8);
      const n1 = mx_noise_float(vec3(positionWorld.x.mul(0.045), positionWorld.y.mul(0.045), positionWorld.z.mul(0.045)));
      const n2 = mx_noise_float(vec3(positionWorld.x.mul(0.14), positionWorld.y.mul(0.14), positionWorld.z.mul(0.14))).mul(0.4);
      const snowLine = float(13.5).add(n1.add(n2).mul(9.5));
      const hMask = smoothstep(snowLine.sub(4.5), snowLine.add(5.5), positionWorld.y);
      const slopeMask = smoothstep(0.22, 0.62, clamp(normalWorld.y, 0.0, 1.0));
      const snowMix = clamp(hMask.mul(slopeMask.mul(0.75).add(0.35)), 0.0, 1.0);
      m.colorNode = mix(rockCol, snowCol, snowMix);
      m.roughnessNode = mix(float(0.92), float(0.56), snowMix);
      return m;
    })(),
    Mat_NYCFacade: (() => {
      const m = new THREE.MeshStandardNodeMaterial({
        color: 0xc8c0b8,
        map: T.nyc_facade_albedo,
        normalMap: T.nyc_facade_normal,
        normalScale: new THREE.Vector2(0.7, 0.7),
        roughness: 0.52,
        metalness: 0.22,
        envMapIntensity: 0.9,
      });
      if (T.nyc_facade_emissive) {
        m.emissiveNode = texture(T.nyc_facade_emissive, uv()).rgb.mul(color(0xffcc78)).mul(2.0);
      }
      return m;
    })(),

    // --- Shared TSL Wet Asphalt / Tar Roof with Isolated Organic Mirror Puddles & Delicate Jittered Ripples! ---
    Mat_WetAsphalt: (() => {
      const m = new THREE.MeshPhysicalNodeMaterial({
        color: 0x353940,
        map: T.asphalt_albedo,
        normalMap: T.asphalt_normal,
        normalScale: new THREE.Vector2(1.05, 1.05),
        roughnessMap: T.asphalt_rough,
        roughness: 1.0,
        metalness: 0.04,
        clearcoat: 0.35,
        clearcoatRoughness: 0.18,
        envMapIntensity: 0.85,
        side: THREE.DoubleSide,
      });
      // Multi-octave organic puddle mask (~32% isolated irregular mirror pools, ~68% rough damp cracked asphalt)
      const pn1 = mx_noise_float(vec3(positionWorld.x.mul(0.18), float(1.2), positionWorld.z.mul(0.18))).mul(0.5).add(0.5);
      const pn2 = mx_noise_float(vec3(positionWorld.x.mul(0.52), float(3.7), positionWorld.z.mul(0.52))).mul(0.5).add(0.5);
      const puddle = smoothstep(0.56, 0.70, pn1.mul(0.68).add(pn2.mul(0.32)));
      const baseR = T.asphalt_rough ? texture(T.asphalt_rough, uv()).r : float(0.82);
      m.roughnessNode = mix(clamp(baseR.mul(0.95), 0.58, 0.96), float(0.06), puddle);

      // Subtle randomized jittered concentric raindrop ripples inside puddles (no visible grid!)
      const cell = positionWorld.xz.mul(2.6);
      const cid = floor(cell);
      const cf = fract(cell);
      const h1 = fract(sin(dot(cid, vec2(127.1, 311.7))).mul(43758.5453));
      const h2 = fract(sin(dot(cid, vec2(269.5, 183.3))).mul(43758.5453));
      const jitterCenter = vec2(h1.mul(0.55).add(0.22), h2.mul(0.55).add(0.22));
      const rLife = fract(shaderUniforms.uSimTime.mul(1.85).add(h1.mul(3.7)));
      const rDist = length(cf.sub(jitterCenter));
      const ringWave = smoothstep(0.022, 0.0, abs(rDist.sub(rLife.mul(0.28))))
        .mul(pow(float(1.0).sub(rLife), 1.6))
        .mul(puddle)
        .mul(shaderUniforms.uRainMix);

      const pFres = pow(float(1.0).sub(clamp(dot(vec3(0, 1, 0), viewDir), 0.0, 1.0)), 2.4);
      const skySheen = shaderUniforms.uPuddleTint.mul(puddle).mul(pFres.mul(0.75).add(0.25)).mul(0.28);
      const pPool = pow(clamp(float(1.0).sub(length(positionWorld.xz.sub(shaderUniforms.uPortalPos.xz)).div(6.2)), 0.0, 1.0), 2.2)
        .mul(puddle.mul(0.85).add(0.12))
        .mul(shaderUniforms.uPortalEnergy);
      const pCol = color(0xff8420).mul(pPool).mul(0.62);
      const rippleGlow = color(0xc2ddf2).mul(ringWave).mul(0.14);

      if (floorReflection) {
        m.emissiveNode = floorReflection.rgb
          .mul(puddle)
          .mul(pFres.mul(0.65).add(0.35))
          .mul(0.45)
          .add(skySheen.mul(0.35))
          .add(pCol)
          .add(rippleGlow)
          .add(mirrorEdgeGlow.mul(0.45));
      } else {
        m.emissiveNode = skySheen.add(pCol).add(rippleGlow).add(mirrorEdgeGlow.mul(0.45));
      }
      return m;
    })(),
  };

  // Pre-tinted weathered shipping container materials sharing the exact same flaking-rust PBR maps!
  materials.containerTints = [0x7c2a20, 0x243e57, 0x3b4a32, 0x5d6266, 0x734922].map((hex) => {
    const cm = materials.Mat_ContainerPaint.clone();
    cm.color = new THREE.Color(hex);
    cm.metalness = 0.36;
    cm.roughness = 0.82;
    return cm;
  });

  return { materials, textures: T, hasReflector: !!floorReflection };
}

/**
 * Replaces exported placeholder materials on a loaded GLTF scene with our shared
 * WebGPU NodeMaterials, copies `uv` -> `uv1` for aoMap support, and configures shadows.
 */
export function bindMaterials(root, materialMap, { castShadow = true, receiveShadow = true } = {}) {
  const resolveMat = (mat) => {
    if (!mat || !mat.name) return mat;
    const baseName = mat.name.replace(/\.\d+$/, '');
    return materialMap[baseName] || mat;
  };

  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const geo = obj.geometry;
    if (geo && geo.attributes.uv && !geo.attributes.uv1) {
      geo.setAttribute('uv1', geo.attributes.uv);
    }
    if (Array.isArray(obj.material)) {
      obj.material = obj.material.map(resolveMat);
    } else {
      obj.material = resolveMat(obj.material);
    }
    const matName = Array.isArray(obj.material) ? '' : (obj.material?.name || '');
    const isGlass = obj.name.includes('Glass') || matName === 'Mat_Glass' || obj.material === materialMap.Mat_Glass || obj.material === materialMap.Mat_StainedGlass;
    const isTinyDetail = /Bookshelf_(Spines|Pages|Scrolls)|BookStack_Pages/i.test(obj.name);
    obj.castShadow = castShadow && !isGlass && !isTinyDetail;
    obj.receiveShadow = receiveShadow && !isGlass;
    if (obj.material === materialMap.Mat_Glass) {
      obj.renderOrder = 3;
    }
  });
}
