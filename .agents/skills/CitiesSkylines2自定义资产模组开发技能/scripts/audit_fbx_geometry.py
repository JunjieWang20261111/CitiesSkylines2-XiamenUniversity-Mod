"""
Cities: Skylines II — Portable Headless Blender FBX Geometry & Z-Fighting Auditor
=================================================================================
Imports <Name>.fbx, _LOD1.fbx, _LOD2.fbx, _Win.fbx, _Gls.fbx in Blender and checks:
  1) Vertex count budget (< 38,000 Blender target, < 50,000 hard error)
  2) Material slot law (main/LOD == 1 matching asset name; _Win/_Gls == 0)
  3) Anti-terrain Z-fighting (low_horiz < 0.10m == 0, down_horiz == 0)
  4) 2D SAT coplanar overlapping face detector (catches same-plane wall Z-fighting!)

Usage:
  "E:\\Blender\\blender.exe" -b --factory-startup --python-exit-code 1 -P audit_fbx_geometry.py -- --dir <AssetDir> --name <AssetName>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
import bpy
import numpy as np


def _tri_overlap_2d(p1: list[np.ndarray], p2: list[np.ndarray]) -> bool:
    def shrink(tri, eps=0.04):
        c = (tri[0] + tri[1] + tri[2]) / 3.0
        return [p + (c - p) * eps for p in tri]

    a = shrink(p1)
    b = shrink(p2)
    for poly in (a, b):
        for i in range(3):
            e = poly[(i + 1) % 3] - poly[i]
            ax = np.array([-e[1], e[0]])
            nrm = float(np.linalg.norm(ax))
            if nrm < 1e-8:
                return False
            ax /= nrm
            pa = [float(np.dot(v, ax)) for v in a]
            pb = [float(np.dot(v, ax)) for v in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def audit_one(fbx_path: Path, asset_name: str, check_coplanar: bool, coplanar_min_area: float, max_verts: int) -> int:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    errors = 0
    if len(meshes) != 1:
        print(f"  [ERROR] {fbx_path.name}: expected 1 mesh object, found {len(meshes)}")
        return 1

    obj = meshes[0]
    me = obj.data
    mw = obj.matrix_world
    me.calc_loop_triangles()

    is_special = fbx_path.stem.endswith(("_Win", "_Gls"))
    n_verts = len(me.vertices)
    n_tris = len(me.loop_triangles)
    n_mats = len(me.materials)

    # 1. Material slot check
    if is_special:
        if n_mats != 0:
            print(f"  [ERROR] {fbx_path.name}: special submesh MUST have 0 materials, found {n_mats}!")
            errors += 1
    else:
        if n_mats != 1 or me.materials[0].name != asset_name:
            got = [m.name if m else None for m in me.materials]
            print(f"  [ERROR] {fbx_path.name}: expected 1 material named '{asset_name}', got {got}")
            errors += 1

    # 2. Vertex budget
    if n_verts >= max_verts:
        print(f"  [ERROR] {fbx_path.name}: vertices={n_verts:,} >= hard cap {max_verts:,}")
        errors += 1
    elif n_verts > 38000:
        print(f"  [WARN]  {fbx_path.name}: vertices={n_verts:,} > 38,000 (risk approaching Unity 65,535 split cap)")

    # 3. World-space bounds + low_horiz / down_horiz
    verts = np.array([list(mw @ v.co) for v in me.vertices], dtype=np.float64)
    lo = verts.min(axis=0)
    hi = verts.max(axis=0)

    low_horiz = 0
    down_horiz = 0
    tris_data = []
    for t in me.loop_triangles:
        pts = [verts[i] for i in t.vertices]
        cr = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        ar = 0.5 * float(np.linalg.norm(cr))
        if ar < 1e-6:
            continue
        n = cr / (2.0 * ar)
        if not is_special and abs(n[2]) > 0.7:
            min_z = min(p[2] for p in pts)
            if min_z < 0.10:
                low_horiz += 1
            if n[2] < -0.7:
                down_horiz += 1
        if check_coplanar and not is_special and ar >= coplanar_min_area:
            d = float(np.dot(n, pts[0]))
            c = (pts[0] + pts[1] + pts[2]) / 3.0
            tris_data.append((n, d, np.min(pts, axis=0), np.max(pts, axis=0), c, ar, pts))

    if low_horiz > 0:
        print(f"  [WARN]  {fbx_path.name}: low_horiz(<0.10m)={low_horiz} (risk terrain Z-fighting if exposed!)")
    if down_horiz > 0:
        print(f"  [WARN]  {fbx_path.name}: down_horiz(nz<-0.7)={down_horiz}")

    # 4. 2D SAT coplanar overlap audit
    coplanar_hits = []
    if check_coplanar and tris_data:
        buckets: dict[tuple[float, float, float], list[int]] = {}
        for idx, (n, *_rest) in enumerate(tris_data):
            buckets.setdefault((round(float(n[0]), 1), round(float(n[1]), 1), round(float(n[2]), 1)), []).append(idx)
        for idxs in buckets.values():
            m = len(idxs)
            for a_i in range(m):
                i = idxs[a_i]
                n1, d1, lo1, hi1, c1, ar1, pts1 = tris_data[i]
                up = np.array([0.0, 0.0, 1.0]) if abs(n1[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
                u_ax = np.cross(up, n1)
                u_ax /= np.linalg.norm(u_ax)
                v_ax = np.cross(n1, u_ax)
                p1_2d = [np.array([np.dot(p, u_ax), np.dot(p, v_ax)]) for p in pts1]
                for b_i in range(a_i + 1, m):
                    j = idxs[b_i]
                    n2, d2, lo2, hi2, c2, ar2, pts2 = tris_data[j]
                    if float(np.dot(n1, n2)) < 0.999:
                        continue
                    sep = abs(d1 - d2)
                    if sep > 0.025:
                        continue
                    if np.any(hi1 < lo2 - 0.02) or np.any(hi2 < lo1 - 0.02):
                        continue
                    p2_2d = [np.array([np.dot(p, u_ax), np.dot(p, v_ax)]) for p in pts2]
                    if _tri_overlap_2d(p1_2d, p2_2d):
                        coplanar_hits.append((sep, (c1 + c2) * 0.5, tuple(round(float(x), 2) for x in n1), min(ar1, ar2)))

    print(
        f"  [{'OK' if errors == 0 else 'FAIL'}] {fbx_path.name:34s} | "
        f"verts={n_verts:6,d} tris={n_tris:6,d} mats={n_mats} | "
        f"low_h={low_horiz} dn_h={down_horiz} coplanar(>={coplanar_min_area}m2)={len(coplanar_hits)} | "
        f"X[{lo[0]:.1f},{hi[0]:.1f}] Y[{lo[1]:.1f},{hi[1]:.1f}] Z[{lo[2]:.2f},{hi[2]:.1f}]"
    )
    if coplanar_hits:
        coplanar_hits.sort(key=lambda x: -x[3])
        for sep, mid, nrm, ar in coplanar_hits[:8]:
            print(f"        [Z-FIGHT] area={ar:6.2f}m2 sep={sep:.4f}m n={nrm} xyz=({mid[0]:.1f}, {mid[1]:.1f}, {mid[2]:.1f})")
    return errors


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="CS2 FBX Geometry & Z-Fighting Auditor")
    ap.add_argument("--dir", required=True, help="CS2 asset folder containing FBX files")
    ap.add_argument("--name", required=True, help="Base asset name (no underscores)")
    ap.add_argument("--skip-coplanar", action="store_true", help="Skip 2D SAT coplanar scan")
    ap.add_argument("--min-area", type=float, default=0.5, help="Min triangle area (m^2) for coplanar scan (default 0.5)")
    ap.add_argument("--max-verts", type=int, default=50000, help="Hard vertex limit (default 50000)")
    args = ap.parse_args(argv)

    adir = Path(args.dir)
    suffixes = ["", "_LOD1", "_LOD2", "_Win", "_Gls"]
    targets = [adir / f"{args.name}{s}.fbx" for s in suffixes if (adir / f"{args.name}{s}.fbx").is_file()]
    if not targets:
        sys.exit(f"[ERROR] No FBX files found for '{args.name}' in {adir}")

    print(f"[FBX Audit] Scanning {len(targets)} FBX file(s) in {adir}:")
    total_errors = 0
    for fbx in targets:
        total_errors += audit_one(fbx, args.name, not args.skip_coplanar, args.min_area, args.max_verts)

    print(f"[RESULT] FBX geometry audit finished with {total_errors} error(s).")
    sys.exit(1 if total_errors else 0)


if __name__ == "__main__":
    main()
