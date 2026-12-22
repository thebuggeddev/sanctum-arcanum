"""
Builds eye-catching Sanctum hero upgrade GLBs:
  - sanctum_rug.glb        (ornate crimson-gold circular Persian medallion carpet)
  - sanctum_chandelier.glb (grand suspended rotating brass celestial gyroscope chandelier + glowing orb)
  - sanctum_brazier.glb    (carved tripod bronze & obsidian standing fire brazier with ember bowl)
  - sanctum_float_book.glb (open levitating thick leather grimoire for gentle orbiting overhead)
"""
import math
import sys
sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")

import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import common as C


def build_rug():
    C.reset_scene()
    mats = C.get_materials()
    rug_mat = C.make_pbr_mat(
        "Mat_SanctumRug", (0.55, 0.14, 0.12, 1), 0.05, 0.88,
        "sanctum_rug.png", "sanctum_rug_normal.png",
    )
    bm = bmesh.new()
    segs = 64
    R = 3.15
    vc = bm.verts.new((0, 0, 0.014))
    ring = [bm.verts.new((math.cos(2 * math.pi * i / segs) * R,
                          math.sin(2 * math.pi * i / segs) * R, 0.010)) for i in range(segs)]
    uv = bm.loops.layers.uv.verify()
    for i in range(segs):
        inext = (i + 1) % segs
        f = bm.faces.new((vc, ring[i], ring[inext]))
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x / (R * 2.08) + 0.5, lp.vert.co.y / (R * 2.08) + 0.5)
    C.new_mesh_obj("Sanctum_Rug", bm, [rug_mat], smooth=True)
    C.strip_preview_textures_and_export("sanctum_rug.glb")


def build_chandelier():
    """Origin sits at Z=0 (hanging hub center; we mount at Three.js Y=5.35 beneath the oculus!)."""
    C.reset_scene()
    mats = C.get_materials()

    # Hanging chain stem & crown ring extending up to +2.05m
    bm_top = bmesh.new()
    C.add_cyl(bm_top, (0, 0, 1.05), 0.025, 0.025, 2.0, segs=12, mat_idx=0)
    for k in range(10):
        rot = Euler((math.pi * 0.5, 0, (k % 2) * math.pi * 0.5))
        C.add_torus(bm_top, (0, 0, 0.35 + k * 0.16), 0.055, 0.014, 14, 8, rot=rot, mat_idx=0)
    C.add_rect_ring(bm_top, (0, 0, 0.32), 0.22, 0.30, 0.06, segs=32, mat_idx=1)
    C.box_uv_bm(bm_top, scale=2.0)
    C.new_mesh_obj("Chandelier_Chain", bm_top, [mats["iron"], mats["brass"]], smooth=True)

    # Outer grand candle wheel ring (R = 1.65 m, 12 glowing candle cups + 4 ornate scroll stays)
    bm_w = bmesh.new()
    R = 1.65
    C.add_rect_ring(bm_w, (0, 0, -0.18), R - 0.08, R + 0.06, 0.10, segs=64, mat_idx=0, bevel_inset=0.012)
    C.add_rect_ring(bm_w, (0, 0, -0.11), R - 0.04, R + 0.04, 0.035, segs=64, mat_idx=1, bevel_inset=0.005)
    C.add_rect_ring(bm_w, (0, 0, -0.25), R - 0.04, R + 0.04, 0.035, segs=64, mat_idx=1, bevel_inset=0.005)
    for k in range(12):
        a = k * math.pi / 6
        ca, sa = math.cos(a), math.sin(a)
        C.add_cyl(bm_w, (ca * (R + 0.10), sa * (R + 0.10), -0.16), 0.02, 0.02, 0.18, segs=8,
                  rot=Euler((0, math.pi * 0.5, a)), mat_idx=0)
        C.add_cyl(bm_w, (ca * (R + 0.18), sa * (R + 0.18), -0.10), 0.085, 0.045, 0.045, segs=16, mat_idx=1)
        C.add_cyl(bm_w, (ca * (R + 0.18), sa * (R + 0.18), 0.06), 0.028, 0.025, 0.28, segs=12, mat_idx=2)
    # 6 upward diagonal suspension rods linking wheel to crown hub
    for k in range(6):
        a = k * math.pi / 3
        p0 = Vector((math.cos(a) * R, math.sin(a) * R, -0.12))
        p1 = Vector((math.cos(a) * 0.26, math.sin(a) * 0.26, 1.35))
        C.add_swept_profile(bm_w, [p0, (p0 + p1) * 0.5 + Vector((0, 0, -0.12)), p1],
                            [(-0.012, -0.012), (0.012, -0.012), (0.012, 0.012), (-0.012, 0.012)], mat_idx=0)
    # Lower finial pendant cone
    C.add_cyl(bm_w, (0, 0, -0.95), 0.012, 0.14, 0.36, segs=16, mat_idx=1)
    C.box_uv_bm(bm_w, scale=1.5)
    C.new_mesh_obj("Chandelier_Wheel", bm_w, [mats["brass"], mats["brass_bright"], mats["wax"]], smooth=True)

    # Inner spinning celestial gyroscope rings + blazing amber sun orb!
    bm_g1 = bmesh.new()
    C.add_rect_ring(bm_g1, (0, 0, 0), 1.08, 1.18, 0.055, segs=56, rot=Euler((0.55, 0.25, 0)), mat_idx=0, bevel_inset=0.008)
    C.add_rect_ring(bm_g1, (0, 0, 0), 1.06, 1.15, 0.04, segs=56, rot=Euler((-0.65, 1.1, 0.3)), mat_idx=1, bevel_inset=0.006)
    C.box_uv_bm(bm_g1, scale=2.0)
    g1 = C.new_mesh_obj("Chandelier_GyroA", bm_g1, [mats["brass"], mats["brass_bright"]], smooth=True)
    g1.location = (0, 0, -0.18)

    bm_g2 = bmesh.new()
    C.add_rect_ring(bm_g2, (0, 0, 0), 0.68, 0.76, 0.045, segs=48, rot=Euler((1.1, -0.4, 0.5)), mat_idx=1, bevel_inset=0.006)
    ret = bmesh.ops.create_icosphere(bm_g2, subdivisions=2, radius=0.26)
    vs = set(ret["verts"])
    for f in bm_g2.faces:
        if all(v in vs for v in f.verts):
            f.material_index = 2
    C.box_uv_bm(bm_g2, scale=2.4)
    g2 = C.new_mesh_obj("Chandelier_GyroB", bm_g2, [mats["brass"], mats["brass_bright"], mats["amber_orb"]], smooth=True)
    g2.location = (0, 0, -0.18)

    C.strip_preview_textures_and_export("sanctum_chandelier.glb")


def build_brazier():
    C.reset_scene()
    mats = C.get_materials()
    bm = bmesh.new()
    # Stepped circular dark obsidian & brass plinth
    C.add_cyl(bm, (0, 0, 0.05), 0.34, 0.30, 0.10, segs=12, mat_idx=2)
    C.add_rect_ring(bm, (0, 0, 0.105), 0.25, 0.31, 0.025, segs=12, mat_idx=1)
    # 3 sweeping wrought-iron & brass tripod legs curving up into a shallow fire bowl
    for k in range(3):
        a = k * 2 * math.pi / 3
        ca, sa = math.cos(a), math.sin(a)
        pts = [
            Vector((ca * 0.24, sa * 0.24, 0.09)),
            Vector((ca * 0.14, sa * 0.14, 0.44)),
            Vector((ca * 0.18, sa * 0.18, 0.78)),
            Vector((ca * 0.34, sa * 0.34, 1.06)),
        ]
        C.add_swept_profile(bm, pts, [(-0.024, -0.024), (0.024, -0.024), (0.02, 0.024), (-0.02, 0.024)], mat_idx=0)
        C.add_cyl(bm, (ca * 0.35, sa * 0.35, 1.12), 0.032, 0.008, 0.09, segs=8, mat_idx=1)
    # Connecting brass stretch ring at mid height
    C.add_rect_ring(bm, (0, 0, 0.56), 0.12, 0.175, 0.035, segs=24, mat_idx=1)
    # Flared bronze bowl
    bowl = [(0.08, 0.88), (0.24, 0.94), (0.34, 1.05), (0.37, 1.10), (0.33, 1.11), (0.26, 1.02), (0.06, 0.98)]
    C.add_lathe(bm, bowl, segs=28, mat_idx=0)
    C.add_rect_ring(bm, (0, 0, 1.095), 0.32, 0.385, 0.03, segs=28, mat_idx=1)
    # Glowing ember coal mound inside bowl
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.22,
                                     matrix=Matrix.Translation((0, 0, 1.04)) @ Matrix.Diagonal((1.0, 1.0, 0.35, 1.0)))
    vs = set(ret["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = 3
    C.box_uv_bm(bm, scale=2.2)
    C.new_mesh_obj("Sanctum_Brazier", bm, [mats["iron"], mats["brass_bright"], mats["obsidian"], mats["amber_orb"]], smooth=True)
    C.strip_preview_textures_and_export("sanctum_brazier.glb")


def main():
    build_rug()
    build_chandelier()
    build_brazier()


if __name__ == "__main__":
    main()
