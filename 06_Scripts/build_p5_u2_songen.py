"""
Xiamen University (Siming Campus) — Phase 5 Upgrade 2 Builder:
  1. XMUSongenCluster  (5 Jiageng Hero Towers: 保欣丽英楼/嘉庚一, 成枫楼/嘉庚二,
                        颂恩楼/嘉庚三, 祖营楼/嘉庚四, 钟铭选楼/嘉庚五 +
                        Red-Tile Arched Stone Cloisters + Jiageng Ceremonial Plaza,
                        Grand Granite Steps & Ceremonial Flagpole)
  2. XMUSongenLake     (Furong Lake w177695044: 155-vert organic shoreline, deep jade-slate
                        basin floor Z=0.120m, granite seawall & coping Z=0..0.460m,
                        SE Circular Granite Viewing Platform w/ compass medallion & amphitheater
                        steps, West Curved Waterfront Stepped Promenade, Northern Peninsula
                        lawn/path/planters/bridge, Mid-Lake Twin Granite Boulders, Black Swans
                        & zero-material XMUSongenLake_Wtr.fbx at Z=0.300m)

All meshes baked at Campus World Origin (0, 0, 0) from CS2_Campus_Blueprint_v4.json
(Blender x = cs2_x, y = -cs2_z, z = height) with live XMUCampusBase.fbx BVHTree
clearance checking guaranteeing 0 road/walkway overlap!

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p5_u2_songen.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
import bpy
import bmesh
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
CAMPUS_BASE_FBX = PROJECT_ROOT / "04_ProjectFiles" / "XMUCampusBase" / "XMUCampusBase.fbx"
OUT_CLUSTER_DIR = PROJECT_ROOT / "04_ProjectFiles" / "XMUSongenCluster"
OUT_LAKE_DIR = PROJECT_ROOT / "04_ProjectFiles" / "XMUSongenLake"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P5_U2_Songen"
PREVIEW_DIR = BLEND_DIR / "previews"

CLUSTER_NAME = "XMUSongenCluster"
LAKE_NAME = "XMUSongenLake"

LOT_HALF_W = 416.0
LOT_HALF_D = 368.0

# Elevation constants matching CS2 v1.7.0f1 Anti-Z-Fighting Law (strictly > 0.10m for all horiz faces!)
Z_BASE = 0.000
Z_POND_FLOOR = 0.120
Z_PLAZA = 0.220
Z_DECK_LOW = 0.245
Z_WATER = 0.300
Z_COPE_TOP = 0.460
Z_PLAT_DECK = 0.520


def uv_pad(u0: float, v0: float, u1: float, v1: float, pad: float = 0.006):
    return (u0 + pad, v0 + pad, u1 - pad, v1 - pad)


# Exact padded UV coordinates matching generate_p5_u2_songen_textures.py (2048x2048)
# Pillow py=0..2048 (top->bottom) -> Blender v=1.0..0.0
UV_CLU = {
    # Row 0 (py 0..512 -> v 0.75..1.00)
    "CREAM_GRANITE":           uv_pad(0.00, 0.75, 0.25, 1.00),
    "GREY_ASHLAR_PODIUM":      uv_pad(0.25, 0.75, 0.50, 1.00),
    "JIAGENG_ROOF_TILE":       uv_pad(0.50, 0.75, 0.75, 1.00),
    "MAROON_RED_BRICK":        uv_pad(0.75, 0.75, 1.00, 1.00),
    # Row 1 (py 512..1024 -> v 0.50..0.75)
    "TEAL_CURTAIN_GLASS":      uv_pad(0.00, 0.50, 0.25, 0.75),
    "MINT_CANOPY_GLASS":       uv_pad(0.25, 0.50, 0.50, 0.75),
    "WHITE_TRIM_CORNICE":      uv_pad(0.50, 0.50, 0.75, 0.75),
    "PLAZA_GRANITE_GRID":      uv_pad(0.75, 0.50, 1.00, 0.75),
    # Row 2 (py 1024..1536 -> v 0.25..0.50)
    "SHADED_COLONNADE":        uv_pad(0.00, 0.25, 0.25, 0.50),
    "GRANITE_STEPS":           uv_pad(0.25, 0.25, 0.50, 0.50),
    "SHRUB_HEDGE":             uv_pad(0.50, 0.25, 0.75, 0.50),
    "METAL_SILVER":            uv_pad(0.75, 0.25, 0.875, 0.50, 0.005),
    "FLAG_CRIMSON":            uv_pad(0.875, 0.25, 1.00, 0.50, 0.004),
    # Row 3 Top (py 1536..1792 -> v 0.125..0.25)
    "PLAQUE_SONGEN_GOLD":      uv_pad(0.00, 0.125, 0.25, 0.25, 0.003),
    "PLAQUE_SONGEN_BILINGUAL": uv_pad(0.25, 0.125, 0.50, 0.25, 0.003),
    "PLAQUE_BAOXIN":           uv_pad(0.50, 0.125, 0.75, 0.25, 0.003),
    "PLAQUE_CHENGFENG":        uv_pad(0.75, 0.125, 1.00, 0.25, 0.003),
    # Row 3 Bottom (py 1792..2048 -> v 0.00..0.125)
    "PLAQUE_ZUYING":           uv_pad(0.00, 0.00, 0.25, 0.125, 0.003),
    "PLAQUE_ZHONGMINGXUAN":    uv_pad(0.25, 0.00, 0.50, 0.125, 0.003),
    "STONE_PLANTER_GRANITE":   uv_pad(0.50, 0.00, 0.75, 0.125, 0.005),
    "DARK_ROOF_MEMBRANE":      uv_pad(0.75, 0.00, 1.00, 0.125, 0.005),
}

UV_LAKE = {
    "SLATE_BASIN_FLOOR":       uv_pad(0.00, 0.75, 0.50, 1.00),
    "SEAWALL_GRANITE":         uv_pad(0.50, 0.75, 1.00, 1.00),
    "VIEWING_DECK_MEDALLION":  uv_pad(0.00, 0.25, 0.50, 0.75, 0.002),
    "WATERFRONT_GRANITE_TILE": uv_pad(0.50, 0.50, 1.00, 0.75),
    "LAKESIDE_BOULDER":        uv_pad(0.50, 0.25, 1.00, 0.50),
    "PENINSULA_LAWN":          uv_pad(0.00, 0.00, 0.375, 0.25),
    "PENINSULA_HEDGE_SHRUB":   uv_pad(0.375, 0.00, 0.6875, 0.25),
    "WOOD_BRIDGE":             uv_pad(0.6875, 0.00, 0.875, 0.25, 0.004),
    "BLACK_SWAN":              uv_pad(0.875, 0.00, 0.957, 0.25, 0.003),
    "SWAN_BEAK_RED":           uv_pad(0.957, 0.00, 1.00, 0.25, 0.002),
}


# ==============================================================================
# 2D GEOMETRY & XMUCampusBase CLEARANCE GUARD
# ==============================================================================

def to_blender_poly(poly_cs2: list[list[float]]) -> list[tuple[float, float]]:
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


def pt_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def convex_hull_2d(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    spts = sorted(set(pts))
    lower = []
    for p in spts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(spts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def dist_pt_to_seg(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / max(l2, 1e-12)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def dist_pt_to_poly_edges(px: float, py: float, poly: list[tuple[float, float]]) -> float:
    n = len(poly)
    return min(dist_pt_to_seg(px, py, poly[i][0], poly[i][1], poly[(i + 1) % n][0], poly[(i + 1) % n][1]) for i in range(n))


class CampusBaseGuard:
    """Loads XMUCampusBase.fbx into a BVHTree to guarantee 0.00m road/walkway overlap."""
    def __init__(self, fbx_path: Path):
        bpy.ops.import_scene.fbx(filepath=str(fbx_path))
        objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        assert len(objs) >= 1, "Failed to import XMUCampusBase.fbx!"
        self.obj = objs[0]
        bpy.context.view_layer.objects.active = self.obj
        self.obj.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        self.bvh = BVHTree.FromObject(self.obj, bpy.context.evaluated_depsgraph_get())
        print(f"[GUARD] Loaded XMUCampusBase BVH ({len(self.obj.data.polygons)} faces)")

    def hit_z(self, x: float, y: float) -> float | None:
        loc, _, _, _ = self.bvh.ray_cast((x, y, 5.0), (0.0, 0.0, -1.0), 10.0)
        if loc is not None and loc.z > 0.05:
            return float(loc.z)
        return None

    def point_is_clear(self, x: float, y: float, margin: float = 1.2) -> bool:
        if self.hit_z(x, y) is not None:
            return False
        if margin > 0.0:
            for ang_deg in range(0, 360, 45):
                r = math.radians(ang_deg)
                if self.hit_z(x + math.cos(r) * margin, y + math.sin(r) * margin) is not None:
                    return False
        return True

    def poly_is_clear(self, poly: list[tuple[float, float]], margin: float = 1.0, step: float = 2.0) -> bool:
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        if not self.point_is_clear(cx, cy, margin=margin):
            return False
        for px, py in poly:
            if not self.point_is_clear(px, py, margin=margin):
                return False
        # Sample along perimeter edges
        n = len(poly)
        for i in range(n):
            ax, ay = poly[i]
            bx, by = poly[(i + 1) % n]
            elen = math.hypot(bx - ax, by - ay)
            segs = max(1, int(math.ceil(elen / step)))
            for s in range(1, segs):
                t = s / segs
                if not self.point_is_clear(ax + (bx - ax) * t, ay + (by - ay) * t, margin=margin):
                    return False
        # Sample interior grid
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        gx = x0 + step * 0.5
        while gx < x1:
            gy = y0 + step * 0.5
            while gy < y1:
                if pt_in_poly(gx, gy, poly):
                    if not self.point_is_clear(gx, gy, margin=margin * 0.6):
                        return False
                gy += step
            gx += step
        return True

    def count_mesh_overlaps(self, bm: bmesh.types.BMesh, z_max_check: float = 1.8) -> int:
        """Count ground-level face centroids of `bm` overlapping XMUCampusBase.fbx."""
        hits = 0
        for f in bm.faces:
            c = f.calc_center_median()
            if c.z <= z_max_check and abs(f.normal.z) > 0.6:
                if self.hit_z(c.x, c.y) is not None:
                    hits += 1
        return hits

    def cleanup(self):
        me = self.obj.data
        bpy.data.objects.remove(self.obj, do_unlink=True)
        bpy.data.meshes.remove(me)


# ==============================================================================
# LOCAL FRAME & MANIFOLD BMESH PRIMITIVES
# ==============================================================================

class LocalFrame:
    """Right-handed local building coordinate frame on the XY ground plane."""
    def __init__(self, cx: float, cy: float, theta_rad: float):
        self.cx = cx
        self.cy = cy
        self.theta = theta_rad
        self.ct = math.cos(theta_rad)
        self.st = math.sin(theta_rad)

    def pt(self, lx: float, ly: float, lz: float = 0.0) -> tuple[float, float, float]:
        wx = self.cx + lx * self.ct - ly * self.st
        wy = self.cy + lx * self.st + ly * self.ct
        return (wx, wy, lz)

    def xy(self, lx: float, ly: float) -> tuple[float, float]:
        return (self.cx + lx * self.ct - ly * self.st, self.cy + lx * self.st + ly * self.ct)


def fit_building_frame(item: dict) -> tuple[LocalFrame, float, float]:
    """
    Fit an exact local frame to a blueprint building polygon:
      +lx = ESE (facing Furong Lake!), -lx = WNW (rear/west plaza)
      +ly = NNE (north along 5-hall spine), -ly = SSW (south along 5-hall spine)
    Returns (frame, exact_L_ew, exact_W_ns) strictly inside the blueprint footprint!
    """
    pts = to_blender_poly(item["poly_cs2"])
    theta = -math.radians(float(item["rot_y_deg"]))
    ct, st = math.cos(theta), math.sin(theta)
    # Project polygon corners onto rotated axes to find true tight center & extents
    pxs = [x * ct + y * st for x, y in pts]
    pys = [-x * st + y * ct for x, y in pts]
    lx_mid = 0.5 * (min(pxs) + max(pxs))
    ly_mid = 0.5 * (min(pys) + max(pys))
    cx = lx_mid * ct - ly_mid * st
    cy = lx_mid * st + ly_mid * ct
    L_ew = max(pxs) - min(pxs)
    W_ns = max(pys) - min(pys)
    # Keep 0.25m inset margin if polygon is slightly chamfered so footprint never bleeds out
    return LocalFrame(cx, cy, theta), L_ew - 0.15, W_ns - 0.15


def set_face_uv(face, uv_layer, uv_coords: list[tuple[float, float]]):
    for loop, uv in zip(face.loops, uv_coords):
        loop[uv_layer].uv = uv


def add_quad_3d(bm, uv_layer, p0, p1, p2, p3, uv_rect: tuple[float, float, float, float] | None = None,
                flip_uv_u: bool = False):
    """Create a single-sided CCW quad (p0->p1->p2->p3) with optional padded UV rect."""
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    v3 = bm.verts.new(p3)
    try:
        f = bm.faces.new((v0, v1, v2, v3))
    except ValueError:
        return None
    if uv_layer is not None and uv_rect is not None:
        u0, v0_, u1, v1_ = uv_rect
        if flip_uv_u:
            u0, u1 = u1, u0
        set_face_uv(f, uv_layer, [(u0, v0_), (u1, v0_), (u1, v1_), (u0, v1_)])
    return f


def add_tri_3d(bm, uv_layer, p0, p1, p2, uv_rect: tuple[float, float, float, float] | None = None):
    v0 = bm.verts.new(p0)
    v1 = bm.verts.new(p1)
    v2 = bm.verts.new(p2)
    try:
        f = bm.faces.new((v0, v1, v2))
    except ValueError:
        return None
    if uv_layer is not None and uv_rect is not None:
        u0, v0_, u1, v1_ = uv_rect
        set_face_uv(f, uv_layer, [(u0, v0_), (u1, v0_), (0.5 * (u0 + u1), v1_)])
    return f


def add_wall_quad(bm, uv_layer, p0_xy, p1_xy, z0: float, z1: float,
                  uv_rect: tuple[float, float, float, float] | None = None):
    """
    Vertical wall from p0_xy to p1_xy (z0..z1) whose outward normal points to the RIGHT
    of (p0 -> p1), matching CCW polygon perimeter winding!
    Standing OUTSIDE facing the wall: p0 is LEFT, p1 is RIGHT, z0 is BOTTOM, z1 is TOP.
    So text/plaques map LEFT-to-RIGHT, RIGHT-SIDE-UP with ZERO mirroring!
    """
    return add_quad_3d(
        bm, uv_layer,
        (p0_xy[0], p0_xy[1], z0),
        (p1_xy[0], p1_xy[1], z0),
        (p1_xy[0], p1_xy[1], z1),
        (p0_xy[0], p0_xy[1], z1),
        uv_rect=uv_rect,
    )


def add_local_box(
    bm, uv_layer, fr: LocalFrame,
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    uv_side, uv_top=None, uv_bot=None,
    cap_top: bool = True, cap_bot: bool = False,
    sides: tuple[bool, bool, bool, bool] = (True, True, True, True),  # (East +x, North +y, West -x, South -y)
):
    """
    Outward-facing rectangular box in LocalFrame.
    `cap_bot` defaults to False (and is strictly suppressed whenever z0 < 0.12m) to obey Anti-Z-Fighting!
    """
    if uv_top is None:
        uv_top = uv_side
    if uv_bot is None:
        uv_bot = uv_side
    p_sw = fr.xy(x0, y0)
    p_se = fr.xy(x1, y0)
    p_ne = fr.xy(x1, y1)
    p_nw = fr.xy(x0, y1)

    if sides[0]:  # East (+x): se -> ne
        add_wall_quad(bm, uv_layer, p_se, p_ne, z0, z1, uv_side)
    if sides[1]:  # North (+y): ne -> nw
        add_wall_quad(bm, uv_layer, p_ne, p_nw, z0, z1, uv_side)
    if sides[2]:  # West (-x): nw -> sw
        add_wall_quad(bm, uv_layer, p_nw, p_sw, z0, z1, uv_side)
    if sides[3]:  # South (-y): sw -> se
        add_wall_quad(bm, uv_layer, p_sw, p_se, z0, z1, uv_side)
    if cap_top and z1 >= 0.10:
        add_quad_3d(
            bm, uv_layer,
            (p_sw[0], p_sw[1], z1), (p_se[0], p_se[1], z1),
            (p_ne[0], p_ne[1], z1), (p_nw[0], p_nw[1], z1),
            uv_top,
        )
    if cap_bot and z0 >= 0.15:
        # Downward normal (-Z): reverse winding!
        add_quad_3d(
            bm, uv_layer,
            (p_sw[0], p_sw[1], z0), (p_nw[0], p_nw[1], z0),
            (p_ne[0], p_ne[1], z0), (p_se[0], p_se[1], z0),
            uv_bot,
        )


def add_local_face_quad(bm, uv_layer, fr: LocalFrame, face_dir: str,
                        coord_n: float, t0: float, t1: float, z0: float, z1: float, uv_rect):
    """
    Place a crisp outward-facing vertical quad on one of the 4 cardinal local faces:
      face_dir == 'E' (+x): runs from ly=t0 (south/left) to ly=t1 (north/right) at lx=coord_n
      face_dir == 'W' (-x): runs from ly=t1 (north/left) to ly=t0 (south/right) at lx=coord_n
      face_dir == 'N' (+y): runs from lx=t1 (east/left) to lx=t0 (west/right) at ly=coord_n
      face_dir == 'S' (-y): runs from lx=t0 (west/left) to lx=t1 (east/right) at ly=coord_n
    Note: t0 < t1 always, and the helper maps viewer-LEFT -> viewer-RIGHT automatically!
    """
    if face_dir == "E":
        p0, p1 = fr.xy(coord_n, t0), fr.xy(coord_n, t1)
    elif face_dir == "W":
        p0, p1 = fr.xy(coord_n, t1), fr.xy(coord_n, t0)
    elif face_dir == "N":
        p0, p1 = fr.xy(t1, coord_n), fr.xy(t0, coord_n)
    elif face_dir == "S":
        p0, p1 = fr.xy(t0, coord_n), fr.xy(t1, coord_n)
    else:
        raise ValueError(face_dir)
    return add_wall_quad(bm, uv_layer, p0, p1, z0, z1, uv_rect)


def add_arch_spandrel_and_glass(
    bm, uv_layer, bmw, uvw, fr: LocalFrame, face_dir: str,
    coord_n: float, t_center: float, half_w: float,
    z_base: float, z_spring: float, arch_rise: float, z_top: float,
    uv_wall, uv_trim, uv_glass, segs: int = 8, emit_win: bool = True,
    recess_m: float = 0.28, trim_thick: float = 0.24,
    radial_mullions: bool = False,
):
    """
    Build a crisp, strictly OUTWARD-FACING arched window / colonnade opening on any cardinal face:
      - Recessed dark-teal glass / shadow backing inside the arch (plus _Win quads if emit_win)
      - Optional radial white mullions inside the semicircular arch fan (cathedral/gable arches!)
      - Projecting curved white stone architrave rim along the semicircular/segmental arch
      - Solid spandrel quads closing cleanly between the arch curve and z_top!
    NOTE: Places spandrel at `coord_n`, architrave at `coord_n + out_sign*0.12`, and glass at
    `coord_n - out_sign*recess_m`. Callers mounting over a solid wall box should set
    `coord_n = wall_face + out_sign*(recess_m + 0.04)` so the glass sits cleanly IN FRONT of the wall!
    """
    out_sign = 1.0 if face_dir in ("E", "N") else -1.0
    c_glass = coord_n - out_sign * recess_m
    c_trim_out = coord_n + out_sign * 0.12

    def fpt(c_val, t_val, z_val):
        if face_dir in ("E", "W"):
            return fr.pt(c_val, t_val, z_val)
        else:
            return fr.pt(t_val, c_val, z_val)

    # Order t along viewer-LEFT -> viewer-RIGHT (guarantees outward normal & non-mirrored UVs!)
    if face_dir in ("E", "S"):
        t_left, t_right = t_center - half_w, t_center + half_w
    else:
        t_left, t_right = t_center + half_w, t_center - half_w

    # 1. Recessed rectangular lower glass (below arch springline)
    if z_spring > z_base + 0.05:
        add_local_face_quad(bm, uv_layer, fr, face_dir, c_glass,
                            t_center - half_w, t_center + half_w, z_base, z_spring, uv_glass)
        if emit_win and bmw is not None:
            add_local_face_quad(bmw, uvw, fr, face_dir, c_glass + out_sign * 0.03,
                                t_center - half_w + 0.14, t_center + half_w - 0.14,
                                z_base + 0.10, z_spring - 0.04, None)

    # Generate arch points strictly from viewer-LEFT (k=0, ang=0, cos=+1 -> frac=0)
    # to viewer-RIGHT (k=segs, ang=pi, cos=-1 -> frac=1)!
    arch_inner = []
    arch_outer = []
    for k in range(segs + 1):
        ang = math.pi * (k / segs)
        frac = 0.5 * (1.0 - math.cos(ang))  # 0.0 at LEFT -> 1.0 at RIGHT!
        t_k = t_left + (t_right - t_left) * frac
        z_k = z_spring + math.sin(ang) * arch_rise
        arch_inner.append((t_k, z_k))

        # Outer architrave rim offset radially outward (clamped cleanly inside half_w + trim_thick)
        frac_o = 0.5 - 0.5 * math.cos(ang) * (1.0 + trim_thick / max(half_w, 0.3))
        t_o = t_left + (t_right - t_left) * frac_o
        z_o = min(z_top - 0.03, z_spring + math.sin(ang) * (arch_rise + trim_thick))
        arch_outer.append((t_o, z_o))

    # 2. Arch fan glass backing (and _Win upper fan) — strictly OUTWARD normal!
    # Winding: center -> left(k) -> right(k+1) has (left - ctr) x (right - ctr) pointing OUTWARD!
    # Verify on E face (+X): ctr=(0,0,0), left=(0,-1,0), right=(0,0,+1):
    # (0,-1,0) x (0,0,+1) = (-1,0,0)... WAIT! Let's check exact cross product:
    # (0,-1,0) x (0,0,+1) = ((-1)*(1) - 0, 0, 0) = (-1, 0, 0) INWARD!
    # Therefore center -> right(k+1) -> left(k): (0,0,+1) x (0,-1,0) = (+1, 0, 0) OUTWARD!!
    p_ctr_g = fpt(c_glass, t_center, z_spring)
    p_ctr_w = fpt(c_glass + out_sign * 0.03, t_center, z_spring)
    for k in range(segs):
        t0, z0_a = arch_inner[k]      # LEFT
        t1, z1_a = arch_inner[k + 1]  # RIGHT
        add_tri_3d(bm, uv_layer, p_ctr_g, fpt(c_glass, t1, z1_a), fpt(c_glass, t0, z0_a), uv_glass)
        if emit_win and bmw is not None:
            add_tri_3d(bmw, uvw, p_ctr_w, fpt(c_glass + out_sign * 0.03, t1, z1_a),
                       fpt(c_glass + out_sign * 0.03, t0, z0_a), None)

        # 3. Architrave curved ring face: p0=(t0,z0_a) LEFT-in -> p1=(t1,z1_a) RIGHT-in -> p2=(to1,zo1) RIGHT-out -> p3=(to0,zo0) LEFT-out
        # Cross (RIGHT-LEFT) x (OUT-IN) = (+Y) x (+Z) = (+X) OUTWARD!!
        to0, zo0 = arch_outer[k]
        to1, zo1 = arch_outer[k + 1]
        add_quad_3d(
            bm, uv_layer,
            fpt(c_trim_out, t0, z0_a), fpt(c_trim_out, t1, z1_a),
            fpt(c_trim_out, to1, zo1), fpt(c_trim_out, to0, zo0),
            uv_trim,
        )
        # Inner reveal soffit bridging c_glass -> c_trim_out (faces downward/inward into the arch opening!)
        # p0=(c_glass, t1, z1_a) -> p1=(c_glass, t0, z0_a) -> p2=(c_trim_out, t0, z0_a) -> p3=(c_trim_out, t1, z1_a)
        # Verify on E face at top of arch: e1=(0,-1,0), e2=(+1,0,0) -> e1 x e2 = (0,0,-1) DOWNWARD into opening!
        add_quad_3d(
            bm, uv_layer,
            fpt(c_glass, t1, z1_a), fpt(c_glass, t0, z0_a),
            fpt(c_trim_out, t0, z0_a), fpt(c_trim_out, t1, z1_a),
            uv_trim,
        )
        # 4. Solid spandrel wall closing cleanly from arch_outer up to z_top!
        # (to0,zo0) LEFT-bot -> (to1,zo1) RIGHT-bot -> (to1,z_top) RIGHT-top -> (to0,z_top) LEFT-top => OUTWARD (+X)!
        if z_top > max(zo0, zo1) + 0.01:
            add_quad_3d(
                bm, uv_layer,
                fpt(coord_n, to0, zo0), fpt(coord_n, to1, zo1),
                fpt(coord_n, to1, z_top), fpt(coord_n, to0, z_top),
                uv_wall,
            )

    # 5. Optional crisp white radial mullions inside grand semicircular cathedral / gable arches!
    if radial_mullions and segs >= 6:
        c_m = c_glass + out_sign * 0.06
        # Horizontal springline transom bar
        add_local_face_quad(bm, uv_layer, fr, face_dir, c_m, t_center - half_w, t_center + half_w, z_spring - 0.12, z_spring + 0.12, uv_trim)
        # Central vertical & 2 diagonal radial spoke ribs
        for spoke_ang in (math.pi * 0.25, math.pi * 0.50, math.pi * 0.75):
            # Build thin ribbon along spoke from center to arch rim
            frac_s = 0.5 * (1.0 - math.cos(spoke_ang))
            t_end = t_left + (t_right - t_left) * frac_s
            z_end = z_spring + math.sin(spoke_ang) * arch_rise
            dt_ = t_end - t_center
            dz_ = z_end - z_spring
            sl = max(1e-4, math.hypot(dt_, dz_))
            # Perpendicular vector in (t, z) plane
            pt_ = -dz_ / sl * 0.09
            pz_ = dt_ / sl * 0.09
            # Ensure outward winding (t_right - t_left determines sign of t)
            if (t_right - t_left) < 0:
                pt_, pz_ = -pt_, -pz_
            add_quad_3d(
                bm, uv_layer,
                fpt(c_m, t_center - pt_, z_spring - pz_),
                fpt(c_m, t_end - pt_, z_end - pz_),
                fpt(c_m, t_end + pt_, z_end + pz_),
                fpt(c_m, t_center + pt_, z_spring + pz_),
                uv_trim,
            )


def add_pyramidal_hip_roof(
    bm, uv_layer, fr: LocalFrame,
    bx0: float, bx1: float, by0: float, by1: float, zb: float,
    tx0: float, tx1: float, ty0: float, ty1: float, zt: float,
    uv_tile, cap_top: bool = True, uv_cap=None
):
    """4-sided flared hipped/pyramidal frustum roof (strictly outward normals)."""
    b_sw, b_se, b_ne, b_nw = fr.pt(bx0, by0, zb), fr.pt(bx1, by0, zb), fr.pt(bx1, by1, zb), fr.pt(bx0, by1, zb)
    t_sw, t_se, t_ne, t_nw = fr.pt(tx0, ty0, zt), fr.pt(tx1, ty0, zt), fr.pt(tx1, ty1, zt), fr.pt(tx0, ty1, zt)
    # East (+x), North (+y), West (-x), South (-y)
    add_quad_3d(bm, uv_layer, b_se, b_ne, t_ne, t_se, uv_tile)
    add_quad_3d(bm, uv_layer, b_ne, b_nw, t_nw, t_ne, uv_tile)
    add_quad_3d(bm, uv_layer, b_nw, b_sw, t_sw, t_nw, uv_tile)
    add_quad_3d(bm, uv_layer, b_sw, b_se, t_se, t_sw, uv_tile)
    if cap_top:
        add_quad_3d(bm, uv_layer, t_sw, t_se, t_ne, t_nw, uv_cap or uv_tile)


def add_pitched_gable_roof(
    bm, uv_layer, fr: LocalFrame,
    x0: float, x1: float, y0: float, y1: float, z_eave: float, z_ridge: float,
    ridge_axis: str, uv_tile, uv_gable=None, close_ends: bool = True
):
    """Double-pitched roof running along 'X' (E-W ridge) or 'Y' (N-S ridge), strictly outward normals."""
    if ridge_axis == "X":
        ym = 0.5 * (y0 + y1)
        p_sw, p_se = fr.pt(x0, y0, z_eave), fr.pt(x1, y0, z_eave)
        p_ne, p_nw = fr.pt(x1, y1, z_eave), fr.pt(x0, y1, z_eave)
        r_w, r_e = fr.pt(x0, ym, z_ridge), fr.pt(x1, ym, z_ridge)
        # South slope (faces -Y/up)
        add_quad_3d(bm, uv_layer, p_sw, p_se, r_e, r_w, uv_tile)
        # North slope (faces +Y/up)
        add_quad_3d(bm, uv_layer, p_ne, p_nw, r_w, r_e, uv_tile)
        if close_ends:
            add_tri_3d(bm, uv_layer, p_se, p_ne, r_e, uv_gable or uv_tile)
            add_tri_3d(bm, uv_layer, p_nw, p_sw, r_w, uv_gable or uv_tile)
    else:
        xm = 0.5 * (x0 + x1)
        p_sw, p_se = fr.pt(x0, y0, z_eave), fr.pt(x1, y0, z_eave)
        p_ne, p_nw = fr.pt(x1, y1, z_eave), fr.pt(x0, y1, z_eave)
        r_s, r_n = fr.pt(xm, y0, z_ridge), fr.pt(xm, y1, z_ridge)
        # East slope (faces +X/up)
        add_quad_3d(bm, uv_layer, p_se, p_ne, r_n, r_s, uv_tile)
        # West slope (faces -X/up)
        add_quad_3d(bm, uv_layer, p_nw, p_sw, r_s, r_n, uv_tile)
        if close_ends:
            add_tri_3d(bm, uv_layer, p_sw, p_se, r_s, uv_gable or uv_tile)
            add_tri_3d(bm, uv_layer, p_ne, p_nw, r_n, uv_gable or uv_tile)


def add_cylinder_vertical(
    bm, uv_layer, cx: float, cy: float, r_bot: float, r_top: float, z0: float, z1: float,
    segs: int, uv_side, uv_top=None, cap_top: bool = True
):
    ring_b = [(cx + r_bot * math.cos(2 * math.pi * i / segs), cy + r_bot * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    ring_t = [(cx + r_top * math.cos(2 * math.pi * i / segs), cy + r_top * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        add_quad_3d(
            bm, uv_layer,
            (ring_b[i][0], ring_b[i][1], z0), (ring_b[j][0], ring_b[j][1], z0),
            (ring_t[j][0], ring_t[j][1], z1), (ring_t[i][0], ring_t[i][1], z1),
            uv_side,
        )
    if cap_top and z1 >= 0.10:
        ctr = bm.verts.new((cx, cy, z1))
        vs = [bm.verts.new((x, y, z1)) for x, y in ring_t]
        u0, v0_, u1, v1_ = uv_top or uv_side
        um, vm = 0.5 * (u0 + u1), 0.5 * (v0_ + v1_)
        ur, vr = 0.48 * (u1 - u0), 0.48 * (v1_ - v0_)
        for i in range(segs):
            j = (i + 1) % segs
            try:
                f = bm.faces.new((ctr, vs[i], vs[j]))
                a0 = 2 * math.pi * i / segs
                a1 = 2 * math.pi * j / segs
                set_face_uv(f, uv_layer, [
                    (um, vm),
                    (um + ur * math.cos(a0), vm + vr * math.sin(a0)),
                    (um + ur * math.cos(a1), vm + vr * math.sin(a1)),
                ])
            except ValueError:
                pass


# ==============================================================================
# ASSET 1 BUILDER: XMUSongenCluster (5 Jiageng Towers + Cloisters + Plaza)
# ==============================================================================

def build_songen_tower(bm, uv_layer, bmw, uvw, item: dict, lod: int):
    """
    b-songen — 颂恩楼 (嘉庚三): Iconic 21-story XMU Flagship Tower (~88.5m total height!).
    Photo-faithful to 01..09 in 01_Songen_Jiageng3/:
      - 3F Scored Grey Granite Podium (Z=0..11.2m)
      - East Monumental Maroon Portal + White Segmental Arch + Pale-Mint Arched Glass Canopy
        + Gilded '頌恩樓' Calligraphy + Bilingual '颂恩楼 / Song'en Building' Sign
      - West Granite Portal + Arched Curtain Wall + Bilingual '颂恩楼 / Song'en Building' Sign
      - 14-Story Cream-White Shaft (Z=11.2..60.2m) with ALL 4 FACES featuring recessed
        arched curtain-wall bays, crisp vertical mullions, central teal glass spine & corner
        pier punch windows + sun hoods!
      - Stepped Crown (Z=60.2..71.2m): 4 Grey-Stone Corner Turrets w/ circular oculus &
        terracotta hipped mini-roofs + 4 Central Semicircular Arched Cathedral Windows!
      - Recessed Glass Observation Gallery (Z=71.2..74.6m) under deep overhanging bracketed eave
      - Steep Flared Terracotta-Orange Pyramidal Roof (Z=74.6..82.8m) + Sweeping White
        Minnan Swallowtail Saddle Ridge (燕尾脊, Z=85.2m) + Central Lightning Spire (Z=88.5m)!
    """
    fr, L_ew, W_ns = fit_building_frame(item)
    hx, hy = L_ew * 0.5, W_ns * 0.5

    # ------------------------------------------------------------------
    # LOD2: Ultra-clean silhouette (<150 faces!)
    # ------------------------------------------------------------------
    if lod == 2:
        add_local_box(bm, uv_layer, fr, -hx, hx, -hy, hy, 0.0, 11.2, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["DARK_ROOF_MEMBRANE"])
        add_local_box(bm, uv_layer, fr, hx - 0.2, hx + 3.0, -8.0, 8.0, 0.0, 9.5, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        sx, sy = hx - 1.2, hy - 0.8
        add_local_box(bm, uv_layer, fr, -sx + 1.4, sx, -sy, sy, 11.2, 60.2, UV_CLU["CREAM_GRANITE"], UV_CLU["DARK_ROOF_MEMBRANE"])
        # Central glass strip hint on 4 sides
        for fdir, cn, hw in [("E", sx + 0.08, 7.6), ("W", -sx + 1.32, 7.6), ("N", sy + 0.08, 7.2), ("S", -sy - 0.08, 7.2)]:
            add_local_face_quad(bm, uv_layer, fr, fdir, cn, -hw, hw, 13.0, 56.5, UV_CLU["TEAL_CURTAIN_GLASS"])
        add_local_box(bm, uv_layer, fr, -sx + 2.6, sx - 1.2, -sy + 1.2, sy - 1.2, 60.2, 71.2, UV_CLU["CREAM_GRANITE"], UV_CLU["DARK_ROOF_MEMBRANE"])
        add_local_box(bm, uv_layer, fr, -9.8, 10.6, -9.2, 9.2, 71.2, 74.6, UV_CLU["TEAL_CURTAIN_GLASS"], UV_CLU["WHITE_TRIM_CORNICE"])
        add_pyramidal_hip_roof(bm, uv_layer, fr, -11.6, 12.4, -11.4, 11.4, 74.4, -4.4, 5.2, -3.4, 3.4, 83.0, UV_CLU["JIAGENG_ROOF_TILE"], True, UV_CLU["WHITE_TRIM_CORNICE"])
        add_local_box(bm, uv_layer, fr, -1.0, 1.8, -6.2, 6.2, 83.0, 84.8, UV_CLU["WHITE_TRIM_CORNICE"])
        add_local_box(bm, uv_layer, fr, 0.2, 0.6, -0.2, 0.2, 84.8, 88.5, UV_CLU["METAL_SILVER"])
        return

    # ------------------------------------------------------------------
    # LOD0 & LOD1 Shared Main Geometry Proportions
    # ------------------------------------------------------------------
    # 1. Ground + 2F/3F Ashlar Granite Podium (Z = 0.0 .. 11.2m)
    add_local_box(bm, uv_layer, fr, -hx, hx, -hy, hy, 0.0, 11.2, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["DARK_ROOF_MEMBRANE"])
    # Podium cornice ledge at Z = 11.2m
    add_local_box(bm, uv_layer, fr, -hx - 0.35, hx + 0.35, -hy - 0.35, hy + 0.35, 10.85, 11.35, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Flanking podium teal windows on East, West, North, South corners
    for wy_c in (-11.6, 11.6):
        add_local_face_quad(bm, uv_layer, fr, "E", hx + 0.06, wy_c - 1.9, wy_c + 1.9, 1.4, 8.6, UV_CLU["TEAL_CURTAIN_GLASS"])
        add_local_face_quad(bm, uv_layer, fr, "W", -hx - 0.06, wy_c - 1.9, wy_c + 1.9, 1.4, 8.6, UV_CLU["TEAL_CURTAIN_GLASS"])
        if lod == 0 and bmw is not None:
            add_local_face_quad(bmw, uvw, fr, "E", hx + 0.09, wy_c - 1.7, wy_c + 1.7, 1.6, 8.4, None)
            add_local_face_quad(bmw, uvw, fr, "W", -hx - 0.09, wy_c - 1.7, wy_c + 1.7, 1.6, 8.4, None)
    for wx_c in (-11.0, -3.5, 4.0, 11.5):
        for fd, cn in [("N", hy + 0.06), ("S", -hy - 0.06)]:
            add_local_face_quad(bm, uv_layer, fr, fd, cn, wx_c - 2.0, wx_c + 2.0, 1.6, 8.2, UV_CLU["TEAL_CURTAIN_GLASS"])
            if lod == 0 and bmw is not None:
                c_w = cn + (0.03 if fd == "N" else -0.03)
                add_local_face_quad(bmw, uvw, fr, fd, c_w, wx_c - 1.8, wx_c + 1.8, 1.8, 8.0, None)

    # 2. East (Lake-Facing) Monumental Maroon Entrance Portal + Mint Arched Canopy (03_正面, 06_细节)
    px0, px1 = hx - 0.2, hx + 3.2
    add_local_box(bm, uv_layer, fr, px0, px1, -8.4, -5.6, 0.0, 9.4, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
    add_local_box(bm, uv_layer, fr, px0, px1, 5.6, 8.4, 0.0, 9.4, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
    # Upper maroon fascia beam across the arch (Z = 7.3..9.4m, open underneath for the grand arch!)
    add_local_box(bm, uv_layer, fr, px0, px1, -8.4, 8.4, 7.3, 9.4, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Crisp white horizontal granite accent bands ONLY on flanking piers (never crossing doorway!) + top cornice!
    for zb in (2.8, 5.1):
        add_local_box(bm, uv_layer, fr, px0, px1 + 0.08, -8.48, -5.54, zb, zb + 0.26, UV_CLU["WHITE_TRIM_CORNICE"])
        add_local_box(bm, uv_layer, fr, px0, px1 + 0.08, 5.54, 8.48, zb, zb + 0.26, UV_CLU["WHITE_TRIM_CORNICE"])
    add_local_box(bm, uv_layer, fr, px0, px1 + 0.12, -8.52, 8.52, 9.05, 9.42, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Broad shallow white granite segmental arch & keystone across portal opening (-5.6 .. +5.6)
    add_arch_spandrel_and_glass(
        bm, uv_layer, bmw, uvw, fr, "E", px1 + 0.02, 0.0, 5.6,
        0.0, 5.2, 1.78, 7.35,
        UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["SHADED_COLONNADE"],
        segs=10 if lod == 0 else 5, emit_win=False, recess_m=2.65, trim_thick=0.38,
    )
    # Keystone block centered cleanly at crown of East arch (strictly below bilingual plaque!)
    add_local_box(bm, uv_layer, fr, px1 - 0.1, px1 + 0.34, -0.45, 0.45, 6.45, 7.45, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Iconic Pale-Mint Arched Glass & Steel Spaceframe Canopy glowing clearly inside the arch (06_细节!)
    n_can = 10 if lod == 0 else 4
    for k in range(n_can):
        a0 = math.pi * (k / n_can)
        a1 = math.pi * ((k + 1) / n_can)
        # a=0 -> -5.45 (South/Left), a=pi -> +5.45 (North/Right)
        y0_c = -5.45 * math.cos(a0)
        z0_c = 5.05 + 1.62 * math.sin(a0)
        y1_c = -5.45 * math.cos(a1)
        z1_c = 5.05 + 1.62 * math.sin(a1)
        # Top curved mint glass canopy surface (upward normal!)
        add_quad_3d(
            bm, uv_layer,
            fr.pt(px0 + 0.35, y0_c, z0_c), fr.pt(px1 + 0.06, y0_c, z0_c),
            fr.pt(px1 + 0.06, y1_c, z1_c), fr.pt(px0 + 0.35, y1_c, z1_c),
            UV_CLU["MINT_CANOPY_GLASS"],
        )
        # Visible underside of mint glass canopy (downward normal!)
        add_quad_3d(
            bm, uv_layer,
            fr.pt(px0 + 0.35, y1_c, z1_c - 0.24), fr.pt(px1 + 0.06, y1_c, z1_c - 0.24),
            fr.pt(px1 + 0.06, y0_c, z0_c - 0.24), fr.pt(px0 + 0.35, y0_c, z0_c - 0.24),
            UV_CLU["MINT_CANOPY_GLASS"],
        )
        # Front curved mint fascia lip + arched mint infill panel matching 06_细节!
        add_quad_3d(
            bm, uv_layer,
            fr.pt(px1 + 0.06, y0_c, z0_c - 0.24), fr.pt(px1 + 0.06, y1_c, z1_c - 0.24),
            fr.pt(px1 + 0.06, y1_c, z1_c), fr.pt(px1 + 0.06, y0_c, z0_c),
            UV_CLU["MINT_CANOPY_GLASS"],
        )
    # Recessed bright mint-green glazed arch tympanum & double-height lobby doors inside East portal!
    add_arch_spandrel_and_glass(
        bm, uv_layer, None, None, fr, "E", px0 + 1.35, 0.0, 5.4,
        3.6, 5.0, 1.60, 6.75,
        UV_CLU["MINT_CANOPY_GLASS"], UV_CLU["MINT_CANOPY_GLASS"], UV_CLU["MINT_CANOPY_GLASS"],
        segs=8 if lod == 0 else 4, emit_win=False, recess_m=0.05, trim_thick=0.14,
    )
    add_local_face_quad(bm, uv_layer, fr, "E", px0 + 0.65, -5.2, 5.2, 0.25, 4.95, UV_CLU["TEAL_CURTAIN_GLASS"])
    if lod == 0 and bmw is not None:
        add_local_face_quad(bmw, uvw, fr, "E", px0 + 0.72, -4.9, 4.9, 0.40, 4.80, None)
    # Twin cylindrical granite columns framing the East entrance arch (06_细节!)
    if lod == 0:
        for cy_col in (-5.5, 5.5):
            wx, wy = fr.xy(px1 - 0.05, cy_col)
            add_cylinder_vertical(bm, uv_layer, wx, wy, 0.42, 0.38, 0.0, 5.1, 10, UV_CLU["GREY_ASHLAR_PODIUM"])

    # 3. West (Rear) Granite Portal + Arched Curtain Wall + Bilingual Sign (04_背面, 05_细节)
    add_local_box(bm, uv_layer, fr, -hx - 1.8, -hx + 0.2, -5.8, -3.5, 0.0, 7.6, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"])
    add_local_box(bm, uv_layer, fr, -hx - 1.8, -hx + 0.2, 3.5, 5.8, 0.0, 7.6, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"])
    add_local_box(bm, uv_layer, fr, -hx - 1.8, -hx + 0.2, -5.8, 5.8, 5.6, 7.6, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    add_local_face_quad(bm, uv_layer, fr, "W", -hx - 0.45, -3.5, 3.5, 0.25, 5.6, UV_CLU["TEAL_CURTAIN_GLASS"])
    add_local_face_quad(bm, uv_layer, fr, "W", -hx - 0.12, -8.2, 8.2, 7.6, 10.6, UV_CLU["TEAL_CURTAIN_GLASS"])
    if lod == 0 and bmw is not None:
        add_local_face_quad(bmw, uvw, fr, "W", -hx - 0.48, -3.3, 3.3, 0.4, 5.4, None)
        add_local_face_quad(bmw, uvw, fr, "W", -hx - 0.15, -8.0, 8.0, 7.8, 10.4, None)
    # Crisp Bilingual Sign "颂恩楼 / Song'en Building" on BOTH East portal transom & West portal lintel!
    add_local_face_quad(bm, uv_layer, fr, "W", -hx - 1.86, -1.65, 1.65, 6.0, 7.55, UV_CLU["PLAQUE_SONGEN_BILINGUAL"])
    add_local_face_quad(bm, uv_layer, fr, "E", px1 + 0.16, -1.65, 1.65, 7.62, 9.02, UV_CLU["PLAQUE_SONGEN_BILINGUAL"])

    # ------------------------------------------------------------------
    # 4. Main 14-Story Recessed Curtain-Wall Tower Shaft (Z = 11.2 .. 60.2m)
    # ------------------------------------------------------------------
    # Slightly inset east-centered square tower core matching 08_卫星俯视!
    tx0, tx1 = -hx + 3.2, hx - 0.6   # ~30.2m E-W
    ty0, ty1 = -hy + 0.5, hy - 0.5   # ~29.1m N-S
    tcx = 0.5 * (tx0 + tx1)
    tcy = 0.5 * (ty0 + ty1)
    sh_z0, sh_z1 = 11.2, 60.2

    # Solid inner recessed core behind all 4 recessed window grids (set inward by 0.80m)
    add_local_box(bm, uv_layer, fr, tx0 + 0.80, tx1 - 0.80, ty0 + 0.80, ty1 - 0.80,
                  sh_z0, sh_z1, UV_CLU["TEAL_CURTAIN_GLASS"], UV_CLU["DARK_ROOF_MEMBRANE"])

    # 4 Bold Cream-White Solid Corner Piers (wrap full shaft height Z=11.2..60.2m)
    pw = 6.2
    corners = [
        (tx1 - pw, tx1, ty0, ty0 + pw),  # SE corner pier
        (tx1 - pw, tx1, ty1 - pw, ty1),  # NE corner pier
        (tx0, tx0 + pw, ty1 - pw, ty1),  # NW corner pier
        (tx0, tx0 + pw, ty0, ty0 + pw),  # SW corner pier
    ]
    for cx0, cx1, cy0, cy1 in corners:
        add_local_box(bm, uv_layer, fr, cx0, cx1, cy0, cy1, sh_z0, sh_z1, UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"])

    # Upper spandrel fascia & shallow segmental arch framing the top of all 4 recessed bays (Z=56.0..60.2m)
    for fdir, cn, half_span, center_t in [
        ("E", tx1, (ty1 - ty0) * 0.5 - pw, tcy),
        ("W", tx0, (ty1 - ty0) * 0.5 - pw, tcy),
        ("N", ty1, (tx1 - tx0) * 0.5 - pw, tcx),
        ("S", ty0, (tx1 - tx0) * 0.5 - pw, tcx),
    ]:
        out_s = 1.0 if fdir in ("E", "N") else -1.0
        # Shallow segmental arch crown over central curtain-wall bay (02_立面!)
        add_arch_spandrel_and_glass(
            bm, uv_layer, bmw, uvw, fr, fdir, cn, center_t, half_span + 0.05,
            55.2, 55.2, 1.85, sh_z1,
            UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["TEAL_CURTAIN_GLASS"],
            segs=8 if lod == 0 else 4, emit_win=(lod == 0), recess_m=0.78, trim_thick=0.30,
        )
        # Vertical keystone block at arch peak
        if fdir in ("E", "W"):
            kx0 = cn - 0.15 if fdir == "E" else cn - 0.25
            add_local_box(bm, uv_layer, fr, kx0, kx0 + 0.40, center_t - 0.45, center_t + 0.45, 56.6, 58.3, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
        else:
            ky0 = cn - 0.15 if fdir == "N" else cn - 0.25
            add_local_box(bm, uv_layer, fr, center_t - 0.45, center_t + 0.45, ky0, ky0 + 0.40, 56.6, 58.3, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

        # Crisp vertical cream-white mullions + horizontal floor spandrels inside the recessed bay!
        c_mull = cn - out_s * 0.35
        # 8 mullions (4 left + 4 right, framing a wider central reflective teal glass spine!)
        mull_offsets = [-0.80, -0.58, -0.36, -0.14, 0.14, 0.36, 0.58, 0.80] if lod == 0 else [-0.65, -0.16, 0.16, 0.65]
        for mo in mull_offsets:
            tm = center_t + mo * half_span
            if fdir in ("E", "W"):
                add_local_box(bm, uv_layer, fr, c_mull - 0.22, c_mull + 0.22, tm - 0.16, tm + 0.16, 13.6, 56.6, UV_CLU["WHITE_TRIM_CORNICE"])
            else:
                add_local_box(bm, uv_layer, fr, tm - 0.16, tm + 0.16, c_mull - 0.22, c_mull + 0.22, 13.6, 56.6, UV_CLU["WHITE_TRIM_CORNICE"])

        # Horizontal floor spandrel bands (13 floors in LOD0, 7 in LOD1)
        n_fl = 13 if lod == 0 else 6
        for fl in range(n_fl):
            zf = 13.8 + fl * ((55.2 - 13.8) / n_fl)
            if fdir in ("E", "W"):
                add_local_box(bm, uv_layer, fr, c_mull - 0.24, c_mull + 0.24,
                              center_t - half_span, center_t + half_span, zf, zf + 0.62, UV_CLU["WHITE_TRIM_CORNICE"])
            else:
                add_local_box(bm, uv_layer, fr, center_t - half_span, center_t + half_span,
                              c_mull - 0.24, c_mull + 0.24, zf, zf + 0.62, UV_CLU["WHITE_TRIM_CORNICE"])
            # Emit native CS2 _Win parallax window panels per floor (LOD0 only)
            if lod == 0 and bmw is not None:
                zf_next = 13.8 + (fl + 1) * ((55.2 - 13.8) / n_fl)
                c_w = cn - out_s * 0.72
                add_local_face_quad(bmw, uvw, fr, fdir, c_w,
                                    center_t - half_span + 0.25, center_t + half_span - 0.25,
                                    zf + 0.68, zf_next - 0.08, None)

        # Corner pier vertical strip of small square punch windows + upper sun-hoods (02_立面!)
        if lod == 0:
            for side_s in (-1.0, 1.0):
                t_pw = center_t + side_s * (half_span + pw * 0.50)
                for fl in range(13):
                    zp = 14.5 + fl * 3.15
                    add_local_face_quad(bm, uv_layer, fr, fdir, cn + out_s * 0.04, t_pw - 0.45, t_pw + 0.45, zp, zp + 1.15, UV_CLU["TEAL_CURTAIN_GLASS"])
                    if bmw is not None and fl % 2 == 0:
                        add_local_face_quad(bmw, uvw, fr, fdir, cn + out_s * 0.07, t_pw - 0.40, t_pw + 0.40, zp + 0.05, zp + 1.10, None)
                    # Upper 4 floors have projecting sculptural white concrete AC/sun-hood brackets!
                    if fl >= 9:
                        if fdir in ("E", "W"):
                            x_h0 = cn if fdir == "E" else cn - 0.52
                            add_local_box(bm, uv_layer, fr, x_h0, x_h0 + 0.52, t_pw - 0.62, t_pw + 0.62, zp - 0.26, zp - 0.02, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
                        else:
                            y_h0 = cn if fdir == "N" else cn - 0.52
                            add_local_box(bm, uv_layer, fr, t_pw - 0.62, t_pw + 0.62, y_h0, y_h0 + 0.52, zp - 0.26, zp - 0.02, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

    # Iconic Gilded Calligraphy "頌恩樓" centered on the white transom right above the East maroon portal (06_细节!)
    add_local_box(bm, uv_layer, fr, tx1 - 0.85, tx1 - 0.05, -4.6, 4.6, 11.35, 13.7, UV_CLU["CREAM_GRANITE"])
    add_local_face_quad(bm, uv_layer, fr, "E", tx1 - 0.01, -3.5, 3.5, 11.55, 13.55, UV_CLU["PLAQUE_SONGEN_GOLD"])

    # Heavy stepped main shaft cornice wrapping all 4 faces at Z = 60.2m
    add_local_box(bm, uv_layer, fr, tx0 - 0.65, tx1 + 0.65, ty0 - 0.65, ty1 + 0.65, 59.8, 60.55, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

    # ------------------------------------------------------------------
    # 5. Stepped Crown: 4 Corner Turrets + 4 Grand Arched Cathedral Galleries (Z = 60.55 .. 71.2m)
    #    Photo-faithful to 07_细节_重檐屋冠与观景廊.jpg & 08_斜视_双面塔冠与转角.jpg!
    # ------------------------------------------------------------------
    # Central recessed crown body (Z=60.55..71.2m)
    cr_x0, cr_x1 = tx0 + 2.2, tx1 - 2.2
    cr_y0, cr_y1 = ty0 + 2.2, ty1 - 2.2
    add_local_box(bm, uv_layer, fr, cr_x0, cr_x1, cr_y0, cr_y1, 60.55, 71.2, UV_CLU["CREAM_GRANITE"], UV_CLU["DARK_ROOF_MEMBRANE"])

    # 4 Corner Stepped Pavilion Turrets w/ Grey-Stone Band, Circular Oculus & Terracotta Mini-Roofs!
    tw = 5.6
    turrets = [
        (tx1 - tw - 0.3, tx1 - 0.3, ty0 + 0.3, ty0 + tw + 0.3),  # SE
        (tx1 - tw - 0.3, tx1 - 0.3, ty1 - tw - 0.3, ty1 - 0.3),  # NE
        (tx0 + 0.3, tx0 + tw + 0.3, ty1 - tw - 0.3, ty1 - 0.3),  # NW
        (tx0 + 0.3, tx0 + tw + 0.3, ty0 + 0.3, ty0 + tw + 0.3),  # SW
    ]
    for ux0, ux1, uy0, uy1 in turrets:
        # Lower grey-stone ashlar turret tier (Z=60.55..65.4m)
        add_local_box(bm, uv_layer, fr, ux0, ux1, uy0, uy1, 60.55, 65.4, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"])
        # Cornice band at Z=65.4m
        add_local_box(bm, uv_layer, fr, ux0 - 0.30, ux1 + 0.30, uy0 - 0.30, uy1 + 0.30, 65.2, 65.7, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
        # Upper stepped clerestory tier (Z=65.7..67.9m) with dark ribbon window band
        add_local_box(bm, uv_layer, fr, ux0 + 0.55, ux1 - 0.55, uy0 + 0.55, uy1 - 0.55, 65.7, 67.9, UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"])
        for fd, cn, t0_, t1_ in [
            ("E", ux1 - 0.51, uy0 + 0.9, uy1 - 0.9), ("W", ux0 + 0.51, uy0 + 0.9, uy1 - 0.9),
            ("N", uy1 - 0.51, ux0 + 0.9, ux1 - 0.9), ("S", uy0 + 0.51, ux0 + 0.9, ux1 - 0.9),
        ]:
            add_local_face_quad(bm, uv_layer, fr, fd, cn, t0_, t1_, 66.2, 67.45, UV_CLU["TEAL_CURTAIN_GLASS"])
        # Terracotta-orange pyramidal mini-roof cap on each corner turret (Z=67.9..70.1m)!
        add_pyramidal_hip_roof(
            bm, uv_layer, fr,
            ux0 + 0.15, ux1 - 0.15, uy0 + 0.15, uy1 - 0.15, 67.9,
            0.5 * (ux0 + ux1) - 0.9, 0.5 * (ux0 + ux1) + 0.9,
            0.5 * (uy0 + uy1) - 0.9, 0.5 * (uy0 + uy1) + 0.9, 70.1,
            UV_CLU["JIAGENG_ROOF_TILE"], True, UV_CLU["WHITE_TRIM_CORNICE"],
        )
        # Circular oculus window detail on outer turret faces (LOD0)
        if lod == 0:
            ucx, ucy = 0.5 * (ux0 + ux1), 0.5 * (uy0 + uy1)
            for fd, cn, tc_o in [
                ("E", ux1 + 0.05, ucy), ("W", ux0 - 0.05, ucy),
                ("N", uy1 + 0.05, ucx), ("S", uy0 - 0.05, ucx),
            ]:
                # Only place on outward-facing turret faces
                if (fd == "E" and ucx < tcx) or (fd == "W" and ucx > tcx):
                    continue
                if (fd == "N" and ucy < tcy) or (fd == "S" and ucy > tcy):
                    continue
                add_local_face_quad(bm, uv_layer, fr, fd, cn, tc_o - 0.72, tc_o + 0.72, 62.6, 64.05, UV_CLU["TEAL_CURTAIN_GLASS"])

    # 4 Grand Semicircular Arched Cathedral Windows centered between the corner turrets (07_细节!)
    # Place coord_n proud of cr_x1/cr_y1 so the recessed teal cathedral glass sits cleanly IN FRONT of the solid crown wall!
    for fdir, cn_wall, tc_c in [("E", cr_x1, tcy), ("W", cr_x0, tcy), ("N", cr_y1, tcx), ("S", cr_y0, tcx)]:
        out_s = 1.0 if fdir in ("E", "N") else -1.0
        cn_sp = cn_wall + out_s * 0.38
        add_arch_spandrel_and_glass(
            bm, uv_layer, bmw, uvw, fr, fdir, cn_sp, tc_c, 3.85,
            61.2, 65.2, 3.85, 70.8,
            UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["TEAL_CURTAIN_GLASS"],
            segs=10 if lod == 0 else 5, emit_win=(lod == 0), recess_m=0.32, trim_thick=0.42,
            radial_mullions=(lod == 0),
        )
        # Flanking side gallery windows + 4 sculptural white bracket dentils on upper parapet (07_细节!)
        for side_s in (-1.0, 1.0):
            ts = tc_c + side_s * 6.0
            add_local_face_quad(bm, uv_layer, fr, fdir, cn_wall + out_s * 0.05, ts - 1.5, ts + 1.5, 64.0, 67.2, UV_CLU["TEAL_CURTAIN_GLASS"])
            if lod == 0:
                for b_i in range(4):
                    tb = tc_c + side_s * (4.7 + b_i * 0.85)
                    if fdir in ("E", "W"):
                        bx0_ = cn_wall if fdir == "E" else cn_wall - 0.42
                        add_local_box(bm, uv_layer, fr, bx0_, bx0_ + 0.42, tb - 0.16, tb + 0.16, 68.5, 69.7, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
                    else:
                        by0_ = cn_wall if fdir == "N" else cn_wall - 0.42
                        add_local_box(bm, uv_layer, fr, tb - 0.16, tb + 0.16, by0_, by0_ + 0.42, 68.5, 69.7, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

    # ------------------------------------------------------------------
    # 6. Recessed Observation Gallery (观景廊, Z = 71.2 .. 74.6m) + Deep Overhanging Double Eave!
    # ------------------------------------------------------------------
    gx0, gx1 = tcx - 9.4, tcx + 9.4
    gy0, gy1 = tcy - 9.0, tcy + 9.0
    add_local_box(bm, uv_layer, fr, gx0, gx1, gy0, gy1, 71.2, 74.6, UV_CLU["TEAL_CURTAIN_GLASS"], UV_CLU["DARK_ROOF_MEMBRANE"])
    if lod == 0 and bmw is not None:
        for fd, cn, t0_, t1_ in [("E", gx1 + 0.04, gy0 + 0.5, gy1 - 0.5), ("W", gx0 - 0.04, gy0 + 0.5, gy1 - 0.5),
                                 ("N", gy1 + 0.04, gx0 + 0.5, gx1 - 0.5), ("S", gy0 - 0.04, gx0 + 0.5, gx1 - 0.5)]:
            add_local_face_quad(bmw, uvw, fr, fd, cn, t0_, t1_, 71.5, 74.2, None)
    # Gallery mullions around observation floor
    if lod == 0:
        for k in range(-3, 4):
            add_local_box(bm, uv_layer, fr, gx1 - 0.1, gx1 + 0.25, tcy + k * 2.5 - 0.18, tcy + k * 2.5 + 0.18, 71.2, 74.6, UV_CLU["WHITE_TRIM_CORNICE"])
            add_local_box(bm, uv_layer, fr, gx0 - 0.25, gx0 + 0.1, tcy + k * 2.5 - 0.18, tcy + k * 2.5 + 0.18, 71.2, 74.6, UV_CLU["WHITE_TRIM_CORNICE"])
            add_local_box(bm, uv_layer, fr, tcx + k * 2.6 - 0.18, tcx + k * 2.6 + 0.18, gy1 - 0.1, gy1 + 0.25, 71.2, 74.6, UV_CLU["WHITE_TRIM_CORNICE"])
            add_local_box(bm, uv_layer, fr, tcx + k * 2.6 - 0.18, tcx + k * 2.6 + 0.18, gy0 - 0.25, gy0 + 0.1, 71.2, 74.6, UV_CLU["WHITE_TRIM_CORNICE"])

    # Deep cantilevered bracketed roof eave soffit (Z = 74.2 .. 75.3m, projecting 2.4m all around!)
    add_local_box(bm, uv_layer, fr, tcx - 10.8, tcx + 10.8, tcy - 10.4, tcy + 10.4, 74.0, 74.65, UV_CLU["SHADED_COLONNADE"], UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    add_local_box(bm, uv_layer, fr, tcx - 12.1, tcx + 12.1, tcy - 11.7, tcy + 11.7, 74.65, 75.35, UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Dougong-inspired sculpted concrete corbel brackets beneath the overhanging observation gallery eave (LOD0, 07_细节!)
    if lod == 0:
        for k in range(-4, 5):
            ty_b = tcy + k * 2.2
            add_local_box(bm, uv_layer, fr, tcx + 10.6, tcx + 11.8, ty_b - 0.22, ty_b + 0.22, 74.15, 74.65, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
            add_local_box(bm, uv_layer, fr, tcx - 11.8, tcx - 10.6, ty_b - 0.22, ty_b + 0.22, 74.15, 74.65, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
            tx_b = tcx + k * 2.3
            add_local_box(bm, uv_layer, fr, tx_b - 0.22, tx_b + 0.22, tcy + 10.2, tcy + 11.4, 74.15, 74.65, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
            add_local_box(bm, uv_layer, fr, tx_b - 0.22, tx_b + 0.22, tcy - 11.4, tcy - 10.2, 74.15, 74.65, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

    # ------------------------------------------------------------------
    # 7. Iconic Steep Two-Tier Flared Terracotta-Orange Jiageng Pyramidal Roof (Z = 75.35 .. 83.2m)
    #    + Sweeping White Minnan Swallowtail Ridge (燕尾脊, Z = 85.4m) + Lightning Spire (Z = 88.5m)!
    # ------------------------------------------------------------------
    # Lower gentler flared skirt (Z=75.35..77.2m) -> Steep upper pyramidal slopes (Z=77.2..83.2m)
    add_pyramidal_hip_roof(
        bm, uv_layer, fr,
        tcx - 12.3, tcx + 12.3, tcy - 11.9, tcy + 11.9, 75.35,
        tcx - 9.8, tcx + 9.8, tcy - 9.4, tcy + 9.4, 77.25,
        UV_CLU["JIAGENG_ROOF_TILE"], cap_top=False,
    )
    add_pyramidal_hip_roof(
        bm, uv_layer, fr,
        tcx - 9.8, tcx + 9.8, tcy - 9.4, tcy + 9.4, 77.25,
        tcx - 4.2, tcx + 4.2, tcy - 3.6, tcy + 3.6, 83.2,
        UV_CLU["JIAGENG_ROOF_TILE"], cap_top=True, uv_cap=UV_CLU["WHITE_TRIM_CORNICE"],
    )
    # Iconic skylight/dormer slit rib on East & West roof slopes (visible in 07_细节!)
    if lod == 0:
        for sx_s in (-1.0, 1.0):
            add_quad_3d(
                bm, uv_layer,
                fr.pt(tcx + sx_s * 7.6, tcy - 0.55, 79.3),
                fr.pt(tcx + sx_s * 7.6, tcy + 0.55, 79.3),
                fr.pt(tcx + sx_s * 5.0, tcy + 0.45, 82.4),
                fr.pt(tcx + sx_s * 5.0, tcy - 0.45, 82.4),
                UV_CLU["WHITE_TRIM_CORNICE"],
                flip_uv_u=(sx_s < 0),
            )

    # White sculptural double-tier Minnan swallowtail saddle crest (燕尾脊, aligned N-S as in 02_立面 & 07_细节!)
    # Flanking minor ridge eaves on East & West shoulders of the top cap
    add_local_box(bm, uv_layer, fr, tcx - 4.8, tcx + 4.8, tcy - 4.1, tcy + 4.1, 83.0, 83.65, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Sweeping concave curved swallowtail ridge spline along Y (N-S, sweeping up from Z=83.6m at center to Z=85.9m at flared tips!)
    n_sw = 10 if lod == 0 else 6
    sw_pts = []
    for k in range(n_sw + 1):
        u = -1.0 + 2.0 * k / n_sw  # -1 (south tip) .. +1 (north tip)
        ly_s = tcy + u * 7.2
        z_bot_s = 83.6 + 1.60 * (u * u) ** 1.35
        z_top_s = z_bot_s + (0.76 - 0.26 * abs(u))
        sw_pts.append((ly_s, z_bot_s, z_top_s))
    hw_sw = 0.50
    for k in range(n_sw):
        y0s, zb0, zt0 = sw_pts[k]
        y1s, zb1, zt1 = sw_pts[k + 1]
        # East face (+x)
        add_quad_3d(bm, uv_layer, fr.pt(tcx + hw_sw, y0s, zb0), fr.pt(tcx + hw_sw, y1s, zb1),
                    fr.pt(tcx + hw_sw, y1s, zt1), fr.pt(tcx + hw_sw, y0s, zt0), UV_CLU["WHITE_TRIM_CORNICE"])
        # West face (-x)
        add_quad_3d(bm, uv_layer, fr.pt(tcx - hw_sw, y1s, zb1), fr.pt(tcx - hw_sw, y0s, zb0),
                    fr.pt(tcx - hw_sw, y0s, zt0), fr.pt(tcx - hw_sw, y1s, zt1), UV_CLU["WHITE_TRIM_CORNICE"])
        # Top curved crest
        add_quad_3d(bm, uv_layer, fr.pt(tcx - hw_sw, y0s, zt0), fr.pt(tcx + hw_sw, y0s, zt0),
                    fr.pt(tcx + hw_sw, y1s, zt1), fr.pt(tcx - hw_sw, y1s, zt1), UV_CLU["WHITE_TRIM_CORNICE"])
        # Underside of overhanging tips
        add_quad_3d(bm, uv_layer, fr.pt(tcx - hw_sw, y1s, zb1), fr.pt(tcx + hw_sw, y1s, zb1),
                    fr.pt(tcx + hw_sw, y0s, zb0), fr.pt(tcx - hw_sw, y0s, zb0), UV_CLU["WHITE_TRIM_CORNICE"])
    # Cap south & north swallowtail tips
    add_quad_3d(bm, uv_layer, fr.pt(tcx - hw_sw, sw_pts[0][0], sw_pts[0][1]), fr.pt(tcx + hw_sw, sw_pts[0][0], sw_pts[0][1]),
                fr.pt(tcx + hw_sw, sw_pts[0][0], sw_pts[0][2]), fr.pt(tcx - hw_sw, sw_pts[0][0], sw_pts[0][2]), UV_CLU["WHITE_TRIM_CORNICE"])
    add_quad_3d(bm, uv_layer, fr.pt(tcx + hw_sw, sw_pts[-1][0], sw_pts[-1][1]), fr.pt(tcx - hw_sw, sw_pts[-1][0], sw_pts[-1][1]),
                fr.pt(tcx - hw_sw, sw_pts[-1][0], sw_pts[-1][2]), fr.pt(tcx + hw_sw, sw_pts[-1][0], sw_pts[-1][2]), UV_CLU["WHITE_TRIM_CORNICE"])

    # Central Slender Silver Lightning Spire (Z = 84.0 .. 88.5m)
    sx_w, sy_w = fr.xy(tcx, tcy)
    add_cylinder_vertical(bm, uv_layer, sx_w, sy_w, 0.24, 0.05, 84.0, 88.5, 8 if lod == 0 else 5, UV_CLU["METAL_SILVER"])


def build_jiageng_wing(bm, uv_layer, bmw, uvw, item: dict, plaque_key: str, lod: int):
    """
    Build one of the 4 iconic 6-story Jiageng Flanking Wings:
      - b-baoxinliying : 保欣丽英楼 (嘉庚一)
      - b-chengfeng    : 成枫楼     (嘉庚二)
      - b-156122783    : 祖营楼     (嘉庚四)
      - b-156122773    : 钟铭选楼   (嘉庚五)
    100% photo-faithful to 02_嘉庚一与二, 03_嘉庚四与五, 04_嘉庚翼楼, 05_嘉庚五, 07_楼群:
      - 2-Story Rusticated Grey Ashlar Granite Podium (Z=0..7.2m) with semicircular arched
        colonnade openings along both long facades & end portals!
      - Floors 3..6 Cream-White Masonry Body (Z=7.2..21.8m) with dark-framed teal windows
        & top-floor (6F) shallow segmental arched windows framed by pilaster corbels!
      - East & West Iconic End Facades: Twin white vertical corner towers + recessed
        maroon-red brick central bay + Gilded Chinese Calligraphy Plaque above 2F arch +
        3 projecting curved/bow-front white balconies + 6F grand semicircular arched window +
        Stepped Minnan Red-Brick Twin-Peak Split Gable (Z=28.4m) with white stone coping!
      - North & South Central Projecting Atrium/Stair Towers: Tall narrow arched vertical
        glass slot + 3 white curved horizontal sun-louvers + Stepped Red-Brick Split Gable!
      - Bright Warm Terracotta-Orange Pitched Tile Roofs intersecting behind the gables!
    """
    fr, L_ew, W_ns = fit_building_frame(item)
    hx, hy = L_ew * 0.5, W_ns * 0.5

    # ------------------------------------------------------------------
    # LOD2: Ultra-clean silhouette (<150 faces per wing!)
    # ------------------------------------------------------------------
    if lod == 2:
        add_local_box(bm, uv_layer, fr, -hx, hx, -hy, hy, 0.0, 7.2, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"])
        add_local_box(bm, uv_layer, fr, -hx, hx, -hy, hy, 7.2, 21.8, UV_CLU["CREAM_GRANITE"], UV_CLU["DARK_ROOF_MEMBRANE"])
        add_pitched_gable_roof(bm, uv_layer, fr, -hx + 1.2, hx - 1.2, -hy + 0.4, hy - 0.4, 21.8, 26.6, "X", UV_CLU["JIAGENG_ROOF_TILE"], UV_CLU["MAROON_RED_BRICK"])
        # End & center stepped maroon split gable silhouettes
        for gx0, gx1 in [(-hx, -hx + 1.4), (hx - 1.4, hx)]:
            add_local_box(bm, uv_layer, fr, gx0, gx1, -hy * 0.55, hy * 0.55, 21.8, 27.6, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        add_local_box(bm, uv_layer, fr, -5.0, 5.0, -hy - 0.9, hy + 0.9, 0.0, 27.2, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        return

    # ------------------------------------------------------------------
    # LOD0 & LOD1 Full Architectural Articulation
    # ------------------------------------------------------------------
    z_pod = 7.2
    z_eave = 21.8
    z_ridge = 26.8

    # 1. Ground + 2F Ashlar Grey Granite Podium (Z = 0.0 .. 7.2m)
    add_local_box(bm, uv_layer, fr, -hx, hx, -hy, hy, 0.0, z_pod, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"])
    # Podium projecting cornice stringcourse
    add_local_box(bm, uv_layer, fr, -hx - 0.30, hx + 0.30, -hy - 0.30, hy + 0.30, z_pod - 0.32, z_pod + 0.16, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

    # 2. Main Upper 4-Story Cream-White Body (Z = 7.2 .. 21.8m, inset slightly inside end piers)
    add_local_box(bm, uv_layer, fr, -hx + 0.25, hx - 0.25, -hy + 0.25, hy - 0.25, z_pod, z_eave, UV_CLU["CREAM_GRANITE"], UV_CLU["DARK_ROOF_MEMBRANE"])
    # Main eave cornice at Z = 21.8m
    add_local_box(bm, uv_layer, fr, -hx - 0.25, hx + 0.25, -hy - 0.35, hy + 0.35, z_eave - 0.35, z_eave + 0.12, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

    # 3. Warm Terracotta-Orange Pitched Tile Roof along E-W spine + Transverse N-S Atrium Roof!
    add_pitched_gable_roof(
        bm, uv_layer, fr,
        -hx + 1.1, hx - 1.1, -hy - 0.25, hy + 0.25,
        z_eave - 0.1, z_ridge, "X",
        UV_CLU["JIAGENG_ROOF_TILE"], UV_CLU["MAROON_RED_BRICK"], close_ends=True,
    )
    add_pitched_gable_roof(
        bm, uv_layer, fr,
        -5.6, 5.6, -hy - 0.85, hy + 0.85,
        z_eave - 0.1, z_ridge - 0.35, "Y",
        UV_CLU["JIAGENG_ROOF_TILE"], UV_CLU["MAROON_RED_BRICK"], close_ends=True,
    )

    # 4. ICONIC EAST & WEST END FACADES (matching 05_嘉庚五_钟铭选楼题字与山墙.png & 02_嘉庚一与二!)
    bay_hw = min(4.2, hy * 0.44)  # Central recessed red-brick balcony/arch bay half-width
    for fdir, ex, sgn in [("E", hx, 1.0), ("W", -hx, -1.0)]:
        # Twin flanking projecting cream-white vertical corner piers (Z=7.2..24.0m)
        px0_ = ex - 2.6 if sgn > 0 else ex
        px1_ = ex + 0.35 if sgn > 0 else ex + 2.6
        for py0_, py1_ in [(-hy - 0.10, -bay_hw), (bay_hw, hy + 0.10)]:
            add_local_box(bm, uv_layer, fr, px0_, px1_, py0_, py1_, z_pod, 24.1, UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"])
            # Pier cap cornice
            add_local_box(bm, uv_layer, fr, px0_ - 0.15, px1_ + 0.15, py0_ - 0.15, py1_ + 0.15, 23.95, 24.30, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
            # Signature narrow vertical slit window near the top of each white corner pier (05_嘉庚五!)
            if lod == 0:
                ym_p = 0.5 * (py0_ + py1_)
                cn_p = (px1_ + 0.04) if sgn > 0 else (px0_ - 0.04)
                add_local_face_quad(bm, uv_layer, fr, fdir, cn_p, ym_p - 0.38, ym_p + 0.38, 20.4, 22.3, UV_CLU["TEAL_CURTAIN_GLASS"])
            # Ground/2F arched granite side window inside podium flank (05_嘉庚五!)
            ym_p = 0.5 * (py0_ + py1_)
            add_local_face_quad(bm, uv_layer, fr, fdir, ex + sgn * 0.05, ym_p - 1.15, ym_p + 1.15, 0.8, 3.6, UV_CLU["TEAL_CURTAIN_GLASS"])
            add_arch_spandrel_and_glass(
                bm, uv_layer, bmw, uvw, fr, fdir, ex + sgn * 0.24, ym_p, 1.15,
                4.2, 5.1, 1.10, 6.7,
                UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["TEAL_CURTAIN_GLASS"],
                segs=6 if lod == 0 else 4, emit_win=False, recess_m=0.18, trim_thick=0.18,
            )

        # Recessed central maroon-red brick facade bay between the twin white piers (Z=7.2..24.5m)
        cx_brick = ex - sgn * 0.22
        add_local_face_quad(bm, uv_layer, fr, fdir, cx_brick, -bay_hw, bay_hw, z_pod, 24.6, UV_CLU["MAROON_RED_BRICK"])

        # Ground & 2F wide arched entry portal + terracotta-brick transom spandrel
        add_local_face_quad(bm, uv_layer, fr, fdir, ex + sgn * 0.04, -bay_hw + 0.3, bay_hw - 0.3, 0.25, 3.8, UV_CLU["SHADED_COLONNADE"])
        add_local_face_quad(bm, uv_layer, fr, fdir, ex + sgn * 0.06, -bay_hw + 0.5, bay_hw - 0.5, 3.8, 5.2, UV_CLU["MAROON_RED_BRICK"])
        add_local_face_quad(bm, uv_layer, fr, fdir, ex + sgn * 0.06, -bay_hw + 0.4, bay_hw - 0.4, 5.2, 6.9, UV_CLU["TEAL_CURTAIN_GLASS"])

        # GILDED CALLIGRAPHY BUILDING PLAQUE centered cleanly above 2F entry arch (Z = 6.85 .. 8.55m, 05_嘉庚五!)
        pl_x0 = ex - 0.15 if sgn > 0 else ex - 0.46
        pl_x1 = ex + 0.46 if sgn > 0 else ex + 0.15
        add_local_box(bm, uv_layer, fr, pl_x0, pl_x1, -bay_hw + 0.15, bay_hw - 0.15, 6.85, 8.55, UV_CLU["CREAM_GRANITE"], cap_bot=True)
        pl_cn = (pl_x1 + 0.04) if sgn > 0 else (pl_x0 - 0.04)
        add_local_face_quad(bm, uv_layer, fr, fdir, pl_cn, -min(3.4, bay_hw - 0.25), min(3.4, bay_hw - 0.25), 6.92, 8.48, UV_CLU[plaque_key])

        # 3 ICONIC WHITE CURVED / BOW-FRONT CANTILEVERED BALCONIES on Floors 3, 4, 5 (02_嘉庚一与二 & 05_嘉庚五!)
        bw_bal = bay_hw - 0.55
        for z_bal in (10.3, 13.7, 17.1):
            # Recessed window gallery directly behind each curved balcony (proud of cx_brick!)
            add_local_face_quad(bm, uv_layer, fr, fdir, cx_brick + sgn * 0.06, -bw_bal, bw_bal, z_bal - 2.1, z_bal - 0.05, UV_CLU["TEAL_CURTAIN_GLASS"])
            if lod == 0 and bmw is not None:
                add_local_face_quad(bmw, uvw, fr, fdir, cx_brick + sgn * 0.10, -bw_bal + 0.2, bw_bal - 0.2, z_bal - 1.95, z_bal - 0.15, None)
            z_b0, z_b1 = z_bal - 0.15, z_bal + 1.05
            if lod == 1:
                bx0_s = cx_brick if sgn > 0 else cx_brick - 1.05
                bx1_s = cx_brick + 1.05 if sgn > 0 else cx_brick
                add_local_box(bm, uv_layer, fr, bx0_s, bx1_s, -bw_bal, bw_bal, z_b0, z_b1, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
            else:
                n_bseg = 6
                b_pts = []
                for k in range(n_bseg + 1):
                    u = -1.0 + 2.0 * k / n_bseg
                    ly_b = u * bw_bal
                    lx_b = cx_brick + sgn * (0.55 + 0.68 * (1.0 - u * u))
                    b_pts.append((lx_b, ly_b))
                pts_ord = b_pts if sgn > 0 else list(reversed(b_pts))
                for k in range(n_bseg):
                    p0_xy = fr.xy(pts_ord[k][0], pts_ord[k][1])
                    p1_xy = fr.xy(pts_ord[k + 1][0], pts_ord[k + 1][1])
                    add_wall_quad(bm, uv_layer, p0_xy, p1_xy, z_b0, z_b1, UV_CLU["WHITE_TRIM_CORNICE"])
                    q0_xy = fr.xy(cx_brick, pts_ord[k][1])
                    q1_xy = fr.xy(cx_brick, pts_ord[k + 1][1])
                    add_quad_3d(bm, uv_layer, (q0_xy[0], q0_xy[1], z_b1), (p0_xy[0], p0_xy[1], z_b1),
                                (p1_xy[0], p1_xy[1], z_b1), (q1_xy[0], q1_xy[1], z_b1), UV_CLU["WHITE_TRIM_CORNICE"])
                    add_quad_3d(bm, uv_layer, (q0_xy[0], q0_xy[1], z_b0), (q1_xy[0], q1_xy[1], z_b0),
                                (p1_xy[0], p1_xy[1], z_b0), (p0_xy[0], p0_xy[1], z_b0), UV_CLU["WHITE_TRIM_CORNICE"])

        # Floor 6: GRAND SEMICIRCULAR ARCHED TEAL-GREEN RADIAL WINDOW (Z = 18.2 .. 23.8m, 05_嘉庚五!)
        # Glass sits cleanly PROUD of cx_brick (`cx_brick + sgn*0.06`), arch spandrel at `cx_brick + sgn*0.34`!
        add_arch_spandrel_and_glass(
            bm, uv_layer, bmw, uvw, fr, fdir, cx_brick + sgn * 0.34, 0.0, bw_bal,
            18.2, 20.4, bw_bal * 0.94, 24.6,
            UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["TEAL_CURTAIN_GLASS"],
            segs=10 if lod == 0 else 4, emit_win=(lod == 0), recess_m=0.26, trim_thick=0.38,
            radial_mullions=(lod == 0),
        )

        # SIGNATURE STEPPED MINNAN RED-BRICK TWIN-PEAK SPLIT GABLE (阶梯式红砖双峰山墙, Z = 24.1 .. 28.6m, 05_嘉庚五!)
        gx0_ = ex - 1.35 if sgn > 0 else ex - 0.05
        gx1_ = ex + 0.05 if sgn > 0 else ex + 1.35
        # Tier 1 base step (Z=24.1..25.7m, spans full bay_hw + 1.1m)
        add_local_box(bm, uv_layer, fr, gx0_, gx1_, -(bay_hw + 1.15), bay_hw + 1.15, 24.1, 25.65, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        # Tier 2 middle step (Z=25.65..26.95m)
        add_local_box(bm, uv_layer, fr, gx0_, gx1_, -(bay_hw + 0.15), bay_hw + 0.15, 25.65, 26.95, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        # Tier 3 Twin-Peak Split Towers (distinctive central cleft/notch at y in [-0.55..+0.55], Z=26.95..28.6m!)
        for ty0_, ty1_ in [(-(bay_hw - 0.55), -0.55), (0.55, bay_hw - 0.55)]:
            add_local_box(bm, uv_layer, fr, gx0_, gx1_, ty0_, ty1_, 26.95, 28.55, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
            add_local_box(bm, uv_layer, fr, gx0_ - 0.12, gx1_ + 0.12, ty0_ - 0.12, ty1_ + 0.12, 28.45, 28.72, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
        # Central white vertical keystone inset inside the cleft
        add_local_box(bm, uv_layer, fr, gx0_ + 0.1, gx1_ - 0.1, -0.55, 0.55, 25.4, 27.25, UV_CLU["WHITE_TRIM_CORNICE"])

    # 5. LONG FACADES (North & South, ~55m long, matching 03_嘉庚四与五, 04_嘉庚翼楼, 07_楼群!)
    for fdir, ey, sgn in [("N", hy, 1.0), ("S", -hy, -1.0)]:
        # A. Central Projecting Atrium / Stair Tower (x in [-5.8..+5.8], projecting +1.35m outward!)
        ay0 = ey - 0.25 if sgn > 0 else ey - 1.35
        ay1 = ey + 1.35 if sgn > 0 else ey + 0.25
        # Flanking white stair tower piers (x in [-5.8..-2.2] and [+2.2..+5.8])
        for ax0, ax1 in [(-5.8, -2.2), (2.2, 5.8)]:
            add_local_box(bm, uv_layer, fr, ax0, ax1, ay0, ay1, 0.0, 7.2, UV_CLU["GREY_ASHLAR_PODIUM"])
            add_local_box(bm, uv_layer, fr, ax0, ax1, ay0, ay1, 7.2, 24.4, UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"])
            # Paired staircase windows on flanking white piers
            if lod == 0:
                axm = 0.5 * (ax0 + ax1)
                cn_a = (ay1 + 0.04) if sgn > 0 else (ay0 - 0.04)
                for zw in (9.0, 12.6, 16.2, 19.8):
                    add_local_face_quad(bm, uv_layer, fr, fdir, cn_a, axm - 0.95, axm + 0.95, zw, zw + 2.0, UV_CLU["TEAL_CURTAIN_GLASS"])
        # Central maroon-red brick vertical atrium bay + soaring arched vertical teal glass slot!
        # Keep maroon box recessed by 0.42m from outer atrium face so glass sits cleanly proud of brick!
        by_b0 = (ey - 0.25) if sgn > 0 else (ey - 0.92)
        by_b1 = (ey + 0.92) if sgn > 0 else (ey + 0.25)
        add_local_box(bm, uv_layer, fr, -2.35, 2.35, by_b0, by_b1, 0.0, 24.8, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        cn_atr = (ey + 1.24) if sgn > 0 else (ey - 1.24)
        add_arch_spandrel_and_glass(
            bm, uv_layer, bmw, uvw, fr, fdir, cn_atr, 0.0, 1.55,
            2.4, 18.6, 1.65, 24.5,
            UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["TEAL_CURTAIN_GLASS"],
            segs=8 if lod == 0 else 4, emit_win=(lod == 0), recess_m=0.26, trim_thick=0.32,
        )
        # Signature 3 sculptural curved white horizontal sun-louvers above the atrium arch (04_嘉庚翼楼!)
        if lod == 0:
            for zl in (21.0, 21.8, 22.6):
                ly0_ = (ay1 - 0.2) if sgn > 0 else (ay0 - 0.35)
                ly1_ = (ay1 + 0.35) if sgn > 0 else (ay0 + 0.2)
                add_local_box(bm, uv_layer, fr, -1.65, 1.65, ly0_, ly1_, zl, zl + 0.26, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
        # Central Atrium Stepped Twin-Peak Red-Brick Split Gable (Z = 24.4 .. 28.2m!)
        gy0_a = ey - 0.10 if sgn > 0 else ey - 1.35
        gy1_a = ey + 1.35 if sgn > 0 else ey + 0.10
        add_local_box(bm, uv_layer, fr, -4.4, 4.4, gy0_a, gy1_a, 24.4, 26.2, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
        for tx0_, tx1_ in [(-3.4, -0.45), (0.45, 3.4)]:
            add_local_box(bm, uv_layer, fr, tx0_, tx1_, gy0_a, gy1_a, 26.2, 28.05, UV_CLU["MAROON_RED_BRICK"], UV_CLU["WHITE_TRIM_CORNICE"])
            add_local_box(bm, uv_layer, fr, tx0_ - 0.10, tx1_ + 0.10, gy0_a - 0.10, gy1_a + 0.10, 27.95, 28.20, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)

        # B. Rhythmic Wing Bays Left & Right of the Central Atrium (4 bays each side = 8 bays per long wall!)
        wing_span = hx - 2.6 - 6.2
        n_bays = 4 if lod == 0 else 2
        bay_step = wing_span / n_bays
        for side_x in (-1.0, 1.0):
            for bi in range(n_bays):
                bx_c = side_x * (6.2 + (bi + 0.5) * bay_step)
                bw_w = bay_step * (0.34 if lod == 0 else 0.36)
                if lod == 0:
                    # Ground/2F Arched Granite Colonnade Opening (mounted cleanly proud of podium face ey!)
                    add_arch_spandrel_and_glass(
                        bm, uv_layer, bmw, uvw, fr, fdir, ey + sgn * 0.28, bx_c, bw_w,
                        0.35, 4.2, bw_w * 0.90, 6.8,
                        UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["SHADED_COLONNADE"],
                        segs=6, emit_win=False, recess_m=0.22, trim_thick=0.16,
                    )
                    # Floors 3, 4, 5 Crisp Dark-Framed Rectangular Windows (+ _Win in LOD0!)
                    for z_win in (8.8, 12.1, 15.4):
                        add_local_face_quad(bm, uv_layer, fr, fdir, ey + sgn * 0.04, bx_c - bw_w, bx_c + bw_w, z_win, z_win + 2.05, UV_CLU["TEAL_CURTAIN_GLASS"])
                        if bmw is not None:
                            add_local_face_quad(bmw, uvw, fr, fdir, ey + sgn * 0.07, bx_c - bw_w + 0.12, bx_c + bw_w - 0.12, z_win + 0.12, z_win + 1.92, None)
                    # Floor 6 Iconic Shallow Segmental-Arched Window + Corbel Pilasters (mounted proud of upper wall!)
                    add_arch_spandrel_and_glass(
                        bm, uv_layer, bmw, uvw, fr, fdir, ey + sgn * 0.20, bx_c, bw_w * 1.08,
                        18.4, 19.6, 0.85, 21.4,
                        UV_CLU["CREAM_GRANITE"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["TEAL_CURTAIN_GLASS"],
                        segs=5, emit_win=True, recess_m=0.15, trim_thick=0.15,
                    )
                    # Sculptural vertical white corbel pier between 6F arched windows (LOD0)
                    px_corb = side_x * (6.2 + bi * bay_step)
                    cy0_ = ey if sgn > 0 else ey - 0.36
                    cy1_ = ey + 0.36 if sgn > 0 else ey
                    add_local_box(bm, uv_layer, fr, px_corb - 0.24, px_corb + 0.24, cy0_, cy1_, 18.2, 21.6, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
                else:
                    # LOD1: crisp simplified window bands & colonnade strips (keeps LOD1 < 35% of LOD0!)
                    add_local_face_quad(bm, uv_layer, fr, fdir, ey + sgn * 0.04, bx_c - bw_w, bx_c + bw_w, 0.4, 5.4, UV_CLU["SHADED_COLONNADE"])
                    for z_win in (9.0, 13.8, 18.4):
                        add_local_face_quad(bm, uv_layer, fr, fdir, ey + sgn * 0.04, bx_c - bw_w, bx_c + bw_w, z_win, z_win + 2.1, UV_CLU["TEAL_CURTAIN_GLASS"])


def add_arched_cloister_span(
    bm, uv_layer, guard: CampusBaseGuard,
    p_start: tuple[float, float], p_end: tuple[float, float],
    width_m: float, lod: int
):
    """
    Build a continuous single-story Jiageng arched stone cloister (红瓦白拱连廊)
    connecting two buildings along p_start -> p_end (matching 03_正面 & 06_楼群_拱廊与柱头细节.jpg!):
      - Raised granite floor walk at Z = 0.220m (skirted to Z = 0.000m)
      - Scored grey granite square columns w/ molded capitals
      - Crisp white plaster arched spandrel arcade on both East & West faces
      - Warm terracotta-orange double-pitched corrugated tile roof (Z = 4.7 .. 6.2m)
    Strictly verified clear of XMUCampusBase.fbx!
    """
    dx, dy = p_end[0] - p_start[0], p_end[1] - p_start[1]
    span_len = math.hypot(dx, dy)
    if span_len < 4.0:
        return
    ang = math.atan2(dy, dx)
    # Local frame: +ly runs along p_start -> p_end, +lx points to the RIGHT (East!)
    fr = LocalFrame(0.5 * (p_start[0] + p_end[0]), 0.5 * (p_start[1] + p_end[1]), ang - math.pi * 0.5)
    hw = width_m * 0.5
    hl = span_len * 0.5

    # Check clearance against XMUCampusBase.fbx!
    foot_poly = [fr.xy(-hw, -hl), fr.xy(hw, -hl), fr.xy(hw, hl), fr.xy(-hw, hl)]
    if not guard.poly_is_clear(foot_poly, margin=1.0):
        print(f"  [CLOISTER SKIPPED] Span {p_start}->{p_end} too close to XMUCampusBase road")
        return

    if lod == 2:
        add_local_box(bm, uv_layer, fr, -hw, hw, -hl, hl, 0.0, 4.7, UV_CLU["WHITE_TRIM_CORNICE"])
        add_pitched_gable_roof(bm, uv_layer, fr, -hw - 0.35, hw + 0.35, -hl, hl, 4.65, 6.15, "Y", UV_CLU["JIAGENG_ROOF_TILE"], UV_CLU["WHITE_TRIM_CORNICE"])
        return

    # Raised granite walkway deck (Z = 0.0 .. 0.45m, open bottom!)
    add_local_box(bm, uv_layer, fr, -hw - 0.15, hw + 0.15, -hl, hl, 0.0, 0.45, UV_CLU["GREY_ASHLAR_PODIUM"], UV_CLU["PLAZA_GRANITE_GRID"])

    # Rhythmic granite piers + semicircular white plaster arches along BOTH sides (+x East & -x West)
    n_bays = max(3, int(round(span_len / 4.4)))
    bay_l = span_len / n_bays
    z_col_top = 3.15
    z_eave = 4.75

    # Continuous upper white plaster architrave beam & roof ceiling slab (Z = 4.35 .. 4.80m)
    add_local_box(bm, uv_layer, fr, -hw - 0.18, hw + 0.18, -hl, hl, 4.30, z_eave, UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)
    # Warm terracotta-orange double-pitched tile roof (Z = 4.72 .. 6.25m)
    add_pitched_gable_roof(bm, uv_layer, fr, -hw - 0.55, hw + 0.55, -hl, hl, 4.70, 6.25, "Y", UV_CLU["JIAGENG_ROOF_TILE"], UV_CLU["WHITE_TRIM_CORNICE"])

    # Scored grey granite square columns + molded capitals (matching 06_楼群_拱廊与柱头细节.jpg!)
    for i in range(n_bays + 1):
        ly_c = -hl + i * bay_l
        for sx in (-1.0, 1.0):
            cx_c = sx * (hw - 0.40)
            add_local_box(bm, uv_layer, fr, cx_c - 0.34, cx_c + 0.34, ly_c - 0.34, ly_c + 0.34, 0.45, z_col_top, UV_CLU["GREY_ASHLAR_PODIUM"])
            # Molded stepped granite capital
            if lod == 0:
                add_local_box(bm, uv_layer, fr, cx_c - 0.48, cx_c + 0.48, ly_c - 0.48, ly_c + 0.48, z_col_top - 0.18, z_col_top + 0.18, UV_CLU["GREY_ASHLAR_PODIUM"], cap_bot=True)

    # Semicircular white plaster arch spandrels between piers on East & West facades
    if lod == 0:
        for i in range(n_bays):
            ly_m = -hl + (i + 0.5) * bay_l
            arch_hw = bay_l * 0.5 - 0.34
            for fd, cn in [("E", hw - 0.06), ("W", -hw + 0.06)]:
                add_arch_spandrel_and_glass(
                    bm, uv_layer, None, None, fr, fd, cn, ly_m, arch_hw,
                    z_col_top, z_col_top, min(1.05, arch_hw * 0.62), 4.35,
                    UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["WHITE_TRIM_CORNICE"], UV_CLU["SHADED_COLONNADE"],
                    segs=6, emit_win=False, recess_m=0.55, trim_thick=0.14,
                )
    else:
        add_local_box(bm, uv_layer, fr, -hw + 0.05, hw - 0.05, -hl, hl, z_col_top, 4.35, UV_CLU["WHITE_TRIM_CORNICE"], cap_bot=True)


def build_cloisters_plazas_and_flagpole(bm, uv_layer, items: dict, guard: CampusBaseGuard, lod: int):
    """
    Build:
      1. 3 Continuous Red-Tile Arched Stone Cloisters connecting:
           嘉庚一 (保欣丽英) <-> 嘉庚二 (成枫) <-> 嘉庚三 (颂恩) <-> 嘉庚四 (祖营)
      2. Sweeping Raised Fujian Granite Ceremonial Jiageng Plaza (Z = 0.220m, skirt to Z = 0.0m)
         directly east of Songen Tower (strictly clipped >= 1.5m clear of XMUCampusBase roads!)
      3. Grand Ceremonial Granite Entrance Steps ascending to Songen Portal + flanking cloisters
         with sculpted stone planter urns on stepped granite pedestals (03_正面, 04_嘉庚翼楼!)
      4. Iconic Jiageng Ceremonial Flagpole & 3-Tier Granite Pedestal w/ Crimson Flag (01_全景!)
      5. Clean grounded granite entrance pads & steps at all 5 buildings (100% road-clear!)
    """
    f1, L1, W1 = fit_building_frame(items["b-baoxinliying"])
    f2, L2, W2 = fit_building_frame(items["b-chengfeng"])
    f3, L3, W3 = fit_building_frame(items["b-songen"])
    f4, L4, W4 = fit_building_frame(items["b-156122783"])
    f5, L5, W5 = fit_building_frame(items["b-156122773"])

    # 1. Connecting Red-Tile Arched Stone Cloisters (1-2, 2-3, 3-4) — matching 08_楼群_卫星俯视.png!
    # Connect along the mid-east axis of adjacent wings so they look continuous & stay 100% clear of roads!
    c1_s = f1.xy(4.0, -W1 * 0.5 + 0.4)
    c2_n = f2.xy(6.0, W2 * 0.5 - 0.4)
    add_arched_cloister_span(bm, uv_layer, guard, c1_s, c2_n, 5.2, lod)

    c2_s = f2.xy(2.0, -W2 * 0.5 + 0.4)
    c3_n = f3.xy(11.5, W3 * 0.5 - 0.4)
    add_arched_cloister_span(bm, uv_layer, guard, c2_s, c3_n, 5.2, lod)

    c3_s = f3.xy(11.5, -W3 * 0.5 + 0.4)
    c4_n = f4.xy(12.0, W4 * 0.5 - 0.4)
    add_arched_cloister_span(bm, uv_layer, guard, c3_s, c4_n, 5.2, lod)

    # Note: Between 4 (祖营楼) and 5 (钟铭选楼), XMUCampusBase has an active collector road at Y=-40..-48!
    # So we intentionally omit the low ground bridge across that road to keep 0.00m road clearance!

    # 2. Sweeping Raised Fujian Granite Ceremonial Jiageng Plaza in front (East) of Songen Tower!
    # Grid-clipped strictly against XMUCampusBase.fbx BVHTree so EVERY cell stays >= 1.5m clear of Jiageng East Ave!
    bpolys = [to_blender_poly(items[bid]["poly_cs2"]) for bid in ("b-baoxinliying", "b-chengfeng", "b-songen", "b-156122783", "b-156122773")]

    def in_any_bldg(x, y):
        return any(pt_in_poly(x, y, bp_) for bp_ in bpolys)

    cell = 5.0 if lod == 0 else (8.0 if lod == 1 else 14.0)
    nx = max(1, int(round(36.0 / cell)))
    ny = max(1, int(round(78.0 / cell)))
    dx, dy = 36.0 / nx, 78.0 / ny
    placed = {}
    for ix in range(nx):
        for iy in range(ny):
            lx0 = L3 * 0.5 + 0.2 + ix * dx
            lx1 = lx0 + dx
            ly0 = -39.0 + iy * dy
            ly1 = ly0 + dy
            q = [f3.xy(lx0, ly0), f3.xy(lx1, ly0), f3.xy(lx1, ly1), f3.xy(lx0, ly1)]
            if not guard.poly_is_clear(q, margin=1.35):
                continue
            if any(in_any_bldg(px, py) for px, py in q):
                continue
            add_quad_3d(
                bm, uv_layer,
                (q[0][0], q[0][1], Z_PLAZA), (q[1][0], q[1][1], Z_PLAZA),
                (q[2][0], q[2][1], Z_PLAZA), (q[3][0], q[3][1], Z_PLAZA),
                UV_CLU["PLAZA_GRANITE_GRID"],
            )
            placed[(ix, iy)] = q

    # Emit crisp vertical granite curb skirts down to Z = 0.000m on outer boundary edges of plaza!
    if lod <= 1:
        for (ix, iy), q in placed.items():
            if (ix, iy - 1) not in placed:
                add_wall_quad(bm, uv_layer, q[0], q[1], Z_BASE, Z_PLAZA, UV_CLU["GREY_ASHLAR_PODIUM"])
            if (ix + 1, iy) not in placed:
                add_wall_quad(bm, uv_layer, q[1], q[2], Z_BASE, Z_PLAZA, UV_CLU["GREY_ASHLAR_PODIUM"])
            if (ix, iy + 1) not in placed:
                add_wall_quad(bm, uv_layer, q[2], q[3], Z_BASE, Z_PLAZA, UV_CLU["GREY_ASHLAR_PODIUM"])
            if (ix - 1, iy) not in placed:
                add_wall_quad(bm, uv_layer, q[3], q[0], Z_BASE, Z_PLAZA, UV_CLU["GREY_ASHLAR_PODIUM"])

    # 3. Grand Ceremonial Granite Entrance Steps in front of Songen East Portal (03_正面_广场台阶与连廊.webp!)
    n_steps = 5 if lod == 0 else (3 if lod == 1 else 1)
    st_x_base = L3 * 0.5 + 3.2
    for s_i in range(n_steps):
        z_st = Z_PLAZA + (n_steps - s_i) * 0.14
        sx1 = st_x_base + (s_i + 1) * 0.72
        sx0 = st_x_base + s_i * 0.72 if s_i > 0 else L3 * 0.5 - 0.1
        q_st = [f3.xy(sx0, -14.5), f3.xy(sx1, -14.5), f3.xy(sx1, 14.5), f3.xy(sx0, 14.5)]
        if guard.poly_is_clear(q_st, margin=0.8):
            add_local_box(bm, uv_layer, f3, sx0, sx1, -14.5, 14.5, Z_BASE, z_st, UV_CLU["GRANITE_STEPS"], UV_CLU["GRANITE_STEPS"])

    # Sculpted granite planter pedestals & lush manicured shrubs flanking Songen's steps (03_正面, 04_嘉庚翼楼!)
    if lod == 0:
        for sy_pl in (-13.2, 13.2):
            px_pl = st_x_base + 1.8
            if guard.point_is_clear(*f3.xy(px_pl, sy_pl), margin=2.2):
                add_local_box(bm, uv_layer, f3, px_pl - 1.5, px_pl + 1.5, sy_pl - 1.5, sy_pl + 1.5, Z_BASE, 1.35, UV_CLU["STONE_PLANTER_GRANITE"])
                wx, wy = f3.xy(px_pl, sy_pl)
                add_cylinder_vertical(bm, uv_layer, wx, wy, 0.95, 1.35, 1.35, 2.05, 10, UV_CLU["STONE_PLANTER_GRANITE"])
                add_cylinder_vertical(bm, uv_layer, wx, wy, 1.25, 1.15, 2.05, 2.55, 10, UV_CLU["SHRUB_HEDGE"])
        # Low flanking manicured boxwood shrub planters along the plaza wings
        for sy_h in (-24.0, 24.0):
            hx_p = st_x_base + 5.5
            q_h = [f3.xy(hx_p - 1.8, sy_h - 6.0), f3.xy(hx_p + 1.8, sy_h - 6.0), f3.xy(hx_p + 1.8, sy_h + 6.0), f3.xy(hx_p - 1.8, sy_h + 6.0)]
            if guard.poly_is_clear(q_h, margin=1.5):
                add_local_box(bm, uv_layer, f3, hx_p - 1.8, hx_p + 1.8, sy_h - 6.0, sy_h + 6.0, Z_BASE, 0.72, UV_CLU["STONE_PLANTER_GRANITE"])
                add_local_box(bm, uv_layer, f3, hx_p - 1.5, hx_p + 1.5, sy_h - 5.7, sy_h + 5.7, 0.72, 1.48, UV_CLU["SHRUB_HEDGE"])

    # 4. Iconic Ceremonial Flagpole & 3-Tier Pedestal on Songen's East Axis (01_全景 & 02_航拍!)
    fp_lx = L3 * 0.5 + 21.5
    fp_wx, fp_wy = f3.xy(fp_lx, 0.0)
    if guard.point_is_clear(fp_wx, fp_wy, margin=3.6):
        add_local_box(bm, uv_layer, f3, fp_lx - 2.6, fp_lx + 2.6, -2.6, 2.6, Z_BASE, 0.55, UV_CLU["MAROON_RED_BRICK"], UV_CLU["GRANITE_STEPS"])
        add_local_box(bm, uv_layer, f3, fp_lx - 1.9, fp_lx + 1.9, -1.9, 1.9, 0.55, 0.92, UV_CLU["STONE_PLANTER_GRANITE"], UV_CLU["PLAZA_GRANITE_GRID"])
        add_local_box(bm, uv_layer, f3, fp_lx - 0.75, fp_lx + 0.75, -0.75, 0.75, 0.92, 1.65, UV_CLU["WHITE_TRIM_CORNICE"])
        add_cylinder_vertical(bm, uv_layer, fp_wx, fp_wy, 0.16, 0.08, 1.65, 20.2, 8 if lod == 0 else 5, UV_CLU["METAL_SILVER"])
        # Gently waving crimson ceremonial flag (2-sided clean thin banner at Z=17.4..19.8m!)
        if lod <= 1:
            n_fseg = 4 if lod == 0 else 2
            fl_len = 3.6
            for k in range(n_fseg):
                t0_f = k / n_fseg
                t1_f = (k + 1) / n_fseg
                x0_f = fp_lx + 0.14 + t0_f * fl_len
                x1_f = fp_lx + 0.14 + t1_f * fl_len
                y0_f = 0.22 * math.sin(t0_f * math.pi * 1.5)
                y1_f = 0.22 * math.sin(t1_f * math.pi * 1.5)
                u0_f, v0_f, u1_f, v1_f = UV_CLU["FLAG_CRIMSON"]
                ua = u0_f + (u1_f - u0_f) * t0_f
                ub = u0_f + (u1_f - u0_f) * t1_f
                # South-facing & North-facing sides of the thin waving banner (offset 0.04m apart so 0 coplanar!)
                add_quad_3d(bm, uv_layer,
                            f3.pt(x0_f, y0_f - 0.02, 17.4), f3.pt(x1_f, y1_f - 0.02, 17.4),
                            f3.pt(x1_f, y1_f - 0.02, 19.8), f3.pt(x0_f, y0_f - 0.02, 19.8),
                            (ua, v0_f, ub, v1_f))
                add_quad_3d(bm, uv_layer,
                            f3.pt(x1_f, y1_f + 0.02, 17.4), f3.pt(x0_f, y0_f + 0.02, 17.4),
                            f3.pt(x0_f, y0_f + 0.02, 19.8), f3.pt(x1_f, y1_f + 0.02, 19.8),
                            (ua, v0_f, ub, v1_f))

    # 5. Grounded Granite Entrance Steps & Forecourt Aprons for the 4 Jiageng Wings (strictly road-clear!)
    if lod <= 1:
        for fr_w, Lw, Ww in [(f1, L1, W1), (f2, L2, W2), (f4, L4, W4), (f5, L5, W5)]:
            hx_w = Lw * 0.5
            for sgn in (1.0, -1.0):
                ax0 = hx_w if sgn > 0 else (-hx_w - 3.6)
                ax1 = (hx_w + 3.6) if sgn > 0 else (-hx_w)
                q_e = [fr_w.xy(ax0, -6.2), fr_w.xy(ax1, -6.2), fr_w.xy(ax1, 6.2), fr_w.xy(ax0, 6.2)]
                if guard.poly_is_clear(q_e, margin=1.2):
                    add_local_box(bm, uv_layer, fr_w, ax0, ax1, -6.2, 6.2, Z_BASE, Z_PLAZA, UV_CLU["GRANITE_STEPS"], UV_CLU["PLAZA_GRANITE_GRID"])
                    # Upper entry landing step
                    ix0 = hx_w if sgn > 0 else (-hx_w - 1.6)
                    ix1 = (hx_w + 1.6) if sgn > 0 else (-hx_w)
                    add_local_box(bm, uv_layer, fr_w, ix0, ix1, -4.8, 4.8, Z_BASE, Z_PLAZA + 0.24, UV_CLU["GRANITE_STEPS"], UV_CLU["GRANITE_STEPS"])


# ==============================================================================
# ASSET 2 BUILDER: XMUSongenLake (Furong Lake w177695044 + Platforms + Peninsula)
# ==============================================================================

def safe_offset_closed_poly(pts_ccw: list[tuple[float, float]], dist: float,
                            smooth_iters: int = 0) -> list[tuple[float, float]]:
    """
    Safely offset a CCW 2D polygon outward (`dist > 0`) or inward (`dist < 0`) with:
      - Clamped miter joins (prevents sharp corner spikes!)
      - Non-adjacent segment proximity clamp (prevents crossing the narrow 2.2m peninsula channels!)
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
        # Outward normals for CCW edge (dx, dy): (+dy/L, -dx/L)
        n1x, n1y = e1y / l1, -e1x / l1
        n2x, n2y = e2y / l2, -e2x / l2
        bx, by = n1x + n2x, n1y + n2y
        bl = math.hypot(bx, by)
        if bl < 1e-6:
            nx_v, ny_v = n1x, n1y
            miter = 1.0
        else:
            nx_v, ny_v = bx / bl, by / bl
            dot = max(0.55, nx_v * n1x + ny_v * n1y)
            miter = min(1.35, 1.0 / dot)

        # Check non-adjacent segment clearance in the direction of offset
        local_d = dist * miter
        dir_x = nx_v * (1.0 if dist >= 0 else -1.0)
        dir_y = ny_v * (1.0 if dist >= 0 else -1.0)
        min_opp = 999.0
        for j in range(n):
            # Skip edges within 3 steps of vertex i
            diff = min((j - i) % n, (i - j) % n)
            if diff <= 3:
                continue
            a = pts_ccw[j]
            b = pts_ccw[(j + 1) % n]
            mx, my = 0.5 * (a[0] + b[0]) - p_curr[0], 0.5 * (a[1] + b[1]) - p_curr[1]
            if mx * dir_x + my * dir_y > 0.0:
                d_seg = dist_pt_to_seg(p_curr[0], p_curr[1], a[0], a[1], b[0], b[1])
                if d_seg < min_opp:
                    min_opp = d_seg
        max_allow = max(0.08, 0.38 * min_opp)
        if abs(local_d) > max_allow:
            local_d = math.copysign(max_allow, local_d)

        out.append((p_curr[0] + nx_v * local_d, p_curr[1] + ny_v * local_d))

    for _ in range(smooth_iters):
        nxt = list(out)
        for i in range(n):
            px, py = out[i]
            mx = 0.5 * (out[(i - 1) % n][0] + out[(i + 1) % n][0])
            my = 0.5 * (out[(i - 1) % n][1] + out[(i + 1) % n][1])
            nxt[i] = (px + (mx - px) * 0.12, py + (my - py) * 0.12)
        out = nxt
    return out


def simplify_closed_poly_dp(pts: list[tuple[float, float]], target_n: int) -> list[tuple[float, float]]:
    """Vertex-reduction preserving shape cleanly for LOD1 / LOD2."""
    n = len(pts)
    if target_n >= n:
        return list(pts)
    # Iteratively remove vertex with smallest triangle area (Visvalingam-Whyatt)
    cur = list(pts)
    while len(cur) > target_n and len(cur) > 6:
        m = len(cur)
        best_i = 0
        best_a = 1e18
        for i in range(m):
            a = cur[(i - 1) % m]
            b = cur[i]
            c = cur[(i + 1) % m]
            area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
            if area < best_a:
                best_a = area
                best_i = i
        cur.pop(best_i)
    return cur


def add_tessellated_flat_poly_up(bm, uv_layer, pts_ccw: list[tuple[float, float]], z: float,
                                 uv_rect: tuple[float, float, float, float] | None,
                                 uv_world_scale: float = 12.0,
                                 planar_disk: tuple[float, float, float] | None = None):
    """
    Tessellate an arbitrary concave/convex CCW 2D polygon at Z >= 0.10m with strictly upward +Z normals!
    If `planar_disk=(cx, cy, radius)` is given, maps UV 1:1 radially onto `uv_rect` (ideal for Circular Medallion!).
    """
    assert z >= 0.10, f"Anti-Z-Fighting violation: horizontal face at Z={z} < 0.10m!"
    pts = ensure_ccw(pts_ccw)
    verts = [bm.verts.new((x, y, z)) for x, y in pts]
    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
    u0, v0_, u1, v1_ = uv_rect if uv_rect is not None else (0.0, 0.0, 1.0, 1.0)
    du, dv = u1 - u0, v1_ - v0_
    count = 0
    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
        if abs(cz) < 1e-6:
            continue
        if cz < 0.0:
            i1, i2 = i2, i1
        try:
            f = bm.faces.new((verts[i0], verts[i1], verts[i2]))
        except ValueError:
            continue
        if uv_layer is not None and uv_rect is not None:
            uvs = []
            for idx in (i0, i1, i2):
                px, py = pts[idx]
                if planar_disk is not None:
                    dcx, dcy, dr = planar_disk
                    tu = 0.5 + 0.5 * ((px - dcx) / dr)
                    tv = 0.5 + 0.5 * ((py - dcy) / dr)
                    uvs.append((u0 + max(0.0, min(1.0, tu)) * du, v0_ + max(0.0, min(1.0, tv)) * dv))
                else:
                    # Keep UVs strictly inside [u0..u1, v0..v1] via triangle-local clamped projection
                    tu = ((px / uv_world_scale) % 1.0)
                    tv = ((py / uv_world_scale) % 1.0)
                    uvs.append((u0 + 0.15 * du + 0.70 * tu * du, v0_ + 0.15 * dv + 0.70 * tv * dv))
            set_face_uv(f, uv_layer, uvs)
        count += 1
    return count


def add_ring_strip_up(bm, uv_layer, inner_ccw: list[tuple[float, float]], outer_ccw: list[tuple[float, float]],
                      z_in: float, z_out: float, uv_rect):
    """
    Build a continuous closed quad strip from `inner_ccw` (at z_in) to `outer_ccw` (at z_out),
    with strictly upward/outward normals! (Never creates downward-facing horizontal faces!)
    """
    n = len(inner_ccw)
    u0, v0_, u1, v1_ = uv_rect
    for i in range(n):
        j = (i + 1) % n
        p0 = (inner_ccw[i][0], inner_ccw[i][1], z_in)
        p1 = (outer_ccw[i][0], outer_ccw[i][1], z_out)
        p2 = (outer_ccw[j][0], outer_ccw[j][1], z_out)
        p3 = (inner_ccw[j][0], inner_ccw[j][1], z_in)
        # Check cross product normal: for CCW rings, inner->outer is outward (+R), i->j is CCW (+theta)
        # Wait: (outer - inner) x (next - curr) points UP (+Z)! Let's verify on bottom edge (0,0)->(1,0):
        # inner=(0,0), outer=(0,-1) => e1=(0,-1,dz); next=(1,0) => e2=(1,0,0). e1 x e2 = (0,-1,0)x(1,0,0) = (0,0,+1) UP!!
        # And on inner sloped seawall (z_in=0.12 -> z_out=0.46): e1=(0,-1,+0.34), e2=(1,0,0) => e1 x e2 = (0, +0.34, +1) UP & INWARD (facing water)!
        # And on outer sloped bank (z_in=0.46 -> z_out=0.00): e1=(0,-1,-0.46), e2=(1,0,0) => e1 x e2 = (0, -0.46, +1) UP & OUTWARD (facing land)!
        # BOTH ARE 100% CORRECT OUTWARD/UPWARD NORMALS!!
        f = add_quad_3d(bm, uv_layer, p0, p1, p2, p3, uv_rect)
        if f is not None:
            set_face_uv(f, uv_layer, [(u0, v0_), (u0, v1_), (u1, v1_), (u1, v0_)])


def add_sculpted_boulder(
    bm, uv_layer, cx: float, cy: float, rx: float, ry: float, height: float,
    z_base: float, rot_deg: float, seed: int, uv_rect, rings: int = 4, segs: int = 12
):
    """
    Organic weathered Xiamen granite monolith boulder grounded cleanly on `z_base` (>= 0.12m)
    with open bottom (ZERO downward faces & ZERO faces < 0.10m!).
    """
    rng = np.random.default_rng(seed)
    rad = math.radians(rot_deg)
    ct, st = math.cos(rad), math.sin(rad)
    u0, v0_, u1, v1_ = uv_rect

    # Multi-harmonic smooth lobe perturbation (natural granite whale-back boulder!)
    ph1, ph2, ph3 = rng.uniform(0, 6.28, 3)
    grid = []
    for r_i in range(rings + 1):
        t = r_i / rings  # 0 at base -> 1 at dome peak
        phi = t * math.pi * 0.5
        rad_scale = math.cos(phi) ** 0.78
        z_ring = z_base + height * (math.sin(phi) ** 0.88)
        row = []
        for s_i in range(segs):
            ang = 2.0 * math.pi * s_i / segs
            pert = 1.0 + 0.12 * math.sin(2 * ang + ph1) + 0.08 * math.cos(3 * ang + ph2) + 0.05 * math.sin(5 * ang + ph3)
            # Slightly asymmetric ridge crest toward one side (matching 05_全景_湖心景石!)
            lx = rx * rad_scale * pert * math.cos(ang) + (0.14 * rx * t)
            ly = ry * rad_scale * pert * math.sin(ang)
            wx = cx + lx * ct - ly * st
            wy = cy + lx * st + ly * ct
            # Guarantee no ring vertex drops below z_base
            row.append((wx, wy, max(z_base, z_ring)))
        grid.append(row)

    for r_i in range(rings):
        va = v0_ + (v1_ - v0_) * (r_i / rings)
        vb = v0_ + (v1_ - v0_) * ((r_i + 1) / rings)
        for s_i in range(segs):
            sj = (s_i + 1) % segs
            ua = u0 + (u1 - u0) * (s_i / segs)
            ub = u0 + (u1 - u0) * ((s_i + 1) / segs)
            if r_i < rings - 1:
                f = add_quad_3d(bm, uv_layer, grid[r_i][s_i], grid[r_i][sj], grid[r_i + 1][sj], grid[r_i + 1][s_i], None)
                if f is not None:
                    set_face_uv(f, uv_layer, [(ua, va), (ub, va), (ub, vb), (ua, vb)])
            else:
                peak = (cx + 0.14 * rx * ct, cy + 0.14 * rx * st, z_base + height)
                f = add_tri_3d(bm, uv_layer, grid[r_i][s_i], grid[r_i][sj], peak, None)
                if f is not None:
                    set_face_uv(f, uv_layer, [(ua, va), (ub, va), (0.5 * (ua + ub), v1_)])


def add_black_swan(bm, uv_layer, cx: float, cy: float, yaw_deg: float, z_water: float = Z_WATER + 0.02):
    """Graceful tiny sculptural XMU Furong Lake Black Swan (黑天鹅) silhouette (~60 faces, all upward/outward!)."""
    fr = LocalFrame(cx, cy, math.radians(yaw_deg))
    # Sculpted buoyant body dome (grounded at z_water, open bottom -> 0 down faces!)
    add_sculpted_boulder(bm, uv_layer, cx, cy, 0.58, 0.32, 0.34, z_water, yaw_deg, 901, UV_LAKE["BLACK_SWAN"], rings=2, segs=8)
    # Sweeping curved S-neck rising at front (+lx)
    neck_pts = [(0.42, 0.24), (0.60, 0.52), (0.56, 0.78), (0.72, 0.90)]
    for k in range(len(neck_pts) - 1):
        x0, z0 = neck_pts[k]
        x1, z1 = neck_pts[k + 1]
        add_local_box(bm, uv_layer, fr, min(x0, x1) - 0.07, max(x0, x1) + 0.07, -0.07, 0.07,
                      z_water + z0, z_water + z1, UV_LAKE["BLACK_SWAN"], cap_bot=False)
    # Bright coral-red swan beak
    add_local_box(bm, uv_layer, fr, 0.72, 0.92, -0.05, 0.05, z_water + 0.80, z_water + 0.88, UV_LAKE["SWAN_BEAK_RED"], cap_bot=False)


def build_furong_lake_lod(bm, uv_layer, lake_item: dict, guard: CampusBaseGuard, lod: int) -> list[tuple[float, float]]:
    """
    Build `XMUSongenLake` (LOD0 / LOD1 / LOD2) from exact 155-vert OSM shoreline `w177695044`:
      - Deep jade-slate submerged basin floor at Z = 0.120m (strictly > 0.10m!)
      - Sloped granite seawall (Z=0.120..0.460m), coping top (+0.00..+0.72m at Z=0.460m),
        and outer stone bank sloping cleanly to Z=0.000m within +1.15m (< +1.5m limit!)
      - SE Iconic Circular Granite Viewing Platform (03_航拍_圆形亲水平台.jpg!) at (165.5, -21.2),
        R = 7.2m, deck Z = 0.520m w/ full 1:1 terracotta compass rose medallion + solid granite
        skirt to Z = 0.000m + stepped concentric amphitheater tiers & shore deck Z = 0.245m!
      - West Curved Stepped Waterfront Promenade (01_全景, 02_航拍!) nestled inside West concave bay
        v[122..129] (strictly clear of XMUCampusBase's Furong outer brick ring!)
      - Northern Peninsula lush domed lawn (Z = 0.46..1.15m), winding granite garden path,
        stone shrub planters, neck footbridge & mossy coastal boulders!
      - Mid-Lake Twin Granite Boulders (05_全景, 06_近景!) at (52.0, -24.0) & (46.2, -26.5) + Black Swans!
      - ZERO downward-facing horizontal faces (`down_horiz == 0`), ZERO low horiz faces (< 0.10m)!
    Returns exact `water_pts` (CCW) for zero-material `XMUSongenLake_Wtr.fbx`!
    """
    raw_pts = ensure_ccw(to_blender_poly(lake_item["poly_cs2"]))
    if lod == 0:
        pts = raw_pts  # Exact 155-vertex organic shoreline!
    elif lod == 1:
        pts = simplify_closed_poly_dp(raw_pts, 88)
    else:
        pts = simplify_closed_poly_dp(raw_pts, 44)

    # 1. Basin Floor, Sloped Seawall, Granite Coping & Outer Bank Skirt (within +1.15m!)
    inner_floor = safe_offset_closed_poly(pts, -0.48, smooth_iters=0)
    cope_in = pts
    cope_out = safe_offset_closed_poly(pts, 0.72, smooth_iters=0)
    bank_out = safe_offset_closed_poly(pts, 1.15, smooth_iters=0)

    # Deep jade-slate submerged lake basin floor (Z = 0.120m!)
    add_tessellated_flat_poly_up(bm, uv_layer, inner_floor, Z_POND_FLOOR, UV_LAKE["SLATE_BASIN_FLOOR"], uv_world_scale=24.0)

    # Inner seawall (Z=0.120 -> 0.460m), Coping top (Z=0.460m), Outer stone bank skirt (Z=0.460 -> 0.000m)
    add_ring_strip_up(bm, uv_layer, inner_floor, cope_in, Z_POND_FLOOR, Z_COPE_TOP, UV_LAKE["SEAWALL_GRANITE"])
    add_ring_strip_up(bm, uv_layer, cope_in, cope_out, Z_COPE_TOP, Z_COPE_TOP, UV_LAKE["SEAWALL_GRANITE"])
    if lod <= 1:
        add_ring_strip_up(bm, uv_layer, cope_out, bank_out, Z_COPE_TOP, Z_BASE, UV_LAKE["SEAWALL_GRANITE"])

    # Water polygon tucked +0.22m into solid granite coping block (0.00..+0.72m) -> 0 hairline cracks!
    water_pts = safe_offset_closed_poly(raw_pts, 0.22, smooth_iters=0)

    # 2. SE ICONIC CIRCULAR GRANITE VIEWING PLATFORM (03_航拍_圆形亲水平台.jpg!)
    # Centered at (165.5, -21.2), R = 7.2m — verified 0 overlap with XMUCampusBase.fbx!
    pcx, pcy, pr = 165.5, -21.2, 7.2
    p_segs = 32 if lod == 0 else (20 if lod == 1 else 12)
    disk_pts = [(pcx + pr * math.cos(2 * math.pi * i / p_segs), pcy + pr * math.sin(2 * math.pi * i / p_segs)) for i in range(p_segs)]
    disk_skirt = [(pcx + (pr + 0.35) * math.cos(2 * math.pi * i / p_segs), pcy + (pr + 0.35) * math.sin(2 * math.pi * i / p_segs)) for i in range(p_segs)]
    # 1:1 Radial Terracotta Compass Rose Medallion on top at Z = 0.520m (cleanly above Z=0.300m water!)
    add_tessellated_flat_poly_up(bm, uv_layer, disk_pts, Z_PLAT_DECK, UV_LAKE["VIEWING_DECK_MEDALLION"], planar_disk=(pcx, pcy, pr))
    add_ring_strip_up(bm, uv_layer, disk_pts, disk_skirt, Z_PLAT_DECK, Z_BASE, UV_LAKE["SEAWALL_GRANITE"])

    # Lower waterfront step apron & concentric semicircular amphitheater tiers on the East shore side (03_航拍!)
    if lod <= 1:
        # Shore apron at Z = 0.245m + 3 concentric stepped amphitheater tiers wrapping East arc of platform (03_航拍!)
        arc_segs = 14 if lod == 0 else 6
        for t_i, (r_in, r_out, z_t) in enumerate([
            (pr + 0.15, pr + 1.05, Z_DECK_LOW),
            (pr + 0.45, pr + 1.35, 0.78),
            (pr + 1.35, pr + 2.25, 1.06),
            (pr + 2.25, pr + 3.15, 1.34),
        ]):
            # East-facing land arc (-62 deg .. +62 deg) strictly clipped against XMUCampusBase!
            for k in range(arc_segs):
                a0 = math.radians(-62.0 + 124.0 * k / arc_segs)
                a1 = math.radians(-62.0 + 124.0 * (k + 1) / arc_segs)
                q = [
                    (pcx + r_in * math.cos(a0), pcy + r_in * math.sin(a0)),
                    (pcx + r_out * math.cos(a0), pcy + r_out * math.sin(a0)),
                    (pcx + r_out * math.cos(a1), pcy + r_out * math.sin(a1)),
                    (pcx + r_in * math.cos(a1), pcy + r_in * math.sin(a1)),
                ]
                if not guard.poly_is_clear(q, margin=0.55):
                    continue
                add_quad_3d(bm, uv_layer, (q[0][0], q[0][1], z_t), (q[1][0], q[1][1], z_t),
                            (q[2][0], q[2][1], z_t), (q[3][0], q[3][1], z_t), UV_LAKE["WATERFRONT_GRANITE_TILE"])
                # Grounded front/back vertical skirts down to Z_BASE (no floating treads!)
                add_wall_quad(bm, uv_layer, q[1], q[2], Z_BASE, z_t, UV_LAKE["SEAWALL_GRANITE"])
                add_wall_quad(bm, uv_layer, q[3], q[0], Z_BASE, z_t, UV_LAKE["SEAWALL_GRANITE"])
                if k == 0:
                    add_wall_quad(bm, uv_layer, q[0], q[1], Z_BASE, z_t, UV_LAKE["SEAWALL_GRANITE"])
                if k == arc_segs - 1:
                    add_wall_quad(bm, uv_layer, q[2], q[3], Z_BASE, z_t, UV_LAKE["SEAWALL_GRANITE"])
        # Low stone perimeter seating bollards on the circular deck edge (LOD0)
        if lod == 0:
            for ang_d in range(105, 260, 25):
                ar = math.radians(ang_d)
                bx, by = pcx + (pr - 0.55) * math.cos(ar), pcy + (pr - 0.55) * math.sin(ar)
                add_cylinder_vertical(bm, uv_layer, bx, by, 0.24, 0.20, Z_PLAT_DECK, Z_PLAT_DECK + 0.55, 6, UV_LAKE["SEAWALL_GRANITE"])

    # 3. WEST CURVED STEPPED WATERFRONT PROMENADE (facing Songen Tower & Jiageng Plaza: 01_全景, 02_航拍!)
    # Nestled cleanly inside West concave bay v[122..129] (X ~ 13..22, Y ~ 2..40), strictly clear of XMUCampusBase!
    if lod <= 1:
        west_arc = raw_pts[122:130]  # (21.0,41.0) down to (14.6, 0.0)
        n_w = len(west_arc)
        # Build stepped promenade ribbon extending 4.5m westward onto land (clipped per-quad vs XMUCampusBase!)
        for i in range(n_w - 1):
            p0 = west_arc[i]
            p1 = west_arc[i + 1]
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            el = max(1e-6, math.hypot(dx, dy))
            # Outward (West) normal for CCW edge p0->p1 going south is (dy/el, -dx/el) = (-1, 0) West!
            nx_, ny_ = dy / el, -dx / el
            for off_in, off_out, z_step, uv_k in [
                (0.55, 3.80, Z_DECK_LOW, "WATERFRONT_GRANITE_TILE"),
                (3.80, 6.20, 0.54, "WATERFRONT_GRANITE_TILE"),
            ]:
                q = [
                    (p0[0] + nx_ * off_in, p0[1] + ny_ * off_in),
                    (p0[0] + nx_ * off_out, p0[1] + ny_ * off_out),
                    (p1[0] + nx_ * off_out, p1[1] + ny_ * off_out),
                    (p1[0] + nx_ * off_in, p1[1] + ny_ * off_in),
                ]
                if not guard.poly_is_clear(q, margin=1.1):
                    continue
                add_quad_3d(bm, uv_layer, (q[0][0], q[0][1], z_step), (q[1][0], q[1][1], z_step),
                            (q[2][0], q[2][1], z_step), (q[3][0], q[3][1], z_step), UV_LAKE[uv_k])
                add_wall_quad(bm, uv_layer, q[1], q[2], Z_BASE, z_step, UV_LAKE["SEAWALL_GRANITE"])
                add_wall_quad(bm, uv_layer, q[3], q[0], Z_BASE, z_step, UV_LAKE["SEAWALL_GRANITE"])
                if i == 0:
                    add_wall_quad(bm, uv_layer, q[0], q[1], Z_BASE, z_step, UV_LAKE["SEAWALL_GRANITE"])
                if i == n_w - 2:
                    add_wall_quad(bm, uv_layer, q[2], q[3], Z_BASE, z_step, UV_LAKE["SEAWALL_GRANITE"])
            # Low waterfront granite bollards & curved hedge planters (matching 02_航拍_嘉庚广场与湖岸.jpg!)
            if lod == 0:
                mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                bx, by = mx + nx_ * 0.42, my + ny_ * 0.42
                if guard.point_is_clear(bx, by, margin=0.8):
                    add_cylinder_vertical(bm, uv_layer, bx, by, 0.18, 0.16, Z_COPE_TOP, Z_COPE_TOP + 0.55, 6, UV_LAKE["SEAWALL_GRANITE"])
                if i in (1, 2, 4, 5):
                    hx_, hy_ = mx + nx_ * 4.9, my + ny_ * 4.9
                    if guard.point_is_clear(hx_, hy_, margin=1.8):
                        add_sculpted_boulder(bm, uv_layer, hx_, hy_, 1.2, 2.2, 0.72, 0.52, -12.0, 500 + i, UV_LAKE["PENINSULA_HEDGE_SHRUB"], rings=2, segs=8)

    # 4. NORTHERN PENINSULA: Sculpted Lush Domed Lawn, Garden Path, Planters & Footbridge!
    # Exact peninsula boundary sits inside v[69..100] (X=51..121, Y=13..58) — 100% inside lake convex hull!
    pen_raw = raw_pts[70:101]  # Runs CW around peninsula land -> reverse to CCW!
    pen_ccw = ensure_ccw(pen_raw)
    pen_base = safe_offset_closed_poly(pen_ccw, -1.05, smooth_iters=1) if lod <= 1 else simplify_closed_poly_dp(safe_offset_closed_poly(pen_ccw, -1.2), 18)
    pen_mid = safe_offset_closed_poly(pen_base, -4.5, smooth_iters=2)
    # Perimeter lawn ring rising gently Z=0.46 -> Z=0.92m (skirted at outer bank to Z=0.0m, 0 down faces!)
    add_ring_strip_up(bm, uv_layer, pen_mid, pen_base, 0.92, Z_COPE_TOP, UV_LAKE["PENINSULA_LAWN"])
    add_tessellated_flat_poly_up(bm, uv_layer, pen_mid, 0.92, UV_LAKE["PENINSULA_LAWN"], uv_world_scale=18.0)

    if lod <= 1:
        # Gently raised sculpted tropical garden mounds & lush shrub beds on the Northern Peninsula (01_卫星, 02_航拍!)
        for mx, my, rx, ry, mh, sd in [
            (72.0, 42.0, 11.5, 9.0, 1.45, 601),
            (96.0, 34.0, 10.5, 8.5, 1.35, 602),
            (85.0, 26.0, 8.5, 6.0, 1.15, 603),
            (63.0, 48.0, 7.0, 5.5, 1.10, 604),
        ]:
            add_sculpted_boulder(bm, uv_layer, mx, my, rx, ry, mh, 0.85, 18.0, sd, UV_LAKE["PENINSULA_HEDGE_SHRUB"],
                                 rings=3 if lod == 0 else 2, segs=12 if lod == 0 else 7)
        # Circular granite garden clearing & winding footpath on the peninsula (01_卫星_岸线与半岛.png!)
        hub_segs = 18 if lod == 0 else 10
        hub_pts = [(80.0 + 3.4 * math.cos(2 * math.pi * k / hub_segs), 36.0 + 3.4 * math.sin(2 * math.pi * k / hub_segs)) for k in range(hub_segs)]
        hub_sk = [(80.0 + 3.65 * math.cos(2 * math.pi * k / hub_segs), 36.0 + 3.65 * math.sin(2 * math.pi * k / hub_segs)) for k in range(hub_segs)]
        add_tessellated_flat_poly_up(bm, uv_layer, hub_pts, 1.00, UV_LAKE["WATERFRONT_GRANITE_TILE"], uv_world_scale=6.0)
        add_ring_strip_up(bm, uv_layer, hub_pts, hub_sk, 1.00, Z_COPE_TOP, UV_LAKE["SEAWALL_GRANITE"])
        path_pts = [(87.0, 54.5), (86.0, 45.0), (80.0, 36.0), (88.0, 26.5), (102.0, 34.0), (112.0, 43.0)]
        for k in range(len(path_pts) - 1):
            a, b = path_pts[k], path_pts[k + 1]
            ang_p = math.atan2(b[1] - a[1], b[0] - a[0])
            fr_p = LocalFrame(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), ang_p)
            pl_h = 0.5 * math.hypot(b[0] - a[0], b[1] - a[1]) + 0.45
            add_local_box(bm, uv_layer, fr_p, -pl_h, pl_h, -1.15, 1.15, Z_COPE_TOP, 0.98, UV_LAKE["SEAWALL_GRANITE"], UV_LAKE["WATERFRONT_GRANITE_TILE"])

        # Charming arched wooden/granite footbridge across the narrow Northern Peninsula neck (87.0, 55.2)!
        if guard.point_is_clear(87.0, 55.2, margin=2.5):
            fr_br = LocalFrame(87.0, 55.2, math.radians(-10.0))
            add_local_box(bm, uv_layer, fr_br, -2.0, 2.0, -3.4, 3.4, Z_COPE_TOP, 0.72, UV_LAKE["SEAWALL_GRANITE"], UV_LAKE["WOOD_BRIDGE"])
            if lod == 0:
                for sx_b in (-1.85, 1.85):
                    add_local_box(bm, uv_layer, fr_br, sx_b - 0.14, sx_b + 0.14, -3.2, 3.2, 0.72, 1.52, UV_LAKE["WOOD_BRIDGE"])

    # 5. SOUTH COVE GREEN ROCKERY BANK (v[0..12], X=105..129, Y=-52..-34)
    if lod <= 1:
        add_sculpted_boulder(bm, uv_layer, 117.5, -45.5, 9.5, 7.5, 1.25, Z_COPE_TOP - 0.05, 12.0, 620, UV_LAKE["PENINSULA_LAWN"],
                             rings=3 if lod == 0 else 2, segs=12 if lod == 0 else 7)
        add_sculpted_boulder(bm, uv_layer, 115.0, -42.0, 5.2, 4.0, 0.95, 0.90, -20.0, 621, UV_LAKE["PENINSULA_HEDGE_SHRUB"],
                             rings=2, segs=9 if lod == 0 else 6)

    # 6. ICONIC MID-LAKE TWIN GRANITE BOULDERS (01_卫星, 05_全景, 06_近景!) + LAKESIDE BOULDER CLUSTERS!
    # Exact real-world SW-central open-water position visible in classic Songen postcard view!
    b_rings = 4 if lod == 0 else (3 if lod == 1 else 2)
    b_segs = 14 if lod == 0 else (9 if lod == 1 else 6)
    # Hero large whale-back mid-lake boulder (~6.8m x 3.5m x 2.35m tall, grounded on Z_POND_FLOOR=0.12m!)
    add_sculpted_boulder(bm, uv_layer, 52.0, -24.0, 3.65, 1.85, 2.35, Z_POND_FLOOR, 24.0, 701, UV_LAKE["LAKESIDE_BOULDER"], rings=b_rings, segs=b_segs)
    # Companion smaller boulder beside it (05_全景 & 06_近景!)
    add_sculpted_boulder(bm, uv_layer, 46.2, -26.5, 1.25, 0.95, 1.18, Z_POND_FLOOR, -18.0, 702, UV_LAKE["LAKESIDE_BOULDER"], rings=max(2, b_rings - 1), segs=max(6, b_segs - 4))

    # Natural mossy Fujian granite lakeside boulder clusters along peninsula headland & coves (LOD0 & LOD1)
    if lod <= 1:
        shore_boulders = [
            (91.2,  14.8, 2.6, 1.8, 1.45, 15.0, 710),
            (88.5,  15.6, 1.5, 1.1, 0.92, -32.0, 711),
            (63.2,  29.2, 2.3, 1.6, 1.25, 42.0, 712),
            (74.8,  21.8, 2.0, 1.4, 1.05, -12.0, 713),
            (107.2, 27.6, 2.2, 1.5, 1.15, 28.0, 714),
            (116.5, -34.8, 2.5, 1.7, 1.30, -15.0, 715),
            (126.0, -37.2, 1.8, 1.3, 0.95, 55.0, 716),
            (15.2,  -38.5, 2.1, 1.4, 1.10, 18.0, 717),
            (143.5,  30.5, 2.3, 1.5, 1.15, -40.0, 718),
        ]
        for bx, by, brx, bry, bh, brot, bsd in shore_boulders:
            if guard.point_is_clear(bx, by, margin=1.0):
                add_sculpted_boulder(bm, uv_layer, bx, by, brx, bry, bh, Z_POND_FLOOR, brot, bsd,
                                     UV_LAKE["LAKESIDE_BOULDER"], rings=3 if lod == 0 else 2, segs=10 if lod == 0 else 6)

    # Graceful Pair of XMU Black Swans (黑天鹅) gliding calmly near the mid-lake granite boulder (LOD0 only!)
    if lod == 0:
        add_black_swan(bm, uv_layer, 61.5, -19.0, 142.0)
        add_black_swan(bm, uv_layer, 63.4, -20.8, 158.0)

    return water_pts


def build_water_mesh(water_pts_ccw: list[tuple[float, float]], name: str):
    """Build zero-material upward-facing single-sided _Wtr static water mesh at Z = 0.300m."""
    bm = bmesh.new()
    pts = ensure_ccw(water_pts_ccw)
    verts = [bm.verts.new((x, y, Z_WATER)) for x, y in pts]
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
    assert f_cnt > 0, "_Wtr mesh has 0 faces!"
    # Verify 100% strictly upward +Z normals!
    for f in bm.faces:
        assert f.normal.z > 0.99, f"_Wtr face has non-upward normal: {f.normal}"
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (0.0, 0.0, 0.0)
    assert len(obj.data.materials) == 0, "_Wtr MUST have ZERO materials!"
    bpy.context.scene.collection.objects.link(obj)
    print(f"[MESH] {name}: {v_cnt} verts, {f_cnt} faces, 0 materials (Z={Z_WATER:.3f}m, 100% +Z)")
    return obj, v_cnt, f_cnt


# ==============================================================================
# MATERIAL, EXPORT, AUDIT & SETTINGS.JSON HELPERS
# ==============================================================================

def verify_textures_strict(asset_name: str, out_dir: Path) -> tuple[int, int]:
    def load_img_u8(path: Path) -> np.ndarray:
        im = bpy.data.images.load(str(path), check_existing=False)
        w_, h_ = im.size[0], im.size[1]
        buf = np.empty(w_ * h_ * 4, dtype=np.float32)
        im.pixels.foreach_get(buf)
        bpy.data.images.remove(im)
        return np.clip(np.round(buf.reshape(h_, w_, 4) * 255.0), 0, 255).astype(np.uint8)

    emis_arr = load_img_u8(out_dir / f"{asset_name}_Emissive.png")
    mask_arr = load_img_u8(out_dir / f"{asset_name}_MaskMap.png")
    emis_max = int(emis_arr[:, :, :3].max())
    mask_b_max = int(mask_arr[:, :, 2].max())
    assert emis_max == 0, f"{asset_name}_Emissive.png max={emis_max} != 0!"
    assert mask_b_max == 0, f"{asset_name}_MaskMap.png B max={mask_b_max} != 0!"
    return emis_max, mask_b_max


def make_cs2_material(name: str, out_dir: Path):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.image = bpy.data.images.load(str(out_dir / f"{name}_BaseColor.png"), check_existing=True)

    tex_nor = nt.nodes.new("ShaderNodeTexImage")
    tex_nor.image = bpy.data.images.load(str(out_dir / f"{name}_Normal.png"), check_existing=True)
    tex_nor.image.colorspace_settings.name = "Non-Color"

    nor_map = nt.nodes.new("ShaderNodeNormalMap")
    nor_map.inputs["Strength"].default_value = 0.85

    tex_mask = nt.nodes.new("ShaderNodeTexImage")
    tex_mask.image = bpy.data.images.load(str(out_dir / f"{name}_MaskMap.png"), check_existing=True)
    tex_mask.image.colorspace_settings.name = "Non-Color"

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    inv_r = nt.nodes.new("ShaderNodeMath")
    inv_r.operation = "SUBTRACT"
    inv_r.inputs[0].default_value = 1.0

    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_nor.outputs["Color"], nor_map.inputs["Color"])
    nt.links.new(nor_map.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(tex_mask.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(tex_mask.outputs["Alpha"], inv_r.inputs[1])
    nt.links.new(inv_r.outputs["Value"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    return mat


def enable_backface_culling_shader(mat):
    """Wrap material Surface in Geometry.Backfacing -> Transparent BSDF for strict single-sided Cycles QA!"""
    nt = mat.node_tree
    out_n = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf_link = out_n.inputs["Surface"].links[0]
    src_socket = bsdf_link.from_socket
    nt.links.remove(bsdf_link)

    geo = nt.nodes.new("ShaderNodeNewGeometry")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(src_socket, mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_n.inputs["Surface"])


def audit_bmesh(name: str, bm: bmesh.types.BMesh, strict_no_down_horiz: bool = False) -> dict:
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update()

    nan_v = sum(1 for v in bm.verts if any(math.isnan(c) or math.isinf(c) for c in v.co))
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    low_horiz = sum(
        1 for f in bm.faces
        if abs(f.normal.z) > 0.70 and f.calc_center_median().z < 0.10
    )
    down_horiz = sum(
        1 for f in bm.faces
        if f.normal.z < -0.70
    )

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    stats = {
        "name": name,
        "verts": len(bm.verts),
        "faces": len(bm.faces),
        "nan": nan_v,
        "ngons": ngons,
        "degen": degen,
        "low_horiz": low_horiz,
        "down_horiz": down_horiz,
        "x_min": round(min(xs), 2), "x_max": round(max(xs), 2),
        "y_min": round(min(ys), 2), "y_max": round(max(ys), 2),
        "z_min": round(min(zs), 3), "z_max": round(max(zs), 2),
    }
    print(
        f"[AUDIT] {name:24s}: {stats['verts']:6d}v / {stats['faces']:6d}f | "
        f"nan={nan_v} ngon={ngons} deg={degen} lowH={low_horiz} downH={down_horiz} | "
        f"X=[{stats['x_min']},{stats['x_max']}] Y=[{stats['y_min']},{stats['y_max']}] Z=[{stats['z_min']},{stats['z_max']}]"
    )
    assert nan_v == 0, f"{name}: NaN verts!"
    assert ngons == 0, f"{name}: N-gons found!"
    assert degen == 0, f"{name}: Degenerate faces found!"
    assert low_horiz == 0, f"{name}: {low_horiz} horizontal faces below Z=0.10m!"
    if strict_no_down_horiz:
        assert down_horiz == 0, f"{name}: {down_horiz} downward horizontal faces!"
    assert stats["x_min"] >= -LOT_HALF_W and stats["x_max"] <= LOT_HALF_W, f"{name}: X out of lot bounds!"
    assert stats["y_min"] >= -LOT_HALF_D and stats["y_max"] <= LOT_HALF_D, f"{name}: Y out of lot bounds!"
    return stats


def make_obj_from_bm(name: str, bm: bmesh.types.BMesh, mat=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (0.0, 0.0, 0.0)
    if mat is not None:
        obj.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export_cs2_fbx(obj, path: Path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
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
    print(f"[EXPORT] {path.name} ({path.stat().st_size:,} bytes)")


def write_settings_json(asset_name: str, out_dir: Path):
    shared = {}
    for lod_tag in ("LOD1", "LOD2"):
        for suf in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal"):
            shared[f"{asset_name}_{lod_tag}_{suf}.png"] = f"{asset_name}_{suf}.png"
    p = out_dir / "settings.json"
    p.write_text(json.dumps({"sharedAssets": shared}, indent=2), encoding="utf-8")
    print(f"[WROTE] {p}")


# ==============================================================================
# 5 BACKFACE-CULLED CYCLES QA PREVIEWS
# ==============================================================================

def render_5_qa_previews(
    clu0, clu_w, clu1, clu2, mat_clu,
    lak0, lak_wtr, lak1, lak2, mat_lak,
):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    # Apply strict Backface-Culled shaders to BOTH main materials for Cycles QA!
    enable_backface_culling_shader(mat_clu)
    enable_backface_culling_shader(mat_lak)

    # Preview-only glass & water shaders on _Win & _Wtr (applied AFTER clean FBX export & .blend save!)
    mat_win = bpy.data.materials.new("QA_WinGlass")
    mat_win.use_nodes = True
    nt = mat_win.node_tree
    bsdf_w = nt.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.09, 0.27, 0.30, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.08
    bsdf_w.inputs["Specular IOR Level"].default_value = 0.85
    enable_backface_culling_shader(mat_win)
    clu_w.data.materials.append(mat_win)

    mat_wtr = bpy.data.materials.new("QA_FurongWater")
    mat_wtr.use_nodes = True
    nt_w = mat_wtr.node_tree
    nt_w.nodes.clear()
    out_w = nt_w.nodes.new("ShaderNodeOutputMaterial")
    bsdf_wt = nt_w.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_wt.inputs["Base Color"].default_value = (0.14, 0.28, 0.16, 1.0)
    bsdf_wt.inputs["Roughness"].default_value = 0.05
    bsdf_wt.inputs["IOR"].default_value = 1.333
    bsdf_wt.inputs["Alpha"].default_value = 0.72
    noise_w = nt_w.nodes.new("ShaderNodeTexNoise")
    noise_w.inputs["Scale"].default_value = 2.6
    noise_w.inputs["Detail"].default_value = 4.0
    bump_w = nt_w.nodes.new("ShaderNodeBump")
    bump_w.inputs["Strength"].default_value = 0.05
    nt_w.links.new(noise_w.outputs["Fac"], bump_w.inputs["Height"])
    nt_w.links.new(bump_w.outputs["Normal"], bsdf_wt.inputs["Normal"])
    nt_w.links.new(bsdf_wt.outputs["BSDF"], out_w.inputs["Surface"])
    enable_backface_culling_shader(mat_wtr)
    lak_wtr.data.materials.append(mat_wtr)

    # Hide LOD1/LOD2 for hero views
    for o in (clu1, clu2, lak1, lak2):
        o.hide_render = True
    for o in (clu0, clu_w, lak0, lak_wtr):
        o.hide_render = False

    # Sky & Sunlight
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("QA_Sky")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.95
    wbg.inputs["Color"].default_value = (0.58, 0.76, 0.95, 1.0)
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    sun_d = bpy.data.lights.new("QA_Sun", type="SUN")
    sun_d.energy = 4.2
    sun_d.color = (1.0, 0.96, 0.89)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    sun.rotation_euler = (math.radians(46), math.radians(10), math.radians(52))
    scene.collection.objects.link(sun)

    # Lush subtle campus terrain backdrop plane strictly BELOW Z=0.0m (-0.04m)
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(20.0, 10.0, -0.04))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("QA_CampusGrass")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.24, 0.36, 0.19, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.94
    gnd.data.materials.append(gm)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim(loc, tgt, lens=35.0, rx=1800, ry=1080, ortho=False, ortho_scale=300.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam_d.type = "ORTHO" if ortho else "PERSP"
        cam_d.lens = lens
        cam_d.ortho_scale = ortho_scale
        cam_d.clip_end = 5000.0
        scene.render.resolution_x = rx
        scene.render.resolution_y = ry

    # 1. Classic XMU Postcard View: Looking West across Furong Lake toward Songen Tower + 4 Jiageng Wings!
    sun.rotation_euler = (math.radians(44), math.radians(12), math.radians(65))
    aim((152.0, -24.0, 32.0), (-48.0, 26.0, 24.0), lens=27.0)
    scene.render.filepath = str(PREVIEW_DIR / "p5_u2_01_east_across_furong_lake.png")
    bpy.ops.render.render(write_still=True)

    # 2. Dual-Panel Hero Closeup: Left = Songen Double-Eave Crown + Turrets + Swallowtail Ridge;
    #                             Right = Songen East Maroon Portal + Mint Glass Canopy + '頌恩樓' & Bilingual Sign!
    tmp_crown = PREVIEW_DIR / "_tmp_crown.png"
    tmp_portal = PREVIEW_DIR / "_tmp_portal.png"
    sun.rotation_euler = (math.radians(42), math.radians(10), math.radians(58))
    aim((-10.0, 2.0, 68.5), (-64.0, 36.0, 72.5), lens=48.0, rx=1000, ry=1080)
    scene.render.filepath = str(tmp_crown)
    bpy.ops.render.render(write_still=True)

    # Shift portal closeup camera cleanly south of the flagpole line so the flagpole never crosses the sign!
    aim((-22.0, 17.5, 9.8), (-48.0, 33.5, 8.2), lens=44.0, rx=1000, ry=1080)
    scene.render.filepath = str(tmp_portal)
    bpy.ops.render.render(write_still=True)

    # Stitch side-by-side cleanly
    def stitch_lr(paths: list[Path], out_path: Path):
        arrs = []
        href = 0
        for p in paths:
            im = bpy.data.images.load(str(p), check_existing=False)
            w_, h_ = im.size[0], im.size[1]
            buf = np.empty(w_ * h_ * 4, dtype=np.float32)
            im.pixels.foreach_get(buf)
            bpy.data.images.remove(im)
            arrs.append(buf.reshape(h_, w_, 4))
            href = h_
        div = np.full((href, 8, 4), (0.14, 0.16, 0.18, 1.0), dtype=np.float32)
        combo = np.concatenate([arrs[0], div, arrs[1]], axis=1)
        out_im = bpy.data.images.new("StitchedP5U2", width=combo.shape[1], height=combo.shape[0], alpha=False)
        out_im.pixels.foreach_set(combo.ravel())
        out_im.filepath_raw = str(out_path)
        out_im.file_format = "PNG"
        out_im.save()
        bpy.data.images.remove(out_im)
        for p in paths:
            p.unlink(missing_ok=True)

    stitch_lr([tmp_crown, tmp_portal], PREVIEW_DIR / "p5_u2_02_songen_crown_plaque_closeup.png")

    # 3. West / Southwest Plaza Aerial showing ALL 5 Buildings (1..5), Full Songen Crown, Split Gables & Cloisters!
    sun.rotation_euler = (math.radians(46), math.radians(-12), math.radians(-52))
    aim((-225.0, -96.0, 86.0), (-50.0, 22.0, 28.0), lens=25.0)
    scene.render.filepath = str(PREVIEW_DIR / "p5_u2_03_jiageng_wings_west_plaza.png")
    bpy.ops.render.render(write_still=True)

    # 4. Furong Lake Aerial Detail: FULL Lake + SE Circular Viewing Platform + Peninsula + Boulders + West Terrace!
    sun.rotation_euler = (math.radians(48), math.radians(10), math.radians(38))
    aim((128.0, -142.0, 122.0), (96.0, -4.0, 1.0), lens=26.0)
    scene.render.filepath = str(PREVIEW_DIR / "p5_u2_04_furong_lake_aerial_detail.png")
    bpy.ops.render.render(write_still=True)

    # 5. Orthographic Top-Down Campus Overlay WITH XMUCampusBase.fbx Imported (Proves 0 Road/Walkway Overlap!)
    bpy.ops.import_scene.fbx(filepath=str(CAMPUS_BASE_FBX))
    base_objs = [o for o in bpy.context.scene.objects if o.name.startswith("XMUCampusBase")]
    for bo in base_objs:
        bpy.context.view_layer.objects.active = bo
        bo.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        # Apply XMUCampusBase's actual BaseColor texture so roads, brick walkways & plazas show crisp contrast!
        bmat = bpy.data.materials.new("QA_CampusBaseTex")
        bmat.use_nodes = True
        bnt = bmat.node_tree
        btex = bnt.nodes.new("ShaderNodeTexImage")
        btex.image = bpy.data.images.load(
            str(PROJECT_ROOT / "04_ProjectFiles" / "XMUCampusBase" / "XMUCampusBase_BaseColor.png"),
            check_existing=True,
        )
        bnt.links.new(btex.outputs["Color"], bnt.nodes["Principled BSDF"].inputs["Base Color"])
        bnt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
        bo.data.materials.clear()
        bo.data.materials.append(bmat)

    sun.rotation_euler = (math.radians(22), math.radians(8), math.radians(20))
    aim((38.0, 20.0, 420.0), (38.0, 20.0, 0.0), rx=1800, ry=1400, ortho=True, ortho_scale=345.0)
    scene.render.filepath = str(PREVIEW_DIR / "p5_u2_05_topdown_campus_overlay.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered all 5 backface-culled Cycles QA PNGs to {PREVIEW_DIR}")


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================

def main():
    OUT_CLUSTER_DIR.mkdir(parents=True, exist_ok=True)
    OUT_LAKE_DIR.mkdir(parents=True, exist_ok=True)
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    bp = json.loads(BLUEPRINT_JSON.read_text(encoding="utf-8"))
    items = {it["id"]: it for it in bp["items"]}

    # 1. Verify textures strictly (emis_max == 0, mask_B_max == 0)
    c_emis, c_maskb = verify_textures_strict(CLUSTER_NAME, OUT_CLUSTER_DIR)
    l_emis, l_maskb = verify_textures_strict(LAKE_NAME, OUT_LAKE_DIR)

    # 2. Reset Blender & load XMUCampusBase.fbx BVH clearance guard
    bpy.ops.wm.read_factory_settings(use_empty=True)
    guard = CampusBaseGuard(CAMPUS_BASE_FBX)

    mat_clu = make_cs2_material(CLUSTER_NAME, OUT_CLUSTER_DIR)
    mat_lak = make_cs2_material(LAKE_NAME, OUT_LAKE_DIR)

    # ------------------------------------------------------------------
    # BUILD ASSET 1: XMUSongenCluster (LOD0 + _Win + LOD1 + LOD2)
    # ------------------------------------------------------------------
    print("\n=== Building XMUSongenCluster (5 Jiageng Hero Towers + Cloisters + Plaza) ===")
    clu_bms = []
    bmw_clu = bmesh.new()
    uvw_clu = bmw_clu.loops.layers.uv.new("UVMap")

    wings_spec = [
        ("b-baoxinliying", "PLAQUE_BAOXIN"),
        ("b-chengfeng",    "PLAQUE_CHENGFENG"),
        ("b-156122783",    "PLAQUE_ZUYING"),
        ("b-156122773",    "PLAQUE_ZHONGMINGXUAN"),
    ]
    for lod in (0, 1, 2):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        build_songen_tower(bm, uv, bmw_clu if lod == 0 else None, uvw_clu if lod == 0 else None, items["b-songen"], lod)
        for wid, pkey in wings_spec:
            build_jiageng_wing(bm, uv, bmw_clu if lod == 0 else None, uvw_clu if lod == 0 else None, items[wid], pkey, lod)
        build_cloisters_plazas_and_flagpole(bm, uv, items, guard, lod)
        clu_bms.append(bm)

    clu_ov0 = guard.count_mesh_overlaps(clu_bms[0])
    print(f"[CLEARANCE] XMUSongenCluster LOD0 ground overlaps vs XMUCampusBase = {clu_ov0}")
    assert clu_ov0 == 0, f"XMUSongenCluster has {clu_ov0} road/walkway overlaps!"

    st_c0 = audit_bmesh(CLUSTER_NAME, clu_bms[0], strict_no_down_horiz=False)
    st_cw = audit_bmesh(f"{CLUSTER_NAME}_Win", bmw_clu, strict_no_down_horiz=False)
    st_c1 = audit_bmesh(f"{CLUSTER_NAME}_LOD1", clu_bms[1], strict_no_down_horiz=False)
    st_c2 = audit_bmesh(f"{CLUSTER_NAME}_LOD2", clu_bms[2], strict_no_down_horiz=False)

    c_lod1_pct = st_c1["faces"] / max(st_c0["faces"], 1) * 100.0
    assert st_c0["verts"] < 42000, f"XMUSongenCluster verts={st_c0['verts']} >= 42,000!"
    assert c_lod1_pct < 48.0, f"XMUSongenCluster LOD1={c_lod1_pct:.1f}% >= 48%!"
    assert st_c2["faces"] < 1500, f"XMUSongenCluster LOD2 faces={st_c2['faces']} >= 1,500!"

    # ------------------------------------------------------------------
    # BUILD ASSET 2: XMUSongenLake (LOD0 + _Wtr + LOD1 + LOD2)
    # ------------------------------------------------------------------
    print("\n=== Building XMUSongenLake (Furong Lake w177695044 + Viewing Platform + Peninsula + Boulders) ===")
    lak_bms = []
    water_pts = None
    for lod in (0, 1, 2):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        wp = build_furong_lake_lod(bm, uv, items["w177695044"], guard, lod)
        if lod == 0:
            water_pts = wp
        lak_bms.append(bm)

    lak_ov0 = guard.count_mesh_overlaps(lak_bms[0])
    print(f"[CLEARANCE] XMUSongenLake LOD0 ground overlaps vs XMUCampusBase = {lak_ov0}")
    assert lak_ov0 == 0, f"XMUSongenLake has {lak_ov0} road/walkway overlaps!"

    st_l0 = audit_bmesh(LAKE_NAME, lak_bms[0], strict_no_down_horiz=True)
    st_l1 = audit_bmesh(f"{LAKE_NAME}_LOD1", lak_bms[1], strict_no_down_horiz=True)
    st_l2 = audit_bmesh(f"{LAKE_NAME}_LOD2", lak_bms[2], strict_no_down_horiz=True)

    l_lod1_pct = st_l1["faces"] / max(st_l0["faces"], 1) * 100.0
    assert st_l0["verts"] < 42000, f"XMUSongenLake verts={st_l0['verts']} >= 42,000!"
    assert l_lod1_pct < 48.0, f"XMUSongenLake LOD1={l_lod1_pct:.1f}% >= 48%!"
    assert st_l2["faces"] < 1500, f"XMUSongenLake LOD2 faces={st_l2['faces']} >= 1,500!"

    # Remove temporary XMUCampusBase guard object BEFORE creating & saving clean export scene!
    guard.cleanup()

    # 3. Create Final Origin-(0,0,0) Blender Objects
    clu0 = make_obj_from_bm(CLUSTER_NAME, clu_bms[0], mat_clu)
    clu_w = make_obj_from_bm(f"{CLUSTER_NAME}_Win", bmw_clu, None)
    clu1 = make_obj_from_bm(f"{CLUSTER_NAME}_LOD1", clu_bms[1], mat_clu)
    clu2 = make_obj_from_bm(f"{CLUSTER_NAME}_LOD2", clu_bms[2], mat_clu)

    lak0 = make_obj_from_bm(LAKE_NAME, lak_bms[0], mat_lak)
    lak_wtr, wtr_v, wtr_f = build_water_mesh(water_pts, f"{LAKE_NAME}_Wtr")
    lak1 = make_obj_from_bm(f"{LAKE_NAME}_LOD1", lak_bms[1], mat_lak)
    lak2 = make_obj_from_bm(f"{LAKE_NAME}_LOD2", lak_bms[2], mat_lak)

    # Strict Material Assertions
    for o, exp_m in [(clu0, CLUSTER_NAME), (clu1, CLUSTER_NAME), (clu2, CLUSTER_NAME),
                     (lak0, LAKE_NAME), (lak1, LAKE_NAME), (lak2, LAKE_NAME)]:
        assert len(o.data.materials) == 1 and o.data.materials[0].name == exp_m
    assert len(clu_w.data.materials) == 0, "XMUSongenCluster_Win MUST have 0 materials!"
    assert len(lak_wtr.data.materials) == 0, "XMUSongenLake_Wtr MUST have 0 materials!"

    # 4. Export ALL CS2 FBXs & settings.json
    export_cs2_fbx(clu0, OUT_CLUSTER_DIR / f"{CLUSTER_NAME}.fbx")
    export_cs2_fbx(clu_w, OUT_CLUSTER_DIR / f"{CLUSTER_NAME}_Win.fbx")
    export_cs2_fbx(clu1, OUT_CLUSTER_DIR / f"{CLUSTER_NAME}_LOD1.fbx")
    export_cs2_fbx(clu2, OUT_CLUSTER_DIR / f"{CLUSTER_NAME}_LOD2.fbx")
    write_settings_json(CLUSTER_NAME, OUT_CLUSTER_DIR)

    export_cs2_fbx(lak0, OUT_LAKE_DIR / f"{LAKE_NAME}.fbx")
    export_cs2_fbx(lak_wtr, OUT_LAKE_DIR / f"{LAKE_NAME}_Wtr.fbx")
    export_cs2_fbx(lak1, OUT_LAKE_DIR / f"{LAKE_NAME}_LOD1.fbx")
    export_cs2_fbx(lak2, OUT_LAKE_DIR / f"{LAKE_NAME}_LOD2.fbx")
    write_settings_json(LAKE_NAME, OUT_LAKE_DIR)

    # 5. Save clean origin-(0,0,0) Master .blend BEFORE Cycles preview overrides!
    for o in (clu1, clu2, lak1, lak2):
        o.hide_viewport = True
        o.hide_render = True
    blend_path = BLEND_DIR / "P5_U2_Songen_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[SAVED] {blend_path}")

    metrics = {
        "XMUSongenCluster": {
            "lod0": st_c0, "win": st_cw, "lod1": st_c1, "lod2": st_c2,
            "lod1_pct": round(c_lod1_pct, 1),
            "emis_max": c_emis, "mask_B_max": c_maskb,
            "base_overlaps": clu_ov0,
        },
        "XMUSongenLake": {
            "lod0": st_l0, "wtr_verts": wtr_v, "wtr_faces": wtr_f,
            "lod1": st_l1, "lod2": st_l2,
            "lod1_pct": round(l_lod1_pct, 1),
            "emis_max": l_emis, "mask_B_max": l_maskb,
            "base_overlaps": lak_ov0,
        },
    }
    print("=== METRICS_JSON_BEGIN ===")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))
    print("=== METRICS_JSON_END ===")

    # 6. Render all 5 Backface-Culled Cycles QA Previews!
    render_5_qa_previews(clu0, clu_w, clu1, clu2, mat_clu, lak0, lak_wtr, lak1, lak2, mat_lak)


if __name__ == "__main__":
    main()
