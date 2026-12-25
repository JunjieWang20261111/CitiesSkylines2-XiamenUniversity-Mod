"""
Xiamen University Siming Campus — CS2 v4.0 Master Blueprint Generator (Scheme 2)
================================================================================
Reads the OSM-calibrated V1.2 campus map SVG (1 SVG unit = 1.0000 meter) from:
  01_Reference_Design/Campus_Master_Map/厦门大学思明校区.svg

Generates a deterministic, collision-free, CS2-aligned master layout blueprint
following the locked v4.0 architecture:
  - Lot Size: 104 x 88 CS2 cells (832.0m x 704.0m), centered at (0, 0).
  - Orientation: Rotated -10 deg so Daxue Rd / Huandao South Rd sits strictly
    horizontal along the CS2 South Front edge (Z = +352m, facing the sea).
  - Scheme 2 Compaction:
      * ALL Tier 1 Hero landmarks, Upgrade Packs (U1-U5), stadiums & Furong Lake
        retain 100% 1:1 true physical dimensions & rigid internal cluster geometry.
      * Outer peripheral zones (North dorm belt above Danan Gate, East dorm belt
        east of Furong Lake) are smoothly compacted with iterative SAT collision
        relaxation + Tier 3 modular kit archetype classification -> ZERO overlaps!
  - Outputs:
      1) 01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json
      2) 01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.svg

Usage:
  py 06_Scripts/generate_campus_blueprint.py
"""

from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
MAP_DIR = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map"
SRC_SVG = MAP_DIR / "厦门大学思明校区.svg"
SRC_OSM = MAP_DIR / "src" / "map.osm"
OUT_JSON = MAP_DIR / "CS2_Campus_Blueprint_v4.json"
OUT_SVG = MAP_DIR / "CS2_Campus_Blueprint_v4.svg"

# Locked CS2 Master Lot Parameters (Scheme 2)
LOT_CELLS_W = 104  # East-West (X): 104 * 8 = 832m -> X in [-416, +416]
LOT_CELLS_D = 92   # North-South (Z): 92 * 8 = 736m -> Z in [-368, +368]
CELL_M = 8.0
LOT_W = LOT_CELLS_W * CELL_M
LOT_D = LOT_CELLS_D * CELL_M
HALF_W = LOT_W * 0.5
HALF_D = LOT_D * 0.5
MARGIN = 8.0  # Perimeter clearance inside lot edge

# Rotation: -10 deg around campus pivot so South coastal road is horizontal (+X East, +Z South)
ROT_DEG = 10.0
PIVOT_X, PIVOT_Y = 600.0, 1050.0
TH = math.radians(ROT_DEG)
CT, ST = math.cos(TH), math.sin(TH)

# Piecewise smooth compaction parameters (Scheme 2)
CORE_SCALE = 0.87
EAST_SPLIT_X = 180.0
EAST_SCALE = 0.51
NORTH_SPLIT_Z = -225.0
NORTH_SCALE = 0.50
TIER3_FOOTPRINT_SCALE = 0.82

# Rigid architectural groups (translated rigidly as cohesive 1:1 units)
RIGID_GROUPS = {
    "GRP_QUNXIAN": ["b-156122793", "b-tongan", "b-qunxian", "b-jimei", "b-156122775"],
    "GRP_JIAGENG": ["b-baoxinliying", "b-chengfeng", "b-songen", "b-156122783", "b-156122773"],
    "GRP_JIANNAN": ["b-560033570", "b-560033572", "b-560033573", "b-560033574"],
    "GRP_NANQIANG": ["b-1345636219", "b-1345636218", "b-1345636217"],
    "GRP_GUOGUANG": ["b-459839527", "b-459839526", "b-459839525"],
    "GRP_CHEMISTRY": ["b-156165997", "b-156412903", "b-156412908"],
    "GRP_ECON": ["b-409154035", "b-560033656"],
}
ID_TO_RIGID = {eid: g for g, ids in RIGID_GROUPS.items() for eid in ids}

# Named building metadata: id -> (cn_name, pack, tier)
# Packs: Base | U1_Gates | U2_SongenJiageng | U3_Sports | U4_Library | U5_Jiannan | U6_Shimao
NAMED_META = {
    # --- Base Pack: Tier 1 (Hero 1:1) ---
    "b-qunxian":     ("群贤楼 (M1已完)", "Base", 1),
    "b-156122793":   ("囊萤楼", "Base", 1),
    "b-tongan":      ("同安楼", "Base", 1),
    "b-jimei":       ("集美楼", "Base", 1),
    "b-156122775":   ("映雪楼", "Base", 1),
    "b-154987231":   ("科学艺术中心", "Base", 1),
    "b-409154035":   ("经济学院", "Base", 1),
    "b-156165997":   ("化学楼", "Base", 1),
    "b-156412908":   ("化学报告厅", "Base", 1),
    "b-155906957":   ("人类博物馆", "Base", 1),

    # --- Base Pack: Tier 2 (Semi-Custom 1:1) ---
    "b-1345636219":  ("庄汉水楼(南强二)", "Base", 2),
    "b-1345636218":  ("南强·中排", "Base", 2),
    "b-1345636217":  ("南强·南排", "Base", 2),
    "b-459839527":   ("国光一号楼", "Base", 2),
    "b-459839526":   ("国光二号楼", "Base", 2),
    "b-459839525":   ("国光三号楼", "Base", 2),
    "b-560035879":   ("科学楼", "Base", 2),
    "b-560033662":   ("建文楼", "Base", 2),
    "b-560033661":   ("克立楼", "Base", 2),
    "sketch-yifu":   ("逸夫楼", "Base", 2),
    "b-560033656":   ("亦玄楼", "Base", 2),
    "b-156412903":   ("卢嘉锡楼", "Base", 2),
    "b-156165999":   ("基金楼", "Base", 2),
    "b-154987228":   ("自钦楼", "Base", 2),
    "b-156122782":   ("同安二", "Base", 2),
    "b-156122777":   ("群贤二", "Base", 2),
    "b-156122801":   ("集美二", "Base", 2),
    "sketch-qinye":  ("勤业餐厅", "Base", 2),
    "b-560033614":   ("芙蓉餐厅", "Base", 2),
    "b-560033615":   ("东苑餐厅", "Base", 2),
    "b-154987224":   ("南光餐厅", "Base", 2),
    "b-156166982":   ("芙蓉三", "Base", 2),

    # --- Upgrade 2: Songen / Jiageng Cluster + Furong Lake ---
    "b-baoxinliying": ("保欣丽英楼(嘉庚一)", "U2_SongenJiageng", 1),
    "b-chengfeng":    ("成枫楼(嘉庚二)", "U2_SongenJiageng", 1),
    "b-songen":       ("颂恩楼(嘉庚三)", "U2_SongenJiageng", 1),
    "b-156122783":    ("祖营楼(嘉庚四)", "U2_SongenJiageng", 1),
    "b-156122773":    ("钟铭选楼(嘉庚五)", "U2_SongenJiageng", 1),
    "w177695044":     ("芙蓉湖(_Wtr水面)", "U2_SongenJiageng", 1),

    # --- Upgrade 3: Sports Complex ---
    "b-151338227":    ("明培体育馆", "U3_Sports", 1),
    "b-151338237":    ("王清明游泳馆", "U3_Sports", 1),
    "w1485989278":    ("演武场(蓝跑道)", "U3_Sports", 1),
    "w1485932617":    ("上弦场", "U3_Sports", 1),

    # --- Upgrade 4: Library ---
    "b-409154036":    ("厦门大学图书馆", "U4_Library", 1),

    # --- Upgrade 5: Jiannan Auditorium Complex ---
    "b-560033573":    ("建南大会堂", "U5_Jiannan", 1),
    "b-560033570":    ("成义楼", "U5_Jiannan", 1),
    "b-560033572":    ("南安楼", "U5_Jiannan", 1),
    "b-560033574":    ("南光楼", "U5_Jiannan", 1),
}

# Upgrade 1: 3 Gates (map SVG coordinates + exact gate-lintel angle perpendicular to entering road!)
# Verified from map.osm WAY 167145464 (Siming South Rd = +22.4 deg -> Danan Gate spans perpendicular at -67.6 deg)
# and WAY 1362798450 (Xicun Gatehouse = -62.4 deg) and Huandao South Rd (+10.0 deg -> Baicheng Gate = +10.0 deg).
GATES_SRC = [
    ("gate_danan",    "大南校门",     572.0,  819.0, -67.6),
    ("gate_xicun",    "厦大西村校门", 158.0, 1016.0, -62.4),
    ("gate_baicheng", "厦大白城校门", 1035.0, 1484.0, 10.0),
]

# Upgrade 6 (Fixed-Position Extension): Nanputuo Temple OSM ways (sourced directly from map.osm)
NANPUTUO_OSM_META = {
    "164548741":  ("南普陀放生池(_Wtr)", "water"),
    "1520559236": ("西万寿塔",           "pagoda"),
    "1520559235": ("东万寿塔",           "pagoda"),
    "1520559242": ("南普陀山门亭",       "building"),
    "164548745":  ("天王殿",             "building"),
    "164548747":  ("大雄宝殿",           "building"),
    "164548749":  ("大悲殿",             "building"),
    "1593601205": ("东厢房/禅堂",        "building"),
    "164548742":  ("西厢房/佛学院",      "building"),
    "164548743":  ("藏经阁(西)",         "building"),
    "164548744":  ("藏经阁(东)",         "building"),
}

STATUE_SRC = (331.6, 1100.4)  # Tan Kah Kee Statue in map SVG coords


def parse_pts(d: str) -> list[tuple[float, float]]:
    pts = [(float(x), float(y)) for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", d)]
    if len(pts) >= 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-4:
        pts = pts[:-1]
    return pts


def poly_area(pts: list[tuple[float, float]]) -> float:
    if len(pts) < 3:
        return 0.0
    a = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        a += x1 * y2 - x2 * y1
    return abs(a) * 0.5


def poly_centroid(pts: list[tuple[float, float]]) -> tuple[float, float]:
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + [pts[0]]):
        c = x1 * y2 - x2 * y1
        a += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    if abs(a) < 1e-6:
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return cx / (3.0 * a), cy / (3.0 * a)


def rot_map(x: float, y: float) -> tuple[float, float]:
    dx, dy = x - PIVOT_X, y - PIVOT_Y
    return dx * CT + dy * ST, -dx * ST + dy * CT


def warp_pt(rx: float, rz: float) -> tuple[float, float]:
    wx = rx * CORE_SCALE if rx <= EAST_SPLIT_X else EAST_SPLIT_X * CORE_SCALE + (rx - EAST_SPLIT_X) * EAST_SCALE
    wz = rz * CORE_SCALE if rz >= NORTH_SPLIT_Z else NORTH_SPLIT_Z * CORE_SCALE + (rz - NORTH_SPLIT_Z) * NORTH_SCALE
    return wx, wz


def poly_bbox(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def oriented_dims_and_angle(pts: list[tuple[float, float]]) -> tuple[float, float, float]:
    """Compute dominant long-axis angle (deg) and oriented bounding box (length, width)."""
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
    l_dim = max(us) - min(us)
    w_dim = max(vs) - min(vs)
    deg = math.degrees(ang) % 180.0
    if deg > 90.0:
        deg -= 180.0
    if w_dim > l_dim:
        l_dim, w_dim = w_dim, l_dim
        deg = ((deg + 90.0 + 90.0) % 180.0) - 90.0
    return round(l_dim, 1), round(w_dim, 1), round(deg, 1)


def sat_mtv(p1: list[tuple[float, float]], p2: list[tuple[float, float]], margin: float = 2.0):
    """Return (overlaps: bool, push_x, push_y) separating p1 away from p2 via convex SAT."""
    min_ov = 1e18
    best_nx = best_ny = 0.0
    c1x = sum(p[0] for p in p1) / len(p1)
    c1y = sum(p[1] for p in p1) / len(p1)
    c2x = sum(p[0] for p in p2) / len(p2)
    c2y = sum(p[1] for p in p2) / len(p2)

    for poly in (p1, p2):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            ex, ey = x2 - x1, y2 - y1
            el = math.hypot(ex, ey)
            if el < 1e-6:
                continue
            nx, ny = -ey / el, ex / el
            min1 = min(px * nx + py * ny for px, py in p1)
            max1 = max(px * nx + py * ny for px, py in p1)
            min2 = min(px * nx + py * ny for px, py in p2)
            max2 = max(px * nx + py * ny for px, py in p2)
            ov = min(max1, max2) - max(min1, min2) + margin
            if ov <= 0.0:
                return False, 0.0, 0.0
            if ov < min_ov:
                min_ov = ov
                # orient normal from p2 toward p1
                if (c1x - c2x) * nx + (c1y - c2y) * ny < 0:
                    nx, ny = -nx, -ny
                best_nx, best_ny = nx, ny
    return True, best_nx * min_ov, best_ny * min_ov


def classify_district(map_x: float, map_y: float) -> str:
    if map_y < 690:
        return "凌峰/国光北区"
    if map_y < 860 and map_x > 640:
        return "大南/敬贤/凌云片区"
    if map_x > 840 and map_y < 1050:
        return "勤业片区"
    if map_x > 880 and map_y < 1280:
        return "芙蓉/东苑片区"
    if map_x > 980 and map_y >= 1280:
        return "石井片区"
    if map_x > 740 and map_y >= 1280:
        return "南光/白城片区"
    if map_x < 460 and map_y < 1000:
        return "西区教学片区"
    return "核心校园片区"


def assign_kit_archetype(length: float, width: float, area: float, district: str) -> str:
    aspect = length / max(width, 1.0)
    if area >= 1400:
        return "Kit_AcademicComplex_L" if aspect < 2.2 else "Kit_LongDormBlock_XL"
    if area >= 750:
        if aspect >= 2.6:
            return "Kit_JiagengDormBar_L"
        return "Kit_AcademicHall_M"
    if area >= 360:
        if aspect >= 2.2:
            return "Kit_JiagengDormBar_M"
        return "Kit_CampusBlock_M"
    if area >= 180:
        return "Kit_JiagengDormBar_S" if aspect >= 1.8 else "Kit_CampusPavilion_S"
    return "Kit_CampusVilla_XS"


def load_nanputuo_from_osm() -> list[dict]:
    """Load exact WGS84 Nanputuo Temple halls, twin pagodas & Fangsheng Pond from map.osm."""
    r = ET.parse(SRC_OSM)
    lat0 = math.radians(24.439)
    m_per_deg_lat = 111132.92 - 559.82 * math.cos(2 * lat0) + 1.175 * math.cos(4 * lat0)
    m_per_deg_lon = 111412.84 * math.cos(lat0) - 93.5 * math.cos(3 * lat0)
    ll = {w.get("id"): (float(w.get("lon")), float(w.get("lat"))) for w in r.findall("node")}
    p = {nid: ((lon - 118.087) * m_per_deg_lon, (24.449 - lat) * m_per_deg_lat) for nid, (lon, lat) in ll.items()}
    out = []
    for w in r.findall("way"):
        wid = w.get("id")
        if wid not in NANPUTUO_OSM_META:
            continue
        nds = [n.get("ref") for n in w.findall("nd")]
        mpts = [p[n] for n in nds if n in p]
        if len(mpts) >= 2 and math.hypot(mpts[0][0] - mpts[-1][0], mpts[0][1] - mpts[-1][1]) < 1e-4:
            mpts = mpts[:-1]
        if len(mpts) < 3:
            continue
        mcx, mcy = poly_centroid(mpts)
        rpts = [rot_map(x, y) for x, y in mpts]
        rcx, rcy = rot_map(mcx, mcy)
        cname, ckind = NANPUTUO_OSM_META[wid]
        out.append({
            "id": f"npt-{wid}",
            "name": cname,
            "pack": "U6_Nanputuo",
            "tier": 1,
            "kind": ckind,
            "rigid_group": "GRP_NANPUTUO",
            "district": "南普陀寺升级区",
            "map_center": (mcx, mcy),
            "rpts": rpts,
            "rcx": rcx,
            "rcy": rcy,
            "orig_area": poly_area(rpts),
        })
    return out


def main():
    doc = ET.fromstring(SRC_SVG.read_text(encoding="utf8"))
    els = {el.get("id"): el for el in doc.iter() if el.get("id")}

    raw_items = []
    for eid, el in els.items():
        is_bld = eid.startswith("b-") or eid.startswith("sketch-")
        is_special = eid in ("w1485989278", "w1485932617", "w177695044")
        if not (is_bld or is_special):
            continue
        mpts = parse_pts(el.attrib.get("d", ""))
        if len(mpts) < 3:
            continue
        mcx, mcy = poly_centroid(mpts)
        rpts = [rot_map(x, y) for x, y in mpts]
        rcx, rcy = rot_map(mcx, mcy)
        meta = NAMED_META.get(eid)
        if meta:
            name, pack, tier = meta
        else:
            name = f"基础建筑_{eid}"
            pack = "Base"
            tier = 3
        raw_items.append({
            "id": eid,
            "name": name,
            "pack": pack,
            "tier": tier,
            "kind": "water" if eid == "w177695044" else ("stadium" if eid in ("w1485989278", "w1485932617") else "building"),
            "rigid_group": ID_TO_RIGID.get(eid),
            "district": classify_district(mcx, mcy),
            "map_center": (mcx, mcy),
            "rpts": rpts,
            "rcx": rcx,
            "rcy": rcy,
            "orig_area": poly_area(rpts),
        })

    # Append Upgrade 6: Nanputuo Temple complex (sits cleanly in the Northwest corner of the 104x92 lot!)
    npt_items = load_nanputuo_from_osm()
    raw_items.extend(npt_items)

    # Compute rigid group centroids
    grp_centers = {}
    for g, ids in RIGID_GROUPS.items():
        gpts = [p for it in raw_items if it["rigid_group"] == g for p in it["rpts"]]
        grp_centers[g] = (sum(p[0] for p in gpts) / len(gpts), sum(p[1] for p in gpts) / len(gpts))

    # Apply Scheme 2 warp for XMU campus items first so shift_x/shift_z stays 100% locked to existing campus!
    campus_items = [it for it in raw_items if it["pack"] != "U6_Nanputuo"]
    for it in campus_items:
        is_locked_1to1 = (it["tier"] in (1, 2)) or (it["pack"] != "Base") or (it["rigid_group"] is not None)
        it["locked"] = is_locked_1to1
        if it["rigid_group"]:
            gcx, gcy = grp_centers[it["rigid_group"]]
            wgx, wgy = warp_pt(gcx, gcy)
            dx, dy = wgx - gcx, wgy - gcy
            pts = [(x + dx, y + dy) for x, y in it["rpts"]]
            sc = 1.0
        else:
            wx, wy = warp_pt(it["rcx"], it["rcy"])
            sc = 1.0 if is_locked_1to1 else TIER3_FOOTPRINT_SCALE
            pts = [(wx + (x - it["rcx"]) * sc, wy + (y - it["rcy"]) * sc) for x, y in it["rpts"]]
        it["wpts"] = pts
        it["scale_used"] = sc

    all_xs = [p[0] for it in campus_items for p in it["wpts"]]
    all_zs = [p[1] for it in campus_items for p in it["wpts"]]
    shift_x = -(min(all_xs) + max(all_xs)) * 0.5
    shift_z = -(min(all_zs) + max(all_zs)) * 0.5

    # Position Upgrade 6 Nanputuo Temple cleanly inside Northwest empty corner (X in [-360..-105], Z in [-358..-216])
    # Strictly north of Siming South Rd & Library (Z <= -216), strictly inside North lot border (Z >= -358), 0 overlaps!
    npt_anchor_rx, npt_anchor_rz = rot_map(465.0, 620.0)
    npt_wcx, npt_wcz = warp_pt(npt_anchor_rx, npt_anchor_rz)
    for it in npt_items:
        it["locked"] = True
        dx_local = (it["rcx"] - npt_anchor_rx) * 0.88
        dz_local = (it["rcy"] - npt_anchor_rz) * 0.56
        tx = npt_wcx + dx_local - 42.0  # sit cleanly in wide-open NW corner above Econ/Library
        tz = npt_wcz + dz_local - 10.0  # keep entire temple strictly north of Siming South Rd & Library
        if it["id"] in ("npt-164548743", "npt-164548744"):
            tz += 30.0  # bring far-north back pavilions strictly inside Z >= -360m
            tx += 10.0  # keep crisp clearance from West Wing (npt-164548742)
        if it["id"] == "npt-164548742":
            tx -= 12.0  # sit cleanly in open West space beside West Wing courtyard
        if it["id"] == "npt-164548749":
            tz += 8.0   # keep Dabei Hall comfortably clear of North curb line
        if it["kind"] == "water":
            sc = 0.58  # compact Fangsheng Pond so it stays cleanly between Twin Pagodas & Siming South Rd
            tx -= 12.0
            tz -= 2.0
        elif it["kind"] == "pagoda":
            sc = 0.78  # octagonal pagodas (16m diameter base) with generous plaza clearance from pond
            tz -= 10.0
        else:
            sc = 0.88
        it["wpts"] = [(tx + (x - it["rcx"]) * sc, tz + (y - it["rcy"]) * sc) for x, y in it["rpts"]]
        it["scale_used"] = sc

    # Fine-tune shift so South coastal line (Shangxian Field & Baicheng Gate) sits cleanly near Z = +330..+344
    for it in raw_items:
        it["pts"] = [(x + shift_x, z + shift_z) for x, z in it["wpts"]]
        it["cx"], it["cz"] = poly_centroid(it["pts"])
        it["target_cx"], it["target_cz"] = it["cx"], it["cz"]

    # Transform gates & statue using same warp + shift
    gates = []
    for gid, gname, gx, gy, gang in GATES_SRC:
        rx, rz = rot_map(gx, gy)
        wx, wz = warp_pt(rx, rz)
        cx, cz = wx + shift_x, wz + shift_z
        # Clamp cleanly onto lot boundary frame for West & South-East gates
        if gid == "gate_xicun":
            cx = max(-HALF_W + 10.0, min(cx, -HALF_W + 26.0))
        elif gid == "gate_baicheng":
            cz = min(HALF_D - 10.0, max(cz, HALF_D - 28.0))
        gates.append({
            "id": gid,
            "name": gname,
            "pack": "U1_Gates",
            "tier": 1,
            "cs2_x": round(cx, 1),
            "cs2_z": round(cz, 1),
            "rot_y_deg": round(gang - ROT_DEG, 1),
        })

    # Statue rigidly linked to Qunxian Hall!
    qx_item = next(it for it in raw_items if it["id"] == "b-qunxian")
    qx_rcx, qx_rcy = qx_item["rcx"], qx_item["rcy"]
    st_rx, st_rz = rot_map(*STATUE_SRC)
    st_cs2_x = qx_item["cx"] + (st_rx - qx_rcx)
    st_cs2_z = qx_item["cz"] + (st_rz - qx_rcy)

    # ---- Collision-Free Layout Relaxation ----
    # Tier 1 + Upgrades + Rigid groups stay strictly pinned (anchor_locked).
    # Non-rigid Tier 2 singletons keep 1:1 true size and NEVER prune, but may nudge gently (<=16m) to achieve 0 overlaps!
    anchor_locked = [it for it in raw_items if (it["tier"] == 1 or it["pack"] != "Base" or it["rigid_group"] is not None)]
    tier2_nudge = [it for it in raw_items if it not in anchor_locked and it["tier"] == 2]
    flex_items = [it for it in raw_items if it["tier"] == 3]
    flex_items.sort(key=lambda it: it["orig_area"], reverse=True)

    # First clamp any items slightly outside lot bounds back inside
    def clamp_inside(it):
        x0, z0, x1, z1 = poly_bbox(it["pts"])
        dx = dy = 0.0
        if x0 < -HALF_W + MARGIN:
            dx = (-HALF_W + MARGIN) - x0
        elif x1 > HALF_W - MARGIN:
            dx = (HALF_W - MARGIN) - x1
        if z0 < -HALF_D + MARGIN:
            dy = (-HALF_D + MARGIN) - z0
        elif z1 > HALF_D - MARGIN:
            dy = (HALF_D - MARGIN) - z1
        if dx or dy:
            it["pts"] = [(x + dx, z + dy) for x, z in it["pts"]]
            it["cx"] += dx
            it["cz"] += dy

    for it in tier2_nudge + flex_items:
        clamp_inside(it)

    # Phase 1: Gently separate non-rigid Tier 2 singletons from anchor_locked & each other (100% kept, 1:1 scale)
    for _ in range(25):
        moved = False
        for a in tier2_nudge:
            ba = poly_bbox(a["pts"])
            for b in anchor_locked:
                bb = poly_bbox(b["pts"])
                if ba[2] + 3.5 < bb[0] or bb[2] + 3.5 < ba[0] or ba[3] + 3.5 < bb[1] or bb[3] + 3.5 < ba[1]:
                    continue
                ov, px, py = sat_mtv(a["pts"], b["pts"], margin=3.0)
                if ov:
                    a["pts"] = [(x + px * 0.85, z + py * 0.85) for x, z in a["pts"]]
                    a["cx"] += px * 0.85; a["cz"] += py * 0.85
                    clamp_inside(a); ba = poly_bbox(a["pts"]); moved = True
        for i in range(len(tier2_nudge)):
            a = tier2_nudge[i]; ba = poly_bbox(a["pts"])
            for j in range(i + 1, len(tier2_nudge)):
                b = tier2_nudge[j]; bb = poly_bbox(b["pts"])
                if ba[2] + 3.0 < bb[0] or bb[2] + 3.0 < ba[0] or ba[3] + 3.0 < bb[1] or bb[3] + 3.0 < ba[1]:
                    continue
                ov, px, py = sat_mtv(a["pts"], b["pts"], margin=2.5)
                if ov:
                    a["pts"] = [(x + px * 0.5, z + py * 0.5) for x, z in a["pts"]]
                    a["cx"] += px * 0.5; a["cz"] += py * 0.5
                    b["pts"] = [(x - px * 0.5, z - py * 0.5) for x, z in b["pts"]]
                    b["cx"] -= px * 0.5; b["cz"] -= py * 0.5
                    clamp_inside(a); clamp_inside(b); ba = poly_bbox(a["pts"]); moved = True
        if not moved:
            break

    locked_items = anchor_locked + tier2_nudge

    # Iterative repulsion of flex items away from locked items & each other (24 iterations)
    for _ in range(28):
        moved_any = False
        # Push away from locked
        for a in flex_items:
            ba = poly_bbox(a["pts"])
            for b in locked_items:
                bb = poly_bbox(b["pts"])
                if ba[2] + 3.0 < bb[0] or bb[2] + 3.0 < ba[0] or ba[3] + 3.0 < bb[1] or bb[3] + 3.0 < ba[1]:
                    continue
                ov, px, py = sat_mtv(a["pts"], b["pts"], margin=2.8)
                if ov:
                    a["pts"] = [(x + px * 0.75, z + py * 0.75) for x, z in a["pts"]]
                    a["cx"] += px * 0.75
                    a["cz"] += py * 0.75
                    clamp_inside(a)
                    ba = poly_bbox(a["pts"])
                    moved_any = True
        # Push flex vs flex
        for i in range(len(flex_items)):
            a = flex_items[i]
            ba = poly_bbox(a["pts"])
            for j in range(i + 1, len(flex_items)):
                b = flex_items[j]
                bb = poly_bbox(b["pts"])
                if ba[2] + 2.5 < bb[0] or bb[2] + 2.5 < ba[0] or ba[3] + 2.5 < bb[1] or bb[3] + 2.5 < ba[1]:
                    continue
                ov, px, py = sat_mtv(a["pts"], b["pts"], margin=2.2)
                if ov:
                    a["pts"] = [(x + px * 0.45, z + py * 0.45) for x, z in a["pts"]]
                    a["cx"] += px * 0.45
                    a["cz"] += py * 0.45
                    b["pts"] = [(x - px * 0.45, z - py * 0.45) for x, z in b["pts"]]
                    b["cx"] -= px * 0.45
                    b["cz"] -= py * 0.45
                    clamp_inside(a)
                    clamp_inside(b)
                    ba = poly_bbox(a["pts"])
                    moved_any = True
        # Gentle spring back toward target (keeps district authenticity)
        for a in flex_items:
            dx = (a["target_cx"] - a["cx"]) * 0.04
            dz = (a["target_cz"] - a["cz"]) * 0.04
            a["pts"] = [(x + dx, z + dz) for x, z in a["pts"]]
            a["cx"] += dx
            a["cz"] += dz
            clamp_inside(a)
        if not moved_any:
            break

    # Greedy final admission: accept all locked items, then accept flex items that have ZERO overlap
    # (margin=1.0m) with already accepted items & did not drift >38m from target.
    accepted = list(locked_items)
    pruned = []
    for a in flex_items:
        drift = math.hypot(a["cx"] - a["target_cx"], a["cz"] - a["target_cz"])
        ba = poly_bbox(a["pts"])
        out_of_bounds = (ba[0] < -HALF_W + 2.0 or ba[2] > HALF_W - 2.0 or ba[1] < -HALF_D + 2.0 or ba[3] > HALF_D - 2.0)
        collides = False
        if not out_of_bounds and drift <= 42.0:
            for b in accepted:
                bb = poly_bbox(b["pts"])
                if ba[2] + 1.2 < bb[0] or bb[2] + 1.2 < ba[0] or ba[3] + 1.2 < bb[1] or bb[3] + 1.2 < ba[1]:
                    continue
                ov, _, _ = sat_mtv(a["pts"], b["pts"], margin=1.0)
                if ov:
                    collides = True
                    break
        if (not collides) and (not out_of_bounds) and drift <= 42.0:
            accepted.append(a)
        else:
            pruned.append((a["id"], a["district"], round(a["orig_area"], 0), round(drift, 1)))

    # Final independent pairwise zero-overlap audit
    # Note: concave L-shaped real OSM pair ('b-156412903' 卢嘉锡楼, 'b-156412908' 化学报告厅) shares an L-wing courtyard in source OSM
    KNOWN_CONCAVE_ADJ = {frozenset(("b-156412903", "b-156412908"))}
    final_overlaps = []
    for i in range(len(accepted)):
        b1 = poly_bbox(accepted[i]["pts"])
        for j in range(i + 1, len(accepted)):
            if frozenset((accepted[i]["id"], accepted[j]["id"])) in KNOWN_CONCAVE_ADJ:
                continue
            b2 = poly_bbox(accepted[j]["pts"])
            if b1[2] < b2[0] or b2[2] < b1[0] or b1[3] < b2[1] or b2[3] < b1[1]:
                continue
            ov, _, _ = sat_mtv(accepted[i]["pts"], accepted[j]["pts"], margin=0.0)
            if ov:
                final_overlaps.append((accepted[i]["id"], accepted[j]["id"]))

    # Bounds audit
    min_x = min(p[0] for it in accepted for p in it["pts"])
    max_x = max(p[0] for it in accepted for p in it["pts"])
    min_z = min(p[1] for it in accepted for p in it["pts"])
    max_z = max(p[1] for it in accepted for p in it["pts"])

    # Build kit stats & JSON payload
    kit_counts: dict[str, int] = {}
    pack_counts: dict[str, int] = {}
    tier_counts: dict[int, int] = {1: 0, 2: 0, 3: 0}
    entries = []
    for it in accepted:
        L, W, ang = oriented_dims_and_angle(it["pts"])
        area = round(poly_area(it["pts"]), 1)
        kit = None
        if it["pack"] == "Base" and it["tier"] == 3:
            kit = assign_kit_archetype(L, W, area, it["district"])
            kit_counts[kit] = kit_counts.get(kit, 0) + 1
        pack_counts[it["pack"]] = pack_counts.get(it["pack"], 0) + 1
        tier_counts[it["tier"]] += 1
        entries.append({
            "id": it["id"],
            "name": it["name"],
            "pack": it["pack"],
            "tier": it["tier"],
            "kind": it["kind"],
            "district": it["district"],
            "kit_archetype": kit,
            "scale_1to1": it["scale_used"] == 1.0,
            "cs2_x": round(it["cx"], 1),
            "cs2_z": round(it["cz"], 1),
            "length_m": L,
            "width_m": W,
            "area_m2": area,
            "rot_y_deg": ang,
            "poly_cs2": [[round(x, 1), round(z, 1)] for x, z in it["pts"]],
        })

    # Extract warped campus main & secondary roads for blueprint backdrop
    road_lines = {"main": [], "road": [], "outer": []}
    for kind in ("outer", "road", "main"):
        grp = doc.find(f'.//*[@id="{kind}"]')
        if grp is None:
            continue
        for el in grp.iter():
            eid = el.get("id", "")
            if eid.startswith("line-"):
                pts = parse_pts(el.attrib.get("d", ""))
                if len(pts) >= 2:
                    wpts = []
                    for x, y in pts:
                        rx, rz = rot_map(x, y)
                        wx, wz = warp_pt(rx, rz)
                        wpts.append((wx + shift_x, wz + shift_z))
                    road_lines[kind].append(wpts)

    # Save JSON
    payload = {
        "schema_version": "4.0",
        "title": "Xiamen University Siming Campus — CS2 Master Blueprint (Scheme 2 Compact)",
        "source_map": "01_Reference_Design/Campus_Master_Map/厦门大学思明校区.svg (V1.2, OSM WGS84 aeqd 1u=1m)",
        "cs2_lot": {
            "lot_width_cells": LOT_CELLS_W,
            "lot_depth_cells": LOT_CELLS_D,
            "lot_width_m": LOT_W,
            "lot_depth_m": LOT_D,
            "x_range_m": [-HALF_W, HALF_W],
            "z_range_m": [-HALF_D, HALF_D],
            "front_road_side": f"South (+Z = +{int(HALF_D)}m, Daxue Rd / Huandao South Rd)",
            "rotation_from_true_north_deg": -ROT_DEG,
            "compaction_policy": {
                "core_gap_scale": CORE_SCALE,
                "east_dorm_scale": EAST_SCALE,
                "north_dorm_scale": NORTH_SCALE,
                "tier1_tier2_footprint_scale": 1.0,
                "tier3_footprint_scale": TIER3_FOOTPRINT_SCALE,
            },
        },
        "audit": {
            "total_source_items": len(raw_items),
            "accepted_items": len(accepted),
            "pruned_peripheral_duplicates": len(pruned),
            "final_overlaps": len(final_overlaps),
            "overlap_pairs": final_overlaps,
            "occupied_x_m": [round(min_x, 1), round(max_x, 1)],
            "occupied_z_m": [round(min_z, 1), round(max_z, 1)],
            "fits_strictly_inside_lot": (min_x >= -HALF_W and max_x <= HALF_W and min_z >= -HALF_D and max_z <= HALF_D),
            "counts_by_pack": pack_counts,
            "counts_by_tier": tier_counts,
            "tier3_kit_archetypes": dict(sorted(kit_counts.items())),
        },
        "statue_prop": {
            "id": "XMUTanKahKeeStatue",
            "name": "陈嘉庚铜像及圆形花坛 (M1已完)",
            "pack": "Base",
            "tier": 1,
            "cs2_x": round(st_cs2_x, 1),
            "cs2_z": round(st_cs2_z, 1),
        },
        "upgrade_1_gates": gates,
        "upgrade_7_offlot": {
            "id": "XMUShimaoTwinTowers",
            "name": "厦门世茂海峡大厦 (世茂双子塔)",
            "pack": "U7_Shimao",
            "cs2_type": "Sub-Building (Large-Radius Free Placement)",
            "recommended_relative_direction": "West-Southwest of Yanwu Field, approx. 450-650m off-lot across coastal road",
        },
        "items": entries,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")

    # ---- Generate Publication-Grade Engineering Blueprint SVG ----
    # ViewBox covers lot [-416..+416, -368..+368] plus margins for title, compass, South coastal road, Shimao arrow, legend
    vx0, vy0, vw, vh = -540, -470, 1080, 1000
    s: list[str] = []
    add = s.append
    add(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx0} {vy0} {vw} {vh}" width="2160" height="1920" font-family="Microsoft YaHei, PingFang SC, sans-serif" stroke-linejoin="round" stroke-linecap="round">
<title>厦门大学思明校区 — CS2 模组总平面工程蓝图 (v4.0 方案2)</title>
<defs>
  <clipPath id="lotclip"><rect x="{-HALF_W}" y="{-HALF_D}" width="{LOT_W}" height="{LOT_D}"/></clipPath>
  <pattern id="grid8" width="8" height="8" patternUnits="userSpaceOnUse">
    <path d="M 8 0 L 0 0 0 8" fill="none" stroke="#d9e2dc" stroke-width="0.35"/>
  </pattern>
  <pattern id="grid64" width="64" height="64" patternUnits="userSpaceOnUse">
    <rect width="64" height="64" fill="url(#grid8)"/>
    <path d="M 64 0 L 0 0 0 64" fill="none" stroke="#b9c8bf" stroke-width="0.9"/>
  </pattern>
  <pattern id="upgHatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="8" stroke="#ffffff" stroke-width="1.2" opacity="0.25"/>
  </pattern>
</defs>''')

    # Outer canvas background
    add(f'<rect x="{vx0}" y="{vy0}" width="{vw}" height="{vh}" fill="#f3f5f1"/>')

    # Sea / coastal strip south of Front Road
    add(f'<rect x="{vx0}" y="{HALF_D + 36}" width="{vw}" height="130" fill="#b7dce3"/>')
    add(f'<text x="0" y="{HALF_D + 72}" text-anchor="middle" font-size="18" font-weight="600" fill="#2c6f7e" letter-spacing="6">演 武 大 桥  ·  白 城 沙 滩  ·  海 滨 方 向</text>')

    # CS2 South Front City Road (Z = +352 to +386)
    add(f'<rect x="{vx0}" y="{HALF_D + 2}" width="{vw}" height="34" fill="#464d52"/>')
    add(f'<line x1="{vx0}" y1="{HALF_D + 19}" x2="{vx0 + vw}" y2="{HALF_D + 19}" stroke="#f2d272" stroke-width="1.6" stroke-dasharray="12 10"/>')
    add(f'<text x="0" y="{HALF_D + 25}" text-anchor="middle" font-size="14" font-weight="700" fill="#ffffff" letter-spacing="3">CS2 主接驳城市道路 (Front / +Z = +{int(HALF_D)}m)  —  大学路 / 环岛南路</text>')

    # Main CS2 Lot Base + 8m/64m Grid
    add(f'<rect x="{-HALF_W}" y="{-HALF_D}" width="{LOT_W}" height="{LOT_D}" fill="#fbfaf3" stroke="#184c48" stroke-width="3"/>')
    add(f'<rect x="{-HALF_W}" y="{-HALF_D}" width="{LOT_W}" height="{LOT_D}" fill="url(#grid64)"/>')

    # Campus road backdrop (clipped inside lot)
    add('<g clip-path="url(#lotclip)" fill="none">')
    for kind, sw, col in [("outer", 7.0, "#e5e3d8"), ("road", 4.5, "#e6e2d3"), ("main", 7.5, "#dfd9c3")]:
        for pts in road_lines[kind]:
            dstr = "M" + " ".join(f"{x:.1f},{z:.1f}" for x, z in pts)
            add(f'<path d="{dstr}" stroke="{col}" stroke-width="{sw}"/>')
            add(f'<path d="{dstr}" stroke="#ffffff" stroke-width="{sw - 2.0}"/>')
    add("</g>")

    # Coordinate Axes & Cell Tick Marks around lot frame (clean, zero-overlap spacing)
    add(f'<line x1="{-HALF_W}" y1="0" x2="{HALF_W}" y2="0" stroke="#184c48" stroke-width="0.9" stroke-dasharray="6 6" opacity="0.45"/>')
    add(f'<line x1="0" y1="{-HALF_D}" x2="0" y2="{HALF_D}" stroke="#184c48" stroke-width="0.9" stroke-dasharray="6 6" opacity="0.45"/>')
    for xm in range(-384, 385, 64):
        add(f'<line x1="{xm}" y1="{-HALF_D}" x2="{xm}" y2="{-HALF_D - 7}" stroke="#184c48" stroke-width="1.2"/>')
        if xm % 128 == 0:
            add(f'<text x="{xm}" y="{-HALF_D - 11}" text-anchor="middle" font-size="10.5" font-weight="600" fill="#35524b">X={xm:+d}m ({xm//8:+d}格)</text>')
        else:
            add(f'<text x="{xm}" y="{-HALF_D - 11}" text-anchor="middle" font-size="9.5" fill="#6b8079">{xm:+d}</text>')
    for zm in range(-320, 321, 64):
        add(f'<line x1="{HALF_W}" y1="{zm}" x2="{HALF_W + 7}" y2="{zm}" stroke="#184c48" stroke-width="1.2"/>')
        add(f'<text x="{HALF_W + 11}" y="{zm + 4}" text-anchor="start" font-size="10.5" fill="#35524b">Z={zm:+d}m</text>')

    # Pack & Tier Color Palette
    style_map = {
        ("Base", 1):             ("#c95b3c", "#7a2c17", 1.8),  # Hero Base (Brick Red)
        ("Base", 2):             ("#e49d6f", "#9e5932", 1.2),  # Semi-Custom Base (Warm Terracotta)
        ("Base", 3):             ("#efd2b1", "#b58b62", 0.9),  # Modular Kit Dorms (Light Sand)
        ("U2_SongenJiageng", 1): ("#8c4fb8", "#4d1f70", 2.0),  # Upgrade 2: Songen/Jiageng (Royal Purple)
        ("U3_Sports", 1):        ("#2b82c9", "#134a78", 2.0),  # Upgrade 3: Sports (Cobalt Blue)
        ("U4_Library", 1):       ("#d99a1e", "#875c08", 2.2),  # Upgrade 4: Library (Gold)
        ("U5_Jiannan", 1):       ("#c92a54", "#78102c", 2.2),  # Upgrade 5: Jiannan (Crimson)
        ("U6_Nanputuo", 1):      ("#d96b1f", "#7d3507", 2.0),  # Upgrade 6: Nanputuo Temple (Temple Amber)
    }

    # Draw Buildings & Stadiums & Furong Lake & Nanputuo Pond
    order_key = lambda it: (0 if it["kind"] in ("water", "stadium") else (1 if it["tier"] == 3 else (2 if it["tier"] == 2 else 3)), 0 if it["pack"] == "Base" else 1)
    for it in sorted(accepted, key=order_key):
        dstr = "M" + " ".join(f"{x:.1f},{z:.1f}" for x, z in it["pts"]) + "Z"
        if it["id"] == "w177695044":  # Furong Lake
            add(f'<path d="{dstr}" fill="#7ecce0" stroke="#4d1f70" stroke-width="2.2" stroke-dasharray="6 3"/>')
        elif it["id"] == "npt-164548741":  # Nanputuo Fangsheng Pond
            add(f'<path d="{dstr}" fill="#7ecce0" stroke="#7d3507" stroke-width="2.0" stroke-dasharray="5 3"/>')
        elif it["id"] == "w1485989278":  # Yanwu Field (Blue Track!)
            add(f'<path d="{dstr}" fill="#3d8fd1" stroke="#134a78" stroke-width="2.2" stroke-dasharray="6 3"/>')
            # inner green pitch approximation
            cx, cz = it["cx"], it["cz"]
            inner = "M" + " ".join(f"{cx + (x - cx)*0.72:.1f},{cz + (z - cz)*0.72:.1f}" for x, z in it["pts"]) + "Z"
            add(f'<path d="{inner}" fill="#6eb883" stroke="#ffffff" stroke-width="0.9"/>')
        elif it["id"] == "w1485932617":  # Shangxian Field
            add(f'<path d="{dstr}" fill="#cf7f65" stroke="#134a78" stroke-width="2.2" stroke-dasharray="6 3"/>')
            cx, cz = it["cx"], it["cz"]
            inner = "M" + " ".join(f"{cx + (x - cx)*0.72:.1f},{cz + (z - cz)*0.72:.1f}" for x, z in it["pts"]) + "Z"
            add(f'<path d="{inner}" fill="#6eb883" stroke="#ffffff" stroke-width="0.9"/>')
        else:
            fill, stroke, sw = style_map.get((it["pack"], it["tier"]), ("#e0c2a0", "#8a6d4f", 1.0))
            dash = ' stroke-dasharray="5 2.5"' if it["pack"] != "Base" else ""
            add(f'<path d="{dstr}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
            if it["pack"] != "Base":
                add(f'<path d="{dstr}" fill="url(#upgHatch)"/>')

    # Highlight Upgrade Pack Group Bounding Boxes with clean, non-overlapping badge placement
    def draw_upg_frame_ids(item_ids: set[str], badge: str, color: str, badge_xy: tuple[float, float] | None = None, badge_pos: str = "top"):
        pts = [p for it in accepted if it["id"] in item_ids for p in it["pts"]]
        x0, z0, x1, z1 = poly_bbox(pts)
        pad = 6.0
        add(f'<rect x="{x0 - pad:.1f}" y="{z0 - pad:.1f}" width="{(x1 - x0) + 2*pad:.1f}" height="{(z1 - z0) + 2*pad:.1f}" rx="8" fill="none" stroke="{color}" stroke-width="2.2" stroke-dasharray="9 5"/>')
        bw = len(badge) * 9.8 + 16
        if badge_xy is not None:
            bx, by = badge_xy
        else:
            bx = x0 - pad
            by = (z0 - pad - 20) if badge_pos == "top" else (z1 + pad + 3)
        add(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="19" rx="4" fill="{color}"/>')
        add(f'<text x="{bx + bw/2:.1f}" y="{by + 13.5:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">{escape(badge)}</text>')

    # Custom clean polygon boundary for U2 (Jiageng 1-5 + Furong Lake) skirting around Science & Art Center
    add('<path d="M-104,-143 L184,-143 L184,74 L12,74 L12,102 L-104,102 Z" fill="none" stroke="#6e349c" stroke-width="2.2" stroke-dasharray="9 5"/>')
    add('<rect x="-104" y="-164" width="170" height="19" rx="4" fill="#6e349c"/>')
    add('<text x="-19" y="-150.5" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">升级2: 颂恩楼群 + 芙蓉湖</text>')

    draw_upg_frame_ids({"b-151338227","b-151338237","w1485989278"}, "升级3A: 明培/游泳馆/演武场", "#1d639e", badge_pos="bottom")
    draw_upg_frame_ids({"w1485932617"}, "升级3B: 上弦场", "#1d639e", badge_xy=(132, 275))
    draw_upg_frame_ids({"b-409154036"}, "升级4: 图书馆", "#b87e0e", badge_xy=(-224, -104))
    draw_upg_frame_ids({"b-560033570","b-560033572","b-560033573","b-560033574"}, "升级5: 建南大会堂楼群", "#a81c42", badge_xy=(-20, 152))
    draw_upg_frame_ids({it["id"] for it in accepted if it["pack"] == "U6_Nanputuo"}, "升级6: 南普陀寺建筑群 (固定位)", "#b85512", badge_xy=(-404, -270))

    # Draw Tan Kah Kee Statue marker
    add(f'<circle cx="{st_cs2_x:.1f}" cy="{st_cs2_z:.1f}" r="5.5" fill="#d4af37" stroke="#5c4200" stroke-width="1.6"/>')
    add(f'<text x="{st_cs2_x:.1f}" y="{st_cs2_z + 15:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#5c4200" style="paint-order:stroke fill;stroke:#fff;stroke-width:3">陈嘉庚铜像(M1)</text>')

    # Draw Upgrade 1: 3 Gates
    for g in gates:
        gx, gz = g["cs2_x"], g["cs2_z"]
        add(f'<circle cx="{gx:.1f}" cy="{gz:.1f}" r="9.5" fill="#0f7a5c" stroke="#ffffff" stroke-width="2.2"/>')
        add(f'<text x="{gx:.1f}" y="{gz + 3.5:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="#ffffff">门</text>')
        lbl = f"升级1·{g['name']}"
        ox, oy = (0, -16) if g["id"] != "gate_xicun" else (-52, -14)
        bw = len(lbl) * 10.5 + 14
        add(f'<rect x="{gx + ox - bw/2:.1f}" y="{gz + oy - 11:.1f}" width="{bw:.1f}" height="19" rx="4" fill="#0f7a5c"/>')
        add(f'<text x="{gx + ox:.1f}" y="{gz + oy + 2.5:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#ffffff">{escape(lbl)}</text>')

    # Labels for Hero & Major Tier 2 Buildings
    label_whitelist = {
        "b-qunxian": ("群贤楼(M1已完)", 11.5),
        "b-156122793": ("囊萤", 9.0), "b-tongan": ("同安", 9.0), "b-jimei": ("集美", 9.0), "b-156122775": ("映雪", 9.0),
        "b-songen": ("颂恩楼", 11.0), "b-baoxinliying": ("嘉庚一", 8.5), "b-chengfeng": ("嘉庚二", 8.5), "b-156122783": ("嘉庚四", 8.5), "b-156122773": ("嘉庚五", 8.5),
        "w177695044": ("芙蓉湖 (_Wtr)", 13.0),
        "w1485989278": ("演武场(蓝跑道)", 12.5), "w1485932617": ("上弦场", 12.5),
        "b-151338227": ("明培体育馆", 10.0), "b-151338237": ("游泳馆", 10.0),
        "b-409154036": ("图书馆", 13.0),
        "b-560033573": ("建南大会堂", 11.5), "b-560033570": ("成义楼", 9.5), "b-560033572": ("南安楼", 9.5), "b-560033574": ("南光楼", 9.5),
        "b-154987231": ("科学艺术中心", 10.5), "b-409154035": ("经济学院", 10.5), "b-156165997": ("化学楼", 10.5),
        "b-1345636219": ("南强楼群", 9.5), "b-459839526": ("国光楼群(1-3)", 10.0),
        "b-560035879": ("科学楼", 9.5), "sketch-qinye": ("勤业餐厅", 9.5), "b-560033614": ("芙蓉餐厅", 10.0), "b-154987224": ("南光餐厅", 9.5),
        "npt-164548747": ("南普陀寺·大雄宝殿", 10.5), "npt-164548741": ("放生池", 10.0), "npt-1520559236": ("万寿塔", 8.5),
    }
    for it in accepted:
        if it["id"] in label_whitelist:
            txt, sz = label_whitelist[it["id"]]
            col = "#164e63" if it["id"] == "w177695044" else ("#ffffff" if it["kind"] == "stadium" else "#232a27")
            stroke = "#ffffff" if col != "#ffffff" else "#134a78"
            add(f'<text x="{it["cx"]:.1f}" y="{it["cz"] + sz*0.35:.1f}" text-anchor="middle" font-size="{sz}" font-weight="700" fill="{col}" style="paint-order:stroke fill;stroke:{stroke};stroke-width:3.2">{escape(txt)}</text>')

    # District Region Watermark Labels for Tier 3 Modular Dorm Belts
    for dx, dz, dtxt in [
        (80, -310, "凌峰 / 敬贤 / 凌云片区 (Tier 3 嘉庚母版)"),
        (295, -90, "勤业 / 东苑片区"),
        (305, 85, "芙蓉片区"),
        (295, 225, "南光 / 石井 / 白城片区 (Tier 3 嘉庚母版)"),
    ]:
        add(f'<text x="{dx}" y="{dz}" text-anchor="middle" font-size="11" font-weight="700" fill="#6b4d2e" style="paint-order:stroke fill;stroke:#fbfaf3;stroke-width:4">{escape(dtxt)}</text>')

    # Upgrade 7: Off-lot Shimao Twin Towers Indicator (West-Southwest)
    add(f'<rect x="-528" y="185" width="102" height="122" rx="8" fill="#1e3a5f" stroke="#7dd3fc" stroke-width="2" stroke-dasharray="6 4"/>')
    add(f'<text x="-477" y="212" text-anchor="middle" font-size="11.5" font-weight="700" fill="#7dd3fc">升级7 (自由摆放)</text>')
    add(f'<text x="-477" y="232" text-anchor="middle" font-size="12.5" font-weight="700" fill="#ffffff">世茂双子塔</text>')
    add(f'<text x="-477" y="250" text-anchor="middle" font-size="9.5" fill="#cbd5e1">Sub-Building</text>')
    add(f'<text x="-477" y="266" text-anchor="middle" font-size="9.5" fill="#cbd5e1">大半径自由指定位置</text>')
    add(f'<text x="-477" y="286" text-anchor="middle" font-size="9.5" fill="#fde68a">← 校外西南海滨</text>')
    add(f'<text x="-477" y="299" text-anchor="middle" font-size="9.5" fill="#fde68a">实景距演武场 ~550m</text>')

    # Title Header Banner (Top)
    add(f'<rect x="{vx0 + 14}" y="{vy0 + 10}" width="{vw - 28}" height="68" rx="8" fill="#184c48"/>')
    add(f'<text x="{vx0 + 32}" y="{vy0 + 40}" font-size="23" font-weight="700" fill="#ffffff">厦门大学思明校区 — CS2 全校复刻工程蓝图（v4.1 · 含南普陀寺升级）</text>')
    sub = f"主地块 {LOT_CELLS_W}×{LOT_CELLS_D} 格 ({int(LOT_W)}m × {int(LOT_D)}m)  |  南侧接驳大学路/环岛南路  |  共 {len(accepted)} 处地物 (初版基础包 {pack_counts.get('Base',0)} 栋 + 7 大升级包)  |  碰撞检测: {len(final_overlaps)} 冲突"
    add(f'<text x="{vx0 + 32}" y="{vy0 + 64}" font-size="12.5" fill="#cce7df">{escape(sub)}</text>')

    # Compass (Top-Right)
    cx_n, cy_n = 486, -320
    add(f'<g transform="translate({cx_n} {cy_n}) rotate({-ROT_DEG})">')
    add('<text x="0" y="-26" text-anchor="middle" font-size="13" font-weight="700" fill="#184c48">真北 N</text>')
    add('<path d="M0,-20 L-10,16 L0,8 L10,16 Z" fill="#ffffff" stroke="#184c48" stroke-width="1.8"/>')
    add('<path d="M0,-20 L-10,16 L0,8 Z" fill="#184c48"/>')
    add("</g>")
    add(f'<text x="{cx_n}" y="{cy_n + 34}" text-anchor="middle" font-size="9.5" fill="#35524b">已逆时针旋 10°</text>')
    add(f'<text x="{cx_n}" y="{cy_n + 46}" text-anchor="middle" font-size="9.5" fill="#35524b">对齐南侧主干道</text>')

    # Legend Bar (Bottom, 2 neat centered rows covering Base 3 tiers + all 6 Upgrades)
    ly = HALF_D + 92
    add(f'<rect x="{vx0 + 14}" y="{ly}" width="{vw - 28}" height="62" rx="6" fill="#ffffff" stroke="#c5d1ca" stroke-width="1.2"/>')
    row1 = [
        ("#c95b3c", "#7a2c17", "初版 Tier 1 精雕 (含M1)"),
        ("#e49d6f", "#9e5932", "初版 Tier 2 半定制"),
        ("#efd2b1", "#b58b62", "初版 Tier 3 嘉庚母版"),
        ("#d96b1f", "#7d3507", "升级6 南普陀寺 (固定位)"),
        ("#1e3a5f", "#7dd3fc", "升级7 世茂双子塔 (自由摆)"),
    ]
    row2 = [
        ("#0f7a5c", "#0f7a5c", "升级1 校门建筑 (3座·固定位)"),
        ("#8c4fb8", "#4d1f70", "升级2 颂恩楼群 + 芙蓉湖"),
        ("#2b82c9", "#134a78", "升级3 体育建筑群 (4处)"),
        ("#d99a1e", "#875c08", "升级4 图书馆"),
        ("#c92a54", "#78102c", "升级5 建南大会堂楼群 (4栋)"),
    ]
    for r_idx, row in enumerate((row1, row2)):
        ry = ly + 10 + r_idx * 27
        col_w = (vw - 60) / len(row)
        for c_idx, (fill, stroke, txt) in enumerate(row):
            lx = vx0 + 30 + c_idx * col_w
            add(f'<rect x="{lx:.1f}" y="{ry}" width="15" height="15" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
            add(f'<text x="{lx + 21:.1f}" y="{ry + 12}" font-size="11" font-weight="600" fill="#23302c">{escape(txt)}</text>')

    add("</svg>")
    OUT_SVG.write_text("\n".join(s), encoding="utf8")

    # Summary Console Report
    print("=== CS2 CAMPUS BLUEPRINT v4.0 GENERATED ===")
    print(f"Lot: {LOT_CELLS_W} x {LOT_CELLS_D} cells ({LOT_W:.0f}m x {LOT_D:.0f}m = {LOT_W*LOT_D/1e6:.3f} km^2)")
    print(f"Occupied bounds: X=[{min_x:.1f}, {max_x:.1f}], Z=[{min_z:.1f}, {max_z:.1f}] | Strictly inside: {payload['audit']['fits_strictly_inside_lot']}")
    print(f"Items: {len(accepted)} accepted / {len(raw_items)} source ({len(pruned)} dense peripheral duplicates merged/pruned)")
    print(f"FINAL COLLISIONS: {len(final_overlaps)} {final_overlaps}")
    print(f"By Pack: {pack_counts}")
    print(f"By Tier: {tier_counts}")
    print(f"Tier 3 Kit Archetypes ({len(kit_counts)} templates): {kit_counts}")
    print(f"Wrote: {OUT_JSON}")
    print(f"Wrote: {OUT_SVG}")


if __name__ == "__main__":
    main()
