"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlas for P3 Tier 2 XMUTier2NorthGuoguang
================================================================================
Photo-calibrated architectural PBR atlas for the 6 North District Tier 2 buildings:
  - b-459839527 / b-459839526 / b-459839525 : Guoguang Halls 1, 2, 3 (国光一号/二号/三号楼)
  - b-560033661 : Keli Hall / XMU Conference Center (克立楼)
  - b-560033662 : Jianwen Hall (建文楼)
  - b-560035879 : Science Hall (科学楼)

CS2 v1.7.0f1 ZERO-EMISSIVE INVARIANT:
  XMUTier2NorthGuoguang_Emissive.png MUST be 100% pure black (0, 0, 0)
  (assert int(emis.max()) == 0) so StaticObjects exhibit zero daytime glow and
  zero HDR plaque bloom. All night-only window illumination is handled natively
  by XMUTier2NorthGuoguang_Win.fbx (0 materials).

Outputs (to 04_ProjectFiles/XMUTier2NorthGuoguang and backup 03_Texture_Sources/P3_Tier2_NorthGuoguang):
  XMUTier2NorthGuoguang_BaseColor.png   (2048x2048 RGBA, A=255)
  XMUTier2NorthGuoguang_Normal.png      (2048x2048 RGB, OpenGL +Y)
  XMUTier2NorthGuoguang_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  XMUTier2NorthGuoguang_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove 255=NoSnow)
  XMUTier2NorthGuoguang_Emissive.png    (2048x2048 RGB, pure black 0,0,0)
"""

from __future__ import annotations

import math
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ASSET_NAME = "XMUTier2NorthGuoguang"
SIZE = 2048

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME)
SRC_BACKUP_DIR = os.path.join(PROJECT_ROOT, "03_Texture_Sources", "P3_Tier2_NorthGuoguang")


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 3.4) -> np.ndarray:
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


def load_font(candidates: list[str], size: int):
    for p in candidates:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_crane(draw_c: ImageDraw.ImageDraw, draw_h: ImageDraw.ImageDraw,
               cx: float, cy: float, scale: float, angle_deg: float, mirror_x: bool = False):
    """
    Draw a graceful sculpted white flying crane bas-relief (白鹭/仙鹤) onto both
    Color and Height canvases with fanned primary feathers, slender arched neck,
    tail plumes, and tight sculpted stone contact shadow.
    """
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    sx = -1.0 if mirror_x else 1.0

    def tf(pts):
        out = []
        for lx, ly in pts:
            x0 = lx * sx * scale
            y0 = ly * scale
            rx = x0 * ca - y0 * sa + cx
            ry = x0 * sa + y0 * ca + cy
            out.append((rx, ry))
        return out

    # Tight sculpted bas-relief cast shadow (~6px right, ~8px down)
    def tf_sh(pts):
        return [(p[0] + 7.0, p[1] + 9.0) for p in tf(pts)]

    # Graceful crane body + long S-curved neck + pointed beak
    body = [
        (-0.88, 0.16), (-0.52, 0.04), (-0.12, -0.05), (0.28, -0.04),
        (0.62, -0.14), (0.94, -0.16), (1.18, -0.10), (0.96, -0.02),
        (0.66, -0.01), (0.34, 0.12), (-0.06, 0.18), (-0.48, 0.22),
        (-0.96, 0.30), (-0.76, 0.22),
    ]
    # Sweeping arched upper wing with 5 scalloped primary feather tips
    wing_up = [
        (0.18, -0.04), (0.04, -0.26), (-0.14, -0.56), (-0.34, -0.82),
        (-0.56, -0.96), (-0.48, -0.74), (-0.70, -0.88), (-0.60, -0.64),
        (-0.82, -0.74), (-0.68, -0.50), (-0.88, -0.54), (-0.68, -0.34),
        (-0.80, -0.32), (-0.48, -0.14), (-0.16, -0.02),
    ]
    # Secondary trailing wing swept gracefully beneath body
    wing_lo = [
        (0.10, 0.10), (-0.12, 0.34), (-0.38, 0.62), (-0.64, 0.74),
        (-0.54, 0.54), (-0.74, 0.60), (-0.58, 0.40), (-0.74, 0.40),
        (-0.44, 0.22), (-0.14, 0.12),
    ]
    # Trailing slender legs
    leg = [(-0.44, 0.18), (-1.12, 0.38), (-1.10, 0.44), (-0.40, 0.24)]

    shadow_col = (146, 138, 120)
    crane_main = (244, 242, 236)
    crane_hi = (253, 252, 248)
    crane_edge = (182, 175, 160)

    for poly in (wing_up, wing_lo, body, leg):
        draw_c.polygon(tf_sh(poly), fill=shadow_col)
    for poly in (wing_lo, leg, body, wing_up):
        draw_c.polygon(tf(poly), fill=crane_main, outline=crane_edge)
        draw_h.polygon(tf(poly), fill=226)

    # Crisp sculpted feather ribs & central highlight ridge
    lw = max(2, int(0.026 * scale))
    feather_tips = [(-0.52, -0.90), (-0.66, -0.82), (-0.78, -0.68), (-0.82, -0.48), (-0.74, -0.30)]
    for tx, ty in feather_tips:
        p1 = tf([(0.02, -0.06)])[0]
        p2 = tf([(tx, ty)])[0]
        draw_c.line([p1, p2], fill=crane_edge, width=lw)
        draw_h.line([p1, p2], fill=182, width=lw)
        p1h = tf([(0.05, -0.04)])[0]
        p2h = tf([(tx + 0.04, ty + 0.03)])[0]
        draw_c.line([p1h, p2h], fill=crane_hi, width=max(2, lw - 1))
        draw_h.line([p1h, p2h], fill=246, width=max(2, lw - 1))
    # Highlight along crane body spine
    spine = tf([(-0.62, 0.12), (-0.08, 0.04), (0.48, -0.05), (0.98, -0.10)])
    draw_c.line(spine, fill=crane_hi, width=lw + 1)
    draw_h.line(spine, fill=248, width=lw + 1)


def draw_square_circle_medallion(draw_c: ImageDraw.ImageDraw, draw_h: ImageDraw.ImageDraw,
                                 cx: int, cy: int, half: int):
    """Keli Hall signature sculpted dark-gray square frame with deep circular aperture."""
    # Outer drop shadow
    draw_c.rectangle([cx - half + 4, cy - half + 5, cx + half + 5, cy + half + 6], fill=(122, 118, 108))
    # Dark gray textured granite square frame
    draw_c.rectangle([cx - half, cy - half, cx + half, cy + half], fill=(126, 128, 126), outline=(88, 90, 88), width=3)
    draw_h.rectangle([cx - half, cy - half, cx + half, cy + half], fill=226)
    # Subtle horizontal fluting on square block
    for yy in range(cy - half + 6, cy + half - 4, 8):
        draw_c.line([(cx - half + 3, yy), (cx + half - 3, yy)], fill=(108, 110, 108), width=2)
        draw_h.line([(cx - half + 3, yy), (cx + half - 3, yy)], fill=204, width=2)
    # Deep recessed circular aperture
    r_out = int(half * 0.58)
    r_in = int(half * 0.44)
    draw_c.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(74, 76, 76), outline=(156, 158, 154), width=3)
    draw_h.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=90)
    draw_c.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(182, 178, 168))
    draw_h.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=132)
    # Top shadow crescent inside circular cutout
    draw_c.arc([cx - r_out + 2, cy - r_out + 2, cx + r_out - 2, cy + r_out - 2], 200, 340, fill=(46, 48, 50), width=5)


def build_textures():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(SRC_BACKUP_DIR, exist_ok=True)

    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.50, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 50, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    # MANDATORY CS2 v1.7.0f1 ZERO-EMISSIVE INVARIANT: 100% pure black!
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    kai_paths = [r"C:\Windows\Fonts\simkai.ttf", r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simhei.ttf"]

    # =========================================================================
    # ROW 0 (py: 0..512, v: 0.75..1.00)
    # =========================================================================

    # 1. GRANITE_ASHLAR_GRID (px: 0..512, py: 0..512) -> u: 0.00..0.25, v: 0.75..1.00
    # Gridded pale cream-beige Fujian granite (Jianwen, Guoguang, Science, Keli rear)
    ng1 = make_noise(512, 512, 101, blur=0.9)
    ng2 = make_noise(512, 512, 102, blur=4.0)
    gr = 212.0 + (ng1 - 0.5) * 14 + (ng2 - 0.5) * 10
    gg = 207.0 + (ng1 - 0.5) * 13 + (ng2 - 0.5) * 10
    gb = 194.0 + (ng1 - 0.5) * 12 + (ng2 - 0.5) * 9
    gh = 0.58 + (ng1 - 0.5) * 0.04
    rng_g = np.random.default_rng(103)
    for row in range(8):
        y0, y1 = row * 64, (row + 1) * 64
        for col in range(8):
            x0, x1 = col * 64, (col + 1) * 64
            dt = rng_g.uniform(-5.5, 5.5)
            gr[y0:y1, x0:x1] += dt
            gg[y0:y1, x0:x1] += dt * 0.96
            gb[y0:y1, x0:x1] += dt * 0.90
            gr[y0:y1, x0:x0 + 2] -= 26
            gg[y0:y1, x0:x0 + 2] -= 26
            gb[y0:y1, x0:x0 + 2] -= 24
            gh[y0:y1, x0:x0 + 2] = 0.28
        gr[y0:y0 + 2, :] -= 30
        gg[y0:y0 + 2, :] -= 30
        gb[y0:y0 + 2, :] -= 27
        gh[y0:y0 + 2, :] = 0.24
    base[0:512, 0:512, 0] = np.clip(gr, 0, 255).astype(np.uint8)
    base[0:512, 0:512, 1] = np.clip(gg, 0, 255).astype(np.uint8)
    base[0:512, 0:512, 2] = np.clip(gb, 0, 255).astype(np.uint8)
    height[0:512, 0:512] = gh
    gloss[0:512, 0:512] = 56

    # 2. KELI_RIBBED_GRANITE (px: 512..1024, py: 0..512) -> u: 0.25..0.50, v: 0.75..1.00
    # Keli Hall signature deeply horizontal-scored / fluted cream granite band!
    nk = make_noise(512, 512, 201, blur=1.0)
    yy = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    rib_phase = (yy * 24.0) % 1.0  # 24 crisp horizontal stone ribs
    # Raised flat-topped stone rib (0.0..0.62) + deep horizontal shadow flute (0.62..1.0)
    rib_prof = np.where(rib_phase < 0.62, 0.82 - 0.08 * np.abs(rib_phase - 0.31),
                        0.18 + 0.14 * np.cos((rib_phase - 0.62) / 0.38 * math.pi))
    shade = np.where(rib_phase < 0.62, 1.0 + 0.03 * (0.31 - rib_phase),
                     0.73 + 0.06 * (rib_phase - 0.62))
    kr = (212.0 * shade) + (nk - 0.5) * 12
    kg = (204.0 * shade) + (nk - 0.5) * 11
    kb = (186.0 * shade) + (nk - 0.5) * 10
    kh = rib_prof + (nk - 0.5) * 0.03
    # Subtle vertical joint seams every 128px
    for xj in (128, 256, 384):
        kr[:, xj:xj + 2] -= 18
        kg[:, xj:xj + 2] -= 18
        kb[:, xj:xj + 2] -= 16
        kh[:, xj:xj + 2] -= 0.14
    base[0:512, 512:1024, 0] = np.clip(kr, 0, 255).astype(np.uint8)
    base[0:512, 512:1024, 1] = np.clip(kg, 0, 255).astype(np.uint8)
    base[0:512, 512:1024, 2] = np.clip(kb, 0, 255).astype(np.uint8)
    height[0:512, 512:1024] = np.clip(kh, 0.0, 1.0)
    gloss[0:512, 512:1024] = 52

    # 3. ROOF_TERRACOTTA_TILE (px: 1024..1536, py: 0..512) -> u: 0.50..0.75, v: 0.75..1.00
    # Warm orange-red Jiageng cylindrical terracotta pitched roof tiles (dense fine clay ribs!)
    xx = np.linspace(0, 1, 512, dtype=np.float32)[None, :]
    nr = make_noise(512, 512, 301, blur=1.0)
    nr2 = make_noise(512, 512, 302, blur=6.0)
    phase = (xx * 48.0) % 1.0
    is_barrel = phase < 0.62
    barrel = np.where(is_barrel, np.sin(np.clip(phase / 0.62, 0, 1) * math.pi), 0.0)
    trough = np.where(~is_barrel, -0.30 * np.sin(np.clip((phase - 0.62) / 0.38, 0, 1) * math.pi), 0.0)
    course = (yy * 28.0) % 1.0
    h_rf = 0.42 + barrel * 0.42 + trough * 0.14 + (1.0 - course) * 0.15 + (nr - 0.5) * 0.04
    rr = np.where(is_barrel, 192 + barrel * 24, 154 + trough * 16) + (nr - 0.5) * 14 + (nr2 - 0.5) * 16 - (course > 0.88) * 26
    rg = np.where(is_barrel, 94 + barrel * 18, 70 + trough * 12) + (nr - 0.5) * 10 + (nr2 - 0.5) * 12 - (course > 0.88) * 18
    rb = np.where(is_barrel, 54 + barrel * 12, 42 + trough * 8) + (nr - 0.5) * 8 + (nr2 - 0.5) * 9 - (course > 0.88) * 12
    base[0:512, 1024:1536, 0] = np.clip(rr, 0, 255).astype(np.uint8)
    base[0:512, 1024:1536, 1] = np.clip(rg, 0, 255).astype(np.uint8)
    base[0:512, 1024:1536, 2] = np.clip(rb, 0, 255).astype(np.uint8)
    height[0:512, 1024:1536] = h_rf
    coat[0:512, 1024:1536] = np.where(is_barrel, 58, 20).astype(np.uint8)
    gloss[0:512, 1024:1536] = np.where(is_barrel, 104, 62).astype(np.uint8)

    # 4. MINNAN_RED_BRICK (px: 1536..2048, py: 0..512) -> u: 0.75..1.00, v: 0.75..1.00
    # Warm Minnan terracotta facing red brick with crisp gray mortar joints
    nbf = make_noise(512, 512, 401, blur=0.6)
    nbm = make_noise(512, 512, 402, blur=3.2)
    br = np.full((512, 512), 162.0, dtype=np.float32) + (nbf - 0.5) * 18 + (nbm - 0.5) * 14
    bg = np.full((512, 512), 78.0, dtype=np.float32) + (nbf - 0.5) * 12 + (nbm - 0.5) * 10
    bb = np.full((512, 512), 62.0, dtype=np.float32) + (nbf - 0.5) * 10 + (nbm - 0.5) * 8
    hb = np.full((512, 512), 0.64, dtype=np.float32) + (nbf - 0.5) * 0.06
    row_h, col_w = 16, 48
    rng_br = np.random.default_rng(403)
    for row in range(512 // row_h):
        y0, y1 = row * row_h, (row + 1) * row_h
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, 512 // col_w + 2):
            x0, x1 = max(0, col * col_w + off), min(512, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            tone = rng_br.uniform(-16.0, 15.0)
            br[y0:y1, x0:x1] += tone
            bg[y0:y1, x0:x1] += tone * 0.54
            bb[y0:y1, x0:x1] += tone * 0.44
            if x0 > 0:
                xm = min(512, x0 + 2)
                br[y0:y1, x0:xm] = 180
                bg[y0:y1, x0:xm] = 175
                bb[y0:y1, x0:xm] = 166
                hb[y0:y1, x0:xm] = 0.24
        br[y0:y0 + 2, :] = 178
        bg[y0:y0 + 2, :] = 173
        bb[y0:y0 + 2, :] = 164
        hb[y0:y0 + 2, :] = 0.22
    base[0:512, 1536:2048, 0] = np.clip(br, 0, 255).astype(np.uint8)
    base[0:512, 1536:2048, 1] = np.clip(bg, 0, 255).astype(np.uint8)
    base[0:512, 1536:2048, 2] = np.clip(bb, 0, 255).astype(np.uint8)
    height[0:512, 1536:2048] = hb
    gloss[0:512, 1536:2048] = 52

    # =========================================================================
    # ROW 1 (py: 512..1024, v: 0.50..0.75) — HERO PLAQUES & SCULPTED RELIEFS
    # =========================================================================

    # 5. JIANWEN_ARCH_RELIEF (px: 0..1024, py: 512..1024) -> u: 0.00..0.50, v: 0.50..0.75
    # Supersampled 2048x1024 -> 1024x512 hero relief panel for Jianwen Hall Grand Arch Portico!
    W_j, H_j = 2048, 1024
    im_jc = Image.new("RGB", (W_j, H_j), (206, 198, 178))
    im_jh = Image.new("L", (W_j, H_j), 124)
    dc = ImageDraw.Draw(im_jc)
    dh = ImageDraw.Draw(im_jh)

    # Subtle granite stone texture + ashlar panel grid on surround
    nj = make_noise(H_j, W_j, 501, blur=2.2)
    arr_jc = np.array(im_jc, dtype=np.float32)
    arr_jc[:, :, 0] += (nj - 0.5) * 14
    arr_jc[:, :, 1] += (nj - 0.5) * 13
    arr_jc[:, :, 2] += (nj - 0.5) * 11
    im_jc = Image.fromarray(np.clip(arr_jc, 0, 255).astype(np.uint8), mode="RGB")
    dc = ImageDraw.Draw(im_jc)

    # Recessed outer stone frame molding
    dc.rectangle([18, 18, W_j - 19, H_j - 19], outline=(168, 160, 142), width=14)
    dh.rectangle([18, 18, W_j - 19, H_j - 19], outline=180, width=14)
    dc.rectangle([38, 38, W_j - 39, H_j - 39], fill=(196, 188, 168), outline=(146, 138, 120), width=6)
    dh.rectangle([38, 38, W_j - 39, H_j - 39], fill=116)

    # Subtle stone joint lines inside relief field
    for yline in range(180, H_j - 40, 170):
        dc.line([(42, yline), (W_j - 42, yline)], fill=(176, 168, 150), width=3)
    for xline in range(256, W_j - 40, 256):
        dc.line([(xline, 42), (xline, H_j - 42)], fill=(176, 168, 150), width=3)

    # Grand semicircular stone arch extrados & recessed tympanum (centered bottom)
    acx, acy = W_j // 2, H_j - 42
    r_arch_out = 688
    r_arch_in = 618
    # Raised stone arch molding ring
    dc.pieslice([acx - r_arch_out, acy - r_arch_out, acx + r_arch_out, acy + r_arch_out],
                180, 360, fill=(214, 206, 186), outline=(148, 140, 122), width=10)
    dh.pieslice([acx - r_arch_out, acy - r_arch_out, acx + r_arch_out, acy + r_arch_out],
                180, 360, fill=172)
    # Recessed shaded arch tympanum
    dc.pieslice([acx - r_arch_in, acy - r_arch_in, acx + r_arch_in, acy + r_arch_in],
                180, 360, fill=(192, 184, 164), outline=(126, 118, 102), width=10)
    dh.pieslice([acx - r_arch_in, acy - r_arch_in, acx + r_arch_in, acy + r_arch_in],
                180, 360, fill=88)
    # Deep ambient occlusion shadow crescent beneath arch soffit
    for rad_off, col_val in ((0, 134), (12, 152), (24, 168)):
        rr_s = r_arch_in - rad_off
        dc.arc([acx - rr_s, acy - rr_s, acx + rr_s, acy + rr_s], 185, 355,
               fill=(col_val, col_val - 6, col_val - 18), width=14)

    # Blue rounded-triangular XMU emblem centered inside arch tympanum (verified in 建文楼_01!)
    ex, ey = acx, acy - 295
    tri_r = 128
    tri_pts = [
        (ex, ey - tri_r),
        (ex - int(tri_r * 0.96), ey + int(tri_r * 0.72)),
        (ex + int(tri_r * 0.96), ey + int(tri_r * 0.72)),
    ]
    # Soft shadow + rich cobalt blue rounded triangle
    dc.polygon([(p[0] + 5, p[1] + 7) for p in tri_pts], fill=(132, 124, 108))
    dc.polygon(tri_pts, fill=(24, 52, 154), outline=(216, 224, 240), width=6)
    dh.polygon(tri_pts, fill=192)
    # Rounded corner circles on triangle emblem
    for px0, py0 in tri_pts:
        dc.ellipse([px0 - 16, py0 - 16, px0 + 16, py0 + 16], fill=(24, 52, 154))
    # Stylized white inner circular/cross crest inside blue triangle
    dc.ellipse([ex - 48, ey - 16, ex + 48, ey + 78], outline=(245, 246, 250), width=10)
    dc.line([(ex, ey - 108), (ex, ey + 76)], fill=(245, 246, 250), width=10)
    dc.line([(ex - 54, ey + 30), (ex + 54, ey + 30)], fill=(245, 246, 250), width=9)
    dc.ellipse([ex - 16, ey + 14, ex + 16, ey + 46], fill=(24, 52, 154), outline=(245, 246, 250), width=7)

    # Central sculpted white sun / pearl disc at arch keystone!
    sx0, sy0, sr0 = acx, 168, 72
    dc.ellipse([sx0 - sr0 + 6, sy0 - sr0 + 8, sx0 + sr0 + 6, sy0 + sr0 + 8], fill=(142, 134, 116))
    dc.ellipse([sx0 - sr0, sy0 - sr0, sx0 + sr0, sy0 + sr0], fill=(244, 242, 236), outline=(198, 192, 178), width=5)
    dc.ellipse([sx0 - sr0 + 16, sy0 - sr0 + 14, sx0 + sr0 - 20, sy0 + sr0 - 22], fill=(252, 251, 248))
    dh.ellipse([sx0 - sr0, sy0 - sr0, sx0 + sr0, sy0 + sr0], fill=244)

    # 12 Symmetrical Sculpted White Flying Cranes flanking the arch & flocking toward central sun!
    # Left side 6 cranes (mirrored cleanly on right side!)
    crane_specs_left = [
        # (cx, cy, scale, angle_deg) — stays cleanly inside stone frame & outside arch extrados!
        (805, 192, 112, -10),   # top inner crane approaching sun
        (595, 228, 128, -22),   # upper-mid crane arcing over arch
        (376, 298, 140, -34),   # upper-outer crane
        (246, 472, 144, -52),   # mid-outer swooping crane
        (224, 668, 140, -68),   # lower-outer ascending crane
        (240, 852, 130, -74),   # base flanking ascending crane
    ]
    for cx0, cy0, sc, ang in crane_specs_left:
        draw_crane(dc, dh, cx0, cy0, sc, ang, mirror_x=False)
        draw_crane(dc, dh, W_j - cx0, cy0, sc, -ang, mirror_x=True)

    im_jc_s = im_jc.resize((1024, 512), Image.Resampling.LANCZOS)
    im_jh_s = im_jh.resize((1024, 512), Image.Resampling.LANCZOS)
    base[512:1024, 0:1024, :3] = np.array(im_jc_s, dtype=np.uint8)
    height[512:1024, 0:1024] = np.array(im_jh_s, dtype=np.float32) / 255.0
    gloss[512:1024, 0:1024] = 60
    snow_rm[512:1024, 0:1024] = 255

    # 6. PLAQUE_KELI_VERT (px: 1024..1280, py: 512..1024) -> u: 0.50..0.625, v: 0.50..0.75
    # Keli Hall vertical corner fin: horizontal cream stone joints + dark vertical slot +
    # sculpted square-circle stone relief medallion + bold vertical "克 立 樓" calligraphy!
    W_kv, H_kv = 512, 1024
    im_kvc = Image.new("RGB", (W_kv, H_kv), (218, 213, 198))
    im_kvh = Image.new("L", (W_kv, H_kv), 140)
    im_kvm = Image.new("L", (W_kv, H_kv), 0)
    dkc = ImageDraw.Draw(im_kvc)
    dkh = ImageDraw.Draw(im_kvh)
    dkm = ImageDraw.Draw(im_kvm)

    nkv = make_noise(H_kv, W_kv, 601, blur=1.6)
    akv = np.array(im_kvc, dtype=np.float32)
    akv[:, :, 0] += (nkv - 0.5) * 12
    akv[:, :, 1] += (nkv - 0.5) * 11
    akv[:, :, 2] += (nkv - 0.5) * 10
    im_kvc = Image.fromarray(np.clip(akv, 0, 255).astype(np.uint8), mode="RGB")
    dkc = ImageDraw.Draw(im_kvc)

    # Horizontal granite courses across the fin
    for yj in range(64, H_kv, 64):
        dkc.line([(0, yj), (W_kv, yj)], fill=(176, 170, 156), width=3)
        dkh.line([(0, yj), (W_kv, yj)], fill=92, width=3)
    # Recessed vertical dark channel at top bisecting the square-circle medallion
    dkc.rectangle([W_kv // 2 - 22, 0, W_kv // 2 + 22, 330], fill=(92, 96, 98))
    dkh.rectangle([W_kv // 2 - 22, 0, W_kv // 2 + 22, 330], fill=68)
    # Signature square-framed circular stone relief at top!
    draw_square_circle_medallion(dkc, dkh, W_kv // 2, 224, 112)

    # Bold vertical calligraphy "克 立 樓" via simkai.ttf in high-contrast burnished bronze-gold
    font_keli_v = load_font(kai_paths, 168)
    for idx, ch in enumerate(("克", "立", "樓")):
        cy_ch = 468 + idx * 198
        # Crisp cast shadow for strong daylight contrast
        dkc.text((W_kv // 2 + 6, cy_ch + 8), ch, font=font_keli_v, fill=(76, 68, 52), anchor="mm",
                 stroke_width=4, stroke_fill=(76, 68, 52))
        # Burnished bronze-gold letter body
        dkc.text((W_kv // 2, cy_ch), ch, font=font_keli_v, fill=(138, 104, 34), anchor="mm",
                 stroke_width=4, stroke_fill=(96, 70, 22))
        dkc.text((W_kv // 2 - 2, cy_ch - 2), ch, font=font_keli_v, fill=(192, 152, 56), anchor="mm",
                 stroke_width=1, stroke_fill=(192, 152, 56))
        dkh.text((W_kv // 2, cy_ch), ch, font=font_keli_v, fill=242, anchor="mm",
                 stroke_width=4, stroke_fill=242)
        dkm.text((W_kv // 2, cy_ch), ch, font=font_keli_v, fill=205, anchor="mm",
                 stroke_width=4, stroke_fill=205)

    base[512:1024, 1024:1280, :3] = np.array(im_kvc.resize((256, 512), Image.Resampling.LANCZOS), dtype=np.uint8)
    height[512:1024, 1024:1280] = np.array(im_kvh.resize((256, 512), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    metal[512:1024, 1024:1280] = np.array(im_kvm.resize((256, 512), Image.Resampling.LANCZOS), dtype=np.uint8)
    gloss[512:1024, 1024:1280] = np.where(metal[512:1024, 1024:1280] > 40, 175, 58).astype(np.uint8)
    snow_rm[512:1024, 1024:1280] = 255

    # 7. PLAQUE_JIANWEN_VERT (px: 1280..1536, py: 512..1024) -> u: 0.625..0.75, v: 0.50..0.75
    # Jianwen Hall East corner tower upper diagonal parapet: gridded cream granite + vertical GOLD "建 文 樓"
    W_jv, H_jv = 512, 1024
    im_jvc = Image.new("RGB", (W_jv, H_jv), (212, 207, 194))
    im_jvh = Image.new("L", (W_jv, H_jv), 144)
    im_jvm = Image.new("L", (W_jv, H_jv), 0)
    njv = make_noise(H_jv, W_jv, 701, blur=1.5)
    ajv = np.array(im_jvc, dtype=np.float32)
    ajv[:, :, 0] += (njv - 0.5) * 12
    ajv[:, :, 1] += (njv - 0.5) * 11
    ajv[:, :, 2] += (njv - 0.5) * 10
    im_jvc = Image.fromarray(np.clip(ajv, 0, 255).astype(np.uint8), mode="RGB")
    djvc = ImageDraw.Draw(im_jvc)
    djvh = ImageDraw.Draw(im_jvh)
    djvm = ImageDraw.Draw(im_jvm)

    for yj in range(128, H_jv, 128):
        djvc.line([(0, yj), (W_jv, yj)], fill=(178, 173, 160), width=4)
        djvh.line([(0, yj), (W_jv, yj)], fill=84, width=4)
    for xj in range(128, W_jv, 128):
        djvc.line([(xj, 0), (xj, H_jv)], fill=(182, 177, 164), width=3)
        djvh.line([(xj, 0), (xj, H_jv)], fill=90, width=3)

    font_jw_v = load_font(kai_paths, 198)
    for idx, ch in enumerate(("建", "文", "樓")):
        cy_ch = 220 + idx * 285
        djvc.text((W_jv // 2 + 7, cy_ch + 9), ch, font=font_jw_v, fill=(104, 86, 48), anchor="mm",
                  stroke_width=5, stroke_fill=(104, 86, 48))
        djvc.text((W_jv // 2, cy_ch), ch, font=font_jw_v, fill=(182, 138, 34), anchor="mm",
                  stroke_width=5, stroke_fill=(146, 106, 22))
        djvc.text((W_jv // 2 - 2, cy_ch - 2), ch, font=font_jw_v, fill=(228, 186, 68), anchor="mm",
                  stroke_width=2, stroke_fill=(228, 186, 68))
        djvh.text((W_jv // 2, cy_ch), ch, font=font_jw_v, fill=244, anchor="mm",
                  stroke_width=5, stroke_fill=244)
        djvm.text((W_jv // 2, cy_ch), ch, font=font_jw_v, fill=218, anchor="mm",
                  stroke_width=5, stroke_fill=218)

    base[512:1024, 1280:1536, :3] = np.array(im_jvc.resize((256, 512), Image.Resampling.LANCZOS), dtype=np.uint8)
    height[512:1024, 1280:1536] = np.array(im_jvh.resize((256, 512), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    metal[512:1024, 1280:1536] = np.array(im_jvm.resize((256, 512), Image.Resampling.LANCZOS), dtype=np.uint8)
    gloss[512:1024, 1280:1536] = np.where(metal[512:1024, 1280:1536] > 40, 185, 58).astype(np.uint8)
    snow_rm[512:1024, 1280:1536] = 255

    # 8. PLAQUE_KELI_CONF (px: 1536..2048, py: 512..768) -> u: 0.75..1.00, v: 0.625..0.75
    # Keli Hall West wall: "廈門大學會議中心" horizontal dark bronze lettering + lower dentil band!
    W_kc, H_kc = 1024, 512
    im_kcc = Image.new("RGB", (W_kc, H_kc), (218, 212, 194))
    im_kch = Image.new("L", (W_kc, H_kc), 140)
    im_kcm = Image.new("L", (W_kc, H_kc), 0)
    dkcc = ImageDraw.Draw(im_kcc)
    dkch = ImageDraw.Draw(im_kch)
    dkcm = ImageDraw.Draw(im_kcm)
    # Subtle cream ceramic tile lines
    for yj in range(32, H_kc, 32):
        dkcc.line([(0, yj), (W_kc, yj)], fill=(198, 192, 174), width=2)
    font_conf = load_font(kai_paths, 106)
    txt_conf = "廈門大學會議中心"
    dkcc.text((W_kc // 2 + 4, 180 + 5), txt_conf, font=font_conf, fill=(116, 108, 92), anchor="mm",
              stroke_width=3, stroke_fill=(116, 108, 92))
    dkcc.text((W_kc // 2, 180), txt_conf, font=font_conf, fill=(52, 44, 34), anchor="mm",
              stroke_width=3, stroke_fill=(52, 44, 34))
    dkch.text((W_kc // 2, 180), txt_conf, font=font_conf, fill=232, anchor="mm",
              stroke_width=3, stroke_fill=232)
    dkcm.text((W_kc // 2, 180), txt_conf, font=font_conf, fill=160, anchor="mm",
              stroke_width=3, stroke_fill=160)
    # Dark datum stripe + 4 rhythmic square-circle medallions along bottom
    dkcc.rectangle([0, 368, W_kc, 396], fill=(56, 64, 68))
    dkch.rectangle([0, 368, W_kc, 396], fill=92)
    for mx in (148, 392, 636, 880):
        draw_square_circle_medallion(dkcc, dkch, mx, 382, 54)

    base[512:768, 1536:2048, :3] = np.array(im_kcc.resize((512, 256), Image.Resampling.LANCZOS), dtype=np.uint8)
    height[512:768, 1536:2048] = np.array(im_kch.resize((512, 256), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    metal[512:768, 1536:2048] = np.array(im_kcm.resize((512, 256), Image.Resampling.LANCZOS), dtype=np.uint8)
    gloss[512:768, 1536:2048] = np.where(metal[512:768, 1536:2048] > 40, 150, 56).astype(np.uint8)
    snow_rm[512:768, 1536:2048] = 255

    # 9. KELI_DENTIL_BAND (px: 1536..2048, py: 768..1024) -> u: 0.75..1.00, v: 0.50..0.625
    # Keli Hall lower podium warm cream tile band with iconic dark datum + square-circle reliefs
    W_kd, H_kd = 1024, 512
    im_kdc = Image.new("RGB", (W_kd, H_kd), (218, 212, 194))
    im_kdh = Image.new("L", (W_kd, H_kd), 140)
    dkdc = ImageDraw.Draw(im_kdc)
    dkdh = ImageDraw.Draw(im_kdh)
    for yj in range(32, H_kd, 32):
        dkdc.line([(0, yj), (W_kd, yj)], fill=(198, 192, 174), width=2)
    dkdc.rectangle([0, 232, W_kd, 278], fill=(54, 62, 66))
    dkdh.rectangle([0, 232, W_kd, 278], fill=86)
    for mx in (128, 384, 640, 896):
        draw_square_circle_medallion(dkdc, dkdh, mx, 255, 76)
    base[768:1024, 1536:2048, :3] = np.array(im_kdc.resize((512, 256), Image.Resampling.LANCZOS), dtype=np.uint8)
    height[768:1024, 1536:2048] = np.array(im_kdh.resize((512, 256), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    gloss[768:1024, 1536:2048] = 56
    snow_rm[768:1024, 1536:2048] = 255

    # =========================================================================
    # ROW 2 (py: 1024..1536, v: 0.25..0.50) — FLAT ROOFS, STUCCO, PLINTH, SHUTTERS
    # =========================================================================

    # 10. ROOF_FLAT_TERRA (px: 0..512, py: 1024..1536) -> u: 0.00..0.25, v: 0.25..0.50
    # Science Hall signature matte terracotta-red waterproof flat roof membrane (01_科学楼!)
    nft1 = make_noise(512, 512, 1001, blur=1.2)
    nft2 = make_noise(512, 512, 1002, blur=8.0)
    tr = 186.0 + (nft1 - 0.5) * 14 + (nft2 - 0.5) * 18
    tg = 98.0 + (nft1 - 0.5) * 10 + (nft2 - 0.5) * 12
    tb = 82.0 + (nft1 - 0.5) * 9 + (nft2 - 0.5) * 10
    th = 0.52 + (nft1 - 0.5) * 0.05
    # Crisp waterproof membrane expansion seams
    for s in range(64, 512, 64):
        tr[s:s + 2, :] -= 18
        tg[s:s + 2, :] -= 12
        tb[s:s + 2, :] -= 10
        th[s:s + 2, :] = 0.38
        tr[:, s:s + 2] -= 14
        tg[:, s:s + 2] -= 9
        tb[:, s:s + 2] -= 8
        th[:, s:s + 2] = 0.40
    base[1024:1536, 0:512, 0] = np.clip(tr, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(tg, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(tb, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = th
    gloss[1024:1536, 0:512] = 34

    # 11. CREAM_STUCCO_CLEAN (px: 512..1024, py: 1024..1536) -> u: 0.25..0.50, v: 0.25..0.50
    # Warm off-white parapets, Guoguang stepped transverse gables, Science Hall trim & penthouses
    nc1 = make_noise(512, 512, 1101, blur=1.0)
    nc2 = make_noise(512, 512, 1102, blur=5.0)
    cr = 222.0 + (nc1 - 0.5) * 10 + (nc2 - 0.5) * 8
    cg = 218.0 + (nc1 - 0.5) * 10 + (nc2 - 0.5) * 8
    cb = 208.0 + (nc1 - 0.5) * 9 + (nc2 - 0.5) * 7
    ch = 0.54 + (nc1 - 0.5) * 0.04
    for yj in (128, 256, 384):
        cr[yj:yj + 2, :] -= 12
        cg[yj:yj + 2, :] -= 12
        cb[yj:yj + 2, :] -= 11
        ch[yj:yj + 2, :] = 0.44
    base[1024:1536, 512:1024, 0] = np.clip(cr, 0, 255).astype(np.uint8)
    base[1024:1536, 512:1024, 1] = np.clip(cg, 0, 255).astype(np.uint8)
    base[1024:1536, 512:1024, 2] = np.clip(cb, 0, 255).astype(np.uint8)
    height[1024:1536, 512:1024] = ch
    gloss[1024:1536, 512:1024] = 44

    # 12. GRANITE_PLINTH_DARK (px: 1024..1536, py: 1024..1536) -> u: 0.50..0.75, v: 0.25..0.50
    # Heavy dark-gray Fujian granite foundation plinth & entrance steps
    np1 = make_noise(512, 512, 1201, blur=0.8)
    pr = np.full((512, 512), 118.0, dtype=np.float32) + (np1 - 0.5) * 20
    pg = np.full((512, 512), 118.0, dtype=np.float32) + (np1 - 0.5) * 20
    pb = np.full((512, 512), 114.0, dtype=np.float32) + (np1 - 0.5) * 18
    ph = np.full((512, 512), 0.62, dtype=np.float32) + (np1 - 0.5) * 0.07
    rng_p = np.random.default_rng(1202)
    for row in range(8):
        y0, y1 = row * 64, (row + 1) * 64
        off = 64 if (row % 2 == 1) else 0
        for col in range(-1, 5):
            x0, x1 = max(0, col * 128 + off), min(512, (col + 1) * 128 + off)
            if x1 <= x0:
                continue
            dt = rng_p.uniform(-10, 10)
            pr[y0:y1, x0:x1] += dt
            pg[y0:y1, x0:x1] += dt
            pb[y0:y1, x0:x1] += dt * 0.96
            if x0 > 0:
                pr[y0:y1, x0:min(512, x0 + 3)] -= 28
                pg[y0:y1, x0:min(512, x0 + 3)] -= 28
                pb[y0:y1, x0:min(512, x0 + 3)] -= 26
                ph[y0:y1, x0:min(512, x0 + 3)] = 0.22
        pr[y0:y0 + 3, :] -= 30
        pg[y0:y0 + 3, :] -= 30
        pb[y0:y0 + 3, :] -= 28
        ph[y0:y0 + 3, :] = 0.20
    base[1024:1536, 1024:1536, 0] = np.clip(pr, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:1536, 1] = np.clip(pg, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:1536, 2] = np.clip(pb, 0, 255).astype(np.uint8)
    height[1024:1536, 1024:1536] = ph
    gloss[1024:1536, 1024:1536] = 60

    # 13. CRIMSON_SHUTTER_TRIM (px: 1536..2048, py: 1024..1536) -> u: 0.75..1.00, v: 0.25..0.50
    # Historic Jiageng deep crimson wooden louver shutters & frames (Guoguang 1-3)
    ns1 = make_noise(512, 512, 1301, blur=0.8)
    slat = ((yy * 32.0) % 1.0)
    sr = 122.0 + (1.0 - slat) * 24 + (ns1 - 0.5) * 12
    sg = 44.0 + (1.0 - slat) * 10 + (ns1 - 0.5) * 8
    sb = 40.0 + (1.0 - slat) * 8 + (ns1 - 0.5) * 7
    sh = 0.35 + (1.0 - slat) * 0.42
    # Vertical wood frame stiles
    for x0, x1 in ((0, 28), (242, 270), (484, 512)):
        sr[:, x0:x1] = 108
        sg[:, x0:x1] = 38
        sb[:, x0:x1] = 34
        sh[:, x0:x1] = 0.76
    base[1024:1536, 1536:2048, 0] = np.clip(sr, 0, 255).astype(np.uint8)
    base[1024:1536, 1536:2048, 1] = np.clip(sg, 0, 255).astype(np.uint8)
    base[1024:1536, 1536:2048, 2] = np.clip(sb, 0, 255).astype(np.uint8)
    height[1024:1536, 1536:2048] = sh
    gloss[1024:1536, 1536:2048] = 82
    snow_rm[1024:1536, 1536:2048] = 255

    # =========================================================================
    # ROW 3 (py: 1536..2048, v: 0.00..0.25) — GLASS BACKING, LOBBY, ARCH BAY, METAL
    # =========================================================================

    # 14. GLASS_CURTAIN_BACK (px: 0..512, py: 1536..2048) -> u: 0.00..0.25, v: 0.00..0.25
    # Reflective architectural dark blue-gray gridded curtain glazing (NON-EMISSIVE!)
    ngl = make_noise(512, 512, 1401, blur=2.0)
    glr = 44.0 + (ngl - 0.5) * 14 + (1.0 - yy) * 18
    glg = 72.0 + (ngl - 0.5) * 16 + (1.0 - yy) * 24
    glb = 96.0 + (ngl - 0.5) * 18 + (1.0 - yy) * 28
    glh = np.full((512, 512), 0.44, dtype=np.float32)
    gl_met = np.full((512, 512), 45, dtype=np.uint8)
    gl_gls = np.full((512, 512), 205, dtype=np.uint8)
    gl_ct = np.full((512, 512), 145, dtype=np.uint8)
    # Crisp dark aluminum curtain mullions (6x4 grid)
    for xm in range(0, 512, 64):
        glr[:, xm:xm + 5] = 42; glg[:, xm:xm + 5] = 48; glb[:, xm:xm + 5] = 52
        glh[:, xm:xm + 5] = 0.72; gl_met[:, xm:xm + 5] = 170; gl_gls[:, xm:xm + 5] = 120; gl_ct[:, xm:xm + 5] = 20
    for ym in range(0, 512, 128):
        glr[ym:ym + 6, :] = 38; glg[ym:ym + 6, :] = 44; glb[ym:ym + 6, :] = 48
        glh[ym:ym + 6, :] = 0.75; gl_met[ym:ym + 6, :] = 170; gl_gls[ym:ym + 6, :] = 120; gl_ct[ym:ym + 6, :] = 20
    base[1536:2048, 0:512, 0] = np.clip(glr, 0, 255).astype(np.uint8)
    base[1536:2048, 0:512, 1] = np.clip(glg, 0, 255).astype(np.uint8)
    base[1536:2048, 0:512, 2] = np.clip(glb, 0, 255).astype(np.uint8)
    height[1536:2048, 0:512] = glh
    metal[1536:2048, 0:512] = gl_met
    coat[1536:2048, 0:512] = gl_ct
    gloss[1536:2048, 0:512] = gl_gls
    snow_rm[1536:2048, 0:512] = 255

    # 15. SHADOW_LOBBY_RECESS (px: 512..1024, py: 1536..2048) -> u: 0.25..0.50, v: 0.00..0.25
    # Deep shadowed entrance vestibule / pilotis soffit (Keli & Jianwen shaded entrances)
    nlb = make_noise(512, 512, 1501, blur=1.5)
    base[1536:2048, 512:1024, 0] = np.clip(48 + (nlb - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1536:2048, 512:1024, 1] = np.clip(46 + (nlb - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1536:2048, 512:1024, 2] = np.clip(44 + (nlb - 0.5) * 10, 0, 255).astype(np.uint8)
    height[1536:2048, 512:1024] = 0.45
    gloss[1536:2048, 512:1024] = 40
    snow_rm[1536:2048, 512:1024] = 255

    # 16. JIANWEN_ARCH_BAY_INFILL (px: 1024..1536, py: 1536..2048) -> u: 0.50..0.75, v: 0.00..0.25
    # Jianwen 1F pale sage-cream frosted arched arcade glazing + shallow segmental stone arch frame!
    im_ab = Image.new("RGB", (512, 512), (206, 198, 178))
    im_abh = Image.new("L", (512, 512), 164)
    dab = ImageDraw.Draw(im_ab)
    dabh = ImageDraw.Draw(im_abh)
    # Segmental arched opening filled with pleated pale sage-ivory frosted curtain glass
    dab.rectangle([28, 128, 484, 500], fill=(166, 186, 178))
    dab.pieslice([14, 24, 498, 250], 180, 360, fill=(166, 186, 178))
    dabh.rectangle([28, 128, 484, 500], fill=92)
    dabh.pieslice([14, 24, 498, 250], 180, 360, fill=92)
    # Subtle vertical curtain pleat ribs + arch trim shadow
    for xpl in range(44, 476, 18):
        dab.line([(xpl, 96), (xpl, 498)], fill=(148, 168, 160), width=3)
    dab.arc([14, 24, 498, 250], 180, 360, fill=(116, 112, 102), width=10)
    dab.rectangle([28, 128, 36, 500], fill=(116, 112, 102))
    dab.rectangle([476, 128, 484, 500], fill=(116, 112, 102))
    dab.rectangle([0, 486, 512, 512], fill=(116, 116, 112))
    base[1536:2048, 1024:1536, :3] = np.array(im_ab, dtype=np.uint8)
    height[1536:2048, 1024:1536] = np.array(im_abh, dtype=np.float32) / 255.0
    gloss[1536:2048, 1024:1536] = 115
    snow_rm[1536:2048, 1024:1536] = 255

    # 17. DARK_METAL_COPING (px: 1536..2048, py: 1536..2048) -> u: 0.75..1.00, v: 0.00..0.25
    # Dark architectural bronze-charcoal metal frames, copings, HVAC louvers & Keli relief frames
    nm1 = make_noise(512, 512, 1701, blur=1.0)
    base[1536:2048, 1536:2048, 0] = np.clip(62 + (nm1 - 0.5) * 12, 0, 255).astype(np.uint8)
    base[1536:2048, 1536:2048, 1] = np.clip(65 + (nm1 - 0.5) * 12, 0, 255).astype(np.uint8)
    base[1536:2048, 1536:2048, 2] = np.clip(68 + (nm1 - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1536:2048, 1536:2048] = 0.58 + (nm1 - 0.5) * 0.04
    metal[1536:2048, 1536:2048] = 165
    gloss[1536:2048, 1536:2048] = 128

    # =========================================================================
    # PACK & WRITE 5 CS2 PBR MAPS + STRICT ASSERTIONS
    # =========================================================================
    normal_rgb = height_to_opengl_normal(height, strength=3.4)

    mask_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask_rgba[:, :, 0] = metal
    mask_rgba[:, :, 1] = coat
    mask_rgba[:, :, 2] = 0  # CS2 spec: Blue channel MUST be 0
    mask_rgba[:, :, 3] = gloss

    ctrl_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl_rgba[:, :, 3] = snow_rm

    # MANDATORY CS2 v1.7.0f1 ASSERTIONS
    assert int(emis.max()) == 0, f"Emissive MUST be pure black (0,0,0), got max={int(emis.max())}"
    assert int(mask_rgba[:, :, 2].max()) == 0, "MaskMap B channel MUST be 0!"

    outputs = [
        (f"{ASSET_NAME}_BaseColor.png", Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png", Image.fromarray(normal_rgb, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png", Image.fromarray(mask_rgba, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl_rgba, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png", Image.fromarray(emis, mode="RGB")),
    ]

    for fname, img in outputs:
        out_p = os.path.join(OUT_DIR, fname)
        bak_p = os.path.join(SRC_BACKUP_DIR, fname)
        img.save(out_p, format="PNG")
        shutil.copy2(out_p, bak_p)
        print(f"  [WROTE] {out_p} ({img.size[0]}x{img.size[1]} {img.mode})")

    print(f"[DONE] Generated 5 CS2 PBR maps for {ASSET_NAME} | emis_max={int(emis.max())} | mask_b_max={int(mask_rgba[:,:,2].max())}")


if __name__ == "__main__":
    build_textures()
