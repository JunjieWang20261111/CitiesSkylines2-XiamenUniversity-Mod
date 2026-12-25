"""
Generate 1024x1024 Color-Coded 5-Map CS2 PBR Atlas for Phase 0 XMUCampusMassing
===============================================================================
Creates a strictly compliant CS2 5-texture set (1024x1024, 4x4 = 16 tiles of
256x256 px) color-coded to match CS2_Campus_Blueprint_v4.svg so every Base tier
and all 5 on-campus Upgrade slots are instantly identifiable inside Cities:
Skylines II Asset Editor & Sandbox.

Outputs (to 04_ProjectFiles/XMUCampusMassing & backup in 03_Texture_Sources):
  XMUCampusMassing_BaseColor.png   (RGBA)
  XMUCampusMassing_Normal.png      (RGB, OpenGL +Y)
  XMUCampusMassing_MaskMap.png     (RGBA: R=Metal, G=Coat, B=0, A=Glossiness)
  XMUCampusMassing_ControlMask.png (RGBA: RGB=0, A=SnowRemove)
  XMUCampusMassing_Emissive.png    (RGB, subtle night massing grid glow)

Usage:
  py 06_Scripts/generate_p0_massing_textures.py
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
import numpy as np
from PIL import Image

ASSET_NAME = "XMUCampusMassing"
SIZE = 1024
TILE = 256  # 4x4 grid

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
OUT_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME
BACKUP_DIR = PROJECT_ROOT / "03_Texture_Sources" / "P0_CampusMassing"

# 4x4 Palette Grid: (col 0..3, row_from_bottom 0..3) -> (RGB, glossiness, snow_remove, emissive_rgb, pattern)
# Note: UV (u, v) has v=0 at bottom, while numpy image y=0 is at top -> y0 = (3 - row) * TILE
TILES = {
    # Row 3 (top in image, v in 0.75..1.00)
    (0, 3): ((232, 224, 210), 48,   0, (24, 20, 14),  "facade"),  # BASE_T1_WALL (Granite cream)
    (1, 3): ((196,  86,  56), 72,   0, ( 0,  0,  0),  "roof"),    # BASE_T1_ROOF (Hero Brick Red)
    (2, 3): (( 44, 132,  96), 115,  0, ( 0,  0,  0),  "roof"),    # QUNXIAN_ROOF (Emerald Glazed)
    (3, 3): ((220, 140,  88), 64,   0, ( 0,  0,  0),  "roof"),    # BASE_T2_ROOF (Semi-Custom Terracotta)

    # Row 2 (v in 0.50..0.75)
    (0, 2): ((236, 230, 218), 44,   0, (20, 17, 12),  "facade"),  # BASE_T3_WALL (Dorm warm white)
    (1, 2): ((228, 186, 142), 55,   0, ( 0,  0,  0),  "roof"),    # BASE_T3_ROOF (Dorm pale sand)
    (2, 2): (( 18, 138, 102), 85, 255, (28, 95, 72),  "solid"),   # U1_GATE (Emerald Gate Marker)
    (3, 2): (( 84,  92,  94), 40,   0, ( 0,  0,  0),  "solid"),   # LOT_CURB / Campus Roads

    # Row 1 (v in 0.25..0.50)
    (0, 1): ((144,  84, 186), 88,   0, (55, 34, 78),  "facade"),  # U2_SONGEN (Royal Purple + tower bands)
    (1, 1): (( 82, 184, 212), 230, 255, ( 8, 28, 38), "water"),   # U2_LAKE (Furong Lake glossy water)
    (2, 1): (( 48, 132, 204), 80,   0, (18, 36, 56),  "facade"),  # U3_SPORTS_BLDG (Cobalt Blue)
    (3, 1): (( 42, 124, 206), 60,   0, ( 0,  0,  0),  "track"),   # U3_YANWU_TRACK (Signature Blue Track)

    # Row 0 (bottom in image, v in 0.00..0.25)
    (0, 0): (( 82, 162, 104), 32,   0, ( 0,  0,  0),  "turf"),    # U3_PITCH_GREEN (Soccer Turf)
    (1, 0): ((202, 112,  84), 56,   0, ( 0,  0,  0),  "track"),   # U3_SHANGXIAN_TRACK (Red Track)
    (2, 0): ((216, 156,  34), 82,   0, (60, 44, 14),  "facade"),  # U4_LIBRARY (Warm Gold + Statue)
    (3, 0): ((198,  44,  84), 76,   0, (52, 16, 26),  "facade"),  # U5_JIANNAN (Deep Crimson)
}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    base = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    base[:, :, 3] = 255
    normal = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
    normal[:, :, 0] = 128
    normal[:, :, 1] = 128
    normal[:, :, 2] = 255
    mask = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    ctrl = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    emis = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)

    rng = np.random.default_rng(42)

    for (col, row), (rgb, gloss, snow_rm, em_rgb, pat) in TILES.items():
        x0 = col * TILE
        y0 = (3 - row) * TILE
        x1, y1 = x0 + TILE, y0 + TILE

        patch = np.zeros((TILE, TILE, 3), dtype=np.float32)
        patch[:, :, 0] = rgb[0]
        patch[:, :, 1] = rgb[1]
        patch[:, :, 2] = rgb[2]

        # Subtle micro-noise so surfaces don't look plastic
        noise = (rng.random((TILE, TILE, 1)) - 0.5) * 8.0
        patch += noise

        em_patch = np.zeros((TILE, TILE, 3), dtype=np.uint8)

        if pat == "facade":
            # Horizontal floor bands + subtle window rhythm for instant 3D scale reading in CS2
            for band in range(0, TILE, 32):
                patch[band:band + 4, :, :] *= 0.84
                # Subtle warm window squares inside each band
                for wx in range(8, TILE - 8, 24):
                    patch[band + 10:band + 24, wx:wx + 12, :] *= 0.78
                    if em_rgb != (0, 0, 0) and ((wx // 24 + band // 32) % 3 != 0):
                        em_patch[band + 11:band + 23, wx + 1:wx + 11, :] = em_rgb
        elif pat == "roof":
            # Subtle tile rib lines
            for rx in range(0, TILE, 12):
                patch[:, rx:rx + 2, :] *= 0.90
        elif pat == "track":
            # Crisp concentric white lane stripes
            for ly in range(28, TILE - 16, 36):
                patch[ly:ly + 3, :, :] = (242, 246, 250)
        elif pat == "turf":
            # Mowed stadium stripes
            for sx in range(0, TILE, 32):
                if (sx // 32) % 2 == 0:
                    patch[:, sx:sx + 32, :] *= 0.93
        elif pat == "water":
            # Soft ripple variation
            yy, xx = np.mgrid[0:TILE, 0:TILE]
            wave = np.sin(xx * 0.14 + yy * 0.08) * 7.0
            patch += wave[:, :, None]
            em_patch[:, :, :] = em_rgb
        elif pat == "solid" and em_rgb != (0, 0, 0):
            em_patch[:, :, :] = em_rgb

        base[y0:y1, x0:x1, :3] = np.clip(patch, 0, 255).astype(np.uint8)
        mask[y0:y1, x0:x1, 3] = gloss
        ctrl[y0:y1, x0:x1, 3] = snow_rm
        emis[y0:y1, x0:x1, :] = em_patch

    # Split lower half of tile (3, 2) [LOT_CURB] into U6_NANPUTUO Temple Saffron-Amber (v in 0.50..0.625 -> y in 384..512)
    nx0, nx1 = 3 * TILE, 4 * TILE
    ny0, ny1 = 1 * TILE + TILE // 2, 2 * TILE
    n_patch = np.zeros((TILE // 2, TILE, 3), dtype=np.float32)
    n_patch[:, :, 0] = 220.0
    n_patch[:, :, 1] = 112.0
    n_patch[:, :, 2] = 32.0
    n_patch += (rng.random((TILE // 2, TILE, 1)) - 0.5) * 8.0
    for band in range(0, TILE // 2, 28):
        n_patch[band:band + 3, :, :] *= 0.82
    base[ny0:ny1, nx0:nx1, :3] = np.clip(n_patch, 0, 255).astype(np.uint8)
    mask[ny0:ny1, nx0:nx1, 3] = 88
    ctrl[ny0:ny1, nx0:nx1, 3] = 0
    emis[ny0:ny1, nx0:nx1, :] = (58, 30, 8)

    outputs = [
        (f"{ASSET_NAME}_BaseColor.png",   Image.fromarray(base, mode="RGBA")),
        (f"{ASSET_NAME}_Normal.png",      Image.fromarray(normal, mode="RGB")),
        (f"{ASSET_NAME}_MaskMap.png",     Image.fromarray(mask, mode="RGBA")),
        (f"{ASSET_NAME}_ControlMask.png", Image.fromarray(ctrl, mode="RGBA")),
        (f"{ASSET_NAME}_Emissive.png",    Image.fromarray(emis, mode="RGB")),
    ]
    for fname, img in outputs:
        p = OUT_DIR / fname
        img.save(p, format="PNG")
        shutil.copy2(p, BACKUP_DIR / fname)
        print(f"[WROTE] {p} ({img.size[0]}x{img.size[1]} {img.mode})")


if __name__ == "__main__":
    main()
