# Sanctum Arcanum

A real-time 3D portal-hopping experience built with **Blender** (39 scripted `.glb` assets), paired PBR textures (`albedo`, `normal`, `roughness`, `AO`), procedural Web Audio soundscapes, and **Three.js 0.188 WebGPU** (`WebGPURenderer` + `three/tsl`) with automatic WebGL2 fallback.

## Four Linked Realms

1. **Sanctum Arcanum** — 10-bay wooden dome rotunda, inlaid Versailles parquet floor, beveled circular seal window casting lattice shadows, crimson-gold medallion rug, rotating brass gyroscope chandelier, standing tripod braziers, bookshelves packed with 3D leather-bound books, spinning armillary sphere, relic vitrines, grimoire lecterns, floating candles, god rays, and dust motes.
2. **Kyrat Sky-Shrine** — Himalayan cliffside overlook and snow-capped mountain range (smooth TSL height/slope/noise rock-to-snow blend), carved stone stupa with brass butter lamps, 2-story timber watchtower, multi-tier 3D pine trees, 7-blade tapered 3D grass tufts, wind-fluttering prayer flags, valley mist clouds, and drifting snow.
3. **Harbor Dockyard** — Rainy dusk shipping-container yard with stacked 3D corrugated ISO containers, towering gantry cranes, floodlight masts with volumetric cones, TSL wet asphalt puddles with randomized raindrop ripples, and GPU-animated slanting rain.
4. **Midtown Rooftop** — Wet tar-and-gravel sunset rooftop with red-brick parapet, cedar-wood water tower on steel lattice legs, HVAC units, glowing skylight, stairwell bulkhead, rising steam plumes, and a surrounding Art-Deco skyline with emissive lit windows.

## Controls

- `WASD` / Arrow keys — Move (`Shift` to sprint)
- Click & drag (or double-click for pointer lock) — Look around
- `LMB` (tap) — Fire Eldritch Bolt
- `RMB` (hold) — Raise dual-wrist Mandala Shields (deflect hostile orbs)
- `R` or `1`–`4` — Dial the Sling-Ring Portal to any realm
- `E` / `Q` — Conjure the portal in front of you
- Walk into portal or press `F` — Step through to the destination realm
- `M` — Toggle Mirror Dimension (reveals veiled rifts & spawns floating prisms)
- `T` — Trigger Chrono Seal (slows time to 5%, freezing rain, snow, sparks, and orbs)
- `C` — Toggle First-Person / Orbit camera · `V` — Mute/unmute · `H` — Hide HUD · `Esc` — Menu

## Run Locally

```bash
npm install
npm run dev
```

For a production build and preview:

```bash
npm run build
npm run preview
```

> On a hardware GPU in a WebGPU-capable browser, the app automatically runs in **WebGPU · Ultra** (real-time planar floor/puddle reflections, HDR `RenderPipeline` bloom, 2048×2048 baked shadows, and higher particle counts). Software renderers automatically fall back to **WebGL2 · Balanced**. You can also override with `?quality=ultra` or `?quality=balanced`.

## Regenerating 3D Assets (Optional)

All Blender `bpy` scripts and PBR map generators live under `blender/scripts/` (tested with Blender 4.0.2 and Python 3 + Pillow/NumPy).
