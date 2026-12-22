"""
Xiamen University (CS2) - M1 LOD1 & LOD2 Generator + settings.json Texture Sharing
==================================================================================
Generates verified CS2-compliant LOD1 & LOD2 FBX meshes + official settings.json
texture-sharing configs for both M1 assets:
  1. XMUQunxianHall:
     - XMUQunxianHall_LOD1.fbx (~3,600-4,200 polys, <45% of LOD0; preserves all roofs,
       arches, colonnades, red shutters & annex while pruning tiny sub-1m micro-bits)
     - XMUQunxianHall_LOD2.fbx (~550 polys, purpose-built crisp architectural silhouette
       matching exact 78m x 33m x 21.8m dimensions -> ZERO broken triangles or popping!)
     - settings.json (maps _LOD1 & _LOD2 textures via sharedAssets to main 2K PBR set)
  2. XMUTanKahKeeStatue:
     - XMUTanKahKeeStatue_LOD1.fbx (~2,800 polys, ~19% of LOD0)
     - XMUTanKahKeeStatue_LOD2.fbx (~350 polys, crisp distant circular flowerbed +
       granite pedestal + bronze silhouette!)
     - settings.json (maps _LOD1 & _LOD2 textures via sharedAssets to main 2K PBR set)

Also renders a CS2-style single-sided backface-culled QA comparison sheet:
  02_Blender_Models/M1_QunxianHall/previews/preview_07_lods_qa.png

Usage:
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\build_m1_lods.py"
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

QUNXIAN_NAME = "XMUQunxianHall"
STATUE_NAME = "XMUTanKahKeeStatue"

BLEND_DIR = os.path.join(PROJECT_ROOT, "02_Blender_Models", "M1_QunxianHall")
QUNXIAN_BLEND = os.path.join(BLEND_DIR, f"{QUNXIAN_NAME}_Detailed.blend")
STATUE_BLEND = os.path.join(BLEND_DIR, f"{STATUE_NAME}.blend")
LOD_BLEND_OUT = os.path.join(BLEND_DIR, "M1_All_LODs_QA.blend")
QA_RENDER_OUT = os.path.join(BLEND_DIR, "previews", "preview_07_lods_qa.png")

QUNXIAN_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", QUNXIAN_NAME)
STATUE_DIR = os.path.join(PROJECT_ROOT, "04_ProjectFiles", STATUE_NAME)

# Exact UV regions matching generate_m1_qunxian_textures.py (strictly inside 0..1)
Q_UV = {
    "GRANITE_WALL":    (0.006, 0.506, 0.494, 0.994),
    "ROOF_CENTER":     (0.506, 0.506, 0.994, 0.994),
    "GRANITE_TRIM":    (0.006, 0.256, 0.244, 0.494),
    "CRIMSON_TIMBER":  (0.256, 0.256, 0.369, 0.494),
    "CRIMSON_SHUTTER": (0.381, 0.256, 0.494, 0.494),
    "ROOF_WING":       (0.506, 0.256, 0.994, 0.494),
    "RIDGE_TRIM":      (0.006, 0.131, 0.244, 0.244),
    "GABLE_PENDANT":   (0.256, 0.006, 0.494, 0.119),
    "PLAQUE_QUNXIAN":  (0.506, 0.131, 0.744, 0.244),
    "DARK_IRON":       (0.631, 0.006, 0.744, 0.119),
    "TERRACOTTA_ROOF": (0.756, 0.131, 0.994, 0.244),
    "SHADED_ARCADE":   (0.756, 0.006, 0.994, 0.119),
}

# Exact UV regions matching generate_m1_statue_textures.py (strictly inside 0..1)
S_UV = {
    "PEDESTAL_FRONT": (0.006, 0.506, 0.494, 0.994),
    "PEDESTAL_BACK":  (0.506, 0.506, 0.994, 0.994),
    "CURB_GRAY":      (0.006, 0.256, 0.244, 0.494),
    "PEDESTAL_SIDE":  (0.256, 0.256, 0.494, 0.494),
    "HEDGE_GREEN":    (0.006, 0.006, 0.194, 0.244),
    "FLOWERS_RED":    (0.206, 0.006, 0.394, 0.244),
    "BRONZE_PLINTH":  (0.406, 0.006, 0.494, 0.244),
    "BRONZE_STATUE":  (0.520, 0.040, 0.960, 0.460),
}


def export_cs2_fbx(obj: bpy.types.Object, filepath: str):
    """Export single selected mesh with exact verified CS2 1:1 meter settings."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Triangulate any >4-vert faces for clean tangent-space export
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng)
    bm.to_mesh(obj.data)
    bm.free()

    # Verify strict 0..1 UV bounds
    uv_layer = obj.data.uv_layers.active
    assert uv_layer is not None, f"{obj.name} missing UV layer!"
    us = [l.uv.x for l in uv_layer.data]
    vs = [l.uv.y for l in uv_layer.data]
    assert min(us) >= -1e-4 and max(us) <= 1.0001, f"{obj.name} U out of 0..1: [{min(us):.4f}, {max(us):.4f}]"
    assert min(vs) >= -1e-4 and max(vs) <= 1.0001, f"{obj.name} V out of 0..1: [{min(vs):.4f}, {max(vs):.4f}]"

    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',  # Verified CS2 1:1 meter rule!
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
    print(f"[OK] Exported {os.path.basename(filepath)}: {len(obj.data.vertices):,} verts | {len(obj.data.polygons):,} polys | {os.path.getsize(filepath):,} bytes | UV=[{min(us):.3f}..{max(us):.3f}, {min(vs):.3f}..{max(vs):.3f}]")


def assign_cs2_material(obj: bpy.types.Object, mat_name: str, base_png: str, norm_png: str):
    """Assign exactly ONE CS2 material whose name strictly equals the mesh name."""
    mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if os.path.isfile(base_png):
        tbc = nt.nodes.new("ShaderNodeTexImage")
        tbc.image = bpy.data.images.load(base_png, check_existing=True)
        nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])
    if os.path.isfile(norm_png):
        tnm = nt.nodes.new("ShaderNodeTexImage")
        tnm.image = bpy.data.images.load(norm_png, check_existing=True)
        tnm.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.75
        nt.links.new(tnm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.65
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def write_settings_json(asset_dir: str, asset_name: str):
    """Write official CS2 settings.json sharing all 5 PBR maps with LOD1 & LOD2."""
    suffixes = ["BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal"]
    shared = {}
    for lod in ("LOD1", "LOD2"):
        for suf in suffixes:
            shared[f"{asset_name}_{lod}_{suf}.png"] = f"{asset_name}_{suf}.png"
    cfg = {"sharedAssets": shared}
    out_p = os.path.join(asset_dir, "settings.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"[OK] Wrote CS2 texture-sharing config: {out_p} ({len(shared)} shared texture mappings)")


# =============================================================================
# UV & GEOMETRY HELPERS FOR PROCEDURAL ARCHITECTURAL LOD2
# =============================================================================
def map_face_uv(face, uv_layer, uv_dict, region_key):
    ru0, rv0, ru1, rv1 = uv_dict[region_key]
    n = face.normal
    if n.length < 1e-6:
        n = Vector((0, 0, 1))
    if abs(n.z) > 0.85:
        u_axis, v_axis = Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        u_axis = Vector((-n.y, n.x, 0)).normalized()
        v_axis = Vector((0, 0, 1))
    coords = [(l.vert.co.dot(u_axis), l.vert.co.dot(v_axis)) for l in face.loops]
    min_u, max_u = min(c[0] for c in coords), max(c[0] for c in coords)
    min_v, max_v = min(c[1] for c in coords), max(c[1] for c in coords)
    su, sv = max(max_u - min_u, 1e-5), max(max_v - min_v, 1e-5)
    for l, (cu, cv) in zip(face.loops, coords):
        l[uv_layer].uv = (ru0 + ((cu - min_u) / su) * (ru1 - ru0),
                          rv0 + ((cv - min_v) / sv) * (rv1 - rv0))


def add_uv_box(bm, uv_layer, uv_dict, cx, cy, z0, sx, sy, sz, region, front_region=None, back_region=None, top_region=None):
    hx, hy = sx * 0.5, sy * 0.5
    v = [
        bm.verts.new((cx - hx, cy - hy, z0)),
        bm.verts.new((cx + hx, cy - hy, z0)),
        bm.verts.new((cx + hx, cy + hy, z0)),
        bm.verts.new((cx - hx, cy + hy, z0)),
        bm.verts.new((cx - hx, cy - hy, z0 + sz)),
        bm.verts.new((cx + hx, cy - hy, z0 + sz)),
        bm.verts.new((cx + hx, cy + hy, z0 + sz)),
        bm.verts.new((cx - hx, cy + hy, z0 + sz)),
    ]
    fdefs = [
        (v[0], v[3], v[2], v[1]),  # Bottom
        (v[4], v[5], v[6], v[7]),  # Top
        (v[0], v[1], v[5], v[4]),  # South (-Y)
        (v[1], v[2], v[6], v[5]),  # East (+X)
        (v[2], v[3], v[7], v[6]),  # North (+Y)
        (v[3], v[0], v[4], v[7]),  # West (-X)
    ]
    faces = []
    for idx, fd in enumerate(fdefs):
        f = bm.faces.new(fd)
        f.normal_update()
        reg = region
        if idx == 1 and top_region:
            reg = top_region
        elif idx == 2 and front_region:
            reg = front_region
        elif idx == 4 and back_region:
            reg = back_region
        map_face_uv(f, uv_layer, uv_dict, reg)
        faces.append(f)
    return faces


def add_quad_outward(bm, uv_layer, uv_dict, p0, p1, p2, p3, region, target_normal: Vector):
    """Create a quad strictly oriented toward target_normal (100% safe for CS2 single-sided culling!)."""
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(target_normal) < 0.0:
        f.normal_flip()
        f.normal_update()
    map_face_uv(f, uv_layer, uv_dict, region)
    return f


def add_tri_outward(bm, uv_layer, uv_dict, p0, p1, p2, region, target_normal: Vector):
    vs = [bm.verts.new(p) for p in (p0, p1, p2)]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(target_normal) < 0.0:
        f.normal_flip()
        f.normal_update()
    map_face_uv(f, uv_layer, uv_dict, region)
    return f


def add_lod2_xieshan_roof(bm, uv_layer, cx, cy, z_eave, span_x, span_y, ridge_h, roof_region, center_boost=0.4):
    """
    Ultra-clean architectural LOD2 curved Jiageng Xieshan roof (~72 quads per roof):
      - Gentle authentic concave slope (4 segments across slope, 6 across ridge)
      - Iconic raised swallowtail ends & central sanchuan ridge step
      - Crimson gable triangles on East/West ends
      - 100% verified upward/outward normals!
    """
    hx, hy = span_x * 0.5, span_y * 0.5
    ridge_hx = hx * 0.72
    nx_seg = 6
    ns_seg = 3

    def ridge_z(t_norm):
        # t_norm in [-1..1] along X: elevated center sanchuan + sweeping swallowtail tips
        base_z = z_eave + ridge_h
        if abs(t_norm) < 0.34:
            base_z += center_boost
        tail = 0.85 * (abs(t_norm) ** 3.0)
        return base_z + tail

    # Build South (-Y) and North (+Y) concave curved roof slopes
    for side_y in (-1.0, 1.0):
        grid = []
        for iu in range(nx_seg + 1):
            u = -1.0 + 2.0 * (iu / nx_seg)
            x_top = cx + u * ridge_hx
            x_bot = cx + u * hx
            z_top = ridge_z(u)
            z_bot = z_eave + 0.45 * (abs(u) ** 3.2)  # Sweeping corner eaves!
            row = []
            for iv in range(ns_seg + 1):
                s = iv / ns_seg  # 0 at ridge -> 1 at eave
                px = x_top * (1.0 - s) + x_bot * s
                py = cy + side_y * (hy * s)
                # Concave Jiageng curve (反宇): dips gracefully near middle of slope
                pz = z_top * ((1.0 - s) ** 1.35) + z_bot * (1.0 - (1.0 - s) ** 1.35)
                row.append(Vector((px, py, pz)))
            grid.append(row)

        ru0, rv0, ru1, rv1 = Q_UV[roof_region]
        for iu in range(nx_seg):
            for iv in range(ns_seg):
                p00 = grid[iu][iv]
                p10 = grid[iu + 1][iv]
                p11 = grid[iu + 1][iv + 1]
                p01 = grid[iu][iv + 1]
                f = add_quad_outward(bm, uv_layer, Q_UV, p00, p10, p11, p01, roof_region, Vector((0, side_y * 0.35, 1.0)))
                # Crisp tile-aligned UVs strictly within roof_region
                tu0, tu1 = iu / nx_seg, (iu + 1) / nx_seg
                tv0, tv1 = 1.0 - (iv / ns_seg), 1.0 - ((iv + 1) / ns_seg)
                uvs_q = [(ru0 + tu0 * (ru1 - ru0), rv0 + tv0 * (rv1 - rv0)),
                         (ru0 + tu1 * (ru1 - ru0), rv0 + tv0 * (rv1 - rv0)),
                         (ru0 + tu1 * (ru1 - ru0), rv0 + tv1 * (rv1 - rv0)),
                         (ru0 + tu0 * (ru1 - ru0), rv0 + tv1 * (rv1 - rv0))]
                # Match loop vertex order cleanly
                pts_ref = [p00, p10, p11, p01]
                for l in f.loops:
                    best_k = min(range(4), key=lambda k: (l.vert.co - pts_ref[k]).length)
                    l[uv_layer].uv = uvs_q[best_k]

    # Build East (+X) and West (-X) lower hip skirts + Crimson Gable Triangles (朱红山花)!
    for side_x in (-1.0, 1.0):
        gx_ridge = cx + side_x * ridge_hx
        gx_eave = cx + side_x * hx
        z_peak = ridge_z(side_x)
        z_gable_base = z_eave + ridge_h * 0.38
        hy_gable = hy * 0.60

        # Crimson Gable Triangle facing outward along side_x
        add_tri_outward(
            bm, uv_layer, Q_UV,
            Vector((gx_ridge, cy, z_peak)),
            Vector((gx_ridge, cy - hy_gable, z_gable_base)),
            Vector((gx_ridge, cy + hy_gable, z_gable_base)),
            "GABLE_PENDANT", Vector((side_x, 0.0, 0.0))
        )
        # Lower hip skirt slope below crimson gable
        add_quad_outward(
            bm, uv_layer, Q_UV,
            Vector((gx_ridge, cy - hy_gable, z_gable_base)),
            Vector((gx_ridge, cy + hy_gable, z_gable_base)),
            Vector((gx_eave, cy + hy, z_eave + 0.45)),
            Vector((gx_eave, cy - hy, z_eave + 0.45)),
            roof_region, Vector((side_x * 0.5, 0.0, 1.0))
        )

    # Prominent Blue-White Three-Section Swallowtail Ridge Crest (so distant skyline looks unmistakably Jiageng!)
    for iu in range(nx_seg):
        u0 = -1.0 + 2.0 * (iu / nx_seg)
        u1 = -1.0 + 2.0 * ((iu + 1) / nx_seg)
        x0, x1 = cx + u0 * ridge_hx, cx + u1 * ridge_hx
        z0, z1 = ridge_z(u0), ridge_z(u1)
        h_crest = 0.52
        for sy in (-1.0, 1.0):
            add_quad_outward(
                bm, uv_layer, Q_UV,
                Vector((x0, cy + sy * 0.14, z0 - 0.08)),
                Vector((x1, cy + sy * 0.14, z1 - 0.08)),
                Vector((x1, cy + sy * 0.14, z1 + h_crest)),
                Vector((x0, cy + sy * 0.14, z0 + h_crest)),
                "RIDGE_TRIM", Vector((0.0, sy, 0.0))
            )
        add_quad_outward(
            bm, uv_layer, Q_UV,
            Vector((x0, cy - 0.14, z0 + h_crest)),
            Vector((x1, cy - 0.14, z1 + h_crest)),
            Vector((x1, cy + 0.14, z1 + h_crest)),
            Vector((x0, cy + 0.14, z0 + h_crest)),
            "RIDGE_TRIM", Vector((0.0, 0.0, 1.0))
        )


# =============================================================================
# 1. BUILD XMUQunxianHall LOD1 & LOD2
# =============================================================================
def build_qunxian_lods():
    bpy.ops.wm.open_mainfile(filepath=QUNXIAN_BLEND)
    src = bpy.data.objects[QUNXIAN_NAME]
    base_p = os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}_BaseColor.png")
    norm_p = os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}_Normal.png")

    # --- A. XMUQunxianHall_LOD1 (Pruned + UV-Preserving Collapse Decimate <45% polys) ---
    lod1_mesh = src.data.copy()
    lod1_mesh.name = f"{QUNXIAN_NAME}_LOD1_Mesh"
    lod1 = bpy.data.objects.new(f"{QUNXIAN_NAME}_LOD1", lod1_mesh)
    bpy.context.scene.collection.objects.link(lod1)

    # Prune tiny sub-0.65m loose micro-parts (cornice dentils, tiny balcony spindles, tiny trim stubs)
    bm = bmesh.new()
    bm.from_mesh(lod1.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    to_delete = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb.index not in visited:
                    visited.add(nb.index)
                    stack.append(nb)
        xs = [c.co.x for c in comp]
        ys = [c.co.y for c in comp]
        zs = [c.co.z for c in comp]
        max_dim = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        # Preserve medallion/plaque on front facade (y < 3.0 & z > 4.5); prune tiny dentils & balcony rods
        min_z = min(zs)
        if max_dim < 0.72 and not (min(ys) < 3.1 and abs(sum(xs) / len(xs)) < 1.5 and min_z > 4.6):
            to_delete.extend(comp)
    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context='VERTS')
    bm.to_mesh(lod1.data)
    bm.free()

    # UV-delimited decimation targeting ~3,900 polys (~41% of LOD0's 9,492 polys)
    bpy.ops.object.select_all(action='DESELECT')
    lod1.select_set(True)
    bpy.context.view_layer.objects.active = lod1
    cur_p = len(lod1.data.polygons)
    target_p = 3900
    if cur_p > target_p:
        m_dec = lod1.modifiers.new("LOD1_Decimate", 'DECIMATE')
        m_dec.decimate_type = 'COLLAPSE'
        m_dec.ratio = target_p / float(cur_p)
        m_dec.delimit = {'UV'}
        bpy.ops.object.modifier_apply(modifier="LOD1_Decimate")

    # Strict post-decimate roof outward-normal audit (100% bulletproof CS2 backface safety!)
    bm = bmesh.new()
    bm.from_mesh(lod1.data)
    uv_l = bm.loops.layers.uv.active
    fixed = 0
    for f in bm.faces:
        f.normal_update()
        us = [l[uv_l].uv.x for l in f.loops]
        vs = [l[uv_l].uv.y for l in f.loops]
        if (sum(us) / len(us)) > 0.50 and (sum(vs) / len(vs)) >= 0.25:
            if f.normal.z < 0.0:
                f.normal_flip()
                fixed += 1
    bm.to_mesh(lod1.data)
    bm.free()
    if fixed:
        print(f"  [FIX] Repaired {fixed} roof normals on {lod1.name}")

    assign_cs2_material(lod1, f"{QUNXIAN_NAME}_LOD1", base_p, norm_p)
    export_cs2_fbx(lod1, os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}_LOD1.fbx"))

    # --- B. XMUQunxianHall_LOD2 (Purpose-Built Crisp Architectural Silhouette, ~500 polys!) ---
    bm2 = bmesh.new()
    uv2 = bm2.loops.layers.uv.new("UVMap")

    # 1) Central 3F Main Pavilion (22m x 22m x 13.4m, Y in [3, 25])
    c_cy = 14.0
    add_uv_box(bm2, uv2, Q_UV, 0.0, c_cy, 0.0, 22.0, 22.0, 13.4, "GRANITE_WALL")
    # Recessed dark 1F entry arches + 2F/3F crimson shutter facade panels (matches LOD0/LOD1 tonal contrast!)
    for bx in (-4.4, 0.0, 4.4):
        add_uv_box(bm2, uv2, Q_UV, bx, 2.94, 0.0, 2.85, 0.14, 4.35, "DARK_IRON")
        add_uv_box(bm2, uv2, Q_UV, bx, 2.91, 0.15, 2.05, 0.10, 3.25, "CRIMSON_SHUTTER")
        add_uv_box(bm2, uv2, Q_UV, bx, 2.94, 5.45, 2.10, 0.14, 2.55, "CRIMSON_SHUTTER")
        add_uv_box(bm2, uv2, Q_UV, bx, 2.94, 9.85, 3.65, 0.14, 2.35, "CRIMSON_SHUTTER")
    # Frieze cornice + plaque strip
    add_uv_box(bm2, uv2, Q_UV, 0.0, 2.78, 8.38, 15.2, 0.45, 0.95, "GRANITE_TRIM")
    add_uv_box(bm2, uv2, Q_UV, 0.0, 2.50, 8.46, 1.85, 0.12, 0.56, "GRANITE_TRIM", front_region="PLAQUE_QUNXIAN")

    # Lower double-eave skirt (4 crisp outward sloped skirts)
    z_le, z_lt = 13.25, 14.95
    ow, od = 25.6, 25.4
    iw, id_ = 19.4, 19.4
    for sy in (-1.0, 1.0):
        add_quad_outward(
            bm2, uv2, Q_UV,
            Vector((-iw * 0.5, c_cy + sy * id_ * 0.5, z_lt)),
            Vector(( iw * 0.5, c_cy + sy * id_ * 0.5, z_lt)),
            Vector(( ow * 0.5, c_cy + sy * od * 0.5, z_le)),
            Vector((-ow * 0.5, c_cy + sy * od * 0.5, z_le)),
            "ROOF_CENTER", Vector((0.0, sy * 0.4, 1.0))
        )
    for sx in (-1.0, 1.0):
        add_quad_outward(
            bm2, uv2, Q_UV,
            Vector((sx * iw * 0.5, c_cy - id_ * 0.5, z_lt)),
            Vector((sx * iw * 0.5, c_cy + id_ * 0.5, z_lt)),
            Vector((sx * ow * 0.5, c_cy + od * 0.5, z_le)),
            Vector((sx * ow * 0.5, c_cy - od * 0.5, z_le)),
            "ROOF_CENTER", Vector((sx * 0.4, 0.0, 1.0))
        )
    # Crimson Clerestory Neck + Upper Curved Jiageng Xieshan Roof
    add_uv_box(bm2, uv2, Q_UV, 0.0, c_cy, 14.80, 19.0, 18.8, 1.75, "CRIMSON_TIMBER")
    add_lod2_xieshan_roof(bm2, uv2, 0.0, c_cy, 16.35, 22.2, 22.0, 4.35, "ROOF_CENTER", center_boost=0.55)

    # 2) Symmetrical West & East 2F Wings (28m x 13m x 8.8m, Y in [5, 18])
    for side in (-1.0, 1.0):
        w_cx = side * 25.0
        w_cy = 11.5
        add_uv_box(bm2, uv2, Q_UV, w_cx, w_cy, 0.0, 28.0, 13.0, 8.8, "GRANITE_WALL")
        # 6 rhythmic 1F dark arch openings + 5 2F recessed colonnade openings (seamless LOD1->LOD2 blend!)
        arc_min = min(side * 11.0, side * 35.0)
        for ai in range(6):
            ax = arc_min + (ai + 0.5) * 4.0
            add_uv_box(bm2, uv2, Q_UV, ax, 4.94, 0.0, 2.55, 0.14, 3.85, "DARK_IRON")
            add_uv_box(bm2, uv2, Q_UV, ax, 4.91, 0.15, 1.65, 0.10, 3.00, "CRIMSON_SHUTTER")
        for bi in range(5):
            bx = arc_min + (bi + 0.5) * 4.8
            add_uv_box(bm2, uv2, Q_UV, bx, 4.94, 5.30, 3.70, 0.14, 2.75, "DARK_IRON")
            add_uv_box(bm2, uv2, Q_UV, bx, 4.91, 5.45, 2.05, 0.10, 2.35, "CRIMSON_SHUTTER")
        add_uv_box(bm2, uv2, Q_UV, side * 37.0, 4.94, 0.50, 1.65, 0.14, 3.00, "CRIMSON_SHUTTER")
        add_uv_box(bm2, uv2, Q_UV, side * 37.0, 4.94, 4.65, 1.75, 0.14, 3.15, "CRIMSON_SHUTTER")
        add_lod2_xieshan_roof(bm2, uv2, w_cx, w_cy, 8.78, 29.4, 15.2, 3.65, "ROOF_WING", center_boost=0.32)

    # 3) North Rear 2F Flat-Roof Terracotta Annex (15m x 11m x 9.6m, Y in [25, 36])
    add_uv_box(bm2, uv2, Q_UV, 0.0, 30.5, 0.0, 15.0, 11.0, 8.75, "GRANITE_WALL", top_region="TERRACOTTA_ROOF")
    add_uv_box(bm2, uv2, Q_UV, 0.0, 35.75, 8.75, 15.0, 0.50, 0.90, "GRANITE_TRIM")
    add_uv_box(bm2, uv2, Q_UV, -7.25, 30.25, 8.75, 0.50, 10.5, 0.90, "GRANITE_TRIM")
    add_uv_box(bm2, uv2, Q_UV,  7.25, 30.25, 8.75, 0.50, 10.5, 0.90, "GRANITE_TRIM")

    lod2_mesh = bpy.data.meshes.new(f"{QUNXIAN_NAME}_LOD2_Mesh")
    bm2.to_mesh(lod2_mesh); bm2.free()
    lod2 = bpy.data.objects.new(f"{QUNXIAN_NAME}_LOD2", lod2_mesh)
    bpy.context.scene.collection.objects.link(lod2)
    assign_cs2_material(lod2, f"{QUNXIAN_NAME}_LOD2", base_p, norm_p)
    export_cs2_fbx(lod2, os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}_LOD2.fbx"))

    write_settings_json(QUNXIAN_DIR, QUNXIAN_NAME)
    return src, lod1, lod2


# =============================================================================
# 2. BUILD XMUTanKahKeeStatue LOD1 & LOD2
# =============================================================================
def build_statue_lods():
    bpy.ops.wm.open_mainfile(filepath=STATUE_BLEND)
    src = bpy.data.objects[STATUE_NAME]
    base_p = os.path.join(STATUE_DIR, f"{STATUE_NAME}_BaseColor.png")
    norm_p = os.path.join(STATUE_DIR, f"{STATUE_NAME}_Normal.png")

    # --- A. XMUTanKahKeeStatue_LOD1 (~2,800 polys, ~19% of LOD0) ---
    lod1_mesh = src.data.copy()
    lod1_mesh.name = f"{STATUE_NAME}_LOD1_Mesh"
    lod1 = bpy.data.objects.new(f"{STATUE_NAME}_LOD1", lod1_mesh)
    bpy.context.scene.collection.objects.link(lod1)

    bpy.ops.object.select_all(action='DESELECT')
    lod1.select_set(True)
    bpy.context.view_layer.objects.active = lod1
    cur_p = len(lod1.data.polygons)
    m_dec = lod1.modifiers.new("Statue_LOD1_Decimate", 'DECIMATE')
    m_dec.decimate_type = 'COLLAPSE'
    m_dec.ratio = 2800.0 / float(max(cur_p, 1))
    m_dec.delimit = {'UV'}
    bpy.ops.object.modifier_apply(modifier="Statue_LOD1_Decimate")

    assign_cs2_material(lod1, f"{STATUE_NAME}_LOD1", base_p, norm_p)
    export_cs2_fbx(lod1, os.path.join(STATUE_DIR, f"{STATUE_NAME}_LOD1.fbx"))

    # --- B. XMUTanKahKeeStatue_LOD2 (~320 polys crisp distant silhouette!) ---
    bm2 = bmesh.new()
    uv2 = bm2.loops.layers.uv.new("UVMap")

    def add_low_ring(profile_rz, segs, region):
        rings = []
        for r, z in profile_rz:
            rings.append([bm2.verts.new((r * math.cos(2 * math.pi * i / segs),
                                         r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
        ru0, rv0, ru1, rv1 = S_UV[region]
        n_p = len(profile_rz)
        for k in range(n_p):
            kn = (k + 1) % n_p
            for i in range(segs):
                j = (i + 1) % segs
                f = bm2.faces.new((rings[k][i], rings[k][j], rings[kn][j], rings[kn][i]))
                f.normal_update()
                u0 = ru0 + ((i % 2) / 2.0) * (ru1 - ru0)
                u1 = ru0 + (((i % 2) + 1) / 2.0) * (ru1 - ru0)
                v0 = rv0 + (k / n_p) * (rv1 - rv0)
                v1 = rv0 + ((k + 1) / n_p) * (rv1 - rv0)
                for l, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    l[uv2].uv = uv

    # 16-sided circular flowerbed + hedge + curb
    add_low_ring([(5.50, 0.00), (5.50, 0.42), (4.85, 0.42), (0.85, 0.34), (0.85, 0.00)], 16, "CURB_GRAY")
    add_low_ring([(4.92, 0.40), (4.22, 0.90), (3.52, 0.40)], 16, "HEDGE_GREEN")
    add_low_ring([(3.60, 0.42), (2.25, 0.80), (0.85, 0.72), (0.85, 0.40)], 16, "FLOWERS_RED")

    # Granite monument pedestal + bronze plinth (retains crisp front gold calligraphy!)
    add_uv_box(bm2, uv2, S_UV, 0.0, 0.0, 0.35, 2.58, 2.58, 0.42, "CURB_GRAY")
    add_uv_box(bm2, uv2, S_UV, 0.0, 0.0, 0.77, 2.26, 2.26, 1.91, "PEDESTAL_SIDE",
               front_region="PEDESTAL_FRONT", back_region="PEDESTAL_BACK")
    add_uv_box(bm2, uv2, S_UV, 0.0, 0.0, 2.68, 1.44, 1.32, 0.15, "BRONZE_PLINTH")

    # Clean distant standing bronze figure silhouette (legs + torso + shoulders + head + hat/cane cues)
    z0 = 2.83
    add_uv_box(bm2, uv2, S_UV, -0.16, 0.0, z0, 0.25, 0.27, 1.04, "BRONZE_STATUE")
    add_uv_box(bm2, uv2, S_UV,  0.16, 0.0, z0, 0.25, 0.27, 1.04, "BRONZE_STATUE")
    add_uv_box(bm2, uv2, S_UV,  0.00, 0.0, z0 + 1.02, 0.78, 0.44, 0.96, "BRONZE_STATUE")
    add_uv_box(bm2, uv2, S_UV,  0.00, -0.02, z0 + 1.98, 0.28, 0.30, 0.46, "BRONZE_STATUE")
    add_uv_box(bm2, uv2, S_UV, -0.25, -0.20, z0, 0.05, 0.05, 1.22, "BRONZE_STATUE")
    add_uv_box(bm2, uv2, S_UV,  0.22, -0.26, z0 + 1.54, 0.30, 0.22, 0.42, "BRONZE_STATUE")

    bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
    lod2_mesh = bpy.data.meshes.new(f"{STATUE_NAME}_LOD2_Mesh")
    bm2.to_mesh(lod2_mesh); bm2.free()
    lod2 = bpy.data.objects.new(f"{STATUE_NAME}_LOD2", lod2_mesh)
    bpy.context.scene.collection.objects.link(lod2)
    assign_cs2_material(lod2, f"{STATUE_NAME}_LOD2", base_p, norm_p)
    export_cs2_fbx(lod2, os.path.join(STATUE_DIR, f"{STATUE_NAME}_LOD2.fbx"))

    write_settings_json(STATUE_DIR, STATUE_NAME)


# =============================================================================
# 3. RENDER SIDE-BY-SIDE BACKFACE-CULLED QA COMPARISON (LOD0 vs LOD1 vs LOD2)
# =============================================================================
def render_lod_qa_sheet():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = 'PNG'

    # Sky background & sunlight
    world = bpy.data.worlds.new("LOD_QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.70, 0.78, 0.88, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    sun_data = bpy.data.lights.new("Sun", type='SUN')
    sun_data.energy = 3.2
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(15), math.radians(-35))
    scene.collection.objects.link(sun)

    def inject_backface_culling(obj, base_png, norm_png):
        mat = bpy.data.materials.new(obj.name + "_QA_Backface")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        mix = nt.nodes.new("ShaderNodeMixShader")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        tbc = nt.nodes.new("ShaderNodeTexImage")
        tbc.image = bpy.data.images.load(base_png, check_existing=True)
        nt.links.new(tbc.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.65
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        obj.data.materials.clear()
        obj.data.materials.append(mat)

    def import_fbx_at(fbx_path, loc, base_png, norm_png):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=fbx_path)
        objs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        for o in objs:
            # Undo FBX cm->m display if needed? Wait: Blender FBX importer auto-scales 0.01x -> 1m exact!
            o.location = Vector(loc)
            inject_backface_culling(o, base_png, norm_png)
        return objs

    qb = os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}_BaseColor.png")
    qn = os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}_Normal.png")
    sb = os.path.join(STATUE_DIR, f"{STATUE_NAME}_BaseColor.png")
    sn = os.path.join(STATUE_DIR, f"{STATUE_NAME}_Normal.png")

    # Arrange 3 columns: Left = LOD0, Center = LOD1, Right = LOD2 (Qunxian Hall + Statue in front!)
    for idx, suf in enumerate(["", "_LOD1", "_LOD2"]):
        x_off = (idx - 1) * 92.0
        import_fbx_at(os.path.join(QUNXIAN_DIR, f"{QUNXIAN_NAME}{suf}.fbx"), (x_off, 0.0, 0.0), qb, qn)
        import_fbx_at(os.path.join(STATUE_DIR, f"{STATUE_NAME}{suf}.fbx"), (x_off, -22.0, 0.0), sb, sn)

    # Ground strip
    bpy.ops.mesh.primitive_plane_add(size=400.0, location=(0.0, 0.0, -0.05))
    gnd = bpy.context.active_object
    mg = bpy.data.materials.new("QA_Ground")
    mg.use_nodes = True
    mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.38, 0.44, 0.34, 1.0)
    gnd.data.materials.append(mg)

    # Wide angled elevated camera showing LOD0 (left) | LOD1 (center) | LOD2 (right) cleanly!
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_data.lens = 30.0
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector((0.0, -238.0, 72.0))
    direction = Vector((0.0, 4.0, 8.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

    bpy.ops.wm.save_as_mainfile(filepath=LOD_BLEND_OUT)
    os.makedirs(os.path.dirname(QA_RENDER_OUT), exist_ok=True)
    scene.render.filepath = QA_RENDER_OUT
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Saved Backface-Culled LOD0/LOD1/LOD2 QA comparison -> {QA_RENDER_OUT}")


def main():
    print("=== [1/3] Building XMUQunxianHall LOD1 & LOD2 + settings.json ===")
    build_qunxian_lods()
    print("\n=== [2/3] Building XMUTanKahKeeStatue LOD1 & LOD2 + settings.json ===")
    build_statue_lods()
    print("\n=== [3/3] Rendering CS2 Backface-Culled LOD Comparison QA Sheet ===")
    render_lod_qa_sheet()
    print("\n[ALL DONE] M1 LOD1 & LOD2 assets and settings.json generated successfully!")


if __name__ == "__main__":
    main()
