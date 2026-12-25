"""
Generate 2048x2048 CS2 5-Map PBR Atlas for Upgraded Independent Prop: XMUTanKahKeeStatue
========================================================================================
Upgraded from v1 based on in-game CS2 visual review:
  1. Dedicated full 1024x1024 quadrant for the sculpted bronze statue, composited with
     REAL Cycles-baked Ambient Occlusion (statue_ao_bake.png) so every facial plane,
     suit lapel, button, pocket, hat crease & finger pops crisply in CS2 daylight!
  2. Calibrated oxidized antique bronze PBR (NOT Vantablack!):
       - Warm luminous weathered bronze-gray BaseColor (158, 150, 134) -> (68, 64, 54) in crevices
       - Realistic oxidized Metallic ~ 102 (0.40) so diffuse sunlight reveals all sculpture detail
       - AO-modulated satin Glossiness ~ 92..146 for subtle sunlit bronze highlights
  3. True metallic gilded gold lettering on granite pedestal (Metallic=210, Gloss=178)
     with pure-black _Emissive (max == 0) per CS2 v1.7.0f1 Static Object law (zero daytime glare!)
  4. Richer, more natural crimson flowerbed & dark manicured boxwood hedge
"""

import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ASSET_NAME = "XMUTanKahKeeStatue"
SIZE = 2048

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME)
SRC_BACKUP_DIR = os.path.join(PROJECT_ROOT, "03_Texture_Sources", "M1_TanKahKeeStatue")
AO_BAKE_PATH = os.path.join(SRC_BACKUP_DIR, "statue_ao_bake.png")


def height_to_opengl_normal(height_map: np.ndarray, strength: float = 3.2) -> np.ndarray:
    gx = (np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, gy, np.ones_like(height_map)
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


def make_red_granite(h: int, w: int, seed: int) -> np.ndarray:
    n1 = make_noise(h, w, seed, blur=0.5)
    n2 = make_noise(h, w, seed + 1, blur=2.8)
    speck = (make_noise(h, w, seed + 2, blur=0.0) > 0.89).astype(np.float32) * -20.0
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[:, :, 0] = np.clip(144 + (n1 - 0.5) * 22 + (n2 - 0.5) * 14 + speck, 0, 255).astype(np.uint8)
    rgb[:, :, 1] = np.clip(130 + (n1 - 0.5) * 20 + (n2 - 0.5) * 12 + speck, 0, 255).astype(np.uint8)
    rgb[:, :, 2] = np.clip(120 + (n1 - 0.5) * 18 + (n2 - 0.5) * 10 + speck, 0, 255).astype(np.uint8)
    return rgb


def build_statue_textures():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(SRC_BACKUP_DIR, exist_ok=True)

    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    height = np.full((SIZE, SIZE), 0.5, dtype=np.float32)
    metal = np.zeros((SIZE, SIZE), dtype=np.uint8)
    coat = np.zeros((SIZE, SIZE), dtype=np.uint8)
    gloss = np.full((SIZE, SIZE), 60, dtype=np.uint8)
    snow_rm = np.zeros((SIZE, SIZE), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    # =========================================================================
    # 1) PEDESTAL_FRONT (u: 0.0-0.5, v: 0.5-1.0) -> px [0:1024], py [0:1024]
    # =========================================================================
    g_front = Image.fromarray(make_red_granite(1024, 1024, seed=101), mode="RGB")
    df = ImageDraw.Draw(g_front)
    gold_mask_im = Image.new("L", (1024, 1024), 0)
    dg = ImageDraw.Draw(gold_mask_im)
    ef = Image.new("RGB", (1024, 1024), (0, 0, 0))
    def_draw = ImageDraw.Draw(ef)

    f_kai_title = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 108)
    f_song_date = load_font([r"C:\Windows\Fonts\STSONG.TTF", r"C:\Windows\Fonts\simsun.ttc"], 56)
    f_kai_motto = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 114)

    gold_col = (214, 178, 72)
    gold_shadow = (76, 62, 26)
    # CS2 v1.7.0f1 Zero-Emissive Law: pure black (0,0,0) prevents 24/7 DecorativeLight daytime bloom!
    gold_glow = (0, 0, 0)

    def draw_centered(draw_obj, y, text, font, fill, shadow=None):
        bbox = draw_obj.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (1024 - tw) // 2
        if shadow:
            draw_obj.text((x + 3, y + 3), text, font=font, fill=shadow)
        draw_obj.text((x, y), text, font=font, fill=fill)

    for y_pos, txt, fnt in [
        (210, "陳 嘉 庚", f_kai_title),
        (338, "1874—1961", f_song_date),
        (466, "華僑旗幟", f_kai_motto),
        (602, "民族光輝", f_kai_motto),
    ]:
        draw_centered(df, y_pos, txt, fnt, gold_col, gold_shadow)
        draw_centered(dg, y_pos, txt, fnt, 255)
        draw_centered(def_draw, y_pos, txt, fnt, gold_glow)

    gm = np.array(gold_mask_im, dtype=np.uint8) > 80
    base[0:1024, 0:1024, :3] = np.array(g_front, dtype=np.uint8)
    emis[0:1024, 0:1024, :] = np.array(ef, dtype=np.uint8)
    # Metallic gold leaf catches natural sunlight cleanly!
    metal[0:1024, 0:1024] = np.where(gm, 210, 0).astype(np.uint8)
    gloss[0:1024, 0:1024] = np.where(gm, 178, 92).astype(np.uint8)
    height[0:1024, 0:1024] = np.where(gm, 0.38, 0.52).astype(np.float32)  # Carved engraved depth!
    snow_rm[0:1024, 0:1024] = 255

    # =========================================================================
    # 2) PEDESTAL_BACK (u: 0.5-1.0, v: 0.5-1.0) -> px [1024:2048], py [0:1024]
    # =========================================================================
    g_back = Image.fromarray(make_red_granite(1024, 1024, seed=202), mode="RGB")
    db = ImageDraw.Draw(g_back)
    f_bio = load_font([r"C:\Windows\Fonts\STKAITI.TTF", r"C:\Windows\Fonts\simkai.ttf"], 42)
    bio_lines = [
        "陳嘉庚（1874—1961），福建同安人，著名",
        "愛國華僑領袖、企業家、教育家、慈善家、",
        "社會活動家。早年赴南洋經商，艱苦創業，",
        "心懷祖國，傾資興學。一九二一年創辦",
        "廈門大學，並創辦集美各級學校，倡導",
        "「誠毅」校訓與「自強不息，止於至善」",
        "精神。毛澤東主席譽其為「華僑旗幟，",
        "民族光輝」。今塑銅像於群賢樓前，永誌",
        "敬仰。",
        "                      廈門大學 敬立",
    ]
    for i, line in enumerate(bio_lines):
        db.text((104, 180 + i * 66), line, font=f_bio, fill=(202, 168, 78))

    base[0:1024, 1024:2048, :3] = np.array(g_back, dtype=np.uint8)
    gloss[0:1024, 1024:2048] = 92
    snow_rm[0:1024, 1024:2048] = 255

    # =========================================================================
    # 3) CURB_GRAY [0:512, 1024:1536] & PEDESTAL_SIDE [512:1024, 1024:1536]
    # =========================================================================
    nc = make_noise(512, 512, seed=303, blur=0.9)
    base[1024:1536, 0:512, 0] = np.clip(186 + (nc - 0.5) * 18, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 1] = np.clip(182 + (nc - 0.5) * 18, 0, 255).astype(np.uint8)
    base[1024:1536, 0:512, 2] = np.clip(174 + (nc - 0.5) * 16, 0, 255).astype(np.uint8)
    height[1024:1536, 0:512] = 0.52 + (nc - 0.5) * 0.08
    gloss[1024:1536, 0:512] = 58

    base[1024:1536, 512:1024, :3] = make_red_granite(512, 512, seed=304)
    gloss[1024:1536, 512:1024] = 92

    # =========================================================================
    # 4) HEDGE [0:410], FLOWERS [410:820], BRONZE_PLINTH [820:1024] at py [1536:2048]
    # =========================================================================
    # 4a. Manicured dark-green boxwood hedge
    nh1 = make_noise(512, 410, seed=404, blur=0.0)
    nh2 = make_noise(512, 410, seed=405, blur=2.2)
    base[1536:2048, 0:410, 0] = np.clip(34 + (nh1 - 0.5) * 26 + (nh2 - 0.5) * 18, 12, 82).astype(np.uint8)
    base[1536:2048, 0:410, 1] = np.clip(74 + (nh1 - 0.5) * 42 + (nh2 - 0.5) * 24, 28, 134).astype(np.uint8)
    base[1536:2048, 0:410, 2] = np.clip(28 + (nh1 - 0.5) * 20 + (nh2 - 0.5) * 12, 10, 64).astype(np.uint8)
    height[1536:2048, 0:410] = 0.35 + nh1 * 0.55
    gloss[1536:2048, 0:410] = 24

    # 4b. Rich natural crimson-red campus flowers with organic dark foliage flecks (less orange/neon!)
    nf1 = make_noise(512, 410, seed=406, blur=0.0)
    nf2 = make_noise(512, 410, seed=407, blur=1.6)
    is_petal = nf1 > 0.36
    base[1536:2048, 410:820, 0] = np.where(is_petal, np.clip(162 + (nf2 - 0.5) * 48, 108, 212), 38).astype(np.uint8)
    base[1536:2048, 410:820, 1] = np.where(is_petal, np.clip(28 + (nf2 - 0.5) * 22, 12, 62), 68).astype(np.uint8)
    base[1536:2048, 410:820, 2] = np.where(is_petal, np.clip(36 + (nf2 - 0.5) * 24, 16, 74), 30).astype(np.uint8)
    height[1536:2048, 410:820] = 0.32 + nf1 * 0.58
    gloss[1536:2048, 410:820] = 28

    # 4c. Dark weathered bronze square base plinth (not pitch black!)
    np2 = make_noise(512, 204, seed=403, blur=1.0)
    base[1536:2048, 820:1024, 0] = np.clip(92 + (np2 - 0.5) * 16, 0, 255).astype(np.uint8)
    base[1536:2048, 820:1024, 1] = np.clip(88 + (np2 - 0.5) * 16, 0, 255).astype(np.uint8)
    base[1536:2048, 820:1024, 2] = np.clip(78 + (np2 - 0.5) * 14, 0, 255).astype(np.uint8)
    metal[1536:2048, 820:1024] = 110
    gloss[1536:2048, 820:1024] = 108

    # =========================================================================
    # 5) DEDICATED 1024x1024 BRONZE STATUE QUADRANT [1024:2048, 1024:2048]
    #    Composited with REAL Cycles Baked Ambient Occlusion + Weathered Patina!
    # =========================================================================
    nb_coarse = make_noise(1024, 1024, seed=501, blur=6.0)
    nb_fine = make_noise(1024, 1024, seed=502, blur=0.8)

    if os.path.isfile(AO_BAKE_PATH):
        ao_im = Image.open(AO_BAKE_PATH).convert("L").resize((1024, 1024), Image.Resampling.LANCZOS)
        ao_raw = np.array(ao_im, dtype=np.float32) / 255.0
        # Eliminate any pure-black unbaked UV background bleed (replace <0.02 pixels with smooth neutral 0.72)
        ao_clean = np.where(ao_raw < 0.02, 0.72, ao_raw)
        # Gentle 0.8px blur keeps crisp facial eye/nose/lip AO sharp while softening pixel grain
        ao_blur = np.array(
            Image.fromarray((ao_clean * 255).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(0.8)),
            dtype=np.float32
        ) / 255.0
        # Punchy museum-sculpture AO curve so facial features, lapels, jacket hem & folds pop in CS2 daylight!
        ao = np.clip((ao_blur - 0.16) / 0.82, 0.0, 1.0) ** 1.15
        print(f"  [OK] Composited Cycles Baked AO from {AO_BAKE_PATH} (mean={ao.mean():.3f})")
    else:
        ao = np.full((1024, 1024), 0.75, dtype=np.float32)
        print("  [INFO] No baked AO yet; using uniform weathered bronze baseline")

    # Authentic Weathered Cast-Bronze Patina calibrated to real photos 03 / 12 / 19:
    # Rich dark slate-olive bronze (NOT Vantablack, NOT pale beige clay!) with luminous sunlit ridges
    patina_var = (nb_coarse - 0.5) * 14.0 + (nb_fine - 0.5) * 9.0
    verdigris = np.clip((nb_coarse - 0.55) * 16.0, 0.0, 8.0)
    br_r = 42.0 + ao * 82.0 + patina_var
    br_g = 45.0 + ao * 80.0 + patina_var + verdigris
    br_b = 40.0 + ao * 68.0 + patina_var * 0.90 + verdigris * 0.55

    base[1024:2048, 1024:2048, 0] = np.clip(br_r, 34, 136).astype(np.uint8)
    base[1024:2048, 1024:2048, 1] = np.clip(br_g, 36, 134).astype(np.uint8)
    base[1024:2048, 1024:2048, 2] = np.clip(br_b, 32, 118).astype(np.uint8)

    # Pure subtle cast-bronze micro-grain normal bump (NEVER inject raw AO jumps into normal map -> ZERO UV seam cliffs!)
    height[1024:2048, 1024:2048] = 0.50 + (nb_fine - 0.5) * 0.11 + (nb_coarse - 0.5) * 0.05
    # Oxidized Cast Bronze PBR: Metallic ~ 108-142 (0.42-0.56) -> genuine metallic sheen while staying 100% readable in CS2!
    metal[1024:2048, 1024:2048] = np.clip(105 + ao * 38, 96, 148).astype(np.uint8)
    coat[1024:2048, 1024:2048] = np.clip(28 + ao * 46, 22, 78).astype(np.uint8)
    gloss[1024:2048, 1024:2048] = np.clip(88 + ao * 66, 80, 162).astype(np.uint8)
    snow_rm[1024:2048, 1024:2048] = 190

    normal_rgb = height_to_opengl_normal(height, strength=3.4)
    mask_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    mask_rgba[:, :, 0] = metal
    mask_rgba[:, :, 1] = coat
    mask_rgba[:, :, 2] = 0
    mask_rgba[:, :, 3] = gloss

    ctrl_rgba = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl_rgba[:, :, 3] = snow_rm

    assert int(emis.max()) == 0, f"Emissive must be pure black (0), got max={emis.max()}"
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
    print(f"[DONE] Generated 2048x2048 CS2 PBR maps for {ASSET_NAME}!")


if __name__ == "__main__":
    build_statue_textures()
