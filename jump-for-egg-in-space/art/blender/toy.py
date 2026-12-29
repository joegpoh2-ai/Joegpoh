"""toy.py - headless Blender helpers: loft -> hi/lo -> UV atlas -> bake -> paint -> GLB.
Conventions: Blender Z up, characters face -Y (that becomes +Z in three.js). Units = metres.
A Part has a LOW mesh (shipped) and a HI mesh (only used to bake light and occlusion)."""
import bpy, bmesh, math, time, os, numpy as np
from mathutils import Vector, Matrix

PARTS = []

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.use_adaptive_sampling = False
    s.cycles.max_bounces = 3; s.cycles.diffuse_bounces = 2
    s.render.threads_mode = 'AUTO'
    return s

def link(me, name):
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o

def only(*obs, active=None):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]

def smooth(o):
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.update()

def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear(); old = o.data; o.data = me
    if not old.users: bpy.data.meshes.remove(old)
    return o

# ---------------------------------------------------------------- shapes
def superellipse(a, b, n, seg):
    """Rounded-rectangle ring, evenly spaced. n=2 ellipse, 3-4 'toy' rounded box, 6+ nearly square. Starts at the back (+Y)."""
    t = np.linspace(0, 2 * np.pi, 721)[:-1] + np.pi / 2
    c, s = np.cos(t), np.sin(t)
    x = np.sign(c) * np.abs(c) ** (2 / n) * a; y = np.sign(s) * np.abs(s) ** (2 / n) * b
    P = np.stack([x, y], 1); d = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1); L = np.r_[0, np.cumsum(d)]
    q = np.linspace(0, L[-1], seg + 1)[:-1]; P2 = np.vstack([P, P[:1]])
    return np.stack([np.interp(q, L, P2[:, k]) for k in (0, 1)], 1)

def catmull(K, m):
    """Smooth curve through key rows, m samples per span."""
    K = np.asarray(K, float); E = np.vstack([2 * K[0] - K[1], K, 2 * K[-1] - K[-2]]); out = []
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = E[i - 1:i + 3]
        for t in np.arange(m) / m:
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(E[-2]); return np.array(out)

def loft(name, keys, seg=16, sub=2, cap=(0.6, 0.6), capn=3, ref=(0, 1, 0)):
    """Tube through key rings (x, y, z, halfwidth, halfdepth, n). cap = end roundness as a share of the radius (0 = flat).
    ref = direction the ring's depth axis should point to. Makes clean quads and one UV strip with its seam at the back."""
    K = [list(k) for k in keys]; R = catmull(K, sub) if len(K) > 1 else np.array(K, float)
    R[:, 3:5] = np.maximum(R[:, 3:5], 1e-3); R[:, 5] = np.maximum(R[:, 5], 1.2)
    C = R[:, :3]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    rings = []
    def ring(c, t, a, b, n, s=1.0):
        r = np.asarray(ref, float); d = r - t * (r @ t)
        d /= np.linalg.norm(d); w = np.cross(d, t); p = superellipse(a, b, n, seg) * s
        rings.append(c + p[:, :1] * w + p[:, 1:] * d)
    a0, b0, n0 = R[0, 3:]; a1, b1, n1 = R[-1, 3:]
    if cap[0]:
        h = min(a0, b0) * cap[0]
        for i in range(1, capn + 1):
            q = i / (capn + 1) * math.pi / 2; k = 1 - (min(a0, b0) * (1 - math.sin(q))) * cap[0] / np.array([a0, b0])
            ring(C[0] - T[0] * h * math.cos(q), T[0], a0 * k[0], b0 * k[1], n0)
    for i in range(len(R)): ring(C[i], T[i], *R[i, 3:])
    if cap[1]:
        h = min(a1, b1) * cap[1]
        for i in range(capn, 0, -1):
            q = i / (capn + 1) * math.pi / 2; k = 1 - (min(a1, b1) * (1 - math.sin(q))) * cap[1] / np.array([a1, b1])
            ring(C[-1] + T[-1] * h * math.cos(q), T[-1], a1 * k[0], b1 * k[1], n1)
    V = np.vstack(rings); nr = len(rings)
    pole0 = C[0] - T[0] * (min(a0, b0) * cap[0] if cap[0] else 0); pole1 = C[-1] + T[-1] * (min(a1, b1) * cap[1] if cap[1] else 0)
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in V]; q0 = bm.verts.new(pole0); q1 = bm.verts.new(pole1)
    uvl = bm.loops.layers.uv.new('UVMap')
    circ = max(np.linalg.norm(np.roll(r, -1, 0) - r, axis=1).sum() for r in rings)
    vv = np.r_[0, np.cumsum([np.linalg.norm(rings[i + 1] - rings[i], axis=1).mean() for i in range(nr - 1)])]
    e0 = np.linalg.norm(rings[0] - pole0, axis=1).mean(); e1 = np.linalg.norm(rings[-1] - pole1, axis=1).mean()
    def face(v, uv):
        f = bm.faces.new(v); f.smooth = True
        for l, p in zip(f.loops, uv): l[uvl].uv = p
    U = lambda j: j / seg * circ
    for i in range(nr - 1):
        for j in range(seg):
            k = (j + 1) % seg
            face([vs[i * seg + j], vs[i * seg + k], vs[(i + 1) * seg + k], vs[(i + 1) * seg + j]], [(U(j), vv[i]), (U(j + 1), vv[i]), (U(j + 1), vv[i + 1]), (U(j), vv[i + 1])])
    for j in range(seg):
        k = (j + 1) % seg
        face([vs[k], vs[j], q0], [(U(j + 1), vv[0]), (U(j), vv[0]), (U(j + .5), vv[0] - e0)])
        m = (nr - 1) * seg; face([vs[m + j], vs[m + k], q1], [(U(j), vv[-1]), (U(j + 1), vv[-1]), (U(j + .5), vv[-1] + e1)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)

def ball(name, c, r, n=2.0, seg=16, rings=9, rot=None):
    """Super-ellipsoid. r = (rx, ry, rz); n>2 makes it boxier."""
    ks = []
    for i in range(1, rings + 1):
        q = math.pi * i / (rings + 1) ; z = math.copysign(abs(math.cos(q)) ** (2 / n), math.cos(q)); w = abs(math.sin(q)) ** (2 / n)
        ks.append((0, 0, z * r[2], r[0] * w, r[1] * w, n))
    o = loft(name, ks, seg=seg, sub=1, cap=(0, 0)); me = o.data
    me.vertices[-2].co.z = r[2]; me.vertices[-1].co.z = -r[2]
    M = Matrix.Translation(c) @ (rot.to_4x4() if rot else Matrix()); me.transform(M); return o

def join(name, obs):
    only(*obs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o

def star(name, c, r, depth, inner=0.55, pts=5, bevel=0.03, rot=None):
    bm = bmesh.new(); L = pts * 2
    v = [bm.verts.new((math.cos(math.pi / 2 + i * math.pi / pts) * (r if i % 2 == 0 else r * inner), -depth / 2, math.sin(math.pi / 2 + i * math.pi / pts) * (r if i % 2 == 0 else r * inner))) for i in range(L)]
    f = bm.faces.new(v); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[x for x in e['geom'] if isinstance(x, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', profile=0.6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation(c) @ (rot.to_4x4() if rot else Matrix())); o = link(me, name); smooth(o); return o

def cut(o, cutters, solver='EXACT'):
    """Boolean difference, then the cutters are removed."""
    for c in cutters:
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = c; m.solver = solver
    apply_mods(o)
    for c in cutters: bpy.data.objects.remove(c, do_unlink=True)
    return o

def bevel(o, w, seg=2, angle=30):
    m = o.modifiers.new('v', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle); m.harden_normals = False
    apply_mods(o); smooth(o); return o

def fuse(name, obs, voxel=0.02, smooth_it=8, tris=3000):
    """Melt overlapping shapes into one skin (voxel remesh + smooth). Returns (low, hi)."""
    hi = join(name + '_hi', obs)
    m = hi.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True
    m = hi.modifiers.new('s', 'SMOOTH'); m.factor = 0.5; m.iterations = smooth_it
    apply_mods(hi); smooth(hi); lo = link(hi.data.copy(), name)
    m = lo.modifiers.new('d', 'DECIMATE'); lo.data.calc_loop_triangles(); m.ratio = min(1, tris / len(lo.data.loop_triangles)); m.use_symmetry = True; m.symmetry_axis = 'X'
    apply_mods(lo); smooth(lo); return lo, hi

def displace(o, fn):
    """fn(P, N) -> signed height in metres, along the normal."""
    me = o.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); N = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', P); me.vertices.foreach_get('normal', N); P = P.reshape(-1, 3); N = N.reshape(-1, 3)
    P = P + N * fn(P, N)[:, None]; me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.update()

def tris(o): o.data.calc_loop_triangles(); return len(o.data.loop_triangles)

# ---------------------------------------------------------------- parts
class Part:
    def __init__(s, lo, bone, paint, hi=None, fold=None, mirror=False, texel=1.0, uv='keep', hisub=2, ao=1.0, lit=1.0):
        """bone: name, or fn(P)->{bone: weights}. paint: rgb hex or fn(P, N)->rgb (0..1 sRGB). fold: fn(P,N)->height.
        mirror: a copy flipped in X shares the same texels. texel: relative texture density.
        ao: occlusion strength, number or fn(P) (turn it down where two pieces of the same garment overlap).
        lit: soft-light strength. Use ao/lit of .3-.6 on arms: rest-pose shade looks wrong once the limb swings overhead."""
        s.lo, s.bone, s.paint, s.mirror, s.texel, s.ao, s.lit = lo, bone, paint, mirror, texel, ao, lit; s.name = lo.name
        if uv == 'smart' or not lo.data.uv_layers:
            only(lo); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0); bpy.ops.object.mode_set(mode='OBJECT')
        if hi is None:
            hi = link(lo.data.copy(), lo.name + '_hi'); m = hi.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = hisub; apply_mods(hi); smooth(hi)
        if fold: displace(hi, fold); displace(lo, fold)
        s.hi = hi; s.hiM = s.loM = None; PARTS.append(s)

# ---------------------------------------------------------------- UV atlas
def pack(size, margin_px=4):
    lows = [p.lo for p in PARTS]
    for p in PARTS:                       # one atlas scale: UV area == surface area * texel^2
        me = p.lo.data; me.uv_layers[0].name = 'UVMap'; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        me.calc_loop_triangles(); T = np.array([t.loops[:] for t in me.loop_triangles]); A = sum(t.area for t in me.loop_triangles)
        a, b, c = uv[T[:, 0]], uv[T[:, 1]], uv[T[:, 2]]; d1, d2 = b - a, c - a; ua = 0.5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum()
        uv *= math.sqrt(A / max(ua, 1e-9)) * p.texel * 0.05; me.uv_layers[0].data.foreach_set('uv', uv.ravel())
    only(*lows); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin_px / size, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- drop faces that can never be seen
def cull(parts, dist=.22, rays=26):
    """Deletes low faces buried inside other shapes that move with the SAME bone (hair roots, sleeve ends, sole tops...)."""
    from mathutils.bvhtree import BVHTree
    k = np.arange(rays) + .5; ph = np.arccos(1 - k / rays); th = math.pi * (1 + 5 ** .5) * k; H = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); n0 = n1 = 0
    groups = {}
    for p in parts: groups.setdefault(p.bone if isinstance(p.bone, str) else id(p), []).append(p)
    for ps in groups.values():
        if len(ps) < 2: continue
        vs, fs = [], []
        for p in ps:
            for sx in ((1, -1) if p.mirror else (1,)):
                o = len(vs); vs += [Vector((v.co.x * sx, v.co.y, v.co.z)) for v in p.lo.data.vertices]; fs += [[i + o for i in f.vertices] for f in p.lo.data.polygons]
        bv = BVHTree.FromPolygons(vs, fs)
        for p in ps:
            me = p.lo.data; dead = []
            for f in me.polygons:
                n0 += 1; N = f.normal; q = N.to_track_quat('Z', 'Y'); D = [q @ Vector(h) for h in H]; pts = [f.center] + [f.center.lerp(me.vertices[i].co, .85) for i in f.vertices]
                if all(bv.ray_cast(c + N * .0015, d, dist)[0] is not None for c in pts for d in D): dead.append(f.index)
            if dead:
                n1 += len(dead); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES'); bm.to_mesh(me); bm.free()
    return n1, n0

# ---------------------------------------------------------------- bake
def raster(size, ss_=2):
    """Exact rest position / normal / convexity / part id per texel, straight from the UVs (no renderer). ss_ = supersampling for crisp, anti-aliased paint."""
    R = size * ss_; out = {'pos': np.zeros((R, R, 3), np.float32), 'nor': np.zeros((R, R, 3), np.float32), 'edge': np.zeros((R, R, 1), np.float32), 'id': np.full((R, R), -1, np.int32)}
    for pi, p in enumerate(PARTS):
        me = p.lo.data; me.calc_loop_triangles(); nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); no = np.empty(nv * 3, np.float32); me.vertices.foreach_get('normal', no); no = no.reshape(-1, 3)
        ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2); acc = np.zeros(nv); cnt = np.zeros(nv)
        for a, b in (ed.T, ed.T[::-1]): d = co[a] - co[b]; L = np.linalg.norm(d, axis=1) + 1e-9; np.add.at(acc, a, (d * no[a]).sum(1) / L); np.add.at(cnt, a, 1)
        cv = (acc / np.maximum(cnt, 1)).astype(np.float32)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * R
        cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
        for t in me.loop_triangles:
            l = list(t.loops); v = list(t.vertices); A, B, C = uv[l[0]], uv[l[1]], uv[l[2]]; x0, y0 = np.floor(np.minimum(np.minimum(A, B), C) - .5).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(A, B), C) + .5).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); X, Y = np.meshgrid(np.arange(x0, min(x1, R)) + .5, np.arange(y0, min(y1, R)) + .5); de = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
            if abs(de) < 1e-9 or not X.size: continue
            w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / de; w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / de; w0 = 1 - w1 - w2; m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not m.any(): continue
            iy, ix = Y[m].astype(int), X[m].astype(int); w = np.stack([w0[m], w1[m], w2[m]], 1).astype(np.float32); out['pos'][iy, ix] = w @ co[v]; out['nor'][iy, ix] = w @ cn[l]; out['edge'][iy, ix, 0] = w @ cv[v]; out['id'][iy, ix] = pi
    out['nor'] /= np.maximum(np.linalg.norm(out['nor'], axis=-1, keepdims=True), 1e-6); return out

def bake(size, ao_samples=48, light_samples=48, ao_dist=0.35, extrude=0.03, ss_=2):
    """Cycles hi -> lo bakes of occlusion and soft sky light (one pair per part), plus the raster maps."""
    s = bpy.context.scene; tm = {}; t = time.time(); out = raster(size, ss_); tm['raster'] = time.time() - t; out['ss'] = ss_
    W = bpy.data.worlds.new('W'); s.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    if not any(n.type == 'OUTPUT_WORLD' and n.inputs[0].is_linked for n in nt.nodes): nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
    e = cr.color_ramp.elements; e[0].position = 0.0; e[0].color = (.30, .27, .33, 1); e[1].position = 1.0; e[1].color = (1.35, 1.33, 1.30, 1); q = e.new(0.5); q.color = (.62, .64, .72, 1)
    W.light_settings.distance = ao_dist
    white = bpy.data.materials.new('white'); white.use_nodes = True; b = [n for n in white.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value = (.8, .8, .8, 1); b.inputs['Roughness'].default_value = 1
    target = bpy.data.materials.new('target'); target.use_nodes = True; tgt = target.node_tree.nodes.new('ShaderNodeTexImage'); target.node_tree.nodes.active = tgt
    img = bpy.data.images.new('bake', size, size, alpha=True, float_buffer=True, is_data=True); tgt.image = img
    for k in ('ao', 'light'): out[k] = np.zeros((size, size, 3), np.float32)
    out['hit'] = np.zeros((size, size), bool); buf = np.empty(size * size * 4, np.float32)
    for p in PARTS:                                   # mirrored copies only cast occlusion
        if p.mirror: me = p.hi.data.copy(); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals(); p.hiM = link(me, p.name + '_hiM')
        for o in (p.hi, p.hiM): 
            if o: o.data.materials.clear(); o.data.materials.append(white)
        p.lo.data.materials.clear(); p.lo.data.materials.append(target); p.lo.hide_render = True
    for p in PARTS:
        p.lo.hide_render = False; only(p.hi, p.lo, active=p.lo)
        for k, typ, n, kw in (('ao', 'AO', ao_samples, {}), ('light', 'DIFFUSE', light_samples, dict(pass_filter={'DIRECT', 'INDIRECT'}))):
            t = time.time(); s.cycles.samples = n
            bpy.ops.object.bake(type=typ, margin=0, use_clear=True, use_selected_to_active=True, cage_extrusion=extrude, max_ray_distance=extrude * 2.5, target='IMAGE_TEXTURES', **kw)
            img.pixels.foreach_get(buf); a = buf.reshape(size, size, 4); m = a[..., 3] > .5; out[k][m] = a[m][:, :3]; out['hit'] |= m; tm[k] = tm.get(k, 0) + time.time() - t
        p.lo.hide_render = True
    out['time'] = tm; return out

# ---------------------------------------------------------------- numpy painting
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mixc(base, col, k): return base + (hexc(col) if isinstance(col, str) else col) - 0 * base if k is None else base * (1 - k[..., None]) + (hexc(col) if isinstance(col, str) else col) * k[..., None]
def fill(P, col): return np.tile(hexc(col), (len(P), 1))

def blur(img, mask, r=1):
    """Noise clean-up that never reads across an island border."""
    acc = np.zeros_like(img); w = np.zeros(mask.shape, np.float32); m = mask.astype(np.float32)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            k = math.exp(-(dx * dx + dy * dy) / (r * r + .5)); mm = np.roll(m, (dy, dx), (0, 1)) * k; acc += np.roll(img, (dy, dx), (0, 1)) * mm[..., None]; w += mm
    return np.where(mask[..., None], acc / np.maximum(w, 1e-6)[..., None], img)

def dilate(img, mask, it=16):
    img = img.copy(); mask = mask.copy()
    for _ in range(it):
        acc = np.zeros_like(img); w = np.zeros(mask.shape, np.float32)
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            mm = np.roll(mask, d, (0, 1)); acc += np.roll(img, d, (0, 1)) * mm[..., None]; w += mm
        n = (~mask) & (w > 0); img[n] = acc[n] / w[n][:, None]; mask |= n
    return img

def down(a, m, k): # masked box downsample
    n = a.shape[0] // k; w = m.astype(np.float32).reshape(n, k, n, k).sum((1, 3)); c = (a * m[..., None]).reshape(n, k, n, k, -1).sum((1, 3)); return c / np.maximum(w, 1e-6)[..., None], w > 0

def compose(B, shadow='#7a3fa8', ao_gain=1.0, light_gain=0.55, edge_gain=0.45):
    """albedo(position) x hue-shifted occlusion x soft top light + worn-edge highlight. sRGB in, sRGB out."""
    ids = B['id']; alb = np.zeros(ids.shape + (3,), np.float32) + .5; aow = np.ones(ids.shape + (2,), np.float32)
    for i, p in enumerate(PARTS):
        m = ids == i
        if m.any(): P, N = B['pos'][m], B['nor'][m]; alb[m] = np.clip(fill(P, p.paint) if isinstance(p.paint, str) else p.paint(P, N), 0, 1); aow[m] = np.stack([p.ao(P) if callable(p.ao) else np.full(len(P), p.ao), np.full(len(P), p.lit)], 1)
    M = ids >= 0; aow = down(aow, M, B['ss'])[0]; alb, mask = down(alb, M, B['ss']); ed, _ = down(B['edge'], M, B['ss']); hit = B['hit']
    ao = dilate(blur(B['ao'], hit, 2), hit, 6)[..., 0]; li = dilate(blur(B['light'], hit, 2), hit, 6).mean(-1); ed = blur(ed, mask, 1)[..., 0]
    a = np.clip(1 - (1 - ss(0.0, 0.95, ao)) * ao_gain * aow[..., 0], 0, 1)[..., None]
    # occluded colour = the same hue, more saturated, pushed toward the shadow tint (never grey)
    deep = alb * alb * 0.55 + alb * hexc(shadow) * 0.35; c = deep * (1 - a) + alb * a
    ref = np.median(li[mask & (ao > .5)]); k = np.clip(li / ref, .45, 1.6)[..., None]; c = c * (1 + (k - 1) * light_gain * aow[..., 1:])
    e = np.clip((ed - .22) * 2.2, 0, 1)[..., None] * a; c = c + (1 - c) * e * edge_gain
    B['albedo'] = alb; return dilate(np.clip(c, 0, 1), mask), mask

def save_png(a, path):
    from PIL import Image
    Image.fromarray((np.clip(a[::-1], 0, 1) * 255 + .5).astype(np.uint8)).save(path)   # row 0 = top, as glTF expects

# ---------------------------------------------------------------- final mesh + export
def finish(name, parts, arm=None):
    """Joins the low parts (with mirrored copies) into ONE mesh with one material; skins it when arm is given."""
    obs = []; sw = lambda b: (b[:-2] + '.R' if b.endswith('.L') else b)
    mat = bpy.data.materials.get('atlas') or bpy.data.materials.new('atlas')
    for p in parts:
        P = np.array([v.co for v in p.lo.data.vertices]); W = {p.bone: np.ones(len(P))} if isinstance(p.bone, str) else p.bone(P)
        for flip in ((False, True) if p.mirror else (False,)):
            me = p.lo.data.copy(); o = link(me, p.name + ('_m' if flip else '_x'))
            if flip: me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals()
            me.materials.clear(); me.materials.append(mat); o.hide_render = False
            if arm:
                for b, w in W.items():
                    g = o.vertex_groups.new(name=sw(b) if flip else b)
                    for i, x in enumerate(w):
                        if x > .004: g.add([i], float(x), 'REPLACE')
            obs.append(o)
    o = join(name, obs)
    if arm:
        m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm; o.parent = arm
    return o

def export(path, obs, anim=False):
    only(*obs); t = time.time()
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_texcoords=True, export_normals=True,
        export_tangents=False, export_materials='EXPORT', export_vertex_color='NONE', export_animations=anim,
        **(dict(export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_step=2, export_optimize_animation_size=True, export_skins=True, export_def_bones=True) if anim else {}))
    return os.path.getsize(path), time.time() - t
