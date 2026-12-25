"""
Xiamen University (CS2) — Phase 2A Qunxian Heritage Cluster Wings Builder (Blender 5.3+)
=======================================================================================
Builds all 4 historic 1921 Jiageng buildings flanking M1 XMUQunxianHall:
  1. XMUNangyingHall (囊萤楼, 50.4m x 18.4m x 14.8m, 3F red-tile, Gothic pointed-arch
     corner gables, 8-column 3F terrace, "螢 囊" tablet, East green-tiled corridor stub)
  2. XMUTonganHall   (同安楼, 54.3m x 13.5m x 14.3m, 2F emerald-green Sanchuan Xieshan,
     11 arches + 9 single-column colonnade bays, "厦门大学革命史展览馆" / "同安楼", W+E corridors)
  3. XMUJimeiHall    (集美楼, 53.5m x 13.5m x 14.3m, 2F emerald-green Sanchuan Xieshan,
     11 arches + 9 single-column colonnade bays, "魯迅紀念館" / "集美楼", W+E corridors)
  4. XMUYingxueHall  (映雪楼, 50.1m x 17.1m x 14.8m, 3F red-tile, rectangular upper
     corner-gable windows, 8-column 3F terrace, "雪 映" tablet, West green-tiled corridor stub)

Per-Asset CS2 Deliverables written to 04_ProjectFiles/<AssetName>/:
  - <AssetName>.fbx          (LOD0, 1 material named <AssetName>, < 60,000 verts)
  - <AssetName>_Win.fbx      (0 materials! 3D parallax interior window quads)
  - <AssetName>_LOD1.fbx     (< 50% of LOD0 faces, 1 material named <AssetName>_LOD1)
  - <AssetName>_LOD2.fbx     (< 200 faces, 1 material named <AssetName>_LOD2)
  - settings.json            (CS2 sharedAssets mapping LOD1 & LOD2 to the 5 main 2K PNGs)

Master Blender scene + Cycles Backface-Culled QA renders saved to:
  - 02_Blender_Models/P2A_QunxianWings/P2A_QunxianWings_Master.blend
  - 02_Blender_Models/P2A_QunxianWings/previews/p2a_*.png

Usage:
  & "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p2a_qunxian_wings.py"
"""

from __future__ import annotations

import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
BLEND_DIR = os.path.join(PROJECT_ROOT, "02_Blender_Models", "P2A_QunxianWings")
PREVIEW_DIR = os.path.join(BLEND_DIR, "previews")
BLEND_OUT = os.path.join(BLEND_DIR, "P2A_QunxianWings_Master.blend")
PROJ_ROOT = os.path.join(PROJECT_ROOT, "04_ProjectFiles")

# =============================================================================
# UV ATLAS REGIONS (matches generate_p2a_qunxian_wings_textures.py pixel-for-pixel)
# =============================================================================
UV = {
    "GRANITE_WALL":        (0.006, 0.506, 0.494, 0.994),
    "ROOF_RED_TILE":       (0.506, 0.756, 0.994, 0.994),
    "ROOF_EMERALD_CENTER": (0.506, 0.506, 0.994, 0.744),
    "GRANITE_TRIM":        (0.006, 0.256, 0.244, 0.494),
    "CRIMSON_TIMBER":      (0.256, 0.256, 0.369, 0.494),
    "CRIMSON_SHUTTER":     (0.381, 0.256, 0.494, 0.494),
    "ROOF_EMERALD_WING":   (0.506, 0.256, 0.994, 0.494),
    "RIDGE_TRIM":          (0.006, 0.131, 0.244, 0.244),
    "DRAGON_SCROLL":       (0.256, 0.131, 0.494, 0.244),
    "GABLE_PENDANT":       (0.006, 0.006, 0.244, 0.119),
    "DARK_IRON":           (0.256, 0.006, 0.494, 0.119),
    "PLAQUE_MAIN":         (0.506, 0.131, 0.744, 0.244),
    "PLAQUE_SUB":          (0.506, 0.006, 0.744, 0.119),
    "TERRACOTTA_DECK":     (0.756, 0.131, 0.994, 0.244),
    "SHADED_ARCADE":       (0.756, 0.006, 0.994, 0.119),
}


# =============================================================================
# CORE BMESH, UV & ANALYTICAL NORMAL HELPERS
# =============================================================================
def set_face_uv_rect(face, uv_layer, key: str, flip_u: bool = False):
    ru0, rv0, ru1, rv1 = UV[key]
    du, dv = ru1 - ru0, rv1 - rv0
    n = face.normal
    if n.length < 1e-6:
        n = Vector((0, 0, 1))
    if abs(n.z) > 0.85:
        u_axis = Vector((1, 0, 0))
        v_axis = Vector((0, 1, 0))
    else:
        u_axis = Vector((-n.y, n.x, 0)).normalized()
        v_axis = Vector((0, 0, 1))

    coords = [(l.vert.co.dot(u_axis), l.vert.co.dot(v_axis)) for l in face.loops]
    min_u, max_u = min(c[0] for c in coords), max(c[0] for c in coords)
    min_v, max_v = min(c[1] for c in coords), max(c[1] for c in coords)
    span_u = max(max_u - min_u, 1e-5)
    span_v = max(max_v - min_v, 1e-5)

    for l, (cu, cv) in zip(face.loops, coords):
        tu = (cu - min_u) / span_u
        tv = (cv - min_v) / span_v
        if flip_u:
            tu = 1.0 - tu
        l[uv_layer].uv = (ru0 + tu * du, rv0 + tv * dv)


def set_box_uv(faces, uv_layer, key: str, tile_m: float | None = None):
    ru0, rv0, ru1, rv1 = UV[key]
    du, dv = ru1 - ru0, rv1 - rv0
    for f in faces:
        if tile_m is None:
            set_face_uv_rect(f, uv_layer, key)
        else:
            n = f.normal
            if n.length < 1e-6:
                n = Vector((0, 0, 1))
            if abs(n.z) > 0.85:
                u_axis, v_axis = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                u_axis = Vector((-n.y, n.x, 0)).normalized()
                v_axis = Vector((0, 0, 1))
            coords = [(l.vert.co.dot(u_axis), l.vert.co.dot(v_axis)) for l in f.loops]
            min_u, max_u = min(c[0] for c in coords), max(c[0] for c in coords)
            min_v, max_v = min(c[1] for c in coords), max(c[1] for c in coords)
            su = max(0.08, min(1.0, (max_u - min_u) / tile_m))
            sv = max(0.08, min(1.0, (max_v - min_v) / tile_m))
            span_u = max(max_u - min_u, 1e-5)
            span_v = max(max_v - min_v, 1e-5)
            for l, (cu, cv) in zip(f.loops, coords):
                tu = (cu - min_u) / span_u * su
                tv = (cv - min_v) / span_v * sv
                l[uv_layer].uv = (ru0 + tu * du, rv0 + tv * dv)


def add_quad_outward(bm, uv_layer, p0, p1, p2, p3, key: str, target_normal: Vector,
                     parametric_uv: list[tuple[float, float]] | None = None):
    """Add a quad strictly oriented toward target_normal (100% safe for CS2 single-sided culling)."""
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    flipped = False
    if f.normal.dot(target_normal) < 0.0:
        f.normal_flip()
        f.normal_update()
        flipped = True
    if parametric_uv is not None:
        ru0, rv0, ru1, rv1 = UV[key]
        du, dv = ru1 - ru0, rv1 - rv0
        uvs = list(reversed(parametric_uv)) if flipped else parametric_uv
        for l, (u, v) in zip(f.loops, uvs):
            l[uv_layer].uv = (ru0 + u * du, rv0 + v * dv)
    else:
        set_face_uv_rect(f, uv_layer, key)
    return f


def add_tri_outward(bm, uv_layer, p0, p1, p2, key: str, target_normal: Vector):
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(target_normal) < 0.0:
        f.normal_flip()
        f.normal_update()
    set_face_uv_rect(f, uv_layer, key)
    return f


def add_box(bm, uv_layer, cx: float, cy: float, z0: float, sx: float, sy: float, sz: float,
            region: str = "GRANITE_WALL", tile_m: float | None = None,
            skip_bot: bool = False, skip_top: bool = False):
    hx, hy = sx * 0.5, sy * 0.5
    v = [
        bm.verts.new((cx - hx, cy - hy, z0)),
        bm.verts.new((cx + hx, cy - hy, z0)),
        bm.verts.new((cx + hx, cy + hy, z0)),
        bm.verts.new((cx - hx, cy + hy, z0)),
        bm.verts.new((cx - hx, cy - hy, z0 + sz)),
        bm.verts.new((cx + hx, cy - hy, z0 + sz)),
        bm.verts.new((cx + hx, cy + hy, z0 + sz)),
        bm.verts.new((cx - hx, cy + hy, z0 + sz)),
    ]
    fdefs = [
        (v[0], v[1], v[5], v[4]),  # South (-Y)
        (v[1], v[2], v[6], v[5]),  # East (+X)
        (v[2], v[3], v[7], v[6]),  # North (+Y)
        (v[3], v[0], v[4], v[7]),  # West (-X)
    ]
    if not skip_top:
        fdefs.append((v[4], v[5], v[6], v[7]))
    if not skip_bot:
        fdefs.append((v[0], v[3], v[2], v[1]))
    faces = [bm.faces.new(fd) for fd in fdefs]
    for f in faces:
        f.normal_update()
    set_box_uv(faces, uv_layer, region, tile_m=tile_m)
    return faces


def add_cylinder(bm, uv_layer, cx: float, cy: float, z0: float, radius: float, height: float,
                 segs: int = 12, region: str = "GRANITE_TRIM", cap_bot: bool = True, cap_top: bool = True):
    bot = [bm.verts.new((cx + radius * math.cos(2 * math.pi * i / segs),
                         cy + radius * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((cx + radius * math.cos(2 * math.pi * i / segs),
                         cy + radius * math.sin(2 * math.pi * i / segs), z0 + height)) for i in range(segs)]
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f.smooth = True
        faces.append(f)
    if cap_bot:
        faces.append(bm.faces.new(tuple(reversed(bot))))
    if cap_top:
        faces.append(bm.faces.new(tuple(top)))
    for f in faces:
        f.normal_update()
    set_box_uv(faces, uv_layer, region)
    return faces


def add_classical_column(bm, uv_layer, cx: float, cy: float, z0: float, total_h: float,
                         radius: float = 0.19, segs: int = 12, lod: int = 0):
    """Slender white granite Tuscan column with square plinth base and molded capital."""
    base_h = 0.22
    cap_h = 0.22
    shaft_h = max(total_h - base_h - cap_h, 0.3)
    if lod == 0:
        add_box(bm, uv_layer, cx, cy, z0, radius * 2.6, radius * 2.6, 0.14, "GRANITE_TRIM", skip_bot=True)
        add_cylinder(bm, uv_layer, cx, cy, z0 + 0.14, radius * 1.18, 0.08, segs=segs, region="GRANITE_TRIM", cap_bot=False)
        add_cylinder(bm, uv_layer, cx, cy, z0 + base_h, radius, shaft_h, segs=segs, region="GRANITE_TRIM", cap_bot=False, cap_top=False)
        add_cylinder(bm, uv_layer, cx, cy, z0 + base_h + shaft_h, radius * 1.18, 0.08, segs=segs, region="GRANITE_TRIM", cap_top=False)
        add_box(bm, uv_layer, cx, cy, z0 + total_h - 0.14, radius * 2.75, radius * 2.75, 0.14, "GRANITE_TRIM", skip_top=True)
    else:
        add_cylinder(bm, uv_layer, cx, cy, z0, radius, total_h, segs=max(6, segs // 2), region="GRANITE_TRIM", cap_bot=False, cap_top=False)


def add_vase_finial(bm, uv_layer, cx: float, cy: float, z0: float, scale: float = 1.0, lod: int = 0):
    """Carved Minnan granite urn/vase finial (宝瓶柱头) perched on stepped gable shoulders."""
    if lod >= 1:
        add_box(bm, uv_layer, cx, cy, z0, 0.38 * scale, 0.38 * scale, 0.72 * scale, "GRANITE_TRIM", skip_bot=True)
        return
    s = scale
    add_box(bm, uv_layer, cx, cy, z0, 0.44 * s, 0.44 * s, 0.28 * s, "GRANITE_TRIM", skip_bot=True)
    add_cylinder(bm, uv_layer, cx, cy, z0 + 0.28 * s, 0.11 * s, 0.16 * s, segs=8, region="GRANITE_TRIM", cap_bot=False, cap_top=False)
    add_cylinder(bm, uv_layer, cx, cy, z0 + 0.44 * s, 0.18 * s, 0.26 * s, segs=8, region="GRANITE_TRIM")
    add_cylinder(bm, uv_layer, cx, cy, z0 + 0.70 * s, 0.08 * s, 0.22 * s, segs=8, region="GRANITE_TRIM", cap_bot=False)


def add_arch_bay(bm, uv_layer, cx: float, y_front: float, thickness: float, bay_w: float,
                 clear_w: float, spring_z: float, top_z: float, segs: int = 12,
                 wall_region: str = "GRANITE_WALL", trim_region: str = "GRANITE_TRIM",
                 soffit_region: str = "SHADED_ARCADE", add_rim: bool = True, add_keystone: bool = True,
                 facing: str = "-Y"):
    """
    True solid granite wall bay pierced by a smooth semi-circular arch from Z=0 to spring_z+r.
    Supports '-Y' (South front), '+X' (East side), '-X' (West side)!
    """
    r = clear_w * 0.5
    half_bw = bay_w * 0.5
    pier_w = half_bw - r

    # Transform local (u along wall, d into wall thickness, z) -> world (x, y, z)
    # Local outward normal is d = -1!
    def to_w(u: float, d: float, z: float):
        if facing == "-Y":
            return (cx + u, y_front + d, z)
        elif facing == "+Y":
            return (cx - u, y_front - d, z)
        elif facing == "+X":
            return (y_front - d, cx + u, z)
        else:  # "-X"
            return (y_front + d, cx - u, z)

    out_n = {"-Y": Vector((0, -1, 0)), "+Y": Vector((0, 1, 0)),
             "+X": Vector((1, 0, 0)), "-X": Vector((-1, 0, 0))}[facing]

    # Left & right vertical pier blocks from Z=0 to spring_z
    if pier_w > 0.02:
        for sgn in (-1.0, 1.0):
            pu = sgn * (r + pier_w * 0.5)
            p_mid = to_w(pu, thickness * 0.5, 0.0)
            if facing in ("-Y", "+Y"):
                add_box(bm, uv_layer, p_mid[0], p_mid[1], 0.0, pier_w, thickness, spring_z, wall_region, tile_m=9.0, skip_bot=True)
            else:
                add_box(bm, uv_layer, p_mid[0], p_mid[1], 0.0, thickness, pier_w, spring_z, wall_region, tile_m=9.0, skip_bot=True)

    # Spandrel wall above spring_z with curved semi-circular arch cutout
    angles = [math.pi * (1.0 - i / segs) for i in range(segs + 1)]
    arch_f = [bm.verts.new(to_w(r * math.cos(a), 0.0, spring_z + r * math.sin(a))) for a in angles]
    arch_b = [bm.verts.new(to_w(r * math.cos(a), thickness, spring_z + r * math.sin(a))) for a in angles]

    outer_f, outer_b = [], []
    # Pin exact top-left and top-right rectangular spandrel corners so adjacent arches NEVER leave a corner gap!
    i_corner = max(1, segs // 6)
    for i, a in enumerate(angles):
        if i < i_corner:
            ou = -half_bw
            oz = spring_z + (i / i_corner) * (top_z - spring_z)
        elif i == i_corner:
            ou = -half_bw
            oz = top_z
        elif i > segs - i_corner:
            ou = half_bw
            oz = spring_z + ((segs - i) / i_corner) * (top_z - spring_z)
        elif i == segs - i_corner:
            ou = half_bw
            oz = top_z
        else:
            frac = (i - i_corner) / max(segs - 2 * i_corner, 1)
            ou = -half_bw + frac * bay_w
            oz = top_z
        outer_f.append(bm.verts.new(to_w(ou, 0.0, oz)))
        outer_b.append(bm.verts.new(to_w(ou, thickness, oz)))

    spandrel_faces, soffit_faces = [], []
    for i in range(segs):
        f1 = bm.faces.new((arch_f[i + 1], outer_f[i + 1], outer_f[i], arch_f[i]))
        f1.normal_update()
        if f1.normal.dot(out_n) < 0:
            f1.normal_flip(); f1.normal_update()

        f2 = bm.faces.new((arch_b[i], outer_b[i], outer_b[i + 1], arch_b[i + 1]))
        f2.normal_update()
        if f2.normal.dot(-out_n) < 0:
            f2.normal_flip(); f2.normal_update()

        f3 = bm.faces.new((outer_f[i + 1], outer_b[i + 1], outer_b[i], outer_f[i]))
        f3.normal_update()
        # Outer cap points away from arch center (0, thickness/2, spring_z)
        ac = Vector(to_w(0.0, thickness * 0.5, spring_z))
        if f3.normal.dot(f3.calc_center_median() - ac) < 0:
            f3.normal_flip(); f3.normal_update()

        f4 = bm.faces.new((arch_f[i], arch_f[i + 1], arch_b[i + 1], arch_b[i]))
        f4.normal_update()
        if f4.normal.dot(ac - f4.calc_center_median()) < 0:
            f4.normal_flip(); f4.normal_update()
        f4.smooth = True

        spandrel_faces.extend([f1, f2, f3])
        soffit_faces.append(f4)

    set_box_uv(spandrel_faces, uv_layer, wall_region, tile_m=9.0)
    set_box_uv(soffit_faces, uv_layer, soffit_region)

    if add_rim:
        rim_r0, rim_r1 = r - 0.02, r + 0.22
        r_in_f = [bm.verts.new(to_w(rim_r0 * math.cos(a), -0.09, spring_z + rim_r0 * math.sin(a))) for a in angles]
        r_out_f = [bm.verts.new(to_w(rim_r1 * math.cos(a), -0.09, spring_z + rim_r1 * math.sin(a))) for a in angles]
        r_in_b = [bm.verts.new(to_w(rim_r0 * math.cos(a), 0.03, spring_z + rim_r0 * math.sin(a))) for a in angles]
        r_out_b = [bm.verts.new(to_w(rim_r1 * math.cos(a), 0.03, spring_z + rim_r1 * math.sin(a))) for a in angles]
        rim_faces = []
        ac = Vector(to_w(0.0, -0.03, spring_z))
        for i in range(segs):
            rf1 = bm.faces.new((r_in_f[i + 1], r_out_f[i + 1], r_out_f[i], r_in_f[i]))
            rf1.normal_update()
            if rf1.normal.dot(out_n) < 0:
                rf1.normal_flip(); rf1.normal_update()
            rf2 = bm.faces.new((r_out_f[i + 1], r_out_b[i + 1], r_out_b[i], r_out_f[i]))
            rf2.normal_update()
            if rf2.normal.dot(rf2.calc_center_median() - ac) < 0:
                rf2.normal_flip(); rf2.normal_update()
            rf3 = bm.faces.new((r_in_b[i + 1], r_in_f[i + 1], r_in_f[i], r_in_b[i]))
            rf3.normal_update()
            if rf3.normal.dot(ac - rf3.calc_center_median()) < 0:
                rf3.normal_flip(); rf3.normal_update()
            rim_faces.extend([rf1, rf2, rf3])
        set_box_uv(rim_faces, uv_layer, trim_region)

    if add_keystone:
        kp = to_w(0.0, -0.10, spring_z + r - 0.08)
        if facing in ("-Y", "+Y"):
            add_box(bm, uv_layer, kp[0], kp[1], kp[2], 0.34, 0.24, 0.42, trim_region)
        else:
            add_box(bm, uv_layer, kp[0], kp[1], kp[2], 0.24, 0.34, 0.42, trim_region)


# =============================================================================
# _Win SUB-MESH + FRAMED SHUTTERS + GOTHIC POINTED-ARCH WINDOW
# =============================================================================
def add_window_quad(bm_win, uv_win, center: Vector, width: float, height: float,
                    facing: str = "-Y", tile_idx: int = 0):
    hw, hh = width * 0.5, height * 0.5
    cx, cy, cz = center.x, center.y, center.z
    if facing == "-Y":
        pts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh), (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
    elif facing == "+Y":
        pts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh), (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
    elif facing == "+X":
        pts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh), (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
    else:
        pts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh), (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]

    verts = [bm_win.verts.new(p) for p in pts]
    face = bm_win.faces.new(verts)
    face.normal_update()
    out_n = {"-Y": Vector((0, -1, 0)), "+Y": Vector((0, 1, 0)),
             "+X": Vector((1, 0, 0)), "-X": Vector((-1, 0, 0))}[facing]
    if face.normal.dot(out_n) < 0:
        face.normal_flip(); face.normal_update()

    col, row = tile_idx % 5, (tile_idx // 5) % 5
    u0, u1 = col * 0.2 + 0.005, (col + 1) * 0.2 - 0.005
    v0, v1 = row * 0.2 + 0.005, (row + 1) * 0.2 - 0.005
    for loop, uv in zip(face.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
        loop[uv_win].uv = uv
    return face


def add_framed_window(bm, uv_layer, bm_win, uv_win, cx: float, cy: float, z0: float,
                      w: float, h: float, facing: str = "-Y", shutter_ratio: float = 0.62,
                      add_sill: bool = True, add_lintel: bool = False, tile_idx: int = 0, lod: int = 0):
    """Crisp proud crimson louvered window with stone sill, mullions, shutters, and _Win glass."""
    dir_map = {"-Y": (0, -1), "+Y": (0, 1), "+X": (1, 0), "-X": (-1, 0)}
    dx, dy = dir_map[facing]

    def place_local(lu, ld, lz0, sw, sd, sh, reg):
        if facing in ("-Y", "+Y"):
            px = cx + (lu if facing == "-Y" else -lu)
            py = cy + dy * ld
            add_box(bm, uv_layer, px, py, lz0, sw, sd, sh, reg)
        else:
            px = cx + dx * ld
            py = cy + (lu if facing == "+X" else -lu)
            add_box(bm, uv_layer, px, py, lz0, sd, sw, sh, reg)

    if lod >= 1:
        # Clean streamlined LOD1 shutter + dark upper transom block (1 box total!)
        place_local(0.0, 0.04, z0, w, 0.08, h * shutter_ratio, "CRIMSON_SHUTTER")
        if shutter_ratio < 0.92:
            place_local(0.0, 0.03, z0 + h * shutter_ratio, w, 0.06, h * (1.0 - shutter_ratio), "DARK_IRON")
        return

    depth = 0.14
    ft = 0.10
    place_local(-w * 0.5 + ft * 0.5, 0.055, z0, ft, depth, h, "CRIMSON_TIMBER")
    place_local(w * 0.5 - ft * 0.5, 0.055, z0, ft, depth, h, "CRIMSON_TIMBER")
    place_local(0.0, 0.055, z0 + h - ft, w - ft * 2.02, depth, ft, "CRIMSON_TIMBER")
    place_local(0.0, 0.055, z0, w - ft * 2.02, depth, ft, "CRIMSON_TIMBER")
    # Center mullion
    if w >= 1.1:
        place_local(0.0, 0.07, z0 + ft, 0.08, depth * 0.85, h - ft * 2.02, "CRIMSON_TIMBER")
    shutter_h = h * shutter_ratio
    if shutter_ratio > 0.05 and shutter_ratio < 0.95:
        place_local(0.0, 0.075, z0 + shutter_h, w - ft * 2.02, depth * 0.85, 0.09, "CRIMSON_TIMBER")

    if shutter_ratio > 0.05:
        place_local(0.0, 0.035, z0 + ft * 0.5, w - ft * 1.6, 0.05, shutter_h - ft * 0.5, "CRIMSON_SHUTTER")

    glass_h = h - shutter_h - ft * 1.1
    if glass_h > 0.18:
        place_local(0.0, 0.025, z0 + shutter_h + 0.05, w - ft * 1.6, 0.03, glass_h, "DARK_IRON")
        glass_cz = z0 + shutter_h + 0.05 + glass_h * 0.5
        if bm_win is not None:
            gpos = Vector((cx, cy + dy * 0.055, glass_cz)) if facing in ("-Y", "+Y") else Vector((cx + dx * 0.055, cy, glass_cz))
            add_window_quad(bm_win, uv_win, gpos, w - ft * 1.9, glass_h, facing=facing, tile_idx=tile_idx)

    if add_sill:
        place_local(0.0, 0.12, z0 - 0.13, w + 0.24, 0.26, 0.14, "GRANITE_TRIM")
    if add_lintel:
        place_local(0.0, 0.10, z0 + h + 0.01, w + 0.24, 0.22, 0.16, "GRANITE_TRIM")


def add_pointed_arch_window(bm, uv_layer, bm_win, uv_win, cx: float, cy: float, z0: float,
                            w: float = 2.05, rect_h: float = 1.40, arch_h: float = 1.25,
                            facing: str = "-Y", tile_idx: int = 2, lod: int = 0):
    """
    Authentic Gothic Pointed-Arch Window (尖拱窗) unique to XMUNangyingHall's
    twin corner-tower gables and North central gable!
    Uses mathutils.geometry.tessellate_polygon + strict outward normal checks.
    """
    dy = -1.0 if facing == "-Y" else 1.0
    out_n = Vector((0, dy, 0))
    hw = w * 0.5
    spring_z = z0 + rect_h

    # Build exact 2-center Gothic lancet arch points from left spring (-hw, spring_z)
    # up to pointed apex (0, spring_z + arch_h) and down to right spring (+hw, spring_z)
    segs_side = 5 if lod == 0 else 3
    # Quadratic Bezier curving steeply then converging cleanly to crisp pointed apex!
    def arch_curve(t: float, side_sgn: float):
        # t=0 at spring (side_sgn*hw, spring_z), t=1 at apex (0, spring_z+arch_h)
        p0 = Vector((side_sgn * hw, spring_z))
        p1 = Vector((side_sgn * hw * 0.92, spring_z + arch_h * 0.62))
        p2 = Vector((0.0, spring_z + arch_h))
        q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2
        return (q.x, q.y)

    # CCW 2D outline of inner window opening (u, z)
    poly_in = [(-hw, z0), (hw, z0)]
    for i in range(segs_side + 1):
        poly_in.append(arch_curve(i / segs_side, 1.0))
    for i in range(1, segs_side + 1):
        poly_in.append(arch_curve(1.0 - i / segs_side, -1.0))

    # 1) Dark interior backing polygon slightly proud of granite wall (ld = 0.03m)
    tris = tessellate_polygon([[Vector((u, z)) for u, z in poly_in]])
    y_back = cy + dy * 0.03
    for i0, i1, i2 in tris:
        p0 = (cx + poly_in[i0][0], y_back, poly_in[i0][1])
        p1 = (cx + poly_in[i1][0], y_back, poly_in[i1][1])
        p2 = (cx + poly_in[i2][0], y_back, poly_in[i2][1])
        add_tri_outward(bm, uv_layer, p0, p1, p2, "DARK_IRON", out_n)

    # 2) _Win pointed-arch glass triangles slightly proud of backing (ld = 0.055m)
    if bm_win is not None and lod == 0:
        y_gl = cy + dy * 0.055
        total_h = rect_h + arch_h
        col, row = tile_idx % 5, (tile_idx // 5) % 5
        u0_t, v0_t = col * 0.2 + 0.008, row * 0.2 + 0.008
        for i0, i1, i2 in tris:
            pts3 = [(cx + poly_in[k][0], y_gl, poly_in[k][1]) for k in (i0, i1, i2)]
            vs = [bm_win.verts.new(p) for p in pts3]
            f = bm_win.faces.new(vs)
            f.normal_update()
            if f.normal.dot(out_n) < 0:
                f.normal_flip(); f.normal_update()
            for l in f.loops:
                lu = (l.vert.co.x - (cx - hw)) / max(w, 1e-4)
                lv = (l.vert.co.z - z0) / max(total_h, 1e-4)
                l[uv_win].uv = (u0_t + max(0.0, min(1.0, lu)) * 0.184,
                                v0_t + max(0.0, min(1.0, lv)) * 0.184)

    # 3) Raised Gothic Pointed-Arch Granite Trim Surround + Crimson Inner Frame & Mullions
    def add_arch_ribbon(pts_inner, offset_out, d_front, d_back, reg):
        n_pts = len(pts_inner)
        pts_outer = []
        # Compute outward offset per vertex in 2D (u, z)
        cz_mid = z0 + rect_h * 0.55
        for u, z in pts_inner:
            if z <= z0 + 0.01:
                pts_outer.append((u + (offset_out if u > 0 else -offset_out), z - offset_out * 0.4))
            else:
                v_dir = Vector((u, z - cz_mid))
                if v_dir.length < 1e-4:
                    v_dir = Vector((0, 1))
                v_dir.normalize()
                pts_outer.append((u + v_dir.x * offset_out, z + v_dir.y * offset_out))
        for i in range(n_pts):
            j = (i + 1) % n_pts
            # Skip bottom sill edge for arch trim
            if pts_inner[i][1] <= z0 + 0.01 and pts_inner[j][1] <= z0 + 0.01:
                continue
            a0 = (cx + pts_inner[i][0], cy + dy * d_front, pts_inner[i][1])
            a1 = (cx + pts_inner[j][0], cy + dy * d_front, pts_inner[j][1])
            b1 = (cx + pts_outer[j][0], cy + dy * d_front, pts_outer[j][1])
            b0 = (cx + pts_outer[i][0], cy + dy * d_front, pts_outer[i][1])
            add_quad_outward(bm, uv_layer, a0, a1, b1, b0, reg, out_n)
            # Outer rim depth return back into wall
            c0 = (cx + pts_outer[i][0], cy + dy * d_back, pts_outer[i][1])
            c1 = (cx + pts_outer[j][0], cy + dy * d_back, pts_outer[j][1])
            mid_edge = Vector(((b0[0] + b1[0]) * 0.5 - cx, 0.0, (b0[2] + b1[2]) * 0.5 - cz_mid))
            add_quad_outward(bm, uv_layer, b0, b1, c1, c0, reg, mid_edge)

    # Inner crimson pointed-arch window frame
    add_arch_ribbon(poly_in, 0.09, 0.095, 0.02, "CRIMSON_TIMBER")
    if lod == 0:
        # Outer dressed granite pointed-arch voussoir surround!
        poly_mid = []
        cz_mid = z0 + rect_h * 0.55
        for u, z in poly_in:
            if z <= z0 + 0.01:
                poly_mid.append((u + (0.09 if u > 0 else -0.09), z))
            else:
                vd = Vector((u, z - cz_mid)).normalized()
                poly_mid.append((u + vd.x * 0.09, z + vd.y * 0.09))
        add_arch_ribbon(poly_mid, 0.16, 0.125, -0.02, "GRANITE_TRIM")
        # Crimson Gothic mullions: center vertical + transom + lower sill
        add_box(bm, uv_layer, cx, cy + dy * 0.075, z0, 0.08, 0.11, rect_h + arch_h - 0.04, "CRIMSON_TIMBER")
        add_box(bm, uv_layer, cx, cy + dy * 0.075, spring_z, w - 0.06, 0.11, 0.08, "CRIMSON_TIMBER")
        add_box(bm, uv_layer, cx, cy + dy * 0.075, z0 + rect_h * 0.5, w - 0.06, 0.09, 0.06, "CRIMSON_TIMBER")
        # Projecting granite sill
        add_box(bm, uv_layer, cx, cy + dy * 0.13, z0 - 0.15, w + 0.44, 0.28, 0.16, "GRANITE_TRIM")


# =============================================================================
# STEPPED MINNAN-BAROQUE GABLE (CONCAVE-SAFE TESSELLATION!)
# =============================================================================
def add_stepped_gable(bm, uv_layer, cx: float, y_front: float, thickness: float,
                      width: float, z_base: float, height: float, facing: str = "-Y",
                      add_finials: bool = True, finial_scale: float = 1.0, lod: int = 0):
    """
    Build a solid stepped curved-shoulder Minnan-Baroque granite gable wall
    (verified from Nangying & Yingxue photos 02/10/03/06 & drawing 70) using
    mathutils.geometry.tessellate_polygon so concave curves NEVER flip or tear!
    """
    dy = -1.0 if facing == "-Y" else 1.0
    out_n = Vector((0, dy, 0))
    hw = width * 0.5

    # Exact symmetric stepped curved-shoulder Minnan-Baroque 2D profile (u, z)
    # Going CCW from bottom-left -> bottom-right -> up right curve -> apex -> down left curve
    if lod <= 1:
        pts_2d = [
            (-hw,         z_base),
            ( hw,         z_base),
            ( hw,         z_base + height * 0.14),
            ( hw * 0.88,  z_base + height * 0.16),
            ( hw * 0.72,  z_base + height * 0.30),
            ( hw * 0.57,  z_base + height * 0.49),
            ( hw * 0.47,  z_base + height * 0.65),
            ( hw * 0.36,  z_base + height * 0.65),
            ( 0.0,        z_base + height),
            (-hw * 0.36,  z_base + height * 0.65),
            (-hw * 0.47,  z_base + height * 0.65),
            (-hw * 0.57,  z_base + height * 0.49),
            (-hw * 0.72,  z_base + height * 0.30),
            (-hw * 0.88,  z_base + height * 0.16),
            (-hw,         z_base + height * 0.14),
        ]
    else:
        # Clean 5-vertex stepped silhouette for LOD2!
        pts_2d = [
            (-hw,        z_base),
            ( hw,        z_base),
            ( hw * 0.52, z_base + height * 0.55),
            ( 0.0,       z_base + height),
            (-hw * 0.52, z_base + height * 0.55),
        ]

    # Front & back triangulated faces via Blender's exact ear-clipping tessellator
    tris = tessellate_polygon([[Vector((u, z)) for u, z in pts_2d]])
    y_f = y_front
    y_b = y_front - dy * thickness

    front_faces, back_faces = [], []
    for i0, i1, i2 in tris:
        pf = [bm.verts.new((cx + pts_2d[k][0], y_f, pts_2d[k][1])) for k in (i0, i1, i2)]
        ff = bm.faces.new(pf)
        ff.normal_update()
        if ff.normal.dot(out_n) < 0:
            ff.normal_flip(); ff.normal_update()
        front_faces.append(ff)

        pb = [bm.verts.new((cx + pts_2d[k][0], y_b, pts_2d[k][1])) for k in (i0, i1, i2)]
        fb = bm.faces.new(pb)
        fb.normal_update()
        if fb.normal.dot(-out_n) < 0:
            fb.normal_flip(); fb.normal_update()
        back_faces.append(fb)

    set_box_uv(front_faces, uv_layer, "GRANITE_WALL", tile_m=8.0)
    set_box_uv(back_faces, uv_layer, "GRANITE_WALL", tile_m=8.0)

    # Perimeter edge quads along the stepped profile (all outward-facing!)
    n_p = len(pts_2d)
    edge_faces = []
    for i in range(n_p):
        j = (i + 1) % n_p
        u0, z0p = pts_2d[i]
        u1, z1p = pts_2d[j]
        # Skip bottom edge resting on wall below
        if i == 0:
            continue
        # Outward 2D normal for CCW contour: (dz, -du) -> in (X, Z) plane
        du_e, dz_e = u1 - u0, z1p - z0p
        en = Vector((dz_e, 0.0, -du_e))
        if en.length < 1e-5:
            continue
        en.normalize()
        q = add_quad_outward(
            bm, uv_layer,
            (cx + u0, y_f, z0p), (cx + u1, y_f, z1p),
            (cx + u1, y_b, z1p), (cx + u0, y_b, z0p),
            "GRANITE_TRIM", en
        )
        edge_faces.append(q)

    # Molded projecting granite coping trim along the baroque silhouette (LOD0!)
    if lod == 0:
        cop_out = 0.14
        cop_y0 = y_f + dy * 0.14
        cop_y1 = y_b - dy * 0.06
        for i in range(1, n_p):
            j = (i + 1) % n_p
            if j == 0:
                continue
            u0, z0p = pts_2d[i]
            u1, z1p = pts_2d[j]
            du_e, dz_e = u1 - u0, z1p - z0p
            el = math.hypot(du_e, dz_e)
            if el < 0.05:
                continue
            nx_e, nz_e = dz_e / el, -du_e / el
            # Extruded coping bar along edge
            p_in0 = (cx + u0, z0p)
            p_in1 = (cx + u1, z1p)
            p_ex0 = (cx + u0 + nx_e * cop_out, z0p + nz_e * cop_out)
            p_ex1 = (cx + u1 + nx_e * cop_out, z1p + nz_e * cop_out)
            add_quad_outward(bm, uv_layer,
                             (p_in0[0], cop_y0, p_in0[1]), (p_in1[0], cop_y0, p_in1[1]),
                             (p_ex1[0], cop_y0, p_ex1[1]), (p_ex0[0], cop_y0, p_ex0[1]),
                             "GRANITE_TRIM", out_n)
            add_quad_outward(bm, uv_layer,
                             (p_ex0[0], cop_y0, p_ex0[1]), (p_ex1[0], cop_y0, p_ex1[1]),
                             (p_ex1[0], cop_y1, p_ex1[1]), (p_ex0[0], cop_y1, p_ex0[1]),
                             "GRANITE_TRIM", Vector((nx_e, 0.0, nz_e)))

    # Carved granite vase finials on gable shoulder corners!
    if add_finials and lod <= 1:
        for sgn in (-1.0, 1.0):
            add_vase_finial(bm, uv_layer, cx + sgn * (hw - 0.24), y_f - dy * thickness * 0.5,
                            z_base + height * 0.14, scale=finial_scale, lod=lod)


# =============================================================================
# EMERALD-GREEN COVERED LINKING CORRIDOR STUB (CONNECTS THE 5 QUNXIAN HALLS!)
# =============================================================================
def add_linking_corridor(bm, uv_layer, x_attach: float, dir_x: float, cy: float,
                         length: float = 4.0, width: float = 3.4, lod: int = 0):
    """
    Build a low emerald-green-tiled covered walkway stub protruding cleanly along
    dir_x (-1 for West, +1 for East) from x_attach!
    """
    x0 = x_attach
    x1 = x_attach + dir_x * length
    cx = (x0 + x1) * 0.5
    eave_z = 3.55
    ridge_z = 4.42
    hw = (width + 0.55) * 0.5  # Overhanging eave half-width

    if lod >= 2:
        # Clean ultra-low-poly corridor canopy for LOD2 (~10 faces!)
        add_box(bm, uv_layer, cx, cy, 0.0, length, width * 0.82, eave_z, "SHADED_ARCADE", skip_bot=True, skip_top=True)
        add_quad_outward(bm, uv_layer, (min(x0, x1), cy - hw, eave_z), (max(x0, x1), cy - hw, eave_z),
                         (max(x0, x1), cy, ridge_z), (min(x0, x1), cy, ridge_z), "ROOF_EMERALD_WING", Vector((0, -0.4, 1)))
        add_quad_outward(bm, uv_layer, (max(x0, x1), cy + hw, eave_z), (min(x0, x1), cy + hw, eave_z),
                         (min(x0, x1), cy, ridge_z), (max(x0, x1), cy, ridge_z), "ROOF_EMERALD_WING", Vector((0, 0.4, 1)))
        return

    # Ground paving curb
    add_box(bm, uv_layer, cx, cy, 0.0, length, width, 0.12, "GRANITE_TRIM", skip_bot=True)

    # Slender pale granite square columns (2 pairs along the corridor length)
    col_xs = [x_attach + dir_x * (length * 0.42), x_attach + dir_x * (length - 0.32)]
    col_y_off = width * 0.5 - 0.24
    for colx in col_xs:
        for sy in (-1.0, 1.0):
            add_box(bm, uv_layer, colx, cy + sy * col_y_off, 0.12, 0.28, 0.28, eave_z - 0.34, "GRANITE_TRIM", skip_bot=True)
            if lod == 0:
                add_box(bm, uv_layer, colx, cy + sy * col_y_off, 0.12, 0.38, 0.38, 0.22, "GRANITE_TRIM", skip_bot=True)
                add_box(bm, uv_layer, colx, cy + sy * col_y_off, eave_z - 0.34, 0.38, 0.38, 0.16, "GRANITE_TRIM")

    # Crimson timber eave beams & shaded ceiling soffit
    add_box(bm, uv_layer, cx, cy, eave_z - 0.22, length + 0.15, width + 0.40, 0.22, "CRIMSON_TIMBER")
    add_box(bm, uv_layer, cx, cy, eave_z - 0.26, length, width - 0.12, 0.06, "SHADED_ARCADE")

    # Emerald-green glazed pitched tile roof slopes (ridge runs along X!)
    xa, xb = min(x0, x1), max(x0, x1)
    # Overhang slightly on outer free end
    if dir_x > 0:
        xb += 0.25
    else:
        xa -= 0.25

    # South slope: ridge (v=1) down to south eave (v=0) so golden ochre drip-tiles sit along the eave!
    add_quad_outward(
        bm, uv_layer,
        (xa, cy - hw, eave_z), (xb, cy - hw, eave_z),
        (xb, cy, ridge_z), (xa, cy, ridge_z),
        "ROOF_EMERALD_WING", Vector((0, -0.45, 1.0)),
        parametric_uv=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    )
    # North slope
    add_quad_outward(
        bm, uv_layer,
        (xb, cy + hw, eave_z), (xa, cy + hw, eave_z),
        (xa, cy, ridge_z), (xb, cy, ridge_z),
        "ROOF_EMERALD_WING", Vector((0, 0.45, 1.0)),
        parametric_uv=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    )
    # Crimson gable triangle on free outer end
    x_end = xb if dir_x > 0 else xa
    add_tri_outward(
        bm, uv_layer,
        (x_end, cy - hw, eave_z), (x_end, cy + hw, eave_z), (x_end, cy, ridge_z),
        "CRIMSON_TIMBER", Vector((dir_x, 0, 0))
    )
    # Blue-white ceramic ridge cap
    add_box(bm, uv_layer, (xa + xb) * 0.5, cy, ridge_z - 0.06, xb - xa + 0.04, 0.24, 0.26, "RIDGE_TRIM")


# =============================================================================
# MINNAN CONCAVE SANCHUAN XIESHAN ROOF (TONGAN & JIMEI — M1 HARMONIZED!)
# =============================================================================
def add_sanchuan_xieshan_roof(bm, uv_layer, cx: float, cy: float, z_eave: float,
                              span_x: float, span_y: float, ridge_h: float,
                              center_step_boost: float = 0.50, lod: int = 0):
    """
    Faithful Minnan Jiageng emerald-green glazed Sanchuan Xieshan roof
    (三川燕尾歇山顶 + 蓝白回纹剪瓷雕 + 分水垂脊 + 朱红山花悬鱼 + 戗脊龙卷)
    harmonizing pixel-for-pixel with M1 XMUQunxianHall!
    """
    hx = span_x * 0.5
    hy = span_y * 0.5
    gable_hx = hx * 0.80  # Crisp Xieshan half-gable + hipped end skirts

    if lod >= 2:
        # Ultra-clean LOD2 emerald-green sanchuan silhouette (~32 faces total!)
        nx2 = 6
        def rz2(tx):
            if abs(tx) <= 0.36:
                u = (tx + 0.36) / 0.72
                return z_eave + ridge_h + center_step_boost - 0.22 + 0.95 * 4 * (u - 0.5) ** 2
            u = (tx + 1.0) / 0.64 if tx < 0 else (tx - 0.36) / 0.64
            return z_eave + ridge_h - 0.30 + 0.95 * 4 * (u - 0.5) ** 2
        for side in (-1.0, 1.0):
            for ix in range(nx2):
                tx0 = -1.0 + 2.0 * ix / nx2
                tx1 = -1.0 + 2.0 * (ix + 1) / nx2
                reg = "ROOF_EMERALD_WING"
                p_e0 = (cx + tx0 * hx, cy + side * hy, z_eave + 0.45 * abs(tx0) ** 3)
                p_e1 = (cx + tx1 * hx, cy + side * hy, z_eave + 0.45 * abs(tx1) ** 3)
                p_r1 = (cx + tx1 * gable_hx, cy, rz2(tx1))
                p_r0 = (cx + tx0 * gable_hx, cy, rz2(tx0))
                add_quad_outward(bm, uv_layer, p_e0, p_e1, p_r1, p_r0, reg,
                                 Vector((0, side * 0.4, 1.0)),
                                 parametric_uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
        # End hips & crimson gable peaks
        for sx in (-1.0, 1.0):
            gx_r = cx + sx * gable_hx
            gx_e = cx + sx * hx
            rz_e = rz2(sx)
            add_tri_outward(bm, uv_layer, (gx_e, cy - hy, z_eave + 0.45),
                            (gx_e, cy + hy, z_eave + 0.45), (gx_r, cy, rz_e),
                            "ROOF_EMERALD_WING", Vector((sx, 0, 0.7)))
        # Main ridge bar
        add_box(bm, uv_layer, cx, cy, z_eave + ridge_h + 0.1, gable_hx * 2.0, 0.42, 0.62, "RIDGE_TRIM", skip_bot=True)
        return

    nx = 18 if lod == 0 else 9
    ny = 5 if lod == 0 else 3

    def ridge_z(tx: float) -> float:
        if tx < -0.36:
            u = (tx + 1.0) / 0.64
            return z_eave + ridge_h - 0.35 + 1.15 * 4.0 * (u - 0.5) ** 2
        elif tx > 0.36:
            u = (tx - 0.36) / 0.64
            return z_eave + ridge_h - 0.35 + 1.15 * 4.0 * (u - 0.5) ** 2
        else:
            u = (tx + 0.36) / 0.72
            return z_eave + ridge_h + center_step_boost - 0.25 + 1.12 * 4.0 * (u - 0.5) ** 2

    def eave_lift(tx: float) -> float:
        return 0.52 * (abs(tx) ** 3)

    # South (-Y) and North (+Y) concave curved tiled slopes
    for side in (-1.0, 1.0):
        grid = []
        for ix in range(nx + 1):
            tx = -1.0 + 2.0 * (ix / nx)
            rx = cx + tx * gable_hx
            ex = cx + tx * hx
            rz = ridge_z(tx)
            ez = z_eave + eave_lift(tx)
            col_verts = []
            for iy in range(ny + 1):
                s = iy / ny  # 0 at ridge -> 1 at eave
                px = rx + (ex - rx) * s
                py = cy + side * (s * hy)
                pz = rz * (1.0 - s) + ez * s - 0.21 * ridge_h * math.sin(s * math.pi)
                col_verts.append(bm.verts.new((px, py, pz)))
            grid.append(col_verts)

        # Map UV u cleanly per sanchuan section (Left 0..nx/3, Center nx/3..2nx/3, Right 2nx/3..nx)
        # so tile ribs stay fine, uniform & razor-sharp across the entire 56m roof!
        sec_n = max(1, nx // 3)
        for ix in range(nx):
            sec_idx = min(2, ix // sec_n)
            local_i = ix - sec_idx * sec_n
            local_n = (nx - 2 * sec_n) if sec_idx == 2 else sec_n
            reg = "ROOF_EMERALD_CENTER" if sec_idx == 1 else "ROOF_EMERALD_WING"
            ru0, rv0, ru1, rv1 = UV[reg]
            for iy in range(ny):
                v00, v10 = grid[ix][iy], grid[ix + 1][iy]
                v11, v01 = grid[ix + 1][iy + 1], grid[ix][iy + 1]
                f = bm.faces.new((v01, v11, v10, v00) if side < 0 else (v00, v10, v11, v01))
                f.normal_update()
                if f.normal.z < 0.0:
                    f.normal_flip(); f.normal_update()
                u_a = ru0 + (local_i / local_n) * (ru1 - ru0)
                u_b = ru0 + ((local_i + 1) / local_n) * (ru1 - ru0)
                v_a = rv1 - (iy / ny) * (rv1 - rv0)
                v_b = rv1 - ((iy + 1) / ny) * (rv1 - rv0)
                uvs = [(u_a, v_b), (u_b, v_b), (u_b, v_a), (u_a, v_a)] if side < 0 else [(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv

        # Eave crimson fascia + snow-free shaded soffit underside
        for ix in range(nx):
            e0, e1 = grid[ix][ny], grid[ix + 1][ny]
            b0 = bm.verts.new((e0.co.x, e0.co.y, e0.co.z - 0.32))
            b1 = bm.verts.new((e1.co.x, e1.co.y, e1.co.z - 0.32))
            in_y = cy + side * (hy * 0.72)
            s0 = bm.verts.new((e0.co.x, in_y, z_eave - 0.24))
            s1 = bm.verts.new((e1.co.x, in_y, z_eave - 0.24))
            ff = bm.faces.new((b0, b1, e1, e0) if side < 0 else (e0, e1, b1, b0))
            sf = bm.faces.new((s0, s1, b1, b0) if side < 0 else (b0, b1, s1, s0))
            ff.normal_update(); sf.normal_update()
            if ff.normal.y * side < 0:
                ff.normal_flip(); ff.normal_update()
            if sf.normal.z > 0:
                sf.normal_flip(); sf.normal_update()
            set_face_uv_rect(ff, uv_layer, "CRIMSON_TIMBER")
            set_face_uv_rect(sf, uv_layer, "SHADED_ARCADE")

        # 2 Authentic Transverse Divider Ridges (分水垂脊) at tx = ±0.36 (seen clearly on Tongan & Jimei!)
        if lod == 0:
            for d_tx in (-0.36, 0.36):
                d_rx = cx + d_tx * gable_hx
                d_ex = cx + d_tx * hx
                d_rz = ridge_z(d_tx) + 0.16
                d_ez = z_eave + eave_lift(d_tx) + 0.12
                seg_d = 5
                for k in range(seg_d):
                    sa, sb = k / seg_d, (k + 1) / seg_d
                    x_a = d_rx + (d_ex - d_rx) * sa
                    x_b = d_rx + (d_ex - d_rx) * sb
                    y_a = cy + side * (sa * hy * 0.94)
                    y_b = cy + side * (sb * hy * 0.94)
                    z_a = d_rz * (1 - sa) + d_ez * sa - 0.21 * ridge_h * math.sin(sa * math.pi)
                    z_b = d_rz * (1 - sb) + d_ez * sb - 0.21 * ridge_h * math.sin(sb * math.pi)
                    w_d = 0.14
                    h_d = 0.24
                    pts_d = [
                        (x_a - w_d, y_a, z_a - 0.06), (x_a + w_d, y_a, z_a - 0.06),
                        (x_b + w_d, y_b, z_b - 0.06), (x_b - w_d, y_b, z_b - 0.06),
                        (x_a - w_d * 0.7, y_a, z_a + h_d), (x_a + w_d * 0.7, y_a, z_a + h_d),
                        (x_b + w_d * 0.7, y_b, z_b + h_d), (x_b - w_d * 0.7, y_b, z_b + h_d),
                    ]
                    dv = [bm.verts.new(p) for p in pts_d]
                    dfaces = [
                        bm.faces.new((dv[4], dv[5], dv[6], dv[7])),
                        bm.faces.new((dv[0], dv[3], dv[7], dv[4])),
                        bm.faces.new((dv[1], dv[5], dv[6], dv[2])),
                    ]
                    for df in dfaces:
                        df.normal_update()
                        if df.normal.z < -0.5:
                            df.normal_flip(); df.normal_update()
                    set_box_uv(dfaces, uv_layer, "RIDGE_TRIM")
                # Small upturned scroll tip at eave end of divider ridge
                tip_y = cy + side * (hy * 0.92)
                tip_x = d_rx + (d_ex - d_rx) * 0.92
                tip_z = d_ez + 0.08
                add_box(bm, uv_layer, tip_x, tip_y, tip_z, 0.26, 0.56, 0.42, "RIDGE_TRIM", skip_bot=True)

    # East & West Crimson Gable Triangles (朱红山花) + Blue-White Pendant (悬鱼) + Lower Emerald Hip Skirts
    for side_x in (-1.0, 1.0):
        gx_top = cx + side_x * gable_hx
        gx_eave = cx + side_x * hx
        rz_end = ridge_z(side_x)
        hip_s = 0.55
        hip_y = hy * hip_s
        hip_z = rz_end * (1 - hip_s) + (z_eave + 0.52) * hip_s - 0.21 * ridge_h * math.sin(hip_s * math.pi)
        hip_x = gx_top + (gx_eave - gx_top) * hip_s

        # Crimson Gable Triangle
        pt_t = Vector((gx_top, cy, rz_end))
        pt_s = Vector((hip_x, cy - hip_y, hip_z))
        pt_n = Vector((hip_x, cy + hip_y, hip_z))
        gf = add_tri_outward(bm, uv_layer, pt_t, pt_s, pt_n, "CRIMSON_TIMBER", Vector((side_x, 0, 0)))

        # Painted Blue-White Gable Pendant (悬鱼) sitting cleanly +0.08m proud along true slanted gable normal!
        if lod == 0:
            gn = gf.normal.normalized()
            # Interpolate exact points on the slanted gable triangle plane, offset outward along gn!
            p_top = pt_t + (pt_s + pt_n - 2.0 * pt_t) * 0.05 + gn * 0.08
            p_bot_s = pt_t + (pt_s - pt_t) * 0.72 + (pt_n - pt_s) * 0.14 + gn * 0.08
            p_bot_n = pt_t + (pt_n - pt_t) * 0.72 + (pt_s - pt_n) * 0.14 + gn * 0.08
            pf = add_tri_outward(bm, uv_layer, p_top, p_bot_s, p_bot_n, "GABLE_PENDANT", gn)
            # Explicit upright triangle UV so the painted pendant ornament centers crisply!
            pu0, pv0, pu1, pv1 = UV["GABLE_PENDANT"]
            uv_map = [(0.5 * (pu0 + pu1), pv1), (pu0, pv0), (pu1, pv0)]
            for l in pf.loops:
                if (l.vert.co - p_top).length < 0.05:
                    l[uv_layer].uv = uv_map[0]
                elif (l.vert.co - p_bot_s).length < 0.05:
                    l[uv_layer].uv = uv_map[1]
                else:
                    l[uv_layer].uv = uv_map[2]

        # Lower Hip Skirt (emerald green tiles with drip edge along side eave!)
        add_quad_outward(
            bm, uv_layer,
            (gx_eave, cy - hy, z_eave + 0.52), (gx_eave, cy + hy, z_eave + 0.52),
            (hip_x, cy + hip_y, hip_z), (hip_x, cy - hip_y, hip_z),
            "ROOF_EMERALD_WING", Vector((side_x * 0.5, 0, 1.0)),
            parametric_uv=[(0.0, 0.0), (1.0, 0.0), (0.85, 1.0), (0.15, 1.0)]
        )
        # Side crimson eave fascia
        add_quad_outward(
            bm, uv_layer,
            (gx_eave, cy - hy, z_eave + 0.20), (gx_eave, cy + hy, z_eave + 0.20),
            (gx_eave, cy + hy, z_eave + 0.52), (gx_eave, cy - hy, z_eave + 0.52),
            "CRIMSON_TIMBER", Vector((side_x, 0, 0))
        )

    # Raised Blue-and-White Key-Fret Three-Section Swallowtail Main Ridge (三川燕尾主脊)
    ridge_w = 0.44
    ridge_bar_h = 0.66
    for ix in range(nx):
        tx0 = -1.0 + 2.0 * (ix / nx)
        tx1 = -1.0 + 2.0 * ((ix + 1) / nx)
        x0, x1 = cx + tx0 * gable_hx, cx + tx1 * gable_hx
        z0, z1 = ridge_z(tx0), ridge_z(tx1)
        pts = [
            (x0, cy - ridge_w * 0.5, z0 - 0.10),
            (x1, cy - ridge_w * 0.5, z1 - 0.10),
            (x1, cy + ridge_w * 0.5, z1 - 0.10),
            (x0, cy + ridge_w * 0.5, z0 - 0.10),
            (x0, cy - ridge_w * 0.32, z0 + ridge_bar_h),
            (x1, cy - ridge_w * 0.32, z1 + ridge_bar_h),
            (x1, cy + ridge_w * 0.32, z1 + ridge_bar_h),
            (x0, cy + ridge_w * 0.32, z0 + ridge_bar_h),
        ]
        rv = [bm.verts.new(p) for p in pts]
        rfs = [
            bm.faces.new((rv[0], rv[1], rv[5], rv[4])),
            bm.faces.new((rv[2], rv[3], rv[7], rv[6])),
            bm.faces.new((rv[4], rv[5], rv[6], rv[7])),
            bm.faces.new((rv[3], rv[0], rv[4], rv[7])),
            bm.faces.new((rv[1], rv[2], rv[6], rv[5])),
        ]
        for f in rfs:
            f.normal_update()
        set_box_uv(rfs, uv_layer, "RIDGE_TRIM")

    # Curved Swallowtail Horn Tips + Corner Dragon Scrolls
    def add_curved_fin(base_x, base_y, base_z, dir_x, dir_y, length, height, half_t, region, steps_f=4):
        rings_f = []
        dlen = max(math.hypot(dir_x, dir_y), 1e-5)
        nx_p, ny_p = -dir_y / dlen, dir_x / dlen
        for k in range(steps_f + 1):
            t = k / steps_f
            px = base_x + dir_x * (length * t)
            py = base_y + dir_y * (length * t)
            pz = base_z + height * (t ** 1.45)
            w_cur = half_t * (1.0 - 0.80 * t)
            h_cur = 0.32 * (1.0 - 0.82 * t)
            rings_f.append([
                bm.verts.new((px - nx_p * w_cur, py - ny_p * w_cur, pz - h_cur)),
                bm.verts.new((px + nx_p * w_cur, py + ny_p * w_cur, pz - h_cur)),
                bm.verts.new((px + nx_p * w_cur, py + ny_p * w_cur, pz + h_cur)),
                bm.verts.new((px - nx_p * w_cur, py - ny_p * w_cur, pz + h_cur)),
            ])
        fin_faces = []
        for k in range(steps_f):
            r0, r1 = rings_f[k], rings_f[k + 1]
            c_mid = Vector(((r0[0].co.x + r0[2].co.x + r1[0].co.x + r1[2].co.x) * 0.25,
                            (r0[0].co.y + r0[2].co.y + r1[0].co.y + r1[2].co.y) * 0.25,
                            (r0[0].co.z + r0[2].co.z + r1[0].co.z + r1[2].co.z) * 0.25))
            for i in range(4):
                j = (i + 1) % 4
                f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - c_mid) < 0:
                    f.normal_flip(); f.normal_update()
                fin_faces.append(f)
        cap_end = bm.faces.new(tuple(rings_f[-1]))
        cap_end.normal_update()
        fin_faces.append(cap_end)
        set_box_uv(fin_faces, uv_layer, region)

    fin_steps = 4 if lod == 0 else 2
    for h_tx in (-1.0, -0.36, 0.36, 1.0):
        hx_pos = cx + h_tx * gable_hx
        hz_pos = ridge_z(h_tx) + ridge_bar_h * 0.72
        out_dir = -1.0 if h_tx < 0 else 1.0
        add_curved_fin(hx_pos, cy, hz_pos, out_dir, 0.0, length=0.78, height=1.22,
                       half_t=0.14, region="RIDGE_TRIM", steps_f=fin_steps)

    if lod == 0:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                add_curved_fin(cx + sx * (hx - 0.14), cy + sy * (hy - 0.14), z_eave + 0.54,
                               sx * 0.75, sy * 0.66, length=0.95, height=1.05,
                               half_t=0.18, region="DRAGON_SCROLL", steps_f=4)


# =============================================================================
# BUILDER 1: NANGYING HALL & YINGXUE HALL (3F RED-TILE TWIN CORNER TOWERS)
# =============================================================================
def build_nangying_yingxue_mesh(bm, uv_layer, bm_win, uv_win,
                                W: float, D: float,
                                pointed_gables: bool,
                                corridor_side: str,  # "+X" for Nangying, "-X" for Yingxue
                                lod: int = 0):
    """
    Build XMUNangyingHall (pointed_gables=True, corridor='+X') OR
    XMUYingxueHall (pointed_gables=False, corridor='-X').
    Main building footprint strictly centered at (0, 0, 0), front facing -Y!
    """
    hw = W * 0.5
    hd = D * 0.5
    y_south = -hd
    y_north = +hd

    wing_w = 8.6
    center_w = W - 2.0 * wing_w
    wx_west = -hw + wing_w * 0.5
    wx_east = +hw - wing_w * 0.5
    wing_proj = 0.22  # Subtle articulation of twin end corner wings on South/North

    z_1f = 4.10
    z_2f = 8.15
    z_3f = 11.45
    z_ridge = 13.80
    gable_h = 3.35  # Apex at Z = 14.80m!

    # Recessed 3F terrace geometry (verified from 72_图纸_屋顶平面.jpg & 09_三层前廊与露台.jpg):
    # Central 3F main body sits in the North ~56% of D, leaving South ~44% as open terracotta terrace + colonnade!
    c3_roof_d = D * 0.55            # Central E-W roof covers North ~55% of building depth
    y_c3_eave = y_north - c3_roof_d  # Line of the 8-column 3F colonnade beam & central roof South eave!
    colonnade_d = 2.15               # Covered 3F verandah depth behind the 8 columns
    y_c3_wall = y_c3_eave + colonnade_d  # Recessed 3F classroom solid granite front wall
    c3_body_d = y_north - y_c3_wall
    c3_body_cy = (y_c3_wall + y_north) * 0.5

    # =========================================================================
    # LOD2 ULTRA-CLEAN SILHOUETTE (< 150 faces!)
    # =========================================================================
    if lod >= 2:
        # 1F+2F full base massing
        add_box(bm, uv_layer, 0.0, 0.0, 0.0, W, D, z_2f, "GRANITE_WALL", tile_m=10.0, skip_bot=True, top_key=None) if False else None
        add_box(bm, uv_layer, 0.0, 0.0, 0.0, W, D, z_2f, "GRANITE_WALL", tile_m=10.0, skip_bot=True)
        # Terracotta 3F terrace top cap
        add_box(bm, uv_layer, 0.0, (y_south + y_c3_eave) * 0.5, z_2f + 0.01, center_w, y_c3_eave - y_south, 0.06, "TERRACOTTA_DECK", skip_bot=True)
        # Front 3F balustrade band
        add_box(bm, uv_layer, 0.0, y_south + 0.25, z_2f, center_w, 0.45, 1.05, "GRANITE_TRIM", skip_bot=True)
        # Twin 3F corner towers
        for sx in (-1.0, 1.0):
            wcx = sx * (hw - wing_w * 0.5)
            add_box(bm, uv_layer, wcx, 0.0, z_2f, wing_w, D + wing_proj * 2.0, z_3f - z_2f, "GRANITE_WALL", tile_m=9.0, skip_bot=True, skip_top=True)
            add_stepped_gable(bm, uv_layer, wcx, y_south - wing_proj, 0.42, wing_w, z_3f, gable_h, facing="-Y", add_finials=False, lod=2)
            add_stepped_gable(bm, uv_layer, wcx, y_north + wing_proj, 0.42, wing_w, z_3f, gable_h, facing="+Y", add_finials=False, lod=2)
            # N-S wing red-tile slopes
            add_quad_outward(bm, uv_layer, (wcx - wing_w * 0.5 - 0.3, y_south, z_3f), (wcx - wing_w * 0.5 - 0.3, y_north, z_3f),
                             (wcx, y_north, z_ridge), (wcx, y_south, z_ridge), "ROOF_RED_TILE", Vector((-0.6, 0, 1)))
            add_quad_outward(bm, uv_layer, (wcx + wing_w * 0.5 + 0.3, y_north, z_3f), (wcx + wing_w * 0.5 + 0.3, y_south, z_3f),
                             (wcx, y_south, z_ridge), (wcx, y_north, z_ridge), "ROOF_RED_TILE", Vector((0.6, 0, 1)))
        # Central 3F rear block + E-W red-tile roof
        add_box(bm, uv_layer, 0.0, (y_c3_eave + y_north) * 0.5, z_2f, center_w, c3_roof_d, z_3f - z_2f, "GRANITE_WALL", tile_m=9.0, skip_bot=True, skip_top=True)
        c3_ry = (y_c3_eave + y_north) * 0.5
        add_quad_outward(bm, uv_layer, (-hw + wing_w * 0.5, y_c3_eave, z_3f), (hw - wing_w * 0.5, y_c3_eave, z_3f),
                         (hw - wing_w * 0.5, c3_ry, z_ridge), (-hw + wing_w * 0.5, c3_ry, z_ridge), "ROOF_RED_TILE", Vector((0, -0.5, 1)))
        add_quad_outward(bm, uv_layer, (hw - wing_w * 0.5, y_north, z_3f), (-hw + wing_w * 0.5, y_north, z_3f),
                         (-hw + wing_w * 0.5, c3_ry, z_ridge), (hw - wing_w * 0.5, c3_ry, z_ridge), "ROOF_RED_TILE", Vector((0, 0.5, 1)))
        # Central gable accent
        add_stepped_gable(bm, uv_layer, 0.0, y_c3_eave - 2.2, 0.40, 4.4, z_3f, 2.85, facing="-Y", add_finials=False, lod=2)
        # Linking corridor stub
        if corridor_side == "+X":
            add_linking_corridor(bm, uv_layer, +hw, +1.0, 0.0, length=3.8, width=3.4, lod=2)
        else:
            add_linking_corridor(bm, uv_layer, -hw, -1.0, 0.0, length=3.8, width=3.4, lod=2)
        return

    # =========================================================================
    # LOD0 & LOD1 FULL ARCHITECTURAL ASSEMBLY
    # =========================================================================
    # 1) Ground plinth & 1F-2F Main Rectangular Structure
    if lod == 0:
        add_box(bm, uv_layer, 0.0, 0.0, 0.0, W + 0.36, D + 0.36, 0.34, "GRANITE_TRIM", skip_bot=True)

    # Central 9-bay 1F+2F core (recessed slightly at central arched portal!)
    portal_w = 3.85
    vest_d = 2.4
    # Main central 1F+2F core behind central vestibule
    add_box(bm, uv_layer, 0.0, vest_d * 0.5, 0.0, center_w, D - vest_d, z_2f, "GRANITE_WALL", tile_m=10.0, skip_bot=True)
    # Left & right front sections of central 1F+2F flanking the central arched portal
    flank_w = (center_w - portal_w) * 0.5
    for sx in (-1.0, 1.0):
        fcx = sx * (portal_w * 0.5 + flank_w * 0.5)
        add_box(bm, uv_layer, fcx, y_south + vest_d * 0.5, 0.0, flank_w, vest_d, z_2f, "GRANITE_WALL", tile_m=10.0, skip_bot=True)

    # Central 1F Semi-Circular Arched Entrance Portal (X = 0, facing -Y!)
    add_arch_bay(
        bm, uv_layer, cx=0.0, y_front=y_south, thickness=0.95,
        bay_w=portal_w, clear_w=2.65, spring_z=2.25, top_z=4.15,
        segs=14 if lod == 0 else 6, wall_region="GRANITE_WALL", trim_region="GRANITE_TRIM",
        soffit_region="SHADED_ARCADE", add_rim=(lod == 0), add_keystone=(lod == 0), facing="-Y"
    )
    # Molded rectangular stone surround & lintel framing the central entrance portal (verified in 02 & 70!)
    if lod == 0:
        add_box(bm, uv_layer, 0.0, y_south - 0.10, 4.02, portal_w + 0.36, 0.24, 0.22, "GRANITE_TRIM")
    # Shaded entry vestibule back wall, soffit ceiling & recessed crimson double door + subtle _Win transom
    add_box(bm, uv_layer, 0.0, y_south + 0.95 + (vest_d - 0.95) * 0.5, 3.82, portal_w - 0.04, vest_d - 0.95, 0.28, "SHADED_ARCADE")
    add_box(bm, uv_layer, 0.0, y_south + vest_d - 0.08, 0.0, portal_w - 0.1, 0.14, 3.80, "SHADED_ARCADE", skip_bot=True)
    add_box(bm, uv_layer, 0.0, y_south + vest_d - 0.16, 0.0, 2.25, 0.12, 3.30, "DARK_IRON", skip_bot=True)
    add_box(bm, uv_layer, 0.0, y_south + vest_d - 0.20, 0.10, 1.98, 0.08, 2.48, "CRIMSON_SHUTTER")
    if lod == 0:
        add_box(bm, uv_layer, 0.0, y_south + vest_d - 0.21, 2.58, 2.08, 0.08, 0.08, "CRIMSON_TIMBER")
        if bm_win is not None:
            add_window_quad(bm_win, uv_win, Vector((0.0, y_south + vest_d - 0.225, 2.94)),
                            1.88, 0.54, facing="-Y", tile_idx=24)
    # Central 2F solid granite wall panel cleanly above portal arch (Z = 4.16 ~ z_2f)
    add_box(bm, uv_layer, 0.0, y_south + vest_d * 0.5, 4.16, portal_w, vest_d, z_2f - 4.16, "GRANITE_WALL", tile_m=9.0)

    # 2) Twin Corner Wings (full height 0..z_3f, projecting slightly proud by wing_proj on South & North!)
    for sx in (-1.0, 1.0):
        wcx = sx * (hw - wing_w * 0.5)
        # Main wing body up to 3F eave (skipping side doorway opening area? No, keep solid + recessed side arch proud!)
        add_box(bm, uv_layer, wcx, 0.0, 0.0, wing_w, D + wing_proj * 2.0, z_3f, "GRANITE_WALL", tile_m=10.0, skip_bot=True)
        # Subtle classical cornice molding wrapping wing at 2F/3F & eave
        if lod == 0:
            add_box(bm, uv_layer, wcx, 0.0, z_2f - 0.12, wing_w + 0.28, D + wing_proj * 2.0 + 0.28, 0.24, "GRANITE_TRIM")
            add_box(bm, uv_layer, wcx, 0.0, z_3f - 0.16, wing_w + 0.42, D + wing_proj * 2.0 + 0.42, 0.22, "GRANITE_TRIM")

        # Stepped Curved-Shoulder Minnan-Baroque Gables on BOTH South & North of each corner wing!
        add_stepped_gable(bm, uv_layer, wcx, y_south - wing_proj, 0.46, wing_w + 0.18,
                          z_3f, gable_h, facing="-Y", add_finials=True, finial_scale=1.05, lod=lod)
        add_stepped_gable(bm, uv_layer, wcx, y_north + wing_proj, 0.46, wing_w + 0.18,
                          z_3f, gable_h, facing="+Y", add_finials=True, finial_scale=1.05, lod=lod)

        # CRITICAL AUTHENTIC DIFFERENCE:
        # Nangying = Gothic Pointed-Arch 3F corner windows! Yingxue = Rectangular 3F corner windows!
        for f_dir, wy_face in (("-Y", y_south - wing_proj), ("+Y", y_north + wing_proj)):
            if pointed_gables:
                add_pointed_arch_window(bm, uv_layer, bm_win, uv_win, wcx, wy_face, 9.15,
                                        w=2.05, rect_h=1.40, arch_h=1.28, facing=f_dir,
                                        tile_idx=1 if sx < 0 else 4, lod=lod)
            else:
                add_framed_window(bm, uv_layer, bm_win, uv_win, wcx, wy_face, 9.05,
                                  w=2.15, h=2.55, facing=f_dir, shutter_ratio=0.58,
                                  add_sill=True, add_lintel=True, tile_idx=2 if sx < 0 else 6, lod=lod)

        # Corner Wing 1F & 2F Windows (2 bays wide on BOTH South & North!)
        for bi, off_x in enumerate((-wing_w * 0.24, +wing_w * 0.24)):
            wx = wcx + off_x
            # South 1F & 2F
            add_framed_window(bm, uv_layer, bm_win, uv_win, wx, y_south - wing_proj, 0.85,
                              1.85, 2.55, facing="-Y", shutter_ratio=0.60, add_sill=True, add_lintel=True,
                              tile_idx=bi, lod=lod)
            add_framed_window(bm, uv_layer, bm_win, uv_win, wx, y_south - wing_proj, 4.90,
                              1.85, 2.45, facing="-Y", shutter_ratio=0.60, add_sill=True, add_lintel=True,
                              tile_idx=bi + 3, lod=lod)
            # North 1F & 2F
            add_framed_window(bm, uv_layer, bm_win, uv_win, wx, y_north + wing_proj, 0.85,
                              1.85, 2.55, facing="+Y", shutter_ratio=0.60, add_sill=True, add_lintel=True,
                              tile_idx=bi + 6, lod=lod)
            add_framed_window(bm, uv_layer, bm_win, uv_win, wx, y_north + wing_proj, 4.90,
                              1.85, 2.45, facing="+Y", shutter_ratio=0.60, add_sill=True, add_lintel=True,
                              tile_idx=bi + 9, lod=lod)

        # Outer East & West Side Elevation Details (verified from 71_图纸_双侧立面.jpg & 04/07 photos!)
        side_x = sx * hw
        side_dir = "+X" if sx > 0 else "-X"
        # 1F: Centered semi-circular arched side doorway (framed proud of side wall)
        # Recessed dark doorway arch backing + raised granite archivolt rim!
        if lod == 0:
            # Build clean arched doorway portal inset
            add_box(bm, uv_layer, side_x + sx * 0.03, 0.0, 0.0, 0.06, 2.45, 2.15, "DARK_IRON", skip_bot=True)
            # Semi-circular arch crown backing + molded granite surround
            asegs = 12
            r_sd = 1.225
            for ai in range(asegs):
                a0 = math.pi * (ai / asegs)
                a1 = math.pi * ((ai + 1) / asegs)
                # Dark arch fan triangle
                add_tri_outward(bm, uv_layer,
                                (side_x + sx * 0.04, 0.0, 2.15),
                                (side_x + sx * 0.04, r_sd * math.cos(a0), 2.15 + r_sd * math.sin(a0)),
                                (side_x + sx * 0.04, r_sd * math.cos(a1), 2.15 + r_sd * math.sin(a1)),
                                "DARK_IRON", Vector((sx, 0, 0)))
                # Molded granite archivolt ring
                r_o = r_sd + 0.22
                add_quad_outward(bm, uv_layer,
                                 (side_x + sx * 0.09, r_sd * math.cos(a0), 2.15 + r_sd * math.sin(a0)),
                                 (side_x + sx * 0.09, r_o * math.cos(a0), 2.15 + r_o * math.sin(a0)),
                                 (side_x + sx * 0.09, r_o * math.cos(a1), 2.15 + r_o * math.sin(a1)),
                                 (side_x + sx * 0.09, r_sd * math.cos(a1), 2.15 + r_sd * math.sin(a1)),
                                 "GRANITE_TRIM", Vector((sx, 0, 0)))
            # Arch door vertical piers & keystone
            add_box(bm, uv_layer, side_x + sx * 0.06, -r_sd - 0.11, 0.0, 0.12, 0.22, 2.15, "GRANITE_TRIM", skip_bot=True)
            add_box(bm, uv_layer, side_x + sx * 0.06, +r_sd + 0.11, 0.0, 0.12, 0.22, 2.15, "GRANITE_TRIM", skip_bot=True)
            add_box(bm, uv_layer, side_x + sx * 0.10, 0.0, 2.15 + r_sd - 0.04, 0.16, 0.34, 0.38, "GRANITE_TRIM")
        else:
            add_box(bm, uv_layer, side_x + sx * 0.04, 0.0, 0.0, 0.08, 2.45, 3.25, "DARK_IRON", skip_bot=True)

        # 2F: 1 centered tall crimson window directly above the side arched doorway
        add_framed_window(bm, uv_layer, bm_win, uv_win, side_x, 0.0, 4.95, 1.95, 2.45,
                          facing=side_dir, shutter_ratio=0.55, add_sill=True, add_lintel=True,
                          tile_idx=12, lod=lod)
        # 3F: 4 evenly spaced compact square crimson windows under the side eave (71_图纸_双侧立面.jpg!)
        side_y_span = D - 3.6
        for si in range(4):
            sy_pos = -side_y_span * 0.5 + si * (side_y_span / 3.0)
            add_framed_window(bm, uv_layer, bm_win, uv_win, side_x, sy_pos, 9.20, 1.48, 1.55,
                              facing=side_dir, shutter_ratio=0.48, add_sill=True, add_lintel=False,
                              tile_idx=14 + si, lod=lod)

    # 3) Central 9-Bay Section: 1F & 2F South Windows + Continuous Cornice Belt
    bay_pitch = center_w / 9.0
    for bi in range(9):
        bx = -center_w * 0.5 + (bi + 0.5) * bay_pitch
        # 2F: all 9 bays have uniform tall crimson windows
        add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_south, 4.90,
                          1.80, 2.45, facing="-Y", shutter_ratio=0.62, add_sill=True, add_lintel=True,
                          tile_idx=(bi + 5) % 25, lod=lod)
        # 1F: 4 left + 4 right (center bi == 4 is the grand arched entrance portal!)
        if bi != 4:
            add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_south, 0.85,
                              1.80, 2.55, facing="-Y", shutter_ratio=0.62, add_sill=True, add_lintel=True,
                              tile_idx=bi % 25, lod=lod)
        else:
            # Small heritage building sign ("囊萤楼" / "映雪楼") neatly next to portal!
            if lod == 0:
                sp_faces = add_box(bm, uv_layer, bx + 2.25, y_south - 0.04, 2.35, 0.56, 0.08, 0.38, "GRANITE_TRIM")
                for f in sp_faces:
                    if f.normal.y < -0.8:
                        set_face_uv_rect(f, uv_layer, "PLAQUE_SUB")

    # Continuous projecting granite cornice molding separating 2F from 3F terrace
    add_box(bm, uv_layer, 0.0, y_south - 0.14, z_2f - 0.14, center_w + 0.2, 0.34, 0.24, "GRANITE_TRIM")

    # 4) 3F RECESSED U-SHAPED OPEN TERRACE (Terracotta Floor + Granite Balustrade + 8 Classical Columns + Central Pavilion!)
    # 4a. Warm terracotta square-tile terrace floor slab
    terrace_total_d = y_c3_wall - y_south
    add_box(bm, uv_layer, 0.0, y_south + terrace_total_d * 0.5, z_2f + 0.01,
            center_w - 0.04, terrace_total_d - 0.04, 0.07, "TERRACOTTA_DECK", tile_m=4.2, skip_bot=True)

    # 4b. Continuous South Granite Balustrade (9 bays divided by square piers, vertical stone balusters!)
    bal_y = y_south + 0.24
    bal_h = 1.08
    add_box(bm, uv_layer, 0.0, bal_y, z_2f + 0.08, center_w, 0.38, 0.16, "GRANITE_TRIM", skip_bot=True)          # Curb
    add_box(bm, uv_layer, 0.0, bal_y, z_2f + 0.08 + bal_h - 0.14, center_w, 0.42, 0.14, "GRANITE_TRIM")          # Handrail
    # 10 Balustrade square pier posts matching the 9-bay rhythm below
    for bi in range(10):
        px = -center_w * 0.5 + bi * bay_pitch
        add_box(bm, uv_layer, px, bal_y, z_2f + 0.08, 0.44, 0.44, bal_h + 0.06, "GRANITE_TRIM", skip_bot=True)
        if lod == 0 and bi < 9:
            # Crisp vertical stone balusters inside each balustrade bay (09_三层前廊与露台.jpg!)
            for sb in range(6):
                sbx = px + 0.48 + sb * ((bay_pitch - 0.96) / 5.0)
                add_box(bm, uv_layer, sbx, bal_y, z_2f + 0.24, 0.14, 0.22, bal_h - 0.30, "GRANITE_TRIM", skip_bot=True, skip_top=True)
        elif lod == 1 and bi < 9:
            # Solid recessed stone rail panel for clean LOD1
            add_box(bm, uv_layer, px + bay_pitch * 0.5, bal_y, z_2f + 0.24, bay_pitch - 0.44, 0.18, bal_h - 0.30, "GRANITE_TRIM", skip_bot=True, skip_top=True)

    # 4c. Recessed 3F Central Classroom Body (North half, Z = z_2f..z_3f)
    add_box(bm, uv_layer, 0.0, c3_body_cy, z_2f, center_w, c3_body_d, z_3f - z_2f, "GRANITE_WALL", tile_m=9.5, skip_bot=True)
    # Shaded covered 3F verandah ceiling slab + entablature beam supported by the 8 classical columns!
    beam_h = 0.58
    col_top_z = z_3f - beam_h
    add_box(bm, uv_layer, 0.0, y_c3_eave + colonnade_d * 0.5, col_top_z, center_w, colonnade_d + 0.25, beam_h, "GRANITE_TRIM")
    add_box(bm, uv_layer, 0.0, y_c3_eave + colonnade_d * 0.5, col_top_z - 0.05, center_w - 0.1, colonnade_d - 0.15, 0.06, "SHADED_ARCADE")
    # Recessed 3F classroom windows & doors behind the 3F verandah colonnade (facing South onto terrace!)
    for bi in range(9):
        bx = -center_w * 0.5 + (bi + 0.5) * bay_pitch
        if bi == 4:
            # Central 3F double terrace door
            add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_c3_wall, z_2f + 0.10,
                              2.05, 2.45, facing="-Y", shutter_ratio=0.50, add_sill=False, tile_idx=20, lod=lod)
        else:
            add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_c3_wall, z_2f + 0.72,
                              1.55, 1.65, facing="-Y", shutter_ratio=0.45, add_sill=True, tile_idx=(bi + 12) % 25, lod=lod)

    # 4d. EXACT 8 CLASSICAL WHITE GRANITE COLUMNS (3 West + 2 Central Pavilion + 3 East = 8!)
    pav_w = 4.30
    pav_proj = 2.25  # Central pavilion projects forward 2.25m into the open 3F terrace (09_三层前廊与露台.jpg!)
    y_pav_front = y_c3_eave - pav_proj

    # 3 West colonnade columns + 3 East colonnade columns evenly spaced along y_c3_eave
    wing_col_span = (center_w * 0.5) - (pav_w * 0.5)
    for sx in (-1.0, 1.0):
        for ci in range(1, 4):
            cx_col = sx * (pav_w * 0.5 + wing_col_span * (ci / 4.0))
            add_classical_column(bm, uv_layer, cx_col, y_c3_eave + 0.22, z_2f + 0.08,
                                 col_top_z - (z_2f + 0.08), radius=0.18, segs=12, lod=lod)

    # 2 Central Pavilion front columns (at X = ±(pav_w*0.5 - 0.34), Y = y_pav_front + 0.24) -> TOTAL = 8 COLUMNS!
    for sx in (-1.0, 1.0):
        add_classical_column(bm, uv_layer, sx * (pav_w * 0.5 - 0.34), y_pav_front + 0.24, z_2f + 0.08,
                             col_top_z - (z_2f + 0.08), radius=0.20, segs=12, lod=lod)

    # Central Pavilion Porch Entablature Beam, Shaded Soffit & Stepped "螢 囊" / "雪 映" Gable!
    add_box(bm, uv_layer, 0.0, y_pav_front + pav_proj * 0.5, col_top_z, pav_w + 0.16, pav_proj + 0.25, beam_h, "GRANITE_TRIM")
    add_box(bm, uv_layer, 0.0, y_pav_front + pav_proj * 0.5, col_top_z - 0.05, pav_w - 0.12, pav_proj - 0.12, 0.06, "SHADED_ARCADE")
    # Projecting classical cornice ledge directly under the "螢 囊" / "雪 映" central gable (photo 10 & 03!)
    if lod == 0:
        add_box(bm, uv_layer, 0.0, y_pav_front - 0.12, z_3f - 0.14, pav_w + 0.54, 0.42, 0.22, "GRANITE_TRIM")

    # Stepped Minnan-Baroque Central Pavilion Gable (Z = z_3f .. z_3f + 2.95m = 14.40m)
    add_stepped_gable(bm, uv_layer, 0.0, y_pav_front, 0.42, pav_w + 0.14,
                      z_3f, 2.95, facing="-Y", add_finials=True, finial_scale=0.82, lod=lod)

    # High-Res Carved Stone Tablet "螢 囊" (Nangying) or "雪 映" (Yingxue) inlaid in Central Gable!
    plaque_faces = add_box(bm, uv_layer, 0.0, y_pav_front - 0.05, z_3f + 0.36, 1.82, 0.10, 0.90, "GRANITE_TRIM")
    for f in plaque_faces:
        if f.normal.y < -0.8:
            set_face_uv_rect(f, uv_layer, "PLAQUE_MAIN")

    # 5) North (Rear) Facade Central 9 Bays & Narrow Central Stepped Gable (05_北立面与中部山花.jpg & 06_背面山花与门窗.png!)
    add_box(bm, uv_layer, 0.0, y_north + 0.12, z_3f - 0.14, center_w + 0.1, 0.28, 0.20, "GRANITE_TRIM")
    # North Central Stepped Gable (X = 0, facing +Y)
    add_stepped_gable(bm, uv_layer, 0.0, y_north + 0.12, 0.42, 4.30,
                      z_3f, 2.90, facing="+Y", add_finials=True, finial_scale=0.78, lod=lod)
    # North Central Bay special openings: 1F door, 2F pedimented French door + mini iron rail, 3F window!
    add_framed_window(bm, uv_layer, bm_win, uv_win, 0.0, y_north, 0.20, 1.75, 2.85,
                      facing="+Y", shutter_ratio=0.55, add_sill=False, tile_idx=18, lod=lod)
    add_framed_window(bm, uv_layer, bm_win, uv_win, 0.0, y_north, 4.45, 1.75, 2.80,
                      facing="+Y", shutter_ratio=0.52, add_sill=False, add_lintel=True, tile_idx=19, lod=lod)
    if lod == 0:
        # Classical triangular stone pediment above North 2F central doorway (verified in photo 05 & 06!)
        add_tri_outward(bm, uv_layer, (-1.15, y_north + 0.18, 7.42), (1.15, y_north + 0.18, 7.42),
                        (0.0, y_north + 0.18, 8.15), "GRANITE_TRIM", Vector((0, 1, 0)))
        add_box(bm, uv_layer, 0.0, y_north + 0.12, 7.36, 2.38, 0.26, 0.12, "GRANITE_TRIM")
        # Mini iron balcony guard rail at North 2F central door
        add_box(bm, uv_layer, 0.0, y_north + 0.28, 4.38, 2.05, 0.56, 0.14, "GRANITE_TRIM")
        add_box(bm, uv_layer, 0.0, y_north + 0.52, 5.25, 2.00, 0.06, 0.06, "DARK_IRON")
    # North 3F central window: Gothic pointed arch on Nangying, tall rectangular shutter on Yingxue!
    if pointed_gables:
        add_pointed_arch_window(bm, uv_layer, bm_win, uv_win, 0.0, y_north, 8.85,
                                w=1.85, rect_h=1.25, arch_h=1.10, facing="+Y", tile_idx=21, lod=lod)
    else:
        add_framed_window(bm, uv_layer, bm_win, uv_win, 0.0, y_north, 8.85,
                          1.85, 2.30, facing="+Y", shutter_ratio=0.62, add_sill=True, add_lintel=True,
                          tile_idx=21, lod=lod)

    # North flanking 4 + 4 bays: tall 1F/2F windows + compact square 3F windows!
    for bi in range(9):
        if bi == 4:
            continue
        bx = -center_w * 0.5 + (bi + 0.5) * bay_pitch
        add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_north, 0.85, 1.75, 2.55,
                          facing="+Y", shutter_ratio=0.62, add_sill=True, tile_idx=(bi + 2) % 25, lod=lod)
        add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_north, 4.90, 1.75, 2.45,
                          facing="+Y", shutter_ratio=0.62, add_sill=True, tile_idx=(bi + 7) % 25, lod=lod)
        add_framed_window(bm, uv_layer, bm_win, uv_win, bx, y_north, 9.25, 1.42, 1.48,
                          facing="+Y", shutter_ratio=0.45, add_sill=True, tile_idx=(bi + 13) % 25, lod=lod)

    # 6) CROSS-GABLE WARM ORANGE-RED TERRACOTTA WESTERN ROOF (Matches 72_图纸_屋顶平面.jpg!)
    # Helper: exact world-space planar UV projection onto ROOF_RED_TILE so tile ribs
    # ALWAYS run 100% straight perpendicular to the ridge with ZERO trapezoidal diagonal shear!
    def apply_straight_roof_uv(face, axis_along_ridge: str, u_min: float, u_span: float, v_min: float, v_span: float):
        ru0, rv0, ru1, rv1 = UV["ROOF_RED_TILE"]
        du, dv = ru1 - ru0, rv1 - rv0
        for l in face.loops:
            if axis_along_ridge == "X":
                tu = (l.vert.co.x - u_min) / max(u_span, 0.1)
                tv = (l.vert.co.z - v_min) / max(v_span, 0.1)
            else:
                tu = (l.vert.co.y - u_min) / max(u_span, 0.1)
                tv = (l.vert.co.z - v_min) / max(v_span, 0.1)
            tu = max(0.0, min(1.0, tu))
            tv = max(0.0, min(1.0, tv))
            l[uv_layer].uv = (ru0 + tu * du, rv0 + tv * dv)

    # 6a. West & East Corner Wing N-S Double-Slope Terracotta Roofs
    eave_over = 0.36
    c3_ry = (y_c3_eave + y_north) * 0.5
    rz_span = z_ridge - (z_3f - 0.08)

    for sx in (-1.0, 1.0):
        wcx = sx * (hw - wing_w * 0.5)
        x_out = sx * (hw + eave_over)
        x_in = sx * (hw - wing_w)
        y_s_r = y_south - wing_proj + 0.20
        y_n_r = y_north + wing_proj - 0.20
        y_span_w = y_n_r - y_s_r

        # Outer full-length terracotta slope (facing -X on West wing, +X on East wing)
        f_out = add_quad_outward(
            bm, uv_layer,
            (x_out, y_s_r, z_3f - 0.08), (x_out, y_n_r, z_3f - 0.08),
            (wcx, y_n_r, z_ridge), (wcx, y_s_r, z_ridge),
            "ROOF_RED_TILE", Vector((sx * 0.6, 0.0, 1.0))
        )
        apply_straight_roof_uv(f_out, "Y", y_s_r, y_span_w, z_3f - 0.08, rz_span)

        # Inner slope split cleanly along 45-degree valley intersection (subdivided cleanly to eliminate trapezoidal shear!)
        f_in_rect = add_quad_outward(
            bm, uv_layer,
            (x_in, y_s_r, z_3f), (x_in, y_c3_eave, z_3f),
            (wcx, y_c3_eave, z_ridge), (wcx, y_s_r, z_ridge),
            "ROOF_RED_TILE", Vector((-sx * 0.6, 0.0, 1.0))
        )
        apply_straight_roof_uv(f_in_rect, "Y", y_s_r, y_span_w, z_3f - 0.08, rz_span)
        f_in_val1 = add_tri_outward(
            bm, uv_layer,
            (x_in, y_c3_eave, z_3f), (wcx, c3_ry, z_ridge), (wcx, y_c3_eave, z_ridge),
            "ROOF_RED_TILE", Vector((-sx * 0.6, 0.0, 1.0))
        )
        apply_straight_roof_uv(f_in_val1, "Y", y_s_r, y_span_w, z_3f - 0.08, rz_span)
        f_in_val2 = add_tri_outward(
            bm, uv_layer,
            (x_in, y_n_r, z_3f), (wcx, y_n_r, z_ridge), (wcx, c3_ry, z_ridge),
            "ROOF_RED_TILE", Vector((-sx * 0.6, 0.0, 1.0))
        )
        apply_straight_roof_uv(f_in_val2, "Y", y_s_r, y_span_w, z_3f - 0.08, rz_span)
        # Terracotta ridge cap along wing N-S ridge
        add_box(bm, uv_layer, wcx, 0.0, z_ridge - 0.06, 0.30, D + wing_proj * 2.0 - 0.5, 0.20, "ROOF_RED_TILE")

    # 6b. Central Main E-W Terracotta Double-Slope Roof (split into pure rectangle + 2 end valley triangles -> ZERO diagonal shear!)
    x_wl_in = -hw + wing_w
    x_el_in = +hw - wing_w
    # Split central rectangular span into West half [x_wl_in..0] and East half [0..x_el_in] for crisp high-density tile ribs!
    for xa, xb in ((x_wl_in, 0.0), (0.0, x_el_in)):
        fs = add_quad_outward(
            bm, uv_layer,
            (xa, y_c3_eave - 0.25, z_3f - 0.06), (xb, y_c3_eave - 0.25, z_3f - 0.06),
            (xb, c3_ry, z_ridge), (xa, c3_ry, z_ridge),
            "ROOF_RED_TILE", Vector((0.0, -0.55, 1.0))
        )
        apply_straight_roof_uv(fs, "X", xa, xb - xa, z_3f - 0.06, z_ridge - (z_3f - 0.06))
        fn = add_quad_outward(
            bm, uv_layer,
            (xb, y_north + 0.25, z_3f - 0.06), (xa, y_north + 0.25, z_3f - 0.06),
            (xa, c3_ry, z_ridge), (xb, c3_ry, z_ridge),
            "ROOF_RED_TILE", Vector((0.0, 0.55, 1.0))
        )
        apply_straight_roof_uv(fn, "X", xa, xb - xa, z_3f - 0.06, z_ridge - (z_3f - 0.06))
    # Valley triangles meeting West & East wing ridges cleanly!
    for sx, x_in_v, wcx_v in ((-1.0, x_wl_in, wx_west), (1.0, x_el_in, wx_east)):
        fvs = add_tri_outward(bm, uv_layer, (x_in_v, y_c3_eave - 0.25, z_3f - 0.06),
                              (wcx_v, c3_ry, z_ridge), (x_in_v, c3_ry, z_ridge),
                              "ROOF_RED_TILE", Vector((0.0, -0.55, 1.0)))
        apply_straight_roof_uv(fvs, "X", min(x_in_v, wcx_v), abs(wcx_v - x_in_v) * 2.5, z_3f - 0.06, z_ridge - (z_3f - 0.06))
        fvn = add_tri_outward(bm, uv_layer, (x_in_v, y_north + 0.25, z_3f - 0.06),
                              (x_in_v, c3_ry, z_ridge), (wcx_v, c3_ry, z_ridge),
                              "ROOF_RED_TILE", Vector((0.0, 0.55, 1.0)))
        apply_straight_roof_uv(fvn, "X", min(x_in_v, wcx_v), abs(wcx_v - x_in_v) * 2.5, z_3f - 0.06, z_ridge - (z_3f - 0.06))
    # Main E-W ridge cap
    add_box(bm, uv_layer, 0.0, c3_ry, z_ridge - 0.06, wx_east - wx_west, 0.30, 0.20, "ROOF_RED_TILE")

    # 6c. Central 3F Pavilion Cross-Gable Red-Tile Roof (projects forward to "螢 囊" / "雪 映" gable!)
    pav_hw = pav_w * 0.5 + 0.10
    pav_rz = z_ridge - 0.05
    pav_y_span = c3_ry - (y_pav_front + 0.15)
    # Split each pavilion slope cleanly into front rectangle + rear valley triangle (ZERO shear!)
    for sx in (-1.0, 1.0):
        px_e = sx * pav_hw
        fp_r = add_quad_outward(
            bm, uv_layer,
            (px_e, y_pav_front + 0.15, z_3f), (px_e, y_c3_eave, z_3f),
            (0.0, y_c3_eave, pav_rz), (0.0, y_pav_front + 0.15, pav_rz),
            "ROOF_RED_TILE", Vector((sx * 0.65, 0.0, 1.0))
        )
        apply_straight_roof_uv(fp_r, "Y", y_pav_front + 0.15, pav_y_span * 1.6, z_3f, pav_rz - z_3f)
        fp_t = add_tri_outward(
            bm, uv_layer,
            (px_e, y_c3_eave, z_3f), (0.0, c3_ry, pav_rz), (0.0, y_c3_eave, pav_rz),
            "ROOF_RED_TILE", Vector((sx * 0.65, 0.0, 1.0))
        )
        apply_straight_roof_uv(fp_t, "Y", y_pav_front + 0.15, pav_y_span * 1.6, z_3f, pav_rz - z_3f)
    # North central gable roof flare behind the North central stepped gable
    add_tri_outward(bm, uv_layer, (-2.15, y_north + 0.05, z_3f), (0.0, c3_ry, pav_rz),
                    (0.0, y_north + 0.05, pav_rz), "ROOF_RED_TILE", Vector((-0.6, 0, 1)))
    add_tri_outward(bm, uv_layer, (2.15, y_north + 0.05, z_3f), (0.0, y_north + 0.05, pav_rz),
                    (0.0, c3_ry, pav_rz), "ROOF_RED_TILE", Vector((0.6, 0, 1)))
    # Ridge cap for central cross-gable
    add_box(bm, uv_layer, 0.0, (y_pav_front + y_north) * 0.5, pav_rz - 0.05, 0.26, y_north - y_pav_front - 0.3, 0.18, "ROOF_RED_TILE")

    # 7) Low Emerald-Green-Tiled Covered Linking Corridor Stub on the Linking End!
    if corridor_side == "+X":
        add_linking_corridor(bm, uv_layer, +hw, +1.0, 0.0, length=3.8, width=3.4, lod=lod)
    else:
        add_linking_corridor(bm, uv_layer, -hw, -1.0, 0.0, length=3.8, width=3.4, lod=lod)


# =============================================================================
# BUILDER 2: TONGAN HALL & JIMEI HALL (2F EMERALD-GREEN SANCHUAN XIESHAN)
# =============================================================================
def build_tongan_jimei_mesh(bm, uv_layer, bm_win, uv_win,
                            W: float, D: float,
                            is_jimei: bool,
                            lod: int = 0):
    """
    Build XMUTonganHall (54.3m x 13.5m, "厦门大学革命史展览馆" / "同安楼") OR
    XMUJimeiHall (53.5m x 13.5m, "魯迅紀念館" / "集美楼").
    Main body strictly centered at (0, 0, 0), front South facade facing -Y!
    Matches measured drawings 70_图纸_正立面.jpg & 71_图纸_背立面.jpg bay-for-bay!
    """
    hw = W * 0.5
    hd = D * 0.5
    y_south = -hd
    y_north = +hd

    z_1f = 4.35
    z_2f_rail = 5.25
    z_2f_lintel = 7.90
    z_eave = 8.45
    ridge_h = 3.90  # Main ridge ~12.85m, upturned swallowtail horns ~14.3m!

    end_w = 6.20
    center_span = W - 2.0 * end_w
    verandah_d = 2.65
    y_inner_wall = y_south + verandah_d
    core_d = D - verandah_d
    core_cy = (y_inner_wall + y_north) * 0.5

    # =========================================================================
    # LOD2 ULTRA-CLEAN SILHOUETTE (< 120 faces!)
    # =========================================================================
    if lod >= 2:
        # Solid granite body
        add_box(bm, uv_layer, 0.0, core_cy, 0.0, W, core_d, z_eave, "GRANITE_WALL", tile_m=10.0, skip_bot=True)
        # Front verandah frame (left/right end bays + 1F shaded band + 2F spandrel + 2F shaded colonnade + upper lintel)
        for sx in (-1.0, 1.0):
            add_box(bm, uv_layer, sx * (hw - end_w * 0.5), y_south + verandah_d * 0.5, 0.0, end_w, verandah_d, z_eave, "GRANITE_WALL", tile_m=9.0, skip_bot=True)
        add_box(bm, uv_layer, 0.0, y_south + verandah_d * 0.5, 0.0, center_span, verandah_d, z_1f, "SHADED_ARCADE", skip_bot=True, skip_top=True)
        add_box(bm, uv_layer, 0.0, y_south + 0.35, z_1f, center_span, 0.70, z_2f_rail - z_1f, "GRANITE_WALL", tile_m=8.0)
        add_box(bm, uv_layer, 0.0, y_south + verandah_d * 0.5, z_2f_rail, center_span, verandah_d - 0.1, z_2f_lintel - z_2f_rail, "SHADED_ARCADE", skip_bot=True, skip_top=True)
        add_box(bm, uv_layer, 0.0, y_south + 0.35, z_2f_lintel, center_span, 0.70, z_eave - z_2f_lintel, "GRANITE_WALL", tile_m=8.0)
        # Emerald-green Sanchuan roof silhouette
        add_sanchuan_xieshan_roof(bm, uv_layer, 0.0, 0.0, z_eave - 0.03, W + 2.2, D + 2.6, ridge_h, center_step_boost=0.48, lod=2)
        # Both West & East linking corridor stubs
        add_linking_corridor(bm, uv_layer, -hw, -1.0, -1.8, length=4.0, width=3.4, lod=2)
        add_linking_corridor(bm, uv_layer, +hw, +1.0, -1.8, length=4.0, width=3.4, lod=2)
        return

    # =========================================================================
    # LOD0 & LOD1 FULL ARCHITECTURAL ASSEMBLY
    # =========================================================================
    # 1) Ground plinth curb + Main 2-Story Granite Core behind the 2.65m front verandah
    if lod == 0:
        add_box(bm, uv_layer, 0.0, 0.0, 0.0, W + 0.30, D + 0.30, 0.18, "GRANITE_TRIM", skip_bot=True)
    add_box(bm, uv_layer, 0.0, core_cy, 0.0, W, core_d, z_eave, "GRANITE_WALL", tile_m=10.0, skip_bot=True)

    # 2) Outer West & East Solid End Bays (6.2m wide each: 1F end archway + 2F tripartite crimson shutter!)
    for sx in (-1.0, 1.0):
        ecx = sx * (hw - end_w * 0.5)
        # 1F: Single semi-circular archway in each end bay (matching 1 + 9 + 1 = 11 arches in 70_图纸_正立面.jpg!)
        # Outer solid corner pier (width 2.0m) + inner archway bay (width 4.2m)
        outer_pier_w = 2.0
        end_arch_w = end_w - outer_pier_w  # 4.2m
        outer_pier_x = sx * (hw - outer_pier_w * 0.5)
        end_arch_cx = sx * (hw - outer_pier_w - end_arch_w * 0.5)

        add_box(bm, uv_layer, outer_pier_x, y_south + verandah_d * 0.5, 0.0, outer_pier_w, verandah_d, z_1f, "GRANITE_WALL", tile_m=8.0, skip_bot=True)
        add_arch_bay(
            bm, uv_layer, cx=end_arch_cx, y_front=y_south, thickness=0.78,
            bay_w=end_arch_w, clear_w=2.75, spring_z=2.45, top_z=z_1f,
            segs=14 if lod == 0 else 6, wall_region="GRANITE_WALL", trim_region="GRANITE_TRIM",
            soffit_region="SHADED_ARCADE", add_rim=(lod == 0), add_keystone=(lod == 0), facing="-Y"
        )
        # Shaded 1F ceiling behind end archway + recessed arcade doorway with subtle _Win upper transom
        add_box(bm, uv_layer, end_arch_cx, y_south + 0.78 + (verandah_d - 0.78) * 0.5, z_1f - 0.28,
                end_arch_w, verandah_d - 0.78, 0.28, "SHADED_ARCADE")
        add_box(bm, uv_layer, end_arch_cx, y_inner_wall - 0.05, 0.0, 1.80, 0.10, 3.22, "DARK_IRON", skip_bot=True)
        add_box(bm, uv_layer, end_arch_cx, y_inner_wall - 0.08, 0.0, 1.68, 0.08, 2.38, "CRIMSON_SHUTTER", skip_bot=True)
        if lod == 0:
            add_box(bm, uv_layer, end_arch_cx, y_inner_wall - 0.09, 2.38, 1.78, 0.09, 0.09, "CRIMSON_TIMBER")
            if bm_win is not None:
                add_window_quad(bm_win, uv_win, Vector((end_arch_cx, y_inner_wall - 0.105, 2.84)),
                                1.56, 0.68, facing="-Y", tile_idx=(18 if sx < 0 else 19))
        # 2F Solid End Bay wall (full verandah depth, Z = z_1f..z_eave)
        add_box(bm, uv_layer, ecx, y_south + verandah_d * 0.5, z_1f + 0.01, end_w, verandah_d, z_eave - z_1f - 0.01, "GRANITE_WALL", tile_m=8.5)

        # 2F End Bay Signature Tripartite Crimson Louvered Windows (narrow + wide center + narrow, verified in 05 & 70!)
        add_framed_window(bm, uv_layer, bm_win, uv_win, ecx - 1.72, y_south, 5.20, 0.86, 2.55,
                          facing="-Y", shutter_ratio=0.72, add_sill=True, tile_idx=1, lod=lod)
        add_framed_window(bm, uv_layer, bm_win, uv_win, ecx, y_south, 5.20, 1.85, 2.55,
                          facing="-Y", shutter_ratio=0.72, add_sill=True, tile_idx=2, lod=lod)
        add_framed_window(bm, uv_layer, bm_win, uv_win, ecx + 1.72, y_south, 5.20, 0.86, 2.55,
                          facing="-Y", shutter_ratio=0.72, add_sill=True, tile_idx=3, lod=lod)

        # Gable End Side Wall Windows (East & West ends: 3 upper crimson windows + 1F end archway under corridor!)
        end_x = sx * hw
        end_dir = "+X" if sx > 0 else "-X"
        # 2F: 3 rhythmic crimson shutter windows on gable end (02_TonganHall/05_西端斜面与连廊.jpg!)
        for wi, (wy_pos, ww_sz) in enumerate(((-3.4, 2.05), (0.3, 2.55), (3.8, 1.55))):
            add_framed_window(bm, uv_layer, bm_win, uv_win, end_x, wy_pos, 5.10, ww_sz, 2.55,
                              facing=end_dir, shutter_ratio=0.74, add_sill=True, tile_idx=10 + wi, lod=lod)
        # 1F: End side archway/door beneath green-tiled corridor + rear side window
        add_box(bm, uv_layer, end_x + sx * 0.04, -1.8, 0.0, 0.08, 2.25, 3.15, "DARK_IRON", skip_bot=True)
        add_box(bm, uv_layer, end_x + sx * 0.06, -1.8, 0.10, 0.06, 1.85, 2.85, "CRIMSON_SHUTTER")
        add_framed_window(bm, uv_layer, bm_win, uv_win, end_x, 3.4, 0.90, 1.65, 2.45,
                          facing=end_dir, shutter_ratio=0.72, add_sill=True, tile_idx=14, lod=lod)

    # 3) Central 9-Bay 1F Semi-Circular Granite Arcade (exact 9 bays -> total 11 arches!)
    num_bays = 9
    bay_pitch = center_span / num_bays
    for bi in range(num_bays):
        bx = -center_span * 0.5 + (bi + 0.5) * bay_pitch
        add_arch_bay(
            bm, uv_layer, cx=bx, y_front=y_south, thickness=0.78,
            bay_w=bay_pitch, clear_w=2.92, spring_z=2.45, top_z=z_1f,
            segs=14 if lod == 0 else 6, wall_region="GRANITE_WALL", trim_region="GRANITE_TRIM",
            soffit_region="SHADED_ARCADE", add_rim=(lod == 0), add_keystone=(lod == 0 and bi != 4), facing="-Y"
        )
        # Interior 1F back wall doors inside shaded verandah corridor + native CS2 _Win glass transoms
        # (gives gentle automatic night-only ground arcade illumination; 100% OFF in broad daylight!)
        if bi == 4:
            # Grand central entrance double crimson doors (Jimei Lu Xun Museum / Tongan Revolution History Hall!)
            add_box(bm, uv_layer, bx, y_inner_wall - 0.06, 0.0, 2.75, 0.14, 3.35, "DARK_IRON", skip_bot=True)
            add_box(bm, uv_layer, bx, y_inner_wall - 0.11, 0.10, 2.45, 0.08, 2.52, "CRIMSON_SHUTTER")
            if lod == 0:
                add_box(bm, uv_layer, bx, y_inner_wall - 0.12, 2.62, 2.55, 0.09, 0.09, "CRIMSON_TIMBER")
                if bm_win is not None:
                    add_window_quad(bm_win, uv_win, Vector((bx, y_inner_wall - 0.135, 3.00)),
                                    2.28, 0.56, facing="-Y", tile_idx=24)
        else:
            add_box(bm, uv_layer, bx, y_inner_wall - 0.05, 0.0, 1.85, 0.10, 3.22, "DARK_IRON", skip_bot=True)
            add_box(bm, uv_layer, bx, y_inner_wall - 0.08, 0.0, 1.72, 0.08, 2.38, "CRIMSON_SHUTTER", skip_bot=True)
            if lod == 0:
                add_box(bm, uv_layer, bx, y_inner_wall - 0.09, 2.38, 1.82, 0.09, 0.09, "CRIMSON_TIMBER")
                if bm_win is not None:
                    add_window_quad(bm_win, uv_win, Vector((bx, y_inner_wall - 0.105, 2.84)),
                                    1.60, 0.68, facing="-Y", tile_idx=(bi + 10) % 25)

    # Shaded 1F & 2F verandah corridor ceilings (SnowRemove=255 + warm night illumination!)
    add_box(bm, uv_layer, 0.0, y_south + 0.78 + (verandah_d - 0.78) * 0.5, z_1f - 0.24,
            center_span, verandah_d - 0.78, 0.24, "SHADED_ARCADE")
    add_box(bm, uv_layer, 0.0, y_south + 0.72 + (verandah_d - 0.72) * 0.5, z_eave - 0.48,
            center_span, verandah_d - 0.72, 0.46, "SHADED_ARCADE")

    # 4) 1F-to-2F Continuous Granite Spandrel Frieze + Iconic Historic Entrance Plaques!
    add_box(bm, uv_layer, 0.0, y_south + 0.36, z_1f + 0.01, center_span, 0.72, z_2f_rail - z_1f - 0.01, "GRANITE_WALL", tile_m=8.0)
    add_box(bm, uv_layer, 0.0, y_south + 0.36, z_2f_rail, center_span + 0.08, 0.80, 0.14, "GRANITE_TRIM")

    # PRIMARY ENTRANCE PLAQUE ("魯迅紀念館" on Jimei / "厦门大学革命史展览馆" on Tongan!)
    pl_w = 3.35 if is_jimei else 3.55
    pl_h = 0.82
    p_faces = add_box(bm, uv_layer, 0.0, y_south - 0.07, 4.30, pl_w, 0.12, pl_h, "DARK_IRON")
    for f in p_faces:
        if f.normal.y < -0.8:
            set_face_uv_rect(f, uv_layer, "PLAQUE_MAIN")
    # SECONDARY BUILDING SIGN ("集美楼" / "同安楼") cleanly mounted proud above central arch rim (ZERO clipping!)
    if lod == 0:
        s_faces = add_box(bm, uv_layer, 0.0, y_south - 0.11, 3.93, 0.62, 0.08, 0.34, "DARK_IRON")
        for f in s_faces:
            if f.normal.y < -0.8:
                set_face_uv_rect(f, uv_layer, "PLAQUE_SUB")

    # 5) 2F South Open Colonnade: 10 Square Rusticated Piers + 9 Centered Slender Round Columns!
    # Verified directly from 70_图纸_正立面.jpg, 04_革命史展览馆入口.webp, and 02_鲁迅纪念馆正面.png!
    col_z0 = z_2f_rail + 0.14
    col_h = z_2f_lintel - col_z0
    for bi in range(num_bays + 1):
        px = -center_span * 0.5 + bi * bay_pitch
        # Rusticated square granite pier (方墩)
        add_box(bm, uv_layer, px, y_south + 0.36, col_z0, 0.96, 0.72, col_h, "GRANITE_WALL", tile_m=4.8, skip_bot=True, skip_top=True)
        if bi < num_bays:
            # EXACTLY ONE centered slender classical round white column per bay!
            col_x = px + 0.5 * bay_pitch
            add_classical_column(bm, uv_layer, col_x, y_south + 0.36, col_z0, col_h, radius=0.19, segs=12, lod=lod)
            # Recessed 2F interior classroom crimson shutter window + _Win parallax glass!
            if bi != 4:
                add_framed_window(bm, uv_layer, bm_win, uv_win, col_x, y_inner_wall, 5.10,
                                  2.10, 2.50, facing="-Y", shutter_ratio=0.52, add_sill=True,
                                  tile_idx=bi, lod=lod)
            else:
                # Central 2F stairwell opening behind central column
                add_box(bm, uv_layer, col_x, y_inner_wall - 0.04, 4.95, 2.20, 0.10, 2.65, "DARK_IRON")

    # Continuous upper 2F granite entablature lintel (Z = z_2f_lintel..z_eave)
    add_box(bm, uv_layer, 0.0, y_south + 0.36, z_2f_lintel, center_span, 0.72, z_eave - z_2f_lintel, "GRANITE_WALL", tile_m=8.0)

    # Projecting Crimson Wooden Rafter Tails (朱红挑梁) under South & North eaves (verified in photo 04 & 07!)
    if lod == 0:
        num_rafters = 15
        for ri in range(num_rafters):
            rx = -hw + 1.4 + ri * ((W - 2.8) / (num_rafters - 1))
            add_box(bm, uv_layer, rx, y_south - 0.35, z_eave - 0.34, 0.20, 0.78, 0.24, "CRIMSON_TIMBER")
            add_box(bm, uv_layer, rx, y_north + 0.35, z_eave - 0.34, 0.20, 0.78, 0.24, "CRIMSON_TIMBER")

    # 6) North (Rear) Facade: 13 Rhythmic Bays + Central Pedimented 2F Balcony Door (71_图纸_背立面.jpg!)
    rear_pitch = (W - 3.6) / 12.0
    for ri in range(13):
        rx = -(W - 3.6) * 0.5 + ri * rear_pitch
        if ri == 6:
            # Central rear bay: 1F rear double door + 2F French door with wrought-iron mini-balcony & triangular pediment!
            add_framed_window(bm, uv_layer, bm_win, uv_win, rx, y_north, 0.15, 1.80, 2.85,
                              facing="+Y", shutter_ratio=0.52, add_sill=False, tile_idx=22, lod=lod)
            add_framed_window(bm, uv_layer, bm_win, uv_win, rx, y_north, 4.35, 1.80, 2.85,
                              facing="+Y", shutter_ratio=0.48, add_sill=False, add_lintel=True, tile_idx=23, lod=lod)
            if lod == 0:
                add_tri_outward(bm, uv_layer, (rx - 1.15, y_north + 0.18, 7.36), (rx + 1.15, y_north + 0.18, 7.36),
                                (rx, y_north + 0.18, 8.05), "GRANITE_TRIM", Vector((0, 1, 0)))
                add_box(bm, uv_layer, rx, y_north + 0.12, 7.30, 2.40, 0.26, 0.12, "GRANITE_TRIM")
                # Cantilevered mini-balcony slab + wrought-iron railing
                add_box(bm, uv_layer, rx, y_north + 0.34, 4.18, 2.15, 0.68, 0.16, "GRANITE_TRIM")
                add_box(bm, uv_layer, rx, y_north + 0.64, 5.08, 2.10, 0.06, 0.06, "DARK_IRON")
                for b_i in range(-3, 4):
                    add_box(bm, uv_layer, rx + b_i * 0.30, y_north + 0.64, 4.34, 0.05, 0.05, 0.74, "DARK_IRON")
        else:
            add_framed_window(bm, uv_layer, bm_win, uv_win, rx, y_north, 0.90, 1.72, 2.45,
                              facing="+Y", shutter_ratio=0.68, add_sill=True, tile_idx=(ri + 10) % 25, lod=lod)
            add_framed_window(bm, uv_layer, bm_win, uv_win, rx, y_north, 4.95, 1.72, 2.45,
                              facing="+Y", shutter_ratio=0.68, add_sill=True, tile_idx=(ri + 17) % 25, lod=lod)

    # 7) Grand Emerald-Green Glazed Sanchuan Swallowtail Xieshan Roof (三川燕尾歇山顶!)
    add_sanchuan_xieshan_roof(
        bm, uv_layer, cx=0.0, cy=0.0, z_eave=z_eave - 0.03,
        span_x=W + 2.2, span_y=D + 2.6, ridge_h=ridge_h,
        center_step_boost=0.48, lod=lod
    )

    # 8) Low Emerald-Green-Tiled Covered Linking Corridor Stubs on BOTH West (-X) & East (+X) Ends!
    add_linking_corridor(bm, uv_layer, -hw, -1.0, -1.8, length=4.0, width=3.4, lod=lod)
    add_linking_corridor(bm, uv_layer, +hw, +1.0, -1.8, length=4.0, width=3.4, lod=lod)


# =============================================================================
# NORMAL AUDIT, MATERIAL BINDING, CS2 FBX EXPORT & SETTINGS.JSON
# =============================================================================
def audit_and_finalize_mesh(bm, uv_layer, name: str, col, mat_name: str, tex_dir: str, asset_name: str):
    """Triangulate >4-gons, verify strict outward roof/UV normals & 0..1 UVs, create Blender object."""
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    bm.faces.ensure_lookup_table()
    fixed = 0
    for f in bm.faces:
        f.normal_update()
        us = [l[uv_layer].uv.x for l in f.loops]
        vs = [l[uv_layer].uv.y for l in f.loops]
        ua, va = sum(us) / len(us), sum(vs) / len(vs)
        # All roof tile faces (u > 0.50 and v > 0.25) MUST face upward (n.z > 0)
        if ua > 0.50 and va >= 0.25 and abs(f.normal.z) > 0.15 and f.normal.z < 0.0:
            f.normal_flip(); f.normal_update()
            fixed += 1

    # Verify ZERO downward-pointing tiled roof faces remain!
    bad = 0
    for f in bm.faces:
        f.normal_update()
        us = [l[uv_layer].uv.x for l in f.loops]
        vs = [l[uv_layer].uv.y for l in f.loops]
        ua, va = sum(us) / len(us), sum(vs) / len(vs)
        if ua > 0.50 and va >= 0.25 and abs(f.normal.z) > 0.15 and f.normal.z < 0.0:
            bad += 1
    assert bad == 0, f"[{name}] Found {bad} inverted roof faces!"

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    # Clamp/verify strict 0..1 UV coordinates
    uvl = mesh.uv_layers.active
    assert uvl is not None, f"[{name}] Missing UV layer!"
    for d in uvl.data:
        assert -1e-4 <= d.uv.x <= 1.0001 and -1e-4 <= d.uv.y <= 1.0001, f"[{name}] UV out of 0..1: {d.uv}"

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector((0.0, 0.0, 0.0))

    mat = create_cs2_material(mat_name, tex_dir, asset_name)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    assert len(obj.data.materials) == 1 and obj.data.materials[0].name == mat_name
    if fixed:
        print(f"  [QA] {name}: auto-corrected {fixed} roof normal(s), 0 inverted remaining")
    return obj


def create_cs2_material(mat_name: str, tex_dir: str, asset_name: str):
    mat = bpy.data.materials.new(name=mat_name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    base_p = os.path.join(tex_dir, f"{asset_name}_BaseColor.png")
    norm_p = os.path.join(tex_dir, f"{asset_name}_Normal.png")
    if os.path.isfile(base_p):
        tbc = nt.nodes.new("ShaderNodeTexImage")
        tbc.image = bpy.data.images.load(base_p, check_existing=True)
        tbc.location = (-400, 300)
        nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])
    if os.path.isfile(norm_p):
        tnm = nt.nodes.new("ShaderNodeTexImage")
        tnm.image = bpy.data.images.load(norm_p, check_existing=True)
        tnm.image.colorspace_settings.name = 'Non-Color'
        tnm.location = (-600, -100)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.78
        nmap.location = (-250, -100)
        nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.62
    return mat


def export_cs2_fbx(obj: bpy.types.Object, filepath: str):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',  # Mandatory CS2 1:1 meter rule!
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


def write_settings_json(asset_dir: str, asset_name: str):
    suffixes = ["BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal"]
    shared = {}
    for lod in ("LOD1", "LOD2"):
        for suf in suffixes:
            shared[f"{asset_name}_{lod}_{suf}.png"] = f"{asset_name}_{suf}.png"
    out_p = os.path.join(asset_dir, "settings.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump({"sharedAssets": shared}, f, indent=2, ensure_ascii=False)
        f.write("\n")


# =============================================================================
# BACKFACE-CULLED CYCLES QA RENDERER (HONEST CS2 SINGLE-SIDED CHECK!)
# =============================================================================
def enable_cs2_backface_culling(obj):
    if not obj or not obj.data or not hasattr(obj.data, "materials"):
        return
    for mat in obj.data.materials:
        if not mat or not mat.node_tree:
            continue
        nt = mat.node_tree
        if any(n.type == 'NEW_GEOMETRY' for n in nt.nodes):
            continue
        out_node = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not out_node or not out_node.inputs["Surface"].is_linked:
            continue
        orig_socket = out_node.inputs["Surface"].links[0].from_socket
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(orig_socket, mix.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])


def point_camera_at(cam_obj, target: Vector):
    direction = target - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


def render_qa_previews(built_assets: dict[str, dict]):
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    scene = bpy.context.scene

    # Enable strict CS2 single-sided backface culling on ALL built objects!
    for info in built_assets.values():
        for key in ("lod0", "lod1", "lod2"):
            enable_cs2_backface_culling(info[key])

    # Give _Win meshes dark reflective preview glass ONLY for rendering (FBX already exported with 0 materials!)
    gmat = bpy.data.materials.new("Preview_Win_Glass")
    if not gmat.node_tree:
        gmat.use_nodes = True
    gbsdf = gmat.node_tree.nodes["Principled BSDF"]
    gbsdf.inputs["Base Color"].default_value = (0.06, 0.10, 0.15, 1.0)
    gbsdf.inputs["Roughness"].default_value = 0.08
    for info in built_assets.values():
        info["win"].data.materials.append(gmat)

    # Ground plaza plane for crisp shadows
    gm = bpy.data.meshes.new("QA_Ground_M")
    gbm = bmesh.new()
    gbm.faces.new((
        gbm.verts.new((-300, -180, -0.02)), gbm.verts.new((300, -180, -0.02)),
        gbm.verts.new((300, 180, -0.02)), gbm.verts.new((-300, 180, -0.02)),
    ))
    gbm.to_mesh(gm); gbm.free()
    gobj = bpy.data.objects.new("QA_Ground", gm)
    scene.collection.objects.link(gobj)
    gnd_mat = bpy.data.materials.new("QA_Ground_Mat")
    if not gnd_mat.node_tree:
        gnd_mat.use_nodes = True
    gnd_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.47, 0.44, 1.0)
    gnd_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    gobj.data.materials.append(gnd_mat)

    # Daylight sky + warm key sunlight
    world = bpy.data.worlds.new("QA_Daylight")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.58, 0.75, 0.95, 1.0)
        bg.inputs["Strength"].default_value = 0.88

    sun_data = bpy.data.lights.new(name="Sun_Key", type='SUN')
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_obj = bpy.data.objects.new("Sun_Key", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(46), math.radians(14), math.radians(-34))

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = 'PNG'

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    def set_visibility(visible_objs: list[bpy.types.Object]):
        vis_set = set(visible_objs)
        for info in built_assets.values():
            for k in ("lod0", "win", "lod1", "lod2"):
                o = info[k]
                o.hide_render = (o not in vis_set)

    # Helper to render a single shot
    def snap(fname, loc, tgt, lens=36.0, sun_rot=None):
        if sun_rot is not None:
            sun_obj.rotation_euler = sun_rot
        cam_data.lens = lens
        cam_obj.location = Vector(loc)
        point_camera_at(cam_obj, Vector(tgt))
        out_p = os.path.join(PREVIEW_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[QA RENDER] {out_p}")

    # 1) Full 4-Building Qunxian Wing Ensemble Showcase (aligned left-to-right: Nangying, Tongan, Jimei, Yingxue!)
    # Place temporarily along X for panoramic ensemble check
    offsets = {
        "XMUNangyingHall": -108.0,
        "XMUTonganHall":    -38.0,
        "XMUJimeiHall":     +38.0,
        "XMUYingxueHall":  +108.0,
    }
    for name, info in built_assets.items():
        ox = offsets[name]
        info["lod0"].location = Vector((ox, 0.0, 0.0))
        info["win"].location = Vector((ox, 0.0, 0.0))
    set_visibility([info[k] for info in built_assets.values() for k in ("lod0", "win")])
    snap("p2a_01_ensemble_front.png", (0.0, -190.0, 36.0), (0.0, 0.0, 7.0), lens=24.0)
    # Rear ensemble (flip sun slightly from North so rear facades are well lit!)
    snap("p2a_02_ensemble_rear.png", (0.0, +190.0, 38.0), (0.0, 0.0, 7.0), lens=24.0,
         sun_rot=(math.radians(46), math.radians(-14), math.radians(146)))

    # Reset all LOD0 & _Win to origin (0,0,0) for clean individual hero & closeup shots!
    sun_obj.rotation_euler = (math.radians(46), math.radians(14), math.radians(-34))
    for info in built_assets.values():
        info["lod0"].location = Vector((0.0, 0.0, 0.0))
        info["win"].location = Vector((0.0, 0.0, 0.0))

    # 2) XMUNangyingHall Hero 3/4 Front + Closeup showing BOTH "螢 囊" Pavilion & Gothic Pointed-Arch Corner Gable!
    ny = built_assets["XMUNangyingHall"]
    set_visibility([ny["lod0"], ny["win"]])
    snap("p2a_03_nangying_front34.png", (28.0, -48.0, 15.0), (2.0, 0.0, 7.5), lens=36.0)
    snap("p2a_04_nangying_closeup_gable_plaque.png", (-8.0, -34.0, 12.2), (-10.0, -6.0, 11.4), lens=36.0)

    # 3) XMUYingxueHall Hero 3/4 Front + Closeup showing BOTH "雪 映" Pavilion & Rectangular Corner Gable Window!
    yx = built_assets["XMUYingxueHall"]
    set_visibility([yx["lod0"], yx["win"]])
    snap("p2a_05_yingxue_front34.png", (-28.0, -48.0, 15.0), (-2.0, 0.0, 7.5), lens=36.0)
    snap("p2a_06_yingxue_closeup_gable_plaque.png", (-8.0, -34.0, 12.2), (-10.0, -6.0, 11.4), lens=36.0)

    # 4) XMUTonganHall Hero 3/4 Front + Closeup of "厦门大学革命史展览馆" / "同安楼" & Sanchuan Roof!
    ta = built_assets["XMUTonganHall"]
    set_visibility([ta["lod0"], ta["win"]])
    snap("p2a_07_tongan_front34.png", (-34.0, -44.0, 14.5), (0.0, 0.0, 6.5), lens=34.0)
    snap("p2a_08_tongan_closeup_plaque_roof.png", (4.5, -22.5, 6.2), (0.0, -5.5, 6.8), lens=38.0)

    # 5) XMUJimeiHall Hero 3/4 Front + Closeup of "魯迅紀念館" / "集美楼" & Sanchuan Roof + Gable Pendant!
    jm = built_assets["XMUJimeiHall"]
    set_visibility([jm["lod0"], jm["win"]])
    snap("p2a_09_jimei_front34.png", (34.0, -44.0, 14.5), (0.0, 0.0, 6.5), lens=34.0)
    snap("p2a_10_jimei_closeup_plaque_roof.png", (-4.5, -22.5, 6.2), (0.0, -5.5, 6.8), lens=38.0)
    # Bonus East gable + emerald corridor closeup verifying crimson gable + blue-white pendant!
    snap("p2a_12_jimei_gable_corridor_closeup.png", (46.0, -14.0, 11.5), (27.0, -1.0, 8.2), lens=44.0)

    # 6) LOD0 / LOD1 / LOD2 Side-by-Side Comparison Sheet (Nangying top row, Jimei bottom row!)
    ny["lod0"].location = Vector((-62.0, +24.0, 0.0)); ny["win"].location = Vector((-62.0, +24.0, 0.0))
    ny["lod1"].location = Vector((  0.0, +24.0, 0.0))
    ny["lod2"].location = Vector((+62.0, +24.0, 0.0))
    jm["lod0"].location = Vector((-68.0, -18.0, 0.0)); jm["win"].location = Vector((-68.0, -18.0, 0.0))
    jm["lod1"].location = Vector((  0.0, -18.0, 0.0))
    jm["lod2"].location = Vector((+68.0, -18.0, 0.0))
    set_visibility([ny["lod0"], ny["win"], ny["lod1"], ny["lod2"],
                    jm["lod0"], jm["win"], jm["lod1"], jm["lod2"]])
    snap("p2a_11_lods_comparison_qa.png", (0.0, -125.0, 48.0), (0.0, 4.0, 5.0), lens=28.0)


# =============================================================================
# MASTER EXECUTION PIPELINE
# =============================================================================
def build_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'

    specs = [
        ("XMUNangyingHall", "outer", 50.4, 18.4, True,  "+X"),
        ("XMUTonganHall",   "inner", 54.3, 13.5, False, "BOTH"),
        ("XMUJimeiHall",    "inner", 53.5, 13.5, True,  "BOTH"),
        ("XMUYingxueHall",  "outer", 50.1, 17.1, False, "-X"),
    ]

    built_assets = {}
    metrics_summary = {}

    for asset_name, kind, W, D, flag, corr in specs:
        print(f"\n==================== BUILDING {asset_name} ({W}m x {D}m) ====================")
        asset_dir = os.path.join(PROJ_ROOT, asset_name)
        os.makedirs(asset_dir, exist_ok=True)
        col = bpy.data.collections.new(asset_name)
        scene.collection.children.link(col)

        # Build LOD0 + _Win
        bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
        bm_w = bmesh.new(); uv_w = bm_w.loops.layers.uv.new("UVMap")
        if kind == "outer":
            build_nangying_yingxue_mesh(bm0, uv0, bm_w, uv_w, W, D, pointed_gables=flag, corridor_side=corr, lod=0)
        else:
            build_tongan_jimei_mesh(bm0, uv0, bm_w, uv_w, W, D, is_jimei=flag, lod=0)

        obj0 = audit_and_finalize_mesh(bm0, uv0, asset_name, col, asset_name, asset_dir, asset_name)

        # Finalize _Win (STRICTLY ZERO MATERIALS!)
        ng_w = [f for f in bm_w.faces if len(f.verts) > 4]
        if ng_w:
            bmesh.ops.triangulate(bm_w, faces=ng_w)
        mesh_w = bpy.data.meshes.new(f"{asset_name}_Win_Mesh")
        bm_w.to_mesh(mesh_w); bm_w.free()
        obj_w = bpy.data.objects.new(f"{asset_name}_Win", mesh_w)
        col.objects.link(obj_w)
        obj_w.data.materials.clear()
        assert len(obj_w.data.materials) == 0, f"{asset_name}_Win MUST have 0 materials!"

        # Build LOD1
        bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
        if kind == "outer":
            build_nangying_yingxue_mesh(bm1, uv1, None, None, W, D, pointed_gables=flag, corridor_side=corr, lod=1)
        else:
            build_tongan_jimei_mesh(bm1, uv1, None, None, W, D, is_jimei=flag, lod=1)
        obj1 = audit_and_finalize_mesh(bm1, uv1, f"{asset_name}_LOD1", col, f"{asset_name}_LOD1", asset_dir, asset_name)

        # Build LOD2
        bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")
        if kind == "outer":
            build_nangying_yingxue_mesh(bm2, uv2, None, None, W, D, pointed_gables=flag, corridor_side=corr, lod=2)
        else:
            build_tongan_jimei_mesh(bm2, uv2, None, None, W, D, is_jimei=flag, lod=2)
        obj2 = audit_and_finalize_mesh(bm2, uv2, f"{asset_name}_LOD2", col, f"{asset_name}_LOD2", asset_dir, asset_name)

        # Hard CS2 budget & LOD assertions!
        v0, p0 = len(obj0.data.vertices), len(obj0.data.polygons)
        vw, pw = len(obj_w.data.vertices), len(obj_w.data.polygons)
        v1, p1 = len(obj1.data.vertices), len(obj1.data.polygons)
        v2, p2 = len(obj2.data.vertices), len(obj2.data.polygons)
        bb_min = Vector((min(v.co.x for v in obj0.data.vertices),
                         min(v.co.y for v in obj0.data.vertices),
                         min(v.co.z for v in obj0.data.vertices)))
        bb_max = Vector((max(v.co.x for v in obj0.data.vertices),
                         max(v.co.y for v in obj0.data.vertices),
                         max(v.co.z for v in obj0.data.vertices)))
        dims = bb_max - bb_min

        print(f"  [STATS] LOD0: {v0:,} verts | {p0:,} faces | bbox=({dims.x:.2f} x {dims.y:.2f} x {dims.z:.2f} m) | Z=[{bb_min.z:.2f}..{bb_max.z:.2f}]")
        print(f"  [STATS] _Win: {vw:,} verts | {pw:,} faces | mats={len(obj_w.data.materials)}")
        print(f"  [STATS] LOD1: {v1:,} verts | {p1:,} faces ({100.0 * p1 / p0:.1f}% of LOD0)")
        print(f"  [STATS] LOD2: {v2:,} verts | {p2:,} faces")

        assert v0 < 60000, f"{asset_name} LOD0 verts {v0} >= 60,000!"
        assert p1 < p0 * 0.50, f"{asset_name} LOD1 faces {p1} >= 50% of LOD0 {p0}!"
        assert p2 < 200, f"{asset_name} LOD2 faces {p2} >= 200!"

        # Export ALL 4 FBX files at exact origin (0,0,0) BEFORE preview staging!
        export_cs2_fbx(obj0, os.path.join(asset_dir, f"{asset_name}.fbx"))
        export_cs2_fbx(obj_w, os.path.join(asset_dir, f"{asset_name}_Win.fbx"))
        export_cs2_fbx(obj1, os.path.join(asset_dir, f"{asset_name}_LOD1.fbx"))
        export_cs2_fbx(obj2, os.path.join(asset_dir, f"{asset_name}_LOD2.fbx"))
        write_settings_json(asset_dir, asset_name)

        built_assets[asset_name] = {"lod0": obj0, "win": obj_w, "lod1": obj1, "lod2": obj2}
        metrics_summary[asset_name] = {
            "main_footprint": f"{W}m x {D}m",
            "full_bbox_m": [round(dims.x, 2), round(dims.y, 2), round(dims.z, 2)],
            "lod0": {"verts": v0, "faces": p0},
            "win": {"verts": vw, "faces": pw, "materials": 0},
            "lod1": {"verts": v1, "faces": p1, "ratio_pct": round(100.0 * p1 / p0, 1)},
            "lod2": {"verts": v2, "faces": p2},
        }

    # Save clean master .blend BEFORE attaching Cycles QA backface-culling preview shaders!
    os.makedirs(BLEND_DIR, exist_ok=True)
    # Offset assets neatly in the master .blend so opening in Blender GUI shows all 4 clearly
    blend_offsets = {
        "XMUNangyingHall": -108.0,
        "XMUTonganHall":    -38.0,
        "XMUJimeiHall":     +38.0,
        "XMUYingxueHall":  +108.0,
    }
    for name, info in built_assets.items():
        ox = blend_offsets[name]
        info["lod0"].location = Vector((ox, 0.0, 0.0))
        info["win"].location = Vector((ox, 0.0, 0.0))
        info["lod1"].location = Vector((ox, 45.0, 0.0))
        info["lod2"].location = Vector((ox, 85.0, 0.0))
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"\n[OK] Saved master Blender scene: {BLEND_OUT}")

    # Save metrics JSON inside previews dir for quick inspection
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    with open(os.path.join(PREVIEW_DIR, "p2a_metrics.json"), "w", encoding="utf-8") as mf:
        json.dump(metrics_summary, mf, indent=2, ensure_ascii=False)

    # Render full Cycles Backface-Culled QA preview suite!
    render_qa_previews(built_assets)
    print("\n[ALL DONE] Phase 2A Qunxian Heritage Cluster Wings build + QA renders complete!")


if __name__ == "__main__":
    build_all()
