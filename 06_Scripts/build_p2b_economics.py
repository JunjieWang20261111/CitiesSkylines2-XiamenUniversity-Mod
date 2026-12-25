"""
Xiamen University (CS2) — Phase 2B Hero Landmark: School of Economics Complex
=============================================================================
Builds the complete multi-wing 1:1 architectural hero asset `XMUSchoolOfEconomics`
(厦门大学经济学院大楼 / 经济楼, blueprint id `b-409154035`, local footprint
~117.6m x 68.1m x 24.4m fitting STRICTLY inside the 118.6m x 69.3m blueprint
envelope with >=3.9m clearance to Yixuan Hall and >35m to Chemistry Building!).

Exports (all to 04_ProjectFiles/XMUSchoolOfEconomics/):
  - XMUSchoolOfEconomics.fbx       (LOD0 detailed architecture, 1 material)
  - XMUSchoolOfEconomics_Win.fbx   (ZERO materials, CS2 3D parallax windows)
  - XMUSchoolOfEconomics_Gls.fbx   (ZERO materials, CS2 transparent glazing for skybridges & atrium skylight)
  - XMUSchoolOfEconomics_LOD1.fbx  (<50% LOD0 faces, full landmark silhouette)
  - XMUSchoolOfEconomics_LOD2.fbx  (<220 faces, crisp distant silhouette)
  - settings.json                  (CS2 sharedAssets LOD1/LOD2 texture mapping)

Saves master .blend & 5 Cycles Backface-Culled QA renders to:
  - 02_Blender_Models/P2B_SchoolOfEconomics/XMUSchoolOfEconomics_Master.blend
  - 02_Blender_Models/P2B_SchoolOfEconomics/previews/qa_01..05_*.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p2b_economics.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry

ASSET_NAME = "XMUSchoolOfEconomics"

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P2B_SchoolOfEconomics"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME

# Shift from blueprint-anchor local frame (b-409154035 centroid) to exact ground center (0, 0, 0)
# Blueprint local spans X_bp: [-57.4, +60.2] (mid +1.40), Y_bp: [-31.9, +36.2] (mid +2.15)
CX_SHIFT = 1.40
CY_SHIFT = 2.15

# =============================================================================
# UV ATLAS REGIONS (matching generate_p2b_economics_textures.py with safe pad!)
# Note: Image py=0..2048 maps to Blender v=1.0..0.0 (v = 1 - py/2048)
# =============================================================================
UV = {
    # Row 0 (v: 0.75..1.00)
    "WHITE_STUCCO":          (0.006, 0.756, 0.244, 0.994),
    "RED_BRICK":             (0.256, 0.756, 0.494, 0.994),
    "ROOF_JIAGENG_TILE":     (0.506, 0.756, 0.744, 0.994),
    "WHITE_STONE_BLOCKS":    (0.756, 0.756, 0.994, 0.994),
    # Row 1 (v: 0.50..0.75)
    "GABLE_PLAQUE_MAIN":     (0.004, 0.504, 0.246, 0.746),
    "PORTICO_PLAQUE_FRIEZE": (0.254, 0.629, 0.621, 0.746),
    "ROOF_ECONOMICS_GARDEN": (0.254, 0.504, 0.621, 0.621),
    "WEST_PROW_PLAQUE_VERT": (0.629, 0.504, 0.746, 0.746),
    "QUOIN_PILASTER":        (0.754, 0.504, 0.871, 0.746),
    "GREEN_ROOF_DECK":       (0.879, 0.506, 0.994, 0.744),
    # Row 2 (v: 0.25..0.50)
    "TERRACOTTA_TERRACE":    (0.006, 0.256, 0.244, 0.494),
    "COURTYARD_PAVING":      (0.256, 0.256, 0.494, 0.494),
    "COURTYARD_GREENERY":    (0.506, 0.256, 0.744, 0.494),
    "DARK_STEEL_FRAME":      (0.756, 0.256, 0.994, 0.494),
    # Row 3 (v: 0.00..0.25)
    "WHITE_CORNICE_TRIM":    (0.006, 0.006, 0.244, 0.244),
    "CRIMSON_COPING":        (0.256, 0.006, 0.494, 0.244),
    "ENTRANCE_LOBBY_WARM":   (0.506, 0.006, 0.744, 0.244),
    "LOD_FACADE_BAND":       (0.754, 0.004, 0.871, 0.246),
    "COURTYARD_SOFFIT":      (0.879, 0.006, 0.994, 0.244),
}


def bp_pt(x: float, y: float, z: float = 0.0) -> tuple[float, float, float]:
    """Convert blueprint-aligned local (x, y, z) to origin-centered Blender coords."""
    return (x - CX_SHIFT, y - CY_SHIFT, z)


def bp_xy(x: float, y: float) -> tuple[float, float]:
    return (x - CX_SHIFT, y - CY_SHIFT)


# =============================================================================
# LOW-LEVEL ANALYTICALLY OUTWARD CCW GEOMETRY PRIMITIVES
# =============================================================================
def map_face_uv(face, uv_layer, key: str, flip_u: bool = False, explicit_uvs=None):
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    if explicit_uvs is not None:
        for loop, (fu, fv) in zip(face.loops, explicit_uvs):
            if flip_u:
                fu = 1.0 - fu
            loop[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
        return

    n = face.normal
    verts = [l.vert.co for l in face.loops]
    if abs(n.z) > 0.70:
        xs = [p.x for p in verts]
        ys = [p.y for p in verts]
        mnx, mxx = min(xs), max(xs)
        mny, mxy = min(ys), max(ys)
        rx = max(mxx - mnx, 0.01)
        ry = max(mxy - mny, 0.01)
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
        # Right-handed horizontal tangent: viewer facing against normal sees +T to the RIGHT!
        # Since normal = (nx, ny, 0), vector pointing viewer's RIGHT is (-ny, nx, 0)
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


def add_quad(bm, uv_layer, p0, p1, p2, p3, key: str, explicit_uvs=None, flip_u: bool = False):
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, key, flip_u=flip_u, explicit_uvs=explicit_uvs)
    return f


def add_tri(bm, uv_layer, p0, p1, p2, key: str, explicit_uvs=None):
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, key, explicit_uvs=explicit_uvs)
    return f


def add_quad_oriented(bm, uv_layer, p0, p1, p2, p3, desired_n: Vector, key: str, explicit_uvs=None):
    """Guarantees outward normal aligned with desired_n (zero chance of inverted winding!)."""
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.dot(desired_n) < 0:
        p0, p1, p2, p3 = p0, p3, p2, p1
        if explicit_uvs is not None:
            explicit_uvs = [explicit_uvs[0], explicit_uvs[3], explicit_uvs[2], explicit_uvs[1]]
    return add_quad(bm, uv_layer, p0, p1, p2, p3, key, explicit_uvs=explicit_uvs)


def add_tri_oriented(bm, uv_layer, p0, p1, p2, desired_n: Vector, key: str, explicit_uvs=None):
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    if n.dot(desired_n) < 0:
        p1, p2 = p2, p1
        if explicit_uvs is not None:
            explicit_uvs = [explicit_uvs[0], explicit_uvs[2], explicit_uvs[1]]
    return add_tri(bm, uv_layer, p0, p1, p2, key, explicit_uvs=explicit_uvs)


def add_box_bp(bm, uv_layer, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
               wall_key: str, top_key: str | None = None, bot_key: str | None = None,
               skip_top: bool = False, skip_bot: bool = True,
               wall_keys_senw: tuple[str, str, str, str] | None = None):
    """Blueprint-coord axis-aligned box with strictly outward CCW faces."""
    if top_key is None:
        top_key = wall_key
    if bot_key is None:
        bot_key = wall_key
    ks = wall_keys_senw if wall_keys_senw else (wall_key, wall_key, wall_key, wall_key)
    bx0, by0 = bp_xy(x0, y0)
    bx1, by1 = bp_xy(x1, y1)
    b = [bm.verts.new((bx0, by0, z0)), bm.verts.new((bx1, by0, z0)),
         bm.verts.new((bx1, by1, z0)), bm.verts.new((bx0, by1, z0))]
    t = [bm.verts.new((bx0, by0, z1)), bm.verts.new((bx1, by0, z1)),
         bm.verts.new((bx1, by1, z1)), bm.verts.new((bx0, by1, z1))]
    # South (-Y), East (+X), North (+Y), West (-X)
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


def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def add_prism_bp(bm, uv_layer, poly_bp: list[tuple[float, float]], z0: float, z1: float,
                 wall_key: str, top_key: str, skip_top: bool = False, add_bot: bool = False,
                 bot_key: str | None = None):
    """Extrude ANY convex or concave 2D polygon in blueprint coords with exact tessellate_polygon caps."""
    pts = [bp_xy(x, y) for x, y in poly_bp]
    if signed_area_2d(pts) < 0:
        pts.reverse()
    n = len(pts)
    bv = [bm.verts.new((x, y, z0)) for x, y in pts]
    tv = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bv[i], bv[j], tv[j], tv[i]))
        f.normal_update()
        map_face_uv(f, uv_layer, wall_key)

    loop2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop2d])
    if not skip_top:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        mnx, mxx = min(xs), max(xs); mny, mxy = min(ys), max(ys)
        rx, ry = max(mxx - mnx, 0.01), max(mxy - mny, 0.01)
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
            map_face_uv(f, uv_layer, bk)


def add_submesh_quad(bm_sub, uv_sub, p0, p1, p2, p3, desired_n: Vector | None = None):
    """Add an outward-facing quad with strictly 0..1 UVs to _Win or _Gls (ZERO materials!)."""
    if desired_n is not None:
        v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
        if (v1 - v0).cross(v2 - v0).dot(desired_n) < 0:
            p0, p1, p2, p3 = p0, p3, p2, p1
    vs = [bm_sub.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm_sub.faces.new(vs)
    f.normal_update()
    for loop, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_sub].uv = uv
    return f


def add_parapet_rim_bp(bm, uv_layer, x0: float, x1: float, y0: float, y1: float,
                       z_deck: float, h_para: float = 0.95, thick: float = 0.42,
                       wall_key: str = "WHITE_STUCCO", coping_key: str = "CRIMSON_COPING"):
    """Build crisp 4-sided raised roof parapet + dark-red coping around a flat roof deck."""
    zt = z_deck + h_para
    # South, North, West, East parapet walls
    add_box_bp(bm, uv_layer, x0, x1, y0, y0 + thick, z_deck, zt, wall_key, top_key=coping_key)
    add_box_bp(bm, uv_layer, x0, x1, y1 - thick, y1, z_deck, zt, wall_key, top_key=coping_key)
    add_box_bp(bm, uv_layer, x0, x0 + thick, y0 + thick, y1 - thick, z_deck, zt, wall_key, top_key=coping_key)
    add_box_bp(bm, uv_layer, x1 - thick, x1, y0 + thick, y1 - thick, z_deck, zt, wall_key, top_key=coping_key)
    # Thin overhanging terracotta/crimson coping cap
    add_box_bp(bm, uv_layer, x0 - 0.06, x1 + 0.06, y0 - 0.06, y0 + thick + 0.06, zt, zt + 0.14, coping_key, coping_key, skip_bot=False)
    add_box_bp(bm, uv_layer, x0 - 0.06, x1 + 0.06, y1 - thick - 0.06, y1 + 0.06, zt, zt + 0.14, coping_key, coping_key, skip_bot=False)
    add_box_bp(bm, uv_layer, x0 - 0.06, x0 + thick + 0.06, y0 + thick, y1 - thick, zt, zt + 0.14, coping_key, coping_key, skip_bot=False)
    add_box_bp(bm, uv_layer, x1 - thick - 0.06, x1 + 0.06, y0 + thick, y1 - thick, zt, zt + 0.14, coping_key, coping_key, skip_bot=False)


# =============================================================================
# SPECIALTY ARCHITECTURAL HELPERS (ARCHES, CURVED MINNAN GABLE, FACADE BAYS)
# =============================================================================
def add_semicircular_arch_wall_y(bm, uv_layer, x_left: float, x_right: float,
                                 y_front: float, y_back: float,
                                 z_spring: float, z_top: float,
                                 wall_key: str = "WHITE_STONE_BLOCKS",
                                 trim_key: str = "WHITE_CORNICE_TRIM",
                                 segs: int = 10, front_dir: str = "-Y",
                                 add_archivolt: bool = True):
    """
    Build a true solid semicircular arch spandrel spanning [x_left, x_right] along X,
    with depth [y_front, y_back], curving from z_spring up by radius R=(x_right-x_left)/2.
    Uses strictly convex vertical spandrel quads -> 100% outward CCW normals, zero holes!
    """
    cx = 0.5 * (x_left + x_right)
    R = 0.5 * (x_right - x_left)
    pts_arc = []
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / segs)  # pi (left) -> 0 (right)
        pts_arc.append((cx + R * math.cos(ang), z_spring + R * math.sin(ang)))

    for i in range(segs):
        xa0, za0 = pts_arc[i]
        xa1, za1 = pts_arc[i + 1]
        # Front face (-Y)
        add_quad_oriented(
            bm, uv_layer,
            bp_pt(xa0, y_front, za0), bp_pt(xa1, y_front, za1),
            bp_pt(xa1, y_front, z_top), bp_pt(xa0, y_front, z_top),
            Vector((0, -1, 0)), wall_key
        )
        # Back face (+Y)
        add_quad_oriented(
            bm, uv_layer,
            bp_pt(xa1, y_back, za1), bp_pt(xa0, y_back, za0),
            bp_pt(xa0, y_back, z_top), bp_pt(xa1, y_back, z_top),
            Vector((0, 1, 0)), wall_key
        )
        # Underside curved arch intrados (normal points INWARD toward arch center (cx, z_spring))
        xm, zm = 0.5 * (xa0 + xa1), 0.5 * (za0 + za1)
        inward_n = Vector((cx - xm, 0.0, z_spring - zm)).normalized()
        add_quad_oriented(
            bm, uv_layer,
            bp_pt(xa0, y_front, za0), bp_pt(xa0, y_back, za0),
            bp_pt(xa1, y_back, za1), bp_pt(xa1, y_front, za1),
            inward_n, trim_key
        )
        # Projecting front archivolt molding ring (on -Y)
        if add_archivolt:
            dr_out = 0.22
            dy_out = -0.10 if front_dir == "-Y" else 0.10
            ym_face = y_front if front_dir == "-Y" else y_back
            ang0 = math.pi * (1.0 - i / segs)
            ang1 = math.pi * (1.0 - (i + 1) / segs)
            xo0, zo0 = cx + (R + dr_out) * math.cos(ang0), z_spring + (R + dr_out) * math.sin(ang0)
            xo1, zo1 = cx + (R + dr_out) * math.cos(ang1), z_spring + (R + dr_out) * math.sin(ang1)
            zo0, zo1 = min(zo0, z_top), min(zo1, z_top)
            n_dir = Vector((0, -1, 0)) if front_dir == "-Y" else Vector((0, 1, 0))
            add_quad_oriented(
                bm, uv_layer,
                bp_pt(xa0, ym_face + dy_out, za0), bp_pt(xa1, ym_face + dy_out, za1),
                bp_pt(xo1, ym_face + dy_out, zo1), bp_pt(xo0, ym_face + dy_out, zo0),
                n_dir, trim_key
            )
            # Outer rim side of archivolt
            out_n = Vector((0.5 * (xo0 + xo1) - cx, 0.0, 0.5 * (zo0 + zo1) - z_spring)).normalized()
            add_quad_oriented(
                bm, uv_layer,
                bp_pt(xo0, ym_face, zo0), bp_pt(xo1, ym_face, zo1),
                bp_pt(xo1, ym_face + dy_out, zo1), bp_pt(xo0, ym_face + dy_out, zo0),
                out_n, trim_key
            )


def add_semicircular_arch_wall_x(bm, uv_layer, y_south: float, y_north: float,
                                 x_west: float, x_east: float,
                                 z_spring: float, z_top: float,
                                 wall_key: str = "WHITE_STONE_BLOCKS",
                                 trim_key: str = "WHITE_CORNICE_TRIM",
                                 segs: int = 8):
    """Side arch spandrel along Y (for East & West open sides of the 3-Arch Portico!)."""
    cy = 0.5 * (y_south + y_north)
    R = 0.5 * (y_north - y_south)
    pts_arc = []
    for i in range(segs + 1):
        ang = math.pi * (1.0 - i / segs)
        pts_arc.append((cy + R * math.cos(ang), z_spring + R * math.sin(ang)))
    for i in range(segs):
        ya0, za0 = pts_arc[i]
        ya1, za1 = pts_arc[i + 1]
        add_quad_oriented(bm, uv_layer,
                          bp_pt(x_west, ya0, za0), bp_pt(x_west, ya1, za1),
                          bp_pt(x_west, ya1, z_top), bp_pt(x_west, ya0, z_top),
                          Vector((-1, 0, 0)), wall_key)
        add_quad_oriented(bm, uv_layer,
                          bp_pt(x_east, ya1, za1), bp_pt(x_east, ya0, za0),
                          bp_pt(x_east, ya0, z_top), bp_pt(x_east, ya1, z_top),
                          Vector((1, 0, 0)), wall_key)
        ym, zm = 0.5 * (ya0 + ya1), 0.5 * (za0 + za1)
        inward_n = Vector((0.0, cy - ym, z_spring - zm)).normalized()
        add_quad_oriented(bm, uv_layer,
                          bp_pt(x_west, ya0, za0), bp_pt(x_east, ya0, za0),
                          bp_pt(x_east, ya1, za1), bp_pt(x_west, ya1, za1),
                          inward_n, trim_key)


def minnan_curved_gable_profile(hw: float, z_base: float, h_gable: float) -> list[tuple[float, float]]:
    """
    Signature XMU School of Economics curved ogee-stepped Minnan gable profile
    (verified directly against 02_经济楼正面全景.webp & 03_入口斜视.jpg!).
    Returns monotonically increasing (u_local, z) from -hw to +hw.
    """
    # Right-side control points (u_norm in [0..1], z_norm in [0..1])
    half_pts = [
        (0.00, 1.000),  # Sharp central peak
        (0.18, 0.800),  # Pitched upper slope
        (0.35, 0.610),  # Shoulder top
        (0.39, 0.540),  # Crisp classical step notch
        (0.49, 0.520),  # Outer shoulder
        (0.60, 0.340),  # Concave ogee sweep mid-upper
        (0.74, 0.210),  # Concave ogee sweep mid-lower
        (0.88, 0.145),  # Corner step inside
        (0.92, 0.145),
        (1.00, 0.145),  # Corner pier top
    ]
    left_pts = [(-u * hw, z_base + zn * h_gable) for u, zn in reversed(half_pts[1:])]
    right_pts = [(u * hw, z_base + zn * h_gable) for u, zn in half_pts]
    return left_pts + right_pts


def add_curved_gable_y(bm, uv_layer, cx: float, y_front: float, y_back: float,
                       hw: float, z_base: float, h_gable: float,
                       front_key: str, back_key: str = "WHITE_STUCCO",
                       rim_key: str = "WHITE_CORNICE_TRIM",
                       add_plaque_uv: bool = True):
    """
    Build a thick 3D Minnan curved white-stone gable facing -Y (front) & +Y (back),
    with a crisp projecting stepped coping rim tracing the entire curved silhouette!
    """
    prof = minnan_curved_gable_profile(hw, z_base, h_gable)
    z_top = z_base + h_gable

    for i in range(len(prof) - 1):
        lx0, z0 = prof[i]
        lx1, z1 = prof[i + 1]
        x0, x1 = cx + lx0, cx + lx1
        u0 = (lx0 + hw) / (2.0 * hw)
        u1 = (lx1 + hw) / (2.0 * hw)
        v_top0 = (z0 - z_base) / h_gable
        v_top1 = (z1 - z_base) / h_gable

        # Front face (-Y): map strictly across full plaque [0..1, 0..1] if plaque!
        uvs_f = [(u0, 0.0), (u1, 0.0), (u1, v_top1), (u0, v_top0)] if add_plaque_uv else None
        add_quad_oriented(
            bm, uv_layer,
            bp_pt(x0, y_front, z_base), bp_pt(x1, y_front, z_base),
            bp_pt(x1, y_front, z1), bp_pt(x0, y_front, z0),
            Vector((0, -1, 0)), front_key, explicit_uvs=uvs_f
        )
        # Back face (+Y)
        add_quad_oriented(
            bm, uv_layer,
            bp_pt(x1, y_back, z_base), bp_pt(x0, y_back, z_base),
            bp_pt(x0, y_back, z0), bp_pt(x1, y_back, z1),
            Vector((0, 1, 0)), back_key
        )
        # Projecting stepped white stone coping rim along the curved top silhouette!
        dx, dz = x1 - x0, z1 - z0
        seg_l = math.hypot(dx, dz)
        if seg_l > 1e-4:
            # Outward normal in XZ plane pointing UP-OUTWARD
            nx, nz = -dz / seg_l, dx / seg_l
            if nz < 0:
                nx, nz = -nx, -nz
            rim_t = 0.24
            xo0, zo0 = x0 + nx * rim_t, z0 + nz * rim_t
            xo1, zo1 = x1 + nx * rim_t, z1 + nz * rim_t
            yf_r, yb_r = y_front - 0.16, y_back + 0.16
            # Coping top edge
            add_quad_oriented(bm, uv_layer,
                              bp_pt(xo0, yf_r, zo0), bp_pt(xo1, yf_r, zo1),
                              bp_pt(xo1, yb_r, zo1), bp_pt(xo0, yb_r, zo0),
                              Vector((nx, 0, nz)), rim_key)
            # Coping front fascia
            add_quad_oriented(bm, uv_layer,
                              bp_pt(x0, yf_r, z0), bp_pt(x1, yf_r, z1),
                              bp_pt(xo1, yf_r, zo1), bp_pt(xo0, yf_r, zo0),
                              Vector((0, -1, 0)), rim_key)
            # Coping back fascia
            add_quad_oriented(bm, uv_layer,
                              bp_pt(x1, yb_r, z1), bp_pt(x0, yb_r, z0),
                              bp_pt(xo0, yb_r, zo0), bp_pt(xo1, yb_r, zo1),
                              Vector((0, 1, 0)), rim_key)
            # Coping front underside soffit
            add_quad_oriented(bm, uv_layer,
                              bp_pt(x0, y_front, z0), bp_pt(x1, y_front, z1),
                              bp_pt(x1, yf_r, z1), bp_pt(x0, yf_r, z0),
                              Vector((-nx, 0, -nz)), rim_key)

    # Close left & right vertical corner piers of the gable
    add_quad_oriented(bm, uv_layer,
                      bp_pt(cx - hw, y_back, z_base), bp_pt(cx - hw, y_front, z_base),
                      bp_pt(cx - hw, y_front, prof[0][1]), bp_pt(cx - hw, y_back, prof[0][1]),
                      Vector((-1, 0, 0)), back_key)
    add_quad_oriented(bm, uv_layer,
                      bp_pt(cx + hw, y_front, z_base), bp_pt(cx + hw, y_back, z_base),
                      bp_pt(cx + hw, y_back, prof[-1][1]), bp_pt(cx + hw, y_front, prof[-1][1]),
                      Vector((1, 0, 0)), back_key)


def add_curved_gable_west_x(bm, uv_layer, x_west: float, x_east: float, cy: float,
                            hw: float, z_base: float, h_gable: float,
                            wall_key: str = "WHITE_STUCCO", rim_key: str = "WHITE_CORNICE_TRIM"):
    """Curved white Minnan gable facing -X (West end of North Courtyard Bar, seen in Photo 06!)."""
    prof = minnan_curved_gable_profile(hw, z_base, h_gable)
    for i in range(len(prof) - 1):
        ly0, z0 = prof[i]
        ly1, z1 = prof[i + 1]
        y0, y1 = cy + ly0, cy + ly1
        add_quad_oriented(bm, uv_layer,
                          bp_pt(x_west, y1, z_base), bp_pt(x_west, y0, z_base),
                          bp_pt(x_west, y0, z0), bp_pt(x_west, y1, z1),
                          Vector((-1, 0, 0)), wall_key)
        add_quad_oriented(bm, uv_layer,
                          bp_pt(x_east, y0, z_base), bp_pt(x_east, y1, z_base),
                          bp_pt(x_east, y1, z1), bp_pt(x_east, y0, z0),
                          Vector((1, 0, 0)), wall_key)
        dy, dz = y1 - y0, z1 - z0
        sl = math.hypot(dy, dz)
        if sl > 1e-4:
            ny, nz = -dz / sl, dy / sl
            if nz < 0:
                ny, nz = -ny, -nz
            rim_t = 0.22
            yo0, zo0 = y0 + ny * rim_t, z0 + nz * rim_t
            yo1, zo1 = y1 + ny * rim_t, z1 + nz * rim_t
            xw_r, xe_r = x_west - 0.16, x_east + 0.16
            add_quad_oriented(bm, uv_layer,
                              bp_pt(xw_r, yo0, zo0), bp_pt(xw_r, yo1, zo1),
                              bp_pt(xe_r, yo1, zo1), bp_pt(xe_r, yo0, zo0),
                              Vector((0, ny, nz)), rim_key)
            add_quad_oriented(bm, uv_layer,
                              bp_pt(xw_r, y1, z1), bp_pt(xw_r, y0, z0),
                              bp_pt(xw_r, yo0, zo0), bp_pt(xw_r, yo1, zo1),
                              Vector((-1, 0, 0)), rim_key)
            add_quad_oriented(bm, uv_layer,
                              bp_pt(xe_r, y0, z0), bp_pt(xe_r, y1, z1),
                              bp_pt(xe_r, yo1, zo1), bp_pt(xe_r, yo0, zo0),
                              Vector((1, 0, 0)), rim_key)


def add_banded_facade_detail(bm, uv_layer, bm_win, uv_win,
                             p_start: tuple[float, float], p_end: tuple[float, float],
                             out_n_xy: tuple[float, float],
                             z_floors: list[float], floor_h: float = 3.1,
                             bay_step: float = 3.4,
                             spandrel_key: str = "RED_BRICK",
                             pilaster_key: str = "WHITE_STUCCO",
                             lod: int = 0,
                             arched_ground_floor: bool = False,
                             ground_z0: float = 0.65, ground_z1: float = 4.65):
    """
    Dress ANY vertical facade segment (axis-aligned OR diagonal!) with authentic
    XMU School of Economics architectural detailing:
      - Horizontal white stone floor belt courses
      - Warm red-brick horizontal spandrel bands under each upper window strip
      - Crisp projecting white vertical pilasters & thin dark steel window frames
      - Real zero-material _Win parallax window quads (LOD0 only!)
      - Optional 1F semicircular arched windows (South Main Wing!)
    """
    sx, sy = p_start
    ex, ey = p_end
    dx, dy = ex - sx, ey - sy
    length = math.hypot(dx, dy)
    if length < 1.5:
        return
    tx, ty = dx / length, dy / length
    nx, ny = out_n_xy
    nl = math.hypot(nx, ny)
    nx, ny = nx / nl, ny / nl
    out_v = Vector((nx, ny, 0.0))

    def pt_at(s: float, off: float, z: float):
        return bp_pt(sx + tx * s + nx * off, sy + ty * s + ny * off, z)

    def add_strip_box(s0: float, s1: float, o0: float, o1: float, z0: float, z1: float, key: str):
        """Shared-8-vertex solid strip box (5 visible faces, 2.5x fewer vertices than 5 separate quads!)."""
        p000 = pt_at(s0, o0, z0); p100 = pt_at(s1, o0, z0)
        p110 = pt_at(s1, o1, z0); p010 = pt_at(s0, o1, z0)
        p001 = pt_at(s0, o0, z1); p101 = pt_at(s1, o0, z1)
        p111 = pt_at(s1, o1, z1); p011 = pt_at(s0, o1, z1)
        vs = [bm.verts.new(p) for p in (p000, p100, p110, p010, p001, p101, p111, p011)]
        # Verify front face (3,2,6,7) normal vs out_v to guarantee CCW regardless of tangent sign
        t_cross = (Vector(p110) - Vector(p010)).cross(Vector(p111) - Vector(p010))
        flip = t_cross.dot(out_v) < 0
        quads = [
            ((3, 2, 6, 7), out_v),                 # Front
            ((4, 5, 6, 7), Vector((0, 0, 1))),     # Top
            ((3, 2, 1, 0), Vector((0, 0, -1))),    # Bot
            ((0, 3, 7, 4), Vector((-tx, -ty, 0))), # Left
            ((2, 1, 5, 6), Vector((tx, ty, 0))),   # Right
        ]
        for idxs, dn in quads:
            a, b, c, d = idxs
            if flip:
                a, b, c, d = a, d, c, b
            # Double-check analytical dot product
            n_check = (vs[b].co - vs[a].co).cross(vs[c].co - vs[a].co)
            if n_check.dot(dn) < 0:
                b, d = d, b
            f = bm.faces.new((vs[a], vs[b], vs[c], vs[d]))
            f.normal_update()
            map_face_uv(f, uv_layer, key)

    n_bays = max(1, int(round(length / bay_step)))
    actual_step = length / n_bays

    # 1F Semicircular Arched Windows (South Main Wing ground floor!)
    if arched_ground_floor and lod == 0:
        # Red-brick plinth strip along ground base
        add_strip_box(0.0, length, 0.0, 0.06, 0.0, ground_z0, "RED_BRICK")
        # Bold white belt cornice above 1F
        add_strip_box(0.0, length, 0.0, 0.24, ground_z1 - 0.18, ground_z1 + 0.18, "WHITE_CORNICE_TRIM")
        for bi in range(n_bays):
            sc = (bi + 0.5) * actual_step
            ww = min(2.05, actual_step * 0.62)
            s_l, s_r = sc - ww * 0.5, sc + ww * 0.5
            z_sill = ground_z0 + 0.45
            z_spr = ground_z1 - 1.35
            R = ww * 0.5
            # Sill & vertical jamb moldings
            add_strip_box(s_l - 0.12, s_r + 0.12, 0.0, 0.12, z_sill - 0.12, z_sill, "WHITE_CORNICE_TRIM")
            add_strip_box(s_l - 0.10, s_l, 0.0, 0.09, z_sill, z_spr, "WHITE_CORNICE_TRIM")
            add_strip_box(s_r, s_r + 0.10, 0.0, 0.09, z_sill, z_spr, "WHITE_CORNICE_TRIM")
            # Arched window stone surround (6 segments)
            segs_w = 6
            for k in range(segs_w):
                a0 = math.pi * (1.0 - k / segs_w)
                a1 = math.pi * (1.0 - (k + 1) / segs_w)
                si0, zi0 = sc + R * math.cos(a0), z_spr + R * math.sin(a0)
                si1, zi1 = sc + R * math.cos(a1), z_spr + R * math.sin(a1)
                so0, zo0 = sc + (R + 0.14) * math.cos(a0), z_spr + (R + 0.14) * math.sin(a0)
                so1, zo1 = sc + (R + 0.14) * math.cos(a1), z_spr + (R + 0.14) * math.sin(a1)
                add_quad_oriented(bm, uv_layer, pt_at(si0, 0.09, zi0), pt_at(si1, 0.09, zi1),
                                  pt_at(so1, 0.09, zo1), pt_at(so0, 0.09, zo0), out_v, "WHITE_CORNICE_TRIM")
            # Parallax _Win quad filling the arched bay (plus upper transom strip)
            if bm_win is not None:
                add_submesh_quad(bm_win, uv_win,
                                 pt_at(s_l + 0.02, 0.04, z_sill + 0.02),
                                 pt_at(s_r - 0.02, 0.04, z_sill + 0.02),
                                 pt_at(s_r - 0.02, 0.04, z_spr + R * 0.72),
                                 pt_at(s_l + 0.02, 0.04, z_spr + R * 0.72), out_v)
            # Crisp dark steel vertical & horizontal muntins over glass
            add_strip_box(sc - 0.03, sc + 0.03, 0.04, 0.07, z_sill, z_spr + R * 0.72, "DARK_STEEL_FRAME")
            add_strip_box(s_l, s_r, 0.04, 0.07, z_spr - 0.04, z_spr + 0.04, "DARK_STEEL_FRAME")

    # Continuous vertical structural pilasters across ALL upper floors (1 box per pier instead of per-floor!)
    pil_w = 0.44
    if lod == 0 and z_floors:
        z_pil_bot = z_floors[0]
        z_pil_top = z_floors[-1] + floor_h
        for bi in range(n_bays + 1):
            sp = bi * actual_step
            p_l = max(0.0, sp - pil_w * 0.5)
            p_r = min(length, sp + pil_w * 0.5)
            if p_r > p_l + 0.05:
                add_strip_box(p_l, p_r, 0.0, 0.20, z_pil_bot, z_pil_top, pilaster_key)

    # Upper floors: signature white horizontal cornice + red-brick spandrel band + continuous _Win window strips!
    for zf in z_floors:
        z_sp_bot = zf
        z_sp_top = zf + 0.96
        z_win_bot = z_sp_top + 0.08
        z_win_top = zf + floor_h - 0.24
        # Continuous warm red-brick spandrel band (proud by 0.04m — crisp color separation!)
        if lod <= 1:
            add_strip_box(0.0, length, 0.0, 0.04, z_sp_bot, z_sp_top, spandrel_key)
        # Crisp white sill band above brick spandrel
        if lod == 0:
            add_strip_box(0.0, length, 0.0, 0.14, z_sp_top, z_win_bot + 0.04, "WHITE_CORNICE_TRIM")
        # Projecting floor cornice at top of bay
        if lod <= 1:
            add_strip_box(0.0, length, 0.0, 0.16 if lod == 0 else 0.12, z_win_top, zf + floor_h, "WHITE_CORNICE_TRIM")
        # Continuous slim horizontal transom bar across all windows of this floor (1 shared box!)
        if lod == 0 and bm_win is not None:
            add_strip_box(0.0, length, 0.04, 0.08, z_win_top - 0.48, z_win_top - 0.42, "DARK_STEEL_FRAME")

        # Window strips per bay
        for bi in range(n_bays):
            s0 = bi * actual_step
            s1 = (bi + 1) * actual_step
            ws0 = s0 + pil_w * 0.5 + 0.04
            ws1 = s1 - pil_w * 0.5 - 0.04
            if ws1 > ws0 + 0.4:
                if lod == 0 and bm_win is not None:
                    # True CS2 _Win parallax window quad!
                    add_submesh_quad(bm_win, uv_win,
                                     pt_at(ws0, 0.04, z_win_bot),
                                     pt_at(ws1, 0.04, z_win_bot),
                                     pt_at(ws1, 0.04, z_win_top),
                                     pt_at(ws0, 0.04, z_win_top), out_v)
                    # Slim center vertical mullion bar (single outward quad to keep vertex count super lean!)
                    sm = 0.5 * (ws0 + ws1)
                    add_quad_oriented(bm, uv_layer,
                                      pt_at(sm - 0.035, 0.075, z_win_bot), pt_at(sm + 0.035, 0.075, z_win_bot),
                                      pt_at(sm + 0.035, 0.075, z_win_top), pt_at(sm - 0.035, 0.075, z_win_top),
                                      out_v, "DARK_STEEL_FRAME")
                elif lod == 1:
                    # Crisp baked window-strip band for LOD1 (no _Win at distance!)
                    add_quad_oriented(bm, uv_layer,
                                      pt_at(ws0, 0.05, z_win_bot), pt_at(ws1, 0.05, z_win_bot),
                                      pt_at(ws1, 0.05, z_win_top), pt_at(ws0, 0.05, z_win_top),
                                      out_v, "DARK_STEEL_FRAME")


# =============================================================================
# MASTER ARCHITECTURAL BUILDER (ALL 6 INTERLOCKING ZONES, LOD0 / LOD1 / LOD2)
# =============================================================================
def build_economics_complex(bm, uv_layer, bm_win, uv_win, bm_gls, uv_gls, lod: int = 0):
    """
    Construct the complete XMU School of Economics Complex inside blueprint b-409154035:
      Zone 1: Old Classical Courtyard Complex (South/West/North/East bars + Palm Courtyard)
      Zone 2: Iconic 6-Story Central Gable Tower ("經濟樓") + Grand 3-Arch Portico
      Zone 3: East Chamfered Terracotta Terrace Podium + Skylight Atrium + Glass Skybridges
      Zone 4: North Modern Wing ("ECONOMICS" Roof Garden) + NE Stepped Square Annex
      Zone 5: West Curved-Corner White-Stone Prow ("經/濟/樓") + NW Diagonal Red-Brick Wing
              + Jiageng Orange-Red Pitched Roofs + Circular Drum Rotunda Tower
    """

    # =========================================================================
    # LOD2 ULTRA-LEAN DISTANT SILHOUETTE (< 220 FACES!)
    # =========================================================================
    if lod == 2:
        # 1. South Main Wing (West & East of central tower)
        add_box_bp(bm, uv_layer, -56.4, -19.0, -26.2, -16.8, 0.0, 15.2, "LOD_FACADE_BAND", "GREEN_ROOF_DECK")
        add_box_bp(bm, uv_layer, -7.0, 16.0, -26.2, -16.8, 0.0, 15.2, "LOD_FACADE_BAND", "GREEN_ROOF_DECK")
        # 2. Central Gable Tower + Pitched Orange-Red Roof + 3-Arch Portico block
        add_box_bp(bm, uv_layer, -19.0, -7.0, -27.8, -16.2, 0.0, 19.0, "WHITE_STUCCO", "ROOF_JIAGENG_TILE", skip_top=True)
        # Pitched gable roof on Central Tower (6 faces)
        add_quad_oriented(bm, uv_layer, bp_pt(-19.2, -28.0, 19.0), bp_pt(-19.2, -16.0, 19.0),
                          bp_pt(-13.0, -16.0, 24.1), bp_pt(-13.0, -28.0, 24.1), Vector((-0.7, 0, 0.7)), "ROOF_JIAGENG_TILE")
        add_quad_oriented(bm, uv_layer, bp_pt(-6.8, -16.0, 19.0), bp_pt(-6.8, -28.0, 19.0),
                          bp_pt(-13.0, -28.0, 24.1), bp_pt(-13.0, -16.0, 24.1), Vector((0.7, 0, 0.7)), "ROOF_JIAGENG_TILE")
        add_tri_oriented(bm, uv_layer, bp_pt(-19.0, -27.8, 19.0), bp_pt(-7.0, -27.8, 19.0), bp_pt(-13.0, -27.8, 24.1),
                         Vector((0, -1, 0)), "GABLE_PLAQUE_MAIN")
        add_tri_oriented(bm, uv_layer, bp_pt(-7.0, -16.2, 19.0), bp_pt(-19.0, -16.2, 19.0), bp_pt(-13.0, -16.2, 24.1),
                         Vector((0, 1, 0)), "WHITE_STUCCO")
        # Portico block
        add_box_bp(bm, uv_layer, -20.2, -5.8, -31.4, -27.8, 0.0, 6.2, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM")
        # 3. West Courtyard Wing & North Courtyard Bar
        add_box_bp(bm, uv_layer, -55.5, -44.0, -16.8, 5.6, 0.0, 15.2, "LOD_FACADE_BAND", "GREEN_ROOF_DECK")
        add_box_bp(bm, uv_layer, -54.5, 8.5, -3.5, 5.8, 0.0, 15.6, "LOD_FACADE_BAND", "GREEN_ROOF_DECK")
        add_box_bp(bm, uv_layer, 4.0, 16.0, -16.8, -3.5, 0.0, 10.5, "WHITE_STUCCO", "GREEN_ROOF_DECK")
        # 4. East Chamfered Terracotta Podium
        add_prism_bp(bm, uv_layer, [(16.0, -17.0), (35.0, -17.0), (42.0, -9.0), (42.0, 14.0), (8.5, 14.0), (8.5, -3.5), (16.0, -3.5)],
                     0.0, 8.8, "LOD_FACADE_BAND", "TERRACOTTA_TERRACE")
        # 5. North ECONOMICS Wing + NE Stepped Annex
        add_box_bp(bm, uv_layer, -11.5, 42.5, 20.2, 35.8, 0.0, 18.6, "LOD_FACADE_BAND", "TERRACOTTA_TERRACE")
        add_quad_oriented(bm, uv_layer, bp_pt(-2.0, 23.6, 18.7), bp_pt(33.5, 23.6, 18.7),
                          bp_pt(33.5, 32.4, 18.7), bp_pt(-2.0, 32.4, 18.7), Vector((0, 0, 1)),
                          "ROOF_ECONOMICS_GARDEN", explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        add_box_bp(bm, uv_layer, 42.5, 60.0, 14.2, 35.8, 0.0, 19.6, "LOD_FACADE_BAND", "TERRACOTTA_TERRACE")
        # Skybridge links
        add_box_bp(bm, uv_layer, -11.0, -4.5, 5.8, 20.2, 7.6, 14.8, "DARK_STEEL_FRAME", "WHITE_CORNICE_TRIM", skip_bot=False)
        add_box_bp(bm, uv_layer, 35.8, 41.8, 14.0, 20.2, 7.6, 14.8, "DARK_STEEL_FRAME", "WHITE_CORNICE_TRIM", skip_bot=False)
        # 6. West Curved Prow Bar + NW Diagonal Pitched Roof Wing
        add_box_bp(bm, uv_layer, -57.2, -12.0, 8.4, 19.2, 0.0, 18.6, "WHITE_STONE_BLOCKS", "ROOF_JIAGENG_TILE",
                   wall_keys_senw=("RED_BRICK", "RED_BRICK", "RED_BRICK", "WEST_PROW_PLAQUE_VERT"))
        # Simple pitched roof over West Prow Bar
        add_quad_oriented(bm, uv_layer, bp_pt(-57.4, 8.2, 18.6), bp_pt(-11.8, 8.2, 18.6),
                          bp_pt(-11.8, 13.8, 21.8), bp_pt(-55.0, 13.8, 21.8), Vector((0, -0.5, 0.85)), "ROOF_JIAGENG_TILE")
        add_quad_oriented(bm, uv_layer, bp_pt(-11.8, 19.4, 18.6), bp_pt(-57.4, 19.4, 18.6),
                          bp_pt(-55.0, 13.8, 21.8), bp_pt(-11.8, 13.8, 21.8), Vector((0, 0.5, 0.85)), "ROOF_JIAGENG_TILE")
        # NW Diagonal Wing prism + hipped terracotta roof
        nw_poly = [(-48.0, 19.2), (-12.0, 19.2), (-12.0, 35.6), (-24.5, 35.8)]
        add_prism_bp(bm, uv_layer, nw_poly, 0.0, 18.6, "RED_BRICK", "ROOF_JIAGENG_TILE", skip_top=True)
        # Peak ridge for NW Diagonal Wing
        rp0, rp1 = bp_pt(-35.0, 25.0, 22.8), bp_pt(-14.5, 29.5, 22.8)
        nw_b = [bp_pt(x, y, 18.6) for x, y in nw_poly]
        add_quad_oriented(bm, uv_layer, nw_b[0], nw_b[1], rp1, rp0, Vector((0, -0.5, 0.85)), "ROOF_JIAGENG_TILE")
        add_tri_oriented(bm, uv_layer, nw_b[1], nw_b[2], rp1, Vector((0.8, 0, 0.6)), "ROOF_JIAGENG_TILE")
        add_quad_oriented(bm, uv_layer, nw_b[2], nw_b[3], rp0, rp1, Vector((0, 0.5, 0.85)), "ROOF_JIAGENG_TILE")
        add_tri_oriented(bm, uv_layer, nw_b[3], nw_b[0], rp0, Vector((-0.6, 0.6, 0.5)), "ROOF_JIAGENG_TILE")
        return

    # =========================================================================
    # ZONE 1: OLD MAIN CLASSICAL COURTYARD COMPLEX (LOD0 & LOD1)
    # =========================================================================
    H_MAIN = 15.2  # 4 stories (1F 4.65m + 2F/3F/4F @ 3.1m + frieze/cornice)
    Z_FL_MAIN = [4.85, 7.95, 11.05]

    # 1A. South Main Wing — West Flanking Bar (-55.5..-19.0) & East Flanking Bar (-7.0..+16.0)
    add_box_bp(bm, uv_layer, -55.5, -19.0, -26.2, -16.8, 0.0, H_MAIN, "WHITE_STUCCO", "GREEN_ROOF_DECK")
    add_box_bp(bm, uv_layer, -7.0, 16.0, -26.2, -16.8, 0.0, H_MAIN, "WHITE_STUCCO", "GREEN_ROOF_DECK")

    # SW Projecting Arch-Relief Pavilion (seen clearly on bottom-right of Photo 06!)
    add_box_bp(bm, uv_layer, -56.8, -46.8, -26.8, -16.8, 0.0, H_MAIN + 0.5, "WHITE_STUCCO", "GREEN_ROOF_DECK")
    if lod == 0:
        # Signature giant semicircular white decorative arch relief on the SW Pavilion's West face (Photo 06!)
        add_box_bp(bm, uv_layer, -56.95, -56.8, -26.8, -16.8, 0.0, 10.2, "RED_BRICK", "WHITE_CORNICE_TRIM")
        add_box_bp(bm, uv_layer, -57.05, -56.8, -26.8, -25.4, 0.0, H_MAIN + 0.5, "QUOIN_PILASTER", "WHITE_CORNICE_TRIM")
        add_box_bp(bm, uv_layer, -57.05, -56.8, -18.2, -16.8, 0.0, H_MAIN + 0.5, "QUOIN_PILASTER", "WHITE_CORNICE_TRIM")
        add_box_bp(bm, uv_layer, -57.04, -56.8, -26.8, -16.8, 10.2, 10.55, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
        # Bold projecting white-stone semicircular arch band + recessed lunette spokes (Photo 06 right!)
        cy_sw = -21.8
        for k in range(10):
            a0 = math.pi * (1.0 - k / 10)
            a1 = math.pi * (1.0 - (k + 1) / 10)
            y_in0, z_in0 = cy_sw + 3.0 * math.cos(a0), 10.55 + 3.0 * math.sin(a0)
            y_in1, z_in1 = cy_sw + 3.0 * math.cos(a1), 10.55 + 3.0 * math.sin(a1)
            y_ou0, z_ou0 = cy_sw + 3.65 * math.cos(a0), 10.55 + 3.65 * math.sin(a0)
            y_ou1, z_ou1 = cy_sw + 3.65 * math.cos(a1), 10.55 + 3.65 * math.sin(a1)
            add_quad_oriented(bm, uv_layer,
                              bp_pt(-57.08, y_in1, z_in1), bp_pt(-57.08, y_in0, z_in0),
                              bp_pt(-57.08, y_ou0, z_ou0), bp_pt(-57.08, y_ou1, z_ou1),
                              Vector((-1, 0, 0)), "WHITE_CORNICE_TRIM")
            # Shadowed arch lip edge
            add_quad_oriented(bm, uv_layer,
                              bp_pt(-56.80, y_in0, z_in0), bp_pt(-56.80, y_in1, z_in1),
                              bp_pt(-57.08, y_in1, z_in1), bp_pt(-57.08, y_in0, z_in0),
                              Vector((0, cy_sw - 0.5*(y_in0+y_in1), 10.55 - 0.5*(z_in0+z_in1))).normalized(), "WHITE_STONE_BLOCKS")
        # Central vertical decorative white mullion on SW Pavilion
        add_box_bp(bm, uv_layer, -57.06, -56.8, cy_sw - 0.28, cy_sw + 0.28, 0.0, 13.8, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
        # Parapet rims on South Wings
        add_parapet_rim_bp(bm, uv_layer, -56.8, -19.0, -26.8, -16.8, H_MAIN, 0.85, 0.40)
        add_parapet_rim_bp(bm, uv_layer, -7.0, 16.0, -26.2, -16.8, H_MAIN, 0.85, 0.40)

    # Detailed South Main Facade (1F semicircular arched windows + 2F-4F red-brick spandrel horizontal bands!)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-46.5, -26.2), (-19.2, -26.2), (0, -1),
                             Z_FL_MAIN, 3.1, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod, arched_ground_floor=True)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-6.8, -26.2), (15.6, -26.2), (0, -1),
                             Z_FL_MAIN, 3.1, 3.2, "RED_BRICK", "WHITE_STUCCO", lod=lod, arched_ground_floor=True)
    # SW Pavilion South face
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-56.4, -26.8), (-47.0, -26.8), (0, -1),
                             Z_FL_MAIN, 3.1, 3.1, "RED_BRICK", "WHITE_STUCCO", lod=lod, arched_ground_floor=True)
    # Courtyard-facing North faces of South Wings
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-19.2, -16.8), (-44.0, -16.8), (0, 1),
                             [0.85] + Z_FL_MAIN, 3.1, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (4.0, -16.8), (-6.8, -16.8), (0, 1),
                             [0.85] + Z_FL_MAIN, 3.1, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    # SE End Wall facing East
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (16.0, -26.0), (16.0, -17.0), (1, 0),
                             [0.85] + Z_FL_MAIN, 3.1, 3.0, "RED_BRICK", "WHITE_STUCCO", lod=lod)

    # 1B. West Courtyard Wing (-55.5..-44.0, Y: -16.8..+5.6)
    add_box_bp(bm, uv_layer, -55.5, -44.0, -16.8, 5.6, 0.0, H_MAIN, "WHITE_STUCCO", "GREEN_ROOF_DECK")
    if lod == 0:
        add_parapet_rim_bp(bm, uv_layer, -55.5, -44.0, -16.8, 5.6, H_MAIN, 0.85, 0.40)
    # West outer facade (seen in Photo 06 middle-right!)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-55.5, 5.2), (-55.5, -16.5), (-1, 0),
                             [0.85] + Z_FL_MAIN, 3.1, 3.5, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    # East courtyard-facing facade
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-44.0, -16.4), (-44.0, -3.8), (1, 0),
                             [0.85] + Z_FL_MAIN, 3.1, 3.2, "RED_BRICK", "WHITE_STUCCO", lod=lod)

    # 1C. North Courtyard Bar (-54.5..+8.5, Y: -3.5..+5.8) — with iconic West curved gable & green flat roof!
    add_box_bp(bm, uv_layer, -54.5, -8.0, -3.5, 5.8, 0.0, H_MAIN + 0.4, "WHITE_STUCCO", "GREEN_ROOF_DECK")
    add_box_bp(bm, uv_layer, -8.0, 8.5, -3.5, 7.6, 0.0, H_MAIN + 1.4, "WHITE_STUCCO", "GREEN_ROOF_DECK")
    if lod == 0:
        add_parapet_rim_bp(bm, uv_layer, -54.5, -8.0, -3.5, 5.8, H_MAIN + 0.4, 0.85, 0.40)
        add_parapet_rim_bp(bm, uv_layer, -8.0, 8.5, -3.5, 7.6, H_MAIN + 1.4, 0.90, 0.42)
        # Signature West Curved Minnan Gable on North Courtyard Bar (Photo 06 center-right!)
        add_box_bp(bm, uv_layer, -54.9, -54.4, -3.5, 5.8, 0.0, H_MAIN + 0.4, "RED_BRICK", "WHITE_CORNICE_TRIM")
        add_box_bp(bm, uv_layer, -55.05, -54.4, -0.35, 2.65, 0.0, H_MAIN + 0.4, "WHITE_STUCCO", "WHITE_CORNICE_TRIM")
        add_curved_gable_west_x(bm, uv_layer, -54.9, -53.8, 1.15, 4.65, H_MAIN + 0.4, 4.4)
        # Deep modernist white colonnade fins on the North Courtyard Bar's South facade (Photo 04 left!)
        n_fins = 14
        for fi in range(n_fins + 1):
            fx = -43.8 + fi * (47.5 / n_fins)
            add_box_bp(bm, uv_layer, fx - 0.18, fx + 0.18, -4.35, -3.5, 0.0, H_MAIN + 0.4, "WHITE_STUCCO", "WHITE_CORNICE_TRIM")
            add_box_bp(bm, uv_layer, fx - 0.20, fx + 0.20, -4.38, -3.5, 0.0, 0.72, "RED_BRICK", "RED_BRICK")
        # Horizontal slab spandrels connecting the colonnade fins
        for zf in [4.2, 7.6, 11.0, 14.4]:
            add_box_bp(bm, uv_layer, -44.0, 3.8, -4.32, -3.5, zf, zf + 0.55, "WHITE_STUCCO", "WHITE_CORNICE_TRIM", skip_bot=False)
    # Windows inside the North Courtyard Bar (South, North, AND East wall overlooking East Terrace!)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-43.8, -3.5), (3.8, -3.5), (0, -1),
                             [0.85] + Z_FL_MAIN, 3.1, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-8.5, 5.8), (-53.5, 5.8), (0, 1),
                             [0.85] + Z_FL_MAIN, 3.1, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (8.5, -3.2), (8.5, 7.2), (1, 0),
                             [9.2, 12.6], 3.2, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (8.2, 7.6), (-7.6, 7.6), (0, 1),
                             [9.2, 12.6], 3.2, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)

    # 1D. East Courtyard Connecting Arcade (+4.0..+16.0, Y: -16.8..-3.5) — Photo 04 background!
    # Open 2-story white colonnade bridge with raised walkway & open ground passage
    add_box_bp(bm, uv_layer, 4.0, 16.0, -16.8, -3.5, 4.4, 5.0, "WHITE_STUCCO", "COURTYARD_PAVING", skip_bot=False)
    add_box_bp(bm, uv_layer, 4.0, 16.0, -16.8, -3.5, 8.8, 10.6, "WHITE_STUCCO", "GREEN_ROOF_DECK", skip_bot=False)
    add_box_bp(bm, uv_layer, 10.2, 16.0, -16.8, -3.5, 0.0, 8.8, "WHITE_STUCCO", "GREEN_ROOF_DECK")
    for cy_col in (-15.0, -11.8, -8.5, -5.2):
        add_box_bp(bm, uv_layer, 4.2, 5.0, cy_col - 0.35, cy_col + 0.35, 0.0, 8.8, "WHITE_STUCCO", "WHITE_CORNICE_TRIM")
    # Parapet railing on open 2nd floor gallery
    add_box_bp(bm, uv_layer, 4.1, 4.4, -16.8, -3.5, 5.0, 6.05, "WHITE_STUCCO", "WHITE_CORNICE_TRIM")

    # 1E. Inner Palm Courtyard Hardscape & Planter Beds (Photo 04!)
    add_box_bp(bm, uv_layer, -44.0, 10.2, -16.8, -3.5, 0.0, 0.14, "COURTYARD_PAVING", "COURTYARD_PAVING")
    if lod == 0:
        # Raised stone-curbed lush green planter beds flanking central brick walkway
        for bx0, bx1, by0, by1 in [
            (-41.5, -24.5, -15.4, -11.6),
            (-21.5, -5.5, -15.4, -11.6),
            (-41.5, -24.5, -8.6, -5.0),
            (-21.5, -5.5, -8.6, -5.0),
            (-2.5, 2.8, -14.8, -5.6),
        ]:
            add_box_bp(bm, uv_layer, bx0, bx1, by0, by1, 0.14, 0.56, "WHITE_STONE_BLOCKS", "COURTYARD_GREENERY")
            # Sculpted low subtropical shrub hedge mounds inside each planter
            add_box_bp(bm, uv_layer, bx0 + 0.55, bx1 - 0.55, by0 + 0.45, by1 - 0.45, 0.56, 1.15, "COURTYARD_GREENERY", "COURTYARD_GREENERY")

    # =========================================================================
    # ZONE 2: ICONIC 6-STORY CENTRAL GABLE TOWER ("經濟樓") & 3-ARCH PORTICO!
    # =========================================================================
    TX0, TX1 = -19.0, -7.0     # 12.0m wide central tower
    TCX = 0.5 * (TX0 + TX1)    # -13.0m
    TY_FRONT, TY_BACK = -27.8, -16.2
    Z_TOWER_EAVE = 18.80
    H_GABLE = 5.50             # Peak at Z = 24.30m!

    # Main Central Tower shaft
    add_box_bp(bm, uv_layer, TX0, TX1, TY_FRONT, TY_BACK, 0.0, Z_TOWER_EAVE, "WHITE_STUCCO", "TERRACOTTA_TERRACE", skip_top=True)

    # Signature Checkered Red-Brick & White-Stone Corner Quoin Pilasters (Photo 02 & 03!)
    for qx0, qx1 in ((TX0 - 0.18, TX0 + 0.92), (TX1 - 0.92, TX1 + 0.18)):
        add_box_bp(bm, uv_layer, qx0, qx1, TY_FRONT - 0.24, TY_FRONT + 0.35, 0.0, Z_TOWER_EAVE + 0.25,
                   "QUOIN_PILASTER", "WHITE_CORNICE_TRIM")
        # Rear corner pilasters too
        if lod == 0:
            add_box_bp(bm, uv_layer, qx0, qx1, TY_BACK - 0.35, TY_BACK + 0.18, 0.0, Z_TOWER_EAVE,
                       "QUOIN_PILASTER", "WHITE_CORNICE_TRIM")

    # Bold horizontal white cornice band beneath the curved gable
    add_box_bp(bm, uv_layer, TX0 - 0.38, TX1 + 0.38, TY_FRONT - 0.42, TY_BACK + 0.36,
               Z_TOWER_EAVE - 0.38, Z_TOWER_EAVE + 0.12, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM", skip_bot=False)

    # Tower Upper Stories (2F, 3F, 4F with red-brick spandrels; 5F classical white pilaster attic!)
    # 3 bays: Left (-17.8..-15.4), Center (-14.7..-11.3, wider!), Right (-10.6..-8.2)
    tower_bays = [(-17.8, -15.4), (-14.7, -11.3), (-10.6, -8.2)]
    for fl_idx, zf in enumerate([6.40, 9.50, 12.60, 15.55]):
        fh_t = 3.05 if fl_idx < 3 else 2.85
        is_attic = (fl_idx == 3)
        z_sp_top = zf + (0.55 if is_attic else 0.98)
        z_wt = zf + fh_t - 0.22
        # Red-brick horizontal spandrel on 2F/3F/4F; pure crisp white stone on 5F attic (exact Photo 02/03!)
        if not is_attic:
            add_box_bp(bm, uv_layer, TX0 + 0.92, TX1 - 0.92, TY_FRONT - 0.06, TY_FRONT + 0.02,
                       zf, z_sp_top, "RED_BRICK", "WHITE_CORNICE_TRIM")
        # Horizontal white stringcourse belt
        add_box_bp(bm, uv_layer, TX0 + 0.85, TX1 - 0.85, TY_FRONT - 0.18, TY_FRONT + 0.02,
                   z_sp_top, z_sp_top + 0.14, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM", skip_bot=False)
        # Vertical classical white pilasters separating the 3 bays
        for px in (-15.05, -10.95):
            add_box_bp(bm, uv_layer, px - 0.26, px + 0.26, TY_FRONT - 0.22, TY_FRONT + 0.02,
                       zf, zf + fh_t, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
        # Extra paired classical pilasters flanking 5F attic windows (Photo 02 & 03!)
        if is_attic and lod == 0:
            for px in (-17.95, -15.32, -14.78, -11.22, -10.68, -8.05):
                add_box_bp(bm, uv_layer, px - 0.12, px + 0.12, TY_FRONT - 0.20, TY_FRONT + 0.02,
                           zf + 0.2, zf + fh_t, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
        # Windows in each of the 3 bays (front -Y and back +Y)
        for bx0, bx1 in tower_bays:
            if lod == 0 and bm_win is not None:
                add_submesh_quad(bm_win, uv_win,
                                 bp_pt(bx0, TY_FRONT - 0.04, z_sp_top + 0.16),
                                 bp_pt(bx1, TY_FRONT - 0.04, z_sp_top + 0.16),
                                 bp_pt(bx1, TY_FRONT - 0.04, z_wt),
                                 bp_pt(bx0, TY_FRONT - 0.04, z_wt), Vector((0, -1, 0)))
                add_submesh_quad(bm_win, uv_win,
                                 bp_pt(bx1, TY_BACK + 0.04, z_sp_top + 0.16),
                                 bp_pt(bx0, TY_BACK + 0.04, z_sp_top + 0.16),
                                 bp_pt(bx0, TY_BACK + 0.04, z_wt),
                                 bp_pt(bx1, TY_BACK + 0.04, z_wt), Vector((0, 1, 0)))
                # Slim dark steel window mullion cross
                bxm = 0.5 * (bx0 + bx1)
                add_box_bp(bm, uv_layer, bxm - 0.03, bxm + 0.03, TY_FRONT - 0.08, TY_FRONT - 0.03,
                           z_sp_top + 0.16, z_wt, "DARK_STEEL_FRAME")
                add_box_bp(bm, uv_layer, bx0, bx1, TY_FRONT - 0.08, TY_FRONT - 0.03,
                           z_wt - 0.45, z_wt - 0.39, "DARK_STEEL_FRAME")
            else:
                add_quad_oriented(bm, uv_layer,
                                  bp_pt(bx0, TY_FRONT - 0.05, z_sp_top + 0.16),
                                  bp_pt(bx1, TY_FRONT - 0.05, z_sp_top + 0.16),
                                  bp_pt(bx1, TY_FRONT - 0.05, z_wt),
                                  bp_pt(bx0, TY_FRONT - 0.05, z_wt), Vector((0, -1, 0)), "DARK_STEEL_FRAME")

    # Iconic Curved Minnan White-Stone Gables ("經濟樓" front + matching rear) + Orange-Red Pitched Roof!
    add_curved_gable_y(bm, uv_layer, TCX, TY_FRONT - 0.06, TY_FRONT + 0.65,
                       6.05, Z_TOWER_EAVE, H_GABLE, "GABLE_PLAQUE_MAIN", "WHITE_STUCCO", add_plaque_uv=True)
    add_curved_gable_y(bm, uv_layer, TCX, TY_BACK - 0.65, TY_BACK + 0.06,
                       6.05, Z_TOWER_EAVE, H_GABLE, "WHITE_STUCCO", "WHITE_STUCCO", add_plaque_uv=False)

    # Warm Orange-Red Jiageng Pitched Roof spanning between front & rear curved gables!
    z_rf_eave = Z_TOWER_EAVE + 0.72
    z_rf_peak = Z_TOWER_EAVE + H_GABLE - 0.30
    add_quad_oriented(bm, uv_layer,
                      bp_pt(TX0 - 0.45, TY_FRONT + 0.30, z_rf_eave),
                      bp_pt(TX0 - 0.45, TY_BACK - 0.30, z_rf_eave),
                      bp_pt(TCX, TY_BACK - 0.30, z_rf_peak),
                      bp_pt(TCX, TY_FRONT + 0.30, z_rf_peak),
                      Vector((-0.65, 0, 0.75)), "ROOF_JIAGENG_TILE")
    add_quad_oriented(bm, uv_layer,
                      bp_pt(TX1 + 0.45, TY_BACK - 0.30, z_rf_eave),
                      bp_pt(TX1 + 0.45, TY_FRONT + 0.30, z_rf_eave),
                      bp_pt(TCX, TY_FRONT + 0.30, z_rf_peak),
                      bp_pt(TCX, TY_BACK - 0.30, z_rf_peak),
                      Vector((0.65, 0, 0.75)), "ROOF_JIAGENG_TILE")
    # Roof soffit undersides & ridge beam
    add_box_bp(bm, uv_layer, TX0 - 0.45, TX0 + 0.1, TY_FRONT + 0.30, TY_BACK - 0.30,
               z_rf_eave - 0.22, z_rf_eave, "WHITE_CORNICE_TRIM", skip_bot=False)
    add_box_bp(bm, uv_layer, TX1 - 0.1, TX1 + 0.45, TY_FRONT + 0.30, TY_BACK - 0.30,
               z_rf_eave - 0.22, z_rf_eave, "WHITE_CORNICE_TRIM", skip_bot=False)
    add_box_bp(bm, uv_layer, TCX - 0.24, TCX + 0.24, TY_FRONT + 0.25, TY_BACK - 0.25,
               z_rf_peak - 0.12, z_rf_peak + 0.34, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")

    # Grand Recessed Entrance Hall Doors behind the 3-Arch Portico (Photo 02 & 03!)
    # Dark architectural wood/slate backing on LOD0/1 + native CS2 _Win glass lobby entrance quads
    # so the grand portico lobby stays 100% OFF & realistic dark glass by day and warmly ON at night!
    add_quad_oriented(bm, uv_layer,
                      bp_pt(-17.8, TY_FRONT - 0.05, 0.54), bp_pt(-8.2, TY_FRONT - 0.05, 0.54),
                      bp_pt(-8.2, TY_FRONT - 0.05, 4.55), bp_pt(-17.8, TY_FRONT - 0.05, 4.55),
                      Vector((0, -1, 0)), "ENTRANCE_LOBBY_WARM",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if lod == 0 and bm_win is not None:
        # 3 glazed portico entrance door bays + 1 wide upper transom strip in _Win.fbx (0 materials!)
        lobby_win_y = TY_FRONT - 0.09
        for lx0, lx1 in ((-17.40, -15.25), (-14.55, -11.45), (-10.75, -8.60)):
            add_submesh_quad(bm_win, uv_win,
                             bp_pt(lx0, lobby_win_y, 0.78), bp_pt(lx1, lobby_win_y, 0.78),
                             bp_pt(lx1, lobby_win_y, 3.74), bp_pt(lx0, lobby_win_y, 3.74),
                             Vector((0, -1, 0)))
            # Crisp dark steel center door stile & horizontal rail proud of _Win glass
            lxm = 0.5 * (lx0 + lx1)
            add_box_bp(bm, uv_layer, lxm - 0.04, lxm + 0.04, lobby_win_y - 0.04, lobby_win_y + 0.01,
                       0.78, 3.74, "DARK_STEEL_FRAME")
            add_box_bp(bm, uv_layer, lx0, lx1, lobby_win_y - 0.04, lobby_win_y + 0.01,
                       2.98, 3.06, "DARK_STEEL_FRAME")
        # Upper glazed lobby transom strip above the 3 entrance door bays
        add_submesh_quad(bm_win, uv_win,
                         bp_pt(-17.40, lobby_win_y, 3.90), bp_pt(-8.60, lobby_win_y, 3.90),
                         bp_pt(-8.60, lobby_win_y, 4.38), bp_pt(-17.40, lobby_win_y, 4.38),
                         Vector((0, -1, 0)))
        # Horizontal transom header bar separating doors & transom
        add_box_bp(bm, uv_layer, -17.65, -8.35, lobby_win_y - 0.05, lobby_win_y + 0.03,
                   3.74, 3.90, "DARK_STEEL_FRAME")

    # -------------------------------------------------------------------------
    # GRAND WHITE-GRANITE 3-ARCH SEMICIRCULAR ENTRANCE PORTICO!
    # -------------------------------------------------------------------------
    PX0, PX1 = -20.2, -5.8    # 14.4m wide portico
    PY_FRONT, PY_BACK = -31.4, TY_FRONT  # 3.6m deep projection
    Z_STEP = 0.54
    Z_SPR = 2.65
    Z_ARCH_TOP = 4.82
    Z_FRIEZE_TOP = 6.18

    # 3-Step Warm Terracotta Granite Podium Stairs (reaching Y = -31.9m, strictly inside envelope!)
    add_box_bp(bm, uv_layer, PX0 - 0.55, PX1 + 0.55, PY_FRONT - 0.55, PY_BACK + 0.1, 0.0, 0.18, "TERRACOTTA_TERRACE", "TERRACOTTA_TERRACE")
    add_box_bp(bm, uv_layer, PX0 - 0.30, PX1 + 0.30, PY_FRONT - 0.30, PY_BACK + 0.1, 0.18, 0.36, "TERRACOTTA_TERRACE", "TERRACOTTA_TERRACE")
    add_box_bp(bm, uv_layer, PX0 - 0.06, PX1 + 0.06, PY_FRONT - 0.06, PY_BACK + 0.1, 0.36, Z_STEP, "TERRACOTTA_TERRACE", "TERRACOTTA_TERRACE")

    # 4 Sturdy Square Rusticated White-Granite Piers (wider center span, flanking side spans!)
    # Piers at: [-20.2..-19.2], [-15.8..-14.8], [-11.2..-10.2], [-6.8..-5.8]
    pier_xs = [(-20.2, -19.2), (-15.8, -14.8), (-11.2, -10.2), (-6.8, -5.8)]
    for xpa, xpb in pier_xs:
        add_box_bp(bm, uv_layer, xpa, xpb, PY_FRONT, PY_FRONT + 0.96, Z_STEP, Z_ARCH_TOP, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM")
        # Stepped pier plinth base & molded classical capital
        add_box_bp(bm, uv_layer, xpa - 0.12, xpb + 0.12, PY_FRONT - 0.12, PY_FRONT + 1.08, Z_STEP, Z_STEP + 0.34, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
        add_box_bp(bm, uv_layer, xpa - 0.12, xpb + 0.12, PY_FRONT - 0.12, PY_FRONT + 1.08, Z_SPR - 0.22, Z_SPR + 0.06, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM", skip_bot=False)

    # Rear engaged corner piers meeting the Central Tower wall
    for xpa, xpb in ((-20.2, -19.2), (-6.8, -5.8)):
        add_box_bp(bm, uv_layer, xpa, xpb, PY_BACK - 0.65, PY_BACK + 0.10, Z_STEP, Z_ARCH_TOP, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM")

    # 3 True Semicircular Front Arches (Left 3.4m, Center 3.6m, Right 3.4m)
    arch_spans = [(-19.2, -15.8), (-14.8, -11.2), (-10.2, -6.8)]
    for ax0, ax1 in arch_spans:
        add_semicircular_arch_wall_y(bm, uv_layer, ax0, ax1, PY_FRONT, PY_FRONT + 0.96,
                                     Z_SPR, Z_ARCH_TOP, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM",
                                     segs=10 if lod == 0 else 6, add_archivolt=(lod == 0))
    # Side Semicircular Arches (West & East open sides of the Portico!)
    add_semicircular_arch_wall_x(bm, uv_layer, PY_FRONT + 0.96, PY_BACK - 0.65, PX0, PX0 + 0.85,
                                 Z_SPR, Z_ARCH_TOP, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM", segs=8 if lod == 0 else 5)
    add_semicircular_arch_wall_x(bm, uv_layer, PY_FRONT + 0.96, PY_BACK - 0.65, PX1 - 0.85, PX1,
                                 Z_SPR, Z_ARCH_TOP, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM", segs=8 if lod == 0 else 5)

    # Portico Ceiling Soffit (facing -Z with warm architectural downlights!) & Entablature Frieze Block
    add_box_bp(bm, uv_layer, PX0, PX1, PY_FRONT, PY_BACK, Z_ARCH_TOP, Z_FRIEZE_TOP,
               "WHITE_STUCCO", "TERRACOTTA_TERRACE", bot_key="COURTYARD_SOFFIT", skip_bot=False)
    # Dedicated High-Res Front Plaque Banner: "廈門大學經濟學院 / SCHOOL OF ECONOMICS"
    # Centered cleanly over the central arch (5.6m x 1.24m -> ~4.5:1 matches exact Photo 02/03 proportions!)
    add_quad_oriented(bm, uv_layer,
                      bp_pt(TCX - 2.8, PY_FRONT - 0.04, Z_ARCH_TOP + 0.06),
                      bp_pt(TCX + 2.8, PY_FRONT - 0.04, Z_ARCH_TOP + 0.06),
                      bp_pt(TCX + 2.8, PY_FRONT - 0.04, Z_FRIEZE_TOP - 0.06),
                      bp_pt(TCX - 2.8, PY_FRONT - 0.04, Z_FRIEZE_TOP - 0.06),
                      Vector((0, -1, 0)), "PORTICO_PLAQUE_FRIEZE",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Subtle granite corner pedestals flanking the front portico steps (Photo 02 stone lion plinths!)
    if lod == 0:
        for sx_ped in (PX0 - 0.25, PX1 + 0.25):
            add_box_bp(bm, uv_layer, sx_ped - 0.35, sx_ped + 0.35, PY_FRONT - 0.35, PY_FRONT + 0.35,
                       Z_STEP, Z_STEP + 0.85, "WHITE_STONE_BLOCKS", "WHITE_CORNICE_TRIM")
    # Stepped Classical Portico Cornice & Roof Parapet
    add_box_bp(bm, uv_layer, PX0 - 0.28, PX1 + 0.28, PY_FRONT - 0.28, PY_BACK + 0.05,
               Z_FRIEZE_TOP, Z_FRIEZE_TOP + 0.28, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM", skip_bot=False)
    add_box_bp(bm, uv_layer, PX0 - 0.14, PX1 + 0.14, PY_FRONT - 0.14, PY_BACK + 0.05,
               Z_FRIEZE_TOP + 0.28, Z_FRIEZE_TOP + 0.56, "WHITE_STUCCO", "WHITE_CORNICE_TRIM")

    # =========================================================================
    # ZONE 3: EAST CHAMFERED TERRACE PODIUM, SKYLIGHT ATRIUM & GLASS SKYBRIDGES
    # =========================================================================
    # Strictly obeys b-409154035 chamfer (+35,-17) -> (+42,-9) -> (+42,+14) => >=3.9m clear of Yixuan!
    H_PODIUM = 8.8
    east_poly = [(16.0, -17.0), (35.0, -17.0), (42.0, -9.0), (42.0, 14.0), (8.5, 14.0), (8.5, -3.5), (16.0, -3.5)]
    add_prism_bp(bm, uv_layer, east_poly, 0.0, H_PODIUM, "WHITE_STUCCO", "TERRACOTTA_TERRACE")

    # Detailed East & South facades of the East Podium
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (16.2, -17.0), (34.8, -17.0), (0, -1),
                             [0.85, 4.4], 3.4, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (42.0, -8.8), (42.0, 13.6), (1, 0),
                             [0.85, 4.4], 3.4, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    # Chamfered SE diagonal facade facing Yixuan gap
    ch_dx, ch_dy = 7.0, 8.0
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (35.2, -16.8), (41.8, -9.2), (ch_dy, -ch_dx),
                             [0.85, 4.4], 3.4, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    # Crisp white parapet edging around East Podium terrace
    if lod == 0:
        for i in range(len(east_poly)):
            x0, y0 = east_poly[i]
            x1, y1 = east_poly[(i + 1) % len(east_poly)]
            ex, ey = x1 - x0, y1 - y0
            el = math.hypot(ex, ey)
            if el < 1.0:
                continue
            # Inward normal for CCW polygon is (-ey/el, ex/el)
            inx, iny = -ey / el, ex / el
            t_p = 0.36
            p_rim = [(x0, y0), (x1, y1), (x1 + inx * t_p, y1 + iny * t_p), (x0 + inx * t_p, y0 + iny * t_p)]
            add_prism_bp(bm, uv_layer, p_rim, H_PODIUM, H_PODIUM + 0.95, "WHITE_STUCCO", "CRIMSON_COPING")

    # Blue-Grey Glazed Atrium Skylight on East Podium (clearly visible on satellite!)
    SKX0, SKX1, SKY0, SKY1 = 17.5, 33.2, -15.4, -7.8
    SK_CY = 0.5 * (SKY0 + SKY1)
    add_box_bp(bm, uv_layer, SKX0, SKX1, SKY0, SKY1, H_PODIUM, H_PODIUM + 0.55, "DARK_STEEL_FRAME", "DARK_STEEL_FRAME", skip_top=True)
    # Pitched glass skylight slopes (_Gls zero-material!) + dark steel rafters
    if lod == 0 and bm_gls is not None:
        add_submesh_quad(bm_gls, uv_gls,
                         bp_pt(SKX0, SKY0, H_PODIUM + 0.55), bp_pt(SKX1, SKY0, H_PODIUM + 0.55),
                         bp_pt(SKX1, SK_CY, H_PODIUM + 1.85), bp_pt(SKX0, SK_CY, H_PODIUM + 1.85), Vector((0, -0.3, 0.95)))
        add_submesh_quad(bm_gls, uv_gls,
                         bp_pt(SKX1, SKY1, H_PODIUM + 0.55), bp_pt(SKX0, SKY1, H_PODIUM + 0.55),
                         bp_pt(SKX0, SK_CY, H_PODIUM + 1.85), bp_pt(SKX1, SK_CY, H_PODIUM + 1.85), Vector((0, 0.3, 0.95)))
        # Gable ends of skylight
        add_tri_oriented(bm, uv_layer, bp_pt(SKX0, SKY1, H_PODIUM + 0.55), bp_pt(SKX0, SKY0, H_PODIUM + 0.55),
                         bp_pt(SKX0, SK_CY, H_PODIUM + 1.85), Vector((-1, 0, 0)), "DARK_STEEL_FRAME")
        add_tri_oriented(bm, uv_layer, bp_pt(SKX1, SKY0, H_PODIUM + 0.55), bp_pt(SKX1, SKY1, H_PODIUM + 0.55),
                         bp_pt(SKX1, SK_CY, H_PODIUM + 1.85), Vector((1, 0, 0)), "DARK_STEEL_FRAME")
        # Steel skylight mullions & ridge bar
        add_box_bp(bm, uv_layer, SKX0, SKX1, SK_CY - 0.10, SK_CY + 0.10, H_PODIUM + 1.78, H_PODIUM + 1.96, "DARK_STEEL_FRAME", "DARK_STEEL_FRAME")
        for rx in np.linspace_list(SKX0 + 1.8, SKX1 - 1.8, 7):
            add_quad_oriented(bm, uv_layer, bp_pt(rx - 0.06, SKY0, H_PODIUM + 0.58), bp_pt(rx + 0.06, SKY0, H_PODIUM + 0.58),
                              bp_pt(rx + 0.06, SK_CY, H_PODIUM + 1.88), bp_pt(rx - 0.06, SK_CY, H_PODIUM + 1.88), Vector((0, -0.3, 0.95)), "DARK_STEEL_FRAME")
            add_quad_oriented(bm, uv_layer, bp_pt(rx + 0.06, SKY1, H_PODIUM + 0.58), bp_pt(rx - 0.06, SKY1, H_PODIUM + 0.58),
                              bp_pt(rx - 0.06, SK_CY, H_PODIUM + 1.88), bp_pt(rx + 0.06, SK_CY, H_PODIUM + 1.88), Vector((0, 0.3, 0.95)), "DARK_STEEL_FRAME")
    else:
        add_quad_oriented(bm, uv_layer, bp_pt(SKX0, SKY0, H_PODIUM + 0.55), bp_pt(SKX1, SKY0, H_PODIUM + 0.55),
                          bp_pt(SKX1, SK_CY, H_PODIUM + 1.85), bp_pt(SKX0, SK_CY, H_PODIUM + 1.85), Vector((0, -0.3, 0.95)), "DARK_STEEL_FRAME")
        add_quad_oriented(bm, uv_layer, bp_pt(SKX1, SKY1, H_PODIUM + 0.55), bp_pt(SKX0, SKY1, H_PODIUM + 0.55),
                          bp_pt(SKX0, SK_CY, H_PODIUM + 1.85), bp_pt(SKX1, SK_CY, H_PODIUM + 1.85), Vector((0, 0.3, 0.95)), "DARK_STEEL_FRAME")

    # -------------------------------------------------------------------------
    # SIGNATURE ELEVATED MODERN STEEL-AND-GLASS SKYBRIDGES (Photo 05!)
    # -------------------------------------------------------------------------
    # 1) Upper Cantilevered Glass Skybridge running along West/North inner light-well (Z=12.4..16.2m)
    #    Connects West Extension (-12.0) to North Courtyard / North Wing across the green roof terrace!
    SB_X0, SB_X1 = -12.0, -5.2
    SB_Y0, SB_Y1 = 5.8, 20.5
    # Floor slab & crisp overhanging white roof slab of skybridge
    add_box_bp(bm, uv_layer, SB_X0, SB_X1, SB_Y0, SB_Y1, 12.2, 12.65, "WHITE_CORNICE_TRIM", "COURTYARD_PAVING", bot_key="COURTYARD_SOFFIT", skip_bot=False)
    add_box_bp(bm, uv_layer, SB_X0 - 0.35, SB_X1 + 0.35, SB_Y0, SB_Y1, 15.85, 16.35, "WHITE_CORNICE_TRIM", "GREEN_ROOF_DECK", bot_key="COURTYARD_SOFFIT", skip_bot=False)
    # Dark steel vertical mullions & 3 horizontal lower louver rails (Photo 05 foreground-left!)
    for sx_s, nx_s in ((SB_X0 + 0.08, -1.0), (SB_X1 - 0.08, 1.0)):
        if lod == 0 and bm_gls is not None:
            add_submesh_quad(bm_gls, uv_gls,
                             bp_pt(sx_s, SB_Y0 + 0.1, 12.65), bp_pt(sx_s, SB_Y1 - 0.1, 12.65),
                             bp_pt(sx_s, SB_Y1 - 0.1, 15.85), bp_pt(sx_s, SB_Y0 + 0.1, 15.85), Vector((nx_s, 0, 0)))
            add_submesh_quad(bm_gls, uv_gls,
                             bp_pt(sx_s - nx_s * 0.06, SB_Y0 + 0.1, 12.65), bp_pt(sx_s - nx_s * 0.06, SB_Y1 - 0.1, 12.65),
                             bp_pt(sx_s - nx_s * 0.06, SB_Y1 - 0.1, 15.85), bp_pt(sx_s - nx_s * 0.06, SB_Y0 + 0.1, 15.85), Vector((-nx_s, 0, 0)))
            # Horizontal louver rails along lower third of glass skybridge
            for zl in (12.88, 13.18, 13.48):
                add_box_bp(bm, uv_layer, sx_s - 0.12, sx_s + 0.12, SB_Y0, SB_Y1, zl, zl + 0.10, "DARK_STEEL_FRAME", "DARK_STEEL_FRAME", skip_bot=False)
            # Vertical steel mullions
            for ym in np.linspace_list(SB_Y0 + 0.2, SB_Y1 - 0.2, 9):
                add_box_bp(bm, uv_layer, sx_s - 0.10, sx_s + 0.10, ym - 0.07, ym + 0.07, 12.65, 15.85, "DARK_STEEL_FRAME", "DARK_STEEL_FRAME")
        else:
            add_quad_oriented(bm, uv_layer,
                              bp_pt(sx_s, SB_Y0, 12.65), bp_pt(sx_s, SB_Y1, 12.65),
                              bp_pt(sx_s, SB_Y1, 15.85), bp_pt(sx_s, SB_Y0, 15.85), Vector((nx_s, 0, 0)), "DARK_STEEL_FRAME")

    # 2) Mid-Level Vaulted-Canopy Covered Walkway Bridge (Z=7.6..10.6m, Photo 05 center!)
    add_box_bp(bm, uv_layer, -11.2, -5.8, SB_Y0, SB_Y1, 7.6, 8.05, "WHITE_STUCCO", "COURTYARD_PAVING", bot_key="COURTYARD_SOFFIT", skip_bot=False)
    add_box_bp(bm, uv_layer, -11.2, -10.95, SB_Y0, SB_Y1, 8.05, 9.05, "DARK_STEEL_FRAME", "DARK_STEEL_FRAME")
    add_box_bp(bm, uv_layer, -6.05, -5.8, SB_Y0, SB_Y1, 8.05, 9.05, "DARK_STEEL_FRAME", "DARK_STEEL_FRAME")
    # Curved barrel-vault dark glass canopy roof over mid-level walkway (Photo 05!)
    if lod == 0:
        cx_v = -8.5
        rx_v = 2.85
        segs_v = 6
        for k in range(segs_v):
            a0 = math.pi * (1.0 - k / segs_v)
            a1 = math.pi * (1.0 - (k + 1) / segs_v)
            xv0, zv0 = cx_v + rx_v * math.cos(a0), 9.65 + 0.85 * math.sin(a0)
            xv1, zv1 = cx_v + rx_v * math.cos(a1), 9.65 + 0.85 * math.sin(a1)
            n_up = Vector((0.5 * (xv0 + xv1) - cx_v, 0.0, 2.0)).normalized()
            if bm_gls is not None:
                add_submesh_quad(bm_gls, uv_gls, bp_pt(xv0, SB_Y0, zv0), bp_pt(xv0, SB_Y1, zv0),
                                 bp_pt(xv1, SB_Y1, zv1), bp_pt(xv1, SB_Y0, zv1), n_up)
            # Underside rib support
            add_quad_oriented(bm, uv_layer, bp_pt(xv0, SB_Y0, zv0 - 0.06), bp_pt(xv1, SB_Y0, zv1 - 0.06),
                              bp_pt(xv1, SB_Y1, zv1 - 0.06), bp_pt(xv0, SB_Y1, zv0 - 0.06), -n_up, "DARK_STEEL_FRAME")

    # 3) East Elevated Glass Skybridge linking East Podium (Y=14.0) -> North ECONOMICS Wing (Y=20.5)
    E_SB_X0, E_SB_X1 = 35.6, 41.8
    add_box_bp(bm, uv_layer, E_SB_X0, E_SB_X1, 14.0, 20.5, 8.8, 9.25, "WHITE_CORNICE_TRIM", "COURTYARD_PAVING", bot_key="COURTYARD_SOFFIT", skip_bot=False)
    add_box_bp(bm, uv_layer, E_SB_X0 - 0.25, E_SB_X1 + 0.25, 14.0, 20.5, 14.8, 15.3, "WHITE_CORNICE_TRIM", "GREEN_ROOF_DECK", bot_key="COURTYARD_SOFFIT", skip_bot=False)
    for sx_s, nx_s in ((E_SB_X0 + 0.08, -1.0), (E_SB_X1 - 0.08, 1.0)):
        if lod == 0 and bm_gls is not None:
            add_submesh_quad(bm_gls, uv_gls,
                             bp_pt(sx_s, 14.1, 9.25), bp_pt(sx_s, 20.4, 9.25),
                             bp_pt(sx_s, 20.4, 14.8), bp_pt(sx_s, 14.1, 14.8), Vector((nx_s, 0, 0)))
            add_submesh_quad(bm_gls, uv_gls,
                             bp_pt(sx_s - nx_s * 0.06, 14.1, 9.25), bp_pt(sx_s - nx_s * 0.06, 20.4, 9.25),
                             bp_pt(sx_s - nx_s * 0.06, 20.4, 14.8), bp_pt(sx_s - nx_s * 0.06, 14.1, 14.8), Vector((-nx_s, 0, 0)))
            for ym in np.linspace_list(14.3, 20.2, 5):
                add_box_bp(bm, uv_layer, sx_s - 0.08, sx_s + 0.08, ym - 0.06, ym + 0.06, 9.25, 14.8, "DARK_STEEL_FRAME")
        else:
            add_quad_oriented(bm, uv_layer, bp_pt(sx_s, 14.0, 9.25), bp_pt(sx_s, 20.5, 9.25),
                              bp_pt(sx_s, 20.5, 14.8), bp_pt(sx_s, 14.0, 14.8), Vector((nx_s, 0, 0)), "DARK_STEEL_FRAME")

    # =========================================================================
    # ZONE 4: NORTH MODERN WING ("ECONOMICS" ROOF GARDEN) + NE STEPPED ANNEX
    # =========================================================================
    H_NORTH = 18.6  # 5 stories
    Z_FL_NORTH = [0.85, 4.35, 7.85, 11.35, 14.85]

    # 4A. North Bar Wing (-12.0..+42.5, Y: +20.5..+35.8)
    add_box_bp(bm, uv_layer, -12.0, 42.5, 20.5, 35.8, 0.0, H_NORTH, "WHITE_STUCCO", "TERRACOTTA_TERRACE")
    if lod == 0:
        add_parapet_rim_bp(bm, uv_layer, -12.0, 42.5, 20.5, 35.8, H_NORTH, 0.90, 0.44)
    # Detailed North & South facades of North Wing
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-11.6, 20.5), (42.0, 20.5), (0, -1),
                             Z_FL_NORTH, 3.4, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (42.0, 35.8), (-11.6, 35.8), (0, 1),
                             Z_FL_NORTH, 3.4, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)

    # Raised Planted Roof Garden spelling "ECONOMICS" (Exact Satellite Signature!)
    EGX0, EGX1, EGY0, EGY1 = -2.5, 33.8, 23.6, 32.5
    add_box_bp(bm, uv_layer, EGX0, EGX1, EGY0, EGY1, H_NORTH, H_NORTH + 0.68,
               "WHITE_STONE_BLOCKS", "ROOF_ECONOMICS_GARDEN", skip_top=True)
    # Explicitly orient top quad so "ECONOMICS" reads left-to-right from North-up satellite view!
    add_quad_oriented(bm, uv_layer,
                      bp_pt(EGX0, EGY0, H_NORTH + 0.68), bp_pt(EGX1, EGY0, H_NORTH + 0.68),
                      bp_pt(EGX1, EGY1, H_NORTH + 0.68), bp_pt(EGX0, EGY1, H_NORTH + 0.68),
                      Vector((0, 0, 1)), "ROOF_ECONOMICS_GARDEN",
                      explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # Lower green strip garden terrace facing the light-well (seen right below ECONOMICS on satellite!)
    add_box_bp(bm, uv_layer, -4.5, 35.5, 14.0, 20.5, 0.0, 0.14, "COURTYARD_PAVING", "COURTYARD_GREENERY")

    # 4B. NE Stepped Square Annex Tower (+42.5..+60.2, Y: +14.2..+35.8) — 19m North of Yixuan!
    H_NE = 19.6
    # Authentic L-stepped footprint matching satellite px=486..562, py=118..194
    ne_poly = [(42.5, 14.2), (60.2, 14.2), (60.2, 26.8), (54.8, 26.8), (54.8, 35.8), (42.5, 35.8)]
    add_prism_bp(bm, uv_layer, ne_poly, 0.0, H_NE, "WHITE_STUCCO", "TERRACOTTA_TERRACE")
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (42.8, 14.2), (59.8, 14.2), (0, -1),
                             Z_FL_NORTH, 3.4, 3.4, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (60.2, 14.5), (60.2, 26.5), (1, 0),
                             Z_FL_NORTH, 3.4, 3.2, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (54.8, 27.0), (54.8, 35.5), (1, 0),
                             Z_FL_NORTH, 3.4, 3.0, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (54.5, 35.8), (42.8, 35.8), (0, 1),
                             Z_FL_NORTH, 3.4, 3.2, "RED_BRICK", "WHITE_STUCCO", lod=lod)
    if lod == 0:
        add_parapet_rim_bp(bm, uv_layer, 42.5, 54.8, 26.8, 35.8, H_NE, 0.90, 0.42)
        add_parapet_rim_bp(bm, uv_layer, 42.5, 60.2, 14.2, 26.8, H_NE, 0.90, 0.42)
        # Subtle rooftop elevator penthouse
        add_box_bp(bm, uv_layer, 45.2, 51.8, 21.0, 27.5, H_NE, H_NE + 2.4, "WHITE_STUCCO", "TERRACOTTA_TERRACE")

    # =========================================================================
    # ZONE 5: WEST CURVED-CORNER RED-BRICK EXTENSION WING (Photo 06 & Satellite!)
    # =========================================================================
    H_EXT = 18.6  # 5 stories to eave

    # 5A. South-West Curved White-Stone Corner Prow Bar ("經 / 濟 / 樓" vertical plaque!)
    # Straight body: X_bp in [-54.4, -12.0], Y_bp in [8.4, 19.2]
    add_box_bp(bm, uv_layer, -54.4, -12.0, 8.4, 19.2, 0.0, H_EXT, "RED_BRICK", "ROOF_JIAGENG_TILE", skip_top=True)
    # South facade of West Extension Bar (white-and-brick rhythm facing courtyard alley)
    add_banded_facade_detail(bm, uv_layer, bm_win, uv_win, (-54.0, 8.4), (-12.5, 8.4), (0, -1),
                             Z_FL_NORTH, 3.4, 3.6, "RED_BRICK", "WHITE_STUCCO", lod=lod)

    # Curved White-Stone Corner Prow (X_bp sweeps from -54.4 out to -57.4 along Y_bp in [8.4, 19.2]!)
    # Exact match to Photo 06 center foreground: smooth sweeping stone drum with crisp flanking fins
    # and bold vertical "經 / 濟 / 樓" relief facing West (-X)!
    prow_cy = 13.8
    prow_ry = 5.4
    prow_rx = 3.0  # protrudes 3.0m west from -54.4 -> tip at -57.4m!
    n_prow = 10 if lod == 0 else 6
    prow_pts = []
    for i in range(n_prow + 1):
        # Angle goes from +pi/2 (North end: y=+19.2, x=-54.4) through pi (West nose: y=13.8, x=-57.4) to 3*pi/2 (South end: y=8.4, x=-54.4)
        ang = 0.5 * math.pi + math.pi * (i / n_prow)
        px = -54.4 + prow_rx * math.cos(ang)
        py = prow_cy + prow_ry * math.sin(ang)
        prow_pts.append((px, py))

    # Build curved prow wall panels (Note: viewer looking from West sees North=+Y on LEFT, South=-Y on RIGHT!
    # So increasing i from North (i=0) to South (i=n_prow) goes LEFT-TO-RIGHT across the West facade -> u = 0..1!)
    for i in range(n_prow):
        x0, y0 = prow_pts[i]
        x1, y1 = prow_pts[i + 1]
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        out_n = Vector((xm - (-54.4), ym - prow_cy, 0.0)).normalized()
        # Lower base (0..5.8m) & top cornice band (17.4..18.6m): white stone blocks
        add_quad_oriented(bm, uv_layer, bp_pt(x0, y0, 0.0), bp_pt(x1, y1, 0.0),
                          bp_pt(x1, y1, 5.8), bp_pt(x0, y0, 5.8), out_n, "WHITE_STONE_BLOCKS")
        add_quad_oriented(bm, uv_layer, bp_pt(x0, y0, 17.4), bp_pt(x1, y1, 17.4),
                          bp_pt(x1, y1, H_EXT), bp_pt(x0, y0, H_EXT), out_n, "WHITE_CORNICE_TRIM")
        # Central plaque zone (5.8..17.4m): center segments map cleanly to WEST_PROW_PLAQUE_VERT ("經/濟/樓")!
        i_start, i_end = 3, n_prow - 3
        if lod == 0 and i_start <= i < i_end:
            u_a = (i - i_start) / (i_end - i_start)
            u_b = (i + 1 - i_start) / (i_end - i_start)
            add_quad_oriented(bm, uv_layer, bp_pt(x0, y0, 5.8), bp_pt(x1, y1, 5.8),
                              bp_pt(x1, y1, 17.4), bp_pt(x0, y0, 17.4), out_n,
                              "WEST_PROW_PLAQUE_VERT",
                              explicit_uvs=[(u_a, 0.0), (u_b, 0.0), (u_b, 1.0), (u_a, 1.0)])
        else:
            add_quad_oriented(bm, uv_layer, bp_pt(x0, y0, 5.8), bp_pt(x1, y1, 5.8),
                              bp_pt(x1, y1, 17.4), bp_pt(x0, y0, 17.4), out_n, "WHITE_STONE_BLOCKS")

    # Crisp tall vertical white corner pilaster fins framing the curved prow (Photo 06!)
    add_box_bp(bm, uv_layer, -54.85, -53.95, 8.15, 9.05, 0.0, H_EXT + 0.35, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
    add_box_bp(bm, uv_layer, -54.85, -53.95, 18.55, 19.45, 0.0, H_EXT + 0.35, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
    # Overhanging white cornice ring crowning the curved prow
    prow_cap_poly = prow_pts + [(-54.4, 8.4), (-54.4, 19.2)]
    add_prism_bp(bm, uv_layer, prow_cap_poly, H_EXT - 0.35, H_EXT + 0.15, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")

    # Warm Orange-Red Jiageng Pitched Hip Roof over the West Curved Prow Bar (tiled in 4 crisp 10.9m bays!)
    z_pr_eave = H_EXT + 0.15
    z_pr_peak = H_EXT + 3.25
    # Split long 43.6m slope into 4 tiled bays so barrel-tile scale matches Central Tower (~35cm per rib)!
    n_roof_bays = 4
    xs_eave = np.linspace_list(-55.2, -11.6, n_roof_bays + 1)
    xs_ridg = np.linspace_list(-53.2, -11.6, n_roof_bays + 1)
    for bi in range(n_roof_bays):
        add_quad_oriented(bm, uv_layer,
                          bp_pt(xs_eave[bi], 8.0, z_pr_eave), bp_pt(xs_eave[bi + 1], 8.0, z_pr_eave),
                          bp_pt(xs_ridg[bi + 1], 13.8, z_pr_peak), bp_pt(xs_ridg[bi], 13.8, z_pr_peak),
                          Vector((0, -0.5, 0.85)), "ROOF_JIAGENG_TILE",
                          explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        add_quad_oriented(bm, uv_layer,
                          bp_pt(xs_eave[bi + 1], 19.6, z_pr_eave), bp_pt(xs_eave[bi], 19.6, z_pr_eave),
                          bp_pt(xs_ridg[bi], 13.8, z_pr_peak), bp_pt(xs_ridg[bi + 1], 13.8, z_pr_peak),
                          Vector((0, 0.5, 0.85)), "ROOF_JIAGENG_TILE",
                          explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # West hipped triangle over the curved prow nose + East gable close
    add_tri_oriented(bm, uv_layer, bp_pt(-55.2, 19.6, z_pr_eave), bp_pt(-55.2, 8.0, z_pr_eave),
                     bp_pt(-53.2, 13.8, z_pr_peak), Vector((-0.85, 0, 0.5)), "ROOF_JIAGENG_TILE")
    add_tri_oriented(bm, uv_layer, bp_pt(-11.6, 8.0, z_pr_eave), bp_pt(-11.6, 19.6, z_pr_eave),
                     bp_pt(-11.6, 13.8, z_pr_peak), Vector((1, 0, 0)), "WHITE_STUCCO")
    # Crisp white-trimmed terracotta ridge beam + soffit closures
    add_box_bp(bm, uv_layer, -53.2, -11.6, 13.55, 14.05, z_pr_peak - 0.1, z_pr_peak + 0.34, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")
    add_box_bp(bm, uv_layer, -55.2, -11.6, 8.0, 8.5, z_pr_eave - 0.24, z_pr_eave, "WHITE_CORNICE_TRIM", skip_bot=False)
    add_box_bp(bm, uv_layer, -55.2, -11.6, 19.1, 19.6, z_pr_eave - 0.24, z_pr_eave, "WHITE_CORNICE_TRIM", skip_bot=False)

    # 5B. NW Diagonal Red-Brick Pitched-Roof Wing (Photo 06 left & Satellite top-left!)
    # Exact trapezoidal polygon hugging Yanwu Rd strictly inside blueprint envelope!
    nw_poly = [(-48.0, 19.2), (-12.0, 19.2), (-12.0, 35.6), (-24.5, 35.8)]
    add_prism_bp(bm, uv_layer, nw_poly, 0.0, H_EXT, "RED_BRICK", "TERRACOTTA_TERRACE", skip_top=True)

    # Signature NW Diagonal Facade Rhythm (Photo 06 left!):
    # 7 Bold projecting warm red-brick vertical piers + recessed dark _Win strips + top square white attic clerestory!
    d_p0, d_p1 = (-48.0, 19.2), (-24.5, 35.8)
    ddx, ddy = d_p1[0] - d_p0[0], d_p1[1] - d_p0[1]
    d_len = math.hypot(ddx, ddy)
    dtx, dty = ddx / d_len, ddy / d_len
    dnx, dny = -dty, dtx  # Outward normal pointing NW (-0.58, +0.82)!
    dn_vec = Vector((dnx, dny, 0.0))

    def d_pt(s: float, off: float, z: float):
        return bp_pt(d_p0[0] + dtx * s + dnx * off, d_p0[1] + dty * s + dny * off, z)

    def add_diag_box(s0: float, s1: float, o0: float, o1: float, z0: float, z1: float, key: str):
        """Shared-8-vertex solid diagonal box (5 visible faces)."""
        p000 = d_pt(s0, o0, z0); p100 = d_pt(s1, o0, z0)
        p110 = d_pt(s1, o1, z0); p010 = d_pt(s0, o1, z0)
        p001 = d_pt(s0, o0, z1); p101 = d_pt(s1, o0, z1)
        p111 = d_pt(s1, o1, z1); p011 = d_pt(s0, o1, z1)
        vs = [bm.verts.new(p) for p in (p000, p100, p110, p010, p001, p101, p111, p011)]
        quads = [
            ((3, 2, 6, 7), dn_vec),
            ((4, 5, 6, 7), Vector((0, 0, 1))),
            ((3, 2, 1, 0), Vector((0, 0, -1))),
            ((0, 3, 7, 4), Vector((-dtx, -dty, 0))),
            ((2, 1, 5, 6), Vector((dtx, dty, 0))),
        ]
        for (a, b, c, d), dn in quads:
            if (vs[b].co - vs[a].co).cross(vs[c].co - vs[a].co).dot(dn) < 0:
                b, d = d, b
            f = bm.faces.new((vs[a], vs[b], vs[c], vs[d]))
            f.normal_update()
            map_face_uv(f, uv_layer, key)

    n_piers = 7
    step_d = d_len / n_piers
    # Top white attic clerestory frieze band (Z = 16.0..18.6m) & continuous horizontal stringcourses
    add_diag_box(0.0, d_len, 0.0, 0.25, 16.0, H_EXT, "WHITE_STUCCO")
    add_diag_box(0.0, d_len, 0.0, 0.45, H_EXT - 0.35, H_EXT + 0.10, "WHITE_CORNICE_TRIM")
    for pi in range(n_piers):
        ps0 = pi * step_d
        ps1 = (pi + 1) * step_d
        # Bold projecting warm red-brick vertical buttress pier (Photo 06 left!)
        p_w = step_d * 0.54
        p_c = ps0 + step_d * 0.50
        add_diag_box(p_c - p_w * 0.5, p_c + p_w * 0.5, 0.0, 0.92, 0.0, 16.0, "RED_BRICK")
        # Thin crisp white horizontal floor bands wrapping each red-brick pier!
        if lod == 0:
            for zb in (3.8, 7.2, 10.6, 14.0, 15.85):
                add_diag_box(p_c - p_w * 0.5 - 0.05, p_c + p_w * 0.5 + 0.05, 0.0, 0.98, zb, zb + 0.22, "WHITE_CORNICE_TRIM")
            # Signature white-framed square attic clerestory window centered above each pier (Photo 06!)
            add_diag_box(p_c - 0.65, p_c + 0.65, 0.24, 0.36, 16.45, 17.85, "DARK_STEEL_FRAME")
            if bm_win is not None:
                add_submesh_quad(bm_win, uv_win,
                                 d_pt(p_c - 0.55, 0.38, 16.55), d_pt(p_c + 0.55, 0.38, 16.55),
                                 d_pt(p_c + 0.55, 0.38, 17.75), d_pt(p_c - 0.55, 0.38, 17.75), dn_vec)
            # Deeply recessed vertical _Win strip between piers
            if pi < n_piers - 1 and bm_win is not None:
                ws_a = p_c + p_w * 0.5 + 0.12
                ws_b = ps1 + step_d * 0.5 - p_w * 0.5 - 0.12
                if ws_b > ws_a + 0.4:
                    for zf_d in (1.0, 4.4, 7.8, 11.2):
                        add_submesh_quad(bm_win, uv_win,
                                         d_pt(ws_a, 0.06, zf_d), d_pt(ws_b, 0.06, zf_d),
                                         d_pt(ws_b, 0.06, zf_d + 2.4), d_pt(ws_a, 0.06, zf_d + 2.4), dn_vec)

    # Recessed Dark-Glazed Stairwell Connector between West Curved Prow & NW Diagonal Wing (Photo 06!)
    if lod == 0 and bm_win is not None:
        add_box_bp(bm, uv_layer, -49.2, -47.8, 18.6, 20.0, 0.0, H_EXT, "DARK_STEEL_FRAME", "WHITE_CORNICE_TRIM")
        for zf_s in (2.0, 6.0, 10.0, 14.0):
            add_submesh_quad(bm_win, uv_win,
                             bp_pt(-49.25, 19.9, zf_s), bp_pt(-49.25, 18.7, zf_s),
                             bp_pt(-49.25, 18.7, zf_s + 2.8), bp_pt(-49.25, 19.9, zf_s + 2.8), Vector((-1, 0, 0)))

    # Warm Orange-Red Jiageng Pitched Roof over the NW Diagonal Wing (100% WATERTIGHT hipped prism!)
    # Overhanging eave footprint expanded outward cleanly around nw_poly
    eave_z = H_EXT + 0.10
    peak_z = H_EXT + 4.35  # 22.95m!
    e0 = (-49.2, 18.8)
    e1 = (-11.6, 18.8)
    e2 = (-11.6, 36.2)
    e3 = (-24.8, 36.4)
    # Clean single straight diagonal ridge running parallel to NW facade from SW hip to NE hip!
    r_sw = (-36.2, 23.6)
    r_ne = (-21.0, 32.2)

    # 100% Watertight Planar Roof Planes meeting EXACTLY along ridge (r_sw -> r_ne) with ZERO holes!
    # 1) NW Main Slope (split into 2 tiled bays along ridge for authentic ~35cm tile scale!)
    e_nw_m = (0.5 * (e0[0] + e3[0]), 0.5 * (e0[1] + e3[1]))
    r_mid = (0.5 * (r_sw[0] + r_ne[0]), 0.5 * (r_sw[1] + r_ne[1]))
    add_quad_oriented(bm, uv_layer, bp_pt(e0[0], e0[1], eave_z), bp_pt(e_nw_m[0], e_nw_m[1], eave_z),
                      bp_pt(r_mid[0], r_mid[1], peak_z), bp_pt(r_sw[0], r_sw[1], peak_z),
                      Vector((dnx, dny, 0.7)), "ROOF_JIAGENG_TILE", explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    add_quad_oriented(bm, uv_layer, bp_pt(e_nw_m[0], e_nw_m[1], eave_z), bp_pt(e3[0], e3[1], eave_z),
                      bp_pt(r_ne[0], r_ne[1], peak_z), bp_pt(r_mid[0], r_mid[1], peak_z),
                      Vector((dnx, dny, 0.7)), "ROOF_JIAGENG_TILE", explicit_uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # 2) South-East Main Slope (2 strictly planar triangles meeting cleanly along (e1, r_sw) & ridge (r_sw, r_ne)!)
    add_tri_oriented(bm, uv_layer, bp_pt(e0[0], e0[1], eave_z), bp_pt(e1[0], e1[1], eave_z),
                     bp_pt(r_sw[0], r_sw[1], peak_z), Vector((0, -0.5, 0.85)), "ROOF_JIAGENG_TILE")
    add_tri_oriented(bm, uv_layer, bp_pt(e1[0], e1[1], eave_z), bp_pt(r_ne[0], r_ne[1], peak_z),
                     bp_pt(r_sw[0], r_sw[1], peak_z), Vector((0.35, -0.45, 0.82)), "ROOF_JIAGENG_TILE")
    # 3) East Hip Triangle (e1 -> e2 -> r_ne)
    add_tri_oriented(bm, uv_layer, bp_pt(e1[0], e1[1], eave_z), bp_pt(e2[0], e2[1], eave_z),
                     bp_pt(r_ne[0], r_ne[1], peak_z), Vector((0.7, 0, 0.7)), "ROOF_JIAGENG_TILE")
    # 4) North Hip Triangle (e2 -> e3 -> r_ne)
    add_tri_oriented(bm, uv_layer, bp_pt(e2[0], e2[1], eave_z), bp_pt(e3[0], e3[1], eave_z),
                     bp_pt(r_ne[0], r_ne[1], peak_z), Vector((0, 0.7, 0.7)), "ROOF_JIAGENG_TILE")
    # Solid watertight soffit & deck closure slab under eaves (both top & bottom closed!)
    add_prism_bp(bm, uv_layer, [e0, e1, e2, e3], eave_z - 0.26, eave_z, "WHITE_CORNICE_TRIM", "ROOF_JIAGENG_TILE", skip_top=False, add_bot=True)
    # Crisp raised white-bordered ridge beam along the NW diagonal ridge!
    if lod == 0:
        rx_d, ry_d = r_ne[0] - r_sw[0], r_ne[1] - r_sw[1]
        rl_d = math.hypot(rx_d, ry_d)
        rnx, rny = -ry_d / rl_d * 0.24, rx_d / rl_d * 0.24
        r_poly = [(r_sw[0] + rnx, r_sw[1] + rny), (r_ne[0] + rnx, r_ne[1] + rny),
                  (r_ne[0] - rnx, r_ne[1] - rny), (r_sw[0] - rnx, r_sw[1] - rny)]
        add_prism_bp(bm, uv_layer, r_poly, peak_z - 0.15, peak_z + 0.34, "WHITE_CORNICE_TRIM", "WHITE_CORNICE_TRIM")

    # Rooftop Clerestory Monitor Penthouse rising above the West Extension junction (Photo 06 center-top!)
    add_box_bp(bm, uv_layer, -25.8, -14.8, 16.5, 22.8, H_EXT + 0.8, H_EXT + 4.2, "WHITE_STUCCO", "TERRACOTTA_TERRACE")
    add_box_bp(bm, uv_layer, -26.4, -14.2, 16.0, 23.3, H_EXT + 4.2, H_EXT + 4.65, "WHITE_CORNICE_TRIM", "TERRACOTTA_TERRACE", skip_bot=False)
    if lod == 0 and bm_win is not None:
        add_submesh_quad(bm_win, uv_win, bp_pt(-25.85, 22.0, H_EXT + 2.2), bp_pt(-25.85, 17.3, H_EXT + 2.2),
                         bp_pt(-25.85, 17.3, H_EXT + 3.8), bp_pt(-25.85, 22.0, H_EXT + 3.8), Vector((-1, 0, 0)))
        add_submesh_quad(bm_win, uv_win, bp_pt(-24.8, 16.45, H_EXT + 2.2), bp_pt(-15.8, 16.45, H_EXT + 2.2),
                         bp_pt(-15.8, 16.45, H_EXT + 3.8), bp_pt(-24.8, 16.45, H_EXT + 3.8), Vector((0, -1, 0)))

    # 5C. North-East Circular Drum Rotunda Tower (Satellite px=276, py=122 & Photo 05 background!)
    dr_cx, dr_cy, dr_r = -16.8, 32.0, 4.1
    n_dr = 16 if lod == 0 else 10
    dr_pts = [(dr_cx + dr_r * math.cos(2.0 * math.pi * i / n_dr),
               dr_cy + dr_r * math.sin(2.0 * math.pi * i / n_dr)) for i in range(n_dr)]
    # Lower warm red-brick drum shaft (0..18.6m) + upper crisp white-stucco clerestory drum (18.6..21.6m)
    add_prism_bp(bm, uv_layer, dr_pts, 0.0, H_EXT, "RED_BRICK", "WHITE_CORNICE_TRIM", skip_top=True)
    add_prism_bp(bm, uv_layer, dr_pts, H_EXT, H_EXT + 2.8, "WHITE_STUCCO", "TERRACOTTA_TERRACE")
    # Projecting circular white cornice ring at drum top!
    dr_ring = [(dr_cx + (dr_r + 0.42) * math.cos(2.0 * math.pi * i / n_dr),
                dr_cy + (dr_r + 0.42) * math.sin(2.0 * math.pi * i / n_dr)) for i in range(n_dr)]
    add_prism_bp(bm, uv_layer, dr_ring, H_EXT + 2.65, H_EXT + 3.10, "WHITE_CORNICE_TRIM", "TERRACOTTA_TERRACE", add_bot=True)
    if lod == 0:
        # Dark recessed clerestory windows wrapping the white top drum
        for i in range(n_dr):
            x0, y0 = dr_pts[i]
            x1, y1 = dr_pts[(i + 1) % n_dr]
            nx_c, ny_c = 0.5 * (x0 + x1) - dr_cx, 0.5 * (y0 + y1) - dr_cy
            nl_c = math.hypot(nx_c, ny_c)
            nx_c, ny_c = nx_c / nl_c, ny_c / nl_c
            if i % 2 == 0 and bm_win is not None:
                add_submesh_quad(bm_win, uv_win,
                                 bp_pt(x0 + nx_c * 0.05, y0 + ny_c * 0.05, H_EXT + 0.6),
                                 bp_pt(x1 + nx_c * 0.05, y1 + ny_c * 0.05, H_EXT + 0.6),
                                 bp_pt(x1 + nx_c * 0.05, y1 + ny_c * 0.05, H_EXT + 2.1),
                                 bp_pt(x0 + nx_c * 0.05, y0 + ny_c * 0.05, H_EXT + 2.1),
                                 Vector((nx_c, ny_c, 0.0)))


class np:
    """Minimal linspace helper without importing numpy inside Blender Python."""
    @staticmethod
    def linspace_list(a: float, b: float, n: int) -> list[float]:
        if n <= 1:
            return [a]
        return [a + (b - a) * i / (n - 1) for i in range(n)]


# =============================================================================
# MATERIAL, FBX EXPORT & CYCLES BACKFACE-CULLED QA RENDERING
# =============================================================================
def make_main_material() -> bpy.types.Material:
    mat = bpy.data.materials.new(name=ASSET_NAME)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    bc_p = PROJ_DIR / f"{ASSET_NAME}_BaseColor.png"
    nm_p = PROJ_DIR / f"{ASSET_NAME}_Normal.png"
    mm_p = PROJ_DIR / f"{ASSET_NAME}_MaskMap.png"
    em_p = PROJ_DIR / f"{ASSET_NAME}_Emissive.png"

    if bc_p.is_file():
        tbc = nt.nodes.new("ShaderNodeTexImage")
        tbc.image = bpy.data.images.load(str(bc_p), check_existing=True)
        tbc.location = (-600, 300)
        nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])
    if nm_p.is_file():
        tnm = nt.nodes.new("ShaderNodeTexImage")
        tnm.image = bpy.data.images.load(str(nm_p), check_existing=True)
        tnm.image.colorspace_settings.name = "Non-Color"
        tnm.location = (-600, -180)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.72
        nmap.location = (-280, -180)
        nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if mm_p.is_file():
        tmm = nt.nodes.new("ShaderNodeTexImage")
        tmm.image = bpy.data.images.load(str(mm_p), check_existing=True)
        tmm.image.colorspace_settings.name = "Non-Color"
        tmm.location = (-600, 40)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-360, 100)
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        inv.location = (-200, -20)
        nt.links.new(tmm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
        nt.links.new(tmm.outputs["Alpha"], inv.inputs[1])
        nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.72
    if em_p.is_file():
        tem = nt.nodes.new("ShaderNodeTexImage")
        tem.image = bpy.data.images.load(str(em_p), check_existing=True)
        tem.location = (-600, -420)
        if "Emission Color" in bsdf.inputs:
            nt.links.new(tem.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.0  # Pure black _Emissive (CS2 v1.7.0f1 rule)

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


def render_qa_previews(o0, ow, og, o1, o2, mat):
    """Render 5 Cycles Backface-Culled daylight QA views covering every landmark & LOD."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # STRICT CS2 BACKFACE CULLING: Backfacing -> Transparent BSDF!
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

    # Temporary QA glass preview materials on _Win & _Gls ONLY AFTER clean 0-material FBX exports!
    win_mat = bpy.data.materials.new("QA_Preview_Win")
    win_mat.use_nodes = True
    wb = win_mat.node_tree.nodes["Principled BSDF"]
    wb.inputs["Base Color"].default_value = (0.09, 0.15, 0.21, 1.0)
    wb.inputs["Roughness"].default_value = 0.12
    wb.inputs["Metallic"].default_value = 0.20
    ow.data.materials.append(win_mat)

    gls_mat = bpy.data.materials.new("QA_Preview_Gls")
    gls_mat.use_nodes = True
    gb = gls_mat.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (0.28, 0.44, 0.56, 1.0)
    gb.inputs["Roughness"].default_value = 0.08
    if "Alpha" in gb.inputs:
        gb.inputs["Alpha"].default_value = 0.45
    og.data.materials.append(gls_mat)

    # Ground plane
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, -0.04))
    g = bpy.context.active_object
    gmat = bpy.data.materials.new("QA_Ground")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.46, 0.47, 0.44, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    g.data.materials.append(gmat)

    # Bright daylight Sun + Sky World
    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.97, 0.90)
    sun_d.angle = math.radians(1.0)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(46), math.radians(12), math.radians(-32))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.58, 0.76, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.92

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'PNG'

    def aim(loc, tgt, lens=35.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_end = 2000.0

    # Hide LOD1 & LOD2 for LOD0 close-up QA views
    o1.hide_render = True
    o2.hide_render = True

    # Shot 1: Iconic Front Portico & Central Gable Tower (matching Photo 02 & 03!)
    aim((-6.0, -76.0, 10.5), (-14.5, -24.0, 11.5), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_01_front_portico_hero.png")
    bpy.ops.render.render(write_still=True)

    # Shot 2: West Curved Wing & Diagonal Pitched Wing Aerial (matching Photo 06!)
    aim((-124.0, -48.0, 38.0), (-26.0, 8.0, 11.0), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_02_west_curved_wing_aerial.png")
    bpy.ops.render.render(write_still=True)

    # Shot 3: Inner Palm Courtyard, Elevated Glass Skybridge & East Skylight Terrace (Photo 04 & 05!)
    aim((46.0, -56.0, 36.0), (-6.0, 4.0, 9.5), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_03_courtyard_skybridge.png")
    bpy.ops.render.render(write_still=True)

    # Shot 4: Satellite Overhead Top-Down (direct comparison with 90_西区卫星俯视.png!)
    aim((0.0, -14.0, 155.0), (0.0, 1.0, 8.0), lens=44.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_04_satellite_topdown.png")
    bpy.ops.render.render(write_still=True)

    # Shot 5: NW Diagonal Red-Brick Buttress Wing + Curved Prow + Elevated Glass Skybridge Close-up (Photo 05 & 06!)
    sun.rotation_euler = (math.radians(44), math.radians(-14), math.radians(125))
    aim((-82.0, 62.0, 28.0), (-26.0, 16.0, 11.0), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_05_nw_diagonal_and_skybridge.png")
    bpy.ops.render.render(write_still=True)

    # Shot 6: Rear North-East + Full Uncropped Side-by-Side LOD0 / LOD1 / LOD2 Comparison!
    o1.hide_render = False
    o2.hide_render = False
    o1.location = (0.0, 86.0, 0.0)
    o2.location = (0.0, 172.0, 0.0)
    sun.rotation_euler = (math.radians(48), math.radians(-18), math.radians(145))
    aim((178.0, 205.0, 112.0), (0.0, 82.0, 10.0), lens=32.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_06_rear_ne_and_lods.png")
    bpy.ops.render.render(write_still=True)

    print(f"[QA] Rendered 6 backface-culled Cycles QA images to {PREVIEW_DIR}")


def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    PROJ_DIR.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = make_main_material()

    # Build LOD0 + _Win + _Gls
    bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
    bmg = bmesh.new(); uvg = bmg.loops.layers.uv.new("UVMap")
    build_economics_complex(bm0, uv0, bmw, uvw, bmg, uvg, lod=0)
    bm0.normal_update(); bmw.normal_update(); bmg.normal_update()

    assert len(bm0.verts) < 60000, f"LOD0 vertex count {len(bm0.verts)} exceeds CS2 cap!"
    m0 = bpy.data.meshes.new(f"{ASSET_NAME}_Mesh")
    bm0.to_mesh(m0); bm0.free()
    o0 = bpy.data.objects.new(ASSET_NAME, m0)
    o0.data.materials.append(mat)
    assert len(o0.data.materials) == 1 and o0.data.materials[0].name == ASSET_NAME
    bpy.context.scene.collection.objects.link(o0)

    mw = bpy.data.meshes.new(f"{ASSET_NAME}_Win_Mesh")
    bmw.to_mesh(mw); bmw.free()
    ow = bpy.data.objects.new(f"{ASSET_NAME}_Win", mw)
    assert len(ow.data.materials) == 0, "_Win submesh MUST have 0 materials!"
    bpy.context.scene.collection.objects.link(ow)

    mg = bpy.data.meshes.new(f"{ASSET_NAME}_Gls_Mesh")
    bmg.to_mesh(mg); bmg.free()
    og = bpy.data.objects.new(f"{ASSET_NAME}_Gls", mg)
    assert len(og.data.materials) == 0, "_Gls submesh MUST have 0 materials!"
    bpy.context.scene.collection.objects.link(og)

    # Build LOD1
    bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
    build_economics_complex(bm1, uv1, None, None, None, None, lod=1)
    bm1.normal_update()
    m1 = bpy.data.meshes.new(f"{ASSET_NAME}_LOD1_Mesh")
    bm1.to_mesh(m1); bm1.free()
    o1 = bpy.data.objects.new(f"{ASSET_NAME}_LOD1", m1)
    o1.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o1)

    # Build LOD2
    bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")
    build_economics_complex(bm2, uv2, None, None, None, None, lod=2)
    bm2.normal_update()
    m2 = bpy.data.meshes.new(f"{ASSET_NAME}_LOD2_Mesh")
    bm2.to_mesh(m2); bm2.free()
    o2 = bpy.data.objects.new(f"{ASSET_NAME}_LOD2", m2)
    o2.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o2)

    # Compute exact verified local bounding box across LOD0 + _Win + _Gls
    xs = [v.co.x for m in (m0, mw, mg) for v in m.vertices]
    ys = [v.co.y for m in (m0, mw, mg) for v in m.vertices]
    zs = [v.co.z for m in (m0, mw, mg) for v in m.vertices]
    w_m, d_m, h_m = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)

    # Export all 5 FBX files strictly at origin (0, 0, 0) BEFORE QA layout!
    export_cs2_fbx(o0, PROJ_DIR / f"{ASSET_NAME}.fbx")
    export_cs2_fbx(ow, PROJ_DIR / f"{ASSET_NAME}_Win.fbx")
    export_cs2_fbx(og, PROJ_DIR / f"{ASSET_NAME}_Gls.fbx")
    export_cs2_fbx(o1, PROJ_DIR / f"{ASSET_NAME}_LOD1.fbx")
    export_cs2_fbx(o2, PROJ_DIR / f"{ASSET_NAME}_LOD2.fbx")

    # Write official CS2 settings.json for LOD1 & LOD2 sharedAssets
    settings = {
        "sharedAssets": {
            f"{ASSET_NAME}_LOD1_{s}.png": f"{ASSET_NAME}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        } | {
            f"{ASSET_NAME}_LOD2_{s}.png": f"{ASSET_NAME}_{s}.png"
            for s in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
        }
    }
    (PROJ_DIR / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")

    # Save clean origin-centered Master .blend (LOD1/2 hidden in viewport/render by default)
    o1.hide_viewport = True; o1.hide_render = True
    o2.hide_viewport = True; o2.hide_render = True
    blend_out = BLEND_DIR / f"{ASSET_NAME}_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    # Print exact verified metrics
    f0, v0 = len(m0.polygons), len(m0.vertices)
    fw, vw = len(mw.polygons), len(mw.vertices)
    fg, vg = len(mg.polygons), len(mg.vertices)
    f1, v1 = len(m1.polygons), len(m1.vertices)
    f2, v2 = len(m2.polygons), len(m2.vertices)
    print("=" * 76)
    print(f"[METRICS] {ASSET_NAME}")
    print(f"  Local BBox : X=[{min(xs):.2f}, {max(xs):.2f}] ({w_m:.2f}m) | Y=[{min(ys):.2f}, {max(ys):.2f}] ({d_m:.2f}m) | Z=[{min(zs):.2f}, {max(zs):.2f}] ({h_m:.2f}m)")
    print(f"  LOD0       : {f0:,d} faces | {v0:,d} verts | 1 mat ({o0.data.materials[0].name})")
    print(f"  _Win       : {fw:,d} quads | {vw:,d} verts | {len(ow.data.materials)} mats")
    print(f"  _Gls       : {fg:,d} quads | {vg:,d} verts | {len(og.data.materials)} mats")
    print(f"  LOD1       : {f1:,d} faces | {v1:,d} verts | {f1/max(f0,1)*100:.1f}% of LOD0")
    print(f"  LOD2       : {f2:,d} faces | {v2:,d} verts")
    print(f"  Master     : {blend_out}")
    print("=" * 76)

    # Render Cycles backface-culled QA previews!
    render_qa_previews(o0, ow, og, o1, o2, mat)


if __name__ == "__main__":
    main()
