"""
Cities: Skylines II (v1.7.0f1+) — Portable PBR Texture Packer & Strict Asset Validator
======================================================================================
Modes:
  1) --placeholder : Generate a valid 5-map blockout texture set for rapid CS2 testing.
  2) --pack        : Pack source PBR maps into strict CS2 5-map PNG format.
  3) --validate    : Strictly audit a CS2 asset folder (naming, ASCII path, 5 textures,
                     uniform resolution, MaskMap B==0, Emissive==0, no forbidden _Wtr.fbx,
                     and settings.json sharedAssets for LOD1/LOD2).

Examples:
  py validate_cs2_asset.py --validate --name MyLandmark --dir 04_ProjectFiles/MyLandmark
  py validate_cs2_asset.py --placeholder --name MyLandmark --out 04_ProjectFiles/MyLandmark --size 1024
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image

REQUIRED_SUFFIXES = ("_BaseColor", "_Normal", "_MaskMap", "_ControlMask", "_Emissive")
VALID_SIZES = {512, 1024, 2048, 4096}


def save_rgba(arr: np.ndarray, path: str):
    Image.fromarray(arr, mode="RGBA").save(path, format="PNG")
    print(f"  [WROTE] {path} ({arr.shape[1]}x{arr.shape[0]} RGBA)")


def save_rgb(arr: np.ndarray, path: str):
    Image.fromarray(arr, mode="RGB").save(path, format="PNG")
    print(f"  [WROTE] {path} ({arr.shape[1]}x{arr.shape[0]} RGB)")


def validate_asset_name(name: str):
    if "_" in name:
        sys.exit(
            f"[ERROR] Asset name '{name}' contains '_'. "
            "CS2 AssetPipeline treats '_' as a reserved shader-suffix delimiter. "
            f"Use pure PascalCase without underscores, e.g. '{name.replace('_', '')}'."
        )
    try:
        name.encode("ascii")
    except UnicodeEncodeError:
        sys.exit(f"[ERROR] Asset name '{name}' must be pure ASCII.")


def generate_placeholders(name: str, out_dir: str, size: int = 1024):
    os.makedirs(out_dir, exist_ok=True)
    print(f"[Placeholder] Generating {size}x{size} CS2 5-map set for '{name}'...")
    base = np.full((size, size, 4), (204, 196, 182, 255), dtype=np.uint8)
    step = max(32, size // 16)
    base[::step, :, :3] = (176, 168, 154)
    base[:, ::step, :3] = (176, 168, 154)
    save_rgba(base, os.path.join(out_dir, f"{name}_BaseColor.png"))

    normal = np.full((size, size, 3), (128, 128, 255), dtype=np.uint8)
    save_rgb(normal, os.path.join(out_dir, f"{name}_Normal.png"))

    mask = np.zeros((size, size, 4), dtype=np.uint8)
    mask[:, :, 3] = 50
    save_rgba(mask, os.path.join(out_dir, f"{name}_MaskMap.png"))

    ctrl = np.zeros((size, size, 4), dtype=np.uint8)
    save_rgba(ctrl, os.path.join(out_dir, f"{name}_ControlMask.png"))

    emis = np.zeros((size, size, 3), dtype=np.uint8)
    save_rgb(emis, os.path.join(out_dir, f"{name}_Emissive.png"))
    print("[DONE] Placeholder textures ready.")


def _load_gray(path: str | None, size_wh: tuple[int, int], default_val: int = 0) -> np.ndarray:
    if path and os.path.isfile(path):
        img = Image.open(path).convert("L")
        if img.size != size_wh:
            img = img.resize(size_wh, Image.Resampling.LANCZOS)
        return np.array(img, dtype=np.uint8)
    return np.full((size_wh[1], size_wh[0]), default_val, dtype=np.uint8)


def _find_first(src_dir: str, candidates: list[str]) -> str | None:
    for c in candidates:
        p = os.path.join(src_dir, c)
        if os.path.isfile(p):
            return p
    return None


def pack_pbr(name: str, src_dir: str, out_dir: str, flip_normal_y: bool = False, force_zero_emissive: bool = True):
    os.makedirs(out_dir, exist_ok=True)
    base_path = _find_first(src_dir, [f"{name}_base.png", f"{name}_BaseColor.png", "base.png", "albedo.png"])
    if not base_path:
        sys.exit(f"[ERROR] Missing BaseColor source in {src_dir}")

    base_img = Image.open(base_path).convert("RGBA")
    size_wh = base_img.size
    base_arr = np.array(base_img, dtype=np.uint8)
    opac_path = _find_first(src_dir, [f"{name}_opacity.png", "opacity.png"])
    if opac_path:
        base_arr[:, :, 3] = _load_gray(opac_path, size_wh, 255)
    save_rgba(base_arr, os.path.join(out_dir, f"{name}_BaseColor.png"))

    nor_path = _find_first(src_dir, [f"{name}_nor.png", f"{name}_Normal.png", "nor.png", "normal.png"])
    if nor_path:
        nor_img = Image.open(nor_path).convert("RGB")
        if nor_img.size != size_wh:
            nor_img = nor_img.resize(size_wh, Image.Resampling.LANCZOS)
        nor_arr = np.array(nor_img, dtype=np.uint8)
        if flip_normal_y:
            nor_arr[:, :, 1] = 255 - nor_arr[:, :, 1]
    else:
        nor_arr = np.full((size_wh[1], size_wh[0], 3), (128, 128, 255), dtype=np.uint8)
    save_rgb(nor_arr, os.path.join(out_dir, f"{name}_Normal.png"))

    mask_arr = np.zeros((size_wh[1], size_wh[0], 4), dtype=np.uint8)
    mask_arr[:, :, 0] = _load_gray(_find_first(src_dir, [f"{name}_metal.png", "metal.png", "metallic.png"]), size_wh, 0)
    mask_arr[:, :, 1] = _load_gray(_find_first(src_dir, [f"{name}_coat.png", "coat.png"]), size_wh, 0)
    mask_arr[:, :, 2] = 0
    gloss_path = _find_first(src_dir, [f"{name}_gloss.png", "gloss.png", "smooth.png"])
    rough_path = _find_first(src_dir, [f"{name}_rough.png", "rough.png", "roughness.png"])
    if gloss_path:
        mask_arr[:, :, 3] = _load_gray(gloss_path, size_wh, 50)
    elif rough_path:
        mask_arr[:, :, 3] = 255 - _load_gray(rough_path, size_wh, 205)
    else:
        mask_arr[:, :, 3] = 50
    save_rgba(mask_arr, os.path.join(out_dir, f"{name}_MaskMap.png"))

    ctrl_path = _find_first(src_dir, [f"{name}_ControlMask.png", "controlmask.png"])
    ctrl_arr = np.array(Image.open(ctrl_path).convert("RGBA").resize(size_wh), dtype=np.uint8) if ctrl_path else np.zeros((size_wh[1], size_wh[0], 4), dtype=np.uint8)
    snow_path = _find_first(src_dir, [f"{name}_snowremove.png", "snowremove.png"])
    if snow_path:
        ctrl_arr[:, :, 3] = _load_gray(snow_path, size_wh, 0)
    save_rgba(ctrl_arr, os.path.join(out_dir, f"{name}_ControlMask.png"))

    if force_zero_emissive:
        emis_arr = np.zeros((size_wh[1], size_wh[0], 3), dtype=np.uint8)
    else:
        emis_path = _find_first(src_dir, [f"{name}_Emissive.png", f"{name}_emis.png", "emissive.png"])
        emis_arr = np.array(Image.open(emis_path).convert("RGB").resize(size_wh), dtype=np.uint8) if emis_path else np.zeros((size_wh[1], size_wh[0], 3), dtype=np.uint8)
    save_rgb(emis_arr, os.path.join(out_dir, f"{name}_Emissive.png"))
    print("[DONE] CS2 PBR pack completed.")


def validate_folder(asset_dir: str, name: str, allow_emissive: bool = False, allow_wtr: bool = False) -> int:
    adir = Path(asset_dir)
    print(f"[Validate] Auditing CS2 asset folder: {adir}")
    errors = 0

    if "_" in name:
        print(f"  [ERROR] Asset name '{name}' contains '_' (reserved suffix delimiter in CS2!)")
        errors += 1
    else:
        print(f"  [OK] Asset name '{name}' has no underscores")

    try:
        str(adir.resolve()).encode("ascii")
        print("  [OK] Resolved path is pure ASCII")
    except UnicodeEncodeError:
        print(f"  [ERROR] Non-ASCII characters in path: {adir.resolve()}")
        errors += 1

    main_fbx = adir / f"{name}.fbx"
    if main_fbx.is_file():
        print(f"  [OK] Main FBX: {main_fbx.name} ({main_fbx.stat().st_size:,} bytes)")
    else:
        print(f"  [ERROR] Missing main FBX: {main_fbx}")
        errors += 1

    # Check deprecated _Wtr.fbx
    wtr_fbx = adir / f"{name}_Wtr.fbx"
    if wtr_fbx.is_file():
        if allow_wtr:
            print(f"  [WARN] Found {wtr_fbx.name} (--allow-wtr set; note CS2 v1.7.0f1 lacks _Wtr shader!)")
        else:
            print(f"  [ERROR] Forbidden {wtr_fbx.name} found! CS2 v1.7.0f1 compiles _Wtr as opaque Default shader; use PBR water on main mesh instead.")
            errors += 1

    # Check 5 required PNGs
    sizes = set()
    for suf in REQUIRED_SUFFIXES:
        p = adir / f"{name}{suf}.png"
        if not p.is_file():
            print(f"  [ERROR] Missing texture: {p.name}")
            errors += 1
            continue
        with Image.open(p) as img:
            sizes.add(img.size)
            dim_ok = img.size[0] in VALID_SIZES and img.size[1] in VALID_SIZES
            tag = "OK" if dim_ok else "WARN"
            print(f"  [{tag}] {p.name} -> {img.size[0]}x{img.size[1]} mode={img.mode}")
            if suf == "_MaskMap":
                arr = np.array(img.convert("RGBA"))
                bmax = int(arr[:, :, 2].max())
                if bmax > 0:
                    print(f"  [ERROR] _MaskMap Blue channel max={bmax} (CS2 requires B == 0!)")
                    errors += 1
                else:
                    print("  [OK] _MaskMap B channel == 0")
            elif suf == "_Emissive":
                arr = np.array(img.convert("RGB"))
                emax = int(arr.max())
                if emax > 0 and not allow_emissive:
                    print(f"  [ERROR] _Emissive max={emax} > 0 (triggers CS2 DecorativeLight 24/7 daytime HDR blowout! Use _Win.fbx instead or pass --allow-emissive)")
                    errors += 1
                else:
                    print(f"  [OK] _Emissive max == {emax}")

    if len(sizes) > 1:
        print(f"  [ERROR] Mixed texture resolutions detected: {sizes}")
        errors += 1
    elif len(sizes) == 1:
        print(f"  [OK] Uniform texture resolution: {next(iter(sizes))}")

    # Check LOD1/LOD2 sharedAssets in settings.json
    lods = [i for i in (1, 2) if (adir / f"{name}_LOD{i}.fbx").is_file()]
    if lods:
        sp = adir / "settings.json"
        if not sp.is_file():
            print(f"  [ERROR] Found LOD{lods} FBX(s) but missing settings.json sharedAssets!")
            errors += 1
        else:
            cfg = json.loads(sp.read_text(encoding="utf-8"))
            shared = cfg.get("sharedAssets", {})
            missing_keys = [
                f"{name}_LOD{i}{suf}.png"
                for i in lods for suf in REQUIRED_SUFFIXES
                if shared.get(f"{name}_LOD{i}{suf}.png") != f"{name}{suf}.png"
            ]
            if missing_keys:
                print(f"  [ERROR] settings.json missing/mismatched sharedAssets: {missing_keys[:5]}")
                errors += 1
            else:
                print(f"  [OK] settings.json sharedAssets verified for LOD{lods} ({len(lods)*5} entries)")

    print(f"[RESULT] Validation finished with {errors} error(s).")
    return errors


def main():
    ap = argparse.ArgumentParser(description="CS2 v1.7.0f1+ PBR Texture Packer & Strict Asset Validator")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--placeholder", action="store_true")
    mode.add_argument("--pack", action="store_true")
    mode.add_argument("--validate", action="store_true")
    ap.add_argument("--name", required=True, help="PascalCase CS2 asset name (NO underscores)")
    ap.add_argument("--src", help="Source texture folder (for --pack)")
    ap.add_argument("--out", help="Output folder (for --placeholder / --pack)")
    ap.add_argument("--dir", help="Asset folder to validate (for --validate)")
    ap.add_argument("--size", type=int, default=1024)
    ap.add_argument("--flip-normal-y", action="store_true")
    ap.add_argument("--allow-emissive", action="store_true", help="Permit non-black _Emissive.png")
    ap.add_argument("--allow-wtr", action="store_true", help="Downgrade _Wtr.fbx from error to warning")
    args = ap.parse_args()

    if args.placeholder:
        validate_asset_name(args.name)
        if not args.out:
            ap.error("--placeholder requires --out")
        generate_placeholders(args.name, args.out, args.size)
    elif args.pack:
        validate_asset_name(args.name)
        if not args.src or not args.out:
            ap.error("--pack requires --src and --out")
        pack_pbr(args.name, args.src, args.out, args.flip_normal_y, force_zero_emissive=not args.allow_emissive)
    elif args.validate:
        if not args.dir:
            ap.error("--validate requires --dir")
        errs = validate_folder(args.dir, args.name, allow_emissive=args.allow_emissive, allow_wtr=args.allow_wtr)
        sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
