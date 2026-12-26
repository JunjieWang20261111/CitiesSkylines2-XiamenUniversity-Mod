"""Rebuild the Nanputuo extension and the colocated pagoda, pool and wing subasset.
Run generate_p7_u6_nanputuo_textures.py first. Blender -b -P this_script (optional -- --no-qa).
"""
import bpy, sys, json, math
from math import cos,sin,pi,radians,ceil,hypot
from mathutils import Vector, geometry
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MOD=ROOT/'02_Blender_Models/P7_U6_Nanputuo'
QA=MOD/'previews'
QA.mkdir(exist_ok=True,parents=True)
BP=json.loads((ROOT/'01_Reference_Design/Campus_Master_Map/CS2_Campus_Blueprint_v4.json').read_text(encoding='utf8'))
ITEMS={int(b['id'].split('-')[1]):b for b in BP['items'] if b['pack']=='U6_Nanputuo'}
assert len(ITEMS)==11
UV=json.loads((ROOT/'03_Texture_Sources/P7_U6_Nanputuo/regions.json').read_text())
M,T='XMUNanputuoTemple','XMUNanputuoPagodas'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1
stats={}
locations={}
def place(key=None):
    global cx,cy,c,s
    if not key:
        cx=cy=s=0
        c=1
        return
    it=ITEMS[key]
    a=-it['rot_y_deg']
    if a>60: a-=90 # short front instead of the long survey axis
    cx,cy=it['cs2_x'],-it['cs2_z']
    c,s=cos(radians(a)),sin(radians(a))
    locations[key]=[cx,cy,a]
def world(p):
    x,y,z=p
    return (cx+x*c-y*s,cy+x*s+y*c,z)
quad=[(0,0),(1,0),(1,1),(0,1)]
class Surface:
    def __init__(self):
        self.posts=set()
        self.idx={}
        self.v=[]
        self.f=[]
        self.uv=[]
    def face(self,ps,k,uv=None):
        if uv is None:
            uv=quad[:len(ps)]
        assert len(ps)==len(uv)
        indices=[]
        for p in ps:
            t=tuple(round(v,5) for v in world(p))
            if t not in self.idx:
                self.idx[t]=len(self.v)
                self.v.append(t)
            indices.append(self.idx[t])
        assert len(set(indices))==len(indices),(ps,indices)
        self.f.append(indices)
        x,y,u,v=UV[k] if k else (0,0,1,1)
        self.uv.extend((x+i*(u-x),y+j*(v-y)) for i,j in uv)
    def obj(self,name,mat=None):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        me.update()
        assert not me.validate(verbose=True),name
        layer=me.uv_layers.new(name='UVMap')
        layer.uv.foreach_set('vector',[v for p in self.uv for v in p])
        o=bpy.data.objects.new(name,me)
        scene.collection.objects.link(o)
        if mat: me.materials.append(mat)
        assert len(me.materials)==int(bool(mat))
        low=sum(abs(p.normal.z)>.7 and min(me.vertices[j].co.z for j in p.vertices)<.1 for p in me.polygons)
        down=sum(p.normal.z<-.7 for p in me.polygons)
        bad=sum(p.area<1e-7 for p in me.polygons)
        split=len({(i,tuple(round(v,4) for v in p.normal),tuple(round(v,6) for v in layer.uv[l].vector))
                   for p in me.polygons for i,l in zip(p.vertices,p.loop_indices)})
        bounds=[(min(q),max(q)) for q in zip(*self.v)]
        line=min(y-(254-30*(x+314)/182) for x,y,z in self.v)
        stats[name]=dict(vertices=len(self.v),faces=len(self.f),triangles=len(me.loop_triangles),
                         split_est=split,materials=len(me.materials),bounds=bounds,low_horiz=low,
                         down_horiz=down,degenerate=bad,south_margin=round(line,4))
        print(name,stats[name],flush=True)
        assert bounds[0][0]>=-314 and bounds[0][1]<=-132 and bounds[1][1]<=368 and line>=0
        assert bounds[2][0]>=0 and (not mat or bounds[2][0]==0)
        assert not (low or down or bad),[(p.index,tuple(p.center),p.normal.z) for p in me.polygons if p.normal.z<-.7 or p.area<1e-7][:3]
        assert len(self.v)<38000 and split<50000
        return o

def pairs(q):
    return zip(q,q[1:]+q[:1])
def rect(x,y,w,d):
    return [(x+u*w/2,y+v*d/2) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def circle(x,y,r,n=8):
    return [(x+r*sin((2*i-1)*pi/n),y-r*cos((2*i-1)*pi/n)) for i in range(n)]
def ring(q,z):
    return [(*p,z) for p in q]
def wrap(a,b,k):
    for (p,q),(r,t) in zip(pairs(a),pairs(b)):
        A.face([p,q,t,r],k)
def cap(q,z,k,pool=False):
    mesh=W if pool else A
    if len(q)==4:
        mesh.face(ring(q,z),k)
        return
    xmin,ymin=map(min,zip(*q))
    xmax,ymax=map(max,zip(*q))
    vs=ring(q,z)
    for ids in geometry.tessellate_polygon([[Vector(p) for p in vs]]):
        tri=[vs[i] for i in ids]
        if (Vector(tri[1])-Vector(tri[0])).cross(Vector(tri[2])-Vector(tri[0])).z<0:
            tri.reverse()
        mesh.face(tri,k,[((x-xmin)/(xmax-xmin),(y-ymin)/(ymax-ymin)) for x,y,_ in tri])
def solid(q,z,t,k,top=True):
    wrap(ring(q,z),ring(q,t),k)
    if top: cap(q,t,k)
def box(x,y,w,d,z,t,k,top=True):
    solid(rect(x,y,w,d),z,t,k,top)
def drum(x,y,profile,n=8,top=True):
    last=None
    for z,r,k in profile:
        cur=ring(circle(x,y,r,n),z)
        if last: wrap(last,cur,k)
        last=cur
    if top: cap(circle(x,y,r,n),z,k)
def panel(a,b,z,h,k,w=False):
    (WIN if w else A).face([(*a,z),(*b,z),(*b,z+h),(*a,z+h)],k)
def front(x,y,z,w,h,k):
    panel((x-w/2,y),(x+w/2,y),z,h,k)
def sign(y,z,w,h,k):
    box(0,y,w,.24,z,z+h,'deep')
    front(0,y-.125,z,w,h,k)
def beam(a,b,r,z,t,k):
    x,y=a
    u,v=b
    l=hypot(u-x,v-y)
    dx,dy=-(v-y)*r/l,(u-x)*r/l
    solid([(x-dx,y-dy),(u-dx,v-dy),(u+dx,v+dy),(x+dx,y+dy)],z,t,k)
def railing(a,b,z,stone=True):
    x,y=a
    u,v=b
    n=ceil(hypot(u-x,v-y)/1.25)
    col='carved' if stone else 'beam'
    beam(a,b,.09,z+.73,z+.89,col)
    beam(a,b,.08,z,z+.15,col)
    for i in range(n+1):
        f=i/n
        xx,yy=x+f*(u-x),y+f*(v-y)
        m=.115 if i%3 else .19
        tag=tuple(round(v,4) for v in world((xx,yy,z)))
        if tag in A.posts: continue
        A.posts.add(tag)
        box(xx,yy,m,m,z,z+(.73 if i%3 else 1.01),col)
def stairs(x,y,w,h,d,n):
    for i in range(n):
        box(x,y-d+(i+.5)*d/n,w,d/n,0,.245+(h-.245)*(i+1)/n,'carved')
    if L==0:
        for a in (-1,1):
            xx=x+a*(w/2+.11)
            aa,bb=ring(rect(xx,y-d/2,.23,d),0),ring(rect(xx,y-d/2,.23,d),h+.15)
            bb[:2]=[(u,v,.22) for u,v,_ in bb[:2]]
            wrap(aa,bb,'stone')
            A.face(bb,'carved')

# Swept roofs. The corner curve is evaluated independently from the ridge curve.
def eaves(x,y,w,d,z,rise,k,octagon=False,hip=.54,finial=True,detail=True):
    if octagon:
        outline=circle(0,0,w/2)
        peak=[(u*hip,v*hip) for u,v in outline]
    else:
        outline=rect(0,0,w,d)
        peak=rect(0,0,w*hip,max(.24,d*.065))
    cuts=([0,.13,.32,.5,.68,.87,1] if not octagon else [0,.22,.5,.78,1]) if L==0 else [0,.5,1]
    if L==2: cuts=[0,1]
    levels=[0,.36,.7,1] if L==0 else ([0,.55,1] if L==1 else [0,1])
    flare=min(w*.085,rise*.53,1.65)*(1 if L<2 else .3)
    for i,((p,q),(r,t)) in enumerate(zip(pairs(outline),pairs(peak))):
        def point(u,v):
            a,b=[(p[j]*(1-u)+q[j]*u)*(1-v)+(r[j]*(1-u)+t[j]*u)*v for j in (0,1)]
            lift=(abs(u*2-1)**3)*(1-v)**2+(abs(a)/(w*hip/2))**4*v**5*(.65 if not octagon else 0)
            return (x+a,y+b,z+rise*(.54*v+.46*v*v)+flare*lift)
        def inset(a,ext,h):
            u,v,t=a
            return (x+(u-x)*(1+ext),y+(v-y)*(1+ext),t+h)
        for j,(u,v) in enumerate(zip(cuts,cuts[1:])):
            m,n=point(u,0),point(v,0)
            for lo,hi in zip(levels,levels[1:]):
                A.face([point(u,lo),point(v,lo),point(v,hi),point(u,hi)],k,
                       [(u,lo),(v,lo),(v,hi),(u,hi)])
            if L<2:
                A.face([inset(m,0,-.32),inset(n,0,-.32),n,m],'beam')
                if L==0:
                    A.face([inset(m,.003,-.19),inset(n,.003,-.19),inset(n,.003,.015),inset(m,.003,.015)],'trim')
                    # Filled curved soffit, terminating in the structural beam band.
                    A.face([inset(m,-.024,-.32-min(max(w,d)*.027,.61)),inset(n,-.024,-.32-min(max(w,d)*.027,.61)),
                            inset(n,0,-.32),inset(m,0,-.32)],'deep')
                if L==0:
                    a,b=point(u,1),point(v,1)
                    A.face([a,b,inset(b,0,.29),inset(a,0,.29)],'trim')
                    A.face([inset(a,0,.29),inset(b,0,.29),(x+(b[0]-x)*.96,y+(b[1]-y)*.01,b[2]+.32),
                            (x+(a[0]-x)*.96,y+(a[1]-y)*.01,a[2]+.32)],'gold')
        if L==0:
            # Bright ceramic hip over the tile seam, upturned swallow-tail tip.
            for lo,hi in zip(levels,levels[1:]):
                a,b=point(0,lo),point(0,hi)
                aa,bb=point(.025,lo),point(.025,hi)
                A.face([inset(a,0,.16),inset(aa,0,.035),inset(bb,0,.035),inset(b,0,.16)],'coral')
                a,b=point(1,lo),point(1,hi)
                aa,bb=point(.975,lo),point(.975,hi)
                A.face([inset(aa,0,.035),inset(a,0,.16),inset(b,0,.16),inset(bb,0,.035)],'carved')
            u,v,h=point(0,0)
            e=(u-x)/(w/2)
            f=(v-y)/(d/2)
            wrap(ring(rect(u,v,.28,.28),h-.1),ring(rect(u+.35*e,v+.35*f,.065,.065),h+.87),'trim')
            if detail:
                dragon(u,v,h,e,f)
    if not octagon:
        # Close curved ridge at the sampled heights, including the end faces.
        for u,v in zip(cuts,cuts[1:]):
            def rp(t,side):
                return (x+(t-.5)*w*hip,y+side*max(.24,d*.065)/2,z+rise+flare*abs(t*2-1)**4*.65+(.30 if L==0 else 0))
            A.face([rp(u,-1),rp(v,-1),rp(v,1),rp(u,1)],'coral')
        if L==0 and detail:
            for direction in (-1,1):
                u=x+direction*w*hip/2
                h=z+rise+flare*.65
                dragon(u,y,h,-direction,0,1.35)
                wrap(ring(rect(u,y,.38,.32),h),ring(rect(u+direction*.58,y,.07,.09),h+1.38),'gold')
    else:
        cap([(x+u,y+v) for u,v in peak],z+rise+(.29 if L==0 else 0),'coral')
    if finial and L<2:
        h=z+rise
        drum(x,y,[(h,.32,None),(h+.65,.29,'carved'),(h+.96,.42,'gold'),(h+1.36,.22,'gold'),
                  (h+1.88,.045,'gold')],6)
def dragon(x,y,z,e,f,scale=1):
    # Pair of curling porcelain silhouettes. Vertical faces keep the terminals legible.
    path=[(-.03,0),(-.24,.48),(-.58,.66),(-.72,.91),(-.57,1.13),(-.29,1.14),(-.18,.99),(-.31,.88)]
    def pt(a,b,t):
        return (x+scale*(a*e-t*f),y+scale*(a*f+t*e),z+scale*b)
    for j,((a,b),(u,v)) in enumerate(zip(path,path[1:])):
        l=hypot(u-a,v-b)
        dx,dy=(v-b)*.085/l,(a-u)*.085/l
        for side,k in [(-1,'celadon'),(1,'trim')]:
            pts=[pt(a+dx,b+dy,.05*side),pt(u+dx,v+dy,.05*side),pt(u-dx,v-dy,.05*side),pt(a-dx,b-dy,.05*side)]
            A.face(pts if side<0 else pts[::-1],k)
        if j in (2,5):
            A.face([pt(a,b,0),pt(u,v,0),pt(a-.16,b+.28,0)],'gold')


def light(x,y,z,r=.45):
    if L: return
    drum(x,y,[(z-2.8*r,.035,None),(z-2.22*r,.05,'gold'),(z-1.72*r,r*.44,'gold'),(z-r,r,'column'),
              (z-r*.45,r,'column'),(z-.16*r,r*.5,'column'),(z,.17,'gold')],8,False)
def pillar(x,y,z,t,col):
    if L:
        box(x,y,.48,.48,z,t,col)
    else:
        drum(x,y,[(z,.41,None),(z+.32,.41,'carved'),(z+.48,.29,'stone'),
                  (t-.55,.29,col),(t-.31,.4,'gold'),(t,.44,'deep')],8,False)
        for w,v,k in [(1.13,.38,'beam'),(.72,.58,'fret')]:
            box(x,y,w,w,t-v,t-v+.23,k,False)
def bays(q,z,h,n,doors=False):
    for i,(a,b) in enumerate(pairs(q)):
        ux,uy=b[0]-a[0],b[1]-a[1]
        length=hypot(ux,uy)
        dx,dy=uy/length,-ux/length
        count=n if i%2==0 else max(1,round(length/3.1))
        for j in range(count):
            door=doors and i==0 and abs(j+.5-count*.5)<1.2
            def pt(f,off):
                return (a[0]+(j+f)*ux/count+dx*off,a[1]+(j+f)*uy/count+dy*off)
            bottom=z+(.025 if door else h*.19)
            top=z+.84*h
            panel(pt(.10,.035),pt(.90,.035),bottom,top-bottom,'door' if door else 'window')
            if L==0:
                if not door:
                    panel(pt(.14,.051),pt(.86,.051),bottom+.12,top-bottom-.24,None,True)
                    if i%2==0:
                        panel(pt(.48,.065),pt(.52,.065),bottom,top-bottom,'beam')
                        panel(pt(.12,.066),pt(.88,.066),top-.52,.085,'beam')
                if i%2==0:
                    for f in (.09,.91):
                        panel(pt(f-.024,.078),pt(f+.024,.078),bottom,top-bottom,'gold')
                    beam(pt(.06,.06),pt(.94,.06),.12,top,top+.16,'deep')
def arched_wall(w,d,z,t):
    # Three true arch openings in the front wall, central red studded gate.
    y=-d/2
    r=w*.101
    height=z+2.53
    box(0,.84,w,d-1.68,z,t,'stone')
    for i in range(3):
        x=(i-1)*w*.327
        if i==1:
            front(0,y+.26,z,2*r+.2,4.1,'door')
        else:
            front(x,y+1.65,z,2*r+.2,4.1,'window')
        for j in range(10):
            angles=[pi*v/10 for v in (j,j+1)]
            a,b=[(x+r*cos(u),y,height+r*sin(u)) for u in angles]
            A.face([b,a,(a[0],y,t),(b[0],y,t)],'stone')
            A.face([a,b,(b[0],y+.23,b[2]-.31),(a[0],y+.23,a[2]-.31)],'ivory')
            p,q=[(x+(r+.15)*cos(u),y-.025,height+(r+.15)*sin(u)) for u in angles]
            A.face([(a[0],y-.025,a[2]),p,q,(b[0],y-.025,b[2])],'carved')
    for i in range(4):
        u=-w/2 if i==0 else (i-2)*w*.327+r
        v=w/2 if i==3 else (i-1)*w*.327-r
        box((u+v)/2,y+.84,v-u,1.68,z,t,'stone')
    bays(rect(0,.84,w,d-1.68),z,t-z,3)
def hall(key,w,d,base,h,name,n,roof,upper,wall='beam'):
    place(key)
    script=name in ('ft','st')
    porch=-d*.39
    # Granite podium with a stair inset inside the survey reservation.
    box(0,.38,w*.9,d*.83,0,base,'stone')
    if L<2:
        box(0,.38,w*.92,d*.85,base-.17,base+.04,'carved')
        stairs(0,.38-d*.425,w*.25,base+.04,2.1,9 if L==0 else 3)
    body=rect(0,.29,w*.72,d*.56)
    if name=='npt' and L==0:
        arched_wall(w*.72,d*.56,base,h-.45)
    else:
        solid(body,base,h,wall,False)
        if L<2: bays(body,base,h-base,n,True)
    if L<2:
        if name=='npt': n=3
        for i in range(n+1):
            x=(i/n-.5)*w*(.7 if name=='npt' else .79)
            for y in (porch,d*.38):
                pillar(x,y,base,h-.39,'carved' if name!='ct' else 'column')
            if i<n and i!=n//2:
                light(x+(.35 if name=='npt' else .395)*w/n,porch-.08,h-.54,.49 if n==5 or name=='npt' else .36)
        for x in [-w*.395,w*.395]:
            for y in (-d*.15,d*.15): pillar(x,y,base,h-.39,'carved')
        if L==0 and name!='npt':
            for a in (-1,1):
                railing((a*w*.135,porch),(a*w*.396,porch),base+.04)
            for a in (-1,1):
                railing((a*w*.404,porch),(a*w*.404,d*.375),base+.04)
        sign(porch-.48,h-2.39,min(4.25,w*.79/n-.25),1.15,name)
        for u in (-.85,.85):
            box(u,porch-.43,.105,.1,h-1.26,h-.48,'gold',False)
    box(0,0,w*.89,d*.89,h-.6,h+.21,'deep')
    if not L:
        box(0,0,w*.897,d*.897,h-.53,h-.24,'fret',False)
    rise=d*.163
    eaves(0,0,w,d,h,rise,roof,hip=.53,finial=False,detail=not script)
    # Upper storey intersects the lower hips below the ridge.
    zh=h+rise+2.06
    w2,d2=w*upper,d*.68
    q=rect(0,0,w2*.81,d2*.82)
    solid(q,h+.4,zh,'deep' if not script else 'beam')
    if L<2:
        bays(q,h+rise*.58,zh-h-rise*.58,5)
        for i in range(6):
            x=w2*.165*(i-2.5)
            box(x,-d2*.425,.23,.28,h+rise*.59,zh,'column')
            if i in (0,1,4,5): light(x,-d2*.451,zh-.24,.32)
        box(0,-d2*.443,w2*.86,d2*.067,zh-.47,zh-.12,'deep')
        if name=='npt': sign(-d2*.48,zh-1.87,3.96,1.42,'tw')
        if script and not L:
            box(0,0,w2*.91,d2*.92,h+rise*.66,h+rise*.79,'carved')
            railing((-w2*.45,-d2*.455),(w2*.45,-d2*.455),h+rise*.79,False)
    eaves(0,0,w2,d2,zh,d2*.37,'smoke' if name=='dx' else roof,hip=.62,detail=not script)
def mercy():
    place(164548749)
    solid(circle(0,0,7.62),0,2.16,'stone')
    if L<2:
        stairs(0,-7,4.5,2.16,3.4,12 if not L else 3)
        for i,(u,v) in enumerate(pairs(circle(0,0,7.38))):
            if i and not L: railing(u,v,2.16)
        for x,y in circle(0,0,6.4):
            pillar(x,y,2.16,7.67,'carved')
        sign(-6.48,5.68,3.87,1.23,'db')
        for u in (-1.5,1.5): box(u,-6.45,.14,.16,6.84,7.73,'gold',False)
        for x,y in circle(0,0,5.35):
            light(x,y,6.44)
            if not L: box(x,y,.069,.069,6.36,7.66,'gold',False)
    for i,(r,z,h,k) in enumerate([(8,8.2,2.35,'jade'),(6.42,12.3,2.44,'smoke'),(5.75,16.18,2.86,'jade')]):
        q=circle(0,0,4.3 if not i else r*.76)
        b=(2.16,8.36,12.55)[i]
        solid(q,b,z,'beam' if i==0 else 'fret')
        if L<2:
            if not i:
                for a,v in pairs(q):
                    panel((a[0]*1.01,a[1]*1.01),(v[0]*1.01,v[1]*1.01),2.22,4,'door')
            elif L==0:
                for x,y in q: pillar(x,y,b,z-.2,'column')
            solid(circle(0,0,r*.87),z-.65,z+.07,'deep')
            solid(circle(0,0,r*.89),z-.52,z-.25,'trim',False)
        eaves(0,0,r*2,r*2,z,h,k,True,.47 if i<2 else .13,False)
    drum(0,0,[(19,.44,None),(21.68,.11,'gold')])
    if not L:
        for i in range(7):
            a=19.25+.31*i
            drum(0,0,[(a,.66-i*.049,None),(a+.22,.34-i*.02,'celadon')],8,False)

def pagoda(key):
    place(key)
    solid(rect(0,0,11,9),0,1.02,'stone')
    if L<2:
        stairs(0,-4.5,4.2,1.02,1.95,6 if L==0 else 3)
        if not L:
            for a in (-1,1):
                railing((a*2.28,-4.41),(a*5.38,-4.41),1.02)
                railing((a*5.38,-4.41),(a*5.38,4.41),1.02)
    drum(0,0,[(1,2.72,None),(4,2.72,'stone'),(4.31,2.93,'carved'),(4.78,2.93,'stone'),
              (5,2.72,'carved'),(9.82,2.72,'carved'),(10.2,3.05,'stone')],8,False)
    if L<2:
        for u,v in pairs(circle(0,0,2.74)):
            panel(u,v,5.25,3.35,'niche')
        front(0,-2.56,8.59,2.04,.85,'ws')
    for i in range(11):
        h=10.2+1.23*i
        r=2.61-.097*i
        if L==2:
            if i==0: drum(0,0,[(h,3.2,None),(23.73,1.98,'stone')])
            break
        profile=[(h,r,None),(h+.15,r,'stone'),(h+.64,r+.44,'carved'),(h+1.03,r+.83,'stone'),
                 (h+1.10,r+.84,'carved'),(h+1.23,r-.097,'stone')]
        drum(0,0,profile,8,False)
        if not L:
            for x,y in circle(0,0,r+.055):
                box(x,y,.25,.25,h-.12,h+.76,'stone',False)
    drum(0,0,[(23.73,1.45,None),(26.7,.24,'stone'),(27.2,.12,'carved')])
    if not L:
        for i in range(6):
            z=23.88+i*.41
            r=1.55-i*.18
            drum(0,0,[(z,r,None),(z+.18,r-.08,'carved')],8,False)
def wing():
    place(164548742)
    box(0,0,45.65,12.8,0,.66,'stone')
    for j in range(2):
        h=.66+j*4.28
        for x,w in ([(-11.81,18.7),(11.81,18.7)] if not j else [(0,42.32)]):
            q=rect(x,0,w,9.75)
            solid(q,h,h+4.28,'ivory')
            if L<2: bays(q,h,4.28,7 if not j else 15)
        if L<2:
            for side in (-1,1):
                for i in range(-4,5):
                    x=i*5.29+(2.4 if i==0 else 0)
                    box(x,side*5.72,.37,.49,h,h+4.28,'stone')
                box(-2.4,side*5.72,.37,.49,h,h+4.28,'stone')
                box(0,side*5.5,43.1,1.3,h+3.96,h+4.28,'fret')
        if not j:
            box(0,0,43,12.33,4.61,4.94,'stone')
            if not L:
                stairs(0,-6.4,4.5,.66,1.32,4)
                for a in (-1,1): railing((-21,a*6),(21,a*6),4.94)
    eaves(0,0,47.4,14.5,9.2,3.1,'celadon',hip=.78,detail=False)
    eaves(0,-1.69,10,11.55,10,3.42,'smoke',hip=.52,detail=False)
def pavilion():
    place(1520559242)
    solid(circle(0,0,3.27),0,.52,'carved')
    for x,y in circle(0,0,2.43,6):
        if L==0: pillar(x,y,.52,3.89,'carved')
        else: box(x,y,.32,.32,.52,4,'stone')
    solid(circle(0,0,2.96),3.81,4.27,'fret')
    eaves(0,0,6.65,6.65,4.17,2.18,'red',True,.15,detail=False)


def offset(q,dist):
    result=[]
    for i,p in enumerate(q):
        a=Vector(p)-Vector(q[i-1])
        b=Vector(q[(i+1)%len(q)])-Vector(p)
        a.normalize()
        b.normalize()
        t=(a+b)/(1+a.dot(b))
        result.append((p[0]+dist*t.y,p[1]-dist*t.x))
    return result
def pool():
    place()
    it=ITEMS[164548741]
    locations[164548741]=[it['cs2_x'],-it['cs2_z'],-it['rot_y_deg']]
    # Clip against the stricter linear interpretation of HANDOFF section 3.
    # Work from the OUTER path edge, inset coping and water so no curb leaks south.
    src=[(x,-y) for x,y in reversed(it['poly_cs2'])]
    def clearance(p):
        return p[1]-(254.55-30*(p[0]+314)/182)
    outside=[]
    for p,q in pairs(src):
        a,b=clearance(p),clearance(q)
        if a>=0: outside.append(p)
        if (a>=0)!=(b>=0):
            outside.append(tuple(u+(v-u)*a/(a-b) for u,v in zip(p,q)))
    # Remove very short survey facets before generating parallel mitered strips.
    while min(math.dist(a,b) for a,b in pairs(outside))<2.65:
        j=min(range(len(outside)),key=lambda i:math.dist(outside[i],outside[i-1]))
        outside[j-1]=tuple((a+b)/2 for a,b in zip(outside[j-1],outside[j]))
        outside.pop(j)
    bank=offset(outside,-1.94)
    inner=offset(outside,-2.58)
    liquid=offset(outside,-2.36)
    for q in (outside,bank,inner,liquid):
        assert sum(a*d-b*c for (a,b),(c,d) in pairs(q))>0
        for i,(a,b) in enumerate(pairs(q)):
            for j,(r,t) in enumerate(pairs(q)):
                if len({a,b,r,t})==4:
                    assert geometry.intersect_line_line_2d(Vector(a),Vector(b),Vector(r),Vector(t)) is None,(i,j)
    # Native CS2 PBR specular Fangsheng Pond water on main mesh across LOD0/1/2 (no unsupported _Wtr.fbx!)
    cap(liquid,.30,'slate',False)
    wrap(ring(outside,0),ring(outside,.245),'stone')
    wrap(ring(outside,.245),ring(bank,.245),'paving')
    wrap(ring(bank,0),ring(bank,.46),'stone')
    wrap(ring(bank,.46),ring(inner,.46),'carved')
    wrap(ring(inner,.46),ring(inner,0),'stone')
    if not L:
        for a,b in pairs(offset(outside,-2.19)):
            railing(a,b,.46)
def court():
    place()
    # A single stone terrace under the axial halls. The open garden is native terrain.
    qs=[[(-252,284),(-184,267.9),(-168,271),(-167,287),(-180,307),(-171,313),(-161,347),
         (-177,357),(-196,344),(-213,307),(-252,304)],
        [(-307,334),(-262,318),(-252,322),(-263,348),(-300,355)],
        [(-261,348.3),(-217,335),(-207,352),(-244,362)],
        [(-168,303),(-144,295),(-134,319),(-161,328)]]
    for q in qs:
        wrap(ring(q,0),ring(q,.22),'stone')
        # Tessellated polygon with consistent UV coordinates.
        cap(q,.22,'paving')
    # Independent raised passages connect the entry kiosk, pool walk and terraces.
    solid([(-276,274),(-272,273),(-268,283),(-250,289),(-250,293),(-271.5,286.8)],0,.245,'paving')
    for a,b,width in [
                      ((-263,326),(-247,300),2.5),((-260,339),(-249,350),2.0),
                      ((-213,344),(-192,336),2.1),((-184,313),(-161,306),2.0)]:
        beam(a,b,width,0,.245,'paving')
    for a,b in [((-271,273),(-267.5,268)),((-232,283),(-235,260.8)),((-197,276),(-196,263.2))]:
        beam(a,b,1.47,0,.22,'paving')
    if L<2:
        for p,q in [((-264,326),(-249,303)),((-212,344),(-195,337)),((-268,286),(-254,290))]:
            ux,uy=q[0]-p[0],q[1]-p[1]
            n=ceil(hypot(ux,uy)/3.7)
            vx,vy=-uy/hypot(ux,uy),ux/hypot(ux,uy)
            for side in (-1,1):
                for i in range(n+1):
                    x,y=p[0]+ux*i/n+1.55*vx*side,p[1]+uy*i/n+1.55*vy*side
                    box(x,y,.29,.29,0,3.6,'column')
                    if not L: box(x,y,.51,.51,3,3.35,'fret')
                a=(p[0]+1.84*vx*side,p[1]+1.84*vy*side,3.46)
                b=(q[0]+1.84*vx*side,q[1]+1.84*vy*side,3.46)
                face=[a,b,(*q,4.51),(*p,4.51)]
                A.face(face if side==-1 else face[::-1],'celadon')
                beam(a[:2],b[:2],.09,3.23,3.47,'beam')
            beam(p,q,.093,4.43,4.63,'carved')
            for a,side in [(p,1),(q,-1)]:
                edge=[(a[0]-vx*1.84,a[1]-vy*1.84,3.46),(a[0]+vx*1.84,a[1]+vy*1.84,3.46),(*a,4.51)]
                A.face(edge[::-1] if side==1 else edge,'beam')
    if not L:
        for x,y in [(-232,292),(-218,288),(-193,282.5),(-185,289)]:
            solid(circle(x,y,1.07),.22,.83,'stone')
            drum(x,y,[(.83,.71,None),(1.42,.4,'deep'),(1.91,.8,'gold'),(2.18,1.01,'deep')])
def build(which,lod):
    global A,WIN,W,L
    A,WIN,W=Surface(),Surface(),Surface()
    L=lod
    if which==M:
        hall(164548745,19.8,13.6,.92,6.45,'npt',5,'jade',.69,'stone')
        hall(164548747,20.6,19.6,1.44,7.62,'dx',5,'jade',.79,'deep')
        mercy()
        hall(164548743,15.5,13.7,1.9,7.25,'st',3,'smoke',.80)
        hall(164548744,14.35,12.9,1.9,7.25,'ft',3,'smoke',.80)
    else:
        pagoda(1520559235)
        pagoda(1520559236)
        wing()
        hall(1593601205,26.6,20.5,2.55,8.25,'ct',5,'red',.76,'brick')
        pavilion()
        pool()
        court()
    return A,WIN,W
def shader(name,color=None):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.use_backface_culling=True
    tree=mat.node_tree
    nodes,link=tree.nodes,tree.links.new
    b=nodes.get('Principled BSDF')
    b.inputs['Coat Roughness'].default_value=.45
    if color:
        b.inputs['Base Color'].default_value=(*color,1)
        b.inputs['Roughness'].default_value=.21
    else:
        for i,key in enumerate(['BaseColor','Normal','MaskMap']):
            im=nodes.new('ShaderNodeTexImage')
            im.image=bpy.data.images.load(str(ROOT/'04_ProjectFiles'/name/f'{name}_{key}.png'))
            im.location=(-920,360-365*i)
            if i: im.image.colorspace_settings.name='Non-Color'
            if i==0: link(im.outputs[0],b.inputs['Base Color'])
            if i==1:
                normal=nodes.new('ShaderNodeNormalMap')
                normal.location=(-535,-105)
                normal.inputs['Strength'].default_value=.62
                link(im.outputs[0],normal.inputs['Color'])
                link(normal.outputs[0],b.inputs['Normal'])
            if i==2:
                im.image.alpha_mode='CHANNEL_PACKED'
                inv=nodes.new('ShaderNodeMath')
                inv.location=(-510,-360)
                inv.operation='SUBTRACT'
                inv.inputs[0].default_value=1
                link(im.outputs[1],inv.inputs[1])
                link(inv.outputs[0],b.inputs['Roughness'])
                split=nodes.new('ShaderNodeSeparateColor')
                split.location=(-490,-570)
                link(im.outputs[0],split.inputs[0])
                link(split.outputs[0],b.inputs['Metallic'])
                link(split.outputs[1],b.inputs['Coat Weight'])
    g=nodes.new('ShaderNodeNewGeometry')
    g.location=(180,560)
    transparent=nodes.new('ShaderNodeBsdfTransparent')
    transparent.location=(200,-80)
    mix=nodes.new('ShaderNodeMixShader')
    mix.location=(480,100)
    out=nodes.get('Material Output')
    out.location=(710,100)
    link(g.outputs['Backfacing'],mix.inputs[0])
    link(b.outputs[0],mix.inputs[1])
    link(transparent.outputs[0],mix.inputs[2])
    link(mix.outputs[0],out.inputs['Surface'])
    return mat
def export(obj,filepath):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    result=bpy.ops.export_scene.fbx(
        filepath=str(filepath), use_selection=True, object_types={"MESH"},
        global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
        add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
    assert 'FINISHED' in result
objects=[]
for name in [M,T]:
    mat=shader(name)
    for lod,suffix in enumerate(['','_LOD1','_LOD2']):
        main,win,water=build(name,lod)
        objects.append(main.obj(name+suffix,mat))
        if not lod:
            objects.append(win.obj(name+'_Win'))
            if water.v: objects.append(water.obj(name+'_Wtr'))
    assert stats[name+'_LOD1']['faces']<stats[name]['faces']*.48
    assert stats[name+'_LOD2']['triangles']<1500
assert set(locations)==set(ITEMS)
stale_wtr=ROOT/'04_ProjectFiles'/T/(T+'_Wtr.fbx')
if stale_wtr.exists():
    stale_wtr.unlink()
for obj in objects:
    export(obj,ROOT/'04_ProjectFiles'/obj.name.split('_')[0]/(obj.name+'.fbx'))
for obj in objects:
    if '_LOD' in obj.name:
        obj.hide_set(True)
        obj.hide_render=True
bpy.ops.object.select_all(action='DESELECT')
(MOD/'metrics.json').write_text(json.dumps(dict(geometry=stats,anchors=locations),indent=2),encoding='utf8')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(MOD/(M+'_Master.blend')),relative_remap=True)
if '--no-qa' in sys.argv: sys.exit(0)


# Preview-only proxies are created after both export and .blend save.
for obj in objects:
    if obj.name.endswith('_Win'):
        obj.data.materials.append(shader(obj.name,(.063,.10,.108)))
    if obj.name.endswith('_Wtr'):
        obj.data.materials.append(shader(obj.name,(.031,.162,.141)))
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.transparent_max_bounces=16
try:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.get_devices()
    if any(d.type=='OPTIX' for d in prefs.devices):
        for dev in prefs.devices: dev.use=dev.type=='OPTIX'
        scene.cycles.device='GPU'
        scene.cycles.denoiser='OPTIX'
except RuntimeError:
    pass
scene.world=bpy.data.worlds.new('Daylight')
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.72,.84,1,1)
bg.inputs[1].default_value=.72
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.object.light_add(type='SUN',location=(0,0,100))
sun=bpy.context.object
sun.data.energy=3.35
sun.data.angle=.125
sun.rotation_euler=Vector((.4,.65,-.81)).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=1600,location=(0,0,-.01))
ground=shader('Terrain',(.115,.188,.089))
ground.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.92
bpy.context.object.data.materials.append(ground)
bpy.ops.object.camera_add()
cam=scene.camera=bpy.context.object
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
def shot(title,focus,direction,width,aspect=1.6):
    if '--only' in sys.argv and title[:2] not in sys.argv: return
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    cam.location=Vector(focus)+Vector(direction).normalized()*280
    cam.rotation_euler=(-Vector(direction)).to_track_quat('-Z','Y').to_euler() if direction[1] else (0,0,0)
    cam.data.clip_start=280-{'06':12.9,'07':9.65,'10':16,'12':26}.get(title[:2],200)
    scene.render.resolution_x=1536
    scene.render.resolution_y=int(1536/aspect)
    scene.render.filepath=str(QA/(title+'.png'))
    bpy.ops.render.render(write_still=True)
shot('01_South',(-220,300,6),(-.26,-1,.41),212)
shot('02_Axial',(-220,299,5),(.62,-1,1.03),204,1.36)
shot('03_North',(-217,306,7),(.21,1,.54),210)
shot('04_Plan',(-220,300,0),(0,0,1),194,1.29)
shot('05_Tianwang',(-197.2,305.6,6.6),(-.315,-1,.05),35)
shot('06_Daxiong',(-185.6,328.3,9.7),(-.31,-1,.076),35)
shot('07_Dabei',(-172.2,346.5,11),(-.29,-1,.15),27,1.08)
shot('08_Pagoda',(-245,292,12),(-.16,-1,.57),37,1.01)
shot('09_Pond',(-227.2,254,0),(.08,-1,.92),110)
shot('10_Scripture',(-236.5,353,8.7),(-.32,-1,.18),56,2.41)
shot('11_Monastery',(-280.8,339.5,6),(-.38,-1,.17),56)
shot('12_Meditation',(-152.3,313.1,9.9),(-.22,-1,.123),42,1.68)

