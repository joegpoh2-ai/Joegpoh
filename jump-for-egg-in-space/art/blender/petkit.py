"""petkit.py - everything that turns a short body recipe into a game pet. Used by pets.py (set A) and by the next sets.

HOW TO ADD A BODY (about 30-60 lines, see pets.py for six examples)
  1. p = Pet('cat', bones={...pivots...}, face=dict(eye=(x, z, half_size), mouth=(z, half_width), cheek=(x, z, r)), walk='walk')
     Work in metres, Blender axes: faces -Y, left is +X, stands on z = 0, about 0.9-1.1 tall. Bones you do not list keep a sensible default.
  2. p.blob(shape, 'bone') for every soft mass. Shapes: toy.loft, toy.ball, rock, leaf, slab. Masses of different bones may overlap freely.
     p.skin(paint, tris=1700)  melts all blobs into ONE seamless skin and works out the bone weights by itself (each vertex follows the
     blob it lies closest to, blended over `soft` metres). mirror=True models only the left half: half the texels, perfect symmetry.
  3. p.add(shape, 'bone', paint, piece=None) for crisp extras (nose, claws, ears). piece='ears' makes it a separate node the game can leave out
     (`without: ['ears']`) so a rarer pet can swap it for an add-on.
  4. p.anchor(hat=..., horn=..., wing=..., neck=..., back=..., tail=..., eyes=...) says where add-ons go. (pos, euler degrees, scale)
     With anchors set, EVERY add-on fits the new body at once.
  5. Add-ons: a = Addon('crown', anchor='hat', bone='head'); a.add(shape, None, paint). Model it round the origin; pair=True = one side only,
     the game mirrors it. bone='wing' gives it its own flapping bone.
  Quick loops: --uv (does it fit the atlas?), --draft (4 samples, stays in art/build), --anchors (moves add-on sockets, no bake), --nobake (new clips on the meshes and atlas of the last bake).
  6. build_all(name, size, spp) bakes, writes art/build/<set>/, packs into assets/ and refreshes the BODIES/PARTS tables in src/pets-material.js.

PAINT returns ZONES, not colours: an array (n, 4) = weight of colour 1, 2, 3 and a value v (1 = the colour itself, .4 = deep shade of it, 1.25 = lit).
  c = zone(P, 1); c = to(c, 2, mask); c = val(c, .8, mask)
The atlas stores  weight * light  in R, G, B; src/pets-material.js mixes the pet's own three colours back in.
"""
import sys, os, json, math, time, shutil, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toy
from toy import *
from mathutils import Euler, Quaternion, Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..', '..'))
NM = os.environ.get('NM', '/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/node_modules')
BONES = ['root', 'body', 'head', 'earL', 'earR', 'tail1', 'tail2', 'limbL', 'limbR']
PARENT = {'root': None, 'body': 'root', 'head': 'body', 'earL': 'head', 'earR': 'head', 'tail1': 'body', 'tail2': 'tail1', 'limbL': 'root', 'limbR': 'root'}
PIVOT = {'root': (0, 0, 0), 'body': (0, .05, .22), 'head': (0, -.03, .48), 'earL': (.16, 0, .82), 'earR': (-.16, 0, .82), 'tail1': (0, .24, .28), 'tail2': (0, .40, .30), 'limbL': (.13, 0, .22), 'limbR': (-.13, 0, .22)}
PETS, ADDONS = [], []
FULL = 0.70                     # atlas level that means "exactly the chosen colour"; above it = highlight, below = shade (same number in the shader)

def swap(b): return b[:-1] + 'R' if b in ('earL', 'limbL', 'wingL') else b[:-1] + 'L' if b in ('earR', 'limbR', 'wingR') else b
def rot(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()
def move(o, c=(0, 0, 0), r=None, s=(1, 1, 1)):
    s = (s, s, s) if np.isscalar(s) else s
    o.data.transform(Matrix.Translation(c) @ (r.to_4x4() if r else Matrix()) @ Matrix.Diagonal((*s, 1))); return o
def flipx(o):
    o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals(); return o
def copy(o, name=None): return link(o.data.copy(), name or o.name + '_c')

# ---------------------------------------------------------------- zone painting
def _z(k): return np.array({1: (1, 0, 0, 1), 2: (0, 1, 0, 1), 3: (0, 0, 1, 1)}[k], np.float32) if np.isscalar(k) else np.asarray(k, np.float32)
def zone(P, k=1, v=1.0): c = np.tile(_z(k), (len(P), 1)); c[:, 3] *= v; return c
def to(c, k, m, v=None):
    z = _z(k).copy()
    if v is not None: z[3] = v
    m = np.clip(np.asarray(m, np.float32), 0, 1)[:, None]; return c * (1 - m) + z * m
def val(c, f, m=1.0): c = c.copy(); c[:, 3] *= 1 + (f - 1) * np.clip(m, 0, 1); return c
def oval(u, v, a, b): return np.sqrt((u / a) ** 2 + (v / b) ** 2)
def inside(d, e=.03): return 1 - ss(1 - e, 1 + e, d)         # crisp mask of an oval() field
def zig(u, amp, n): return amp * (np.abs((u * n) % 1 - .5) * 4 - 1)     # the shell-crack zigzag
def line(d, w): return 1 - ss(w * .6, w * 1.4, np.abs(d))
def mottle(P, f=7, seed=0):  # slow, soft unevenness, -1..1
    x, y, z = P.T; s = seed * 1.7
    return (np.sin(x * f + 2.1 * np.sin(z * f * .7 + s) + s) + np.sin(y * f * 1.1 + 1.7 * np.sin(x * f * .8 + s * 2)) + np.sin(z * f * .9 + 1.9 * np.sin(y * f * .6 - s))) / 3
def coat(c, P, lo=.0, hi=1.0, k=.10):  # hand-painted top-light and a little life in every flat area
    t = ss(lo, hi, P[:, 2]); c = c.copy(); c[:, 3] *= .90 + .16 * t + k * .5 * mottle(P); return c

def chips(P, seed, n=26, r=(.010, .030), box=None):
    """Irregular pock marks: n random spots of random size and squash on the surface. Returns a mask."""
    rg = np.random.default_rng(seed); lo, hi = P.min(0), P.max(0); m = np.zeros(len(P), np.float32)
    for q in P[rg.integers(0, len(P), n)]:
        a = rg.uniform(*r) * rg.uniform(.6, 1); d = (P - q) * rg.uniform(.7, 1.5, 3); w = np.linalg.norm(d, axis=1) / a; m = np.maximum(m, 1 - ss(.86, 1.0, w))
    return m
# ---------------------------------------------------------------- extra shapes
def lowhi(hi, n, mirror=False, name=None):
    """hi -> (lo, hi) by decimation. The low mesh later borrows the smooth normals of hi, so few triangles still look round."""
    smooth(hi); lo = link(hi.data.copy(), name or hi.name.replace('_hi', '')); lo.data.calc_loop_triangles()
    m = lo.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, n / len(lo.data.loop_triangles)); apply_mods(lo); smooth(lo); return lo, hi
def rock(name, c, r, seed=1, cuts=16, soft=5, keep=.80, n=220, r_=None, planes=()):
    """Chunk of stone: a ball sliced by planes, corners worn round. Returns (lo, hi)."""
    rg = np.random.default_rng(seed); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1); o = bpy.context.object; o.name = name + '_hi'
    P = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); D = []
    k = np.arange(cuts) + .5; ph = np.arccos(1 - 2 * k / cuts); th = math.pi * (1 + 5 ** .5) * k + rg.uniform(0, 6)
    for a, b in zip(ph + rg.normal(0, .16, cuts), th + rg.normal(0, .22, cuts)): D.append((np.array([math.cos(b) * math.sin(a), math.sin(b) * math.sin(a), math.cos(a)]), rg.uniform(keep - .06, keep + .07)))
    D += [(np.array(d, float) / np.linalg.norm(d), h) for d, h in planes]
    for _ in range(3):
        for d, h in D: q = P @ d - h; P = P - np.outer(np.maximum(q, 0), d)
    o.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = soft; apply_mods(o)
    move(o, c, r_, r); return lowhi(o, n, name=name)
def leaf(name, pts, w, t, seg=10, sub=3, side=(1, 0, 0), n=2.2, face=None):
    """Flat, plump blade (ear, feather, petal, fin) along pts. w, t = lists of half-width and half-thickness. side = direction of the width,
    or face = direction the flat side looks at."""
    sd = np.asarray(side, float); K = []
    A = np.asarray(pts, float); T = np.gradient(A, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.asarray(face, float) if face is not None else np.cross(T[len(T) // 2], sd); w, t = [np.interp(np.linspace(0, 1, len(A)), np.linspace(0, 1, len(q)), q) for q in (w, t)]
    K = [(*p, a, b, n) for p, a, b in zip(A, w, t)]
    if w[-1] > 1.5 * t[-1]:                                       # wide tip: finish it with a round nose instead of a flat cut
        u = A[-1] - A[-2]; u /= np.linalg.norm(u); K += [(*(A[-1] + u * w[-1] * h), w[-1] * k, t[-1] * q, n) for h, k, q in ((.42, .84, .95), (.72, .50, .80))]
    return loft(name, K, seg=seg, sub=sub, cap=(.7, .9), capn=2, ref=tuple(ref))
def slab(name, pts, depth, bev=.012, seg=2):
    """Extruded outline in XZ (list of (x, z)), centred on y = 0, with rounded edges."""
    bm = bmesh.new(); v = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]; f = bm.faces.new(v)
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[x for x in e['geom'] if isinstance(x, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); ed = [x for x in bm.edges if abs(x.verts[0].co.y - x.verts[1].co.y) < 1e-6]
    bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=seg, affect='EDGES', profile=.6); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); smooth(o); return o
def ring(name, R, r, seg=20, rs=8, n=2.0, wob=None, squash=1.0):
    """Torus round z. R = (rx, ry). wob(angle) -> (dr, dz)."""
    bm = bmesh.new(); vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; d, h = wob(a) if wob else (0, 0)
        p = superellipse(r, r * squash, n, rs); vs.append([bm.verts.new(((R[0] + d + q[0]) * math.sin(a), -(R[1] + d + q[0]) * math.cos(a), q[1] + h)) for q in p])
    for i in range(seg):
        for j in range(rs): bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % rs], vs[i][(j + 1) % rs])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)
def bend(o, fn):
    """Moves every vertex: fn(P) -> P."""
    me = o.data; P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = fn(P.reshape(-1, 3)); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.update(); return o

def half(o):
    """Keeps x >= 0 with a clean edge exactly on the middle."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True, dist=1e-5); bm.to_mesh(o.data); bm.free(); smooth(o); return o

# ---------------------------------------------------------------- recipes
def unwrap(o, angle=80):
    """Fewer, larger islands than the toolkit's default: fewer split vertices, less wasted atlas. Fine here because paint comes from 3D positions."""
    only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0); bpy.ops.object.mode_set(mode='OBJECT')
class Pet:
    def __init__(s, name, bones={}, face=None, walk='walk', parent={}, mat={}):
        s.name, s.face, s.walk, s.parent, s.mat = name, face, walk, parent, mat; s.blobs = []; s.parts = []; s.anchors = {}; s.skin_part = None
        s.bones = dict(PIVOT); s.bones.update(bones)
        for a, b in (('earL', 'earR'), ('limbL', 'limbR')):
            if a in bones and b not in bones: s.bones[b] = (-bones[a][0], *bones[a][1:])
        PETS.append(s)
    def blob(s, o, bone): s.blobs.append((o, bone)); return o
    def pair(s, fn, bone):
        """fn() builds the left shape; the right one is its mirror image."""
        a = fn(); s.blob(a, bone); s.blob(flipx(copy(a)), swap(bone) if isinstance(bone, str) else (lambda P: {swap(k): w for k, w in bone(P * np.array([-1, 1, 1])).items()}))
    def skin(s, paint, tris=1700, voxel=.013, smooth_it=8, soft=.045, mirror=True, detail=None, texel=1.0, ao=1.0, lit=1.0):
        src = {}                                            # signed distance to every bone's own mass -> weights
        for i, (o, b) in enumerate(s.blobs):
            o.data.calc_loop_triangles(); bv = BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [t.vertices[:] for t in o.data.loop_triangles]); src.setdefault(b if isinstance(b, str) else i, (b, []))[1].append(bv)
        def weights(P):
            W = {}; tot = np.zeros(len(P))
            for b, bvs in src.values():
                d = np.full(len(P), 9.0)
                for bv in bvs:
                    for i, p in enumerate(P):
                        q, n, _, l = bv.find_nearest(Vector(p)); e = -l if (Vector(p) - q).dot(n) < 0 else l
                        if e < d[i]: d[i] = e
                w = np.exp(-np.clip(d, -soft * 3, 9) / soft * 1.6)
                for k, x in ({b: np.ones(len(P))} if isinstance(b, str) else b(P)).items(): W[k] = W.get(k, 0) + w * x; tot += w * x
            return {k: w / tot for k, w in W.items()}
        hi = join(s.name + '_skin_hi', [o for o, _ in s.blobs]); m = hi.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True
        m = hi.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = smooth_it; apply_mods(hi)
        if mirror: half(hi)
        lo, hi = lowhi(hi, tris / (2 if mirror else 1))
        if mirror:
            bm = bmesh.new(); bm.from_mesh(lo.data)
            for e in bm.edges:
                if e.is_boundary:
                    for v in e.verts: v.co.x = 0
            bm.to_mesh(lo.data); bm.free()
        if detail: displace(hi, detail)
        p = Part(lo, weights, paint, hi=hi, mirror=mirror, uv='smart', texel=texel, ao=ao, lit=lit); p.is_face = True; unwrap(p.lo, 74); s._own(p); s.skin_part = p; return p
    def _own(s, p, piece=None): p.pet = s; p.piece = piece; p.is_face = getattr(p, 'is_face', False); s.parts.append(p); return p
    def add(s, o, bone, paint, piece=None, hi=None, mirror=False, texel=1.0, face=False, ao=1.0, lit=1.0, uv='keep', fold=None, hisub=2, tris=None):
        """o: object, or the (lo, hi) pair that rock()/lowhi()/fuse() return. tris: thin the shape out to that many triangles (it keeps its smooth look)."""
        if tris and not isinstance(o, tuple): m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1; apply_mods(o); o.name += '_hi'; o = lowhi(o, tris)
        if isinstance(o, tuple): o, hi = o; uv = 'smart'
        p = Part(o, bone, paint, hi=hi, mirror=mirror, texel=texel, ao=ao, lit=lit, uv=uv, fold=fold, hisub=hisub); p.is_face = face
        if uv == 'smart': unwrap(p.lo)
        return s._own(p, piece)
    def anchor(s, **k):
        for n, a in k.items():
            pos, eul, sc = (list(a) + [(0, 0, 0), 1])[:3] if not np.isscalar(a[0]) else (a, (0, 0, 0), 1)
            s.anchors[n] = (pos, eul, sc)

class Addon(Pet):
    def __init__(s, name, anchor, bone='head', pair=False):
        s.name, s.at, s.bone, s.is_pair = name, anchor, bone, pair; s.parts = []; s.blobs = []; ADDONS.append(s)

# ---------------------------------------------------------------- light
def cull_pet(p):
    """Deletes hidden faces of the crisp extras. The skin is never touched, so leaving a piece out can not open a hole."""
    from mathutils.bvhtree import BVHTree; n = 0; k = np.arange(20) + .5; ph = np.arccos(1 - k / 20); th = math.pi * (1 + 5 ** .5) * k; H = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
    vs, fs = [], []
    for q in p.parts:
        if q.piece: continue
        for sx in ((1, -1) if q.mirror else (1,)): o = len(vs); vs += [Vector((v.co.x * sx, v.co.y, v.co.z)) for v in q.lo.data.vertices]; fs += [[i + o for i in f.vertices] for f in q.lo.data.polygons]
    if not fs: return 0
    bv = BVHTree.FromPolygons(vs, fs)
    for q in p.parts:
        if q is getattr(p, 'skin_part', None): continue
        me = q.lo.data; dead = []
        for f in me.polygons:
            N = f.normal; t = N.to_track_quat('Z', 'Y'); D = [t @ Vector(h) for h in H]; pts = [f.center] + [f.center.lerp(me.vertices[i].co, .9) for i in f.vertices]
            if all(bv.ray_cast(c + N * .0015, d, .25)[0] is not None for c in pts for d in D): dead.append(f.index)
        if dead and len(dead) < len(me.polygons):
            n += len(dead); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES'); bm.to_mesh(me); bm.free()
    return n

def pack_tight(size, margin_px=3.2):
    """toy.pack sizes the islands; then repack with the ADD margin, which wastes far less room (68 % used instead of 42 %)."""
    pack(size, 3); lows = [p.lo for p in PARTS]
    def area(): 
        t = 0
        for o in lows:
            me = o.data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); me.calc_loop_triangles(); T = np.array([q.loops[:] for q in me.loop_triangles]); a, b, c = uv[T[:, 0]], uv[T[:, 1]], uv[T[:, 2]]; d1, d2 = b - a, c - a; t += .5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum()
        return t
    k = 1.30                                                       # the packer scales everything up by about this much, margins included
    for _ in range(2):
        a0 = area(); only(*lows); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='ADD', margin=margin_px / 2 / size / k, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT'); k = math.sqrt(area() / a0)
    print('atlas scale', round(k, 3))
def bake_apart(size, spp):
    """toy.bake, one asset at a time with everything else switched off: they can not shade each other and Cycles only syncs a few objects."""
    ALL = PARTS[:]; out = None
    for p in ALL: p.lo.hide_render = p.hi.hide_render = True
    for a in PETS + ADDONS:
        PARTS[:] = a.parts
        for p in a.parts: p.hi.hide_render = False
        B = bake(size, spp, spp, ao_dist=.32)
        for p in a.parts:
            p.hi.hide_render = True
            if p.hiM: bpy.data.objects.remove(p.hiM, do_unlink=True); p.hiM = None
        for im in [i for i in bpy.data.images if i.name.startswith('bake')]: bpy.data.images.remove(im)
        ix = np.array([ALL.index(p) for p in a.parts] + [-1], np.int32); m = B['id'] >= 0; h = B['hit']
        if out is None: out = B; out['id'] = ix[B['id']]; continue
        for k in ('pos', 'nor', 'edge'): out[k][m] = B[k][m]
        out['id'][m] = ix[B['id'][m]]; out['hit'] |= h
        for k in ('ao', 'light'): out[k][h] = B[k][h]
    PARTS[:] = ALL; return out
def compose_zones(B, light_gain=.62, edge_gain=.20):
    ids = B['id']; col = np.zeros(ids.shape + (4,), np.float32); aow = np.ones(ids.shape + (2,), np.float32)
    for i, p in enumerate(PARTS):
        m = ids == i
        if not m.any(): continue
        P, N = B['pos'][m], B['nor'][m]; c = p.paint(P, N) if callable(p.paint) else zone(P, p.paint)
        c = np.clip(c, 0, 2); col[m] = c; aow[m] = np.stack([p.ao(P) if callable(p.ao) else np.full(len(P), p.ao), np.full(len(P), p.lit)], 1)
    M = ids >= 0; aow = down(aow, M, B['ss'])[0]; col, mask = down(col, M, B['ss']); ed, _ = down(B['edge'], M, B['ss']); hit = B['hit']
    ao = dilate(blur(B['ao'], hit, 2), hit, 6)[..., 0]; li = dilate(blur(B['light'], hit, 2), hit, 6).mean(-1); ed = blur(ed, mask, 1)[..., 0]
    a = np.clip(1 - (1 - ss(.0, .95, ao)) * aow[..., 0], 0, 1); ref = np.median(li[mask & (ao > .5)]); k = np.clip(li / ref, .45, 1.6)
    v = col[..., 3] * (.38 + .62 * a) * (1 + (k - 1) * light_gain * aow[..., 1]); v += np.clip((ed - .25) * 1.6, 0, 1) * a * edge_gain
    w = col[..., :3] / np.maximum(col[..., :3].sum(-1, keepdims=True), 1e-4); s = np.clip(v * FULL, .06, 1)
    B['zones'] = w; return dilate(w * s[..., None], mask, 20), mask

# ---------------------------------------------------------------- final meshes
def finish_mesh(name, parts, arm=None):
    obs = []; mat = bpy.data.materials.get('pets') or bpy.data.materials.new('pets')
    for p in parts:
        lo, hi = p.lo, p.hi; H = hi.data; kd = KDTree(len(H.vertices)); [kd.insert(v.co, v.index) for v in H.vertices]; kd.balance(); hn = np.array([v.normal[:] for v in H.vertices])
        nor = []
        for v in lo.data.vertices:
            n = Vector(); own = v.normal
            for co, i, d in kd.find_n(v.co, 8):
                q = Vector(hn[i])
                if q.dot(own) > .25: n += q / (d + .004)
            nor.append((n if n.length > 0 else own).normalized())
        if p.mirror:
            for v, n in zip(lo.data.vertices, nor):
                if abs(v.co.x) < 1e-4 and p is getattr(p.pet, 'skin_part', None): n.x = 0; n.normalize()
        P = np.array([v.co for v in lo.data.vertices]); W = {} if arm is None else {p.bone: np.ones(len(P))} if isinstance(p.bone, str) else p.bone(P)
        for flip in ((False, True) if p.mirror else (False,)):
            me = lo.data.copy(); o = link(me, p.name + ('_m' if flip else '_x')); at = me.attributes.new('hn', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.array([n[:] for n in nor], np.float32).ravel())
            if flip:
                me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals(); q = np.array([n[:] for n in nor], np.float32); q[:, 0] *= -1; me.attributes['hn'].data.foreach_set('vector', q.ravel())
            me.materials.clear(); me.materials.append(mat); o.hide_render = False
            for b, w in W.items():
                g = o.vertex_groups.new(name=swap(b) if flip else b)
                for i, x in enumerate(w):
                    if x > .02: g.add([i], float(x), 'REPLACE')
            obs.append(o)
    o = join(name, obs); me = o.data; me.name = name
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-4], dist=2e-4); bm.to_mesh(me); bm.free(); smooth(o)
    q = np.empty(len(me.vertices) * 3, np.float32); me.attributes['hn'].data.foreach_get('vector', q); q = q.reshape(-1, 3); q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6)
    me.normals_split_custom_set_from_vertices([tuple(map(float, n)) for n in q]); me.attributes.remove(me.attributes['hn'])
    if arm: m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm; o.parent = arm
    return o

# ---------------------------------------------------------------- shared skeleton and clips. Angles are in the GAME's axes: x nod (+ = forward/down), y turn (+ = to its left), z roll
def rig():
    arm = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.collection.objects.link(arm); only(arm); bpy.ops.object.mode_set(mode='EDIT')
    for n in BONES:
        b = arm.data.edit_bones.new(n); b.head = PIVOT[n]; b.tail = Vector(PIVOT[n]) + Vector((0, 0, .1)); b.roll = 0
        if PARENT[n]: b.parent = arm.data.edit_bones[PARENT[n]]
    bpy.ops.object.mode_set(mode='OBJECT'); return arm
sn = lambda t, p=0: math.sin(2 * math.pi * (t + p))
def key(t, ks):
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b: q = max(0, min(1, (t - a) / (b - a))); q = q * q * (3 - 2 * q); return va + (vb - va) * q
    return ks[-1][1]
def sq(k): return (1 - k * .5, 1 + k, 1 - k * .5)              # squash (k < 0) and stretch (k > 0) that keeps the volume
def c_idle(t):
    b = sn(t * 2); return {'body': dict(s=sq(.022 * b), r=(0, 0, .02 * sn(t))), 'head': dict(r=(.03 * sn(t * 2, .12), .10 * sn(t), .045 * sn(t, .2))), 'earL': dict(r=(0, 0, -.06 * sn(t * 2, .2) - .30 * key(t, [(0, 0), (.62, 0), (.655, 1), (.70, 0), (.735, .8), (.79, 0), (1, 0)]))), 'earR': dict(r=(0, 0, .06 * sn(t * 2, .25))), 'tail1': dict(r=(0, .32 * sn(t * 2), .04 * sn(t))), 'tail2': dict(r=(0, .38 * sn(t * 2, -.12), 0)), 'limbL': dict(r=(0, 0, .03 * b)), 'limbR': dict(r=(0, 0, -.03 * b))}
def c_hop(t):   # 360 ms at normal speed: press, spring, hang, land
    y = key(t, [(0, 0), (.16, 0), (.50, .34), (.84, 0), (1, 0)]); k = key(t, [(0, 0), (.12, -.20), (.27, .20), (.50, .02), (.74, .14), (.87, -.20), (1, 0)]); e = key(t, [(0, 0), (.16, .25), (.34, -.5), (.60, .35), (.86, .55), (1, 0)])
    return {'root': dict(l=(0, y, 0), s=sq(k)), 'body': dict(r=(key(t, [(0, 0), (.14, .16), (.34, -.16), (.7, .12), (1, 0)]), 0, 0)), 'head': dict(r=(key(t, [(0, 0), (.16, -.12), (.4, .10), (.74, -.16), (.88, .16), (1, 0)]), 0, 0)), 'earL': dict(r=(-e * .5, 0, e * .9)), 'earR': dict(r=(-e * .5, 0, -e * .9)), 'tail1': dict(r=(e * .8, 0, 0)), 'tail2': dict(r=(e * .9, 0, 0)), 'limbL': dict(r=(key(t, [(0, 0), (.2, -.2), (.45, .75), (.8, -.2), (1, 0)]), 0, .12 * y / .34)), 'limbR': dict(r=(key(t, [(0, 0), (.2, -.2), (.45, .75), (.8, -.2), (1, 0)]), 0, -.12 * y / .34))}
def c_walk(t):
    b = abs(sn(t)); return {'root': dict(l=(0, .045 * b, 0), s=sq(.05 * (b - .5))), 'body': dict(r=(.03, .10 * sn(t), .07 * sn(t))), 'head': dict(r=(.05 * sn(t * 2, .1), -.10 * sn(t), -.06 * sn(t))), 'earL': dict(r=(0, 0, .16 * sn(t * 2, .3))), 'earR': dict(r=(0, 0, -.16 * sn(t * 2, .3))), 'tail1': dict(r=(0, .40 * sn(t, .1), 0)), 'tail2': dict(r=(0, .45 * sn(t, -.05), 0)), 'limbL': dict(r=(.40 * sn(t, .25), 0, 0), l=(0, .030 + .055 * max(0, sn(t, .5)), 0)), 'limbR': dict(r=(-.40 * sn(t, .25), 0, 0), l=(0, .030 + .055 * max(0, sn(t)), 0))}
def c_trot(t):   # four-legged: quick, bouncy, small steps
    b = abs(sn(t)); return {'root': dict(l=(0, .055 * b, 0), s=sq(.07 * (b - .5))), 'body': dict(r=(.05 * sn(t * 2, .1), .07 * sn(t), .05 * sn(t))), 'head': dict(r=(-.07 * sn(t * 2, .02), -.07 * sn(t), -.07 * sn(t))), 'earL': dict(r=(0, 0, .22 * sn(t * 2, .3))), 'earR': dict(r=(0, 0, -.22 * sn(t * 2, .3))), 'tail1': dict(r=(0, .50 * sn(t * 2, .1), 0)), 'tail2': dict(r=(0, .5 * sn(t * 2, -.05), 0)), 'limbL': dict(r=(.34 * sn(t, .25), 0, 0), l=(0, .035 + .04 * sn(t, .5), 0)), 'limbR': dict(r=(-.34 * sn(t, .25), 0, 0), l=(0, .035 + .04 * sn(t), 0))}
def c_waddle(t): # owl, duck, hen: rolls from foot to foot, wings out for balance
    b = abs(sn(t)); return {'root': dict(l=(.03 * sn(t), .03 * b, 0), r=(0, .16 * sn(t, .1), -.15 * sn(t)), s=sq(.05 * (b - .5))), 'body': dict(r=(.02, 0, -.04 * sn(t))), 'head': dict(r=(0, -.12 * sn(t, .1), .13 * sn(t))), 'earL': dict(r=(0, 0, .14 * sn(t * 2, .3))), 'earR': dict(r=(0, 0, -.14 * sn(t * 2, .3))), 'tail1': dict(r=(0, .35 * sn(t), 0)), 'tail2': dict(r=(0, .2 * sn(t, -.1), 0)), 'limbL': dict(r=(0, 0, .30 + .22 * sn(t))), 'limbR': dict(r=(0, 0, -.30 + .22 * sn(t)))}
def c_hover(t):  # jelly, puff, ghost: pump and glide
    p = key(t, [(0, 0), (.22, -1), (.42, 1), (1, 0)]); y = key(t, [(0, 0), (.22, -.035), (.50, .10), (1, 0)]); f = lambda a: key((t - a) % 1, [(0, 0), (.22, -1), (.45, 1), (1, 0)])
    return {'root': dict(l=(0, y, 0), r=(.05, 0, .03 * sn(t))), 'body': dict(s=sq(p * .13)), 'head': dict(r=(.04 * p, 0, 0)), 'earL': dict(r=(.1 * f(.1), 0, -.34 * f(.1))), 'earR': dict(r=(.1 * f(.1), 0, .34 * f(.1))), 'tail1': dict(r=(.32 * f(.08), 0, .06 * sn(t))), 'tail2': dict(r=(.45 * f(.18), 0, .1 * sn(t, .1))), 'limbL': dict(r=(-.12 * f(.12), 0, -.30 * f(.12))), 'limbR': dict(r=(-.12 * f(.14), 0, .30 * f(.14)))}
def c_stomp(t):  # golem, bot: knuckle walk, lands heavy
    h = lambda q: key(q % 1, [(0, 0), (.30, 1), (.44, 0), (1, 0)]); a, b = h(t), h(t + .5); d = key((t * 2) % 1, [(0, 0), (.6, .3), (.86, 0), (.95, -1), (1, 0)])
    return {'root': dict(s=sq(.05 * d)), 'body': dict(r=(.05, .15 * (b - a), .07 * (a - b))), 'head': dict(r=(.05 * d, -.10 * (b - a), -.05 * (a - b))), 'earL': dict(r=(0, 0, .15 * d)), 'earR': dict(r=(0, 0, -.15 * d)), 'tail1': dict(r=(0, .2 * sn(t), 0)), 'tail2': dict(r=(.1 * d, .2 * sn(t, -.1), 0)), 'limbL': dict(r=(-.55 * a - .05 + .06 * (1 - a) * sn(t, .5) * (a < .02), -.15 * (b - a), .16 * a - .07 * (a - b)), l=(0, .022 - .024 * (a - b) + .10 * a, .10 * a)), 'limbR': dict(r=(-.55 * b - .05 + .06 * (1 - b) * sn(t) * (b < .02), -.15 * (b - a), -.16 * b - .07 * (a - b)), l=(0, .022 + .024 * (a - b) + .10 * b, .10 * b))}
def c_happy(t):  # two bouncing wiggles, head thrown side to side
    q = (t * 2) % 1; s = 1 if t < .5 else -1; y = key(q, [(0, 0), (.14, 0), (.5, .20), (.86, 0), (1, 0)]); k = key(q, [(0, -.05), (.12, -.17), (.30, .15), (.5, .03), (.84, .05), (.93, -.14), (1, -.05)]); w = s * math.sin(math.pi * q)
    return {'root': dict(l=(0, y, 0), s=sq(k), r=(0, .30 * w, 0)), 'body': dict(r=(-.06, 0, .10 * w)), 'head': dict(r=(-.12, 0, .20 * w)), 'earL': dict(r=(0, 0, .45 * sn(q, .3))), 'earR': dict(r=(0, 0, -.45 * sn(q, .3))), 'tail1': dict(r=(0, .75 * sn(t * 4), 0)), 'tail2': dict(r=(0, .6 * sn(t * 4, -.1), 0)), 'limbL': dict(r=(-.30 * y / .2, 0, .75 * y / .2)), 'limbR': dict(r=(-.30 * y / .2, 0, -.75 * y / .2))}
def c_sleep(t):
    b = sn(t); return {'root': dict(s=sq(-.07 + .025 * b)), 'body': dict(r=(.04, 0, 0), s=sq(.02 * b)), 'head': dict(r=(.24 + .025 * b, 0, .10), l=(0, -.03, .01)), 'earL': dict(r=(.10, 0, -.22 + .02 * b)), 'earR': dict(r=(.10, 0, .22 - .02 * b)), 'tail1': dict(r=(0, .35, 0)), 'tail2': dict(r=(0, .4 + .05 * b, 0)), 'limbL': dict(r=(0, 0, .04)), 'limbR': dict(r=(0, 0, -.04))}
CLIPS = [('idle', 72, c_idle), ('hop', 12, c_hop), ('walk', 15, c_walk), ('trot', 14, c_trot), ('waddle', 18, c_waddle), ('hover', 45, c_hover), ('stomp', 30, c_stomp), ('happy', 24, c_happy), ('sleep', 90, c_sleep)]
def clips(arm):
    bpy.context.scene.render.fps = 30; arm.animation_data_create()
    for n, fr, fn in CLIPS:
        act = bpy.data.actions.new(n); arm.animation_data.action = act; st = 2 if fr < 30 else 3
        for f in list(range(0, fr, st)) + [fr]:
            K = fn(f / fr)
            for b in BONES:
                pb = arm.pose.bones[b]; k = K.get(b, {}); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Euler(k.get('r', (0, 0, 0)), 'XYZ').to_quaternion(); pb.location = k.get('l', (0, 0, 0)); pb.scale = k.get('s', (1, 1, 1))
                pb.keyframe_insert('rotation_quaternion', frame=f)
                if any('l' in fn(q / 7).get(b, {}) for q in (0, 1)): pb.keyframe_insert('location', frame=f)
                if any('s' in fn(q / 7).get(b, {}) for q in (0, 1)): pb.keyframe_insert('scale', frame=f)
        act.use_fake_user = True
    arm.animation_data.action = bpy.data.actions['idle']; bpy.context.scene.frame_set(0)

# ---------------------------------------------------------------- the face sheet: 4 x 4 eyes (256 px) above 4 x 4 mouths (256 x 128)
# Stored as weights again: R = iris colour, G = white, B = tongue, all zero = ink. So iris, ink and tongue are free per pet.
EYES = ['glossy', 'tall', 'bead', 'sleepy', 'fierce', 'googly', 'slit', 'star', 'blink', 'joy', 'squeeze', 'dizzy', 'heart', 'wow', 'sad', 'glow']
MOUTHS = ['smile', 'cat', 'open', 'buck', 'oh', 'fang', 'jagged', 'wobble', 'blep', 'flat', 'chew', 'cheer', 'sad', 'grin', 'none', 'smirk']
def face_svg():
    INK, IR, IR2, WH, TG = '#000', '#f00', '#900', '#0f0', '#00f'; e = lambda x, y, a, b, f, k='': f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" fill="{f}" {k}/>'
    st = lambda d, w=16, c=INK: f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    # every eye is drawn as the pet's LEFT eye seen from the front (its outer corner on the right); the shader mirrors it and adds the glints
    iris = lambda a, b, y=0: e(128, 128 + y + b * .42, a * .78, b * .50, 'url(#ir)')
    lash = st('M196 78 L222 60', 13)
    eyes = [e(128, 128, 88, 100, INK) + iris(88, 100, 4),
            e(128, 128, 68, 108, INK) + iris(68, 108, 6) + st('M182 66 L206 46', 13) + st('M194 90 L220 78', 11),
            e(128, 132, 60, 66, INK) + e(128, 162, 34, 20, IR2),
            f'<clipPath id="cs"><path d="M20 118 Q128 92 240 132 V256 H20Z"/></clipPath><g clip-path="url(#cs)">{e(128, 128, 88, 98, INK)}{iris(88, 98, 12)}</g>' + st('M34 116 Q128 88 226 130', 17) + st('M222 130 L240 118', 12),
            f'<clipPath id="cf"><path d="M16 128 L240 44 V256 H16Z"/></clipPath><g clip-path="url(#cf)">{e(128, 130, 86, 94, INK)}{iris(86, 94, 6)}</g>' + st('M36 124 L222 54', 24),
            e(128, 128, 104, 108, INK) + e(128, 128, 92, 96, WH) + e(110, 136, 46, 52, INK) + e(110, 158, 32, 22, IR),
            e(128, 128, 90, 98, INK) + e(128, 128, 78, 86, IR) + e(128, 176, 58, 34, '#ff6000') + f'<path d="M128 48 Q160 128 128 208 Q96 128 128 48Z" fill="{INK}"/>' + st('M46 84 Q128 6 214 74', 15),
            e(128, 128, 90, 98, INK) + '<path d="M128 74 L144 114 L188 118 L154 146 L166 190 L128 165 L90 190 L102 146 L68 118 L112 114Z" fill="#f00" stroke="#f00" stroke-width="10" stroke-linejoin="round"/>',
            st('M44 124 Q128 178 212 124', 20) + st('M206 134 L230 150', 14),
            st('M44 154 Q128 48 212 154', 22),
            st('M196 70 L78 128 L196 186', 22),
            st('M128 128 m0 0 q18 -14 26 8 q2 34 -32 34 q-46 -6 -42 -52 q10 -52 62 -48 q64 12 58 76 q-14 62 -80 60', 17),
            '<path d="M128 214 C40 150 32 96 62 68 C90 46 118 60 128 86 C138 60 166 46 194 68 C224 96 216 150 128 214Z" fill="#00f" stroke="#000" stroke-width="15" stroke-linejoin="round"/>',
            e(128, 124, 98, 112, INK) + e(128, 124, 84, 98, WH) + e(128, 124, 54, 66, INK) + e(128, 152, 38, 28, IR),
            f'<clipPath id="cd"><path d="M20 52 L240 128 V256 H20Z"/></clipPath><g clip-path="url(#cd)">{e(128, 132, 86, 94, INK)}{iris(86, 94, 6)}</g>' + st('M46 62 L214 122', 15),
            e(128, 128, 92, 100, INK) + e(128, 128, 76, 84, IR) + e(128, 120, 46, 52, WH)]
    M = lambda w, h, y=40: f'<path d="M{128 - w} {y} Q128 {y + 12} {128 + w} {y} Q{128 + w} {y + h} 128 {y + h} Q{128 - w} {y + h} {128 - w} {y}Z" fill="#300010" stroke="#000" stroke-width="13" stroke-linejoin="round"/>'
    T = lambda y, a, b: e(128, y, a, b, TG)
    mouths = [st('M84 50 Q128 92 172 50', 14),
              st('M62 48 Q74 86 102 80 Q126 74 128 46 Q130 74 154 80 Q182 86 194 48', 13),
              M(50, 66, 34) + T(84, 28, 13),
              st('M76 40 Q128 72 180 40', 13) + '<path d="M104 56 H126 V88 Q115 96 104 88Z M130 56 H152 V88 Q141 96 130 88Z" fill="#0f0" stroke="#000" stroke-width="8" stroke-linejoin="round"/>',
              e(128, 64, 22, 26, '#300010', 'stroke="#000" stroke-width="12"') + T(76, 11, 8),
              st('M70 44 Q128 92 190 40', 14) + '<path d="M150 66 L176 54 L170 90Z" fill="#0f0" stroke="#000" stroke-width="8" stroke-linejoin="round"/>',
              '<path d="M44 38 H212 L200 88 H56Z" fill="#0f0" stroke="#000" stroke-width="13" stroke-linejoin="round"/>' + st('M50 66 L74 54 L98 76 L122 54 L146 76 L170 54 L204 70', 9),
              st('M60 68 q17 -28 34 0 t34 0 t34 0 t34 0', 13),
              st('M76 38 Q128 74 180 38', 13) + '<path d="M112 62 H154 V92 Q152 114 133 114 Q114 114 112 92Z" fill="#00f" stroke="#000" stroke-width="10" stroke-linejoin="round"/>' + st('M133 66 V88', 6, '#006'),
              st('M88 62 H168', 14), st('M92 58 Q110 74 128 60 Q146 46 164 62', 14),
              M(72, 88, 20) + '<path d="M66 30 Q128 42 190 30 L184 50 Q128 58 72 50Z" fill="#0f0"/>' + T(92, 38, 13),
              st('M84 80 Q128 40 172 80', 14),
              '<rect x="60" y="38" width="136" height="46" rx="22" fill="#0f0" stroke="#000" stroke-width="13"/>' + st('M66 61 H190 M95 42 V80 M128 40 V82 M161 42 V80', 6),
              '', st('M80 62 Q140 84 180 40', 14) + st('M180 40 L190 32', 14)]
    g = ''.join(f'<svg x="{i % 4 * 256}" y="{i // 4 * 256}" width="256" height="256" viewBox="0 0 256 256">{c}</svg>' for i, c in enumerate(eyes)) + ''.join(f'<svg x="{i % 4 * 256}" y="{1024 + i // 4 * 128}" width="256" height="128" viewBox="0 0 256 128">{c}</svg>' for i, c in enumerate(mouths))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1536" viewBox="0 0 1024 1536"><defs><linearGradient id="ir" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#300"/><stop offset=".55" stop-color="#c00"/><stop offset="1" stop-color="#ff4800"/></linearGradient></defs>{g}</svg>'
def face_sheet(out, dst):
    open(out + '/face.svg', 'w').write(face_svg()); js = "const s=require(process.argv[1]+'/sharp');const[,,i,o,p]=process.argv;(async()=>{await s(i).webp({quality:90,alphaQuality:95,smartSubsample:true,effort:6}).toFile(o);await s(i).flatten({background:'#ffd9a8'}).png().toFile(p)})()"
    subprocess.run(['node', '-e', js, NM, out + '/face.svg', dst, out + '/face_preview.png'], check=True)

# ---------------------------------------------------------------- build
def g3(p): return [round(float(p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]     # Blender -> game axes
def face_front(p):
    """How far back the drawn face reaches: anything behind this plane never gets eye or mouth paint."""
    vs, fs = [], []
    for q in p.parts:
        if q.is_face:
            for sx in ((1, -1) if q.mirror else (1,)): o = len(vs); vs += [Vector((v.co.x * sx, v.co.y, v.co.z)) for v in q.lo.data.vertices]; fs += [[i + o for i in f.vertices] for f in q.lo.data.polygons]
    bv = BVHTree.FromPolygons(vs, fs); ex, ez, er = p.face['eye']; mz, mw = p.face['mouth']; cx, cz, cr = p.face['cheek']; back = -9
    pts = [(s * ex + er * math.cos(a), ez + er * math.sin(a)) for s in (1, -1) for a in np.linspace(0, 6.28, 17)] + [(x, mz) for x in (-mw, 0, mw)] + ([(s * cx + cr * k, cz) for s in (1, -1) for k in (-1, 1)] if cr else [])
    for x, z in pts:
        h = bv.ray_cast(Vector((x, -3, z)), Vector((0, 1, 0)))[0]
        if h is not None: back = max(back, h.y)
    return round(-back - .03, 4)
def tables(tr):
    B, A = {}, {}
    for p in PETS:
        d = {'bones': {b: g3(p.bones[b]) for b in BONES}, 'face': {k: [round(float(x), 4) for x in v] for k, v in p.face.items()}, 'front': face_front(p), 'walk': p.walk, 'mat': p.mat, 'pieces': sorted({q.piece for q in p.parts if q.piece}), 'at': {}, 'tris': tr[p.name]}
        if p.parent: d['parent'] = p.parent
        for n, (pos, eul, sc) in p.anchors.items(): q = rot(*eul).to_quaternion(); d['at'][n] = [g3(pos), [round(x, 4) for x in (q.x, q.z, -q.y, q.w)], [sc] * 3 if np.isscalar(sc) else [sc[0], sc[2], sc[1]]]
        B[p.name] = d
    for a in ADDONS: A[a.name] = {'at': a.at, 'bone': a.bone, 'pair': a.is_pair, 'tris': tr['part_' + a.name] * (2 if a.is_pair else 1)}
    return B, A
def share(acc, d):
    d2 = bytearray()
    for a in sorted(acc, key=lambda a: -a['count']):
        q = d[a.get('byteOffset', 0):][:a['count'] * 4]; f = d2.find(q)
        while f > 0 and f % 4: f = d2.find(q, f + 1)
        if f < 0: f = len(d2); d2 += q
        a['byteOffset'] = f
    return bytes(d2)
def read_glb(path):
    b = open(path, 'rb').read(); n = int.from_bytes(b[12:16], 'little'); return json.loads(b[20:20 + n]), b[28 + n:]
def write_glb(path, J, out):
    import struct
    out = bytes(out) + b'\0' * (-len(out) % 4); J['buffers'] = [{'byteLength': len(out)}]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out); return 28 + len(j) + len(out)
def graft_clips(baked, fresh, path):
    """Meshes of `baked` + clips of `fresh`. UV packing differs a little on every run, so a kept atlas only ever fits the meshes it was baked with."""
    J, D = read_glb(baked); F, E = read_glb(fresh); out = bytearray(); acc, views, seen = [], [], {}
    def take(S, B, i):                                             # copies one accessor with its whole view, once
        k = (S is F, i)
        if k in seen: return seen[k]
        a = dict(S['accessors'][i]); vk = (S is F, 'view', a['bufferView'])
        if vk not in seen:
            v = dict(S['bufferViews'][a['bufferView']]); d = B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
            while len(out) % 4: out.append(0)
            v['byteOffset'] = len(out); out.extend(d); seen[vk] = len(views); views.append(v)
        a['bufferView'] = seen[vk]; seen[k] = len(acc); acc.append(a); return seen[k]
    A = J['accessors']; byv = {}                                   # share equal weight blocks first
    for a in A:
        if a['type'] == 'VEC4' and a['componentType'] == 5121: byv.setdefault(a['bufferView'], []).append(a)
    for vi, L in byv.items():
        v = J['bufferViews'][vi]; d = share(L, D[v['byteOffset']:v['byteOffset'] + v['byteLength']]); D = D[:v['byteOffset']] + d + D[v['byteOffset'] + len(d):]; v['byteLength'] = len(d)
    for m in J['meshes']:
        for p in m['primitives']: p['attributes'] = {k: take(J, D, i) for k, i in p['attributes'].items()}; p['indices'] = take(J, D, p['indices'])
    for sk in J['skins']: sk['inverseBindMatrices'] = take(J, D, sk['inverseBindMatrices'])
    nm = {x['name']: i for i, x in enumerate(J['nodes']) if 'name' in x}; assert set(BONES) <= set(nm)
    for an in F['animations']:
        for c in an['channels']: c['target']['node'] = nm[F['nodes'][c['target']['node']]['name']]
        for q in an['samplers']: q['input'] = take(F, E, q['input']); q['output'] = take(F, E, q['output'])
    J['animations'] = F['animations']; J['accessors'] = acc; J['bufferViews'] = views; return write_glb(path, J, out)
def shrink_glb(path):
    """Float UVs -> 16-bit (allowed by KHR_mesh_quantization), drops spare names. No decoder needed in the game."""
    import struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); D = b[28 + n:]; uv = {p['attributes'][k] for m in J['meshes'] for p in m['primitives'] for k in p['attributes'] if k.startswith('TEXCOORD')}; out = bytearray(); vw = {}
    for i, v in enumerate(J['bufferViews']):
        d = D[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]; ac = [a for q, a in enumerate(J['accessors']) if a.get('bufferView') == i and q in uv]
        if ac:
            d = (np.clip(np.frombuffer(d, np.float32), 0, 1) * 65535 + .5).astype(np.uint16).tobytes(); v['byteStride'] = 4
            for a in ac: a.update(componentType=5123, normalized=True, byteOffset=a.get('byteOffset', 0) // 2); a.pop('min', 0); a.pop('max', 0)
        ix = [a for a in J['accessors'] if a.get('bufferView') == i and a['componentType'] == 5123 and a['type'] == 'SCALAR']
        if ix:                                                     # small meshes (under 256 corners): one byte per index
            d2 = bytearray()
            for a in ix:
                q = np.frombuffer(d, np.uint16, a['count'], a.get('byteOffset', 0)); w = q.max() < 255; a['componentType'] = 5121 if w else 5123
                while len(d2) % 2: d2 += b'\0'
                a['byteOffset'] = len(d2); d2 += q.astype(np.uint8 if w else np.uint16).tobytes()
            d = bytes(d2)
        vx = [a for a in J['accessors'] if a.get('bufferView') == i and a['type'] == 'VEC4' and a['componentType'] == 5121]
        if vx and v.get('byteStride') == 4:                        # joints and weights: rigid pieces hold the same bytes ("all on one bone"), so meshes share them
            d = share(vx, d)
        while len(out) % 4: out += b'\0'
        v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
    J['buffers'][0]['byteLength'] = len(out); j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); out += b'\0' * (-len(out) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)); return 28 + len(j) + len(out)
def refresh_anchors(js):
    """--anchors: re-reads only the add-on sockets from the body file and patches them into the js tables. No bake, a few seconds."""
    s = open(js).read()
    for p in PETS:
        at = {n: [g3(pos), [round(x, 4) for x in (q.x, q.z, -q.y, q.w)], [sc] * 3 if np.isscalar(sc) else [sc[0], sc[2], sc[1]]] for n, (pos, eul, sc) in p.anchors.items() for q in [rot(*eul).to_quaternion()]}
        i = s.index('    %s: {"bones"' % p.name); a = s.index('"at":{', i) + 5; b = s.index('}', a) + 1; s = s[:a] + json.dumps(at, separators=(',', ':')) + s[b:]
    open(js, 'w').write(s); print('anchors refreshed')
def build_all(name, size, spp, js=None, face=False, draft=False, webp_q=30):
    """js: classic script holding /*TABLES*/ ... /*END*/ to refresh. draft: keep everything in art/build/<name>/ and out of assets/."""
    if '--anchors' in sys.argv: return refresh_anchors(os.path.join(GAME, 'src', 'pets-material.js'))
    t0 = time.time(); out = os.path.join(GAME, 'art', 'build', name); os.makedirs(out, exist_ok=True); st = {'spp': spp, 'size': size}
    st['culled'] = {p.name: cull_pet(p) for p in PETS + ADDONS}; pack_tight(size)
    if '--uv' in sys.argv: save_png(np.repeat((raster(1024, 1)['id'] % 5 + 1)[..., None] / 5., 3, 2), out + '/uv.png'); print('atlas used', round(float((raster(1024, 1)['id'] >= 0).mean()), 3), {p.name: sum(tris(q.lo) * (2 if q.mirror else 1) for q in p.parts) for p in PETS + ADDONS}); return
    if '--nobake' in sys.argv: st['bake_s'] = 'kept'                                   # only clips, anchors or face tables changed: keep atlas.png AND the meshes of the last bake; changed shapes or paint are ignored
    else:
        t = time.time(); B = bake_apart(size, spp); st['bake_s'] = round(time.time() - t)
        img, mask = compose_zones(B); st['fill'] = round(float(mask.mean()), 3); save_png(img, out + '/atlas.png'); save_png(dilate(B['zones'], mask, 4), out + '/zones.png')
    arm = rig(); obs = [arm]; tr = {}
    for p in PETS:
        tr[p.name] = 0
        for q in p.parts: q.node = q.piece or (None if q.is_face else 'x')              # body_cat = what the face is painted on, body_cat__x = other fixed bits, body_cat__ears = piece
        for pc in [None] + sorted({q.node for q in p.parts if q.node}):
            o = finish_mesh('body_' + p.name + ('__' + pc if pc else ''), [q for q in p.parts if q.node == pc], arm); obs.append(o); tr[p.name] += tris(o)
    for a in ADDONS: o = finish_mesh('part_' + a.name, a.parts); obs.append(o); tr['part_' + a.name] = tris(o)
    clips(arm); only(*obs)
    bpy.ops.export_scene.gltf(filepath=out + '/raw.glb', export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT', export_vertex_color='NONE',
        export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=False, export_optimize_animation_size=True, export_skins=True, export_def_bones=False, export_rest_position_armature=True)
    T = tables(tr); json.dump(T, open(out + '/tables.json', 'w'), indent=1); dst = out if draft else os.path.join(GAME, 'assets')
    if js and os.path.exists(js):
        s = open(js).read(); a, b = s.index('/*TABLES*/') + 10, s.index('/*END*/'); d = lambda o: '{\n' + ',\n'.join('    %s: %s' % (k, json.dumps(v, separators=(',', ':'))) for k, v in o.items()) + ' }'
        open(js, 'w').write(s[:a] + '\n  const BODIES = ' + d(T[0]) + ', PARTS = ' + d(T[1]) + ';\n  ' + s[b:])
    subprocess.run(['node', os.path.join(HERE, '..', 'web', 'pack.mjs'), out + '/raw.glb', f'{dst}/{name}.glb', ], check=True)
    subprocess.run(['node', '-e', "require(process.argv[1]+'/sharp')(process.argv[2]).webp({nearLossless:true,quality:+process.argv[4],effort:6}).toFile(process.argv[3])", NM, out + '/atlas.png', f'{dst}/{name}.webp', str(webp_q)], check=True)      # full-resolution colour: normal WebP halves it and frays the zone edges
    st['webp'] = os.path.getsize(f'{dst}/{name}.webp'); print('glb', shrink_glb(f'{dst}/{name}.glb'), 'bytes')
    if '--nobake' in sys.argv: print('glb with kept meshes', graft_clips(out + '/baked.glb', f'{dst}/{name}.glb', f'{dst}/{name}.glb'), 'bytes')
    else: shutil.copy(f'{dst}/{name}.glb', out + '/baked.glb')
    st['glb'] = os.path.getsize(f'{dst}/{name}.glb')
    if face: face_sheet(out, dst + '/pets_face.webp')
    st['tris'] = tr; st['total_s'] = round(time.time() - t0); json.dump(st, open(out + '/stats.json', 'w'), indent=1); print(json.dumps(st)); return st
