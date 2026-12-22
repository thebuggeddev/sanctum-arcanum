"""Builds bookshelf_a.glb, bookshelf_b.glb, and entrance_doors.glb (centered at local origin, facing -Y inward)."""
import math
import random
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def add_book(bm_spine, bm_pages, center, width, depth, height, spine_idx, tilt_y=0.0, rot_z=0.0):
    """
    Create a single detailed 3D leather-bound book (spine facing -Y, pages recessed inside +Y/top/bottom).
    width = thickness along X, depth = front-to-back along Y, height = Z.
    """
    rot = Euler((0.0, tilt_y, rot_z), "XYZ").to_matrix().to_4x4()
    xform = Matrix.Translation(center) @ rot

    # Outer cover shell (mapped to 1/16 column of book_spines_albedo.jpg)
    uv_s = bm_spine.loops.layers.uv.verify()
    u0 = (spine_idx + 0.04) / 16.0
    u1 = (spine_idx + 0.96) / 16.0

    def box_uv(bm, lx, ly, lz, sx, sy, sz, is_spine_box=True):
        m = xform @ Matrix.Translation((lx, ly, lz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        vset = set(ret["verts"])
        for f in bm.faces:
            if not all(v in vset for v in f.verts):
                continue
            f.material_index = 0
            if not is_spine_box:
                continue
            # Identify local face normal by transforming back
            ln = (rot.inverted().to_3x3() @ f.normal).normalized()
            for lp in f.loops:
                lc = xform.inverted() @ lp.vert.co
                nu = (lc.x / max(1e-4, sx)) + 0.5
                nv = (lc.z / max(1e-4, sz)) + 0.5
                if ln.y < -0.5:  # Visible front spine!
                    lp[uv_s].uv = (u0 + nu * (u1 - u0), nv)
                else:
                    # Board covers: sample solid leather tone near middle of the spine strip
                    lp[uv_s].uv = (u0 + 0.18 * (u1 - u0), 0.25 + nv * 0.15)

    # Spine + front/back overhanging cover boards
    board_t = max(0.004, width * 0.12)
    box_uv(bm_spine, 0.0, -depth * 0.5 + 0.006, 0.0, width, 0.014, height, True)
    box_uv(bm_spine, -width * 0.5 + board_t * 0.5, 0.0, 0.0, board_t, depth, height, True)
    box_uv(bm_spine, width * 0.5 - board_t * 0.5, 0.0, 0.0, board_t, depth, height, True)

    # Recessed cream page block
    pw = max(0.008, width - board_t * 1.9)
    pd = depth - 0.018
    ph = height - 0.016
    if pw > 0.005:
        box_uv(bm_pages, 0.0, 0.006, 0.0, pw, pd, ph, False)


def add_scroll(bm_parch, bm_brass, center, length=0.28, radius=0.022, rot=None):
    C.add_cyl(bm_parch, center, radius, radius, length, segs=12, rot=rot, mat_idx=0)
    C.add_cyl(bm_brass, center, radius + 0.003, radius + 0.003, 0.024, segs=12, rot=rot, mat_idx=0)


def build_bookshelf(glb_name, seed, render_name=None):
    C.reset_scene()
    mats = C.get_materials()
    rng = random.Random(seed)

    bm_wood = bmesh.new()
    bm_spine = bmesh.new()
    bm_pages = bmesh.new()
    bm_parch = bmesh.new()
    bm_brass = bmesh.new()

    W = 3.56   # Total width (fits cleanly inside 3.84 m bay between pilasters)
    H = 3.28   # Total height (tucks right under cornice at 3.45 m)
    D = 0.56   # Total depth (+Y is back against wall, -Y is open front)
    BASE_H = 0.78
    CROWN_Z = H - 0.24

    # 1. Outer cabinet carcass (back panel, base cabinet box, plinth, overhanging ledge)
    C.add_box(bm_wood, (0, D * 0.5 - 0.02, H * 0.5), (W, 0.04, H), mat_idx=1)  # dark back panel
    C.add_box(bm_wood, (0, 0.0, 0.06), (W + 0.08, D + 0.08, 0.12), mat_idx=1, bevel_w=0.012)  # plinth
    C.add_box(bm_wood, (0, 0.02, BASE_H * 0.5), (W, D, BASE_H), mat_idx=0, bevel_w=0.01)      # base cabinet
    C.add_box(bm_wood, (0, -0.02, BASE_H + 0.03), (W + 0.06, D + 0.08, 0.06), mat_idx=1, bevel_w=0.014)  # counter ledge

    # 3 recessed drawer/cabinet doors with brass knobs across base
    n_cols = 3
    col_w = (W - 0.28) / n_cols
    for c in range(n_cols):
        cx = -W * 0.5 + 0.14 + col_w * (c + 0.5)
        C.add_box(bm_wood, (cx, -D * 0.5 - 0.01, BASE_H * 0.52), (col_w - 0.10, 0.035, 0.44), mat_idx=1, bevel_w=0.01)
        C.add_cyl(bm_brass, (cx, -D * 0.5 - 0.038, BASE_H * 0.54), 0.024, 0.018, 0.026,
                  segs=14, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=0)

    # 2. Four vertical stiles/dividers with fluted front pilasters
    upper_h = CROWN_Z - (BASE_H + 0.06)
    upper_cz = BASE_H + 0.06 + upper_h * 0.5
    upper_d = D - 0.10
    for c in range(n_cols + 1):
        sx = -W * 0.5 + 0.08 + c * ((W - 0.16) / n_cols)
        sw = 0.14 if c in (0, n_cols) else 0.09
        C.add_box(bm_wood, (sx, 0.05, upper_cz), (sw, upper_d, upper_h), mat_idx=0, bevel_w=0.008)
        # Molded front face trim
        C.add_box(bm_wood, (sx, 0.05 - upper_d * 0.5 - 0.015, upper_cz), (sw + 0.02, 0.035, upper_h), mat_idx=1, bevel_w=0.007)

    # 3. Stepped carved crown cornice molding
    C.add_box(bm_wood, (0, 0.02, CROWN_Z + 0.05), (W + 0.04, upper_d + 0.08, 0.10), mat_idx=0, bevel_w=0.01)
    C.add_box(bm_wood, (0, -0.02, CROWN_Z + 0.14), (W + 0.12, upper_d + 0.16, 0.10), mat_idx=1, bevel_w=0.014)
    C.add_box(bm_wood, (0, -0.05, CROWN_Z + 0.22), (W + 0.18, upper_d + 0.22, 0.07), mat_idx=1, bevel_w=0.012)
    # Dentil blocks under crown
    for dx in [i * 0.12 for i in range(-14, 15)]:
        C.add_box(bm_wood, (dx, -upper_d * 0.5 - 0.02, CROWN_Z + 0.08), (0.045, 0.05, 0.055), mat_idx=1)

    # 4. Five horizontal shelf planks + dense varied real 3D leather-bound books & curios!
    n_shelves = 5
    shelf_step = upper_h / n_shelves
    shelf_zs = [BASE_H + 0.06 + i * shelf_step for i in range(n_shelves)]
    for sz in shelf_zs[1:]:
        C.add_box(bm_wood, (0, 0.05, sz), (W - 0.12, upper_d - 0.02, 0.036), mat_idx=0, bevel_w=0.006)
        C.add_box(bm_wood, (0, 0.05 - upper_d * 0.5, sz), (W - 0.12, 0.025, 0.044), mat_idx=1, bevel_w=0.005)

    inner_bay_w = (W - 0.16) / n_cols - 0.105
    front_y = 0.05 - upper_d * 0.5 + 0.04

    for c in range(n_cols):
        bay_cx = -W * 0.5 + 0.08 + (c + 0.5) * ((W - 0.16) / n_cols)
        x_min = bay_cx - inner_bay_w * 0.5 + 0.015
        x_max = bay_cx + inner_bay_w * 0.5 - 0.015

        for s_idx, sz in enumerate(shelf_zs):
            top_z = sz + 0.020
            max_bh = shelf_step - 0.065
            # Occasional curio compartment (horizontal stack + scrolls + mini brass armillary)
            curio_roll = rng.random()
            x = x_min
            if curio_roll < 0.16:
                # Left cluster of upright books
                end_left = bay_cx - rng.uniform(0.10, 0.22)
                while x < end_left - 0.03:
                    bw = rng.uniform(0.028, 0.062)
                    bh = rng.uniform(max_bh * 0.62, max_bh * 0.94)
                    bd = rng.uniform(0.20, 0.29)
                    if x + bw > end_left:
                        break
                    add_book(bm_spine, bm_pages, (x + bw * 0.5, front_y + bd * 0.5 + rng.uniform(0, 0.045), top_z + bh * 0.5),
                             bw, bd, bh, rng.randrange(16), tilt_y=rng.uniform(-0.025, 0.025))
                    x += bw + rng.uniform(0.002, 0.005)
                # Mini brass sphere/orb or scrolls in center gap
                if rng.random() < 0.55:
                    gx = bay_cx + rng.uniform(-0.02, 0.04)
                    gy = front_y + 0.16
                    C.add_cyl(bm_brass, (gx, gy, top_z + 0.02), 0.055, 0.035, 0.04, segs=14)
                    C.add_cyl(bm_brass, (gx, gy, top_z + 0.08), 0.012, 0.010, 0.10, segs=10)
                    C.add_torus(bm_brass, (gx, gy, top_z + 0.17), 0.075, 0.008, 20, 8, rot=Euler((0.4, 0.5, 0)))
                    C.add_torus(bm_brass, (gx, gy, top_z + 0.17), 0.062, 0.007, 20, 8, rot=Euler((1.3, -0.3, 0.7)))
                else:
                    for k in range(3):
                        add_scroll(bm_parch, bm_brass,
                                   (bay_cx + (k - 1) * 0.048, front_y + 0.17, top_z + 0.025 + (0.032 if k == 1 else 0.0)),
                                   length=0.25, radius=0.020, rot=Euler((math.pi * 0.5, 0, rng.uniform(-0.18, 0.18))))
                # Right leaning cluster
                x = bay_cx + rng.uniform(0.14, 0.24)
            elif curio_roll < 0.34:
                # Start with a neat horizontal stack of 3-4 flat tomes
                hz = top_z
                sw_stack = rng.uniform(0.24, 0.31)
                for k in range(rng.randint(3, 5)):
                    bt = rng.uniform(0.032, 0.052)
                    bd = rng.uniform(0.19, 0.26)
                    bh = sw_stack - k * 0.015
                    add_book(bm_spine, bm_pages,
                             (x + bh * 0.5 + 0.01, front_y + bd * 0.5 + rng.uniform(0, 0.03), hz + bt * 0.5),
                             bt, bd, bh, rng.randrange(16), tilt_y=math.pi * 0.5, rot_z=rng.uniform(-0.08, 0.08))
                    hz += bt + 0.002
                x += sw_stack + 0.045

            # Fill remaining span with varied upright books (with occasional leaning book & tiny gap)
            while x < x_max - 0.032:
                if rng.random() < 0.06 and x > x_min + 0.18 and x < x_max - 0.22:
                    x += rng.uniform(0.04, 0.10)
                    continue
                bw = rng.uniform(0.026, 0.068)
                if x + bw > x_max:
                    break
                bh = rng.uniform(max_bh * 0.60, max_bh * 0.95)
                bd = rng.uniform(0.20, 0.30)
                # Slightly tilt last book of a run
                tilt = rng.uniform(-0.02, 0.02)
                if x + bw > x_max - 0.08 and rng.random() < 0.45:
                    tilt = rng.uniform(-0.14, -0.06)
                y_pos = front_y + bd * 0.5 + rng.uniform(0.0, 0.055)
                add_book(bm_spine, bm_pages, (x + bw * 0.5, y_pos, top_z + bh * 0.5),
                         bw, bd, bh, rng.randrange(16), tilt_y=tilt)
                x += bw + rng.uniform(0.0015, 0.0045)

    C.box_uv_bm(bm_wood, scale=0.6)
    C.box_uv_bm(bm_pages, scale=2.0)
    C.box_uv_bm(bm_parch, scale=2.0)
    C.box_uv_bm(bm_brass, scale=2.5)

    C.new_mesh_obj("Bookshelf_Frame", bm_wood, [mats["walnut"], mats["walnut_dark"]], smooth=True, auto_smooth_deg=32)
    C.new_mesh_obj("Bookshelf_Spines", bm_spine, [mats["book_spines"]], smooth=False)
    C.new_mesh_obj("Bookshelf_Pages", bm_pages, [mats["book_pages"]], smooth=False)
    C.new_mesh_obj("Bookshelf_Scrolls", bm_parch, [mats["parchment"]], smooth=True)
    C.new_mesh_obj("Bookshelf_Brass", bm_brass, [mats["brass"]], smooth=True)

    if render_name and "--no-render" not in sys.argv:
        C.render_preview(render_name, cam_pos=(1.35, -3.9, 1.85), cam_target=(0.0, 0.0, 1.65),
                         res=(640, 640), samples=24, lens=32.0, add_studio_lights=True)

    C.strip_preview_textures_and_export(glb_name)


def build_entrance_doors(render_name=None):
    """Grand carved arched mahogany double doors with brass knockers & stained-glass fanlight transom (Bay 5)."""
    C.reset_scene()
    mats = C.get_materials()
    C.link_stained_glass_emission()

    bm = bmesh.new()
    W = 3.56
    H = 3.36
    DOOR_W = 2.08
    DOOR_H = 2.52

    # Flanking dark mahogany paneled surround walls filling the bay cleanly
    side_w = (W - DOOR_W) * 0.5
    for sx in (-1, 1):
        px = sx * (DOOR_W * 0.5 + side_w * 0.5)
        C.add_box(bm, (px, 0.08, H * 0.5), (side_w, 0.22, H), mat_idx=0, bevel_w=0.01)
        # Tall recessed wainscot & upper panel trim
        for pz, ph in ((0.62, 0.78), (1.92, 1.38), (2.98, 0.42)):
            C.add_box(bm, (px, -0.04, pz), (side_w - 0.20, 0.05, ph), mat_idx=1, bevel_w=0.012)
        # Flanking carved door jamb pilasters
        jx = sx * (DOOR_W * 0.5 + 0.09)
        C.add_box(bm, (jx, -0.06, H * 0.5), (0.18, 0.26, H), mat_idx=1, bevel_w=0.015)

    # Heavy entablature lintel above doors
    C.add_box(bm, (0, -0.08, DOOR_H + 0.08), (W + 0.08, 0.30, 0.16), mat_idx=1, bevel_w=0.015)
    C.add_box(bm, (0, -0.10, H - 0.08), (W + 0.16, 0.34, 0.16), mat_idx=1, bevel_w=0.015)
    # Stone/dark-wood threshold plinth
    C.add_box(bm, (0, -0.06, 0.04), (DOOR_W + 0.36, 0.38, 0.08), mat_idx=1, bevel_w=0.012)

    # Twin carved paneled mahogany double door leaves
    leaf_w = DOOR_W * 0.5 - 0.02
    for sx in (-1, 1):
        lx = sx * (leaf_w * 0.5 + 0.01)
        C.add_box(bm, (lx, 0.02, DOOR_H * 0.5 + 0.04), (leaf_w, 0.10, DOOR_H - 0.08), mat_idx=0, bevel_w=0.01)
        # 3 vertical carved raised panels per leaf
        for pz, ph in ((0.54, 0.56), (1.36, 0.68), (2.06, 0.44)):
            C.add_box(bm, (lx, -0.04, pz), (leaf_w - 0.24, 0.045, ph), mat_idx=1, bevel_w=0.014)
            C.add_box(bm, (lx, -0.062, pz), (leaf_w - 0.36, 0.02, ph - 0.12), mat_idx=0, bevel_w=0.008)
        # Brass ring knocker & decorative escutcheon plate
        kx = sx * 0.22
        kz = 1.28
        C.add_cyl(bm, (kx, -0.055, kz), 0.095, 0.075, 0.03, segs=20, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=2)
        C.add_torus(bm, (kx, -0.085, kz - 0.06), 0.085, 0.014, 24, 10, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=2)
        # Brass handle pull
        C.add_box(bm, (sx * 0.08, -0.075, 1.02), (0.026, 0.045, 0.22), mat_idx=2, bevel_w=0.005)
        # Heavy decorative iron/brass strap hinges
        for hz in (0.42, 1.28, 2.12):
            C.add_box(bm, (sx * (leaf_w - 0.14), -0.048, hz), (0.28, 0.022, 0.055), mat_idx=3, bevel_w=0.004)

    # Center meeting astragal strip with brass studs
    C.add_box(bm, (0, -0.04, DOOR_H * 0.5 + 0.04), (0.06, 0.06, DOOR_H - 0.08), mat_idx=1, bevel_w=0.008)
    for sz in [0.35 + i * 0.32 for i in range(7)]:
        C.add_cyl(bm, (0, -0.075, sz), 0.018, 0.010, 0.018, segs=12, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=2)

    # Upper arched transom surround & glowing geometric brass mullions
    tr_z = DOOR_H + 0.16
    tr_h = H - 0.16 - tr_z
    tr_cz = tr_z + tr_h * 0.5
    C.add_box(bm, (0, -0.02, tr_cz), (0.045, 0.08, tr_h), mat_idx=2)
    for sx in (-1, 1):
        for k in (1, 2):
            C.add_box(bm, (sx * k * 0.34, -0.02, tr_cz), (0.032, 0.07, tr_h), mat_idx=2)
    C.add_box(bm, (0, -0.02, tr_cz), (DOOR_W, 0.07, 0.035), mat_idx=2)
    C.add_rect_ring(bm, (0, -0.03, tr_cz), tr_h * 0.30, tr_h * 0.39, 0.06, segs=28, rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=2)

    C.box_uv_bm(bm, scale=0.6)
    C.new_mesh_obj("EntranceDoors_Frame", bm, [mats["walnut"], mats["walnut_dark"], mats["brass"], mats["iron"]], smooth=True, auto_smooth_deg=35)

    # Transom stained glass panel
    bm_g = bmesh.new()
    v0 = bm_g.verts.new((-DOOR_W * 0.5, 0.04, tr_z))
    v1 = bm_g.verts.new((DOOR_W * 0.5, 0.04, tr_z))
    v2 = bm_g.verts.new((DOOR_W * 0.5, 0.04, tr_z + tr_h))
    v3 = bm_g.verts.new((-DOOR_W * 0.5, 0.04, tr_z + tr_h))
    f = bm_g.faces.new((v0, v3, v2, v1))
    uv = bm_g.loops.layers.uv.verify()
    f.loops[0][uv].uv = (0, 0.25)
    f.loops[1][uv].uv = (0, 0.75)
    f.loops[2][uv].uv = (1, 0.75)
    f.loops[3][uv].uv = (1, 0.25)
    C.new_mesh_obj("EntranceDoors_Glass", bm_g, [mats["stained_glass"]], smooth=False)

    if render_name and "--no-render" not in sys.argv:
        C.render_preview(render_name, cam_pos=(1.1, -4.1, 1.75), cam_target=(0.0, 0.0, 1.65),
                         res=(640, 640), samples=24, lens=30.0, add_studio_lights=True)

    C.strip_preview_textures_and_export("entrance_doors.glb")


def main():
    build_bookshelf("bookshelf_a.glb", seed=101, render_name="preview_bookshelf.jpg")
    build_bookshelf("bookshelf_b.glb", seed=202, render_name=None)
    build_entrance_doors(render_name="preview_doors.jpg")


if __name__ == "__main__":
    main()
