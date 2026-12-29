"""launch.py - LAUNCH AND LANDMARK SET for Coop Control.
  $PY art/blender/launch.py [atlas px] [samples] [which: 1|2|all]        bake -> art/build/launch/
  node art/web/pack.mjs <raw glb> assets/launch.glb <png> assets/launch.webp 90 ; $PY art/blender/launch.py squeeze assets/launch.glb assets/launch2.glb
Atlas 1 (launch.glb):  nest (+ nest__spring, nest__bowl), liftmat, gate (+ doors), eggs_basket, egg
Atlas 2 (launch2.glb): silo (+ silo__port1..12), mast (+ mast__flag)
Everything is built in Blender space: Z up, front = -Y (= +Z in three.js), feet on z = 0, 1 unit = 1 game unit.
Small kit on top of toy.py: every piece is modelled at its own origin, painted in its own local space and then placed,
and a piece may be placed several times while it uses its texels only once (springs, tyre lugs, straws, bales...)."""
import warnings; warnings.filterwarnings('ignore')
import sys, os, json, time, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toy
from toy import *
from mathutils import Euler
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'); OUT = os.path.join(ROOT, 'art', 'build', 'launch'); os.makedirs(OUT, exist_ok=True)
ARG = [a for a in sys.argv[1:] if not a.startswith('--')]
SQ = ARG[:1] == ['squeeze']; SIZE = 1024 if SQ or not ARG else int(ARG[0]); SPP = int(ARG[1]) if len(ARG) > 1 and not SQ else 16; WHICH = ARG[2] if len(ARG) > 2 else 'all'
V = np.array; pi, sin, cos = math.pi, math.sin, math.cos; D2 = math.radians
RED, RED_D, CREAM, WOOD, WOOD_D, TEAL, YOLK, INDIGO, SCARF = '#c33d33', '#8a2a30', '#fff0d2', '#d29351', '#8f5a33', '#18bfae', '#ffb81c', '#2b3a9e', '#ff4b2e'
STEEL, RUBBER = '#c0d0e6', '#5f5880'

# ================================================================= noise + paint library (all in the piece's local space)
def _h(i, s):
    n = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647 + s * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
def noise(P, f=1., s=0):
    """Smooth value noise 0..1. f = frequency, a number or one per axis."""
    q = np.asarray(P, np.float64) * f + 57.3; i = np.floor(q).astype(np.int64); t = q - i; t = t * t * (3 - 2 * t); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2]); o = o + w * _h(i + V([a, b, c]), s)
    return o
def fbm(P, f=1., s=0, o=3): f = np.asarray(f, float); return sum(noise(P, f * 2 ** k, s + k) * .5 ** k for k in range(o)) / sum(.5 ** k for k in range(o))
def lin(a, b, x): return np.clip((x - a) / (b - a), 0, 1)
def zig(u, n, amp): return (np.abs(((u * n) % 1) - .5) * 4 - 1) * amp          # the shell-crack zigzag, -amp..amp
def crack(u, n, amp, s=0):                                                       # same but uneven, as if really broken
    k = np.floor(u * n * 2).astype(np.int64); f = u * n * 2 - k; k = k % int(round(n * 2)); h = lambda j: ((j % 2) * 2 - 1) * (.55 + .75 * _h(np.stack([j, j * 0, j * 0], -1), s))
    return (h(k) * (1 - f) + h((k + 1) % int(round(n * 2))) * f) * amp
def eggd(u, v, r): return np.sqrt((u / (r * (.80 - .16 * np.clip(v / r, -1, 1)))) ** 2 + (v / r) ** 2)  # <1 inside an egg

def wood(base=WOOD, dark=WOOD_D, ax=2, s=0, worn=.35, planks=0, across=0):
    """Hand-painted timber: long grain, a few knots, pale worn streaks, ringed end grain. planks = board width across axis `across`."""
    o = [a for a in range(3) if a != ax]
    def f(P, N):
        c = fill(P, base); q = P.astype(np.float64).copy(); sh = 0
        if planks: k = np.floor(P[:, across] / planks); q[:, ax] += k * 7.3; sh = _h(np.stack([k.astype(np.int64), k.astype(np.int64) * 0, k.astype(np.int64) * 0], -1), s) - .5
        fr = np.ones(3) * 5.; fr[ax] = .55; wob = noise(q, .9, s + 9)[:, None] * V([.5, .5, .5]); g1 = fbm(q + wob, fr, s, 3); fr2 = np.ones(3) * 17.; fr2[ax] = .9; g2 = noise(q + wob, fr2, s + 5)
        c = mixc(c, dark, ss(.46, .70, g1) * .55); c = mixc(c, dark, ss(.70, .82, g2) * .35); c = mixc(c, '#f3c583', ss(.60, .40, g1) * ss(.55, .8, noise(q, fr * 1.4, s + 3)) * worn * 1.5)
        kc = np.floor(q[:, ax] / 1.7).astype(np.int64); kr = _h(np.stack([kc, kc * 0, kc * 0], -1), s + 40); d = np.sqrt(((q[:, ax] / 1.7 - kc - .5) * 1.7 / .20) ** 2 + (((q[:, o[0]] + q[:, o[1]] * .7) - (kr - .5) * .35) / .085) ** 2)
        c = mixc(c, dark, (kr > .45) * (1 - ss(.8, 1.15, d)) * .75); c = mixc(c, dark, (kr > .45) * ss(1.2, 1.35, d) * (1 - ss(1.5, 1.8, d)) * .35)
        c = c * (1 + np.asarray(sh * .30))[..., None] if planks else c
        if planks: e = np.abs(P[:, across] / planks - np.floor(P[:, across] / planks) - .5); c = mixc(c, '#5b3328', ss(.455, .485, e) * .85)
        end = np.abs(N[:, ax]) > .75; r = np.hypot(P[:, o[0]], P[:, o[1]]); c = np.where(end[:, None], mixc(mixc(fill(P, '#e7b877'), dark, ss(.45, .75, np.abs(((r * 9 + noise(P, 4, s) * 1.2) % 1) - .5) * 2) * .5), dark, 0 * r), c)
        return c
    return f
def paint(col, hi=None, lo=None, under='#8f5a33', s=0, chip=.18, f=1.0, streak=2):
    """Old enamel: patchy tone, brush streaks along axis `streak`, chips with a pale lip that show what is below."""
    def g(P, N):
        n = fbm(P, 1.1 * f, s, 3); c = fill(P, col); h = hexc(hi) if hi else np.clip(hexc(col) * 1.0 + .13, 0, 1); l = hexc(lo) if lo else hexc(col) ** 1.5 * .9
        c = mixc(c, h, ss(.52, .80, n) * .55); c = mixc(c, l, ss(.50, .22, n) * .50); fr = np.ones(3) * 9. * f; fr[streak] = .8 * f; c = mixc(c, h, ss(.62, .85, noise(P, fr, s + 7)) * .22)
        if chip:
            k = fbm(P, 3.2 * f, s + 20, 3) + (noise(P, 13 * f, s + 21) - .5) * .12; t = 1 - chip * .62; c = mixc(c, h * .4 + .6, ss(t - .030, t - .012, k) * .7); c = mixc(c, under, ss(t - .006, t + .008, k))
        return c
    return g
def steel(col=STEEL, s=0, rust=.25, ax=2, ribs=0):
    """Galvanised sheet: soft spangle, vertical water stains, a little rust near the low spots."""
    def g(P, N):
        c = fill(P, col); n = fbm(P, 2.4, s, 3); c = mixc(c, '#f0f7ff', ss(.50, .78, n) * .6); c = mixc(c, '#8d9cc6', ss(.45, .2, n) * .45); fr = np.ones(3) * 7.; fr[ax] = .5; q = noise(P, fr, s + 3); c = mixc(c, '#8e9bc8', ss(.62, .85, q) * .35); c = mixc(c, '#c8713c', ss(.70, .9, noise(P, fr * .8, s + 8)) * ss(.45, .7, n) * rust * 2)
        if ribs: r = np.abs((P[:, ax] * ribs) % 1 - .5) * 2; c = mixc(c, '#5a679c', ss(.72, .98, r) * .5); c = mixc(c, '#ffffff', ss(.45, .2, r) * .28)
        return c
    return g
def rubber(s=0, dust=.5):
    def g(P, N): n = fbm(P, 1.6, s, 3); c = mixc(fill(P, '#5d5878'), '#7d7896', ss(.5, .8, n) * .55); c = mixc(c, '#443d66', ss(.5, .25, n) * .55); return mixc(c, '#d9c7b8', ss(.55, .85, fbm(P, 4, s + 4)) * dust * .4 * (.3 + .7 * np.clip(N[:, 2], 0, 1)))
    return g
def strands(P, u, v, s=0, n=9., tw=.6):
    """Straw painted strand by strand. u runs along the bundle (metres), v = 0..1 round it."""
    a = (v * n + u * tw + .55 * noise(np.stack([u * 1.3, v * 0, v * 0], -1), 1, s + 2)) ; k = np.floor(a); f = a - k; kk = (k % n).astype(np.int64); r = _h(np.stack([kk, kk * 0, np.floor(u / 1.9 + kk * .37).astype(np.int64)], -1), s)
    c = fill(P, '#f3bd3c'); c = mixc(c, '#ffe27a', ss(.35, .8, r)); c = mixc(c, '#dd9a2e', ss(.35, .0, r) * .9); c = mixc(c, '#fff3b8', (r > .86) * .7); e = np.abs(f - .5) * 2
    c = mixc(c, '#a55f20', ss(.62, 1., e) * .85); c = mixc(c, '#fff0a8', ss(.45, .0, np.abs(f - .38) * 2) * .35); fr = noise(np.stack([u * 2.2, a * 2.5, a * 0], -1), 1, s + 6); return mixc(c, '#c98328', ss(.66, .9, fr) * .45)
def gingham(a='#ff4b2e', b=CREAM, k=5., axes=(0, 1)):
    def g(P, N): x = ((P[:, axes[0]] * k) % 1 < .5) * 1.; y = ((P[:, axes[1]] * k) % 1 < .5) * 1.; return mixc(fill(P, b), a, (x + y) * .5)
    return g

# ================================================================= pieces
def Mx(loc=(0, 0, 0), rot=(0, 0, 0), sc=1.): return Matrix.Translation(loc) @ Euler([D2(r) for r in rot], 'XYZ').to_matrix().to_4x4() @ (Matrix.Diagonal((*sc, 1)) if hasattr(sc, '__len__') else Matrix.Scale(sc, 4))
def Rz(a): return Matrix.Rotation(D2(a), 4, 'Z')
def aim(p0, p1, up=(0, 0, 1)):
    """Matrix that lays local Z on p0 -> p1, centred, local Y towards `up`."""
    p0, p1 = Vector(p0), Vector(p1); z = (p1 - p0).normalized(); u = Vector(up); u = Vector((0, 1, 0)) if abs(z.dot(u.normalized())) > .97 else u; y = (u - z * z.dot(u)).normalized(); x = y.cross(z)
    return Matrix.Translation((p0 + p1) / 2) @ Matrix((x, y, z)).transposed().to_4x4()
def mesh(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); smooth(o); return o
R_ = np.random.default_rng(11)
def box(name, sx, sy, sz, bev=.07, taper=0., bow=0., cuts=0, jit=.0, seg=1, twist=0.):
    """Hand-cut timber / slab: tapered to the top, bowed, jittered corners, chamfered, shaded as a hard shape with soft edges."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); L = max(range(3), key=lambda i: (sx, sy, sz)[i]); n = Vector([1. if i == L else 0. for i in range(3)])
    for i in range(cuts): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * ((i + 1) / (cuts + 1) - .5), plane_no=n)
    for v in bm.verts:
        t = v.co[L] + .5; k = 1 - taper * t; q = [v.co.x * sx, v.co.y * sy, v.co.z * sz]
        for i in range(3):
            if i != L: q[i] *= k
        q[(L + 1) % 3] += bow * 4 * t * (1 - t)
        if twist: a = twist * (t - .5); i, j = (L + 1) % 3, (L + 2) % 3; q[i], q[j] = q[i] * cos(a) - q[j] * sin(a), q[i] * sin(a) + q[j] * cos(a)
        v.co = Vector(q) + Vector(R_.uniform(-jit, jit, 3))
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .6], offset=bev, segments=seg, affect='EDGES', profile=.5, clamp_overlap=True)
    o = mesh(name, bm); o['hard'] = 1; return o
def slab(name, pts, depth, bev=.06, seg=1, hard=1):
    """Outline (x, z) pushed out along Y: signs, fins, zigzag trims, paws. Centred on y = 0."""
    bm = bmesh.new(); v = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]; f = bm.faces.new(v); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[x for x in e['geom'] if isinstance(x, bmesh.types.BMVert)])
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .4], offset=bev, segments=seg, affect='EDGES', profile=.5, clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); o = mesh(name, bm); o['hard'] = hard; return o
def eggpts(r, n=14, w=.80): return [(sin(a) * r * (w - .16 * cos(a)), cos(a) * r) for a in np.linspace(0, 2 * pi, n + 1)[:-1]]
def tube(name, pts, rad, seg=6, cap=(.6, .6), capn=1, n=2., ref=(0, 0, 1), sub=1):
    r = rad if hasattr(rad, '__len__') else [rad] * len(pts); return loft(name, [(*p, q, q, n) for p, q in zip(pts, r)], seg=seg, sub=sub, cap=cap, capn=capn, ref=ref)
def ring(name, prof, seg=28, wob=0., s=0, zz=None, close=True):
    """Lathe round Z from (radius, z) points, UV'd as a clean strip. zz: (point index, teeth, amplitude) makes that ring a broken zigzag."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); rows = []; L = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(prof, prof[1:])])]; Rm = max(p[0] for p in prof); rr = np.random.default_rng(s)
    for i, (r, z) in enumerate(prof):
        row = []
        for j in range(seg):
            a = 2 * pi * j / seg + pi / 2; zz_ = 0
            for q in (zz or ()):
                if q[0] == i: zz_ = float(crack(V([j / seg + 1e-6]), q[1], q[2], q[3] if len(q) > 3 else 0)[0])
            k = r * (1 + wob * sin(a * 2 + s) * .5 + wob * sin(a * 3 + 2 * s) * .5); row.append(bm.verts.new((cos(a) * k, sin(a) * k, z + zz_)))
        rows.append(row)
    for i in range(len(prof) - 1):
        for j in range(seg):
            k = (j + 1) % seg; f = bm.faces.new([rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]])
            for l, p in zip(f.loops, [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]): l[uvl].uv = (p[0] / seg * 2 * pi * Rm, L[p[1]])
    for i, up in ((0, 0), (-1, 1)):
        if close and prof[i][0] > 1e-3 and close != ('top' if not up else 'bot'):
            c = bm.verts.new((0, 0, prof[i][1])); y0 = L[-1] + Rm * 1.1 if up else -Rm * 1.1
            for j in range(seg):
                k = (j + 1) % seg; vs = [rows[i][j], rows[i][k], c]; f = bm.faces.new(vs if up else vs[::-1])
                for l in f.loops: l[uvl].uv = (l.vert.co.x + Rm, l.vert.co.y + y0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4); return mesh(name, bm)
def trim(o, d, k=.7):
    """Deletes the faces that look along local direction d: undersides and backs that can never be seen."""
    d = Vector(d).normalized(); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(d) > k], context='FACES'); bm.to_mesh(o.data); bm.free(); return o
def prism(name, pts, rows, seam=0):
    """Chunky block from an outline (x, y), counter-clockwise, and rows (inset, z). The wall is ONE clean UV strip with its seam at point `seam`, the top its own island."""
    p = V(pts, float); n = len(p); e = np.roll(p, -1, 0) - p; e /= np.linalg.norm(e, axis=1)[:, None]; nr = np.stack([e[:, 1], -e[:, 0]], 1); m = nr + np.roll(nr, 1, 0); m /= np.maximum((m * nr).sum(1), .35)[:, None]
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); R3 = [[bm.verts.new((*(p[i] - m[i] * q), z)) for i in range(n)] for q, z in rows]; u = np.r_[0, np.cumsum([math.dist(p[(seam + i) % n], p[(seam + i + 1) % n]) for i in range(n)])]; v = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(rows, rows[1:])])]
    for j in range(len(rows) - 1):
        for i in range(n):
            a, b = (seam + i) % n, (seam + i + 1) % n; f = bm.faces.new([R3[j][a], R3[j][b], R3[j + 1][b], R3[j + 1][a]])
            for l, q in zip(f.loops, ((u[i], v[j]), (u[i + 1], v[j]), (u[i + 1], v[j + 1]), (u[i], v[j + 1]))): l[uvl].uv = q
    f = bm.faces.new(R3[-1])
    for l in f.loops: l[uvl].uv = (l.vert.co.x + u[-1] / 2, l.vert.co.y + v[-1] + 2)
    bmesh.ops.triangulate(bm, faces=[f]); o = mesh(name, bm); o['hard'] = 1; return o
def lash(name, r, h, coils, w=.09, seg=12, n=2., sy=1.):
    """Rope wound round a post: one bulged sleeve (n > 2 hugs a square post), the strands are painted by lashp."""
    o = ring(name, [(r + w * (i % 2), (i / (2 * coils) - .5) * h) for i in range(2 * coils + 1)], seg, close=False)
    for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); k = (abs(cos(a)) ** n + abs(sin(a)) ** n) ** (-1 / n); v.co.x *= k; v.co.y *= k * sy
    o.data.update(); return o
def lashp(h, coils, col='#ecd3a0', dk='#8f5f38', twist=9):
    def g(P, N):
        q = (P[:, 2] / h + .5) * coils; f = np.abs(q % 1 - .5) * 2; a = np.arctan2(P[:, 1], P[:, 0]) / (2 * pi); s_ = np.abs(((a * twist + q * 1.0) % 1) - .5) * 2
        c = mixc(fill(P, col), dk, ss(.62, .98, s_) * .75); c = mixc(c, '#fff6da', ss(.5, .1, s_) * ss(.6, .1, f) * .45); return mixc(c, dk, ss(.70, 1., f) * .9)
    return g
def stripes(pts, cols, step, share=.3, sub=6):
    """Bands square across a hose: colour by the distance along its centre line."""
    C = catmull(V(pts, float), sub); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    def g(P, N): i = np.concatenate([((q[:, None] - C[None]) ** 2).sum(-1).argmin(1) for q in np.array_split(P, len(P) // 4000 + 1)]); t = np.clip(((P - C[np.maximum(i - 1, 0)]) * (C[np.minimum(i + 1, len(C) - 1)] - C[np.maximum(i - 1, 0)])).sum(-1) / np.maximum(((C[np.minimum(i + 1, len(C) - 1)] - C[np.maximum(i - 1, 0)]) ** 2).sum(-1), 1e-9), 0, 1); d = L[np.maximum(i - 1, 0)] * (1 - t) + L[np.minimum(i + 1, len(C) - 1)] * t; return mixc(mixc(fill(P, cols[0]), '#7a72d8', ss(.3, .9, N[:, 2]) * .35), cols[1], (d / step % 1 < share) * 1.)
    return g
def stud(name='stud', r=.21, h=.12):
    """Our egg-shaped Roblox stud: a raised soft oval, long axis Y."""
    p = eggpts(r, 10); bm = bmesh.new(); rows = [[bm.verts.new((x * k, z * k, y)) for x, z in p] for k, y in ((1.0, -.02), (.80, h))]
    for a, b in zip(rows, rows[1:]):
        for i in range(10): j = (i + 1) % 10; bm.faces.new([a[i], a[j], b[j], b[i]])
    bm.faces.new(rows[-1]); return mesh(name, bm)
def bolt(name, r=.09, h=.07): return ring(name, [(r, -.02), (r * .92, h * .6), (r * .45, h)], seg=6, close='top')
def helix(name, r, h, turns, wire, per=10, seg=5, flat=.25):
    pts = []; n = int(turns * per)
    for i in range(n + 1): t = i / n; q = ss(0, 1, np.float64(t)) * flat + t * (1 - flat); a = t * turns * 2 * pi; pts.append((cos(a) * r, sin(a) * r, wire + q * (h - 2 * wire)))
    return tube(name, pts, wire, seg=seg, cap=(.4, .4))

ITEMS = []; NODES = {}
class Item: pass
def node(name, pivot=(0, 0, 0)): NODES[name] = Vector(pivot); return name
def A(nd, o, pt, at=None, copies=(), tex=1., ao=1., lit=1., uv=None, edge=1.):
    """Adds piece `o` (modelled at the origin) to node `nd`, placed by matrix `at`; copies = more placements that share its texels."""
    at = at or Matrix(); it = Item(); co = V([v.co[:] for v in o.data.vertices])
    if 'UVMap' not in o.data.uv_layers or uv == 'smart' or not o.data.uv_layers:
        for l in list(o.data.uv_layers): o.data.uv_layers.remove(l)
    fn = pt if not isinstance(pt, str) else paint(pt, chip=0)
    o.data.transform(at)
    def wrap(P, N): Mi, Ri = V(p.at.inverted(), np.float64), V(p.at.to_3x3().normalized().transposed(), np.float64); return fn((P.astype(np.float64) @ Mi[:3, :3].T + Mi[:3, 3]).astype(np.float32), (N @ Ri.T).astype(np.float32))
    p = Part(o, nd if not copies else (lambda P: {}), wrap, hi=o, texel=tex, ao=ao, lit=lit); p.node = nd; p.nm = o.name.split('.')[0]; p.at = at; p.copies = [c if isinstance(c, tuple) else (nd, c) for c in copies]; p.edge = edge; p.hard = bool(o.get('hard')); ITEMS.append(p); return p

def shift_node(nd, T_):
    for p in ITEMS:
        if p.node == nd: p.lo.data.transform(T_); p.at = T_ @ p.at; p.copies = [(m, T_ @ C) if m == nd else (m, C) for m, C in p.copies]

# ================================================================= bake: all pieces of one asset together, three passes: occlusion, sky light, worn edges
def bake_group(parts, img, ao_dist, off, spp, wear):
    s = bpy.context.scene; W = s.world; W.light_settings.distance = ao_dist; tmp = []; can = []
    mat = bpy.data.materials['target']; nt = mat.node_tree
    for p in parts:
        me = p.lo.data; me.materials.clear(); me.materials.append(mat)
        o = link(me.copy(), 'cn'); can.append(o)
        for _, C in p.copies: q = link(me, 'cp'); q.matrix_world = Matrix.Translation(off) @ C @ p.at.inverted(); tmp.append(q)
        p.lo.hide_render = True
    J = join('J', can) if len(can) > 1 else can[0]; J.location = off; tmp.append(J)
    bpy.ops.mesh.primitive_plane_add(size=90, location=off - Vector((0, 0, 30 if parts[0].node == 'egg' else 0))); g = bpy.context.object; tmp.append(g); gm = bpy.data.materials.get('grass') or bpy.data.materials.new('grass'); gm.use_nodes = True; [n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0].inputs['Base Color'].default_value = (.35, .5, .22, 1); g.data.materials.append(gm)
    out = {}; size = img.size[0]; buf = np.empty(size * size * 4, np.float32); surf = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0].inputs[0]; bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; em = nt.nodes['em']; nt.nodes['aon'].inputs['Distance'].default_value = wear
    for k, typ, kw in (('ao', 'AO', {}), ('light', 'DIFFUSE', dict(pass_filter={'DIRECT', 'INDIRECT'})), ('edge', 'EMIT', {})):
        s.cycles.samples = max(4, spp // 2) if k == 'edge' else spp; nt.links.new(em.outputs[0] if k == 'edge' else bs.outputs[0], surf); only(J)
        bpy.ops.object.bake(type=typ, margin=0, use_clear=True, target='IMAGE_TEXTURES', **kw); img.pixels.foreach_get(buf); a = buf.reshape(size, size, 4); out[k] = (a[..., :3].copy(), a[..., 3] > .5)
    for o in tmp: bpy.data.objects.remove(o, do_unlink=True)
    return out
def bake_all(groups, size, spp):
    s = bpy.context.scene; t = time.time(); B = raster(size, 2); B['ss'] = 2; print('raster %.0fs' % (time.time() - t), flush=True)
    W = bpy.data.worlds.new('W'); s.world = W; W.use_nodes = True; nt = W.node_tree; bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[2].default_value = 1
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    if not any(n.type == 'OUTPUT_WORLD' and n.inputs[0].is_linked for n in nt.nodes): nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0])
    e = cr.color_ramp.elements; e[0].position = 0.; e[0].color = (.30, .27, .33, 1); e[1].position = 1.; e[1].color = (1.35, 1.33, 1.30, 1); q = e.new(.5); q.color = (.62, .64, .72, 1)
    mat = bpy.data.materials.new('target'); mat.use_nodes = True; nt = mat.node_tree; b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Base Color'].default_value = (.8, .8, .8, 1); b.inputs['Roughness'].default_value = 1
    img = bpy.data.images.new('bake', size, size, alpha=True, float_buffer=True, is_data=True); it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; nt.nodes.active = it
    a = nt.nodes.new('ShaderNodeAmbientOcclusion'); a.name = 'aon'; a.inside = True; a.only_local = True; a.samples = 8; em = nt.nodes.new('ShaderNodeEmission'); em.name = 'em'; nt.links.new(a.outputs['AO'], em.inputs[0])
    for k in ('ao', 'light', 'wear'): B[k] = np.zeros((size, size, 3), np.float32)
    B['hit'] = np.zeros((size, size), bool)
    for p in PARTS: p.lo.hide_render = True
    for i, (name, ps, dist, wear) in enumerate(groups):
        t = time.time(); r = bake_group(ps, img, dist, Vector((i * 200, 0, 0)), spp, wear)
        for k, kk in (('ao', 'ao'), ('light', 'light'), ('edge', 'wear')): c, m = r[k]; B[kk][m] = c[m]; B['hit'] |= m
        print('bake %s %d pieces %.0fs' % (name, len(ps), time.time() - t), flush=True)
    return B
def compose2(B, shadow='#7a3fa8', ao_gain=.84, light_gain=.46, edge_gain=.5):
    """Like toy.compose, but the worn-edge light comes from a real ray test, so flat faces stay flat and only true corners catch the brush."""
    ids = B['id']; alb = np.zeros(ids.shape + (3,), np.float32) + .5; w = np.ones(ids.shape + (3,), np.float32)
    for i, p in enumerate(PARTS):
        m = ids == i
        if m.any(): P, N = B['pos'][m], B['nor'][m]; alb[m] = np.clip(p.paint(P, N), 0, 1); w[m] = np.stack([p.ao(P) if callable(p.ao) else np.full(len(P), p.ao), np.full(len(P), p.lit), np.full(len(P), p.edge)], 1)
    Mk = ids >= 0; w = down(w, Mk, B['ss'])[0]; alb, mask = down(alb, Mk, B['ss']); hit = B['hit']; g = lambda k, r: dilate(blur(B[k], hit, r), hit, 6)
    ao = g('ao', 2)[..., 0]; li = g('light', 2).mean(-1); ed = 1 - g('wear', 1)[..., 0]
    a = np.clip(1 - (1 - ss(0., .95, ao)) * ao_gain * w[..., 0], 0, 1)[..., None]; deep = alb * alb * .55 + alb * hexc(shadow) * .35; c = deep * (1 - a) + alb * a
    ref = np.median(li[mask & (ao > .5)]); k = np.clip(li / ref, .45, 1.6)[..., None]; c = c * (1 + (k - 1) * light_gain * w[..., 1:2])
    e = np.clip((ed - .16) * 2.4, 0, 1)[..., None] * a * w[..., 2:]; c = c + (np.clip(alb * .55 + .45, 0, 1) - c) * e * edge_gain
    B['albedo'] = alb; return dilate(np.clip(c, 0, 1), mask), mask
def export_nodes(path, order):
    mat = bpy.data.materials.get('atlas') or bpy.data.materials.new('atlas'); made = {}; st = {}
    for o in bpy.data.objects: o.name = 'zz'
    for nd in order:
        obs = []
        for p in ITEMS:
            for C in [None] * (p.node == nd) + [c for m, c in p.copies if m == nd]:
                me = p.lo.data.copy(); me.materials.clear(); me.materials.append(mat)
                if C is not None:
                    T_ = C @ p.at.inverted(); me.transform(T_)
                    if T_.determinant() < 0: me.flip_normals()
                obs.append(link(me, 'x')); obs[-1].hide_render = False
        o = join(nd, obs) if len(obs) > 1 else obs[0]; o.name = nd; o.data.name = nd; pv = NODES[nd]; o.data.transform(Matrix.Translation(-pv)); o.location = pv
        if '__' in nd: par = made[nd.split('__')[0]]; o.parent = par; o.location = pv - NODES[par.name]
        made[nd] = o; bb = V([(v.co + pv)[:] for v in o.data.vertices]); st[nd] = dict(tris=tris(o), verts=len(o.data.vertices), lo=[round(float(x), 2) for x in bb.min(0)], hi=[round(float(x), 2) for x in bb.max(0)], pivot=[round(x, 3) for x in pv])
    bpy.context.view_layer.update(); export(path, list(made.values())); return st
def drop_floor():
    for p in ITEMS:   # faces that lie on the grass are never seen
        if p.copies or p.node == 'egg' or '__port' in p.node: continue
        bm = bmesh.new(); bm.from_mesh(p.lo.data); d = [f for f in bm.faces if f.normal.z < -.9 and max(v.co.z for v in f.verts) < .05]
        if d: bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(p.lo.data)
        bm.free()
def cull2(parts, dist=.35, rays=20):
    """toy.cull tests only a face's middle and corners, which eats big planks that are merely crossed by others. This one samples large faces densely."""
    from mathutils.bvhtree import BVHTree
    k = np.arange(rays) + .5; ph = np.arccos(1 - k / rays); th = pi * (1 + 5 ** .5) * k; H = [Vector(h) for h in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)]; g = {}; n1 = 0
    for p in parts:
        if isinstance(p.bone, str): g.setdefault(p.bone, []).append(p)
    for ps in g.values():
        vs, fs = [], []
        for p in ps: o = len(vs); vs += [v.co.copy() for v in p.lo.data.vertices]; fs += [[i + o for i in f.vertices] for f in p.lo.data.polygons]
        bv = BVHTree.FromPolygons(vs, fs)
        for p in ps:
            me = p.lo.data; dead = []
            for f in me.polygons:
                N = f.normal; co = [me.vertices[i].co for i in f.vertices]; m = max(1, min(7, int(math.sqrt(f.area) / .16))); pts = [f.center.lerp(co[i].lerp(co[(i + 1) % len(co)], a / m), b / (m + .15)) for i in range(len(co)) for a in range(m) for b in range(1, m + 1)] + [f.center]; q = N.to_track_quat('Z', 'Y'); D = [q @ h for h in H]
                if all(bv.ray_cast(c + N * .0015, d, dist)[0] is not None for c in pts for d in D): dead.append(f.index)
            if dead: n1 += len(dead); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES'); bm.to_mesh(me); bm.free()
    return n1
def harden():
    for p in ITEMS:
        if p.hard:
            m = p.lo.modifiers.new('w', 'WEIGHTED_NORMAL'); m.weight = 60; m.keep_sharp = False; m.mode = 'FACE_AREA_WITH_ANGLE'; apply_mods(p.lo)
def build(tag, builders, order):
    t0 = time.time(); reset(); ITEMS.clear(); NODES.clear(); groups = []
    for name, fn, dist, wear in builders: n = len(ITEMS); fn(); groups.append((name, ITEMS[n:], dist, wear))
    t = time.time(); drop_floor(); nc = [cull2(ps) for _, ps, _, _ in groups]; harden(); print('model %.0fs cull %s %.0fs' % (t - t0, nc, time.time() - t), flush=True)
    for p in ITEMS:
        if p.node == 'egg': continue
        while len(p.lo.data.uv_layers) > 1: p.lo.data.uv_layers.remove(p.lo.data.uv_layers[-1])
    if '--dry' in sys.argv:       # count only: triangles per node and piece, no bake
        from collections import Counter
        C_ = Counter(); nn = Counter()
        for p in ITEMS:
            for m in [p.node] + [m for m, _ in p.copies]: C_[m, p.nm] += tris(p.lo); nn[m] += tris(p.lo)
        for m, k in nn.items():
            if '__port' not in m or m.endswith('t1'): print(m, k, ' '.join('%s:%d' % (a, b) for (x, a), b in C_.most_common() if x == m))
        print('total', sum(nn.values())); return
    t = time.time(); pack(SIZE, 3); print('pack %.0fs' % (time.time() - t), flush=True)
    B = bake_all(groups, SIZE, SPP); img, mask = compose2(B); save_png(img, '%s/%s.png' % (OUT, tag)); save_png(dilate(B['albedo'], mask, 6), '%s/%s_albedo.png' % (OUT, tag))
    st = export_nodes('%s/%s.glb' % (OUT, tag), order); st['_fill'] = round(float(mask.mean()), 3); st['_tris'] = sum(v['tris'] for v in st.values() if isinstance(v, dict)); st['_time'] = round(time.time() - t0)
    # heaviest pieces, handy when trimming
    top = sorted(((tris(p.lo) * (1 + len(p.copies)), p.node, p.lo.name, 1 + len(p.copies)) for p in ITEMS), reverse=True)[:22]; print('HEAVY', [t for t in top], flush=True); json.dump(st, open('%s/%s.json' % (OUT, tag), 'w'), indent=1); print(json.dumps(st), flush=True)

# ================================================================= shared little props
class Arc:
    """A tapered, wavering bundle of straw bent round the nest."""
    def __init__(s, r, z, a0, span, rad, seed, wob=.10, lift=.12, out=.35):
        s.r, s.z, s.a0, s.sp, s.rad, s.k, s.w, s.l, s.o = r, z, D2(a0), D2(span), rad, seed, wob, lift, out
    def c(s, t): a = s.a0 + s.sp * t; e = np.clip((np.abs(t - .5) - .36) / .14, 0, 1) ** 2; return a, s.r + s.w * np.sin(a * 5 + s.k) + e * s.o, s.z + s.l * np.sin(a * 3 + s.k * 2) + e * s.o * .25
    def mesh(s, n=13, seg=7):
        t = np.linspace(0, 1, n); a, r, z = s.c(t); rad = s.rad * (1 - np.clip((np.abs(t - .5) - .30) / .20, 0, 1) ** 1.6 * .80); return tube('arc', np.stack([np.cos(a) * r, np.sin(a) * r, z], 1), rad, seg=seg, cap=(.8, .8))
    def paint(s, P, N): a = (np.arctan2(P[:, 1], P[:, 0]) - s.a0 + .6) % (2 * pi) - .6; t = np.clip(a / s.sp, 0, 1); _, r, z = s.c(t); v = np.arctan2(P[:, 2] - z, np.hypot(P[:, 0], P[:, 1]) - r) / (2 * pi) % 1; return strands(P, a * s.r, v, s.k, 11, .9)
def straw(L=.9, w=.055, bend=.12): return trim(loft('straw', [(0, 0, 0, w * .8, w * .6, 2), (bend * .5, 0, L * .5, w, w * .7, 2), (bend * 1.6, 0, L, w * .55, w * .45, 2)], seg=4, sub=1, cap=(0, 0), ref=(0, 1, 0)), (0, 0, -1), .85)
def strawp(P, N): c = mixc(mixc(fill(P, '#ffc93a'), '#ffe67c', ss(.35, .9, P[:, 2])), '#e09a2c', (1 - ss(0, .35, P[:, 2])) * .8); return mixc(c, '#c47a22', ss(.55, .85, noise(P, V([34., 34., 1.5]), 3)) * .6)
def shellegg(r=1., seg=12, rows=7, skip=0):
    """Real egg profile, height 2r * 1.0, standing on z = 0, widest a little below the middle."""
    H = 2 * r; pr = []
    for i in range(rows + 2): q = pi * i / (rows + 1); z = -cos(q); w = sin(q) * (.80 - .115 * z - .035 * z * z); pr.append((max(w * r, 0 if i in (0, rows + 1) else 0), H * (z + 1) / 2))
    pr[0] = (1e-4, 0.); pr[-1] = (1e-4, H); return ring('egg', pr[skip:], seg=seg, close='top' if skip else True)       # skip = hidden rows left out at the bottom
def eggp(col, lo, hi, H, spots=None, s=0, dens=.5):
    def f(P, N):
        t = P[:, 2] / H; c = mixc(mixc(fill(P, col), lo, ss(.55, .0, t) * .75), hi, ss(.45, .95, t) * .8); c = mixc(c, lo, ss(.55, .85, fbm(P, 2.6 / H, s, 2)) * .25)
        if spots: n = noise(P, 13 / H, s + 5) * .7 + noise(P, 27 / H, s + 6) * .3; c = mixc(c, spots, ss(.74, .78, n + (.5 - t) * .10 * dens * 2) * .75)
        return c
    return f
def bale(nm='bale', sx=1.9, sy=1.1, sz=1.0, seg=1): return box(nm, sx, sy, sz, bev=.17, jit=.04, seg=seg)
def balep(sx=1.9):
    def f(P, N):
        c = strands(P, P[:, 0] + P[:, 1] * .3, (P[:, 2] * .42 + P[:, 1] * .42) % 1, 3, 13, .2); e = np.abs(N[:, 0]) > .7; c = mixc(c, '#c98a30', e * (.25 + .5 * (noise(P, 14, 2) > .55)))
        for x in (-.27, .27): c = mixc(c, SCARF, (np.abs(P[:, 0] / sx - x + .008 * np.sin(P[:, 2] * 20)) < .022) * 1.); c = mixc(c, '#a86a22', (np.abs(np.abs(P[:, 0] / sx - x) - .032) < .012) * .6)
        return c
    return f
def ropep(col='#e8cf9a', dk='#a87a45', f=9.):
    return lambda P, N: mixc(mixc(fill(P, col), dk, ss(.55, .9, np.abs((((np.arctan2(P[:, 1], P[:, 0]) * 2.2 + P[:, 2] * f) % 1) - .5) * 2)) * .8), '#fff3cf', ss(.5, .8, noise(P, 4, 2)) * .3)

# ================================================================= NEST: a giant straw nest on tractor springs. Hero lands on z = 2.72
NS0, NS1 = .50, 1.95     # spring feet and spring tops
def nest():
    node('nest'); node('nest__spring', (0, 0, NS0)); node('nest__bowl', (0, 0, NS1)); R = np.random.default_rng(3)
    # --- crossed railway sleepers with steel cups
    for i, (y, a, L, w) in enumerate([(-1.62, 3, 6.0, .80), (1.58, -2, 5.8, .76)]): A('nest', box('beam', L, w, .46, .08, jit=.03, cuts=2), wood(s=i * 5, ax=0, base='#cd9358', dark='#8a563a'), Mx((.05 * i, y, .23), (0, 0, a)), ao=.7)
    for i, (x, a, L) in enumerate([(-1.64, 2, 5.3), (1.62, -3, 5.6)]): A('nest', box('beam2', .70, L, .36, .08, jit=.03, cuts=2), wood(s=20 + i, ax=1, base='#cd9358', dark='#8a563a'), Mx((x, .05, .36), (0, 0, a)), ao=.7)
    SP = [(-1.66, -1.60), (1.62, -1.66), (1.62, 1.60), (-1.66, 1.58)]
    cup = lambda x, y, z: Mx((x, y, z)); A('nest', ring('cup', [(.86, 0), (.86, .14), (.70, .20), (.66, .08), (.1, .08)], 12, close=False), steel('#8a97bd', 4, .5), cup(*SP[0], .46), [cup(*p, .46) for p in SP[1:]], uv='smart')
    # --- fat red coil springs
    def spp(P, N): c = paint('#ff4b2e', '#ff7550', '#ee3a28', '#ffd9b0', 6, .05, 1.6)(P, N); c = mixc(c, '#c42a2c', ss(-.25, -.95, N[:, 2]) * .6); return mixc(c, '#ffb08a', ss(.62, .90, N[:, 2]) * .85)          # clean red, a painted light band along the top of each coil
    A('nest__spring', helix('coil', .62, NS1 - NS0 + .12, 2.75, .175, 13, 6), spp, Mx((*SP[0], NS0 + .02)), [Mx((*SP[1], NS0 + .02), (0, 0, 80)), Mx((*SP[2], NS0 + .02), (0, 0, 170)), Mx((*SP[3], NS0 + .02), (0, 0, 250))], tex=1.0, ao=.11, lit=.12)
    A('nest__spring', ring('strut', [(.42, 0), (.38, .75), (.26, .78), (.26, NS1 - NS0)], 12), steel(s=9, rust=.4), Mx((0, 0, NS0 - .1)), tex=.7)
    # --- bowl
    B = 'nest__bowl'; A(B, ring('plate', [(2.05, 1.60), (2.35, 1.64), (2.42, 1.82), (2.3, 1.95)], 20, .02, close='bot'), paint(TEAL, '#5fe3cf', '#0f7f86', '#cfd8ea', 3, .14), tex=.6)
    arcs = [Arc(2.62, 1.98, 200, 215, .36, 1), Arc(2.66, 1.96, 30, 205, .37, 2), Arc(3.00, 2.24, 250, 190, .38, 3), Arc(2.98, 2.26, 60, 215, .38, 4), Arc(2.98, 2.57, 170, 170, .30, 5, .08, .06), Arc(3.0, 2.55, 325, 215, .31, 6, .08, .06)]
    for q in arcs: A(B, q.mesh(), q.paint, tex=1.15, ao=.9)
    A(B, ring('fillr', [(2.2, 1.8), (2.72, 2.0), (2.95, 2.4), (2.75, 2.68), (2.1, 2.62)], 20, close=False), lambda P, N: strands(P, np.arctan2(P[:, 1], P[:, 0]) * 2.8, P[:, 2] * .5, 8, 14, .4) * .86, tex=.4)
    # deck: 12 painted boards, alternately cream and red, with egg studs
    def sect(r0, r1, a, h, bev): return slab('sect', [(sin(D2(t)) * r, -cos(D2(t)) * r) for r, L in ((r1, np.linspace(-a, a, 4)), (r0, np.linspace(a, -a, 3))) for t in L], h, bev)
    n = 12; HD = 2.74
    seg = lambda i: Mx((0, 0, HD - .10 + .025 * ((i * 7) % 3 - 1)), (0, 0, i * 30 + ((i * 5) % 3 - 1) * 1.2)) @ Mx((0, 0, 0), (-90 + ((i * 3) % 5 - 2) * .6, 0, 0)) @ Mx((0, 0, 0), (0, 180, 0))
    for k, (c, h, l) in enumerate([(CREAM, '#ffffff', '#e9c08c'), ('#d8432f', '#ff7a58', '#8f2433')]):
        for v in (0, 2): A(B, trim(sect(1.98, 2.80, 13.6, .22, .05), (0, 1, 0), .9), paint(c, h, l, WOOD_D, 31 + k + v, .20, 1.3), seg(k + v), [seg(k + v + 4), seg(k + v + 8)], tex=1.3, uv='smart')
    st = lambda i: Mx((sin(D2(i * 15 + 7.5)) * 2.41, -cos(D2(i * 15 + 7.5)) * 2.41, HD), (0, 0, i * 15 + 7.5))
    grp = lambda i: int(((i * 15 + 7.5 + 15) // 30) % 2); L0 = [i for i in range(24) if grp(i) == 0]; L1 = [i for i in range(24) if grp(i) == 1]
    A(B, stud(r=.235, h=.13), paint(YOLK, '#ffe06a', '#e07a1a', s=2, chip=0), st(L0[0]), [st(i) for i in L0[1:]], tex=1.2); A(B, stud(r=.235, h=.13), paint(CREAM, '#ffffff', '#efc79a', s=2, chip=0), st(L1[0]), [st(i) for i in L1[1:]], tex=1.2)
    # quilted landing cushion with the shell-crack target
    def cush(P, N):
        x, y = P[:, 0], P[:, 1]; r = np.hypot(x, y); a = np.arctan2(y, x) / (2 * pi) % 1; c = mixc(mixc(fill(P, TEAL), '#4fe0cc', ss(.45, .8, fbm(P, 1.3, 2)) * .5), '#0d8f92', ss(1.2, 2.05, r) * .5)
        q1, q2 = (x + y) * 1.15, (x - y) * 1.15; d = np.minimum(np.abs(q1 % 1 - .5), np.abs(q2 % 1 - .5)); c = mixc(c, '#0a6f7c', (1 - ss(.0, .09, d)) * .55); c = mixc(c, '#8ff0dd', ss(.10, .16, d) * (1 - ss(.16, .3, d)) * .35)
        k = crack(a, 13, .13, 4); b = np.abs(r - 1.38 - k); c = mixc(c, '#0a6f7c', (1 - ss(.15, .19, b)) * .5); c = mixc(c, CREAM, 1 - ss(.10, .125, b))
        e = eggd(x, y + .02, .82); c = mixc(c, '#0a6f7c', (1 - ss(1.08, 1.14, e)) * .5); c = mixc(c, CREAM, 1 - ss(1., 1.03, e)); e2 = np.hypot(x, y + .16); c = mixc(c, '#ffd23e', 1 - ss(.30, .325, e2)); c = mixc(c, '#ff9d1c', (1 - ss(.30, .325, e2)) * ss(-.05, -.32, y + .16 + .3 * x) * .7); c = mixc(c, '#ffffff', (1 - ss(.07, .09, np.hypot(x + .1, y + .04))) * .9)
        return c
    A(B, ring('cushion', [(2.04, 2.58), (2.02, 2.72), (1.80, 2.70), (1.45, 2.56), (.95, 2.47), (.45, 2.43)], 24, close='top'), cush, tex=1.7, ao=.75)
    # red baler twine wraps
    wrap = lambda a: Rz(a) @ Mx((2.86, 0, 2.25)); w = tube('wrap', [(cos(t) * .55, 0, sin(t) * .60) for t in np.linspace(pi * -.95, pi * .72, 10)], .065, seg=5, ref=(0, 1, 0))
    A(B, w, lambda P, N: mixc(fill(P, SCARF), '#a81f2a', ss(.4, .9, np.abs(((np.arctan2(P[:, 2], P[:, 0]) * 3.4 + P[:, 1] * 6) % 1 - .5) * 2)) * .7), wrap(-68), [wrap(a) for a in (-100, -20, 30, 95, 158, 208)], tex=.9)
    # stray straws, long and chunky so the outline is a nest and not a doughnut
    pos = []
    for i in range(64):
        a = [8, 52, 88, 131, 172, 214, 243, 291, 327][i % 9] + R.normal(0, 5.5) if i < 54 else R.uniform(0, 360); z = R.choice([1.98, 2.25, 2.62], p=[.3, .35, .35]) + R.uniform(-.1, .1); r = {True: 2.9, False: 3.2}[z < 2.1 or z > 2.5] - .05; pos.append(Rz(a) @ Mx((r, 0, z), (R.uniform(48, 82) * R.choice([-1, 1]), R.uniform(38, 95) - (22 if z > 2.5 else 0), R.uniform(-20, 20)), R.uniform(.75, 1.45)))
    for k in range(3): q = pos[k::3]; A(B, straw(1.18, .078, [.26, -.22, .1][k]), strawp, q[0], q[1:], tex=1.1, ao=.15, lit=.25)
    # one lost feather
    def fe(P, N): e = np.abs(((P[:, 2] * 5 + np.abs(P[:, 0]) * 4) % 1) - .5) * 2; c = mixc(fill(P, '#fffaf0'), '#e3cfe0', ss(.6, 1, e) * .5); c = mixc(c, SCARF, ss(1.05, 1.2, P[:, 2] + .1 * np.sin(P[:, 0] * 30))); return mixc(c, '#f0b04a', (np.abs(P[:, 0]) < .025) * (P[:, 2] < 1.25))
    A(B, slab('feather', [(-.03, -.3), (.03, -.3), (.05, .1), (.24, .35), (.30, .75), (.22, 1.2), (.05, 1.62), (-.12, 1.35), (-.24, .95), (-.22, .7), (-.27, .45), (-.05, .1)], .07, .02), fe, Rz(146) @ Mx((2.9, 0, 2.6), (12, 22, 90), 1.25), tex=1.2, uv='smart')
    shift_node(B, Mx((0, 0, .30)))
    # --- chicken ramp (front left, towards the lift mat)
    RP = Rz(-28); a0, a1 = V((0, -5.60, .05)), V((0, -3.25, 2.76)); mid = aim(a0, a1, (0, -1, 1))
    A('nest', box('ramp', 1.30, .19, 3.62, .05, jit=.02, cuts=1, bow=0), wood(s=33, ax=2, planks=.42), RP @ mid)
    for i in range(7): A('nest', box('cleat', 1.42, .14, .17, .04, jit=.02), paint(CREAM, '#ffffff', '#e0b483', WOOD_D, 40 + i, .2), RP @ mid @ Mx((R.uniform(-.03, .03), .13, -1.48 + i * .49), (0, R.uniform(-4, 4), 0)))
    for sx in (-1, 1): A('nest', box('leg', .22, .2, 1.45, .04, jit=.02), wood(s=50 + sx), RP @ aim((sx * .48, -4.05, 0), (sx * .42, -3.85, 1.85)))
    # --- launch box: an old tractor dashboard on a leaning post, right side
    PX = Rz(38) @ Mx((3.85, 0, 0), (0, -4, 0)); FC = Rz(-38) @ Rz(-12)
    A('nest', box('post', .46, .46, 4.0, .08, taper=.12, jit=.03, cuts=2, bow=.05), wood(s=60), PX @ Mx((0, 0, 2.0)))
    H = PX @ Mx((0, 0, 3.75)) @ FC; A('nest', box('dash', 1.55, .62, 1.05, .13, taper=.0, jit=.03, seg=2), paint(TEAL, '#63e6d2', '#0e7c86', '#cfd8ea', 70, .20), H @ Mx((0, -.12, .1), (-14, 0, 3)))
    HF = H @ Mx((0, -.12, .1), (-14, 0, 3)) @ Mx((0, -.33, 0))
    def dial(P, N): r = np.hypot(P[:, 0], P[:, 1]); a = np.arctan2(P[:, 1], P[:, 0]); c = fill(P, CREAM); c = mixc(c, '#35b84a', (r > .19) * (a > 1.6) * (a < 2.9)); c = mixc(c, YOLK, (r > .19) * (a > .8) * (a <= 1.6)); c = mixc(c, SCARF, (r > .19) * (a > -.2) * (a <= .8)); nd_ = np.abs(P[:, 0] * sin(.7) - P[:, 1] * cos(.7)); c = mixc(c, '#3a2a55', (nd_ < .022) * (P[:, 0] * cos(.7) + P[:, 1] * sin(.7) > -.04) * (r < .24)); return mixc(c, '#5a6290', ss(.275, .285, r))
    A('nest', ring('dial', [(.34, -.03), (.34, .06), (.28, .08), (.05, .07)], 16), dial, HF @ Mx((-.38, 0, .12), (90, 0, 0)), tex=1.8)
    A('nest', ring('btn', [(.26, -.02), (.26, .07), (.20, .08), (.20, .17), (.13, .22)], 14), lambda P, N: mixc(fill(P, '#ff3b2a'), '#ffd23e', (np.hypot(P[:, 0], P[:, 1]) > .215) * 1.), HF @ Mx((.40, 0, .14), (90, 0, 0)), tex=1.5)
    A('nest', box('plateb', 1.1, .06, .2, .03), lambda P, N: mixc(fill(P, CREAM), '#3a2a55', (((P[:, 0] + P[:, 2]) * 5 % 1) < .5) * 1.), HF @ Mx((0, -.02, -.34)), tex=1.3)
    A('nest', tube('lever', [(0, 0, 0), (.05, 0, .55), (.22, 0, 1.0)], [.085, .075, .07], seg=7, ref=(0, 1, 0)), steel(s=5), H @ Mx((.72, -.1, .2), (0, 14, 0))); A('nest', shellegg(.21, 10, 5), eggp('#ff4b2e', '#a81f2a', '#ff9070', .42), H @ Mx((.72, -.1, .2), (0, 14, 0)) @ Mx((.22, 0, .93), (0, 14, 0)))
    A('nest', ring('lamp', [(.30, 0), (.30, .12), (.22, .14), (.24, .34), (.16, .52), (.05, .56)], 12), lambda P, N: mixc(mixc(fill(P, '#ffb81c'), '#fff2a0', ss(.18, .5, P[:, 2]) * .9), '#5a6290', (P[:, 2] < .13) * 1.), H @ Mx((-.28, .0, .62), (0, -5, 0)))
    NH = [(0, 0, 0), (.5, .1, -.9), (.2, .15, -2.0), (-.7, .1, -2.95), (-1.6, 0, -3.2), (-2.5, .1, -2.95)]; A('nest', tube('hose', NH, .10, seg=6, ref=(0, 1, 0), sub=3), stripes(NH, ('#3b3186', YOLK), .62, .22), PX @ Mx((.1, .1, 3.35)) , tex=.9)

# ================================================================= LIFT MAT: tractor-tyre rubber, chalk churn, the mirror somebody threw an egg at
def liftmat():
    node('liftmat'); Q = 'liftmat'; R = np.random.default_rng(8); n = 16
    def matp(P, N):
        x, y = P[:, 0], P[:, 1]; r = np.hypot(x, y); a = np.arctan2(y, x) / (2 * pi) % 1; c = rubber(3, .5)(P, N); c = mixc(c, '#5d5683', ss(.86, .95, np.abs(((r * 3.2) % 1 - .5) * 2)) * .30 * (r > 1.9))
        k = crack(a, 15, .15, 7); b = np.abs(r - 2.28 - k); wear = ss(.30, .52, fbm(P, 2.2, 5)); c = mixc(c, CREAM, (1 - ss(.11, .135, b)) * (.55 + .45 * wear))
        d = ss(.50, .75, fbm(P, 1.5, 12, 4)) * ss(2.2, .4, r); c = mixc(c, '#f3e6f0', d * .55)                                             # chalk dust where you stand
        for sx in (-1, 1):                                                                                                             # boot prints
            u, v = (x - sx * .66) * cos(.16 * sx) + y * sin(.16 * sx) * 1, y * cos(.16) - (x - sx * .66) * sin(.16 * sx); f1 = np.sqrt((u / .27) ** 2 + ((v + .17) / .42) ** 2); f2 = np.sqrt((u / .22) ** 2 + ((v - .50) / .22) ** 2); g_ = ((v * 5.5) % 1 < .62)
            c = mixc(c, '#fff6ea', np.maximum(1 - ss(.94, 1.02, f1), 1 - ss(.94, 1.02, f2)) * (.25 + .7 * g_) * (.6 + .4 * wear))
        return c
    A(Q, ring('disc', [(2.98, 0), (2.94, .22), (2.80, .27), (1.6, .25), (.6, .24)], 30), matp, tex=1.6, ao=.7)
    # rim: tread blocks cut from a tyre, each split by a deep V; every fourth is painted red. One clean colour each, the baked worn edge does the rest
    def lugp(side, top, low):
        def f(P, N): c = mixc(fill(P, side), low, ss(.20, .0, P[:, 2]) * .55); c = mixc(c, top, ss(.35, .8, N[:, 2])); return mixc(c, top, ss(.55, .85, fbm(P, 1.4, 9, 2)) * .30)
        return f
    block = lambda: prism('lug', [(0, -.45), (.11, -.35), (.50, -.35), (.665, .28), (.58, .42), (.13, .42), (0, .26), (-.13, .42), (-.58, .42), (-.665, .28), (-.50, -.35), (-.11, -.35)], [(.05, -.02), (0, .07), (0, .26), (.075, .365)])
    pl = lambda i: Rz(i * 360 / n + ((i * 3) % 5 - 2) * .5) @ Mx((0, 3.24 + .03 * ((i * 5) % 3 - 1), .012 * ((i * 7) % 3 - 1)))
    red = [10, 6, 14, 2]; blk = [8] + [i for i in range(n) if i not in red + [8]]; A(Q, block(), lugp('#5b547e', '#7a73a2', '#3f3862'), pl(blk[0]), [pl(i) for i in blk[1:]], tex=1.7, edge=1.5, ao=.40, lit=.35); A(Q, block(), lugp('#f0442c', '#ff6a48', '#b52a30'), pl(red[0]), [pl(i) for i in red[1:]], tex=1.7, edge=1.5, ao=.35, lit=.3)
    s2 = lambda i, k: pl(i) @ Mx((k * .315, .03, .355)); A(Q, stud(r=.20, h=.10), paint('#8f87b6', '#aea6d0', '#655d8c', chip=0), s2(blk[0], 1), [s2(blk[0], -1)] + [s2(i, k) for i in blk[1:] for k in (-1, 1)], tex=1.2, ao=.5); A(Q, stud(r=.20, h=.10), paint(CREAM, '#ffffff', '#f3d3a6', chip=0), s2(red[0], 1), [s2(red[0], -1)] + [s2(i, k) for i in red[1:] for k in (-1, 1)], tex=1.2, ao=.4)
    # --- mirror, leaning back, with one hit
    MR = Mx((.35, 3.55, .10), (-11, 3.2, -4)); W, H = 3.5, 5.1
    def glass(P, N):
        back = N[:, 1] > .5; x, z = P[:, 0], P[:, 2]; t = z / H + .5; c = mixc(mixc(fill(P, '#8fd0ff'), '#e9fbff', ss(.72, .42, t)), '#8fd36a', ss(.36, .30, t + .02 * np.sin(x * 3))); c = mixc(c, '#5fb348', ss(.26, .0, t) * .7)
        c = mixc(c, '#ffffff', ss(.0, .02, .5 - np.abs(((x * .62 + z * .62) % 2.3) - .55)) * .42); c = mixc(c, '#ffffff', ss(.0, .02, .10 - np.abs(((x * .62 + z * .62) % 2.3) - 1.28)) * .42)
        u, v = x - .42, z - .62; r = np.hypot(u, v); a = np.arctan2(v, u); cr = np.zeros(len(P))
        for i, (an, L) in enumerate([(.3, 1.35), (1.25, 1.5), (2.2, 1.9), (3.1, 2.0), (4.1, 2.4), (5.0, 2.3), (5.75, 1.2)]):
            lz = .10 * (np.abs(((r * 2.3 + i * .3) % 1) - .5) * 4 - 1) * np.minimum(1, r * 2); d = np.abs(((a - an + pi) % (2 * pi) - pi)) * r; d2 = np.abs((((a - an + pi) % (2 * pi) - pi)) * r - lz); cr = np.maximum(cr, (1 - ss(.018, .045, d2)) * (r < L))
        rr = np.abs(r - .95 - .12 * (np.abs(((a * 7 / (2 * pi)) % 1) - .5) * 4 - 1)); cr = np.maximum(cr, (1 - ss(.015, .035, rr)) * (np.sin(a * 2 + .5) > -.3)); c = mixc(c, '#2f5fa8', cr * .85); return np.where(back[:, None], wood(s=77, base='#b87a45', dark='#70402f', planks=.6, across=0)(P, N), c)
    A(Q, box('glass', W - .5, .16, H - .5, .03), glass, MR @ Mx((0, 0, H / 2)), tex=1.0, edge=.2, ao=.8)
    fr = lambda s: wood(s=s, base='#c78046', dark='#7c4532'); A(Q, box('fL', .46, .34, H + .35, .07, jit=.03, cuts=2, bow=.04), fr(1), MR @ Mx((-W / 2 + .10, -.06, H / 2), (0, 1.5, 0))); A(Q, box('fR', .48, .34, H - .05, .07, jit=.03, cuts=2, bow=-.05), fr(2), MR @ Mx((W / 2 - .10, -.05, H / 2 - .02), (0, -1.2, 0)))
    A(Q, box('fT', W + .75, .38, .50, .08, jit=.03, cuts=2, bow=.05), wood(s=3, ax=0, base='#c78046', dark='#7c4532'), MR @ Mx((.05, -.10, H - .06), (0, 2.6, 0))); A(Q, box('fB', W + .35, .40, .50, .08, jit=.03, cuts=1), wood(s=4, ax=0, base='#b8733f', dark='#70402f'), MR @ Mx((0, -.10, .30), (0, -1, 0)))
    for i, (x, z) in enumerate([(-W / 2 + .1, .3), (W / 2 - .1, .3), (-W / 2 + .12, H - .12), (W / 2 - .06, H - .0)]): A(Q, bolt('bo', .12, .08), steel(s=i, rust=.6), MR @ Mx((x, -.29, z), (90, 0, 0))) if i == 0 else ITEMS[-1].copies.append((Q, MR @ Mx((x, -.29, z), (90, 0, 0))))
    # the egg: white splat, yolk sliding down
    wh = V([(sin(t) * q * 1.1, cos(t) * q) for t in np.linspace(0, 2 * pi, 31)[:-1] for q in [.44 + .06 * sin(t * 5 + 1) + .035 * sin(t * 8) + .52 * max(0, cos((t - 3.35) * 5.2) * (abs(t - 3.35) < .30)) ** 1.0 + .30 * max(0, cos((t - 2.45) * 6) * (abs(t - 2.45) < .26))]])
    A(Q, trim(slab('white', [tuple(p) for p in wh], .14, .05, seg=1, hard=0), (0, 1, 0), .5), lambda P, N: mixc(fill(P, '#fffdf4'), '#d9e6ff', ss(.32, .55, np.hypot(P[:, 0], P[:, 2])) * .5), MR @ Mx((.42, -.10, H / 2 + .62)), tex=1.4, uv='smart'); A(Q, ring('yolk', [(.27, -.02), (.26, .09), (.17, .19), (.06, .225)], 14), lambda P, N: mixc(mixc(fill(P, '#ffc21f'), '#ff8a12', ss(.12, .27, np.hypot(P[:, 0], P[:, 1]))), '#fff6c0', 1 - ss(.05, .07, np.hypot(P[:, 0] + .08, P[:, 1] - .09))), MR @ Mx((.40, -.17, H / 2 + .50), (90, 0, 0)), tex=1.5)
    # sticking plaster over a corner crack
    A(Q, box('plaster', 1.05, .05, .30, .05, seg=1), lambda P, N: mixc(mixc(fill(P, '#ffd0a0'), '#f0a878', (np.abs(P[:, 0]) < .2) * 1.), '#e08a5c', (np.hypot((P[:, 0] * 9 % 1) - .5, (P[:, 2] * 9 % 1) - .5) < .17) * (np.abs(P[:, 0]) > .22) * .6), MR @ Mx((-.80, -.11, 1.35), (0, 32, 0)), tex=1.4)
    # strut and towel
    A(Q, box('strut2', .34, .3, 4.0, .06, jit=.03, cuts=1), wood(s=19), aim((-1.0, 5.8, 0), (-.2, 4.60, 3.9))); A(Q, box('strut', .34, .3, 4.0, .06, jit=.03, cuts=1), wood(s=9), aim((1.1, 5.9, 0), (.5, 4.60, 3.9)))
    tw = [(0, -.30, -1.65), (.02, -.31, -1.1), (0, -.31, -.4), (0, -.27, .22), (0, 0, .36), (0, .27, .2), (-.03, .30, -.5), (0, .32, -.95)]
    def tow(P, N): z = P[:, 2]; w_ = np.abs(z + 1.32) < .10; w2 = np.abs(z + 1.02) < .05; c = mixc(fill(P, '#fff3df'), '#e7cfe0', ss(.55, .85, noise(P, V([9., 9., 1.2]), 3)) * .5); return mixc(c, SCARF, np.maximum(w_, w2) * (P[:, 1] < 0) * 1.)
    A(Q, loft('towel', [(*p, .52 + .04 * sin(i * 1.9), .075, 4) for i, p in enumerate(tw)], seg=8, sub=2, cap=(.2, .2), capn=1, ref=(0, 1, .01)), tow, MR @ Mx((-1.05, -.10, H - .02), (0, 2.6, 0)), tex=1.1)
    # --- chalk churn
    CH = Mx((-3.05, 2.35, 0), (0, -3, 24), 1.12)
    def chp(P, N):
        c = steel(s=12, rust=.3)(P, N); z = P[:, 2]; a = np.arctan2(P[:, 1], P[:, 0]); c = mixc(c, TEAL, (np.abs(z - .82) < .17) * 1.); c = mixc(c, CREAM, (np.abs(z - .82 - .10 * (np.abs(((a / (2 * pi) * 11) % 1) - .5) * 4 - 1) * .8) < .045) * 1.); c = mixc(c, '#5d6c9e', (np.abs(np.abs(z - .82) - .185) < .014) * .8)
        d = ss(1.35, 2.1, z + .35 * fbm(P, 3, 4) + .12); c = mixc(c, '#fffaf4', d * .95); u, v = (a + 1.75) * .62, z - 1.30; h = np.sqrt((u / .15) ** 2 + (v / .16) ** 2) < 1
        for i in range(4): h |= np.sqrt(((u - (-.13 + i * .088)) / .040) ** 2 + ((v - .22 - .03 * (i in (1, 2))) / .13) ** 2) < 1
        h |= np.sqrt(((u + .20) * .8 + v * .5) ** 2 / .0025 + ((v - .03) * .8 - (u + .2) * .5) ** 2 / .012) < 1; return mixc(c, '#fffaf4', h * .0)
    A(Q, ring('churn', [(.60, 0), (.68, .10), (.67, .5), (.70, .55), (.70, .61), (.66, .65), (.64, 1.15), (.56, 1.42), (.40, 1.62), (.385, 1.92), (.50, 1.98), (.50, 2.07), (.40, 2.08), (.38, 1.98)], 16, close=False), chp, CH, tex=1.25)
    A(Q, ring('chalk', [(.40, 1.95), (.34, 2.12), (.20, 2.26), (.06, 2.32)], 10, .10, 3, close=False), lambda P, N: mixc(fill(P, '#fffaf4'), '#e3d3ea', ss(.4, .8, noise(P, 7, 2)) * .6), CH); hd = tube('hand', [(0, 0, -.27), (.24, 0, -.22), (.30, 0, .05), (.20, 0, .27), (-.03, 0, .30)], .075, seg=6, ref=(0, 1, 0))
    A(Q, hd, steel(s=14), CH @ Mx((.50, 0, 1.52), (0, -12, 0)), [CH @ Rz(180) @ Mx((.50, 0, 1.52), (0, -12, 0))])
    A(Q, ring('lid', [(.52, 0), (.56, .06), (.52, .14), (.30, .22), (.16, .24), (.16, .36), (.10, .42)], 16), lambda P, N: (lambda r_: mixc(mixc(paint(SCARF, '#ff8b66', '#c22a2c', '#cfd8ea', 9, .12, 2)(P, N), CREAM, (np.abs(r_ - .40) < .045) * 1.), '#c3d2e8', ((r_ > .505) | (P[:, 2] > .24)) * 1.))(np.hypot(P[:, 0], P[:, 1])), Mx((-2.12, 2.05, .78), (66, 0, -16), 1.05), tex=1.4, ao=.5)
    A(Q, ring('spill', [(.52, .0), (.46, .10), (.26, .26), (.06, .33)], 12, .26, 5, close='top'), lambda P, N: mixc(fill(P, '#fffaf4'), '#d9c9e4', ss(.4, .8, noise(P, 5, 3)) * .6), Mx((-3.98, 1.78, .0), (0, 0, 30)), [Mx((-4.45, 2.2, -.02), (0, 0, 120), .62), Mx((-2.75, 1.42, .20), (0, 0, 80), .8)], ao=.5)
    # --- corn-power sack
    SK = Mx((2.95, 2.75, 0), (0, 4, -20))
    def sack(P, N):
        weave = .5 + .5 * np.sin(P[:, 0] * 60) * np.sin(P[:, 2] * 60); c = mixc(mixc(fill(P, '#e3b36b'), '#b9803f', ss(.5, .85, fbm(P, 2.2, 4)) * .6), '#f6d59a', weave * .18); c = mixc(c, '#a86f36', (1 - ss(.0, .10, np.abs(P[:, 2] - 1.70))) * .5)
        return c
    sk = loft('sack', [(0, 0, .10, .70, .42, 3), (.0, -.04, .45, .80, .52, 2.8), (.02, -.02, .95, .72, .46, 2.8), (.05, .02, 1.40, .60, .36, 2.6), (.10, .03, 1.66, .26, .20, 2.2), (.12, .03, 1.82, .34, .26, 2.2), (.14, .04, 2.0, .44, .22, 2.4)], seg=16, sub=1, cap=(.4, .1), capn=1)
    # the brand: a big sewn-on cloth label that follows the sack, on its own patch of atlas. One bold egg flexing both arms
    from mathutils.bvhtree import BVHTree
    bv = BVHTree.FromPolygons([v.co.copy() for v in sk.data.vertices], [f.vertices[:] for f in sk.data.polygons]); LX, LZ, LC = .54, .51, .84; gx, gz = np.linspace(-LX, LX, 8), np.linspace(-LZ, LZ, 6); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); gv = {}
    for i, x in enumerate(gx):
        for j, z in enumerate(gz):
            xx, zz = x * (1 + .05 * z) + .05 * z, z + .05 * x + (.02 * (i % 2) if j in (0, 5) else 0) + LC; h = bv.ray_cast(Vector((xx, -3, zz)), Vector((0, 1, 0)))[0]; gv[i, j] = bm.verts.new((xx, h.y - (.05 if 0 < i < 7 and 0 < j < 5 else .012), zz))
    for i in range(7):
        for j in range(5):
            f = bm.faces.new([gv[i, j], gv[i + 1, j], gv[i + 1, j + 1], gv[i, j + 1]])
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (gx[a], gz[b])
    lb = mesh('label', bm)
    if lb.data.polygons[17].normal.y > 0: lb.data.flip_normals()
    def label(P, N):
        z0 = P[:, 2] - LC; x = P[:, 0] - .05 * z0; z = z0 - .05 * P[:, 0]; seg_ = lambda u, a, b, w: np.hypot(u - a[0] - (h := np.clip(((u - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / max((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2, 1e-9), 0, 1)) * (b[0] - a[0]), z - a[1] - h * (b[1] - a[1])) - w
        c = mixc(fill(P, '#f0442c'), '#ff6a48', ss(.45, .75, fbm(P, 2.2, 3, 2)) * .5); ed = np.maximum(np.abs(x) / LX, np.abs(z) / LZ); c = mixc(c, CREAM, ss(.865, .885, ed)); u = np.abs(x)
        d = np.minimum((eggd(x, z + .04, .335) - 1) * .27, seg_(u, (.20, -.09), (.40, -.10), .062)); d = np.minimum(d, seg_(u, (.31, -.03), (.33, -.03), .085)); d = np.minimum(d, seg_(u, (.415, -.08), (.385, .17), .058)); d = np.minimum(d, seg_(u, (.385, .235), (.375, .24), .088))
        c = mixc(c, '#2a1a40', 1 - ss(.040, .055, d)); c = mixc(c, '#fffaf0', 1 - ss(-.012, .003, d)); c = mixc(c, '#f3cfa4', (1 - ss(-.012, .003, d)) * ss(-.12, -.36, z) * .8)
        c = mixc(c, '#2a1a40', 1 - ss(.0, .012, np.hypot((u - .095), (z - .02) * .8) - .042)); return mixc(c, '#2a1a40', 1 - ss(.0, .012, seg_(u, (.045, .095), (.165, .150), .023)))
    A(Q, lb, label, SK, tex=2.7, ao=.35, lit=.3, edge=.3); A(Q, sk, sack, SK, tex=.95)
    A(Q, lash('tie', .27, .17, 2, .06, 10, 2., .82), lashp(.17, 2, SCARF, '#8f1f2a', 7), SK @ Mx((.10, .03, 1.70)), tex=.9)
    A(Q, bale('hb', 1.75, 1.0, .9, 2), balep(1.75), Mx((-3.5, 3.95, .45), (0, 0, 14)), tex=.8)

# ================================================================= GATE: crooked barn-door arch, opening 6 x 7
def gate():
    node('gate'); Q = 'gate'; R = np.random.default_rng(5); hL, hR = Vector((-3.05, -.45, .35)), Vector((3.05, -.45, .35)); node('gate__doorL', hL); node('gate__doorR', hR)
    A(Q, box('pL', 1.10, 1.05, 8.3, .13, taper=.12, jit=.05, cuts=3, bow=.14, seg=2), wood(s=1, base='#b98350', dark='#7a4a34'), Mx((-3.62, 0, 4.1), (0, -2.0, 6))); A(Q, box('pR', 1.16, 1.05, 9.1, .13, taper=.13, jit=.05, cuts=3, bow=-.16, seg=2), wood(s=7, base='#b27a49', dark='#734432'), Mx((3.66, .02, 4.5), (0, 2.6, -5)))
    for i, x in enumerate((-3.7, 3.7)): A(Q, ring('boot', [(.98, 0), (.94, .55), (.80, .72), (.6, .74)], 12, .06, i), lambda P, N: mixc(mixc(fill(P, '#b9b1cf'), '#8279a8', ss(.45, .7, fbm(P, 2.4, 3))), '#e6def2', ss(.55, .8, fbm(P, 3, 8)) * .6), Mx((x, 0, 0))) if i == 0 else ITEMS[-1].copies.append((Q, Mx((x, 0, 0), (0, 0, 70), (1.05, 1, 1.1))))
    # header: barn gable, cream crack edge
    HD = Mx((0, 0, 0), (0, 1.8, 0)); 
    gable = [(-4.35, 7.55), (-4.5, 8.62), (-2.62, 10.28), (0, 11.18), (2.62, 10.28), (4.5, 8.60), (4.35, 7.55)]
    def bp(P, N): c = wood(s=11, ax=2, base='#cf4637', dark='#8a2a30', planks=.86, across=0)(P, N); c = mixc(c, '#e8694c', ss(.5, .8, fbm(P, V([2., 2., .5]), 4)) * .4); return mixc(c, '#7d2232', ss(9.0, 7.5, P[:, 2]) * .35)
    A(Q, slab('gable', gable, .62, .09), bp, HD, tex=1.05, uv='smart')
    z0 = [(-4.6 + 9.2 * (i + (.28 * sin(i * 3.7) if 0 < i < 16 else 0)) / 16, 7.42 + ((-.36 if i % 2 else .22) * (1 + .55 * sin(i * 2.3 + 1)))) for i in range(17)]
    A(Q, slab('trim', z0 + [(4.62, 8.12), (-4.62, 8.12)], .86, .07), paint(CREAM, '#ffffff', '#e6b98a', WOOD_D, 3, .14), HD @ Mx((0, -.02, 0)), tex=1.1, uv='smart')
    # two-pitch roof boards, overlapping, ends stick out unevenly
    rf = [((-5.05, 8.25), (-2.55, 10.42)), ((-2.85, 10.28), (.12, 11.32)), ((5.0, 8.15), (2.5, 10.45)), ((2.8, 10.30), (-.15, 11.26))]
    for i, (a, b) in enumerate(rf): A(Q, box('roof', 1.55, .34, math.dist(a, b), .07, jit=.03, cuts=1), wood(s=20 + i, base='#6a62c4', dark='#3b3186', worn=.12, planks=.52, across=0), HD @ aim((a[0], 0, a[1]), (b[0], 0, b[1]), (0, 0, 1)) , tex=.9)
    # paw plaque: four egg toes and a pad
    pq = HD @ Mx((0, -.42, 9.35), (0, -3, 0)); A(Q, slab('disc', [(x * 1.28, z * 1.14) for x, z in eggpts(1.08, 22, .92)], .26, .08), lambda P, N: paint(YOLK, '#ffe06a', '#e8871a', WOOD_D, 5, .12)(P, N), pq, tex=1.4, uv='smart')
    paw = paint(CREAM, '#ffffff', '#f0c79a', s=2, chip=0); A(Q, slab('pad', [(sin(t) * .47 * (1 + .12 * cos(3 * t)), -.24 + cos(t) * .36 * (1 + .10 * cos(3 * t))) for t in np.linspace(0, 2 * pi, 17)[:-1]], .20, .07, hard=0), paw, pq @ Mx((0, -.17, -.05)), tex=1.4, uv='smart')
    toe = [(-.55, .12, 30), (-.20, .48, 10), (.20, .48, -10), (.55, .12, -30)]; tm = [pq @ Mx((x, -.17, z), (0, -r * -1, 0)) for x, z, r in toe]; A(Q, trim(slab('toe', eggpts(.235, 10), .20, .06, hard=0), (0, 1, 0), .5), paw, tm[0], tm[1:], tex=1.4, uv='smart')
    # diagonal braces, bell with rope, lantern
    A(Q, box('brL', .42, .42, 2.3, .07, jit=.02), wood(s=30), aim((-3.45, -.05, 6.0), (-2.05, -.05, 7.6))); A(Q, box('brR', .42, .42, 2.2, .07, jit=.02), wood(s=31), aim((3.45, -.05, 6.1), (2.15, -.05, 7.6)))
    BL = Mx((2.05, -.62, 6.72), (0, 9, 0)); A(Q, ring('bell', [(.40, 0), (.42, .06), (.32, .22), (.27, .46), (.17, .60), (.07, .64)], 14), paint('#ffbf2e', '#fff0a0', '#c9741a', s=4, chip=0), BL, tex=1.2); A(Q, shellegg(.11, 8, 4), RED_D, BL @ Mx((.03, 0, -.14))); A(Q, tube('brope', [(0, 0, 0), (.03, 0, .5)], .055, seg=5, ref=(0, 1, 0)), ropep(), BL @ Mx((0, 0, .6)))
    # rope lashing on the left post, nailed patch on the right
    LM = Mx((-3.66, 0, 6.86), (0, -3, 6)); A(Q, lash('lash', .565, .66, 3, .11, 16, 5.), lashp(.66, 3, twist=14), LM, tex=1.1); A(Q, tube('tail', [(.42, -.60, -.10), (.50, -.74, -.38), (.40, -.70, -.78)], [.085, .08, .10], seg=6, ref=(0, 1, 0)), ropep(f=14), LM, tex=.9); A(Q, box('patch', .95, .16, .72, .05, jit=.03), paint(TEAL, '#5fe3cf', '#0f7f86', WOOD, 5, .2), Mx((3.66, -.58, 2.2), (0, 9, -5)))
    for sx in (-1, 1): A(Q, bolt('b', .07, .06), steel(rust=.6), Mx((3.66 + sx * .36, -.68, 2.2 - sx * .05), (90, 0, 0))) if sx < 0 else ITEMS[-1].copies.append((Q, Mx((3.66 + sx * .36, -.70, 2.2 + sx * .05), (90, 0, 0))))
    # doors: Z frame, cream trim, one with a pet flap
    def door(nd, h, ang, s, flap, fy=-1):
        W, H = 2.75, 5.7; D = Matrix.Translation(h) @ Rz(ang); C = D @ Mx((W / 2 + .08, 0, H / 2 + (.10 if flap else 0)), (0, 0 if flap else 2.6, 0))
        A(nd, box('leaf', W, .30, H, .07, jit=.03), wood(s=40 + s, base='#cc4436', dark='#86283a', planks=.69, across=0), C, tex=.95); C0 = C; C = C if fy < 0 else C @ Rz(180); cr = paint(CREAM, '#ffffff', '#e3b587', WOOD_D, 44 + s, .17)
        for y in (-.20,):
            for i, z in enumerate((-H / 2 + .28, .1 if flap else .0, H / 2 - .28)): A(nd, box('rail', W + .02, .16, .46, .05, jit=.02), cr, C @ Mx((0, y, z), (0, R.uniform(-1, 1), 0)))
            for x in (-W / 2 + .2, W / 2 - .2): A(nd, box('stile', .42, .15, H - .1, .05, jit=.02), cr, C @ Mx((x, y + .012, 0)))
            A(nd, box('diag', .40, .13, 3.0, .04, jit=.02), cr, C @ Mx((0, y + .02, H / 4 + .0), (0, 42 * (1 if flap else -1), 0))); 
            if not flap: A(nd, box('diag2', .40, .13, 3.0, .04, jit=.02), cr, C @ Mx((0, y + .02, -H / 4), (0, 42, 0)))
        if flap:
            fl = [(-.62, -.72), (.62, -.72), (.62, .25), (.44, .60), (0, .76), (-.44, .60), (-.62, .25)]
            A(nd, slab('hole', [(x * 1.22, z * 1.2) for x, z in fl], .16, .05), cr, C @ Mx((0, -.17, -1.45)), uv='smart'); A(nd, slab('flap', fl, .12, .04), paint(TEAL, '#63e6d2', '#0e7c86', '#cfd8ea', 8, .2, 1.5), C @ Mx((.03, -.27, -1.45), (-7, 4, 0)), uv='smart', tex=1.2)
            fp = C @ Mx((.03, -.36, -1.50), (-7, 4, 0)); A(nd, trim(slab('fpad', [(sin(t) * .23, -.10 + cos(t) * .18) for t in np.linspace(0, 2 * pi, 11)[:-1]], .07, .02, hard=0), (0, 1, 0), .5), CREAM, fp, uv='smart'); q = [fp @ Mx((x * .48, 0, z * .48), (0, r, 0)) for x, z, r in toe]; A(nd, trim(slab('ftoe', eggpts(.115, 8), .07, .02, hard=0), (0, 1, 0), .5), CREAM, q[0], q[1:], uv='smart')
        else:
            pc = C @ Mx((-.02, -.24, 1.52), (90, 0, 0)); A(nd, ring('pframe', [(.74, -.08), (.74, .10), (.62, .16), (.50, .13), (.48, .02), (.05, .03)], 18), lambda P, N: (lambda r_: mixc(mixc(paint(TEAL, '#63e6d2', '#0e7c86', '#cfd8ea', 9, .14)(P, N), '#ffe08a', ss(.49, .47, r_)), '#fff6d0', ss(.03, .0, np.abs(((P[:, 0] + P[:, 1]) % .5) - .2) - .06) * (r_ < .47) * .8))(np.hypot(P[:, 0], P[:, 1])), pc, tex=1.2)
            wc = C @ Mx((.0, -.38, -1.35), (90, 0, 0)); A(nd, tube('wheel', [(cos(t) * .56, sin(t) * .56, .05) for t in np.linspace(0, 2 * pi, 13)], .10, seg=6, cap=(0, 0)), paint(YOLK, '#ffe06a', '#e07a1a', chip=0), wc); sp_ = lambda a: wc @ Rz(a) @ Mx((0, 0, .04)); A(nd, box('spoke', 1.05, .13, .10, .02), paint(YOLK, '#ffe06a', '#e07a1a', chip=0), sp_(20), [sp_(80), sp_(140)]); A(nd, ring('hub', [(.19, -.18), (.17, .12), (.08, .16)], 8), steel(rust=.5), wc)
        st_ = lambda z: C @ Mx(((-W / 2 + .50) * -fy, -.31, z), (0, 0 if fy < 0 else 180, 0)); K = C0 if fy > 0 else C @ Rz(180)
        for i, z in enumerate((-H / 2 + .5, H / 2 - .5)): A(nd, box('batten', W - .2, .14, .40, .04, jit=.02), cr, K @ Mx((0, -.20, z)), tex=.7)
        A(nd, box('hinge', 1.15, .10, .24, .04, taper=.45), steel('#7d88b4', 3, .5), st_(H / 2 - .3), [st_(-H / 2 + .3)]); kn = lambda z: C @ Mx(((-W / 2 - .06) * -fy, -.27, z)); A(nd, ring('knuckle', [(.13, -.27), (.17, -.22), (.17, .22), (.13, .27)], 8, close=False), steel('#7d88b4', 3, .5), kn(H / 2 - .3), [kn(-H / 2 + .3)]); bb = lambda z, x: C @ Mx(((-W / 2 + x) * -fy, -.35, z), (90, 0, 0)); A(nd, bolt('hb', .065, .05), steel('#c3d2e8', 3, .3), bb(H / 2 - .3, .28), [bb(-H / 2 + .3, .28), bb(H / 2 - .3, .62), bb(-H / 2 + .3, .62)])
    # the space job: a mixing-bowl dish listening on the roof, and an airlock wheel + porthole on the right door
    DS = HD @ Mx((-3.15, -.15, 9.95), (0, -24, 0)); A(Q, tube('dpole', [(0, 0, 0), (0, 0, .55), (.05, -.05, .95)], [.17, .14, .13], seg=7, ref=(0, 1, 0)), steel(s=3), DS); DD = DS @ Mx((.05, -.1, 1.15), (62, 0, -20))
    A(Q, ring('dish', [(.18, -.22), (.62, -.05), (.95, .30), (1.02, .30), (.90, .20), (.55, .02), (.12, -.06)], 18, .02), paint(CREAM, '#ffffff', '#cfd8ea', '#8a97bd', 6, .12), DD, tex=1.1); A(Q, tube('feed', [(0, 0, -.1), (0, 0, .62)], .055, seg=5, ref=(0, 1, 0)), steel(), DD); A(Q, shellegg(.17, 8, 4), eggp(SCARF, '#a81f2a', '#ff9070', .34), DD @ Mx((0, 0, .5)))
    n0 = len(ITEMS)
    door('gate__doorL', hL, -142, 0, True, 1); door('gate__doorR', hR, -40, 1, False)
    for p in ITEMS[n0:]: p.ao, p.lit = .55, .4

# ================================================================= BASKET of spare eggs
def eggs_basket():
    node('eggs_basket'); Q = 'eggs_basket'; R = np.random.default_rng(2)
    def weave(P, N):
        a = np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) * 22; v = P[:, 2] * 7.5; k = np.floor(v); s = (np.floor(a) + k) % 2; fa, fv = a % 1, v % 1; c = mixc(fill(P, '#dca055'), '#f6cb83', ss(.0, .5, np.sin(fa * pi)) * ss(0, .6, np.sin(fv * pi)) * (s > .5)); c = mixc(c, '#a8683a', (s < .5) * .45); c = mixc(c, '#6d3d2c', np.maximum(ss(.80, 1., np.abs(fv - .5) * 2), ss(.84, 1., np.abs(fa - .5) * 2) * (s > .5)) * .8); return mixc(c, '#8f5530', ss(.35, .0, P[:, 2]) * .35)
    A(Q, ring('bask', [(.82, 0), (.92, .10), (1.08, .45), (1.16, .85), (1.17, 1.05), (1.02, 1.04), (.95, .85)], 22, .025, close=False), weave, tex=1.3)
    br = lambda P, N: (lambda u: mixc(mixc(fill(P, '#e8b468'), '#fbdb9c', ss(.4, .0, u)), '#8a5130', ss(.6, .95, u) * .85))(np.abs(((np.arctan2(P[:, 1], P[:, 0]) * 3.6 + (np.hypot(P[:, 0], P[:, 1]) - 1.12) * 3 + P[:, 2] * 2.6) % 1) - .5) * 2)
    A(Q, tube('rim', [(cos(t) * 1.13, sin(t) * 1.13, 1.08 + .025 * sin(3 * t)) for t in np.linspace(0, 2 * pi, 19)], .135, seg=6, cap=(0, 0)), br, tex=1.2); A(Q, tube('foot', [(cos(t) * .88, sin(t) * .88, .09) for t in np.linspace(0, 2 * pi, 17)], .10, seg=5, cap=(0, 0)), br)
    A(Q, tube('handle', [(sin(t) * 1.13, .06 * sin(3 * t), 1.05 + cos(t) * 1.30) for t in np.linspace(-pi * .5, pi * .5, 19)], .12, seg=7, ref=(0, 1, 0), sub=1), lambda P, N: (lambda u: mixc(mixc(fill(P, '#dca055'), '#fbdb9c', ss(.4, .0, u)), '#8a5130', ss(.6, .95, u) * .85))(np.abs(((np.arctan2(P[:, 0], P[:, 2] - 1.0) * 5.4 + P[:, 1] * 3) % 1) - .5) * 2), Mx((0, 0, 0), (0, 0, 14)), tex=1.1)
    A(Q, lash('grip', .13, .62, 5, .055, 11), lashp(.62, 5, SCARF, '#8f1f2a', 5), Mx((0, 0, 0), (0, 0, 14)) @ Mx((0, 0, 2.335), (0, 90, 0)), tex=1.1)
    A(Q, ring('strawb', [(1.0, .82), (.8, 1.02), (.3, 1.10)], 12, .05, close='top'), lambda P, N: strands(P, P[:, 0], (P[:, 1] * .5) % 1, 2, 13, .5) * .92, tex=.6)
    E = [(-.48, -.34, .74, 12, -14, 0), (.46, -.36, .76, 14, 13, 1), (.02, .12, .98, -4, 3, 0), (-.50, .42, .74, -16, -14, 1), (.54, .36, .76, -10, 18, 2), (-.02, -.62, .66, 13, -3, 2)]
    col = [eggp(CREAM, '#f4c196', '#ffffff', .98), eggp('#e9b58a', '#c07a50', '#ffdcb8', .98, '#8a4a34', 3, .9), eggp('#bfe6e6', '#86bccb', '#eefffb', .98, '#4f8a9c', 5, .7)]
    for k in range(3): q = [Mx((x, y, z), (rx, ry, x * 90)) for x, y, z, rx, ry, c in E if c == k]; A(Q, shellegg(.49, 16, 11, 4), col[k], q[0], q[1:], tex=1.2, ao=.5, lit=.4)
    # one of them is being looked after: plaster + tiny goggles
    G = Mx((.02, .12, .98), (-4, 3, 1.8)) @ Mx((0, -.36, .52), (80, 0, 0)); gl = [G @ Mx((sx * .155, 0, .0), (0, sx * 14, 0)) for sx in (-1, 1)]; A(Q, ring('gog', [(.15, -.04), (.15, .07), (.115, .075), (.11, .04), (.03, .045)], 10), lambda P, N: mixc(mixc(fill(P, '#c58a35'), '#ffd98a', ss(.02, .07, P[:, 2])), '#6fd8f0', (np.hypot(P[:, 0], P[:, 1]) < .112) * 1.), gl[0], [gl[1]], tex=1.6)
    A(Q, tube('strap', [(cos(t) * .385, sin(t) * .385, 0) for t in np.linspace(0, 2 * pi, 15)], .035, seg=4, cap=(0, 0)), '#7a4a34', Mx((.02, .12, .98), (-4, 3, 0)) @ Mx((0, 0, .53)))
    ps = [Rz(a) @ Mx((.92, 0, 1.08), (R.uniform(-40, 40), R.uniform(35, 88), 0), R.uniform(.55, .85)) for a in (8, 22, 118, 208, 222, 325)]; A(Q, straw(.95, .06, .3), strawp, ps[0], ps[1:], ao=.15, lit=.25)

# ================================================================= EGG: the hero of the game. 2.0 tall, standing on y = 0, centre of mass at y = .94
def egg():
    node('egg'); o = shellegg(1.0, 32, 21); me = o.data
    def p(P, N):
        t = P[:, 2] / 2; c = fill(P, '#fff0d2'); c = mixc(c, '#ffdfb0', ss(.62, .0, t) * .75); c = mixc(c, '#ffc79c', ss(.30, .0, t) * .5); c = mixc(c, '#fff8e6', ss(.45, .95, t) * .8); c = mixc(c, '#ffe2b8', ss(.5, .8, fbm(P, 1.5, 4, 3)) * .35); c = mixc(c, '#ffffff', ss(.55, .8, fbm(P, 2.3, 9, 2)) * ss(.3, .7, t) * .4)
        n = noise(P, 11, 5) * .8 + noise(P, 23, 6) * .2; m = ss(.80, .825, n + (.42 - t) * .10); c = mixc(c, '#e6b184', m * .62); n = noise(P, 21, 15); return mixc(c, '#ecc096', ss(.88, .91, n + (.45 - t) * .06) * .6)
    A('egg', o, p, tex=2.2, ao=.3, lit=.35)
    # second UV set: a clean 0..1 world map for the trail paint jobs (u round the egg, seam at the back; v bottom -> top)
    ul = me.uv_layers.new(name='UV1'); a0 = me.uv_layers['UVMap'].data; us = V([l.uv[:] for l in a0]); W = us[:, 0].max()
    for f in me.polygons:
        for li in f.loop_indices: v = me.vertices[me.loops[li].vertex_index].co; ul.data[li].uv = (us[li, 0] / W, math.acos(max(-1, min(1, 1 - v.z))) / pi)
    me.uv_layers.active_index = 0; me.uv_layers['UVMap'].active_render = True

# ================================================================= SILO-ROCKET: the landmark. From the front it is a giant hen: port 11 and 12 are the eyes, the grain chute is the beak
def ladder(nd, L, w, M_, s=0, gap=.62, col=('#e8503a', CREAM), rail=.22, rung=.085):
    trim_ = lambda o: trim(trim(o, (0, 0, 1), .9), (0, 0, -1), .9); rl = lambda sx, k: M_ @ Mx((sx * w / 2, 0, L / 2 + k * .12), (0, sx * .8, 0)); A(nd, box('rail', rail, rail * .85, L, .05, jit=.02, cuts=int(rail > .305), bow=.04), wood(s=s), rl(-1, 0)); A(nd, box('rail2', rail, rail * .85, L + .3, .05, jit=.02, cuts=int(rail > .305), bow=-.04), wood(s=s + 1), rl(1, 1))
    n = int((L - .3) / gap); rg = lambda i: M_ @ Mx((0, -.02, .38 + i * gap), (0, 90 + 3 * sin(i * 2.7 + s), 0)); R1 = trim_(loft('rung', [(0, 0, -w / 2 - .06, rung, rung, 2), (0, 0, w / 2 + .06, rung, rung, 2)], seg=6, sub=1, cap=(0, 0))); R2 = link(R1.data.copy(), 'r')
    for k in (0, 1): q = [rg(i) for i in range(n) if i % 2 == k]; A(nd, (R1, R2)[k], paint(col[k], None, None, WOOD_D, s + k, .22, 2), q[0], q[1:], tex=.8, ao=.35, lit=.4)
def silo():
    node('silo'); Q = 'silo'; R = np.random.default_rng(12)
    KZ = [2.9, 3.2, 4.8, 7.4, 10.4, 13.6]; KR = [2.75, 3.15, 3.48, 3.62, 3.52, 3.28]; Rb = lambda z: float(np.interp(z, KZ, KR)); SZ = [13.15, 14.3, 15.6, 17.1, 18.5, 19.7, 20.65]; SR = [3.66, 3.72, 3.62, 3.30, 2.72, 1.92, .85]; Rs = lambda z: float(np.interp(z, SZ, SR))
    on = lambda th, z, rad, tilt=0, tw=0: Matrix.Translation((sin(D2(th)) * rad, -cos(D2(th)) * rad, z)) @ Rz(th) @ Mx((0, 0, 0), (90 - tilt, 0, 0)) @ Rz(tw)          # local z points out of the wall, local y up
    PT = [(23.5 * (1 if i % 2 else -1), 4.42 + i * .87) for i in range(10)]; EY = [(-23.5, 16.35), (23.5, 16.35)]
    def body(P, N):
        x, y, z = P.T; a = np.arctan2(x, -y); r = Rb(8); c = paint('#e04a34', '#ff7a52', '#b03040', '#d8c6d2', 3, .11, .55)(P, N); u = a * 3.5
        pn = np.abs(((a / (2 * pi) * 12) % 1) - .5); c = mixc(c, '#7a2036', ss(.488, .495, pn) * .75); c = mixc(c, '#ff9a78', ss(.470, .478, pn) * (1 - ss(.480, .486, pn)) * .5)
        rz = np.abs(((z / 1.81) % 1) - .5); c = mixc(c, '#7a2036', ss(.488, .494, rz) * .65); rv = np.hypot((a / (2 * pi) * 72 % 1 - .5) * .305, (np.abs(((z / 1.81) % 1) - .5) - .445) * 1.81); c = mixc(c, '#ffc0a0', (1 - ss(.04, .065, rv)) * .75)
        th = np.interp(z, [p[1] for p in PT], [D2(p[0]) for p in PT]); d = np.abs(a - th) * 3.5 * .62; c = mixc(c, '#7a2036', (1 - ss(.20, .27, d)) * (z > 4.4) * (z < 12.2) * .6); c = mixc(c, CREAM, (1 - ss(.13, .17, d)) * (z > 4.45) * (z < 12.2))
        c = mixc(c, '#5a2140', ss(4.2, 2.8, z + .5 * fbm(P, 1.2, 8)) * .6); return c
    A(Q, ring('body', list(zip(KR, KZ)), 30, close=False), body, tex=.95); A(Q, ring('skirt', [(1.2, 2.75), (2.75, 2.8), (2.95, 2.95), (2.86, 3.3)], 24, close=False), steel('#8a97bd', 2, .4), tex=.5)
    for i, z in enumerate((3.35, 8.13, 11.75)): A(Q, ring('hoop', [(Rb(z) - .05, z - .20), (Rb(z) + .13, z - .13), (Rb(z) + .13, z + .13), (Rb(z) - .05, z + .20)], 24, close=False), steel('#c3d2e8', i, .45, ax=2), tex=.8)
    # --- the cracked-egg nose
    def shell(P, N):
        x, y, z = P.T; a = np.arctan2(x, -y); c = mixc(mixc(fill(P, '#fff0d2'), '#ffeccb', ss(15.5, 12.8, z) * .5), '#fffaf0', ss(16, 20, z) * .8); c = mixc(c, '#f0c79c', ss(.55, .85, fbm(P, .7, 2)) * .35); n = noise(P, 2.6, 5) * .7 + noise(P, 6, 6) * .3; c = mixc(c, '#eabd90', ss(.77, .80, n) * .6)
        for th, z1, L, k in ((-.67, 12.8, 3.3, 1), (1.32, 12.9, 2.4, 2), (2.65, 12.8, 3.6, 3), (-2.05, 12.8, 2.6, 4)):
            t = (z - z1) / L; d = np.abs((a - th) * 3.5 - .30 * (np.abs(((z * .95 + k * .37) % 1) - .5) * 4 - 1)); c = mixc(c, '#8a5a50', (1 - ss(.045, .10, d)) * (t > 0) * (t < 1) * .9 * np.clip((1.05 - t) * 4, 0, 1))
        return mixc(c, '#ffffff', (N[:, 2] < -.5) * .3)
    A(Q, ring('shell', [(3.30, 13.45), (3.42, 13.17)] + list(zip(SR, SZ)), 36, zz=[(1, 9, .60, 3), (2, 9, .60, 3)], close='top'), shell, Rz(-20), tex=1.05, ao=.35, lit=.25)
    # --- twelve portholes: dark panes belong to the silo; silo__port1..12 are the lit ones with a hen in each
    def dark(P, N): r_ = np.hypot(P[:, 0], P[:, 1]); c = paint('#ffc23a', '#fff0a0', '#d9822a', '#8a5a33', 4, .12, 1.4)(P, N); c = mixc(c, '#2a2168', 1 - ss(.60, .62, r_)); c = mixc(c, '#5048a6', (1 - ss(.57, .60, r_)) * ss(-.1, .5, P[:, 1]) * .8); c = mixc(c, '#a7a2f0', (1 - ss(.50, .53, r_)) * ((np.abs(P[:, 0] + P[:, 1] * .8 + .12) < .07) | (np.abs(P[:, 0] + P[:, 1] * .8 - .10) < .03)) * .8); a = np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) * 8; return mixc(c, '#8a4a2a', (np.hypot((a % 1 - .5) * .60, r_ - .755) < .045) * .9)
    pm = [on(th, z, Rb(z) + .02, 0) @ Matrix.Scale(.95, 4) for th, z in PT] + [on(th, z, Rs(z) + .0, 13) @ Matrix.Scale(1.42, 4) for th, z in EY]
    fr = ring('port', [(.88, -.22), (.88, .17), (.74, .25), (.62, .17), (.61, .03)], 12, close=False); A(Q, fr, dark, pm[0], pm[1:], tex=1.3, ao=.6); disc = lambda: ring('disc', [(.615, .03)], 12, close='top'); A(Q, disc(), dark, pm[0], pm[1:10], tex=1.2, ao=.5)
    # the giant hen's eyes live on the panes of 11 and 12: big round pupils looking down at the farm, so the face is awake all game long
    def eyep(sx):
        def f(P, N):
            x, y = P[:, 0] + sx * .085, P[:, 1] + .055; d = np.hypot(x, y); c = mixc(fill(P, '#fffdf4'), '#b9c4ee', ss(.22, .62, P[:, 1]) * .75); c = mixc(c, '#1b1350', 1 - ss(.405, .425, d)); c = mixc(c, '#5a48c8', (1 - ss(.34, .37, d)) * ss(-.02, -.32, y) * .9)
            c = mixc(c, '#fffaf0', 1 - ss(.135, .15, np.hypot(x + .14, y - .15))); return mixc(c, '#fffaf0', 1 - ss(.06, .075, np.hypot(x - .17, y + .17)))
        return f
    for k, sx in ((10, -1), (11, 1)): A(Q, disc(), eyep(sx), pm[k], tex=2.6, ao=.25, lit=.2, edge=0)
    # nailed-plank eyebrows: one low and cocky, one raised
    for k, (th, z, tw, L_, rr_) in enumerate(((-22.5, 17.86, -15, 2.15, .10), (25, 18.42, -9, 1.85, .06))):
        BR = on(th, z, Rs(z) + rr_, 24 + 4 * k, tw); A(Q, box('brow', L_, .50, .42, .10, jit=.03, cuts=2, bow=.09, taper=(-.18, .22)[k]), wood(s=62 + k, ax=0, base='#9a5b34', dark='#5e3228'), BR, tex=1.1, ao=.5); q = [BR @ Mx((x * L_, .04, .20)) for x in (-.33, .33)]; A(Q, bolt('bolt', .10, .08), steel(rust=.3), q[0], [q[1]])
    for i in range(12): node('silo__port%d' % (i + 1), pm[i].translation)
    pn = lambda i: 'silo__port%d' % (i + 1)
    def glow(P, N): r_ = np.hypot(P[:, 0], P[:, 1]); return mixc(mixc(fill(P, '#ffec7a'), '#fffde0', ss(.60, .15, r_)), '#ffc040', ss(.50, .62, r_) * .6)
    A(pn(0), ring('pane', [(.615, .055)], 12, close='top'), glow, pm[0], [(pn(i), pm[i]) for i in range(1, 12)], ao=.0, lit=.0, tex=1.1)
    hm = [pm[i] @ Mx((0, -.05, .17), (-90 + [4, -3, 0, 6, -4, 2, 5, -2, 3, 0, 2, 2][i], [12, -14, 8, -6, 16, -10, 7, -13, 10, -8, 9, -9][i], [18, -20, 14, -24, 22, -14, 20, -18, 24, -16, 12, -12][i]), 1.17) for i in range(12)]
    cp = lambda f: [(pn(i), hm[i] @ f) for i in range(1, 12)]
    def henp(P, N):
        x, y, z = P.T; c = mixc(mixc(fill(P, '#ffffff'), '#ffe9d0', ss(.35, .0, z) * .8), '#ffffff', 0 * z)
        for sx in (-1, 1): d = np.hypot((x - sx * .135) / .8, z - .46); f = y < 0; c = mixc(c, '#ffb8a0', f * (1 - ss(.07, .10, np.hypot(x - sx * .21, z - .33))) * .9); c = mixc(c, '#2a1a40', f * (1 - ss(.062, .072, d))); c = mixc(c, '#ffffff', f * (np.hypot(x - sx * .135 + .02, z - .488) < .024))
        return c
    A(pn(0), Hd(), henp, hm[0] @ Mx((0, 0, -.40)), cp(Mx((0, 0, -.40))), tex=2.2, ao=.16, lit=.12); bk = Mx((0, -.28, -.02), (90, 0, 0)); A(pn(0), loft('beak', [(0, 0, 0, .11, .08, 2), (0, -.03, .22, .02, .02, 2)], seg=6, sub=1, cap=(0, 0)), lambda P, N: mixc(fill(P, '#ffb02a'), '#e8761c', (P[:, 1] < -.02) * .7), hm[0] @ bk, cp(bk), ao=.3, tex=1.4)
    cb = [(-.17, 0), (.20, 0), (.24, .14), (.13, .13), (.08, .24), (-.03, .14), (-.13, .20), (-.20, .09)]; cm = Mx((0, .02, .26), (0, 0, 78)); bare = [1, 3, 8]; A(pn(1), slab('comb', cb, .10, .0), SCARF, hm[1] @ cm, [(pn(i), hm[i] @ cm) for i in (3, 8)], uv='smart', ao=.3)
    # little hats, one joke per place
    T0 = Mx((0, .0, .21), (-8, 0, 0)); hat = lambda i, o, p, m=Mx(), **k: A(pn(i - 1), o, p, hm[i - 1] @ m, ao=.4, tex=1.5, **k); brim = lambda a, b, c_: ring('brim', [(a, .0), (a * .97, .05), (b, .07), (b * .86, c_), (.03, c_ + .03)], 10, close=True)
    hat(1, brim(.46, .25, .22), lambda P, N: mixc(strands(P, np.arctan2(P[:, 1], P[:, 0]) * .5, (np.hypot(P[:, 0], P[:, 1]) * 2) % 1, 2, 7), SCARF, (np.abs(P[:, 2] - .10) < .035) * 1.), T0)
    for sx in (-1, 1): hat(2, ring('bino', [(.075, 0), (.11, .20), (.02, .20)], 8), lambda P, N: mixc(fill(P, '#3b3186'), '#8fe8ff', (P[:, 2] > .19) * (np.hypot(P[:, 0], P[:, 1]) < .085)), Mx((sx * .125, -.24, .06), (90, 0, 0)))
    hat(3, loft('cap3', [(0, 0, 0, .27, .27, 2), (.03, .02, .22, .17, .17, 2), (.16, .02, .36, .09, .09, 2), (.32, 0, .30, .05, .05, 2)], seg=8, sub=1, cap=(0, .3), capn=1), lambda P, N: mixc(fill(P, '#6fb7ff'), '#ffffff', ((P[:, 2] * 8 % 1) < .45) * 1.), T0)
    gg = ring('gog', [(.13, -.04), (.13, .06), (.09, .06), (.02, .05)], 8); hat(4, gg, lambda P, N: mixc(fill(P, '#b9762c'), '#8fe8ff', (np.hypot(P[:, 0], P[:, 1]) < .095) * (P[:, 2] > .0)), Mx((-.125, -.25, .16), (72, 0, 0))); ITEMS[-1].copies.append((pn(3), hm[3] @ Mx((.125, -.25, .16), (72, 0, 0))))
    hat(5, ring('bob', [(.30, 0), (.30, .11), (.25, .12), (.18, .27), (.08, .32), (.10, .40), (.02, .44)], 9), lambda P, N: mixc(mixc(fill(P, TEAL), '#ffffff', ((P[:, 2] < .11) | (P[:, 2] > .32)) * 1.), SCARF, (np.abs(P[:, 2] - .19) < .03) * 1.), T0)
    for sx in (-1, 1): hat(6, loft('ant', [(0, 0, 0, .03, .03, 2), (sx * .08, 0, .24, .025, .025, 2), (sx * .10, 0, .27, .075, .075, 2), (sx * .13, 0, .38, .05, .05, 2)], seg=5, sub=1, cap=(0, .5), capn=1), lambda P, N: mixc(fill(P, '#aebfd6'), SCARF, (P[:, 2] > .25) * 1.), Mx((sx * .10, 0, .27)))
    hat(7, ring('pan', [(.33, 0), (.34, .05), (.29, .20), (.15, .29), (.02, .31)], 9), steel(s=3, rust=.2), T0); hat(7, box('panh', .42, .09, .06, .0), '#3b3186', T0 @ Mx((.48, 0, .06)))
    hat(8, brim(.44, .27, .30), lambda P, N: mixc(paint('#c96a34', '#f09a58', '#8a3f24', chip=0)(P, N), CREAM, (np.abs(P[:, 2] - .10) < .035) * 1.), T0 @ Mx((0, 0, 0), (0, 8, 0)))
    hat(9, tube('hula', [(cos(t) * .52, sin(t) * .52, 0) for t in np.linspace(0, 2 * pi, 11)], .055, seg=4, cap=(0, 0)), lambda P, N: mixc(fill(P, YOLK), '#ff7ab0', (((np.arctan2(P[:, 1], P[:, 0]) * 2) % 1) < .5) * 1.), Mx((0, .05, .12), (-62, 14, 0)))
    hat(10, brim(.42, .28, .20), lambda P, N: mixc(fill(P, '#b45ad0'), '#ffd0f4', (((np.arctan2(P[:, 1], P[:, 0]) * 1.6) % 1) < .5) * (np.hypot(P[:, 0], P[:, 1]) > .27)), T0 @ Mx((0, 0, 0), (10, -9, 0)))
    hat(11, ring('bon', [(.40, -.02), (.33, .02), (.33, .10), (.24, .25), (.03, .32)], 10, zz=[(0, 5, .05)]), lambda P, N: mixc(fill(P, '#ffd6ea'), '#ff6aa8', (np.abs(P[:, 2] - .06) < .03) * 1.), T0 @ Mx((0, .05, .0), (20, 0, 0)))
    hat(12, ring('crown', [(.26, 0), (.30, .26), (.24, .24), (.21, .06)], 10, zz=[(1, 5, .09), (2, 5, .09)], close='bot'), lambda P, N: mixc(mixc(fill(P, '#ffc21f'), '#fff2a0', ss(.05, .3, P[:, 2])), SCARF, (np.abs(((np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) * 5) % 1) - .5) < .12) * (np.abs(P[:, 2] - .10) < .045) * 1.), T0)
    # --- grain-chute beak and wattles
    A(Q, loft('chute', [(0, -3.1, 14.55, 1.12, .62, 3), (0, -3.95, 14.58, .98, .52, 3), (0, -4.75, 14.38, .62, .32, 2.6), (0, -5.2, 14.12, .26, .14, 2.2)], seg=12, sub=2, cap=(0, .5), capn=1, ref=(0, 0, 1)), lambda P, N: (lambda c: mixc(mixc(c, '#d9722a', (np.abs(P[:, 2] - (14.36 + (P[:, 1] + 3.6) * .10)) < .05) * .9), '#8a4a2a', (np.hypot(((P[:, 1] + .2) * 2.2 % 1 - .5) / 2.2, np.abs(P[:, 0]) - .55) < .05) * (N[:, 2] > .3) * .8))(paint('#ffb81c', '#ffe27a', '#e8801c', '#aebfd6', 3, .16, .9)(P, N)), tex=1.1)
    A(Q, tube('hopring', [(cos(t) * 1.20, 0, sin(t) * .72) for t in np.linspace(0, 2 * pi, 15)], .11, seg=5, cap=(0, 0), ref=(0, 1, 0)), paint('#ffa71c', '#ffd45a', '#e0761c', '#8a5a33', 6, .08), Mx((0, -3.68, 14.57)), tex=.8)
    w0 = [Mx((sx * .34, -3.92, 12.75 - (sx > 0) * .10), (4, sx * 5, 0), (.78, .55, .92)) for sx in (-1, 1)]; A(Q, shellegg(.62, 10, 5), eggp('#ff4b2e', '#a81f2a', '#ff9a7a', 1.24), w0[0], [w0[1]])
    # --- comb and hen-foot aerial
    CB = Mx((0, .05, 20.35), (0, -3, -14)); q = [CB @ Mx((x, 0, z), (0, ry, 0), (1.12 * k, .98 * k, 1.12 * k)) for x, z, ry, k in ((-.42, .05, -9, 1.16), (.62, -.10, 14, 1.06), (-1.12, -.55, -34, .98), (1.22, -.70, 40, .86))]          # a rooster comb made of fat red eggs
    A(Q, shellegg(1.15, 12, 7, 2), lambda P, N: mixc(mixc(mixc(paint('#ff4b2e', '#ff7a52', '#d8322c', CREAM, 5, .0, .6)(P, N), '#b8242e', ss(1.1, .1, P[:, 2]) * .65), '#ffb596', ss(1.5, 2.3, P[:, 2]) * .55), '#c22a2c', ss(.62, .95, np.abs(((np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) * 9) % 1) - .5) * 2) * .25), q[0], q[1:], ao=.5, tex=1.1)
    A(Q, tube('aer', [(0, 0, 0), (.02, 0, 1.8), (0, 0, 3.6)], [.17, .14, .10], seg=6, ref=(0, 1, 0)), steel(s=2, rust=.6), Mx((1.75, .75, 19.7), (0, 7, 0))); A(Q, shellegg(.24, 9, 5), eggp(YOLK, '#e07a1a', '#fff0a0', .48), Mx((1.75, .75, 19.7), (0, 7, 0)) @ Mx((0, 0, 3.5), (0, 0, 0), 1.25)); A(Q, tube('aer2', [(-.62, 0, .12), (0, 0, 0), (.62, 0, .12)], .09, seg=4, ref=(0, 1, 0)), steel(s=2), Mx((1.75, .75, 19.7), (0, 7, 0)) @ Mx((0, 0, 2.2)), [Mx((1.75, .75, 19.7), (0, 7, 0)) @ Mx((0, 0, 2.85), (0, 0, 0), .7)])
    # --- barn-door fins standing on old tyres
    fin = [(2.9, 8.9), (3.75, 8.3), (5.7, 4.3), (6.35, .75), (5.05, .62), (4.35, 2.3), (2.9, 4.0)]; FM = [Rz(t - 90) for t in (58, -58, 130, -130)]
    def finp(P, N): e = np.minimum(np.abs((P[:, 0] - 3.75) * .899 + (P[:, 2] - 8.3) * .438), np.abs((P[:, 0] - 5.7) * .984 + (P[:, 2] - 4.3) * .18)); c = wood(s=8, base='#fff0d2', dark='#ecc798', planks=.72, across=0, worn=.0)(P, N); c = mixc(c, '#ffffff', ss(.5, .8, fbm(P, 1.2, 3)) * .3); return mixc(c, '#d8432f', (e < .42) * 1.)
    A(Q, slab('fin', fin, .62, .10), finp, FM[0], FM[1:], tex=1.0, uv='smart', ao=.55, lit=.6); bt = [(3.35, 7.4, 5.35, 2.0), (3.3, 4.6, 5.1, 4.75)]
    for i, (a, b, c_, d_) in enumerate(bt): q = [F @ Mx((0, y, 0)) @ aim((a, 0, b), (c_, 0, d_), (0, 1, 0)) for F in FM[:2] for y in (-.36, .36)]; A(Q, box('bat', .42, .13, math.hypot(c_ - a, d_ - b), .0), paint('#e5503a', '#ff7a58', '#b8303a', WOOD_D, 5 + i, .16), q[0], q[1:], tex=.7, ao=.3, lit=.3)
    ty = ring('tyre', [(1.0, .0), (1.18, .20), (1.18, .52), (1.0, .70), (.50, .62)], 13, close=False); tq = [F @ Mx((5.65, 0, 0)) for F in FM]; A(Q, ty, lambda P, N: mixc(rubber(3)(P, N), '#2f2a4a', (np.hypot(P[:, 0], P[:, 1]) > 1.1) * ((((np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) * 18 + np.abs(P[:, 2] - .36) * 1.2) % 1) < .35)) * .9), tq[0], tq[1:], tex=.8)
    # --- three bucket engines
    nz = ring('nozzle', [(.60, 2.8), (.98, 1.35), (1.16, .84), (1.02, .85), (.70, 2.0)], 12, close=False); nm = [Rz(a) @ Mx((0, -1.42, .15), (7, 0, 0)) for a in (0, 120, 240)]
    A(Q, nz, lambda P, N: mixc(mixc(steel('#c9d6ea', 5, .3)(P, N), '#6a4f9a', ss(1.75, 1.05, P[:, 2]) * .75), '#ff8a2c', (1 - ss(.0, .16, np.abs(P[:, 2] - 1.55))) * .55), nm[0], nm[1:], ao=.5)
    # --- milk-churn boosters, strapped on
    BP = [(1.0, 2.35), (1.26, 2.6), (1.30, 3.60), (1.20, 6.1), (1.00, 7.0), (.70, 7.6), (.68, 8.15), (.92, 8.25), (.90, 8.45), (.24, 8.95), (.18, 9.25)]
    def boo(P, N): a = np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) % 1; z = P[:, 2]; c = steel('#c3d2e8', 9, .35)(P, N); c = mixc(c, TEAL, (np.abs(z - 5.0) < .62) * 1.); k = crack(a, 8, .20, 3); c = mixc(c, CREAM, (np.abs(z - 5.0 - k) < .13) * 1.); c = mixc(c, '#5d6c9e', (np.abs(np.abs(z - 5.0) - .64) < .04) * .8); return mixc(c, '#d8432f', (z > 8.2) * 1.)
    bm_ = [Mx((-4.62, .35, 0), (0, 1.5, 20)), Mx((4.62, .35, .15), (0, -1.5, 190))]; A(Q, ring('boost', BP, 12, close='bot'), boo, bm_[0], [bm_[1]], tex=1.0, ao=.55); A(Q, ring('bnoz', [(.45, 2.5), (1.0, 1.22), (.86, 1.25), (.5, 2.0)], 12, close=False), lambda P, N: mixc(steel('#8a97bd', 5, .3)(P, N), '#5a3f7a', ss(1.9, 1.2, P[:, 2]) * .8), bm_[0], [bm_[1]])
    for i, z in enumerate((3.95, 6.0)): q = [Mx((sx * 4.0, .33, z), (0, 0, 0)) for sx in (-1, 1)]; A(Q, tube('strap', [(cos(t) * 1.55 - .32, sin(t) * 1.34, 0) for t in np.linspace(pi * .42, pi * 1.58, 8)], .12, seg=4), wood(base='#7a4a34', dark='#4d2c2a'), q[0], [q[1] @ Rz(180)], tex=.6)
    # --- repairs: nailed planks, a sheet of teal tin, a plaster on the shell
    for i, (th, z, tw, w, col) in enumerate([(-50, 11.0, 14, 1.7, None), (-52, 10.45, -8, 1.5, None), (49, 6.7, 6, 1.5, TEAL), (47, 12.2, -12, 1.2, None)]): A(Q, box('fix', w, 1.05 if col else .42, .20, .05, jit=.03), paint(col, '#63e6d2', '#0e7c86', '#cfd8ea', 9, .2) if col else wood(s=60 + i, ax=0), on(th, z, Rb(z) - .02 + (.02 if col else .0), 0, tw))
    A(Q, box('plast', 2.1, .62, .16, .06), lambda P, N: mixc(mixc(fill(P, '#ffcf9e'), '#f0a878', (np.abs(P[:, 0]) < .4) * 1.), '#d98458', (np.hypot((P[:, 0] * 4.5 % 1) - .5, (P[:, 1] * 4.5 % 1) - .5) < .18) * (np.abs(P[:, 0]) > .45) * .7), on(-58, 14.6, Rs(14.6) - .08, 0, 34)); A(Q, box('plast2', 2.1, .62, .16, .06), lambda P, N: mixc(fill(P, '#ffcf9e'), '#d98458', (np.hypot((P[:, 0] * 4.5 % 1) - .5, (P[:, 1] * 4.5 % 1) - .5) < .18) * (np.abs(P[:, 0]) > .45) * .7), on(-58, 14.6, Rs(14.6) - .02, 0, -38))
    # --- scaffolding on the right: four crooked poles, three decks, ladders, a jib with a bucket
    X0, X1, Y0, Y1 = 6.65, 9.45, -.9, 1.7
    for i, (x, y, H, lx, ly) in enumerate([(X0, Y0, 16.0, .6, .5), (X1, Y0, 17.4, -1.0, .6), (X0, Y1, 15.4, .7, -.6), (X1, Y1, 16.4, -.8, -.5)]): A(Q, box('pole', .62, .62, H, .07, taper=.18, jit=.04, cuts=2, bow=.10 * (-1) ** i), wood(s=i * 3, base='#b3836a', dark='#6d4c5c', worn=.2), Mx((x, y, H / 2), (-ly, lx, 0)), tex=.8)
    pk = lambda z, k, r_=0: Mx((8.05, -.38 + k * 1.62, z + .05 * k), (0, .8 * (-1) ** k + r_, 1.6 * (-1) ** k)); dk = [pk(z, k, r_) for z, r_ in ((5.5, 1), (10.3, -1), (14.3, 1)) for k in range(2)]
    A(Q, box('deck', 3.9, 1.55, .26, .05, jit=.05), wood(s=70, ax=0, planks=.52, across=1, base='#b3836a', dark='#6d4c5c', worn=.2), dk[0], dk[1:], tex=.8)
    dg = [((X0, Y0 - .25, 1.0), (X1, Y0 - .25, 5.0)), ((X1, Y0 - .25, 5.9), (X0, Y0 - .25, 9.9)), ((X0, Y0 - .25, 10.7), (X1, Y0 - .25, 14.0)), ((X1 + .25, Y0, 1.2), (X1 + .25, Y1, 5.0)), ((X1 + .25, Y1, 6.0), (X1 + .25, Y0, 9.8))]; q = [aim(a, b, (0, -1, 0)) for a, b in dg]; A(Q, box('brace', .46, .22, 4.7, .0, jit=.02), wood(s=81, base='#a8786a', dark='#6d4c5c', worn=.2), q[0], q[1:], tex=.7)
    A(Q, box('gang', 3.6, 1.5, .24, .05, jit=.03, cuts=1, bow=0), wood(s=90, ax=0, planks=.5, across=1, base='#b3836a', dark='#6d4c5c', worn=.2), Mx((5.0, .2, 14.62), (0, 3.5, 0))); 
    for i, (z, L, sx) in enumerate([(0, 5.9, 1), (5.6, 5.1, -1), (10.4, 4.4, 1)]): ladder(Q, L, 1.05, Mx((8.05 + sx * .50, -1.70, z + .0), (-7, 0, 0)), 100 + i * 7, .82, rail=.30, rung=.12)
    A(Q, box('jib', .54, .54, 5.4, .07, taper=.2, jit=.03), wood(s=95, base='#b3836a', dark='#6d4c5c', worn=.2), aim((6.4, .4, 16.2), (11.7, -.2, 17.5))); A(Q, tube('rope', [(0, 0, 0), (.03, 0, -4.2)], .07, seg=4, ref=(0, 1, 0), cap=(0, 0)), ropep(), Mx((11.2, -.15, 17.2)), tex=.6)
    A(Q, ring('bucket', [(.42, 0), (.46, .08), (.62, .95), (.68, 1.0), (.58, 1.0), (.52, .7)], 12, close='bot'), steel(s=8, rust=.5), Mx((11.23, -.15, 11.75), (3, 6, 0), 1.15)); A(Q, shellegg(.42, 10, 6), eggp(CREAM, '#f4c196', '#ffffff', .84), Mx((11.2, -.18, 12.35), (6, 10, 0), 1.2)); A(Q, tube('bh', [(cos(t) * .62, 0, sin(t) * .85) for t in np.linspace(0, pi, 7)], .06, seg=4, ref=(0, 1, 0)), steel(), Mx((11.23, -.15, 12.85), (0, 0, 20), 1.1))
    A(Q, lash('lsh', .36, .62, 3, .11, 12, 5.), lashp(.62, 3, twist=11), Mx((X1 - .1, Y0, 10.0)), [Mx((X0 + .1, Y0, 14.0)), Mx((X0 + .05, Y0, 5.2))], tex=1.0)
    # --- fuel corner on the left: corn-oil drum, hose, bales
    def drum(P, N): z = P[:, 2]; c = paint(YOLK, '#ffe27a', '#e07a1a', '#8a97bd', 4, .18)(P, N); c = mixc(c, '#c9651a', (np.abs(((z / .85) % 1) - .5) > .455) * .7); a = np.arctan2(P[:, 0], -P[:, 1]); e = eggd(a * 1.05, z - 1.3, .62); c = mixc(c, CREAM, (1 - ss(1., 1.04, e))); return mixc(c, SCARF, (np.abs(z - 1.3 - .10 * (np.abs(((a * 2.2) % 1) - .5) * 4 - 1)) < .07) * (e < 1.))
    A(Q, ring('drum', [(1.0, 0), (1.0, .80), (1.07, .90), (1.0, 1.0), (1.0, 1.65), (1.07, 1.75), (1.0, 1.85), (1.02, 2.55), (.94, 2.62), (.88, 2.52)], 16, close='top'), drum, Mx((-7.35, -4.1, 0), (0, 0, 40), 1.12), tex=1.0)
    CPL = on(-41, 3.62, Rb(3.62) - .06, -4); HS = [(-7.15, -4.0, 2.75), (-7.25, -4.1, 3.55), (-6.75, -4.6, 4.05), (-6.0, -5.1, 3.2), (-5.35, -5.3, 1.75), (-4.55, -5.15, .95), (-3.7, -4.55, 1.35), (-3.05, -3.85, 2.55), tuple(CPL @ Vector((0, 0, .85))), tuple(CPL @ Vector((0, 0, .30)))]
    A(Q, tube('hose', HS, .24, seg=7, sub=2, ref=(.3, .2, 1), cap=(0, 0)), stripes(HS, ('#3b3186', YOLK), 1.25, .16), tex=1.0)
    A(Q, ring('flange', [(.66, -.1), (.66, .14), (.58, .20), (.40, .22), (.40, .50), (.33, .56)], 14, close=False), lambda P, N: (lambda r_, a: mixc(mixc(paint(YOLK, '#ffe27a', '#e8801c', '#8a5a33', 7, .08)(P, N), '#8a4a2a', (np.hypot((a * 6 % 1 - .5) * .56, r_ - .53) < .065) * (N[:, 2] > .5) * .9), '#ffe27a', (P[:, 2] > .40) * .6))(np.hypot(P[:, 0], P[:, 1]), np.arctan2(P[:, 1], P[:, 0]) / (2 * pi)), CPL, tex=1.3, ao=.6)
    A(Q, ring('bung', [(.42, -.02), (.40, .14), (.30, .20)], 10, close=False), steel(s=5, rust=.4), Mx((-7.15, -4.0, 2.82)), tex=1.)
    q = [Mx((-1.75, -4.9, .62), (0, 0, 12), 1.25), Mx((1.3, -5.05, .62), (0, 0, -9), 1.25), Mx((-.3, -4.75, 1.80), (0, 2, 24), 1.2), Mx((6.9, -3.1, .62), (0, 0, 40), 1.25)]; A(Q, bale(), balep(), q[0], q[1:], tex=.8)

def Hd(): return ring('henhead', [(.05, -.17), (.25, -.12), (.345, .05), (.335, .20), (.31, .36), (.25, .54), (.13, .66), (.02, .70)], 9, close='top')          # round belly tucked behind the window ring

# ================================================================= RECORD MAST: three ladders lashed on top of each other
def mast():
    node('mast'); FX = (-1.30, -.55); node('mast__flag', (FX[0], FX[1], 2.6)); Q = 'mast'; R = np.random.default_rng(6)
    ty = ring('tyre', [(.62, .20), (.95, .02), (1.62, .02), (1.92, .28), (1.92, .74), (1.62, 1.0), (.95, 1.02), (.62, .84)], 20, close=False); A(Q, ty, lambda P, N: mixc(mixc(rubber(3, .8)(P, N), '#332d52', (np.hypot(P[:, 0], P[:, 1]) > 1.75) * ((((np.arctan2(P[:, 1], P[:, 0]) / (2 * pi) * 20 + np.abs(P[:, 2] - .51) * 1.3) % 1) < .36)) * .95), CREAM, (np.abs(np.hypot(P[:, 0], P[:, 1]) - 1.32) < .09) * (P[:, 2] > .9) * .85), tex=1.1)
    A(Q, ring('fill', [(1.0, .6), (.7, .88), (.2, 1.0)], 12, .12, close='top'), lambda P, N: strands(P, P[:, 0], P[:, 1] % 1, 2, 11), tex=.6)
    st_ = [Rz(a) @ Mx((.62, 0, .9), (R.uniform(-30, 30), R.uniform(30, 70), 0), R.uniform(.7, 1.1)) for a in (20, 75, 140, 200, 262, 320)]; A(Q, straw(.95, .10, .16), strawp, st_[0], st_[1:], ao=.15, lit=.25)
    ladder(Q, 6.5, 1.75, Mx((0, .0, .25), (0, 2.2, 0)), 1, .74, rail=.36, rung=.13); ladder(Q, 5.6, 1.45, Mx((.20, -.30, 5.35), (1.0, -3.2, 0)), 21, .72, col=('#18bfae', CREAM), rail=.33, rung=.12); ladder(Q, 4.0, 1.18, Mx((-.12, -.02, 9.9), (1.5, 2.4, 0)), 41, .68, col=(YOLK, CREAM), rail=.31, rung=.12)
    ls = lambda x, y, z, s_=1.: Mx((x, y, z), (R.uniform(-6, 6), R.uniform(-6, 6), 0), s_); q = [ls(-.72, -.14, 5.85), ls(.98, -.14, 6.1), ls(-.72, -.24, 10.35, .9), ls(.62, -.22, 10.6, .9)]; A(Q, lash('lash', .33, .62, 3, .11, 11, 3.6, 1.12), lashp(.62, 3, twist=9), q[0], q[1:], tex=1.)
    # head beam with pulley, bucket lookout, golden egg
    A(Q, box('arm', .36, .34, 3.1, .07, jit=.03, taper=.1), wood(s=60), aim((1.05, -.30, 13.05), (-2.0, -.35, 13.45))); A(Q, ring('pul', [(.36, -.09), (.36, -.05), (.27, 0), (.36, .05), (.36, .09), (.06, .12)], 12), lambda P, N: mixc(steel(s=3, rust=.5)(P, N), SCARF, (np.hypot(P[:, 0], P[:, 1]) < .2) * 1.), Mx((FX[0] - .28, FX[1] - .02, 13.12), (90, 0, 0)))
    BK = Mx((.05, .05, 13.35), (0, 6, 0)); A(Q, ring('bucket', [(.55, 0), (.60, .08), (.78, .80), (.85, .84), (.72, .84), (.60, .6)], 14, close='bot'), paint(TEAL, '#63e6d2', '#0e7c86', '#cfd8ea', 7, .2, 1.4), BK); A(Q, ring('bs', [(.70, .72), (.4, .9), (.1, .95)], 9, .1, close='top'), lambda P, N: strands(P, P[:, 0], P[:, 1] % 1, 3, 11), BK, tex=.6); s2 = [BK @ Rz(a) @ Mx((.5, 0, .75), (R.uniform(-30, 30), R.uniform(30, 60), 0), R.uniform(.55, .8)) for a in (0, 50, 130, 190, 250, 310)]; A(Q, straw(.95, .11, .16), strawp, s2[0], s2[1:], ao=.15, lit=.25)
    A(Q, shellegg(.46, 12, 7), eggp('#ffc21f', '#e8801c', '#fff3a8', .92), BK @ Mx((.0, 0, .72), (0, -8, 0)), tex=1.3)
    # flag line
    A(Q, tube('line', [(0, 0, 0), (0, 0, 12.4)], .055, seg=4, ref=(0, 1, 0), cap=(0, 0)), ropep(f=5), Mx((FX[0], FX[1], .9)), [Mx((FX[0] - .56, FX[1] + .02, .9), (0, 0, 0))], tex=.6); A(Q, box('cleat', .95, .34, .32, .06), wood(s=66, ax=0), Mx((-1.45, -.45, 1.0), (0, 4, 0))); A(Q, box('cleat2', .30, .3, 1.2, .05), wood(s=67), Mx((-1.45, -.35, .55)))
    # guy ropes with tent pegs
    for i, (a, b) in enumerate([((.95, .1, 10.4), (3.3, 1.5, .25)), ((-.7, .2, 10.2), (-2.9, 2.2, .25))]): A(Q, tube('guy', [a, tuple((V(a) + V(b)) / 2 - V([0, 0, .25])), b], .065, seg=4, ref=(0, 1, 0), cap=(0, 0)), ropep(), tex=.5); A(Q, box('peg', .26, .22, .9, .04, taper=.0), wood(s=70 + i), Mx((b[0], b[1], .32), (0, 14 * (1 if b[0] > 0 else -1), 0)))
    # three little height boards: tree, cloud, moon
    def board(k):
        def f(P, N):
            x, z = P[:, 0], P[:, 2]; c = fill(P, ['#bfeaff', '#4aa3f0', '#3b3186'][k]); c = mixc(c, CREAM, np.maximum(np.abs(x) / .875, np.abs(z) / .575) > .84)
            if k == 0: c = mixc(c, '#8f5a33', (np.abs(x) < .06) * (z < 0) * (z > -.40)); c = mixc(c, '#35a84a', eggd(x, z - .08, .30) < 1); c = mixc(c, '#7ddb5a', eggd(x + .06, z - .12, .16) < 1)
            if k == 1: c = mixc(c, '#ffffff', (np.hypot(x + .20, z + .06) < .16) | (np.hypot(x, z - .06) < .22) | (np.hypot(x - .24, z + .04) < .17) | ((np.abs(x) < .30) & (np.abs(z + .13) < .09)))
            if k == 2: c = mixc(c, '#ffe27a', (np.hypot(x, z) < .28) * 1.); c = mixc(c, '#e0b040', (np.hypot(x + .08, z - .08) < .07) | (np.hypot(x - .10, z + .07) < .09) | (np.hypot(x + .06, z + .14) < .04))
            return np.where((N[:, 1] > -.5)[:, None], wood(s=k, ax=0)(P, N), c)
        return f
    for k, (x, y, z, ry) in enumerate([(1.35, -.22, 3.5, 7), (1.42, -.52, 7.9, -8), (.95, -.30, 11.7, 9)]): A(Q, box('board', 1.75, .20, 1.15, .07, jit=.05, taper=.08), board(k), Mx((x, y, z), (0, ry, 0)), tex=1.3)
    # the flag, streaming towards the middle of the farm
    bm = bmesh.new(); nx, nz = 9, 4; wv = lambda u: .30 * sin(u * 4.6) * u; g = {}
    for sd in (0, 1):
        for i in range(nx):
            for j in range(nz): u, v = i / (nx - 1), j / (nz - 1); tail = .62 * (1 - abs(v * 2 - 1)) * max(0, (u - .55) / .45); g[sd, i, j] = bm.verts.new((-(u * 3.0 - tail) - .04, wv(u) + (-.045 if sd == 0 else .045), (v - .5) * (1.95 - .25 * u) - .22 * u * u + .10 * sin(u * 5)))
    for sd in (0, 1):
        for i in range(nx - 1):
            for j in range(nz - 1): bm.faces.new([g[sd, i, j], g[sd, i + 1, j], g[sd, i + 1, j + 1], g[sd, i, j + 1]])
    ed = [(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, nz)] + [(i, nz - 1) for i in range(nx - 2, -1, -1)] + [(0, j) for j in range(nz - 2, 0, -1)]
    for a, b in zip(ed, ed[1:] + ed[:1]): bm.faces.new([g[(0, *a)], g[(0, *b)], g[(1, *b)], g[(1, *a)]])
    def flag(P, N):
        x, z = -P[:, 0], P[:, 2]; u = x / 3.0; zc = z + .22 * u * u - .10 * np.sin(u * 5); c = mixc(mixc(fill(P, '#ff4b2e'), '#ff7a4c', ss(.4, .8, noise(P, 1.6, 3)) * .5), '#d8362c', ss(.0, 1., np.cos(u * 4.6 * 1.0 + .4) * .5 + .5) * .35); hw = .975 - .125 * u; k = zig(x, 1.55, .085); c = mixc(c, CREAM, ss(hw - .30, hw - .27, np.abs(zc) - k)); c = mixc(c, '#ff4b2e', (np.abs(zc) > hw - .10) * 1.)
        e = eggd(x - 1.02, zc, .50); c = mixc(c, '#a81f2a', (1 - ss(1.10, 1.16, e)) * .7); c = mixc(c, '#fffaf0', 1 - ss(1., 1.04, e)); b = np.abs(zc + .02 - zig(x, 4.2, .07)); return mixc(c, TEAL, (e < 1.) * (1 - ss(.055, .07, b)))
    A('mast__flag', mesh('flag', bm), flag, Mx((FX[0], FX[1], 2.6)), uv='smart', tex=1.7, ao=.12, lit=.2); A('mast__flag', ring('clip', [(.13, -.85), (.15, -.75), (.10, 0), (.15, .75), (.13, .85)], 7), steel(rust=.3), Mx((FX[0], FX[1], 2.6)))

def squeeze(path):
    """After art/web/pack.mjs: float UVs -> normalised uint16 (KHR_mesh_quantization, no texture transform needed), weld equal corners. In place."""
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); B = b[28 + n:]
    DT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
    def rd(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; d = np.dtype(DT[a['componentType']]); c = NC[a['type']]
        st = v.get('byteStride') or d.itemsize * c; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        ix = o + np.arange(a['count'])[:, None] * st + np.arange(d.itemsize * c)[None]
        return np.frombuffer(np.frombuffer(B, 'u1')[ix].tobytes(), d).reshape(-1, c), a
    out, views, acc = bytearray(), [], []
    def wr(arr, a, stride=None):
        raw = arr.tobytes() if stride is None else np.pad(np.frombuffer(arr.tobytes(), 'u1').reshape(len(arr), -1), ((0, 0), (0, stride - arr.itemsize * arr.shape[1]))).tobytes()
        v = dict(buffer=0, byteOffset=len(out), byteLength=len(raw), target=34962 if stride else 34963)
        if stride: v['byteStride'] = stride
        out.extend(raw); out.extend(b'\0' * (-len(out) % 4)); views.append(v)
        acc.append({**{k: w for k, w in a.items() if k not in ('byteOffset', 'bufferView')}, 'bufferView': len(views) - 1, 'count': arr.size if stride is None else len(arr)}); return len(acc) - 1
    for m in g['meshes']:
        for p in m['primitives']:
            at = {}
            for k, i in p['attributes'].items():
                x, a = rd(i); a = dict(a)
                if k.startswith('TEXCOORD') and a['componentType'] == 5126:
                    assert x.min() > -1e-4 and x.max() < 1.0001, (k, x.min(), x.max())
                    x = np.rint(np.clip(x, 0, 1) * 65535).astype('<u2'); a = dict(componentType=5123, normalized=True, type='VEC2', count=len(x))
                at[k] = (x, a)
            idx, ia = rd(p['indices']); idx = idx.reshape(-1).astype(int)
            key = np.hstack([np.frombuffer(x.tobytes(), 'u1').reshape(len(x), -1) for x, _ in at.values()])
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); t = inv.reshape(-1)[idx].reshape(-1, 3)
            t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])].reshape(-1)
            used, fst, j = np.unique(t, return_index=True, return_inverse=True); order = np.argsort(fst); rank = np.empty(len(used), int); rank[order] = np.arange(len(used)); keep = first[used[order]]
            p['attributes'] = {k: wr(x[keep], a, (x.itemsize * x.shape[1] + 3) // 4 * 4) for k, (x, a) in at.items()}
            small = len(keep) < 65535; p['indices'] = wr(rank[j.reshape(-1)].astype('<u2' if small else '<u4'), dict(ia, componentType=5123 if small else 5125))
    g['accessors'], g['bufferViews'], g['buffers'] = acc, views, [dict(byteLength=len(out))]
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)); print('squeeze', path, len(b), '->', 28 + len(js) + len(out))


SET1 = ([('nest', nest, 1.1, .10), ('liftmat', liftmat, 1.0, .10), ('gate', gate, 1.4, .13), ('eggs_basket', eggs_basket, .5, .05), ('egg', egg, .9, .05)], ['nest', 'nest__spring', 'nest__bowl', 'liftmat', 'gate', 'gate__doorL', 'gate__doorR', 'eggs_basket', 'egg'])
SET2 = ([('silo', silo, 2.2, .16), ('mast', mast, 1.0, .10)], ['silo'] + ['silo__port%d' % i for i in range(1, 13)] + ['mast', 'mast__flag'])
if __name__ == '__main__' and ARG[:1] == ['squeeze']: [squeeze(p) for p in ARG[1:]]
elif __name__ == '__main__':
    if WHICH in ('1', 'all'): build('launch', *SET1)
    if WHICH in ('2', 'all'): build('launch2', *SET2)
