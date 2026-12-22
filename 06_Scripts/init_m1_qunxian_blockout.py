"""
Xiamen University (CS2) - M1 Qunxian Hall Blockout Generator for Blender 5.x
===========================================================================
Creates:
  1. 02_Blender_Models/M1_QunxianHall/XMU_QunxianHall_Blockout.blend
     - Metric units (1 unit = 1 meter), CS2 12x12 cells (96m x 96m) reference grid
     - Visual South Road marker (-Y), M2 Old South Gate reserved slot, 1.8m human scale
     - Clean 1:1 parametric silhouette blockout of Qunxian Hall (T-shaped 3F center + 2F wings
       + double-eave central Xieshan roof + wing Xieshan roofs + granite plinth & steps)
  2. 04_ProjectFiles/XMU_QunxianHall/XMU_QunxianHall.fbx
     - Single mesh `XMU_QunxianHall`, single material `XMU_QunxianHall`, origin at (0,0,0),
       outward normals, Smart-UV unwrapped, transforms applied, ready for CS2 Asset Importer.

Usage (headless):
  "E:\\Blender\\blender.exe" --background --python "06_Scripts\\init_m1_qunxian_blockout.py"
"""

import os
import math
import bpy
import bmesh
from mathutils import Vector

# =============================================================================
# 1. PARAMETRIC DIMENSIONS (Meters, 1:1 Scale - Adjust after satellite check!)
# =============================================================================
# IMPORTANT CS2 RULE: Never put underscores '_' inside the base asset name!
# CS2's AssetPipeline splits texture suffixes on '_', so 'XMU_QunxianHall_BaseColor.png'
# causes CS2 to parse '_QunxianHall' as a shader property and ignore ALL textures.
ASSET_NAME = "XMUQunxianHall"

LOT_CELLS_X = 12          # 12 * 8m = 96m frontage (East-West)
LOT_CELLS_Y = 12          # 12 * 8m = 96m depth (North-South)
CELL_SIZE = 8.0
LOT_W = LOT_CELLS_X * CELL_SIZE  # 96.0 m
LOT_D = LOT_CELLS_Y * CELL_SIZE  # 96.0 m

# Building placement inside the 96x96m lot (Road is along South edge Y = -48m)
# Positive Y = North (back of lot), Negative Y = South (front road entrance)
BLDG_CENTER_Y = 6.0       # Shifts building nicely north to leave a 30m front lawn + M2 gate slot

# Plinth & Stairs
PLINTH_H = 1.2
STAIR_W = 10.0
STAIR_D = 3.2

# Central 3F Main Pavilion
CENTER_W = 22.0
CENTER_D = 18.0
CENTER_WALL_H = 12.8      # 1F(4.4) + 2F(4.2) + 3F(4.2) above plinth => Z = 1.2 to 14.0
CENTER_LOWER_EAVE_Z = 9.8 # Waist/lower eave around top of 2F

# Rear Hall Projection (North side of central pavilion, forming T/⊥ plan)
REAR_W = 16.0
REAR_D = 10.0
REAR_WALL_H = 10.0        # Z = 1.2 to 11.2

# Symmetrical 2F Wings (West & East)
WING_W = 19.0             # Each side -> Total building frontage = 22 + 19*2 = 60.0 m
WING_D = 13.5
WING_WALL_H = 8.6         # 1F(4.4) + 2F(4.2) above plinth => Z = 1.2 to 9.8

# Roof Heights (Jiageng Xieshan hip-and-gable silhouettes)
CENTER_ROOF_H = 6.5       # Top ridge around Z = 20.5m
WING_ROOF_H = 4.4         # Wing ridge around Z = 14.2m
REAR_ROOF_H = 3.8         # Rear ridge around Z = 15.0m

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
BLEND_OUT = os.path.join(PROJECT_ROOT, "02_Blender_Models", "M1_QunxianHall", f"{ASSET_NAME}_Blockout.blend")
FBX_OUT = os.path.join(PROJECT_ROOT, "04_ProjectFiles", ASSET_NAME, f"{ASSET_NAME}.fbx")


# =============================================================================
# 2. GEOMETRY HELPERS
# =============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def add_box(bm, cx, cy, z0, sx, sy, sz):
    """Add an axis-aligned box with bottom face at z0."""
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
    faces = [
        (v[0], v[3], v[2], v[1]),  # bottom
        (v[4], v[5], v[6], v[7]),  # top
        (v[0], v[1], v[5], v[4]),  # south (-Y)
        (v[1], v[2], v[6], v[5]),  # east (+X)
        (v[2], v[3], v[7], v[6]),  # north (+Y)
        (v[3], v[0], v[4], v[7]),  # west (-X)
    ]
    for f in faces:
        bm.faces.new(f)


def add_xieshan_roof(bm, cx, cy, z0, sx, sy, height, ridge_ratio=0.52, eave_thickness=0.35, ridge_axis='X'):
    """
    Create a simplified traditional hip-and-gable (Xieshan) roof silhouette:
    sloped eave skirt + pitched roof rising to a raised main ridge with subtle upward corner lift.
    """
    hx, hy = sx * 0.5, sy * 0.5
    # Eave fascia slab
    add_box(bm, cx, cy, z0, sx, sy, eave_thickness)

    z_base = z0 + eave_thickness
    z_top = z0 + height

    b0 = bm.verts.new((cx - hx, cy - hy, z_base))
    b1 = bm.verts.new((cx + hx, cy - hy, z_base))
    b2 = bm.verts.new((cx + hx, cy + hy, z_base))
    b3 = bm.verts.new((cx - hx, cy + hy, z_base))

    if ridge_axis == 'X':
        rh = hx * ridge_ratio
        r0 = bm.verts.new((cx - rh, cy, z_top))
        r1 = bm.verts.new((cx + rh, cy, z_top))
        # South & North trapezoidal slopes
        bm.faces.new((b0, b1, r1, r0))
        bm.faces.new((b2, b3, r0, r1))
        # East & West triangular hip/gable slopes
        bm.faces.new((b1, b2, r1))
        bm.faces.new((b3, b0, r0))
        # Ridge ornament bar (subtle Jiageng swallowtail accent silhouette)
        add_box(bm, cx, cy, z_top - 0.15, rh * 2.08, 0.45, 0.55)
    else:
        rh = hy * ridge_ratio
        r0 = bm.verts.new((cx, cy - rh, z_top))
        r1 = bm.verts.new((cx, cy + rh, z_top))
        bm.faces.new((b1, b2, r1, r0))
        bm.faces.new((b3, b0, r0, r1))
        bm.faces.new((b0, b1, r0))
        bm.faces.new((b2, b3, r1))
        add_box(bm, cx, cy, z_top - 0.15, 0.45, rh * 2.08, 0.55)


def make_material(name, rgba, metallic=0.0, roughness=0.75):
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def create_guide_plane(name, col, cx, cy, z, sx, sy, rgba, wireframe=False):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    hx, hy = sx * 0.5, sy * 0.5
    v0 = bm.verts.new((cx - hx, cy - hy, z))
    v1 = bm.verts.new((cx + hx, cy - hy, z))
    v2 = bm.verts.new((cx + hx, cy + hy, z))
    v3 = bm.verts.new((cx - hx, cy + hy, z))
    bm.faces.new((v0, v1, v2, v3))
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.data.materials.append(make_material(name + "_Mat", rgba))
    if wireframe:
        obj.display_type = 'WIRE'
    obj.hide_render = True
    return obj


# =============================================================================
# 3. BUILD CS2 REFERENCE GUIDES (NON-EXPORTED COLLECTION)
# =============================================================================
def build_guides():
    col = get_or_create_collection("00_CS2_Guides")

    # 1) 12x12 Lot Grid (8m x 8m cells)
    mesh = bpy.data.meshes.new("Guide_Lot_12x12_Grid_Mesh")
    bm = bmesh.new()
    half_w, half_d = LOT_W * 0.5, LOT_D * 0.5
    for i in range(LOT_CELLS_X + 1):
        x = -half_w + i * CELL_SIZE
        v1 = bm.verts.new((x, -half_d, 0.02))
        v2 = bm.verts.new((x, half_d, 0.02))
        bm.edges.new((v1, v2))
    for j in range(LOT_CELLS_Y + 1):
        y = -half_d + j * CELL_SIZE
        v1 = bm.verts.new((-half_w, y, 0.02))
        v2 = bm.verts.new((half_w, y, 0.02))
        bm.edges.new((v1, v2))
    bm.to_mesh(mesh)
    bm.free()
    grid_obj = bpy.data.objects.new("Guide_Lot_12x12_96x96m", mesh)
    col.objects.link(grid_obj)
    grid_obj.hide_render = True

    # 2) South Road Strip outside Y = -48m (so front direction -Y is unmistakable)
    create_guide_plane(
        "Guide_Road_South_Front", col,
        cx=0.0, cy=-half_d - 8.0, z=-0.02, sx=LOT_W + 24.0, sy=16.0,
        rgba=(0.18, 0.19, 0.21, 1.0)
    )

    # 3) Reserved Slot for M2 Old South Gate (Attached Building Extension)
    # X in [-16, +16], Y in [-48, -36]
    create_guide_plane(
        "Guide_M2_OldSouthGate_Slot", col,
        cx=0.0, cy=-42.0, z=0.05, sx=32.0, sy=12.0,
        rgba=(0.85, 0.28, 0.20, 1.0)
    )

    # 4) Front Lawn & Central Axis Walkway Guide (Y in [-36, -6])
    create_guide_plane(
        "Guide_Front_Lawn_Area", col,
        cx=0.0, cy=-21.0, z=0.01, sx=LOT_W - 8.0, sy=30.0,
        rgba=(0.24, 0.45, 0.24, 1.0)
    )

    # 5) Tan Kah Kee (陈嘉庚) Statue Marker at (0, -22, 0)
    statue_mesh = bpy.data.meshes.new("Guide_Statue_Marker_Mesh")
    bm = bmesh.new()
    add_box(bm, 0.0, -22.0, 0.0, 4.0, 4.0, 2.2)   # Base plinth
    add_box(bm, 0.0, -22.0, 2.2, 1.2, 1.2, 3.0)   # Statue silhouette
    bm.to_mesh(statue_mesh)
    bm.free()
    statue_obj = bpy.data.objects.new("Guide_TanKahKee_Statue_Pos", statue_mesh)
    col.objects.link(statue_obj)
    statue_obj.data.materials.append(make_material("Guide_Statue_Mat", (0.55, 0.46, 0.34, 1.0)))
    statue_obj.hide_render = True

    # 6) 1.8m Human Reference Scale Pillar near Front Stairs
    human_mesh = bpy.data.meshes.new("Guide_Human_1.8m_Mesh")
    bm = bmesh.new()
    add_box(bm, 6.0, -10.0, 0.0, 0.55, 0.35, 1.8)
    bm.to_mesh(human_mesh)
    bm.free()
    human_obj = bpy.data.objects.new("Guide_Human_Scale_1.8m", human_mesh)
    col.objects.link(human_obj)
    human_obj.data.materials.append(make_material("Guide_Human_Mat", (0.15, 0.65, 0.95, 1.0)))
    human_obj.hide_render = True


# =============================================================================
# 4. BUILD QUNXIAN HALL 1:1 BLOCKOUT MESH (EXPORTED ASSET)
# =============================================================================
def build_qunxian_blockout():
    col = get_or_create_collection("01_Main_Asset")
    mesh = bpy.data.meshes.new(ASSET_NAME + "_Mesh")
    bm = bmesh.new()

    cy = BLDG_CENTER_Y

    # 1) Granite Plinth Base (Main body + Wings + Rear hall footprint)
    add_box(bm, 0.0, cy, 0.0, CENTER_W + 2 * WING_W + 2.0, WING_D + 2.5, PLINTH_H)
    add_box(bm, 0.0, cy, 0.0, CENTER_W + 2.0, CENTER_D + 2.0, PLINTH_H)
    rear_cy = cy + (CENTER_D * 0.5) + (REAR_D * 0.5) - 0.5
    add_box(bm, 0.0, rear_cy, 0.0, REAR_W + 1.6, REAR_D + 1.6, PLINTH_H)

    # 2) Grand Front Entrance Steps (South side, facing -Y)
    front_y = cy - (CENTER_D * 0.5) - 1.0
    num_steps = 4
    for i in range(num_steps):
        step_d = STAIR_D * (1.0 - i / num_steps)
        step_z0 = i * (PLINTH_H / num_steps)
        step_h = PLINTH_H / num_steps
        add_box(bm, 0.0, front_y - step_d * 0.5, step_z0, STAIR_W, step_d, step_h)

    # 3) Central 3-Story Main Pavilion
    add_box(bm, 0.0, cy, PLINTH_H, CENTER_W, CENTER_D, CENTER_WALL_H)

    # Subtle front colonnade rhythmic pillars (5 bays across central facade)
    pillar_y = cy - CENTER_D * 0.5 - 0.35
    for idx in range(6):
        px = -CENTER_W * 0.45 + idx * (CENTER_W * 0.90 / 5.0)
        add_box(bm, px, pillar_y, PLINTH_H, 0.75, 0.75, 8.6)

    # Central Double-Eave Lower Skirt (腰檐)
    add_box(bm, 0.0, cy, PLINTH_H + CENTER_LOWER_EAVE_Z - 0.5, CENTER_W + 2.4, CENTER_D + 2.4, 0.45)

    # Central Grand Upper Xieshan Roof (重檐歇山顶)
    add_xieshan_roof(
        bm, cx=0.0, cy=cy, z0=PLINTH_H + CENTER_WALL_H,
        sx=CENTER_W + 3.2, sy=CENTER_D + 3.2,
        height=CENTER_ROOF_H, ridge_ratio=0.52, eave_thickness=0.45, ridge_axis='X'
    )

    # 4) Rear Hall Projection (North wing forming T/⊥ plan)
    add_box(bm, 0.0, rear_cy, PLINTH_H, REAR_W, REAR_D, REAR_WALL_H)
    add_xieshan_roof(
        bm, cx=0.0, cy=rear_cy, z0=PLINTH_H + REAR_WALL_H,
        sx=REAR_W + 2.2, sy=REAR_D + 2.2,
        height=REAR_ROOF_H, ridge_ratio=0.50, eave_thickness=0.35, ridge_axis='Y'
    )

    # 5) Symmetrical West & East 2-Story Wings
    for side in (-1.0, 1.0):
        wx = side * (CENTER_W * 0.5 + WING_W * 0.5)
        add_box(bm, wx, cy, PLINTH_H, WING_W, WING_D, WING_WALL_H)

        # Front wing colonnade pillars (4 bays per wing)
        wing_pillar_y = cy - WING_D * 0.5 - 0.3
        for idx in range(5):
            px = wx - WING_W * 0.45 + idx * (WING_W * 0.90 / 4.0)
            add_box(bm, px, wing_pillar_y, PLINTH_H, 0.65, 0.65, WING_WALL_H)

        # Wing Xieshan Roof
        add_xieshan_roof(
            bm, cx=wx, cy=cy, z0=PLINTH_H + WING_WALL_H,
            sx=WING_W + 2.2, sy=WING_D + 2.2,
            height=WING_ROOF_H, ridge_ratio=0.56, eave_thickness=0.35, ridge_axis='X'
        )

    # Clean topology & ensure outward normals
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(ASSET_NAME, mesh)
    col.objects.link(obj)
    obj.location = Vector((0.0, 0.0, 0.0))

    # CS2 Rule: Main mesh MUST have exactly 1 material matching mesh name
    main_mat = make_material(ASSET_NAME, (0.82, 0.79, 0.74, 1.0), metallic=0.0, roughness=0.8)
    obj.data.materials.append(main_mat)

    # Generate valid 0-1 UV map so ArmorPaint & CS2 Importer work out-of-the-box
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.015)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    return obj


# =============================================================================
# 5. SAVE .BLEND & EXPORT CS2-READY .FBX
# =============================================================================
def save_and_export(main_obj):
    os.makedirs(os.path.dirname(BLEND_OUT), exist_ok=True)
    os.makedirs(os.path.dirname(FBX_OUT), exist_ok=True)

    # Save full Blender project (includes guides + blockout)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"[OK] Saved Blender project: {BLEND_OUT}")

    # Export ONLY the main asset object to FBX
    bpy.ops.object.select_all(action='DESELECT')
    main_obj.select_set(True)
    bpy.context.view_layer.objects.active = main_obj

    # IMPORTANT CS2 FBX SCALE RULE (verified via CS2 AssetPipeline.log):
    # CS2 FBXImporter defaults to scale=0.01 (expecting centimeter FBX coordinates).
    # Using apply_scale_options='FBX_SCALE_NONE' + bake_space_transform=True writes
    # vertices in centimeters (1m -> 100.0) with UnitScaleFactor=1.0 and LclScale=1.0,
    # so CS2 multiplies 100 * 0.01 = exact 1:1 meters!
    bpy.ops.export_scene.fbx(
        filepath=FBX_OUT,
        use_selection=True,
        object_types={'MESH'},
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',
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
    print(f"[OK] Exported CS2 Blockout FBX: {FBX_OUT}")
    print(f"[INFO] Vertices: {len(main_obj.data.vertices)} / 65536 | Polygons: {len(main_obj.data.polygons)}")


def main():
    clear_scene()
    build_guides()
    main_obj = build_qunxian_blockout()
    save_and_export(main_obj)


if __name__ == "__main__":
    main()
