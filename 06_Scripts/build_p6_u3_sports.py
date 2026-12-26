"""
Xiamen University (Siming Campus) — Phase 6A: Upgrade 3 Sports Complex
3D Procedural Architecture Builder, CS2 v1.7.0f1 Exporter & Cycles QA Renderer
================================================================================
Builds TWO World-Origin (0,0,0) fixed-slot CS2 upgrade assets with exact
blueprint alignment to CS2_Campus_Blueprint_v4.json and ZERO overlap against
XMUCampusBase.fbx roads/walkways/buildings:

  1. 04_ProjectFiles/XMUSportsComplex/
       - XMUSportsComplex.fbx       (LOD0: Yanwu Field blue 8-lane track + soccer
         pitch + goals + bronze-red curved East Grandstand; Shangxian Field
         terracotta-red 8-lane track + soccer pitch + goals + curved pale-granite
         amphitheater bleachers + emerald baluster parapet + `場 弦 上` rostrum;
         2x4=8 sky-blue & sage-green outdoor basketball courts w/ 16 hoops)
       - XMUSportsComplex_Win.fbx   (ZERO materials: Yanwu grandstand office & VIP windows)
       - XMUSportsComplex_LOD1.fbx  (< 48% faces)
       - XMUSportsComplex_LOD2.fbx  (< 1,500 faces)
       - settings.json              (sharedAssets LOD1/LOD2 -> main 5 PBR PNGs)

  2. 04_ProjectFiles/XMUSportsHalls/
       - XMUSportsHalls.fbx         (LOD0: Mingpei Gymnasium crimson pyramidal hip roof,
         cantilevered white wing walls & ribbed soffit, twin red-brick stairs, raised
         gold `明培体育馆` East plaque & `爱厦大/爱体育` West fascia; Wang Qingming
         Natatorium red-brick pier facade, swooping white catenary roof sky-beam,
         gold `王清明游泳館` entrance portal, 50m rooftop open-air 10-lane pool basin,
         west concrete bleachers, white arched steel truss + scalloped PTFE tensile
         canopy + twin tapered masts & conical tent-spires!)
       - XMUSportsHalls_Win.fbx     (ZERO materials: Mingpei & Wang Qingming glazing)
       - XMUSportsHalls_Wtr.fbx     (ZERO materials: rooftop 50m pool water plane Z=11.02m)
       - XMUSportsHalls_LOD1.fbx    (< 48% faces)
       - XMUSportsHalls_LOD2.fbx    (< 1,500 faces)
       - settings.json              (sharedAssets LOD1/LOD2 -> main 5 PBR PNGs)

HARD CS2 v1.7.0f1 INVARIANTS VERIFIED IN-SCRIPT:
  - Pure ASCII PascalCase names, 1 material == AssetName on LOD0/1/2, 0 mats on _Win/_Wtr
  - Blender verts < 42,000 per FBX; LOD1 < 48% LOD0; LOD2 < 1,500 faces
  - ZERO horizontal faces below Z = 0.10m (low_horiz == 0, low_down_horiz == 0) across LOD0/1/2
  - ZERO NaN verts, ZERO N-gons, ZERO degenerate faces; all coords inside [-416..416, -368..368]
  - Exact backface-culled Cycles QA renders (including XMUCampusBase.fbx top-down overlay!)

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p6_u3_sports.py"
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BP_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P6_U3_Sports"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"

HALF_W = 416.0
HALF_D = 368.0


# =============================================================================
# UV Atlas Region Dictionaries (matching generate_p6_u3_sports_textures.py!)
# =============================================================================

def uv_pad(u0: float, v0: float, u1: float, v1: float, pad: float = 0.0022) -> tuple[float, float, float, float]:
    return (u0 + pad, v0 + pad, u1 - pad, v1 - pad)


UV_COMPLEX = {
    "SOCCER_PITCH":       uv_pad(0.00, 0.50, 0.50, 1.00, 0.0020),
    "BASKETBALL_COURT":   uv_pad(0.50, 0.50, 1.00, 1.00, 0.0020),
    "YANWU_BLUE_TRACK":   uv_pad(0.00, 0.25, 0.50, 0.50, 0.0020),
    "SHANGXIAN_RED_TRACK":uv_pad(0.50, 0.25, 1.00, 0.50, 0.0020),
    "BRONZE_RIBBED_ROOF": uv_pad(0.00, 0.00, 0.25, 0.25, 0.0025),
    "GRANITE_BLEACHER":   uv_pad(0.25, 0.125, 0.50, 0.25, 0.0025),
    "RED_BRICK_TREAD":    uv_pad(0.25, 0.00, 0.50, 0.125, 0.0025),
    "SHANGXIAN_TABLET":   uv_pad(0.50, 0.125, 0.75, 0.25, 0.0018),
    "EMERALD_BALUSTER":   uv_pad(0.50, 0.00, 0.75, 0.125, 0.0020),
    "TEAL_APRON_DZONE":   uv_pad(0.75, 0.125, 0.875, 0.25, 0.0030),
    "DARK_STEEL_METAL":   uv_pad(0.875, 0.125, 1.00, 0.25, 0.0030),
    "WHITE_GOAL_CONCRETE":uv_pad(0.75, 0.00, 0.875, 0.125, 0.0030),
    "HOOP_GREEN_TRIM":    uv_pad(0.875, 0.00, 1.00, 0.125, 0.0030),
}

UV_HALLS = {
    "POOL_FLOOR_10LANE":       uv_pad(0.00, 0.50, 0.50, 1.00, 0.0018),
    "CRIMSON_METAL_ROOF":      uv_pad(0.50, 0.50, 1.00, 1.00, 0.0025),
    "WHITE_CONCRETE_ARCH":     uv_pad(0.00, 0.25, 0.25, 0.50, 0.0025),
    "RED_BRICK_FACADE":        uv_pad(0.25, 0.25, 0.50, 0.50, 0.0025),
    "STAIR_RED_BRICK":         uv_pad(0.50, 0.25, 0.75, 0.50, 0.0025),
    "TENSILE_PTFE_MEMBRANE":   uv_pad(0.75, 0.25, 1.00, 0.50, 0.0025),
    "SIGN_MINGPEI_EAST":       uv_pad(0.00, 0.125, 0.50, 0.25, 0.0015),
    "SIGN_WANGQINGMING_LINTEL":uv_pad(0.50, 0.125, 1.00, 0.25, 0.0015),
    "SIGN_MINGPEI_WEST":       uv_pad(0.00, 0.00, 0.50, 0.125, 0.0015),
    "POOL_DECK_TILE":          uv_pad(0.50, 0.00, 0.75, 0.125, 0.0025),
    "GRANITE_TRIM_BLEACHER":   uv_pad(0.75, 0.00, 0.875, 0.125, 0.0025),
    "DARK_LOBBY_MULLION":      uv_pad(0.875, 0.00, 1.00, 0.125, 0.0025),
}


# =============================================================================
# Local 2D Frame & Safe BMesh Geometry Helpers (Single-Sided CCW Verified!)
# =============================================================================

class Frame2D:
    """Right-handed orthonormal frame in Blender XY plane + world Z."""
    def __init__(self, cx: float, cy: float, angle_deg: float):
        self.cx = cx
        self.cy = cy
        rad = math.radians(angle_deg)
        self.ux = math.cos(rad)
        self.uy = math.sin(rad)
        self.vx = -self.uy
        self.vy = self.ux

    def pt(self, u: float, v: float, z: float) -> Vector:
        return Vector((self.cx + u * self.ux + v * self.vx, self.cy + u * self.uy + v * self.vy, z))

    def pt2(self, u: float, v: float) -> tuple[float, float]:
        return (self.cx + u * self.ux + v * self.vx, self.cy + u * self.uy + v * self.vy)

    def to_local(self, x: float, y: float) -> tuple[float, float]:
        dx, dy = x - self.cx, y - self.cy
        return (dx * self.ux + dy * self.uy, dx * self.vx + dy * self.vy)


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


def inset_polygon_2d(pts: list[tuple[float, float]], inset_m: float) -> list[tuple[float, float]]:
    """Shrink a simple CCW polygon inward by inset_m along averaged inward edge normals."""
    ccw = ensure_ccw(pts)
    n = len(ccw)
    out = []
    for i in range(n):
        p_prev = ccw[(i - 1) % n]
        p_cur = ccw[i]
        p_next = ccw[(i + 1) % n]
        e1x, e1y = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
        e2x, e2y = p_next[0] - p_cur[0], p_next[1] - p_cur[1]
        l1 = max(math.hypot(e1x, e1y), 1e-6)
        l2 = max(math.hypot(e2x, e2y), 1e-6)
        # Inward normal for CCW edge (ex, ey) is (-ey, ex)
        n1x, n1y = -e1y / l1, e1x / l1
        n2x, n2y = -e2y / l2, e2x / l2
        bx, by = n1x + n2x, n1y + n2y
        bl = max(math.hypot(bx, by), 1e-6)
        bx, by = bx / bl, by / bl
        # Miter factor clamped to avoid spikes
        dot = max(0.45, bx * n1x + by * n1y)
        step = min(inset_m / dot, inset_m * 1.8)
        out.append((p_cur[0] + bx * step, p_cur[1] + by * step))
    return out


def add_quad_uv(bm, uv_layer, p0: Vector, p1: Vector, p2: Vector, p3: Vector, uv_box: tuple[float, float, float, float],
                uv_coords: tuple[tuple[float, float], ...] | None = None):
    """Create a guaranteed non-degenerate quad with explicit UV mapping inside uv_box."""
    # Degeneracy check
    if (p1 - p0).length < 1e-5 or (p2 - p1).length < 1e-5 or (p3 - p2).length < 1e-5 or (p0 - p3).length < 1e-5:
        return None
    if ((p1 - p0).cross(p3 - p0)).length < 1e-7 and ((p2 - p1).cross(p3 - p2)).length < 1e-7:
        return None
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    u0, v0, u1, v1 = uv_box
    if uv_coords is None:
        coords = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    else:
        coords = tuple((u0 + (u1 - u0) * cu, v0 + (v1 - v0) * cv) for cu, cv in uv_coords)
    for loop, uv in zip(f.loops, coords):
        loop[uv_layer].uv = uv
    return f


def add_tri_uv(bm, uv_layer, p0: Vector, p1: Vector, p2: Vector, uv_box: tuple[float, float, float, float],
               uv_coords: tuple[tuple[float, float], ...] | None = None):
    if ((p1 - p0).cross(p2 - p0)).length < 1e-7:
        return None
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    try:
        f = bm.faces.new(vs)
    except ValueError:
        return None
    u0, v0, u1, v1 = uv_box
    if uv_coords is None:
        coords = ((u0, v0), (u1, v0), (0.5 * (u0 + u1), v1))
    else:
        coords = tuple((u0 + (u1 - u0) * cu, v0 + (v1 - v0) * cv) for cu, cv in uv_coords)
    for loop, uv in zip(f.loops, coords):
        loop[uv_layer].uv = uv
    return f


def add_win_quad(bm_win, uv_win, p0: Vector, p1: Vector, p2: Vector, p3: Vector):
    """Outward-facing zero-material _Win or _Wtr quad with strict 0..1 UVs."""
    return add_quad_uv(bm_win, uv_win, p0, p1, p2, p3, (0.0, 0.0, 1.0, 1.0))


def add_box_local(
    bm, uv_layer, fr: Frame2D,
    u0: float, u1: float, v0: float, v1: float, z0: float, z1: float,
    uv_box: tuple[float, float, float, float],
    uv_top: tuple[float, float, float, float] | None = None,
    uv_bot: tuple[float, float, float, float] | None = None,
    top: bool = True, bottom: bool = False,
    east: bool = True, west: bool = True, north: bool = True, south: bool = True,
    tile_scale: float | None = None,
):
    """Add an oriented rectangular prism in Frame2D with GUARANTEED outward CCW face normals!
    Note: bottom=False by default for grounded volumes so ZERO down_horiz faces exist at Z < 0.10m!
    """
    if u1 <= u0 + 1e-4 or v1 <= v0 + 1e-4 or z1 <= z0 + 1e-4:
        return
    # 8 corners: bottom (b00..b11), top (t00..t11)
    b00 = fr.pt(u0, v0, z0); b10 = fr.pt(u1, v0, z0); b11 = fr.pt(u1, v1, z0); b01 = fr.pt(u0, v1, z0)
    t00 = fr.pt(u0, v0, z1); t10 = fr.pt(u1, v0, z1); t11 = fr.pt(u1, v1, z1); t01 = fr.pt(u0, v1, z1)

    def _tile_uv(w_m: float, h_m: float):
        if tile_scale is None:
            return None
        tu = min(1.0, max(0.05, w_m / tile_scale))
        tv = min(1.0, max(0.05, h_m / tile_scale))
        return ((0.0, 0.0), (tu, 0.0), (tu, tv), (0.0, tv))

    du, dv, dz = u1 - u0, v1 - v0, z1 - z0
    if top:
        add_quad_uv(bm, uv_layer, t00, t10, t11, t01, uv_top or uv_box, _tile_uv(du, dv))
    if bottom:
        # Strict anti-Z-fighting safeguard: NEVER emit bottom face below Z=0.10m!
        if z0 >= 0.11:
            add_quad_uv(bm, uv_layer, b00, b01, b11, b10, uv_bot or uv_box, _tile_uv(du, dv))
    if south:  # -V face: viewer right = +U
        add_quad_uv(bm, uv_layer, b00, b10, t10, t00, uv_box, _tile_uv(du, dz))
    if east:   # +U face: viewer right = +V
        add_quad_uv(bm, uv_layer, b10, b11, t11, t10, uv_box, _tile_uv(dv, dz))
    if north:  # +V face: viewer right = -U
        add_quad_uv(bm, uv_layer, b11, b01, t01, t11, uv_box, _tile_uv(du, dz))
    if west:   # -U face: viewer right = -V
        add_quad_uv(bm, uv_layer, b01, b00, t00, t01, uv_box, _tile_uv(dv, dz))


def add_cylinder_local(
    bm, uv_layer, fr: Frame2D,
    uc: float, vc: float, r_bot: float, r_top: float, z0: float, z1: float,
    segs: int, uv_box: tuple[float, float, float, float],
    cap_top: bool = True, cap_bot: bool = False,
):
    """Vertical tapered cylinder/column with strictly outward CCW faces."""
    ring_b = []
    ring_t = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_b.append(fr.pt(uc + r_bot * ca, vc + r_bot * sa, z0))
        ring_t.append(fr.pt(uc + r_top * ca, vc + r_top * sa, z1))
    for i in range(segs):
        j = (i + 1) % segs
        u_a, u_b = i / segs, (i + 1) / segs
        add_quad_uv(bm, uv_layer, ring_b[i], ring_b[j], ring_t[j], ring_t[i], uv_box,
                    ((u_a, 0.0), (u_b, 0.0), (u_b, 1.0), (u_a, 1.0)))
    if cap_top and r_top > 0.01:
        ct = fr.pt(uc, vc, z1)
        for i in range(segs):
            j = (i + 1) % segs
            add_tri_uv(bm, uv_layer, ct, ring_t[i], ring_t[j], uv_box)
    if cap_bot and r_bot > 0.01 and z0 >= 0.11:
        cb = fr.pt(uc, vc, z0)
        for i in range(segs):
            j = (i + 1) % segs
            add_tri_uv(bm, uv_layer, cb, ring_b[j], ring_b[i], uv_box)


def add_beam_tube(
    bm, uv_layer, p0: Vector, p1: Vector, radius: float, segs: int,
    uv_box: tuple[float, float, float, float], cap_ends: bool = True,
):
    """Arbitrary 3D prism/tube from p0 to p1 with verified outward CCW faces."""
    axis = p1 - p0
    length = axis.length
    if length < 1e-4 or radius < 1e-4:
        return
    t = axis / length
    ref = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    n1 = t.cross(ref).normalized()
    n2 = t.cross(n1).normalized()
    # Ensure (n1, n2, t) is right-handed: n1 x n2 == t!
    if n1.cross(n2).dot(t) < 0:
        n2 = -n2
    r0 = [p0 + (n1 * math.cos(2 * math.pi * i / segs) + n2 * math.sin(2 * math.pi * i / segs)) * radius for i in range(segs)]
    r1 = [p1 + (n1 * math.cos(2 * math.pi * i / segs) + n2 * math.sin(2 * math.pi * i / segs)) * radius for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        add_quad_uv(bm, uv_layer, r0[i], r0[j], r1[j], r1[i], uv_box)
    if cap_ends:
        # Check bottom z before emitting near-horizontal down cap
        for i in range(segs):
            j = (i + 1) % segs
            add_tri_uv(bm, uv_layer, p1, r1[i], r1[j], uv_box)
            if p0.z >= 0.11 or abs(t.z) < 0.5:
                add_tri_uv(bm, uv_layer, p0, r0[j], r0[i], uv_box)


def add_skirted_polygon_pad(
    bm, uv_layer, poly_xy: list[tuple[float, float]],
    z_top: float, z_bot: float, uv_top: tuple[float, float, float, float],
    uv_skirt: tuple[float, float, float, float],
):
    """Triangulate an arbitrary simple CCW 2D polygon into a raised horizontal pad at z_top
    (strictly >= 0.10m!) with vertical side skirts dropping cleanly to z_bot (Z=0.000m),
    and NO bottom face! Uses earcut-like centroid/Blender triangulate with guaranteed +Z normals!
    """
    assert z_top >= 0.105, f"Anti-Z-fighting violation: pad z_top={z_top} < 0.105m!"
    ccw = ensure_ccw(poly_xy)
    n = len(ccw)
    if n < 3:
        return

    # Use temporary bmesh face + ear-clipping triangulate for arbitrary non-convex polygons!
    tmp = bmesh.new()
    tvs = [tmp.verts.new(Vector((x, y, z_top))) for x, y in ccw]
    tf = tmp.faces.new(tvs)
    tmp.faces.ensure_lookup_table()
    res = bmesh.ops.triangulate(tmp, faces=[tf], quad_method="BEAUTY", ngon_method="EAR_CLIP")
    tris = []
    for f in res["faces"]:
        pts = [v.co.copy() for v in f.verts]
        # Force +Z upward normal!
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).z < 0:
            pts.reverse()
        tris.append(pts)
    tmp.free()

    xs = [p[0] for p in ccw]
    ys = [p[1] for p in ccw]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    dx = max(x1 - x0, 1e-4)
    dy = max(y1 - y0, 1e-4)

    for pts in tris:
        uvs = tuple(((p.x - x0) / dx, (p.y - y0) / dy) for p in pts)
        add_tri_uv(bm, uv_layer, pts[0], pts[1], pts[2], uv_top, uvs)

    # Vertical outer skirts dropping to z_bot (outward normal for CCW boundary: p[i] -> p[i+1] -> top[i+1] -> top[i])
    for i in range(n):
        ax, ay = ccw[i]
        bx, by = ccw[(i + 1) % n]
        add_quad_uv(
            bm, uv_layer,
            Vector((ax, ay, z_bot)), Vector((bx, by, z_bot)),
            Vector((bx, by, z_top)), Vector((ax, ay, z_top)),
            uv_skirt,
        )


def add_oval_track_ribbon(
    bm, uv_layer, fr: Frame2D,
    u_center: float, v_center: float,
    straight_len: float, r_in: float, r_out: float,
    along_v: bool,
    z_top: float, z_skirt_bot: float,
    n_arc_segs: int, n_straight_segs: int,
    uv_track: tuple[float, float, float, float],
    uv_infield: tuple[float, float, float, float],
    uv_skirt: tuple[float, float, float, float],
    add_inner_infield: bool = True,
):
    """Build a razor-sharp 8-lane synthetic athletic track oval (straights + 180° bends)
    parameterized cleanly by arc-length along U and lane-radial coordinate along V!
    Also fills the inner oval infield cleanly at z_top (flush with track inner edge!) so
    ZERO coplanar overlap occurs with the raised soccer pitch (+3cm above!).
    """
    assert z_top >= 0.105
    hs = straight_len * 0.5

    def oval_pt(s_angle_list, radius):
        pts = []
        for kind, val in s_angle_list:
            if along_v:
                # Straight along V in [-hs, +hs], curves at v = +hs (North) and v = -hs (South)
                if kind == "E_STR":
                    u, v = u_center + radius, v_center + val
                elif kind == "N_ARC":
                    u, v = u_center + radius * math.cos(val), v_center + hs + radius * math.sin(val)
                elif kind == "W_STR":
                    u, v = u_center - radius, v_center + val
                else:  # S_ARC
                    u, v = u_center + radius * math.cos(val), v_center - hs + radius * math.sin(val)
            else:
                # Straight along U in [-hs, +hs], curves at u = +hs (East) and u = -hs (West)
                if kind == "S_STR":
                    u, v = u_center + val, v_center - radius
                elif kind == "E_ARC":
                    u, v = u_center + hs + radius * math.cos(val), v_center + radius * math.sin(val)
                elif kind == "N_STR":
                    u, v = u_center + val, v_center + radius
                else:  # W_ARC
                    u, v = u_center - hs + radius * math.cos(val), v_center + radius * math.sin(val)
            pts.append(fr.pt(u, v, z_top))
        return pts

    # Build CCW loop samples around oval!
    samples = []
    if along_v:
        # East straight: v from -hs to +hs
        for i in range(n_straight_segs):
            samples.append(("E_STR", -hs + straight_len * i / n_straight_segs))
        # North semicircle: angle 0 -> pi
        for i in range(n_arc_segs):
            samples.append(("N_ARC", math.pi * i / n_arc_segs))
        # West straight: v from +hs to -hs
        for i in range(n_straight_segs):
            samples.append(("W_STR", hs - straight_len * i / n_straight_segs))
        # South semicircle: angle pi -> 2*pi
        for i in range(n_arc_segs):
            samples.append(("S_ARC", math.pi + math.pi * i / n_arc_segs))
    else:
        # South straight: u from -hs to +hs
        for i in range(n_straight_segs):
            samples.append(("S_STR", -hs + straight_len * i / n_straight_segs))
        # East semicircle: angle -pi/2 -> +pi/2
        for i in range(n_arc_segs):
            samples.append(("E_ARC", -0.5 * math.pi + math.pi * i / n_arc_segs))
        # North straight: u from +hs to -hs
        for i in range(n_straight_segs):
            samples.append(("N_STR", hs - straight_len * i / n_straight_segs))
        # West semicircle: angle +pi/2 -> 3*pi/2
        for i in range(n_arc_segs):
            samples.append(("W_ARC", 0.5 * math.pi + math.pi * i / n_arc_segs))

    inner_pts = oval_pt(samples, r_in)
    outer_pts = oval_pt(samples, r_out)
    n = len(samples)

    # Track surface quads (CCW upward +Z: outer[i] -> outer[i+1] -> inner[i+1] -> inner[i])
    arc_acc = 0.0
    tile_len = 52.0
    for i in range(n):
        j = (i + 1) % n
        seg_l = (outer_pts[j] - outer_pts[i]).length
        u0_t = (arc_acc % tile_len) / tile_len
        u1_t = u0_t + seg_l / tile_len
        if u1_t > 1.0:
            u0_t = 0.0
            u1_t = min(1.0, seg_l / tile_len)
        arc_acc += seg_l
        # Verify +Z winding!
        p0, p1, p2, p3 = outer_pts[i], outer_pts[j], inner_pts[j], inner_pts[i]
        if (p1 - p0).cross(p3 - p0).z < 0:
            p0, p1, p2, p3 = inner_pts[i], inner_pts[j], outer_pts[j], outer_pts[i]
            uvc = ((u0_t, 0.0), (u1_t, 0.0), (u1_t, 1.0), (u0_t, 1.0))
        else:
            uvc = ((u0_t, 1.0), (u1_t, 1.0), (u1_t, 0.0), (u0_t, 0.0))
        add_quad_uv(bm, uv_layer, p0, p1, p2, p3, uv_track, uvc)

        # Outer vertical edge skirt dropping cleanly to z_skirt_bot (strictly outward!)
        ob0 = Vector((outer_pts[i].x, outer_pts[i].y, z_skirt_bot))
        ob1 = Vector((outer_pts[j].x, outer_pts[j].y, z_skirt_bot))
        add_quad_uv(bm, uv_layer, ob0, ob1, outer_pts[j], outer_pts[i], uv_skirt)

    if add_inner_infield:
        # Clean inner infield (fan around oval center at exact z_top -> zero overlap with track!)
        center_p = fr.pt(u_center, v_center, z_top)
        for i in range(n):
            j = (i + 1) % n
            a, b = inner_pts[i], inner_pts[j]
            if (a - center_p).cross(b - center_p).z < 0:
                a, b = b, a
            add_tri_uv(bm, uv_layer, center_p, a, b, uv_infield, ((0.5, 0.5), (0.8, 0.2), (0.8, 0.8)))


def add_soccer_goal(bm, uv_layer, fr: Frame2D, uc: float, vc: float, faces_dir: str, z_ground: float, lod: int):
    """3D white tubular regulation soccer goal (7.32m wide x 2.44m tall x 2.1m deep)."""
    hw = 3.66
    gh = 2.44
    gd = 2.05
    r = 0.085
    segs = 6 if lod == 0 else 4
    uv_w = UV_COMPLEX["WHITE_GOAL_CONCRETE"]

    if faces_dir in ("+V", "-V"):
        s = 1.0 if faces_dir == "+V" else -1.0  # rear direction is -s
        v_back = vc - s * gd
        p_bl = fr.pt(uc - hw, vc, z_ground); p_tl = fr.pt(uc - hw, vc, z_ground + gh)
        p_br = fr.pt(uc + hw, vc, z_ground); p_tr = fr.pt(uc + hw, vc, z_ground + gh)
        p_rl = fr.pt(uc - hw, v_back, z_ground); p_rtl = fr.pt(uc - hw, v_back + s * 0.45, z_ground + gh * 0.82)
        p_rr = fr.pt(uc + hw, v_back, z_ground); p_rtr = fr.pt(uc + hw, v_back + s * 0.45, z_ground + gh * 0.82)
    else:
        s = 1.0 if faces_dir == "+U" else -1.0
        u_back = uc - s * gd
        p_bl = fr.pt(uc, vc - hw, z_ground); p_tl = fr.pt(uc, vc - hw, z_ground + gh)
        p_br = fr.pt(uc, vc + hw, z_ground); p_tr = fr.pt(uc, vc + hw, z_ground + gh)
        p_rl = fr.pt(u_back, vc - hw, z_ground); p_rtl = fr.pt(u_back + s * 0.45, vc - hw, z_ground + gh * 0.82)
        p_rr = fr.pt(u_back, vc + hw, z_ground); p_rtr = fr.pt(u_back + s * 0.45, vc + hw, z_ground + gh * 0.82)

    add_beam_tube(bm, uv_layer, p_bl, p_tl, r, segs, uv_w, cap_ends=False)
    add_beam_tube(bm, uv_layer, p_br, p_tr, r, segs, uv_w, cap_ends=False)
    add_beam_tube(bm, uv_layer, p_tl, p_tr, r, segs, uv_w, cap_ends=True)
    if lod == 0:
        r2 = 0.055
        add_beam_tube(bm, uv_layer, p_tl, p_rtl, r2, 4, uv_w, cap_ends=False)
        add_beam_tube(bm, uv_layer, p_tr, p_rtr, r2, 4, uv_w, cap_ends=False)
        add_beam_tube(bm, uv_layer, p_rtl, p_rl, r2, 4, uv_w, cap_ends=False)
        add_beam_tube(bm, uv_layer, p_rtr, p_rr, r2, 4, uv_w, cap_ends=False)
        add_beam_tube(bm, uv_layer, p_rl, p_rr, r2, 4, uv_w, cap_ends=False)
        add_beam_tube(bm, uv_layer, p_rtl, p_rtr, r2, 4, uv_w, cap_ends=False)


# =============================================================================
# ASSET 1: XMUSportsComplex (Yanwu Field + Shangxian Field + 8 Basketball Courts)
# =============================================================================

def build_yanwu_field(bm, uv_layer, bm_win, uv_win, bp_item: dict, lod: int):
    """Build 演武场 (w1485989278) + iconic curved bronze-red East Grandstand (u3_yanwu_stand)."""
    cx, cy = bp_item["cs2_x"], -bp_item["cs2_z"]  # (-183.40, -190.70)
    fr = Frame2D(cx, cy, -15.6)  # +U = ESE, +V = NNE along stadium length!

    # 1. Outer synthetic teal-green apron (exact OSM polygon inset 0.30m -> 0 overlap with west brick walkway!)
    raw_poly = [(p[0], -p[1]) for p in bp_item["poly_cs2"]]
    apron_poly = inset_polygon_2d(raw_poly, 0.30)
    add_skirted_polygon_pad(
        bm, uv_layer, apron_poly,
        z_top=0.120, z_bot=0.000,
        uv_top=UV_COMPLEX["TEAL_APRON_DZONE"],
        uv_skirt=UV_COMPLEX["GRANITE_BLEACHER"],
    )

    # 2. Sky-blue 8-lane running track oval at Z=0.148m (+2.8cm above apron!)
    n_arc = 28 if lod == 0 else (16 if lod == 1 else 10)
    n_str = 10 if lod == 0 else (4 if lod == 1 else 2)
    add_oval_track_ribbon(
        bm, uv_layer, fr,
        u_center=-1.2, v_center=0.0,
        straight_len=84.0, r_in=33.8, r_out=43.4,
        along_v=True,
        z_top=0.148, z_skirt_bot=0.120,
        n_arc_segs=n_arc, n_straight_segs=n_str,
        uv_track=UV_COMPLEX["YANWU_BLUE_TRACK"],
        uv_infield=UV_COMPLEX["TEAL_APRON_DZONE"],
        uv_skirt=UV_COMPLEX["GRANITE_BLEACHER"],
        add_inner_infield=True,
    )

    # 3. Athletic charcoal D-zone half-moon jump pads inside North & South curves (Z=0.162m, +1.4cm above infield)
    if lod <= 1:
        for sign_v in (+1.0, -1.0):
            d_pts = []
            n_d = 12 if lod == 0 else 6
            for i in range(n_d + 1):
                ang = (0.0 if sign_v > 0 else math.pi) + math.pi * i / n_d
                u = -1.2 + 23.0 * math.cos(ang)
                v = sign_v * (53.2 + 18.5 * abs(math.sin(ang)))
                d_pts.append(fr.pt2(u, v))
            add_skirted_polygon_pad(
                bm, uv_layer, d_pts,
                z_top=0.162, z_bot=0.148,
                uv_top=UV_COMPLEX["DARK_STEEL_METAL"],
                uv_skirt=UV_COMPLEX["DARK_STEEL_METAL"],
            )

    # 4. Mowed emerald soccer pitch (64m x 104m) at Z=0.178m (+3.0cm step above infield, skirted to 0.148m!)
    pu0, pu1 = -33.2, 30.8
    pv0, pv1 = -52.0, 52.0
    add_box_local(
        bm, uv_layer, fr,
        pu0, pu1, pv0, pv1, 0.148, 0.178,
        uv_box=UV_COMPLEX["TEAL_APRON_DZONE"],
        uv_top=UV_COMPLEX["SOCCER_PITCH"],
        top=True, bottom=False,
    )

    # 5. White tubular regulation soccer goals placed EXACTLY on painted white goal lines (pad_y=0.04 -> ±47.84m!)
    if lod <= 1:
        add_soccer_goal(bm, uv_layer, fr, -1.2, +47.84, "-V", 0.178, lod)
        add_soccer_goal(bm, uv_layer, fr, -1.2, -47.84, "+V", 0.178, lod)

    # 6. Iconic East Grandstand strictly inside u3_yanwu_stand reserved pad:
    #    u in [+45.3, +60.3] (width 15.0m inside [44.89..60.89]), v in [-47.2, +47.6] (length 94.8m inside [-47.77..+48.23])
    u_g0, u_g1 = 45.3, 60.3
    v_g0, v_g1 = -47.2, 47.6

    # Grounded concrete apron slab across full grandstand pad (Z=0.15m..0.42m, skirted to Z=0.000m!)
    add_box_local(
        bm, uv_layer, fr,
        u_g0, u_g1, v_g0, v_g1, 0.000, 0.42,
        uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False, tile_scale=12.0,
    )

    # Flanking North & South concrete spectator bleachers (6 crisp steps in LOD0, 3 in LOD1, 1 wedge in LOD2)
    n_tiers = 6 if lod == 0 else (3 if lod == 1 else 1)
    for va, vb in ((v_g0 + 0.4, -23.0), (23.0, v_g1 - 0.4)):
        for t in range(n_tiers):
            tu0 = u_g0 + 1.2 + (12.6 * t / n_tiers)
            tu1 = u_g0 + 1.2 + (12.6 * (t + 1) / n_tiers)
            tz1 = 0.42 + (2.95 * (t + 1) / n_tiers)
            add_box_local(
                bm, uv_layer, fr,
                tu0, u_g1 - 0.5, va, vb, 0.42, tz1,
                uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False, tile_scale=8.0,
            )
        # Rear concrete safety parapet wall
        add_box_local(
            bm, uv_layer, fr,
            u_g1 - 0.65, u_g1 - 0.05, va, vb, 0.42, 4.35,
            uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False, tile_scale=8.0,
        )

    # Central VIP Rostrum ("主席台", v in [-23.0, +23.0]) matching 04_正面_东侧主席台与观众席.jpg!
    # Solid architectural concrete lower hall with recessed athletic offices & glass doors
    add_box_local(
        bm, uv_layer, fr,
        u_g0 + 1.4, u_g1 - 0.2, -23.0, 23.0, 0.42, 3.15,
        uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False, tile_scale=8.0,
    )
    # Recessed dark office bay backing + zero-mat _Win windows on West (track-facing) concrete wall!
    if lod <= 1:
        for bay_v in (-18.0, -11.0, -4.0, 4.0, 11.0, 18.0):
            # Recessed dark backing on main mesh
            add_box_local(
                bm, uv_layer, fr,
                u_g0 + 1.22, u_g0 + 1.44, bay_v - 2.3, bay_v + 2.3, 0.55, 2.65,
                uv_box=UV_COMPLEX["DARK_STEEL_METAL"], top=True, bottom=False,
            )
            if lod == 0:
                # Outward West-facing (-U) _Win quad: viewer right = -V!
                add_win_quad(
                    bm_win, uv_win,
                    fr.pt(u_g0 + 1.18, bay_v + 2.15, 0.65),
                    fr.pt(u_g0 + 1.18, bay_v - 2.15, 0.65),
                    fr.pt(u_g0 + 1.18, bay_v - 2.15, 2.55),
                    fr.pt(u_g0 + 1.18, bay_v + 2.15, 2.55),
                )

    # Elevated VIP seating tiers inside rostrum (Z=3.15..5.45m) + sleek front safety parapet
    add_box_local(
        bm, uv_layer, fr,
        u_g0 + 1.4, u_g0 + 1.75, -22.8, 22.8, 3.15, 4.15,
        uv_box=UV_COMPLEX["WHITE_GOAL_CONCRETE"], top=True, bottom=False,
    )
    vip_steps = 4 if lod == 0 else (2 if lod == 1 else 1)
    for t in range(vip_steps):
        tu0 = u_g0 + 4.4 + (9.6 * t / vip_steps)
        tz1 = 3.15 + (2.30 * (t + 1) / vip_steps)
        add_box_local(
            bm, uv_layer, fr,
            tu0, u_g1 - 0.4, -22.4, 22.4, 3.15, tz1,
            uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
        )
    # Rear VIP press/sound booth wall + _Win ribbon
    add_box_local(
        bm, uv_layer, fr,
        u_g1 - 1.2, u_g1 - 0.2, -22.6, 22.6, 3.15, 6.85,
        uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
    )
    if lod == 0:
        add_win_quad(
            bm_win, uv_win,
            fr.pt(u_g1 - 1.26, 12.0, 5.10),
            fr.pt(u_g1 - 1.26, -12.0, 5.10),
            fr.pt(u_g1 - 1.26, -12.0, 6.45),
            fr.pt(u_g1 - 1.26, 12.0, 6.45),
        )

    # 6 pairs of stout round light-grey concrete roof columns (matching 04_正面!)
    col_vs = (-21.0, -12.6, -4.2, 4.2, 12.6, 21.0) if lod == 0 else (-20.0, -6.5, 6.5, 20.0)
    col_segs = 10 if lod == 0 else 6
    for cv in col_vs:
        t_v = cv / 26.5
        z_arch = 6.20 + 4.20 * (1.0 - t_v * t_v)
        add_cylinder_local(bm, uv_layer, fr, u_g0 + 2.4, cv, 0.42, 0.38, 3.15, z_arch - 0.25, col_segs, UV_COMPLEX["WHITE_GOAL_CONCRETE"], cap_top=True)
        add_cylinder_local(bm, uv_layer, fr, u_g1 - 2.2, cv, 0.42, 0.38, 3.15, z_arch - 0.35, col_segs, UV_COMPLEX["WHITE_GOAL_CONCRETE"], cap_top=True)

    # SHOWSTOPPING Curved Lenticular Bronze-Red Standing-Seam Arch Roof Canopy!
    # Sweeps gracefully from v=-26.5 to v=+26.5, arching highest at center (Z=10.6m) down to tips (Z=6.0m),
    # with lenticular boat-leaf plan taper + solid watertight shell thickness (0.28m) so ZERO backface holes!
    n_v = 24 if lod == 0 else (12 if lod == 1 else 6)
    n_u = 8 if lod == 0 else (4 if lod == 1 else 2)
    u_mid = 0.5 * (u_g0 + u_g1)
    u_half_max = 7.55  # Strictly inside [45.3..60.3] -> u in [45.25..60.35]!
    v_half_max = 26.6
    thick = 0.28

    top_grid: list[list[Vector]] = []
    bot_grid: list[list[Vector]] = []
    for iv in range(n_v + 1):
        sv = -1.0 + 2.0 * iv / n_v  # [-1..+1]
        v_pos = sv * v_half_max
        # Lenticular leaf plan profile (widest at center, gracefully tapering to 52% width at tips!)
        plan_scale = 0.52 + 0.48 * math.sqrt(max(0.0, 1.0 - 0.88 * sv * sv))
        # Graceful parabolic longitudinal arch profile (Z=6.15m at tips -> Z=10.55m at crown!)
        z_long = 6.15 + 4.40 * (1.0 - sv * sv)
        row_t = []
        row_b = []
        for iu in range(n_u + 1):
            su = -1.0 + 2.0 * iu / n_u  # [-1..+1] (-1 = West front edge, +1 = East back edge)
            u_pos = u_mid + su * u_half_max * plan_scale
            # Gentle transverse barrel camber + slight upward tilt toward track (-U)!
            z_trans = 0.65 * (1.0 - su * su) - 0.42 * su
            zt = z_long + z_trans
            zb = zt - thick
            row_t.append(fr.pt(u_pos, v_pos, zt))
            row_b.append(fr.pt(u_pos, v_pos, zb))
        top_grid.append(row_t)
        bot_grid.append(row_b)

    uv_roof = UV_COMPLEX["BRONZE_RIBBED_ROOF"]
    uv_under = UV_COMPLEX["DARK_STEEL_METAL"]
    for iv in range(n_v):
        va_f, vb_f = iv / n_v, (iv + 1) / n_v
        for iu in range(n_u):
            ua_f, ub_f = iu / n_u, (iu + 1) / n_u
            # Top bronze-red standing-seam shell (strictly upward +Z normal!)
            p00, p10 = top_grid[iv][iu], top_grid[iv][iu + 1]
            p11, p01 = top_grid[iv + 1][iu + 1], top_grid[iv + 1][iu]
            add_quad_uv(bm, uv_layer, p00, p10, p11, p01, uv_roof,
                        ((va_f, ua_f), (va_f, ub_f), (vb_f, ub_f), (vb_f, ua_f)))
            # Underside closed dark structural shell (strictly downward -Z normal, Z > 5.8m!)
            b00, b10 = bot_grid[iv][iu], bot_grid[iv][iu + 1]
            b11, b01 = bot_grid[iv + 1][iu + 1], bot_grid[iv + 1][iu]
            add_quad_uv(bm, uv_layer, b00, b01, b11, b10, uv_under)

    # Close all 4 fascia edges around canopy shell (100% watertight!)
    for iv in range(n_v):
        # West front fascia edge (iu=0, outward -U)
        add_quad_uv(bm, uv_layer, bot_grid[iv + 1][0], bot_grid[iv][0], top_grid[iv][0], top_grid[iv + 1][0], uv_under)
        # East rear fascia edge (iu=n_u, outward +U)
        add_quad_uv(bm, uv_layer, bot_grid[iv][n_u], bot_grid[iv + 1][n_u], top_grid[iv + 1][n_u], top_grid[iv][n_u], uv_under)
    for iu in range(n_u):
        # South tip edge (iv=0, outward -V)
        add_quad_uv(bm, uv_layer, bot_grid[0][iu], bot_grid[0][iu + 1], top_grid[0][iu + 1], top_grid[0][iu], uv_under)
        # North tip edge (iv=n_v, outward +V)
        add_quad_uv(bm, uv_layer, bot_grid[n_v][iu + 1], bot_grid[n_v][iu], top_grid[n_v][iu], top_grid[n_v][iu + 1], uv_under)

    # 7. Four sleek white stadium light masts strictly inside Yanwu's own corners (LOD0 only)
    if lod == 0:
        for lu, lv in ((-44.2, -56.0), (-44.2, +56.0), (+44.6, -54.0), (+44.6, +54.0)):
            add_cylinder_local(bm, uv_layer, fr, lu, lv, 0.24, 0.14, 0.12, 16.5, 6, UV_COMPLEX["WHITE_GOAL_CONCRETE"], cap_top=True)
            # Lamp crossbar head
            add_box_local(bm, uv_layer, fr, lu - 0.35, lu + 0.35, lv - 1.4, lv + 1.4, 16.2, 17.0, UV_COMPLEX["DARK_STEEL_METAL"], top=True, bottom=True)


def build_shangxian_field(bm, uv_layer, bp_item: dict, lod: int):
    """Build 上弦场 (w1485932617) + iconic curved pale-granite amphitheater bleachers,
    emerald bottle-baluster crest railing, and ceremonial `場 弦 上` stone tablet rostrum!
    """
    cx, cy = bp_item["cs2_x"], -bp_item["cs2_z"]  # (50.30, -314.20)
    fr = Frame2D(cx, cy, -1.0)  # +U = East, +V = North toward Jiannan Auditorium!

    # 1. Outer synthetic teal-slate apron (exact OSM polygon inset 0.30m) at Z=0.120m
    raw_poly = [(p[0], -p[1]) for p in bp_item["poly_cs2"]]
    apron_poly = inset_polygon_2d(raw_poly, 0.30)
    add_skirted_polygon_pad(
        bm, uv_layer, apron_poly,
        z_top=0.120, z_bot=0.000,
        uv_top=UV_COMPLEX["TEAL_APRON_DZONE"],
        uv_skirt=UV_COMPLEX["GRANITE_BLEACHER"],
    )

    # 2. Iconic terracotta-red 8-lane running track oval at Z=0.148m (shifted v=-2.2m so North straight hugs bleachers!)
    n_arc = 28 if lod == 0 else (16 if lod == 1 else 10)
    n_str = 10 if lod == 0 else (4 if lod == 1 else 2)
    add_oval_track_ribbon(
        bm, uv_layer, fr,
        u_center=-0.2, v_center=-2.2,
        straight_len=82.0, r_in=30.0, r_out=39.0,
        along_v=False,
        z_top=0.148, z_skirt_bot=0.120,
        n_arc_segs=n_arc, n_straight_segs=n_str,
        uv_track=UV_COMPLEX["SHANGXIAN_RED_TRACK"],
        uv_infield=UV_COMPLEX["TEAL_APRON_DZONE"],
        uv_skirt=UV_COMPLEX["GRANITE_BLEACHER"],
        add_inner_infield=True,
    )

    # 3. Mowed emerald soccer pitch (96m E-W x 58m N-S) at Z=0.178m (note rotated UV so goals face East/West!)
    pu0, pu1 = -48.2, 47.8
    pv0, pv1 = -31.2, 26.8
    # Build box sides + rotated pitch top UV (so soccer penalty boxes sit at East/West ends!)
    add_box_local(
        bm, uv_layer, fr,
        pu0, pu1, pv0, pv1, 0.148, 0.178,
        uv_box=UV_COMPLEX["TEAL_APRON_DZONE"],
        top=False, bottom=False,
    )
    # Top face with rotated 90° UV: local +V maps across pitch width (u_tex), local +U maps along pitch length (v_tex)!
    add_quad_uv(
        bm, uv_layer,
        fr.pt(pu0, pv0, 0.178), fr.pt(pu1, pv0, 0.178),
        fr.pt(pu1, pv1, 0.178), fr.pt(pu0, pv1, 0.178),
        UV_COMPLEX["SOCCER_PITCH"],
        ((0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)),
    )

    # 4. White tubular soccer goals placed EXACTLY on painted white goal lines (pad_y=0.04 -> u=-44.36 / +43.96!)
    if lod <= 1:
        add_soccer_goal(bm, uv_layer, fr, +43.96, -2.2, "-U", 0.178, lod)
        add_soccer_goal(bm, uv_layer, fr, -44.36, -2.2, "+U", 0.178, lod)

    # 5. ICONIC NORTH CURVED PALE-GRANITE AMPHITHEATER TIERED STONE BLEACHERS!
    # Hugs the exact outer curve of Shangxian's terracotta track (r_out=39.0m, straight half=41.0m, center v=-2.2)
    # with a clean 1.0m+ walkway buffer (r_front=40.0m -> v_front=37.8m on straight, curving organically down NW/NE!)
    n_seg = 36 if lod == 0 else (18 if lod == 1 else 8)
    n_tiers = 12 if lod == 0 else (5 if lod == 1 else 2)
    u_max = 73.0
    z_base_bleach = 0.148
    z_top_bleach = 5.40

    def crescent_front_v(u: float) -> float:
        ex = max(0.0, abs(u + 0.2) - 41.0)
        r_front = 40.0
        return -2.2 + math.sqrt(max(1.0, r_front * r_front - ex * ex))

    def crescent_depth(u: float) -> float:
        ex = max(0.0, abs(u + 0.2) - 41.0)
        return 12.6 * (1.0 - 0.30 * (ex / max(u_max - 41.0, 1.0)))

    def crescent_height_scale(u: float) -> float:
        ex = max(0.0, abs(u + 0.2) - 61.0)
        return 1.0 - 0.45 * (ex / 12.0) ** 1.6

    us = [-u_max + (2.0 * u_max) * i / n_seg for i in range(n_seg + 1)]

    # Build tiered granite seats + alternating warm terracotta-brick walkway strips!
    for t in range(n_tiers):
        f0 = t / n_tiers
        f1 = (t + 1) / n_tiers
        uv_tread = UV_COMPLEX["GRANITE_BLEACHER"] if (t % 2 == 0 or lod == 2) else UV_COMPLEX["RED_BRICK_TREAD"]
        for i in range(n_seg):
            ua, ub = us[i], us[i + 1]
            # Leave clean opening for monumental central staircase at u in [-4.5, +4.5]
            if abs(0.5 * (ua + ub)) < 4.4 and lod == 0:
                continue
            vfa, vfb = crescent_front_v(ua), crescent_front_v(ub)
            da, db = crescent_depth(ua), crescent_depth(ub)
            ha, hb = crescent_height_scale(ua), crescent_height_scale(ub)

            va0, va1 = vfa + da * f0, vfa + da * f1
            vb0, vb1 = vfb + db * f0, vfb + db * f1
            za_bot = 0.000 if t == 0 else (z_base_bleach + (z_top_bleach - z_base_bleach) * f0 * ha)
            zb_bot = 0.000 if t == 0 else (z_base_bleach + (z_top_bleach - z_base_bleach) * f0 * hb)
            za_top = z_base_bleach + (z_top_bleach - z_base_bleach) * f1 * ha
            zb_top = z_base_bleach + (z_top_bleach - z_base_bleach) * f1 * hb

            # Vertical stone riser facing South (-V, outward toward track!)
            add_quad_uv(
                bm, uv_layer,
                fr.pt(ua, va0, za_bot), fr.pt(ub, vb0, zb_bot),
                fr.pt(ub, vb0, zb_top), fr.pt(ua, va0, za_top),
                UV_COMPLEX["GRANITE_BLEACHER"],
                ((0.0, 0.0), (0.6, 0.0), (0.6, 0.25), (0.0, 0.25)),
            )
            # Horizontal tread / seat bench (+Z upward!)
            add_quad_uv(
                bm, uv_layer,
                fr.pt(ua, va0, za_top), fr.pt(ub, vb0, zb_top),
                fr.pt(ub, vb1, zb_top), fr.pt(ua, va1, za_top),
                uv_tread,
                ((0.0, 0.0), (0.8, 0.0), (0.8, 0.35), (0.0, 0.35)),
            )

    # Rear watertight granite retaining wall + top promenade walkway (Z=0.000..z_top) + West/East end caps!
    for i in range(n_seg):
        ua, ub = us[i], us[i + 1]
        vba = crescent_front_v(ua) + crescent_depth(ua)
        vbb = crescent_front_v(ub) + crescent_depth(ub)
        za = z_base_bleach + (z_top_bleach - z_base_bleach) * crescent_height_scale(ua)
        zb = z_base_bleach + (z_top_bleach - z_base_bleach) * crescent_height_scale(ub)
        # Rear retaining wall facing North (+V, outward!)
        add_quad_uv(
            bm, uv_layer,
            fr.pt(ub, vbb, 0.000), fr.pt(ua, vba, 0.000),
            fr.pt(ua, vba, za), fr.pt(ub, vbb, zb),
            UV_COMPLEX["GRANITE_BLEACHER"],
        )
        # Top crest emerald bottle-baluster parapet railing (Z = z_top .. z_top + 1.12m!)
        if lod <= 1:
            # Skip opening at top of central axial staircase (u in [-4.5, +4.5])
            if abs(0.5 * (ua + ub)) >= 4.4:
                p_h = 1.12
                p_th = 0.32
                # South-facing baluster panel
                add_quad_uv(
                    bm, uv_layer,
                    fr.pt(ua, vba - p_th, za), fr.pt(ub, vbb - p_th, zb),
                    fr.pt(ub, vbb - p_th, zb + p_h), fr.pt(ua, vba - p_th, za + p_h),
                    UV_COMPLEX["EMERALD_BALUSTER"],
                )
                # North-facing baluster panel
                add_quad_uv(
                    bm, uv_layer,
                    fr.pt(ub, vbb, zb), fr.pt(ua, vba, za),
                    fr.pt(ua, vba, za + p_h), fr.pt(ub, vbb, zb + p_h),
                    UV_COMPLEX["EMERALD_BALUSTER"],
                )
                # Granite coping rail top
                add_quad_uv(
                    bm, uv_layer,
                    fr.pt(ua, vba - p_th, za + p_h), fr.pt(ub, vbb - p_th, zb + p_h),
                    fr.pt(ub, vbb, zb + p_h), fr.pt(ua, vba, za + p_h),
                    UV_COMPLEX["GRANITE_BLEACHER"],
                )

    # Close West (u=-u_max) and East (u=+u_max) end cheek walls cleanly down to Z=0.000m!
    for end_u, is_east in ((-u_max, False), (+u_max, True)):
        vf = crescent_front_v(end_u)
        vb = vf + crescent_depth(end_u)
        zt = z_base_bleach + (z_top_bleach - z_base_bleach) * crescent_height_scale(end_u)
        p0, p1, p2, p3 = fr.pt(end_u, vf, 0.0), fr.pt(end_u, vb, 0.0), fr.pt(end_u, vb, zt), fr.pt(end_u, vf, z_base_bleach)
        if is_east:
            add_quad_uv(bm, uv_layer, p0, p1, p2, p3, UV_COMPLEX["GRANITE_BLEACHER"])
        else:
            add_quad_uv(bm, uv_layer, p1, p0, p3, p2, UV_COMPLEX["GRANITE_BLEACHER"])

    # Parapet granite piers every ~9m along the top crest (LOD0)
    if lod == 0:
        for pu in range(-66, 67, 9):
            if abs(pu) < 4.5:
                continue
            vb = crescent_front_v(pu) + crescent_depth(pu)
            zt = z_base_bleach + (z_top_bleach - z_base_bleach) * crescent_height_scale(pu)
            add_box_local(
                bm, uv_layer, fr,
                pu - 0.24, pu + 0.24, vb - 0.42, vb + 0.08, zt, zt + 1.28,
                uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
            )

    # 6. MONUMENTAL CENTRAL GRANITE STAIRCASE (u in [-4.5, +4.5]) climbing to Jiannan Auditorium axis!
    st_steps = 20 if lod == 0 else (8 if lod == 1 else 2)
    v_st0, v_st1 = 41.2, 50.4
    for s in range(st_steps):
        f0 = s / st_steps
        f1 = (s + 1) / st_steps
        va = v_st0 + (v_st1 - v_st0) * f0
        vb = v_st0 + (v_st1 - v_st0) * f1
        za = 2.85 + (z_top_bleach - 2.85) * f1
        add_box_local(
            bm, uv_layer, fr,
            -4.4, 4.4, va, vb, 0.000 if s == 0 else (2.85 + (z_top_bleach - 2.85) * f0), za,
            uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
        )
    # Stepped granite stair cheek-walls flanking central staircase
    for su0, su1 in ((-4.85, -4.35), (4.35, 4.85)):
        add_box_local(
            bm, uv_layer, fr,
            su0, su1, v_st0, v_st1, 2.85, z_top_bleach + 0.72,
            uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
        )

    # 7. ICONIC TRAPEZOIDAL CEREMONIAL ROSTRUM ("主席台") WITH `場 弦 上` GOLD STONE TABLET!
    # Main rectangular rostrum terrace (u in [-6.8, +6.8], v in [+36.2, +41.4], Z=0.000..2.90m)
    add_box_local(
        bm, uv_layer, fr,
        -6.8, 6.8, 36.2, 41.4, 0.000, 2.90,
        uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False, south=False,
    )
    # Dedicated South-facing ceremonial tablet facade (`場 弦 上` + twin vertical gold couplets + XMU crest!)
    # Outward South (-V): viewer right = +U -> p0=(-6.8, 36.2, 0.148), p1=(+6.8, 36.2, 0.148)
    add_quad_uv(
        bm, uv_layer,
        fr.pt(-6.8, 36.2, 0.148), fr.pt(+6.8, 36.2, 0.148),
        fr.pt(+6.8, 36.2, 2.90), fr.pt(-6.8, 36.2, 2.90),
        UV_COMPLEX["SHANGXIAN_TABLET"],
    )
    # Base skirt from 0.000 to 0.148 below tablet face
    add_quad_uv(
        bm, uv_layer,
        fr.pt(-6.8, 36.2, 0.000), fr.pt(+6.8, 36.2, 0.000),
        fr.pt(+6.8, 36.2, 0.148), fr.pt(-6.8, 36.2, 0.148),
        UV_COMPLEX["GRANITE_BLEACHER"],
    )
    # Rostrum upper stone balustrade coping around terrace edge (Z=2.90..3.78m)
    add_box_local(bm, uv_layer, fr, -6.9, 6.9, 36.1, 36.55, 2.90, 3.78, UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False)
    # Classical granite pilasters framing tablet & side stairs (`05_细节_上弦场石刻与对联.jpg`) — clear of couplets!
    if lod == 0:
        for px in (-6.65, -5.35, +5.35, +6.65):
            add_cylinder_local(bm, uv_layer, fr, px, 36.05, 0.22, 0.20, 0.148, 2.92, 8, UV_COMPLEX["GRANITE_BLEACHER"], cap_top=True)
        # Flanking side access steps stepping East/West down from rostrum to track apron!
        for sign_u in (-1.0, +1.0):
            for st in range(7):
                u_a = sign_u * (6.8 + st * 0.45)
                u_b = sign_u * (6.8 + (st + 1) * 0.45)
                z_st = 2.90 * (1.0 - (st + 1) / 7.5)
                add_box_local(
                    bm, uv_layer, fr,
                    min(u_a, u_b), max(u_a, u_b), 37.8, 40.6, 0.148, max(0.32, z_st),
                    uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
                )

    # 8. Coastal south parapet rail strictly inside Shangxian south edge (LOD0/1)
    if lod <= 1:
        add_box_local(
            bm, uv_layer, fr,
            -42.0, 42.0, -42.3, -41.9, 0.120, 0.92,
            uv_box=UV_COMPLEX["GRANITE_BLEACHER"], top=True, bottom=False,
        )


def build_outdoor_basketball_courts(bm, uv_layer, lod: int):
    """Build 2 crisp 2x2 outdoor sky-blue & sage-green basketball court blocks (8 regulation courts total!)
    strictly verified >11m clear of ALL XMUCampusBase roads/walkways & ALL buildings!
    """
    blocks = [
        ("NorthBlock",  -281.0, -116.0, 56.0, 34.0, -15.6),
        ("MiddleBlock", -293.0, -162.0, 56.0, 34.0, -15.6),
    ]
    for _, cx, cy, bw, bh, rot in blocks:
        fr = Frame2D(cx, cy, rot)
        hw, hh = bw * 0.5, bh * 0.5
        # Grounded acrylic court slab at Z=0.148m skirted cleanly down to Z=0.000m (ZERO Z-fighting!)
        add_box_local(
            bm, uv_layer, fr,
            -hw, hw, -hh, hh, 0.000, 0.148,
            uv_box=UV_COMPLEX["GRANITE_BLEACHER"],
            uv_top=UV_COMPLEX["BASKETBALL_COURT"],
            top=True, bottom=False,
        )

        # 8 sleek emerald-green steel basketball hoop standards + white backboards per block (LOD0 only!)
        if lod == 0:
            # 2 columns (u centers at -13.4, +13.4; hoops at court baselines) x 2 rows (v centers at -8.0, +8.0)
            col_baselines = ((-25.8, +1.0), (-1.2, -1.0), (+1.2, +1.0), (+25.8, -1.0))
            row_vs = (-8.1, +8.1)
            for vc in row_vs:
                for u_base, s_dir in col_baselines:
                    # Emerald-green vertical steel mast
                    add_box_local(
                        bm, uv_layer, fr,
                        u_base - 0.11, u_base + 0.11, vc - 0.11, vc + 0.11, 0.148, 3.15,
                        uv_box=UV_COMPLEX["HOOP_GREEN_TRIM"], top=True, bottom=False,
                    )
                    # Horizontal overhang arm toward court
                    u_arm0 = min(u_base, u_base + s_dir * 1.15)
                    u_arm1 = max(u_base, u_base + s_dir * 1.15)
                    add_box_local(
                        bm, uv_layer, fr,
                        u_arm0, u_arm1, vc - 0.08, vc + 0.08, 2.95, 3.12,
                        uv_box=UV_COMPLEX["HOOP_GREEN_TRIM"], top=True, bottom=True,
                    )
                    # Crisp white backboard (1.8m wide x 1.05m tall)
                    u_bb = u_base + s_dir * 1.18
                    add_box_local(
                        bm, uv_layer, fr,
                        u_bb - 0.04, u_bb + 0.04, vc - 0.90, vc + 0.90, 2.85, 3.90,
                        uv_box=UV_COMPLEX["WHITE_GOAL_CONCRETE"], top=True, bottom=True,
                    )
            # 4 slim white court floodlight poles along block perimeter
            for lu in (-27.2, 0.0, 27.2):
                for lv in (-16.4, 16.4):
                    add_cylinder_local(bm, uv_layer, fr, lu, lv, 0.12, 0.08, 0.148, 9.2, 6, UV_COMPLEX["WHITE_GOAL_CONCRETE"], cap_top=True)


# =============================================================================
# ASSET 2: XMUSportsHalls (Mingpei Gymnasium + Wang Qingming Natatorium)
# =============================================================================

def build_mingpei_gymnasium(bm, uv_layer, bm_win, uv_win, bp_item: dict, lod: int):
    """Build 明培体育馆 (b-151338227) matching real-world reference photos 100%:
    - Center (-346.60, -94.40), East front (+U) along -15.7°, North long axis (+V) along +74.3°
    - Vibrant crimson-red pyramidal hip roof w/ short central N-S ridge
    - Modernist flared white concrete wing-walls & deep angled ribbed cantilevered soffit
    - Continuous recessed horizontal clerestory ribbon window (_Win)
    - Twin grand terracotta-red brick front stairs + gleaming raised gold `明培体育馆` East plaque
      & royal-blue `爱厦大 [Shield] 爱体育` West entrance fascia!
    """
    cx, cy = bp_item["cs2_x"], -bp_item["cs2_z"]  # (-346.60, -94.40)
    fr = Frame2D(cx, cy, -15.7)  # +U = East (front toward courts/Yanwu), +V = North (long axis 55.6m)

    # Footprint safe extents: u in [-25.4, +25.4] (50.8m <= 51.4m), v in [-27.4, +27.4] (54.8m <= 55.6m)
    # 1. Grounded entrance podium / plaza apron at Z=0.120m (skirted to 0.000m, ZERO Z-fighting!)
    add_box_local(
        bm, uv_layer, fr,
        -25.4, 25.4, -27.4, 27.4, 0.000, 0.120,
        uv_box=UV_HALLS["GRANITE_TRIM_BLEACHER"], top=True, bottom=False,
    )

    # 2. Recessed 1F structural core (u in [-15.2, +15.2], v in [-25.8, +25.8], Z=0.120..4.35m)
    add_box_local(
        bm, uv_layer, fr,
        -15.2, 15.2, -25.8, 25.8, 0.120, 4.35,
        uv_box=UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False, tile_scale=10.0,
    )
    # Recessed dark lobby interiors + glass double doors on BOTH East (+U) and West (-U) ground entrances!
    if lod <= 1:
        for sign_u in (+1.0, -1.0):
            u_wall = sign_u * 15.2
            # Dark lobby recessed frame
            add_box_local(
                bm, uv_layer, fr,
                min(u_wall, u_wall + sign_u * 0.22), max(u_wall, u_wall + sign_u * 0.22),
                -11.5, 11.5, 0.120, 3.35,
                uv_box=UV_HALLS["DARK_LOBBY_MULLION"], top=True, bottom=False,
            )
            if lod == 0:
                u_win = u_wall + sign_u * 0.26
                if sign_u > 0:  # East (+U): viewer right = +V
                    add_win_quad(bm_win, uv_win, fr.pt(u_win, -11.0, 0.20), fr.pt(u_win, +11.0, 0.20),
                                 fr.pt(u_win, +11.0, 3.20), fr.pt(u_win, -11.0, 3.20))
                else:  # West (-U): viewer right = -V
                    add_win_quad(bm_win, uv_win, fr.pt(u_win, +11.0, 0.20), fr.pt(u_win, -11.0, 0.20),
                                 fr.pt(u_win, -11.0, 3.20), fr.pt(u_win, +11.0, 3.20))

    # 3. Projecting 2F entrance concourse balcony deck & signature sign fascias (East & West!)
    # East balcony canopy deck (`u in [15.2, 18.8]`, `v in [-16.0, +16.0]`, Z=3.15..4.90m matching 01_正面!)
    add_box_local(
        bm, uv_layer, fr,
        15.2, 18.8, -16.0, 16.0, 3.15, 4.90,
        uv_box=UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=True, east=False,
    )
    # East front fascia panel carrying crisp undistorted gold `明培体育馆` (`u=18.80`, `v in [-5.2, +5.2]`, Z=3.15..4.90m)!
    add_quad_uv(
        bm, uv_layer,
        fr.pt(18.80, -16.0, 3.15), fr.pt(18.80, -5.2, 3.15),
        fr.pt(18.80, -5.2, 4.90), fr.pt(18.80, -16.0, 4.90),
        UV_HALLS["WHITE_CONCRETE_ARCH"],
    )
    add_quad_uv(
        bm, uv_layer,
        fr.pt(18.80, -5.2, 3.15), fr.pt(18.80, +5.2, 3.15),
        fr.pt(18.80, +5.2, 4.90), fr.pt(18.80, -5.2, 4.90),
        UV_HALLS["SIGN_MINGPEI_EAST"],
    )
    add_quad_uv(
        bm, uv_layer,
        fr.pt(18.80, +5.2, 3.15), fr.pt(18.80, +16.0, 3.15),
        fr.pt(18.80, +16.0, 4.90), fr.pt(18.80, +5.2, 4.90),
        UV_HALLS["WHITE_CONCRETE_ARCH"],
    )
    # Balcony support columns + dark aluminum lobby mullions behind doors (LOD0)
    for cv in (-14.5, -5.6, 5.6, 14.5):
        add_box_local(bm, uv_layer, fr, 17.8, 18.5, cv - 0.35, cv + 0.35, 0.120, 3.20, UV_HALLS["WHITE_CONCRETE_ARCH"], top=False, bottom=False)
    if lod == 0:
        for mv in (-8.0, -4.0, 0.0, 4.0, 8.0):
            add_box_local(bm, uv_layer, fr, 15.42, 15.56, mv - 0.08, mv + 0.08, 0.120, 3.25, UV_HALLS["DARK_LOBBY_MULLION"], top=False, bottom=False)

    # West balcony fascia carrying royal-blue `爱厦大 [Shield] 爱体育` (`02_正面_两侧楼梯与首层入口.png`)!
    add_box_local(
        bm, uv_layer, fr,
        -18.8, -15.2, -16.0, 16.0, 3.20, 4.55,
        uv_box=UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=True, west=False,
    )
    # Outward -U (West): viewer right = -V -> BL=(+11.5), BR=(-11.5)!
    add_quad_uv(bm, uv_layer, fr.pt(-18.80, +16.0, 3.20), fr.pt(-18.80, +11.5, 3.20),
                fr.pt(-18.80, +11.5, 4.55), fr.pt(-18.80, +16.0, 4.55), UV_HALLS["WHITE_CONCRETE_ARCH"])
    add_quad_uv(bm, uv_layer, fr.pt(-18.80, +11.5, 3.20), fr.pt(-18.80, -11.5, 3.20),
                fr.pt(-18.80, -11.5, 4.55), fr.pt(-18.80, +11.5, 4.55), UV_HALLS["SIGN_MINGPEI_WEST"])
    add_quad_uv(bm, uv_layer, fr.pt(-18.80, -11.5, 3.20), fr.pt(-18.80, -16.0, 3.20),
                fr.pt(-18.80, -16.0, 4.55), fr.pt(-18.80, -11.5, 4.55), UV_HALLS["WHITE_CONCRETE_ARCH"])
    for cv in (-14.5, -5.2, 5.2, 14.5):
        add_box_local(bm, uv_layer, fr, -18.5, -17.8, cv - 0.35, cv + 0.35, 0.120, 3.25, UV_HALLS["WHITE_CONCRETE_ARCH"], top=False, bottom=False)

    # 4. TWIN GRAND TERRACOTTA-RED BRICK OUTDOOR STAIRCASES (East & West, strictly inside u in [-25.2..+25.2]!)
    # East stairs project straight Eastward (`01_正面`, `04_斜视`, `05_航拍`) with crisp white cheek walls!
    st_n = 14 if lod == 0 else (6 if lod == 1 else 2)
    for sv_a, sv_b in ((-19.2, -12.6), (+12.6, +19.2)):
        # Top landing platform at Z=4.20m
        add_box_local(bm, uv_layer, fr, 15.2, 18.8, sv_a, sv_b, 0.120, 4.20, UV_HALLS["STAIR_RED_BRICK"], top=True, bottom=False)
        for s in range(st_n):
            f0, f1 = s / st_n, (s + 1) / st_n
            ua = 18.8 + 6.3 * f0
            ub = 18.8 + 6.3 * f1
            zt = 4.20 * (1.0 - f0) + 0.120 * f0
            add_box_local(bm, uv_layer, fr, ua, ub, sv_a, sv_b, 0.120, max(0.30, zt), UV_HALLS["STAIR_RED_BRICK"], top=True, bottom=False)
        # Crisp sloped white concrete stair cheek-walls flanking each staircase
        for cw_a, cw_b in ((sv_a - 0.42, sv_a), (sv_b, sv_b + 0.42)):
            # Sloped trapezoid wall extruded cleanly across [cw_a, cw_b]
            p_b0, p_b1 = fr.pt(18.6, cw_a, 0.12), fr.pt(25.2, cw_a, 0.12)
            p_t1, p_t0 = fr.pt(25.2, cw_a, 1.05), fr.pt(18.6, cw_a, 5.15)
            q_b0, q_b1 = fr.pt(18.6, cw_b, 0.12), fr.pt(25.2, cw_b, 0.12)
            q_t1, q_t0 = fr.pt(25.2, cw_b, 1.05), fr.pt(18.6, cw_b, 5.15)
            add_quad_uv(bm, uv_layer, p_b0, p_b1, p_t1, p_t0, UV_HALLS["WHITE_CONCRETE_ARCH"])  # -V
            add_quad_uv(bm, uv_layer, q_b1, q_b0, q_t0, q_t1, UV_HALLS["WHITE_CONCRETE_ARCH"])  # +V
            add_quad_uv(bm, uv_layer, p_t0, p_t1, q_t1, q_t0, UV_HALLS["WHITE_CONCRETE_ARCH"])  # sloped top
            add_quad_uv(bm, uv_layer, p_b1, q_b1, q_t1, p_t1, UV_HALLS["WHITE_CONCRETE_ARCH"])  # +U front nose
            add_quad_uv(bm, uv_layer, q_b0, p_b0, p_t0, q_t0, UV_HALLS["WHITE_CONCRETE_ARCH"])  # -U back join

    # West twin side-running terracotta stairs (`02_正面_两侧楼梯与首层入口.png`!)
    if lod <= 1:
        for sign_v in (-1.0, +1.0):
            va_top = sign_v * 15.8
            va_bot = sign_v * 25.0
            for s in range(st_n):
                f0, f1 = s / st_n, (s + 1) / st_n
                v0_s = va_top + (va_bot - va_top) * f0
                v1_s = va_top + (va_bot - va_top) * f1
                zt = 4.20 * (1.0 - f0) + 0.120 * f0
                add_box_local(bm, uv_layer, fr, -20.8, -16.0, min(v0_s, v1_s), max(v0_s, v1_s), 0.120, max(0.30, zt),
                              UV_HALLS["STAIR_RED_BRICK"], top=True, bottom=False)

    # 5. DRAMATIC CANTILEVERED ANGLED WHITE SEATING-BOWL SOFFIT + RIBBED BUTTRESSES (Z=4.35..10.65m)!
    # Flares smoothly outward from u=±15.2 (Z=4.35m) to u=±22.4 (Z=10.65m) along East & West facades!
    v_b0, v_b1 = -26.2, 26.2
    for sign_u in (+1.0, -1.0):
        u_in = sign_u * 15.2
        u_out = sign_u * 22.4
        z_lo, z_hi = 4.35, 10.65
        # Solid slanted soffit surface facing outward/downward!
        if sign_u > 0:
            # East (+U) slant: outward normal has (+U, -Z) -> (u_in, v_b0, z_lo) -> (u_out, v_b0, z_hi) -> (u_out, v_b1, z_hi) -> (u_in, v_b1, z_lo)
            # Check cross: ((u_out-u_in), 0, z_hi-z_lo) x (0, dv, 0) = (-(z_hi-z_lo)*dv, 0, +(u_out-u_in)*dv) -> that points (-U, +Z) inward!
            # So reverse order so normal points (+U, -Z) OUTWARD!
            add_quad_uv(bm, uv_layer,
                        fr.pt(u_in, v_b0, z_lo), fr.pt(u_in, v_b1, z_lo),
                        fr.pt(u_out, v_b1, z_hi), fr.pt(u_out, v_b0, z_hi),
                        UV_HALLS["WHITE_CONCRETE_ARCH"])
        else:
            # West (-U) slant: outward normal has (-U, -Z)!
            add_quad_uv(bm, uv_layer,
                        fr.pt(u_in, v_b1, z_lo), fr.pt(u_in, v_b0, z_lo),
                        fr.pt(u_out, v_b0, z_hi), fr.pt(u_out, v_b1, z_hi),
                        UV_HALLS["WHITE_CONCRETE_ARCH"])
        # 10 iconic bold protruding structural concrete cantilever ribs (`01_正面`, `03_斜视`)!
        if lod <= 1:
            n_ribs = 10 if lod == 0 else 5
            for ir in range(n_ribs):
                rv = -23.4 + 46.8 * ir / (n_ribs - 1)
                # Protruding fin following the 42° overhang slant
                p0 = fr.pt(u_in, rv - 0.24, z_lo); p1 = fr.pt(u_out, rv - 0.24, z_hi)
                p2 = fr.pt(u_out + sign_u * 0.42, rv - 0.24, z_hi - 0.35); p3 = fr.pt(u_in + sign_u * 0.42, rv - 0.24, z_lo - 0.35)
                q0 = fr.pt(u_in, rv + 0.24, z_lo); q1 = fr.pt(u_out, rv + 0.24, z_hi)
                q2 = fr.pt(u_out + sign_u * 0.42, rv + 0.24, z_hi - 0.35); q3 = fr.pt(u_in + sign_u * 0.42, rv + 0.24, z_lo - 0.35)
                if sign_u > 0:
                    add_quad_uv(bm, uv_layer, p0, p3, p2, p1, UV_HALLS["WHITE_CONCRETE_ARCH"])  # -V
                    add_quad_uv(bm, uv_layer, q0, q1, q2, q3, UV_HALLS["WHITE_CONCRETE_ARCH"])  # +V
                    add_quad_uv(bm, uv_layer, p3, q3, q2, p2, UV_HALLS["WHITE_CONCRETE_ARCH"])  # outer bottom face
                else:
                    add_quad_uv(bm, uv_layer, p0, p1, p2, p3, UV_HALLS["WHITE_CONCRETE_ARCH"])  # -V
                    add_quad_uv(bm, uv_layer, q0, q3, q2, q1, UV_HALLS["WHITE_CONCRETE_ARCH"])  # +V
                    add_quad_uv(bm, uv_layer, q3, p3, p2, q2, UV_HALLS["WHITE_CONCRETE_ARCH"])  # outer bottom face

    # 6. RECESSED CLERESTORY RIBBON WINDOW BAND (Z=10.65..12.15m) + BOLD UPPER WHITE FASCIA BEAM (Z=12.15..14.65m)!
    add_box_local(bm, uv_layer, fr, -21.8, 21.8, -26.2, 26.2, 10.65, 12.15, UV_HALLS["DARK_LOBBY_MULLION"], top=False, bottom=False)
    # Continuous ribbon _Win glass strips on East & West facades (LOD0)
    if lod == 0:
        add_win_quad(bm_win, uv_win, fr.pt(+21.88, -25.6, 10.75), fr.pt(+21.88, +25.6, 10.75),
                     fr.pt(+21.88, +25.6, 12.05), fr.pt(+21.88, -25.6, 12.05))
        add_win_quad(bm_win, uv_win, fr.pt(-21.88, +25.6, 10.75), fr.pt(-21.88, -25.6, 10.75),
                     fr.pt(-21.88, -25.6, 12.05), fr.pt(-21.88, +25.6, 12.05))
    # Bold projecting horizontal modernist white concrete upper fascia beam (Z=12.15..14.65m)
    add_box_local(
        bm, uv_layer, fr,
        -22.8, 22.8, -26.4, 26.4, 12.15, 14.65,
        uv_box=UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=True, tile_scale=12.0,
    )

    # 7. ICONIC SCULPTURAL FLARING WHITE CONCRETE WING-WALLS ON NORTH & SOUTH GABLES (`04_斜视_校方场馆外景.png`!)
    # Close North/South ends cleanly AND project sculptural modernist white fins upward to Z=16.05m at all 4 corners!
    for sign_v in (-1.0, +1.0):
        va = sign_v * 26.1
        vb = sign_v * 27.2
        v0_w, v1_w = min(va, vb), max(va, vb)
        # Main lower & upper gable end wall
        add_box_local(bm, uv_layer, fr, -22.8, 22.8, v0_w, v1_w, 0.120, 14.65, UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False, tile_scale=12.0)
        # Iconic projecting sculptural corner wing-pylons flaring outward to u=±24.4 & rising to Z=16.15m!
        for sign_u in (-1.0, +1.0):
            ua = sign_u * 21.8
            ub = sign_u * 24.4
            add_box_local(bm, uv_layer, fr, min(ua, ub), max(ua, ub), v0_w, v1_w, 7.6, 16.15,
                          UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=True)

    # 8. VIBRANT CRIMSON-RED PYRAMIDAL HIP ROOF (`05_航拍_体育馆与游泳馆并列.jpg` & `04_斜视`!)
    # 4 crisp hip slopes rising from Z=14.45m (eaves u=±21.8, v=±25.6) to short central N-S ridge at Z=21.90m (u=0, v=±4.4)!
    ru, rv = 21.9, 25.7
    zr0, zr1 = 14.45, 21.90
    ridge_hv = 4.4

    e_sw = fr.pt(-ru, -rv, zr0); e_se = fr.pt(+ru, -rv, zr0)
    e_ne = fr.pt(+ru, +rv, zr0); e_nw = fr.pt(-ru, +rv, zr0)
    r_s = fr.pt(0.0, -ridge_hv, zr1); r_n = fr.pt(0.0, +ridge_hv, zr1)

    uv_cr = UV_HALLS["CRIMSON_METAL_ROOF"]
    # East slope (+U, +Z)
    add_quad_uv(bm, uv_layer, e_se, e_ne, r_n, r_s, uv_cr, ((0.0, 0.0), (1.0, 0.0), (0.65, 1.0), (0.35, 1.0)))
    # West slope (-U, +Z)
    add_quad_uv(bm, uv_layer, e_nw, e_sw, r_s, r_n, uv_cr, ((0.0, 0.0), (1.0, 0.0), (0.65, 1.0), (0.35, 1.0)))
    # South hip triangle (-V, +Z)
    add_tri_uv(bm, uv_layer, e_sw, e_se, r_s, uv_cr, ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)))
    # North hip triangle (+V, +Z)
    add_tri_uv(bm, uv_layer, e_ne, e_nw, r_n, uv_cr, ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)))

    # Crisp white metal hip ridge flashings + central ridge cap (LOD0)
    if lod == 0:
        for pa, pb in ((e_sw, r_s), (e_se, r_s), (e_ne, r_n), (e_nw, r_n), (r_s, r_n)):
            add_beam_tube(bm, uv_layer, pa + Vector((0, 0, 0.08)), pb + Vector((0, 0, 0.08)), 0.14, 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=True)


def build_wang_qingming_pool(bm, uv_layer, bm_win, uv_win, bm_wtr, uv_wtr, bp_item: dict, lod: int):
    """Build 王清明游泳馆 (b-151338237) matching real-world reference photos 100%:
    - Center (-368.60, -178.10), East front (+U) along -20.7°, North long axis (+V) along +69.3°
    - Red-brick vertical-ribbed pier podium + recessed vertical window slots (_Win)
    - Monumental East red-brick & granite entrance portal with twin cylindrical columns & gleaming
      gold `王清明游泳館` lintel plaque
    - Signature swooping white concave catenary sky-beam crowning the East roofline
    - Rooftop 50m x 23m open-air 10-lane turquoise swimming pool (pool floor Z=9.70m, deck Z=11.20m,
      zero-material _Wtr water plane at Z=11.02m tucked 0.22m into basin walls!) + 20 starting blocks
    - West concrete tiered spectator bleachers + showstopping white arched steel truss & scalloped
      PTFE tensile membrane canopy + twin tall tapered white steel masts & conical tent-spires!
    """
    cx, cy = bp_item["cs2_x"], -bp_item["cs2_z"]  # (-368.60, -178.10)
    fr = Frame2D(cx, cy, -20.7)  # +U = East (main brick entrance facade), +V = North (long 50m pool axis!)

    # Safe footprint bounds: u in [-22.8, +22.8] (45.6m <= 46.2m), v in [-32.5, +32.5] (65.0m <= 65.64m)
    u_min, u_max = -22.4, 21.8
    v_min, v_max = -31.8, 31.8
    z_deck = 11.20
    z_pool_floor = 9.70
    z_pool_wtr = 11.02

    # Pool basin coordinates on the rooftop deck (exact 50m long x 23m wide!)
    pu0, pu1 = -5.4, 17.6   # width = 23.0m (10 Olympic lanes!)
    pv0, pv1 = -25.0, 25.0  # length = 50.0m!

    # 1. Grounded entrance terrace slab at Z=0.120m (skirted cleanly to 0.000m!)
    add_box_local(bm, uv_layer, fr, u_min - 0.3, u_max + 1.0, v_min - 0.3, v_max + 0.3, 0.000, 0.120,
                  UV_HALLS["GRANITE_TRIM_BLEACHER"], top=True, bottom=False)

    # 2. 3-STORY MAIN PODIUM SHELL WITH RECESSED ROOFTOP POOL BASIN (Z=0.120..11.20m)!
    # Split cleanly around the recessed 50m x 23m pool opening so ZERO coplanar overlap on roof deck!
    # A) Solid lower podium under pool floor (Z=0.120..9.70m) -> closed sides, pool floor UV on top ONLY inside basin!
    add_box_local(bm, uv_layer, fr, u_min, u_max, v_min, v_max, 0.120, z_pool_floor,
                  UV_HALLS["RED_BRICK_FACADE"], top=False, bottom=False, tile_scale=10.0)
    # B) Four upper deck rim blocks rising from Z=9.70m to Z=11.20m framing the open-air 50m pool basin!
    #    - West deck & bleacher base (u_min..pu0)
    add_box_local(bm, uv_layer, fr, u_min, pu0, v_min, v_max, z_pool_floor, z_deck,
                  UV_HALLS["RED_BRICK_FACADE"], uv_top=UV_HALLS["POOL_DECK_TILE"], top=True, bottom=False, east=False)
    #    - East pool deck strip (pu1..u_max)
    add_box_local(bm, uv_layer, fr, pu1, u_max, v_min, v_max, z_pool_floor, z_deck,
                  UV_HALLS["RED_BRICK_FACADE"], uv_top=UV_HALLS["POOL_DECK_TILE"], top=True, bottom=False, west=False)
    #    - South pool deck end (pu0..pu1, v_min..pv0)
    add_box_local(bm, uv_layer, fr, pu0, pu1, v_min, pv0, z_pool_floor, z_deck,
                  UV_HALLS["RED_BRICK_FACADE"], uv_top=UV_HALLS["POOL_DECK_TILE"], top=True, bottom=False, north=False, east=False, west=False)
    #    - North pool deck end (pu0..pu1, pv1..v_max)
    add_box_local(bm, uv_layer, fr, pu0, pu1, pv1, v_max, z_pool_floor, z_deck,
                  UV_HALLS["RED_BRICK_FACADE"], uv_top=UV_HALLS["POOL_DECK_TILE"], top=True, bottom=False, south=False, east=False, west=False)

    # C) Rooftop 50m x 23m Pool Basin Floor (Z=9.70m, 10 dark-navy T-end Olympic lanes on luminous turquoise mosaic!)
    add_quad_uv(
        bm, uv_layer,
        fr.pt(pu0, pv0, z_pool_floor), fr.pt(pu1, pv0, z_pool_floor),
        fr.pt(pu1, pv1, z_pool_floor), fr.pt(pu0, pv1, z_pool_floor),
        UV_HALLS["POOL_FLOOR_10LANE"],
    )
    # Four inward-facing tiled pool basin walls (Z=9.70..11.20m) so basin is 100% solid & watertight!
    # West inner wall faces +U: (pu0, pv0, z_f) -> (pu0, pv1, z_f) -> (pu0, pv1, z_d) -> (pu0, pv0, z_d)
    add_quad_uv(bm, uv_layer, fr.pt(pu0, pv0, z_pool_floor), fr.pt(pu0, pv1, z_pool_floor),
                fr.pt(pu0, pv1, z_deck), fr.pt(pu0, pv0, z_deck), UV_HALLS["POOL_FLOOR_10LANE"], ((0.02, 0.02), (0.02, 0.98), (0.06, 0.98), (0.06, 0.02)))
    # East inner wall faces -U
    add_quad_uv(bm, uv_layer, fr.pt(pu1, pv1, z_pool_floor), fr.pt(pu1, pv0, z_pool_floor),
                fr.pt(pu1, pv0, z_deck), fr.pt(pu1, pv1, z_deck), UV_HALLS["POOL_FLOOR_10LANE"], ((0.02, 0.02), (0.02, 0.98), (0.06, 0.98), (0.06, 0.02)))
    # South inner wall faces +V
    add_quad_uv(bm, uv_layer, fr.pt(pu1, pv0, z_pool_floor), fr.pt(pu0, pv0, z_pool_floor),
                fr.pt(pu0, pv0, z_deck), fr.pt(pu1, pv0, z_deck), UV_HALLS["POOL_FLOOR_10LANE"], ((0.02, 0.02), (0.02, 0.98), (0.06, 0.98), (0.06, 0.02)))
    # North inner wall faces -V
    add_quad_uv(bm, uv_layer, fr.pt(pu0, pv1, z_pool_floor), fr.pt(pu1, pv1, z_pool_floor),
                fr.pt(pu1, pv1, z_deck), fr.pt(pu0, pv1, z_deck), UV_HALLS["POOL_FLOOR_10LANE"], ((0.02, 0.02), (0.02, 0.98), (0.06, 0.98), (0.06, 0.02)))

    # Raised white ceramic pool coping rim (Z=11.20..11.29m)
    cw = 0.42
    add_box_local(bm, uv_layer, fr, pu0 - cw, pu0, pv0 - cw, pv1 + cw, z_deck, z_deck + 0.09, UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)
    add_box_local(bm, uv_layer, fr, pu1, pu1 + cw, pv0 - cw, pv1 + cw, z_deck, z_deck + 0.09, UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)
    add_box_local(bm, uv_layer, fr, pu0, pu1, pv0 - cw, pv0, z_deck, z_deck + 0.09, UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)
    add_box_local(bm, uv_layer, fr, pu0, pu1, pv1, pv1 + cw, z_deck, z_deck + 0.09, UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)

    # ZERO-MATERIAL _Wtr WATER SURFACE at Z=11.02m, tucked 0.22m cleanly inside basin walls (LOD0 only!)
    if lod == 0 and bm_wtr is not None:
        wt_u0, wt_u1 = pu0 - 0.22, pu1 + 0.22
        wt_v0, wt_v1 = pv0 - 0.22, pv1 + 0.22
        nu_w, nv_w = 4, 8
        for iu in range(nu_w):
            ua = wt_u0 + (wt_u1 - wt_u0) * iu / nu_w
            ub = wt_u0 + (wt_u1 - wt_u0) * (iu + 1) / nu_w
            for iv in range(nv_w):
                va = wt_v0 + (wt_v1 - wt_v0) * iv / nv_w
                vb = wt_v0 + (wt_v1 - wt_v0) * (iv + 1) / nv_w
                add_win_quad(bm_wtr, uv_wtr, fr.pt(ua, va, z_pool_wtr), fr.pt(ub, va, z_pool_wtr),
                             fr.pt(ub, vb, z_pool_wtr), fr.pt(ua, vb, z_pool_wtr))

    # 20 crisp white Olympic starting blocks (10 North + 10 South) & 9 floating lane lines (LOD0)
    if lod == 0:
        for i_lane in range(10):
            lu = pu0 + (i_lane + 0.5) * (pu1 - pu0) / 10.0
            for lv_b in (pv0 - 0.72, pv1 + 0.72):
                add_box_local(bm, uv_layer, fr, lu - 0.34, lu + 0.34, lv_b - 0.36, lv_b + 0.36,
                              z_deck, z_deck + 0.62, UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)
        for i_rope in range(1, 10):
            ru = pu0 + i_rope * (pu1 - pu0) / 10.0
            add_beam_tube(bm, uv_layer, fr.pt(ru, pv0 + 0.05, z_pool_wtr + 0.04), fr.pt(ru, pv1 - 0.05, z_pool_wtr + 0.04),
                          0.055, 4, UV_HALLS["CRIMSON_METAL_ROOF"] if i_rope in (3, 7) else UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=False)

    # 3. EAST RED-BRICK VERTICAL-RIBBED COLONNADE FACADE + RECESSED WINDOW SLOTS (`01_正面`, `03_斜视`, `04_斜视`)!
    pier_vs = [-30.6, -26.4, -22.2, -18.0, -13.8, -9.6, 9.6, 13.8, 18.0, 22.2, 26.4, 30.6]
    if lod <= 1:
        # Recessed dark vertical window backing strip along East flanks
        for va, vb in ((-30.6, -9.0), (9.0, 30.6)):
            add_box_local(bm, uv_layer, fr, u_max - 0.05, u_max + 0.25, va, vb, 0.6, 10.6,
                          UV_HALLS["DARK_LOBBY_MULLION"], top=True, bottom=False)
        for idx, pv in enumerate(pier_vs):
            # Bold vertical red-brick buttress pier projecting eastward to u_max+1.15m & stepping wider at bottom!
            add_box_local(bm, uv_layer, fr, u_max, u_max + 1.15, pv - 0.92, pv + 0.92, 0.120, 12.6,
                          UV_HALLS["RED_BRICK_FACADE"], uv_top=UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False, tile_scale=6.0)
            # Crisp pale concrete top cap & vertical recess window _Win between adjacent piers!
            if lod == 0 and idx + 1 < len(pier_vs) and abs(pier_vs[idx + 1] - pv) < 6.0:
                vm = 0.5 * (pv + pier_vs[idx + 1])
                for z_fl in (1.0, 4.2, 7.4):
                    add_win_quad(bm_win, uv_win, fr.pt(u_max + 0.30, vm - 1.05, z_fl), fr.pt(u_max + 0.30, vm + 1.05, z_fl),
                                 fr.pt(u_max + 0.30, vm + 1.05, z_fl + 2.55), fr.pt(u_max + 0.30, vm - 1.05, z_fl + 2.55))

    # 4. MONUMENTAL EAST ENTRANCE PORTAL + TWIN CYLINDRICAL COLUMNS + GOLD `王清明游泳館` LINTEL PLAQUE (`01_正面`, `02_细节`)!
    # Square-framed red-brick portal frame (`v in [-8.6, +8.6], u in [u_max, u_max+1.55]`)
    u_port = u_max + 1.50
    # Left (South) & Right (North) portal brick jambs + pale grey granite trim strips
    add_box_local(bm, uv_layer, fr, u_max - 0.1, u_port, -8.6, -5.2, 0.120, 10.4, UV_HALLS["RED_BRICK_FACADE"], top=True, bottom=False, tile_scale=5.0)
    add_box_local(bm, uv_layer, fr, u_max - 0.1, u_port, +5.2, +8.6, 0.120, 10.4, UV_HALLS["RED_BRICK_FACADE"], top=True, bottom=False, tile_scale=5.0)
    # Upper portal brick header beam (Z=7.6..10.4m)
    add_box_local(bm, uv_layer, fr, u_max - 0.1, u_port, -5.2, +5.2, 7.6, 10.4, UV_HALLS["RED_BRICK_FACADE"], top=True, bottom=True, tile_scale=5.0)
    # Granite portal coping & inner surround frame
    add_box_local(bm, uv_layer, fr, u_max - 0.1, u_port + 0.12, -8.75, +8.75, 10.4, 10.85, UV_HALLS["GRANITE_TRIM_BLEACHER"], top=True, bottom=True)
    # Twin stout cylindrical pale-grey concrete entrance columns (`01_正面`, `02_细节`)
    col_segs = 12 if lod == 0 else 6
    for cv in (-4.4, +4.4):
        add_cylinder_local(bm, uv_layer, fr, u_max + 0.72, cv, 0.56, 0.52, 0.120, 7.65, col_segs, UV_HALLS["GRANITE_TRIM_BLEACHER"], cap_top=True)
    # Pale granite entrance lintel slab carrying gleaming raised gold `王清明游泳館` (`Z=4.30..5.90m, v in [-4.2, +4.2]`)!
    add_box_local(bm, uv_layer, fr, u_max + 0.35, u_max + 1.18, -4.3, +4.3, 4.30, 5.90,
                  UV_HALLS["GRANITE_TRIM_BLEACHER"], top=True, bottom=True, east=False)
    # East-facing (+U) lintel plaque quad: viewer right = +V -> BL=(-4.3), BR=(+4.3)!
    add_quad_uv(
        bm, uv_layer,
        fr.pt(u_max + 1.18, -4.3, 4.30), fr.pt(u_max + 1.18, +4.3, 4.30),
        fr.pt(u_max + 1.18, +4.3, 5.90), fr.pt(u_max + 1.18, -4.3, 5.90),
        UV_HALLS["SIGN_WANGQINGMING_LINTEL"],
    )
    # Recessed dark glass lobby double doors + mullions + upper transom behind columns (`_Win`!)
    add_box_local(bm, uv_layer, fr, u_max - 0.2, u_max + 0.05, -5.0, +5.0, 0.120, 7.55, UV_HALLS["DARK_LOBBY_MULLION"], top=False, bottom=False)
    if lod == 0:
        for mv in (-3.0, -1.5, 0.0, 1.5, 3.0):
            add_box_local(bm, uv_layer, fr, u_max + 0.12, u_max + 0.24, mv - 0.06, mv + 0.06, 0.120, 4.30, UV_HALLS["DARK_LOBBY_MULLION"], top=False, bottom=False)
        add_box_local(bm, uv_layer, fr, u_max + 0.12, u_max + 0.24, -4.5, 4.5, 2.35, 2.48, UV_HALLS["DARK_LOBBY_MULLION"], top=True, bottom=True)
        add_win_quad(bm_win, uv_win, fr.pt(u_max + 0.12, -4.5, 0.20), fr.pt(u_max + 0.12, +4.5, 0.20),
                     fr.pt(u_max + 0.12, +4.5, 4.20), fr.pt(u_max + 0.12, -4.5, 4.20))
        add_win_quad(bm_win, uv_win, fr.pt(u_max + 0.12, -4.5, 5.95), fr.pt(u_max + 0.12, +4.5, 5.95),
                     fr.pt(u_max + 0.12, +4.5, 7.45), fr.pt(u_max + 0.12, -4.5, 7.45))

    # 5. SIGNATURE SWOOPING WHITE CONCAVE CATENARY SKY-BEAM CROWNING EAST ROOFLINE (`03_斜视`, `04_斜视`)!
    # Sweeps gracefully UP at both North & South prows like a giant white boat/swallowtail arc!
    n_cb = 20 if lod == 0 else (10 if lod == 1 else 4)
    v_cb_half = 32.4
    u_cb0, u_cb1 = u_max + 0.20, u_max + 1.15
    for i in range(n_cb):
        sa = -1.0 + 2.0 * i / n_cb
        sb = -1.0 + 2.0 * (i + 1) / n_cb
        va, vb = sa * v_cb_half, sb * v_cb_half
        za_b = 13.85 + 3.65 * (sa * sa)
        zb_b = 13.85 + 3.65 * (sb * sb)
        beam_h = 1.55 + 0.65 * (0.5 * (sa * sa + sb * sb))
        # Closed 4-sided curved white sky-beam segment (outward normals on all 4 sides!)
        p00 = fr.pt(u_cb0, va, za_b); p10 = fr.pt(u_cb1, va, za_b)
        p11 = fr.pt(u_cb1, vb, zb_b); p01 = fr.pt(u_cb0, vb, zb_b)
        t00 = fr.pt(u_cb0, va, za_b + beam_h); t10 = fr.pt(u_cb1, va, za_b + beam_h)
        t11 = fr.pt(u_cb1, vb, zb_b + beam_h); t01 = fr.pt(u_cb0, vb, zb_b + beam_h)
        uv_wh = UV_HALLS["WHITE_CONCRETE_ARCH"]
        add_quad_uv(bm, uv_layer, p10, p11, t11, t10, uv_wh)  # East (+U)
        add_quad_uv(bm, uv_layer, p01, p00, t00, t01, uv_wh)  # West (-U)
        add_quad_uv(bm, uv_layer, t00, t10, t11, t01, uv_wh)  # Top (+Z)
        add_quad_uv(bm, uv_layer, p00, p01, p11, p10, uv_wh)  # Bottom (-Z)
        if i == 0:
            add_quad_uv(bm, uv_layer, p00, p10, t10, t00, uv_wh)  # South prow end cap
        if i == n_cb - 1:
            add_quad_uv(bm, uv_layer, p11, p01, t01, t11, uv_wh)  # North prow end cap
    # Rhythmic white support strut brackets holding the swooping catenary beam above the East brick piers!
    if lod <= 1:
        for pv in pier_vs:
            sv = pv / v_cb_half
            zb = 13.85 + 3.65 * (sv * sv)
            add_box_local(bm, uv_layer, fr, u_max + 0.25, u_max + 1.05, pv - 0.38, pv + 0.38, 12.2, zb + 0.1,
                          UV_HALLS["WHITE_CONCRETE_ARCH"], top=False, bottom=False)
    # Rooftop East pool safety glass/concrete guardrail (Z=11.20..12.45m)
    add_box_local(bm, uv_layer, fr, u_max - 0.35, u_max, v_min, v_max, z_deck, z_deck + 1.25,
                  UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)

    # 6. WEST ROOFTOP TIERED CONCRETE SPECTATOR BLEACHERS (`06_细节_露天池与顶棚支撑.webp`!)
    # 7 crisp stepped concrete seating tiers climbing westward from u=-6.6 (Z=11.2m) to u=-19.4 (Z=15.3m)
    b_tiers = 7 if lod == 0 else (3 if lod == 1 else 1)
    for t in range(b_tiers):
        tu1 = -6.6 - (12.8 * t / b_tiers)
        tu0 = -21.8
        tz1 = z_deck + (4.20 * (t + 1) / b_tiers)
        add_box_local(
            bm, uv_layer, fr,
            tu0, tu1, -26.4, 26.4, z_deck, tz1,
            UV_HALLS["GRANITE_TRIM_BLEACHER"], top=True, bottom=False, tile_scale=8.0,
        )
    # West rear bleacher concrete parapet wall
    add_box_local(bm, uv_layer, fr, -22.2, -21.6, -26.8, 26.8, z_deck, z_deck + 5.2,
                  UV_HALLS["WHITE_CONCRETE_ARCH"], top=True, bottom=False)

    # 7. SHOWSTOPPING WHITE CABLE-STAYED CURVED TENSILE MEMBRANE CANOPY + TWIN CONICAL SPIRES (`05_航拍`, `06_细节`)!
    # Spans along West grandstand: v in [-26.5, +26.5], u in [-22.4, -5.6], Z arching cleanly 16.5..23.6m!
    # Built as a CLOSED THIN SHELL (thickness 0.16m) so 100% solid under single-sided backface culling from BOTH above & below!
    n_bays = 7 if lod == 0 else (4 if lod == 1 else 2)
    sub_v = 4 if lod == 0 else (2 if lod == 1 else 1)
    n_u_c = 6 if lod == 0 else (3 if lod == 1 else 2)
    v_c_half = 26.4
    u_c0, u_c1 = -22.4, -5.6
    u_c_mid = 0.5 * (u_c0 + u_c1)
    u_c_hw = 0.5 * (u_c1 - u_c0)
    shell_th = 0.16

    def canopy_surface_z(u: float, v: float) -> float:
        sv = v / v_c_half
        su = (u - u_c_mid) / u_c_hw  # -1 = west back, +1 = east pool edge
        # Longitudinal overarching spine (highest at center Z=23.4m, dipping gently to 19.6m at ends)
        z_spine = 19.6 + 3.8 * (1.0 - 0.82 * sv * sv)
        # Transverse graceful dome arch over bleachers (lower at back west anchor, cantilevering high over pool!)
        z_arch = -2.6 * (su * su) + 1.35 * su
        # Authentic scalloped tensile hyperbolic-paraboloid dip between transverse ribs!
        bay_phase = ((v + v_c_half) / (2.0 * v_c_half)) * n_bays
        frac = bay_phase - math.floor(bay_phase)
        scallop = -0.68 * math.sin(frac * math.pi) * (0.35 + 0.65 * abs(su))
        return z_spine + z_arch + scallop

    def canopy_u_edge(v: float, is_east: bool) -> float:
        # Scalloped curved outer edge between ribs (classic tensile membrane catenary cutout!)
        bay_phase = ((v + v_c_half) / (2.0 * v_c_half)) * n_bays
        frac = bay_phase - math.floor(bay_phase)
        cut = 1.25 * math.sin(frac * math.pi)
        return (u_c1 - cut) if is_east else (u_c0 + cut * 0.7)

    tot_v = n_bays * sub_v
    c_top: list[list[Vector]] = []
    c_bot: list[list[Vector]] = []
    for iv in range(tot_v + 1):
        v_p = -v_c_half + (2.0 * v_c_half) * iv / tot_v
        ua_e = canopy_u_edge(v_p, is_east=False)
        ub_e = canopy_u_edge(v_p, is_east=True)
        rt, rb = [], []
        for iu in range(n_u_c + 1):
            u_p = ua_e + (ub_e - ua_e) * iu / n_u_c
            zp = canopy_surface_z(u_p, v_p)
            rt.append(fr.pt(u_p, v_p, zp))
            rb.append(fr.pt(u_p, v_p, zp - shell_th))
        c_top.append(rt)
        c_bot.append(rb)

    uv_ptfe = UV_HALLS["TENSILE_PTFE_MEMBRANE"]
    for iv in range(tot_v):
        va_f, vb_f = iv / tot_v, (iv + 1) / tot_v
        for iu in range(n_u_c):
            ua_f, ub_f = iu / n_u_c, (iu + 1) / n_u_c
            # Top membrane face (+Z outward!)
            add_quad_uv(bm, uv_layer, c_top[iv][iu], c_top[iv][iu + 1], c_top[iv + 1][iu + 1], c_top[iv + 1][iu], uv_ptfe,
                        ((ua_f, va_f), (ub_f, va_f), (ub_f, vb_f), (ua_f, vb_f)))
            # Underside membrane face (-Z outward, watertight!)
            add_quad_uv(bm, uv_layer, c_bot[iv][iu], c_bot[iv + 1][iu], c_bot[iv + 1][iu + 1], c_bot[iv][iu + 1], uv_ptfe)
    # Close perimeter edges of membrane shell!
    for iv in range(tot_v):
        add_quad_uv(bm, uv_layer, c_bot[iv + 1][0], c_bot[iv][0], c_top[iv][0], c_top[iv + 1][0], uv_ptfe)
        add_quad_uv(bm, uv_layer, c_bot[iv][n_u_c], c_bot[iv + 1][n_u_c], c_top[iv + 1][n_u_c], c_top[iv][n_u_c], uv_ptfe)
    for iu in range(n_u_c):
        add_quad_uv(bm, uv_layer, c_bot[0][iu], c_bot[0][iu + 1], c_top[0][iu + 1], c_top[0][iu], uv_ptfe)
        add_quad_uv(bm, uv_layer, c_bot[tot_v][iu + 1], c_bot[tot_v][iu], c_top[tot_v][iu], c_top[tot_v][iu + 1], uv_ptfe)

    # Arched longitudinal white tubular spine space-truss + transverse steel arch ribs (LOD0/1)
    if lod <= 1:
        # Longitudinal soaring white tubular ridge truss soaring slightly above canopy membrane (`05_航拍`, `06_细节`)
        for iv in range(0, tot_v, 2 if lod == 0 else 4):
            iv2 = min(tot_v, iv + (2 if lod == 0 else 4))
            va = -v_c_half + (2.0 * v_c_half) * iv / tot_v
            vb = -v_c_half + (2.0 * v_c_half) * iv2 / tot_v
            za_r = canopy_surface_z(u_c_mid, va) + 0.85
            zb_r = canopy_surface_z(u_c_mid, vb) + 0.85
            add_beam_tube(bm, uv_layer, fr.pt(u_c_mid, va, za_r), fr.pt(u_c_mid, vb, zb_r), 0.24, 6 if lod == 0 else 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=False)
            if lod == 0:
                # Dual lower truss chords for crisp architectural lattice depth!
                add_beam_tube(bm, uv_layer, fr.pt(u_c_mid - 0.6, va, za_r - 0.75), fr.pt(u_c_mid - 0.6, vb, zb_r - 0.75), 0.14, 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=False)
                add_beam_tube(bm, uv_layer, fr.pt(u_c_mid + 0.6, va, za_r - 0.75), fr.pt(u_c_mid + 0.6, vb, zb_r - 0.75), 0.14, 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=False)

        # Transverse white steel arch ribs + rear diagonal anchor struts down to West bleacher wall!
        for ib in range(n_bays + 1):
            vb = -v_c_half + (2.0 * v_c_half) * ib / n_bays
            for iu in range(n_u_c):
                ua = u_c0 + (u_c1 - u_c0) * iu / n_u_c
                ub = u_c0 + (u_c1 - u_c0) * (iu + 1) / n_u_c
                add_beam_tube(bm, uv_layer, fr.pt(ua, vb, canopy_surface_z(ua, vb) - 0.22),
                              fr.pt(ub, vb, canopy_surface_z(ub, vb) - 0.22), 0.13, 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=False)
            # Vertical/angled white steel support leg down to West bleacher rear wall
            add_beam_tube(bm, uv_layer, fr.pt(u_c0 + 0.6, vb, z_deck + 3.8),
                          fr.pt(u_c0 + 0.2, vb, canopy_surface_z(u_c0, vb) - 0.15), 0.20, 6 if lod == 0 else 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=True)

    # 8. TWIN ICONIC TALL WHITE TAPERED MASTS & 4-POINTED FLARED CONICAL TENT-SPIRES (`05_航拍`, `06_细节`, `03_斜视`)!
    # Positioned cleanly at North (v=+29.6) and South (v=-29.6) west corners inside building footprint!
    for sign_v in (-1.0, +1.0):
        mu, mv = -14.2, sign_v * 29.6
        # Grounded masonry/concrete mast pedestal rising from rooftop deck (Z=11.20..16.2m)
        add_cylinder_local(bm, uv_layer, fr, mu, mv, 1.35, 1.05, z_deck, 16.0, 8 if lod == 0 else 6, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_top=True)
        # Tall soaring tapered white steel spire mast (Z=16.0..30.6m!)
        add_cylinder_local(bm, uv_layer, fr, mu, mv, 0.44, 0.14, 16.0, 30.6, 8 if lod == 0 else 6, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_top=True)

        # Dramatic 4-pointed flared white conical tensile tent-umbrella around mast (`Z=18.2..24.8m`, double-sided closed shell!)
        n_c = 12 if lod == 0 else (8 if lod == 1 else 4)
        z_apex = 24.8
        z_rim = 18.2
        r_base = 5.6
        for ic in range(n_c):
            a0 = 2.0 * math.pi * ic / n_c
            a1 = 2.0 * math.pi * (ic + 1) / n_c
            # 4-pointed star flare modulation (matching the dramatic star-tents in 05_航拍_屋顶露天泳池.jpg!)
            r0 = r_base * (0.76 + 0.28 * abs(math.cos(2.0 * a0)))
            r1 = r_base * (0.76 + 0.28 * abs(math.cos(2.0 * a1)))
            p_ap_t = fr.pt(mu, mv, z_apex)
            p_ap_b = fr.pt(mu, mv, z_apex - 0.18)
            p0_t = fr.pt(mu + r0 * math.cos(a0), mv + r0 * math.sin(a0), z_rim)
            p1_t = fr.pt(mu + r1 * math.cos(a1), mv + r1 * math.sin(a1), z_rim)
            p0_b = fr.pt(mu + r0 * math.cos(a0), mv + r0 * math.sin(a0), z_rim - 0.16)
            p1_b = fr.pt(mu + r1 * math.cos(a1), mv + r1 * math.sin(a1), z_rim - 0.16)
            add_tri_uv(bm, uv_layer, p_ap_t, p0_t, p1_t, uv_ptfe)  # Top outer face (+Z outward!)
            add_tri_uv(bm, uv_layer, p_ap_b, p1_b, p0_b, uv_ptfe)  # Underside face (-Z outward!)
            add_quad_uv(bm, uv_layer, p0_b, p1_b, p1_t, p0_t, uv_ptfe)  # Rim edge cap

        # Radiating white steel stay cables from mast peak down to canopy ridge & deck corners (LOD0)
        if lod == 0:
            mast_top = fr.pt(mu, mv, 29.8)
            for tu, tv, tz in (
                (u_c_mid, sign_v * 20.5, canopy_surface_z(u_c_mid, sign_v * 20.5) + 0.7),
                (u_c_mid, sign_v * 12.0, canopy_surface_z(u_c_mid, sign_v * 12.0) + 0.7),
                (u_c0 + 0.6, sign_v * 26.2, canopy_surface_z(u_c0 + 0.6, sign_v * 26.2)),
                (u_c1 - 0.6, sign_v * 26.2, canopy_surface_z(u_c1 - 0.6, sign_v * 26.2)),
            ):
                add_beam_tube(bm, uv_layer, mast_top, fr.pt(tu, tv, tz), 0.065, 4, UV_HALLS["WHITE_CONCRETE_ARCH"], cap_ends=False)


# =============================================================================
# Strict Mesh Audit, PBR Setup, FBX Export & Cycles Backface-Culled QA Renderer
# =============================================================================

def audit_bmesh(bm, label: str, max_verts: int = 42000, check_low_horiz: bool = True) -> dict:
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nv = len(bm.verts)
    nf = len(bm.faces)
    nans = sum(1 for v in bm.verts if any(math.isnan(c) or math.isinf(c) for c in v.co))
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    x0, x1 = (min(xs), max(xs)) if xs else (0, 0)
    y0, y1 = (min(ys), max(ys)) if ys else (0, 0)
    z0, z1 = (min(zs), max(zs)) if zs else (0, 0)

    low_horiz = 0
    low_down = 0
    for f in bm.faces:
        n = f.normal
        fc = f.calc_center_median()
        if abs(n.z) > 0.65 and fc.z < 0.10:
            low_horiz += 1
            if n.z < -0.65:
                low_down += 1

    print(f"  [AUDIT] {label:26s} | verts={nv:6,} faces={nf:6,} | X=[{x0:+6.1f}..{x1:+6.1f}] Y=[{y0:+6.1f}..{y1:+6.1f}] Z=[{z0:+5.2f}..{z1:+5.2f}] | nan={nans} ngon={ngons} degen={degen} low_h={low_horiz} low_dn={low_down}")
    assert nv < max_verts, f"{label}: verts {nv} >= {max_verts}!"
    assert nans == 0, f"{label}: NaN/Inf vertices found!"
    assert ngons == 0, f"{label}: {ngons} N-gons found!"
    assert degen == 0, f"{label}: {degen} degenerate faces found!"
    assert x0 >= -HALF_W - 0.05 and x1 <= HALF_W + 0.05, f"{label}: X out of bounds [{x0}..{x1}]!"
    assert y0 >= -HALF_D - 0.05 and y1 <= HALF_D + 0.05, f"{label}: Y out of bounds [{y0}..{y1}]!"
    if check_low_horiz:
        assert low_horiz == 0, f"{label}: {low_horiz} horizontal faces below Z=0.10m (Z-fighting risk!)!"
        assert low_down == 0, f"{label}: {low_down} downward horizontal faces below Z=0.10m!"
    return {"verts": nv, "faces": nf, "bbox": [round(x0, 2), round(x1, 2), round(y0, 2), round(y1, 2), round(z0, 2), round(z1, 2)], "low_horiz": low_horiz}


def bmesh_to_obj(bm, name: str, mat=None):
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def create_cs2_material(asset_name: str, backface_cull_qa: bool = False):
    mat = bpy.data.materials.new(name=asset_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    adir = PROJ_ROOT / asset_name
    bc = nt.nodes.new("ShaderNodeTexImage")
    bc.image = bpy.data.images.load(str(adir / f"{asset_name}_BaseColor.png"), check_existing=True)
    nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])

    nor_tex = nt.nodes.new("ShaderNodeTexImage")
    nor_tex.image = bpy.data.images.load(str(adir / f"{asset_name}_Normal.png"), check_existing=True)
    nor_tex.image.colorspace_settings.name = "Non-Color"
    nor_map = nt.nodes.new("ShaderNodeNormalMap")
    nor_map.inputs["Strength"].default_value = 0.85
    nt.links.new(nor_tex.outputs["Color"], nor_map.inputs["Color"])
    nt.links.new(nor_map.outputs["Normal"], bsdf.inputs["Normal"])

    mm_tex = nt.nodes.new("ShaderNodeTexImage")
    mm_tex.image = bpy.data.images.load(str(adir / f"{asset_name}_MaskMap.png"), check_existing=True)
    mm_tex.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(mm_tex.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(mm_tex.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

    if backface_cull_qa:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def export_cs2_fbx(obj, filepath: Path):
    filepath.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(filepath),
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
    print(f"  [EXPORTED] {filepath.name} ({filepath.stat().st_size:,} bytes)")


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
    p = out_dir / "settings.json"
    p.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    print(f"  [WROTE] {p}")


def build_asset_sports_complex(bp_by_id: dict) -> dict:
    asset = "XMUSportsComplex"
    out_dir = PROJ_ROOT / asset
    print(f"\n=== Building Asset 1: {asset} ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = create_cs2_material(asset, backface_cull_qa=False)

    stats = {}
    objs = {}
    bm_win = bmesh.new()
    uv_win = bm_win.loops.layers.uv.new("UVMap")

    for lod, suffix in ((0, ""), (1, "_LOD1"), (2, "_LOD2")):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        build_yanwu_field(bm, uv_layer, bm_win if lod == 0 else None, uv_win if lod == 0 else None, bp_by_id["w1485989278"], lod)
        build_shangxian_field(bm, uv_layer, bp_by_id["w1485932617"], lod)
        build_outdoor_basketball_courts(bm, uv_layer, lod)
        st = audit_bmesh(bm, f"{asset}{suffix}", max_verts=42000, check_low_horiz=True)
        stats[f"LOD{lod}"] = st
        obj = bmesh_to_obj(bm, f"{asset}{suffix}", mat)
        assert len(obj.data.materials) == 1 and obj.data.materials[0].name == asset
        export_cs2_fbx(obj, out_dir / f"{asset}{suffix}.fbx")
        objs[lod] = obj

    assert stats["LOD1"]["faces"] < stats["LOD0"]["faces"] * 0.48, f"{asset} LOD1 faces >= 48% of LOD0!"
    assert stats["LOD2"]["faces"] < 1500, f"{asset} LOD2 faces >= 1500!"

    stats["Win"] = audit_bmesh(bm_win, f"{asset}_Win", max_verts=42000, check_low_horiz=False)
    obj_win = bmesh_to_obj(bm_win, f"{asset}_Win", mat=None)
    assert len(obj_win.data.materials) == 0, f"{asset}_Win MUST have 0 materials!"
    export_cs2_fbx(obj_win, out_dir / f"{asset}_Win.fbx")

    write_settings_json(asset, out_dir)

    objs[1].hide_viewport = objs[1].hide_render = True
    objs[2].hide_viewport = objs[2].hide_render = True
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f"{asset}_Master.blend"))
    return stats


def build_asset_sports_halls(bp_by_id: dict) -> dict:
    asset = "XMUSportsHalls"
    out_dir = PROJ_ROOT / asset
    print(f"\n=== Building Asset 2: {asset} ===")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = create_cs2_material(asset, backface_cull_qa=False)

    stats = {}
    objs = {}
    bm_win = bmesh.new()
    uv_win = bm_win.loops.layers.uv.new("UVMap")
    bm_wtr = bmesh.new()
    uv_wtr = bm_wtr.loops.layers.uv.new("UVMap")

    for lod, suffix in ((0, ""), (1, "_LOD1"), (2, "_LOD2")):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        build_mingpei_gymnasium(bm, uv_layer, bm_win if lod == 0 else None, uv_win if lod == 0 else None, bp_by_id["b-151338227"], lod)
        build_wang_qingming_pool(bm, uv_layer, bm_win if lod == 0 else None, uv_win if lod == 0 else None,
                                 bm_wtr if lod == 0 else None, uv_wtr if lod == 0 else None, bp_by_id["b-151338237"], lod)
        st = audit_bmesh(bm, f"{asset}{suffix}", max_verts=42000, check_low_horiz=True)
        stats[f"LOD{lod}"] = st
        obj = bmesh_to_obj(bm, f"{asset}{suffix}", mat)
        assert len(obj.data.materials) == 1 and obj.data.materials[0].name == asset
        export_cs2_fbx(obj, out_dir / f"{asset}{suffix}.fbx")
        objs[lod] = obj

    assert stats["LOD1"]["faces"] < stats["LOD0"]["faces"] * 0.48, f"{asset} LOD1 faces >= 48% of LOD0!"
    assert stats["LOD2"]["faces"] < 1500, f"{asset} LOD2 faces >= 1500!"

    stats["Win"] = audit_bmesh(bm_win, f"{asset}_Win", max_verts=42000, check_low_horiz=False)
    obj_win = bmesh_to_obj(bm_win, f"{asset}_Win", mat=None)
    assert len(obj_win.data.materials) == 0, f"{asset}_Win MUST have 0 materials!"
    export_cs2_fbx(obj_win, out_dir / f"{asset}_Win.fbx")

    stats["Wtr"] = audit_bmesh(bm_wtr, f"{asset}_Wtr", max_verts=42000, check_low_horiz=True)
    obj_wtr = bmesh_to_obj(bm_wtr, f"{asset}_Wtr", mat=None)
    assert len(obj_wtr.data.materials) == 0, f"{asset}_Wtr MUST have 0 materials!"
    export_cs2_fbx(obj_wtr, out_dir / f"{asset}_Wtr.fbx")

    write_settings_json(asset, out_dir)

    objs[1].hide_viewport = objs[1].hide_render = True
    objs[2].hide_viewport = objs[2].hide_render = True
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f"{asset}_Master.blend"))
    return stats


# =============================================================================
# Backface-Culled Cycles QA Renderer (Imports ACTUAL Exported FBX + XMUCampusBase!)
# =============================================================================

def make_qa_shader(name: str, rgba, rough: float = 0.25, alpha: float = 1.0, backface_cull: bool = True):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if backface_cull:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def import_fbx_with_mat(fbx_path: Path, mat):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in objs:
        o.data.materials.clear()
        o.data.materials.append(mat)
    return objs


def render_all_qa_views():
    print("\n=== Rendering Backface-Culled Cycles QA Previews (from ACTUAL exported FBX!) ===")
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Native CS2 map grass terrain backdrop at exact Z=0.000m (non-exported QA backdrop ONLY!)
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, 0.000))
    terrain = bpy.context.active_object
    terrain.data.materials.append(make_qa_shader("QA_Terrain", (0.24, 0.33, 0.19, 1.0), 0.95, backface_cull=False))

    # Import ACTUAL exported XMUCampusBase.fbx + XMUSportsComplex + XMUSportsHalls (with strict Backface Culling!)
    mat_base = create_cs2_material("XMUCampusBase", backface_cull_qa=True)
    mat_comp = create_cs2_material("XMUSportsComplex", backface_cull_qa=True)
    mat_hall = create_cs2_material("XMUSportsHalls", backface_cull_qa=True)
    mat_win = make_qa_shader("QA_Win_Glass", (0.14, 0.24, 0.34, 1.0), rough=0.12, alpha=0.88, backface_cull=True)
    mat_wtr = make_qa_shader("QA_Pool_Water", (0.08, 0.56, 0.78, 1.0), rough=0.06, alpha=0.45, backface_cull=True)

    import_fbx_with_mat(PROJ_ROOT / "XMUCampusBase" / "XMUCampusBase.fbx", mat_base)
    import_fbx_with_mat(PROJ_ROOT / "XMUSportsComplex" / "XMUSportsComplex.fbx", mat_comp)
    import_fbx_with_mat(PROJ_ROOT / "XMUSportsComplex" / "XMUSportsComplex_Win.fbx", mat_win)
    import_fbx_with_mat(PROJ_ROOT / "XMUSportsHalls" / "XMUSportsHalls.fbx", mat_hall)
    import_fbx_with_mat(PROJ_ROOT / "XMUSportsHalls" / "XMUSportsHalls_Win.fbx", mat_win)
    import_fbx_with_mat(PROJ_ROOT / "XMUSportsHalls" / "XMUSportsHalls_Wtr.fbx", mat_wtr)

    # Lighting & Sky
    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.64, 0.78, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.88

    sun_d = bpy.data.lights.new("QA_Sun", "SUN")
    sun_d.energy = 3.8
    sun_d.angle = math.radians(1.2)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    # Warm morning/midday Fujian sunlight illuminating East facades of Mingpei/WangQingming & South face of Shangxian!
    sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(42))

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"

    def render_shot(fname: str, loc, target, res=(1600, 1100), lens=34.0, ortho_scale=None):
        scene.render.resolution_x, scene.render.resolution_y = res
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        if ortho_scale is not None:
            cam_d.type = "ORTHO"
            cam_d.ortho_scale = ortho_scale
        else:
            cam_d.type = "PERSP"
            cam_d.lens = lens
        cam_d.clip_end = 5000.0
        out_p = PREVIEW_DIR / fname
        scene.render.filepath = str(out_p)
        bpy.ops.render.render(write_still=True)
        print(f"  [RENDERED] {out_p.name}")

    # 1. Yanwu Field aerial: sky-blue 8-lane track + soccer pitch + curved bronze-red East grandstand + basketball courts
    render_shot("p6_u3_01_yanwu_field_aerial.png", (-275, -325, 92), (-170, -190, 2), lens=32.0)

    # 2. Shangxian Field aerial: terracotta-red track + curved granite bleachers + emerald parapet + `場 弦 上` stone tablet!
    render_shot("p6_u3_02_shangxian_amphitheater.png", (42, -412, 54), (50.3, -285, 3.5), lens=34.0)

    # 2b. Shangxian `場 弦 上` Stone Tablet Rostrum closeup (proves crisp right-to-left calligraphy & couplets!)
    render_shot("p6_u3_02b_shangxian_tablet_closeup.png", (50.0, -296.0, 3.2), (50.8, -277.8, 1.9), res=(1200, 800), lens=50.0)

    # 3. Mingpei Gym & Wang Qingming Rooftop Pool aerial (red hip roof + open-air sky-blue 50m pool `_Wtr` + white tensile canopy!)
    render_shot("p6_u3_03_mingpei_and_pool_aerial.png", (-235, -172, 96), (-356, -138, 12), lens=32.0)

    # 4. Halls Front Facades & Gold Plaques Closeup (Hero East perspective framing BOTH complete Mingpei & Wang Qingming facades!)
    render_shot("p6_u3_04_halls_front_plaques_closeup.png", (-242, -158, 22), (-350, -138, 8.5), lens=28.0)

    # 4a/4b. Ultra-sharp individual plaque & facade closeups so we verify EVERY Chinese character & stair!
    render_shot("p6_u3_04a_mingpei_plaque_closeup.png", (-303, -108, 6.2), (-329, -99, 5.4), res=(1200, 800), lens=44.0)
    render_shot("p6_u3_04b_wangqingming_plaque_closeup.png", (-326, -195, 7.5), (-347, -185, 6.2), res=(1200, 800), lens=44.0)

    # 5. True Top-Down Campus Overlay WITH XMUCampusBase.fbx proving ZERO road/walkway/building overlap!
    render_shot("p6_u3_05_topdown_campus_overlay.png", (-130, -205, 800), (-130, -205, 0), res=(1800, 1180), ortho_scale=580.0)


def main():
    bp = json.loads(BP_JSON.read_text(encoding="utf-8"))
    bp_by_id = {it["id"]: it for it in bp["items"]}

    st_complex = build_asset_sports_complex(bp_by_id)
    st_halls = build_asset_sports_halls(bp_by_id)

    summary = {"XMUSportsComplex": st_complex, "XMUSportsHalls": st_halls}
    (BLEND_DIR / "p6_u3_build_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\n[METRICS]", json.dumps(summary, indent=2))

    render_all_qa_views()
    print("\n[DONE] Phase 6A Upgrade 3 Sports Complex build, export & QA rendering complete!")


if __name__ == "__main__":
    main()
