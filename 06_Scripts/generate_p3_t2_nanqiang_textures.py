"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlas for XMUTier2NanqiangCore
====================================================================
Builds strict Cities: Skylines II (v1.7.0f1) 5-map PBR texture suite for the
5-building Nanqiang & Core Axis Tier 2 cluster:
  - b-1345636219: 庄汉水楼 (南强二) — pale cream stucco, coral-terracotta spandrels,
                  planted lush green flat rooftop garden, vertical gold "莊漢水樓"
  - b-1345636218: 南强·中排       — matching cream stucco, coral-terracotta spandrels, green roof
  - b-1345636217: 南强·南排       — matching cream stucco, coral-terracotta spandrels, green roof
  - b-154987228 : 自钦楼          — warm beige-cream scored stone columns & curved canopy,
                  warm terracotta split-brick cylinder, dark curtain-wall glass backing,
                  vertical metallic "自欽樓" on scored stone fin
  - sketch-yifu : 逸夫楼          — white Fujian scored granite, deep crimson recessed brick,
                  orange-red corrugated hipped roof tiles, porte-cochère blue emblem crest,
                  vertical bronze-gold "逸夫樓" & "國際學術交流中心"

CRITICAL CS2 v1.7.0f1 ZERO-EMISSIVE INVARIANT:
  XMUTier2NanqiangCore_Emissive.png is strictly 100% pure black (0, 0, 0)
  (assert int(emis.max()) == 0). Night illumination is driven purely by native
  CS2 parallax windows in XMUTier2NanqiangCore_Win.fbx (0 materials).

Outputs (saved to BOTH 04_ProjectFiles/XMUTier2NanqiangCore/ and
03_Texture_Sources/P3_Tier2_NanqiangCore/):
  XMUTier2NanqiangCore_BaseColor.png   (2048x2048 RGBA, A=255)
  XMUTier2NanqiangCore_Normal.png      (2048x2048 RGB, OpenGL +Y)
  XMUTier2NanqiangCore_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  XMUTier2NanqiangCore_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove 255=NoSnow)
  XMUTier2NanqiangCore_Emissive.png    (2048x2048 RGB, 100% pure black)

Usage:
  py 06_Scripts\\generate_p3_t2_nanqiang_textures.py
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ASSET_NAME = "XMUTier2NanqiangCore"
SIZE = 2048

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
OUT_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME
BAK_DIR = PROJECT_ROOT / "03_Texture_Sources" / "P3_Tier2_NanqiangCore"

KAI_FONTS = [
    r"C:\Windows\Fonts\simkai.ttf",
    r"C:\Windows\Fonts\STKAITI.TTF",
    r"C:\Windows\Fonts\STSONG.TTF",
    r"C:\Windows\Fonts\msyhbd.ttc",
]


def load_font(candidates: list[str], size: int):
    for p in candidates:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def make_noise(h: int, w: int, seed: int, blur: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if blur > 0.0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 3.2) -> np.ndarray:
    """Convert float32 height map [0..1] to OpenGL (+Y up) RGB uint8 normal map."""
    gx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y: downward pixel gradient -> positive ny
    nz = np.ones_like(height_map, dtype=np.float32)
    inv_len = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8)
    out = np.zeros((height_map.shape[0], height_map.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def make_scored_stone(h: int, w: int, seed: int, base_rgb: tuple[float, float, float],
                      rows: int = 16, cols: int = 8, joint_w: int = 3,
                      joint_darken: float = 28.0, stagger: bool = True):
    """Procedural scored Fujian granite / warm architectural stone blocks with recessed ashlar joints."""
    nf = make_noise(h, w, seed, blur=0.7)
    nm = make_noise(h, w, seed + 1, blur=3.2)
    ns = make_noise(h, w, seed + 2, blur=0.0)  # fine mineral speckle
    r = np.full((h, w), base_rgb[0], dtype=np.float32) + (nf - 0.5) * 10 + (nm - 0.5) * 10 + (ns - 0.5) * 7
    g = np.full((h, w), base_rgb[1], dtype=np.float32) + (nf - 0.5) * 10 + (nm - 0.5) * 9 + (ns - 0.5) * 7
    b = np.full((h, w), base_rgb[2], dtype=np.float32) + (nf - 0.5) * 9 + (nm - 0.5) * 9 + (ns - 0.5) * 6
    ht = 0.60 + (nf - 0.5) * 0.05

    row_h = h // rows
    col_w = w // cols
    rng = np.random.default_rng(seed + 41)
    for row in range(rows):
        y0 = row * row_h
        y1 = min(h, y0 + row_h)
        off = (col_w // 2) if (stagger and row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-5.5, 5.5)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt * 0.96
            b[y0:y1, x0:x1] += dt * 0.92
            if x0 > 0:
                mx1 = min(w, x0 + max(2, joint_w - 1))
                r[y0:y1, x0:mx1] -= joint_darken * 0.72
                g[y0:y1, x0:mx1] -= joint_darken * 0.72
                b[y0:y1, x0:mx1] -= joint_darken * 0.68
                ht[y0:y1, x0:mx1] = 0.28
        my1 = min(h, y0 + joint_w)
        r[y0:my1, :] -= joint_darken
        g[y0:my1, :] -= joint_darken
        b[y0:my1, :] -= joint_darken * 0.94
        ht[y0:my1, :] = 0.22

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_brick_region(h: int, w: int, seed: int, base_rgb: tuple[float, float, float],
                      rows: int = 26, cols: int = 14, mortar_rgb=(156, 150, 144),
                      horiz_emphasis: bool = False):
    """Procedural Fujian running-bond brick / Ziqin horizontal-coursed split brick."""
    nf = make_noise(h, w, seed, blur=0.8)
    nm = make_noise(h, w, seed + 1, blur=3.8)
    r = np.full((h, w), base_rgb[0], dtype=np.float32) + (nf - 0.5) * 16 + (nm - 0.5) * 14
    g = np.full((h, w), base_rgb[1], dtype=np.float32) + (nf - 0.5) * 11 + (nm - 0.5) * 10
    b = np.full((h, w), base_rgb[2], dtype=np.float32) + (nf - 0.5) * 9 + (nm - 0.5) * 8
    ht = 0.68 + (nf - 0.5) * 0.08

    row_h = h // rows
    col_w = w // cols
    rng = np.random.default_rng(seed + 88)
    for row in range(rows):
        y0 = row * row_h
        y1 = min(h, y0 + row_h)
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-10.0, 9.0)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt * 0.65
            b[y0:y1, x0:x1] += dt * 0.55
            if x0 > 0:
                vw = 2 if horiz_emphasis else 3
                mx1 = min(w, x0 + vw)
                r[y0:y1, x0:mx1] = mortar_rgb[0] + (nf[y0:y1, x0:mx1] - 0.5) * 10
                g[y0:y1, x0:mx1] = mortar_rgb[1] + (nf[y0:y1, x0:mx1] - 0.5) * 10
                b[y0:y1, x0:mx1] = mortar_rgb[2] + (nf[y0:y1, x0:mx1] - 0.5) * 10
                ht[y0:y1, x0:mx1] = 0.30
        hw = 3 if not horiz_emphasis else 4
        my1 = min(h, y0 + hw)
        if horiz_emphasis:
            # Stronger dark horizontal bed groove matching Ziqin curved brick drum
            r[y0:my1, :] = mortar_rgb[0] * 0.72 + (nf[y0:my1, :] - 0.5) * 8
            g[y0:my1, :] = mortar_rgb[1] * 0.72 + (nf[y0:my1, :] - 0.5) * 8
            b[y0:my1, :] = mortar_rgb[2] * 0.72 + (nf[y0:my1, :] - 0.5) * 8
            ht[y0:my1, :] = 0.16
        else:
            r[y0:my1, :] = mortar_rgb[0] + (nf[y0:my1, :] - 0.5) * 10
            g[y0:my1, :] = mortar_rgb[1] + (nf[y0:my1, :] - 0.5) * 10
            b[y0:my1, :] = mortar_rgb[2] + (nf[y0:my1, :] - 0.5) * 10
            ht[y0:my1, :] = 0.22

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_terracotta_tiles(h: int, w: int, seed: int, num_ribs: int = 28, num_courses: int = 18,
                          base_rgb=(192, 92, 56)):
    """Vibrant Minnan / Yifu orange-red corrugated terracotta roof tiles."""
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    nt = make_noise(h, w, seed, blur=1.0)
    nm = make_noise(h, w, seed + 5, blur=4.8)
    phase = (xx * num_ribs) % 1.0
    is_rib = phase < 0.52
    rib_arc = np.where(is_rib, np.sin(np.clip(phase / 0.52, 0, 1) * np.pi), 0.0)
    pan_arc = np.where(~is_rib, -0.30 * np.sin(np.clip((phase - 0.52) / 0.48, 0, 1) * np.pi), 0.0)
    course = (yy * num_courses) % 1.0
    shadow = (course > 0.89).astype(np.float32) * 30.0

    r = base_rgb[0] + rib_arc * 24 + pan_arc * 16 + (nt - 0.5) * 15 + (nm - 0.5) * 12 - shadow
    g = base_rgb[1] + rib_arc * 15 + pan_arc * 10 + (nt - 0.5) * 11 + (nm - 0.5) * 8 - shadow * 0.72
    b = base_rgb[2] + rib_arc * 9 + pan_arc * 6 + (nt - 0.5) * 9 + (nm - 0.5) * 6 - shadow * 0.55
    ht = 0.38 + rib_arc * 0.46 + pan_arc * 0.16 + (1.0 - course) * 0.18 + (nt - 0.5) * 0.04
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def render_vertical_plaque(bg_rgb: np.ndarray, bg_ht: np.ndarray, chars: str,
                           font_size: int, text_rgb: tuple[int, int, int],
                           shadow_rgb: tuple[int, int, int] = (54, 46, 36),
                           metal_val: int = 215, gloss_val: int = 175,
                           top_pad: float = 0.07, bot_pad: float = 0.07,
                           stroke_w: int = 0):
    """
    Render crisp vertical traditional Chinese calligraphy onto a seamless wall-matched
    plaque strip (256 x 512), returning (rgb, height, metal, gloss) with sculpted bevels
    and zero emissive bloom.
    """
    h, w, _ = bg_rgb.shape
    # Supersample 2x for razor-sharp kai strokes
    ss = 2
    sw, sh = w * ss, h * ss
    font = load_font(KAI_FONTS, font_size * ss)

    mask_img = Image.new("L", (sw, sh), 0)
    draw_m = ImageDraw.Draw(mask_img)

    n = len(chars)
    y_start = int(sh * top_pad)
    y_end = int(sh * (1.0 - bot_pad))
    step = (y_end - y_start) / max(n, 1)

    for i, ch in enumerate(chars):
        bbox = draw_m.textbbox((0, 0), ch, font=font, stroke_width=stroke_w * ss)
        cw = bbox[2] - bbox[0]
        ch_h = bbox[3] - bbox[1]
        cx = sw // 2
        cy = int(y_start + (i + 0.5) * step)
        tx = cx - cw // 2 - bbox[0]
        ty = cy - ch_h // 2 - bbox[1]
        draw_m.text((tx, ty), ch, fill=255, font=font, stroke_width=stroke_w * ss, stroke_fill=255)

    # Crisp drop shadow offset down-right for strong daylight legibility
    sh_img = Image.new("L", (sw, sh), 0)
    sh_img.paste(mask_img, (4 * ss, 5 * ss))
    sh_img = sh_img.filter(ImageFilter.GaussianBlur(1.8 * ss))

    # Downsample cleanly with LANCZOS
    letter_a = np.array(mask_img.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    shadow_a = np.array(sh_img.resize((w, h), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0

    # Slight brushed metallic sheen variation across letter height
    grad = np.linspace(1.08, 0.90, h, dtype=np.float32)[:, None]
    out_rgb = bg_rgb.astype(np.float32).copy()

    # Apply soft architectural cast shadow under letters
    sh_f = np.clip(shadow_a * 0.62 * (1.0 - letter_a), 0.0, 1.0)
    for c in range(3):
        out_rgb[:, :, c] = out_rgb[:, :, c] * (1.0 - sh_f) + shadow_rgb[c] * sh_f

    # Composite crisp bronze-gold / champagne metallic lettering
    for c in range(3):
        col = np.clip(text_rgb[c] * grad, 0, 255)
        out_rgb[:, :, c] = out_rgb[:, :, c] * (1.0 - letter_a) + col * letter_a

    # Elevated normal relief on lettering so sunlight catches 3D bevel edges
    out_ht = bg_ht.copy()
    out_ht = np.where(letter_a > 0.15, np.maximum(out_ht, 0.60 + letter_a * 0.36), out_ht)

    out_metal = np.where(letter_a > 0.35, metal_val, 0).astype(np.uint8)
    out_gloss = np.where(letter_a > 0.35, gloss_val, 62).astype(np.uint8)

    return np.clip(out_rgb, 0, 255).astype(np.uint8), out_ht, out_metal, out_gloss


def build_textures():
    print(f"\n=== Generating 2048x2048 CS2 5-Map PBR Atlas: {ASSET_NAME} ===")
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.50, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 56, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    # CRITICAL CS2 v1.7.0f1 ZERO-EMISSIVE INVARIANT: 100% pure black!
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # =========================================================================
    # ROW 0 (py 0:512, Blender v 0.75..1.00)
    # =========================================================================
    # 1. CREAM_STUCCO [0:512, 0:512] — Nanqiang pale warm cream-white concrete/stucco
    nf = make_noise(512, 512, 101, blur=0.8)
    nm = make_noise(512, 512, 102, blur=4.5)
    r = 229 + (nf - 0.5) * 9 + (nm - 0.5) * 8
    g = 223 + (nf - 0.5) * 9 + (nm - 0.5) * 8
    b = 210 + (nf - 0.5) * 8 + (nm - 0.5) * 7
    ht_stucco = 0.56 + (nf - 0.5) * 0.04
    for sy in range(0, 512, 128):
        r[sy:sy + 2, :] -= 14
        g[sy:sy + 2, :] -= 14
        b[sy:sy + 2, :] -= 13
        ht_stucco[sy:sy + 2, :] = 0.38
    stucco_rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    base[0:512, 0:512, :3] = stucco_rgb
    height[0:512, 0:512] = ht_stucco
    gloss[0:512, 0:512] = 52

    # 2. GREEN_ROOF [512:1536, 0:512] — Nanqiang lush planted subtropical rooftop garden!
    ng1 = make_noise(512, 1024, 111, blur=0.9)   # fine foliage leaf texture
    ng2 = make_noise(512, 1024, 112, blur=3.6)   # dense shrub mounds
    ng3 = make_noise(512, 1024, 113, blur=10.5)  # multi-species botanical patches
    ng4 = make_noise(512, 1024, 114, blur=22.0)  # broad organic variation
    shrub_hi = np.clip((ng2 - 0.45) * 2.4, -0.5, 1.0)
    patch_var = (ng3 - 0.5) * 2.0
    gr = 68 + shrub_hi * 42 + patch_var * 28 + ng4 * 18 + (ng1 - 0.5) * 34
    gg = 104 + shrub_hi * 52 + patch_var * 30 + ng4 * 16 + (ng1 - 0.5) * 38
    gb = 32 + shrub_hi * 18 + patch_var * 10 + (ng1 - 0.5) * 18
    ht_g = 0.30 + ng1 * 0.28 + np.clip(shrub_hi + 0.5, 0, 1.5) * 0.26 + ng3 * 0.14
    # Crisp pale concrete planter bed dividers & maintenance border strips (matches aerial 02 & 04!)
    for py_s in (0, 250, 502):
        y1 = min(512, py_s + 10)
        gr[py_s:y1, :] = 186 + (ng1[py_s:y1, :] - 0.5) * 12
        gg[py_s:y1, :] = 183 + (ng1[py_s:y1, :] - 0.5) * 12
        gb[py_s:y1, :] = 174 + (ng1[py_s:y1, :] - 0.5) * 11
        ht_g[py_s:y1, :] = 0.72
    for px_s in (0, 252, 508, 764, 1014):
        x1 = min(1024, px_s + 10)
        gr[:, px_s:x1] = 186 + (ng1[:, px_s:x1] - 0.5) * 12
        gg[:, px_s:x1] = 183 + (ng1[:, px_s:x1] - 0.5) * 12
        gb[:, px_s:x1] = 174 + (ng1[:, px_s:x1] - 0.5) * 11
        ht_g[:, px_s:x1] = 0.72
    base[0:512, 512:1536, :3] = np.stack([np.clip(gr, 0, 255), np.clip(gg, 0, 255), np.clip(gb, 0, 255)], axis=-1).astype(np.uint8)
    height[0:512, 512:1536] = ht_g
    gloss[0:512, 512:1536] = 34

    # 3. GRANITE_SCORED [1536:2048, 0:512] — Yifu crisp white-grey Fujian scored granite ashlar
    granite_rgb, granite_ht = make_scored_stone(
        512, 512, seed=121, base_rgb=(220, 218, 211), rows=16, cols=8, joint_w=3, joint_darken=24.0, stagger=True
    )
    base[0:512, 1536:2048, :3] = granite_rgb
    height[0:512, 1536:2048] = granite_ht
    gloss[0:512, 1536:2048] = 68

    # =========================================================================
    # ROW 1 (py 512:1024, Blender v 0.50..0.75)
    # =========================================================================
    # 4. TERRA_SPANDREL [0:512, 512:1024] — Nanqiang warm coral-terracotta balcony spandrels
    nt1 = make_noise(512, 512, 201, blur=0.9)
    nt2 = make_noise(512, 512, 202, blur=4.0)
    tr = 214 + (nt1 - 0.5) * 12 + (nt2 - 0.5) * 10
    tg = 104 + (nt1 - 0.5) * 10 + (nt2 - 0.5) * 8
    tb = 80 + (nt1 - 0.5) * 8 + (nt2 - 0.5) * 7
    ht_t = 0.58 + (nt1 - 0.5) * 0.04
    # Subtle pale concrete coping lip at top & shadow drip at bottom
    tr[0:22, :] = 224 + (nt1[0:22, :] - 0.5) * 8
    tg[0:22, :] = 218 + (nt1[0:22, :] - 0.5) * 8
    tb[0:22, :] = 208 + (nt1[0:22, :] - 0.5) * 8
    ht_t[0:22, :] = 0.72
    tr[22:28, :] -= 30
    tg[22:28, :] -= 22
    tb[22:28, :] -= 18
    ht_t[22:28, :] = 0.30
    tr[494:512, :] -= 24
    tg[494:512, :] -= 18
    tb[494:512, :] -= 16
    base[512:1024, 0:512, :3] = np.stack([np.clip(tr, 0, 255), np.clip(tg, 0, 255), np.clip(tb, 0, 255)], axis=-1).astype(np.uint8)
    height[512:1024, 0:512] = ht_t
    gloss[512:1024, 0:512] = 60

    # 5. CRIMSON_BRICK [512:1024, 512:1024] — Yifu deep crimson-maroon recessed face brick
    cb_rgb, cb_ht = make_brick_region(
        512, 512, seed=211, base_rgb=(122, 49, 44), rows=28, cols=14, mortar_rgb=(142, 134, 128), horiz_emphasis=False
    )
    base[512:1024, 512:1024, :3] = cb_rgb
    height[512:1024, 512:1024] = cb_ht
    gloss[512:1024, 512:1024] = 46

    # 6. ZIQIN_BRICK [1024:1536, 512:1024] — Ziqin warm terracotta horizontal-coursed split brick
    zb_rgb, zb_ht = make_brick_region(
        512, 512, seed=221, base_rgb=(188, 95, 72), rows=24, cols=10, mortar_rgb=(132, 92, 78), horiz_emphasis=True
    )
    base[512:1024, 1024:1536, :3] = zb_rgb
    height[512:1024, 1024:1536] = zb_ht
    gloss[512:1024, 1024:1536] = 52

    # 7. YIFU_ROOF_TILE [1536:2048, 512:1024] — Yifu & Ziqin orange-red corrugated terracotta tiles
    rt_rgb, rt_ht = make_terracotta_tiles(
        512, 512, seed=231, num_ribs=26, num_courses=18, base_rgb=(194, 92, 56)
    )
    base[512:1024, 1536:2048, :3] = rt_rgb
    height[512:1024, 1536:2048] = rt_ht
    gloss[512:1024, 1536:2048] = 60

    # =========================================================================
    # ROW 2 (py 1024:1536, Blender v 0.25..0.50)
    # =========================================================================
    # 8. STONE_PLINTH [0:512, 1024:1536] — Grey architectural plinth & entrance steps
    pl_rgb, pl_ht = make_scored_stone(
        512, 512, seed=301, base_rgb=(168, 166, 160), rows=10, cols=6, joint_w=3, joint_darken=22.0, stagger=True
    )
    base[1024:1536, 0:512, :3] = pl_rgb
    height[1024:1536, 0:512] = pl_ht
    gloss[1024:1536, 0:512] = 60

    # 9. ZIQIN_STONE_CREAM [512:1024, 1024:1536] — Ziqin scored warm beige-olive stone piers & cylindrical columns
    zs_rgb, zs_ht = make_scored_stone(
        512, 512, seed=311, base_rgb=(198, 193, 170), rows=16, cols=4, joint_w=4, joint_darken=30.0, stagger=False
    )
    base[1024:1536, 512:1024, :3] = zs_rgb
    height[1024:1536, 512:1024] = zs_ht
    gloss[1024:1536, 512:1024] = 64

    # 10. DARK_CURTAIN_WALL [1024:1536, 1024:1536] — Dark charcoal-slate curtain mullions & non-emissive glass backing
    nc = make_noise(512, 512, 321, blur=1.2)
    nc_b = make_noise(512, 512, 322, blur=14.0)
    yy_c = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    cr = 32 + nc_b * 18 + (1.0 - yy_c) * 14 + (nc - 0.5) * 8
    cg = 52 + nc_b * 22 + (1.0 - yy_c) * 20 + (nc - 0.5) * 8
    cb = 68 + nc_b * 26 + (1.0 - yy_c) * 26 + (nc - 0.5) * 10
    ht_c = np.full((512, 512), 0.42, dtype=np.float32)
    met_c = np.full((512, 512), 75, dtype=np.uint8)
    coat_c = np.full((512, 512), 115, dtype=np.uint8)
    glo_c = np.full((512, 512), 192, dtype=np.uint8)
    # Dark anodized curtain-wall mullions & horizontal transoms
    for mx in range(0, 512, 64):
        cr[:, mx:mx + 7] = 28
        cg[:, mx:mx + 7] = 33
        cb[:, mx:mx + 7] = 38
        ht_c[:, mx:mx + 7] = 0.78
        met_c[:, mx:mx + 7] = 155
        coat_c[:, mx:mx + 7] = 30
        glo_c[:, mx:mx + 7] = 128
    for my in range(0, 512, 128):
        cr[my:my + 9, :] = 26
        cg[my:my + 9, :] = 31
        cb[my:my + 9, :] = 36
        ht_c[my:my + 9, :] = 0.80
        met_c[my:my + 9, :] = 155
        coat_c[my:my + 9, :] = 30
        glo_c[my:my + 9, :] = 128
    base[1024:1536, 1024:1536, :3] = np.stack([np.clip(cr, 0, 255), np.clip(cg, 0, 255), np.clip(cb, 0, 255)], axis=-1).astype(np.uint8)
    height[1024:1536, 1024:1536] = ht_c
    metal[1024:1536, 1024:1536] = met_c
    coat[1024:1536, 1024:1536] = coat_c
    gloss[1024:1536, 1024:1536] = glo_c
    snow_rm[1024:1536, 1024:1536] = 255

    # 11. SHADED_CORRIDOR [1536:2048, 1024:1536] — Shaded canopy soffit & recessed gallery back-wall (NoSnow!)
    ns1 = make_noise(512, 512, 331, blur=1.2)
    ns2 = make_noise(512, 512, 332, blur=5.0)
    sr = 148 + (ns1 - 0.5) * 10 + (ns2 - 0.5) * 10
    sg = 143 + (ns1 - 0.5) * 10 + (ns2 - 0.5) * 10
    sb = 134 + (ns1 - 0.5) * 9 + (ns2 - 0.5) * 9
    ht_s = 0.50 + (ns1 - 0.5) * 0.04
    for bx in range(0, 512, 64):
        sr[:, bx:bx + 10] -= 18
        sg[:, bx:bx + 10] -= 18
        sb[:, bx:bx + 10] -= 16
        ht_s[:, bx:bx + 10] = 0.68
    base[1024:1536, 1536:2048, :3] = np.stack([np.clip(sr, 0, 255), np.clip(sg, 0, 255), np.clip(sb, 0, 255)], axis=-1).astype(np.uint8)
    height[1024:1536, 1536:2048] = ht_s
    gloss[1024:1536, 1536:2048] = 44
    snow_rm[1024:1536, 1536:2048] = 255

    # =========================================================================
    # ROW 3 (py 1536:2048, Blender v 0.00..0.25) — Daylight Plaques & Trim!
    # =========================================================================
    # 12. PLAQUE_ZHUANG [0:256, 1536:2048] — Vertical bronze-gold "莊漢水樓" on CREAM_STUCCO
    bg_zh_rgb = stucco_rgb[:, 0:256].copy()
    bg_zh_ht = ht_stucco[:, 0:256].copy()
    p_rgb, p_ht, p_met, p_glo = render_vertical_plaque(
        bg_zh_rgb, bg_zh_ht, "莊漢水樓", font_size=92,
        text_rgb=(208, 162, 64), shadow_rgb=(78, 66, 52), metal_val=220, gloss_val=180,
        top_pad=0.06, bot_pad=0.06
    )
    base[1536:2048, 0:256, :3] = p_rgb
    height[1536:2048, 0:256] = p_ht
    metal[1536:2048, 0:256] = p_met
    gloss[1536:2048, 0:256] = p_glo
    snow_rm[1536:2048, 0:256] = 255

    # 13. PLAQUE_ZIQIN [256:512, 1536:2048] — Vertical burnished bronze-titanium "自欽樓" on ZIQIN_STONE_CREAM
    bg_zq_rgb = zs_rgb[:, 0:256].copy()
    bg_zq_ht = zs_ht[:, 0:256].copy()
    p_rgb, p_ht, p_met, p_glo = render_vertical_plaque(
        bg_zq_rgb, bg_zq_ht, "自欽樓", font_size=122,
        text_rgb=(112, 96, 68), shadow_rgb=(42, 38, 30), metal_val=215, gloss_val=178,
        top_pad=0.06, bot_pad=0.06, stroke_w=1
    )
    base[1536:2048, 256:512, :3] = p_rgb
    height[1536:2048, 256:512] = p_ht
    metal[1536:2048, 256:512] = p_met
    gloss[1536:2048, 256:512] = p_glo
    snow_rm[1536:2048, 256:512] = 255

    # 14. PLAQUE_YIFU_MAIN [512:768, 1536:2048] — Bold vertical gold "逸夫樓" on GRANITE_SCORED
    bg_yf_rgb = granite_rgb[:, 0:256].copy()
    bg_yf_ht = granite_ht[:, 0:256].copy()
    p_rgb, p_ht, p_met, p_glo = render_vertical_plaque(
        bg_yf_rgb, bg_yf_ht, "逸夫樓", font_size=120,
        text_rgb=(206, 156, 48), shadow_rgb=(60, 50, 36), metal_val=225, gloss_val=185,
        top_pad=0.07, bot_pad=0.07, stroke_w=1
    )
    base[1536:2048, 512:768, :3] = p_rgb
    height[1536:2048, 512:768] = p_ht
    metal[1536:2048, 512:768] = p_met
    gloss[1536:2048, 512:768] = p_glo
    snow_rm[1536:2048, 512:768] = 255

    # 15. PLAQUE_YIFU_INTL [768:1024, 1536:2048] — Bold vertical gold "國際學術交流中心" on GRANITE_SCORED
    bg_yi_rgb = granite_rgb[:, 256:512].copy()
    bg_yi_ht = granite_ht[:, 256:512].copy()
    p_rgb, p_ht, p_met, p_glo = render_vertical_plaque(
        bg_yi_rgb, bg_yi_ht, "國際學術交流中心", font_size=58,
        text_rgb=(204, 154, 46), shadow_rgb=(58, 48, 34), metal_val=224, gloss_val=184,
        top_pad=0.04, bot_pad=0.04, stroke_w=1
    )
    base[1536:2048, 768:1024, :3] = p_rgb
    height[1536:2048, 768:1024] = p_ht
    metal[1536:2048, 768:1024] = p_met
    gloss[1536:2048, 768:1024] = p_glo
    snow_rm[1536:2048, 768:1024] = 255

    # 16. ROOF_MEMBRANE_WALK [1024:1536, 1536:2048] — Concrete parapet coping & terrace deck
    nw1 = make_noise(512, 512, 401, blur=1.0)
    nw2 = make_noise(512, 512, 402, blur=5.0)
    wr = 208 + (nw1 - 0.5) * 12 + (nw2 - 0.5) * 10
    wg = 205 + (nw1 - 0.5) * 12 + (nw2 - 0.5) * 10
    wb = 196 + (nw1 - 0.5) * 11 + (nw2 - 0.5) * 9
    ht_w = 0.54 + (nw1 - 0.5) * 0.05
    for k in range(0, 512, 128):
        wr[k:k + 3, :] -= 18
        wg[k:k + 3, :] -= 18
        wb[k:k + 3, :] -= 16
        wr[:, k:k + 3] -= 18
        wg[:, k:k + 3] -= 18
        wb[:, k:k + 3] -= 16
        ht_w[k:k + 3, :] = 0.34
        ht_w[:, k:k + 3] = 0.34
    base[1536:2048, 1024:1536, :3] = np.stack([np.clip(wr, 0, 255), np.clip(wg, 0, 255), np.clip(wb, 0, 255)], axis=-1).astype(np.uint8)
    height[1536:2048, 1024:1536] = ht_w
    gloss[1536:2048, 1024:1536] = 50

    # 17. YIFU_EMBLEM_CREST [1536:1792, 1536:2048] — Deep-blue triangular keystone emblem on white granite
    em_img = Image.fromarray(granite_rgb[:, 0:256].copy(), mode="RGB")
    dr = ImageDraw.Draw(em_img)
    # Rounded triangular blue shield centered in lower-mid tile
    tri = [(128, 110), (34, 372), (222, 372)]
    dr.polygon(tri, fill=(28, 60, 112), outline=(18, 38, 76))
    # Crisp white inner circular emblem ring & column bar
    dr.ellipse((78, 224, 178, 324), outline=(236, 238, 242), width=10)
    dr.rectangle((121, 238, 135, 310), fill=(236, 238, 242))
    dr.ellipse((106, 252, 150, 296), outline=(236, 238, 242), width=7)
    em_arr = np.array(em_img, dtype=np.uint8)
    base[1536:2048, 1536:1792, :3] = em_arr
    # Slight relief for emblem shield
    em_mask = Image.new("L", (256, 512), 0)
    ImageDraw.Draw(em_mask).polygon(tri, fill=255)
    em_m = np.array(em_mask, dtype=np.float32) / 255.0
    height[1536:2048, 1536:1792] = granite_ht[:, 0:256] * (1.0 - em_m) + 0.84 * em_m
    metal[1536:2048, 1536:1792] = (em_m * 110).astype(np.uint8)
    gloss[1536:2048, 1536:1792] = np.where(em_m > 0.5, 165, 68).astype(np.uint8)
    snow_rm[1536:2048, 1536:1792] = 255

    # 18. LOUVER_METAL [1792:2048, 1536:2048] — Dark bronze-charcoal metal frames, porthole rings & louver slats
    nl = make_noise(512, 256, 421, blur=0.8)
    lr = 44 + (nl - 0.5) * 10
    lg = 49 + (nl - 0.5) * 10
    lb = 55 + (nl - 0.5) * 10
    ht_l = np.full((512, 256), 0.55, dtype=np.float32)
    for ly in range(0, 512, 16):
        lr[ly:ly + 4, :] -= 14
        lg[ly:ly + 4, :] -= 14
        lb[ly:ly + 4, :] -= 14
        ht_l[ly:ly + 4, :] = 0.26
    base[1536:2048, 1792:2048, :3] = np.stack([np.clip(lr, 0, 255), np.clip(lg, 0, 255), np.clip(lb, 0, 255)], axis=-1).astype(np.uint8)
    height[1536:2048, 1792:2048] = ht_l
    metal[1536:2048, 1792:2048] = 155
    gloss[1536:2048, 1792:2048] = 135
    snow_rm[1536:2048, 1792:2048] = 255

    # =========================================================================
    # FINAL ASSERTIONS & SAVE 5-MAP SUITE TO BOTH PROJECT AND BACKUP DIRS
    # =========================================================================
    assert int(emis.max()) == 0, f"CRITICAL CS2 v1.7.0f1 VIOLATION: Emissive max={int(emis.max())} != 0!"

    normal = height_to_opengl_normal(height, strength=3.0)
    mask = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask[:, :, 0] = metal
    mask[:, :, 1] = coat
    mask[:, :, 2] = 0  # CS2 spec: Blue strictly black
    mask[:, :, 3] = gloss

    ctrl = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl[:, :, 3] = snow_rm

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BAK_DIR.mkdir(parents=True, exist_ok=True)

    outputs = [
        (f"{ASSET_NAME}_BaseColor.png", Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png", Image.fromarray(normal, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png", Image.fromarray(mask, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png", Image.fromarray(emis, mode="RGB")),
    ]
    for fname, img in outputs:
        p_out = OUT_DIR / fname
        p_bak = BAK_DIR / fname
        img.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [WROTE] {p_out} ({img.size[0]}x{img.size[1]} {img.mode})")

    print(f"[DONE] Verified Emissive max == {int(emis.max())}, MaskMap B max == {int(mask[:,:,2].max())}.")


if __name__ == "__main__":
    build_textures()
