"""sky.py - scenery for the flight, sections 2 to 12. sky1: Clouds, Sky's Edge, Low Orbit, Moon. sky2: Red Planet, Asteroid Belt, Ring Giant, Nebula. sky3: Star Nursery, Black Hole, Edge of the Universe.
    $PY art/blender/sky.py sky1 [atlas] [samples]          -> art/build/sky/sky1.glb, sky1.png          (sky2, sky3 the same)
    $PY art/blender/sky.py castle,balloon 1024 8           -> art/build/sky/dev.glb, dev.png            drafts of single pieces
    node art/web/pack.mjs art/build/sky/sky1.glb assets/sky1.glb art/build/sky/sky1.png assets/sky1.webp 80
    $PY art/blender/sky.py slim assets/sky1.glb
The painted far skies are made by sky_far.py.
Blender space: Z up, front faces -Y, pieces are 3 to 8 units big and src/sky.js scales them (about x4). Origin = middle of the piece's foot, or its centre for things that tumble.
Moving parts are children `<piece>__<part>` with the pivot in place; they turn about their own Z here (Y in the game).
Atlas alpha, read by src/sky.js:  1 .. 0.5  shine 0 .. 1 (shine over .55 = polished metal or glass);   0.5 .. 0  light of its own 0 .. 1.
Shape and paint kit: toy.py and the first part of bars.py. Here: the kit for clouds, rock, towers and panels, then one function per piece, grouped by section."""
import sys, os, math, time, json, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import toy, bars as B
from bars import *
rng = lambda s: np.random.default_rng(s)
GOLD, GOLD2, CORAL = '#ffc93c', '#c9781a', '#ff5470'

# ================================================================= kit
def put(o, paint, glow=None, **k):
    """P_ plus glow: a number or fn(P, N) -> 0..1, how much of a texel shines by itself."""
    p = P_(o, paint, **k); p.gl = glow; return p
def melt(name, obs, vox=.09, it=6, n=900, hi=None):
    """Overlapping shapes -> one skin, thinned to n triangles. (low, high)"""
    h = join(name + '_hi', obs); m = h.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox; m.use_smooth_shade = True
    m = h.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = it; apply_mods(h); smooth(h); l = link(h.data.copy(), name)
    m = l.modifiers.new('d', 'DECIMATE'); l.data.calc_loop_triangles(); m.ratio = min(1, n / len(l.data.loop_triangles)); apply_mods(l); smooth(l); return l, h
class Puffs:
    """A heap of balls. main = [(x, y, z, r)...]; small ones are sown on top of them, so the skin gets the cauliflower creases of a cumulus."""
    def __init__(s, main, small=9, seed=1, k=.36, up=-.15):
        g = rng(seed); M = V(main, float); L = [tuple(m) for m in M]
        for x, y, z, r in M:
            for d in fib(small, seed, .25):
                if d[2] < up: continue
                q = r * k * g.uniform(.7, 1.25); p = V([x, y, z]) + d * (r - q * .35)
                if min(np.linalg.norm(p - m[:3]) - m[3] for m in M) > -q * .8: L.append((*p, q))
        s.C = V(L)[:, :3]; s.R = V(L)[:, 3]; s.main = M
    def mesh(s, name, n=900, vox=.09, it=5): return melt(name, [ball('b', (x, y, z), (r, r, r * .96), 2, 14, 9) for x, y, z, r in np.c_[s.C, s.R]], vox, it, n)
    def field(s, P, k=9.):
        """soft normal of the heap and how deep the texel lies in a crease (0..1)"""
        n = np.zeros((len(P), 3)); w = np.zeros(len(P))
        for a in range(0, len(P), 20000):
            q = P[a:a + 20000, None] - s.C[None]; d = np.linalg.norm(q, axis=2); e = d - s.R; e = e - e.min(1, keepdims=True); W = np.exp(-e * k / s.R.mean()); u = (q / d[..., None] * W[..., None]).sum(1) / W.sum(1)[:, None]; n[a:a + 20000] = u
        w = np.linalg.norm(n, axis=1); return n / np.maximum(w, 1e-6)[:, None], np.clip((1 - w) * 2.4, 0, 1)
def cloudp(Q, white='#ffffff', low='#8fbcff', crease='#6ea2f0', top='#fffaf0', deep=.6, z0=-.55, z1=.45):
    def f(P, N):
        n, c = Q.field(P); t = n[:, 2] + (fbm(P * 1.6, 5, 2) - .5) * .25; a = mx(fill(P, low), white, ss(z0, z1, t)); a = mx(a, top, ss(.45, 1, t)); a = mx(a, crease, ss(.06, .75, c) * deep * (1 - .4 * ss(.2, .9, t)))
        return mx(a, '#ffffff', np.exp(-((c - .02) / .03) ** 2) * ss(.1, .8, t) * .35)
    return f
def blocks(u, z, w, h, s=0):
    """running-bond blocks: distance to the joint (units) and a random number per block"""
    r = np.floor(z / h); uu = u / w + (r % 2) * .5 + _j(r, s) * .2; c = np.floor(uu); return np.minimum(np.minimum(uu - c, 1 - uu + c) * w, np.minimum(z / h - r, 1 - z / h + r) * h), B._h(np.stack([c.astype(np.int64), r.astype(np.int64), r.astype(np.int64) * 0], 1), s + 7)
def _j(r, s): return B._h(np.stack([r.astype(np.int64)] * 3, 1), s)
def around(P, c): d = P[:, :2] - V(c[:2]); return np.arctan2(d[:, 1], d[:, 0]), np.hypot(d[:, 0], d[:, 1])
def arc_d(a, b): return (a - b + math.pi) % TAU - math.pi
def archw(u, z, w, h):
    """signed distance to an arched opening, foot at z = 0, half width w, straight part h (then a half circle)"""
    q = np.maximum(z - h, 0); e = np.hypot(u, q) - w; return np.maximum(e, -z)
def edge(d, w=.03, soft_=.012): return 1 - ss(w, w + soft_, np.abs(d))
def inside(d, soft_=.012): return 1 - ss(-soft_, soft_, d)
def stones(col, dark, light, w, h, s=0, var=.10, gap=.02):
    """paint for cut stone: f(u, z) -> colour. joints are dark below and lit above"""
    def f(u, z, P):
        d, i = blocks(u, z, w, h, s); c = soft(P, fill(P, col), s, 1.3, .06); c = c * (1 + (i - .5)[:, None] * 2 * var); c = mx(c, light, np.exp(-((d - gap * 1.9) / (gap * .7)) ** 2) * .55); return mx(c, dark, 1 - ss(gap * .5, gap * 1.3, d))
    return f
def tilep(c0, r, col, dark, light, rows=.16, n=16):
    """fish-scale roof on a cone: rows along the height, n tiles round the foot"""
    def f(P, N):
        a, q = around(P, c0); z = (P[:, 2] - c0[2]) / rows; k = np.floor(z); fz = z - k; m = n; x = (a / TAU * m + (k % 2) * .5) % 1 - .5; e = fz - (.30 - 1.15 * x * x * 1.0) ; low = 1 - ss(.0, .16, e); c = soft(P, fill(P, col), 3, 1.2, .07); c = c * (1 + (_j(np.floor(a / TAU * m + (k % 2) * .5) + 31 * k, 4) - .5)[:, None] * .16)
        c = mx(c, light, np.exp(-((e - .16) / .09) ** 2) * .6); c = mx(c, dark, low * .75); return mx(c, light, ss(.3, .9, N[:, 2]) * .12)
    return f
def goldp(seed=0, dark='#d2801c'):
    def f(P, N): c = fill(P, '#ffc52e'); c = mx(c, dark, np.exp(-((N[:, 2] + .35) / .32) ** 2) * .75); c = mx(c, '#fff2a8', np.exp(-((N[:, 2] - .55) / .22) ** 2) * .85); return soft(P, c, seed, 2, .06)
    return f
def flag(name, a, L, H, col, amp=.10, tail=True, dirx=1):
    a = V(a, float); f = lambda u, v: a + V([dirx * u * L, math.sin(u * 5.5) * amp * u, -v * H + (H * .5 - v * H) * 0 - math.sin(u * 3) * .04]) + (V([dirx * -(.28 * L) * (1 - abs(v * 2 - 1)) * u ** 6, 0, 0]) if tail else 0)
    return sheet(name, f, 6, 2, .03, .6)
def rock(name, pts, seed=0, amp=.10, sub=3, n=700, f=1.1, flat=.6, sm=1):
    """Faceted boulder: a convex hull, subdivided, chipped into planes by cell noise, thinned to n triangles. (low, high)"""
    o, _ = hull(name + '0', pts, 0); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; r = max(o.dimensions); m.voxel_size = r / 46; apply_mods(o); smooth(o)
    def H(P, N): e, i = cells(P * f, seed); e2, i2 = cells(P * f * 2.3, seed + 5); return ((i - .5) * 1.2 + (.5 - e) * flat + ((i2 - .5) * .35 + (.5 - e2) * .2)) * amp
    displace(o, H); m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = sm; apply_mods(o); smooth(o); l = link(o.data.copy(), name); m = l.modifiers.new('d', 'DECIMATE'); l.data.calc_loop_triangles(); m.ratio = min(1, n / len(l.data.loop_triangles)); apply_mods(l); smooth(l); return l, o
def rockp(col, dark, light, seed=0, f=1.1, grain=.10, up='#ffffff', upk=.35, ore=None):
    """rock paint: planes in slightly different tones, lit upper edges, dark cracks, dust on top"""
    def g(P, N):
        e, i = cells(P * f, seed); e2, i2 = cells(P * f * 2.3, seed + 5); c = soft(P, fill(P, col), seed, .7, .08); c = c * (1 + ((i - .5) * .22 + (i2 - .5) * .16)[:, None]); n = fbm(P * 5, seed + 3, 3); c = c * (1 + (n - .5)[:, None] * 2 * grain)
        c = mx(c, dark, ss(.58, .80, e) * .55 + ss(.60, .85, e2) * .30); c = mx(c, dark, ss(.0, .9, -N[:, 2]) * .45); c = mx(c, light, ss(.35, .95, N[:, 2]) * upk); return ore(c, P, N) if ore else c
    return g
def crater(P, c, r, D=None):
    """crater bowl on a skin: rim light, bowl shade. -> (dark, light) masks"""
    q = P - V(c, float); d = np.linalg.norm(q, axis=1) / r; tilt = q[:, 2] / r; return (1 - ss(.72, .98, d)) * (.75 + .5 * np.clip(tilt, -.6, .6)), np.exp(-((d - 1.03) / .10) ** 2) * (.7 - .4 * tilt)
def crystal(name, a, d, L, r, seg=6, tip=.28, seed=0, foot=.8):
    """Faceted prism with an off-centre point"""
    g = rng(seed); d = unit(d); M = place(a, d, (1, .2, 0)) @ R_('Z', g.uniform(0, 60)); w = lambda A, i: 1 + .16 * math.sin(A * 2 + seed) ; o = lathe(name, [(r * foot, 0), (r, L * .18), (r * .92, L * (1 - tip)), (0.0, L)], seg, None, 0, w); me = o.data
    for v in me.vertices:
        if v.co.z > L * .99: v.co.x += r * .22 * math.cos(seed); v.co.y += r * .22 * math.sin(seed)
    me.transform(M); return o
def crysp(cols, a0=(0, 0, 0), ht=3., seed=0):
    """cols = deep, body, bright, white. Facets differ, edges are bright, the foot is deep"""
    def f(P, N):
        k = noise(N * 2.3 + 7, seed); c = mx(fill(P, cols[0]), cols[1], ss(.2, .6, k)); c = mx(c, cols[2], ss(.55, .85, k) * .9); z = np.linalg.norm(P - V(a0), axis=1) / ht; c = mx(c, cols[2], ss(.35, 1.1, z) * .55); c = mx(c, cols[0], (1 - ss(.0, .35, z)) * .45); s = (P @ V([.5, .3, .9])) * 2.6 + k * 3; c = mx(c, cols[3], (np.abs(s % 1 - .5) < .05) * .5); return mx(c, cols[3], ss(.80, 1., k) * .5)
    return f
def panelp(col, line, light, w=.5, h=.5, s=0, var=.07, rivets=True, ax=(0, 2), round_=None):
    """ship plating: panels, seams, rivets. ax = the two coordinates used, or round_ = (cx, cy) for a hull round Z"""
    def f(P, N):
        if round_: a, r = around(P, round_); u, z = a * np.median(r), P[:, 2]
        else: u, z = P[:, ax[0]], P[:, ax[1]]
        d, i = blocks(u, z, w, h, s); c = fill(P, col) * (1 + (i - .5)[:, None] * 2 * var); c = mx(c, line, (1 - ss(.010, .022, d)) * .8); c = mx(c, light, np.exp(-((d - .035) / .012) ** 2) * .6)
        if rivets: uu, zz = (u / (w / 4)) % 1 - .5, (z / (h / 4)) % 1 - .5; c = mx(c, line, (np.hypot(uu * w / 4, zz * h / 4) < .016) * (d > .03) * (d < .09) * .7)
        c = mx(c, light, ss(.3, 1, N[:, 2]) * .25); return mx(c, line, ss(.2, 1, -N[:, 2]) * .25)
    return f
def cellp(P, u, v, pitch=.2, col='#1f4be0', col2='#4f8dff', line='#bfe0ff', seed=0):
    """solar cells"""
    a, b = (u / pitch) % 1, (v / pitch) % 1; i = B._h(np.stack([np.floor(u / pitch).astype(np.int64), np.floor(v / pitch).astype(np.int64), (u * 0).astype(np.int64)], 1), seed); c = mx(fill(P, col), col2, np.clip((a + b) * .5 + (i - .5) * .5, 0, 1) * .8); g_ = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)); c = mx(c, '#ffffff', np.exp(-(((a - b) - .15) / .05) ** 2) * .30); return mx(c, line, (g_ < .05) * .85)
def bakeface(P, N, L=(-.45, -.5, .74)): return np.clip(N @ unit(L), -1, 1)
def moveall(obs, M):
    for o in obs: xf(o.data, M)
    return obs
def inst(o, Ms):
    """a merged copy of o at every matrix"""
    r = []
    for M in Ms: me = o.data.copy(); xf(me, M); r.append(link(me, 'i'))
    bpy.data.objects.remove(o, do_unlink=True); return join('i', r)
def loc_(M): I = np.array(M.inverted()); return lambda P: (np.c_[P, np.ones(len(P))] @ I.T)[:, :3]

# ================================================================= build
def build(setname, builders, size=1024, spp=16, draft=False, dist=.8, gain=.82, shadow='#4a3fb8'):
    out = os.path.join(ROOT, 'art', 'build', 'sky'); os.makedirs(out, exist_ok=True); t0 = time.time(); reset(); st = {}
    for f in builders: asset(f.__name__); f(); st[f.__name__] = 0
    names = list(st); print('model', round(time.time() - t0, 1), 'parts', len(PARTS), flush=True)
    if not draft:
        for n in names: print(n, 'cull', cull2([p for p in PARTS if p.asset == n], ground=False, dist=dist, eps=.012), flush=True)
    PARTS[:] = [p for p in PARTS if len(p.lo.data.polygons)]
    for p in PARTS:
        if p.flat: wn(p.lo); wn(p.hi)
    pack(size, 2.4); fine = list(PARTS); R = raster(size, 2); print('packed', round(time.time() - t0, 1), flush=True); overlap_check(fine, R)
    white = bpy.data.materials.new('occ'); groups = []; gap = 60
    for k, n in enumerate(names):
        ps = [p for p in fine if p.asset == n]; off = Matrix.Translation((0, k * gap, 0))
        for p in ps:
            for M in p.clones: me = p.hi.data.copy(); xf(me, M); me.transform(off); o = link(me, 'occ'); o.data.materials.clear(); o.data.materials.append(white)
        for fl in (True, False):
            q = [p for p in ps if p.flat == fl]
            if not q: continue
            a, b = [], []
            for p in q:
                for src, dst in ((p.lo, a), (p.hi, b)): me = src.data.copy(); me.transform(off); dst.append(link(me, 'g'))
            groups.append(types.SimpleNamespace(lo=join('glo', a), hi=join('ghi', b), mirror=False, name='g', hiM=None))
    for p in fine: p.lo.hide_render = p.hi.hide_render = True; p.hi.hide_set(True); p.lo.hide_set(True)
    PARTS[:] = groups; old = toy.raster; toy.raster = lambda *a: {}; K = bake(size, spp, spp, ao_dist=1.6, extrude=.12); toy.raster = old; PARTS[:] = fine; K.update(R); K['ss'] = 2; print('baked', round(time.time() - t0, 1), flush=True)
    img, mask = compose(K, shadow=shadow, ao_gain=gain, light_gain=.42, edge_gain=.35); ids = K['id']; al = np.zeros(ids.shape + (1,), np.float32)
    for i, p in enumerate(fine):
        m = ids == i
        if not m.any(): continue
        P, N = K['pos'][m], K['nor'][m]; s = np.clip(p.shine(P, N) if callable(p.shine) else np.full(len(P), p.shine), 0, 1); g = getattr(p, 'gl', None); g = np.zeros(len(P)) if g is None else np.clip(g(P, N) if callable(g) else np.full(len(P), g), 0, 1); al[m, 0] = np.where(g > .02, .5 - .5 * g, 1 - .5 * s)
    s1, _ = down(al, ids >= 0, 2); alb = K['albedo']; gl = np.clip((.5 - s1) * 2, 0, 1); img = img * (1 - gl) + dilate(alb, mask) * gl    # what shines by itself has no baked shade
    a = dilate(s1, mask); save_png(np.concatenate([img, a], 2), out + '/%s.png' % setname); obs = []; mat = bpy.data.materials.new('atlas')
    for n in names:
        base = None; tot = 0
        for nd in [n] + [k for k, v in SPECS.items() if v.get('parent') == n]:
            cp = []
            for p in fine:
                if p.node != nd: continue
                Ms = [Matrix()] + p.clones
                for h in range(0, len(Ms), p.sew):
                    g_ = []
                    for M in Ms[h:h + p.sew]: me = p.lo.data.copy(); xf(me, M); me.materials.clear(); me.materials.append(mat); g_.append(link(me, 'c'))
                    cp.append(sew(join('c', g_), p.flat) if p.sew > 1 else g_[0])
            if not cp: continue
            o = join(nd, cp); tot += tris(o); M = SPECS[nd].get('M')
            if nd == n: base = o; bb = V([v.co for v in o.data.vertices]); box = [[round(float(x), 1) for x in bb.min(0)], [round(float(x), 1) for x in bb.max(0)]]
            else: o.data.transform(M.inverted()); o.matrix_world = M; o.parent = base
            obs.append(o)
        st[n] = tot; print('  %-14s %5d tris' % (n, tot), box, flush=True)
    for o in bpy.context.view_layer.objects: o.hide_set(False)
    sz = export(out + '/%s.glb' % setname, obs)[0]; print('TOTAL', sum(st.values()), 'tris, glb', sz, 'fill', round(float((R['id'] >= 0).mean()), 3), 'seconds', round(time.time() - t0, 1), flush=True)

#KITS
# ################################################################# 2. CLOUDS
def cloud_a():
    """a tall heap of cumulus"""
    Q = Puffs([(0, 0, .9, 1.35), (-1.5, .1, .7, 1.05), (1.55, 0, .62, .98), (-2.55, .1, .42, .62), (2.6, .1, .40, .60), (-.55, .1, 2.15, 1.10), (.75, .05, 1.95, .95), (.12, .1, 3.15, .82), (-1.15, .15, 1.85, .62), (0, -.75, .55, .85), (-1.1, -.55, .42, .66), (1.2, -.55, .40, .64), (.3, .8, .9, 1.0)], 13, 3)
    l, h = Q.mesh('cl', 1100, .085); put(l, cloudp(Q), flat=False, hi=h, uv='smart', shine=.16, ao=.55, lit=.7)
def cloud_b():
    """a long bank whose left end rolls up in a curl"""
    cur = [(-2.55 + math.cos(a) * r, -.12, .95 + math.sin(a) * r, .20 + .30 * t) for t, a, r in ((t, 4.9 - t * 6.6 + 1.2, .16 + .62 * t) for t in np.linspace(0, 1, 11))]
    Q = Puffs([(-1.5, .15, .45, .80), (-.5, .1, .75, .98), (.65, .1, .95, 1.12), (1.75, .1, .62, .88), (2.7, .1, .38, .58), (3.35, .1, .25, .36), (.1, -.5, .40, .72), (1.3, -.5, .38, .66), (.2, .3, 1.35, .72), (1.2, .25, 1.55, .62)], 11, 5); Q2 = Puffs([(-1.5, .15, .45, .80)] + cur, 0, 1); S = Puffs([(0, 0, 0, 1)], 0); S.C = np.vstack([Q.C, Q2.C]); S.R = np.r_[Q.R, Q2.R]
    l, h = S.mesh('cl', 1100, .075, 4); put(l, cloudp(S), flat=False, hi=h, uv='smart', shine=.16, ao=.55, lit=.7)
def cloud_c():
    """a small round one"""
    Q = Puffs([(0, 0, .55, .78), (-.85, 0, .40, .55), (.88, 0, .42, .58), (-1.45, .05, .25, .32), (1.5, .05, .25, .34), (.30, .05, 1.05, .52), (0, -.4, .35, .5)], 10, 8); l, h = Q.mesh('cl', 480, .06, 4); put(l, cloudp(Q), flat=False, hi=h, uv='smart', shine=.16, texel=1.1, ao=.55, lit=.7)

def tower(cx, cy, z0, r, h, roof, seed=0, win=(), seg=14, wall=('#fff1dc', '#d59a92', '#ffffff'), flagc=None, tile=(CORAL, '#a3174f', '#ffb3a8'), bat=True):
    """round tower: plinth, shaft with arched lit windows, corbel ring with teeth, curved cone roof, gold ball. win = [(angle in degrees, height, half width)]"""
    c = (cx, cy, z0); st = stones(*wall, .44, .22, seed); zt = z0 + h; M = T_(cx, cy, z0); f = r * 1.24
    def wp(P, N):
        a, q = around(P, c); z = P[:, 2] - z0; o = st(a * r, z, P); o = mx(o, wall[1], (1 - ss(0, h * .5, z)) * .22)
        for an, wz, w in win:
            u = arc_d(a, math.radians(an)) * r; d = archw(u, z - wz, w, w * 1.5); o = mx(o, '#ffd25e', edge(d - .045, .035)); o = mx(o, '#a5602c', edge(d - .005, .012)); g = inside(d); gl = mx(fill(P, '#ffb52e'), '#fff6b8', ss(.0, w * 2.6, z - wz)); gl = mx(gl, '#8a4a1e', np.maximum(np.abs(u) < .014, np.abs(z - wz - w * 1.3) < .014) * 1.); o = np.where(g[:, None] > .5, gl, o)
        z2 = z - h; o = mx(o, '#ffd25e', (np.abs(z2 - .02) < .035) * 1.); return mx(o, '#e08a7a', ((z2 > .05) & (z2 < .17) & (((a / TAU * 14) % 1) < .45)) * .7)
    def wg(P, N):
        a, q = around(P, c); z = P[:, 2] - z0; g = np.zeros(len(P))
        for an, wz, w in win: u = arc_d(a, math.radians(an)) * r; g = np.maximum(g, inside(archw(u, z - wz, w, w * 1.5)) * .95)
        return g
    pr = [(r * 1.14, 0), (r * 1.10, .16), (r, .24), (r * .97, h * .5), (r * .95, h - .06), (f, h + .16), (f, h + .40), (f * .82, h + .41), (f * .80, h + .22), (r * .6, h + .22)]
    put(lathe('tw', pr, seg, M), wp, wg, flat=False, shine=.22, ao=.8, lit=.6)
    if bat: n = 7; put(inst(beam('mer', (0, 0, 0), (0, 0, .20), r * .42, .13, up=(0, 1, 0), ch=.03)[0], [T_(cx, cy, zt + .38) @ R_('Z', 360 / n * k) @ T_(0, f * .92, 0) for k in range(n)]), lambda P, N: mx(fill(P, '#fff6e6'), wall[1], ss(.2, 1, -N[:, 2]) * .5), texel=.8, shine=.22, uv='keep')
    if roof:
        rr = f * (.80 if bat else 1.18); zz = zt + (.24 if bat else .05); put(lathe('rf', [(rr * .7, zz - z0 - .02), (rr * 1.08, zz - z0), (rr * 1.05, zz - z0 + .07), (rr * .80, zz - z0 + roof * .20), (rr * .50, zz - z0 + roof * .46), (rr * .24, zz - z0 + roof * .74), (.03, zz - z0 + roof)], seg, M), tilep((cx, cy, zz), rr, *tile, rows=.15, n=14), flat=False, shine=.42, texel=1.05)
        put(lathe('fin', [(.035, 0), (.05, .02), (.035, .10), (.085, .18), (.085, .25), (.03, .33), (.02, .52), (0, .56)], 7, T_(cx, cy, zz + roof - .06)), goldp(), flat=False, shine=.8, texel=.7)
        if flagc: put(flag('fl', (cx + .015, cy, zz + roof + .48), .62, .32, flagc), lambda P, N: mx(mx(fill(P, flagc), '#ffffff', edge(P[:, 2] - (zz + roof + .30), .035) * .9), '#3a1a60', ss(.3, 1, -N[:, 2]) * .3), texel=.8, shine=.3, nocull=True, uv='keep')

def castle():
    """the cloud castle: gate, five towers, a high keep"""
    Q = Puffs([(0, 0, .15, 1.5), (-1.6, 0, .05, 1.15), (1.6, 0, .05, 1.15), (-2.7, .1, -.05, .75), (2.7, .1, -.05, .75), (-.8, -1.35, -.12, .85), (.9, -1.4, -.12, .85), (0, 1.3, 0, 1.1), (-2.1, -1.0, -.15, .65), (2.1, -1.0, -.15, .65), (0, -.2, -.75, 1.0), (-1.1, 0, -.6, .8), (1.1, 0, -.6, .8)], 12, 4, up=-.9); l, h = Q.mesh('cl', 900, .09); put(l, cloudp(Q), flat=False, hi=h, uv='smart', shine=.16, ao=.7, lit=.7, texel=.8)
    tower(0, .25, .8, .98, 2.75, 0, 1, [(-90, .95, .17), (-50, 1.6, .13), (-130, 1.6, .13), (-90, 1.95, .17), (-10, 1.2, .13), (190, 1.2, .13)], 18); tower(0, .25, 3.6, .56, 1.05, 1.75, 2, [(-90, .36, .13), (-35, .36, .11), (-145, .36, .11), (90, .36, .11)], 13, flagc='#38d0ff', bat=False)
    for sx in (-1, 1):
        tower(sx * 1.95, -.75, .55, .50, 1.75, 1.35, 3 + sx, [(-90, .85, .12), (-90 + sx * 60, .85, .10)], 11, flagc='#ffd23a' if sx > 0 else '#ff7ad0'); tower(sx * 1.42, .95, .6, .42, 3.05, 1.45, 6 + sx, [(-90, 2.15, .11), (-90 + sx * 75, 1.7, .10)], 10, bat=False)
    # curtain walls with teeth, gate house, steps
    w1 = stones('#ffeedb', '#cf938f', '#ffffff', .46, .23, 9)
    for sx in (-1, 1):
        o, F = beam('cw', (sx * .62, -1.12, 1.15), (sx * 1.62, -.88, 1.15), 1.15, .30, up=(0, 1, 0), ch=.04); 
        put(o, lambda P, N: mx(w1(P[:, 0], P[:, 2], P), '#ffd25e', (np.abs(P[:, 2] - 1.60) < .03) * 1.), shine=.2, uv='smart'); put(inst(beam('m', (0, 0, 0), (0, 0, .18), .17, .14, up=(0, 1, 0), ch=.025)[0], [T_(sx * (.72 + k * .28), -1.10 + k * .068, 1.70) for k in range(4)]), '#fff6e6', texel=.7, shine=.2)
    O = [(-.66, 0), (-.66, 1.5), (-.52, 1.62), (-.30, 1.70), (0, 1.95), (.30, 1.70), (.52, 1.62), (.66, 1.5), (.66, 0)]
    def gp(P, N):
        x, z = P[:, 0], P[:, 2] - .55; c = w1(x, P[:, 2], P); d = archw(x, z - .22, .34, .52); front = N[:, 1] < -.5; k = inside(d) * front; pl = np.abs((x / .115) % 1 - .5); g = mx(mx(fill(P, '#b4552a'), '#e8893f', ss(.1, .4, pl) * .8), '#6a2618', (pl > .44) * 1.); g = mx(g, '#ffd25e', (np.abs((z % .34) - .17) < .03) * 1.); g = mx(g, '#7a3410', (np.abs(x) < .012) * 1.); c = np.where(k[:, None] > .5, g, c); c = mx(c, '#ffd25e', edge(d - .05, .045) * front); c = mx(c, '#b0642a', edge(d - .002, .012) * front)
        s = np.hypot(x, z - 1.42); c = mx(c, '#ff5470', (s < .15) * front); c = mx(c, '#fff2b0', (np.abs(s - .16) < .025) * front); return c
    put(board('gate', O, -1.62, -.85, .06, T_(0, 0, .55)), gp, shine=.25, texel=1.35, uv='keep'); put(tube('gt', [(-.74, -1.60, 2.06), (-.56, -1.60, 2.22), (-.30, -1.60, 2.32), (0, -1.60, 2.58), (.30, -1.60, 2.32), (.56, -1.60, 2.22), (.74, -1.60, 2.06)], .065, 6, 2)[0], goldp(1), flat=False, shine=.8, texel=.6)
    put(join('st', [beam('s', (-.55 + k * .05, -1.75 - k * .17, .70 - k * .10), (.55 - k * .05, -1.75 - k * .17, .70 - k * .10), .20, .14, up=(0, 0, 1), ch=.03)[0] for k in range(4)]), lambda P, N: mx(fill(P, '#ffe9c8'), '#ffffff', ss(.4, 1, N[:, 2]) * .6), texel=.7, shine=.25)

def spire():
    """a lonely tower on its own cloud, with a stair winding up"""
    Q = Puffs([(0, 0, 0, 1.05), (-1.05, .1, -.05, .72), (1.05, .05, -.05, .75), (0, -.7, -.15, .65), (-1.75, .1, -.1, .40), (1.8, .1, -.1, .42), (0, .7, 0, .7), (.2, 0, -.7, .7)], 11, 6, up=-.9); l, h = Q.mesh('cl', 520, .075); put(l, cloudp(Q), flat=False, hi=h, uv='smart', shine=.16, ao=.7, lit=.7, texel=.85)
    tower(0, 0, .55, .62, 3.0, 1.9, 21, [(-90, .35, .16), (-60, 1.15, .11), (-130, 1.55, .11), (-90, 2.2, .14), (-20, 2.2, .11), (200, 2.2, .11)], 14, flagc='#ffd23a', tile=('#2f9dff', '#1240b8', '#b6ecff'))
    S_t = [T_(0, 0, .75 + k * .155) @ R_('Z', -150 + k * 21) for k in range(15)]; put(inst(beam('s', (.55, 0, 0), (1.10, 0, 0), .34, .11, up=(0, 0, 1), ch=.025, taper=1.25)[0], S_t), lambda P, N: mx(fill(P, '#ffe2b8'), '#ffffff', ss(.4, 1, N[:, 2]) * .6), texel=.7, shine=.25, ao=.5)
    rl = [(math.cos(a) * 1.05, math.sin(a) * 1.05, z) for a, z in ((math.radians(-150 + k * 21), 1.12 + k * .155) for k in range(15))]; put(tube('rail', rl, .035, 5, 1)[0], goldp(2), flat=False, shine=.8, texel=.5, nocull=True)

def rainbow():
    """a moulded arch of five fat bands with a cloud at each foot"""
    cols = ['#ff4d6d', '#ff9a2e', '#ffe23a', '#3fdc6a', '#3aa8ff']; R0, W = 2.05, 1.25; n = 5
    f = lambda u, v: (lambda a, r: V([math.cos(a) * r, -.10 - .16 * abs(math.sin(math.pi * u * n)), math.sin(a) * r]))(math.pi * (1.03 - 1.06 * v), R0 + W * u)
    def p(P, N): r = np.hypot(P[:, 0], P[:, 2]); t = (r - R0) / W * n; i = np.clip(np.floor(t), 0, n - 1).astype(int); C = np.stack([hexc(c) for c in cols[::-1]]); c = C[i]; q = t - i; c = mx(c, '#ffffff', np.exp(-((q - .62) / .13) ** 2) * .50); return mx(c, c * c * .6, np.maximum(1 - ss(.02, .14, q), ss(.88, .98, q)) * .8)
    put(sheet('rb', f, 20, 16, .22, .4), p, flat=False, shine=.5, ao=.5, lit=.5, hisub=0)
    Q = Puffs([(x + sx, y, z, r) for sx in (-2.65, 2.65) for x, y, z, r in ((0, -.1, -.1, .72), (-.7, 0, -.2, .5), (.7, 0, -.2, .5), (.2, -.35, .25, .42), (-1.15, 0, -.25, .28), (1.15, 0, -.25, .28))], 9, 2); l, h = Q.mesh('cl', 700, .075); put(l, cloudp(Q), flat=False, hi=h, uv='smart', shine=.16, ao=.6, lit=.7)

def thunder():
    """a thunderhead: dark belly, bright flat anvil on top, fire in the folds"""
    Q = Puffs([(0, 0, .5, 1.25), (-1.4, .1, .35, .95), (1.45, .1, .30, .95), (-2.3, .1, .25, .55), (2.35, .1, .20, .55), (.1, 0, 1.9, 1.15), (-.7, .1, 1.5, .8), (.9, .1, 1.45, .75), (0, 0, 3.1, 1.0), (-1.2, 0, 3.75, .75), (1.2, 0, 3.75, .75), (-2.25, .1, 3.95, .52), (2.3, .1, 3.95, .52), (-3.0, .1, 4.05, .32), (3.1, .1, 4.05, .32), (0, 0, 4.05, .8), (0, -.6, .3, .8), (-.9, -.5, .2, .6)], 12, 7)
    def p(P, N): n, c = Q.field(P); z = P[:, 2]; a = mx(fill(P, '#3a3f9e'), '#7a86ea', ss(-.5, .6, n[:, 2])); a = mx(a, '#c9d4ff', ss(2.6, 4.1, z) * ss(-.3, .7, n[:, 2])); a = mx(a, '#ffffff', ss(3.6, 4.4, z) * ss(.0, .8, n[:, 2]) * .9); a = mx(a, '#24206e', ss(.10, .8, c) * .6 * (1 - ss(2.5, 4, z) * .6)); g = gl(P, N); return a * (1 - g[:, None]) + mx(fill(P, '#ff9a2e'), '#fff6a0', ss(.2, .8, g)) * g[:, None]
    def gl(P, N): n, c = Q.field(P); return ss(.32, .75, c) * ss(.45, .62, fbm(P * .75, 11, 2)) * (1 - ss(2.4, 3.4, P[:, 2])) * ss(-.9, .2, -n[:, 1]) 
    l, h = Q.mesh('cl', 1250, .09); put(l, p, gl, flat=False, hi=h, uv='smart', shine=.22, ao=.6, lit=.7)
def bolt():
    """a fat toy lightning bolt, origin at the top"""
    O = [(-.10, 0), (.62, 0), (.30, -1.05), (.86, -1.05), (.02, -2.35), (.42, -2.35), (-.62, -4.2), (-.30, -2.75), (-.78, -2.75), (-.36, -1.45), (-.86, -1.45)]
    put(board('b', O, -.20, .20, .11), lambda P, N: mx(mx(fill(P, '#ffd91f'), '#fffbd0', ss(.75, 1, -N[:, 1])), '#ff9a14', (np.abs(N[:, 1]) < .45) * .85), lambda P, N: .55 + .45 * ss(.7, 1, np.abs(N[:, 1])), texel=.8)
#END
SETS = {'sky1': [cloud_a, cloud_b, cloud_c, castle, spire, rainbow, thunder, bolt], 'sky2': [], 'sky3': []}
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['slim']: [slim(p) for p in a[1:]]
    else:
        size, spp = int(a[1]) if len(a) > 1 else 1024, int(a[2]) if len(a) > 2 else 8
        if a[0] in SETS: build(a[0], SETS[a[0]], size, spp)
        else: build('dev', [globals()[k] for k in a[0].split(',')], size, spp, draft=True)
