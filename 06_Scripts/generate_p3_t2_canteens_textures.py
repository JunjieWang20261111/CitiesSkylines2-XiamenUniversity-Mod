"""
Generate 2048x2048 CS2 5-Map PBR Atlas for XMUTier2CanteensFurong
=================================================================
Dedicated 2048x2048 5-map CS2 PBR texture atlas for Phase 3 Tier 2 Canteens &
Furong 3 Cluster (5 buildings: 芙蓉三, 勤业餐厅, 芙蓉餐厅, 南光餐厅, 东苑餐厅).

CS2 v1.7.0f1 STRICT INVARIANTS:
  - Emissive is 100% pure black (0, 0, 0) (assert int(emis.max()) == 0).
    Zero daytime bloom / zero emissive plaques; all nighttime glow comes from
    native CS2 XMUTier2CanteensFurong_Win.fbx parallax windows.
  - Normal is OpenGL (+Y up) RGB, computed per-tile with edge-clamping so zero
    border normal bleeding occurs between adjacent atlas regions.
  - MaskMap is RGBA: R=Metallic, G=Coat, B=0 (strictly black), A=Glossiness.
  - ControlMask is RGBA: RGB=0, A=SnowRemove (255=NoSnow on shaded arcades,
    under-bridges, verandas, louvers & signage plaques).

Outputs (saved to BOTH 04_ProjectFiles/XMUTier2CanteensFurong/ AND backup
03_Texture_Sources/P3_Tier2_CanteensFurong/):
  XMUTier2CanteensFurong_BaseColor.png   (2048x2048 RGBA)
  XMUTier2CanteensFurong_Normal.png      (2048x2048 RGB, OpenGL +Y)
  XMUTier2CanteensFurong_MaskMap.png     (2048x2048 RGBA)
  XMUTier2CanteensFurong_ControlMask.png (2048x2048 RGBA)
  XMUTier2CanteensFurong_Emissive.png    (2048x2048 RGB, strictly all 0)
"""

from __future__ import annotations

import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SIZE = 2048
ASSET_NAME = "XMUTier2CanteensFurong"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME)
BACKUP_DIR = os.path.join(PROJECT_ROOT, "03_Texture_Sources", "P3_Tier2_CanteensFurong")


def make_noise(h: int, w: int, seed: int, blur: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if blur > 0.0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def tile_height_to_opengl_normal(hmap: np.ndarray, strength: float = 4.0) -> np.ndarray:
    """Convert a single tile float32 heightmap [0..1] to OpenGL (+Y) RGB normal with edge clamping."""
    hp = np.pad(hmap, ((1, 1), (1, 1)), mode="edge")
    gx = (hp[1:-1, 2:] - hp[1:-1, :-2]) * 0.5 * strength
    gy = (hp[2:, 1:-1] - hp[:-2, 1:-1]) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y up (top-to-bottom py increases downward -> +gy flips to +Y)
    nz = np.ones_like(hmap, dtype=np.float32)
    inv = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8)
    out = np.empty((hmap.shape[0], hmap.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_spaced_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    cx: float,
    cy: float,
    font: ImageFont.FreeTypeFont,
    fill,
    letter_spacing: int = 28,
    stroke_width: int = 0,
    stroke_fill=None,
):
    """Draw horizontally spaced Chinese plaque text centered precisely at (cx, cy)."""
    chars = list(text)
    widths = []
    heights = []
    tops = []
    for ch in chars:
        bb = draw.textbbox((0, 0), ch, font=font, stroke_width=stroke_width)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])
        tops.append(bb[1])
    total_w = sum(widths) + letter_spacing * max(0, len(chars) - 1)
    max_h = max(heights) if heights else 0
    cur_x = cx - total_w * 0.5
    for idx, ch in enumerate(chars):
        bb = draw.textbbox((0, 0), ch, font=font, stroke_width=stroke_width)
        ch_y = cy - max_h * 0.5 - tops[idx] + (max_h - heights[idx]) * 0.5
        draw.text(
            (cur_x - bb[0], ch_y),
            ch,
            font=font,
            fill=fill,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )
        cur_x += widths[idx] + letter_spacing


def generate_atlas():
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    normal = np.full((SIZE, SIZE, 3), (128, 128, 255), dtype=np.uint8)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 56, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # =========================================================================
    # 1. ROOF_EMERALD_TILE: px [0:1024], py [0:512] -> u [0..0.5], v [0.75..1.0]
    # Lush emerald-green glazed cylindrical ceramic tiles (M1/P2A tone lock!)
    # Used for Furong 3 5-section Xieshan roof & Qinye curved emerald roof ring
    # =========================================================================
    w, h = 1024, 512
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    n_e = make_noise(h, w, seed=101, blur=1.0)
    n_e_var = make_noise(h, w, seed=102, blur=6.0)

    phase = (xx * 64.0) % 1.0
    is_barrel = phase < 0.74
    barrel_arc = np.where(is_barrel, np.sin(np.clip(phase / 0.74, 0, 1) * np.pi), 0.0)
    pan_arc = np.where(~is_barrel, -0.35 * np.sin(np.clip((phase - 0.74) / 0.26, 0, 1) * np.pi), 0.0)
    course = (yy * 22.0) % 1.0
    lap = (course > 0.89).astype(np.float32)

    h_em = 0.40 + barrel_arc * 0.44 + pan_arc * 0.14 + (1.0 - course) * 0.16 + (n_e - 0.5) * 0.03
    r_em = np.where(is_barrel, 36 + barrel_arc * 24, 96 + pan_arc * 14) + (n_e_var - 0.5) * 14 + (n_e - 0.5) * 10 - lap * 22
    g_em = np.where(is_barrel, 114 + barrel_arc * 40, 78 + pan_arc * 12) + (n_e_var - 0.5) * 16 + (n_e - 0.5) * 12 - lap * 28
    b_em = np.where(is_barrel, 92 + barrel_arc * 30, 62 + pan_arc * 10) + (n_e_var - 0.5) * 14 + (n_e - 0.5) * 10 - lap * 22

    # Crisp golden-ochre glazed ceramic drip-tile border at eave bottom edge (py ~ 468..512)
    eave_band = yy > 0.91
    r_em = np.where(eave_band, 184 + barrel_arc * 20, r_em)
    g_em = np.where(eave_band, 138 + barrel_arc * 16, g_em)
    b_em = np.where(eave_band, 54 + barrel_arc * 10, b_em)

    base[0:512, 0:1024, 0] = np.clip(r_em, 0, 255).astype(np.uint8)
    base[0:512, 0:1024, 1] = np.clip(g_em, 0, 255).astype(np.uint8)
    base[0:512, 0:1024, 2] = np.clip(b_em, 0, 255).astype(np.uint8)
    normal[0:512, 0:1024] = tile_height_to_opengl_normal(h_em, strength=4.8)
    coat[0:512, 0:1024] = np.where(is_barrel, 155, 55).astype(np.uint8)
    gloss[0:512, 0:1024] = np.where(is_barrel, 166, 88).astype(np.uint8)

    # =========================================================================
    # 2. ROOF_ORANGE_TILE: px [1024:2048], py [0:512] -> u [0.5..1.0], v [0.75..1.0]
    # Warm orange-red corrugated terracotta tiles (Nanguang Canteen pitched roof)
    # =========================================================================
    n_o = make_noise(h, w, seed=201, blur=1.0)
    n_o_var = make_noise(h, w, seed=202, blur=7.0)
    rphase = (xx * 64.0) % 1.0
    crest = np.where(rphase < 0.50, np.sin(rphase / 0.50 * np.pi), 0.14 * np.sin((rphase - 0.50) / 0.50 * np.pi))
    rcourse = (yy * 22.0) % 1.0
    rlap = (rcourse > 0.87).astype(np.float32)

    h_or = 0.36 + crest * 0.44 + (1.0 - rcourse) * 0.20 + (n_o - 0.5) * 0.04
    r_or = 188 + crest * 32 + (n_o_var - 0.5) * 20 + (n_o - 0.5) * 14 - rlap * 38
    g_or = 84 + crest * 22 + (n_o_var - 0.5) * 14 + (n_o - 0.5) * 10 - rlap * 24
    b_or = 46 + crest * 12 + (n_o_var - 0.5) * 10 + (n_o - 0.5) * 8 - rlap * 15

    base[0:512, 1024:2048, 0] = np.clip(r_or, 0, 255).astype(np.uint8)
    base[0:512, 1024:2048, 1] = np.clip(g_or, 0, 255).astype(np.uint8)
    base[0:512, 1024:2048, 2] = np.clip(b_or, 0, 255).astype(np.uint8)
    normal[0:512, 1024:2048] = tile_height_to_opengl_normal(h_or, strength=4.5)
    coat[0:512, 1024:2048] = 30
    gloss[0:512, 1024:2048] = np.clip(82 + crest * 20, 62, 112).astype(np.uint8)

    # =========================================================================
    # 3. RED_BRICK_MINNAN: px [0:512], py [512:1024] -> u [0..0.25], v [0.50..0.75]
    # Iconic Minnan red facing brick (Furong 3, Qinye, Furong, Nanguang base, Dongyuan)
    # =========================================================================
    bw, bh = 512, 512
    n_bf = make_noise(bh, bw, seed=301, blur=0.8)
    n_bm = make_noise(bh, bw, seed=302, blur=4.0)
    r_bk = 186 + (n_bf - 0.5) * 16 + (n_bm - 0.5) * 14
    g_bk = 92 + (n_bf - 0.5) * 12 + (n_bm - 0.5) * 10
    b_bk = 70 + (n_bf - 0.5) * 10 + (n_bm - 0.5) * 8
    h_bk = 0.68 + (n_bf - 0.5) * 0.08

    row_h, col_w = 16, 48
    rng_bk = np.random.default_rng(303)
    for row in range(bh // row_h):
        y0, y1 = row * row_h, (row + 1) * row_h
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, bw // col_w + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(bw, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            tone = rng_bk.uniform(-14.0, 12.0)
            r_bk[y0:y1, x0:x1] += tone
            g_bk[y0:y1, x0:x1] += tone * 0.62
            b_bk[y0:y1, x0:x1] += tone * 0.50
            if x0 > 0:
                r_bk[y0:y1, x0:min(bw, x0 + 2)] = 192
                g_bk[y0:y1, x0:min(bw, x0 + 2)] = 184
                b_bk[y0:y1, x0:min(bw, x0 + 2)] = 172
                h_bk[y0:y1, x0:min(bw, x0 + 2)] = 0.24
        r_bk[y0:y0 + 2, :] = 192
        g_bk[y0:y0 + 2, :] = 184
        b_bk[y0:y0 + 2, :] = 172
        h_bk[y0:y0 + 2, :] = 0.22

    base[512:1024, 0:512, 0] = np.clip(r_bk, 0, 255).astype(np.uint8)
    base[512:1024, 0:512, 1] = np.clip(g_bk, 0, 255).astype(np.uint8)
    base[512:1024, 0:512, 2] = np.clip(b_bk, 0, 255).astype(np.uint8)
    normal[512:1024, 0:512] = tile_height_to_opengl_normal(h_bk, strength=4.2)
    gloss[512:1024, 0:512] = np.clip(46 + (n_bf - 0.5) * 18, 28, 74).astype(np.uint8)

    # =========================================================================
    # 4. GRANITE_WHITE: px [512:1024], py [512:1024] -> u [0.25..0.50], v [0.50..0.75]
    # Dressed Fujian white-grey granite ashlar & columns
    # =========================================================================
    n_gf = make_noise(512, 512, seed=401, blur=0.8)
    n_gm = make_noise(512, 512, seed=402, blur=4.0)
    r_gr = 208 + (n_gf - 0.5) * 16 + (n_gm - 0.5) * 12
    g_gr = 203 + (n_gf - 0.5) * 15 + (n_gm - 0.5) * 11
    b_gr = 190 + (n_gf - 0.5) * 14 + (n_gm - 0.5) * 10
    h_gr = 0.62 + (n_gf - 0.5) * 0.08

    grow_h, gcol_w = 48, 96
    rng_gr = np.random.default_rng(403)
    for row in range(512 // grow_h + 1):
        y0, y1 = row * grow_h, min(512, (row + 1) * grow_h)
        if y0 >= 512:
            break
        off = (gcol_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, 512 // gcol_w + 2):
            x0 = max(0, col * gcol_w + off)
            x1 = min(512, (col + 1) * gcol_w + off)
            if x1 <= x0:
                continue
            t = rng_gr.uniform(-7.0, 7.0)
            r_gr[y0:y1, x0:x1] += t
            g_gr[y0:y1, x0:x1] += t * 0.96
            b_gr[y0:y1, x0:x1] += t * 0.90
            if x0 > 0:
                r_gr[y0:y1, x0:min(512, x0 + 3)] -= 28
                g_gr[y0:y1, x0:min(512, x0 + 3)] -= 28
                b_gr[y0:y1, x0:min(512, x0 + 3)] -= 26
                h_gr[y0:y1, x0:min(512, x0 + 3)] = 0.28
        r_gr[y0:min(512, y0 + 3), :] -= 30
        g_gr[y0:min(512, y0 + 3), :] -= 30
        b_gr[y0:min(512, y0 + 3), :] -= 28
        h_gr[y0:min(512, y0 + 3), :] = 0.26

    base[512:1024, 512:1024, 0] = np.clip(r_gr, 0, 255).astype(np.uint8)
    base[512:1024, 512:1024, 1] = np.clip(g_gr, 0, 255).astype(np.uint8)
    base[512:1024, 512:1024, 2] = np.clip(b_gr, 0, 255).astype(np.uint8)
    normal[512:1024, 512:1024] = tile_height_to_opengl_normal(h_gr, strength=3.6)
    gloss[512:1024, 512:1024] = 58

    # =========================================================================
    # 5. CONCRETE_PALE: px [1024:1536], py [512:1024] -> u [0.50..0.75], v [0.50..0.75]
    # Crisp bright white stucco & pale architectural concrete (Nanguang, Furong, Qinye)
    # =========================================================================
    n_cf = make_noise(512, 512, seed=501, blur=1.2)
    n_cm = make_noise(512, 512, seed=502, blur=8.0)
    r_co = 232 + (n_cf - 0.5) * 9 + (n_cm - 0.5) * 8
    g_co = 230 + (n_cf - 0.5) * 9 + (n_cm - 0.5) * 8
    b_co = 224 + (n_cf - 0.5) * 8 + (n_cm - 0.5) * 7
    h_co = 0.54 + (n_cf - 0.5) * 0.04
    # Very subtle architectural panel joints
    for py_seam in (128, 256, 384):
        r_co[py_seam:py_seam + 2, :] -= 10
        g_co[py_seam:py_seam + 2, :] -= 10
        b_co[py_seam:py_seam + 2, :] -= 9
        h_co[py_seam:py_seam + 2, :] = 0.42
    for px_seam in (128, 256, 384):
        r_co[:, px_seam:px_seam + 2] -= 8
        g_co[:, px_seam:px_seam + 2] -= 8
        b_co[:, px_seam:px_seam + 2] -= 7
        h_co[:, px_seam:px_seam + 2] = 0.44

    base[512:1024, 1024:1536, 0] = np.clip(r_co, 0, 255).astype(np.uint8)
    base[512:1024, 1024:1536, 1] = np.clip(g_co, 0, 255).astype(np.uint8)
    base[512:1024, 1024:1536, 2] = np.clip(b_co, 0, 255).astype(np.uint8)
    normal[512:1024, 1024:1536] = tile_height_to_opengl_normal(h_co, strength=2.0)
    gloss[512:1024, 1024:1536] = 52

    # =========================================================================
    # 6. CREAM_CERAMIC_TILE: px [1536:2048], py [512:1024] -> u [0.75..1.0], v [0.50..0.75]
    # Vertical rectangular cream ceramic facade tiles (Dongyuan Canteen 2F-3F!)
    # =========================================================================
    n_tc = make_noise(512, 512, seed=601, blur=0.9)
    r_ct = 228 + (n_tc - 0.5) * 10
    g_ct = 222 + (n_tc - 0.5) * 10
    b_ct = 210 + (n_tc - 0.5) * 9
    h_ct = 0.65 + (n_tc - 0.5) * 0.04
    rng_ct = np.random.default_rng(602)
    tw_px, th_px = 16, 48  # Tall narrow vertical ceramic tiles matching photo 04_东苑餐厅_02!
    for ty in range(0, 512, th_px):
        y1 = min(512, ty + th_px)
        for tx in range(0, 512, tw_px):
            x1 = min(512, tx + tw_px)
            t = rng_ct.uniform(-5.5, 5.5)
            r_ct[ty:y1, tx:x1] += t
            g_ct[ty:y1, tx:x1] += t * 0.96
            b_ct[ty:y1, tx:x1] += t * 0.90
            r_ct[ty:y1, tx:tx + 2] -= 36
            g_ct[ty:y1, tx:tx + 2] -= 36
            b_ct[ty:y1, tx:tx + 2] -= 34
            h_ct[ty:y1, tx:tx + 2] = 0.25
        r_ct[ty:ty + 2, :] -= 38
        g_ct[ty:ty + 2, :] -= 38
        b_ct[ty:ty + 2, :] -= 36
        h_ct[ty:ty + 2, :] = 0.24

    base[512:1024, 1536:2048, 0] = np.clip(r_ct, 0, 255).astype(np.uint8)
    base[512:1024, 1536:2048, 1] = np.clip(g_ct, 0, 255).astype(np.uint8)
    base[512:1024, 1536:2048, 2] = np.clip(b_ct, 0, 255).astype(np.uint8)
    normal[512:1024, 1536:2048] = tile_height_to_opengl_normal(h_ct, strength=3.4)
    coat[512:1024, 1536:2048] = 52
    gloss[512:1024, 1536:2048] = 122

    # =========================================================================
    # 7. ROOF_CONCRETE_DECK: px [0:512], py [1024:1536] -> u [0..0.25], v [0.25..0.50]
    # Flat weathered architectural concrete roof deck (Furong Canteen)
    # =========================================================================
    n_df = make_noise(512, 512, seed=701, blur=1.5)
    n_dm = make_noise(512, 512, seed=702, blur=10.0)
    r_dk = 166 + (n_df - 0.5) * 16 + (n_dm - 0.5) * 26
    g_dk = 163 + (n_df - 0.5) * 15 + (n_dm - 0.5) * 25
    b_dk = 154 + (n_df - 0.5) * 14 + (n_dm - 0.5) * 22
    h_dk = 0.52 + (n_df - 0.5) * 0.08
    for s in range(0, 512, 64):
        r_dk[s:s + 2, :] -= 18
        g_dk[s:s + 2, :] -= 18
        b_dk[s:s + 2, :] -= 16
        r_dk[:, s:s + 2] -= 18
        g_dk[:, s:s + 2] -= 18
        b_dk[:, s:s + 2] -= 16
        h_dk[s:s + 2, :] = 0.34
        h_dk[:, s:s + 2] = 0.34

    base[1024:1536, 0:512, 0] = np.clip(r_dk, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(g_dk, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(b_dk, 0, 255).astype(np.uint8)
    normal[1024:1536, 0:512] = tile_height_to_opengl_normal(h_dk, strength=2.6)
    gloss[1024:1536, 0:512] = 38

    # =========================================================================
    # 8. ROOF_DONGYUAN_WARM: px [512:1024], py [1024:1536] -> u [0.25..0.50], v [0.25..0.50]
    # Warm terracotta-clay flat roof deck (Dongyuan Canteen, verified on 92_东区卫星俯视)
    # =========================================================================
    n_wf = make_noise(512, 512, seed=801, blur=1.4)
    n_wm = make_noise(512, 512, seed=802, blur=9.0)
    r_dw = 178 + (n_wf - 0.5) * 16 + (n_wm - 0.5) * 24
    g_dw = 108 + (n_wf - 0.5) * 14 + (n_wm - 0.5) * 18
    b_dw = 82 + (n_wf - 0.5) * 12 + (n_wm - 0.5) * 14
    h_dw = 0.52 + (n_wf - 0.5) * 0.08
    for s in range(0, 512, 64):
        r_dw[s:s + 2, :] -= 16
        g_dw[s:s + 2, :] -= 14
        b_dw[s:s + 2, :] -= 12
        h_dw[s:s + 2, :] = 0.36
    base[1024:1536, 512:1024, 0] = np.clip(r_dw, 0, 255).astype(np.uint8)
    base[1024:1536, 512:1024, 1] = np.clip(g_dw, 0, 255).astype(np.uint8)
    base[1024:1536, 512:1024, 2] = np.clip(b_dw, 0, 255).astype(np.uint8)
    normal[1024:1536, 512:1024] = tile_height_to_opengl_normal(h_dw, strength=2.4)
    gloss[1024:1536, 512:1024] = 44

    # =========================================================================
    # 9a. TERRACOTTA_BAND: px [1024:1280], py [1024:1280] -> u [0.50..0.625], v [0.375..0.50]
    # Signature Nanguang Canteen horizontal orange-terracotta stripe (photo 03_南光餐厅_01)
    # =========================================================================
    n_tb = make_noise(256, 256, seed=901, blur=1.6)
    base[1024:1280, 1024:1280, 0] = np.clip(200 + (n_tb - 0.5) * 12, 0, 255).astype(np.uint8)
    base[1024:1280, 1024:1280, 1] = np.clip(108 + (n_tb - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1024:1280, 1024:1280, 2] = np.clip(58 + (n_tb - 0.5) * 8, 0, 255).astype(np.uint8)
    normal[1024:1280, 1024:1280] = tile_height_to_opengl_normal(0.50 + (n_tb - 0.5) * 0.04, strength=1.8)
    gloss[1024:1280, 1024:1280] = 48

    # =========================================================================
    # 9b. DARK_STEEL_SOFFIT: px [1024:1152], py [1280:1536] -> u [0.50..0.5625], v [0.25..0.375]
    # Charcoal architectural steel trusses, dark shadowed eave soffits & door frames
    # =========================================================================
    n_st = make_noise(256, 128, seed=911, blur=1.0)
    base[1280:1536, 1024:1152, 0] = np.clip(56 + (n_st - 0.5) * 12, 0, 255).astype(np.uint8)
    base[1280:1536, 1024:1152, 1] = np.clip(58 + (n_st - 0.5) * 12, 0, 255).astype(np.uint8)
    base[1280:1536, 1024:1152, 2] = np.clip(62 + (n_st - 0.5) * 12, 0, 255).astype(np.uint8)
    normal[1280:1536, 1024:1152] = tile_height_to_opengl_normal(0.50 + (n_st - 0.5) * 0.05, strength=2.2)
    metal[1280:1536, 1024:1152] = 150
    gloss[1280:1536, 1024:1152] = 112
    snow_rm[1280:1536, 1024:1152] = 255

    # =========================================================================
    # 9c. PLANTER_FOLIAGE: px [1152:1280], py [1280:1536] -> u [0.5625..0.625], v [0.25..0.375]
    # Lush subtropical foliage for Furong Canteen's iconic curved 2F planter balcony
    # =========================================================================
    n_pl1 = make_noise(256, 128, seed=921, blur=0.8)
    n_pl2 = make_noise(256, 128, seed=922, blur=3.2)
    base[1280:1536, 1152:1280, 0] = np.clip(54 + (n_pl1 - 0.5) * 32 + (n_pl2 - 0.5) * 26, 0, 255).astype(np.uint8)
    base[1280:1536, 1152:1280, 1] = np.clip(106 + (n_pl1 - 0.5) * 44 + (n_pl2 - 0.5) * 38, 0, 255).astype(np.uint8)
    base[1280:1536, 1152:1280, 2] = np.clip(48 + (n_pl1 - 0.5) * 24 + (n_pl2 - 0.5) * 20, 0, 255).astype(np.uint8)
    normal[1280:1536, 1152:1280] = tile_height_to_opengl_normal(n_pl1 * 0.6 + n_pl2 * 0.4, strength=4.0)
    gloss[1280:1536, 1152:1280] = 52
    snow_rm[1280:1536, 1152:1280] = 255

    # =========================================================================
    # 10. RIDGE_BLUE_WHITE: px [1280:1536], py [1024:1280] -> u [0.625..0.75], v [0.375..0.50]
    # Blue-white ceramic key-fret ridge frieze (Furong 3 5-pavilion ridges & Qinye coping)
    # =========================================================================
    img_rg = Image.new("RGB", (256, 256), (234, 238, 242))
    drg = ImageDraw.Draw(img_rg)
    drg.rectangle([0, 0, 256, 44], fill=(236, 240, 244))
    drg.rectangle([0, 44, 256, 142], fill=(42, 92, 174))
    for x in range(6, 256, 36):
        drg.rectangle([x, 54, x + 26, 132], outline=(234, 240, 246), width=3)
        drg.rectangle([x + 7, 64, x + 19, 122], outline=(234, 240, 246), width=2)
        drg.rectangle([x + 11, 78, x + 15, 108], fill=(220, 184, 86))
    drg.rectangle([0, 142, 256, 166], fill=(216, 178, 84))
    drg.rectangle([0, 166, 256, 210], fill=(166, 52, 46))
    drg.rectangle([0, 210, 256, 256], fill=(224, 228, 232))
    arr_rg = np.array(img_rg, dtype=np.uint8)
    base[1024:1280, 1280:1536, :3] = arr_rg
    h_rg = np.mean(arr_rg.astype(np.float32), axis=2) / 255.0 * 0.35 + 0.45
    normal[1024:1280, 1280:1536] = tile_height_to_opengl_normal(h_rg, strength=3.2)
    coat[1024:1280, 1280:1536] = 110
    gloss[1024:1280, 1280:1536] = 148

    # =========================================================================
    # 11. GABLE_CRIMSON: px [1280:1536], py [1280:1536] -> u [0.625..0.75], v [0.25..0.375]
    # Minnan crimson gable & blue-white swallowtail pendant (山花悬鱼)
    # =========================================================================
    img_gb = Image.new("RGB", (256, 256), (144, 42, 38))
    dgb = ImageDraw.Draw(img_gb)
    dgb.polygon([(128, 16), (22, 228), (234, 228)], fill=(232, 238, 244), outline=(44, 100, 180))
    dgb.polygon([(128, 40), (54, 206), (202, 206)], fill=(52, 122, 194))
    dgb.ellipse([86, 84, 170, 166], fill=(226, 146, 150), outline=(238, 242, 248), width=4)
    dgb.ellipse([110, 106, 146, 142], fill=(228, 188, 82))
    arr_gb = np.array(img_gb, dtype=np.uint8)
    base[1280:1536, 1280:1536, :3] = arr_gb
    h_gb = np.mean(arr_gb.astype(np.float32), axis=2) / 255.0 * 0.30 + 0.45
    normal[1280:1536, 1280:1536] = tile_height_to_opengl_normal(h_gb, strength=3.0)
    gloss[1280:1536, 1280:1536] = 96
    snow_rm[1280:1536, 1280:1536] = 255

    # =========================================================================
    # 12. DARK_GLASS_FRAME: px [1536:2048], py [1024:1280] -> u [0.75..1.0], v [0.375..0.50]
    # Non-emissive architectural skylight/window backing & brushed metal mullions
    # =========================================================================
    img_gl = Image.new("RGB", (512, 256), (34, 52, 66))
    dgl = ImageDraw.Draw(img_gl)
    # Subtle glass sky gradient
    arr_gl = np.array(img_gl, dtype=np.float32)
    gy_grad = np.linspace(1.18, 0.80, 256, dtype=np.float32)[:, None, None]
    arr_gl = np.clip(arr_gl * gy_grad, 0, 255).astype(np.uint8)
    img_gl = Image.fromarray(arr_gl, mode="RGB")
    dgl = ImageDraw.Draw(img_gl)
    h_gl = np.full((256, 512), 0.35, dtype=np.float32)
    m_gl = np.full((256, 512), 20, dtype=np.uint8)
    g_gl = np.full((256, 512), 186, dtype=np.uint8)
    # Crisp aluminum structural mullion grid
    for mx in range(0, 512, 64):
        dgl.rectangle([mx, 0, min(511, mx + 5), 255], fill=(176, 182, 188))
        h_gl[:, mx:min(512, mx + 6)] = 0.78
        m_gl[:, mx:min(512, mx + 6)] = 165
        g_gl[:, mx:min(512, mx + 6)] = 140
    for my in range(0, 256, 64):
        dgl.rectangle([0, my, 511, min(255, my + 5)], fill=(176, 182, 188))
        h_gl[my:min(256, my + 6), :] = 0.78
        m_gl[my:min(256, my + 6), :] = 165
        g_gl[my:min(256, my + 6), :] = 140
    base[1024:1280, 1536:2048, :3] = np.array(img_gl, dtype=np.uint8)
    normal[1024:1280, 1536:2048] = tile_height_to_opengl_normal(h_gl, strength=3.4)
    metal[1024:1280, 1536:2048] = m_gl
    coat[1024:1280, 1536:2048] = 85
    gloss[1024:1280, 1536:2048] = g_gl
    snow_rm[1024:1280, 1536:2048] = 255

    # =========================================================================
    # 13. DARK_LOUVER_BALUSTRADE: px [1536:2048], py [1280:1536] -> u [0.75..1.0], v [0.25..0.375]
    # Qinye sweeping white-and-dark slotted balustrade & shaded louver screen
    # =========================================================================
    img_bl = Image.new("RGB", (512, 256), (48, 46, 44))
    dbl = ImageDraw.Draw(img_bl)
    h_bl = np.full((256, 512), 0.30, dtype=np.float32)
    # Top & bottom crisp white concrete rail coping
    dbl.rectangle([0, 0, 511, 38], fill=(230, 228, 222))
    dbl.rectangle([0, 212, 511, 255], fill=(224, 222, 216))
    h_bl[0:38, :] = 0.82
    h_bl[212:256, :] = 0.82
    # Rhythmic wide white piers + narrow dark vertical slat windows (matching 02_勤业餐厅_01!)
    for bx in range(0, 512, 64):
        dbl.rectangle([bx, 38, bx + 20, 212], fill=(228, 226, 220))
        h_bl[38:212, bx:bx + 20] = 0.80
        for sx in range(bx + 24, min(512, bx + 62), 6):
            dbl.rectangle([sx, 42, sx + 2, 208], fill=(104, 98, 92))
            h_bl[42:208, sx:sx + 2] = 0.56
    base[1280:1536, 1536:2048, :3] = np.array(img_bl, dtype=np.uint8)
    normal[1280:1536, 1536:2048] = tile_height_to_opengl_normal(h_bl, strength=3.8)
    gloss[1280:1536, 1536:2048] = 68
    snow_rm[1280:1536, 1536:2048] = 255

    # =========================================================================
    # 14-17. HIGH-CONTRAST DAYLIGHT CANTEEN SIGNAGE (ZERO EMISSIVE, SnowRemove=255)
    # Bottom band: py [1536:2048] -> v [0.0..0.25]
    #   14. SIGN_FURONG   : px [0:1024],    py [1536:1792] -> 芙蓉餐厅 (crimson on pale stone)
    #   15. SIGN_QINYE    : px [1024:2048], py [1536:1792] -> 勤业餐厅 (warm gold-ivory on terracotta-red board)
    #   16. SIGN_NANGUANG : px [0:1024],    py [1792:2048] -> 南光餐厅 (crimson on pure white stucco)
    #   17. SIGN_DONGYUAN : px [1024:2048], py [1792:2048] -> 东苑餐厅 (crimson on warm-white canopy)
    # =========================================================================
    fonts_hei = [
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ]
    fonts_kai = [
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\simhei.ttf",
    ]
    f_hei_lg = load_font(fonts_hei, 146)
    f_kai_lg = load_font(fonts_kai, 154)

    def render_plaque(
        px0: int,
        py0: int,
        text: str,
        bg_rgb: tuple[int, int, int],
        border_rgb: tuple[int, int, int],
        fg_rgb: tuple[int, int, int],
        shadow_rgb: tuple[int, int, int],
        font: ImageFont.FreeTypeFont,
        stroke_w: int = 3,
        letter_spacing: int = 44,
        led_stripes: bool = False,
    ):
        pw, ph = 1024, 256
        im = Image.new("RGB", (pw, ph), bg_rgb)
        arr = np.array(im, dtype=np.float32)
        n_bg = make_noise(ph, pw, seed=px0 + py0, blur=1.2)
        arr += (n_bg[:, :, None] - 0.5) * 10.0
        if led_stripes:
            # Fine horizontal architectural panel louvers (matching 02_勤业餐厅_01 red signboard)
            arr[::4, :, :] *= 0.90
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        dr = ImageDraw.Draw(im)

        # Clean outer border frame
        dr.rectangle([0, 0, pw - 1, ph - 1], outline=border_rgb, width=10)
        # Drop shadow for crisp daylight legibility
        draw_spaced_centered_text(
            dr, text, pw * 0.5 + 5, ph * 0.5 + 6, font,
            fill=shadow_rgb, letter_spacing=letter_spacing,
            stroke_width=stroke_w, stroke_fill=shadow_rgb,
        )
        # Main crisp foreground lettering
        draw_spaced_centered_text(
            dr, text, pw * 0.5, ph * 0.5, font,
            fill=fg_rgb, letter_spacing=letter_spacing,
            stroke_width=stroke_w, stroke_fill=fg_rgb,
        )

        # Raised 3D letter relief normal map
        mask_im = Image.new("L", (pw, ph), 0)
        dm = ImageDraw.Draw(mask_im)
        draw_spaced_centered_text(
            dm, text, pw * 0.5, ph * 0.5, font,
            fill=255, letter_spacing=letter_spacing,
            stroke_width=stroke_w, stroke_fill=255,
        )
        mask_blur = mask_im.filter(ImageFilter.GaussianBlur(1.4))
        h_pl = 0.45 + (np.array(mask_blur, dtype=np.float32) / 255.0) * 0.45

        base[py0:py0 + ph, px0:px0 + pw, :3] = np.array(im, dtype=np.uint8)
        normal[py0:py0 + ph, px0:px0 + pw] = tile_height_to_opengl_normal(h_pl, strength=4.2)
        gloss[py0:py0 + ph, px0:px0 + pw] = np.where(np.array(mask_im) > 80, 138, 62).astype(np.uint8)
        coat[py0:py0 + ph, px0:px0 + pw] = np.where(np.array(mask_im) > 80, 90, 0).astype(np.uint8)
        snow_rm[py0:py0 + ph, px0:px0 + pw] = 255

    # 14. 芙蓉餐厅 (bold crimson on crisp pale stone fascia, photo 01_芙蓉餐厅_01)
    render_plaque(
        0, 1536, "芙蓉餐厅",
        bg_rgb=(228, 226, 220),
        border_rgb=(176, 174, 168),
        fg_rgb=(214, 34, 28),
        shadow_rgb=(128, 120, 114),
        font=f_kai_lg, stroke_w=4, letter_spacing=52,
    )

    # 15. 勤业餐厅 (warm golden-cream lettering on terracotta-red board, photo 02_勤业餐厅_01)
    render_plaque(
        1024, 1536, "勤业餐厅",
        bg_rgb=(184, 58, 50),
        border_rgb=(48, 44, 42),
        fg_rgb=(246, 224, 146),
        shadow_rgb=(98, 24, 20),
        font=f_hei_lg, stroke_w=3, letter_spacing=48, led_stripes=True,
    )

    # 16. 南光餐厅 (bold crimson calligraphic lettering on crisp white stucco, photo 03_南光餐厅_01)
    render_plaque(
        0, 1792, "南光餐厅",
        bg_rgb=(236, 235, 230),
        border_rgb=(222, 220, 214),
        fg_rgb=(204, 30, 26),
        shadow_rgb=(142, 134, 128),
        font=f_kai_lg, stroke_w=4, letter_spacing=54,
    )

    # 17. 东苑餐厅 (bold crimson calligraphic lettering on warm-white canopy fascia, photo 04_东苑餐厅_01)
    render_plaque(
        1024, 1792, "东苑餐厅",
        bg_rgb=(234, 230, 222),
        border_rgb=(196, 192, 184),
        fg_rgb=(212, 32, 26),
        shadow_rgb=(136, 128, 120),
        font=f_kai_lg, stroke_w=4, letter_spacing=52,
    )

    # =========================================================================
    # PACK & VERIFY STRICT CS2 v1.7.0f1 INVARIANTS
    # =========================================================================
    mask_map = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask_map[:, :, 0] = metal
    mask_map[:, :, 1] = coat
    mask_map[:, :, 2] = 0  # Strictly black B channel
    mask_map[:, :, 3] = gloss

    ctrl_map = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl_map[:, :, 3] = snow_rm

    assert int(emis.max()) == 0, f"Emissive MUST be pure black (0,0,0), got max={int(emis.max())}"
    assert int(mask_map[:, :, 2].max()) == 0, "MaskMap Blue channel MUST be strictly 0!"
    assert int(base[:, :, 3].min()) == 255, "BaseColor Alpha must be 255 (opaque)!"

    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)

    outputs = [
        (f"{ASSET_NAME}_BaseColor.png",   Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png",      Image.fromarray(normal, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png",     Image.fromarray(mask_map, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl_map, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png",    Image.fromarray(emis, mode="RGB")),
    ]
    for fname, im in outputs:
        p_out = os.path.join(OUT_DIR, fname)
        p_bak = os.path.join(BACKUP_DIR, fname)
        im.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [WROTE] {fname:42s} ({im.size[0]}x{im.size[1]} {im.mode}) -> ProjectFiles & Backup")

    print(f"[VERIFIED] emis.max() == {int(emis.max())}, mask.B.max() == {int(mask_map[:, :, 2].max())}")


if __name__ == "__main__":
    generate_atlas()
