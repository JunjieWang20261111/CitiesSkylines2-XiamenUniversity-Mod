"""
Cities: Skylines II — Native Base-Game `UnityGUID` Extractor (`resources.assets` PrefabsMap)
============================================================================================
Directly parses Unity v22 `Cities2_Data/resources.assets` (strictly read-only, zero third-party
dependencies!) to resolve all 49,000+ `PrefabsMap` `(UnityGUID -> PPtr pathID -> Prefab m_Name)`
entries for vanilla CS2 trees, bushes, props, spawn points, and invisible paths.

Usage:
  py extract_native_guids.py --query "PalmTree01$"
  py extract_native_guids.py --query "Pedestrian Spawn|Invisible Pedestrian"
  py extract_native_guids.py --assets "F:\\SteamLibrary\\steamapps\\common\\Cities Skylines II\\Cities2_Data\\resources.assets" --query OakTree
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path

DEFAULT_CANDIDATES = [
    Path(r"F:\SteamLibrary\steamapps\common\Cities Skylines II\Cities2_Data\resources.assets"),
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\Cities Skylines II\Cities2_Data\resources.assets"),
    Path(r"D:\SteamLibrary\steamapps\common\Cities Skylines II\Cities2_Data\resources.assets"),
    Path(r"E:\SteamLibrary\steamapps\common\Cities Skylines II\Cities2_Data\resources.assets"),
]


def find_resources_assets(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit)
        if not p.is_file():
            sys.exit(f"[ERROR] File not found: {p}")
        return p
    for c in DEFAULT_CANDIDATES:
        if c.is_file():
            return c
    sys.exit("[ERROR] Could not locate Cities2_Data/resources.assets; specify --assets <path>")


def _align4(pos: int) -> int:
    return (pos + 3) & ~3


def parse_unity_v22_objects(raw: bytes) -> tuple[int, dict[int, tuple[int, int]]]:
    """Parse Unity v22 SerializedFile header & ObjectTable -> (data_offset, {pathID: (abs_off, size)})."""
    version = struct.unpack_from(">I", raw, 8)[0]
    if version < 22:
        sys.exit(f"[ERROR] Unsupported Unity serialized version {version} (expected >= 22)")
    _meta_sz, _file_sz, data_off, _unk = struct.unpack_from(">IQQQ", raw, 20)

    pos = 48
    # Null-terminated unity version string
    end_ver = raw.index(b"\x00", pos)
    pos = end_ver + 1
    _platform = struct.unpack_from("<i", raw, pos)[0]
    pos += 4
    enable_type_tree = raw[pos] != 0
    pos += 1

    # Skip SerializedType table
    type_count = struct.unpack_from("<i", raw, pos)[0]
    pos += 4
    for _ in range(type_count):
        class_id = struct.unpack_from("<i", raw, pos)[0]
        pos += 4
        pos += 1  # is_stripped
        pos += 2  # script_type_index
        if class_id == 114:
            pos += 16  # script_id
        pos += 16  # old_type_hash
        if enable_type_tree:
            node_cnt, str_buf_sz = struct.unpack_from("<ii", raw, pos)
            pos += 8 + node_cnt * 32 + str_buf_sz
            dep_cnt = struct.unpack_from("<i", raw, pos)[0]
            pos += 4 + dep_cnt * 4

    # Read ObjectInfo table
    obj_count = struct.unpack_from("<i", raw, pos)[0]
    pos += 4
    objects: dict[int, tuple[int, int]] = {}
    for _ in range(obj_count):
        pos = _align4(pos)
        path_id = struct.unpack_from("<q", raw, pos)[0]
        pos += 8
        byte_start = struct.unpack_from("<Q", raw, pos)[0]
        pos += 8
        byte_size = struct.unpack_from("<I", raw, pos)[0]
        pos += 4
        pos += 4  # type_id
        objects[path_id] = (data_off + byte_start, byte_size)
    return data_off, objects


def extract_prefab_guids(assets_path: Path) -> list[tuple[str, str]]:
    raw = assets_path.read_bytes()
    _data_off, objects = parse_unity_v22_objects(raw)

    marker = b"\x0a\x00\x00\x00PrefabsMap\x00\x00"
    pm = raw.find(marker)
    if pm < 0:
        sys.exit("[ERROR] Could not find PrefabsMap MonoBehaviour in resources.assets")

    cnt = struct.unpack_from("<I", raw, pm + 16)[0]
    keys_off = pm + 20
    vals_off = keys_off + cnt * 36
    cnt2 = struct.unpack_from("<I", raw, vals_off)[0]
    if cnt2 != cnt:
        sys.exit(f"[ERROR] PrefabsMap key/value count mismatch: {cnt} != {cnt2}")
    vals_data = vals_off + 4

    results: list[tuple[str, str]] = []
    for i in range(cnt):
        k_pos = keys_off + i * 36
        k_len = struct.unpack_from("<I", raw, k_pos)[0]
        if k_len != 32:
            continue
        guid = raw[k_pos + 4:k_pos + 36].decode("ascii", errors="ignore")
        file_id, path_id = struct.unpack_from("<iq", raw, vals_data + i * 12)
        if file_id != 0 or path_id not in objects:
            continue
        abs_off, byte_size = objects[path_id]
        # MonoBehaviour header: PPtr m_GameObject (12B) + m_Enabled (4B) + PPtr m_Script (12B) = 28B -> m_Name
        if byte_size < 36:
            continue
        n_len = struct.unpack_from("<I", raw, abs_off + 28)[0]
        if not (1 <= n_len <= 200) or abs_off + 32 + n_len > len(raw):
            continue
        name = raw[abs_off + 32:abs_off + 32 + n_len].decode("utf-8", errors="replace")
        results.append((name, f"UnityGUID:{guid}"))
    return results


def main():
    ap = argparse.ArgumentParser(description="Extract native CS2 UnityGUIDs from resources.assets")
    ap.add_argument("--assets", help="Path to Cities2_Data/resources.assets")
    ap.add_argument("--query", required=True, help="Case-insensitive regex filter (e.g., PalmTree01$)")
    ap.add_argument("--limit", type=int, default=40, help="Max results to print (default 40)")
    args = ap.parse_args()

    path = find_resources_assets(args.assets)
    entries = extract_prefab_guids(path)
    pat = re.compile(args.query, re.IGNORECASE)
    matches = [(n, g) for n, g in entries if pat.search(n)]
    print(f"[PrefabsMap] Resolved {len(entries):,} native CS2 prefabs from {path.name}; matched {len(matches)} for /{args.query}/i:")
    for n, g in matches[:args.limit]:
        print(f"  {n:44s} -> {g}")
    if len(matches) > args.limit:
        print(f"  ... ({len(matches) - args.limit} more; raise --limit to view)")


if __name__ == "__main__":
    main()
