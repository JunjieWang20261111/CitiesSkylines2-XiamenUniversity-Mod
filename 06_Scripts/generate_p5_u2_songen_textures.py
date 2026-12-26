"""
Generate 2048x2048 CS2 v1.7.0f1 5-Map PBR Atlases for Phase 5 Upgrade 2:
  1. XMUSongenCluster (5 Jiageng Hero Towers + Arched Cloisters + Jiageng Ceremonial Plaza)
  2. XMUSongenLake    (Furong Lake Basin, Seawall, Circular Viewing Platform, Peninsula & Boulders)

Strict CS2 v1.7.0f1 Invariants:
  - Pure ASCII PascalCase names (ZERO underscores in base asset name)
  - 5 PNG textures per asset at uniform 2048x2048:
      <Name>_BaseColor.png   (RGBA, A=255)
      <Name>_Normal.png      (RGB, OpenGL +Y)
      <Name>_MaskMap.png     (RGBA: R=Metallic, G=Coat, B=0 strictly!, A=Glossiness)
      <Name>_ControlMask.png (RGBA: RGB=0, A=SnowRemove 255=NoSnow)
      <Name>_Emissive.png    (RGB, 100% PURE BLACK max == 0!)
  - Saved to BOTH 04_ProjectFiles/<Name>/ and 03_Texture_Sources/P5_U2_Songen/<Name>/

Usage:
  py 06_Scripts\\generate_p5_u2_songen_textures.py
"""

from __future__ import annotations

import math
import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SIZE = 2048
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
SRC_BASE = PROJECT_ROOT / "03_Texture_Sources" / "P5_U2_Songen"
OUT_BASE = PROJECT_ROOT / "04_ProjectFiles"

CALLIGRAPHY_FONTS = [
    r"C:\Windows\Fonts\STKAITI.TTF",
    r"C:\Windows\Fonts\simkai.ttf",
    r"C:\Windows\Fonts\STSONG.TTF",
    r"C:\Windows\Fonts\msyhbd.ttc",
]

CLEAN_CN_FONTS = [
    r"C:\Windows\Fonts\STZHONGS.TTF",
    r"C:\Windows\Fonts\STSONG.TTF",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
]

CLEAN_EN_FONTS = [
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\constanb.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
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


def make_scored_stone(
    h: int, w: int, seed: int, base_rgb: tuple[float, float, float],
    rows: int = 12, cols: int = 6, joint_w: int = 3,
    joint_darken: float = 24.0, stagger: bool = True, speckle: float = 8.0
):
    nf = make_noise(h, w, seed, blur=0.8)
    nm = make_noise(h, w, seed + 1, blur=3.6)
    ns = make_noise(h, w, seed + 2, blur=0.0)
    r = np.full((h, w), base_rgb[0], dtype=np.float32) + (nf - 0.5) * 9 + (nm - 0.5) * 10 + (ns - 0.5) * speckle
    g = np.full((h, w), base_rgb[1], dtype=np.float32) + (nf - 0.5) * 9 + (nm - 0.5) * 9 + (ns - 0.5) * speckle
    b = np.full((h, w), base_rgb[2], dtype=np.float32) + (nf - 0.5) * 8 + (nm - 0.5) * 9 + (ns - 0.5) * (speckle * 0.9)
    ht = 0.62 + (nf - 0.5) * 0.05 + (ns - 0.5) * 0.03

    row_h = max(1, h // rows)
    col_w = max(1, w // cols)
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


def make_terracotta_tiles(h: int, w: int, seed: int):
    """Authentic vibrant sunlit XMU Jiageng terracotta-orange corrugated barrel roof tiles."""
    y_idx = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    x_idx = np.linspace(0, 1, w, dtype=np.float32)[None, :]

    # Vertical corrugated barrel ribs (28 ribs across 512px) + overlapping horizontal tile courses (16 courses)
    ribs = 28.0
    courses = 16.0
    wave = np.sin(x_idx * ribs * 2.0 * math.pi)
    ridge_shape = np.clip(0.5 + 0.5 * wave, 0.0, 1.0) ** 0.72
    course_frac = (y_idx * courses) % 1.0
    lap_step = np.where(course_frac < 0.14, 0.35 + (course_frac / 0.14) * 0.65, 1.0)
    lap_shadow = np.where(course_frac < 0.12, 1.0 - (1.0 - course_frac / 0.12) * 0.30, 1.0)

    nf = make_noise(h, w, seed, blur=1.0)
    nm = make_noise(h, w, seed + 1, blur=5.0)
    tile_var = np.zeros((h, w), dtype=np.float32)
    rng = np.random.default_rng(seed + 7)
    cw = w / ribs
    ch = h / courses
    for r_i in range(int(courses)):
        y0, y1 = int(r_i * ch), min(h, int((r_i + 1) * ch))
        for c_i in range(int(ribs)):
            x0, x1 = int(c_i * cw), min(w, int((c_i + 1) * cw))
            tile_var[y0:y1, x0:x1] = rng.uniform(-11.0, 11.0)

    shade = (0.76 + 0.24 * ridge_shape) * lap_shadow
    r = (212.0 + tile_var + (nf - 0.5) * 14 + (nm - 0.5) * 14) * shade
    g = (94.0 + tile_var * 0.52 + (nf - 0.5) * 9 + (nm - 0.5) * 8) * shade
    b = (56.0 + tile_var * 0.35 + (nf - 0.5) * 7 + (nm - 0.5) * 6) * shade

    ht = np.clip(0.22 + 0.58 * ridge_shape * lap_step + (nf - 0.5) * 0.04, 0.0, 1.0)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_maroon_brick(h: int, w: int, seed: int):
    """Deep maroon-red Fujian split brick & polished burgundy granite (Songen portal & Jiageng gables)."""
    nf = make_noise(h, w, seed, blur=0.8)
    nm = make_noise(h, w, seed + 1, blur=3.8)
    r = np.full((h, w), 140.0, dtype=np.float32) + (nf - 0.5) * 14 + (nm - 0.5) * 12
    g = np.full((h, w), 62.0, dtype=np.float32) + (nf - 0.5) * 9 + (nm - 0.5) * 8
    b = np.full((h, w), 52.0, dtype=np.float32) + (nf - 0.5) * 8 + (nm - 0.5) * 7
    ht = 0.68 + (nf - 0.5) * 0.06

    rows, cols = 22, 10
    rh, cw = h // rows, w // cols
    rng = np.random.default_rng(seed + 17)
    for row in range(rows):
        y0, y1 = row * rh, min(h, (row + 1) * rh)
        off = (cw // 2) if (row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0, x1 = max(0, col * cw + off), min(w, (col + 1) * cw + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-9.0, 9.0)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt * 0.55
            b[y0:y1, x0:x1] += dt * 0.45
            if x0 > 0:
                mx1 = min(w, x0 + 2)
                r[y0:y1, x0:mx1] = 166
                g[y0:y1, x0:mx1] = 158
                b[y0:y1, x0:mx1] = 152
                ht[y0:y1, x0:mx1] = 0.28
        my1 = min(h, y0 + 2)
        r[y0:my1, :] = 172
        g[y0:my1, :] = 164
        b[y0:my1, :] = 158
        ht[y0:my1, :] = 0.24

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_teal_curtain_glass(h: int, w: int, seed: int):
    """Reflective emerald-teal architectural curtain glass with crisp dark aluminum mullions."""
    y_grad = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    x_grad = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    nf = make_noise(h, w, seed, blur=4.0)
    sky = 0.85 + 0.25 * (1.0 - y_grad) + 0.08 * np.sin(x_grad * 6.0 + y_grad * 4.0)
    r = (36.0 + (nf - 0.5) * 10) * sky
    g = (98.0 + (nf - 0.5) * 14) * sky
    b = (104.0 + (nf - 0.5) * 14) * sky
    ht = np.full((h, w), 0.50, dtype=np.float32)

    # Dark anodized bronze-slate mullion grid (4 cols x 4 rows)
    for k in range(0, w, w // 4):
        x1 = min(w, k + 7)
        r[:, k:x1] = 32; g[:, k:x1] = 44; b[:, k:x1] = 46; ht[:, k:x1] = 0.78
    for k in range(0, h, h // 4):
        y1 = min(h, k + 7)
        r[k:y1, :] = 32; g[k:y1, :] = 44; b[k:y1, :] = 46; ht[k:y1, :] = 0.78

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_mint_canopy_glass(h: int, w: int, seed: int):
    """Iconic Songen East entrance pale-mint arched glass & steel spaceframe canopy."""
    nf = make_noise(h, w, seed, blur=3.0)
    r = np.full((h, w), 124.0, dtype=np.float32) + (nf - 0.5) * 12
    g = np.full((h, w), 186.0, dtype=np.float32) + (nf - 0.5) * 14
    b = np.full((h, w), 122.0, dtype=np.float32) + (nf - 0.5) * 12
    ht = np.full((h, w), 0.52, dtype=np.float32)

    # Crisp metallic spaceframe grid + subtle diagonal truss bars
    im = Image.fromarray(np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8))
    him = Image.fromarray((ht * 255).astype(np.uint8), mode="L")
    dr = ImageDraw.Draw(im)
    hdr = ImageDraw.Draw(him)
    step = 64
    for x in range(0, w, step):
        dr.line([(x, 0), (x, h)], fill=(72, 114, 74), width=5)
        hdr.line([(x, 0), (x, h)], fill=205, width=5)
    for y in range(0, h, step):
        dr.line([(0, y), (w, y)], fill=(72, 114, 74), width=5)
        hdr.line([(0, y), (w, y)], fill=205, width=5)
    for d in range(-h, w + h, step * 2):
        dr.line([(d, 0), (d + h, h)], fill=(86, 132, 88), width=2)
        dr.line([(d, h), (d + h, 0)], fill=(86, 132, 88), width=2)
    return np.array(im, dtype=np.uint8), np.array(him, dtype=np.float32) / 255.0


def make_foliage(h: int, w: int, seed: int, base_rgb=(64, 112, 44)):
    n1 = make_noise(h, w, seed, blur=1.2)
    n2 = make_noise(h, w, seed + 1, blur=4.2)
    n3 = make_noise(h, w, seed + 2, blur=0.0)
    r = base_rgb[0] + (n1 - 0.5) * 34 + (n2 - 0.5) * 26 + (n3 - 0.5) * 16
    g = base_rgb[1] + (n1 - 0.5) * 44 + (n2 - 0.5) * 32 + (n3 - 0.5) * 18
    b = base_rgb[2] + (n1 - 0.5) * 22 + (n2 - 0.5) * 16 + (n3 - 0.5) * 10
    ht = np.clip(0.28 + 0.45 * n1 + 0.22 * n2 + 0.08 * n3, 0.0, 1.0)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_gold_calligraphy_plaque(text: str, w: int = 512, h: int = 256, seed: int = 100):
    """Crisp gilded traditional Chinese brush calligraphy plaque on pale cream Fujian granite."""
    bg_rgb, bg_ht = make_scored_stone(h, w, seed, (232, 229, 222), rows=2, cols=3, joint_w=2, joint_darken=14.0, stagger=False)
    im = Image.fromarray(bg_rgb, mode="RGB")
    dr = ImageDraw.Draw(im)

    # Subtle recessed architectural stone border frame
    dr.rectangle([10, 10, w - 11, h - 11], outline=(188, 184, 176), width=4)

    # Pick font size to fit wide cleanly with generous horizontal margin
    chars = list(text)
    font_sz = 108 if len(chars) <= 3 else (96 if len(chars) == 4 else 76)
    font = load_font(CALLIGRAPHY_FONTS, font_sz)

    # Measure individual glyphs and distribute evenly across width
    bboxes = [dr.textbbox((0, 0), ch, font=font) for ch in chars]
    widths = [bb[2] - bb[0] for bb in bboxes]
    heights = [bb[3] - bb[1] for bb in bboxes]
    total_w = sum(widths)
    avail_w = w - 96
    gap = max(6, (avail_w - total_w) // max(1, len(chars) - 1)) if len(chars) > 1 else 0
    span_w = total_w + gap * (len(chars) - 1)
    cx_start = (w - span_w - 24) // 2

    mask_gold = Image.new("L", (w, h), 0)
    mdr = ImageDraw.Draw(mask_gold)

    x_cur = cx_start
    for ch, bb, cw, ch_h in zip(chars, bboxes, widths, heights):
        # Verify glyph actually renders non-blank pixels!
        g_test = Image.new("L", (160, 160), 0)
        ImageDraw.Draw(g_test).text((12, 12), ch, font=font, fill=255)
        assert int(np.array(g_test).sum()) > 1000, f"Glyph '{ch}' missing or blank in calligraphy font!"

        y_top = (h - ch_h) // 2 - bb[1]
        x_draw = x_cur - bb[0]
        # Crisp cast shadow for 3D gilded raised brass-letter legibility
        dr.text((x_draw + 4, y_top + 5), ch, font=font, fill=(78, 64, 38))
        # Rich bold gilded warm metallic gold lettering (subtle 1px bolden for distance legibility)
        for ox, oy in [(0, 0), (1, 0), (0, 1), (-1, 0)]:
            dr.text((x_draw + ox, y_top + oy), ch, font=font, fill=(192, 148, 48))
            mdr.text((x_draw + ox, y_top + oy), ch, font=font, fill=255)
        dr.text((x_draw, y_top), ch, font=font, fill=(214, 174, 72))
        x_cur += cw + gap

    # Subtle red seal stamp cleanly to the right of the last character
    dr.rectangle([w - 30, h // 2 + 16, w - 16, h // 2 + 30], fill=(168, 42, 38))

    gold_arr = np.array(mask_gold, dtype=np.float32) / 255.0
    ht = np.clip(bg_ht + gold_arr * 0.28, 0.0, 1.0)
    metal = (gold_arr * 215.0).astype(np.uint8)
    gloss = np.clip(52 + gold_arr * 145.0, 0, 255).astype(np.uint8)
    return np.array(im, dtype=np.uint8), ht, metal, gloss


def make_songen_bilingual_plaque(w: int = 512, h: int = 256, seed: int = 120):
    """Exact white-and-blue stone entrance plaque: '颂恩楼 / Song'en Building' (05_细节_颂恩楼中英文牌.webp)."""
    im = Image.new("RGB", (w, h), (236, 238, 240))
    dr = ImageDraw.Draw(im)

    # Outer stone frame & iconic XMU powder-blue lower bar
    dr.rectangle([8, 8, w - 9, h - 9], fill=(244, 245, 246), outline=(146, 152, 160), width=4)
    bar_y0 = int(h * 0.74)
    dr.rectangle([12, bar_y0, w - 13, h - 13], fill=(92, 134, 178))

    f_cn = load_font(CLEAN_CN_FONTS, 92)
    f_en = load_font(CLEAN_EN_FONTS, 36)
    f_sub = load_font(CLEAN_CN_FONTS, 22)

    cn_txt = "颂  恩  楼"
    bb = dr.textbbox((0, 0), cn_txt, font=f_cn)
    dr.text(((w - (bb[2] - bb[0])) // 2 - bb[0], 26 - bb[1]), cn_txt, font=f_cn, fill=(28, 34, 42))

    en_txt = "Song'en  Building"
    bb2 = dr.textbbox((0, 0), en_txt, font=f_en)
    dr.text(((w - (bb2[2] - bb2[0])) // 2 - bb2[0], 136 - bb2[1]), en_txt, font=f_en, fill=(38, 46, 56))

    sub_txt = "厦 门 大 学"
    bb3 = dr.textbbox((0, 0), sub_txt, font=f_sub)
    dr.text(((w - (bb3[2] - bb3[0])) // 2 - bb3[0], bar_y0 + 16 - bb3[1]), sub_txt, font=f_sub, fill=(238, 242, 248))

    ht = np.full((h, w), 0.65, dtype=np.float32)
    ht[:10, :] = 0.35; ht[-10:, :] = 0.35; ht[:, :10] = 0.35; ht[:, -10:] = 0.35
    metal = np.full((h, w), 16, dtype=np.uint8)
    gloss = np.full((h, w), 135, dtype=np.uint8)
    return np.array(im, dtype=np.uint8), ht, metal, gloss


def save_cs2_5maps(asset_name: str, base_rgb: np.ndarray, height_map: np.ndarray,
                   metal: np.ndarray, coat: np.ndarray, gloss: np.ndarray,
                   snow_remove: np.ndarray, normal_strength: float = 3.2):
    out_dir = OUT_BASE / asset_name
    bak_dir = SRC_BASE / asset_name
    out_dir.mkdir(parents=True, exist_ok=True)
    bak_dir.mkdir(parents=True, exist_ok=True)

    # 1. BaseColor (RGBA, A=255)
    base_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base_rgba[:, :, :3] = base_rgb
    base_rgba[:, :, 3] = 255

    # 2. Normal (RGB, OpenGL +Y)
    normal_rgb = height_to_opengl_normal(height_map, strength=normal_strength)

    # 3. MaskMap (RGBA: R=Metal, G=Coat, B=0 STRICTLY, A=Glossiness)
    mask_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask_rgba[:, :, 0] = metal
    mask_rgba[:, :, 1] = coat
    mask_rgba[:, :, 2] = 0  # STRICT CS2 LAW
    mask_rgba[:, :, 3] = gloss
    assert int(mask_rgba[:, :, 2].max()) == 0, "MaskMap B channel MUST be 0!"

    # 4. ControlMask (RGBA: RGB=0, A=SnowRemove)
    ctrl_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl_rgba[:, :, 3] = snow_remove

    # 5. Emissive (RGB: 100% PURE BLACK max == 0)
    emis_rgb = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    assert int(emis_rgb.max()) == 0, "Emissive MUST be pure black (max == 0)!"

    files = [
        (f"{asset_name}_BaseColor.png", Image.fromarray(base_rgba, mode="RGBA")),
        (f"{asset_name}_Normal.png", Image.fromarray(normal_rgb, mode="RGB")),
        (f"{asset_name}_MaskMap.png", Image.fromarray(mask_rgba, mode="RGBA")),
        (f"{asset_name}_ControlMask.png", Image.fromarray(ctrl_rgba, mode="RGBA")),
        (f"{asset_name}_Emissive.png", Image.fromarray(emis_rgb, mode="RGB")),
    ]
    for fname, img in files:
        p_out = out_dir / fname
        p_bak = bak_dir / fname
        img.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [WROTE] {p_out} ({img.size[0]}x{img.size[1]} {img.mode})")


# ==============================================================================
# ATLAS 1: XMUSongenCluster (2048x2048)
# ==============================================================================
def build_songen_cluster_atlas():
    print("\n=== Generating 2048x2048 CS2 PBR Atlas: XMUSongenCluster ===")
    base = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    ht = np.full((SIZE, SIZE), 0.55, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 55, dtype=np.uint8)
    snow = np.zeros((SIZE, SIZE), dtype=np.uint8)

    def put(y0, y1, x0, x1, rgb, h_arr, m_val=0, c_val=0, g_val=55, s_val=0):
        base[y0:y1, x0:x1] = rgb
        ht[y0:y1, x0:x1] = h_arr
        metal[y0:y1, x0:x1] = m_val
        coat[y0:y1, x0:x1] = c_val
        gloss[y0:y1, x0:x1] = g_val
        snow[y0:y1, x0:x1] = s_val

    # Row 0 (py 0..512 -> v 0.75..1.00)
    rgb, h = make_scored_stone(512, 512, 10, (232, 229, 223), rows=10, cols=6, joint_w=2, joint_darken=15.0, stagger=False, speckle=5.5)
    put(0, 512, 0, 512, rgb, h, g_val=50)  # CREAM_GRANITE

    rgb, h = make_scored_stone(512, 512, 20, (178, 180, 181), rows=12, cols=6, joint_w=4, joint_darken=30.0, stagger=True, speckle=11.0)
    put(0, 512, 512, 1024, rgb, h, g_val=58)  # GREY_ASHLAR_PODIUM

    rgb, h = make_terracotta_tiles(512, 512, 30)
    put(0, 512, 1024, 1536, rgb, h, c_val=42, g_val=112)  # JIAGENG_ROOF_TILE

    rgb, h = make_maroon_brick(512, 512, 40)
    put(0, 512, 1536, 2048, rgb, h, g_val=64)  # MAROON_RED_BRICK

    # Row 1 (py 512..1024 -> v 0.50..0.75)
    rgb, h = make_teal_curtain_glass(512, 512, 50)
    put(512, 1024, 0, 512, rgb, h, m_val=24, c_val=175, g_val=218, s_val=255)  # TEAL_CURTAIN_GLASS

    rgb, h = make_mint_canopy_glass(512, 512, 60)
    put(512, 1024, 512, 1024, rgb, h, m_val=18, c_val=160, g_val=205, s_val=255)  # MINT_CANOPY_GLASS

    rgb, h = make_scored_stone(512, 512, 70, (242, 240, 236), rows=8, cols=4, joint_w=2, joint_darken=10.0, stagger=False, speckle=4.0)
    put(512, 1024, 1024, 1536, rgb, h, g_val=54)  # WHITE_TRIM_CORNICE

    # PLAZA_GRANITE_GRID with authentic alternating band stripes (03_正面_广场台阶与连廊.webp)
    rgb, h = make_scored_stone(512, 512, 80, (210, 206, 198), rows=8, cols=8, joint_w=3, joint_darken=22.0, stagger=False, speckle=9.0)
    # Darker grey granite architectural accent band along every 8th tile row/col
    rgb[0:38, :, :] = np.clip(rgb[0:38, :, :].astype(np.int32) - 34, 0, 255).astype(np.uint8)
    rgb[:, 0:38, :] = np.clip(rgb[:, 0:38, :].astype(np.int32) - 34, 0, 255).astype(np.uint8)
    put(512, 1024, 1536, 2048, rgb, h, g_val=64)  # PLAZA_GRANITE_GRID

    # Row 2 (py 1024..1536 -> v 0.25..0.50)
    rgb, h = make_scored_stone(512, 512, 90, (62, 60, 58), rows=6, cols=4, joint_w=2, joint_darken=12.0, stagger=False, speckle=4.0)
    put(1024, 1536, 0, 512, rgb, h, g_val=26, s_val=255)  # SHADED_COLONNADE

    # GRANITE_STEPS (horizontal stepped treads & nosing shadows)
    rgb, h = make_scored_stone(512, 512, 95, (192, 189, 182), rows=16, cols=4, joint_w=4, joint_darken=34.0, stagger=False, speckle=8.0)
    put(1024, 1536, 512, 1024, rgb, h, g_val=60)  # GRANITE_STEPS

    rgb, h = make_foliage(512, 512, 100, base_rgb=(66, 114, 46))
    put(1024, 1536, 1024, 1536, rgb, h, g_val=34)  # SHRUB_HEDGE

    # METAL_SILVER (left half px 1536..1792) + FLAG_CRIMSON (right half px 1792..2048)
    nf_m = make_noise(512, 256, 110, blur=0.8)
    m_rgb = np.stack([
        np.clip(178 + (nf_m - 0.5) * 14, 0, 255),
        np.clip(182 + (nf_m - 0.5) * 14, 0, 255),
        np.clip(188 + (nf_m - 0.5) * 14, 0, 255),
    ], axis=-1).astype(np.uint8)
    put(1024, 1536, 1536, 1792, m_rgb, 0.60 + (nf_m - 0.5) * 0.04, m_val=215, g_val=192, s_val=255)  # METAL_SILVER

    # Crimson Ceremonial Flag with waving ripple normal & gold star motif in upper hoist
    xg = np.linspace(0, 1, 256, dtype=np.float32)[None, :]
    yg = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    wave = np.sin(xg * 10.0 + yg * 3.5)
    fr = np.clip(196 + wave * 18, 0, 255)
    fg = np.clip(28 + wave * 8, 0, 255)
    fb = np.clip(30 + wave * 8, 0, 255)
    flag_im = Image.fromarray(np.stack([fr, fg, fb], axis=-1).astype(np.uint8), mode="RGB")
    fdr = ImageDraw.Draw(flag_im)
    # Stylized golden stars in upper-left hoist corner
    def draw_star(cx, cy, r_out, r_in):
        pts = []
        for k in range(10):
            ang = math.radians(-90 + k * 36)
            rr = r_out if k % 2 == 0 else r_in
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        fdr.polygon(pts, fill=(242, 206, 48))
    draw_star(48, 108, 26, 10)
    for sx, sy in [(92, 62), (108, 92), (108, 128), (92, 158)]:
        draw_star(sx, sy, 9, 3.8)
    put(1024, 1536, 1792, 2048, np.array(flag_im, dtype=np.uint8), 0.50 + 0.14 * wave, m_val=0, g_val=42, s_val=255)

    # Row 3 (py 1536..2048 -> v 0.00..0.25): 6 High-Res Crisp Building Plaques + 2 Architectural Trim Panels
    plaques_top = [
        (0,    512,  make_gold_calligraphy_plaque("頌恩樓", 512, 256, 201)),
        (512,  1024, make_songen_bilingual_plaque(512, 256, 202)),
        (1024, 1536, make_gold_calligraphy_plaque("保欣麗英樓", 512, 256, 203)),
        (1536, 2048, make_gold_calligraphy_plaque("成楓樓", 512, 256, 204)),
    ]
    for x0, x1, (prgb, pht, pmet, pgl) in plaques_top:
        put(1536, 1792, x0, x1, prgb, pht, m_val=pmet, g_val=pgl, s_val=255)

    plaques_bot = [
        (0,    512,  make_gold_calligraphy_plaque("祖營樓", 512, 256, 205)),
        (512,  1024, make_gold_calligraphy_plaque("鍾銘選樓", 512, 256, 206)),
    ]
    for x0, x1, (prgb, pht, pmet, pgl) in plaques_bot:
        put(1792, 2048, x0, x1, prgb, pht, m_val=pmet, g_val=pgl, s_val=255)

    # STONE_PLANTER_GRANITE (py 1792..2048, px 1024..1536)
    rgb, h = make_scored_stone(256, 512, 210, (196, 192, 184), rows=4, cols=6, joint_w=3, joint_darken=24.0, stagger=True, speckle=9.0)
    put(1792, 2048, 1024, 1536, rgb, h, g_val=58)

    # DARK_ROOF_MEMBRANE (py 1792..2048, px 1536..2048)
    rgb, h = make_scored_stone(256, 512, 220, (124, 126, 128), rows=6, cols=10, joint_w=2, joint_darken=18.0, stagger=False, speckle=7.0)
    put(1792, 2048, 1536, 2048, rgb, h, g_val=46)

    save_cs2_5maps("XMUSongenCluster", base, ht, metal, coat, gloss, snow, normal_strength=3.2)


# ==============================================================================
# ATLAS 2: XMUSongenLake (2048x2048)
# ==============================================================================
def make_circular_platform_medallion(size: int = 1024):
    """
    1024x1024 radial Fujian granite viewing deck matching 03_航拍_圆形亲水平台.jpg:
      - Concentric light-grey & pale-warm granite paving bands
      - Crisp radial fan joints (24 spokes)
      - Iconic central terracotta-red & pale-granite compass rose medallion
      - Outer dressed granite rim border
    """
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cx = cy = size * 0.5
    dx = (x - cx) / (size * 0.5)
    dy = (y - cy) / (size * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    nf = make_noise(size, size, 301, blur=1.2)
    nm = make_noise(size, size, 302, blur=4.5)
    ns = make_noise(size, size, 303, blur=0.0)

    # Base pale Fujian granite
    cr = np.full((size, size), 206.0, dtype=np.float32) + (nf - 0.5) * 10 + (nm - 0.5) * 10 + (ns - 0.5) * 8
    cg = np.full((size, size), 201.0, dtype=np.float32) + (nf - 0.5) * 10 + (nm - 0.5) * 9 + (ns - 0.5) * 8
    cb = np.full((size, size), 194.0, dtype=np.float32) + (nf - 0.5) * 9 + (nm - 0.5) * 9 + (ns - 0.5) * 7
    ht = 0.62 + (nf - 0.5) * 0.04

    # Concentric dark granite architectural rings
    for r_ring, rw, dark in [(0.94, 0.045, 34), (0.64, 0.018, 28), (0.36, 0.018, 28), (0.21, 0.014, 30)]:
        m = np.abs(r - r_ring) < rw
        cr[m] -= dark; cg[m] -= dark; cb[m] -= dark * 0.92
        ht[m] = 0.50

    # Iconic terracotta-red & cream compass rose medallion at center (r < 0.20, seen in 03_航拍_圆形亲水平台.jpg!)
    m_ter = (r >= 0.075) & (r <= 0.195)
    sector = ((ang + math.pi) / (2.0 * math.pi) * 8.0) % 1.0
    m_red = m_ter & ((sector < 0.42) | (sector > 0.58))
    cr[m_red] = 186.0 + (nf[m_red] - 0.5) * 12
    cg[m_red] = 94.0 + (nf[m_red] - 0.5) * 8
    cb[m_red] = 68.0 + (nf[m_red] - 0.5) * 8
    # Central cream-granite boss
    m_ctr = r < 0.075
    cr[m_ctr] = 222.0; cg[m_ctr] = 216.0; cb[m_ctr] = 206.0
    ht[m_ctr] = 0.68

    # Radial fan expansion joints (24 rays outside center medallion)
    ray_angle = np.abs(((ang + math.pi) % (2.0 * math.pi / 24.0)) - (math.pi / 24.0))
    arc_width = ray_angle * np.maximum(r, 0.05)
    m_joint = (r > 0.20) & (r < 0.96) & (arc_width < 0.0038)
    cr[m_joint] -= 28; cg[m_joint] -= 28; cb[m_joint] -= 26
    ht[m_joint] = 0.28

    # Secondary concentric slab joints
    for rr in np.linspace(0.28, 0.88, 7):
        mj = np.abs(r - rr) < 0.004
        cr[mj] -= 24; cg[mj] -= 24; cb[mj] -= 22
        ht[mj] = 0.30

    rgb = np.stack([np.clip(cr, 0, 255), np.clip(cg, 0, 255), np.clip(cb, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_boulder_granite(h: int, w: int, seed: int):
    """Authentic Xiamen coastal weathered monolithic granite boulders (05_全景, 06_近景)."""
    n1 = make_noise(h, w, seed, blur=1.8)
    n2 = make_noise(h, w, seed + 1, blur=7.5)
    n3 = make_noise(h, w, seed + 2, blur=24.0)
    n4 = make_noise(h, w, seed + 4, blur=42.0)
    ns = make_noise(h, w, seed + 3, blur=0.0)
    # Organic granite mottling & sparse natural fissures (no repeating stripes)
    fissure = np.clip((0.032 - np.abs(n3 - 0.50)) / 0.032, 0.0, 1.0) * np.clip((n2 - 0.35) * 2.5, 0.0, 1.0)
    lichen = np.clip((n4 - 0.62) / 0.25, 0.0, 1.0) * 0.45

    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    r = 152.0 + (n2 - 0.5) * 38 + (n3 - 0.5) * 34 + (ns - 0.5) * 16 - fissure * 46 - lichen * 36
    g = 146.0 + (n2 - 0.5) * 35 + (n3 - 0.5) * 30 + (ns - 0.5) * 15 - fissure * 44 - lichen * 24
    b = 135.0 + (n2 - 0.5) * 30 + (n3 - 0.5) * 26 + (ns - 0.5) * 14 - fissure * 40 - lichen * 34
    # Pale bleached coastal waterline highlight + damp mossy skirt near base
    damp = np.clip((y - 0.78) / 0.22, 0.0, 1.0)
    r = r * (1.0 - damp * 0.34) + 56.0 * damp * 0.34
    g = g * (1.0 - damp * 0.24) + 78.0 * damp * 0.24
    b = b * (1.0 - damp * 0.36) + 48.0 * damp * 0.36

    ht = np.clip(0.32 + 0.32 * n2 + 0.26 * n3 + 0.10 * n1 - fissure * 0.28, 0.0, 1.0)
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def build_songen_lake_atlas():
    print("\n=== Generating 2048x2048 CS2 PBR Atlas: XMUSongenLake ===")
    base = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    ht = np.full((SIZE, SIZE), 0.55, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 55, dtype=np.uint8)
    snow = np.zeros((SIZE, SIZE), dtype=np.uint8)

    def put(y0, y1, x0, x1, rgb, h_arr, m_val=0, c_val=0, g_val=55, s_val=0):
        base[y0:y1, x0:x1] = rgb
        ht[y0:y1, x0:x1] = h_arr
        metal[y0:y1, x0:x1] = m_val
        coat[y0:y1, x0:x1] = c_val
        gloss[y0:y1, x0:x1] = g_val
        snow[y0:y1, x0:x1] = s_val

    # 1. FURONG_LAKE_WATER (py 0..512, px 0..1024 -> u 0..0.5, v 0.75..1.0):
    #    Native CS2 High-Gloss PBR Specular Lake Water (replaces unsupported _Wtr submesh!).
    #    Authentic XMU Furong Lake calm emerald-teal coastal lake tones + multi-scale wind-ripple normals!
    n1 = make_noise(512, 1024, 401, blur=2.5)
    n2 = make_noise(512, 1024, 402, blur=10.0)
    n3 = make_noise(512, 1024, 403, blur=28.0)
    yy_w, xx_w = np.mgrid[0:512, 0:1024].astype(np.float32)
    u_rad = xx_w * (2.0 * math.pi / 1024.0)
    v_rad = yy_w * (2.0 * math.pi / 512.0)
    # Tileable multi-directional wind swells & capillary micro-ripples for crisp HDRP sun glints
    rip = (
        0.34 * np.sin(u_rad * 14.0 + v_rad * 4.0 + n2 * 3.8)
        + 0.24 * np.sin(u_rad * 26.0 - v_rad * 11.0 + n1 * 2.6)
        + 0.16 * np.sin(u_rad * 48.0 + v_rad * 22.0 + n1 * 4.2)
        + 0.12 * np.cos(u_rad * 9.0 - v_rad * 17.0 + n3 * 3.0)
    )
    wr = np.clip(26.0 + (n3 - 0.5) * 16.0 + (n2 - 0.5) * 10.0 + rip * 7.0, 12, 95)
    wg = np.clip(78.0 + (n3 - 0.5) * 20.0 + (n2 - 0.5) * 14.0 + rip * 10.0, 38, 138)
    wb = np.clip(82.0 + (n3 - 0.5) * 22.0 + (n2 - 0.5) * 14.0 + rip * 11.0, 44, 148)
    w_ht = np.clip(0.50 + rip * 0.16 + (n1 - 0.5) * 0.08, 0.0, 1.0)
    put(
        0, 512, 0, 1024,
        np.stack([wr, wg, wb], axis=-1).astype(np.uint8),
        w_ht,
        m_val=20, c_val=248, g_val=246, s_val=255,
    )

    # 2. SEAWALL_GRANITE (py 0..512, px 1024..2048 -> u 0.5..1.0, v 0.75..1.0)
    rgb, h = make_scored_stone(512, 1024, 410, (176, 173, 165), rows=8, cols=12, joint_w=4, joint_darken=32.0, stagger=True, speckle=11.0)
    # Subtle damp darker mossy band on lower portion of seawall courses
    yg = np.linspace(0, 1, 512, dtype=np.float32)[:, None, None]
    damp = np.clip((yg - 0.68) / 0.32, 0.0, 1.0)
    rgb = np.clip(rgb.astype(np.float32) * (1.0 - damp * 0.28) + np.array([58, 72, 52]) * damp * 0.28, 0, 255).astype(np.uint8)
    put(0, 512, 1024, 2048, rgb, h, g_val=64)

    # 3. VIEWING_DECK_MEDALLION (py 512..1536, px 0..1024 -> u 0..0.5, v 0.25..0.75) — Full 1024x1024!
    rgb, h = make_circular_platform_medallion(1024)
    put(512, 1536, 0, 1024, rgb, h, g_val=66)

    # 4. WATERFRONT_GRANITE_TILE (py 512..1024, px 1024..2048 -> u 0.5..1.0, v 0.50..0.75)
    rgb, h = make_scored_stone(512, 1024, 420, (204, 200, 192), rows=8, cols=16, joint_w=3, joint_darken=24.0, stagger=False, speckle=8.5)
    put(512, 1024, 1024, 2048, rgb, h, g_val=64)

    # 5. LAKESIDE_BOULDER (py 1024..1536, px 1024..2048 -> u 0.5..1.0, v 0.25..0.50)
    rgb, h = make_boulder_granite(512, 1024, 430)
    put(1024, 1536, 1024, 2048, rgb, h, g_val=54)

    # 6. PENINSULA_LAWN (py 1536..2048, px 0..768 -> u 0..0.375, v 0.00..0.25)
    rgb, h = make_foliage(512, 768, 440, base_rgb=(78, 122, 52))
    put(1536, 2048, 0, 768, rgb, h, g_val=30)

    # 7. PENINSULA_HEDGE_SHRUB (py 1536..2048, px 768..1408 -> u 0.375..0.6875, v 0.00..0.25)
    rgb, h = make_foliage(512, 640, 450, base_rgb=(54, 102, 38))
    put(1536, 2048, 768, 1408, rgb, h, g_val=36)

    # 8. WOOD_BRIDGE (py 1536..2048, px 1408..1792 -> u 0.6875..0.875, v 0.00..0.25)
    rgb, h = make_scored_stone(512, 384, 460, (144, 106, 70), rows=24, cols=2, joint_w=3, joint_darken=32.0, stagger=False, speckle=9.0)
    put(1536, 2048, 1408, 1792, rgb, h, g_val=48)

    # 9. BLACK_SWAN (px 1792..1960) + SWAN_BEAK_RED (px 1960..2048)
    nf_s = make_noise(512, 168, 470, blur=1.0)
    s_rgb = np.stack([
        np.clip(24 + (nf_s - 0.5) * 12, 0, 255),
        np.clip(26 + (nf_s - 0.5) * 12, 0, 255),
        np.clip(32 + (nf_s - 0.5) * 14, 0, 255),
    ], axis=-1).astype(np.uint8)
    put(1536, 2048, 1792, 1960, s_rgb, 0.55 + (nf_s - 0.5) * 0.08, g_val=95, s_val=255)

    b_rgb = np.full((512, 88, 3), (218, 62, 42), dtype=np.uint8)
    put(1536, 2048, 1960, 2048, b_rgb, np.full((512, 88), 0.60, dtype=np.float32), g_val=110, s_val=255)

    save_cs2_5maps("XMUSongenLake", base, ht, metal, coat, gloss, snow, normal_strength=3.4)


if __name__ == "__main__":
    build_songen_cluster_atlas()
    build_songen_lake_atlas()
    print("\n[DONE] Both 2K 5-map CS2 PBR suites generated & backed up successfully!")
