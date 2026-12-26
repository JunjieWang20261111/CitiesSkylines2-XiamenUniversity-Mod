"""
Cities: Skylines II (v1.7.0f1+) — Binary `.loc` (v1) Encoder, Decoder & CID Generator
=====================================================================================
Supports:
  1) --inspect <file.loc> : Decode and display any binary CS2 `.loc` file.
  2) --write              : Generate byte-exact `en-US.loc` / `zh-HANS.loc` + `.loc.cid`
                            with built-in roundtrip binary verification.

Examples:
  py write_cs2_loc.py --inspect path/to/MyAsset_zh-HANS.loc
  py write_cs2_loc.py --write --out path/to/MyAsset_zh-HANS.loc --locale zh-HANS --asset MyAsset --title "示例建筑" --desc "描述文本" --upgrade
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

LOCALE_META = {
    "en-US": ("en-US", "en-US", "English"),
    "zh-HANS": ("zh-HANS", "zh-HANS", "简体中文"),
    "zh-HANT": ("zh-HANT", "zh-HANT", "繁體中文"),
    "ja-JP": ("ja-JP", "ja-JP", "日本語"),
    "ko-KR": ("ko-KR", "ko-KR", "한국어"),
}


def encode_7bit_str(s: str) -> bytes:
    b = s.encode("utf-8")
    out = bytearray()
    n = len(b)
    while True:
        byte = n & 0x7F
        n >>= 7
        out.append(byte | 0x80 if n else byte)
        if not n:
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


def decode_loc(raw: bytes) -> dict:
    ver = struct.unpack_from("<H", raw, 0)[0]
    p = 2
    loc_name, p = read_7bit_str(raw, p)
    loc_id, p = read_7bit_str(raw, p)
    localized_name, p = read_7bit_str(raw, p)
    cnt = struct.unpack_from("<I", raw, p)[0]
    p += 4
    entries = {}
    for _ in range(cnt):
        k, p = read_7bit_str(raw, p)
        v, p = read_7bit_str(raw, p)
        entries[k] = v
    idx_cnt = struct.unpack_from("<I", raw, p)[0]
    p += 4
    return {
        "version": ver,
        "locale_name": loc_name,
        "locale_id": loc_id,
        "localized_name": localized_name,
        "entries": entries,
        "index_count": idx_cnt,
        "bytes_consumed": p,
        "total_bytes": len(raw),
    }


def encode_loc(locale_code: str, entries: dict[str, str]) -> bytes:
    if locale_code not in LOCALE_META:
        raise ValueError(f"Unsupported locale '{locale_code}'. Known: {list(LOCALE_META)}")
    loc_name, loc_id, localized_name = LOCALE_META[locale_code]
    out = bytearray(struct.pack("<H", 1))
    out.extend(encode_7bit_str(loc_name))
    out.extend(encode_7bit_str(loc_id))
    out.extend(encode_7bit_str(localized_name))
    out.extend(struct.pack("<I", len(entries)))
    for k, v in entries.items():
        out.extend(encode_7bit_str(k))
        out.extend(encode_7bit_str(v))
    out.extend(struct.pack("<I", 0))
    raw = bytes(out)
    # Mandatory roundtrip verification
    chk = decode_loc(raw)
    assert chk["version"] == 1 and chk["entries"] == entries and chk["bytes_consumed"] == len(raw)
    return raw


def main():
    ap = argparse.ArgumentParser(description="CS2 binary .loc (v1) encoder/decoder")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect", help="Path to existing .loc file to decode")
    mode.add_argument("--write", action="store_true", help="Write a new binary .loc (+ .loc.cid)")

    ap.add_argument("--out", help="Output .loc file path")
    ap.add_argument("--locale", choices=list(LOCALE_META), default="en-US")
    ap.add_argument("--json", help="Path to JSON dict of {key: value} entries")
    ap.add_argument("--asset", help="Asset internal name for shorthand --title/--desc generation")
    ap.add_argument("--title", help="Display name (shorthand)")
    ap.add_argument("--desc", help="Display description (shorthand)")
    ap.add_argument("--upgrade", action="store_true", help="Also emit Assets.UPGRADE_NAME & UPGRADE_DESCRIPTION")
    ap.add_argument("--cid", help="Explicit 32-hex CID (otherwise deterministic MD5 of filename+content)")
    args = ap.parse_args()

    if args.inspect:
        p = Path(args.inspect)
        info = decode_loc(p.read_bytes())
        print(json.dumps(info, indent=2, ensure_ascii=False))
        return

    if not args.out:
        ap.error("--write requires --out")

    if args.json:
        entries = json.loads(Path(args.json).read_text(encoding="utf-8"))
    elif args.asset and args.title is not None:
        desc = args.desc or ""
        entries = {
            f"Assets.NAME[{args.asset}]": args.title,
            f"Assets.DESCRIPTION[{args.asset}]": desc,
        }
        if args.upgrade:
            entries[f"Assets.UPGRADE_NAME[{args.asset}]"] = args.title
            entries[f"Assets.UPGRADE_DESCRIPTION[{args.asset}]"] = desc
    else:
        ap.error("Provide either --json <entries.json> or --asset <Name> --title <Title>")

    raw = encode_loc(args.locale, entries)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)

    cid = args.cid or hashlib.md5(out_path.name.encode("utf-8") + raw).hexdigest()
    cid_path = Path(str(out_path) + ".cid")
    cid_path.write_text(cid, encoding="ascii")
    print(f"[OK] Wrote {out_path} ({len(raw)} bytes, {len(entries)} entries) + CID={cid}")


if __name__ == "__main__":
    main()
