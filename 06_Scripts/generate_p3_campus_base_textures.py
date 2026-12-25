"""
Generate Xiamen University Siming Campus Base Ground 2048x2048 5-Map CS2 PBR Atlas
=================================================================================
Produces the official CS2 v1.7.0f1 5-map PBR texture set for `XMUCampusBase`:
  - 04_ProjectFiles/XMUCampusBase/XMUCampusBase_BaseColor.png   (2048x2048 RGBA)
  - 04_ProjectFiles/XMUCampusBase/XMUCampusBase_Normal.png      (2048x2048 RGB, OpenGL +Y)
  - 04_ProjectFiles/XMUCampusBase/XMUCampusBase_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Gloss)
  - 04_ProjectFiles/XMUCampusBase/XMUCampusBase_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove)
  - 04_ProjectFiles/XMUCampusBase/XMUCampusBase_Emissive.png    (2048x2048 RGB, strictly 100% black!)
and mirrors identical backups to:
  - 03_Texture_Sources/P3_CampusBase/XMUCampusBase_*.png

UV Atlas Layout (Blender UV space, v=0 bottom, v=1 top):
  1. CAMPUS_TURF_GRASS        u[0.00..0.50] v[0.50..1.00] (1024x1024) Seamless Bermuda grass turf
  2. ASPHALT_MAIN             u[0.50..0.75] v[0.50..1.00] ( 512x1024) Main avenue asphalt + edge/center lines
  3. ASPHALT_COLLECTOR        u[0.75..1.00] v[0.50..1.00] ( 512x1024) Collector road asphalt + edge lines
  4. GRANITE_PLAZA_GRID       u[0.00..0.25] v[0.25..0.50] ( 512x 512) Pale Fujian granite plaza slabs
  5. GRANITE_PLAZA_CEREMONIAL u[0.25..0.50] v[0.25..0.50] ( 512x 512) Ceremonial granite plaza + grey bands
  6. BRICK_WALKWAY            u[0.50..0.75] v[0.25..0.50] ( 512x 512) Red-ochre campus promenade pavers
  7. PARK_GRAVEL_PATH         u[0.75..1.00] v[0.25..0.50] ( 512x 512) Warm decomposed-granite park trail
  8. GRANITE_CURB_WALL        u[0.00..0.25] v[0.00..0.25] ( 512x 512) Dressed granite curbs & coping
  9. WALL_BRICK_PANEL         u[0.25..0.50] v[0.00..0.25] ( 512x 512) Perimeter low-wall warm red brick
 10. POND_SLATE_LINER         u[0.50..0.75] v[0.00..0.25] ( 512x 512) Chemical Lake dark slate bed
 11. SHRUB_GROUNDCOVER        u[0.75..1.00] v[0.00..0.25] ( 512x 512) Subtropical manicured shrub canopy

Usage:
  py 06_Scripts/generate_p3_campus_base_textures.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ASSET_NAME = "XMUCampusBase"
SIZE = 2048

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
PROJ_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME
BACKUP_DIR = PROJECT_ROOT / "03_Texture_Sources" / "P3_CampusBase"


def seamless_noise(h: int, w: int, seed: int, sigma: float = 0.0) -> np.ndarray:
    """Generate toroidally seamless [0..1] float32 noise using periodic Gaussian filtering."""
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if sigma > 0.0:
        n = gaussian_filter(n, sigma=sigma, mode="wrap")
        mn, mx = float(n.min()), float(n.max())
        if mx - mn > 1e-6:
            n = (n - mn) / (mx - mn)
    return n


def seamless_fbm(h: int, w: int, seed: int, octaves: list[tuple[float, float]]) -> np.ndarray:
    """Multi-scale toroidally seamless fractal Brownian noise normalized to [0..1]."""
    acc = np.zeros((h, w), dtype=np.float32)
    w_sum = 0.0
    for idx, (sigma, weight) in enumerate(octaves):
        acc += seamless_noise(h, w, seed + idx * 17, sigma=sigma) * weight
        w_sum += weight
    acc /= max(w_sum, 1e-6)
    mn, mx = float(acc.min()), float(acc.max())
    return (acc - mn) / max(mx - mn, 1e-6)


def height_to_opengl_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    """Convert [0..1] float32 heightfield into OpenGL (+Y up) RGB uint8 normal map."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # Image Y grows downward -> OpenGL +Y points upward
    nz = np.ones_like(height)
    inv = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8)
    out = np.zeros((height.shape[0], height.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def uv_rect_to_px(u0: float, v0: float, u1: float, v1: float, size: int = SIZE):
    """Map Blender UV (u0,v0..u1,v1, v=0 bottom) -> numpy slice (y0, y1, x0, x1)."""
    x0 = int(round(u0 * size))
    x1 = int(round(u1 * size))
    y0 = int(round((1.0 - v1) * size))
    y1 = int(round((1.0 - v0) * size))
    return y0, y1, x0, x1


def main():
    PROJ_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    S = SIZE
    base = np.zeros((S, S, 4), dtype=np.uint8)
    base[:, :, :3] = (90, 114, 68)
    base[:, :, 3] = 255
    normal = np.full((S, S, 3), (128, 128, 255), dtype=np.uint8)
    mask = np.zeros((S, S, 4), dtype=np.uint8)
    mask[:, :, 3] = 36
    ctrl = np.zeros((S, S, 4), dtype=np.uint8)
    emis = np.zeros((S, S, 3), dtype=np.uint8)  # CS2 v1.7.0f1 STRICT ZERO-EMISSIVE!

    def put_region(
        u0: float, v0: float, u1: float, v1: float,
        rgb: np.ndarray,
        hmap: np.ndarray,
        normal_strength: float = 3.0,
        metal: int | np.ndarray = 0,
        coat: int | np.ndarray = 0,
        gloss: int | np.ndarray = 45,
        snow_rm: int | np.ndarray = 0,
    ):
        y0, y1, x0, x1 = uv_rect_to_px(u0, v0, u1, v1, S)
        base[y0:y1, x0:x1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        # Compute region-local OpenGL normal so neighboring regions NEVER bleed height edges!
        normal[y0:y1, x0:x1, :] = height_to_opengl_normal(np.clip(hmap, 0.0, 1.0), strength=normal_strength)
        mask[y0:y1, x0:x1, 0] = np.clip(metal, 0, 255).astype(np.uint8) if isinstance(metal, np.ndarray) else metal
        mask[y0:y1, x0:x1, 1] = np.clip(coat, 0, 255).astype(np.uint8) if isinstance(coat, np.ndarray) else coat
        mask[y0:y1, x0:x1, 2] = 0
        mask[y0:y1, x0:x1, 3] = np.clip(gloss, 0, 255).astype(np.uint8) if isinstance(gloss, np.ndarray) else gloss
        ctrl[y0:y1, x0:x1, 3] = np.clip(snow_rm, 0, 255).astype(np.uint8) if isinstance(snow_rm, np.ndarray) else snow_rm

    # =========================================================================
    # 1. CAMPUS_TURF_GRASS  u[0.00..0.50], v[0.50..1.00] -> 1024x1024
    # Subtropical Xiamen Bermuda campus lawn: 100% seamless periodic FBM,
    # ultra-smooth macro tone (zero aerial mirror-tiling!), rich blade detail
    # =========================================================================
    H, W = 1024, 1024
    n_macro = seamless_fbm(H, W, 101, [(64.0, 0.50), (24.0, 0.35), (9.0, 0.15)])
    n_mid = seamless_fbm(H, W, 131, [(4.2, 0.55), (1.6, 0.45)])
    n_blade = seamless_noise(H, W, 151, sigma=0.52)
    n_clover = seamless_fbm(H, W, 171, [(14.0, 0.6), (3.2, 0.4)])

    # Gentle warm coastal olive-emerald base (tight macro range prevents any visible grid across 832m!)
    r = 85.0 + (n_macro - 0.5) * 7.5 + (n_mid - 0.5) * 12.0 + (n_blade - 0.5) * 12.0 + (n_clover - 0.5) * 6.0
    g = 114.0 + (n_macro - 0.5) * 8.5 + (n_mid - 0.5) * 15.0 + (n_blade - 0.5) * 14.0 - (n_clover - 0.5) * 3.0
    b = 63.0 + (n_macro - 0.5) * 5.0 + (n_mid - 0.5) * 8.5 + (n_blade - 0.5) * 8.0
    dry_mask = n_clover > 0.79
    r = np.where(dry_mask, r + 7.0, r)
    g = np.where(dry_mask, g + 4.0, g)
    b = np.where(dry_mask, b - 2.0, b)
    rgb = np.stack([r, g, b], axis=-1)
    hmap = 0.50 + (n_mid - 0.5) * 0.20 + (n_blade - 0.5) * 0.34
    gloss = np.clip(24.0 + (n_mid - 0.5) * 10.0, 16, 38)
    put_region(0.00, 0.50, 0.50, 1.00, rgb, hmap, normal_strength=2.6, gloss=gloss, snow_rm=0)

    # =========================================================================
    # 2. ASPHALT_MAIN  u[0.50..0.75], v[0.50..1.00] -> 512x1024 (U across, V along)
    # Dark weathered university avenue asphalt with crisp white edge markings &
    # subtle warm-pale dashed center divider + realistic wheel-track wear
    # =========================================================================
    H, W = 1024, 512
    yy, xx = np.mgrid[0:H, 0:W]
    u_norm = xx / float(W)
    n_agg = seamless_noise(H, W, 201, sigma=0.45)
    n_med = seamless_fbm(H, W, 211, [(18.0, 0.5), (5.0, 0.5)])
    n_wear = seamless_noise(H, W, 221, sigma=28.0)

    # Subtle tire-track polishing in both lanes (centered around u=0.28 and u=0.72)
    track = np.exp(-((u_norm - 0.28) / 0.11) ** 2) + np.exp(-((u_norm - 0.72) / 0.11) ** 2)
    base_val = 58.0 + (n_med - 0.5) * 10.0 + (n_agg - 0.5) * 13.0 - track * 5.0 + (n_wear - 0.5) * 4.0
    rgb = np.stack([base_val, base_val + 2.0, base_val + 5.0], axis=-1)

    # Crisp edge sidelines (u in [0.065..0.095] and [0.905..0.935])
    edge_line = ((u_norm >= 0.065) & (u_norm <= 0.095)) | ((u_norm >= 0.905) & (u_norm <= 0.935))
    # Subtle granite gutter shoulder strips along very edges (u < 0.045 or u > 0.955)
    gutter = (u_norm < 0.045) | (u_norm > 0.955)
    # Dashed campus center divider (u in [0.486..0.514], 45% dash / 55% gap, periodic over 256px)
    dash_v = (yy % 256) < 112
    center_line = (u_norm >= 0.486) & (u_norm <= 0.514) & dash_v

    paint_wear = 0.88 + 0.12 * n_agg
    rgb[gutter] = np.stack([142.0 + (n_agg[gutter] - 0.5) * 14.0,
                            140.0 + (n_agg[gutter] - 0.5) * 14.0,
                            134.0 + (n_agg[gutter] - 0.5) * 14.0], axis=-1)
    rgb[edge_line] = np.stack([206.0 * paint_wear[edge_line],
                               204.0 * paint_wear[edge_line],
                               196.0 * paint_wear[edge_line]], axis=-1)
    rgb[center_line] = np.stack([204.0 * paint_wear[center_line],
                                 182.0 * paint_wear[center_line],
                                 118.0 * paint_wear[center_line]], axis=-1)

    hmap = 0.50 + (n_agg - 0.5) * 0.24 + (n_med - 0.5) * 0.08
    hmap[gutter] = 0.58 + (n_agg[gutter] - 0.5) * 0.10
    hmap[edge_line | center_line] += 0.03
    gloss = np.clip(36.0 + track * 18.0 + (n_med - 0.5) * 8.0, 26, 68)
    gloss[edge_line | center_line] = 52.0
    put_region(0.50, 0.50, 0.75, 1.00, rgb, hmap, normal_strength=2.4, gloss=gloss, snow_rm=0)

    # =========================================================================
    # 3. ASPHALT_COLLECTOR  u[0.75..1.00], v[0.50..1.00] -> 512x1024
    # Secondary campus asphalt road (no center divider, softer edge curb bands)
    # =========================================================================
    n_agg2 = seamless_noise(H, W, 301, sigma=0.45)
    n_med2 = seamless_fbm(H, W, 311, [(16.0, 0.5), (4.5, 0.5)])
    track2 = np.exp(-((u_norm - 0.34) / 0.14) ** 2) + np.exp(-((u_norm - 0.66) / 0.14) ** 2)
    val2 = 66.0 + (n_med2 - 0.5) * 10.0 + (n_agg2 - 0.5) * 12.0 - track2 * 4.5
    rgb = np.stack([val2 + 1.0, val2 + 2.5, val2 + 4.5], axis=-1)

    gutter2 = (u_norm < 0.055) | (u_norm > 0.945)
    edge2 = ((u_norm >= 0.072) & (u_norm <= 0.092)) | ((u_norm >= 0.908) & (u_norm <= 0.928))
    rgb[gutter2] = np.stack([152.0 + (n_agg2[gutter2] - 0.5) * 14.0,
                             149.0 + (n_agg2[gutter2] - 0.5) * 14.0,
                             142.0 + (n_agg2[gutter2] - 0.5) * 14.0], axis=-1)
    rgb[edge2] = np.stack([192.0 * (0.9 + 0.1 * n_agg2[edge2]),
                           190.0 * (0.9 + 0.1 * n_agg2[edge2]),
                           183.0 * (0.9 + 0.1 * n_agg2[edge2])], axis=-1)
    hmap = 0.50 + (n_agg2 - 0.5) * 0.22 + (n_med2 - 0.5) * 0.08
    hmap[gutter2] = 0.57 + (n_agg2[gutter2] - 0.5) * 0.10
    gloss = np.clip(34.0 + track2 * 14.0, 24, 58)
    put_region(0.75, 0.50, 1.00, 1.00, rgb, hmap, normal_strength=2.2, gloss=gloss, snow_rm=0)

    # =========================================================================
    # 4. GRANITE_PLAZA_GRID  u[0.00..0.25], v[0.25..0.50] -> 512x512
    # Pale Fujian dressed granite paving slabs (8x8 architectural slab grid)
    # =========================================================================
    H, W = 512, 512
    yy, xx = np.mgrid[0:H, 0:W]
    n_speck = seamless_noise(H, W, 401, sigma=0.35)
    n_stone = seamless_fbm(H, W, 411, [(14.0, 0.5), (3.5, 0.5)])
    tile_s = 64
    row_i = yy // tile_s
    col_i = xx // tile_s
    x_in = xx % tile_s
    y_in = yy % tile_s
    joint = (x_in < 2) | (y_in < 2) | (x_in >= tile_s - 1) | (y_in >= tile_s - 1)
    slab_tone = (((row_i * 19 + col_i * 31) % 13) / 13.0 - 0.5) * 0.08
    # Salt-and-pepper biotite speckles characteristic of Xiamen Fujian white granite
    biotite = np.where(n_speck < 0.08, -18.0, np.where(n_speck > 0.92, 8.0, 0.0))
    tone = 1.0 + slab_tone + (n_stone - 0.5) * 0.07
    rgb = np.stack([
        198.0 * tone + biotite,
        194.0 * tone + biotite,
        185.0 * tone + biotite,
    ], axis=-1)
    rgb[joint] *= 0.72
    hmap = np.where(joint, 0.25, 0.62 + (n_stone - 0.5) * 0.08 + (n_speck - 0.5) * 0.08)
    gloss = np.where(joint, 24, 68 + ((n_stone - 0.5) * 14).astype(np.int32))
    put_region(0.00, 0.25, 0.25, 0.50, rgb, hmap, normal_strength=2.8, gloss=gloss, snow_rm=0)

    # =========================================================================
    # 5. GRANITE_PLAZA_CEREMONIAL  u[0.25..0.50], v[0.25..0.50] -> 512x512
    # Continuous ceremonial Fujian granite promenade with sleek parallel grey
    # border bands along top/bottom V edges (tiles seamlessly along U!)
    # =========================================================================
    n_sp5 = seamless_noise(H, W, 501, sigma=0.35)
    n_st5 = seamless_fbm(H, W, 511, [(12.0, 0.5), (3.0, 0.5)])
    tile5 = 64
    r5 = yy // tile5
    c5 = xx // tile5
    xin5 = xx % tile5
    yin5 = yy % tile5
    joint5 = (xin5 < 2) | (yin5 < 2)
    # Parallel horizontal granite curb/accent bands along V edges (continuous when tiled along U!)
    is_band = (r5 == 0) | (r5 == 7)
    is_center_stripe = (r5 == 3) | (r5 == 4)
    biot5 = np.where(n_sp5 < 0.09, -16.0, np.where(n_sp5 > 0.92, 7.0, 0.0))
    sl5 = (((r5 * 17 + c5 * 23) % 11) / 11.0 - 0.5) * 0.06
    tone5 = 1.0 + sl5 + (n_st5 - 0.5) * 0.05
    rgb = np.stack([206.0 * tone5 + biot5, 201.0 * tone5 + biot5, 191.0 * tone5 + biot5], axis=-1)
    # Refined deeper dressed grey Fujian granite continuous edge trim bands
    rgb[is_band] = np.stack([
        164.0 * tone5[is_band] + biot5[is_band] * 0.8,
        161.0 * tone5[is_band] + biot5[is_band] * 0.8,
        155.0 * tone5[is_band] + biot5[is_band] * 0.8,
    ], axis=-1)
    # Subtle warm sunlit cream runner along middle promenade slabs
    rgb[is_center_stripe] *= np.array([1.02, 1.005, 0.975])
    rgb[joint5] *= 0.76
    hmap = np.where(joint5, 0.28, 0.64 + (n_st5 - 0.5) * 0.07 + (n_sp5 - 0.5) * 0.07)
    gloss = np.where(joint5, 28, np.where(is_band, 80, 72))
    put_region(0.25, 0.25, 0.50, 0.50, rgb, hmap, normal_strength=2.8, gloss=gloss, snow_rm=0)

    # =========================================================================
    # 6. BRICK_WALKWAY  u[0.50..0.75], v[0.25..0.50] -> 512x512
    # Classic XMU warm red-ochre pedestrian promenade brick pavers + stone edge
    # =========================================================================
    n_b6 = seamless_noise(H, W, 601, sigma=0.45)
    n_m6 = seamless_fbm(H, W, 611, [(10.0, 0.5), (3.0, 0.5)])
    bh, bw = 16, 32
    brow = yy // bh
    bx_shift = (xx + (brow % 2) * (bw // 2)) % bw
    bcol = (xx + (brow % 2) * (bw // 2)) // bw
    by_in = yy % bh
    mortar6 = (by_in < 2) | (bx_shift < 2)
    bvar = (((brow * 29 + bcol * 17) % 19) / 19.0 - 0.5) * 0.16
    shade6 = 1.0 + bvar + (n_m6 - 0.5) * 0.10 + (n_b6 - 0.5) * 0.08
    rgb = np.stack([156.0 * shade6, 94.0 * shade6, 73.0 * shade6], axis=-1)
    rgb[mortar6] = np.array([112.0, 102.0, 92.0])
    # Pale granite walkway border strips at left/right edges (u_local < 0.09 or > 0.91)
    u6 = xx / float(W)
    curb6 = (u6 < 0.09) | (u6 > 0.91)
    curb6_joint = curb6 & ((yy % 48) < 2)
    rgb[curb6] = np.stack([
        188.0 + (n_b6[curb6] - 0.5) * 14.0,
        184.0 + (n_b6[curb6] - 0.5) * 14.0,
        175.0 + (n_b6[curb6] - 0.5) * 14.0,
    ], axis=-1)
    rgb[curb6_joint] *= 0.72
    hmap = np.where(mortar6, 0.28, 0.60 + (n_b6 - 0.5) * 0.12 + bvar * 0.15)
    hmap[curb6] = 0.68 + (n_b6[curb6] - 0.5) * 0.08
    hmap[curb6_joint] = 0.30
    gloss = np.where(curb6, 62, np.where(mortar6, 22, 46))
    put_region(0.50, 0.25, 0.75, 0.50, rgb, hmap, normal_strength=3.0, gloss=gloss, snow_rm=0)

    # =========================================================================
    # 7. PARK_GRAVEL_PATH  u[0.75..1.00], v[0.25..0.50] -> 512x512
    # Warm buff decomposed-granite park gravel path for quiet garden trails
    # =========================================================================
    n_peb = seamless_noise(H, W, 701, sigma=0.45)
    n_grv = seamless_fbm(H, W, 711, [(14.0, 0.5), (3.5, 0.35), (1.0, 0.15)])
    rgb = np.stack([
        174.0 + (n_grv - 0.5) * 20.0 + (n_peb - 0.5) * 22.0,
        163.0 + (n_grv - 0.5) * 18.0 + (n_peb - 0.5) * 20.0,
        139.0 + (n_grv - 0.5) * 16.0 + (n_peb - 0.5) * 18.0,
    ], axis=-1)
    hmap = 0.50 + (n_peb - 0.5) * 0.36 + (n_grv - 0.5) * 0.16
    put_region(0.75, 0.25, 1.00, 0.50, rgb, hmap, normal_strength=3.4, gloss=30, snow_rm=0)

    # =========================================================================
    # 8. GRANITE_CURB_WALL  u[0.00..0.25], v[0.00..0.25] -> 512x512
    # Dressed Fujian granite curbs, lakeside coping & perimeter plinth ashlar
    # =========================================================================
    n_g8 = seamless_noise(H, W, 801, sigma=0.4)
    n_m8 = seamless_fbm(H, W, 811, [(12.0, 0.5), (3.0, 0.5)])
    ch8, cw8 = 64, 128
    r8 = yy // ch8
    xs8 = (xx + (r8 % 2) * (cw8 // 2)) % cw8
    c8 = (xx + (r8 % 2) * (cw8 // 2)) // cw8
    yi8 = yy % ch8
    j8 = (yi8 < 3) | (xs8 < 3)
    bv8 = (((r8 * 23 + c8 * 13) % 11) / 11.0 - 0.5) * 0.08
    t8 = 1.0 + bv8 + (n_m8 - 0.5) * 0.08
    biot8 = np.where(n_g8 < 0.08, -16.0, np.where(n_g8 > 0.92, 8.0, 0.0))
    rgb = np.stack([186.0 * t8 + biot8, 182.0 * t8 + biot8, 174.0 * t8 + biot8], axis=-1)
    rgb[j8] *= 0.68
    hmap = np.where(j8, 0.22, 0.65 + (n_g8 - 0.5) * 0.12 + (n_m8 - 0.5) * 0.08)
    put_region(0.00, 0.00, 0.25, 0.25, rgb, hmap, normal_strength=3.2, gloss=58, snow_rm=0)

    # =========================================================================
    # 9. WALL_BRICK_PANEL  u[0.25..0.50], v[0.00..0.25] -> 512x512
    # Minnan warm terracotta-red perimeter campus wall brickwork
    # =========================================================================
    n_g9 = seamless_noise(H, W, 901, sigma=0.45)
    n_m9 = seamless_fbm(H, W, 911, [(12.0, 0.5), (3.5, 0.5)])
    bh9, bw9 = 16, 48
    r9 = yy // bh9
    xs9 = (xx + (r9 % 2) * (bw9 // 2)) % bw9
    c9 = (xx + (r9 % 2) * (bw9 // 2)) // bw9
    yi9 = yy % bh9
    j9 = (yi9 < 2) | (xs9 < 2)
    bv9 = (((r9 * 19 + c9 * 31) % 17) / 17.0 - 0.5) * 0.16
    s9 = 1.0 + bv9 + (n_m9 - 0.5) * 0.10 + (n_g9 - 0.5) * 0.06
    rgb = np.stack([154.0 * s9, 82.0 * s9, 64.0 * s9], axis=-1)
    rgb[j9] = np.array([172.0, 165.0, 154.0])
    hmap = np.where(j9, 0.25, 0.62 + (n_g9 - 0.5) * 0.10)
    put_region(0.25, 0.00, 0.50, 0.25, rgb, hmap, normal_strength=3.0, gloss=42, snow_rm=0)

    # =========================================================================
    # 10. POND_SLATE_LINER  u[0.50..0.75], v[0.00..0.25] -> 512x512
    # Chemical Lake dark teal-charcoal natural stone basin floor (SnowRemove=255)
    # =========================================================================
    n_s10 = seamless_fbm(H, W, 1001, [(20.0, 0.45), (6.0, 0.35), (1.5, 0.20)])
    n_p10 = seamless_noise(H, W, 1011, sigma=0.6)
    rgb = np.stack([
        28.0 + (n_s10 - 0.5) * 14.0 + (n_p10 - 0.5) * 8.0,
        52.0 + (n_s10 - 0.5) * 18.0 + (n_p10 - 0.5) * 10.0,
        54.0 + (n_s10 - 0.5) * 16.0 + (n_p10 - 0.5) * 9.0,
    ], axis=-1)
    hmap = 0.50 + (n_s10 - 0.5) * 0.26 + (n_p10 - 0.5) * 0.20
    put_region(0.50, 0.00, 0.75, 0.25, rgb, hmap, normal_strength=2.5, gloss=110, snow_rm=255)

    # =========================================================================
    # 11. SHRUB_GROUNDCOVER  u[0.75..1.00], v[0.00..0.25] -> 512x512
    # Lush manicured subtropical campus hedge & floral shrub planter canopy
    # =========================================================================
    n_can = seamless_fbm(H, W, 1101, [(12.0, 0.40), (4.0, 0.35), (1.2, 0.25)])
    n_leaf = seamless_noise(H, W, 1111, sigma=0.75)
    n_flw = seamless_noise(H, W, 1121, sigma=1.1)
    r11 = 48.0 + (n_can - 0.5) * 26.0 + (n_leaf - 0.5) * 18.0
    g11 = 84.0 + (n_can - 0.5) * 34.0 + (n_leaf - 0.5) * 24.0
    b11 = 42.0 + (n_can - 0.5) * 18.0 + (n_leaf - 0.5) * 12.0
    # Subtle tiny Xiamen bougainvillea / phoenix-flower coral accents (~1.5% of canopy)
    flower = (n_flw > 0.87) & (n_can > 0.52)
    r11 = np.where(flower, 178.0, r11)
    g11 = np.where(flower, 68.0, g11)
    b11 = np.where(flower, 78.0, b11)
    rgb = np.stack([r11, g11, b11], axis=-1)
    hmap = 0.50 + (n_can - 0.5) * 0.42 + (n_leaf - 0.5) * 0.36
    put_region(0.75, 0.00, 1.00, 0.25, rgb, hmap, normal_strength=4.0, gloss=34, snow_rm=0)

    # =========================================================================
    # Strict CS2 v1.7.0f1 Invariant Assertions
    # =========================================================================
    assert int(emis.max()) == 0, "CS2 v1.7.0f1 violation: Emissive must be 100% pure black (0,0,0)!"
    assert int(mask[:, :, 2].max()) == 0, "CS2 MaskMap violation: Blue channel must be strictly 0!"
    assert base.shape == (SIZE, SIZE, 4) and normal.shape == (SIZE, SIZE, 3)

    outputs = [
        (f"{ASSET_NAME}_BaseColor.png", Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png", Image.fromarray(normal, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png", Image.fromarray(mask, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png", Image.fromarray(emis, mode="RGB")),
    ]

    for fname, img in outputs:
        for target_dir in (PROJ_DIR, BACKUP_DIR):
            out_path = target_dir / fname
            img.save(out_path, format="PNG")
            print(f"[WROTE] {out_path} ({img.size[0]}x{img.size[1]} {img.mode})")

    print(f"[OK] Generated 5x 2048x2048 CS2 PBR maps for {ASSET_NAME} (emis_max={int(emis.max())}, mask_B_max={int(mask[:,:,2].max())})")


if __name__ == "__main__":
    main()
