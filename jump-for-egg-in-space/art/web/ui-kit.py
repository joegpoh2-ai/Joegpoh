"""ui-kit.py - small studio for menu pictures: shapes, glossy toy materials, softbox light, ink edge. Used by ui-cards.py and ui-icons.py.
The picture plane is X (right) and Z (up); the camera looks along +Y, so nearer things have a smaller Y. Everything is our own geometry."""
import bpy, bmesh, math, random, os, numpy as np
from mathutils import Vector, Matrix, Euler
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- scene
def reset(seed=1):
    bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(seed); np.random.seed(seed)
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 12
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    s.render.film_transparent = True; s.render.dither_intensity = 0; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    return s

def lin(h):
    h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h; v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v) + (1.,)

def studio(w, h, scale, sky='#dfe9ff', ground='#6a4a9a', key=1.0, fill=.55, rim='#ffd0f0', rimk=1.0, amb=.55, tilt=0, pan=0):
    """Orthographic camera, round key light top left (the white shine on every toy), soft fill, coloured rim from the lower right."""
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = w, h; s.render.resolution_percentage = 100
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.ortho_scale = scale; co = link(cam, 'cam')
    t, p = math.radians(tilt), math.radians(pan); d = Vector((math.sin(p) * math.cos(t), -math.cos(p) * math.cos(t), math.sin(t))) * 20
    co.location = d; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); s.camera = co; cam.clip_end = 100
    def area(loc, size, power, col, shape='DISK', to=(0, 0, 0)):
        L = bpy.data.lights.new('L', 'AREA'); L.shape = shape; L.size = size; L.energy = power; L.color = lin(col)[:3]; o = link(L, 'L'); o.location = loc
        o.rotation_euler = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
    k = scale / 6
    area((-4.2 * k, -6.5 * k, 6.2 * k), 3.4 * k, 430 * key * k * k, '#fffaf0'); area((5 * k, -7 * k, 1 * k), 5 * k, 120 * fill * k * k, '#e6ecff'); area((4.5 * k, 4 * k, -2.5 * k), 4 * k, 620 * rimk * k * k, rim); area((-5 * k, 4 * k, 3 * k), 3 * k, 300 * rimk * k * k, '#ffffff')
    W = bpy.data.worlds.new('W'); s.world = W; W.use_nodes = True; nt = W.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB')
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1; L = nt.links.new
    L(tc.outputs['Generated'], sx.inputs[0]); L(sx.outputs[2], mr.inputs[0]); L(mr.outputs[0], cr.inputs[0]); L(cr.outputs[0], bg.inputs[0]); L(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = amb
    e = cr.color_ramp.elements; e[0].position = .15; e[0].color = lin(ground); e[1].position = .9; e[1].color = lin(sky); q = e.new(.5); q.color = tuple((a + b) / 2 for a, b in zip(lin(ground), lin(sky)))
    return co

# ---------------------------------------------------------------- objects
def link(d, name): o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); return o
def only(*obs):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
def smooth(o, on=True): o.data.polygons.foreach_set('use_smooth', [on] * len(o.data.polygons)); o.data.update(); return o
def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); o.modifiers.clear(); o.data = me; return o
def give(o, mat, grp=None):
    """material and ink group: things with the same group get no line between them"""
    mat = getattr(mat, "m", mat); o.data.materials.clear(); o.data.materials.append(mat); o['ink'] = grp if grp is not None else o.name; return o
def put(o, loc=(0, 0, 0), rot=(0, 0, 0), s=1):
    s = (s, s, s) if isinstance(s, (int, float)) else s; o.data.transform(Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))); return o
def join(obs, name=None):
    only(*obs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name or o.name; return o
def subd(o, n=2): m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = n; return smooth(apply_mods(o))
def bev(o, w, seg=3, ang=30): m = o.modifiers.new('b', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(ang); m.harden_normals = True; smooth(o); apply_mods(o); return o
def melt(obs, voxel=.05, it=6):
    o = join(obs); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True; m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = it; return smooth(apply_mods(o))
def cut(o, *cs):
    for c in cs: m = o.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = 'EXACT'
    apply_mods(o)
    for c in cs: bpy.data.objects.remove(c, do_unlink=True)
    return o

def from_bm(bm, name, sm=True): bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); return smooth(o, sm)
def ball(r=1, c=(0, 0, 0), sub=5, name='ball', s=(1, 1, 1)): bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); return put(from_bm(bm, name), c, s=s)
def cyl(r=1, h=1, c=(0, 0, 0), rot=(0, 0, 0), seg=48, r2=None, b=0, name='cyl', bs=3):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h); o = from_bm(bm, name)
    if b: bev(o, b, bs)
    else: smooth(o, False)
    return put(o, c, rot)
def box(s=(1, 1, 1), c=(0, 0, 0), rot=(0, 0, 0), b=.1, seg=4, name='box'): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); o = put(from_bm(bm, name), s=s); bev(o, b, seg) if b else smooth(o, False); return put(o, c, rot)
def torus(R=1, r=.2, c=(0, 0, 0), rot=(0, 0, 0), arc=360, seg=72, name='torus'):
    n = max(3, int(seg * arc / 360)); pts = [(math.cos(math.radians(arc) * i / n) * R, 0, math.sin(math.radians(arc) * i / n) * R) for i in range(n if arc == 360 else n + 1)]
    return put(tube(pts, r, closed=arc == 360, name=name), c, rot)
def spline(P, n=12, closed=False):
    P = [np.array(p, float) for p in P]; E = [P[-1]] + P + P[:2] if closed else [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        for t in np.arange(n) / n: out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    if not closed: out.append(P[-1])
    return out
def tube(P, r=.2, ry=None, seg=20, closed=False, twist=0, name='tube', cap=True, shape=None, up=(0, 1, 0)):
    """Tube along P. r, ry: number or f(t 0..1). shape(angle 0..1, t) -> radius factor. UV: u round the tube, v along it."""
    P = np.array(P, float); n = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    f = lambda v, t: v(t) if callable(v) else v; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); rings = []; U = np.array(up, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(n):
        t = i / (n if closed else n - 1); d = U - T[i] * (U @ T[i]); d /= np.linalg.norm(d) + 1e-9; w = np.cross(d, T[i]); a, b = f(r, t), f(ry if ry is not None else r, t); q = []
        for j in range(seg):
            g = 2 * math.pi * j / seg + twist * t; k = shape(j / seg, t) if shape else 1; q.append(bm.verts.new(P[i] + w * math.cos(g) * a * k + d * math.sin(g) * b * k))
        rings.append(q)
    for i in range(n if closed else n - 1):
        A, B = rings[i], rings[(i + 1) % n]
        for j in range(seg):
            k = (j + 1) % seg; fc = bm.faces.new((A[j], A[k], B[k], B[j])); v0, v1 = L[i], L[(i + 1)] if i + 1 < n else L[i] + .1
            for l, c in zip(fc.loops, ((j / seg, v0), ((j + 1) / seg, v0), ((j + 1) / seg, v1), (j / seg, v1))): l[uv].uv = c
    if cap and not closed:
        for q, i, sgn in ((rings[0], 0, -1), (rings[-1], n - 1, 1)):
            t = 0 if i == 0 else 1; a = min(f(r, t), f(ry if ry is not None else r, t)) * .8; prev = q
            for h in (.5, .85): C = P[i] + T[i] * sgn * a * h; nw = [bm.verts.new(C + (np.array(v.co) - P[i]) * math.sqrt(1 - h * h)) for v in q]; [bm.faces.new((prev[j], prev[(j + 1) % seg], nw[(j + 1) % seg], nw[j])) for j in range(seg)]; prev = nw
            c = bm.verts.new(P[i] + T[i] * sgn * a); [bm.faces.new((prev[j], prev[(j + 1) % seg], c)) for j in range(seg)]
    return from_bm(bm, name)
def clean(o, res=120, it=2):
    """One closed skin instead of crossing bevel faces (no black specks in sharp corners)."""
    P = np.array([v.co for v in o.data.vertices]); q = (P.max(0) - P.min(0)); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = float(max(q.max() / res, .006)); m.use_smooth_shade = True
    if it: m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = it
    return smooth(apply_mods(o))
def fit(margin=.09, name='cam'):
    """Aim and size the camera so that everything fills the picture."""
    co = bpy.data.objects[name]; bpy.context.view_layer.update(); M = co.matrix_world.inverted(); lo, hi = np.full(2, 1e9), np.full(2, -1e9)
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.get('nofit'): continue
        n = len(o.data.vertices); a = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', a); R = np.array(M @ o.matrix_world); a = a.reshape(n, 3) @ R[:3, :3].T + R[:3, 3]; lo = np.minimum(lo, a[:, :2].min(0)); hi = np.maximum(hi, a[:, :2].max(0))
    c = (lo + hi) / 2; co.location += co.matrix_world.to_3x3() @ Vector((c[0], c[1], 0)); co.data.ortho_scale = float((hi - lo).max() * (1 + 2 * margin)); return co
def grade(rgb, sat=1.36, gam=.86, gain=1.02):
    """Punch for small pictures: brighter and more saturated, whites stay white."""
    l = (rgb * np.array([.3, .59, .11])).sum(-1, keepdims=True); c = np.clip(l + (rgb - l) * sat, 0, 1); return np.clip(c ** gam * gain, 0, 1)
def plate(pts, d=.3, b=.08, seg=4, name='plate', c=(0, 0, 0), rot=(0, 0, 0), sm=0, holes=()):
    """Flat outline (x, z) pushed out along Y with round edges: letters, arrows, bolts, stars. sm = smooth the outline first."""
    if sm: pts = [(p[0], p[1]) for p in spline([(x, y, 0) for x, y in pts], sm, True)]
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    for q in (pts, *holes): sp = cu.splines.new('POLY'); sp.points.add(len(q) - 1); [setattr(sp.points[i], 'co', (x, y, 0, 1)) for i, (x, y) in enumerate(q)]; sp.use_cyclic_u = True
    cu.extrude = max(.001, d / 2 - b); cu.bevel_depth = b; cu.bevel_resolution = seg; cu.offset = -b * .9; o = link(cu, name); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(o)
    o = link(me, name); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    put(o, rot=(90, 0, 0)); clean(o); return put(o, c, rot)
def starpts(r=1, k=.5, n=5, rot=90): return [(math.cos(math.radians(rot + i * 180 / n)) * (r if i % 2 == 0 else r * k), math.sin(math.radians(rot + i * 180 / n)) * (r if i % 2 == 0 else r * k)) for i in range(n * 2)]
def rnd(pts, r=.15, n=5):
    """round the corners of an outline"""
    out = []; L = len(pts)
    for i, p in enumerate(pts):
        p = np.array(p, float); a, b = np.array(pts[i - 1], float), np.array(pts[(i + 1) % L], float); da, db = a - p, b - p; la, lb = np.linalg.norm(da), np.linalg.norm(db); k = min(r, la * .45, lb * .45); A, B = p + da / la * k, p + db / lb * k
        for t in np.linspace(0, 1, n): out.append(tuple((1 - t) ** 2 * A + 2 * t * (1 - t) * p + t * t * B))
    return out
def text(s, size=1, d=.25, b=.05, font=None, name='text', c=(0, 0, 0), rot=(0, 0, 0), off=0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.extrude = d / 2; cu.bevel_depth = b; cu.bevel_resolution = 4; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.offset = off
    if font: cu.font = bpy.data.fonts.load(font)
    o = link(cu, name); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(o); o = link(me, name); put(o, rot=(90, 0, 0)); clean(o); return put(o, c, rot)
def egg(r=1, h=1.27, k=.2, seg=96, rings=72, name='egg', c=(0, 0, 0), rot=(0, 0, 0), wob=None):
    """An egg r wide, h high, fat end down. UV: u round, v up."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); R = []
    for i in range(1, rings):
        q = math.pi * i / rings; z = -math.cos(q); w = math.sin(q) * (1 - k * z - .06 * z * z)
        R.append([bm.verts.new((math.cos(2 * math.pi * j / seg) * w * r, math.sin(2 * math.pi * j / seg) * w * r, z * h)) for j in range(seg)])
    lo, hi = bm.verts.new((0, 0, -h)), bm.verts.new((0, 0, h))
    def F(v, q): f = bm.faces.new(v); [setattr(l[uv], 'uv', c) for l, c in zip(f.loops, q)]
    for i in range(rings - 2):
        for j in range(seg): F((R[i][j], R[i][(j + 1) % seg], R[i + 1][(j + 1) % seg], R[i + 1][j]), ((j / seg, (i + 1) / rings), ((j + 1) / seg, (i + 1) / rings), ((j + 1) / seg, (i + 2) / rings), (j / seg, (i + 2) / rings)))
    for j in range(seg): F((R[0][(j + 1) % seg], R[0][j], lo), (((j + 1) / seg, 1 / rings), (j / seg, 1 / rings), (j / seg, 0))); F((R[-1][j], R[-1][(j + 1) % seg], hi), ((j / seg, 1 - 1 / rings), ((j + 1) / seg, 1 - 1 / rings), (j / seg, 1)))
    o = from_bm(bm, name)
    if wob: P = np.array([v.co for v in o.data.vertices]); Nn = np.array([v.normal for v in o.data.vertices]); P += Nn * wob(P)[:, None]; o.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); o.data.update()
    return put(o, c, rot)
def on_egg(th, z, r, h, k=.2, lift=0):
    """point and outward normal on an egg made by egg(); th in degrees (0 = right, -90 = to the camera), z -1..1"""
    def p(a, z): w = math.sqrt(max(0, 1 - z * z)) * (1 - k * z - .06 * z * z); return Vector((math.cos(a) * w * r, math.sin(a) * w * r, z * h))
    a = math.radians(th); q = p(a, z); n = (p(a + .01, z) - q).cross(p(a, min(.999, z + .01)) - q).normalized(); return q + n * lift, n
def spike(p, n, r, L, seg=6, name='spike'):
    """crystal: hexagonal prism with a pointed tip, standing on p along n"""
    bm = bmesh.new(); rg = [[bm.verts.new((math.cos(2 * math.pi * j / seg) * r * f, math.sin(2 * math.pi * j / seg) * r * f, z)) for j in range(seg)] for z, f in ((-.15 * L, .8), (L * .55, 1), )]; tip = bm.verts.new((r * .15, 0, L)); bm.faces.new(rg[0])
    for j in range(seg): bm.faces.new((rg[0][j], rg[0][(j + 1) % seg], rg[1][(j + 1) % seg], rg[1][j])); bm.faces.new((rg[1][j], rg[1][(j + 1) % seg], tip))
    o = from_bm(bm, name, False); o.data.transform(Matrix.Translation(p) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4()); return o

# ---------------------------------------------------------------- materials
class Mat:
    """Principled material with short node helpers. m.sock is any output socket."""
    def __init__(s, col='#ffffff', rough=.25, metal=0, coat=.6, emit=None, ek=0, spec=.5, sss=0, trans=0, ior=1.45, alpha=1, name='m'):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.b = next(n for n in s.nt.nodes if n.type == 'BSDF_PRINCIPLED'); I = s.b.inputs; I['Base Color'].default_value = lin(col); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
        I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .06; I['Specular IOR Level'].default_value = spec; I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior; I['Alpha'].default_value = alpha
        if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.4, .3, .3); I['Subsurface Scale'].default_value = .4
        if emit: I['Emission Color'].default_value = lin(emit); I['Emission Strength'].default_value = ek
    def n(s, t, props=None, **inp):
        k = s.nt.nodes.new('ShaderNode' + t)
        for a, v in (props or {}).items(): setattr(k, a, v)
        for a, v in inp.items(): s.set(k.inputs[int(a[1:])] if a[0] == '_' else k.inputs[a.replace('_', ' ')], v)
        return k
    def set(s, i, v):
        if hasattr(v, 'is_linked') and hasattr(v, 'node'): s.nt.links.new(v, i)
        elif isinstance(v, str): i.default_value = lin(v)
        else: i.default_value = v
    def to(s, name, v): s.set(s.b.inputs[name], v); return s
    def P(s): return s.n('TexCoord').outputs['Object']
    def uv(s, su=1, sv=1): return s.n('Mapping', _0=s.n('TexCoord').outputs['UV'], _3=(su, sv, 1)).outputs[0]
    def map(s, v, sc=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)): return s.n('Mapping', _0=v, _1=loc, _2=tuple(math.radians(a) for a in rot), _3=sc).outputs[0]
    def noise(s, v, sc=3, det=4, rough=.55, dist=0, col=False): k = s.n('TexNoise', Vector=v, Scale=sc, Detail=det, Roughness=rough, Distortion=dist); return k.outputs[1 if col else 0]
    def vor(s, v, sc=3, feat='F1', out='Distance', rnd=1): k = s.n('TexVoronoi', {'feature': feat}, Vector=v, Scale=sc, Randomness=rnd); return k.outputs[out]
    def wave(s, v, sc=2, dist=0, prof='SIN', typ='BANDS', dr='X', ds=1.0, phase=0): k = s.n('TexWave', {'wave_type': typ, 'wave_profile': prof, **({'bands_direction': dr} if typ == 'BANDS' else {'rings_direction': dr})}, Vector=v, Scale=sc, Distortion=dist, Detail=2, Detail_Scale=ds, Phase_Offset=phase); return k.outputs[1]
    def warp(s, v, sc=2, k=.3, det=3): c = s.noise(v, sc, det, col=True); d = s.n('VectorMath', {'operation': 'SUBTRACT'}, _0=c, _1=(.5, .5, .5)).outputs[0]; q = s.n('VectorMath', {'operation': 'SCALE'}, _0=d); q.inputs['Scale'].default_value = k; return s.n('VectorMath', {'operation': 'ADD'}, _0=v, _1=q.outputs[0]).outputs[0]
    def ramp(s, f, stops, mode='LINEAR'):
        k = s.n('ValToRGB', _0=f); e = k.color_ramp.elements; k.color_ramp.interpolation = mode
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = lin(c) if isinstance(c, str) else (c, c, c, 1)
        return k.outputs[0]
    def mix(s, a, b, f, mode='MIX'): k = s.n('MixRGB', {'blend_type': mode}, _0=f, _1=a, _2=b); return k.outputs[0]
    def math(s, op, a, b=0, clamp=False): return s.n('Math', {'operation': op, 'use_clamp': clamp}, _0=a, _1=b).outputs[0]
    def sep(s, v, i): return s.n('SeparateXYZ', _0=v).outputs[i]
    def rim(s, blend=.35): return s.n('LayerWeight', _0=blend).outputs[1]
    def bump(s, f, k=.3, d=.05): return s.n('Bump', Strength=k, Distance=d, Height=f).outputs[0]
    def glow(s, col, k): s.to('Emission Color', col); s.to('Emission Strength', k); return s

def toy(col, **k): k = {'rough': .22, 'coat': .8, 'spec': .5, **k}; return Mat(col, **k).m
def shaded(top, low, **k):
    """a toy colour that leans to a second, richer colour underneath: the painted look of a good icon"""
    m = Mat(top, **{'rough': .24, 'coat': .8, **k}); n = m.n('NewGeometry').outputs['Normal']; m.to('Base Color', m.ramp(m.math('MULTIPLY_ADD', m.sep(n, 2), .5), [(.0, low), (.55, top)])); f = m.nt.nodes[-1]
    for q in m.nt.nodes:
        if q.type == 'MATH' and q.operation == 'MULTIPLY_ADD': q.inputs[2].default_value = .5
    return m.m

# ---------------------------------------------------------------- render + ink
def render(path, samples=32, id_scale=3):
    """Beauty picture (float RGBA, straight alpha) and a map of ink groups. Returns (rgb, a, ids)."""
    s = bpy.context.scene; c = s.cycles; c.samples = samples
    try: c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    except Exception: c.use_denoising = False
    s.render.filepath = path + '_b.png'; s.render.image_settings.color_depth = '16'; bpy.ops.render.render(write_still=True); s.render.image_settings.color_depth = '8'
    b = bpy.data.images.load(path + '_b.png'); b.colorspace_settings.name = 'Non-Color'; w, h = b.size; px = np.empty(w * h * 4, np.float32); b.pixels.foreach_get(px); px = px.reshape(h, w, 4)[::-1].copy()
    # second pass: one flat colour per ink group, no smoothing, larger, so the line can be drawn cleanly
    groups = {}; m = Mat(coat=0); m.nt.nodes.clear(); em = m.n('Emission'); oi = m.n('ObjectInfo'); o = m.n('OutputMaterial'); m.nt.links.new(oi.outputs['Color'], em.inputs[0]); m.nt.links.new(em.outputs[0], o.inputs[0])
    for ob in s.objects:
        if ob.type != 'MESH': continue
        g = ob.get('ink', ob.name)
        if g == '': ob.hide_render = True; continue
        i = groups.setdefault(g, len(groups) + 1); ob.color = ((i % 8) / 8 + .1, (i // 8 % 8) / 8 + .1, (i // 64) / 8 + .1, 1)
    vl = bpy.context.view_layer; vl.material_override = m.m; c.samples = 1; c.use_denoising = False; fw = s.render.filter_size; c.pixel_filter_type = 'BOX'; c.filter_width = .01; s.render.resolution_percentage = 100 * id_scale; W = s.world; s.world = None
    s.render.filepath = path + '_i.png'; bpy.ops.render.render(write_still=True); i = np.asarray(Image.open(path + '_i.png').convert('RGBA')).astype(np.int32); ids = np.where(i[..., 3] > 127, (i[..., 0] // 4) * 65536 + (i[..., 1] // 4) * 256 + i[..., 2] // 4 + 1, 0)
    vl.material_override = None; s.world = W; s.render.resolution_percentage = 100
    for p in ('_b.png', '_i.png'): os.remove(path + p)
    return px[..., :3], px[..., 3], ids

def edt(m):
    """distance (in pixels) to the nearest True pixel; brute but quick enough (two parabola passes)"""
    h, w = m.shape; INF = 1e6; g = np.where(m, 0., INF)
    for r in range(1, h): g[r] = np.minimum(g[r], g[r - 1] + 1)
    for r in range(h - 2, -1, -1): g[r] = np.minimum(g[r], g[r + 1] + 1)
    g = np.minimum(g, 60); out = np.full_like(g, INF); g2 = g * g
    for d in range(-40, 41): sh = np.full_like(g2, INF); (sh.__setitem__((slice(None), slice(d, None)), g2[:, :w - d]) if d >= 0 else sh.__setitem__((slice(None), slice(None, d)), g2[:, -d:])); out = np.minimum(out, sh + d * d)
    return np.sqrt(out)
def shrink(a, k): h, w = a.shape[0] // k, a.shape[1] // k; return a[:h * k, :w * k].reshape(h, k, w, k, *a.shape[2:]).mean((1, 3))
def ink_masks(ids, outer, inner, k):
    """anti-aliased coverage of the outer edge (grown outwards) and of the lines between groups"""
    full = ids > 0; out = shrink(np.clip(outer * k - edt(full) + .5, 0, 1), k); e = np.zeros_like(full)
    for ax in (0, 1): d = np.zeros_like(full); q = np.diff(ids, axis=ax) != 0; both = (np.take(ids, range(ids.shape[ax] - 1), ax) > 0) & (np.take(ids, range(1, ids.shape[ax]), ax) > 0); q &= both; d[tuple(slice(0, -1) if i == ax else slice(None) for i in (0, 1))] = q; e |= d
    inn = shrink(np.clip(inner * k / 2 - edt(e) + .5, 0, 1), k) if inner and e.any() else np.zeros_like(out); return out, inn
def blur(a, r):
    x = np.arange(-int(r * 3) - 1, int(r * 3) + 2); g = np.exp(-x * x / (2 * r * r)); g /= g.sum(); n = len(x) // 2
    for ax in (0, 1): p = [(0, 0)] * a.ndim; p[ax] = (n, n); q = np.pad(a, p, mode='edge'); q = np.moveaxis(q, ax, 0); a = np.moveaxis(sum(g[i] * q[i:i + q.shape[0] - 2 * n] for i in range(len(x))), 0, ax)
    return a
def over(base, rgb, a): a = a[..., None] if a.ndim == 2 else a; return base * (1 - a) + np.asarray(rgb) * a
def hexf(h): h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h; return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def save(rgb, path, a=None):
    x = np.clip(rgb, 0, 1); im = np.concatenate([x, np.clip(a, 0, 1)[..., None]], -1) if a is not None else x; Image.fromarray((im * 255 + .5).astype(np.uint8)).save(path)
def ink_picture(path, samples=32, outer=9, inner=5, ink='#150C2B', pad=None):
    """icon: render, then the thick dark edge round everything and thinner lines between the parts. RGBA out."""
    k = 3; rgb, a, ids = render(path, samples, k); o, n = ink_masks(ids, outer, inner, k); I = hexf(ink); al = np.clip(a, 0, 1)[..., None]; rgb = grade(rgb); c = I * (1 - al) + rgb * al; c = c * (1 - n[..., None]) + I * n[..., None]; return c, np.maximum(o, a)
