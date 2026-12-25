"""
Xiamen University (CS2) — Phase 2B-1: Furong Lake South Bank Twin Hero Landmarks
================================================================================
Builds two museum-grade, 100% blueprint-calibrated CS2 hero landmarks:
  1) XMUScienceArtCenter   (科学艺术中心 / 恩明楼, b-154987231, 104.9m x 64.6m x 24.8m)
       - XMUScienceArtCenter.fbx        (LOD0, 1 material, <60k verts)
       - XMUScienceArtCenter_Win.fbx    (ZERO materials, parallax interior curtain wall)
       - XMUScienceArtCenter_Gls.fbx    (ZERO materials, clear lobby/gable/skylight glass)
       - XMUScienceArtCenter_LOD1.fbx   (<50% LOD0 faces)
       - XMUScienceArtCenter_LOD2.fbx   (<220 faces)
       - settings.json                  (CS2 sharedAssets for LOD1 & LOD2)
  2) XMUAnthropologyMuseum (人类博物馆 / 博学楼, b-155906957, 49.8m x 19.2m x 15.6m)
       - XMUAnthropologyMuseum.fbx      (LOD0, 1 material, <60k verts)
       - XMUAnthropologyMuseum_Win.fbx  (ZERO materials, 1F-3F parallax window quads)
       - XMUAnthropologyMuseum_LOD1.fbx (<50% LOD0 faces)
       - XMUAnthropologyMuseum_LOD2.fbx (<220 faces)
       - settings.json                  (CS2 sharedAssets for LOD1 & LOD2)

Also saves:
  - Master .blend: 02_Blender_Models/P2B_ScienceArt_Museum/P2B_ScienceArt_Museum_Master.blend
  - Strict Backface-Culled Cycles QA Renders (Daylight + Night Emissive + LOD Comparisons):
    02_Blender_Models/P2B_ScienceArt_Museum/previews/qa_*.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p2b_sciart_museum.py"
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix, geometry

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P2B_ScienceArt_Museum"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"

# =============================================================================
# UV ATLAS REGIONS (matches generate_p2b_sciart_museum_textures.py pixel-for-pixel)
# =============================================================================
UV_SCIART = {
    "EMERALD_ROOF":     (0.006, 0.506, 0.494, 0.994),
    "WHITE_CONCRETE":   (0.506, 0.506, 0.994, 0.994),
    "WHITE_UPLIT":      (0.006, 0.256, 0.244, 0.494),
    "TERRACE_PAVER":    (0.256, 0.256, 0.494, 0.494),
    "STAIR_GRANITE":    (0.506, 0.256, 0.744, 0.494),
    "WOOD_SOFFIT":      (0.756, 0.256, 0.994, 0.494),
    "PLAQUE_SCIART":    (0.006, 0.131, 0.494, 0.244),
    "BRONZE_MEDALLION": (0.068, 0.008, 0.182, 0.117),  # Exact 1:1 square centered on emblem
    "DARK_MULLION":     (0.256, 0.006, 0.494, 0.119),
    "LOBBY_INTERIOR":   (0.506, 0.006, 0.744, 0.244),
    "EMERALD_ACCENT":   (0.756, 0.131, 0.994, 0.244),
    "MINNAN_GABLE_RED": (0.756, 0.006, 0.994, 0.119),
}

UV_MUSEUM = {
    "GRANITE_ASHLAR":    (0.006, 0.506, 0.494, 0.994),
    "TERRACOTTA_ROOF":   (0.506, 0.506, 0.994, 0.994),
    "GRANITE_TRIM":      (0.006, 0.256, 0.244, 0.494),
    "CRIMSON_SHUTTER":   (0.256, 0.256, 0.494, 0.494),
    "AMBER_LOGGIA_WALL": (0.506, 0.256, 0.744, 0.494),
    "BRONZE_CANNON":     (0.756, 0.256, 0.994, 0.494),
    "PLAQUE_MUSEUM":     (0.006, 0.131, 0.494, 0.244),
    "LANTERN_AMBER":     (0.006, 0.006, 0.244, 0.119),
    "LAMP_POST_WHITE":   (0.256, 0.006, 0.494, 0.119),
    "SIDE_PLAQUE_LEFT":  (0.508, 0.008, 0.620, 0.242),  # 朱子学会
    "SIDE_PLAQUE_RIGHT": (0.630, 0.008, 0.742, 0.242),  # 国学研究院
    "FOYER_GLOW":        (0.756, 0.131, 0.994, 0.244),
    "RIDGE_WHITE":       (0.756, 0.006, 0.994, 0.119),
}


# =============================================================================
# CORE GEOMETRY & DETERMINISTIC UV HELPERS (STRICT OUTWARD CCW NORMALS)
# =============================================================================
def signed_area_2d(pts: list[tuple[float, float]]) -> float:
    a = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def map_face_uv(face, uv_layer, uv_dict: dict, key: str, flip_u: bool = False,
                u_span_override: tuple[float, float] | None = None,
                v_span_override: tuple[float, float] | None = None):
    u0, v0, u1, v1 = uv_dict[key]
    du, dv = u1 - u0, v1 - v0
    if u_span_override is not None:
        u0, u1 = u0 + du * u_span_override[0], u0 + du * u_span_override[1]
        du = u1 - u0
    if v_span_override is not None:
        v0, v1 = v0 + dv * v_span_override[0], v0 + dv * v_span_override[1]
        dv = v1 - v0
    n = face.normal
    verts = [l.vert.co for l in face.loops]
    if abs(n.z) > 0.75:
        xs = [p.x for p in verts]
        ys = [p.y for p in verts]
        mnx, mxx = min(xs), max(xs)
        mny, mxy = min(ys), max(ys)
        rx, ry = max(mxx - mnx, 1e-4), max(mxy - mny, 1e-4)
        for l in face.loops:
            fu = (l.vert.co.x - mnx) / rx
            fv = (l.vert.co.y - mny) / ry
            if flip_u:
                fu = 1.0 - fu
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    else:
        zs = [p.z for p in verts]
        mnz, mxz = min(zs), max(zs)
        rz = max(mxz - mnz, 1e-4)
        tx, ty = -n.y, n.x
        tl = math.hypot(tx, ty)
        tx, ty = (tx / tl, ty / tl) if tl > 1e-5 else (1.0, 0.0)
        hs = [p.x * tx + p.y * ty for p in verts]
        mnh, mxh = min(hs), max(hs)
        rh = max(mxh - mnh, 1e-4)
        for l in face.loops:
            fu = (l.vert.co.x * tx + l.vert.co.y * ty - mnh) / rh
            fv = (l.vert.co.z - mnz) / rz
            if flip_u:
                fu = 1.0 - fu
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)


def add_quad_exact_uv(bm, uv_layer, uv_dict: dict, p0, p1, p2, p3, key: str,
                      uvs=((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
    """Add CCW quad with exact explicit UV coordinates inside uv_dict[key]."""
    u0, v0, u1, v1 = uv_dict[key]
    du, dv = u1 - u0, v1 - v0
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    for l, (fu, fv) in zip(f.loops, uvs):
        l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    return f


def add_quad(bm, uv_layer, uv_dict: dict, p0, p1, p2, p3, key: str):
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, uv_dict, key)
    return f


def add_tri(bm, uv_layer, uv_dict: dict, p0, p1, p2, key: str):
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    map_face_uv(f, uv_layer, uv_dict, key)
    return f


def add_box(bm, uv_layer, uv_dict: dict, cx: float, cy: float, z0: float, z1: float,
            sx: float, sy: float, wall_key: str, top_key: str | None = None,
            bot_key: str | None = None, skip_top: bool = False, skip_bot: bool = True,
            yaw: float = 0.0, v_span: tuple[float, float] | None = None):
    """Axis-aligned or yaw-rotated solid box with strictly outward CCW faces."""
    if top_key is None:
        top_key = wall_key
    if bot_key is None:
        bot_key = wall_key
    hx, hy = sx * 0.5, sy * 0.5
    ca, sa = math.cos(yaw), math.sin(yaw)

    def pt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, lz)

    b = [bm.verts.new(pt(lx, ly, z0)) for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    t = [bm.verts.new(pt(lx, ly, z1)) for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    for a, b_i in ((0, 1), (1, 2), (2, 3), (3, 0)):
        f = bm.faces.new((b[a], b[b_i], t[b_i], t[a]))
        f.normal_update()
        map_face_uv(f, uv_layer, uv_dict, wall_key, v_span_override=v_span)
    if not skip_top:
        ft = bm.faces.new((t[0], t[1], t[2], t[3]))
        ft.normal_update()
        map_face_uv(ft, uv_layer, uv_dict, top_key)
    if not skip_bot:
        fb = bm.faces.new((b[3], b[2], b[1], b[0]))
        fb.normal_update()
        map_face_uv(fb, uv_layer, uv_dict, bot_key)


def add_poly_prism(bm, uv_layer, uv_dict: dict, poly_xy: list[tuple[float, float]],
                   z0: float, z1: float, wall_key: str, top_key: str,
                   bot_key: str | None = None, skip_top: bool = False, skip_bot: bool = True):
    """Extrude ANY convex or concave 2D polygon with guaranteed outward CCW normals & tessellated caps."""
    pts = list(poly_xy)
    if len(pts) < 3:
        return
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
        map_face_uv(f, uv_layer, uv_dict, wall_key)

    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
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
            map_face_uv(f, uv_layer, uv_dict, top_key)
    if not skip_bot:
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
            map_face_uv(f, uv_layer, uv_dict, bk)


def add_cylinder(bm, uv_layer, uv_dict: dict, cx: float, cy: float, z0: float, z1: float,
                 r_bot: float, r_top: float, segs: int, wall_key: str,
                 cap_top: bool = True, cap_bot: bool = False,
                 v_span: tuple[float, float] | None = None):
    """Vertical cylinder / frustum with strictly outward CCW faces & clean cylindrical UVs."""
    u0, v0, u1, v1 = uv_dict[wall_key]
    du, dv = u1 - u0, v1 - v0
    if v_span is not None:
        v0, v1 = v0 + dv * v_span[0], v0 + dv * v_span[1]
        dv = v1 - v0
    bv, tv = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        bv.append(bm.verts.new((cx + r_bot * ca, cy + r_bot * sa, z0)))
        tv.append(bm.verts.new((cx + r_top * ca, cy + r_top * sa, z1)))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((bv[i], bv[j], tv[j], tv[i]))
        f.normal_update()
        fa, fb = i / segs, (i + 1) / segs
        for l, (fu, fv) in zip(f.loops, ((fa, 0.0), (fb, 0.0), (fb, 1.0), (fa, 1.0))):
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    if cap_top and r_top > 1e-4:
        ct = bm.verts.new((cx, cy, z1))
        for i in range(segs):
            j = (i + 1) % segs
            ft = bm.faces.new((ct, tv[i], tv[j]))
            ft.normal_update()
            map_face_uv(ft, uv_layer, uv_dict, wall_key)
    if cap_bot and r_bot > 1e-4:
        cb = bm.verts.new((cx, cy, z0))
        for i in range(segs):
            j = (i + 1) % segs
            fb = bm.faces.new((cb, bv[j], bv[i]))
            fb.normal_update()
            map_face_uv(fb, uv_layer, uv_dict, wall_key)


def add_submesh_quad(bm_sub, uv_sub, p0, p1, p2, p3, double_sided: bool = False):
    """Add an outward-facing _Win or _Gls quad (strictly 0..1 UVs, ZERO material!)."""
    vs = [bm_sub.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm_sub.faces.new(vs)
    f.normal_update()
    for l, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        l[uv_sub].uv = uv
    if double_sided:
        vs2 = [bm_sub.verts.new(p) for p in (p3, p2, p1, p0)]
        f2 = bm_sub.faces.new(vs2)
        f2.normal_update()
        for l, uv in zip(f2.loops, ((0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0))):
            l[uv_sub].uv = uv


def add_oriented_beam(bm, uv_layer, uv_dict: dict, p_start: Vector, p_end: Vector,
                      width_side: float, height_up: float, key: str,
                      up_hint: Vector = Vector((0, 0, 1))):
    """Add a solid 3D beam from p_start to p_end with guaranteed outward CCW normals."""
    d = p_end - p_start
    if d.length < 1e-4:
        return
    fwd = d.normalized()
    side = fwd.cross(up_hint)
    if side.length < 1e-4:
        side = fwd.cross(Vector((0, 1, 0)))
    side.normalize()
    up = side.cross(fwd).normalized()

    hs = side * (width_side * 0.5)
    hu = up * (height_up * 0.5)
    offsets = (-hs - hu, hs - hu, hs + hu, -hs + hu)
    v0 = [bm.verts.new(p_start + o) for o in offsets]
    v1 = [bm.verts.new(p_end + o) for o in offsets]
    beam_center = 0.5 * (p_start + p_end)

    def add_outward_quad(quad_verts):
        f = bm.faces.new(quad_verts)
        f.normal_update()
        # Mathematically guarantee strict outward normal under CS2 single-sided backface culling!
        if f.normal.dot(f.calc_center_median() - beam_center) < 0.0:
            f.normal_flip()
            f.normal_update()
        map_face_uv(f, uv_layer, uv_dict, key)

    for i in range(4):
        j = (i + 1) % 4
        add_outward_quad((v0[j], v0[i], v1[i], v1[j]))
    add_outward_quad((v0[3], v0[2], v0[1], v0[0]))
    add_outward_quad((v1[0], v1[1], v1[2], v1[3]))


def add_solid_surface_sheet(bm, uv_layer, uv_dict: dict,
                            grid_top: list[list[Vector]],
                            thickness: float,
                            top_key: str,
                            bot_key: str,
                            edge_key: str,
                            flip_v: bool = False,
                            u_repeats: int = 1,
                            skip_bot: bool = False):
    """
    Create a watertight solid roof/canopy shell from an (M x N) grid of top points,
    extruded downward along -Z by `thickness`, with strictly outward CCW faces on
    top, underside soffit, and all 4 perimeter fascia edges!
    u_repeats repeats U cleanly inside [u0, u1] per panel with ZERO atlas bleed!
    """
    M = len(grid_top)
    N = len(grid_top[0])
    off = Vector((0.0, 0.0, -thickness))

    sample_n = Vector((0, 0, 0))
    for i in range(M - 1):
        for j in range(N - 1):
            e1 = grid_top[i + 1][j] - grid_top[i][j]
            e2 = grid_top[i][j + 1] - grid_top[i][j]
            c = e1.cross(e2)
            if c.length > 1e-4:
                sample_n = c
                break
        if sample_n.length > 1e-4:
            break
    flip_winding = sample_n.z < 0.0

    vt = [[bm.verts.new(grid_top[i][j]) for j in range(N)] for i in range(M)]
    vb = [[bm.verts.new(grid_top[i][j] + off) for j in range(N)] for i in range(M)]

    u0, v0, u1, v1 = uv_dict[top_key]
    du, dv = u1 - u0, v1 - v0
    reps = max(1, u_repeats)

    for i in range(M - 1):
        # Piecewise atlas-safe U tiling: strictly inside [0.0, 1.0] on every panel!
        u_raw0 = (i / (M - 1)) * reps
        u_raw1 = ((i + 1) / (M - 1)) * reps
        band = math.floor(u_raw0 + 1e-6)
        fu0 = max(0.0, min(1.0, u_raw0 - band))
        fu1 = max(0.0, min(1.0, u_raw1 - band))
        if fu1 <= fu0 + 1e-4:
            fu0, fu1 = 0.0, 1.0
        for j in range(N - 1):
            a, b, c, d = vt[i][j], vt[i + 1][j], vt[i + 1][j + 1], vt[i][j + 1]
            ba, bb, bc, bd = vb[i][j], vb[i + 1][j], vb[i + 1][j + 1], vb[i][j + 1]
            fv0, fv1 = (1.0 - j / (N - 1), 1.0 - (j + 1) / (N - 1)) if not flip_v else (j / (N - 1), (j + 1) / (N - 1))
            if not flip_winding:
                ft = bm.faces.new((a, b, c, d))
                uvs_t = ((fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1))
                fb = None if skip_bot else bm.faces.new((bd, bc, bb, ba))
            else:
                ft = bm.faces.new((d, c, b, a))
                uvs_t = ((fu0, fv1), (fu1, fv1), (fu1, fv0), (fu0, fv0))
                fb = None if skip_bot else bm.faces.new((ba, bb, bc, bd))
            ft.normal_update()
            for l, (fu, fv) in zip(ft.loops, uvs_t):
                l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
            if fb is not None:
                fb.normal_update()
                map_face_uv(fb, uv_layer, uv_dict, bot_key)

    # Perimeter fascia edges — strictly CCW outward
    def make_edge_quad(t0, t1, b1, b0):
        f = bm.faces.new((b0, b1, t1, t0)) if not flip_winding else bm.faces.new((t0, t1, b1, b0))
        f.normal_update()
        map_face_uv(f, uv_layer, uv_dict, edge_key)

    # j = 0 edge (i: 0 -> M-1)
    for i in range(M - 1):
        make_edge_quad(vt[i][0], vt[i + 1][0], vb[i + 1][0], vb[i][0])
    # i = M-1 edge (j: 0 -> N-1)
    for j in range(N - 1):
        make_edge_quad(vt[M - 1][j], vt[M - 1][j + 1], vb[M - 1][j + 1], vb[M - 1][j])
    # j = N-1 edge (i: M-1 -> 0)
    for i in range(M - 1, 0, -1):
        make_edge_quad(vt[i][N - 1], vt[i - 1][N - 1], vb[i - 1][N - 1], vb[i][N - 1])
    # i = 0 edge (j: N-1 -> 0)
    for j in range(N - 1, 0, -1):
        make_edge_quad(vt[0][j], vt[0][j - 1], vb[0][j - 1], vb[0][j])


# =============================================================================
# ASSET 1: XMUScienceArtCenter (科学艺术中心 / 恩明楼, 104.9m x 64.6m x 24.8m)
# =============================================================================
def sciart_terrace_contour(lod: int = 0) -> list[tuple[float, float]]:
    """
    Exact smooth architectural contour matching blueprint b-154987231 (104.92m x 64.58m):
      - North (+Y): Straight Furong Lake waterfront at Y = +32.28m (X = -51.4..+48.4m)
      - West (-X): Grand portico & staircase front at X = -52.45m (Y = -17.5..+32.25m)
      - SW Circular-Arc Terrace Lobe: Sweeping smooth semicircular drum down to Y = -32.29m
      - South (-Y): S-curve colonnade sweeping eastward to South entrance & SE wing
      - East (+X): Smooth curved panoramic glass drum out to X = +52.46m
    """
    pts: list[tuple[float, float]] = []
    # Start North-West corner, go CCW: West -> SW Arc -> South -> SE -> East Arc -> North
    pts.append((-51.40, 32.26))
    pts.append((-52.46, -17.80))

    # SW sweeping circular-arc terrace drum (smooth arc centered ~(-39.5, -20.0), R ~ 12.6m)
    sw_n = 10 if lod == 0 else (6 if lod == 1 else 3)
    for k in range(1, sw_n + 1):
        t = k / sw_n
        # Sweep from (-52.46, -17.8) around (-40.5, -32.29) to (-26.5, -26.8)
        ang = math.radians(172.0 + t * 142.0)
        px = -39.6 + 12.8 * math.cos(ang)
        py = -19.6 + 12.69 * math.sin(ang)
        pts.append((px, py))

    # Sweeping South concave S-curve colonnade eastward toward South entrance & SE corner
    pts.append((-20.5, -24.5))
    pts.append((-12.5, -22.5))
    pts.append((-4.0, -20.2))
    pts.append((22.3, -16.8))
    pts.append((22.6, -11.2))
    pts.append((45.8, -10.9))

    # East curved panoramic glass rotunda arc (smooth curve centered ~(42.0, 9.0), bulge to X=+52.46)
    e_n = 10 if lod == 0 else (6 if lod == 1 else 3)
    for k in range(1, e_n + 1):
        t = k / e_n
        ang = math.radians(-64.0 + t * 118.0)
        px = 41.2 + 11.26 * math.cos(ang)
        py = 9.5 + 20.5 * math.sin(ang)
        pts.append((px, py))

    pts.append((48.40, 32.28))
    return pts


def sciart_core_contour(lod: int = 0) -> list[tuple[float, float]]:
    """Recessed 2-story interior building core inset cleanly behind the overhanging colonnades."""
    pts: list[tuple[float, float]] = [
        (-38.0, 26.8),
        (-38.0, -16.0),
    ]
    # Curved SW glass drum wall recessed ~4.2m inside the outer SW colonnade columns
    sw_n = 8 if lod == 0 else (5 if lod == 1 else 2)
    for k in range(1, sw_n + 1):
        t = k / sw_n
        ang = math.radians(180.0 + t * 125.0)
        px = -38.0 + 9.2 * math.cos(ang)
        py = -17.0 + 9.2 * math.sin(ang)
        pts.append((px, py))
    pts.extend([
        (-22.0, -20.2),
        (-6.0, -16.4),
        (20.5, -13.5),
        (21.0, -9.0),
        (43.5, -8.5),
    ])
    # East panoramic curved glass drum (closer to roof edge, as seen in photo 06!)
    e_n = 10 if lod == 0 else (5 if lod == 1 else 2)
    for k in range(1, e_n + 1):
        t = k / e_n
        ang = math.radians(-62.0 + t * 116.0)
        px = 40.5 + 10.6 * math.cos(ang)
        py = 9.5 + 19.0 * math.sin(ang)
        pts.append((px, py))
    pts.append((46.5, 26.8))
    return pts


def build_science_art_center(bm, uv, bm_win, uv_win, lod: int = 0):
    """Build XMUScienceArtCenter at LOD0 (full detail), LOD1 (<45%), or LOD2 (<200 faces)."""
    # Key elevation planes
    Z_PLINTH = 0.40
    Z_PODIUM = 3.00      # Grand West entrance landing height
    Z_MID = 5.40         # 2F floor spandrel & North cantilevered waterfront terrace
    Z_EAVE_BOT = 9.45    # Underside of cantilevered flat white colonnade roof
    Z_EAVE_TOP = 10.25   # Top of open curved white terrace deck
    Z_RIDGE_FRONT = 24.80
    Z_RIDGE_DIP = 21.40
    Z_RIDGE_REAR = 22.80

    # Roof footprint anchors
    X_GABLE = -33.2
    X_SADDLE_END = 6.5
    X_EAST_EAVE = 52.2
    Y_RIDGE = 5.0
    Y_NORTH_EAVE = 32.28
    Y_SOUTH_EAVE = -17.4
    SLOT_HALF = 0.78     # Half-width of dramatic split sky-slot at twin ridge apex!

    # -------------------------------------------------------------------------
    # 1. EXACT BLUEPRINT CURVED PODIUM & 2-STORY MAIN CORE
    # -------------------------------------------------------------------------
    terrace_poly = sciart_terrace_contour(lod)
    core_poly = sciart_core_contour(lod)

    # Ground base slab following curved terrace drum (Z = 0.0 -> 0.40)
    add_poly_prism(bm, uv, UV_SCIART, terrace_poly, 0.0, Z_PLINTH,
                   "WHITE_CONCRETE", "TERRACE_PAVER", skip_top=False, skip_bot=True)

    # Raised West grand portico landing deck (X = -42.0..-33.0, Y = -16.5..+27.5, Z = 0.4..3.0)
    add_box(bm, uv, UV_SCIART, -37.5, 5.5, 0.0, Z_PODIUM, 9.2, 44.0,
            "WHITE_CONCRETE", top_key="TERRACE_PAVER")

    # Recessed 2-story interior building core (Z = 0.4 -> Z_EAVE_BOT)
    add_poly_prism(bm, uv, UV_SCIART, core_poly, Z_PLINTH, Z_EAVE_BOT,
                   "DARK_MULLION" if lod <= 1 else "WHITE_CONCRETE", "TERRACE_PAVER",
                   skip_top=False, skip_bot=True)

    # Overhanging flat white concrete colonnade roof & sweeping SW curved terrace deck!
    add_poly_prism(bm, uv, UV_SCIART, terrace_poly, Z_EAVE_BOT, Z_EAVE_TOP,
                   "WHITE_CONCRETE", "TERRACE_PAVER", bot_key="WOOD_SOFFIT",
                   skip_top=False, skip_bot=(lod >= 2))

    # Crisp white parapet rim hugging the SW curved open terrace (LOD0 & LOD1)
    if lod <= 1:
        # Extrude raised perimeter curb segments around SW arc & South overhang
        for idx in range(1, min(len(terrace_poly) - 1, 15 if lod == 0 else 10)):
            p_a = Vector((terrace_poly[idx][0], terrace_poly[idx][1], Z_EAVE_TOP + 0.25))
            p_b = Vector((terrace_poly[idx + 1][0], terrace_poly[idx + 1][1], Z_EAVE_TOP + 0.25))
            add_oriented_beam(bm, uv, UV_SCIART, p_a, p_b, 0.45, 0.50, "WHITE_CONCRETE")

    # -------------------------------------------------------------------------
    # 2. GRAND WEST CEREMONIAL STAIRCASE & SCALLOPED WING-WALLS (-X Front Plaza)
    # -------------------------------------------------------------------------
    # Staircase rises from X = -52.4 (Z=0.0) to X = -42.0 (Z=3.0), Y = -12.5..+23.5 (36m wide!)
    st_x0, st_x1 = -52.40, -42.00
    st_y0, st_y1 = -12.50, 23.50
    st_cy = 0.5 * (st_y0 + st_y1)
    st_w = st_y1 - st_y0

    if lod == 0:
        n_steps = 15
        dx = (st_x1 - st_x0) / n_steps
        dz = Z_PODIUM / n_steps
        for k in range(n_steps):
            xa = st_x0 + k * dx
            z_top = (k + 1) * dz
            # Solid step prism from z=0 to z_top (no gaps under backface culling)
            add_box(bm, uv, UV_SCIART, 0.5 * (xa + st_x1), st_cy, k * dz, z_top,
                    st_x1 - xa, st_w, "STAIR_GRANITE", top_key="STAIR_GRANITE")
        # Iconic sculptural stepped scalloped white stone wing-walls (photo 02 & 05!)
        for wy in (st_y0 - 0.65, st_y1 + 0.65):
            # 3 stepped-arch rising stone balustrade segments
            segs_ww = [
                (-52.6, -49.2, 0.0, 1.45),
                (-49.2, -45.6, 0.0, 2.55),
                (-45.6, -41.6, 0.0, 3.85),
            ]
            for wx0, wx1, wz0, wz1 in segs_ww:
                add_box(bm, uv, UV_SCIART, 0.5 * (wx0 + wx1), wy, wz0, wz1,
                        wx1 - wx0, 1.15, "WHITE_CONCRETE", top_key="WHITE_CONCRETE")
                # Rounded crest cap arch
                add_cylinder(bm, uv, UV_SCIART, 0.5 * (wx0 + wx1), wy, wz1 - 0.12, wz1 + 0.35,
                             0.58, 0.50, 8, "WHITE_CONCRETE", cap_top=True)
    elif lod == 1:
        n_steps = 5
        dx = (st_x1 - st_x0) / n_steps
        dz = Z_PODIUM / n_steps
        for k in range(n_steps):
            xa = st_x0 + k * dx
            add_box(bm, uv, UV_SCIART, 0.5 * (xa + st_x1), st_cy, k * dz, (k + 1) * dz,
                    st_x1 - xa, st_w, "STAIR_GRANITE", top_key="STAIR_GRANITE")
        for wy in (st_y0 - 0.65, st_y1 + 0.65):
            add_box(bm, uv, UV_SCIART, -47.0, wy, 0.0, 2.8, 10.6, 1.1, "WHITE_CONCRETE")
    else:
        # LOD2 crisp ramp wedge
        add_quad(bm, uv, UV_SCIART, (st_x0, st_y1, 0.0), (st_x0, st_y0, 0.0),
                 (st_x1, st_y0, Z_PODIUM), (st_x1, st_y1, Z_PODIUM), "STAIR_GRANITE")
        add_tri(bm, uv, UV_SCIART, (st_x0, st_y0, 0.0), (st_x1, st_y0, 0.0),
                (st_x1, st_y0, Z_PODIUM), "WHITE_CONCRETE")
        add_tri(bm, uv, UV_SCIART, (st_x1, st_y1, 0.0), (st_x0, st_y1, 0.0),
                (st_x1, st_y1, Z_PODIUM), "WHITE_CONCRETE")

    # South monumental arrival steps facing Furong Rd & Anthropology Museum (-Y, guidemap!)
    if lod <= 1:
        s_steps = 8 if lod == 0 else 3
        sy0, sy1 = -25.2, -18.8
        sx_c, s_w = 2.0, 11.5
        dy = (sy1 - sy0) / s_steps
        dz = 1.6 / s_steps
        for k in range(s_steps):
            ya = sy0 + k * dy
            add_box(bm, uv, UV_SCIART, sx_c, 0.5 * (ya + sy1), k * dz, (k + 1) * dz,
                    s_w, sy1 - ya, "STAIR_GRANITE", top_key="STAIR_GRANITE")
        # South louvered entrance pergola beams (visible in photo 06 bottom-left!)
        if lod == 0:
            for bx in range(-8, 16, 3):
                add_box(bm, uv, UV_SCIART, float(bx), -21.2, Z_EAVE_BOT - 0.3, Z_EAVE_TOP + 0.15,
                        0.45, 5.2, "WHITE_CONCRETE")

    # -------------------------------------------------------------------------
    # 3. RHYTHMIC TALL WHITE COLONNADE COLUMNS (West, SW Curved Drum, South, North Lake)
    # -------------------------------------------------------------------------
    col_segs = 12 if lod == 0 else 6

    def place_column(cx: float, cy: float, z0: float, z1: float, rad: float = 0.46):
        if lod == 2:
            return
        add_cylinder(bm, uv, UV_SCIART, cx, cy, z0, z1, rad, rad * 0.96, col_segs,
                     "WHITE_UPLIT", cap_top=True, cap_bot=False)
        if lod == 0:
            # Signature double neck-ring capital & circular plinth base (photos 02 & 03!)
            add_cylinder(bm, uv, UV_SCIART, cx, cy, z1 - 0.72, z1 - 0.46, rad * 1.18, rad * 1.18,
                         col_segs, "WHITE_CONCRETE", cap_top=True, cap_bot=True)
            add_cylinder(bm, uv, UV_SCIART, cx, cy, z1 - 0.28, z1, rad * 1.24, rad * 1.24,
                         col_segs, "WHITE_CONCRETE", cap_top=True, cap_bot=True)
            add_cylinder(bm, uv, UV_SCIART, cx, cy, z0, z0 + 0.35, rad * 1.18, rad * 1.06,
                         col_segs, "WHITE_CONCRETE", cap_top=True)

    # West Grand Entrance Portico: 10 columns matching exact paired rhythm of photo 02!
    west_col_ys = [-14.2, -9.0, -3.8, -1.6, 11.6, 13.8, 19.0, 24.2, 29.0]
    for cy in west_col_ys:
        place_column(-43.2, cy, Z_PODIUM, Z_EAVE_BOT + 0.05, 0.48)
    # Outer row subtle corner columns
    place_column(-48.5, 29.2, Z_PLINTH, Z_EAVE_BOT + 0.05, 0.48)
    place_column(-48.5, -15.5, Z_PLINTH, Z_EAVE_BOT + 0.05, 0.48)

    # SW Circular-Arc Curved Colonnade Drum (photo 03_入口侧视与曲线基座.jpg!)
    sw_cols = 9 if lod == 0 else 5
    for k in range(sw_cols):
        t = k / max(sw_cols - 1, 1)
        ang = math.radians(174.0 + t * 138.0)
        cx = -39.6 + 11.4 * math.cos(ang)
        cy = -19.6 + 11.3 * math.sin(ang)
        place_column(cx, cy, Z_PLINTH, Z_EAVE_BOT + 0.05, 0.46)

    # South Colonnade along Furong Rd (-Y)
    south_col_pts = [(-22.0, -22.6), (-15.5, -21.2), (-9.0, -19.8), (-2.0, -18.5),
                     (5.0, -17.6), (12.0, -16.7), (19.0, -15.8), (27.5, -10.0), (35.5, -10.0)]
    for cx, cy in south_col_pts:
        place_column(cx, cy, Z_PLINTH, Z_EAVE_BOT + 0.05, 0.45)

    # North Furong Lake Waterfront Colonnade (+Y, photo 04_芙蓉湖对岸全景.jpg!)
    n_lake_cols = 17 if lod == 0 else 9
    for k in range(n_lake_cols):
        cx = -48.0 + k * (93.0 / max(n_lake_cols - 1, 1))
        place_column(cx, 30.4, Z_PLINTH, Z_EAVE_BOT + 0.05, 0.44)
    # Iconic cantilevered horizontal white mid-level waterfront balcony slab (photo 04!)
    if lod <= 1:
        add_box(bm, uv, UV_SCIART, -1.5, 29.0, Z_MID - 0.22, Z_MID + 0.22, 95.5, 4.6,
                "WHITE_CONCRETE", top_key="TERRACE_PAVER", bot_key="WOOD_SOFFIT", skip_bot=(lod >= 1))

    # East Panoramic Glass Drum horizontal white mid-floor spandrel band (photo 06!)
    if lod <= 1:
        e_band_pts = []
        e_n = 10 if lod == 0 else 5
        for k in range(e_n + 1):
            t = k / e_n
            ang = math.radians(-62.0 + t * 116.0)
            e_band_pts.append((40.5 + 11.1 * math.cos(ang), 9.5 + 19.6 * math.sin(ang)))
        for k in range(len(e_band_pts) - 1):
            pa = Vector((e_band_pts[k][0], e_band_pts[k][1], Z_MID))
            pb = Vector((e_band_pts[k + 1][0], e_band_pts[k + 1][1], Z_MID))
            add_oriented_beam(bm, uv, UV_SCIART, pa, pb, 0.55, 0.55, "WHITE_CONCRETE")

    # -------------------------------------------------------------------------
    # 4. RECESSED LOBBY BACKDROP + CURTAIN WALL _Win & _Gls SUB-MESHES (0 MATS!)
    # -------------------------------------------------------------------------
    # Double-height dark architectural interior lobby backing behind _Win curtain wall (0 emissive!)
    if lod <= 1:
        add_quad_exact_uv(
            bm, uv, UV_SCIART,
            (-38.06, 23.6, Z_PODIUM), (-38.06, -12.6, Z_PODIUM),
            (-38.06, -12.6, Z_EAVE_BOT), (-38.06, 23.6, Z_EAVE_BOT),
            "LOBBY_INTERIOR",
        )
        # Vertical & horizontal dark curtain-wall mullions across West entrance facade
        if lod == 0:
            for my in range(-12, 26, 3):
                add_box(bm, uv, UV_SCIART, -38.18, float(my), Z_PODIUM, Z_EAVE_BOT,
                        0.16, 0.16, "DARK_MULLION")
            for mz in (5.6, 7.6):
                add_box(bm, uv, UV_SCIART, -38.18, 5.5, mz - 0.10, mz + 0.10,
                        0.16, 37.5, "DARK_MULLION")

    # _Win submesh (LOD0 only, strictly ZERO materials -> native CS2 day-OFF / night-ON parallax!)
    if bm_win is not None and uv_win is not None and lod == 0:
        # 0) Front grand double-height exhibition lobby curtain wall (-X, 2 stories x 12 rhythmic bays!)
        for by in range(-12, 24, 3):
            y_a, y_b = float(by) + 0.12, float(by) + 2.88
            for z_a, z_b in ((Z_PODIUM + 0.08, 5.48), (5.72, Z_EAVE_BOT - 0.10)):
                add_submesh_quad(
                    bm_win, uv_win,
                    (-38.28, y_b, z_a), (-38.28, y_a, z_a),
                    (-38.28, y_a, z_b), (-38.28, y_b, z_b),
                )
        # 1) North Furong Lake 2-story panoramic glass curtain wall (+Y)
        for z_a, z_b in ((Z_PLINTH + 0.35, Z_MID - 0.30), (Z_MID + 0.30, Z_EAVE_BOT - 0.25)):
            for bx in range(-36, 44, 5):
                add_submesh_quad(
                    bm_win, uv_win,
                    (bx + 4.4, 26.88, z_a), (bx + 0.3, 26.88, z_a),
                    (bx + 0.3, 26.88, z_b), (bx + 4.4, 26.88, z_b),
                )
        # 2) SW Curved Colonnade Drum, South gallery & East panoramic rotunda curtain wall
        for i in range(1, len(core_poly) - 1):
            x0, y0 = core_poly[i]
            x1, y1 = core_poly[i + 1]
            # Skip North wall & West lobby wall (already added cleanly above)
            if y0 > 25.0 and y1 > 25.0:
                continue
            if x0 < -37.5 and x1 < -37.5:
                continue
            dx, dy = x1 - x0, y1 - y0
            elen = math.hypot(dx, dy)
            if elen < 1.8:
                continue
            # Outward normal for CCW polygon edge (x0,y0)->(x1,y1) is (+dy, -dx)/elen
            nx, ny = dy / elen, -dx / elen
            n_bays = max(1, int(elen / 4.2))
            for k in range(n_bays):
                t0 = (k + 0.08) / n_bays
                t1 = (k + 0.92) / n_bays
                px0, py0 = x0 + dx * t0 + nx * 0.08, y0 + dy * t0 + ny * 0.08
                px1, py1 = x0 + dx * t1 + nx * 0.08, y0 + dy * t1 + ny * 0.08
                for z_a, z_b in ((Z_PLINTH + 0.35, Z_MID - 0.30), (Z_MID + 0.30, Z_EAVE_BOT - 0.25)):
                    add_submesh_quad(
                        bm_win, uv_win,
                        (px0, py0, z_a), (px1, py1, z_a),
                        (px1, py1, z_b), (px0, py0, z_b),
                    )

    # -------------------------------------------------------------------------
    # 5. SIGNATURE SCULPTURAL STEEP CONCAVE EMERALD-GREEN ROOF (Z = 10.2 -> 24.8m!)
    # -------------------------------------------------------------------------
    def saddle_ridge_z(x: float) -> float:
        """Concave swooping longitudinal ridge profile along high twin-peak main hall."""
        u = max(0.0, min(1.0, (x - X_GABLE) / (X_SADDLE_END - X_GABLE)))
        # Quadratic concave dip peaking at front (-33.2m: 24.8m) and rear (+6.5m: 22.8m)
        lin = Z_RIDGE_FRONT * (1.0 - u) + Z_RIDGE_REAR * u
        dip = 4.0 * u * (1.0 - u) * 2.4
        return lin - dip

    def concave_slope_pt(x: float, t: float, side: int, z_top: float, y_eave: float,
                         z_eave_base: float = Z_EAVE_TOP) -> Vector:
        """
        Compute 3D point on steep concave emerald roof wing (side=+1 North, side=-1 South).
        t=0 at split ridge blade, t=1 at overhanging Minnan eave.
        """
        y_start = Y_RIDGE + side * SLOT_HALF
        y = y_start + t * (y_eave - y_start)
        # Steep concave curve (~68 deg near apex, flaring gracefully toward eave)
        z = z_eave_base + (z_top - z_eave_base) * ((1.0 - t) ** 2.30)
        # Subtle upturned Minnan eave lip flare at outer 12%
        if t > 0.88:
            z += ((t - 0.88) / 0.12) ** 2 * 0.32
        return Vector((x, y, z))

    # 5A. High Twin-Peak Concave Main Hall Roof (North +Y blade & South -Y blade)
    nx_main = 12 if lod == 0 else (6 if lod == 1 else 3)
    nt_main = 10 if lod == 0 else (5 if lod == 1 else 2)
    roof_thick = 0.55 if lod <= 1 else 0.40

    for side, y_eave in ((+1, Y_NORTH_EAVE), (-1, Y_SOUTH_EAVE)):
        grid = []
        for ix in range(nx_main + 1):
            fx = ix / nx_main
            x = X_GABLE + fx * (X_SADDLE_END - X_GABLE)
            zt = saddle_ridge_z(x)
            # Subtle dramatic forward prow tip flare on the very front gable edge (ix == 0)
            x_eff = x - (0.85 * ((1.0 - 0.0) ** 2) if ix == 0 else 0.0)
            row = []
            for it in range(nt_main + 1):
                t = it / nt_main
                # Front blade edge curves gracefully forward toward apex (LOD0 & LOD1)
                dx_prow = (-1.15 * ((1.0 - t) ** 2.6) * ((1.0 - fx) ** 3.0)) if lod <= 1 else 0.0
                p = concave_slope_pt(x + dx_prow, t, side, zt, y_eave)
                row.append(p)
            grid.append(row)
        add_solid_surface_sheet(
            bm, uv, UV_SCIART, grid, roof_thick,
            top_key="EMERALD_ROOF", bot_key="WOOD_SOFFIT", edge_key="WHITE_CONCRETE",
            u_repeats=3 if lod <= 1 else 1,
            skip_bot=(lod >= 2),
        )

    # 5B. BOLD EXPOSED WHITE CONCRETE STRUCTURAL DIAGONAL RIB-FINS on BOTH Steep Slopes!
    # (Signature feature visible in photos 03, 04, 05, 06, 07!)
    if lod <= 1:
        n_ribs = 9 if lod == 0 else 5
        rib_segs = 8 if lod == 0 else 4
        for side, y_eave in ((+1, Y_NORTH_EAVE), (-1, Y_SOUTH_EAVE)):
            for r_i in range(n_ribs):
                fx = (r_i + 0.5) / n_ribs
                x = X_GABLE + 1.8 + fx * (X_SADDLE_END - X_GABLE - 3.0)
                zt = saddle_ridge_z(x)
                pts_rib = []
                for s in range(rib_segs + 1):
                    t = (s / rib_segs) * 0.72  # Sweeps down upper 72% of slope!
                    p = concave_slope_pt(x, t, side, zt, y_eave)
                    # Rib stands boldly proud above the emerald tiles
                    p.z += 0.42 * (1.0 - 0.35 * (s / rib_segs))
                    pts_rib.append(p)
                for s in range(rib_segs):
                    add_oriented_beam(bm, uv, UV_SCIART, pts_rib[s], pts_rib[s + 1],
                                      0.52, 0.78, "WHITE_CONCRETE")

    # 5C. East Sweeping Concave Hipped Roof Tail (X = +6.5 -> +52.2m) + Upturned Minnan Corners!
    # Sweeps down over the East hall & rounded panoramic glass drum (photos 04, 06, 07!)
    nx_east = 10 if lod == 0 else (5 if lod == 1 else 2)
    nt_east = 8 if lod == 0 else (4 if lod == 1 else 2)

    def east_ridge_z(fx: float) -> float:
        # Concave sweep from Z=22.8 at X=6.5 down to Z=11.0 at X=52.2!
        z = Z_EAVE_TOP + 0.8 + (Z_RIDGE_REAR - (Z_EAVE_TOP + 0.8)) * ((1.0 - fx) ** 2.15)
        if fx > 0.85:
            z += ((fx - 0.85) / 0.15) ** 2 * 0.85  # Upturned East Minnan tail horn!
        return z

    for side, y_eave_start, y_eave_end in ((+1, Y_NORTH_EAVE, 31.8), (-1, Y_SOUTH_EAVE, -10.8)):
        grid_e = []
        for ix in range(nx_east + 1):
            fx = ix / nx_east
            x = X_SADDLE_END + fx * (X_EAST_EAVE - X_SADDLE_END)
            zt = east_ridge_z(fx)
            y_eave = y_eave_start + fx * (y_eave_end - y_eave_start)
            # Ridge slot pinches gracefully closed toward East hip apex
            y_r = Y_RIDGE + side * SLOT_HALF * (1.0 - fx)
            # Slight upturned corner horn at East outer corners (photo 04 left!)
            corner_lift = 1.25 * (fx ** 3.0)
            row = []
            for it in range(nt_east + 1):
                t = it / nt_east
                y = y_r + t * (y_eave - y_r)
                z = Z_EAVE_TOP + (zt - Z_EAVE_TOP) * ((1.0 - t) ** 2.0) + corner_lift * (t ** 2.2)
                row.append(Vector((x, y, z)))
            grid_e.append(row)
        add_solid_surface_sheet(
            bm, uv, UV_SCIART, grid_e, roof_thick,
            top_key="EMERALD_ROOF", bot_key="WOOD_SOFFIT", edge_key="EMERALD_ACCENT",
            u_repeats=3 if lod <= 1 else 1,
            skip_bot=(lod >= 2),
        )

    # 5D. Recessed Central Upper Rooftop Sky-Court & Structural Louver Atrium (photo 06!)
    # Slopes gracefully into the East roof contour instead of protruding above it
    if lod <= 1:
        sc_x0, sc_x1 = 8.0, 25.0
        sc_y0, sc_y1 = -0.8, 10.8
        sc_cx, sc_cy = 0.5 * (sc_x0 + sc_x1), 0.5 * (sc_y0 + sc_y1)
        # Sloped side parapet beams matching East roof falloff cleanly!
        for sy_w in (sc_y0, sc_y1):
            add_oriented_beam(bm, uv, UV_SCIART,
                              Vector((sc_x0, sy_w, 18.6)), Vector((sc_x1, sy_w, 13.8)),
                              0.65, 1.35, "WHITE_CONCRETE")
        add_box(bm, uv, UV_SCIART, sc_x0, sc_cy, 13.5, 19.2, 0.75, sc_y1 - sc_y0 + 0.5, "WHITE_CONCRETE")
        add_box(bm, uv, UV_SCIART, sc_x1, sc_cy, 11.5, 14.3, 0.75, sc_y1 - sc_y0 + 0.5, "WHITE_CONCRETE")
        n_lv = 8 if lod == 0 else 4
        for k in range(n_lv):
            ft = k / max(n_lv - 1, 1)
            lx = sc_x0 + 1.1 + ft * (sc_x1 - sc_x0 - 2.2)
            lz = 18.5 - ft * 4.5
            add_box(bm, uv, UV_SCIART, lx, sc_cy, lz - 0.30, lz + 0.30, 0.50, sc_y1 - sc_y0 + 0.4, "WHITE_CONCRETE")
        # Dark tinted rooftop skylight glazing panel inside sky-court (non-emissive)
        if lod == 0:
            add_quad(
                bm, uv, UV_SCIART,
                (sc_x0 + 0.5, sc_y0 + 0.4, 17.9), (sc_x1 - 0.5, sc_y0 + 0.4, 13.4),
                (sc_x1 - 0.5, sc_y1 - 0.4, 13.4), (sc_x0 + 0.5, sc_y1 - 0.4, 17.9),
                "LOBBY_INTERIOR",
            )

    # -------------------------------------------------------------------------
    # 6. ICONIC FRONT TRIANGULAR WHITE GEOMETRIC TRUSS GABLE (X = -33.2m, facing -X!)
    #    Matched directly to photos 02_正面大台阶.jpg, 03, 05_侧面斜视与屋面构件.webp!
    # -------------------------------------------------------------------------
    # 6A. Bold sweeping white concave triangular verge beams framing the front gable
    verge_segs = 10 if lod == 0 else (5 if lod == 1 else 2)
    for side, y_eave in ((+1, Y_NORTH_EAVE), (-1, Y_SOUTH_EAVE)):
        vpts = []
        for s in range(verge_segs + 1):
            t = s / verge_segs
            dx_prow = -1.25 * ((1.0 - t) ** 2.6)
            p = concave_slope_pt(X_GABLE - 0.35 + dx_prow, t, side, Z_RIDGE_FRONT + 0.25, y_eave)
            vpts.append(p)
        for s in range(verge_segs):
            add_oriented_beam(bm, uv, UV_SCIART, vpts[s], vpts[s + 1],
                              1.45 if lod <= 1 else 1.2, 0.95, "WHITE_UPLIT")

    # 6B. Recessed triangular gable dark backing wall (solid so zero holes under backface culling)
    g_x_wall = X_GABLE + 1.2
    # Approximate triangular gable interior cleanly using left & right concave halves
    for side, y_eave in ((+1, Y_NORTH_EAVE - 1.5), (-1, Y_SOUTH_EAVE + 1.5)):
        pts_tri = [(g_x_wall, Y_RIDGE, Z_EAVE_TOP)]
        sub_n = 6 if lod <= 1 else 2
        for s in range(sub_n + 1):
            t = s / sub_n
            p = concave_slope_pt(g_x_wall, t, side, Z_RIDGE_FRONT - 1.6, y_eave)
            pts_tri.append((g_x_wall, p.y, p.z))
        # Build fan triangles outward toward -X
        c_pt = (g_x_wall, Y_RIDGE, Z_EAVE_TOP)
        for s in range(sub_n):
            p_a = pts_tri[1 + s]
            p_b = pts_tri[2 + s]
            # Check -X outward normal
            va = Vector(p_a) - Vector(c_pt)
            vb = Vector(p_b) - Vector(c_pt)
            if va.cross(vb).x < 0:
                add_tri(bm, uv, UV_SCIART, c_pt, p_a, p_b, "DARK_MULLION")
            else:
                add_tri(bm, uv, UV_SCIART, c_pt, p_b, p_a, "DARK_MULLION")

    # Rear closing gable wall at X_SADDLE_END (+6.5m) tucked safely below roof shell!
    if lod <= 1:
        add_tri(bm, uv, UV_SCIART,
                (X_SADDLE_END, Y_SOUTH_EAVE + 5.5, Z_EAVE_TOP),
                (X_SADDLE_END, Y_NORTH_EAVE - 5.5, Z_EAVE_TOP),
                (X_SADDLE_END, Y_RIDGE, Z_RIDGE_REAR - 2.2),
                "WHITE_CONCRETE")

    # 6C. 3-Tier White Concrete Geometric Truss Grid + Cantilevered Visor + Medallion + Plaque!
    if lod <= 1:
        # Exact analytical inverse of concave roof curve so horizontal beams sit 100% FLUSH inside verges!
        def gable_half_span_at_z(z_val: float) -> tuple[float, float]:
            frac = max(0.0, min(0.98, (z_val - Z_EAVE_TOP) / (Z_RIDGE_FRONT - Z_EAVE_TOP)))
            t_v = 1.0 - (frac ** (1.0 / 2.30))
            y_n = Y_RIDGE + SLOT_HALF + t_v * (Y_NORTH_EAVE - (Y_RIDGE + SLOT_HALF)) - 0.95
            y_s = Y_RIDGE - SLOT_HALF + t_v * (Y_SOUTH_EAVE - (Y_RIDGE - SLOT_HALF)) + 0.95
            return y_s, y_n

        for hz in (12.2, 14.4, 16.5, 18.8):
            ys_l, yn_r = gable_half_span_at_z(hz)
            if yn_r > ys_l + 1.0:
                add_box(bm, uv, UV_SCIART, X_GABLE + 0.15, 0.5 * (ys_l + yn_r), hz - 0.26, hz + 0.26,
                        1.0, yn_r - ys_l, "WHITE_UPLIT")
        # Vertical white structural truss mullions clamped cleanly below concave roof curve
        for dy in (-10.5, -7.0, -3.5, 0.0, 3.5, 7.0, 10.5):
            span_side = (Y_NORTH_EAVE - Y_RIDGE - SLOT_HALF) if dy >= 0 else (Y_RIDGE - SLOT_HALF - Y_SOUTH_EAVE)
            t_est = min(0.96, max(0.0, (abs(dy) - SLOT_HALF) / max(span_side, 1.0)))
            z_lim = Z_EAVE_TOP + (Z_RIDGE_FRONT - 1.4 - Z_EAVE_TOP) * ((1.0 - t_est) ** 2.30)
            if z_lim > Z_EAVE_TOP + 1.0:
                add_box(bm, uv, UV_SCIART, X_GABLE + 0.15, Y_RIDGE + dy, Z_EAVE_TOP, z_lim,
                        0.85, 0.52, "WHITE_UPLIT")

        # Cantilevered horizontal white rectangular sun-visor slab right below split apex (photo 02!)
        add_box(bm, uv, UV_SCIART, X_GABLE - 1.9, Y_RIDGE, 20.35, 20.85, 3.8, 5.8,
                "WHITE_CONCRETE", top_key="WHITE_CONCRETE", bot_key="WHITE_CONCRETE", skip_bot=False)

        # Sculpted Circular Dark-Bronze Relief Medallion directly below visor (photo 02 & 05!)
        med_r = 1.32
        med_cx, med_cy, med_cz = X_GABLE - 0.48, Y_RIDGE, 18.65
        add_box(bm, uv, UV_SCIART, med_cx + 0.18, med_cy, med_cz - med_r, med_cz + med_r,
                0.30, med_r * 2.0, "DARK_MULLION")
        # Exact 1:1 circular emblem quad facing -X (viewer LEFT = +Y, RIGHT = -Y)
        add_quad_exact_uv(
            bm, uv, UV_SCIART,
            (med_cx, med_cy + med_r, med_cz - med_r),
            (med_cx, med_cy - med_r, med_cz - med_r),
            (med_cx, med_cy - med_r, med_cz + med_r),
            (med_cx, med_cy + med_r, med_cz + med_r),
            "BRONZE_MEDALLION",
        )

        # Iconic Horizontal Plaque: "廈門大學科學藝術中心" (exact left-to-right facing -X!)
        pl_x = X_GABLE - 0.62
        pl_w = 10.6
        pl_z0, pl_z1 = 15.80, 17.25
        add_box(bm, uv, UV_SCIART, pl_x + 0.22, Y_RIDGE, pl_z0, pl_z1, 0.36, pl_w + 0.2, "DARK_MULLION")
        add_quad_exact_uv(
            bm, uv, UV_SCIART,
            (pl_x, Y_RIDGE + pl_w * 0.5, pl_z0),  # viewer bottom-LEFT (+Y) -> u0,v0
            (pl_x, Y_RIDGE - pl_w * 0.5, pl_z0),  # viewer bottom-RIGHT (-Y) -> u1,v0
            (pl_x, Y_RIDGE - pl_w * 0.5, pl_z1),  # viewer top-RIGHT (-Y) -> u1,v1
            (pl_x, Y_RIDGE + pl_w * 0.5, pl_z1),  # viewer top-LEFT (+Y) -> u0,v1
            "PLAQUE_SCIART",
        )

        # Lower row of 9 sweeping angled white concrete diagonal rib-struts over mini entrance skylight!
        # (Unmistakable signature detail seen in photo 05_侧面斜视与屋面构件.webp & 07!)
        n_diag = 9 if lod == 0 else 5
        for k in range(n_diag):
            dy = -9.6 + k * (19.2 / max(n_diag - 1, 1))
            p_top = Vector((X_GABLE - 0.2, Y_RIDGE + dy, 14.35))
            p_mid = Vector((X_GABLE - 3.6, Y_RIDGE + dy, 11.75))
            p_bot = Vector((X_GABLE - 6.8, Y_RIDGE + dy, 10.55))
            add_oriented_beam(bm, uv, UV_SCIART, p_top, p_mid, 0.36, 0.58, "WHITE_UPLIT")
            add_oriented_beam(bm, uv, UV_SCIART, p_mid, p_bot, 0.36, 0.55, "WHITE_UPLIT")
        # Mini pitched Minnan skylight canopy base with warm red gable triangle (photo 05 & 07!)
        sk_x0, sk_x1 = X_GABLE - 6.8, X_GABLE - 2.6
        add_tri(bm, uv, UV_SCIART,
                (sk_x0, Y_RIDGE + 9.6, Z_EAVE_TOP),
                (sk_x0, Y_RIDGE - 9.6, Z_EAVE_TOP),
                (sk_x0, Y_RIDGE, 11.85),
                "MINNAN_GABLE_RED")
        # Mini pitched Minnan skylight canopy panes (clean dark architectural glass on main mesh)
        if lod == 0:
            add_quad(
                bm, uv, UV_SCIART,
                (sk_x0, Y_RIDGE + 9.4, 10.55), (sk_x0, Y_RIDGE - 9.4, 10.55),
                (sk_x1, Y_RIDGE - 9.4, 12.15), (sk_x1, Y_RIDGE + 9.4, 12.15),
                "LOBBY_INTERIOR",
            )
        # Front triangular truss gable glazing converted to native CS2 _Win parallax bays!
        # (Cleanly inset between white concrete truss tiers & mullions, proud of dark backing!)
        if bm_win is not None and uv_win is not None and lod == 0:
            gx_win = X_GABLE + 0.78
            gable_tiers = [
                (Z_EAVE_TOP + 0.15, 11.90, (-10.1, -6.7, -3.2, 0.3, 3.8, 7.3)),
                (12.50, 14.10, (-6.7, -3.2, 0.3, 3.8)),
                (14.70, 16.18, (-6.7, -3.2, 0.3, 3.8)),
                (17.32, 18.50, (-3.2, 0.3)),
            ]
            for zb_g, zt_g, bay_starts in gable_tiers:
                ys_lim, yn_lim = gable_half_span_at_z(zt_g + 0.15)
                for dy0 in bay_starts:
                    ya = max(ys_lim + 0.35, Y_RIDGE + dy0)
                    yb = min(yn_lim - 0.35, Y_RIDGE + dy0 + 2.90)
                    if yb - ya >= 1.10:
                        add_submesh_quad(
                            bm_win, uv_win,
                            (gx_win, yb, zb_g), (gx_win, ya, zb_g),
                            (gx_win, ya, zt_g), (gx_win, yb, zt_g),
                        )


# =============================================================================
# ASSET 2: XMUAnthropologyMuseum (人类博物馆 / 博学楼, 1923, 49.8m x 19.2m x 15.6m)
# =============================================================================
def add_arch_bay(bm, uv, uv_dict: dict, cx: float, y_front: float, depth: float,
                 bay_w: float, arch_r: float, z_base: float, z_spring: float, z_top: float,
                 front_key: str, intrados_key: str, segs: int = 8):
    """
    Build a true semicircular granite arch wall bay facing -Y with solid masonry spandrels
    and a recessed deep vaulted intrados (soffit) so ZERO holes appear under backface culling!
    """
    hw = bay_w * 0.5
    x_l, x_r = cx - hw, cx + hw
    y_back = y_front + depth

    # Left & right vertical pier jambs from z_base to z_spring
    pier_w = hw - arch_r
    if pier_w > 0.05:
        add_box(bm, uv, uv_dict, x_l + pier_w * 0.5, y_front + depth * 0.5, z_base, z_spring,
                pier_w, depth, front_key, top_key=front_key, skip_top=True)
        add_box(bm, uv, uv_dict, x_r - pier_w * 0.5, y_front + depth * 0.5, z_base, z_spring,
                pier_w, depth, front_key, top_key=front_key, skip_top=True)

    # Semicircular arch curve from theta = pi (left) down to 0 (right)
    pts_arc = []
    for k in range(segs + 1):
        ang = math.pi * (1.0 - k / segs)
        ax = cx + arch_r * math.cos(ang)
        az = z_spring + arch_r * math.sin(ang)
        pts_arc.append((ax, az))

    # Front spandrel wall (-Y outward): quads from each arc chord up to z_top!
    # Also outer shoulder quads from x_l to cx-arch_r and cx+arch_r to x_r
    if pier_w > 0.05:
        add_quad(bm, uv, uv_dict, (x_l, y_front, z_spring), (cx - arch_r, y_front, z_spring),
                 (cx - arch_r, y_front, z_top), (x_l, y_front, z_top), front_key)
        add_quad(bm, uv, uv_dict, (cx + arch_r, y_front, z_spring), (x_r, y_front, z_spring),
                 (x_r, y_front, z_top), (cx + arch_r, y_front, z_top), front_key)

    for k in range(segs):
        ax0, az0 = pts_arc[k]
        ax1, az1 = pts_arc[k + 1]
        # Front spandrel face (-Y outward): (ax0,z0)->(ax1,z1)->(ax1,z_top)->(ax0,z_top)
        add_quad(bm, uv, uv_dict, (ax0, y_front, az0), (ax1, y_front, az1),
                 (ax1, y_front, z_top), (ax0, y_front, z_top), front_key)
        # Rear spandrel face (+Y outward, inside loggia)
        add_quad(bm, uv, uv_dict, (ax1, y_back, az1), (ax0, y_back, az0),
                 (ax0, y_back, z_top), (ax1, y_back, z_top), intrados_key)
        # Vaulted arch intrados underside (facing downward/inward toward opening!)
        # Vector (ax1-ax0, 0, az1-az0) x (0, +depth, 0) points INWARD toward arch center!
        add_quad(bm, uv, uv_dict, (ax0, y_front, az0), (ax0, y_back, az0),
                 (ax1, y_back, az1), (ax1, y_front, az1), intrados_key)
        # Subtle protruding dressed granite voussoir archivolts ring on front (-Y)!
        if segs >= 6:
            r_out = arch_r + 0.24
            ang0 = math.pi * (1.0 - k / segs)
            ang1 = math.pi * (1.0 - (k + 1) / segs)
            ox0, oz0 = cx + r_out * math.cos(ang0), z_spring + r_out * math.sin(ang0)
            ox1, oz1 = cx + r_out * math.cos(ang1), z_spring + r_out * math.sin(ang1)
            yf2 = y_front - 0.05
            add_quad(bm, uv, uv_dict, (ax0, yf2, az0), (ax1, yf2, az1),
                     (ox1, yf2, oz1), (ox0, yf2, oz0), "GRANITE_TRIM")


def add_window_unit(bm, uv, bm_win, uv_win, cx: float, cy: float, zb: float, zt: float,
                    w: float, normal_dir: str, lod: int = 0, shutters: bool = True):
    """Add framed classical granite window + crimson louvered shutters + zero-mat _Win quad."""
    hw = w * 0.5
    off_w = 0.06
    off_s = 0.04
    sh_w = 0.38

    if normal_dir == "-Y":
        if bm_win is not None and lod == 0:
            add_submesh_quad(bm_win, uv_win,
                             (cx - hw, cy - off_w, zb), (cx + hw, cy - off_w, zb),
                             (cx + hw, cy - off_w, zt), (cx - hw, cy - off_w, zt))
        if lod == 0:
            add_box(bm, uv, UV_MUSEUM, cx, cy - 0.08, zb - 0.14, zb, w + 0.35, 0.26, "GRANITE_TRIM")
            add_box(bm, uv, UV_MUSEUM, cx, cy - 0.07, zt, zt + 0.18, w + 0.35, 0.24, "GRANITE_TRIM")
            if shutters:
                add_box(bm, uv, UV_MUSEUM, cx - hw - sh_w * 0.5, cy - off_s, zb, zt, sh_w, 0.12, "CRIMSON_SHUTTER")
                add_box(bm, uv, UV_MUSEUM, cx + hw + sh_w * 0.5, cy - off_s, zb, zt, sh_w, 0.12, "CRIMSON_SHUTTER")
        elif lod == 1 and shutters:
            add_quad(bm, uv, UV_MUSEUM, (cx - hw - 0.25, cy - off_w, zb), (cx + hw + 0.25, cy - off_w, zb),
                     (cx + hw + 0.25, cy - off_w, zt), (cx - hw - 0.25, cy - off_w, zt), "CRIMSON_SHUTTER")
    elif normal_dir == "+Y":
        if bm_win is not None and lod == 0:
            add_submesh_quad(bm_win, uv_win,
                             (cx + hw, cy + off_w, zb), (cx - hw, cy + off_w, zb),
                             (cx - hw, cy + off_w, zt), (cx + hw, cy + off_w, zt))
        if lod == 0:
            add_box(bm, uv, UV_MUSEUM, cx, cy + 0.08, zb - 0.14, zb, w + 0.35, 0.26, "GRANITE_TRIM")
            add_box(bm, uv, UV_MUSEUM, cx, cy + 0.07, zt, zt + 0.18, w + 0.35, 0.24, "GRANITE_TRIM")
            if shutters:
                add_box(bm, uv, UV_MUSEUM, cx - hw - sh_w * 0.5, cy + off_s, zb, zt, sh_w, 0.12, "CRIMSON_SHUTTER")
                add_box(bm, uv, UV_MUSEUM, cx + hw + sh_w * 0.5, cy + off_s, zb, zt, sh_w, 0.12, "CRIMSON_SHUTTER")
        elif lod == 1 and shutters:
            add_quad(bm, uv, UV_MUSEUM, (cx + hw + 0.25, cy + off_w, zb), (cx - hw - 0.25, cy + off_w, zb),
                     (cx - hw - 0.25, cy + off_w, zt), (cx + hw + 0.25, cy + off_w, zt), "CRIMSON_SHUTTER")
    elif normal_dir == "-X":
        if bm_win is not None and lod == 0:
            add_submesh_quad(bm_win, uv_win,
                             (cx - off_w, cy + hw, zb), (cx - off_w, cy - hw, zb),
                             (cx - off_w, cy - hw, zt), (cx - off_w, cy + hw, zt))
        if lod == 0:
            add_box(bm, uv, UV_MUSEUM, cx - 0.08, cy, zb - 0.14, zb, 0.26, w + 0.35, "GRANITE_TRIM")
            add_box(bm, uv, UV_MUSEUM, cx - 0.07, cy, zt, zt + 0.18, 0.24, w + 0.35, "GRANITE_TRIM")
            if shutters:
                add_box(bm, uv, UV_MUSEUM, cx - off_s, cy - hw - sh_w * 0.5, zb, zt, 0.12, sh_w, "CRIMSON_SHUTTER")
                add_box(bm, uv, UV_MUSEUM, cx - off_s, cy + hw + sh_w * 0.5, zb, zt, 0.12, sh_w, "CRIMSON_SHUTTER")
        elif lod == 1 and shutters:
            add_quad(bm, uv, UV_MUSEUM, (cx - off_w, cy + hw + 0.25, zb), (cx - off_w, cy - hw - 0.25, zb),
                     (cx - off_w, cy - hw - 0.25, zt), (cx - off_w, cy + hw + 0.25, zt), "CRIMSON_SHUTTER")
    elif normal_dir == "+X":
        if bm_win is not None and lod == 0:
            add_submesh_quad(bm_win, uv_win,
                             (cx + off_w, cy - hw, zb), (cx + off_w, cy + hw, zb),
                             (cx + off_w, cy + hw, zt), (cx + off_w, cy - hw, zt))
        if lod == 0:
            add_box(bm, uv, UV_MUSEUM, cx + 0.08, cy, zb - 0.14, zb, 0.26, w + 0.35, "GRANITE_TRIM")
            add_box(bm, uv, UV_MUSEUM, cx + 0.07, cy, zt, zt + 0.18, 0.24, w + 0.35, "GRANITE_TRIM")
            if shutters:
                add_box(bm, uv, UV_MUSEUM, cx + off_s, cy - hw - sh_w * 0.5, zb, zt, 0.12, sh_w, "CRIMSON_SHUTTER")
                add_box(bm, uv, UV_MUSEUM, cx + off_s, cy + hw + sh_w * 0.5, zb, zt, 0.12, sh_w, "CRIMSON_SHUTTER")
        elif lod == 1 and shutters:
            add_quad(bm, uv, UV_MUSEUM, (cx + off_w, cy - hw - 0.25, zb), (cx + off_w, cy + hw + 0.25, zb),
                     (cx + off_w, cy + hw + 0.25, zt), (cx + off_w, cy - hw - 0.25, zt), "CRIMSON_SHUTTER")


def add_historic_bronze_cannon(bm, uv, cx: float, cy: float, yaw_deg: float, lod: int = 0):
    """
    Authentic Qing/Ming cast bronze cannon on a stepped trapezoidal Fujian granite plinth
    (calibrated directly against photos 02_北面全景.jpg, 03_中央拱券与题匾.jpg, 04_门廊斜视.jpg)!
    """
    yaw = math.radians(yaw_deg)
    # 3-tier stepped Fujian granite pedestal
    add_box(bm, uv, UV_MUSEUM, cx, cy, 0.0, 0.32, 2.55, 1.75, "GRANITE_ASHLAR", top_key="GRANITE_TRIM", yaw=yaw)
    add_box(bm, uv, UV_MUSEUM, cx, cy, 0.32, 0.72, 2.10, 1.38, "GRANITE_ASHLAR", top_key="GRANITE_TRIM", yaw=yaw)
    add_box(bm, uv, UV_MUSEUM, cx, cy, 0.72, 1.12, 1.60, 0.98, "GRANITE_TRIM", top_key="GRANITE_TRIM", yaw=yaw)

    if lod == 0:
        # 4 low corner granite bollards around cannon plinth (visible in photo 03 & 04!)
        ca, sa = math.cos(yaw), math.sin(yaw)
        for lx in (-1.12, 1.12):
            for ly in (-0.74, 0.74):
                bx = cx + lx * ca - ly * sa
                by = cy + lx * sa + ly * ca
                add_box(bm, uv, UV_MUSEUM, bx, by, 0.30, 0.62, 0.22, 0.22, "GRANITE_TRIM")

    # Tapered cast bronze cannon barrel pitched upward +15 deg toward -Y plaza!
    segs = 10 if lod == 0 else 6
    pitch = math.radians(15.0)
    # Local cannon axis points along local -Y (forward out toward street), pitched upward +Z
    fwd_local = Vector((0.0, -math.cos(pitch), math.sin(pitch)))
    rot_z = Matrix.Rotation(yaw, 3, 'Z')
    axis = (rot_z @ fwd_local).normalized()
    right = (rot_z @ Vector((1.0, 0.0, 0.0))).normalized()
    up = axis.cross(right).normalized()  # Note: (-Y) x (+X) = +Z!
    if up.z < 0:
        up = -up
    origin = Vector((cx, cy, 1.26))

    # Strictly monotonic lathe profile along barrel: breech knob (-1.08m) -> flared muzzle (+1.38m)
    if lod == 0:
        profile = [
            (-1.12, 0.07), (-1.00, 0.15), (-0.90, 0.24),
            (-0.30, 0.22), (-0.24, 0.25), (-0.18, 0.21),
            (0.65, 0.17), (0.72, 0.20), (0.78, 0.16),
            (1.22, 0.15), (1.30, 0.21), (1.38, 0.19),
        ]
    else:
        profile = [(-1.00, 0.22), (0.20, 0.18), (1.30, 0.16)]

    rings = []
    for s, r in profile:
        center = origin + axis * s
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            p = center + right * (r * math.cos(ang)) + up * (r * math.sin(ang))
            ring.append(bm.verts.new(p))
        rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        s_mid = 0.5 * (profile[k][0] + profile[k + 1][0])
        c_mid = origin + axis * s_mid
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - c_mid) < 0.0:
                f.normal_flip()
                f.normal_update()
            map_face_uv(f, uv, UV_MUSEUM, "BRONZE_CANNON")
    # Breech & muzzle solid triangle-fan caps (strictly <=4 verts for FBX tangent space!)
    c_breech = bm.verts.new(origin + axis * profile[0][0])
    for i in range(segs):
        j = (i + 1) % segs
        fb = bm.faces.new((c_breech, rings[0][j], rings[0][i]))
        fb.normal_update()
        if fb.normal.dot(-axis) < 0:
            fb.normal_flip()
        map_face_uv(fb, uv, UV_MUSEUM, "BRONZE_CANNON")
    c_muzzle = bm.verts.new(origin + axis * profile[-1][0])
    for i in range(segs):
        j = (i + 1) % segs
        fm = bm.faces.new((c_muzzle, rings[-1][i], rings[-1][j]))
        fm.normal_update()
        if fm.normal.dot(axis) < 0:
            fm.normal_flip()
        map_face_uv(fm, uv, UV_MUSEUM, "BRONZE_CANNON")


def add_heritage_lamp_post(bm, uv, cx: float, cy: float, lod: int = 0):
    """Classic white heritage museum garden lamp post (photos 03 & 05)."""
    if lod >= 1:
        return
    # White post shaft mapped to lower UV half (v: 0.0 -> 0.45, non-emissive)
    add_cylinder(bm, uv, UV_MUSEUM, cx, cy, 0.0, 0.45, 0.14, 0.10, 8,
                 "LAMP_POST_WHITE", cap_top=True, v_span=(0.0, 0.40))
    add_cylinder(bm, uv, UV_MUSEUM, cx, cy, 0.45, 2.75, 0.065, 0.055, 8,
                 "LAMP_POST_WHITE", cap_top=True, v_span=(0.0, 0.40))
    # Glowing lantern head mapped to upper UV half (v: 0.60 -> 0.98, bright crisp white in _Emissive!)
    add_cylinder(bm, uv, UV_MUSEUM, cx, cy, 2.75, 3.22, 0.13, 0.24, 6,
                 "LAMP_POST_WHITE", cap_top=True, cap_bot=True, v_span=(0.60, 0.98))
    # Pyramidal top cap
    add_cylinder(bm, uv, UV_MUSEUM, cx, cy, 3.22, 3.40, 0.28, 0.03, 6,
                 "LAMP_POST_WHITE", cap_top=True, cap_bot=True, v_span=(0.0, 0.35))


def add_pitched_gable_roof(bm, uv, uv_dict: dict, cx: float, cy: float, z_eave: float,
                           sx: float, sy: float, roof_h: float, ridge_axis: str = "X",
                           overhang: float = 0.65, lod: int = 0):
    """Clean pitched gabled terracotta roof with solid soffit, gable end infill & crisp white ridge."""
    ex, ey = sx + 2.0 * overhang, sy + 2.0 * overhang
    if ridge_axis == "Y":
        def tr(lx, ly, lz):
            return (cx - ly, cy + lx, lz)
        L, W = ey, ex
    else:
        def tr(lx, ly, lz):
            return (cx + lx, cy + ly, lz)
        L, W = ex, ey

    hl, hw = L * 0.5, W * 0.5
    z_top = z_eave + roof_h
    thick = 0.26

    # Two pitched roof slopes as solid sheets subdivided cleanly for crisp 1:1 terracotta tile scale!
    n_seg_l = max(2, int(round(L / 7.5))) if lod <= 1 else 1
    for side in (-1, +1):
        grid = []
        for il in range(n_seg_l + 1):
            lx = -hl + (il / n_seg_l) * L
            grid.append([Vector(tr(lx, 0.0, z_top)), Vector(tr(lx, side * hw, z_eave))])
        add_solid_surface_sheet(bm, uv, uv_dict, grid, thick,
                                top_key="TERRACOTTA_ROOF", bot_key="GRANITE_TRIM",
                                edge_key="GRANITE_TRIM", u_repeats=n_seg_l)

    # Solid gable end triangles (outward facing along -L and +L)
    p_w0 = tr(-hl, -hw, z_eave - thick)
    p_w1 = tr(-hl, hw, z_eave - thick)
    p_wt = tr(-hl, 0.0, z_top - thick * 0.5)
    # Check outward normal toward tr(-1, 0, 0)
    out_w = Vector(tr(-1, 0, 0)) - Vector(tr(0, 0, 0))
    if (Vector(p_w1) - Vector(p_w0)).cross(Vector(p_wt) - Vector(p_w0)).dot(out_w) >= 0:
        add_tri(bm, uv, uv_dict, p_w0, p_w1, p_wt, "GRANITE_ASHLAR")
    else:
        add_tri(bm, uv, uv_dict, p_w1, p_w0, p_wt, "GRANITE_ASHLAR")

    p_e0 = tr(hl, -hw, z_eave - thick)
    p_e1 = tr(hl, hw, z_eave - thick)
    p_et = tr(hl, 0.0, z_top - thick * 0.5)
    out_e = Vector(tr(1, 0, 0)) - Vector(tr(0, 0, 0))
    if (Vector(p_e1) - Vector(p_e0)).cross(Vector(p_et) - Vector(p_e0)).dot(out_e) >= 0:
        add_tri(bm, uv, uv_dict, p_e0, p_e1, p_et, "GRANITE_ASHLAR")
    else:
        add_tri(bm, uv, uv_dict, p_e1, p_e0, p_et, "GRANITE_ASHLAR")

    # Crisp white lime-stuccoed Minnan roof ridge beam (LOD0 & LOD1)
    if lod <= 1:
        rx = L + 0.15 if ridge_axis == "X" else 0.36
        ry = 0.36 if ridge_axis == "X" else L + 0.15
        add_box(bm, uv, uv_dict, cx, cy, z_top - 0.12, z_top + 0.34, rx, ry, "RIDGE_WHITE")


def build_anthropology_museum(bm, uv, bm_win, uv_win, lod: int = 0):
    """Build XMUAnthropologyMuseum (1923 Bo Xue Lou, 49.8m x 19.2m x 15.6m) at LOD0/1/2."""
    # Exact blueprint H-plan dimensions
    W_TOTAL = 49.80
    D_TOTAL = 19.20
    WING_W = 9.10     # Symmetrical West & East end pavilions (X: [-24.9,-15.8], [+15.8,+24.9])
    CTR_X = 15.80     # Central wing half-width (31.6m wide)
    CTR_Y = 6.40      # Central wing half-depth (12.8m deep)
    WING_Y = 9.60     # End wings half-depth (19.2m deep)

    Z_PLINTH = 0.55
    Z_F1_TOP = 4.45
    Z_F2_TOP = 8.40
    Z_EAVE = 12.10

    # -------------------------------------------------------------------------
    # 1. H-PLAN 3-STORY FUJIAN GRANITE MAIN VOLUMES
    # -------------------------------------------------------------------------
    # Raised granite base plinth under entire H-plan
    add_box(bm, uv, UV_MUSEUM, 0.0, 0.0, 0.0, Z_PLINTH, CTR_X * 2.0 + 0.2, CTR_Y * 2.0 + 0.2, "GRANITE_TRIM")
    for sx_c in (-20.35, +20.35):
        add_box(bm, uv, UV_MUSEUM, sx_c, 0.0, 0.0, Z_PLINTH, WING_W + 0.15, D_TOTAL + 0.15, "GRANITE_TRIM")

    # West & East Projecting 3-Story End Pavilions
    for sx_c in (-20.35, +20.35):
        add_box(bm, uv, UV_MUSEUM, sx_c, 0.0, Z_PLINTH, Z_EAVE, WING_W, D_TOTAL, "GRANITE_ASHLAR")
        if lod <= 1:
            # Horizontal granite belt-courses & molded classical roof cornice
            for zb in (Z_F1_TOP, Z_F2_TOP):
                add_box(bm, uv, UV_MUSEUM, sx_c, 0.0, zb - 0.12, zb + 0.12, WING_W + 0.28, D_TOTAL + 0.28, "GRANITE_TRIM")
            add_box(bm, uv, UV_MUSEUM, sx_c, 0.0, Z_EAVE - 0.32, Z_EAVE + 0.10, WING_W + 0.65, D_TOTAL + 0.65,
                    "GRANITE_TRIM", skip_bot=False)
            # Authentic stepped triangular Fujian/Dutch stone gable parapets on North & South ends (photo 06!)
            for gy in (-WING_Y + 0.28, WING_Y - 0.28):
                add_box(bm, uv, UV_MUSEUM, sx_c, gy, Z_EAVE, Z_EAVE + 1.15, WING_W - 0.2, 0.52, "GRANITE_ASHLAR")
                add_box(bm, uv, UV_MUSEUM, sx_c, gy, Z_EAVE + 1.15, Z_EAVE + 2.35, 5.6, 0.52, "GRANITE_ASHLAR")
                add_box(bm, uv, UV_MUSEUM, sx_c, gy, Z_EAVE + 2.35, Z_EAVE + 3.45, 2.5, 0.52, "GRANITE_TRIM")
                # Corner finial piers
                for fx_off in (-WING_W * 0.5 + 0.35, WING_W * 0.5 - 0.35):
                    add_box(bm, uv, UV_MUSEUM, sx_c + fx_off, gy, Z_EAVE, Z_EAVE + 1.55, 0.65, 0.65, "GRANITE_TRIM")

    # Central Wing Body (recessed slightly on front portico center to create REAL 3D deep loggias!)
    if lod <= 1:
        # Back solid mass of central wing (Y = -5.45 -> +6.40; leaves 1.95m deep recessed portico!)
        add_box(bm, uv, UV_MUSEUM, 0.0, 0.475, Z_PLINTH, Z_EAVE, CTR_X * 2.0, 11.85, "GRANITE_ASHLAR")
        # Front flanking solid granite bays outside the central portico (X = [-15.8,-9.8] & [+9.8,+15.8], Y = -6.4 -> -5.45)
        for bx_c in (-12.8, +12.8):
            add_box(bm, uv, UV_MUSEUM, bx_c, -5.925, Z_PLINTH, Z_EAVE, 6.0, 0.95, "GRANITE_ASHLAR")
        # Horizontal belt courses & top cornice across central wing
        for zb in (Z_F1_TOP, Z_F2_TOP):
            add_box(bm, uv, UV_MUSEUM, 0.0, 0.0, zb - 0.12, zb + 0.12, CTR_X * 2.0 + 0.1, CTR_Y * 2.0 + 0.25, "GRANITE_TRIM")
        add_box(bm, uv, UV_MUSEUM, 0.0, -0.5, Z_EAVE - 0.32, Z_EAVE + 0.12, CTR_X * 2.0 + 0.2, CTR_Y * 2.0 + 1.8,
                "GRANITE_TRIM", skip_bot=False)
    else:
        # LOD2 crisp unified central wing + portico mass
        add_box(bm, uv, UV_MUSEUM, 0.0, 0.0, Z_PLINTH, Z_EAVE, CTR_X * 2.0, CTR_Y * 2.0, "GRANITE_ASHLAR")
        add_box(bm, uv, UV_MUSEUM, 0.0, -6.9, Z_PLINTH, Z_EAVE, 19.6, 1.0, "GRANITE_TRIM")

    # -------------------------------------------------------------------------
    # 2. FRONT CENTRAL 3-STORY CLASSICAL PORTICO (-Y, Photos 02, 03, 04, 05!)
    #    1F: 5 Semicircular Granite Arches + Plaque "廈門大學人類博物館"
    #    2F: 5-Column / 6-Bay Classical Colonnade Loggia + 6 Hanging Amber Lanterns
    #    3F: Recessed Upper Colonnade Loggia + 6 Hanging Amber Lanterns
    # -------------------------------------------------------------------------
    P_Y_FRONT = -7.35    # Front face of projecting portico
    P_Y_BACK = -5.45     # Recessed inner loggia gallery wall (1.90m deep!)
    P_DEPTH = 0.65       # Arch & pier masonry thickness
    P_HALF_W = 9.85      # Portico spans X in [-9.85, +9.85] (19.7m wide)

    if lod <= 1:
        # Solid portico floor slabs (1F plinth, 2F floor, 3F floor, roof soffit)
        add_box(bm, uv, UV_MUSEUM, 0.0, -6.40, 0.0, Z_PLINTH, P_HALF_W * 2.0, 2.0, "GRANITE_TRIM")
        add_box(bm, uv, UV_MUSEUM, 0.0, -6.40, Z_F1_TOP - 0.15, Z_F1_TOP + 0.18, P_HALF_W * 2.0 + 0.15, 2.05,
                "GRANITE_TRIM", bot_key="AMBER_LOGGIA_WALL", skip_bot=False)
        add_box(bm, uv, UV_MUSEUM, 0.0, -6.40, Z_F2_TOP - 0.18, Z_F2_TOP + 0.16, P_HALF_W * 2.0 + 0.15, 2.05,
                "GRANITE_TRIM", bot_key="AMBER_LOGGIA_WALL", skip_bot=False)
        add_box(bm, uv, UV_MUSEUM, 0.0, -6.40, Z_EAVE - 0.35, Z_EAVE + 0.05, P_HALF_W * 2.0 + 0.5, 2.35,
                "GRANITE_TRIM", bot_key="AMBER_LOGGIA_WALL", skip_bot=False)

        # Recessed inner portico back wall across 1F, 2F, 3F mapped with AMBER_LOGGIA_WALL!
        # (Daylight pale granite -> Night glowing golden-amber wash matching photo 05!!)
        for z_a, z_b in ((Z_PLINTH, Z_F1_TOP - 0.15), (Z_F1_TOP + 0.18, Z_F2_TOP - 0.18), (Z_F2_TOP + 0.16, Z_EAVE - 0.35)):
            add_quad_exact_uv(
                bm, uv, UV_MUSEUM,
                (-P_HALF_W + 0.4, P_Y_BACK - 0.03, z_a),
                (P_HALF_W - 0.4, P_Y_BACK - 0.03, z_a),
                (P_HALF_W - 0.4, P_Y_BACK - 0.03, z_b),
                (-P_HALF_W + 0.4, P_Y_BACK - 0.03, z_b),
                "AMBER_LOGGIA_WALL",
            )
            # Side end closing piers of recessed loggia (X = ±P_HALF_W)
            for sgn in (-1, +1):
                add_box(bm, uv, UV_MUSEUM, sgn * (P_HALF_W - 0.35), -6.40, z_a, z_b,
                        0.72, 1.92, "GRANITE_ASHLAR")

        # --- 1F: 5 True Semicircular Granite Arches! (Photo 03 & 05!) ---
        arch_segs = 8 if lod == 0 else 4
        bay_w = 3.74
        for idx, ax in enumerate((-7.48, -3.74, 0.0, +3.74, +7.48)):
            ar = 1.44 if idx == 2 else 1.32
            add_arch_bay(bm, uv, UV_MUSEUM, ax, P_Y_FRONT, P_DEPTH, bay_w, ar,
                         Z_PLINTH, 2.65, Z_F1_TOP - 0.02,
                         front_key="GRANITE_ASHLAR", intrados_key="AMBER_LOGGIA_WALL",
                         segs=arch_segs)
            # Stone balustrades across the 4 flanking arches (photo 03!)
            if idx != 2:
                # Top & bottom rail
                add_box(bm, uv, UV_MUSEUM, ax, P_Y_FRONT + 0.32, Z_PLINTH + 0.88, Z_PLINTH + 1.02,
                        ar * 2.0 + 0.1, 0.28, "GRANITE_TRIM")
                if lod == 0:
                    for bk in range(-3, 4):
                        add_box(bm, uv, UV_MUSEUM, ax + bk * 0.34, P_Y_FRONT + 0.32,
                                Z_PLINTH, Z_PLINTH + 0.88, 0.13, 0.16, "GRANITE_TRIM")
                else:
                    add_box(bm, uv, UV_MUSEUM, ax, P_Y_FRONT + 0.32, Z_PLINTH, Z_PLINTH + 0.88,
                            ar * 1.9, 0.18, "GRANITE_TRIM")

        # Center entrance granite stairs (4 crisp risers leading up into center arch!)
        for sk in range(4 if lod == 0 else 2):
            sd = (sk + 1) * 0.32
            sh = Z_PLINTH * (1.0 - sk / (4.0 if lod == 0 else 2.0))
            add_box(bm, uv, UV_MUSEUM, 0.0, P_Y_FRONT - sd * 0.5, 0.0, sh, 3.6 + sk * 0.25, sd, "GRANITE_TRIM")

        # Central 1F arched entrance foyer doorway, 2F double glass doorway & 3F central loggia bay
        # Dark non-emissive architectural backing on main mesh + proud native _Win glass quads!
        add_quad_exact_uv(
            bm, uv, UV_MUSEUM,
            (-1.35, P_Y_BACK - 0.07, Z_PLINTH), (1.35, P_Y_BACK - 0.07, Z_PLINTH),
            (1.35, P_Y_BACK - 0.07, 3.80), (-1.35, P_Y_BACK - 0.07, 3.80),
            "FOYER_GLOW",
        )
        add_quad_exact_uv(
            bm, uv, UV_MUSEUM,
            (-1.65, P_Y_BACK - 0.07, 5.70), (1.65, P_Y_BACK - 0.07, 5.70),
            (1.65, P_Y_BACK - 0.07, 7.65), (-1.65, P_Y_BACK - 0.07, 7.65),
            "FOYER_GLOW",
        )
        add_quad_exact_uv(
            bm, uv, UV_MUSEUM,
            (-1.30, P_Y_BACK - 0.07, 9.25), (1.30, P_Y_BACK - 0.07, 9.25),
            (1.30, P_Y_BACK - 0.07, 11.20), (-1.30, P_Y_BACK - 0.07, 11.20),
            "FOYER_GLOW",
        )
        # Flanking crimson-shuttered gallery doors inside 1F, 2F & 3F loggias
        for gx in (-7.48, -3.74, 3.74, 7.48):
            add_window_unit(bm, uv, bm_win, uv_win, gx, P_Y_BACK - 0.05, 1.35, 3.65, 1.45, "-Y", lod=lod)
            add_window_unit(bm, uv, bm_win, uv_win, gx, P_Y_BACK - 0.05, 5.65, 7.75, 1.45, "-Y", lod=lod)
            add_window_unit(bm, uv, bm_win, uv_win, gx, P_Y_BACK - 0.05, 9.25, 11.20, 1.45, "-Y", lod=lod)
        if bm_win is not None and lod == 0:
            # 1F central arched entrance foyer double glass doors + upper transom (_Win, 0 mats!)
            for xa, xb in ((-1.24, -0.05), (0.05, 1.24)):
                add_submesh_quad(bm_win, uv_win,
                                 (xa, P_Y_BACK - 0.12, Z_PLINTH + 0.08), (xb, P_Y_BACK - 0.12, Z_PLINTH + 0.08),
                                 (xb, P_Y_BACK - 0.12, 2.75), (xa, P_Y_BACK - 0.12, 2.75))
            add_submesh_quad(bm_win, uv_win,
                             (-1.18, P_Y_BACK - 0.12, 2.84), (1.18, P_Y_BACK - 0.12, 2.84),
                             (1.18, P_Y_BACK - 0.12, 3.68), (-1.18, P_Y_BACK - 0.12, 3.68))
            # 2F central double glass doorway & semicircular fanlight (_Win, 0 mats!)
            for xa, xb in ((-1.52, -0.06), (0.06, 1.52)):
                add_submesh_quad(bm_win, uv_win,
                                 (xa, P_Y_BACK - 0.12, 5.76), (xb, P_Y_BACK - 0.12, 5.76),
                                 (xb, P_Y_BACK - 0.12, 7.56), (xa, P_Y_BACK - 0.12, 7.56))
            # 3F central loggia double window (_Win, 0 mats!)
            add_submesh_quad(bm_win, uv_win,
                             (-1.18, P_Y_BACK - 0.12, 9.30), (1.18, P_Y_BACK - 0.12, 9.30),
                             (1.18, P_Y_BACK - 0.12, 11.12), (-1.18, P_Y_BACK - 0.12, 11.12))

        # Two vertical commemorative plaques flanking center arch (photo 03 & 05!)
        if lod == 0:
            # Left: "朱子学会" warm wood plaque
            add_box(bm, uv, UV_MUSEUM, -1.88, P_Y_FRONT - 0.04, 1.75, 2.65, 0.72, 0.08, "SIDE_PLAQUE_LEFT")
            add_quad_exact_uv(bm, uv, UV_MUSEUM,
                              (-2.24, P_Y_FRONT - 0.09, 1.75), (-1.52, P_Y_FRONT - 0.09, 1.75),
                              (-1.52, P_Y_FRONT - 0.09, 2.65), (-2.24, P_Y_FRONT - 0.09, 2.65),
                              "SIDE_PLAQUE_LEFT")
            # Right: "国学研究院" tall dark stone stele
            add_box(bm, uv, UV_MUSEUM, 1.88, P_Y_FRONT - 0.05, 0.85, 2.85, 0.72, 0.10, "SIDE_PLAQUE_RIGHT")
            add_quad_exact_uv(bm, uv, UV_MUSEUM,
                              (1.52, P_Y_FRONT - 0.11, 0.85), (2.24, P_Y_FRONT - 0.11, 0.85),
                              (2.24, P_Y_FRONT - 0.11, 2.85), (1.52, P_Y_FRONT - 0.11, 2.85),
                              "SIDE_PLAQUE_RIGHT")

        # --- Iconic Black-and-Gold Plaque "廈門大學人類博物館" (Z = 4.48..5.52m, photo 03 & 05!) ---
        # Continuous 2F granite balustrade parapet wall behind plaque
        add_box(bm, uv, UV_MUSEUM, 0.0, P_Y_FRONT + 0.25, Z_F1_TOP + 0.10, 5.65, P_HALF_W * 2.0 - 0.4, 0.48, "GRANITE_ASHLAR")
        add_box(bm, uv, UV_MUSEUM, 0.0, P_Y_FRONT + 0.25, 5.65, 5.78, P_HALF_W * 2.0 - 0.2, 0.56, "GRANITE_TRIM")

        pl_hw = 3.75
        pl_z0, pl_z1 = 4.50, 5.52
        add_box(bm, uv, UV_MUSEUM, 0.0, P_Y_FRONT - 0.08, pl_z0, pl_z1, pl_hw * 2.0 + 0.12, 0.18, "BRONZE_CANNON")
        add_quad_exact_uv(
            bm, uv, UV_MUSEUM,
            (-pl_hw, P_Y_FRONT - 0.18, pl_z0), (pl_hw, P_Y_FRONT - 0.18, pl_z0),
            (pl_hw, P_Y_FRONT - 0.18, pl_z1), (-pl_hw, P_Y_FRONT - 0.18, pl_z1),
            "PLAQUE_MUSEUM",
        )

        # --- 2F Classical 5-Column / 6-Bay Colonnade Loggia (photo 03 & 05!) ---
        col_segs = 8 if lod == 0 else 6
        for cx_col in (-6.0, -3.0, 0.0, +3.0, +6.0):
            add_box(bm, uv, UV_MUSEUM, cx_col, P_Y_FRONT + 0.28, 5.78, 6.02, 0.54, 0.54, "GRANITE_TRIM")
            add_cylinder(bm, uv, UV_MUSEUM, cx_col, P_Y_FRONT + 0.28, 6.02, 8.02, 0.20, 0.18,
                         col_segs, "GRANITE_TRIM", cap_top=True)
            add_box(bm, uv, UV_MUSEUM, cx_col, P_Y_FRONT + 0.28, 8.02, 8.24, 0.56, 0.56, "GRANITE_TRIM")

        # --- 3F Recessed Upper Colonnade Loggia (photo 05!) ---
        add_box(bm, uv, UV_MUSEUM, 0.0, P_Y_FRONT + 0.25, Z_F2_TOP + 0.10, 9.40, P_HALF_W * 2.0 - 0.4, 0.46, "GRANITE_ASHLAR")
        add_box(bm, uv, UV_MUSEUM, 0.0, P_Y_FRONT + 0.25, 9.40, 9.52, P_HALF_W * 2.0 - 0.2, 0.54, "GRANITE_TRIM")
        for cx_col in (-6.0, -3.0, 0.0, +3.0, +6.0):
            add_cylinder(bm, uv, UV_MUSEUM, cx_col, P_Y_FRONT + 0.28, 9.52, 11.62, 0.19, 0.17,
                         col_segs, "GRANITE_TRIM", cap_top=True)
            add_box(bm, uv, UV_MUSEUM, cx_col, P_Y_FRONT + 0.28, 11.62, 11.78, 0.50, 0.50, "GRANITE_TRIM")

        # --- Glowing Hanging Cylindrical Amber Lanterns (Exact match to 6K Night photo 05!) ---
        if lod == 0:
            lantern_xs = (-7.5, -4.5, -1.5, +1.5, +4.5, +7.5)
            # 6 lanterns on 2F loggia + 6 lanterns on 3F loggia + 4 lanterns in 1F flanking arches!
            for lx in lantern_xs:
                add_cylinder(bm, uv, UV_MUSEUM, lx, P_Y_FRONT + 0.85, 7.35, 7.95, 0.15, 0.15, 8,
                             "LANTERN_AMBER", cap_top=True, cap_bot=True)
                add_cylinder(bm, uv, UV_MUSEUM, lx, P_Y_FRONT + 0.85, 10.95, 11.50, 0.15, 0.15, 8,
                             "LANTERN_AMBER", cap_top=True, cap_bot=True)
            for lx in (-7.48, -3.74, +3.74, +7.48):
                add_cylinder(bm, uv, UV_MUSEUM, lx, P_Y_FRONT + 0.90, 3.25, 3.80, 0.15, 0.15, 8,
                             "LANTERN_AMBER", cap_top=True, cap_bot=True)

    # -------------------------------------------------------------------------
    # 3. SYMMETRIC 1F-3F WINDOWS WITH CRIMSON SHUTTERS (ALL 4 ELEVATIONS!)
    # -------------------------------------------------------------------------
    floor_win_z = [(1.35, 3.55), (5.35, 7.45), (9.20, 11.05)]

    # 3A. Front Central Flanking Solid Bays (X = ±12.8m, Y = -6.4m)
    for wx in (-12.8, +12.8):
        for zb, zt in floor_win_z:
            add_window_unit(bm, uv, bm_win, uv_win, wx, -CTR_Y, zb, zt, 1.75, "-Y", lod=lod)

    # 3B. Front & Rear Faces of West & East Projecting End Pavilions (Y = ±9.6m)
    for wing_cx in (-20.35, +20.35):
        for face_dir, fy in (("-Y", -WING_Y), ("+Y", +WING_Y)):
            # 1F & 2F: 2 rhythmic bays per end wing
            for zb, zt in floor_win_z[:2]:
                for dx in (-2.05, +2.05):
                    add_window_unit(bm, uv, bm_win, uv_win, wing_cx + dx, fy, zb, zt, 1.50, face_dir, lod=lod)
            # 3F: Iconic central pointed-arch attic window (photo 06_历史全貌.jpg!)
            add_window_unit(bm, uv, bm_win, uv_win, wing_cx, fy, 9.25, 11.50, 1.85, face_dir, lod=lod)

    # 3C. Outer West (-X = -24.9m) & Outer East (+X = +24.9m) Wing Flanks (5 rhythmic bays!)
    for side_dir, fx in (("-X", -24.90), ("+X", +24.90)):
        for wy in (-6.4, -3.2, 0.0, +3.2, +6.4):
            for zb, zt in floor_win_z:
                add_window_unit(bm, uv, bm_win, uv_win, fx, wy, zb, zt, 1.45, side_dir, lod=lod)

    # 3D. Historic Rear Elevation (+Y = +6.4m, Photo 06_历史全貌.jpg 9-bay Bo Xue Lou!)
    rear_bays = [-13.2, -9.9, -6.6, -3.3, 0.0, +3.3, +6.6, +9.9, +13.2]
    for rx in rear_bays:
        for zb, zt in floor_win_z[:2]:
            add_window_unit(bm, uv, bm_win, uv_win, rx, CTR_Y, zb, zt, 1.50, "+Y", lod=lod)
    # 3F Rear Open Classical Colonnade Veranda + Balustrade + Central Stone Pediment!
    if lod <= 1:
        add_box(bm, uv, UV_MUSEUM, 0.0, CTR_Y + 0.55, Z_F2_TOP - 0.10, Z_F2_TOP + 0.14, CTR_X * 2.0, 1.25, "GRANITE_TRIM")
        add_box(bm, uv, UV_MUSEUM, 0.0, CTR_Y + 1.05, Z_F2_TOP + 0.14, Z_F2_TOP + 1.02, CTR_X * 2.0, 0.24, "GRANITE_TRIM")
        for rx in (-14.5, -11.6, -8.7, -5.8, -2.9, 0.0, 2.9, 5.8, 8.7, 11.6, 14.5):
            if lod == 0:
                add_cylinder(bm, uv, UV_MUSEUM, rx, CTR_Y + 0.98, Z_F2_TOP + 1.02, Z_EAVE - 0.25,
                             0.15, 0.14, 6, "GRANITE_TRIM", cap_top=True)
            else:
                add_box(bm, uv, UV_MUSEUM, rx, CTR_Y + 0.98, Z_F2_TOP + 1.02, Z_EAVE - 0.25,
                        0.28, 0.28, "GRANITE_TRIM")
        for rx in rear_bays:
            add_window_unit(bm, uv, bm_win, uv_win, rx, CTR_Y, 9.25, 11.15, 1.35, "+Y", lod=lod, shutters=False)
        # Central ornate triangular classical stone roof pediment on rear eave (photo 06!)
        add_box(bm, uv, UV_MUSEUM, 0.0, CTR_Y + 0.25, Z_EAVE, Z_EAVE + 1.35, 3.8, 0.55, "RIDGE_WHITE")
        add_tri(bm, uv, UV_MUSEUM, (2.2, CTR_Y + 0.54, Z_EAVE + 1.35), (-2.2, CTR_Y + 0.54, Z_EAVE + 1.35),
                (0.0, CTR_Y + 0.54, Z_EAVE + 2.75), "RIDGE_WHITE")
        add_tri(bm, uv, UV_MUSEUM, (-2.2, CTR_Y - 0.04, Z_EAVE + 1.35), (2.2, CTR_Y - 0.04, Z_EAVE + 1.35),
                (0.0, CTR_Y - 0.04, Z_EAVE + 2.75), "RIDGE_WHITE")

    # -------------------------------------------------------------------------
    # 4. WARM ORANGE-RED PITCHED CROSS-GABLE TERRACOTTA ROOF (Z = 12.1 -> 15.6m!)
    # -------------------------------------------------------------------------
    # Central East-West pitched roof cleanly meeting the two North-South end-wing gables
    add_pitched_gable_roof(bm, uv, UV_MUSEUM, 0.0, -0.35, Z_EAVE, CTR_X * 2.0 + 1.0, CTR_Y * 2.0 + 0.8,
                           roof_h=3.10, ridge_axis="X", overhang=0.35, lod=lod)
    # West & East Projecting End Pavilion North-South pitched gabled terracotta roofs
    for wing_cx in (-20.35, +20.35):
        add_pitched_gable_roof(bm, uv, UV_MUSEUM, wing_cx, 0.0, Z_EAVE, WING_W, D_TOTAL - 0.6,
                               roof_h=3.50, ridge_axis="Y", overhang=0.32, lod=lod)

    # -------------------------------------------------------------------------
    # 5. FORECOURT GRANITE PATH, TWIN HISTORIC BRONZE CANNONS & LAMP POSTS (-Y)
    #    (Strictly inside Y in [-9.6, +9.6] lot contour!)
    # -------------------------------------------------------------------------
    if lod <= 1:
        # Stone-paved entrance walkway
        add_box(bm, uv, UV_MUSEUM, 0.0, -8.50, 0.0, 0.06, 6.2, 2.2, "GRANITE_TRIM")
        # Twin historic bronze cannons on stepped Fujian granite plinths (photos 02, 03, 04!)
        add_historic_bronze_cannon(bm, uv, -7.45, -8.35, yaw_deg=+16.0, lod=lod)
        add_historic_bronze_cannon(bm, uv, +7.45, -8.35, yaw_deg=-16.0, lod=lod)
        # Twin white heritage garden lamp posts (photos 03 & 05!)
        add_heritage_lamp_post(bm, uv, -4.65, -8.45, lod=lod)
        add_heritage_lamp_post(bm, uv, +4.65, -8.45, lod=lod)


# =============================================================================
# MATERIAL, FBX EXPORT & SETTINGS.JSON HELPERS (STRICT CS2 PIPELINE)
# =============================================================================
def create_cs2_material(name: str, tex_dir: Path, emissive_strength: float = 0.0):
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    bc_p = tex_dir / f"{name}_BaseColor.png"
    nm_p = tex_dir / f"{name}_Normal.png"
    mm_p = tex_dir / f"{name}_MaskMap.png"
    em_p = tex_dir / f"{name}_Emissive.png"

    if bc_p.is_file():
        t_bc = nt.nodes.new("ShaderNodeTexImage")
        t_bc.image = bpy.data.images.load(str(bc_p))
        t_bc.location = (-450, 320)
        nt.links.new(t_bc.outputs["Color"], bsdf.inputs["Base Color"])

    if nm_p.is_file():
        t_nm = nt.nodes.new("ShaderNodeTexImage")
        t_nm.image = bpy.data.images.load(str(nm_p))
        t_nm.image.colorspace_settings.name = 'Non-Color'
        t_nm.location = (-680, -80)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.85
        nmap.location = (-320, -80)
        nt.links.new(t_nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if mm_p.is_file():
        t_mm = nt.nodes.new("ShaderNodeTexImage")
        t_mm.image = bpy.data.images.load(str(mm_p))
        t_mm.image.colorspace_settings.name = 'Non-Color'
        t_mm.location = (-680, 120)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-440, 120)
        nt.links.new(t_mm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = 'SUBTRACT'
        inv.inputs[0].default_value = 1.0
        inv.location = (-320, 80)
        nt.links.new(t_mm.outputs["Alpha"], inv.inputs[1])
        nt.links.new(inv.outputs["Value"], bsdf.inputs["Roughness"])

    if em_p.is_file():
        t_em = nt.nodes.new("ShaderNodeTexImage")
        t_em.image = bpy.data.images.load(str(em_p))
        t_em.location = (-450, -320)
        nt.links.new(t_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

    return mat


def enable_cs2_backface_culling(mat):
    """Strict CS2/Unity single-sided backface culling inside Cycles QA previews."""
    if not mat or not mat.node_tree:
        return
    nt = mat.node_tree
    out_node = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not out_node or not out_node.inputs["Surface"].is_linked:
        return
    orig_socket = out_node.inputs["Surface"].links[0].from_socket
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
    nt.links.new(orig_socket, mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])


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
        apply_scale_options='FBX_SCALE_NONE',  # Mandatory CS2 invariant!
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
    print(f"  [FBX] {filepath.name:36s} ({filepath.stat().st_size:9,} bytes)")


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
    print(f"  [CFG] {p.name}")


def mesh_bounds(obj) -> tuple[float, float, float, float, float, float]:
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


# =============================================================================
# BACKFACE-CULLED CYCLES QA RENDERER (DAYLIGHT + NIGHT EMISSIVE + LOD SHEETS)
# =============================================================================
def setup_preview_materials(win_obj, gls_obj, night: bool = False):
    """Apply realistic reflective preview glass to _Win/_Gls ONLY during QA rendering."""
    if win_obj is not None:
        win_obj.data.materials.clear()
        m_w = bpy.data.materials.new("QA_Preview_Win_" + ("Night" if night else "Day"))
        if not m_w.node_tree:
            m_w.use_nodes = True
        bsdf = m_w.node_tree.nodes["Principled BSDF"]
        if night:
            bsdf.inputs["Base Color"].default_value = (0.14, 0.11, 0.06, 1.0)
            bsdf.inputs["Alpha"].default_value = 1.0
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.82, 0.50, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.75
        else:
            bsdf.inputs["Base Color"].default_value = (0.06, 0.12, 0.18, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Metallic"].default_value = 0.25
        win_obj.data.materials.append(m_w)

    if gls_obj is not None:
        gls_obj.data.materials.clear()
        m_g = bpy.data.materials.new("QA_Preview_Gls_" + ("Night" if night else "Day"))
        if not m_g.node_tree:
            m_g.use_nodes = True
        nt = m_g.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.12, 0.24, 0.30, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.05
        bsdf.inputs["Alpha"].default_value = 0.30 if not night else 0.18
        gls_obj.data.materials.append(m_g)


def render_qa_previews(sciart_pack: dict, museum_pack: dict):
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene

    # Enable strict CS2 single-sided backface culling on BOTH asset materials!
    enable_cs2_backface_culling(sciart_pack["mat"])
    enable_cs2_backface_culling(museum_pack["mat"])

    # Ground plaza plane for honest shadow & scale grounding
    m_gnd = bpy.data.meshes.new("QA_Ground_Mesh")
    bmg = bmesh.new()
    bmg.faces.new((
        bmg.verts.new((-260, -260, -0.02)),
        bmg.verts.new((260, -260, -0.02)),
        bmg.verts.new((260, 260, -0.02)),
        bmg.verts.new((-260, 260, -0.02)),
    ))
    bmg.to_mesh(m_gnd)
    bmg.free()
    gnd = bpy.data.objects.new("QA_Ground", m_gnd)
    scene.collection.objects.link(gnd)
    mat_gnd = bpy.data.materials.new("QA_Ground_Mat")
    mat_gnd.use_nodes = True
    mat_gnd.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.34, 0.36, 0.33, 1.0)
    mat_gnd.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    gnd.data.materials.append(mat_gnd)

    # World & Sun
    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]

    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    scene.collection.objects.link(sun)

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 840
    scene.render.image_settings.file_format = 'PNG'

    def set_lighting(night: bool, sun_az_deg: float = -38.0, mat_em=None):
        if night:
            bg.inputs["Color"].default_value = (0.015, 0.024, 0.055, 1.0)
            bg.inputs["Strength"].default_value = 0.28
            sun_d.energy = 0.14
            sun_d.color = (0.55, 0.68, 1.0)
            sun.rotation_euler = (math.radians(55), math.radians(10), math.radians(sun_az_deg))
            if mat_em:
                mat_em.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.6
        else:
            bg.inputs["Color"].default_value = (0.60, 0.77, 0.96, 1.0)
            bg.inputs["Strength"].default_value = 0.90
            sun_d.energy = 3.2
            sun_d.color = (1.0, 0.96, 0.89)
            sun.rotation_euler = (math.radians(44), math.radians(14), math.radians(sun_az_deg))
            if mat_em:
                mat_em.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0

    def aim(loc, tgt, lens=35.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        cam_d.clip_end = 1500.0

    def hide_pack(pack, hide: bool):
        for k in ("lod0", "win", "gls", "lod1", "lod2"):
            o = pack.get(k)
            if o is not None:
                o.hide_render = hide
                o.hide_viewport = hide

    # =========================================================================
    # A) XMUScienceArtCenter QA Renders (6 Views)
    # =========================================================================
    hide_pack(museum_pack, True)
    hide_pack(sciart_pack, False)
    sciart_pack["lod1"].hide_render = True
    sciart_pack["lod2"].hide_render = True
    setup_preview_materials(sciart_pack["win"], sciart_pack["gls"], night=False)

    # 1. Grand Ceremonial Staircase & Triangular Truss Gable (-X / SW Hero)
    set_lighting(False, sun_az_deg=118.0, mat_em=sciart_pack["mat"])
    aim((-106.0, -32.0, 17.5), (-18.0, 4.0, 11.5), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_sciart_01_front_staircase_gable.png")
    bpy.ops.render.render(write_still=True)

    # 2. South Sweeping Curved Colonnade Drum & Terrace (-Y Front)
    set_lighting(False, sun_az_deg=-25.0, mat_em=sciart_pack["mat"])
    aim((-38.0, -104.0, 22.0), (-6.0, -2.0, 10.0), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_sciart_02_south_curved_colonnade.png")
    bpy.ops.render.render(write_still=True)

    # 3. North Furong Lake Waterfront Elevation (+Y Back — matches photo 04!)
    set_lighting(False, sun_az_deg=142.0, mat_em=sciart_pack["mat"])
    aim((14.0, 118.0, 14.0), (2.0, 6.0, 10.5), lens=38.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_sciart_03_north_furong_lake.png")
    bpy.ops.render.render(write_still=True)

    # 4. High Aerial Oblique Roof + Sky-Court + East Glass Drum (matches photo 06 & 07!)
    set_lighting(False, sun_az_deg=-42.0, mat_em=sciart_pack["mat"])
    aim((78.0, -78.0, 68.0), (-4.0, 2.0, 11.0), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_sciart_04_aerial_roof_oblique.png")
    bpy.ops.render.render(write_still=True)

    # 5. Night Architectural Uplighting Showcase!
    setup_preview_materials(sciart_pack["win"], sciart_pack["gls"], night=True)
    set_lighting(True, sun_az_deg=60.0, mat_em=sciart_pack["mat"])
    aim((-102.0, -34.0, 16.0), (-20.0, 4.0, 11.5), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_sciart_05_night_emissive.png")
    bpy.ops.render.render(write_still=True)

    # 6. LOD0 vs LOD1 vs LOD2 Side-by-Side Comparison (all 3 fit cleanly inside frame!)
    setup_preview_materials(sciart_pack["win"], sciart_pack["gls"], night=False)
    set_lighting(False, sun_az_deg=110.0, mat_em=sciart_pack["mat"])
    sciart_pack["lod1"].hide_render = False
    sciart_pack["lod2"].hide_render = False
    sciart_pack["lod1"].location = (0.0, -90.0, 0.0)
    sciart_pack["lod2"].location = (0.0, -180.0, 0.0)
    aim((-235.0, -90.0, 112.0), (0.0, -90.0, 10.0), lens=32.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_sciart_06_lods_comparison.png")
    bpy.ops.render.render(write_still=True)
    sciart_pack["lod1"].location = (0.0, 0.0, 0.0)
    sciart_pack["lod2"].location = (0.0, 0.0, 0.0)

    # =========================================================================
    # B) XMUAnthropologyMuseum QA Renders (5 Views)
    # =========================================================================
    hide_pack(sciart_pack, True)
    hide_pack(museum_pack, False)
    museum_pack["lod1"].hide_render = True
    museum_pack["lod2"].hide_render = True
    setup_preview_materials(museum_pack["win"], None, night=False)

    # 1. Front Portico, Plaque & Twin Bronze Cannons (-Y Hero — matches photos 02 & 03!)
    set_lighting(False, sun_az_deg=-32.0, mat_em=museum_pack["mat"])
    aim((-8.0, -36.0, 5.2), (0.0, -4.0, 5.6), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_museum_01_front_portico_cannons.png")
    bpy.ops.render.render(write_still=True)

    # 2. Front-Oblique Aerial Showing Full H-Plan & Orange-Red Cross-Gable Roof
    set_lighting(False, sun_az_deg=-36.0, mat_em=museum_pack["mat"])
    aim((42.0, -48.0, 27.0), (0.0, 0.0, 6.5), lens=38.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_museum_02_oblique_roof_hplan.png")
    bpy.ops.render.render(write_still=True)

    # 3. Rear Historic Bo Xue Lou 9-Bay Facade & 3F Veranda (+Y Back — matches photo 06!)
    set_lighting(False, sun_az_deg=146.0, mat_em=museum_pack["mat"])
    aim((-22.0, 54.0, 15.0), (0.0, 2.0, 6.8), lens=38.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_museum_03_rear_historic_facade.png")
    bpy.ops.render.render(write_still=True)

    # 4. Night Warm Amber Archway & Colonnade Glow (matches 6K photo 05_门廊夜间照明.jpg!!)
    setup_preview_materials(museum_pack["win"], None, night=True)
    set_lighting(True, sun_az_deg=-30.0, mat_em=museum_pack["mat"])
    aim((-2.5, -26.5, 4.4), (0.0, -5.5, 5.5), lens=36.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_museum_04_night_amber_portico.png")
    bpy.ops.render.render(write_still=True)

    # 5. LOD0 vs LOD1 vs LOD2 Side-by-Side Comparison (all 3 cleanly centered with full margins!)
    setup_preview_materials(museum_pack["win"], None, night=False)
    set_lighting(False, sun_az_deg=-36.0, mat_em=museum_pack["mat"])
    museum_pack["lod1"].hide_render = False
    museum_pack["lod2"].hide_render = False
    museum_pack["lod1"].location = (58.0, 0.0, 0.0)
    museum_pack["lod2"].location = (116.0, 0.0, 0.0)
    aim((58.0, -172.0, 56.0), (58.0, 0.0, 6.5), lens=32.0)
    scene.render.filepath = str(PREVIEW_DIR / "qa_museum_05_lods_comparison.png")
    bpy.ops.render.render(write_still=True)

    print(f"\n[QA] Rendered all 11 backface-culled Cycles QA sheets to {PREVIEW_DIR}")


# =============================================================================
# MAIN BUILD PIPELINE
# =============================================================================
def build_asset_pack(asset_name: str, builder_fn, has_gls: bool):
    out_dir = PROJ_ROOT / asset_name
    out_dir.mkdir(parents=True, exist_ok=True)
    mat = create_cs2_material(asset_name, out_dir, emissive_strength=0.0)

    # LOD0 + _Win (+ optional _Gls)
    bm0 = bmesh.new()
    uv0 = bm0.loops.layers.uv.new("UVMap")
    bmw = bmesh.new()
    uvw = bmw.loops.layers.uv.new("UVMap")
    bmg = bmesh.new() if has_gls else None
    uvg = bmg.loops.layers.uv.new("UVMap") if has_gls else None

    if has_gls:
        builder_fn(bm0, uv0, bmw, uvw, bmg, uvg, lod=0)
    else:
        builder_fn(bm0, uv0, bmw, uvw, lod=0)
    bm0.normal_update()
    bmw.normal_update()
    if bmg is not None:
        bmg.normal_update()

    assert len(bm0.verts) < 60000, f"{asset_name} exceeds CS2 60k vertex cap ({len(bm0.verts)})!"

    m0 = bpy.data.meshes.new(f"{asset_name}_Mesh")
    bm0.to_mesh(m0)
    bm0.free()
    o0 = bpy.data.objects.new(asset_name, m0)
    o0.data.materials.append(mat)
    assert len(o0.data.materials) == 1 and o0.data.materials[0].name == asset_name
    bpy.context.scene.collection.objects.link(o0)

    mw = bpy.data.meshes.new(f"{asset_name}_Win_Mesh")
    bmw.to_mesh(mw)
    bmw.free()
    ow = bpy.data.objects.new(f"{asset_name}_Win", mw)
    assert len(ow.data.materials) == 0, f"{asset_name}_Win MUST have 0 materials!"
    bpy.context.scene.collection.objects.link(ow)

    og = None
    if has_gls and bmg is not None:
        mg = bpy.data.meshes.new(f"{asset_name}_Gls_Mesh")
        bmg.to_mesh(mg)
        bmg.free()
        og = bpy.data.objects.new(f"{asset_name}_Gls", mg)
        assert len(og.data.materials) == 0, f"{asset_name}_Gls MUST have 0 materials!"
        bpy.context.scene.collection.objects.link(og)

    # LOD1
    bm1 = bmesh.new()
    uv1 = bm1.loops.layers.uv.new("UVMap")
    if has_gls:
        builder_fn(bm1, uv1, None, None, None, None, lod=1)
    else:
        builder_fn(bm1, uv1, None, None, lod=1)
    bm1.normal_update()
    m1 = bpy.data.meshes.new(f"{asset_name}_LOD1_Mesh")
    bm1.to_mesh(m1)
    bm1.free()
    o1 = bpy.data.objects.new(f"{asset_name}_LOD1", m1)
    o1.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o1)

    # LOD2
    bm2 = bmesh.new()
    uv2 = bm2.loops.layers.uv.new("UVMap")
    if has_gls:
        builder_fn(bm2, uv2, None, None, None, None, lod=2)
    else:
        builder_fn(bm2, uv2, None, None, lod=2)
    bm2.normal_update()
    m2 = bpy.data.meshes.new(f"{asset_name}_LOD2_Mesh")
    bm2.to_mesh(m2)
    bm2.free()
    o2 = bpy.data.objects.new(f"{asset_name}_LOD2", m2)
    o2.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(o2)

    # Export ALL FBX files cleanly at world origin (0, 0, 0) BEFORE any QA preview shifts!
    print(f"\n=== Exporting CS2 Asset Pack: {asset_name} ===")
    export_cs2_fbx(o0, out_dir / f"{asset_name}.fbx")
    export_cs2_fbx(ow, out_dir / f"{asset_name}_Win.fbx")
    gls_path = out_dir / f"{asset_name}_Gls.fbx"
    if og is not None and len(og.data.polygons) > 0:
        export_cs2_fbx(og, gls_path)
    elif gls_path.is_file():
        gls_path.unlink()
        print(f"  [DEL] Removed obsolete/empty {gls_path.name}")
    export_cs2_fbx(o1, out_dir / f"{asset_name}_LOD1.fbx")
    export_cs2_fbx(o2, out_dir / f"{asset_name}_LOD2.fbx")
    write_settings_json(asset_name, out_dir)

    b = mesh_bounds(o0)
    w_m, d_m, h_m = b[1] - b[0], b[3] - b[2], b[5] - b[4]
    f0, v0 = len(m0.polygons), len(m0.vertices)
    f1, v1 = len(m1.polygons), len(m1.vertices)
    f2, v2 = len(m2.polygons), len(m2.vertices)
    fw, vw = len(mw.polygons), len(mw.vertices)
    fg, vg = (len(og.data.polygons), len(og.data.vertices)) if og else (0, 0)
    ratio1 = (f1 / max(f0, 1)) * 100.0

    print(f"  [DIM]  W={w_m:.2f}m (X:{b[0]:.2f}..{b[1]:.2f}) x D={d_m:.2f}m (Y:{b[2]:.2f}..{b[3]:.2f}) x H={h_m:.2f}m (Z:{b[4]:.2f}..{b[5]:.2f})")
    print(f"  [LOD0] {f0:,} faces | {v0:,} verts | 1 mat ({mat.name})")
    print(f"  [_Win] {fw:,} faces | {vw:,} verts | 0 mats")
    if og:
        print(f"  [_Gls] {fg:,} faces | {vg:,} verts | 0 mats")
    print(f"  [LOD1] {f1:,} faces ({ratio1:.1f}% of LOD0) | {v1:,} verts")
    print(f"  [LOD2] {f2:,} faces | {v2:,} verts")

    assert f1 < f0 * 0.50, f"{asset_name} LOD1 ({f1}) must be <50% of LOD0 ({f0})!"
    assert f2 < 220, f"{asset_name} LOD2 ({f2}) exceeds 220 face cap!"
    assert abs(b[4]) < 0.02, f"{asset_name} bottom Z ({b[4]:.3f}) is not grounded at 0.0!"

    return {"lod0": o0, "win": ow, "gls": og, "lod1": o1, "lod2": o2, "mat": mat}


def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    sciart_pack = build_asset_pack("XMUScienceArtCenter", build_science_art_center, has_gls=False)
    museum_pack = build_asset_pack("XMUAnthropologyMuseum", build_anthropology_museum, has_gls=False)

    # Save pristine origin-centered master .blend BEFORE adding QA lights/preview materials!
    for pack in (sciart_pack, museum_pack):
        pack["lod1"].hide_viewport = True
        pack["lod1"].hide_render = True
        pack["lod2"].hide_viewport = True
        pack["lod2"].hide_render = True
    # Separate slightly in master .blend only? NO — keep exact origin (0,0,0) in separate collections!
    blend_out = BLEND_DIR / "P2B_ScienceArt_Museum_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"\n[SAVED] Clean master .blend -> {blend_out}")

    # Render strict Backface-Culled Cycles QA previews (daylight + night + LOD comparisons)
    render_qa_previews(sciart_pack, museum_pack)


if __name__ == "__main__":
    main()
