"""Build and audit XMU fixed gates. Run from repo root after generate_p4_u1_textures.py.
E:/Blender/blender.exe -b --factory-startup -t 4 --python-exit-code 1 -P 06_Scripts/build_p4_u1_gates.py
"""
import json
from pathlib import Path
from math import radians, cos, sin, pi, hypot
import bpy
from mathutils import Vector, geometry

ROOT = Path(__file__).resolve().parents[1]
NAME = 'XMUGatesUpgrade'
BP = json.loads((ROOT/'01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json').read_text(encoding='utf8'))
DIR = ROOT/'02_Blender_Models/P4_U1_Gates'
OUT = ROOT/'04_ProjectFiles'/NAME
QA = DIR/'previews'
QA.mkdir(parents=True,exist_ok=True)
BASE = ROOT/'02_Blender_Models/P3_CampusBase/XMUCampusBase_Master.blend'
GATES = {g['id']:g for g in BP['upgrade_1_gates']}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'
SC.unit_settings.scale_length = 1
# The two west-facing fronts have their outside faces at local -Y, so we reverse
# both axes of their blueprint frame. Their long axis and centre are unchanged.
def frame(g):
    global X,Y,C,S
    a = radians(-g['rot_y_deg']+(180 if g['id']!='gate_baicheng' else 0))
    X,Y,C,S = g['cs2_x'],-g['cs2_z'],cos(a),sin(a)

def world(x,y,z):
    return (X+C*x-S*y,Y+S*x+C*y,z)

def local(p):
    x,y=p[0]-X,p[1]-Y
    return (C*x+S*y,-S*x+C*y)

class Mesh:
    def __init__(self):
        self.v,self.f,self.uv,self.index = [],[],[],{}
    def face(self,points,tile=2):
        pts=[tuple(round(a,6) for a in p) for p in points]
        ids=[]
        for p in pts:
            if p not in self.index:
                self.index[p]=len(self.v)
                self.v.append(world(*p))
            ids.append(self.index[p])
        assert len(set(ids))==len(ids),pts
        self.f.append(ids)
        if tile<0:
            self.uv.extend([(0,0),(1,0),(1,1),(0,1)])
            return
        a,b,d=Vector(pts[0]),Vector(pts[1]),Vector(pts[-1])
        if tile>=12:
            x,y=(tile%2)*1024,1536+((tile-12)//2)*256
            w,h=1024,256
        else:
            x,y=tile%4*512,tile//4*512
            w,h=512*min(1,max(.08,(b-a).length/6)),512*min(1,max(.08,(d-a).length/6))
        uv=[(x+5,y+h-5),(x+w-5,y+h-5),(x+w-5,y+5),(x+5,y+5)]
        self.uv.extend((u/2048,1-v/2048) for u,v in uv[:len(ids)])
    def project(self,start,tile,x0,x1,z0,z1):
        """Preserve straight masonry joints across an entire arch, irrespective of its tessellation."""
        for i in range(start,len(self.f)):
            if i>start+1: break
            for j,idx in enumerate(self.f[i]):
                p=self.v[idx]
                u=tile%4*512+5+502*(local(p)[0]-x0)/(x1-x0)
                v=tile//4*512+5+502*(z1-p[2])/(z1-z0)
                self.uv[-4*(len(self.f)-i)+j]=(u/2048,1-v/2048)
    def finish(self,suffix):
        name=NAME+suffix
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.v,[],self.f)
        m.update()
        assert not m.validate(verbose=True)
        uv=m.uv_layers.new(name='UVMap')
        assert len(self.uv)==len(uv.data)
        for l,p in zip(uv.data,self.uv): l.uv=p
        ob=bpy.data.objects.new(name,m)
        SC.collection.objects.link(ob)
        if suffix!='_Win': m.materials.append(MAT)
        assert len(m.materials)==int(suffix!='_Win')
        assert ob.location.length==0 and ob.scale[:]==(1.,1.,1.)
        v,f=len(m.vertices),len(m.polygons)
        low=sum(abs(p.normal.z)>.7 and min(m.vertices[i].co.z for i in p.vertices)<.1 for p in m.polygons)
        down=sum(p.normal.z<-.7 for p in m.polygons)
        assert low==down==0 and all(p.area>1e-6 for p in m.polygons),(low,down)
        assert all(abs(x)<=416 and abs(y)<=368 and z>=0 for x,y,z in self.v)
        assert min(p[2] for p in self.v)==0 or suffix=='_Win'
        assert v<38000 and len(m.loops)<50000
        print(name,v,f,len(m.loops),'loops | low_horiz',low,'down_horiz',down)
        return ob

def box(cx,cy,w,d,z,h,t=2,top=None):
    # Horizontal ground caps are always omitted. The feet of the plinths are open.
    x0,x1,y0,y1=cx-w/2,cx+w/2,cy-d/2,cy+d/2
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    for a,b in zip(corners,corners[1:]+corners[:1]):
        count=1 if L==2 or t not in (1,3) else max(1,round((h-z)/6))
        for i in range(count):
            z1=z+(h-z)*i/count
            z2=z+(h-z)*(i+1)/count
            M.face([(*a,z1),(*b,z1),(*b,z2),(*a,z2)],t)
    M.face([(*a,h) for a in corners],t if top is None else top)

def band(x1,x2,z1,z2,h1,h2,y,d,t,vault=False,end=True,back=None):
    """Front and rear spandrel, top, optional pitched intrados over a through opening."""
    a,b=y-d/2,y+d/2
    l=(x1,a,z1); r=(x2,a,z2); u=(x2,a,h2); v=(x1,a,h1)
    L=(x1,b,z1); R=(x2,b,z2); U=(x2,b,h2); V=(x1,b,h1)
    M.face([l,r,u,v],t)
    M.face([R,L,V,U],t if back is None else back)
    M.face([v,u,U,V],t)
    if vault:
        # A folded soffit meets a raised middle rib. No horizontal downward faces.
        k=d*.55
        p,q=(x1,y,z1+k),(x2,y,z2+k)
        M.face([r,l,p,q],6)
        M.face([q,p,L,R],6)
    if end:
        M.face([L,l,v,V],t)
        M.face([r,R,U,u],t)

def beam(x,y,w,d,b,h,t):
    band(x-w/2,x+w/2,b,b,h,h,y,d,t,True)

def shaft(x,y,profile,n=12,t=2):
    rings=[]
    for z,r in profile:
        rings.append([(x+cos(i*2*pi/n)*r,y+sin(i*2*pi/n)*r,z) for i in range(n)])
    for lo,hi in zip(rings,rings[1:]):
        for i in range(n):
            M.face([lo[i-1],lo[i],hi[i],hi[i-1]],t)
    for i in range(1,n-1):
        M.face([rings[-1][0],rings[-1][i],rings[-1][i+1]],t)

def sign(x,y,z,w,h,t):
    M.face([(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y,z+h),(x-w/2,y,z+h)],t)

def arch(x,r,b,rise,h,d,n,t,trim):
    # The arc always has an even number of segments, with a vertex at the crown.
    def pt(i,off=0):
        a=pi*(1-i/n)
        return x+(r+off)*cos(a),b+(rise+off)*sin(a)
    for i in range(n):
        p,q=pt(i),pt(i+1)
        start=len(M.f)
        band(p[0],q[0],p[1],q[1],h,h,0,d,t,True,False)
        M.project(start,t,x-r,x+r,b,h)
        if L==2: continue
        a,c=pt(i,trim),pt(i+1,trim)
        border=6 if t==1 else 2
        for k in (-1,1):
            y=k*(d/2+.092)
            def F(poly,material):
                M.face(poly if k==-1 else poly[::-1],material)
            def V(pair,dep=0):
                return (pair[0],y-k*dep,pair[1])
            F([V(p),V(q),V(c),V(a)],border)
            F([V(a),V(c),V(c,.11),V(a,.11)],border)
            if L==0:
                s=(p[0]*.96+q[0]*.04,p[1]*.96+q[1]*.04)
                e=(a[0]*.96+c[0]*.04,a[1]*.96+c[1]*.04)
                F([V(p,-.005),V(s,-.005),V(e,-.005),V(a,-.005)],5)
    if t==1 and L!=2:
        for k in (-1,1):
            box(x,k*(d/2+.09),r*.18,.32,b+rise-.23,b+rise+trim+.19,6)
        for s in (-1,1):
            box(x+s*(r+.5*trim),0,trim,d+.18,.21,b,6)

def booth(x,y,w,d):
    box(x,y,w,d,.2,2.95,10)
    box(x,y,w+.25,d+.25,2.91,3.14,7)
    if L==2: return
    box(x,y,w+.1,d+.1,1.03,1.16,2)
    for k in (-1,1):
        for j in range(3):
            u=x+(j-1)*w*.29
            a,b=u-w*.132,u+w*.132
            p=y+k*(d/2+.025)
            face=[(a,p,1.16),(b,p,1.16),(b,p,2.69),(a,p,2.69)]
            WIN.face(face if k<0 else face[::-1],-1)
        if L==0:
            for j in (-1,0,1,2):
                box(x+(j-.5)*w*.29,p,.053,.067,1.1,2.8,7)
            box(x,p,w*.93,.12,2.69,2.8,7)
        u=x+k*(w/2+.025)
        p,q=y-d*.38,y+d*.38
        face=[(u,p,1.16),(u,q,1.16),(u,q,2.69),(u,p,2.69)]
        WIN.face(face if k>0 else face[::-1],-1)

def danan():
    d=2.6
    for s in (-1,1):
        box(s*11.69,-.34,13.62,7.56,0,.24,9,8)
        box(s*7.1,0,3.8,d,0,14.05,1)
        box(s*15,0,2,2.21,0,11.28,1)
        # Side arches in slightly recessed masonry.
        arch(s*11.5,2.5,6.25,2.48,11.28,2.21,[18,8,2][L],1,.32)
        box(s*12.54,0,7.08,2.5,11.27,12.43,0)
        if L!=2:
            for b,w,t in [(10.85,2.8,10),(11.13,3.11,2),(12.32,2.74,10),(12.54,2.98,2)]:
                box(s*12.55,0,7.18,w,b,b+.24,t)
        if L==2: continue
        for k in (-1,1):
            for xx,hi,r in [(6.14,13.62,.58),(8.1,13.62,.58),(15.04,10.9,.46)]:
                x,y=s*xx,k*(1.84 if xx<9 else 1.5)
                box(x,y,r*2.42,r*2.45,.2,2.04,9)
                if L==0:
                    box(x,y,r*2.7,r*2.7,.23,.56,10)
                    box(x,y,r*2.82,r*2.82,1.98,2.18,2)
                    shaft(x,y,[(2.16,1.14*r),(2.34,1.26*r),(2.48,r),
                               (5,r*1.015),(hi-1.13,r*.9),(hi-.96,r*1.06),
                               (hi-.82,r*.91),(hi-.71,r*.94),(hi-.42,r*1.24),
                               (hi-.29,r*1.24)],16)
                    box(x,y,r*2.87,r*2.87,hi-.32,hi+.04,2)
                else: shaft(x,y,[(2,r),(hi,r*.92)],8)
    arch(0,5.2,6.63,5.1,14.05,d,[32,12,4][L],1,.47)
    box(0,0,18.42,5.5,13.59,14.45,10)
    box(0,0,17.7,3.1,14.44,15.27,0)
    if L==0:
        for z,w,d1 in [(13.53,18.03,5.29),(14.37,18.82,5.84),(14.66,18.4,4.49),(15.18,18.23,3.61)]:
            box(0,0,w,d1,z,z+.19,2)
    # Stepped rose-granite gable (paired return mouldings and two raking cornices).
    box(0,0,13.7,2.5,15.24,17.26,1)
    box(0,0,10.76,2.5,17.26,18.55,1)
    for s in (-1,1):
        lo,hi=sorted([0,s*3.71])
        band(lo,hi,18.55,18.55,20.97-.4*abs(lo),20.97-.4*abs(hi),0,2.5,1,False,False)
        if L!=2:
            for k in (-1,1):
                for offset,t in [(0,2),(.43,10)]:
                    for u,v,z in [(6.85,5.38,17.26),(5.38,3.71,18.55),(3.71,0,19.486)]:
                        y=k*(1.33+offset*.24)
                        x=s*(u-offset)
                        box(x,y,.26,.43,z-1.54-offset,z+.15-offset,t)
                        a,b=sorted([x,s*max(0,v-offset)])
                        if v: box((a+b)/2,y,b-a,.42,z-.11-offset,z+.15-offset,t)
                        else:
                            z0,z1=20.85-.4*abs(a)-offset*1.4,20.85-.4*abs(b)-offset*1.4
                            band(a,b,z0,z1,z0+.27,z1+.27,y,.45,t,False,False)
    # Return walls on the high part of the gable.
    for s in (-1,1):
        x=s*3.71
        M.face([(x,-s*1.25,18.55),(x,s*1.25,18.55),(x,s*1.25,19.486),(x,-s*1.25,19.486)],1)
    sign(0,-1.263,15.5,8.36,1.98,12)
    if L==0:
        for x in [-3.45,-1.17,1.17,3.45]:
            box(x,-1.85,.36,.22,14.84,15.6,5)
        booth(7.07,-3.43,2.53,1.26)

def xicun():
    # Both actual P3 asphalt spines pass under a single long canopy.
    x=14.25
    for s in (-1,1):
        poly=[(s*14.73,-3.405),(s*19.06,-3.405),(s*19.06,2.345),(s*14.12,2.345),(s*14.12,-2.27)]
        if s<0: poly.reverse()
        for p,q in zip(poly,poly[1:]+poly[:1]):
            M.face([(*p,0),(*q,0),(*q,.24),(*p,.24)],9)
        for j in range(1,len(poly)-1):
            M.face([(*poly[0],.24),(*poly[j],.24),(*poly[j+1],.24)],8)
        box(s*14.96,-.04,1.42,2.26,0,7.45,0)
        box(s*18.18,-1.09,1.4,2.31,0,8.34,0)
        beam(s*16.4,-.63,2.86,1.88,3.95,7.41,0)
        if L!=2:
            box(s*16.43,-.7,3.6,3.53,3.6,4.02,11)
            for a in (14.96,18.18):
                box(s*a,-.68,1.48,2.76,.24,.54,10)
            for u in (-.51,.51):
                box(s*16.46+u,-2.09,.126,.14,.24,1.09,5)
    # Removed doorway-blocking _Win guard booth behind left small pedestrian arch so both
    # left and right pedestrian passages are clean, symmetrical, and unobstructed in CS2.
    beam(0,0,28.54,2.15,7.35,10.55,4)
    # Projecting sandstone-champagne canopy, bearing struts, reveal and shadow line.
    beam(0,-.44,28.58,1.4,5.8,6.63,11)
    for u in (-10.21,10.21):
        box(u,-.23,1.8,1.26,6.57,7.9,10)
    if L!=2:
        for k in (-1,1):
            band(-14.28,14.28,6.12,6.12,6.77,6.77,-.44+k*1.22,1.13,10,True)
            box(0,-.44+k*1.79,28.59,.12,6.06,6.32,5)
            for j in range(-6,7):
                box(j*2.03,-.44+k*1.86,.036,.054,6.1,6.74,5)
    # Rising swept walls, low-relief stone ribbon motifs.
    for s in (-1,1):
        count=[10,4,2][L]
        def profile(t): return (s*(x+4.67*t),-1.12-1.6*t*t,7.26-2.08*t,10.55+1.42*t*t)
        for i in range(count):
            x1,y1,z1,h1=profile(i/count)
            x2,y2,z2,h2=profile((i+1)/count)
            a,b,c,d=(x1,y1,z1),(x2,y2,z2),(x2,y2,h2),(x1,y1,h1)
            def rear(p): return (p[0],p[1]+2.24,p[2])
            def side(points):
                M.face(points if s==1 else points[::-1],4)
            start=len(M.f)
            side([a,b,c,d])
            side([rear(b),rear(a),rear(d),rear(c)])
            M.project(start,4,s*14.25,s*18.92,5.18,11.97)
            side([d,c,rear(c),rear(d)])
            if i==count-1: side([b,rear(b),rear(c),c])
            if i==0: side([rear(a),a,d,rear(d)])
        if L!=2:
            for a,b,c,d,thick in [(6.6,8.2,7.54,9.36,.67),(7.9,13.9,9.2,9.96,.37),
                                    (10.7,13.76,9.58,7.74,.46),(12.54,14.33,7.75,8.48,.36)]:
                if s<0: a,b,c,d=-b,-a,d,c
                band(a,b,c,d,c+thick,d+thick,-1.15,.22,4)
            for j in range(6):
                box(s*(7.7+1.22*j),1.11,.98,.21,8.07,9.51,0)
    box(0,-1.107,13.68,.19,7.4,10.03,4)
    sign(0,-1.213,7.44,13.05,2.54,13)

def lion(x,y):
    # Matched stone gate guardians on high plinths, facing the approach.
    box(x,y,1.21,1.19,.2,.53,0)
    box(x,y,1.03,1.02,.51,1.06,9)
    box(x,y,1.22,1.2,1.01,1.19,2)
    shaft(x,y+.03,[(1.18,.46),(1.49,.45),(1.88,.31),(2.01,.28)],10,9)
    for k in (-1,1):
        shaft(x+k*.204,y-.31,[(1.18,.16),(1.35,.154),(1.82,.113)],7)
        shaft(x+k*.226,y-.15,[(2.07,.101),(2.36,.118),(2.44,.065)],7)
    shaft(x,y-.18,[(1.82,.2),(2.02,.36),(2.24,.34),(2.42,.18)],12,2)
    box(x,y-.47,.39,.33,1.94,2.13,9)
    for k in (-1,1):
        box(x+k*.132,y-.487,.064,.054,2.151,2.214,6)

def baicheng():
    d=4.12
    for s in (-1,1):
        box(s*14.14,0,18.51,9.57,0,.24,9,8)
        box(s*6.9,0,3.4,d,0,21.56,3)
        # Double-pier gatehouses connected by low galleries.
        beam(s*12.16,.32,7.49,2.6,4.22,5.92,9)
        if L!=2:
            shaft(s*11.92,.32,[(.18,.5),(.64,.5),(.8,.4),(4.15,.4),(4.72,.82)],12)
            box(s*12.21,.32,7.64,3.47,5.79,6.15,3)
            for j in range(11):
                box(s*(8.92+.674*j),-.96,.052,.06,6.14,6.92,6)
            box(s*12.29,-.96,6.84,.074,6.89,6.97,6)
        for xx in (16.54,21.36):
            box(s*xx,0,2.67,4.51,0,14.27,3)
            if L!=2:
                box(s*xx,-2.16,3.05,1.23,12.73,13.11,2)
                box(s*xx,0,2.96,4.8,13.84,14.31,10)
                box(s*xx,-2.3,1.86,.22,10.79,12.67,2)
                for k in (-1,1):
                    box(s*xx+k*.8,-2.48,.18,.32,10.65,12.83,10)
        box(s*18.95,0,8.46,6.42,14.22,14.91,2)
        if L!=2:
            box(s*18.95,0,8.62,6.56,14.9,15.06,10)
            box(s*18.95,0,2.22,2.72,0,10.1,7)
            if L==0:
                for k in (-1,1):
                    for j in range(4):
                        low=3.32+1.54*j
                        x=s*18.95
                        y=k*1.396
                        face=[(x-.97,y,low),(x+.97,y,low),(x+.97,y,low+1.44),(x-.97,y,low+1.44)]
                        WIN.face(face if k<0 else face[::-1],-1)
                        box(x,y,.084,.075,low,low+1.44,6)
                        box(x,y,2.18,.11,low-.055,low+.042,10)
            booth(s*18.95,-.98,2.09,2.32)
            beam(s*18.95,0,2.3,2.61,9.62,11.27,3)
        if L==0:
            lion(s*6.51,-2.95)
            for j in range(4):
                box(s*5.18,.44,.11,.38,1.22+j*2.51,1.52+j*2.51,5)
    arch(0,5.2,14.37,1.86,21.56,3.67,[22,10,2][L],3,.18)
    for i in ([0,1,2] if L!=2 else [0,2]):
        box(0,0,17.36-1.47*i,4.32,21.52+i*.86-(.86 if L==2 and i==2 else 0),22.38+i*.86,3)
        if L==0: box(0,0,17.8-1.47*i,4.66,22.27+i*.86,22.43+i*.86,2)
    if L!=2:
        for k in [-1,1]:
            box(0,k*2.17,.21,.13,21.2,23.8,5)
            box(0,k*2.29,.64,.41,21.19,21.66,6)
            box(0,k*1.98,11.48,.29,18.24,19.77,3)
    sign(0,-2.14 if L!=2 else -1.86,18.26,7.86,1.46,14)
def material(name,solid=None):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes.get('Principled BSDF')
    if solid:
        bs.inputs['Base Color'].default_value=(*solid,1)
    else:
        for i,key in enumerate(('BaseColor','Normal','MaskMap')):
            img=nt.nodes.new('ShaderNodeTexImage')
            img.image=bpy.data.images.load(str(OUT/f'{NAME}_{key}.png'))
            img.location=(-930,300-350*i)
            if i: img.image.colorspace_settings.name='Non-Color'
            if not i: nt.links.new(img.outputs['Color'],bs.inputs['Base Color'])
            if i==1:
                n=nt.nodes.new('ShaderNodeNormalMap')
                n.location=(-510,-40)
                nt.links.new(img.outputs['Color'],n.inputs['Color'])
                nt.links.new(n.outputs['Normal'],bs.inputs['Normal'])
            if i==2:
                inv=nt.nodes.new('ShaderNodeMath')
                inv.location=(-440,-400)
                inv.operation='SUBTRACT'
                inv.inputs[0].default_value=1
                nt.links.new(img.outputs['Alpha'],inv.inputs[1])
                nt.links.new(inv.outputs[0],bs.inputs['Roughness'])
                rgb=nt.nodes.new('ShaderNodeSeparateColor')
                rgb.location=(-680,-330)
                nt.links.new(img.outputs['Color'],rgb.inputs[0])
                nt.links.new(rgb.outputs[0],bs.inputs['Metallic'])
                nt.links.new(rgb.outputs[1],bs.inputs['Coat Weight'])
    geo=nt.nodes.new('ShaderNodeNewGeometry')
    geo.location=(20,-120)
    mix=nt.nodes.new('ShaderNodeMixShader')
    mix.location=(430,220)
    tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.location=(220,-20)
    nt.links.new(geo.outputs['Backfacing'],mix.inputs[0])
    nt.links.new(bs.outputs[0],mix.inputs[1])
    nt.links.new(tr.outputs[0],mix.inputs[2])
    out=nt.nodes.get('Material Output')
    out.location=(680,210)
    nt.links.new(mix.outputs[0],out.inputs['Surface'])
    return m

def export(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(
        filepath=str(OUT/(obj.name+'.fbx')), use_selection=True, object_types={"MESH"},
        global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO",
    )

def disjoint(a,b):
    for poly in (a,b):
        for p,q in zip(poly,poly[1:]+poly[:1]):
            dx,dy=p[1]-q[1],q[0]-p[0]
            if dx==dy==0: continue
            aa=[dx*x+dy*y for x,y in a]
            bb=[dx*x+dy*y for x,y in b]
            if max(aa)<min(bb) or min(aa)>max(bb): return True
    return False

def audit(base):
    m=base.data
    for g,(half,clear) in zip(keys,[(4.87,6.4),(14.1,5.8),(4.875,13.8)]):
        frame(GATES[g])
        roads=[]
        for f in m.polygons:
            if f.normal.z<.7 or abs(f.center.x-X)>35 or abs(f.center.y-Y)>35: continue
            xy=[local(m.vertices[i].co) for i in f.vertices]
            if min(a for a,b in xy)<25 and max(a for a,b in xy)>-25 and min(b for a,b in xy)<6 and max(b for a,b in xy)>-6:
                roads.append(xy)
        assert roads
        for ob in objects:
            mesh=ob.data
            points=[v.co for v in mesh.vertices if hypot(v.co.x-X,v.co.y-Y)<32]
            if not points and ob.name.endswith('_Win'): continue
            assert points
            lo,hi=map(min,zip(*[local(v) for v in points])),map(max,zip(*[local(v) for v in points]))
            xl,yl=lo
            xr,yr=hi
            if ob.name==NAME: print(g,'AABB local',xl,xr,yl,yr,max(v.z for v in points),'P3 nearby polys',len(roads))
            footprint=[world(x,y,0)[:2] for x,y in [(xl,yl),(xr,yl),(xr,yr),(xl,yr)]]
            for b in BP['items']:
                polygon=[(x,-y) for x,y in b['poly_cs2']]
                for tri in geometry.tessellate_polygon([[Vector(p) for p in polygon]]):
                    assert disjoint(footprint,[polygon[i] for i in tri]),(g,b['id'])
            for f in mesh.polygons:
                if hypot(f.center.x-X,f.center.y-Y)>32: continue
                if min(mesh.vertices[i].co.z for i in f.vertices)>=clear-.001: continue
                xy=[local(mesh.vertices[i].co) for i in f.vertices]
                assert max(x for x,y in xy)<-half or min(x for x,y in xy)>half,(g,xy)
                for road in roads:
                    assert disjoint(xy,road),(g,ob.name,xy,road)
        print(g,'asphalt, buildings, curbs: clear')

def render():
    win.data.materials.append(material('QA_Glass',(.063,.135,.2)))
    bpy.ops.mesh.primitive_plane_add(size=1900)
    bpy.context.active_object.data.materials.append(material('QA_Terrain',(.165,.236,.132)))
    SC.world=bpy.data.worlds.new('QA_Daylight')
    SC.world.use_nodes=True
    SC.world.node_tree.nodes['Background'].inputs[0].default_value=(.71,.814,.99,1)
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.active_object
    sun.data.energy=3.35
    sun.data.angle=radians(3.7)
    bpy.ops.object.camera_add()
    cam=SC.camera=bpy.context.active_object
    cam.data.clip_end=1000
    SC.render.engine='CYCLES'
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.get_devices()
    for dev in pref.devices: dev.use=dev.type=='OPTIX'
    SC.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
    SC.cycles.samples=7
    SC.cycles.use_denoising=True
    SC.render.resolution_x=1280
    SC.render.resolution_y=900
    SC.render.resolution_percentage=100
    SC.render.image_settings.file_format='PNG'
    for g,zc,w in zip(keys,(10.2,5.5,11.65),(40,46,54)):
        frame(GATES[g])
        for label,(x,y,z),width in [('front',(0,-70,zc+6),w*1.055),('corner',(41,-41,24),w*1.03),
                                    ('rear',(-13,51,16),w*1.02),('top',(0,0,70),w*1.17)]:
            cam.location=Vector(world(x,y,z))
            cam.rotation_euler=(Vector(world(0,0,zc))-cam.location).to_track_quat('-Z','Y').to_euler()
            if label=='top': cam.rotation_euler=(0,0,radians(-GATES[g]['rot_y_deg']+(180 if g!='gate_baicheng' else 0)))
            cam.data.type='PERSP' if label=='front' else 'ORTHO'
            cam.data.lens=36*70/width
            cam.data.clip_start=22 if label!='top' else .1
            cam.data.ortho_scale=width
            v=Vector(world(-18,33 if label=='rear' else -33,37))-Vector(world(0,0,0))
            sun.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
            SC.render.filepath=str(QA/f'{g}_{label}.png')
            bpy.ops.render.render(write_still=True)

MAT=material(NAME)
objects=[]
keys=('gate_danan','gate_xicun','gate_baicheng')
for L in range(3):
    M=Mesh()
    WIN=Mesh()
    for g,fn in zip(keys,(danan,xicun,baicheng)):
        frame(GATES[g])
        M.index.clear()
        WIN.index.clear()
        fn()
    ob=M.finish('' if not L else f'_LOD{L}')
    objects.append(ob)
    if L==0: win=WIN.finish('_Win')
objects.append(win)
assert len(objects[1].data.polygons)<len(objects[0].data.polygons)*.48
assert len(objects[2].data.polygons)<300
for ob in objects: export(ob)
for ob in objects[1:3]: ob.hide_render=ob.hide_viewport=True
settings={'sharedAssets':{f'{NAME}_LOD{i}_{t}.png':f'{NAME}_{t}.png' for i in [1,2]
                           for t in ('BaseColor','Normal','MaskMap','ControlMask','Emissive')}}
(OUT/'settings.json').write_text(json.dumps(settings,indent=2),encoding='utf8')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=objects[0]
objects[0].select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(DIR/(NAME+'_Master.blend')))
# QA context is loaded read-only after export and never written to the master file.
with bpy.data.libraries.load(str(BASE),link=False) as (src,dst):
    dst.objects=['XMUCampusBase']
base=dst.objects[0]
SC.collection.objects.link(base)
audit(base)
render()
