"""
Cities: Skylines II — Self-Contained `.cok` Package Deep Auditor
================================================================
Inspects any packaged `.cok` ZIP archive, computes exact size & SHA-256 checksum,
lists all top-level non-mesh Prefabs, bilingual `.loc` coverage, embedded `.png` UI icons,
and enforces `--expect` required assets + `--forbid` retired assets.

Usage:
  py audit_cok_package.py --cok path/to/MyMod.cok
  py audit_cok_package.py --cok path/to/MyMod.cok --expect "BaseAsset,Upgrade1,Upgrade2" --forbid "OldMassing"
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import sys
import zipfile


def main():
    ap = argparse.ArgumentParser(description="CS2 .cok Package Deep Auditor")
    ap.add_argument("--cok", required=True, help="Path to .cok package")
    ap.add_argument("--expect", default="", help="Comma-separated list of required top-level Prefab stems")
    ap.add_argument("--forbid", default="", help="Comma-separated substrings forbidden inside the archive")
    args = ap.parse_args()

    cok = pathlib.Path(args.cok)
    if not cok.is_file():
        sys.exit(f"[ERROR] File not found: {cok}")

    data = cok.read_bytes()
    sha256 = hashlib.sha256(data).hexdigest().upper()
    print(f"File   : {cok.name}")
    print(f"Size   : {len(data):,} bytes ({len(data) / 1024 / 1024:.2f} MB)")
    print(f"SHA-256: {sha256}")

    with zipfile.ZipFile(cok) as zf:
        names = zf.namelist()

    exts: dict[str, int] = {}
    for n in names:
        ext = pathlib.Path(n).suffix or "(none)"
        exts[ext] = exts.get(ext, 0) + 1
    print(f"Entries: {len(names)} | Breakdown: {exts}")

    non_mesh = sorted(n for n in names if n.endswith(".Prefab") and "Mesh" not in n)
    locs = sorted(n for n in names if n.endswith(".loc"))
    pngs = sorted(n for n in names if n.endswith(".png"))

    print(f"\nTop-level Prefabs ({len(non_mesh)}):")
    for pf in non_mesh:
        stem = pf.split("_")[0]
        en = any(l.startswith(stem + "_") and l.endswith("_en-US.loc") for l in locs)
        zh = any(l.startswith(stem + "_") and l.endswith("_zh-HANS.loc") for l in locs)
        print(f"  - {stem:28s} | en={str(en):5s} zh={str(zh):5s} | {pf}")

    print(f"\nEmbedded PNG Icons ({len(pngs)}):")
    for p in pngs:
        print(f"  - {p}")

    errors = 0
    if args.expect.strip():
        expected = [x.strip() for x in args.expect.split(",") if x.strip()]
        missing = [e for e in expected if not any(n.startswith(e + "_") for n in non_mesh)]
        if missing:
            print(f"\n[ERROR] Missing expected Prefabs: {missing}")
            errors += len(missing)
        else:
            print(f"\n[OK] All {len(expected)} expected Prefabs verified present!")

    if args.forbid.strip():
        forbidden = [x.strip() for x in args.forbid.split(",") if x.strip()]
        joined = "\n".join(names)
        leaked = [f for f in forbidden if f in joined]
        if leaked:
            print(f"[ERROR] Forbidden asset(s) leaked into .cok: {leaked}")
            errors += len(leaked)
        else:
            print(f"[OK] Zero forbidden assets present ({forbidden})")

    if errors:
        sys.exit(1)
    print("\n[VERDICT] .cok archive audit PASSED 100%!")


if __name__ == "__main__":
    main()
