"""
Generate 2048x2048 CS2 5-Map PBR Trim-Atlases for Phase 2B-1 Twin Landmarks:
  1) XMUScienceArtCenter   (科学艺术中心 / 恩明楼, b-154987231)
  2) XMUAnthropologyMuseum (人类博物馆 / 博学楼, b-155906957)

Outputs (2048x2048 CS2 5-map PNG sets to 04_ProjectFiles/<Asset> + backup in
03_Texture_Sources/P2B_ScienceArt_Museum/):
  <Name>_BaseColor.png   (RGBA, Opacity in A = 255)
  <Name>_Normal.png      (RGB, OpenGL +Y)
  <Name>_MaskMap.png     (RGBA: R=Metallic, G=Coat, B=0, A=Glossiness=1-Roughness)
  <Name>_ControlMask.png (RGBA: RGB=0, A=SnowRemove: 255=No Snow)
  <Name>_Emissive.png    (RGB, Architectural Night Illumination)

Usage:
  py 06_Scripts/generate_p2b_sciart_museum_textures.py
"""

from __future__ import annotations

import math
import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SIZE = 2048
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BACKUP_DIR = PROJECT_ROOT / "03_Texture_Sources" / "P2B_ScienceArt_Museum"

KAI_FONTS = [
    r"C:\Windows\Fonts\simkai.ttf",
    r"C:\Windows\Fonts\STKAITI.TTF",
    r"C:\Windows\Fonts\msyh.ttc",
]


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in KAI_FONTS:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_noise(h: int, w: int, seed: int, blur: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w), dtype=np.float32)
    if blur > 0.0:
        im = Image.fromarray((n * 255).astype(np.uint8), mode="L").filter(
            ImageFilter.GaussianBlur(blur)
        )
        n = np.array(im, dtype=np.float32) / 255.0
    return n


def height_to_opengl_normal(hmap: np.ndarray, strength: float = 3.2) -> np.ndarray:
    """Convert local tile float32 heightmap [0..1] to OpenGL (+Y up) RGB normal map (zero edge bleed)."""
    pad = np.pad(hmap, 1, mode="edge")
    gx = (pad[1:-1, 2:] - pad[1:-1, :-2]) * 0.5 * strength
    gy = (pad[2:, 1:-1] - pad[:-2, 1:-1]) * 0.5 * strength
    nx = -gx
    ny = gy  # OpenGL +Y: downward pixel gradient -> positive ny
    nz = np.ones_like(hmap)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.empty((hmap.shape[0], hmap.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


class AtlasCanvas:
    def __init__(self, size: int = SIZE):
        self.size = size
        self.base = np.zeros((size, size, 4), dtype=np.uint8)
        self.base[:, :, 3] = 255
        self.normal = np.full((size, size, 3), (128, 128, 255), dtype=np.uint8)
        self.metal = np.zeros((size, size), dtype=np.uint8)
        self.coat = np.zeros((size, size), dtype=np.uint8)
        self.gloss = np.full((size, size), 56, dtype=np.uint8)
        self.snow_rm = np.zeros((size, size), dtype=np.uint8)
        self.emis = np.zeros((size, size, 3), dtype=np.uint8)

    def set_region(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        rgb: np.ndarray,
        hmap: np.ndarray | None = None,
        normal_strength: float = 3.2,
        metal: int | np.ndarray = 0,
        coat: int | np.ndarray = 0,
        gloss: int | np.ndarray = 56,
        snow_rm: int | np.ndarray = 0,
        emis: np.ndarray | None = None,
    ):
        self.base[y0:y1, x0:x1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        self.base[y0:y1, x0:x1, 3] = 255
        if hmap is not None:
            self.normal[y0:y1, x0:x1] = height_to_opengl_normal(hmap, normal_strength)
        self.metal[y0:y1, x0:x1] = metal
        self.coat[y0:y1, x0:x1] = coat
        self.gloss[y0:y1, x0:x1] = gloss
        self.snow_rm[y0:y1, x0:x1] = snow_rm
        if emis is not None:
            self.emis[y0:y1, x0:x1] = np.clip(emis, 0, 255).astype(np.uint8)

    def save(self, asset_name: str, out_dir: Path, backup_dir: Path):
        out_dir.mkdir(parents=True, exist_ok=True)
        backup_dir.mkdir(parents=True, exist_ok=True)

        # CS2 v1.7.0f1 Engine Invariant: StaticObject _Emissive defaults to Intensity=5.0
        # 24/7 DecorativeLight! Keep 100% pure black (0,0,0) so daytime lighting & plaques
        # never wash out; night illumination is driven natively by _Win.fbx parallax windows.
        self.emis[:, :, :] = 0
        assert int(self.emis.max()) == 0, f"{asset_name}_Emissive must be pure black (0,0,0)!"

        mask = np.zeros((self.size, self.size, 4), dtype=np.uint8)
        mask[:, :, 0] = self.metal
        mask[:, :, 1] = self.coat
        mask[:, :, 2] = 0  # Strict CS2 spec: Blue channel MUST be 0
        mask[:, :, 3] = self.gloss

        ctrl = np.zeros((self.size, self.size, 4), dtype=np.uint8)
        ctrl[:, :, 3] = self.snow_rm

        files = [
            (f"{asset_name}_BaseColor.png", Image.fromarray(self.base, mode="RGBA")),
            (f"{asset_name}_Normal.png", Image.fromarray(self.normal, mode="RGB")),
            (f"{asset_name}_MaskMap.png", Image.fromarray(mask, mode="RGBA")),
            (f"{asset_name}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
            (f"{asset_name}_Emissive.png", Image.fromarray(self.emis, mode="RGB")),
        ]
        for fname, img in files:
            p_out = out_dir / fname
            p_bak = backup_dir / fname
            img.save(p_out, format="PNG")
            shutil.copy2(p_out, p_bak)
            print(f"  [WROTE] {p_out} ({img.size[0]}x{img.size[1]} {img.mode})")


# =============================================================================
# 1. XMUScienceArtCenter (科学艺术中心 / 恩明楼) 2K PBR Trim-Atlas
# =============================================================================
def build_sciart_textures():
    print("\n=== Generating 2048x2048 CS2 PBR Textures: XMUScienceArtCenter ===")
    c = AtlasCanvas(SIZE)

    # 1. EMERALD_ROOF (0,0 -> 1024,1024) — Vibrant glazed emerald-green cylindrical roof tiles
    h, w = 1024, 1024
    nf = make_noise(h, w, 101, 0.8)
    nm = make_noise(h, w, 102, 5.0)
    nb = make_noise(h, w, 103, 18.0)
    xs = np.arange(w, dtype=np.float32)[None, :]
    ys = np.arange(h, dtype=np.float32)[:, None]

    # 48 vertical cylindrical glazed tile columns + 30 horizontal overlapping tile courses
    col_phase = (xs / (w / 48.0)) * 2.0 * math.pi
    rib = 0.5 + 0.5 * np.cos(col_phase)  # 1 at tile ridge, 0 in valley
    course_pos = (ys % 34.0) / 34.0
    lap = np.where(course_pos < 0.14, 0.72 + course_pos * 2.0, 1.0 - course_pos * 0.12)

    # Authentic XMU Science & Art Center emerald-jade glaze with rich sunlit depth
    # (bottom eave edge y>880 slightly brighter vivid emerald like photos 04/06/07!)
    eave_boost = np.clip((ys - 820.0) / 160.0, 0.0, 1.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = (24 + rib * 26 + (nm - 0.5) * 16 + (nb - 0.5) * 18) * lap - eave_boost * 6
    rgb[:, :, 1] = (104 + rib * 54 + (nm - 0.5) * 22 + (nb - 0.5) * 16) * lap + eave_boost * 24
    rgb[:, :, 2] = (72 + rib * 38 + (nm - 0.5) * 18 + (nb - 0.5) * 14) * lap + eave_boost * 16
    # Subtle warm glazed specular highlights on cylinder crests
    crest = np.power(rib, 5.0)
    rgb[:, :, 0] += crest * 16
    rgb[:, :, 1] += crest * 26
    rgb[:, :, 2] += crest * 18
    # Dark narrow mortar shadow line in valley & tile lap
    valley_mask = (rib < 0.12)[0]
    rgb[:, valley_mask] *= 0.68
    hmap = 0.25 + 0.55 * rib * lap + (nf - 0.5) * 0.05
    gloss_tile = np.clip(162 + rib * 32 + (nf - 0.5) * 14, 120, 210).astype(np.uint8)
    c.set_region(0, 0, 1024, 1024, rgb, hmap, normal_strength=4.5, coat=125, gloss=gloss_tile)

    # 2. WHITE_CONCRETE (1024,0 -> 2048,1024) — Clean off-white modern architectural concrete panels
    nf = make_noise(h, w, 201, 1.0)
    nm = make_noise(h, w, 202, 7.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    base_val = 224.0 + (nf - 0.5) * 9.0 + (nm - 0.5) * 10.0
    rgb[:, :, 0] = base_val + 2.0
    rgb[:, :, 1] = base_val + 1.0
    rgb[:, :, 2] = base_val - 4.0
    hmap = 0.58 + (nf - 0.5) * 0.05
    # Architectural precast panel seam grid (8x4 panels)
    for py in range(0, h, 128):
        rgb[py:py + 3, :] -= 22
        hmap[py:py + 3, :] = 0.30
    for px in range(0, w, 256):
        rgb[:, px:px + 3] -= 18
        hmap[:, px:px + 3] = 0.34
    # Subtle tie-rod dimples
    for py in range(64, h, 128):
        for px in range(64, w, 128):
            rgb[py - 2:py + 2, px - 2:px + 2] -= 16
            hmap[py - 2:py + 2, px - 2:px + 2] = 0.35
    c.set_region(1024, 0, 2048, 1024, rgb, hmap, normal_strength=2.4, gloss=66)

    # 3. WHITE_UPLIT (0,1024 -> 512,1536) — Crisp white architectural columns & gable truss (0 emissive)
    h, w = 512, 512
    nf = make_noise(h, w, 211, 1.0)
    nm = make_noise(h, w, 212, 6.0)
    ys = np.arange(h, dtype=np.float32)[:, None] / float(h)
    xs = np.arange(w, dtype=np.float32)[None, :] / float(w)
    ring_groove = np.where((np.abs(ys - 0.14) < 0.012) | (np.abs(ys - 0.86) < 0.012), 1.0, 0.0)
    flute = 0.5 + 0.5 * np.cos(xs * 24.0 * 2.0 * math.pi)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    val = 228.0 + (nf - 0.5) * 7.0 + (nm - 0.5) * 8.0 + flute * 4.0 - ring_groove * 28.0
    rgb[:, :, 0] = val + 2.0
    rgb[:, :, 1] = val + 1.0
    rgb[:, :, 2] = val - 3.0
    hmap = 0.58 + flute * 0.08 - ring_groove * 0.28 + (nf - 0.5) * 0.04
    c.set_region(0, 1024, 512, 1536, rgb, hmap, normal_strength=2.5, gloss=74, snow_rm=255)

    # 4. TERRACE_PAVER (512,1024 -> 1024,1536) — Light silver-gray curved roof terrace stone pavers
    nf = make_noise(h, w, 221, 0.9)
    nm = make_noise(h, w, 222, 6.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    base_v = 194.0 + (nf - 0.5) * 14.0 + (nm - 0.5) * 12.0
    rgb[:, :, 0] = base_v + 2.0
    rgb[:, :, 1] = base_v + 1.0
    rgb[:, :, 2] = base_v - 2.0
    hmap = 0.60 + (nf - 0.5) * 0.06
    rng = np.random.default_rng(223)
    tile = 64
    for gy in range(0, h, tile):
        for gx in range(0, w, tile):
            d = rng.uniform(-7.0, 7.0)
            rgb[gy:gy + tile, gx:gx + tile] += d
            rgb[gy:gy + 2, gx:gx + tile] -= 26
            rgb[gy:gy + tile, gx:gx + 2] -= 26
            hmap[gy:gy + 2, gx:gx + tile] = 0.28
            hmap[gy:gy + tile, gx:gx + 2] = 0.28
    c.set_region(512, 1024, 1024, 1536, rgb, hmap, normal_strength=2.4, gloss=54)

    # 5. STAIR_GRANITE (1024,1024 -> 1536,1536) — Warm gray granite steps + dark vertical runner bands
    nf = make_noise(h, w, 231, 0.8)
    nm = make_noise(h, w, 232, 4.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    base_v = 166.0 + (nf - 0.5) * 16.0 + (nm - 0.5) * 10.0
    rgb[:, :, 0] = base_v + 5.0
    rgb[:, :, 1] = base_v + 2.0
    rgb[:, :, 2] = base_v - 6.0
    hmap = 0.58 + (nf - 0.5) * 0.08
    # Horizontal tread shadow lines (16 steps across tile)
    for sy in range(0, h, 32):
        rgb[sy:sy + 4, :] -= 38
        rgb[sy + 4:sy + 7, :] += 14
        hmap[sy:sy + 4, :] = 0.22
        hmap[sy + 4:sy + 7, :] = 0.78
    # Iconic darker granite vertical accent stripes visible on photo 02_正面大台阶.jpg
    for bx in (72, 178, 334, 440):
        rgb[:, bx:bx + 14] *= 0.66
    c.set_region(1024, 1024, 1536, 1536, rgb, hmap, normal_strength=3.6, gloss=52)

    # 6. WOOD_SOFFIT (1536,1024 -> 2048,1536) — Dark bronze-brown ribbed portico ceiling (0 emissive)
    nf = make_noise(h, w, 241, 0.8)
    xs = np.arange(w, dtype=np.float32)[None, :]
    slat = 0.5 + 0.5 * np.cos((xs / 16.0) * 2.0 * math.pi)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 54 + slat * 34 + (nf - 0.5) * 8
    rgb[:, :, 1] = 40 + slat * 26 + (nf - 0.5) * 6
    rgb[:, :, 2] = 31 + slat * 19 + (nf - 0.5) * 5
    hmap = np.broadcast_to(0.22 + slat * 0.60, (h, w)).copy()
    c.set_region(1536, 1024, 2048, 1536, rgb, hmap, normal_strength=4.2, gloss=76, snow_rm=255)

    # 7. PLAQUE_SCIART (0,1536 -> 1024,1792) — High-contrast dark bronze-charcoal plaque + bright metallic gold lettering
    pw, ph = 1024, 256
    plaque_img = Image.new("RGB", (pw, ph), (34, 28, 24))
    draw = ImageDraw.Draw(plaque_img)
    for i in range(0, ph, 4):
        shade = int(3 * math.sin(i * 0.35))
        draw.line([(0, i), (pw, i)], fill=(34 + shade, 28 + shade, 24 + shade))
    draw.rectangle([10, 10, pw - 11, ph - 11], outline=(198, 166, 94), width=5)
    draw.rectangle([18, 18, pw - 19, ph - 19], outline=(22, 18, 15), width=3)

    text = "廈門大學科學藝術中心"
    font = load_font(86)
    mask_img = Image.new("L", (pw, ph), 0)
    mdraw = ImageDraw.Draw(mask_img)
    margin_x = 64
    step_x = (pw - 2 * margin_x) / len(text)
    for idx, ch in enumerate(text):
        bbox = draw.textbbox((0, 0), ch, font=font)
        cw = bbox[2] - bbox[0]
        ch_h = bbox[3] - bbox[1]
        tx = int(margin_x + idx * step_x + (step_x - cw) * 0.5 - bbox[0])
        ty = int((ph - ch_h) * 0.5 - bbox[1] - 2)
        draw.text((tx + 3, ty + 3), ch, font=font, fill=(14, 11, 9))
        # Crisp bright metallic gold lettering (242, 208, 118) — zero bloom washout in daylight!
        draw.text((tx, ty), ch, font=font, fill=(242, 208, 118))
        mdraw.text((tx, ty), ch, font=font, fill=255)
    txt_mask = np.array(mask_img, dtype=np.float32) / 255.0
    rgb = np.array(plaque_img, dtype=np.float32)
    hmap = 0.50 + txt_mask * 0.28
    metal_pl = np.clip(txt_mask * 210.0, 0, 220).astype(np.uint8)
    gloss_pl = np.clip(74.0 + txt_mask * 115.0, 60, 195).astype(np.uint8)
    c.set_region(0, 1536, 1024, 1792, rgb, hmap, normal_strength=3.0, metal=metal_pl, coat=0, gloss=gloss_pl, snow_rm=255)

    # 8. BRONZE_MEDALLION (0,1792 -> 512,2048) — Sculpted circular dark bronze relief emblem
    mw, mh = 512, 256
    med_img = Image.new("RGB", (mw, mh), (56, 52, 46))
    med_h = Image.new("L", (mw, mh), 110)
    d_c = ImageDraw.Draw(med_img)
    d_h = ImageDraw.Draw(med_h)
    cx, cy = mw // 2, mh // 2
    rad = 114
    d_c.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(64, 58, 49), outline=(105, 92, 72), width=10)
    d_h.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=165, outline=235, width=10)
    d_c.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], outline=(92, 82, 65), width=6)
    d_h.ellipse([cx - 88, cy - 88, cx + 88, cy + 88], outline=215, width=6)
    # Sculpted Yin-Yang / S-wave relief motif matching photo 02 & 05!
    d_c.arc([cx - 64, cy - 64, cx + 64, cy + 64], 20, 200, fill=(116, 102, 78), width=14)
    d_c.arc([cx - 42, cy - 42, cx + 42, cy + 42], 200, 380, fill=(108, 94, 72), width=14)
    d_h.arc([cx - 64, cy - 64, cx + 64, cy + 64], 20, 200, fill=245, width=14)
    d_h.arc([cx - 42, cy - 42, cx + 42, cy + 42], 200, 380, fill=240, width=14)
    d_c.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(96, 84, 66))
    d_h.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=225)
    hmap = np.array(med_h.filter(ImageFilter.GaussianBlur(2.0)), dtype=np.float32) / 255.0
    rgb = np.array(med_img, dtype=np.float32)
    c.set_region(0, 1792, 512, 2048, rgb, hmap, normal_strength=4.8, metal=205, gloss=142, snow_rm=255)

    # 9. DARK_MULLION (512,1792 -> 1024,2048) — Anodized charcoal-bronze aluminum curtain-wall frames
    nf = make_noise(mh, mw, 251, 0.8)
    rgb = np.zeros((mh, mw, 3), dtype=np.float32)
    rgb[:, :, 0] = 36 + (nf - 0.5) * 6
    rgb[:, :, 1] = 39 + (nf - 0.5) * 6
    rgb[:, :, 2] = 43 + (nf - 0.5) * 6
    hmap = 0.50 + (nf - 0.5) * 0.04
    c.set_region(512, 1792, 1024, 2048, rgb, hmap, normal_strength=1.5, metal=185, gloss=165, snow_rm=255)

    # 10. LOBBY_INTERIOR (1024,1536 -> 1536,2048) — Realistic dark architectural interior backing behind _Win
    lw, lh = 512, 512
    nf = make_noise(lh, lw, 261, 1.2)
    xs = np.arange(lw, dtype=np.float32)[None, :] / float(lw)
    panel = 0.5 + 0.5 * np.cos(xs * 12.0 * 2.0 * math.pi)
    rgb = np.zeros((lh, lw, 3), dtype=np.float32)
    rgb[:, :, 0] = 26 + panel * 8 + (nf - 0.5) * 5
    rgb[:, :, 1] = 31 + panel * 9 + (nf - 0.5) * 5
    rgb[:, :, 2] = 38 + panel * 10 + (nf - 0.5) * 5
    hmap = np.broadcast_to(0.50 + panel * 0.06, (lh, lw)).copy()
    c.set_region(1024, 1536, 1536, 2048, rgb, hmap, normal_strength=1.8, gloss=110, snow_rm=255)

    # 11. EMERALD_ACCENT (1536,1536 -> 2048,1792) — Bright glazed emerald eave/ridge border tiles
    ew, eh = 512, 256
    nf = make_noise(eh, ew, 271, 0.8)
    xs = np.arange(ew, dtype=np.float32)[None, :]
    rib = 0.5 + 0.5 * np.cos((xs / 16.0) * 2.0 * math.pi)
    rgb = np.zeros((eh, ew, 3), dtype=np.float32)
    rgb[:, :, 0] = 22 + rib * 28 + (nf - 0.5) * 10
    rgb[:, :, 1] = 134 + rib * 56 + (nf - 0.5) * 14
    rgb[:, :, 2] = 94 + rib * 42 + (nf - 0.5) * 12
    hmap = 0.30 + rib * 0.52
    c.set_region(1536, 1536, 2048, 1792, rgb, hmap, normal_strength=4.0, coat=145, gloss=196)

    # 12. MINNAN_GABLE_RED (1536,1792 -> 2048,2048) — Warm terracotta crimson gable accent
    nf = make_noise(eh, ew, 281, 1.0)
    rgb = np.zeros((eh, ew, 3), dtype=np.float32)
    rgb[:, :, 0] = 148 + (nf - 0.5) * 16
    rgb[:, :, 1] = 56 + (nf - 0.5) * 10
    rgb[:, :, 2] = 38 + (nf - 0.5) * 8
    hmap = 0.55 + (nf - 0.5) * 0.08
    c.set_region(1536, 1792, 2048, 2048, rgb, hmap, normal_strength=2.2, gloss=62)

    c.save(
        "XMUScienceArtCenter",
        PROJECT_ROOT / "04_ProjectFiles" / "XMUScienceArtCenter",
        BACKUP_DIR,
    )


# =============================================================================
# 2. XMUAnthropologyMuseum (人类博物馆 / 博学楼) 2K PBR Trim-Atlas
# =============================================================================
def build_museum_textures():
    print("\n=== Generating 2048x2048 CS2 PBR Textures: XMUAnthropologyMuseum ===")
    c = AtlasCanvas(SIZE)

    # 1. GRANITE_ASHLAR (0,0 -> 1024,1024) — Pale warm rough-dressed Fujian granite ashlar
    h, w = 1024, 1024
    nf = make_noise(h, w, 301, 0.7)
    nm = make_noise(h, w, 302, 4.5)
    nb = make_noise(h, w, 303, 18.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    # Calibrated to photos 02/03/04: pale warm cream-buff granite with faint coastal patina
    rgb[:, :, 0] = 204 + (nf - 0.5) * 18 + (nm - 0.5) * 14 + (nb - 0.5) * 10
    rgb[:, :, 1] = 197 + (nf - 0.5) * 17 + (nm - 0.5) * 13 + (nb - 0.5) * 10
    rgb[:, :, 2] = 178 + (nf - 0.5) * 15 + (nm - 0.5) * 12 + (nb - 0.5) * 8
    hmap = 0.62 + (nf - 0.5) * 0.12

    row_h, col_w = 56, 128
    rng = np.random.default_rng(304)
    for r_idx in range(h // row_h + 1):
        y0 = r_idx * row_h
        y1 = min(h, y0 + row_h)
        if y0 >= h:
            break
        off = (col_w // 2) if (r_idx % 2 == 1) else 0
        for c_idx in range(-1, w // col_w + 2):
            x0 = max(0, c_idx * col_w + off)
            x1 = min(w, (c_idx + 1) * col_w + off)
            if x1 <= x0:
                continue
            tone = rng.uniform(-11.0, 9.5)
            rgb[y0:y1, x0:x1, 0] += tone
            rgb[y0:y1, x0:x1, 1] += tone * 0.97
            rgb[y0:y1, x0:x1, 2] += tone * 0.90
            # Subtle warm weathering speck on occasional blocks
            if rng.random() < 0.18:
                rgb[y0:y1, x0:x1, 0] -= 8
                rgb[y0:y1, x0:x1, 1] -= 5
                rgb[y0:y1, x0:x1, 2] -= 10
            if x0 > 0:
                rgb[y0:y1, x0:min(w, x0 + 4)] -= 38
                hmap[y0:y1, x0:min(w, x0 + 4)] = 0.22
        rgb[y0:min(h, y0 + 4), :] -= 42
        hmap[y0:min(h, y0 + 4), :] = 0.20
    c.set_region(0, 0, 1024, 1024, rgb, hmap, normal_strength=3.8, gloss=48)

    # 2. TERRACOTTA_ROOF (1024,0 -> 2048,1024) — Warm Minnan orange-red cylindrical clay tiles
    nf = make_noise(h, w, 311, 0.8)
    nm = make_noise(h, w, 312, 6.0)
    xs = np.arange(w, dtype=np.float32)[None, :]
    ys = np.arange(h, dtype=np.float32)[:, None]
    rib = 0.5 + 0.5 * np.cos((xs / (w / 48.0)) * 2.0 * math.pi)
    course = (ys % 34.0) / 34.0
    lap = np.where(course < 0.15, 0.72 + course * 1.9, 1.0 - course * 0.12)
    # Per-column subtle kiln variation
    col_id = (xs // (w / 48.0)).astype(np.int32)
    rng_t = np.random.default_rng(313)
    col_var = rng_t.uniform(-12.0, 12.0, size=(1, 52))[0, np.clip(col_id, 0, 51)]
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = (176 + rib * 44 + col_var + (nm - 0.5) * 18) * lap
    rgb[:, :, 1] = (78 + rib * 30 + col_var * 0.55 + (nm - 0.5) * 14) * lap
    rgb[:, :, 2] = (40 + rib * 16 + col_var * 0.30 + (nm - 0.5) * 10) * lap
    rgb[:, (rib < 0.12)[0]] *= 0.68
    hmap = 0.24 + 0.58 * rib * lap + (nf - 0.5) * 0.05
    c.set_region(1024, 0, 2048, 1024, rgb, hmap, normal_strength=4.6, gloss=72)

    # 3. GRANITE_TRIM (0,1024 -> 512,1536) — Smooth pale dressed granite for columns, arches, cornices
    h, w = 512, 512
    nf = make_noise(h, w, 321, 0.9)
    nm = make_noise(h, w, 322, 5.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 212 + (nf - 0.5) * 12 + (nm - 0.5) * 10
    rgb[:, :, 1] = 205 + (nf - 0.5) * 11 + (nm - 0.5) * 10
    rgb[:, :, 2] = 188 + (nf - 0.5) * 10 + (nm - 0.5) * 9
    hmap = 0.58 + (nf - 0.5) * 0.06
    for sy in (128, 256, 384):
        rgb[sy:sy + 2, :] -= 18
        hmap[sy:sy + 2, :] = 0.36
    c.set_region(0, 1024, 512, 1536, rgb, hmap, normal_strength=2.2, gloss=60)

    # 4. CRIMSON_SHUTTER (512,1024 -> 1024,1536) — Authentic dark jujube-crimson louvered wooden shutters
    nf = make_noise(h, w, 331, 0.8)
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    louver = 0.5 + 0.5 * np.sin((ys / 14.0) * 2.0 * math.pi)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 114 + louver * 26 + (nf - 0.5) * 10
    rgb[:, :, 1] = 34 + louver * 12 + (nf - 0.5) * 6
    rgb[:, :, 2] = 30 + louver * 10 + (nf - 0.5) * 5
    hmap = np.broadcast_to(0.32 + louver * 0.44, (h, w)).copy()
    # Vertical & horizontal wooden shutter stiles/rails
    frame = (xs < 32) | (xs > w - 32) | (np.abs(xs - w * 0.5) < 16) | (ys < 32) | (ys > h - 32) | (np.abs(ys - h * 0.5) < 18)
    rgb[frame, 0] = 104 + (nf[frame] - 0.5) * 8
    rgb[frame, 1] = 30 + (nf[frame] - 0.5) * 5
    rgb[frame, 2] = 27 + (nf[frame] - 0.5) * 4
    hmap[frame] = 0.72
    c.set_region(512, 1024, 1024, 1536, rgb, hmap, normal_strength=4.2, gloss=84, snow_rm=255)

    # 5. AMBER_LOGGIA_WALL (1024,1024 -> 1536,1536) — Clean authentic Fujian white granite loggia masonry (0 emissive)
    nf = make_noise(h, w, 341, 0.8)
    nm = make_noise(h, w, 342, 5.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 200 + (nf - 0.5) * 14 + (nm - 0.5) * 10
    rgb[:, :, 1] = 194 + (nf - 0.5) * 13 + (nm - 0.5) * 10
    rgb[:, :, 2] = 178 + (nf - 0.5) * 12 + (nm - 0.5) * 8
    hmap = 0.58 + (nf - 0.5) * 0.08
    for sy in range(0, h, 48):
        rgb[sy:sy + 3, :] -= 28
        hmap[sy:sy + 3, :] = 0.28
    c.set_region(1024, 1024, 1536, 1536, rgb, hmap, normal_strength=3.0, gloss=52, snow_rm=255)

    # 6. BRONZE_CANNON (1536,1024 -> 2048,1536) — Oxidized historic dark cast bronze/iron patina
    nf = make_noise(h, w, 351, 0.9)
    nm = make_noise(h, w, 352, 6.0)
    patina = np.clip((nm - 0.55) * 2.5, 0.0, 1.0)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 66 + (nf - 0.5) * 14 - patina * 14
    rgb[:, :, 1] = 56 + (nf - 0.5) * 12 + patina * 16
    rgb[:, :, 2] = 44 + (nf - 0.5) * 10 + patina * 8
    hmap = 0.52 + (nf - 0.5) * 0.14 + (nm - 0.5) * 0.08
    c.set_region(1536, 1024, 2048, 1536, rgb, hmap, normal_strength=2.8, metal=215, gloss=126)

    # 7. PLAQUE_MUSEUM (0,1536 -> 1024,1792) — Matte black plaque "廈門大學人類博物館" + crisp bright gold (0 emissive)
    pw, ph = 1024, 256
    plaque_img = Image.new("RGB", (pw, ph), (24, 24, 26))
    draw = ImageDraw.Draw(plaque_img)
    draw.rectangle([8, 8, pw - 9, ph - 9], outline=(58, 52, 42), width=4)

    text = "廈門大學人類博物館"
    font = load_font(94)
    sig_font = load_font(30)
    mask_img = Image.new("L", (pw, ph), 0)
    mdraw = ImageDraw.Draw(mask_img)
    left_m = 58
    right_m = 104
    step_x = (pw - left_m - right_m) / len(text)
    for idx, ch in enumerate(text):
        bbox = draw.textbbox((0, 0), ch, font=font)
        cw = bbox[2] - bbox[0]
        ch_h = bbox[3] - bbox[1]
        tx = int(left_m + idx * step_x + (step_x - cw) * 0.5 - bbox[0])
        ty = int((ph - ch_h) * 0.5 - bbox[1] - 4)
        draw.text((tx + 2, ty + 2), ch, font=font, fill=(10, 10, 10))
        draw.text((tx, ty), ch, font=font, fill=(242, 206, 104))
        mdraw.text((tx, ty), ch, font=font, fill=255)
    for s_idx, sch in enumerate("林惠祥"):
        sy = 72 + s_idx * 34
        draw.text((pw - 74, sy), sch, font=sig_font, fill=(224, 190, 96))
        mdraw.text((pw - 74, sy), sch, font=sig_font, fill=200)

    txt_mask = np.array(mask_img, dtype=np.float32) / 255.0
    rgb = np.array(plaque_img, dtype=np.float32)
    hmap = 0.50 + txt_mask * 0.24
    metal_pl = np.clip(txt_mask * 210.0, 0, 220).astype(np.uint8)
    gloss_pl = np.clip(70.0 + txt_mask * 120.0, 60, 195).astype(np.uint8)
    c.set_region(0, 1536, 1024, 1792, rgb, hmap, normal_strength=2.8, metal=metal_pl, coat=0, gloss=gloss_pl, snow_rm=255)

    # 8. LANTERN_AMBER (0,1792 -> 512,2048) — Daylight warm silk hanging museum lanterns (0 emissive)
    mw, mh = 512, 256
    ys = np.arange(mh, dtype=np.float32)[:, None] / float(mh)
    xs = np.arange(mw, dtype=np.float32)[None, :] / float(mw)
    rib = 0.5 + 0.5 * np.cos(xs * 8.0 * 2.0 * math.pi)
    cap = ((ys < 0.14) | (ys > 0.86))[:, 0]
    rgb = np.zeros((mh, mw, 3), dtype=np.float32)
    rgb[:, :, 0] = 216 - rib * 12
    rgb[:, :, 1] = 178 - rib * 14
    rgb[:, :, 2] = 98 - rib * 12
    rgb[cap, :] = (64, 34, 24)
    hmap = np.where(cap[:, None], 0.70, 0.50 + rib * 0.08)
    c.set_region(0, 1792, 512, 2048, rgb, hmap, normal_strength=2.0, gloss=95, snow_rm=255)

    # 9. LAMP_POST_WHITE (512,1792 -> 1024,2048) — Heritage white lamp post + frosted glass head (0 emissive)
    ys = np.arange(mh, dtype=np.float32)[:, None] / float(mh)
    rgb = np.zeros((mh, mw, 3), dtype=np.float32)
    is_head = ys < 0.45
    rgb[:, :, 0] = np.where(is_head, 232, 222)
    rgb[:, :, 1] = np.where(is_head, 236, 224)
    rgb[:, :, 2] = np.where(is_head, 240, 222)
    c.set_region(512, 1792, 1024, 2048, rgb, np.full((mh, mw), 0.5, dtype=np.float32), gloss=135, snow_rm=255)

    # 10. SIDE_PLAQUES (1024,1536 -> 1536,2048) — Commemorative side plaques (0 emissive)
    sw, sh = 512, 512
    sp_img = Image.new("RGB", (sw, sh), (118, 76, 52))
    sd = ImageDraw.Draw(sp_img)
    sd.rectangle([0, 0, 255, sh], fill=(122, 74, 46))
    sd.rectangle([16, 16, 240, sh - 16], outline=(196, 162, 102), width=6)
    sd.rectangle([256, 0, sw, sh], fill=(92, 78, 70))
    sd.rectangle([272, 16, sw - 16, sh - 16], outline=(146, 132, 120), width=5)
    f_h = load_font(42)
    sd.text((40, 210), "朱子学会", font=f_h, fill=(238, 208, 134))
    f_v = load_font(56)
    for vi, ch in enumerate("国学研究院"):
        sd.text((352, 56 + vi * 78), ch, font=f_v, fill=(224, 206, 176))
    rgb = np.array(sp_img, dtype=np.float32)
    c.set_region(1024, 1536, 1536, 2048, rgb, np.full((sh, sw), 0.55, dtype=np.float32), gloss=90, snow_rm=255)

    # 11. FOYER_GLOW (1536,1536 -> 2048,1792) — Dark architectural foyer backing behind _Win doorway glass (0 emissive)
    ew, eh = 512, 256
    ys = np.arange(eh, dtype=np.float32)[:, None] / float(eh)
    xs = np.arange(ew, dtype=np.float32)[None, :] / float(ew)
    rgb = np.zeros((eh, ew, 3), dtype=np.float32)
    rgb[:, :, 0] = 28
    rgb[:, :, 1] = 33
    rgb[:, :, 2] = 39
    mull = (np.abs(xs - 0.5) < 0.028) | (np.abs(ys - 0.35) < 0.032) | (xs < 0.04) | (xs > 0.96)
    rgb[mull] = (16, 18, 22)
    c.set_region(1536, 1536, 2048, 1792, rgb, np.where(mull, 0.72, 0.42), gloss=120, snow_rm=255)

    # 12. RIDGE_WHITE (1536,1792 -> 2048,2048) — Crisp lime-stuccoed Minnan roof ridges & pediment trim
    nf = make_noise(eh, ew, 361, 1.0)
    rgb = np.zeros((eh, ew, 3), dtype=np.float32)
    rgb[:, :, 0] = 228 + (nf - 0.5) * 10
    rgb[:, :, 1] = 224 + (nf - 0.5) * 10
    rgb[:, :, 2] = 214 + (nf - 0.5) * 10
    hmap = 0.60 + (nf - 0.5) * 0.06
    c.set_region(1536, 1792, 2048, 2048, rgb, hmap, normal_strength=2.0, gloss=58)

    c.save(
        "XMUAnthropologyMuseum",
        PROJECT_ROOT / "04_ProjectFiles" / "XMUAnthropologyMuseum",
        BACKUP_DIR,
    )


if __name__ == "__main__":
    build_sciart_textures()
    build_museum_textures()
    print("\n[DONE] Generated 2048x2048 5-map CS2 PBR atlases for both Lane 2B-1 Hero Landmarks.")
