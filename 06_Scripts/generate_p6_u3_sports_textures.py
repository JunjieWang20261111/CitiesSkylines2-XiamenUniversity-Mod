"""
Xiamen University (Siming Campus) — Phase 6A: Upgrade 3 Sports Complex
Procedural 2048x2048 CS2 v1.7.0f1 5-Map PBR Texture Atlas Generator
================================================================================
Generates TWO complete 2K 5-map PBR atlases matching real-world XMU reference photos:
  1. XMUSportsComplex:
       - Yanwu Field (演武场): sky-blue 8-lane track, emerald mowed soccer pitch,
         teal apron, curved bronze-red ribbed standing-seam East Grandstand roof
       - Shangxian Field (上弦场): terracotta-red 8-lane track, pale Fujian granite
         amphitheater bleachers + red-brick walkways, dark emerald glazed ceramic
         baluster parapet, and ceremonial charcoal-and-gold `場 弦 上` stone tablet + couplets
       - Outdoor Basketball Court Matrix: sky-blue border & keys, sage-green courts,
         crisp white markings, emerald hoop stanchions
  2. XMUSportsHalls:
       - Mingpei Gymnasium (明培体育馆): vibrant crimson-red standing-seam hip roof,
         modernist off-white board-form concrete, terracotta stair tiles, raised gold
         `明培体育馆` East plaque & royal-blue `爱厦大 / 爱体育` West fascia
       - Wang Qingming Natatorium (王清明游泳馆): warm red clinker face-brick,
         pale granite surround + raised gold `王清明游泳館` entrance lintel,
         50m 10-lane turquoise mosaic pool floor with dark-navy T-end lane markings,
         warm sand-beige tiled rooftop pool deck, white PTFE tensile membrane canopy

CS2 v1.7.0f1 HARD LAWS ENFORCED:
  - Pure ASCII PascalCase filenames, ZERO underscores in asset base name
  - Uniform 2048x2048 resolution across all 5 maps
  - _BaseColor.png   (RGBA, alpha=255)
  - _Normal.png      (RGB, OpenGL +Y)
  - _MaskMap.png     (RGBA: R=Metallic, G=Coat, B=0 STRICTLY, A=Glossiness)
  - _ControlMask.png (RGBA: RGB=0, A=SnowRemove 255=no snow)
  - _Emissive.png    (RGB: 100% PURE BLACK max == 0; night glow uses _Win.fbx!)

Usage:
  py 06_Scripts/generate_p6_u3_sports_textures.py
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = PROJECT_ROOT / "03_Texture_Sources" / "P6_U3_Sports"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"
FONTS_DIR = Path(r"C:\Windows\Fonts")

S = 2048


# =============================================================================
# Core PBR & Procedural Utilities
# =============================================================================

def rng_seed(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def fbm_noise(h: int, w: int, seed: int, octaves: tuple[tuple[int, float], ...] = ((8, 0.50), (24, 0.30), (72, 0.20))) -> np.ndarray:
    """Smooth tileable-friendly multi-octave value noise in [0, 1]."""
    rng = rng_seed(seed)
    acc = np.zeros((h, w), dtype=np.float32)
    wsum = 0.0
    for grid, weight in octaves:
        gh = max(2, min(h, grid))
        gw = max(2, min(w, grid))
        small = rng.random((gh, gw), dtype=np.float32)
        im = Image.fromarray((small * 255.0).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
        acc += (np.asarray(im, dtype=np.float32) / 255.0) * weight
        wsum += weight
    return np.clip(acc / max(wsum, 1e-6), 0.0, 1.0)


def height_to_normal_gl(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
    """Convert scalar heightfield [0..1] to OpenGL +Y RGB normal map uint8.
    In PIL image rows, y increases downward while UV V increases upward:
      dh/du = +dh/dx_img, dh/dv = -dh/dy_img -> nx = -dh/du * s, ny = -dh/dv * s = +dh/dy_img * s.
    """
    hf = hmap.astype(np.float32)
    dx = np.zeros_like(hf)
    dy = np.zeros_like(hf)
    dx[:, 1:-1] = (hf[:, 2:] - hf[:, :-2]) * 0.5
    dx[:, 0] = hf[:, 1] - hf[:, 0]
    dx[:, -1] = hf[:, -1] - hf[:, -2]
    dy[1:-1, :] = (hf[2:, :] - hf[:-2, :]) * 0.5
    dy[0, :] = hf[1, :] - hf[0, :]
    dy[-1, :] = hf[-1, :] - hf[-2, :]

    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(hf)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    out = np.empty((hf.shape[0], hf.shape[1], 3), dtype=np.uint8)
    out[:, :, 0] = np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip((nz * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    return out


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    for fn in candidates:
        p = FONTS_DIR / fn
        if p.is_file():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def uv_to_px_box(u0: float, v0: float, u1: float, v1: float, size: int = S) -> tuple[int, int, int, int]:
    """Blender UV (u0..u1, v0..v1) -> PIL pixel box (x0, y0, x1, y1)."""
    x0 = int(round(u0 * size))
    x1 = int(round(u1 * size))
    y0 = int(round((1.0 - v1) * size))
    y1 = int(round((1.0 - v0) * size))
    return (x0, y0, x1, y1)


class AtlasBuilder:
    def __init__(self, asset_name: str, size: int = S):
        self.asset_name = asset_name
        self.size = size
        self.base = np.zeros((size, size, 4), dtype=np.uint8)
        self.base[:, :, 3] = 255
        self.normal = np.zeros((size, size, 3), dtype=np.uint8)
        self.normal[:, :, 0] = 128
        self.normal[:, :, 1] = 128
        self.normal[:, :, 2] = 255
        self.mask = np.zeros((size, size, 4), dtype=np.uint8)
        self.mask[:, :, 3] = 52
        self.ctrl = np.zeros((size, size, 4), dtype=np.uint8)
        self.emis = np.zeros((size, size, 3), dtype=np.uint8)

    def put_region(
        self,
        u0: float, v0: float, u1: float, v1: float,
        rgb: np.ndarray,
        hmap: np.ndarray | None = None,
        normal_strength: float = 2.6,
        metal: int | np.ndarray = 0,
        coat: int | np.ndarray = 0,
        gloss: int | np.ndarray = 55,
        snow_rm: int | np.ndarray = 0,
    ):
        x0, y0, x1, y1 = uv_to_px_box(u0, v0, u1, v1, self.size)
        hh, ww = y1 - y0, x1 - x0
        assert rgb.shape[:2] == (hh, ww), f"Region RGB shape {rgb.shape} != {(hh, ww)}"
        self.base[y0:y1, x0:x1, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        self.base[y0:y1, x0:x1, 3] = 255
        if hmap is not None:
            self.normal[y0:y1, x0:x1] = height_to_normal_gl(hmap, normal_strength)
        else:
            self.normal[y0:y1, x0:x1] = (128, 128, 255)
        self.mask[y0:y1, x0:x1, 0] = np.clip(metal, 0, 255).astype(np.uint8) if isinstance(metal, np.ndarray) else metal
        self.mask[y0:y1, x0:x1, 1] = np.clip(coat, 0, 255).astype(np.uint8) if isinstance(coat, np.ndarray) else coat
        self.mask[y0:y1, x0:x1, 2] = 0  # STRICT CS2 LAW: B=0!
        self.mask[y0:y1, x0:x1, 3] = np.clip(gloss, 0, 255).astype(np.uint8) if isinstance(gloss, np.ndarray) else gloss
        self.ctrl[y0:y1, x0:x1, :3] = 0
        self.ctrl[y0:y1, x0:x1, 3] = np.clip(snow_rm, 0, 255).astype(np.uint8) if isinstance(snow_rm, np.ndarray) else snow_rm

    def save_all(self):
        # Hard assertions before writing!
        assert int(self.emis.max()) == 0, f"{self.asset_name}: Emissive must be 100% pure black!"
        assert int(self.mask[:, :, 2].max()) == 0, f"{self.asset_name}: MaskMap B must be strictly 0!"

        src_dir = SRC_ROOT / self.asset_name
        out_dir = PROJ_ROOT / self.asset_name
        src_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        files = [
            (f"{self.asset_name}_BaseColor.png", Image.fromarray(self.base, mode="RGBA")),
            (f"{self.asset_name}_Normal.png", Image.fromarray(self.normal, mode="RGB")),
            (f"{self.asset_name}_MaskMap.png", Image.fromarray(self.mask, mode="RGBA")),
            (f"{self.asset_name}_ControlMask.png", Image.fromarray(self.ctrl, mode="RGBA")),
            (f"{self.asset_name}_Emissive.png", Image.fromarray(self.emis, mode="RGB")),
        ]
        for fname, img in files:
            img.save(src_dir / fname, format="PNG")
            img.save(out_dir / fname, format="PNG")
            print(f"  [WROTE] {out_dir / fname} ({img.size[0]}x{img.size[1]} {img.mode})")


# =============================================================================
# Reusable Procedural Panel Generators
# =============================================================================

def make_soccer_pitch_panel(w: int, h: int, seed: int = 101) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Alternating mowed-stripe emerald soccer pitch with crisp white FIFA markings.
    Width axis = pitch short axis (goal-line width ~64m), Height axis = pitch long axis (touchline ~104m).
    """
    n_macro = fbm_noise(h, w, seed, ((10, 0.45), (32, 0.35), (96, 0.20)))
    n_micro = fbm_noise(h, w, seed + 1, ((160, 0.55), (384, 0.45)))

    # 18 crisp horizontal mowed grass stripes across pitch length (matching Yanwu & Shangxian aerial photos!)
    y_idx = np.arange(h)[:, None]
    stripe_idx = ((y_idx / h) * 18.0).astype(np.int32) % 2
    light_rgb = np.array([76.0, 134.0, 44.0], dtype=np.float32)
    dark_rgb = np.array([44.0, 94.0, 31.0], dtype=np.float32)

    rgb = np.where(stripe_idx[:, :, None] == 0, light_rgb, dark_rgb)
    # Subtle natural turf mottling + crumb texture
    mod = (n_macro - 0.5) * 16.0 + (n_micro - 0.5) * 10.0
    rgb = np.clip(rgb + mod[:, :, None], 18, 225)

    # Crisp white painted lines using PIL supersampling -> sharp anti-aliased markings!
    line_im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(line_im)
    pad_x = int(round(w * 0.045))
    pad_y = int(round(h * 0.040))
    x0, y0, x1, y1 = pad_x, pad_y, w - pad_x, h - pad_y
    fw, fh = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    lw = max(3, int(round(w * 0.0055)))

    # Outer touchlines & goal lines
    dr.rectangle([x0, y0, x1, y1], outline=255, width=lw)
    # Halfway line
    dr.line([x0, cy, x1, cy], fill=255, width=lw)
    # Center circle & spot
    r_cc = fw * 0.145
    dr.ellipse([cx - r_cc, cy - r_cc * (fh / fw) * 0.62, cx + r_cc, cy + r_cc * (fh / fw) * 0.62], outline=255, width=lw)
    # Wait: aspect ratio of UV mapped to 64m x 104m pitch:
    # u spans 64m, v spans 104m -> 1px in X = 64/w m, 1px in Y = 104/h m.
    # For a circular 9.15m radius on the ground: rx_px = (9.15/64)*fw, ry_px = (9.15/104)*fh!
    # Clear and redraw with TRUE physical metric proportions (64m x 104m)!
    line_im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(line_im)
    dr.rectangle([x0, y0, x1, y1], outline=255, width=lw)
    dr.line([x0, cy, x1, cy], fill=255, width=lw)

    rx_c = (9.15 / 64.0) * fw
    ry_c = (9.15 / 104.0) * fh
    dr.ellipse([cx - rx_c, cy - ry_c, cx + rx_c, cy + ry_c], outline=255, width=lw)
    dr.ellipse([cx - lw * 1.1, cy - lw * 1.1, cx + lw * 1.1, cy + lw * 1.1], fill=255)

    # Penalty areas (40.3m wide x 16.5m deep) & 6-yard goal areas (18.3m wide x 5.5m deep)
    pen_hw = (20.15 / 64.0) * fw
    pen_d = (16.5 / 104.0) * fh
    six_hw = (9.15 / 64.0) * fw
    six_d = (5.5 / 104.0) * fh
    spot_d = (11.0 / 104.0) * fh

    # Top (North) penalty box
    dr.rectangle([cx - pen_hw, y0, cx + pen_hw, y0 + pen_d], outline=255, width=lw)
    dr.rectangle([cx - six_hw, y0, cx + six_hw, y0 + six_d], outline=255, width=lw)
    dr.ellipse([cx - lw, y0 + spot_d - lw, cx + lw, y0 + spot_d + lw], fill=255)
    dr.arc([cx - rx_c, y0 + spot_d - ry_c, cx + rx_c, y0 + spot_d + ry_c], start=36, end=144, fill=255, width=lw)

    # Bottom (South) penalty box
    dr.rectangle([cx - pen_hw, y1 - pen_d, cx + pen_hw, y1], outline=255, width=lw)
    dr.rectangle([cx - six_hw, y1 - six_d, cx + six_hw, y1], outline=255, width=lw)
    dr.ellipse([cx - lw, y1 - spot_d - lw, cx + lw, y1 - spot_d + lw], fill=255)
    dr.arc([cx - rx_c, y1 - spot_d - ry_c, cx + rx_c, y1 - spot_d + ry_c], start=216, end=324, fill=255, width=lw)

    # Corner arcs
    crx, cry = (1.8 / 64.0) * fw, (1.8 / 104.0) * fh
    dr.arc([x0 - crx, y0 - cry, x0 + crx, y0 + cry], start=0, end=90, fill=255, width=lw)
    dr.arc([x1 - crx, y0 - cry, x1 + crx, y0 + cry], start=90, end=180, fill=255, width=lw)
    dr.arc([x1 - crx, y1 - cry, x1 + crx, y1 + cry], start=180, end=270, fill=255, width=lw)
    dr.arc([x0 - crx, y1 - cry, x0 + crx, y1 + cry], start=270, end=360, fill=255, width=lw)

    lmask = np.asarray(line_im, dtype=np.float32) / 255.0
    white_col = np.array([236.0, 240.0, 234.0], dtype=np.float32)
    rgb = rgb * (1.0 - lmask[:, :, None]) + white_col * lmask[:, :, None]

    hmap = 0.45 + n_micro * 0.35 + n_macro * 0.12 - lmask * 0.04
    gloss = np.full((h, w), 34, dtype=np.uint8)
    gloss = np.where(lmask > 0.3, 48, gloss).astype(np.uint8)
    return rgb, hmap, gloss


def make_running_track_strip(w: int, h: int, base_rgb: tuple[int, int, int], seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """8-lane synthetic rubber running track strip.
    U (x) = running direction around track; V (y) = radial lane coordinate across 8 lanes!
    """
    n_mac = fbm_noise(h, w, seed, ((12, 0.50), (36, 0.30), (96, 0.20)))
    n_epdm = fbm_noise(h, w, seed + 2, ((192, 0.55), (384, 0.45)))

    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = base_rgb[0]
    rgb[:, :, 1] = base_rgb[1]
    rgb[:, :, 2] = base_rgb[2]

    # Subtle lane-to-lane rubber shade & runner wear variation
    lane_y = np.linspace(0.0, 8.0, h, endpoint=False)[:, None]
    lane_id = np.floor(lane_y).astype(np.int32)
    lane_wear = ((lane_id % 2) * 5.0 - 2.5) + np.where(lane_id <= 1, -5.0, 0.0)
    rgb += lane_wear[:, :, None] + (n_mac - 0.5)[:, :, None] * 14.0 + (n_epdm - 0.5)[:, :, None] * 12.0

    # 9 razor-sharp white lane lines (inner border + 7 dividers + outer border)
    lmask = np.zeros((h, w), dtype=np.float32)
    margin = int(round(h * 0.032))
    usable = h - 2 * margin
    line_half = max(2, int(round(h * 0.0055)))
    for i in range(9):
        yc = int(round(margin + (usable * i) / 8.0))
        y0 = max(0, yc - line_half)
        y1 = min(h, yc + line_half + 1)
        lmask[y0:y1, :] = 1.0

    # Clean continuous 8-lane markings without artificial repeating cross-ticks
    white_col = np.array([236.0, 240.0, 242.0], dtype=np.float32)
    rgb = np.clip(rgb * (1.0 - lmask[:, :, None]) + white_col * lmask[:, :, None], 16, 248)

    hmap = 0.45 + n_epdm * 0.42 + lmask * 0.05
    gloss = np.where(lmask > 0.4, 72, 54).astype(np.uint8)
    return rgb, hmap, gloss


def make_basketball_block_panel(w: int, h: int, seed: int = 120) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """2x2 outdoor regulation basketball court block (56m E-W x 34m N-S) matching real XMU photos:
    Sky-blue acrylic border & paint keys + mint/sage-green playing surface + razor-sharp white markings!
    """
    n_mac = fbm_noise(h, w, seed, ((12, 0.5), (40, 0.3), (120, 0.2)))
    n_mic = fbm_noise(h, w, seed + 3, ((200, 0.6), (400, 0.4)))

    blue_rgb = np.array([58.0, 122.0, 178.0], dtype=np.float32)
    green_rgb = np.array([102.0, 152.0, 114.0], dtype=np.float32)

    im = Image.new("RGB", (w, h), tuple(int(c) for c in blue_rgb))
    dr = ImageDraw.Draw(im)
    lw = max(2, int(round(w * 0.0038)))

    # 2 columns (E-W: each 26m court inside 56m block) x 2 rows (N-S: each 15m court inside 34m block)
    # Margin: 1.5m outer, 1.0m center divider
    mx = w * (1.8 / 56.0)
    gx = w * (1.6 / 56.0)
    cw = (w - 2 * mx - gx) * 0.5
    my = h * (1.6 / 34.0)
    gy = h * (1.6 / 34.0)
    ch = (h - 2 * my - gy) * 0.5

    for row in range(2):
        for col in range(2):
            cx0 = mx + col * (cw + gx)
            cy0 = my + row * (ch + gy)
            cx1 = cx0 + cw
            cy1 = cy0 + ch
            midx = 0.5 * (cx0 + cx1)
            midy = 0.5 * (cy0 + cy1)

            # Green court interior
            dr.rectangle([cx0, cy0, cx1, cy1], fill=tuple(int(c) for c in green_rgb), outline=(238, 242, 242), width=lw)
            # Half-court line
            dr.line([midx, cy0, midx, cy1], fill=(238, 242, 242), width=lw)
            # Center circle (blue filled with white ring, radius 1.8m)
            rcx = cw * (1.8 / 26.0)
            rcy = ch * (1.8 / 15.0)
            dr.ellipse([midx - rcx, midy - rcy, midx + rcx, midy + rcy], fill=tuple(int(c) for c in blue_rgb), outline=(238, 242, 242), width=lw)

            # Left & Right painted keys (5.8m deep x 4.9m wide) + free-throw circles + 3-point arcs!
            kw = cw * (5.8 / 26.0)
            kh = ch * (4.9 / 15.0)
            r3x = cw * (6.75 / 26.0)
            r3y = ch * (6.75 / 15.0)
            bx_l = cx0 + cw * (1.575 / 26.0)
            bx_r = cx1 - cw * (1.575 / 26.0)

            # 3-point arcs
            dr.arc([bx_l - r3x, midy - r3y, bx_l + r3x, midy + r3y], start=-72, end=72, fill=(238, 242, 242), width=lw)
            dr.arc([bx_r - r3x, midy - r3y, bx_r + r3x, midy + r3y], start=108, end=252, fill=(238, 242, 242), width=lw)
            # Key boxes
            dr.rectangle([cx0, midy - kh * 0.5, cx0 + kw, midy + kh * 0.5], fill=tuple(int(c) for c in blue_rgb), outline=(238, 242, 242), width=lw)
            dr.rectangle([cx1 - kw, midy - kh * 0.5, cx1, midy + kh * 0.5], fill=tuple(int(c) for c in blue_rgb), outline=(238, 242, 242), width=lw)
            # Free-throw circles
            dr.ellipse([cx0 + kw - rcx, midy - rcy, cx0 + kw + rcx, midy + rcy], outline=(238, 242, 242), width=lw)
            dr.ellipse([cx1 - kw - rcx, midy - rcy, cx1 - kw + rcx, midy + rcy], outline=(238, 242, 242), width=lw)

    rgb = np.asarray(im, dtype=np.float32)
    rgb = np.clip(rgb + (n_mac - 0.5)[:, :, None] * 14.0 + (n_mic - 0.5)[:, :, None] * 8.0, 20, 248)
    hmap = 0.50 + n_mic * 0.25 + n_mac * 0.10
    gloss = np.full((h, w), 68, dtype=np.uint8)
    return rgb, hmap, gloss


def make_granite_ashlar(w: int, h: int, seed: int, base=(208, 203, 194), rows: int = 8, cols: int = 6) -> tuple[np.ndarray, np.ndarray]:
    """Pale Fujian granite masonry blocks with crisp mortar joints and coastal mineral speckle."""
    n_mac = fbm_noise(h, w, seed, ((10, 0.5), (32, 0.35), (96, 0.15)))
    n_speck = fbm_noise(h, w, seed + 5, ((180, 0.5), (360, 0.5)))
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = base
    hmap = np.full((h, w), 0.72, dtype=np.float32)

    rng = rng_seed(seed + 9)
    rh = h / rows
    cw = w / cols
    for r in range(rows):
        y0 = int(round(r * rh))
        y1 = int(round((r + 1) * rh))
        shift = 0.5 * cw if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = max(0, int(round(c * cw + shift)))
            x1 = min(w, int(round((c + 1) * cw + shift)))
            if x1 <= x0:
                continue
            tone = rng.uniform(-9.0, 9.0)
            rgb[y0:y1, x0:x1] += tone
            # Vertical joint
            if x0 > 0:
                rgb[y0:y1, max(0, x0 - 1):min(w, x0 + 2)] -= 28.0
                hmap[y0:y1, max(0, x0 - 1):min(w, x0 + 2)] = 0.22
        # Horizontal bed joint
        if y0 > 0:
            rgb[max(0, y0 - 1):min(h, y0 + 2), :] -= 30.0
            hmap[max(0, y0 - 1):min(h, y0 + 2), :] = 0.20

    rgb = np.clip(rgb + (n_mac - 0.5)[:, :, None] * 14.0 + (n_speck - 0.5)[:, :, None] * 14.0, 24, 245)
    hmap = np.clip(hmap + (n_speck - 0.5) * 0.14, 0.0, 1.0)
    return rgb, hmap


def make_brick_wall(w: int, h: int, seed: int, base=(168, 92, 76), mortar=(198, 190, 178), rows: int = 24, cols: int = 12) -> tuple[np.ndarray, np.ndarray]:
    """Warm Minnan clinker red-brick running-bond masonry."""
    n_mac = fbm_noise(h, w, seed, ((10, 0.5), (36, 0.35), (108, 0.15)))
    n_mic = fbm_noise(h, w, seed + 4, ((160, 0.6), (320, 0.4)))
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = base
    hmap = np.full((h, w), 0.78, dtype=np.float32)

    rng = rng_seed(seed + 13)
    rh = h / rows
    cw = w / cols
    for r in range(rows):
        y0 = int(round(r * rh))
        y1 = int(round((r + 1) * rh))
        shift = 0.5 * cw if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = max(0, int(round(c * cw + shift)))
            x1 = min(w, int(round((c + 1) * cw + shift)))
            if x1 <= x0:
                continue
            tone = rng.uniform(-14.0, 14.0)
            rgb[y0:y1, x0:x1, 0] += tone
            rgb[y0:y1, x0:x1, 1] += tone * 0.65
            rgb[y0:y1, x0:x1, 2] += tone * 0.55
            if x0 > 0:
                rgb[y0:y1, max(0, x0 - 1):min(w, x0 + 1)] = mortar
                hmap[y0:y1, max(0, x0 - 1):min(w, x0 + 1)] = 0.25
        if y0 > 0:
            rgb[max(0, y0 - 1):min(h, y0 + 2), :] = mortar
            hmap[max(0, y0 - 1):min(h, y0 + 2), :] = 0.22

    rgb = np.clip(rgb + (n_mac - 0.5)[:, :, None] * 14.0 + (n_mic - 0.5)[:, :, None] * 10.0, 20, 240)
    hmap = np.clip(hmap + (n_mic - 0.5) * 0.14, 0.0, 1.0)
    return rgb, hmap


def make_standing_seam_roof(w: int, h: int, seed: int, base=(186, 62, 52), n_ribs: int = 44) -> tuple[np.ndarray, np.ndarray]:
    """Standing-seam architectural metal roofing with crisp vertical rib profiles."""
    n_mac = fbm_noise(h, w, seed, ((10, 0.55), (32, 0.30), (96, 0.15)))
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = base
    hmap = np.full((h, w), 0.35, dtype=np.float32)

    xs = np.linspace(0.0, n_ribs, w, endpoint=False)
    frac = xs - np.floor(xs)
    # Sharp standing-seam rib ridge around frac in [0.0, 0.16]
    rib = np.where(frac < 0.14, np.sin((frac / 0.14) * math.pi), 0.0)
    groove = np.where((frac >= 0.14) & (frac < 0.20), 1.0, 0.0)
    rgb += rib[None, :, None] * 24.0 - groove[None, :, None] * 26.0
    hmap += rib[None, :] * 0.55 - groove[None, :] * 0.12

    # Subtle horizontal overlap seams
    for ys in range(h // 4, h, h // 4):
        rgb[ys:ys + 2, :] -= 14.0
        hmap[ys:ys + 2, :] -= 0.10

    rgb = np.clip(rgb + (n_mac - 0.5)[:, :, None] * 16.0, 18, 242)
    hmap = np.clip(hmap, 0.0, 1.0)
    return rgb, hmap


def draw_char_checked(dr: ImageDraw.ImageDraw, pos: tuple[float, float], ch: str, fonts: list[ImageFont.FreeTypeFont], fill: int, x_scale: float = 1.0):
    """Draw a character trying fonts in priority order, guaranteeing non-empty glyph rendering!
    Optional x_scale (<1.0) pre-compresses horizontal width so characters stay true 1:1 on wide architectural lintels!
    """
    for fnt in fonts:
        bb = dr.textbbox((0, 0), ch, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= 2 or th <= 2:
            continue
        scratch = Image.new("L", (tw + 8, th + 8), 0)
        ImageDraw.Draw(scratch).text((4 - bb[0], 4 - bb[1]), ch, fill=255, font=fnt)
        if np.count_nonzero(np.asarray(scratch)) > 25:
            if abs(x_scale - 1.0) > 0.02:
                nw = max(4, int(round((tw + 8) * x_scale)))
                nh = th + 8
                scaled = scratch.resize((nw, nh), Image.Resampling.LANCZOS)
                paste_x = int(round(pos[0] - nw * 0.5))
                paste_y = int(round(pos[1] - nh * 0.5))
                # Composite max into target draw image
                im_dst = dr._image
                cur = np.asarray(im_dst, dtype=np.uint8).copy()
                src = (np.asarray(scaled, dtype=np.float32) * (fill / 255.0)).astype(np.uint8)
                y0, y1 = max(0, paste_y), min(cur.shape[0], paste_y + nh)
                x0, x1 = max(0, paste_x), min(cur.shape[1], paste_x + nw)
                if y1 > y0 and x1 > x0:
                    cur[y0:y1, x0:x1] = np.maximum(cur[y0:y1, x0:x1], src[y0 - paste_y:y1 - paste_y, x0 - paste_x:x1 - paste_x])
                    im_dst.paste(Image.fromarray(cur, mode="L"))
                return nw
            dr.text((pos[0] - tw * 0.5 - bb[0], pos[1] - th * 0.5 - bb[1]), ch, fill=fill, font=fnt)
            return tw
    raise RuntimeError(f"Character '{ch}' failed to render in all fallback fonts!")


def make_shangxian_tablet_panel(w: int, h: int, seed: int = 160) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Shangxian Field iconic ceremonial granite rostrum front wall (mapped to 13.6m x 2.75m -> aspect ~4.95:1,
    while texture panel is 2:1 -> horizontal pre-compression ~0.42 makes glyphs & XMU crest true 1:1 in 3D!).
    """
    rgb, hmap = make_granite_ashlar(w, h, seed, base=(208, 202, 192), rows=6, cols=14)
    metal = np.zeros((h, w), dtype=np.uint8)
    gloss = np.full((h, w), 52, dtype=np.uint8)

    im_rgb = Image.fromarray(rgb.astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(im_rgb)

    # Subtle lower relief plinth strip & upper cornice shadow line
    dr.rectangle([0, int(h * 0.85), w, h], fill=(186, 180, 170))
    dr.line([0, int(h * 0.85), w, int(h * 0.85)], fill=(138, 132, 124), width=3)
    dr.line([0, int(h * 0.42), w, int(h * 0.42)], fill=(144, 138, 130), width=4)

    # Central upper black granite tablet (`場 弦 上`) — width 28% of 13.6m = 3.8m wide x 0.82m tall!
    tx0, ty0, tx1, ty1 = int(w * 0.36), int(h * 0.08), int(w * 0.64), int(h * 0.38)
    dr.rectangle([tx0 - 4, ty0 - 6, tx1 + 4, ty1 + 6], fill=(168, 162, 152))
    dr.rectangle([tx0, ty0, tx1, ty1], fill=(24, 26, 28), outline=(212, 174, 72), width=3)

    # Twin flanking vertical black couplet stelae tucked cleanly inside pilaster bays (u in ±2.8..±4.1m!)
    lx0, ly0, lx1, ly1 = int(w * 0.20), int(h * 0.46), int(w * 0.27), int(h * 0.82)
    rx0, ry0, rx1, ry1 = int(w * 0.73), int(h * 0.46), int(w * 0.80), int(h * 0.82)
    for bx0, by0, bx1, by1 in ((lx0, ly0, lx1, ly1), (rx0, ry0, rx1, ry1)):
        dr.rectangle([bx0 - 3, by0 - 5, bx1 + 3, by1 + 5], fill=(164, 158, 148))
        dr.rectangle([bx0, by0, bx1, by1], fill=(24, 26, 28))

    # Render gold calligraphy mask with aspect compensation (panel 4.95:1 / tex 2:1 = 2.47 -> x_scale = 0.44!)
    gold_mask = Image.new("L", (w, h), 0)
    gdr = ImageDraw.Draw(gold_mask)

    fsize_main = int(h * 0.23)
    fonts_main = [
        load_font(["STXINGKA.TTF"], size=fsize_main),
        load_font(["STKAITI.TTF"], size=int(fsize_main * 0.96)),
        load_font(["simkai.ttf"], size=int(fsize_main * 0.96)),
    ]
    chars = ["場", "弦", "上"]
    xs_pos = [tx0 + (tx1 - tx0) * f for f in (0.19, 0.50, 0.81)]
    yc_main = (ty0 + ty1) * 0.51
    for ch, xp in zip(chars, xs_pos):
        draw_char_checked(gdr, (xp, yc_main), ch, fonts_main, fill=255, x_scale=0.45)

    # Vertical gold couplets (`渐满清辉月上弦` on left, `日统连势汲于须` on right)
    fsize_coup = int(h * 0.048)
    fonts_coup = [
        load_font(["STXINGKA.TTF"], size=fsize_coup),
        load_font(["STKAITI.TTF"], size=fsize_coup),
        load_font(["simkai.ttf"], size=fsize_coup),
    ]
    for text_v, bx0, bx1 in (("渐满清辉月上弦", lx0, lx1), ("日统连势汲于须", rx0, rx1)):
        xc = (bx0 + bx1) * 0.5
        for idx, ch in enumerate(text_v):
            yc = ly0 + (ly1 - ly0) * (idx + 0.5) / len(text_v)
            draw_char_checked(gdr, (xc, yc), ch, fonts_coup, fill=240, x_scale=0.46)

    # True 1:1 circular blue-and-white XMU crest medallion (rx compressed by 2.47x so it renders perfectly round in 3D!)
    ccx, ccy = int(w * 0.50), int(h * 0.65)
    cry = int(h * 0.15)
    crx = int(round(cry / 2.47))
    dr.ellipse([ccx - crx, ccy - cry, ccx + crx, ccy + cry], fill=(232, 236, 240), outline=(42, 108, 168), width=3)
    dr.ellipse([ccx - int(crx * 0.72), ccy - int(cry * 0.72), ccx + int(crx * 0.72), ccy + int(cry * 0.72)], outline=(42, 108, 168), width=2)

    rgb_out = np.asarray(im_rgb, dtype=np.float32)
    gm = np.asarray(gold_mask, dtype=np.float32) / 255.0
    gold_col = np.array([232.0, 190.0, 74.0], dtype=np.float32)
    rgb_out = rgb_out * (1.0 - gm[:, :, None]) + gold_col * gm[:, :, None]

    # Shiny black stone + metallic raised gold letters
    stone_black = np.zeros((h, w), dtype=bool)
    stone_black[ty0:ty1, tx0:tx1] = True
    stone_black[ly0:ly1, lx0:lx1] = True
    stone_black[ry0:ry1, rx0:rx1] = True
    gloss[stone_black] = 165
    hmap[stone_black] = 0.65

    gold_blur = np.asarray(gold_mask.filter(ImageFilter.GaussianBlur(radius=1.0)), dtype=np.float32) / 255.0
    hmap = np.clip(hmap + gold_blur * 0.28, 0.0, 1.0)
    metal = np.where(gm > 0.25, 225, 0).astype(np.uint8)
    gloss = np.where(gm > 0.25, 215, gloss).astype(np.uint8)
    return rgb_out, hmap, metal, gloss


def make_emerald_baluster_panel(w: int, h: int, seed: int = 165) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Shangxian top crest railing (`04_细节_栏杆与石砌座席.webp`):
    Pale Fujian granite coping top & base framing dark emerald-green glazed ceramic bottle balusters!
    """
    rgb, hmap = make_granite_ashlar(w, h, seed, base=(208, 203, 194), rows=4, cols=6)
    gloss = np.full((h, w), 54, dtype=np.uint8)

    # Recessed dark shadow band between top rail (0..22%) and lower base (76..100%)
    y_top = int(h * 0.22)
    y_bot = int(h * 0.76)
    rgb[y_top:y_bot, :] = np.array([28.0, 38.0, 30.0])
    hmap[y_top:y_bot, :] = 0.15
    gloss[y_top:y_bot, :] = 35

    # Rhythmic bottle-shaped dark emerald ceramic balusters across width!
    n_bal = 16
    xs = np.linspace(0.0, n_bal, w, endpoint=False)
    xf = xs - np.floor(xs) - 0.5  # [-0.5, 0.5] per baluster cell
    ys = np.linspace(0.0, 1.0, y_bot - y_top)[:, None]
    # Vase/bottle profile width as function of vertical fraction
    half_w = 0.16 + 0.12 * np.sin(ys * math.pi) ** 1.4 + 0.06 * np.sin(ys * 3.0 * math.pi)
    inside = np.abs(xf[None, :]) < half_w
    cyl_shade = np.sqrt(np.clip(1.0 - (xf[None, :] / np.maximum(half_w, 1e-4)) ** 2, 0.0, 1.0))

    bal_r = 18.0 + cyl_shade * 26.0
    bal_g = 62.0 + cyl_shade * 64.0
    bal_b = 44.0 + cyl_shade * 42.0
    band = rgb[y_top:y_bot, :]
    band[:, :, 0] = np.where(inside, bal_r, band[:, :, 0])
    band[:, :, 1] = np.where(inside, bal_g, band[:, :, 1])
    band[:, :, 2] = np.where(inside, bal_b, band[:, :, 2])
    rgb[y_top:y_bot, :] = band
    hmap[y_top:y_bot, :] = np.where(inside, 0.45 + cyl_shade * 0.45, 0.15)
    gloss[y_top:y_bot, :] = np.where(inside, 215, 35)
    return rgb, hmap, gloss


def make_pool_floor_10lane(w: int, h: int, seed: int = 201) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Wang Qingming 50m x 23m rooftop open-air Olympic pool PBR specular water + submerged 10-lane markings:
    Luminous sky-blue / turquoise sunlit water with softly refracted dark-navy T-end lane lines,
    bright aqua caustics, and multi-scale wind-ripple normals (replaces unsupported _Wtr submesh!).
    U (x) = across pool width (23m, 10 lanes); V (y) = along 50m pool length!
    """
    n_mac = fbm_noise(h, w, seed, ((10, 0.45), (28, 0.35), (84, 0.20)))
    n_rip = fbm_noise(h, w, seed + 7, ((36, 0.50), (96, 0.35), (220, 0.15)))
    yy_w, xx_w = np.mgrid[0:h, 0:w].astype(np.float32)
    u_rad = xx_w * (2.0 * math.pi / w)
    v_rad = yy_w * (2.0 * math.pi / h)
    rip = (
        0.38 * np.sin(u_rad * 16.0 + v_rad * 10.0 + n_rip * 3.4)
        + 0.26 * np.sin(u_rad * 28.0 - v_rad * 18.0 + n_rip * 2.8)
        + 0.16 * np.cos(u_rad * 44.0 + v_rad * 32.0 + n_mac * 3.2)
    )
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0] = 28.0
    rgb[:, :, 1] = 172.0
    rgb[:, :, 2] = 224.0
    rgb += (n_mac - 0.5)[:, :, None] * 18.0 + rip[:, :, None] * 10.0

    # Subtle submerged ceramic mosaic tile grid + shimmering aqua caustics
    step = 16
    rgb[::step, :, :] *= 0.95
    rgb[:, ::step, :] *= 0.95

    # 10 dark-navy Olympic T-end lane lines softly refracted beneath clear pool water!
    im_line = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im_line)
    lw = max(5, int(round(w * 0.0085)))
    y_start = int(round(h * 0.045))
    y_end = int(round(h * 0.955))
    t_half = int(round(w * 0.022))

    for i in range(10):
        xc = int(round((i + 0.5) * w / 10.0))
        dr.line([xc, y_start, xc, y_end], fill=255, width=lw)
        dr.line([xc - t_half, y_start, xc + t_half, y_start], fill=255, width=lw)
        dr.line([xc - t_half, y_end, xc + t_half, y_end], fill=255, width=lw)
        ym = h // 2
        dr.line([xc - int(t_half * 0.55), ym, xc + int(t_half * 0.55), ym], fill=180, width=max(3, lw - 2))

    dr.rectangle([0, 0, w - 1, h - 1], outline=90, width=10)

    lm = (np.asarray(im_line, dtype=np.float32) / 255.0) * 0.78
    navy = np.array([18.0, 56.0, 92.0], dtype=np.float32)
    rgb = np.clip(rgb * (1.0 - lm[:, :, None]) + navy * lm[:, :, None], 10, 250)

    # Pure water surface ripple heightmap for sparkling HDRP reflections!
    hmap = np.clip(0.50 + rip * 0.22 + (n_rip - 0.5) * 0.08, 0.0, 1.0)
    gloss = np.full((h, w), 248, dtype=np.uint8)
    return rgb, hmap, gloss


def make_gold_sign_panel(
    w: int, h: int, text: str,
    bg_rgb: tuple[int, int, int],
    seed: int,
    font_size_frac: float = 0.48,
    letter_spacing_frac: float = 0.14,
    is_granite: bool = False,
    char_x_scale: float = 1.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Architectural concrete or granite sign fascia with large gleaming raised metallic gold Chinese calligraphy!"""
    if is_granite:
        rgb, hmap = make_granite_ashlar(w, h, seed, base=bg_rgb, rows=2, cols=8)
    else:
        n_mac = fbm_noise(h, w, seed, ((10, 0.5), (36, 0.35), (110, 0.15)))
        rgb = np.zeros((h, w, 3), dtype=np.float32)
        rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = bg_rgb
        rgb = np.clip(rgb + (n_mac - 0.5)[:, :, None] * 12.0, 20, 248)
        hmap = 0.55 + (n_mac - 0.5) * 0.08
        # Subtle architectural concrete panel vertical expansion seams
        for sx in range(w // 6, w, w // 6):
            rgb[:, sx:sx + 2] -= 14.0
            hmap[:, sx:sx + 2] -= 0.12

    # Render crisp gold calligraphy centered across panel (with per-char verified glyph fallback!)
    mask_im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(mask_im)
    fsize = int(round(h * font_size_frac))
    chars = list(text)
    fonts = [
        load_font(["STXINGKA.TTF"], size=fsize),
        load_font(["STKAITI.TTF"], size=int(fsize * 0.94)),
        load_font(["simkai.ttf"], size=int(fsize * 0.94)),
    ]
    n_c = len(chars)
    x_span = w * 0.84
    x_start = (w - x_span) * 0.5
    step_x = x_span / max(n_c, 1)
    yc = h * 0.50
    for idx, ch in enumerate(chars):
        xc = x_start + (idx + 0.5) * step_x
        draw_char_checked(dr, (xc, yc), ch, fonts, fill=255, x_scale=char_x_scale)

    # Subtle drop shadow on concrete behind raised 3D metal lettering
    shadow_im = mask_im.filter(ImageFilter.GaussianBlur(radius=3.5))
    sh = np.roll(np.asarray(shadow_im, dtype=np.float32) / 255.0, shift=(4, 4), axis=(0, 1))
    rgb *= (1.0 - sh[:, :, None] * 0.36)

    gm = np.asarray(mask_im, dtype=np.float32) / 255.0
    gold_col = np.array([224.0, 178.0, 58.0], dtype=np.float32)
    rgb = np.clip(rgb * (1.0 - gm[:, :, None]) + gold_col * gm[:, :, None], 16, 250)

    g_bevel = np.asarray(mask_im.filter(ImageFilter.GaussianBlur(radius=1.4)), dtype=np.float32) / 255.0
    hmap = np.clip(hmap + g_bevel * 0.36, 0.0, 1.0)
    metal = np.where(gm > 0.25, 230, 0).astype(np.uint8)
    gloss = np.where(gm > 0.25, 222, 58).astype(np.uint8)
    return rgb, hmap, metal, gloss


def make_mingpei_west_panel(w: int, h: int, seed: int = 230) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mingpei West fascia (`02_正面_两侧楼梯与首层入口.png`): `爱厦大` [XMU Shield] `爱体育` in royal blue!"""
    n_mac = fbm_noise(h, w, seed, ((10, 0.5), (36, 0.35), (110, 0.15)))
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (232, 230, 224)
    rgb = np.clip(rgb + (n_mac - 0.5)[:, :, None] * 12.0, 20, 248)
    hmap = 0.55 + (n_mac - 0.5) * 0.08

    im = Image.fromarray(rgb.astype(np.uint8), mode="RGB")
    dr = ImageDraw.Draw(im)
    mask_im = Image.new("L", (w, h), 0)
    mdr = ImageDraw.Draw(mask_im)

    font = load_font(["msyhbd.ttc", "simhei.ttf", "STKAITI.TTF"], size=int(h * 0.38))
    blue_col = (26, 76, 152)
    for txt, xc_f in (("爱厦大", 0.27), ("爱体育", 0.73)):
        bb = dr.textbbox((0, 0), txt, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        px = w * xc_f - tw * 0.5 - bb[0]
        py = h * 0.50 - th * 0.5 - bb[1]
        dr.text((px, py), txt, fill=blue_col, font=font)
        mdr.text((px, py), txt, fill=255, font=font)

    # Central royal-blue & crimson XMU Sports Emblem shield
    cx, cy = w // 2, h // 2
    r = int(h * 0.28)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=blue_col, outline=(228, 232, 238), width=4)
    dr.polygon([(cx - r // 2, cy - r // 3), (cx + r // 2, cy - r // 3), (cx, cy + int(r * 0.55))], fill=(195, 58, 46))
    mdr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=220)

    rgb_out = np.asarray(im, dtype=np.float32)
    bm = np.asarray(mask_im.filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    hmap = np.clip(hmap + bm * 0.25, 0.0, 1.0)
    gloss = np.where(bm > 0.25, 165, 55).astype(np.uint8)
    return rgb_out, hmap, gloss


# =============================================================================
# Build Atlas 1: XMUSportsComplex
# =============================================================================

def build_sports_complex_atlas():
    print("\n=== Generating XMUSportsComplex 2048x2048 PBR Atlas ===")
    ab = AtlasBuilder("XMUSportsComplex", S)

    # 1. SOCCER_PITCH (0.00..0.50, 0.50..1.00) -> 1024x1024
    rgb, hm, gl = make_soccer_pitch_panel(1024, 1024, seed=101)
    ab.put_region(0.00, 0.50, 0.50, 1.00, rgb, hm, normal_strength=2.2, gloss=gl, snow_rm=0)

    # 2. BASKETBALL_COURT (0.50..1.00, 0.50..1.00) -> 1024x1024
    rgb, hm, gl = make_basketball_block_panel(1024, 1024, seed=120)
    ab.put_region(0.50, 0.50, 1.00, 1.00, rgb, hm, normal_strength=1.8, gloss=gl, snow_rm=0)

    # 3. YANWU_BLUE_TRACK (0.00..0.50, 0.25..0.50) -> 1024x512
    rgb, hm, gl = make_running_track_strip(1024, 512, base_rgb=(46, 114, 168), seed=130)
    ab.put_region(0.00, 0.25, 0.50, 0.50, rgb, hm, normal_strength=2.4, gloss=gl, snow_rm=0)

    # 4. SHANGXIAN_RED_TRACK (0.50..1.00, 0.25..0.50) -> 1024x512
    rgb, hm, gl = make_running_track_strip(1024, 512, base_rgb=(168, 60, 50), seed=140)
    ab.put_region(0.50, 0.25, 1.00, 0.50, rgb, hm, normal_strength=2.4, gloss=gl, snow_rm=0)

    # 5. BRONZE_RIBBED_ROOF (0.00..0.25, 0.00..0.25) -> 512x512 (Yanwu East Grandstand bronze-red curved arch roof!)
    rgb, hm = make_standing_seam_roof(512, 512, seed=150, base=(134, 62, 52), n_ribs=42)
    ab.put_region(0.00, 0.00, 0.25, 0.25, rgb, hm, normal_strength=4.2, metal=170, gloss=158, snow_rm=0)

    # 6. GRANITE_BLEACHER (0.25..0.50, 0.125..0.25) -> 512x256
    rgb, hm = make_granite_ashlar(512, 256, seed=155, base=(208, 203, 194), rows=6, cols=8)
    ab.put_region(0.25, 0.125, 0.50, 0.25, rgb, hm, normal_strength=2.8, gloss=50, snow_rm=0)

    # 7. RED_BRICK_TREAD (0.25..0.50, 0.00..0.125) -> 512x256
    rgb, hm = make_brick_wall(512, 256, seed=158, base=(162, 92, 74), mortar=(188, 178, 166), rows=14, cols=10)
    ab.put_region(0.25, 0.00, 0.50, 0.125, rgb, hm, normal_strength=3.0, gloss=42, snow_rm=0)

    # 8. SHANGXIAN_TABLET (0.50..0.75, 0.125..0.25) -> 512x256 (Rostrum front wall w/ gold `場 弦 上` & couplets!)
    rgb, hm, mt, gl = make_shangxian_tablet_panel(512, 256, seed=160)
    ab.put_region(0.50, 0.125, 0.75, 0.25, rgb, hm, normal_strength=3.4, metal=mt, gloss=gl, snow_rm=255)

    # 9. EMERALD_BALUSTER (0.50..0.75, 0.00..0.125) -> 512x256 (Shangxian top emerald bottle-baluster parapet!)
    rgb, hm, gl = make_emerald_baluster_panel(512, 256, seed=165)
    ab.put_region(0.50, 0.00, 0.75, 0.125, rgb, hm, normal_strength=3.6, gloss=gl, snow_rm=255)

    # 10. TEAL_APRON_DZONE (0.75..0.875, 0.125..0.25) -> 256x256 (Teal-green outer stadium apron!)
    n_ap = fbm_noise(256, 256, 170, ((12, 0.5), (48, 0.3), (128, 0.2)))
    rgb = np.zeros((256, 256, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (44, 126, 102)
    rgb = np.clip(rgb + (n_ap - 0.5)[:, :, None] * 14.0, 18, 220)
    ab.put_region(0.75, 0.125, 0.875, 0.25, rgb, 0.5 + (n_ap - 0.5) * 0.25, normal_strength=2.0, gloss=48, snow_rm=0)

    # 11. DARK_STEEL_METAL (0.875..1.00, 0.125..0.25) -> 256x256 (Jump D-zones, grandstand underside, recessed backing!)
    n_ds = fbm_noise(256, 256, 175, ((16, 0.5), (64, 0.5)))
    rgb = np.zeros((256, 256, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (52, 56, 60)
    rgb = np.clip(rgb + (n_ds - 0.5)[:, :, None] * 12.0, 18, 120)
    ab.put_region(0.875, 0.125, 1.00, 0.25, rgb, 0.5 + (n_ds - 0.5) * 0.18, normal_strength=1.6, metal=120, gloss=110, snow_rm=255)

    # 12. WHITE_GOAL_CONCRETE (0.75..0.875, 0.00..0.125) -> 256x256 (Clean concrete columns, white goal frames, backboards!)
    n_wc = fbm_noise(256, 256, 180, ((12, 0.5), (48, 0.5)))
    rgb = np.zeros((256, 256, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (232, 232, 228)
    rgb = np.clip(rgb + (n_wc - 0.5)[:, :, None] * 10.0, 180, 250)
    ab.put_region(0.75, 0.00, 0.875, 0.125, rgb, 0.5 + (n_wc - 0.5) * 0.12, normal_strength=1.4, gloss=95, snow_rm=255)

    # 13. HOOP_GREEN_TRIM (0.875..1.00, 0.00..0.125) -> 256x256 (Signature XMU green steel basketball hoop stanchions!)
    n_hg = fbm_noise(256, 256, 185, ((12, 0.5), (48, 0.5)))
    rgb = np.zeros((256, 256, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (44, 142, 84)
    rgb = np.clip(rgb + (n_hg - 0.5)[:, :, None] * 10.0, 20, 210)
    ab.put_region(0.875, 0.00, 1.00, 0.125, rgb, 0.5 + (n_hg - 0.5) * 0.12, normal_strength=1.4, metal=110, gloss=145, snow_rm=255)

    ab.save_all()


# =============================================================================
# Build Atlas 2: XMUSportsHalls
# =============================================================================

def build_sports_halls_atlas():
    print("\n=== Generating XMUSportsHalls 2048x2048 PBR Atlas ===")
    ab = AtlasBuilder("XMUSportsHalls", S)

    # 1. POOL_FLOOR_10LANE (0.00..0.50, 0.50..1.00) -> 1024x1024 (PBR specular water + submerged 10-lane markings, SnowRemove=255!)
    rgb, hm, gl = make_pool_floor_10lane(1024, 1024, seed=201)
    ab.put_region(0.00, 0.50, 0.50, 1.00, rgb, hm, normal_strength=2.6, metal=14, coat=248, gloss=gl, snow_rm=255)

    # 2. CRIMSON_METAL_ROOF (0.50..1.00, 0.50..1.00) -> 1024x1024 (Mingpei vibrant crimson-red pyramidal hip roof!)
    rgb, hm = make_standing_seam_roof(1024, 1024, seed=205, base=(192, 66, 56), n_ribs=64)
    ab.put_region(0.50, 0.50, 1.00, 1.00, rgb, hm, normal_strength=3.6, metal=95, gloss=138, snow_rm=0)

    # 3. WHITE_CONCRETE_ARCH (0.00..0.25, 0.25..0.50) -> 512x512 (Mingpei wings/fascia/soffit, Wang Qingming swooping white catenary beam!)
    n_c = fbm_noise(512, 512, 210, ((10, 0.5), (36, 0.35), (120, 0.15)))
    rgb = np.zeros((512, 512, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (232, 230, 224)
    rgb = np.clip(rgb + (n_c - 0.5)[:, :, None] * 14.0, 180, 248)
    hm = 0.55 + (n_c - 0.5) * 0.14
    for sx in range(64, 512, 64):
        rgb[:, sx:sx + 2] -= 13.0
        hm[:, sx:sx + 2] -= 0.14
    for sy in range(128, 512, 128):
        rgb[sy:sy + 2, :] -= 12.0
        hm[sy:sy + 2, :] -= 0.12
    ab.put_region(0.00, 0.25, 0.25, 0.50, rgb, hm, normal_strength=2.2, gloss=56, snow_rm=0)

    # 4. RED_BRICK_FACADE (0.25..0.50, 0.25..0.50) -> 512x512 (Wang Qingming warm terracotta-red clinker brick piers!)
    rgb, hm = make_brick_wall(512, 512, seed=215, base=(176, 98, 84), mortar=(198, 192, 184), rows=32, cols=14)
    ab.put_region(0.25, 0.25, 0.50, 0.50, rgb, hm, normal_strength=3.0, gloss=54, snow_rm=0)

    # 5. STAIR_RED_BRICK (0.50..0.75, 0.25..0.50) -> 512x512 (Mingpei twin grand terracotta-red stair treads!)
    rgb, hm = make_brick_wall(512, 512, seed=220, base=(172, 70, 54), mortar=(120, 62, 50), rows=22, cols=12)
    ab.put_region(0.50, 0.25, 0.75, 0.50, rgb, hm, normal_strength=3.2, gloss=62, snow_rm=0)

    # 6. TENSILE_PTFE_MEMBRANE (0.75..1.00, 0.25..0.50) -> 512x512 (Wang Qingming gleaming white cable-stayed tensile membrane canopy!)
    n_t = fbm_noise(512, 512, 225, ((12, 0.55), (40, 0.30), (120, 0.15)))
    rgb = np.zeros((512, 512, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (244, 246, 248)
    rgb = np.clip(rgb + (n_t - 0.5)[:, :, None] * 8.0, 220, 254)
    hm = 0.52 + (n_t - 0.5) * 0.08
    # Subtle welded PTFE panel seams
    for sx in range(64, 512, 64):
        rgb[:, sx:sx + 2] -= 10.0
        hm[:, sx:sx + 2] += 0.18
    ab.put_region(0.75, 0.25, 1.00, 0.50, rgb, hm, normal_strength=2.0, coat=90, gloss=168, snow_rm=255)

    # 7. SIGN_MINGPEI_EAST (0.00..0.50, 0.125..0.25) -> 1024x256 (mapped to 10.4m x 1.75m = 5.9:1 -> x_scale=0.68 for crisp 1:1 glyphs!)
    rgb, hm, mt, gl = make_gold_sign_panel(
        1024, 256, "明培体育馆", bg_rgb=(234, 232, 226), seed=230,
        font_size_frac=0.62, letter_spacing_frac=0.20, is_granite=False, char_x_scale=0.68,
    )
    ab.put_region(0.00, 0.125, 0.50, 0.25, rgb, hm, normal_strength=3.6, metal=mt, gloss=gl, snow_rm=255)

    # 8. SIGN_WANGQINGMING_LINTEL (0.50..1.00, 0.125..0.25) -> 1024x256 (mapped to 8.4m x 1.60m = 5.25:1 -> x_scale=0.76 for crisp 1:1 glyphs!)
    rgb, hm, mt, gl = make_gold_sign_panel(
        1024, 256, "王清明游泳館", bg_rgb=(218, 216, 210), seed=235,
        font_size_frac=0.58, letter_spacing_frac=0.14, is_granite=True, char_x_scale=0.76,
    )
    ab.put_region(0.50, 0.125, 1.00, 0.25, rgb, hm, normal_strength=3.6, metal=mt, gloss=gl, snow_rm=255)

    # 9. SIGN_MINGPEI_WEST (0.00..0.50, 0.00..0.125) -> 1024x256 (Royal-blue `爱厦大 [Shield] 爱体育`!)
    rgb, hm, gl = make_mingpei_west_panel(1024, 256, seed=240)
    ab.put_region(0.00, 0.00, 0.50, 0.125, rgb, hm, normal_strength=2.6, gloss=gl, snow_rm=255)

    # 10. POOL_DECK_TILE (0.50..0.75, 0.00..0.125) -> 512x256 (Warm sand-beige non-slip rooftop pool deck tiles!)
    n_pd = fbm_noise(256, 512, 245, ((12, 0.5), (48, 0.3), (128, 0.2)))
    rgb = np.zeros((256, 512, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (206, 190, 166)
    rgb = np.clip(rgb + (n_pd - 0.5)[:, :, None] * 14.0, 120, 240)
    hm = np.full((256, 512), 0.72, dtype=np.float32)
    for step_y in range(0, 256, 16):
        rgb[step_y:step_y + 1, :] -= 24.0
        hm[step_y:step_y + 1, :] = 0.30
    for step_x in range(0, 512, 16):
        rgb[:, step_x:step_x + 1] -= 24.0
        hm[:, step_x:step_x + 1] = 0.30
    ab.put_region(0.50, 0.00, 0.75, 0.125, rgb, hm, normal_strength=2.6, gloss=64, snow_rm=255)

    # 11. GRANITE_TRIM_BLEACHER (0.75..0.875, 0.00..0.125) -> 256x256 (Cool light-grey concrete columns, portal trim, rooftop bleachers!)
    rgb, hm = make_granite_ashlar(256, 256, seed=250, base=(204, 203, 199), rows=6, cols=4)
    ab.put_region(0.75, 0.00, 0.875, 0.125, rgb, hm, normal_strength=2.4, gloss=58, snow_rm=0)

    # 12. DARK_LOBBY_MULLION (0.875..1.00, 0.00..0.125) -> 256x256 (Dark architectural interior lobby backing & anodized mullions!)
    n_dm = fbm_noise(256, 256, 255, ((16, 0.5), (64, 0.5)))
    rgb = np.zeros((256, 256, 3), dtype=np.float32)
    rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2] = (34, 40, 46)
    rgb = np.clip(rgb + (n_dm - 0.5)[:, :, None] * 10.0, 16, 80)
    ab.put_region(0.875, 0.00, 1.00, 0.125, rgb, 0.5 + (n_dm - 0.5) * 0.15, normal_strength=1.4, metal=110, gloss=120, snow_rm=255)

    ab.save_all()


def main():
    build_sports_complex_atlas()
    build_sports_halls_atlas()
    print("\n[DONE] Both Phase 6A Sports 2048x2048 PBR texture atlases generated & verified!")


if __name__ == "__main__":
    main()
