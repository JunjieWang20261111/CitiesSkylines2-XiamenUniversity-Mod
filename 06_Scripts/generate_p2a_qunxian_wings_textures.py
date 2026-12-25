"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlases for Phase 2A Qunxian Heritage Cluster
===================================================================================
Generates dedicated 2048x2048 5-map CS2 PBR texture sets for all 4 historic 1921
Jiageng wing buildings flanking M1 XMUQunxianHall:
  1. XMUNangyingHall (囊萤楼) — Warm orange-red Western terracotta roof + "螢 囊" tablet
  2. XMUTonganHall   (同安楼) — Emerald-green Sanchuan Xieshan roof + "厦门大学革命史展览馆" / "同安楼"
  3. XMUJimeiHall    (集美楼) — Emerald-green Sanchuan Xieshan roof + "魯迅紀念館" / "集美楼"
  4. XMUYingxueHall  (映雪楼) — Warm orange-red Western terracotta roof + "雪 映" tablet

Material & color values are locked pixel-for-pixel with verified M1 XMUQunxianHall
(Fujian white dressed granite ashlar, crimson louvered shutters, emerald-green glazed
barrel tiles with ochre drip-tile eave trim, blue-white key-fret ceramic ridges, and
warm terracotta roof/terrace tiles).

Outputs (to 04_ProjectFiles/<AssetName>/ AND backup in 03_Texture_Sources/P2A_QunxianWings/):
  <AssetName>_BaseColor.png   (2048x2048 RGBA, Opacity in A)
  <AssetName>_Normal.png      (2048x2048 RGB, OpenGL +Y)
  <AssetName>_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  <AssetName>_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove 255=NoSnow)
  <AssetName>_Emissive.png    (2048x2048 RGB, Warm Architectural Night Lighting)
"""

from __future__ import annotations

import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SIZE = 2048

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
BACKUP_ROOT = os.path.join(PROJECT_ROOT, "03_Texture_Sources", "P2A_QunxianWings")

ASSETS = [
    "XMUNangyingHall",
    "XMUTonganHall",
    "XMUJimeiHall",
    "XMUYingxueHall",
]


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 4.2) -> np.ndarray:
    """Convert float32 height map [0..1] to OpenGL (+Y up) RGB uint8 normal map."""
    gx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y up
    nz = np.ones_like(height_map)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    out = np.zeros((height_map.shape[0], height_map.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz / norm * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def make_noise(h: int, w: int, seed: int, blur: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if blur > 0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_centered_text(draw: ImageDraw.ImageDraw, text: str, cx: float, cy: float,
                       font: ImageFont.FreeTypeFont, fill, stroke_width: int = 0, stroke_fill=None):
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = cx - tw * 0.5 - bbox[0]
    y = cy - th * 0.5 - bbox[1]
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def build_shared_base_atlas() -> dict[str, np.ndarray]:
    """Build all shared trim-atlas regions (identical color harmony to M1 XMUQunxianHall)."""
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.5, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 52, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # =========================================================================
    # 1. GRANITE_WALL: px [0:1024], py [0:1024] -> u [0..0.5], v [0.5..1.0]
    # Matched pixel-for-pixel to M1 XMUQunxianHall Fujian white dressed granite
    # =========================================================================
    w1, h1 = 1024, 1024
    n_fine = make_noise(h1, w1, seed=11, blur=0.8)
    n_med = make_noise(h1, w1, seed=12, blur=4.0)
    r = 198 + (n_fine - 0.5) * 18 + (n_med - 0.5) * 14
    g = 191 + (n_fine - 0.5) * 17 + (n_med - 0.5) * 13
    b = 175 + (n_fine - 0.5) * 15 + (n_med - 0.5) * 12
    h_granite = 0.62 + (n_fine - 0.5) * 0.08

    row_h, col_w = 64, 128
    rng_blk = np.random.default_rng(101)
    for row in range(h1 // row_h):
        y0, y1 = row * row_h, (row + 1) * row_h
        offset = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, w1 // col_w + 2):
            x0 = max(0, col * col_w + offset)
            x1 = min(w1, (col + 1) * col_w + offset)
            if x1 <= x0:
                continue
            tone = rng_blk.uniform(-9.0, 8.0)
            r[y0:y1, x0:x1] += tone
            g[y0:y1, x0:x1] += tone * 0.96
            b[y0:y1, x0:x1] += tone * 0.88
            if x0 > 0:
                r[y0:y1, x0:min(w1, x0 + 4)] -= 34
                g[y0:y1, x0:min(w1, x0 + 4)] -= 34
                b[y0:y1, x0:min(w1, x0 + 4)] -= 32
                h_granite[y0:y1, x0:min(w1, x0 + 4)] = 0.25
        r[y0:y0 + 4, :] -= 38
        g[y0:y0 + 4, :] -= 38
        b[y0:y0 + 4, :] -= 35
        h_granite[y0:y0 + 4, :] = 0.22

    base[0:1024, 0:1024, 0] = np.clip(r, 0, 255).astype(np.uint8)
    base[0:1024, 0:1024, 1] = np.clip(g, 0, 255).astype(np.uint8)
    base[0:1024, 0:1024, 2] = np.clip(b, 0, 255).astype(np.uint8)
    height[0:1024, 0:1024] = h_granite
    gloss[0:1024, 0:1024] = np.clip(48 + (n_fine - 0.5) * 20, 25, 80).astype(np.uint8)

    # =========================================================================
    # 2a. ROOF_RED_TILE: px [1024:2048], py [0:512] -> u [0.5..1.0], v [0.75..1.0]
    # Warm bright orange-red Western pantile / terracotta tiles (Nangying & Yingxue)
    # =========================================================================
    wr, hr = 1024, 512
    xxr = np.linspace(0, 1, wr, dtype=np.float32)[None, :]
    yyr = np.linspace(0, 1, hr, dtype=np.float32)[:, None]
    n_red = make_noise(hr, wr, seed=201, blur=1.0)
    n_red_var = make_noise(hr, wr, seed=202, blur=7.0)

    rib_phase = (xxr * 64.0) % 1.0
    wave = 0.5 + 0.5 * np.sin((rib_phase - 0.25) * 2.0 * np.pi)
    crest = np.where(rib_phase < 0.48, np.sin(rib_phase / 0.48 * np.pi), 0.14 * np.sin((rib_phase - 0.48) / 0.52 * np.pi))
    course_r = (yyr * 22.0) % 1.0
    lap_shadow = (course_r > 0.87).astype(np.float32)

    h_red = 0.35 + crest * 0.42 + (1.0 - course_r) * 0.22 + (n_red - 0.5) * 0.04
    # Calibrated directly against 2024 sunlit Nangying & Yingxue photos (warm orange-terracotta)
    rr_red = 186 + crest * 32 + (n_red_var - 0.5) * 20 + (n_red - 0.5) * 14 - lap_shadow * 40
    gg_red = 82 + crest * 22 + (n_red_var - 0.5) * 14 + (n_red - 0.5) * 10 - lap_shadow * 25
    bb_red = 45 + crest * 12 + (n_red_var - 0.5) * 10 + (n_red - 0.5) * 8 - lap_shadow * 16

    base[0:512, 1024:2048, 0] = np.clip(rr_red, 0, 255).astype(np.uint8)
    base[0:512, 1024:2048, 1] = np.clip(gg_red, 0, 255).astype(np.uint8)
    base[0:512, 1024:2048, 2] = np.clip(bb_red, 0, 255).astype(np.uint8)
    height[0:512, 1024:2048] = h_red
    coat[0:512, 1024:2048] = 28
    gloss[0:512, 1024:2048] = np.clip(82 + wave * 18, 60, 110).astype(np.uint8)

    # =========================================================================
    # 2b. ROOF_EMERALD_CENTER: px [1024:2048], py [512:1024] -> u [0.5..1.0], v [0.50..0.75]
    # Authentic dense emerald-green glazed cylindrical barrel tiles with subtle muted
    # terracotta-earth pan lines + golden ochre drip-tile eave border (zero candy-striping!)
    # =========================================================================
    w2, h2 = 1024, 512
    xx2 = np.linspace(0, 1, w2, dtype=np.float32)[None, :]
    yy2 = np.linspace(0, 1, h2, dtype=np.float32)[:, None]
    n_rc = make_noise(h2, w2, seed=21, blur=1.0)

    phase2 = (xx2 * 64.0) % 1.0
    is_barrel = phase2 < 0.72  # 72% lush emerald barrel + 28% recessed terracotta-brown pan
    barrel_arc = np.where(is_barrel, np.sin(np.clip(phase2 / 0.72, 0, 1) * np.pi), 0.0)
    pan_arc = np.where(~is_barrel, -0.35 * np.sin(np.clip((phase2 - 0.72) / 0.28, 0, 1) * np.pi), 0.0)
    course2 = (yy2 * 22.0) % 1.0
    h_rc = 0.40 + barrel_arc * 0.42 + pan_arc * 0.16 + (1.0 - course2) * 0.18 + (n_rc - 0.5) * 0.04

    rrc = np.where(is_barrel, 38 + barrel_arc * 24, 112 + pan_arc * 16) + (n_rc - 0.5) * 14 - (course2 > 0.90) * 24
    ggc = np.where(is_barrel, 116 + barrel_arc * 38, 78 + pan_arc * 12) + (n_rc - 0.5) * 14 - (course2 > 0.90) * 24
    bbc = np.where(is_barrel, 92 + barrel_arc * 28, 62 + pan_arc * 10) + (n_rc - 0.5) * 12 - (course2 > 0.90) * 18

    eave2 = yy2 > 0.90
    rrc = np.where(eave2, 186 + barrel_arc * 20, rrc)
    ggc = np.where(eave2, 138 + barrel_arc * 16, ggc)
    bbc = np.where(eave2, 54 + barrel_arc * 10, bbc)

    base[512:1024, 1024:2048, 0] = np.clip(rrc, 0, 255).astype(np.uint8)
    base[512:1024, 1024:2048, 1] = np.clip(ggc, 0, 255).astype(np.uint8)
    base[512:1024, 1024:2048, 2] = np.clip(bbc, 0, 255).astype(np.uint8)
    height[512:1024, 1024:2048] = h_rc
    coat[512:1024, 1024:2048] = np.where(is_barrel, 150, 50).astype(np.uint8)
    gloss[512:1024, 1024:2048] = np.where(is_barrel, 162, 86).astype(np.uint8)

    # =========================================================================
    # 3. GRANITE_TRIM: px [0:512], py [1024:1536] -> u [0..0.25], v [0.25..0.50]
    # =========================================================================
    n_trim = make_noise(512, 512, seed=31, blur=1.0)
    base[1024:1536, 0:512, 0] = np.clip(208 + (n_trim - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(202 + (n_trim - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(186 + (n_trim - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = 0.55 + (n_trim - 0.5) * 0.04
    gloss[1024:1536, 0:512] = 68

    # =========================================================================
    # 4. CRIMSON_TIMBER & CRIMSON_SHUTTER: px [512:1024], py [1024:1536]
    # =========================================================================
    n_wd = make_noise(512, 256, seed=41, blur=1.2)
    base[1024:1536, 512:768, 0] = np.clip(144 + (n_wd - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 512:768, 1] = np.clip(40 + (n_wd - 0.5) * 8, 0, 255).astype(np.uint8)
    base[1024:1536, 512:768, 2] = np.clip(36 + (n_wd - 0.5) * 8, 0, 255).astype(np.uint8)
    height[1024:1536, 512:768] = 0.52 + (n_wd - 0.5) * 0.04
    gloss[1024:1536, 512:768] = 88
    snow_rm[1024:1536, 512:768] = 255

    sy = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    sx = np.linspace(0, 1, 256, dtype=np.float32)[None, :]
    slat = (sy * 44.0) % 1.0
    in_frame = (
        (sx < 0.07) | (sx > 0.93) | (sy < 0.05) | (sy > 0.95)
        | ((sx > 0.47) & (sx < 0.53)) | ((sy > 0.48) & (sy < 0.52))
    )
    shade = np.where(in_frame, 1.0, 0.72 + 0.34 * slat)
    base[1024:1536, 768:1024, 0] = np.clip(138 * shade + (n_wd - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1024:1536, 768:1024, 1] = np.clip(38 * shade + (n_wd - 0.5) * 6, 0, 255).astype(np.uint8)
    base[1024:1536, 768:1024, 2] = np.clip(35 * shade + (n_wd - 0.5) * 6, 0, 255).astype(np.uint8)
    height[1024:1536, 768:1024] = np.where(in_frame, 0.75, 0.30 + 0.38 * slat)
    gloss[1024:1536, 768:1024] = 92
    snow_rm[1024:1536, 768:1024] = 255

    # =========================================================================
    # 5. ROOF_EMERALD_WING: px [1024:2048], py [1024:1536] -> u [0.5..1.0], v [0.25..0.50]
    # Lush jade-emerald glazed cylindrical roof tiles (Tongan/Jimei + linking corridors!)
    # =========================================================================
    w5, h5 = 1024, 512
    xx5 = np.linspace(0, 1, w5, dtype=np.float32)[None, :]
    yy5 = np.linspace(0, 1, h5, dtype=np.float32)[:, None]
    n_w5 = make_noise(h5, w5, seed=51, blur=1.0)
    phase5 = (xx5 * 64.0) % 1.0
    arc5 = np.sin(phase5 * np.pi)
    course5 = (yy5 * 22.0) % 1.0
    h_wing = 0.38 + arc5 * 0.44 + (1.0 - course5) * 0.16 + (n_w5 - 0.5) * 0.04

    rw = 36 + arc5 * 24 + (n_w5 - 0.5) * 14 - (course5 > 0.90) * 22
    gw = 114 + arc5 * 40 + (n_w5 - 0.5) * 16 - (course5 > 0.90) * 28
    bw = 94 + arc5 * 30 + (n_w5 - 0.5) * 14 - (course5 > 0.90) * 22

    eave5 = yy5 > 0.89
    rw = np.where(eave5, 184 + arc5 * 20, rw)
    gw = np.where(eave5, 134 + arc5 * 16, gw)
    bw = np.where(eave5, 52 + arc5 * 10, bw)

    base[1024:1536, 1024:2048, 0] = np.clip(rw, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:2048, 1] = np.clip(gw, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:2048, 2] = np.clip(bw, 0, 255).astype(np.uint8)
    height[1024:1536, 1024:2048] = h_wing
    coat[1024:1536, 1024:2048] = 155
    gloss[1024:1536, 1024:2048] = 165

    # =========================================================================
    # 6. RIDGE_TRIM / DRAGON_SCROLL / GABLE_PENDANT / DARK_IRON
    # px [0:1024], py [1536:2048] -> u [0..0.5], v [0..0.25]
    # =========================================================================
    img_r6 = Image.new("RGB", (1024, 512), (220, 224, 228))
    d6 = ImageDraw.Draw(img_r6)

    # 6a. RIDGE_TRIM [0:512, 0:256] -> Blue & white Minnan key-fret (蓝白回纹剪瓷雕) ridge
    d6.rectangle([0, 0, 512, 256], fill=(232, 236, 240))        # Crisp white crest
    d6.rectangle([0, 38, 512, 134], fill=(42, 92, 174))         # Cobalt-blue frieze band
    # Authentic repeating geometric key-fret (回纹) tilework along the cobalt band!
    for x in range(8, 512, 40):
        d6.rectangle([x, 48, x + 30, 124], outline=(234, 240, 246), width=4)
        d6.rectangle([x + 8, 58, x + 22, 114], outline=(234, 240, 246), width=3)
        d6.rectangle([x + 13, 72, x + 17, 100], fill=(218, 182, 86))
    d6.rectangle([0, 134, 512, 158], fill=(216, 178, 84))       # Gold-ochre molding line
    d6.rectangle([0, 158, 512, 206], fill=(166, 52, 46))        # Vermilion lower ridge base
    d6.rectangle([0, 206, 512, 256], fill=(222, 226, 228))      # Lower white mortar skirt

    # 6b. DRAGON_SCROLL [512:1024, 0:256] -> Polychrome corner scroll ceramic (戗脊卷)
    d6.rectangle([512, 0, 1024, 256], fill=(46, 102, 176))
    for i, col in enumerate([(224, 180, 62), (48, 156, 112), (208, 72, 68), (236, 240, 244), (56, 116, 194)]):
        y_top = 18 + i * 44
        d6.rounded_rectangle([528, y_top, 1008, y_top + 34], radius=14, fill=col)
    for x in range(550, 1000, 56):
        d6.ellipse([x - 16, 88, x + 16, 168], fill=(228, 186, 68), outline=(204, 64, 58), width=4)

    # 6c. GABLE_PENDANT [0:512, 256:512] -> Crimson gable + vivid blue-white pendant (山花悬鱼)
    d6.rectangle([0, 256, 512, 512], fill=(144, 40, 36))
    cx6 = 256
    d6.polygon([(cx6, 270), (cx6 - 196, 468), (cx6 + 196, 468)], fill=(232, 238, 244), outline=(44, 100, 180))
    d6.polygon([(cx6, 294), (cx6 - 140, 440), (cx6 + 140, 440)], fill=(54, 126, 198))
    d6.ellipse([cx6 - 68, 326, cx6 + 68, 418], fill=(230, 148, 152), outline=(236, 242, 248), width=6)
    d6.ellipse([cx6 - 28, 352, cx6 + 28, 394], fill=(228, 190, 82))
    # Decorative scroll wing flares
    d6.arc([cx6 - 160, 336, cx6 - 50, 426], 40, 290, fill=(236, 242, 248), width=6)
    d6.arc([cx6 + 50, 336, cx6 + 160, 426], 250, 140, fill=(236, 242, 248), width=6)

    # 6d. DARK_IRON [512:1024, 256:512] -> Wrought-iron railings & dark recessed door backing
    d6.rectangle([512, 256, 1024, 512], fill=(42, 38, 36))

    base[1536:2048, 0:1024, :3] = np.array(img_r6, dtype=np.uint8)
    coat[1536:1792, 0:1024] = 135
    gloss[1536:1792, 0:1024] = 150
    coat[1792:2048, 0:512] = 120
    gloss[1792:2048, 0:512] = 140
    metal[1792:2048, 512:1024] = 190
    gloss[1792:2048, 512:1024] = 128
    snow_rm[1536:2048, 0:1024] = 255

    # =========================================================================
    # 8. TERRACOTTA_DECK & SHADED_ARCADE: px [1536:2048], py [1536:2048]
    # Top half [1536:1792]: Warm terracotta square paving tiles (Nangying/Yingxue 3F terrace!)
    # Bottom half [1792:2048]: Shaded arcade ceiling & wall (SnowRemove=255; pure black _Emissive
    # so CS2 v1.7.0f1 StaticObject Intensity=5.0 DecorativeLight NEVER glows in daylight!)
    # =========================================================================
    nt = make_noise(256, 512, seed=81, blur=1.0)
    tr = 176 + (nt - 0.5) * 18
    tg = 104 + (nt - 0.5) * 14
    tb = 72 + (nt - 0.5) * 12
    ht = 0.58 + (nt - 0.5) * 0.04
    for y in range(0, 256, 32):
        tr[y:y + 3, :] -= 30
        tg[y:y + 3, :] -= 24
        tb[y:y + 3, :] -= 20
        ht[y:y + 3, :] = 0.30
    for x in range(0, 512, 32):
        tr[:, x:x + 3] -= 30
        tg[:, x:x + 3] -= 24
        tb[:, x:x + 3] -= 20
        ht[:, x:x + 3] = 0.30
    base[1536:1792, 1536:2048, 0] = np.clip(tr, 0, 255).astype(np.uint8)
    base[1536:1792, 1536:2048, 1] = np.clip(tg, 0, 255).astype(np.uint8)
    base[1536:1792, 1536:2048, 2] = np.clip(tb, 0, 255).astype(np.uint8)
    height[1536:1792, 1536:2048] = ht
    gloss[1536:1792, 1536:2048] = 66

    ns = make_noise(256, 512, seed=82, blur=1.5)
    base[1792:2048, 1536:2048, 0] = np.clip(164 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 1536:2048, 1] = np.clip(158 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 1536:2048, 2] = np.clip(144 + (ns - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1792:2048, 1536:2048] = 0.50 + (ns - 0.5) * 0.04
    snow_rm[1792:2048, 1536:2048] = 255
    # Pure black _Emissive (0, 0, 0): night-only illumination handled natively by _Win.fbx!

    return {
        "base": base,
        "height": height,
        "metal": metal,
        "coat": coat,
        "gloss": gloss,
        "snow_rm": snow_rm,
        "emis": emis,
    }


def paint_plaque_region(asset_name: str):
    """
    Paint Region 7 (512x512 px -> px [1024:1536], py [1536:2048]):
      - Top half [0:256, 0:512]: PLAQUE_MAIN (primary historic building inscription)
      - Bot half [256:512, 0:512]: PLAQUE_SUB (secondary heritage doorplate)
    Returns (rgb_512, height_512, metal_512, gloss_512, emis_512).
    """
    img = Image.new("RGB", (512, 512), (198, 191, 175))
    d = ImageDraw.Draw(img)
    em = Image.new("RGB", (512, 512), (0, 0, 0))
    de = ImageDraw.Draw(em)
    gold_mask_im = Image.new("L", (512, 512), 0)
    dg = ImageDraw.Draw(gold_mask_im)

    font_kai_big = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 142)
    font_kai_med = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 82)
    font_kai_sm = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 26)
    font_kai_xs = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 22)
    font_xing = load_font([r"C:\Windows\Fonts\STXINGKA.TTF", r"C:\Windows\Fonts\STKAITI.TTF"], 52)
    font_shuti = load_font([r"C:\Windows\Fonts\FZSTK.TTF", r"C:\Windows\Fonts\STKAITI.TTF"], 86)
    font_hei = load_font([r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\STKAITI.TTF"], 76)
    font_en = load_font([r"C:\Windows\Fonts\calibri.ttf", r"C:\Windows\Fonts\arial.ttf"], 28)

    # High-contrast bright imperial gold on deep clean dark stone/lacquer backgrounds so
    # all 4 plaques are razor-sharp in CS2 daylight & ambient night with ZERO emissive bloom!
    gold_hi = (242, 206, 102)
    gold_mid = (218, 178, 76)

    if asset_name == "XMUNangyingHall":
        # Verified from 01_NangyingHall/10_囊萤题字与中亭.jpg:
        # Deep slate-green stone tablet inlaid in granite, crisp bright gold KaiTi "螢 囊" (RTL!)
        d.rectangle([0, 0, 512, 256], fill=(196, 190, 174))
        d.rectangle([16, 18, 496, 238], fill=(44, 50, 42), outline=(104, 102, 92), width=10)
        d.rectangle([30, 32, 482, 224], fill=(36, 42, 34), outline=(78, 82, 72), width=3)
        # Right-to-left: "螢" on left, "囊" on right!
        draw_centered_text(d, "螢", 184, 128, font_kai_big, fill=gold_hi, stroke_width=2, stroke_fill=gold_mid)
        draw_centered_text(d, "囊", 332, 128, font_kai_big, fill=gold_hi, stroke_width=2, stroke_fill=gold_mid)
        draw_centered_text(dg, "螢", 184, 128, font_kai_big, fill=255, stroke_width=2, stroke_fill=255)
        draw_centered_text(dg, "囊", 332, 128, font_kai_big, fill=255, stroke_width=2, stroke_fill=255)
        # Vertical side inscriptions: right "民國十一年", left "陳敬賢書"
        for i, ch in enumerate("民國十一年"):
            draw_centered_text(d, ch, 444, 54 + i * 36, font_kai_sm, fill=gold_mid)
            draw_centered_text(dg, ch, 444, 54 + i * 36, font_kai_sm, fill=220)
        for i, ch in enumerate("陳敬賢書"):
            draw_centered_text(d, ch, 68, 66 + i * 40, font_kai_sm, fill=gold_mid)
            draw_centered_text(dg, ch, 68, 66 + i * 40, font_kai_sm, fill=220)
        # Sub plaque: heritage doorplate "囊萤楼"
        d.rectangle([0, 256, 512, 512], fill=(64, 72, 74))
        d.rectangle([14, 270, 498, 498], fill=(74, 84, 86), outline=(168, 174, 172), width=6)
        d.rectangle([14, 442, 498, 498], fill=(42, 122, 148))
        draw_centered_text(d, "囊萤楼", 256, 350, font_hei, fill=(236, 236, 232))
        draw_centered_text(d, "Nangying Building", 256, 470, font_en, fill=(236, 240, 244))

    elif asset_name == "XMUYingxueHall":
        # Verified from 04_YingxueHall/03_映雪题字与中亭.png:
        # Deep weathered gray-green granite tablet inlaid in gable, crisp bright gold KaiTi "雪 映" (RTL!)
        d.rectangle([0, 0, 512, 256], fill=(198, 192, 176))
        d.rectangle([16, 18, 496, 238], fill=(74, 80, 70), outline=(92, 96, 86), width=10)
        d.rectangle([30, 32, 482, 224], fill=(64, 70, 60), outline=(128, 132, 120), width=3)
        # Right-to-left: "雪" on left, "映" on right!
        draw_centered_text(d, "雪", 184, 128, font_kai_big, fill=gold_hi, stroke_width=2, stroke_fill=gold_mid)
        draw_centered_text(d, "映", 332, 128, font_kai_big, fill=gold_hi, stroke_width=2, stroke_fill=gold_mid)
        draw_centered_text(dg, "雪", 184, 128, font_kai_big, fill=255, stroke_width=2, stroke_fill=255)
        draw_centered_text(dg, "映", 332, 128, font_kai_big, fill=255, stroke_width=2, stroke_fill=255)
        # Vertical side inscriptions: right "民國十年", left "陳嘉庚書"
        for i, ch in enumerate("民國十年"):
            draw_centered_text(d, ch, 444, 64 + i * 40, font_kai_sm, fill=gold_mid)
            draw_centered_text(dg, ch, 444, 64 + i * 40, font_kai_sm, fill=220)
        for i, ch in enumerate("陳嘉庚書"):
            draw_centered_text(d, ch, 68, 64 + i * 40, font_kai_sm, fill=gold_mid)
            draw_centered_text(dg, ch, 68, 64 + i * 40, font_kai_sm, fill=220)
        # Sub plaque: heritage doorplate "映雪楼"
        d.rectangle([0, 256, 512, 512], fill=(64, 72, 74))
        d.rectangle([14, 270, 498, 498], fill=(74, 84, 86), outline=(168, 174, 172), width=6)
        d.rectangle([14, 442, 498, 498], fill=(42, 122, 148))
        draw_centered_text(d, "映雪楼", 256, 350, font_hei, fill=(236, 236, 232))
        draw_centered_text(d, "Yingxue Building", 256, 470, font_en, fill=(236, 240, 244))

    elif asset_name == "XMUTonganHall":
        # Verified from 02_TonganHall/04_革命史展览馆入口.webp:
        # Deep slate-navy rectangular museum plaque: crisp bright gold calligraphy "厦门大学革命史展览馆"
        d.rectangle([0, 0, 512, 256], fill=(20, 25, 32))
        d.rectangle([10, 14, 502, 242], fill=(24, 30, 38), outline=(58, 66, 76), width=6)
        txt = "厦门大学革命史展览馆"
        # Spread 10 characters cleanly across width [30..482]
        for idx, ch in enumerate(txt):
            cx_ch = 44 + idx * 47.0
            draw_centered_text(d, ch, cx_ch, 128, font_xing, fill=gold_hi, stroke_width=1, stroke_fill=gold_mid)
            draw_centered_text(dg, ch, cx_ch, 128, font_xing, fill=255, stroke_width=1, stroke_fill=255)
        # Sub plaque: building sign "同安楼" directly under museum plaque
        d.rectangle([0, 256, 512, 512], fill=(64, 72, 74))
        d.rectangle([14, 270, 498, 498], fill=(78, 86, 88), outline=(170, 174, 172), width=6)
        d.rectangle([14, 438, 498, 498], fill=(42, 124, 152))
        draw_centered_text(d, "同安楼", 256, 350, font_hei, fill=(238, 238, 234))
        draw_centered_text(d, "Tongan Building", 256, 468, font_en, fill=(238, 242, 246))

    elif asset_name == "XMUJimeiHall":
        # Verified from 03_JimeiHall/01_wikimedia_2009_jimei_facade.jpg & 02_鲁迅纪念馆正面.png:
        # Iconic deep matte-black lacquer board + bright gold calligraphy "魯迅紀念館" + vertical "郭沫若"
        d.rectangle([0, 0, 512, 256], fill=(14, 14, 16))
        d.rectangle([10, 14, 502, 242], fill=(18, 18, 20), outline=(52, 48, 42), width=6)
        txt = "魯迅紀念館"
        for idx, ch in enumerate(txt):
            cx_ch = 64 + idx * 82.0
            draw_centered_text(d, ch, cx_ch, 126, font_shuti, fill=gold_hi, stroke_width=2, stroke_fill=gold_mid)
            draw_centered_text(dg, ch, cx_ch, 126, font_shuti, fill=255, stroke_width=2, stroke_fill=255)
        # Vertical signature "郭沫若" on right side
        for idx, ch in enumerate("郭沫若"):
            draw_centered_text(d, ch, 466, 86 + idx * 38, font_kai_xs, fill=gold_mid)
            draw_centered_text(dg, ch, 466, 86 + idx * 38, font_kai_xs, fill=220)
        # Sub plaque: building sign "集美楼"
        d.rectangle([0, 256, 512, 512], fill=(64, 72, 74))
        d.rectangle([14, 270, 498, 498], fill=(78, 86, 88), outline=(170, 174, 172), width=6)
        d.rectangle([14, 438, 498, 498], fill=(42, 124, 152))
        draw_centered_text(d, "集美楼", 256, 350, font_hei, fill=(238, 238, 234))
        draw_centered_text(d, "Jimei Building", 256, 468, font_en, fill=(238, 242, 246))

    rgb = np.array(img, dtype=np.uint8)
    emis_arr = np.array(em, dtype=np.uint8)
    gold_m = np.array(gold_mask_im, dtype=np.float32) / 255.0
    # Slight stone/lacquer surface texture + embossed gold lettering height
    n_p = make_noise(512, 512, seed=700 + len(asset_name), blur=0.8)
    h_p = 0.50 + (n_p - 0.5) * 0.04 + gold_m * 0.22
    m_p = (gold_m * 195).astype(np.uint8)
    g_p = np.clip(78 + gold_m * 115, 0, 255).astype(np.uint8)
    return rgb, h_p, m_p, g_p, emis_arr


def generate_all():
    os.makedirs(BACKUP_ROOT, exist_ok=True)
    shared = build_shared_base_atlas()

    # Composite plaque inspection strip for instant visual QA
    qa_strip = Image.new("RGB", (512 * 4, 512), (24, 24, 24))

    for idx, asset_name in enumerate(ASSETS):
        out_dir = os.path.join(PROJECT_ROOT, "04_ProjectFiles", asset_name)
        bak_dir = os.path.join(BACKUP_ROOT, asset_name)
        os.makedirs(out_dir, exist_ok=True)
        os.makedirs(bak_dir, exist_ok=True)

        base = shared["base"].copy()
        height = shared["height"].copy()
        metal = shared["metal"].copy()
        coat = shared["coat"].copy()
        gloss = shared["gloss"].copy()
        snow_rm = shared["snow_rm"].copy()
        emis = shared["emis"].copy()

        # Paint building-specific Region 7 (px [1024:1536], py [1536:2048])
        rgb_p, h_p, m_p, g_p, e_p = paint_plaque_region(asset_name)
        base[1536:2048, 1024:1536, :3] = rgb_p
        height[1536:2048, 1024:1536] = h_p
        metal[1536:2048, 1024:1536] = m_p
        gloss[1536:2048, 1024:1536] = g_p
        snow_rm[1536:2048, 1024:1536] = 255
        emis[1536:2048, 1024:1536, :] = e_p
        # Hard CS2 v1.7.0f1 safeguard: _Emissive MUST be 100% pure black (0, 0, 0)
        # to eliminate 500% HDR bloom & 24/7 daytime DecorativeLight glow!
        assert int(emis.max()) == 0, f"{asset_name} _Emissive contains non-zero pixel(s): max={emis.max()}"

        qa_strip.paste(Image.fromarray(rgb_p, mode="RGB"), (idx * 512, 0))

        normal_rgb = height_to_opengl_normal(height, strength=4.2)

        mask_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
        mask_rgba[:, :, 0] = metal
        mask_rgba[:, :, 1] = coat
        mask_rgba[:, :, 2] = 0        # CS2 spec: Blue channel MUST be 0
        mask_rgba[:, :, 3] = gloss    # Glossiness = 1 - Roughness

        ctrl_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
        ctrl_rgba[:, :, 3] = snow_rm  # Alpha = SnowRemove (255 = No Snow)

        outputs = {
            f"{asset_name}_BaseColor.png": Image.fromarray(base, mode="RGBA"),
            f"{asset_name}_Normal.png": Image.fromarray(normal_rgb, mode="RGB"),
            f"{asset_name}_MaskMap.png": Image.fromarray(mask_rgba, mode="RGBA"),
            f"{asset_name}_ControlMask.png": Image.fromarray(ctrl_rgba, mode="RGBA"),
            f"{asset_name}_Emissive.png": Image.fromarray(emis, mode="RGB"),
        }

        print(f"=== {asset_name} ===")
        for fname, img in outputs.items():
            p_out = os.path.join(out_dir, fname)
            p_bak = os.path.join(bak_dir, fname)
            img.save(p_out, format="PNG")
            shutil.copy2(p_out, p_bak)
            print(f"  [OK] {fname} ({img.size[0]}x{img.size[1]} {img.mode}) -> {os.path.getsize(p_out)//1024} KB")

    qa_strip_path = os.path.join(BACKUP_ROOT, "P2A_Plaques_QA_Strip.png")
    qa_strip.save(qa_strip_path, format="PNG")
    print(f"[DONE] Generated 20 CS2 PBR maps for 4 Phase 2A assets + plaque QA strip: {qa_strip_path}")


if __name__ == "__main__":
    generate_all()
