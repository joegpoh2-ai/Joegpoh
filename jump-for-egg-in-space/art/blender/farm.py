"""farm.py - FARM SURROUNDINGS set: walls, skyline, hills, trees, fences, props and THE hen.
  $PY art/blender/farm.py [atlas_size] [samples] [only=hen,tree_a,...] [tag=name]
Two atlases:  farm  = hen, fences, props, slab, bush      farm2 = walls, trees, skyline, hills
Everything is modelled in GAME units (hero = 5.2), Z up, front = -Y. Each asset is shrunk by its S only while baking, so soft shade has the right size.
Paint functions get (P, N, Q): position and normal in the asset's own space, Q = plank coordinates (along, across, seed)."""
import sys, os, json, time, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toy import *
import toy
from mathutils import Euler, Quaternion
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'build', 'farm'); os.makedirs(OUT, exist_ok=True)
_a = [x for x in sys.argv[1:] if '=' not in x]; _k = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x)
SIZE = int(_a[0]) if _a else 1024; SPP = int(_a[1]) if len(_a) > 1 else 16; ONLY = _k.get('only', '').split(',') if _k.get('only') else None; TAG = _k.get('tag', '')
V = np.array; T0 = time.time(); pi = math.pi
g = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
def lerp(a, b, t): return tuple(V(a, float) + (V(b, float) - V(a, float)) * t)

# palette (DESIGN.md)
CREAM, CREAM2, RED, RED2, RED3 = '#fff0d2', '#e9c58d', '#b23a34', '#8a2a30', '#cf5240'
WOOD, WOOD2, WOOD3 = '#c98a4b', '#8f5a33', '#e2ab68'
I1, I2, I3, I4, LAMP = '#262468', '#33358e', '#474cae', '#666bd0', '#ffe2a0'
TEAL, TEAL2, YOLK, FLAME, TIN, TIN2 = '#18bfae', '#0e8f92', '#ffb21c', '#f0402e', '#b7bfdb', '#7f86b4'
STRAW, STRAW2, STRAW3 = '#f2c14e', '#c98a2c', '#ffe08a'
RUB, RUB2 = '#3a3556', '#59527c'

# ================================================================= numpy paint helpers
def rgb(c): return hexc(c) if isinstance(c, str) else np.asarray(c, np.float32)
def h1(n): n = np.asarray(n, float); s = np.sin(n * 127.1 + 311.7) * 43758.5453; return s - np.floor(s)
def noise(P, f=1.0, seed=0):
    """Smooth value noise 0..1. f = number or (fx, fy, fz)."""
    p = np.asarray(P, np.float64) * np.asarray(f, float) + 17.3 + seed * 5.71; i = np.floor(p).astype(np.int64); t = p - i; t = t * t * (3 - 2 * t); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                n = ((i[:, 0] + dx) * 73856093) ^ ((i[:, 1] + dy) * 19349663) ^ ((i[:, 2] + dz) * 83492791); n = (n ^ (n >> 13)) * 1274126177; v = ((n ^ (n >> 16)) & 0xffff) / 65535.
                r = r + v * (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
    return r.astype(np.float32)
def fbm(P, f=1.0, seed=0): f = V(f, float); return noise(P, f, seed) * .62 + noise(P, f * 2.1, seed + 3) * .38
def mix(c, col, k): k = np.clip(np.asarray(k, np.float32), 0, 1); k = np.broadcast_to(k, (len(c),)); return c * (1 - k[:, None]) + rgb(col) * k[:, None]
def tint(c, k):
    """k>0 warmer and lighter, k<0 deeper and more violet. Never grey."""
    k = np.asarray(k, np.float32)[:, None]; return np.clip(np.where(k > 0, c + (V([1.0, .97, .80]) - c) * k, c * (1 + k * V([.85, 1.0, .62]))), 0, 1)
def vary(c, P, amt=.10, f=1.0, seed=0): return tint(c, (fbm(P, f, seed) - .5) * 2 * amt)
def ln(x, c, w, s=None): s = s or w * .5; return 1 - ss(w - s, w + s, np.abs(x - c))         # soft-edged line
def disc(d, r, s=.12): return 1 - ss(r * (1 - s), r, d)
def eggd(u, v): return np.sqrt((u / (.78 - .15 * np.clip(v, -1, 1))) ** 2 + v ** 2)            # egg distance, 1 on the rim, point up
def wood(col=WOOD, dark=WOOD2, light=WOOD3, amt=1.0):
    def f(P, N, Q):
        c = fill(P, col); s = Q[:, 2]; r = h1(np.round(s, 2)); c = tint(c, (r - .55) * .42 * amt)
        w = Q[:, 1] + .05 * np.sin(Q[:, 0] * 1.9 + s * 9); G = np.stack([Q[:, 0] * .8, w * 9, s * 7.3], 1); n = noise(G, 1, 1); n2 = noise(G * V([1.7, 2.3, 1]), 1, 5)
        c = mix(c, dark, ss(.60, .72, n) * .55 * amt); c = mix(c, light, ss(.66, .80, n2) * .5 * amt)
        kx = (h1(np.round(s, 2) + 3.3) - .5) * 1.6; d = np.hypot((Q[:, 0] - kx) * .8, (Q[:, 1] - .05) * 1.5); c = mix(c, dark, (1 - ss(.05, .085, d)) * .8 * (r > .35)); return mix(c, dark, ln(d, .13, .012) * .5 * (r > .35))
    return f
def flat(col, amt=.08, f=1.2, seed=0, grad=None):
    """One colour with painted variation; grad = (z0, z1, strength): deeper towards z0."""
    def p(P, N, Q):
        c = vary(fill(P, col), P, amt, f, seed)
        if grad: c = tint(c, -(1 - ss(grad[0], grad[1], P[:, 2])) * grad[2])
        return c
    return p
def straw(P, N, Q):
    c = fill(P, STRAW); c = vary(c, P, .10, 1.2, 4); a = noise(P, (3, 22, 26), 1); b = noise(P, (24, 24, 3.2), 2); k = np.abs(N[:, 0]) > .7
    s = np.where(k, b, a); c = mix(c, STRAW2, ss(.60, .74, s) * .75); return mix(c, STRAW3, ss(.60, .72, 1 - s) * .8)

# ================================================================= mesh helpers
def tube(name, rings, caps=(True, True), q=None, close=True):
    """Skin over rings (each n x 3, same n). One UV strip, seam at point 0. q = matching list of (n x 3) plank coordinates."""
    rings = [np.asarray(r, float) for r in rings]; n = len(rings[0]); nr = len(rings); bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in rings]; ul = bm.loops.layers.uv.new('UVMap')
    seglen = max(rings, key=lambda r: np.linalg.norm(np.roll(r, -1, 0) - r, axis=1).sum()); U = np.r_[0, np.cumsum(np.linalg.norm(np.roll(seglen, -1, 0) - seglen, axis=1))]
    vv = np.r_[0, np.cumsum([np.linalg.norm(rings[i + 1] - rings[i], axis=1).mean() for i in range(nr - 1)])]; Q = list(np.vstack(q)) if q is not None else None
    def face(v, uv):
        f = bm.faces.new(v); f.smooth = True
        for l, p in zip(f.loops, uv): l[ul].uv = p
    m = n if close else n - 1
    for i in range(nr - 1):
        for j in range(m): k = (j + 1) % n; face([vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]], [(U[j], vv[i]), (U[j + 1], vv[i]), (U[j + 1], vv[i + 1]), (U[j], vv[i + 1])])
    for e, i, sg in ((caps[0], 0, -1), (caps[1], nr - 1, 1)):
        if not e: continue
        c = rings[i].mean(0); p = bm.verts.new(c); d = np.linalg.norm(rings[i] - c, axis=1).mean()
        if Q is not None: Q.append(np.asarray(q[i]).mean(0))
        for j in range(n): k = (j + 1) % n; a, b = (k, j) if sg < 0 else (j, k); face([vs[i][a], vs[i][b], p], [(U[a] if a or j < n - 1 or sg > 0 else U[n], vv[i]), (U[b] if b or j < n - 1 or sg < 0 else U[n], vv[i]), (U[j] * .5 + U[j + 1] * .5, vv[i] + sg * d)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); C = [Vector(r.mean(0)) for r in rings]; nb = (nr - 1) * m; bm.faces.ensure_lookup_table()
    if close and sum(f.normal.dot(f.calc_center_median() - (C[i // m] + C[i // m + 1]) / 2) * f.calc_area() for i, f in enumerate(bm.faces[:nb])) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])     # open tubes: outside is outside
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if Q is not None: at = me.attributes.new('q', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.asarray(Q, np.float32).ravel())
    return link(me, name)
_seed = [0]
def section(w, t, c): w, t = w / 2, t / 2; return V([(0, t), (-w + c, t), (-w, t - c), (-w, -t + c), (-w + c, -t), (w - c, -t), (w, -t + c), (w, t - c), (w - c, t)])[1:]
def plank(name, a, b, w, t, face=(0, -1, 0), c=.22, bow=0., side=0., w1=None, t1=None, ends=.5, mid=0, twist=0., seed=None, skew=(0, 0)):
    """Chunky bevelled timber from a to b. w = visible width, t = thickness along `face`. bow bends it towards face, side sideways. skew = slanted saw cuts."""
    a, b = V(a, float), V(b, float); L = np.linalg.norm(b - a); T_ = (b - a) / L; f = V(face, float); f = f - T_ * (f @ T_); f /= np.linalg.norm(f); s = np.cross(T_, f)
    w1 = w if w1 is None else w1; t1 = t if t1 is None else t1; ch = min(w, t) * c; e = ch * ends / L
    if seed is None: _seed[0] += 1; seed = _seed[0] * .37
    st = [(0, 1 - 2 * ch * .6 / min(w, t)), (e, 1), (1 - e, 1), (1, 1 - 2 * ch * .6 / min(w, t))] if ends else [(0, 1), (1, 1)]
    if bow or side or mid or twist: st = st[:len(st) // 2] + [(x, 1) for x in np.linspace(0, 1, (mid or 1) + 2)[1:-1]] + st[len(st) // 2:]
    R, Q = [], []
    for u, k in st:
        W, H = (w + (w1 - w) * u) * k, (t + (t1 - t) * u) * k; S_ = section(W, H, ch * k); tw = twist * (u - .5); S_ = S_ @ V([[math.cos(tw), math.sin(tw)], [-math.sin(tw), math.cos(tw)]])
        o = a + (b - a) * u + (f * bow + s * side) * (4 * u * (1 - u)); sk = skew[0] * (1 - u) + skew[1] * u if u < .1 or u > .9 else 0
        R.append(o - f * S_[:, 1:] + s * S_[:, :1] + T_ * (S_[:, :1] * sk)); Q.append(np.stack([np.full(8, (u - .5) * L), S_[:, 0], np.full(8, seed)], 1))
    return tube(name, R, q=Q)
def beam(name, a, b, w, t, face=(0, -1, 0), w1=None, t1=None, top=False, base=False, sh=0.):
    """Four (or five) crisp quads: for far things and tyre lugs. sh = how much the outer face shrinks."""
    a, b = V(a, float), V(b, float); L = np.linalg.norm(b - a); T_ = (b - a) / L; f = V(face, float); f = f - T_ * (f @ T_); f /= np.linalg.norm(f); s = np.cross(T_, f); _seed[0] += 1; sd = _seed[0] * .37; w1 = w1 or w; t1 = t1 or t
    c = lambda o, W, H: [o + s * x * W / 2 * (1 - sh * (y > 0)) + f * y * H / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A_, B_ = c(a, w, t), c(b, w1, t1); vs, fs, uv, q = [], [], [], []; u = 0.
    fl = [([A_[i], A_[(i + 1) % 4], B_[(i + 1) % 4], B_[i]], (w, t, w, t)[i], L) for i in range(0 if not base else 1, 4)] + ([([B_[0], B_[1], B_[2], B_[3]], w, t)] if top else []) + ([([A_[1], A_[0], A_[3], A_[2]], w, t)] if top == 2 else [])
    for p4, x, y in fl:
        o = len(vs); vs += p4; fs.append((o + 3, o + 2, o + 1, o)); uv += [(u, 0), (u + x, 0), (u + x, y), (u, y)]; u += x + .02; q += [(-L / 2, -x / 2, sd), (-L / 2, x / 2, sd), (L / 2, x / 2, sd), (L / 2, -x / 2, sd)]
    o = mesh(name, vs, fs, uv, q); return o
def bolt(name, c, r, n=(0, -1, 0), seg=6, h=.5):
    n = Vector(n).normalized(); q = n.to_track_quat('Z', 'Y').to_matrix(); th = np.arange(seg) / seg * 2 * pi; R = []
    for z, k in ((-.3, 1), (h * .55, .95), (h, .55)): R.append([tuple(Vector(c) + q @ Vector((math.cos(a) * r * k, math.sin(a) * r * k, z * r))) for a in th])
    return tube(name, R, caps=(False, True))
def ring(c, rx, ry, seg, rot=0., tilt=None, n=2.0):
    th = np.arange(seg) / seg * 2 * pi + rot; cs, sn = np.cos(th), np.sin(th); P = np.stack([np.sign(cs) * np.abs(cs) ** (2 / n) * rx, np.sign(sn) * np.abs(sn) ** (2 / n) * ry, 0 * th], 1)
    if tilt is not None: P = P @ V(tilt).T
    return P + V(c)
def lathe(name, prof, seg=14, c=(0, 0), caps=(True, True), rot=0., sq=1.0, wob=0.):
    """prof = [(radius, z)] turned round Z."""
    return tube(name, [ring((c[0] + wob * math.sin(z * 2.3), c[1], z), r, r * sq, seg, rot) for r, z in prof], caps=caps)
def xf(o, M): o.data.transform(M if isinstance(M, Matrix) else Matrix(M)); o.data.update(); return o
def TR(loc=(0, 0, 0), rot=(0, 0, 0), s=1.0): return Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
def mesh(name, vs, fs, uv=None, q=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in vs], [], fs); o = link(me, name)
    if uv is not None:
        ul = me.uv_layers.new(name='UVMap')
        for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
    if q is not None: at = me.attributes.new('q', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.asarray(q, np.float32).ravel())
    smooth(o); return o
def rope(name, c, r, h, seg=10, turns=3, ax=(0, 0, 1), sq=1.0, bump=.18):
    """Lashing: `turns` fat coils around an axis."""
    q = Vector(ax).normalized().to_track_quat('Z', 'Y').to_matrix(); R = [];
    for i in range(turns * 2 + 1): k = 1 + (bump if i % 2 else -.02); z = (i / (turns * 2) - .5) * h; R.append([tuple(Vector(c) + q @ Vector((math.cos(a) * r * k, math.sin(a) * r * k * sq, z))) for a in np.arange(seg) / seg * 2 * pi])
    return tube(name, R, caps=(False, False))
def ropep(P, N, Q): a = P[:, 0] * 9 + P[:, 2] * 14 + P[:, 1] * 9; return mix(vary(fill(P, '#e8c27a'), P, .1, 3), '#a56a32', ss(.55, .8, np.abs((a % 1) - .5) * 2) * .7)

# ================================================================= assets
ASSETS = {}; CUR = [None]
class asset:
    def __init__(s, name, S=2.0, atlas='farm', pivots=None, ao=1.0): s.name, s.S, s.atlas, s.piv, s.parts, s.shared, s.clones, s.aok = name, S, atlas, pivots or {}, [], [], [], ao
    def __enter__(s): ASSETS[s.name] = s; CUR[0] = s; return s
    def __exit__(s, *a): CUR[0] = None
def add(lo, paint, node=None, hi='same', sub=2, texel=1.0, uv='keep', mirror=False, fold=None, ao=1.0, lit=1.0):
    if isinstance(lo, (list, tuple)): lo = join(lo[0].name, list(lo)) if len(lo) > 1 else lo[0]
    if isinstance(paint, str): paint = flat(paint)
    h = None; lo.name = '_' + lo.name
    if hi == 'same': h = link(lo.data.copy(), lo.name + '_hi'); smooth(h)
    elif hi != 'sub': h = hi
    A = CUR[0]; p = Part(lo, node or A.name, paint, hi=h, fold=fold, mirror=mirror, texel=texel, uv=uv, hisub=sub, ao=ao, lit=lit); p.asset = A; A.parts.append(p); return p
def clone(p, M, node=None): CUR[0].clones.append((p, M, node or CUR[0].name))       # same texels, second copy
def share(*ps, M=None): CUR[0].clones += [(p, M or Matrix(), CUR[0].name) for p in ps]

#@@MODELS
# ================================================================= THE HEN
def scallops(u, v, su, sv):
    """Feather rows: returns (rim, inner) masks; tips hang down."""
    r = v / sv; row = np.floor(r); f = ((u / su + .5 * (row % 2)) % 1) - .5; y = r - row; k = y - (np.abs(f) * 2) ** 2.2 * .62; return ln(k, .06, .10, .07), ss(.05, .95, k)
def build_hen():
    with asset('hen', S=1.05, pivots={'hen__head': (0, -.02, 1.22), 'hen__wingL': (.52, .02, 1.12), 'hen__wingR': (-.52, .02, 1.12), 'hen__legs': (0, .02, .46)}):
        HB, HD, RUST, RUST2 = '#ffecc4', '#f0ae5e', '#cc5f28', '#8a3a2a'
        def chest(P, N): return .10 * g(P[:, 2], .82, .24) * np.clip(-N[:, 1], 0, 1) ** 1.5 + .06 * g(P[:, 2], .62, .2) * np.clip(N[:, 1], 0, 1)
        def body(P, N, Q):
            x, y, z = P.T; u = np.arctan2(x, -y); c = fill(P, HB); c = mix(c, HD, (1 - ss(.42, .86, z)) * .70); c = mix(c, RUST, ss(.15, .62, y) * ss(.60, 1.05, z) * .85)
            rim, inn = scallops(u * .66, z + .05 * np.cos(u * 1.4), .30, .185); k = ss(1.12, .98, z) * ss(.46, .56, z); c = mix(c, '#dd9444', rim * k * .72); c = mix(c, '#fffaf0', inn * k * .7 * (y < .2)); return vary(c, P, .035, 2)
        add(loft('body', [(0, .06, .44, .40, .42, 2.1), (0, .05, .58, .635, .62, 2.2), (0, .03, .80, .700, .64, 2.15), (0, .0, 1.06, .57, .52, 2.05), (0, -.02, 1.28, .38, .36, 2)], seg=18, sub=2, cap=(.75, 0), capn=2), body, hi='sub', fold=chest, texel=1.0)
        def bloom(sx):                                              # fluffy bloomers with a ragged hem
            R = []; n = 10
            for z, r, zz in ((.60, .20, 0), (.46, .285, 0), (.31, .255, .06), (.33, .12, .0)):
                p = ring((sx * .29, -.02, z), r, r * 1.02, n); p[:, 2] += zz * V([(-1) ** j for j in range(n)]); R.append(p)
            return tube('bloom', R, caps=(False, False))
        add(bloom(1), lambda P, N, Q: vary(mix(mix(fill(P, HB), HD, (1 - ss(.24, .56, P[:, 2])) * .8), '#c98240', (P[:, 2] < .30) * .5), P, .05, 3), mirror=True, texel=.8, ao=.8)
        # tail: a proud fan of fat plumes, one of them bent
        for i, (a, l, w) in enumerate(((-1.12, .86, .135), (-.58, 1.06, .15), (.02, 1.14, .16), (.60, 1.02, .15), (1.16, .80, .135))):
            s, c_ = math.sin(a), math.cos(a); a0 = V((s * .10, .40, 1.0)); q = lambda t, b: a0 + V((s * l * t, .30 * t + .16 * t * (1 - t) * 4 - b * t ** 3, c_ * l * t * .98 + .03)); b = .10; kn = V((.08, -.05, -.05)) if i == 3 else V((0, 0, 0))
            pl = loft('plume%d' % i, [(*q(0, b), .07, .07, 2.2), (*q(.35, b), w * .85, .060, 2.3), (*q(.70, b), w * 1.12, .062, 2.3), (*(q(.92, b) + kn * .6), w * .86, .050, 2.2), (*(q(1.04, b) + kn), w * .35, .035, 2)], seg=6, sub=1, cap=(0, .9), capn=1, ref=(0, 1, 0))
            def pp(P, N, Q, a=a, l=l, i=i, a0=a0): X = P - a0; t = (X[:, 0] * math.sin(a) + X[:, 2] * math.cos(a)) / l; sd = X[:, 0] * math.cos(a) - X[:, 2] * math.sin(a); c = mix(vary(fill(P, RUST), P, .07, 3, i), '#ef9a48', ss(.25, .62, t) * .85); c = mix(c, RUST2, ln((t * 6 + np.abs(sd) * 14) % 1, .5, .10, .1) * .45 * (t < .8)); c = mix(c, '#fff1d0', ss(.80, .86, t + .04 * np.sin(sd * 55))); return mix(c, RUST2, ln(sd, 0, .010, .008) * .6 * (t < .82))
            add(pl, pp, texel=.7)
        # --- legs: short, fat, stubborn. One odd sock.
        leg = [loft('shank', [(.285, .0, .42, .095, .095, 2), (.29, .005, .22, .082, .084, 2), (.295, -.005, .09, .105, .11, 2)], seg=8, sub=1, cap=(0, 0))]
        for a, l, w in ((-.50, .36, .080), (.06, .42, .088), (.64, .35, .080), (3.05, .20, .07)):
            d = V((math.sin(a), -math.cos(a))); o = V((.295, -.01)); p = lambda t, z: (*(o + d * l * t), z)
            leg.append(loft('toe', [(*p(.05, .095), w * .9, .085, 2.3), (*p(.55, .076), w, .076, 2.4), (*p(.90, .066), w * 1.15, .066, 2.4)], seg=8, sub=1, cap=(0, .9), capn=1, ref=(0, 0, 1)))
        def legp(P, N, Q): x, y, z = P.T; r = np.hypot(np.abs(x) - .295, y + .01); c = vary(fill(P, '#ffa51f'), P, .06, 4); c = mix(c, '#d96a14', ln((z * 17) % 1, .5, .10, .1) * (z > .15) * .7 + ln((r * 12) % 1, .5, .10, .08) * (r > .12) * (r < .31) * .55); return mix(c, '#fff0c4', ss(.335, .355, r) * (y < 0))
        add(leg, legp, node='hen__legs', mirror=True, ao=.7, texel=.8)
        add(loft('sock', [(.287, .0, .39, .125, .125, 2), (.29, .005, .29, .115, .115, 2), (.293, .005, .19, .130, .134, 2)], seg=10, sub=1, cap=(.25, .25), capn=1), lambda P, N, Q: mix(fill(P, TEAL), CREAM, ((P[:, 2] * 15) % 1 < .48) * 1.), node='hen__legs', ao=.5)
        # --- wings: fists on hips
        def wing():
            o = []; return [loft('arm', [(.44, .02, 1.12, .15, .13, 2.1), (.74, .03, 1.05, .20, .10, 2.2), (.955, .02, .84, .215, .095, 2.2), (.86, -.08, .62, .17, .080, 2.2), (.70, -.16, .52, .10, .060, 2.1)], seg=10, sub=1, cap=(.4, .8), capn=1, ref=(1, 0, .6))]
        def fringe():
            o = []
            for k, (a, l) in enumerate(((.42, .36), (-.12, .42), (-.66, .40), (-1.20, .32))):      # overlapping fringe, one ragged edge
                b = V((.86 - .02 * k, .07 + .015 * (k % 2), .93 - .075 * k)); d = V((math.cos(a), .12, math.sin(a))); t = lambda u, y=0.: (*(b + d * l * u + V((0, y, 0))),)
                o.append(loft('f', [(*t(0), .10, .055, 2.1), (*t(.55, .01), .135, .058, 2.3), (*t(1, .03), .075, .040, 2.1)], seg=6, sub=1, cap=(0, .9), capn=1, ref=(0, 1, 0)))
            return o
        def wingp(P, N, Q): x, y, z = P.T; c = vary(fill(P, HB), P, .05, 3); rim, inn = scallops(y * .8 + .5, z * .8 - x * .5, .19, .13); c = mix(c, '#dd9444', rim * .7); return mix(c, HD, (1 - ss(.50, .85, z)) * .45)
        def fringep(P, N, Q):
            x, y, z = P.T; r = np.hypot(x - .84, z - .84); a = np.arctan2(z - .84, x - .84); c = vary(fill(P, RUST), P, .07, 3); c = mix(c, '#ef9a48', ss(.18, .32, r) * .7); c = mix(c, RUST2, ln((a * 1.85 + .27) % 1, .5, .07, .05) * .6); return mix(c, '#fff1d0', ss(.33, .37, r + .01 * np.sin(a * 40)))
        add(wing(), wingp, node='hen__wingL', mirror=True, ao=.6, lit=.6, texel=.8); add(fringe(), fringep, node='hen__wingL', mirror=True, ao=.5, lit=.5, texel=.8)
        # --- head
        H = 'hen__head'; HC, HR = V((0, -.08, 1.68)), V((.475, .42, .43))
        def headp(P, N, Q):
            x, y, z = P.T; c = fill(P, '#fff0cc'); c = mix(c, HD, ss(.05, .42, y) * .55); d = np.hypot((np.abs(x) - .37) * 1.1, z - 1.515); c = mix(c, '#ff7f62', (y < 0) * (1 - ss(.03, .09, d)) * .85); return vary(c, P, .03, 3)
        add(ball('skull', HC, HR, 2.35, seg=16, rings=8), headp, node=H, hi='sub', texel=1.15, ao=.8)
        n = 18; R = []                                              # neck cape: ragged feather hem, like a cracked shell
        for z, r, zz, yy in ((1.56, .40, 0, -.06), (1.40, .47, 0, -.05), (1.13, .60, .085, -.04), (1.18, .48, .03, -.03)):
            p = ring((0, yy, z), r, r * .93, n, rot=.07); p[:, 2] += zz * V([(-1) ** j * (1 + .3 * math.sin(j * 2.1)) for j in range(n)]); R.append(p)
        add(tube('cape', R, caps=(False, False)), lambda P, N, Q: (lambda a, z: vary(mix(mix(mix(fill(P, '#e88f3e'), '#ffd789', ss(1.26, 1.5, z)), RUST, (1 - ss(1.08, 1.27, z)) * .9), RUST2, ln(((a / (2 * pi) * 18 + .25) % 1), .5, .06, .07) * (z < 1.42) * .55), P, .06, 3))(np.arctan2(P[:, 1] + .04, P[:, 0]), P[:, 2]), node=H, texel=.8).nocull = True
        for sx in (1, -1):                                          # eyes: huge, half-lidded with resolve
            e = ball('eye', (sx * .195, -.430, 1.755), (.178, .095, .200), 2.15, seg=12, rings=6, rot=Euler((-.10, 0, sx * .32)).to_matrix())
            def eyep(P, N, Q, sx=sx):
                x, z = P[:, 0] - sx * .195, P[:, 2] - 1.755; ix = x + sx * .040; c = fill(P, '#fffefa'); d = np.hypot(ix, z + .012); c = mix(c, '#2a1650', 1 - ss(.100, .109, d)); c = mix(c, '#d0641f', ln(np.hypot(ix, z + .012), .084, .013) * ss(.02, -.07, z) * .95)
                c = mix(c, '#ffffff', 1 - ss(.032, .038, np.hypot(ix - .036, z - .036))); c = mix(c, '#ffffff', 1 - ss(.013, .017, np.hypot(ix + .042, z + .055)))
                lid = z - ((.088 if sx > 0 else .140) + (sx * x) * (.20 if sx > 0 else .16)); c = mix(c, '#eba85f', ss(-.004, .004, lid)); return mix(c, '#7a3524', ln(lid, .0, .011, .005))
            add(e, eyep, node=H, hi='sub', texel=1.5, ao=.3, lit=.15)
        def brow(sx, z0, z1, z2, z3):                              # mismatched: one pulled down, one cocked. Resolve, not rage
            return loft('brow', [(sx * .050, -.560, z0, .042, .040, 2.2), (sx * .16, -.578, z1, .068, .052, 2.3), (sx * .30, -.500, z2, .060, .048, 2.2), (sx * .42, -.38, z3, .022, .022, 2)], seg=8, sub=1, cap=(.8, .8), capn=1, ref=(0, -1, .3))
        add([brow(1, 1.862, 1.905, 1.945, 1.935), brow(-1, 1.925, 2.030, 2.075, 2.010)], lambda P, N, Q: vary(fill(P, RUST2), P, .08, 5), node=H, ao=.5, texel=.8)
        def beakp(P, N, Q):
            x, y, z = P.T; c = mix(fill(P, '#ffad1f'), '#ffd65c', ss(1.56, 1.66, z)); c = mix(c, '#e8761a', (1 - ss(1.40, 1.53, z)) * .7); c = mix(c, '#7a2f1c', disc(np.hypot(np.abs(x) - .052, (z - 1.605) * 1.4), .018, .3) * (y < -.5)); top = (N[:, 2] > .45) & (z < 1.47) & (y > -.68); und = (N[:, 2] < -.35) & (z > 1.44) & (y > -.66); c = mix(c, '#c42c4c', (top & (np.abs(x) < .098) | und & (np.abs(x) < .12)) * 1.); c = mix(c, '#ff95a0', (top & (np.hypot(x / .062, (y + .50) / .11) < 1)) * 1.); return vary(c, P, .03, 5)
        add([loft('beak', [(0, -.40, 1.560, .165, .110, 2.3), (0, -.56, 1.555, .142, .096, 2.3), (0, -.70, 1.515, .092, .070, 2.2), (.0, -.785, 1.450, .036, .038, 2)], seg=12, sub=1, cap=(0, .8), capn=1, ref=(0, 0, 1)),
             loft('jaw', [(0, -.40, 1.425, .135, .050, 2.3), (0, -.54, 1.375, .112, .046, 2.3), (.010, -.645, 1.362, .062, .034, 2.1)], seg=10, sub=1, cap=(0, .8), capn=1, ref=(0, 0, 1))], beakp, node=H, texel=1.0, ao=lambda P: np.where((P[:, 2] < 1.47) & (P[:, 1] > -.68), .35, .8))
        red = lambda P, N, Q: vary(mix(fill(P, FLAME), '#ff7a50', ss(1.98, 2.4, P[:, 2]) * .7), P, .07, 4)
        add([loft('wat', [(sx * .055, -.52, 1.37, .035, .035, 2), (sx * .076, -.555, 1.27, .070, .052, 2), (sx * .084, -.555, 1.19, .058, .044, 2)], seg=8, sub=1, cap=(0, .9), capn=1) for sx in (1, -1)], lambda P, N, Q: mix(fill(P, FLAME), '#b81f33', (1 - ss(1.16, 1.36, P[:, 2])) * .5), node=H, texel=.7)
        cm = [((0, -.22, 2.02), (.02, -.33, 2.14), (.04, -.40, 2.22), .085, .125), ((0, -.09, 2.02), (.02, -.12, 2.26), (.05, -.16, 2.42), .092, .160), ((0, .08, 2.02), (.03, .15, 2.23), (.11, .18, 2.36), .088, .145), ((0, .21, 1.96), (.01, .33, 2.07), (.03, .41, 2.13), .07, .115)]
        add([loft('comb', [(*a, w * .85, d * .92, 2.2), (*b, w * 1.05, d * 1.0, 2.2), (*c, w * .92, d * .80, 2.1)], seg=8, sub=1, cap=(0, .95), capn=1, ref=(0, 1, 0)) for a, b, c, w, d in cm], red, node=H, texel=.75)
        # Coop Control headset
        R = []
        for a in np.linspace(-1.42, 1.42, 9): s, c = math.sin(a), math.cos(a); o = V((s * .512, .02 + .05 * c, 1.68 + c * .475)); d = V((s, 0, c)); y = V((0, 1, 0)); R.append(V([o + y * .078 + d * -.02, o + y * .060 + d * .042, o - y * .060 + d * .042, o - y * .078 + d * -.02]))
        add(tube('strap', R, caps=(False, False)), lambda P, N, Q: mix(vary(fill(P, I2), P, .06, 3), '#7d76d8', ln(P[:, 1] - .045, .0, .022, .01) * .9), node=H, texel=.7)
        def cup(sx): q = Euler((0, sx * pi / 2, 0)).to_matrix(); return lambda z, r: [tuple(V((sx * .455, .0, 1.63)) + V(q @ Vector((math.cos(t) * r, math.sin(t) * r * .92, z)))) for t in np.arange(10) / 10 * 2 * pi]
        for sx in (1, -1):
            f = cup(sx); add(tube('cup', [f(-.03, .185), f(.05, .205), f(.115, .185), f(.135, .115)], caps=(False, True)), lambda P, N, Q: (lambda r, ax: mix(mix(mix(fill(P, I2), TEAL, ss(.500, .508, ax)), CREAM, 1 - ss(.112, .120, r)), TEAL2, ln(r, .060, .014) * 1.))(np.hypot((P[:, 1]) / .92, P[:, 2] - 1.63), np.abs(P[:, 0])), node=H, texel=.75)
        add(loft('boom', [(.54, -.02, 1.50, .030, .030, 2), (.54, -.24, 1.36, .030, .030, 2), (.42, -.48, 1.30, .030, .030, 2), (.25, -.63, 1.32, .030, .030, 2)], seg=6, sub=1, cap=(0, 0)), I2, node=H, texel=.6)
        add(ball('mic', (.215, -.645, 1.325), (.078, .064, .070), 2.2, seg=8, rings=4), lambda P, N, Q: mix(vary(fill(P, I1), P, .1, 20), TEAL, (P[:, 0] > .245) * 1.), node=H, texel=.7)
        add(loft('ant', [(-.565, .03, 1.76, .030, .030, 2), (-.605, .05, 2.02, .024, .024, 2), (-.63, .055, 2.18, .022, .022, 2)], seg=5, sub=1, cap=(0, 0)), TIN, node=H, texel=.5)
        add(ball('antb', (-.635, .055, 2.22), (.072, .072, .072), 2, seg=8, rings=4), lambda P, N, Q: mix(fill(P, YOLK), '#fff3c0', ss(2.21, 2.27, P[:, 2])), node=H, texel=.6, ao=.3)

# ================================================================= TREES, BUSH
class Egg:
    """Egg surface measured along its skin: pt(angle, s, h), s = 0 at the bottom pole .. L at the top, h = height above the skin."""
    def __init__(e, c, R, H, lean=(0, 0), fat=.20):
        t = np.linspace(0, pi, 400); e.r = R * np.sin(t) * (1 + fat * np.cos(t)); e.z = H * (1 - np.cos(t)) / 2; e.c, e.lean, e.H = V(c, float), lean, H
        e.s = np.r_[0, np.cumsum(np.hypot(np.diff(e.r), np.diff(e.z)))]; e.L = e.s[-1]
    def base(e, a, s): r, z = np.interp(s, e.s, e.r), np.interp(s, e.s, e.z); k = (z / e.H) ** 1.3; return e.c + V((math.cos(a) * r + e.lean[0] * k, math.sin(a) * r * .95 + e.lean[1] * k, z))
    def pt(e, a, s, h=0.):
        s = min(max(s, .02 * e.L), .995 * e.L); d = .03 * e.L; i = np.searchsorted(e.s, s); i0, i1 = max(i - 12, 0), min(i + 12, 399); dr, dz = e.r[i1] - e.r[i0], e.z[i1] - e.z[i0]; k = math.hypot(dr, dz); n = V((math.cos(a) * dz / k, math.sin(a) * dz / k, -dr / k)); return e.base(a, s) + n * h
def clump(E, a0, s0, da, l, thick, L, seed, rr):
    """One plump leaf cushion: L rounded lobes hanging down, rolled-under lip. Rows: tucked top, swell, belly, edge, lip."""
    W_ = da * np.interp(max(s0 - l * .6, 0), E.s, E.r); tw = (rr.random() - .5) * .28; amp = [1.0 + (rr.random() - .5) * .22 for _ in range(L)]; vs, uv, q, rows, F = [], [], [], [], []
    def lobe(u): x = (u + 1) / 2 * L; i = min(int(x), L - 1); return math.sin(min(max(x - i, 0), 1) * pi) ** .62, amp[i]
    for ri, n in enumerate((L + 1, 2 * L + 1, 4 * L + 1, 4 * L + 1, 2 * L + 1)):
        o = []
        for i in range(n):
            u = i / (n - 1) * 2 - 1
            if n == 4 * L + 1: x = i / 4; u = (math.floor(x) + (0, .20, .5, .80)[i % 4]) / L * 2 - 1 if i < n - 1 else 1.
            b, am = lobe(u); side = 1 - abs(u) ** 2.8 * .92; end = (.80 + .28 * b * am) * (1 - .13 * abs(u) ** 2)
            uu, v, h = ((u * .60, 0., -.10), (u * .93, .30, .80 * (1 - abs(u) ** 3 * .75)), (u, .70 * end, (.80 + .28 * b) * side), (u, end, (.36 + .16 * b) * side), (u * .94, end - .15, -.25))[ri]
            vv = v + tw * u * .4; o.append(len(vs)); vs.append(E.pt(a0 + uu * da, s0 - vv * l, h * thick)); y = v * l if ri < 4 else (end + .13) * l; uv.append((uu * W_, -y)); q.append((uu * W_, min(y, end * l), seed))
        rows.append(o)
    for A_, B_ in zip(rows, rows[1:]):                              # zip rows of different density
        i = j = 0; na, nb = len(A_) - 1, len(B_) - 1
        while i < na or j < nb:
            if j < nb and (i == na or (j + 1) / nb <= (i + 1) / na + 1e-9): F.append((A_[i], B_[j], B_[j + 1])); j += 1
            else: F.append((A_[i], B_[j], A_[i + 1])); i += 1
    return mesh('clump', vs, F, uv, q)
def tuftcap(E, l, thick, L, seed, rr, rot=0.):
    """The crown's bonnet: a closed, lobed cushion over the top pole."""
    vs, uv, q, F, rows = [], [], [], [], []; amp = [1 + (rr.random() - .5) * .2 for _ in range(L)]
    def put(a, rho, h, y=None): c = E.pt(a, E.L - rho * l, h * thick); vs.append(c); y = y or rho * l; uv.append((math.cos(a) * y, math.sin(a) * y)); q.append((math.cos(a) * rho * l, math.sin(a) * rho * l, seed + 100))
    vs.append(E.base(0, E.L) + V((0, 0, thick * .84))); uv.append((0, 0)); q.append((0, 0, seed + 100))
    for n, rho, h in ((L, .45, .96), (L * 4, .76, .82), (L * 4, 1, .34), (L * 2, .86, -.25)):
        o = []
        for i in range(n):
            x = i / n * L; f = x - int(x); f = (0, .20, .5, .80)[i % 4] if n == L * 4 else f; b = math.sin(f * pi) ** .62; a = rot + (int(x) + f) / L * 2 * pi; e = .80 + .28 * b * amp[int(x)]; o.append(len(vs)); put(a, rho * (e if rho > .5 else 1), h * (1 if h < 0 else .80 + .22 * b), (e + .13) * l if h < 0 else None)
        rows.append(o)
    F += [(0, rows[0][i], rows[0][(i + 1) % L]) for i in range(L)]
    for A_, B_ in zip(rows, rows[1:]):
        i = j = 0; na, nb = len(A_), len(B_)
        while i < na or j < nb:
            if j < nb and (i == na or (j + 1) / nb <= (i + 1) / na + 1e-9): F.append((A_[i % na], B_[j], B_[(j + 1) % nb])); j += 1
            else: F.append((A_[i], B_[j % nb], A_[(i + 1) % na])); i += 1
    return mesh('bonnet', vs, F, uv, q)
def leaves(base, light, dark, tip, size=.62, zz=(3., 8.)):
    """Painted leaves inside every cushion: rows of rounded leaves, each its own green, lighter to the tip."""
    def f(P, N, Q):
        x, y, s = Q.T; cap = s >= 100; s = s - 100 * cap; rho = np.hypot(x, y); a = np.arctan2(y, x); x = np.where(cap, a * np.maximum(np.round(rho / size) * size, size) , x); y = np.where(cap, rho, y); s = np.round(s, 1)
        sv = size * .70; row = np.floor(y / sv); f_ = x / size + .5 * (row % 2) + s * .37; col = np.floor(f_); fx = f_ - col - .5; yy = y / sv - row; k = 1 - yy - (np.abs(fx) * 2) ** 2.3 * .55; below = k < 0; row2 = row + below; col = np.where(below, np.floor(x / size + .5 * (row2 % 2) + s * .37), col); t = np.where(below, 0., yy)
        r = h1(row2 * 7.1 + col * 3.3 + s * 1.9); c = fill(P, base); c = tint(c, (h1(s * 2.7) - .5) * .16 + (r - .5) * .20); c = mix(c, light, ss(zz[0], zz[1], P[:, 2]) * .42); c = mix(c, light, ss(.25, .95, t) * .50); c = mix(c, tip, ss(.62, 1.0, t) * (r > .55) * .45); c = mix(c, dark, ln(k, 0, .055, .05) * .50 + (k < 0) * (k > -.22) * .28)
        return mix(vary(c, P, .05, .8), dark, ss(-.25, -.75, N[:, 2]) * .45)
    return f
def crown(c, R, H, lean, rows, cap, seed, thick, fat=.20):
    """rows = [(s0, count, length, lobes)] in shares of the skin length, bottom row first. Returns (core, clumps)."""
    E = Egg(c, R, H, lean, fat); rr = np.random.default_rng(seed); obs = []
    core = tube('core', [V([E.pt(a, s * E.L, 0.04 * R) for a in np.arange(10) / 10 * 2 * pi]) for s in (.05, .15, .28, .50, .72, .92)])
    for ri, (s0, n, l, L) in enumerate(rows):
        for i in range(n): obs.append(clump(E, (i + .5 * (ri % 2) + (rr.random() - .5) * .22) / n * 2 * pi + seed, (s0 + (rr.random() - .5) * .025) * E.L, 1.34 * pi / n, l * E.L * (1 + (rr.random() - .5) * .14), thick * (1 + (rr.random() - .5) * .18), L, round(ri * 1.7 + i * .3 + seed, 1), rr))
    obs.append(tuftcap(E, cap[0] * E.L, thick * cap[2] if len(cap) > 2 else thick, cap[1], round(seed + 8.3, 1), rr, rr.random())); return core, obs
def bark(P, N, Q): c = fill(P, '#a96c3e'); a = np.arctan2(P[:, 1], P[:, 0]); s = noise(np.stack([np.cos(a) * 3, np.sin(a) * 3, P[:, 2] * .7], 1), 1, 2); c = mix(c, '#74462f', ss(.54, .66, s) * .7); c = mix(c, '#d9a066', ss(.60, .75, 1 - s) * .5); return tint(c, -(1 - ss(0, 1.0, P[:, 2])) * .12 - ss(2.4, 3.2, P[:, 2]) * .15)
GR = leaves('#4db436', '#9ce03c', '#1f7a3c', '#e0f56a', .74, (3.5, 8.6)); GR2 = leaves('#35a84e', '#7fdc55', '#157052', '#ccf57c', .72, (3.2, 8.)); GR3 = leaves('#58bc38', '#a2e240', '#2b843a', '#e2f570', .42, (.1, 1.7))
def build_tree_a():
    with asset('tree_a', S=4.0, atlas='farm2'):
        add(loft('trunk', [(-.26, 0, .0, 1.02, .92, 2.3), (-.28, 0, .32, .78, .72, 2.2), (-.34, 0, 1.3, .57, .54, 2.1), (-.18, 0, 2.5, .53, .51, 2.1), (.15, 0, 3.8, .62, .58, 2)], seg=10, sub=1, cap=(0, 0)), bark, hi='sub', texel=.8, ao=.7)
        core, T_ = crown((-.15, 0, 2.70), 2.30, 5.9, (1.55, .1), [(.46, 5, .32, 3), (.67, 5, .33, 2), (.86, 4, .30, 2)], (.23, 5), 3, .82)
        add(core, lambda P, N, Q: vary(fill(P, '#3f9a40'), P, .1, 1), texel=.35, ao=.45, lit=.4).culld = .3; add(T_, GR, texel=1.0, ao=.62)
        # bird box that thinks it is a rocket
        bx = V((-.32, -1.10, 1.75)); add([lathe('box', [(.20, -.52), (.36, -.40), (.40, -.05), (.36, .30), (.22, .52)], 8, caps=(True, False))], lambda P, N, Q: mix(vary(fill(P, CREAM), P, .06, 3), FLAME, ln(P[:, 2] - bx[2] + .30 - np.abs(((np.arctan2(P[:, 1] - bx[1], P[:, 0] - bx[0]) / (2 * pi) * 8) % 1) - .5) * .14, 0, .035, .02) * 1.), texel=1.1)
        def po(rr, y): a = np.arange(12) / 12 * 2 * pi; return np.stack([np.cos(a) * rr * .92, np.full(12, y), .06 + np.sin(a) * rr], 1)
        add(tube('po', [po(.235, -.30), po(.225, -.44), po(.150, -.44), po(.140, -.40)], caps=(False, True)), lambda P, N, Q: (lambda r: mix(mix(fill(P, YOLK), '#ffd766', ln(r, .19, .02) * .7), '#2a2168', 1 - ss(.142, .150, r)))(np.hypot((P[:, 0] - bx[0] + .02) / .92, P[:, 2] - bx[2] - .06)), texel=1.6, ao=.5)
        cone = lathe('nose', [(.30, .46), (.27, .56), (.13, .86), (.04, .98)], 8, caps=(True, True)); add(cone, FLAME, texel=.8)
        fins = [plank('fin', (x * .28, -.02, -.22), (x * .50, -.04, -.62), .30, .09, (0, -1, 0), ends=0) for x in (-1, 1)]; add(fins, FLAME, texel=.6)
        for p in ASSETS['tree_a'].parts[-4:]:
            for o in (p.lo, p.hi): xf(o, Matrix.Translation(Vector(bx)) @ Euler((0, .10, 0)).to_matrix().to_4x4())
        add(plank('peg', (-.32, -.35, 1.32), (-.32, -1.15, 1.24), .24, .18, (0, 0, 1), ends=0), wood(), texel=.5)
def build_tree_b():
    with asset('tree_b', S=4.0, atlas='farm2'):
        add([loft('trunk', [(0, 0, 0, .86, .80, 2.3), (.03, 0, .32, .66, .60, 2.2), (.16, 0, 1.3, .47, .45, 2.1), (.02, 0, 2.3, .45, .43, 2.1), (-.25, 0, 3.9, .56, .54, 2)], seg=10, sub=1, cap=(0, 0)),
             loft('bough', [(.05, 0, 2.05, .30, .30, 2), (1.05, -.05, 2.95, .28, .28, 2), (2.05, -.08, 3.35, .25, .25, 2), (2.9, -.1, 3.75, .22, .22, 2)], seg=8, sub=1, cap=(0, .6), capn=1)], bark, hi='sub', texel=.8, ao=.7)
        core, T_ = crown((-.35, 0, 2.90), 2.05, 5.2, (-1.30, 0), [(.46, 6, .32, 2), (.67, 5, .33, 2), (.86, 4, .30, 2)], (.24, 5), 11, .76)
        core2, T2 = crown((2.85, -.05, 3.25), 1.12, 2.4, (.45, 0), [(.56, 5, .42, 2)], (.42, 5), 23, .42)
        add([core, core2], lambda P, N, Q: vary(fill(P, '#2f9054'), P, .1, 1), texel=.35, ao=.45, lit=.4).culld = .3; add(T_ + T2, GR2, texel=1.0, ao=.62)
        # tyre swing (hen-powered centrifuge)
        cx, cz = 1.62, 1.24; Ms = TR((cx, -.08, cz), (pi / 2, 0, 0)); pr = [(.36, -.12), (.42, -.20), (.70, -.20), (.78, -.11), (.78, .11), (.70, .20), (.42, .20), (.36, .12), (.36, -.12)]; sw = [xf(lathe('swing', pr, 14, caps=(False, False)), Ms)] + [xf(o, Ms) for o in lugs(.77, .36, 11, .075, one=True)]
        def typ(P, N, Q): r = np.hypot(P[:, 0] - cx, P[:, 2] - cz); y = np.abs(P[:, 1] + .08); c = vary(fill(P, '#4a4470'), P, .10, 2.5); c = mix(c, '#2e2848', ss(.70, .775, r) * (r < .79) * .55); c = mix(c, '#6c649a', ss(.79, .82, r) * .7); return mix(c, CREAM, ln(r, .56, .040) * .9 * (y > .10))
        add(sw, typ, texel=.7, ao=.6, lit=.6); add([plank('rp', (cx + s * .20, -.08, 1.95), (cx + s * .06, -.08, 3.05), .13, .13, ends=0) for s in (-1, 1)], ropep, texel=.4); add(rope('kn', (cx, -.08, 3.18), .33, .34, 8, 2, (1, 0, .38)), ropep, texel=.5)
BERRY = ((0, -2.05, .60), (0, -.70, .66), (0, .9, .62), (0, -1.45, .80), (1, -1.35, .66), (1, .5, .70), (2, -2.0, .70), (2, 2.4, .68))      # lump, angle, height on its skin
def build_bush():
    with asset('bush', S=2.4):
        BL = (((.10, 0, -.50), 1.25, 2.30, (-.10, .05), [(.74, 5, .38, 2)], (.38, 5), 5, .36), ((1.45, -.18, -.42), .82, 1.62, (.10, 0), [(.74, 4, .38, 2)], (.40, 4), 9, .27), ((-1.25, -.30, -.40), .72, 1.30, (-.06, 0), [], (.58, 5), 14, .26)); A_, B_, C_ = [crown(*b) for b in BL]
        vs, fs, spots = [], [], []
        for o in A_[1] + B_[1] + C_[1]: k = len(vs); vs += [v.co.copy() for v in o.data.vertices]; fs += [[i + k for i in f.vertices] for f in o.data.polygons]
        bv = BVHTree.FromPolygons(vs, fs)
        for b, a, t in BERRY: E = Egg(*BL[b][:4]); o, m = Vector(E.pt(a, t * E.L, 1.5)), Vector(E.pt(a, t * E.L, 0)); hit = bv.ray_cast(o, (m - o).normalized(), 3); spots.append(hit[0] + (o - m).normalized() * .05)
        add([A_[0], B_[0], C_[0]], lambda P, N, Q: vary(fill(P, '#3f9a40'), P, .1, 1), texel=.35, ao=.4, lit=.4); add(A_[1] + B_[1] + C_[1], GR3, texel=.85, ao=.6, lit=.6)
        def egg(c, r, M): return xf(ball('egg', (0, 0, 0), (r * .8, r * .8, r), 2, seg=8, rings=4), TR(c, M))
        add([egg((.62, -1.78, .27), .34, (.5, .55, 0)), egg((.10, -1.86, .22), .26, (.3, -.9, 0))], lambda P, N, Q: mix(vary(fill(P, CREAM), P, .05, 2), '#e0935a', ss(.66, .72, noise(P, 7, 2)) * .8), hi='sub', texel=1.0)
        add([ball('b', p, (.15, .15, .14), 2, seg=6, rings=2) for p in spots], lambda P, N, Q: mix(vary(fill(P, FLAME), P, .08, 3), '#ff9a72', ss(.35, .9, N[:, 2]) * .55), texel=.8, ao=.35, lit=.4)

# ================================================================= FENCES
def post(x, h, lean, w=.42, y=0., tw=0.):
    return plank('post', (x, y, -.05), (x + lean, y + lean * .3, h), w * 1.12, w * 1.05, w1=w * .84, t1=w * .8, c=.26, ends=1.0, twist=tw)
WD, WDK = wood(), wood('#a96d3e', '#6d4130', '#cc9156')
def build_fences():
    nail = lambda P, N, Q: fill(P, TIN2)
    with asset('fence_a', S=2.2):
        add([post(-2, 2.35, .10), plank('r', (-2.28, -.20, 1.62), (2.22, -.22, 1.74), .40, .17, bow=-.03, side=.05, mid=1, skew=(.3, -.2)), plank('r', (-2.15, -.20, .78), (2.30, -.19, .70), .44, .17, side=-.05, mid=1, skew=(-.2, .3))], WD)
        add([plank('pk', (-.70, -.36, .22), (-.62, -.37, 2.12), .40, .15, skew=(0, .35)), plank('pk', (.62, -.36, .18), (.56, -.37, 1.98), .42, .15, skew=(0, -.4))], wood(WOOD3, WOOD, '#f5cd8f'))
        add([bolt('n', (x, y, z), .055) for x, y, z in ((-1.95, -.29, 1.62), (-1.95, -.29, .78), (-.67, -.45, 1.66), (-.68, -.45, .75), (.58, -.45, 1.70), (.60, -.45, .74))], nail, texel=.6)
        add(rope('lash', (-1.94, -.05, 1.63), .33, .30, 8, 3, (.04, 0, 1), sq=1.05), ropep, texel=.7)
    with asset('fence_b', S=2.2):
        add([post(-2, 2.05, -.14, .46, tw=.3), plank('r', (-2.32, -.21, 1.52), (.42, -.24, 1.42), .40, .17, skew=(.3, .6)), plank('r', (-2.2, -.21, .66), (2.25, -.21, .80), .42, .17, side=.06, mid=1)], WD)
        add([plank('r2', (-.22, -.40, 1.62), (2.35, -.24, 1.46), .38, .16, skew=(-.5, .2)), plank('br', (-1.62, -.36, .42), (1.35, -.38, 1.95), .34, .14, side=.04, mid=1, skew=(.3, .3))], wood(WOOD3, WOOD, '#f5cd8f'))
        add(rope('lash', (.08, -.31, 1.49), .27, .46, 8, 4, (1, 0, -.02), sq=1.0), ropep, texel=.7); add([bolt('n', (x, y, z), .055) for x, y, z in ((-2.07, -.31, 1.52), (-2.02, -.31, .67), (-.85, -.47, .83), (1.95, -.35, 1.48))], nail, texel=.6)
        # one lost welly on the post
        add(loft('boot', [(0, 0, 1.88, .31, .31, 2), (0, 0, 2.04, .28, .28, 2), (0, 0, 2.46, .245, .245, 2), (.05, -.02, 2.76, .25, .27, 2.2), (.32, -.06, 2.88, .225, .19, 2.4), (.62, -.10, 2.86, .19, .16, 2.3)], seg=10, sub=1, cap=(.15, .8), capn=1, ref=(-1, 0, .85)), lambda P, N, Q: mix(mix(mix(vary(fill(P, TEAL), P, .08, 2), CREAM, (P[:, 2] < 1.98) * 1.), '#ffd36b', ss(2.955, 2.965, P[:, 2]) * 1.), TEAL2, ln((P[:, 0] * 7) % 1, .5, .15, .08) * (P[:, 2] > 2.98) * .9), node='fence_b__boot', hi='sub', texel=.9)
        for o in (ASSETS['fence_b'].parts[-1].lo, ASSETS['fence_b'].parts[-1].hi): xf(o, Matrix.Translation((-2.13, 0, 0)))
    with asset('fence_c', S=2.2):
        add([post(-2, 2.55, .05, .44, tw=-.25), plank('r', (-2.30, -.20, 1.86), (2.28, -.23, 1.60), .38, .17, bow=.02, side=-.07, mid=1), plank('r', (-2.25, -.20, .98), (-.42, -.21, .92), .42, .17, skew=(.2, -.9)), plank('r', (.72, -.21, .78), (2.3, -.2, .84), .42, .17, skew=(.9, .2)), plank('sn', (-.52, -.24, .18), (.86, -.42, .10), .40, .16, (0, -.35, 1), skew=(.8, -.7))], WD)
        # little sign: hens this way up
        add(plank('sg', (-.62, -.40, 1.62), (.84, -.42, 1.50), .74, .13, c=.3), lambda P, N, Q: (lambda x, z: mix(mix(mix(vary(fill(P, CREAM), P, .05, 2), I2, 1 - ss(.92, 1., eggd(x / .21, (z + .02) / .26))), CREAM, (np.abs(z + .02 - (np.abs(((x * 9) % 1) - .5) * .11)) < .022) * (eggd(x / .21, (z + .02) / .26) < .9)), FLAME, ln(np.abs(x) - .30 - np.abs(z) * .6, .10, .032) * (np.abs(z) < .16)))(Q[:, 0], -Q[:, 1]), node='fence_c__sign', texel=1.4)
        add([bolt('n', (x, y, z), .055) for x, y, z in ((-1.96, -.30, 1.86), (-1.97, -.30, .97))], nail, texel=.6); add([bolt('n', q, .055) for q in ((-.50, -.49, 1.80), (.72, -.50, 1.70), (-.5, -.49, 1.42), (.72, -.5, 1.30))], nail, node='fence_c__sign', texel=.6); add(rope('lash', (-1.96, -.05, .97), .345, .34, 8, 3, (0, 0, 1), sq=1.05), ropep, texel=.7)
    with asset('fence_post', S=2.2): add(post(0, 2.45, -.08, .46, tw=.2), WD); add(rope('lash', (-.05, 0, 1.68), .31, .30, 8, 3), ropep, texel=.7)

# ================================================================= PROPS
def torus(name, c, R0, r, n=12, m=6, M=None, sq=1.0):
    vs, uv, fs = [], [], []
    for i in range(n + 1):
        a = i / n * 2 * pi
        for j in range(m + 1): b = j / m * 2 * pi; vs.append(((R0 + r * math.cos(b)) * math.cos(a), (R0 + r * math.cos(b)) * math.sin(a), r * sq * math.sin(b))); uv.append((a * R0, b * r))
    I = lambda i, j: i * (m + 1) + j; idx = {}; bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); W = {(i % n, j % m): bm.verts.new(vs[I(i % n, j % m)]) for i in range(n) for j in range(m)}
    for i in range(n):
        for j in range(m):
            k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = bm.faces.new([W[(a % n, b % m)] for a, b in k]); f.smooth = True
            for l, (a, b) in zip(f.loops, k): l[ul].uv = uv[I(a, b)]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); xf(o, Matrix.Translation(c) @ (M.to_4x4() if M else Matrix())); return o
def lugs(R0, W, n, h, one=False, wa=None, r_end=None, sink=.35):
    """Chevron tread on a tyre round Z: bevelled blocks laid out on the curve and sunk into the rubber. one = plain bars right across (small tyres)."""
    out = []; wa = wa or pi / n * .92; r_end = r_end or R0 - .10
    for i in range(n * (1 if one else 2)):
        s = 1 if one else (1 if i % 2 else -1); k = i if one else i // 2 + (.5 if s > 0 else 0); a0 = k / n * 2 * pi; lean = 0 if one else .30; R = []; st = ((-.5, 0), (.5, 0)) if one else ((.53, 0), (.02, 1)) if s > 0 else ((-.02, 1), (-.53, 0))
        for up, sh in (((-sink * h, 1.12), (h, .84)) if one else ((-sink * h, 1.12), (h * .70, .98), (h, .72))):
            ring_ = []
            for (z, t), e in zip(st, (-1, 1)):
                for d in ((-1, 1) if e < 0 else (1, -1)): a = a0 + lean * t + d * wa / 2 * sh; r = R0 + up - (.0 if t or one else .045); zz = (z - e * (.10 if up == h else 0) * (1 if not one else .6)) * W; ring_.append((math.cos(a) * r, math.sin(a) * r, zz))
            R.append(V(ring_))
        o = tube('lug', R, caps=(False, False)); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); f = bm.faces.new(bm.verts[len(bm.verts) - 4:]); f.smooth = True; ul = bm.loops.layers.uv.active; C = V((math.cos(a0), math.sin(a0), 0)); T_ = V((-C[1], C[0], 0))
        for l in f.loops: l[ul].uv = (V(l.vert.co) @ T_ + 3, l.vert.co.z)
        c = f.calc_center_median(); bm.normal_update()
        if f.normal.dot(Vector((c.x, c.y, 0))) < 0: f.normal_flip()
        bm.to_mesh(o.data); bm.free(); out.append(o)
    return out
def build_props():
    with asset('churn', S=1.9):
        dent = lambda P, N: -.10 * np.exp(-(((P[:, 0] + .45) / .30) ** 2 + ((P[:, 2] - .72) / .26) ** 2)) * (P[:, 1] < .2)
        def ch(P, N, Q):
            x, y, z = P.T; c = vary(fill(P, TIN), P, .08, (1.5, 1.5, .8), 2); c = mix(c, '#dfe5f5', ss(.62, .8, noise(P, (9, 9, .7), 4)) * .45); c = mix(c, TIN2, (1 - ss(.0, .5, z)) * .45); c = mix(c, TEAL, ((z > .98) & (z < 1.16)) * 1.); c = mix(c, CREAM, ln(z, .955, .016, .006) + ln(z, 1.185, .016, .006))
            u, v = x / .27, (z - .56) / .31; d = eggd(u, v); f = y < 0; c = mix(c, CREAM, f * (1 - ss(.96, 1.02, d))); fl = eggd(u / .55, (v + .18) / .55) + .22 * np.sin(u * 9) * ss(-.1, .6, v); c = mix(c, FLAME, f * (1 - ss(.92, 1.0, fl))); c = mix(c, YOLK, f * (1 - ss(.50, .58, fl))); return mix(c, '#b06a45', ss(.70, .80, noise(P, 3.2, 9)) * .55 * (z < .4))
        add(lathe('can', [(.60, .0), (.68, .06), (.70, .30), (.67, .92), (.67, 1.20), (.60, 1.36), (.40, 1.60), (.355, 1.74), (.44, 1.86), (.44, 1.92)], 16, caps=(True, False)), ch, fold=dent, texel=1.0)
        add([lathe('lid', [(.40, 1.90), (.50, 1.93), (.50, 2.02), (.36, 2.12), (.12, 2.17)], 14, caps=(False, True)), loft('knob', [(-.16, 0, 2.12, .055, .055, 2), (-.12, 0, 2.29, .055, .055, 2), (.12, 0, 2.30, .055, .055, 2), (.16, 0, 2.12, .055, .055, 2)], seg=6, sub=1, cap=(0, 0))], lambda P, N, Q: mix(vary(fill(P, '#aab4d6'), P, .08, 3), FLAME, (P[:, 2] > 2.185) * 1.), texel=.8)
        add([loft('ear', [(s * .60, 0, 1.36, .055, .075, 2.4), (s * .86, 0, 1.42, .06, .075, 2.4), (s * .86, 0, 1.64, .06, .075, 2.4), (s * .42, 0, 1.70, .055, .07, 2.4)], seg=6, sub=2, cap=(0, 0)) for s in (-1, 1)], flat(TIN2, .1, 3), texel=.6)
        add([loft('hose', [(.0, -.62, .22, .07, .07, 2), (.10, -.92, .12, .07, .07, 2), (.52, -1.05, .08, .07, .07, 2), (.86, -.82, .08, .07, .07, 2), (.80, -.52, .08, .07, .07, 2), (.98, -.40, .17, .075, .075, 2)], seg=6, sub=2, cap=(0, 0)), lathe('spout', [(.12, -.10), (.13, .06), (.10, .10)], 8)], lambda P, N, Q: mix(fill(P, I2), TEAL, ((P[:, 0] * 5 + P[:, 1] * 5) % 1 < .35) * .9), texel=.6)
        o = ASSETS['churn'].parts[-1]
    with asset('tyre', S=1.9):
        def tyre(R0, W, n, r_in):                                  # tractor tyre round Z with fat chevron lugs
            m = 18; b = lathe('tyre', [(r_in - .06, -W * .22), (r_in, -W * .36), (r_in + .10, -W * .47), (R0 - .14, -W * .5), (R0 - .02, -W * .34), (R0 - .02, W * .34), (R0 - .14, W * .5), (r_in + .10, W * .47), (r_in, W * .36), (r_in - .06, W * .22)], m, caps=(False, False))
            lg = lugs(R0 - .02, W, n, .13)
            hub = lathe('hub', [(r_in + .03, -W * .20), (r_in + .03, W * .26), (r_in - .07, W * .32), (r_in - .14, W * .14), (.20, W * .18), (.17, W * .30), (.09, W * .33)], 14, caps=(True, True)); bl = [bolt('b', (math.cos(a) * r_in * .56, math.sin(a) * r_in * .56, W * .16), .055, (0, 0, 1), 6, .8) for a in np.arange(5) / 5 * 2 * pi]
            return b, lg, hub, bl
        def rubp(P, N, Q): r = np.hypot(P[:, 0], P[:, 1]); c = vary(fill(P, '#4a4470'), P, .08, 2.0); c = mix(c, '#2e2848', ss(1.06, 1.15, r) * (r < 1.175) * .6); c = mix(c, '#6c649a', ln(r, .98, .022) * .9 + ln(r, .80, .02) * .7); return mix(c, '#b98a5c', ss(.62, .78, noise(P, 1.9, 3)) * .28)
        b, lg, hub, bl = tyre(1.18, .74, 9, .58); add(b, rubp, texel=.9, ao=.8); add(lg, lambda P, N, Q: mix(vary(fill(P, '#5d5688'), P, .08, 2.0), '#8a82ba', ss(1.24, 1.28, np.hypot(P[:, 0], P[:, 1])) * .55), texel=.6, ao=.55, lit=.5)
        add([hub], lambda P, N, Q: (lambda r: mix(mix(vary(fill(P, FLAME), P, .08, 3), '#a82634', ln(r, .50, .05) * .8), CREAM, (r < .20) * 1.))(np.hypot(P[:, 0], P[:, 1])), texel=.8); add(bl, YOLK, texel=.6)
        A = ASSETS['tyre']; M1 = TR((0, 0, .375), (0, 0, .3))
        for p in A.parts:
            for o in (p.lo, p.hi): xf(o, M1)
            f = p.paint; p.paint = (lambda f: lambda P, N, Q: f(((P - V((0, 0, .375)))), N, Q))(f)
        M2 = TR((.45, -1.42, .74), (0, 0, 0)) @ Euler((1.12, 0, .35)).to_matrix().to_4x4() @ Matrix.Scale(.66, 4) @ M1.inverted()
        for p in list(A.parts): clone(p, M2)
    with asset('crate_eggs', S=1.9):
        W, D, Hh = 1.02, .72, .98; bd = []
        for s in (-1, 1):
            for i, z in enumerate((.22, .58, .92)): bd += [plank('s', (-W - .06, s * D, z + .015 * s), (W + .06, s * D, z - .02 * s), .30, .10, (0, s, 0), ends=0)]; bd += [plank('e', (s * W, -D, z), (s * W, D, z + .02), .30, .10, (s, 0, 0), ends=0)]
        add(bd, wood('#d39a58', '#97602f', '#ecbd7c'), texel=.95); add([plank('c', (sx * (W - .03), sy * (D + .07), 0), (sx * (W - .03), sy * (D + .07), 1.14 + .03 * sx * sy), .26, .12, (0, sy, 0), ends=.6) for sx in (-1, 1) for sy in (-1, 1)], WDK, texel=.8)
        def st(P, N): return .05 * np.sin(P[:, 0] * 17 + P[:, 1] * 9) + .04 * np.sin(P[:, 1] * 23)
        add(ball('straw', (0, 0, .80), (1.0, .70, .34), 3.2, seg=14, rings=5), straw, fold=st, texel=.6)
        egg = lambda c, r, e: xf(ball('egg', (0, 0, 0), (r * .79, r * .79, r), 2, seg=12, rings=7), TR(c, e))
        EG = [((-.56, -.28, 1.26), .38, (.1, -.3, 0)), ((.12, -.34, 1.33), .41, (.25, .12, 0)), ((.66, -.18, 1.24), .36, (0, .5, 0)), ((-.18, .30, 1.30), .38, (-.3, -.1, 0)), ((.45, .33, 1.32), .38, (-.2, .3, 0))]
        def ep(P, N, Q):
            x, y, z = P.T; c = vary(fill(P, CREAM), P, .05, 1.5); c = mix(c, '#d98d56', ss(.68, .73, noise(P, 8, 2)) * (x < -.25) * .9); m = (x > .35) * (y < .1); c = mix(c, '#a9dcd2', m * .75); k = (np.abs(x - .12) < .36) * (y < .02); zz = np.abs(((x * 4.6) % 1) - .5) * .15
            c = mix(c, '#6a4a5e', k * ln(z - 1.42 - zz, 0, .013, .012) * .9); return tint(c, -(1 - ss(1.0, 1.35, z)) * .12)
        add([egg(*e) for e in EG], ep, hi='sub', texel=.95)
        sp = []; rr = np.random.default_rng(5)
        for i in range(9): a = rr.random() * 6.28; x, y = math.cos(a) * W * .95, math.sin(a) * D * .95; sp.append(plank('st', (x * .7, y * .7, 1.0), (x * 1.15, y * 1.2, 1.12 - rr.random() * .28), .07, .05, (0, 0, 1), ends=0, c=.1))
        add(sp, lambda P, N, Q: tint(fill(P, STRAW3), h1(Q[:, 2]) * .2 - .15), texel=.5)
        add([plank('lab', (-.42, -.80, .50), (.44, -.81, .54), .60, .06, ends=0, c=.1)], lambda P, N, Q: (lambda x, z: mix(mix(mix(vary(fill(P, CREAM), P, .04, 3), FLAME, 1 - ss(.94, 1.02, eggd((x + .14) / .145, z / .19))), I2, (np.abs(x - .18) < .035) * (z < .08) * (z > -.18) + (np.abs(x - .18) < (.19 - z) * .85) * (z > .06) * (z < .19)), RED2, ln(np.maximum(np.abs(x) / .40, np.abs(z) / .27), .93, .035)))(Q[:, 0], -Q[:, 1]), texel=1.6)
    with asset('barrow', S=2.0):                                   # wheelbarrow full of moon
        def tray():
            def rg(z, w, d0, d1, i=0): return V([(-w + i, d1 - i, z), (-w * .96 + i, 0, z), (-w * .78 + i, d0 + i, z), (0, d0 - .05 + i, z), (w * .78 - i, d0 + i, z), (w * .96 - i, 0, z), (w - i, d1 - i, z), (0, d1 + .03 - i, z)])
            return tube('tray', [rg(.52, .46, -.62, .58), rg(.60, .56, -.78, .66), rg(1.08, .82, -1.12, .90), rg(1.17, .86, -1.17, .94), rg(1.15, .80, -1.10, .88), rg(.78, .62, -.85, .7)], caps=(True, True))
        add(tray(), lambda P, N, Q: mix(mix(vary(mix(fill(P, TEAL), TEAL2, (1 - ss(.5, .95, P[:, 2])) * .5), P, .08, 2), CREAM, ss(1.10, 1.115, P[:, 2]) * 1.), '#b5653a', ss(.70, .78, noise(P, 3.5, 7)) * .7 * (P[:, 2] < 1.1)), texel=.9)
        add([plank('hd', (s * .30, -1.25, .42), (s * .62, 1.72, 1.06), .17, .19, (0, 0, 1), c=.3) for s in (-1, 1)], WD, texel=.8); add([loft('grip', [(s * .585, 1.40, .99, .125, .125, 2), (s * .625, 1.78, 1.07, .125, .125, 2)], seg=8, sub=1, cap=(.4, .4), capn=1) for s in (-1, 1)], FLAME, texel=.6)
        add([plank('lg', (s * .50, .62, .66), (s * .62, .72, .0), .20, .17, (0, -1, 0)) for s in (-1, 1)] + [plank('cx', (-.66, .68, .30), (.66, .68, .30), .15, .12, ends=0)], WDK, texel=.6)
        w = lathe('wh', [(.27, -.10), (.42, -.14), (.44, .0), (.42, .14), (.27, .10)], 16, caps=(False, False)); hb = lathe('whb', [(.29, -.08), (.12, -.11), (.10, -.20), (.10, .20), (.12, .11), (.29, .08)], 12, caps=(True, True)); Mw = TR((0, -1.32, .44), (0, pi / 2, 0)); add(xf(w, Mw), lambda P, N, Q: vary(fill(P, RUB), P, .1, 4), texel=.7); add(xf(hb, Mw), lambda P, N, Q: mix(fill(P, YOLK), '#d9721b', (np.abs(P[:, 0]) > .12) * .9), texel=.6)
        mo = ball('moon', (.02, -.12, 1.36), (.74, .80, .56), 2.3, seg=18, rings=10); CRs = [((-.36, -.66, 1.60), .25), ((.30, -.62, 1.70), .20), ((.06, -.05, 1.93), .30), ((-.55, .05, 1.62), .19), ((.58, .0, 1.62), .24), ((.02, -.90, 1.40), .17), ((.1, .5, 1.75), .24)]
        def crat(P, N):
            h = .05 * (fbm(P, 2.2, 3) - .5)
            for c, r in CRs: d = np.linalg.norm(P - V(c), axis=1) / r; h = h - .085 * (r / .2) * (1 - ss(.35, .95, d)) + .035 * g(d, 1.10, .18)
            return h
        def mp(P, N, Q):
            c = vary(fill(P, '#c3c6ec'), P, .09, 2)
            for q, r in CRs: d = np.linalg.norm(P - V(q), axis=1) / r; c = mix(c, '#7f76cc', (1 - ss(.62, .98, d)) * .95); c = mix(c, '#ffffff', ln(d, 1.06, .10, .08) * .7)
            return c
        add(mo, mp, hi='sub', sub=2, fold=crat, texel=.9).nocull = True
        add([plank('pole', (-.36, .16, 1.55), (-.52, .22, 2.72), .085, .085, ends=0)], WD, texel=.4); fv = [(-.52 + .0, .22, 2.68), (-.10, .10, 2.72), (.34, .20, 2.58), (.10, .20, 2.42), (.30, .24, 2.26), (-.14, .14, 2.26), (-.47, .20, 2.24)]
        fv2 = [(x, y + .035, z) for x, y, z in fv]; F = [(0, 6, 5, 1), (1, 5, 3), (1, 3, 2), (3, 5, 4)]; add(mesh('flag', fv + fv2, F + [tuple(i + 7 for i in f[::-1]) for f in F] + [(i, (i + 1) % 7, (i + 1) % 7 + 7, i + 7) for i in range(7)]), lambda P, N, Q: mix(mix(fill(P, FLAME), '#ff6a45', ss(-.4, .3, P[:, 0]) * .5), CREAM, 1 - ss(.92, 1.02, eggd((P[:, 0] + .17) / .13, (P[:, 2] - 2.48) / .165))), uv='smart', texel=1.1)
    with asset('hay', S=2.0):
        def bale(c, s, e): bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = 'bale'; o.scale = s; bpy.ops.object.transform_apply(scale=True); m = o.modifiers.new('s', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = 2; apply_mods(o); bevel(o, .13, 1, 50); return o
        def lump(P, N): return .05 * (fbm(P, 2.4, 2) - .5) * 2 - .075 * np.maximum(g(np.abs(P[:, 0]), .48, .07), 0)
        def twine(P, N, Q): return mix(straw(P, N, Q), '#8a3f3a', ln(np.abs(P[:, 0]), .48, .042, .015) * 1.)
        b = bale(0, (2.2, 1.25, 1.1), 0); add(b, twine, hi='sub', sub=2, fold=lump, uv='smart', texel=.95)
        for o in (ASSETS['hay'].parts[-1].lo, ASSETS['hay'].parts[-1].hi): pass
        p = ASSETS['hay'].parts[-1]; M1 = TR((0, 0, .53)); f0 = p.paint; p.paint = lambda P, N, Q: f0(P - V((0, 0, .53)), N, Q)
        for o in (p.lo, p.hi): xf(o, M1)
        clone(p, TR((.18, .10, 1.45), (.0, .04, .42), .80) @ M1.inverted()); ASSETS['hay'].soloclone = True
        rr = np.random.default_rng(8); sp = []                      # a few fat straws, all lying outwards and down
        for x, y, z, dx, dy, dz in ((-.75, -.60, .80, -.10, -.34, -.10), (.15, -.60, .42, .12, -.36, -.12), (.82, -.58, .92, .16, -.30, .06), (-1.06, .10, .55, -.36, .06, -.12), (1.08, -.15, .35, .36, -.10, -.10), (-.25, .60, .72, -.10, .36, -.08), (.62, .60, .38, .14, .34, -.10), (.98, .28, 1.62, .34, .10, .04), (-.55, -.34, 1.55, -.24, -.26, -.04)):
            sp.append(plank('st', (x, y, z), (x + dx, y + dy, z + dz), .15, .09, (0, 0, 1), w1=.07, t1=.05, ends=0, c=.25))
        for x, y, a in ((-1.10, -.95, .5), (.55, -.98, -.25), (1.45, -.55, 1.2), (-.6, 1.0, 2.6), (1.0, .98, .4)): sp.append(plank('st', (x, y, .045), (x + .42 * math.cos(a), y + .42 * math.sin(a), .05), .14, .08, (0, 0, 1), w1=.09, ends=0, c=.25))
        add(sp, lambda P, N, Q: tint(fill(P, '#ffd863'), h1(Q[:, 2]) * .30 - .14), texel=.5, ao=.35, lit=.4)
        b, a = V((-.16, -.02, 1.98)), V((-.98, -.44, 3.72)); u = (b - a) / np.linalg.norm(b - a); sd = np.cross(u, (0, -1, 0)); sd /= np.linalg.norm(sd); k = lambda t, x: tuple(b + u * t + sd * x)      # stabbed in, not parked beside it
        F_ = [add([plank('hn', tuple(a), tuple(b + u * .06), .17, .17, (0, -1, 0), c=.3)], wood('#c47c42'), texel=.7, lit=.6), add(loft('grip', [(*(a - sd * .24), .085, .085, 2), (*(a - u * .03), .10, .10, 2), (*(a + sd * .24), .085, .085, 2)], seg=8, sub=1, cap=(.7, .7), capn=1), FLAME, texel=.7, lit=.6)]
        F_.append(add([loft('tn', [(*k(-.10, x * .10), .065, .065, 2), (*k(.03, x * .85), .065, .065, 2), (*k(.16, x), .060, .060, 2), (*k(.50, x), .050, .050, 2)], seg=6, sub=1, cap=(.5, 0), capn=1) for x in (-.27, 0.001, .27)] + [rope('fr', k(-.14, 0), .125, .20, 8, 1, tuple(u))], flat('#8f97c4', .1, 3), texel=.6, lit=.6))
        for p in F_: p.ghost = True
    with asset('drum', S=1.9):                                     # rocket fuel, corn grade
        prof = [(.60, .03), (.63, .08), (.60, .14), (.60, .52), (.645, .58), (.60, .64), (.60, 1.06), (.645, 1.12), (.60, 1.18), (.60, 1.56), (.63, 1.62), (.60, 1.67), (.55, 1.62)]
        dent = lambda P, N: -.10 * np.exp(-(((P[:, 0] - .42) / .24) ** 2 + ((P[:, 2] - 1.34) / .17) ** 2)) * (P[:, 1] < .1)
        def dr(P, N, Q):
            x, y, z = P.T; c = vary(fill(P, FLAME), P, .08, (1.2, 1.2, .8), 3); c = mix(c, '#b32436', (1 - ss(.0, .5, z)) * .5); c = mix(c, CREAM, (z > .655) * (z < 1.045) * 1.); u, v = x / .15, (z - .84) / .185; f = y < 0
            d = eggd(u, v); c = mix(c, YOLK, f * (1 - ss(.94, 1.02, d))); c = mix(c, '#e08a14', f * (d < .94) * np.maximum(ln((u * 2.2) % 1, .5, .09, .1), ln((v * 3 + .5 * (np.floor(u * 2.2) % 2)) % 1, .5, .08, .1)) * .8); lf = np.abs(np.abs(u) - .95 - (v + .4) * .28); c = mix(c, '#35a84a', f * (np.abs(v + .45) < .62) * (1 - ss(.24, .32, lf))); c = mix(c, '#8f3a2c', ss(.68, .78, noise(P, 3.1, 12)) * .7 * ((z < .5) | (z > 1.2))); return c
        add(lathe('drum', prof, 16, caps=(True, True)), dr, fold=dent, texel=1.0)
        add([lathe('cap', [(.13, 1.60), (.15, 1.66), (.13, 1.74), (.08, 1.77)], 8, c=(.24, -.26), caps=(False, True))], YOLK, texel=.6, ao=.35)
        fn = [ring((-.18, -.05, z), r, r, 12) for z, r in ((1.58, .085), (1.80, .095), (2.12, .33), (2.17, .345), (2.13, .30), (1.86, .06))]; add(tube('funnel', fn, caps=(False, True)), lambda P, N, Q: mix(vary(fill(P, TIN), P, .1, 3), I1, (np.hypot(P[:, 0] + .18, P[:, 1] + .05) < .09) * (P[:, 2] < 1.9) * .0 + (N[:, 2] > .2) * .25), texel=.7)
        add(plank('blk', (-.62, -.62, .10), (.10, -.86, .10), .26, .20, (0, -.3, 1)), WD, texel=.6)
        A = ASSETS['drum']; Mt = TR((0, 0, .03), (.055, .05, .5))
    with asset('slab', S=2.4):
        P_ = V([(-1.42, .88), (-1.55, .1), (-1.36, -.84), (-.4, -1.02), (.72, -.94), (1.42, -.80), (1.56, .06), (1.34, .92), (.3, 1.03)]); nx = np.roll(P_, -1, 0); P_ = np.stack([P_ * .80 + nx * .20, P_ * .20 + nx * .80], 1).reshape(-1, 2)
        R = [np.c_[P_ * k, np.full(18, z)] for k, z in ((.985, 0.), (1.0, .05), (1.0, .13), (.985, .185), (.94, .22))]; add(tube('slab', R, caps=(False, True)), lambda P, N, Q: (lambda c: mix(c, '#c4935a', ss(.60, .72, fbm(P, 1.6, 4)) * .30))(mix(vary(fill(P, '#dcb079'), P, .08, .9, 2), '#a97a48', (1 - ss(.10, .19, P[:, 2])) * .7)), texel=.9)
        st = []; ST = [(x, y) for y in (-.50, .46) for x in (-.93, 0., .93)]
        for x, y in ST:                                              # hen's-egg studs, 2:3, all pointing the way you walk
            th = np.arange(12) / 12 * 2 * pi; o = lambda k: np.stack([np.cos(th) * .265 * k * (1 - .16 * np.sin(th)), np.sin(th) * .385 * k], 1) + V((x, y)); st.append(tube('stud', [np.c_[o(k), np.full(12, z)] for k, z in ((1.03, .20), (1.0, .285), (.84, .335))], caps=(False, True)))
        def studp(P, N, Q): d = np.min([np.hypot((P[:, 0] - x) / (.265 * (1 - .16 * np.clip((P[:, 1] - y) / .385, -1, 1))), (P[:, 1] - y) / .385) for x, y in ST], 0); return mix(mix(vary(fill(P, '#f6d9a2'), P, .05, 1.2, 6), '#fff0cb', (1 - ss(.80, .90, d)) * .6), '#b98850', (1 - ss(.225, .275, P[:, 2])) * .8)
        add(st, studp, texel=.9)

# ================================================================= WALL (32 straight sections, radius 56)
NSEG = 32; WL = 2 * 56 * math.tan(pi / NSEG)
def boards(x0, x1, z0, z1, n, seed, y=-.30, tops=None):
    r = np.random.default_rng(seed); e = np.linspace(x0, x1, n + 1); e[1:-1] += (r.random(n - 1) - .5) * .16; vs, fs, uv, q = [], [], [], []
    for i in range(n):
        a, b = e[i], e[i + 1]; d = y - r.random() * .09; gx, gy = .045, y + .10; t = z1; o = len(vs); k = .075; bt = (r.random() - .5) * .05
        for z in (z0, t): m = bt if z == t else -bt; vs += [(a, gy, z), (a + gx + k * .4 + m, d, z), (b - gx - k * .4 + m, d, z), (b, gy, z)]; uv += [(a - .02, z), (a + .1, z), (b - .1, z), (b + .02, z)]; q += [(z - 2.2, u, i + seed * 31) for u in ((a - b) / 2, (a - b) / 2 * .8, (b - a) / 2 * .8, (b - a) / 2)]
        fs += [(o + j, o + j + 1, o + 5 + j, o + 4 + j) for j in range(3)]
    return mesh('boards', vs, fs, uv, q)
def barnred(P, N, Q, amt=1.0):
    s = np.round(Q[:, 2]); r = h1(s * 1.7); c = fill(P, RED); c = tint(c, (r - .5) * .34); c = mix(c, RED3, (r > .82) * .35); n = noise(np.stack([Q[:, 0] * .55, Q[:, 1] * 7, s * 3.1], 1), 1, 2); c = mix(c, RED2, ss(.56, .70, n) * .55); c = mix(c, '#d9694c', ss(.64, .80, noise(np.stack([Q[:, 0] * 1.1, Q[:, 1] * 12, s * 3.1], 1), 1, 8)) * .35)
    c = tint(c, -(1 - ss(.45, 2.0, P[:, 2])) * .24); w = noise(np.stack([P[:, 0] * 2.4, 0 * P[:, 0], P[:, 2] * .9], 1), 1, 4); c = mix(c, '#c98a6a', ss(.72, .80, w) * (1 - ss(.7, 1.6, P[:, 2])) * .6); k = Q[:, 1]
    for z in (.95, 3.55): c = mix(c, '#5b2030', disc(np.hypot(np.abs(k) - .30, P[:, 2] - z), .045, .3) * .9)
    return c
CAPP = {}
def wall_common():
    """Cap with studs, sill, back and joint post: one set of texels for all wall pieces."""
    r = np.random.default_rng(2); X = WL / 2; x = np.linspace(-X, X, 5); R = []
    for i, xx in enumerate(x): dz = [0, .05, -.03, .04, 0][i]; R.append(V([(xx, y, z + dz) for y, z in ((.62, 4.55), (.60, 4.86), (.42, 5.02), (-.52, 5.02), (-.74, 4.88), (-.80, 4.48), (-.66, 4.36), (.5, 4.36))]))
    def shellp(P, N, Q):                                               # speckled hen's egg, not snow
        c = vary(fill(P, '#ffdca4'), P, .07, .8, 3); c = mix(c, '#fff0cf', ss(4.9, 5.2, P[:, 2]) * .7); c = mix(c, '#eeb873', (1 - ss(4.2, 4.6, P[:, 2])) * .6); sp = noise(P, 5.5, 2); c = mix(c, '#b8733f', ss(.80, .84, sp) * .6); return mix(c, '#c98a50', ss(.80, .84, noise(P, 11, 6)) * .7)
    cap_p = lambda P, N, Q: mix(shellp(P, N, Q), RED2, ln(P[:, 2], 4.50, .040, .02) * (N[:, 1] < -.3) * .75)
    cap = add(tube('cap', R, caps=(False, False)), cap_p, texel=.8); ed = np.linspace(-X, X, 9); ed[1:-1] += (r.random(7) - .5) * .55; vs, fs, uv = [], [], []
    for i in range(8):                                               # zigzag shell-crack fringe
        a, b = ed[i], ed[i + 1]; m = a + (b - a) * (.35 + .3 * r.random()); z = 4.10 - r.random() * .16; o = len(vs); vs += [(a, -.79, 4.50), (b, -.79, 4.50), (m, -.72, z), (a, -.42, 4.48), (b, -.42, 4.48), (m, -.42, z + .03)]; fs += [(0 + o, 2 + o, 1 + o), (0 + o, 3 + o, 5 + o, 2 + o), (1 + o, 2 + o, 5 + o, 4 + o)]; uv += [(a, 0), (b, 0), (m, -.5), (a - .06, .1), (b + .06, .1), (m, -.8)]
    fr = add(mesh('fringe', vs, fs, uv), cap_p, texel=.7); st = []
    for i in range(5):
        cx = (i - 2) * WL / 5; th = np.arange(8) / 8 * 2 * pi; e = [np.c_[cx + np.cos(th) * .62 * k * (1 - .10 * np.cos(th)), -.08 + np.sin(th) * .40 * k, np.full(8, z)] for k, z in ((1.03, 4.96), (.97, 5.20), (.78, 5.28))]; st.append(tube('stud', e, caps=(False, False))); vs = [tuple(v.co) for v in st[-1].data.vertices[-8:]]; st[-1].data.update()
        o = st[-1]; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); f = bm.faces.new(bm.verts[16:24]); f.smooth = True; ul = bm.loops.layers.uv.active
        for l in f.loops: l[ul].uv = (l.vert.co.x - cx + 4 + 0, l.vert.co.y)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    studs = add(st, cap_p, texel=.7); sill = add(plank('sill', (-X, -.40, .30), (X, -.40, .30), .62, .34, ends=0, c=.3), WDK, texel=.7)
    back = add(mesh('back', [(-X, .32, 0), (X, .32, 0), (X, .32, 4.45), (-X, .32, 4.45)], [(1, 0, 3, 2)], [(0, 0), (X * 2, 0), (X * 2, 4.4), (0, 4.4)]), lambda P, N, Q: mix(fill(P, RED2), '#6d2130', ((P[:, 0] * 1.05) % 1 < .1) * .8), texel=.22)
    ps = [plank('post', (-X, -.12, 0), (-X + .10, -.14, 5.30), 1.02, 1.10, w1=.78, t1=.92, c=.24, ends=0)]; pp = add(ps, WD, texel=.8); HN = 14; th = np.arange(HN) / HN * 2 * pi; zg = V([(-1) ** j for j in range(HN)])
    hat = tube('hat', [np.c_[-X + .10 + np.cos(th) * .74 * k, -.14 + np.sin(th) * .80 * k, np.full(HN, z) + zg * w] for k, z, w in ((1.01, 5.13, .12), (1.05, 5.42, 0), (.95, 5.78, 0), (.70, 6.12, 0), (.34, 6.32, 0))], caps=(False, True)); hp = add(hat, shellp, texel=.8)
    bd = add(tube('band', [np.c_[superellipse(.434 * k, .494 * k, 3.4, 16) + V((-X + .0675, -.134)), np.full(16, 3.58 + z)] for k, z in ((.93, -.19), (1.13, -.15), (1.16, .0), (1.13, .15), (.93, .19))], caps=(False, False)), lambda P, N, Q: mix(vary(fill(P, I3), P, .1, 2), '#8a86e0', ln(np.abs(P[:, 2] - 3.58), .11, .018, .01) * .8), texel=.7)
    CAPP.update(cap=[cap, fr, studs, sill, back], post=[pp, hp, bd])
def build_walls(which):
    X = WL / 2
    with asset('wall_plain', S=3.6, atlas='farm2'):
        wall_common(); add(boards(-X, X, .3, 4.5, 11, 1), barnred, texel=1.0)
        cr = lambda P, N, Q: mix(vary(fill(P, CREAM), P, .07, 1.1), RED3, ss(.68, .76, noise(np.stack([Q[:, 0] * 1.2, Q[:, 1] * 5, Q[:, 2]], 1), 1, 3)) * .5)
        add([plank('x1', (-X + .85, -.44, .72), (-X + 4.35, -.44, 3.75), .40, .17, ends=0), plank('x2', (-X + .85, -.50, 3.72), (-X + 4.35, -.50, .75), .40, .17, ends=0), plank('v', (-X + 4.62, -.46, .55), (-X + 4.55, -.46, 4.4), .42, .17, ends=0)], cr, texel=.8)
        add([plank('m1', (.95, -.48, 1.62), (3.55, -.49, 1.78), .46, .13, skew=(.3, -.3), ends=0), plank('m2', (1.25, -.48, 2.22), (3.80, -.48, 2.12), .44, .13, skew=(-.4, .2), ends=0)], wood(WOOD3, WOOD, '#f5cd8f'), texel=.8); add([bolt('n', (x, -.56, z), .075, seg=5) for x, z in ((1.25, 1.65), (3.25, 1.76), (1.55, 2.21), (3.5, 2.13))], TIN2, texel=.5)
        # tin patch
        vs = [(3.6 + .0, -.45, .80), (4.95, -.45, .72), (5.0, -.45, 1.30), (3.55, -.45, 1.35)]
    A0 = ASSETS['wall_plain']; CM = CAPP['cap']; PO = CAPP['post']; own = [p for p in A0.parts if p not in CM and p not in PO]
    with asset('wall_plain_b', S=3.6, atlas='farm2'):                # mirrored twin, no extra texels
        Mx = Matrix.Scale(-1, 4, (1, 0, 0)); share(*CM, *own, M=Mx); share(*PO)
    with asset('wall_plain_c', S=3.6, atlas='farm2'):                # quiet one with an egg porthole and a hung welly bucket
        share(*CM, *PO); add(boards(-X, X, .3, 4.5, 11, 12), barnred, texel=.8); th = np.arange(12) / 12 * 2 * pi; ox, oz = 1.55, 2.35
        eg = lambda k, y: np.stack([ox + np.cos(th) * .92 * k * (1 - .16 * np.sin(th)), np.full(12, y), oz + np.sin(th) * 1.12 * k], 1)
        def port(P, N, Q):
            x, z = P[:, 0] - ox, P[:, 2] - oz; e = np.hypot(x / .92 / (1 - .16 * np.clip(z / 1.12, -1, 1)), z / 1.12); c = vary(fill(P, CREAM), P, .07, 1.2); k = 1 - ss(.70, .72, e); c = mix(c, '#ffb84d', k); c = mix(c, LAMP, k * ss(.1, -.5, z) * .8); hx = x + .10; h = np.hypot(hx / .30, (z + .42) / .42); c = mix(c, '#2a2168', k * np.maximum(1 - ss(.95, 1.03, h), (np.abs(hx) < .15) * (z > -.1) * (z < .16 + .05 * np.sin(hx * 40)))); c = mix(c, '#2a2168', k * (hx > .2) * (np.abs(z + .28) < (.52 - hx) * .35)); c = mix(c, '#fff6df', disc(np.hypot(hx - .11, z + .20), .055)); return mix(c, WOOD2, ln(e, .70, .02, .01) * .8)
        add(tube('port', [eg(1.08, -.36), eg(1.0, -.60), eg(.80, -.60), eg(.72, -.46)], caps=(False, True)), port, texel=1.2)
        cr2 = lambda P, N, Q: vary(fill(P, CREAM), P, .07, 1.1); add([plank('v1', (-2.9, -.46, .55), (-2.8, -.46, 4.4), .40, .17, ends=0), plank('d1', (-X + .9, -.44, .75), (-3.05, -.44, 3.8), .36, .15, ends=0)], cr2, texel=.7)
    if 'wall_mural' in which:
        with asset('wall_mural', S=3.6, atlas='farm2'):
            share(*CM, *PO); os.path.exists(MURAL) or paint_mural(); from PIL import Image; mu = np.asarray(Image.open(MURAL).convert('RGBA'), np.float32) / 255
            def mur(P, N, Q):
                c = barnred(P, N, Q); h, w = mu.shape[:2]; u = np.clip((P[:, 0] + 4.75) / 9.9, 0, .9999) * w; v = np.clip((4.36 - P[:, 2]) / 3.70, 0, .9999) * h; s = mu[v.astype(int), u.astype(int)]; in_ = (P[:, 0] > -4.75) & (P[:, 0] < 5.15) & (P[:, 2] > .66) & (P[:, 2] < 4.36)
                wear = 1 - ss(.70, .78, noise(np.stack([Q[:, 0] * 1.5, Q[:, 1] * 8, Q[:, 2]], 1), 1, 6)) * .28; a = s[:, 3] * in_ * wear; m = s[:, :3] * (1 + (noise(np.stack([Q[:, 0] * 1, Q[:, 1] * 9, Q[:, 2]], 1), 1, 7)[:, None] - .5) * .14); return c * (1 - a[:, None]) + np.clip(m, 0, 1) * a[:, None]
            add(boards(-X, X, .3, 4.5, 11, 4), mur, texel=1.5)
            lx = 4.35; add([plank('ld', (lx + s * .42, -1.45, 0), (lx + s * .36, -.55, 3.7), .17, .15, ends=.5) for s in (-1, 1)] + [plank('rg', (lx - .44, -1.45 + .9 * k, 3.7 * k), (lx + .44, -1.45 + .9 * k, 3.7 * k + .03), .15, .11, ends=0) for k in (.14, .32, .50, .68, .86)], wood(WOOD3, WOOD, '#f5cd8f'), texel=.55)
            def pot(x, y, r, h): return tube('pot', [ring((x, y, z), rr, rr, 10) for z, rr in ((0, r * .86), (h, r), (h * .98, r * .84), (h * .80, r * .8))], caps=(False, True))
            def potp(col, cx, h): return lambda P, N, Q: (lambda c: mix(c, col, ((P[:, 2] > h * .74 + .07 * np.sin(P[:, 0] * 23 + P[:, 1] * 17)) * 1.)))(vary(fill(P, TIN), P, .1, 3))
            add(pot(3.15, -1.15, .34, .58), potp(TEAL, 3.15, .58), texel=.7); add(pot(2.42, -1.35, .28, .46), potp(YOLK, 2.42, .46), texel=.7); add(plank('br', (2.42, -1.30, .30), (2.72, -1.22, 1.05), .12, .09, ends=0), WD, texel=.5)
    if 'wall_door' in which:
        with asset('wall_door', S=3.6, atlas='farm2'):
            share(CM[0], CM[1], CM[2], *PO); a, b = -1.95, 1.95; kb = (X + a) / (2 * X)
            for sx in (-1, 1): clone(CM[4], Matrix.Translation((sx * (X - (X + a) / 2), 0, 0)) @ Matrix.Diagonal((kb, 1, 1, 1)))
            add([boards(-X, a - .1, .3, 4.5, 4, 7), boards(b + .1, X, .3, 4.5, 4, 8), boards(a - .1, b + .1, 3.85, 4.5, 4, 9)], barnred, texel=1.0); add([plank('sl', (-X, -.40, .30), (a - .2, -.40, .30), .62, .34, ends=0, c=.3), plank('sl', (b + .2, -.40, .30), (X, -.40, .30), .62, .34, ends=0, c=.3)], WDK, texel=.6)
            cr = lambda P, N, Q: vary(fill(P, CREAM), P, .07, 1.1)
            add([plank('jm', (a - .18, -.45, 0), (a - .10, -.47, 4.05), .50, .42, ends=0), plank('jm', (b + .18, -.45, 0), (b + .08, -.47, 4.05), .50, .42, ends=0), plank('lt', (a - .55, -.52, 4.0), (b + .55, -.52, 3.92), .52, .48, ends=.6)], cr, texel=.8)
            z1 = 4.0; dp = 1.15; fl = [(a, -.35, .02), (b, -.35, .02), (b * .92, dp, .02), (a * .92, dp, .02), (a, -.35, z1), (b, -.35, z1), (b * .92, dp, z1), (a * .92, dp, z1)]
            def inside(P, N, Q):                                       # somebody is already at work in there
                x, y, z = P.T; bk = y > dp - .1; c = mix(fill(P, '#3a2a86'), '#6a56c4', ss(3.6, .2, z) * .6); c = mix(c, '#a8693f', (z < .1) * 1.); gl = np.exp(-(((x - .62) / 1.1) ** 2 + ((z - 2.55) / 1.0) ** 2)); c = mix(c, '#22b3b4', gl * .7 * bk)
                fr = np.maximum(np.abs(x - .62) / .78, np.abs(z - 2.62) / .56); c = mix(c, '#c3cdf5', bk * (1 - ss(.99, 1.03, fr))); c = mix(c, '#0f7f86', bk * (1 - ss(.86, .89, fr))); wv = np.abs(z - 2.62 - .24 * np.sin(x * 6.5)); c = mix(c, '#b4ffe4', bk * (fr < .86) * (1 - ss(.025, .06, wv)))
                for i, (bx, cc) in enumerate(((.1, FLAME), (.36, YOLK), (.62, '#7dffd9'), (.88, YOLK), (1.14, FLAME))): c = mix(c, cc, bk * disc(np.hypot(x - bx, z - 1.88), .085))
                for (ex, ez, r) in ((.18, 1.12, .20), (.62, 1.14, .20), (1.22, .72, .15), (1.54, .70, .15)): d = np.hypot(x - ex, z - ez); c = mix(c, '#fffaf0', bk * disc(d, r)); c = mix(c, '#241447', bk * disc(np.hypot(x - ex + .05, z - ez + .01), r * .52)); c = mix(c, '#ffffff', bk * disc(np.hypot(x - ex + .02, z - ez - .05), r * .16))
                lid = z - 1.20 - np.abs(x - .40) * .30; return mix(c, '#4a38a0', bk * (np.abs(x - .40) < .48) * ss(-.01, .01, lid) * (z < 1.42))
            add(mesh('roomb', fl, [(3, 2, 6, 7)], [(v[0], v[2]) for v in fl]), inside, texel=1.9, ao=.12, lit=0); add(mesh('room', fl, [(0, 3, 7, 4), (2, 1, 5, 6), (0, 1, 2, 3)]), inside, uv='smart', texel=.7, ao=.12, lit=0)
            def tally(P, N, Q):                                        # inside of the door: failed launches, counted in chalk
                x, z = P[:, 0], P[:, 2]; c = vary(fill(P, '#a8693f'), P, .10, 1.2); c = mix(c, '#6d4130', ln((x * 1.05) % 1, .5, .03, .02) * .8); k = 0
                for r_, n in ((2.7, 5), (2.1, 5), (1.5, 3)):
                    for i in range(n): k = k + (ln(x, .50 + i * .20, .028, .012) * (np.abs(z - r_) < .19) if i < 4 else ln(z - r_ - (x - .8) * .45, 0, .028, .012) * (np.abs(x - .8) < .42))
                c = mix(c, CREAM, k); e = eggd((x - 1.42) / .20, (z - 1.5) / .25); return mix(c, CREAM, ln(e, 1, .12, .06) + ln(z - 1.5 - np.abs(((x * 8) % 1) - .5) * .12, 0, .02, .01) * (e < 1))
            def leaf(M, nm, texel=1.0):
                w, h = 1.92, 3.78; o = [boards(0.0, w, .08, h, 3, 17 if nm else 23, y=-.08)]; bk = mesh('bk', [(0, .04, .08), (w, .04, .08), (w, .04, h), (0, .04, h)], [(1, 0, 3, 2)], [(3, 0), (4, 0), (4, 2), (3, 2)]); tr = [plank('t', (.0, -.16, .28), (w, -.16, .28), .36, .14, ends=0), plank('t', (0, -.16, h - .20), (w, -.16, h - .22), .36, .14, ends=0), plank('t', (.17, -.15, .1), (.17, -.15, h), .34, .16, ends=0), plank('t', (w - .17, -.15, .1), (w - .17, -.15, h), .34, .16, ends=0), plank('t', (.35, -.145, .5), (w - .35, -.145, h - .45), .32, .12, ends=0)]; ps = [add(o[0], barnred, texel=.9), add(bk, tally, texel=1.35), add(tr, cr, texel=.7)]
                for p in ps:
                    f = p.paint
                    for q in (p.lo, p.hi): xf(q, M)
                    p.paint = (lambda f, Mi: lambda P, N, Q: f((np.c_[P, np.ones(len(P))] @ Mi.T)[:, :3], N, Q))(f, V(M.inverted()))
                return ps
            M1 = TR((a, -.52, 0), (0, 0, -.42)); L = leaf(M1, 1); share(*L, M=TR((b, -.50, 0), (0, 0, 2.05)) @ Matrix.Scale(-1, 4, (1, 0, 0)) @ M1.inverted())
            add([loft('gn', [(0, -.6, 4.62, .06, .06, 2), (0, -1.15, 4.80, .06, .06, 2), (0, -1.42, 4.52, .06, .06, 2)], seg=6, sub=1, cap=(0, 0))], I2, texel=.5); add(tube('shade', [ring((0, -1.42, z), r, r, 10) for z, r in ((4.56, .10), (4.46, .20), (4.18, .48), (4.20, .40), (4.30, .2))], caps=(True, True)), lambda P, N, Q: mix(fill(P, TEAL), '#fff0b8', (np.hypot(P[:, 0], P[:, 1] + 1.42) < .425) * (P[:, 2] < 4.36) * (N[:, 2] < .3) * 1.), texel=.7, ao=.4); add(ball('bulb', (0, -1.42, 4.17), (.16, .16, .19), 2, seg=8, rings=4), '#fff3bd', texel=.5, ao=0, lit=.1)

# ================================================================= SKYLINE (indigo family, radius 80-120)
def sky(lamps, bands=(), base=I2, seed=0, z1=14., lo=I1, hi=I3, extra=None):
    """lamps = [(angle, z, halfwidth, halfheight)] on a round tower whose centre is c; angle 0 = front."""
    def f(P, N, Q, c=(0, 0)):
        x, y, z = P.T; col = fill(P, base); col = mix(col, lo, (1 - ss(0, z1 * .6, z)) * .8); col = mix(col, hi, ss(z1 * .55, z1, z) * .75); col = vary(col, P, .10, .45, seed)
        for z0, h, cc in bands: col = mix(col, cc, ln(z, z0, h, .06))
        a = np.arctan2(x - c[0], -(y - c[1])); r = np.hypot(x - c[0], y - c[1])
        for A_, zz, w, h in lamps: da = (a - A_ + pi) % (2 * pi) - pi; d = eggd(da * r / w, (z - zz) / h); col = mix(col, I1, 1 - ss(1.25, 1.35, d)); col = mix(col, LAMP, 1 - ss(.95, 1.03, d)); col = mix(col, '#ffc46a', (1 - ss(.95, 1.03, d)) * ss(.2, -.9, (z - zz) / h) * .7)
        return extra(col, P, N) if extra else col
    return f
at = lambda f, c: lambda P, N, Q: f(P, N, Q, c)
SW = lambda P, N, Q: vary(tint(fill(P, I3), (h1(np.round(Q[:, 2], 2)) - .6) * .3), P, .08, .7)
def build_skyline():
    with asset('skyline_silos', S=9, atlas='farm2'):
        rib = lambda col, P, N: mix(col, I1, ((np.arctan2(P[:, 1], P[:, 0]) * 3) % 1 < 0) * .0)
        add(lathe('s1', [(3.45, 0), (3.30, 3), (3.15, 8), (3.05, 13.6), (3.30, 13.8), (3.30, 14.3), (2.95, 14.6), (2.5, 16.1), (1.45, 17.3), (.45, 17.7)], 12, c=(-2.6, 0), caps=(False, True)), at(sky([(-.25, 11.2, .62, .85), (.75, 8.3, .55, .75), (-.35, 5.2, .55, .75), (2.6, 9, .6, .8)], [(z, .16, I1) for z in (2.4, 5.0 - .9, 6.7, 9.6, 12.4)] + [(14.05, .30, I4)], z1=17.5), (-2.6, 0)))
        add(lathe('s2', [(2.65, 0), (2.5, 3), (2.35, 10.4), (2.75, 10.5), (2.70, 10.9), (1.5, 13.0), (.42, 14.7), (.30, 15.5)], 10, c=(3.35, .4), caps=(False, True)), at(sky([(.1, 8.2, .55, .75), (-.7, 5.0, .5, .7)], [(z, .15, I1) for z in (2.6, 6.5, 9.4)] + [(10.7, .22, I4)], z1=14, seed=3), (3.35, .4)))
        add([beam('br', (-.4, -.6, 9.35), (1.9, -.5, 9.0), 1.0, .5, (0, 0, 1)), beam('ch', (-1.6, -1.2, 16.2), (2.9, -.6, 12.6), .8, .8, (0, -1, 0))] + [beam('fin', (3.35 + sx * 2.3, -.6, 2.9), (3.35 + sx * 3.7, -.8, .0), 1.5, .5, (0, -1, 0)) for sx in (-1, 1)] + [beam('ld', (-4.3, -2.75, .2), (-4.1, -2.5, 13.4), .8, .3, (-.5, -1, 0))], SW); add(ball('bcn', (3.35, .4, 15.9), (.5, .5, .62), 2, seg=8, rings=4), LAMP, ao=0, lit=.1)
    with asset('skyline_tower', S=9, atlas='farm2'):                  # water tower whose tank is an egg
        lg = []; 
        for sx in (-1, 1):
            for sy in (-1, 1): lg.append(beam('lg', (sx * 3.4, sy * 3.0, 0), (sx * 2.0, sy * 1.8, 10.2), .95, .95, (0, -1, 0)))
        for s in (-1, 1): lg += [beam('x', (-3.0 * s, -2.85, 2.2), (2.4 * s, -2.3, 8.2), .5, .4, (0, -1, 0))]
        lg += [beam('h', (-2.85, -2.7, 5.2), (2.85, -2.7, 5.2), .55, .45, (0, -1, 0)), beam('hb', (-2.85, 2.6, 5.2), (2.85, 2.6, 5.2), .55, .45, (0, 1, 0)), beam('hs', (-2.85, 2.6, 5.2), (-2.85, -2.7, 5.2), .55, .45, (-1, 0, 0)), beam('hs', (2.85, 2.6, 5.2), (2.85, -2.7, 5.2), .55, .45, (1, 0, 0)), beam('pipe', (0, 0, 0), (0, 0, 10), 1.1, 1.1)]; add(lg, SW, texel=.8)
        add(lathe('dk', [(3.0, 10.0), (4.15, 10.15), (4.15, 10.65), (3.6, 10.75)], 14, caps=(True, False)), flat(I3, .08, .5), texel=.7)
        def zig(col, P, N): a = np.arctan2(P[:, 0], -P[:, 1]); zz = np.abs(((a / (2 * pi) * 11) % 1) - .5) * 2.0; b = P[:, 2] - 14.2 - zz; col = mix(col, I4, ss(0, .08, b)); return mix(col, '#a9a2ee', ln(b, 0, .13, .07))
        add(lathe('tank', [(2.3, 10.4), (3.55, 11.5), (3.75, 13.0), (3.35, 15.0), (2.35, 16.9), (1.1, 18.0), (.3, 18.35)], 14, caps=(False, True)), sky([(-.15, 12.6, .62, .85), (1.0, 12.4, .5, .7), (2.8, 12.6, .6, .8)], [(11.2, .14, I1)], z1=19, extra=zig)); add(beam('ldd', (3.15, -2.9, 0), (2.5, -2.75, 10.2), .85, .28, (.3, -1, 0)), SW, texel=.6); add([beam('m', (0, 0, 18.2), (.15, 0, 20.4), .28, .28)], I3, texel=.4); add(ball('b', (.15, 0, 20.5), (.45, .45, .5), 2, seg=8, rings=4), LAMP, ao=0, lit=.1)
    with asset('skyline_windmill', S=9, atlas='farm2', pivots={'skyline_windmill__blades': (0, -3.0, 14.6)}):
        add(lathe('tw', [(4.0, 0), (3.45, 3), (2.75, 8), (2.25, 12.2), (2.75, 12.5), (2.8, 13.0), (2.45, 13.4), (2.35, 15.0), (1.75, 16.5), (.6, 17.3)], 12, caps=(False, True)), sky([(-.2, 9.6, .5, .7), (.55, 6.6, .55, .75), (-.5, 4.2, .55, .75), (2.7, 8, .5, .7)], [(z, .14, I1) for z in (2.2, 5.4, 8.2, 11.0)] + [(12.75, .24, I4)], z1=17), texel=1.0)
        add([beam('hub', (0, -1.6, 14.6), (0, -2.9, 14.6), .9, .9, (0, 0, 1))], I1, texel=.4)
        T3 = [loft('tail', [(0, 2.0, 14.6, .3, .35, 2), (x * .5, 3.6, 14.9 + z * .4, .30, .75, 2.2), (x, 5.2, 14.9 + z, .22, .55, 2.1)], seg=6, sub=1, cap=(0, .8), capn=1, ref=(0, -z, 3)) for x, z in ((-.5, 3.2), (0, 2.0), (.5, .7))]; add(T3, flat(I3, .1, .5), texel=.6)
        B = 'skyline_windmill__blades'; bl = []
        for i in range(6):
            a = i / 6 * 2 * pi + .2; d = V((math.sin(a), 0, math.cos(a))); L = (5.4, 5.1, 5.5, 5.2, 4.3, 5.4)[i]; c = V((0, -3.0, 14.6)); t = V((-math.cos(a) * .35, -1, math.sin(a) * .35)); bl.append(beam('v', c + d * .7, c + d * L, 1.05, .30, t, w1=2.35, top=True))
        add(bl, lambda P, N, Q: mix(mix(vary(tint(fill(P, I3), (h1(np.round(Q[:, 2], 2)) - .5) * .35), P, .06, .8), I4, ss(1.0, 1.15, Q[:, 0]) * .9), I1, ln((Q[:, 0] * .62) % 1, .5, .05, .05) * .5), node=B); add(ball('hb', (0, -3.1, 14.6), (.85, .5, .85), 2.2, seg=8, rings=4), lambda P, N, Q: mix(fill(P, I1), LAMP, disc(np.hypot(P[:, 0], P[:, 2] - 14.6), .42) * (P[:, 1] < -3.2)), node=B, texel=.7)
    with asset('skyline_dome', S=9, atlas='farm2'):                    # barn with an observatory in the loft
        sec = V([(-5.6, 0), (-5.35, 5.6), (-4.35, 8.1), (0, 10.3), (4.35, 8.1), (5.35, 5.6), (5.6, 0)]); D_ = 4.2
        b = mesh('barn', [(x, y, z) for y in (-D_, D_) for x, z in sec], [(6, 5, 4, 3, 2, 1, 0), (7, 8, 9, 10, 11, 12, 13), (0, 1, 8, 7), (5, 6, 13, 12)], [(x + 30 * i, z) for i in (0, 1) for x, z in sec])
        ot = V([(-6.35, 4.75), (-4.75, 8.55), (0, 11.0), (4.75, 8.55), (6.35, 4.75)]); inn = V([(-5.95, 4.55), (-4.40, 8.10), (0, 10.35), (4.40, 8.10), (5.95, 4.55)]); E_ = D_ + .55; vs, fs, uv = [], [], []       # one thick folded roof, gable overhang, real eaves
        def qd(*p): k = len(vs); vs.extend(p); fs.append(tuple(range(k, k + 4)))
        P3 = lambda q, y: (q[0], y, q[1])
        for i in range(4): qd(P3(ot[i], -E_), P3(ot[i + 1], -E_), P3(ot[i + 1], E_), P3(ot[i], E_)); qd(P3(inn[i], E_), P3(inn[i + 1], E_), P3(inn[i + 1], -E_), P3(inn[i], -E_)); qd(P3(inn[i], -E_), P3(inn[i + 1], -E_), P3(ot[i + 1], -E_), P3(ot[i], -E_)); qd(P3(ot[i], E_), P3(ot[i + 1], E_), P3(inn[i + 1], E_), P3(inn[i], E_))
        qd(P3(inn[0], E_), P3(inn[0], -E_), P3(ot[0], -E_), P3(ot[0], E_)); qd(P3(ot[4], E_), P3(ot[4], -E_), P3(inn[4], -E_), P3(inn[4], E_)); rf = mesh('roof', vs, fs)
        def roofp(P, N, Q): x, y, z = P.T; c = vary(fill(P, I3), P, .10, .5, 5); up = N[:, 2] > .2; c = mix(c, I1, up * ln((y * .55) % 1, .5, .045, .04) * .55); c = mix(c, I4, up * ss(8, 11, z) * .35); return mix(c, I4, (np.abs(N[:, 1]) > .7) * .85)
        def barn(P, N, Q):
            x, y, z = P.T; fr = np.abs(y) > 4.15; c = mix(fill(P, I2), I1, (1 - ss(0, 4, z)) * .45); c = vary(c, P, .1, .5, 5); c = mix(c, I1, (((np.where(fr, x, y)) * .9) % 1 < .07) * .6)
            dr = np.maximum(np.abs(x) / 1.9, np.abs(z - 1.9) / 1.95); c = mix(c, I4, fr * (1 - ss(1.12, 1.16, dr))); c = mix(c, I1, fr * (1 - ss(.98, 1.0, dr))); c = mix(c, I4, fr * (dr < .98) * ln(np.abs(np.abs(x / 1.9) - np.abs((z - 1.9) / 1.95)), 0, .07, .05))
            for wx, wz in ((-3.7, 3.4), (3.7, 3.4), (0, 6.6)): d = eggd((x - wx) / .75, (z - wz) / 1.0); c = mix(c, LAMP, fr * (1 - ss(.95, 1.03, d))); c = mix(c, '#ffc46a', fr * (d < .97) * ss(.2, -.9, z - wz) * .6)
            return c
        add(b, barn, ao=.7); add(rf, roofp, uv='smart', ao=.8); add(lathe('drm', [(4.0, 7.9), (3.8, 10.4), (4.15, 10.6), (4.15, 11.1), (3.85, 11.2)], 16, caps=(False, False)), flat(I2, .1, .5), texel=.7)
        dm = [(3.85 * math.cos(a), 11.1 + 4.3 * math.sin(a)) for a in (0, .35, .75, 1.15, 1.45)]
        def dome(P, N, Q): x, y, z = P.T; c = vary(mix(fill(P, I3), I4, ss(12, 15.4, z) * .8), P, .07, .5, 2); a = np.arctan2(x, -y); c = mix(c, I2, ln((a / (2 * pi) * 8) % 1, .5, .03, .03) * .6); k = (np.abs(x + .3) < 1.05) * (y < .8) * (z > 11.7); c = mix(c, '#a9a2ee', (np.abs(x + .3) < 1.32) * (y < .9) * (z > 11.5) * 1.); c = mix(c, '#1d1650', k * 1.); return mix(c, LAMP, k * ss(13.4, 11.8, z) * .85)
        add(lathe('dome', dm, 16, caps=(False, True)), dome); add([lathe('tel', [(.62, -1.5), (.70, 1.5), (.95, 1.55), (.95, 2.5), (.72, 2.55)], 10)], lambda P, N, Q: mix(vary(fill(P, I3), P, .06, .7), I4, (((P - V((-.3, -2.4, 13.2))) @ V((0, -.72, .70))) > 1.5) * .9), texel=.8)
        for o in (ASSETS['skyline_dome'].parts[-1].lo, ASSETS['skyline_dome'].parts[-1].hi): xf(o, TR((-.3, -2.4, 13.2), (.80, 0, 0)))
    with asset('skyline_dish', S=9, atlas='farm2', pivots={'skyline_dish__head': (0, 0, 9.6)}):   # a giant feeding bowl listening to space, egg on the receiver
        add(lathe('base', [(4.6, 0), (4.3, 3.2), (4.75, 3.5), (4.4, 4.2), (2.1, 5.4), (1.45, 7.8), (1.7, 9.2), (1.0, 9.9)], 12, caps=(False, True)), sky([(-.55, 1.8, .6, .8), (.5, 1.8, .6, .8), (0.0, 7.0, .42, .6)], [(3.6, .3, I4)], z1=10)); add([beam('bx', (3.6, -1.6, 0), (3.5, -1.5, 2.8), 2.2, 2.4, (0, -1, 0), top=True)], I2, texel=.5)
        Hn = 'skyline_dish__head'; M = TR((0, 0, 9.6), (.78, 0, 0)); prof = [(.9, .9), (3.2, 1.5), (5.2, 2.9), (6.3, 4.6), (6.35, 4.95), (6.0, 4.9), (4.9, 3.35), (3.0, 2.1), (.9, 1.6)]
        dsh = xf(lathe('dish', prof, 16, caps=(True, True)), M); Mi = V(M.inverted())
        def dp(P, N, Q): L = (np.c_[P, np.ones(len(P))] @ Mi.T); r = np.hypot(L[:, 0], L[:, 1]); a = np.arctan2(L[:, 1], L[:, 0]); inn = (L[:, 2] > 1.55 + (r / 6.2) ** 2 * 3.1 - .15) | (r > 6.25); c = mix(fill(P, I2), I3, inn * 1.); c = mix(c, I4, inn * ss(2.5, 6, r) * .55); c = mix(c, I2, inn * np.maximum(ln((a / (2 * pi) * 9) % 1, .5, .03, .02), ln(r, 3.4, .10, .05)) * .6); return vary(mix(c, '#a9a2ee', (r > 5.98) * 1.), P, .06, .5)
        add(dsh, dp, node=Hn, texel=.9); st = [xf(beam('st', (math.cos(a) * 5.7, math.sin(a) * 5.7, 4.6), (math.cos(a) * .4, math.sin(a) * .4, 7.6), .38, .38), M) for a in (.4, .4 + 2.09, .4 + 4.19)]; add(st, SW, node=Hn, texel=.5); add(xf(ball('egg', (0, 0, 8.0), (.85, .85, 1.1), 2, seg=10, rings=6), M), lambda P, N, Q: mix(fill(P, LAMP), '#ffc46a', ss(.2, -.8, N[:, 2]) * .5), node=Hn, texel=.7, ao=0, lit=.15)
        add([beam('yk', (s * 1.5, 0, 8.4), (s * 1.3, -.5, 10.6), .8, 1.2, (s, 0, 0)) for s in (-1, 1)], I1, texel=.4)

# ================================================================= HILLS (60-70 wide, stand them at radius 130-190)
def hill(name, prof, D, cols, seed, trees, furrow):
    nx, ny = 22, 5; xs = np.linspace(-1, 1, nx + 1); W = prof[-1][0]; px, pz = zip(*prof); vs, uv, fs = [], [], []; r = np.random.default_rng(seed)
    def H(x, y): h = np.interp(x, px, pz); xs2 = np.linspace(x - 4, x + 4, 9); h = np.mean(np.interp(xs2, px, pz)); return h * math.cos(min(1, abs(y) / D) * pi / 2) ** .8
    ys = [-D, -D * .8, -D * .52, -D * .22, 0, D * .45]
    for j, y in enumerate(ys):
        for i, t in enumerate(xs): x = t * W * (1 - .10 * (y / D) ** 2); z = H(t * W, y) + (r.random() - .5) * .5 * (0 < j < 5); vs.append((x, y, max(z, -.5) if j else -1.)); uv.append((x, y + z * .8))
    for j in range(ny):
        for i in range(nx): o = j * (nx + 1) + i; fs.append((o, o + 1, o + nx + 2, o + nx + 1))
    def hp(P, N, Q):
        x, y, z = P.T; c = mix(fill(P, cols[0]), cols[1], ss(4, 16, z) * .8); u, w = x + 2.0 * np.sin(y * .3), z * 1.1 - y * .8 + 1.5 * np.sin(x * .11); r = np.random.default_rng(seed); d1 = np.full(len(P), 1e9); d2 = d1.copy(); id_ = np.zeros(len(P), int)
        for i in range(26):
            d = np.hypot(u - (r.random() * 64 - 32), (w - (r.random() * 28 - 1)) * 1.5); n = d < d1; d2 = np.where(n, d1, np.minimum(d2, d)); d1 = np.where(n, d, d1); id_ = np.where(n, i, id_)
        h = h1(id_ * 1.0 + seed); c = np.where((h > .45)[:, None], mix(c, cols[2], .8), c); c = np.where((h > .74)[:, None], mix(c, cols[3], .9), c); an = h * 3.1 + .4; st = ln((u * np.cos(an) + w * np.sin(an)) * .62 % 1, .5, .17, .10) * ((h * 7) % 1 > .35); c = mix(c, cols[4], st * .5); return vary(mix(c, cols[4], (1 - ss(.35, .8, d2 - d1)) * .75), P, .05, .2, seed)
    add(mesh(name, vs, fs, uv), hp, texel=1.0, lit=.7); T_ = []
    for (x, y, s) in trees: z = H(x, y); T_.append(lathe('t', [(.5 * s, z - 1.0), (1.35 * s, z + .5 * s), (1.45 * s, z + 1.4 * s), (.95 * s, z + 2.9 * s), (.25 * s, z + 3.9 * s)], 7, c=(x, y), caps=(False, True), wob=.12 * s))
    if T_: add(T_, lambda P, N, Q: vary(mix(fill(P, cols[4]), cols[2], ss(-.4, 1, N[:, 2]) * .5), P, .08, .3), texel=.8)
def build_hills():
    with asset('hill_a', S=24, atlas='farm2'): hill('hill_a', [(-36, -1), (-27, 5.5), (-15, 13.5), (-8, 14.5), (2, 8.5), (10, 9), (18, 11.0), (26, 6.5), (36, -1)], 15, ('#2b8577', '#3fa587', '#5bbd7d', '#8fcf7a', '#1d6a70'), 3, [(-22, -5, 1.0), (-19.5, -6, .75), (1, -5, 1.1), (4, -6, .8), (21.5, -5, .95), (-8.5, 0, .9)], (.75, .6))
    with asset('hill_b', S=24, atlas='farm2'):
        hill('hill_b', [(-36, -1), (-25, 4), (-14, 6.5), (-4, 12.5), (5, 18.0), (12, 16.8), (20, 9.0), (28, 4.5), (36, -1)], 15, ('#3f78ae', '#5c93c6', '#5fa3bd', '#84bcc4', '#33629a'), 8, [(-15, -5, 1.0), (-12, -6, .7), (22, -5, .9), (-3.5, -4, .8)], (-.6, .8))
        # a tiny hen-made launch rail on the ridge
        add([beam('rl', (1.0, -2.0, 15.4), (9.8, -2.0, 23.0), 1.3, 1.0, (0, -1, 0), top=True), beam('rs', (8.2, -2.0, 14.0), (7.6, -2.0, 21.0), .9, .8, (0, -1, 0)), beam('rt', (5.2, -2.0, 15.0), (4.9, -2.0, 18.6), .9, .8, (0, -1, 0))], '#33508c', texel=.9)

MURAL = os.path.join(OUT, 'mural.png')
SHARP = '/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/node_modules'
def paint_mural():
    """The hens' rocket mural as a drawing (1980 x 740), turned into MURAL with sharp (same install art/web/pack.mjs uses; set NM to its node_modules)."""
    import random, subprocess; rnd = random.Random(4)
    C='#fff0d2';Y='#ffb21c';F='#f0402e';T='#18bfae';I='#2a2168';I2='#3b3186';I3='#5048a6';O='#ff8a1e'
    o=[]
    def p(d,fill,extra=''): o.append(f'<path d="{d}" fill="{fill}" {extra}/>')
    def egg(cx,cy,r,fill,rot=0,extra=''): o.append(f'<path transform="translate({cx} {cy}) rotate({rot}) scale({r})" d="M0,-1 C.55,-1 .8,-.1 .8,.28 C.8,.72 .45,1 0,1 C-.45,1 -.8,.72 -.8,.28 C-.8,-.1 -.55,-1 0,-1Z" fill="{fill}" {extra}/>')
    # night patch slapped on with a wide brush
    e=[(20,80),(420,30),(900,60),(1350,20),(1900,70),(1955,300),(1920,560),(1500,600),(1040,575),(560,610),(60,580),(25,330)]
    p('M'+' L'.join(f'{x},{y}' for x,y in e)+'Z',I)
    for i in range(26): # brush ends
        x=60+i*73;y=rnd.randint(18,60);p(f'M{x},{y+40} q18,-{rnd.randint(30,58)} 38,0 l0,60 l-38,0Z',I); y=600;p(f'M{x},{y-60} l40,0 l0,{rnd.randint(35,75)} q-20,30 -40,0Z',I)
    p('M40,470 Q500,380 980,450 T1940,410 L1920,570 Q1400,610 980,575 T50,585Z',I2)
    # moon with a beak
    o.append(f'<g transform="translate(1640 225)"><circle r="138" fill="{C}"/><circle r="138" fill="none" stroke="#e9c58d" stroke-width="12"/><circle cx="-70" cy="-60" r="22" fill="#e9c58d"/><circle cx="66" cy="78" r="28" fill="#e9c58d"/><circle cx="85" cy="-58" r="15" fill="#e9c58d"/><circle cx="-34" cy="-14" r="15" fill="{I}"/><circle cx="34" cy="-14" r="15" fill="{I}"/><path d="M-26,18 L26,18 L0,62Z" fill="{O}"/><path d="M-24,-136 q-10,-40 14,-38 q4,-34 26,-12 q26,-14 22,20 q18,10 4,30Z" fill="{F}"/></g>')
    # silo rocket flying right, yolk for flames
    o.append('<g transform="translate(905 262) rotate(66)">')
    p('M-64,196 Q-105,300 -52,290 Q-46,370 0,430 Q46,370 52,290 Q105,300 64,196Z',Y);p('M-34,200 Q-46,280 0,340 Q46,280 34,200Z',C)
    p('M-78,70 Q-170,120 -168,226 L-66,184Z',T);p('M78,70 Q170,120 168,226 L66,184Z',T)
    p('M-92,190 Q-108,-40 -58,-130 L58,-130 Q108,-40 92,190Z',C);p('M-62,-118 Q-40,-226 0,-262 Q40,-226 62,-118Z',F)
    p('M-98,120 l28,-26 l28,26 l28,-26 l28,26 l28,-26 l28,26 l28,-26 l0,30 l-196,0Z',F);p('M-95,178 l190,0 l-3,16 l-184,0Z',I3)
    o.append(f'<circle cx="0" cy="-10" r="66" fill="{T}"/><circle cx="0" cy="-10" r="50" fill="{I}"/><g transform="translate(0 -4) rotate(-66)">')
    p('M-30,42 Q-40,-30 0,-34 Q40,-30 30,42Z',C);p('M-10,-32 q-6,-24 8,-20 q10,-14 14,6 q10,4 2,16Z',F);o.append(f'<circle cx="2" cy="-8" r="7" fill="{I}"/><circle cx="24" cy="-8" r="6" fill="{I}"/><path d="M8,4 L34,8 L10,20Z" fill="{O}"/>');o.append('</g></g>')
    # dashes behind
    for x,y,w in ((470,250,90),(500,395,60),(560,490,110)): p(f'M{x},{y} q{w/2},-16 {w},-20 l4,16 q-{w/2},4 -{w},22Z',C)
    # painted hens: pilot training line, each one worse than the last
    def hen(x,y,s,fl=1,hat=T,k=0):
        o.append(f'<g transform="translate({x} {y}) scale({s*fl} {s})">');p('M-70,20 Q-120,-40 -104,-78 Q-78,-52 -52,-34 Q0,-10 20,-60 Q30,-118 66,-112 Q100,-104 92,-60 Q100,60 30,84 Q-50,90 -70,20Z',C)
        p('M-44,8 Q-14,56 34,14 Q18,64 -10,58 Q-40,50 -44,8Z','#e8a04b');p('M90,-84 L132,-70 L90,-54Z',O);p('M74,-52 q14,18 2,32 q-16,-10 -2,-32Z',F);o.append(f'<circle cx="72" cy="-80" r="9" fill="{I}"/>')
        p('M36,-100 Q40,-150 74,-146 Q104,-140 98,-96Z',hat);p('M32,-100 L104,-92 L103,-80 L31,-88Z',Y)
        o.append(f'<path d="M0,82 l-4,40 m-22,4 l22,-6 l20,10 M34,80 l4,42 m-20,6 l20,-8 l22,8" stroke="{O}" stroke-width="12" fill="none" stroke-linecap="round"/></g>')
    hen(150,420,1.12);hen(352,452,.82,1,F)
    # the ladder hen painted herself in too
    hen(1300,455,.95,-1,Y)
    # little yolk stars = corn kernels
    for x,y in ((300,130),(520,110),(700,160),(1120,120),(1240,250),(1430,110),(1800,420),(1420,390),(90,200),(1880,130)): egg(x,y,rnd.randint(11,17),Y if rnd.random()<.6 else C,rnd.randint(-40,40))
    # drips and footprints
    for x,h,c in ((470,80,I),(780,55,I),(1160,95,I),(1560,60,I),(1700,120,I),(1190,40,I2)): p(f'M{x},560 l24,0 l-2,{h} q-10,22 -20,0Z',c)
    for i in range(6):
        x=1330+i*66;y=670+(18 if i%2 else -8);o.append(f'<path transform="translate({x} {y}) rotate(80)" d="M0,18 L0,-16 M0,14 L-17,-10 M0,14 L17,-10" stroke="{C}" stroke-width="8" stroke-linecap="round" fill="none"/>')
    svg = MURAL[:-4] + '.svg'; os.makedirs(OUT, exist_ok=True); open(svg, 'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="1980" height="740" viewBox="0 0 1980 740">' + ''.join(o) + '</svg>')
    root = os.environ.get('NM', SHARP); js = f"const s=require('module').createRequire('{root}/x.js')('sharp');s('{svg}').png().toFile('{MURAL}').then(()=>0,e=>{{console.error(e);process.exit(1)}})"
    subprocess.run(['node', '-e', js], check=True)
def build_all(only):
    want = lambda *n: only is None or any(x in only for x in n)
    if want('hen'): build_hen()
    if want('bush'): build_bush()
    if want('fences', 'fence_a', 'fence_b', 'fence_c'): build_fences()
    if want('props', 'churn', 'tyre', 'crate_eggs', 'barrow', 'hay', 'drum', 'slab'): build_props()
    if want('walls', 'wall_plain', 'wall_mural', 'wall_door'): build_walls(('wall_mural', 'wall_door') if only is None or 'walls' in only else only)
    if want('tree_a'): build_tree_a()
    if want('tree_b'): build_tree_b()
    if want('skyline'): build_skyline()
    if want('hills'): build_hills()
#@@END

# ================================================================= pipeline
def raster_q(size, parts, ss_=2):
    R = size * ss_; out = {'pos': np.zeros((R, R, 3), np.float32), 'nor': np.zeros((R, R, 3), np.float32), 'q': np.zeros((R, R, 3), np.float32), 'edge': np.zeros((R, R, 1), np.float32), 'id': np.full((R, R), -1, np.int32)}
    for i, p in enumerate(parts):
        me = p.lo.data; me.calc_loop_triangles(); nv = len(me.vertices); get = lambda s, n, k, k2: (lambda a: (s.foreach_get(k, a), a.reshape(-1, k2))[1])(np.empty(n * k2, np.float32))
        co = get(me.vertices, nv, 'co', 3); no = get(me.vertices, nv, 'normal', 3); cn = get(me.corner_normals, len(me.loops), 'vector', 3); uv = get(me.uv_layers[0].data, len(me.loops), 'uv', 2) * R
        q = get(me.attributes['q'].data, nv, 'vector', 3) if 'q' in me.attributes else np.zeros((nv, 3), np.float32)
        ed = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2); acc = np.zeros(nv); cnt = np.zeros(nv)
        for a, b in (ed.T, ed.T[::-1]): d = co[a] - co[b]; L = np.linalg.norm(d, axis=1) + 1e-9; np.add.at(acc, a, (d * no[a]).sum(1) / L); np.add.at(cnt, a, 1)
        cv = (acc / np.maximum(cnt, 1)).astype(np.float32)
        for t in me.loop_triangles:
            l = list(t.loops); v = list(t.vertices); A, B, C = uv[l[0]], uv[l[1]], uv[l[2]]; x0, y0 = np.floor(np.minimum(np.minimum(A, B), C) - .5).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(A, B), C) + .5).astype(int); x0, y0 = max(x0, 0), max(y0, 0)
            X, Y = np.meshgrid(np.arange(x0, min(x1, R)) + .5, np.arange(y0, min(y1, R)) + .5); de = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
            if abs(de) < 1e-9 or not X.size: continue
            w1 = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / de; w2 = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / de; w0 = 1 - w1 - w2; m = (w0 >= -1e-3) & (w1 >= -1e-3) & (w2 >= -1e-3)
            if not m.any(): continue
            iy, ix = Y[m].astype(int), X[m].astype(int); w = np.stack([w0[m], w1[m], w2[m]], 1).astype(np.float32); out['pos'][iy, ix] = w @ co[v]; out['nor'][iy, ix] = w @ cn[l]; out['q'][iy, ix] = w @ q[v]; out['edge'][iy, ix, 0] = w @ cv[v]; out['id'][iy, ix] = i
    out['nor'] /= np.maximum(np.linalg.norm(out['nor'], axis=-1, keepdims=True), 1e-6); out['ss'] = ss_; return out

def hide(parts, dist=.22, rays=26):
    """toy.cull, but a mirrored part only loses a face that is hidden on BOTH sides (one leg wears a sock, the other does not)."""
    k = np.arange(rays) + .5; ph = np.arccos(1 - k / rays); th = pi * (1 + 5 ** .5) * k; H = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); n = 0; G = {}
    for p in parts: G.setdefault(p.bone, []).append(p)
    for ps in G.values():
        vs, fs = [], []
        for p in ps:
            for sx in ((1, -1) if p.mirror and not p.bone.endswith(('L', 'R')) else (1,)): o = len(vs); vs += [Vector((v.co.x * sx, v.co.y, v.co.z)) for v in p.lo.data.vertices]; fs += [[i + o for i in f.vertices] for f in p.lo.data.polygons]
        bv = BVHTree.FromPolygons(vs, fs)
        for p in ps:
            if getattr(p, 'nocull', 0): continue
            me = p.lo.data; dead = []; sides = (1, -1) if p.mirror and not p.bone.endswith(('L', 'R')) else (1,)
            for f in me.polygons:
                hid = True
                for sx in sides:
                    m = lambda v: Vector((v[0] * sx, v[1], v[2])); N = m(f.normal); q = N.to_track_quat('Z', 'Y'); D = [q @ Vector(h) for h in H]; pts = [m(f.center)] + [m(f.center.lerp(me.vertices[i].co, .85)) for i in f.vertices]
                    if not all(bv.ray_cast(c + N * .0015, d, getattr(p, 'culld', dist))[0] is not None for c in pts for d in D): hid = False; break
                if hid: dead.append(f.index)
            if dead: n += len(dead); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES'); bm.to_mesh(me); bm.free()
    return n
CULLD = dict(hen=.5, tree_a=.6, tree_b=.6, bush=.6)
def scene_light():
    s = bpy.context.scene; W = bpy.data.worlds.new('W'); s.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    if not any(n.type == 'OUTPUT_WORLD' and n.inputs[0].is_linked for n in nt.nodes): nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
    e = cr.color_ramp.elements; e[0].position = 0.0; e[0].color = (.40, .36, .42, 1); e[1].position = 1.0; e[1].color = (1.35, 1.33, 1.30, 1); q = e.new(0.5); q.color = (.62, .64, .72, 1); W.light_settings.distance = .38
def simple_mat(n, col):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = [x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 1; return m

def pack_uv(size, margin_px):
    """Like toy.pack, with checks: Blender's packer crashes on broken islands."""
    lows = [p.lo for p in toy.PARTS]
    for p in toy.PARTS:
        me = p.lo.data; me.uv_layers[0].name = 'UVMap'; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        me.calc_loop_triangles(); T = np.array([t.loops[:] for t in me.loop_triangles]); area = sum(t.area for t in me.loop_triangles)
        if not len(T) or not np.isfinite(uv).all(): raise ValueError('broken UVs in ' + p.name)
        a, b, c = uv[T[:, 0]], uv[T[:, 1]], uv[T[:, 2]]; d1, d2 = b - a, c - a; ua = 0.5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum()
        if ua < 1e-8: print('ZERO UV', p.name)
        uv *= math.sqrt(area / max(ua, 1e-9)) * p.texel * 0.05; me.uv_layers[0].data.foreach_set('uv', uv.ravel())
    only(*lows); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    print('packing', flush=True); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin_px / size, shape_method=SHAPE); bpy.ops.object.mode_set(mode='OBJECT')
TEX = dict(hen=1.25, wall_mural=1.12, hill_a=.9, hill_b=.9)                        # share of the atlas
SHAPE = _k.get('shape', 'CONCAVE')
def bake_atlas(atlas, names):
    A = [ASSETS[n] for n in names]; parts = [p for a in A for p in a.parts]; toy.PARTS[:] = parts; s = bpy.context.scene; t = time.time()
    off = 0.
    for a in A:                                                    # shrink and line up along Y (mirrored parts need X = 0)
        ys = [abs(v) for p in a.parts for v in (min(c.co.y for c in p.lo.data.vertices), max(c.co.y for c in p.lo.data.vertices))] + [0]; r = max(ys) / a.S + .8; off += r; a.off = off; off += r
        M = Matrix.Translation((0, a.off, 0)) @ Matrix.Scale(1 / a.S, 4)
        for p in a.parts:
            p.texel *= TEX.get(a.name, 1.0)
            for o in (p.lo, p.hi): o.data.transform(M); o.data.update()
        a.M = M
    cu = [hide(a.parts, CULLD.get(a.name, .22), 40) for a in A]; pack_uv(SIZE, 3); print(atlas, 'culled', cu, 'pack', round(time.time() - t, 1), flush=True)
    t = time.time(); B = raster_q(SIZE, parts); print('raster', round(time.time() - t, 1), flush=True)
    white, ground, target = simple_mat('white', (.8, .8, .8)), simple_mat('ground', (.42, .40, .36)), simple_mat('target', (1, 1, 1)); tgt = target.node_tree.nodes.new('ShaderNodeTexImage'); target.node_tree.nodes.active = tgt
    img = bpy.data.images.new('bake', SIZE, SIZE, alpha=True, float_buffer=True, is_data=True); tgt.image = img; buf = np.empty(SIZE * SIZE * 4, np.float32); gp = mesh('ground', [(-400, -400, -.004), (400, -400, -.004), (400, 800, -.004), (-400, 800, -.004)], [(0, 1, 2, 3)]); gp.data.materials.append(ground)
    for o in bpy.context.scene.objects: o.hide_render = o is not gp
    for k in ('ao', 'light'): B[k] = np.zeros((SIZE, SIZE, 3), np.float32)
    B['hit'] = np.zeros((SIZE, SIZE), bool)
    for a in A:
        t = time.time(); hs = []
        if not a.parts: continue
        for p in a.parts:
            hs.append(link(p.hi.data.copy(), 'h'))
            if getattr(p, 'ghost', 0): hs[-1]['gh'] = 1
            if p.mirror: me = p.hi.data.copy(); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals(); hs.append(link(me, 'h'))
        for p, M, n in ([] if getattr(a, 'soloclone', 0) else a.clones):
            me = p.hi.data.copy(); me.transform(a.M @ M @ p.asset.M.inverted()); o = link(me, 'c'); o.data.materials.clear(); o.data.materials.append(white); o['tmp'] = 1
        for o in hs: o.data.materials.clear(); o.data.materials.append(white)
        # parts marked ghost (a fork stuck in the hay) are lit by everything but throw no baked shade on the rest
        gh = [p for p in a.parts if getattr(p, 'ghost', 0)]; solid = [p for p in a.parts if p not in gh]; hs = [o for o in hs if o.get('gh') is None] if not gh else hs; done = []
        for grp in ([solid, gh] if gh else [solid]):
          mine = [link(o.data.copy(), 'hh') for o in hs if grp is gh or not o.get('gh')]; hi = join('H_' + a.name, mine); los = []
          for p in grp: o = link(p.lo.data.copy(), 'l'); o.data.materials.clear(); o.data.materials.append(target); los.append(o)
          lo = join('L_' + a.name, los)
          for o in hs: o.hide_render = True
          only(hi, lo, active=lo); done += [lo, hi]
          for k, typ, kw in (('ao', 'AO', {}), ('light', 'DIFFUSE', dict(pass_filter={'DIRECT', 'INDIRECT'}))):
            tgt.image = img; s.cycles.samples = SPP; bpy.ops.object.bake(type=typ, margin=0, use_clear=True, use_selected_to_active=True, cage_extrusion=.045, max_ray_distance=.16, target='IMAGE_TEXTURES', **kw)
            img.pixels.foreach_get(buf); b = buf.reshape(SIZE, SIZE, 4); m = b[..., 3] > .5; B[k][m] = b[m][:, :3]; B['hit'] |= m
          lo.hide_render = hi.hide_render = True
        for o in done + hs + [o for o in s.objects if o.get('tmp')]: bpy.data.objects.remove(o, do_unlink=True)
        print('  bake', a.name, round(time.time() - t, 1), flush=True)
    bpy.data.objects.remove(gp, do_unlink=True)
    # paint in local game units, with Q
    for p in parts:
        a = p.asset; f = p.paint
        def w(P, N, f=f, a=a, p=p): Q = B['q'][w_mask[0]]; return f(((P - V((0, a.off, 0), np.float32)) * a.S).astype(np.float32), N, Q)
        p.paint = w
        if callable(p.ao): p.ao = (lambda P, h=p.ao, a=a: h((P - V((0, a.off, 0), np.float32)) * a.S))
    w_mask = [None]; ids = B['id']
    for i, p in enumerate(parts):
        f = p.paint; p.paint = (lambda P, N, f=f, i=i: (w_mask.__setitem__(0, ids == i), f(P, N))[1])
    im, mask = compose(B, shadow='#7a3fa8', light_gain=.5, edge_gain=.4); save_png(im, f'{OUT}/{atlas}{TAG}.png'); save_png(dilate(B['albedo'], mask, 6), f'{OUT}/{atlas}{TAG}_albedo.png'); fillr = float(mask.mean())
    for a in A:
        for p in a.parts:
            for o in (p.lo, p.hi): o.data.transform(a.M.inverted()); o.data.update()
    return fillr
def wnorm(o):
    m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.mode = 'FACE_AREA'; m.weight = 60; m.keep_sharp = False; apply_mods(o); return o
def flip_node(n): return n[:-1] + 'R' if n.endswith('L') else n
def finish_asset(a, mat):
    G = {}
    def put(me, node): me.materials.clear(); me.materials.append(mat); G.setdefault(node, []).append(link(me, node + '_x'))
    for p in a.parts:
        put(p.lo.data.copy(), p.bone)
        if p.mirror: me = p.lo.data.copy(); me.transform(Matrix.Scale(-1, 4, (1, 0, 0))); me.flip_normals(); put(me, flip_node(p.bone))
    for p, M, node in a.clones:
        me = p.lo.data.copy(); me.transform(M)
        if M.determinant() < 0: me.flip_normals()
        put(me, node)
    obs = {}
    for n, l in G.items():
        o = join(n, l) if len(l) > 1 else l[0]; o.name = n; o.data.name = n
        while o.data.attributes.get('q'): o.data.attributes.remove(o.data.attributes['q'])
        obs[n] = wnorm(o); pv = Vector(a.piv.get(n, (0, 0, 0)))
        if pv.length: o.data.transform(Matrix.Translation(-pv))
        o.location = pv
    if a.name not in obs: r = bpy.data.objects.new(a.name, None); bpy.context.collection.objects.link(r); obs[a.name] = r
    for n, o in obs.items():
        if n != a.name: o.parent = obs[a.name]
    return obs
if __name__ == '__main__':
    reset(); build_all(ONLY); print('modelled', round(time.time() - T0, 1), flush=True); scene_light(); st = {'size': SIZE, 'spp': SPP, 'tris': {}, 'fill': {}}
    for atlas in ('farm', 'farm2'):
        names = [n for n, a in ASSETS.items() if a.atlas == atlas]
        if not names: continue
        st['fill'][atlas] = round(bake_atlas(atlas, names), 3); mat = bpy.data.materials.get(atlas) or bpy.data.materials.new(atlas); ex = []
        for n in names:
            d = finish_asset(ASSETS[n], mat); ex += list(d.values()); st['tris'][n] = {k: tris(o) for k, o in d.items() if o.type == 'MESH'}
            co = V([o.matrix_world @ v.co for o in d.values() if o.type == 'MESH' for v in o.data.vertices]) if False else V([tuple(v.co + o.location) for o in d.values() if o.type == 'MESH' for v in o.data.vertices]); st.setdefault('box', {})[n] = [np.round(co.min(0), 2).tolist(), np.round(co.max(0), 2).tolist()]
        for o in ex: o.hide_render = False
        export(f'{OUT}/{atlas}{TAG}.glb', ex)
    st['s'] = round(time.time() - T0, 1); json.dump(st, open(f'{OUT}/stats{TAG}.json', 'w')); print(json.dumps(st))
