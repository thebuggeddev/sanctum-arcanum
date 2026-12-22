"""Builds seal_window.glb: iconic ornate circular Sanctum rose/seal window centered at origin facing -Y."""
import math
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def add_arc_bar(bm, cx, cz, r, a0, a1, width, depth, segs=32, y_off=0.0, mat_idx=0):
    pts = []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * (i / segs)
        pts.append(Vector((cx + math.cos(a) * r, y_off, cz + math.sin(a) * r)))
    hw, hd = width * 0.5, depth * 0.5
    b = min(hw, hd) * 0.25
    prof = [
        (-hw + b, -hd), (hw - b, -hd),
        (hw, -hd + b), (hw, hd - b),
        (hw - b, hd), (-hw + b, hd),
        (-hw, hd - b), (-hw, -hd + b),
    ]
    C.add_swept_profile(bm, pts, prof, closed_path=False, up_hint=Vector((0, 1, 0)), mat_idx=mat_idx)


def main():
    C.reset_scene()
    mats = C.get_materials()
    C.link_stained_glass_emission()

    bm = bmesh.new()
    R = C.WINDOW_R  # 1.88 m
    rot_x = Euler((math.pi * 0.5, 0, 0), "XYZ")

    # 1. Deep stepped outer molded dark-walnut circular frame (mat 0 = walnut_dark, 1 = walnut, 2 = brass)
    C.add_rect_ring(bm, (0, 0.0, 0), R - 0.14, R + 0.16, 0.34, segs=72, rot=rot_x, mat_idx=0, bevel_inset=0.025)
    C.add_rect_ring(bm, (0, -0.14, 0), R - 0.06, R + 0.22, 0.14, segs=72, rot=rot_x, mat_idx=1, bevel_inset=0.02)
    C.add_rect_ring(bm, (0, -0.19, 0), R - 0.12, R - 0.04, 0.06, segs=72, rot=rot_x, mat_idx=2, bevel_inset=0.008)

    # 2. Inner concentric wooden & brass tracery rings
    R_in = R - 0.14  # 1.74 m
    C.add_rect_ring(bm, (0, -0.02, 0), R_in * 0.87, R_in * 0.91, 0.11, segs=64, rot=rot_x, mat_idx=0, bevel_inset=0.008)
    C.add_rect_ring(bm, (0, -0.03, 0), R_in * 0.60, R_in * 0.63, 0.075, segs=56, rot=rot_x, mat_idx=2, bevel_inset=0.006)
    C.add_rect_ring(bm, (0, -0.04, 0), R_in * 0.34, R_in * 0.37, 0.065, segs=48, rot=rot_x, mat_idx=2, bevel_inset=0.005)
    C.add_rect_ring(bm, (0, -0.045, 0), R_in * 0.17, R_in * 0.20, 0.07, segs=36, rot=rot_x, mat_idx=2, bevel_inset=0.005)

    # 3. Signature 4-pointed concave sweeping astroid/seal arcs (inspired by the iconic Sanctum rose window!)
    # Four large arcs whose centers sit near the 4 diagonal corners at distance D from origin
    D = R_in * 1.18
    arc_r = D - R_in * 0.18
    for k in range(4):
        ang = math.pi * 0.25 + k * math.pi * 0.5
        cx, cz = math.cos(ang) * D, math.sin(ang) * D
        # Clip arc strictly inside R_in * 0.99 using exact circle-circle intersection
        # cos(da) = (D^2 + arc_r^2 - R_in^2) / (2 * D * arc_r)
        cos_da = max(-1.0, min(1.0, (D * D + arc_r * arc_r - (R_in * 0.99) ** 2) / (2.0 * D * arc_r)))
        da = math.acos(cos_da)
        base_a = ang + math.pi
        add_arc_bar(bm, cx, cz, arc_r, base_a - da, base_a + da, width=0.088, depth=0.14, segs=40, y_off=-0.02, mat_idx=0)
        # Parallel inner brass highlight bead flanking each thick arc!
        add_arc_bar(bm, cx, cz, arc_r + 0.055, base_a - da * 0.96, base_a + da * 0.96, width=0.026, depth=0.09, segs=36, y_off=-0.035, mat_idx=2)
        add_arc_bar(bm, cx, cz, arc_r - 0.055, base_a - da * 0.98, base_a + da * 0.98, width=0.026, depth=0.09, segs=36, y_off=-0.035, mat_idx=2)

    # 4. Secondary rotated thinner 4-petal sweeping arcs (rotated 45 deg for intricate cathedral star look!)
    D2 = R_in * 1.32
    arc_r2 = D2 - R_in * 0.34
    for k in range(4):
        ang = k * math.pi * 0.5
        cx, cz = math.cos(ang) * D2, math.sin(ang) * D2
        cos_da = max(-1.0, min(1.0, (D2 * D2 + arc_r2 * arc_r2 - (R_in * 0.89) ** 2) / (2.0 * D2 * arc_r2)))
        da = math.acos(cos_da)
        base_a = ang + math.pi
        add_arc_bar(bm, cx, cz, arc_r2, base_a - da, base_a + da, width=0.042, depth=0.09, segs=32, y_off=-0.015, mat_idx=2)

    # 5. Intersecting central double-arc eye/vesica spokes (8 cardinal/diagonal radial mullions)
    for k in range(8):
        ang = k * math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        r0 = R_in * 0.19
        r1 = R_in * (0.99 if k % 2 == 0 else 0.89)
        mid_r = (r0 + r1) * 0.5
        rot = Euler((0, -ang + math.pi * 0.5, 0), "XYZ")
        w = 0.048 if k % 2 == 0 else 0.028
        C.add_box(bm, (ca * mid_r, -0.02, sa * mid_r), (w, 0.095, r1 - r0), rot=rot, mat_idx=0 if k % 2 == 0 else 2, bevel_w=0.005)

    # 6. Outer border delicate trefoil/rosette medallion rings tucked between 0.89 and 0.99 R_in
    for k in range(16):
        ang = k * math.pi / 8.0 + math.pi / 16.0
        rm = R_in * 0.945
        C.add_rect_ring(bm, (math.cos(ang) * rm, -0.025, math.sin(ang) * rm),
                        0.048, 0.068, 0.07, segs=18, rot=rot_x, mat_idx=2, bevel_inset=0.004)
        # Small radial strut between rosettes
        ang2 = k * math.pi / 8.0
        C.add_box(bm, (math.cos(ang2) * rm, -0.02, math.sin(ang2) * rm),
                  (0.024, 0.07, R_in * 0.11), rot=Euler((0, -ang2 + math.pi * 0.5, 0)), mat_idx=2)

    # 7. Decorative brass boss studs around outer frame
    for k in range(12):
        ang = k * math.pi / 6.0
        rb = R + 0.08
        C.add_cyl(bm, (math.cos(ang) * rb, -0.215, math.sin(ang) * rb), 0.042, 0.028, 0.03,
                  segs=14, rot=rot_x, mat_idx=2)

    C.box_uv_bm(bm, scale=0.8)
    C.new_mesh_obj("SealWindow_Frame", bm, [mats["walnut_dark"], mats["walnut"], mats["brass"]], smooth=True, auto_smooth_deg=35)

    # 8. Separate planar circular stained-glass disc slightly behind lattice (y = +0.06)
    bm_g = bmesh.new()
    segs = 64
    vc = bm_g.verts.new((0, 0.06, 0))
    ring = [bm_g.verts.new((math.cos(2 * math.pi * i / segs) * (R_in + 0.03),
                            0.06,
                            math.sin(2 * math.pi * i / segs) * (R_in + 0.03))) for i in range(segs)]
    uv = bm_g.loops.layers.uv.verify()
    for i in range(segs):
        inext = (i + 1) % segs
        f = bm_g.faces.new((vc, ring[inext], ring[i]))
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / (R_in * 2.0) + 0.5, lp.vert.co.z / (R_in * 2.0) + 0.5)
    C.new_mesh_obj("SealWindow_Glass", bm_g, [mats["stained_glass"]], smooth=False)

    if "--no-render" not in sys.argv:
        C.render_preview("preview_seal_window.jpg", cam_pos=(0.9, -4.8, 0.2), cam_target=(0.0, 0.0, 0.0),
                         res=(640, 640), samples=24, lens=35.0, add_studio_lights=True)

    C.strip_preview_textures_and_export("seal_window.glb")


if __name__ == "__main__":
    main()
