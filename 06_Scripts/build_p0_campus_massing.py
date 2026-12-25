"""
Xiamen University (CS2) — Phase 0 Full-Campus 104x92 Massing Blockout Builder
=============================================================================
Reads 01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json and
builds a complete, color-coded, CS2-compliant 104x92 cell (832m x 736m) 3D
massing blockout + LOD1/LOD2 + settings.json + Cycles Backface-Culled QA renders.

Purpose (Phase 0):
  Verify in Cities: Skylines II Sandbox:
    1) Overall 104x92 lot footprint & terrain flattening feel on coastal maps
    2) Exact South Front road alignment (Daxue Rd / Huandao South Rd at CS2 +Z=+368m)
    3) True 1:1 3D skyline readability across Base 167 buildings + 5 Upgrade slots
       (85m Songen Tower, 22m Qunxian Hall, 28m Library, 26m Jiannan Auditorium,
        Blue-track Yanwu Field, Shangxian Field, Furong Lake, 3 Portal Gates)

Coordinate Mapping (Verified against M1 XMUQunxianHall):
  Blueprint JSON (cs2_x, cs2_z) -> Blender (x = cs2_x, y = -cs2_z, z = height)
  FBX Export: apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
              bake_space_transform=True -> CS2 Unity (X = +cs2_x, Y = height, Z = +cs2_z).

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p0_campus_massing.py"
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry

ASSET_NAME = "XMUCampusMassing"

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P0_CampusMassing"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_DIR = PROJECT_ROOT / "04_ProjectFiles" / ASSET_NAME

# Matches 4x4 grid in generate_p0_massing_textures.py (safe inner UV padding)
def tile_uv(col: int, row: int):
    pad = 0.015
    return (col * 0.25 + pad, row * 0.25 + pad, (col + 1) * 0.25 - pad, (row + 1) * 0.25 - pad)

UV = {
    "BASE_T1_WALL":       tile_uv(0, 3),
    "BASE_T1_ROOF":       tile_uv(1, 3),
    "QUNXIAN_ROOF":       tile_uv(2, 3),
    "BASE_T2_ROOF":       tile_uv(3, 3),
    "BASE_T3_WALL":       tile_uv(0, 2),
    "BASE_T3_ROOF":       tile_uv(1, 2),
    "U1_GATE":            tile_uv(2, 2),
    "LOT_CURB":           (0.765, 0.640, 0.985, 0.735),  # Upper half of (3,2)
    "U6_NANPUTUO":        (0.765, 0.515, 0.985, 0.610),  # Lower half of (3,2): Temple Saffron-Amber!
    "U2_SONGEN":          tile_uv(0, 1),
    "U2_LAKE":            tile_uv(1, 1),
    "U3_SPORTS_BLDG":     tile_uv(2, 1),
    "U3_YANWU_TRACK":     tile_uv(3, 1),
    "U3_PITCH_GREEN":     tile_uv(0, 0),
    "U3_SHANGXIAN_TRACK": tile_uv(1, 0),
    "U4_LIBRARY":         tile_uv(2, 0),
    "U5_JIANNAN":         tile_uv(3, 0),
}

# Realistic architectural heights (meters) for recognizable XMU Siming 3D skyline
EXACT_HEIGHTS = {
    "b-qunxian":      21.8,  # M1 Qunxian Hall exact height
    "b-156122793":    14.5,  # Nangying
    "b-tongan":       14.5,  # Tongan
    "b-jimei":        14.5,  # Jimei
    "b-156122775":    14.5,  # Yingxue
    "b-songen":       85.0,  # Songen Building (21-story flagship tower!)
    "b-baoxinliying": 25.0,  # Jiageng 1
    "b-chengfeng":    27.0,  # Jiageng 2
    "b-156122783":    27.0,  # Jiageng 4
    "b-156122773":    25.0,  # Jiageng 5
    "b-409154036":    28.0,  # XMU Library
    "b-560033573":    26.0,  # Jiannan Auditorium
    "b-560033570":    18.0,  # Chengyi
    "b-560033572":    18.5,  # Nanan
    "b-560033574":    18.5,  # Nanguang
    "b-151338227":    16.0,  # Mingpei Gym
    "b-151338237":    14.0,  # Swimming Pool
    "b-154987231":    22.0,  # Science & Art Center
    "b-409154035":    24.0,  # School of Economics
    "b-156165997":    22.0,  # Chemistry Building
    "b-156412908":    15.0,  # Chemistry Lecture Hall
    "b-155906957":    14.0,  # Anthropology Museum
    "b-1345636219":   20.0,  # Nanqiang 2
    "b-459839527":    19.0,  # Guoguang 1
    "b-459839526":    19.0,  # Guoguang 2
    "b-459839525":    19.0,  # Guoguang 3
    "b-560035879":    21.0,  # Science Building
    "b-560033614":    16.0,  # Furong Canteen
    "sketch-qinye":   14.0,  # Qinye Canteen
    "b-154987224":    13.0,  # Nanguang Canteen
    # Upgrade 6: Nanputuo Temple halls & twin 7-story pagodas
    "npt-1520559236": 24.0,  # West Longevity Pagoda
    "npt-1520559235": 24.0,  # East Longevity Pagoda
    "npt-164548747":  20.0,  # Mahavira Hall (Daxiong Baodian)
    "npt-164548749":  18.5,  # Hall of Great Compassion (Dabei Dian)
    "npt-164548745":  14.5,  # Hall of Heavenly Kings (Tianwang Dian)
    "npt-1593601205": 13.5,  # East Wing / Meditation Hall
    "npt-164548742":  14.5,  # West Wing / Minnan Buddhist College
    "npt-164548743":  14.0,  # Sutra Library West
    "npt-164548744":  14.0,  # Sutra Library East
    "npt-1520559242":  9.5,  # Mountain Gate Pavilion
}

KIT_HEIGHTS = {
    "Kit_AcademicComplex_L": 22.0,
    "Kit_AcademicHall_M":    18.5,
    "Kit_JiagengDormBar_L":  21.0,
    "Kit_JiagengDormBar_M":  18.0,
    "Kit_CampusBlock_M":     16.5,
    "Kit_JiagengDormBar_S":  15.0,
    "Kit_CampusPavilion_S":  13.0,
    "Kit_CampusVilla_XS":    10.5,
}


def signed_area_2d(pts):
    a = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        a += x1 * y2 - x2 * y1
    return 0.5 * a


def simplify_poly(pts, min_edge=1.8, max_verts=28):
    """Lightly clean duplicate / micro-collinear vertices to keep total campus mesh crisp & lean."""
    if len(pts) <= 4:
        return pts
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_edge:
            out.append(p)
    if len(out) >= 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_edge:
        out.pop()
    if len(out) < 3:
        return pts[:3]
    # Remove near-collinear points if vertex count is high
    if len(out) > max_verts:
        cleaned = []
        n = len(out)
        for i in range(n):
            p0 = out[(i - 1) % n]
            p1 = out[i]
            p2 = out[(i + 1) % n]
            v1 = (p1[0] - p0[0], p1[1] - p0[1])
            v2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1 = math.hypot(*v1)
            l2 = math.hypot(*v2)
            if l1 < 1e-4 or l2 < 1e-4:
                continue
            cross = abs(v1[0] * v2[1] - v1[1] * v2[0]) / (l1 * l2)
            if cross > 0.08 or len(out) - len(cleaned) <= 8:
                cleaned.append(p1)
        if len(cleaned) >= 3:
            out = cleaned
    return out


def assign_face_uv(face, uv_layer, region_key: str, scale_world: float = 0.04):
    u0, v0, u1, v1 = UV[region_key]
    du, dv = u1 - u0, v1 - v0
    n = face.normal
    if abs(n.z) > 0.65:
        # Roof / ground planar fit strictly inside [u0..u1, v0..v1]
        xs = [l.vert.co.x for l in face.loops]
        ys = [l.vert.co.y for l in face.loops]
        mnx, mxx = min(xs), max(xs)
        mny, mxy = min(ys), max(ys)
        rx = max(mxx - mnx, 1.0)
        ry = max(mxy - mny, 1.0)
        for l in face.loops:
            fu = (l.vert.co.x - mnx) / rx
            fv = (l.vert.co.y - mny) / ry
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    else:
        # Vertical wall: map horizontal distance -> U, height Z -> V (clamped strictly inside tile!)
        vs = [l.vert.co for l in face.loops]
        zs = [p.z for p in vs]
        mnz, mxz = min(zs), max(zs)
        rz = max(mxz - mnz, 1.0)
        # Project horizontal along tangent perpendicular to normal
        tx, ty = -n.y, n.x
        tl = math.hypot(tx, ty)
        if tl > 1e-5:
            tx, ty = tx / tl, ty / tl
        else:
            tx, ty = 1.0, 0.0
        hs = [p.x * tx + p.y * ty for p in vs]
        mnh, mxh = min(hs), max(hs)
        rh = max(mxh - mnh, 1.0)
        for l in face.loops:
            fu = (l.vert.co.x * tx + l.vert.co.y * ty - mnh) / rh
            fv = (l.vert.co.z - mnz) / rz
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)


def add_prism(bm, uv_layer, poly_xy, z0: float, z1: float, wall_uv: str, roof_uv: str, add_bottom: bool = False):
    """Extrude any (convex or concave) 2D polygon cleanly from z0 to z1 with guaranteed outward normals."""
    pts = list(poly_xy)
    if len(pts) < 3:
        return
    if signed_area_2d(pts) < 0:
        pts.reverse()  # Strictly CCW in Blender XY -> outward wall normals & upward roof normals!

    n = len(pts)
    bot_v = [bm.verts.new((x, y, z0)) for x, y in pts]
    top_v = [bm.verts.new((x, y, z1)) for x, y in pts]

    # Side walls: strictly CCW outward
    for i in range(n):
        j = (i + 1) % n
        try:
            f = bm.faces.new((bot_v[i], bot_v[j], top_v[j], top_v[i]))
            f.normal_update()
            assign_face_uv(f, uv_layer, wall_uv)
        except ValueError:
            pass

    # Concave-safe exact interior triangulation via mathutils.geometry.tessellate_polygon
    loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
    tris = geometry.tessellate_polygon([loop_2d])
    for i0, i1, i2 in tris:
        p0, p1, p2 = pts[i0], pts[i1], pts[i2]
        # Guarantee CCW (+Z upward normal) for every roof triangle
        cross_z = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
        if abs(cross_z) < 1e-6:
            continue
        if cross_z < 0:
            i1, i2 = i2, i1
        try:
            f = bm.faces.new((top_v[i0], top_v[i1], top_v[i2]))
            f.normal_update()
            assign_face_uv(f, uv_layer, roof_uv)
        except ValueError:
            pass

    if add_bottom:
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cross_z = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cross_z) < 1e-6:
                continue
            if cross_z > 0:
                i1, i2 = i2, i1  # CW (-Z downward)
            try:
                f = bm.faces.new((bot_v[i0], bot_v[i1], bot_v[i2]))
                f.normal_update()
                assign_face_uv(f, uv_layer, wall_uv)
            except ValueError:
                pass


def add_oriented_box(bm, uv_layer, cx: float, cy: float, z0: float, z1: float, sx: float, sy: float, rot_deg: float, wall_uv: str, roof_uv: str):
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    hx, hy = sx * 0.5, sy * 0.5
    local = [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]
    pts = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in local]
    add_prism(bm, uv_layer, pts, z0, z1, wall_uv, roof_uv)


def add_gate_arch(bm, uv_layer, cx: float, cy: float, rot_deg: float):
    """3D schematic campus gate (twin granite piers + overhead lintel beam, 18m wide x 10m tall)."""
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    def world(lx, ly):
        return cx + lx * c - ly * s, cy + lx * s + ly * c
    # Left & Right piers
    for lx in (-7.5, 7.5):
        px, py = world(lx, 0.0)
        add_oriented_box(bm, uv_layer, px, py, 0.0, 9.5, 3.0, 3.2, rot_deg, "U1_GATE", "U1_GATE")
    # Overhead lintel beam
    add_oriented_box(bm, uv_layer, cx, cy, 7.2, 10.6, 20.0, 3.6, rot_deg, "U1_GATE", "U1_GATE")


def get_uv_keys(item: dict) -> tuple[str, str]:
    eid = item["id"]
    pack = item["pack"]
    tier = item["tier"]
    if eid == "b-qunxian":
        return "BASE_T1_WALL", "QUNXIAN_ROOF"
    if pack == "Base":
        if tier == 1:
            return "BASE_T1_WALL", "BASE_T1_ROOF"
        if tier == 2:
            return "BASE_T1_WALL", "BASE_T2_ROOF"
        return "BASE_T3_WALL", "BASE_T3_ROOF"
    if pack == "U2_SongenJiageng":
        return ("U2_LAKE", "U2_LAKE") if item["kind"] == "water" else ("U2_SONGEN", "U2_SONGEN")
    if pack == "U3_Sports":
        if eid == "w1485989278":
            return "U3_YANWU_TRACK", "U3_YANWU_TRACK"
        if eid == "w1485932617":
            return "U3_SHANGXIAN_TRACK", "U3_SHANGXIAN_TRACK"
        return "U3_SPORTS_BLDG", "U3_SPORTS_BLDG"
    if pack == "U4_Library":
        return "U4_LIBRARY", "U4_LIBRARY"
    if pack == "U5_JIANNAN" or pack == "U5_Jiannan":
        return "U5_JIANNAN", "U5_JIANNAN"
    if pack == "U6_Nanputuo":
        return ("U2_LAKE", "U2_LAKE") if item["kind"] == "water" else ("U6_NANPUTUO", "U6_NANPUTUO")
    return "BASE_T3_WALL", "BASE_T3_ROOF"


def get_height(item: dict) -> float:
    eid = item["id"]
    if eid in EXACT_HEIGHTS:
        return EXACT_HEIGHTS[eid]
    if item["kind"] == "water":
        return 0.18
    if item["kind"] == "stadium":
        return 0.30
    kit = item.get("kit_archetype")
    if kit in KIT_HEIGHTS:
        return KIT_HEIGHTS[kit]
    if item["tier"] == 2:
        return 16.5
    return 14.0


def build_massing_mesh(data: dict, name: str, lod_level: int = 0):
    """Build LOD0 / LOD1 / LOD2 bmesh from blueprint JSON."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    lot = data["cs2_lot"]
    hw = lot["lot_width_m"] * 0.5   # 416m
    hd = lot["lot_depth_m"] * 0.5   # 368m

    # 1. Exact 104x92 Perimeter Curb Frame (so lot bounds are crystal clear in CS2!)
    curb_w = 2.4
    curb_h = 0.35
    # North (+Y=+hd), South (-Y=-hd), West (-X=-hw), East (+X=+hw)
    add_oriented_box(bm, uv_layer, 0.0,  hd - curb_w * 0.5, 0.0, curb_h, lot["lot_width_m"], curb_w, 0.0, "LOT_CURB", "LOT_CURB")
    add_oriented_box(bm, uv_layer, 0.0, -hd + curb_w * 0.5, 0.0, curb_h, lot["lot_width_m"], curb_w, 0.0, "LOT_CURB", "LOT_CURB")
    add_oriented_box(bm, uv_layer, -hw + curb_w * 0.5, 0.0, 0.0, curb_h, curb_w, lot["lot_depth_m"] - 2 * curb_w, 0.0, "LOT_CURB", "LOT_CURB")
    add_oriented_box(bm, uv_layer,  hw - curb_w * 0.5, 0.0, 0.0, curb_h, curb_w, lot["lot_depth_m"] - 2 * curb_w, 0.0, "LOT_CURB", "LOT_CURB")

    # 2. All 182 Blueprint Items
    min_edge = 1.6 if lod_level == 0 else (3.5 if lod_level == 1 else 8.0)
    max_v = 28 if lod_level == 0 else (14 if lod_level == 1 else 6)

    for it in data["items"]:
        # In LOD2, skip tiny <180m^2 sheds to keep distant silhouette ultra-light
        if lod_level == 2 and it["tier"] == 3 and it["area_m2"] < 260.0:
            continue

        # Convert CS2 (x, z) -> Blender (x, -z)
        raw_xy = [(p[0], -p[1]) for p in it["poly_cs2"]]
        pts = simplify_poly(raw_xy, min_edge=min_edge, max_verts=max_v)
        wall_uv, roof_uv = get_uv_keys(it)
        h = get_height(it)

        if it["kind"] == "stadium":
            # Outer running track prism + inner green soccer pitch prism
            add_prism(bm, uv_layer, pts, 0.0, 0.28, wall_uv, roof_uv)
            cx = it["cs2_x"]
            cy = -it["cs2_z"]
            inner = [(cx + (x - cx) * 0.72, cy + (y - cy) * 0.72) for x, y in pts]
            add_prism(bm, uv_layer, inner, 0.28, 0.42, "U3_PITCH_GREEN", "U3_PITCH_GREEN")
            # Schematic grandstand bar along the REAL grandstand side on LOD0/1:
            # Verified from official XMU road map (road.png) & zs.png:
            # - Yanwu Field main grandstand + oval canopy sits on the EAST straightaway (+51m E, -14m S in Blender XY)!
            # - Shangxian Field stepped stone grandstand sits on the NORTH side (+44m N, right below Jiannan Auditorium)!
            if lod_level <= 1:
                if it["id"] == "w1485989278":  # Yanwu EAST grandstand + iconic central oval canopy
                    add_oriented_box(bm, uv_layer, cx + 51.0, cy - 14.0, 0.0, 9.0, 12.0, 96.0, -15.6, "U3_SPORTS_BLDG", "U3_SPORTS_BLDG")
                    if lod_level == 0:
                        add_oriented_box(bm, uv_layer, cx + 54.0, cy - 15.0, 9.0, 12.2, 16.0, 38.0, -15.6, "U3_YANWU_TRACK", "U3_YANWU_TRACK")
                elif it["id"] == "w1485932617":  # Shangxian NORTH grandstand
                    add_oriented_box(bm, uv_layer, cx, cy + 44.0, 0.0, 9.5, 110.0, 12.0, -1.0, "U3_SPORTS_BLDG", "U3_SPORTS_BLDG")
        elif it["kind"] == "water":
            add_prism(bm, uv_layer, pts, 0.0, 0.22, "U2_LAKE", "U2_LAKE")
        elif it["kind"] == "pagoda":
            # Stepped octagonal 7-story Longevity Pagoda silhouette for Nanputuo Temple!
            cx, cy = it["cs2_x"], -it["cs2_z"]
            for tier_i, (rad, z0, z1) in enumerate([(7.2, 0.0, 5.5), (5.6, 5.5, 12.5), (4.0, 12.5, 19.0), (2.2, 19.0, 24.5)]):
                if lod_level == 2 and tier_i in (1, 3):
                    continue
                oct_pts = [(cx + rad * math.cos(a), cy + rad * math.sin(a)) for a in [k * math.pi / 4.0 for k in range(8)]]
                add_prism(bm, uv_layer, oct_pts, z0, z1, "U6_NANPUTUO", "U6_NANPUTUO")
        else:
            if lod_level == 2:
                # Simplified oriented box for distant LOD2
                add_oriented_box(bm, uv_layer, it["cs2_x"], -it["cs2_z"], 0.0, h, it["length_m"], it["width_m"], -it["rot_y_deg"], wall_uv, roof_uv)
            else:
                add_prism(bm, uv_layer, pts, 0.0, h, wall_uv, roof_uv)
                # Signature roof crown accents on LOD0
                if lod_level == 0 and it["id"] == "b-songen":
                    add_oriented_box(bm, uv_layer, it["cs2_x"], -it["cs2_z"], h, h + 7.5, 22.0, 20.0, -it["rot_y_deg"], "U2_SONGEN", "U2_SONGEN")
                elif lod_level == 0 and it["id"] == "b-qunxian":
                    add_oriented_box(bm, uv_layer, it["cs2_x"], -it["cs2_z"], h - 6.0, h + 2.0, 25.0, 24.0, -it["rot_y_deg"], "BASE_T1_WALL", "QUNXIAN_ROOF")
                elif lod_level == 0 and it["id"] == "npt-164548747":  # Double-eave temple roof crown for Mahavira Hall
                    add_oriented_box(bm, uv_layer, it["cs2_x"], -it["cs2_z"], h, h + 4.5, 18.0, 15.0, -it["rot_y_deg"], "U6_NANPUTUO", "U6_NANPUTUO")

    # 3. Upgrade 1: 3 Schematic Campus Gates
    if lod_level <= 1:
        for g in data["upgrade_1_gates"]:
            # JSON rot_y_deg is in map/CS2 frame -> negate for Blender Z-up CCW rotation
            add_gate_arch(bm, uv_layer, g["cs2_x"], -g["cs2_z"], -g["rot_y_deg"])

    # 4. Tan Kah Kee Statue Golden Flowerbed Marker
    if lod_level <= 1:
        st = data["statue_prop"]
        sx, sy = st["cs2_x"], -st["cs2_z"]
        ring = [(sx + 5.5 * math.cos(a), sy + 5.5 * math.sin(a)) for a in [i * math.pi / 6.0 for i in range(12)]]
        add_prism(bm, uv_layer, ring, 0.0, 0.8, "U4_LIBRARY", "U4_LIBRARY")
        add_oriented_box(bm, uv_layer, sx, sy, 0.8, 5.4, 2.6, 2.6, -16.0, "U4_LIBRARY", "U4_LIBRARY")

    # Normals are analytically outward (CCW walls + CCW +Z triangulated roofs) — do NOT run recalc on open-bottom prisms!
    bm.normal_update()

    # Hard CS2 65,535 vertex limit assertion!
    v_count = len(bm.verts)
    f_count = len(bm.faces)
    assert v_count < 60000, f"Vertex count {v_count} exceeds safe CS2 limit!"
    print(f"[MESH] {name} (LOD{lod_level}): {v_count:,} verts, {f_count:,} faces")

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    return obj


def create_material(mat_name: str):
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bc_path = str(PROJ_DIR / f"{ASSET_NAME}_BaseColor.png")
    if os.path.isfile(bc_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(bc_path)
        tex.location = (-400, 200)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72

    # Enable backface culling in Cycles via Backfacing -> Transparent Mix ONLY during QA render?
    # Better: we create a separate QA override or keep standard clean Principled BSDF for FBX export,
    # and toggle backface culling inside render_qa()!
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
        apply_scale_options='FBX_SCALE_NONE',  # Verified CS2 1:1 rule!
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
    print(f"[EXPORT] {filepath} ({filepath.stat().st_size:,} bytes)")


def render_qa_views(obj_lod0, mat):
    """Render 3 Cycles QA previews WITH single-sided backface culling enabled (matches CS2 shader!)."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # Wire Backfacing -> Transparent BSDF so any inverted face immediately shows as a glaring hole!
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

    # Add non-exported ground plane + South Road visual guide + Sun light
    bpy.ops.mesh.primitive_plane_add(size=1800, location=(0, 0, -0.06))
    ground = bpy.context.active_object
    ground.name = "QA_Ground"
    gmat = bpy.data.materials.new("QA_Ground_Mat")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.38, 0.45, 0.34, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
    ground.data.materials.append(gmat)

    # South Coastal City Road bar (Blender Y = -386) + Sea strip (Blender Y < -405)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -388, -0.02))
    road = bpy.context.active_object
    road.scale = (1400, 36, 1)
    rmat = bpy.data.materials.new("QA_Road_Mat")
    rmat.use_nodes = True
    rmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.17, 1.0)
    road.data.materials.append(rmat)

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -580, -0.04))
    sea = bpy.context.active_object
    sea.scale = (1800, 350, 1)
    smat = bpy.data.materials.new("QA_Sea_Mat")
    smat.use_nodes = True
    smat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.40, 0.52, 1.0)
    smat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.25
    sea.data.materials.append(smat)

    # Lighting + World
    sun_data = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_data.energy = 3.8
    sun_data.angle = math.radians(1.2)
    sun = bpy.data.objects.new("QA_Sun", sun_data)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-35))

    world = bpy.context.scene.world
    if not world:
        world = bpy.data.worlds.new("QA_World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.62, 0.78, 0.94, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    # Camera + Cycles settings
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = 'PNG'

    def aim_camera(loc, target, ortho_scale=None):
        cam.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        if ortho_scale:
            cam_data.type = 'ORTHO'
            cam_data.ortho_scale = ortho_scale
        else:
            cam_data.type = 'PERSP'
            cam_data.lens = 36.0
        cam_data.clip_end = 5000.0

    # View 1: South-West coastal aerial (main player arrival view!)
    aim_camera((-560, -780, 390), (0, -20, 15))
    scene.render.filepath = str(PREVIEW_DIR / "p0_01_south_aerial.png")
    bpy.ops.render.render(write_still=True)

    # View 2: North-East aerial (Danan Gate, Library, Songen, Furong Lake, Dorms)
    aim_camera((520, 740, 380), (-20, -10, 15))
    scene.render.filepath = str(PREVIEW_DIR / "p0_02_north_aerial.png")
    bpy.ops.render.render(write_still=True)

    # View 3: Top-down Orthographic QA view (strict blueprint match check covering full 832x736m lot + road!)
    aim_camera((0, -15, 1200), (0, -15, 0), ortho_scale=1340.0)
    scene.render.filepath = str(PREVIEW_DIR / "p0_03_top_orthographic.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered 3 backface-culled previews to {PREVIEW_DIR}")


def main():
    data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf8"))
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    PROJ_DIR.mkdir(parents=True, exist_ok=True)

    # Reset Blender scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = create_material(ASSET_NAME)

    # Build LOD0, LOD1, LOD2
    obj0 = build_massing_mesh(data, ASSET_NAME, lod_level=0)
    obj1 = build_massing_mesh(data, f"{ASSET_NAME}_LOD1", lod_level=1)
    obj2 = build_massing_mesh(data, f"{ASSET_NAME}_LOD2", lod_level=2)

    for o in (obj0, obj1, obj2):
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(mat)

    # Export CS2 FBX files (only selected mesh per file!)
    export_cs2_fbx(obj0, PROJ_DIR / f"{ASSET_NAME}.fbx")
    export_cs2_fbx(obj1, PROJ_DIR / f"{ASSET_NAME}_LOD1.fbx")
    export_cs2_fbx(obj2, PROJ_DIR / f"{ASSET_NAME}_LOD2.fbx")

    # Write official CS2 settings.json for LOD1/LOD2 texture sharing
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

    # Hide LOD1/LOD2 before saving .blend & rendering LOD0 QA views
    obj1.hide_render = True
    obj1.hide_viewport = True
    obj2.hide_render = True
    obj2.hide_viewport = True

    blend_path = BLEND_DIR / f"{ASSET_NAME}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[SAVED] {blend_path}")

    # Render Cycles backface-culled QA views
    render_qa_views(obj0, mat)


if __name__ == "__main__":
    main()
