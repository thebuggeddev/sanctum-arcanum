#!/usr/bin/env python3
"""Builds paired PBR maps + alpha masks + portal vistas for all 4 realms of Sanctum Arcanum."""
import os
import sys
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, "/home/antigravity/sanctum-arcanum/blender/scripts")
import make_pbr_maps as M

OUT = M.OUT_DIR


def build_alpha_rug():
    path = M.find_art("tex_sanctum_rug")
    img = Image.open(path).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    # Warm slight richness boost
    arr = np.clip(np.power(arr, 1.06) * np.array([1.05, 0.98, 0.92]), 0, 1)
    # Circular soft alpha mask matching the fringed circular rug (radius ~0.468 of width)
    yy, xx = np.mgrid[0:1024, 0:1024]
    r = np.hypot((xx - 511.5) / 512.0, (yy - 511.5) / 512.0)
    luma = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    # Keep fringe tufts near rim where brightness > dark navy/charcoal background
    alpha = np.where(r < 0.905, 1.0, np.clip((luma - 0.16) / 0.18, 0.0, 1.0))
    alpha *= np.clip((0.955 - r) / 0.025, 0.0, 1.0)
    rgba = np.dstack([arr, alpha])
    Image.fromarray((rgba * 255).astype(np.uint8), mode="RGBA").save(
        os.path.join(OUT, "sanctum_rug.png"), optimize=True
    )
    # Subtle woven wool normal
    normal = M.multi_scale_normal(luma, 2.2, 1.2, 0.3)
    Image.fromarray(normal).save(os.path.join(OUT, "sanctum_rug_normal.png"), optimize=True)
    print("Built sanctum_rug.png + normal")


def build_alpha_pine_bough():
    path = M.find_art("tex_pine_bough")
    img = Image.open(path).convert("RGB").resize((512, 512), Image.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    # Key out pure black background cleanly while keeping crisp dark-green needles & brown twig!
    mx = arr.max(axis=-1)
    alpha = np.clip((mx - 0.055) / 0.14, 0.0, 1.0)
    # Slightly lift needle brightness & dilate color behind semi-transparent border to avoid black fringes!
    rgb = np.clip(arr * np.array([1.05, 1.18, 1.02]), 0, 1)
    rgba = np.dstack([rgb, alpha])
    Image.fromarray((rgba * 255).astype(np.uint8), mode="RGBA").save(
        os.path.join(OUT, "pine_bough.png"), optimize=True
    )
    print("Built pine_bough.png (alpha-keyed)")


def build_nyc_facade():
    path = M.find_art("tex_nyc_facade")
    img = Image.open(path).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    # Extract glowing warm amber lit windows into a dedicated emissive map!
    warmth = arr[..., 0] - arr[..., 2] * 0.78
    luma = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    em_mask = np.clip((warmth - 0.14) / 0.22, 0.0, 1.0) * np.clip((luma - 0.42) / 0.26, 0.0, 1.0)
    em_rgb = np.clip(arr * em_mask[..., None] * 1.45, 0.0, 1.0)
    # Slightly darken unlit stone/glass for dramatic twilight sunset contrast
    alb = np.clip(arr * 0.68, 0.0, 1.0)
    Image.fromarray((alb * 255).astype(np.uint8)).save(os.path.join(OUT, "nyc_facade_albedo.jpg"), quality=90)
    Image.fromarray((em_rgb * 255).astype(np.uint8)).save(os.path.join(OUT, "nyc_facade_emissive.jpg"), quality=90)
    Image.fromarray(M.multi_scale_normal(luma, 3.0, 2.2, 0.6)).save(os.path.join(OUT, "nyc_facade_normal.png"))
    print("Built nyc_facade albedo + emissive + normal")


def build_portal_vistas():
    pairs = [
        ("sanctum_attic_preview", "portal_sanctum.jpg"),
        ("kyrat_shrine_preview", "portal_kyrat.jpg"),
        ("cargo_yard_preview", "portal_dockyard.jpg"),
        ("sunset_rooftop_preview", "portal_rooftop.jpg"),
    ]
    for pref, out_name in pairs:
        im = Image.open(M.find_art(pref)).convert("RGB").resize((1024, 576), Image.LANCZOS)
        im.save(os.path.join(OUT, out_name), quality=90, optimize=True)
        print(f"Saved portal vista: {out_name}")


def main():
    M.process_pbr(
        "tex_wet_asphalt", "asphalt", size=1024,
        normal_scales=(4.2, 3.2, 1.0), rough_range=(0.55, 0.90),
        invert_rough=True, rough_noise_amt=0.22, seam_blend=0.05,
        albedo_gain=(0.76, 0.78, 0.82), albedo_gamma=1.18, seed=61,
    )
    M.process_pbr(
        "tex_rust_metal", "rust_metal", size=1024,
        normal_scales=(3.8, 2.6, 0.8), rough_range=(0.28, 0.78),
        invert_rough=True, rough_noise_amt=0.25, seam_blend=0.05,
        albedo_gain=(1.02, 1.02, 1.02), albedo_gamma=0.98, seed=62,
    )
    M.process_pbr(
        "tex_moss_rock", "moss_rock", size=1024,
        normal_scales=(5.4, 4.4, 1.8), rough_range=(0.72, 0.96),
        invert_rough=True, rough_noise_amt=0.18, seam_blend=0.06,
        albedo_gain=(0.92, 0.94, 0.92), albedo_gamma=1.08, seed=63,
    )
    M.process_pbr(
        "tex_red_brick", "red_brick", size=1024,
        normal_scales=(5.0, 4.0, 1.4), rough_range=(0.68, 0.95),
        invert_rough=True, rough_noise_amt=0.16, seam_blend=0.0,
        albedo_gain=(0.96, 0.88, 0.84), albedo_gamma=1.10, seed=64,
    )
    M.process_pbr(
        "tex_alpine_dirt", "alpine_dirt", size=1024,
        normal_scales=(4.6, 3.6, 1.2), rough_range=(0.78, 0.98),
        invert_rough=True, rough_noise_amt=0.20, seam_blend=0.06,
        albedo_gain=(0.98, 0.94, 0.86), albedo_gamma=1.05, seed=65,
    )
    M.process_pbr(
        "tex_carved_stone", "carved_stone", size=1024,
        normal_scales=(5.2, 4.0, 1.4), rough_range=(0.70, 0.94),
        invert_rough=True, rough_noise_amt=0.16, seam_blend=0.04,
        albedo_gain=(1.02, 0.98, 0.92), albedo_gamma=1.04, seed=66,
    )
    M.process_pbr(
        "tex_concrete", "concrete", size=512,
        normal_scales=(3.4, 2.4, 0.8), rough_range=(0.68, 0.94),
        invert_rough=True, rough_noise_amt=0.22, seam_blend=0.06,
        albedo_gain=(0.86, 0.88, 0.90), albedo_gamma=1.08, seed=67,
    )
    build_alpha_rug()
    build_alpha_pine_bough()
    build_nyc_facade()
    build_portal_vistas()
    print("All multiverse PBR maps complete!")


if __name__ == "__main__":
    main()
