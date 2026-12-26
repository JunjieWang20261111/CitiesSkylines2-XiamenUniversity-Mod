"""U4 fixed extension. Run from the project root after generate_p4_u4_library_textures.py:
& E:/Blender/blender.exe -b -t 4 --factory-startup --python-exit-code 1 -P 06_Scripts/build_p4_u4_library.py
"""
import sys, math, json, runpy
from pathlib import Path
from math import sin,cos,radians,pi,hypot
import bpy, bmesh
from mathutils import Vector, geometry
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
NAME='XMULibrary'
OUT=ROOT/'04_ProjectFiles'/NAME
MODELS=ROOT/'02_Blender_Models/P4_U4_Library'
PREV=MODELS/'previews'
PREV.mkdir(exist_ok=True,parents=True)
# Reuse the reviewed Phase 3 export and collision routines read-only.
P=runpy.run_path(str(ROOT/'06_Scripts/build_p3_campus_base.py'))
bp=json.loads(P['BLUEPRINT_JSON'].read_text('utf8'))
lib=next(b for b in bp['items'] if b['id']=='b-409154036')
cx,cy=lib['cs2_x'],-lib['cs2_z']
outline=[(x,-z) for x,z in lib['poly_cs2']]
assert len(outline)==7 and P['signed_area_2d'](outline)>0
# Planar frame of the long reading-room wings. The oblique lobby follows edge 4 -> 5.
rot=radians(-bp['cs2_lot']['rotation_from_true_north_deg'])
def local(x,y):
    return (cos(rot)*(x-cx)+sin(rot)*(y-cy), -sin(rot)*(x-cx)+cos(rot)*(y-cy))
def world(x,y):
    return (cx+x*cos(rot)-y*sin(rot),cy+x*sin(rot)+y*cos(rot))
plan=[local(*p) for p in outline]
(ax,ay),(bx,by)=plan[4:6]
east=((ax+bx)*.5,(ay+by)*.5,math.atan2(by-ay,bx-ax))
west=(-51.1,0,-pi/2)
neutral=(0,0,0)
def pose(frame,x,y):
    u,v,t=frame
    return u+x*cos(t)-y*sin(t), v+x*sin(t)+y*cos(t)

# UV islands match generate_p4_u4_library_textures.py in row-major order.
BRICK,PALE,TRIM,GRAY,TILE,GREEN,PAVE,STONE,GLASS,STEEL,SKY,SOFFIT,SIGN,ROOFLIGHT=range(14)
def uv(k,s,t):
    if k is None: return s,t
    i=15 if k==ROOFLIGHT else k
    return ((i%4+.021+s*(2.958 if k==SIGN else .958))/4,1-(i//4+.979-t*.958)/4)

class Batch:
    def __init__(self):
        self.v=[]; self.f=[]; self.coords=[]; self.indices={}
    def add(self,points,k,st):
        indices=[]
        for x,y,z in points:
            pt=tuple(round(c,6) for c in (*world(*pose(F,x,y)),z))
            if pt not in self.indices:
                self.indices[pt]=len(self.v)
                self.v.append(pt)
            indices.append(self.indices[pt])
        assert len(set(indices))==len(indices),points
        self.f.append(indices)
        self.coords.extend([uv(k,s,t) for s,t in st])
    def object(self,suffix):
        name=NAME+suffix
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.v,[],self.f);m.update()
        assert not m.validate(verbose=True)
        u=m.uv_layers.new()
        u.data.foreach_set('uv',[a for p in self.coords for a in p])
        obj=bpy.data.objects.new(name,m)
        bpy.context.scene.collection.objects.link(obj)
        if suffix not in ('_Win','_Gls'): m.materials.append(material)
        audit(obj)
        return obj

def face(k,*pts,target=None,st=None):
    if st is None:
        st=((0,0),(1,0),(1,1),(0,1)) if len(pts)==4 else ((0,0),(1,0),(.5,1))
    (target or main).add(pts,k,st)

def plate(k,x,y,z,w,h,target=None):
    l=x-w/2;r=x+w/2
    face(k,(l,y,z),(r,y,z),(r,y,z+h),(l,y,z+h),target=target)

def prism(p,z,h,k,top=None):
    assert h>z
    for (x,y),(a,b) in zip(p,p[1:]+p[:1]):
        face(k,(x,y,z),(a,b,z),(a,b,h),(x,y,h))
    if top is False: return
    top=k if top is None else top
    if len(p)==4:
        face(top,*[(x,y,h) for x,y in p]);return
    xs,ys=zip(*p)
    for tri in geometry.tessellate_polygon([[Vector((x,y,0)) for x,y in p]]):
        points=[p[j] for j in tri]
        if P['signed_area_2d'](points)<0: points.reverse()
        st=[((x-min(xs))/(max(xs)-min(xs)),(y-min(ys))/(max(ys)-min(ys))) for x,y in points]
        face(top,*[(x,y,h) for x,y in points],st=st)

def box(x,y,w,d,z,h,k,top=None):
    a=x-w/2;b=y-d/2
    prism([(a,b),(a+w,b),(a+w,b+d),(a,b+d)],z,h,k,top)

def post(x,y,r,z,h,k,n=10):
    prism([(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n)) for i in range(n)],z,h,k)

def roof(x,y,w,d,z,h,ridge=0,along_y=False):
    # outward planes with UV ribs running downslope
    a,b=w*.5,d*.5
    if lod!=2: box(x,y,w,d,z-.32,z,TRIM,False)
    else: z-=.32; h+=.32
    p=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)]
    if along_y:
        q=[(x,y-ridge,z+h)]*2+[(x,y+ridge,z+h)]*2
    else:
        q=[(x-ridge,y,z+h),(x+ridge,y,z+h),(x+ridge,y,z+h),(x-ridge,y,z+h)]
    for i in range(4):
        j=(i+1)%4
        if q[i]==q[j]: face(TILE,p[i],p[j],q[i])
        else: face(TILE,p[i],p[j],q[j],q[i])
    if not lod and ridge:
        box(x,y,.32 if along_y else 2*ridge+.32,2*ridge+.32 if along_y else .32,z+h-.2,z+h+.14,TILE)

def window(x,y,z,w,h,bars=2,lobby=False,light=False):
    plate(SKY if light else GLASS,x,y-.04,z,w,h)
    if lod: return
    plate(None,x,y-.078,z,w,h,win)
    if lobby: plate(None,x,y-.118,z,w,h,gls)
    for j in range(1,bars):
        plate(STEEL,x-w*.5+w*j/bars,y-.152,z,.095,h)
    box(x,y-.098,w+.12,.21,z-.085,z+.05,TRIM)
    if h>3:
        box(x,y-.109,w,.164,z+h*.59,z+h*.59+.105,STEEL)

def arch(x,y,z,r,straight,cap,k=BRICK,depth=.52,trim=.23,glass=True):
    """Open arch spandrels with stepped voussoirs and thick inner stone reveals.
    Glass remains recessed and is never drawn over the front face."""
    h=z+straight
    n=16 if not lod else 8
    def arc(a,r,d):
        return (x+r*cos(a),y+d,h+r*sin(a))
    if glass:
        v=y+depth+.18
        window(x,v,z,2*r+.27,straight+r+.44,4 if r>2 else 2,True)
        if not lod and r>2:
            # Double entrance doors below the fanlight.
            box(x,v-.2,2*r,.15,z+2.56,z+2.68,STEEL)
            for i in (-1,1):
                box(x+i*1.4,v-.2,.084,.15,z,z+2.61,TRIM)
                box(x+i*.15,v-.29,.038,.115,z+1.04,z+1.64,TRIM)
    for side in (-1,1):
        box(x+side*(r+trim/2),y+depth*.5-.08,trim,depth+.16,z,h,TRIM,False)
        if not lod:
            box(x+side*(r+trim/2),y-.117,trim*1.68,.32,h-.095,h+.09,TRIM)
    for i in range(n):
        a=i*pi/n;b=(i+1)*pi/n
        # Stone chamfer returns into the opening at ~42 degrees.
        face(TRIM,arc(a,r+trim,-.16),arc(b,r+trim,-.16),arc(b,r,-.16),arc(a,r,-.16))
        face(TRIM,arc(a,r,-.16),arc(b,r,-.16),arc(b,r+.19,.013),arc(a,r+.19,.013))
        # narrow raised fillet projects from the outer archivolt
        if not lod:
            face(STONE,arc(a,r+trim,-.215),arc(b,r+trim,-.215),arc(b,r+trim*.78,-.215),arc(a,r+trim*.78,-.215))
        A=arc(a,r,0);B=arc(b,r,0)
        face(k,B,A,(A[0],y,cap),(B[0],y,cap))

def stairs(x,y,w,d,z,n):
    n=n if not lod else 7
    for i in range(n):
        v=y+i*d/n
        h=.245+(z-.245)*(i+1)/n
        plate(GRAY,x,v,.245+(z-.245)*i/n,w,(z-.245)/n)
        face(PAVE,(x-w/2,v,h),(x+w/2,v,h),(x+w/2,v+d/n,h),(x-w/2,v+d/n,h))
    for side in (-1,1):
        u=x+side*(w/2+.24)
        for offset,k in ((.69,STONE),(.82,TRIM)):
            l=u-.25;r=u+.25
            a,b=.245+offset,z+offset
            face(k,(l,y,a),(r,y,a),(r,y+d,b),(l,y+d,b))
            for i,j in ((r,1),(l,-1)):
                points=[(i,y,.245 if k==STONE else a-.13),(i,y+d,.245 if k==STONE else b-.13),(i,y+d,b),(i,y,a)]
                face(k,*(points if j==1 else points[::-1]))
            plate(k,u,y,.245 if k==STONE else a-.13,.5,offset if k==STONE else .13)

def twin_lobby():
    global F
    F=east
    # Recessed landing and hipped end towers.
    box(0,12.55,43.1,8,.245,3.7,GRAY,PAVE)
    box(0,16.4,24.2,6.35,3.7,14.12,BRICK,STONE)
    for s in (-1,1):
        x=s*16.68
        box(x,12.8,9.45,10.8,.245,9.42,GRAY)
        box(x,12.8,9.34,10.7,9.42,20.14,PALE)
        roof(x,12.8,10.78,12,20.45,2.95,1.22,True)
        if lod==2: continue
        box(x,12.8,2.43,3.3,22.49,23.75,TRIM)
        box(x,12.8,9.58,10.9,9.15,9.54,TRIM)
        box(x,12.8,9.57,10.88,18.83,19.13,TRIM)
        box(x,12.8,9.46,10.81,20.05,20.25,TRIM)
        box(x,12.8,2.68,3.55,23.68,23.95,GRAY)
        arch(x,6.5,3.67,1.94,3.22,9,GRAY)
        for t in (-1,1): box(x+t*3.32,6.85,2.85,.72,3.7,9,GRAY)
        plate(GRAY,x,6.5,9,9.42,.16)
        window(x,7.45,9.86,4.18,3.68,4,light=True)
        window(x,7.45,15.48,3.56,2.61,4,light=True)
        plate(BRICK,x,7.39,13.54,4.18,1.81)
        plate(STEEL,x,7.39,19.41,6.96,.3)
        box(x,7.3,4.18,.38,18,18.39,TRIM)
        for t in (-1,1):
            box(x+2.87*t,7.44,.22,.26,9.56,17.32,BRICK)
            # side and rear panes
            F=(*pose(east,x,12.8),east[2]+t*pi/2)
            for level in (10.5,15.45):
                window(0,-4.67,level,5.72,2.23,5,light=True)
            F=east
        F=(*pose(east,x,12.8),east[2]+pi)
        window(0,-5.35,15.48,4.61,2.61,4,light=True)
        F=east
        if not lod:
            for j in range(-3,4):
                box(x+j*1.42,7.05,.23,.9,19.81,20.16,SOFFIT)
            for j in range(-2,3):
                box(x+s*4.88,12.8+j*2,.86,.21,19.81,20.17,SOFFIT)
    if lod==2:
        box(0,11.8,24,4,3.7,14.1,BRICK)
        box(0,4.4,23,8.5,.245,3.7,GRAY)
        return
    stairs(0,.4,22.45,8.15,3.7,22)
    y=10.1
    # backed vestibule with a full-height central aperture and six flanking arches
    arch(0,y,3.7,2.77,5.05,13.91,PALE,1.2,.41)
    plate(SIGN,0,y-.06,11.99,6.16,1.65)
    for t in (-1,1):
        box(t*2.93,y+.37,.33,.72,8.71,13.79,PALE)
        box(t*3.566,y+.53,.355,.82,3.7,8.12,BRICK)
    for t in (-1,1):
        box(t*3.22,y+.42,.39,1.22,3.7,13.77,TRIM)
        box(t*3.22,y+.28,.66,1.5,3.7,4.12,GRAY)
        box(t*3.22,y+.31,.72,1.52,8.63,8.87,TRIM)
        for j in range(3):
            x=t*(4.84+2.89*j)
            arch(x,y+.12,3.7,1.13,2.38,8,BRICK,.71,.175)
            box(x+t*1.445,y+.45,.63,.66,3.7,8,BRICK)
            box(x+t*1.445,y+.3,.52,1,3.7,6.12,TRIM)
            box(x+t*1.445,y+.31,.57,1.04,3.7,4.13,GRAY)
            if not lod: box(x+t*1.445,y+.067,.37,.25,6.52,6.9,TRIM)
            window(x,y+.12,9.19,1.76,2.21,1)
            for h in (9.02,11.34): box(x,y+.015,2.02,.43,h,h+.21,TRIM)
            post(x,y-.14,.114,9.19,11.36,STONE,8)
        box(t*7.75,y+1.85,8.76,3.46,8,13.86,BRICK)
        box(t*7.86,y+1.88,8.79,3.9,13.86,14.17,TRIM)
    box(0,y+.74,7.04,2.03,13.73,14.24,TRIM)
    box(0,11.9,10.18,3.46,14.22,14.87,BRICK)
    box(0,11.9,10.36,3.55,14.85,15.05,TRIM)
    face(BRICK,(-3.65,10.14,15.05),(3.65,10.14,15.05),(0,10.14,17.23))
    face(BRICK,(-3.65,13.66,15.05),(0,13.66,17.23),(3.65,13.66,15.05))
    for t in (-1,1):
        a,b=((-3.76,15),(0,17.23)) if t==-1 else ((0,17.23),(3.76,15))
        face(TRIM,(a[0],10,a[1]),(b[0],10,b[1]),(b[0],10,b[1]+.24),(a[0],10,a[1]+.24))
        face(TRIM,(a[0],10,a[1]+.24),(b[0],10,b[1]+.24),(b[0],13.83,b[1]+.24),(a[0],13.83,a[1]+.24))
    box(0,10.095,.135,.22,15.66,17.23,STONE)
    box(0,10.055,.35,.28,15.45,15.82,STONE)
def west_entry():
    global F
    F=west
    box(0,16.12,25.3,8.8,.245,16.08,PALE,GREEN)
    box(0,10.9,25.52,4.64,3.02,4.11,GRAY,PAVE)
    box(0,10.2,26.06,3.93,10.31,10.73,TRIM)
    if lod==2:
        box(0,4.59,9.6,8,.245,4.11,GRAY)
        return
    stairs(0,.58,8.62,8,4.11,24)
    for x in (-10,-5.22,5.22,10):
        post(x,8.8,.36,.245,4.19,GRAY)
        post(x,8.8,.279,4.19,10.36,TRIM)
        for h in (3.1,4.15,5.13,9.91):
            post(x,8.8,.39,h,h+.19,STONE)
    box(0,8.86,25.5,.38,10.13,10.4,TRIM)
    for x,r in [(-8.53,1.48),(-4.71,1.48),(0,2.46),(4.71,1.48),(8.53,1.48)]:
        arch(x,10.73,4.11,r,2.61,10.24,BRICK)
        window(x,11.72,.45,2*r,2.48,3)
    for x in (-6.62,-2.84,2.84,6.62,-11.33,11.33):
        box(x,11.24,2.64 if abs(x)>10 else .86,1.02,4.11,10.24,BRICK)
    # Mount the nameplate on the portico crossbeam, clear of the roof lip.
    box(0,8.38,4.24,.68,9.39,10.64,TRIM)
    plate(SIGN,0,8.01,9.43,4.12,1.17)
    if not lod:
        for side in (-1,1):
            # Railing on the elevated west terrace leaves the stair opening free.
            for h in (4.31,5.02):
                box(side*8.76,8.65,7.65,.086,h,h+.067,STEEL)
            for j in range(16):
                box(side*(4.97+j*.5),8.65,.046,.046,4.11,5.02,STEEL)
        for j in range(-31,32):
            if abs(j)<6: continue
            box(j*.395,8.345,.145,.31,10.54,10.682,SOFFIT)
    for j in range(-2,3):
        window(j*4.64,11.72,11.64,4,3.14,4,light=True)
    box(0,11.59,25.68,.54,15.41,16.24,TRIM)
    box(0,8.42,25.92,.65,10.67,10.93,TILE)
    F=(*pose(west,0,20.52),west[2]+pi)
    for j in range(-2,3):
        for h in (.78,4.72,8.64,12.52):
            window(j*4.64,0,h,3.87,2.71,4,light=True)
    F=west
    for j in (-1,1):
        box(j*12.42,16.12,.45,8.8,16.08,16.64,STONE)
    for v in (12.03,20.24):
        box(0,v,24.28,.45,16.08,16.64,STONE)

def academic(x0,x1,y0,y1,z,stories,style,facades):
    """The white mullion grid in the courtyard and the red spandrel rows outside."""
    global F
    F=neutral
    x=(x0+x1)/2;y=(y0+y1)/2;w=x1-x0;d=y1-y0
    box(x,y,w,d,.245,z,BRICK if style=='west' else PALE,GREEN)
    if lod==2:return
    box(x,y,w+.39,d+.39,z-.5,z+.07,TRIM,GREEN)
    box(x,y,w+.13,d+.13,.245,3.11,GRAY)
    for i,(a,b,l,theta) in enumerate(((x,y0,w,0),(x1,y,d,pi/2),(x,y1,w,pi),(x0,y,d,-pi/2))):
        F=(a,b,theta)
        if not lod:
            box(0,.23,l,.46,z+.07,z+.73,STONE)
            box(0,.23,l+.1,.62,z+.73,z+.87,TRIM)
        if i not in facades: continue
        n=round(l/4.23)
        spacing=l/n
        unit=(z-.48)/stories
        for j in range(n):
            u=(j+.5)*spacing-l*.5
            if not lod:
                box(u-spacing*.5,0,.32,.66,.245,z-.5,TRIM)
            for f in range(stories):
                h=.93+unit*f
                if style!='west' and f>0:
                    plate(BRICK,u,-.038,h-1.45,spacing-.48,1.31)
                window(u,-.074,h,spacing*.81,unit-1.64,4 if style=='west' else 5,light=i in (1,3))
            if style=='west' and not lod:
                box(u,-.13,spacing*.85,.28,z-1.37,z-1.19,TRIM)
    F=neutral
    if not lod:
        for i in range(1,int(w/9)+1):
            box(x0+i*w/(int(w/9)+1),y,.41,d-.98,z+.07,z+.12,PAVE)
        box(x,y,w-.99,.43,z+.07,z+.15,PAVE)

def build():
    global F,main
    main=Batch();F=neutral
    prism(plan,0,.245,GRAY,PAVE)
    # Western low wings flank the lake-facing portico. The two straight bars leave an open court.
    academic(-50.4,-27.2,12.5,41.8,12.7,3,'west',(0,1,2,3))
    academic(-50.4,-27.2,-42.7,-12.5,12.76,3,'west',(0,1,2,3))
    academic(-32,30,-30.6,-12.45,17.56,4,'reading',(0,1,2,3))
    academic(-29,27,12.45,24.7,17.45,4,'reading',(0,1,2,3))
    academic(6,28,-12.49,12.48,16.64,4,'atrium',(1,3))
    academic(27.05,43,-22.4,11.9,13.46,3,'reading',(0,1,2))
    F=east
    box(0,24,36.5,13.1,.245,12.95,PALE,GREEN)
    if lod!=2:
        for side in (-1,1):
            box(side*18.19,24,.48,13.1,12.95,13.54,TRIM)
            F=(*pose(east,0,24),east[2]+side*pi/2)
            for i in (-4,0,4):
                for h in (1,5,9): window(i,-18.25,h,3.08,2.56,3)
            F=east
        box(0,18,36.48,.55,12.95,13.47,TRIM)
        for i in range(-2,3):
            box(i*6.1,24.4,.37,12,12.95,13.01,PAVE)
    F=neutral
    # Glazed skylight over the eastern end of the courtyard
    box(17,0,19,20,16.64,16.98,TRIM,TILE)
    if lod!=2:
        for i in range(-3,4):
            for t in (-1,1):
                box(17+i*2.41,t*4.74,1.52,7.77,16.98,17.23,GRAY,ROOFLIGHT)
    for x,y,w,d,h in [(-41.93,-36.28,8.8,10.6,12.76),(-41.93,34.8,9.1,10.6,12.7),
                      (-20.4,-15.21,7.48,9.22,17.56),(17.91,20.16,7.32,7,17.45)]:
        if lod==2:
            roof(x,y,w+.75,d+.74,h+.32,3.24,d*.3,True)
            continue
        box(x,y,w,d,h,h+1.54,PALE)
        roof(x,y,w+.75,d+.74,h+1.74,1.82,d*.3,True)
    # Axial south portal with the raised tile ridge in aerial 07 and 10
    box(15,-22.01,13.52,18.15,.245,19.02,PALE)
    roof(15,-22.01,13.92,18.67,19.11,3.02,6.26,True)
    if lod!=2:
        window(15,-31.1,3.65,8.76,10.42,5,True)
        for u in (10.22,19.78):
            box(u,-31.24,.7,.55,2.85,14.89,TRIM)
            window(u,-31.1,16.23,1.35,1.52,2)
        for j in range(4):
            box(15,-31.51+j*.1,10.59,.84,.245,.53+j*.24,STONE)
        # Courtyard walkway around an inset planter with granite coping
        box(-12,0,29.67,22.53,.245,.37,GRAY,STONE)
        box(-12,0,20.66,14.3,.37,.69,STONE,GREEN)
        for i in range(-2,3):
            box(-12+i*4.1,0,.32,14.25,.69,.73,PAVE)
    west_entry()
    twin_lobby()
    return main.object('' if lod==0 else '_LOD'+str(lod))

def audit(obj):
    m=obj.data
    zs=[p.co.z for p in m.vertices]
    min_clear=min(P['poly_signed_dist_and_grad'](v.co.x,v.co.y,outline)[0]*-1 for v in m.vertices)
    down=sum(p.normal.z<-.7 for p in m.polygons)
    low=sum(abs(p.normal.z)>.7 and min(m.vertices[i].co.z for i in p.vertices)<.1 for p in m.polygons)
    degen=sum(p.area<1e-6 for p in m.polygons)
    # loop count is a conservative upper bound after UV/hard-normal splitting
    print(obj.name,len(m.vertices),len(m.polygons),len(m.loops),min(zs),max(zs),min_clear,low,down,degen,flush=True)
    assert min_clear>=-.0001 and min(zs)>=0 and down==low==degen==0
    assert len(m.vertices)<38000 and len(m.loops)<50000
    assert all(abs(p.co.x)<=416 and abs(p.co.y)<=368 for p in m.vertices)
    if obj.name.endswith(('_Win','_Gls')): assert len(m.materials)==0
    else: assert min(zs)==0 and len(m.materials)==1 and m.materials[0].name==NAME
    results[obj.name]=dict(vertices=len(m.vertices),faces=len(m.polygons),triangles=len(m.loop_triangles),loops=len(m.loops),materials=len(m.materials),
                           z=[round(min(zs),4),round(max(zs),4)],low_horiz=low,down_horiz=down,degenerate=degen)

def lake_clearance():
    world3=P['ObstacleWorld'](bp)
    pts=P['compute_chemical_lake_contour'](P['ET'].fromstring(P['SRC_SVG'].read_text('utf8')),world3)
    for i in range(3):
        bm=bmesh.new();u=bm.loops.layers.uv.new();quads=[]
        P['build_chemical_lake'](bm,u,pts,world3,i,quads)
        xy=[(v.co.x,v.co.y) for v in bm.verts]
        hull=P['convex_hull_2d'](xy)
        bm.free()
        assert not P['poly_overlaps_poly'](hull,P['poly_bbox'](hull),outline,P['poly_bbox'](outline))
        gap=min(P['poly_signed_dist_and_grad'](*v,q)[0] for p,q in ((outline,hull),(hull,outline)) for v in p)
        print('Chemical Lake + promenade convex envelope',i,gap)
        assert gap>=1
        results['lake_clearance_LOD'+str(i)]=round(gap,4)

def site_clearance():
    """Read the saved P3 ground meshes without linking them to the new scene."""
    source=ROOT/'02_Blender_Models/P3_CampusBase/XMUCampusBase_Master.blend'
    with bpy.data.libraries.load(str(source),link=False) as (src,dst):
        dst.objects=['XMUCampusBase'+s for s in ('','_LOD1','_LOD2')]
    bounds=P['poly_bbox'](outline)
    for obj in dst.objects:
        m=obj.data
        hits=[]
        for face in m.polygons:
            if face.normal.z<.7: continue
            q=[tuple((obj.matrix_world@m.vertices[i].co)[:2]) for i in face.vertices]
            if P['poly_overlaps_poly'](q,P['poly_bbox'](q),outline,bounds):
                hits.append((face.index,tuple(face.center)))
        print(obj.name,'base surface intersections',len(hits),hits[:2])
        results[obj.name+'_overlaps']=len(hits)
        assert not hits
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(m)

def shader(name,rgb=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nt=mat.node_tree; new=nt.nodes.new; link=nt.links.new
    bsdf=nt.nodes.get('Principled BSDF')
    if rgb:
        bsdf.inputs['Base Color'].default_value=(*rgb,1)
        bsdf.inputs['Roughness'].default_value=.24
    else:
        def texture(key,col,y):
            tex=new('ShaderNodeTexImage');tex.location=(-925,y)
            tex.image=bpy.data.images.load(str(OUT/f'{NAME}_{key}.png'))
            tex.image.colorspace_settings.name=col
            return tex
        link(texture('BaseColor','sRGB',350).outputs['Color'],bsdf.inputs['Base Color'])
        norm=new('ShaderNodeNormalMap');norm.location=(-605,-300)
        norm.inputs['Strength'].default_value=.53
        link(texture('Normal','Non-Color',-380).outputs['Color'],norm.inputs['Color'])
        link(norm.outputs['Normal'],bsdf.inputs['Normal'])
        mask=texture('MaskMap','Non-Color',0);mask.image.alpha_mode='CHANNEL_PACKED'
        inv=new('ShaderNodeMath');inv.operation='SUBTRACT';inv.location=(-515,30)
        inv.inputs[0].default_value=1
        link(mask.outputs['Alpha'],inv.inputs[1]);link(inv.outputs[0],bsdf.inputs['Roughness'])
        sep=new('ShaderNodeSeparateColor');sep.location=(-530,240)
        link(mask.outputs[0],sep.inputs[0]);link(sep.outputs[0],bsdf.inputs['Metallic'])
        link(sep.outputs[1],bsdf.inputs['Coat Weight'])
    geom=new('ShaderNodeNewGeometry');geom.location=(40,540)
    mix=new('ShaderNodeMixShader'); mix.location=(340,175)
    transp=new('ShaderNodeBsdfTransparent');transp.location=(35,-135)
    link(geom.outputs['Backfacing'],mix.inputs[0]);link(bsdf.outputs[0],mix.inputs[1]);link(transp.outputs[0],mix.inputs[2])
    out=nt.nodes['Material Output']; out.location=(600,165); link(mix.outputs[0],out.inputs[0])
    return mat
def render():
    # Transparent daylight layers only after saving the zero-slot special meshes.
    for obj,color,alpha in ((winobj,(.04,.11,.15),.14),(glassobj,(.15,.4,.56),.23)):
        mat=shader('QA'+obj.name,color)
        mat.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=alpha
        obj.data.materials.append(mat)
    bpy.ops.mesh.primitive_plane_add(size=800,location=(cx,cy,0))
    terrain=shader('QA Terrain',(.21,.26,.19))
    terrain.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
    bpy.context.active_object.data.materials.append(terrain)
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.78,.85,1,1)
    bg.inputs[1].default_value=.84
    scene.render.engine='CYCLES'
    scene.cycles.samples=8;scene.cycles.use_denoising=True
    try:
        cp=bpy.context.preferences.addons['cycles'].preferences
        cp.compute_device_type='OPTIX';cp.get_devices()
        for dev in cp.devices: dev.use=dev.type=='OPTIX'
        if any(dev.use for dev in cp.devices): scene.cycles.device='GPU'
    except (ValueError,RuntimeError): pass
    scene.render.resolution_x=1520;scene.render.resolution_y=1014
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.active_object;sun.data.energy=3.38;sun.data.angle=radians(6)
    bpy.ops.object.camera_add()
    cam=bpy.context.active_object;scene.camera=cam
    def shot(name,f,loc,aim,lens,scale=None):
        def pos(a): return Vector((*world(*pose(f,*a[:2])),a[2]))
        cam.location=pos(loc)
        cam.rotation_euler=(pos(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens;cam.data.type='PERSP'
        if scale:
            cam.data.type='ORTHO';cam.data.ortho_scale=scale
        sun.rotation_euler=(radians(44),radians(10),f[2]+rot-.39)
        scene.render.filepath=str(PREV/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    shot('01_East',east,(0,-51,7.8),(0,10,10.2),40)
    shot('02_Southeast',neutral,(139,-140,108),(7,0,6),42,163)
    shot('03_West',west,(0,-41,6.5),(0,10.2,8.35),41)
    shot('04_Top',neutral,(9,0,220),(9,0,0),42,179)
    shot('05_Arcade',east,(-3.2,-13,5.2),(0,10.1,10.3),29)
    shot('06_Northwest',(*neutral[:2],pi),(109,-113,67),(0,0,9),36,174)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
bpy.context.preferences.filepaths.save_version=0
material=shader(NAME)
results={}
lake_clearance()
site_clearance()
gls,win=Batch(),Batch()
lods=[]
for lod in range(3): lods.append(build())
winobj=win.object('_Win');glassobj=gls.object('_Gls')
assert len(lods[1].data.polygons)<len(lods[0].data.polygons)*.48
assert len(lods[2].data.polygons)<300
assert len(lods[2].data.loop_triangles)<300
if '--check' not in sys.argv:
    for obj in lods+[winobj,glassobj]:
        P['export_cs2_fbx'](obj,OUT/(obj.name+'.fbx'))
    shared={f'{NAME}_LOD{i}_{s}.png':f'{NAME}_{s}.png' for i in (1,2) for s in ('BaseColor','ControlMask','Emissive','MaskMap','Normal')}
    (OUT/'settings.json').write_text(json.dumps(dict(sharedAssets=shared),indent=2),'utf8')
    (MODELS/'audit.json').write_text(json.dumps(results,indent=2),'utf8')
    for obj in lods[1:]: obj.hide_viewport=obj.hide_render=True
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=lods[0]
    lods[0].select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(MODELS/(NAME+'_Master.blend')))
    render()
