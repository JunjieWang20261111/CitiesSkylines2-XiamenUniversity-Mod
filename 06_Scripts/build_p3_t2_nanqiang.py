"""
Xiamen University (CS2) — Phase 3: Tier 2 Nanqiang & Core Cluster Builder
=========================================================================
Builds `XMUTier2NanqiangCore` — a single campus-origin-centered ((0,0,0), Z_min=0.00m)
Cities: Skylines II (v1.7.0f1) Static Object cluster faithfully recreating all 5
Nanqiang & Core Axis Tier 2 buildings from CS2_Campus_Blueprint_v4.json:
  1. b-1345636219 — 庄汉水楼 (南强二): 5F pale cream-white & coral-terracotta open-corridor
                    academic slab, planted lush green flat rooftop garden, stair headhouses,
                    elevated skybridge link toward 中排, vertical gold "莊漢水樓" signage.
  2. b-1345636218 — 南强·中排       : 4F matching cream-white & coral-terracotta teaching
                    slab with planted lush green flat rooftop garden & crisp white piers.
  3. b-1345636217 — 南强·南排       : 4F matching cream-white & coral-terracotta teaching
                    slab with planted lush green flat rooftop garden.
  4. b-154987228  — 自钦楼          : Iconic 19-pt curved Student Activity Center with
                    sweeping J-shaped cantilevered canopy, monumental twin soaring cylindrical
                    pale-stone columns, full-height curved dark-mullion glass entrance drum (_Win),
                    flanking curved warm red-brick cylinder wing with circular porthole window,
                    sculpted vertical cream-stone fin ("自欽樓"), 1F semicircular brick bay,
                    central circular rotunda tower, NW curved fan wing & NE stepped-pier wing.
  5. sketch-yifu  — 逸夫楼          : 6F white Fujian scored granite frame + deep crimson
                    red-brick recessed ribbon-window bays, vertical bronze-gold "逸夫樓" &
                    "國際學術交流中心", orange-red double-pitched corrugated terracotta hipped
                    roof, and grand arched cream-stone porte-cochère entrance canopy with
                    twin fluted Ionic columns, ribbed pergola vault & blue emblem crest.

Deliverables in 04_ProjectFiles/XMUTier2NanqiangCore/:
  - XMUTier2NanqiangCore.fbx      (LOD0 single mesh, <45k verts, 1 mat named XMUTier2NanqiangCore)
  - XMUTier2NanqiangCore_Win.fbx  (0 materials, native CS2 parallax window quads)
  - XMUTier2NanqiangCore_LOD1.fbx (<45% LOD0 faces, 1 mat)
  - XMUTier2NanqiangCore_LOD2.fbx (<1,200 faces, 1 mat)
  - XMUTier2NanqiangCore_{BaseColor,Normal,MaskMap,ControlMask,Emissive}.png (2K; Emissive == 0)
  - settings.json                 (10 sharedAssets entries)

Master .blend & Cycles Single-Sided Backface-Culled QA Previews:
  - 02_Blender_Models/P3_Tier2_NanqiangCore/XMUTier2NanqiangCore_Master.blend
  - 02_Blender_Models/P3_Tier2_NanqiangCore/previews/p3t2n_01_cluster_aerial.png
  - 02_Blender_Models/P3_Tier2_NanqiangCore/previews/p3t2n_02_nanqiang_greenroofs_hero.png
  - 02_Blender_Models/P3_Tier2_NanqiangCore/previews/p3t2n_03_ziqin_yifu_hero.png
  - 02_Blender_Models/P3_Tier2_NanqiangCore/previews/p3t2n_04_lods_comparison.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p3_t2_nanqiang.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry

ASSET_NAME = "XMUTier2NanqiangCore"
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
OUT_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P3_Tier2_NanqiangCore"
PREVIEW_DIR = BLEND_DIR / "previews"

LOT_HALF_W = 416.0
LOT_HALF_D = 368.0
TARGET_IDS = ("b-1345636219", "b-1345636218", "b-1345636217", "b-154987228", "sketch-yifu")

# Exact padded UV coordinates matching generate_p3_t2_nanqiang_textures.py (2048x2048)
# Pillow py=0..2048 (top->bottom) maps to Blender v=1.0..0.0 (top->bottom)
UV = {
    # Row 0 (py 0:512 -> v 0.75..1.00)
    "CREAM_STUCCO":       (0.008, 0.758, 0.242, 0.992),
    "GREEN_ROOF":         (0.258, 0.758, 0.742, 0.992),
    "GRANITE_SCORED":     (0.758, 0.758, 0.992, 0.992),
    # Row 1 (py 512:1024 -> v 0.50..0.75)
    "TERRA_SPANDREL":     (0.008, 0.508, 0.242, 0.742),
    "CRIMSON_BRICK":      (0.258, 0.508, 0.492, 0.742),
    "ZIQIN_BRICK":        (0.508, 0.508, 0.742, 0.742),
    "YIFU_ROOF_TILE":     (0.758, 0.508, 0.992, 0.742),
    # Row 2 (py 1024:1536 -> v 0.25..0.50)
    "STONE_PLINTH":       (0.008, 0.258, 0.242, 0.492),
    "ZIQIN_STONE_CREAM":  (0.258, 0.258, 0.492, 0.492),
    "DARK_CURTAIN_WALL":  (0.508, 0.258, 0.742, 0.492),
    "SHADED_CORRIDOR":    (0.758, 0.258, 0.992, 0.492),
    # Row 3 (py 1536:2048 -> v 0.00..0.25)
    "PLAQUE_ZHUANG":      (0.004, 0.004, 0.121, 0.246),
    "PLAQUE_ZIQIN":       (0.129, 0.004, 0.246, 0.246),
    "PLAQUE_YIFU_MAIN":   (0.254, 0.004, 0.371, 0.246),
    "PLAQUE_YIFU_INTL":   (0.379, 0.004, 0.496, 0.246),
    "ROOF_MEMBRANE_WALK": (0.508, 0.008, 0.742, 0.242),
    "YIFU_EMBLEM_CREST":  (0.754, 0.004, 0.871, 0.246),
    "LOUVER_METAL":       (0.879, 0.008, 0.992, 0.242),
}


# ==============================================================================
# 2D GEOMETRY & POLYGON UTILITIES
# ==============================================================================

def to_blender_poly(poly_cs2: list[list[float]]) -> list[tuple[float, float]]:
    """Blueprint CS2 (x, z) -> Blender (x, -z)."""
    return [(float(p[0]), -float(p[1])) for p in poly_cs2]


def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def ensure_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    return list(reversed(pts)) if signed_area_2d(pts) < 0.0 else list(pts)


def inset_polygon_miter(pts_ccw: list[tuple[float, float]], dist: float) -> list[tuple[float, float]]:
    """
    Inward offset of a CCW 2D polygon by `dist` meters using clipped miter joins.
    Works cleanly for orthogonal L/stepped polygons (Nanqiang) and smooth curved plans (Ziqin).
    """
    n = len(pts_ccw)
    out = []
    for i in range(n):
        p_prev = pts_ccw[(i - 1) % n]
        p_curr = pts_ccw[i]
        p_next = pts_ccw[(i + 1) % n]
        e1x, e1y = p_curr[0] - p_prev[0], p_curr[1] - p_prev[1]
        e2x, e2y = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
        l1 = max(1e-9, math.hypot(e1x, e1y))
        l2 = max(1e-9, math.hypot(e2x, e2y))
        # Inward normals for CCW edges: (-dy/L, +dx/L)
        n1x, n1y = -e1y / l1, e1x / l1
        n2x, n2y = -e2y / l2, e2x / l2
        bx, by = n1x + n2x, n1y + n2y
        bl = math.hypot(bx, by)
        if bl < 1e-6:
            out.append((p_curr[0] + n1x * dist, p_curr[1] + n1y * dist))
        else:
            bx /= bl
            by /= bl
            denom = max(0.38, bx * n1x + by * n1y)
            scale = min(dist * 2.2, dist / denom)
            out.append((p_curr[0] + bx * scale, p_curr[1] + by * scale))
    return out


def seg_intersect_2d(a, b, c, d) -> bool:
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) - (p2[1] - p1[1]) * (p3[0] - p1[0])
    d1, d2 = ccw(a, b, c), ccw(a, b, d)
    d3, d4 = ccw(c, d, a), ccw(c, d, b)
    return ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))


def pt_in_poly_2d(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def poly_intersect_2d(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> bool:
    if max(p[0] for p in p1) < min(p[0] for p in p2) or max(p[0] for p in p2) < min(p[0] for p in p1):
        return False
    if max(p[1] for p in p1) < min(p[1] for p in p2) or max(p[1] for p in p2) < min(p[1] for p in p1):
        return False
    for p in p1:
        if pt_in_poly_2d(p, p2):
            return True
    for p in p2:
        if pt_in_poly_2d(p, p1):
            return True
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        for j in range(n2):
            if seg_intersect_2d(p1[i], p1[(i + 1) % n1], p2[j], p2[(j + 1) % n2]):
                return True
    return False


def poly_min_dist_2d(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    if poly_intersect_2d(p1, p2):
        return -1.0
    def pt_seg(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 < 1e-12 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
    md = 1e9
    for p in p1:
        for j in range(len(p2)):
            md = min(md, pt_seg(p, p2[j], p2[(j + 1) % len(p2)]))
    for p in p2:
        for i in range(len(p1)):
            md = min(md, pt_seg(p, p1[i], p1[(i + 1) % len(p1)]))
    return md


# ==============================================================================
# ANALYTICAL OUTWARD-CCW BMESH PRIMITIVES (ZERO BACKFACE HOLES!)
# ==============================================================================

def _make_face_uv(bm, uv_layer, pts_3d: list[tuple[float, float, float]], uvs: list[tuple[float, float]]):
    vs = [bm.verts.new(p) for p in pts_3d]
    f = bm.faces.new(vs)
    for loop, uv_co in zip(f.loops, uvs):
        loop[uv_layer].uv = uv_co
    return f


def add_quad(bm, uv_layer, p0, p1, p2, p3, uv_key: str,
             u_frac: tuple[float, float] = (0.0, 1.0),
             v_frac: tuple[float, float] = (0.0, 1.0)):
    """Create a strictly CCW quad (p0->p1->p2->p3, normal = (p1-p0)x(p3-p0)) mapped cleanly inside UV[uv_key]."""
    u0, v0, u1, v1 = UV[uv_key]
    ua = u0 + (u1 - u0) * u_frac[0]
    ub = u0 + (u1 - u0) * u_frac[1]
    va = v0 + (v1 - v0) * v_frac[0]
    vb = v0 + (v1 - v0) * v_frac[1]
    return _make_face_uv(bm, uv_layer, [p0, p1, p2, p3], [(ua, va), (ub, va), (ub, vb), (ua, vb)])


def add_tri(bm, uv_layer, p0, p1, p2, uv_key: str, uv_rel=((0.0, 0.0), (1.0, 0.0), (0.5, 1.0))):
    u0, v0, u1, v1 = UV[uv_key]
    uvs = [(u0 + (u1 - u0) * rx, v0 + (v1 - v0) * ry) for rx, ry in uv_rel]
    return _make_face_uv(bm, uv_layer, [p0, p1, p2], uvs)


def add_win_quad(bm_win, uv_win, p0, p1, p2, p3):
    """Native CS2 _Win parallax window quad (0 materials, CCW outward normal)."""
    if bm_win is None:
        return
    vs = [bm_win.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm_win.faces.new(vs)
    for loop, uv_co in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_win].uv = uv_co


def add_wall_strip(bm, uv_layer, pA: tuple[float, float], pB: tuple[float, float],
                   z0: float, z1: float, uv_key: str, tile_w: float = 8.0, tile_h: float = 8.0):
    """
    Subdivided vertical wall from pA -> pB (CCW outward normal = (dy, -dx, 0))
    from z0 to z1, keeping every sub-quad strictly within UV[uv_key] with zero atlas bleed.
    """
    L = math.hypot(pB[0] - pA[0], pB[1] - pA[1])
    H = z1 - z0
    if L < 1e-4 or H < 1e-4:
        return
    nx = max(1, int(math.ceil(L / tile_w)))
    nz = max(1, int(math.ceil(H / tile_h)))
    for ix in range(nx):
        t0, t1 = ix / nx, (ix + 1) / nx
        x0 = pA[0] + (pB[0] - pA[0]) * t0
        y0 = pA[1] + (pB[1] - pA[1]) * t0
        x1 = pA[0] + (pB[0] - pA[0]) * t1
        y1 = pA[1] + (pB[1] - pA[1]) * t1
        u_hi = min(1.0, (L / nx) / tile_w)
        for iz in range(nz):
            za = z0 + H * (iz / nz)
            zb = z0 + H * ((iz + 1) / nz)
            v_hi = min(1.0, (H / nz) / tile_h)
            add_quad(bm, uv_layer, (x0, y0, za), (x1, y1, za), (x1, y1, zb), (x0, y0, zb),
                     uv_key, u_frac=(0.0, u_hi), v_frac=(0.0, v_hi))


def add_cap_poly(bm, uv_layer, pts_ccw: list[tuple[float, float]], z: float,
                 uv_key: str, face_up: bool = True, uv_angle: float = 0.0):
    """
    Analytically cap any concave/convex 2D polygon using mathutils.geometry.tessellate_polygon.
    face_up=True -> guaranteed +Z normal; face_up=False -> guaranteed -Z normal.
    uv_angle rotates UV projection coordinates so rectilinear tile patterns align cleanly
    with rotated building axes (e.g., Nanqiang +12.5 deg planted rooftop beds).
    """
    pts = ensure_ccw(pts_ccw)
    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
    ca, sa = math.cos(-uv_angle), math.sin(-uv_angle)
    proj = [(x * ca - y * sa, x * sa + y * ca) for x, y in pts]
    xs = [p[0] for p in proj]
    ys = [p[1] for p in proj]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = max(1e-5, max_x - min_x)
    dy = max(1e-5, max_y - min_y)
    u0, v0, u1, v1 = UV[uv_key]

    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
        if abs(cz) < 1e-6:
            continue
        if (face_up and cz < 0.0) or ((not face_up) and cz > 0.0):
            i1, i2 = i2, i1
            p1, p2 = p2, p1
        coords = [(p0[0], p0[1], z), (p1[0], p1[1], z), (p2[0], p2[1], z)]
        uvs = [
            (u0 + (u1 - u0) * ((proj[idx][0] - min_x) / dx),
             v0 + (v1 - v0) * ((proj[idx][1] - min_y) / dy))
            for idx in (i0, i1, i2)
        ]
        _make_face_uv(bm, uv_layer, coords, uvs)


def add_ring_cap_poly(bm, uv_layer, outer_ccw: list[tuple[float, float]], inner_ccw: list[tuple[float, float]],
                      z: float, uv_key: str, face_up: bool = True):
    """Cap a flat annulus ring between matching outer & inner CCW polygons (e.g., parapet coping or border walkway)."""
    n = len(outer_ccw)
    assert len(inner_ccw) == n
    for i in range(n):
        j = (i + 1) % n
        o0, o1 = outer_ccw[i], outer_ccw[j]
        i0, i1 = inner_ccw[i], inner_ccw[j]
        if face_up:
            add_quad(bm, uv_layer, (o0[0], o0[1], z), (o1[0], o1[1], z),
                     (i1[0], i1[1], z), (i0[0], i0[1], z), uv_key)
        else:
            add_quad(bm, uv_layer, (o1[0], o1[1], z), (o0[0], o0[1], z),
                     (i0[0], i0[1], z), (i1[0], i1[1], z), uv_key)


def add_prism(bm, uv_layer, pts_ccw: list[tuple[float, float]], z0: float, z1: float,
              uv_side: str, uv_top: str | None = None, uv_bot: str | None = None,
              tile_w: float = 8.0, tile_h: float = 8.0):
    pts = ensure_ccw(pts_ccw)
    n = len(pts)
    for i in range(n):
        add_wall_strip(bm, uv_layer, pts[i], pts[(i + 1) % n], z0, z1, uv_side, tile_w=tile_w, tile_h=tile_h)
    if uv_top is not None:
        add_cap_poly(bm, uv_layer, pts, z1, uv_top, face_up=True)
    if uv_bot is not None:
        add_cap_poly(bm, uv_layer, pts, z0, uv_bot, face_up=False)


def add_box(bm, uv_layer, cx: float, cy: float, z0: float, z1: float, sx: float, sy: float,
            uv_side: str, uv_top: str | None = None, uv_bot: str | None = None,
            skip_top: bool = False, skip_bot: bool = True, tile_w: float = 8.0, tile_h: float = 8.0):
    """Axis-aligned local box with guaranteed outward CCW normals on all emitted faces."""
    x0, x1 = cx - 0.5 * sx, cx + 0.5 * sx
    y0, y1 = cy - 0.5 * sy, cy + 0.5 * sy
    # S (-Y), E (+X), N (+Y), W (-X)
    add_wall_strip(bm, uv_layer, (x0, y0), (x1, y0), z0, z1, uv_side, tile_w, tile_h)
    add_wall_strip(bm, uv_layer, (x1, y0), (x1, y1), z0, z1, uv_side, tile_w, tile_h)
    add_wall_strip(bm, uv_layer, (x1, y1), (x0, y1), z0, z1, uv_side, tile_w, tile_h)
    add_wall_strip(bm, uv_layer, (x0, y1), (x0, y0), z0, z1, uv_side, tile_w, tile_h)
    if not skip_top:
        tk = uv_top if uv_top is not None else uv_side
        add_quad(bm, uv_layer, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), tk)
    if not skip_bot:
        bk = uv_bot if uv_bot is not None else uv_side
        add_quad(bm, uv_layer, (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), bk)


def add_cylinder(bm, uv_layer, cx: float, cy: float, r_bot: float, r_top: float,
                 z0: float, z1: float, segs: int, uv_side: str,
                 uv_top: str | None = None, uv_bot: str | None = None,
                 ang0: float = 0.0, ang1: float = 2.0 * math.pi,
                 v_tiles: int = 1, close_ends: bool = False):
    """
    Vertical cylinder (full 360 deg or open curved arc shell) with analytically outward normals.
    If ang1 - ang0 < 2*pi and close_ends=True, emits flat radial end-cap quads back to (cx, cy).
    """
    full = abs((ang1 - ang0) - 2.0 * math.pi) < 1e-4
    ring_b = []
    ring_t = []
    n_pts = segs if full else segs + 1
    for i in range(n_pts):
        a = ang0 + (ang1 - ang0) * (i / segs)
        ca, sa = math.cos(a), math.sin(a)
        ring_b.append((cx + r_bot * ca, cy + r_bot * sa))
        ring_t.append((cx + r_top * ca, cy + r_top * sa))

    for iz in range(max(1, v_tiles)):
        fa, fb = iz / max(1, v_tiles), (iz + 1) / max(1, v_tiles)
        za = z0 + (z1 - z0) * fa
        zb = z0 + (z1 - z0) * fb
        ra = r_bot + (r_top - r_bot) * fa
        rb = r_bot + (r_top - r_bot) * fb
        for i in range(segs):
            a0 = ang0 + (ang1 - ang0) * (i / segs)
            a1 = ang0 + (ang1 - ang0) * ((i + 1) / segs)
            p0 = (cx + ra * math.cos(a0), cy + ra * math.sin(a0), za)
            p1 = (cx + ra * math.cos(a1), cy + ra * math.sin(a1), za)
            p2 = (cx + rb * math.cos(a1), cy + rb * math.sin(a1), zb)
            p3 = (cx + rb * math.cos(a0), cy + rb * math.sin(a0), zb)
            # CCW from outside when a1 > a0 -> p0 -> p1 -> p2 -> p3
            u_a = (i / segs) % 1.0
            u_b = ((i + 1) / segs) if i + 1 < segs else 1.0
            add_quad(bm, uv_layer, p0, p1, p2, p3, uv_side, u_frac=(u_a, u_b))

    if full and uv_top is not None:
        add_cap_poly(bm, uv_layer, ring_t, z1, uv_top, face_up=True)
    if full and uv_bot is not None:
        add_cap_poly(bm, uv_layer, ring_b, z0, uv_bot, face_up=False)
    if (not full) and close_ends:
        # Close curved pie wedge at top, bottom, and both radial walls
        pts_pie_t = [(cx, cy)] + ring_t
        pts_pie_b = [(cx, cy)] + ring_b
        if uv_top is not None:
            add_cap_poly(bm, uv_layer, pts_pie_t, z1, uv_top, face_up=True)
        if uv_bot is not None:
            add_cap_poly(bm, uv_layer, pts_pie_b, z0, uv_bot, face_up=False)
        # Start radial wall: (cx,cy) -> ring[0] (outward right of vector)
        add_quad(bm, uv_layer, (cx, cy, z0), (ring_b[0][0], ring_b[0][1], z0),
                 (ring_t[0][0], ring_t[0][1], z1), (cx, cy, z1), uv_side)
        # End radial wall: ring[-1] -> (cx,cy)
        add_quad(bm, uv_layer, (ring_b[-1][0], ring_b[-1][1], z0), (cx, cy, z0),
                 (cx, cy, z1), (ring_t[-1][0], ring_t[-1][1], z1), uv_side)


def add_curved_ribbon_slab(bm, uv_layer, inner_pts: list[tuple[float, float]],
                           outer_pts: list[tuple[float, float]], z0: float, z1: float,
                           uv_edge: str, uv_top: str, uv_bot: str):
    """
    Build a watertight curved strip slab (e.g. Ziqin J-canopy roof & curved 1F canopy)
    from matched inner_pts[0..N] and outer_pts[0..N] ordered CCW around the strip
    (outer_pts runs to the RIGHT of the strip direction so outer_0->outer_1->inner_1->inner_0 is CCW +Z!).
    Verifies top normal sign automatically per quad so ZERO backface holes occur!
    """
    n = len(inner_pts)
    assert len(outer_pts) == n and n >= 2
    for i in range(n - 1):
        o0, o1 = outer_pts[i], outer_pts[i + 1]
        i0, i1 = inner_pts[i], inner_pts[i + 1]
        cz = (o1[0] - o0[0]) * (i1[1] - o0[1]) - (o1[1] - o0[1]) * (i1[0] - o0[0])
        if cz < 0.0:
            # Swap roles of outer/inner locally so top quad is strictly +Z
            o0, o1, i0, i1 = i0, i1, o0, o1
        # Top (+Z)
        add_quad(bm, uv_layer, (o0[0], o0[1], z1), (o1[0], o1[1], z1),
                 (i1[0], i1[1], z1), (i0[0], i0[1], z1), uv_top)
        # Bottom (-Z downward soffit)
        add_quad(bm, uv_layer, (o1[0], o1[1], z0), (o0[0], o0[1], z0),
                 (i0[0], i0[1], z0), (i1[0], i1[1], z0), uv_bot)
        # Outer rim wall (o0 -> o1 is CCW, outward normal right of o0->o1)
        add_quad(bm, uv_layer, (o0[0], o0[1], z0), (o1[0], o1[1], z0),
                 (o1[0], o1[1], z1), (o0[0], o0[1], z1), uv_edge)
        # Inner rim wall (i1 -> i0 is CCW)
        add_quad(bm, uv_layer, (i1[0], i1[1], z0), (i0[0], i0[1], z0),
                 (i0[0], i0[1], z1), (i1[0], i1[1], z1), uv_edge)

    # Start & end cap quads (check orientation against first/last segment!)
    o0, o1 = outer_pts[0], outer_pts[1]
    i0, i1 = inner_pts[0], inner_pts[1]
    cz0 = (o1[0] - o0[0]) * (i1[1] - o0[1]) - (o1[1] - o0[1]) * (i1[0] - o0[0])
    if cz0 >= 0.0:
        # Start end faces opposite to o0->o1, i.e., edge i0->o0 outward!
        add_quad(bm, uv_layer, (i0[0], i0[1], z0), (o0[0], o0[1], z0),
                 (o0[0], o0[1], z1), (i0[0], i0[1], z1), uv_edge)
    else:
        add_quad(bm, uv_layer, (o0[0], o0[1], z0), (i0[0], i0[1], z0),
                 (i0[0], i0[1], z1), (o0[0], o0[1], z1), uv_edge)

    oe0, oe1 = outer_pts[-2], outer_pts[-1]
    ie0, ie1 = inner_pts[-2], inner_pts[-1]
    cze = (oe1[0] - oe0[0]) * (ie1[1] - oe0[1]) - (oe1[1] - oe0[1]) * (ie1[0] - oe0[0])
    if cze >= 0.0:
        add_quad(bm, uv_layer, (oe1[0], oe1[1], z0), (ie1[0], ie1[1], z0),
                 (ie1[0], ie1[1], z1), (oe1[0], oe1[1], z1), uv_edge)
    else:
        add_quad(bm, uv_layer, (ie1[0], ie1[1], z0), (oe1[0], oe1[1], z0),
                 (oe1[0], oe1[1], z1), (ie1[0], ie1[1], z1), uv_edge)


def merge_local_into_world(dst_bm, dst_uv, src_bm, src_uv, cx: float, cy: float, ang: float):
    """Rigid det=+1 Z-rotation + XY translation from local bmesh to campus world bmesh."""
    if dst_bm is None or src_bm is None:
        return
    ca, sa = math.cos(ang), math.sin(ang)
    vmap = {}
    for v in src_bm.verts:
        lx, ly, lz = v.co.x, v.co.y, v.co.z
        wx = cx + lx * ca - ly * sa
        wy = cy + lx * sa + ly * ca
        vmap[v] = dst_bm.verts.new((wx, wy, lz))
    for f in src_bm.faces:
        nf = dst_bm.faces.new([vmap[v] for v in f.verts])
        for nl, ol in zip(nf.loops, f.loops):
            nl[dst_uv].uv = ol[src_uv].uv


# ==============================================================================
# 1-3. NANQIANG CLUSTER: 庄汉水楼 (b-1345636219), 中排 (b-1345636218), 南排 (b-1345636217)
# ==============================================================================

def add_nanqiang_facade_on_edge(bm, uv, bm_win, uv_win, pA, pB, floors: int,
                                z_plinth: float, fh: float, is_south_gallery: bool,
                                lod: int, skip_west_m: float = 0.0, skip_east_m: float = 0.0):
    """
    Build rhythmic Nanqiang cream-white piers, warm coral-terracotta open-corridor
    spandrel bands (on South faces) or crisp window bays (on North faces), plus _Win quads
    directly along exact blueprint edge pA -> pB (CCW outward normal = (dy/L, -dx/L)).
    """
    dx, dy = pB[0] - pA[0], pB[1] - pA[1]
    L = math.hypot(dx, dy)
    eff_L = L - skip_west_m - skip_east_m
    if eff_L < 2.2:
        return
    tx, ty = dx / L, dy / L
    nx, ny = dy / L, -dx / L  # strictly outward!

    def pt_at(s: float, off: float) -> tuple[float, float]:
        return (pA[0] + tx * s + nx * off, pA[1] + ty * s + ny * off)

    bay_target = 4.3 if lod == 0 else 9.5
    n_bays = max(1, int(round(eff_L / bay_target)))
    bay_w = eff_L / n_bays
    pier_w = 0.48 if lod == 0 else 0.55
    z_top = z_plinth + floors * fh

    if is_south_gallery:
        # Projecting coral-terracotta balcony spandrel bands + cream floor slabs + white piers!
        spandrel_off = 0.24
        pier_off = 0.34
        win_off = 0.08
        for fl in range(floors):
            zf0 = z_plinth + fl * fh
            # Floor slab cream fascia band (projects cleanly between floors)
            if fl > 0 and lod == 0:
                slab_p0 = pt_at(skip_west_m, spandrel_off + 0.05)
                slab_p1 = pt_at(L - skip_east_m, spandrel_off + 0.05)
                slab_b0 = pt_at(skip_west_m, 0.0)
                slab_b1 = pt_at(L - skip_east_m, 0.0)
                add_wall_strip(bm, uv, slab_p0, slab_p1, zf0 - 0.16, zf0 + 0.14, "CREAM_STUCCO", tile_w=10.0)
                add_quad(bm, uv, (slab_p0[0], slab_p0[1], zf0 + 0.14), (slab_p1[0], slab_p1[1], zf0 + 0.14),
                         (slab_b1[0], slab_b1[1], zf0 + 0.14), (slab_b0[0], slab_b0[1], zf0 + 0.14), "CREAM_STUCCO")
                add_quad(bm, uv, (slab_p1[0], slab_p1[1], zf0 - 0.16), (slab_p0[0], slab_p0[1], zf0 - 0.16),
                         (slab_b0[0], slab_b0[1], zf0 - 0.16), (slab_b1[0], slab_b1[1], zf0 - 0.16), "SHADED_CORRIDOR")

            # Warm coral-terracotta balcony spandrel wall on upper floors (fl >= 1)
            if fl >= 1:
                z_sp0 = zf0 + 0.14
                z_sp1 = zf0 + 1.24
                sp0 = pt_at(skip_west_m, spandrel_off)
                sp1 = pt_at(L - skip_east_m, spandrel_off)
                sb0 = pt_at(skip_west_m, 0.0)
                sb1 = pt_at(L - skip_east_m, 0.0)
                add_wall_strip(bm, uv, sp0, sp1, z_sp0, z_sp1, "TERRA_SPANDREL", tile_w=9.0 if lod == 0 else 28.0, tile_h=2.0)
                if lod == 0:
                    add_quad(bm, uv, (sp0[0], sp0[1], z_sp1), (sp1[0], sp1[1], z_sp1),
                             (sb1[0], sb1[1], z_sp1), (sb0[0], sb0[1], z_sp1), "CREAM_STUCCO")
                # Shaded recessed corridor band + _Win windows above terracotta railing!
                z_w0 = z_sp1 + 0.12
                z_w1 = zf0 + fh - 0.24
            else:
                # Ground floor recessed shaded open colonnade / lobby windows
                z_w0 = zf0 + 0.22
                z_w1 = zf0 + fh - 0.26

            if lod == 1:
                wp0 = pt_at(skip_west_m + 0.4, win_off)
                wp1 = pt_at(L - skip_east_m - 0.4, win_off)
                add_quad(bm, uv, (wp0[0], wp0[1], z_w0), (wp1[0], wp1[1], z_w0),
                         (wp1[0], wp1[1], z_w1), (wp0[0], wp0[1], z_w1), "DARK_CURTAIN_WALL")
            else:
                for bi in range(n_bays):
                    sa = skip_west_m + bi * bay_w + pier_w * 0.52
                    sb = skip_west_m + (bi + 1) * bay_w - pier_w * 0.52
                    if sb - sa < 0.7:
                        continue
                    wp0 = pt_at(sa, win_off)
                    wp1 = pt_at(sb, win_off)
                    add_quad(bm, uv, (wp0[0], wp0[1], z_w0), (wp1[0], wp1[1], z_w0),
                             (wp1[0], wp1[1], z_w1), (wp0[0], wp0[1], z_w1), "DARK_CURTAIN_WALL")
                    if bm_win is not None:
                        wq0 = pt_at(sa + 0.08, win_off + 0.05)
                        wq1 = pt_at(sb - 0.08, win_off + 0.05)
                        add_win_quad(bm_win, uv_win, (wq0[0], wq0[1], z_w0 + 0.06), (wq1[0], wq1[1], z_w0 + 0.06),
                                     (wq1[0], wq1[1], z_w1 - 0.06), (wq0[0], wq0[1], z_w1 - 0.06))

        # Full-height crisp cream-white vertical structural piers dividing bays
        if lod == 0:
            for bi in range(n_bays + 1):
                sc = skip_west_m + bi * bay_w
                s0 = max(skip_west_m, sc - pier_w * 0.5)
                s1 = min(L - skip_east_m, sc + pier_w * 0.5)
                if s1 - s0 < 0.15:
                    continue
                f0 = pt_at(s0, pier_off)
                f1 = pt_at(s1, pier_off)
                b0 = pt_at(s0, 0.0)
                b1 = pt_at(s1, 0.0)
                add_wall_strip(bm, uv, f0, f1, z_plinth, z_top, "CREAM_STUCCO", tile_w=4.0, tile_h=8.0)
                add_wall_strip(bm, uv, b0, f0, z_plinth, z_top, "CREAM_STUCCO", tile_w=4.0, tile_h=8.0)
                add_wall_strip(bm, uv, f1, b1, z_plinth, z_top, "CREAM_STUCCO", tile_w=4.0, tile_h=8.0)
    else:
        # North / courtyard-facing rhythmic modern academic window bays
        win_off = 0.06
        for fl in range(floors):
            zf0 = z_plinth + fl * fh
            z_w0 = zf0 + 0.92
            z_w1 = zf0 + fh - 0.42
            # Subtle horizontal concrete sill band
            if lod == 0:
                sp0 = pt_at(skip_west_m, 0.14)
                sp1 = pt_at(L - skip_east_m, 0.14)
                add_wall_strip(bm, uv, sp0, sp1, z_w0 - 0.14, z_w0, "CREAM_STUCCO", tile_w=10.0)
            if lod == 1:
                wp0 = pt_at(skip_west_m + 0.5, win_off)
                wp1 = pt_at(L - skip_east_m - 0.5, win_off)
                add_quad(bm, uv, (wp0[0], wp0[1], z_w0), (wp1[0], wp1[1], z_w0),
                         (wp1[0], wp1[1], z_w1), (wp0[0], wp0[1], z_w1), "DARK_CURTAIN_WALL")
            else:
                for bi in range(n_bays):
                    sa = skip_west_m + bi * bay_w + 0.42
                    sb = skip_west_m + (bi + 1) * bay_w - 0.42
                    if sb - sa < 0.7:
                        continue
                    wp0 = pt_at(sa, win_off)
                    wp1 = pt_at(sb, win_off)
                    add_quad(bm, uv, (wp0[0], wp0[1], z_w0), (wp1[0], wp1[1], z_w0),
                             (wp1[0], wp1[1], z_w1), (wp0[0], wp0[1], z_w1), "DARK_CURTAIN_WALL")
                    if bm_win is not None:
                        wq0 = pt_at(sa + 0.06, win_off + 0.05)
                        wq1 = pt_at(sb - 0.06, win_off + 0.05)
                        add_win_quad(bm_win, uv_win, (wq0[0], wq0[1], z_w0 + 0.05), (wq1[0], wq1[1], z_w0 + 0.05),
                                     (wq1[0], wq1[1], z_w1 - 0.05), (wq0[0], wq0[1], z_w1 - 0.05))


def add_nanqiang_green_roof(bm, uv, pts_ccw: list[tuple[float, float]], z_deck: float,
                            parapet_h: float, lod: int):
    """
    Build Nanqiang's signature planted lush green flat rooftop garden framed by
    crisp cream-white parapet wall & concrete perimeter maintenance walkway!
    Uses inset_polygon_miter + axis-aligned tessellate_polygon (+12.5 deg UV alignment)
    so concave 10-pt & 6-pt footprints have ZERO holes, diagonal UV artifacts, or pinches.
    """
    pts_outer = ensure_ccw(pts_ccw)
    nq_ang = math.radians(12.5)
    if lod == 2:
        add_prism(bm, uv, pts_outer, z_deck, z_deck + parapet_h * 0.85, "CREAM_STUCCO", uv_top=None)
        add_cap_poly(bm, uv, pts_outer, z_deck + parapet_h * 0.85, "GREEN_ROOF", face_up=True, uv_angle=nq_ang)
        return

    z_par = z_deck + parapet_h
    pts_par_in = inset_polygon_miter(pts_outer, 0.42)
    pts_garden = inset_polygon_miter(pts_outer, 1.32)

    # Outer parapet wall
    n = len(pts_outer)
    for i in range(n):
        add_wall_strip(bm, uv, pts_outer[i], pts_outer[(i + 1) % n], z_deck, z_par, "CREAM_STUCCO", tile_w=10.0)
    # Top coping ring of parapet (+Z)
    add_ring_cap_poly(bm, uv, pts_outer, pts_par_in, z_par, "ROOF_MEMBRANE_WALK", face_up=True)
    # Inner parapet wall facing INWARD (reverse edge order j -> i for inward CCW normal!)
    for i in range(n):
        j = (i + 1) % n
        add_wall_strip(bm, uv, pts_par_in[j], pts_par_in[i], z_deck, z_par, "CREAM_STUCCO", tile_w=10.0)

    # Concrete perimeter walkway ring around the raised planter garden bed
    add_ring_cap_poly(bm, uv, pts_par_in, pts_garden, z_deck, "ROOF_MEMBRANE_WALK", face_up=True)

    # Raised lush green planter curb + axis-aligned verdant GREEN_ROOF deck!
    z_soil = z_deck + 0.34
    for i in range(n):
        add_wall_strip(bm, uv, pts_garden[i], pts_garden[(i + 1) % n], z_deck, z_soil, "ROOF_MEMBRANE_WALK", tile_w=8.0)
    add_cap_poly(bm, uv, pts_garden, z_soil, "GREEN_ROOF", face_up=True, uv_angle=nq_ang)


def build_nanqiang_cluster(bm, uv, bm_win, uv_win, items_by_id: dict, lod: int) -> list[list[tuple[float, float]]]:
    """
    Build all 3 Nanqiang slabs (庄汉水楼 5F, 中排 4F, 南排 4F) + elevated skybridge corridor
    strictly on their exact blueprint footprints. Returns list of 2D envelopes for collision audit.
    """
    envelopes = []
    specs = [
        ("b-1345636219", 5, 3.55, 1.05, True),   # 庄汉水楼 (5F, ~19.7m parapet, L-hook signage)
        ("b-1345636218", 4, 3.55, 1.00, False),  # 南强·中排 (4F, ~16.1m parapet)
        ("b-1345636217", 4, 3.55, 1.00, False),  # 南强·南排 (4F, ~16.1m parapet)
    ]

    for bid, floors, fh, par_h, is_zhuang in specs:
        pts = ensure_ccw(to_blender_poly(items_by_id[bid]["poly_cs2"]))
        envelopes.append(pts)
        z_plinth = 0.90
        z_deck = z_plinth + floors * fh

        if lod == 2:
            add_prism(bm, uv, pts, 0.0, z_deck, "CREAM_STUCCO", uv_top=None, tile_w=14.0, tile_h=12.0)
            add_nanqiang_green_roof(bm, uv, pts, z_deck, par_h, lod=2)
            # Iconic coral-terracotta horizontal stripe on main South edges even in LOD2!
            n = len(pts)
            for i in range(n):
                pA, pB = pts[i], pts[(i + 1) % n]
                dx, dy = pB[0] - pA[0], pB[1] - pA[1]
                L = math.hypot(dx, dy)
                if L < 15.0:
                    continue
                ny = -dx / L
                if ny < -0.7:
                    nx = dy / L
                    qA = (pA[0] + nx * 0.20, pA[1] + ny * 0.20)
                    qB = (pB[0] + nx * 0.20, pB[1] + ny * 0.20)
                    for fl in range(1, floors):
                        za = z_plinth + fl * fh + 0.15
                        add_wall_strip(bm, uv, qA, qB, za, za + 1.15, "TERRA_SPANDREL", tile_w=14.0)
            continue

        # Plinth & main cream-white stucco shell
        tw_shell = 10.0 if lod == 0 else 28.0
        th_shell = 8.0 if lod == 0 else 24.0
        add_prism(bm, uv, pts, 0.0, z_plinth, "STONE_PLINTH", uv_top=None, tile_w=tw_shell, tile_h=4.0)
        add_prism(bm, uv, pts, z_plinth, z_deck, "CREAM_STUCCO", uv_top=None, tile_w=tw_shell, tile_h=th_shell)

        # Edge-by-edge architectural treatment
        n = len(pts)
        for i in range(n):
            pA, pB = pts[i], pts[(i + 1) % n]
            dx, dy = pB[0] - pA[0], pB[1] - pA[1]
            L = math.hypot(dx, dy)
            nx, ny = dy / L, -dx / L  # outward normal

            if is_zhuang and i == 0:
                # Projecting SW stair-tower South end wall (4.7m wide) -> bold vertical gold "莊漢水樓"!
                # Offset +0.06m outward so zero z-fighting, exact 1:3.2 vertical ratio matching photo 01!
                tx, ty = dx / L, dy / L
                s0, s1 = L * 0.18, L * 0.82
                q0 = (pA[0] + tx * s0 + nx * 0.06, pA[1] + ty * s0 + ny * 0.06)
                q1 = (pA[0] + tx * s1 + nx * 0.06, pA[1] + ty * s1 + ny * 0.06)
                add_quad(bm, uv, (q0[0], q0[1], 9.2), (q1[0], q1[1], 9.2),
                         (q1[0], q1[1], 18.2), (q0[0], q0[1], 18.2), "PLAQUE_ZHUANG")
                continue

            if is_zhuang and i == 9 and lod == 0:
                # West edge of projecting SW stair tower: open terracotta-railed stair balconies on South 6.4m!
                add_nanqiang_facade_on_edge(bm, uv, bm_win, uv_win, pA, pB, floors, z_plinth, fh,
                                            is_south_gallery=True, lod=0, skip_west_m=11.6, skip_east_m=0.5)
                continue

            if L >= 12.0 and ny < -0.70:
                # Main South-facing open corridor facade with coral-terracotta spandrels & white piers
                add_nanqiang_facade_on_edge(bm, uv, bm_win, uv_win, pA, pB, floors, z_plinth, fh,
                                            is_south_gallery=True, lod=lod)
            elif L >= 12.0 and ny > 0.70:
                # North-facing academic window facade
                add_nanqiang_facade_on_edge(bm, uv, bm_win, uv_win, pA, pB, floors, z_plinth, fh,
                                            is_south_gallery=False, lod=lod)

        # Lush green rooftop garden + perimeter parapet
        add_nanqiang_green_roof(bm, uv, pts, z_deck, par_h, lod=lod)

    # Rooftop stair headhouses, white concrete vent louver fins & elevated covered skybridge
    # Built in shared Nanqiang local frame: origin=(-140.0, 60.0), rot=+12.5 deg CCW
    nq_ox, nq_oy, nq_ang = -140.0, 60.0, math.radians(12.5)
    l_bm = bmesh.new()
    l_uv = l_bm.loops.layers.uv.new("UVMap")
    l_bmw = bmesh.new() if lod == 0 else None
    l_uvw = l_bmw.loops.layers.uv.new("UVMap") if lod == 0 else None

    # 1) Rooftop stair headhouses & iconic white vertical mechanical fins (matching photos 01, 02, 04!)
    headhouses = [
        # (cx, cy, z_base, h, sx, sy)
        (-22.2, +21.5, 18.65, 3.2, 4.4, 7.2),  # 庄汉水楼 West stair headhouse
        (+12.5, +19.0, 18.65, 3.0, 5.2, 6.4),  # 庄汉水楼 Center stair headhouse
        (+61.0, +19.0, 18.65, 2.7, 4.2, 7.0),  # 庄汉水楼 East stair headhouse
        (-22.5,  -2.8, 15.10, 2.9, 4.2, 6.2),  # 中排 West stair headhouse
        (-21.8, -24.5, 15.10, 2.8, 4.0, 6.0),  # 南排 West stair headhouse
    ]
    for hx, hy, zb, hh, sx, sy in headhouses:
        if lod <= 1:
            add_box(l_bm, l_uv, hx, hy, zb, zb + hh, sx, sy, "CREAM_STUCCO", uv_top="ROOF_MEMBRANE_WALK")
            if lod == 0:
                # Top coping trim & dark louver band
                add_box(l_bm, l_uv, hx, hy, zb + hh, zb + hh + 0.25, sx + 0.25, sy + 0.25, "ROOF_MEMBRANE_WALK")
                add_box(l_bm, l_uv, hx, hy - sy * 0.5 - 0.04, zb + 0.7, zb + hh - 0.5, sx * 0.55, 0.08, "LOUVER_METAL")

    # Signature white vertical rooftop vent/fin blades & clean rectangular sculpted green planter beds on LOD0!
    if lod == 0:
        # Clean axis-aligned raised shrub hedge beds strictly inside main roof wings (zero pinch on narrow L-hook!)
        for sx_c, sy_c, z_s, bw_s, bd_s in [
            ( -5.0, +24.0, 18.99, 25.0, 5.2),  # 庄汉水楼 West wing shrub bed
            (+36.8, +18.7, 18.99, 39.0, 6.4),  # 庄汉水楼 East wing shrub bed
            ( -2.0,  -3.2, 15.44, 34.0, 5.4),  # 中排 shrub bed
            ( -3.0, -24.5, 15.44, 29.0, 5.4),  # 南排 shrub bed
        ]:
            add_box(l_bm, l_uv, sx_c, sy_c, z_s, z_s + 0.42, bw_s, bd_s, "GREEN_ROOF", uv_top="GREEN_ROOF", tile_w=14.0)

        for fx_base, fy_base, zb, count in [
            (-22.8, +14.2, 19.70, 3),
            (+59.2, +15.0, 19.70, 4),
            (-22.8,  -6.5, 16.10, 3),
            (+22.5,  -4.2, 16.10, 4),
        ]:
            for k in range(count):
                add_box(l_bm, l_uv, fx_base, fy_base + k * 1.45, zb, zb + 2.1, 0.28, 0.72, "CREAM_STUCCO")

    # 2) Elevated Covered Skybridge linking 庄汉水楼 (V=+12.26) and 中排 (V=+2.66) at U=+9.8..+13.4
    # Strictly inside the interior courtyard between the 2 Nanqiang slabs (>20m from all non-Nanqiang bldgs!)
    br_u0, br_u1 = 9.8, 13.4
    br_v0, br_v1 = 2.4, 12.5
    br_cx, br_cy = 0.5 * (br_u0 + br_u1), 0.5 * (br_v0 + br_v1)
    br_sx, br_sy = br_u1 - br_u0, br_v1 - br_v0

    if lod == 2:
        add_box(l_bm, l_uv, br_cx, br_cy, 4.2, 15.1, br_sx, br_sy, "CREAM_STUCCO",
                uv_top="ROOF_MEMBRANE_WALK", uv_bot="SHADED_CORRIDOR", skip_bot=False)
        # Support piers down to ground
        for py_c in (4.0, 10.8):
            add_box(l_bm, l_uv, br_cx, py_c, 0.0, 4.2, br_sx * 0.85, 0.85, "CREAM_STUCCO")
    else:
        # 4 twin concrete columns from Z=0 supporting open ground-level breezeway!
        for px_c in (br_u0 + 0.35, br_u1 - 0.35):
            for py_c in (4.2, 7.45, 10.7):
                add_box(l_bm, l_uv, px_c, py_c, 0.0, 4.45, 0.52, 0.52, "CREAM_STUCCO")
        # 3 elevated covered bridge floors (2F, 3F, 4F -> Z=4.45..15.10)
        for fl in range(1, 4):
            zf0 = 0.90 + fl * 3.55
            zf1 = zf0 + 3.55
            # Floor slab with downward soffit
            add_box(l_bm, l_uv, br_cx, br_cy, zf0 - 0.22, zf0 + 0.14, br_sx + 0.18, br_sy,
                    "CREAM_STUCCO", uv_top="ROOF_MEMBRANE_WALK", uv_bot="SHADED_CORRIDOR", skip_bot=False)
            # East & West side coral-terracotta parapet spandrels
            for sx_side in (br_u0 + 0.14, br_u1 - 0.14):
                add_box(l_bm, l_uv, sx_side, br_cy, zf0 + 0.14, zf0 + 1.24, 0.28, br_sy, "TERRA_SPANDREL")
            # Interior dark core + _Win glazing on East/West bridge faces
            add_box(l_bm, l_uv, br_cx, br_cy, zf0 + 1.24, zf1 - 0.22, br_sx - 0.45, br_sy - 0.2, "DARK_CURTAIN_WALL")
            if lod == 0 and l_bmw is not None:
                add_win_quad(l_bmw, l_uvw, (br_u1 - 0.16, br_v0 + 0.6, zf0 + 1.32),
                             (br_u1 - 0.16, br_v1 - 0.6, zf0 + 1.32),
                             (br_u1 - 0.16, br_v1 - 0.6, zf1 - 0.28),
                             (br_u1 - 0.16, br_v0 + 0.6, zf1 - 0.28))
                add_win_quad(l_bmw, l_uvw, (br_u0 + 0.16, br_v1 - 0.6, zf0 + 1.32),
                             (br_u0 + 0.16, br_v0 + 0.6, zf0 + 1.32),
                             (br_u0 + 0.16, br_v0 + 0.6, zf1 - 0.28),
                             (br_u0 + 0.16, br_v1 - 0.6, zf1 - 0.28))
        # Bridge flat roof slab & parapet
        add_box(l_bm, l_uv, br_cx, br_cy, 14.95, 15.85, br_sx + 0.24, br_sy,
                "CREAM_STUCCO", uv_top="ROOF_MEMBRANE_WALK", uv_bot="SHADED_CORRIDOR", skip_bot=False)

    merge_local_into_world(bm, uv, l_bm, l_uv, nq_ox, nq_oy, nq_ang)
    if l_bmw is not None:
        merge_local_into_world(bm_win, uv_win, l_bmw, l_uvw, nq_ox, nq_oy, nq_ang)
        l_bmw.free()
    l_bm.free()

    # Add bridge world polygon to envelopes for full zero-collision audit
    ca, sa = math.cos(nq_ang), math.sin(nq_ang)
    envelopes.append([
        (nq_ox + u * ca - v * sa, nq_oy + u * sa + v * ca)
        for u, v in ((br_u0, br_v0), (br_u1, br_v0), (br_u1, br_v1), (br_u0, br_v1))
    ])
    return envelopes


# ==============================================================================
# 4. ZIQIN HALL (b-154987228 自钦楼 — Student Activity Center, 19-pt Curved Plan)
# ==============================================================================

def build_ziqin_hall(bm, uv, bm_win, uv_win, it: dict, lod: int) -> list[list[tuple[float, float]]]:
    """
    Faithful 3D architectural recreation of Ziqin Hall (b-154987228) calibrated directly
    against 自钦楼_01_弧形入口与双柱.jpg, 自钦楼_02_侧翼与入口衔接.jpg, and 92_东区卫星俯视.png:
      - Follows the exact 19-point curved blueprint polygon in local frame aligned to e09
        (center=(197.72, -66.90), ang=+25.04 deg CCW).
      - Sweeping J-shaped cantilevered pale-stone roof canopy (Z=14.6..15.5m) running along
        the straight SSE colonnade and curving dramatically around the ESE main entrance!
      - Monumental twin soaring cylindrical pale-stone columns (Z=0..14.6m) flanking the
        entrance + rhythmic SSE colonnade cylindrical columns!
      - Full-height curved dark-mullion glass entrance drum (_Win!) tucked behind the twin
        columns with sweeping curved 1F entrance canopy (Z=3.8..4.4m).
      - Flanking curved terracotta red-brick cylinder drum (Z=0.5..13.2m) featuring the
        iconic circular porthole window & granite entrance plinth wall!
      - Sculpted vertical scored cream-stone fin wall (Z=0..15.2m) with top curved arch
        cutout and crisp vertical metallic "自欽樓" calligraphy!
      - 1F semicircular red-brick annex bay along the SSE colonnade + central circular
        rooftop rotunda tower (Z=13.2..17.2m) + NW quarter-circle auditorium fan wing +
        NE stepped-pier terracotta-roof wing!
    """
    world_pts = ensure_ccw(to_blender_poly(it["poly_cs2"]))
    cx = sum(p[0] for p in world_pts) / len(world_pts)
    cy = sum(p[1] for p in world_pts) / len(world_pts)
    ang = math.atan2(world_pts[10][1] - world_pts[9][1], world_pts[10][0] - world_pts[9][0])
    ca, sa = math.cos(-ang), math.sin(-ang)
    loc_pts = [((x - cx) * ca - (y - cy) * sa, (x - cx) * sa + (y - cy) * ca) for x, y in world_pts]

    l_bm = bmesh.new()
    l_uv = l_bm.loops.layers.uv.new("UVMap")
    l_bmw = bmesh.new() if lod == 0 else None
    l_uvw = l_bmw.loops.layers.uv.new("UVMap") if lod == 0 else None

    c_segs = 24 if lod == 0 else (10 if lod == 1 else 8)
    arc_segs = 18 if lod == 0 else (8 if lod == 1 else 6)

    # -------------------------------------------------------------------------
    # A. MAIN 19-PT BUILDING CORE (recessed slightly behind SSE colonnade & ESE entrance)
    # -------------------------------------------------------------------------
    # Build crisp exact-footprint lower & upper main volumes covering the NW fan & NE wing
    # while carving out the dramatic recessed entrance plaza under the J-canopy!
    # Main rear/body footprint polygon (follows v18->v00->..->v08 exactly, recessed back from SSE colonnade
    # to v=-9.2m and curved entrance recess around (u=+5.5, v=-4.2)!)
    body_poly = ensure_ccw([
        loc_pts[18],  # (+20.32, +14.24) NE corner
        loc_pts[0],   # ( +3.99, +14.47) N
        loc_pts[1],   # ( -1.92, +11.27)
        loc_pts[2],   # ( -4.00, +11.80)
        loc_pts[3],   # ( -8.38, +10.21)
        loc_pts[4],   # (-11.88,  +8.64)
        loc_pts[5],   # (-15.10,  +5.29)
        loc_pts[6],   # (-17.39,  +0.62)
        loc_pts[7],   # (-19.44,  -4.71)
        (-19.5, -8.8),  # SW recessed behind SSE colonnade
        (+1.8, -8.8),   # SE end of straight SSE facade before curved glass drum
        (+3.5, -4.8),   # Recessed behind curved glass drum
        (+10.8, -1.6),  # Joins behind curved red-brick cylinder
        (+19.6, -1.6),  # Joins behind Ziqin fin / NE wing
    ])

    h_body = 12.6
    if lod == 2:
        add_prism(l_bm, l_uv, body_poly, 0.0, h_body, "ZIQIN_BRICK", uv_top="ROOF_MEMBRANE_WALK", tile_w=12.0)
    else:
        add_prism(l_bm, l_uv, body_poly, 0.0, 1.15, "STONE_PLINTH", uv_top=None, tile_w=8.0)
        add_prism(l_bm, l_uv, body_poly, 1.15, h_body, "ZIQIN_BRICK", uv_top="ROOF_MEMBRANE_WALK", tile_w=8.0, tile_h=6.0)
        # Perimeter roof parapet on main body
        body_in = inset_polygon_miter(body_poly, 0.45)
        n_b = len(body_poly)
        for i in range(n_b):
            add_wall_strip(l_bm, l_uv, body_poly[i], body_poly[(i + 1) % n_b], h_body, h_body + 0.75, "ZIQIN_STONE_CREAM", tile_w=10.0)
        add_ring_cap_poly(l_bm, l_uv, body_poly, body_in, h_body + 0.75, "ZIQIN_STONE_CREAM", face_up=True)
        for i in range(n_b):
            j = (i + 1) % n_b
            add_wall_strip(l_bm, l_uv, body_in[j], body_in[i], h_body, h_body + 0.75, "ZIQIN_STONE_CREAM", tile_w=10.0)

    # Terracotta sloped roof accents matching satellite crop_ziqin.png (NE wing & SW auditorium roof!)
    # NE warm terracotta hipped/sloped roof wing (u=+5.5..+19.0, v=+0.5..+13.2)
    ne_z0, ne_z1 = h_body + 0.1, h_body + 2.4
    if lod <= 2:
        # Clean pitched roof prism rising from u=+5.5..+19.0
        p_sw, p_se, p_ne, p_nw = (5.8, 0.5), (18.8, 0.5), (18.8, 13.0), (5.8, 13.0)
        r_w, r_e = (8.8, 6.8), (15.8, 6.8)
        # 4 outward hipped slopes!
        add_quad(l_bm, l_uv, (p_sw[0], p_sw[1], ne_z0), (p_se[0], p_se[1], ne_z0),
                 (r_e[0], r_e[1], ne_z1), (r_w[0], r_w[1], ne_z1), "YIFU_ROOF_TILE")
        add_quad(l_bm, l_uv, (p_ne[0], p_ne[1], ne_z0), (p_nw[0], p_nw[1], ne_z0),
                 (r_w[0], r_w[1], ne_z1), (r_e[0], r_e[1], ne_z1), "YIFU_ROOF_TILE")
        add_tri(l_bm, l_uv, (p_se[0], p_se[1], ne_z0), (p_ne[0], p_ne[1], ne_z0), (r_e[0], r_e[1], ne_z1), "YIFU_ROOF_TILE")
        add_tri(l_bm, l_uv, (p_nw[0], p_nw[1], ne_z0), (p_sw[0], p_sw[1], ne_z0), (r_w[0], r_w[1], ne_z1), "YIFU_ROOF_TILE")

    # SW terracotta pitched roof accent (u=-17.5..-3.5, v=-8.0..-1.8, visible in crop_ziqin.png!)
    sw_z0, sw_z1 = h_body + 0.1, h_body + 1.85
    p_sw, p_se, p_ne, p_nw = (-17.2, -8.2), (-3.8, -8.2), (-3.8, -2.0), (-17.2, -2.0)
    r_w, r_e = (-14.8, -5.1), (-6.2, -5.1)
    add_quad(l_bm, l_uv, (p_sw[0], p_sw[1], sw_z0), (p_se[0], p_se[1], sw_z0),
             (r_e[0], r_e[1], sw_z1), (r_w[0], r_w[1], sw_z1), "YIFU_ROOF_TILE")
    add_quad(l_bm, l_uv, (p_ne[0], p_ne[1], sw_z0), (p_nw[0], p_nw[1], sw_z0),
             (r_w[0], r_w[1], sw_z1), (r_e[0], r_e[1], sw_z1), "YIFU_ROOF_TILE")
    add_tri(l_bm, l_uv, (p_se[0], p_se[1], sw_z0), (p_ne[0], p_ne[1], sw_z0), (r_e[0], r_e[1], sw_z1), "YIFU_ROOF_TILE")
    add_tri(l_bm, l_uv, (p_nw[0], p_nw[1], sw_z0), (p_sw[0], p_sw[1], sw_z0), (r_w[0], r_w[1], sw_z1), "YIFU_ROOF_TILE")

    # -------------------------------------------------------------------------
    # B. CENTRAL CIRCULAR ROOFTOP ROTUNDA DRUM (exact match to crop_ziqin.png!)
    # -------------------------------------------------------------------------
    rot_cx, rot_cy, rot_r = 0.6, -1.2, 4.5
    add_cylinder(l_bm, l_uv, rot_cx, rot_cy, rot_r, rot_r, h_body - 0.2, 16.9, c_segs,
                 "ZIQIN_STONE_CREAM", uv_top="ROOF_MEMBRANE_WALK", v_tiles=1)
    if lod <= 1:
        add_cylinder(l_bm, l_uv, rot_cx, rot_cy, rot_r + 0.14, rot_r + 0.14, 15.6, 16.3, c_segs,
                     "LOUVER_METAL", v_tiles=1)
        add_cylinder(l_bm, l_uv, rot_cx, rot_cy, rot_r + 0.22, rot_r + 0.22, 16.9, 17.35, c_segs,
                     "ZIQIN_STONE_CREAM", uv_top="ROOF_MEMBRANE_WALK", v_tiles=1)

    # -------------------------------------------------------------------------
    # C. FULL-HEIGHT CURVED DARK-MULLION GLASS ENTRANCE DRUM + _Win!
    #    Centered at (u=+4.6, v=-4.0), opening ESE toward the twin columns & plaza!
    # -------------------------------------------------------------------------
    drum_cx, drum_cy, drum_r = 4.6, -4.0, 5.2
    a_start, a_end = math.radians(-82.0), math.radians(+26.0)
    # Recessed lobby floor plinth & steps
    add_cylinder(l_bm, l_uv, drum_cx, drum_cy, drum_r + 1.6, drum_r + 1.6, 0.0, 0.42, arc_segs,
                 "STONE_PLINTH", uv_top="STONE_PLINTH", ang0=a_start, ang1=a_end, close_ends=True)
    # Curved full-height dark-mullion glass drum wall (Z = 0.42 .. 13.8m)
    add_cylinder(l_bm, l_uv, drum_cx, drum_cy, drum_r, drum_r, 0.42, 13.8, arc_segs,
                 "DARK_CURTAIN_WALL", uv_top="ROOF_MEMBRANE_WALK", ang0=a_start, ang1=a_end,
                 v_tiles=3 if lod == 0 else 1, close_ends=True)
    # Raised curved rooftop clerestory collar directly over glass drum (seen behind canopy in photo 01!)
    if lod <= 1:
        add_cylinder(l_bm, l_uv, drum_cx, drum_cy, drum_r - 0.55, drum_r - 0.55, 13.8, 15.1, arc_segs,
                     "ZIQIN_BRICK", uv_top="ROOF_MEMBRANE_WALK", ang0=a_start, ang1=a_end, close_ends=True)

    # Native CS2 _Win curved parallax glass facets + 3D bold dark vertical mullions on LOD0!
    if lod == 0:
        n_mull = 14
        for i in range(n_mull):
            aa = a_start + (a_end - a_start) * (i / n_mull)
            ab = a_start + (a_end - a_start) * ((i + 1) / n_mull)
            # 2 bands of curved _Win panels (2F-3F above 1F canopy, and 1F entrance doors)
            for zwa, zwb in ((0.65, 3.65), (4.65, 8.85), (9.15, 13.45)):
                rw = drum_r + 0.08
                p0 = (drum_cx + rw * math.cos(aa), drum_cy + rw * math.sin(aa), zwa)
                p1 = (drum_cx + rw * math.cos(ab), drum_cy + rw * math.sin(ab), zwa)
                p2 = (drum_cx + rw * math.cos(ab), drum_cy + rw * math.sin(ab), zwb)
                p3 = (drum_cx + rw * math.cos(aa), drum_cy + rw * math.sin(aa), zwb)
                add_win_quad(l_bmw, l_uvw, p0, p1, p2, p3)
            # Crisp 3D charcoal mullion fin at each bay edge
            am = aa
            mx = drum_cx + (drum_r + 0.08) * math.cos(am)
            my = drum_cy + (drum_r + 0.08) * math.sin(am)
            add_box(l_bm, l_uv, mx, my, 4.4, 13.8, 0.16, 0.16, "LOUVER_METAL")

    # Curved 1F low entrance canopy wrapping the glass drum (Z = 3.85..4.42m, exact match to photo 01!)
    if lod <= 1:
        in_c1, out_c1 = [], []
        for i in range(arc_segs + 1):
            a = math.radians(-85.0) + math.radians(114.0) * (i / arc_segs)
            ca_, sa_ = math.cos(a), math.sin(a)
            in_c1.append((drum_cx + (drum_r - 0.3) * ca_, drum_cy + (drum_r - 0.3) * sa_))
            out_c1.append((drum_cx + (drum_r + 1.85) * ca_, drum_cy + (drum_r + 1.85) * sa_))
        add_curved_ribbon_slab(l_bm, l_uv, in_c1, out_c1, 3.85, 4.42,
                               "ZIQIN_STONE_CREAM", "ROOF_MEMBRANE_WALK", "SHADED_CORRIDOR")

    # -------------------------------------------------------------------------
    # D. ICONIC SWEEPING J-SHAPED CANTILEVERED CANOPY ROOF & TWIN SOARING CYLINDRICAL COLUMNS!
    #    Straight run along SSE colonnade (u=-22.6..+3.2, v=-12.2..-8.4) +
    #    dramatic curved cantilever sweep around ESE entrance (center=(+3.2, -2.5), R=9.7m)!
    # -------------------------------------------------------------------------
    can_in, can_out = [], []
    # Straight SSE colonnade section (u = -22.6 -> +3.2)
    n_str = 6 if lod <= 1 else 2
    for i in range(n_str):
        u = -22.6 + (3.2 - (-22.6)) * (i / n_str)
        can_in.append((u, -8.5))
        can_out.append((u, -12.1))
    # Dramatic curved ESE entrance arc sweeping from -90 deg -> +18 deg around (3.2, -2.5)!
    arc_cx, arc_cy = 3.2, -2.5
    r_in, r_out = 6.0, 9.6
    n_arc_c = 16 if lod == 0 else (10 if lod == 1 else 6)
    for i in range(n_arc_c + 1):
        a = math.radians(-90.0) + math.radians(108.0) * (i / n_arc_c)
        ca_, sa_ = math.cos(a), math.sin(a)
        can_in.append((arc_cx + r_in * ca_, arc_cy + r_in * sa_))
        can_out.append((arc_cx + r_out * ca_, arc_cy + r_out * sa_))

    add_curved_ribbon_slab(l_bm, l_uv, can_in, can_out, 14.55, 15.45,
                           "ZIQIN_STONE_CREAM", "ROOF_MEMBRANE_WALK", "SHADED_CORRIDOR")

    # Monumental Twin Soaring Cylindrical Columns supporting the curved entrance canopy
    # PLUS the SSE colonnade cylindrical columns (matching photo 01 & photo 02!)
    col_specs = [
        # (x, y, radius, is_hero_twin)
        ( +7.55, -10.05, 0.90, True),   # Left hero entrance twin column (photo 01 left!)
        (+11.45,  -4.45, 0.95, True),   # Right hero entrance twin column (photo 01 right!)
        ( -2.20, -10.85, 0.68, False),  # Colonnade column right-mid (photo 02!)
        (-11.80, -10.85, 0.68, False),  # Colonnade column center-left (photo 02!)
        (-21.30, -10.85, 0.78, False),  # Far-SW corner monumental column (photo 02 far left!)
    ]
    col_seg = 20 if lod == 0 else (10 if lod == 1 else 6)
    for col_x, col_y, col_r, is_hero in col_specs:
        if lod == 2 and not is_hero and col_x > -20.0:
            continue
        # Grey granite circular pedestal base (Z = 0..1.4m)
        add_cylinder(l_bm, l_uv, col_x, col_y, col_r + 0.08, col_r + 0.08, 0.0, 1.35, col_seg, "STONE_PLINTH")
        # Soaring scored pale-stone column shaft (Z = 1.35..14.55m)
        add_cylinder(l_bm, l_uv, col_x, col_y, col_r, col_r * 0.97, 1.35, 14.55, col_seg,
                     "ZIQIN_STONE_CREAM", v_tiles=3 if lod == 0 else 1)

    # -------------------------------------------------------------------------
    # E. FLANKING CURVED RED-BRICK CYLINDER WING WITH CIRCULAR PORTHOLE WINDOW
    #    & SCULPTED VERTICAL CREAM-STONE FIN WALL ("自欽樓")!
    # -------------------------------------------------------------------------
    # Curved warm red-brick cylinder drum matching v14..v16 (centered around u=+14.6, v=-1.2, r=5.1m)
    bc_cx, bc_cy, bc_r = 14.6, -1.2, 5.15
    ba0, ba1 = math.radians(-110.0), math.radians(-22.0)
    add_cylinder(l_bm, l_uv, bc_cx, bc_cy, bc_r, bc_r, 0.0, 1.4, arc_segs,
                 "STONE_PLINTH", ang0=ba0, ang1=ba1, close_ends=True)
    add_cylinder(l_bm, l_uv, bc_cx, bc_cy, bc_r, bc_r, 1.4, 13.15, arc_segs,
                 "ZIQIN_BRICK", uv_top="ROOF_MEMBRANE_WALK", ang0=ba0, ang1=ba1,
                 v_tiles=3 if lod == 0 else 1, close_ends=True)
    # Dark roof parapet coping band on curved red-brick drum
    if lod <= 1:
        add_cylinder(l_bm, l_uv, bc_cx, bc_cy, bc_r + 0.08, bc_r + 0.08, 13.15, 13.52, arc_segs,
                     "ZIQIN_STONE_CREAM", uv_top="ROOF_MEMBRANE_WALK", ang0=ba0, ang1=ba1, close_ends=True)

    # Iconic CIRCULAR PORTHOLE WINDOW on the curved red-brick cylinder (Z=10.15m, photo 01!)
    if lod <= 1:
        ph_ang = math.radians(-68.0)
        ph_nx, ph_ny = math.cos(ph_ang), math.sin(ph_ang)
        ph_tx, ph_ty = -ph_ny, ph_nx
        ph_px = bc_cx + (bc_r + 0.06) * ph_nx
        ph_py = bc_cy + (bc_r + 0.06) * ph_ny
        ph_z = 10.15
        ph_r_in, ph_r_out = 0.80, 1.06
        n_ph = 16 if lod == 0 else 10
        rx, ry = -ph_tx, -ph_ty
        def ph_pt(rad, ang_c, off_n):
            return (
                ph_px + rx * rad * math.cos(ang_c) + ph_nx * off_n,
                ph_py + ry * rad * math.cos(ang_c) + ph_ny * off_n,
                ph_z + rad * math.sin(ang_c),
            )
        for i in range(n_ph):
            t0 = 2.0 * math.pi * (i / n_ph)
            t1 = 2.0 * math.pi * ((i + 1) / n_ph)
            # Outer chamfered brick-stone collar ring + dark inner glass bezel
            add_quad(l_bm, l_uv, ph_pt(ph_r_in, t0, 0.12), ph_pt(ph_r_out, t0, 0.12),
                     ph_pt(ph_r_out, t1, 0.12), ph_pt(ph_r_in, t1, 0.12), "ZIQIN_BRICK")
            add_quad(l_bm, l_uv, ph_pt(ph_r_out, t0, 0.0), ph_pt(ph_r_out, t1, 0.0),
                     ph_pt(ph_r_out, t1, 0.12), ph_pt(ph_r_out, t0, 0.12), "ZIQIN_BRICK")
            # Inner reflective glass backing disc (proud at +0.08m so sunlight catches it!)
            add_tri(l_bm, l_uv, (ph_px + ph_nx * 0.08, ph_py + ph_ny * 0.08, ph_z),
                    ph_pt(ph_r_in, t0, 0.08), ph_pt(ph_r_in, t1, 0.08), "DARK_CURTAIN_WALL")
        if lod == 0:
            # Crisp dark window cross-mullion bars (+ shape matching 自钦楼_01 photo!)
            for (u_a, u_b, z_a, z_b) in ((-0.78, +0.78, -0.05, +0.05), (-0.05, +0.05, -0.78, +0.78)):
                add_quad(
                    l_bm, l_uv,
                    (ph_px + rx * u_a + ph_nx * 0.13, ph_py + ry * u_a + ph_ny * 0.13, ph_z + z_a),
                    (ph_px + rx * u_b + ph_nx * 0.13, ph_py + ry * u_b + ph_ny * 0.13, ph_z + z_a),
                    (ph_px + rx * u_b + ph_nx * 0.13, ph_py + ry * u_b + ph_ny * 0.13, ph_z + z_b),
                    (ph_px + rx * u_a + ph_nx * 0.13, ph_py + ry * u_a + ph_ny * 0.13, ph_z + z_b),
                    "LOUVER_METAL",
                )
            if l_bmw is not None:
                r_w = ph_r_in * 0.68
                add_win_quad(
                    l_bmw, l_uvw,
                    (ph_px - rx * r_w + ph_nx * 0.11, ph_py - ry * r_w + ph_ny * 0.11, ph_z - r_w),
                    (ph_px + rx * r_w + ph_nx * 0.11, ph_py + ry * r_w + ph_ny * 0.11, ph_z - r_w),
                    (ph_px + rx * r_w + ph_nx * 0.11, ph_py + ry * r_w + ph_ny * 0.11, ph_z + r_w),
                    (ph_px - rx * r_w + ph_nx * 0.11, ph_py - ry * r_w + ph_ny * 0.11, ph_z + r_w),
                )

    # Low grey granite entrance sign plinth wall at base of red-brick drum (photo 01 bottom-right!)
    if lod <= 1:
        add_box(l_bm, l_uv, 16.5, -5.5, 0.0, 2.35, 6.2, 1.35, "STONE_PLINTH", uv_top="ROOF_MEMBRANE_WALK")

    # Sculpted Vertical Cream-Stone Fin Wall bearing crisp vertical "自欽樓" (photo 01 top-right!)
    # Positioned right at the East corner of the red-brick drum (u=+18.4..+20.6, v=-4.6..-1.0, Z=0..15.2m)
    fin_cx, fin_cy, fin_sx, fin_sy = 19.35, -2.75, 2.35, 3.65
    add_box(l_bm, l_uv, fin_cx, fin_cy, 0.0, 1.4, fin_sx + 0.12, fin_sy + 0.12, "STONE_PLINTH")
    add_box(l_bm, l_uv, fin_cx, fin_cy, 1.4, 15.15, fin_sx, fin_sy, "ZIQIN_STONE_CREAM", uv_top="ROOF_MEMBRANE_WALK")
    # Crisp vertical "自欽樓" plaque mounted cleanly on the SSE (-Y) face of the cream-stone fin!
    if lod <= 1:
        py_f = fin_cy - fin_sy * 0.5 - 0.05
        add_quad(l_bm, l_uv, (fin_cx - 1.02, py_f, 9.6), (fin_cx + 1.02, py_f, 9.6),
                 (fin_cx + 1.02, py_f, 14.75), (fin_cx - 1.02, py_f, 14.75), "PLAQUE_ZIQIN")
        # Sculpted gently-arched stone crown beam linking the top of the fin back to the red-brick drum (photo 01!)
        n_ab = 6 if lod == 0 else 3
        for bi in range(n_ab):
            fa, fb = bi / n_ab, (bi + 1) / n_ab
            ua = 14.2 + 4.1 * fa
            ub = 14.2 + 4.1 * fb
            # Gently curving top & underside arch rising from Z=13.5 at left -> Z=15.05 at fin!
            za_top = 13.85 + 1.25 * math.sin(fa * math.pi * 0.5)
            zb_top = 13.85 + 1.25 * math.sin(fb * math.pi * 0.5)
            za_bot = za_top - 0.52
            zb_bot = zb_top - 0.52
            yf0, yf1 = -4.52, -3.72
            add_quad(l_bm, l_uv, (ua, yf0, za_bot), (ub, yf0, zb_bot), (ub, yf0, zb_top), (ua, yf0, za_top), "ZIQIN_STONE_CREAM")
            add_quad(l_bm, l_uv, (ub, yf1, zb_bot), (ua, yf1, za_bot), (ua, yf1, za_top), (ub, yf1, zb_top), "ZIQIN_STONE_CREAM")
            add_quad(l_bm, l_uv, (ua, yf0, za_top), (ub, yf0, zb_top), (ub, yf1, zb_top), (ua, yf1, za_top), "ROOF_MEMBRANE_WALK")
            add_quad(l_bm, l_uv, (ub, yf0, zb_bot), (ua, yf0, za_bot), (ua, yf1, za_bot), (ub, yf1, zb_bot), "SHADED_CORRIDOR")

    # -------------------------------------------------------------------------
    # F. 1F SEMICIRCULAR RED-BRICK ANNEX BAY & SSE COLONNADE PIERS/WINDOWS (photo 02!)
    # -------------------------------------------------------------------------
    # 1F semicircular red-brick annex bay projecting near u=-4.8, v=-8.8 (photo 02 right-center!)
    if lod <= 1:
        add_cylinder(l_bm, l_uv, -4.6, -8.4, 3.1, 3.1, 0.0, 0.85, arc_segs,
                     "STONE_PLINTH", ang0=math.radians(-180.0), ang1=0.0, close_ends=True)
        add_cylinder(l_bm, l_uv, -4.6, -8.4, 3.0, 3.0, 0.85, 4.45, arc_segs,
                     "ZIQIN_BRICK", uv_top="ROOF_MEMBRANE_WALK",
                     ang0=math.radians(-180.0), ang1=0.0, close_ends=True)
        add_cylinder(l_bm, l_uv, -4.6, -8.4, 3.08, 3.08, 3.15, 3.95, arc_segs,
                     "LOUVER_METAL", ang0=math.radians(-180.0), ang1=0.0, close_ends=True)

    # SSE colonnade scored cream-stone vertical piers & large dark-framed studio windows (photo 02!)
    if lod == 0:
        for px in (-18.6, -15.4, -12.0, -8.6):
            add_box(l_bm, l_uv, px, -8.65, 1.15, h_body, 1.35, 0.65, "ZIQIN_STONE_CREAM")
        for wx0, wx1 in ((-17.6, -16.3), (-14.4, -12.9), (-11.0, -9.5), (-7.6, -5.2)):
            for zwa, zwb in ((1.45, 4.35), (5.25, 8.15), (9.05, 11.75)):
                add_quad(l_bm, l_uv, (wx0, -8.86, zwa), (wx1, -8.86, zwa),
                         (wx1, -8.86, zwb), (wx0, -8.86, zwb), "DARK_CURTAIN_WALL")
                add_win_quad(l_bmw, l_uvw, (wx0 + 0.08, -8.92, zwa + 0.06), (wx1 - 0.08, -8.92, zwa + 0.06),
                             (wx1 - 0.08, -8.92, zwb - 0.06), (wx0 + 0.08, -8.92, zwb - 0.06))

        # NE wing stepped vertical cream-stone piers & narrow slit windows (photo 01 far-right & crop_ziqin!)
        for py in (0.4, 3.6, 6.8, 10.0, 13.0):
            # Stepped vertical fin projecting slightly from E edge (u=+20.2)
            add_box(l_bm, l_uv, 20.1, py, 0.0, h_body + 1.35, 0.95, 1.15, "ZIQIN_STONE_CREAM", uv_top="ROOF_MEMBRANE_WALK")
        for wy0, wy1 in ((1.2, 2.8), (4.4, 6.0), (7.6, 9.2), (10.8, 12.2)):
            for zwa, zwb in ((1.5, 4.3), (5.2, 8.0), (8.9, 11.6)):
                add_quad(l_bm, l_uv, (20.15, wy0, zwa), (20.15, wy1, zwa),
                         (20.15, wy1, zwb), (20.15, wy0, zwb), "DARK_CURTAIN_WALL")
                add_win_quad(l_bmw, l_uvw, (20.22, wy0 + 0.08, zwa + 0.06), (20.22, wy1 - 0.08, zwa + 0.06),
                             (20.22, wy1 - 0.08, zwb - 0.06), (20.22, wy0 + 0.08, zwb - 0.06))

        # NW curved auditorium facade windows along v03..v07
        for i in range(2, 7):
            pA, pB = loc_pts[i], loc_pts[i + 1]
            dx, dy = pB[0] - pA[0], pB[1] - pA[1]
            L = math.hypot(dx, dy)
            if L < 2.2:
                continue
            tx, ty = dx / L, dy / L
            nx, ny = dy / L, -dx / L
            for zwa, zwb in ((5.4, 8.0), (9.0, 11.4)):
                q0 = (pA[0] + tx * 0.55 + nx * 0.06, pA[1] + ty * 0.55 + ny * 0.06)
                q1 = (pB[0] - tx * 0.55 + nx * 0.06, pB[1] - ty * 0.55 + ny * 0.06)
                add_quad(l_bm, l_uv, (q0[0], q0[1], zwa), (q1[0], q1[1], zwa),
                         (q1[0], q1[1], zwb), (q0[0], q0[1], zwb), "DARK_CURTAIN_WALL")
                add_win_quad(l_bmw, l_uvw, (q0[0] + nx * 0.05, q0[1] + ny * 0.05, zwa + 0.06),
                             (q1[0] + nx * 0.05, q1[1] + ny * 0.05, zwa + 0.06),
                             (q1[0] + nx * 0.05, q1[1] + ny * 0.05, zwb - 0.06),
                             (q0[0] + nx * 0.05, q0[1] + ny * 0.05, zwb - 0.06))

    merge_local_into_world(bm, uv, l_bm, l_uv, cx, cy, ang)
    if l_bmw is not None:
        merge_local_into_world(bm_win, uv_win, l_bmw, l_uvw, cx, cy, ang)
        l_bmw.free()
    l_bm.free()

    # Build world collision envelope covering BOTH the 19-pt footprint and the outer J-canopy sweep!
    ca_w, sa_w = math.cos(ang), math.sin(ang)
    env_loc = list(can_out) + [(20.8, -4.8), (20.8, 14.6), (4.0, 14.8), (-12.5, 9.0), (-20.0, -4.8), (-22.8, -12.2)]
    env_world = [(cx + u * ca_w - v * sa_w, cy + u * sa_w + v * ca_w) for u, v in env_loc]
    return [world_pts, env_world]


# ==============================================================================
# 5. YIFU BUILDING (sketch-yifu 逸夫楼 — International Academic Exchange Center)
# ==============================================================================

def build_yifu_building(bm, uv, bm_win, uv_win, it: dict, lod: int) -> list[list[tuple[float, float]]]:
    """
    Faithful 3D architectural recreation of Yifu Building (sketch-yifu) calibrated directly
    against 逸夫楼_01_端墙题字与长翼.webp, 逸夫楼_02_正门雨篷与窗列.webp,
    05_芙蓉三_02_楼群位置及屋面.jpg (bottom-left!), and 91_北区卫星俯视.png:
      - Exact 52.0 x 15.2m footprint aligned along South edge e00 (-12.65 deg).
      - West corner white Fujian scored granite stair & signage tower (Z=0..23.8m) with
        bold vertical gold "國際學術交流中心" on the West end wall & "逸夫樓" on the South pier!
      - Recessed crimson red-brick corner window bay + 6F main wing alternating crisp white
        granite piers, deep crimson red-brick horizontal spandrels & ribbon windows (_Win!),
        plus 6F recessed clerestory band!
      - Orange-red corrugated terracotta double-pitched hipped roof (Z=20.2..23.2m) with
        crisp pale ridge cap, strictly flush on the East end (0 overhang into Furong 3!).
      - Grand arched cream-stone porte-cochère entrance canopy projecting 6.8m SSW into the
        wide entrance courtyard (where b-156166981 is 31..41m away!) featuring twin fluted
        Ionic cream-stone columns, semicircular front arch pediment with deep-blue triangular
        emblem crest, ribbed pergola-vault roof, and ceremonial stone steps!
    """
    world_pts = ensure_ccw(to_blender_poly(it["poly_cs2"]))
    # p0=SW(48.2,138.5), p1=SE(99.0,127.1), p2=NE(100.6,140.6), p3=NW(51.7,153.3)
    p0, p1, p2, p3 = world_pts
    cx = 0.25 * sum(p[0] for p in world_pts)
    cy = 0.25 * sum(p[1] for p in world_pts)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    ca, sa = math.cos(-ang), math.sin(-ang)
    loc_pts = [((x - cx) * ca - (y - cy) * sa, (x - cx) * sa + (y - cy) * ca) for x, y in world_pts]

    us = [p[0] for p in loc_pts]
    vs = [p[1] for p in loc_pts]
    u_min, u_max = min(us), max(us)
    v_min, v_max = min(vs), max(vs)
    L = u_max - u_min  # ~52.0m
    W = v_max - v_min  # ~14.4m average (keep East strictly <= u_max!)
    # Use clean rectangle inset 0.15m inside exact 4-pt trapezoid so zero East protrusion toward Furong 3!
    x_w = u_min + 0.15
    x_e = u_max - 0.45   # extra 0.45m East safety margin -> >2.5m clear of Furong 3!
    y_s = v_min + 0.35
    y_n = v_max - 0.55
    body_L = x_e - x_w
    body_W = y_n - y_s
    bx = 0.5 * (x_w + x_e)
    by = 0.5 * (y_s + y_n)

    l_bm = bmesh.new()
    l_uv = l_bm.loops.layers.uv.new("UVMap")
    l_bmw = bmesh.new() if lod == 0 else None
    l_uvw = l_bmw.loops.layers.uv.new("UVMap") if lod == 0 else None

    z_plinth = 1.0
    fh = 3.20
    z_5f = z_plinth + 5 * fh     # 17.0m (top of main 5F red-brick/granite frame)
    z_eave = z_5f + 3.00         # 20.0m (top of 6F recessed clerestory band / eave)
    z_ridge = 23.0               # 23.0m (orange-red corrugated hipped roof ridge)
    z_tower = 23.8               # 23.8m (West white granite corner signage tower)

    # Split X coordinate between West Granite Tower (9.2m wide) and Main 6F Wing (~41.5m)
    x_tw_e = x_w + 9.2
    x_tw_cx = 0.5 * (x_w + x_tw_e)
    tw_L = x_tw_e - x_w

    # -------------------------------------------------------------------------
    # A. WEST CORNER WHITE GRANITE SIGNAGE TOWER + RECESSED CRIMSON BAY
    # -------------------------------------------------------------------------
    # Front-west granite corner signage pillar (u = x_w .. x_w+4.4)
    x_gp_e = x_w + 4.4
    gp_cx = 0.5 * (x_w + x_gp_e)
    gp_L = x_gp_e - x_w

    if lod == 2:
        # Clean crisp West granite tower + Main crimson/granite wing + granite cornice & East frame + orange-red hipped roof
        # Terminate crimson brick core 1.65m short of x_e so East face NEVER coplanarly Z-fights with East granite end wall!
        x_core_e = x_e - 1.65
        add_box(l_bm, l_uv, x_tw_cx, by, 0.0, z_tower, tw_L, body_W, "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK")
        add_box(l_bm, l_uv, 0.5 * (x_tw_e + x_core_e), by, 0.0, z_eave, x_core_e - x_tw_e, body_W, "CRIMSON_BRICK", skip_top=True)
        add_box(l_bm, l_uv, 0.5 * (x_tw_e + x_e), by, z_5f, z_5f + 0.85, x_e - x_tw_e + 0.25, body_W + 0.25, "GRANITE_SCORED")
        add_box(l_bm, l_uv, x_e - 0.85, by, 0.0, z_eave, 1.7, body_W + 0.15, "GRANITE_SCORED")
    else:
        # Ground granite base wrapping entire building
        add_box(l_bm, l_uv, bx, by, 0.0, z_plinth, body_L + 0.16, body_W + 0.16, "STONE_PLINTH")

        # West Granite Corner Tower (full height Z=1.0..23.8m, clad in white Fujian scored granite!)
        add_box(l_bm, l_uv, gp_cx, by, z_plinth, z_tower, gp_L, body_W, "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK")
        # Tower rear/upper crown spanning behind the recessed crimson bay (u=x_gp_e..x_tw_e)
        rec_cx = 0.5 * (x_gp_e + x_tw_e)
        rec_L = x_tw_e - x_gp_e
        add_box(l_bm, l_uv, rec_cx, by + 0.30, z_plinth, z_eave, rec_L, body_W - 0.60, "CRIMSON_BRICK", skip_top=True)
        add_box(l_bm, l_uv, rec_cx, by, z_eave, z_tower - 0.35, rec_L, body_W, "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK")

        # Recessed crimson bay windows on South face of tower (5 floors matching 逸夫楼_01!)
        for fl in range(1, 6):
            za = z_plinth + fl * fh + 0.55
            zb = z_plinth + (fl + 1) * fh - 0.55
            ys_r = y_s + 0.54
            add_quad(l_bm, l_uv, (x_gp_e + 0.35, ys_r, za), (x_tw_e - 0.35, ys_r, za),
                     (x_tw_e - 0.35, ys_r, zb), (x_gp_e + 0.35, ys_r, zb), "DARK_CURTAIN_WALL")
            if lod == 0 and l_bmw is not None:
                add_win_quad(l_bmw, l_uvw, (x_gp_e + 0.42, ys_r - 0.06, za + 0.05),
                             (x_tw_e - 0.42, ys_r - 0.06, za + 0.05),
                             (x_tw_e - 0.42, ys_r - 0.06, zb - 0.05),
                             (x_gp_e + 0.42, ys_r - 0.06, zb - 0.05))

        # Bold Vertical Bronze-Gold Signage Plaques (exact match to 逸夫楼_01 & 05_芙蓉三_02!)
        # 1) "逸夫樓" on South face of West granite corner pier!
        add_quad(l_bm, l_uv, (gp_cx - 1.25, y_s - 0.06, 10.8), (gp_cx + 1.25, y_s - 0.06, 10.8),
                 (gp_cx + 1.25, y_s - 0.06, 20.8), (gp_cx - 1.25, y_s - 0.06, 20.8), "PLAQUE_YIFU_MAIN")
        # 2) "國際學術交流中心" on West end wall of granite tower (facing WNW toward main road!)
        add_quad(l_bm, l_uv, (x_w - 0.06, by + 1.45, 7.6), (x_w - 0.06, by - 1.45, 7.6),
                 (x_w - 0.06, by - 1.45, 21.6), (x_w - 0.06, by + 1.45, 21.6), "PLAQUE_YIFU_INTL")

        # Granite frame pier separating tower crimson bay from main ribbon wing (exact vertical granite frame in 逸夫楼_01!)
        add_box(l_bm, l_uv, x_tw_e + 1.8, by, z_plinth, z_eave + 1.15, 3.6, body_W + 0.14,
                "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK")

        # ---------------------------------------------------------------------
        # B. MAIN 6-STORY WING (u = x_tw_e + 3.6 .. x_e):
        #    White Fujian Granite Frame + Deep Crimson Brick Spandrels + Continuous Ribbon Windows!
        # ---------------------------------------------------------------------
        x_w0 = x_tw_e + 3.6
        x_w1 = x_e - 1.6
        mw_cx = 0.5 * (x_w0 + x_e)
        mw_L = x_e - x_w0
        # Terminate brick core & 6F clerestory cleanly inside East granite end wall (x_e - 1.65) -> ZERO East-wall Z-fighting!
        x_core_e = x_e - 1.65
        core_cx = 0.5 * (x_w0 + x_core_e)
        core_L = x_core_e - x_w0
        # Core body up to 5F (crimson brick) + 6F recessed clerestory + East white granite end pier
        add_box(l_bm, l_uv, core_cx, by, z_plinth, z_5f, core_L, body_W - 0.20, "CRIMSON_BRICK", skip_top=True)
        # 6F slightly recessed clerestory penthouse band (Z = 17.0 .. 20.0m)
        add_box(l_bm, l_uv, core_cx, by, z_5f, z_eave, core_L, body_W - 1.10, "DARK_CURTAIN_WALL", skip_top=True)
        # White granite cornice fascia / eaves wrapping 5F top & 6F roof eave
        add_box(l_bm, l_uv, mw_cx, by, z_5f - 0.25, z_5f + 0.55, mw_L + 0.25, body_W + 0.25,
                "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK", uv_bot="SHADED_CORRIDOR", skip_bot=False)
        add_box(l_bm, l_uv, mw_cx, by, z_eave - 0.35, z_eave + 0.18, mw_L + 0.25, body_W + 0.35,
                "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK", uv_bot="SHADED_CORRIDOR", skip_bot=False)
        # East granite end wall frame (flush on East so >2.4m clear of Furong 3, capped cleanly under 6F eave cornice!)
        add_box(l_bm, l_uv, x_e - 0.85, by, z_plinth, z_eave - 0.35, 1.7, body_W + 0.10,
                "GRANITE_SCORED", skip_top=True)

        # Rhythmic faceted bay windows & deep crimson brick spandrel bands on South & North facades!
        n_bays = 9 if lod == 0 else 5
        bay_w = (x_w1 - x_w0) / n_bays
        for side_sign, y_face in ((-1.0, y_s + 0.10), (+1.0, y_n - 0.10)):
            # Intermediate granite structural piers (matching 逸夫楼_01!)
            if lod == 0:
                for bi in range(n_bays + 1):
                    px = x_w0 + bi * bay_w
                    add_box(l_bm, l_uv, px, y_face + side_sign * 0.16, z_plinth, z_5f, 0.38, 0.36, "GRANITE_SCORED")
            for bi in range(n_bays):
                xa = x_w0 + bi * bay_w + 0.24
                xb = x_w0 + (bi + 1) * bay_w - 0.24
                for fl in range(5):
                    # Skip 1F center where porte-cochère entrance vestibule connects
                    if side_sign < 0 and fl == 0 and xa > x_w0 - 2.0 and xb < x_w0 + 13.0:
                        continue
                    za = z_plinth + fl * fh + 1.05
                    zb = z_plinth + (fl + 1) * fh - 0.25
                    yw = y_face + side_sign * 0.14
                    if side_sign < 0:
                        add_quad(l_bm, l_uv, (xa, yw, za), (xb, yw, za), (xb, yw, zb), (xa, yw, zb), "DARK_CURTAIN_WALL")
                        if lod == 0 and l_bmw is not None:
                            add_win_quad(l_bmw, l_uvw, (xa + 0.06, yw - 0.06, za + 0.05),
                                         (xb - 0.06, yw - 0.06, za + 0.05),
                                         (xb - 0.06, yw - 0.06, zb - 0.05),
                                         (xa + 0.06, yw - 0.06, zb - 0.05))
                    else:
                        add_quad(l_bm, l_uv, (xb, yw, za), (xa, yw, za), (xa, yw, zb), (xb, yw, zb), "DARK_CURTAIN_WALL")
                        if lod == 0 and l_bmw is not None:
                            add_win_quad(l_bmw, l_uvw, (xb - 0.06, yw + 0.06, za + 0.05),
                                         (xa + 0.06, yw + 0.06, za + 0.05),
                                         (xa + 0.06, yw + 0.06, zb - 0.05),
                                         (xb - 0.06, yw + 0.06, zb - 0.05))
                # 6F clerestory ribbon windows (_Win!)
                if lod == 0 and l_bmw is not None:
                    zc0, zc1 = z_5f + 0.85, z_eave - 0.55
                    yc = y_face - side_sign * 0.42
                    if side_sign < 0:
                        add_win_quad(l_bmw, l_uvw, (xa + 0.08, yc - 0.06, zc0), (xb - 0.08, yc - 0.06, zc0),
                                     (xb - 0.08, yc - 0.06, zc1), (xa + 0.08, yc - 0.06, zc1))
                    else:
                        add_win_quad(l_bmw, l_uvw, (xb - 0.08, yc + 0.06, zc0), (xa + 0.08, yc + 0.06, zc0),
                                     (xa + 0.08, yc + 0.06, zc1), (xb - 0.08, yc + 0.06, zc1))

        # Subtle granite vertical frame windows on the wide West-mid granite pier (u=x_tw_e..x_w0)
        if lod == 0:
            for fl in range(5):
                za = z_plinth + fl * fh + 1.05
                zb = z_plinth + (fl + 1) * fh - 0.35
                xa, xb = x_tw_e + 0.75, x_w0 - 0.75
                add_quad(l_bm, l_uv, (xa, y_s - 0.13, za), (xb, y_s - 0.13, za),
                         (xb, y_s - 0.13, zb), (xa, y_s - 0.13, zb), "DARK_CURTAIN_WALL")
                add_win_quad(l_bmw, l_uvw, (xa + 0.06, y_s - 0.19, za + 0.05), (xb - 0.06, y_s - 0.19, za + 0.05),
                             (xb - 0.06, y_s - 0.19, zb - 0.05), (xa + 0.06, y_s - 0.19, zb - 0.05))

    # -------------------------------------------------------------------------
    # C. ORANGE-RED CORRUGATED PITCHED HIPPED ROOF (confirmed in 05_芙蓉三_02!)
    #    Strictly ZERO East overhang past x_e + 0.20 so >2.2m clear of Furong 3!
    # -------------------------------------------------------------------------
    rx0 = x_tw_e - 0.2
    rx1 = x_e + 0.20
    ry0 = y_s - 0.35
    ry1 = y_n + 0.35
    # Hip ridge inset nicely from East end (4.2m hip) and abutting West tower parapet
    rg_x0 = rx0 + 1.2
    rg_x1 = rx1 - 4.0
    rg_y = by
    # South roof slope (CCW outward: rx0,ry0 -> rx1,ry0 -> rg_x1,rg_y -> rg_x0,rg_y)
    add_quad(l_bm, l_uv, (rx0, ry0, z_eave), (rx1, ry0, z_eave),
             (rg_x1, rg_y, z_ridge), (rg_x0, rg_y, z_ridge), "YIFU_ROOF_TILE")
    # North roof slope
    add_quad(l_bm, l_uv, (rx1, ry1, z_eave), (rx0, ry1, z_eave),
             (rg_x0, rg_y, z_ridge), (rg_x1, rg_y, z_ridge), "YIFU_ROOF_TILE")
    # East hip triangle
    add_tri(l_bm, l_uv, (rx1, ry0, z_eave), (rx1, ry1, z_eave), (rg_x1, rg_y, z_ridge), "YIFU_ROOF_TILE")
    # West hip triangle (joins into West granite tower)
    add_tri(l_bm, l_uv, (rx0, ry1, z_eave), (rx0, ry0, z_eave), (rg_x0, rg_y, z_ridge), "YIFU_ROOF_TILE")
    # Crisp pale ridge cap beam (visible in 05_芙蓉三_02_楼群位置及屋面.jpg!)
    if lod <= 1:
        add_box(l_bm, l_uv, 0.5 * (rg_x0 + rg_x1), rg_y, z_ridge - 0.15, z_ridge + 0.30,
                rg_x1 - rg_x0 + 0.4, 0.72, "ROOF_MEMBRANE_WALK")
        # Raised terracotta skylight/penthouse cap on top of West granite tower (visible in crop_yifu.png!)
        add_box(l_bm, l_uv, x_tw_cx, by, z_tower, z_tower + 1.05, tw_L * 0.55, body_W * 0.46,
                "YIFU_ROOF_TILE", uv_top="YIFU_ROOF_TILE")

    # -------------------------------------------------------------------------
    # D. GRAND ARCHED CREAM-STONE PORTE-COCHÈRE ENTRANCE CANOPY (逸夫楼_01 & 02!)
    #    Centered at u = x_w + 15.5m (t=0.30 along South edge -> 36m clear of annex b-156166981!)
    #    Projects 6.6m SSW (-Y) with twin fluted Ionic columns, semicircular arch,
    #    blue triangular emblem crest at keystone, ribbed pergola-vault roof & steps!
    # -------------------------------------------------------------------------
    pc_cx = x_w + 16.5
    pc_w = 10.6
    pc_depth = 6.6
    pc_y_front = y_s - pc_depth
    pc_y_back = y_s + 0.2

    if lod == 2:
        add_box(l_bm, l_uv, pc_cx, 0.5 * (pc_y_front + pc_y_back), 0.0, 6.8, pc_w, pc_depth,
                "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK")
    else:
        # Ceremonial stone entrance steps & raised porch terrace
        add_box(l_bm, l_uv, pc_cx, pc_y_back - 1.4, 0.0, 0.85, pc_w * 0.82, 2.8, "STONE_PLINTH")
        if lod == 0:
            add_box(l_bm, l_uv, pc_cx, pc_y_back - 2.95, 0.0, 0.52, pc_w * 0.72, 0.55, "STONE_PLINTH")
            add_box(l_bm, l_uv, pc_cx, pc_y_back - 3.45, 0.0, 0.25, pc_w * 0.68, 0.50, "STONE_PLINTH")

        # Recessed glazed hotel lobby entrance doors behind porte-cochère (cleanly forward of brick wall!)
        add_box(l_bm, l_uv, pc_cx, y_s - 0.06, 0.85, 4.4, pc_w * 0.62, 0.30, "DARK_CURTAIN_WALL")
        if lod == 0 and l_bmw is not None:
            add_win_quad(l_bmw, l_uvw, (pc_cx - 2.8, y_s - 0.27, 0.95),
                         (pc_cx + 2.8, y_s - 0.27, 0.95),
                         (pc_cx + 2.8, y_s - 0.27, 4.25),
                         (pc_cx - 2.8, y_s - 0.27, 4.25))

        # Twin front fluted Ionic cream-stone columns + rear wall pilasters
        col_segs_pc = 16 if lod == 0 else 8
        for sx_c in (pc_cx - pc_w * 0.44, pc_cx + pc_w * 0.44):
            # Square granite plinth pedestal (Z=0..1.35m)
            add_box(l_bm, l_uv, sx_c, pc_y_front + 0.55, 0.0, 1.35, 1.15, 1.15, "GRANITE_SCORED")
            # Cylindrical cream-stone column shaft (Z=1.35..5.10m)
            add_cylinder(l_bm, l_uv, sx_c, pc_y_front + 0.55, 0.42, 0.39, 1.35, 5.10, col_segs_pc, "GRANITE_SCORED")
            # Molded Ionic scroll capital block (Z=5.10..5.65m)
            add_box(l_bm, l_uv, sx_c, pc_y_front + 0.55, 5.10, 5.65, 1.25, 1.10, "GRANITE_SCORED",
                    uv_bot="SHADED_CORRIDOR", skip_bot=False)
            # Side granite abutment pier back at building face
            add_box(l_bm, l_uv, sx_c, pc_y_back - 0.55, 0.0, 5.65, 1.15, 1.15, "GRANITE_SCORED")
            # Longitudinal side entablature beam linking behind front pediment (yf_in = pc_y_front+0.92) to building!
            beam_y0 = pc_y_front + 0.92
            add_box(l_bm, l_uv, sx_c, 0.5 * (beam_y0 + pc_y_back), 5.35, 6.75, 0.88, pc_y_back - beam_y0,
                    "GRANITE_SCORED", uv_top="ROOF_MEMBRANE_WALK", uv_bot="SHADED_CORRIDOR", skip_bot=False)

        # TRUE SEMICIRCULAR ARCHED FRONT FASCIA / PEDIMENT (Z=4.2..7.7m, arch opening radius=3.95m!)
        arch_r = pc_w * 0.37
        arch_z0 = 3.85
        n_arch = 12 if lod == 0 else 6
        yf_out = pc_y_front
        yf_in = pc_y_front + 0.92
        x_left = pc_cx - pc_w * 0.50
        x_right = pc_cx + pc_w * 0.50

        def top_ridge_z(x: float) -> float:
            # Shallow pediment crest: 7.15m at sides rising cleanly to 8.48m at center so keystone emblem sits 100% flush!
            t = abs(x - pc_cx) / (pc_w * 0.50)
            return 8.48 - 1.33 * t

        # Spandrel panels flanking the semicircular arch + arch ring soffit (100% watertight!)
        # Build piecewise quads from arch curve up to shallow gable roofline
        arch_pts = []
        for i in range(n_arch + 1):
            a = math.pi * (1.0 - i / n_arch)  # pi (left) -> 0 (right)
            ax = pc_cx + arch_r * math.cos(a)
            az = arch_z0 + arch_r * math.sin(a)
            arch_pts.append((ax, az))

        # Left & right outer vertical spandrel strips outside arch springers
        add_box(l_bm, l_uv, 0.5 * (x_left + arch_pts[0][0]), 0.5 * (yf_out + yf_in),
                5.4, top_ridge_z(arch_pts[0][0]), arch_pts[0][0] - x_left, yf_in - yf_out,
                "GRANITE_SCORED", uv_bot="SHADED_CORRIDOR", skip_bot=False)
        add_box(l_bm, l_uv, 0.5 * (arch_pts[-1][0] + x_right), 0.5 * (yf_out + yf_in),
                5.4, top_ridge_z(arch_pts[-1][0]), x_right - arch_pts[-1][0], yf_in - yf_out,
                "GRANITE_SCORED", uv_bot="SHADED_CORRIDOR", skip_bot=False)

        for i in range(n_arch):
            ax0, az0 = arch_pts[i]
            ax1, az1 = arch_pts[i + 1]
            tz0 = max(az0 + 0.45, top_ridge_z(ax0))
            tz1 = max(az1 + 0.45, top_ridge_z(ax1))
            # Front (-Y) spandrel face
            add_quad(l_bm, l_uv, (ax0, yf_out, az0), (ax1, yf_out, az1),
                     (ax1, yf_out, tz1), (ax0, yf_out, tz0), "GRANITE_SCORED")
            # Back (+Y) spandrel face
            add_quad(l_bm, l_uv, (ax1, yf_in, az1), (ax0, yf_in, az0),
                     (ax0, yf_in, tz0), (ax1, yf_in, tz1), "GRANITE_SCORED")
            # Top pitched crest coping (+Z)
            add_quad(l_bm, l_uv, (ax0, yf_out, tz0), (ax1, yf_out, tz1),
                     (ax1, yf_in, tz1), (ax0, yf_in, tz0), "ROOF_MEMBRANE_WALK")
            # Underside arch intrados soffit (normal points inward/downward toward arch center!)
            add_quad(l_bm, l_uv, (ax1, yf_out, az1), (ax0, yf_out, az0),
                     (ax0, yf_in, az0), (ax1, yf_in, az1), "SHADED_CORRIDOR")

        # Iconic deep-blue triangular emblem crest mounted strictly flush inside the pediment keystone!
        add_quad(l_bm, l_uv, (pc_cx - 0.72, yf_out - 0.08, 7.10), (pc_cx + 0.72, yf_out - 0.08, 7.10),
                 (pc_cx + 0.72, yf_out - 0.08, 8.32), (pc_cx - 0.72, yf_out - 0.08, 8.32), "YIFU_EMBLEM_CREST")

        # Ribbed arched pergola-vault roof spanning from front arch back to facade (matches photo 02 & crop_yifu!)
        n_ribs = 5 if lod == 0 else 0
        for ri in range(n_ribs):
            ry = yf_in + (pc_y_back - yf_in) * ((ri + 1) / (n_ribs + 1))
            for i in range(n_arch):
                ax0, az0 = arch_pts[i]
                ax1, az1 = arch_pts[i + 1]
                # Arched transverse rib beam (top & bottom faces!)
                add_quad(l_bm, l_uv, (ax0, ry - 0.16, az0 + 0.30), (ax1, ry - 0.16, az1 + 0.30),
                         (ax1, ry + 0.16, az1 + 0.30), (ax0, ry + 0.16, az0 + 0.30), "ROOF_MEMBRANE_WALK")
                add_quad(l_bm, l_uv, (ax1, ry - 0.16, az1), (ax0, ry - 0.16, az0),
                         (ax0, ry + 0.16, az0), (ax1, ry + 0.16, az1), "SHADED_CORRIDOR")
                add_quad(l_bm, l_uv, (ax0, ry - 0.16, az0), (ax1, ry - 0.16, az1),
                         (ax1, ry - 0.16, az1 + 0.30), (ax0, ry - 0.16, az0 + 0.30), "GRANITE_SCORED")
                add_quad(l_bm, l_uv, (ax1, ry + 0.16, az1), (ax0, ry + 0.16, az0),
                         (ax0, ry + 0.16, az0 + 0.30), (ax1, ry + 0.16, az1 + 0.30), "GRANITE_SCORED")
        # Curved skylight canopy roof deck riding over the arched ribs!
        for i in range(n_arch):
            ax0, az0 = arch_pts[i]
            ax1, az1 = arch_pts[i + 1]
            # Upper curved glazing deck (+Z outward)
            add_quad(l_bm, l_uv, (ax0, yf_in, az0 + 0.34), (ax1, yf_in, az1 + 0.34),
                     (ax1, pc_y_back, az1 + 0.34), (ax0, pc_y_back, az0 + 0.34), "DARK_CURTAIN_WALL")
            # Underside soffit (-Z inward) so ZERO backface holes looking up through the porte-cochère!
            add_quad(l_bm, l_uv, (ax1, yf_in, az1 + 0.30), (ax0, yf_in, az0 + 0.30),
                     (ax0, pc_y_back, az0 + 0.30), (ax1, pc_y_back, az1 + 0.30), "SHADED_CORRIDOR")

    merge_local_into_world(bm, uv, l_bm, l_uv, cx, cy, ang)
    if l_bmw is not None:
        merge_local_into_world(bm_win, uv_win, l_bmw, l_uvw, cx, cy, ang)
        l_bmw.free()
    l_bm.free()

    # Return both main body world rect and porte-cochère world rect for exact zero-collision audit!
    ca_w, sa_w = math.cos(ang), math.sin(ang)
    def to_w(u, v):
        return (cx + u * ca_w - v * sa_w, cy + u * sa_w + v * ca_w)
    body_env = [to_w(x_w - 0.15, y_s - 0.35), to_w(x_e + 0.22, y_s - 0.35),
                to_w(x_e + 0.22, y_n + 0.35), to_w(x_w - 0.15, y_n + 0.35)]
    pc_env = [to_w(pc_cx - pc_w * 0.5, pc_y_front), to_w(pc_cx + pc_w * 0.5, pc_y_front),
              to_w(pc_cx + pc_w * 0.5, pc_y_back), to_w(pc_cx - pc_w * 0.5, pc_y_back)]
    return [body_env, pc_env]


# ==============================================================================
# COLLISION AUDIT, MESH INTEGRITY AUDIT, FBX EXPORT & SETTINGS.JSON
# ==============================================================================

def run_collision_audit(bp_data: dict, envelopes_by_bldg: dict[str, list[list[tuple[float, float]]]]) -> dict:
    """Audit EVERY building envelope (including skybridge, Ziqin canopy & Yifu porte-cochère) vs ALL 188 other items!"""
    target_set = set(TARGET_IDS)
    others = [it for it in bp_data["items"] if it["id"] not in target_set]
    assert len(others) == 188, f"Expected 188 non-cluster blueprint items, got {len(others)}"

    collisions = []
    min_clearances = {}
    for bid, envs in envelopes_by_bldg.items():
        best_d = 1e9
        best_nb = ""
        for env in envs:
            for o in others:
                op = to_blender_poly(o["poly_cs2"])
                d = poly_min_dist_2d(env, op)
                if d < 0.0:
                    collisions.append((bid, o["id"], o["name"]))
                if d < best_d:
                    best_d = d
                    best_nb = f"{o['id']} ({o['name']})"
        min_clearances[bid] = {"min_clearance_m": round(best_d, 2), "nearest_neighbor": best_nb}

    assert len(collisions) == 0, f"COLLISION DETECTED against blueprint items: {collisions}"
    print(f"[AUDIT] Zero-Collision Audit PASSED: 0 collisions vs ALL {len(others)} other blueprint items!")
    for bid, info in min_clearances.items():
        print(f"        {bid:14s} -> min_clearance={info['min_clearance_m']:5.2f}m ({info['nearest_neighbor']})")
    return {"checked_against_items": len(others), "collisions": 0, "min_clearances": min_clearances}


def audit_mesh_integrity(name: str, bm, is_win: bool = False) -> dict:
    bm.normal_update()
    xs, ys, zs = [], [], []
    bad_ngons = 0
    degen = 0
    for v in bm.verts:
        for c in (v.co.x, v.co.y, v.co.z):
            assert math.isfinite(c), f"{name}: Non-finite vertex coordinate!"
        xs.append(v.co.x)
        ys.append(v.co.y)
        zs.append(v.co.z)
    for f in bm.faces:
        if len(f.verts) not in (3, 4):
            bad_ngons += 1
        if f.calc_area() < 1e-6:
            degen += 1
    assert bad_ngons == 0, f"{name}: Found {bad_ngons} N-gons!"
    assert degen == 0, f"{name}: Found {degen} degenerate zero-area faces!"
    bounds = {
        "verts": len(bm.verts),
        "faces": len(bm.faces),
        "x_min": round(min(xs), 2), "x_max": round(max(xs), 2),
        "y_min": round(min(ys), 2), "y_max": round(max(ys), 2),
        "z_min": round(min(zs), 3), "z_max": round(max(zs), 2),
    }
    assert bounds["x_min"] >= -LOT_HALF_W and bounds["x_max"] <= LOT_HALF_W, f"{name} X out of bounds: {bounds}"
    assert bounds["y_min"] >= -LOT_HALF_D and bounds["y_max"] <= LOT_HALF_D, f"{name} Y out of bounds: {bounds}"
    if not is_win:
        assert abs(bounds["z_min"]) < 1e-4, f"{name} Z_min must be 0.00m, got {bounds['z_min']}"
    return bounds


def verify_emissive_black() -> int:
    import numpy as np
    emis_path = OUT_DIR / f"{ASSET_NAME}_Emissive.png"
    assert emis_path.is_file(), f"Missing {emis_path}! Run generate_p3_t2_nanqiang_textures.py first."
    img = bpy.data.images.load(str(emis_path), check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    max_rgb = float(buf.reshape(-1, 4)[:, :3].max())
    assert (w, h) == (2048, 2048), f"Expected 2048x2048 Emissive, got {(w, h)}"
    assert max_rgb == 0.0, f"CRITICAL: {ASSET_NAME}_Emissive.png must be pure black (0,0,0), got max={max_rgb}!"
    return 0


def make_material(name: str, bc_path: Path, nm_path: Path, mm_path: Path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    tbc = nt.nodes.new("ShaderNodeTexImage")
    tbc.image = bpy.data.images.load(str(bc_path), check_existing=True)
    tbc.location = (-600, 260)
    nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])

    tmm = nt.nodes.new("ShaderNodeTexImage")
    tmm.image = bpy.data.images.load(str(mm_path), check_existing=True)
    tmm.image.colorspace_settings.name = "Non-Color"
    tmm.location = (-600, 0)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-340, 20)
    nt.links.new(tmm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    inv.location = (-340, -140)
    nt.links.new(tmm.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

    tnm = nt.nodes.new("ShaderNodeTexImage")
    tnm.image = bpy.data.images.load(str(nm_path), check_existing=True)
    tnm.image.colorspace_settings.name = "Non-Color"
    tnm.location = (-600, -280)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.78
    nmap.location = (-280, -280)
    nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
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
        apply_scale_options='FBX_SCALE_NONE',  # Mandatory CS2 1:1 rule!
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

    # 1. Strict Single-Sided Backface Culling on main material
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

    # 2. Temporary single-sided reflective dark-glass QA shader on _Win (FBX already exported with 0 mats!)
    win_mat = bpy.data.materials.new("QA_Win_Preview")
    win_mat.use_nodes = True
    w_nt = win_mat.node_tree
    wbsdf = w_nt.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.07, 0.16, 0.27, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.09
    wbsdf.inputs["Metallic"].default_value = 0.35
    w_geom = w_nt.nodes.new("ShaderNodeNewGeometry")
    w_tr = w_nt.nodes.new("ShaderNodeBsdfTransparent")
    w_mix = w_nt.nodes.new("ShaderNodeMixShader")
    w_nt.links.new(w_geom.outputs["Backfacing"], w_mix.inputs["Fac"])
    w_nt.links.new(wbsdf.outputs["BSDF"], w_mix.inputs[1])
    w_nt.links.new(w_tr.outputs["BSDF"], w_mix.inputs[2])
    w_nt.links.new(w_mix.outputs["Shader"], w_nt.nodes["Material Output"].inputs["Surface"])
    ow.data.materials.append(win_mat)

    # 3. Campus Ground + Blueprint Context Footprints (Water/Buildings) for spatial verification
    qa_props = []
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, -0.05))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("QA_Ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.36, 0.44, 0.33, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    gnd.data.materials.append(gm)
    qa_props.append(gnd)

    # Paved courtyard pads directly around our 5 hero buildings so ground contact reads cleanly
    bm_res = bmesh.new()
    bm_wat = bmesh.new()
    target_set = set(TARGET_IDS)
    for it in bp_data["items"]:
        if it["id"] in target_set:
            continue
        pts = ensure_ccw(to_blender_poly(it["poly_cs2"]))
        tbm = bm_wat if it["kind"] == "water" else bm_res
        loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
        tris = geometry.tessellate_polygon([loop_2d])
        z_pad = 0.06 if it["kind"] == "water" else 0.10
        vs = [tbm.verts.new((x, y, z_pad)) for x, y in pts]
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cz) < 1e-6:
                continue
            if cz < 0:
                i1, i2 = i2, i1
            try:
                tbm.faces.new((vs[i0], vs[i1], vs[i2]))
            except ValueError:
                pass

    for nm, bmx, col in [
        ("QA_ContextFootprints", bm_res, (0.48, 0.49, 0.47, 1.0)),
        ("QA_FurongLake",        bm_wat, (0.12, 0.45, 0.58, 1.0)),
    ]:
        m = bpy.data.meshes.new(nm)
        bmx.to_mesh(m)
        bmx.free()
        o = bpy.data.objects.new(nm, m)
        bpy.context.scene.collection.objects.link(o)
        mm = bpy.data.materials.new(nm + "_Mat")
        mm.use_nodes = True
        mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
        mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.82
        o.data.materials.append(mm)
        qa_props.append(o)

    # 4. Crisp Xiamen Subtropical Sunlight + Sky + Cycles
    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_d.energy = 4.2
    sun_d.angle = math.radians(1.0)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(44), math.radians(10), math.radians(-32))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.66, 0.80, 0.96, 1.0)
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
    scene.render.image_settings.file_format = 'PNG'

    def aim(loc, tgt, lens=36.0, rx=1800, ry=1080):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.type = 'PERSP'
        cam_d.lens = lens
        cam_d.clip_end = 5000.0
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry

    o0.hide_render = False
    ow.hide_render = False
    o1.hide_render = True
    o2.hide_render = True

    # Render 1: Full 5-building Cluster Aerial (clearly showing Nanqiang + Yifu + Ziqin & Furong Lake context!)
    aim((-170, -245, 255), (20, 48, 8), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2n_01_cluster_aerial.png")
    bpy.ops.render.render(write_still=True)

    # Render 2: Hero Oblique of Nanqiang Green Roofs + Coral-Terracotta Corridors + Skybridge + "莊漢水樓"!
    # Position camera SW looking NE so green roofs, South corridors, skybridge & "莊漢水樓" plaque are ALL crystal-clear!
    aim((-196, -8, 46), (-132, 68, 12), lens=38.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t2n_02_nanqiang_greenroofs_hero.png")
    bpy.ops.render.render(write_still=True)

    # Render 3: Dual Hero Close-Up Sheet for BOTH 自钦楼 & 逸夫楼 (stitched cleanly side-by-side at 2400x1080!)
    # Left half: 自钦楼 from ESE entrance plaza looking directly at curved canopy, twin columns, glass drum, red-brick porthole & "自欽樓"!
    tmp_zq = PREVIEW_DIR / "_tmp_ziqin.png"
    tmp_yf = PREVIEW_DIR / "_tmp_yifu.png"
    # Switch sun slightly East-South so Ziqin's ESE entrance & fin catch dramatic crisp sunlight!
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(28))
    aim((244, -101, 14.0), (199, -68, 8.2), lens=31.0, rx=1200, ry=1080)
    scene.render.filepath = str(tmp_zq)
    bpy.ops.render.render(write_still=True)

    # Right half: 逸夫楼 from SSW entrance courtyard showing West granite tower ("逸夫樓" + "國際學術交流中心"),
    # crimson brick ribbon bays, orange-red corrugated pitched roof & grand arched porte-cochère!
    sun.rotation_euler = (math.radians(42), math.radians(12), math.radians(-42))
    aim((26, 92, 18.5), (72, 138, 11.5), lens=38.0, rx=1200, ry=1080)
    scene.render.filepath = str(tmp_yf)
    bpy.ops.render.render(write_still=True)

    # Helper to cleanly stitch horizontally via Blender image pixel arrays
    import numpy as np
    def stitch_horizontal(paths: list[Path], out_path: Path):
        arrs = []
        h_ref = None
        for p in paths:
            im = bpy.data.images.load(str(p), check_existing=False)
            w_, h_ = im.size[0], im.size[1]
            buf = np.empty(w_ * h_ * 4, dtype=np.float32)
            im.pixels.foreach_get(buf)
            bpy.data.images.remove(im)
            arrs.append(buf.reshape(h_, w_, 4))
            h_ref = h_
        div = np.full((h_ref, 8, 4), (0.14, 0.16, 0.18, 1.0), dtype=np.float32)
        pieces = []
        for idx, a in enumerate(arrs):
            if idx > 0:
                pieces.append(div)
            pieces.append(a)
        combo = np.concatenate(pieces, axis=1)
        out_im = bpy.data.images.new("StitchedQA", width=combo.shape[1], height=combo.shape[0], alpha=False)
        out_im.pixels.foreach_set(combo.ravel())
        out_im.filepath_raw = str(out_path)
        out_im.file_format = 'PNG'
        out_im.save()
        bpy.data.images.remove(out_im)
        for p in paths:
            p.unlink(missing_ok=True)

    stitch_horizontal([tmp_zq, tmp_yf], PREVIEW_DIR / "p3t2n_03_ziqin_yifu_hero.png")

    # Render 4: Crisp 3-Panel Studio Triptych (Left=LOD0, Center=LOD1, Right=LOD2) at identical framing!
    for qp in qa_props:
        qp.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=2400, location=(20, 40, -0.02))
    sf = bpy.context.active_object
    sfm = bpy.data.materials.new("QA_Studio")
    sfm.use_nodes = True
    sfm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.44, 0.47, 0.42, 1.0)
    sfm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    sf.data.materials.append(sfm)

    sun.rotation_euler = (math.radians(46), math.radians(10), math.radians(-30))
    lod_tmps = []
    for tag, vis in [
        ("_tmp_lod0.png", (False, False, True, True)),
        ("_tmp_lod1.png", (True, True, False, True)),
        ("_tmp_lod2.png", (True, True, True, False)),
    ]:
        o0.hide_render, ow.hide_render, o1.hide_render, o2.hide_render = vis
        # Tight 3/4 oblique framing ALL 5 buildings clearly in each panel (800x960 -> 2416x960 triptych!)
        aim((-150, -245, 225), (22, 42, 8), lens=26.0, rx=800, ry=960)
        tp = PREVIEW_DIR / tag
        scene.render.filepath = str(tp)
        bpy.ops.render.render(write_still=True)
        lod_tmps.append(tp)

    stitch_horizontal(lod_tmps, PREVIEW_DIR / "p3t2n_04_lods_comparison.png")
    print(f"[QA] Rendered all 4 backface-culled QA PNGs to {PREVIEW_DIR}")


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bp_data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf8"))
    items_by_id = {it["id"]: it for it in bp_data["items"]}
    for tid in TARGET_IDS:
        assert tid in items_by_id, f"Missing target ID in blueprint: {tid}"

    # 1. Reset Blender cleanly & verify 2K 5-map texture suite + pure black Emissive!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    emis_max = verify_emissive_black()
    mat = make_material(
        ASSET_NAME,
        OUT_DIR / f"{ASSET_NAME}_BaseColor.png",
        OUT_DIR / f"{ASSET_NAME}_Normal.png",
        OUT_DIR / f"{ASSET_NAME}_MaskMap.png",
    )

    # 2. Build LOD0 + _Win, LOD1, LOD2 at campus origin (0, 0, 0)
    bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
    bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
    bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")

    # LOD0 + _Win + collect exact collision envelopes
    nq_envs = build_nanqiang_cluster(bm0, uv0, bmw, uvw, items_by_id, lod=0)
    zq_envs = build_ziqin_hall(bm0, uv0, bmw, uvw, items_by_id["b-154987228"], lod=0)
    yf_envs = build_yifu_building(bm0, uv0, bmw, uvw, items_by_id["sketch-yifu"], lod=0)

    envelopes_by_bldg = {
        "b-1345636219": [nq_envs[0], nq_envs[3]],
        "b-1345636218": [nq_envs[1]],
        "b-1345636217": [nq_envs[2]],
        "b-154987228":  zq_envs,
        "sketch-yifu":  yf_envs,
    }
    collision_audit = run_collision_audit(bp_data, envelopes_by_bldg)

    # LOD1
    build_nanqiang_cluster(bm1, uv1, None, None, items_by_id, lod=1)
    build_ziqin_hall(bm1, uv1, None, None, items_by_id["b-154987228"], lod=1)
    build_yifu_building(bm1, uv1, None, None, items_by_id["sketch-yifu"], lod=1)

    # LOD2
    build_nanqiang_cluster(bm2, uv2, None, None, items_by_id, lod=2)
    build_ziqin_hall(bm2, uv2, None, None, items_by_id["b-154987228"], lod=2)
    build_yifu_building(bm2, uv2, None, None, items_by_id["sketch-yifu"], lod=2)

    # 3. Strict Mesh Integrity & Budget Audits
    b0 = audit_mesh_integrity(ASSET_NAME, bm0, is_win=False)
    bw = audit_mesh_integrity(f"{ASSET_NAME}_Win", bmw, is_win=True)
    b1 = audit_mesh_integrity(f"{ASSET_NAME}_LOD1", bm1, is_win=False)
    b2 = audit_mesh_integrity(f"{ASSET_NAME}_LOD2", bm2, is_win=False)

    lod1_pct = b1["faces"] / max(b0["faces"], 1) * 100.0
    lod2_pct = b2["faces"] / max(b0["faces"], 1) * 100.0
    print(
        f"[BUDGET] LOD0={b0['verts']}v/{b0['faces']}f | _Win={bw['verts']}v/{bw['faces']}f | "
        f"LOD1={b1['verts']}v/{b1['faces']}f ({lod1_pct:.1f}%) | "
        f"LOD2={b2['verts']}v/{b2['faces']}f ({lod2_pct:.1f}%)"
    )

    assert b0["verts"] < 45000, f"LOD0 verts={b0['verts']} exceeds 45,000 cap!"
    assert lod1_pct < 45.0, f"LOD1 ratio={lod1_pct:.1f}% exceeds 45% cap!"
    assert b2["faces"] < 1200, f"LOD2 faces={b2['faces']} exceeds 1,200 cap!"

    # 4. Create Blender Objects at strict campus origin (0, 0, 0)
    def make_obj(name: str, bm_src, material=None):
        m = bpy.data.meshes.new(name + "_Mesh")
        bm_src.to_mesh(m)
        bm_src.free()
        o = bpy.data.objects.new(name, m)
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

    # 5. Export CS2 FBXs & settings.json
    export_cs2_fbx(o0, OUT_DIR / f"{ASSET_NAME}.fbx")
    export_cs2_fbx(ow, OUT_DIR / f"{ASSET_NAME}_Win.fbx")
    export_cs2_fbx(o1, OUT_DIR / f"{ASSET_NAME}_LOD1.fbx")
    export_cs2_fbx(o2, OUT_DIR / f"{ASSET_NAME}_LOD2.fbx")
    write_settings_json()

    # 6. Save clean origin-centered Master .blend BEFORE QA overrides!
    o1.hide_viewport = True; o1.hide_render = True
    o2.hide_viewport = True; o2.hide_render = True
    blend_path = BLEND_DIR / f"{ASSET_NAME}_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[SAVED] {blend_path}")

    metrics = {
        "asset_name": ASSET_NAME,
        "buildings": 5,
        "bounds_x": [b0["x_min"], b0["x_max"]],
        "bounds_y": [b0["y_min"], b0["y_max"]],
        "bounds_z": [b0["z_min"], b0["z_max"]],
        "lod0_verts": b0["verts"],
        "lod0_faces": b0["faces"],
        "lod0_mats": len(o0.data.materials),
        "win_verts": bw["verts"],
        "win_faces": bw["faces"],
        "win_mats": len(ow.data.materials),
        "lod1_verts": b1["verts"],
        "lod1_faces": b1["faces"],
        "lod1_pct": round(lod1_pct, 1),
        "lod2_verts": b2["verts"],
        "lod2_faces": b2["faces"],
        "lod2_pct": round(lod2_pct, 1),
        "emis_max": emis_max,
        "collision_audit": collision_audit,
    }
    print("=== METRICS_JSON_BEGIN ===")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print("=== METRICS_JSON_END ===")

    # 7. Render all 4 Cycles Single-Sided Backface-Culled QA Previews!
    render_qa_previews(bp_data, o0, ow, o1, o2, mat)


if __name__ == "__main__":
    main()
