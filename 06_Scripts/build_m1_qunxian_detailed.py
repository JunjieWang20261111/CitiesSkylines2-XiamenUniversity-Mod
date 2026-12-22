"""
Xiamen University (CS2) - M1 Detailed Qunxian Hall Builder for Blender 5.3+
===========================================================================
100% original architectural geometry calibrated directly against the 21 curated
photographs and Baidu satellite measurements (78m x 33m x 21.8m):
  - Central 3F Main Hall (22m x 22m): flush ground plaza entry, 3 recessed
    semi-circular granite arches with keystones, 4 classical pilasters, dentil
    cornice, "賢 群" plaque, circular emblem, 2F 3 double crimson shutter windows,
    3F 3 wide 4-panel shutters + 2 circular porthole windows, 5 polychrome
    hanging lotus brackets, concave lower eave + 4 dragon corner scrolls, crimson
    clerestory neck, concave upper Xieshan roof with 3-section sweeping crescent
    swallowtail ridge (三川燕尾脊) & crimson painted gable triangles (朱红山花).
  - Symmetrical East & West 2F Wings (28m x 13m each, total width = 78.0m):
    1F 6 true semi-circular arched arcade bays + recessed corridor + end bay;
    2F 5 colonnade bays (square piers alternating with 2 slender round columns)
    + outer end French balcony door with cantilevered wrought-iron mini-balcony;
    emerald-green concave Xieshan roofs with 3-section crescent swallowtail ridges.
  - North Rear 2F Flat-Roof Annex (校园规划建设馆, 15m x 11m, total depth = 33.0m):
    2-story granite annex with terracotta flat rooftop & stone parapet balustrade.
  - Separate zero-material CS2 window sub-mesh: XMUQunxianHall_Win.fbx
    (triggers native CS2 3D parallax interior rooms & automatic random night lights).

Outputs:
  1. 02_Blender_Models/M1_QunxianHall/XMUQunxianHall_Detailed.blend
  2. 04_ProjectFiles/XMUQunxianHall/XMUQunxianHall.fbx
  3. 04_ProjectFiles/XMUQunxianHall/XMUQunxianHall_Win.fbx
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

ASSET_NAME = "XMUQunxianHall"
WIN_NAME = f"{ASSET_NAME}_Win"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
BLEND_OUT = os.path.join(PROJECT_ROOT, "02_Blender_Models", "M1_QunxianHall", f"{ASSET_NAME}_Detailed.blend")
PROJ_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME)
FBX_MAIN = os.path.join(PROJ_DIR, f"{ASSET_NAME}.fbx")
FBX_WIN = os.path.join(PROJ_DIR, f"{WIN_NAME}.fbx")

# =============================================================================
# UV ATLAS REGIONS (matches generate_m1_qunxian_textures.py pixel-for-pixel)
# Format: (u0, v0, u1, v1) with small inner safety margin to prevent mip bleed
# =============================================================================
UV_REGIONS = {
    "GRANITE_WALL":    (0.006, 0.506, 0.494, 0.994),
    "ROOF_CENTER":     (0.506, 0.506, 0.994, 0.994),
    "GRANITE_TRIM":    (0.006, 0.256, 0.244, 0.494),
    "CRIMSON_TIMBER":  (0.256, 0.256, 0.369, 0.494),
    "CRIMSON_SHUTTER": (0.381, 0.256, 0.494, 0.494),
    "ROOF_WING":       (0.506, 0.256, 0.994, 0.494),
    "RIDGE_TRIM":      (0.006, 0.131, 0.244, 0.244),
    "DRAGON_SCROLL":   (0.256, 0.131, 0.494, 0.244),
    "LOTUS_LANTERN":   (0.006, 0.006, 0.244, 0.119),
    "GABLE_PENDANT":   (0.256, 0.006, 0.494, 0.119),
    "PLAQUE_QUNXIAN":  (0.506, 0.131, 0.744, 0.244),
    "MEDALLION":       (0.506, 0.006, 0.619, 0.119),
    "DARK_IRON":       (0.631, 0.006, 0.744, 0.119),
    "TERRACOTTA_ROOF": (0.756, 0.131, 0.994, 0.244),
    "SHADED_ARCADE":   (0.756, 0.006, 0.994, 0.119),
}


# =============================================================================
# BMESH + DETERMINISTIC UV HELPERS
# =============================================================================
def set_face_uv_rect(face, uv_layer, region_key, u_range=(0.0, 1.0), v_range=(0.0, 1.0), flip_u=False):
    """Map a quad/ngon cleanly into a UV atlas region using local planar projection."""
    ru0, rv0, ru1, rv1 = UV_REGIONS[region_key]
    du = ru1 - ru0
    dv = rv1 - rv0
    au0 = ru0 + u_range[0] * du
    au1 = ru0 + u_range[1] * du
    av0 = rv0 + v_range[0] * dv
    av1 = rv0 + v_range[1] * dv

    # Project vertices onto face tangent axes so textures stay upright & undistorted
    n = face.normal
    if n.length < 1e-6:
        n = Vector((0, 0, 1))
    if abs(n.z) > 0.85:
        u_axis = Vector((1, 0, 0))
        v_axis = Vector((0, 1, 0))
    else:
        u_axis = Vector((-n.y, n.x, 0)).normalized()
        v_axis = Vector((0, 0, 1))

    coords = [(loop.vert.co.dot(u_axis), loop.vert.co.dot(v_axis)) for loop in face.loops]
    us = [c[0] for c in coords]
    vs = [c[1] for c in coords]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    span_u = max(max_u - min_u, 1e-5)
    span_v = max(max_v - min_v, 1e-5)

    for loop, (cu, cv) in zip(face.loops, coords):
        tu = (cu - min_u) / span_u
        tv = (cv - min_v) / span_v
        if flip_u:
            tu = 1.0 - tu
        loop[uv_layer].uv = (au0 + tu * (au1 - au0), av0 + tv * (av1 - av0))


def set_box_uv(faces, uv_layer, region_key, tile_m=None):
    """Assign clean region UVs to box faces (optionally clamping proportional spans within the region)."""
    ru0, rv0, ru1, rv1 = UV_REGIONS[region_key]
    du, dv = ru1 - ru0, rv1 - rv0
    for f in faces:
        if tile_m is None:
            set_face_uv_rect(f, uv_layer, region_key)
        else:
            n = f.normal
            if abs(n.z) > 0.85:
                u_axis, v_axis = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                u_axis = Vector((-n.y, n.x, 0)).normalized()
                v_axis = Vector((0, 0, 1))
            coords = [(l.vert.co.dot(u_axis), l.vert.co.dot(v_axis)) for l in f.loops]
            min_u = min(c[0] for c in coords)
            max_u = max(c[0] for c in coords)
            min_v = min(c[1] for c in coords)
            max_v = max(c[1] for c in coords)
            su = min(1.0, (max_u - min_u) / tile_m)
            sv = min(1.0, (max_v - min_v) / tile_m)
            su = max(su, 0.08)
            sv = max(sv, 0.08)
            span_u = max(max_u - min_u, 1e-5)
            span_v = max(max_v - min_v, 1e-5)
            for l, (cu, cv) in zip(f.loops, coords):
                tu = (cu - min_u) / span_u * su
                tv = (cv - min_v) / span_v * sv
                l[uv_layer].uv = (ru0 + tu * du, rv0 + tv * dv)


def add_box(bm, uv_layer, cx, cy, z0, sx, sy, sz, region="GRANITE_WALL", tile_m=None):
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
        (v[0], v[3], v[2], v[1]),
        (v[4], v[5], v[6], v[7]),
        (v[0], v[1], v[5], v[4]),
        (v[1], v[2], v[6], v[5]),
        (v[2], v[3], v[7], v[6]),
        (v[3], v[0], v[4], v[7]),
    ]
    faces = [bm.faces.new(fd) for fd in fdefs]
    for f in faces:
        f.normal_update()
    set_box_uv(faces, uv_layer, region, tile_m=tile_m)
    return faces


def add_cylinder(bm, uv_layer, cx, cy, z0, radius, height, segs=12, region="GRANITE_TRIM"):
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
    faces.append(bm.faces.new(tuple(reversed(bot))))
    faces.append(bm.faces.new(tuple(top)))
    for f in faces:
        f.normal_update()
    set_box_uv(faces, uv_layer, region)
    return faces


def add_arch_bay(bm, uv_layer, cx, y_front, thickness, bay_w, clear_w, spring_z, top_z,
                 segs=14, wall_region="GRANITE_WALL", trim_region="GRANITE_TRIM",
                 soffit_region="SHADED_ARCADE", add_keystone=True):
    """
    Create a true solid granite wall bay pierced by a smooth semi-circular arch
    from Z=0 up to spring_z + clear_w/2, continuing solid up to top_z.
    Faces South (-Y) at y_front and extends to y_front + thickness.
    """
    r = clear_w * 0.5
    half_bw = bay_w * 0.5
    pier_w = half_bw - r
    y0 = y_front
    y1 = y_front + thickness

    # Left & right vertical pier blocks from Z=0 to spring_z
    if pier_w > 0.02:
        add_box(bm, uv_layer, cx - r - pier_w * 0.5, y0 + thickness * 0.5, 0.0, pier_w, thickness, spring_z, wall_region, tile_m=9.0)
        add_box(bm, uv_layer, cx + r + pier_w * 0.5, y0 + thickness * 0.5, 0.0, pier_w, thickness, spring_z, wall_region, tile_m=9.0)

    # Spandrel wall above spring_z with curved semi-circular arch cutout
    angles = [math.pi * (1.0 - i / segs) for i in range(segs + 1)]  # pi (left) -> 0 (right)
    arch_f = [bm.verts.new((cx + r * math.cos(a), y0, spring_z + r * math.sin(a))) for a in angles]
    arch_b = [bm.verts.new((cx + r * math.cos(a), y1, spring_z + r * math.sin(a))) for a in angles]

    # Outer rectangular spandrel perimeter points projected per segment
    outer_f = []
    outer_b = []
    for i, a in enumerate(angles):
        t = i / segs
        if t <= 0.18:
            ox = cx - half_bw
            oz = spring_z + (t / 0.18) * (top_z - spring_z)
        elif t >= 0.82:
            ox = cx + half_bw
            oz = spring_z + ((1.0 - t) / 0.18) * (top_z - spring_z)
        else:
            u = (t - 0.18) / 0.64
            ox = (cx - half_bw) + u * bay_w
            oz = top_z
        outer_f.append(bm.verts.new((ox, y0, oz)))
        outer_b.append(bm.verts.new((ox, y1, oz)))

    spandrel_faces = []
    soffit_faces = []
    for i in range(segs):
        # Front spandrel quad — strictly wound to face South (-Y outward)!
        f1 = bm.faces.new((arch_f[i + 1], outer_f[i + 1], outer_f[i], arch_f[i]))
        # Back spandrel quad — strictly wound to face North (+Y outward)!
        f2 = bm.faces.new((arch_b[i], outer_b[i], outer_b[i + 1], arch_b[i + 1]))
        # Outer top/side edge cap — strictly wound outward!
        f3 = bm.faces.new((outer_f[i + 1], outer_b[i + 1], outer_b[i], outer_f[i]))
        # Curved arch underside soffit — strictly wound pointing inward/down into arch opening!
        f4 = bm.faces.new((arch_f[i], arch_f[i + 1], arch_b[i + 1], arch_b[i]))
        f4.smooth = True
        spandrel_faces.extend([f1, f2, f3])
        soffit_faces.append(f4)

    for f in spandrel_faces:
        f.normal_update()
    for f in soffit_faces:
        f.normal_update()
    set_box_uv(spandrel_faces, uv_layer, wall_region, tile_m=9.0)
    set_box_uv(soffit_faces, uv_layer, soffit_region)

    # Raised molded granite archivolt rim around the front of the arch
    rim_r0 = r - 0.02
    rim_r1 = r + 0.22
    rim_y0 = y0 - 0.12
    rim_y1 = y0 + 0.04
    r_in_f = [bm.verts.new((cx + rim_r0 * math.cos(a), rim_y0, spring_z + rim_r0 * math.sin(a))) for a in angles]
    r_out_f = [bm.verts.new((cx + rim_r1 * math.cos(a), rim_y0, spring_z + rim_r1 * math.sin(a))) for a in angles]
    r_in_b = [bm.verts.new((cx + rim_r0 * math.cos(a), rim_y1, spring_z + rim_r0 * math.sin(a))) for a in angles]
    r_out_b = [bm.verts.new((cx + rim_r1 * math.cos(a), rim_y1, spring_z + rim_r1 * math.sin(a))) for a in angles]
    rim_faces = []
    for i in range(segs):
        rim_faces.append(bm.faces.new((r_in_f[i + 1], r_out_f[i + 1], r_out_f[i], r_in_f[i])))
        rim_faces.append(bm.faces.new((r_out_f[i + 1], r_out_b[i + 1], r_out_b[i], r_out_f[i])))
        rim_faces.append(bm.faces.new((r_in_b[i + 1], r_in_f[i + 1], r_in_f[i], r_in_b[i])))
    for f in rim_faces:
        f.normal_update()
    set_box_uv(rim_faces, uv_layer, trim_region)

    # Carved classical keystone at crown of arch
    if add_keystone:
        add_box(bm, uv_layer, cx, y0 - 0.14, spring_z + r - 0.10, 0.34, 0.28, 0.44, trim_region)


def add_window_quad(bm_win, uv_win, center: Vector, width: float, height: float, facing: str = "-Y",
                    tile_idx: int = 0):
    """
    Add a single outward-facing window glass quad into the _Win sub-mesh.
    Maps UV into a 5x5 cell inside [0..1] (25 room variations supported by CS2 _Win shader).
    """
    hw, hh = width * 0.5, height * 0.5
    cx, cy, cz = center.x, center.y, center.z
    if facing == "-Y":   # South
        pts = [(cx - hw, cy, cz - hh), (cx + hw, cy, cz - hh), (cx + hw, cy, cz + hh), (cx - hw, cy, cz + hh)]
    elif facing == "+Y":  # North
        pts = [(cx + hw, cy, cz - hh), (cx - hw, cy, cz - hh), (cx - hw, cy, cz + hh), (cx + hw, cy, cz + hh)]
    elif facing == "+X":  # East
        pts = [(cx, cy - hw, cz - hh), (cx, cy + hw, cz - hh), (cx, cy + hw, cz + hh), (cx, cy - hw, cz + hh)]
    else:                 # West (-X)
        pts = [(cx, cy + hw, cz - hh), (cx, cy - hw, cz - hh), (cx, cy - hw, cz + hh), (cx, cy + hw, cz + hh)]

    verts = [bm_win.verts.new(p) for p in pts]
    face = bm_win.faces.new(verts)
    col = tile_idx % 5
    row = (tile_idx // 5) % 5
    u0, u1 = col * 0.2 + 0.005, (col + 1) * 0.2 - 0.005
    v0, v1 = row * 0.2 + 0.005, (row + 1) * 0.2 - 0.005
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for loop, uv in zip(face.loops, uvs):
        loop[uv_win].uv = uv
    return face


def add_framed_window(bm, uv_layer, bm_win, uv_win, cx, cy, z0, w, h, facing="-Y",
                      shutter_ratio=0.68, add_sill=True, tile_idx=0):
    """
    Build a crisp Qunxian-style crimson wooden louvered window proud of the solid wall
    (zero coplanar z-fighting!), with stone sill, outer timber frame, lower crimson
    louvered shutter panels, and upper glass transom quad in _Win.
    """
    depth = 0.16
    dir_map = {"-Y": (0, -1), "+Y": (0, 1), "+X": (1, 0), "-X": (-1, 0)}
    dx, dy = dir_map[facing]

    # Helper: ld > 0 moves OUTWARD from wall face along exterior normal (prevents wall occlusion!)
    def place_local(lu, ld, lz0, sw, sd, sh, reg):
        if facing in ("-Y", "+Y"):
            px = cx + (lu if facing == "-Y" else -lu)
            py = cy + dy * ld
            add_box(bm, uv_layer, px, py, lz0, sw, sd, sh, reg)
        else:
            px = cx + dx * ld
            py = cy + (lu if facing == "+X" else -lu)
            add_box(bm, uv_layer, px, py, lz0, sd, sw, sh, reg)

    # Outer crimson frame (proud of wall face, non-overlapping corners!)
    ft = 0.11
    place_local(-w * 0.5 + ft * 0.5, 0.06, z0, ft, depth, h, "CRIMSON_TIMBER")
    place_local(w * 0.5 - ft * 0.5, 0.06, z0, ft, depth, h, "CRIMSON_TIMBER")
    place_local(0.0, 0.06, z0 + h - ft, w - ft * 2.02, depth, ft, "CRIMSON_TIMBER")
    place_local(0.0, 0.06, z0, w - ft * 2.02, depth, ft, "CRIMSON_TIMBER")
    # Center vertical mullion (+ 2 extra quarter mullions for wide 3F shutters)
    place_local(0.0, 0.075, z0 + ft, 0.09, depth * 0.85, h - ft * 2.02, "CRIMSON_TIMBER")
    if w > 2.8:
        place_local(-w * 0.25, 0.075, z0 + ft, 0.07, depth * 0.80, h - ft * 2.02, "CRIMSON_TIMBER")
        place_local( w * 0.25, 0.075, z0 + ft, 0.07, depth * 0.80, h - ft * 2.02, "CRIMSON_TIMBER")
    # Transom horizontal bar
    shutter_h = h * shutter_ratio
    place_local(0.0, 0.08, z0 + shutter_h, w - ft * 2.02, depth * 0.85, 0.10, "CRIMSON_TIMBER")

    # Lower crimson louvered shutter backing (cleanly proud of granite wall at ld=+0.03m!)
    place_local(0.0, 0.035, z0 + ft * 0.5, w - ft * 1.5, 0.05, shutter_h - ft * 0.5, "CRIMSON_SHUTTER")
    # Dark interior backing behind upper glass transom so Blender preview & angles look crisp
    glass_h = h - shutter_h - ft * 1.1
    if glass_h > 0.15:
        place_local(0.0, 0.025, z0 + shutter_h + 0.06, w - ft * 1.6, 0.03, glass_h, "DARK_IRON")
        glass_cz = z0 + shutter_h + 0.06 + glass_h * 0.5
        if facing in ("-Y", "+Y"):
            gpos = Vector((cx, cy + dy * 0.055, glass_cz))
        else:
            gpos = Vector((cx + dx * 0.055, cy, glass_cz))
        add_window_quad(bm_win, uv_win, gpos, w - ft * 1.9, glass_h, facing=facing, tile_idx=tile_idx)

    # Projecting molded granite sill
    if add_sill:
        place_local(0.0, 0.14, z0 - 0.14, w + 0.28, 0.30, 0.15, "GRANITE_TRIM")


def add_round_window(bm, uv_layer, bm_win, uv_win, cx, cy, cz, radius=0.72, facing="-Y", segs=18, tile_idx=3):
    """Build the iconic 3F circular granite-framed porthole window (圆窗) seen on Qunxian Hall."""
    dy = -1.0 if facing == "-Y" else 1.0
    r_in = radius
    r_out = radius + 0.20
    angles = [2.0 * math.pi * i / segs for i in range(segs)]
    y_f = cy + dy * 0.12
    y_b = cy - dy * 0.16

    vin_f = [bm.verts.new((cx + r_in * math.cos(a), y_f, cz + r_in * math.sin(a))) for a in angles]
    vout_f = [bm.verts.new((cx + r_out * math.cos(a), y_f, cz + r_out * math.sin(a))) for a in angles]
    vin_b = [bm.verts.new((cx + r_in * math.cos(a), y_b, cz + r_in * math.sin(a))) for a in angles]
    vout_b = [bm.verts.new((cx + r_out * math.cos(a), y_b, cz + r_out * math.sin(a))) for a in angles]

    ring_faces = []
    for i in range(segs):
        j = (i + 1) % segs
        if facing == "-Y":
            ring_faces.append(bm.faces.new((vin_f[i], vout_f[i], vout_f[j], vin_f[j])))
            ring_faces.append(bm.faces.new((vout_f[i], vout_b[i], vout_b[j], vout_f[j])))
            ring_faces.append(bm.faces.new((vin_b[i], vin_f[i], vin_f[j], vin_b[j])))
        else:
            ring_faces.append(bm.faces.new((vin_f[j], vout_f[j], vout_f[i], vin_f[i])))
            ring_faces.append(bm.faces.new((vout_f[j], vout_b[j], vout_b[i], vout_f[i])))
            ring_faces.append(bm.faces.new((vin_b[j], vin_f[j], vin_f[i], vin_b[i])))
    for f in ring_faces:
        f.normal_update()
    set_box_uv(ring_faces, uv_layer, "GRANITE_TRIM")

    # Crimson cross muntins inside circle
    add_box(bm, uv_layer, cx, cy, cz - 0.04, r_in * 1.9, 0.14, 0.08, "CRIMSON_TIMBER")
    add_box(bm, uv_layer, cx, cy, cz - r_in * 0.95, 0.08, 0.14, r_in * 1.9, "CRIMSON_TIMBER")

    # Circular glass disc inside _Win
    wverts = [bm_win.verts.new((cx + (r_in - 0.03) * math.cos(a), cy + dy * 0.03, cz + (r_in - 0.03) * math.sin(a)))
              for a in (angles if facing == "-Y" else reversed(angles))]
    wf = bm_win.faces.new(wverts)
    col, row = tile_idx % 5, (tile_idx // 5) % 5
    uc, vc = col * 0.2 + 0.1, row * 0.2 + 0.1
    for loop, a in zip(wf.loops, angles):
        loop[uv_win].uv = (uc + 0.09 * math.cos(a), vc + 0.09 * math.sin(a))


# =============================================================================
# MINNAN CONCAVE XIESHAN ROOF + THREE-SECTION SWALLOWTAIL RIDGE (三川燕尾脊)
# =============================================================================
def add_sanchuan_xieshan_roof(bm, uv_layer, cx, cy, z_eave, span_x, span_y, ridge_h,
                              roof_region="ROOF_CENTER", add_gables=True, add_scrolls=True,
                              center_step_boost=0.55):
    """
    Construct a faithful Minnan Jiageng Xieshan (hip-and-gable) curved roof with:
      - Concave curved roof slopes (反宇举折) flowing cleanly down to overhanging eaves
      - Three-Section Crescent Swallowtail Ridge (三川脊): 3 curved saddle bays
        with 4 soaring swallowtail tips and blue-white ceramic ridge trim
      - Crimson wooden gable triangles (朱红山花) with blue-white painted pendants (悬鱼)
      - Optional polychrome dragon corner scroll ornaments (戗脊卷)
    """
    ru0, rv0, ru1, rv1 = UV_REGIONS[roof_region]
    hx = span_x * 0.5
    hy = span_y * 0.5
    gable_hx = hx * 0.78  # Upper gable-ridge half-width (leaves hip skirts at East/West ends)

    nx = 18  # Smooth longitudinal grid along X (3 bays x 6 subdivisions each)
    ny = 6   # Smooth concave slope profile from ridge (0) to eave (1)

    def ridge_z_profile(t_x: float) -> float:
        """
        t_x in [-1, +1] across the three-section ridge (三川脊):
          Left bay:   [-1.0, -0.36]
          Center bay: [-0.36, +0.36] (raised by center_step_boost)
          Right bay:  [+0.36, +1.0]
        Each bay dips into a graceful concave crescent with sharp upturned tips!
        """
        if t_x < -0.36:
            u = (t_x + 1.0) / 0.64  # [0..1]
            dip = 4.0 * (u - 0.5) ** 2  # 1 at ends, 0 at middle
            return z_eave + ridge_h - 0.35 + dip * 1.15
        elif t_x > 0.36:
            u = (t_x - 0.36) / 0.64
            dip = 4.0 * (u - 0.5) ** 2
            return z_eave + ridge_h - 0.35 + dip * 1.15
        else:
            u = (t_x + 0.36) / 0.72
            dip = 4.0 * (u - 0.5) ** 2
            return z_eave + ridge_h + center_step_boost - 0.25 + dip * 1.10

    def eave_lift(t_x: float) -> float:
        """Gentle upward sweep at outer left/right eave corners (飞檐起翘)."""
        return 0.55 * (abs(t_x) ** 3)

    # Build South (-Y) and North (+Y) concave tiled roof slopes
    for side in (-1.0, 1.0):
        grid = []
        for ix in range(nx + 1):
            tx = -1.0 + 2.0 * (ix / nx)
            rx = cx + tx * gable_hx
            ex = cx + tx * hx
            rz = ridge_z_profile(tx)
            ez = z_eave + eave_lift(tx)

            col_verts = []
            for iy in range(ny + 1):
                s = iy / ny  # 0 at ridge, 1 at eave
                px = rx + (ex - rx) * s
                py = cy + side * (s * hy)
                # Concave catenary sag (反宇曲线): steeper near ridge, flatter/sweeping at eave
                z_lin = rz * (1.0 - s) + ez * s
                sag = -0.22 * ridge_h * math.sin(s * math.pi)
                pz = z_lin + sag
                col_verts.append(bm.verts.new((px, py, pz)))
            grid.append(col_verts)

        # Stitch roof faces + map UVs so tiles run strictly from ridge (v=rv1) down to eave (v=rv0)!
        for ix in range(nx):
            for iy in range(ny):
                v00 = grid[ix][iy]
                v10 = grid[ix + 1][iy]
                v11 = grid[ix + 1][iy + 1]
                v01 = grid[ix][iy + 1]
                if side < 0:
                    f = bm.faces.new((v01, v11, v10, v00))
                else:
                    f = bm.faces.new((v00, v10, v11, v01))
                f.normal_update()
                # Direct parametric UV mapping for crisp flowing ceramic tile rows!
                u_a = ru0 + (ix / nx) * (ru1 - ru0)
                u_b = ru0 + ((ix + 1) / nx) * (ru1 - ru0)
                v_a = rv1 - (iy / ny) * (rv1 - rv0)
                v_b = rv1 - ((iy + 1) / ny) * (rv1 - rv0)
                if side < 0:
                    uvs = [(u_a, v_b), (u_b, v_b), (u_b, v_a), (u_a, v_a)]
                else:
                    uvs = [(u_a, v_a), (u_b, v_a), (u_b, v_b), (u_a, v_b)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv

        # Eave thickness crimson fascia board + shaded soffit underside along front/back edge
        for ix in range(nx):
            e0 = grid[ix][ny]
            e1 = grid[ix + 1][ny]
            b0 = bm.verts.new((e0.co.x, e0.co.y, e0.co.z - 0.34))
            b1 = bm.verts.new((e1.co.x, e1.co.y, e1.co.z - 0.34))
            # Inner soffit line tucked back under eave
            in_y = cy + side * (hy * 0.72)
            s0 = bm.verts.new((e0.co.x, in_y, z_eave - 0.25))
            s1 = bm.verts.new((e1.co.x, in_y, z_eave - 0.25))
            if side < 0:
                ff = bm.faces.new((b0, b1, e1, e0))
                sf = bm.faces.new((s0, s1, b1, b0))
            else:
                ff = bm.faces.new((e0, e1, b1, b0))
                sf = bm.faces.new((b0, b1, s1, s0))
            ff.normal_update(); sf.normal_update()
            set_face_uv_rect(ff, uv_layer, "CRIMSON_TIMBER")
            set_face_uv_rect(sf, uv_layer, "SHADED_ARCADE")

    # Build East (+X) & West (-X) Crimson Gable Triangles (朱红山花) + Lower Hip Skirts!
    if add_gables:
        for side_x in (-1.0, 1.0):
            gx_top = cx + side_x * gable_hx
            gx_eave = cx + side_x * hx
            rz_end = ridge_z_profile(side_x)
            # Midpoint hip-transition height (classic Xieshan half-gable top, hip skirt bottom)
            hip_s = 0.56
            hip_y = hy * hip_s
            hip_z = rz_end * (1.0 - hip_s) + (z_eave + 0.55) * hip_s - 0.22 * ridge_h * math.sin(hip_s * math.pi)
            hip_x = gx_top + (gx_eave - gx_top) * hip_s

            # Crimson Gable Triangle (山花)
            vt = bm.verts.new((gx_top, cy, rz_end))
            vs = bm.verts.new((hip_x, cy - hip_y, hip_z))
            vn = bm.verts.new((hip_x, cy + hip_y, hip_z))
            gf = bm.faces.new((vt, vs, vn) if side_x > 0 else (vt, vn, vs))
            gf.normal_update()
            set_face_uv_rect(gf, uv_layer, "CRIMSON_TIMBER")

            # Ornamental painted blue-white gable pendant (悬鱼) tucked flush inside gable apex (never pokes above roof!)
            pend_top_z = rz_end - 0.22
            pend_bot_z = hip_z + (rz_end - hip_z) * 0.42
            pend_half_y = hip_y * 0.34
            px_out = gx_top + side_x * 0.08
            # Triangular pendant shield lying cleanly along gable plane
            pv_t = bm.verts.new((px_out, cy, pend_top_z))
            pv_s = bm.verts.new((px_out + side_x * 0.06, cy - pend_half_y, pend_bot_z))
            pv_n = bm.verts.new((px_out + side_x * 0.06, cy + pend_half_y, pend_bot_z))
            pf = bm.faces.new((pv_t, pv_s, pv_n) if side_x > 0 else (pv_t, pv_n, pv_s))
            pf.normal_update()
            set_face_uv_rect(pf, uv_layer, "GABLE_PENDANT")

            # Lower East/West Tiled Hip Skirt sloping from gable base down to side eave
            es_v = bm.verts.new((gx_eave, cy - hy, z_eave + 0.55))
            en_v = bm.verts.new((gx_eave, cy + hy, z_eave + 0.55))
            hs_v = bm.verts.new((hip_x, cy - hip_y, hip_z))
            hn_v = bm.verts.new((hip_x, cy + hip_y, hip_z))
            hf = bm.faces.new((hs_v, es_v, en_v, hn_v) if side_x > 0 else (hn_v, en_v, es_v, hs_v))
            hf.normal_update()
            set_face_uv_rect(hf, uv_layer, roof_region)

            # Side eave fascia & underside
            eb_s = bm.verts.new((gx_eave, cy - hy, z_eave + 0.22))
            eb_n = bm.verts.new((gx_eave, cy + hy, z_eave + 0.22))
            ff_side = bm.faces.new((eb_s, eb_n, en_v, es_v) if side_x > 0 else (es_v, en_v, eb_n, eb_s))
            ff_side.normal_update()
            set_face_uv_rect(ff_side, uv_layer, "CRIMSON_TIMBER")

    # Build Raised Blue-and-White Three-Section Swallowtail Main Ridge (三川燕尾主脊)
    ridge_w = 0.44
    ridge_bar_h = 0.68
    for ix in range(nx):
        tx0 = -1.0 + 2.0 * (ix / nx)
        tx1 = -1.0 + 2.0 * ((ix + 1) / nx)
        x0 = cx + tx0 * gable_hx
        x1 = cx + tx1 * gable_hx
        z0 = ridge_z_profile(tx0)
        z1 = ridge_z_profile(tx1)
        # Tapered crest bar following the crescent curve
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

    # 4 Sweeping Tapered Swallowtail Horn Tips (燕尾翘尖) curving organically out of the 4 crest points!
    def add_curved_fin(base_x, base_y, base_z, dir_x, dir_y, length, height, half_t, region):
        steps_f = 4
        rings_f = []
        for k in range(steps_f + 1):
            t = k / steps_f
            px = base_x + dir_x * (length * t)
            py = base_y + dir_y * (length * t)
            pz = base_z + height * (t ** 1.45)  # Graceful upward crescent sweep
            w_cur = half_t * (1.0 - 0.82 * t)
            h_cur = (0.34 * (1.0 - 0.85 * t))
            # Perpendicular normal in XY plane
            dlen = max(math.hypot(dir_x, dir_y), 1e-5)
            nx_p, ny_p = -dir_y / dlen, dir_x / dlen
            rings_f.append([
                bm.verts.new((px - nx_p * w_cur, py - ny_p * w_cur, pz - h_cur)),
                bm.verts.new((px + nx_p * w_cur, py + ny_p * w_cur, pz - h_cur)),
                bm.verts.new((px + nx_p * w_cur, py + ny_p * w_cur, pz + h_cur)),
                bm.verts.new((px - nx_p * w_cur, py - ny_p * w_cur, pz + h_cur)),
            ])
        fin_faces = []
        for k in range(steps_f):
            r0, r1 = rings_f[k], rings_f[k + 1]
            for i in range(4):
                j = (i + 1) % 4
                f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                f.normal_update()
                fin_faces.append(f)
        cap_end = bm.faces.new(tuple(rings_f[-1]))
        cap_end.normal_update()
        fin_faces.append(cap_end)
        set_box_uv(fin_faces, uv_layer, region)

    horn_xs = [-1.0, -0.36, 0.36, 1.0]
    for h_tx in horn_xs:
        hx_pos = cx + h_tx * gable_hx
        hz_pos = ridge_z_profile(h_tx) + ridge_bar_h * 0.72
        out_dir = -1.0 if h_tx < 0 else 1.0
        add_curved_fin(hx_pos, cy, hz_pos, out_dir, 0.0, length=0.72, height=1.18, half_t=0.14, region="RIDGE_TRIM")

    # 4 Sweeping Organic Corner Dragon Scrolls (屋檐戗脊卷) seamlessly rooted into roof corners!
    if add_scrolls:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                corner_x = cx + sx * (hx - 0.15)
                corner_y = cy + sy * (hy - 0.15)
                corner_z = z_eave + 0.56
                add_curved_fin(corner_x, corner_y, corner_z, sx * 0.75, sy * 0.66,
                               length=0.95, height=1.05, half_t=0.18, region="DRAGON_SCROLL")


def add_lower_eave_skirt(bm, uv_layer, cx, cy, z_eave, inner_w, inner_d, outer_w, outer_d, skirt_h,
                         roof_region="ROOF_CENTER"):
    """Build the wide concave overhanging lower eave (重檐下檐 / 腰檐) encircling the central pavilion."""
    ru0, rv0, ru1, rv1 = UV_REGIONS[roof_region]
    steps = 5
    rings = []
    for k in range(steps + 1):
        s = k / steps  # 0 inner top -> 1 outer eave
        hw = (inner_w * 0.5) * (1 - s) + (outer_w * 0.5) * s
        hd = (inner_d * 0.5) * (1 - s) + (outer_d * 0.5) * s
        z_lin = (z_eave + skirt_h) * (1 - s) + z_eave * s
        sag = -0.22 * skirt_h * math.sin(s * math.pi)
        corner_lift = 0.52 * (s ** 2.2)
        # 8 perimeter points per ring (4 corners + 4 midpoints so corners lift gracefully!)
        pts = [
            (cx - hw, cy - hd, z_lin + sag + corner_lift),
            (cx,      cy - hd, z_lin + sag),
            (cx + hw, cy - hd, z_lin + sag + corner_lift),
            (cx + hw, cy,      z_lin + sag),
            (cx + hw, cy + hd, z_lin + sag + corner_lift),
            (cx,      cy + hd, z_lin + sag),
            (cx - hw, cy + hd, z_lin + sag + corner_lift),
            (cx - hw, cy,      z_lin + sag),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for k in range(steps):
        v_top = rv1 - (k / steps) * (rv1 - rv0)
        v_bot = rv1 - ((k + 1) / steps) * (rv1 - rv0)
        for i in range(8):
            j = (i + 1) % 8
            f = bm.faces.new((rings[k + 1][i], rings[k + 1][j], rings[k][j], rings[k][i]))
            f.normal_update()
            u_a = ru0 + (0.0 if (i % 2 == 0) else 0.5) * (ru1 - ru0)
            u_b = ru0 + (0.5 if (i % 2 == 0) else 1.0) * (ru1 - ru0)
            for loop, uv in zip(f.loops, [(u_a, v_bot), (u_b, v_bot), (u_b, v_top), (u_a, v_top)]):
                loop[uv_layer].uv = uv

    # Crimson eave fascia & snow-free shaded underside
    outer = rings[-1]
    fascia_bot = [bm.verts.new((v.co.x, v.co.y, v.co.z - 0.32)) for v in outer]
    inner_bot = [bm.verts.new((v.co.x, v.co.y, z_eave - 0.15)) for v in rings[0]]
    for i in range(8):
        j = (i + 1) % 8
        ff = bm.faces.new((fascia_bot[i], fascia_bot[j], outer[j], outer[i]))
        sf = bm.faces.new((inner_bot[i], inner_bot[j], fascia_bot[j], fascia_bot[i]))
        ff.normal_update(); sf.normal_update()
        set_face_uv_rect(ff, uv_layer, "CRIMSON_TIMBER")
        set_face_uv_rect(sf, uv_layer, "SHADED_ARCADE")

    # 4 Iconic Polychrome Corner Dragon Scrolls (屋檐戗脊卷, photo 09/13) rooted cleanly on lower eave corners!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bx_c = cx + sx * (outer_w * 0.5 - 0.18)
            by_c = cy + sy * (outer_d * 0.5 - 0.18)
            bz_c = z_eave + 0.50
            steps_d = 4
            drings = []
            dlen = math.hypot(sx, sy)
            nx_p, ny_p = -sy / dlen, sx / dlen
            for k in range(steps_d + 1):
                t = k / steps_d
                px = bx_c + sx * 0.90 * t
                py = by_c + sy * 0.90 * t
                pz = bz_c + 1.25 * (t ** 1.45)
                wt = 0.20 * (1.0 - 0.78 * t)
                ht = 0.34 * (1.0 - 0.80 * t)
                drings.append([
                    bm.verts.new((px - nx_p * wt, py - ny_p * wt, pz - ht)),
                    bm.verts.new((px + nx_p * wt, py + ny_p * wt, pz - ht)),
                    bm.verts.new((px + nx_p * wt, py + ny_p * wt, pz + ht)),
                    bm.verts.new((px - nx_p * wt, py - ny_p * wt, pz + ht)),
                ])
            dfaces = []
            for k in range(steps_d):
                r0, r1 = drings[k], drings[k + 1]
                for i in range(4):
                    j = (i + 1) % 4
                    f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                    f.normal_update()
                    dfaces.append(f)
            fc = bm.faces.new(tuple(drings[-1])); fc.normal_update(); dfaces.append(fc)
            set_box_uv(dfaces, uv_layer, "DRAGON_SCROLL")


# =============================================================================
# MASTER ARCHITECTURAL ASSEMBLY: QUNXIAN HALL (EXACT 78m x 33m x 21.8m)
# =============================================================================
def build_qunxian_detailed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'

    col_guides = bpy.data.collections.new("00_CS2_Guides")
    col_main = bpy.data.collections.new("01_Main_Asset")
    scene.collection.children.link(col_guides)
    scene.collection.children.link(col_main)

    # --- Build Reference Guides (12x12 Lot Grid, South Road, M2 Gate Slot, 1.8m Human) ---
    build_reference_guides(col_guides)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    bm_win = bmesh.new()
    uv_win = bm_win.loops.layers.uv.new("UVMap")

    # =========================================================================
    # A. CENTRAL 3F MAIN PAVILION (22.0m x 22.0m, Y in [+3.0, +25.0], Z in [0, 21.8])
    # =========================================================================
    c_w, c_d = 22.0, 22.0
    c_y0 = 3.0            # Front South facade line (exact 23.0m north of statue at Y=-20.0!)
    c_y1 = c_y0 + c_d     # +25.0m
    c_cy = (c_y0 + c_y1) * 0.5  # +14.0m

    # 1) Ground threshold plinth trim (subtle 0.16m grounding strip flush with plaza)
    add_box(bm, uv_layer, 0.0, c_cy, 0.0, c_w + 0.3, c_d + 0.3, 0.16, "GRANITE_TRIM")

    # 2) Rear & Side Core Massing of Central Pavilion (behind the 3.4m front arcade vestibule)
    vestibule_d = 3.4
    core_y0 = c_y0 + vestibule_d  # +6.4m
    core_d = c_y1 - core_y0       # 18.6m
    core_cy = (core_y0 + c_y1) * 0.5
    add_box(bm, uv_layer, 0.0, core_cy, 0.0, c_w, core_d, 13.4, "GRANITE_WALL", tile_m=10.0)

    # 3) Front 1F Shaded Entry Vestibule Ceiling & Back Wall (tucked strictly BEHIND front arch wall c_y0+1.25!)
    vest_inner_d = vestibule_d - 1.26
    add_box(bm, uv_layer, 0.0, c_y0 + 1.26 + vest_inner_d * 0.5, 4.55, 13.1, vest_inner_d, 0.32, "SHADED_ARCADE")
    add_box(bm, uv_layer, 0.0, core_y0 - 0.08, 0.0, 13.1, 0.14, 4.54, "SHADED_ARCADE")
    # 3 Recessed Crimson Double Entry Doors inside vestibule
    for bx in (-4.4, 0.0, 4.4):
        add_box(bm, uv_layer, bx, core_y0 - 0.16, 0.0, 2.3, 0.14, 3.4, "DARK_IRON")
        add_box(bm, uv_layer, bx, core_y0 - 0.19, 0.15, 2.0, 0.10, 3.05, "CRIMSON_SHUTTER")

    # 4) Front 1F Solid Side Flanking Granite Piers (X in [-11,-6.6] and [+6.6,+11])
    for sx in (-1.0, 1.0):
        add_box(bm, uv_layer, sx * 8.8, c_y0 + vestibule_d * 0.5, 0.0, 4.4, vestibule_d, 13.4, "GRANITE_WALL", tile_m=9.5)

    # 5) Front 1F Three Grand Semi-Circular Arched Portals (X = -4.4, 0.0, +4.4, span 4.4m each)
    for bx in (-4.4, 0.0, 4.4):
        add_arch_bay(
            bm, uv_layer, cx=bx, y_front=c_y0, thickness=1.25,
            bay_w=4.4, clear_w=2.85, spring_z=3.05, top_z=4.95,
            segs=16, wall_region="GRANITE_WALL", trim_region="GRANITE_TRIM",
            soffit_region="SHADED_ARCADE", add_keystone=True
        )

    # 6) Front 2F & 3F Central Wall Panel (ONE single non-overlapping solid block above the 3 arches!)
    # Starts at Z=4.96 (0.01m above arch spandrel top 4.95) and spans exact vestibule depth to core_y0!
    add_box(bm, uv_layer, 0.0, c_y0 + vestibule_d * 0.5, 4.96, 13.18, vestibule_d, 8.44, "GRANITE_WALL", tile_m=9.5)

    # 7) 4 Tall Classical Pilasters (通贯一二层方壁柱) framing the 3 central bays
    for px in (-6.6, -2.2, 2.2, 6.6):
        add_box(bm, uv_layer, px, c_y0 - 0.16, 0.0, 0.92, 0.34, 8.35, "GRANITE_TRIM")
        add_box(bm, uv_layer, px, c_y0 - 0.22, 0.0, 1.12, 0.44, 0.65, "GRANITE_TRIM")      # Base
        add_box(bm, uv_layer, px, c_y0 - 0.22, 8.05, 1.14, 0.46, 0.38, "GRANITE_TRIM")     # Capital

    # 8) Classical Entablature & Dentil Cornice (齿饰檐口) between 2F & 3F
    add_box(bm, uv_layer, 0.0, c_y0 - 0.24, 8.35, 14.8, 0.52, 0.72, "GRANITE_TRIM")        # Frieze band
    add_box(bm, uv_layer, 0.0, c_y0 - 0.38, 9.07, 15.6, 0.78, 0.36, "GRANITE_TRIM")        # Projecting cornice
    # Dentil blocks along underside of cornice
    for ix in range(-18, 19):
        add_box(bm, uv_layer, ix * 0.40, c_y0 - 0.34, 8.95, 0.18, 0.22, 0.14, "GRANITE_TRIM")
    # Horizontal stringcourse belt extending across outer 3F piers
    add_box(bm, uv_layer, 0.0, c_y0 - 0.12, 9.12, c_w + 0.3, 0.26, 0.24, "GRANITE_TRIM")

    # 9) "賢 群" Stone Plaque (centered in frieze above 2F) + Circular Emblem Medallion above center arch!
    plaque_faces = add_box(bm, uv_layer, 0.0, c_y0 - 0.50, 8.43, 1.65, 0.10, 0.56, "GRANITE_TRIM")
    # Override South-facing front face (-Y) of plaque box with crisp "賢 群" texture
    for f in plaque_faces:
        if f.normal.y < -0.8:
            set_face_uv_rect(f, uv_layer, "PLAQUE_QUNXIAN")

    med_faces = add_box(bm, uv_layer, 0.0, c_y0 - 0.12, 4.78, 0.68, 0.16, 0.68, "GRANITE_TRIM")
    for f in med_faces:
        if f.normal.y < -0.8:
            set_face_uv_rect(f, uv_layer, "MEDALLION")

    # 10) 2F South Facade: 3 Tall Crimson Louvered Double Windows + _Win glass
    for idx, bx in enumerate((-4.4, 0.0, 4.4)):
        add_framed_window(bm, uv_layer, bm_win, uv_win, bx, c_y0, 5.45, 2.05, 2.55,
                          facing="-Y", shutter_ratio=0.72, add_sill=True, tile_idx=idx)

    # 11) 3F South Facade: 3 Wide 4-Panel Crimson Louvered Windows + 2 Iconic Circular Windows (圆窗)
    for idx, bx in enumerate((-4.4, 0.0, 4.4)):
        add_framed_window(bm, uv_layer, bm_win, uv_win, bx, c_y0, 9.85, 3.65, 2.35,
                          facing="-Y", shutter_ratio=0.76, add_sill=False, tile_idx=5 + idx)
    for idx, sx in enumerate((-1.0, 1.0)):
        add_round_window(bm, uv_layer, bm_win, uv_win, sx * 8.95, c_y0, 11.15, radius=0.68,
                         facing="-Y", segs=18, tile_idx=10 + idx)

    # 12) 5 Polychrome Hanging Lotus Lantern Brackets (屋檐宫灯垂花 / 吊筒, photo 05/09) under front eave!
    for lx in (-9.6, -4.8, 0.0, 4.8, 9.6):
        add_cylinder(bm, uv_layer, lx, c_y0 - 0.45, 12.25, 0.28, 0.95, segs=10, region="LOTUS_LANTERN")
        add_box(bm, uv_layer, lx, c_y0 - 0.25, 12.65, 0.22, 0.55, 0.45, "CRIMSON_TIMBER")

    # 13) Central 3F Upper Side Windows (East/West faces above 2F wing roofs, Z = 10.0 ~ 12.4)
    for sx, face_dir in ((-1.0, "-X"), (1.0, "+X")):
        wx = sx * (c_w * 0.5)
        for j, wy in enumerate((c_y0 + 4.5, c_y0 + 11.0, c_y0 + 17.5)):
            add_framed_window(bm, uv_layer, bm_win, uv_win, wx, wy, 9.95, 2.2, 2.15,
                              facing=face_dir, shutter_ratio=0.72, add_sill=True, tile_idx=12 + j)

    # 14) Central Double-Eave Lower Roof Skirt (腰檐, Z = 13.3 ~ 14.9m)
    add_lower_eave_skirt(
        bm, uv_layer, cx=0.0, cy=c_cy, z_eave=13.25,
        inner_w=c_w - 2.4, inner_d=c_d - 2.4,
        outer_w=c_w + 3.6, outer_d=c_d + 3.4,
        skirt_h=1.75, roof_region="ROOF_CENTER"
    )

    # 15) Recessed Crimson Clerestory Neck (腰檐朱红高窗带, Z = 14.8 ~ 16.4m)
    clere_w, clere_d = c_w - 3.0, c_d - 3.2
    add_box(bm, uv_layer, 0.0, c_cy, 14.8, clere_w, clere_d, 1.75, "CRIMSON_TIMBER")
    # Continuous row of clerestory transom windows around South & North neck faces
    for side_dir, y_cl in (("-Y", c_cy - clere_d * 0.5 - 0.03), ("+Y", c_cy + clere_d * 0.5 + 0.03)):
        for k in range(5):
            kx = -7.0 + k * 3.5
            add_window_quad(bm_win, uv_win, Vector((kx, y_cl, 15.65)), 2.75, 0.72, facing=side_dir, tile_idx=15 + k)

    # 16) Upper Grand Xieshan Roof with Three-Section Swallowtail Ridge (三川燕尾脊重檐歇山顶!)
    add_sanchuan_xieshan_roof(
        bm, uv_layer, cx=0.0, cy=c_cy, z_eave=16.35,
        span_x=clere_w + 3.2, span_y=clere_d + 3.2,
        ridge_h=4.35, roof_region="ROOF_CENTER",
        add_gables=True, add_scrolls=True, center_step_boost=0.55
    )

    # =========================================================================
    # B. SYMMETRICAL WEST & EAST 2F WINGS (28.0m x 13.0m each -> Total Width 78.0m!)
    # =========================================================================
    wing_w = 28.0
    wing_d = 13.0
    w_y0 = 5.0          # Recessed 2.0m behind central facade (matching satellite 16 & photo 04!)
    w_y1 = w_y0 + wing_d  # +18.0m
    w_cy = (w_y0 + w_y1) * 0.5
    corridor_d = 2.6

    for side in (-1.0, 1.0):
        # Inner edge touches central pavilion at X = side * 11.0; outer edge at X = side * 39.0
        x_inner = side * (c_w * 0.5)            # ±11.0
        x_outer = side * (c_w * 0.5 + wing_w)   # ±39.0
        w_cx = (x_inner + x_outer) * 0.5        # ±25.0

        # End solid bay is outer 4.0m (X from ±35 to ±39); inner 24.0m is the 6-arch / 5-colonnade verandah!
        end_w = 4.0
        arcade_span = wing_w - end_w  # 24.0m
        end_cx = x_outer - side * (end_w * 0.5)         # ±37.0
        arc_start = x_inner                             # ±11.0
        arc_end = x_outer - side * end_w                # ±35.0
        arc_cx = (arc_start + arc_end) * 0.5            # ±23.0

        # 1) Main Wing Core Body behind the 2.6m shaded verandah (Z = 0 to 8.8m)
        core_wy0 = w_y0 + corridor_d
        core_wd = w_y1 - core_wy0  # 10.4m
        add_box(bm, uv_layer, arc_cx, (core_wy0 + w_y1) * 0.5, 0.0, arcade_span, core_wd, 8.8, "GRANITE_WALL", tile_m=10.0)

        # 2) Outer 4.0m Solid End Bay (full 13.0m depth, Z = 0 to 8.8m)
        add_box(bm, uv_layer, end_cx, w_cy, 0.0, end_w, wing_d, 8.8, "GRANITE_WALL", tile_m=9.5)
        # End Bay 1F recessed window/door
        add_framed_window(bm, uv_layer, bm_win, uv_win, end_cx, w_y0, 0.45, 1.55, 3.05,
                          facing="-Y", shutter_ratio=0.75, add_sill=False, tile_idx=1)
        # End Bay 2F tall crimson French door + cantilevered wrought-iron mini-balcony (photo 04!)
        add_framed_window(bm, uv_layer, bm_win, uv_win, end_cx, w_y0, 4.65, 1.70, 3.15,
                          facing="-Y", shutter_ratio=0.68, add_sill=False, tile_idx=2)
        # Cantilevered stone balcony slab + iron railing
        add_box(bm, uv_layer, end_cx, w_y0 - 0.45, 4.42, 2.35, 0.90, 0.22, "GRANITE_TRIM")
        add_box(bm, uv_layer, end_cx, w_y0 - 0.86, 5.45, 2.30, 0.07, 0.08, "DARK_IRON")  # Front handrail
        add_box(bm, uv_layer, end_cx - 1.12, w_y0 - 0.45, 5.45, 0.07, 0.86, 0.08, "DARK_IRON")
        add_box(bm, uv_layer, end_cx + 1.12, w_y0 - 0.45, 5.45, 0.07, 0.86, 0.08, "DARK_IRON")
        for bi in range(-4, 5):
            add_box(bm, uv_layer, end_cx + bi * 0.26, w_y0 - 0.86, 4.64, 0.05, 0.05, 0.82, "DARK_IRON")

        # 3) Wing 1F: 6 True Semi-Circular Granite Arches (24.0m / 6 = 4.0m pitch, matching photo 04!)
        num_arches = 6
        arch_pitch = arcade_span / num_arches  # 4.0m
        for ai in range(num_arches):
            ax = min(arc_start, arc_end) + (ai + 0.5) * arch_pitch
            add_arch_bay(
                bm, uv_layer, cx=ax, y_front=w_y0, thickness=0.72,
                bay_w=arch_pitch, clear_w=2.70, spring_z=2.65, top_z=4.40,
                segs=14, wall_region="GRANITE_WALL", trim_region="GRANITE_TRIM",
                soffit_region="SHADED_ARCADE", add_keystone=True
            )
            # Recessed crimson corridor door on interior back wall
            add_box(bm, uv_layer, ax, core_wy0 - 0.06, 0.0, 1.65, 0.12, 3.15, "CRIMSON_SHUTTER")

        # Shaded 1F corridor ceiling / 2F verandah floor slab + 2F corridor ceiling (snow-free + warm night glow!)
        add_box(bm, uv_layer, arc_cx, w_y0 + 0.72 + (corridor_d - 0.72) * 0.5, 4.18, arcade_span, corridor_d - 0.72, 0.24, "SHADED_ARCADE")
        add_box(bm, uv_layer, arc_cx, w_y0 + 0.72 + (corridor_d - 0.72) * 0.5, 8.28, arcade_span, corridor_d - 0.72, 0.52, "SHADED_ARCADE")
        # Front 2F continuous granite parapet band & entablature lintel (starts cleanly at Z=4.41 above 1F arch top 4.40!)
        add_box(bm, uv_layer, arc_cx, w_y0 + 0.34, 4.41, arcade_span, 0.68, 0.85, "GRANITE_WALL", tile_m=8.0)
        add_box(bm, uv_layer, arc_cx, w_y0 + 0.34, 5.26, arcade_span + 0.1, 0.76, 0.14, "GRANITE_TRIM")  # Rail cap
        add_box(bm, uv_layer, arc_cx, w_y0 + 0.34, 8.12, arcade_span, 0.68, 0.68, "GRANITE_WALL", tile_m=8.0)
        add_box(bm, uv_layer, arc_cx, w_y0 - 0.04, 8.65, arcade_span + 0.2, 0.22, 0.18, "GRANITE_TRIM")

        # 4) Wing 2F: 5 Wide Colonnade Bays — EXACT "Square Pier + 2 Slender Round Columns" rhythm!
        num_2f_bays = 5
        bay2_w = arcade_span / num_2f_bays  # 4.8m
        for bi in range(num_2f_bays + 1):
            px = min(arc_start, arc_end) + bi * bay2_w
            # Rusticated square granite pier (方墩)
            add_box(bm, uv_layer, px, w_y0 + 0.34, 5.34, 0.68, 0.68, 2.78, "GRANITE_WALL", tile_m=4.5)
            if bi < num_2f_bays:
                # 2 slender classical round columns inside each bay (双细圆柱, photo 01/04/07!)
                for frac in (0.35, 0.65):
                    col_x = px + frac * bay2_w
                    add_box(bm, uv_layer, col_x, w_y0 + 0.34, 5.34, 0.42, 0.42, 0.16, "GRANITE_TRIM")  # Plinth base
                    add_cylinder(bm, uv_layer, col_x, w_y0 + 0.34, 5.50, 0.16, 2.46, segs=12, region="GRANITE_TRIM")
                    add_box(bm, uv_layer, col_x, w_y0 + 0.34, 7.96, 0.44, 0.44, 0.16, "GRANITE_TRIM")  # Capital
                # Recessed interior 2F classroom window on corridor back wall + _Win
                win_x = px + 0.5 * bay2_w
                add_framed_window(bm, uv_layer, bm_win, uv_win, win_x, core_wy0, 5.15, 2.15, 2.45,
                                  facing="-Y", shutter_ratio=0.55, add_sill=True, tile_idx=bi + (0 if side < 0 else 5))

        # 5) Wing North (Rear) Facade Windows (1F & 2F rhythmic granite openings)
        for bi in range(6):
            rx = min(x_inner, x_outer) + 2.6 + bi * 4.55
            add_framed_window(bm, uv_layer, bm_win, uv_win, rx, w_y1, 1.05, 1.75, 2.35,
                              facing="+Y", shutter_ratio=0.65, add_sill=True, tile_idx=bi + 10)
            add_framed_window(bm, uv_layer, bm_win, uv_win, rx, w_y1, 5.25, 1.75, 2.35,
                              facing="+Y", shutter_ratio=0.65, add_sill=True, tile_idx=bi + 16)

        # 6) Wing Outer Gable End Wall Windows (West/East end at X = ±39.0)
        end_dir = "-X" if side < 0 else "+X"
        for wy in (w_cy - 2.8, w_cy + 2.8):
            add_framed_window(bm, uv_layer, bm_win, uv_win, x_outer, wy, 1.05, 1.65, 2.35,
                              facing=end_dir, shutter_ratio=0.68, add_sill=True, tile_idx=4)
            add_framed_window(bm, uv_layer, bm_win, uv_win, x_outer, wy, 5.25, 1.65, 2.35,
                              facing=end_dir, shutter_ratio=0.68, add_sill=True, tile_idx=8)

        # 7) Wing Sweeping Emerald-Green Xieshan Roof with Three-Section Swallowtail Ridge (三川脊)!
        add_sanchuan_xieshan_roof(
            bm, uv_layer, cx=w_cx, cy=w_cy, z_eave=8.78,
            span_x=wing_w + 1.4, span_y=wing_d + 2.2,
            ridge_h=3.65, roof_region="ROOF_WING",
            add_gables=True, add_scrolls=True, center_step_boost=0.32
        )

    # =========================================================================
    # C. NORTH REAR 2F FLAT-ROOF ANNEX (校园规划建设馆, 15.0m x 11.0m, Y in [+25, +36])
    # Faithfully modeled from drone photo 14 & satellite photos 16/17/21!
    # =========================================================================
    ann_w, ann_d = 15.0, 11.0
    ann_y0 = c_y1           # +25.0m
    ann_y1 = ann_y0 + ann_d # +36.0m (total central depth = 36 - 3 = 33.0m EXACT!)
    ann_cy = (ann_y0 + ann_y1) * 0.5
    ann_deck_z = 8.65
    parapet_h = 0.95

    # Main 2-story granite body up to flat roof deck
    add_box(bm, uv_layer, 0.0, ann_cy, 0.0, ann_w, ann_d, ann_deck_z, "GRANITE_WALL", tile_m=9.5)
    # Recessed Terracotta Flat Roof Deck Surface (cleanly ABOVE granite top, zero z-fighting, photo 14/16!)
    pw = 0.42
    add_box(bm, uv_layer, 0.0, ann_cy - pw * 0.5, ann_deck_z + 0.02, ann_w - pw * 2.1, ann_d - pw * 1.1, 0.08, "TERRACOTTA_ROOF", tile_m=3.5)

    # Continuous Stone Parapet Balustrade Wall around North, East & West rooftop edges (non-overlapping corner joints!)
    add_box(bm, uv_layer, 0.0, ann_y1 - pw * 0.5, ann_deck_z + 0.01, ann_w, pw, parapet_h, "GRANITE_WALL", tile_m=6.0)
    side_parapet_d = ann_d - pw
    side_parapet_cy = ann_y0 + side_parapet_d * 0.5
    add_box(bm, uv_layer, -ann_w * 0.5 + pw * 0.5, side_parapet_cy, ann_deck_z + 0.01, pw, side_parapet_d, parapet_h, "GRANITE_WALL", tile_m=6.0)
    add_box(bm, uv_layer,  ann_w * 0.5 - pw * 0.5, side_parapet_cy, ann_deck_z + 0.01, pw, side_parapet_d, parapet_h, "GRANITE_WALL", tile_m=6.0)
    # Stone coping cap + cornice ledge around annex top (non-overlapping corners!)
    cap_z = ann_deck_z + parapet_h + 0.015
    add_box(bm, uv_layer, 0.0, ann_y1 - pw * 0.5, cap_z, ann_w + 0.24, pw + 0.16, 0.14, "GRANITE_TRIM")
    add_box(bm, uv_layer, -ann_w * 0.5 + pw * 0.5, side_parapet_cy - 0.08, cap_z, pw + 0.16, side_parapet_d - 0.16, 0.14, "GRANITE_TRIM")
    add_box(bm, uv_layer,  ann_w * 0.5 - pw * 0.5, side_parapet_cy - 0.08, cap_z, pw + 0.16, side_parapet_d - 0.16, 0.14, "GRANITE_TRIM")
    add_box(bm, uv_layer, 0.0, ann_cy, ann_deck_z - 0.18, ann_w + 0.35, ann_d + 0.35, 0.20, "GRANITE_TRIM")

    # Annex Regular Tall Windows (North rear face + East/West side faces, photo 14!)
    for idx, ax in enumerate((-4.6, -1.55, 1.55, 4.6)):
        add_framed_window(bm, uv_layer, bm_win, uv_win, ax, ann_y1, 1.0, 1.85, 2.55,
                          facing="+Y", shutter_ratio=0.60, add_sill=True, tile_idx=idx)
        add_framed_window(bm, uv_layer, bm_win, uv_win, ax, ann_y1, 5.1, 1.85, 2.55,
                          facing="+Y", shutter_ratio=0.60, add_sill=True, tile_idx=idx + 4)
    for sx, fdir in ((-1.0, "-X"), (1.0, "+X")):
        for idx, ay in enumerate((ann_y0 + 3.2, ann_y0 + 7.8)):
            add_framed_window(bm, uv_layer, bm_win, uv_win, sx * ann_w * 0.5, ay, 1.0, 2.1, 2.55,
                              facing=fdir, shutter_ratio=0.60, add_sill=True, tile_idx=idx + 8)
            add_framed_window(bm, uv_layer, bm_win, uv_win, sx * ann_w * 0.5, ay, 5.1, 2.1, 2.55,
                              facing=fdir, shutter_ratio=0.60, add_sill=True, tile_idx=idx + 12)

    # =========================================================================
    # FINALIZE MESHES, TRIANGULATE N-GONS, AND ENFORCE STRICT OUTWARD NORMALS!
    # =========================================================================
    # CRITICAL CS2 FIX: Do NOT blindly call recalc_face_normals() on open single-sided
    # roof/gable sheets — Blender's heuristic flipped all 218 South wing roof faces
    # upside-down (n.z < 0), making them invisible via CS2 single-sided backface culling!
    # Instead, our closed solids already have exact outward winding, and we explicitly
    # enforce strict outward normals on every roof slope, gable, soffit & fascia face!
    ngons_main = [f for f in bm.faces if len(f.verts) > 4]
    if ngons_main:
        bmesh.ops.triangulate(bm, faces=ngons_main)

    bm.faces.ensure_lookup_table()
    flipped_fixed = 0
    for f in bm.faces:
        f.normal_update()
        us = [l[uv_layer].uv.x for l in f.loops]
        vs = [l[uv_layer].uv.y for l in f.loops]
        u_avg = sum(us) / len(us)
        v_avg = sum(vs) / len(vs)
        c = f.calc_center_median()
        n = f.normal

        # 1) ALL tiled roof surfaces (ROOF_CENTER: u>0.5, v>0.5; ROOF_WING: u>0.5, 0.25<=v<=0.5)
        #    MUST point UPWARD (+Z)!
        if u_avg > 0.50 and v_avg >= 0.25:
            if n.z < 0.0:
                f.normal_flip()
                f.normal_update()
                flipped_fixed += 1

        # 2) Gable pendant triangles (GABLE_PENDANT: u in [0.25,0.50], v < 0.125) MUST face outward X
        elif 0.25 <= u_avg <= 0.50 and v_avg < 0.125:
            if abs(c.x) > 1.0 and (n.x * c.x) < 0.0:
                f.normal_flip()
                f.normal_update()
                flipped_fixed += 1

        # 3) Upper eave underside soffits (Z > 8.2, SHADED_ARCADE: u>0.75, v<0.125) facing vertically
        #    should point DOWNWARD (-Z) so looking up from ground shows clean eave underside
        elif u_avg > 0.75 and v_avg < 0.125 and c.z > 8.2 and abs(n.z) > 0.7:
            if n.z > 0.0:
                f.normal_flip()
                f.normal_update()
                flipped_fixed += 1

    # Hard verification assertion: ZERO upward roof faces may ever point downward!
    bad_roofs = []
    for f in bm.faces:
        f.normal_update()
        us = [l[uv_layer].uv.x for l in f.loops]
        vs = [l[uv_layer].uv.y for l in f.loops]
        u_avg, v_avg = sum(us) / len(us), sum(vs) / len(vs)
        if u_avg > 0.50 and v_avg >= 0.25 and f.normal.z <= 0.0:
            bad_roofs.append((f.calc_center_median(), f.normal.copy()))
    assert len(bad_roofs) == 0, f"Found {len(bad_roofs)} inverted roof faces after fix!"
    print(f"[QA] Normal audit PASSED: 0 inverted roof faces (explicitly corrected {flipped_fixed} faces)")

    mesh_main = bpy.data.meshes.new(ASSET_NAME + "_Mesh")
    bm.to_mesh(mesh_main)
    bm.free()

    obj_main = bpy.data.objects.new(ASSET_NAME, mesh_main)
    col_main.objects.link(obj_main)
    obj_main.location = Vector((0.0, 0.0, 0.0))

    # Build real PBR Shader Material linked to our 2048x2048 PNG textures (so Blender renders look authentic!)
    mat = create_cs2_preview_material(ASSET_NAME, PROJ_DIR)
    obj_main.data.materials.append(mat)

    # Finalize _Win Sub-Mesh (ZERO materials assigned per CS2 spec!)
    ngons_win = [f for f in bm_win.faces if len(f.verts) > 4]
    if ngons_win:
        bmesh.ops.triangulate(bm_win, faces=ngons_win)
    mesh_win = bpy.data.meshes.new(WIN_NAME + "_Mesh")
    bm_win.to_mesh(mesh_win)
    bm_win.free()
    obj_win = bpy.data.objects.new(WIN_NAME, mesh_win)
    col_main.objects.link(obj_win)
    obj_win.location = Vector((0.0, 0.0, 0.0))
    # Ensure ZERO materials on _Win!
    obj_win.data.materials.clear()

    # Apply transforms cleanly
    for o in (obj_main, obj_win):
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Save .blend and export BOTH FBX files with verified CS2 scale settings
    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    os.makedirs(PROJ_DIR, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"[OK] Saved detailed Blender project: {BLEND_OUT}")

    export_cs2_fbx(obj_main, FBX_MAIN)
    export_cs2_fbx(obj_win, FBX_WIN)

    v_cnt = len(obj_main.data.vertices)
    p_cnt = len(obj_main.data.polygons)
    wv_cnt = len(obj_win.data.vertices)
    wp_cnt = len(obj_win.data.polygons)
    print(f"[STATS] {ASSET_NAME}: {v_cnt:,} verts (limit 65,536) | {p_cnt:,} polys")
    print(f"[STATS] {WIN_NAME}:  {wv_cnt:,} verts | {wp_cnt:,} window quads (0 materials)")
    assert v_cnt < 65536, f"Vertex count {v_cnt} exceeds CS2 65,536 limit!"


def create_cs2_preview_material(name: str, tex_dir: str):
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    base_p = os.path.join(tex_dir, f"{name}_BaseColor.png")
    norm_p = os.path.join(tex_dir, f"{name}_Normal.png")
    if os.path.isfile(base_p):
        tex_bc = nt.nodes.new("ShaderNodeTexImage")
        tex_bc.image = bpy.data.images.load(base_p)
        tex_bc.location = (-400, 300)
        nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])
    if os.path.isfile(norm_p):
        tex_nm = nt.nodes.new("ShaderNodeTexImage")
        tex_nm.image = bpy.data.images.load(norm_p)
        tex_nm.image.colorspace_settings.name = 'Non-Color'
        tex_nm.location = (-600, -100)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.8
        nmap.location = (-250, -100)
        nt.links.new(tex_nm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.65
    return mat


def export_cs2_fbx(obj, filepath: str):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',  # Verified: 1m -> 100cm so CS2 * 0.01 = 1:1m!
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
    print(f"[OK] Exported CS2 FBX: {filepath} ({os.path.getsize(filepath):,} bytes)")


def build_reference_guides(col):
    """Non-exported visual reference grid: 12x12 CS2 cells, South road, M2 gate slot, statue spot, 1.8m human."""
    # 12x12 = 96m x 96m grid wireframe
    mesh = bpy.data.meshes.new("Guide_Lot_12x12_Mesh")
    bm = bmesh.new()
    for i in range(13):
        x = -48.0 + i * 8.0
        bm.edges.new((bm.verts.new((x, -48.0, 0.02)), bm.verts.new((x, 48.0, 0.02))))
        bm.edges.new((bm.verts.new((-48.0, x, 0.02)), bm.verts.new((48.0, x, 0.02))))
    bm.to_mesh(mesh); bm.free()
    g = bpy.data.objects.new("Guide_Lot_12x12_96x96m", mesh)
    col.objects.link(g); g.hide_render = True

    def make_plane(name, cx, cy, z, sx, sy, rgba):
        m = bpy.data.meshes.new(name + "_M")
        b = bmesh.new()
        hx, hy = sx * 0.5, sy * 0.5
        b.faces.new((
            b.verts.new((cx - hx, cy - hy, z)),
            b.verts.new((cx + hx, cy - hy, z)),
            b.verts.new((cx + hx, cy + hy, z)),
            b.verts.new((cx - hx, cy + hy, z)),
        ))
        b.to_mesh(m); b.free()
        o = bpy.data.objects.new(name, m)
        col.objects.link(o)
        mat = bpy.data.materials.new(name + "_Mat")
        if not mat.node_tree:
            mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = rgba
        o.data.materials.append(mat)
        o.hide_render = True
        return o

    make_plane("Guide_Road_South", 0.0, -56.0, -0.02, 112.0, 16.0, (0.16, 0.17, 0.19, 1.0))
    make_plane("Guide_M2_OldSouthGate_Slot", 0.0, -43.0, 0.04, 32.0, 10.0, (0.82, 0.25, 0.20, 1.0))
    make_plane("Guide_Plaza_Granite_Preview", 0.0, -17.5, -0.01, 46.0, 41.0, (0.58, 0.57, 0.54, 1.0))
    make_plane("Guide_Lawn_West", -35.5, -17.5, -0.02, 25.0, 41.0, (0.20, 0.38, 0.18, 1.0))
    make_plane("Guide_Lawn_East",  35.5, -17.5, -0.02, 25.0, 41.0, (0.20, 0.38, 0.18, 1.0))


if __name__ == "__main__":
    build_qunxian_detailed()
