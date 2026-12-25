"""
Xiamen University Siming Campus — Phase 3 Campus Base Ground & Road Skeleton Builder
====================================================================================
Builds the official 104 x 92 CS2 cell (832.0m x 736.0m) `XMUCampusBase` foundation
ground/road/plaza/greenery/Chemical-Lake mesh asset + `XMUCampusBase_Wtr` static
water mesh + LOD1/LOD2 + `settings.json` + Cycles Single-Sided Backface-Culled QA!

Authoritative Geometry Sources:
  - 01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json (193 buildings/features + 3 gates + statue)
  - 01_Reference_Design/Campus_Master_Map/厦门大学思明校区.svg (real OSM avenues, roads, paths & Chemical Lake)

CS2 Coordinate & Pipeline Contract:
  - Blueprint (cs2_x, cs2_z) -> Blender (x = cs2_x, y = -cs2_z, z = height)
  - Exact lot bounds: X in [-416.0, +416.0] (832.0m), Y in [-368.0, +368.0] (736.0m), Z_min = 0.000m
  - South Front Road (Daxue Rd / Huandao South Rd, CS2 +Z = +368m) is Blender Y = -368.0m
  - Main LOD0 mesh: 1 material named 'XMUCampusBase', < 40,000 verts, analytical CCW normals
  - Chemical Lake water mesh: XMUCampusBase_Wtr.fbx, 0 materials, upward +Z normal at Z = 0.30m
  - Zero overlaps with ALL 193 building footprints, U3 grandstands, U1-U6 upgrade pads & statue plinth!

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p3_campus_base.py"
"""

from __future__ import annotations

import json
import math
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, geometry

ASSET_NAME = "XMUCampusBase"

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
MAP_DIR = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map"
BLUEPRINT_JSON = MAP_DIR / "CS2_Campus_Blueprint_v4.json"
SRC_SVG = MAP_DIR / "厦门大学思明校区.svg"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P3_CampusBase"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME

# Exact locked 104x92 lot constants
LOT_W = 832.0
LOT_D = 736.0
HALF_W = LOT_W * 0.5  # 416.0m
HALF_D = LOT_D * 0.5  # 368.0m

# Exact transform constants matching 06_Scripts/generate_campus_blueprint.py
ROT_DEG = 10.0
PIVOT_X, PIVOT_Y = 600.0, 1050.0
TH = math.radians(ROT_DEG)
CT, ST = math.cos(TH), math.sin(TH)
CORE_SCALE = 0.87
EAST_SPLIT_X = 180.0
EAST_SCALE = 0.51
NORTH_SPLIT_Z = -225.0
NORTH_SCALE = 0.50
SHIFT_X = 7.178112
SHIFT_Z = -9.279473


def uv_pad(u0: float, v0: float, u1: float, v1: float, pad: float = 0.0025):
    return (u0 + pad, v0 + pad, u1 - pad, v1 - pad)


UV = {
    "CAMPUS_TURF_GRASS":        uv_pad(0.00, 0.50, 0.50, 1.00, 0.003),
    "ASPHALT_MAIN":             uv_pad(0.50, 0.50, 0.75, 1.00, 0.002),
    "ASPHALT_COLLECTOR":        uv_pad(0.75, 0.50, 1.00, 1.00, 0.002),
    "GRANITE_PLAZA_GRID":       uv_pad(0.00, 0.25, 0.25, 0.50, 0.003),
    "GRANITE_PLAZA_CEREMONIAL": uv_pad(0.25, 0.25, 0.50, 0.50, 0.003),
    "BRICK_WALKWAY":            uv_pad(0.50, 0.25, 0.75, 0.50, 0.002),
    "PARK_GRAVEL_PATH":         uv_pad(0.75, 0.25, 1.00, 0.50, 0.003),
    "GRANITE_CURB_WALL":        uv_pad(0.00, 0.00, 0.25, 0.25, 0.003),
    "WALL_BRICK_PANEL":         uv_pad(0.25, 0.00, 0.50, 0.25, 0.003),
    "POND_SLATE_LINER":         uv_pad(0.50, 0.00, 0.75, 0.25, 0.003),
    "SHRUB_GROUNDCOVER":        uv_pad(0.75, 0.00, 1.00, 0.25, 0.003),
}

# Strict non-coplanar elevation hierarchy (ZERO Z-fighting vs CS2 terrain AND ZERO road-on-road flicker!)
# NO flat grass mesh at Z = 0.000m: CS2 native terrain provides seamless biome/seasonal lawns with 0 Z-fighting.
# Every upward-facing horizontal surface sits >= 0.120m above terrain (Y=0) with >= 2.5cm tier spacing
# and grounded vertical curb/edge skirts dropping cleanly down to Z_BASE = 0.000m!
Z_BASE        = 0.000   # Skirt / curb / wall / pier base seated flush on CS2 terrain (0 horizontal faces here!)
Z_GRAVEL      = 0.120   # Warm buff park gravel trails (12.0 cm above CS2 terrain)
Z_COLLECTOR   = 0.145   # Secondary collector asphalt roads (14.5 cm; +2.5 cm step)
Z_MAIN_NS     = 0.170   # North-South crossing avenues & gate entries (17.0 cm; slides 2.5 cm cleanly under E-W spines!)
Z_MAIN_EW     = 0.195   # East-West primary spines (Qunxian, Furong, Danan, Siming South, Lu Xun Ring)
Z_WALKWAY     = 0.220   # Red-ochre brick walkways (22.0 cm; trimmed outside asphalt roads)
Z_PLAZA       = 0.245   # Ceremonial pale Fujian granite plazas & South Coastal Promenade (24.5 cm)
Z_POND_FLOOR  = 0.120   # Chemical Lake slate basin floor (12.0 cm above terrain)
Z_POND_WATER  = 0.300   # Chemical Lake _Wtr static water mesh (18.0 cm optical depth above basin floor)
Z_POND_COPE   = 0.460   # Chemical Lake granite coping rim (16.0 cm above water, 21.5 cm above lakeside walk)


# =============================================================================
# 2D Computational Geometry Helpers (Pure Python, Exact & Concave-Safe)
# =============================================================================

def parse_svg_pts(d: str) -> list[tuple[float, float]]:
    pts = [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", d or "")]
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-4:
        pts = pts[:-1]
    return pts


def map_svg_to_blender(x: float, y: float) -> tuple[float, float]:
    """Exact projection from 厦门大学思明校区.svg -> Blender XY (x = cs2_x, y = -cs2_z)."""
    dx, dy = x - PIVOT_X, y - PIVOT_Y
    rx = dx * CT + dy * ST
    rz = -dx * ST + dy * CT
    wx = rx * CORE_SCALE if rx <= EAST_SPLIT_X else EAST_SPLIT_X * CORE_SCALE + (rx - EAST_SPLIT_X) * EAST_SCALE
    wz = rz * CORE_SCALE if rz >= NORTH_SPLIT_Z else NORTH_SPLIT_Z * CORE_SCALE + (rz - NORTH_SPLIT_Z) * NORTH_SCALE
    return (wx + SHIFT_X, -(wz + SHIFT_Z))


def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def ensure_ccw(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    out = list(pts)
    if signed_area_2d(out) < 0.0:
        out.reverse()
    return out


def convex_hull_2d(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Andrew's monotone chain 2D CCW convex hull."""
    sp = sorted(set(pts))
    if len(sp) <= 3:
        return ensure_ccw(sp)
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in sp:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(sp):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def poly_bbox(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def poly_centroid(pts: list[tuple[float, float]]) -> tuple[float, float]:
    a = cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    if abs(a) < 1e-6:
        return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)
    return (cx / (3.0 * a), cy / (3.0 * a))


def pt_in_poly(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def dist_pt_seg_vec(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float]:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return (math.hypot(px - x1, py - y1), x1, y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    cx, cy = x1 + t * dx, y1 + t * dy
    return (math.hypot(px - cx, py - cy), cx, cy)


def poly_signed_dist_and_grad(px: float, py: float, poly: list[tuple[float, float]]) -> tuple[float, float, float]:
    best_d = 1e9
    best_cx, best_cy = px, py
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        d, cx, cy = dist_pt_seg_vec(px, py, x1, y1, x2, y2)
        if d < best_d:
            best_d, best_cx, best_cy = d, cx, cy
    inside = pt_in_poly(px, py, poly)
    vx, vy = px - best_cx, py - best_cy
    vl = math.hypot(vx, vy)
    if vl < 1e-8:
        pcx, pcy = poly_centroid(poly)
        vx, vy = px - pcx, py - pcy
        vl = max(math.hypot(vx, vy), 1e-6)
    gx, gy = vx / vl, vy / vl
    if inside:
        return (-best_d, -gx, -gy)
    return (best_d, gx, gy)


def segs_intersect(a1, a2, b1, b2) -> bool:
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    if (max(a1[0], a2[0]) < min(b1[0], b2[0]) or max(b1[0], b2[0]) < min(a1[0], a2[0]) or
        max(a1[1], a2[1]) < min(b1[1], b2[1]) or max(b1[1], b2[1]) < min(a1[1], a2[1])):
        return False
    return (ccw(a1, b1, b2) != ccw(a2, b1, b2)) and (ccw(a1, a2, b1) != ccw(a1, a2, b2))


def poly_overlaps_poly(p1: list[tuple[float, float]], bb1, p2: list[tuple[float, float]], bb2) -> bool:
    if bb1[2] < bb2[0] or bb2[2] < bb1[0] or bb1[3] < bb2[1] or bb2[3] < bb1[1]:
        return False
    for x, y in p1:
        if pt_in_poly(x, y, p2):
            return True
    for x, y in p2:
        if pt_in_poly(x, y, p1):
            return True
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        a1, a2 = p1[i], p1[(i + 1) % n1]
        for j in range(n2):
            if segs_intersect(a1, a2, p2[j], p2[(j + 1) % n2]):
                return True
    return False


def make_oriented_rect(cx: float, cy: float, sx: float, sy: float, deg: float) -> list[tuple[float, float]]:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    hx, hy = sx * 0.5, sy * 0.5
    return [(cx + lx * c - ly * s, cy + lx * s + ly * c)
            for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


def make_circle_poly(cx: float, cy: float, r: float, segs: int = 24) -> list[tuple[float, float]]:
    return [(cx + r * math.cos(2.0 * math.pi * i / segs),
             cy + r * math.sin(2.0 * math.pi * i / segs)) for i in range(segs)]


def resample_polyline(pts: list[tuple[float, float]], step: float = 5.0) -> list[tuple[float, float]]:
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1e-4:
            continue
        n = max(1, int(round(L / step)))
        for k in range(1, n + 1):
            t = k / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def resample_closed_poly(pts: list[tuple[float, float]], count: int = 28) -> list[tuple[float, float]]:
    pts = ensure_ccw(pts)
    n = len(pts)
    seg_lens = [math.hypot(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
    perim = sum(seg_lens)
    if perim < 1e-4:
        return pts
    out = []
    step = perim / count
    cum = 0.0
    idx = 0
    for k in range(count):
        target = k * step
        while idx < n - 1 and cum + seg_lens[idx] < target:
            cum += seg_lens[idx]
            idx += 1
        t = (target - cum) / max(seg_lens[idx], 1e-6)
        t = max(0.0, min(1.0, t))
        p0, p1 = pts[idx], pts[(idx + 1) % n]
        out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def offset_closed_poly(pts: list[tuple[float, float]], offset: float) -> list[tuple[float, float]]:
    pts = ensure_ccw(pts)
    n = len(pts)
    out = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_cur = pts[i]
        p_next = pts[(i + 1) % n]
        e1x, e1y = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        e2x, e2y = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l1 = max(math.hypot(e1x, e1y), 1e-6)
        l2 = max(math.hypot(e2x, e2y), 1e-6)
        n1x, n1y = e1y / l1, -e1x / l1
        n2x, n2y = e2y / l2, -e2x / l2
        mx, my = n1x + n2x, n1y + n2y
        ml = math.hypot(mx, my)
        if ml < 1e-5:
            nx, ny = n1x, n1y
            scale = offset
        else:
            nx, ny = mx / ml, my / ml
            cos_half = max(0.55, nx * n1x + ny * n1y)
            scale = offset / cos_half
        out.append((p_cur[0] + nx * scale, p_cur[1] + ny * scale))
    return out


# =============================================================================
# Obstacle Registry (ALL 193 Buildings + U3 Grandstands + Furong Hull + Statue)
# =============================================================================

class ObstacleWorld:
    def __init__(self, bp: dict):
        self.buildings: list[dict] = []       # All 193 items + U3 grandstands (strict no-overlap!)
        self.gate_zones: list[dict] = []      # U1 3 gate footprints (road passes through, no curbs/walls!)
        self.statue_center: tuple[float, float] = (bp["statue_prop"]["cs2_x"], -bp["statue_prop"]["cs2_z"])
        self.statue_poly = make_circle_poly(self.statue_center[0], self.statue_center[1], 5.65, 20)
        self.statue_bb = poly_bbox(self.statue_poly)
        self.furong_hull_poly: list[tuple[float, float]] = []
        self.furong_hull_bb = None

        for it in bp["items"]:
            poly = ensure_ccw([(p[0], -p[1]) for p in it["poly_cs2"]])
            bb = poly_bbox(poly)
            rec = {
                "id": it["id"], "name": it["name"], "pack": it["pack"],
                "tier": it["tier"], "kind": it["kind"], "poly": poly, "bb": bb,
            }
            self.buildings.append(rec)
            if it["id"] == "w177695044":
                # Enclose Furong Lake's northern peninsula/island inside convex hull so ZERO paths enter U2 lake!
                self.furong_hull_poly = convex_hull_2d(poly)
                self.furong_hull_bb = poly_bbox(self.furong_hull_poly)

        # U3 Stadium Grandstands (exact coords matching build_p0_campus_massing.py)
        for gid, rect in [
            ("u3_yanwu_stand", make_oriented_rect(-183.4 + 51.0, -190.7 - 14.0, 16.0, 96.0, -15.6)),
            ("u3_shangxian_stand", make_oriented_rect(50.3, -314.2 + 44.0, 114.0, 14.0, -1.0)),
        ]:
            poly = ensure_ccw(rect)
            self.buildings.append({
                "id": gid, "name": gid, "pack": "U3_Sports", "tier": 1,
                "kind": "stadium", "poly": poly, "bb": poly_bbox(poly),
            })

        # U6 Nanputuo Temple Courtyard Reservation (diagonal south boundary strictly north of Siming South Rd!)
        # Fangsheng Pond south edge is Y=+225.8 at X=-227; Siming South Rd runs (-324,+247) -> (-43,+201).
        # Keeping Nanputuo zone cleanly north of Siming South Rd keeps Siming South Rd 100% unbroken!
        npt_poly = ensure_ccw([(-314.0, 254.0), (-132.0, 224.0), (-132.0, 368.0), (-314.0, 368.0)])
        self.npt_pad = {"poly": npt_poly, "bb": poly_bbox(npt_poly)}

        # U1 3 Gatehouse Zones
        for g in bp["upgrade_1_gates"]:
            gx, gy = g["cs2_x"], -g["cs2_z"]
            rect = ensure_ccw(make_oriented_rect(gx, gy, 24.0, 11.0, -g["rot_y_deg"]))
            self.gate_zones.append({
                "id": g["id"], "cx": gx, "cy": gy, "rot": -g["rot_y_deg"],
                "poly": rect, "bb": poly_bbox(rect),
            })

        self.chem_lake_poly: list[tuple[float, float]] | None = None
        self.chem_lake_bb = None

    def min_clearance(self, px: float, py: float, include_statue: bool = True,
                      statue_radius: float = 5.65, include_npt_zone: bool = True,
                      include_lake: bool = False, include_furong_hull: bool = True) -> tuple[float, float, float]:
        best_d = 1e9
        best_gx, best_gy = 0.0, 0.0
        search_r = 25.0

        for b in self.buildings:
            bb = b["bb"]
            if px + search_r < bb[0] or px - search_r > bb[2] or py + search_r < bb[1] or py - search_r > bb[3]:
                continue
            d, gx, gy = poly_signed_dist_and_grad(px, py, b["poly"])
            if d < best_d:
                best_d, best_gx, best_gy = d, gx, gy

        if include_furong_hull and self.furong_hull_bb is not None:
            bb = self.furong_hull_bb
            if not (px + search_r < bb[0] or px - search_r > bb[2] or py + search_r < bb[1] or py - search_r > bb[3]):
                d, gx, gy = poly_signed_dist_and_grad(px, py, self.furong_hull_poly)
                if d < best_d:
                    best_d, best_gx, best_gy = d, gx, gy

        if include_npt_zone:
            bb = self.npt_pad["bb"]
            if not (px + search_r < bb[0] or px - search_r > bb[2] or py + search_r < bb[1] or py - search_r > bb[3]):
                d, gx, gy = poly_signed_dist_and_grad(px, py, self.npt_pad["poly"])
                if d < best_d:
                    best_d, best_gx, best_gy = d, gx, gy

        if include_statue:
            sd = math.hypot(px - self.statue_center[0], py - self.statue_center[1]) - statue_radius
            if sd < best_d:
                vx, vy = px - self.statue_center[0], py - self.statue_center[1]
                vl = max(math.hypot(vx, vy), 1e-6)
                best_d, best_gx, best_gy = sd, vx / vl, vy / vl

        if include_lake and self.chem_lake_poly is not None:
            bb = self.chem_lake_bb
            if not (px + search_r < bb[0] or px - search_r > bb[2] or py + search_r < bb[1] or py - search_r > bb[3]):
                d, gx, gy = poly_signed_dist_and_grad(px, py, self.chem_lake_poly)
                if d < best_d:
                    best_d, best_gx, best_gy = d, gx, gy

        return (best_d, best_gx, best_gy)

    def poly_is_clear(self, poly: list[tuple[float, float]], margin: float = 0.65,
                      include_statue: bool = True, statue_radius: float = 5.65,
                      include_npt_zone: bool = True, include_lake: bool = False,
                      include_gates: bool = False, include_furong_hull: bool = True) -> bool:
        bb = poly_bbox(poly)
        if bb[0] < -HALF_W - 1e-4 or bb[2] > HALF_W + 1e-4 or bb[1] < -HALF_D - 1e-4 or bb[3] > HALF_D + 1e-4:
            return False

        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        samples = list(poly) + [(cx, cy)]
        for i in range(len(poly)):
            p0, p1 = poly[i], poly[(i + 1) % len(poly)]
            samples.append(((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5))

        for sx, sy in samples:
            d, _, _ = self.min_clearance(
                sx, sy, include_statue=include_statue, statue_radius=statue_radius,
                include_npt_zone=include_npt_zone, include_lake=include_lake,
                include_furong_hull=include_furong_hull,
            )
            if d < margin:
                return False

        for b in self.buildings:
            bbb = b["bb"]
            if bb[2] + margin < bbb[0] or bbb[2] + margin < bb[0] or bb[3] + margin < bbb[1] or bbb[3] + margin < bb[1]:
                continue
            if poly_overlaps_poly(poly, bb, b["poly"], bbb):
                return False

        if include_furong_hull and self.furong_hull_bb is not None:
            if poly_overlaps_poly(poly, bb, self.furong_hull_poly, self.furong_hull_bb):
                return False

        if include_npt_zone:
            if poly_overlaps_poly(poly, bb, self.npt_pad["poly"], self.npt_pad["bb"]):
                return False

        if include_lake and self.chem_lake_poly is not None:
            if poly_overlaps_poly(poly, bb, self.chem_lake_poly, self.chem_lake_bb):
                return False

        if include_gates:
            for g in self.gate_zones:
                if poly_overlaps_poly(poly, bb, g["poly"], g["bb"]):
                    return False

        return True


# =============================================================================
# BMesh Analytical Builders (100% Outward/Upward CCW Normals, Zero N-gons!)
# =============================================================================

def set_quad_uv(face, uv_layer, region_key: str, u_flip: bool = False, v_flip: bool = False,
                v_frac: tuple[float, float] = (0.0, 1.0), u_frac: tuple[float, float] = (0.0, 1.0)):
    u0, v0, u1, v1 = UV[region_key]
    du, dv = u1 - u0, v1 - v0
    ua = u0 + u_frac[0] * du
    ub = u0 + u_frac[1] * du
    va = v0 + v_frac[0] * dv
    vb = v0 + v_frac[1] * dv
    if u_flip:
        ua, ub = ub, ua
    if v_flip:
        va, vb = vb, va
    for loop, uv in zip(face.loops, ((ua, va), (ub, va), (ub, vb), (ua, vb))):
        loop[uv_layer].uv = uv


def add_vertical_edge_skirt(bm, uv_layer, p_a, p_b, z_top: float, z_bot: float = Z_BASE,
                            region_key: str = "GRANITE_CURB_WALL"):
    """Emit outward-facing vertical skirt along CCW boundary edge p_a -> p_b (exterior on right)."""
    if z_top - z_bot <= 0.005:
        return None
    el = math.hypot(p_b[0] - p_a[0], p_b[1] - p_a[1])
    if el < 1e-4:
        return None
    va_b = bm.verts.new((p_a[0], p_a[1], z_bot))
    vb_b = bm.verts.new((p_b[0], p_b[1], z_bot))
    vb_t = bm.verts.new((p_b[0], p_b[1], z_top))
    va_t = bm.verts.new((p_a[0], p_a[1], z_top))
    try:
        f = bm.faces.new((va_b, vb_b, vb_t, va_t))
        f.normal_update()
        set_quad_uv(f, uv_layer, region_key,
                    u_frac=(0.0, min(1.0, max(0.15, el / 8.0))),
                    v_frac=(0.0, min(1.0, max(0.15, (z_top - z_bot) / 1.2))))
        return f
    except ValueError:
        return None


def add_quad_up(bm, uv_layer, p0, p1, p2, p3, z: float, region_key: str,
                v_frac=(0.0, 1.0), u_frac=(0.0, 1.0), u_flip=False, v_flip=False):
    pts = [p0, p1, p2, p3]
    if signed_area_2d(pts) < 0.0:
        pts = [p0, p3, p2, p1]
    verts = [bm.verts.new((x, y, z)) for x, y in pts]
    try:
        f = bm.faces.new(verts)
        f.normal_update()
        if f.normal.z < 0.0:
            f.normal_flip()
            f.normal_update()
        set_quad_uv(f, uv_layer, region_key, u_flip=u_flip, v_flip=v_flip, v_frac=v_frac, u_frac=u_frac)
        return f
    except ValueError:
        return None


def add_ribbon_quad_with_skirts(bm, uv_layer, l0, r0, r1, l1, z_top: float, z_bot: float,
                                region_key: str, skirt_key: str | None = None,
                                v0_f: float = 0.0, v1_f: float = 1.0, add_skirts: bool = True):
    area = signed_area_2d([l0, r0, r1, l1])
    if abs(area) < 1e-4:
        return None
    if area < 0.0:
        l0, r0 = r0, l0
        l1, r1 = r1, l1

    vl0 = bm.verts.new((l0[0], l0[1], z_top))
    vr0 = bm.verts.new((r0[0], r0[1], z_top))
    vr1 = bm.verts.new((r1[0], r1[1], z_top))
    vl1 = bm.verts.new((l1[0], l1[1], z_top))
    try:
        ft = bm.faces.new((vl0, vr0, vr1, vl1))
        ft.normal_update()
        if ft.normal.z < 0.0:
            ft.normal_flip()
            ft.normal_update()
        set_quad_uv(ft, uv_layer, region_key, v_frac=(v0_f, v1_f))
    except ValueError:
        return None

    if add_skirts and z_top - z_bot > 0.005:
        sk = skirt_key or "GRANITE_CURB_WALL"
        dx, dy = r0[0] - l0[0], r0[1] - l0[1]
        wl = max(math.hypot(dx, dy), 1e-5)
        ux, uy = dx / wl * 0.06, dy / wl * 0.06
        dx1, dy1 = r1[0] - l1[0], r1[1] - l1[1]
        wl1 = max(math.hypot(dx1, dy1), 1e-5)
        ux1, uy1 = dx1 / wl1 * 0.06, dy1 / wl1 * 0.06

        rx0 = max(-HALF_W, min(HALF_W, r0[0] + ux))
        ry0 = max(-HALF_D, min(HALF_D, r0[1] + uy))
        rx1 = max(-HALF_W, min(HALF_W, r1[0] + ux1))
        ry1 = max(-HALF_D, min(HALF_D, r1[1] + uy1))
        vr0_b = bm.verts.new((rx0, ry0, z_bot))
        vr1_b = bm.verts.new((rx1, ry1, z_bot))
        try:
            fr = bm.faces.new((vr0, vr0_b, vr1_b, vr1))
            fr.normal_update()
            if fr.normal.z < 0.0:
                fr.normal_flip()
                fr.normal_update()
            set_quad_uv(fr, uv_layer, sk, v_frac=(0.0, 0.2))
        except ValueError:
            pass

        lx0 = max(-HALF_W, min(HALF_W, l0[0] - ux))
        ly0 = max(-HALF_D, min(HALF_D, l0[1] - uy))
        lx1 = max(-HALF_W, min(HALF_W, l1[0] - ux1))
        ly1 = max(-HALF_D, min(HALF_D, l1[1] - uy1))
        vl0_b = bm.verts.new((lx0, ly0, z_bot))
        vl1_b = bm.verts.new((lx1, ly1, z_bot))
        try:
            fl = bm.faces.new((vl1, vl1_b, vl0_b, vl0))
            fl.normal_update()
            if fl.normal.z < 0.0:
                fl.normal_flip()
                fl.normal_update()
            set_quad_uv(fl, uv_layer, sk, v_frac=(0.0, 0.2))
        except ValueError:
            pass
    return ft


def add_tessellated_slab(bm, uv_layer, poly_xy: list[tuple[float, float]], z_bot: float, z_top: float,
                         top_uv: str, side_uv: str = "GRANITE_CURB_WALL", add_sides: bool = True):
    pts = ensure_ccw(poly_xy)
    n = len(pts)
    if n < 3:
        return
    top_v = [bm.verts.new((x, y, z_top)) for x, y in pts]
    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
    u0, v0, u1, v1 = UV[top_uv]
    du, dv = u1 - u0, v1 - v0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mnx, mxx = min(xs), max(xs)
    mny, mxy = min(ys), max(ys)
    rx = max(mxx - mnx, 1.0)
    ry = max(mxy - mny, 1.0)

    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        cross_z = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
        if abs(cross_z) < 1e-6:
            continue
        if cross_z < 0.0:
            i1, i2 = i2, i1
        try:
            f = bm.faces.new((top_v[i0], top_v[i1], top_v[i2]))
            f.normal_update()
            for l in f.loops:
                fu = (l.vert.co.x - mnx) / rx
                fv = (l.vert.co.y - mny) / ry
                l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
        except ValueError:
            pass

    if add_sides and z_top - z_bot > 0.005:
        bot_v = [bm.verts.new((x, y, z_bot)) for x, y in pts]
        for i in range(n):
            j = (i + 1) % n
            try:
                f = bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
                f.normal_update()
                el = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
                set_quad_uv(f, uv_layer, side_uv, u_frac=(0.0, min(1.0, max(0.15, el / 8.0))),
                            v_frac=(0.0, min(1.0, max(0.15, (z_top - z_bot) / 1.2))))
            except ValueError:
                pass


def add_box_prism(bm, uv_layer, cx: float, cy: float, z0: float, z1: float, sx: float, sy: float,
                  rot_deg: float, side_uv: str, top_uv: str):
    pts = make_oriented_rect(cx, cy, sx, sy, rot_deg)
    add_tessellated_slab(bm, uv_layer, pts, z0, z1, top_uv=top_uv, side_uv=side_uv, add_sides=True)


def add_ring_strip(bm, uv_layer, inner_pts: list[tuple[float, float]], outer_pts: list[tuple[float, float]],
                   z_in: float, z_out: float, region_key: str, u_rep: float = 1.0):
    n = len(inner_pts)
    assert len(outer_pts) == n
    iv = [bm.verts.new((x, y, z_in)) for x, y in inner_pts]
    ov = [bm.verts.new((x, y, z_out)) for x, y in outer_pts]
    for i in range(n):
        j = (i + 1) % n
        area = signed_area_2d([inner_pts[i], outer_pts[i], outer_pts[j], inner_pts[j]])
        verts = (iv[i], ov[i], ov[j], iv[j]) if area >= 0 else (iv[i], iv[j], ov[j], ov[i])
        try:
            f = bm.faces.new(verts)
            f.normal_update()
            if f.normal.z < 0.0:
                f.normal_flip()
                f.normal_update()
            set_quad_uv(f, uv_layer, region_key, v_frac=(0.0, u_rep))
        except ValueError:
            pass


# =============================================================================
# Road Network Extraction, Obstacle-Aware Relaxation & Seamless Multi-Tier Ribbon Builder
# =============================================================================

def relax_polyline(pts: list[tuple[float, float]], world: ObstacleWorld,
                   target_clear: float, max_drift: float = 8.5,
                   pin_ends: bool = True, statue_radius: float = 5.65,
                   iters: int = 26) -> list[tuple[float, float]]:
    orig = list(pts)
    cur = list(pts)
    n = len(cur)
    if n < 2:
        return cur
    for _ in range(iters):
        nxt = list(cur)
        for i in range(n):
            if pin_ends and (i == 0 or i == n - 1):
                continue
            px, py = cur[i]
            d, gx, gy = world.min_clearance(
                px, py, include_statue=True, statue_radius=statue_radius,
                include_npt_zone=True, include_lake=True, include_furong_hull=True,
            )
            if d < target_clear:
                push = min(2.2, (target_clear - d) * 0.58)
                px += gx * push
                py += gy * push
            if 0 < i < n - 1:
                mx = 0.5 * (cur[i - 1][0] + cur[i + 1][0])
                my = 0.5 * (cur[i - 1][1] + cur[i + 1][1])
                px += (mx - px) * 0.25
                py += (my - py) * 0.25
            dx = px - orig[i][0]
            dy = py - orig[i][1]
            dr = math.hypot(dx, dy)
            if dr > max_drift:
                px = orig[i][0] + dx * (max_drift / dr)
                py = orig[i][1] + dy * (max_drift / dr)
            px = max(-HALF_W + 0.05, min(HALF_W - 0.05, px))
            py = max(-HALF_D + 0.05, min(HALF_D - 0.05, py))
            nxt[i] = (px, py)
        cur = nxt
    return cur


def extract_campus_routes(doc: ET.Element, world: ObstacleWorld, bp: dict):
    """Extract & classify all real XMU campus avenues into seamless non-coplanar tiers."""
    rg = doc.find('.//*[@id="routes"]')
    by_id = {sub.get("id"): list(sub)[0] for sub in rg}

    lx_cx, lx_cy = -45.7, -152.9
    lx_outer_r = 16.0

    # Tier 1A (Z=0.042m): Primary East-West Spines (Qunxian Rd, Furong Rd, Danan Rd, Siming South Rd)
    # Tier 1B (Z=0.034m): North-South Crossing Avenues & Formal Gate Boulevards (slides 8mm under 1A -> 0 gaps!)
    ew_ids = {"edge-151338223", "edge-151338226", "edge-152570675", "edge-151338238"}
    ns_ids = {"edge-151338239", "edge-152570695", "edge-152570698", "edge-152570699", "edge-155906971", "edge-167145465"}
    # Drop messy 24m forked Baicheng stubs edge-151338211 & edge-151338214 -> replaced by clean Baicheng Boulevard!

    main_ew: list[tuple[str, list[tuple[float, float]]]] = []
    main_ns: list[tuple[str, list[tuple[float, float]]]] = []

    raw_main = {p.get("id", ""): [map_svg_to_blender(x, y) for x, y in parse_svg_pts(p.attrib.get("d", ""))]
                for p in by_id["main"]}

    # Stitch Qunxian Rd upper branch (edge-151338223) + main Qunxian Rd (edge-151338226) into ONE unbroken spine!
    if "edge-151338223" in raw_main and "edge-151338226" in raw_main:
        q_full = [(-416.0, -28.4)] + raw_main["edge-151338223"] + raw_main["edge-151338226"][1:]
        main_ew.append(("qunxian_spine", q_full))

    for pid in ("edge-152570675", "edge-151338238"):
        if pid in raw_main:
            main_ew.append((pid, raw_main[pid]))

    # Stitch Siming South Rd (NW West Gate -> Economics/Library -> Danan Gate -> smoothly into Danan Rd!)
    outer_raw = {p.get("id", ""): [map_svg_to_blender(x, y) for x, y in parse_svg_pts(p.attrib.get("d", ""))]
                 for p in by_id["outer"]}
    if "edge-551716659" in outer_raw and "edge-167145464" in outer_raw:
        # edge-551716659 goes (-324, 247) -> (-407, 237); edge-167145464 goes (-324, 247) -> (-43, 201)
        siming_pts = [(-416.0, 236.0)] + list(reversed(outer_raw["edge-551716659"])) + outer_raw["edge-167145464"][1:]
        main_ew.append(("siming_south_spine", siming_pts))

    # Split edge-167145465 (Danan Rd E-W top half + East Furong Ave N-S down to Baicheng Gate)
    if "edge-167145465" in raw_main:
        p167 = raw_main["edge-167145465"]
        # Extend smoothly through Baicheng Gate to South Front Road (Y=-368)!
        p167_full = p167 + [(328.9, -340.0), (328.9, -368.0)]
        main_ns.append(("danan_east_baicheng_spine", p167_full))

    # Stitch Jiageng East Ave (edge-152570698 + edge-152570699) into ONE continuous N-S avenue!
    if "edge-152570698" in raw_main and "edge-152570699" in raw_main:
        jg_e = list(reversed(raw_main["edge-152570698"])) + raw_main["edge-152570699"][1:]
        main_ns.append(("jiageng_east_spine", jg_e))

    # Stitch Yanwu SE Ave + South-Central Entry into ONE unbroken avenue from South Front Road to Lu Xun Plaza!
    if "edge-152570695" in raw_main:
        yw_full = [(-204.0, -368.0), (-197.0, -345.0)] + raw_main["edge-152570695"]
        main_ns.append(("yanwu_south_spine", yw_full))

    # Remaining N-S & Xicun lower branch
    for pid in ("edge-155906971", "edge-151338239"):
        if pid in raw_main:
            pts = raw_main[pid]
            if pid == "edge-151338239":
                pts = [(-416.0, -36.5)] + pts
            main_ns.append((pid, pts))

    # Collector roads ('road')
    collector_lines: list[tuple[str, list[tuple[float, float]]]] = []
    for p in by_id["road"]:
        pid = p.get("id", "")
        pts = [map_svg_to_blender(x, y) for x, y in parse_svg_pts(p.attrib.get("d", ""))]
        if any(-HALF_W <= x <= HALF_W and -HALF_D <= y <= HALF_D for x, y in pts) and len(pts) >= 2:
            collector_lines.append((pid, pts))

    # Pedestrian walkways ('path') — split into central brick walkways vs peripheral hillside gravel paths!
    brick_lines: list[tuple[str, list[tuple[float, float]]]] = []
    gravel_lines: list[tuple[str, list[tuple[float, float]]]] = []
    for p in by_id["path"]:
        pid = p.get("id", "")
        pts = [map_svg_to_blender(x, y) for x, y in parse_svg_pts(p.attrib.get("d", ""))]
        in_pts = [(x, y) for x, y in pts if -HALF_W <= x <= HALF_W and -HALF_D <= y <= HALF_D]
        if len(in_pts) < 2:
            continue
        avg_x = sum(a for a, _ in in_pts) / len(in_pts)
        avg_y = sum(b for _, b in in_pts) / len(in_pts)
        if avg_x > 290.0 and avg_y > 80.0:
            gravel_lines.append((pid, pts))
        else:
            brick_lines.append((pid, pts))

    # Curated quiet garden gravel framing trail strictly outside Nanputuo East/South-West park margin
    gravel_lines.append(("npt_east_garden_path", [(-124.0, 224.0), (-124.0, 290.0), (-124.0, 355.0)]))

    return main_ew, main_ns, collector_lines, brick_lines, gravel_lines, (lx_cx, lx_cy, lx_outer_r)


def emit_road_network(
    bm, uv_layer,
    lines: list[tuple[str, list[tuple[float, float]]]],
    world: ObstacleWorld,
    base_width: float,
    min_width: float,
    z_top: float,
    region_key: str,
    step_m: float,
    max_drift: float,
    same_tier_avoid: list[tuple[list[tuple[float, float]], tuple[float, float, float, float]]],
    hard_avoid: list[tuple[list[tuple[float, float]], tuple[float, float, float, float]]] | None = None,
    exclude_circle: tuple[float, float, float] | None = None,
    min_run_length: float = 12.0,
    statue_relax_radius: float = 5.65,
    add_curbs: bool = False,
    curb_avoid_roads: list | None = None,
    add_skirts: bool = True,
    keep_in_list: list | None = None,
    allow_near_gates: bool = True,
    audit_quads: list | None = None,
):
    """Relax polylines, filter tiny orphan stubs, emit seamless continuous road ribbons."""
    hw_default = base_width * 0.5
    curb_w = 0.36
    curb_h = z_top + 0.13
    h_avoid = hard_avoid or []

    for pid, raw_pts in lines:
        pts = resample_polyline(raw_pts, step=step_m)
        if len(pts) < 2:
            continue
        p0_clear = world.min_clearance(pts[0][0], pts[0][1], statue_radius=statue_relax_radius, include_lake=True)[0] > hw_default + 0.8
        p1_clear = world.min_clearance(pts[-1][0], pts[-1][1], statue_radius=statue_relax_radius, include_lake=True)[0] > hw_default + 0.8
        pts = relax_polyline(
            pts, world, target_clear=hw_default + 1.4, max_drift=max_drift,
            pin_ends=(p0_clear and p1_clear), statue_radius=statue_relax_radius, iters=26,
        )

        n = len(pts)
        normals = []
        hws = []
        for i in range(n):
            if i == 0:
                tx, ty = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
            elif i == n - 1:
                tx, ty = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
            else:
                tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
            tl = max(math.hypot(tx, ty), 1e-6)
            normals.append((-ty / tl, tx / tl))
            d, _, _ = world.min_clearance(pts[i][0], pts[i][1], statue_radius=5.65, include_lake=True)
            hws.append(min(hw_default, max(0.0, d - 0.82)))

        if n >= 3:
            sm = list(hws)
            for i in range(1, n - 1):
                sm[i] = 0.25 * hws[i - 1] + 0.5 * hws[i] + 0.25 * hws[i + 1]
            hws = sm

        # Collect valid segments into contiguous runs so we drop tiny floating confetti fragments!
        runs: list[list[dict]] = []
        cur_run: list[dict] = []

        for i in range(n - 1):
            p0, p1 = pts[i], pts[i + 1]
            seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            valid = True
            if seg_len < 0.4:
                valid = False
            hw0 = min(hws[i], hws[i + 1])
            if hw0 < min_width * 0.5:
                valid = False

            if valid and exclude_circle is not None:
                cx, cy, er = exclude_circle
                mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                if math.hypot(mx - cx, my - cy) < er:
                    valid = False

            if valid:
                n0x, n0y = normals[i]
                n1x, n1y = normals[i + 1]
                l0 = (max(-HALF_W, min(HALF_W, p0[0] + n0x * hw0)), max(-HALF_D, min(HALF_D, p0[1] + n0y * hw0)))
                r0 = (max(-HALF_W, min(HALF_W, p0[0] - n0x * hw0)), max(-HALF_D, min(HALF_D, p0[1] - n0y * hw0)))
                r1 = (max(-HALF_W, min(HALF_W, p1[0] - n1x * hw0)), max(-HALF_D, min(HALF_D, p1[1] - n1y * hw0)))
                l1 = (max(-HALF_W, min(HALF_W, p1[0] + n1x * hw0)), max(-HALF_D, min(HALF_D, p1[1] + n1y * hw0)))
                quad = [l0, r0, r1, l1]
                if signed_area_2d(quad) <= 0.05:
                    valid = False
                elif not world.poly_is_clear(
                    quad, margin=0.65, include_statue=True, statue_radius=5.65,
                    include_npt_zone=True, include_lake=True,
                    include_gates=(not allow_near_gates), include_furong_hull=True,
                ):
                    valid = False
                else:
                    qbb = poly_bbox(quad)
                    # Check same-tier coplanar overlap & hard-avoid (e.g. walkways outside asphalt)
                    for apoly, abb in same_tier_avoid + h_avoid:
                        if qbb[2] < abb[0] or abb[2] < qbb[0] or qbb[3] < abb[1] or abb[3] < qbb[1]:
                            continue
                        if poly_overlaps_poly(quad, qbb, apoly, abb):
                            valid = False
                            break

            if valid:
                cur_run.append({
                    "l0": l0, "r0": r0, "r1": r1, "l1": l1,
                    "n0": normals[i], "n1": normals[i + 1],
                    "quad": ensure_ccw(quad), "qbb": qbb, "seg_len": seg_len,
                })
            else:
                if cur_run:
                    runs.append(cur_run)
                    cur_run = []
        if cur_run:
            runs.append(cur_run)

        placed_this_line = []
        for run in runs:
            run_len = sum(s["seg_len"] for s in run)
            if run_len < min_run_length:
                continue  # Discard disconnected confetti stubs!
            v_acc = 0.0
            for seg in run:
                seg_len = seg["seg_len"]
                v0_f = (v_acc % 18.0) / 18.0
                v1_f = v0_f + (seg_len / 18.0)
                if v1_f > 1.0:
                    v0_f = 0.0
                    v1_f = min(1.0, seg_len / 18.0)
                v_acc += seg_len

                add_ribbon_quad_with_skirts(
                    bm, uv_layer, seg["l0"], seg["r0"], seg["r1"], seg["l1"],
                    z_top=z_top, z_bot=Z_BASE, region_key=region_key,
                    v0_f=v0_f, v1_f=v1_f, add_skirts=add_skirts,
                )
                placed_this_line.append((seg["quad"], seg["qbb"]))
                if audit_quads is not None:
                    audit_quads.append((region_key, seg["quad"]))

                if add_curbs and seg_len >= 2.0:
                    c_avoid = (curb_avoid_roads or []) + same_tier_avoid
                    n0x, n0y = seg["n0"]
                    n1x, n1y = seg["n1"]
                    for a, b, na, nb in ((seg["l0"], seg["l1"], (n0x, n0y), (n1x, n1y)),
                                         (seg["r0"], seg["r1"], (-n0x, -n0y), (-n1x, -n1y))):
                        c_out0 = (max(-HALF_W, min(HALF_W, a[0] + na[0] * curb_w)),
                                  max(-HALF_D, min(HALF_D, a[1] + na[1] * curb_w)))
                        c_out1 = (max(-HALF_W, min(HALF_W, b[0] + nb[0] * curb_w)),
                                  max(-HALF_D, min(HALF_D, b[1] + nb[1] * curb_w)))
                        cquad = ensure_ccw([a, c_out0, c_out1, b])
                        if not world.poly_is_clear(
                            cquad, margin=1.0, include_statue=True, statue_radius=9.8,
                            include_npt_zone=True, include_lake=True, include_gates=True,
                        ):
                            continue
                        cbb = poly_bbox(cquad)
                        if any(poly_overlaps_poly(cquad, cbb, rp, rbb) for rp, rbb in c_avoid):
                            continue
                        add_tessellated_slab(bm, uv_layer, cquad, Z_BASE, curb_h,
                                             top_uv="GRANITE_CURB_WALL", side_uv="GRANITE_CURB_WALL",
                                             add_sides=True)
                        if audit_quads is not None:
                            audit_quads.append(("CURB", cquad))
            if add_skirts and run:
                # Close start & end vertical caps of each ribbon run cleanly down to Z_BASE
                s_first, s_last = run[0], run[-1]
                if signed_area_2d([s_first["l0"], s_first["r0"], s_first["r1"], s_first["l1"]]) >= 0.0:
                    add_vertical_edge_skirt(bm, uv_layer, s_first["l0"], s_first["r0"], z_top, Z_BASE)
                else:
                    add_vertical_edge_skirt(bm, uv_layer, s_first["r0"], s_first["l0"], z_top, Z_BASE)
                if signed_area_2d([s_last["l0"], s_last["r0"], s_last["r1"], s_last["l1"]]) >= 0.0:
                    add_vertical_edge_skirt(bm, uv_layer, s_last["r1"], s_last["l1"], z_top, Z_BASE)
                else:
                    add_vertical_edge_skirt(bm, uv_layer, s_last["l1"], s_last["r1"], z_top, Z_BASE)

        if keep_in_list is not None:
            keep_in_list.extend(placed_this_line)


# =============================================================================
# Chemical Lake Builder (Organic Granite Basin + Separate 0-Mat _Wtr Mesh!)
# =============================================================================

def compute_chemical_lake_contour(doc: ET.Element, world: ObstacleWorld) -> list[tuple[float, float]]:
    wg = doc.find('.//*[@id="water"]')
    lake_el = next(e for e in wg if e.get("id") == "w156166000")
    raw = [map_svg_to_blender(x, y) for x, y in parse_svg_pts(lake_el.attrib["d"])]
    pts = resample_closed_poly(ensure_ccw(raw), count=30)
    cx, cy = poly_centroid(pts)
    # Preserve authentic organic OSM kidney/clover shoreline while centering neatly between Chemistry & Library
    pts = [(cx + 1.2 + (x - cx) * 0.85, cy + 2.2 + (y - cy) * 0.85) for x, y in pts]

    min_building_clear = 3.4
    for _ in range(12):
        nxt = list(pts)
        n = len(pts)
        for i in range(n):
            px, py = pts[i]
            d, gx, gy = world.min_clearance(px, py, include_statue=True, include_npt_zone=True, include_lake=False)
            if d < min_building_clear:
                push = (min_building_clear - d) * 0.65
                px += gx * push
                py += gy * push
            mx = 0.5 * (pts[(i - 1) % n][0] + pts[(i + 1) % n][0])
            my = 0.5 * (pts[(i - 1) % n][1] + pts[(i + 1) % n][1])
            px += (mx - px) * 0.14
            py += (my - py) * 0.14
            nxt[i] = (px, py)
        pts = nxt

    pts = ensure_ccw(pts)
    outer_guard = offset_closed_poly(pts, 2.8)
    world.chem_lake_poly = outer_guard
    world.chem_lake_bb = poly_bbox(outer_guard)
    return pts


def build_chemical_lake(bm, uv_layer, lake_pts: list[tuple[float, float]], world: ObstacleWorld,
                        lod_level: int, audit_quads: list):
    pts = resample_closed_poly(lake_pts, count=30 if lod_level == 0 else (18 if lod_level == 1 else 12))
    inner_floor = offset_closed_poly(pts, -0.55)
    cope_in = pts
    cope_out = offset_closed_poly(pts, 0.70)
    bank_out = offset_closed_poly(pts, 1.12)
    walk_out = offset_closed_poly(pts, 3.00)

    add_tessellated_slab(bm, uv_layer, inner_floor, Z_BASE, Z_POND_FLOOR,
                         top_uv="POND_SLATE_LINER", add_sides=False)
    audit_quads.append(("POND_FLOOR", inner_floor))

    add_ring_strip(bm, uv_layer, inner_floor, cope_in, Z_POND_FLOOR, Z_POND_COPE, "GRANITE_CURB_WALL", u_rep=0.45)
    add_ring_strip(bm, uv_layer, cope_in, cope_out, Z_POND_COPE, Z_POND_COPE, "GRANITE_CURB_WALL", u_rep=0.35)
    add_ring_strip(bm, uv_layer, cope_out, bank_out, Z_POND_COPE, Z_BASE, "GRANITE_CURB_WALL", u_rep=0.35)

    if lod_level <= 1:
        n = len(bank_out)
        placed_lake_segs = set()
        for i in range(n):
            j = (i + 1) % n
            q = ensure_ccw([bank_out[i], walk_out[i], walk_out[j], bank_out[j]])
            if world.poly_is_clear(q, margin=0.65, include_statue=True, include_npt_zone=True, include_lake=False):
                add_quad_up(bm, uv_layer, bank_out[i], walk_out[i], walk_out[j], bank_out[j],
                            Z_PLAZA, "GRANITE_PLAZA_GRID")
                add_vertical_edge_skirt(bm, uv_layer, walk_out[i], walk_out[j], Z_PLAZA, Z_BASE)
                placed_lake_segs.add(i)
                audit_quads.append(("LAKE_PROMENADE", q))
        for i in placed_lake_segs:
            j = (i + 1) % n
            if (i - 1) % n not in placed_lake_segs:
                add_vertical_edge_skirt(bm, uv_layer, bank_out[i], walk_out[i], Z_PLAZA, Z_BASE)
            if j not in placed_lake_segs:
                add_vertical_edge_skirt(bm, uv_layer, walk_out[j], bank_out[j], Z_PLAZA, Z_BASE)

    return offset_closed_poly(pts, -0.22)


def build_water_object(water_pts: list[tuple[float, float]], name: str):
    bm = bmesh.new()
    pts = ensure_ccw(water_pts)
    verts = [bm.verts.new((x, y, Z_POND_WATER)) for x, y in pts]
    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
        if abs(cz) < 1e-6:
            continue
        if cz < 0.0:
            i1, i2 = i2, i1
        try:
            f = bm.faces.new((verts[i0], verts[i1], verts[i2]))
            f.normal_update()
        except ValueError:
            pass
    bm.normal_update()
    v_cnt, f_cnt = len(bm.verts), len(bm.faces)
    assert f_cnt > 0, "Water mesh must have >0 faces!"
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    assert len(obj.data.materials) == 0, "_Wtr MUST have ZERO materials!"
    print(f"[MESH] {name}: {v_cnt} verts, {f_cnt} faces, 0 materials (Chemical Lake _Wtr)")
    return obj


# =============================================================================
# Ceremonial Plazas, Furong Lake Ring, Shrub Beds & Perimeter Stone Low-Wall
# =============================================================================

def add_clipped_grid_plaza(bm, uv_layer, cx: float, cy: float, sx: float, sy: float, rot_deg: float,
                           cell_m: float, z_top: float, world: ObstacleWorld,
                           avoid_roads: list, region_key: str = "GRANITE_PLAZA_GRID",
                           add_skirts: bool = True, audit_quads: list | None = None):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    nx = max(1, int(round(sx / cell_m)))
    ny = max(1, int(round(sy / cell_m)))
    dx, dy = sx / nx, sy / ny

    def to_w(lx, ly):
        return (cx + lx * c - ly * s, cy + lx * s + ly * c)

    placed_cells: dict[tuple[int, int], list[tuple[float, float]]] = {}
    for ix in range(nx):
        for iy in range(ny):
            lx0 = -sx * 0.5 + ix * dx
            lx1 = lx0 + dx
            ly0 = -sy * 0.5 + iy * dy
            ly1 = ly0 + dy
            # Ordered CCW: p0=(lx0,ly0), p1=(lx1,ly0), p2=(lx1,ly1), p3=(lx0,ly1)
            quad = [to_w(lx0, ly0), to_w(lx1, ly0), to_w(lx1, ly1), to_w(lx0, ly1)]
            if not world.poly_is_clear(quad, margin=0.65, include_statue=True, statue_radius=5.65,
                                       include_npt_zone=True, include_lake=True, include_furong_hull=True):
                continue
            qbb = poly_bbox(quad)
            if any(poly_overlaps_poly(quad, qbb, rp, rbb) for rp, rbb in avoid_roads):
                continue
            add_quad_up(bm, uv_layer, quad[0], quad[1], quad[2], quad[3], z_top, region_key)
            placed_cells[(ix, iy)] = quad
            if audit_quads is not None:
                audit_quads.append((region_key, quad))

    if add_skirts:
        # Emit clean grounded Fujian granite curb skirts ONLY along outer boundary edges!
        for (ix, iy), q in placed_cells.items():
            if (ix, iy - 1) not in placed_cells:
                add_vertical_edge_skirt(bm, uv_layer, q[0], q[1], z_top, Z_BASE)
            if (ix + 1, iy) not in placed_cells:
                add_vertical_edge_skirt(bm, uv_layer, q[1], q[2], z_top, Z_BASE)
            if (ix, iy + 1) not in placed_cells:
                add_vertical_edge_skirt(bm, uv_layer, q[2], q[3], z_top, Z_BASE)
            if (ix - 1, iy) not in placed_cells:
                add_vertical_edge_skirt(bm, uv_layer, q[3], q[0], z_top, Z_BASE)


def add_ceremonial_plazas_and_promenades(bm, uv_layer, world: ObstacleWorld, bp: dict,
                                         all_main_roads: list, lx_center: tuple[float, float],
                                         lod_level: int, audit_quads: list):
    lx_cx, lx_cy = lx_center
    skirts_on = (lod_level <= 1)

    # 1. Lu Xun Plaza Roundabout (鲁迅广场)
    r_segs = 24 if lod_level == 0 else (16 if lod_level == 1 else 12)
    r_island = make_circle_poly(lx_cx, lx_cy, 8.4, r_segs)
    r_shrub  = make_circle_poly(lx_cx, lx_cy, 5.2, r_segs)
    r_road_in = make_circle_poly(lx_cx, lx_cy, 8.5, r_segs)
    r_road_out = make_circle_poly(lx_cx, lx_cy, 15.9, r_segs)
    r_apron_out = make_circle_poly(lx_cx, lx_cy, 19.2, r_segs)

    add_ring_strip(bm, uv_layer, r_road_in, r_road_out, Z_MAIN_EW, Z_MAIN_EW, "ASPHALT_MAIN", u_rep=0.5)
    if skirts_on:
        for i in range(r_segs):
            j = (i + 1) % r_segs
            add_vertical_edge_skirt(bm, uv_layer, r_road_out[i], r_road_out[j], Z_MAIN_EW, Z_BASE)
    if lod_level <= 1:
        add_tessellated_slab(bm, uv_layer, r_island, Z_BASE, 0.38,
                             top_uv="GRANITE_PLAZA_GRID", side_uv="GRANITE_CURB_WALL", add_sides=True)
        add_tessellated_slab(bm, uv_layer, r_shrub, 0.38, 0.68,
                             top_uv="SHRUB_GROUNDCOVER", side_uv="GRANITE_CURB_WALL", add_sides=True)
        placed_apron = set()
        for i in range(r_segs):
            j = (i + 1) % r_segs
            q = ensure_ccw([r_road_out[i], r_apron_out[i], r_apron_out[j], r_road_out[j]])
            if not world.poly_is_clear(q, margin=0.8, include_statue=True, include_npt_zone=True, include_lake=True):
                continue
            qbb = poly_bbox(q)
            if any(poly_overlaps_poly(q, qbb, rp, rbb) for rp, rbb in all_main_roads):
                continue
            add_quad_up(bm, uv_layer, r_road_out[i], r_apron_out[i], r_apron_out[j], r_road_out[j],
                        Z_PLAZA, "GRANITE_PLAZA_CEREMONIAL")
            add_vertical_edge_skirt(bm, uv_layer, r_apron_out[i], r_apron_out[j], Z_PLAZA, Z_BASE)
            placed_apron.add(i)
            audit_quads.append(("LUXUN_APRON", q))
        for i in placed_apron:
            j = (i + 1) % r_segs
            if (i - 1) % r_segs not in placed_apron:
                add_vertical_edge_skirt(bm, uv_layer, r_road_out[i], r_apron_out[i], Z_PLAZA, Z_BASE)
            if j not in placed_apron:
                add_vertical_edge_skirt(bm, uv_layer, r_apron_out[j], r_road_out[j], Z_PLAZA, Z_BASE)
    else:
        add_tessellated_slab(bm, uv_layer, r_island, Z_BASE, 0.38, top_uv="GRANITE_PLAZA_GRID", add_sides=False)

    # 2. Qunxian Plaza & Tan Kah Kee Statue Ceremonial Forecourt (群贤广场)
    sx, sy = world.statue_center  # (-216.3, -78.5)
    st_segs = 24 if lod_level == 0 else (16 if lod_level == 1 else 10)
    ring_in  = make_circle_poly(sx, sy, 5.70, st_segs)
    ring_out = make_circle_poly(sx, sy, 9.60, st_segs)
    # Raised ceremonial granite medallion ring around M1 statue plinth (central R<5.7m open for M1 plinth!)
    add_ring_strip(bm, uv_layer, ring_in, ring_out, Z_PLAZA, Z_PLAZA, "GRANITE_PLAZA_CEREMONIAL", u_rep=0.7)
    if skirts_on:
        for i in range(st_segs):
            j = (i + 1) % st_segs
            add_vertical_edge_skirt(bm, uv_layer, ring_out[i], ring_out[j], Z_PLAZA, Z_BASE)
            add_vertical_edge_skirt(bm, uv_layer, ring_in[j], ring_in[i], Z_PLAZA, Z_BASE)

    plaza_cell = 6.5 if lod_level == 0 else (10.0 if lod_level == 1 else 18.0)
    # Main Qunxian Hall Forecourt Plaza (2.5cm cleanly below ceremonial medallion ring!)
    add_clipped_grid_plaza(
        bm, uv_layer, cx=-214.0, cy=-70.5, sx=96.0, sy=26.0, rot_deg=-16.0,
        cell_m=plaza_cell, z_top=Z_PLAZA - 0.025, world=world,
        avoid_roads=all_main_roads + [(ring_out, poly_bbox(ring_out))],
        region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
    )
    if lod_level <= 1:
        # Flanking terraces in front of Tongan & Jimei halls
        add_clipped_grid_plaza(
            bm, uv_layer, cx=-290.0, cy=-46.0, sx=58.0, sy=16.0, rot_deg=-16.3,
            cell_m=7.5, z_top=Z_PLAZA - 0.025, world=world, avoid_roads=all_main_roads,
            region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
        )
        add_clipped_grid_plaza(
            bm, uv_layer, cx=-135.0, cy=-90.0, sx=56.0, sy=16.0, rot_deg=-15.5,
            cell_m=7.5, z_top=Z_PLAZA - 0.025, world=world, avoid_roads=all_main_roads,
            region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
        )

    # 3. Science Art Center & Anthropology Museum South-Bank Promenade
    add_clipped_grid_plaza(
        bm, uv_layer, cx=38.0, cy=-135.0, sx=116.0, sy=32.0, rot_deg=6.0,
        cell_m=plaza_cell, z_top=Z_PLAZA, world=world, avoid_roads=all_main_roads,
        region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
    )
    if lod_level <= 1:
        add_clipped_grid_plaza(
            bm, uv_layer, cx=82.0, cy=-134.0, sx=64.0, sy=22.0, rot_deg=8.0,
            cell_m=7.0, z_top=Z_PLAZA, world=world, avoid_roads=all_main_roads,
            region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
        )

    # 4. West Academic Plaza (Economics — Chemistry — Chemistry Lecture Hall)
    add_clipped_grid_plaza(
        bm, uv_layer, cx=-274.0, cy=43.0, sx=58.0, sy=40.0, rot_deg=10.4,
        cell_m=plaza_cell, z_top=Z_PLAZA, world=world, avoid_roads=all_main_roads,
        region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
    )
    if lod_level <= 1:
        add_clipped_grid_plaza(
            bm, uv_layer, cx=-334.0, cy=130.0, sx=76.0, sy=22.0, rot_deg=10.7,
            cell_m=7.5, z_top=Z_PLAZA, world=world, avoid_roads=all_main_roads,
            region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
        )

    # 5. Sanjiacun Plaza (三家村广场) & East Furong Lake Viewing Circle
    if lod_level <= 1:
        add_clipped_grid_plaza(
            bm, uv_layer, cx=178.0, cy=-104.0, sx=44.0, sy=34.0, rot_deg=20.0,
            cell_m=6.5, z_top=Z_PLAZA, world=world, avoid_roads=all_main_roads,
            region_key="GRANITE_PLAZA_GRID", add_skirts=skirts_on, audit_quads=audit_quads,
        )
        ef_poly = make_circle_poly(182.0, -14.0, 10.5, 16)
        if world.poly_is_clear(ef_poly, margin=1.0, include_statue=True, include_npt_zone=True, include_lake=True):
            if not any(poly_overlaps_poly(ef_poly, poly_bbox(ef_poly), rp, rbb) for rp, rbb in all_main_roads):
                add_tessellated_slab(bm, uv_layer, ef_poly, Z_BASE, Z_PLAZA,
                                     top_uv="GRANITE_PLAZA_GRID", add_sides=True)
                audit_quads.append(("EAST_FURONG_CIRCLE", ef_poly))

    # 6. South Coastal Arrival Promenade (Y in [-368.0..-360.6], 832m x 7.4m continuous banded granite!)
    prom_step = 10.0 if lod_level <= 1 else 26.0
    n_prom = int(round(LOT_W / prom_step))
    dx_p = LOT_W / n_prom
    placed_prom: dict[int, list[tuple[float, float]]] = {}
    for i in range(n_prom):
        x0 = -HALF_W + i * dx_p
        x1 = x0 + dx_p
        xm = 0.5 * (x0 + x1)
        if (322.0 <= xm <= 336.0) or (-211.0 <= xm <= -197.0):
            continue
        q = [(x0, -HALF_D), (x1, -HALF_D), (x1, -HALF_D + 7.4), (x0, -HALF_D + 7.4)]
        if not world.poly_is_clear(q, margin=0.65, include_statue=True, include_npt_zone=True, include_lake=True):
            continue
        qbb = poly_bbox(q)
        if any(poly_overlaps_poly(q, qbb, rp, rbb) for rp, rbb in all_main_roads):
            continue
        add_quad_up(bm, uv_layer, q[0], q[1], q[2], q[3], Z_PLAZA, "GRANITE_PLAZA_CEREMONIAL")
        placed_prom[i] = q
        audit_quads.append(("SOUTH_PROMENADE", q))
    if skirts_on:
        for i, q in placed_prom.items():
            add_vertical_edge_skirt(bm, uv_layer, q[0], q[1], Z_PLAZA, Z_BASE)
            add_vertical_edge_skirt(bm, uv_layer, q[2], q[3], Z_PLAZA, Z_BASE)
            if (i - 1) not in placed_prom:
                add_vertical_edge_skirt(bm, uv_layer, q[3], q[0], Z_PLAZA, Z_BASE)
            if (i + 1) not in placed_prom:
                add_vertical_edge_skirt(bm, uv_layer, q[1], q[2], Z_PLAZA, Z_BASE)

    # 7. Clean Smooth Furong Lake Outer Lakeside Brick Ring (STRICTLY outside Convex Hull of U2 Furong Lake!)
    if lod_level <= 1:
        f_hull = resample_closed_poly(world.furong_hull_poly, count=36)
        f_in = offset_closed_poly(f_hull, 2.8)
        f_out = offset_closed_poly(f_hull, 6.0)
        n = len(f_in)
        placed_fr = set()
        for i in range(n):
            j = (i + 1) % n
            q = ensure_ccw([f_in[i], f_out[i], f_out[j], f_in[j]])
            if not world.poly_is_clear(q, margin=0.75, include_statue=True, include_npt_zone=True,
                                       include_lake=True, include_furong_hull=True):
                continue
            qbb = poly_bbox(q)
            if any(poly_overlaps_poly(q, qbb, rp, rbb) for rp, rbb in all_main_roads):
                continue
            add_quad_up(bm, uv_layer, f_in[i], f_out[i], f_out[j], f_in[j], Z_WALKWAY, "BRICK_WALKWAY")
            if lod_level == 0:
                add_vertical_edge_skirt(bm, uv_layer, f_out[i], f_out[j], Z_WALKWAY, Z_BASE)
                add_vertical_edge_skirt(bm, uv_layer, f_in[j], f_in[i], Z_WALKWAY, Z_BASE)
            placed_fr.add(i)
            audit_quads.append(("FURONG_RING", q))
        if lod_level == 0:
            for i in placed_fr:
                j = (i + 1) % n
                if (i - 1) % n not in placed_fr:
                    add_vertical_edge_skirt(bm, uv_layer, f_in[i], f_out[i], Z_WALKWAY, Z_BASE)
                if j not in placed_fr:
                    add_vertical_edge_skirt(bm, uv_layer, f_out[j], f_in[j], Z_WALKWAY, Z_BASE)


def add_manicured_shrub_beds(bm, uv_layer, world: ObstacleWorld, avoid_all_roads: list,
                             lod_level: int, audit_quads: list):
    if lod_level > 0:
        return
    beds = [
        (-258.0, -72.0, 14.0, 4.5, -16.0),
        (-168.0, -98.0, 14.0, 4.5, -16.0),
        (-12.0, -118.0, 10.0, 4.0, 10.0),
        (106.0, -112.0, 12.0, 4.5, 10.0),
        (-292.0, 62.0, 11.0, 4.0, 10.0),
        (-252.0, 18.0, 12.0, 4.2, -16.0),
        (-360.0, 124.0, 13.0, 4.2, 10.7),
        (-340.0, -354.0, 22.0, 4.2, 0.0),
        (-270.0, -354.0, 22.0, 4.2, 0.0),
        (185.0, -354.0, 22.0, 4.2, 0.0),
        (255.0, -354.0, 22.0, 4.2, 0.0),
        (-26.0, 198.0, 9.0, 3.8, -12.0),
        (-86.0, 212.0, 9.0, 3.8, -12.0),
        (-388.0, -6.0, 9.0, 3.8, -16.0),
    ]
    for cx, cy, sx, sy, deg in beds:
        outer = ensure_ccw(make_oriented_rect(cx, cy, sx, sy, deg))
        if not world.poly_is_clear(outer, margin=2.2, include_statue=True, include_npt_zone=True,
                                   include_lake=True, include_gates=True, include_furong_hull=True):
            continue
        obb = poly_bbox(outer)
        if any(poly_overlaps_poly(outer, obb, rp, rbb) for rp, rbb in avoid_all_roads):
            continue
        inner = ensure_ccw(make_oriented_rect(cx, cy, sx - 0.7, sy - 0.7, deg))
        add_tessellated_slab(bm, uv_layer, outer, Z_BASE, 0.38,
                             top_uv="GRANITE_CURB_WALL", side_uv="GRANITE_CURB_WALL", add_sides=True)
        add_tessellated_slab(bm, uv_layer, inner, 0.38, 0.66,
                             top_uv="SHRUB_GROUNDCOVER", side_uv="SHRUB_GROUNDCOVER", add_sides=True)
        audit_quads.append(("SHRUB_BED", outer))


def add_perimeter_stone_wall(bm, uv_layer, world: ObstacleWorld, avoid_roads: list,
                             lod_level: int, audit_quads: list):
    bay = 16.0 if lod_level <= 1 else 32.0

    def emit_wall_run(p_start, p_end, openings: list[tuple[float, float]], axis: str):
        x0, y0 = p_start
        x1, y1 = p_end
        total = abs(x1 - x0) if axis == "X" else abs(y1 - y0)
        n_bays = max(1, int(round(total / bay)))
        step = total / n_bays
        deg = 0.0 if axis == "X" else 90.0

        for i in range(n_bays):
            t0, t1 = i * step, (i + 1) * step
            tm = 0.5 * (t0 + t1)
            if axis == "X":
                coord_m = x0 + tm
                cx, cy = coord_m, y0
            else:
                coord_m = y0 + tm
                cx, cy = x0, coord_m

            if any(lo <= coord_m <= hi for lo, hi in openings):
                continue

            wall_rect = ensure_ccw(make_oriented_rect(cx, cy, step - 0.5, 0.7, deg))
            if not world.poly_is_clear(wall_rect, margin=3.2, include_statue=True,
                                       include_npt_zone=True, include_lake=True, include_gates=True):
                continue
            wbb = poly_bbox(wall_rect)
            if any(poly_overlaps_poly(wall_rect, wbb, rp, rbb) for rp, rbb in avoid_roads):
                continue

            if lod_level == 0:
                add_box_prism(bm, uv_layer, cx, cy, 0.00, 0.42, step - 0.55, 0.44, deg, "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")
                add_box_prism(bm, uv_layer, cx, cy, 0.42, 0.96, step - 0.65, 0.30, deg, "WALL_BRICK_PANEL", "GRANITE_CURB_WALL")
                add_box_prism(bm, uv_layer, cx, cy, 0.96, 1.08, step - 0.45, 0.50, deg, "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")
                px = x0 + t0 if axis == "X" else x0
                py = y0 if axis == "X" else y0 + t0
                pier_rect = ensure_ccw(make_oriented_rect(px, py, 0.72, 0.72, 0.0))
                if world.poly_is_clear(pier_rect, margin=3.0, include_statue=True, include_npt_zone=True, include_gates=True):
                    add_box_prism(bm, uv_layer, px, py, 0.00, 1.28, 0.68, 0.68, 0.0, "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")
                    add_box_prism(bm, uv_layer, px, py, 1.28, 1.38, 0.78, 0.78, 0.0, "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")
            elif lod_level == 1:
                add_box_prism(bm, uv_layer, cx, cy, 0.00, 1.04, step - 0.2, 0.44, deg, "WALL_BRICK_PANEL", "GRANITE_CURB_WALL")
            else:
                add_box_prism(bm, uv_layer, cx, cy, 0.00, 1.02, step, 0.46, deg, "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")

            audit_quads.append(("PERIM_WALL", wall_rect))

    emit_wall_run((-HALF_W + 2.0, -HALF_D + 7.8), (HALF_W - 2.0, -HALF_D + 7.8),
                  openings=[(-224.0, -184.0), (-44.0, 144.0), (306.0, 354.0)], axis="X")
    emit_wall_run((-HALF_W + 1.2, -HALF_D + 8.5), (-HALF_W + 1.2, HALF_D - 2.0),
                  openings=[(-48.0, -10.0), (205.0, 260.0)], axis="Y")
    emit_wall_run((HALF_W - 1.2, -HALF_D + 8.5), (HALF_W - 1.2, HALF_D - 2.0),
                  openings=[(-115.0, -85.0)], axis="Y")
    emit_wall_run((-HALF_W + 2.0, HALF_D - 1.2), (HALF_W - 2.0, HALF_D - 1.2),
                  openings=[(-325.0, -120.0)], axis="X")

    # 4 Fujian Granite Campus Corner Boundary Piers (lock exact 832.0m x 736.0m lot bounds across LOD0/1/2 with 0 flat ground sheet!)
    pier_h = 1.28 if lod_level == 0 else (1.04 if lod_level == 1 else 1.02)
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px = sx * (HALF_W - 0.35)
            py = sy * (HALF_D - 0.35)
            add_box_prism(bm, uv_layer, px, py, 0.00, pier_h, 0.70, 0.70, 0.0,
                          "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")
            if lod_level == 0:
                add_box_prism(bm, uv_layer, px, py, pier_h, pier_h + 0.10, 0.70, 0.70, 0.0,
                              "GRANITE_CURB_WALL", "GRANITE_CURB_WALL")


# =============================================================================
# Master LOD Mesh Assembly & Automated Zero-Overlap Verification
# =============================================================================

def build_campus_base_lod(bp: dict, doc: ET.Element, world: ObstacleWorld,
                          lake_pts: list[tuple[float, float]], name: str, lod_level: int):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    audit_quads: list[tuple[str, list[tuple[float, float]]]] = []

    # NOTE: NO flat turf sheet at Z = 0.000m! CS2 native map terrain renders seamless biome/seasonal lawns
    # underneath with 0% Z-fighting; all paved campus infrastructure sits at Z >= 0.120m with grounded Z=0 skirts!

    # 1. Extract Real OSM Campus Road Network (split cleanly into non-coplanar tiers!)
    main_ew, main_ns, collector_lines, brick_lines, gravel_lines, (lx_cx, lx_cy, lx_r) = extract_campus_routes(doc, world, bp)

    lx_ring_poly = make_circle_poly(lx_cx, lx_cy, lx_r - 0.3, 24)
    lx_avoid = [(lx_ring_poly, poly_bbox(lx_ring_poly))]
    ew_placed: list = list(lx_avoid)
    ns_placed: list = list(lx_avoid)
    col_placed: list = []
    brick_placed: list = []
    gravel_placed: list = []

    main_step = 5.5 if lod_level == 0 else (10.0 if lod_level == 1 else 18.0)

    # 2A. Main East-West Spines (Z = 0.195m): Qunxian Rd, Furong Rd, Siming South Rd
    emit_road_network(
        bm, uv_layer, main_ew, world,
        base_width=7.6, min_width=4.4, z_top=Z_MAIN_EW, region_key="ASPHALT_MAIN",
        step_m=main_step, max_drift=11.0, same_tier_avoid=ew_placed,
        exclude_circle=(lx_cx, lx_cy, lx_r - 0.5), min_run_length=12.0,
        statue_relax_radius=10.6,
        add_curbs=(lod_level == 0), curb_avoid_roads=ew_placed + ns_placed,
        add_skirts=(lod_level <= 1), keep_in_list=ew_placed, allow_near_gates=True, audit_quads=audit_quads,
    )

    # 2B. Main North-South Crossing Avenues & Gate Boulevards (Z = 0.170m -> slides 2.5cm cleanly under 2A!)
    emit_road_network(
        bm, uv_layer, main_ns, world,
        base_width=7.4, min_width=4.2, z_top=Z_MAIN_NS, region_key="ASPHALT_MAIN",
        step_m=main_step, max_drift=14.5, same_tier_avoid=ns_placed,
        exclude_circle=(lx_cx, lx_cy, lx_r - 0.5), min_run_length=14.0,
        statue_relax_radius=10.2,
        add_curbs=(lod_level == 0), curb_avoid_roads=ew_placed + ns_placed,
        add_skirts=(lod_level <= 1), keep_in_list=ns_placed, allow_near_gates=True, audit_quads=audit_quads,
    )

    all_main_roads = ew_placed + ns_placed

    # 3. Secondary Collector Asphalt Roads (Z = 0.145m -> slides 2.5cm under 2B!)
    if lod_level <= 1:
        col_step = 6.0 if lod_level == 0 else 11.5
        emit_road_network(
            bm, uv_layer, collector_lines, world,
            base_width=5.0, min_width=3.6, z_top=Z_COLLECTOR, region_key="ASPHALT_COLLECTOR",
            step_m=col_step, max_drift=6.5, same_tier_avoid=col_placed,
            exclude_circle=(lx_cx, lx_cy, lx_r + 1.0), min_run_length=20.0,
            statue_relax_radius=9.8,
            add_curbs=False, add_skirts=(lod_level == 0),
            keep_in_list=col_placed, allow_near_gates=True, audit_quads=audit_quads,
        )

    # 4A. Central Red-Ochre Brick Pedestrian Walkways (Z = 0.220m, trimmed strictly outside all asphalt roads)
    if lod_level <= 1:
        walk_step = 6.5 if lod_level == 0 else 12.0
        emit_road_network(
            bm, uv_layer, brick_lines, world,
            base_width=3.0, min_width=2.2, z_top=Z_WALKWAY, region_key="BRICK_WALKWAY",
            step_m=walk_step, max_drift=4.5, same_tier_avoid=brick_placed,
            hard_avoid=all_main_roads + col_placed,
            exclude_circle=(lx_cx, lx_cy, lx_r + 3.0), min_run_length=16.0,
            add_curbs=False, add_skirts=(lod_level == 0),
            keep_in_list=brick_placed, allow_near_gates=False, audit_quads=audit_quads,
        )
        # 4B. Warm Buff Park Gravel Trails (Z = 0.120m, peripheral hillside & Nanputuo outer garden walk)
        emit_road_network(
            bm, uv_layer, gravel_lines, world,
            base_width=2.6, min_width=2.0, z_top=Z_GRAVEL, region_key="PARK_GRAVEL_PATH",
            step_m=walk_step, max_drift=4.0, same_tier_avoid=gravel_placed,
            hard_avoid=all_main_roads + col_placed + brick_placed,
            min_run_length=16.0, add_curbs=False, add_skirts=(lod_level == 0),
            keep_in_list=gravel_placed, allow_near_gates=False, audit_quads=audit_quads,
        )

    # 5. Chemical Lake (化学湖) Organic Granite Basin & Lakeside Promenade
    water_pts = build_chemical_lake(bm, uv_layer, lake_pts, world, lod_level, audit_quads)

    # 6. Ceremonial Fujian Granite Plazas, Lu Xun Roundabout, South Coastal Promenade & Furong Lake Ring
    add_ceremonial_plazas_and_promenades(
        bm, uv_layer, world, bp, all_main_roads, (lx_cx, lx_cy), lod_level, audit_quads
    )

    # 7. Manicured Subtropical Shrub Beds (LOD0 only)
    add_manicured_shrub_beds(bm, uv_layer, world, all_main_roads + col_placed + brick_placed, lod_level, audit_quads)

    # 8. Campus Perimeter Stone & Warm Red-Brick Low-Wall + 4 Corner Boundary Piers
    add_perimeter_stone_wall(bm, uv_layer, world, all_main_roads + col_placed, lod_level, audit_quads)

    # Analytical normal update (NEVER call recalc_face_normals on open ground planes!)
    bm.normal_update()

    # =========================================================================
    # Strict Automated Verification Audit (Incl. Anti-Z-Fighting Gate!)
    # =========================================================================
    v_cnt = len(bm.verts)
    f_cnt = len(bm.faces)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    z_min, z_max = min(zs), max(zs)
    w_span = max(xs) - min(xs)
    d_span = max(ys) - min(ys)

    nan_cnt = sum(1 for v in bm.verts if any(math.isnan(c) or math.isinf(c) for c in v.co))
    ngon_cnt = sum(1 for f in bm.faces if len(f.verts) > 4)
    degen_cnt = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    flipped_ground = sum(1 for f in bm.faces if abs(f.normal.z) > 0.7 and f.normal.z < 0.0)
    low_horiz = sum(
        1 for f in bm.faces
        if abs(f.normal.z) > 0.7 and min(v.co.z for v in f.verts) < 0.100
    )

    overlaps = 0
    if lod_level == 0:
        for tag, q in audit_quads:
            qbb = poly_bbox(q)
            for b in world.buildings:
                if poly_overlaps_poly(q, qbb, b["poly"], b["bb"]):
                    overlaps += 1
                    print(f"  [OVERLAP!] {tag} overlaps {b['id']} ({b['name']})")
                    break

    print(
        f"[AUDIT] {name} (LOD{lod_level}): verts={v_cnt:,}, faces={f_cnt:,}, "
        f"bounds=({w_span:.2f}m x {d_span:.2f}m), Z=[{z_min:.4f}..{z_max:.3f}]m, "
        f"nan={nan_cnt}, ngon={ngon_cnt}, degen={degen_cnt}, flipped_up={flipped_ground}, "
        f"low_horiz(<0.10m)={low_horiz}, bldg_overlaps={overlaps}"
    )

    assert nan_cnt == 0
    assert ngon_cnt == 0
    assert degen_cnt == 0
    assert flipped_ground == 0
    assert low_horiz == 0, f"Found {low_horiz} horizontal faces below 0.10m (CS2 terrain Z-fighting risk)!"
    assert abs(z_min - 0.0) < 1e-4
    assert abs(w_span - LOT_W) < 0.01 and abs(d_span - LOT_D) < 0.01
    if lod_level == 0:
        assert v_cnt < 40000
        assert overlaps == 0
    if lod_level == 2:
        assert f_cnt < 1500

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    return obj, water_pts, (v_cnt, f_cnt, z_min, z_max, overlaps)


# =============================================================================
# CS2 Material, FBX Export & Cycles Single-Sided Backface-Culled QA Renderer
# =============================================================================

def create_pbr_material(mat_name: str):
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    bc_path = str(PROJ_DIR / f"{ASSET_NAME}_BaseColor.png")
    nor_path = str(PROJ_DIR / f"{ASSET_NAME}_Normal.png")
    msk_path = str(PROJ_DIR / f"{ASSET_NAME}_MaskMap.png")

    if os.path.isfile(bc_path):
        tex_bc = nt.nodes.new("ShaderNodeTexImage")
        tex_bc.image = bpy.data.images.load(bc_path)
        tex_bc.location = (-520, 260)
        nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if os.path.isfile(nor_path):
        tex_nor = nt.nodes.new("ShaderNodeTexImage")
        tex_nor.image = bpy.data.images.load(nor_path)
        tex_nor.image.colorspace_settings.name = "Non-Color"
        tex_nor.location = (-520, -240)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.85
        nmap.location = (-240, -240)
        nt.links.new(tex_nor.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if os.path.isfile(msk_path):
        tex_msk = nt.nodes.new("ShaderNodeTexImage")
        tex_msk.image = bpy.data.images.load(msk_path)
        tex_msk.image.colorspace_settings.name = "Non-Color"
        tex_msk.location = (-520, 10)
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        inv.location = (-240, 10)
        nt.links.new(tex_msk.outputs["Alpha"], inv.inputs[1])
        nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.82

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
    print(f"[EXPORT] {filepath} ({filepath.stat().st_size:,} bytes)")


def build_qa_blueprint_overlay(bp: dict) -> list[bpy.types.Object]:
    objs = []
    pack_colors = {
        "Base_T1": (0.82, 0.28, 0.16, 1.0),
        "Base_T2": (0.86, 0.56, 0.24, 1.0),
        "Base_T3": (0.84, 0.72, 0.55, 1.0),
        "U2_SongenJiageng": (0.48, 0.34, 0.82, 1.0),
        "U3_Sports": (0.18, 0.52, 0.88, 1.0),
        "U4_Library": (0.88, 0.72, 0.16, 1.0),
        "U5_Jiannan": (0.82, 0.20, 0.44, 1.0),
        "U6_Nanputuo": (0.88, 0.48, 0.10, 1.0),
        "U1_Gates": (0.12, 0.72, 0.34, 1.0),
    }
    mats = {}
    for k, col in pack_colors.items():
        m = bpy.data.materials.new(f"QA_Overlay_{k}")
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.75
        mats[k] = m

    bms = {k: bmesh.new() for k in pack_colors}

    def extrude_flat(bm_target, poly_xy, z0, z1):
        pts = ensure_ccw(poly_xy)
        bv = [bm_target.verts.new((x, y, z0)) for x, y in pts]
        tv = [bm_target.verts.new((x, y, z1)) for x, y in pts]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            try:
                bm_target.faces.new((bv[i], bv[j], tv[j], tv[i]))
            except ValueError:
                pass
        tris = geometry.tessellate_polygon([[Vector((x, y, 0.0)) for x, y in pts]])
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cz) < 1e-6:
                continue
            if cz < 0:
                i1, i2 = i2, i1
            try:
                bm_target.faces.new((tv[i0], tv[i1], tv[i2]))
            except ValueError:
                pass

    for it in bp["items"]:
        pack = it["pack"]
        key = f"Base_T{it['tier']}" if pack == "Base" else pack
        if key not in bms:
            key = "Base_T3"
        pts = [(p[0], -p[1]) for p in it["poly_cs2"]]
        h = 0.6 if it["kind"] in ("water", "stadium") else (28.0 if it["id"] == "b-songen" else (14.0 if it["tier"] == 1 else 9.0))
        extrude_flat(bms[key], pts, 0.08, h)

    for g in bp["upgrade_1_gates"]:
        extrude_flat(bms["U1_Gates"], make_oriented_rect(g["cs2_x"], -g["cs2_z"], 20.0, 5.0, -g["rot_y_deg"]), 0.08, 12.0)
    st = bp["statue_prop"]
    extrude_flat(bms["U4_Library"], make_circle_poly(st["cs2_x"], -st["cs2_z"], 5.5, 16), 0.08, 6.0)

    for k, bm_t in bms.items():
        if len(bm_t.faces) == 0:
            bm_t.free()
            continue
        bm_t.normal_update()
        mesh = bpy.data.meshes.new(f"QA_Overlay_{k}_Mesh")
        bm_t.to_mesh(mesh)
        bm_t.free()
        obj = bpy.data.objects.new(f"QA_Overlay_{k}", mesh)
        obj.data.materials.append(mats[k])
        bpy.context.scene.collection.objects.link(obj)
        objs.append(obj)
    return objs


def render_qa_views(obj_lod0, obj_wtr, mat, bp: dict):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # Single-sided Backface Culling: Backfacing -> Transparent BSDF
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    out_node = nt.nodes["Material Output"]
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])

    # Temporary QA water shader (ONLY after _Wtr.fbx was exported with 0 materials!)
    wmat = bpy.data.materials.new("QA_Temp_Water")
    wmat.use_nodes = True
    wnt = wmat.node_tree
    wbsdf = wnt.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.07, 0.28, 0.34, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.08
    wbsdf.inputs["IOR"].default_value = 1.333
    wbsdf.inputs["Alpha"].default_value = 0.72
    wgeom = wnt.nodes.new("ShaderNodeNewGeometry")
    wtransp = wnt.nodes.new("ShaderNodeBsdfTransparent")
    wmix = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(wgeom.outputs["Backfacing"], wmix.inputs["Fac"])
    wnt.links.new(wbsdf.outputs["BSDF"], wmix.inputs[1])
    wnt.links.new(wtransp.outputs["BSDF"], wmix.inputs[2])
    wnt.links.new(wmix.outputs["Shader"], wnt.nodes["Material Output"].inputs["Surface"])
    obj_wtr.data.materials.append(wmat)

    # Simulate CS2 native map grass terrain at exact Z = 0.000m (non-exported QA backdrop ONLY!)
    bpy.ops.mesh.primitive_plane_add(size=2200, location=(0, 0, 0.000))
    outer_bg = bpy.context.active_object
    bg_mat = bpy.data.materials.new("QA_OuterTerrain")
    bg_mat.use_nodes = True
    bg_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.33, 0.19, 1.0)
    bg_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    outer_bg.data.materials.append(bg_mat)

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -386, 0.04))
    road = bpy.context.active_object
    road.scale = (1400, 34, 1)
    rmat = bpy.data.materials.new("QA_CityRoad")
    rmat.use_nodes = True
    rmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.13, 0.15, 1.0)
    road.data.materials.append(rmat)

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -560, 0.02))
    sea = bpy.context.active_object
    sea.scale = (2000, 310, 1)
    smat = bpy.data.materials.new("QA_Sea")
    smat.use_nodes = True
    smat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.36, 0.48, 1.0)
    smat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.22
    sea.data.materials.append(smat)

    sun_data = bpy.data.lights.new("QA_Sun", type="SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(1.5)
    sun = bpy.data.objects.new("QA_Sun", sun_data)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(46), math.radians(14), math.radians(-38))

    world = bpy.context.scene.world or bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.62, 0.78, 0.95, 1.0)
        bg.inputs["Strength"].default_value = 0.90

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.image_settings.file_format = "PNG"

    def aim(loc, target, ortho_scale=None, lens=35.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        if ortho_scale:
            cam_data.type = "ORTHO"
            cam_data.ortho_scale = ortho_scale
        else:
            cam_data.type = "PERSP"
            cam_data.lens = lens
        cam_data.clip_end = 6000.0

    # View 1: Full Campus Top-Down Overview
    aim((0, -8, 1100), (0, -8, 0), ortho_scale=960.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3gnd_01_full_campus_topdown.png")
    bpy.ops.render.render(write_still=True)

    # View 2: Qunxian Plaza, Tan Kah Kee Statue Forecourt, Chemistry Quad & Chemical Lake Closeup
    aim((-355, -245, 155), (-225, 18, 0), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3gnd_02_qunxian_west_plaza_closeup.png")
    bpy.ops.render.render(write_still=True)

    # View 3: South Coastal Front Road looking North across Campus & East/Central Plazas
    aim((220, -640, 225), (-10, -30, 0), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3gnd_03_south_front_and_east_aerial.png")
    bpy.ops.render.render(write_still=True)

    # View 4: Blueprint Massing Overlay Alignment QA
    overlays = build_qa_blueprint_overlay(bp)
    aim((0, -8, 1100), (0, -8, 0), ortho_scale=960.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3gnd_04_blueprint_overlay_alignment_qa.png")
    bpy.ops.render.render(write_still=True)
    for o in overlays:
        bpy.data.objects.remove(o, do_unlink=True)

    print(f"[QA] Rendered all 4 backface-culled Cycles QA PNGs to {PREVIEW_DIR}")


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    bp = json.loads(BLUEPRINT_JSON.read_text(encoding="utf8"))
    doc = ET.fromstring(SRC_SVG.read_text(encoding="utf8"))

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    PROJ_DIR.mkdir(parents=True, exist_ok=True)

    sac_el = doc.find('.//*[@id="b-154987231"]')
    sac_c = poly_centroid(parse_svg_pts(sac_el.attrib["d"]))
    bx, by = map_svg_to_blender(*sac_c)
    sac_bp = next(it for it in bp["items"] if it["id"] == "b-154987231")
    err = math.hypot(bx - sac_bp["cs2_x"], by - (-sac_bp["cs2_z"]))
    assert err < 0.25, f"Coordinate alignment error {err:.3f}m!"
    print(f"[ALIGN] Verified SVG->Blender exact alignment (Science Art Center delta = {err:.4f}m)")

    world = ObstacleWorld(bp)
    lake_pts = compute_chemical_lake_contour(doc, world)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = create_pbr_material(ASSET_NAME)

    obj0, water_pts, st0 = build_campus_base_lod(bp, doc, world, lake_pts, ASSET_NAME, lod_level=0)
    obj1, _, st1 = build_campus_base_lod(bp, doc, world, lake_pts, f"{ASSET_NAME}_LOD1", lod_level=1)
    obj2, _, st2 = build_campus_base_lod(bp, doc, world, lake_pts, f"{ASSET_NAME}_LOD2", lod_level=2)
    obj_wtr = build_water_object(water_pts, f"{ASSET_NAME}_Wtr")

    lod1_ratio = st1[1] / max(st0[1], 1)
    print(f"[LOD] LOD0={st0[1]:,} faces ({st0[0]:,} verts) | LOD1={st1[1]:,} faces ({lod1_ratio*100:.1f}%) | LOD2={st2[1]:,} faces")
    assert lod1_ratio < 0.48, f"LOD1 face ratio {lod1_ratio:.3f} >= 0.48!"

    for o in (obj0, obj1, obj2):
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat)
        assert len(o.data.materials) == 1 and o.data.materials[0].name == ASSET_NAME
    bpy.context.scene.collection.objects.link(obj_wtr)
    assert len(obj_wtr.data.materials) == 0

    export_cs2_fbx(obj0, PROJ_DIR / f"{ASSET_NAME}.fbx")
    export_cs2_fbx(obj_wtr, PROJ_DIR / f"{ASSET_NAME}_Wtr.fbx")
    export_cs2_fbx(obj1, PROJ_DIR / f"{ASSET_NAME}_LOD1.fbx")
    export_cs2_fbx(obj2, PROJ_DIR / f"{ASSET_NAME}_LOD2.fbx")

    settings = {
        "sharedAssets": {
            f"{ASSET_NAME}_LOD1_{s}.png": f"{ASSET_NAME}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        } | {
            f"{ASSET_NAME}_LOD2_{s}.png": f"{ASSET_NAME}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        }
    }
    (PROJ_DIR / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf8")
    print(f"[WROTE] {PROJ_DIR / 'settings.json'}")

    obj1.hide_render = obj1.hide_viewport = True
    obj2.hide_render = obj2.hide_viewport = True
    blend_path = BLEND_DIR / f"{ASSET_NAME}_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[SAVED] {blend_path}")

    render_qa_views(obj0, obj_wtr, mat, bp)


if __name__ == "__main__":
    main()
