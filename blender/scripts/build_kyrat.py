"""
Builds Far Cry 4–inspired Himalayan Kyrat Sky-Shrine GLBs:
  - kyrat_terrain.glb    (walkable sculpted cliffside overlook + jagged snow-capped 360 mountain ring)
  - kyrat_stupa.glb      (hero carved tiered stone stupa on stepped plinth w/ 13-ring brass spire & oil lamps)
  - kyrat_watchtower.glb (rugged 2-story timber & rusted corrugated-tin outpost tower + ladder + sandbags + crates + red barrel)
  - kyrat_pine.glb       (multi-tier 3D Himalayan deodar pine w/ real branching trunk + 68 curved bough cards mapped to pine_bough.png!)
  - kyrat_rock.glb       (sculpted faceted mossy cliff boulder)
  - kyrat_pole.glb       (weathered tall timber prayer-flag pole with cloth collar & brass finial)
  - kyrat_fence.glb      (cliffside rustic rope-and-post railing section)
"""
import math
import random
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def kyrat_mats():
    m = C.get_materials()
    m["dirt"] = C.make_pbr_mat("Mat_AlpineDirt", (0.42, 0.36, 0.28, 1), 0.0, 0.90,
                               "alpine_dirt_albedo.jpg", "alpine_dirt_normal.png", "alpine_dirt_roughness.jpg")
    m["rock"] = C.make_pbr_mat("Mat_MossRock", (0.36, 0.38, 0.36, 1), 0.0, 0.86,
                               "moss_rock_albedo.jpg", "moss_rock_normal.png", "moss_rock_roughness.jpg")
    m["stone"] = C.make_pbr_mat("Mat_CarvedStone", (0.58, 0.54, 0.46, 1), 0.0, 0.84,
                                "carved_stone_albedo.jpg", "carved_stone_normal.png", "carved_stone_roughness.jpg")
    m["snow"] = C.make_pbr_mat("Mat_Snow", (0.90, 0.93, 0.97, 1), 0.0, 0.58)
    m["tin_rust"] = C.make_pbr_mat("Mat_RustTin", (0.46, 0.30, 0.22, 1), 0.65, 0.58,
                                   "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    m["red_barrel"] = C.make_pbr_mat("Mat_RedBarrel", (0.68, 0.14, 0.10, 1), 0.45, 0.46,
                                     "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    m["burlap"] = C.make_pbr_mat("Mat_Burlap", (0.58, 0.50, 0.36, 1), 0.0, 0.94)
    m["timber"] = C.make_pbr_mat("Mat_Timber", (0.30, 0.22, 0.15, 1), 0.0, 0.78,
                                 "mahogany_planks_albedo.jpg", "mahogany_planks_normal.png", "mahogany_planks_roughness.jpg")
    m["pine_bough"] = C.make_pbr_mat("Mat_PineBough", (0.20, 0.34, 0.20, 1), 0.0, 0.74, "pine_bough.png")
    return m


def _fbm(x, y, seed=13):
    v = 0.0
    amp = 0.5
    freq = 1.0
    for i in range(4):
        v += amp * (math.sin(x * freq + seed * 1.7 + i * 2.1) * math.cos(y * freq * 0.92 - seed * 0.9 + i * 1.3))
        amp *= 0.5
        freq *= 2.07
    return v


def build_terrain():
    C.reset_scene()
    mats = kyrat_mats()

    # 1. Walkable flat-topped rocky cliff plateau (R ~ 12.5m walkable, dropping steeply beyond into valley!)
    # North (+Y in Blender -> -Z in Three.js) opens directly over the dramatic cliff vista!
    bm = bmesh.new()
    nx, ny = 48, 48
    size = 38.0
    grid = []
    for iy in range(ny + 1):
        row = []
        y = (iy / ny - 0.5) * size
        for ix in range(nx + 1):
            x = (ix / nx - 0.5) * size
            # Cliff edge sits around y = +7.5 (with organic rocky indentation)
            cliff_y = 7.6 + _fbm(x * 0.18, 1.2, 5) * 2.1
            side_dist = math.hypot(x * 0.82, (y + 1.5) * 0.92) + _fbm(x * 0.16, y * 0.16, 9) * 1.8
            if y < cliff_y and side_dist < 13.8:
                # Gently undulating dirt shrine terrace (flat Z~0 around central stupa/tower/spawn)
                flat_t = max(0.0, min(1.0, (math.hypot(x, y + 0.5) - 6.8) / 5.5))
                z = _fbm(x * 0.25, y * 0.25, 3) * 0.18 * flat_t
                # Slight rising hillside behind & right-back of watchtower
                if y < -6.5:
                    z += (-6.5 - y) * 0.28 + _fbm(x * 0.2, y * 0.2, 7) * 0.6
                if x > 8.2:
                    z += (x - 8.2) * 0.22
            else:
                # Dramatic sheer Himalayan cliff drop-off!
                over = max(y - cliff_y, side_dist - 13.8, 0.0)
                z = -min(26.0, over * 2.4 + over * over * 0.18) + _fbm(x * 0.32, y * 0.32, 17) * 1.9
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    uv = bm.loops.layers.uv.verify()
    for iy in range(ny):
        for ix in range(nx):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.normal_update()
            # Steep slopes or below -0.65m get rugged mossy cliff rock (use abs since recalc runs on export)
            cz = f.calc_center_median().z
            f.material_index = 1 if (abs(f.normal.z) < 0.74 or cz < -0.65) else 0
            for lp in f.loops:
                co = lp.vert.co
                lp[uv].uv = (co.x * 0.28, co.y * 0.28) if f.material_index == 0 else (co.x * 0.22, co.z * 0.22 + co.y * 0.12)

    C.new_mesh_obj("Kyrat_Plateau", bm, [mats["dirt"], mats["rock"]], smooth=True, auto_smooth_deg=48)

    # 2. Towering 360° jagged snow-capped Himalayan mountain range encircling the misty gorge!
    bm_m = bmesh.new()
    rings = [
        (46.0, 74.0, 14.0, 34.0, 56, 21),   # mid misty forested/rocky ridge
        (82.0, 142.0, 28.0, 76.0, 72, 43),  # soaring jagged snow-capped peaks!
    ]
    for r_in, r_out, h_min, h_max, segs, seed in rings:
        r_steps = 8
        mgrid = []
        for ir in range(r_steps + 1):
            tr = ir / r_steps
            rad = r_in + (r_out - r_in) * tr
            # Peak profile rises sharply near tr=0.62 then slopes slightly down at outer rim
            env = math.sin(tr * math.pi) ** 0.72
            row = []
            for iseg in range(segs):
                a = 2.0 * math.pi * iseg / segs
                ridge = abs(math.sin(a * 3.5 + seed)) * 0.55 + abs(math.cos(a * 7.0 - seed * 0.4)) * 0.35 + abs(math.sin(a * 13.0 + tr * 4.0)) * 0.22
                # Frame an iconic towering twin Himalayan peak directly across the north valley (+Y, a ~ pi/2)!
                north_boost = math.exp(-((a - math.pi * 0.44) ** 2) / 0.14) * 1.15 + math.exp(-((a - math.pi * 0.62) ** 2) / 0.10) * 0.92
                valley_gap = 1.0 - math.exp(-((a - math.pi * 0.52) ** 2) / 0.045) * 0.52
                h = -22.0 + (h_min + (h_max - h_min) * (ridge * 0.62 + north_boost) * valley_gap) * env
                row.append(bm_m.verts.new((math.cos(a) * rad, math.sin(a) * rad, h)))
            mgrid.append(row)
        uvm = bm_m.loops.layers.uv.verify()
        for ir in range(r_steps):
            for iseg in range(segs):
                inext = (iseg + 1) % segs
                f = bm_m.faces.new((mgrid[ir][iseg], mgrid[ir][inext], mgrid[ir + 1][inext], mgrid[ir + 1][iseg]))
                f.normal_update()
                cz = f.calc_center_median().z
                # Snow caps high ridges and sunlit upper slopes (use abs before normal recalc)
                n_jit = _fbm(f.calc_center_median().x * 0.055, f.calc_center_median().y * 0.055, 3) * 8.5
                f.material_index = 1 if (cz > 12.0 + n_jit and abs(f.normal.z) > 0.28) else 0
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uvm].uv = (co.x * 0.05, co.y * 0.05 + co.z * 0.05)

    C.new_mesh_obj("Kyrat_Mountains", bm_m, [mats["rock"], mats["snow"]], smooth=False)
    C.strip_preview_textures_and_export("kyrat_terrain.glb")


def build_stupa(render=False):
    C.reset_scene()
    mats = kyrat_mats()
    bm = bmesh.new()
    # 0 = carved_stone, 1 = moss_rock, 2 = brass, 3 = brass_bright, 4 = amber_orb

    # Broad stepped mossy stone platform plinth with 3 front stone stairs facing -Y
    C.add_box(bm, (0, 0, 0.22), (3.85, 3.85, 0.44), mat_idx=1, bevel_w=0.04)
    C.add_box(bm, (0, 0, 0.56), (3.15, 3.15, 0.26), mat_idx=0, bevel_w=0.03)
    for i in range(3):
        C.add_box(bm, (0, -2.02 - i * 0.28, 0.42 - i * 0.14), (1.35, 0.32, 0.16), mat_idx=1, bevel_w=0.02)

    # Molded square pedestal base (bum-pa)
    C.add_box(bm, (0, 0, 1.02), (2.25, 2.25, 0.68), mat_idx=0, bevel_w=0.025)
    C.add_box(bm, (0, 0, 1.42), (2.48, 2.48, 0.14), mat_idx=0, bevel_w=0.025)
    # 4 tiered recessed meditation steps
    for k, (w, h, z) in enumerate([(2.05, 0.22, 1.60), (1.78, 0.20, 1.81), (1.52, 0.18, 2.00), (1.28, 0.16, 2.17)]):
        C.add_box(bm, (0, 0, z), (w, w, h), mat_idx=0, bevel_w=0.02)

    # Bell-shaped sculpted stupa dome (anda) via smooth lathe
    dome_prof = [
        (0.68, 2.24), (0.78, 2.42), (0.86, 2.72), (0.84, 3.04),
        (0.72, 3.30), (0.50, 3.48), (0.34, 3.55),
    ]
    C.add_lathe(bm, dome_prof, segs=28, mat_idx=0)
    # Recessed arched shrine niche on front (-Y) of dome with glowing brass offering interior
    C.add_box(bm, (0, -0.78, 2.84), (0.56, 0.22, 0.62), mat_idx=0, bevel_w=0.03)
    C.add_cyl(bm, (0, -0.84, 2.84), 0.16, 0.12, 0.12, segs=16, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=2)

    # Square harmika box crowned with brass collar
    C.add_box(bm, (0, 0, 3.74), (0.68, 0.68, 0.36), mat_idx=0, bevel_w=0.02)
    C.add_box(bm, (0, 0, 3.96), (0.78, 0.78, 0.08), mat_idx=2, bevel_w=0.015)

    # 13-ring tapered golden brass sacred spire (chhatravali) + lotus crescent finial!
    for i in range(11):
        t = i / 10.0
        r = 0.28 * (1.0 - t) + 0.08 * t
        z = 4.08 + i * 0.115
        C.add_cyl(bm, (0, 0, z), r, r * 0.88, 0.075, segs=20, mat_idx=2 if i % 2 else 3)
    C.add_cyl(bm, (0, 0, 5.42), 0.22, 0.06, 0.14, segs=18, mat_idx=3)
    C.add_cyl(bm, (0, 0, 5.62), 0.06, 0.008, 0.28, segs=14, mat_idx=3)

    # 4 glowing brass butter-lamp chalices on the front stone platform ledge!
    for lx, ly in ((-1.05, -1.28), (-0.42, -1.42), (0.48, -1.42), (1.08, -1.26)):
        C.add_lathe(bm, [(0.11, 0.69), (0.04, 0.74), (0.035, 0.92), (0.14, 1.04), (0.12, 1.06), (0.04, 1.00)],
                    segs=18, center=(lx, ly, 0), mat_idx=3)
        C.add_cyl(bm, (lx, ly, 1.08), 0.045, 0.008, 0.11, segs=10, mat_idx=4)

    C.box_uv_bm(bm, scale=0.65)
    C.new_mesh_obj("Kyrat_Stupa", bm, [mats["stone"], mats["rock"], mats["brass"], mats["brass_bright"], mats["amber_orb"]],
                   smooth=True, auto_smooth_deg=36)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_kyrat_stupa.jpg", cam_pos=(3.6, -5.8, 3.2), cam_target=(0.0, 0.0, 2.4),
                         res=(600, 600), samples=28, lens=32.0, add_studio_lights=True)
    C.strip_preview_textures_and_export("kyrat_stupa.glb")


def build_watchtower(render=False):
    C.reset_scene()
    mats = kyrat_mats()
    bm = bmesh.new()
    # 0 = timber, 1 = walnut_dark, 2 = tin_rust, 3 = burlap (sandbags), 4 = red_barrel, 5 = iron

    S = 1.42  # half-width of 2.84m square tower
    PLAT_Z = 2.85
    ROOF_Z = 5.15

    # 4 heavy corner timber posts
    for sx in (-1, 1):
        for sy in (-1, 1):
            C.add_box(bm, (sx * S, sy * S, ROOF_Z * 0.5), (0.20, 0.20, ROOF_Z), mat_idx=0, bevel_w=0.014)

    # Diagonal X-bracing beams on all 4 lower sides + horizontal tie beams
    def add_strut(p0, p1, thick=0.11, mi=1):
        v0, v1 = Vector(p0), Vector(p1)
        mid = (v0 + v1) * 0.5
        d = v1 - v0
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        C.add_box(bm, mid, (thick, thick, d.length), rot=q.to_euler(), mat_idx=mi, bevel_w=0.008)

    for side in range(4):
        rot = Euler((0, 0, side * math.pi * 0.5)).to_matrix()
        a = rot @ Vector((-S, -S, 0.25))
        b = rot @ Vector((S, -S, 0.25))
        c = rot @ Vector((S, -S, PLAT_Z - 0.1))
        d = rot @ Vector((-S, -S, PLAT_Z - 0.1))
        add_strut(a, c)
        add_strut(b, d)
        add_strut(d, c, thick=0.15, mi=0)
        # Upper roof eaves beam
        e0 = rot @ Vector((-S - 0.12, -S - 0.12, ROOF_Z))
        e1 = rot @ Vector((S + 0.12, -S - 0.12, ROOF_Z))
        add_strut(e0, e1, thick=0.14, mi=0)

    # Planked upper platform deck
    for i in range(11):
        py = -S - 0.08 + i * ((S * 2 + 0.16) / 10.0)
        C.add_box(bm, (0, py, PLAT_Z), (S * 2 + 0.24, 0.25, 0.06), mat_idx=0, bevel_w=0.006)

    # Corrugated rusted tin parapet armor walls (Z = PLAT_Z .. PLAT_Z + 1.12, leave ladder gap on front -Y!)
    def add_corrugated_sheet(center, width, height, rot_z=0.0, rot_x=0.0, mi=2):
        rot = Euler((rot_x, 0, rot_z), "XYZ").to_matrix()
        n_ribs = max(4, int(width / 0.14))
        rw = width / n_ribs
        for i in range(n_ribs):
            rx = -width * 0.5 + (i + 0.5) * rw
            ry = 0.022 if i % 2 == 0 else -0.022
            p = Vector(center) + rot @ Vector((rx, ry, 0))
            C.add_box(bm, p, (rw * 0.92, 0.024, height), rot=Euler((rot_x, 0, rot_z)), mat_idx=mi)

    add_corrugated_sheet((0, S + 0.06, PLAT_Z + 0.58), S * 2.0, 1.12, 0, 0)
    add_corrugated_sheet((-S - 0.06, 0, PLAT_Z + 0.58), S * 2.0, 1.12, math.pi * 0.5, 0)
    add_corrugated_sheet((S + 0.06, 0, PLAT_Z + 0.58), S * 2.0, 1.12, math.pi * 0.5, 0)
    add_corrugated_sheet((-0.82, -S - 0.06, PLAT_Z + 0.58), 1.18, 1.12, 0, 0)
    add_corrugated_sheet((0.92, -S - 0.06, PLAT_Z + 0.58), 0.95, 1.12, 0, 0)
    # Lower corner rusted tin barricade panels
    add_corrugated_sheet((-0.85, -S - 0.06, 0.95), 1.05, 1.85, 0, 0)
    add_corrugated_sheet((S + 0.06, -0.55, 0.95), 1.45, 1.85, math.pi * 0.5, 0)

    # Pitched rusted corrugated gable roof
    for sx in (-1, 1):
        p = Vector((sx * 0.92, 0, ROOF_Z + 0.44))
        add_corrugated_sheet(p, 2.25, S * 2 + 0.95, math.pi * 0.5, 0, mi=2)
    # Actually replace those 2 flat sheets with clean sloped gable rafters & plates!
    for f in list(bm.faces):
        if f.calc_center_median().z > ROOF_Z + 0.2:
            bm.faces.remove(f)
    slope = math.radians(24)
    for sx in (-1, 1):
        rx = sx * 0.96
        rz = ROOF_Z + 0.42
        r_e = Euler((0, sx * slope, 0))
        C.add_box(bm, (rx, 0, rz), (2.22, S * 2 + 0.92, 0.06), rot=r_e, mat_idx=2, bevel_w=0.008)
        for ry in (-S, 0, S):
            C.add_box(bm, (rx, ry, rz - 0.09), (2.15, 0.11, 0.11), rot=r_e, mat_idx=1)
    C.add_box(bm, (0, 0, ROOF_Z + 0.88), (0.24, S * 2 + 0.96, 0.08), mat_idx=2, bevel_w=0.01)

    # Angled wooden access ladder on front -Y
    l_bot_y, l_top_y = -S - 1.15, -S - 0.08
    for lx in (-0.24, 0.36):
        add_strut((lx, l_bot_y, 0.0), (lx, l_top_y, PLAT_Z + 0.35), thick=0.075, mi=0)
    for k in range(10):
        t = (k + 0.5) / 10.0
        add_strut((-0.24, l_bot_y + (l_top_y - l_bot_y) * t, t * (PLAT_Z + 0.2)),
                  (0.36, l_bot_y + (l_top_y - l_bot_y) * t, t * (PLAT_Z + 0.2)), thick=0.045, mi=1)

    # Stacked burlap sandbags along lower front base
    for row in range(3):
        for col in range(5):
            bx = -1.75 + col * 0.36 + (row % 2) * 0.14
            if abs(bx - 0.06) < 0.45:
                continue
            ret = bmesh.ops.create_icosphere(
                bm, subdivisions=1, radius=0.18,
                matrix=Matrix.Translation((bx, -S - 0.38, 0.09 + row * 0.14))
                @ Matrix.Rotation(math.sin(col * 2 + row) * 0.12, 4, "Z")
                @ Matrix.Diagonal((1.15, 0.72, 0.48, 1.0)),
            )
            vs = set(ret["verts"])
            for f in bm.faces:
                if all(v in vs for v in f.verts):
                    f.material_index = 3

    # Wooden supply crates & iconic Far Cry red ribbed explosive barrel!
    for cx, cy, cz, cs in ((-1.72, -1.05, 0.34, 0.68), (1.78, -1.12, 0.38, 0.76), (1.72, -1.12, 1.04, 0.56)):
        C.add_box(bm, (cx, cy, cz), (cs, cs, cs), mat_idx=0, bevel_w=0.015)
        C.add_box(bm, (cx, cy, cz), (cs + 0.03, cs * 0.2, cs + 0.03), mat_idx=1)
        C.add_box(bm, (cx, cy, cz), (cs + 0.03, cs + 0.03, cs * 0.18), mat_idx=1)

    for bx, by in ((1.82, -1.98), (1.18, -2.05)):
        C.add_cyl(bm, (bx, by, 0.46), 0.29, 0.29, 0.92, segs=20, mat_idx=4)
        for rz in (0.28, 0.64, 0.04, 0.88):
            C.add_torus(bm, (bx, by, rz), 0.295, 0.018, 20, 8, mat_idx=4)

    C.box_uv_bm(bm, scale=0.65)
    C.new_mesh_obj("Kyrat_Watchtower", bm,
                   [mats["timber"], mats["walnut_dark"], mats["tin_rust"], mats["burlap"], mats["red_barrel"], mats["iron"]],
                   smooth=True, auto_smooth_deg=34)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_kyrat_tower.jpg", cam_pos=(-4.8, -7.6, 3.4), cam_target=(0.0, 0.0, 2.7),
                         res=(600, 600), samples=28, lens=32.0, add_studio_lights=True)
    C.strip_preview_textures_and_export("kyrat_watchtower.glb")


def build_pine(render=False):
    """
    TRUE multi-tier 3D Himalayan deodar/pine conifer (~10.2 m tall):
    - Slightly curved tapered bark trunk with flared root buttresses
    - Real 3D angled wooden branch limbs radiating across 9 whorls
    - ~68 curved drooping 3D bough frond meshes mapped to alpha-keyed pine_bough.png!
    """
    C.reset_scene()
    mats = kyrat_mats()
    rng = random.Random(707)

    bm_wood = bmesh.new()
    bm_fol = bmesh.new()
    uvf = bm_fol.loops.layers.uv.verify()

    H = 10.4
    segs = 14
    trunk_pts = []
    for i in range(segs + 1):
        t = i / segs
        lean_x = math.sin(t * math.pi * 0.9) * 0.24
        lean_y = math.cos(t * math.pi * 1.1) * 0.14 - 0.14
        r = 0.29 * ((1.0 - t) ** 0.85) + 0.025 + (0.14 * ((1.0 - t * 5.0) ** 2) if t < 0.2 else 0.0)
        trunk_pts.append((Vector((lean_x, lean_y, t * H)), r))

    # Build tapered curved trunk tube
    rings = []
    n_rad = 10
    for p, r in trunk_pts:
        ring = [bm_wood.verts.new(p + Vector((math.cos(2 * math.pi * k / n_rad) * r,
                                              math.sin(2 * math.pi * k / n_rad) * r, 0))) for k in range(n_rad)]
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(n_rad):
            kn = (k + 1) % n_rad
            bm_wood.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))

    def trunk_at(t):
        idx = min(segs - 1, int(t * segs))
        frac = t * segs - idx
        return trunk_pts[idx][0].lerp(trunk_pts[idx + 1][0], frac)

    def add_bough_card(origin, yaw, pitch, roll, length, width):
        """Slightly arched 3x3 curved 3D pine frond sheet (stem anchored at origin, drooping gracefully)."""
        rot = Euler((pitch, roll, yaw), "XYZ").to_matrix()
        nx, ny = 2, 3
        grid = []
        for iy in range(ny + 1):
            ty = iy / ny  # 0 = stem base, 1 = tip
            row = []
            # Graceful Himalayan deodar downward swoop + subtle upturned tip!
            droop = -math.sin(ty * math.pi * 0.82) * length * 0.22 + (ty ** 2.4) * length * 0.08
            for ix in range(nx + 1):
                tx = ix / nx
                lx = (tx - 0.5) * width
                cup = -abs(tx - 0.5) * width * 0.28  # V-cupped cross-section so never looks paper-flat!
                p = origin + rot @ Vector((lx, ty * length, droop + cup))
                row.append(bm_fol.verts.new(p))
            grid.append(row)
        for iy in range(ny):
            for ix in range(nx):
                f = bm_fol.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
                f.loops[0][uvf].uv = (ix / nx, iy / ny)
                f.loops[1][uvf].uv = ((ix + 1) / nx, iy / ny)
                f.loops[2][uvf].uv = ((ix + 1) / nx, (iy + 1) / ny)
                f.loops[3][uvf].uv = (ix / nx, (iy + 1) / ny)

    # 9 whorls of drooping wooden limbs & layered pine-bough fronds from t=0.22 to 0.96
    n_whorls = 9
    for w in range(n_whorls):
        tw = 0.22 + (w / (n_whorls - 1)) * 0.72
        base_p = trunk_at(tw)
        taper = (1.0 - (tw - 0.22) / 0.82) ** 0.78
        n_branches = max(4, int(5 + taper * 4))
        b_len = 0.95 + taper * 2.35
        yaw_off = w * 1.13
        for b in range(n_branches):
            yaw = yaw_off + (b / n_branches) * math.pi * 2.0 + rng.uniform(-0.22, 0.22)
            pitch = rng.uniform(-0.28, -0.05) + tw * 0.24
            dir_v = Euler((pitch, 0, yaw), "XYZ").to_matrix() @ Vector((0, 1, 0))
            end_p = base_p + dir_v * (b_len * 0.72)
            # Real 3D tapered wooden branch stick
            mid = (base_p + end_p) * 0.5
            q = Vector((0, 0, 1)).rotation_difference(dir_v)
            C.add_cyl(bm_wood, mid, 0.048 * taper + 0.012, 0.010, b_len * 0.72, segs=6, rot=q.to_euler())
            # Primary layered bough frond + slight tilted cross-frond for lush 3D volume from below!
            add_bough_card(base_p + dir_v * 0.12, yaw, pitch, rng.uniform(-0.28, 0.28), b_len * 1.05, b_len * 0.78)
            if taper > 0.35:
                add_bough_card(base_p + dir_v * (b_len * 0.36), yaw + 0.25, pitch - 0.18, 0.42, b_len * 0.68, b_len * 0.58)

    # Crown leader fronds shooting upward at apex
    top_p = trunk_at(0.92)
    for k in range(3):
        add_bough_card(top_p, k * math.pi / 1.5, 1.18, 0.0, 1.25, 0.78)

    C.box_uv_bm(bm_wood, scale=0.9)
    C.new_mesh_obj("KyratPine_Trunk", bm_wood, [mats["walnut_dark"]], smooth=True)
    C.new_mesh_obj("KyratPine_Foliage", bm_fol, [mats["pine_bough"]], smooth=True, auto_smooth_deg=80)

    C.strip_preview_textures_and_export("kyrat_pine.glb")


def build_rocks_and_props():
    # 1. Sculpted mossy cliff boulder
    C.reset_scene()
    mats = kyrat_mats()
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.25)
    for v in bm.verts:
        p = v.co
        n = 1.0 + _fbm(p.x * 1.4, p.y * 1.4, 31) * 0.28 + _fbm(p.y * 2.1, p.z * 2.1, 47) * 0.16
        v.co = Vector((p.x * n * 1.25, p.y * n * 0.95, max(-0.25, p.z * n * 0.72)))
    C.box_uv_bm(bm, scale=0.65)
    C.new_mesh_obj("Kyrat_Boulder", bm, [mats["rock"]], smooth=True, auto_smooth_deg=42)
    C.strip_preview_textures_and_export("kyrat_rock.glb")

    # 2. Tall weathered prayer-flag timber pole (6.2 m)
    C.reset_scene()
    mats = kyrat_mats()
    bm = bmesh.new()
    C.add_cyl(bm, (0, 0, 3.1), 0.11, 0.06, 6.2, segs=10, mat_idx=0)
    C.add_cyl(bm, (0, 0, 6.28), 0.075, 0.01, 0.24, segs=10, mat_idx=1)
    C.box_uv_bm(bm, scale=0.8)
    C.new_mesh_obj("Kyrat_Pole", bm, [mats["timber"], mats["brass"]], smooth=True)
    C.strip_preview_textures_and_export("kyrat_pole.glb")

    # 3. Rustic cliffside wooden post & twin rope fence unit (2.6 m span)
    C.reset_scene()
    mats = kyrat_mats()
    bm = bmesh.new()
    C.add_cyl(bm, (-1.3, 0, 0.56), 0.075, 0.058, 1.12, segs=8, mat_idx=0)
    C.add_cyl(bm, (1.3, 0, 0.56), 0.072, 0.055, 1.12, segs=8, mat_idx=0)
    for rz, sag in ((0.94, 0.16), (0.52, 0.14)):
        pts = [Vector((-1.3 + 2.6 * i / 8, 0, rz - math.sin(i / 8 * math.pi) * sag)) for i in range(9)]
        C.add_swept_profile(bm, pts, [(-0.02, -0.02), (0.02, -0.02), (0.02, 0.02), (-0.02, 0.02)], mat_idx=1)
    C.box_uv_bm(bm, scale=1.2)
    C.new_mesh_obj("Kyrat_Fence", bm, [mats["timber"], mats["burlap"]], smooth=True)
    C.strip_preview_textures_and_export("kyrat_fence.glb")


def main():
    build_terrain()
    build_stupa(render=True)
    build_watchtower(render=True)
    build_pine(render=False)
    build_rocks_and_props()


if __name__ == "__main__":
    main()
