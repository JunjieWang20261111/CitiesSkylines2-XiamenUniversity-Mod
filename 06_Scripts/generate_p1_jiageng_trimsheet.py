"""
Generate Shared Xiamen University Jiageng Architectural Trim Sheet (5-Map CS2 PBR)
==================================================================================
Produces a master 2048x2048 5-map PBR Trim Sheet in:
  03_Texture_Sources/Base_Kits/XMUJiagengTrim_*.png
and exports Lanczos 2x-supersampled 1024x1024 CS2-ready 5-map sets into all 8
Tier 3 Modular Kit directories under 04_ProjectFiles/:
  1. XMUKitAcademicComplexL
  2. XMUKitAcademicHallM
  3. XMUKitCampusBlockM
  4. XMUKitDormBarL
  5. XMUKitDormBarM
  6. XMUKitDormBarS
  7. XMUKitPavilionS
  8. XMUKitVillaXS

All maps strictly comply with Cities: Skylines II official Asset Pipeline:
  - _BaseColor.png   (RGBA: RGB Albedo, A Opacity=255)
  - _Normal.png      (RGB: OpenGL +Y normal computed from real procedural heightfields)
  - _MaskMap.png     (RGBA: R=Metallic, G=Coat, B=0, A=Glossiness=1-Roughness)
  - _ControlMask.png (RGBA: RGB=0, A=SnowRemove: 255=No Snow, 0=Normal Snow)
  - _Emissive.png    (RGB: Tasteful warm corridor/veranda/transom night glow)

Usage:
  py 06_Scripts/generate_p1_jiageng_trimsheet.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
MASTER_DIR = PROJECT_ROOT / "03_Texture_Sources" / "Base_Kits"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"

MASTER_SIZE = 2048
EXPORT_SIZE = 1024  # 2x Lanczos supersampled from 2048 master -> crisp & VRAM-friendly across 8 kits

KIT_NAMES = [
    "XMUKitAcademicComplexL",
    "XMUKitAcademicHallM",
    "XMUKitCampusBlockM",
    "XMUKitDormBarL",
    "XMUKitDormBarM",
    "XMUKitDormBarS",
    "XMUKitPavilionS",
    "XMUKitVillaXS",
]


def make_noise(h: int, w: int, seed: int, blur: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if blur > 0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def height_to_opengl_normal(height: np.ndarray, strength: float = 3.2) -> np.ndarray:
    """Convert [0..1] float32 heightfield into OpenGL (+Y up) RGB uint8 normal map."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # Image Y grows down -> OpenGL +Y points up
    nz = np.ones_like(height)
    inv = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8)
    out = np.zeros((height.shape[0], height.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def uv_rect_to_px(u0: float, v0: float, u1: float, v1: float, size: int = MASTER_SIZE):
    """Map Blender UV (u0,v0..u1,v1, v=0 bottom) -> numpy slice (y0, y1, x0, x1)."""
    x0 = int(round(u0 * size))
    x1 = int(round(u1 * size))
    y0 = int(round((1.0 - v1) * size))
    y1 = int(round((1.0 - v0) * size))
    return y0, y1, x0, x1


def main():
    MASTER_DIR.mkdir(parents=True, exist_ok=True)
    S = MASTER_SIZE

    base = np.zeros((S, S, 4), dtype=np.uint8)
    base[:, :, :3] = (210, 202, 188)
    base[:, :, 3] = 255
    height = np.full((S, S), 0.5, dtype=np.float32)
    mask = np.zeros((S, S, 4), dtype=np.uint8)
    mask[:, :, 3] = 55
    ctrl = np.zeros((S, S, 4), dtype=np.uint8)
    emis = np.zeros((S, S, 3), dtype=np.uint8)

    def put_region(u0, v0, u1, v1, rgb, hmap, metal=0, coat=0, gloss=55, snow_rm=0, em=None):
        y0, y1, x0, x1 = uv_rect_to_px(u0, v0, u1, v1, S)
        base[y0:y1, x0:x1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        height[y0:y1, x0:x1] = np.clip(hmap, 0.0, 1.0)
        mask[y0:y1, x0:x1, 0] = metal
        mask[y0:y1, x0:x1, 1] = coat
        mask[y0:y1, x0:x1, 3] = gloss
        ctrl[y0:y1, x0:x1, 3] = snow_rm
        if em is not None:
            emis[y0:y1, x0:x1, :] = np.clip(em, 0, 255).astype(np.uint8)

    # ------------------------------------------------------------------
    # 1. GRANITE_ASHLAR (u: 0.00..0.50, v: 0.75..1.00) -> 1024x512 px
    # Warm pale Fujian dressed white granite ashlar courses
    # ------------------------------------------------------------------
    H, W = 512, 1024
    n_fine = make_noise(H, W, 101, blur=0.8)
    n_med = make_noise(H, W, 102, blur=5.0)
    yy, xx = np.mgrid[0:H, 0:W]
    course_h = 32
    block_w = 96
    row_id = yy // course_h
    x_shift = (xx + (row_id % 2) * (block_w // 2)) % block_w
    y_in = yy % course_h
    mortar = (y_in < 3) | (x_shift < 3)
    # Per-block warm mineral tone variation
    blk_seed = ((row_id * 37 + ((xx + (row_id % 2) * (block_w // 2)) // block_w) * 19) % 29) / 29.0
    tone = 0.92 + 0.09 * blk_seed + (n_med - 0.5) * 0.07 + (n_fine - 0.5) * 0.05
    rgb = np.stack([224 * tone, 217 * tone, 203 * tone], axis=-1)
    rgb[mortar] *= 0.74
    hmap = np.where(mortar, 0.28, 0.62 + (n_fine - 0.5) * 0.14 + (blk_seed - 0.5) * 0.06)
    put_region(0.0, 0.75, 0.5, 1.0, rgb, hmap, gloss=52, snow_rm=0)

    # ------------------------------------------------------------------
    # 2. ROOF_RED_TILE (u: 0.50..1.00, v: 0.75..1.00) -> 1024x512 px
    # Signature Jiageng warm terracotta-orange Minnan cylindrical barrel tiles
    # ------------------------------------------------------------------
    H, W = 512, 1024
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 201, blur=0.7)
    n_age = make_noise(H, W, 202, blur=8.0)
    flute_w = 16.0
    lap_h = 28.0
    phase_x = (xx % flute_w) / flute_w
    crest = np.sin(phase_x * np.pi)  # 0 in trough, 1 on barrel crest
    phase_y = (yy % lap_h) / lap_h
    lap_shadow = np.where(phase_y < 0.14, 0.72, 1.0)
    col_var = (((xx // int(flute_w)) * 13 + (yy // int(lap_h)) * 7) % 17) / 17.0
    shade = (0.76 + 0.28 * crest) * lap_shadow * (0.91 + 0.14 * col_var + (n_age - 0.5) * 0.16)
    # Warm Fujian clay terracotta (rich, authentic, never neon orange!)
    r_c = 186 * shade + (n_fine - 0.5) * 14
    g_c = 84 * shade + (n_fine - 0.5) * 8
    b_c = 54 * shade + (n_fine - 0.5) * 6
    rgb = np.stack([r_c, g_c, b_c], axis=-1)
    hmap = 0.25 + 0.58 * crest * np.where(phase_y < 0.14, 0.55, 1.0) + (n_fine - 0.5) * 0.06
    put_region(0.5, 0.75, 1.0, 1.0, rgb, hmap, coat=24, gloss=90, snow_rm=0)

    # ------------------------------------------------------------------
    # 3. RED_BRICK_WALL (u: 0.00..0.50, v: 0.50..0.75) -> 1024x512 px
    # Historic Minnan red-brick masonry (Furong / Lingfeng / Shijing dorms)
    # ------------------------------------------------------------------
    H, W = 512, 1024
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 301, blur=0.6)
    n_age = make_noise(H, W, 302, blur=7.0)
    bh, bw = 16, 48
    rid = yy // bh
    xs = (xx + (rid % 2) * (bw // 2)) % bw
    yi = yy % bh
    mortar = (yi < 2) | (xs < 2)
    bvar = ((rid * 23 + ((xx + (rid % 2) * (bw // 2)) // bw) * 11) % 19) / 19.0
    bt = 0.85 + 0.24 * bvar + (n_age - 0.5) * 0.14 + (n_fine - 0.5) * 0.08
    rgb = np.stack([166 * bt, 82 * bt, 62 * bt], axis=-1)
    rgb[mortar] = (196, 188, 174)
    hmap = np.where(mortar, 0.30, 0.64 + (n_fine - 0.5) * 0.12)
    put_region(0.0, 0.50, 0.5, 0.75, rgb, hmap, gloss=45, snow_rm=0)

    # ------------------------------------------------------------------
    # 4. CREAM_STUCCO (u: 0.50..0.75, v: 0.50..0.75) -> 512x512 px
    # Warm ivory stucco plaster upper stories with gentle coastal weathering
    # ------------------------------------------------------------------
    H, W = 512, 512
    n_fine = make_noise(H, W, 401, blur=1.0)
    n_big = make_noise(H, W, 402, blur=12.0)
    yy, _ = np.mgrid[0:H, 0:W]
    top_stain = 1.0 - 0.07 * np.exp(-yy / 55.0)
    t = (0.95 + (n_big - 0.5) * 0.07 + (n_fine - 0.5) * 0.04) * top_stain
    rgb = np.stack([234 * t, 224 * t, 206 * t], axis=-1)
    hmap = 0.50 + (n_fine - 0.5) * 0.08 + (n_big - 0.5) * 0.05
    put_region(0.5, 0.50, 0.75, 0.75, rgb, hmap, gloss=38, snow_rm=0)

    # ------------------------------------------------------------------
    # 5. ROOF_FLAT_TERRA (u: 0.75..1.00, v: 0.50..0.75) -> 512x512 px
    # Warm square terracotta roof terrace pavers
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 501, blur=0.8)
    n_med = make_noise(H, W, 502, blur=6.0)
    tile = 32
    seam = (yy % tile < 2) | (xx % tile < 2)
    tvar = (((yy // tile) * 17 + (xx // tile) * 31) % 13) / 13.0
    t = 0.90 + 0.14 * tvar + (n_med - 0.5) * 0.10
    rgb = np.stack([168 * t, 108 * t, 86 * t], axis=-1)
    rgb[seam] *= 0.72
    hmap = np.where(seam, 0.35, 0.58 + (n_fine - 0.5) * 0.08)
    put_region(0.75, 0.50, 1.0, 0.75, rgb, hmap, gloss=58, snow_rm=0)

    # ------------------------------------------------------------------
    # 6. GRANITE_PLINTH (u: 0.00..0.25, v: 0.25..0.50) -> 512x512 px
    # Heavy rusticated gray-beige granite base masonry
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 601, blur=0.8)
    n_med = make_noise(H, W, 602, blur=4.0)
    ch, cw = 48, 96
    rid = yy // ch
    xs = (xx + (rid % 2) * (cw // 2)) % cw
    yi = yy % ch
    joint = (yi < 5) | (xs < 5)
    bevel = (yi < 10) | (yi > ch - 6) | (xs < 10) | (xs > cw - 6)
    t = 0.88 + (n_med - 0.5) * 0.14 + (n_fine - 0.5) * 0.09
    rgb = np.stack([176 * t, 170 * t, 160 * t], axis=-1)
    rgb[joint] *= 0.62
    hmap = np.where(joint, 0.18, np.where(bevel, 0.48, 0.74 + (n_fine - 0.5) * 0.18))
    put_region(0.0, 0.25, 0.25, 0.50, rgb, hmap, gloss=42, snow_rm=0)

    # ------------------------------------------------------------------
    # 7. GRANITE_TRIM (u: 0.25..0.50, v: 0.25..0.50) -> 512x512 px
    # Smooth dressed white granite columns, pilasters, sills & cornices
    # ------------------------------------------------------------------
    H, W = 512, 512
    n_fine = make_noise(H, W, 701, blur=1.0)
    n_med = make_noise(H, W, 702, blur=8.0)
    yy, _ = np.mgrid[0:H, 0:W]
    mould = np.where((yy % 64 < 4) | (yy % 64 > 60), 0.90, 1.0)
    t = (0.96 + (n_med - 0.5) * 0.05 + (n_fine - 0.5) * 0.03) * mould
    rgb = np.stack([238 * t, 232 * t, 220 * t], axis=-1)
    hmap = np.where(mould < 0.95, 0.42, 0.60 + (n_fine - 0.5) * 0.05)
    put_region(0.25, 0.25, 0.50, 0.50, rgb, hmap, gloss=72, snow_rm=0)

    # ------------------------------------------------------------------
    # 8. CRIMSON_SHUTTER (u: 0.50..0.75, v: 0.25..0.50) -> 512x512 px
    # Iconic jujube-crimson louvered wooden shutters & doorway frames
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 801, blur=0.8)
    frame = (xx < 26) | (xx > W - 26) | (yy < 26) | (yy > H - 26) | (np.abs(xx - W // 2) < 12) | (np.abs(yy - H // 2) < 12)
    slat = ((yy % 14) / 14.0)
    slat_shade = 0.72 + 0.34 * slat
    shade = np.where(frame, 1.0, slat_shade) * (0.95 + (n_fine - 0.5) * 0.08)
    rgb = np.stack([128 * shade, 38 * shade, 34 * shade], axis=-1)
    hmap = np.where(frame, 0.75, 0.35 + 0.32 * slat)
    put_region(0.50, 0.25, 0.75, 0.50, rgb, hmap, coat=18, gloss=84, snow_rm=255)

    # ------------------------------------------------------------------
    # 9. BALCONY_RECESS (u: 0.75..1.00, v: 0.25..0.50) -> 512x512 px
    # Shaded dorm veranda recess with warm night corridor glow
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 901, blur=1.5)
    # Soft vertical gradient (darker under overhang at top, warm lit wall middle)
    grad = 0.55 + 0.45 * np.sin((yy / H) * np.pi)
    t = grad * (0.95 + (n_fine - 0.5) * 0.08)
    rgb = np.stack([168 * t, 152 * t, 134 * t], axis=-1)
    # Subtle warm corridor ceiling lights + recessed dorm door hint in _Emissive
    lamp = np.exp(-(((yy - H * 0.22) / 55.0) ** 2)) * (0.45 + 0.55 * np.cos((xx / W) * 4 * np.pi) ** 2)
    em = np.stack([165 * lamp, 124 * lamp, 68 * lamp], axis=-1)
    hmap = np.full((H, W), 0.45, dtype=np.float32) + (n_fine - 0.5) * 0.06
    put_region(0.75, 0.25, 1.0, 0.50, rgb, hmap, gloss=34, snow_rm=255, em=em)

    # ------------------------------------------------------------------
    # 10. RIDGE_SWALLOWTAIL (u: 0.00..0.25, v: 0.00..0.25) -> 512x512 px
    # White stucco & warm terracotta Jiageng roof ridge trim band
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 1001, blur=0.8)
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    # Top/bottom crisp cream-white stucco border, center warm red ridge body with subtle cobalt accent line
    rgb[:, :, :] = (238, 232, 220)
    mid = (yy > 110) & (yy < 402)
    rgb[mid] = (176, 78, 54)
    accent = ((yy >= 110) & (yy < 134)) | ((yy > 378) & (yy <= 402))
    rgb[accent] = (62, 104, 146)
    rgb += (n_fine[:, :, None] - 0.5) * 10.0
    hmap = np.where(mid, 0.52, 0.72) + (n_fine - 0.5) * 0.05
    put_region(0.0, 0.0, 0.25, 0.25, rgb, hmap, coat=20, gloss=86, snow_rm=0)

    # ------------------------------------------------------------------
    # 11. BALUSTRADE (u: 0.25..0.50, v: 0.00..0.25) -> 512x512 px
    # Granite balustrade with rhythmic recessed vertical balusters
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 1101, blur=0.9)
    rail = (yy < 96) | (yy > 420)
    pillar = (xx % 64 < 28) | (xx % 64 > 54)
    solid = rail | pillar
    t = 0.94 + (n_fine - 0.5) * 0.08
    rgb = np.where(
        solid[:, :, None],
        np.stack([228 * t, 221 * t, 208 * t], axis=-1),
        np.stack([112 * t, 106 * t, 98 * t], axis=-1),
    )
    hmap = np.where(solid, 0.74, 0.22) + (n_fine - 0.5) * 0.06
    put_region(0.25, 0.0, 0.50, 0.25, rgb, hmap, gloss=58, snow_rm=255)

    # ------------------------------------------------------------------
    # 12. GABLE_CRIMSON (u: 0.50..0.75, v: 0.00..0.25) -> 512x512 px
    # Vermilion-crimson timber gable fascia & clerestory vent slats
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 1201, blur=0.8)
    rib = (xx % 32 < 6) | (yy < 40) | (yy > H - 40)
    t = np.where(rib, 1.04, 0.86) * (0.95 + (n_fine - 0.5) * 0.08)
    rgb = np.stack([152 * t, 54 * t, 42 * t], axis=-1)
    hmap = np.where(rib, 0.70, 0.42)
    em = np.zeros((H, W, 3), dtype=np.float32)
    glow = (yy > H - 80)
    em[glow] = (46, 30, 14)
    put_region(0.50, 0.0, 0.75, 0.25, rgb, hmap, coat=12, gloss=70, snow_rm=255, em=em)

    # ------------------------------------------------------------------
    # 13. DARK_METAL (u: 0.75..1.00, v: 0.00..0.25) -> 512x512 px
    # Dark bronze/charcoal window frames, louvers, HVAC vents & rails
    # ------------------------------------------------------------------
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_fine = make_noise(H, W, 1301, blur=0.6)
    louver = (yy % 16 < 4)
    t = np.where(louver, 0.76, 1.0) * (0.94 + (n_fine - 0.5) * 0.08)
    rgb = np.stack([62 * t, 58 * t, 56 * t], axis=-1)
    hmap = np.where(louver, 0.36, 0.62)
    put_region(0.75, 0.0, 1.0, 0.25, rgb, hmap, metal=175, gloss=138, snow_rm=255)

    # Compute OpenGL +Y normal map from unified heightfield
    normal = height_to_opengl_normal(height, strength=3.4)

    master_imgs = {
        "BaseColor":   Image.fromarray(base, mode="RGBA"),
        "Normal":      Image.fromarray(normal, mode="RGB"),
        "MaskMap":     Image.fromarray(mask, mode="RGBA"),
        "ControlMask": Image.fromarray(ctrl, mode="RGBA"),
        "Emissive":    Image.fromarray(emis, mode="RGB"),
    }

    # Save 2048x2048 master Trim Sheet
    for suffix, img in master_imgs.items():
        mp = MASTER_DIR / f"XMUJiagengTrim_{suffix}.png"
        img.save(mp, format="PNG")
        print(f"[MASTER 2K] {mp} ({img.size[0]}x{img.size[1]} {img.mode})")

    # Lanczos 2x-supersampled 1024x1024 export into all 8 Tier 3 Kit asset folders
    scaled_imgs = {
        suffix: img.resize((EXPORT_SIZE, EXPORT_SIZE), Image.Resampling.LANCZOS)
        for suffix, img in master_imgs.items()
    }
    for kit in KIT_NAMES:
        kdir = PROJ_ROOT / kit
        kdir.mkdir(parents=True, exist_ok=True)
        for suffix, img in scaled_imgs.items():
            img.save(kdir / f"{kit}_{suffix}.png", format="PNG")
        print(f"[EXPORT 1K] {kdir} (5 CS2 PBR maps written)")


if __name__ == "__main__":
    main()
