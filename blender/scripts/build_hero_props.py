"""
Builds all hero prop & relic GLBs (each resting cleanly at Z=0):
  - armillary.glb      (separated animated brass rings on turned tripod stand!)
  - globe_stand.glb    (antique lapis celestial globe on turned wood stand)
  - vitrine_eye.glb    (glass-and-brass case holding the ornate emerald Chrono Eye amulet)
  - vitrine_orrery.glb (glass-and-brass case holding a spinning brass solar orrery)
  - vitrine_cloak.glb  (taller glass-and-brass case holding sculpted high-collared crimson mantle)
  - vitrine_monolith.glb (glass-and-brass case holding floating obsidian prism & rune halo)
  - lectern.glb        (carved brass-and-wood lectern with open curved illuminated grimoire)
  - candle_set.glb     (3 sculpted melted wax candle variations for instancing)
  - book_stack.glb     (organic floor stack of antique leather tomes + rolled scroll)
  - sconce.glb         (pilaster-mounted ornate brass & iron twin-candle wall sconce)
"""
import math
import random
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def build_armillary(render=False):
    C.reset_scene()
    mats = C.get_materials()

    # 1. Turned wooden tripod pedestal stand (base at Z=0, cradle top at Z=0.92)
    bm_stand = bmesh.new()
    # Center turned baluster column
    prof = [
        (0.08, 0.24), (0.11, 0.28), (0.075, 0.34), (0.06, 0.44),
        (0.105, 0.54), (0.095, 0.60), (0.055, 0.68), (0.07, 0.78),
        (0.12, 0.84), (0.14, 0.89), (0.09, 0.92),
    ]
    C.add_lathe(bm_stand, prof, segs=28, mat_idx=0)
    # 3 sweeping curved cabriole legs + brass claw feet
    for k in range(3):
        ang = k * (2.0 * math.pi / 3.0) + math.pi / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [
            Vector((ca * 0.08, sa * 0.08, 0.32)),
            Vector((ca * 0.20, sa * 0.20, 0.28)),
            Vector((ca * 0.34, sa * 0.34, 0.16)),
            Vector((ca * 0.42, sa * 0.42, 0.05)),
            Vector((ca * 0.45, sa * 0.45, 0.02)),
        ]
        leg_p = [(-0.026, -0.028), (0.026, -0.028), (0.022, 0.028), (-0.022, 0.028)]
        C.add_swept_profile(bm_stand, pts, leg_p, up_hint=Vector((ca, sa, 0)), mat_idx=1)
        C.add_cyl(bm_stand, (ca * 0.45, sa * 0.45, 0.022), 0.036, 0.026, 0.044, segs=14, mat_idx=2)
    # Horizontal brass horizon ring supported by 4 curved brass brackets
    CZ = 1.48
    R_H = 0.62
    C.add_rect_ring(bm_stand, (0, 0, CZ), R_H - 0.055, R_H + 0.02, 0.026, segs=56, mat_idx=2, bevel_inset=0.004)
    for k in range(4):
        ang = k * math.pi * 0.5 + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [
            Vector((ca * 0.09, sa * 0.09, 0.89)),
            Vector((ca * 0.26, sa * 0.26, 0.94)),
            Vector((ca * 0.48, sa * 0.48, 1.16)),
            Vector((ca * (R_H - 0.02), sa * (R_H - 0.02), CZ)),
        ]
        bp = [(-0.012, -0.014), (0.012, -0.014), (0.012, 0.014), (-0.012, 0.014)]
        C.add_swept_profile(bm_stand, pts, bp, up_hint=Vector((ca, sa, 0)), mat_idx=2)
    # 4 vertical brass finial posts on horizon ring
    for k in range(4):
        ang = k * math.pi * 0.5
        C.add_cyl(bm_stand, (math.cos(ang) * (R_H - 0.02), math.sin(ang) * (R_H - 0.02), CZ + 0.03),
                  0.016, 0.006, 0.05, segs=12, mat_idx=3)
    C.box_uv_bm(bm_stand, scale=2.0)
    C.new_mesh_obj("Armillary_Stand", bm_stand, [mats["walnut"], mats["walnut_dark"], mats["brass"], mats["brass_bright"]], smooth=True)

    # Helper for centered pivot animated rings
    def make_ring_obj(name, radii_rot_list, extra_fn=None):
        bm = bmesh.new()
        for (r_in, r_out, th, rot_e, mi) in radii_rot_list:
            C.add_rect_ring(bm, (0, 0, 0), r_in, r_out, th, segs=56, rot=rot_e, mat_idx=mi, bevel_inset=0.003)
        if extra_fn:
            extra_fn(bm)
        C.box_uv_bm(bm, scale=2.8)
        o = C.new_mesh_obj(name, bm, [mats["brass"], mats["brass_bright"], mats["lapis"]], smooth=True)
        o.location = (0, 0, CZ)
        return o

    make_ring_obj("RingOuter", [
        (0.50, 0.545, 0.028, Euler((math.pi * 0.5, 0, 0)), 0),
        (0.495, 0.540, 0.020, Euler((math.pi * 0.5, 0, math.pi * 0.5)), 0),
        (0.485, 0.535, 0.045, Euler((math.radians(23.5), 0.15, 0)), 1),  # wide ecliptic band
    ], extra_fn=lambda bm: [
        C.add_cyl(bm, (math.cos(k * math.pi / 6) * 0.51, math.sin(k * math.pi / 6) * 0.51, 0),
                  0.014, 0.010, 0.055, segs=10, mat_idx=1)
        for k in range(12)
    ])

    make_ring_obj("RingMid", [
        (0.39, 0.428, 0.024, Euler((math.pi * 0.35, 0.4, 0)), 1),
        (0.38, 0.415, 0.022, Euler((-math.pi * 0.30, -0.5, 0.8)), 0),
        (0.31, 0.34, 0.020, Euler((0.6, 0.0, 0.0)), 1),
    ])

    def core_axis(bm):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=0.115)
        vs = set(ret["verts"])
        for f in bm.faces:
            if all(v in vs for v in f.verts):
                f.material_index = 2
        C.add_rect_ring(bm, (0, 0, 0), 0.125, 0.148, 0.016, segs=36, rot=Euler((0.4, 0, 0)), mat_idx=1)
        # Diagonal spearhead axis arrow
        rot_ax = Euler((math.radians(32), math.radians(18), 0))
        C.add_cyl(bm, (0, 0, 0), 0.009, 0.009, 1.32, segs=12, rot=rot_ax, mat_idx=1)
        top = rot_ax.to_matrix() @ Vector((0, 0, 0.68))
        bot = rot_ax.to_matrix() @ Vector((0, 0, -0.68))
        C.add_cyl(bm, top, 0.032, 0.002, 0.11, segs=8, rot=rot_ax, mat_idx=1)
        C.add_cyl(bm, bot, 0.004, 0.028, 0.09, segs=10, rot=rot_ax, mat_idx=0)

    make_ring_obj("RingInner", [
        (0.22, 0.248, 0.018, Euler((math.pi * 0.5, 0.7, 0.2)), 1),
        (0.21, 0.236, 0.016, Euler((0.2, 1.2, 0.0)), 0),
    ], extra_fn=core_axis)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_armillary.jpg", cam_pos=(1.3, -2.0, 1.65), cam_target=(0.0, 0.0, 1.25),
                         res=(640, 640), samples=28, lens=40.0, add_studio_lights=True)

    C.strip_preview_textures_and_export("armillary.glb")


def build_globe_stand():
    C.reset_scene()
    mats = C.get_materials()
    bm = bmesh.new()
    # Turned wooden pedestal
    prof = [
        (0.26, 0.0), (0.28, 0.03), (0.22, 0.07), (0.10, 0.14),
        (0.065, 0.28), (0.09, 0.42), (0.06, 0.56), (0.085, 0.72),
        (0.14, 0.80), (0.09, 0.84),
    ]
    C.add_lathe(bm, prof, segs=28, mat_idx=0)
    CZ = 1.24
    # Horizon brass ring + 3 struts
    C.add_rect_ring(bm, (0, 0, CZ), 0.34, 0.40, 0.025, segs=44, mat_idx=1, bevel_inset=0.004)
    for k in range(3):
        a = k * 2 * math.pi / 3
        pts = [Vector((math.cos(a) * 0.08, math.sin(a) * 0.08, 0.82)),
               Vector((math.cos(a) * 0.32, math.sin(a) * 0.32, 1.00)),
               Vector((math.cos(a) * 0.36, math.sin(a) * 0.36, CZ))]
        C.add_swept_profile(bm, pts, [(-0.01, -0.01), (0.01, -0.01), (0.01, 0.01), (-0.01, 0.01)], mat_idx=1)
    C.add_rect_ring(bm, (0, 0, CZ), 0.30, 0.328, 0.018, segs=44, rot=Euler((math.pi * 0.5, 0.38, 0)), mat_idx=1)
    C.box_uv_bm(bm, scale=2.2)
    C.new_mesh_obj("Globe_Stand", bm, [mats["walnut"], mats["brass"]], smooth=True)

    bm_g = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g, u_segments=32, v_segments=20, radius=0.28)
    for f in bm_g.faces:
        f.material_index = 0
    # Subtle brass equator & meridian bands on globe
    C.add_torus(bm_g, (0, 0, 0), 0.282, 0.006, 40, 8, mat_idx=1)
    C.add_torus(bm_g, (0, 0, 0), 0.282, 0.005, 40, 8, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=1)
    C.box_uv_bm(bm_g, scale=2.0)
    go = C.new_mesh_obj("Globe_Sphere", bm_g, [mats["lapis"], mats["brass_bright"]], smooth=True)
    go.location = (0, 0, CZ)
    go.rotation_euler = (0.38, 0.0, 0.0)
    C.strip_preview_textures_and_export("globe_stand.glb")


def add_vitrine_shell(mats, width=0.86, base_h=1.08, glass_h=0.98):
    """Reusable paneled mahogany display pedestal + slim brass-framed glass vitrine box."""
    bm = bmesh.new()
    w = width
    # Stepped plinth
    C.add_box(bm, (0, 0, 0.06), (w + 0.14, w + 0.14, 0.12), mat_idx=1, bevel_w=0.014)
    C.add_box(bm, (0, 0, 0.16), (w + 0.06, w + 0.06, 0.08), mat_idx=1, bevel_w=0.01)
    # Main cabinet body
    body_h = base_h - 0.30
    body_cz = 0.20 + body_h * 0.5
    C.add_box(bm, (0, 0, body_cz), (w - 0.04, w - 0.04, body_h), mat_idx=0, bevel_w=0.01)
    # Recessed paneled moldings on all 4 sides
    for k in range(4):
        rot = Euler((0, 0, k * math.pi * 0.5))
        p = rot.to_matrix() @ Vector((0, -(w - 0.04) * 0.5 - 0.015, body_cz))
        C.add_box(bm, p, (w - 0.24, 0.035, body_h - 0.18), rot=rot, mat_idx=1, bevel_w=0.01)
        pb = rot.to_matrix() @ Vector((0, -(w - 0.04) * 0.5 - 0.035, body_cz + 0.08))
        C.add_box(bm, pb, (0.12, 0.016, 0.045), rot=rot, mat_idx=2, bevel_w=0.004)  # brass plaque
    # Overhanging molded cap slab
    C.add_box(bm, (0, 0, base_h - 0.05), (w + 0.12, w + 0.12, 0.10), mat_idx=1, bevel_w=0.016)
    # Velvet display cushion pad inside vitrine
    gw = w - 0.08
    C.add_box(bm, (0, 0, base_h + 0.025), (gw - 0.04, gw - 0.04, 0.05), mat_idx=3, bevel_w=0.01)

    # Slim beveled brass corner posts & top/bottom vitrine frame
    bar = 0.028
    g_cz = base_h + glass_h * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            C.add_box(bm, (sx * gw * 0.5, sy * gw * 0.5, g_cz), (bar, bar, glass_h), mat_idx=2, bevel_w=0.004)
    for fz in (base_h + 0.014, base_h + glass_h):
        for sx in (-1, 1):
            C.add_box(bm, (sx * gw * 0.5, 0, fz), (bar, gw + bar, bar), mat_idx=2, bevel_w=0.004)
            C.add_box(bm, (0, sx * gw * 0.5, fz), (gw + bar, bar, bar), mat_idx=2, bevel_w=0.004)
    # Tiny brass corner pyramid finials on top
    for sx in (-1, 1):
        for sy in (-1, 1):
            C.add_cyl(bm, (sx * gw * 0.5, sy * gw * 0.5, base_h + glass_h + 0.032),
                      0.022, 0.004, 0.048, segs=4, rot=Euler((0, 0, math.pi * 0.25)), mat_idx=2)

    C.box_uv_bm(bm, scale=1.2)
    C.new_mesh_obj("Vitrine_Base", bm, [mats["walnut"], mats["walnut_dark"], mats["brass"], mats["crimson_velvet"]], smooth=True)

    # Thin separate glass panes
    bm_g = bmesh.new()
    C.add_box(bm_g, (0, -gw * 0.5 + 0.006, g_cz), (gw - 0.02, 0.008, glass_h - 0.02))
    C.add_box(bm_g, (0, gw * 0.5 - 0.006, g_cz), (gw - 0.02, 0.008, glass_h - 0.02))
    C.add_box(bm_g, (-gw * 0.5 + 0.006, 0, g_cz), (0.008, gw - 0.02, glass_h - 0.02))
    C.add_box(bm_g, (gw * 0.5 - 0.006, 0, g_cz), (0.008, gw - 0.02, glass_h - 0.02))
    C.add_box(bm_g, (0, 0, base_h + glass_h - 0.006), (gw - 0.02, gw - 0.02, 0.008))
    C.box_uv_bm(bm_g, scale=1.0)
    C.new_mesh_obj("Vitrine_Glass", bm_g, [mats["glass"]], smooth=False)
    return base_h + 0.05


def build_vitrine_eye(render=False):
    C.reset_scene()
    mats = C.get_materials()
    cz_floor = add_vitrine_shell(mats, width=0.84, base_h=1.08, glass_h=0.92)

    # Small stepped velvet-and-brass cushion dais
    bm_d = bmesh.new()
    C.add_cyl(bm_d, (0, 0, cz_floor + 0.06), 0.22, 0.17, 0.12, segs=24, mat_idx=0)
    C.add_rect_ring(bm_d, (0, 0, cz_floor + 0.12), 0.15, 0.19, 0.02, segs=24, mat_idx=1)
    C.box_uv_bm(bm_d, scale=2.0)
    C.new_mesh_obj("Eye_Dais", bm_d, [mats["crimson_velvet"], mats["brass"]], smooth=True)

    # Floating ornate Chrono Eye amulet (separate animated node Relic_Hero!)
    bm_r = bmesh.new()
    rot_x = Euler((math.pi * 0.5, 0, 0))
    # Outer ornate brass medallion oval ring
    C.add_rect_ring(bm_r, (0, 0, 0), 0.155, 0.205, 0.048, segs=40, rot=rot_x, mat_idx=0, bevel_inset=0.008)
    C.add_rect_ring(bm_r, (0, 0, 0), 0.120, 0.148, 0.058, segs=36, rot=rot_x, mat_idx=1, bevel_inset=0.006)
    # Upper & lower sculpted brass eyelid crescents framing the emerald gem
    for sz in (-1, 1):
        pts = [Vector((math.cos(a) * 0.145, -0.022, sz * (0.04 + math.sin(a) * 0.095)))
               for a in [math.pi * i / 16 for i in range(17)]]
        C.add_swept_profile(bm_r, pts, [(-0.014, -0.018), (0.014, -0.018), (0.01, 0.018), (-0.01, 0.018)], mat_idx=1)
        pts_b = [Vector((p.x, 0.022, p.z)) for p in pts]
        C.add_swept_profile(bm_r, pts_b, [(-0.014, -0.018), (0.014, -0.018), (0.01, 0.018), (-0.01, 0.018)], mat_idx=1)
    # 12 tiny radial sunburst filigree spikes
    for k in range(12):
        a = k * math.pi / 6
        C.add_cyl(bm_r, (math.cos(a) * 0.225, 0, math.sin(a) * 0.225),
                  0.014, 0.003, 0.055, segs=6, rot=Euler((0, -a + math.pi * 0.5, 0)), mat_idx=1)
    # Glowing faceted emerald core gem (icosahedron/bipyramid)
    ret = bmesh.ops.create_icosphere(bm_r, subdivisions=2, radius=0.072,
                                     matrix=Matrix.Diagonal((1.0, 0.65, 1.25, 1.0)))
    vset = set(ret["verts"])
    for f in bm_r.faces:
        if all(v in vset for v in f.verts):
            f.material_index = 2
    C.box_uv_bm(bm_r, scale=4.0)
    ro = C.new_mesh_obj("Relic_Hero", bm_r, [mats["brass"], mats["brass_bright"], mats["emerald"]], smooth=False)
    ro.location = (0, 0, cz_floor + 0.48)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_vitrine_eye.jpg", cam_pos=(1.1, -1.85, 1.65), cam_target=(0.0, 0.0, 1.35),
                         res=(540, 640), samples=28, lens=38.0, add_studio_lights=True)

    C.strip_preview_textures_and_export("vitrine_eye.glb")


def build_vitrine_orrery():
    C.reset_scene()
    mats = C.get_materials()
    cz_floor = add_vitrine_shell(mats, width=0.84, base_h=1.08, glass_h=0.92)

    bm = bmesh.new()
    C.add_cyl(bm, (0, 0, cz_floor + 0.05), 0.24, 0.21, 0.10, segs=28, mat_idx=0)
    C.add_rect_ring(bm, (0, 0, cz_floor + 0.105), 0.18, 0.23, 0.018, segs=28, mat_idx=1)
    C.add_cyl(bm, (0, 0, cz_floor + 0.28), 0.022, 0.016, 0.34, segs=16, mat_idx=0)
    C.box_uv_bm(bm, scale=2.5)
    C.new_mesh_obj("Orrery_Base", bm, [mats["brass"], mats["brass_bright"]], smooth=True)

    bm_r = bmesh.new()
    # Glowing amber miniature sun
    ret = bmesh.ops.create_uvsphere(bm_r, u_segments=20, v_segments=14, radius=0.075)
    for f in bm_r.faces:
        f.material_index = 2
    # Orbiting geared brass arms & planetary spheres
    orbits = [(0.14, 0.0, 0.024, 0), (0.21, 2.1, 0.036, 3), (0.27, 4.0, 0.042, 1), (0.31, 1.1, 0.028, 0)]
    for i, (rad, ang, pr, pmat) in enumerate(orbits):
        C.add_rect_ring(bm_r, (0, 0, -0.09 + i * 0.022), rad - 0.008, rad + 0.008, 0.008, segs=40, mat_idx=0)
        C.add_box(bm_r, (math.cos(ang) * rad * 0.5, math.sin(ang) * rad * 0.5, -0.09 + i * 0.022),
                  (rad, 0.012, 0.010), rot=Euler((0, 0, ang)), mat_idx=1)
        C.add_cyl(bm_r, (math.cos(ang) * rad, math.sin(ang) * rad, -0.04 + i * 0.02), 0.006, 0.006, 0.10, segs=8, mat_idx=1)
        rv = bmesh.ops.create_uvsphere(bm_r, u_segments=16, v_segments=12, radius=pr,
                                       matrix=Matrix.Translation((math.cos(ang) * rad, math.sin(ang) * rad, 0.01 + i * 0.02)))
        vs = set(rv["verts"])
        for f in bm_r.faces:
            if all(v in vs for v in f.verts):
                f.material_index = pmat
    C.box_uv_bm(bm_r, scale=3.0)
    ro = C.new_mesh_obj("Relic_Hero", bm_r, [mats["brass"], mats["brass_bright"], mats["amber_orb"], mats["lapis"]], smooth=True)
    ro.location = (0, 0, cz_floor + 0.48)
    C.strip_preview_textures_and_export("vitrine_orrery.glb")


def build_vitrine_cloak(render=False):
    """Taller display vitrine containing a dramatic sculpted high-collared crimson mystic mantle."""
    C.reset_scene()
    mats = C.get_materials()
    cz_floor = add_vitrine_shell(mats, width=1.02, base_h=0.68, glass_h=1.78)

    # Dark brass mannequin stand inside
    bm_m = bmesh.new()
    C.add_cyl(bm_m, (0, 0, cz_floor + 0.04), 0.24, 0.18, 0.08, segs=24, mat_idx=0)
    C.add_cyl(bm_m, (0, 0, cz_floor + 0.68), 0.020, 0.016, 1.24, segs=14, mat_idx=0)
    C.add_box(bm_m, (0, 0, cz_floor + 1.24), (0.44, 0.045, 0.045), mat_idx=0, bevel_w=0.008)
    C.box_uv_bm(bm_m, scale=2.0)
    C.new_mesh_obj("Cloak_Stand", bm_m, [mats["brass"]], smooth=True)

    # Sculpted flowing pleated crimson cloak + iconic tall flared high collar!
    bm_c = bmesh.new()
    uv = bm_c.loops.layers.uv.verify()
    u_segs = 32
    v_segs = 20
    # Cloak wraps from -130 deg to +130 deg around back (+Y), open in front (-Y)!
    grid = []
    for iv in range(v_segs + 1):
        tv = iv / v_segs  # 0 = hem, 1 = shoulders
        row = []
        z = -0.88 + tv * 1.12
        base_r = 0.40 * (1.0 - tv) + 0.21 * tv
        pleat_amp = 0.055 * (1.0 - tv) ** 1.15
        for iu in range(u_segs + 1):
            tu = iu / u_segs
            ang = math.pi * 0.5 + (tu - 0.5) * math.radians(270)
            pleat = math.sin(tu * math.pi * 11.0) * pleat_amp + math.cos(tu * math.pi * 5.0) * pleat_amp * 0.4
            sway_y = 0.06 * math.sin(tv * math.pi)
            rr = base_r + pleat
            x = math.cos(ang) * rr * 0.92
            y = math.sin(ang) * rr * 0.78 + sway_y
            # Slight billowing curve at bottom hem
            dz = math.sin(tu * math.pi * 7.0) * 0.03 * (1.0 - tv)
            row.append(bm_c.verts.new((x, y, z + dz)))
        grid.append(row)

    for iv in range(v_segs):
        for iu in range(u_segs):
            f = bm_c.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            f.material_index = 0
            f.loops[0][uv].uv = (iu / u_segs * 2.0, iv / v_segs * 2.0)
            f.loops[1][uv].uv = ((iu + 1) / u_segs * 2.0, iv / v_segs * 2.0)
            f.loops[2][uv].uv = ((iu + 1) / u_segs * 2.0, (iv + 1) / v_segs * 2.0)
            f.loops[3][uv].uv = (iu / u_segs * 2.0, (iv + 1) / v_segs * 2.0)

    # Iconic tall asymmetric flared crimson & gold-trimmed high collar!
    c_grid = []
    for iv in range(10):
        tv = iv / 9.0
        row = []
        for iu in range(25):
            tu = iu / 24.0
            ang = math.pi * 0.5 + (tu - 0.5) * math.radians(240)
            # Peaks dramatically behind the head & sweeps sharply down toward chest clasp
            crest = math.sin(tu * math.pi) ** 0.75
            h_col = 0.08 + crest * 0.28 + (0.04 if tu > 0.55 and tu < 0.78 else 0.0)
            z = 0.22 + tv * h_col
            rr = 0.14 + tv * 0.13 * crest + tv * 0.03
            row.append(bm_c.verts.new((math.cos(ang) * rr, math.sin(ang) * rr + 0.02, z)))
        c_grid.append(row)
    for iv in range(9):
        for iu in range(24):
            f = bm_c.faces.new((c_grid[iv][iu], c_grid[iv][iu + 1], c_grid[iv + 1][iu + 1], c_grid[iv + 1][iu]))
            f.material_index = 1 if iv == 8 else 0  # gold-brass trim along top collar edge!
            f.loops[0][uv].uv = (iu / 24.0 * 1.5, iv / 9.0 * 0.6)
            f.loops[1][uv].uv = ((iu + 1) / 24.0 * 1.5, iv / 9.0 * 0.6)
            f.loops[2][uv].uv = ((iu + 1) / 24.0 * 1.5, (iv + 1) / 9.0 * 0.6)
            f.loops[3][uv].uv = (iu / 24.0 * 1.5, (iv + 1) / 9.0 * 0.6)

    # Ornate brass twin shoulder clasp
    C.add_box(bm_c, (-0.11, -0.14, 0.20), (0.08, 0.03, 0.045), rot=Euler((0, 0.18, 0.3)), mat_idx=1, bevel_w=0.006)
    C.add_box(bm_c, (0.11, -0.14, 0.20), (0.08, 0.03, 0.045), rot=Euler((0, -0.18, -0.3)), mat_idx=1, bevel_w=0.006)
    C.add_box(bm_c, (0.0, -0.155, 0.20), (0.16, 0.018, 0.022), mat_idx=1, bevel_w=0.004)

    # Give cloth real thickness via Solidify modifier!
    co = C.new_mesh_obj("Relic_Hero", bm_c, [mats["crimson_velvet"], mats["brass_bright"]], smooth=True, auto_smooth_deg=55)
    sol = co.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.014
    co.location = (0, 0, cz_floor + 1.06)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_vitrine_cloak.jpg", cam_pos=(1.2, -2.5, 1.85), cam_target=(0.0, 0.0, 1.38),
                         res=(540, 680), samples=28, lens=38.0, add_studio_lights=True)

    C.strip_preview_textures_and_export("vitrine_cloak.glb")


def build_vitrine_monolith():
    C.reset_scene()
    mats = C.get_materials()
    cz_floor = add_vitrine_shell(mats, width=0.84, base_h=1.08, glass_h=0.98)

    bm_b = bmesh.new()
    C.add_cyl(bm_b, (0, 0, cz_floor + 0.06), 0.24, 0.19, 0.12, segs=8, mat_idx=0)
    C.add_rect_ring(bm_b, (0, 0, cz_floor + 0.13), 0.16, 0.22, 0.022, segs=8, mat_idx=1)
    C.box_uv_bm(bm_b, scale=2.0)
    C.new_mesh_obj("Monolith_Bowl", bm_b, [mats["brass"], mats["brass_bright"]], smooth=False)

    bm_r = bmesh.new()
    # Faceted dark obsidian double-obelisk shard
    C.add_cyl(bm_r, (0, 0, 0.08), 0.12, 0.015, 0.36, segs=6, mat_idx=0)
    C.add_cyl(bm_r, (0, 0, -0.18), 0.012, 0.12, 0.18, segs=6, mat_idx=0)
    # Tilted glowing-gold engraved rune halo rings
    C.add_rect_ring(bm_r, (0, 0, 0.02), 0.22, 0.26, 0.016, segs=40, rot=Euler((0.65, 0.35, 0)), mat_idx=1)
    C.add_rect_ring(bm_r, (0, 0, 0.02), 0.17, 0.195, 0.012, segs=36, rot=Euler((-0.75, 0.55, 0.4)), mat_idx=2)
    C.box_uv_bm(bm_r, scale=3.0)
    ro = C.new_mesh_obj("Relic_Hero", bm_r, [mats["obsidian"], mats["brass_bright"], mats["amber_orb"]], smooth=False)
    ro.location = (0, 0, cz_floor + 0.50)
    C.strip_preview_textures_and_export("vitrine_monolith.glb")


def build_lectern(render=False):
    C.reset_scene()
    mats = C.get_materials()
    bm = bmesh.new()
    # Stepped octagonal base + turned walnut pillar + brass eagle/scrollwork desk
    prof = [
        (0.32, 0.0), (0.34, 0.04), (0.26, 0.09), (0.12, 0.16),
        (0.085, 0.32), (0.11, 0.52), (0.075, 0.72), (0.095, 0.92),
        (0.15, 1.02), (0.10, 1.08),
    ]
    C.add_lathe(bm, prof, segs=16, mat_idx=0)
    C.add_rect_ring(bm, (0, 0, 0.52), 0.10, 0.135, 0.035, segs=24, mat_idx=2)
    C.add_rect_ring(bm, (0, 0, 0.10), 0.24, 0.29, 0.025, segs=16, mat_idx=2)
    # Tilted reading desk facing -Y
    tilt = Euler((math.radians(32), 0, 0))
    desk_c = Vector((0, -0.02, 1.18))
    C.add_box(bm, desk_c, (0.78, 0.52, 0.04), rot=tilt, mat_idx=1, bevel_w=0.01)
    lip = desk_c + tilt.to_matrix() @ Vector((0, -0.24, 0.035))
    C.add_box(bm, lip, (0.78, 0.04, 0.045), rot=tilt, mat_idx=2, bevel_w=0.008)
    C.box_uv_bm(bm, scale=1.6)
    C.new_mesh_obj("Lectern_Stand", bm, [mats["walnut"], mats["walnut_dark"], mats["brass"]], smooth=True)

    # Open curved illuminated ancient grimoire resting on the tilted desk!
    bm_bk = bmesh.new()
    # Leather cover boards underneath pages
    C.add_box(bm_bk, desk_c + tilt.to_matrix() @ Vector((0, 0.0, 0.032)), (0.68, 0.44, 0.018), rot=tilt, mat_idx=0, bevel_w=0.004)
    # Thick arched page block
    C.add_box(bm_bk, desk_c + tilt.to_matrix() @ Vector((-0.155, 0.0, 0.056)), (0.31, 0.41, 0.042), rot=tilt, mat_idx=1)
    C.add_box(bm_bk, desk_c + tilt.to_matrix() @ Vector((0.155, 0.0, 0.056)), (0.31, 0.41, 0.042), rot=tilt, mat_idx=1)
    C.box_uv_bm(bm_bk, scale=2.0)
    C.new_mesh_obj("Grimoire_Body", bm_bk, [mats["crimson_velvet"], mats["book_pages"]], smooth=False)

    # Curved double-arch open spread mesh with exact UVs -> grimoire_page.jpg
    bm_pg = bmesh.new()
    uv = bm_pg.loops.layers.uv.verify()
    nx, ny = 24, 8
    grid = []
    rm = tilt.to_matrix()
    for iy in range(ny + 1):
        ty = iy / ny
        row = []
        for ix in range(nx + 1):
            tx = ix / nx
            lx = (tx - 0.5) * 0.62
            ly = (ty - 0.5) * 0.40
            # Gentle realistic book-page arch peaking at tx=0.25 and tx=0.75, dipping in gutter tx=0.5!
            side_t = abs(tx - 0.5) * 2.0
            arch = math.sin(side_t * math.pi) * 0.038 + side_t * 0.012
            p = desk_c + rm @ Vector((lx, ly, 0.072 + arch))
            row.append(bm_pg.verts.new(p))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            f = bm_pg.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.loops[0][uv].uv = (ix / nx, iy / ny)
            f.loops[1][uv].uv = ((ix + 1) / nx, iy / ny)
            f.loops[2][uv].uv = ((ix + 1) / nx, (iy + 1) / ny)
            f.loops[3][uv].uv = (ix / nx, (iy + 1) / ny)
    C.new_mesh_obj("Grimoire_Pages", bm_pg, [mats["grimoire_page"]], smooth=True)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_lectern.jpg", cam_pos=(0.65, -1.25, 1.85), cam_target=(0.0, 0.0, 1.15),
                         res=(560, 560), samples=24, lens=38.0, add_studio_lights=True)

    C.strip_preview_textures_and_export("lectern.glb")


def build_candle_and_misc():
    # 1. Sculpted melted wax taper candle (for instancing 36 floating candles)
    C.reset_scene()
    mats = C.get_materials()
    bm = bmesh.new()
    prof = [
        (0.038, 0.0), (0.042, 0.05), (0.040, 0.18), (0.043, 0.28),
        (0.046, 0.36), (0.041, 0.39), (0.022, 0.375), (0.008, 0.37),
    ]
    C.add_lathe(bm, prof, segs=18, mat_idx=0)
    # 3 tiny wax drips running down the side
    for ang, dz, dh in ((0.4, 0.31, 0.12), (2.3, 0.33, 0.08), (4.5, 0.29, 0.15)):
        C.add_cyl(bm, (math.cos(ang) * 0.042, math.sin(ang) * 0.042, dz), 0.009, 0.006, dh, segs=8, mat_idx=0)
    # Blackened wick
    C.add_cyl(bm, (0, 0, 0.395), 0.003, 0.002, 0.035, segs=6, mat_idx=1)
    C.box_uv_bm(bm, scale=4.0)
    C.new_mesh_obj("Candle", bm, [mats["wax"], mats["iron"]], smooth=True)
    C.strip_preview_textures_and_export("candle.glb")

    # 2. Organic floor stack of 6 heavy leather tomes (matching preview detail!)
    C.reset_scene()
    mats = C.get_materials()
    bm_s = bmesh.new()
    bm_p = bmesh.new()
    uv_s = bm_s.loops.layers.uv.verify()
    rng = random.Random(55)
    z = 0.0
    specs = [(0.34, 0.26, 0.068, 0.0), (0.31, 0.24, 0.056, 0.18), (0.30, 0.23, 0.062, -0.14),
             (0.27, 0.21, 0.052, 0.28), (0.25, 0.20, 0.048, -0.22), (0.22, 0.18, 0.044, 0.10)]
    for i, (bw, bd, bh, rz) in enumerate(specs):
        rot = Euler((0, 0, rz)).to_matrix().to_4x4()
        xf = Matrix.Translation((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), z + bh * 0.5)) @ rot
        u0 = (i * 2 % 16 + 0.05) / 16.0
        u1 = (i * 2 % 16 + 0.95) / 16.0
        ret = bmesh.ops.create_cube(bm_s, size=1.0, matrix=xf @ Matrix.Diagonal((bw, bd, bh, 1.0)))
        vs = set(ret["verts"])
        for f in bm_s.faces:
            if all(v in vs for v in f.verts):
                for lp in f.loops:
                    lc = xf.inverted() @ lp.vert.co
                    lp[uv_s].uv = (u0 + (lc.z / bh + 0.5) * (u1 - u0), lc.x / bw + 0.5)
        bmesh.ops.create_cube(bm_p, size=1.0, matrix=xf @ Matrix.Translation((0.008, 0.008, 0)) @ Matrix.Diagonal((bw - 0.014, bd - 0.014, bh - 0.016, 1.0)))
        z += bh + 0.001
    C.box_uv_bm(bm_p, scale=2.0)
    C.new_mesh_obj("BookStack_Covers", bm_s, [mats["book_spines"]], smooth=False)
    C.new_mesh_obj("BookStack_Pages", bm_p, [mats["book_pages"]], smooth=False)
    C.strip_preview_textures_and_export("book_stack.glb")

    # 3. Pilaster-mounted ornate brass & wrought-iron twin-candle wall sconce
    C.reset_scene()
    mats = C.get_materials()
    bm = bmesh.new()
    # Decorative backplate on Y=0 facing -Y
    C.add_cyl(bm, (0, -0.015, 0), 0.09, 0.075, 0.03, segs=12, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=0)
    C.add_box(bm, (0, -0.018, 0), (0.09, 0.025, 0.34), mat_idx=1, bevel_w=0.008)
    for sx in (-1, 1):
        pts = [Vector((0, -0.03, -0.02)), Vector((sx * 0.08, -0.16, -0.06)),
               Vector((sx * 0.16, -0.24, 0.02)), Vector((sx * 0.16, -0.24, 0.08))]
        C.add_swept_profile(bm, pts, [(-0.009, -0.009), (0.009, -0.009), (0.009, 0.009), (-0.009, 0.009)], mat_idx=0)
        C.add_cyl(bm, (sx * 0.16, -0.24, 0.085), 0.048, 0.030, 0.025, segs=14, mat_idx=1)  # drip bobeche
        C.add_cyl(bm, (sx * 0.16, -0.24, 0.18), 0.020, 0.018, 0.18, segs=12, mat_idx=2)    # wax taper
    C.box_uv_bm(bm, scale=3.0)
    C.new_mesh_obj("WallSconce", bm, [mats["iron"], mats["brass"], mats["wax"]], smooth=True)
    C.strip_preview_textures_and_export("sconce.glb")


def main():
    build_armillary(render=True)
    build_globe_stand()
    build_vitrine_eye(render=True)
    build_vitrine_orrery()
    build_vitrine_cloak(render=True)
    build_vitrine_monolith()
    build_lectern(render=True)
    build_candle_and_misc()


if __name__ == "__main__":
    main()
