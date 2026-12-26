"""
Xiamen University (CS2) — Phase 6B Upgrade 5: Jiannan 4-Hall Complex 2K PBR Texture Generator
=============================================================================================
Generates two strict CS2 v1.7.0f1 2048x2048 5-map PBR trim-atlases calibrated directly against
the real-world photography in `01_Reference_Design/P6_U3U5_Photos/05_JiannanAuditorium/` and
`06_Chengyi_Nanan_Nanguang/`, harmonized directly with M1 `XMUQunxianHall`:

  1. XMUJiannanComplex (建南大会堂, b-560033573):
       - Pale warm Fujian dressed granite ashlar + smooth classical trim & steps
       - Emerald-green glazed cylindrical barrel tiles interleaved with warm terracotta-red pan tiles
       - Bright warm terracotta-orange Minnan pantiles for the rear auditorium nave & stage house
       - Warm Minnan red-brick gable masonry (山墙) + polychrome gable apex ornaments (山花)
       - Cobalt-white-gold Minnan swallowtail ridge frieze (燕尾脊) & hanging polychrome palace lanterns (垂灯)
       - Deep crimson-red louvered shutters, crimson eave rafters, cobalt-blue 3F coffered loggia ceiling,
         emerald-glazed bottle balustrades, white-framed basilica clerestory & French gallery windows,
         circular stone rosette windows, dark indigo entrance doors
       - High-resolution carved pale granite plaque: "堂 會 大 南 建" (authentic right-to-left calligraphy)

  2. XMUJiannanWings (成义楼 + 南安楼 + 南光楼, b-560033570 / b-560033572 / b-560033574):
       - Pale warm Fujian dressed granite block walls harmonized with Jiannan Auditorium
       - Iconic Jiageng interlocked red-brick & grey-granite serrated corner quoins (红砖白石齿状转角)
       - Warm Minnan terracotta-orange/red pitched tile roofs + stone ridge caps
       - Crimson rectangular & arched louvered shutters with white fanlight transoms
       - Arched attic louvers, circular gable oculi, shaded colonnade interiors, dark entrance doors
       - Three crisp traditional right-to-left carved stone plaques:
           "義 成" (成义楼), "安 南" (南安楼), "光 南" (南光楼)

Strict CS2 v1.7.0f1 Law Compliance:
  - _BaseColor.png   : 2048x2048 RGBA (Opacity = 255)
  - _Normal.png      : 2048x2048 RGB (OpenGL +Y up)
  - _MaskMap.png     : 2048x2048 RGBA (R=Metallic, G=Coat, B=0 strictly!, A=Glossiness)
  - _ControlMask.png : 2048x2048 RGBA (RGB=0, A=SnowRemove: 255=no snow)
  - _Emissive.png    : 2048x2048 RGB (100% PURE BLACK max == 0; night glow via _Win.fbx!)

Usage:
  py "06_Scripts\\generate_p6_u5_jiannan_textures.py"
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
BACKUP_ROOT = PROJECT_ROOT / "03_Texture_Sources" / "P6_U5_Jiannan"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 4.2) -> np.ndarray:
    """Convert float32 height map [0..1] to OpenGL (+Y up) RGB uint8 normal map."""
    gx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y: downward slope in image coords -> positive ny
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
    if blur > 0.0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_centered_text(draw: ImageDraw.ImageDraw, text: str, cx: float, cy: float,
                       font: ImageFont.FreeTypeFont, fill, stroke_width: int = 0, stroke_fill=None):
    bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = cx - tw * 0.5 - bbox[0]
    y = cy - th * 0.5 - bbox[1]
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def make_fujian_granite_wall(h: int = 1024, w: int = 1024, seed: int = 11,
                             warm_bias: tuple[float, float, float] = (202.0, 194.0, 174.0),
                             row_h: int = 48, col_w: int = 112):
    """Authentic pale warm Fujian dressed granite ashlar masonry (harmonized with M1 Qunxian)."""
    n_fine = make_noise(h, w, seed=seed, blur=0.8)
    n_med = make_noise(h, w, seed=seed + 1, blur=4.5)
    r = warm_bias[0] + (n_fine - 0.5) * 18.0 + (n_med - 0.5) * 16.0
    g = warm_bias[1] + (n_fine - 0.5) * 17.0 + (n_med - 0.5) * 15.0
    b = warm_bias[2] + (n_fine - 0.5) * 15.0 + (n_med - 0.5) * 13.0
    ht = 0.62 + (n_fine - 0.5) * 0.08

    rng_blk = np.random.default_rng(seed + 100)
    rows = (h + row_h - 1) // row_h
    for row in range(rows):
        y0 = row * row_h
        y1 = min(h, y0 + row_h)
        offset = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, w // col_w + 2):
            x0 = max(0, col * col_w + offset)
            x1 = min(w, (col + 1) * col_w + offset)
            if x1 <= x0:
                continue
            tone = rng_blk.uniform(-11.0, 9.5)
            r[y0:y1, x0:x1] += tone
            g[y0:y1, x0:x1] += tone * 0.96
            b[y0:y1, x0:x1] += tone * 0.87
            if x0 > 0:
                r[y0:y1, x0:min(w, x0 + 4)] -= 38
                g[y0:y1, x0:min(w, x0 + 4)] -= 37
                b[y0:y1, x0:min(w, x0 + 4)] -= 34
                ht[y0:y1, x0:min(w, x0 + 4)] = 0.24
        r[y0:min(h, y0 + 4), :] -= 40
        g[y0:min(h, y0 + 4), :] -= 39
        b[y0:min(h, y0 + 4), :] -= 36
        ht[y0:min(h, y0 + 4), :] = 0.20

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    gl = np.clip(50 + (n_fine - 0.5) * 20, 26, 80).astype(np.uint8)
    return rgb, ht, gl


def make_terracotta_tile_roof(h: int, w: int, seed: int = 201, num_ribs: float = 68.0, num_courses: float = 24.0):
    """Bright warm Minnan orange-terracotta pantile roof matching Jiannan nave & wing halls."""
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    n_f = make_noise(h, w, seed=seed, blur=0.9)
    n_v = make_noise(h, w, seed=seed + 1, blur=6.5)

    phase = (xx * num_ribs) % 1.0
    crest = np.where(phase < 0.52, np.sin(phase / 0.52 * np.pi), 0.16 * np.sin((phase - 0.52) / 0.48 * np.pi))
    course = (yy * num_courses) % 1.0
    lap = (course > 0.87).astype(np.float32)

    ht = 0.34 + crest * 0.44 + (1.0 - course) * 0.22 + (n_f - 0.5) * 0.04
    rr = 194 + crest * 32 + (n_v - 0.5) * 20 + (n_f - 0.5) * 14 - lap * 44
    gg = 88 + crest * 24 + (n_v - 0.5) * 14 + (n_f - 0.5) * 10 - lap * 28
    bb = 42 + crest * 12 + (n_v - 0.5) * 10 + (n_f - 0.5) * 8 - lap * 16

    rgb = np.stack([np.clip(rr, 0, 255), np.clip(gg, 0, 255), np.clip(bb, 0, 255)], axis=-1).astype(np.uint8)
    coat = np.full((h, w), 34, dtype=np.uint8)
    gloss = np.clip(84 + crest * 22, 62, 118).astype(np.uint8)
    return rgb, ht, coat, gloss


def make_minnan_red_brick(h: int, w: int, seed: int = 301, row_h: int = 16, col_w: int = 44):
    """Authentic warm Minnan terracotta red-brick masonry with crisp lime-mortar joints."""
    n_f = make_noise(h, w, seed=seed, blur=0.8)
    n_m = make_noise(h, w, seed=seed + 1, blur=3.5)
    r = 166 + (n_f - 0.5) * 20 + (n_m - 0.5) * 16
    g = 68 + (n_f - 0.5) * 12 + (n_m - 0.5) * 10
    b = 46 + (n_f - 0.5) * 10 + (n_m - 0.5) * 8
    ht = 0.65 + (n_f - 0.5) * 0.08

    rng = np.random.default_rng(seed + 50)
    for row in range((h + row_h - 1) // row_h):
        y0 = row * row_h
        y1 = min(h, y0 + row_h)
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, w // col_w + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(w, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            dt = rng.uniform(-14.0, 12.0)
            r[y0:y1, x0:x1] += dt
            g[y0:y1, x0:x1] += dt * 0.55
            b[y0:y1, x0:x1] += dt * 0.40
            if x0 > 0:
                r[y0:y1, x0:min(w, x0 + 3)] = 196
                g[y0:y1, x0:min(w, x0 + 3)] = 186
                b[y0:y1, x0:min(w, x0 + 3)] = 168
                ht[y0:y1, x0:min(w, x0 + 3)] = 0.22
        r[y0:min(h, y0 + 3), :] = 194
        g[y0:min(h, y0 + 3), :] = 184
        b[y0:min(h, y0 + 3), :] = 166
        ht[y0:min(h, y0 + 3), :] = 0.20

    rgb = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def make_crimson_shutter(h: int = 512, w: int = 256, seed: int = 41):
    """Deep jujube-crimson louvered wooden shutter with slats & transom."""
    n_wd = make_noise(h, w, seed=seed, blur=1.0)
    sy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    sx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    slat = (sy * 42.0) % 1.0
    in_frame = (
        (sx < 0.08) | (sx > 0.92) | (sy < 0.05) | (sy > 0.95)
        | ((sx > 0.47) & (sx < 0.53)) | ((sy > 0.48) & (sy < 0.53))
    )
    # Upper white-framed glass transom strip (top 18% of shutter panel!)
    is_transom_glass = (sy > 0.06) & (sy < 0.20) & (sx > 0.10) & (sx < 0.90) & ~((sx > 0.34) & (sx < 0.38)) & ~((sx > 0.62) & (sx < 0.66))
    is_transom_mull = (sy >= 0.05) & (sy <= 0.22) & ~is_transom_glass & (sx >= 0.08) & (sx <= 0.92)

    shade = np.where(in_frame, 1.0, 0.70 + 0.36 * slat)
    rr = 148 * shade + (n_wd - 0.5) * 10
    gg = 44 * shade + (n_wd - 0.5) * 6
    bb = 36 * shade + (n_wd - 0.5) * 6

    rr = np.where(is_transom_mull, 224, rr)
    gg = np.where(is_transom_mull, 220, gg)
    bb = np.where(is_transom_mull, 210, bb)
    rr = np.where(is_transom_glass, 68, rr)
    gg = np.where(is_transom_glass, 80, gg)
    bb = np.where(is_transom_glass, 92, bb)

    ht = np.where(in_frame | is_transom_mull, 0.78, np.where(is_transom_glass, 0.25, 0.30 + 0.40 * slat))
    rgb = np.stack([np.clip(rr, 0, 255), np.clip(gg, 0, 255), np.clip(bb, 0, 255)], axis=-1).astype(np.uint8)
    return rgb, ht


def save_5maps(asset_name: str, base: np.ndarray, height: np.ndarray, metal: np.ndarray,
               coat: np.ndarray, gloss: np.ndarray, snow_rm: np.ndarray, emis: np.ndarray):
    assert base.shape == (SIZE, SIZE, 4)
    assert int(emis.max()) == 0, f"{asset_name}: Emissive MUST be pure black (0), got {emis.max()}"

    out_dir = PROJ_ROOT / asset_name
    bak_dir = BACKUP_ROOT / asset_name
    out_dir.mkdir(parents=True, exist_ok=True)
    bak_dir.mkdir(parents=True, exist_ok=True)

    normal_rgb = height_to_opengl_normal(height, strength=4.2)

    mask_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask_rgba[:, :, 0] = metal
    mask_rgba[:, :, 1] = coat
    mask_rgba[:, :, 2] = 0        # STRICT CS2 SPEC: B channel == 0!
    mask_rgba[:, :, 3] = gloss

    ctrl_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl_rgba[:, :, 3] = snow_rm  # 255 = No Snow

    assert int(mask_rgba[:, :, 2].max()) == 0

    outputs = {
        f"{asset_name}_BaseColor.png": Image.fromarray(base, mode="RGBA"),
        f"{asset_name}_Normal.png": Image.fromarray(normal_rgb, mode="RGB"),
        f"{asset_name}_MaskMap.png": Image.fromarray(mask_rgba, mode="RGBA"),
        f"{asset_name}_ControlMask.png": Image.fromarray(ctrl_rgba, mode="RGBA"),
        f"{asset_name}_Emissive.png": Image.fromarray(emis, mode="RGB"),
    }

    print(f"\n[SAVING 2K CS2 PBR SET] {asset_name}")
    for fname, img in outputs.items():
        p_out = out_dir / fname
        p_bak = bak_dir / fname
        img.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [OK] {fname:36s} {img.size[0]}x{img.size[1]} {img.mode:4s} ({p_out.stat().st_size // 1024:4d} KB)")


# =============================================================================
# ASSET 1: XMUJiannanComplex (建南大会堂) 2048x2048 PBR Atlas
# =============================================================================
def build_jiannan_complex_textures():
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.5, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 52, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)  # Pure black!

    # 1. GRANITE_WALL: px [0:1024], py [0:1024]
    rgb_gw, ht_gw, gl_gw = make_fujian_granite_wall(1024, 1024, seed=11, warm_bias=(204.0, 195.0, 174.0), row_h=48, col_w=112)
    base[0:1024, 0:1024, :3] = rgb_gw
    height[0:1024, 0:1024] = ht_gw
    gloss[0:1024, 0:1024] = gl_gw

    # 2. ROOF_EMERALD_GLAZED: px [1024:2048], py [0:512]
    # Emerald-green glazed cylindrical barrel tiles interleaved with warm terracotta-red pan tile valleys
    # (Calibrated directly from Jiannan photo 05 & 07 + harmonized with M1 XMUQunxianHall!)
    w2, h2 = 1024, 512
    xx2 = np.linspace(0, 1, w2, dtype=np.float32)[None, :]
    yy2 = np.linspace(0, 1, h2, dtype=np.float32)[:, None]
    n_rc = make_noise(h2, w2, seed=21, blur=1.0)
    phase2 = (xx2 * 56.0) % 1.0
    is_barrel = phase2 < 0.64  # Lush emerald cylindrical barrel + visible warm terracotta-red pan ribs (photo 05!)
    barrel_arc = np.where(is_barrel, np.sin(np.clip(phase2 / 0.64, 0, 1) * np.pi), 0.0)
    pan_arc = np.where(~is_barrel, -0.35 * np.sin(np.clip((phase2 - 0.64) / 0.36, 0, 1) * np.pi), 0.0)
    course2 = (yy2 * 22.0) % 1.0
    h_rc = 0.40 + barrel_arc * 0.44 + pan_arc * 0.16 + (1.0 - course2) * 0.18 + (n_rc - 0.5) * 0.04

    rrc = np.where(is_barrel, 36 + barrel_arc * 24, 146 + pan_arc * 18) + (n_rc - 0.5) * 14 - (course2 > 0.90) * 24
    ggc = np.where(is_barrel, 118 + barrel_arc * 40, 68 + pan_arc * 12) + (n_rc - 0.5) * 14 - (course2 > 0.90) * 24
    bbc = np.where(is_barrel, 94 + barrel_arc * 28, 48 + pan_arc * 10) + (n_rc - 0.5) * 12 - (course2 > 0.90) * 18

    # Glazed emerald/ochre drip-tile eave border along bottom
    eave2 = yy2 > 0.90
    rrc = np.where(eave2, 184 + barrel_arc * 20, rrc)
    ggc = np.where(eave2, 138 + barrel_arc * 16, ggc)
    bbc = np.where(eave2, 54 + barrel_arc * 10, bbc)

    base[0:512, 1024:2048, 0] = np.clip(rrc, 0, 255).astype(np.uint8)
    base[0:512, 1024:2048, 1] = np.clip(ggc, 0, 255).astype(np.uint8)
    base[0:512, 1024:2048, 2] = np.clip(bbc, 0, 255).astype(np.uint8)
    height[0:512, 1024:2048] = h_rc
    coat[0:512, 1024:2048] = np.where(is_barrel, 155, 38).astype(np.uint8)
    gloss[0:512, 1024:2048] = np.where(is_barrel, 166, 84).astype(np.uint8)

    # 3. ROOF_TERRA_NAVE: px [1024:2048], py [512:1024]
    rgb_tn, ht_tn, ct_tn, gl_tn = make_terracotta_tile_roof(512, 1024, seed=205, num_ribs=72.0, num_courses=24.0)
    base[512:1024, 1024:2048, :3] = rgb_tn
    height[512:1024, 1024:2048] = ht_tn
    coat[512:1024, 1024:2048] = ct_tn
    gloss[512:1024, 1024:2048] = gl_tn

    # 4. GRANITE_TRIM: px [0:512], py [1024:1536]
    n_tr = make_noise(512, 512, seed=31, blur=1.0)
    base[1024:1536, 0:512, 0] = np.clip(212 + (n_tr - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(206 + (n_tr - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(188 + (n_tr - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = 0.56 + (n_tr - 0.5) * 0.04
    gloss[1024:1536, 0:512] = 68

    # 5. RED_BRICK_GABLE: px [512:768], py [1024:1536]
    rgb_rb, ht_rb = make_minnan_red_brick(512, 256, seed=310, row_h=16, col_w=42)
    base[1024:1536, 512:768, :3] = rgb_rb
    height[1024:1536, 512:768] = ht_rb
    gloss[1024:1536, 512:768] = 56
    snow_rm[1024:1536, 512:768] = 255

    # 6. CRIMSON_SHUTTER: px [768:1024], py [1024:1536]
    rgb_cs, ht_cs = make_crimson_shutter(512, 256, seed=41)
    base[1024:1536, 768:1024, :3] = rgb_cs
    height[1024:1536, 768:1024] = ht_cs
    gloss[1024:1536, 768:1024] = 94
    snow_rm[1024:1536, 768:1024] = 255

    # 7. CRIMSON_EAVE_WOOD: px [1024:1280], py [1024:1536]
    # Deep lacquer crimson rafters & eave timber boards (photo 06 & 08)
    n_ew = make_noise(512, 256, seed=45, blur=1.0)
    rx = np.linspace(0, 1, 256, dtype=np.float32)[None, :]
    rafter = ((rx * 20.0) % 1.0) < 0.42
    base[1024:1536, 1024:1280, 0] = np.clip(np.where(rafter, 134, 92) + (n_ew - 0.5) * 12, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:1280, 1] = np.clip(np.where(rafter, 36, 24) + (n_ew - 0.5) * 6, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:1280, 2] = np.clip(np.where(rafter, 32, 22) + (n_ew - 0.5) * 6, 0, 255).astype(np.uint8)
    height[1024:1536, 1024:1280] = np.where(rafter, 0.72, 0.30)
    gloss[1024:1536, 1024:1280] = 86
    snow_rm[1024:1536, 1024:1280] = 255

    # 8. COBALT_COFFER: px [1280:1536], py [1024:1536]
    # Cobalt-blue painted coffered 3F loggia ceiling & frieze beam (photo 02 & 06)
    img_cc = Image.new("RGB", (256, 512), (40, 88, 138))
    dcc = ImageDraw.Draw(img_cc)
    ht_cc = np.full((512, 256), 0.72, dtype=np.float32)
    for row in range(8):
        for col in range(4):
            x0, y0 = col * 64 + 8, row * 64 + 8
            x1, y1 = (col + 1) * 64 - 8, (row + 1) * 64 - 8
            dcc.rectangle([x0, y0, x1, y1], fill=(28, 66, 108), outline=(74, 128, 178), width=3)
            ht_cc[y0:y1, x0:x1] = 0.32
    base[1024:1536, 1280:1536, :3] = np.array(img_cc, dtype=np.uint8)
    height[1024:1536, 1280:1536] = ht_cc
    gloss[1024:1536, 1280:1536] = 88
    snow_rm[1024:1536, 1280:1536] = 255

    # 9. CLERESTORY_GALLERY: px [1536:2048], py [1024:1536]
    # White-framed multi-pane basilica clerestory & 3F French gallery windows (photo 01 & 10)
    img_cl = Image.new("RGB", (512, 512), (218, 214, 202))
    dcl = ImageDraw.Draw(img_cl)
    ht_cl = np.full((512, 512), 0.72, dtype=np.float32)
    for col in range(8):
        x0 = col * 64 + 6
        x1 = (col + 1) * 64 - 6
        # Deep crimson interior shutter backing behind crisp white muntin grid (photo 10!)
        dcl.rectangle([x0, 28, x1, 484], fill=(124, 34, 30), outline=(228, 224, 214), width=5)
        ht_cl[28:484, x0:x1] = 0.28
        # Horizontal white muntins
        for ry in (142, 256, 370):
            dcl.line([x0, ry, x1, ry], fill=(230, 226, 216), width=5)
            ht_cl[ry - 2:ry + 3, x0:x1] = 0.72
        # Vertical center muntin
        xm = (x0 + x1) // 2
        dcl.line([xm, 28, xm, 484], fill=(230, 226, 216), width=5)
        ht_cl[28:484, xm - 2:xm + 3] = 0.72
    base[1024:1536, 1536:2048, :3] = np.array(img_cl, dtype=np.uint8)
    height[1024:1536, 1536:2048] = ht_cl
    gloss[1024:1536, 1536:2048] = 110
    snow_rm[1024:1536, 1536:2048] = 255

    # 10-13. ORNAMENT QUADRANT: px [0:1024], py [1536:2048]
    img_orn = Image.new("RGB", (1024, 512), (220, 224, 228))
    dorn = ImageDraw.Draw(img_orn)
    ht_orn = np.full((512, 1024), 0.55, dtype=np.float32)

    # 10. RIDGE_SWALLOWTAIL [0:512, 0:256]: Polychrome cobalt/white/gold/vermilion Minnan ridge
    dorn.rectangle([0, 0, 512, 256], fill=(232, 236, 240))
    dorn.rectangle([0, 38, 512, 118], fill=(38, 92, 178))       # Cobalt glaze frieze
    dorn.rectangle([0, 118, 512, 150], fill=(218, 178, 76))     # Gold decorative fillet
    dorn.rectangle([0, 150, 512, 202], fill=(168, 50, 44))      # Vermilion lower skirt
    dorn.rectangle([0, 202, 512, 256], fill=(222, 224, 226))
    for x in range(18, 512, 34):
        dorn.ellipse([x - 9, 62, x + 9, 94], fill=(234, 240, 246), outline=(218, 178, 76), width=2)

    # 11. LANTERN_POLYCHROME [512:1024, 0:256]: Hanging palace lantern from photo 08!
    dorn.rectangle([512, 0, 1024, 256], fill=(232, 168, 32))    # Imperial warm yellow-gold lantern body
    dorn.rectangle([512, 0, 1024, 48], fill=(154, 40, 34))      # Upper crimson bracket neck
    dorn.rectangle([512, 48, 1024, 84], fill=(42, 126, 94))     # Jade-green lotus collar
    dorn.rectangle([512, 124, 1024, 154], fill=(36, 86, 172))   # Cobalt-blue cloud band
    dorn.rectangle([512, 212, 1024, 256], fill=(216, 62, 48))   # Vermilion red tassels & lotus tip
    for x in range(536, 1024, 48):
        dorn.rounded_rectangle([x - 14, 156, x + 14, 210], radius=6, fill=(224, 68, 54), outline=(238, 198, 74), width=3)
        dorn.ellipse([x - 10, 90, x + 10, 120], fill=(240, 232, 206), outline=(168, 48, 42), width=2)

    # 12. GABLE_ORNAMENT [0:512, 256:512]: Polychrome 山花 gable crest on warm red-brick background (photo 07)
    dorn.rectangle([0, 256, 512, 512], fill=(164, 64, 44))
    cxo = 256
    dorn.polygon([(cxo, 268), (cxo - 200, 476), (cxo + 200, 476)], fill=(230, 238, 244), outline=(42, 98, 178))
    dorn.polygon([(cxo, 294), (cxo - 146, 448), (cxo + 146, 448)], fill=(48, 118, 192))
    dorn.ellipse([cxo - 74, 330, cxo + 74, 424], fill=(226, 134, 124), outline=(238, 242, 246), width=6)
    dorn.ellipse([cxo - 30, 356, cxo + 30, 398], fill=(232, 190, 74))

    # 13. BALUSTER_GREEN [512:1024, 256:512]: Emerald-jade glazed bottle balusters (photo 03, 07, 12)
    dorn.rectangle([512, 256, 1024, 512], fill=(42, 48, 46))    # Dark shadow backdrop between balusters
    dorn.rectangle([512, 256, 1024, 304], fill=(210, 204, 186)) # Pale granite top handrail
    dorn.rectangle([512, 462, 1024, 512], fill=(202, 196, 178)) # Pale granite bottom sill rail
    for bx in range(544, 1024, 48):
        # Bottle-shaped emerald-glazed ceramic baluster
        dorn.rounded_rectangle([bx - 13, 304, bx + 13, 462], radius=8, fill=(38, 124, 96), outline=(72, 162, 128), width=2)
        dorn.ellipse([bx - 16, 366, bx + 16, 434], fill=(46, 140, 108), outline=(28, 88, 68), width=2)
        ht_orn[304:462, bx - 14:bx + 14] = 0.78
    ht_orn[256:304, 512:1024] = 0.82
    ht_orn[462:512, 512:1024] = 0.82

    base[1536:2048, 0:1024, :3] = np.array(img_orn, dtype=np.uint8)
    height[1536:2048, 0:1024] = ht_orn
    coat[1536:2048, 0:1024] = 135
    gloss[1536:2048, 0:1024] = 152
    snow_rm[1536:2048, 0:1024] = 220

    # 14. PLAQUE_JIANNAN: px [1024:1792], py [1536:1792] (768x256 ultra-crisp!)
    # Authentic carved stone tablet: "堂 會 大 南 建" (R->L traditional calligraphy, photo 06!)
    img_pq = Image.new("RGB", (768, 256), (204, 198, 182))
    dpq = ImageDraw.Draw(img_pq)
    dpq.rectangle([0, 0, 768, 256], fill=(206, 200, 184))
    dpq.rectangle([14, 16, 754, 240], fill=(182, 178, 164), outline=(108, 104, 94), width=8)
    dpq.rectangle([28, 30, 740, 226], outline=(146, 142, 128), width=3)

    font_jn = load_font([
        r"C:\Windows\Fonts\STKAITI.TTF",
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\STSONG.TTF",
    ], 124)

    # Space 5 characters evenly right-to-left: 建(R) 南 大 會 堂(L) -> drawn left-to-right as 堂 會 大 南 建
    chars_jn = ["堂", "會", "大", "南", "建"]
    xs_jn = [104, 244, 384, 524, 664]
    ht_pq = np.full((256, 768), 0.56, dtype=np.float32)
    mask_txt = Image.new("L", (768, 256), 0)
    dmt = ImageDraw.Draw(mask_txt)
    for ch, cx_ch in zip(chars_jn, xs_jn):
        # Engraved subtle shadow + crisp dark antique bronze-slate ink fill for razor-sharp readability!
        draw_centered_text(dpq, ch, cx_ch + 3, 132, font_jn, fill=(224, 220, 206))
        draw_centered_text(dpq, ch, cx_ch, 128, font_jn, fill=(58, 56, 48), stroke_width=2, stroke_fill=(44, 42, 36))
        draw_centered_text(dmt, ch, cx_ch, 128, font_jn, fill=255)
    ht_pq = np.where(np.array(mask_txt) > 128, 0.28, ht_pq)

    base[1536:1792, 1024:1792, :3] = np.array(img_pq, dtype=np.uint8)
    height[1536:1792, 1024:1792] = ht_pq
    gloss[1536:1792, 1024:1792] = 66
    snow_rm[1536:1792, 1024:1792] = 255

    # 15. ROSETTE_WINDOW: px [1792:2048], py [1536:1792] (portico circular stone window, photo 01 & 09)
    img_ros = Image.new("RGB", (256, 256), (196, 190, 174))
    dros = ImageDraw.Draw(img_ros)
    dros.polygon([(128, 8), (248, 128), (128, 248), (8, 128)], fill=(156, 150, 136), outline=(112, 106, 94))
    dros.ellipse([36, 36, 220, 220], fill=(42, 48, 54), outline=(194, 188, 170), width=14)
    dros.ellipse([68, 68, 188, 188], fill=(32, 38, 44), outline=(146, 140, 128), width=6)
    dros.line([128, 44, 128, 212], fill=(168, 162, 148), width=5)
    dros.line([44, 128, 212, 128], fill=(168, 162, 148), width=5)
    base[1536:1792, 1792:2048, :3] = np.array(img_ros, dtype=np.uint8)
    gloss[1536:1792, 1792:2048] = 95
    snow_rm[1536:1792, 1792:2048] = 255

    # 16. GRANITE_PLINTH: px [1024:1536], py [1792:2048] (heavy dressed stone steps & plinth)
    rgb_pl, ht_pl, gl_pl = make_fujian_granite_wall(256, 512, seed=91, warm_bias=(184.0, 178.0, 162.0), row_h=64, col_w=128)
    base[1792:2048, 1024:1536, :3] = rgb_pl
    height[1792:2048, 1024:1536] = ht_pl
    gloss[1792:2048, 1024:1536] = gl_pl

    # 17. DARK_DOOR_IRON: px [1536:1792], py [1792:2048] (deep indigo arched auditorium doors, photo 01)
    img_dr = Image.new("RGB", (256, 256), (26, 36, 52))
    ddr = ImageDraw.Draw(img_dr)
    for col in (0, 1):
        x0 = col * 128 + 14
        x1 = (col + 1) * 128 - 14
        ddr.rectangle([x0, 18, x1, 118], fill=(22, 30, 44), outline=(56, 68, 86), width=5)
        ddr.rectangle([x0, 136, x1, 238], fill=(22, 30, 44), outline=(56, 68, 86), width=5)
    base[1792:2048, 1536:1792, :3] = np.array(img_dr, dtype=np.uint8)
    metal[1792:2048, 1536:1792] = 70
    gloss[1792:2048, 1536:1792] = 115
    snow_rm[1792:2048, 1536:1792] = 255

    # 18. SHADED_ARCADE: px [1792:2048], py [1792:2048]
    ns = make_noise(256, 256, seed=82, blur=1.5)
    base[1792:2048, 1792:2048, 0] = np.clip(168 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 1792:2048, 1] = np.clip(162 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 1792:2048, 2] = np.clip(146 + (ns - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1792:2048, 1792:2048] = 0.48 + (ns - 0.5) * 0.04
    snow_rm[1792:2048, 1792:2048] = 255

    save_5maps("XMUJiannanComplex", base, height, metal, coat, gloss, snow_rm, emis)


# =============================================================================
# ASSET 2: XMUJiannanWings (成义楼 + 南安楼 + 南光楼) 2048x2048 PBR Atlas
# =============================================================================
def build_jiannan_wings_textures():
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.5, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 52, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)  # Pure black!

    # 1. GRANITE_WALL: px [0:1024], py [0:1024]
    # Crisp Fujian dressed pale warm granite blocks (verified from 南光楼_06 & 成义楼_02!)
    rgb_gw, ht_gw, gl_gw = make_fujian_granite_wall(1024, 1024, seed=211, warm_bias=(200.0, 194.0, 175.0), row_h=44, col_w=104)
    base[0:1024, 0:1024, :3] = rgb_gw
    height[0:1024, 0:1024] = ht_gw
    gloss[0:1024, 0:1024] = gl_gw

    # 2. ROOF_TERRA_RED: px [1024:2048], py [0:768]
    # Warm bright Minnan terracotta-orange pitched roof tiles (verified from 楼群_01 & 南光楼_04!)
    rgb_tr, ht_tr, ct_tr, gl_tr = make_terracotta_tile_roof(768, 1024, seed=225, num_ribs=72.0, num_courses=32.0)
    base[0:768, 1024:2048, :3] = rgb_tr
    height[0:768, 1024:2048] = ht_tr
    coat[0:768, 1024:2048] = ct_tr
    gloss[0:768, 1024:2048] = gl_tr

    # 3. RED_BRICK_QUOIN: px [1024:1536], py [768:1536] (512x768)
    # ICONIC Jiageng serrated red-brick & grey-granite interlocked corner quoins (photo 南光楼与成义楼_07!)
    rgb_q, ht_q = make_minnan_red_brick(768, 512, seed=321, row_h=16, col_w=48)
    n_st = make_noise(768, 512, seed=322, blur=1.0)
    # Alternate horizontal courses of rusticated grey-buff granite teeth interlocking from both sides!
    tooth_h = 48  # 16 courses vertically
    for idx in range(768 // tooth_h):
        y0 = idx * tooth_h + 3
        y1 = min(768, (idx + 1) * tooth_h - 3)
        # Left & right granite tooth widths alternate long/short (authentic brick-stone toothed quoin!)
        if idx % 2 == 0:
            l_w, r_w = 185, 115
        else:
            l_w, r_w = 115, 185
        for x0, x1 in ((0, l_w), (512 - r_w, 512)):
            # Textured pale-grey rusticated granite quoin block
            blk_n = n_st[y0:y1, x0:x1]
            rgb_q[y0:y1, x0:x1, 0] = np.clip(174 + (blk_n - 0.5) * 28, 0, 255).astype(np.uint8)
            rgb_q[y0:y1, x0:x1, 1] = np.clip(172 + (blk_n - 0.5) * 26, 0, 255).astype(np.uint8)
            rgb_q[y0:y1, x0:x1, 2] = np.clip(158 + (blk_n - 0.5) * 24, 0, 255).astype(np.uint8)
            # Dark shadow bevel on edges of granite tooth
            rgb_q[y0:y0 + 4, x0:x1] = np.clip(rgb_q[y0:y0 + 4, x0:x1].astype(np.int16) - 34, 0, 255).astype(np.uint8)
            rgb_q[y1 - 4:y1, x0:x1] = np.clip(rgb_q[y1 - 4:y1, x0:x1].astype(np.int16) - 38, 0, 255).astype(np.uint8)
            ht_q[y0:y1, x0:x1] = 0.86 + (blk_n - 0.5) * 0.12
    base[768:1536, 1024:1536, :3] = rgb_q
    height[768:1536, 1024:1536] = ht_q
    gloss[768:1536, 1024:1536] = 54

    # 4. RED_BRICK_MASONRY: px [1536:2048], py [768:1536] (512x768)
    # Warm Minnan red-brick masonry for red-brick spandrel bands & wall inlays
    rgb_bm, ht_bm = make_minnan_red_brick(768, 512, seed=335, row_h=18, col_w=48)
    base[768:1536, 1536:2048, :3] = rgb_bm
    height[768:1536, 1536:2048] = ht_bm
    gloss[768:1536, 1536:2048] = 56

    # 5. GRANITE_TRIM: px [0:512], py [1024:1536]
    n_tr = make_noise(512, 512, seed=231, blur=1.0)
    base[1024:1536, 0:512, 0] = np.clip(208 + (n_tr - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(202 + (n_tr - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(184 + (n_tr - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = 0.56 + (n_tr - 0.5) * 0.04
    gloss[1024:1536, 0:512] = 66

    # 6. CRIMSON_SHUTTER: px [512:768], py [1024:1536]
    rgb_cs, ht_cs = make_crimson_shutter(512, 256, seed=241)
    base[1024:1536, 512:768, :3] = rgb_cs
    height[1024:1536, 512:768] = ht_cs
    gloss[1024:1536, 512:768] = 92
    snow_rm[1024:1536, 512:768] = 255

    # 7. CRIMSON_ARCH_SHUTTER: px [768:1024], py [1024:1536] (256x512)
    # Arched 3F crimson louvered window with semicircular white fanlight transom & stone archivolt (photo 南光楼_06!)
    img_as = Image.new("RGB", (256, 512), (198, 192, 174))
    das = ImageDraw.Draw(img_as)
    # Outer granite archivolt arch
    das.pieslice([8, 12, 248, 252], start=180, end=360, fill=(166, 162, 146), outline=(112, 108, 96), width=5)
    das.rectangle([8, 132, 248, 504], fill=(166, 162, 146), outline=(112, 108, 96), width=5)
    # Recessed arch window fanlight (dark glass with radial white wooden mullions)
    das.pieslice([26, 30, 230, 234], start=180, end=360, fill=(56, 68, 82), outline=(228, 224, 214), width=5)
    for ang in (210, 240, 270, 300, 330):
        rad = np.radians(ang)
        das.line([128, 132, 128 + 100 * np.cos(rad), 132 + 100 * np.sin(rad)], fill=(228, 224, 214), width=4)
    das.line([26, 132, 230, 132], fill=(228, 224, 214), width=6)
    # Lower double crimson louvered shutters
    das.rectangle([26, 136, 230, 492], fill=(144, 44, 36), outline=(92, 26, 22), width=4)
    das.line([128, 136, 128, 492], fill=(92, 26, 22), width=6)
    for y_sl in range(152, 484, 12):
        das.line([36, y_sl, 120, y_sl], fill=(102, 28, 24), width=4)
        das.line([136, y_sl, 220, y_sl], fill=(102, 28, 24), width=4)
    base[1024:1536, 768:1024, :3] = np.array(img_as, dtype=np.uint8)
    height[1024:1536, 768:1024] = 0.52
    gloss[1024:1536, 768:1024] = 94
    snow_rm[1024:1536, 768:1024] = 255

    # 8. RIDGE_CAP_STONE: px [0:512], py [1536:1792]
    n_rcp = make_noise(256, 512, seed=251, blur=1.2)
    base[1536:1792, 0:512, 0] = np.clip(186 + (n_rcp - 0.5) * 16, 0, 255).astype(np.uint8)
    base[1536:1792, 0:512, 1] = np.clip(180 + (n_rcp - 0.5) * 16, 0, 255).astype(np.uint8)
    base[1536:1792, 0:512, 2] = np.clip(166 + (n_rcp - 0.5) * 14, 0, 255).astype(np.uint8)
    height[1536:1792, 0:512] = 0.65 + (n_rcp - 0.5) * 0.06
    gloss[1536:1792, 0:512] = 58

    # 9. SHADED_ARCADE: px [0:512], py [1792:2048]
    ns = make_noise(256, 512, seed=261, blur=1.5)
    base[1792:2048, 0:512, 0] = np.clip(154 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 0:512, 1] = np.clip(148 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 0:512, 2] = np.clip(134 + (ns - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1792:2048, 0:512] = 0.48 + (ns - 0.5) * 0.04
    snow_rm[1792:2048, 0:512] = 255

    # 10, 11, 12. THREE AUTHENTIC STONE NAME PLAQUES:
    #   PLAQUE_CHENGYI  px [512:1024],  py [1536:1792] -> "義 成" (R->L: 成義, photo 成义楼_02)
    #   PLAQUE_NANAN    px [1024:1536], py [1536:1792] -> "安 南" (R->L: 南安, photo 南安楼_03)
    #   PLAQUE_NANGUANG px [1536:2048], py [1536:1792] -> "光 南" (R->L: 南光, photo 南光楼与成义楼_07!)
    font_w = load_font([
        r"C:\Windows\Fonts\STKAITI.TTF",
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\STSONG.TTF",
    ], 150)

    plaques = [
        (512,  "義", "成"),
        (1024, "安", "南"),
        (1536, "光", "南"),
    ]
    for x0_px, ch_left, ch_right in plaques:
        img_p = Image.new("RGB", (512, 256), (194, 190, 172))
        dp = ImageDraw.Draw(img_p)
        # Outer sage-grey molded stone border matching photo 南光楼与成义楼_07!
        dp.rectangle([0, 0, 512, 256], fill=(138, 138, 120))
        dp.rectangle([16, 16, 496, 240], fill=(116, 116, 102), outline=(88, 88, 76), width=6)
        dp.rectangle([28, 28, 484, 228], fill=(130, 130, 114), outline=(172, 170, 154), width=3)

        # Crisp gilded cream-gold calligraphy (high contrast against sage-grey recessed tablet!)
        for cx_c, ch in ((158, ch_left), (354, ch_right)):
            draw_centered_text(dp, ch, cx_c + 3, 132, font_w, fill=(52, 50, 42))
            draw_centered_text(dp, ch, cx_c, 128, font_w, fill=(238, 222, 148), stroke_width=2, stroke_fill=(196, 174, 88))

        base[1536:1792, x0_px:x0_px + 512, :3] = np.array(img_p, dtype=np.uint8)
        height[1536:1792, x0_px:x0_px + 512] = 0.62
        gloss[1536:1792, x0_px:x0_px + 512] = 78
        snow_rm[1536:1792, x0_px:x0_px + 512] = 255

    # 13. GABLE_ATTIC_LOUVER: px [512:1024], py [1792:2048] (semicircular crimson gable vent, photo 07)
    img_av = Image.new("RGB", (512, 256), (198, 192, 174))
    dav = ImageDraw.Draw(img_av)
    dav.pieslice([64, 18, 448, 402], start=180, end=360, fill=(144, 142, 126), outline=(92, 90, 80), width=6)
    dav.pieslice([98, 52, 414, 368], start=180, end=360, fill=(148, 44, 36), outline=(88, 24, 20), width=4)
    cy_av, rad_av = 210.0, 152.0
    for y_sl in range(68, 208, 14):
        dy_av = cy_av - y_sl
        if dy_av < rad_av - 6:
            hw_av = int(np.sqrt(max(0.0, (rad_av - 4) ** 2 - dy_av ** 2)))
            dav.line([256 - hw_av, y_sl, 256 + hw_av, y_sl], fill=(98, 28, 24), width=5)
    dav.rectangle([48, 210, 464, 236], fill=(156, 152, 136), outline=(96, 92, 82), width=4)
    base[1792:2048, 512:1024, :3] = np.array(img_av, dtype=np.uint8)
    height[1792:2048, 512:1024] = 0.56
    snow_rm[1792:2048, 512:1024] = 255

    # 14. GABLE_OCULUS: px [1024:1536], py [1792:2048] (circular stone oculus window on side gables)
    img_oc = Image.new("RGB", (512, 256), (198, 192, 174))
    doc = ImageDraw.Draw(img_oc)
    doc.ellipse([148, 18, 364, 234], fill=(152, 148, 134), outline=(96, 92, 82), width=8)
    doc.ellipse([178, 48, 334, 204], fill=(42, 48, 56), outline=(222, 218, 206), width=6)
    doc.line([256, 52, 256, 200], fill=(222, 218, 206), width=5)
    doc.line([182, 126, 330, 126], fill=(222, 218, 206), width=5)
    base[1792:2048, 1024:1536, :3] = np.array(img_oc, dtype=np.uint8)
    height[1792:2048, 1024:1536] = 0.54
    snow_rm[1792:2048, 1024:1536] = 255

    # 15. DARK_DOOR_IRON: px [1536:2048], py [1792:2048]
    img_dd = Image.new("RGB", (512, 256), (34, 30, 28))
    ddd = ImageDraw.Draw(img_dd)
    for c in range(4):
        x0, x1 = c * 128 + 14, (c + 1) * 128 - 14
        ddd.rectangle([x0, 20, x1, 236], fill=(28, 24, 22), outline=(66, 56, 48), width=5)
    base[1792:2048, 1536:2048, :3] = np.array(img_dd, dtype=np.uint8)
    metal[1792:2048, 1536:2048] = 60
    gloss[1792:2048, 1536:2048] = 104
    snow_rm[1792:2048, 1536:2048] = 255

    save_5maps("XMUJiannanWings", base, height, metal, coat, gloss, snow_rm, emis)


def main():
    build_jiannan_complex_textures()
    build_jiannan_wings_textures()
    print("\n[ALL DONE] Generated both 2K 5-map CS2 PBR sets for Phase 6B Upgrade 5!")


if __name__ == "__main__":
    main()
