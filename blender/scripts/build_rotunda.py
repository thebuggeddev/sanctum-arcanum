"""Builds rotunda.glb: 10-bay circular wooden dome rotunda, inlaid parquet floor, pilasters, rafters, purlins, oculus, and arched window alcove."""
import math
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler
import common as C


def dome_curve(t, r0=C.R_PILASTER, z0=C.H_PILASTER, r1=C.R_OCULUS, z1=C.H_APEX):
    """Graceful sweeping elliptical rib profile from springline (t=0) to oculus (t=1)."""
    ang = t * (math.pi * 0.5)
    # Slightly loftier pointed dome shape matching the Sanctum preview
    r = r1 + (r0 - r1) * (math.cos(ang) ** 0.92)
    z = z0 + (z1 - z0) * (math.sin(ang) ** 0.88)
    return r, z


def build_floor(mats):
    bm = bmesh.new()
    segs = 60
    R_OUT = C.R_WALL + 0.55
    R_RING_IN = 4.45
    R_RING_OUT = 4.92
    R_BRASS_IN = 4.38
    R_BRASS_OUT = 4.44
    R_BRASS2_IN = 4.93
    R_BRASS2_OUT = 4.98

    # Inner parquet disc (mat 0)
    add_disc(bm, 0.0, R_BRASS_IN, 0.0, segs, mat_idx=0)
    # Outer parquet ring (mat 0)
    add_disc(bm, R_BRASS2_OUT, R_OUT, 0.0, segs, mat_idx=0)
    # Dark walnut inlaid border band (mat 1)
    add_disc(bm, R_RING_IN, R_RING_OUT, 0.002, segs, mat_idx=1)
    # Crisp inlaid brass rings (mat 2)
    add_disc(bm, R_BRASS_IN, R_BRASS_OUT, 0.004, segs, mat_idx=2)
    add_disc(bm, R_BRASS2_IN, R_BRASS2_OUT, 0.004, segs, mat_idx=2)
    # Subtle inner brass compass ring (mat 2)
    add_disc(bm, 2.08, 2.12, 0.003, segs, mat_idx=2)
    # Recessed floor beneath window alcove
    C.add_box(bm, (0.0, C.R_WALL + 0.55, -0.02), (4.6, 1.8, 0.04), mat_idx=1)

    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        scale = 0.36 if f.material_index == 0 else 0.55
        for loop in f.loops:
            co = loop.vert.co
            if f.material_index == 1:
                ang = math.atan2(co.y, co.x)
                rad = math.hypot(co.x, co.y)
                loop[uv].uv = (ang * 3.2, (rad - R_RING_IN) * 2.2)
            else:
                loop[uv].uv = (co.x * scale, co.y * scale)

    return C.new_mesh_obj("Sanctum_Floor", bm, [mats["parquet"], mats["parquet_border"], mats["brass"]], smooth=False)


def add_disc(bm, r_in, r_out, z, segs, mat_idx=0):
    if r_in <= 1e-4:
        center = bm.verts.new((0, 0, z))
        ring = [bm.verts.new((math.cos(2 * math.pi * i / segs) * r_out,
                              math.sin(2 * math.pi * i / segs) * r_out, z)) for i in range(segs)]
        for i in range(segs):
            f = bm.faces.new((center, ring[i], ring[(i + 1) % segs]))
            f.material_index = mat_idx
    else:
        ri = [bm.verts.new((math.cos(2 * math.pi * i / segs) * r_in,
                            math.sin(2 * math.pi * i / segs) * r_in, z)) for i in range(segs)]
        ro = [bm.verts.new((math.cos(2 * math.pi * i / segs) * r_out,
                            math.sin(2 * math.pi * i / segs) * r_out, z)) for i in range(segs)]
        for i in range(segs):
            inext = (i + 1) % segs
            f = bm.faces.new((ri[i], ro[i], ro[inext], ri[inext]))
            f.material_index = mat_idx


def build_pilasters_and_ribs(mats):
    bm = bmesh.new()
    # 10 pilasters placed at half-bay boundaries so Bay 0 is centered on +Y
    for k in range(C.N_BAYS):
        ang = C.bay_angle(k) + C.BAY_ANGLE * 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        rad_dir = Vector((ca, sa, 0))
        tan_dir = Vector((sa, -ca, 0))
        rot_z = Euler((0, 0, ang - math.pi * 0.5), "XYZ")
        p_base = rad_dir * C.R_PILASTER

        # Pilaster plinth (stepped)
        C.add_box(bm, p_base + Vector((0, 0, 0.10)), (0.52, 0.50, 0.20), rot=rot_z, mat_idx=1, bevel_w=0.015)
        C.add_box(bm, p_base + Vector((0, 0, 0.34)), (0.44, 0.42, 0.28), rot=rot_z, mat_idx=1, bevel_w=0.012)
        C.add_box(bm, p_base + Vector((0, 0, 0.51)), (0.48, 0.46, 0.06), rot=rot_z, mat_idx=1, bevel_w=0.01)

        # Main vertical shaft
        C.add_box(bm, p_base + Vector((0, 0, 1.92)), (0.36, 0.38, 2.76), rot=rot_z, mat_idx=0, bevel_w=0.012)
        # Decorative raised recessed-panel stiles on inward face
        for sx in (-0.11, 0.11):
            C.add_box(bm, p_base + tan_dir * sx - rad_dir * 0.20 + Vector((0, 0, 1.92)),
                      (0.06, 0.04, 2.46), rot=rot_z, mat_idx=1, bevel_w=0.008)
        for sz in (0.72, 3.12):
            C.add_box(bm, p_base - rad_dir * 0.20 + Vector((0, 0, sz)),
                      (0.28, 0.04, 0.07), rot=rot_z, mat_idx=1, bevel_w=0.008)
        # Subtle brass collar ring near capital
        C.add_box(bm, p_base + Vector((0, 0, 3.27)), (0.40, 0.42, 0.04), rot=rot_z, mat_idx=2, bevel_w=0.005)

        # Stepped cornice capital
        C.add_box(bm, p_base + Vector((0, 0, 3.38)), (0.44, 0.46, 0.14), rot=rot_z, mat_idx=1, bevel_w=0.012)
        C.add_box(bm, p_base + Vector((0, 0, 3.55)), (0.54, 0.54, 0.16), rot=rot_z, mat_idx=1, bevel_w=0.015)

        # Sweeping curved dome rib arching from capital up to central oculus!
        steps = 22
        pts = []
        for s in range(steps + 1):
            t = s / steps
            r, z = dome_curve(t, C.R_PILASTER + 0.02, C.H_PILASTER - 0.05, C.R_OCULUS, C.H_APEX)
            pts.append(Vector((ca * r, sa * r, z)))
        # Beveled rectangular molded timber rib cross-section (u = tangential, v = radial/normal)
        prof = [
            (-0.14, -0.20), (0.14, -0.20),
            (0.16, -0.14), (0.16, 0.12),
            (0.11, 0.18), (-0.11, 0.18),
            (-0.16, 0.12), (-0.16, -0.14),
        ]
        # Sweep with tangent direction as up_hint so u aligns tangentially
        C.add_swept_profile(bm, pts, prof, closed_path=False, up_hint=rad_dir, mat_idx=0)
        # Wait: let's also add a dark underside molding spine along each rib for extra crisp depth
        prof_trim = [(-0.07, -0.22), (0.07, -0.22), (0.09, -0.17), (-0.09, -0.17)]
        C.add_swept_profile(bm, pts, prof_trim, closed_path=False, up_hint=rad_dir, mat_idx=1)

    # Central sculpted oculus compression ring & carved wooden boss medallion at apex
    C.add_rect_ring(bm, (0, 0, C.H_APEX - 0.02), C.R_OCULUS - 0.14, C.R_OCULUS + 0.18, 0.34, segs=40, mat_idx=1, bevel_inset=0.025)
    C.add_rect_ring(bm, (0, 0, C.H_APEX - 0.18), C.R_OCULUS - 0.08, C.R_OCULUS + 0.08, 0.06, segs=40, mat_idx=2, bevel_inset=0.008)
    # Recessed paneled boss cap
    C.add_cyl(bm, (0, 0, C.H_APEX + 0.12), C.R_OCULUS + 0.05, C.R_OCULUS + 0.05, 0.12, segs=32, mat_idx=1)
    C.add_cyl(bm, (0, 0, C.H_APEX - 0.05), 0.18, 0.06, 0.24, segs=20, mat_idx=2)

    # Horizontal curved purlin rings tying ribs together (skip Bay 0 below dormer height!)
    for t_ring in (0.34, 0.66):
        r, z = dome_curve(t_ring, C.R_PILASTER + 0.06, C.H_PILASTER, C.R_OCULUS, C.H_APEX)
        for k in range(C.N_BAYS):
            if k == 0 and t_ring < 0.55:
                continue  # Keep Bay 0 clear for soaring window dormer arch!
            a0 = C.bay_angle(k) + C.BAY_ANGLE * 0.5
            a1 = C.bay_angle(k) - C.BAY_ANGLE * 0.5
            p0 = Vector((math.cos(a0) * r, math.sin(a0) * r, z))
            p1 = Vector((math.cos(a1) * r, math.sin(a1) * r, z))
            mid = (p0 + p1) * 0.5
            length = (p1 - p0).length
            rot_z = Euler((0, 0, C.bay_angle(k) - math.pi * 0.5), "XYZ")
            C.add_box(bm, mid, (length, 0.20, 0.18), rot=rot_z, mat_idx=0, bevel_w=0.012)

    # Lower horizontal perimeter cornice beam at springline (skip Bay 0 for window arch!)
    for k in range(1, C.N_BAYS):
        a0 = C.bay_angle(k) + C.BAY_ANGLE * 0.5
        a1 = C.bay_angle(k) - C.BAY_ANGLE * 0.5
        r_c = C.R_PILASTER + 0.05
        p0 = Vector((math.cos(a0) * r_c, math.sin(a0) * r_c, C.H_PILASTER - 0.10))
        p1 = Vector((math.cos(a1) * r_c, math.sin(a1) * r_c, C.H_PILASTER - 0.10))
        mid = (p0 + p1) * 0.5
        length = (p1 - p0).length + 0.06
        rot_z = Euler((0, 0, C.bay_angle(k) - math.pi * 0.5), "XYZ")
        C.add_box(bm, mid, (length, 0.42, 0.28), rot=rot_z, mat_idx=1, bevel_w=0.015)
        C.add_box(bm, mid + Vector((0, 0, -0.18)), (length, 0.30, 0.10), rot=rot_z, mat_idx=0, bevel_w=0.01)

    C.box_uv_bm(bm, scale=0.45)
    return C.new_mesh_obj("Sanctum_Structure", bm, [mats["walnut"], mats["walnut_dark"], mats["brass"]], smooth=True, auto_smooth_deg=35)


def build_dome_shell_and_walls(mats):
    """Planked wood dome ceiling facets & outer perimeter wall panels (Bay 0 opened for arched window alcove)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    steps = 16

    for k in range(C.N_BAYS):
        a0 = C.bay_angle(k) + C.BAY_ANGLE * 0.5
        a1 = C.bay_angle(k) - C.BAY_ANGLE * 0.5
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)

        # Dome ceiling strips from springline to oculus (start higher on Bay 0 above arched dormer!)
        t_start = 0.46 if k == 0 else 0.0
        for s in range(steps):
            ta = t_start + (1.0 - t_start) * (s / steps)
            tb = t_start + (1.0 - t_start) * ((s + 1) / steps)
            ra, za = dome_curve(ta, C.R_PILASTER + 0.14, C.H_PILASTER, C.R_OCULUS, C.H_APEX + 0.08)
            rb, zb = dome_curve(tb, C.R_PILASTER + 0.14, C.H_PILASTER, C.R_OCULUS, C.H_APEX + 0.08)
            v00 = bm.verts.new((c0 * ra, s0 * ra, za))
            v10 = bm.verts.new((c1 * ra, s1 * ra, za))
            v11 = bm.verts.new((c1 * rb, s1 * rb, zb))
            v01 = bm.verts.new((c0 * rb, s0 * rb, zb))
            # Face inward
            f = bm.faces.new((v00, v01, v11, v10))
            f.material_index = 0
            wa = math.hypot(c1 * ra - c0 * ra, s1 * ra - s0 * ra)
            wb = math.hypot(c1 * rb - c0 * rb, s1 * rb - s0 * rb)
            va = ta * 3.8
            vb = tb * 3.8
            f.loops[0][uv].uv = (-wa * 0.45, va)
            f.loops[1][uv].uv = (-wb * 0.45, vb)
            f.loops[2][uv].uv = (wb * 0.45, vb)
            f.loops[3][uv].uv = (wa * 0.45, va)

        # Vertical outer perimeter wall panel (skip Bay 0 — handled by deep window alcove)
        if k != 0:
            rw = C.R_WALL
            p00 = bm.verts.new((c0 * rw, s0 * rw, 0.0))
            p10 = bm.verts.new((c1 * rw, s1 * rw, 0.0))
            p11 = bm.verts.new((c1 * rw, s1 * rw, C.H_PILASTER + 0.15))
            p01 = bm.verts.new((c0 * rw, s0 * rw, C.H_PILASTER + 0.15))
            f = bm.faces.new((p00, p01, p11, p10))
            f.material_index = 0
            w = math.hypot(c1 * rw - c0 * rw, s1 * rw - s0 * rw)
            f.loops[0][uv].uv = (0, 0)
            f.loops[1][uv].uv = (0, C.H_PILASTER * 0.5)
            f.loops[2][uv].uv = (w * 0.5, C.H_PILASTER * 0.5)
            f.loops[3][uv].uv = (w * 0.5, 0)

    obj = C.new_mesh_obj("Sanctum_Shell", bm, [mats["planks"]], smooth=False)
    # Flip any outward-facing shell normals strictly inward toward room center (0, 0, 2.5)
    bm2 = bmesh.new()
    bm2.from_mesh(obj.data)
    center = Vector((0, 0, 2.5))
    for f in bm2.faces:
        if f.normal.dot(center - f.calc_center_median()) < 0:
            f.normal_flip()
    bm2.to_mesh(obj.data)
    bm2.free()
    obj.data.update()
    return obj


def build_window_alcove(mats):
    """Deep recessed arched dormer hood & built-in paneled window-seat bench for Bay 0 (+Y)."""
    bm = bmesh.new()
    bm_planks = bmesh.new()

    a0 = C.bay_angle(0) + C.BAY_ANGLE * 0.5
    half_w = abs(math.cos(a0) * C.R_PILASTER)  # ~2.10 m
    y_front = math.sin(a0) * C.R_PILASTER      # ~6.46 m
    y_back = C.WINDOW_Y + 0.08                 # ~7.63 m
    depth = y_back - y_front
    arch_r = half_w + 0.02
    arch_cz = C.WINDOW_Z + 0.35                # ~3.23 m so arch apex hits ~5.35 m!

    # Built-in wooden window seat bench along bottom (Z = 0..0.72)
    seat_h = 0.70
    seat_d = depth + 0.14
    seat_y = y_front + depth * 0.5 - 0.04
    C.add_box(bm, (0, seat_y, seat_h * 0.5), (half_w * 2.02, seat_d, seat_h), mat_idx=0, bevel_w=0.012)
    # Overhanging molded bench top slab
    C.add_box(bm, (0, seat_y - 0.05, seat_h + 0.04), (half_w * 2.08, seat_d + 0.12, 0.08), mat_idx=1, bevel_w=0.018)
    # 4 recessed paneled drawer fronts with brass pulls
    n_drawers = 4
    dw = (half_w * 1.88) / n_drawers
    for i in range(n_drawers):
        dx = -half_w * 0.94 + dw * (i + 0.5)
        fy = y_front - 0.10
        C.add_box(bm, (dx, fy, seat_h * 0.50), (dw - 0.10, 0.04, 0.42), mat_idx=1, bevel_w=0.01)
        # Brass pull bar / knob
        C.add_cyl(bm, (dx, fy - 0.035, seat_h * 0.50), 0.028, 0.022, 0.03, segs=16,
                  rot=Euler((math.pi * 0.5, 0, 0)), mat_idx=2)

    # Vertical paneled side jamb walls of the alcove (Z = seat_h .. arch_cz + 0.15)
    side_h = arch_cz - seat_h + 0.15
    for sx in (-1, 1):
        C.add_box(bm, (sx * (half_w + 0.14), y_front + depth * 0.5, seat_h + side_h * 0.5),
                  (0.28, depth + 0.42, side_h), mat_idx=0, bevel_w=0.01)
        # Overlapping inner front arch casing post sealing cleanly against pilasters
        C.add_box(bm, (sx * (half_w + 0.02), y_front - 0.10, seat_h + side_h * 0.5),
                  (0.18, 0.24, side_h), mat_idx=1, bevel_w=0.012)

    # Curved arched dormer barrel soffit (wood planks) & heavy molded front arch rib!
    arc_segs = 28
    uvp = bm_planks.loops.layers.uv.verify()
    arch_pts_front = []
    for i in range(arc_segs + 1):
        ang = math.pi * (i / arc_segs)
        x = math.cos(ang) * arch_r
        z = arch_cz + math.sin(ang) * (arch_r * 1.04)
        arch_pts_front.append(Vector((x, y_front - 0.06, z)))
        if i < arc_segs:
            ang2 = math.pi * ((i + 1) / arc_segs)
            x2 = math.cos(ang2) * arch_r
            z2 = arch_cz + math.sin(ang2) * (arch_r * 1.04)
            v0 = bm_planks.verts.new((x, y_front - 0.14, z))
            v1 = bm_planks.verts.new((x, y_back + 0.25, z))
            v2 = bm_planks.verts.new((x2, y_back + 0.25, z2))
            v3 = bm_planks.verts.new((x2, y_front - 0.14, z2))
            f = bm_planks.faces.new((v0, v1, v2, v3))
            u0 = i / arc_segs * 3.0
            u1 = (i + 1) / arc_segs * 3.0
            f.loops[0][uvp].uv = (u0, 0)
            f.loops[1][uvp].uv = (u0, depth * 0.8)
            f.loops[2][uvp].uv = (u1, depth * 0.8)
            f.loops[3][uvp].uv = (u1, 0)

    # Thick stepped molded front arch molding frame
    prof_arch = [
        (-0.18, -0.14), (0.16, -0.14),
        (0.18, -0.06), (0.18, 0.14),
        (0.08, 0.22), (-0.08, 0.22),
        (-0.18, 0.14), (-0.18, -0.06),
    ]
    C.add_swept_profile(bm, arch_pts_front, prof_arch, closed_path=False, up_hint=Vector((0, 1, 0)), mat_idx=1)

    # Spandrel back wall surrounding the circular window opening (so NO light leaks at the corners!)
    win_segs = 48
    for i in range(win_segs):
        a_1 = 2.0 * math.pi * i / win_segs
        a_2 = 2.0 * math.pi * (i + 1) / win_segs
        xi1, zi1 = math.cos(a_1) * (C.WINDOW_R - 0.04), C.WINDOW_Z + math.sin(a_1) * (C.WINDOW_R - 0.04)
        xi2, zi2 = math.cos(a_2) * (C.WINDOW_R - 0.04), C.WINDOW_Z + math.sin(a_2) * (C.WINDOW_R - 0.04)
        ro = 3.25
        xo1 = max(-half_w - 0.15, min(half_w + 0.15, math.cos(a_1) * ro))
        zo1 = max(seat_h - 0.05, min(arch_cz + arch_r * 1.08, C.WINDOW_Z + math.sin(a_1) * ro))
        xo2 = max(-half_w - 0.15, min(half_w + 0.15, math.cos(a_2) * ro))
        zo2 = max(seat_h - 0.05, min(arch_cz + arch_r * 1.08, C.WINDOW_Z + math.sin(a_2) * ro))
        v0 = bm.verts.new((xi1, y_back, zi1))
        v1 = bm.verts.new((xo1, y_back, zo1))
        v2 = bm.verts.new((xo2, y_back, zo2))
        v3 = bm.verts.new((xi2, y_back, zi2))
        try:
            f = bm.faces.new((v0, v1, v2, v3))
            f.material_index = 1
        except ValueError:
            pass

    # Cap gap above front arch molding up to dome shell at t_start=0.46 (using planks so it blends with dome)
    r_dom, z_dom = dome_curve(0.46, C.R_PILASTER + 0.14, C.H_PILASTER, C.R_OCULUS, C.H_APEX + 0.08)
    for i in range(arc_segs):
        ang1 = math.pi * (i / arc_segs)
        ang2 = math.pi * ((i + 1) / arc_segs)
        x1, z1 = math.cos(ang1) * (arch_r + 0.06), arch_cz + math.sin(ang1) * (arch_r * 1.04)
        x2, z2 = math.cos(ang2) * (arch_r + 0.06), arch_cz + math.sin(ang2) * (arch_r * 1.04)
        v0 = bm_planks.verts.new((x1, y_front - 0.02, z1))
        v1 = bm_planks.verts.new((x2, y_front - 0.02, z2))
        v2 = bm_planks.verts.new((x2 * 0.90, y_front - 1.18, z_dom + 0.12))
        v3 = bm_planks.verts.new((x1 * 0.90, y_front - 1.18, z_dom + 0.12))
        f = bm_planks.faces.new((v0, v1, v2, v3))
        f.loops[0][uvp].uv = (x1 * 0.45, z1 * 0.45)
        f.loops[1][uvp].uv = (x2 * 0.45, z2 * 0.45)
        f.loops[2][uvp].uv = (x2 * 0.40, z_dom * 0.45)
        f.loops[3][uvp].uv = (x1 * 0.40, z_dom * 0.45)

    # Side cheek walls tucked cleanly behind front arch & dome ribs to seal light leaks
    for sx in (-1, 1):
        C.add_box(bm, (sx * (half_w + 0.14), y_front + 0.68, arch_cz + 1.05), (0.26, 1.12, 2.35), mat_idx=1)

    C.box_uv_bm(bm, scale=0.5)
    o_trim = C.new_mesh_obj("Sanctum_WindowAlcove", bm, [mats["walnut"], mats["walnut_dark"], mats["brass"]], smooth=True, auto_smooth_deg=35)
    # Force all soffit normals strictly inward toward alcove center so no dark backface slots show
    alc_c = Vector((0, y_front + 0.5, C.WINDOW_Z))
    for f in bm_planks.faces:
        f.normal_update()
        if f.normal.dot(alc_c - f.calc_center_median()) < 0:
            f.normal_flip()
    o_soffit = C.new_mesh_obj("Sanctum_WindowSoffit", bm_planks, [mats["planks"]], smooth=True, auto_smooth_deg=45)
    return [o_trim, o_soffit]


def main():
    C.reset_scene()
    mats = C.get_materials()
    build_floor(mats)
    build_pilasters_and_ribs(mats)
    build_dome_shell_and_walls(mats)
    build_window_alcove(mats)

    # Interior preview render from player spawn looking straight toward window alcove
    if "--no-render" not in sys.argv:
        # Warm window light streaming in
        ld = bpy.data.lights.new("SunWin", "AREA")
        ld.shape = "DISK"
        ld.size = 3.2
        ld.energy = 1400.0
        ld.color = (1.0, 0.84, 0.56)
        lo = bpy.data.objects.new("SunWin", ld)
        bpy.context.collection.objects.link(lo)
        lo.location = (0, C.WINDOW_Y + 0.8, C.WINDOW_Z + 0.2)
        lo.rotation_euler = (Vector((0, -2, 0.8)) - lo.location).to_track_quat("-Z", "Y").to_euler()

        fd = bpy.data.lights.new("WarmFill", "POINT")
        fd.energy = 320.0
        fd.color = (1.0, 0.70, 0.35)
        fo = bpy.data.objects.new("WarmFill", fd)
        bpy.context.collection.objects.link(fo)
        fo.location = (-1.6, 2.2, 2.0)

        C.render_preview("preview_rotunda.jpg", cam_pos=(0.0, -4.6, 1.85), cam_target=(0.0, 6.8, 2.65),
                         res=(768, 432), samples=24, lens=20.0, add_studio_lights=False)
        bpy.data.objects.remove(lo, do_unlink=True)
        bpy.data.objects.remove(fo, do_unlink=True)

    C.strip_preview_textures_and_export("rotunda.glb")


if __name__ == "__main__":
    main()
