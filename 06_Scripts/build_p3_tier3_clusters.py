"""
Xiamen University (CS2) — Phase 3: 4 Tier 3 District Cluster Static Objects
===========================================================================
Builds all 4 CS2-ready Tier 3 District Cluster Static Objects covering ALL 135
Tier 3 Base buildings defined in 01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json.

Each cluster keeps its object origin strictly at campus origin (0, 0, 0) with
Z_min = 0.00m so all 4 clusters attach cleanly to XMUCampusBase in CS2 Asset Editor
at Position = (0, 0, 0), Rotation = (0, 0, 0):
  1. XMUTier3North             — 大南/敬贤/凌云片区 (30) + 凌峰/国光北区 (18) = 48 buildings
  2. XMUTier3CoreEast          — 核心校园片区 (16) + 西区教学片区 (1) + 勤业片区 (10) = 27 buildings
  3. XMUTier3FurongShijing     — 芙蓉/东苑片区 (13) + 石井片区 (27) = 40 buildings
  4. XMUTier3NanguangBaicheng  — 南光/白城片区 = 20 buildings

Per-cluster CS2 deliverables in 04_ProjectFiles/<AssetName>/:
  - <AssetName>.fbx          (LOD0 single mesh, <55k verts, 1 material named <AssetName>)
  - <AssetName>_Win.fbx      (ZERO materials, native CS2 parallax interior window quads)
  - <AssetName>_LOD1.fbx     (<48% LOD0 faces, 1 material named <AssetName>)
  - <AssetName>_LOD2.fbx     (<12% LOD0 faces, crisp pitched-roof silhouettes, 1 material)
  - <AssetName>_{BaseColor,Normal,MaskMap,ControlMask,Emissive}.png (2048x2048; Emissive == 0)
  - settings.json            (10 sharedAssets entries for LOD1/LOD2 texture sharing)

Master .blend:
  02_Blender_Models/P3_Tier3_Clusters/P3_Tier3_Clusters_Master.blend
Cycles Backface-Culled QA Previews:
  02_Blender_Models/P3_Tier3_Clusters/previews/p3t3_01_all_4_clusters_aerial.png
  02_Blender_Models/P3_Tier3_Clusters/previews/p3t3_02_north_core_closeup.png
  02_Blender_Models/P3_Tier3_Clusters/previews/p3t3_03_furong_shijing_baicheng_closeup.png
  02_Blender_Models/P3_Tier3_Clusters/previews/p3t3_04_lods_comparison.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_p3_tier3_clusters.py"
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
BLUEPRINT_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "CS2_Campus_Blueprint_v4.json"
TRIM_SRC_DIR = PROJECT_ROOT / "03_Texture_Sources" / "Base_Kits"
BLEND_DIR = PROJECT_ROOT / "02_Blender_Models" / "P3_Tier3_Clusters"
PREVIEW_DIR = BLEND_DIR / "previews"
PROJ_ROOT = PROJECT_ROOT / "04_ProjectFiles"

LOT_HALF_W = 416.0
LOT_HALF_D = 368.0

CLUSTERS = [
    ("XMUTier3North",            {"大南/敬贤/凌云片区", "凌峰/国光北区"}, 48),
    ("XMUTier3CoreEast",         {"核心校园片区", "西区教学片区", "勤业片区"}, 27),
    ("XMUTier3FurongShijing",    {"芙蓉/东苑片区", "石井片区"}, 40),
    ("XMUTier3NanguangBaicheng", {"南光/白城片区"}, 20),
]

TEX_SUFFIXES = ("BaseColor", "Normal", "MaskMap", "ControlMask", "Emissive")

# Exact UV regions matching generate_p1_jiageng_trimsheet.py & build_p1_tier3_kits.py (safe inner padding!)
UV = {
    "GRANITE_ASHLAR":    (0.008, 0.758, 0.492, 0.992),
    "ROOF_RED_TILE":     (0.508, 0.758, 0.992, 0.992),
    "RED_BRICK_WALL":    (0.008, 0.508, 0.492, 0.742),
    "CREAM_STUCCO":      (0.508, 0.508, 0.742, 0.742),
    "ROOF_FLAT_TERRA":   (0.758, 0.508, 0.992, 0.742),
    "GRANITE_PLINTH":    (0.008, 0.258, 0.242, 0.492),
    "GRANITE_TRIM":      (0.258, 0.258, 0.492, 0.492),
    "CRIMSON_SHUTTER":   (0.508, 0.258, 0.742, 0.492),
    "BALCONY_RECESS":    (0.758, 0.258, 0.992, 0.492),
    "RIDGE_SWALLOWTAIL": (0.008, 0.008, 0.242, 0.242),
    "BALUSTRADE":        (0.258, 0.008, 0.492, 0.242),
    "GABLE_CRIMSON":     (0.508, 0.008, 0.742, 0.242),
    "DARK_METAL":        (0.758, 0.008, 0.992, 0.242),
}


# ==============================================================================
# 2D GEOMETRY, OBB EXTRACTION & ZERO-COLLISION SAFE-FIT SOLVER
# ==============================================================================

def to_blender_poly(poly_cs2: list[list[float]]) -> list[tuple[float, float]]:
    """Blueprint CS2 (x, z) -> Blender (x, -z)."""
    return [(float(p[0]), -float(p[1])) for p in poly_cs2]


def compute_obb_longest_edge(pts: list[tuple[float, float]]) -> tuple[float, float, float, float, float]:
    """
    Compute exact dominant-edge OBB in Blender XY directly from poly_cs2 vertices.
    Returns (cx, cy, L, W, ang_rad) with L >= W and ang_rad in (-pi/2, +pi/2] so
    local -Y front facade always faces southerly (toward coastal sun).
    """
    best_len = -1.0
    ang = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        el = math.hypot(x2 - x1, y2 - y1)
        if el > best_len:
            best_len = el
            ang = math.atan2(y2 - y1, x2 - x1)
    ca, sa = math.cos(-ang), math.sin(-ang)
    us = [x * ca - y * sa for x, y in pts]
    vs = [x * sa + y * ca for x, y in pts]
    u0, u1 = min(us), max(us)
    v0, v1 = min(vs), max(vs)
    L, W = u1 - u0, v1 - v0
    uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    c2, s2 = math.cos(ang), math.sin(ang)
    cx = uc * c2 - vc * s2
    cy = uc * s2 + vc * c2
    if W > L:
        L, W = W, L
        ang += math.pi * 0.5
    while ang <= -math.pi * 0.5:
        ang += math.pi
    while ang > math.pi * 0.5:
        ang -= math.pi
    return cx, cy, L, W, ang


def rect_world(cx: float, cy: float, u0: float, u1: float, v0: float, v1: float, ang: float) -> list[tuple[float, float]]:
    ca, sa = math.cos(ang), math.sin(ang)
    return [
        (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)
        for lx, ly in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
    ]


def seg_intersect(a, b, c, d) -> bool:
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) - (p2[1] - p1[1]) * (p3[0] - p1[0])
    d1, d2 = ccw(a, b, c), ccw(a, b, d)
    d3, d4 = ccw(c, d, a), ccw(c, d, b)
    return ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0))


def pt_in_poly(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1):
            inside = not inside
    return inside


def poly_intersect(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> bool:
    if max(p[0] for p in p1) < min(p[0] for p in p2) or max(p[0] for p in p2) < min(p[0] for p in p1):
        return False
    if max(p[1] for p in p1) < min(p[1] for p in p2) or max(p[1] for p in p2) < min(p[1] for p in p1):
        return False
    for p in p1:
        if pt_in_poly(p, p2):
            return True
    for p in p2:
        if pt_in_poly(p, p1):
            return True
    n1, n2 = len(p1), len(p2)
    for i in range(n1):
        for j in range(n2):
            if seg_intersect(p1[i], p1[(i + 1) % n1], p2[j], p2[(j + 1) % n2]):
                return True
    return False


def poly_dist(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    if poly_intersect(p1, p2):
        return -1.0
    def pt_seg_dist(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
    md = 1e9
    for p in p1:
        for j in range(len(p2)):
            md = min(md, pt_seg_dist(p, p2[j], p2[(j + 1) % len(p2)]))
    for p in p2:
        for i in range(len(p1)):
            md = min(md, pt_seg_dist(p, p1[i], p1[(i + 1) % len(p1)]))
    return md


def solve_safe_placements(bp_data: dict) -> tuple[dict[str, dict], dict]:
    """
    Compute exact OBB placements for all 135 Tier 3 Base buildings, audit rotation
    and corner alignment against poly_cs2, and trim ONLY protruding concave-OBB
    sides so ALL 135 buildings (including full roof eave overhangs) have:
      - 0 collisions vs ALL 193 blueprint polygons
      - 0 Tier3-eave vs Tier3-eave overlaps
      - 0 vertices outside [-416..+416] x [-368..+368]
    """
    items = bp_data["items"]
    all_raw = [(it["id"], it["pack"], it["tier"], to_blender_poly(it["poly_cs2"])) for it in items]
    t3_items = [it for it in items if it.get("pack") == "Base" and it.get("tier") == 3]
    assert len(t3_items) == 135, f"Expected 135 Tier 3 Base items, got {len(t3_items)}"

    state: dict[str, dict] = {}
    max_ang_diff_deg = 0.0
    max_poly_obb_err = 0.0

    for it in t3_items:
        pts = to_blender_poly(it["poly_cs2"])
        cx, cy, L0, W0, ang = compute_obb_longest_edge(pts)

        # Verify rotation against JSON -rot_y_deg
        rot_json = -math.radians(it["rot_y_deg"])
        diff_rad = (ang - rot_json + math.pi * 0.5) % math.pi - math.pi * 0.5
        max_ang_diff_deg = max(max_ang_diff_deg, abs(math.degrees(diff_rad)))

        # Verify every poly_cs2 vertex lies strictly within its extracted raw OBB (0.00m error)
        ca, sa = math.cos(-ang), math.sin(-ang)
        for x, y in pts:
            lu = (x - cx) * ca - (y - cy) * sa
            lv = (x - cx) * sa + (y - cy) * ca
            err = max(0.0, abs(lu) - L0 * 0.5, abs(lv) - W0 * 0.5)
            max_poly_obb_err = max(max_poly_obb_err, err)

        ov = min(0.68, 0.08 * min(L0, W0))
        u0, u1 = -0.47 * L0, 0.47 * L0  # 0.94x safe inset so eaves & walls stay clean
        v0, v1 = -0.47 * W0, 0.47 * W0
        state[it["id"]] = {
            "it": it, "pts": pts, "cx": cx, "cy": cy, "L0": L0, "W0": W0,
            "ang": ang, "ov": ov, "u0": u0, "u1": u1, "v0": v0, "v1": v1,
        }

    def get_env(st: dict, pad: float = 0.0) -> list[tuple[float, float]]:
        p = st["ov"] + pad
        return rect_world(st["cx"], st["cy"], st["u0"] - p, st["u1"] + p, st["v0"] - p, st["v1"] + p, st["ang"])

    def trim_side_toward_clear(st: dict, obstacle_poly: list[tuple[float, float]], pad: float = 0.15) -> bool:
        ca, sa = math.cos(-st["ang"]), math.sin(-st["ang"])
        cx, cy = st["cx"], st["cy"]
        obs_uv = [((x - cx) * ca - (y - cy) * sa, (x - cx) * sa + (y - cy) * ca) for x, y in obstacle_poly]
        own_uv = [((x - cx) * ca - (y - cy) * sa, (x - cx) * sa + (y - cy) * ca) for x, y in st["pts"]]
        own_cu = sum(p[0] for p in own_uv) / len(own_uv)
        own_cv = sum(p[1] for p in own_uv) / len(own_uv)
        obs_cu = sum(p[0] for p in obs_uv) / len(obs_uv)
        obs_cv = sum(p[1] for p in obs_uv) / len(obs_uv)
        ou0, ou1 = min(q[0] for q in obs_uv), max(q[0] for q in obs_uv)
        ov0, ov1 = min(q[1] for q in obs_uv), max(q[1] for q in obs_uv)

        step = 0.40
        cur_L = st["u1"] - st["u0"]
        cur_W = st["v1"] - st["v0"]
        min_L = min(5.2, st["L0"] * 0.65)
        min_W = min(4.6, st["W0"] * 0.65)

        best_side = None
        best_score = -1e9
        for side in ("u0", "u1", "v0", "v1"):
            if side in ("u0", "u1") and cur_L - step < min_L:
                continue
            if side in ("v0", "v1") and cur_W - step < min_W:
                continue
            nu0, nu1, nv0, nv1 = st["u0"], st["u1"], st["v0"], st["v1"]
            if side == "u0":
                nu0 += step
                obs_dir = -(obs_cu - own_cu)
            elif side == "u1":
                nu1 -= step
                obs_dir = (obs_cu - own_cu)
            elif side == "v0":
                nv0 += step
                obs_dir = -(obs_cv - own_cv)
            else:
                nv1 -= step
                obs_dir = (obs_cv - own_cv)

            p = st["ov"] + pad
            env_new = rect_world(cx, cy, nu0 - p, nu1 + p, nv0 - p, nv1 + p, st["ang"])
            d_new = poly_dist(env_new, obstacle_poly)
            score = (100.0 + d_new if d_new >= 0 else 0.0) + obs_dir * 0.25
            if side == "u0" and ou0 < st["u0"] + 2.0:
                score += 2.0
            if side == "u1" and ou1 > st["u1"] - 2.0:
                score += 2.0
            if side == "v0" and ov0 < st["v0"] + 2.0:
                score += 2.0
            if side == "v1" and ov1 > st["v1"] - 2.0:
                score += 2.0
            if side in ("u0", "u1") and cur_L > cur_W * 1.1:
                score += 0.3
            if side in ("v0", "v1") and cur_W > 12.0:
                score += 0.6
            if score > best_score:
                best_score = score
                best_side = side

        if best_side == "u0":
            st["u0"] += step
        elif best_side == "u1":
            st["u1"] -= step
        elif best_side == "v0":
            st["v0"] += step
        elif best_side == "v1":
            st["v1"] -= step
        return best_side is not None

    for _ in range(90):
        changed = False
        # Clear every T3 eave envelope (+0.15m) from ALL 192 other raw blueprint polygons
        for it in t3_items:
            st = state[it["id"]]
            env = get_env(st, pad=0.15)
            for oid, _opack, _otier, opoly in all_raw:
                if oid == it["id"]:
                    continue
                if poly_intersect(env, opoly):
                    if trim_side_toward_clear(st, opoly, pad=0.15):
                        changed = True
                        env = get_env(st, pad=0.15)
        # Clear every T3 eave envelope (+0.05m) from every other T3 eave envelope
        for i in range(len(t3_items)):
            st1 = state[t3_items[i]["id"]]
            e1 = get_env(st1, pad=0.05)
            for j in range(i + 1, len(t3_items)):
                st2 = state[t3_items[j]["id"]]
                e2 = get_env(st2, pad=0.05)
                if poly_intersect(e1, e2):
                    f1 = st1["it"]["area_m2"] / max((st1["u1"] - st1["u0"]) * (st1["v1"] - st1["v0"]), 1.0)
                    f2 = st2["it"]["area_m2"] / max((st2["u1"] - st2["u0"]) * (st2["v1"] - st2["v0"]), 1.0)
                    if f1 <= f2:
                        if trim_side_toward_clear(st1, e2, pad=0.05):
                            changed = True
                            e1 = get_env(st1, pad=0.05)
                    else:
                        if trim_side_toward_clear(st2, e1, pad=0.05):
                            changed = True
        if not changed:
            break

    # Finalize placements & run strict zero-collision / zero-OOB verification!
    placements: dict[str, dict] = {}
    coll_vs_all = 0
    coll_t3_t3 = 0
    oob_count = 0
    trimmed_count = 0
    max_untrimmed_corner_err = 0.0

    for it in t3_items:
        st = state[it["id"]]
        um = 0.5 * (st["u0"] + st["u1"])
        vm = 0.5 * (st["v0"] + st["v1"])
        L_fin = st["u1"] - st["u0"]
        W_fin = st["v1"] - st["v0"]
        ang_fin = st["ang"]
        ca, sa = math.cos(ang_fin), math.sin(ang_fin)
        fcx = st["cx"] + um * ca - vm * sa
        fcy = st["cy"] + um * sa + vm * ca
        ov = st["ov"]

        # Normalize so L_fin >= W_fin (ensures ridge & south balcony always sit on long axis)
        if W_fin > L_fin:
            L_fin, W_fin = W_fin, L_fin
            ang_fin += math.pi * 0.5
            while ang_fin <= -math.pi * 0.5:
                ang_fin += math.pi
            while ang_fin > math.pi * 0.5:
                ang_fin -= math.pi

        is_trimmed = (abs(L_fin - st["L0"] * 0.94) > 0.15 or abs(W_fin - st["W0"] * 0.94) > 0.15)
        if is_trimmed:
            trimmed_count += 1
        else:
            # Corner deviation of placed 0.94x box from its exact 0.94x OBB target
            raw_c = rect_world(st["cx"], st["cy"], -0.47 * st["L0"], 0.47 * st["L0"], -0.47 * st["W0"], 0.47 * st["W0"], st["ang"])
            fin_c = rect_world(fcx, fcy, -0.5 * L_fin, 0.5 * L_fin, -0.5 * W_fin, 0.5 * W_fin, ang_fin)
            for p1, p2 in zip(raw_c, fin_c):
                max_untrimmed_corner_err = max(max_untrimmed_corner_err, math.hypot(p1[0] - p2[0], p1[1] - p2[1]))

        eave_poly = rect_world(fcx, fcy, -0.5 * L_fin - ov, 0.5 * L_fin + ov, -0.5 * W_fin - ov, 0.5 * W_fin + ov, ang_fin)
        xs = [p[0] for p in eave_poly]
        ys = [p[1] for p in eave_poly]
        if min(xs) < -LOT_HALF_W or max(xs) > LOT_HALF_W or min(ys) < -LOT_HALF_D or max(ys) > LOT_HALF_D:
            oob_count += 1
        for oid, _opack, _otier, opoly in all_raw:
            if oid == it["id"]:
                continue
            if poly_intersect(eave_poly, opoly):
                coll_vs_all += 1

        placements[it["id"]] = {
            "it": it,
            "cx": fcx,
            "cy": fcy,
            "L": L_fin,
            "W": W_fin,
            "ang": ang_fin,
            "ov": ov,
            "eave_poly": eave_poly,
            "trimmed": is_trimmed,
        }

    ids = [it["id"] for it in t3_items]
    for i in range(len(ids)):
        e1 = placements[ids[i]]["eave_poly"]
        for j in range(i + 1, len(ids)):
            e2 = placements[ids[j]]["eave_poly"]
            if poly_intersect(e1, e2):
                coll_t3_t3 += 1

    audit = {
        "total_t3": len(t3_items),
        "trimmed_concave": trimmed_count,
        "max_ang_diff_deg": round(max_ang_diff_deg, 3),
        "max_poly_obb_err_m": round(max_poly_obb_err, 5),
        "max_untrimmed_corner_err_m": round(max_untrimmed_corner_err, 5),
        "coll_eave_vs_all_193_raw": coll_vs_all,
        "coll_t3_eave_vs_t3_eave": coll_t3_t3,
        "oob_count": oob_count,
    }
    print(f"[AUDIT] Placements: {json.dumps(audit)}")
    assert max_ang_diff_deg < 0.5, f"Angle mismatch vs blueprint rot_y_deg: {max_ang_diff_deg}"
    assert coll_vs_all == 0, f"Found {coll_vs_all} eave collisions vs blueprint!"
    assert coll_t3_t3 == 0, f"Found {coll_t3_t3} T3-vs-T3 eave collisions!"
    assert oob_count == 0, f"Found {oob_count} out-of-bounds buildings!"
    return placements, audit


# ==============================================================================
# LOCAL-SPACE UV-STRETCH-FREE JIAGENG ARCHITECTURAL PRIMITIVES
# ==============================================================================

def det_hash_float(seed_str: str) -> float:
    h = hashlib.md5(seed_str.encode("utf8")).digest()
    return int.from_bytes(h[:4], "big") / 0xFFFFFFFF


def det_hash_int(seed_str: str) -> int:
    h = hashlib.md5(seed_str.encode("utf8")).digest()
    return int.from_bytes(h[:4], "big")


def map_face_uv(face, uv_layer, key: str, flip_u: bool = False):
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    n = face.normal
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
            if flip_u:
                fu = 1.0 - fu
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
            if flip_u:
                fu = 1.0 - fu
            l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)


def add_quad_uv(bm, uv_layer, p0, p1, p2, p3, key: str, uvs_01: tuple[tuple[float, float], ...]):
    """Add outward CCW quad with explicit normalized (0..1) UVs mapped cleanly into UV[key]."""
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    for l, (fu, fv) in zip(f.loops, uvs_01):
        l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    return f


def add_tri_uv(bm, uv_layer, p0, p1, p2, key: str, uvs_01: tuple[tuple[float, float], ...]):
    """Add outward CCW tri with explicit normalized (0..1) UVs mapped cleanly into UV[key]."""
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    u0, v0, u1, v1 = UV[key]
    du, dv = u1 - u0, v1 - v0
    for l, (fu, fv) in zip(f.loops, uvs_01):
        l[uv_layer].uv = (u0 + fu * du, v0 + fv * dv)
    return f


def add_box(bm, uv_layer, cx: float, cy: float, z0: float, z1: float, sx: float, sy: float,
            wall_key: str, top_key: str | None = None, bot_key: str | None = None,
            skip_top: bool = False, skip_bot: bool = True, skip_sides: set[str] | None = None,
            seg_max: float = 0.0):
    """
    Axis-aligned solid box with strictly outward CCW faces.
    If seg_max > 0 and sx or sy exceeds seg_max, splits long horizontal wall faces
    into clean tileable sub-panels (<= seg_max wide) so brick/ashlar UVs NEVER stretch!
    """
    if top_key is None:
        top_key = wall_key
    if bot_key is None:
        bot_key = wall_key
    if skip_sides is None:
        skip_sides = set()

    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5

    nx = max(1, int(math.ceil(sx / seg_max))) if seg_max > 0.0 and sx > seg_max * 1.15 else 1
    ny = max(1, int(math.ceil(sy / seg_max))) if seg_max > 0.0 and sy > seg_max * 1.15 else 1

    if nx == 1 and ny == 1:
        b = [bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
             bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0))]
        t = [bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
             bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1))]
        side_defs = (("S", 0, 1), ("E", 1, 2), ("N", 2, 3), ("W", 3, 0))
        for sname, ia, ib in side_defs:
            if sname in skip_sides:
                continue
            f = bm.faces.new((b[ia], b[ib], t[ib], t[ia]))
            f.normal_update()
            map_face_uv(f, uv_layer, wall_key)
        if not skip_top:
            ft = bm.faces.new((t[0], t[1], t[2], t[3]))
            ft.normal_update()
            map_face_uv(ft, uv_layer, top_key)
        if not skip_bot:
            fb = bm.faces.new((b[3], b[2], b[1], b[0]))
            fb.normal_update()
            map_face_uv(fb, uv_layer, bot_key)
        return

    # Segmented horizontal walls to prevent brick/granite stretching on 30m-100m facades!
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]
    quad_uv = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))

    if "S" not in skip_sides:
        for i in range(nx):
            add_quad_uv(bm, uv_layer, (xs[i], y0, z0), (xs[i + 1], y0, z0),
                        (xs[i + 1], y0, z1), (xs[i], y0, z1), wall_key, quad_uv)
    if "N" not in skip_sides:
        for i in range(nx):
            add_quad_uv(bm, uv_layer, (xs[i + 1], y1, z0), (xs[i], y1, z0),
                        (xs[i], y1, z1), (xs[i + 1], y1, z1), wall_key, quad_uv)
    if "E" not in skip_sides:
        for j in range(ny):
            add_quad_uv(bm, uv_layer, (x1, ys[j], z0), (x1, ys[j + 1], z0),
                        (x1, ys[j + 1], z1), (x1, ys[j], z1), wall_key, quad_uv)
    if "W" not in skip_sides:
        for j in range(ny):
            add_quad_uv(bm, uv_layer, (x0, ys[j + 1], z0), (x0, ys[j], z0),
                        (x0, ys[j], z1), (x0, ys[j + 1], z1), wall_key, quad_uv)
    if not skip_top:
        add_quad_uv(bm, uv_layer, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), top_key, quad_uv)
    if not skip_bot:
        add_quad_uv(bm, uv_layer, (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), bot_key, quad_uv)


def add_jiageng_roof(bm, uv_layer, cx: float, cy: float, z_eave: float, sx: float, sy: float,
                     roof_h: float, overhang: float = 0.65, ridge_axis: str = "X",
                     hip_inset: float = 0.20, curved: bool = True, swallowtail: bool = True,
                     lod: int = 0):
    """
    Signature Xiamen University Jiageng hip-and-gable (Xieshan / 歇山顶) terracotta roof:
      - Concave-curved Minnan eaves (反宇) on LOD0 & LOD1
      - Explicit down-slope terracotta UV orientation (tile ribs ALWAYS run ridge-to-eave!)
      - Modular horizontal slope segmentation on long roofs (zero tile stretching!)
      - Crimson timber gable triangles, solid eave fascia & underside soffit (zero backface gaps!)
      - White stucco + warm red + cobalt swallowtail ridge beam & upturned horns on LOD0
    """
    ex = sx + 2.0 * overhang
    ey = sy + 2.0 * overhang

    # Eave fascia skirt & underside soffit (prevents any see-through underside under CS2 backface culling)
    fascia_h = 0.24
    add_box(bm, uv_layer, cx, cy, z_eave - fascia_h, z_eave, ex, ey,
            "GABLE_CRIMSON", top_key="ROOF_RED_TILE", bot_key="GRANITE_TRIM",
            skip_top=True, skip_bot=(lod >= 2))

    if ridge_axis == "Y":
        def tr(lx, ly, lz):
            return (cx - ly, cy + lx, lz)
        L, W = ey, ex
    else:
        def tr(lx, ly, lz):
            return (cx + lx, cy + ly, lz)
        L, W = ex, ey

    hl, hw = L * 0.5, W * 0.5
    r_hl = max(hl * (1.0 - hip_inset), 0.45)
    z_top = z_eave + roof_h

    # Split long roof slopes along ridge axis on LOD0 so roof tile scale stays crisp even on 90m dorms
    n_seg = max(1, int(math.ceil(L / 18.0))) if (lod == 0 and L > 20.0) else 1

    if curved and lod <= 1:
        mid_t = 0.52
        z_mid = z_eave + roof_h * 0.38  # Graceful Minnan concave flare (反宇)
        w_mid = hw * (1.0 - mid_t)
        l_mid = hl - (hl - r_hl) * mid_t

        # South & North slopes (segmented cleanly along U, down-slope along V!)
        for i in range(n_seg):
            t0 = i / n_seg
            t1 = (i + 1) / n_seg
            xb0 = -hl + 2.0 * hl * t0
            xb1 = -hl + 2.0 * hl * t1
            xm0 = -l_mid + 2.0 * l_mid * t0
            xm1 = -l_mid + 2.0 * l_mid * t1
            xt0 = -r_hl + 2.0 * r_hl * t0
            xt1 = -r_hl + 2.0 * r_hl * t1

            # South slope (lower band V: 0..0.52, upper band V: 0.52..1.0)
            add_quad_uv(bm, uv_layer, tr(xb0, -hw, z_eave), tr(xb1, -hw, z_eave),
                        tr(xm1, -w_mid, z_mid), tr(xm0, -w_mid, z_mid),
                        "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (1.0, 0.52), (0.0, 0.52)))
            add_quad_uv(bm, uv_layer, tr(xm0, -w_mid, z_mid), tr(xm1, -w_mid, z_mid),
                        tr(xt1, 0.0, z_top), tr(xt0, 0.0, z_top),
                        "ROOF_RED_TILE", ((0.0, 0.52), (1.0, 0.52), (1.0, 1.0), (0.0, 1.0)))

            # North slope (CCW looking from +Y: xb1 -> xb0 -> xm0 -> xm1)
            add_quad_uv(bm, uv_layer, tr(xb1, hw, z_eave), tr(xb0, hw, z_eave),
                        tr(xm0, w_mid, z_mid), tr(xm1, w_mid, z_mid),
                        "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (1.0, 0.52), (0.0, 0.52)))
            add_quad_uv(bm, uv_layer, tr(xm1, w_mid, z_mid), tr(xm0, w_mid, z_mid),
                        tr(xt0, 0.0, z_top), tr(xt1, 0.0, z_top),
                        "ROOF_RED_TILE", ((0.0, 0.52), (1.0, 0.52), (1.0, 1.0), (0.0, 1.0)))

        # West hip slope + crimson Xieshan gable triangle
        add_quad_uv(bm, uv_layer, tr(-hl, hw, z_eave), tr(-hl, -hw, z_eave),
                    tr(-l_mid, -w_mid, z_mid), tr(-l_mid, w_mid, z_mid),
                    "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (0.85, 0.55), (0.15, 0.55)))
        add_tri_uv(bm, uv_layer, tr(-l_mid, w_mid, z_mid), tr(-l_mid, -w_mid, z_mid),
                   tr(-r_hl, 0.0, z_top), "GABLE_CRIMSON", ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)))

        # East hip slope + crimson Xieshan gable triangle
        add_quad_uv(bm, uv_layer, tr(hl, -hw, z_eave), tr(hl, hw, z_eave),
                    tr(l_mid, w_mid, z_mid), tr(l_mid, -w_mid, z_mid),
                    "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (0.85, 0.55), (0.15, 0.55)))
        add_tri_uv(bm, uv_layer, tr(l_mid, -w_mid, z_mid), tr(l_mid, w_mid, z_mid),
                   tr(r_hl, 0.0, z_top), "GABLE_CRIMSON", ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)))
    else:
        # Clean 4-face crisp hipped silhouette for LOD2!
        add_quad_uv(bm, uv_layer, tr(-hl, -hw, z_eave), tr(hl, -hw, z_eave),
                    tr(r_hl, 0.0, z_top), tr(-r_hl, 0.0, z_top),
                    "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (0.85, 1.0), (0.15, 1.0)))
        add_quad_uv(bm, uv_layer, tr(hl, hw, z_eave), tr(-hl, hw, z_eave),
                    tr(-r_hl, 0.0, z_top), tr(r_hl, 0.0, z_top),
                    "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (0.85, 1.0), (0.15, 1.0)))
        add_tri_uv(bm, uv_layer, tr(-hl, hw, z_eave), tr(-hl, -hw, z_eave),
                   tr(-r_hl, 0.0, z_top), "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)))
        add_tri_uv(bm, uv_layer, tr(hl, -hw, z_eave), tr(hl, hw, z_eave),
                   tr(r_hl, 0.0, z_top), "ROOF_RED_TILE", ((0.0, 0.0), (1.0, 0.0), (0.5, 1.0)))

    # Main Ridge Beam + upturned Swallowtail horns (LOD0 & LOD1)
    if lod <= 1:
        rh = 0.50 if lod == 0 else 0.42
        rw = 0.38
        r_len = 2.0 * r_hl + 0.35
        if ridge_axis == "Y":
            add_box(bm, uv_layer, cx, cy, z_top - 0.08, z_top + rh, rw, r_len, "RIDGE_SWALLOWTAIL", top_key="GRANITE_TRIM")
        else:
            add_box(bm, uv_layer, cx, cy, z_top - 0.08, z_top + rh, r_len, rw, "RIDGE_SWALLOWTAIL", top_key="GRANITE_TRIM")
        if swallowtail and lod == 0 and L >= 9.0:
            for sgn in (-1.0, 1.0):
                p_in = tr(sgn * (r_hl - 0.25), 0.0, z_top + rh * 0.45)
                p_out = tr(sgn * (r_hl + 0.90), 0.0, z_top + rh + 0.52)
                mid_x = 0.5 * (p_in[0] + p_out[0])
                mid_y = 0.5 * (p_in[1] + p_out[1])
                add_box(bm, uv_layer, mid_x, mid_y, z_top + rh * 0.32, z_top + rh + 0.48,
                        0.90 if ridge_axis == "X" else 0.28,
                        0.28 if ridge_axis == "X" else 0.90,
                        "GRANITE_TRIM", top_key="GRANITE_TRIM")


def add_win_quad(bm_win, uv_win, p0, p1, p2, p3):
    """Outward-facing CS2 _Win parallax window quad (strictly 0..1 UVs, ZERO material!)."""
    vs = [bm_win.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm_win.faces.new(vs)
    f.normal_update()
    for loop, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
        loop[uv_win].uv = uv
    return f


def add_facade_windows(bm, uv_layer, bm_win, uv_win,
                       cx: float, cy: float, sx: float, sy: float,
                       z_floors: list[float], win_h: float = 1.65, win_w: float = 1.50,
                       bay_step: float = 4.0, sides=("S", "N", "E", "W"),
                       lod: int = 0, add_shutters: bool = True,
                       skip_center_ground_s: float = 0.0):
    """
    Place framed _Win parallax windows + lean outward-only 3D granite sills/lintels
    and crimson shutter trim (skips hidden back-faces against walls to stay super lean!).
    """
    x0, x1 = cx - sx * 0.5, cx + sx * 0.5
    y0, y1 = cy - sy * 0.5, cy + sy * 0.5
    off = 0.045  # Proud of wall -> zero Z-fighting in CS2

    for f_idx, zf in enumerate(z_floors):
        zb, zt = zf + 0.78, zf + 0.78 + win_h
        if "S" in sides or "N" in sides:
            usable_x = sx - 1.8
            n_bays = max(1, int(usable_x // bay_step)) if usable_x >= 1.6 else 1
            step_x = usable_x / max(n_bays, 1) if n_bays > 1 else bay_step
            eff_w = min(win_w, max(0.95, step_x * 0.46))
            span = (n_bays - 1) * min(bay_step, step_x)
            for i in range(n_bays):
                wx = cx - span * 0.5 + i * (span / max(n_bays - 1, 1)) if n_bays > 1 else cx
                hw = eff_w * 0.5
                if "S" in sides:
                    if not (f_idx == 0 and skip_center_ground_s > 0.0 and abs(wx - cx) < skip_center_ground_s * 0.55):
                        if bm_win is not None:
                            add_win_quad(bm_win, uv_win, (wx - hw, y0 - off, zb), (wx + hw, y0 - off, zb),
                                         (wx + hw, y0 - off, zt), (wx - hw, y0 - off, zt))
                        if lod == 0:
                            add_box(bm, uv_layer, wx, y0 - 0.10, zb - 0.14, zb, eff_w + 0.26, 0.20,
                                    "GRANITE_TRIM", skip_sides={"N"})
                            add_box(bm, uv_layer, wx, y0 - 0.09, zt, zt + 0.15, eff_w + 0.24, 0.18,
                                    "GRANITE_TRIM", skip_sides={"N"})
                            if add_shutters and step_x >= eff_w + 0.65:
                                add_box(bm, uv_layer, wx - hw - 0.15, y0 - 0.05, zb, zt, 0.24, 0.10,
                                        "CRIMSON_SHUTTER", skip_top=True, skip_bot=True, skip_sides={"N", "E"})
                                add_box(bm, uv_layer, wx + hw + 0.15, y0 - 0.05, zb, zt, 0.24, 0.10,
                                        "CRIMSON_SHUTTER", skip_top=True, skip_bot=True, skip_sides={"N", "W"})
                if "N" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (wx + hw, y1 + off, zb), (wx - hw, y1 + off, zb),
                                     (wx - hw, y1 + off, zt), (wx + hw, y1 + off, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, wx, y1 + 0.09, zb - 0.13, zb, eff_w + 0.22, 0.18,
                                "GRANITE_TRIM", skip_sides={"S"})

        if "E" in sides or "W" in sides:
            usable_y = sy - 1.8
            if usable_y < 1.3:
                continue
            n_bays = max(1, int(usable_y // bay_step))
            step_y = usable_y / max(n_bays, 1) if n_bays > 1 else bay_step
            eff_w = min(win_w, max(0.95, step_y * 0.46))
            span = (n_bays - 1) * min(bay_step, step_y)
            for i in range(n_bays):
                wy = cy - span * 0.5 + i * (span / max(n_bays - 1, 1)) if n_bays > 1 else cy
                hw = eff_w * 0.5
                if "E" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (x1 + off, wy - hw, zb), (x1 + off, wy + hw, zb),
                                     (x1 + off, wy + hw, zt), (x1 + off, wy - hw, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, x1 + 0.09, wy, zb - 0.13, zb, 0.18, eff_w + 0.22,
                                "GRANITE_TRIM", skip_sides={"W"})
                if "W" in sides:
                    if bm_win is not None:
                        add_win_quad(bm_win, uv_win, (x0 - off, wy + hw, zb), (x0 - off, wy - hw, zb),
                                     (x0 - off, wy - hw, zt), (x0 - off, wy + hw, zt))
                    if lod == 0:
                        add_box(bm, uv_layer, x0 - 0.09, wy, zb - 0.13, zb, 0.18, eff_w + 0.22,
                                "GRANITE_TRIM", skip_sides={"E"})


def add_veranda_balconies(bm, uv_layer, cx: float, y_front: float, width_x: float, depth_y: float,
                          z_floors: list[float], floor_h: float, bay_step: float = 4.4, lod: int = 0):
    """
    Authentic XMU south dorm veranda balconies (strictly inside building W envelope!):
    Per-bay granite balustrades + divider piers + shaded recessed gallery backing.
    """
    n_piers = max(2, int(round(width_x / bay_step)) + 1)
    dx = width_x / (n_piers - 1)
    x_start = cx - width_x * 0.5

    for zf in z_floors:
        # Projecting floor slab (with underside visible from below!)
        add_box(bm, uv_layer, cx, y_front - depth_y * 0.5, zf - 0.20, zf + 0.08,
                width_x + 0.16, depth_y, "GRANITE_TRIM", skip_bot=(lod >= 1), skip_sides={"N"})
        # Shaded recessed veranda wall backing
        if lod <= 1:
            add_box(bm, uv_layer, cx, y_front - 0.08, zf + 0.08, zf + floor_h - 0.22,
                    width_x - 0.30, 0.14, "BALCONY_RECESS", skip_top=True, skip_bot=True, skip_sides={"N"})
        if lod == 0:
            for i in range(n_piers - 1):
                bx = x_start + (i + 0.5) * dx
                add_box(bm, uv_layer, bx, y_front - depth_y + 0.13, zf + 0.08, zf + 1.08,
                        max(0.5, dx - 0.36), 0.22, "BALUSTRADE", top_key="GRANITE_TRIM")
            for i in range(n_piers):
                px = x_start + i * dx
                add_box(bm, uv_layer, px, y_front - depth_y * 0.5, zf + 0.08, zf + floor_h - 0.20,
                        0.38, depth_y - 0.06, "GRANITE_TRIM", skip_top=True, skip_bot=True)
        elif lod == 1:
            add_box(bm, uv_layer, cx, y_front - depth_y + 0.14, zf + 0.08, zf + 1.08,
                    width_x, 0.24, "BALUSTRADE", top_key="GRANITE_TRIM", seg_max=6.0)


def add_integrated_portico(bm, uv_layer, cx: float, y_front: float, width: float, depth: float,
                           height: float, lod: int = 0):
    """
    Grand granite Jiageng entrance portico strictly contained inside depth (placed inside footprint
    or protruding <= roof overhang so it NEVER violates safe clearance envelopes!).
    """
    # Granite steps
    add_box(bm, uv_layer, cx, y_front - depth * 0.5, 0.0, 0.50, width + 0.5, depth + 0.2,
            "GRANITE_PLINTH", top_key="GRANITE_TRIM")
    # Overhead canopy lintel
    add_box(bm, uv_layer, cx, y_front - depth * 0.5, height - 0.40, height, width + 0.35, depth + 0.15,
            "GRANITE_TRIM", skip_bot=False)
    if lod <= 1 and depth >= 1.1:
        add_jiageng_roof(bm, uv_layer, cx, y_front - depth * 0.5, height, width, max(depth - 0.25, 0.8),
                         min(1.5, depth * 0.85), overhang=0.22, swallowtail=False, lod=lod)
    # Classical square granite columns
    n_col = 4 if width >= 6.8 else 2
    for i in range(n_col):
        px = cx - width * 0.42 + i * (width * 0.84 / max(n_col - 1, 1))
        add_box(bm, uv_layer, px, y_front - depth + 0.28, 0.50, height - 0.40, 0.46, 0.46, "GRANITE_TRIM")
    # Crimson double entrance door
    add_box(bm, uv_layer, cx, y_front - 0.07, 0.50, min(height - 0.65, 3.2),
            min(width * 0.44, 3.4), 0.14, "CRIMSON_SHUTTER", skip_sides={"N"})


# ==============================================================================
# DETERMINISTIC DISTRICT MATERIAL & HEIGHT PALETTE
# ==============================================================================

def pick_palette(it: dict) -> tuple[str, str, float]:
    """
    Deterministic subtle architectural variety (lower_wall, upper_wall, height_mod)
    reflecting real Xiamen University district character using XMUJiagengTrim regions.
    """
    dist = it["district"]
    kit = it["kit_archetype"]
    r = det_hash_float(it["id"] + "_mat")
    rh = det_hash_float(it["id"] + "_ht")

    if kit == "Kit_AcademicComplex_L":
        return "GRANITE_ASHLAR", "CREAM_STUCCO", 1.0
    if kit == "Kit_AcademicHall_M":
        return ("GRANITE_ASHLAR", "GRANITE_ASHLAR", 0.96 + 0.12 * rh) if r < 0.65 else ("GRANITE_ASHLAR", "CREAM_STUCCO", 0.96 + 0.12 * rh)

    if dist in ("芙蓉/东苑片区", "石井片区", "南光/白城片区"):
        # Historic Minnan Red-Brick heritage districts!
        if r < 0.62:
            upper = "RED_BRICK_WALL"
        elif r < 0.86:
            upper = "CREAM_STUCCO"
        else:
            upper = "GRANITE_ASHLAR"
        lower = "RED_BRICK_WALL" if (kit in ("Kit_CampusVilla_XS", "Kit_CampusPavilion_S") and upper == "RED_BRICK_WALL") else "GRANITE_ASHLAR"
    elif dist in ("核心校园片区", "西区教学片区"):
        # Dignified granite & ivory core campus
        if r < 0.45:
            upper = "GRANITE_ASHLAR"
        elif r < 0.80:
            upper = "CREAM_STUCCO"
        else:
            upper = "RED_BRICK_WALL"
        lower = "GRANITE_ASHLAR"
    else:
        # North & Qinye hillside districts (Lingfeng, Danan, Jingxian, Lingyun, Qinye)
        if r < 0.42:
            upper = "CREAM_STUCCO"
        elif r < 0.78:
            upper = "RED_BRICK_WALL"
        else:
            upper = "GRANITE_ASHLAR"
        lower = "RED_BRICK_WALL" if (kit == "Kit_CampusVilla_XS" and upper == "RED_BRICK_WALL") else "GRANITE_ASHLAR"

    h_mod = 0.94 + 0.14 * rh
    return lower, upper, h_mod


# ==============================================================================
# 8 PARAMETRIC TIER 3 BUILDING BUILDERS (LOCAL COORDS, STRICTLY INSIDE L x W + ov)
# ==============================================================================

def build_parametric_building(bm, uv, bm_win, uv_win, pl: dict, lod: int):
    it = pl["it"]
    kit = it["kit_archetype"]
    L, W, ov = pl["L"], pl["W"], pl["ov"]
    lower_k, upper_k, h_mod = pick_palette(it)

    if kit == "Kit_AcademicComplex_L":
        _build_academic_complex_l(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, lod)
    elif kit == "Kit_AcademicHall_M":
        _build_academic_hall_m(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, h_mod, lod)
    elif kit == "Kit_CampusBlock_M":
        _build_campus_block_m(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, h_mod, lod)
    elif kit == "Kit_JiagengDormBar_L":
        _build_dorm_bar(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, floors=6, floor_h=2.85, roof_h=3.4, has_stair_towers=True, lod=lod)
    elif kit == "Kit_JiagengDormBar_M":
        fl = 6 if (L >= 55.0 or h_mod > 1.04) else 5
        _build_dorm_bar(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, floors=fl, floor_h=2.82, roof_h=3.2, has_stair_towers=False, lod=lod)
    elif kit == "Kit_JiagengDormBar_S":
        _build_dorm_bar(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, floors=4, floor_h=2.82, roof_h=2.9, has_stair_towers=False, lod=lod)
    elif kit == "Kit_CampusPavilion_S":
        _build_pavilion_s(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, h_mod, lod)
    else:  # Kit_CampusVilla_XS
        _build_villa_xs(bm, uv, bm_win, uv_win, L, W, ov, lower_k, upper_k, h_mod, it["area_m2"], lod)


def _build_academic_complex_l(bm, uv, bm_win, uv_win, L: float, W: float, ov: float,
                              lower_k: str, upper_k: str, lod: int):
    """5F U-court Jiageng Academic Complex, strictly inside L x W + ov."""
    spine_d = max(10.0, W * 0.44)
    wing_w = max(9.5, L * 0.27)
    wing_d = W - spine_d
    cy_spine = 0.5 * W - 0.5 * spine_d
    cy_wing = -0.5 * W + 0.5 * wing_d
    z_plinth, z_mid, z_top_s, z_top_w = 0.95, 7.6, 17.5, 16.0

    if lod == 2:
        add_box(bm, uv, 0.0, cy_spine, 0.0, z_top_s, L, spine_d, upper_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, cy_spine, z_top_s, L, spine_d, 4.0, overhang=ov, ridge_axis="X", lod=2)
        for sgn in (-1.0, 1.0):
            wx = sgn * (0.5 * L - 0.5 * wing_w)
            add_box(bm, uv, wx, cy_wing, 0.0, z_top_w, wing_w, wing_d, upper_k, skip_top=True)
            add_jiageng_roof(bm, uv, wx, cy_wing, z_top_w, wing_w, wing_d, 3.4, overhang=ov, ridge_axis="Y", lod=2)
        return

    # Main North Spine
    add_box(bm, uv, 0.0, cy_spine, 0.0, z_plinth, L + 0.28, spine_d + 0.28, "GRANITE_PLINTH", seg_max=16.0)
    add_box(bm, uv, 0.0, cy_spine, z_plinth, z_mid, L, spine_d, lower_k, skip_top=True, seg_max=16.0)
    add_box(bm, uv, 0.0, cy_spine, z_mid, z_top_s, L, spine_d, upper_k, skip_top=True, seg_max=16.0)
    add_box(bm, uv, 0.0, cy_spine, z_mid - 0.18, z_mid + 0.22, L + 0.42, spine_d + 0.42, "GRANITE_TRIM")
    add_jiageng_roof(bm, uv, 0.0, cy_spine, z_top_s, L, spine_d, 4.2, overhang=ov, ridge_axis="X", lod=lod)

    # Twin South Projecting Wings
    for sgn in (-1.0, 1.0):
        wx = sgn * (0.5 * L - 0.5 * wing_w)
        add_box(bm, uv, wx, cy_wing, 0.0, z_plinth, wing_w + 0.28, wing_d + 0.28, "GRANITE_PLINTH", seg_max=16.0)
        add_box(bm, uv, wx, cy_wing, z_plinth, z_mid, wing_w, wing_d, lower_k, skip_top=True, seg_max=16.0)
        add_box(bm, uv, wx, cy_wing, z_mid, z_top_w, wing_w, wing_d, upper_k, skip_top=True, seg_max=16.0)
        add_box(bm, uv, wx, cy_wing, z_mid - 0.18, z_mid + 0.22, wing_w + 0.36, wing_d + 0.36, "GRANITE_TRIM")
        add_jiageng_roof(bm, uv, wx, cy_wing, z_top_w, wing_w, wing_d, 3.6, overhang=ov, ridge_axis="Y", lod=lod)
        add_facade_windows(bm, uv, bm_win, uv_win, wx, cy_wing, wing_w, wing_d,
                           [1.1, 4.3, 7.9, 11.3], win_h=1.75, win_w=1.55, bay_step=4.0,
                           sides=("S", "E", "W"), lod=lod)

    # Central Grand Portico nestled inside the south U-courtyard!
    court_w = max(6.0, L - 2.0 * wing_w - 2.4)
    port_w = min(10.5, court_w * 0.72)
    port_d = min(3.0, wing_d * 0.45)
    add_integrated_portico(bm, uv, 0.0, cy_spine - 0.5 * spine_d, port_w, port_d, 4.5, lod=lod)

    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_spine, L, spine_d,
                       [1.1, 4.3, 7.9, 11.3, 14.3], win_h=1.75, win_w=1.55, bay_step=4.2,
                       sides=("N", "E", "W"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_spine, court_w, spine_d,
                       [4.3, 7.9, 11.3, 14.3], win_h=1.75, win_w=1.55, bay_step=4.2,
                       sides=("S",), lod=lod)


def _build_academic_hall_m(bm, uv, bm_win, uv_win, L: float, W: float, ov: float,
                           lower_k: str, upper_k: str, h_mod: float, lod: int):
    """4F-5F Jiageng Teaching Hall with raised central cross-pavilion (strictly inside L x W + ov)."""
    main_w = max(8.5, W * 0.84)
    pav_l = max(9.0, min(18.0, L * 0.36))
    z_plinth = 0.95
    z_top = 14.2 * h_mod
    z_pav = z_top + 1.55
    z_belt = 4.5

    if lod == 2:
        add_box(bm, uv, 0.0, 0.0, 0.0, z_top, L, main_w, upper_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, 0.0, z_top, L, main_w, 3.8, overhang=ov, ridge_axis="X", lod=2)
        add_box(bm, uv, 0.0, 0.0, 0.0, z_pav, pav_l, W, lower_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, 0.0, z_pav, pav_l, W, 3.4, overhang=ov, ridge_axis="Y", lod=2)
        return

    # Main Hall Body
    add_box(bm, uv, 0.0, 0.0, 0.0, z_plinth, L + 0.28, main_w + 0.28, "GRANITE_PLINTH", seg_max=16.0)
    add_box(bm, uv, 0.0, 0.0, z_plinth, z_belt, L, main_w, lower_k, skip_top=True, seg_max=16.0)
    add_box(bm, uv, 0.0, 0.0, z_belt, z_top, L, main_w, upper_k, skip_top=True, seg_max=16.0)
    add_box(bm, uv, 0.0, 0.0, z_belt - 0.18, z_belt + 0.20, L + 0.40, main_w + 0.40, "GRANITE_TRIM")
    add_jiageng_roof(bm, uv, 0.0, 0.0, z_top, L, main_w, 3.9, overhang=ov, ridge_axis="X", lod=lod)

    # Raised Central Cross-Pavilion (strictly fills W, recessed portico tucked beneath!)
    pav_d = max(main_w + 1.2, W - 1.2)
    add_box(bm, uv, 0.0, 0.0, 0.0, z_plinth, pav_l + 0.28, pav_d + 0.28, "GRANITE_PLINTH")
    add_box(bm, uv, 0.0, 0.0, z_plinth, z_pav, pav_l, pav_d, lower_k, skip_top=True, seg_max=14.0)
    add_jiageng_roof(bm, uv, 0.0, 0.0, z_pav, pav_l, pav_d, 3.6, overhang=ov, ridge_axis="Y", lod=lod)

    # South Entrance Portico strictly within remaining 0.5*(W - pav_d) + 0.45*ov
    port_d = max(0.9, 0.5 * (W - pav_d) + 0.35 * ov)
    port_w = min(9.0, pav_l * 0.65)
    add_integrated_portico(bm, uv, 0.0, -0.5 * pav_d, port_w, port_d, 4.4, lod=lod)

    n_fl = 4 if z_top < 15.2 else 5
    fh = (z_top - z_plinth - 0.4) / n_fl
    z_floors = [z_plinth + 0.2 + i * fh for i in range(n_fl)]

    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, 0.0, L, main_w, z_floors,
                       win_h=min(1.75, fh * 0.55), win_w=1.55, bay_step=4.2, sides=("E", "W"), lod=lod)
    wing_span = max(3.5, 0.5 * (L - pav_l) - 1.2)
    for sgn in (-1.0, 1.0):
        wx_c = sgn * (0.5 * pav_l + 0.5 * wing_span + 0.4)
        add_facade_windows(bm, uv, bm_win, uv_win, wx_c, 0.0, wing_span, main_w, z_floors,
                           win_h=min(1.75, fh * 0.55), win_w=1.50, bay_step=4.0, sides=("S", "N"), lod=lod)
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, 0.0, pav_l - 1.2, pav_d, z_floors[1:],
                       win_h=min(1.75, fh * 0.55), win_w=1.50, bay_step=3.8, sides=("S", "N"), lod=lod)


def _build_campus_block_m(bm, uv, bm_win, uv_win, L: float, W: float, ov: float,
                          lower_k: str, upper_k: str, h_mod: float, lod: int):
    """4F-5F Mixed Granite & Stucco/Brick Academic Block with pilasters & integrated portico."""
    port_d = min(1.6, W * 0.11)
    body_w = W - port_d
    cy_body = 0.5 * port_d  # Shift north so south entrance portico fits 100% inside W!
    z_plinth = 0.88
    z_belt = 4.2
    z_top = 13.2 * h_mod
    roof_h = min(3.8, max(2.8, body_w * 0.22))

    if lod == 2:
        add_box(bm, uv, 0.0, cy_body, 0.0, z_top, L, body_w, upper_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, cy_body, z_top, L, body_w, roof_h, overhang=ov, ridge_axis="X", lod=2)
        return

    add_box(bm, uv, 0.0, cy_body, 0.0, z_plinth, L + 0.26, body_w + 0.26, "GRANITE_PLINTH", seg_max=15.0)
    add_box(bm, uv, 0.0, cy_body, z_plinth, z_belt, L, body_w, lower_k, skip_top=True, seg_max=15.0)
    add_box(bm, uv, 0.0, cy_body, z_belt, z_top, L, body_w, upper_k, skip_top=True, seg_max=15.0)
    add_box(bm, uv, 0.0, cy_body, z_belt - 0.16, z_belt + 0.20, L + 0.38, body_w + 0.38, "GRANITE_TRIM")
    add_jiageng_roof(bm, uv, 0.0, cy_body, z_top, L, body_w, roof_h, overhang=ov, ridge_axis="X", lod=lod)

    # Vertical granite pilasters on LOD0
    if lod == 0:
        n_pil = max(3, int(round(L / 7.5)) + 1)
        for i in range(n_pil):
            px = -0.5 * L + 0.3 + i * ((L - 0.6) / max(n_pil - 1, 1))
            add_box(bm, uv, px, cy_body - 0.5 * body_w - 0.08, z_plinth, z_top, 0.48, 0.18, "GRANITE_TRIM", skip_sides={"N"})
            add_box(bm, uv, px, cy_body + 0.5 * body_w + 0.08, z_plinth, z_top, 0.48, 0.18, "GRANITE_TRIM", skip_sides={"S"})

    port_w = min(7.2, L * 0.32)
    add_integrated_portico(bm, uv, 0.0, cy_body - 0.5 * body_w, port_w, port_d, 4.1, lod=lod)

    n_fl = 4 if z_top < 14.5 else 5
    fh = (z_top - z_plinth - 0.3) / n_fl
    z_floors = [z_plinth + 0.15 + i * fh for i in range(n_fl)]
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_body, L, body_w, z_floors,
                       win_h=min(1.65, fh * 0.54), win_w=1.45, bay_step=4.0,
                       sides=("S", "N", "E", "W"), lod=lod, skip_center_ground_s=port_w)


def _build_dorm_bar(bm, uv, bm_win, uv_win, L: float, W: float, ov: float,
                    lower_k: str, upper_k: str, floors: int, floor_h: float,
                    roof_h: float, has_stair_towers: bool, lod: int):
    """4F-6F Classic XMU Jiageng Dormitory Bar with recessed south veranda balconies strictly inside W."""
    balc_d = min(1.55, max(1.0, W * 0.15))
    body_w = max(4.2, W - balc_d)
    cy_body = 0.5 * balc_d  # Shift main slab slightly north so south balconies sit strictly within [-W/2, +W/2]
    z_plinth = 0.85
    z_belt = z_plinth + floor_h
    z_top = z_plinth + floors * floor_h

    if lod == 2:
        add_box(bm, uv, 0.0, 0.0, 0.0, z_top, L, W, upper_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, 0.0, z_top, L, W, roof_h, overhang=ov, ridge_axis="X", hip_inset=0.14, lod=2)
        return

    add_box(bm, uv, 0.0, cy_body, 0.0, z_plinth, L + 0.24, body_w + 0.24, "GRANITE_PLINTH", seg_max=16.0)
    add_box(bm, uv, 0.0, cy_body, z_plinth, z_belt, L, body_w, lower_k, skip_top=True, seg_max=16.0)
    add_box(bm, uv, 0.0, cy_body, z_belt, z_top, L, body_w, upper_k, skip_top=True, seg_max=16.0)
    add_box(bm, uv, 0.0, cy_body, z_belt - 0.15, z_belt + 0.18, L + 0.34, body_w + 0.34, "GRANITE_TRIM")
    if upper_k == "RED_BRICK_WALL":
        add_box(bm, uv, 0.0, cy_body, z_top - 0.34, z_top, L + 0.34, body_w + 0.34, "GRANITE_TRIM")

    # Continuous sunny south dorm balconies (floors 2..N)
    floors_balc = [z_plinth + f * floor_h for f in range(1, floors)]
    add_veranda_balconies(bm, uv, 0.0, cy_body - 0.5 * body_w, max(3.0, L - 1.4), balc_d,
                          floors_balc, floor_h, bay_step=4.5, lod=lod)

    # Shallow north stairwell accent bays (protrusion <= 0.65 * ov so strictly inside eave envelope!)
    if has_stair_towers and lod <= 1 and L >= 36.0:
        st_d = min(0.45, ov * 0.65)
        for sgn in (-1.0, 1.0):
            add_box(bm, uv, sgn * L * 0.28, cy_body + 0.5 * body_w + 0.5 * st_d, 0.0, z_top + 0.2,
                    4.6, st_d, "GRANITE_ASHLAR", skip_sides={"S"})

    add_jiageng_roof(bm, uv, 0.0, 0.0, z_top, L, W, roof_h, overhang=ov, ridge_axis="X",
                     hip_inset=max(0.10, min(0.22, W / max(L, 1.0))), lod=lod)

    z_win = [z_plinth + 0.15 + f * floor_h for f in range(floors)]
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_body, L, body_w, z_win,
                       win_h=1.52, win_w=1.42, bay_step=4.2, sides=("N", "E", "W"), lod=lod, add_shutters=False)
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_body, max(2.8, L - 2.4), body_w, z_win,
                       win_h=1.58, win_w=1.50, bay_step=4.5, sides=("S",), lod=lod, add_shutters=False)


def _build_pavilion_s(bm, uv, bm_win, uv_win, L: float, W: float, ov: float,
                      lower_k: str, upper_k: str, h_mod: float, lod: int):
    """3F Historic Red-Brick & White Granite Faculty Hall with quoins & front colonnade."""
    port_d = min(1.5, W * 0.14)
    body_w = W - port_d
    cy_body = 0.5 * port_d
    z_plinth = 0.80
    z_belt = 3.7
    z_top = 9.6 * h_mod
    roof_h = min(3.3, max(2.5, body_w * 0.28))

    if lod == 2:
        add_box(bm, uv, 0.0, cy_body, 0.0, z_top, L, body_w, upper_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, cy_body, z_top, L, body_w, roof_h, overhang=ov, ridge_axis="X", hip_inset=0.24, lod=2)
        return

    add_box(bm, uv, 0.0, cy_body, 0.0, z_plinth, L + 0.24, body_w + 0.24, "GRANITE_PLINTH")
    if lower_k != upper_k:
        add_box(bm, uv, 0.0, cy_body, z_plinth, z_belt, L, body_w, lower_k, skip_top=True, seg_max=14.0)
        add_box(bm, uv, 0.0, cy_body, z_belt, z_top, L, body_w, upper_k, skip_top=True, seg_max=14.0)
    else:
        add_box(bm, uv, 0.0, cy_body, z_plinth, z_top, L, body_w, upper_k, skip_top=True, seg_max=14.0)
    add_box(bm, uv, 0.0, cy_body, z_belt - 0.14, z_belt + 0.16, L + 0.34, body_w + 0.34, "GRANITE_TRIM")

    # White granite corner quoins on LOD0
    if lod == 0:
        for qx in (-0.5 * L, 0.5 * L):
            for qy in (cy_body - 0.5 * body_w, cy_body + 0.5 * body_w):
                add_box(bm, uv, qx, qy, z_plinth, z_top, 0.55, 0.55, "GRANITE_TRIM")

    port_w = min(5.4, L * 0.36)
    add_integrated_portico(bm, uv, 0.0, cy_body - 0.5 * body_w, port_w, port_d, 3.7, lod=lod)
    add_jiageng_roof(bm, uv, 0.0, cy_body, z_top, L, body_w, roof_h, overhang=ov, ridge_axis="X", hip_inset=0.24, lod=lod)

    fh = (z_top - z_plinth - 0.2) / 3.0
    z_floors = [z_plinth + 0.1 + i * fh for i in range(3)]
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_body, L, body_w, z_floors,
                       win_h=min(1.52, fh * 0.54), win_w=1.35, bay_step=3.8,
                       sides=("S", "N", "E", "W"), lod=lod, skip_center_ground_s=port_w)


def _build_villa_xs(bm, uv, bm_win, uv_win, L: float, W: float, ov: float,
                    lower_k: str, upper_k: str, h_mod: float, area_m2: float, lod: int):
    """2F-3F Minnan Faculty Villa / Cottage with charming front colonnaded porch."""
    port_d = min(1.35, W * 0.16)
    body_w = max(3.6, W - port_d)
    cy_body = 0.5 * port_d
    z_plinth = 0.70
    floors = 3 if (area_m2 >= 135.0 and h_mod > 1.01) else 2
    fh = 2.95 * (0.95 + 0.10 * (h_mod - 0.94) / 0.14)
    z_top = z_plinth + floors * fh
    roof_h = min(3.1, max(2.1, body_w * 0.34))

    if lod == 2:
        add_box(bm, uv, 0.0, cy_body, 0.0, z_top, L, body_w, upper_k, skip_top=True)
        add_jiageng_roof(bm, uv, 0.0, cy_body, z_top, L, body_w, roof_h, overhang=ov, ridge_axis="X", hip_inset=0.22, lod=2)
        return

    add_box(bm, uv, 0.0, cy_body, 0.0, z_plinth, L + 0.22, body_w + 0.22, "GRANITE_PLINTH")
    if lower_k != upper_k:
        add_box(bm, uv, 0.0, cy_body, z_plinth, z_plinth + fh, L, body_w, lower_k, skip_top=True, seg_max=14.0)
        add_box(bm, uv, 0.0, cy_body, z_plinth + fh, z_top, L, body_w, upper_k, skip_top=True, seg_max=14.0)
    else:
        add_box(bm, uv, 0.0, cy_body, z_plinth, z_top, L, body_w, upper_k, skip_top=True, seg_max=14.0)
    add_box(bm, uv, 0.0, cy_body, z_plinth + fh - 0.12, z_plinth + fh + 0.14, L + 0.30, body_w + 0.30, "GRANITE_TRIM")

    port_w = min(5.4, L * 0.52)
    add_integrated_portico(bm, uv, 0.0, cy_body - 0.5 * body_w, port_w, port_d, min(3.6, z_plinth + fh), lod=lod)
    add_jiageng_roof(bm, uv, 0.0, 0.0, z_top, L, W, roof_h, overhang=ov, ridge_axis="X", hip_inset=0.22, lod=lod)

    z_floors = [z_plinth + 0.1 + i * fh for i in range(floors)]
    add_facade_windows(bm, uv, bm_win, uv_win, 0.0, cy_body, L, body_w, z_floors,
                       win_h=min(1.45, fh * 0.52), win_w=1.25, bay_step=3.6,
                       sides=("S", "N", "E", "W"), lod=lod, add_shutters=(L >= 8.5),
                       skip_center_ground_s=port_w)


# ==============================================================================
# CLUSTER MESH ASSEMBLY, TEXTURE COPY, FBX EXPORT & QA VALIDATION
# ==============================================================================

def merge_local_bmesh_into_world(dst_bm, dst_uv, src_bm, src_uv, cx: float, cy: float, ang: float):
    """Rigidly transform local-space bmesh (proper det=+1 Z-rotation + XY translation) into cluster bmesh."""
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


def audit_mesh_integrity(name: str, bm, is_win: bool = False) -> dict:
    """Strictly verify zero NaNs, zero N-gons, zero degenerate faces, exact Z_min, and lot bounds."""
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
    assert bad_ngons == 0, f"{name}: Found {bad_ngons} N-gon faces!"
    assert degen == 0, f"{name}: Found {degen} degenerate zero-area faces!"
    bounds = {
        "verts": len(bm.verts),
        "faces": len(bm.faces),
        "x_min": round(min(xs), 2), "x_max": round(max(xs), 2),
        "y_min": round(min(ys), 2), "y_max": round(max(ys), 2),
        "z_min": round(min(zs), 3), "z_max": round(max(zs), 2),
    }
    assert bounds["x_min"] >= -LOT_HALF_W and bounds["x_max"] <= LOT_HALF_W, f"{name} X out of lot: {bounds}"
    assert bounds["y_min"] >= -LOT_HALF_D and bounds["y_max"] <= LOT_HALF_D, f"{name} Y out of lot: {bounds}"
    if not is_win:
        assert abs(bounds["z_min"]) < 1e-4, f"{name} Z_min must be 0.00m, got {bounds['z_min']}"
    return bounds


def copy_and_verify_2k_textures(asset_name: str, out_dir: Path) -> int:
    """Copy full 2048x2048 5-map Jiageng PBR master and assert pure black (0,0,0) Emissive!"""
    out_dir.mkdir(parents=True, exist_ok=True)
    for suf in TEX_SUFFIXES:
        src = TRIM_SRC_DIR / f"XMUJiagengTrim_{suf}.png"
        dst = out_dir / f"{asset_name}_{suf}.png"
        assert src.is_file(), f"Missing master trim texture: {src}"
        shutil.copy2(src, dst)

    # Verify pure black (0,0,0) Emissive via fast numpy foreach_get (plus external PIL validation!)
    import numpy as np
    emis_path = out_dir / f"{asset_name}_Emissive.png"
    img = bpy.data.images.load(str(emis_path), check_existing=False)
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    max_rgb = float(buf.reshape(-1, 4)[:, :3].max())
    assert (w, h) == (2048, 2048), f"{asset_name}_Emissive expected 2048x2048, got {(w, h)}"
    assert max_rgb == 0.0, f"{asset_name}_Emissive MUST be pure black (0,0,0), got max={max_rgb}"
    return 0


def make_material(name: str, bc_path: Path, nm_path: Path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tbc = nt.nodes.new("ShaderNodeTexImage")
    tbc.image = bpy.data.images.load(str(bc_path), check_existing=True)
    tbc.location = (-500, 220)
    nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])

    tnm = nt.nodes.new("ShaderNodeTexImage")
    tnm.image = bpy.data.images.load(str(nm_path), check_existing=True)
    tnm.image.colorspace_settings.name = "Non-Color"
    tnm.location = (-500, -120)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.72
    nmap.location = (-220, -120)
    nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.68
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
        apply_scale_options='FBX_SCALE_NONE',  # Mandatory CS2 1:1 scale rule!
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
    (out_dir / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf8")


# ==============================================================================
# CYCLES SINGLE-SIDED BACKFACE-CULLED QA RENDERING (4 MANDATORY VIEWS)
# ==============================================================================

def render_qa_previews(bp_data: dict, cluster_objs: dict[str, dict], mats: list):
    """
    Render 4 Cycles Backface-Culled QA PNGs into 02_Blender_Models/P3_Tier3_Clusters/previews/.
    Wires Backfacing -> Transparent BSDF on EVERY cluster material so any inverted face
    immediately exposes a glaring hole!
    """
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Enable strict single-sided Backface Culling on all cluster materials
    for mat in mats:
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

    # 2. Temporary reflective dark-glass preview material on _Win ONLY for QA renders (FBXs already exported with 0 mats!)
    win_qa_mat = bpy.data.materials.new("QA_Win_Preview")
    win_qa_mat.use_nodes = True
    wbsdf = win_qa_mat.node_tree.nodes["Principled BSDF"]
    wbsdf.inputs["Base Color"].default_value = (0.06, 0.13, 0.22, 1.0)
    wbsdf.inputs["Roughness"].default_value = 0.10
    wbsdf.inputs["Metallic"].default_value = 0.30
    w_nt = win_qa_mat.node_tree
    w_geom = w_nt.nodes.new("ShaderNodeNewGeometry")
    w_tr = w_nt.nodes.new("ShaderNodeBsdfTransparent")
    w_mix = w_nt.nodes.new("ShaderNodeMixShader")
    w_nt.links.new(w_geom.outputs["Backfacing"], w_mix.inputs["Fac"])
    w_nt.links.new(wbsdf.outputs["BSDF"], w_mix.inputs[1])
    w_nt.links.new(w_tr.outputs["BSDF"], w_mix.inputs[2])
    w_nt.links.new(w_mix.outputs["Shader"], w_nt.nodes["Material Output"].inputs["Surface"])
    for cinfo in cluster_objs.values():
        cinfo["win"].data.materials.append(win_qa_mat)

    # 3. Campus Ground Plane + Lot Frame + Soft Flat Footprint Markers for Reserved Tier 1/2/Upgrade Zones
    qa_props = []

    bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 0, -0.08))
    g_outer = bpy.context.active_object
    gmat = bpy.data.materials.new("QA_OuterGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.28, 0.36, 0.26, 1.0)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.96
    g_outer.data.materials.append(gmat)
    qa_props.append(g_outer)

    # Exact 832x736m Campus Lot Base Pad
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, -0.04))
    lot_pad = bpy.context.active_object
    lot_pad.scale = (832.0, 736.0, 1.0)
    lmat = bpy.data.materials.new("QA_LotPad")
    lmat.use_nodes = True
    lmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.52, 0.44, 1.0)
    lmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    lot_pad.data.materials.append(lmat)
    qa_props.append(lot_pad)

    # South Coastal Road & Sea Guide
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -388, -0.03))
    road = bpy.context.active_object
    road.scale = (1100.0, 32.0, 1.0)
    rmat = bpy.data.materials.new("QA_Road")
    rmat.use_nodes = True
    rmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.15, 0.17, 1.0)
    road.data.materials.append(rmat)
    qa_props.append(road)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, -560, -0.05))
    sea = bpy.context.active_object
    sea.scale = (1600.0, 310.0, 1.0)
    smat = bpy.data.materials.new("QA_Sea")
    smat.use_nodes = True
    smat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.14, 0.39, 0.52, 1.0)
    smat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.25
    sea.data.materials.append(smat)
    qa_props.append(sea)

    # Flat subtle blueprint markers for reserved Tier 1 / Tier 2 / Upgrade slots (shows zero collisions & clear reserved zones!)
    from mathutils import geometry
    bm_res = bmesh.new()
    bm_wat = bmesh.new()
    bm_std = bmesh.new()
    for it in bp_data["items"]:
        if it["pack"] == "Base" and it["tier"] == 3:
            continue
        pts = to_blender_poly(it["poly_cs2"])
        target_bm = bm_wat if it["kind"] == "water" else (bm_std if it["kind"] == "stadium" else bm_res)
        loop_2d = [Vector((x, y, 0.0)) for x, y in pts]
        tris = geometry.tessellate_polygon([loop_2d])
        z_pad = 0.14 if it["kind"] == "water" else (0.18 if it["kind"] == "stadium" else 0.22)
        vs = [target_bm.verts.new((x, y, z_pad)) for x, y in pts]
        for i0, i1, i2 in tris:
            p0, p1, p2 = pts[i0], pts[i1], pts[i2]
            cz = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])
            if abs(cz) < 1e-6:
                continue
            if cz < 0:
                i1, i2 = i2, i1
            try:
                target_bm.faces.new((vs[i0], vs[i1], vs[i2]))
            except ValueError:
                pass

    for nm, bmx, col in [
        ("QA_ReservedFootprints", bm_res, (0.34, 0.36, 0.38, 1.0)),
        ("QA_ReservedWater",      bm_wat, (0.12, 0.48, 0.62, 1.0)),
        ("QA_ReservedStadiums",   bm_std, (0.20, 0.44, 0.26, 1.0)),
    ]:
        m = bpy.data.meshes.new(nm)
        bmx.to_mesh(m)
        bmx.free()
        o = bpy.data.objects.new(nm, m)
        bpy.context.scene.collection.objects.link(o)
        mm = bpy.data.materials.new(nm + "_Mat")
        mm.use_nodes = True
        mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col
        mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
        o.data.materials.append(mm)
        qa_props.append(o)

    # 4. Sun + Sky + Camera + Cycles
    sun_d = bpy.data.lights.new("QA_Sun", type='SUN')
    sun_d.energy = 4.0
    sun_d.angle = math.radians(1.1)
    sun = bpy.data.objects.new("QA_Sun", sun_d)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(46), math.radians(12), math.radians(-38))

    world = bpy.data.worlds.new("QA_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.64, 0.79, 0.95, 1.0)
    bg.inputs["Strength"].default_value = 0.90

    cam_d = bpy.data.cameras.new("QA_Cam")
    cam = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = 'PNG'

    def aim(loc, tgt, lens=36.0):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        cam_d.type = 'PERSP'
        cam_d.lens = lens
        cam_d.clip_end = 6000.0

    # Ensure all 4 clusters' LOD0 + _Win are visible, LOD1/LOD2 hidden
    for cinfo in cluster_objs.values():
        cinfo["lod0"].hide_render = False
        cinfo["win"].hide_render = False
        cinfo["lod1"].hide_render = True
        cinfo["lod2"].hide_render = True

    # Render 1: Full 832x736 Campus Aerial (South-West arrival angle showing all 4 clusters + reserved Tier 1/2/Upgrade footprints!)
    aim((-490, -760, 410), (75, -15, 10), lens=35.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t3_01_all_4_clusters_aerial.png")
    bpy.ops.render.render(write_still=True)

    # Render 2: Oblique closeup of XMUTier3North + XMUTier3CoreEast (Danan/Jingxian/Lingyun/Lingfeng + Qinye dorms!)
    aim((-60, 85, 88), (145, 255, 10), lens=38.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t3_02_north_core_closeup.png")
    bpy.ops.render.render(write_still=True)

    # Render 3: Oblique closeup of XMUTier3FurongShijing + XMUTier3NanguangBaicheng (red-brick Furong/Shijing/Baicheng + full AcademicComplexL!)
    aim((55, -455, 102), (282, -165, 10), lens=34.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t3_03_furong_shijing_baicheng_closeup.png")
    bpy.ops.render.render(write_still=True)

    # Render 4: Side-by-side LOD0 / LOD1 / LOD2 comparison of representative cluster XMUTier3NanguangBaicheng (20 bldgs, 7 archetypes!)
    for cname, cinfo in cluster_objs.items():
        cinfo["lod0"].hide_render = True
        cinfo["win"].hide_render = True
        cinfo["lod1"].hide_render = True
        cinfo["lod2"].hide_render = True
    for qp in qa_props:
        qp.hide_render = True

    # Clean studio floor for LOD comparison
    bpy.ops.mesh.primitive_plane_add(size=2200, location=(235, -232, -0.02))
    studio_floor = bpy.context.active_object
    sf_mat = bpy.data.materials.new("QA_StudioFloor")
    sf_mat.use_nodes = True
    sf_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.48, 0.43, 1.0)
    sf_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.92
    studio_floor.data.materials.append(sf_mat)

    rep = cluster_objs["XMUTier3NanguangBaicheng"]
    # Shift LOD0 left (-175m), LOD1 center (0m), LOD2 right (+175m) strictly for QA comparison!
    rep["lod0"].hide_render = False
    rep["win"].hide_render = False
    rep["lod1"].hide_render = False
    rep["lod2"].hide_render = False
    rep["lod0"].location = (-175.0, 0.0, 0.0)
    rep["win"].location  = (-175.0, 0.0, 0.0)
    rep["lod1"].location = (   0.0, 0.0, 0.0)
    rep["lod2"].location = ( 175.0, 0.0, 0.0)

    aim((235, -735, 240), (235, -232, 8), lens=32.0)
    scene.render.filepath = str(PREVIEW_DIR / "p3t3_04_lods_comparison.png")
    bpy.ops.render.render(write_still=True)
    print(f"[QA] Rendered all 4 backface-culled QA PNGs to {PREVIEW_DIR}")


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================

def main():
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    bp_data = json.loads(BLUEPRINT_JSON.read_text(encoding="utf8"))

    # 1. Compute exact OBBs & Zero-Collision Safe Placements for all 135 Tier 3 buildings
    placements, placement_audit = solve_safe_placements(bp_data)

    # Verify cluster district partition sums to exact 135 buildings
    assigned_ids = set()
    cluster_items: dict[str, list[dict]] = {}
    for cname, dset, expected_n in CLUSTERS:
        sub = [pl for pl in placements.values() if pl["it"]["district"] in dset]
        sub.sort(key=lambda pl: pl["it"]["id"])
        assert len(sub) == expected_n, f"{cname}: expected {expected_n} bldgs, got {len(sub)}"
        for pl in sub:
            assert pl["it"]["id"] not in assigned_ids, f"Duplicate assignment: {pl['it']['id']}"
            assigned_ids.add(pl["it"]["id"])
        cluster_items[cname] = sub
    assert len(assigned_ids) == 135, f"Expected 135 assigned buildings, got {len(assigned_ids)}"

    # 2. Reset Blender scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)

    cluster_objs: dict[str, dict] = {}
    mats: list = []
    report: dict[str, dict] = {}

    for cname, _dset, expected_n in CLUSTERS:
        out_dir = PROJ_ROOT / cname
        emis_max = copy_and_verify_2k_textures(cname, out_dir)
        mat = make_material(cname, out_dir / f"{cname}_BaseColor.png", out_dir / f"{cname}_Normal.png")
        mats.append(mat)

        # Assemble LOD0 + _Win, LOD1, LOD2 in world campus coords (object origin strictly at (0,0,0)!)
        bm0 = bmesh.new(); uv0 = bm0.loops.layers.uv.new("UVMap")
        bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new("UVMap")
        bm1 = bmesh.new(); uv1 = bm1.loops.layers.uv.new("UVMap")
        bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new("UVMap")

        for pl in cluster_items[cname]:
            # LOD0 + _Win
            l_bm0 = bmesh.new(); l_uv0 = l_bm0.loops.layers.uv.new("UVMap")
            l_bmw = bmesh.new(); l_uvw = l_bmw.loops.layers.uv.new("UVMap")
            build_parametric_building(l_bm0, l_uv0, l_bmw, l_uvw, pl, lod=0)
            merge_local_bmesh_into_world(bm0, uv0, l_bm0, l_uv0, pl["cx"], pl["cy"], pl["ang"])
            merge_local_bmesh_into_world(bmw, uvw, l_bmw, l_uvw, pl["cx"], pl["cy"], pl["ang"])
            l_bm0.free(); l_bmw.free()

            # LOD1
            l_bm1 = bmesh.new(); l_uv1 = l_bm1.loops.layers.uv.new("UVMap")
            build_parametric_building(l_bm1, l_uv1, None, None, pl, lod=1)
            merge_local_bmesh_into_world(bm1, uv1, l_bm1, l_uv1, pl["cx"], pl["cy"], pl["ang"])
            l_bm1.free()

            # LOD2
            l_bm2 = bmesh.new(); l_uv2 = l_bm2.loops.layers.uv.new("UVMap")
            build_parametric_building(l_bm2, l_uv2, None, None, pl, lod=2)
            merge_local_bmesh_into_world(bm2, uv2, l_bm2, l_uv2, pl["cx"], pl["cy"], pl["ang"])
            l_bm2.free()

        # Audit geometry & CS2 hard budgets BEFORE creating Blender meshes!
        b0 = audit_mesh_integrity(cname, bm0, is_win=False)
        bw = audit_mesh_integrity(f"{cname}_Win", bmw, is_win=True)
        b1 = audit_mesh_integrity(f"{cname}_LOD1", bm1, is_win=False)
        b2 = audit_mesh_integrity(f"{cname}_LOD2", bm2, is_win=False)

        assert b0["verts"] < 55000, f"{cname} LOD0 verts={b0['verts']} exceeds 55,000 cap!"
        lod1_pct = b1["faces"] / max(b0["faces"], 1) * 100.0
        lod2_pct = b2["faces"] / max(b0["faces"], 1) * 100.0
        assert lod1_pct < 48.0, f"{cname} LOD1 ratio={lod1_pct:.1f}% exceeds 48%!"
        assert lod2_pct < 12.0, f"{cname} LOD2 ratio={lod2_pct:.1f}% exceeds 12%!"

        # Create Blender Mesh Objects at origin (0, 0, 0)
        def make_obj(obj_name: str, bm_src, material=None):
            m = bpy.data.meshes.new(obj_name + "_Mesh")
            bm_src.to_mesh(m)
            bm_src.free()
            o = bpy.data.objects.new(obj_name, m)
            o.location = (0.0, 0.0, 0.0)
            if material is not None:
                o.data.materials.append(material)
            bpy.context.scene.collection.objects.link(o)
            return o

        o0 = make_obj(cname, bm0, mat)
        ow = make_obj(f"{cname}_Win", bmw, None)
        o1 = make_obj(f"{cname}_LOD1", bm1, mat)
        o2 = make_obj(f"{cname}_LOD2", bm2, mat)

        assert len(o0.data.materials) == 1 and o0.data.materials[0].name == cname
        assert len(ow.data.materials) == 0, f"{cname}_Win MUST have 0 materials!"
        assert len(o1.data.materials) == 1 and o1.data.materials[0].name == cname
        assert len(o2.data.materials) == 1 and o2.data.materials[0].name == cname

        # Export all 4 CS2 FBX files at world origin (0, 0, 0)
        export_cs2_fbx(o0, out_dir / f"{cname}.fbx")
        export_cs2_fbx(ow, out_dir / f"{cname}_Win.fbx")
        export_cs2_fbx(o1, out_dir / f"{cname}_LOD1.fbx")
        export_cs2_fbx(o2, out_dir / f"{cname}_LOD2.fbx")
        write_settings_json(cname, out_dir)

        cluster_objs[cname] = {"lod0": o0, "win": ow, "lod1": o1, "lod2": o2}
        report[cname] = {
            "buildings": expected_n,
            "bounds_x": [b0["x_min"], b0["x_max"]],
            "bounds_y": [b0["y_min"], b0["y_max"]],
            "bounds_z": [b0["z_min"], b0["z_max"]],
            "lod0_verts": b0["verts"],
            "lod0_faces": b0["faces"],
            "win_faces": bw["faces"],
            "win_mats": len(ow.data.materials),
            "lod1_faces": b1["faces"],
            "lod1_pct": round(lod1_pct, 1),
            "lod2_faces": b2["faces"],
            "lod2_pct": round(lod2_pct, 1),
            "emis_max": emis_max,
        }
        print(
            f"[CLUSTER] {cname:24s} | n={expected_n:2d} | "
            f"LOD0={b0['verts']:5d}v/{b0['faces']:5d}f | _Win={bw['faces']:4d}q (0 mat) | "
            f"LOD1={b1['faces']:4d}f ({lod1_pct:4.1f}%) | LOD2={b2['faces']:3d}f ({lod2_pct:4.1f}%) | "
            f"Z=[{b0['z_min']:.2f}..{b0['z_max']:.1f}] | emis_max={emis_max}"
        )

    # Save clean origin-centered Master .blend BEFORE adding Cycles QA backface-culling debug overrides!
    for cinfo in cluster_objs.values():
        cinfo["lod1"].hide_viewport = True
        cinfo["lod1"].hide_render = True
        cinfo["lod2"].hide_viewport = True
        cinfo["lod2"].hide_render = True

    blend_out = BLEND_DIR / "P3_Tier3_Clusters_Master.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    print(f"[SAVED] {blend_out}")

    # Print JSON summary block for downstream spec & verification
    print("=== METRICS_JSON_BEGIN ===")
    print(json.dumps({"placement_audit": placement_audit, "clusters": report}, indent=2, ensure_ascii=False))
    print("=== METRICS_JSON_END ===")

    # Render all 4 Cycles Single-Sided Backface-Culled QA Previews
    render_qa_previews(bp_data, cluster_objs, mats)


if __name__ == "__main__":
    main()
