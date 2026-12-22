"""
Builds Spider-Man–inspired Rainy Golden-Hour Midtown NYC Rooftop GLBs:
  - nyc_rooftop.glb     (24m x 20m wet tar roof slab, stepped weathered red-brick parapet walls, limestone coping, drain, conduits)
  - nyc_watertower.glb  (iconic cedar-wood NYC cylindrical water tower on X-braced dark steel lattice legs w/ iron hoops & ladder)
  - nyc_hvac.glb        (industrial dual-fan rooftop HVAC chiller unit w/ grilles & curved duct)
  - nyc_skylight.glb    (pitched multi-pane glass-and-iron skylight glowing warmly from the apartment below)
  - nyc_bulkhead.glb    (red-brick stairwell access bulkhead w/ sloped roof, recessed steel door & glowing warm caged lamp)
  - nyc_fireescape.glb  (wrought-iron fire-escape balcony railing hanging off parapet edge)
  - nyc_vent.glb        (metal exhaust vent pipe for rising steam plumes)
  - nyc_skyscrapers.glb (4 distinct stepped Art-Deco & pre-war skyscraper variants: Tower_A..D)
"""
import math
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def nyc_mats():
    m = C.get_materials()
    m["brick"] = C.make_pbr_mat("Mat_RedBrick", (0.52, 0.24, 0.18, 1), 0.0, 0.86,
                                "red_brick_albedo.jpg", "red_brick_normal.png", "red_brick_roughness.jpg")
    m["tar"] = C.make_pbr_mat("Mat_WetAsphalt", (0.14, 0.14, 0.16, 1), 0.0, 0.72,
                              "asphalt_albedo.jpg", "asphalt_normal.png", "asphalt_roughness.jpg")
    m["concrete"] = C.make_pbr_mat("Mat_Concrete", (0.52, 0.50, 0.48, 1), 0.0, 0.84,
                                   "concrete_albedo.jpg", "concrete_normal.png", "concrete_roughness.jpg")
    m["steel"] = C.make_pbr_mat("Mat_SteelDark", (0.18, 0.19, 0.21, 1), 0.84, 0.42,
                                "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    m["hvac"] = C.make_pbr_mat("Mat_ContainerPaint", (0.58, 0.59, 0.58, 1), 0.65, 0.48,
                               "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    m["cedar"] = C.make_pbr_mat("Mat_Timber", (0.34, 0.22, 0.14, 1), 0.0, 0.78,
                                "mahogany_planks_albedo.jpg", "mahogany_planks_normal.png", "mahogany_planks_roughness.jpg")
    m["warm_glass"] = C.make_pbr_mat("Mat_SkylightGlow", (1.0, 0.82, 0.52, 1), 0.0, 0.15,
                                     emission_color=(1.0, 0.76, 0.42, 1), emission_strength=3.8)
    m["facade"] = C.make_pbr_mat("Mat_NYCFacade", (0.48, 0.46, 0.44, 1), 0.18, 0.48,
                                 "nyc_facade_albedo.jpg", "nyc_facade_normal.png")
    m["beacon_red"] = C.make_pbr_mat("Mat_BeaconRed", (1.0, 0.12, 0.08, 1), 0.0, 0.15,
                                     emission_color=(1.0, 0.12, 0.08, 1), emission_strength=9.0)
    return m


def add_strut(bm, p0, p1, thick=0.09, mi=1):
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    C.add_box(bm, (v0 + v1) * 0.5, (thick, thick, d.length), rot=q.to_euler(), mat_idx=mi)


def build_rooftop():
    C.reset_scene()
    mats = nyc_mats()
    bm = bmesh.new()
    # 0 = tar (roof deck — we also attach TSL wet puddles!), 1 = brick, 2 = concrete coping, 3 = steel

    W, D = 22.0, 18.0
    hw, hd = W * 0.5, D * 0.5
    # Deep brick building shaft dropping 24m down (top strictly below Z=0 so wet tar deck shows cleanly!)
    C.add_box(bm, (0, 0, -12.12), (W + 0.8, D + 0.8, 24.0), mat_idx=1)
    # Wet tar rooftop deck (separate mesh so TSL puddles apply cleanly!)
    bm_tar = bmesh.new()
    v0 = bm_tar.verts.new((-hw, -hd, 0.015))
    v1 = bm_tar.verts.new((hw, -hd, 0.015))
    v2 = bm_tar.verts.new((hw, hd, 0.015))
    v3 = bm_tar.verts.new((-hw, hd, 0.015))
    f = bm_tar.faces.new((v0, v1, v2, v3))
    uvt = bm_tar.loops.layers.uv.verify()
    f.loops[0][uvt].uv = (0, 0)
    f.loops[1][uvt].uv = (5.5, 0)
    f.loops[2][uvt].uv = (5.5, 4.5)
    f.loops[3][uvt].uv = (0, 4.5)
    C.new_mesh_obj("NYC_RoofDeck", bm_tar, [mats["tar"]], smooth=False)

    # Stepped red-brick parapet walls + overhanging limestone coping stones on all 4 sides
    pt = 0.52
    ph = 1.02
    for sy in (-1, 1):
        C.add_box(bm, (0, sy * (hd + pt * 0.35), ph * 0.5), (W + pt * 1.4, pt, ph), mat_idx=1, bevel_w=0.015)
        C.add_box(bm, (0, sy * (hd + pt * 0.35), ph + 0.07), (W + pt * 1.65, pt + 0.14, 0.14), mat_idx=2, bevel_w=0.018)
    for sx in (-1, 1):
        C.add_box(bm, (sx * (hw + pt * 0.35), 0, ph * 0.5), (pt, D + pt * 0.4, ph), mat_idx=1, bevel_w=0.015)
        C.add_box(bm, (sx * (hw + pt * 0.35), 0, ph + 0.07), (pt + 0.14, D + pt * 0.7, 0.14), mat_idx=2, bevel_w=0.018)
        # Raised corner brick piers
        for sy in (-1, 1):
            C.add_box(bm, (sx * (hw + pt * 0.35), sy * (hd + pt * 0.35), ph * 0.62), (0.72, 0.72, ph * 1.24), mat_idx=1, bevel_w=0.015)
            C.add_box(bm, (sx * (hw + pt * 0.35), sy * (hd + pt * 0.35), ph * 1.24 + 0.08), (0.86, 0.86, 0.16), mat_idx=2, bevel_w=0.02)

    # Recessed drain grate & steel perimeter conduit pipes
    C.add_box(bm, (1.2, -3.2, 0.015), (0.58, 0.58, 0.03), mat_idx=3)
    for sy in (-1, 1):
        C.add_cyl(bm, (0, sy * (hd - 0.18), 0.18), 0.04, 0.04, W - 0.6, segs=10, rot=Euler((0, math.pi * 0.5, 0)), mat_idx=3)
    C.add_cyl(bm, (-hw + 0.18, 0, 0.18), 0.04, 0.04, D - 0.6, segs=10, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=3)

    C.box_uv_bm(bm, scale=0.45)
    C.new_mesh_obj("NYC_Parapet", bm, [mats["tar"], mats["brick"], mats["concrete"], mats["steel"]], smooth=True, auto_smooth_deg=35)
    C.strip_preview_textures_and_export("nyc_rooftop.glb")


def build_watertower(render=False):
    C.reset_scene()
    mats = nyc_mats()
    bm = bmesh.new()
    # 0 = cedar (tank staves), 1 = steel (legs, hoops, ladder, roof), 2 = iron

    H_LEG = 3.85
    R_BASE = 2.05
    R_TOP = 1.62
    R_TANK = 1.72
    H_TANK = 3.35

    # 6 splayed dark-steel lattice legs + diagonal X-bracing & horizontal tie ring
    b_pts, t_pts = [], []
    for k in range(6):
        a = k * math.pi / 3.0
        bp = Vector((math.cos(a) * R_BASE, math.sin(a) * R_BASE, 0.0))
        tp = Vector((math.cos(a) * R_TOP, math.sin(a) * R_TOP, H_LEG))
        b_pts.append(bp)
        t_pts.append(tp)
        add_strut(bm, bp, tp, thick=0.14, mi=1)
        C.add_box(bm, bp + Vector((0, 0, 0.08)), (0.34, 0.34, 0.16), mat_idx=1)
    for k in range(6):
        kn = (k + 1) % 6
        add_strut(bm, t_pts[k], t_pts[kn], thick=0.14, mi=1)
        m0 = b_pts[k].lerp(t_pts[k], 0.5)
        m1 = b_pts[kn].lerp(t_pts[kn], 0.5)
        add_strut(bm, m0, m1, thick=0.10, mi=1)
        add_strut(bm, b_pts[k], m1, thick=0.065, mi=1)
        add_strut(bm, b_pts[kn], m0, thick=0.065, mi=1)
        add_strut(bm, m0, t_pts[kn], thick=0.065, mi=1)
        add_strut(bm, m1, t_pts[k], thick=0.065, mi=1)

    # Central vertical riser supply pipe
    C.add_cyl(bm, (0, 0, H_LEG * 0.5), 0.16, 0.16, H_LEG, segs=12, mat_idx=2)

    # Dunnage cross-beams platform under tank
    for bx in (-1.2, -0.4, 0.4, 1.2):
        C.add_box(bm, (bx, 0, H_LEG + 0.10), (0.14, 3.3, 0.18), mat_idx=1)
    C.add_cyl(bm, (0, 0, H_LEG + 0.24), R_TANK + 0.12, R_TANK + 0.12, 0.12, segs=28, mat_idx=1)

    # Cylindrical wooden stave tank (with clean cylindrical UVs!)
    tank_z0 = H_LEG + 0.30
    C.add_cyl(bm, (0, 0, tank_z0 + H_TANK * 0.5), R_TANK, R_TANK * 0.96, H_TANK, segs=32, mat_idx=0)
    # 10 iron tension hoops spaced closer near the bottom (real hydrostatic physics!)
    hoop_ts = [0.04, 0.10, 0.17, 0.25, 0.34, 0.45, 0.57, 0.70, 0.83, 0.95]
    for ht in hoop_ts:
        hr = R_TANK * (1.0 - ht) + R_TANK * 0.96 * ht + 0.02
        C.add_torus(bm, (0, 0, tank_z0 + ht * H_TANK), hr, 0.022, 32, 6, mat_idx=1)

    # Conical shingled dark roof + overhang + finial spike
    roof_z = tank_z0 + H_TANK
    C.add_cyl(bm, (0, 0, roof_z + 0.62), R_TANK + 0.34, 0.04, 1.28, segs=32, mat_idx=1)
    C.add_cyl(bm, (0, 0, roof_z + 1.48), 0.035, 0.008, 0.52, segs=10, mat_idx=1)

    # Vertical access ladder climbing up the -X/-Y side
    for lx in (-0.22, 0.22):
        add_strut(bm, (-R_TANK - 0.35, lx, 0.0), (-R_TANK - 0.22, lx, roof_z + 0.4), thick=0.04, mi=1)
    for k in range(22):
        t = (k + 0.5) / 22.0
        z = t * (roof_z + 0.2)
        x = -R_TANK - 0.35 + t * 0.13
        add_strut(bm, (x, -0.22, z), (x, 0.22, z), thick=0.025, mi=1)

    C.box_uv_bm(bm, scale=0.6)
    C.new_mesh_obj("NYC_WaterTower", bm, [mats["cedar"], mats["steel"], mats["iron"]], smooth=True, auto_smooth_deg=35)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_nyc_watertower.jpg", cam_pos=(5.2, -7.8, 4.6), cam_target=(0.0, 0.0, 4.2),
                         res=(540, 660), samples=28, lens=34.0, add_studio_lights=True)
    C.strip_preview_textures_and_export("nyc_watertower.glb")


def build_props():
    # 1. Industrial dual-fan HVAC unit
    C.reset_scene()
    mats = nyc_mats()
    bm = bmesh.new()
    C.add_box(bm, (0, 0, 0.10), (2.75, 1.75, 0.20), mat_idx=2, bevel_w=0.02)
    C.add_box(bm, (0, 0, 0.88), (2.45, 1.48, 1.38), mat_idx=0, bevel_w=0.03)
    # Recessed intake louvers & twin top fan grilles
    for sy in (-1, 1):
        C.add_box(bm, (-0.42, sy * 0.74, 0.88), (1.15, 0.04, 1.02), mat_idx=1)
        C.add_box(bm, (0.68, sy * 0.74, 0.88), (0.65, 0.04, 1.02), mat_idx=1)
    for fx in (-0.56, 0.56):
        C.add_rect_ring(bm, (fx, 0, 1.59), 0.38, 0.48, 0.06, segs=22, mat_idx=1)
        C.add_cyl(bm, (fx, 0, 1.58), 0.38, 0.38, 0.02, segs=18, mat_idx=1)
    # Curved sheet-metal elbow duct
    pts = [Vector((-1.22, -0.25, 0.95)), Vector((-1.68, -0.25, 0.95)), Vector((-1.82, -0.25, 0.65)), Vector((-1.82, -0.25, 0.0))]
    C.add_swept_profile(bm, pts, [(-0.22, -0.18), (0.22, -0.18), (0.22, 0.18), (-0.22, 0.18)], mat_idx=0)
    C.box_uv_bm(bm, scale=0.8)
    C.new_mesh_obj("NYC_HVAC", bm, [mats["hvac"], mats["steel"], mats["concrete"]], smooth=True)
    C.strip_preview_textures_and_export("nyc_hvac.glb")

    # 2. Pitched glowing glass-and-iron skylight (4.2m x 2.6m)
    C.reset_scene()
    mats = nyc_mats()
    bm = bmesh.new()
    L, W, H = 4.2, 2.6, 1.15
    C.add_box(bm, (0, 0, 0.16), (L, W, 0.32), mat_idx=0, bevel_w=0.02)
    # Gable glowing glass slopes + iron mullions
    for sy in (-1, 1):
        ang = sy * math.atan2(H, W * 0.5)
        slope_len = math.hypot(W * 0.5, H)
        rot = Euler((ang, 0, 0))
        C.add_box(bm, (0, sy * W * 0.25, 0.32 + H * 0.5), (L - 0.16, slope_len, 0.04), rot=rot, mat_idx=1)
        for i in range(7):
            mx = -L * 0.5 + 0.08 + i * ((L - 0.16) / 6.0)
            C.add_box(bm, (mx, sy * W * 0.25, 0.32 + H * 0.5), (0.07, slope_len + 0.06, 0.09), rot=rot, mat_idx=0)
        C.add_box(bm, (0, sy * W * 0.25, 0.32 + H * 0.5), (L, 0.06, 0.09), rot=rot, mat_idx=0)
    # Triangular gable ends (iron framed)
    C.add_box(bm, (0, 0, 0.32 + H), (L + 0.06, 0.12, 0.10), mat_idx=0)
    for sx in (-1, 1):
        v0 = bm.verts.new((sx * (L * 0.5 - 0.04), -W * 0.5, 0.32))
        v1 = bm.verts.new((sx * (L * 0.5 - 0.04), W * 0.5, 0.32))
        v2 = bm.verts.new((sx * (L * 0.5 - 0.04), 0.0, 0.32 + H))
        f = bm.faces.new((v0, v1, v2) if sx > 0 else (v1, v0, v2))
        f.material_index = 1
    C.box_uv_bm(bm, scale=0.8)
    C.new_mesh_obj("NYC_Skylight", bm, [mats["steel"], mats["warm_glass"]], smooth=False)
    C.strip_preview_textures_and_export("nyc_skylight.glb")

    # 3. Red-brick rooftop stairwell bulkhead w/ steel door & glowing warm amber bulkhead lamp
    C.reset_scene()
    mats = nyc_mats()
    bm = bmesh.new()
    C.add_box(bm, (0, 0, 1.38), (3.4, 2.8, 2.76), mat_idx=0, bevel_w=0.02)
    C.add_box(bm, (0, 0, 2.84), (3.65, 3.05, 0.16), rot=Euler((0, math.radians(6), 0)), mat_idx=1, bevel_w=0.02)
    # Recessed steel exit door facing -Y
    C.add_box(bm, (-0.75, -1.40, 1.12), (1.08, 0.12, 2.24), mat_idx=2, bevel_w=0.015)
    C.add_box(bm, (-0.36, -1.48, 1.05), (0.04, 0.08, 0.22), mat_idx=2)
    # Glowing caged amber wall lamp beside door
    C.add_box(bm, (0.55, -1.42, 2.02), (0.20, 0.08, 0.28), mat_idx=2)
    C.add_cyl(bm, (0.55, -1.52, 2.02), 0.095, 0.08, 0.20, segs=12, mat_idx=3)
    C.box_uv_bm(bm, scale=0.55)
    C.new_mesh_obj("NYC_Bulkhead", bm, [mats["brick"], mats["concrete"], mats["steel"], mats["warm_glass"]], smooth=True)
    C.strip_preview_textures_and_export("nyc_bulkhead.glb")

    # 4. Metal cylindrical steam exhaust vent pipe
    C.reset_scene()
    mats = nyc_mats()
    bm = bmesh.new()
    C.add_cyl(bm, (0, 0, 0.08), 0.34, 0.30, 0.16, segs=16, mat_idx=1)
    C.add_cyl(bm, (0, 0, 0.68), 0.20, 0.18, 1.15, segs=16, mat_idx=0)
    C.add_cyl(bm, (0, 0, 1.30), 0.28, 0.24, 0.12, segs=16, mat_idx=0)
    C.box_uv_bm(bm, scale=1.4)
    C.new_mesh_obj("NYC_Vent", bm, [mats["hvac"], mats["steel"]], smooth=True)
    C.strip_preview_textures_and_export("nyc_vent.glb")


def build_skyscrapers():
    """4 distinct stepped Art-Deco & pre-war Manhattan skyscraper silhouettes (base at Z=0)."""
    C.reset_scene()
    mats = nyc_mats()

    def make_tower(name, tiers, has_spire=False):
        bm = bmesh.new()
        z = 0.0
        for (w, d, h) in tiers:
            C.add_box(bm, (0, 0, z + h * 0.5), (w, d, h), mat_idx=0)
            # Dark roof setback cap & parapet ledge
            C.add_box(bm, (0, 0, z + h + 0.15), (w + 0.3, d + 0.3, 0.4), mat_idx=1)
            z += h
        if has_spire:
            C.add_cyl(bm, (0, 0, z + 5.5), 1.4, 0.18, 11.0, segs=12, mat_idx=1)
            C.add_cyl(bm, (0, 0, z + 11.4), 0.45, 0.45, 0.7, segs=10, mat_idx=2)
        else:
            C.add_box(bm, (0, 0, z + 1.2), (tiers[-1][0] * 0.42, tiers[-1][1] * 0.42, 2.2), mat_idx=1)
        C.box_uv_bm(bm, scale=0.065)
        return C.new_mesh_obj(name, bm, [mats["facade"], mats["steel"], mats["beacon_red"]], smooth=False)

    t_a = make_tower("Tower_A", [(18, 16, 26), (13, 12, 22), (8.5, 8.5, 16), (4.8, 4.8, 9)], has_spire=True)
    t_b = make_tower("Tower_B", [(15, 14, 24), (11, 10, 14), (7.5, 7.5, 8)], has_spire=False)
    t_c = make_tower("Tower_C", [(12, 12, 34), (9.5, 9.5, 18)], has_spire=True)
    t_d = make_tower("Tower_D", [(20, 15, 22), (17, 13, 10)], has_spire=False)
    C.strip_preview_textures_and_export("nyc_skyscrapers.glb", [t_a, t_b, t_c, t_d])


def main():
    build_rooftop()
    build_watertower(render=True)
    build_props()
    build_skyscrapers()


if __name__ == "__main__":
    main()
