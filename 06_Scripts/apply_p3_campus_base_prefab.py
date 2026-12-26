"""
Xiamen University (CS2 v1.7.0f1) — Automated XMUCampusBase.Prefab Assembler
===========================================================================
Backs up the current CS2 Asset Editor `XMUCampusBase_*.Prefab` (to
`07_Build_Releases/Base_v0.2.0/prefab_backups/`, outside CS2's scan folder)
and populates it cleanly in exact Colossal.OdinSerializer JSON format with:
  - Lot size: 104 x 92 cells (832m x 736m), AccessType = Front (0)
  - Removes inherited University01 `BuildingTerraformOverride` (40x28 shape)
  - Realistic flagship university stats: Capacity=10,000, Cost=3,500,000,
    Upkeep=220,000, Workplaces=850, XMU emblem UI icon
  - All 19 verified XMU Base Pack StaticObjectPrefab ObjectSubObjects
    (11 Heroes + Statue + 4 Tier 2 Clusters + 4 Tier 3 Clusters = 167 bldgs)
    using empirically verified CS2 Unity LH coordinates & Quaternions
  - 8 Pedestrian Spawn Locations + 7 Invisible Pedestrian Path ObjectSubNets

Usage (close Cities: Skylines II first, or close WITHOUT saving after running):
  py 06_Scripts/apply_p3_campus_base_prefab.py
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKUP_DIR = PROJECT_ROOT / "07_Build_Releases" / "v1.0.0" / "prefab_backups"
PALMS_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "XMU_v1_Campus_Palms.json"

CS2_IMPORTED_ROOT = (
    Path(os.environ["USERPROFILE"])
    / "AppData" / "LocalLow" / "Colossal Order" / "Cities Skylines II"
    / "ImportedData" / "2003df41c774329a"
)
CS2_TEXTURE_ROOT = (
    Path(os.environ["USERPROFILE"])
    / "AppData" / "LocalLow" / "Colossal Order" / "Cities Skylines II"
    / "ImportedData" / "TextureAssets"
)

# Official CS2 v1.7.0f1 UnityGUIDs (verified directly from M1 XMUQunxianHall.Prefab & University01)
GUID_EDUCATION_SERVICE = "UnityGUID:99af7a6b8f5eedd46a9a5f500f46ba28"
GUID_EDUCATION_UI_GROUP = "UnityGUID:d159f5cf78b6ca1478d2b97603d0736b"
GUID_UNIVERSITY_UNLOCK = "UnityGUID:12b633b45350bcc408aa44f94b660a96"
GUID_PED_SPAWN_LOC = "UnityGUID:c30226ded1fc8d64abee5d0bd2554bc4"
GUID_INVISIBLE_PED_PATH = "UnityGUID:934ebd9cc66c40041bc631f0c53821d0"

# Authoritative 19 XMU Campus Base ObjectSubObjects (CS2 Unity LH coordinates & Euler Y)
XMU_SUBOBJECTS = [
    # (AssetFolderName, unity_x, unity_y, unity_z, unity_rot_y_deg)
    ("XMUQunxianHall",          +210.89, 0.0,  +59.28,  +16.0),
    ("XMUTanKahKeeStatue",      +216.30, 0.0,  +78.50,  +16.0),
    ("XMUNangyingHall",         +352.50, 0.0,  +11.40,  +15.1),
    ("XMUTonganHall",           +285.40, 0.0,  +27.20,  +16.3),
    ("XMUJimeiHall",            +129.40, 0.0,  +70.70,  +15.5),
    ("XMUYingxueHall",           +65.50, 0.0,  +93.90,  +16.5),
    ("XMUScienceArtCenter",      -40.63, 0.0, +106.56,  +14.0),
    ("XMUAnthropologyMuseum",    -81.40, 0.0, +150.70, +172.1),
    ("XMUSchoolOfEconomics",    +333.52, 0.0, -179.87,  -10.7),
    ("XMUChemistryBuilding",    +266.50, 0.0,  -89.50,  -10.4),
    ("XMUChemistryLectureHall", +319.07, 0.0,  -37.53,  -74.1),
    ("XMUTier2WestAcademic",       0.00, 0.0,    0.00,    0.0),
    ("XMUTier2NanqiangCore",       0.00, 0.0,    0.00,    0.0),
    ("XMUTier2NorthGuoguang",      0.00, 0.0,    0.00,    0.0),
    ("XMUTier2CanteensFurong",     0.00, 0.0,    0.00,    0.0),
    ("XMUTier3North",              0.00, 0.0,    0.00,    0.0),
    ("XMUTier3CoreEast",           0.00, 0.0,    0.00,    0.0),
    ("XMUTier3FurongShijing",      0.00, 0.0,    0.00,    0.0),
    ("XMUTier3NanguangBaicheng",   0.00, 0.0,    0.00,    0.0),
]

# 8 Pedestrian Spawn Locations matching CS2 Unity LH coordinates
PED_SPAWN_POINTS = [
    # (unity_x, unity_y, unity_z, unity_rot_y_deg)
    (+211.0, 0.0,  +60.0,  +16.0),  # Qunxian Hall front door
    (  +2.0, 0.0, +122.0,  +14.0),  # Science & Art Center west steps
    ( -81.4, 0.0, +138.0, +172.1),  # Anthropology Museum north portico
    (+266.5, 0.0,  -56.0,  -10.4),  # Chemistry Building plaza
    (+333.5, 0.0, -142.0,  -10.7),  # School of Economics plaza
    (-212.0, 0.0,  +96.0,    0.0),  # East Canteens plaza
    (+202.0, 0.0, +366.0,    0.0),  # South Main Entry access
    (-329.0, 0.0, +366.0,    0.0),  # South Baicheng Entry access
]

# 7 Invisible Pedestrian Path Bezier4x3 segments (CS2 Unity LH coordinates)
PED_SUBNETS = [
    # (a, b, c, d, (node_x, node_y))
    ((+202.0, 0.0, +368.0), (+145.0, 0.0, +290.0), ( +90.0, 0.0, +215.0), ( +42.0, 0.0, +142.0), (0, 1)),
    (( +42.0, 0.0, +142.0), (+100.0, 0.0, +122.0), (+158.0, 0.0, +102.0), (+214.0, 0.0,  +86.0), (1, 2)),
    (( +42.0, 0.0, +142.0), ( +24.0, 0.0, +134.0), ( +10.0, 0.0, +128.0), (  +2.0, 0.0, +122.0), (1, 3)),
    (( +42.0, 0.0, +142.0), ( -50.0, 0.0, +132.0), (-135.0, 0.0, +118.0), (-212.0, 0.0,  +96.0), (1, 4)),
    (( +42.0, 0.0, +142.0), ( +26.0, 0.0,  +25.0), ( +10.0, 0.0,  -90.0), (  -8.0, 0.0, -198.0), (1, 5)),
    ((+214.0, 0.0,  +86.0), (+213.0, 0.0,  +76.0), (+212.0, 0.0,  +68.0), (+211.0, 0.0,  +60.0), (2, 6)),
    ((-329.0, 0.0, +368.0), (-329.0, 0.0, +315.0), (-329.0, 0.0, +265.0), (-329.0, 0.0, +215.0), (7, 8)),
]


class OdinRef:
    """Marker for unquoted Odin `$fstrref:"..."` token."""
    def __init__(self, ref: str):
        self.ref = ref


class OdinWriter:
    """Exact Colossal.OdinSerializer JSON builder matching CS2 v1.7.0f1 Prefabs."""

    def __init__(self):
        self._next_id = 0
        self._types: dict[str, int] = {}

    def ref_id(self) -> int:
        i = self._next_id
        self._next_id += 1
        return i

    def type_tok(self, full_type: str):
        if full_type not in self._types:
            idx = len(self._types)
            self._types[full_type] = idx
            return f"{idx}|{full_type}"
        return self._types[full_type]

    def obj(self, full_type: str, fields: dict) -> dict:
        d = {"$id": self.ref_id(), "$type": self.type_tok(full_type)}
        d.update(fields)
        return d

    def struct(self, full_type: str, fields: dict) -> dict:
        d = {"$type": self.type_tok(full_type)}
        d.update(fields)
        return d

    def rlist(self, full_type: str, items: list) -> dict:
        return {
            "$id": self.ref_id(),
            "$type": self.type_tok(full_type),
            "$rlength": len(items),
            "$rcontent": items,
        }

    def float3(self, x: float, y: float, z: float) -> dict:
        return self.struct("Unity.Mathematics.float3, Unity.Mathematics", {
            "x": _clean_num(x), "y": _clean_num(y), "z": _clean_num(z),
        })

    def int2(self, x: int, y: int) -> dict:
        return self.struct("Unity.Mathematics.int2, Unity.Mathematics", {
            "x": int(x), "y": int(y),
        })

    def quat_y(self, rot_y_deg: float) -> dict:
        rad = math.radians(rot_y_deg)
        qy = math.sin(rad * 0.5)
        qw = math.cos(rad * 0.5)
        if abs(qy) < 1e-7:
            qy = 0.0
        if abs(qw - 1.0) < 1e-7:
            qw = 1.0
        qt = self.type_tok("Unity.Mathematics.quaternion, Unity.Mathematics")
        return {
            "$type": qt,
            "value": self.struct("Unity.Mathematics.float4, Unity.Mathematics", {
                "x": 0, "y": _clean_num(qy, 6), "z": 0, "w": _clean_num(qw, 6),
            }),
        }


def _clean_num(v: float, ndigits: int = 4):
    r = round(float(v), ndigits)
    if abs(r) < 1e-9:
        return 0
    if abs(r - round(r)) < 1e-9:
        return int(round(r))
    return r


def dump_odin_json(val, indent: int = 0) -> str:
    pad = " " * indent
    pad_in = " " * (indent + 4)
    if isinstance(val, OdinRef):
        return f'$fstrref:"{val.ref}"'
    if isinstance(val, bool):
        return "true" if val else "false"
    if val is None:
        return "null"
    if isinstance(val, (int, float)):
        return repr(val)
    if isinstance(val, str):
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, list):
        if not val:
            return "[\r\n" + pad + "]"
        inner = ",\r\n".join(pad_in + dump_odin_json(x, indent + 4) for x in val)
        return "[\r\n" + inner + "\r\n" + pad + "]"
    if isinstance(val, dict):
        items = [f'{pad_in}"{k}": {dump_odin_json(v, indent + 4)}' for k, v in val.items()]
        return "{\r\n" + ",\r\n".join(items) + "\r\n" + pad + "}"
    raise TypeError(f"Unsupported type: {type(val)}")


def find_prefab_and_cid(asset_name: str, expected_type: str) -> tuple[Path, str]:
    adir = CS2_IMPORTED_ROOT / asset_name
    if not adir.is_dir():
        raise FileNotFoundError(f"Missing CS2 ImportedData directory: {adir}")
    cands = [
        p for p in adir.glob("*.Prefab")
        if " Mesh_" not in p.name and "_LOD" not in p.name
    ]
    if len(cands) != 1:
        raise RuntimeError(f"Expected 1 main .Prefab in {adir}, found {[p.name for p in cands]}")
    pf = cands[0]
    cid_path = Path(str(pf) + ".cid")
    if not cid_path.is_file():
        raise FileNotFoundError(f"Missing .cid file: {cid_path}")
    cid = cid_path.read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"[0-9a-f]{32}", cid), f"Invalid CID format in {cid_path}: {cid!r}"
    head = pf.read_text(encoding="utf-8")[:400]
    assert expected_type in head, f"{pf.name} is not {expected_type}! Head: {head}"
    return pf, cid


def extract_mesh_cid(campus_prefab_path: Path) -> str:
    txt = campus_prefab_path.read_text(encoding="utf-8")
    m = re.search(r'"m_Mesh":\s*\$fstrref:"(CID:[0-9a-f]{32})"', txt)
    if not m:
        raise RuntimeError(f"Could not find m_Mesh CID in {campus_prefab_path}")
    return m.group(1)


def find_xmu_icon_uri() -> str:
    cids = list(CS2_TEXTURE_ROOT.glob("XMUQunxianHall_Icon_128_*.png.cid"))
    if cids:
        cid = cids[0].read_text(encoding="utf-8").strip()
        if re.fullmatch(r"[0-9a-f]{32}", cid):
            return f"assetdb://global/{cid}"
    return ""


def validate_odin_output(odin_text: str, expected_cids: set[str]):
    # Replace unquoted $fstrref:"..." tokens with JSON strings to validate syntax strictly
    json_safe = re.sub(r'\$fstrref:"([^"]+)"', r'"__REF__\1"', odin_text)
    parsed = json.loads(json_safe)

    seen_ids: set[int] = set()
    declared_types: set[int] = set()

    def walk(node):
        if isinstance(node, dict):
            if "$id" in node:
                nid = node["$id"]
                assert nid not in seen_ids, f"Duplicate $id: {nid}"
                seen_ids.add(nid)
            if "$type" in node:
                t = node["$type"]
                if isinstance(t, str):
                    idx = int(t.split("|", 1)[0])
                    assert idx not in declared_types, f"Redeclared $type idx: {idx}"
                    declared_types.add(idx)
                elif isinstance(t, int):
                    assert t in declared_types, f"Used undeclared $type idx: {t}"
            if "$rlength" in node:
                assert node["$rlength"] == len(node["$rcontent"]), "$rlength mismatch!"
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for x in node:
                walk(x)

    walk(parsed)
    assert seen_ids == set(range(len(seen_ids))), "Non-contiguous $id sequence!"
    raw_ids = [int(m.group(1)) for m in re.finditer(r'"\$id":\s*(\d+)', odin_text)]
    raw_types = [int(m.group(1)) for m in re.finditer(r'"\$type":\s*"(\d+)\|', odin_text)]
    assert raw_ids == list(range(len(raw_ids))), f"Non-monotonic $id order: {raw_ids}"
    assert raw_types == list(range(len(raw_types))), f"Non-monotonic $type order: {raw_types}"
    assert parsed["m_LotWidth"] == 104 and parsed["m_LotDepth"] == 92
    comp_names = [c["name"] for c in parsed["components"]["$rcontent"]]
    assert "BuildingTerraformOverride" not in comp_names, "BuildingTerraformOverride must be removed!"
    assert "UniqueObject" in comp_names, "UniqueObject must be present (build-once unique landmark)!"
    assert "ObjectSubObjects" in comp_names and "ObjectSubNets" in comp_names
    for cid in expected_cids:
        assert f'$fstrref:"CID:{cid}"' in odin_text, f"Missing expected CID:{cid}!"
    print(
        f"[VALIDATED] Odin JSON syntax OK | $ids=0..{len(seen_ids)-1} | "
        f"$types=0..{len(declared_types)-1} | components={len(comp_names)} | "
        f"lot={parsed['m_LotWidth']}x{parsed['m_LotDepth']}"
    )


def main():
    campus_pf, campus_cid = find_prefab_and_cid("XMUCampusBase", "Game.Prefabs.BuildingPrefab")
    mesh_ref = extract_mesh_cid(campus_pf)
    icon_uri = find_xmu_icon_uri()
    print(f"[TARGET] {campus_pf} (CID={campus_cid})")
    print(f"[MESH]   Preserved {mesh_ref}")
    print(f"[ICON]   {icon_uri or '(empty)'}")

    # Resolve all 19 XMU StaticObjectPrefab CIDs live from disk
    resolved_subobjects = []
    cid_set: set[str] = {mesh_ref.split(":", 1)[1]}
    for name, ux, uy, uz, ry in XMU_SUBOBJECTS:
        pf, cid = find_prefab_and_cid(name, "Game.Prefabs.StaticObjectPrefab")
        resolved_subobjects.append((name, cid, ux, uy, uz, ry))
        cid_set.add(cid)
        print(f"  [LINK] {name:26s} -> CID:{cid}  pos=({ux:+7.2f}, {uy:3.1f}, {uz:+7.2f})  rotY={ry:+6.1f}")

    # Safe timestamped backup outside CS2 ImportedData
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak_path = BACKUP_DIR / f"{campus_pf.stem}_{ts}.Prefab.bak"
    shutil.copy2(campus_pf, bak_path)
    print(f"[BACKUP] Saved original prefab to {bak_path}")

    # Build clean CS2 v1.7.0f1 OdinSerializer Prefab tree with strict top-down $id & $type order!
    w = OdinWriter()

    def make_subobject_info(ref_str: str, ux: float, uy: float, uz: float, ry: float, age: float = 0.0, preserve_age: bool = False) -> dict:
        oid = w.ref_id()
        otype = w.type_tok("Game.Prefabs.ObjectSubObjectInfo, Game")
        return {
            "$id": oid,
            "$type": otype,
            "m_Object": OdinRef(ref_str),
            "m_Position": w.float3(ux, uy, uz),
            "m_Rotation": w.quat_y(ry),
            "m_ParentMesh": -1,
            "m_GroupIndex": 0,
            "m_Probability": 100,
            "m_Age": _clean_num(age),
            "m_PreserveAge": bool(preserve_age),
            "m_ColorVariation": 0,
        }

    def make_subnet_info(a, b, c, d, node_idx) -> dict:
        nid = w.ref_id()
        ntype = w.type_tok("Game.Prefabs.ObjectSubNetInfo, Game")
        btype = w.type_tok("Colossal.Mathematics.Bezier4x3, Colossal.Mathematics")
        return {
            "$id": nid,
            "$type": ntype,
            "m_NetPrefab": OdinRef(GUID_INVISIBLE_PED_PATH),
            "m_BezierCurve": {
                "$type": btype,
                "a": w.float3(*a),
                "b": w.float3(*b),
                "c": w.float3(*c),
                "d": w.float3(*d),
            },
            "m_NodeIndex": w.int2(*node_idx),
            "m_ParentMesh": w.int2(-1, -1),
            "m_Upgrades": None,
        }

    root_id = w.ref_id()
    root_type = w.type_tok("Game.Prefabs.BuildingPrefab, Game")
    comp_list_id = w.ref_id()
    comp_list_type = w.type_tok("System.Collections.Generic.List`1[[Game.Prefabs.ComponentBase, Game]], mscorlib")

    components = [
        w.obj("Game.Prefabs.ServiceConsumption, Game", {
            "name": "ServiceConsumption",
            "active": True,
            "m_Upkeep": 220000,
            "m_ElectricityConsumption": 3000,
            "m_WaterConsumption": 3000,
            "m_GarbageAccumulation": 7,
            "m_TelecomNeed": 0,
        }),
        w.obj("Game.Prefabs.ServiceObject, Game", {
            "name": "ServiceObject",
            "active": True,
            "m_Service": OdinRef(GUID_EDUCATION_SERVICE),
        }),
        w.obj("Game.Prefabs.PlaceableObject, Game", {
            "name": "PlaceableObject",
            "active": True,
            "m_ConstructionCost": 3500000,
            "m_XPReward": 2500,
        }),
        w.obj("Game.Prefabs.Workplace, Game", {
            "name": "Workplace",
            "active": True,
            "m_Workplaces": 850,
            "m_MinimumWorkersLimit": 50,
            "m_Complexity": 3,
            "m_EveningShiftProbability": 0.25,
            "m_NightShiftProbability": 0.0625,
            "m_WorkConditions": 0,
        }),
    ]

    # CityServiceBuilding (allocate parent $id before m_Upkeeps list $id)
    csb_id = w.ref_id()
    csb_type = w.type_tok("Game.Prefabs.CityServiceBuilding, Game")
    components.append({
        "$id": csb_id,
        "$type": csb_type,
        "name": "CityServiceBuilding",
        "active": True,
        "m_Upkeeps": w.rlist("Game.Prefabs.ServiceUpkeepItem[], Game", []),
    })

    components.extend([
        w.obj("Game.Prefabs.ServiceFeeCollector, Game", {
            "name": "ServiceFeeCollector",
            "active": True,
        }),
        w.obj("Game.Prefabs.School, Game", {
            "name": "School",
            "active": True,
            "m_StudentCapacity": 10000,
            "m_Level": 4,
            "m_GraduationModifier": 0,
            "m_StudentWellbeing": 0,
            "m_StudentHealth": 0,
        }),
        w.obj("Game.Prefabs.Pollution, Game", {
            "name": "Pollution",
            "active": True,
            "m_GroundPollution": 0,
            "m_AirPollution": 0,
            "m_NoisePollution": 10000,
            "m_ScaleWithRenters": True,
        }),
        w.obj("Game.Prefabs.UIObject, Game", {
            "name": "UIObject",
            "active": True,
            "m_Group": OdinRef(GUID_EDUCATION_UI_GROUP),
            "m_Priority": 300,
            "m_Icon": icon_uri,
            "m_IsDebugObject": False,
        }),
        # Native CS2 UniqueObject component: enforces build-once unique landmark university per city!
        w.obj("Game.Prefabs.UniqueObject, Game", {
            "name": "UniqueObject",
            "active": True,
        }),
    ])

    # Unlockable (allocate parent $id before m_RequireAll/m_RequireAny lists)
    unl_id = w.ref_id()
    unl_type = w.type_tok("Game.Prefabs.Unlockable, Game")
    components.append({
        "$id": unl_id,
        "$type": unl_type,
        "name": "Unlockable",
        "active": True,
        "m_RequireAll": w.rlist("Game.Prefabs.PrefabBase[], Game", [OdinRef(GUID_UNIVERSITY_UNLOCK)]),
        "m_RequireAny": w.rlist("Game.Prefabs.PrefabBase[], Game", []),
        "m_IgnoreDependencies": False,
    })

    # Load guaranteed collision-free native CS2 Palm Trees (RoyalPalm, CoconutPalm, SylvesterPalm, FloridaPalm)
    palm_entries = []
    if PALMS_JSON.is_file():
        palm_entries = json.loads(PALMS_JSON.read_text(encoding="utf-8")).get("base_campus_palms", [])
        print(f"[PALMS] Attaching {len(palm_entries)} native CS2 palm trees to XMUCampusBase!")

    # ObjectSubObjects (top-down $id: component -> array -> items)
    oso_id = w.ref_id()
    oso_type = w.type_tok("Game.Prefabs.ObjectSubObjects, Game")
    oso_arr_id = w.ref_id()
    oso_arr_type = w.type_tok("Game.Prefabs.ObjectSubObjectInfo[], Game")
    oso_items = (
        [make_subobject_info(f"CID:{cid}", ux, uy, uz, ry, age=0.0)
         for _, cid, ux, uy, uz, ry in resolved_subobjects]
        + [make_subobject_info(GUID_PED_SPAWN_LOC, ux, uy, uz, ry, age=0.5)
           for ux, uy, uz, ry in PED_SPAWN_POINTS]
        + [make_subobject_info(p["guid"], p["unity_x"], p["unity_y"], p["unity_z"], p["rot_y_deg"], age=p["age"], preserve_age=True)
           for p in palm_entries]
    )
    components.append({
        "$id": oso_id,
        "$type": oso_type,
        "name": "ObjectSubObjects",
        "active": True,
        "m_SubObjects": {
            "$id": oso_arr_id,
            "$type": oso_arr_type,
            "$rlength": len(oso_items),
            "$rcontent": oso_items,
        },
    })

    # ObjectSubNets (top-down $id: component -> array -> items)
    osn_id = w.ref_id()
    osn_type = w.type_tok("Game.Prefabs.ObjectSubNets, Game")
    osn_arr_id = w.ref_id()
    osn_arr_type = w.type_tok("Game.Prefabs.ObjectSubNetInfo[], Game")
    osn_items = [make_subnet_info(a, b, c, d, ni) for a, b, c, d, ni in PED_SUBNETS]
    components.append({
        "$id": osn_id,
        "$type": osn_type,
        "name": "ObjectSubNets",
        "active": True,
        "m_InvertWhen": 0,
        "m_SubNets": {
            "$id": osn_arr_id,
            "$type": osn_arr_type,
            "$rlength": len(osn_items),
            "$rcontent": osn_items,
        },
    })

    # m_Meshes (top-down $id: array -> item)
    meshes_arr_id = w.ref_id()
    meshes_arr_type = w.type_tok("Game.Prefabs.ObjectMeshInfo[], Game")
    mesh_item_id = w.ref_id()
    mesh_item_type = w.type_tok("Game.Prefabs.ObjectMeshInfo, Game")
    mesh_item = {
        "$id": mesh_item_id,
        "$type": mesh_item_type,
        "m_Mesh": OdinRef(mesh_ref),
        "m_Position": w.float3(0, 0, 0),
        "m_Rotation": w.quat_y(0),
        "m_RequireState": 0,
        "m_IsPlaceholder": False,
    }

    prefab_doc = {
        "$id": root_id,
        "$type": root_type,
        "name": "XMUCampusBase",
        "active": True,
        "version": 1,
        "m_prefabFormat": 0,
        "components": {
            "$id": comp_list_id,
            "$type": comp_list_type,
            "$rlength": len(components),
            "$rcontent": components,
        },
        "m_Meshes": {
            "$id": meshes_arr_id,
            "$type": meshes_arr_type,
            "$rlength": 1,
            "$rcontent": [mesh_item],
        },
        "m_Circular": False,
        "m_AccessType": 0,
        "m_LotWidth": 104,
        "m_LotDepth": 92,
    }

    odin_text = dump_odin_json(prefab_doc, indent=0)
    validate_odin_output(odin_text, cid_set)

    campus_pf.write_bytes(odin_text.encode("utf-8"))
    print(f"[WROTE]  {campus_pf} ({len(odin_text):,} bytes)")
    print("[DONE]   Close CS2 WITHOUT saving XMUCampusBase, then relaunch CS2 Asset Editor!")


if __name__ == "__main__":
    main()
