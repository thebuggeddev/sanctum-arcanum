"""
Builds Call of Duty (Shipment-inspired) Rainy Dusk Harbor Dockyard GLBs:
  - cod_container.glb  (true 3D trapezoidal corrugated 20ft ISO shipping container, corner castings, twin locking-bar cargo doors)
  - cod_crane.glb      (towering 22m lattice steel port gantry crane w/ cantilever boom, cab, hook cables & red beacon)
  - cod_floodlight.glb (11.5m tapered steel stadium floodlight tower w/ 6 glowing lamp heads)
  - cod_barrier.glb    (beveled concrete Jersey barrier)
  - cod_crate.glb      (framed weathered wooden shipping crate)
  - cod_barrel.glb     (ribbed rusted metal 55-gal fuel drum)
  - cod_pallet.glb     (wooden cargo pallet)
"""
import math
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def cod_mats():
    m = C.get_materials()
    m["paint"] = C.make_pbr_mat("Mat_ContainerPaint", (0.72, 0.72, 0.72, 1), 0.58, 0.44,
                                "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    m["steel"] = C.make_pbr_mat("Mat_SteelDark", (0.20, 0.22, 0.24, 1), 0.82, 0.42,
                                "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    m["concrete"] = C.make_pbr_mat("Mat_Concrete", (0.48, 0.50, 0.50, 1), 0.0, 0.84,
                                   "concrete_albedo.jpg", "concrete_normal.png", "concrete_roughness.jpg")
    m["wood"] = C.make_pbr_mat("Mat_Timber", (0.36, 0.26, 0.17, 1), 0.0, 0.80,
                               "mahogany_planks_albedo.jpg", "mahogany_planks_normal.png", "mahogany_planks_roughness.jpg")
    m["lamp_cool"] = C.make_pbr_mat("Mat_LampCool", (0.90, 0.96, 1.0, 1), 0.0, 0.1,
                                    emission_color=(0.82, 0.94, 1.0, 1), emission_strength=10.0)
    m["beacon_red"] = C.make_pbr_mat("Mat_BeaconRed", (1.0, 0.12, 0.08, 1), 0.0, 0.15,
                                     emission_color=(1.0, 0.10, 0.06, 1), emission_strength=8.0)
    m["barrel"] = C.make_pbr_mat("Mat_RustTin", (0.48, 0.30, 0.20, 1), 0.65, 0.46,
                                 "rust_metal_albedo.jpg", "rust_metal_normal.png", "rust_metal_roughness.jpg")
    return m


def add_strut(bm, p0, p1, thick=0.14, mi=1):
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    C.add_box(bm, (v0 + v1) * 0.5, (thick, thick, d.length), rot=q.to_euler(), mat_idx=mi)


def build_container(render=False):
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    # 0 = paint (tinted per instance in Three.js!), 1 = steel (dark frame/hardware)

    L, W, H = 6.06, 2.44, 2.59
    hl, hw = L * 0.5, W * 0.5

    # Core structural box recessed slightly inside 3D corrugated ribs
    C.add_box(bm, (0, 0, H * 0.5), (L - 0.18, W - 0.14, H - 0.14), mat_idx=0)

    # 12 chamfered heavy perimeter steel frame beams
    rt = 0.13
    for sy in (-1, 1):
        for sz in (rt * 0.5, H - rt * 0.5):
            C.add_box(bm, (0, sy * (hw - rt * 0.5), sz), (L, rt, rt), mat_idx=0, bevel_w=0.014)
    for sx in (-1, 1):
        for sz in (rt * 0.5, H - rt * 0.5):
            C.add_box(bm, (sx * (hl - rt * 0.5), 0, sz), (rt, W, rt), mat_idx=0, bevel_w=0.014)
        for sy in (-1, 1):
            C.add_box(bm, (sx * (hl - rt * 0.5), sy * (hw - rt * 0.5), H * 0.5), (rt, rt, H), mat_idx=0, bevel_w=0.014)

    # 8 heavy ISO corner twist-lock castings (dark weathered steel)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (0.09, H - 0.09):
                C.add_box(bm, (sx * (hl - 0.08), sy * (hw - 0.08), sz), (0.19, 0.19, 0.19), mat_idx=1, bevel_w=0.016)

    # TRUE 3D corrugated vertical ribs on both long side walls (26 ribs per side) & roof!
    n_ribs = 24
    span_x = L - 0.42
    step = span_x / n_ribs
    for i in range(n_ribs):
        rx = -span_x * 0.5 + (i + 0.5) * step
        for sy in (-1, 1):
            C.add_box(bm, (rx, sy * (hw - 0.045), H * 0.5), (step * 0.48, 0.06, H - 0.28), mat_idx=0, bevel_w=0.008)
        # Roof ribs
        C.add_box(bm, (rx, 0, H - 0.045), (step * 0.48, W - 0.28, 0.055), mat_idx=0, bevel_w=0.008)

    # Back end wall corrugated ribs (+X)
    n_end = 10
    span_y = W - 0.36
    ey_step = span_y / n_end
    for i in range(n_end):
        ry = -span_y * 0.5 + (i + 0.5) * ey_step
        C.add_box(bm, (hl - 0.045, ry, H * 0.5), (0.055, ey_step * 0.48, H - 0.28), mat_idx=0, bevel_w=0.006)

    # Front end (-X) twin heavy recessed steel cargo doors + 4 vertical galvanized locking rod bars!
    for sy in (-1, 1):
        C.add_box(bm, (-hl + 0.075, sy * (hw * 0.46), H * 0.5), (0.06, hw * 0.84, H - 0.28), mat_idx=0, bevel_w=0.012)
        # Horizontal door stiffening ribs
        for rz in (0.42, H * 0.5, H - 0.42):
            C.add_box(bm, (-hl + 0.04, sy * (hw * 0.46), rz), (0.03, hw * 0.72, 0.09), mat_idx=0)
        # 2 vertical locking rods per door leaf
        for off in (0.28, 0.76):
            by = sy * off
            C.add_cyl(bm, (-hl + 0.015, by, H * 0.5), 0.018, 0.018, H - 0.26, segs=8, mat_idx=1)
            # Handle lever & cam brackets
            for kz in (0.24, 1.15, H - 0.24):
                C.add_box(bm, (-hl + 0.025, by, kz), (0.05, 0.06, 0.07), mat_idx=1)
            C.add_box(bm, (-hl - 0.015, by - sy * 0.09, 1.12), (0.025, 0.24, 0.03), mat_idx=1)

    C.box_uv_bm(bm, scale=0.42)
    C.new_mesh_obj("COD_Container", bm, [mats["paint"], mats["steel"]], smooth=True, auto_smooth_deg=32)

    if render and "--no-render" not in sys.argv:
        C.render_preview("preview_cod_container.jpg", cam_pos=(-5.6, -5.2, 2.5), cam_target=(0.0, 0.0, 1.3),
                         res=(640, 480), samples=24, lens=32.0, add_studio_lights=True)
    C.strip_preview_textures_and_export("cod_container.glb")


def build_crane():
    """Towering 22m port gantry crane silhouette for misty twilight harbor background."""
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    # 0 = steel, 1 = paint (faded crane accent), 2 = beacon_red, 3 = lamp_cool

    H_PORTAL = 14.5
    H_APEX = 23.0
    SX, SY = 4.2, 4.8
    TX, TY = 2.6, 3.0

    # 4 splayed portal legs
    b_pts = [Vector((-SX, -SY, 0)), Vector((SX, -SY, 0)), Vector((SX, SY, 0)), Vector((-SX, SY, 0))]
    t_pts = [Vector((-TX, -TY, H_PORTAL)), Vector((TX, -TY, H_PORTAL)), Vector((TX, TY, H_PORTAL)), Vector((-TX, TY, H_PORTAL))]
    for i in range(4):
        add_strut(bm, b_pts[i], t_pts[i], thick=0.58, mi=0)
        C.add_box(bm, b_pts[i] + Vector((0, 0, 0.35)), (1.4, 1.4, 0.7), mat_idx=0)
    # Cross beams & diagonal bracing
    for i in range(4):
        inext = (i + 1) % 4
        add_strut(bm, t_pts[i], t_pts[inext], thick=0.52, mi=0)
        m0 = b_pts[i].lerp(t_pts[i], 0.52)
        m1 = b_pts[inext].lerp(t_pts[inext], 0.52)
        add_strut(bm, m0, m1, thick=0.36, mi=0)
        add_strut(bm, m0, t_pts[inext], thick=0.20, mi=0)
        add_strut(bm, m1, t_pts[i], thick=0.20, mi=0)

    # Upper A-frame apex towers
    ap0 = Vector((0, -2.0, H_APEX))
    ap1 = Vector((0, 2.0, H_APEX))
    add_strut(bm, t_pts[0], ap0, thick=0.42, mi=0)
    add_strut(bm, t_pts[1], ap0, thick=0.42, mi=0)
    add_strut(bm, t_pts[2], ap1, thick=0.42, mi=0)
    add_strut(bm, t_pts[3], ap1, thick=0.42, mi=0)
    add_strut(bm, ap0, ap1, thick=0.40, mi=0)

    # Sweeping 28m horizontal twin-girder cantilever boom along X
    for sy in (-1.5, 1.5):
        C.add_box(bm, (2.5, sy, H_PORTAL + 0.6), (28.0, 0.52, 0.72), mat_idx=0)
    for bx in range(-10, 16, 2):
        add_strut(bm, (bx, -1.5, H_PORTAL + 0.6), (bx, 1.5, H_PORTAL + 0.6), thick=0.22, mi=0)
    # Guy stay cables from A-frame apex to boom tips
    for sy, ap in ((-1.5, ap0), (1.5, ap1)):
        for tx in (-10.5, 8.5, 15.8):
            add_strut(bm, ap, (tx, sy, H_PORTAL + 0.8), thick=0.10, mi=0)

    # Machinery house & operator cab
    C.add_box(bm, (0, 0, H_PORTAL + 2.2), (6.2, 3.8, 2.4), mat_idx=1)
    C.add_box(bm, (9.5, 0, H_PORTAL - 1.1), (2.2, 1.8, 1.8), mat_idx=1)
    C.add_box(bm, (9.5, 0, H_PORTAL - 1.2), (2.3, 1.4, 0.8), mat_idx=3)

    # Hanging spreader bar & cables
    for sy in (-0.9, 0.9):
        add_strut(bm, (9.5, sy, H_PORTAL - 1.8), (9.5, sy, 6.2), thick=0.06, mi=0)
    C.add_box(bm, (9.5, 0, 6.0), (1.2, 2.4, 0.45), mat_idx=1)

    # Glowing red aviation warning beacons at apex
    C.add_cyl(bm, (0, -2.0, H_APEX + 0.45), 0.24, 0.24, 0.36, segs=12, mat_idx=2)
    C.add_cyl(bm, (16.2, 0, H_PORTAL + 1.25), 0.22, 0.22, 0.32, segs=12, mat_idx=2)

    C.box_uv_bm(bm, scale=0.2)
    C.new_mesh_obj("COD_Crane", bm, [mats["steel"], mats["paint"], mats["beacon_red"], mats["lamp_cool"]], smooth=False)
    C.strip_preview_textures_and_export("cod_crane.glb")


def build_floodlight():
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    H = 11.2
    # Concrete base + tapered steel lattice mast
    C.add_box(bm, (0, 0, 0.45), (0.95, 0.95, 0.9), mat_idx=2, bevel_w=0.04)
    C.add_cyl(bm, (0, 0, H * 0.5), 0.22, 0.10, H, segs=10, mat_idx=0)
    # Crossbar bank angled slightly downward facing -Y
    C.add_box(bm, (0, 0, H), (2.45, 0.16, 0.18), mat_idx=0)
    C.add_box(bm, (0, 0, H + 0.52), (2.15, 0.14, 0.16), mat_idx=0)
    for row_z, xs in ((H, (-0.9, 0.0, 0.9)), (H + 0.52, (-0.75, 0.0, 0.75))):
        for lx in xs:
            rot = Euler((math.radians(-32), 0, 0))
            C.add_box(bm, (lx, -0.18, row_z), (0.52, 0.28, 0.34), rot=rot, mat_idx=0, bevel_w=0.02)
            p_face = Vector((lx, -0.18, row_z)) + rot.to_matrix() @ Vector((0, -0.15, 0))
            C.add_box(bm, p_face, (0.44, 0.03, 0.26), rot=rot, mat_idx=1)
    C.box_uv_bm(bm, scale=0.6)
    C.new_mesh_obj("COD_Floodlight", bm, [mats["steel"], mats["lamp_cool"], mats["concrete"]], smooth=True)
    C.strip_preview_textures_and_export("cod_floodlight.glb")


def build_props():
    # 1. Concrete Jersey barrier (2.4m long)
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    prof = [(-0.34, 0.0), (0.34, 0.0), (0.32, 0.18), (0.14, 0.38), (0.09, 0.88),
            (-0.09, 0.88), (-0.14, 0.38), (-0.32, 0.18)]
    C.add_swept_profile(bm, [Vector((-1.2, 0, 0)), Vector((1.2, 0, 0))], prof, up_hint=Vector((0, 0, 1)), mat_idx=0)
    C.box_uv_bm(bm, scale=0.8)
    C.new_mesh_obj("COD_Barrier", bm, [mats["concrete"]], smooth=True, auto_smooth_deg=35)
    C.strip_preview_textures_and_export("cod_barrier.glb")

    # 2. Framed wooden shipping crate (1.05m cube)
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    S = 1.04
    C.add_box(bm, (0, 0, S * 0.5), (S - 0.06, S - 0.06, S - 0.06), mat_idx=0)
    for k in range(4):
        rot = Euler((0, 0, k * math.pi * 0.5))
        rm = rot.to_matrix()
        for sz in (0.06, S - 0.06):
            C.add_box(bm, rm @ Vector((0, -S * 0.5 + 0.02, sz)), (S, 0.04, 0.11), rot=rot, mat_idx=0, bevel_w=0.008)
        for sx in (-S * 0.5 + 0.06, S * 0.5 - 0.06):
            C.add_box(bm, rm @ Vector((sx, -S * 0.5 + 0.02, S * 0.5)), (0.11, 0.04, S), rot=rot, mat_idx=0, bevel_w=0.008)
        # Diagonal brace
        add_strut(bm, rm @ Vector((-S * 0.42, -S * 0.5 + 0.015, 0.10)),
                  rm @ Vector((S * 0.42, -S * 0.5 + 0.015, S - 0.10)), thick=0.06, mi=0)
    C.box_uv_bm(bm, scale=0.9)
    C.new_mesh_obj("COD_Crate", bm, [mats["wood"]], smooth=False)
    C.strip_preview_textures_and_export("cod_crate.glb")

    # 3. Ribbed rusted 55-gallon fuel barrel
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    C.add_cyl(bm, (0, 0, 0.46), 0.29, 0.29, 0.92, segs=22, mat_idx=0)
    for rz in (0.04, 0.30, 0.62, 0.88):
        C.add_torus(bm, (0, 0, rz), 0.296, 0.018, 22, 8, mat_idx=0)
    C.box_uv_bm(bm, scale=1.4)
    C.new_mesh_obj("COD_Barrel", bm, [mats["barrel"]], smooth=True)
    C.strip_preview_textures_and_export("cod_barrel.glb")

    # 4. Wooden pallet
    C.reset_scene()
    mats = cod_mats()
    bm = bmesh.new()
    for sx in (-0.52, 0.0, 0.52):
        C.add_box(bm, (sx, 0, 0.055), (0.09, 1.0, 0.08), mat_idx=0)
    for i in range(6):
        py = -0.44 + i * 0.176
        C.add_box(bm, (0, py, 0.115), (1.2, 0.12, 0.025), mat_idx=0)
    C.box_uv_bm(bm, scale=1.0)
    C.new_mesh_obj("COD_Pallet", bm, [mats["wood"]], smooth=False)
    C.strip_preview_textures_and_export("cod_pallet.glb")


def main():
    build_container(render=True)
    build_crane()
    build_floodlight()
    build_props()


if __name__ == "__main__":
    main()
