"""
Xiamen University (CS2) — Phase 1: 8 Tier 3 Jiageng Modular Building Kits
=========================================================================
Builds all 8 standardized Jiageng-style StaticObject building kits covering the
135 Tier 3 campus buildings in CS2_Campus_Blueprint_v4.json, each complete with:
  - <AssetName>.fbx          (LOD0 detailed Jiageng architecture, 1 material)
  - <AssetName>_Win.fbx      (ZERO materials, 3D parallax interior window quads)
  - <AssetName>_LOD1.fbx     (<48% faces, clean mid-distance geometry)
  - <AssetName>_LOD2.fbx     (<120 faces, crisp pitched-roof distant silhouette)
  - settings.json            (official CS2 sharedAssets texture sharing)

All 8 kits share the identical UV layout matching generate_p1_jiageng_trimsheet.py,
strictly obey CS2 naming (no underscores in base names), Blender 1u=1m (-Y front),
FBX_SCALE_NONE + bake_space_transform=True, and analytical outward normals verified
via Cycles Backface-Culled QA showcase renders.

Master .blend saved to:
  02_Blender_Models/Base_Kits/XMUTier3Kits_Master.blend
QA renders saved to:
  02_Blender_Models/Base_Kits/previews/p1_01_all_8_kits_front.png
  02_Blender_Models/Base_Kits/previews/p1_02_all_8_kits_rear_lods.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p1_tier3_kits.py"
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "Base_Kits"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"
TRIM_BC = PROJECT_ROOT / "03_Texture_Sources" / "Base_Kits" / "XMUJiagengTrim_BaseColor.png"
TRIM_NM = PROJECT_ROOT / "03_Texture_Sources" / "Base_Kits" / "XMUJiagengTrim_Normal.png"

# Exact UV regions matching generate_p1_jiageng_trimsheet.py (safe inner padding!)
UV = {
    "GRANITE_ASHLAR":    (0.008, 0.758, 0.492, 0.992),
    "ROOF_RED_TILE":     (0.508, 0.758, 0.992, 0.992),
    "RED_BRICK_WALL":    (0.008, 0.508, 0.492, 0.742),
    "CREAM_STUCCO":      (0.508, 0.508, 0.742, 0.742),
    "ROOF_FLAT_TERRA":   (0.758, 0.508, 0.992, 0.742),
    "GRANITE_PLINTH":    (0.008, 0.258, 0.242, 0.492),
    "GRANITE_TRIM":      (0.258, 0.258, 0.492, 0.492),
    "CRIMSON_SHUTTER":   (0.508, 0.258, 0.742, 0.492),
    "BALCONY_RECESS":    (0.758, 0.258, 0.992, 0.492),
    "RIDGE_SWALLOWTAIL": (0.008, 0.008, 0.242, 0.242),
    "BALUSTRADE":        (0.258, 0.008, 0.492, 0.242),
    "GABLE_CRIMSON":     (0.508, 0.008, 0.742, 0.242),
    "DARK_METAL":        (0.758, 0.008, 0.992, 0.242),
}


def map_face_uv(face, uv_layer, key: str, flip_u: bool = False):
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    n = face.normal
    verts = [l.vert.co for l in face.loops]
    if abs(n.z) > 0.72:
        xs = [p.x for p in verts]
        ys = [p.y for p in verts]
        mnx, mxx = min(xs), max(xs)
        mny, mxy = min(ys), max(ys)
        rx, ry = max(mxx - mnx, 0.01), max(mxy - mny, 0.01)
        for l in face.loops:
            fu = (l.vert.co.x - mnx) / rx
            fv = (l.vert.co.y - mny) / ry
            if flip_u:
                fu = 1.0 - fu
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    else:
        zs = [p.z for p in verts]
        mnz, mxz = min(zs), max(zs)
        rz = max(mxz - mnz, 0.01)
        tx, ty = -n.y, n.x
        tl = math.hypot(tx, ty)
        tx, ty = (tx / tl, ty / tl) if tl > 1e-5 else (1.0, 0.0)
        hs = [p.x * tx + p.y * ty for p in verts]
        mnh, mxh = min(hs), max(hs)
        rh = max(mxh - mnh, 0.01)
        for l in face.loops:
            fu = (l.vert.co.x * tx + l.vert.co.y * ty - mnh) / rh
            fv = (l.vert.co.z - mnz) / rz
            if flip_u:
                fu = 1.0 - fu
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)


def add_quad(bm, uv_layer, p0, p1, p2, p3, key: str):
    """Add a single CCW quad (outward normal = (p1-p0)x(p2-p0))."""
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, key)
    return f


def add_tri(bm, uv_layer, p0, p1, p2, key: str):
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, key)
    return f


def add_box(bm, uv_layer, cx: float, cy: float, z0: float, z1: float, sx: float, sy: float,
            wall_key: str, top_key: str | None = None, bot_key: str | None = None,
            skip_top: bool = False, skip_bot: bool = True):
    """Axis-aligned solid box with strictly outward CCW faces."""
    if top_key is None:
        top_key = wall_key
    if bot_key is None:
        bot_key = wall_key
    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5
    b = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)), bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0))]
    t = [bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)), bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1))]
    # South (-Y), East (+X), North (+Y), West (-X) — all CCW outward
    for idx_a, idx_b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        f = bm.faces.new((b[idx_a], b[idx_b], t[idx_b], t[idx_a]))
        f.normal_update()
        map_face_uv(f, uv_layer, wall_key)
    if not skip_top:
        ft = bm.faces.new((t[0], t[1], t[2], t[3]))
        ft.normal_update()
        map_face_uv(ft, uv_layer, top_key)
    if not skip_bot:
        fb = bm.faces.new((b[3], b[2], b[1], b[0]))
        fb.normal_update()
        map_face_uv(fb, uv_layer, bot_key)


def add_jiageng_roof(bm, uv_layer, cx: float, cy: float, z_eave: float, sx: float, sy: float,
                     roof_h: float, overhang: float = 0.95, ridge_axis: str = "X",
                     hip_inset: float = 0.22, curved: bool = True, swallowtail: bool = True,
                     lod: int = 0):
    """
    Signature Xiamen University Jiageng hip-and-gable (Xieshan / 歇山顶) pitched terracotta roof:
      - Concave-curved Minnan eaves (反宇) on LOD0/LOD1
      - Crimson timber gable triangles on hip-and-gable ends
      - White stucco & warm red swallowtail ridge beam (燕尾翘脊)
      - Solid eave fascia + underside soffit (zero see-through gaps under CS2 backface culling!)
    """
    ex = sx + 2.0 * overhang
    ey = sy + 2.0 * overhang
    x0, x1 = cx - ex * 0.5, cx + ex * 0.5
    y0, y1 = cy - ey * 0.5, cy + ey * 0.5

    # Eave fascia skirt & soffit
    fascia_h = 0.26
    add_box(bm, uv_layer, cx, cy, z_eave - fascia_h, z_eave, ex, ey,
            "GABLE_CRIMSON", top_key="ROOF_RED_TILE", bot_key="GRANITE_TRIM",
            skip_top=True, skip_bot=(lod >= 2))

    # Build roof along ridge_axis ('X' means ridge runs East-West; 'Y' means ridge runs North-South)
    if ridge_axis == "Y":
        # Rotate local coordinates 90 deg around (cx, cy)
        def tr(lx, ly, lz):
            return (cx - ly, cy + lx, lz)
        L, W = ey, ex
    else:
        def tr(lx, ly, lz):
            return (cx + lx, cy + ly, lz)
        L, W = ex, ey

    hl, hw = L * 0.5, W * 0.5
    # Ridge half-length (inset slightly at both ends for authentic hip-and-gable Xieshan profile)
    r_hl = max(hl * (1.0 - hip_inset), 0.6)
    z_top = z_eave + roof_h

    # Concave curve control mid-band (on LOD0 & LOD1 for graceful Minnan 反宇 flare!)
    if curved and lod <= 1:
        mid_t = 0.52
        z_mid = z_eave + roof_h * 0.38  # Concave sag below linear 0.52!
        w_mid = hw * (1.0 - mid_t)
        l_mid = hl - (hl - r_hl) * mid_t

        # South slope (lower + upper bands)
        add_quad(bm, uv_layer, tr(-hl, -hw, z_eave), tr(hl, -hw, z_eave), tr(l_mid, -w_mid, z_mid), tr(-l_mid, -w_mid, z_mid), "ROOF_RED_TILE")
        add_quad(bm, uv_layer, tr(-l_mid, -w_mid, z_mid), tr(l_mid, -w_mid, z_mid), tr(r_hl, 0.0, z_top), tr(-r_hl, 0.0, z_top), "ROOF_RED_TILE")
        # North slope (lower + upper bands)
        add_quad(bm, uv_layer, tr(hl, hw, z_eave), tr(-hl, hw, z_eave), tr(-l_mid, w_mid, z_mid), tr(l_mid, w_mid, z_mid), "ROOF_RED_TILE")
        add_quad(bm, uv_layer, tr(l_mid, w_mid, z_mid), tr(-l_mid, w_mid, z_mid), tr(-r_hl, 0.0, z_top), tr(r_hl, 0.0, z_top), "ROOF_RED_TILE")
        # West hip + crimson gable triangle (authentic Xieshan!)
        add_quad(bm, uv_layer, tr(-hl, hw, z_eave), tr(-hl, -hw, z_eave), tr(-l_mid, -w_mid, z_mid), tr(-l_mid, w_mid, z_mid), "ROOF_RED_TILE")
        add_tri(bm, uv_layer, tr(-l_mid, w_mid, z_mid), tr(-l_mid, -w_mid, z_mid), tr(-r_hl, 0.0, z_top), "GABLE_CRIMSON")
        # East hip + crimson gable triangle
        add_quad(bm, uv_layer, tr(hl, -hw, z_eave), tr(hl, hw, z_eave), tr(l_mid, w_mid, z_mid), tr(l_mid, -w_mid, z_mid), "ROOF_RED_TILE")
        add_tri(bm, uv_layer, tr(l_mid, -w_mid, z_mid), tr(l_mid, w_mid, z_mid), tr(r_hl, 0.0, z_top), "GABLE_CRIMSON")
    else:
        # Clean crisp hipped silhouette for LOD2 (4 faces!)
        add_quad(bm, uv_layer, tr(-hl, -hw, z_eave), tr(hl, -hw, z_eave), tr(r_hl, 0.0, z_top), tr(-r_hl, 0.0, z_top), "ROOF_RED_TILE")
        add_quad(bm, uv_layer, tr(hl, hw, z_eave), tr(-hl, hw, z_eave), tr(-r_hl, 0.0, z_top), tr(r_hl, 0.0, z_top), "ROOF_RED_TILE")
        add_tri(bm, uv_layer, tr(-hl, hw, z_eave), tr(-hl, -hw, z_eave), tr(-r_hl, 0.0, z_top), "ROOF_RED_TILE")
        add_tri(bm, uv_layer, tr(hl, -hw, z_eave), tr(hl, hw, z_eave), tr(r_hl, 0.0, z_top), "ROOF_RED_TILE")

    # Main Ridge Beam + upturned Swallowtail tips (LOD0 & LOD1)
    if lod <= 1:
        rh = 0.55 if lod == 0 else 0.45
        rw = 0.42
        r_len = 2.0 * r_hl + 0.5
        if ridge_axis == "Y":
            add_box(bm, uv_layer, cx, cy, z_top - 0.1, z_top + rh, rw, r_len, "RIDGE_SWALLOWTAIL", top_key="GRANITE_TRIM")
        else:
            add_box(bm, uv_layer, cx, cy, z_top - 0.1, z_top + rh, r_len, rw, "RIDGE_SWALLOWTAIL", top_key="GRANITE_TRIM")
        if swallowtail and lod == 0:
            # Upturned swallowtail ridge horns at both ends!
            for sgn in (-1.0, 1.0):
                p_in = tr(sgn * (r_hl - 0.3), 0.0, z_top + rh * 0.5)
                p_out = tr(sgn * (r_hl + 1.15), 0.0, z_top + rh + 0.65)
                mid_x = 0.5 * (p_in[0] + p_out[0])
                mid_y = 0.5 * (p_in[1] + p_out[1])
                add_box(bm, uv_layer, mid_x, mid_y, z_top + rh * 0.35, z_top + rh + 0.55,
                        1.1 if ridge_axis == "X" else 0.32,
                        0.32 if ridge_axis == "X" else 1.1,
                        "GRANITE_TRIM", top_key="GRANITE_TRIM")


def add_win_quad(bm_win, uv_win, p0, p1, p2, p3):
    """Add an outward-facing CS2 _Win parallax window quad (strictly 0..1 UVs, NO material!)."""
    vs = [bm_win.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm_win.faces.new(vs)
    f.normal_update()
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_win].uv = uv
    return f


def add_facade_windows(bm, uv_layer, bm_win, uv_win,
                       cx: float, cy: float, sx: float, sy: float,
                       z_floors: list[float], win_h: float = 1.85, win_w: float = 1.65,
                       bay_step: float = 3.6, sides=("S", "N", "E", "W"),
                       lod: int = 0, add_shutters: bool = True):
    """Place crisp framed _Win parallax windows + optional crimson shutter side-trim & granite sills."""
    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5
    off = 0.04  # Slightly proud of wall surface -> zero Z-fighting in CS2!

    for zf in z_floors:
        zb, zt = zf + 0.85, zf + 0.85 + win_h
        if "S" in sides or "N" in sides:
            n_bays = max(1, int((sx - 2.2) // bay_step))
            span = (n_bays - 1) * bay_step
            for i in range(n_bays):
                wx = cx - span * 0.5 + i * bay_step
                hw = win_w * 0.5
                if "S" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (wx - hw, y0 - off, zb), (wx + hw, y0 - off, zb), (wx + hw, y0 - off, zt), (wx - hw, y0 - off, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, wx, y0 - 0.12, zb - 0.16, zb, win_w + 0.32, 0.24, "GRANITE_TRIM")
                        add_box(bm, uv_layer, wx, y0 - 0.10, zt, zt + 0.18, win_w + 0.28, 0.20, "GRANITE_TRIM")
                        if add_shutters:
                            add_box(bm, uv_layer, wx - hw - 0.18, y0 - 0.07, zb, zt, 0.30, 0.14, "CRIMSON_SHUTTER")
                            add_box(bm, uv_layer, wx + hw + 0.18, y0 - 0.07, zb, zt, 0.30, 0.14, "CRIMSON_SHUTTER")
                if "N" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (wx + hw, y1 + off, zb), (wx - hw, y1 + off, zb), (wx - hw, y1 + off, zt), (wx + hw, y1 + off, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, wx, y1 + 0.10, zb - 0.14, zb, win_w + 0.26, 0.20, "GRANITE_TRIM")
        if "E" in sides or "W" in sides:
            n_bays = max(1, int((sy - 2.2) // bay_step))
            span = (n_bays - 1) * bay_step
            for i in range(n_bays):
                wy = cy - span * 0.5 + i * bay_step
                hw = win_w * 0.5
                if "E" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (x1 + off, wy - hw, zb), (x1 + off, wy + hw, zb), (x1 + off, wy + hw, zt), (x1 + off, wy - hw, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, x1 + 0.10, wy, zb - 0.14, zb, 0.20, win_w + 0.26, "GRANITE_TRIM")
                if "W" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (x0 - off, wy + hw, zb), (x0 - off, wy - hw, zb), (x0 - off, wy - hw, zt), (x0 - off, wy + hw, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, x0 - 0.10, wy, zb - 0.14, zb, 0.20, win_w + 0.26, "GRANITE_TRIM")


def add_veranda_balconies(bm, uv_layer, cx: float, y_front: float, width_x: float, depth_y: float,
                          z_floors: list[float], floor_h: float, bay_step: float = 4.2, lod: int = 0):
    """Add authentic XMU south dorm recessed balcony slabs + granite balustrades + divider piers + glowing recess."""
    n_piers = max(2, int(round(width_x / bay_step)) + 1)
    dx = width_x / (n_piers - 1)
    x_start = cx - width_x * 0.5

    for zf in z_floors:
        # Floor slab projecting south
        add_box(bm, uv_layer, cx, y_front - depth_y * 0.5, zf - 0.22, zf + 0.08, width_x + 0.2, depth_y, "GRANITE_TRIM")
        # Glowing shaded veranda backing band
        if lod <= 1:
            add_box(bm, uv_layer, cx, y_front - 0.10, zf + 0.08, zf + floor_h - 0.24, width_x - 0.4, 0.18, "BALCONY_RECESS")
        # Per-bay granite balustrade panels (prevents horizontal UV stretching on 42m-64m dorm bars!)
        if lod == 0:
            for i in range(n_piers - 1):
                bx = x_start + (i + 0.5) * dx
                add_box(bm, uv_layer, bx, y_front - depth_y + 0.14, zf + 0.08, zf + 1.15, dx - 0.36, 0.24, "BALUSTRADE", top_key="GRANITE_TRIM")
            for i in range(n_piers):
                px = x_start + i * dx
                add_box(bm, uv_layer, px, y_front - depth_y * 0.5, zf + 0.08, zf + floor_h - 0.22, 0.44, depth_y, "GRANITE_TRIM")
        else:
            add_box(bm, uv_layer, cx, y_front - depth_y + 0.14, zf + 0.08, zf + 1.15, width_x, 0.26, "BALUSTRADE", top_key="GRANITE_TRIM")


def add_entrance_portico(bm, uv_layer, cx: float, y_front: float, width: float, depth: float, height: float, lod: int = 0):
    """Grand granite Jiageng entrance portico with columns, steps & crimson double doors."""
    # Granite steps
    add_box(bm, uv_layer, cx, y_front - depth * 0.5, 0.0, 0.55, width + 0.8, depth + 0.6, "GRANITE_PLINTH", top_key="GRANITE_TRIM")
    # Overhead canopy & small pitched entry roof
    add_box(bm, uv_layer, cx, y_front - depth * 0.5, height - 0.45, height, width + 0.6, depth + 0.4, "GRANITE_TRIM")
    if lod <= 1:
        add_jiageng_roof(bm, uv_layer, cx, y_front - depth * 0.5, height, width + 0.2, depth, 1.8, overhang=0.45, swallowtail=False, lod=lod)
    # 4 Classical square granite columns
    n_col = 4 if width >= 7.0 else 2
    for i in range(n_col):
        px = cx - width * 0.42 + i * (width * 0.84 / max(n_col - 1, 1))
        add_box(bm, uv_layer, px, y_front - depth + 0.35, 0.55, height - 0.45, 0.55, 0.55, "GRANITE_TRIM")
    # Crimson double entrance door
    add_box(bm, uv_layer, cx, y_front - 0.08, 0.55, min(height - 0.7, 3.4), min(width * 0.45, 3.6), 0.18, "CRIMSON_SHUTTER")


# ==============================================================================
# 8 DISTINCT XMU TIER 3 MODULAR BUILDING KIT BUILDERS
# ==============================================================================

def build_kit_academic_complex_l(bm, uv, bm_win, uv_win, lod: int):
    """1. XMUKitAcademicComplexL (56m x 30m x 21.5m, 5F U-court Jiageng Academic Complex)."""
    fh = 3.5
    # Main North Spine (56m x 14m, y in +2..+16)
    add_box(bm, uv, 0, 9.0, 0.0, 1.0, 56.4, 14.4, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 9.0, 1.0, 7.6, 56.0, 14.0, "GRANITE_ASHLAR")
    add_box(bm, uv, 0, 9.0, 7.6, 17.5, 56.0, 14.0, "CREAM_STUCCO")
    add_box(bm, uv, 0, 9.0, 7.4, 7.9, 56.6, 14.6, "GRANITE_TRIM")
    add_jiageng_roof(bm, uv, 0, 9.0, 17.5, 56.0, 14.0, 4.4, overhang=1.0, ridge_axis="X", lod=lod)

    # Twin South Projecting Wings (West & East: 14m x 16m, y in -14..+2)
    for sx_pos in (-21.0, 21.0):
        add_box(bm, uv, sx_pos, -6.0, 0.0, 1.0, 14.4, 16.4, "GRANITE_PLINTH")
        add_box(bm, uv, sx_pos, -6.0, 1.0, 7.6, 14.0, 16.0, "GRANITE_ASHLAR")
        add_box(bm, uv, sx_pos, -6.0, 7.6, 16.2, 14.0, 16.0, "CREAM_STUCCO")
        add_box(bm, uv, sx_pos, -6.0, 7.4, 7.9, 14.5, 16.5, "GRANITE_TRIM")
        add_jiageng_roof(bm, uv, sx_pos, -6.0, 16.2, 14.0, 16.0, 3.8, overhang=0.9, ridge_axis="Y", lod=lod)
        add_facade_windows(bm, uv, bm_win, uv_win, sx_pos, -6.0, 14.0, 16.0, [1.2, 4.5, 8.0, 11.4], bay_step=3.8, sides=("S", "E", "W"), lod=lod)

    # Central Grand Portico & Courtyard Terrace
    if lod <= 1:
        add_entrance_portico(bm, uv, 0, 2.0, 11.0, 3.2, 4.6, lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 9.0, 56.0, 14.0, [1.2, 4.5, 8.0, 11.4, 14.4], bay_step=4.0, sides=("N", "E", "W"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 9.0, 26.0, 14.0, [4.5, 8.0, 11.4, 14.4], bay_step=4.0, sides=("S",), lod=lod)


def build_kit_academic_hall_m(bm, uv, bm_win, uv_win, lod: int):
    """2. XMUKitAcademicHallM (44m x 26m x 18.5m, 4F Jiageng Teaching Hall with raised central pavilion)."""
    # Main 4F hall (44m x 22m)
    add_box(bm, uv, 0, 0.0, 0.0, 1.0, 44.5, 22.5, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.0, 1.0, 14.2, 44.0, 22.0, "GRANITE_ASHLAR")
    add_box(bm, uv, 0, 0.0, 4.6, 5.0, 44.6, 22.6, "GRANITE_TRIM")
    add_jiageng_roof(bm, uv, 0, 0.0, 14.2, 44.0, 22.0, 4.2, overhang=1.0, ridge_axis="X", lod=lod)

    # Raised Central Cross-Pavilion (16m x 26m, projects 2m front & back)
    add_box(bm, uv, 0, 0.0, 1.0, 15.8, 16.0, 26.0, "GRANITE_ASHLAR")
    add_jiageng_roof(bm, uv, 0, 0.0, 15.8, 16.0, 26.0, 3.8, overhang=1.0, ridge_axis="Y", lod=lod)

    if lod <= 1:
        add_entrance_portico(bm, uv, 0, -13.0, 9.2, 2.8, 4.6, lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.0, 44.0, 22.0, [1.2, 4.8, 8.2, 11.2], bay_step=4.0, sides=("E", "W"), lod=lod)
    for sx_wing in (-15.0, 15.0):
        add_facade_windows(bm, uv, bm_win, uv_win, sx_wing, 0.0, 12.0, 22.0, [1.2, 4.8, 8.2, 11.2], bay_step=3.8, sides=("S", "N"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.0, 14.0, 26.0, [4.8, 8.2, 11.4], bay_step=3.8, sides=("S", "N"), lod=lod)


def build_kit_campus_block_m(bm, uv, bm_win, uv_win, lod: int):
    """3. XMUKitCampusBlockM (30m x 18m x 16.5m, 4F Mixed Granite & Cream Stucco Academic Block)."""
    add_box(bm, uv, 0, 0.0, 0.0, 0.9, 30.4, 18.4, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.0, 0.9, 4.4, 30.0, 18.0, "GRANITE_ASHLAR")
    add_box(bm, uv, 0, 0.0, 4.4, 13.4, 30.0, 18.0, "CREAM_STUCCO")
    add_box(bm, uv, 0, 0.0, 4.2, 4.6, 30.5, 18.5, "GRANITE_TRIM")
    add_jiageng_roof(bm, uv, 0, 0.0, 13.4, 30.0, 18.0, 3.6, overhang=0.95, ridge_axis="X", lod=lod)

    # Vertical granite pilasters on LOD0
    if lod == 0:
        for px in (-14.8, -7.4, 0.0, 7.4, 14.8):
            add_box(bm, uv, px, -9.05, 0.9, 13.4, 0.55, 0.25, "GRANITE_TRIM")
            add_box(bm, uv, px,  9.05, 0.9, 13.4, 0.55, 0.25, "GRANITE_TRIM")
    if lod <= 1:
        add_entrance_portico(bm, uv, 0, -9.0, 7.0, 2.2, 4.2, lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.0, 30.0, 18.0, [1.0, 4.6, 7.8, 10.6], bay_step=3.7, sides=("S", "N", "E", "W"), lod=lod)


def build_kit_dorm_bar_l(bm, uv, bm_win, uv_win, lod: int):
    """4. XMUKitDormBarL (64m x 12m x 20.5m, 6F Iconic XMU Long Jiageng Dormitory Bar)."""
    # Main 6F slab (64m x 10.4m, plus 1.6m south balcony gallery = 12.0m total depth)
    add_box(bm, uv, 0, 0.8, 0.0, 0.9, 64.4, 10.8, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.8, 0.9, 3.8, 64.0, 10.4, "GRANITE_ASHLAR")
    add_box(bm, uv, 0, 0.8, 3.8, 17.6, 64.0, 10.4, "CREAM_STUCCO")
    add_box(bm, uv, 0, 0.8, 3.6, 4.0, 64.5, 10.9, "GRANITE_TRIM")

    # Continuous sunny south dorm balconies (floors 2-6)
    floors_balc = [3.8, 6.6, 9.4, 12.2, 15.0]
    add_veranda_balconies(bm, uv, 0, -4.4, 62.0, 1.65, floors_balc, 2.8, bay_step=4.4, lod=lod)

    # Twin stairwell vertical accent towers on North facade
    if lod <= 1:
        for sx_st in (-18.0, 18.0):
            add_box(bm, uv, sx_st, 6.3, 0.0, 18.0, 5.2, 1.2, "GRANITE_ASHLAR")

    add_jiageng_roof(bm, uv, 0, 0.0, 17.6, 64.0, 12.2, 3.5, overhang=0.95, ridge_axis="X", hip_inset=0.12, lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.8, 64.0, 10.4, [1.0, 4.0, 6.8, 9.6, 12.4, 15.1], win_h=1.6, win_w=1.5, bay_step=3.8, sides=("N", "E", "W"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.8, 60.0, 10.4, [1.0, 4.0, 6.8, 9.6, 12.4, 15.1], win_h=1.65, win_w=1.6, bay_step=4.4, sides=("S",), lod=lod, add_shutters=False)


def build_kit_dorm_bar_m(bm, uv, bm_win, uv_win, lod: int):
    """5. XMUKitDormBarM (42m x 12m x 18.0m, 5F Classic Furong/Nanguang Red-Brick & Granite Dorm)."""
    add_box(bm, uv, 0, 0.8, 0.0, 0.9, 42.4, 10.8, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.8, 0.9, 3.8, 42.0, 10.4, "GRANITE_ASHLAR")
    # Historic XMU Minnan Red-Brick middle stories!
    add_box(bm, uv, 0, 0.8, 3.8, 14.8, 42.0, 10.4, "RED_BRICK_WALL")
    add_box(bm, uv, 0, 0.8, 3.6, 4.0, 42.5, 10.9, "GRANITE_TRIM")
    add_box(bm, uv, 0, 0.8, 14.4, 14.8, 42.5, 10.9, "GRANITE_TRIM")

    floors_balc = [3.8, 6.6, 9.4, 12.2]
    add_veranda_balconies(bm, uv, 0, -4.4, 40.0, 1.6, floors_balc, 2.8, bay_step=4.0, lod=lod)
    add_jiageng_roof(bm, uv, 0, 0.0, 14.8, 42.0, 12.0, 3.4, overhang=0.95, ridge_axis="X", hip_inset=0.16, lod=lod)

    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.8, 42.0, 10.4, [1.0, 4.0, 6.8, 9.6, 12.3], win_h=1.6, win_w=1.5, bay_step=3.8, sides=("N", "E", "W"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.8, 38.0, 10.4, [1.0, 4.0, 6.8, 9.6, 12.3], win_h=1.65, win_w=1.55, bay_step=4.0, sides=("S",), lod=lod, add_shutters=False)


def build_kit_dorm_bar_s(bm, uv, bm_win, uv_win, lod: int):
    """6. XMUKitDormBarS (26m x 10m x 15.0m, 4F Compact Qinye/Shijing Hillside Dorm)."""
    add_box(bm, uv, 0, 0.7, 0.0, 0.85, 26.4, 9.0, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.7, 0.85, 3.6, 26.0, 8.6, "GRANITE_ASHLAR")
    add_box(bm, uv, 0, 0.7, 3.6, 12.0, 26.0, 8.6, "CREAM_STUCCO")
    add_box(bm, uv, 0, 0.7, 3.45, 3.8, 26.5, 9.1, "GRANITE_TRIM")

    add_veranda_balconies(bm, uv, 0, -3.6, 24.4, 1.4, [3.6, 6.4, 9.2], 2.8, bay_step=4.0, lod=lod)
    add_jiageng_roof(bm, uv, 0, 0.0, 12.0, 26.0, 10.2, 3.1, overhang=0.9, ridge_axis="X", hip_inset=0.20, lod=lod)

    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.7, 26.0, 8.6, [0.9, 3.8, 6.6, 9.3], win_h=1.55, win_w=1.45, bay_step=3.6, sides=("N", "E", "W"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.7, 23.0, 8.6, [0.9, 3.8, 6.6, 9.3], win_h=1.55, win_w=1.45, bay_step=4.0, sides=("S",), lod=lod, add_shutters=False)


def build_kit_pavilion_s(bm, uv, bm_win, uv_win, lod: int):
    """7. XMUKitPavilionS (18m x 11m x 12.5m, 3F Historic Red-Brick & White Granite Faculty Hall)."""
    add_box(bm, uv, 0, 0.0, 0.0, 0.85, 18.4, 11.4, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.0, 0.85, 9.6, 18.0, 11.0, "RED_BRICK_WALL")
    # Crisp white granite corner quoins & horizontal belt course
    add_box(bm, uv, 0, 0.0, 3.7, 4.0, 18.5, 11.5, "GRANITE_TRIM")
    if lod == 0:
        for qx in (-9.0, 9.0):
            for qy in (-5.5, 5.5):
                add_box(bm, uv, qx, qy, 0.85, 9.6, 0.65, 0.65, "GRANITE_TRIM")
    if lod <= 1:
        add_entrance_portico(bm, uv, 0, -5.5, 5.6, 1.9, 3.9, lod=lod)
    add_jiageng_roof(bm, uv, 0, 0.0, 9.6, 18.0, 11.0, 3.1, overhang=0.95, ridge_axis="X", hip_inset=0.24, lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.0, 18.0, 11.0, [1.0, 4.1, 6.9], win_h=1.6, win_w=1.45, bay_step=3.6, sides=("S", "N", "E", "W"), lod=lod)


def build_kit_villa_xs(bm, uv, bm_win, uv_win, lod: int):
    """8. XMUKitVillaXS (13m x 8m x 10.0m, 2F Lingfeng/Shijing Minnan Faculty Villa/Cottage)."""
    add_box(bm, uv, 0, 0.4, 0.0, 0.75, 13.4, 8.0, "GRANITE_PLINTH")
    add_box(bm, uv, 0, 0.4, 0.75, 6.8, 13.0, 7.6, "RED_BRICK_WALL")
    add_box(bm, uv, 0, 0.4, 3.65, 3.9, 13.4, 8.0, "GRANITE_TRIM")

    # Charming front colonnaded veranda porch
    if lod <= 1:
        add_entrance_portico(bm, uv, 0, -3.4, 6.2, 1.8, 3.7, lod=lod)
    add_jiageng_roof(bm, uv, 0, 0.2, 6.8, 13.0, 8.2, 3.0, overhang=0.9, ridge_axis="X", hip_inset=0.22, lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0, 0.4, 13.0, 7.6, [0.95, 4.0], win_h=1.55, win_w=1.35, bay_step=3.4, sides=("S", "N", "E", "W"), lod=lod)


KITS = [
    ("XMUKitAcademicComplexL", build_kit_academic_complex_l, 56.0, 30.0),
    ("XMUKitAcademicHallM",    build_kit_academic_hall_m,    44.0, 26.0),
    ("XMUKitCampusBlockM",     build_kit_campus_block_m,     30.0, 18.0),
    ("XMUKitDormBarL",         build_kit_dorm_bar_l,         64.0, 12.0),
    ("XMUKitDormBarM",         build_kit_dorm_bar_m,         42.0, 12.0),
    ("XMUKitDormBarS",         build_kit_dorm_bar_s,         26.0, 10.0),
    ("XMUKitPavilionS",        build_kit_pavilion_s,         18.0, 11.0),
    ("XMUKitVillaXS",          build_kit_villa_xs,           13.0,  8.0),
]


def make_material(name: str, bc_path: Path, nm_path: Path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if bc_path.is_file():
        tbc = nt.nodes.new("ShaderNodeTexImage")
        tbc.image = bpy.data.images.load(str(bc_path), check_existing=True)
        tbc.location = (-500, 220)
        nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])
    if nm_path.is_file():
        tnm = nt.nodes.new("ShaderNodeTexImage")
        tnm.image = bpy.data.images.load(str(nm_path), check_existing=True)
        tnm.image.colorspace_settings.name = "Non-Color"
        tnm.location = (-500, -120)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.75
        nmap.location = (-220, -120)
        nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.68
    return mat


def export_cs2_fbx(obj, filepath: Path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',  # Verified CS2 1:1 scale rule!
        axis_forward='-Z',
        axis_up='Y',
        bake_space_transform=True,
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        use_tspace=True,
        add_leaf_bones=False,
        bake_anim=False,
        path_mode='AUTO',
    )


def render_qa_showcase(lod0_objs, win_objs, lod1_objs, lod2_objs, mats):
    """Render 2 Cycles Backface-Culled QA showcase sheets lining up all 8 kits cleanly."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # Wire Backfacing -> Transparent on all kit materials so any inverted face immediately shows as a hole!
    for mat in mats:
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        out = nt.nodes["Material Output"]
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Temporary dark reflective glass preview material for _Win ONLY during QA render (already exported with 0 materials!)
    win_qa_mat = bpy.data.materials.new("QA_Win_Preview")
    win_qa_mat.use_nodes = True
    wbsdf = win_qa_mat.node_tree.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.08, 0.14, 0.22, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.12
    wbsdf.inputs["Metallic"].default_value = 0.25
    for w in win_objs:
        w.data.materials.append(win_qa_mat)

    # Arrange all 8 kits in a neat 2-row exhibition gallery (Row 1 front Y=-22: 4 Dorms/Villas; Row 2 back Y=+22: 4 Academic/Blocks)
    slots = [
        (-54.0,  22.0),  # 0: AcademicComplexL (56m)
        (  6.0,  22.0),  # 1: AcademicHallM (44m)
        ( 54.0,  22.0),  # 2: CampusBlockM (30m)
        (-48.0, -22.0),  # 3: DormBarL (64m)
        ( 14.0, -22.0),  # 4: DormBarM (42m)
        ( 56.0, -22.0),  # 5: DormBarS (26m)
        ( 86.0, -22.0),  # 6: PavilionS (18m)
        ( 86.0,  22.0),  # 7: VillaXS (13m)
    ]
    for obj, wobj, l1, l2, (sx, sy) in zip(lod0_objs, win_objs, lod1_objs, lod2_objs, slots):
        obj.location = (sx, sy, 0.0)
        wobj.location = (sx, sy, 0.0)
        l1.hide_render = True
        l2.hide_render = True

    # Ground + Sun + World
    bpy.ops.mesh.primitive_plane_add(size=500, location=(15, 0, -0.02))
    g = bpy.context.active_object
    gmat = bpy.data.materials.new("QA_Floor")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.44, 0.46, 0.42, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    g.data.materials.append(gmat)

    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_d.energy = 4.0
    sun_d.angle = math.radians(1.0)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(46), math.radians(10), math.radians(-38))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.64, 0.79, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.9

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = 'PNG'

    def aim(loc, tgt, lens=35.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_end = 2000.0

    # View 1: Front South-West daylight hero view fitting ALL 8 LOD0 kits cleanly inside frame
    aim((-12, -172, 74), (10, 0, 8), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "p1_01_all_8_kits_front.png")
    bpy.ops.render.render(write_still=True)

    # View 2: Rear North-East view showing LOD0 back facades + LOD1 & LOD2 of flagship DormBarM & AcademicComplexL!
    # Un-hide LOD1 & LOD2 of kit 0 and kit 4 shifted behind the gallery for direct LOD visual comparison
    lod1_objs[0].hide_render = False
    lod1_objs[0].location = (-54.0, 68.0, 0.0)
    lod2_objs[0].hide_render = False
    lod2_objs[0].location = (6.0, 68.0, 0.0)
    lod1_objs[4].hide_render = False
    lod1_objs[4].location = (58.0, 68.0, 0.0)
    lod2_objs[4].hide_render = False
    lod2_objs[4].location = (106.0, 68.0, 0.0)

    aim((75, 165, 72), (14, 15, 8), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "p1_02_all_8_kits_rear_lods.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered 2 backface-culled kit showcase sheets to {PREVIEW_DIR}")


def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    lod0_objs, win_objs, lod1_objs, lod2_objs, mats = [], [], [], [], []
    summary = []

    for kit_name, builder_fn, lw, ld in KITS:
        kdir = PROJ_ROOT / kit_name
        kdir.mkdir(parents=True, exist_ok=True)

        mat = make_material(kit_name, kdir / f"{kit_name}_BaseColor.png", kdir / f"{kit_name}_Normal.png")
        mats.append(mat)

        # Build LOD0 + _Win
        bm0 = bmesh.new()
        uv0 = bm0.loops.layers.uv.new("UVMap")
        bmw = bmesh.new()
        uvw = bmw.loops.layers.uv.new("UVMap")
        builder_fn(bm0, uv0, bmw, uvw, lod=0)
        bm0.normal_update()
        bmw.normal_update()

        assert len(bm0.verts) < 60000, f"{kit_name} exceeds CS2 vertex cap!"
        m0 = bpy.data.meshes.new(kit_name + "_Mesh")
        bm0.to_mesh(m0)
        bm0.free()
        o0 = bpy.data.objects.new(kit_name, m0)
        o0.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o0)

        mw = bpy.data.meshes.new(f"{kit_name}_Win_Mesh")
        bmw.to_mesh(mw)
        bmw.free()
        ow = bpy.data.objects.new(f"{kit_name}_Win", mw)
        # STRICT CS2 RULE: _Win submesh MUST have ZERO materials!
        assert len(ow.data.materials) == 0
        bpy.context.scene.collection.objects.link(ow)

        # Build LOD1
        bm1 = bmesh.new()
        uv1 = bm1.loops.layers.uv.new("UVMap")
        builder_fn(bm1, uv1, None, None, lod=1)
        bm1.normal_update()
        m1 = bpy.data.meshes.new(f"{kit_name}_LOD1_Mesh")
        bm1.to_mesh(m1)
        bm1.free()
        o1 = bpy.data.objects.new(f"{kit_name}_LOD1", m1)
        o1.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o1)

        # Build LOD2
        bm2 = bmesh.new()
        uv2 = bm2.loops.layers.uv.new("UVMap")
        builder_fn(bm2, uv2, None, None, lod=2)
        bm2.normal_update()
        m2 = bpy.data.meshes.new(f"{kit_name}_LOD2_Mesh")
        bm2.to_mesh(m2)
        bm2.free()
        o2 = bpy.data.objects.new(f"{kit_name}_LOD2", m2)
        o2.data.materials.append(mat)
        bpy.context.scene.collection.objects.link(o2)

        # Export all 4 FBX files at world origin (0, 0, 0) BEFORE moving for QA gallery!
        export_cs2_fbx(o0, kdir / f"{kit_name}.fbx")
        export_cs2_fbx(ow, kdir / f"{kit_name}_Win.fbx")
        export_cs2_fbx(o1, kdir / f"{kit_name}_LOD1.fbx")
        export_cs2_fbx(o2, kdir / f"{kit_name}_LOD2.fbx")

        # Write official settings.json for LOD1 & LOD2 sharedAssets
        settings = {
            "sharedAssets": {
                f"{kit_name}_LOD1_{s}.png": f"{kit_name}_{s}.png"
                for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
            } | {
                f"{kit_name}_LOD2_{s}.png": f"{kit_name}_{s}.png"
                for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
            }
        }
        (kdir / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf8")

        f0, f1, f2, fw = len(m0.polygons), len(m1.polygons), len(m2.polygons), len(mw.polygons)
        ratio = f1 / max(f0, 1) * 100.0
        print(f"[KIT] {kit_name:24s} ({lw:4.0f}x{ld:2.0f}m) | LOD0={f0:4d}f ({len(m0.vertices):4d}v) | _Win={fw:3d}q | LOD1={f1:3d}f ({ratio:4.1f}%) | LOD2={f2:3d}f")
        summary.append((kit_name, lw, ld, f0, fw, f1, f2))

        lod0_objs.append(o0)
        win_objs.append(ow)
        lod1_objs.append(o1)
        lod2_objs.append(o2)

    # Save clean origin-centered .blend first (with LOD1/2 hidden)
    for o1, o2 in zip(lod1_objs, lod2_objs):
        o1.hide_viewport = True
        o1.hide_render = True
        o2.hide_viewport = True
        o2.hide_render = True
    blend_out = BLEND_DIR / "XMUTier3Kits_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[SAVED] {blend_out}")

    # Render Cycles backface-culled showcase views (gallery layout is strictly for QA renders!)
    render_qa_showcase(lod0_objs, win_objs, lod1_objs, lod2_objs, mats)


if __name__ == "__main__":
    main()
