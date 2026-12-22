"""
Cities: Skylines II - PBR Texture Packer & Validator (Python 3.14 + Pillow + NumPy)
===================================================================================
Supports two modes:
  1) --placeholder : Generate a valid 5-map placeholder texture set for rapid CS2
                     Asset Importer blockout testing (no broken black/magenta shaders).
  2) --pack        : Pack ArmorPaint / Photoshop PBR maps into strict CS2 5-map format:
                       <Name>_BaseColor.png   (RGB Albedo, A Opacity)
                       <Name>_Normal.png      (OpenGL +Y Normal; use --flip-normal-y if DirectX)
                       <Name>_MaskMap.png     (R=Metallic, G=Coat, B=0, A=Glossiness=1-Roughness)
                       <Name>_ControlMask.png (RGB=Color Masks, A=Snow Remove: White=No Snow)
                       <Name>_Emissive.png    (RGB Self-illumination)
  3) --validate    : Audit an existing CS2 asset folder for naming, resolution, channels & size.

Examples:
  python 06_Scripts\\pack_cs2_textures.py --placeholder --name XMU_QunxianHall --out 04_ProjectFiles\\XMU_QunxianHall --size 1024
  python 06_Scripts\\pack_cs2_textures.py --pack --name XMU_QunxianHall --src 03_Texture_Sources\\M1_QunxianHall --out 04_ProjectFiles\\XMU_QunxianHall
  python 06_Scripts\\pack_cs2_textures.py --validate --dir 04_ProjectFiles\\XMU_QunxianHall --name XMU_QunxianHall
"""

import argparse
import os
import sys
import numpy as np
from PIL import Image

REQUIRED_SUFFIXES = ("_BaseColor", "_Normal", "_MaskMap", "_ControlMask", "_Emissive")
VALID_SIZES = {512, 1024, 2048, 4096}


def save_rgba(arr_uint8: np.ndarray, path: str):
    Image.fromarray(arr_uint8, mode="RGBA").save(path, format="PNG")
    print(f"  [WROTE] {path} ({arr_uint8.shape[1]}x{arr_uint8.shape[0]} RGBA)")


def save_rgb(arr_uint8: np.ndarray, path: str):
    Image.fromarray(arr_uint8, mode="RGB").save(path, format="PNG")
    print(f"  [WROTE] {path} ({arr_uint8.shape[1]}x{arr_uint8.shape[0]} RGB)")


def generate_placeholders(name: str, out_dir: str, size: int = 1024):
    os.makedirs(out_dir, exist_ok=True)
    print(f"[Placeholder Mode] Generating {size}x{size} CS2 PBR test maps for '{name}'...")

    # 1. BaseColor: Subtle warm granite gray with faint grid lines for visual scale feedback
    base = np.zeros((size, size, 4), dtype=np.uint8)
    base[:, :, 0] = 202
    base[:, :, 1] = 194
    base[:, :, 2] = 180
    base[:, :, 3] = 255  # 100% Opaque
    step = max(32, size // 16)
    base[::step, :, :3] = (176, 168, 154)
    base[:, ::step, :3] = (176, 168, 154)
    save_rgba(base, os.path.join(out_dir, f"{name}_BaseColor.png"))

    # 2. Normal: Flat OpenGL normal (128, 128, 255)
    normal = np.zeros((size, size, 3), dtype=np.uint8)
    normal[:, :, 0] = 128
    normal[:, :, 1] = 128
    normal[:, :, 2] = 255
    save_rgb(normal, os.path.join(out_dir, f"{name}_Normal.png"))

    # 3. MaskMap: R=Metallic(0), G=Coat(0), B=Unused(0), A=Glossiness(50 ~ rough matte stone)
    mask = np.zeros((size, size, 4), dtype=np.uint8)
    mask[:, :, 3] = 50
    save_rgba(mask, os.path.join(out_dir, f"{name}_MaskMap.png"))

    # 4. ControlMask: RGB=0 (no recolor), A=0 (normal snow accumulation)
    ctrl = np.zeros((size, size, 4), dtype=np.uint8)
    save_rgba(ctrl, os.path.join(out_dir, f"{name}_ControlMask.png"))

    # 5. Emissive: Black (no glow during blockout phase)
    emis = np.zeros((size, size, 3), dtype=np.uint8)
    save_rgb(emis, os.path.join(out_dir, f"{name}_Emissive.png"))

    print("[DONE] Placeholder textures ready for CS2 Asset Importer!")


def load_gray(path: str, size_wh: tuple[int, int], default_val: int = 0) -> np.ndarray:
    if path and os.path.isfile(path):
        img = Image.open(path).convert("L")
        if img.size != size_wh:
            img = img.resize(size_wh, Image.Resampling.LANCZOS)
        return np.array(img, dtype=np.uint8)
    return np.full((size_wh[1], size_wh[0]), default_val, dtype=np.uint8)


def find_first(src_dir: str, candidates: list[str]) -> str | None:
    for c in candidates:
        p = os.path.join(src_dir, c)
        if os.path.isfile(p):
            return p
    return None


def pack_pbr(name: str, src_dir: str, out_dir: str, flip_normal_y: bool = False):
    os.makedirs(out_dir, exist_ok=True)
    print(f"[Pack Mode] Packing textures from '{src_dir}' -> '{out_dir}' for '{name}'...")

    base_path = find_first(src_dir, [f"{name}_base.png", f"{name}_BaseColor.png", "base.png", "albedo.png"])
    if not base_path:
        sys.exit(f"[ERROR] Could not find BaseColor source in {src_dir}")

    base_img = Image.open(base_path).convert("RGBA")
    size_wh = base_img.size
    if size_wh[0] not in VALID_SIZES or size_wh[1] not in VALID_SIZES:
        print(f"  [WARN] Resolution {size_wh} is outside standard CS2 sizes {sorted(VALID_SIZES)}")

    opac_path = find_first(src_dir, [f"{name}_opacity.png", "opacity.png"])
    base_arr = np.array(base_img, dtype=np.uint8)
    if opac_path:
        base_arr[:, :, 3] = load_gray(opac_path, size_wh, 255)
    save_rgba(base_arr, os.path.join(out_dir, f"{name}_BaseColor.png"))

    # Normal (OpenGL +Y)
    nor_path = find_first(src_dir, [f"{name}_nor.png", f"{name}_Normal.png", "nor.png", "normal.png"])
    if nor_path:
        nor_img = Image.open(nor_path).convert("RGB")
        if nor_img.size != size_wh:
            nor_img = nor_img.resize(size_wh, Image.Resampling.LANCZOS)
        nor_arr = np.array(nor_img, dtype=np.uint8)
        if flip_normal_y:
            nor_arr[:, :, 1] = 255 - nor_arr[:, :, 1]
            print("  [INFO] Flipped Normal G channel (DirectX -> OpenGL)")
    else:
        nor_arr = np.full((size_wh[1], size_wh[0], 3), (128, 128, 255), dtype=np.uint8)
        print("  [INFO] No Normal map found; using flat OpenGL normal.")
    save_rgb(nor_arr, os.path.join(out_dir, f"{name}_Normal.png"))

    # MaskMap: R=Metallic, G=Coat, B=0, A=Glossiness (1 - Roughness)
    metal_path = find_first(src_dir, [f"{name}_metal.png", "metal.png", "metallic.png"])
    coat_path = find_first(src_dir, [f"{name}_coat.png", "coat.png"])
    rough_path = find_first(src_dir, [f"{name}_rough.png", "rough.png", "roughness.png"])
    gloss_path = find_first(src_dir, [f"{name}_gloss.png", "gloss.png", "smooth.png"])

    mask_arr = np.zeros((size_wh[1], size_wh[0], 4), dtype=np.uint8)
    mask_arr[:, :, 0] = load_gray(metal_path, size_wh, 0)
    mask_arr[:, :, 1] = load_gray(coat_path, size_wh, 0)
    mask_arr[:, :, 2] = 0  # CS2 spec: Blue channel must be black
    if gloss_path:
        mask_arr[:, :, 3] = load_gray(gloss_path, size_wh, 50)
    elif rough_path:
        mask_arr[:, :, 3] = 255 - load_gray(rough_path, size_wh, 205)
        print("  [INFO] Inverted Roughness -> Glossiness for MaskMap Alpha")
    else:
        mask_arr[:, :, 3] = 50
    save_rgba(mask_arr, os.path.join(out_dir, f"{name}_MaskMap.png"))

    # ControlMask: RGB color masks, A snow remove (white = no snow)
    ctrl_path = find_first(src_dir, [f"{name}_ControlMask.png", "controlmask.png"])
    snow_path = find_first(src_dir, [f"{name}_snowremove.png", "snowremove.png"])
    if ctrl_path:
        ctrl_img = Image.open(ctrl_path).convert("RGBA")
        if ctrl_img.size != size_wh:
            ctrl_img = ctrl_img.resize(size_wh, Image.Resampling.LANCZOS)
        ctrl_arr = np.array(ctrl_img, dtype=np.uint8)
    else:
        ctrl_arr = np.zeros((size_wh[1], size_wh[0], 4), dtype=np.uint8)
    if snow_path:
        ctrl_arr[:, :, 3] = load_gray(snow_path, size_wh, 0)
    save_rgba(ctrl_arr, os.path.join(out_dir, f"{name}_ControlMask.png"))

    # Emissive
    emis_path = find_first(src_dir, [f"{name}_Emissive.png", f"{name}_emis.png", "emissive.png", "emis.png"])
    if emis_path:
        emis_img = Image.open(emis_path).convert("RGB")
        if emis_img.size != size_wh:
            emis_img = emis_img.resize(size_wh, Image.Resampling.LANCZOS)
        emis_arr = np.array(emis_img, dtype=np.uint8)
    else:
        emis_arr = np.zeros((size_wh[1], size_wh[0], 3), dtype=np.uint8)
    save_rgb(emis_arr, os.path.join(out_dir, f"{name}_Emissive.png"))
    print("[DONE] CS2 PBR texture pack completed!")


def validate_asset_name(name: str):
    if "_" in name:
        sys.exit(
            f"[ERROR] Asset name '{name}' contains underscore '_'. "
            "CS2 AssetPipeline treats '_' as a reserved shader-suffix delimiter "
            "(e.g. 'XMU_QunxianHall_BaseColor.png' breaks with 'Suffix _QunxianHall does not resolve'). "
            f"Use PascalCase without underscores instead, e.g. '{name.replace('_', '')}'."
        )
    try:
        name.encode("ascii")
    except UnicodeEncodeError:
        sys.exit(f"[ERROR] Asset name '{name}' must be pure ASCII.")


def validate_folder(asset_dir: str, name: str) -> int:
    print(f"[Validate Mode] Checking CS2 asset folder: {asset_dir}")
    errors = 0

    if "_" in name:
        print(f"  [ERROR] Asset name '{name}' contains '_' (CS2 will fail to bind textures!)")
        errors += 1
    else:
        print(f"  [OK] Asset name '{name}' has no underscores (safe for CS2 shader suffix parsing)")

    # ASCII path check
    try:
        asset_dir.encode("ascii")
        print("  [OK] Path is pure ASCII (safe for CS2 Asset Importer)")
    except UnicodeEncodeError:
        print(f"  [ERROR] Non-ASCII characters in path: {asset_dir}")
        errors += 1

    # FBX check
    fbx_path = os.path.join(asset_dir, f"{name}.fbx")
    if os.path.isfile(fbx_path):
        print(f"  [OK] Found main mesh FBX: {name}.fbx ({os.path.getsize(fbx_path):,} bytes)")
    else:
        print(f"  [ERROR] Missing main mesh FBX: {fbx_path}")
        errors += 1

    # Texture check
    sizes = set()
    for suf in REQUIRED_SUFFIXES:
        tex_path = os.path.join(asset_dir, f"{name}{suf}.png")
        if not os.path.isfile(tex_path):
            print(f"  [ERROR] Missing texture: {name}{suf}.png")
            errors += 1
            continue
        with Image.open(tex_path) as img:
            sizes.add(img.size)
            ok_dim = img.size[0] in VALID_SIZES and img.size[1] in VALID_SIZES
            status = "OK" if ok_dim else "WARN"
            print(f"  [{status}] {name}{suf}.png -> {img.size[0]}x{img.size[1]} mode={img.mode}")
            if suf == "_MaskMap":
                arr = np.array(img.convert("RGBA"))
                if np.any(arr[:, :, 2] > 0):
                    print("  [WARN] _MaskMap Blue channel has non-zero pixels (CS2 expects black)")

    if len(sizes) > 1:
        print(f"  [WARN] Mixed texture resolutions detected: {sizes} (matching resolution recommended)")
    elif len(sizes) == 1:
        print(f"  [OK] All textures share uniform resolution: {next(iter(sizes))}")

    print(f"[RESULT] Validation finished with {errors} error(s).")
    return errors


def main():
    parser = argparse.ArgumentParser(description="CS2 PBR Texture Packer & Validator")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--placeholder", action="store_true", help="Generate placeholder 5-map set")
    group.add_argument("--pack", action="store_true", help="Pack ArmorPaint/PS textures into CS2 format")
    group.add_argument("--validate", action="store_true", help="Validate an existing CS2 asset folder")

    parser.add_argument("--name", required=True, help="Exact asset name, e.g., XMU_QunxianHall")
    parser.add_argument("--src", help="Source texture folder (for --pack)")
    parser.add_argument("--out", help="Output asset folder (for --placeholder / --pack)")
    parser.add_argument("--dir", help="Asset folder to validate (for --validate)")
    parser.add_argument("--size", type=int, default=1024, help="Placeholder texture size (default 1024)")
    parser.add_argument("--flip-normal-y", action="store_true", help="Convert DirectX normal to OpenGL")
    args = parser.parse_args()

    if args.placeholder:
        validate_asset_name(args.name)
        if not args.out:
            sys.exit("--out is required for --placeholder")
        generate_placeholders(args.name, args.out, args.size)
    elif args.pack:
        validate_asset_name(args.name)
        if not args.src or not args.out:
            sys.exit("--src and --out are required for --pack")
        pack_pbr(args.name, args.src, args.out, args.flip_normal_y)
    elif args.validate:
        target = args.dir or args.out
        if not target:
            sys.exit("--dir is required for --validate")
        sys.exit(validate_folder(target, args.name))


if __name__ == "__main__":
    main()
