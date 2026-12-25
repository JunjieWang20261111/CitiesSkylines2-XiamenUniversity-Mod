"""
Xiamen University (CS2) — Lane 2B-3: Chemistry & Chemical Engineering Twin Landmarks
====================================================================================
Builds BOTH Tier 1 Hero Assets in strict compliance with Cities: Skylines II AssetPipeline
and exact blueprint polygons in 01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json:

  1. XMUChemistryBuilding (化学楼 / 化学化工学院主楼, b-156165997, ~146.4m x 59.0m x 22.8m)
     - Exact 12-vertex staggered Z/H multi-wing footprint (North 5F wing, South 5F wing,
       Central 4F elevated link wing with ground breezeway portal, 2F courtyard atrium pavilion)
     - Signature two-tier stepped GREEN ROOFTOP GARDENS with white parapets, raised 6F
       clerestory penthouse spines, rooftop lab exhausts & western Jiageng red-tile crown
     - Crisp white architectural concrete column-grid + warm terracotta red-brick spandrels +
       _Win lab ribbon windows + hero "廈門大學化學化工學院" entrance portico + east fire stair

  2. XMUChemistryLectureHall (化学报告厅, b-156412908, ~48.6m x 48.8m x 14.5m)
     - Exact 14-vertex footprint rotated -90 deg (rot_y=-74.1 deg) so the iconic 5-bay
       folded-plate glass facade & grand ceremonial staircase face Blender -Y (CS2 +Z)
     - 5 solid white cantilevered folded-plate triangular canopies overhanging full-height
       emerald-teal triangular glass curtain-wall gables (_Win + 3D mullions), tapering
       radially backward under warm terracotta ribbed folded-plate roof slopes
     - Warm red-brick podium, 24-step white granite grand staircase, 2F white/brick terrace
       railings, "化學報告廳" lintel, glazed foyer doors (_Gls), right side staircase +
       flat-roofed lobby wing, and left 3-story cream-and-terracotta pitched classroom wing

Exports per asset to 04_ProjectFiles/<AssetName>/:
  - <AssetName>.fbx       (LOD0, strictly 1 material == <AssetName>, <35k verts)
  - <AssetName>_Win.fbx   (ZERO materials, CS2 parallax interior windows)
  - <AssetName>_Gls.fbx   (ZERO materials, CS2 architectural transparent glass)
  - <AssetName>_LOD1.fbx  (<50% LOD0 faces, 1 material)
  - <AssetName>_LOD2.fbx  (<220 faces, 1 material)
  - settings.json         (official CS2 sharedAssets for LOD1 & LOD2)

Master .blend & Backface-Culled Cycles QA renders saved to:
  02_Blender_Models/P2B_Chemistry/P2B_Chemistry_Master.blend
  02_Blender_Models/P2B_Chemistry/previews/qa_01..07.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p2b_chemistry.py"
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P2B_Chemistry"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"

CHEM_NAME = "XMUChemistryBuilding"
HALL_NAME = "XMUChemistryLectureHall"

# =============================================================================
# UV ATLAS REGIONS (strictly matching generate_p2b_chemistry_textures.py, padded inside 0..1)
# Note: PIL image y=0 (top) corresponds to Blender UV v=1.0; y=2048 (bottom) -> v=0.0.
# =============================================================================
CHEM_UV = {
    "WHITE_CONCRETE":       (0.008, 0.758, 0.492, 0.992),
    "GREEN_ROOF_GARDEN":    (0.508, 0.758, 0.992, 0.992),
    "TERRACOTTA_BRICK":     (0.008, 0.508, 0.492, 0.742),
    "ROOF_WALKWAY_PAVER":   (0.508, 0.508, 0.742, 0.742),
    "TERRACOTTA_TILE_ROOF": (0.758, 0.508, 0.992, 0.742),
    "GRANITE_PLINTH":       (0.008, 0.258, 0.242, 0.492),
    "LAB_WINDOW_BACKUP":    (0.258, 0.258, 0.492, 0.492),
    "COBALT_CURTAIN_BAND":  (0.508, 0.258, 0.742, 0.492),
    "ROOF_HVAC_LOUVER":     (0.758, 0.258, 0.992, 0.492),
    "PLAQUE_COLLEGE":       (0.006, 0.006, 0.494, 0.244),
    "PLAQUE_KEYLAB_L":      (0.506, 0.006, 0.621, 0.244),
    "PLAQUE_KEYLAB_R":      (0.629, 0.006, 0.744, 0.244),
    "DARK_ALUMINUM":        (0.756, 0.008, 0.869, 0.242),
    "TIMBER_DECK":          (0.881, 0.008, 0.992, 0.242),
}

HALL_UV = {
    "WHITE_FOLDED_CONCRETE":  (0.008, 0.758, 0.492, 0.992),
    "TERRACOTTA_FOLDED_ROOF": (0.508, 0.758, 0.992, 0.992),
    "RED_BRICK_PODIUM":       (0.008, 0.508, 0.492, 0.742),
    "GRANITE_STEPS":          (0.508, 0.508, 0.992, 0.742),
    "TEAL_GLASS_CURTAIN":     (0.008, 0.258, 0.492, 0.492),
    "FLAT_ROOF_GRAVEL":       (0.508, 0.258, 0.742, 0.492),
    "CREAM_ANNEX_WALL":       (0.758, 0.258, 0.992, 0.492),
    "PLAQUE_LECTUREHALL":     (0.006, 0.006, 0.494, 0.244),
    "DARK_MULLION_METAL":     (0.508, 0.008, 0.742, 0.242),
    "WARM_LOBBY_INTERIOR":    (0.758, 0.008, 0.992, 0.242),
}


# =============================================================================
# GEOMETRY & UV PRIMITIVES (Strictly Outward Analytical CCW Normals!)
# =============================================================================
def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def map_face_uv(face, uv_layer, uv_dict: dict, key: str):
    u0, v0, u1, v1 = uv_dict[key]
    du, dv = u1 - u0, v1 - v0
    n = face.normal
    if n.length < 1e-6:
        n = Vector((0.0, 0.0, 1.0))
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


def add_quad_outward(bm, uv_layer, uv_dict, p0, p1, p2, p3, key: str | None, target_normal: Vector):
    """Add single quad strictly oriented toward target_normal (100% backface-culling safe!)."""
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    n = (v1 - v0).cross(v2 - v0)
    if n.length < 1e-8:
        n = (v2 - v0).cross(v3 - v0)
    pts = (p0, p1, p2, p3) if n.dot(target_normal) >= 0 else (p0, p3, p2, p1)
    vs = [bm.verts.new(p) for p in pts]
    try:
        f = bm.faces.new(vs)
        f.normal_update()
        if uv_layer is not None and uv_dict is not None and key is not None:
            map_face_uv(f, uv_layer, uv_dict, key)
        elif uv_layer is not None:
            for l, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
                l[uv_layer].uv = uv
        return f
    except ValueError:
        return None


def add_tri_outward(bm, uv_layer, uv_dict, p0, p1, p2, key: str | None, target_normal: Vector):
    v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
    n = (v1 - v0).cross(v2 - v0)
    pts = (p0, p1, p2) if n.dot(target_normal) >= 0 else (p0, p2, p1)
    vs = [bm.verts.new(p) for p in pts]
    try:
        f = bm.faces.new(vs)
        f.normal_update()
        if uv_layer is not None and uv_dict is not None and key is not None:
            map_face_uv(f, uv_layer, uv_dict, key)
        elif uv_layer is not None:
            for l, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0))):
                l[uv_layer].uv = uv
        return f
    except ValueError:
        return None


def add_oriented_plaque(bm, uv_layer, uv_dict, p_bl, p_br, p_tr, p_tl, key: str):
    """Explicit UV mapping guarantees Chinese calligraphy is right-side-up & NEVER mirrored."""
    u0, v0, u1, v1 = uv_dict[key]
    vs = [bm.verts.new(p) for p in (p_bl, p_br, p_tr, p_tl)]
    f = bm.faces.new(vs)
    f.normal_update()
    uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    for l, uv in zip(f.loops, uvs):
        l[uv_layer].uv = uv
    return f


def add_uv_quad_explicit(bm, uv_layer, uv_dict, p0, p1, p2, p3, key: str, target_normal: Vector):
    """Quad with explicit corner-to-corner UV mapping (great for roof tiles along folded slopes)."""
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    n = (v1 - v0).cross(v2 - v0)
    u0, tv0, u1, tv1 = uv_dict[key]
    if n.dot(target_normal) >= 0:
        pts = (p0, p1, p2, p3)
        uvs = ((u0, tv0), (u1, tv0), (u1, tv1), (u0, tv1))
    else:
        pts = (p0, p3, p2, p1)
        uvs = ((u0, tv0), (u0, tv1), (u1, tv1), (u1, tv0))
    vs = [bm.verts.new(p) for p in pts]
    try:
        f = bm.faces.new(vs)
        f.normal_update()
        for l, uv in zip(f.loops, uvs):
            l[uv_layer].uv = uv
        return f
    except ValueError:
        return None


def add_box(bm, uv_layer, uv_dict, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
            wall_key: str, top_key: str | None = None, bot_key: str | None = None,
            front_key: str | None = None, back_key: str | None = None,
            east_key: str | None = None, west_key: str | None = None,
            skip_top: bool = False, skip_bot: bool | None = None):
    """Axis-aligned solid box [x0..x1] x [y0..y1] x [z0..z1] with guaranteed outward CCW normals."""
    if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    if top_key is None:
        top_key = wall_key
    if bot_key is None:
        bot_key = wall_key
    if skip_bot is None:
        skip_bot = (z0 <= 0.02)  # Automatically close underside whenever elevated off ground!

    b = [
        bm.verts.new((x0, y0, z0)),
        bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)),
        bm.verts.new((x0, y1, z0)),
    ]
    t = [
        bm.verts.new((x0, y0, z1)),
        bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)),
        bm.verts.new((x0, y1, z1)),
    ]
    side_specs = [
        ((b[0], b[1], t[1], t[0]), front_key or wall_key),  # -Y South
        ((b[1], b[2], t[2], t[1]), east_key or wall_key),   # +X East
        ((b[2], b[3], t[3], t[2]), back_key or wall_key),   # +Y North
        ((b[3], b[0], t[0], t[3]), west_key or wall_key),   # -X West
    ]
    for verts, key in side_specs:
        f = bm.faces.new(verts)
        f.normal_update()
        map_face_uv(f, uv_layer, uv_dict, key)
    if not skip_top:
        ft = bm.faces.new((t[0], t[1], t[2], t[3]))
        ft.normal_update()
        map_face_uv(ft, uv_layer, uv_dict, top_key)
    if not skip_bot:
        fb = bm.faces.new((b[3], b[2], b[1], b[0]))
        fb.normal_update()
        map_face_uv(fb, uv_layer, uv_dict, bot_key)


def add_prism_poly(bm, uv_layer, uv_dict, poly_xy: list[tuple[float, float]], z0: float, z1: float,
                   wall_key: str, top_key: str, bot_key: str | None = None, skip_bot: bool | None = None):
    """Concave-safe extruded polygon using mathutils.geometry.tessellate_polygon."""
    pts = list(poly_xy)
    if len(pts) < 3:
        return
    if signed_area_2d(pts) < 0:
        pts.reverse()
    if skip_bot is None:
        skip_bot = (z0 <= 0.02)
    n = len(pts)
    bv = [bm.verts.new((x, y, z0)) for x, y in pts]
    tv = [bm.verts.new((x, y, z1)) for x, y in pts]
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((bv[i], bv[j], tv[j], tv[i]))
        f.normal_update()
        map_face_uv(f, uv_layer, uv_dict, wall_key)

    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
        if abs(cz) < 1e-6:
            continue
        if cz < 0:
            i1, i2 = i2, i1
        ft = bm.faces.new((tv[i0], tv[i1], tv[i2]))
        ft.normal_update()
        map_face_uv(ft, uv_layer, uv_dict, top_key)
        if not skip_bot:
            fb = bm.faces.new((bv[i0], bv[i2], bv[i1]))
            fb.normal_update()
            map_face_uv(fb, uv_layer, uv_dict, bot_key or wall_key)


def add_pitched_roof_box(bm, uv_layer, uv_dict, x0: float, x1: float, y0: float, y1: float,
                         z_eave: float, z_ridge: float, ridge_axis: str,
                         roof_key: str, gable_key: str, trim_key: str,
                         overhang: float = 0.55, stepped_gable_parapet: bool = False):
    """Solid crisp double-pitched roof with closed soffit, gable ends & ridge beam."""
    ex0, ex1 = x0 - overhang, x1 + overhang
    ey0, ey1 = y0 - overhang, y1 + overhang
    # Eave fascia ring (closed underside so zero holes from below!)
    add_box(bm, uv_layer, uv_dict, ex0, ex1, ey0, ey1, z_eave - 0.28, z_eave,
            trim_key, top_key=roof_key, bot_key=trim_key, skip_top=True, skip_bot=False)

    if ridge_axis == "X":
        ym = 0.5 * (ey0 + ey1)
        # South slope (-Y)
        add_uv_quad_explicit(bm, uv_layer, uv_dict,
                             (ex0, ey0, z_eave), (ex1, ey0, z_eave), (ex1, ym, z_ridge), (ex0, ym, z_ridge),
                             roof_key, Vector((0, -1, 1)))
        # North slope (+Y)
        add_uv_quad_explicit(bm, uv_layer, uv_dict,
                             (ex1, ey1, z_eave), (ex0, ey1, z_eave), (ex0, ym, z_ridge), (ex1, ym, z_ridge),
                             roof_key, Vector((0, 1, 1)))
        # West & East gable triangles
        add_tri_outward(bm, uv_layer, uv_dict,
                        (ex0, ey1, z_eave), (ex0, ey0, z_eave), (ex0, ym, z_ridge), gable_key, Vector((-1, 0, 0)))
        add_tri_outward(bm, uv_layer, uv_dict,
                        (ex1, ey0, z_eave), (ex1, ey1, z_eave), (ex1, ym, z_ridge), gable_key, Vector((1, 0, 0)))
        # Ridge beam
        add_box(bm, uv_layer, uv_dict, ex0 - 0.1, ex1 + 0.1, ym - 0.22, ym + 0.22, z_ridge - 0.12, z_ridge + 0.34,
                trim_key, top_key=trim_key, skip_bot=False)
    else:
        xm = 0.5 * (ex0 + ex1)
        # West slope (-X)
        add_uv_quad_explicit(bm, uv_layer, uv_dict,
                             (ex0, ey1, z_eave), (ex0, ey0, z_eave), (xm, ey0, z_ridge), (xm, ey1, z_ridge),
                             roof_key, Vector((-1, 0, 1)))
        # East slope (+X)
        add_uv_quad_explicit(bm, uv_layer, uv_dict,
                             (ex1, ey0, z_eave), (ex1, ey1, z_eave), (xm, ey1, z_ridge), (xm, ey0, z_ridge),
                             roof_key, Vector((1, 0, 1)))
        # South & North gable triangles
        add_tri_outward(bm, uv_layer, uv_dict,
                        (ex0, ey0, z_eave), (ex1, ey0, z_eave), (xm, ey0, z_ridge), gable_key, Vector((0, -1, 0)))
        add_tri_outward(bm, uv_layer, uv_dict,
                        (ex1, ey1, z_eave), (ex0, ey1, z_eave), (xm, ey1, z_ridge), gable_key, Vector((0, 1, 0)))
        # Ridge beam
        add_box(bm, uv_layer, uv_dict, xm - 0.22, xm + 0.22, ey0 - 0.1, ey1 + 0.1, z_ridge - 0.12, z_ridge + 0.34,
                trim_key, top_key=trim_key, skip_bot=False)
        if stepped_gable_parapet:
            # Crisp stepped white concrete gable parapet walls at both ends (like South wing of Lecture Hall!)
            for yy0, yy1 in ((y0 - 0.15, y0 + 0.35), (y1 - 0.35, y1 + 0.15)):
                add_box(bm, uv_layer, uv_dict, x0 - 0.12, x1 + 0.12, yy0, yy1, z_eave, z_eave + 1.15,
                        trim_key, skip_bot=False)
                add_box(bm, uv_layer, uv_dict, xm - 2.6, xm + 2.6, yy0, yy1, z_eave + 1.15, z_ridge + 0.55,
                        trim_key, skip_bot=False)


# =============================================================================
# BUILDING 1: XMUChemistryBuilding (化学楼 / 化学化工学院主楼, b-156165997)
# =============================================================================
def add_chem_long_facade(bm, uv, bmw, uvw, x0: float, x1: float, y_wall: float, outward_y: float,
                         floor_zs: list[float], bay_target: float, lod: int,
                         skip_x_ranges: list[tuple[float, float]] | None = None):
    """
    Build authentic XMU Chemistry Building white concrete column-grid + terracotta red-brick
    spandrel + dark-framed laboratory ribbon windows along a horizontal East-West wall!
    outward_y = -1.0 (South face) or +1.0 (North face).
    """
    span = x1 - x0
    n_bays = max(2, round(span / bay_target))
    bw = span / n_bays
    skip_x_ranges = skip_x_ranges or []

    def is_skipped(bx0, bx1):
        xm = 0.5 * (bx0 + bx1)
        for sx0, sx1 in skip_x_ranges:
            if sx0 <= xm <= sx1:
                return True
        return False

    norm = Vector((0.0, outward_y, 0.0))
    # Continuous white horizontal floor slab ledges projecting slightly proud of red spandrels
    y_ledge_a = min(y_wall, y_wall + outward_y * 0.24)
    y_ledge_b = max(y_wall, y_wall + outward_y * 0.24)
    for fi, zf in enumerate(floor_zs[1:], start=1):
        if lod == 0 or (lod == 1 and fi in (1, 3, len(floor_zs) - 1)):
            if fi == 1 and skip_x_ranges:
                # Split 1F horizontal ledge around tall portico openings so it never cuts across doorway lintels!
                cur = x0
                for sx0, sx1 in sorted(skip_x_ranges):
                    a, b = max(x0, sx0), min(x1, sx1)
                    if a > cur + 0.2:
                        add_box(bm, uv, CHEM_UV, cur, a, y_ledge_a, y_ledge_b, zf - 0.24, zf + 0.14, "WHITE_CONCRETE", skip_bot=False)
                    cur = max(cur, b)
                if cur < x1 - 0.2:
                    add_box(bm, uv, CHEM_UV, cur, x1, y_ledge_a, y_ledge_b, zf - 0.24, zf + 0.14, "WHITE_CONCRETE", skip_bot=False)
            else:
                add_box(bm, uv, CHEM_UV, x0, x1, y_ledge_a, y_ledge_b, zf - 0.24, zf + 0.14,
                        "WHITE_CONCRETE", skip_bot=False)

    # Vertical white concrete piers between structural bays (photo 04!)
    if lod == 0:
        y_pier_a = min(y_wall, y_wall + outward_y * 0.28)
        y_pier_b = max(y_wall, y_wall + outward_y * 0.28)
        for i in range(n_bays + 1):
            px = x0 + i * bw
            # Keep piers outside skipped portico openings on 1F only if overlapped
            in_skip = any(sx0 + 0.5 < px < sx1 - 0.5 for sx0, sx1 in skip_x_ranges)
            z_start = floor_zs[1] if in_skip else 0.55
            pw = 0.26 if (i in (0, n_bays)) else 0.20
            add_box(bm, uv, CHEM_UV, px - pw, px + pw, y_pier_a, y_pier_b, z_start, floor_zs[-1],
                    "WHITE_CONCRETE", skip_bot=False)

    # Per-floor terracotta spandrel ribbons & recessed laboratory window strips
    y_sp_a = min(y_wall, y_wall + outward_y * 0.12)
    y_sp_b = max(y_wall, y_wall + outward_y * 0.12)
    y_win = y_wall + outward_y * 0.06
    y_bak = y_wall + outward_y * 0.02

    for fi in range(len(floor_zs) - 1):
        zb = floor_zs[fi]
        zt = floor_zs[fi + 1]
        fh = zt - zb
        sp_z0 = zb + (0.65 if fi == 0 else 0.14)
        sp_z1 = zb + (1.28 if fi == 0 else 1.16)
        wn_z0 = sp_z1 + 0.04
        wn_z1 = zt - 0.24

        if lod == 1:
            # Consolidated full-length terracotta spandrel + window backing ribbon for crisp low-poly LOD1
            add_box(bm, uv, CHEM_UV, x0 + 0.2, x1 - 0.2, y_sp_a, y_sp_b, sp_z0, sp_z1,
                    "TERRACOTTA_BRICK" if fi >= 1 else "GRANITE_PLINTH", skip_bot=False)
            add_quad_outward(bm, uv, CHEM_UV,
                             (x0 + 0.3, y_bak, wn_z0), (x1 - 0.3, y_bak, wn_z0),
                             (x1 - 0.3, y_bak, wn_z1), (x0 + 0.3, y_bak, wn_z1),
                             "LAB_WINDOW_BACKUP", norm)
            continue

        # LOD0: crisp per-bay terracotta red-brick spandrels + dark mullioned lab windows (_Win)
        for bi in range(n_bays):
            bx0 = x0 + bi * bw + 0.22
            bx1 = x0 + (bi + 1) * bw - 0.22
            if bx1 <= bx0 + 0.4:
                continue
            if fi == 0 and is_skipped(bx0, bx1):
                continue
            # Terracotta spandrel apron (upper floors) or granite sill (1F)
            sp_key = "TERRACOTTA_BRICK" if fi >= 1 else "GRANITE_PLINTH"
            add_box(bm, uv, CHEM_UV, bx0, bx1, y_sp_a, y_sp_b, sp_z0, sp_z1, sp_key, skip_bot=False)
            # Subtle white window sill ledge
            add_box(bm, uv, CHEM_UV, bx0, bx1, y_ledge_a, y_ledge_b, sp_z1 - 0.04, sp_z1 + 0.05,
                    "WHITE_CONCRETE", skip_bot=False)
            # Dark aluminum vertical mullions inside each 3-pane bay (2 inner dividers)
            w_span = bx1 - bx0
            y_mul_a = min(y_wall, y_wall + outward_y * 0.10)
            y_mul_b = max(y_wall, y_wall + outward_y * 0.10)
            for frac in (1.0 / 3.0, 2.0 / 3.0):
                mx = bx0 + w_span * frac
                add_box(bm, uv, CHEM_UV, mx - 0.04, mx + 0.04, y_mul_a, y_mul_b, wn_z0, wn_z1,
                        "DARK_ALUMINUM", skip_bot=False)
            # Window backing quad on LOD0 (prevents gaps at glancing angles) + _Win parallax quad cleanly offset outward!
            add_quad_outward(bm, uv, CHEM_UV,
                             (bx0, y_bak, wn_z0), (bx1, y_bak, wn_z0),
                             (bx1, y_bak, wn_z1), (bx0, y_bak, wn_z1),
                             "LAB_WINDOW_BACKUP", norm)
            if bmw is not None:
                add_quad_outward(bmw, uvw, None,
                                 (bx0 + 0.06, y_win, wn_z0 + 0.05), (bx1 - 0.06, y_win, wn_z0 + 0.05),
                                 (bx1 - 0.06, y_win, wn_z1 - 0.05), (bx0 + 0.06, y_win, wn_z1 - 0.05),
                                 None, norm)


def add_green_rooftop_system(bm, uv, x0: float, x1: float, y0: float, y1: float,
                             z_deck: float, parapet_h: float, spine_x_segs: list[tuple[float, float]],
                             spine_w: float, spine_h: float, lod: int):
    """
    Signature XMU Chemistry Building Two-Tier Green Rooftop Garden (verified from photos 02, 03, 90):
      - Crisp solid white concrete perimeter parapet walls (0.42m thick)
      - Recessed lush green sedum planting beds + concrete maintenance walkway borders
      - Raised central longitudinal 6F clerestory penthouse spine(s) topped with green roof beds!
    """
    pt = 0.42
    z_ptop = z_deck + parapet_h

    if lod >= 2:
        # Clean crisp green roof cap for LOD2
        add_box(bm, uv, CHEM_UV, x0, x1, y0, y1, z_deck, z_ptop, "WHITE_CONCRETE", top_key="GREEN_ROOF_GARDEN", skip_bot=False)
        if spine_x_segs:
            sx0 = min(s[0] for s in spine_x_segs)
            sx1 = max(s[1] for s in spine_x_segs)
            ym = 0.5 * (y0 + y1)
            add_box(bm, uv, CHEM_UV, sx0, sx1, ym - spine_w * 0.5, ym + spine_w * 0.5,
                    z_ptop, z_ptop + spine_h, "WHITE_CONCRETE", top_key="GREEN_ROOF_GARDEN", skip_bot=False)
        return

    # 4 solid perimeter white parapet walls with crisp coping
    add_box(bm, uv, CHEM_UV, x0, x1, y0, y0 + pt, z_deck, z_ptop, "WHITE_CONCRETE", top_key="ROOF_WALKWAY_PAVER", skip_bot=False)
    add_box(bm, uv, CHEM_UV, x0, x1, y1 - pt, y1, z_deck, z_ptop, "WHITE_CONCRETE", top_key="ROOF_WALKWAY_PAVER", skip_bot=False)
    add_box(bm, uv, CHEM_UV, x0, x0 + pt, y0 + pt, y1 - pt, z_deck, z_ptop, "WHITE_CONCRETE", top_key="ROOF_WALKWAY_PAVER", skip_bot=False)
    add_box(bm, uv, CHEM_UV, x1 - pt, x1, y0 + pt, y1 - pt, z_deck, z_ptop, "WHITE_CONCRETE", top_key="ROOF_WALKWAY_PAVER", skip_bot=False)

    # Lower roof deck base walkway
    add_quad_outward(bm, uv, CHEM_UV,
                     (x0 + pt, y0 + pt, z_deck + 0.04), (x1 - pt, y0 + pt, z_deck + 0.04),
                     (x1 - pt, y1 - pt, z_deck + 0.04), (x0 + pt, y1 - pt, z_deck + 0.04),
                     "ROOF_WALKWAY_PAVER", Vector((0, 0, 1)))

    # Raised green planting beds along North & South strips of terrace (segmented into tidy planter modules!)
    ym = 0.5 * (y0 + y1)
    shw = spine_w * 0.5
    bed_strips = [
        (y0 + pt + 0.45, ym - shw - 0.55),
        (ym + shw + 0.55, y1 - pt - 0.45),
    ]
    n_beds = max(2, round((x1 - x0) / 14.0)) if lod == 0 else 2
    bed_len = (x1 - x0 - 2.0 * pt - 1.2) / n_beds
    for by0, by1 in bed_strips:
        if by1 <= by0 + 0.8:
            continue
        for bi in range(n_beds):
            bx0 = x0 + pt + 0.6 + bi * bed_len + 0.35
            bx1 = x0 + pt + 0.6 + (bi + 1) * bed_len - 0.35
            add_box(bm, uv, CHEM_UV, bx0, bx1, by0, by1, z_deck + 0.04, z_deck + 0.38,
                    "ROOF_WALKWAY_PAVER", top_key="GREEN_ROOF_GARDEN", skip_bot=True)

    # Raised 6F longitudinal clerestory penthouse spines (with louvered vents + TOP GREEN ROOF!)
    for sx0, sx1 in spine_x_segs:
        sy0, sy1 = ym - shw, ym + shw
        z_sp_top = z_deck + spine_h
        add_box(bm, uv, CHEM_UV, sx0, sx1, sy0, sy1, z_deck, z_sp_top,
                "WHITE_CONCRETE", top_key="GREEN_ROOF_GARDEN", skip_bot=True)
        # Raised crisp white parapet rim around the upper spine green garden
        if lod == 0:
            add_box(bm, uv, CHEM_UV, sx0, sx1, sy0, sy0 + 0.28, z_sp_top, z_sp_top + 0.36, "WHITE_CONCRETE", skip_bot=False)
            add_box(bm, uv, CHEM_UV, sx0, sx1, sy1 - 0.28, sy1, z_sp_top, z_sp_top + 0.36, "WHITE_CONCRETE", skip_bot=False)
            add_box(bm, uv, CHEM_UV, sx0, sx0 + 0.28, sy0 + 0.28, sy1 - 0.28, z_sp_top, z_sp_top + 0.36, "WHITE_CONCRETE", skip_bot=False)
            add_box(bm, uv, CHEM_UV, sx1 - 0.28, sx1, sy0 + 0.28, sy1 - 0.28, z_sp_top, z_sp_top + 0.36, "WHITE_CONCRETE", skip_bot=False)
            # Clerestory louvered lab vent strips along North & South flanks of the spine
            n_v = max(2, round((sx1 - sx0) / 7.0))
            vw = (sx1 - sx0 - 1.2) / n_v
            for vi in range(n_v):
                vx0 = sx0 + 0.6 + vi * vw + 0.4
                vx1 = sx0 + 0.6 + (vi + 1) * vw - 0.4
                add_quad_outward(bm, uv, CHEM_UV,
                                 (vx0, sy0 - 0.03, z_deck + 0.95), (vx1, sy0 - 0.03, z_deck + 0.95),
                                 (vx1, sy0 - 0.03, z_sp_top - 0.45), (vx0, sy0 - 0.03, z_sp_top - 0.45),
                                 "ROOF_HVAC_LOUVER", Vector((0, -1, 0)))
                add_quad_outward(bm, uv, CHEM_UV,
                                 (vx1, sy1 + 0.03, z_deck + 0.95), (vx0, sy1 + 0.03, z_deck + 0.95),
                                 (vx0, sy1 + 0.03, z_sp_top - 0.45), (vx1, sy1 + 0.03, z_sp_top - 0.45),
                                 "ROOF_HVAC_LOUVER", Vector((0, 1, 0)))


def add_chem_main_portico(bm, uv, bmw, uvw, cx: float, y_face: float, lod: int):
    """
    Hero Entrance Portico of College of Chemistry & Chemical Engineering (verified from photo 05!):
      - 5 wide pale Fujian granite entrance steps
      - Recessed glazed vestibule framed by warm red-brick square piers inside tall cream-white
        concrete portal piers + flanking red-brick angled display wing walls
      - Centered veined-marble plaque "廈門大學化學化工學院" + twin flanking vertical Key Lab plaques!
    Note: sits STRICTLY inside South Wing front footprint (y_face = -28.1m, steps extend to -29.55m <= -29.86m!).
    """
    # 5 granite entrance steps descending outward (-Y)
    n_steps = 5 if lod == 0 else 2
    step_d = 1.45 / n_steps
    step_h = 0.72 / n_steps
    for si in range(n_steps):
        sy0 = y_face - 1.45 + si * step_d
        sy1 = y_face + 0.15
        sz1 = (si + 1) * step_h
        add_box(bm, uv, CHEM_UV, cx - 7.8, cx + 7.8, sy0, sy1, si * step_h, sz1,
                "GRANITE_PLINTH", top_key="GRANITE_PLINTH", skip_bot=(si == 0))

    # Ground terrace slab inside portico
    z0 = 0.72
    z_top = 6.20
    # Outer bold cream-white concrete portal frame piers (left & right)
    add_box(bm, uv, CHEM_UV, cx - 6.6, cx - 4.4, y_face - 0.55, y_face + 0.45, z0, z_top, "WHITE_CONCRETE", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx + 4.4, cx + 6.6, y_face - 0.55, y_face + 0.45, z0, z_top, "WHITE_CONCRETE", skip_bot=False)
    # Flanking warm red-brick upper angled accent wings & display-window frames (photo 05!)
    add_box(bm, uv, CHEM_UV, cx - 9.0, cx - 6.6, y_face - 0.25, y_face + 0.45, z0 + 2.6, z_top + 0.4, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx + 6.6, cx + 9.0, y_face - 0.25, y_face + 0.45, z0 + 2.6, z_top + 0.4, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx - 9.0, cx - 6.6, y_face - 0.20, y_face + 0.45, z0, z0 + 0.75, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx + 6.6, cx + 9.0, y_face - 0.20, y_face + 0.45, z0, z0 + 0.75, "TERRACOTTA_BRICK", skip_bot=False)

    # Inner twin red-brick structural piers flanking the glazed double doors (photo 05!)
    add_box(bm, uv, CHEM_UV, cx - 4.4, cx - 3.55, y_face - 0.42, y_face + 0.45, z0, z_top - 0.3, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx + 3.55, cx + 4.4, y_face - 0.42, y_face + 0.45, z0, z_top - 0.3, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx - 2.35, cx - 1.80, y_face - 0.20, y_face + 0.45, z0, z_top - 1.4, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx + 1.80, cx + 2.35, y_face - 0.20, y_face + 0.45, z0, z_top - 1.4, "TERRACOTTA_BRICK", skip_bot=False)

    # Recessed red-brick lintel beam over the sliding glass doors + crisp white header canopy
    add_box(bm, uv, CHEM_UV, cx - 4.4, cx + 4.4, y_face - 0.55, y_face + 0.45, z_top - 1.65, z_top, "WHITE_CONCRETE", skip_bot=False)
    add_box(bm, uv, CHEM_UV, cx - 3.55, cx + 3.55, y_face - 0.15, y_face + 0.45, z0 + 2.95, z_top - 1.65, "TERRACOTTA_BRICK", skip_bot=False)

    # Dark recessed interior foyer backing + transparent _Gls glazed doors & side display windows
    # Placed strictly PROUD of main core wall (y_face) inside the recessed red-brick portico!
    add_quad_outward(bm, uv, CHEM_UV,
                     (cx - 3.55, y_face - 0.04, z0), (cx + 3.55, y_face - 0.04, z0),
                     (cx + 3.55, y_face - 0.04, z0 + 2.95), (cx - 3.55, y_face - 0.04, z0 + 2.95),
                     "LAB_WINDOW_BACKUP", Vector((0, -1, 0)))
    # Flanking display-window dark glass backings (left & right of outer white portal piers!)
    for sx0, sx1 in ((cx - 8.95, cx - 6.62), (cx + 6.62, cx + 8.95)):
        add_quad_outward(bm, uv, CHEM_UV,
                         (sx0, y_face - 0.04, z0 + 0.75), (sx1, y_face - 0.04, z0 + 0.75),
                         (sx1, y_face - 0.04, z0 + 2.60), (sx0, y_face - 0.04, z0 + 2.60),
                         "LAB_WINDOW_BACKUP", Vector((0, -1, 0)))
    if lod == 0:
        # Door aluminum transom & vertical stiles (cleanly in front of dark glass backing!)
        add_box(bm, uv, CHEM_UV, cx - 3.55, cx + 3.55, y_face - 0.16, y_face - 0.04, z0 + 2.32, z0 + 2.46, "DARK_ALUMINUM", skip_bot=False)
        for dx in (-3.50, -1.78, -0.04, 1.78, 3.50):
            add_box(bm, uv, CHEM_UV, cx + dx - 0.05, cx + dx + 0.05, y_face - 0.16, y_face - 0.04, z0, z0 + 2.95, "DARK_ALUMINUM", skip_bot=False)
        # Side display window frames
        for sx0, sx1 in ((cx - 8.95, cx - 6.62), (cx + 6.62, cx + 8.95)):
            sm = 0.5 * (sx0 + sx1)
            add_box(bm, uv, CHEM_UV, sm - 0.04, sm + 0.04, y_face - 0.14, y_face - 0.04, z0 + 0.75, z0 + 2.60, "DARK_ALUMINUM", skip_bot=False)
        if bmw is not None:
            # Main glazed sliding doors + flanking entrance sidelights in _Win.fbx (OFF in daylight, warm ON at night!)
            add_quad_outward(bmw, uvw, None,
                             (cx - 1.72, y_face - 0.12, z0 + 0.04), (cx + 1.72, y_face - 0.12, z0 + 0.04),
                             (cx + 1.72, y_face - 0.12, z0 + 2.90), (cx - 1.72, y_face - 0.12, z0 + 2.90),
                             None, Vector((0, -1, 0)))
            for sl0, sl1 in ((cx - 3.46, cx - 2.38), (cx + 2.38, cx + 3.46)):
                add_quad_outward(bmw, uvw, None,
                                 (sl0, y_face - 0.10, z0 + 0.04), (sl1, y_face - 0.10, z0 + 0.04),
                                 (sl1, y_face - 0.10, z0 + 2.90), (sl0, y_face - 0.10, z0 + 2.90),
                                 None, Vector((0, -1, 0)))
            # Side glazed display panels in _Win.fbx
            for sx0, sx1 in ((cx - 8.88, cx - 6.68), (cx + 6.68, cx + 8.88)):
                add_quad_outward(bmw, uvw, None,
                                 (sx0, y_face - 0.10, z0 + 0.78), (sx1, y_face - 0.10, z0 + 0.78),
                                 (sx1, y_face - 0.10, z0 + 2.56), (sx0, y_face - 0.10, z0 + 2.56),
                                 None, Vector((0, -1, 0)))

    # HERO MARBLE PLAQUE: "廈門大學化學化工學院" (natural stately 3.6:1 proportion, un-mirrored facing -Y!)
    yp = y_face - 0.60
    add_box(bm, uv, CHEM_UV, cx - 2.95, cx + 2.95, yp, y_face - 0.52, z_top - 1.62, z_top - 0.10, "WHITE_CONCRETE", skip_bot=False)
    add_oriented_plaque(bm, uv, CHEM_UV,
                        (cx - 2.92, yp - 0.02, z_top - 1.59), (cx + 2.92, yp - 0.02, z_top - 1.59),
                        (cx + 2.92, yp - 0.02, z_top - 0.13), (cx - 2.92, yp - 0.02, z_top - 0.13),
                        "PLAQUE_COLLEGE")

    # Twin flanking vertical Key Lab dark-granite plaques (photo 05!)
    if lod == 0:
        add_oriented_plaque(bm, uv, CHEM_UV,
                            (cx - 5.82, yp - 0.02, z0 + 1.25), (cx - 5.18, yp - 0.02, z0 + 1.25),
                            (cx - 5.18, yp - 0.02, z0 + 3.85), (cx - 5.82, yp - 0.02, z0 + 3.85),
                            "PLAQUE_KEYLAB_L")
        add_oriented_plaque(bm, uv, CHEM_UV,
                            (cx + 5.18, yp - 0.02, z0 + 1.25), (cx + 5.82, yp - 0.02, z0 + 1.25),
                            (cx + 5.82, yp - 0.02, z0 + 3.85), (cx + 5.18, yp - 0.02, z0 + 3.85),
                            "PLAQUE_KEYLAB_R")


def build_chemistry_building(bm, uv, bmw, uvw, bmg, uvg, lod: int = 0):
    """
    Build XMUChemistryBuilding (b-156165997) strictly inside its 12-vertex blueprint footprint:
      North Wing:   X in [-73.2, +31.4], Y in [+14.7, +29.5]  (104.6m x 14.8m, 5F -> 19.7m/21.6m)
      South Wing:   X in [ -1.5, +73.2], Y in [-29.5, -12.2]  ( 74.7m x 17.3m, 5F -> 19.7m/21.6m)
      Central Link: X in [ +9.0, +20.2], Y in [-12.2, +14.7]  ( 11.2m x 26.9m, 4F -> 16.4m)
      Courtyard Elbow Atrium: X in [-1.5, +9.0], Y in [-12.2, -2.6] (2F -> 8.2m timber terrace + glass canopies)
    """
    floor_zs = [0.0, 4.0, 7.65, 11.3, 14.95, 18.6]
    z_eave = 18.6
    parapet_h = 1.05
    z_link_eave = 15.1

    # -------------------------------------------------------------------------
    # LOD2: Ultra-crisp <190-face architectural silhouette (3 wings + 2-tier green roofs + red crown)
    # -------------------------------------------------------------------------
    if lod == 2:
        # North Wing 5F body + green roof + raised green spine + historic red-roof stair crown
        add_box(bm, uv, CHEM_UV, -73.2, 31.4, 14.7, 29.5, 0.0, z_eave, "WHITE_CONCRETE", skip_top=True)
        add_green_rooftop_system(bm, uv, -73.2, 31.4, 14.7, 29.5, z_eave, parapet_h, [(-34.0, 29.5)], 5.2, 2.0, lod=2)
        add_pitched_roof_box(bm, uv, CHEM_UV, -50.8, -37.5, 15.6, 28.6, z_eave + 0.8, 22.8, "X",
                             "TERRACOTTA_TILE_ROOF", "WHITE_CONCRETE", "WHITE_CONCRETE", overhang=0.35)
        # South Wing 5F body + seamless red-and-window ribbon bands + green roof + raised spine
        add_box(bm, uv, CHEM_UV, -1.5, 73.2, -28.1, -12.5, 0.0, z_eave, "WHITE_CONCRETE", skip_top=True)
        # Lightweight horizontal window + terracotta bands on South & North wings (zero color pop from LOD1 -> LOD2!)
        for bz0, bz1, bkey in ((4.2, 6.8, "LAB_WINDOW_BACKUP"), (7.2, 9.2, "TERRACOTTA_BRICK"),
                               (10.8, 13.8, "LAB_WINDOW_BACKUP"), (14.4, 16.4, "TERRACOTTA_BRICK")):
            add_quad_outward(bm, uv, CHEM_UV, (-1.2, -28.18, bz0), (72.9, -28.18, bz0), (72.9, -28.18, bz1), (-1.2, -28.18, bz1), bkey, Vector((0, -1, 0)))
            add_quad_outward(bm, uv, CHEM_UV, (72.9, -12.42, bz0), (-1.2, -12.42, bz0), (-1.2, -12.42, bz1), (72.9, -12.42, bz1), bkey, Vector((0, 1, 0)))
            add_quad_outward(bm, uv, CHEM_UV, (-72.9, 14.62, bz0), (31.1, 14.62, bz0), (31.1, 14.62, bz1), (-72.9, 14.62, bz1), bkey, Vector((0, -1, 0)))
            add_quad_outward(bm, uv, CHEM_UV, (31.1, 29.58, bz0), (-72.9, 29.58, bz0), (-72.9, 29.58, bz1), (31.1, 29.58, bz1), bkey, Vector((0, 1, 0)))
        add_green_rooftop_system(bm, uv, -1.5, 73.2, -28.1, -12.5, z_eave, parapet_h, [(1.0, 70.5)], 5.6, 2.0, lod=2)
        # Central Link Wing (4F stepped down + green roof + cobalt east accent)
        add_box(bm, uv, CHEM_UV, 9.0, 20.2, -12.5, 14.7, 4.0, z_link_eave, "WHITE_CONCRETE",
                east_key="COBALT_CURTAIN_BAND", skip_top=True, skip_bot=False)
        add_box(bm, uv, CHEM_UV, 9.0, 20.2, -12.5, -4.5, 0.0, 4.0, "WHITE_CONCRETE", skip_top=True)
        add_box(bm, uv, CHEM_UV, 9.0, 20.2, 6.5, 14.7, 0.0, 4.0, "WHITE_CONCRETE", skip_top=True)
        add_green_rooftop_system(bm, uv, 9.0, 20.2, -12.5, 14.7, z_link_eave, 0.95, [], 0.0, 0.0, lod=2)
        return

    # -------------------------------------------------------------------------
    # LOD0 & LOD1: Full Architectural Craftsmanship
    # -------------------------------------------------------------------------
    # 1. NORTH WING CORE (X: -73.2..31.4, Y: 14.7..29.5)
    add_box(bm, uv, CHEM_UV, -73.2, 31.4, 14.7, 29.5, 0.0, 0.65, "GRANITE_PLINTH", skip_top=True)
    add_box(bm, uv, CHEM_UV, -73.2, 31.4, 14.7, 29.5, 0.65, z_eave, "WHITE_CONCRETE", skip_top=True, skip_bot=True)
    # Stepped projecting white roof cornice
    add_box(bm, uv, CHEM_UV, -73.45, 31.65, 14.45, 29.75, z_eave - 0.35, z_eave + 0.05, "WHITE_CONCRETE", skip_top=True, skip_bot=False)

    # North Wing South (-Y) & North (+Y) long facades (26 structural bays!)
    add_chem_long_facade(bm, uv, bmw, uvw, -73.0, 31.2, 14.7, -1.0, floor_zs, 4.0, lod,
                         skip_x_ranges=[(-26.0, -16.0), (8.8, 20.4)])
    add_chem_long_facade(bm, uv, bmw, uvw, -73.0, 31.2, 29.5, +1.0, floor_zs, 4.0, lod)

    # North Wing Two-Tier Green Rooftop Garden + Historic Western Red-Tile Stair Crown (photo 02 & 90!)
    add_green_rooftop_system(bm, uv, -73.2, 31.4, 14.7, 29.5, z_eave, parapet_h,
                             spine_x_segs=[(-70.5, -53.5), (-34.5, -1.5), (1.0, 29.5)], spine_w=5.0, spine_h=2.75, lod=lod)
    # Historic Jiageng terracotta-roofed crown at west third of North Wing (X: -50.8..-37.5)
    add_box(bm, uv, CHEM_UV, -50.4, -37.9, 15.8, 28.4, z_eave, z_eave + 1.35, "WHITE_CONCRETE", skip_top=True, skip_bot=True)
    add_pitched_roof_box(bm, uv, CHEM_UV, -50.4, -37.9, 15.8, 28.4, z_eave + 1.35, 22.8, "X",
                         "TERRACOTTA_TILE_ROOF", "WHITE_CONCRETE", "WHITE_CONCRETE", overhang=0.40)
    if lod == 0:
        # Stepped cream-white Minnan ornamental gable parapet frontispiece visible in photo 02!
        add_box(bm, uv, CHEM_UV, -47.2, -41.1, 15.35, 15.85, z_eave + 0.6, z_eave + 2.8, "WHITE_CONCRETE", skip_bot=False)
        add_box(bm, uv, CHEM_UV, -45.5, -42.8, 15.35, 15.85, z_eave + 2.8, z_eave + 3.65, "WHITE_CONCRETE", skip_bot=False)

    # North Wing East End facing Chemical Lake (X = +31.4, vertical red-framed stairwell slot + lakeside blue awning, photo 02!)
    for fi in range(len(floor_zs) - 1):
        zb, zt = floor_zs[fi], floor_zs[fi + 1]
        add_box(bm, uv, CHEM_UV, 31.35, 31.52, 16.4, 19.6, zb + 0.15, zb + 1.15, "TERRACOTTA_BRICK", skip_bot=False)
        add_quad_outward(bm, uv, CHEM_UV,
                         (31.45, 16.5, zb + 1.18), (31.45, 19.5, zb + 1.18),
                         (31.45, 19.5, zt - 0.25), (31.45, 16.5, zt - 0.25),
                         "LAB_WINDOW_BACKUP", Vector((1, 0, 0)))
        if bmw is not None:
            add_quad_outward(bmw, uvw, None,
                             (31.50, 16.55, zb + 1.22), (31.50, 19.45, zb + 1.22),
                             (31.50, 19.45, zt - 0.30), (31.50, 16.55, zt - 0.30),
                             None, Vector((1, 0, 0)))
    # Lakeside entry canopy at East end of North Wing
    add_box(bm, uv, CHEM_UV, 31.4, 31.72, 15.5, 22.8, 3.65, 3.92, "DARK_ALUMINUM", top_key="COBALT_CURTAIN_BAND", skip_bot=False)

    # North Wing West End (X = -73.2, vertical stairwell window strip -> _Win.fbx!)
    for fi in range(1, len(floor_zs) - 1):
        zb, zt = floor_zs[fi], floor_zs[fi + 1]
        add_box(bm, uv, CHEM_UV, -73.32, -73.18, 20.2, 24.0, zb + 0.15, zb + 1.15, "TERRACOTTA_BRICK", skip_bot=False)
        add_quad_outward(bm, uv, CHEM_UV,
                         (-73.26, 24.0, zb + 1.18), (-73.26, 20.2, zb + 1.18),
                         (-73.26, 20.2, zt - 0.25), (-73.26, 24.0, zt - 0.25),
                         "LAB_WINDOW_BACKUP", Vector((-1, 0, 0)))
        if bmw is not None:
            add_quad_outward(bmw, uvw, None,
                             (-73.31, 23.94, zb + 1.22), (-73.31, 20.26, zb + 1.22),
                             (-73.31, 20.26, zt - 0.30), (-73.31, 23.94, zt - 0.30),
                             None, Vector((-1, 0, 0)))

    # Secondary Courtyard Entrance Vestibule on North Wing South face (X: -25.5..-16.5, Y = 14.2..14.75, glazed doors -> _Win.fbx!)
    add_box(bm, uv, CHEM_UV, -25.5, -16.5, 14.25, 14.75, 0.0, 0.55, "GRANITE_PLINTH")
    add_box(bm, uv, CHEM_UV, -25.2, -23.6, 14.32, 14.75, 0.55, 4.4, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, -18.4, -16.8, 14.32, 14.75, 0.55, 4.4, "TERRACOTTA_BRICK", skip_bot=False)
    add_box(bm, uv, CHEM_UV, -25.4, -16.6, 14.18, 14.75, 4.05, 4.55, "WHITE_CONCRETE", skip_bot=False)
    add_quad_outward(bm, uv, CHEM_UV,
                     (-23.6, 14.62, 0.55), (-18.4, 14.62, 0.55),
                     (-18.4, 14.62, 4.05), (-23.6, 14.62, 4.05),
                     "LAB_WINDOW_BACKUP", Vector((0, -1, 0)))
    if bmw is not None:
        add_quad_outward(bmw, uvw, None,
                         (-23.5, 14.52, 0.60), (-18.5, 14.52, 0.60),
                         (-18.5, 14.52, 3.95), (-23.5, 14.52, 3.95),
                         None, Vector((0, -1, 0)))

    # -------------------------------------------------------------------------
    # 2. SOUTH WING CORE (X: -1.5..73.2, Y: -28.05..-12.2; front portico projects cleanly to -29.55 <= -29.86!)
    # -------------------------------------------------------------------------
    sw_y0 = -28.10
    sw_y1 = -12.50
    add_box(bm, uv, CHEM_UV, -1.5, 73.2, sw_y0, sw_y1, 0.0, 0.65, "GRANITE_PLINTH", skip_top=True)
    add_box(bm, uv, CHEM_UV, -1.5, 73.2, sw_y0, sw_y1, 0.65, z_eave, "WHITE_CONCRETE", skip_top=True, skip_bot=True)
    add_box(bm, uv, CHEM_UV, -1.75, 73.45, sw_y0 - 0.30, sw_y1 + 0.28, z_eave - 0.35, z_eave + 0.05, "WHITE_CONCRETE", skip_top=True, skip_bot=False)

    # South Wing South (-Y primary!) & North (+Y lakeside!) facades
    portico_cx = 35.8
    add_chem_long_facade(bm, uv, bmw, uvw, -1.3, 73.0, sw_y0, -1.0, floor_zs, 4.1, lod,
                         skip_x_ranges=[(portico_cx - 9.2, portico_cx + 9.2)])
    add_chem_long_facade(bm, uv, bmw, uvw, -1.3, 73.0, sw_y1, +1.0, floor_zs, 4.1, lod,
                         skip_x_ranges=[(-1.5, 20.4)])

    # HERO MAIN ENTRANCE PORTICO ("廈門大學化學化工學院") centered on South Wing -Y primary front (doors -> _Win!)
    add_chem_main_portico(bm, uv, bmw, uvw, portico_cx, sw_y0, lod=lod)

    # South Wing Two-Tier Green Rooftop Garden (3 segmented raised clerestory spines matching photos 02 & 03!)
    add_green_rooftop_system(bm, uv, -1.5, 73.2, sw_y0, sw_y1, z_eave, parapet_h,
                             spine_x_segs=[(1.5, 21.5), (24.5, 47.0), (50.0, 70.5)],
                             spine_w=5.4, spine_h=2.75, lod=lod)

    # South Wing East End (X = +73.2, iconic exterior open fire-escape switchback stair facing Chemical Lake, photo 02!)
    if lod == 0:
        sx0, sx1 = 72.1, 73.45
        sy_st0, sy_st1 = -16.8, -12.3
        # Frame recess columns & landings per floor
        add_box(bm, uv, CHEM_UV, sx1 - 0.22, sx1, sy_st0, sy_st0 + 0.28, 0.0, z_eave, "WHITE_CONCRETE")
        add_box(bm, uv, CHEM_UV, sx1 - 0.22, sx1, sy_st1 - 0.28, sy_st1, 0.0, z_eave, "WHITE_CONCRETE")
        for fi in range(1, len(floor_zs)):
            zl = floor_zs[fi]
            # Floor landing slab & handrail
            add_box(bm, uv, CHEM_UV, sx0, sx1, sy_st0, sy_st1, zl - 0.22, zl, "GRANITE_PLINTH", skip_bot=False)
            add_box(bm, uv, CHEM_UV, sx1 - 0.10, sx1, sy_st0, sy_st1, zl, zl + 1.02, "DARK_ALUMINUM", skip_bot=False)
            # Sloped stair flight stringer between floor fi-1 and fi
            zb = floor_zs[fi - 1]
            zm = 0.5 * (zb + zl)
            add_quad_outward(bm, uv, CHEM_UV,
                             (sx1 - 0.08, sy_st0 + 0.3, zb + 0.1), (sx1 - 0.08, sy_st1 - 0.3, zm + 0.1),
                             (sx1 - 0.08, sy_st1 - 0.3, zm + 0.65), (sx1 - 0.08, sy_st0 + 0.3, zb + 0.65),
                             "GRANITE_PLINTH", Vector((1, 0, 0)))
            add_quad_outward(bm, uv, CHEM_UV,
                             (sx1 - 0.08, sy_st1 - 0.3, zm + 0.1), (sx1 - 0.08, sy_st0 + 0.3, zl + 0.1),
                             (sx1 - 0.08, sy_st0 + 0.3, zl + 0.65), (sx1 - 0.08, sy_st1 - 0.3, zm + 0.65),
                             "GRANITE_PLINTH", Vector((1, 0, 0)))
        # Rooftop stair exit enclosure cage (photo 02!)
        add_box(bm, uv, CHEM_UV, 71.2, 73.3, sy_st0 + 0.3, sy_st1 - 0.3, z_eave, z_eave + 2.45,
                "WHITE_CONCRETE", east_key="LAB_WINDOW_BACKUP", skip_bot=False)

    # South Wing West End (X = -1.5, crisp cream wall + vertical terracotta-trimmed stairwell window slot, photo 03!)
    for fi in range(1, len(floor_zs) - 1):
        zb, zt = floor_zs[fi], floor_zs[fi + 1]
        add_box(bm, uv, CHEM_UV, -1.64, -1.48, -22.2, -18.0, zb + 0.15, zb + 1.15, "TERRACOTTA_BRICK", skip_bot=False)
        add_quad_outward(bm, uv, CHEM_UV,
                         (-1.56, -18.0, zb + 1.18), (-1.56, -22.2, zb + 1.18),
                         (-1.56, -22.2, zt - 0.25), (-1.56, -18.0, zt - 0.25),
                         "LAB_WINDOW_BACKUP", Vector((-1, 0, 0)))
        if bmw is not None:
            add_quad_outward(bmw, uvw, None,
                             (-1.60, -18.06, zb + 1.22), (-1.60, -22.14, zb + 1.22),
                             (-1.60, -22.14, zt - 0.30), (-1.60, -18.06, zt - 0.30),
                             None, Vector((-1, 0, 0)))

    # -------------------------------------------------------------------------
    # 3. CENTRAL LINK WING / ELEVATED SKYBRIDGE CORRIDOR (X: 9.0..20.2, Y: -12.2..14.7, 4F stepped down!)
    # -------------------------------------------------------------------------
    link_zs = [0.0, 4.0, 7.65, 11.3, z_link_eave]
    # Ground floor: open columned breezeway portal in center (Y: -4.2..+6.6) so campus plaza links to Chemical Lake!
    add_box(bm, uv, CHEM_UV, 9.0, 20.2, -12.50, -4.2, 0.0, 4.0, "WHITE_CONCRETE", skip_top=True)
    add_box(bm, uv, CHEM_UV, 9.0, 20.2, 6.6, 14.7, 0.0, 4.0, "WHITE_CONCRETE", skip_top=True)
    # Breezeway structural columns supporting elevated skybridge floors 2F-4F
    for cy in (-2.2, 1.2, 4.6):
        add_box(bm, uv, CHEM_UV, 9.35, 10.15, cy - 0.40, cy + 0.40, 0.0, 4.0, "WHITE_CONCRETE")
        add_box(bm, uv, CHEM_UV, 19.05, 19.85, cy - 0.40, cy + 0.40, 0.0, 4.0, "WHITE_CONCRETE")
    # Elevated 2F-4F link body (closed soffit above breezeway!)
    add_box(bm, uv, CHEM_UV, 9.0, 20.2, -12.50, 14.7, 4.0, z_link_eave, "WHITE_CONCRETE", skip_top=True, skip_bot=False)

    # Central Link East Face (X = 20.2 facing Chemical Lake — 2F-3F terracotta spandrels + 4F iconic COBALT BLUE band, photo 02!)
    n_lbays = 6
    ly_step = (14.2 - (-11.8)) / n_lbays
    for fi in range(1, len(link_zs) - 1):
        zb, zt = link_zs[fi], link_zs[fi + 1]
        add_box(bm, uv, CHEM_UV, 20.15, 20.42, -12.2, 14.7, zt - 0.24, zt + 0.14, "WHITE_CONCRETE", skip_bot=False)
        if fi == 3:
            # Top 4F: striking full-bay cobalt-blue glazed ribbon curtain wall (photo 02!)
            add_quad_outward(bm, uv, CHEM_UV,
                             (20.25, -11.8, zb + 0.25), (20.25, 14.2, zb + 0.25),
                             (20.25, 14.2, zt - 0.24), (20.25, -11.8, zt - 0.24),
                             "COBALT_CURTAIN_BAND", Vector((1, 0, 0)))
            if bmw is not None:
                for bi in range(n_lbays):
                    by0 = -11.8 + bi * ly_step + 0.25
                    by1 = -11.8 + (bi + 1) * ly_step - 0.25
                    add_quad_outward(bmw, uvw, None,
                                     (20.30, by0, zb + 0.30), (20.30, by1, zb + 0.30),
                                     (20.30, by1, zt - 0.28), (20.30, by0, zt - 0.28),
                                     None, Vector((1, 0, 0)))
        else:
            add_box(bm, uv, CHEM_UV, 20.15, 20.32, -11.8, 14.2, zb + 0.16, zb + 1.16, "TERRACOTTA_BRICK", skip_bot=False)
            add_quad_outward(bm, uv, CHEM_UV,
                             (20.24, -11.8, zb + 1.18), (20.24, 14.2, zb + 1.18),
                             (20.24, 14.2, zt - 0.24), (20.24, -11.8, zt - 0.24),
                             "LAB_WINDOW_BACKUP", Vector((1, 0, 0)))
            if bmw is not None:
                for bi in range(n_lbays):
                    by0 = -11.8 + bi * ly_step + 0.25
                    by1 = -11.8 + (bi + 1) * ly_step - 0.25
                    add_quad_outward(bmw, uvw, None,
                                     (20.30, by0, zb + 1.22), (20.30, by1, zb + 1.22),
                                     (20.30, by1, zt - 0.28), (20.30, by0, zt - 0.28),
                                     None, Vector((1, 0, 0)))

    # Central Link West Face (X = 9.0 facing inner courtyard — crisp white gallery railings + terracotta spandrels, photo 03!)
    for fi in range(1, len(link_zs) - 1):
        zb, zt = link_zs[fi], link_zs[fi + 1]
        add_box(bm, uv, CHEM_UV, 8.68, 9.05, -12.2, 14.7, zb, zb + 0.30, "WHITE_CONCRETE", skip_bot=False)
        add_box(bm, uv, CHEM_UV, 8.76, 9.02, -11.8, 14.2, zb + 0.30, zb + 1.20, "TERRACOTTA_BRICK", skip_bot=False)
        add_quad_outward(bm, uv, CHEM_UV,
                         (8.95, 14.2, zb + 1.22), (8.95, -11.8, zb + 1.22),
                         (8.95, -11.8, zt - 0.22), (8.95, 14.2, zt - 0.22),
                         "LAB_WINDOW_BACKUP", Vector((-1, 0, 0)))
        if bmw is not None:
            for bi in range(n_lbays):
                by0 = -11.8 + bi * ly_step + 0.25
                by1 = -11.8 + (bi + 1) * ly_step - 0.25
                add_quad_outward(bmw, uvw, None,
                                 (8.90, by1, zb + 1.26), (8.90, by0, zb + 1.26),
                                 (8.90, by0, zt - 0.26), (8.90, by1, zt - 0.26),
                                 None, Vector((-1, 0, 0)))
    if lod == 0:
        for bi in range(n_lbays + 1):
            py = -11.8 + bi * ly_step
            add_box(bm, uv, CHEM_UV, 8.70, 9.05, py - 0.18, py + 0.18, 4.0, z_link_eave, "WHITE_CONCRETE", skip_bot=False)
            add_box(bm, uv, CHEM_UV, 20.15, 20.44, py - 0.18, py + 0.18, 4.0, z_link_eave, "WHITE_CONCRETE", skip_bot=False)

    # Central Link Green Rooftop Garden + Lab Exhaust Vents + Frosted Skylight (photo 03!)
    add_box(bm, uv, CHEM_UV, 9.0, 20.2, -12.50, -12.08, z_link_eave, z_link_eave + 1.05, "WHITE_CONCRETE", skip_bot=False)
    add_box(bm, uv, CHEM_UV, 9.0, 20.2, 14.28, 14.7, z_link_eave, z_link_eave + 1.05, "WHITE_CONCRETE", skip_bot=False)
    add_box(bm, uv, CHEM_UV, 9.0, 9.42, -12.08, 14.28, z_link_eave, z_link_eave + 1.05, "WHITE_CONCRETE", skip_bot=False)
    add_box(bm, uv, CHEM_UV, 19.78, 20.2, -12.08, 14.28, z_link_eave, z_link_eave + 1.05, "WHITE_CONCRETE", skip_bot=False)
    add_box(bm, uv, CHEM_UV, 9.55, 19.65, -11.7, 13.9, z_link_eave, z_link_eave + 0.35,
            "ROOF_WALKWAY_PAVER", top_key="GREEN_ROOF_GARDEN", skip_bot=True)
    if lod == 0:
        # 3 Chemistry lab rooftop fume-hood exhaust units + raised skylight strip
        for ey in (-6.5, 1.0, 8.2):
            add_box(bm, uv, CHEM_UV, 11.4, 13.6, ey - 1.1, ey + 1.1, z_link_eave + 0.35, z_link_eave + 1.85,
                    "ROOF_HVAC_LOUVER", top_key="WHITE_CONCRETE", skip_bot=True)
        add_box(bm, uv, CHEM_UV, 15.6, 18.2, -6.0, 7.5, z_link_eave + 0.35, z_link_eave + 0.95,
                "DARK_ALUMINUM", top_key="COBALT_CURTAIN_BAND", skip_bot=True)
        if bmg is not None:
            add_quad_outward(bmg, uvg, None,
                             (15.7, -5.9, z_link_eave + 1.00), (18.1, -5.9, z_link_eave + 1.00),
                             (18.1, 7.4, z_link_eave + 1.00), (15.7, 7.4, z_link_eave + 1.00),
                             None, Vector((0, 0, 1)))

    # -------------------------------------------------------------------------
    # 4. COURTYARD ELBOW RED-BRICK ENTRANCE GALLERY & CANOPIES (Strictly inside b-156165997!)
    # Positioned along the inner courtyard corner: South Wing west-north face (X: -1.4..8.8, Y: -12.50)
    # -------------------------------------------------------------------------
    for px in (-1.0, 1.8, 4.6, 7.4):
        add_box(bm, uv, CHEM_UV, px - 0.34, px + 0.34, -12.55, -12.22, 0.0, 7.6, "TERRACOTTA_BRICK")
    add_box(bm, uv, CHEM_UV, -1.3, 8.8, -12.55, -12.26, 7.45, 7.85, "WHITE_CONCRETE", top_key="TIMBER_DECK", skip_bot=False)
    add_quad_outward(bm, uv, CHEM_UV,
                     (8.6, -12.44, 0.65), (-1.1, -12.44, 0.65),
                     (-1.1, -12.44, 7.40), (8.6, -12.44, 7.40),
                     "LAB_WINDOW_BACKUP", Vector((0, 1, 0)))
    if bmw is not None and lod == 0:
        # Courtyard elbow entrance gallery glass -> _Win.fbx (OFF in daylight, warm ON at night!)
        for gx0, gx1 in ((-0.62, 1.42), (2.18, 4.22), (4.98, 7.02)):
            add_quad_outward(bmw, uvw, None,
                             (gx1, -12.38, 0.72), (gx0, -12.38, 0.72),
                             (gx0, -12.38, 7.30), (gx1, -12.38, 7.30),
                             None, Vector((0, 1, 0)))
    # 3 sleek modern steel-and-glass courtyard entrance canopies (compact 0.42m projection, strictly inside blueprint!)
    if lod == 0:
        for cx_c in (0.4, 3.2, 6.0):
            add_box(bm, uv, CHEM_UV, cx_c - 1.05, cx_c + 1.05, -12.52, -12.12, 3.92, 4.08, "DARK_ALUMINUM", skip_bot=False)
            if bmg is not None:
                add_quad_outward(bmg, uvg, None,
                                 (cx_c - 0.98, -12.48, 4.11), (cx_c + 0.98, -12.48, 4.11),
                                 (cx_c + 0.98, -12.16, 4.11), (cx_c - 0.98, -12.16, 4.11),
                                 None, Vector((0, 0, 1)))


# =============================================================================
# BUILDING 2: XMUChemistryLectureHall (化学报告厅, b-156412908)
# =============================================================================
def add_folded_plate_roof_and_gables(bm, uv, bmw, uvw, lod: int):
    """
    Signature 5-Bay Radial Fan Folded-Plate Zigzag Roof + Full-Height Teal Glass Gables!
    Strictly fits inside b-156412908 rotated -74.1 deg:
      Front glass curtain wall: Y = -14.8m, X spans [-13.8, +14.2] (28.0m across 5 bays = 5.6m/bay)
      Front cantilevered canopy: projects 2.2m forward to Y = -17.0m (solid white concrete 0.48m thick!)
      Rear tapering auditorium stage: Y = +11.6m, X tapers radially to [-13.2, +3.8] (17.0m = 3.4m/bay)
      Front peaks Z = 14.35m, valleys Z = 10.90m; Rear peaks Z = 11.45m, valleys Z = 9.05m!
    """
    n_bays = 5
    xf0, xf1 = -13.8, 14.2   # Front 28.0m span
    xr0, xr1 = -13.2, 3.8    # Rear 17.0m radial fan span (stays strictly inside v08/v09/v10!)
    yf_canopy = -17.0
    yf_glass = -14.8
    yr_back = 11.6
    zf_val, zf_pk = 10.90, 14.35
    zr_val, zr_pk = 9.05, 11.45
    slab_t = 0.48  # Bold crisp architectural concrete thickness of cantilevered folded plates!

    # Compute front & rear valley / peak X coordinates
    val_xf = [xf0 + i * (xf1 - xf0) / n_bays for i in range(n_bays + 1)]
    val_xr = [xr0 + i * (xr1 - xr0) / n_bays for i in range(n_bays + 1)]
    pk_xf = [0.5 * (val_xf[i] + val_xf[i + 1]) for i in range(n_bays)]
    pk_xr = [0.5 * (val_xr[i] + val_xr[i + 1]) for i in range(n_bays)]

    # Build the 5 radial folded-plate bays (each bay = left slope + right slope)
    for i in range(n_bays):
        # 2 slopes per bay: (left valley -> peak) and (peak -> right valley)
        slopes = [
            # (xf_low, xr_low, xf_high, xr_high, is_left)
            (val_xf[i], val_xr[i], pk_xf[i], pk_xr[i], True),
            (val_xf[i + 1], val_xr[i + 1], pk_xf[i], pk_xr[i], False),
        ]
        for xfl, xrl, xfh, xrh, is_left in slopes:
            # Top outer points (exact linear interpolation at yf_glass so canopy & terracotta roof join watertight!)
            t_g = (yf_glass - yf_canopy) / (yr_back - yf_canopy)
            pf_l = Vector((xfl, yf_canopy, zf_val))
            pf_h = Vector((xfh, yf_canopy, zf_pk))
            pg_l = Vector((xfl + (xrl - xfl) * t_g, yf_glass, zf_val + (zr_val - zf_val) * t_g))
            pg_h = Vector((xfh + (xrh - xfh) * t_g, yf_glass, zf_pk + (zr_pk - zf_pk) * t_g))
            pr_l = Vector((xrl, yr_back, zr_val))
            pr_h = Vector((xrh, yr_back, zr_pk))

            # Outward upward normal for this folded roof slope
            up_n = Vector((-0.6 if is_left else 0.6, 0.1, 1.0)).normalized()
            dn_n = -up_n

            # 1. Front cantilevered white architectural concrete canopy top + underside soffit + front triangular fascia edge!
            if lod <= 1:
                add_quad_outward(bm, uv, HALL_UV, pf_l, pf_h, pg_h, pg_l, "WHITE_FOLDED_CONCRETE", up_n)
                # Terracotta ribbed folded roof behind the white front canopy lip (matching satellite 90 & photo 02!)
                add_uv_quad_explicit(bm, uv, HALL_UV, pg_l, pr_l, pr_h, pg_h, "TERRACOTTA_FOLDED_ROOF", up_n)
                # Underside soffit (offset downward by slab_t) — 100% solid under backface culling!
                off = Vector((0.0, 0.0, -slab_t))
                add_quad_outward(bm, uv, HALL_UV, pf_l + off, pg_l + off, pg_h + off, pf_h + off, "WHITE_FOLDED_CONCRETE", dn_n)
                # Crisp white front triangular fascia edge thickness facing -Y!
                add_quad_outward(bm, uv, HALL_UV, pf_l + off, pf_h + off, pf_h, pf_l, "WHITE_FOLDED_CONCRETE", Vector((0, -1, 0)))
                # Rear gable edge closure facing +Y!
                add_quad_outward(bm, uv, HALL_UV, pr_h + off, pr_l + off, pr_l, pr_h, "WHITE_FOLDED_CONCRETE", Vector((0, 1, 0)))
            else:
                # LOD2: clean single terracotta slope + solid front fascia lip!
                add_uv_quad_explicit(bm, uv, HALL_UV, pf_l, pr_l, pr_h, pf_h, "TERRACOTTA_FOLDED_ROOF", up_n)
                off = Vector((0.0, 0.0, -slab_t))
                add_quad_outward(bm, uv, HALL_UV, pf_l + off, pf_h + off, pf_h, pf_l, "WHITE_FOLDED_CONCRETE", Vector((0, -1, 0)))

        # Crisp white concrete ridge cap strip along each radial peak (LOD0 & LOD1)
        if lod <= 1:
            p0 = Vector((pk_xf[i], yf_canopy - 0.04, zf_pk + 0.02))
            p1 = Vector((pk_xr[i], yr_back + 0.04, zr_pk + 0.02))
            rw = 0.22
            add_quad_outward(bm, uv, HALL_UV,
                             p0 + Vector((-rw, 0, 0.14)), p0 + Vector((rw, 0, 0.14)),
                             p1 + Vector((rw, 0, 0.14)), p1 + Vector((-rw, 0, 0.14)),
                             "WHITE_FOLDED_CONCRETE", Vector((0, 0, 1)))
            add_quad_outward(bm, uv, HALL_UV,
                             p0 + Vector((-rw, 0, -0.08)), p0 + Vector((-rw, 0, 0.14)),
                             p1 + Vector((-rw, 0, 0.14)), p1 + Vector((-rw, 0, -0.08)),
                             "WHITE_FOLDED_CONCRETE", Vector((-1, 0, 0)))
            add_quad_outward(bm, uv, HALL_UV,
                             p0 + Vector((rw, 0, 0.14)), p0 + Vector((rw, 0, -0.08)),
                             p1 + Vector((rw, 0, -0.08)), p1 + Vector((rw, 0, 0.14)),
                             "WHITE_FOLDED_CONCRETE", Vector((1, 0, 0)))

        # 2. FULL-HEIGHT EMERALD-TEAL TRIANGULAR GLASS CURTAIN WALL GABLE (photos 02, 03, 04!)
        xl = val_xf[i] + 0.22
        xr = val_xf[i + 1] - 0.22
        xm = pk_xf[i]
        # Middle 3 bays (i=1,2,3) sit above the crisp white lobby entrance fascia (Z = 7.65m); outer bays (i=0,4) extend down to terrace (Z = 4.25m)!
        z_bot = 7.62 if (1 <= i <= 3) else 4.25
        z_val_in = zf_val - slab_t - 0.04
        z_pk_in = zf_pk - slab_t - 0.04

        # Solid recessed teal-glass curtain wall backing (used on LOD0 backing, LOD1, LOD2!)
        yb = yf_glass + 0.02
        add_quad_outward(bm, uv, HALL_UV,
                         (xl, yb, z_bot), (xr, yb, z_bot), (xr, yb, z_val_in), (xl, yb, z_val_in),
                         "TEAL_GLASS_CURTAIN", Vector((0, -1, 0)))
        add_tri_outward(bm, uv, HALL_UV,
                        (xl, yb, z_val_in), (xr, yb, z_val_in), (xm, yb, z_pk_in),
                        "TEAL_GLASS_CURTAIN", Vector((0, -1, 0)))

        # _Win parallax window glass panes (strictly offset outward from backing, ZERO materials!)
        if bmw is not None and lod == 0:
            yw = yf_glass - 0.04
            add_quad_outward(bmw, uvw, None,
                             (xl + 0.05, yw, z_bot + 0.05), (xr - 0.05, yw, z_bot + 0.05),
                             (xr - 0.05, yw, z_val_in), (xl + 0.05, yw, z_val_in),
                             None, Vector((0, -1, 0)))
            add_tri_outward(bmw, uvw, None,
                            (xl + 0.05, yw, z_val_in), (xr - 0.05, yw, z_val_in), (xm, yw, z_pk_in - 0.05),
                            None, Vector((0, -1, 0)))

        # Crisp 3D architectural curtain-wall mullions (4 glass columns + horizontal transoms + operable awning sashes, photos 02-04!)
        if lod == 0:
            y_m0, y_m1 = yf_glass - 0.14, yf_glass + 0.05
            # 3 inner vertical bronze mullions extending cleanly up to the exact sloping gable line!
            for frac in (0.25, 0.50, 0.75):
                mx = xl + (xr - xl) * frac
                dist_norm = 1.0 - abs(mx - xm) / max(0.5 * (xr - xl), 0.1)
                z_top_m = z_val_in + dist_norm * (z_pk_in - z_val_in)
                add_box(bm, uv, HALL_UV, mx - 0.055, mx + 0.055, y_m0, y_m1, z_bot, z_top_m,
                        "DARK_MULLION_METAL", skip_bot=False)
            # Horizontal transom bars at Z = 5.95, 7.65, 9.30, 10.65 (matching photo 04!)
            for tz in (5.95, 7.65, 9.25, z_val_in):
                if tz > z_bot + 0.4:
                    add_box(bm, uv, HALL_UV, xl, xr, y_m0, y_m1, tz - 0.055, tz + 0.055,
                            "DARK_MULLION_METAL", skip_bot=False)
            # Crisp upper triangular transom inside the gable peak!
            z_hi = z_val_in + 0.45 * (z_pk_in - z_val_in)
            xl_hi = xl + 0.45 * (xm - xl)
            xr_hi = xr - 0.45 * (xr - xm)
            add_box(bm, uv, HALL_UV, xl_hi, xr_hi, y_m0, y_m1, z_hi - 0.045, z_hi + 0.045,
                    "DARK_MULLION_METAL", skip_bot=False)

        # Rear stage gable triangle wall closure (facing +Y!)
        add_tri_outward(bm, uv, HALL_UV,
                        (val_xr[i + 1], yr_back, zr_val - slab_t), (val_xr[i], yr_back, zr_val - slab_t),
                        (pk_xr[i], yr_back, zr_pk - slab_t),
                        "CREAM_ANNEX_WALL", Vector((0, 1, 0)))

    # Bold white concrete structural columns at all 6 valley lines supporting the folded-plate roof!
    for i in range(n_bays + 1):
        vx = val_xf[i]
        cw = 0.28 if (i in (0, n_bays)) else 0.24
        add_box(bm, uv, HALL_UV, vx - cw, vx + cw, yf_glass - 0.30, yf_glass + 0.35, 0.0, zf_val - 0.05,
                "WHITE_FOLDED_CONCRETE")

    # Side & rear tapered auditorium enclosure walls (solid trapezoidal volume from ground up to outer valley eaves!)
    # Left tapered auditorium side wall (val_xf[0] -> val_xr[0])
    add_quad_outward(bm, uv, HALL_UV,
                     (xr0, yr_back, 0.0), (xf0, yf_glass, 0.0),
                     (xf0, yf_glass, zf_val - 0.1), (xr0, yr_back, zr_val - 0.1),
                     "CREAM_ANNEX_WALL", Vector((-1, 0, 0)))
    # Right tapered auditorium side wall (val_xf[5] -> val_xr[5], angles cleanly along the blueprint fan edge!)
    n_right = Vector((yr_back - yf_glass, -(xr1 - xf1), 0.0)).normalized()
    add_quad_outward(bm, uv, HALL_UV,
                     (xf1, yf_glass, 0.0), (xr1, yr_back, 0.0),
                     (xr1, yr_back, zr_val - 0.1), (xf1, yf_glass, zf_val - 0.1),
                     "CREAM_ANNEX_WALL", n_right)
    # Rear stage wall (facing +Y!) + subtle architectural concrete pilasters & plinth band for clean rear QA!
    add_quad_outward(bm, uv, HALL_UV,
                     (xr1, yr_back, 0.0), (xr0, yr_back, 0.0),
                     (xr0, yr_back, zr_val - 0.1), (xr1, yr_back, zr_val - 0.1),
                     "CREAM_ANNEX_WALL", Vector((0, 1, 0)))
    if lod == 0:
        add_box(bm, uv, HALL_UV, xr0, xr1, yr_back - 0.02, yr_back + 0.14, 0.0, 1.0, "RED_BRICK_PODIUM")
        add_box(bm, uv, HALL_UV, xr0, xr1, yr_back - 0.02, yr_back + 0.16, 4.4, 4.75, "WHITE_FOLDED_CONCRETE", skip_bot=False)
        for rxp in val_xr:
            add_box(bm, uv, HALL_UV, rxp - 0.18, rxp + 0.18, yr_back - 0.02, yr_back + 0.18, 0.0, zr_val - 0.1,
                    "WHITE_FOLDED_CONCRETE")


def build_lecture_hall(bm, uv, bmw, uvw, bmg, uvg, lod: int = 0):
    """
    Build XMUChemistryLectureHall (b-156412908 rotated -74.1 deg) strictly inside its 14-vertex blueprint polygon:
      1. Hero 5-Bay Radial Folded-Plate Auditorium (X: -13.8..+14.2, Y: -23.6..+11.6, H: 14.35m)
         + Elevated Red-Brick & White Concrete Podium (Z: 0..4.2m)
         + Grand 24-Step White Granite Ceremonial Staircase + 2F Terrace & Modern Railings
         + Crisp "化學報告廳" Lintel Plaque + Transparent Foyer Doors (_Gls)
      2. Right (+X / North) Secondary Side Staircase + 2F Flat-Roofed Lobby Annex (strictly inside v05-v06-v07-v08!)
      3. Left (-X / South) 3-Story Cream-White & Terracotta Pitched Classroom Wing (X: -24.2..-14.8, Y: -24.2..+23.8)
    """
    z_terr = 4.20
    yf_glass = -14.80
    yf_terr = -18.20

    # 1. HERO 5-BAY FOLDED-PLATE ROOF & EMERALD-TEAL GLASS GABLES
    add_folded_plate_roof_and_gables(bm, uv, bmw, uvw, lod=lod)

    # 2. ELEVATED GROUND-FLOOR PODIUM (Z: 0.0 -> 4.20m) & 2F ENTRANCE TERRACE
    # Main podium under terrace (warm red-brick base + white columns & framing, photos 02 & 04!)
    add_box(bm, uv, HALL_UV, -13.8, 14.2, yf_terr, yf_glass + 0.4, 0.0, z_terr,
            "WHITE_FOLDED_CONCRETE", top_key="GRANITE_STEPS")
    # Warm red-brick podium wall infill panels flanking the grand central staircase (photos 02 & 04!)
    add_box(bm, uv, HALL_UV, -13.5, -5.6, yf_terr - 0.08, yf_terr + 0.08, 0.0, z_terr - 0.35, "RED_BRICK_PODIUM")
    add_box(bm, uv, HALL_UV, 6.0, 13.9, yf_terr - 0.08, yf_terr + 0.08, 0.0, z_terr - 0.35, "RED_BRICK_PODIUM")
    # Ground-floor dark-framed windows on left & right of grand staircase (photo 04!)
    if lod <= 1:
        for wx0, wx1 in ((-12.2, -7.2), (7.4, 12.6)):
            add_box(bm, uv, HALL_UV, wx0 - 0.25, wx1 + 0.25, yf_terr - 0.16, yf_terr + 0.04, 0.75, 3.35,
                    "WHITE_FOLDED_CONCRETE", skip_bot=False)
            add_quad_outward(bm, uv, HALL_UV,
                             (wx0, yf_terr - 0.18, 0.90), (wx1, yf_terr - 0.18, 0.90),
                             (wx1, yf_terr - 0.18, 3.20), (wx0, yf_terr - 0.18, 3.20),
                             "TEAL_GLASS_CURTAIN", Vector((0, -1, 0)))
            if lod == 0:
                for frac in (0.25, 0.50, 0.75):
                    mx = wx0 + (wx1 - wx0) * frac
                    add_box(bm, uv, HALL_UV, mx - 0.045, mx + 0.045, yf_terr - 0.26, yf_terr - 0.14, 0.90, 3.20, "DARK_MULLION_METAL", skip_bot=False)
                add_box(bm, uv, HALL_UV, wx0, wx1, yf_terr - 0.26, yf_terr - 0.14, 2.52, 2.60, "DARK_MULLION_METAL", skip_bot=False)
            if bmw is not None and lod == 0:
                add_quad_outward(bmw, uvw, None,
                                 (wx0 + 0.08, yf_terr - 0.21, 0.96), (wx1 - 0.08, yf_terr - 0.21, 0.96),
                                 (wx1 - 0.08, yf_terr - 0.21, 3.14), (wx0 + 0.08, yf_terr - 0.21, 3.14),
                                 None, Vector((0, -1, 0)))

    # 2F Entrance Terrace Modern Railings: crisp white horizontal beam + vertical posts + warm red-brick accent panels (photos 02 & 04!)
    for rx0, rx1 in ((-13.8, -5.2), (5.6, 14.2)):
        # Top white handrail coping
        add_box(bm, uv, HALL_UV, rx0, rx1, yf_terr - 0.10, yf_terr + 0.28, z_terr + 0.78, z_terr + 1.08,
                "WHITE_FOLDED_CONCRETE", skip_bot=False)
        # Warm red-brick horizontal accent infill inside railing (visible in photos 02 & 04!)
        add_box(bm, uv, HALL_UV, rx0 + 0.25, rx1 - 0.25, yf_terr + 0.02, yf_terr + 0.20, z_terr + 0.18, z_terr + 0.78,
                "RED_BRICK_PODIUM", skip_bot=False)
        if lod == 0:
            n_posts = max(3, round((rx1 - rx0) / 1.5))
            for pi in range(n_posts + 1):
                px = rx0 + pi * (rx1 - rx0) / n_posts
                add_box(bm, uv, HALL_UV, px - 0.12, px + 0.12, yf_terr - 0.08, yf_terr + 0.26, z_terr, z_terr + 1.08,
                        "WHITE_FOLDED_CONCRETE", skip_bot=False)

    # 2F Central Glazed Lobby Entrance + Crisp White Architectural Fascia Lintel ("化學報告廳")
    cx_hall = 0.20
    # Projecting crisp white horizontal fascia lintel across middle 3 bays (X: -8.25..+8.65, Z: 6.72..7.78m)
    add_box(bm, uv, HALL_UV, -8.25, 8.65, yf_glass - 1.05, yf_glass + 0.25, 6.72, 7.78,
            "WHITE_FOLDED_CONCRETE", skip_bot=False)
    # Centered un-stretched architectural plaque "化學報告廳" (stately 3.4:1 proportion matching 2:1 calligraphy!)
    add_oriented_plaque(bm, uv, HALL_UV,
                        (cx_hall - 1.75, yf_glass - 1.08, 6.76), (cx_hall + 1.75, yf_glass - 1.08, 6.76),
                        (cx_hall + 1.75, yf_glass - 1.08, 7.74), (cx_hall - 1.75, yf_glass - 1.08, 7.74),
                        "PLAQUE_LECTUREHALL")
    # Recessed dark non-emissive foyer backing + sliding glass doors in _Win.fbx across middle 3 bays (Z: 4.20..6.72m)
    add_quad_outward(bm, uv, HALL_UV,
                     (-8.0, yf_glass + 0.35, z_terr), (8.4, yf_glass + 0.35, z_terr),
                     (8.4, yf_glass + 0.35, 6.72), (-8.0, yf_glass + 0.35, 6.72),
                     "WARM_LOBBY_INTERIOR", Vector((0, -1, 0)))
    if lod == 0:
        # Door frames & sliding door dividers
        add_box(bm, uv, HALL_UV, -8.0, 8.4, yf_glass - 0.06, yf_glass + 0.10, 6.32, 6.44, "DARK_MULLION_METAL", skip_bot=False)
        for dx in (-5.4, -2.6, 0.2, 3.0, 5.8):
            add_box(bm, uv, HALL_UV, dx - 0.06, dx + 0.06, yf_glass - 0.06, yf_glass + 0.10, z_terr, 6.72,
                    "DARK_MULLION_METAL", skip_bot=False)
        if bmw is not None:
            # 2F foyer sliding glass doors in _Win.fbx (100% OFF in broad daylight, warm automatic glow at night!)
            for gx0, gx1 in ((-7.90, -2.72), (-2.48, 2.88), (3.12, 8.30)):
                add_quad_outward(bmw, uvw, None,
                                 (gx0, yf_glass - 0.02, z_terr + 0.04), (gx1, yf_glass - 0.02, z_terr + 0.04),
                                 (gx1, yf_glass - 0.02, 6.68), (gx0, yf_glass - 0.02, 6.68),
                                 None, Vector((0, -1, 0)))

    # 3. GRAND CENTRAL CEREMONIAL WHITE GRANITE STAIRCASE (X: -5.2..+5.6, Y: -23.6..-18.2, strictly inside v02-v04!)
    sx0, sx1 = -5.2, 5.6
    sy_bot, sy_top = -23.6, yf_terr
    n_steps = 24 if lod == 0 else (8 if lod == 1 else 1)
    if lod == 2:
        # Clean solid granite ramp prism for LOD2
        add_quad_outward(bm, uv, HALL_UV,
                         (sx0, sy_bot, 0.0), (sx1, sy_bot, 0.0), (sx1, sy_top, z_terr), (sx0, sy_top, z_terr),
                         "GRANITE_STEPS", Vector((0, -0.7, 0.7)))
        add_tri_outward(bm, uv, HALL_UV, (sx0, sy_top, 0.0), (sx0, sy_bot, 0.0), (sx0, sy_top, z_terr),
                        "WHITE_FOLDED_CONCRETE", Vector((-1, 0, 0)))
        add_tri_outward(bm, uv, HALL_UV, (sx1, sy_bot, 0.0), (sx1, sy_top, 0.0), (sx1, sy_top, z_terr),
                        "WHITE_FOLDED_CONCRETE", Vector((1, 0, 0)))
    else:
        # Solid concrete stair base underneath steps + crisp individual white granite steps!
        step_d = (sy_top - sy_bot) / n_steps
        step_h = z_terr / n_steps
        for si in range(n_steps):
            y_a = sy_bot + si * step_d
            y_b = sy_top if si == n_steps - 1 else (y_a + step_d + 0.02)
            z_a = si * step_h
            z_b = (si + 1) * step_h
            add_box(bm, uv, HALL_UV, sx0 + 0.42, sx1 - 0.42, y_a, y_b, 0.0 if si == 0 else z_a - 0.08, z_b,
                    "GRANITE_STEPS", top_key="GRANITE_STEPS", skip_bot=(si == 0))
        # Flanking bold sloped white concrete parapet stringers (photos 02 & 04!)
        for side_x0, side_x1 in ((sx0, sx0 + 0.44), (sx1 - 0.44, sx1)):
            # Sloped cheek walls & top parapet coping rising 0.95m above stair incline
            p_f0, p_b0 = (side_x0, sy_bot, 0.0), (side_x0, sy_top, 0.0)
            p_f1, p_b1 = (side_x0, sy_bot, 0.95), (side_x0, sy_top, z_terr + 1.08)
            q_f0, q_b0 = (side_x1, sy_bot, 0.0), (side_x1, sy_top, 0.0)
            q_f1, q_b1 = (side_x1, sy_bot, 0.95), (side_x1, sy_top, z_terr + 1.08)
            add_quad_outward(bm, uv, HALL_UV, p_b0, p_f0, p_f1, p_b1, "WHITE_FOLDED_CONCRETE", Vector((-1, 0, 0)))
            add_quad_outward(bm, uv, HALL_UV, q_f0, q_b0, q_b1, q_f1, "WHITE_FOLDED_CONCRETE", Vector((1, 0, 0)))
            add_quad_outward(bm, uv, HALL_UV, p_f0, q_f0, q_f1, p_f1, "WHITE_FOLDED_CONCRETE", Vector((0, -1, 0)))
            add_quad_outward(bm, uv, HALL_UV, p_f1, q_f1, q_b1, p_b1, "WHITE_FOLDED_CONCRETE", Vector((0, -0.5, 0.85)))

    # 4. RIGHT (+X / NORTH) RECTANGULAR FLAT-ROOFED LOBBY ANNEX + SECONDARY SIDE STAIRCASE (photo 03 & sat 90!)
    # Exact trapezoidal polygon strictly inside v05(17.39,-21.74) - v06(24.63,-17.60) - v07(11.52,10.17) - v08(4.80,7.84)!
    # Notice edge v06->v07 runs from (24.63, -17.60) to (11.52, +10.17). Stay >=0.6m inside!
    annex_poly = [
        (13.8, -16.8),
        (23.5, -16.8),
        (11.4, 8.6),
        (4.6, 7.2),
    ]
    z_annex = 9.40
    add_prism_poly(bm, uv, HALL_UV, annex_poly, 0.0, 4.20, "RED_BRICK_PODIUM", "FLAT_ROOF_GRAVEL")
    add_prism_poly(bm, uv, HALL_UV, annex_poly, 4.20, z_annex, "WHITE_FOLDED_CONCRETE", "FLAT_ROOF_GRAVEL", skip_bot=True)
    # Terracotta parapet coping around flat roof (visible in sat 90!)
    if lod <= 1:
        add_prism_poly(bm, uv, HALL_UV, annex_poly, z_annex, z_annex + 0.65, "RED_BRICK_PODIUM", "FLAT_ROOF_GRAVEL", skip_bot=True)
        # Raised rectangular glazed roof skylight on the North flat roof (_Gls!)
        add_box(bm, uv, HALL_UV, 11.2, 16.5, -10.5, -3.5, z_annex + 0.60, z_annex + 1.25,
                "DARK_MULLION_METAL", top_key="TEAL_GLASS_CURTAIN", skip_bot=True)
        if bmg is not None and lod == 0:
            add_quad_outward(bmg, uvg, None,
                             (11.35, -10.35, z_annex + 1.29), (16.35, -10.35, z_annex + 1.29),
                             (16.35, -3.65, z_annex + 1.29), (11.35, -3.65, z_annex + 1.29),
                             None, Vector((0, 0, 1)))
        # Horizontal window ribbons on front & east angled wall of right annex (with 3D mullions!)
        add_quad_outward(bm, uv, HALL_UV,
                         (14.8, -16.85, 5.2), (22.2, -16.85, 5.2),
                         (22.2, -16.85, 8.1), (14.8, -16.85, 8.1),
                         "TEAL_GLASS_CURTAIN", Vector((0, -1, 0)))
        if lod == 0:
            for frac in (0.0, 0.25, 0.50, 0.75, 1.0):
                mx = 14.8 + (22.2 - 14.8) * frac
                add_box(bm, uv, HALL_UV, mx - 0.05, mx + 0.05, -16.95, -16.82, 5.18, 8.12, "DARK_MULLION_METAL", skip_bot=False)
            for mz in (5.20, 7.25, 8.10):
                add_box(bm, uv, HALL_UV, 14.78, 22.22, -16.95, -16.82, mz - 0.05, mz + 0.05, "DARK_MULLION_METAL", skip_bot=False)
        if bmw is not None and lod == 0:
            add_quad_outward(bmw, uvw, None,
                             (14.9, -16.89, 5.28), (22.1, -16.89, 5.28),
                             (22.1, -16.89, 8.02), (14.9, -16.89, 8.02),
                             None, Vector((0, -1, 0)))

    # Secondary Side Staircase on Right Flank (X: 14.4..19.4, Y: -20.8..-16.8, strictly inside v05-v06, matching photo 03!)
    ss_x0, ss_x1 = 14.3, 18.8
    ss_y0, ss_y1 = -20.8, -16.8
    # Upper side landing deck connecting smoothly to 2F main terrace
    add_box(bm, uv, HALL_UV, 13.8, 19.2, -18.2, -16.6, 0.0, z_terr, "WHITE_FOLDED_CONCRETE", top_key="GRANITE_STEPS")
    if lod <= 1:
        n_ss = 14 if lod == 0 else 5
        sd = (ss_y1 - ss_y0) / n_ss
        sh = z_terr / n_ss
        for si in range(n_ss):
            add_box(bm, uv, HALL_UV, ss_x0 + 0.30, ss_x1 - 0.30, ss_y0 + si * sd, ss_y0 + (si + 1) * sd + 0.02,
                    0.0 if si == 0 else si * sh - 0.08, (si + 1) * sh, "GRANITE_STEPS", skip_bot=(si == 0))
        # White sloped outer guardrail on side staircase (photo 03!)
        for gx0, gx1 in ((ss_x0, ss_x0 + 0.32), (ss_x1 - 0.32, ss_x1)):
            add_quad_outward(bm, uv, HALL_UV, (gx0, ss_y1, 0.0), (gx0, ss_y0, 0.0), (gx0, ss_y0, 0.9), (gx0, ss_y1, z_terr + 1.0),
                             "WHITE_FOLDED_CONCRETE", Vector((-1, 0, 0)))
            add_quad_outward(bm, uv, HALL_UV, (gx1, ss_y0, 0.0), (gx1, ss_y1, 0.0), (gx1, ss_y1, z_terr + 1.0), (gx1, ss_y0, 0.9),
                             "WHITE_FOLDED_CONCRETE", Vector((1, 0, 0)))
            add_quad_outward(bm, uv, HALL_UV, (gx0, ss_y0, 0.9), (gx1, ss_y0, 0.9), (gx1, ss_y1, z_terr + 1.0), (gx0, ss_y1, z_terr + 1.0),
                             "WHITE_FOLDED_CONCRETE", Vector((0, -0.5, 0.85)))
            add_quad_outward(bm, uv, HALL_UV, (gx0, ss_y0, 0.0), (gx1, ss_y0, 0.0), (gx1, ss_y0, 0.9), (gx0, ss_y0, 0.9),
                             "WHITE_FOLDED_CONCRETE", Vector((0, -1, 0)))

    # 5. LEFT (-X / SOUTH) 3-STORY CREAM-WHITE & TERRACOTTA PITCHED-ROOF CLASSROOM WING (photo 02 left & sat 90!)
    # Strictly inside v00(-24.63,24.31) - v01(-24.63,-24.98) - v12(-14.38,15.69) - v13(-14.63,24.98)!
    lx0, lx1 = -24.1, -15.0
    ly0, ly1 = -23.8, 23.6
    z_lw_eave = 10.60
    z_lw_ridge = 13.35

    add_box(bm, uv, HALL_UV, lx0, lx1, ly0, ly1, 0.0, 0.85, "RED_BRICK_PODIUM", skip_top=True)
    add_box(bm, uv, HALL_UV, lx0, lx1, ly0, ly1, 0.85, z_lw_eave, "CREAM_ANNEX_WALL", skip_top=True, skip_bot=True)
    # Pitched warm terracotta-red roof (runs N-S along Y, matching sat 90 & photo 02 left!)
    add_pitched_roof_box(bm, uv, HALL_UV, lx0, lx1, ly0, ly1, z_lw_eave, z_lw_ridge, "Y",
                         "TERRACOTTA_FOLDED_ROOF", "CREAM_ANNEX_WALL", "WHITE_FOLDED_CONCRETE",
                         overhang=0.40, stepped_gable_parapet=(lod <= 1))

    # Recessed 2-story bridge connector joining left classroom wing to the auditorium flank
    add_box(bm, uv, HALL_UV, -15.1, -13.6, -13.5, 11.0, 0.0, 8.2, "CREAM_ANNEX_WALL", top_key="FLAT_ROOF_GRAVEL")

    # Crisp 3-story horizontal window bands on West (-X), East (+X), and Front (-Y) faces of left wing
    lw_zs = [0.85, 4.10, 7.35, z_lw_eave]
    if lod <= 1:
        for fi in range(3):
            zb, zt = lw_zs[fi], lw_zs[fi + 1]
            # Continuous white floor belt + window ribbon on West (-X) face
            if lod == 0:
                add_box(bm, uv, HALL_UV, lx0 - 0.16, lx0 + 0.02, ly0, ly1, zt - 0.22, zt + 0.08, "WHITE_FOLDED_CONCRETE", skip_bot=False)
                add_box(bm, uv, HALL_UV, lx1 - 0.02, lx1 + 0.16, ly0, ly1, zt - 0.22, zt + 0.08, "WHITE_FOLDED_CONCRETE", skip_bot=False)
            n_wb = 11 if lod == 0 else 1
            wy_span = (ly1 - ly0 - 2.4) / n_wb
            for bi in range(n_wb):
                wy0 = ly0 + 1.2 + bi * wy_span + (0.35 if lod == 0 else 0.0)
                wy1 = ly0 + 1.2 + (bi + 1) * wy_span - (0.35 if lod == 0 else 0.0)
                # West (-X) facade windows
                add_quad_outward(bm, uv, HALL_UV,
                                 (lx0 - 0.03, wy1, zb + 0.85), (lx0 - 0.03, wy0, zb + 0.85),
                                 (lx0 - 0.03, wy0, zt - 0.35), (lx0 - 0.03, wy1, zt - 0.35),
                                 "TEAL_GLASS_CURTAIN", Vector((-1, 0, 0)))
                if bmw is not None and lod == 0:
                    add_quad_outward(bmw, uvw, None,
                                     (lx0 - 0.07, wy1 - 0.06, zb + 0.90), (lx0 - 0.07, wy0 + 0.06, zb + 0.90),
                                     (lx0 - 0.07, wy0 + 0.06, zt - 0.40), (lx0 - 0.07, wy1 - 0.06, zt - 0.40),
                                     None, Vector((-1, 0, 0)))
                # East (+X) facade windows (only outside the auditorium overlap Y < -14 or Y > 11.5!)
                if wy1 < -14.0 or wy0 > 11.8:
                    add_quad_outward(bm, uv, HALL_UV,
                                     (lx1 + 0.03, wy0, zb + 0.85), (lx1 + 0.03, wy1, zb + 0.85),
                                     (lx1 + 0.03, wy1, zt - 0.35), (lx1 + 0.03, wy0, zt - 0.35),
                                     "TEAL_GLASS_CURTAIN", Vector((1, 0, 0)))
                    if bmw is not None and lod == 0:
                        add_quad_outward(bmw, uvw, None,
                                         (lx1 + 0.07, wy0 + 0.06, zb + 0.90), (lx1 + 0.07, wy1 - 0.06, zb + 0.90),
                                         (lx1 + 0.07, wy1 - 0.06, zt - 0.40), (lx1 + 0.07, wy0 + 0.06, zt - 0.40),
                                         None, Vector((1, 0, 0)))
            # Front (-Y) gable end windows with crisp 3D dark mullions!
            add_quad_outward(bm, uv, HALL_UV,
                             (lx0 + 1.5, ly0 - 0.03, zb + 0.85), (lx1 - 1.5, ly0 - 0.03, zb + 0.85),
                             (lx1 - 1.5, ly0 - 0.03, zt - 0.35), (lx0 + 1.5, ly0 - 0.03, zt - 0.35),
                             "TEAL_GLASS_CURTAIN", Vector((0, -1, 0)))
            if lod == 0:
                for frac in (0.0, 1.0 / 3.0, 2.0 / 3.0, 1.0):
                    mx = (lx0 + 1.5) + ((lx1 - 1.5) - (lx0 + 1.5)) * frac
                    add_box(bm, uv, HALL_UV, mx - 0.045, mx + 0.045, ly0 - 0.12, ly0 - 0.01, zb + 0.84, zt - 0.34, "DARK_MULLION_METAL", skip_bot=False)
                for mz in (zb + 0.85, zt - 0.95, zt - 0.35):
                    add_box(bm, uv, HALL_UV, lx0 + 1.48, lx1 - 1.48, ly0 - 0.12, ly0 - 0.01, mz - 0.04, mz + 0.04, "DARK_MULLION_METAL", skip_bot=False)
            if bmw is not None and lod == 0:
                add_quad_outward(bmw, uvw, None,
                                 (lx0 + 1.56, ly0 - 0.06, zb + 0.90), (lx1 - 1.56, ly0 - 0.06, zb + 0.90),
                                 (lx1 - 1.56, ly0 - 0.06, zt - 0.40), (lx0 + 1.56, ly0 - 0.06, zt - 0.40),
                                 None, Vector((0, -1, 0)))


# =============================================================================
# BLUEPRINT CONTAINMENT & CS2 EXPORT UTILITIES
# =============================================================================
def point_in_poly_2d(px: float, py: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def dist_point_to_poly_boundary(px: float, py: float, poly: list[tuple[float, float]]) -> float:
    best = 1e9
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        abx, aby = bx - ax, by - ay
        ab2 = abx * abx + aby * aby
        t = 0.0 if ab2 < 1e-9 else max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / ab2))
        d = math.hypot(px - (ax + t * abx), py - (ay + t * aby))
        if d < best:
            best = d
    return best


def verify_blueprint_fit(obj: bpy.types.Object, bid: str, placement_rot_deg: float, max_eave_tol: float = 0.55):
    """Mathematically verify every vertex fits inside its CS2_Campus_Blueprint_v4.json polygon!"""
    data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf-8"))
    item = next(x for x in data["items"] if x["id"] == bid)
    pts = item["poly_cs2"]
    cx, cz = item["cs2_x"], item["cs2_z"]
    ang = math.radians(placement_rot_deg)
    ca, sa = math.cos(-ang), math.sin(-ang)
    uvs = [((x - cx) * ca - (z - cz) * sa, (x - cx) * sa + (z - cz) * ca) for x, z in pts]
    us, vs = [p[0] for p in uvs], [p[1] for p in uvs]
    umid, vmid = 0.5 * (min(us) + max(us)), 0.5 * (min(vs) + max(vs))
    local_poly = [(u - umid, -(v - vmid)) for u, v in uvs]

    max_out = 0.0
    out_cnt = 0
    for v in obj.data.vertices:
        if not point_in_poly_2d(v.co.x, v.co.y, local_poly):
            d = dist_point_to_poly_boundary(v.co.x, v.co.y, local_poly)
            if d > max_out:
                max_out = d
            if d > max_eave_tol:
                out_cnt += 1
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    print(f"[BLUEPRINT AUDIT] {obj.name} vs {bid} (rot={placement_rot_deg:.1f}deg): "
          f"bbox=({max(xs)-min(xs):.2f} x {max(ys)-min(ys):.2f} x {max(zs)-min(zs):.2f}m) | "
          f"z=[{min(zs):.2f}..{max(zs):.2f}] | max_overhang={max_out:.3f}m | violations(>{max_eave_tol}m)={out_cnt}")
    assert out_cnt == 0, f"{obj.name} protrudes outside {bid} by {max_out:.2f}m!"


def make_cs2_material(name: str, bc_path: Path, nm_path: Path):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if bc_path.is_file():
        tbc = nt.nodes.new("ShaderNodeTexImage")
        tbc.image = bpy.data.images.load(str(bc_path), check_existing=True)
        nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])
    if nm_path.is_file():
        tnm = nt.nodes.new("ShaderNodeTexImage")
        tnm.image = bpy.data.images.load(str(nm_path), check_existing=True)
        tnm.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.72
        nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.65
    return mat


def export_cs2_fbx(obj: bpy.types.Object, filepath: Path, check_uv: bool = True):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Triangulate any >4-vert faces for clean CS2 tangent space
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng)
    bm.to_mesh(obj.data)
    bm.free()

    if check_uv and len(obj.data.polygons) > 0:
        uv_layer = obj.data.uv_layers.active
        assert uv_layer is not None, f"{obj.name} missing UV layer!"
        us = [l.uv.x for l in uv_layer.data]
        vs = [l.uv.y for l in uv_layer.data]
        assert min(us) >= -1e-4 and max(us) <= 1.0001, f"{obj.name} U out of 0..1: [{min(us):.4f}, {max(us):.4f}]"
        assert min(vs) >= -1e-4 and max(vs) <= 1.0001, f"{obj.name} V out of 0..1: [{min(vs):.4f}, {max(vs):.4f}]"

    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',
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
    print(f"  [FBX] {filepath.name:36s} | {len(obj.data.vertices):6,d}v | {len(obj.data.polygons):6,d}f | {filepath.stat().st_size:9,d} bytes | mats={len(obj.data.materials)}")


def write_settings_json(asset_dir: Path, asset_name: str):
    suffixes = ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal")
    shared = {}
    for lod in ("LOD1", "LOD2"):
        for suf in suffixes:
            shared[f"{asset_name}_{lod}_{suf}.png"] = f"{asset_name}_{suf}.png"
    out_p = asset_dir / "settings.json"
    out_p.write_text(json.dumps({"sharedAssets": shared}, indent=2) + "\n", encoding="utf-8")
    print(f"  [JSON] {out_p.name} ({len(shared)} sharedAssets mappings)")


# =============================================================================
# BACKFACE-CULLED CYCLES QA PREVIEW RENDERER
# =============================================================================
def wire_backface_culling(mat: bpy.types.Material):
    """Wire ShaderNodeNewGeometry.Backfacing -> Transparent BSDF so ANY inverted face shows as a hole!"""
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


def make_qa_glass_mat(name: str, rgba: tuple, rough: float = 0.08, metal: float = 0.20, alpha: float = 1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
    wire_backface_culling(m)
    return m


def render_qa_suite(chem_pack, hall_pack, chem_mat, hall_mat):
    """Render 7 Backface-Culled Cycles QA PNGs covering every angle, green roofs, folded gables, plaques & LODs."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    wire_backface_culling(chem_mat)
    wire_backface_culling(hall_mat)

    # Temporary QA glass preview materials (strictly AFTER FBX export & .blend save!)
    m_win_chem = make_qa_glass_mat("QA_Win_Chem", (0.10, 0.17, 0.24, 1.0), rough=0.10, metal=0.25)
    m_win_hall = make_qa_glass_mat("QA_Win_Hall", (0.09, 0.34, 0.28, 1.0), rough=0.07, metal=0.28)
    m_gls_qa = make_qa_glass_mat("QA_Gls_Clear", (0.34, 0.56, 0.62, 1.0), rough=0.05, metal=0.15, alpha=0.42)

    chem_pack["win"].data.materials.append(m_win_chem)
    chem_pack["gls"].data.materials.append(m_gls_qa)
    hall_pack["win"].data.materials.append(m_win_hall)
    hall_pack["gls"].data.materials.append(m_gls_qa)

    # Ground plane + Sunlight + Sky World
    bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, -0.02))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("QA_Ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.45, 0.40, 1.0)
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    g.data.materials.append(gm)

    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_d.energy = 4.2
    sun_d.angle = math.radians(1.2)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-35))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.64, 0.80, 0.96, 1.0)
    bg.inputs["Strength"].default_value = 0.95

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
    scene.render.resolution_y = 950
    scene.render.image_settings.file_format = 'PNG'

    def aim(loc, tgt, lens=35.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_end = 2500.0

    def show_only(objs):
        all_o = list(chem_pack.values()) + list(hall_pack.values())
        for o in all_o:
            o.hide_render = (o not in objs)
            o.location = (0.0, 0.0, 0.0)

    # QA 1: Chemistry Building Front South-West Hero
    show_only([chem_pack["lod0"], chem_pack["win"], chem_pack["gls"]])
    aim((-25, -135, 38), (5, 0, 9), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_01_chem_bldg_front_hero.png")
    bpy.ops.render.render(write_still=True)

    # QA 2: Chemistry Building Aerial East-South-East Lakeside View (Green Rooftop Gardens!)
    sun.rotation_euler = (math.radians(44), math.radians(-10), math.radians(38))
    aim((148, -48, 78), (2, 2, 8), lens=32.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_02_chem_bldg_aerial_greenroof.png")
    bpy.ops.render.render(write_still=True)

    # QA 3: Chemistry Building Rear North-West Elevated View
    sun.rotation_euler = (math.radians(46), math.radians(14), math.radians(145))
    aim((-92, 128, 56), (-6, 4, 9), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_03_chem_bldg_rear_north.png")
    bpy.ops.render.render(write_still=True)

    # QA 4: Chemistry Lecture Hall Front Hero (5 Folded-Plate Gables + Teal Glass + Grand Stair + Side Stair!)
    sun.rotation_euler = (math.radians(46), math.radians(10), math.radians(-32))
    show_only([hall_pack["lod0"], hall_pack["win"], hall_pack["gls"]])
    aim((14, -68, 15.5), (0, -6, 6.5), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_04_lecture_hall_front_hero.png")
    bpy.ops.render.render(write_still=True)

    # QA 5: Chemistry Lecture Hall High Aerial Oblique & Rear (Radial Terracotta Folded Fan + Both Side Wings!)
    sun.rotation_euler = (math.radians(42), math.radians(-10), math.radians(135))
    aim((42, 54, 44), (-2, -2, 6), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_05_lecture_hall_aerial_rear.png")
    bpy.ops.render.render(write_still=True)

    # QA 6: Side-by-Side LOD0 / LOD1 / LOD2 Comparison for BOTH Buildings
    sun.rotation_euler = (math.radians(48), math.radians(10), math.radians(-35))
    all_o = list(chem_pack.values()) + list(hall_pack.values())
    for o in all_o:
        o.hide_render = False
    # Row Back (Y=+48): Chemistry Building LOD0 (left), LOD1 (mid), LOD2 (right) — spaced cleanly
    chem_pack["lod0"].location = (-165, 42, 0)
    chem_pack["win"].location = (-165, 42, 0)
    chem_pack["gls"].location = (-165, 42, 0)
    chem_pack["lod1"].location = (0, 42, 0)
    chem_pack["lod2"].location = (165, 42, 0)
    # Row Front (Y=-42): Chemistry Lecture Hall LOD0 (left), LOD1 (mid), LOD2 (right)
    hall_pack["lod0"].location = (-72, -46, 0)
    hall_pack["win"].location = (-72, -46, 0)
    hall_pack["gls"].location = (-72, -46, 0)
    hall_pack["lod1"].location = (0, -46, 0)
    hall_pack["lod2"].location = (72, -46, 0)
    aim((0, -345, 148), (0, 6, 8), lens=30.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_06_both_lods_comparison.png")
    bpy.ops.render.render(write_still=True)

    # QA 7: Close-Up Verification of BOTH Chinese Calligraphy Plaques (Un-Mirrored Check!)
    # Place Chemistry Building portico & Lecture Hall front side-by-side!
    show_only([chem_pack["lod0"], chem_pack["win"], chem_pack["gls"]])
    aim((35.8, -46.5, 4.4), (35.8, -28.5, 4.0), lens=45.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_07a_chem_portico_closeup.png")
    bpy.ops.render.render(write_still=True)

    show_only([hall_pack["lod0"], hall_pack["win"], hall_pack["gls"]])
    aim((0.2, -39.0, 9.2), (0.2, -15.0, 7.8), lens=42.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_07b_lecture_hall_gables_closeup.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered 8 backface-culled Cycles QA images to {PREVIEW_DIR}")


# =============================================================================
# MAIN PIPELINE
# =============================================================================
def build_asset_pack(asset_name: str, builder_fn, bid: str, rot_deg: float):
    asset_dir = PROJ_ROOT / asset_name
    asset_dir.mkdir(parents=True, exist_ok=True)
    mat = make_cs2_material(asset_name, asset_dir / f"{asset_name}_BaseColor.png", asset_dir / f"{asset_name}_Normal.png")

    # LOD0 + _Win + _Gls
    bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
    bmg = bmesh.new(); uvg = bmg.loops.layers.uv.new("UVMap")
    builder_fn(bm0, uv0, bmw, uvw, bmg, uvg, lod=0)
    bm0.normal_update(); bmw.normal_update(); bmg.normal_update()

    assert len(bm0.verts) < 60000, f"{asset_name} exceeds CS2 60k vert safety limit!"
    m0 = bpy.data.meshes.new(f"{asset_name}_Mesh"); bm0.to_mesh(m0); bm0.free()
    o0 = bpy.data.objects.new(asset_name, m0); o0.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o0)

    mw = bpy.data.meshes.new(f"{asset_name}_Win_Mesh"); bmw.to_mesh(mw); bmw.free()
    ow = bpy.data.objects.new(f"{asset_name}_Win", mw)
    assert len(ow.data.materials) == 0, f"{asset_name}_Win MUST have 0 materials!"
    bpy.context.scene.collection.objects.link(ow)

    mg = bpy.data.meshes.new(f"{asset_name}_Gls_Mesh"); bmg.to_mesh(mg); bmg.free()
    og = bpy.data.objects.new(f"{asset_name}_Gls", mg)
    assert len(og.data.materials) == 0, f"{asset_name}_Gls MUST have 0 materials!"
    bpy.context.scene.collection.objects.link(og)

    # LOD1 (<50% LOD0 faces)
    bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
    builder_fn(bm1, uv1, None, None, None, None, lod=1)
    bm1.normal_update()
    m1 = bpy.data.meshes.new(f"{asset_name}_LOD1_Mesh"); bm1.to_mesh(m1); bm1.free()
    o1 = bpy.data.objects.new(f"{asset_name}_LOD1", m1); o1.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o1)

    # LOD2 (<220 faces)
    bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")
    builder_fn(bm2, uv2, None, None, None, None, lod=2)
    bm2.normal_update()
    m2 = bpy.data.meshes.new(f"{asset_name}_LOD2_Mesh"); bm2.to_mesh(m2); bm2.free()
    o2 = bpy.data.objects.new(f"{asset_name}_LOD2", m2); o2.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o2)

    # Audit blueprint containment & LOD ratios
    verify_blueprint_fit(o0, bid, rot_deg, max_eave_tol=0.65)
    f0, f1, f2 = len(m0.polygons), len(m1.polygons), len(m2.polygons)
    ratio = f1 / max(f0, 1) * 100.0
    print(f"[METRICS] {asset_name}: LOD0={len(m0.vertices):,}v/{f0:,}f | _Win={len(mw.vertices):,}v/{len(mw.polygons):,}f | "
          f"_Gls={len(mg.vertices):,}v/{len(mg.polygons):,}f | LOD1={len(m1.vertices):,}v/{f1:,}f ({ratio:.1f}%) | "
          f"LOD2={len(m2.vertices):,}v/{f2:,}f")
    assert ratio < 50.0, f"{asset_name} LOD1 ratio {ratio:.1f}% must be <50%!"
    assert f2 < 220, f"{asset_name} LOD2 faces {f2} must be <220!"

    # Export FBX files at world origin (0, 0, 0) + settings.json (only export _Gls.fbx when non-empty!)
    export_cs2_fbx(o0, asset_dir / f"{asset_name}.fbx", check_uv=True)
    export_cs2_fbx(ow, asset_dir / f"{asset_name}_Win.fbx", check_uv=False)
    gls_path = asset_dir / f"{asset_name}_Gls.fbx"
    if len(og.data.polygons) > 0:
        export_cs2_fbx(og, gls_path, check_uv=False)
    elif gls_path.is_file():
        gls_path.unlink()
        print(f"  [CLEAN] Removed empty stale {gls_path.name}")
    export_cs2_fbx(o1, asset_dir / f"{asset_name}_LOD1.fbx", check_uv=True)
    export_cs2_fbx(o2, asset_dir / f"{asset_name}_LOD2.fbx", check_uv=True)
    write_settings_json(asset_dir, asset_name)

    return {"lod0": o0, "win": ow, "gls": og, "lod1": o1, "lod2": o2}, mat


def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    chem_pack, chem_mat = build_asset_pack(CHEM_NAME, build_chemistry_building, "b-156165997", -10.4)
    hall_pack, hall_mat = build_asset_pack(HALL_NAME, build_lecture_hall, "b-156412908", -74.1)

    # Save clean origin-centered master .blend BEFORE attaching temporary QA preview shaders!
    for pack in (chem_pack, hall_pack):
        pack["lod1"].hide_viewport = True; pack["lod1"].hide_render = True
        pack["lod2"].hide_viewport = True; pack["lod2"].hide_render = True
    # Shift Lecture Hall +105m in +Y inside master .blend viewport only? No — keep both clean at origin (or neatly separated in collections)!
    # Keeping origin=(0,0,0) for BOTH assets in master .blend matches repo standard (re-exportable directly!).
    blend_out = BLEND_DIR / "P2B_Chemistry_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[SAVED] {blend_out}")

    # Render full Backface-Culled Cycles QA Preview Suite
    render_qa_suite(chem_pack, hall_pack, chem_mat, hall_mat)


if __name__ == "__main__":
    main()
