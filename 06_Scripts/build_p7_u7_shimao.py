"""Free-placement U7. Run Blender -b -t 4 -P this file after generating textures."""
from pathlib import Path
from math import sin, cos, sqrt, pi, radians
import json
import random
import sys

import bpy
from mathutils import Vector as V
import numpy as np

NAME = 'XMUShimaoTwinTowers'
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'04_ProjectFiles'/NAME
MODEL = ROOT/'02_Blender_Models/P7_U7_Shimao'
QA = MODEL/'previews'
QA.mkdir(parents=True, exist_ok=True)
ATLAS = json.loads((ROOT/'03_Texture_Sources/P7_U7_Shimao/Atlas.json').read_text(encoding='utf8'))
LAYERS = ['BaseColor', 'ControlMask', 'Emissive', 'MaskMap', 'Normal']
UP = V((0, 0, 1))
rng = random.Random(732)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.
bpy.context.preferences.filepaths.save_version = 0


class Surface:
    """Weld by position while retaining per-loop UVs. All caps are upward."""
    def __init__(self, suffix):
        self.name = NAME + suffix
        self.points = {}
        self.faces = []
        self.coords = []
        self.curved = []

    def face(self, verts, tile='silver', expected=None, uv=(0., 0., 1., 1.), smooth=False):
        pts = [V(p) for p in verts]
        a, b, c = pts[:3]
        normal = (b-a).cross(c-a)
        assert normal.length > 1.e-6, (tile, pts)
        u, v, r, s = uv
        local = [(u, v), (r, v), (r, s), (u, s)][:len(pts)]
        if expected is not None and normal.dot(expected) < 0:
            pts.reverse()
            local.reverse()
        tile_x, tile_y, w, h = ATLAS[tile]
        margin = 1 if tile == 'curtain' else 3
        self.coords.extend(((tile_x+margin+x*(w-2*margin))/2048,
                            1-(tile_y+margin+(1-y)*(h-2*margin))/2048) for x, y in local)
        self.faces.append(tuple(self.points.setdefault(tuple(round(c, 5) for c in pt),
                                                       len(self.points)) for pt in pts))
        self.curved.append(smooth)

    def object(self, material=None):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(list(self.points), [], self.faces)
        mesh.update()
        assert not mesh.validate(verbose=True)
        layer = mesh.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', np.asarray(self.coords, 'f').ravel())
        mesh.polygons.foreach_set('use_smooth', np.asarray(self.curved, bool))
        obj = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(obj)
        if material:
            mesh.materials.append(material)
        return obj


def band(lower, upper, tile, uvs=None, smooth=False):
    for i, a in enumerate(lower):
        j = (i+1) % len(lower)
        uv = uvs(i) if uvs else (0, 0, 1, 1)
        main.face((a, lower[j], upper[j], upper[i]), tile, uv=uv, smooth=smooth)


def cap(loop, tile, center=None):
    if len(loop) == 4:
        main.face(loop, tile, UP)
    else:
        center = center or sum(loop, V())/len(loop)
        for a, b in zip(loop, loop[1:]+loop[:1]):
            main.face([a, b, center], tile, UP)
            if tile == 'deck':
                # Continuous plan projection across the podium's radial triangles.
                main.coords[-3:] = [((1792+3.25*p.x)/2048, 1-(408-2.77*p.y)/2048)
                                     for p in [a, b, center]]


def slab(loop, bottom, top, wall='white', roof=None):
    a, b = [[V((x, y, z)) for x, y in loop] for z in (bottom, top)]
    band(a, b, wall)
    cap(b, roof or wall)


def block(x, y, w, d, a, b, wall, roof=None):
    slab([(x+i*w/2, y+j*d/2) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]],
         a, b, wall, roof)


def girder(a, b, width=.3, tile='silver', depth=None):
    """Use a folded underside on shallow trusses to avoid broad downward faces."""
    a, b = V(a), V(b)
    axis = (b-a).normalized()
    x = (axis.cross(UP) if abs(axis.z) < .999 else axis.cross(V((1, 0, 0)))).normalized()
    y = axis.cross(x)
    d = depth or width
    offsets = [x*(i*width/2) + y*(j*d/2) for i, j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    if y.z < -.68:
        # Keep the full outer depth. A V drop of 0.60 times the width
        # bounds the underside's vertical normal component by 0.641.
        if a.z > 200:
            heel = y*(d/2-.60*width)
            offsets[2:] = [heel+x*width/2, y*d/2, heel-x*width/2]
        else:
            offsets[2:] = [y*d/2]  # Three-sided rails along canopy and doors.
    for i, p in enumerate(offsets):
        q = offsets[(i+1)%len(offsets)]
        main.face([a+p, a+q, b+q, b+p], tile)


def section(hand, z, t, side, delta=0):
    """Intersection of two arcs with a sail cut toward the inboard edge."""
    # Start the long leech well below the roof. Keep the inside seam almost vertical.
    h = max(0, (z-132)/163)
    squeeze = 1-sqrt(max(0, 1-h*h))
    half_x = 31-25*squeeze
    half_y = 24.7-18*squeeze
    arc = 1.32*(2*t-1)
    x = (half_x+delta)*sin(arc)/sin(1.32) - hand*24*squeeze
    y = side*(half_y+delta)*(cos(arc)-cos(1.32))/(1-cos(1.32))
    r = hand*radians(-7)
    return V((hand*41+cos(r)*x-sin(r)*y, sin(r)*x+cos(r)*y, z))


def mid(hand, z):
    return (section(hand, z, .5, -1)+section(hand, z, .5, 1))/2


def shell(hand, z1, z2, s1, s2, side, delta=0):
    return [section(hand, z, t, side, delta) for t, z in [(s1,z1),(s2,z1),(s2,z2),(s1,z2)]]


def inset(panel, lo, hi, base=.12, top=.86):
    a, b, c, d = panel
    return [a.lerp(b, t).lerp(d.lerp(c, t), k) for t, k in [(lo,base),(hi,base),(hi,top),(lo,top)]]


def crown(hand, segments, height, lod):
    roof = mid(hand, height)
    # Roof access, dark screened lift house and maintenance derrick.
    for size, a, b, tile in [(14, 0, 2.4, 'slate'), (9, 2.4, 5, 'edge'), (4, 5, 9, 'white')]:
        block(roof.x, roof.y, size, size, height+a, height+b, tile)
    apex = mid(hand, height+16)
    apex.z += 2.5
    block(apex.x, apex.y, 1.45, 1.45, height, height+22, 'edge')
    block(apex.x, apex.y, 15, 1.35, height+21.6, height+23, 'silver')
    if lod == 0:
        for dx in [-6.5, 5.5]:
            block(apex.x+dx, apex.y, 1.6, 1.55, height+20.9, height+22.6, 'shadow')
        for j in range(6):
            block(roof.x, roof.y-4.53, 8.5, .3, height+2.7+j*.34, height+2.83+j*.34, 'shadow')
    rise = [0, 4, 8, 12, 16] if not lod else [0, 8, 16]
    def node(h, t, side):
        p = section(hand, height+h, t, side)
        p.z += h/16 * (1.25 - 3*hand*(t-.5))
        return p
    for side in [-1, 1]:
        for i in range(segments):
            a, b = i/segments, (i+1)/segments
            for j, h in enumerate(rise[1:]):
                # Ring chords and alternating diagonals leave genuine open sky above glazing.
                p, q = node(rise[j], a, side), node(rise[j], b, side)
                r, s = node(h, b, side), node(h, a, side)
                girder(s, r, .42 if h < 16 else .63, 'silver')
                if i or side < 0:
                    girder(p, s, .43, 'silver')
                if i == segments-1 and side < 0:
                    girder(q, r, .43, 'silver')
                if not lod and i % 2 == j % 2:
                    girder(p, r, .26, 'edge')
            if i % 2 == 0 and (i or side < 0):
                girder(s, apex, .38, 'silver')
    girder(node(16, 1, 1), apex, .38, 'silver')


def tower(hand, lod):
    n = (16, 12, 4)[lod]
    height = 277 if hand > 0 else 275
    if lod == 2:
        levels = [0, 145, 214, 253, 280, height+16]
    else:
        levels = [height*i/64 for i in range(0, 65, 1 if lod == 0 else 4)]
    perimeter = []
    for side in [-1, 1]:
        outward = V((0, side, 0))
        for i in range(n):
            a, b = i/n, (i+1)/n
            def pane(low, high, delta):
                return shell(hand, low, high, a, b, side, delta)
            for j, (z1, z2) in enumerate(zip(levels, levels[1:])):
                uv = (a, z1/height, b, min(1, z2/height))
                main.face(pane(z1, z2, 0), 'curtain', outward, uv, True)
                if lod == 0:
                    gls.face(pane(z1, z2, .086), 'curtain', outward, uv, True)
                    # Scattered hotel/office window groups, leaving the opaque plant levels dark.
                    if j >= 6 and j not in [5, 21, 37, 53] and not (57 <= j <= 60 and 4 <= i <= 11):
                        openings = pane(z1, z2, .157)
                        for k in range(3):
                            if rng.random() < (.39 if hand < 0 else .48):
                                win.face(inset(openings, (k+.06)/3, (k+.95)/3, .1, .72),
                                         'silver', outward)
                    if side == -1 and j > 0:
                        # Silver projecting floor nosings on the seaward facade.
                        main.face([*pane(z1, z1+.3, .29)[:2],
                                   *pane(z1, z1+.33, .02)[2:]], 'silver', outward, smooth=True)
                    if 5 <= i <= 10 and j == 58:
                        u, r = (i-5)/6, (i-4)/6
                        if side > 0:
                            u, r = 1-u, 1-r
                        main.face(pane(z1+.09, z2-.28, .32), 'shimao' if hand > 0 else 'hotel',
                                  outward, (u, 0, r, 1))
            if lod < 2 and (side < 0 or i != 0):
                # Inner and outer knife seams plus folded fins on the city side.
                if i == 0 or side > 0 or i == n-1:
                    steps = levels[:48:4]+levels[48::2] if not lod else levels[::2]
                    for z1, z2 in zip(steps, steps[1:]):
                        if side < 0:
                            t = 0 if i == 0 else 1
                            girder(section(hand,z1,t,side,.23), section(hand,z2,t,side,.23), .87)
                        elif not lod:
                            def fin(z):
                                # Three diagonal sweeps in relief around the lower city facade.
                                r = a if hand > 0 else 1-a
                                sweep = min(abs(z-92*r*r-offset) for offset in (12,51,90))
                                wave = max(0., 1 - sweep/18)
                                spread = .003 + .013*wave
                                width = .35 + .61*wave
                                return [section(hand,z,a-spread,side,0), section(hand,z,a,side,width),
                                        section(hand,z,a+spread,side,0)]
                            p, q, r = fin(z1)
                            x, y, z = fin(z2)
                            main.face((p,q,y,x), 'silver', outward)
                            main.face((q,r,z,y), 'edge', outward)
        ts = range(n) if side < 0 else range(n, 0, -1)
        perimeter.extend(section(hand, levels[-1], i/n, side, .086 if not lod else 0) for i in ts)
    cap(perimeter, 'slate', mid(hand, levels[-1]))
    if lod < 2:
        crown(hand, 8 if not lod else 4, height, lod)
    else:
        hub = mid(hand, levels[-1])
        block(hub.x, hub.y, 1.8, 1.8, hub.z, height+22, 'edge')
        block(hub.x, hub.y, 15, 1.4, height+21.6, height+23, 'silver')

def podium(lod):
    sections = 18 if lod == 0 else (12 if lod == 1 else 4)
    half = sections + (6 if lod < 2 else 0)

    def shape(z, d=0):
        edge = []
        for i in range(sections+1):
            t = i/sections
            y = 34.2 + 5.0*sin(pi*t)**2 - 1.8*sin(2*pi*t) - .95*sin(4*pi*t)
            edge.append(V(((t-.5)*114, -y-d, z)))
        if lod < 2:
            for angle in [30, 60, 90]:
                t = radians(angle)
                edge.append(V((57+(11+d)*sin(t), -23.2-(11+d)*cos(t), z)))
            for angle in [90, 60]:
                t = radians(angle)
                edge.append(V((57+(11+d)*sin(t), 23.2+(11+d)*cos(t), z)))
        return edge + [V((-v.x, -v.y, v.z)) for v in edge]

    if lod == 2:
        # Simplified silhouette including bowed commercial centre.
        band(shape(.23), shape(24), 'facade')
        cap(shape(24), 'deck')
        return
    # Arc ends join the opposite straight wall with the final short chord.
    storeys = [
        (.23, 5.65, -1.3, 'shop'), (5.65,6.15,.35,'edge'),
        (6.15,7,.0,'facade'), (7,17.25,0,'facade'),
        (17.25,18,0,'facade'), (18,22.5,-.7,'shop'), (22.5,24,.05,'facade'),
    ]
    if lod == 1:
        storeys = [(.23,5.65,-1.3,'shop'), (5.65,18,0,'facade'), (18,22.5,-.7,'shop'),
                   (22.5,24,.05,'facade')]
    for start, end, off, tile in storeys:
        a, b = shape(start, off), shape(end, off)
        # Join projecting steps with upward-only sills where the volume recedes.
        for i in range(len(a)):
            j = (i+1) % len(a)
            s = i % half
            mat = tile
            if tile == 'facade' and end <= 18:
                if (2 <= s < 5) or (s >= sections+1 and s < sections+3):
                    mat = 'shop'
            panel = [a[i], a[j], b[j], b[i]]
            uv = ((s%3)/3, 0, (s%3+1)/3, 1) if mat == 'shop' else (0,0,1,1)
            main.face(panel, mat, uv=uv)
            if lod == 0 and mat == 'shop' and s < sections:
                p, q = shape(start, off+.06), shape(end, off+.06)
                gls.face((p[i], p[j], q[j], q[i]), 'shop')
                p, q = shape(start, off+.118), shape(end, off+.118)
                glass = (p[i], p[j], q[j], q[i])
                for k in range(4):
                    win.face(inset(glass, (k+.08)/4, (k+.92)/4, .04, .93))
                if start == .23 and s in [3, 9, 12]:
                    # Three pairs of steel-framed glass lobby doors with transoms.
                    p, q = shape(start, off+.22), shape(4.28, off+.22)
                    for t in [.15, .5, .85]:
                        girder(p[i].lerp(p[j],t), q[i].lerp(q[j],t), .16)
                    girder(q[i].lerp(q[j],.15), q[i].lerp(q[j],.85), .2)
                    for t in [.443,.557]:
                        pt = p[i].lerp(p[j],t)
                        block(pt.x, pt.y, .07,.18, 1.18, 2.55, 'brass')
            if lod == 0 and start == 7:
                def plaque(left, right, low, high, material, depth, u=0, v=1):
                    p, q = shape(low, depth), shape(high, depth)
                    main.face(inset([p[i],p[j],q[j],q[i]], left, right, 0, 1),
                              material, uv=(u,0,v,1))
                if 11 <= s < 14:
                    plaque(0,1,10.1,14.4,'mall',.09,(s-11)/3,(s-10)/3)
                if 6 <= s <= 9:
                    plaque(.11,.89,7.66,16.65,'shadow',.12)
                    plaque(.13,.87,7.81,16.5,'white',.15)
                    plaque(.17,.83,8.04,16.27,'banner'+str(s-6),.19)
                if 15 <= s < 17:
                    plaque(0,1,8,15,'shadow',.1)
                    plaque(0,1,8.17,14.83,'slate',.145)
        if off >= 0 and end in [6.15, 18]:
            inner = shape(end, -.72)
            for i in range(len(b)):
                j = (i+1) % len(b)
                main.face([b[i], b[j], inner[j], inner[i]], 'edge', UP)
    cap(shape(24, .05), 'deck')
    if lod == 1:
        return
    # Covered pavement and structural outriggers along both curved shopping fronts.
    for side in [0, half]:
        a, b = shape(5.15, 3.5), shape(5.15, -1.35)
        for i in range(side+1, side+sections-1):
            j = i+1
            main.face([a[i], a[j], b[j], b[i]], 'slate', UP)
            girder(a[i], a[j], .23, 'silver', .5)
            girder(a[i], b[i], .16, 'silver')
            girder(a[i].lerp(a[j],.5), b[i].lerp(b[j],.5), .13, 'silver')
            post = a[i].lerp(b[i], .62)
            block(post.x, post.y, .48, .52, .23, 6., 'silver')
        girder(a[j], b[j], .16, 'silver')
    for i in range(len(a)):
        j = (i+1) % len(a)
        p, q = shape(24, -.14)[i], shape(24, -.14)[j]
        girder(p+UP*.3, q+UP*.3, .45, 'white', .84)
    # Rooftop service core, skylights and mechanical ventilation banks.
    block(0, 0, 15, 23, 24, 26.25, 'shadow', 'edge')
    for side in [-1, 1]:
        block(0, side*22, 24, 10.3, 24, 24.42, 'white')
        block(0, side*22, 23, 9.6, 24.42, 24.8, 'shop', 'slate')
        for i in range(-5, 6):
            block(i*2, side*22, .12, 9.7, 24.8, 24.94, 'silver')
        for i in range(-2, 3):
            block(side*3.5, i*4.25, 5.4, 3.25, 26.25, 27.2, 'silver', 'shadow')
            for j in range(-1, 2):
                block(side*3.5, i*4.25+j*.85, 5.34, .29, 27.2, 27.34, 'edge')


def plaza(lod):
    if lod:
        block(0,0,160,112,0,.23,'inlay','paving')
        return
    # Contiguous stone panels and darker cross bands all share the same walking level.
    xs = sorted(set([-80, 80]+[x+d for x in range(-70,71,10) for d in [-.16,.16]]))
    ys = sorted(set([-56, 56]+[y+d for y in range(-48,49,12) for d in [-.16,.16]]))
    for i, (x, xx) in enumerate(zip(xs, xs[1:])):
        for j, (y, yy) in enumerate(zip(ys, ys[1:])):
            main.face([(x,y,.23),(xx,y,.23),(xx,yy,.23),(x,yy,.23)],
                      'inlay' if i % 2 or j % 2 else 'paving')
    outline = [(-80,-56),(80,-56),(80,56),(-80,56)]
    band([V((*p,0)) for p in outline], [V((*p,.23)) for p in outline], 'inlay')
    for side in [-1, 1]:
        for x in [-64,-38,38,64]:
            y = side*48
            block(x, y, 15, 3.2, .23, .81, 'facade', 'white')
            block(x, y, 14.2, 2.4, .81, 1.18, 'leaf')
            for i in [-1,1]:
                block(x+i*5, y-side*1.97, 3.7, .78, .23, .62, 'shadow', 'brass')
        for x in [-76,-52,-25,25,52,76]:
            y = side*52.
            block(x,y,.45,.45,.23,.73,'edge')
            block(x,y,.18,.18,.73,5.6,'shadow')
            block(x,y,.55,.55,5.6,6.3,'white')
            block(x,y,.69,.69,6.3,6.45,'edge')
        for x in [-19,-16,-13,-10,-7,7,10,13,16,19]:
            block(x,side*51,.34,.34,.23,1.09,'edge','silver')


def audit(obj):
    me = obj.data
    coords = np.asarray([v.co[:] for v in me.vertices])
    assert np.isfinite(coords).all()
    assert np.isfinite(np.asarray([v.uv[:] for v in me.uv_layers.active.data])).all()
    special = obj.name.endswith(('_Gls', '_Win'))
    assert len(me.materials) == (0 if special else 1)
    if not special:
        assert me.materials[0].name == NAME
    assert tuple(obj.location) == (0,0,0) and tuple(obj.scale) == (1,1,1)
    lo, hi = coords.min(0), coords.max(0)
    assert np.all(lo >= [-80,-56,0]) and np.all(hi <= [80,56,300])
    if not special:
        assert np.all(lo == [-80,-56,0]) and np.all(hi[:2] == [80,56])
    if obj.name == NAME:
        assert hi[2] == 300
    me.calc_loop_triangles()
    low = down = 0
    for tri in me.loop_triangles:
        assert tri.area > 1.e-7, (obj.name, tri.vertices[:])
        if abs(tri.normal.z) > .7:
            low += min(coords[i][2] for i in tri.vertices) < .1
            down += tri.normal.z < 0
            assert min(coords[i][2] for i in tri.vertices) >= .12
    split = len({(l.vertex_index, tuple(round(k, 6) for k in me.corner_normals[l.index].vector),
                  tuple(me.uv_layers.active.data[l.index].uv)) for l in me.loops})
    assert split < 50000
    stats = dict(vertices=len(me.vertices), split=split, faces=len(me.polygons), triangles=len(me.loop_triangles),
                 loops=len(me.loops), low_horiz=int(low), down_horiz=int(down),
                 min_normal_z=round(min(t.normal.z for t in me.loop_triangles), 5),
                 min=lo.round(3).tolist(), max=hi.round(3).tolist(), materials=len(me.materials))
    print(obj.name, stats, flush=True)
    assert low == down == 0 and len(me.vertices) < 38000 and len(me.loops) < 50000
    return stats


def export(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(OUT/(obj.name+'.fbx')), use_selection=True, object_types={'MESH'},
        global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
        axis_forward='-Z', axis_up='Y', bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=True,
        add_leaf_bones=False, bake_anim=False, path_mode='AUTO',
    )


def cull(mat, amount=1):
    """Cycles sees front faces only, including temporary glass used in previews."""
    nt = mat.node_tree
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    transparent = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    bsdf = nt.nodes.get('Principled BSDF')
    output = nt.nodes['Material Output']
    geom.location, transparent.location = (0,540), (100,-470)
    mix.location, output.location = (430,200), (680,200)
    nt.links.new(geom.outputs['Backfacing'], mix.inputs['Fac'])
    shader = bsdf.outputs['BSDF']
    if amount < 1:
        front = nt.nodes.new('ShaderNodeMixShader')
        front.inputs[0].default_value = amount
        nt.links.new(transparent.outputs['BSDF'], front.inputs[1])
        nt.links.new(shader, front.inputs[2])
        shader = front.outputs[0]
    nt.links.new(shader, mix.inputs[1])
    nt.links.new(transparent.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], output.inputs['Surface'])
    mat.use_backface_culling = True


def make_material():
    mat = bpy.data.materials.new(NAME)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    # Verify actual on-disk PNG channels during every headless build.
    images = {}
    for key in LAYERS:
        img = bpy.data.images.load(str(OUT/f'{NAME}_{key}.png'))
        assert tuple(img.size) == (2048,2048)
        img.alpha_mode = 'CHANNEL_PACKED'
        if key != 'BaseColor':
            img.colorspace_settings.name = 'Non-Color'
        if key in ('MaskMap', 'Emissive', 'ControlMask'):
            pixels = np.empty(2048*2048*4, 'f')
            img.pixels.foreach_get(pixels)
            assert pixels.reshape((-1,4))[:, 2 if key == 'MaskMap' else slice(0,3)].max() == 0
        images[key] = img
    for j, key in enumerate(['BaseColor','Normal','MaskMap']):
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = images[key]
        tex.location = (-890, 380-340*j)
        if key == 'BaseColor':
            nt.links.new(tex.outputs[0], bsdf.inputs['Base Color'])
        elif key == 'Normal':
            normal = nt.nodes.new('ShaderNodeNormalMap')
            normal.location = (-495, 0)
            normal.inputs[0].default_value = .62
            nt.links.new(tex.outputs[0], normal.inputs['Color'])
            nt.links.new(normal.outputs[0], bsdf.inputs['Normal'])
        else:
            rgb = nt.nodes.new('ShaderNodeSeparateColor')
            rgb.location = (-470,-290)
            nt.links.new(tex.outputs[0], rgb.inputs[0])
            nt.links.new(rgb.outputs[0], bsdf.inputs['Metallic'])
            nt.links.new(rgb.outputs[1], bsdf.inputs['Coat Weight'])
            inverse = nt.nodes.new('ShaderNodeMath')
            inverse.location = (-470,-540)
            inverse.operation = 'SUBTRACT'
            inverse.inputs[0].default_value = 1
            nt.links.new(tex.outputs[1], inverse.inputs[1])
            nt.links.new(inverse.outputs[0], bsdf.inputs['Roughness'])
    cull(mat)
    return mat


material = make_material()
gls, win = Surface('_Gls'), Surface('_Win')
objects = {}
stats = {}
for lod in range(3):
    main = Surface(['','_LOD1','_LOD2'][lod])
    plaza(lod)
    podium(lod)
    for hand in [-1,1]:
        tower(hand,lod)
    obj = main.object(material)
    objects[obj.name] = obj
for part in (gls, win):
    obj = part.object()
    objects[obj.name] = obj
for key, obj in objects.items():
    stats[key] = audit(obj)
assert stats[NAME+'_LOD1']['faces'] < stats[NAME]['faces']*.48
assert stats[NAME+'_LOD2']['triangles'] < 300
for obj in objects.values():
    export(obj)
    obj.select_set(False)
    obj.hide_set(obj.name != NAME)
    obj.hide_render = obj.name != NAME
(OUT/'settings.json').write_text(json.dumps({'sharedAssets': {
    f'{NAME}_LOD{i}_{key}.png': f'{NAME}_{key}.png' for i in (1,2) for key in LAYERS
}}, indent=2), encoding='utf8')
(MODEL/'MeshAudit.json').write_text(json.dumps(stats, indent=2), encoding='utf8')
bpy.context.view_layer.objects.active = objects[NAME]
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(MODEL/(NAME+'.blend')))


def render_qa():
    """In-memory only. Saved project and all exports retain material-free helpers."""
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == 'OPTIX'
        if any(d.use for d in prefs.devices):
            scene.cycles.device = 'GPU'
    except TypeError:
        pass
    scene.cycles.samples = 10
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 12
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .08

    for suffix, strength in [('_Gls',.1), ('_Win',.31)]:
        overlay = bpy.data.materials.new('QA'+suffix)
        overlay.use_nodes = True
        bsdf = overlay.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (.045,.121,.183,1)
        bsdf.inputs['Metallic'].default_value = .47
        bsdf.inputs['Roughness'].default_value = .16
        cull(overlay, strength)
        obj = objects[NAME+suffix]
        obj.hide_set(False)
        obj.hide_render = False
        obj.data.materials.append(overlay)

    # Soft blue upper sky and pale horizon for reflections in the curved glazing.
    world = scene.world = bpy.data.worlds.new('QA sky')
    world.use_nodes = True
    nt = world.node_tree
    sky = nt.nodes.new('ShaderNodeTexCoord')
    split = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(sky.outputs['Normal'], split.inputs[0])
    nt.links.new(split.outputs['Z'], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (.55,.73,.98,1)
    ramp.color_ramp.elements[1].color = (.17,.36,.68,1)
    nt.links.new(ramp.outputs[0], nt.nodes['Background'].inputs['Color'])
    nt.nodes['Background'].inputs['Strength'].default_value = .82

    bpy.ops.object.light_add(type='SUN', location=(100,-130,210))
    sun = bpy.context.object
    sun.data.energy = 3.3
    sun.data.angle = radians(9)
    sun.data.color = (1,.91,.82)
    sun.rotation_euler = (V((-1,1,-1.52))).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=3800, location=(0,0,-.015))
    ground = bpy.context.object
    stone = bpy.data.materials.new('QA pavement context')
    stone.diffuse_color = (.38,.42,.47,1)
    ground.data.materials.append(stone)
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.clip_end = 5000
    views = [
        ('01_seafront', (0,-690,166), (0,0,150), 331, 1080, 1740),
        ('02_oblique', (345,-345,278), (0,0,146), 349, 1140, 1700),
        ('03_city', (-142,610,205), (0,0,148), 335, 1080, 1740),
        ('04_plan', (0,0,620), (0,0,0), 175, 1600, 1180),
        ('05_crown', (146,-142,351), (29,0,273), 89, 1570, 1220),
        ('06_emall', (-38,-210,45), (0,-26,14), 144, 1800, 792),
    ]
    for idx, (key, eye, aim, scale, width, height) in enumerate(views):
        camera.location = eye
        camera.rotation_euler = (V(aim)-V(eye)).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale = scale
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.filepath = str(QA/(key+'.png'))
        bpy.ops.render.render(write_still=True)


if '--no-preview' not in sys.argv:
    render_qa()

