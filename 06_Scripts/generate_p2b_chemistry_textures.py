"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlases for Lane 2B-3 Chemistry Twin Landmarks
====================================================================================
Builds strict Cities: Skylines II 5-map PBR texture suites for BOTH hero assets:
  1. XMUChemistryBuilding (化学楼 / 化学化工学院主楼)
     - Crisp warm-white architectural concrete frame, lush green rooftop gardens
       with concrete paver walkways, warm Fujian terracotta red-brick spandrels,
       cobalt-blue 4F link curtain band, western red-tile stair crown, dark aluminum
       mullions, and marble-veined calligraphy plaque "廈門大學化學化工學院" + Key Lab plaques.
  2. XMUChemistryLectureHall (化学报告厅)
     - Architectural white folded-plate concrete canopies, warm terracotta radial
       folded-plate roof tiles, red-brick podium & railing accents, pale granite
       ceremonial steps, emerald-teal tinted triangular glass curtain-wall texture,
       cream annex stucco, dark bronze mullions, and crisp "化學報告廳" fascia plaque.

Outputs (saved to BOTH 04_ProjectFiles/<AssetName>/ and 03_Texture_Sources/P2B_Chemistry/<AssetName>/):
  <AssetName>_BaseColor.png   (2048x2048 RGBA, A=255 opaque)
  <AssetName>_Normal.png      (2048x2048 RGB, OpenGL +Y)
  <AssetName>_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  <AssetName>_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove 255=NoSnow)
  <AssetName>_Emissive.png    (2048x2048 RGB, tasteful evening illumination)

Usage:
  py 06_Scripts\\generate_p2b_chemistry_textures.py
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SIZE = 2048
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"
SRC_ROOT = PROJECT_ROOT / "03_Texture_Sources" / "P2B_Chemistry"

KAI_FONTS = [
    r"C:\Windows\Fonts\STKAITI.TTF",
    r"C:\Windows\Fonts\simkai.ttf",
    r"C:\Windows\Fonts\STSONG.TTF",
    r"C:\Windows\Fonts\msyh.ttc",
]
SANS_FONTS = [
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
]
SERIF_EN_FONTS = [
    r"C:\Windows\Fonts\timesbd.ttf",
    r"C:\Windows\Fonts\times.ttf",
    r"C:\Windows\Fonts\georgia.ttf",
    r"C:\Windows\Fonts\arial.ttf",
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


def make_brick_region(h: int, w: int, seed: int, base_rgb: tuple[float, float, float],
                      rows: int = 24, cols: int = 16, mortar_rgb=(172, 166, 158)):
    """Procedural Fujian warm red-brick / terracotta cladding with staggered bond & mortar."""
    nf = make_noise(h, w, seed, blur=0.8)
    nm = make_noise(h, w, seed + 1, blur=3.5)
    r = np.full((h, w), base_rgb[0], dtype=np.float32) + (nf - 0.5) * 16 + (nm - 0.5) * 14
    g = np.full((h, w), base_rgb[1], dtype=np.float32) + (nf - 0.5) * 12 + (nm - 0.5) * 10
    b = np.full((h, w), base_rgb[2], dtype=np.float32) + (nf - 0.5) * 10 + (nm - 0.5) * 8
    ht = 0.68 + (nf - 0.5) * 0.09

    row_h = h // rows
    col_w = w // cols
    rng = np.random.default_rng(seed + 99)
    for row in range(rows):
        y0 = row * row_h
        y1 = min(h, y0 + row_h)
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, cols + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-11.0, 10.0)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt * 0.65
            b[y0:y1, x0:x1] += dt * 0.55
            if x0 > 0:
                mx1 = min(w, x0 + 3)
                r[y0:y1, x0:mx1] = mortar_rgb[0] + (nf[y0:y1, x0:mx1] - 0.5) * 12
                g[y0:y1, x0:mx1] = mortar_rgb[1] + (nf[y0:y1, x0:mx1] - 0.5) * 12
                b[y0:y1, x0:mx1] = mortar_rgb[2] + (nf[y0:y1, x0:mx1] - 0.5) * 12
                ht[y0:y1, x0:mx1] = 0.24
        my1 = min(h, y0 + 3)
        r[y0:my1, :] = mortar_rgb[0] + (nf[y0:my1, :] - 0.5) * 12
        g[y0:my1, :] = mortar_rgb[1] + (nf[y0:my1, :] - 0.5) * 12
        b[y0:my1, :] = mortar_rgb[2] + (nf[y0:my1, :] - 0.5) * 12
        ht[y0:my1, :] = 0.22

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_terracotta_tiles(h: int, w: int, seed: int, num_ribs: int = 32, num_courses: int = 20,
                          base_rgb=(188, 92, 52)):
    """Warm Minnan / modern terracotta ribbed roof tiles."""
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    nt = make_noise(h, w, seed, blur=1.1)
    nm = make_noise(h, w, seed + 5, blur=5.0)
    phase = (xx * num_ribs) % 1.0
    is_rib = phase < 0.52
    rib_arc = np.where(is_rib, np.sin(np.clip(phase / 0.52, 0, 1) * np.pi), 0.0)
    pan_arc = np.where(~is_rib, -0.28 * np.sin(np.clip((phase - 0.52) / 0.48, 0, 1) * np.pi), 0.0)
    course = (yy * num_courses) % 1.0
    shadow = (course > 0.90).astype(np.float32) * 28.0

    r = base_rgb[0] + rib_arc * 22 + pan_arc * 16 + (nt - 0.5) * 16 + (nm - 0.5) * 12 - shadow
    g = base_rgb[1] + rib_arc * 14 + pan_arc * 10 + (nt - 0.5) * 12 + (nm - 0.5) * 8 - shadow * 0.7
    b = base_rgb[2] + rib_arc * 8 + pan_arc * 6 + (nt - 0.5) * 10 + (nm - 0.5) * 6 - shadow * 0.5
    ht = 0.40 + rib_arc * 0.44 + pan_arc * 0.16 + (1.0 - course) * 0.18 + (nt - 0.5) * 0.04
    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def save_5map_suite(asset_name: str, base: np.ndarray, height: np.ndarray,
                    metal: np.ndarray, coat: np.ndarray, gloss: np.ndarray,
                    snow_rm: np.ndarray, emis: np.ndarray, normal_strength: float = 3.2):
    out_dir = PROJ_ROOT / asset_name
    bak_dir = SRC_ROOT / asset_name
    out_dir.mkdir(parents=True, exist_ok=True)
    bak_dir.mkdir(parents=True, exist_ok=True)

    normal = height_to_opengl_normal(height, strength=normal_strength)
    mask = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask[:, :, 0] = metal
    mask[:, :, 1] = coat
    mask[:, :, 2] = 0  # Strictly black per CS2 spec
    mask[:, :, 3] = gloss

    ctrl = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl[:, :, 3] = snow_rm

    files = [
        (f"{asset_name}_BaseColor.png", Image.fromarray(base, mode="RGBA")),
        (f"{asset_name}_Normal.png", Image.fromarray(normal, mode="RGB")),
        (f"{asset_name}_MaskMap.png", Image.fromarray(mask, mode="RGBA")),
        (f"{asset_name}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
        (f"{asset_name}_Emissive.png", Image.fromarray(emis, mode="RGB")),
    ]
    for fname, img in files:
        p_out = out_dir / fname
        p_bak = bak_dir / fname
        img.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [WROTE] {p_out} ({img.size[0]}x{img.size[1]} {img.mode})")


# =============================================================================
# ASSET 1: XMUChemistryBuilding (2048x2048 5-Map PBR Trim Atlas)
# =============================================================================
def build_chemistry_building_textures():
    print("\n=== Generating 2048x2048 CS2 PBR Textures: XMUChemistryBuilding ===")
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.50, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 54, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # -------------------------------------------------------------------------
    # ROW 0 (v: 0.75..1.00 -> py: 0..512)
    # -------------------------------------------------------------------------
    # 1. WHITE_CONCRETE [py 0:512, px 0:1024] — Crisp warm-white architectural concrete
    nf = make_noise(512, 1024, 101, blur=0.8)
    nm = make_noise(512, 1024, 102, blur=4.5)
    r = 215 + (nf - 0.5) * 10 + (nm - 0.5) * 9
    g = 212 + (nf - 0.5) * 10 + (nm - 0.5) * 8
    b = 204 + (nf - 0.5) * 9 + (nm - 0.5) * 8
    ht = 0.56 + (nf - 0.5) * 0.04
    # Subtle architectural panel reveal seams
    for sy in range(0, 512, 128):
        r[sy:sy + 3, :] -= 18
        g[sy:sy + 3, :] -= 18
        b[sy:sy + 3, :] -= 16
        ht[sy:sy + 3, :] = 0.34
    for sx in range(0, 1024, 256):
        r[:, sx:sx + 3] -= 14
        g[:, sx:sx + 3] -= 14
        b[:, sx:sx + 3] -= 13
        ht[:, sx:sx + 3] = 0.38
    base[0:512, 0:1024, :3] = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    height[0:512, 0:1024] = ht
    gloss[0:512, 0:1024] = 56

    # 2. GREEN_ROOF_GARDEN [py 0:512, px 1024:2048] — Lush subtropical planted rooftop beds!
    ng1 = make_noise(512, 1024, 111, blur=0.8)   # Fine leaf grain
    ng2 = make_noise(512, 1024, 112, blur=3.0)   # Shrub clumps
    ng3 = make_noise(512, 1024, 113, blur=14.0)  # Multi-species patches (sedum + grass + warm moss)
    ng4 = make_noise(512, 1024, 114, blur=26.0)  # Broad botanical variation
    gr = 74 + ng2 * 44 + ng3 * 36 + ng4 * 16 + (ng1 - 0.5) * 32
    gg = 104 + ng2 * 48 + ng3 * 34 + ng4 * 12 + (ng1 - 0.5) * 34
    gb = 38 + ng2 * 18 + ng3 * 14 + (ng1 - 0.5) * 18
    ht_g = 0.38 + ng1 * 0.28 + ng2 * 0.24 + ng3 * 0.10

    # Concrete planter grid curbs & maintenance stone stepping strips (matching aerial 02 & 03!)
    for py_strip in (0, 252, 504):
        y1 = min(512, py_strip + 10)
        gr[py_strip:y1, :] = 172 + (ng1[py_strip:y1, :] - 0.5) * 14
        gg[py_strip:y1, :] = 170 + (ng1[py_strip:y1, :] - 0.5) * 14
        gb[py_strip:y1, :] = 162 + (ng1[py_strip:y1, :] - 0.5) * 12
        ht_g[py_strip:y1, :] = 0.72
    for px_strip in (0, 254, 510, 766, 1014):
        x1 = min(1024, px_strip + 10)
        gr[:, px_strip:x1] = 172 + (ng1[:, px_strip:x1] - 0.5) * 14
        gg[:, px_strip:x1] = 170 + (ng1[:, px_strip:x1] - 0.5) * 14
        gb[:, px_strip:x1] = 162 + (ng1[:, px_strip:x1] - 0.5) * 12
        ht_g[:, px_strip:x1] = 0.72

    base[0:512, 1024:2048, :3] = np.stack([np.clip(gr, 0, 255), np.clip(gg, 0, 255), np.clip(gb, 0, 255)], axis=-1).astype(np.uint8)
    height[0:512, 1024:2048] = ht_g
    gloss[0:512, 1024:2048] = 34

    # -------------------------------------------------------------------------
    # ROW 1 (v: 0.50..0.75 -> py: 512..1024)
    # -------------------------------------------------------------------------
    # 3. TERRACOTTA_BRICK [py 512:1024, px 0:1024] — Warm red-brick spandrels & portico piers
    brick_rgb, brick_ht = make_brick_region(512, 1024, seed=121, base_rgb=(168, 86, 68), rows=22, cols=18)
    base[512:1024, 0:1024, :3] = brick_rgb
    height[512:1024, 0:1024] = brick_ht
    gloss[512:1024, 0:1024] = 58
    snow_rm[512:1024, 0:1024] = 255  # Vertical brick spandrels stay snow-free

    # 4. ROOF_WALKWAY_PAVER [py 512:1024, px 1024:1536] — Concrete maintenance roof walkways
    nw = make_noise(512, 512, 131, blur=1.1)
    nmw = make_noise(512, 512, 132, blur=5.0)
    wr = 176 + (nw - 0.5) * 16 + (nmw - 0.5) * 14
    wg = 174 + (nw - 0.5) * 16 + (nmw - 0.5) * 14
    wb = 166 + (nw - 0.5) * 14 + (nmw - 0.5) * 12
    ht_w = 0.56 + (nw - 0.5) * 0.06
    for s in range(0, 512, 64):
        wr[s:s + 3, :] -= 24; wg[s:s + 3, :] -= 24; wb[s:s + 3, :] -= 22; ht_w[s:s + 3, :] = 0.30
        wr[:, s:s + 3] -= 24; wg[:, s:s + 3] -= 24; wb[:, s:s + 3] -= 22; ht_w[:, s:s + 3] = 0.30
    base[512:1024, 1024:1536, :3] = np.stack([np.clip(wr, 0, 255), np.clip(wg, 0, 255), np.clip(wb, 0, 255)], axis=-1).astype(np.uint8)
    height[512:1024, 1024:1536] = ht_w
    gloss[512:1024, 1024:1536] = 44

    # 5. TERRACOTTA_TILE_ROOF [py 512:1024, px 1536:2048] — Historic western stair-crown tile roof
    tt_rgb, tt_ht = make_terracotta_tiles(512, 512, seed=141, num_ribs=22, num_courses=16, base_rgb=(188, 92, 52))
    base[512:1024, 1536:2048, :3] = tt_rgb
    height[512:1024, 1536:2048] = tt_ht
    gloss[512:1024, 1536:2048] = 96
    coat[512:1024, 1536:2048] = 42

    # -------------------------------------------------------------------------
    # ROW 2 (v: 0.25..0.50 -> py: 1024..1536)
    # -------------------------------------------------------------------------
    # 6. GRANITE_PLINTH [py 1024:1536, px 0:512] — Pale grey Fujian granite plinth & entrance steps
    ngp = make_noise(512, 512, 151, blur=0.9)
    gr2 = 168 + (ngp - 0.5) * 18
    gg2 = 166 + (ngp - 0.5) * 17
    gb2 = 160 + (ngp - 0.5) * 16
    ht_p = 0.58 + (ngp - 0.5) * 0.06
    for sy in range(0, 512, 64):
        gr2[sy:sy + 3, :] -= 28; gg2[sy:sy + 3, :] -= 28; gb2[sy:sy + 3, :] -= 26; ht_p[sy:sy + 3, :] = 0.26
    for sx in range(0, 512, 128):
        gr2[:, sx:sx + 3] -= 20; gg2[:, sx:sx + 3] -= 20; gb2[:, sx:sx + 3] -= 18; ht_p[:, sx:sx + 3] = 0.32
    base[1024:1536, 0:512, :3] = np.stack([np.clip(gr2, 0, 255), np.clip(gg2, 0, 255), np.clip(gb2, 0, 255)], axis=-1).astype(np.uint8)
    height[1024:1536, 0:512] = ht_p
    gloss[1024:1536, 0:512] = 64

    # 7. LAB_WINDOW_BACKUP [py 1024:1536, px 512:1024] — Dark non-emissive reflective glass for LOD1/2 & _Win backing
    w_img = Image.new("RGB", (512, 512), (32, 48, 60))
    wd = ImageDraw.Draw(w_img)
    rng_w = np.random.default_rng(161)
    # 3 columns x 2 transoms per lab window module
    cols_x = [14, 174, 336, 498]
    rows_y = [16, 152, 496]
    for ci in range(3):
        for ri in range(2):
            x0, x1 = cols_x[ci] + 6, cols_x[ci + 1] - 6
            y0, y1 = rows_y[ri] + 6, rows_y[ri + 1] - 6
            tint = int(rng_w.integers(-6, 7))
            wd.rectangle([x0, y0, x1, y1], fill=(28 + tint, 44 + tint, 58 + tint))
            # Subtle interior horizontal blind texture (dark architectural glass, zero emissive)
            for by in range(y0 + 18, y1 - 8, 22):
                wd.line([(x0 + 4, by), (x1 - 4, by)], fill=(38 + tint, 54 + tint, 68 + tint), width=2)
    # Crisp dark charcoal aluminum frames
    for cx in cols_x:
        wd.rectangle([cx - 6, 0, cx + 6, 512], fill=(42, 46, 50))
    for ry in rows_y:
        wd.rectangle([0, ry - 6, 512, ry + 6], fill=(42, 46, 50))
    base[1024:1536, 512:1024, :3] = np.array(w_img, dtype=np.uint8)
    # CS2 v1.7.0f1 rule: ZERO emissive (night lighting handled natively by _Win.fbx!)
    height[1024:1536, 512:1024] = 0.42
    gloss[1024:1536, 512:1024] = 195
    coat[1024:1536, 512:1024] = 140
    snow_rm[1024:1536, 512:1024] = 255

    # 8. COBALT_CURTAIN_BAND [py 1024:1536, px 1024:1536] — Central Link 4F cobalt-blue glass band (photo 02!)
    cb_img = Image.new("RGB", (512, 512), (34, 64, 112))
    cbd = ImageDraw.Draw(cb_img)
    for ci in range(4):
        x0 = ci * 128 + 8
        x1 = (ci + 1) * 128 - 8
        cbd.rectangle([x0, 12, x1, 498], fill=(32 + ci * 2, 66 + ci * 2, 116))
        cbd.rectangle([x0 + 6, 22, x1 - 6, 180], fill=(44, 80, 132))
    for sx in range(0, 513, 128):
        cbd.rectangle([max(0, sx - 6), 0, min(512, sx + 6), 512], fill=(198, 202, 206))
    cbd.rectangle([0, 0, 512, 14], fill=(198, 202, 206))
    cbd.rectangle([0, 498, 512, 512], fill=(198, 202, 206))
    cbd.rectangle([0, 186, 512, 198], fill=(182, 188, 196))
    base[1024:1536, 1024:1536, :3] = np.array(cb_img, dtype=np.uint8)
    height[1024:1536, 1024:1536] = 0.45
    gloss[1024:1536, 1024:1536] = 210
    coat[1024:1536, 1024:1536] = 160
    snow_rm[1024:1536, 1024:1536] = 255

    # 9. ROOF_HVAC_LOUVER [py 1024:1536, px 1536:2048] — Clerestory vents & lab exhaust louvers
    hv_img = Image.new("RGB", (512, 512), (186, 190, 194))
    hvd = ImageDraw.Draw(hv_img)
    ht_hv = np.full((512, 512), 0.62, dtype=np.float32)
    for ly in range(28, 484, 18):
        hvd.rectangle([24, ly, 488, ly + 8], fill=(118, 124, 130))
        hvd.rectangle([24, ly + 8, 488, ly + 13], fill=(206, 210, 214))
        ht_hv[ly:ly + 8, 24:488] = 0.30
    hvd.rectangle([0, 0, 511, 511], outline=(146, 150, 154), width=14)
    base[1024:1536, 1536:2048, :3] = np.array(hv_img, dtype=np.uint8)
    height[1024:1536, 1536:2048] = ht_hv
    metal[1024:1536, 1536:2048] = 110
    gloss[1024:1536, 1536:2048] = 128

    # -------------------------------------------------------------------------
    # ROW 3 (v: 0.00..0.25 -> py: 1536..2048)
    # -------------------------------------------------------------------------
    # 10. PLAQUE_COLLEGE [py 1536:2048, px 0:1024] — "廈門大學化學化工學院" (photo 05!)
    # High-contrast burnished gold calligraphy on pale veined marble (calibrated for bright CS2 sun, ZERO emissive!)
    nm1 = make_noise(512, 1024, 181, blur=14.0)
    nm2 = make_noise(512, 1024, 182, blur=3.5)
    vein = np.exp(-((nm1 - 0.52) * 14.0) ** 2) * 0.45
    mr = np.clip(220 - vein * 42 + (nm2 - 0.5) * 10, 0, 255).astype(np.uint8)
    mg = np.clip(218 - vein * 38 + (nm2 - 0.5) * 10, 0, 255).astype(np.uint8)
    mb = np.clip(213 - vein * 30 + (nm2 - 0.5) * 10, 0, 255).astype(np.uint8)
    plq = Image.fromarray(np.stack([mr, mg, mb], axis=-1), mode="RGB")
    pd = ImageDraw.Draw(plq)
    # Crisp stainless/stone frame border
    pd.rectangle([10, 10, 1013, 501], outline=(140, 138, 132), width=8)
    pd.rectangle([22, 22, 1001, 489], outline=(176, 168, 152), width=3)

    en_txt = "COLLEGE OF CHEMISTRY AND CHEMICAL ENGINEERING, XIAMEN UNIVERSITY"
    en_size = 24
    f_en = load_font(SERIF_EN_FONTS, en_size)
    while pd.textbbox((0, 0), en_txt, font=f_en)[2] > 940 and en_size > 14:
        en_size -= 1
        f_en = load_font(SERIF_EN_FONTS, en_size)
    zh_txt = "廈門大學化學化工學院"
    # Auto-fit Chinese font cleanly inside 920px while keeping tall stately stroke height
    zh_sz = 108
    f_zh = load_font(KAI_FONTS, zh_sz)
    while pd.textbbox((0, 0), zh_txt, font=f_zh)[2] > 920 and zh_sz > 60:
        zh_sz -= 2
        f_zh = load_font(KAI_FONTS, zh_sz)
    bb_zh = pd.textbbox((0, 0), zh_txt, font=f_zh)
    zx = (1024 - (bb_zh[2] - bb_zh[0])) // 2
    zy = 115
    # Deep burnished gold with crisp bronze shadow for unmistakable sunlight readability!
    pd.text((zx + 3, zy + 3), zh_txt, fill=(96, 68, 22), font=f_zh)
    pd.text((zx, zy), zh_txt, fill=(168, 122, 34), font=f_zh)

    bb_en = pd.textbbox((0, 0), en_txt, font=f_en)
    ex = (1024 - (bb_en[2] - bb_en[0])) // 2
    ey = 308
    pd.text((ex + 1, ey + 1), en_txt, fill=(92, 70, 26), font=f_en)
    pd.text((ex, ey), en_txt, fill=(138, 102, 32), font=f_en)

    base[1536:2048, 0:1024, :3] = np.array(plq, dtype=np.uint8)
    height[1536:2048, 0:1024] = 0.62
    gloss[1536:2048, 0:1024] = 140
    coat[1536:2048, 0:1024] = 75
    snow_rm[1536:2048, 0:1024] = 255
    # CS2 v1.7.0f1 rule: ZERO emissive on plaques so bright HDR (Intensity=5) never washes out lettering!

    # 11. PLAQUE_KEYLABS [py 1536:2048, px 1024:1536] — Twin vertical Key Lab granite plaques (photo 05!)
    kl = Image.new("RGB", (512, 512), (174, 178, 182))
    kld = ImageDraw.Draw(kl)
    kld.rectangle([10, 10, 246, 502], fill=(166, 172, 176), outline=(88, 92, 96), width=5)
    kld.rectangle([266, 10, 502, 502], fill=(166, 172, 176), outline=(88, 92, 96), width=5)
    f_v = load_font(KAI_FONTS, 30)
    left_chars = "固體表面物理化學國家重點實驗室"
    right_chars = "能源材料化學協同創新中心"
    for idx, ch in enumerate(left_chars):
        kld.text((112, 22 + idx * 31), ch, fill=(32, 36, 40), font=f_v)
    for idx, ch in enumerate(right_chars):
        kld.text((368, 42 + idx * 36), ch, fill=(32, 36, 40), font=f_v)
    base[1536:2048, 1024:1536, :3] = np.array(kl, dtype=np.uint8)
    height[1536:2048, 1024:1536] = 0.60
    metal[1536:2048, 1024:1536] = 55
    gloss[1536:2048, 1024:1536] = 140
    snow_rm[1536:2048, 1024:1536] = 255

    # 12. DARK_ALUMINUM [py 1536:2048, px 1536:1792]
    nda = make_noise(512, 256, 191, blur=1.0)
    base[1536:2048, 1536:1792, 0] = np.clip(54 + (nda - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1536:2048, 1536:1792, 1] = np.clip(58 + (nda - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1536:2048, 1536:1792, 2] = np.clip(62 + (nda - 0.5) * 10, 0, 255).astype(np.uint8)
    metal[1536:2048, 1536:1792] = 155
    gloss[1536:2048, 1536:1792] = 135
    snow_rm[1536:2048, 1536:1792] = 255

    # 13. TIMBER_DECK [py 1536:2048, px 1792:2048] — Courtyard pavilion 2F wood-composite roof deck
    ntd = make_noise(512, 256, 195, blur=0.9)
    tr = 126 + (ntd - 0.5) * 16
    tg = 102 + (ntd - 0.5) * 14
    tb = 80 + (ntd - 0.5) * 12
    ht_t = 0.56 + (ntd - 0.5) * 0.06
    for px_p in range(0, 256, 24):
        tr[:, px_p:px_p + 2] -= 28; tg[:, px_p:px_p + 2] -= 24; tb[:, px_p:px_p + 2] -= 18
        ht_t[:, px_p:px_p + 2] = 0.25
    base[1536:2048, 1792:2048, :3] = np.stack([np.clip(tr, 0, 255), np.clip(tg, 0, 255), np.clip(tb, 0, 255)], axis=-1).astype(np.uint8)
    height[1536:2048, 1792:2048] = ht_t
    gloss[1536:2048, 1792:2048] = 62

    assert emis.max() == 0, "XMUChemistryBuilding _Emissive must be 100% pure black!"
    save_5map_suite("XMUChemistryBuilding", base, height, metal, coat, gloss, snow_rm, emis, normal_strength=3.2)


# =============================================================================
# ASSET 2: XMUChemistryLectureHall (2048x2048 5-Map PBR Trim Atlas)
# =============================================================================
def build_lecture_hall_textures():
    print("\n=== Generating 2048x2048 CS2 PBR Textures: XMUChemistryLectureHall ===")
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.50, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 56, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # -------------------------------------------------------------------------
    # ROW 0 (v: 0.75..1.00 -> py: 0..512)
    # -------------------------------------------------------------------------
    # 1. WHITE_FOLDED_CONCRETE [py 0:512, px 0:1024] — Crisp white architectural folded-plate concrete
    nf = make_noise(512, 1024, 201, blur=0.8)
    nm = make_noise(512, 1024, 202, blur=4.0)
    r = 220 + (nf - 0.5) * 9 + (nm - 0.5) * 8
    g = 218 + (nf - 0.5) * 9 + (nm - 0.5) * 8
    b = 212 + (nf - 0.5) * 8 + (nm - 0.5) * 7
    ht = 0.56 + (nf - 0.5) * 0.03
    for sx in range(0, 1024, 256):
        r[:, sx:sx + 2] -= 12; g[:, sx:sx + 2] -= 12; b[:, sx:sx + 2] -= 11; ht[:, sx:sx + 2] = 0.42
    base[0:512, 0:1024, :3] = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    height[0:512, 0:1024] = ht
    gloss[0:512, 0:1024] = 62

    # 2. TERRACOTTA_FOLDED_ROOF [py 0:512, px 1024:2048] — Signature radial folded-plate warm terracotta tiles!
    tr_rgb, tr_ht = make_terracotta_tiles(512, 1024, seed=211, num_ribs=42, num_courses=18, base_rgb=(190, 92, 52))
    base[0:512, 1024:2048, :3] = tr_rgb
    height[0:512, 1024:2048] = tr_ht
    gloss[0:512, 1024:2048] = 104
    coat[0:512, 1024:2048] = 52

    # -------------------------------------------------------------------------
    # ROW 1 (v: 0.50..0.75 -> py: 512..1024)
    # -------------------------------------------------------------------------
    # 3. RED_BRICK_PODIUM [py 512:1024, px 0:1024] — Warm red-brick podium base & terrace spandrel accents
    br_rgb, br_ht = make_brick_region(512, 1024, seed=221, base_rgb=(166, 80, 58), rows=22, cols=18)
    base[512:1024, 0:1024, :3] = br_rgb
    height[512:1024, 0:1024] = br_ht
    gloss[512:1024, 0:1024] = 56
    snow_rm[512:1024, 0:1024] = 255

    # 4. GRANITE_STEPS [py 512:1024, px 1024:2048] — Pale warm Fujian granite ceremonial staircase & terrace slabs
    ngs = make_noise(512, 1024, 231, blur=0.9)
    nmg = make_noise(512, 1024, 232, blur=4.0)
    sr = 186 + (ngs - 0.5) * 16 + (nmg - 0.5) * 12
    sg = 184 + (ngs - 0.5) * 16 + (nmg - 0.5) * 12
    sb = 177 + (ngs - 0.5) * 14 + (nmg - 0.5) * 10
    ht_s = 0.58 + (ngs - 0.5) * 0.06
    # Crisp horizontal step / terrace paving joints
    for sy in range(0, 512, 32):
        sr[sy:sy + 3, :] -= 30; sg[sy:sy + 3, :] -= 30; sb[sy:sy + 3, :] -= 28
        ht_s[sy:sy + 3, :] = 0.24
    for sx in range(0, 1024, 128):
        sr[:, sx:sx + 2] -= 18; sg[:, sx:sx + 2] -= 18; sb[:, sx:sx + 2] -= 16
        ht_s[:, sx:sx + 2] = 0.34
    base[512:1024, 1024:2048, :3] = np.stack([np.clip(sr, 0, 255), np.clip(sg, 0, 255), np.clip(sb, 0, 255)], axis=-1).astype(np.uint8)
    height[512:1024, 1024:2048] = ht_s
    gloss[512:1024, 1024:2048] = 62

    # -------------------------------------------------------------------------
    # ROW 2 (v: 0.25..0.50 -> py: 1024..1536)
    # -------------------------------------------------------------------------
    # 5. TEAL_GLASS_CURTAIN [py 1024:1536, px 0:1024] — Deep emerald-teal auditorium glass (ZERO emissive!)
    yy = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, 1024, dtype=np.float32)[None, :]
    ngl = make_noise(512, 1024, 241, blur=6.0)
    # Realistic deep architectural emerald-teal sky reflection (no glowing yellow/bright highlights!)
    tr_g = 26 + (1.0 - yy) * 24 + (ngl - 0.5) * 12
    tg_g = 84 + (1.0 - yy) * 34 + (ngl - 0.5) * 16
    tb_g = 74 + (1.0 - yy) * 30 + (ngl - 0.5) * 14
    glass_arr = np.stack([np.clip(tr_g, 0, 255), np.clip(tg_g, 0, 255), np.clip(tb_g, 0, 255)], axis=-1).astype(np.uint8)
    g_img = Image.fromarray(glass_arr, mode="RGB")
    gd = ImageDraw.Draw(g_img)

    # 4 vertical glass columns x 3 horizontal transom bays with crisp charcoal-bronze mullions
    for sx in range(0, 1025, 256):
        gd.rectangle([max(0, sx - 8), 0, min(1024, sx + 8), 512], fill=(36, 44, 42))
    for sy in (0, 171, 343, 504):
        gd.rectangle([0, max(0, sy - 7), 1024, min(512, sy + 7)], fill=(36, 44, 42))

    base[1024:1536, 0:1024, :3] = np.array(g_img, dtype=np.uint8)
    # CS2 v1.7.0f1 rule: ZERO emissive (night illumination handled cleanly by _Win.fbx!)
    height[1024:1536, 0:1024] = 0.44
    metal[1024:1536, 0:1024] = 24
    coat[1024:1536, 0:1024] = 185
    gloss[1024:1536, 0:1024] = 224
    snow_rm[1024:1536, 0:1024] = 255

    # 6. FLAT_ROOF_GRAVEL [py 1024:1536, px 1024:1536] — North rectangular flat-roof terrace membrane
    nfr = make_noise(512, 512, 251, blur=1.2)
    nfm = make_noise(512, 512, 252, blur=6.0)
    fr = 152 + (nfr - 0.5) * 18 + (nfm - 0.5) * 14
    fg = 155 + (nfr - 0.5) * 18 + (nfm - 0.5) * 14
    fb = 158 + (nfr - 0.5) * 16 + (nfm - 0.5) * 12
    ht_f = 0.52 + (nfr - 0.5) * 0.08
    for s in range(0, 512, 128):
        fr[s:s + 3, :] -= 18; fg[s:s + 3, :] -= 18; fb[s:s + 3, :] -= 18; ht_f[s:s + 3, :] = 0.36
        fr[:, s:s + 3] -= 18; fg[:, s:s + 3] -= 18; fb[:, s:s + 3] -= 18; ht_f[:, s:s + 3] = 0.36
    base[1024:1536, 1024:1536, :3] = np.stack([np.clip(fr, 0, 255), np.clip(fg, 0, 255), np.clip(fb, 0, 255)], axis=-1).astype(np.uint8)
    height[1024:1536, 1024:1536] = ht_f
    gloss[1024:1536, 1024:1536] = 44

    # 7. CREAM_ANNEX_WALL [py 1024:1536, px 1536:2048] — Warm pale cream stucco for South annex & rear walls
    ncw = make_noise(512, 512, 261, blur=1.0)
    ncm = make_noise(512, 512, 262, blur=4.5)
    cr = 212 + (ncw - 0.5) * 12 + (ncm - 0.5) * 10
    cg = 206 + (ncw - 0.5) * 12 + (ncm - 0.5) * 10
    cb = 192 + (ncw - 0.5) * 10 + (ncm - 0.5) * 9
    ht_c = 0.55 + (ncw - 0.5) * 0.04
    for sy in range(0, 512, 128):
        cr[sy:sy + 2, :] -= 16; cg[sy:sy + 2, :] -= 16; cb[sy:sy + 2, :] -= 14; ht_c[sy:sy + 2, :] = 0.36
    base[1024:1536, 1536:2048, :3] = np.stack([np.clip(cr, 0, 255), np.clip(cg, 0, 255), np.clip(cb, 0, 255)], axis=-1).astype(np.uint8)
    height[1024:1536, 1536:2048] = ht_c
    gloss[1024:1536, 1536:2048] = 54

    # -------------------------------------------------------------------------
    # ROW 3 (v: 0.00..0.25 -> py: 1536..2048)
    # -------------------------------------------------------------------------
    # 8. PLAQUE_LECTUREHALL [py 1536:2048, px 0:1024] — Crisp architectural "化學報告廳" lintel plaque (ZERO emissive!)
    lp = Image.new("RGB", (1024, 512), (216, 214, 208))
    lpd = ImageDraw.Draw(lp)
    # Warm terracotta top/bottom architectural accent strips framing the pale stone plaque
    lpd.rectangle([0, 0, 1024, 34], fill=(154, 62, 46))
    lpd.rectangle([0, 478, 1024, 512], fill=(154, 62, 46))
    lpd.rectangle([18, 48, 1006, 464], outline=(168, 162, 152), width=4)

    f_lzh = load_font(KAI_FONTS, 160)
    txt_zh = "化學報告廳"
    txt_en = "CHEMISTRY LECTURE HALL · XMU"
    len_size = 38
    f_len = load_font(SERIF_EN_FONTS, len_size)
    while lpd.textbbox((0, 0), txt_en, font=f_len)[2] > 900 and len_size > 18:
        len_size -= 1
        f_len = load_font(SERIF_EN_FONTS, len_size)
    bb1 = lpd.textbbox((0, 0), txt_zh, font=f_lzh)
    x1 = (1024 - (bb1[2] - bb1[0])) // 2
    # High-contrast deep crimson-terracotta lettering with crisp shadow for bright CS2 daylight!
    lpd.text((x1 + 3, 94), txt_zh, fill=(104, 30, 24), font=f_lzh)
    lpd.text((x1, 90), txt_zh, fill=(152, 46, 36), font=f_lzh)

    bb2 = lpd.textbbox((0, 0), txt_en, font=f_len)
    x2 = (1024 - (bb2[2] - bb2[0])) // 2
    lpd.text((x2, 326), txt_en, fill=(46, 50, 56), font=f_len)

    base[1536:2048, 0:1024, :3] = np.array(lp, dtype=np.uint8)
    height[1536:2048, 0:1024] = 0.60
    gloss[1536:2048, 0:1024] = 96
    snow_rm[1536:2048, 0:1024] = 255
    # CS2 v1.7.0f1 rule: ZERO emissive on plaques so HDR Intensity=5 never blows out to white!

    # 9. DARK_MULLION_METAL [py 1536:2048, px 1024:1536] — Dark bronze-charcoal curtain-wall mullions
    ndm = make_noise(512, 512, 271, blur=1.0)
    base[1536:2048, 1024:1536, 0] = np.clip(46 + (ndm - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1536:2048, 1024:1536, 1] = np.clip(50 + (ndm - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1536:2048, 1024:1536, 2] = np.clip(52 + (ndm - 0.5) * 10, 0, 255).astype(np.uint8)
    metal[1536:2048, 1024:1536] = 165
    gloss[1536:2048, 1024:1536] = 148
    snow_rm[1536:2048, 1024:1536] = 255

    # 10. WARM_LOBBY_INTERIOR [py 1536:2048, px 1536:2048] — Dark shaded foyer backing behind _Win doors (ZERO emissive!)
    nlb = make_noise(512, 512, 281, blur=2.0)
    lr = 44 + (nlb - 0.5) * 10
    lg = 46 + (nlb - 0.5) * 10
    lb = 48 + (nlb - 0.5) * 10
    base[1536:2048, 1536:2048, :3] = np.stack([np.clip(lr, 0, 255), np.clip(lg, 0, 255), np.clip(lb, 0, 255)], axis=-1).astype(np.uint8)
    gloss[1536:2048, 1536:2048] = 85
    snow_rm[1536:2048, 1536:2048] = 255

    assert emis.max() == 0, "XMUChemistryLectureHall _Emissive must be 100% pure black!"
    save_5map_suite("XMUChemistryLectureHall", base, height, metal, coat, gloss, snow_rm, emis, normal_strength=3.2)


if __name__ == "__main__":
    build_chemistry_building_textures()
    build_lecture_hall_textures()
    print("\n[DONE] Generated 2048x2048 CS2 5-map PBR sets for both Chemistry hero assets.")
