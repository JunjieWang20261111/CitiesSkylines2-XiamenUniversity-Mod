"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlas for P2B XMUSchoolOfEconomics
=========================================================================
Faithfully recreates every verified architectural material & landmark inscription
of Xiamen University's School of Economics Complex (经济学院大楼 / 经济楼,
blueprint b-409154035) from curated real-world photos and satellite imagery:
  - Crisp Fujian off-white stucco & horizontal-rusticated dressed white granite
  - Warm terracotta facing red-brick with crisp grey mortar joints
  - Signature Central Tower checkered red-brick & white-stone quoin pilasters
  - Warm orange-red Jiageng cylindrical terracotta pitched roof tiles
  - Emerald-olive waterproof flat roof terraces + terracotta roof pavers
  - Dedicated high-res plaques using C:\\Windows\\Fonts\\simkai.ttf:
      * Central Minnan curved gable plaque: XMU golden seal medallion + "經濟樓"
      * 3-Arch Portico frieze plaque: "廈門大學經濟學院" / "SCHOOL OF ECONOMICS"
      * West curved-corner rotunda vertical plaque: "經 / 濟 / 樓"
      * North wing planted green roof garden: "ECONOMICS"
  - Pure black _Emissive.png (max == 0) per CS2 v1.7.0f1 engine rule: StaticObject
    _Emissive defaults to DecorativeLight (24/7 ON at 500% HDR intensity), so all
    day/night window & portico lobby illumination is delegated cleanly to _Win.fbx!

Outputs (to 04_ProjectFiles/XMUSchoolOfEconomics and backup in 03_Texture_Sources/P2B_SchoolOfEconomics):
  XMUSchoolOfEconomics_BaseColor.png   (2048x2048 RGBA, Opacity in A)
  XMUSchoolOfEconomics_Normal.png      (2048x2048 RGB, OpenGL +Y)
  XMUSchoolOfEconomics_MaskMap.png     (2048x2048 RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  XMUSchoolOfEconomics_ControlMask.png (2048x2048 RGBA: RGB=0, A=SnowRemove 255=NoSnow)
  XMUSchoolOfEconomics_Emissive.png    (2048x2048 RGB, Pure Black 0,0,0 -> Zero Daytime Bloom)
"""

from __future__ import annotations

import math
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ASSET_NAME = "XMUSchoolOfEconomics"
SIZE = 2048

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME)
SRC_BACKUP_DIR = os.path.join(PROJECT_ROOT, "03_Texture_Sources", "P2B_SchoolOfEconomics")


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 3.2) -> np.ndarray:
    """Convert float32 height map [0..1] to OpenGL (+Y up) RGB uint8 normal map."""
    gx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y up: positive slope downward in image rows -> +ny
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


def draw_bold_text(draw: ImageDraw.ImageDraw, pos: tuple[float, float], text: str, font, fill, anchor="mm", stroke_w: int = 1):
    draw.text(pos, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke_w, stroke_fill=fill)


def build_textures():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(SRC_BACKUP_DIR, exist_ok=True)

    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255  # 100% opaque
    height = np.full((SIZE, SIZE), 0.5, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 48, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # =========================================================================
    # ROW 0 (py: 0..512, v: 0.75..1.00)
    # =========================================================================

    # -------------------------------------------------------------------------
    # A. WHITE_STUCCO (px: 0..512, py: 0..512) -> u: 0.00..0.25, v: 0.75..1.00
    # Crisp Fujian warm off-white stucco facade plaster (calibrated to avoid blowout)
    # -------------------------------------------------------------------------
    nf = make_noise(512, 512, 101, blur=0.8)
    nm = make_noise(512, 512, 102, blur=5.0)
    r = 216 + (nf - 0.5) * 12 + (nm - 0.5) * 10
    g = 214 + (nf - 0.5) * 12 + (nm - 0.5) * 10
    b = 205 + (nf - 0.5) * 11 + (nm - 0.5) * 9
    h_st = 0.54 + (nf - 0.5) * 0.05
    # Subtle architectural expansion joints every 128 px
    for yj in (128, 256, 384):
        r[yj:yj + 2, :] -= 14
        g[yj:yj + 2, :] -= 14
        b[yj:yj + 2, :] -= 13
        h_st[yj:yj + 2, :] = 0.42
    base[0:512, 0:512, 0] = np.clip(r, 0, 255).astype(np.uint8)
    base[0:512, 0:512, 1] = np.clip(g, 0, 255).astype(np.uint8)
    base[0:512, 0:512, 2] = np.clip(b, 0, 255).astype(np.uint8)
    height[0:512, 0:512] = h_st
    gloss[0:512, 0:512] = 44

    # -------------------------------------------------------------------------
    # B. RED_BRICK (px: 512..1024, py: 0..512) -> u: 0.25..0.50, v: 0.75..1.00
    # Signature warm Minnan terracotta facing red brick with crisp mortar joints
    # -------------------------------------------------------------------------
    nbf = make_noise(512, 512, 201, blur=0.6)
    nbm = make_noise(512, 512, 202, blur=3.5)
    br = np.full((512, 512), 166.0, dtype=np.float32) + (nbf - 0.5) * 18 + (nbm - 0.5) * 14
    bg = np.full((512, 512), 75.0, dtype=np.float32) + (nbf - 0.5) * 12 + (nbm - 0.5) * 10
    bb = np.full((512, 512), 58.0, dtype=np.float32) + (nbf - 0.5) * 10 + (nbm - 0.5) * 8
    hb = np.full((512, 512), 0.64, dtype=np.float32) + (nbf - 0.5) * 0.07

    row_h, col_w = 16, 48
    rng_br = np.random.default_rng(203)
    for row in range(512 // row_h):
        y0, y1 = row * row_h, (row + 1) * row_h
        off = (col_w // 2) if (row % 2 == 1) else 0
        for col in range(-1, 512 // col_w + 2):
            x0 = max(0, col * col_w + off)
            x1 = min(512, (col + 1) * col_w + off)
            if x1 <= x0:
                continue
            tone = rng_br.uniform(-16.0, 15.0)
            br[y0:y1, x0:x1] += tone
            bg[y0:y1, x0:x1] += tone * 0.52
            bb[y0:y1, x0:x1] += tone * 0.42
            # Vertical mortar joint
            if x0 > 0:
                xm = min(512, x0 + 2)
                br[y0:y1, x0:xm] = 178
                bg[y0:y1, x0:xm] = 172
                bb[y0:y1, x0:xm] = 162
                hb[y0:y1, x0:xm] = 0.24
        # Horizontal mortar joint
        br[y0:y0 + 2, :] = 176
        bg[y0:y0 + 2, :] = 170
        bb[y0:y0 + 2, :] = 160
        hb[y0:y0 + 2, :] = 0.22

    base[0:512, 512:1024, 0] = np.clip(br, 0, 255).astype(np.uint8)
    base[0:512, 512:1024, 1] = np.clip(bg, 0, 255).astype(np.uint8)
    base[0:512, 512:1024, 2] = np.clip(bb, 0, 255).astype(np.uint8)
    height[0:512, 512:1024] = hb
    gloss[0:512, 512:1024] = 52

    # -------------------------------------------------------------------------
    # C. ROOF_JIAGENG_TILE (px: 1024..1536, py: 0..512) -> u: 0.50..0.75, v: 0.75..1.00
    # Warm orange-red Jiageng cylindrical terracotta barrel tiles (06 & satellite)
    # -------------------------------------------------------------------------
    xx = np.linspace(0, 1, 512, dtype=np.float32)[None, :]
    yy = np.linspace(0, 1, 512, dtype=np.float32)[:, None]
    nr = make_noise(512, 512, 301, blur=1.0)
    num_ribs = 28.0
    phase = (xx * num_ribs) % 1.0
    is_barrel = phase < 0.58
    barrel = np.where(is_barrel, np.sin(np.clip(phase / 0.58, 0, 1) * np.pi), 0.0)
    trough = np.where(~is_barrel, -0.35 * np.sin(np.clip((phase - 0.58) / 0.42, 0, 1) * np.pi), 0.0)
    course = (yy * 18.0) % 1.0
    h_rf = 0.40 + barrel * 0.44 + trough * 0.16 + (1.0 - course) * 0.16 + (nr - 0.5) * 0.04

    rr = np.where(is_barrel, 188 + barrel * 34, 150 + trough * 22) + (nr - 0.5) * 16 - (course > 0.90) * 28
    rg = np.where(is_barrel, 94 + barrel * 24, 68 + trough * 14) + (nr - 0.5) * 12 - (course > 0.90) * 20
    rb = np.where(is_barrel, 58 + barrel * 16, 44 + trough * 10) + (nr - 0.5) * 10 - (course > 0.90) * 14

    base[0:512, 1024:1536, 0] = np.clip(rr, 0, 255).astype(np.uint8)
    base[0:512, 1024:1536, 1] = np.clip(rg, 0, 255).astype(np.uint8)
    base[0:512, 1024:1536, 2] = np.clip(rb, 0, 255).astype(np.uint8)
    height[0:512, 1024:1536] = h_rf
    coat[0:512, 1024:1536] = np.where(is_barrel, 60, 20).astype(np.uint8)
    gloss[0:512, 1024:1536] = np.where(is_barrel, 108, 66).astype(np.uint8)

    # -------------------------------------------------------------------------
    # D. WHITE_STONE_BLOCKS (px: 1536..2048, py: 0..512) -> u: 0.75..1.00, v: 0.75..1.00
    # Dressed cream-white Fujian granite rusticated blocks (portico & curved prow)
    # -------------------------------------------------------------------------
    ns = make_noise(512, 512, 401, blur=0.9)
    sr = np.full((512, 512), 212.0, dtype=np.float32) + (ns - 0.5) * 16
    sg = np.full((512, 512), 208.0, dtype=np.float32) + (ns - 0.5) * 15
    sb = np.full((512, 512), 196.0, dtype=np.float32) + (ns - 0.5) * 14
    hs = np.full((512, 512), 0.60, dtype=np.float32) + (ns - 0.5) * 0.05
    rng_s = np.random.default_rng(402)
    for row in range(16):
        y0, y1 = row * 32, (row + 1) * 32
        off = 64 if (row % 2 == 1) else 0
        for col in range(-1, 6):
            x0, x1 = max(0, col * 128 + off), min(512, (col + 1) * 128 + off)
            if x1 <= x0:
                continue
            dt = rng_s.uniform(-6.0, 6.0)
            sr[y0:y1, x0:x1] += dt
            sg[y0:y1, x0:x1] += dt * 0.98
            sb[y0:y1, x0:x1] += dt * 0.94
            if x0 > 0:
                sr[y0:y1, x0:min(512, x0 + 2)] -= 24
                sg[y0:y1, x0:min(512, x0 + 2)] -= 24
                sb[y0:y1, x0:min(512, x0 + 2)] -= 22
                hs[y0:y1, x0:min(512, x0 + 2)] = 0.30
        sr[y0:y0 + 3, :] -= 28
        sg[y0:y0 + 3, :] -= 28
        sb[y0:y0 + 3, :] -= 25
        hs[y0:y0 + 3, :] = 0.25

    base[0:512, 1536:2048, 0] = np.clip(sr, 0, 255).astype(np.uint8)
    base[0:512, 1536:2048, 1] = np.clip(sg, 0, 255).astype(np.uint8)
    base[0:512, 1536:2048, 2] = np.clip(sb, 0, 255).astype(np.uint8)
    height[0:512, 1536:2048] = hs
    gloss[0:512, 1536:2048] = 64

    # =========================================================================
    # ROW 1 (py: 512..1024, v: 0.50..0.75) — SIGNATURE PLAQUES, QUOINS & GREEN ROOF
    # =========================================================================
    kai_paths = [r"C:\Windows\Fonts\simkai.ttf", r"C:\Windows\Fonts\STKAITI.TTF"]
    serif_paths = [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf", r"C:\Windows\Fonts\arialbd.ttf"]

    # -------------------------------------------------------------------------
    # E. GABLE_PLAQUE_MAIN (px: 0..512, py: 512..1024) -> u: 0.00..0.25, v: 0.50..0.75
    # Curved white stone central gable panel: XMU golden seal + "經濟樓"
    # -------------------------------------------------------------------------
    img_e = Image.new("RGB", (512, 512), (222, 220, 212))
    de = ImageDraw.Draw(img_e)
    he_img = Image.new("L", (512, 512), 140)
    dhe = ImageDraw.Draw(he_img)
    me_img = Image.new("L", (512, 512), 0)
    dme = ImageDraw.Draw(me_img)
    ee_img = Image.new("RGB", (512, 512), (0, 0, 0))
    dee = ImageDraw.Draw(ee_img)

    # Subtle plaster weathering & architectural panel lines
    ne_noise = make_noise(512, 512, 501, blur=1.5)
    e_arr = np.array(img_e, dtype=np.float32)
    e_arr[:, :, 0] += (ne_noise - 0.5) * 10
    e_arr[:, :, 1] += (ne_noise - 0.5) * 10
    e_arr[:, :, 2] += (ne_noise - 0.5) * 9
    img_e = Image.fromarray(np.clip(e_arr, 0, 255).astype(np.uint8))
    de = ImageDraw.Draw(img_e)

    # Circular Xiamen University Metallic Bronze-Gold Seal Medallion (aspect-compensated for 2.2:1 gable -> perfect circle!)
    # Rich antique bronze-gold (176, 130, 42) with deep dark bronze outline so it pops cleanly in bright CS2 daylight!
    mcx, mcy = 256, 178
    mr_x, mr_y = 26, 56  # Aspect compensation: 56 / 26 = 2.15 matches 12.1m / 5.5m gable ratio!
    de.ellipse([mcx - mr_x - 3, mcy - mr_y - 4, mcx + mr_x + 3, mcy + mr_y + 4], fill=(96, 86, 70))
    de.ellipse([mcx - mr_x, mcy - mr_y, mcx + mr_x, mcy + mr_y], fill=(176, 130, 42), outline=(58, 40, 14), width=4)
    de.ellipse([mcx - int(mr_x * 0.74), mcy - int(mr_y * 0.74), mcx + int(mr_x * 0.74), mcy + int(mr_y * 0.74)],
               fill=(206, 176, 102), outline=(72, 50, 18), width=3)
    de.ellipse([mcx - int(mr_x * 0.48), mcy - int(mr_y * 0.48), mcx + int(mr_x * 0.48), mcy + int(mr_y * 0.48)],
               fill=(146, 106, 34), outline=(52, 36, 14), width=2)
    de.polygon([(mcx, mcy - 18), (mcx - 8, mcy + 10), (mcx + 8, mcy + 10)], fill=(214, 186, 112))
    de.rectangle([mcx - 7, mcy + 8, mcx + 7, mcy + 17], fill=(64, 46, 18))
    dhe.ellipse([mcx - mr_x, mcy - mr_y, mcx + mr_x, mcy + mr_y], fill=215)
    dme.ellipse([mcx - mr_x, mcy - mr_y, mcx + mr_x, mcy + mr_y], fill=195)

    # Bold Traditional KaiTi Calligraphy "經濟樓" in high-contrast dark antique bronze with dark shadow outline
    txt_w, txt_h = 512, 190
    t_rgb = Image.new("RGBA", (txt_w, txt_h), (0, 0, 0, 0))
    t_shd = Image.new("RGBA", (txt_w, txt_h), (0, 0, 0, 0))
    t_msk = Image.new("L", (txt_w, txt_h), 0)
    dt_rgb, dt_shd, dt_msk = ImageDraw.Draw(t_rgb), ImageDraw.Draw(t_shd), ImageDraw.Draw(t_msk)
    f_gable = load_font(kai_paths, 132)
    for ch, cx_ch in [("經", 122), ("濟", 256), ("樓", 390)]:
        draw_bold_text(dt_shd, (cx_ch + 5, 98 + 5), ch, f_gable, (118, 114, 104, 255), stroke_w=4)
        # Crisp dark bronze outline + rich dark oxidized bronze-gold face (pops sharply in CS2 daylight!)
        dt_rgb.text((cx_ch, 98), ch, font=f_gable, fill=(52, 38, 18, 255), anchor="mm", stroke_width=5, stroke_fill=(28, 22, 14, 255))
        dt_rgb.text((cx_ch, 98), ch, font=f_gable, fill=(92, 68, 26, 255), anchor="mm", stroke_width=1, stroke_fill=(52, 38, 18, 255))
        draw_bold_text(dt_msk, (cx_ch, 98), ch, f_gable, 255, stroke_w=3)
    cond_w = 248  # 248 / 512 = 0.484x -> counteracts 2.15x gable stretch -> exact 1:1 crisp KaiTi glyphs!
    t_shd_c = t_shd.resize((cond_w, txt_h), Image.Resampling.LANCZOS)
    t_rgb_c = t_rgb.resize((cond_w, txt_h), Image.Resampling.LANCZOS)
    t_msk_c = t_msk.resize((cond_w, txt_h), Image.Resampling.LANCZOS)
    paste_x, paste_y = (512 - cond_w) // 2, 248
    img_e.paste(t_shd_c, (paste_x, paste_y), t_shd_c)
    img_e.paste(t_rgb_c, (paste_x, paste_y), t_rgb_c)
    he_img.paste(Image.new("L", (cond_w, txt_h), 235), (paste_x, paste_y), t_msk_c)
    me_img.paste(Image.new("L", (cond_w, txt_h), 175), (paste_x, paste_y), t_msk_c)

    base[512:1024, 0:512, :3] = np.array(img_e, dtype=np.uint8)
    height[512:1024, 0:512] = np.array(he_img, dtype=np.float32) / 255.0
    metal[512:1024, 0:512] = np.array(me_img, dtype=np.uint8)
    gloss[512:1024, 0:512] = np.where(np.array(me_img) > 40, 158, 52).astype(np.uint8)
    snow_rm[512:1024, 0:512] = 255

    # -------------------------------------------------------------------------
    # F1. PORTICO_PLAQUE_FRIEZE (px: 512..1280, py: 512..768) -> u: 0.25..0.625, v: 0.625..0.75
    # White granite portico entablature: "廈門大學經濟學院" / "SCHOOL OF ECONOMICS"
    # -------------------------------------------------------------------------
    fw, fh = 768, 256
    img_f1 = Image.new("RGB", (fw, fh), (218, 215, 205))
    nf1 = make_noise(fh, fw, 511, blur=1.2)
    f1_arr = np.array(img_f1, dtype=np.float32)
    f1_arr[:, :, 0] += (nf1 - 0.5) * 10
    f1_arr[:, :, 1] += (nf1 - 0.5) * 10
    f1_arr[:, :, 2] += (nf1 - 0.5) * 9
    img_f1 = Image.fromarray(np.clip(f1_arr, 0, 255).astype(np.uint8))
    df1 = ImageDraw.Draw(img_f1)
    hf1 = Image.new("L", (fw, fh), 140)
    dhf1 = ImageDraw.Draw(hf1)
    ef1 = Image.new("RGB", (fw, fh), (0, 0, 0))
    def1 = ImageDraw.Draw(ef1)

    # Subtle classical frieze top & bottom reveal lines
    df1.rectangle([0, 0, fw, 14], fill=(192, 188, 178))
    df1.rectangle([0, fh - 14, fw, fh], fill=(186, 182, 172))
    dhf1.rectangle([0, 0, fw, 14], fill=175)
    dhf1.rectangle([0, fh - 14, fw, fh], fill=175)

    # Chinese title line: "廈 門 大 學 經 濟 學 院" (high-contrast dark bronze on white Fujian granite!)
    mf1 = Image.new("L", (fw, fh), 0)
    dmf1 = ImageDraw.Draw(mf1)
    f_port_cn = load_font(kai_paths, 72)
    cn_title = "廈門大學經濟學院"
    cn_xs = np.linspace(112, fw - 112, len(cn_title))
    for ch, cx_ch in zip(cn_title, cn_xs):
        draw_bold_text(df1, (cx_ch + 2, 92 + 3), ch, f_port_cn, (132, 128, 118), stroke_w=2)
        df1.text((cx_ch, 92), ch, font=f_port_cn, fill=(52, 38, 18), anchor="mm", stroke_width=3, stroke_fill=(26, 20, 12))
        df1.text((cx_ch, 92), ch, font=f_port_cn, fill=(88, 64, 24), anchor="mm", stroke_width=1, stroke_fill=(44, 32, 16))
        draw_bold_text(dhf1, (cx_ch, 92), ch, f_port_cn, 230, stroke_w=2)
        draw_bold_text(dmf1, (cx_ch, 92), ch, f_port_cn, 175, stroke_w=2)

    # English subtitle line: "SCHOOL OF ECONOMICS"
    f_port_en = load_font(serif_paths, 44)
    en_title = "SCHOOL OF ECONOMICS"
    draw_bold_text(df1, (fw // 2 + 2, 176 + 2), en_title, f_port_en, (132, 128, 118), stroke_w=1)
    df1.text((fw // 2, 176), en_title, font=f_port_en, fill=(54, 40, 18), anchor="mm", stroke_width=2, stroke_fill=(28, 22, 14))
    df1.text((fw // 2, 176), en_title, font=f_port_en, fill=(92, 68, 26), anchor="mm", stroke_width=0)
    draw_bold_text(dhf1, (fw // 2, 176), en_title, f_port_en, 220, stroke_w=1)
    draw_bold_text(dmf1, (fw // 2, 176), en_title, f_port_en, 175, stroke_w=1)

    base[512:768, 512:1280, :3] = np.array(img_f1, dtype=np.uint8)
    height[512:768, 512:1280] = np.array(hf1, dtype=np.float32) / 255.0
    metal[512:768, 512:1280] = np.array(mf1, dtype=np.uint8)
    gloss[512:768, 512:1280] = np.where(np.array(mf1) > 40, 155, 68).astype(np.uint8)
    snow_rm[512:768, 512:1280] = 255

    # -------------------------------------------------------------------------
    # F2. ROOF_ECONOMICS_GARDEN (px: 512..1280, py: 768..1024) -> u: 0.25..0.625, v: 0.50..0.625
    # Authentic North Wing planted roof garden spelling "ECONOMICS" (satellite view!)
    # -------------------------------------------------------------------------
    ngf = make_noise(256, 768, 521, blur=1.2)
    ngm = make_noise(256, 768, 522, blur=4.0)
    gr = np.full((256, 768), 96.0, dtype=np.float32) + (ngf - 0.5) * 28 + (ngm - 0.5) * 18
    gg = np.full((256, 768), 124.0, dtype=np.float32) + (ngf - 0.5) * 32 + (ngm - 0.5) * 22
    gb = np.full((256, 768), 64.0, dtype=np.float32) + (ngf - 0.5) * 18 + (ngm - 0.5) * 14
    img_f2 = Image.fromarray(np.stack([np.clip(gr, 0, 255), np.clip(gg, 0, 255), np.clip(gb, 0, 255)], axis=-1).astype(np.uint8))
    df2 = ImageDraw.Draw(img_f2)
    hf2 = Image.new("L", (768, 256), 125)
    dhf2 = ImageDraw.Draw(hf2)

    # Crisp stone garden border frame
    df2.rectangle([6, 6, 761, 249], outline=(196, 192, 180), width=12)
    df2.rectangle([22, 22, 745, 233], outline=(138, 152, 92), width=6)

    # Clipped dark-emerald shrub lettering "ECONOMICS" (proportionally kerned!)
    f_eco_roof = load_font([r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\georgiab.ttf"], 104)
    draw_bold_text(df2, (384, 128), "ECONOMICS", f_eco_roof, (44, 78, 36), stroke_w=4)
    draw_bold_text(dhf2, (384, 128), "ECONOMICS", f_eco_roof, 210, stroke_w=4)

    # Organic leaf texture modulation over lettering so it looks planted, not painted
    f2_arr = np.array(img_f2, dtype=np.float32)
    f2_arr[:, :, 0] += (ngf - 0.5) * 18
    f2_arr[:, :, 1] += (ngf - 0.5) * 24
    f2_arr[:, :, 2] += (ngf - 0.5) * 12
    base[768:1024, 512:1280, :3] = np.clip(f2_arr, 0, 255).astype(np.uint8)
    height[768:1024, 512:1280] = np.array(hf2, dtype=np.float32) / 255.0
    gloss[768:1024, 512:1280] = 32

    # -------------------------------------------------------------------------
    # G. WEST_PROW_PLAQUE_VERT (px: 1280..1536, py: 512..1024) -> u: 0.625..0.75, v: 0.50..0.75
    # Curved white-granite corner prow vertically inscribed "經 / 濟 / 樓" (Photo 06!)
    # -------------------------------------------------------------------------
    gw, gh = 256, 512
    ngp = make_noise(gh, gw, 531, blur=0.9)
    pr = np.full((gh, gw), 214.0, dtype=np.float32) + (ngp - 0.5) * 14
    pg = np.full((gh, gw), 212.0, dtype=np.float32) + (ngp - 0.5) * 14
    pb = np.full((gh, gw), 204.0, dtype=np.float32) + (ngp - 0.5) * 12
    hp = np.full((gh, gw), 0.58, dtype=np.float32)
    # Horizontal architectural stone cladding courses (matching photo 06!)
    for yr in range(0, gh, 24):
        pr[yr:yr + 2, :] -= 22
        pg[yr:yr + 2, :] -= 22
        pb[yr:yr + 2, :] -= 20
        hp[yr:yr + 2, :] = 0.30
    img_g = Image.fromarray(np.stack([np.clip(pr, 0, 255), np.clip(pg, 0, 255), np.clip(pb, 0, 255)], axis=-1).astype(np.uint8))
    dg = ImageDraw.Draw(img_g)
    hg_im = Image.fromarray(np.clip(hp * 255, 0, 255).astype(np.uint8))
    dhg = ImageDraw.Draw(hg_im)
    eg_im = Image.new("RGB", (gw, gh), (0, 0, 0))
    deg = ImageDraw.Draw(eg_im)

    mg_im = Image.new("L", (gw, gh), 0)
    dmg = ImageDraw.Draw(mg_im)
    f_vert = load_font(kai_paths, 102)
    for ch, cy_ch in [("經", 122), ("濟", 252), ("樓", 384)]:
        draw_bold_text(dg, (gw // 2 + 4, cy_ch + 4), ch, f_vert, (126, 124, 118), stroke_w=3)
        dg.text((gw // 2, cy_ch), ch, font=f_vert, fill=(48, 36, 18), anchor="mm", stroke_width=4, stroke_fill=(24, 18, 12))
        dg.text((gw // 2, cy_ch), ch, font=f_vert, fill=(84, 62, 24), anchor="mm", stroke_width=1, stroke_fill=(44, 32, 16))
        draw_bold_text(dhg, (gw // 2, cy_ch), ch, f_vert, 240, stroke_w=3)
        draw_bold_text(dmg, (gw // 2, cy_ch), ch, f_vert, 175, stroke_w=3)

    base[512:1024, 1280:1536, :3] = np.array(img_g, dtype=np.uint8)
    height[512:1024, 1280:1536] = np.array(hg_im, dtype=np.float32) / 255.0
    metal[512:1024, 1280:1536] = np.array(mg_im, dtype=np.uint8)
    gloss[512:1024, 1280:1536] = np.where(np.array(mg_im) > 40, 155, 62).astype(np.uint8)
    snow_rm[512:1024, 1280:1536] = 255

    # -------------------------------------------------------------------------
    # H1. QUOIN_PILASTER (px: 1536..1792, py: 512..1024) -> u: 0.75..0.875, v: 0.50..0.75
    # Iconic Central Tower corner framing: red brick core + alternating white-stone quoins
    # -------------------------------------------------------------------------
    img_q = Image.new("RGB", (256, 512), (164, 74, 58))
    dq = ImageDraw.Draw(img_q)
    hq = Image.new("L", (256, 512), 145)
    dhq = ImageDraw.Draw(hq)
    # Draw subtle mortar lines across red-brick core
    for y in range(0, 512, 16):
        dq.line([(0, y), (256, y)], fill=(182, 174, 164), width=2)
    # Alternating crisp white-granite corner quoin tooth blocks along BOTH edges!
    step_q = 32
    for idx, y in enumerate(range(0, 512, step_q)):
        if idx % 2 == 0:
            # Wide quoin tooth reaching inward
            dq.rectangle([0, y + 2, 78, y + step_q - 2], fill=(224, 222, 214), outline=(165, 162, 152), width=2)
            dq.rectangle([178, y + 2, 255, y + step_q - 2], fill=(224, 222, 214), outline=(165, 162, 152), width=2)
            dhq.rectangle([0, y + 2, 78, y + step_q - 2], fill=210)
            dhq.rectangle([178, y + 2, 255, y + step_q - 2], fill=210)
        else:
            # Narrow edge quoin block
            dq.rectangle([0, y + 2, 42, y + step_q - 2], fill=(216, 214, 206), outline=(165, 162, 152), width=2)
            dq.rectangle([214, y + 2, 255, y + step_q - 2], fill=(216, 214, 206), outline=(165, 162, 152), width=2)
            dhq.rectangle([0, y + 2, 42, y + step_q - 2], fill=190)
            dhq.rectangle([214, y + 2, 255, y + step_q - 2], fill=190)
    nq = make_noise(512, 256, 541, blur=0.8)
    q_arr = np.array(img_q, dtype=np.float32)
    q_arr += (nq[:, :, None] - 0.5) * 14
    base[512:1024, 1536:1792, :3] = np.clip(q_arr, 0, 255).astype(np.uint8)
    height[512:1024, 1536:1792] = np.array(hq, dtype=np.float32) / 255.0
    gloss[512:1024, 1536:1792] = 56

    # -------------------------------------------------------------------------
    # H2. GREEN_ROOF_DECK (px: 1792..2048, py: 512..1024) -> u: 0.875..1.00, v: 0.50..0.75
    # Authentic emerald-olive waterproof roof deck (Photo 05 & satellite)
    # -------------------------------------------------------------------------
    ngr1 = make_noise(512, 256, 551, blur=1.0)
    ngr2 = make_noise(512, 256, 552, blur=6.0)
    grr = 94 + (ngr1 - 0.5) * 14 + (ngr2 - 0.5) * 16
    grg = 128 + (ngr1 - 0.5) * 16 + (ngr2 - 0.5) * 18
    grb = 72 + (ngr1 - 0.5) * 12 + (ngr2 - 0.5) * 14
    hgr = 0.50 + (ngr1 - 0.5) * 0.04
    # Subtle roof membrane panel seams
    for y in range(64, 512, 64):
        grr[y:y + 2, :] -= 14
        grg[y:y + 2, :] -= 16
        grb[y:y + 2, :] -= 10
        hgr[y:y + 2, :] = 0.42
    base[512:1024, 1792:2048, 0] = np.clip(grr, 0, 255).astype(np.uint8)
    base[512:1024, 1792:2048, 1] = np.clip(grg, 0, 255).astype(np.uint8)
    base[512:1024, 1792:2048, 2] = np.clip(grb, 0, 255).astype(np.uint8)
    height[512:1024, 1792:2048] = hgr
    gloss[512:1024, 1792:2048] = 42

    # =========================================================================
    # ROW 2 (py: 1024..1536, v: 0.25..0.50) — TERRACES, PAVING, GREENERY, STEEL
    # =========================================================================

    # -------------------------------------------------------------------------
    # I. TERRACOTTA_TERRACE (px: 0..512, py: 1024..1536) -> u: 0.00..0.25, v: 0.25..0.50
    # Warm red-ochre square roof/terrace & portico step pavers
    # -------------------------------------------------------------------------
    nt = make_noise(512, 512, 601, blur=1.0)
    tr = np.full((512, 512), 166.0, dtype=np.float32) + (nt - 0.5) * 18
    tg = np.full((512, 512), 102.0, dtype=np.float32) + (nt - 0.5) * 14
    tb = np.full((512, 512), 80.0, dtype=np.float32) + (nt - 0.5) * 12
    ht = np.full((512, 512), 0.58, dtype=np.float32) + (nt - 0.5) * 0.04
    rng_t = np.random.default_rng(602)
    step_t = 32
    for ry in range(0, 512, step_t):
        for rx in range(0, 512, step_t):
            dt = rng_t.uniform(-10.0, 10.0)
            tr[ry:ry + step_t, rx:rx + step_t] += dt
            tg[ry:ry + step_t, rx:rx + step_t] += dt * 0.72
            tb[ry:ry + step_t, rx:rx + step_t] += dt * 0.62
        tr[ry:ry + 2, :] -= 30
        tg[ry:ry + 2, :] -= 24
        tb[ry:ry + 2, :] -= 20
        ht[ry:ry + 2, :] = 0.28
    for rx in range(0, 512, step_t):
        tr[:, rx:rx + 2] -= 30
        tg[:, rx:rx + 2] -= 24
        tb[:, rx:rx + 2] -= 20
        ht[:, rx:rx + 2] = 0.28
    base[1024:1536, 0:512, 0] = np.clip(tr, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(tg, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(tb, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = ht
    gloss[1024:1536, 0:512] = 62

    # -------------------------------------------------------------------------
    # J. COURTYARD_PAVING (px: 512..1024, py: 1024..1536) -> u: 0.25..0.50, v: 0.25..0.50
    # Warm tan-grey courtyard brick paving (Photo 04)
    # -------------------------------------------------------------------------
    npv = make_noise(512, 512, 701, blur=0.9)
    vr = np.full((512, 512), 164.0, dtype=np.float32) + (npv - 0.5) * 18
    vg = np.full((512, 512), 152.0, dtype=np.float32) + (npv - 0.5) * 16
    vb = np.full((512, 512), 138.0, dtype=np.float32) + (npv - 0.5) * 14
    hv = np.full((512, 512), 0.56, dtype=np.float32)
    rng_v = np.random.default_rng(702)
    for row in range(32):
        y0, y1 = row * 16, (row + 1) * 16
        off = 16 if (row % 2 == 1) else 0
        for col in range(-1, 18):
            x0, x1 = max(0, col * 32 + off), min(512, (col + 1) * 32 + off)
            if x1 <= x0:
                continue
            dt = rng_v.uniform(-12.0, 12.0)
            vr[y0:y1, x0:x1] += dt
            vg[y0:y1, x0:x1] += dt * 0.94
            vb[y0:y1, x0:x1] += dt * 0.88
            if x0 > 0:
                vr[y0:y1, x0:min(512, x0 + 2)] -= 28
                vg[y0:y1, x0:min(512, x0 + 2)] -= 26
                vb[y0:y1, x0:min(512, x0 + 2)] -= 24
                hv[y0:y1, x0:min(512, x0 + 2)] = 0.26
        vr[y0:y0 + 2, :] -= 28
        vg[y0:y0 + 2, :] -= 26
        vb[y0:y0 + 2, :] -= 24
        hv[y0:y0 + 2, :] = 0.26
    base[1024:1536, 512:1024, 0] = np.clip(vr, 0, 255).astype(np.uint8)
    base[1024:1536, 512:1024, 1] = np.clip(vg, 0, 255).astype(np.uint8)
    base[1024:1536, 512:1024, 2] = np.clip(vb, 0, 255).astype(np.uint8)
    height[1024:1536, 512:1024] = hv
    gloss[1024:1536, 512:1024] = 44

    # -------------------------------------------------------------------------
    # K. COURTYARD_GREENERY (px: 1024..1536, py: 1024..1536) -> u: 0.50..0.75, v: 0.25..0.50
    # Lush subtropical courtyard lawns, shrub planters & roof foliage
    # -------------------------------------------------------------------------
    nl1 = make_noise(512, 512, 801, blur=1.0)
    nl2 = make_noise(512, 512, 802, blur=4.5)
    lr = 58 + (nl1 - 0.5) * 32 + (nl2 - 0.5) * 24
    lg = 104 + (nl1 - 0.5) * 44 + (nl2 - 0.5) * 32
    lb = 46 + (nl1 - 0.5) * 22 + (nl2 - 0.5) * 16
    base[1024:1536, 1024:1536, 0] = np.clip(lr, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:1536, 1] = np.clip(lg, 0, 255).astype(np.uint8)
    base[1024:1536, 1024:1536, 2] = np.clip(lb, 0, 255).astype(np.uint8)
    height[1024:1536, 1024:1536] = 0.45 + nl1 * 0.35
    gloss[1024:1536, 1024:1536] = 28

    # -------------------------------------------------------------------------
    # L. DARK_STEEL_FRAME (px: 1536..2048, py: 1024..1536) -> u: 0.75..1.00, v: 0.25..0.50
    # Architectural charcoal-slate steel (skybridge structure, skylight mullions, window frames)
    # -------------------------------------------------------------------------
    nmt = make_noise(512, 512, 901, blur=0.8)
    base[1024:1536, 1536:2048, 0] = np.clip(48 + (nmt - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1024:1536, 1536:2048, 1] = np.clip(56 + (nmt - 0.5) * 10, 0, 255).astype(np.uint8)
    base[1024:1536, 1536:2048, 2] = np.clip(64 + (nmt - 0.5) * 12, 0, 255).astype(np.uint8)
    height[1024:1536, 1536:2048] = 0.55 + (nmt - 0.5) * 0.03
    metal[1024:1536, 1536:2048] = 175
    gloss[1024:1536, 1536:2048] = 148
    snow_rm[1024:1536, 1536:2048] = 200

    # =========================================================================
    # ROW 3 (py: 1536..2048, v: 0.00..0.25) — TRIM, COPING, LOBBY, LOD FACADE BANDS
    # =========================================================================

    # -------------------------------------------------------------------------
    # M. WHITE_CORNICE_TRIM (px: 0..512, py: 1536..2048) -> u: 0.00..0.25, v: 0.00..0.25
    # Crisp bright cream-white architectural cornice, stringcourses & ridge molding
    # -------------------------------------------------------------------------
    nc = make_noise(512, 512, 1001, blur=1.0)
    cr = np.full((512, 512), 228.0, dtype=np.float32) + (nc - 0.5) * 10
    cg = np.full((512, 512), 226.0, dtype=np.float32) + (nc - 0.5) * 10
    cb = np.full((512, 512), 218.0, dtype=np.float32) + (nc - 0.5) * 9
    hc = np.full((512, 512), 0.62, dtype=np.float32)
    # Subtle classical cornice molding shadow groove near bottom
    cr[420:455, :] -= 22
    cg[420:455, :] -= 22
    cb[420:455, :] -= 20
    hc[420:455, :] = 0.35
    base[1536:2048, 0:512, 0] = np.clip(cr, 0, 255).astype(np.uint8)
    base[1536:2048, 0:512, 1] = np.clip(cg, 0, 255).astype(np.uint8)
    base[1536:2048, 0:512, 2] = np.clip(cb, 0, 255).astype(np.uint8)
    height[1536:2048, 0:512] = hc
    gloss[1536:2048, 0:512] = 68

    # -------------------------------------------------------------------------
    # N. CRIMSON_COPING (px: 512..1024, py: 1536..2048) -> u: 0.25..0.50, v: 0.00..0.25
    # Deep burgundy-terracotta parapet coping & roof fascia trim (Photo 05!)
    # -------------------------------------------------------------------------
    ncp = make_noise(512, 512, 1101, blur=1.0)
    base[1536:2048, 512:1024, 0] = np.clip(134 + (ncp - 0.5) * 14, 0, 255).astype(np.uint8)
    base[1536:2048, 512:1024, 1] = np.clip(52 + (ncp - 0.5) * 8, 0, 255).astype(np.uint8)
    base[1536:2048, 512:1024, 2] = np.clip(46 + (ncp - 0.5) * 8, 0, 255).astype(np.uint8)
    height[1536:2048, 512:1024] = 0.58 + (ncp - 0.5) * 0.04
    gloss[1536:2048, 512:1024] = 92

    # -------------------------------------------------------------------------
    # O. ENTRANCE_LOBBY_WARM (px: 1024..1536, py: 1536..2048) -> u: 0.50..0.75, v: 0.00..0.25
    # Realistic dark bronze/wood architectural doorway backing behind 3-arch portico!
    # ZERO baked yellow & ZERO emissive — native CS2 _Win.fbx lobby quads handle day/night!
    # -------------------------------------------------------------------------
    img_o = Image.new("RGB", (512, 512), (32, 32, 34))
    do = ImageDraw.Draw(img_o)
    ho = Image.new("L", (512, 512), 128)
    dho = ImageDraw.Draw(ho)

    # Deep dark architectural bronze/timber surround & 3 shaded dark-glass door bays
    do.rectangle([0, 0, 512, 512], fill=(34, 32, 32))
    for bx0, bx1 in ((28, 152), (176, 336), (360, 484)):
        # Deep dark slate glass backing (zero bright yellow in _BaseColor!)
        do.rectangle([bx0, 88, bx1, 476], fill=(24, 30, 36), outline=(22, 22, 24), width=6)
        # Subtle dark transom bar & understated brushed-bronze push-bar
        do.rectangle([bx0, 172, bx1, 186], fill=(32, 32, 34))
        do.rectangle([bx0 + 18, 332, bx1 - 18, 340], fill=(116, 94, 52))
        dho.rectangle([bx0, 88, bx1, 476], fill=95)
    # Traditional dark-wood vertical nameboard plaques on flanking pillars (Photo 02!)
    for px0 in (156, 340):
        do.rectangle([px0, 170, px0 + 16, 430], fill=(46, 32, 24), outline=(128, 102, 48), width=2)
    # Dark shaded upper transom backing behind _Win transom strip
    do.rectangle([28, 22, 484, 72], fill=(24, 30, 36), outline=(22, 22, 24), width=5)

    base[1536:2048, 1024:1536, :3] = np.array(img_o, dtype=np.uint8)
    height[1536:2048, 1024:1536] = np.array(ho, dtype=np.float32) / 255.0
    gloss[1536:2048, 1024:1536] = 135
    snow_rm[1536:2048, 1024:1536] = 255

    # -------------------------------------------------------------------------
    # P1. LOD_FACADE_BAND (px: 1536..1792, py: 1536..2048) -> u: 0.75..0.875, v: 0.00..0.25
    # Crisp banded window + white stucco + red-brick spandrel strip for LOD1/LOD2
    # (zero emissive -> never blooms in CS2 daylight!)
    # -------------------------------------------------------------------------
    img_p1 = Image.new("RGB", (256, 512), (216, 214, 206))
    dp1 = ImageDraw.Draw(img_p1)
    hp1 = Image.new("L", (256, 512), 150)
    dhp1 = ImageDraw.Draw(hp1)
    for fl in range(4):
        fy0 = fl * 128
        dp1.rectangle([0, fy0, 256, fy0 + 18], fill=(226, 224, 216))
        dp1.rectangle([0, fy0 + 18, 256, fy0 + 82], fill=(40, 52, 64))
        dhp1.rectangle([0, fy0 + 18, 256, fy0 + 82], fill=95)
        for col in range(4):
            wx0, wx1 = col * 64 + 6, (col + 1) * 64 - 6
            dp1.rectangle([wx0, fy0 + 22, wx1, fy0 + 78], fill=(48, 62, 78), outline=(176, 180, 184), width=2)
        dp1.rectangle([0, fy0 + 82, 256, fy0 + 128], fill=(164, 74, 58))
        for px_col in (0, 124, 248):
            dp1.rectangle([px_col, fy0, min(256, px_col + 10), fy0 + 128], fill=(224, 222, 214))

    base[1536:2048, 1536:1792, :3] = np.array(img_p1, dtype=np.uint8)
    height[1536:2048, 1536:1792] = np.array(hp1, dtype=np.float32) / 255.0
    gloss[1536:2048, 1536:1792] = 96

    # -------------------------------------------------------------------------
    # P2. COURTYARD_SHADOW_SOFFIT (px: 1792..2048, py: 1536..2048) -> u: 0.875..1.00, v: 0.00..0.25
    # Shaded coffered portico/arcade ceiling soffit (neutral off-white, zero emissive!)
    # -------------------------------------------------------------------------
    img_p2 = Image.new("RGB", (256, 512), (176, 172, 164))
    dp2 = ImageDraw.Draw(img_p2)
    for cy_l in (128, 384):
        dp2.rectangle([16, cy_l - 96, 240, cy_l + 96], outline=(146, 142, 134), width=8)
        dp2.ellipse([108, cy_l - 20, 148, cy_l + 20], fill=(196, 194, 188), outline=(132, 128, 120), width=3)
    base[1536:2048, 1792:2048, :3] = np.array(img_p2, dtype=np.uint8)
    height[1536:2048, 1792:2048] = 0.48
    gloss[1536:2048, 1792:2048] = 40
    snow_rm[1536:2048, 1792:2048] = 255

    # STRICT CS2 v1.7.0f1 INVARIANT: 100% pure black _Emissive.png (zero daytime HDR bloom!)
    emis[:, :, :] = 0
    assert int(emis.max()) == 0, "Emissive MUST be 100% pure black (max == 0)!"

    # =========================================================================
    # GENERATE NORMAL, MASKMAP, CONTROLMASK & WRITE ALL 5 CS2 MAPS
    # =========================================================================
    normal = height_to_opengl_normal(height, strength=3.4)

    mask = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask[:, :, 0] = metal
    mask[:, :, 1] = coat
    mask[:, :, 2] = 0  # CS2 strict rule: Blue channel MUST be 0
    mask[:, :, 3] = gloss

    ctrl = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl[:, :, 3] = snow_rm  # A=255 -> No Snow on shaded soffits & vertical plaques

    maps = [
        (f"{ASSET_NAME}_BaseColor.png", Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png", Image.fromarray(normal, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png", Image.fromarray(mask, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png", Image.fromarray(emis, mode="RGB")),
    ]

    for fname, im in maps:
        p_out = os.path.join(OUT_DIR, fname)
        p_bak = os.path.join(SRC_BACKUP_DIR, fname)
        im.save(p_out, format="PNG")
        shutil.copy2(p_out, p_bak)
        print(f"  [WROTE] {p_out} ({im.size[0]}x{im.size[1]} {im.mode})")

    print(f"[DONE] Generated 2048x2048 5-map CS2 PBR atlas for {ASSET_NAME}!")


if __name__ == "__main__":
    build_textures()
