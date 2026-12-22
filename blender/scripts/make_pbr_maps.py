#!/usr/bin/env python3
"""
Builds paired PBR textures (albedo, tangent-space normal, roughness, AO,
and optional height/metallic) plus procedural 2D atlases (book spines,
elder arcane rune mandala sprite, parquet inlay mask) for Sanctum Arcanum.

All outputs are saved directly to /home/antigravity/sanctum-arcanum/public/textures/
as crisp power-of-two WebGL/WebGPU-friendly PNG/JPG files.
"""
import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ART_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/1dec3619-20fc-42a1-81f2-1391317cff44"
OUT_DIR = "/home/antigravity/sanctum-arcanum/public/textures"
os.makedirs(OUT_DIR, exist_ok=True)


def find_art(prefix: str) -> str:
    matches = sorted(
        f for f in os.listdir(ART_DIR)
        if f.startswith(prefix) and f.endswith((".jpg", ".png"))
    )
    if not matches:
        raise FileNotFoundError(f"No artifact image matching {prefix}*")
    return os.path.join(ART_DIR, matches[-1])


def make_seamless_blend(arr: np.ndarray, margin_frac: float = 0.08) -> np.ndarray:
    """Gentle edge-wrap feather to ensure generated tiles never show a hard seam."""
    h, w = arr.shape[:2]
    m = max(8, int(min(h, w) * margin_frac))
    out = arr.copy()
    # Roll half-way and blend border only slightly
    shifted = np.roll(np.roll(arr, h // 2, axis=0), w // 2, axis=1)
    y = np.abs(np.linspace(-1, 1, h))
    x = np.abs(np.linspace(-1, 1, w))
    yy, xx = np.meshgrid(y, x, indexing="ij")
    d = np.maximum(yy, xx)
    t = np.clip((d - (1.0 - margin_frac * 2)) / (margin_frac * 2), 0.0, 1.0)
    t = t * t * (3.0 - 2.0 * t)
    if arr.ndim == 3:
        t = t[..., None]
    return out * (1.0 - t * 0.5) + shifted * (t * 0.5)


def gaussian_blur_np(gray: np.ndarray, radius: float) -> np.ndarray:
    img = Image.fromarray(np.clip(gray * 255.0, 0, 255).astype(np.uint8), mode="L")
    img = img.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.asarray(img, dtype=np.float32) / 255.0


def height_to_normal(height: np.ndarray, strength: float = 2.5) -> np.ndarray:
    """OpenGL/glTF/Three.js tangent-space normal map (+X right, +Y up, +Z out)."""
    h = height.astype(np.float32)
    # Wrapping Sobel-like gradient
    dx = (
        np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
        + 0.5 * (np.roll(np.roll(h, -1, axis=0), -1, axis=1) - np.roll(np.roll(h, -1, axis=0), 1, axis=1))
        + 0.5 * (np.roll(np.roll(h, 1, axis=0), -1, axis=1) - np.roll(np.roll(h, 1, axis=0), 1, axis=1))
    ) * strength
    dy = (
        np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
        + 0.5 * (np.roll(np.roll(h, -1, axis=0), -1, axis=1) - np.roll(np.roll(h, 1, axis=0), -1, axis=1))
        + 0.5 * (np.roll(np.roll(h, -1, axis=0), 1, axis=1) - np.roll(np.roll(h, 1, axis=0), 1, axis=1))
    ) * strength
    nx = -dx
    ny = dy  # Flip Y for OpenGL +Y-up (image row grows downward)
    nz = np.ones_like(h)
    length = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    n = np.stack([nx / length, ny / length, nz / length], axis=-1)
    return np.clip((n * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)


def multi_scale_normal(luma: np.ndarray, fine_s: float, med_s: float, coarse_s: float) -> np.ndarray:
    h_fine = luma
    h_med = gaussian_blur_np(luma, 1.8)
    h_coarse = gaussian_blur_np(luma, 5.0)
    combined = (
        (h_fine - h_med) * 0.55 * fine_s
        + (h_med - h_coarse) * 0.35 * med_s
        + h_coarse * 0.25 * coarse_s
    )
    return height_to_normal(combined, strength=1.0)


def fbm_tileable(size: int, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    freq = 4
    while freq <= size // 8:
        grid = rng.random((freq, freq), dtype=np.float32)
        up = np.asarray(
            Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC),
            dtype=np.float32,
        ) / 255.0
        acc += up * amp
        amp *= 0.52
        freq *= 2
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-8)
    return acc


def process_pbr(
    prefix: str,
    name: str,
    size: int = 1024,
    normal_scales=(3.8, 3.0, 1.2),
    rough_range=(0.35, 0.78),
    invert_rough: bool = True,
    rough_noise_amt: float = 0.16,
    seam_blend: float = 0.0,
    darken_grooves_ao: float = 0.55,
    albedo_gain=(1.0, 1.0, 1.0),
    albedo_gamma: float = 1.0,
    seed: int = 7,
):
    path = find_art(prefix)
    img = Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    if seam_blend > 0:
        arr = make_seamless_blend(arr, seam_blend)

    # Color grade slightly for cohesive warm moody Sanctum palette
    arr = np.power(np.clip(arr, 1e-5, 1.0), albedo_gamma)
    arr[..., 0] *= albedo_gain[0]
    arr[..., 1] *= albedo_gain[1]
    arr[..., 2] *= albedo_gain[2]
    arr = np.clip(arr, 0.0, 1.0)

    luma = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    # Normalize luma softly for height extraction
    lo, hi = np.percentile(luma, [2, 98])
    h_norm = np.clip((luma - lo) / (hi - lo + 1e-6), 0.0, 1.0)

    normal = multi_scale_normal(h_norm, *normal_scales)

    # Roughness with subtle macro scuff variation
    base_r = (1.0 - h_norm) if invert_rough else h_norm
    macro = fbm_tileable(size, seed=seed)
    r = base_r * (1.0 - rough_noise_amt) + macro * rough_noise_amt
    # Dark plank seams should always be rougher (no glossy black cracks)
    seam_mask = np.clip((0.28 - h_norm) / 0.28, 0.0, 1.0)
    r = rough_range[0] + r * (rough_range[1] - rough_range[0])
    r = np.clip(r + seam_mask * 0.28, 0.08, 0.98)

    # AO map (darkens deep seams & local crevices)
    blur_l = gaussian_blur_np(h_norm, 6.0)
    cavity = np.clip(1.0 - (blur_l - h_norm) * 2.2, 0.0, 1.0)
    ao = np.clip(1.0 - (1.0 - cavity) * darken_grooves_ao - seam_mask * 0.35, 0.25, 1.0)

    # Save albedo (high-quality JPEG to keep web load snappy)
    Image.fromarray((arr * 255).astype(np.uint8)).save(
        os.path.join(OUT_DIR, f"{name}_albedo.jpg"), quality=92, optimize=True
    )
    Image.fromarray(normal).save(
        os.path.join(OUT_DIR, f"{name}_normal.png"), optimize=True
    )
    # glTF ORM packed (R=AO, G=Roughness, B=Metalness placeholder=0) + standalone roughness for Three.js convenience
    Image.fromarray((r * 255).astype(np.uint8), mode="L").save(
        os.path.join(OUT_DIR, f"{name}_roughness.jpg"), quality=90, optimize=True
    )
    Image.fromarray((ao * 255).astype(np.uint8), mode="L").save(
        os.path.join(OUT_DIR, f"{name}_ao.jpg"), quality=90, optimize=True
    )
    print(f"Built PBR set: {name} ({size}x{size}) from {os.path.basename(path)}")


def build_book_spine_atlas(out_path: str, normal_path: str):
    """
    1024x512 atlas of 16 rich antique leather-bound book spines (64x512 each)
    with raised horizontal hub bands, aged wear, and gold-leaf filigree accents.
    """
    W, H = 1024, 512
    cols = 16
    cw = W // cols
    img = Image.new("RGB", (W, H), (40, 24, 18))
    bump = Image.new("L", (W, H), 128)
    draw = ImageDraw.Draw(img)
    bdraw = ImageDraw.Draw(bump)

    palette = [
        (86, 26, 22),   # oxblood
        (36, 52, 34),   # forest green
        (58, 34, 20),   # dark chestnut
        (28, 38, 56),   # aged navy
        (108, 66, 28),  # warm ochre leather
        (72, 28, 38),   # deep burgundy
        (46, 36, 28),   # espresso
        (84, 50, 26),   # saddle brown
        (48, 58, 42),   # moss olive
        (96, 38, 24),   # russet
        (34, 42, 48),   # slate indigo
        (118, 86, 48),  # faded tan calfskin
        (64, 22, 26),   # crimson brown
        (52, 42, 30),   # umber
        (76, 58, 32),   # antique bronze-brown
        (40, 28, 36),   # plum-charcoal
    ]
    gold = (196, 158, 78)
    gold_dim = (138, 108, 52)
    rng = random.Random(108)

    for i in range(cols):
        x0 = i * cw
        x1 = x0 + cw - 1
        base = palette[i % len(palette)]
        # Slight vertical gradient & darkened vertical hinge edges
        for x in range(x0, x1 + 1):
            u = (x - x0) / (cw - 1)
            edge = math.sin(u * math.pi) ** 0.45
            c = tuple(int(max(8, min(255, ch * (0.62 + 0.42 * edge)))) for ch in base)
            draw.line([(x, 0), (x, H)], fill=c)
            bv = int(95 + 55 * edge)
            bdraw.line([(x, 0), (x, H)], fill=bv)

        # Raised leather hub bands
        n_bands = rng.choice([4, 5, 6])
        ys = [int(H * (0.10 + 0.80 * k / (n_bands - 1))) for k in range(n_bands)]
        for by in ys:
            dark = tuple(max(4, ch - 28) for ch in base)
            lite = tuple(min(255, ch + 18) for ch in base)
            draw.rectangle([x0 + 2, by - 5, x1 - 2, by + 5], fill=dark)
            draw.line([(x0 + 3, by - 2), (x1 - 3, by - 2)], fill=lite, width=2)
            bdraw.rectangle([x0 + 2, by - 5, x1 - 2, by + 5], fill=225)
            # Fine gold gilt flanking lines
            if rng.random() < 0.85:
                gc = gold if rng.random() < 0.7 else gold_dim
                draw.line([(x0 + 5, by - 7), (x1 - 5, by - 7)], fill=gc, width=1)
                draw.line([(x0 + 5, by + 7), (x1 - 5, by + 7)], fill=gc, width=1)

        # Decorative title panel block (fake stylized linework, no text)
        if len(ys) >= 2:
            py0, py1 = ys[0] + 14, ys[1] - 14
            if py1 - py0 > 24:
                panel_c = tuple(max(6, ch - 22) for ch in base) if i % 2 == 0 else (72, 20, 18)
                draw.rectangle([x0 + 8, py0, x1 - 8, py1], fill=panel_c, outline=gold, width=2)
                for ly in range(py0 + 10, py1 - 8, 9):
                    pad = rng.randint(13, 18)
                    if x1 - pad > x0 + pad:
                        draw.line([(x0 + pad, ly), (x1 - pad, ly)], fill=gold, width=2)

        # Ornate gold diamond/fleuron stamp in lower compartments
        for k in range(1, len(ys) - 1):
            cy = (ys[k] + ys[k + 1]) // 2
            cx = (x0 + x1) // 2
            if rng.random() < 0.72:
                r = rng.randint(6, 11)
                draw.polygon([(cx, cy - r), (cx + r - 2, cy), (cx, cy + r), (cx - r + 2, cy)], outline=gold_dim)
                draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=gold)

    # Subtle leather grain noise
    arr = np.asarray(img, dtype=np.float32)
    nr = np.random.default_rng(99).normal(0, 6.5, (H, W, 1))
    arr = np.clip(arr + nr, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(out_path, quality=92, optimize=True)

    barr = np.asarray(bump, dtype=np.float32) / 255.0
    barr = np.clip(barr + nr[..., 0] / 255.0 * 0.6, 0, 1)
    Image.fromarray(height_to_normal(barr, strength=3.2)).save(normal_path, optimize=True)
    print("Built book spine atlas (16 antique leather variants)")


def build_rune_mandala_sprite(out_path: str, size: int = 1024):
    """Crisp high-resolution white/gold transparent sacred-geometry eldritch mandala for shields, floor seal, and bolts."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2
    R = size * 0.46

    def ring(r, w, a=255):
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, a), width=w)

    def poly(n, r, rot, w, a=235):
        pts = [(cx + math.cos(rot + 2 * math.pi * k / n) * r,
                cy + math.sin(rot + 2 * math.pi * k / n) * r) for k in range(n)]
        draw.polygon(pts, outline=(255, 255, 255, a), width=w)

    # Outer double & dotted rings
    ring(R, 7, 255)
    ring(R * 0.96, 3, 210)
    ring(R * 0.84, 5, 240)
    ring(R * 0.80, 2, 180)
    ring(R * 0.56, 4, 230)
    ring(R * 0.34, 4, 230)
    ring(R * 0.16, 5, 255)
    ring(R * 0.08, 3, 220)

    # Interlocking rotated squares & hexagons
    poly(4, R * 0.80, 0, 5, 245)
    poly(4, R * 0.80, math.pi / 4, 5, 245)
    poly(4, R * 0.80, math.pi / 8, 2, 165)
    poly(8, R * 0.80, math.pi / 8, 3, 190)
    poly(6, R * 0.56, 0, 4, 225)
    poly(6, R * 0.56, math.pi / 6, 4, 225)
    poly(3, R * 0.34, 0, 3, 215)
    poly(3, R * 0.34, math.pi, 3, 215)

    # Radial spokes & ticks
    for k in range(48):
        ang = 2 * math.pi * k / 48
        r0 = R * (0.80 if k % 2 == 0 else 0.82)
        r1 = R * 0.84
        draw.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
                   (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)],
                  fill=(255, 255, 255, 200), width=2)
    for k in range(16):
        ang = 2 * math.pi * k / 16
        r0 = R * 0.34
        r1 = R * 0.56
        draw.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0),
                   (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)],
                  fill=(255, 255, 255, 165 if k % 2 else 225), width=2 if k % 2 else 3)

    # Stylized angular eldritch glyph strokes in outer rune band (0.85..0.95 R)
    rng = random.Random(77)
    for k in range(36):
        ang = 2 * math.pi * k / 36
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca
        rc = R * 0.90
        def p(dr, dt):
            return (cx + ca * (rc + dr * R) + ta * (dt * R),
                    cy + sa * (rc + dr * R) + tb * (dt * R))
        kind = k % 6
        if kind == 0:
            draw.line([p(-0.04, -0.02), p(0.04, 0.0), p(-0.04, 0.02)], fill=(255,255,255,235), width=4)
            draw.line([p(0.0, -0.015), p(0.0, 0.015)], fill=(255,255,255,235), width=3)
        elif kind == 1:
            draw.line([p(-0.04, 0), p(0.04, 0)], fill=(255,255,255,235), width=4)
            draw.line([p(0.01, 0), p(0.04, 0.025)], fill=(255,255,255,235), width=3)
            draw.line([p(-0.01, 0), p(-0.04, -0.025)], fill=(255,255,255,235), width=3)
        elif kind == 2:
            draw.line([p(-0.035, -0.02), p(0.035, -0.02), p(-0.035, 0.02), p(0.035, 0.02)], fill=(255,255,255,235), width=3)
        elif kind == 3:
            draw.polygon([p(-0.035, 0), p(0, 0.022), p(0.035, 0), p(0, -0.022)], outline=(255,255,255,235), width=3)
        elif kind == 4:
            draw.line([p(-0.04, -0.015), p(0.04, -0.015), p(0.02, 0.02), p(-0.01, -0.015)], fill=(255,255,255,235), width=3)
        else:
            draw.line([p(-0.035, -0.02), p(0.035, 0.02)], fill=(255,255,255,235), width=3)
            draw.line([p(0.035, -0.02), p(-0.035, 0.02)], fill=(255,255,255,235), width=3)
            draw.line([p(-0.04, 0), p(0.04, 0)], fill=(255,255,255,220), width=2)

    # Small glowing orbital nodes
    for k in range(8):
        ang = 2 * math.pi * k / 8
        nx, ny = cx + math.cos(ang) * R * 0.56, cy + math.sin(ang) * R * 0.56
        draw.ellipse([nx - 9, ny - 9, nx + 9, ny + 9], outline=(255, 255, 255, 245), width=3)
        draw.ellipse([nx - 4, ny - 4, nx + 4, ny + 4], fill=(255, 255, 255, 255))

    # Add soft bloom halo around crisp lines
    glow = img.filter(ImageFilter.GaussianBlur(radius=6))
    combined = Image.alpha_composite(glow, img)
    combined.save(out_path, optimize=True)
    print("Built eldritch rune mandala sprite")


def main():
    # 1. Versailles Parquet Floor (satin-glossy with scuffed matte variation to catch portal/window glow!)
    process_pbr(
        "tex_parquet_wood", "parquet", size=1024,
        normal_scales=(5.2, 4.2, 1.5),
        rough_range=(0.24, 0.62),
        invert_rough=True,
        rough_noise_amt=0.28,
        seam_blend=0.0,  # Already geometrically symmetric
        darken_grooves_ao=0.65,
        albedo_gain=(1.04, 0.96, 0.88),
        albedo_gamma=1.08,
        seed=11,
    )
    # 2. Dark Mahogany Planks (dome ceiling & wainscot backing)
    process_pbr(
        "tex_mahogany_planks", "mahogany_planks", size=1024,
        normal_scales=(4.8, 3.8, 1.4),
        rough_range=(0.48, 0.84),
        invert_rough=True,
        rough_noise_amt=0.20,
        seam_blend=0.05,
        darken_grooves_ao=0.62,
        albedo_gain=(0.98, 0.90, 0.84),
        albedo_gamma=1.12,
        seed=22,
    )
    # 3. Solid Walnut Wood (ribs, pilasters, bookshelves, furniture, doors)
    process_pbr(
        "tex_walnut_smooth", "walnut", size=1024,
        normal_scales=(3.0, 2.2, 0.9),
        rough_range=(0.34, 0.66),
        invert_rough=True,
        rough_noise_amt=0.18,
        seam_blend=0.08,
        darken_grooves_ao=0.35,
        albedo_gain=(1.00, 0.92, 0.85),
        albedo_gamma=1.10,
        seed=33,
    )
    # 4. Aged Antique Brass (armillary, window filigree, vitrine frames, floor inlay)
    process_pbr(
        "tex_brushed_brass", "brass", size=1024,
        normal_scales=(2.6, 2.0, 0.8),
        rough_range=(0.18, 0.48),
        invert_rough=True,
        rough_noise_amt=0.22,
        seam_blend=0.08,
        darken_grooves_ao=0.30,
        albedo_gain=(1.18, 1.06, 0.86),
        albedo_gamma=0.92,
        seed=44,
    )
    # 5. Crimson Velvet (levitation cloak & vitrine cushions)
    process_pbr(
        "tex_crimson_velvet", "crimson_velvet", size=512,
        normal_scales=(2.4, 1.6, 0.6),
        rough_range=(0.74, 0.94),
        invert_rough=True,
        rough_noise_amt=0.12,
        seam_blend=0.08,
        darken_grooves_ao=0.35,
        albedo_gain=(1.08, 0.92, 0.90),
        albedo_gamma=1.02,
        seed=55,
    )

    # 6. Hero Stained Glass (circular glow backing)
    sg = Image.open(find_art("tex_stained_glass")).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    sg.save(os.path.join(OUT_DIR, "stained_glass.jpg"), quality=93, optimize=True)
    # Also generate subtle bump normal for glass pane texture
    sg_l = np.asarray(sg.convert("L"), dtype=np.float32) / 255.0
    Image.fromarray(multi_scale_normal(sg_l, 2.2, 1.6, 0.4)).save(
        os.path.join(OUT_DIR, "stained_glass_normal.png"), optimize=True
    )

    # 7. Open Grimoire Spread (crop thin white margin around the generated book edges)
    gp = Image.open(find_art("tex_grimoire_page")).convert("RGB")
    gw, gh = gp.size
    gp = gp.crop((int(gw * 0.045), int(gh * 0.045), int(gw * 0.955), int(gh * 0.955)))
    gp = gp.resize((1024, 512), Image.LANCZOS)
    gp.save(os.path.join(OUT_DIR, "grimoire_page.jpg"), quality=92, optimize=True)

    # 8. Portal Destination Vistas (Himalayan Kamar-Taj + NYC Sunset Rooftop!)
    pv1 = Image.open(find_art("tex_portal_vista")).convert("RGB").resize((1280, 720), Image.LANCZOS)
    pv1.save(os.path.join(OUT_DIR, "portal_himalaya.jpg"), quality=92, optimize=True)

    pv2 = Image.open(find_art("sunset_rooftop_preview")).convert("RGB").resize((1280, 720), Image.LANCZOS)
    pv2.save(os.path.join(OUT_DIR, "portal_rooftop.jpg"), quality=92, optimize=True)

    # 9. Procedural Atlases
    build_book_spine_atlas(
        os.path.join(OUT_DIR, "book_spines_albedo.jpg"),
        os.path.join(OUT_DIR, "book_spines_normal.png"),
    )
    build_rune_mandala_sprite(os.path.join(OUT_DIR, "rune_mandala.png"), size=1024)
    print("All textures built successfully in", OUT_DIR)


if __name__ == "__main__":
    main()
