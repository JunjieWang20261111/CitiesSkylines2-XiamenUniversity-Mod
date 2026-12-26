"""
Xiamen University (CS2 v1.7.0f1) — Automated v1.0.0 All-7-Upgrades Prefab & Localization Assembler
==================================================================================================
Backs up all 7 upgrade `.Prefab` files + existing `.loc` files to
`07_Build_Releases/v1.0.0/prefab_backups/` (outside CS2's scan directory), then writes
strictly validated Colossal.OdinSerializer `.Prefab` JSON + byte-exact bilingual
`en-US.loc` / `zh-HANS.loc` files for all 11 Phase 4–7 upgrade assets:

  6 Fixed-Position Attached Extensions (`BuildingExtensionPrefab`, m_Position=(0,0,0),
  m_OverrideLotSize=(104,92), BuildingTerraformOverride stripped, ForbidMultiple=true):
    - U1 XMUGatesUpgrade    (+0 cap,    Cost 180k,  Upkeep  6k)
    - U2 XMUSongenCluster   (+4,500,    Cost 1.6M,  Upkeep 85k) + ObjectSubObjects: XMUSongenLake (0,0,0)
    - U3 XMUSportsComplex   (+1,000,    Cost 950k,  Upkeep 38k) + ObjectSubObjects: XMUSportsHalls (0,0,0)
    - U4 XMULibrary         (+2,500,    Cost 1.1M,  Upkeep 42k, GraduationModifier +0.08)
    - U5 XMUJiannanComplex  (+2,000,    Cost 1.25M, Upkeep 49k, GraduationModifier +0.05) + ObjectSubObjects: XMUJiannanWings (0,0,0)
    - U6 XMUNanputuoTemple  (+0 cap,    Cost 1.4M,  Upkeep 25k, Attraction 85 + LocalEffects) + ObjectSubObjects: XMUNanputuoPagodas (0,0,0)

  1 Free-Placement Sub-Building (`BuildingPrefab`, Lot 20x14 = 160m x 112m,
  MaxPlacementOffset=-1, MaxPlacementDistance=1500m, BuildingTerraformOverride stripped):
    - U7 XMUShimaoTwinTowers (+0 cap,   Cost 2.8M,  Upkeep 65k, Attraction 120 + LocalEffects)

  Total Campus Capacity: 10,000 (Base) + 10,000 (U2+U3+U4+U5) = 20,000 students!

Usage (close CS2 without saving afterward, then relaunch CS2 Asset Editor):
  py 06_Scripts/apply_v1_all_upgrades_prefabs.py
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import struct
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKUP_DIR = PROJECT_ROOT / "07_Build_Releases" / "v1.0.0" / "prefab_backups"
LOC_EN_JSON = PROJECT_ROOT / "05_UI_Localization" / "Localization_en-US.json"
LOC_ZH_JSON = PROJECT_ROOT / "05_UI_Localization" / "Localization_zh-HANS.json"
ICONS_MANIFEST = PROJECT_ROOT / "05_UI_Localization" / "Icons" / "v1_upgrade_icons_manifest.json"
PALMS_JSON = PROJECT_ROOT / "01_Reference_Design" / "Campus_Master_Map" / "XMU_v1_Campus_Palms.json"

CS2_IMPORTED_ROOT = (
    Path(os.environ["USERPROFILE"])
    / "AppData" / "LocalLow" / "Colossal Order" / "Cities Skylines II"
    / "ImportedData" / "2003df41c774329a"
)

STATIC_COMPANIONS = [
    "XMUSongenLake",
    "XMUSportsHalls",
    "XMUJiannanWings",
    "XMUNanputuoPagodas",
]

# Authoritative v1.0.0 gameplay & structural specification for all 7 upgrades
UPGRADE_SPECS = [
    {
        "name": "XMUGatesUpgrade",
        "kind": "extension",
        "priority": 10,
        "cost": 180000,
        "xp": 250,
        "upkeep": 6000,
        "elec": 100,
        "water": 50,
        "garbage": 0,
        "noise": 500,
        "workplaces": 12,
        "capacity": 0,
        "grad_mod": 0,
        "wellbeing": 5,
        "health": 0,
        "attraction": 15,
        "leisure": None,
        "local_effect": None,
        "companion": None,
    },
    {
        "name": "XMUSongenCluster",
        "kind": "extension",
        "priority": 20,
        "cost": 1600000,
        "xp": 900,
        "upkeep": 85000,
        "elec": 1200,
        "water": 1200,
        "garbage": 3,
        "noise": 2500,
        "workplaces": 180,
        "capacity": 4500,
        "grad_mod": 0,
        "wellbeing": 8,
        "health": 0,
        "attraction": 25,
        "leisure": {"efficiency": 20, "resources": 39, "type": 5},
        "local_effect": None,
        "companion": "XMUSongenLake",
    },
    {
        "name": "XMUSportsComplex",
        "kind": "extension",
        "priority": 30,
        "cost": 950000,
        "xp": 650,
        "upkeep": 38000,
        "elec": 800,
        "water": 900,
        "garbage": 2,
        "noise": 3000,
        "workplaces": 85,
        "capacity": 1000,
        "grad_mod": 0,
        "wellbeing": 10,
        "health": 15,
        "attraction": 20,
        "leisure": {"efficiency": 30, "resources": 39, "type": 5},
        "local_effect": None,
        "companion": "XMUSportsHalls",
    },
    {
        "name": "XMULibrary",
        "kind": "extension",
        "priority": 40,
        "cost": 1100000,
        "xp": 750,
        "upkeep": 42000,
        "elec": 900,
        "water": 700,
        "garbage": 2,
        "noise": 1200,
        "workplaces": 110,
        "capacity": 2500,
        "grad_mod": 0.08,
        "wellbeing": 5,
        "health": 0,
        "attraction": 15,
        "leisure": None,
        "local_effect": None,
        "companion": None,
    },
    {
        "name": "XMUJiannanComplex",
        "kind": "extension",
        "priority": 50,
        "cost": 1250000,
        "xp": 800,
        "upkeep": 49000,
        "elec": 1000,
        "water": 800,
        "garbage": 2,
        "noise": 2000,
        "workplaces": 120,
        "capacity": 2000,
        "grad_mod": 0.05,
        "wellbeing": 8,
        "health": 0,
        "attraction": 30,
        "leisure": None,
        "local_effect": None,
        "companion": "XMUJiannanWings",
    },
    {
        "name": "XMUNanputuoTemple",
        "kind": "extension",
        "priority": 60,
        "cost": 1400000,
        "xp": 850,
        "upkeep": 25000,
        "elec": 400,
        "water": 450,
        "garbage": 1,
        "noise": 800,
        "workplaces": 60,
        "capacity": 0,
        "grad_mod": 0,
        "wellbeing": 12,
        "health": 0,
        "attraction": 85,
        "leisure": {"efficiency": 35, "resources": 39, "type": 5},
        "local_effect": {"type": 3, "mode": 1, "delta": 8, "radius": 800},
        "companion": "XMUNanputuoPagodas",
    },
    {
        "name": "XMUShimaoTwinTowers",
        "kind": "subbuilding",
        "priority": 70,
        "cost": 2800000,
        "xp": 1500,
        "upkeep": 65000,
        "elec": 1800,
        "water": 1400,
        "garbage": 4,
        "noise": 3500,
        "workplaces": 280,
        "capacity": 0,
        "grad_mod": 0,
        "wellbeing": 10,
        "health": 0,
        "attraction": 120,
        "leisure": {"efficiency": 45, "resources": 39, "type": 5},
        "local_effect": {"type": 3, "mode": 1, "delta": 10, "radius": 1000},
        "companion": None,
        "lot_w": 20,
        "lot_d": 14,
        "max_placement_offset": -1,
        "max_placement_distance": 1500,
    },
]


# =============================================================================
# OdinSerializer JSON Writer (identical schema to apply_p3_campus_base_prefab.py)
# =============================================================================

class OdinRef:
    def __init__(self, ref: str):
        self.ref = ref


def _clean_num(v: float, ndigits: int = 4):
    r = round(float(v), ndigits)
    if abs(r) < 1e-9:
        return 0
    if abs(r - round(r)) < 1e-9:
        return int(round(r))
    return r


class OdinWriter:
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

    def quat_identity(self) -> dict:
        return self.quat_y(0.0)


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


# =============================================================================
# Byte-Exact CS2 v1.7.0f1 Binary `.loc` Encoder & Verifier
# =============================================================================

def encode_7bit_str(s: str) -> bytes:
    b = s.encode("utf-8")
    out = bytearray()
    n = len(b)
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    out.extend(b)
    return bytes(out)


def read_7bit_str(buf: bytes, pos: int) -> tuple[str, int]:
    length = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        length |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return buf[pos:pos + length].decode("utf-8"), pos + length


def write_cs2_loc(locale_name: str, locale_id: str, localized_name: str, entries: dict[str, str]) -> bytes:
    out = bytearray(struct.pack("<H", 1))
    out.extend(encode_7bit_str(locale_name))
    out.extend(encode_7bit_str(locale_id))
    out.extend(encode_7bit_str(localized_name))
    out.extend(struct.pack("<I", len(entries)))
    for k, v in entries.items():
        out.extend(encode_7bit_str(k))
        out.extend(encode_7bit_str(v))
    out.extend(struct.pack("<I", 0))
    raw = bytes(out)
    # Roundtrip self-check!
    ver = struct.unpack_from("<H", raw, 0)[0]
    assert ver == 1
    p = 2
    ln, p = read_7bit_str(raw, p)
    li, p = read_7bit_str(raw, p)
    lcn, p = read_7bit_str(raw, p)
    cnt = struct.unpack_from("<I", raw, p)[0]
    p += 4
    assert (ln, li, lcn, cnt) == (locale_name, locale_id, localized_name, len(entries))
    for k, v in entries.items():
        rk, p = read_7bit_str(raw, p)
        rv, p = read_7bit_str(raw, p)
        assert rk == k and rv == v
    ic = struct.unpack_from("<I", raw, p)[0]
    p += 4
    assert ic == 0 and p == len(raw)
    return raw


# =============================================================================
# Prefab Discovery, Builder & Strict Validator
# =============================================================================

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
    cid = cid_path.read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"[0-9a-f]{32}", cid), f"Invalid CID: {cid!r}"
    head = pf.read_text(encoding="utf-8")[:400]
    assert expected_type in head, f"{pf.name} is not {expected_type}! Head: {head}"
    return pf, cid


def extract_mesh_cid(prefab_path: Path) -> str:
    txt = prefab_path.read_text(encoding="utf-8")
    m = re.search(r'"m_Mesh":\s*\$fstrref:"(CID:[0-9a-f]{32})"', txt)
    if not m:
        raise RuntimeError(f"Could not find m_Mesh CID in {prefab_path}")
    return m.group(1)


def extract_icon_uri(prefab_path: Path) -> str:
    txt = prefab_path.read_text(encoding="utf-8")
    m = re.search(r'"m_Icon":\s*"([^"]*)"', txt)
    return m.group(1) if m else ""


def build_upgrade_prefab(spec: dict, campus_cid: str, mesh_ref: str, icon_uri: str, companion_cid: str | None, extra_palms: list[dict] | None = None) -> str:
    w = OdinWriter()
    is_ext = spec["kind"] == "extension"
    root_type_name = "Game.Prefabs.BuildingExtensionPrefab, Game" if is_ext else "Game.Prefabs.BuildingPrefab, Game"

    root_id = w.ref_id()
    root_type = w.type_tok(root_type_name)
    comp_list_id = w.ref_id()
    comp_list_type = w.type_tok("System.Collections.Generic.List`1[[Game.Prefabs.ComponentBase, Game]], mscorlib")

    components = []

    # 1. ServiceUpgrade (strictly top-down $id: component -> m_Buildings array)
    su_id = w.ref_id()
    su_type = w.type_tok("Game.Prefabs.ServiceUpgrade, Game")
    su_arr_id = w.ref_id()
    su_arr_type = w.type_tok("Game.Prefabs.BuildingPrefab[], Game")
    components.append({
        "$id": su_id,
        "$type": su_type,
        "name": "ServiceUpgrade",
        "active": True,
        "m_Buildings": {
            "$id": su_arr_id,
            "$type": su_arr_type,
            "$rlength": 1,
            "$rcontent": [OdinRef(f"CID:{campus_cid}")],
        },
        "m_UpgradeCost": int(spec["cost"]),
        "m_XPReward": int(spec["xp"]),
        "m_MaxPlacementOffset": int(spec.get("max_placement_offset", -1)),
        "m_MaxPlacementDistance": _clean_num(spec.get("max_placement_distance", 0)),
        "m_ForbidMultiple": True,
    })

    # 2. School (capacity / graduation / student wellbeing & health)
    components.append(w.obj("Game.Prefabs.School, Game", {
        "name": "School",
        "active": True,
        "m_StudentCapacity": int(spec["capacity"]),
        "m_Level": 4,
        "m_GraduationModifier": _clean_num(spec["grad_mod"], 4),
        "m_StudentWellbeing": int(spec["wellbeing"]),
        "m_StudentHealth": int(spec["health"]),
    }))

    # 3. ServiceConsumption
    components.append(w.obj("Game.Prefabs.ServiceConsumption, Game", {
        "name": "ServiceConsumption",
        "active": True,
        "m_Upkeep": int(spec["upkeep"]),
        "m_ElectricityConsumption": int(spec["elec"]),
        "m_WaterConsumption": int(spec["water"]),
        "m_GarbageAccumulation": int(spec["garbage"]),
        "m_TelecomNeed": 0,
    }))

    # 4. Pollution
    components.append(w.obj("Game.Prefabs.Pollution, Game", {
        "name": "Pollution",
        "active": True,
        "m_GroundPollution": 0,
        "m_AirPollution": 0,
        "m_NoisePollution": int(spec["noise"]),
        "m_ScaleWithRenters": True,
    }))

    # 5. UIObject (ordered priority 10..70 for clean U1..U7 upgrade bar layout!)
    components.append(w.obj("Game.Prefabs.UIObject, Game", {
        "name": "UIObject",
        "active": True,
        "m_Group": None,
        "m_Priority": int(spec["priority"]),
        "m_Icon": icon_uri,
        "m_IsDebugObject": False,
    }))

    # 6. Workplace
    components.append(w.obj("Game.Prefabs.Workplace, Game", {
        "name": "Workplace",
        "active": True,
        "m_Workplaces": int(spec["workplaces"]),
        "m_MinimumWorkersLimit": 0,
        "m_Complexity": 3,
        "m_EveningShiftProbability": 0.15,
        "m_NightShiftProbability": 0.05,
        "m_WorkConditions": 0,
    }))

    # 7. Optional LeisureProvider
    if spec["leisure"] is not None:
        lp = spec["leisure"]
        components.append(w.obj("Game.Prefabs.LeisureProvider, Game", {
            "name": "LeisureProvider",
            "active": True,
            "m_Efficiency": int(lp["efficiency"]),
            "m_Resources": int(lp["resources"]),
            "m_LeisureType": int(lp["type"]),
        }))

    # 8. Optional Attraction
    if spec["attraction"]:
        components.append(w.obj("Game.Prefabs.Attraction, Game", {
            "name": "Attraction",
            "active": True,
            "m_Attractiveness": int(spec["attraction"]),
        }))

    # 9. Optional LocalEffects
    if spec["local_effect"] is not None:
        le = spec["local_effect"]
        le_id = w.ref_id()
        le_type = w.type_tok("Game.Prefabs.LocalEffects, Game")
        le_arr_id = w.ref_id()
        le_arr_type = w.type_tok("Game.Prefabs.LocalEffectInfo[], Game")
        le_item_id = w.ref_id()
        le_item_type = w.type_tok("Game.Prefabs.LocalEffectInfo, Game")
        components.append({
            "$id": le_id,
            "$type": le_type,
            "name": "LocalEffects",
            "active": True,
            "m_Effects": {
                "$id": le_arr_id,
                "$type": le_arr_type,
                "$rlength": 1,
                "$rcontent": [{
                    "$id": le_item_id,
                    "$type": le_item_type,
                    "m_Type": int(le["type"]),
                    "m_Mode": int(le["mode"]),
                    "m_Delta": _clean_num(le["delta"]),
                    "m_RadiusCombineMode": 0,
                    "m_Radius": _clean_num(le["radius"]),
                }],
            },
        })

    # 10. Optional ObjectSubObjects (0,0,0 zero-offset static companion subasset + optional peninsula palms!)
    extra_palms = extra_palms or []
    if companion_cid is not None or extra_palms:
        oso_id = w.ref_id()
        oso_type = w.type_tok("Game.Prefabs.ObjectSubObjects, Game")
        oso_arr_id = w.ref_id()
        oso_arr_type = w.type_tok("Game.Prefabs.ObjectSubObjectInfo[], Game")
        sub_items = []
        if companion_cid is not None:
            sub_items.append({
                "$id": w.ref_id(),
                "$type": w.type_tok("Game.Prefabs.ObjectSubObjectInfo, Game"),
                "m_Object": OdinRef(f"CID:{companion_cid}"),
                "m_Position": w.float3(0, 0, 0),
                "m_Rotation": w.quat_identity(),
                "m_ParentMesh": -1,
                "m_GroupIndex": 0,
                "m_Probability": 100,
                "m_Age": 0,
                "m_PreserveAge": False,
                "m_ColorVariation": 0,
            })
        for p in extra_palms:
            sub_items.append({
                "$id": w.ref_id(),
                "$type": w.type_tok("Game.Prefabs.ObjectSubObjectInfo, Game"),
                "m_Object": OdinRef(p["guid"]),
                "m_Position": w.float3(p["unity_x"], p["unity_y"], p["unity_z"]),
                "m_Rotation": w.quat_y(p["rot_y_deg"]),
                "m_ParentMesh": -1,
                "m_GroupIndex": 0,
                "m_Probability": 100,
                "m_Age": _clean_num(p["age"]),
                "m_PreserveAge": True,
                "m_ColorVariation": 0,
            })
        components.append({
            "$id": oso_id,
            "$type": oso_type,
            "name": "ObjectSubObjects",
            "active": True,
            "m_SubObjects": {
                "$id": oso_arr_id,
                "$type": oso_arr_type,
                "$rlength": len(sub_items),
                "$rcontent": sub_items,
            },
        })

    # m_Meshes (preserves original imported RenderPrefab CID!)
    meshes_arr_id = w.ref_id()
    meshes_arr_type = w.type_tok("Game.Prefabs.ObjectMeshInfo[], Game")
    mesh_item_id = w.ref_id()
    mesh_item_type = w.type_tok("Game.Prefabs.ObjectMeshInfo, Game")
    mesh_item = {
        "$id": mesh_item_id,
        "$type": mesh_item_type,
        "m_Mesh": OdinRef(mesh_ref),
        "m_Position": w.float3(0, 0, 0),
        "m_Rotation": w.quat_identity(),
        "m_RequireState": 0,
        "m_IsPlaceholder": False,
    }

    prefab_doc = {
        "$id": root_id,
        "$type": root_type,
        "name": spec["name"],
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
    }

    if is_ext:
        # Proven from Game.dll BuildingInitializeSystem.OnUpdate (IL_06CF-09BE):
        # m_OverrideLotSize=(104, 92) + ServiceUpgrade->XMUCampusBase locks culling/shadow bounds
        # to the full 832m x 736m campus footprint with zero frustum/shadow clipping!
        prefab_doc["m_ExternalLot"] = False
        prefab_doc["m_Position"] = w.float3(0, 0, 0)
        prefab_doc["m_OverrideLotSize"] = w.int2(104, 92)
        prefab_doc["m_OverrideHeight"] = 0
    else:
        prefab_doc["m_AccessType"] = 0
        prefab_doc["m_LotWidth"] = int(spec["lot_w"])
        prefab_doc["m_LotDepth"] = int(spec["lot_d"])

    return dump_odin_json(prefab_doc, indent=0)


def validate_odin_output(asset_name: str, odin_text: str, expected_cids: set[str], is_ext: bool):
    json_safe = re.sub(r'\$fstrref:"([^"]+)"', r'"__REF__\1"', odin_text)
    parsed = json.loads(json_safe)

    seen_ids: set[int] = set()
    declared_types: set[int] = set()

    def walk(node):
        if isinstance(node, dict):
            if "$id" in node:
                nid = node["$id"]
                assert nid not in seen_ids, f"{asset_name}: duplicate $id {nid}"
                seen_ids.add(nid)
            if "$type" in node:
                t = node["$type"]
                if isinstance(t, str):
                    idx = int(t.split("|", 1)[0])
                    assert idx not in declared_types, f"{asset_name}: redeclared $type {idx}"
                    declared_types.add(idx)
                elif isinstance(t, int):
                    assert t in declared_types, f"{asset_name}: undeclared $type {t}"
            if "$rlength" in node:
                assert node["$rlength"] == len(node["$rcontent"]), f"{asset_name}: $rlength mismatch"
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for x in node:
                walk(x)

    walk(parsed)
    raw_ids = [int(m.group(1)) for m in re.finditer(r'"\$id":\s*(\d+)', odin_text)]
    raw_types = [int(m.group(1)) for m in re.finditer(r'"\$type":\s*"(\d+)\|', odin_text)]
    assert raw_ids == list(range(len(raw_ids))), f"{asset_name}: non-monotonic $id {raw_ids}"
    assert raw_types == list(range(len(raw_types))), f"{asset_name}: non-monotonic $type {raw_types}"
    comp_names = [c["name"] for c in parsed["components"]["$rcontent"]]
    assert "BuildingTerraformOverride" not in comp_names, f"{asset_name}: BuildingTerraformOverride must be stripped!"
    assert "ServiceUpgrade" in comp_names
    if is_ext:
        assert parsed["m_OverrideLotSize"]["x"] == 104 and parsed["m_OverrideLotSize"]["y"] == 92
        assert parsed["m_Position"]["x"] == 0 and parsed["m_Position"]["y"] == 0 and parsed["m_Position"]["z"] == 0
    else:
        assert parsed["m_LotWidth"] == 20 and parsed["m_LotDepth"] == 14
    for cid in expected_cids:
        assert f'$fstrref:"CID:{cid}"' in odin_text, f"{asset_name}: missing CID:{cid}"
    print(
        f"  [VALIDATED] {asset_name:22s} | $ids=0..{len(raw_ids)-1:2d} | $types=0..{len(raw_types)-1:2d} | "
        f"comps={len(comp_names)} ({', '.join(comp_names)})"
    )


def update_bilingual_locs(
    asset_name: str,
    prefab_path: Path,
    is_upgrade: bool,
    en_entries: dict[str, str],
    zh_entries: dict[str, str],
    all_existing_cids: set[str],
    bak_dir: Path,
):
    en_name = en_entries[f"Assets.NAME[{asset_name}]"]
    en_desc = en_entries[f"Assets.DESCRIPTION[{asset_name}]"]
    zh_name = zh_entries[f"Assets.NAME[{asset_name}]"]
    zh_desc = zh_entries[f"Assets.DESCRIPTION[{asset_name}]"]

    en_map = {
        f"Assets.NAME[{asset_name}]": en_name,
        f"Assets.DESCRIPTION[{asset_name}]": en_desc,
    }
    zh_map = {
        f"Assets.NAME[{asset_name}]": zh_name,
        f"Assets.DESCRIPTION[{asset_name}]": zh_desc,
    }
    if is_upgrade:
        en_map[f"Assets.UPGRADE_NAME[{asset_name}]"] = en_name
        en_map[f"Assets.UPGRADE_DESCRIPTION[{asset_name}]"] = en_desc
        zh_map[f"Assets.UPGRADE_NAME[{asset_name}]"] = zh_name
        zh_map[f"Assets.UPGRADE_DESCRIPTION[{asset_name}]"] = zh_desc

    stem = prefab_path.stem  # e.g., XMUGatesUpgrade_6cc7550eccc9e385c1aaa4a3f372ef75
    adir = prefab_path.parent

    for loc_id, loc_name, localized_name, mapping in [
        ("en-US", "English", "English", en_map),
        ("zh-HANS", "ChineseSimplified", "汉语", zh_map),
    ]:
        loc_path = adir / f"{stem}_{loc_id}.loc"
        cid_path = adir / f"{stem}_{loc_id}.loc.cid"
        if loc_path.exists():
            shutil.copy2(loc_path, bak_dir / loc_path.name)
        raw = write_cs2_loc(loc_name, loc_id, localized_name, mapping)
        loc_path.write_bytes(raw)
        if not cid_path.exists():
            new_cid = hashlib.md5(f"XMU_v1.0.0_LOC_{stem}_{loc_id}".encode("utf-8")).hexdigest()
            assert new_cid not in all_existing_cids, f"CID collision: {new_cid}"
            all_existing_cids.add(new_cid)
            cid_path.write_text(new_cid, encoding="utf-8")


def main():
    en_entries = json.loads(LOC_EN_JSON.read_text(encoding="utf-8"))["entries"]
    zh_entries = json.loads(LOC_ZH_JSON.read_text(encoding="utf-8"))["entries"]
    icon_manifest = json.loads(ICONS_MANIFEST.read_text(encoding="utf-8")) if ICONS_MANIFEST.is_file() else {}
    peninsula_palms = (
        json.loads(PALMS_JSON.read_text(encoding="utf-8")).get("furong_peninsula_palms", [])
        if PALMS_JSON.is_file() else []
    )

    # Collect all existing CIDs across ImportedData to guarantee 0 collisions
    all_cids: set[str] = set()
    for cp in CS2_IMPORTED_ROOT.rglob("*.cid"):
        all_cids.add(cp.read_text(encoding="utf-8").strip())
    print(f"[SCAN] Indexed {len(all_cids)} existing CIDs across ImportedData")

    campus_pf, campus_cid = find_prefab_and_cid("XMUCampusBase", "Game.Prefabs.BuildingPrefab")
    print(f"[BASE] XMUCampusBase -> CID:{campus_cid} ({campus_pf.name})")

    # Resolve 4 static companion subassets
    companion_info: dict[str, tuple[Path, str]] = {}
    for cname in STATIC_COMPANIONS:
        pf, cid = find_prefab_and_cid(cname, "Game.Prefabs.StaticObjectPrefab")
        companion_info[cname] = (pf, cid)
        print(f"[SUB ] {cname:22s} -> CID:{cid}")

    # Create timestamped backup folder outside CS2 ImportedData
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    bak_run_dir = BACKUP_DIR / ts
    bak_run_dir.mkdir(parents=True, exist_ok=True)
    print(f"[BAK ] Backing up originals to {bak_run_dir}")

    # Update bilingual localization on all 4 static companions too
    for cname, (cpf, _) in companion_info.items():
        update_bilingual_locs(cname, cpf, False, en_entries, zh_entries, all_cids, bak_run_dir)

    # Assemble & validate all 7 upgrades!
    total_added_cap = 0
    for spec in UPGRADE_SPECS:
        name = spec["name"]
        is_ext = spec["kind"] == "extension"
        exp_t = "Game.Prefabs.BuildingExtensionPrefab" if is_ext else "Game.Prefabs.BuildingPrefab"
        pf, cid = find_prefab_and_cid(name, exp_t)
        mesh_ref = extract_mesh_cid(pf)
        icon_uri = icon_manifest[name]["uri"] if name in icon_manifest else extract_icon_uri(pf)
        comp_name = spec["companion"]
        comp_cid = companion_info[comp_name][1] if comp_name else None
        extra_palms = peninsula_palms if name == "XMUSongenCluster" else []

        # Backup original Prefab
        shutil.copy2(pf, bak_run_dir / pf.name)

        odin_text = build_upgrade_prefab(spec, campus_cid, mesh_ref, icon_uri, comp_cid, extra_palms=extra_palms)
        expected_cids = {campus_cid, mesh_ref.split(":", 1)[1]}
        if comp_cid:
            expected_cids.add(comp_cid)
        validate_odin_output(name, odin_text, expected_cids, is_ext)

        pf.write_bytes(odin_text.encode("utf-8"))
        update_bilingual_locs(name, pf, True, en_entries, zh_entries, all_cids, bak_run_dir)
        total_added_cap += spec["capacity"]

    assert total_added_cap == 10000, f"Expected +10,000 upgrade capacity, got +{total_added_cap}!"
    print(f"\n[SUCCESS] All 7 upgrades + 4 companions configured cleanly!")
    print(f"          Base 10,000 + Upgrades +{total_added_cap:,} = 20,000 total student capacity!")
    print(f"          All 11 assets populated with full en-US + zh-HANS .loc localization!")
    print(f"          Backups saved safely at: {bak_run_dir}")


if __name__ == "__main__":
    main()
