"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlas for M1 XMUQunxianHall
=================================================================
Faithfully recreates the current (post-restoration) material palette of Xiamen
University's Qunxian Hall verified from 21 curated real-world photographs:
  - Pale warm cream-white dressed granite ashlar masonry + smooth classical trim
  - Emerald-green glazed cylindrical tiles alternating with warm terracotta pan
    tiles on the central double-eave roof, and lush emerald-green wing roofs
  - Jujube/vermilion crimson wooden louvered shutters, eaves, clerestory & gables
  - Cobalt-blue/white swallowtail ridge borders, polychrome dragon corner scrolls,
    hanging lotus lantern brackets, and blue-white gable pendant
  - Crisp KaiTi stone plaque ("賢 群") & circular central medallion
  - Terracotta square tiles for the North flat-roof annex + snow-masked shaded arcades
  - Strict pure-black _Emissive (max == 0) per CS2 v1.7.0f1 Static Object law; night windows use native _Win.fbx!

Outputs (both to 04_ProjectFiles/XMUQunxianHall and backup in 03_Texture_Sources):
  XMUQunxianHall_BaseColor.png   (RGBA, Opacity in A)
  XMUQunxianHall_Normal.png      (RGB, OpenGL +Y)
  XMUQunxianHall_MaskMap.png     (R=Metallic, G=Coat, B=0, A=Glossiness)
  XMUQunxianHall_ControlMask.png (RGB=ColorMask=0, A=SnowRemove: 255=No Snow)
  XMUQunxianHall_Emissive.png    (RGB, Pure Black max==0; night light via _Win.fbx)
"""

import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ASSET_NAME = "XMUQunxianHall"
SIZE = 2048

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME)
SRC_BACKUP_DIR = os.path.join(PROJECT_ROOT, "03_Texture_Sources", "M1_QunxianHall")


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 3.0) -> np.ndarray:
    """Convert float32 height map [0..1] to OpenGL (+Y up) RGB uint8 normal map."""
    # Central differences; note image Y grows downward while OpenGL +Y points upward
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
    if blur > 0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(blur))
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def load_font(candidates: list[str], size: int):
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def build_textures():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(SRC_BACKUP_DIR, exist_ok=True)

    # Master arrays (H x W)
    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255  # Opaque default
    height = np.full((SIZE, SIZE), 0.5, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 52, dtype=np.uint8)  # Matte stone default
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)   # 0 = allow snow, 255 = no snow
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # =========================================================================
    # REGION 1: GRANITE_WALL (u: 0.0-0.5, v: 0.5-1.0) -> px [0:1024], py [0:1024]
    # =========================================================================
    w1, h1 = 1024, 1024
    n_fine = make_noise(h1, w1, seed=11, blur=0.8)
    n_med = make_noise(h1, w1, seed=12, blur=4.0)
    # Warm pale Fujian dressed granite (calibrated against sunlit photo 01 & 02, avoiding overexposure)
    r = 198 + (n_fine - 0.5) * 18 + (n_med - 0.5) * 14
    g = 191 + (n_fine - 0.5) * 17 + (n_med - 0.5) * 13
    b = 175 + (n_fine - 0.5) * 15 + (n_med - 0.5) * 12

    h_granite = 0.62 + (n_fine - 0.5) * 0.08
    # Ashlar coursing: 16 horizontal rows x 8 staggered blocks
    row_h = 64
    col_w = 128
    rng_blk = np.random.default_rng(101)
    for row in range(h1 // row_h):
        y0 = row * row_h
        y1 = y0 + row_h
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
            # Vertical mortar joint
            if x0 > 0:
                r[y0:y1, x0:min(w1, x0 + 4)] -= 34
                g[y0:y1, x0:min(w1, x0 + 4)] -= 34
                b[y0:y1, x0:min(w1, x0 + 4)] -= 32
                h_granite[y0:y1, x0:min(w1, x0 + 4)] = 0.25
        # Horizontal mortar joint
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
    # REGION 2: ROOF_CENTER (u: 0.5-1.0, v: 0.5-1.0) -> px [1024:2048], py [0:1024]
    # Emerald-green cylindrical barrel tiles alternating with warm red-brown pan tiles
    # =========================================================================
    w2, h2 = 1024, 1024
    xx = np.linspace(0, 1, w2, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, h2, dtype=np.float32)[:, None]
    n_roof = make_noise(h2, w2, seed=21, blur=1.2)

    num_ribs = 36  # Vertical barrel-tile columns
    phase = (xx * num_ribs) % 1.0  # [0..1) across each barrel + pan pair
    # Barrel tile occupies [0.0..0.52], curved dome; Pan tile occupies [0.52..1.0], concave trough
    is_barrel = phase < 0.54
    barrel_arc = np.where(is_barrel, np.sin(np.clip(phase / 0.54, 0, 1) * np.pi), 0.0)
    pan_arc = np.where(~is_barrel, -0.35 * np.sin(np.clip((phase - 0.54) / 0.46, 0, 1) * np.pi), 0.0)

    # Horizontal overlapping tile courses (28 rows from ridge py=0 down to eave py=1024)
    course_phase = (yy * 28.0) % 1.0
    course_step = (1.0 - course_phase) * 0.22
    h_roof = 0.42 + barrel_arc * 0.42 + pan_arc * 0.18 + course_step * 0.25 + (n_roof - 0.5) * 0.04

    # Color: emerald jade green glazed barrel tiles + warm terracotta red-brown pan tiles
    rr = np.where(is_barrel, 44 + barrel_arc * 24, 138 + pan_arc * 20) + (n_roof - 0.5) * 16 - (course_phase > 0.92) * 28
    gg = np.where(is_barrel, 118 + barrel_arc * 36, 66 + pan_arc * 12) + (n_roof - 0.5) * 16 - (course_phase > 0.92) * 26
    bb = np.where(is_barrel, 92 + barrel_arc * 26, 48 + pan_arc * 10) + (n_roof - 0.5) * 14 - (course_phase > 0.92) * 20

    # Golden-ochre drip-tile eave edge trim along bottom (v near 0.50 -> py near 1024)
    eave_mask = yy > 0.92
    rr = np.where(eave_mask, 186 + barrel_arc * 22, rr)
    gg = np.where(eave_mask, 140 + barrel_arc * 18, gg)
    bb = np.where(eave_mask, 56 + barrel_arc * 10, bb)

    base[0:1024, 1024:2048, 0] = np.clip(rr, 0, 255).astype(np.uint8)
    base[0:1024, 1024:2048, 1] = np.clip(gg, 0, 255).astype(np.uint8)
    base[0:1024, 1024:2048, 2] = np.clip(bb, 0, 255).astype(np.uint8)
    height[0:1024, 1024:2048] = h_roof
    # Glazed emerald tiles have realistic ceramic gloss & coat
    coat[0:1024, 1024:2048] = np.where(is_barrel, 145, 30).astype(np.uint8)
    gloss[0:1024, 1024:2048] = np.where(is_barrel, 158, 72).astype(np.uint8)

    # =========================================================================
    # REGION 3: GRANITE_TRIM (u: 0.0-0.25, v: 0.25-0.50) -> px [0:512], py [1024:1536]
    # Smooth dressed pale cream-white stone for pilasters, arches, columns & cornices
    # =========================================================================
    n_trim = make_noise(512, 512, seed=31, blur=1.0)
    base[1024:1536, 0:512, 0] = np.clip(208 + (n_trim - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(202 + (n_trim - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(186 + (n_trim - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = 0.55 + (n_trim - 0.5) * 0.04
    gloss[1024:1536, 0:512] = 68

    # =========================================================================
    # REGION 4: CRIMSON_WOOD (u: 0.25-0.50, v: 0.25-0.50) -> px [512:1024], py [1024:1536]
    # Left half [512:768]: Smooth vermilion-crimson timber beams / gable triangle
    # Right half [768:1024]: Deep jujube-red wooden louvered shutters with slat ribs
    # =========================================================================
    n_wd = make_noise(512, 256, seed=41, blur=1.2)
    base[1024:1536, 512:768, 0] = np.clip(144 + (n_wd - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1024:1536, 512:768, 1] = np.clip(40 + (n_wd - 0.5) * 8, 0, 255).astype(np.uint8)
    base[1024:1536, 512:768, 2] = np.clip(36 + (n_wd - 0.5) * 8, 0, 255).astype(np.uint8)
    height[1024:1536, 512:768] = 0.52 + (n_wd - 0.5) * 0.04
    gloss[1024:1536, 512:768] = 88
    snow_rm[1024:1536, 512:768] = 255  # Vertical timber & underside beams stay snow-free

    # Louvered shutters [768:1024]
    sy = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    sx = np.linspace(0, 1, 256, dtype=np.float32)[None, :]
    slat = (sy * 44.0) % 1.0
    # Frame border around shutter panel + center vertical stile
    in_frame = (sx < 0.07) | (sx > 0.93) | (sy < 0.05) | (sy > 0.95) | ((sx > 0.47) & (sx < 0.53)) | ((sy > 0.48) & (sy < 0.52))
    shade = np.where(in_frame, 1.0, 0.72 + 0.34 * slat)
    base[1024:1536, 768:1024, 0] = np.clip(138 * shade + (n_wd - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1024:1536, 768:1024, 1] = np.clip(38 * shade + (n_wd - 0.5) * 6, 0, 255).astype(np.uint8)
    base[1024:1536, 768:1024, 2] = np.clip(35 * shade + (n_wd - 0.5) * 6, 0, 255).astype(np.uint8)
    height[1024:1536, 768:1024] = np.where(in_frame, 0.75, 0.30 + 0.38 * slat)
    gloss[1024:1536, 768:1024] = 92
    snow_rm[1024:1536, 768:1024] = 255

    # =========================================================================
    # REGION 5: ROOF_WING (u: 0.5-1.0, v: 0.25-0.50) -> px [1024:2048], py [1024:1536]
    # Lush emerald-green glazed roof tiles for East & West wings
    # =========================================================================
    w5, h5 = 1024, 512
    xx5 = np.linspace(0, 1, w5, dtype=np.float32)[None, :]
    yy5 = np.linspace(0, 1, h5, dtype=np.float32)[:, None]
    n_w5 = make_noise(h5, w5, seed=51, blur=1.0)
    phase5 = (xx5 * 44.0) % 1.0
    arc5 = np.sin(phase5 * np.pi)
    course5 = (yy5 * 18.0) % 1.0
    h_wing = 0.38 + arc5 * 0.44 + (1.0 - course5) * 0.16 + (n_w5 - 0.5) * 0.04

    # Both barrel & trough are rich jade/emerald green (matching wing photos 01, 02, 04, 18, 19)
    rw = 36 + arc5 * 24 + (n_w5 - 0.5) * 14 - (course5 > 0.90) * 22
    gw = 114 + arc5 * 40 + (n_w5 - 0.5) * 16 - (course5 > 0.90) * 28
    bw = 94 + arc5 * 30 + (n_w5 - 0.5) * 14 - (course5 > 0.90) * 22

    # Warm ochre-orange drip tile trim along bottom eave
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
    # REGION 6: RIDGE_ORNAMENT (u: 0.0-0.5, v: 0.0-0.25) -> px [0:1024], py [1536:2048]
    # =========================================================================
    img_r6 = Image.new("RGB", (1024, 512), (220, 224, 228))
    d6 = ImageDraw.Draw(img_r6)

    # 6a. RIDGE_TRIM [0:512, 0:256] -> Blue & white Minnan swallowtail ceramic ridge bands
    d6.rectangle([0, 0, 512, 256], fill=(228, 232, 236))       # Crisp white lime-plaster crest
    d6.rectangle([0, 42, 512, 118], fill=(42, 92, 174))        # Cobalt ceramic blue frieze band
    d6.rectangle([0, 118, 512, 150], fill=(214, 176, 84))      # Gold/ochre decorative floral line
    d6.rectangle([0, 150, 512, 200], fill=(166, 52, 46))       # Vermilion lower ridge base
    d6.rectangle([0, 200, 512, 256], fill=(218, 222, 225))     # Lower white molding
    # Repeating ceramic scroll dots along cobalt band
    for x in range(16, 512, 32):
        d6.ellipse([x - 8, 66, x + 8, 94], fill=(230, 238, 245), outline=(214, 176, 84), width=2)

    # 6b. DRAGON_SCROLL [512:1024, 0:256] -> Polychrome Jiageng corner dragon/scroll ceramic (戗脊卷)
    d6.rectangle([512, 0, 1024, 256], fill=(46, 102, 176))
    for i, col in enumerate([(224, 180, 62), (48, 156, 112), (208, 72, 68), (236, 240, 244), (56, 116, 194)]):
        y_top = 18 + i * 44
        d6.rounded_rectangle([528, y_top, 1008, y_top + 34], radius=14, fill=col)
    for x in range(550, 1000, 56):
        d6.ellipse([x - 16, 88, x + 16, 168], fill=(228, 186, 68), outline=(204, 64, 58), width=4)

    # 6c. LOTUS_LANTERN [0:512, 256:512] -> Hanging palace lotus bracket (屋檐宫灯垂花, photo 09)
    d6.rectangle([0, 256, 512, 512], fill=(212, 164, 48))      # Warm imperial yellow lantern body
    d6.rectangle([0, 256, 512, 316], fill=(148, 42, 38))       # Upper crimson neck
    d6.rectangle([0, 316, 512, 356], fill=(46, 128, 96))       # Emerald lotus petal collar
    d6.rectangle([0, 412, 512, 464], fill=(40, 96, 178))       # Cobalt blue lower ring
    d6.rectangle([0, 464, 512, 512], fill=(214, 72, 62))       # Red & white lotus bud tip
    for x in range(24, 512, 48):
        d6.ellipse([x - 12, 362, x + 12, 408], fill=(228, 224, 210), outline=(168, 52, 46), width=3)

    # 6d. GABLE_PENDANT [512:1024, 256:512] -> Blue/white painted gable ornament (山花悬鱼, photo 10/13)
    d6.rectangle([512, 256, 1024, 512], fill=(144, 40, 36))    # Crimson gable background
    # Stylized symmetric cloud/bat scroll motif in blue, cyan, pink & white
    cx6, cy6 = 768, 370
    d6.polygon([(cx6, 272), (cx6 - 190, 460), (cx6 + 190, 460)], fill=(228, 236, 244), outline=(48, 104, 182))
    d6.polygon([(cx6, 294), (cx6 - 135, 434), (cx6 + 135, 434)], fill=(58, 128, 198))
    d6.ellipse([cx6 - 65, 326, cx6 + 65, 416], fill=(230, 148, 152), outline=(235, 240, 246), width=6)
    d6.ellipse([cx6 - 26, 352, cx6 + 26, 392], fill=(228, 190, 82))

    base[1536:2048, 0:1024, :3] = np.array(img_r6, dtype=np.uint8)
    coat[1536:2048, 0:1024] = 130
    gloss[1536:2048, 0:1024] = 148
    snow_rm[1536:2048, 0:1024] = 200

    # =========================================================================
    # REGION 7: PLAQUE_DARK (u: 0.5-0.75, v: 0.0-0.25) -> px [1024:1536], py [1536:2048]
    # =========================================================================
    img_r7 = Image.new("RGB", (512, 512), (204, 198, 182))
    d7 = ImageDraw.Draw(img_r7)
    em_r7 = Image.new("RGB", (512, 512), (0, 0, 0))
    de7 = ImageDraw.Draw(em_r7)

    # 7a. PLAQUE_QUNXIAN [0:512, 0:256] -> Stone tablet "賢 群" (right-to-left traditional)
    d7.rectangle([0, 0, 512, 256], fill=(208, 202, 186))
    d7.rectangle([18, 20, 494, 236], fill=(196, 190, 174), outline=(104, 100, 90), width=10)
    d7.rectangle([34, 36, 478, 220], outline=(142, 136, 122), width=4)

    font_kai_big = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 136)
    font_kai_sm = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 28)

    # Right-to-left: "賢" on left, "群" on right (verified from photo 03!)
    # Crisp engraved shadow + gilded gold calligraphy for clean daylight legibility without emissive bloom
    d7.text((123, 55), "賢", font=font_kai_big, fill=(84, 68, 32))
    d7.text((265, 55), "群", font=font_kai_big, fill=(84, 68, 32))
    d7.text((120, 52), "賢", font=font_kai_big, fill=(176, 138, 44))
    d7.text((262, 52), "群", font=font_kai_big, fill=(176, 138, 44))
    # Tiny vertical side seals matching photo 03 ("民國十年" right, "林文慶" left)
    for idx_ch, ch in enumerate("民國十年"):
        d7.text((434, 48 + idx_ch * 34), ch, font=font_kai_sm, fill=(96, 88, 72))
    for idx_ch, ch in enumerate("林文慶"):
        d7.text((52, 62 + idx_ch * 38), ch, font=font_kai_sm, fill=(96, 88, 72))

    # CS2 v1.7.0f1 Zero-Emissive Law: keep em_r7 pure black (0,0,0) so plaque never blooms in daylight!

    # 7b. MEDALLION [0:256, 256:512] -> Circular antique bronze emblem above central arch
    d7.rectangle([0, 256, 256, 512], fill=(206, 200, 184))
    d7.ellipse([24, 280, 232, 488], fill=(64, 58, 46), outline=(176, 148, 76), width=12)
    d7.ellipse([54, 310, 202, 458], fill=(48, 44, 36), outline=(196, 166, 86), width=6)
    d7.ellipse([96, 352, 160, 416], fill=(184, 152, 72))

    # 7c. DARK_IRON [256:512, 256:512] -> Wrought-iron balcony railings & recessed dark door panels
    d7.rectangle([256, 256, 512, 512], fill=(42, 38, 36))

    base[1536:2048, 1024:1536, :3] = np.array(img_r7, dtype=np.uint8)
    emis[1536:2048, 1024:1536, :] = np.array(em_r7, dtype=np.uint8)
    # Medallion & wrought iron have metallic response
    metal[1792:2048, 1024:1536] = 190
    gloss[1792:2048, 1024:1536] = 128
    snow_rm[1536:2048, 1024:1536] = 255

    # =========================================================================
    # REGION 8: TERRACOTTA_ARCADE (u: 0.75-1.0, v: 0.0-0.25) -> px [1536:2048], py [1536:2048]
    # Top half [1536:1792]: Warm terracotta flat-roof tiles (North annex rooftop, photo 14/16)
    # Bottom half [1792:2048]: Shaded interior arcade wall/ceiling (NO SNOW + warm night ceiling glow!)
    # =========================================================================
    nt = make_noise(256, 512, seed=81, blur=1.0)
    tr = 174 + (nt - 0.5) * 18
    tg = 104 + (nt - 0.5) * 14
    tb = 72 + (nt - 0.5) * 12
    ht = 0.58 + (nt - 0.5) * 0.04
    for y in range(0, 256, 32):
        tr[y:y + 3, :] -= 30; tg[y:y + 3, :] -= 24; tb[y:y + 3, :] -= 20; ht[y:y + 3, :] = 0.30
    for x in range(0, 512, 32):
        tr[:, x:x + 3] -= 30; tg[:, x:x + 3] -= 24; tb[:, x:x + 3] -= 20; ht[:, x:x + 3] = 0.30
    base[1536:1792, 1536:2048, 0] = np.clip(tr, 0, 255).astype(np.uint8)
    base[1536:1792, 1536:2048, 1] = np.clip(tg, 0, 255).astype(np.uint8)
    base[1536:1792, 1536:2048, 2] = np.clip(tb, 0, 255).astype(np.uint8)
    height[1536:1792, 1536:2048] = ht
    gloss[1536:1792, 1536:2048] = 64

    # Bottom half: Shaded colonnade / arcade interior granite & warm soffit glow
    ns = make_noise(256, 512, seed=82, blur=1.5)
    base[1792:2048, 1536:2048, 0] = np.clip(164 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 1536:2048, 1] = np.clip(158 + (ns - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1792:2048, 1536:2048, 2] = np.clip(144 + (ns - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1792:2048, 1536:2048] = 0.50 + (ns - 0.5) * 0.04
    snow_rm[1792:2048, 1536:2048] = 255  # Deep shaded arcades & eave undersides NEVER get snow!
    # CS2 v1.7.0f1 Zero-Emissive Law: keep arcade emissive at (0,0,0) so Static Object stays 100% dark by day!
    assert int(emis.max()) == 0, f"Emissive must be pure black (0), got max={emis.max()}"

    # =========================================================================
    # COMPILE ALL 5 OFFICIAL CS2 PBR MAPS
    # =========================================================================
    normal_rgb = height_to_opengl_normal(height, strength=4.2)

    mask_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask_rgba[:, :, 0] = metal
    mask_rgba[:, :, 1] = coat
    mask_rgba[:, :, 2] = 0       # CS2 spec: Blue channel must be black
    mask_rgba[:, :, 3] = gloss   # Glossiness = 1 - Roughness

    ctrl_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl_rgba[:, :, 3] = snow_rm  # Alpha = Snow Remove (White = No Snow)

    outputs = {
        f"{ASSET_NAME}_BaseColor.png": Image.fromarray(base, mode="RGBA"),
        f"{ASSET_NAME}_Normal.png": Image.fromarray(normal_rgb, mode="RGB"),
        f"{ASSET_NAME}_MaskMap.png": Image.fromarray(mask_rgba, mode="RGBA"),
        f"{ASSET_NAME}_ControlMask.png": Image.fromarray(ctrl_rgba, mode="RGBA"),
        f"{ASSET_NAME}_Emissive.png": Image.fromarray(emis, mode="RGB"),
    }

    for fname, img in outputs.items():
        p_out = os.path.join(OUT_DIR, fname)
        p_bak = os.path.join(SRC_BACKUP_DIR, fname)
        img.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [OK] {fname} ({img.size[0]}x{img.size[1]} {img.mode}) -> {os.path.getsize(p_out)//1024} KB")

    print(f"[DONE] Generated 5 CS2 PBR maps for {ASSET_NAME}!")


if __name__ == "__main__":
    build_textures()
