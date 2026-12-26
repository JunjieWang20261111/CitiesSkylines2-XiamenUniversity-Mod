"""Check FBX round trips and separate all U6 projections from the P3 site and other survey slots."""
import bpy
from pathlib import Path
import json
from mathutils import Vector, geometry
from math import dist

root=Path(__file__).resolve().parents[1]
mod=root/'02_Blender_Models/P7_U6_Nanputuo'
report=json.loads((mod/'metrics.json').read_text())['geometry']
coords=[]
for key,expect in report.items():
    name=key.split('_')[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(root/'04_ProjectFiles'/name/(key+'.fbx')))
    ob,=bpy.context.scene.objects
    assert ob.location.length<1e-5
    me=ob.data
    me.transform(ob.matrix_world)
    me.update()
    assert len(me.vertices)==expect['vertices']<38000 and len(me.polygons)==expect['faces']
    assert [mat.name for mat in me.materials]==[name]*expect['materials']
    assert len(me.loops)<50000
    points=[v.co[:] for v in me.vertices]
    for axis,target in zip(zip(*points),expect['bounds']):
        assert dist((min(axis),max(axis)),target)<.0002
    for tri in me.loop_triangles:
        assert tri.area>1.e-8
        assert tri.normal.z>=-.7
        if tri.normal.z>.7:
            assert min(points[i][2] for i in tri.vertices)>=.1199
    coords.extend(Vector((x,y)) for x,y,z in points)
    print(key, 'roundtrip OK',len(me.vertices),len(me.polygons),len(me.loops))

# A separating support line of the combined hull is a lower bound on horizontal clearance.
hull=[coords[i] for i in geometry.convex_hull_2d(coords)]
def supports(poly):
    for a,b in zip(poly,poly[1:]+poly[:1]):
        t=b-a
        if t.length<1.e-6: continue
        yield Vector((t.y,-t.x)).normalized()
def gap(poly):
    return max(min(a.dot(axis) for a in poly)-max(b.dot(axis) for b in hull)
               for axis in list(supports(hull))+[s*axis for axis in supports(poly) for s in (1,-1)])
bpy.ops.wm.open_mainfile(filepath=str(root/'02_Blender_Models/P3_CampusBase/XMUCampusBase_Master.blend'))
box_axes=[min(p.x for p in hull),max(p.x for p in hull),min(p.y for p in hull)]
def nearby(poly):
    return (max(v.x for v in poly)>box_axes[0]-25 and min(v.x for v in poly)<box_axes[1]+25 and
            max(v.y for v in poly)>box_axes[2]-25)
gaps=[]
for obj in bpy.context.scene.objects:
    if obj.type!='MESH': continue
    me=obj.data
    pts=[(obj.matrix_world@v.co).xy for v in me.vertices]
    for p in me.polygons:
        poly=[pts[i] for i in p.vertices]
        if nearby(poly):
            gaps.append((gap(poly),obj.name,p.index))
bp=json.loads((root/'01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json').read_text(encoding='utf8'))
slots=[(gap(poly),it['id']) for it in bp['items'] if it['pack']!='U6_Nanputuo'
       for poly in [[Vector((x,-y)) for x,y in it['poly_cs2']]] if nearby(poly)]
print('P3 clearance bound',len(gaps),min(gaps))
print('non-U6 blueprint clearance bound',len(slots),min(slots,default=None))
assert min(gaps)[0]>0 and all(v[0]>0 for v in slots)

