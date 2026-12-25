"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlas for Lane 3A: XMUTier2WestAcademic
==============================================================================
Builds the strict Cities: Skylines II v1.7.0f1 5-map PBR texture suite for the
6-building West & Qunxian-Rear Tier 2 Academic Cluster:
  1. 卢嘉锡楼 (b-156412903) — cream stucco + warm red-brick vertical grid + 盧嘉錫樓 plaque
  2. 亦玄馆   (b-560033656) — pale cream ceramic tile + red-brick wings + 亦玄館 plaque
  3. 群贤二   (b-156122777) — rusticated Fujian granite ashlar + crimson framed windows
  4. 同安二   (b-156122782) — pale Fujian granite veranda + white fretwork balustrades + blue-white ridge
  5. 集美二   (b-156122801) — pale Fujian granite veranda + white fretwork balustrades + blue-white ridge
  6. 基金楼   (b-156165999) — cream & ice-blue ceramic strip tiles + blue-glass stairwell + 基金樓 plaque

CS2 v1.7.0f1 MANDATORY RULES:
  - XMUTier2WestAcademic_Emissive.png MUST be 100% pure black (0, 0, 0) (assert int(emis.max()) == 0).
  - XMUTier2WestAcademic_MaskMap.png Blue channel strictly 0 everywhere.
  - XMUTier2WestAcademic_Normal.png strictly OpenGL +Y (computed per-region for zero seam bleed).
  - High-contrast daylight bronze-gold calligraphy plaques rendered with C:\\Windows\\Fonts\\simkai.ttf.

Outputs (saved to BOTH 04_ProjectFiles/XMUTier2WestAcademic/ AND 03_Texture_Sources/P3_Tier2_WestAcademic/):
  - XMUTier2WestAcademic_BaseColor.png   (2048x2048 RGBA, A=255)
  - XMUTier2WestAcademic_Normal.png      (2048x2048 RGB, OpenGL +Y)
  - XMUTier2WestAcademic_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  - XMUTier2WestAcademic_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove 255=NoSnow)
  - XMUTier2WestAcademic_Emissive.png    (2048x2048 RGB, 100% pure black 0,0,0)

Usage:
  py 06_Scripts\\generate_p3_t2_west_textures.py
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SIZE = 2048
ASSET_NAME = "XMUTier2WestAcademic"
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
OUT_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME
BAK_DIR = PROJECT_ROOT / "03_Texture_Sources" / "P3_Tier2_WestAcademic"

KAI_FONT_PATH = r"C:\Windows\Fonts\simkai.ttf"


def load_kai_font(px_size: int) -> ImageFont.FreeTypeFont:
    assert os.path.isfile(KAI_FONT_PATH), f"Required font missing: {KAI_FONT_PATH}"
    return ImageFont.truetype(KAI_FONT_PATH, px_size)


def make_noise(h: int, w: int, seed: int, blur: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if blur > 0.0:
        im = Image.fromarray((n * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def height_to_opengl_normal_region(hmap: np.ndarray, strength: float = 3.4) -> np.ndarray:
    """Convert a region float32 heightmap [0..1] to OpenGL +Y RGB uint8 normal map using edge-clamped gradients."""
    padded = np.pad(hmap, ((1, 1), (1, 1)), mode="edge")
    gx = (padded[1:-1, 2:] - padded[1:-1, :-2]) * 0.5 * strength
    gy = (padded[2:, 1:-1] - padded[:-2, 1:-1]) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y: downward pixel gradient -> positive green channel
    nz = np.ones_like(hmap, dtype=np.float32)
    inv_len = 1.0 / (np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8)
    out = np.zeros((hmap.shape[0], hmap.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def make_granite_ashlar(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Rusticated pale Fujian granite ashlar masonry (matching Qunxian 2, Tongan 2, Jimei 2 photos)."""
    nf = make_noise(h, w, seed, blur=0.5)
    nm = make_noise(h, w, seed + 1, blur=2.4)
    nb = make_noise(h, w, seed + 2, blur=10.0)
    speck = (make_noise(h, w, seed + 3, blur=0.0) > 0.86).astype(np.float32) * -18.0
    mica = (make_noise(h, w, seed + 4, blur=0.0) > 0.92).astype(np.float32) * 14.0

    # Warm pale Fujian granite (calibrated to 同安二_01 & 群贤二_01)
    r = 204.0 + (nf - 0.5) * 18 + (nm - 0.5) * 14 + (nb - 0.5) * 10 + speck + mica
    g = 197.0 + (nf - 0.5) * 17 + (nm - 0.5) * 13 + (nb - 0.5) * 10 + speck + mica
    b = 183.0 + (nf - 0.5) * 15 + (nm - 0.5) * 11 + (nb - 0.5) * 9 + speck + mica
    ht = 0.68 + (nf - 0.5) * 0.14 + (nm - 0.5) * 0.10

    rows = 12
    cols = 10
    row_h = h // rows
    col_w = w // cols
    rng = np.random.default_rng(seed + 42)
    for row in range(rows):
        y0 = row * row_h
        y1 = h if row == rows - 1 else (y0 + row_h)
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            tone = rng.uniform(-9.0, 9.0)
            r[y0:y1, x0:x1] += tone
            g[y0:y1, x0:x1] += tone * 0.95
            b[y0:y1, x0:x1] += tone * 0.85
            # Chiseled rusticated pillow bevel around each granite block
            yy = np.linspace(0.0, 1.0, y1 - y0, dtype=np.float32)[:, None]
            xx = np.linspace(0.0, 1.0, x1 - x0, dtype=np.float32)[None, :]
            edge_y = np.minimum(yy, 1.0 - yy)
            edge_x = np.minimum(xx, 1.0 - xx)
            bevel = np.clip(np.minimum(edge_y * 7.5, edge_x * 9.0), 0.0, 1.0)
            ht[y0:y1, x0:x1] = 0.34 + bevel * 0.42 + (nf[y0:y1, x0:x1] - 0.5) * 0.10
            # Vertical mortar joint
            if x0 > 0:
                mx1 = min(w, x0 + 4)
                r[y0:y1, x0:mx1] = 136.0 + (nf[y0:y1, x0:mx1] - 0.5) * 14
                g[y0:y1, x0:mx1] = 131.0 + (nf[y0:y1, x0:mx1] - 0.5) * 14
                b[y0:y1, x0:mx1] = 122.0 + (nf[y0:y1, x0:mx1] - 0.5) * 12
                ht[y0:y1, x0:mx1] = 0.15
        # Horizontal recessed rusticated mortar groove
        my1 = min(h, y0 + 5)
        r[y0:my1, :] = 128.0 + (nf[y0:my1, :] - 0.5) * 14
        g[y0:my1, :] = 124.0 + (nf[y0:my1, :] - 0.5) * 14
        b[y0:my1, :] = 115.0 + (nf[y0:my1, :] - 0.5) * 12
        ht[y0:my1, :] = 0.12

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_terracotta_roof(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """
    Vibrant Minnan orange-red corrugated terracotta barrel tiles.
    Tile ribs run VERTICALLY (along V / py), overlapping courses run HORIZONTALLY (along U / px)
    so roof faces with U along ridge and V running down-slope always align tiles down-slope!
    """
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    nf = make_noise(h, w, seed, blur=0.9)
    nm = make_noise(h, w, seed + 1, blur=4.5)
    nb = make_noise(h, w, seed + 2, blur=16.0)

    num_ribs = 44
    num_courses = 24
    phase = (xx * num_ribs) % 1.0
    is_rib = phase < 0.54
    rib_arc = np.where(is_rib, np.sin(np.clip(phase / 0.54, 0.0, 1.0) * np.pi), 0.0)
    pan_arc = np.where(~is_rib, -0.32 * np.sin(np.clip((phase - 0.54) / 0.46, 0.0, 1.0) * np.pi), 0.0)

    course = (yy * num_courses) % 1.0
    overlap_shadow = (course > 0.87).astype(np.float32) * 34.0
    lap_step = np.where(course > 0.87, 0.0, 1.0 - course * 0.55)

    # Rich Minnan sun-baked orange-red terracotta (matching 同安二_01, 02_卢嘉锡楼, 90_西区卫星俯视)
    r = 196.0 + rib_arc * 24 + pan_arc * 18 + (nf - 0.5) * 14 + (nm - 0.5) * 16 + (nb - 0.5) * 10 - overlap_shadow
    g = 86.0  + rib_arc * 15 + pan_arc * 12 + (nf - 0.5) * 10 + (nm - 0.5) * 11 + (nb - 0.5) * 7  - overlap_shadow * 0.65
    b = 44.0  + rib_arc * 8  + pan_arc * 6  + (nf - 0.5) * 8  + (nm - 0.5) * 8  - overlap_shadow * 0.45

    ht = 0.36 + rib_arc * 0.46 + pan_arc * 0.16 + lap_step * 0.16 + (nf - 0.5) * 0.04
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_red_brick(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Warm Minnan terracotta red-brick facing (Lu Jiaxi panels & arch trim, Yixuan end wings)."""
    nf = make_noise(h, w, seed, blur=0.7)
    nm = make_noise(h, w, seed + 1, blur=3.6)
    r = 152.0 + (nf - 0.5) * 16 + (nm - 0.5) * 14
    g = 64.0  + (nf - 0.5) * 11 + (nm - 0.5) * 10
    b = 46.0  + (nf - 0.5) * 9  + (nm - 0.5) * 8
    ht = 0.68 + (nf - 0.5) * 0.09

    rows, cols = 28, 12
    row_h, col_w = h // rows, w // cols
    rng = np.random.default_rng(seed + 19)
    for row in range(rows):
        y0 = row * row_h
        y1 = h if row == rows - 1 else (y0 + row_h)
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-12.0, 11.0)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt * 0.62
            b[y0:y1, x0:x1] += dt * 0.48
            if x0 > 0:
                mx1 = min(w, x0 + 2)
                r[y0:y1, x0:mx1] = 178.0
                g[y0:y1, x0:mx1] = 170.0
                b[y0:y1, x0:mx1] = 158.0
                ht[y0:y1, x0:mx1] = 0.24
        my1 = min(h, y0 + 2)
        r[y0:my1, :] = 176.0
        g[y0:my1, :] = 168.0
        b[y0:my1, :] = 156.0
        ht[y0:my1, :] = 0.22

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_ceramic_strip_tile(h: int, w: int, seed: int, base_rgb: tuple[float, float, float],
                            rows: int = 32, cols: int = 10, mortar_rgb=(178, 174, 168),
                            stagger: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Narrow glazed ceramic facade strip tiles (Yixuan pale cream & Jijin cream/ice-blue)."""
    nf = make_noise(h, w, seed, blur=0.7)
    nm = make_noise(h, w, seed + 1, blur=4.0)
    r = base_rgb[0] + (nf - 0.5) * 9 + (nm - 0.5) * 8
    g = base_rgb[1] + (nf - 0.5) * 9 + (nm - 0.5) * 8
    b = base_rgb[2] + (nf - 0.5) * 8 + (nm - 0.5) * 7
    ht = 0.66 + (nf - 0.5) * 0.04

    row_h, col_w = h // rows, w // cols
    rng = np.random.default_rng(seed + 77)
    for row in range(rows):
        y0 = row * row_h
        y1 = h if row == rows - 1 else (y0 + row_h)
        off = (col_w // 2) if (stagger and row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-5.5, 5.5)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt
            b[y0:y1, x0:x1] += dt * 0.9
            if x0 > 0:
                mx1 = min(w, x0 + 2)
                r[y0:y1, x0:mx1] = mortar_rgb[0]
                g[y0:y1, x0:mx1] = mortar_rgb[1]
                b[y0:y1, x0:mx1] = mortar_rgb[2]
                ht[y0:y1, x0:mx1] = 0.28
        my1 = min(h, y0 + 2)
        r[y0:my1, :] = mortar_rgb[0]
        g[y0:my1, :] = mortar_rgb[1]
        b[y0:my1, :] = mortar_rgb[2]
        ht[y0:my1, :] = 0.26

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_cream_stucco(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Warm architectural cream-ivory stucco (Lu Jiaxi grid/portal & veranda interior walls)."""
    nf = make_noise(h, w, seed, blur=0.9)
    nm = make_noise(h, w, seed + 1, blur=6.0)
    r = 228.0 + (nf - 0.5) * 9 + (nm - 0.5) * 9
    g = 218.0 + (nf - 0.5) * 9 + (nm - 0.5) * 9
    b = 192.0 + (nf - 0.5) * 8 + (nm - 0.5) * 8
    ht = 0.54 + (nf - 0.5) * 0.05
    # Subtle architectural reveal lines
    for sy in (128, 256, 384):
        r[sy:sy + 2, :] -= 14
        g[sy:sy + 2, :] -= 14
        b[sy:sy + 2, :] -= 12
        ht[sy:sy + 2, :] = 0.36
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_ridge_ornament(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Jiageng blue-white openwork ornamental ceramic roof ridge frieze (calibrated to 同安二_01)."""
    nf = make_noise(h, w, seed, blur=0.8)
    img = Image.new("RGB", (w, h), (226, 224, 218))
    dr = ImageDraw.Draw(img)
    h_img = Image.new("L", (w, h), 170)
    hdr = ImageDraw.Draw(h_img)

    # Top white porcelain cap molding
    dr.rectangle([0, 0, w, 72], fill=(236, 235, 230))
    hdr.rectangle([0, 0, w, 72], fill=225)
    dr.rectangle([0, 72, w, 92], fill=(160, 168, 178))
    hdr.rectangle([0, 72, w, 92], fill=135)

    # Bottom terracotta-white base flange sitting on roof ridge
    dr.rectangle([0, h - 98, w, h], fill=(214, 210, 202))
    hdr.rectangle([0, h - 98, w, h], fill=210)
    dr.rectangle([0, h - 118, w, h - 98], fill=(148, 158, 170))
    hdr.rectangle([0, h - 118, w, h - 98], fill=130)

    # Central deep blue-slate ornamental openwork ceramic lattice frieze
    y_top, y_bot = 92, h - 118
    dr.rectangle([0, y_top, w, y_bot], fill=(64, 88, 114))
    hdr.rectangle([0, y_top, w, y_bot], fill=55)

    # Repeating white porcelain Chinese fretwork / cloud-scroll motifs
    n_cells = 8
    cw = w // n_cells
    for i in range(n_cells):
        x0 = i * cw
        x1 = x0 + cw
        pad = 8
        # Outer white tile frame
        dr.rectangle([x0 + pad, y_top + 14, x1 - pad, y_bot - 14], outline=(232, 230, 224), width=8)
        hdr.rectangle([x0 + pad, y_top + 14, x1 - pad, y_bot - 14], outline=220, width=8)
        # Inner concentric fretwork diamond/key motif
        cx, cy = (x0 + x1) // 2, (y_top + y_bot) // 2
        rx, ry = cw // 2 - 18, (y_bot - y_top) // 2 - 36
        dr.rectangle([cx - rx, cy - ry, cx + rx, cy + ry], outline=(218, 220, 218), width=6)
        hdr.rectangle([cx - rx, cy - ry, cx + rx, cy + ry], outline=200, width=6)
        # Central bright porcelain blossom boss
        dr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(236, 235, 228))
        hdr.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=235)
        # Vertical divider rib
        dr.rectangle([x0 - 3, y_top, x0 + 3, y_bot], fill=(224, 222, 216))
        hdr.rectangle([x0 - 3, y_top, x0 + 3, y_bot], fill=215)

    arr = np.array(img, dtype=np.float32) + (nf[:, :, None] - 0.5) * 10.0
    ht = np.array(h_img, dtype=np.float32) / 255.0
    return np.clip(arr, 0, 255).astype(np.uint8), ht


def make_white_balustrade(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Signature Tongan 2 / Jimei 2 crisp white geometric fretwork veranda balustrade
    (calibrated directly to 同安二_01_柱廊与瓦檐.jpg).
    Returns (rgb, height, snow_remove_mask).
    """
    nf = make_noise(h, w, seed, blur=0.8)
    img = Image.new("RGB", (w, h), (44, 46, 48))  # Deep shaded veranda backing behind cutouts
    dr = ImageDraw.Draw(img)
    h_img = Image.new("L", (w, h), 30)
    hdr = ImageDraw.Draw(h_img)
    sn_img = Image.new("L", (w, h), 255)  # Cutouts & underside don't hold snow
    sndr = ImageDraw.Draw(sn_img)

    # Top crisp white concrete handrail & coping
    dr.rectangle([0, 0, w, 68], fill=(234, 232, 226))
    hdr.rectangle([0, 0, w, 68], fill=235)
    sndr.rectangle([0, 0, w, 40], fill=90)
    # Shadow line beneath handrail
    dr.rectangle([0, 68, w, 82], fill=(162, 160, 154))
    hdr.rectangle([0, 68, w, 82], fill=150)

    # Bottom white spandrel apron beam (matches the solid white lower beam in 同安二_01!)
    dr.rectangle([0, h - 148, w, h], fill=(228, 226, 220))
    hdr.rectangle([0, h - 148, w, h], fill=225)
    dr.rectangle([0, h - 154, w, h - 144], fill=(178, 176, 170))
    hdr.rectangle([0, h - 154, w, h - 144], fill=180)

    # Middle geometric Chinese fretwork cutouts (exact pattern from 同安二_01!)
    y0, y1 = 82, h - 154
    n_panels = 4
    pw = w // n_panels
    for i in range(n_panels):
        x0 = i * pw
        x1 = x0 + pw
        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2
        # Vertical mullion pillar between panels
        dr.rectangle([x0, y0, x0 + 18, y1], fill=(230, 228, 222))
        hdr.rectangle([x0, y0, x0 + 18, y1], fill=225)
        dr.rectangle([x1 - 18, y0, x1, y1], fill=(230, 228, 222))
        hdr.rectangle([x1 - 18, y0, x1, y1], fill=225)
        # Outer white square frame
        dr.rectangle([x0 + 18, y0 + 14, x1 - 18, y1 - 14], outline=(232, 230, 224), width=16)
        hdr.rectangle([x0 + 18, y0 + 14, x1 - 18, y1 - 14], outline=228, width=16)
        # Horizontal & vertical connecting white crossbars
        dr.rectangle([x0 + 18, cy - 8, x1 - 18, cy + 8], fill=(228, 226, 220))
        hdr.rectangle([x0 + 18, cy - 8, x1 - 18, cy + 8], fill=222)
        dr.rectangle([cx - 8, y0 + 14, cx + 8, y1 - 14], fill=(228, 226, 220))
        hdr.rectangle([cx - 8, y0 + 14, cx + 8, y1 - 14], fill=222)
        # Inner crisp white nested square ring
        dr.rectangle([cx - 28, cy - 42, cx + 28, cy + 42], fill=(44, 46, 48), outline=(234, 232, 226), width=14)
        hdr.rectangle([cx - 28, cy - 42, cx + 28, cy + 42], fill=35, outline=232, width=14)

    arr = np.array(img, dtype=np.float32) + (nf[:, :, None] - 0.5) * 10.0
    ht = np.array(h_img, dtype=np.float32) / 255.0
    sn = np.array(sn_img, dtype=np.uint8)
    return np.clip(arr, 0, 255).astype(np.uint8), ht, sn


def make_crimson_wood(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Deep XMU heritage crimson-maroon painted timber frames, mullions, doors, and roof fascias."""
    nf = make_noise(h, w, seed, blur=0.8)
    # Fine vertical wood grain + shutter louver horizontal hints
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    grain = np.sin(xx * 180.0 + nf * 4.0) * 4.5 + np.sin(yy * 40.0) * 2.5
    r = 96.0 + grain + (nf - 0.5) * 12
    g = 28.0 + grain * 0.4 + (nf - 0.5) * 7
    b = 24.0 + grain * 0.35 + (nf - 0.5) * 6
    ht = 0.55 + grain * 0.015 + (nf - 0.5) * 0.05
    # Subtle timber panel frame grooves
    for sy in range(0, h, 128):
        r[sy:sy + 3, :] -= 18
        g[sy:sy + 3, :] -= 8
        b[sy:sy + 3, :] -= 6
        ht[sy:sy + 3, :] = 0.32
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_flat_roof(h: int, w: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Weathered light concrete paver / gravel flat roof (Lu Jiaxi terrace, Yixuan center, Jijin roof)."""
    nf = make_noise(h, w, seed, blur=0.6)
    nm = make_noise(h, w, seed + 1, blur=4.0)
    nb = make_noise(h, w, seed + 2, blur=14.0)
    r = 172.0 + (nf - 0.5) * 18 + (nm - 0.5) * 16 + (nb - 0.5) * 14
    g = 170.0 + (nf - 0.5) * 17 + (nm - 0.5) * 15 + (nb - 0.5) * 14
    b = 162.0 + (nf - 0.5) * 15 + (nm - 0.5) * 14 + (nb - 0.5) * 12
    ht = 0.52 + (nf - 0.5) * 0.12 + (nm - 0.5) * 0.08
    # Expansion paver seams
    for sy in range(0, h, 64):
        r[sy:sy + 2, :] -= 22
        g[sy:sy + 2, :] -= 22
        b[sy:sy + 2, :] -= 20
        ht[sy:sy + 2, :] = 0.28
    for sx in range(0, w, 64):
        r[:, sx:sx + 2] -= 18
        g[:, sx:sx + 2] -= 18
        b[:, sx:sx + 2] -= 16
        ht[:, sx:sx + 2] = 0.30
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_plaque_banner(
    w: int,
    h: int,
    text_chars: str,
    bg_rgb: np.ndarray,
    bg_ht: np.ndarray,
    font_size: int = 112,
    letter_spacing: int = 62,
    gold_rgb: tuple[int, int, int] = (208, 166, 62),
    outline_rgb: tuple[int, int, int] = (54, 38, 14),
    add_red_seal: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Render crisp high-contrast daylight embossed metallic bronze-gold Chinese calligraphy
    using C:\\Windows\\Fonts\\simkai.ttf with ZERO emissive (pure PBR diffuse + metallic + relief).
    Returns (rgb, height, metal_mask, gloss_mask).
    """
    font = load_kai_font(font_size)
    base_im = Image.fromarray(bg_rgb.copy(), mode="RGB")

    # Measure individual character widths for stately architectural letter spacing
    char_boxes = [font.getbbox(ch) for ch in text_chars]
    char_ws = [bb[2] - bb[0] for bb in char_boxes]
    char_hs = [bb[3] - bb[1] for bb in char_boxes]
    total_w = sum(char_ws) + letter_spacing * (len(text_chars) - 1)
    if add_red_seal:
        total_w += 54

    x_cur = (w - total_w) // 2
    y_center = h // 2

    # Crisp alpha mask for embossed gold characters & drop shadow
    text_mask = Image.new("L", (w, h), 0)
    t_dr = ImageDraw.Draw(text_mask)
    shadow_mask = Image.new("L", (w, h), 0)
    s_dr = ImageDraw.Draw(shadow_mask)

    for ch, cw, ch_h, bb in zip(text_chars, char_ws, char_hs, char_boxes):
        y_pos = y_center - ch_h // 2 - bb[1]
        x_pos = x_cur - bb[0]
        # Bold cast drop shadow slightly offset down-right for crisp daylight contrast
        for dx, dy in ((4, 5), (3, 4), (2, 3), (-1, -1), (1, 1)):
            s_dr.text((x_pos + dx, y_pos + dy), ch, font=font, fill=255)
        # Main bold stroke (tiny 1px stroke thickening for clean readability at game distance)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            t_dr.text((x_pos + dx, y_pos + dy), ch, font=font, fill=255)
        x_cur += cw + letter_spacing

    shadow_blur = shadow_mask.filter(ImageFilter.GaussianBlur(1.4))
    t_arr = np.array(text_mask, dtype=np.float32) / 255.0
    s_arr = np.array(shadow_blur, dtype=np.float32) / 255.0

    # Composite shadow, then bronze-gold letter bevel gradient
    out = np.array(base_im, dtype=np.float32)
    out = out * (1.0 - s_arr[:, :, None] * 0.72) + np.array(outline_rgb, dtype=np.float32)[None, None, :] * (s_arr[:, :, None] * 0.72)

    # Subtle vertical gold metallic sheen across characters
    yy_grad = np.linspace(1.12, 0.84, h, dtype=np.float32)[:, None, None]
    gold_layer = np.clip(np.array(gold_rgb, dtype=np.float32)[None, None, :] * yy_grad, 0, 255)
    out = out * (1.0 - t_arr[:, :, None]) + gold_layer * t_arr[:, :, None]

    # Optional traditional red seal stamp to the right (matching 01_卢嘉锡楼_主入口与题字.webp!)
    if add_red_seal:
        sx0 = min(w - 42, x_cur - letter_spacing + 26)
        sy0 = y_center + 4
        seal_im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")
        sdr = ImageDraw.Draw(seal_im)
        sdr.rectangle([sx0, sy0, sx0 + 26, sy0 + 36], fill=(168, 34, 28), outline=(120, 20, 18), width=2)
        sdr.line([sx0 + 6, sy0 + 8, sx0 + 20, sy0 + 8], fill=(238, 226, 212), width=2)
        sdr.line([sx0 + 13, sy0 + 8, sx0 + 13, sy0 + 28], fill=(238, 226, 212), width=2)
        sdr.line([sx0 + 6, sy0 + 20, sx0 + 20, sy0 + 20], fill=(238, 226, 212), width=2)
        out = np.array(seal_im, dtype=np.float32)

    # Embossed relief height + metallic gold PBR mask
    ht = np.clip(bg_ht.copy() + t_arr * 0.34 - s_arr * (1.0 - t_arr) * 0.08, 0.0, 1.0)
    metal_m = (t_arr * 205.0).astype(np.uint8)
    gloss_m = np.clip(62.0 + t_arr * 148.0, 0, 255).astype(np.uint8)
    return np.clip(out, 0, 255).astype(np.uint8), ht, metal_m, gloss_m


def build_textures():
    print(f"=== Generating 2048x2048 CS2 5-Map PBR Atlas: {ASSET_NAME} ===")
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    normal = np.full((SIZE, SIZE, 3), (128, 128, 255), dtype=np.uint8)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 55, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)  # 100% pure black (0, 0, 0)!

    def place_region(py0: int, py1: int, px0: int, px1: int, rgb: np.ndarray, hmap: np.ndarray,
                     n_strength: float = 3.4, met: int | np.ndarray = 0,
                     ct: int | np.ndarray = 0, gl: int | np.ndarray = 55,
                     sr: int | np.ndarray = 0):
        base[py0:py1, px0:px1, :3] = rgb
        normal[py0:py1, px0:px1, :] = height_to_opengl_normal_region(hmap, strength=n_strength)
        metal[py0:py1, px0:px1] = met
        coat[py0:py1, px0:px1] = ct
        gloss[py0:py1, px0:px1] = gl
        snow_rm[py0:py1, px0:px1] = sr

    # -------------------------------------------------------------------------
    # ROW 0 (py 0..512, v 0.75..1.00)
    # -------------------------------------------------------------------------
    # 1. GRANITE_ASHLAR [py 0:512, px 0:1024]
    rgb, ht = make_granite_ashlar(512, 1024, seed=101)
    place_region(0, 512, 0, 1024, rgb, ht, n_strength=4.2, met=0, ct=0, gl=48, sr=0)

    # 2. ROOF_TERRACOTTA [py 0:512, px 1024:2048]
    rgb, ht = make_terracotta_roof(512, 1024, seed=109)
    place_region(0, 512, 1024, 2048, rgb, ht, n_strength=4.5, met=0, ct=26, gl=82, sr=0)

    # -------------------------------------------------------------------------
    # ROW 1 (py 512..1024, v 0.50..0.75)
    # -------------------------------------------------------------------------
    # 3. RED_BRICK_WALL [py 512:1024, px 0:512]
    rgb, ht = make_red_brick(512, 512, seed=201)
    place_region(512, 1024, 0, 512, rgb, ht, n_strength=3.8, met=0, ct=10, gl=64, sr=0)

    # 4. CREAM_CERAMIC_TILE [py 512:1024, px 512:1024]
    rgb_ct, ht_ct = make_ceramic_strip_tile(
        512, 512, seed=211, base_rgb=(218.0, 208.0, 189.0),
        rows=32, cols=10, mortar_rgb=(172, 166, 155), stagger=False,
    )
    place_region(512, 1024, 512, 1024, rgb_ct, ht_ct, n_strength=2.8, met=0, ct=32, gl=108, sr=0)

    # 5. CREAM_STUCCO [py 512:1024, px 1024:1536]
    rgb_cs, ht_cs = make_cream_stucco(512, 512, seed=221)
    place_region(512, 1024, 1024, 1536, rgb_cs, ht_cs, n_strength=2.2, met=0, ct=0, gl=44, sr=0)

    # 6. ICE_BLUE_TILE [py 512:1024, px 1536:2048]
    rgb_ib, ht_ib = make_ceramic_strip_tile(
        512, 512, seed=231, base_rgb=(162.0, 182.0, 198.0),
        rows=32, cols=10, mortar_rgb=(134, 148, 160), stagger=False,
    )
    place_region(512, 1024, 1536, 2048, rgb_ib, ht_ib, n_strength=2.8, met=0, ct=42, gl=122, sr=0)

    # -------------------------------------------------------------------------
    # ROW 2 (py 1024..1536, v 0.25..0.50)
    # -------------------------------------------------------------------------
    # 7. RIDGE_ORNAMENT [py 1024:1536, px 0:512]
    rgb, ht = make_ridge_ornament(512, 512, seed=301)
    place_region(1024, 1536, 0, 512, rgb, ht, n_strength=4.6, met=0, ct=45, gl=115, sr=180)

    # 8. WHITE_BALUSTRADE [py 1024:1536, px 512:1024]
    rgb, ht, sn = make_white_balustrade(512, 512, seed=311)
    place_region(1024, 1536, 512, 1024, rgb, ht, n_strength=4.8, met=0, ct=0, gl=52, sr=sn)

    # 9. CRIMSON_WOOD_TRIM [py 1024:1536, px 1024:1536]
    rgb, ht = make_crimson_wood(512, 512, seed=321)
    place_region(1024, 1536, 1024, 1536, rgb, ht, n_strength=3.0, met=0, ct=24, gl=78, sr=255)

    # 10. FLAT_ROOF_CONCRETE [py 1024:1536, px 1536:2048]
    rgb, ht = make_flat_roof(512, 512, seed=331)
    place_region(1024, 1536, 1536, 2048, rgb, ht, n_strength=3.0, met=0, ct=0, gl=38, sr=0)

    # -------------------------------------------------------------------------
    # ROW 3 (py 1536..2048, v 0.00..0.25)
    # -------------------------------------------------------------------------
    # 11a. GRANITE_PLINTH [py 1536:1792, px 0:512] — Hammered cool-warm gray Fujian granite steps/plinth
    nf = make_noise(256, 512, 401, blur=0.5)
    nm = make_noise(256, 512, 402, blur=3.0)
    pr = 166.0 + (nf - 0.5) * 18 + (nm - 0.5) * 12
    pg = 163.0 + (nf - 0.5) * 17 + (nm - 0.5) * 11
    pb = 156.0 + (nf - 0.5) * 15 + (nm - 0.5) * 10
    pht = 0.56 + (nf - 0.5) * 0.14
    for sy in (0, 64, 128, 192):
        pr[sy:sy + 3, :] -= 24; pg[sy:sy + 3, :] -= 24; pb[sy:sy + 3, :] -= 22; pht[sy:sy + 3, :] = 0.24
    for sx in (0, 128, 256, 384):
        pr[:, sx:sx + 3] -= 18; pg[:, sx:sx + 3] -= 18; pb[:, sx:sx + 3] -= 16; pht[:, sx:sx + 3] = 0.28
    prgb = np.stack([np.clip(pr, 0, 255), np.clip(pg, 0, 255), np.clip(pb, 0, 255)], axis=-1).astype(np.uint8)
    place_region(1536, 1792, 0, 512, prgb, pht, n_strength=3.4, met=0, ct=0, gl=56, sr=0)

    # 11b. WHITE_TRIM [py 1792:2048, px 0:512] — Crisp bright architectural white plaster/concrete trim
    nf = make_noise(256, 512, 411, blur=1.0)
    wr = 234.0 + (nf - 0.5) * 8
    wg = 232.0 + (nf - 0.5) * 8
    wb = 226.0 + (nf - 0.5) * 8
    wht = 0.58 + (nf - 0.5) * 0.04
    wrgb = np.stack([np.clip(wr, 0, 255), np.clip(wg, 0, 255), np.clip(wb, 0, 255)], axis=-1).astype(np.uint8)
    place_region(1792, 2048, 0, 512, wrgb, wht, n_strength=1.8, met=0, ct=0, gl=58, sr=0)

    # 12a. DARK_METAL_MULLION [py 1536:1792, px 512:1024] — Dark aluminum mullions, grilles, recessed arch interior
    nf = make_noise(256, 512, 421, blur=0.8)
    mr = 44.0 + (nf - 0.5) * 8
    mg = 48.0 + (nf - 0.5) * 8
    mb = 54.0 + (nf - 0.5) * 9
    mht = 0.52 + (nf - 0.5) * 0.05
    mrgb = np.stack([np.clip(mr, 0, 255), np.clip(mg, 0, 255), np.clip(mb, 0, 255)], axis=-1).astype(np.uint8)
    place_region(1536, 1792, 512, 1024, mrgb, mht, n_strength=2.2, met=135, ct=25, gl=155, sr=255)

    # 12b. BLUE_GLASS_BACKING [py 1792:2048, px 512:1024] — Non-emissive cobalt-blue curtain glass grid (Jijin stairwell)
    nf = make_noise(256, 512, 431, blur=1.5)
    yy = np.linspace(0.0, 1.0, 256, dtype=np.float32)[:, None]
    gr = 34.0 + (1.0 - yy) * 26.0 + (nf - 0.5) * 12
    gg = 78.0 + (1.0 - yy) * 44.0 + (nf - 0.5) * 14
    gb = 128.0 + (1.0 - yy) * 56.0 + (nf - 0.5) * 16
    ght = np.full((256, 512), 0.45, dtype=np.float32)
    # Crisp white-silver aluminum curtain-wall grid lines
    for sy in range(0, 256, 64):
        gr[sy:sy + 5, :] = 202; gg[sy:sy + 5, :] = 206; gb[sy:sy + 5, :] = 210; ght[sy:sy + 5, :] = 0.78
    for sx in range(0, 512, 64):
        gr[:, sx:sx + 5] = 202; gg[:, sx:sx + 5] = 206; gb[:, sx:sx + 5] = 210; ght[:, sx:sx + 5] = 0.78
    grgb = np.stack([np.clip(gr, 0, 255), np.clip(gg, 0, 255), np.clip(gb, 0, 255)], axis=-1).astype(np.uint8)
    place_region(1792, 2048, 512, 1024, grgb, ght, n_strength=2.6, met=60, ct=160, gl=215, sr=255)

    # 13a. PLAQUE_LUJIAXI [py 1536:1704, px 1024:2048] (1024x168) — 盧嘉錫樓 on warm cream stucco + red seal
    bg_ljx_rgb, bg_ljx_ht = make_cream_stucco(168, 1024, seed=501)
    p_rgb, p_ht, p_met, p_gl = make_plaque_banner(
        1024, 168, "盧嘉錫樓", bg_ljx_rgb, bg_ljx_ht,
        font_size=114, letter_spacing=86,
        gold_rgb=(206, 162, 54), outline_rgb=(62, 42, 16), add_red_seal=True,
    )
    place_region(1536, 1704, 1024, 2048, p_rgb, p_ht, n_strength=4.2, met=p_met, ct=25, gl=p_gl, sr=255)

    # 13b. PLAQUE_YIXUAN [py 1704:1876, px 1024:2048] (1024x172) — 亦玄館 on pale cream ceramic strip tile
    bg_yx_rgb, bg_yx_ht = make_ceramic_strip_tile(
        172, 1024, seed=511, base_rgb=(218.0, 208.0, 189.0),
        rows=11, cols=20, mortar_rgb=(172, 166, 155), stagger=False,
    )
    p_rgb, p_ht, p_met, p_gl = make_plaque_banner(
        1024, 172, "亦玄館", bg_yx_rgb, bg_yx_ht,
        font_size=116, letter_spacing=110,
        gold_rgb=(210, 168, 56), outline_rgb=(58, 38, 12), add_red_seal=False,
    )
    place_region(1704, 1876, 1024, 2048, p_rgb, p_ht, n_strength=4.2, met=p_met, ct=32, gl=p_gl, sr=255)

    # 13c. PLAQUE_JIJIN [py 1876:2048, px 1024:2048] (1024x172) — 基金樓 on ice-blue ceramic strip tile
    bg_jj_rgb, bg_jj_ht = make_ceramic_strip_tile(
        172, 1024, seed=521, base_rgb=(162.0, 182.0, 198.0),
        rows=11, cols=20, mortar_rgb=(134, 148, 160), stagger=False,
    )
    p_rgb, p_ht, p_met, p_gl = make_plaque_banner(
        1024, 172, "基金樓", bg_jj_rgb, bg_jj_ht,
        font_size=116, letter_spacing=118,
        gold_rgb=(202, 158, 50), outline_rgb=(36, 30, 16), add_red_seal=False,
    )
    place_region(1876, 2048, 1024, 2048, p_rgb, p_ht, n_strength=4.2, met=p_met, ct=42, gl=p_gl, sr=255)

    # -------------------------------------------------------------------------
    # Pack & Hard-Assert CS2 v1.7.0f1 Invariants
    # -------------------------------------------------------------------------
    mask = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask[:, :, 0] = metal
    mask[:, :, 1] = coat
    mask[:, :, 2] = 0  # Strictly black
    mask[:, :, 3] = gloss

    ctrl = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl[:, :, 3] = snow_rm

    assert int(emis.max()) == 0, f"CS2 v1.7.0f1 VIOLATION: Emissive must be pure black (0,0,0), got max={int(emis.max())}"
    assert int(mask[:, :, 2].max()) == 0, "MaskMap Blue channel must be strictly 0!"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BAK_DIR.mkdir(parents=True, exist_ok=True)

    suites = [
        (f"{ASSET_NAME}_BaseColor.png", Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png", Image.fromarray(normal, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png", Image.fromarray(mask, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png", Image.fromarray(emis, mode="RGB")),
    ]
    for fname, img in suites:
        p_out = OUT_DIR / fname
        p_bak = BAK_DIR / fname
        img.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [WROTE] {p_out} ({img.size[0]}x{img.size[1]} {img.mode})")

    print(f"[DONE] Verified emis.max() == {int(emis.max())}, mask.B.max() == {int(mask[:, :, 2].max())}")


if __name__ == "__main__":
    build_textures()
