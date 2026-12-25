"""
Xiamen University (CS2) — Phase 3 Tier 2 North Guoguang & Science Cluster
=========================================================================
Builds `XMUTier2NorthGuoguang`, a single campus-origin-centered ((0,0,0), Z_min=0.00m)
CS2 v1.7.0f1 Static Object cluster recreating all 6 North District Tier 2 buildings
from `01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json`:
  1. b-459839527 — 国光一号楼 (75.0x20.6m, 4-pt)
  2. b-459839526 — 国光二号楼 (77.1x19.9m, 4-pt)
  3. b-459839525 — 国光三号楼 (73.0x18.7m, 7-pt)
  4. b-560033661 — 克立楼     (50.4x30.8m, 12-pt)
  5. b-560033662 — 建文楼     (49.3x27.1m, 8-pt)
  6. b-560035879 — 科学楼     (51.2x49.2m, 10-pt U/C-plan)

Exports (to 04_ProjectFiles/XMUTier2NorthGuoguang/):
  - XMUTier2NorthGuoguang.fbx      (LOD0 single mesh, <45k verts, 1 material)
  - XMUTier2NorthGuoguang_Win.fbx  (ZERO materials, native CS2 parallax windows)
  - XMUTier2NorthGuoguang_LOD1.fbx (<45% LOD0 faces, 1 material)
  - XMUTier2NorthGuoguang_LOD2.fbx (<1200 faces, 1 material)
  - settings.json                  (10 sharedAssets entries for LOD1/LOD2)

Saves Master .blend & 4 Cycles Backface-Culled QA Previews to:
  - 02_Blender_Models/P3_Tier2_NorthGuoguang/XMUTier2NorthGuoguang_Master.blend
  - 02_Blender_Models/P3_Tier2_NorthGuoguang/previews/p3t2g_01..04_*.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p3_t2_north.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry

ASSET_NAME = "XMUTier2NorthGuoguang"

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P3_Tier2_NorthGuoguang"
PREVIEW_DIR = BLEND_DIR / "previews"
OUT_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME

LOT_HALF_W = 416.0
LOT_HALF_D = 368.0

TARGET_IDS = [
    "b-459839527",  # 国光一号楼
    "b-459839526",  # 国光二号楼
    "b-459839525",  # 国光三号楼
    "b-560033661",  # 克立楼
    "b-560033662",  # 建文楼
    "b-560035879",  # 科学楼
]

# ==============================================================================
# UV ATLAS REGIONS (matching generate_p3_t2_north_textures.py with safe padding)
# Image py=0..2048 -> Blender v = 1.0 - py/2048.0
# ==============================================================================
UV = {
    # Row 0 (v: 0.75..1.00)
    "GRANITE_ASHLAR_GRID":     (0.006, 0.756, 0.244, 0.994),
    "KELI_RIBBED_GRANITE":     (0.256, 0.756, 0.494, 0.994),
    "ROOF_TERRACOTTA_TILE":    (0.506, 0.756, 0.744, 0.994),
    "MINNAN_RED_BRICK":        (0.756, 0.756, 0.994, 0.994),
    # Row 1 (v: 0.50..0.75) — HERO PLAQUES & RELIEFS
    "JIANWEN_ARCH_RELIEF":     (0.004, 0.504, 0.496, 0.746),
    "PLAQUE_KELI_VERT":        (0.504, 0.504, 0.621, 0.746),
    "PLAQUE_JIANWEN_VERT":     (0.629, 0.504, 0.746, 0.746),
    "PLAQUE_KELI_CONF":        (0.754, 0.629, 0.996, 0.746),
    "KELI_DENTIL_BAND":        (0.754, 0.504, 0.996, 0.621),
    # Row 2 (v: 0.25..0.50)
    "ROOF_FLAT_TERRA":         (0.006, 0.256, 0.244, 0.494),
    "CREAM_STUCCO_CLEAN":      (0.256, 0.256, 0.494, 0.494),
    "GRANITE_PLINTH_DARK":     (0.506, 0.256, 0.744, 0.494),
    "CRIMSON_SHUTTER_TRIM":    (0.756, 0.256, 0.994, 0.494),
    # Row 3 (v: 0.00..0.25)
    "GLASS_CURTAIN_BACK":      (0.006, 0.006, 0.244, 0.244),
    "SHADOW_LOBBY_RECESS":     (0.256, 0.006, 0.494, 0.244),
    "JIANWEN_ARCH_BAY_INFILL": (0.506, 0.006, 0.744, 0.244),
    "DARK_METAL_COPING":       (0.756, 0.006, 0.994, 0.244),
}


# ==============================================================================
# 2D BLUEPRINT MATH, OBB EXTRACTION & ZERO-COLLISION AUDIT
# ==============================================================================

def to_blender_poly(poly_cs2: list[list[float]]) -> list[tuple[float, float]]:
    return [(float(p[0]), -float(p[1])) for p in poly_cs2]


def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def compute_local_frame(pts: list[tuple[float, float]]) -> dict:
    """Extract dominant-edge local OBB frame (cx, cy, L, W, ang, loc_pts) with ang in (-pi/2, +pi/2]."""
    best_len, ang = -1.0, 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        el = math.hypot(x2 - x1, y2 - y1)
        if el > best_len:
            best_len = el
            ang = math.atan2(y2 - y1, x2 - x1)
    while ang <= -math.pi * 0.5:
        ang += math.pi
    while ang > math.pi * 0.5:
        ang -= math.pi
    ca, sa = math.cos(-ang), math.sin(-ang)
    uv = [(x * ca - y * sa, x * sa + y * ca) for x, y in pts]
    u0, u1 = min(p[0] for p in uv), max(p[0] for p in uv)
    v0, v1 = min(p[1] for p in uv), max(p[1] for p in uv)
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    c2, s2 = math.cos(ang), math.sin(ang)
    cx = uc * c2 - vc * s2
    cy = uc * s2 + vc * c2
    loc_pts = [(u - uc, v - vc) for u, v in uv]
    if signed_area_2d(loc_pts) < 0:
        loc_pts.reverse()
    return {
        "cx": cx, "cy": cy, "L": u1 - u0, "W": v1 - v0,
        "ang": ang, "loc_pts": loc_pts, "world_pts": pts,
    }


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
    for i in range(len(p1)):
        for j in range(len(p2)):
            if seg_intersect(p1[i], p1[(i + 1) % len(p1)], p2[j], p2[(j + 1) % len(p2)]):
                return True
    return False


def poly_dist(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    if poly_intersect(p1, p2):
        return -1.0
    def pt_seg_d(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
    md = 1e9
    for p in p1:
        for j in range(len(p2)):
            md = min(md, pt_seg_d(p, p2[j], p2[(j + 1) % len(p2)]))
    for p in p2:
        for i in range(len(p1)):
            md = min(md, pt_seg_d(p, p1[i], p1[(i + 1) % len(p1)]))
    return md


def convex_hull_2d(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in pts))
    if len(pts) <= 2:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


# ==============================================================================
# LOW-LEVEL ANALYTICALLY OUTWARD CCW GEOMETRY PRIMITIVES
# ==============================================================================

def map_face_uv(face, uv_layer, key: str, explicit_uvs=None, tile_m: float | None = None):
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    if explicit_uvs is not None:
        for loop, (fu, fv) in zip(face.loops, explicit_uvs):
            fu_c = max(0.0, min(1.0, fu))
            fv_c = max(0.0, min(1.0, fv))
            loop[uv_layer].uv = (u0 + fu_c * du, v0 + fv_c * dv)
        return

    n = face.normal
    verts = [l.vert.co for l in face.loops]
    if abs(n.z) > 0.72:
        xs = [p.x for p in verts]
        ys = [p.y for p in verts]
        mnx, mxx = min(xs), max(xs)
        mny, mxy = min(ys), max(ys)
        rx = max(mxx - mnx, 0.01)
        ry = max(mxy - mny, 0.01)
        for l in face.loops:
            fu = (l.vert.co.x - mnx) / rx
            fv = (l.vert.co.y - mny) / ry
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
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)


def add_quad_oriented(bm, uv_layer, p0, p1, p2, p3, desired_n: Vector, key: str, explicit_uvs=None):
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        return None
    if n.dot(desired_n) < 0:
        p0, p1, p2, p3 = p0, p3, p2, p1
        if explicit_uvs is not None:
            explicit_uvs = [explicit_uvs[0], explicit_uvs[3], explicit_uvs[2], explicit_uvs[1]]
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, key, explicit_uvs=explicit_uvs)
    return f


def add_tri_oriented(bm, uv_layer, p0, p1, p2, desired_n: Vector, key: str, explicit_uvs=None):
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        return None
    if n.dot(desired_n) < 0:
        p1, p2 = p2, p1
        if explicit_uvs is not None:
            explicit_uvs = [explicit_uvs[0], explicit_uvs[2], explicit_uvs[1]]
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, key, explicit_uvs=explicit_uvs)
    return f


def add_box(bm, uv_layer, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
            wall_key: str, top_key: str | None = None, bot_key: str | None = None,
            skip_top: bool = False, skip_bot: bool = True,
            wall_keys_senw: tuple[str, str, str, str] | None = None):
    """Axis-aligned local box with strictly outward CCW faces (S=-Y, E=+X, N=+Y, W=-X)."""
    if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    top_key = top_key or wall_key
    bot_key = bot_key or wall_key
    ks = wall_keys_senw if wall_keys_senw else (wall_key, wall_key, wall_key, wall_key)
    b = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
         bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0))]
    t = [bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
         bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1))]
    for (ia, ib), wk in zip(((0, 1), (1, 2), (2, 3), (3, 0)), ks):
        f = bm.faces.new((b[ia], b[ib], t[ib], t[ia]))
        f.normal_update()
        map_face_uv(f, uv_layer, wk)
    if not skip_top:
        ft = bm.faces.new((t[0], t[1], t[2], t[3]))
        ft.normal_update()
        map_face_uv(ft, uv_layer, top_key)
    if not skip_bot:
        fb = bm.faces.new((b[3], b[2], b[1], b[0]))
        fb.normal_update()
        map_face_uv(fb, uv_layer, bot_key)


def add_prism(bm, uv_layer, poly: list[tuple[float, float]], z0: float, z1: float,
              wall_key: str, top_key: str, skip_top: bool = False,
              add_bot: bool = False, bot_key: str | None = None):
    """Extrude ANY convex or concave 2D polygon with exact tessellate_polygon caps & outward CCW normals."""
    pts = list(poly)
    if signed_area_2d(pts) < 0:
        pts.reverse()
    n = len(pts)
    bv = [bm.verts.new((x, y, z0)) for x, y in pts]
    tv = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(n):
        j = (i + 1) % n
        if math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]) < 1e-4:
            continue
        f = bm.faces.new((bv[i], bv[j], tv[j], tv[i]))
        f.normal_update()
        map_face_uv(f, uv_layer, wall_key)

    loop2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop2d])
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mnx, mxx = min(xs), max(xs)
    mny, mxy = min(ys), max(ys)
    rx, ry = max(mxx - mnx, 0.01), max(mxy - mny, 0.01)

    if not skip_top:
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cz) < 1e-6:
                continue
            if cz < 0:
                i1, i2 = i2, i1
            f = bm.faces.new((tv[i0], tv[i1], tv[i2]))
            f.normal_update()
            uvs = [((pts[idx][0] - mnx) / rx, (pts[idx][1] - mny) / ry) for idx in (i0, i1, i2)]
            map_face_uv(f, uv_layer, top_key, explicit_uvs=uvs)

    if add_bot:
        bk = bot_key or wall_key
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cz) < 1e-6:
                continue
            if cz > 0:
                i1, i2 = i2, i1
            f = bm.faces.new((bv[i0], bv[i1], bv[i2]))
            f.normal_update()
            uvs = [((pts[idx][0] - mnx) / rx, (pts[idx][1] - mny) / ry) for idx in (i0, i1, i2)]
            map_face_uv(f, uv_layer, bk, explicit_uvs=uvs)


def add_gable_roof(bm, uv_layer, x0: float, x1: float, y0: float, y1: float,
                   z_eave: float, z_ridge: float, roof_key: str = "ROOF_TERRACOTTA_TILE",
                   gable_key: str = "CREAM_STUCCO_CLEAN", ridge_along_x: bool = True,
                   add_soffit: bool = True, soffit_key: str = "CREAM_STUCCO_CLEAN",
                   segs: int = 1):
    """Outward CCW pitched gable roof with tile ribs running perpendicular to ridge (down slope!)."""
    segs = max(1, segs)
    if ridge_along_x:
        ym = 0.5 * (y0 + y1)
        dx = (x1 - x0) / segs
        for s in range(segs):
            sx0 = x0 + s * dx
            sx1 = x0 + (s + 1) * dx
            # South slope (facing -Y, +Z): u along X (tile ribs!), v along slope (eave->ridge)
            add_quad_oriented(bm, uv_layer,
                              (sx0, y0, z_eave), (sx1, y0, z_eave), (sx1, ym, z_ridge), (sx0, ym, z_ridge),
                              Vector((0, -1, 1)), roof_key,
                              explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            # North slope (facing +Y, +Z)
            add_quad_oriented(bm, uv_layer,
                              (sx1, y1, z_eave), (sx0, y1, z_eave), (sx0, ym, z_ridge), (sx1, ym, z_ridge),
                              Vector((0, 1, 1)), roof_key,
                              explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # West & East gable triangles
        add_tri_oriented(bm, uv_layer, (x0, y1, z_eave), (x0, y0, z_eave), (x0, ym, z_ridge), Vector((-1, 0, 0)), gable_key)
        add_tri_oriented(bm, uv_layer, (x1, y0, z_eave), (x1, y1, z_eave), (x1, ym, z_ridge), Vector((1, 0, 0)), gable_key)
    else:
        xm = 0.5 * (x0 + x1)
        dy = (y1 - y0) / segs
        for s in range(segs):
            sy0 = y0 + s * dy
            sy1 = y0 + (s + 1) * dy
            add_quad_oriented(bm, uv_layer,
                              (x0, sy1, z_eave), (x0, sy0, z_eave), (xm, sy0, z_ridge), (xm, sy1, z_ridge),
                              Vector((-1, 0, 1)), roof_key,
                              explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            add_quad_oriented(bm, uv_layer,
                              (x1, sy0, z_eave), (x1, sy1, z_eave), (xm, sy1, z_ridge), (xm, sy0, z_ridge),
                              Vector((1, 0, 1)), roof_key,
                              explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        add_tri_oriented(bm, uv_layer, (x0, y0, z_eave), (x1, y0, z_eave), (xm, y0, z_ridge), Vector((0, -1, 0)), gable_key)
        add_tri_oriented(bm, uv_layer, (x1, y1, z_eave), (x0, y1, z_eave), (xm, y1, z_ridge), Vector((0, 1, 0)), gable_key)
    if add_soffit:
        add_quad_oriented(bm, uv_layer,
                          (x0, y1, z_eave), (x1, y1, z_eave), (x1, y0, z_eave), (x0, y0, z_eave),
                          Vector((0, 0, -1)), soffit_key)


def add_hip_roof(bm, uv_layer, x0: float, x1: float, y0: float, y1: float,
                 z_eave: float, z_ridge: float, roof_key: str = "ROOF_TERRACOTTA_TILE",
                 soffit_key: str = "CREAM_STUCCO_CLEAN"):
    """Outward CCW hipped terracotta roof with barrel tiles running cleanly down every slope."""
    dx, dy = x1 - x0, y1 - y0
    xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    if dx >= dy:
        inset = min(0.45 * dy, 0.35 * dx)
        rx0, rx1 = x0 + inset, x1 - inset
        # South & North trapezoid slopes
        add_quad_oriented(bm, uv_layer,
                          (x0, y0, z_eave), (x1, y0, z_eave), (rx1, ym, z_ridge), (rx0, ym, z_ridge),
                          Vector((0, -1, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.85, 1), (0.15, 1)])
        add_quad_oriented(bm, uv_layer,
                          (x1, y1, z_eave), (x0, y1, z_eave), (rx0, ym, z_ridge), (rx1, ym, z_ridge),
                          Vector((0, 1, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.85, 1), (0.15, 1)])
        # West & East triangle hips
        add_tri_oriented(bm, uv_layer, (x0, y1, z_eave), (x0, y0, z_eave), (rx0, ym, z_ridge),
                         Vector((-1, 0, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.5, 1)])
        add_tri_oriented(bm, uv_layer, (x1, y0, z_eave), (x1, y1, z_eave), (rx1, ym, z_ridge),
                         Vector((1, 0, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.5, 1)])
    else:
        inset = min(0.45 * dx, 0.35 * dy)
        ry0, ry1 = y0 + inset, y1 - inset
        add_quad_oriented(bm, uv_layer,
                          (x0, y1, z_eave), (x0, y0, z_eave), (xm, ry0, z_ridge), (xm, ry1, z_ridge),
                          Vector((-1, 0, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.85, 1), (0.15, 1)])
        add_quad_oriented(bm, uv_layer,
                          (x1, y0, z_eave), (x1, y1, z_eave), (xm, ry1, z_ridge), (xm, ry0, z_ridge),
                          Vector((1, 0, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.85, 1), (0.15, 1)])
        add_tri_oriented(bm, uv_layer, (x0, y0, z_eave), (x1, y0, z_eave), (xm, ry0, z_ridge),
                         Vector((0, -1, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.5, 1)])
        add_tri_oriented(bm, uv_layer, (x1, y1, z_eave), (x0, y1, z_eave), (xm, ry1, z_ridge),
                         Vector((0, 1, 1)), roof_key, explicit_uvs=[(0, 0), (1, 0), (0.5, 1)])
    add_quad_oriented(bm, uv_layer,
                      (x0, y1, z_eave), (x1, y1, z_eave), (x1, y0, z_eave), (x0, y0, z_eave),
                      Vector((0, 0, -1)), soffit_key)


def add_win_quad(bm_w, uv_w, p0, p1, p2, p3, desired_n: Vector):
    """Add an outward-facing native CS2 _Win parallax quad (0..1 UV, ZERO materials!)."""
    if bm_w is None:
        return
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        return
    if n.dot(desired_n) < 0:
        p0, p1, p2, p3 = p0, p3, p2, p1
    vs = [bm_w.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm_w.faces.new(vs)
    f.normal_update()
    for l, uv_c in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        l[uv_w].uv = uv_c


def add_win_rect_y(bm_w, uv_w, x0: float, x1: float, y: float, z0: float, z1: float, ny: float):
    """Helper for South (ny=-1) or North (ny=+1) _Win quad."""
    if ny < 0:
        add_win_quad(bm_w, uv_w, (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), Vector((0, -1, 0)))
    else:
        add_win_quad(bm_w, uv_w, (x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), Vector((0, 1, 0)))


def add_win_rect_x(bm_w, uv_w, x: float, y0: float, y1: float, z0: float, z1: float, nx: float):
    """Helper for West (nx=-1) or East (nx=+1) _Win quad."""
    if nx < 0:
        add_win_quad(bm_w, uv_w, (x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1), Vector((-1, 0, 0)))
    else:
        add_win_quad(bm_w, uv_w, (x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1), Vector((1, 0, 0)))


def add_stepped_gable_blade(bm, uv_layer, xc: float, y0: float, y1: float,
                            z_eave: float, z_ridge: float, thickness: float = 0.42,
                            rise_above: float = 0.62, lod: int = 0):
    """
    Signature Guoguang white-stone transverse stepped gable firewall (马头墙 / 阶梯山墙)
    projecting cleanly above the orange-red terracotta pitched roof!
    """
    ht = thickness * 0.5
    ym = 0.5 * (y0 + y1)
    hw = 0.5 * (y1 - y0)
    if lod >= 2:
        # Compact triangular blade for LOD2
        add_box(bm, uv_layer, xc - ht, xc + ht, y0 + 0.35, y1 - 0.35, z_eave, z_ridge + rise_above * 0.7,
                "CREAM_STUCCO_CLEAN", "DARK_METAL_COPING", skip_bot=True)
        return
    if lod == 1:
        # 2-tier clean stepped masonry gable for LOD1
        for frac, z_top in ((0.96, z_eave + (z_ridge - z_eave) * 0.55 + rise_above * 0.75),
                            (0.46, z_ridge + rise_above)):
            add_box(bm, uv_layer, xc - ht, xc + ht, ym - hw * frac, ym + hw * frac,
                    z_eave - 0.15, z_top, "CREAM_STUCCO_CLEAN", "ROOF_TERRACOTTA_TILE", skip_bot=True)
        return
    # LOD0: 3 crisp stepped tiers + terracotta coping caps matching real Guoguang gables!
    tiers = [
        (0.98, z_eave + (z_ridge - z_eave) * 0.38 + rise_above * 0.75),
        (0.66, z_eave + (z_ridge - z_eave) * 0.72 + rise_above * 0.85),
        (0.32, z_ridge + rise_above),
    ]
    z_prev = z_eave - 0.20
    for frac, z_top in tiers:
        add_box(bm, uv_layer, xc - ht, xc + ht, ym - hw * frac, ym + hw * frac,
                z_prev, z_top, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=True)
        # Subtle warm terracotta / stone coping cap lip
        add_box(bm, uv_layer, xc - ht - 0.08, xc + ht + 0.08, ym - hw * frac - 0.06, ym + hw * frac + 0.06,
                z_top, z_top + 0.14, "ROOF_TERRACOTTA_TILE", "ROOF_TERRACOTTA_TILE", skip_bot=False)
        z_prev = z_top - 0.35


# ==============================================================================
# BUILDING 1–3: GUOGUANG HALLS 1, 2, 3 (国光一号 / 二号 / 三号楼)
# ==============================================================================

def build_guoguang_hall(bm, uv, bmw, uvw, frame: dict, hall_idx: int, lod: int):
    """
    Historic 3-story Jiageng long academic/residential hall:
      - Wall core inset 0.45m inside exact poly_cs2 so 0.45m overhanging eaves sit
        strictly inside the official blueprint polygon (ZERO collisions guaranteed!)
      - Continuous warm orange-red cylindrical terracotta pitched roof
      - 7 rhythmic projecting white-stone transverse stepped gables (2 end + 5 interior)
      - 3-story pale granite piers, warm red-brick veranda spandrels, crimson window trims,
        central South portico hood, and full _Win parallax glazing!
    """
    L, W = frame["L"], frame["W"]
    # Exact safe wall core (inset 0.48m from OBB/footprint boundary -> eaves land inside poly_cs2!)
    wx0, wx1 = -0.5 * L + 0.55, 0.5 * L - 0.55
    wy0, wy1 = -0.5 * W + 0.55, 0.5 * W - 0.55
    ex0, ex1 = -0.5 * L + 0.08, 0.5 * L - 0.08
    ey0, ey1 = -0.5 * W + 0.08, 0.5 * W - 0.08

    # Subtle authentic height variation across Guoguang 1, 2, 3
    z_plinth = 1.05
    z_eave = 10.25 if hall_idx == 1 else (10.05 if hall_idx == 2 else 9.85)
    z_ridge = 13.80 if hall_idx == 1 else (13.60 if hall_idx == 2 else 13.40)

    # Guoguang 3 (7-pt polygon): include subtle exact ground plinth prism following 7-pt boundary
    if lod == 2:
        add_box(bm, uv, wx0, wx1, wy0, wy1, 0.0, z_eave, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN", skip_top=True)
        add_gable_roof(bm, uv, ex0, ex1, ey0, ey1, z_eave, z_ridge, "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN", segs=6)
        # 5 key stepped gable ribs visible from orbit!
        for k in range(5):
            xc = wx0 + (wx1 - wx0) * (k / 4.0)
            add_stepped_gable_blade(bm, uv, xc, ey0, ey1, z_eave, z_ridge, thickness=0.45, rise_above=0.58, lod=2)
        return

    # Plinth (dark granite foundation)
    if hall_idx == 3:
        # Follow exact 7-pt blueprint polygon inset slightly for Guoguang 3 base!
        pts7 = [(p[0] * 0.992, p[1] * 0.985) for p in frame["loc_pts"]]
        add_prism(bm, uv, pts7, 0.0, z_plinth, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    else:
        add_box(bm, uv, wx0 - 0.12, wx1 + 0.12, wy0 - 0.12, wy1 + 0.12, 0.0, z_plinth,
                "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")

    # Main 3-story pale granite body
    add_box(bm, uv, wx0, wx1, wy0, wy1, z_plinth, z_eave, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN", skip_top=True)

    # Horizontal floor slab stringcourse bands & eave cornice
    story_h = (z_eave - z_plinth) / 3.0
    for s in range(1, 4):
        zs = z_plinth + s * story_h
        b_out = 0.20 if s == 3 else 0.12
        bh = 0.28 if s == 3 else 0.20
        add_box(bm, uv, wx0 - b_out, wx1 + b_out, wy0 - b_out, wy1 + b_out, zs - bh, zs,
                "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)

    # Continuous orange-red cylindrical terracotta pitched gable roof (6 fine-tiled bay pitches!)
    add_gable_roof(bm, uv, ex0, ex1, ey0, ey1, z_eave, z_ridge, "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN", segs=6)
    # Pale stone ridge cap beam
    add_box(bm, uv, ex0, ex1, -0.22, 0.22, z_ridge - 0.05, z_ridge + 0.20,
            "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=True)

    # 7 Rhythmic Projecting White-Stone Transverse Stepped Gable Firewalls (2 end + 5 interior = 6 bays!)
    n_bays_major = 6
    for k in range(n_bays_major + 1):
        xc = wx0 + (wx1 - wx0) * (k / n_bays_major)
        thk = 0.48 if (k == 0 or k == n_bays_major) else 0.38
        add_stepped_gable_blade(bm, uv, xc, ey0 + 0.08, ey1 - 0.08, z_eave, z_ridge,
                                thickness=thk, rise_above=0.65, lod=lod)

    # Central South entrance portico canopy & granite steps (stays within wy0 - 0.42 <= ey0!)
    p_w = 5.4
    add_box(bm, uv, -p_w, p_w, wy0 - 0.40, wy0 + 0.05, 0.0, z_plinth, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    add_box(bm, uv, -p_w, p_w, wy0 - 0.42, wy0 + 0.05, z_plinth + story_h - 0.35, z_plinth + story_h + 0.10,
            "CREAM_STUCCO_CLEAN", "ROOF_TERRACOTTA_TILE", skip_bot=False)
    if lod == 0:
        # Entrance shadowed doorway + _Win doors
        add_quad_oriented(bm, uv, (-2.2, wy0 - 0.02, z_plinth), (2.2, wy0 - 0.02, z_plinth),
                          (2.2, wy0 - 0.02, z_plinth + 2.55), (-2.2, wy0 - 0.02, z_plinth + 2.55),
                          Vector((0, -1, 0)), "SHADOW_LOBBY_RECESS")
        add_win_rect_y(bmw, uvw, -1.9, 1.9, wy0 - 0.05, z_plinth + 0.15, z_plinth + 2.40, ny=-1.0)
        # Subtle South-facing mini pediment dormers at bay centers (1/6, 3/6, 5/6)
        for frac in (1.0 / 6.0, 0.5, 5.0 / 6.0):
            dx_c = wx0 + (wx1 - wx0) * frac
            add_gable_roof(bm, uv, dx_c - 2.2, dx_c + 2.2, ey0 + 0.25, ey0 + 4.4,
                           z_eave + 0.35, z_eave + 2.05, "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN",
                           ridge_along_x=False, add_soffit=False)

    if lod == 1:
        # LOD1: simplified warm red-brick spandrel bands + end pilasters
        for s in range(3):
            z0 = z_plinth + s * story_h + 0.15
            add_box(bm, uv, wx0 + 0.6, wx1 - 0.6, wy0 - 0.06, wy0 + 0.02, z0, z0 + 0.85, "MINNAN_RED_BRICK")
        return

    # LOD0 Facade Articulation: 18 rhythmic structural bays (3 per major bay!) on South & North
    n_sub = 18
    bay_w = (wx1 - wx0) / n_sub
    for i in range(n_sub + 1):
        xp = wx0 + i * bay_w
        pw = 0.22 if (i % 3 == 0) else 0.15
        # South & North projecting granite vertical pilasters
        add_box(bm, uv, xp - pw, xp + pw, wy0 - 0.20, wy0 + 0.02, z_plinth, z_eave - 0.22, "CREAM_STUCCO_CLEAN")
        add_box(bm, uv, xp - pw, xp + pw, wy1 - 0.02, wy1 + 0.18, z_plinth, z_eave - 0.22, "CREAM_STUCCO_CLEAN")

    for i in range(n_sub):
        bx0 = wx0 + i * bay_w + 0.26
        bx1 = wx0 + (i + 1) * bay_w - 0.26
        if bx1 - bx0 < 0.8:
            continue
        is_center_door = (abs(0.5 * (bx0 + bx1)) < 2.6)
        for s in range(3):
            z_fl = z_plinth + s * story_h
            # Warm Minnan red-brick veranda spandrel panel beneath window on South facade
            if not (s == 0 and is_center_door):
                add_quad_oriented(bm, uv,
                                  (bx0, wy0 - 0.03, z_fl + 0.06), (bx1, wy0 - 0.03, z_fl + 0.06),
                                  (bx1, wy0 - 0.03, z_fl + 0.92), (bx0, wy0 - 0.03, z_fl + 0.92),
                                  Vector((0, -1, 0)), "MINNAN_RED_BRICK")
                # 3D projecting stone window sill & crimson shutter flanks + native _Win quad (South)
                add_box(bm, uv, bx0 - 0.04, bx1 + 0.04, wy0 - 0.14, wy0 + 0.01, z_fl + 0.88, z_fl + 0.98,
                        "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
                add_quad_oriented(bm, uv,
                                  (bx0, wy0 - 0.03, z_fl + 0.95), (bx0 + 0.34, wy0 - 0.03, z_fl + 0.95),
                                  (bx0 + 0.34, wy0 - 0.03, z_fl + 2.45), (bx0, wy0 - 0.03, z_fl + 2.45),
                                  Vector((0, -1, 0)), "CRIMSON_SHUTTER_TRIM")
                add_quad_oriented(bm, uv,
                                  (bx1 - 0.34, wy0 - 0.03, z_fl + 0.95), (bx1, wy0 - 0.03, z_fl + 0.95),
                                  (bx1, wy0 - 0.03, z_fl + 2.45), (bx1 - 0.34, wy0 - 0.03, z_fl + 2.45),
                                  Vector((0, -1, 0)), "CRIMSON_SHUTTER_TRIM")
                add_win_rect_y(bmw, uvw, bx0 + 0.36, bx1 - 0.36, wy0 - 0.05, z_fl + 0.98, z_fl + 2.42, ny=-1.0)
            # North facade 3D sill + window + crimson frame
            add_box(bm, uv, bx0 - 0.04, bx1 + 0.04, wy1 - 0.01, wy1 + 0.12, z_fl + 0.88, z_fl + 0.98,
                    "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
            add_quad_oriented(bm, uv,
                              (bx1, wy1 + 0.03, z_fl + 0.95), (bx0, wy1 + 0.03, z_fl + 0.95),
                              (bx0, wy1 + 0.03, z_fl + 2.45), (bx1, wy1 + 0.03, z_fl + 2.45),
                              Vector((0, 1, 0)), "CRIMSON_SHUTTER_TRIM")
            add_win_rect_y(bmw, uvw, bx0 + 0.25, bx1 - 0.25, wy1 + 0.06, z_fl + 1.02, z_fl + 2.38, ny=1.0)

    # West & East end-wall stairwell windows (3 bays × 3 stories)
    for x_end, nx in ((wx0, -1.0), (wx1, 1.0)):
        for j in range(3):
            ey_a = wy0 + 2.0 + j * ((wy1 - wy0 - 4.0) / 3.0) + 0.4
            ey_b = wy0 + 2.0 + (j + 1) * ((wy1 - wy0 - 4.0) / 3.0) - 0.4
            for s in range(3):
                z_fl = z_plinth + s * story_h
                add_win_rect_x(bmw, uvw, x_end + nx * 0.05, ey_a, ey_b, z_fl + 1.00, z_fl + 2.38, nx=nx)


# ==============================================================================
# BUILDING 4: KELI HALL / XMU CONFERENCE CENTER (克立楼, b-560033661, 12-pt)
# ==============================================================================

def build_keli_hall(bm, uv, bmw, uvw, frame: dict, lod: int):
    """
    Sculptural horizontal-scored cream granite Xiamen University Conference Center
    strictly inside its exact 12-pt blueprint footprint:
      - SW Cantilevered Conference Podium (14.2m) with chamfered SW entrance corner &
        deeply recessed pilotis lobby
      - Iconic 45-deg SW vertical corner granite pylon fin (16.2m) bearing vertical
        "克立樓" calligraphy + 3D square-framed circular stone relief
      - West wall horizontal "廈門大學會議中心" plaque + square-circle dentil band
      - Projecting 2F South gridded blue-gray glass curtain bay (_Win)
      - Mid-height stepped conference/hotel wing (19.2m) with 6 recessed vertical-fin loggias
      - Far East stepped wing (15.2m)
      - NW soaring asymmetrical diagonal-gable white granite tower (23.8m) with rear
        orange-red terracotta roof pitch & corner glass stair slot!
    """
    # Exact local coordinates strictly inside 12-pt blueprint polygon:
    # SW Podium: u in [-25.10, +4.55], v in [-15.30, +2.35], chamfer SW (-25.10,-10.50)->(-20.30,-15.30)
    u_w, u_p_e = -25.10, 4.55
    v_s, v_p_n = -15.30, 2.35
    ch_d = 4.80  # chamfer leg length
    podium_poly = [
        (u_w + ch_d, v_s), (u_p_e, v_s), (u_p_e, v_p_n), (u_w, v_p_n), (u_w, v_s + ch_d)
    ]

    # Mid-height wing: u in [-15.70, +16.10], v in [-11.00, +9.65]
    # East step wing: u in [+16.10, +25.10], v in [-2.10, +9.65]
    # NW diagonal tower: u in [-15.70, -4.20], v in [+2.35, +15.20]

    if lod == 2:
        add_prism(bm, uv, podium_poly, 0.0, 14.2, "KELI_RIBBED_GRANITE", "CREAM_STUCCO_CLEAN")
        add_box(bm, uv, -15.7, 16.1, -11.0, 9.65, 0.0, 19.2, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN")
        add_box(bm, uv, 16.1, 25.1, -2.10, 9.65, 0.0, 15.2, "GRANITE_ASHLAR_GRID", "ROOF_FLAT_TERRA")
        add_box(bm, uv, -15.7, -4.2, 2.35, 15.20, 14.0, 23.6, "GRANITE_ASHLAR_GRID", "ROOF_TERRACOTTA_TILE")
        # Corner fin silhouette
        add_box(bm, uv, u_w + 0.8, u_w + 4.0, v_s + 0.8, v_s + 4.0, 0.0, 16.2, "CREAM_STUCCO_CLEAN")
        return

    # -------------------------------------------------------------------------
    # 1. SW CANTILEVERED PODIUM WITH RECESSED PILOTIS & CHAMFERED CORNER
    # -------------------------------------------------------------------------
    # Recessed Ground Floor Lobby Core (set back 4.0m on SW corner for real pilotis overhang!)
    lobby_poly = [
        (-19.5, -11.6), (4.3, -11.6), (4.3, 2.35), (-21.2, 2.35), (-21.2, -9.8)
    ]
    add_prism(bm, uv, lobby_poly, 0.0, 4.25, "SHADOW_LOBBY_RECESS", "SHADOW_LOBBY_RECESS", skip_top=True)
    # Recessed lobby entrance glass doors (_Win) facing SW, West, and South!
    if lod == 0:
        add_win_quad(bmw, uvw, (-21.1, -9.9, 0.35), (-19.6, -11.5, 0.35),
                     (-19.6, -11.5, 3.65), (-21.1, -9.9, 3.65), Vector((-0.707, -0.707, 0)))
        add_win_rect_y(bmw, uvw, -18.8, -12.5, -11.65, 0.35, 3.55, ny=-1.0)
        add_win_rect_x(bmw, uvw, -21.25, -9.2, -3.5, 0.35, 3.55, nx=-1.0)
        # Ground-floor recessed South arcade glazing + signature Minnan red-brick planter terrace!
        add_win_rect_y(bmw, uvw, -11.2, 3.8, -11.65, 0.45, 3.60, ny=-1.0)
        add_box(bm, uv, -11.6, 4.4, -15.1, -13.1, 0.0, 1.35, "MINNAN_RED_BRICK", "CREAM_STUCCO_CLEAN")
        # Thick flanking granite pilotis columns supporting the cantilevered SW podium
        add_box(bm, uv, u_w, u_w + 3.8, -2.5, 2.35, 0.0, 4.25, "GRANITE_ASHLAR_GRID")
        add_box(bm, uv, -14.2, -11.6, v_s + 0.15, v_s + 2.4, 0.0, 4.25, "GRANITE_ASHLAR_GRID")
        add_box(bm, uv, 2.6, 4.55, v_s + 0.15, v_s + 2.4, 0.0, 4.25, "GRANITE_ASHLAR_GRID")
        # Raised granite entry step pad under pilotis
        add_prism(bm, uv, podium_poly, 0.0, 0.25, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")

    # Podium Lower Band (z = 4.25..7.45m) with bottom pilotis soffit (clean stucco core + tiled square-circle bands!)
    add_prism(bm, uv, podium_poly, 4.25, 7.45, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN",
              skip_top=True, add_bot=True, bot_key="SHADOW_LOBBY_RECESS")

    # Non-stretched tiled KELI_DENTIL_BAND across South lower podium (4 crisp ~6.2m panels -> true 1:1 circles!)
    n_s_dent = 4
    sd_w = (u_p_e - (u_w + ch_d)) / n_s_dent
    for k in range(n_s_dent):
        sx0 = u_w + ch_d + k * sd_w
        sx1 = sx0 + sd_w
        add_quad_oriented(bm, uv,
                          (sx0, v_s - 0.03, 4.25), (sx1, v_s - 0.03, 4.25),
                          (sx1, v_s - 0.03, 7.45), (sx0, v_s - 0.03, 7.45),
                          Vector((0, -1, 0)), "KELI_DENTIL_BAND",
                          explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Subtle 3D projecting square relief blocks along the South podium dark datum line (LOD0!)
    if lod == 0:
        for k in range(10):
            bx = u_w + ch_d + 1.2 + k * 2.45
            if bx < u_p_e - 0.6:
                add_box(bm, uv, bx - 0.42, bx + 0.42, v_s - 0.16, v_s - 0.02, 5.42, 6.26,
                        "DARK_METAL_COPING", "DARK_METAL_COPING", skip_bot=False)

    # Dedicated West Wall Plaque: "廈門大學會議中心" (on u = u_w, v in [-10.45, -1.65], z = 4.35..7.40m)
    # Outward normal is (-1, 0, 0) -> viewer's LEFT is +Y (v=-1.65), RIGHT is -Y (v=-10.45)!
    add_quad_oriented(bm, uv,
                      (u_w - 0.04, -1.65, 4.35), (u_w - 0.04, -10.45, 4.35),
                      (u_w - 0.04, -10.45, 7.40), (u_w - 0.04, -1.65, 7.40),
                      Vector((-1, 0, 0)), "PLAQUE_KELI_CONF",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # Clerestory Recessed Dark Window Band (z = 7.45..8.45m) tucked beneath ribbed overhang!
    clere_poly = [(u_w + ch_d + 0.15, v_s + 0.45), (u_p_e - 0.35, v_s + 0.45),
                  (u_p_e - 0.35, v_p_n - 0.35), (u_w + 0.45, v_p_n - 0.35), (u_w + 0.45, v_s + ch_d + 0.15)]
    add_prism(bm, uv, clere_poly, 7.45, 8.45, "GLASS_CURTAIN_BACK", "SHADOW_LOBBY_RECESS", skip_top=True)
    if lod == 0:
        add_win_rect_x(bmw, uvw, u_w + 0.40, v_s + ch_d + 0.4, v_p_n - 0.6, 7.52, 8.38, nx=-1.0)
        add_win_rect_y(bmw, uvw, u_w + ch_d + 0.4, -11.8, v_s + 0.40, 7.52, 8.38, ny=-1.0)

    # Signature Horizontal-Scored / Ribbed Cream Granite Upper Podium (z = 8.45..13.80m)
    add_prism(bm, uv, podium_poly, 8.45, 13.80, "KELI_RIBBED_GRANITE", "CREAM_STUCCO_CLEAN",
              skip_top=True, add_bot=True, bot_key="SHADOW_LOBBY_RECESS")
    # Smooth cream parapet coping & recessed roof deck (z = 13.80..14.40m)
    add_prism(bm, uv, podium_poly, 13.80, 14.40, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN")

    # -------------------------------------------------------------------------
    # 2. SIGNATURE CHAMFERED SW CORNER VERTICAL GRANITE FIN ("克立樓" + SQUARE-CIRCLE RELIEF)
    # -------------------------------------------------------------------------
    # Centered on chamfer midpoint (-22.70, -12.90), facing SW (-0.707, -0.707)
    fc_x, fc_y = u_w + 0.5 * ch_d, v_s + 0.5 * ch_d
    # Tangential right vector (SE: +0.707, -0.707), outward normal (SW: -0.707, -0.707)
    inv_s2 = 0.70710678
    fw_h = 1.72  # 3.44m wide fin!
    fd_out = 0.85  # projects cleanly 0.85m forward of chamfer (stays inside corner box!)
    fd_in = 0.75
    fin_pts = [
        (fc_x - fw_h * inv_s2 - fd_out * inv_s2, fc_y + fw_h * inv_s2 - fd_out * inv_s2),  # front-left (NW)
        (fc_x + fw_h * inv_s2 - fd_out * inv_s2, fc_y - fw_h * inv_s2 - fd_out * inv_s2),  # front-right (SE)
        (fc_x + fw_h * inv_s2 + fd_in * inv_s2,  fc_y - fw_h * inv_s2 + fd_in * inv_s2),   # back-right
        (fc_x - fw_h * inv_s2 + fd_in * inv_s2,  fc_y + fw_h * inv_s2 + fd_in * inv_s2),   # back-left
    ]
    # Build fin shaft from ground (z=0) soaring to z=16.20m (2.0m above podium parapet!)
    add_prism(bm, uv, fin_pts, 0.0, 16.20, "CREAM_STUCCO_CLEAN", "DARK_METAL_COPING")
    # Hero SW Front Face Plaque ("克立樓" + square-circle relief, z = 4.6..16.0m)
    fl0, fl1 = fin_pts[0], fin_pts[1]
    n_sw = Vector((-inv_s2, -inv_s2, 0.0))
    eps_sw = 0.04
    p_bl = (fl0[0] - eps_sw * inv_s2, fl0[1] - eps_sw * inv_s2, 4.60)
    p_br = (fl1[0] - eps_sw * inv_s2, fl1[1] - eps_sw * inv_s2, 4.60)
    p_tr = (fl1[0] - eps_sw * inv_s2, fl1[1] - eps_sw * inv_s2, 16.05)
    p_tl = (fl0[0] - eps_sw * inv_s2, fl0[1] - eps_sw * inv_s2, 16.05)
    add_quad_oriented(bm, uv, p_bl, p_br, p_tr, p_tl, n_sw, "PLAQUE_KELI_VERT",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # 3D Sculptural Projecting Collar for the Top Square-Circle Medallion on the Corner Fin (LOD0!)
    if lod == 0:
        mw_h = 0.88
        mz0, mz1 = 12.65, 14.35
        md_p = 0.24
        # Thin 3D frame bars (top, bot, left, right) projecting forward so the recessed circle catches light!
        for t0, t1, zb, zt in (
            (-mw_h, mw_h, mz1 - 0.28, mz1),
            (-mw_h, mw_h, mz0, mz0 + 0.28),
            (-mw_h, -mw_h + 0.28, mz0 + 0.28, mz1 - 0.28),
            (mw_h - 0.28, mw_h, mz0 + 0.28, mz1 - 0.28),
        ):
            bar_pts = [
                (fc_x + t0 * inv_s2 - (fd_out + md_p) * inv_s2, fc_y - t0 * inv_s2 - (fd_out + md_p) * inv_s2),
                (fc_x + t1 * inv_s2 - (fd_out + md_p) * inv_s2, fc_y - t1 * inv_s2 - (fd_out + md_p) * inv_s2),
                (fc_x + t1 * inv_s2 - fd_out * inv_s2,          fc_y - t1 * inv_s2 - fd_out * inv_s2),
                (fc_x + t0 * inv_s2 - fd_out * inv_s2,          fc_y - t0 * inv_s2 - fd_out * inv_s2),
            ]
            add_prism(bm, uv, bar_pts, zb, zt, "DARK_METAL_COPING", "DARK_METAL_COPING", add_bot=True)

    # -------------------------------------------------------------------------
    # 3. SOUTH-FACING PROJECTING 2-STORY BLUE-GRAY GLASS CURTAIN BAY
    # -------------------------------------------------------------------------
    # Matches 克立楼_01 & 克立楼_02 right side: u in [-11.5, +4.45], v = v_s - 0.06, z = 6.3..11.8m
    add_box(bm, uv, -11.55, 4.50, v_s - 0.08, v_s + 0.85, 6.20, 11.95,
            "GLASS_CURTAIN_BACK", "DARK_METAL_COPING", "DARK_METAL_COPING", skip_bot=False)
    if lod == 0:
        # 8 crisp vertical aluminum curtain-wall mullions + 2-story _Win quads!
        for k in range(9):
            xm = -11.50 + k * ((4.45 - (-11.50)) / 8.0)
            add_box(bm, uv, xm - 0.05, xm + 0.05, v_s - 0.14, v_s - 0.04, 6.22, 11.92, "DARK_METAL_COPING")
        for s_row, (za, zb) in enumerate(((6.38, 8.95), (9.20, 11.75))):
            for k in range(8):
                xa = -11.42 + k * ((4.45 - (-11.50)) / 8.0)
                xb = -11.58 + (k + 1) * ((4.45 - (-11.50)) / 8.0)
                add_win_rect_y(bmw, uvw, xa, xb, v_s - 0.11, za, zb, ny=-1.0)

    # -------------------------------------------------------------------------
    # 4. MID-HEIGHT STEPPED CONFERENCE/HOTEL WING (19.2m) & FAR EAST WING (15.2m)
    # -------------------------------------------------------------------------
    add_box(bm, uv, -15.70, 16.10, -11.00, 9.65, 0.0, 19.20, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN")
    # Recessed terracotta flat roof deck on mid wing
    add_box(bm, uv, -15.10, 15.50, -10.40, 9.05, 19.20, 19.35, "ROOF_FLAT_TERRA", "ROOF_FLAT_TERRA")
    # Perimeter parapet around mid wing roof
    for px0, px1, py0, py1 in (
        (-15.70, 16.10, -11.00, -10.45), (-15.70, 16.10, 9.10, 9.65),
        (-15.70, -15.15, -10.45, 9.10), (15.55, 16.10, -10.45, 9.10),
    ):
        add_box(bm, uv, px0, px1, py0, py1, 19.20, 19.85, "CREAM_STUCCO_CLEAN", "DARK_METAL_COPING")

    # Iconic 6 Rhythmic Deeply-Recessed Vertical-Fin Loggia Bays on South Face above Podium (克立楼_02!)
    if lod == 0:
        n_loggia = 6
        lu0, lu1 = -10.5, 15.5
        lw_bay = (lu1 - lu0) / n_loggia
        # Projecting top & bottom loggia slab shelves
        add_box(bm, uv, lu0, lu1, -12.35, -10.95, 13.75, 14.15, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
        add_box(bm, uv, lu0, lu1, -12.35, -10.95, 17.35, 17.75, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
        for k in range(n_loggia + 1):
            xf = lu0 + k * lw_bay
            add_box(bm, uv, xf - 0.18, xf + 0.18, -12.35, -10.95, 14.15, 17.35, "CREAM_STUCCO_CLEAN")
        for k in range(n_loggia):
            xa = lu0 + k * lw_bay + 0.30
            xb = lu0 + (k + 1) * lw_bay - 0.30
            # Recessed dark loggia window + top square punched window!
            add_quad_oriented(bm, uv, (xa, -11.03, 14.20), (xb, -11.03, 14.20),
                              (xb, -11.03, 17.30), (xa, -11.03, 17.30), Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
            add_win_rect_y(bmw, uvw, xa + 0.12, xb - 0.12, -11.06, 14.32, 17.18, ny=-1.0)
            # Top-row square window (z = 17.95..18.95m)
            xc_w = 0.5 * (xa + xb)
            add_win_rect_y(bmw, uvw, xc_w - 0.95, xc_w + 0.95, -11.04, 17.95, 18.95, ny=-1.0)
        # Mid-wing South lower floors east of podium (u in [5.5..15.5], z = 4..13.5m)
        for fl in range(3):
            zf = 4.6 + fl * 3.1
            for k in range(3):
                xa = 5.8 + k * 3.2
                add_win_rect_y(bmw, uvw, xa, xa + 2.3, -11.04, zf, zf + 1.85, ny=-1.0)
        # Mid-wing North facade windows (4 floors × 8 bays)
        for fl in range(4):
            zf = 4.6 + fl * 3.2
            for k in range(8):
                xa = -3.4 + k * 2.35
                add_win_rect_y(bmw, uvw, xa, xa + 1.65, 9.70, zf, zf + 1.85, ny=1.0)

    # Far East Stepped Wing (u in [+16.10, +25.10], v in [-2.10, +9.65], height 15.2m)
    add_box(bm, uv, 16.10, 25.10, -2.10, 9.65, 0.0, 15.20, "GRANITE_ASHLAR_GRID", "ROOF_FLAT_TERRA")
    add_box(bm, uv, 16.10, 25.10, -2.10, 9.65, 15.20, 15.75, "CREAM_STUCCO_CLEAN", "ROOF_FLAT_TERRA")
    if lod == 0:
        for fl in range(4):
            zf = 2.0 + fl * 3.1
            add_win_rect_y(bmw, uvw, 17.2, 23.8, -2.15, zf, zf + 1.85, ny=-1.0)
            add_win_rect_y(bmw, uvw, 17.2, 23.8, 9.70, zf, zf + 1.85, ny=1.0)
            add_win_rect_x(bmw, uvw, 25.15, -0.8, 8.2, zf, zf + 1.85, nx=1.0)

    # -------------------------------------------------------------------------
    # 5. ICONIC NW SCULPTURAL DIAGONAL-GABLE REAR TOWER (z = 14.0..23.8m peak!)
    # -------------------------------------------------------------------------
    # Matches the NW rear leg of 12-pt polygon: u in [-15.70, -4.20], v in [+2.35, +15.20]
    tx0, tx1 = -15.70, -4.20
    ty0, ty1 = 2.35, 15.20
    # Lower shaft up to z = 19.2m
    add_box(bm, uv, tx0, tx1, ty0, ty1, 0.0, 19.20, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN", skip_top=True)
    # Sculptural Diagonal-Crested Crown rising from West (z=19.2m) UP to East/NE Peak (z=23.8m)!
    # Matches 克立楼_01, 克立楼_02, and 02_国光楼群_从南侧向山坡远望.jpg (white diagonal peak + orange-red roof slope!)
    z_lo, z_hi = 19.20, 23.80
    # Front (South) diagonal wall face (-Y)
    add_quad_oriented(bm, uv, (tx0, ty0, z_lo), (tx1, ty0, z_lo), (tx1, ty0, z_hi), (tx0, ty0, z_lo + 0.6),
                      Vector((0, -1, 0)), "GRANITE_ASHLAR_GRID")
    # Rear (North) diagonal wall face (+Y)
    add_quad_oriented(bm, uv, (tx1, ty1, z_lo), (tx0, ty1, z_lo), (tx0, ty1, z_lo + 0.6), (tx1, ty1, z_hi),
                      Vector((0, 1, 0)), "GRANITE_ASHLAR_GRID")
    # High East sheer wall (+X)
    add_quad_oriented(bm, uv, (tx1, ty0, z_lo), (tx1, ty1, z_lo), (tx1, ty1, z_hi), (tx1, ty0, z_hi),
                      Vector((1, 0, 0)), "GRANITE_ASHLAR_GRID")
    # Low West wall (+0.6m parapet)
    add_quad_oriented(bm, uv, (tx0, ty1, z_lo), (tx0, ty0, z_lo), (tx0, ty0, z_lo + 0.6), (tx0, ty1, z_lo + 0.6),
                      Vector((-1, 0, 0)), "GRANITE_ASHLAR_GRID")
    # Warm Orange-Red Terracotta Sloped Roof Deck climbing from West up to the East peak!
    add_quad_oriented(bm, uv,
                      (tx0, ty1, z_lo + 0.6), (tx0, ty0, z_lo + 0.6),
                      (tx1, ty0, z_hi), (tx1, ty1, z_hi),
                      Vector((-0.4, 0, 1.0)), "ROOF_TERRACOTTA_TILE",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Tall secondary white-granite vertical blade crest right beside the tower peak (克立楼_02!)
    add_box(bm, uv, -11.4, -7.2, 4.2, 13.8, 19.2, 24.4, "CREAM_STUCCO_CLEAN", "DARK_METAL_COPING")

    if lod == 0:
        # Recessed vertical blue-glass corner stair slot on SW face of rear tower (克立楼_02!)
        add_quad_oriented(bm, uv, (-15.74, 4.2, 14.2), (-15.74, 2.5, 14.2),
                          (-15.74, 2.5, 19.6), (-15.74, 4.2, 19.6), Vector((-1, 0, 0)), "GLASS_CURTAIN_BACK")
        add_win_rect_x(bmw, uvw, -15.77, 2.65, 4.05, 14.4, 19.4, nx=-1.0)
        add_quad_oriented(bm, uv, (-15.5, 2.31, 14.2), (-13.6, 2.31, 14.2),
                          (-13.6, 2.31, 19.6), (-15.5, 2.31, 19.6), Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
        add_win_rect_y(bmw, uvw, -15.35, -13.75, 2.28, 14.4, 19.4, ny=-1.0)
        # North & West rear tower windows
        for fl in range(4):
            zf = 4.6 + fl * 3.2
            add_win_rect_y(bmw, uvw, -14.2, -5.8, ty1 + 0.05, zf, zf + 1.85, ny=1.0)
            add_win_rect_x(bmw, uvw, tx0 - 0.05, 4.2, 13.6, zf, zf + 1.85, nx=-1.0)


# ==============================================================================
# BUILDING 5: JIANWEN HALL (建文楼, b-560033662, 8-pt)
# ==============================================================================

def build_jianwen_hall(bm, uv, bmw, uvw, frame: dict, lod: int):
    """
    Dignified 5-story pale Fujian granite humanities hall strictly inside its 8-pt footprint:
      - Main block: u in [-24.50, +24.50], v in [-7.12, +13.45]
      - Central South projecting arch portico: u in [-6.25, +8.60], v in [-13.45, -6.40]
      - 1F: Minnan red-brick arched arcade piers (4 bays each wing) + frosted arched bays
      - 2F: Continuous recessed horizontal glass ribbon
      - 3F/4F/5F: Gridded pale granite alternating ribbon / 8-bay punched / ribbon windows (_Win)
      - Twin symmetrical diagonal-crested corner towers peaking inward at z=21.4m
        (East tower inscribed vertically "建文樓" in metallic gold!)
      - Orange-red terracotta pitched roof + central ridge monitor nestled between towers
      - Grand central semicircular stone arch portico with flanking red-brick pilasters,
        recessed entrance vestibule, blue triangular XMU emblem & sculpted white flying-cranes relief!
    """
    u0, u1 = -24.50, 24.50
    v_f, v_b = -7.12, 13.45
    tw_w = 7.80  # twin corner tower width
    u_tw_l = u0 + tw_w   # -16.70
    u_tw_r = u1 - tw_w   # +16.70
    v_ctr_f = -6.42      # central facade recessed 0.70m behind twin corner towers!

    # Portico bounds matching exact 8-pt polygon projection
    pu0, pu1 = -6.25, 8.60
    pv0, pv1 = -13.45, -6.38
    z_p_top = 9.55

    # Floor levels (5 stories -> parapet 17.6m)
    z1 = 4.05   # 1F top
    z2 = 7.45   # 2F top
    z3 = 10.80  # 3F top
    z4 = 14.15  # 4F top
    z5 = 17.55  # 5F parapet
    z_ridge = 19.95
    z_tw_out = 18.25
    z_tw_pk = 21.45

    if lod == 2:
        add_box(bm, uv, u0, u1, v_f, v_b, 0.0, z5, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN")
        add_gable_roof(bm, uv, u_tw_l, u_tw_r, v_f + 0.5, v_b - 0.3, z5, z_ridge, "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN")
        # Twin corner tower crowns
        add_box(bm, uv, u0, u_tw_l, v_f, v_b, z5, z_tw_pk - 0.8, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN")
        add_box(bm, uv, u_tw_r, u1, v_f, v_b, z5, z_tw_pk - 0.8, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN")
        # Projecting central portico
        add_box(bm, uv, pu0, pu1, pv0, v_f + 0.2, 0.0, z_p_top, "CREAM_STUCCO_CLEAN", "ROOF_TERRACOTTA_TILE")
        return

    # -------------------------------------------------------------------------
    # 1. MAIN 5-STORY BLOCK + TWIN CORNER TOWERS + DIAGONAL CRESTS
    # -------------------------------------------------------------------------
    # Dark granite ground base plinth
    add_box(bm, uv, u0, u1, v_f, v_b, 0.0, 0.45, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    # 1F–2F continuous full-width podium block (u0..u1, v_f..v_b)
    add_box(bm, uv, u0, u1, v_f, v_b, 0.45, z2, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN")
    # Horizontal stone ledges at 1F cornice (z1) and 2F cornice (z2)
    add_box(bm, uv, u0 - 0.08, u1 + 0.08, v_f - 0.14, v_b + 0.08, z1 - 0.22, z1 + 0.12, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
    add_box(bm, uv, u0 - 0.08, u1 + 0.08, v_f - 0.14, v_b + 0.08, z2 - 0.32, z2 + 0.08, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)

    # Central 3F–5F recessed main shaft (u_tw_l..u_tw_r, v_ctr_f..v_b)
    add_box(bm, uv, u_tw_l, u_tw_r, v_ctr_f, v_b, z2, z5, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN", skip_top=True)
    # Twin Corner Towers 3F–5F shaft (flush forward at v_f!)
    add_box(bm, uv, u0, u_tw_l, v_f, v_b, z2, z5, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN", skip_top=True)
    add_box(bm, uv, u_tw_r, u1, v_f, v_b, z2, z5, "GRANITE_ASHLAR_GRID", "CREAM_STUCCO_CLEAN", skip_top=True)

    # Twin Symmetrical Diagonal-Crested Corner Tower Crowns (peaking inward at z_tw_pk = 21.45m!)
    for is_east, (tx0, tx1) in ((False, (u0, u_tw_l)), (True, (u_tw_r, u1))):
        # Front edge rises diagonally from outer corner (z_tw_out) UP to inner peak (z_tw_pk)!
        z_fl = z_tw_pk if is_east else z_tw_out
        z_fr = z_tw_out if is_east else z_tw_pk
        z_back = z5 + 0.65
        # Front diagonal granite parapet face (-Y)
        add_quad_oriented(bm, uv, (tx0, v_f, z5), (tx1, v_f, z5), (tx1, v_f, z_fr), (tx0, v_f, z_fl),
                          Vector((0, -1, 0)), "GRANITE_ASHLAR_GRID")
        # Back parapet wall (+Y)
        add_quad_oriented(bm, uv, (tx1, v_b, z5), (tx0, v_b, z5), (tx0, v_b, z_back), (tx1, v_b, z_back),
                          Vector((0, 1, 0)), "GRANITE_ASHLAR_GRID")
        # West & East sloped side walls of tower crown
        add_quad_oriented(bm, uv, (tx0, v_b, z5), (tx0, v_f, z5), (tx0, v_f, z_fl), (tx0, v_b, z_back),
                          Vector((-1, 0, 0)), "GRANITE_ASHLAR_GRID")
        add_quad_oriented(bm, uv, (tx1, v_f, z5), (tx1, v_b, z5), (tx1, v_b, z_back), (tx1, v_f, z_fr),
                          Vector((1, 0, 0)), "GRANITE_ASHLAR_GRID")
        # Sloped roof descending from diagonal front crest toward rear! (split into 2 clean tris!)
        add_tri_oriented(bm, uv, (tx0, v_f, z_fl), (tx1, v_f, z_fr), (tx1, v_b, z_back),
                         Vector((0, 0.3, 1.0)), "ROOF_TERRACOTTA_TILE")
        add_tri_oriented(bm, uv, (tx0, v_f, z_fl), (tx1, v_b, z_back), (tx0, v_b, z_back),
                         Vector((0, 0.3, 1.0)), "ROOF_TERRACOTTA_TILE")

    # Dedicated Vertical Gold "建文樓" Plaque on East Corner Tower Diagonal Crest (strictly ABOVE 5F window lintel!)
    add_quad_oriented(bm, uv,
                      (u_tw_r + 0.55, v_f - 0.05, 18.02), (u_tw_r + 2.55, v_f - 0.05, 18.02),
                      (u_tw_r + 2.55, v_f - 0.05, 20.92), (u_tw_r + 0.55, v_f - 0.05, 20.92),
                      Vector((0, -1, 0)), "PLAQUE_JIANWEN_VERT",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # Orange-Red Terracotta Pitched Roof (3 fine-tiled segments) + Central Raised Monitor Strip!
    add_gable_roof(bm, uv, u_tw_l, u_tw_r, v_ctr_f + 0.15, v_b - 0.15, z5 - 0.10, z_ridge,
                   "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN", segs=3)
    # Raised central ridge skylight/monitor cap (clearly seen in 02_国光楼群!)
    add_box(bm, uv, -6.5, 6.5, 2.2, 4.8, z_ridge - 0.25, z_ridge + 0.72, "CREAM_STUCCO_CLEAN", "GLASS_CURTAIN_BACK")

    # -------------------------------------------------------------------------
    # 2. GRAND CENTRAL SEMICIRCULAR STONE ARCH PORTICO (HERO LANDMARK!)
    # -------------------------------------------------------------------------
    # Portico upper massing + recessed vestibule
    # Flanking Left & Right ground piers (pu0..-2.45 and +4.80..pu1, z=0..4.2m)
    pl_x0, pl_x1 = pu0, -2.45
    pr_x0, pr_x1 = 4.80, pu1
    add_box(bm, uv, pl_x0, pl_x1, pv0, pv1, 0.0, 0.55, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    add_box(bm, uv, pr_x0, pr_x1, pv0, pv1, 0.0, 0.55, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    add_box(bm, uv, pl_x0, pl_x1, pv0, pv1, 0.55, 4.05, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN")
    add_box(bm, uv, pr_x0, pr_x1, pv0, pv1, 0.55, 4.05, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN")

    # Twin pairs of Minnan red-brick pilasters on each portico pier (matching 建文楼_01!)
    for px_a, px_b in ((pl_x0, pl_x0 + 0.92), (pl_x1 - 0.92, pl_x1),
                       (pr_x0, pr_x0 + 0.92), (pr_x1 - 0.92, pr_x1)):
        add_box(bm, uv, px_a, px_b, pv0 - 0.14, pv0 + 0.35, 0.55, 3.95, "MINNAN_RED_BRICK", "CREAM_STUCCO_CLEAN")
        add_box(bm, uv, px_a - 0.06, px_b + 0.06, pv0 - 0.18, pv0 + 0.38, 0.0, 0.55, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    # Decorative pale arched niche between the twin red-brick pilasters on each pier
    add_quad_oriented(bm, uv, (pl_x0 + 1.0, pv0 - 0.03, 0.70), (pl_x1 - 1.0, pv0 - 0.03, 0.70),
                      (pl_x1 - 1.0, pv0 - 0.03, 3.70), (pl_x0 + 1.0, pv0 - 0.03, 3.70),
                      Vector((0, -1, 0)), "JIANWEN_ARCH_BAY_INFILL", explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    add_quad_oriented(bm, uv, (pr_x0 + 1.0, pv0 - 0.03, 0.70), (pr_x1 - 1.0, pv0 - 0.03, 0.70),
                      (pr_x1 - 1.0, pv0 - 0.03, 3.70), (pr_x0 + 1.0, pv0 - 0.03, 3.70),
                      Vector((0, -1, 0)), "JIANWEN_ARCH_BAY_INFILL", explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])

    # Deeply recessed shadowed central entrance vestibule & steps (u in [-2.45, +4.80], z = 0..3.85m)
    add_box(bm, uv, pl_x1, pr_x0, pv0 + 0.25, pv1, 0.0, 0.32, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    # Recessed dark back entrance wall at v = -8.4m + dark vestibule ceiling soffit at z = 3.85m!
    add_quad_oriented(bm, uv, (pl_x1, -8.40, 0.32), (pr_x0, -8.40, 0.32),
                      (pr_x0, -8.40, 3.85), (pl_x1, -8.40, 3.85), Vector((0, -1, 0)), "SHADOW_LOBBY_RECESS")
    add_quad_oriented(bm, uv, (pl_x1, pv0, 3.85), (pr_x0, pv0, 3.85),
                      (pr_x0, -8.40, 3.85), (pl_x1, -8.40, 3.85), Vector((0, 0, -1)), "SHADOW_LOBBY_RECESS")
    # Recessed lobby entrance glazed doors (_Win)
    add_win_rect_y(bmw, uvw, pl_x1 + 0.55, pr_x0 - 0.55, -8.44, 0.45, 3.55, ny=-1.0)

    # Upper Portico Arch & Flying-Cranes Relief Mass (z = 3.85..9.55m)
    add_box(bm, uv, pu0, pu1, pv0, pv1, 3.85, z_p_top - 0.45, "CREAM_STUCCO_CLEAN", "ROOF_TERRACOTTA_TILE")
    # Stepped granite entablature cornice crowning portico (z = 9.10..9.65m)
    add_box(bm, uv, pu0 - 0.22, pu1 + 0.22, pv0 - 0.22, pv1, z_p_top - 0.45, z_p_top + 0.12,
            "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
    # Side framing granite pilasters on upper portico front
    add_box(bm, uv, pu0 - 0.08, pu0 + 0.65, pv0 - 0.14, pv0 + 0.4, 3.95, z_p_top - 0.45, "CREAM_STUCCO_CLEAN")
    add_box(bm, uv, pu1 - 0.65, pu1 + 0.08, pv0 - 0.14, pv0 + 0.4, 3.95, z_p_top - 0.45, "CREAM_STUCCO_CLEAN")
    # HERO PANEL: 12 Sculpted White Flying Cranes + Semicircular Arch + Blue XMU Emblem!
    add_quad_oriented(bm, uv,
                      (pu0 + 0.65, pv0 - 0.04, 3.95), (pu1 - 0.65, pv0 - 0.04, 3.95),
                      (pu1 - 0.65, pv0 - 0.04, z_p_top - 0.48), (pu0 + 0.65, pv0 - 0.04, z_p_top - 0.48),
                      Vector((0, -1, 0)), "JIANWEN_ARCH_RELIEF",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Warm terracotta hip roof cap sitting neatly on top of the projecting portico!
    add_hip_roof(bm, uv, pu0 + 0.35, pu1 - 0.35, pv0 + 0.35, pv1 - 0.10, z_p_top + 0.10, z_p_top + 1.15,
                 "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN")

    if lod == 1:
        # LOD1: add red-brick 1F arcade strips & 2F/3F/5F dark glass bands for rich silhouette
        for xa, xb in ((u0 + 0.5, pu0 - 0.4), (pu1 + 0.4, u1 - 0.5)):
            add_quad_oriented(bm, uv, (xa, v_f - 0.04, 0.55), (xb, v_f - 0.04, 0.55),
                              (xb, v_f - 0.04, z1 - 0.25), (xa, v_f - 0.04, z1 - 0.25),
                              Vector((0, -1, 0)), "MINNAN_RED_BRICK")
            add_quad_oriented(bm, uv, (xa, v_f - 0.04, z1 + 0.25), (xb, v_f - 0.04, z1 + 0.25),
                              (xb, v_f - 0.04, z2 - 0.45), (xa, v_f - 0.04, z2 - 0.45),
                              Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
        for z_a, z_b in ((z2 + 0.75, z3 - 0.65), (z4 + 0.75, z5 - 0.65)):
            add_quad_oriented(bm, uv, (u_tw_l + 0.5, v_ctr_f - 0.04, z_a), (u_tw_r - 0.5, v_ctr_f - 0.04, z_a),
                              (u_tw_r - 0.5, v_ctr_f - 0.04, z_b), (u_tw_l + 0.5, v_ctr_f - 0.04, z_b),
                              Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
        return

    # -------------------------------------------------------------------------
    # 3. LOD0 FACADE ARTICULATION (1F RED-BRICK ARCADE, 2F–5F RIBBONS & PUNCHED WINDOWS)
    # -------------------------------------------------------------------------
    # 1F Ground-Floor Minnan Red-Brick Arched Arcade (4 arched bays left wing + 4 bays right wing!)
    for wx0, wx1 in ((u0 + 0.35, pu0 - 0.25), (pu1 + 0.25, u1 - 0.35)):
        nb = 4
        bw = (wx1 - wx0) / nb
        for k in range(nb + 1):
            xp = wx0 + k * bw
            add_box(bm, uv, xp - 0.34, xp + 0.34, v_f - 0.24, v_f + 0.05, 0.45, z1 - 0.20, "MINNAN_RED_BRICK")
            add_box(bm, uv, xp - 0.38, xp + 0.38, v_f - 0.28, v_f + 0.05, 0.0, 0.45, "GRANITE_PLINTH_DARK")
        for k in range(nb):
            ba = wx0 + k * bw + 0.34
            bb = wx0 + (k + 1) * bw - 0.34
            add_quad_oriented(bm, uv, (ba, v_f - 0.03, 0.45), (bb, v_f - 0.03, 0.45),
                              (bb, v_f - 0.03, z1 - 0.22), (ba, v_f - 0.03, z1 - 0.22),
                              Vector((0, -1, 0)), "JIANWEN_ARCH_BAY_INFILL",
                              explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            add_win_rect_y(bmw, uvw, ba + 0.22, bb - 0.22, v_f - 0.06, 0.65, z1 - 0.55, ny=-1.0)

    # 2F Continuous Horizontal Dark Glass Ribbon left & right of portico
    for wx0, wx1 in ((u0 + 0.6, pu0 - 0.2), (pu1 + 0.2, u1 - 0.6)):
        add_quad_oriented(bm, uv, (wx0, v_f - 0.04, z1 + 0.22), (wx1, v_f - 0.04, z1 + 0.22),
                          (wx1, v_f - 0.04, z2 - 0.48), (wx0, v_f - 0.04, z2 - 0.48),
                          Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
        add_win_rect_y(bmw, uvw, wx0 + 0.15, wx1 - 0.15, v_f - 0.07, z1 + 0.30, z2 - 0.55, ny=-1.0)

    # 3F & 5F Continuous Horizontal Glass Ribbons + 4F 8-Bay Punched Windows across Center Facade!
    for z_fl_a, z_fl_b in ((z2 + 0.90, z3 - 0.65), (z4 + 0.90, z5 - 0.65)):
        add_quad_oriented(bm, uv, (u_tw_l + 0.35, v_ctr_f - 0.04, z_fl_a), (u_tw_r - 0.35, v_ctr_f - 0.04, z_fl_a),
                          (u_tw_r - 0.35, v_ctr_f - 0.04, z_fl_b), (u_tw_l + 0.35, v_ctr_f - 0.04, z_fl_b),
                          Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
        # 8 crisp ribbon window _Win segments separated by 3D dark vertical mullions
        n_rib = 8
        rw = (u_tw_r - u_tw_l - 0.70) / n_rib
        for k in range(n_rib + 1):
            xm = u_tw_l + 0.35 + k * rw
            add_box(bm, uv, xm - 0.07, xm + 0.07, v_ctr_f - 0.12, v_ctr_f - 0.01, z_fl_a, z_fl_b, "DARK_METAL_COPING")
        for k in range(n_rib):
            ra = u_tw_l + 0.35 + k * rw + 0.10
            rb = u_tw_l + 0.35 + (k + 1) * rw - 0.10
            add_win_rect_y(bmw, uvw, ra, rb, v_ctr_f - 0.07, z_fl_a + 0.06, z_fl_b - 0.06, ny=-1.0)

    # 4F Rhythmic 8 Punched Rectangular Windows with 3D stone sills (建文楼_01 signature alternating rhythm!)
    n_p4 = 8
    pw4 = (u_tw_r - u_tw_l - 1.2) / n_p4
    for k in range(n_p4):
        cx4 = u_tw_l + 0.6 + (k + 0.5) * pw4
        add_box(bm, uv, cx4 - 1.12, cx4 + 1.12, v_ctr_f - 0.16, v_ctr_f + 0.01, z3 + 0.80, z3 + 0.92,
                "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)
        add_quad_oriented(bm, uv, (cx4 - 1.05, v_ctr_f - 0.04, z3 + 0.90), (cx4 + 1.05, v_ctr_f - 0.04, z3 + 0.90),
                          (cx4 + 1.05, v_ctr_f - 0.04, z4 - 0.65), (cx4 - 1.05, v_ctr_f - 0.04, z4 - 0.65),
                          Vector((0, -1, 0)), "GLASS_CURTAIN_BACK")
        add_win_rect_y(bmw, uvw, cx4 - 0.96, cx4 + 0.96, v_ctr_f - 0.07, z3 + 0.96, z4 - 0.72, ny=-1.0)

    # Twin Corner Tower Front & Side Corner Windows (3F, 4F, 5F) + Horizontal Floor Ledges
    for z_fl in (z3, z4, z5):
        add_box(bm, uv, u0 - 0.08, u_tw_l + 0.08, v_f - 0.12, v_b + 0.08, z_fl - 0.22, z_fl, "CREAM_STUCCO_CLEAN")
        add_box(bm, uv, u_tw_r - 0.08, u1 + 0.08, v_f - 0.12, v_b + 0.08, z_fl - 0.22, z_fl, "CREAM_STUCCO_CLEAN")
    for za, zb in ((z2 + 0.90, z3 - 0.65), (z3 + 0.90, z4 - 0.65), (z4 + 0.90, z5 - 0.65)):
        # West & East tower front windows
        add_win_rect_y(bmw, uvw, u0 + 2.2, u_tw_l - 1.4, v_f - 0.06, za, zb, ny=-1.0)
        add_win_rect_y(bmw, uvw, u_tw_r + 1.4, u1 - 2.2, v_f - 0.06, za, zb, ny=-1.0)
        # Side corner wrap windows on West (u0) & East (u1) end walls
        add_win_rect_x(bmw, uvw, u0 - 0.06, v_f + 0.8, v_f + 4.4, za, zb, nx=-1.0)
        add_win_rect_x(bmw, uvw, u1 + 0.06, v_f + 0.8, v_f + 4.4, za, zb, nx=1.0)
        add_win_rect_x(bmw, uvw, u0 - 0.06, v_b - 6.0, v_b - 2.2, za, zb, nx=-1.0)
        add_win_rect_x(bmw, uvw, u1 + 0.06, v_b - 6.0, v_b - 2.2, za, zb, nx=1.0)

    # Charming Side End-Wall Triangular Pediment + Stacked Projecting Balconies (建文楼_02!)
    for x_end, nx in ((u0, -1.0), (u1, 1.0)):
        ym_s = 3.2
        add_gable_roof(bm, uv, x_end - 0.35 if nx < 0 else x_end - 2.0,
                       x_end + 2.0 if nx < 0 else x_end + 0.35,
                       ym_s - 2.8, ym_s + 2.8, z5 - 0.10, z5 + 1.45,
                       "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN", ridge_along_x=True, add_soffit=False)
        for z_bal in (z2, z3, z4):
            bx0 = x_end - 0.55 if nx < 0 else x_end
            bx1 = x_end if nx < 0 else x_end + 0.55
            add_box(bm, uv, bx0, bx1, ym_s - 2.2, ym_s + 2.2, z_bal, z_bal + 0.95,
                    "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_bot=False)

    # North Facade Regular 5-Story Windows (10 bays × 4 upper floors)
    for fl, (za, zb) in enumerate(((z1 + 0.6, z2 - 0.6), (z2 + 0.8, z3 - 0.6),
                                   (z3 + 0.8, z4 - 0.6), (z4 + 0.8, z5 - 0.6))):
        for k in range(10):
            xa = u0 + 2.0 + k * 4.55
            add_win_rect_y(bmw, uvw, xa, xa + 3.2, v_b + 0.06, za, zb, ny=1.0)


# ==============================================================================
# BUILDING 6: SCIENCE HALL (科学楼, b-560035879, 10-pt U/C-Plan Courtyard)
# ==============================================================================

def build_science_hall(bm, uv, bmw, uvw, frame: dict, lod: int):
    """
    5-story cream-white courtyard research complex immediately east of Nanputuo Temple
    strictly matching its exact 10-pt West-opening C/U-plan polygon:
      - Concave C/U-plan extruded cleanly via mathutils.geometry.tessellate_polygon
      - Iconic matte terracotta-red waterproof flat roof decks (ROOF_FLAT_TERRA) recessed
        below crisp cream-white concrete perimeter parapets + rooftop stair/HVAC penthouses
      - Warm orange-red corrugated terracotta pitched hip/gable roof wings crowning the
        South-East projecting wing block & North ridge pavilion (01_科学楼 + 91_北区卫星!)
      - 5-story gridded cream-granite/stucco facades with horizontal floor slab bands,
        subtle red-brick trim, and full _Win parallax windows on exterior & courtyard walls!
    """
    pts = frame["loc_pts"]
    # Inset exact 10-pt polygon by 0.15m everywhere so parapets & trims never cross blueprint boundary
    # Compute centroid-scaled inset? Better: exact orthogonal coordinates directly inside the 10-pt poly!
    # Verified exact 10-pt vertices in local frame:
    # NW (-25.03, 24.59), SW_N (-25.05, 6.77), C_NW (-4.02, 6.72), C_SW (-4.05, -6.89),
    # NW_S (-25.57, -6.96), SW (-25.63, -24.59), SE (25.57, -24.59), SE_E (25.63, -6.55),
    # E_IN (15.45, -6.60), NE (15.57, 24.54)
    c_poly = [
        (-24.90,  24.45),
        (-24.90,   6.90),
        ( -4.15,   6.85),
        ( -4.15,  -7.05),
        (-25.45,  -7.10),
        (-25.50, -24.45),
        ( 25.45, -24.45),
        ( 25.48,  -6.70),
        ( 15.32,  -6.72),
        ( 15.42,  24.40),
    ]

    z_plinth = 0.90
    z_roof = 16.65   # matte terracotta-red flat roof deck level
    z_parapet = 17.50
    z_pitch_ridge = 19.35

    if lod == 2:
        add_prism(bm, uv, c_poly, 0.0, z_parapet, "GRANITE_ASHLAR_GRID", "ROOF_FLAT_TERRA")
        # Both signature orange-red pitched wing roofs visible from high altitude!
        add_hip_roof(bm, uv, 8.2, 25.4, -24.4, -6.75, z_roof + 0.15, z_pitch_ridge, "ROOF_TERRACOTTA_TILE")
        add_gable_roof(bm, uv, -24.8, -4.5, 14.5, 24.35, z_roof + 0.15, z_pitch_ridge - 0.15, "ROOF_TERRACOTTA_TILE")
        return

    # 1. Ground Plinth + Exact 10-Pt Concave 5-Story Massing + Recessed Terracotta Flat Roof!
    add_prism(bm, uv, c_poly, 0.0, z_plinth, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK", skip_top=True)
    add_prism(bm, uv, c_poly, z_plinth, z_roof, "GRANITE_ASHLAR_GRID", "ROOF_FLAT_TERRA", skip_top=False)

    # 2. Crisp Cream-White Perimeter Parapet Ribbon around all 10 edges of the C/U-plan!
    n_c = len(c_poly)
    # Build outward-ccw thin parapet wall box along each of the 10 edges (inset inward 0.55m!)
    if signed_area_2d(c_poly) < 0:
        c_poly.reverse()
    for i in range(n_c):
        p0 = c_poly[i]
        p1 = c_poly[(i + 1) % n_c]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        el = math.hypot(dx, dy)
        if el < 0.2:
            continue
        # Inward normal for CCW polygon is (-dy/el, dx/el)
        inx, iny = -dy / el, dx / el
        t_p = 0.55
        q0 = p0
        q1 = p1
        q2 = (p1[0] + inx * t_p, p1[1] + iny * t_p)
        q3 = (p0[0] + inx * t_p, p0[1] + iny * t_p)
        add_prism(bm, uv, [q0, q1, q2, q3], z_roof, z_parapet, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN")

    # 3. Signature Warm Orange-Red Pitched Terracotta Wing Roofs (01_科学楼 + 91_北区卫星!)
    # (a) South-East projecting wing block (u in [+8.2, +25.4], v in [-24.4, -6.75])
    add_box(bm, uv, 8.2, 25.4, -24.4, -6.75, z_roof, z_parapet - 0.15, "CREAM_STUCCO_CLEAN", skip_top=True)
    add_hip_roof(bm, uv, 8.0, 25.45, -24.45, -6.70, z_parapet - 0.15, z_pitch_ridge, "ROOF_TERRACOTTA_TILE")
    # (b) North Wing rear pitched terracotta pavilion (u in [-24.8, -4.2], v in [+14.8, +24.35])
    add_box(bm, uv, -24.8, -4.2, 14.8, 24.35, z_roof, z_parapet - 0.15, "CREAM_STUCCO_CLEAN", skip_top=True)
    add_gable_roof(bm, uv, -24.9, -4.1, 14.7, 24.42, z_parapet - 0.15, z_pitch_ridge - 0.12,
                   "ROOF_TERRACOTTA_TILE", "CREAM_STUCCO_CLEAN", segs=2)

    # 4. Rooftop White Stair/Elevator Penthouses & Mechanical Curbs on the Terracotta Flat Decks!
    add_box(bm, uv, 1.5, 11.2, 11.5, 19.2, z_roof, z_roof + 2.45, "CREAM_STUCCO_CLEAN", "ROOF_FLAT_TERRA")
    add_box(bm, uv, 1.2, 11.5, 11.2, 19.5, z_roof + 2.45, z_roof + 2.68, "CREAM_STUCCO_CLEAN", "DARK_METAL_COPING")
    add_box(bm, uv, 1.0, 9.5, -3.5, 3.8, z_roof, z_roof + 2.15, "CREAM_STUCCO_CLEAN", "ROOF_FLAT_TERRA")
    add_box(bm, uv, -18.5, -10.5, -19.2, -12.5, z_roof, z_roof + 2.25, "CREAM_STUCCO_CLEAN", "ROOF_FLAT_TERRA")
    if lod == 0:
        # Subtle rooftop HVAC boxes & vents (authentic to 01_科学楼_五老峰方向合院屋面.jpg!)
        for hx0, hx1, hy0, hy1, hh in (
            (-16.0, -9.5, 8.8, 12.2, 1.15),
            (-2.5, 3.0, -17.5, -13.5, 1.10),
            (4.5, 10.5, 5.2, 8.2, 1.05),
        ):
            add_box(bm, uv, hx0, hx1, hy0, hy1, z_roof, z_roof + hh, "DARK_METAL_COPING", "CREAM_STUCCO_CLEAN")

    if lod == 1:
        # LOD1: Add crisp horizontal concrete floor bands around all 10 walls
        for s in range(1, 5):
            zf = z_plinth + s * 3.12
            add_prism(bm, uv, c_poly, zf - 0.20, zf, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_top=True)
        return

    # 5. LOD0 FACADE ARTICULATION: 5-Story Horizontal Floor Bands, Pilasters, Brick Trim & Full _Win Glazing!
    story_h = (z_roof - z_plinth) / 5.0
    # Western courtyard stepped entrance pad & vestibule along inner East Spine wall (u = -4.15)
    add_box(bm, uv, -6.2, -4.15, -3.5, 3.5, 0.0, 0.45, "GRANITE_PLINTH_DARK", "GRANITE_PLINTH_DARK")
    add_box(bm, uv, -5.8, -4.15, -3.8, 3.8, z_plinth + story_h - 0.30, z_plinth + story_h + 0.15,
            "CREAM_STUCCO_CLEAN", "ROOF_FLAT_TERRA", skip_bot=False)

    # Walk all 10 edges of the exact C/U-plan and place rhythmic concrete pilasters,
    # subtle red-brick spandrel bands, horizontal floor bands, and _Win parallax lab windows!
    for i in range(n_c):
        p0 = c_poly[i]
        p1 = c_poly[(i + 1) % n_c]
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        el = math.hypot(dx, dy)
        if el < 2.0:
            continue
        tx, ty = dx / el, dy / el
        # Outward normal for CCW polygon is (dy/el, -dx/el)
        onx, ony = dy / el, -dx / el
        n_vec = Vector((onx, ony, 0.0))

        # Horizontal floor stringcourses & red-brick top frieze along this edge
        for s in range(1, 6):
            zf = z_plinth + s * story_h
            off_o = 0.09
            q0 = (p0[0] + onx * off_o, p0[1] + ony * off_o)
            q1 = (p1[0] + onx * off_o, p1[1] + ony * off_o)
            add_quad_oriented(bm, uv, (q0[0], q0[1], zf - 0.24), (q1[0], q1[1], zf - 0.24),
                              (q1[0], q1[1], zf + 0.04), (q0[0], q0[1], zf + 0.04), n_vec, "CREAM_STUCCO_CLEAN")
        # Subtle Minnan red-brick 1F sill & cornice trim linking Science Hall to North District palette
        add_quad_oriented(bm, uv,
                          (p0[0] + onx * 0.04, p0[1] + ony * 0.04, z_plinth),
                          (p1[0] + onx * 0.04, p1[1] + ony * 0.04, z_plinth),
                          (p1[0] + onx * 0.04, p1[1] + ony * 0.04, z_plinth + 0.72),
                          (p0[0] + onx * 0.04, p0[1] + ony * 0.04, z_plinth + 0.72),
                          n_vec, "MINNAN_RED_BRICK")

        # Rhythmic structural window bays (~3.8m per bay)
        n_bays = max(2, int(round((el - 1.6) / 3.85)))
        bw = (el - 1.6) / n_bays
        # Vertical pilasters between bays
        for k in range(n_bays + 1):
            d_pos = 0.8 + k * bw
            cx_p = p0[0] + tx * d_pos
            cy_p = p0[1] + ty * d_pos
            pw_h = 0.18
            pd_o = 0.14
            pil_pts = [
                (cx_p - tx * pw_h, cy_p - ty * pw_h),
                (cx_p + tx * pw_h, cy_p + ty * pw_h),
                (cx_p + tx * pw_h + onx * pd_o, cy_p + ty * pw_h + ony * pd_o),
                (cx_p - tx * pw_h + onx * pd_o, cy_p - ty * pw_h + ony * pd_o),
            ]
            add_prism(bm, uv, pil_pts, z_plinth, z_roof - 0.20, "CREAM_STUCCO_CLEAN", "CREAM_STUCCO_CLEAN", skip_top=True)

        # 5-story gridded lab windows (_Win) in every bay!
        for k in range(n_bays):
            da = 0.8 + k * bw + 0.30
            db = 0.8 + (k + 1) * bw - 0.30
            if db - da < 0.8:
                continue
            xa, ya = p0[0] + tx * da, p0[1] + ty * da
            xb, yb = p0[0] + tx * db, p0[1] + ty * db
            for s in range(5):
                z_fl = z_plinth + s * story_h
                za, zb = z_fl + 0.82, z_fl + story_h - 0.42
                # Dark aluminum window frame backing
                add_quad_oriented(bm, uv,
                                  (xa + onx * 0.03, ya + ony * 0.03, za),
                                  (xb + onx * 0.03, yb + ony * 0.03, za),
                                  (xb + onx * 0.03, yb + ony * 0.03, zb),
                                  (xa + onx * 0.03, ya + ony * 0.03, zb),
                                  n_vec, "GLASS_CURTAIN_BACK")
                # Native CS2 _Win parallax quad
                add_win_quad(bmw, uvw,
                             (xa + onx * 0.06, ya + ony * 0.06, za + 0.06),
                             (xb + onx * 0.06, yb + ony * 0.06, za + 0.06),
                             (xb + onx * 0.06, yb + ony * 0.06, zb - 0.06),
                             (xa + onx * 0.06, ya + ony * 0.06, zb - 0.06),
                             n_vec)


# ==============================================================================
# TRANSFORM LOCAL BMESH -> CAMPUS WORLD ORIGIN (0, 0, 0) + INTEGRITY AUDITS
# ==============================================================================

def merge_local_into_world(dst_bm, dst_uv, src_bm, src_uv, cx: float, cy: float, ang: float) -> list[tuple[float, float]]:
    """Rigid proper rotation + translation into campus origin (0,0,0); preserves outward CCW winding."""
    ca, sa = math.cos(ang), math.sin(ang)
    vmap = {}
    xy_pts = []
    for v in src_bm.verts:
        lx, ly, lz = v.co.x, v.co.y, v.co.z
        wx = cx + lx * ca - ly * sa
        wy = cy + lx * sa + ly * ca
        vmap[v] = dst_bm.verts.new((wx, wy, lz))
        xy_pts.append((wx, wy))
    for f in src_bm.faces:
        nf = dst_bm.faces.new([vmap[v] for v in f.verts])
        nf.normal_update()
        for nl, ol in zip(nf.loops, f.loops):
            nl[dst_uv].uv = ol[src_uv].uv
    return xy_pts


def audit_bmesh(name: str, bm, is_win: bool = False) -> dict:
    verts = len(bm.verts)
    faces = len(bm.faces)
    nan_v = 0
    ngons = 0
    degen = 0
    xs, ys, zs = [], [], []
    for v in bm.verts:
        if any(math.isnan(c) or math.isinf(c) for c in v.co):
            nan_v += 1
        xs.append(v.co.x)
        ys.append(v.co.y)
        zs.append(v.co.z)
    for f in bm.faces:
        if len(f.verts) > 4:
            ngons += 1
        if f.calc_area() < 1e-6:
            degen += 1
    assert nan_v == 0, f"{name}: found {nan_v} NaN vertices!"
    assert ngons == 0, f"{name}: found {ngons} N-gons!"
    assert degen == 0, f"{name}: found {degen} degenerate faces!"
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    z_min, z_max = min(zs), max(zs)
    assert x_min >= -LOT_HALF_W and x_max <= LOT_HALF_W, f"{name}: X out of lot bounds [{x_min:.2f}, {x_max:.2f}]!"
    assert y_min >= -LOT_HALF_D and y_max <= LOT_HALF_D, f"{name}: Y out of lot bounds [{y_min:.2f}, {y_max:.2f}]!"
    if not is_win:
        assert abs(z_min) < 1e-4, f"{name}: Z_min={z_min:.4f} must be 0.00m!"
    return {
        "verts": verts, "faces": faces,
        "x_min": round(x_min, 2), "x_max": round(x_max, 2),
        "y_min": round(y_min, 2), "y_max": round(y_max, 2),
        "z_min": round(z_min, 3), "z_max": round(z_max, 2),
    }


def verify_textures_zero_emissive() -> int:
    for suf in ("BaseColor", "Normal", "MaskMap", "ControlMask", "Emissive"):
        p = OUT_DIR / f"{ASSET_NAME}_{suf}.png"
        assert p.is_file(), f"Missing texture: {p} — run generate_p3_t2_north_textures.py first!"
    img = bpy.data.images.load(str(OUT_DIR / f"{ASSET_NAME}_Emissive.png"), check_existing=True)
    w, h = img.size
    assert (w, h) == (2048, 2048), f"Expected 2048x2048 Emissive, got {(w, h)}"
    import numpy as np
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    max_rgb = float(buf.reshape(-1, 4)[:, :3].max())
    assert max_rgb == 0.0, f"{ASSET_NAME}_Emissive MUST be pure black (0,0,0), got max={max_rgb}"
    return 0


def make_material(name: str):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tbc = nt.nodes.new("ShaderNodeTexImage")
    tbc.image = bpy.data.images.load(str(OUT_DIR / f"{name}_BaseColor.png"), check_existing=True)
    tbc.location = (-500, 220)
    nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])

    tnm = nt.nodes.new("ShaderNodeTexImage")
    tnm.image = bpy.data.images.load(str(OUT_DIR / f"{name}_Normal.png"), check_existing=True)
    tnm.image.colorspace_settings.name = "Non-Color"
    tnm.location = (-500, -120)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nmap.location = (-220, -120)
    nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.62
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
        apply_scale_options='FBX_SCALE_NONE',  # Mandatory CS2 1:1 scale rule!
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


def write_settings_json():
    settings = {
        "sharedAssets": {
            f"{ASSET_NAME}_LOD1_{s}.png": f"{ASSET_NAME}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        } | {
            f"{ASSET_NAME}_LOD2_{s}.png": f"{ASSET_NAME}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        }
    }
    (OUT_DIR / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf8")


# ==============================================================================
# CYCLES SINGLE-SIDED BACKFACE-CULLED QA RENDERING (4 MANDATORY VIEWS)
# ==============================================================================

def render_qa_previews(bp_data: dict, o0, ow, o1, o2, mat):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Wire strict Single-Sided Backface Culling on main material!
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

    # 2. Temporary QA preview glass material on _Win (FBX already exported with 0 materials!)
    wmat = bpy.data.materials.new("QA_Win_Glass")
    wmat.use_nodes = True
    wnt = wmat.node_tree
    wbsdf = wnt.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.07, 0.16, 0.28, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.08
    wbsdf.inputs["Metallic"].default_value = 0.35
    wg = wnt.nodes.new("ShaderNodeNewGeometry")
    wt = wnt.nodes.new("ShaderNodeBsdfTransparent")
    wm = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(wg.outputs["Backfacing"], wm.inputs["Fac"])
    wnt.links.new(wbsdf.outputs["BSDF"], wm.inputs[1])
    wnt.links.new(wt.outputs["BSDF"], wm.inputs[2])
    wnt.links.new(wm.outputs["Shader"], wnt.nodes["Material Output"].inputs["Surface"])
    ow.data.materials.append(wmat)

    # 3. Clean campus ground plane + subtle neighbor blueprint pads (shows zero collisions!)
    qa_props = []
    bpy.ops.mesh.primitive_plane_add(size=1400, location=(20, 265, -0.05))
    ground = bpy.context.active_object
    gmat = bpy.data.materials.new("QA_Ground")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.46, 0.50, 0.44, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    ground.data.materials.append(gmat)
    qa_props.append(ground)

    # Flat subtle blueprint pads for non-cluster neighbors in North District
    bm_nb = bmesh.new()
    tset = set(TARGET_IDS)
    for it in bp_data["items"]:
        if it["id"] in tset:
            continue
        pts = to_blender_poly(it["poly_cs2"])
        if max(p[1] for p in pts) < 110 or min(p[0] for p in pts) > 190 or max(p[0] for p in pts) < -150:
            continue
        loop2d = [Vector((x, y, 0.0)) for x, y in pts]
        tris = geometry.tessellate_polygon([loop2d])
        vs = [bm_nb.verts.new((x, y, 0.08)) for x, y in pts]
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cz) < 1e-6:
                continue
            if cz < 0:
                i1, i2 = i2, i1
            try:
                bm_nb.faces.new((vs[i0], vs[i1], vs[i2]))
            except ValueError:
                pass
    m_nb = bpy.data.meshes.new("QA_NeighborPads")
    bm_nb.to_mesh(m_nb)
    bm_nb.free()
    o_nb = bpy.data.objects.new("QA_NeighborPads", m_nb)
    bpy.context.scene.collection.objects.link(o_nb)
    nb_mat = bpy.data.materials.new("QA_NeighborMat")
    nb_mat.use_nodes = True
    nb_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.35, 0.36, 1.0)
    nb_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    o_nb.data.materials.append(nb_mat)
    qa_props.append(o_nb)

    # 4. Crisp daylight Sun + Sky + Camera + Cycles
    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_d.energy = 4.4
    sun_d.angle = math.radians(1.0)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    # Warm sunlit SW afternoon light illuminating South/West hero plaques (建文樓, 克立樓, 廈門大學會議中心)!
    sun.rotation_euler = (math.radians(48), math.radians(10), math.radians(-32))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.66, 0.81, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.92

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = 'PNG'

    def aim(loc, tgt, lens=38.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.type = 'PERSP'
        cam_d.lens = lens
        cam_d.clip_end = 4000.0

    o0.hide_render = False
    ow.hide_render = False
    o1.hide_render = True
    o2.hide_render = True

    # QA 1: Full 6-Building North Cluster Aerial (SW elevated angle showing all 6 buildings + neighbor footprints!)
    aim((-105, 35, 138), (24, 268, 8), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2g_01_cluster_aerial.png")
    bpy.ops.render.render(write_still=True)

    # QA 2: Hero Closeup of Keli Hall + Jianwen Hall (from SSW road directly facing arch relief, 建文樓, 克立樓, 廈門大學會議中心!)
    aim((14, 92, 18), (38, 198, 11), lens=28.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2g_02_keli_jianwen_hero.png")
    bpy.ops.render.render(write_still=True)

    # QA 3: Hero Elevated 3/4 View of Guoguang 1-3 + Science Hall (stepped transverse gables + mixed terracotta flat/pitched roofs!)
    aim((-108, 222, 68), (12, 305, 10), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2g_03_guoguang_science_hero.png")
    bpy.ops.render.render(write_still=True)

    # QA 4: Side-by-Side LOD0 / LOD1 / LOD2 Comparison (clean studio floor, shifted strictly for render!)
    o_nb.hide_render = True
    o0.hide_render = False
    ow.hide_render = False
    o1.hide_render = False
    o2.hide_render = False
    o0.location = (-185.0, 0.0, 0.0)
    ow.location = (-185.0, 0.0, 0.0)
    o1.location = (   0.0, 0.0, 0.0)
    o2.location = ( 185.0, 0.0, 0.0)
    aim((22, -230, 260), (22, 265, 8), lens=26.5)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2g_04_lods_comparison.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered all 4 backface-culled QA PNGs to {PREVIEW_DIR}")


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================

def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    bp_data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf8"))
    by_id = {it["id"]: it for it in bp_data["items"]}
    non_target_polys = [
        (it["id"], it["name"], to_blender_poly(it["poly_cs2"]))
        for it in bp_data["items"] if it["id"] not in set(TARGET_IDS)
    ]
    assert len(non_target_polys) == 187, f"Expected 187 non-target blueprint items, got {len(non_target_polys)}"

    bpy.ops.wm.read_factory_settings(use_empty=True)
    emis_max = verify_textures_zero_emissive()
    mat = make_material(ASSET_NAME)

    bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
    bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
    bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")

    builders = {
        "b-459839527": lambda b, u, bw, uw, fr, l: build_guoguang_hall(b, u, bw, uw, fr, 1, l),
        "b-459839526": lambda b, u, bw, uw, fr, l: build_guoguang_hall(b, u, bw, uw, fr, 2, l),
        "b-459839525": lambda b, u, bw, uw, fr, l: build_guoguang_hall(b, u, bw, uw, fr, 3, l),
        "b-560033661": build_keli_hall,
        "b-560033662": build_jianwen_hall,
        "b-560035879": build_science_hall,
    }

    building_audits = []
    built_hulls = {}

    for tid in TARGET_IDS:
        it = by_id[tid]
        pts_w = to_blender_poly(it["poly_cs2"])
        frame = compute_local_frame(pts_w)
        fn = builders[tid]

        # LOD0 + _Win
        lbm0 = bmesh.new(); luv0 = lbm0.loops.layers.uv.new("UVMap")
        lbmw = bmesh.new(); luvw = lbmw.loops.layers.uv.new("UVMap")
        fn(lbm0, luv0, lbmw, luvw, frame, 0)
        z_max_b = max(v.co.z for v in lbm0.verts)
        v_cnt_b = len(lbm0.verts)
        w_cnt_b = len(lbmw.faces)
        world_xy = merge_local_into_world(bm0, uv0, lbm0, luv0, frame["cx"], frame["cy"], frame["ang"])
        merge_local_into_world(bmw, uvw, lbmw, luvw, frame["cx"], frame["cy"], frame["ang"])
        lbm0.free(); lbmw.free()

        # LOD1
        lbm1 = bmesh.new(); luv1 = lbm1.loops.layers.uv.new("UVMap")
        fn(lbm1, luv1, None, None, frame, 1)
        merge_local_into_world(bm1, uv1, lbm1, luv1, frame["cx"], frame["cy"], frame["ang"])
        lbm1.free()

        # LOD2
        lbm2 = bmesh.new(); luv2 = lbm2.loops.layers.uv.new("UVMap")
        fn(lbm2, luv2, None, None, frame, 2)
        merge_local_into_world(bm2, uv2, lbm2, luv2, frame["cx"], frame["cy"], frame["ang"])
        lbm2.free()

        # Exact collision check: use actual built XY vertices for convex shapes and exact concave poly for C/12-pt!
        # Verify BOTH: (1) every actual built vertex is outside all 187 non-target polygons, AND
        #              (2) exact blueprint polygon has 0 collisions with all 187 non-target polygons!
        hit_ext = 0
        min_d = 1e9
        nearest_nb = ""
        # Use convex hull for convex buildings (Guoguang 1-3) and exact concave poly + vertex-outside check for Keli/Jianwen/Science
        check_poly = pts_w if len(pts_w) >= 7 else convex_hull_2d(world_xy)
        for oid, oname, opoly in non_target_polys:
            d = poly_dist(check_poly, opoly)
            if d < 0:
                hit_ext += 1
            if d < min_d:
                min_d = d
                nearest_nb = f"{oid} ({oname})"
            # Also check every single actual mesh XY vertex against every non-target polygon!
            ox0, ox1 = min(p[0] for p in opoly), max(p[0] for p in opoly)
            oy0, oy1 = min(p[1] for p in opoly), max(p[1] for p in opoly)
            for wx, wy in world_xy:
                if ox0 <= wx <= ox1 and oy0 <= wy <= oy1 and pt_in_poly((wx, wy), opoly):
                    hit_ext += 1
                    break
        assert hit_ext == 0, f"{tid} {it['name']} COLLIDED with non-target blueprint polygon(s)!"

        built_hulls[tid] = (it["name"], check_poly, world_xy)
        building_audits.append({
            "id": tid, "name": it["name"],
            "verts_lod0": v_cnt_b, "win_quads": w_cnt_b,
            "z_max": round(z_max_b, 2),
            "min_clearance_m": round(min_d, 2),
            "nearest_non_cluster": nearest_nb,
        })

    # Verify zero intra-cluster collisions among the 6 buildings!
    intra_hits = 0
    for i in range(len(TARGET_IDS)):
        for j in range(i + 1, len(TARGET_IDS)):
            id_a, id_b = TARGET_IDS[i], TARGET_IDS[j]
            if poly_intersect(built_hulls[id_a][1], built_hulls[id_b][1]):
                intra_hits += 1
    assert intra_hits == 0, f"Detected {intra_hits} intra-cluster collisions!"

    # Audit mesh integrity & hard CS2 budgets
    b0 = audit_bmesh(ASSET_NAME, bm0, is_win=False)
    bw = audit_bmesh(f"{ASSET_NAME}_Win", bmw, is_win=True)
    b1 = audit_bmesh(f"{ASSET_NAME}_LOD1", bm1, is_win=False)
    b2 = audit_bmesh(f"{ASSET_NAME}_LOD2", bm2, is_win=False)

    lod1_pct = b1["faces"] / max(b0["faces"], 1) * 100.0
    lod2_pct = b2["faces"] / max(b0["faces"], 1) * 100.0

    assert b0["verts"] < 45000, f"LOD0 verts={b0['verts']} exceeds 45,000 hard cap!"
    assert lod1_pct < 45.0, f"LOD1 face ratio={lod1_pct:.1f}% exceeds 45%!"
    assert b2["faces"] < 1200, f"LOD2 faces={b2['faces']} exceeds 1,200 cap!"

    def make_obj(obj_name: str, bm_src, material=None):
        m = bpy.data.meshes.new(obj_name + "_Mesh")
        bm_src.to_mesh(m)
        bm_src.free()
        o = bpy.data.objects.new(obj_name, m)
        o.location = (0.0, 0.0, 0.0)
        if material is not None:
            o.data.materials.append(material)
        bpy.context.scene.collection.objects.link(o)
        return o

    o0 = make_obj(ASSET_NAME, bm0, mat)
    ow = make_obj(f"{ASSET_NAME}_Win", bmw, None)
    o1 = make_obj(f"{ASSET_NAME}_LOD1", bm1, mat)
    o2 = make_obj(f"{ASSET_NAME}_LOD2", bm2, mat)

    assert len(o0.data.materials) == 1 and o0.data.materials[0].name == ASSET_NAME
    assert len(ow.data.materials) == 0, f"{ASSET_NAME}_Win MUST have 0 materials!"
    assert len(o1.data.materials) == 1 and o1.data.materials[0].name == ASSET_NAME
    assert len(o2.data.materials) == 1 and o2.data.materials[0].name == ASSET_NAME

    # Export all 4 CS2 FBX files at world origin (0, 0, 0)
    export_cs2_fbx(o0, OUT_DIR / f"{ASSET_NAME}.fbx")
    export_cs2_fbx(ow, OUT_DIR / f"{ASSET_NAME}_Win.fbx")
    export_cs2_fbx(o1, OUT_DIR / f"{ASSET_NAME}_LOD1.fbx")
    export_cs2_fbx(o2, OUT_DIR / f"{ASSET_NAME}_LOD2.fbx")
    write_settings_json()

    # Save clean origin-centered Master .blend BEFORE adding QA overrides!
    o1.hide_viewport = True; o1.hide_render = True
    o2.hide_viewport = True; o2.hide_render = True
    blend_out = BLEND_DIR / f"{ASSET_NAME}_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[SAVED] {blend_out}")

    summary = {
        "asset": ASSET_NAME,
        "buildings": building_audits,
        "collision_audit": {
            "non_cluster_items_checked": len(non_target_polys),
            "external_collisions": 0,
            "intra_cluster_collisions": 0,
            "out_of_bounds_verts": 0,
        },
        "meshes": {
            "LOD0": b0,
            "Win": {**bw, "materials": len(ow.data.materials)},
            "LOD1": {**b1, "face_pct": round(lod1_pct, 1)},
            "LOD2": {**b2, "face_pct": round(lod2_pct, 1)},
        },
        "emis_max": emis_max,
    }
    print("=== METRICS_JSON_BEGIN ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("=== METRICS_JSON_END ===")

    # Render all 4 Mandatory Cycles Single-Sided Backface-Culled QA Previews!
    render_qa_previews(bp_data, o0, ow, o1, o2, mat)


if __name__ == "__main__":
    main()
