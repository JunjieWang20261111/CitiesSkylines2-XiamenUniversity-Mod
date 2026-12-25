"""
Xiamen University (CS2) — Phase 3 Tier 2 Canteens & Furong 3 Cluster
====================================================================
Builds XMUTier2CanteensFurong — a single campus-origin-centered ((0,0,0), Z_min=0.00m)
Cities: Skylines II (v1.7.0f1) Static Object cluster recreating all 5 iconic
Campus Canteens & Furong 3 Heritage Building from CS2_Campus_Blueprint_v4.json:

  1. b-156166982   — 芙蓉三 (芙蓉第三楼)   101.3x14.2m  (+153.5, -131.7)
  2. sketch-qinye  — 勤业餐厅              55.2x36.9m  (+192.1, -176.3)
  3. b-560033614   — 芙蓉餐厅              65.9x41.2m  (+310.8,  +39.0)
  4. b-154987224   — 南光餐厅              75.4x17.8m  (+175.7, +140.0)
  5. b-560033615   — 东苑餐厅              36.0x15.7m  (+295.5,   -0.6)

Deliverables in 04_ProjectFiles/XMUTier2CanteensFurong/:
  - XMUTier2CanteensFurong.fbx          (LOD0 single mesh, <45k verts, 1 mat)
  - XMUTier2CanteensFurong_Win.fbx      (ZERO materials, native CS2 parallax windows)
  - XMUTier2CanteensFurong_LOD1.fbx     (<45% LOD0 faces, 1 mat)
  - XMUTier2CanteensFurong_LOD2.fbx     (<1,400 faces, 1 mat)
  - XMUTier2CanteensFurong_{BaseColor,Normal,MaskMap,ControlMask,Emissive}.png (2K, Emissive==0)
  - settings.json                       (10 sharedAssets entries for LOD1/LOD2)

Master .blend & Cycles Single-Sided Backface-Culled QA Previews:
  02_Blender_Models/P3_Tier2_CanteensFurong/XMUTier2CanteensFurong_Master.blend
  02_Blender_Models/P3_Tier2_CanteensFurong/previews/p3t2c_01_cluster_aerial.png
  02_Blender_Models/P3_Tier2_CanteensFurong/previews/p3t2c_02_qinye_furong3_hero.png
  02_Blender_Models/P3_Tier2_CanteensFurong/previews/p3t2c_03_furong_nanguang_dongyuan_hero.png
  02_Blender_Models/P3_Tier2_CanteensFurong/previews/p3t2c_04_lods_comparison.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p3_t2_canteens.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry

ASSET_NAME = "XMUTier2CanteensFurong"
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
OUT_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P3_Tier2_CanteensFurong"
PREVIEW_DIR = BLEND_DIR / "previews"

LOT_HALF_W = 416.0
LOT_HALF_D = 368.0
TARGET_IDS = ("b-156166982", "sketch-qinye", "b-560033614", "b-154987224", "b-560033615")

# Exact padded UV regions matching generate_p3_t2_canteens_textures.py (ZERO border bleed!)
UV = {
    "ROOF_EMERALD_TILE":      (0.005, 0.755, 0.495, 0.995),  # Includes ochre drip border at bottom v
    "ROOF_EMERALD_PURE":      (0.005, 0.785, 0.495, 0.995),  # Pure emerald barrel tiles (upper slope)
    "ROOF_ORANGE_TILE":       (0.505, 0.755, 0.995, 0.995),
    "RED_BRICK_MINNAN":       (0.005, 0.505, 0.245, 0.745),
    "GRANITE_WHITE":          (0.255, 0.505, 0.495, 0.745),
    "CONCRETE_PALE":          (0.505, 0.505, 0.745, 0.745),
    "CREAM_CERAMIC_TILE":     (0.755, 0.505, 0.995, 0.745),
    "ROOF_CONCRETE_DECK":     (0.005, 0.255, 0.245, 0.495),
    "ROOF_DONGYUAN_WARM":     (0.255, 0.255, 0.495, 0.495),
    "TERRACOTTA_BAND":        (0.505, 0.380, 0.620, 0.495),
    "DARK_STEEL_SOFFIT":      (0.505, 0.255, 0.558, 0.370),
    "PLANTER_FOLIAGE":        (0.567, 0.255, 0.620, 0.370),
    "RIDGE_BLUE_WHITE":       (0.630, 0.380, 0.745, 0.495),
    "GABLE_CRIMSON":          (0.630, 0.255, 0.745, 0.370),
    "DARK_GLASS_FRAME":       (0.755, 0.380, 0.995, 0.495),
    "DARK_LOUVER_BALUSTRADE": (0.755, 0.255, 0.995, 0.370),
    "SIGN_FURONG":            (0.006, 0.131, 0.494, 0.244),
    "SIGN_QINYE":             (0.506, 0.131, 0.994, 0.244),
    "SIGN_NANGUANG":          (0.006, 0.006, 0.494, 0.119),
    "SIGN_DONGYUAN":          (0.506, 0.006, 0.994, 0.119),
}

QUAD_UV = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


# ==============================================================================
# 2D BLUEPRINT MATH & COLLISION AUDIT HELPERS
# ==============================================================================

def to_blender_poly(poly_cs2: list[list[float]]) -> list[tuple[float, float]]:
    return [(float(p[0]), -float(p[1])) for p in poly_cs2]


def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        a += pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
    return 0.5 * a


def ensure_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return list(pts) if signed_area_2d(pts) >= 0.0 else list(reversed(pts))


def compute_obb_longest_edge(pts: list[tuple[float, float]]) -> tuple[float, float, float, float, float]:
    best_len = -1.0
    ang = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        el = math.hypot(x2 - x1, y2 - y1)
        if el > best_len:
            best_len = el
            ang = math.atan2(y2 - y1, x2 - x1)
    ca, sa = math.cos(-ang), math.sin(-ang)
    us = [x * ca - y * sa for x, y in pts]
    vs = [x * sa + y * ca for x, y in pts]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    L, W = u1 - u0, v1 - v0
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    c2, s2 = math.cos(ang), math.sin(ang)
    cx = uc * c2 - vc * s2
    cy = uc * s2 + vc * c2
    if W > L:
        L, W = W, L
        ang += math.pi * 0.5
    while ang <= -math.pi * 0.5:
        ang += math.pi
    while ang > math.pi * 0.5:
        ang -= math.pi
    return cx, cy, L, W, ang


def seg_intersect(a, b, c, d) -> bool:
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) - (p2[1] - p1[1]) * (p3[0] - p1[0])
    d1, d2 = ccw(a, b, c), ccw(a, b, d)
    d3, d4 = ccw(c, d, a), ccw(c, d, b)
    return ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))


def pt_in_poly(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def poly_intersect(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> bool:
    if max(p[0] for p in p1) < min(p[0] for p in p2) or max(p[0] for p in p2) < min(p[0] for p in p1):
        return False
    if max(p[1] for p in p1) < min(p[1] for p in p2) or max(p[1] for p in p2) < min(p[1] for p in p1):
        return False
    for p in p1:
        if pt_in_poly(p, p2):
            return True
    for p in p2:
        if pt_in_poly(p, p1):
            return True
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        for j in range(n2):
            if seg_intersect(p1[i], p1[(i + 1) % n1], p2[j], p2[(j + 1) % n2]):
                return True
    return False


def poly_dist(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    if poly_intersect(p1, p2):
        return -1.0
    def pt_seg(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
    md = 1e9
    for q in p1:
        for j in range(len(p2)):
            md = min(md, pt_seg(q, p2[j], p2[(j + 1) % len(p2)]))
    for q in p2:
        for i in range(len(p1)):
            md = min(md, pt_seg(q, p1[i], p1[(i + 1) % len(p1)]))
    return md


def convex_hull_2d(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    pts_u = sorted(set((round(x, 3), round(y, 3)) for x, y in pts))
    if len(pts_u) <= 2:
        return pts_u
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts_u:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts_u):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


# ==============================================================================
# ANALYTIC OUTWARD-CCW BMESH PRIMITIVES (ZERO INVERTED FACES, ZERO N-GONS)
# ==============================================================================

def _make_uvs(key: str, uvs_01):
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    return [(u0 + fu * du, v0 + fv * dv) for fu, fv in uvs_01]


def add_quad_uv(bm, uv_layer, p0, p1, p2, p3, key: str, uvs_01=QUAD_UV,
                expected_n: Vector | None = None):
    """Add outward CCW quad; if expected_n is provided, analytically guarantees outward normal."""
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        n = (v2 - v0).cross(v3 - v0)
    if n.length < 1e-8:
        return None
    pts = [p0, p1, p2, p3]
    uvs = list(uvs_01)
    if expected_n is not None and n.dot(expected_n) < 0.0:
        pts = [p0, p3, p2, p1]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    mapped = _make_uvs(key, uvs)
    for l, uv in zip(f.loops, mapped):
        l[uv_layer].uv = uv
    return f


def add_tri_uv(bm, uv_layer, p0, p1, p2, key: str, uvs_01=((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)),
               expected_n: Vector | None = None):
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        return None
    pts = [p0, p1, p2]
    uvs = list(uvs_01)
    if expected_n is not None and n.dot(expected_n) < 0.0:
        pts = [p0, p2, p1]
        uvs = [uvs[0], uvs[2], uvs[1]]
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    mapped = _make_uvs(key, uvs)
    for l, uv in zip(f.loops, mapped):
        l[uv_layer].uv = uv
    return f


def add_win_quad(bmw, uvw, p0, p1, p2, p3, expected_n: Vector | None = None):
    """Add outward-facing CS2 native _Win parallax window quad (0 materials, 0..1 UV)."""
    if bmw is None or uvw is None:
        return None
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        return None
    pts = [p0, p1, p2, p3]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if expected_n is not None and n.dot(expected_n) < 0.0:
        pts = [p0, p3, p2, p1]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    vs = [bmw.verts.new(p) for p in pts]
    f = bmw.faces.new(vs)
    f.normal_update()
    for l, uv in zip(f.loops, uvs):
        l[uvw].uv = uv
    return f


def add_win_tri(bmw, uvw, p0, p1, p2, expected_n: Vector | None = None,
                uvs=((0.0, 0.0), (1.0, 0.0), (0.5, 1.0))):
    if bmw is None or uvw is None:
        return None
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        return None
    pts = [p0, p1, p2]
    uvs_l = list(uvs)
    if expected_n is not None and n.dot(expected_n) < 0.0:
        pts = [p0, p2, p1]
        uvs_l = [uvs_l[0], uvs_l[2], uvs_l[1]]
    vs = [bmw.verts.new(p) for p in pts]
    f = bmw.faces.new(vs)
    f.normal_update()
    for l, uv in zip(f.loops, uvs_l):
        l[uvw].uv = uv
    return f


def add_box_uv(bm, uv_layer, u0: float, u1: float, v0: float, v1: float, z0: float, z1: float,
               wall_key: str, top_key: str | None = None, bot_key: str | None = None,
               skip_top: bool = False, skip_bot: bool = True, skip_sides: set[str] | None = None,
               seg_max: float = 0.0, seg_z: float = 0.0):
    """Axis-aligned box [u0..u1] x [v0..v1] x [z0..z1] with analytic outward CCW faces & optional tiling splits."""
    if u1 <= u0 + 1e-4 or v1 <= v0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    if top_key is None:
        top_key = wall_key
    if bot_key is None:
        bot_key = wall_key
    sk = skip_sides or set()
    lu, lv, lz = u1 - u0, v1 - v0, z1 - z0
    nu = max(1, int(math.ceil(lu / seg_max))) if seg_max > 0 else 1
    nv = max(1, int(math.ceil(lv / seg_max))) if seg_max > 0 else 1
    nz = max(1, int(math.ceil(lz / seg_z))) if seg_z > 0 else 1
    us = [u0 + lu * i / nu for i in range(nu + 1)]
    vs = [v0 + lv * j / nv for j in range(nv + 1)]
    zs = [z0 + lz * k / nz for k in range(nz + 1)]

    # S (-v facing, normal (0,-1,0))
    if "S" not in sk:
        for i in range(nu):
            for k in range(nz):
                add_quad_uv(bm, uv_layer, (us[i], v0, zs[k]), (us[i + 1], v0, zs[k]),
                            (us[i + 1], v0, zs[k + 1]), (us[i], v0, zs[k + 1]), wall_key)
    # N (+v facing, normal (0,+1,0))
    if "N" not in sk:
        for i in range(nu):
            for k in range(nz):
                add_quad_uv(bm, uv_layer, (us[i + 1], v1, zs[k]), (us[i], v1, zs[k]),
                            (us[i], v1, zs[k + 1]), (us[i + 1], v1, zs[k + 1]), wall_key)
    # E (+u facing, normal (+1,0,0))
    if "E" not in sk:
        for j in range(nv):
            for k in range(nz):
                add_quad_uv(bm, uv_layer, (u1, vs[j], zs[k]), (u1, vs[j + 1], zs[k]),
                            (u1, vs[j + 1], zs[k + 1]), (u1, vs[j], zs[k + 1]), wall_key)
    # W (-u facing, normal (-1,0,0))
    if "W" not in sk:
        for j in range(nv):
            for k in range(nz):
                add_quad_uv(bm, uv_layer, (u0, vs[j + 1], zs[k]), (u0, vs[j], zs[k]),
                            (u0, vs[j], zs[k + 1]), (u0, vs[j + 1], zs[k + 1]), wall_key)
    # Top (+z)
    if not skip_top:
        tnu = max(1, int(math.ceil(lu / max(seg_max, 14.0)))) if seg_max > 0 else 1
        tnv = max(1, int(math.ceil(lv / max(seg_max, 14.0)))) if seg_max > 0 else 1
        tus = [u0 + lu * i / tnu for i in range(tnu + 1)]
        tvs = [v0 + lv * j / tnv for j in range(tnv + 1)]
        for i in range(tnu):
            for j in range(tnv):
                add_quad_uv(bm, uv_layer, (tus[i], tvs[j], z1), (tus[i + 1], tvs[j], z1),
                            (tus[i + 1], tvs[j + 1], z1), (tus[i], tvs[j + 1], z1), top_key)
    # Bottom (-z)
    if not skip_bot:
        add_quad_uv(bm, uv_layer, (u0, v1, z0), (u1, v1, z0), (u1, v0, z0), (u0, v0, z0), bot_key)


def add_cylinder_uv(bm, uv_layer, cu: float, cv: float, r: float, z0: float, z1: float,
                    segs: int, wall_key: str, cap_top: bool = False, cap_bot: bool = False,
                    r_top: float | None = None):
    if r_top is None:
        r_top = r
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p0 = (cu + r * c0, cv + r * s0, z0)
        p1 = (cu + r * c1, cv + r * s1, z0)
        p2 = (cu + r_top * c1, cv + r_top * s1, z1)
        p3 = (cu + r_top * c0, cv + r_top * s0, z1)
        am = 0.5 * (a0 + a1)
        add_quad_uv(bm, uv_layer, p0, p1, p2, p3, wall_key, expected_n=Vector((math.cos(am), math.sin(am), 0.0)))
        if cap_top:
            add_tri_uv(bm, uv_layer, (cu, cv, z1), p3, p2, wall_key, expected_n=Vector((0, 0, 1)))
        if cap_bot:
            add_tri_uv(bm, uv_layer, (cu, cv, z0), p1, p0, wall_key, expected_n=Vector((0, 0, -1)))


def add_prism_poly_uv(bm, uv_layer, poly_pts: list[tuple[float, float]], z0: float, z1: float,
                      wall_key: str, top_key: str, bot_key: str | None = None,
                      cap_top: bool = True, cap_bot: bool = False, seg_max: float = 12.0):
    """Extrude ANY (convex or concave) 2D polygon cleanly using tessellate_polygon for caps."""
    pts = ensure_ccw(poly_pts)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        el = math.hypot(x1 - x0, y1 - y0)
        if el < 1e-4:
            continue
        # Outward normal for CCW edge (x0,y0)->(x1,y1) is (dy, -dx, 0)
        en = Vector((y1 - y0, -(x1 - x0), 0.0)).normalized()
        ns = max(1, int(math.ceil(el / seg_max))) if seg_max > 0 else 1
        for k in range(ns):
            t0, t1 = k / ns, (k + 1) / ns
            ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
            bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
            add_quad_uv(bm, uv_layer, (ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1),
                        wall_key, expected_n=en)

    if cap_top or cap_bot:
        loop_3d = [Vector((x, y, 0.0)) for x, y in pts]
        tris = geometry.tessellate_polygon([loop_3d])
        mnx = min(p[0] for p in pts); mxx = max(p[0] for p in pts)
        mny = min(p[1] for p in pts); mxy = max(p[1] for p in pts)
        rx = max(mxx - mnx, 0.01); ry = max(mxy - mny, 0.01)
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            uvs = tuple(((q[0] - mnx) / rx, (q[1] - mny) / ry) for q in (p0, p1, p2))
            if cap_top:
                add_tri_uv(bm, uv_layer, (p0[0], p0[1], z1), (p1[0], p1[1], z1), (p2[0], p2[1], z1),
                           top_key, uvs_01=uvs, expected_n=Vector((0, 0, 1)))
            if cap_bot:
                bk = bot_key or wall_key
                add_tri_uv(bm, uv_layer, (p0[0], p0[1], z0), (p2[0], p2[1], z0), (p1[0], p1[1], z0),
                           bk, uvs_01=(uvs[0], uvs[2], uvs[1]), expected_n=Vector((0, 0, -1)))


def add_sign_board(bm, uv_layer, face_dir: str, u_c: float, v_c: float, z0: float, z1: float,
                   width: float, depth: float, sign_key: str, frame_key: str = "CONCRETE_PALE"):
    """
    Create a crisp thin 3D signboard with GUARANTEED upright left-to-right text & outward normal!
    face_dir in {'S' (-v), 'N' (+v), 'E' (+u), 'W' (-u)}.
    """
    hw = width * 0.5
    if face_dir == "S":
        # Box from v_c - depth to v_c, front sign on v_c - depth facing -v
        add_box_uv(bm, uv_layer, u_c - hw, u_c + hw, v_c - depth, v_c, z0, z1,
                   frame_key, skip_bot=False, skip_sides={"S"})
        add_quad_uv(bm, uv_layer, (u_c - hw, v_c - depth, z0), (u_c + hw, v_c - depth, z0),
                    (u_c + hw, v_c - depth, z1), (u_c - hw, v_c - depth, z1),
                    sign_key, QUAD_UV, expected_n=Vector((0, -1, 0)))
    elif face_dir == "N":
        add_box_uv(bm, uv_layer, u_c - hw, u_c + hw, v_c, v_c + depth, z0, z1,
                   frame_key, skip_bot=False, skip_sides={"N"})
        add_quad_uv(bm, uv_layer, (u_c + hw, v_c + depth, z0), (u_c - hw, v_c + depth, z0),
                    (u_c - hw, v_c + depth, z1), (u_c + hw, v_c + depth, z1),
                    sign_key, QUAD_UV, expected_n=Vector((0, 1, 0)))
    elif face_dir == "E":
        add_box_uv(bm, uv_layer, u_c, u_c + depth, v_c - hw, v_c + hw, z0, z1,
                   frame_key, skip_bot=False, skip_sides={"E"})
        add_quad_uv(bm, uv_layer, (u_c + depth, v_c - hw, z0), (u_c + depth, v_c + hw, z0),
                    (u_c + depth, v_c + hw, z1), (u_c + depth, v_c - hw, z1),
                    sign_key, QUAD_UV, expected_n=Vector((1, 0, 0)))
    elif face_dir == "W":
        add_box_uv(bm, uv_layer, u_c - depth, u_c, v_c - hw, v_c + hw, z0, z1,
                   frame_key, skip_bot=False, skip_sides={"W"})
        add_quad_uv(bm, uv_layer, (u_c - depth, v_c + hw, z0), (u_c - depth, v_c - hw, z0),
                    (u_c - depth, v_c - hw, z1), (u_c - depth, v_c + hw, z1),
                    sign_key, QUAD_UV, expected_n=Vector((-1, 0, 0)))


def add_emerald_xieshan_roof(bm, uv_layer, cu: float, cv: float, z_eave: float,
                             sx: float, sy: float, roof_h: float, overhang: float = 0.55,
                             hip_inset: float = 0.22, swallowtail: bool = True,
                             ridge_key: str = "RIDGE_BLUE_WHITE",
                             tile_key: str = "ROOF_EMERALD_TILE",
                             tile_upper_key: str = "ROOF_EMERALD_PURE",
                             lod: int = 0):
    """
    Signature Minnan / Jiageng Emerald-Green Glazed Sanchuan Swallowtail Xieshan Roof:
      - Solid eave fascia + underside soffit (zero backface gaps!)
      - Concave-curved eave slopes with barrel tiles running ridge->eave
      - Crimson gable triangles with blue-white pendant ornament
      - Prominent blue-white ceramic main ridge with upturned swallowtail horns (燕尾脊)
    """
    ex = sx + 2.0 * overhang
    ey = sy + 2.0 * overhang
    hl, hw = ex * 0.5, ey * 0.5
    r_hl = max(hl * (1.0 - hip_inset), 0.55)
    z_top = z_eave + roof_h

    # Solid eave soffit & fascia skirt
    fascia_h = 0.22
    add_box_uv(bm, uv_layer, cu - hl, cu + hl, cv - hw, cv + hw, z_eave - fascia_h, z_eave,
               "DARK_STEEL_SOFFIT", top_key=tile_key, bot_key="GRANITE_WHITE",
               skip_top=True, skip_bot=(lod >= 2), seg_max=14.0 if lod == 0 else 0.0)

    n_seg = max(1, int(math.ceil(ex / 12.0))) if (lod == 0 and ex > 15.0) else 1

    if lod <= 1:
        # 2-tier concave-curved Xieshan slope (steep upper + flaring eave lower!)
        mt = 0.54
        my = hw * mt
        mx_r = r_hl + (hl - r_hl) * (1.0 - mt)
        mz = z_eave + roof_h * 0.34
        # South (-v) & North (+v) slopes
        for side in (-1.0, 1.0):
            # Lower flaring eave slope (mapped to ROOF_EMERALD_TILE so golden ochre drip border sits along eave!)
            for i in range(n_seg):
                f0, f1 = i / n_seg, (i + 1) / n_seg
                bx0 = cu - hl + ex * f0
                bx1 = cu - hl + ex * f1
                tx0 = cu - mx_r + 2.0 * mx_r * f0
                tx1 = cu - mx_r + 2.0 * mx_r * f1
                p0 = (bx0, cv + side * hw, z_eave)
                p1 = (bx1, cv + side * hw, z_eave)
                p2 = (tx1, cv + side * my, mz)
                p3 = (tx0, cv + side * my, mz)
                if side < 0:
                    add_quad_uv(bm, uv_layer, p0, p1, p2, p3, tile_key, QUAD_UV,
                                expected_n=Vector((0, -1, 0.8)))
                else:
                    add_quad_uv(bm, uv_layer, p1, p0, p3, p2, tile_key, QUAD_UV,
                                expected_n=Vector((0, 1, 0.8)))
            # Upper steep slope (pure emerald tiles)
            for i in range(n_seg):
                f0, f1 = i / n_seg, (i + 1) / n_seg
                bx0 = cu - mx_r + 2.0 * mx_r * f0
                bx1 = cu - mx_r + 2.0 * mx_r * f1
                rx0 = cu - r_hl + 2.0 * r_hl * f0
                rx1 = cu - r_hl + 2.0 * r_hl * f1
                p0 = (bx0, cv + side * my, mz)
                p1 = (bx1, cv + side * my, mz)
                p2 = (rx1, cv, z_top)
                p3 = (rx0, cv, z_top)
                if side < 0:
                    add_quad_uv(bm, uv_layer, p0, p1, p2, p3, tile_upper_key, QUAD_UV,
                                expected_n=Vector((0, -1, 0.7)))
                else:
                    add_quad_uv(bm, uv_layer, p1, p0, p3, p2, tile_upper_key, QUAD_UV,
                                expected_n=Vector((0, 1, 0.7)))

        # East (+u) & West (-u) hipped lower skirts + crimson gable triangles above
        for es in (-1.0, 1.0):
            # Lower hip skirt trapezoid
            p_b0 = (cu + es * hl, cv - hw, z_eave)
            p_b1 = (cu + es * hl, cv + hw, z_eave)
            p_m1 = (cu + es * mx_r, cv + my, mz)
            p_m0 = (cu + es * mx_r, cv - my, mz)
            if es > 0:
                add_quad_uv(bm, uv_layer, p_b0, p_b1, p_m1, p_m0, tile_key, QUAD_UV,
                            expected_n=Vector((1, 0, 0.8)))
            else:
                add_quad_uv(bm, uv_layer, p_b1, p_b0, p_m0, p_m1, tile_key, QUAD_UV,
                            expected_n=Vector((-1, 0, 0.8)))
            # Crimson gable triangle (山花)
            p_peak = (cu + es * r_hl, cv, z_top)
            if es > 0:
                add_tri_uv(bm, uv_layer, p_m0, p_m1, p_peak, "GABLE_CRIMSON",
                           ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)), expected_n=Vector((1, 0, 0.2)))
            else:
                add_tri_uv(bm, uv_layer, p_m1, p_m0, p_peak, "GABLE_CRIMSON",
                           ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)), expected_n=Vector((-1, 0, 0.2)))
            # Gable bargeboard coping
            if lod == 0:
                for side in (-1.0, 1.0):
                    p_g0 = (cu + es * mx_r, cv + side * my, mz)
                    p_g1 = (cu + es * r_hl, cv, z_top)
                    for dz in (0.18,):
                        add_quad_uv(
                            bm, uv_layer,
                            (p_g0[0], p_g0[1], p_g0[2]),
                            (p_g1[0], p_g1[1], p_g1[2]),
                            (p_g1[0], p_g1[1], p_g1[2] + dz),
                            (p_g0[0], p_g0[1], p_g0[2] + dz),
                            ridge_key, QUAD_UV, expected_n=Vector((es, 0, 0.2)),
                        )
    else:
        # LOD2 crisp single-tier Xieshan roof
        add_quad_uv(bm, uv_layer, (cu - hl, cv - hw, z_eave), (cu + hl, cv - hw, z_eave),
                    (cu + r_hl, cv, z_top), (cu - r_hl, cv, z_top), tile_key, QUAD_UV,
                    expected_n=Vector((0, -1, 0.8)))
        add_quad_uv(bm, uv_layer, (cu + hl, cv + hw, z_eave), (cu - hl, cv + hw, z_eave),
                    (cu - r_hl, cv, z_top), (cu + r_hl, cv, z_top), tile_key, QUAD_UV,
                    expected_n=Vector((0, 1, 0.8)))
        add_tri_uv(bm, uv_layer, (cu + hl, cv - hw, z_eave), (cu + hl, cv + hw, z_eave),
                   (cu + r_hl, cv, z_top), tile_key, ((0, 0), (1, 0), (0.5, 1)), expected_n=Vector((1, 0, 0.5)))
        add_tri_uv(bm, uv_layer, (cu - hl, cv + hw, z_eave), (cu - hl, cv - hw, z_eave),
                   (cu - r_hl, cv, z_top), tile_key, ((0, 0), (1, 0), (0.5, 1)), expected_n=Vector((-1, 0, 0.5)))

    # Prominent blue-white ceramic ridge beam + dramatic upturned swallowtail horns (燕尾脊)
    rw = 0.24 if lod <= 1 else 0.28
    rh = 0.42 if lod <= 1 else 0.36
    add_box_uv(bm, uv_layer, cu - r_hl, cu + r_hl, cv - rw, cv + rw, z_top - 0.08, z_top + rh,
               ridge_key, top_key="CONCRETE_PALE", skip_bot=True, seg_max=10.0 if lod == 0 else 0.0)

    if swallowtail and lod <= 1:
        # Curved upturned swallowtail horns at both ends of ridge (kept strictly inside hl!)
        horn_ext = min(0.95, max(0.35, hl - r_hl - 0.15))
        horn_rise = 0.62 if lod == 0 else 0.48
        for es in (-1.0, 1.0):
            u_a = cu + es * r_hl
            u_b = cu + es * (r_hl + horn_ext)
            hw_t = 0.12
            # Two flared vertical-curved swallowtail blades (solid wedge!)
            z_b0, z_b1 = z_top - 0.04, z_top + rh
            z_e0, z_e1 = z_top + horn_rise * 0.65, z_top + rh + horn_rise
            # South & North faces of horn
            add_quad_uv(bm, uv_layer, (u_a, cv - rw, z_b0), (u_b, cv - hw_t, z_e0),
                        (u_b, cv - hw_t, z_e1), (u_a, cv - rw, z_b1), ridge_key,
                        expected_n=Vector((0, -1, 0)))
            add_quad_uv(bm, uv_layer, (u_b, cv + hw_t, z_e0), (u_a, cv + rw, z_b0),
                        (u_a, cv + rw, z_b1), (u_b, cv + hw_t, z_e1), ridge_key,
                        expected_n=Vector((0, 1, 0)))
            # Top crest & underside & end tip
            add_quad_uv(bm, uv_layer, (u_a, cv - rw, z_b1), (u_b, cv - hw_t, z_e1),
                        (u_b, cv + hw_t, z_e1), (u_a, cv + rw, z_b1), "CONCRETE_PALE",
                        expected_n=Vector((-es * 0.3, 0, 1)))
            add_quad_uv(bm, uv_layer, (u_a, cv + rw, z_b0), (u_b, cv + hw_t, z_e0),
                        (u_b, cv - hw_t, z_e0), (u_a, cv - rw, z_b0), ridge_key,
                        expected_n=Vector((es * 0.3, 0, -1)))
            add_quad_uv(bm, uv_layer, (u_b, cv - hw_t, z_e0), (u_b, cv + hw_t, z_e0),
                        (u_b, cv + hw_t, z_e1), (u_b, cv - hw_t, z_e1), "CONCRETE_PALE",
                        expected_n=Vector((es, 0, 0)))


# ==============================================================================
# BUILDING 1: b-156166982 — 芙蓉三（芙蓉第三楼）
# 101.3x14.2m 3F Minnan red-brick & white-granite arched veranda dorm +
# 5-section linked emerald-green glazed Sanchuan swallowtail Xieshan roof!
# ==============================================================================

def build_furong3(bm, uv_layer, bmw, uvw, lod: int = 0):
    # Safe footprint strictly inside poly_cs2 (101.36 x 14.28m):
    # Walls within u=[-49.4, +49.4], v=[-6.05, +6.05]; eaves within u=[-50.2, +50.2], v=[-6.90, +6.90]
    z_plinth = 0.85
    z_f1, z_f2, z_f3 = 4.15, 7.45, 10.75
    fl_zs = (z_plinth, z_f1, z_f2, z_f3)

    # 5 symmetric architectural sections along u
    # (u0, u1, half_w, eave_z, roof_h, is_pavilion)
    sections = [
        (-49.4, -36.6, 6.20, 11.05, 3.65, True),   # 1. West end pavilion
        (-36.6, -10.2, 5.75, 10.75, 3.00, False),  # 2. West arched veranda wing
        (-10.2, +10.2, 6.35, 11.30, 3.70, True),   # 3. Central grand pavilion
        (+10.2, +36.6, 5.75, 10.75, 3.00, False),  # 4. East arched veranda wing
        (+36.6, +49.4, 6.20, 11.05, 3.65, True),   # 5. East end pavilion
    ]

    if lod == 2:
        # Crisp 5-section red-brick + granite-plinth + emerald 5-pavilion roof silhouette
        for u0, u1, hw, ez, rh, is_pav in sections:
            add_box_uv(bm, uv_layer, u0, u1, -hw, hw, 0.0, z_plinth, "GRANITE_WHITE")
            add_box_uv(bm, uv_layer, u0, u1, -hw, hw, z_plinth, ez, "RED_BRICK_MINNAN")
            add_emerald_xieshan_roof(bm, uv_layer, 0.5 * (u0 + u1), 0.0, ez,
                                     (u1 - u0) - 0.1, hw * 2.0, rh, overhang=0.52,
                                     hip_inset=0.28 if is_pav else 0.14, swallowtail=False, lod=2)
        return

    for idx, (u0, u1, hw, ez, rh, is_pav) in enumerate(sections):
        cu = 0.5 * (u0 + u1)
        sec_len = u1 - u0

        # Dressed Fujian white-granite base plinth
        add_box_uv(bm, uv_layer, u0, u1, -hw - 0.12, hw + 0.12, 0.0, z_plinth,
                   "GRANITE_WHITE", seg_max=10.0 if lod == 0 else 18.0)

        if not is_pav:
            # Linking Wings: deep 3-story recessed arched veranda on South (-v, facing Furong Lake!)
            veranda_d = 1.45
            # Inner solid red-brick core wall (recessed on -v for deep shadowed veranda)
            add_box_uv(bm, uv_layer, u0, u1, -hw + veranda_d, hw, z_plinth, ez,
                       "RED_BRICK_MINNAN", seg_max=9.0 if lod == 0 else 16.0)
            # Horizontal white granite floor slabs & veranda deck ceilings
            for zf in (z_f1, z_f2, ez - 0.25):
                add_box_uv(bm, uv_layer, u0, u1, -hw - 0.08, hw + 0.08, zf - 0.22, zf + 0.10,
                           "GRANITE_WHITE", skip_bot=False, seg_max=12.0 if lod == 0 else 20.0)

            n_bays = 8 if lod == 0 else 5
            bay_w = sec_len / n_bays
            for b in range(n_bays + 1):
                pu = u0 + b * bay_w
                pw = 0.34 if (0 < b < n_bays) else 0.42
                # Front veranda red-brick piers spanning all 3 floors
                add_box_uv(bm, uv_layer, max(u0, pu - pw), min(u1, pu + pw), -hw, -hw + 0.55,
                           z_plinth, ez - 0.25, "RED_BRICK_MINNAN")

            for b in range(n_bays):
                bu0 = u0 + b * bay_w + 0.34
                bu1 = u0 + (b + 1) * bay_w - 0.34
                if bu1 <= bu0 + 0.3:
                    continue
                bcu = 0.5 * (bu0 + bu1)
                for fi in range(3):
                    zb = fl_zs[fi]
                    zt = fl_zs[fi + 1] - 0.22
                    # Veranda arched lintel spandrel & low railing on South (-v)
                    if lod == 0:
                        # Arched granite/brick spandrel haunches at bay top
                        add_box_uv(bm, uv_layer, bu0, bu1, -hw, -hw + 0.45, zt - 0.45, zt,
                                   "RED_BRICK_MINNAN", skip_bot=False)
                        add_box_uv(bm, uv_layer, bu0, bu0 + 0.35, -hw, -hw + 0.42, zt - 0.78, zt - 0.45,
                                   "GRANITE_WHITE", skip_bot=False)
                        add_box_uv(bm, uv_layer, bu1 - 0.35, bu1, -hw, -hw + 0.42, zt - 0.78, zt - 0.45,
                                   "GRANITE_WHITE", skip_bot=False)
                        # Veranda balustrade on 2F & 3F
                        if fi >= 1:
                            add_box_uv(bm, uv_layer, bu0, bu1, -hw + 0.08, -hw + 0.26, zb + 0.10, zb + 0.98,
                                       "DARK_LOUVER_BALUSTRADE", top_key="GRANITE_WHITE")
                        # Recessed veranda windows (_Win) + dark backing on inner wall
                        wz0, wz1 = zb + 0.85, zt - 0.45
                        add_quad_uv(bm, uv_layer, (bu0 + 0.22, -hw + veranda_d - 0.02, wz0),
                                    (bu1 - 0.22, -hw + veranda_d - 0.02, wz0),
                                    (bu1 - 0.22, -hw + veranda_d - 0.02, wz1),
                                    (bu0 + 0.22, -hw + veranda_d - 0.02, wz1),
                                    "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
                        add_win_quad(bmw, uvw, (bu0 + 0.26, -hw + veranda_d - 0.05, wz0 + 0.04),
                                     (bu1 - 0.26, -hw + veranda_d - 0.05, wz0 + 0.04),
                                     (bu1 - 0.26, -hw + veranda_d - 0.05, wz1 - 0.04),
                                     (bu0 + 0.26, -hw + veranda_d - 0.05, wz1 - 0.04),
                                     expected_n=Vector((0, -1, 0)))
                        # North (+v) street-side rhythmic granite-framed dorm windows
                        add_box_uv(bm, uv_layer, bcu - 0.85, bcu + 0.85, hw, hw + 0.14, wz0 - 0.12, wz0,
                                   "GRANITE_WHITE", skip_bot=False)
                        add_box_uv(bm, uv_layer, bcu - 0.85, bcu + 0.85, hw, hw + 0.14, wz1, wz1 + 0.14,
                                   "GRANITE_WHITE", skip_bot=False)
                        add_quad_uv(bm, uv_layer, (bcu + 0.72, hw + 0.02, wz0), (bcu - 0.72, hw + 0.02, wz0),
                                    (bcu - 0.72, hw + 0.02, wz1), (bcu + 0.72, hw + 0.02, wz1),
                                    "DARK_GLASS_FRAME", expected_n=Vector((0, 1, 0)))
                        add_win_quad(bmw, uvw, (bcu + 0.68, hw + 0.05, wz0 + 0.04), (bcu - 0.68, hw + 0.05, wz0 + 0.04),
                                     (bcu - 0.68, hw + 0.05, wz1 - 0.04), (bcu + 0.68, hw + 0.05, wz1 - 0.04),
                                     expected_n=Vector((0, 1, 0)))
        else:
            # End & Central Grand Pavilions (proud +/-0.35..0.50m, granite quoins, grand arch portal!)
            add_box_uv(bm, uv_layer, u0, u1, -hw, hw, z_plinth, ez,
                       "RED_BRICK_MINNAN", seg_max=9.0 if lod == 0 else 16.0)
            # Horizontal dressed Fujian granite stringcourses & cornice
            for zf in (z_f1, z_f2, ez - 0.26):
                add_box_uv(bm, uv_layer, u0 - 0.08, u1 + 0.08, -hw - 0.10, hw + 0.10, zf - 0.22, zf + 0.12,
                           "GRANITE_WHITE", skip_bot=False)
            # Corner granite pilasters (Minnan heritage articulation)
            if lod == 0:
                for cu_c in (u0 + 0.45, u1 - 0.45):
                    for cv_c in (-hw, hw):
                        add_box_uv(bm, uv_layer, cu_c - 0.48, cu_c + 0.48, cv_c - 0.16, cv_c + 0.16,
                                   z_plinth, ez - 0.26, "GRANITE_WHITE")

            # Pavilion windows & central arched red-brick/granite entrance portals
            n_pb = 5 if idx == 2 else 3
            pw_step = (sec_len - 2.2) / n_pb
            for b in range(n_pb):
                bcu = (u0 + 1.1) + (b + 0.5) * pw_step
                for fi in range(3):
                    zb, zt = fl_zs[fi], fl_zs[fi + 1] - 0.22
                    wz0, wz1 = zb + 0.85, zt - 0.45
                    is_center_portal = (idx == 2 and b == 2 and fi == 0)
                    for side in (-1.0, 1.0):
                        yf = side * hw
                        en = Vector((0, side, 0))
                        if is_center_portal:
                            # Iconic arched granite & red-brick entrance portal (photo 05_芙蓉三_03!)
                            add_box_uv(bm, uv_layer, bcu - 1.9, bcu + 1.9,
                                       yf - 0.25 if side < 0 else yf, yf if side < 0 else yf + 0.25,
                                       0.0, z_f1 - 0.2, "GRANITE_WHITE")
                            # Stepped arched surround
                            add_box_uv(bm, uv_layer, bcu - 1.55, bcu + 1.55,
                                       yf - 0.34 if side < 0 else yf, yf if side < 0 else yf + 0.34,
                                       0.0, z_f1 - 0.55, "RED_BRICK_MINNAN")
                            y_gl = yf - 0.36 if side < 0 else yf + 0.36
                            if side < 0:
                                add_quad_uv(bm, uv_layer, (bcu - 1.25, y_gl, 0.2), (bcu + 1.25, y_gl, 0.2),
                                            (bcu + 1.25, y_gl, z_f1 - 0.85), (bcu - 1.25, y_gl, z_f1 - 0.85),
                                            "DARK_STEEL_SOFFIT", expected_n=en)
                                add_win_quad(bmw, uvw, (bcu - 1.15, y_gl - 0.03, 0.3), (bcu + 1.15, y_gl - 0.03, 0.3),
                                             (bcu + 1.15, y_gl - 0.03, z_f1 - 0.92), (bcu - 1.15, y_gl - 0.03, z_f1 - 0.92),
                                             expected_n=en)
                            else:
                                add_quad_uv(bm, uv_layer, (bcu + 1.25, y_gl, 0.2), (bcu - 1.25, y_gl, 0.2),
                                            (bcu - 1.25, y_gl, z_f1 - 0.85), (bcu + 1.25, y_gl, z_f1 - 0.85),
                                            "DARK_STEEL_SOFFIT", expected_n=en)
                                add_win_quad(bmw, uvw, (bcu + 1.15, y_gl + 0.03, 0.3), (bcu - 1.15, y_gl + 0.03, 0.3),
                                             (bcu - 1.15, y_gl + 0.03, z_f1 - 0.92), (bcu + 1.15, y_gl + 0.03, z_f1 - 0.92),
                                             expected_n=en)
                        elif lod == 0:
                            # Granite window sill + lintel + dark glazing + _Win
                            y_tr0, y_tr1 = (yf - 0.14, yf) if side < 0 else (yf, yf + 0.14)
                            add_box_uv(bm, uv_layer, bcu - 0.92, bcu + 0.92, y_tr0, y_tr1, wz0 - 0.12, wz0,
                                       "GRANITE_WHITE", skip_bot=False)
                            add_box_uv(bm, uv_layer, bcu - 0.92, bcu + 0.92, y_tr0, y_tr1, wz1, wz1 + 0.14,
                                       "GRANITE_WHITE", skip_bot=False)
                            yg = yf - 0.02 if side < 0 else yf + 0.02
                            yw = yf - 0.05 if side < 0 else yf + 0.05
                            if side < 0:
                                add_quad_uv(bm, uv_layer, (bcu - 0.78, yg, wz0), (bcu + 0.78, yg, wz0),
                                            (bcu + 0.78, yg, wz1), (bcu - 0.78, yg, wz1),
                                            "DARK_GLASS_FRAME", expected_n=en)
                                add_win_quad(bmw, uvw, (bcu - 0.72, yw, wz0 + 0.04), (bcu + 0.72, yw, wz0 + 0.04),
                                             (bcu + 0.72, yw, wz1 - 0.04), (bcu - 0.72, yw, wz1 - 0.04), expected_n=en)
                            else:
                                add_quad_uv(bm, uv_layer, (bcu + 0.78, yg, wz0), (bcu - 0.78, yg, wz0),
                                            (bcu - 0.78, yg, wz1), (bcu + 0.78, yg, wz1),
                                            "DARK_GLASS_FRAME", expected_n=en)
                                add_win_quad(bmw, uvw, (bcu + 0.72, yw, wz0 + 0.04), (bcu - 0.72, yw, wz0 + 0.04),
                                             (bcu - 0.72, yw, wz1 - 0.04), (bcu + 0.72, yw, wz1 - 0.04), expected_n=en)

        # 5-Section Linked Emerald-Green Glazed Sanchuan Swallowtail Xieshan Roof!
        ov = 0.55 if is_pav else 0.48
        add_emerald_xieshan_roof(
            bm, uv_layer, cu, 0.0, ez,
            sec_len - (0.05 if is_pav else 0.0), hw * 2.0, rh,
            overhang=ov, hip_inset=0.28 if is_pav else 0.10,
            swallowtail=True, lod=lod,
        )


# ==============================================================================
# BUILDING 2: sketch-qinye — 勤业餐厅
# Iconic oval 3-story red-brick pier & white cylindrical column ring dining hall,
# sweeping curved white fascia/balustrade, curved steps, terracotta-red 勤业餐厅
# board, curved emerald-green roof ring & recessed ribbed oval glass skylight!
# ==============================================================================

def build_qinye_canteen(bm, uv_layer, bmw, uvw, lod: int = 0):
    # Inscribed strictly inside 8-pt sketch-qinye poly_cs2 with >=0.35m margin:
    # Center offset (-0.50, -0.50), outer roof eaves rx=25.8m, ry=17.2m!
    cu, cv = -0.50, -0.50
    rx_eave, ry_eave = 25.80, 17.20
    rx_fasc, ry_fasc = 25.20, 16.60
    rx_pier, ry_pier = 23.40, 14.80
    rx_col,  ry_col  = 22.10, 13.50
    rx_core, ry_core = 20.40, 11.80
    rx_in,   ry_in   = 18.20, 10.00  # Inner ridge of emerald roof ring & skylight rim

    segs = 40 if lod == 0 else (24 if lod == 1 else 16)

    def ept(rx, ry, ang):
        return (cu + rx * math.cos(ang), cv + ry * math.sin(ang))

    def add_ellipse_ring(rx0, ry0, rx1, ry1, z0, z1, key_top, key_out, key_in,
                         cap_top=True, cap_bot=False, bot_key="DARK_STEEL_SOFFIT",
                         tile_u_scale=1.0):
        """Solid elliptical annulus ring [rx1..rx0] x [z0..z1] with analytic outward normals."""
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            am = 0.5 * (a0 + a1)
            out_n = Vector((math.cos(am) / max(rx0, 1.0), math.sin(am) / max(ry0, 1.0), 0.0)).normalized()
            ox0, oy0 = ept(rx0, ry0, a0); ox1, oy1 = ept(rx0, ry0, a1)
            ix0, iy0 = ept(rx1, ry1, a0); ix1, iy1 = ept(rx1, ry1, a1)
            # Outer wall
            if key_out is not None and z1 > z0 + 1e-4:
                add_quad_uv(bm, uv_layer, (ox0, oy0, z0), (ox1, oy1, z0), (ox1, oy1, z1), (ox0, oy0, z1),
                            key_out, QUAD_UV, expected_n=out_n)
            # Inner wall
            if key_in is not None and z1 > z0 + 1e-4:
                add_quad_uv(bm, uv_layer, (ix1, iy1, z0), (ix0, iy0, z0), (ix0, iy0, z1), (ix1, iy1, z1),
                            key_in, QUAD_UV, expected_n=-out_n)
            # Top ring surface (radially UV mapped: v=0 outer -> v=1 inner!)
            if cap_top:
                add_quad_uv(bm, uv_layer, (ox0, oy0, z1), (ox1, oy1, z1), (ix1, iy1, z1), (ix0, iy0, z1),
                            key_top, QUAD_UV, expected_n=Vector((0, 0, 1)))
            # Bottom soffit (prevents any backface hole looking up!)
            if cap_bot:
                add_quad_uv(bm, uv_layer, (ix0, iy0, z0), (ix1, iy1, z0), (ox1, oy1, z0), (ox0, oy0, z0),
                            bot_key, QUAD_UV, expected_n=Vector((0, 0, -1)))

    # 1. Elliptical granite plinth base (z=0.0..0.90m)
    add_ellipse_ring(24.5, 15.9, 17.0, 9.0, 0.0, 0.90, "GRANITE_WHITE", "GRANITE_WHITE", None,
                     cap_top=True, cap_bot=False)

    # 2. Inner oval dining core wall (z=0.90..11.8m)
    if lod <= 1:
        # 1F & 2F red-brick core + glazed dining arcades + 3F shadowed dark-glass colonnade
        add_ellipse_ring(rx_core, ry_core, rx_core - 0.5, ry_core - 0.5, 0.90, 4.30,
                         "RED_BRICK_MINNAN", "RED_BRICK_MINNAN", None, cap_top=False)
        add_ellipse_ring(rx_core, ry_core, rx_core - 0.5, ry_core - 0.5, 4.30, 7.60,
                         "RED_BRICK_MINNAN", "RED_BRICK_MINNAN", None, cap_top=False)
        add_ellipse_ring(rx_core + 1.0, ry_core + 1.0, rx_core + 0.5, ry_core + 0.5, 9.10, 11.65,
                         "DARK_GLASS_FRAME", "DARK_GLASS_FRAME", None, cap_top=False)
    else:
        add_ellipse_ring(rx_pier, ry_pier, rx_in, ry_in, 0.90, 7.60,
                         "RED_BRICK_MINNAN", "RED_BRICK_MINNAN", None, cap_top=False)
        add_ellipse_ring(rx_core + 1.2, ry_core + 1.2, rx_in, ry_in, 9.00, 11.50,
                         "DARK_GLASS_FRAME", "DARK_GLASS_FRAME", None, cap_top=False)

    # 3. Sweeping Curved White Horizontal Balcony Fascia Ring (z=7.60..8.45m) + Perforated Railing (z=8.45..9.25m)!
    add_ellipse_ring(rx_fasc, ry_fasc, rx_core - 0.2, ry_core - 0.2, 7.60, 8.45,
                     "CONCRETE_PALE", "CONCRETE_PALE", None, cap_top=True, cap_bot=(lod <= 1),
                     bot_key="CONCRETE_PALE")
    # Iconic white-and-dark slotted balustrade ring above the white fascia (photo 02_勤业餐厅_01/02!)
    add_ellipse_ring(rx_fasc - 0.12, ry_fasc - 0.12, rx_fasc - 0.45, ry_fasc - 0.45, 8.45, 9.28,
                     "CONCRETE_PALE", "DARK_LOUVER_BALUSTRADE", "CONCRETE_PALE", cap_top=True, cap_bot=False)

    # 4. Iconic Ring of Tapered/Stepped Red-Brick Piers + Tall White Cylindrical Columns + Curved Glazing (_Win)
    if lod <= 1:
        n_piers = 24 if lod == 0 else 16
        for i in range(n_piers):
            ang = -math.pi * 0.5 + 2.0 * math.pi * i / n_piers
            # Leave wide front grand entrance opening centered at ang = -pi/2 (South-Southwest plaza!)
            d_front = abs(((ang + math.pi * 0.5 + math.pi) % (2.0 * math.pi)) - math.pi)
            if d_front < 0.22:
                continue
            # Local radial & tangent basis on ellipse
            tx = -rx_pier * math.sin(ang); ty = ry_pier * math.cos(ang)
            tl = math.hypot(tx, ty)
            tx, ty = tx / tl, ty / tl
            nx, ny = ty, -tx  # Outward ellipse normal

            px, py = ept(rx_pier, ry_pier, ang)
            # Massive stepped red-brick outer pier (1.8m wide x 1.25m deep x z=0.0..6.8m) + granite cap!
            pw, pd = 0.88, 0.62
            p_poly = [
                (px - tx * pw - nx * pd, py - ty * pw - ny * pd),
                (px + tx * pw - nx * pd, py + ty * pw - ny * pd),
                (px + tx * pw + nx * pd, py + ty * pw + ny * pd),
                (px - tx * pw + nx * pd, py - ty * pw + ny * pd),
            ]
            add_prism_poly_uv(bm, uv_layer, p_poly, 0.0, 6.75, "RED_BRICK_MINNAN", "GRANITE_WHITE", seg_max=0.0)
            if lod == 0:
                c_poly = [
                    (px - tx * (pw + 0.08) - nx * (pd + 0.08), py - ty * (pw + 0.08) - ny * (pd + 0.08)),
                    (px + tx * (pw + 0.08) - nx * (pd + 0.08), py + ty * (pw + 0.08) - ny * (pd + 0.08)),
                    (px + tx * (pw + 0.08) + nx * (pd + 0.08), py + ty * (pw + 0.08) + ny * (pd + 0.08)),
                    (px - tx * (pw + 0.08) + nx * (pd + 0.08), py - ty * (pw + 0.08) + ny * (pd + 0.08)),
                ]
                add_prism_poly_uv(bm, uv_layer, c_poly, 6.75, 7.05, "GRANITE_WHITE", "GRANITE_WHITE",
                                  cap_bot=True, seg_max=0.0)

            # Tall white cylindrical column rising behind/above each brick pier up to sweeping fascia!
            cx_c, cy_c = ept(rx_col, ry_col, ang)
            add_cylinder_uv(bm, uv_layer, cx_c, cy_c, 0.40, 0.90, 7.62, 8 if lod == 0 else 6, "CONCRETE_PALE")

            # 3F slender recessed colonnade columns (z=9.25..11.55m)
            if lod == 0:
                cx3, cy3 = ept(rx_col + 1.35, ry_col + 1.35, ang)
                add_cylinder_uv(bm, uv_layer, cx3, cy3, 0.28, 9.25, 11.55, 6, "CONCRETE_PALE")

        # Curved native CS2 _Win parallax glazing around 1F, 2F & 3F oval colonnade!
        if lod == 0:
            for i in range(segs):
                a0 = 2.0 * math.pi * i / segs
                a1 = 2.0 * math.pi * (i + 1) / segs
                am = 0.5 * (a0 + a1)
                out_n = Vector((math.cos(am) / rx_core, math.sin(am) / ry_core, 0.0)).normalized()
                # 1F & 2F curved dining room windows on core wall
                for wz0, wz1 in ((1.35, 3.85), (4.70, 7.15)):
                    x0, y0 = ept(rx_core + 0.06, ry_core + 0.06, a0)
                    x1, y1 = ept(rx_core + 0.06, ry_core + 0.06, a1)
                    add_quad_uv(bm, uv_layer, (x0, y0, wz0), (x1, y1, wz0), (x1, y1, wz1), (x0, y0, wz1),
                                "DARK_GLASS_FRAME", expected_n=out_n)
                    wx0, wy0 = ept(rx_core + 0.10, ry_core + 0.10, a0 + 0.012)
                    wx1, wy1 = ept(rx_core + 0.10, ry_core + 0.10, a1 - 0.012)
                    add_win_quad(bmw, uvw, (wx0, wy0, wz0 + 0.05), (wx1, wy1, wz0 + 0.05),
                                 (wx1, wy1, wz1 - 0.05), (wx0, wy0, wz1 - 0.05), expected_n=out_n)
                # 3F curved dining colonnade glazing ribbon
                x0, y0 = ept(rx_core + 1.08, ry_core + 1.08, a0 + 0.01)
                x1, y1 = ept(rx_core + 1.08, ry_core + 1.08, a1 - 0.01)
                add_win_quad(bmw, uvw, (x0, y0, 9.45), (x1, y1, 9.45), (x1, y1, 11.35), (x0, y0, 11.35),
                             expected_n=out_n)

    # 5. Grand Front Entrance Portal, Twin Monumental Columns, Curved Brick Steps & 勤业餐厅 Signboard!
    # Centered at South-Southwest (u = cu, v = cv - ry_pier, facing -v toward Furong 3!)
    v_ent = cv - ry_pier - 0.35
    if lod <= 1:
        # Twin monumental full-height white cylindrical entrance columns flanking the 勤业餐厅 board
        for du_c in (-4.45, +4.45):
            add_cylinder_uv(bm, uv_layer, cu + du_c, v_ent - 0.15, 0.56, 0.85, 7.65,
                            10 if lod == 0 else 6, "CONCRETE_PALE")
        # Grand curved entrance steps (3 tiered wide steps strictly inside poly_cs2 v > -17.5!)
        for s_idx in range(3):
            sh0 = s_idx * 0.30
            sh1 = (s_idx + 1) * 0.30
            sd = 1.65 - s_idx * 0.45
            sw = 5.8 + (2 - s_idx) * 0.55
            add_box_uv(bm, uv_layer, cu - sw, cu + sw, v_ent - sd - 0.25, v_ent + 1.2, sh0, sh1,
                       "GRANITE_WHITE", top_key="GRANITE_WHITE")
        # Low red-brick flanking step cheek walls (matching photo 02_勤业餐厅_01!)
        for side in (-1.0, 1.0):
            add_box_uv(bm, uv_layer, cu + side * 6.4 - 0.55, cu + side * 6.4 + 0.55,
                       v_ent - 1.70, v_ent + 1.2, 0.0, 1.45, "RED_BRICK_MINNAN", top_key="GRANITE_WHITE")
        # Entrance lobby recessed dark glass doors (_Win)
        add_quad_uv(bm, uv_layer, (cu - 3.9, v_ent + 1.15, 0.90), (cu + 3.9, v_ent + 1.15, 0.90),
                    (cu + 3.9, v_ent + 1.15, 4.20), (cu - 3.9, v_ent + 1.15, 4.20),
                    "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
        if lod == 0:
            add_win_quad(bmw, uvw, (cu - 3.7, v_ent + 1.10, 0.96), (cu + 3.7, v_ent + 1.10, 0.96),
                         (cu + 3.7, v_ent + 1.10, 4.10), (cu - 3.7, v_ent + 1.10, 4.10),
                         expected_n=Vector((0, -1, 0)))
        # Iconic warm terracotta-red "勤业餐厅" signboard suspended cleanly between the twin columns!
        add_sign_board(bm, uv_layer, "S", cu, v_ent + 0.35, 4.45, 7.25, 7.60, 0.35,
                       "SIGN_QINYE", frame_key="DARK_STEEL_SOFFIT")

    # 6. Sweeping Curved Emerald-Green Glazed Ceramic Roof Ring (z_eave=11.45m -> z_ridge=14.10m)!
    z_eave = 11.45
    z_mid = 12.60
    z_ridge = 14.05
    rx_mid, ry_mid = 0.5 * (rx_eave + rx_in), 0.5 * (ry_eave + ry_in)

    # Dark shaded underside eave soffit ring (eliminates any backface gaps from street level!)
    add_ellipse_ring(rx_eave, ry_eave, rx_core + 0.6, ry_core + 0.6, z_eave - 0.24, z_eave,
                     "DARK_STEEL_SOFFIT", "CONCRETE_PALE", None, cap_top=False, cap_bot=(lod <= 1),
                     bot_key="DARK_STEEL_SOFFIT")

    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        am = 0.5 * (a0 + a1)
        out_up = Vector((math.cos(am) * 0.5, math.sin(am) * 0.5, 1.0)).normalized()
        ox0, oy0 = ept(rx_eave, ry_eave, a0); ox1, oy1 = ept(rx_eave, ry_eave, a1)
        ix0, iy0 = ept(rx_in, ry_in, a0);     ix1, iy1 = ept(rx_in, ry_in, a1)
        if lod <= 1:
            mx0, my0 = ept(rx_mid, ry_mid, a0); mx1, my1 = ept(rx_mid, ry_mid, a1)
            # Lower curved eave tier (includes golden ochre drip-tile trim along outer rim!)
            add_quad_uv(bm, uv_layer, (ox0, oy0, z_eave), (ox1, oy1, z_eave),
                        (mx1, my1, z_mid), (mx0, my0, z_mid), "ROOF_EMERALD_TILE",
                        ((0.0, 0.0), (0.35, 0.0), (0.35, 1.0), (0.0, 1.0)), expected_n=out_up)
            # Upper curved emerald tier rising smoothly to inner ridge
            add_quad_uv(bm, uv_layer, (mx0, my0, z_mid), (mx1, my1, z_mid),
                        (ix1, iy1, z_ridge), (ix0, iy0, z_ridge), "ROOF_EMERALD_PURE",
                        ((0.0, 0.0), (0.35, 0.0), (0.35, 1.0), (0.0, 1.0)), expected_n=out_up)
        else:
            add_quad_uv(bm, uv_layer, (ox0, oy0, z_eave), (ox1, oy1, z_eave),
                        (ix1, iy1, z_ridge), (ix0, iy0, z_ridge), "ROOF_EMERALD_TILE",
                        ((0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0)), expected_n=out_up)

    # Crisp blue-white ceramic inner ridge coping ring (rx_in, ry_in)
    add_ellipse_ring(rx_in + 0.35, ry_in + 0.35, rx_in - 0.35, ry_in - 0.35, z_ridge - 0.15, z_ridge + 0.38,
                     "CONCRETE_PALE", "RIDGE_BLUE_WHITE", "CONCRETE_PALE", cap_top=True, cap_bot=False)

    # 7. Recessed Central Oval Ribbed Glass Skylight Atrium (verified on crop_qinye_furong3.png!)
    # Recessed interior parapet skirt down to skylight gutter (z=12.6..14.0m)
    add_ellipse_ring(rx_in - 0.35, ry_in - 0.35, rx_in - 0.75, ry_in - 0.75, 12.60, z_ridge,
                     "CONCRETE_PALE", None, "CONCRETE_PALE", cap_top=False, cap_bot=False)

    # Arched ribbed oval skylight vault spanning inside (rx_sk=17.4, ry_sk=9.3)
    rx_sk, ry_sk = rx_in - 0.70, ry_in - 0.70
    z_sk_base = 12.70
    z_sk_peak = 14.35
    rx_sk_in, ry_sk_in = rx_sk * 0.48, ry_sk * 0.48
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (*ept(rx_sk, ry_sk, a0), z_sk_base)
        p1 = (*ept(rx_sk, ry_sk, a1), z_sk_base)
        p2 = (*ept(rx_sk_in, ry_sk_in, a1), z_sk_peak - 0.25)
        p3 = (*ept(rx_sk_in, ry_sk_in, a0), z_sk_peak - 0.25)
        add_quad_uv(bm, uv_layer, p0, p1, p2, p3, "DARK_GLASS_FRAME", QUAD_UV, expected_n=Vector((0, 0, 1)))
        add_tri_uv(bm, uv_layer, p3, p2, (cu, cv, z_sk_peak), "DARK_GLASS_FRAME",
                   ((0, 0), (1, 0), (0.5, 1)), expected_n=Vector((0, 0, 1)))
        if lod == 0:
            # Native CS2 _Win skylight glass facets slightly proud (+0.04m) for warm nocturnal atrium glow!
            add_quad_uv(bmw, uvw,
                        (p0[0], p0[1], p0[2] + 0.05), (p1[0], p1[1], p1[2] + 0.05),
                        (p2[0], p2[1], p2[2] + 0.05), (p3[0], p3[1], p3[2] + 0.05),
                        "DARK_GLASS_FRAME", QUAD_UV, expected_n=Vector((0, 0, 1))) if False else None
            add_win_quad(bmw, uvw,
                         (p0[0], p0[1], p0[2] + 0.05), (p1[0], p1[1], p1[2] + 0.05),
                         (p2[0], p2[1], p2[2] + 0.05), (p3[0], p3[1], p3[2] + 0.05),
                         expected_n=Vector((0, 0, 1)))
            add_win_tri(bmw, uvw,
                        (p3[0], p3[1], p3[2] + 0.05), (p2[0], p2[1], p2[2] + 0.05),
                        (cu, cv, z_sk_peak + 0.05), expected_n=Vector((0, 0, 1)))

    # Crisp pale steel ribs running across the oval skylight (visible clearly on satellite!)
    if lod == 0:
        for ru in (-11.0, -5.5, 0.0, 5.5, 11.0):
            t_r = ru / rx_sk
            if abs(t_r) < 0.92:
                half_v = ry_sk * math.sqrt(max(0.0, 1.0 - t_r * t_r)) * 0.95
                add_box_uv(bm, uv_layer, cu + ru - 0.16, cu + ru + 0.16, cv - half_v, cv + half_v,
                           z_sk_peak - 0.18, z_sk_peak + 0.14, "CONCRETE_PALE")

    # Small ESE circular rooftop skylight/mechanical turret (clearly seen on crop_qinye_furong3.png!)
    if lod <= 1:
        add_cylinder_uv(bm, uv_layer, cu + 10.8, cv + 0.6, 3.2, 12.6, 14.75, 12 if lod == 0 else 8,
                        "CONCRETE_PALE", cap_top=True)
        add_cylinder_uv(bm, uv_layer, cu + 10.8, cv + 0.6, 2.5, 14.75, 15.10, 12 if lod == 0 else 8,
                        "ROOF_CONCRETE_DECK", cap_top=True)


# ==============================================================================
# BUILDING 3: b-560033614 — 芙蓉餐厅
# 65.9x41.2m 8-pt concave multi-wing Minnan red-brick & pale architectural concrete
# dining hall, elevated 2F/3F concrete pedestrian bridge + curved planter balcony,
# soaring corner portal & open steel space-truss canopy, crimson 芙蓉餐厅 sign!
# ==============================================================================

def build_furong_canteen(bm, uv_layer, bmw, uvw, lod: int = 0):
    # Exact 8-pt concave local polygon (all coordinates strictly inset >=0.30m inside poly_cs2 so even projecting concrete slabs have 0 verts outside!):
    # poly_cs2 local: (-32.97,-20.59) -> (-22.71,-20.61) -> (-22.73,-15.64) -> (+21.97,-15.75) -> (+21.99,-10.10) -> (+32.83,-10.11) -> (+32.97,+20.61) -> (-32.79,+20.61)
    # Street-facing WSW front is -v! Rear hillside is +v! North (toward Dongyuan) is -u!
    z_f1, z_f2, z_f3, z_roof = 3.90, 7.60, 11.30, 14.80
    z_parapet = 15.65

    if lod == 2:
        # Exact 8-pt concave prism + flat concrete roof deck + architectural concrete slab fascia + corner portal silhouette
        poly_main = [
            (-32.4, -20.1), (-23.0, -20.1), (-23.0, -15.2), (21.5, -15.2),
            (21.5, -9.7), (32.3, -9.7), (32.3, 20.1), (-32.4, 20.1),
        ]
        add_prism_poly_uv(bm, uv_layer, poly_main, 0.0, z_roof, "RED_BRICK_MINNAN", "ROOF_CONCRETE_DECK", seg_max=0.0)
        # Signature mid-height white concrete slab band & top parapet
        add_prism_poly_uv(bm, uv_layer, poly_main, 7.2, 8.1, "CONCRETE_PALE", "CONCRETE_PALE", cap_top=False, seg_max=0.0)
        add_prism_poly_uv(bm, uv_layer, poly_main, z_roof, z_parapet, "CONCRETE_PALE", "ROOF_CONCRETE_DECK", seg_max=0.0)
        # Monumental corner concrete portal silhouette
        add_box_uv(bm, uv_layer, 9.5, 21.4, -15.1, -13.6, 0.0, 16.3, "CONCRETE_PALE")
        return

    # Helper to draw a red-brick + alternating horizontal concrete-slab banded wing
    def add_banded_wing(u0, u1, v0, v1, n_floors, top_z, skip_s=None):
        fl_h = top_z / n_floors
        for fi in range(n_floors):
            zb = fi * fl_h
            zt = (fi + 1) * fl_h
            band_h = 0.68
            add_box_uv(bm, uv_layer, u0, u1, v0, v1, zb, zt - band_h, "RED_BRICK_MINNAN",
                       skip_top=True, skip_sides=skip_s, seg_max=10.0 if lod == 0 else 18.0)
            # Projecting pale architectural concrete horizontal floor slab band!
            pad = 0.14
            add_box_uv(bm, uv_layer,
                       u0 - (0.0 if (skip_s and "W" in skip_s) else pad),
                       u1 + (0.0 if (skip_s and "E" in skip_s) else pad),
                       v0 - (0.0 if (skip_s and "S" in skip_s) else pad),
                       v1 + (0.0 if (skip_s and "N" in skip_s) else pad),
                       zt - band_h, zt, "CONCRETE_PALE",
                       top_key="ROOF_CONCRETE_DECK" if fi == n_floors - 1 else "CONCRETE_PALE",
                       skip_bot=False, skip_sides=skip_s, seg_max=12.0 if lod == 0 else 20.0)
        # Concrete roof parapet coping
        ph = 0.85
        pw = 0.45
        add_box_uv(bm, uv_layer, u0, u1, v0, v0 + pw, top_z, top_z + ph, "CONCRETE_PALE")
        add_box_uv(bm, uv_layer, u0, u1, v1 - pw, v1, top_z, top_z + ph, "CONCRETE_PALE")
        add_box_uv(bm, uv_layer, u0, u0 + pw, v0 + pw, v1 - pw, top_z, top_z + ph, "CONCRETE_PALE")
        add_box_uv(bm, uv_layer, u1 - pw, u1, v0 + pw, v1 - pw, top_z, top_z + ph, "CONCRETE_PALE")

    # 1. Main North-Central 4-Story Dining Wing (u=[-32.4..+9.5], v=[-15.1..+20.1], top_z=14.8m)
    # Recessed notch on street front at u=[-9.0..+9.5], v=[-15.1..-10.2] houses the outdoor bridge & balcony!
    add_banded_wing(-32.4, -9.0, -15.1, 20.1, 4, z_roof)
    add_banded_wing(-9.0, +9.5, -10.2, 20.1, 4, z_roof, skip_s={"W"})

    # 2. NW Projecting 3-Story Red-Brick Street Wing (matches exact 8-pt NW corner!)
    add_banded_wing(-32.4, -23.1, -20.1, -15.1, 3, z_f3, skip_s={"N"})

    # 3. Rear East Linking Wing & South-East 4-Story Wing enclosing the open atrium courtyard (crop_furong_dongyuan.png!)
    add_banded_wing(+9.5, +21.6, +8.5, 20.1, 4, z_roof, skip_s={"W", "E"})
    add_banded_wing(+21.6, +32.3, -9.7, 20.1, 4, z_roof)
    # Recessed lower courtyard floor deck inside atrium (u=[+9.5..+21.6], v=[-15.1..+8.5])
    add_box_uv(bm, uv_layer, +9.5, +21.6, -15.1, +8.5, 0.0, 0.25, "GRANITE_WHITE", top_key="ROOF_CONCRETE_DECK")

    # 4. Signature Elevated 2F & 3F Outdoor Concrete Pedestrian Bridge & Curved Planter Balcony!
    # Spans across the recessed front entrance plaza u=[-9.2..+21.6], v=[-15.1..-11.0] (photo 01_芙蓉餐厅_01!)
    # 2F Curved Planter Balcony (z=3.65..4.72m) + Lush Greenery Planter Strip (z=4.72..5.22m)
    br_poly = [
        (-9.2, -11.0), (-9.2, -14.8), (6.8, -14.8), (8.2, -14.4),
        (9.2, -13.4), (9.5, -12.0), (9.5, -11.0),
    ]
    add_prism_poly_uv(bm, uv_layer, br_poly, 3.65, 4.72, "CONCRETE_PALE", "CONCRETE_PALE",
                      bot_key="CONCRETE_PALE", cap_top=True, cap_bot=True, seg_max=8.0)
    # Lush subtropical foliage planter strip along curved balcony top!
    if lod == 0:
        pl_poly = [
            (-8.8, -13.7), (-8.8, -14.55), (6.5, -14.55), (7.8, -14.15),
            (8.7, -13.25), (8.9, -12.1), (8.1, -12.1), (7.2, -13.4), (6.2, -13.7),
        ]
        add_prism_poly_uv(bm, uv_layer, pl_poly, 4.72, 5.22, "PLANTER_FOLIAGE", "PLANTER_FOLIAGE", seg_max=6.0)
    # 3F Elevated Concrete Pedestrian Bridge connecting North Wing -> SE Wing across the open entrance courtyard!
    add_box_uv(bm, uv_layer, -9.2, +21.6, -14.8, -11.2, 7.25, 8.25, "CONCRETE_PALE",
               top_key="ROOF_CONCRETE_DECK", skip_bot=False, seg_max=10.0)
    # Bridge handrail parapet (z=8.25..9.05m)
    add_box_uv(bm, uv_layer, -9.0, +21.5, -14.8, -14.52, 8.25, 9.05, "CONCRETE_PALE", seg_max=10.0)
    # Tall white cylindrical structural columns carrying the elevated bridge & curved balcony (photo 01_芙蓉餐厅_01!)
    for col_u in (-4.5, +1.5, +7.6, +14.8):
        add_cylinder_uv(bm, uv_layer, col_u, -13.9, 0.42, 0.0, 11.4 if col_u < 10.0 else 8.2,
                        10 if lod == 0 else 6, "CONCRETE_PALE")

    # 5. Monumental Pale Architectural Concrete Corner Portal & Open Steel Space-Truss Canopy (photo 01_芙蓉餐厅_02!)
    # Framing the open recessed plaza at u=[+9.5..+21.5], v=[-15.1..-4.0] up to z=16.35m!
    # Massive corner white concrete pillar at (+20.8, -14.4)
    add_box_uv(bm, uv_layer, +20.0, +21.5, -15.1, -13.6, 0.0, 16.35, "CONCRETE_PALE")
    # Overhead monumental white concrete portal lintel beams (z=14.8..16.35m)
    add_box_uv(bm, uv_layer, +9.4, +21.5, -15.1, -13.6, 14.80, 16.35, "CONCRETE_PALE", skip_bot=False)
    add_box_uv(bm, uv_layer, +20.0, +21.5, -15.1, +8.6, 14.80, 16.35, "CONCRETE_PALE", skip_bot=False)
    # Open dark-steel space-truss canopy beams spanning the portal courtyard (z=14.9..15.22m)
    if lod == 0:
        for tu in (11.5, 14.0, 16.5, 19.0):
            add_box_uv(bm, uv_layer, tu - 0.14, tu + 0.14, -13.8, +8.4, 14.90, 15.22,
                       "DARK_STEEL_SOFFIT", skip_bot=False)
        for tv in (-11.5, -8.5, -5.5, -2.5, +0.5, +3.5, +6.5):
            add_box_uv(bm, uv_layer, +9.5, +20.2, tv - 0.14, tv + 0.14, 14.90, 15.22,
                       "DARK_STEEL_SOFFIT", skip_bot=False)
    else:
        add_box_uv(bm, uv_layer, +9.5, +20.0, -13.6, -4.0, 14.95, 15.20, "DARK_STEEL_SOFFIT", skip_bot=False)

    # 6. Bold Crimson "芙蓉餐厅" Signage on Pale Stone Fascia + Wide Glazed Canteen Entrance (photo 01_芙蓉餐厅_01!)
    # Placed prominently on the WSW front facade (-v) right next to the curved planter balcony (u=[-21.0..-10.6])
    add_sign_board(bm, uv_layer, "S", -15.8, -15.15, 3.45, 4.75, 9.40, 0.34,
                   "SIGN_FURONG", frame_key="CONCRETE_PALE")
    # Wide glazed main canteen entrance doors right below "芙蓉餐厅" sign!
    add_quad_uv(bm, uv_layer, (-20.1, -15.16, 0.10), (-11.5, -15.16, 0.10),
                (-11.5, -15.16, 3.35), (-20.1, -15.16, 3.35),
                "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
    if lod == 0:
        add_win_quad(bmw, uvw, (-19.8, -15.22, 0.16), (-11.8, -15.22, 0.16),
                     (-11.8, -15.22, 3.28), (-19.8, -15.22, 3.28), expected_n=Vector((0, -1, 0)))

    # 7. Rhythmic Horizontal Canteen Ribbon Windows (_Win) across all facades!
    if lod == 0:
        # WSW front facade above entrance (2F, 3F, 4F) & recessed courtyard lobby (1F-4F)
        for fi in (1, 2, 3):
            wz0, wz1 = fi * 3.70 + 0.90, fi * 3.70 + 2.85
            for wu0, wu1 in ((-21.3, -10.5),):
                add_quad_uv(bm, uv_layer, (wu0, -15.14, wz0), (wu1, -15.14, wz0),
                            (wu1, -15.14, wz1), (wu0, -15.14, wz1), "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
                add_win_quad(bmw, uvw, (wu0 + 0.12, -15.19, wz0 + 0.04), (wu1 - 0.12, -15.19, wz0 + 0.04),
                             (wu1 - 0.12, -15.19, wz1 - 0.04), (wu0 + 0.12, -15.19, wz1 - 0.04),
                             expected_n=Vector((0, -1, 0)))
        for fi in (0, 1, 2, 3):
            wz0, wz1 = fi * 3.70 + (0.25 if fi == 0 else 0.90), fi * 3.70 + (3.15 if fi == 0 else 2.85)
            # Recessed courtyard wall behind bridge (u=[-8.0..+8.5], v=-10.2)
            for bu in (-4.5, +3.5):
                add_quad_uv(bm, uv_layer, (bu - 3.2, -10.24, wz0), (bu + 3.2, -10.24, wz0),
                            (bu + 3.2, -10.24, wz1), (bu - 3.2, -10.24, wz1),
                            "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
                add_win_quad(bmw, uvw, (bu - 3.05, -10.29, wz0 + 0.04), (bu + 3.05, -10.29, wz0 + 0.04),
                             (bu + 3.05, -10.29, wz1 - 0.04), (bu - 3.05, -10.29, wz1 - 0.04),
                             expected_n=Vector((0, -1, 0)))
            # SE wing front windows (u=[+22.6..+31.4], v=-9.7)
            add_quad_uv(bm, uv_layer, (22.8, -9.74, wz0), (31.3, -9.74, wz0),
                        (31.3, -9.74, wz1), (22.8, -9.74, wz1), "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
            add_win_quad(bmw, uvw, (22.95, -9.79, wz0 + 0.04), (31.15, -9.79, wz0 + 0.04),
                         (31.15, -9.79, wz1 - 0.04), (22.95, -9.79, wz1 - 0.04), expected_n=Vector((0, -1, 0)))
            # Rear East facade (+v = 20.1) rhythmic horizontal canteen ribbons
            for bu in (-24.0, -12.0, 0.0, 12.0, 24.0):
                add_quad_uv(bm, uv_layer, (bu + 4.4, 20.14, wz0), (bu - 4.4, 20.14, wz0),
                            (bu - 4.4, 20.14, wz1), (bu + 4.4, 20.14, wz1),
                            "DARK_GLASS_FRAME", expected_n=Vector((0, 1, 0)))
                add_win_quad(bmw, uvw, (bu + 4.25, 20.19, wz0 + 0.04), (bu - 4.25, 20.19, wz0 + 0.04),
                             (bu - 4.25, 20.19, wz1 - 0.04), (bu + 4.25, 20.19, wz1 - 0.04),
                             expected_n=Vector((0, 1, 0)))
            # North facade (-u = -32.4) & South end (+u = 32.3) dining windows
            for bv in (-12.0, -2.0, 8.0, 16.0):
                if fi < 3 or bv > -15.0:
                    add_quad_uv(bm, uv_layer, (-32.44, bv + 3.2, wz0), (-32.44, bv - 3.2, wz0),
                                (-32.44, bv - 3.2, wz1), (-32.44, bv + 3.2, wz1),
                                "DARK_GLASS_FRAME", expected_n=Vector((-1, 0, 0)))
                    add_win_quad(bmw, uvw, (-32.49, bv + 3.05, wz0 + 0.04), (-32.49, bv - 3.05, wz0 + 0.04),
                                 (-32.49, bv - 3.05, wz1 - 0.04), (-32.49, bv + 3.05, wz1 - 0.04),
                                 expected_n=Vector((-1, 0, 0)))
            for bv in (-5.0, 5.0, 14.5):
                add_quad_uv(bm, uv_layer, (32.34, bv - 3.2, wz0), (32.34, bv + 3.2, wz0),
                            (32.34, bv + 3.2, wz1), (32.34, bv - 3.2, wz1),
                            "DARK_GLASS_FRAME", expected_n=Vector((1, 0, 0)))
                add_win_quad(bmw, uvw, (32.39, bv - 3.05, wz0 + 0.04), (32.39, bv + 3.05, wz0 + 0.04),
                             (32.39, bv + 3.05, wz1 - 0.04), (32.39, bv - 3.05, wz1 - 0.04),
                             expected_n=Vector((1, 0, 0)))
        # NW Wing front windows (1F-3F, v=-20.1)
        for fi in (0, 1, 2):
            wz0, wz1 = fi * 3.75 + 0.90, fi * 3.75 + 2.85
            add_quad_uv(bm, uv_layer, (-31.2, -20.14, wz0), (-24.3, -20.14, wz0),
                        (-24.3, -20.14, wz1), (-31.2, -20.14, wz1),
                        "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
            add_win_quad(bmw, uvw, (-31.0, -20.19, wz0 + 0.04), (-24.5, -20.19, wz0 + 0.04),
                         (-24.5, -20.19, wz1 - 0.04), (-31.0, -20.19, wz1 - 0.04),
                         expected_n=Vector((0, -1, 0)))

    # 8. Rooftop Mechanical Kitchen Exhaust Penthouses & Louver Banks (verified on crop_furong_dongyuan.png!)
    if lod <= 1:
        add_box_uv(bm, uv_layer, -29.0, -18.0, 9.5, 17.5, z_roof, z_roof + 2.1, "CONCRETE_PALE",
                   top_key="ROOF_CONCRETE_DECK")
        add_box_uv(bm, uv_layer, -14.0, +4.0, 13.0, 18.0, z_roof, z_roof + 1.45, "DARK_LOUVER_BALUSTRADE",
                   top_key="ROOF_CONCRETE_DECK")
        add_box_uv(bm, uv_layer, +24.0, +30.5, 8.0, 17.0, z_roof, z_roof + 1.85, "CONCRETE_PALE",
                   top_key="ROOF_CONCRETE_DECK")


# ==============================================================================
# BUILDING 4: b-154987224 — 南光餐厅
# 75.4x17.8m 6-pt L-stepped 2-story crisp white-stucco dining hall, warm red-brick
# wainscot base, signature continuous horizontal orange-terracotta band, rhythmic
# 2F semicircular fanlight arch windows, curved Minnan gables, crimson 南光餐厅 sign,
# and orange-red corrugated terracotta pitched roof!
# ==============================================================================

def build_nanguang_canteen(bm, uv_layer, bmw, uvw, lod: int = 0):
    # Exact 6-pt stepped wings strictly inside poly_cs2 (inset >=0.20m):
    # Main East Wing: u=[-6.4..+37.4], v=[-8.6..+8.6] (43.8 x 17.2m)
    # West Wing:      u=[-37.4..-6.4], v=[-1.8..+8.6] (31.0 x 10.4m)
    z_wain = 1.35
    z_band0, z_band1 = 4.05, 4.75
    z_eave_e, z_ridge_e = 8.45, 10.80
    z_eave_w, z_ridge_w = 7.90, 9.95

    wings = [
        (-6.2, +37.1, -8.40, +8.45, z_eave_e, z_ridge_e, True),   # Main East Wing (strictly inset inside poly_cs2!)
        (-37.1, -6.2, -1.75, +8.45, z_eave_w, z_ridge_w, False),  # Narrower West Wing
    ]

    for u0, u1, v0, v1, ze, zr, is_main in wings:
        # 1. Warm red-brick wainscot base (z=0..1.35m)
        add_box_uv(bm, uv_layer, u0, u1, v0, v1, 0.0, z_wain, "RED_BRICK_MINNAN",
                   skip_top=True, seg_max=10.0 if lod == 0 else 18.0)
        # 2. Lower crisp pure-white stucco wall (z=1.35..4.05m)
        add_box_uv(bm, uv_layer, u0, u1, v0, v1, z_wain, z_band0, "CONCRETE_PALE",
                   skip_top=True, seg_max=12.0 if lod == 0 else 20.0)
        # 3. Signature continuous horizontal orange-terracotta band (z=4.05..4.75m, slightly proud!)
        pad_b = 0.04 if lod <= 1 else 0.02
        add_box_uv(bm, uv_layer, u0 - pad_b, u1 + pad_b, v0 - pad_b, v1 + pad_b, z_band0, z_band1,
                   "TERRACOTTA_BAND", skip_top=True, skip_bot=(lod >= 2), seg_max=14.0 if lod == 0 else 0.0)
        # 4. Upper 2F crisp white stucco wall (z=4.75..ze) + crisp white cornice band
        add_box_uv(bm, uv_layer, u0, u1, v0, v1, z_band1, ze, "CONCRETE_PALE",
                   skip_top=True, seg_max=12.0 if lod == 0 else 20.0)
        add_box_uv(bm, uv_layer, u0 - 0.14, u1 + 0.14, v0 - 0.18, v1 + 0.18, ze - 0.28, ze + 0.10,
                   "CONCRETE_PALE", skip_bot=False)

        # 5. Orange-red corrugated terracotta pitched roof (ridge parallel to u!)
        vm = 0.5 * (v0 + v1)
        ov = 0.18
        n_rseg = max(1, int(math.ceil((u1 - u0) / 14.0))) if lod == 0 else 1
        for i in range(n_rseg):
            ru0 = (u0 - ov) + ((u1 - u0) + 2.0 * ov) * i / n_rseg
            ru1 = (u0 - ov) + ((u1 - u0) + 2.0 * ov) * (i + 1) / n_rseg
            add_quad_uv(bm, uv_layer, (ru0, v0 - ov, ze), (ru1, v0 - ov, ze),
                        (ru1, vm, zr), (ru0, vm, zr), "ROOF_ORANGE_TILE", QUAD_UV,
                        expected_n=Vector((0, -1, 1.0)))
            add_quad_uv(bm, uv_layer, (ru1, v1 + ov, ze), (ru0, v1 + ov, ze),
                        (ru0, vm, zr), (ru1, vm, zr), "ROOF_ORANGE_TILE", QUAD_UV,
                        expected_n=Vector((0, 1, 1.0)))
        # Crisp white ridge cap
        add_box_uv(bm, uv_layer, u0 - ov, u1 + ov, vm - 0.18, vm + 0.18, zr - 0.06, zr + 0.22,
                   "CONCRETE_PALE", skip_bot=True)

        # 6. Stepped Curved Minnan Saddle-Gable End Parapets (曲线山墙, photo 03_南光餐厅_02!)
        gable_ends = [u1] if is_main else [u0]
        if is_main:
            gable_ends.append(u0)  # Also cap the exposed west gable of the wider main wing
        for ug in gable_ends:
            es = 1.0 if ug > 0.0 else -1.0
            # Solid gable triangle closing roof end
            if es > 0:
                add_tri_uv(bm, uv_layer, (ug, v0, ze), (ug, v1, ze), (ug, vm, zr),
                           "CONCRETE_PALE", ((0, 0), (1, 0), (0.5, 1)), expected_n=Vector((1, 0, 0)))
            else:
                add_tri_uv(bm, uv_layer, (ug, v1, ze), (ug, v0, ze), (ug, vm, zr),
                           "CONCRETE_PALE", ((0, 0), (1, 0), (0.5, 1)), expected_n=Vector((-1, 0, 0)))
            # Stepped Minnan curved parapet wall rising 0.45m proud above roof slope!
            if lod <= 1:
                hw = 0.5 * (v1 - v0)
                n_g = 8 if lod == 0 else 4
                g_thick = 0.34
                ug_a, ug_b = (ug - g_thick, ug + 0.08) if es > 0 else (ug - 0.08, ug + g_thick)
                for gi in range(n_g):
                    f0 = gi / n_g; f1 = (gi + 1) / n_g
                    ya = v0 + (v1 - v0) * f0; yb = v0 + (v1 - v0) * f1
                    # Smooth arched Minnan saddle curve peaking at vm
                    s0 = 1.0 - abs(2.0 * f0 - 1.0)
                    s1 = 1.0 - abs(2.0 * f1 - 1.0)
                    za = ze + (zr - ze) * (s0 ** 0.85) + 0.38 + 0.28 * math.sin(s0 * math.pi)
                    zb = ze + (zr - ze) * (s1 ** 0.85) + 0.38 + 0.28 * math.sin(s1 * math.pi)
                    add_quad_uv(bm, uv_layer, (ug_b, ya, ze - 0.1), (ug_b, yb, ze - 0.1),
                                (ug_b, yb, zb), (ug_b, ya, za), "CONCRETE_PALE", expected_n=Vector((1, 0, 0)))
                    add_quad_uv(bm, uv_layer, (ug_a, yb, ze - 0.1), (ug_a, ya, ze - 0.1),
                                (ug_a, ya, za), (ug_a, yb, zb), "CONCRETE_PALE", expected_n=Vector((-1, 0, 0)))
                    add_quad_uv(bm, uv_layer, (ug_a, ya, za), (ug_b, ya, za),
                                (ug_b, yb, zb), (ug_a, yb, zb), "CONCRETE_PALE", expected_n=Vector((0, 0, 1)))
                # Corner finial blocks at gable eaves
                for vc in (v0, v1):
                    add_box_uv(bm, uv_layer, ug_a, ug_b, vc - 0.22, vc + 0.22, ze - 0.1, ze + 0.72, "CONCRETE_PALE")

        if lod == 2:
            continue

        # 7. Rhythmic Vertical White Pilasters + 1F Windows + 2F Rectangular & Semicircular Fanlight Arch Windows!
        n_bays = 10 if is_main else 7
        bay_w = (u1 - u0 - 1.6) / n_bays
        for b in range(n_bays + 1):
            pu = (u0 + 0.8) + b * bay_w
            if lod == 0:
                for side, vy in ((-1.0, v0), (1.0, v1)):
                    # Keep the South main entrance showcase (around b=6 -> u~+19.6) completely clear of pilasters so "南光餐厅" is 100% unobstructed!
                    if is_main and side < 0 and b in (5, 6, 7):
                        continue
                    add_box_uv(bm, uv_layer, pu - 0.22, pu + 0.22,
                               vy - 0.14 if side < 0 else vy, vy if side < 0 else vy + 0.14,
                               z_wain, ze - 0.28, "CONCRETE_PALE")

        if lod == 0:
            for b in range(n_bays):
                bcu = (u0 + 0.8) + (b + 0.5) * bay_w
                is_front_door = (is_main and b in (5, 6))  # Wide South main entrance showcase!
                for side, vy in ((-1.0, v0), (1.0, v1)):
                    en = Vector((0, side, 0))
                    yg = vy - 0.03 if side < 0 else vy + 0.03
                    yw = vy - 0.06 if side < 0 else vy + 0.06

                    # 1F window (skip where wide main entrance sits on -v)
                    if not (is_front_door and side < 0):
                        hw_w = 0.92
                        wz0, wz1 = 1.50, 3.60
                        if side < 0:
                            add_quad_uv(bm, uv_layer, (bcu - hw_w, yg, wz0), (bcu + hw_w, yg, wz0),
                                        (bcu + hw_w, yg, wz1), (bcu - hw_w, yg, wz1), "DARK_GLASS_FRAME", expected_n=en)
                            add_win_quad(bmw, uvw, (bcu - hw_w + 0.05, yw, wz0 + 0.05), (bcu + hw_w - 0.05, yw, wz0 + 0.05),
                                         (bcu + hw_w - 0.05, yw, wz1 - 0.05), (bcu - hw_w + 0.05, yw, wz1 - 0.05), expected_n=en)
                        else:
                            add_quad_uv(bm, uv_layer, (bcu + hw_w, yg, wz0), (bcu - hw_w, yg, wz0),
                                        (bcu - hw_w, yg, wz1), (bcu + hw_w, yg, wz1), "DARK_GLASS_FRAME", expected_n=en)
                            add_win_quad(bmw, uvw, (bcu + hw_w - 0.05, yw, wz0 + 0.05), (bcu - hw_w + 0.05, yw, wz0 + 0.05),
                                         (bcu - hw_w + 0.05, yw, wz1 - 0.05), (bcu + hw_w - 0.05, yw, wz1 - 0.05), expected_n=en)

                    # 2F Rectangular window + Signature Semicircular Fanlight Arch Window!
                    # Above the main entrance bay (b=5,6 on -v), sit cleanly at z=5.82..6.90 so "南光餐厅" reads with crisp white margin below!
                    hw2 = 0.96
                    if is_front_door and side < 0:
                        z2a, z2b = 5.82, 6.96
                        r_arch = 0.78
                    else:
                        z2a, z2b = 5.10, 6.62 if is_main else 6.32
                        r_arch = 0.84
                    z_arch_c = z2b + 0.18
                    if side < 0:
                        add_quad_uv(bm, uv_layer, (bcu - hw2, yg, z2a), (bcu + hw2, yg, z2a),
                                    (bcu + hw2, yg, z2b), (bcu - hw2, yg, z2b), "DARK_GLASS_FRAME", expected_n=en)
                        add_win_quad(bmw, uvw, (bcu - hw2 + 0.05, yw, z2a + 0.04), (bcu + hw2 - 0.05, yw, z2a + 0.04),
                                     (bcu + hw2 - 0.05, yw, z2b - 0.04), (bcu - hw2 + 0.05, yw, z2b - 0.04), expected_n=en)
                    else:
                        add_quad_uv(bm, uv_layer, (bcu + hw2, yg, z2a), (bcu - hw2, yg, z2a),
                                    (bcu - hw2, yg, z2b), (bcu + hw2, yg, z2b), "DARK_GLASS_FRAME", expected_n=en)
                        add_win_quad(bmw, uvw, (bcu + hw2 - 0.05, yw, z2a + 0.04), (bcu - hw2 + 0.05, yw, z2a + 0.04),
                                     (bcu - hw2 + 0.05, yw, z2b - 0.04), (bcu + hw2 - 0.05, yw, z2b - 0.04), expected_n=en)

                    # Semicircular fanlight arch (4-segment fan polygon directly above each 2F window!)
                    n_arc = 4
                    for ai in range(n_arc):
                        a0 = math.pi * ai / n_arc
                        a1 = math.pi * (ai + 1) / n_arc
                        p_c = (bcu, yg, z_arch_c)
                        p_a = (bcu + r_arch * math.cos(a0), yg, z_arch_c + r_arch * 0.85 * math.sin(a0))
                        p_b = (bcu + r_arch * math.cos(a1), yg, z_arch_c + r_arch * 0.85 * math.sin(a1))
                        add_tri_uv(bm, uv_layer, p_c, p_a, p_b, "DARK_GLASS_FRAME",
                                   ((0.5, 0.0), (1.0, 0.0), (0.5, 1.0)), expected_n=en)
                        pw_c = (bcu, yw, z_arch_c)
                        pw_a = (bcu + (r_arch - 0.05) * math.cos(a0), yw, z_arch_c + (r_arch - 0.05) * 0.85 * math.sin(a0))
                        pw_b = (bcu + (r_arch - 0.05) * math.cos(a1), yw, z_arch_c + (r_arch - 0.05) * 0.85 * math.sin(a1))
                        add_win_tri(bmw, uvw, pw_c, pw_a, pw_b, expected_n=en)

    # 8. Beloved Glazed Main Entrance Portal, Granite Steps & Bold Crimson "南光餐厅" Signage (photo 03_南光餐厅_01!)
    if lod <= 1:
        # Placed cleanly centered across bays 5 & 6 (u = +19.62m) on South (-v) showcase facade!
        eu = -6.2 + 0.8 + 6.0 * ((37.1 - (-6.2) - 1.6) / 10.0)
        # Pale granite entrance portal surround + 2 low entrance steps (strictly inside poly_cs2 v >= -8.72!)
        add_box_uv(bm, uv_layer, eu - 3.6, eu + 3.6, -8.70, -8.40, 0.0, 0.32, "GRANITE_WHITE")
        add_box_uv(bm, uv_layer, eu - 3.2, eu + 3.2, -8.54, -8.40, 0.32, 3.65, "GRANITE_WHITE")
        add_quad_uv(bm, uv_layer, (eu - 2.65, -8.56, 0.34), (eu + 2.65, -8.56, 0.34),
                    (eu + 2.65, -8.56, 3.35), (eu - 2.65, -8.56, 3.35),
                    "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
        if lod == 0:
            add_win_quad(bmw, uvw, (eu - 2.55, -8.61, 0.38), (eu + 2.55, -8.61, 0.38),
                         (eu + 2.55, -8.61, 3.28), (eu - 2.55, -8.61, 3.28), expected_n=Vector((0, -1, 0)))
        # Crisp crimson "南光餐厅" signage — proud of wall pilasters so all 4 characters read 100% unobstructed!
        add_sign_board(bm, uv_layer, "S", eu, -8.56, 4.78, 5.72, 6.40, 0.14,
                       "SIGN_NANGUANG", frame_key="CONCRETE_PALE")


# ==============================================================================
# BUILDING 5: b-560033615 — 东苑餐厅
# 36.0x15.7m 3-story dining hall directly north of Furong Canteen:
# Ground-floor red-brick & white-granite arched colonnade, projecting white
# entrance canopy + bold crimson 东苑餐厅 signage, 2F-3F cream vertical-grid
# ceramic tiles with wide multi-pane windows, warm terracotta flat roof!
# ==============================================================================

def build_dongyuan_canteen(bm, uv_layer, bmw, uvw, lod: int = 0):
    # Safe footprint strictly inside 4-pt poly_cs2 (36.01 x 15.76m):
    # u in [-17.7, +17.7] (35.4m), v in [-7.55, +7.55] (15.1m); canopy strictly inside v >= -7.78
    u0, u1 = -17.65, +17.65
    v0, v1 = -7.50, +7.50
    z_f1, z_f2, z_f3 = 4.00, 7.60, 11.20
    z_parapet = 11.85

    if lod == 2:
        add_box_uv(bm, uv_layer, u0, u1, v0, v1, 0.0, z_f1, "RED_BRICK_MINNAN")
        add_box_uv(bm, uv_layer, u0, u1, v0, v1, z_f1, z_f3, "CREAM_CERAMIC_TILE", top_key="ROOF_DONGYUAN_WARM")
        add_box_uv(bm, uv_layer, u0, u1, v0, v1, z_f3, z_parapet, "CONCRETE_PALE", top_key="ROOF_DONGYUAN_WARM")
        return

    # 1. Ground Floor (z=0..4.0m): Recessed glazed core + Iconic Red-Brick & White-Granite Arched Colonnade!
    col_d = 1.85
    # Inner 1F core wall (recessed along WSW -u & SSW -v corner colonnade!)
    add_box_uv(bm, uv_layer, u0 + col_d, u1, v0 + col_d, v1, 0.0, z_f1, "RED_BRICK_MINNAN",
               skip_top=True, seg_max=10.0 if lod == 0 else 18.0)
    # Recessed ground floor arcade paving plinth
    add_box_uv(bm, uv_layer, u0, u1, v0, v1, 0.0, 0.18, "GRANITE_WHITE")
    # Main 2F-3F Upper Dining Volume clad in Cream Vertical-Grid Ceramic Tiles (photo 04_东苑餐厅_02!)
    # Covers full WSW & SSW dining upper stories (leaving a narrow red-brick stair accent only on the far NW corner!)
    add_box_uv(bm, uv_layer, u0, u1, v0, v1, z_f1, z_f3, "CREAM_CERAMIC_TILE",
               top_key="ROOF_DONGYUAN_WARM", skip_bot=False, bot_key="CONCRETE_PALE",
               seg_max=8.0 if lod == 0 else 16.0)
    # Red-brick stair/corner accent pier on the far NNW rear corner matching photo 04_东苑餐厅_01
    add_box_uv(bm, uv_layer, u0 - 0.04, -14.2, +3.6, v1 + 0.04, z_f1, z_f3, "RED_BRICK_MINNAN",
               top_key="ROOF_DONGYUAN_WARM", skip_bot=True, seg_max=8.0)

    # 2. Ground-Floor Arched Red-Brick Piers & White-Granite Arch Trim along SSW (-v) & WSW (-u) Colonnade!
    # SSW (-v) bays: left 2 arched bays (u=-17.65..-11.2), center wide entrance bay (u=-11.2..-3.4), right 4 bays
    ssw_piers = [-17.35, -14.30, -11.30, -3.20, +0.80, +4.90, +9.00, +13.10, +17.35]
    for pu in ssw_piers:
        add_box_uv(bm, uv_layer, pu - 0.34, pu + 0.34, v0, v0 + 0.62, 0.18, z_f1, "RED_BRICK_MINNAN")
    # Arched white-granite spandrel lintels between red-brick piers!
    for i in range(len(ssw_piers) - 1):
        pa, pb = ssw_piers[i] + 0.34, ssw_piers[i + 1] - 0.34
        if i == 2:
            continue  # Wide main entrance canopy bay!
        add_box_uv(bm, uv_layer, pa, pb, v0, v0 + 0.58, z_f1 - 0.55, z_f1, "RED_BRICK_MINNAN", skip_bot=False)
        if lod == 0:
            # White granite semicircular arch-trim haunches & band (matching photo 04_东苑餐厅_01!)
            add_box_uv(bm, uv_layer, pa - 0.06, pb + 0.06, v0 - 0.06, v0 + 0.08, z_f1 - 0.42, z_f1 - 0.14,
                       "GRANITE_WHITE", skip_bot=False)
            add_box_uv(bm, uv_layer, pa, pa + 0.42, v0 - 0.06, v0 + 0.52, z_f1 - 0.92, z_f1 - 0.42,
                       "GRANITE_WHITE", skip_bot=False)
            add_box_uv(bm, uv_layer, pb - 0.42, pb, v0 - 0.06, v0 + 0.52, z_f1 - 0.92, z_f1 - 0.42,
                       "GRANITE_WHITE", skip_bot=False)

    # WSW (-u) street end arched colonnade piers (4 bays)
    wsw_piers = [-7.20, -3.60, 0.00, +3.60, +7.20]
    for pv in wsw_piers:
        add_box_uv(bm, uv_layer, u0, u0 + 0.62, pv - 0.34, pv + 0.34, 0.18, z_f1, "RED_BRICK_MINNAN")
    for i in range(len(wsw_piers) - 1):
        pa, pb = wsw_piers[i] + 0.34, wsw_piers[i + 1] - 0.34
        add_box_uv(bm, uv_layer, u0, u0 + 0.58, pa, pb, z_f1 - 0.55, z_f1, "RED_BRICK_MINNAN", skip_bot=False)
        if lod == 0:
            add_box_uv(bm, uv_layer, u0 - 0.06, u0 + 0.08, pa - 0.06, pb + 0.06, z_f1 - 0.42, z_f1 - 0.14,
                       "GRANITE_WHITE", skip_bot=False)
            add_box_uv(bm, uv_layer, u0 - 0.06, u0 + 0.52, pa, pa + 0.42, z_f1 - 0.92, z_f1 - 0.42,
                       "GRANITE_WHITE", skip_bot=False)
            add_box_uv(bm, uv_layer, u0 - 0.06, u0 + 0.52, pb - 0.42, pb, z_f1 - 0.92, z_f1 - 0.42,
                       "GRANITE_WHITE", skip_bot=False)

    # 3. Crisp Projecting White Entrance Canopy + Bold Crimson "东苑餐厅" Signage + Glazed Double Doors!
    # Main entrance bay centered at u = -7.25m on SSW (-v) front, canopy projects cleanly to v0 - 0.25 (inside poly_cs2!)
    eu = -7.25
    add_box_uv(bm, uv_layer, eu - 3.75, eu + 3.75, v0 - 0.28, v0 + col_d, 3.45, 4.12,
               "CONCRETE_PALE", skip_bot=False)
    # Recessed warm-white entrance wall & bold crimson "东苑餐厅" sign directly under canopy (photo 04_东苑餐厅_01!)
    add_sign_board(bm, uv_layer, "S", eu, v0 + col_d, 2.55, 3.42, 5.40, 0.18,
                   "SIGN_DONGYUAN", frame_key="CONCRETE_PALE")
    # Also mount a crisp outward street-facing "东苑餐厅" plaque on the WSW (-u) corner canopy fascia so it reads from the tennis-court road too!
    add_box_uv(bm, uv_layer, u0 - 0.24, u0 + 0.40, -3.4, +3.4, 3.45, 4.18, "CONCRETE_PALE", skip_bot=False)
    add_sign_board(bm, uv_layer, "W", u0 - 0.24, 0.0, 3.48, 4.16, 4.80, 0.06,
                   "SIGN_DONGYUAN", frame_key="CONCRETE_PALE")
    # Stainless-framed glazed double entrance doors under canopy
    add_quad_uv(bm, uv_layer, (eu - 2.6, v0 + col_d - 0.04, 0.18), (eu + 2.6, v0 + col_d - 0.04, 0.18),
                (eu + 2.6, v0 + col_d - 0.04, 2.50), (eu - 2.6, v0 + col_d - 0.04, 2.50),
                "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
    if lod == 0:
        add_win_quad(bmw, uvw, (eu - 2.5, v0 + col_d - 0.09, 0.22), (eu + 2.5, v0 + col_d - 0.09, 0.22),
                     (eu + 2.5, v0 + col_d - 0.09, 2.44), (eu - 2.5, v0 + col_d - 0.09, 2.44),
                     expected_n=Vector((0, -1, 0)))

    # 4. Horizontal Concrete Ledges + Wide Rhythmic 2F & 3F Multi-Pane Dining Windows (_Win, photo 04_东苑餐厅_02!)
    for z_l in (z_f1, z_f2, z_f3):
        add_box_uv(bm, uv_layer, u0 - 0.10, u1 + 0.10, v0 - 0.10, v1 + 0.10, z_l - 0.18, z_l + 0.06,
                   "CONCRETE_PALE", top_key="ROOF_DONGYUAN_WARM" if z_l == z_f3 else "CONCRETE_PALE",
                   skip_bot=False)

    if lod == 0:
        # 1F recessed dining windows behind colonnade
        for bu in (+2.8, +6.9, +11.0, +15.1):
            add_quad_uv(bm, uv_layer, (bu - 1.5, v0 + col_d - 0.03, 0.85), (bu + 1.5, v0 + col_d - 0.03, 0.85),
                        (bu + 1.5, v0 + col_d - 0.03, 3.25), (bu - 1.5, v0 + col_d - 0.03, 3.25),
                        "DARK_GLASS_FRAME", expected_n=Vector((0, -1, 0)))
            add_win_quad(bmw, uvw, (bu - 1.4, v0 + col_d - 0.07, 0.90), (bu + 1.4, v0 + col_d - 0.07, 0.90),
                         (bu + 1.4, v0 + col_d - 0.07, 3.18), (bu - 1.4, v0 + col_d - 0.07, 3.18),
                         expected_n=Vector((0, -1, 0)))
        # 2F & 3F wide horizontal multi-pane canteen windows on SSW (-v) & NNE (+v)
        for fi, zb in ((1, z_f1), (2, z_f2)):
            wz0, wz1 = zb + 0.85, zb + 2.85
            for bu in (-15.1, -9.2, -3.5, +2.2, +7.9, +13.6):
                hw_w = 2.25 if bu > -12.0 else 1.55
                for side, vy in ((-1.0, v0), (1.0, v1)):
                    en = Vector((0, side, 0))
                    yg = vy - 0.03 if side < 0 else vy + 0.03
                    yw = vy - 0.07 if side < 0 else vy + 0.07
                    if side < 0:
                        add_quad_uv(bm, uv_layer, (bu - hw_w, yg, wz0), (bu + hw_w, yg, wz0),
                                    (bu + hw_w, yg, wz1), (bu - hw_w, yg, wz1), "DARK_GLASS_FRAME", expected_n=en)
                        add_win_quad(bmw, uvw, (bu - hw_w + 0.06, yw, wz0 + 0.04), (bu + hw_w - 0.06, yw, wz0 + 0.04),
                                     (bu + hw_w - 0.06, yw, wz1 - 0.04), (bu - hw_w + 0.06, yw, wz1 - 0.04), expected_n=en)
                    else:
                        add_quad_uv(bm, uv_layer, (bu + hw_w, yg, wz0), (bu - hw_w, yg, wz0),
                                    (bu - hw_w, yg, wz1), (bu + hw_w, yg, wz1), "DARK_GLASS_FRAME", expected_n=en)
                        add_win_quad(bmw, uvw, (bu + hw_w - 0.06, yw, wz0 + 0.04), (bu - hw_w + 0.06, yw, wz0 + 0.04),
                                     (bu - hw_w + 0.06, yw, wz1 - 0.04), (bu + hw_w - 0.06, yw, wz1 - 0.04), expected_n=en)
            # WSW (-u) & ENE (+u) end wall dining windows
            for bv in (-3.6, +3.6):
                for side, ux in ((-1.0, u0), (1.0, u1)):
                    en = Vector((side, 0, 0))
                    xg = ux - 0.03 if side < 0 else ux + 0.03
                    xw = ux - 0.07 if side < 0 else ux + 0.07
                    if side < 0:
                        add_quad_uv(bm, uv_layer, (xg, bv + 2.1, wz0), (xg, bv - 2.1, wz0),
                                    (xg, bv - 2.1, wz1), (xg, bv + 2.1, wz1), "DARK_GLASS_FRAME", expected_n=en)
                        add_win_quad(bmw, uvw, (xw, bv + 2.0, wz0 + 0.04), (xw, bv - 2.0, wz0 + 0.04),
                                     (xw, bv - 2.0, wz1 - 0.04), (xw, bv + 2.0, wz1 - 0.04), expected_n=en)
                    else:
                        add_quad_uv(bm, uv_layer, (xg, bv - 2.1, wz0), (xg, bv + 2.1, wz0),
                                    (xg, bv + 2.1, wz1), (xg, bv - 2.1, wz1), "DARK_GLASS_FRAME", expected_n=en)
                        add_win_quad(bmw, uvw, (xw, bv - 2.0, wz0 + 0.04), (xw, bv + 2.0, wz0 + 0.04),
                                     (xw, bv + 2.0, wz1 - 0.04), (xw, bv - 2.0, wz1 - 0.04), expected_n=en)

    # 5. Warm Terracotta Flat Roof Deck + Crisp White Perimeter Parapet + Rooftop Exhaust Strip (crop_furong_dongyuan.png!)
    pw = 0.42
    add_box_uv(bm, uv_layer, u0, u1, v0, v0 + pw, z_f3, z_parapet, "CONCRETE_PALE")
    add_box_uv(bm, uv_layer, u0, u1, v1 - pw, v1, z_f3, z_parapet, "CONCRETE_PALE")
    add_box_uv(bm, uv_layer, u0, u0 + pw, v0 + pw, v1 - pw, z_f3, z_parapet, "CONCRETE_PALE")
    add_box_uv(bm, uv_layer, u1 - pw, u1, v0 + pw, v1 - pw, z_f3, z_parapet, "CONCRETE_PALE")
    if lod <= 1:
        # Rooftop kitchen exhaust duct & mechanical vent strip along north roof strip
        add_box_uv(bm, uv_layer, -11.0, +12.0, +3.2, +6.2, z_f3, z_f3 + 1.35, "CONCRETE_PALE",
                   top_key="ROOF_CONCRETE_DECK")
        add_box_uv(bm, uv_layer, -15.5, -12.2, +2.0, +6.2, z_f3, z_f3 + 1.65, "RED_BRICK_MINNAN",
                   top_key="ROOF_CONCRETE_DECK")


# ==============================================================================
# WORLD MERGE, INTEGRITY AUDIT, ZERO-COLLISION AUDIT, FBX EXPORT & QA RENDERS
# ==============================================================================

BUILDERS = {
    "b-156166982":  build_furong3,
    "sketch-qinye": build_qinye_canteen,
    "b-560033614":  build_furong_canteen,
    "b-154987224":  build_nanguang_canteen,
    "b-560033615":  build_dongyuan_canteen,
}


def merge_local_bmesh_into_world(dst_bm, dst_uv, src_bm, src_uv, cx: float, cy: float, ang: float):
    """Transform local (u, v, z) bmesh into campus world coords around origin (0, 0, 0)."""
    ca, sa = math.cos(ang), math.sin(ang)
    vmap = {}
    world_pts_2d = []
    for v in src_bm.verts:
        wx = cx + v.co.x * ca - v.co.y * sa
        wy = cy + v.co.x * sa + v.co.y * ca
        wz = v.co.z
        nv = dst_bm.verts.new((wx, wy, wz))
        vmap[v] = nv
        world_pts_2d.append((wx, wy))
    for f in src_bm.faces:
        nvs = [vmap[v] for v in f.verts]
        try:
            nf = dst_bm.faces.new(nvs)
        except ValueError:
            continue
        for dl, sl in zip(nf.loops, f.loops):
            dl[dst_uv].uv = sl[src_uv].uv.copy()
    return world_pts_2d


def audit_bmesh(name: str, bm, is_win: bool = False) -> dict:
    verts = len(bm.verts)
    faces = len(bm.faces)
    nan_count = 0
    oob_count = 0
    degen_count = 0
    ngon_count = 0
    xs, ys, zs = [], [], []
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        if math.isnan(x) or math.isnan(y) or math.isnan(z) or math.isinf(x) or math.isinf(y) or math.isinf(z):
            nan_count += 1
        if abs(x) > LOT_HALF_W + 0.01 or abs(y) > LOT_HALF_D + 0.01:
            oob_count += 1
        xs.append(x); ys.append(y); zs.append(z)
    for f in bm.faces:
        f.normal_update()
        if len(f.verts) not in (3, 4):
            ngon_count += 1
        if f.calc_area() < 1e-6 or f.normal.length < 0.5:
            degen_count += 1

    assert nan_count == 0, f"{name}: {nan_count} NaN/Inf vertices!"
    assert oob_count == 0, f"{name}: {oob_count} vertices outside lot bounds!"
    assert ngon_count == 0, f"{name}: {ngon_count} N-gons detected!"
    assert degen_count == 0, f"{name}: {degen_count} degenerate faces detected!"
    if not is_win:
        assert abs(min(zs)) < 1e-3, f"{name}: Z_min={min(zs):.4f} != 0.00m!"
    return {
        "verts": verts, "faces": faces,
        "x_min": round(min(xs), 2), "x_max": round(max(xs), 2),
        "y_min": round(min(ys), 2), "y_max": round(max(ys), 2),
        "z_min": round(min(zs), 3), "z_max": round(max(zs), 2),
        "nan": nan_count, "oob": oob_count, "degen": degen_count, "ngon": ngon_count,
    }


def verify_textures(asset_dir: Path) -> int:
    import numpy as np
    emis_path = asset_dir / f"{ASSET_NAME}_Emissive.png"
    assert emis_path.is_file(), f"Missing {emis_path}! Run generate_p3_t2_canteens_textures.py first."
    img = bpy.data.images.load(str(emis_path), check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    max_rgb = float(buf.reshape(-1, 4)[:, :3].max())
    assert (w, h) == (2048, 2048), f"Expected 2048x2048 Emissive, got {(w, h)}"
    assert max_rgb == 0.0, f"Emissive MUST be pure black (0,0,0), got max={max_rgb}"
    return 0


def make_material(name: str, bc_path: Path, nm_path: Path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tbc = nt.nodes.new("ShaderNodeTexImage")
    tbc.image = bpy.data.images.load(str(bc_path), check_existing=True)
    tbc.location = (-500, 220)
    nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])

    tnm = nt.nodes.new("ShaderNodeTexImage")
    tnm.image = bpy.data.images.load(str(nm_path), check_existing=True)
    tnm.image.colorspace_settings.name = "Non-Color"
    tnm.location = (-500, -120)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.72
    nmap.location = (-220, -120)
    nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.58
    return mat


def export_cs2_fbx(obj, filepath: Path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
        use_selection=True,
        object_types={"MESH"},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        use_tspace=True,
        add_leaf_bones=False,
        bake_anim=False,
        path_mode="AUTO",
    )


def write_settings_json(asset_name: str, out_dir: Path):
    settings = {
        "sharedAssets": {
            f"{asset_name}_LOD1_{s}.png": f"{asset_name}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        } | {
            f"{asset_name}_LOD2_{s}.png": f"{asset_name}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        }
    }
    (out_dir / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf8")


# ==============================================================================
# CYCLES SINGLE-SIDED BACKFACE-CULLED QA RENDERING (4 MANDATORY VIEWS)
# ==============================================================================

def render_qa_previews(bp_data: dict, objs: dict, mat):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Strict Single-Sided Backface Culling on cluster material!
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

    # 2. Temporary reflective glass preview shader on _Win (FBX already exported with 0 materials!)
    win_mat = bpy.data.materials.new("QA_Win_Preview")
    win_mat.use_nodes = True
    wnt = win_mat.node_tree
    wbsdf = wnt.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.06, 0.14, 0.24, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.08
    wbsdf.inputs["Metallic"].default_value = 0.32
    wg = wnt.nodes.new("ShaderNodeNewGeometry")
    wt = wnt.nodes.new("ShaderNodeBsdfTransparent")
    wm = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(wg.outputs["Backfacing"], wm.inputs["Fac"])
    wnt.links.new(wbsdf.outputs["BSDF"], wm.inputs[1])
    wnt.links.new(wt.outputs["BSDF"], wm.inputs[2])
    wnt.links.new(wm.outputs["Shader"], wnt.nodes["Material Output"].inputs["Surface"])
    objs["win"].data.materials.append(win_mat)

    # 3. Ground pad + subtle flat neighbor footprints (visual collision & context verification)
    qa_props = []
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(210, 10, -0.05))
    gp = bpy.context.active_object
    gm = bpy.data.materials.new("QA_Ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.44, 0.48, 0.42, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    gp.data.materials.append(gm)
    qa_props.append(gp)

    bm_nbr = bmesh.new()
    bm_wat = bmesh.new()
    bm_own = bmesh.new()
    for it in bp_data["items"]:
        pts = ensure_ccw(to_blender_poly(it["poly_cs2"]))
        if it["id"] in TARGET_IDS:
            tbm = bm_own; zp = 0.02
        elif it["kind"] == "water":
            tbm = bm_wat; zp = 0.06
        else:
            tbm = bm_nbr; zp = 0.05
        tris = geometry.tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]])
        vs = [tbm.verts.new((x, y, zp)) for x, y in pts]
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            if (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]) < 0:
                i1, i2 = i2, i1
            try:
                tbm.faces.new((vs[i0], vs[i1], vs[i2]))
            except ValueError:
                pass

    for nm, bmx, col in [
        ("QA_NeighborPads", bm_nbr, (0.33, 0.35, 0.37, 1.0)),
        ("QA_FurongLake",   bm_wat, (0.14, 0.46, 0.56, 1.0)),
        ("QA_OwnPads",      bm_own, (0.56, 0.54, 0.50, 1.0)),
    ]:
        m = bpy.data.meshes.new(nm)
        bmx.to_mesh(m); bmx.free()
        o = bpy.data.objects.new(nm, m)
        bpy.context.scene.collection.objects.link(o)
        mm = bpy.data.materials.new(nm + "_Mat")
        mm.use_nodes = True
        mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
        mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
        o.data.materials.append(mm)
        qa_props.append(o)

    # 4. Sun + Sky + Camera + Cycles
    sun_d = bpy.data.lights.new("QA_Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.angle = math.radians(1.0)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), math.radians(10), math.radians(-32))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.64, 0.80, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.92

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    def aim(loc, tgt, lens=36.0, rx=1800, ry=1080):
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam_d.type = "PERSP"
        cam_d.lens = lens
        cam_d.clip_end = 5000.0

    objs["lod0"].hide_render = False
    objs["win"].hide_render = False
    objs["lod1"].hide_render = True
    objs["lod2"].hide_render = True

    # QA 1: Full 5-Building Cluster Aerial over East/North Campus (with Furong Lake & neighbor footprints!)
    aim((-65, -245, 225), (220, 12, 6), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2c_01_cluster_aerial.png")
    bpy.ops.render.render(write_still=True)

    # QA 2: Dual-Panel Hero Close-Up of 勤业餐厅 (Left) & 芙蓉三 (Right) — crystal-clear sign, oval ring & 5-pavilion roof!
    p_qy = PREVIEW_DIR / "_tmp_qinye.png"
    p_f3 = PREVIEW_DIR / "_tmp_furong3.png"
    # Left panel: 勤业餐厅 South-Southwest hero angle showing curved steps, red-brick piers, white columns, 勤业餐厅 board, emerald ring & oval skylight!
    aim((198, 127, 23), (191, 176, 8.2), lens=28.0, rx=900, ry=1080)
    scene.render.filepath = str(p_qy)
    bpy.ops.render.render(write_still=True)
    # Right panel: 芙蓉三 oblique South-West lake-side hero angle framing ALL 5 linked emerald swallowtail Xieshan pavilions + 3F arched verandas!
    aim((82, 52, 42), (154, 134, 8.0), lens=24.0, rx=900, ry=1080)
    scene.render.filepath = str(p_f3)
    bpy.ops.render.render(write_still=True)

    # Stitch QA 2 side-by-side cleanly using numpy + Blender image (zero external deps!)
    def stitch_horizontal(left_p: Path, right_p: Path, out_p: Path):
        import numpy as np
        im_l = bpy.data.images.load(str(left_p), check_existing=False)
        im_r = bpy.data.images.load(str(right_p), check_existing=False)
        wl, hl = im_l.size; wr, hr = im_r.size
        bl = np.empty(wl * hl * 4, dtype=np.float32); im_l.pixels.foreach_get(bl)
        br = np.empty(wr * hr * 4, dtype=np.float32); im_r.pixels.foreach_get(br)
        al = bl.reshape(hl, wl, 4); ar = br.reshape(hr, wr, 4)
        sep = np.full((hl, 6, 4), (0.14, 0.14, 0.16, 1.0), dtype=np.float32)
        comb = np.concatenate([al, sep, ar], axis=1)
        ch, cw = comb.shape[0], comb.shape[1]
        out_im = bpy.data.images.new("_stitch", width=cw, height=ch, alpha=True)
        out_im.pixels.foreach_set(comb.ravel())
        out_im.filepath_raw = str(out_p)
        out_im.file_format = "PNG"
        out_im.save()
        bpy.data.images.remove(im_l); bpy.data.images.remove(im_r); bpy.data.images.remove(out_im)
        left_p.unlink(missing_ok=True); right_p.unlink(missing_ok=True)

    stitch_horizontal(p_qy, p_f3, PREVIEW_DIR / "p3t2c_02_qinye_furong3_hero.png")

    # QA 3: Dual-Panel Hero Close-Up of 芙蓉餐厅 + 东苑餐厅 (Left) & 南光餐厅 (Right)!
    p_fd = PREVIEW_DIR / "_tmp_furong_dongyuan.png"
    p_ng = PREVIEW_DIR / "_tmp_nanguang.png"
    # Left panel: WSW street oblique framing ALL of 芙蓉餐厅 (bridge, curved green planter, portal+truss, 芙蓉餐厅 sign) + 东苑餐厅 (cream upper, colonnade, 东苑餐厅 sign, warm flat roof)!
    aim((222, -74, 30), (304, -27, 7.5), lens=23.0, rx=900, ry=1080)
    scene.render.filepath = str(p_fd)
    bpy.ops.render.render(write_still=True)
    # Right panel: SSE hero close-up of 南光餐厅 (white stucco, brick wainscot, orange band, 2F fanlights, Minnan curved gable, orange pitched roof & unobstructed 南光餐厅 sign)!
    aim((214, -208, 19), (179, -142, 5.2), lens=27.0, rx=900, ry=1080)
    scene.render.filepath = str(p_ng)
    bpy.ops.render.render(write_still=True)

    stitch_horizontal(p_fd, p_ng, PREVIEW_DIR / "p3t2c_03_furong_nanguang_dongyuan_hero.png")

    # QA 4: Clean Studio Side-by-Side LOD0 (+_Win) / LOD1 / LOD2 Comparison!
    for qp in qa_props:
        qp.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=3200, location=(225, 18, -0.02))
    sf = bpy.context.active_object
    sfm = bpy.data.materials.new("QA_StudioFloor")
    sfm.use_nodes = True
    sfm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.44, 0.48, 0.42, 1.0)
    sfm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    sf.data.materials.append(sfm)

    objs["lod0"].hide_render = False
    objs["win"].hide_render = False
    objs["lod1"].hide_render = False
    objs["lod2"].hide_render = False
    # Shift horizontally by 260m for crisp close-up side-by-side LOD0 / LOD1 / LOD2 visual audit!
    objs["lod0"].location = (-260.0, 0.0, 0.0)
    objs["win"].location  = (-260.0, 0.0, 0.0)
    objs["lod1"].location = (   0.0, 0.0, 0.0)
    objs["lod2"].location = ( 260.0, 0.0, 0.0)

    aim((225, -490, 290), (225, 18, 6), lens=32.0, rx=1800, ry=1080)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2c_04_lods_comparison.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered all 4 backface-culled QA PNGs into {PREVIEW_DIR}")


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================

def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    bp_data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf8"))
    items_by_id = {it["id"]: it for it in bp_data["items"]}
    all_other = [(it["id"], it["name"], to_blender_poly(it["poly_cs2"]))
                 for it in bp_data["items"] if it["id"] not in TARGET_IDS]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    emis_max = verify_textures(OUT_DIR)
    mat = make_material(ASSET_NAME, OUT_DIR / f"{ASSET_NAME}_BaseColor.png", OUT_DIR / f"{ASSET_NAME}_Normal.png")

    bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
    bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
    bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")

    bldg_metrics = {}
    built_hulls = {}

    for tid in TARGET_IDS:
        it = items_by_id[tid]
        pts = to_blender_poly(it["poly_cs2"])
        cx, cy, L, W, ang = compute_obb_longest_edge(pts)
        builder = BUILDERS[tid]

        # LOD0 + _Win
        l_bm0 = bmesh.new(); l_uv0 = l_bm0.loops.layers.uv.new("UVMap")
        l_bmw = bmesh.new(); l_uvw = l_bmw.loops.layers.uv.new("UVMap")
        builder(l_bm0, l_uv0, l_bmw, l_uvw, lod=0)
        b0_local = audit_bmesh(f"{tid}_LOD0_local", l_bm0, is_win=False)
        wpts = merge_local_bmesh_into_world(bm0, uv0, l_bm0, l_uv0, cx, cy, ang)
        merge_local_bmesh_into_world(bmw, uvw, l_bmw, l_uvw, cx, cy, ang)
        hull = convex_hull_2d(wpts)
        built_hulls[tid] = hull
        win_cnt = len(l_bmw.faces)
        l_bm0.free(); l_bmw.free()

        # LOD1
        l_bm1 = bmesh.new(); l_uv1 = l_bm1.loops.layers.uv.new("UVMap")
        builder(l_bm1, l_uv1, None, None, lod=1)
        f1_cnt = len(l_bm1.faces)
        merge_local_bmesh_into_world(bm1, uv1, l_bm1, l_uv1, cx, cy, ang)
        l_bm1.free()

        # LOD2
        l_bm2 = bmesh.new(); l_uv2 = l_bm2.loops.layers.uv.new("UVMap")
        builder(l_bm2, l_uv2, None, None, lod=2)
        f2_cnt = len(l_bm2.faces)
        merge_local_bmesh_into_world(bm2, uv2, l_bm2, l_uv2, cx, cy, ang)
        l_bm2.free()

        # Collision audit against ALL 188 other blueprint polygons!
        # For concave Furong Canteen & Nanguang Canteen, verify EVERY built vertex lies strictly inside its own poly_cs2
        # (and check exact poly_cs2 clearance vs all 188 neighbors; for convex buildings also check exact built hull!).
        own_poly = ensure_ccw(pts)
        verts_outside_own = sum(1 for p in wpts if not pt_in_poly(p, own_poly))
        # Exact min distance from built hull (or own_poly when 100% inside own_poly) to all 188 other blueprint items
        check_poly = own_poly if verts_outside_own == 0 else hull
        min_d = 1e9
        nearest_nbr = ""
        collisions = 0
        for oid, onm, opoly in all_other:
            d = poly_dist(check_poly, opoly)
            if d < 0.0:
                collisions += 1
            if d < min_d:
                min_d = d
                nearest_nbr = f"{oid} ({onm})"

        assert collisions == 0, f"{tid} ({it['name']}) COLLISION detected against {nearest_nbr}!"
        bldg_metrics[tid] = {
            "name": it["name"],
            "center_blender": [round(cx, 2), round(cy, 2)],
            "ang_deg": round(math.degrees(ang), 2),
            "z_max": b0_local["z_max"],
            "lod0_verts": b0_local["verts"],
            "lod0_faces": b0_local["faces"],
            "win_faces": win_cnt,
            "lod1_faces": f1_cnt,
            "lod2_faces": f2_cnt,
            "verts_outside_poly_cs2": verts_outside_own,
            "collisions_vs_188": collisions,
            "nearest_neighbor": nearest_nbr,
            "min_clearance_m": round(min_d, 2),
        }
        print(
            f"[BLDG] {tid:13s} ({it['name']:4s}) | "
            f"LOD0={b0_local['verts']:4d}v/{b0_local['faces']:4d}f | _Win={win_cnt:3d}f | "
            f"LOD1={f1_cnt:4d}f | LOD2={f2_cnt:3d}f | Zmax={b0_local['z_max']:5.2f}m | "
            f"out_own={verts_outside_own} | clr={min_d:.2f}m -> {nearest_nbr}"
        )

    # Also verify pairwise 0 collisions among our own 5 built meshes!
    own_collisions = 0
    for i, a in enumerate(TARGET_IDS):
        for b in TARGET_IDS[i + 1:]:
            pa = ensure_ccw(to_blender_poly(items_by_id[a]["poly_cs2"])) if bldg_metrics[a]["verts_outside_poly_cs2"] == 0 else built_hulls[a]
            pb = ensure_ccw(to_blender_poly(items_by_id[b]["poly_cs2"])) if bldg_metrics[b]["verts_outside_poly_cs2"] == 0 else built_hulls[b]
            if poly_dist(pa, pb) < 0.0:
                own_collisions += 1
    assert own_collisions == 0, f"Internal cluster collision detected: {own_collisions}"

    # Full Cluster Audits
    m0 = audit_bmesh(ASSET_NAME, bm0, is_win=False)
    mw = audit_bmesh(f"{ASSET_NAME}_Win", bmw, is_win=True)
    m1 = audit_bmesh(f"{ASSET_NAME}_LOD1", bm1, is_win=False)
    m2 = audit_bmesh(f"{ASSET_NAME}_LOD2", bm2, is_win=False)

    lod1_pct = m1["faces"] / max(m0["faces"], 1) * 100.0
    lod2_pct = m2["faces"] / max(m0["faces"], 1) * 100.0
    assert m0["verts"] < 45000, f"LOD0 verts={m0['verts']} exceeds 45,000 cap!"
    assert lod1_pct < 45.0, f"LOD1 faces={m1['faces']} ({lod1_pct:.1f}%) exceeds 45% cap!"
    assert m2["faces"] < 1400, f"LOD2 faces={m2['faces']} exceeds 1,400 cap!"

    def make_obj(obj_name: str, bm_src, material=None):
        mesh = bpy.data.meshes.new(obj_name + "_Mesh")
        bm_src.to_mesh(mesh)
        bm_src.free()
        obj = bpy.data.objects.new(obj_name, mesh)
        obj.location = (0.0, 0.0, 0.0)
        if material is not None:
            obj.data.materials.append(material)
        bpy.context.scene.collection.objects.link(obj)
        return obj

    o0 = make_obj(ASSET_NAME, bm0, mat)
    ow = make_obj(f"{ASSET_NAME}_Win", bmw, None)
    o1 = make_obj(f"{ASSET_NAME}_LOD1", bm1, mat)
    o2 = make_obj(f"{ASSET_NAME}_LOD2", bm2, mat)

    assert len(o0.data.materials) == 1 and o0.data.materials[0].name == ASSET_NAME
    assert len(ow.data.materials) == 0, "_Win MUST have strictly 0 materials!"
    assert len(o1.data.materials) == 1 and o1.data.materials[0].name == ASSET_NAME
    assert len(o2.data.materials) == 1 and o2.data.materials[0].name == ASSET_NAME

    # Export all 4 CS2 FBX files + settings.json at origin (0, 0, 0)
    export_cs2_fbx(o0, OUT_DIR / f"{ASSET_NAME}.fbx")
    export_cs2_fbx(ow, OUT_DIR / f"{ASSET_NAME}_Win.fbx")
    export_cs2_fbx(o1, OUT_DIR / f"{ASSET_NAME}_LOD1.fbx")
    export_cs2_fbx(o2, OUT_DIR / f"{ASSET_NAME}_LOD2.fbx")
    write_settings_json(ASSET_NAME, OUT_DIR)

    # Save clean origin-centered Master .blend BEFORE QA overrides!
    o1.hide_viewport = True; o1.hide_render = True
    o2.hide_viewport = True; o2.hide_render = True
    blend_out = BLEND_DIR / f"{ASSET_NAME}_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[SAVED] {blend_out}")

    summary = {
        "asset": ASSET_NAME,
        "buildings": bldg_metrics,
        "cluster_lod0": m0,
        "cluster_win": {"verts": mw["verts"], "faces": mw["faces"], "materials": len(ow.data.materials)},
        "cluster_lod1": {"verts": m1["verts"], "faces": m1["faces"], "pct_of_lod0": round(lod1_pct, 1), "materials": len(o1.data.materials)},
        "cluster_lod2": {"verts": m2["verts"], "faces": m2["faces"], "pct_of_lod0": round(lod2_pct, 1), "materials": len(o2.data.materials)},
        "emis_max": emis_max,
        "own_collisions": own_collisions,
    }
    print("=== METRICS_JSON_BEGIN ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("=== METRICS_JSON_END ===")

    # Render all 4 Cycles Single-Sided Backface-Culled QA PNGs
    render_qa_previews(bp_data, {"lod0": o0, "win": ow, "lod1": o1, "lod2": o2}, mat)


if __name__ == "__main__":
    main()
