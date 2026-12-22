"""
Render 4 high-clarity daylight QA views combining:
  - XMUQunxianHall (Detailed 3D Main Building + _Win glass preview)
  - XMUTanKahKeeStatue (Independent Prop placed at exact Y = -20.0m, 23m south of facade)
Saves PNG renders to 02_Blender_Models/M1_QunxianHall/previews/ for visual self-QA!
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
QUNXIAN_BLEND = os.path.join(PROJECT_ROOT, "02_Blender_Models", "M1_QunxianHall", "XMUQunxianHall_Detailed.blend")
STATUE_BLEND = os.path.join(PROJECT_ROOT, "02_Blender_Models", "M1_QunxianHall", "XMUTanKahKeeStatue.blend")
PREVIEW_DIR = os.path.join(PROJECT_ROOT, "02_Blender_Models", "M1_QunxianHall", "previews")


def point_camera_at(cam_obj, target: Vector):
    direction = target - cam_obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    cam_obj.rotation_euler = rot_quat.to_euler()


def enable_cs2_backface_culling(obj):
    """
    Simulate Unity/CS2 strict single-sided backface culling inside Cycles!
    Any backfacing (inverted normal) polygon renders 100% transparent so bugs
    can NEVER hide behind Cycles double-sided default rendering.
    """
    if not obj or not obj.data or not hasattr(obj.data, "materials"):
        return
    for mat in obj.data.materials:
        if not mat or not mat.node_tree:
            continue
        nt = mat.node_tree
        out_node = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if not out_node or not out_node.inputs["Surface"].is_linked:
            continue
        orig_socket = out_node.inputs["Surface"].links[0].from_socket
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geom.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(orig_socket, mix.inputs[1])
        nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])


def main():
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=QUNXIAN_BLEND)
    scene = bpy.context.scene

    # Append XMUTanKahKeeStatue object from its standalone .blend and place at exact Y = -20.0m!
    statue_obj = None
    with bpy.data.libraries.load(STATUE_BLEND, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n == "XMUTanKahKeeStatue"]
    for obj in data_to.objects:
        if obj is not None:
            scene.collection.objects.link(obj)
            obj.location = Vector((0.0, -20.0, 0.0))
            statue_obj = obj

    # Enable strict CS2-style single-sided backface culling on BOTH assets for honest QA!
    enable_cs2_backface_culling(bpy.data.objects.get("XMUQunxianHall"))
    enable_cs2_backface_culling(statue_obj)

    # Give _Win a dark reflective preview glass material ONLY inside this preview render
    win_obj = bpy.data.objects.get("XMUQunxianHall_Win")
    if win_obj:
        gmat = bpy.data.materials.new("Preview_Win_Glass")
        if not gmat.node_tree:
            gmat.use_nodes = True
        bsdf = gmat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.05, 0.09, 0.14, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        win_obj.data.materials.append(gmat)

    # Show subtle plaza ground & lawn previews in render
    for gname in ("Guide_Plaza_Granite_Preview", "Guide_Lawn_West", "Guide_Lawn_East"):
        go = bpy.data.objects.get(gname)
        if go:
            go.hide_render = False

    # Daylight sky world + warm sun key light + soft fill
    world = bpy.data.worlds.new("QA_Daylight")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.58, 0.74, 0.94, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    sun_data = bpy.data.lights.new(name="Sun_Key", type='SUN')
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.96, 0.88)
    sun_obj = bpy.data.objects.new(name="Sun_Key", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(48), math.radians(15), math.radians(-38))

    # Configure fast Cycles CPU (32 samples + denoiser) or EEVEE
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = 'PNG'

    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    shots = [
        ("preview_01_front_plaza.png",    Vector((0.0, -68.0, 12.0)),   Vector((0.0, 6.0, 9.0)),   32.0),
        ("preview_02_center_closeup.png", Vector((14.0, -20.0, 8.5)),   Vector((0.0, 6.0, 10.5)),  42.0),
        ("preview_03_rear_drone.png",     Vector((46.0, 56.0, 28.0)),   Vector((0.0, 15.0, 8.5)),  35.0),
        ("preview_04_statue_closeup.png", Vector((2.2, -29.2, 4.0)),    Vector((0.0, -20.0, 3.25)), 46.0),
        ("preview_05_statue_portrait.png", Vector((-0.65, -22.8, 5.05)), Vector((0.0, -20.0, 4.82)), 62.0),
        ("preview_06_wing_aerial.png",    Vector((-52.0, -34.0, 26.0)), Vector((0.0, 10.0, 8.0)),  34.0),
    ]

    for fname, loc, tgt, lens in shots:
        cam_data.lens = lens
        cam_obj.location = loc
        point_camera_at(cam_obj, tgt)
        out_p = os.path.join(PREVIEW_DIR, fname)
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
        print(f"[OK] Rendered {out_p}")


if __name__ == "__main__":
    main()
