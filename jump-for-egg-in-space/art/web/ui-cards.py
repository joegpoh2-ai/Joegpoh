"""ui-cards.py - the 20 trail pictures: an egg tearing along with its trail behind it, one little world each.
   $PY art/web/ui-cards.py <scale .5 draft / 1 final> <samples> [names, comma separated]      raw PNGs go to art/build/ui/card_<n>.png
   node art/web/ui-pack.mjs cards                                                                packs them into assets/cards.webp"""
import sys, os, importlib.util, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location('uikit', HERE + '/ui-kit.py'); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
globals().update({k: getattr(K, k) for k in dir(K) if not k.startswith('__')})
OUT = os.environ.get('OUT', HERE + '/../build/ui'); os.makedirs(OUT, exist_ok=True)
S = float(sys.argv[1]) if len(sys.argv) > 1 else .5; SAMP = int(sys.argv[2]) if len(sys.argv) > 2 else 16; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
W, H = int(560 * S), int(820 * S); FW, FH = 5.12, 5.12 * 820 / 560; FONT = os.environ.get('FONT')
C, R, HH, TILT = (.8, -1.2, .4), 1.46, 1.84, 19                      # egg centre, half width, half height, lean
PATH = [(-4.2, .3, -.35), (-2.9, .3, -.62), (-1.7, .2, -.72), (-.55, .1, -.22), (.5, 0, .3)]
def flow(n=14, w0=.98, w1=.84, bend=0): return spline([(x, y, z + bend) for x, y, z in PATH], n)
def place(o): return put(o, C, (0, TILT, 0))
def at_egg(th, z, lift=0): p, n = on_egg(th, z, R, HH, .2, lift); M = Euler((0, math.radians(TILT), 0)).to_matrix(); return M @ p + Vector(C), M @ n
def ribbon(w=.95, d=.42, tip=.8, n=14, shape=None, twist=0, seg=40): return tube(flow(n), lambda t: w * (1 - (1 - tip) * t), d, seg=seg, shape=shape, twist=twist, name='trail', cap=False)
def along(t, off=0, y=0):
    """a point on the trail, t 0..1, off = up/down across it"""
    P = np.array(flow(20)); i = t * (len(P) - 1); a = int(min(i, len(P) - 2)); p = P[a] + (P[a + 1] - P[a]) * (i - a); T = P[min(a + 1, len(P) - 1)] - P[a]; T = T / np.linalg.norm(T); return Vector((p[0] - T[2] * off, p[1] + y, p[2] + T[0] * off)), Vector(T)

# ---------------------------------------------------------------- painted backgrounds (numpy, 0..1, y down)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); U, V = XX / W, YY / H
def grad(stops): p = [s[0] for s in stops]; c = np.array([hexf(s[1]) for s in stops]); return np.stack([np.interp(V, p, c[:, i]) for i in range(3)], -1)
def fbm(sc=3, oct=5, seed=0, sx=1, sy=1):
    rs = np.random.RandomState(seed); out = np.zeros((H, W)); amp = 1; tot = 0
    for o in range(oct):
        n = int(sc * 2 ** o) + 3; g = rs.rand(int(n * 1.6 * sy) + 3, int(n * sx) + 3); x, y = U * (n - 1) * sx, V * (n - 1) * 1.46 * sy; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - x0, y - y0; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        x0 = np.clip(x0, 0, g.shape[1] - 2); y0 = np.clip(y0, 0, g.shape[0] - 2); out += amp * ((g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx) * (1 - fy) + (g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx) * fy); tot += amp; amp *= .5
    return out / tot
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def halo(x, y, r, k=1.6): d = np.hypot((U - x) * W, (V - y) * H) / (r * W); return np.exp(-(d ** k) * 2)
def rays(x, y, n=14, seed=0, soft=.5): a = np.arctan2((V - y) * H, (U - x) * W); rs = np.random.RandomState(seed); o = np.zeros((H, W)); [o.__iadd__(rs.rand() * np.maximum(0, np.cos((a - rs.rand() * 6.28) * 1)) ** (60 + rs.rand() * 200)) for _ in range(n)]; return np.clip(o, 0, 1.4) * ss(.0, .3, np.hypot((U - x) * W, (V - y) * H) / W)
def add(b, col, m): return b + hexf(col) * m[..., None]
def scr(b, col, m): c = hexf(col) * np.clip(m, 0, 1)[..., None]; return 1 - (1 - np.clip(b, 0, 1)) * (1 - c)
def lay(b, col, m): return over(b, hexf(col), np.clip(m, 0, 1))
from PIL import ImageDraw
def draw(fn, ss_=3):
    im = Image.new('L', (W * ss_, H * ss_), 0); fn(ImageDraw.Draw(im), W * ss_, H * ss_); return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
def sparkle(x, y, r, thin=.12):
    """four-point shine with a hot centre"""
    def f(d, w, h): X, Y, q = x * w, y * h, r * w; d.polygon([(X, Y - q), (X + q * thin, Y - q * thin), (X + q, Y), (X + q * thin, Y + q * thin), (X, Y + q), (X - q * thin, Y + q * thin), (X - q, Y), (X - q * thin, Y - q * thin)], 255)
    return np.clip(draw(f) + .8 * halo(x, y, r * .45, 1.2), 0, 1)
def flake(x, y, r, rot=0):
    def f(d, w, h):
        X, Y, q, lw = x * w, y * h, r * w, max(2, int(r * w * .11))
        for i in range(6):
            a = math.radians(rot + i * 60); c, s = math.cos(a), math.sin(a); d.line([(X, Y), (X + c * q, Y + s * q)], 255, lw)
            for k in (.45, .72):
                for g in (50, -50): b = a + math.radians(g); L = q * .34 * (1.3 - k); d.line([(X + c * q * k, Y + s * q * k), (X + c * q * k + math.cos(b) * L, Y + s * q * k + math.sin(b) * L)], 255, lw)
    return draw(f)
def bolt2d(pts, w=.012, seed=0, jag=.03, br=3):
    rs = np.random.RandomState(seed)
    def f(d, WW, HH_):
        def run(a, b, n, lw):
            p = [a]; [p.append((a[0] + (b[0] - a[0]) * i / n + rs.randn() * jag, a[1] + (b[1] - a[1]) * i / n + rs.randn() * jag * .5)) for i in range(1, n)]; p.append(b)
            for i in range(n): q = lw * (1 - .7 * i / n); d.line([(p[i][0] * WW, p[i][1] * HH_), (p[i + 1][0] * WW, p[i + 1][1] * HH_)], 255, max(1, int(q * WW)))
            return p
        m = run(pts[0], pts[1], 9, w)
        for i in range(br): s = m[2 + i * 2 % 7]; run(s, (s[0] + rs.uniform(-.25, .25), s[1] + rs.uniform(.05, .16)), 4, w * .5)
    return draw(f)

# ---------------------------------------------------------------- the 12
def cloud():
    studio(W, H, FH, sky='#ffffff', ground='#7fa6f0', rim='#bcd8ff', key=.8, amb=.7)
    m = Mat('#ffffff', rough=.3, coat=1, sss=.2); q = m.warp(m.P(), 1.2, .9); m.to('Base Color', m.ramp(m.wave(q, .55, 2.5, dr='DIAGONAL'), [(.25, '#ffffff'), (.55, '#c6e0ff'), (.78, '#5fa4f5'), (.9, '#bfe0ff'), (.97, '#ffffff')])); give(place(egg(R, HH)), m.m)
    w = Mat('#ffffff', rough=.75, coat=0, sss=.35); n = w.n('NewGeometry').outputs['Normal']; w.to('Base Color', w.ramp(w.math('MULTIPLY_ADD', w.sep(n, 2), .5), [(.05, '#88aef2'), (.5, '#e4efff'), (.75, '#ffffff')]))
    for k in w.nt.nodes:
        if k.type == 'MATH': k.inputs[2].default_value = .5
    b = []
    for i in range(46): t = i / 45 * .93; p, _ = along(t, random.uniform(-.62, .62), random.uniform(-.25, .35)); b.append(ball(random.uniform(.34, .56) * (1.05 - .25 * t), p, 3))
    give(melt(b, .055, 4), w.m, 'trail'); b = [ball(r, (x, y, z), 3) for x, y, z, r in ((-.55, -2.3, -1.0, .42), (-.05, -2.5, -1.25, .5), (.55, -2.5, -1.2, .42), (-1.0, -2.1, -.72, .34), (.98, -2.4, -1.05, .3))]; give(melt(b, .05, 3), w.m, 'puff')
    for p, r in (((-1.35, -1.6, .95), .2), ((-1.95, -1.4, 1.35), .13), ((-2.1, -1.5, .5), .15)): give(ball(r, p, 4), w.m)
    def bg():
        b = grad([(0, '#0b3f9e'), (.3, '#2f8df0'), (.62, '#9fdcff'), (.82, '#4e9be8'), (1, '#173f8c')]); b = scr(b, '#ffffff', rays(.95, .1, 16, 3) * .35); f = fbm(3, 5, 4, 1, 2); b = lay(b, '#ffffff', ss(.5, .72, f) * ss(.2, .55, V) * (1 - ss(.7, .9, V)) * .8); return b
    return bg, dict(glow=('#ffffff', .5), sparks=[(.86, .2, .06), (.2, .36, .04), (.1, .28, .025)])

def ocean():
    studio(W, H, FH, sky='#eafcff', ground='#0a3aa0', rim='#7ffcff', key=1.1)
    def sea(k=1):
        m = Mat('#0a8fe0', rough=.08, coat=1); v = m.warp(m.P(), 1.3, .7); z = m.math('MULTIPLY_ADD', m.sep(v, 2), .28 * k); return m, v, z
    m, v, z = sea(); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH']; c = m.ramp(z, [(.05, '#0b2fb8'), (.4, '#0a86ee'), (.72, '#19d3f2'), (.95, '#a8fff0')]); w = m.ramp(m.wave(v, .5, 3, dr='Z', ds=1.4), [(.86, 0.), (.93, 1.)]); fo = m.ramp(m.vor(m.warp(v, 3, .25), 2.4, 'DISTANCE_TO_EDGE'), [(.0, 1.), (.07, 0.)]); c = m.mix(c, '#8ff6ff', m.math('MULTIPLY', fo, .5)); m.to('Base Color', m.mix(c, '#ffffff', w)); m.glow(c, .25); give(place(egg(R, HH)), m.m)
    m = Mat('#0a8fe0', rough=.06, coat=1); u = m.uv(1, 1); a = m.map(u, (6, .55, 1)); a = m.warp(a, 1.5, .45); s = m.noise(a, 1.6, 4, .6); c = m.ramp(s, [(.3, '#0a37c4'), (.48, '#0d86f0'), (.6, '#1fd2f5'), (.7, '#c4fff8'), (.76, '#ffffff')]); m.to('Base Color', c); m.glow(c, .2); m.to('Normal', m.bump(s, .5, .12)); give(ribbon(.98, .45, .85, shape=lambda a, t: 1 + .07 * math.sin(a * 25 + t * 9)), m.m, 'trail')
    f = toy('#ffffff', rough=.35); d = toy('#5fe6ff', rough=.04, emit='#2fb8ff', ek=.25); crest = []
    for i in range(26): t = i / 25 * .9; p, T = along(t, .92 - .12 * t + .1 * math.sin(i * 1.3), -.1); crest.append(ball(.13 + .1 * abs(math.sin(i * 2.1)), p, 3))
    give(melt(crest, .035, 3), f, 'foam')
    for i in range(11): p, T = along(random.uniform(.15, .8), random.choice((-1, 1)) * random.uniform(1.15, 1.75), -.6); give(ball(random.uniform(.07, .17), p, 4), d)
    give(ball(.3, (-1.25, -1.6, 1.28), 5), d); give(ball(.17, (-.72, -1.7, 1.86), 5), d)
    def bg():
        b = grad([(0, '#032a74'), (.35, '#0b74d8'), (.62, '#23d6ee'), (.85, '#0a6fb8'), (1, '#042a63')]); b = scr(b, '#b8fff6', rays(.55, -.15, 22, 5) * .5 * (1 - ss(.3, .9, V))); f = fbm(7, 2, 8, 1, 2.2); q = 1 - np.abs(f - .5) * 9; b = scr(b, '#9ffcff', np.clip(q, 0, 1) ** 2 * .4 * ss(.45, .7, V) * (1 - ss(.8, 1, V))); return b
    return bg, dict(glow=('#8ffcff', .55), sparks=[(.9, .22, .045), (.13, .6, .04)])

def cherry():
    studio(W, H, FH, sky='#fff3f6', ground='#8a0f3c', rim='#ff9ec8', key=1.05)
    m = Mat('#e0102c', rough=.12, coat=1); v = m.P(); z = m.math('MULTIPLY_ADD', m.sep(v, 2), .28); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH']; c = m.ramp(z, [(.0, '#7a0024'), (.35, '#d00a2c'), (.7, '#ff2f3f'), (1, '#ff6a5a')]); d = m.ramp(m.vor(m.P(), 2.3, 'F1', rnd=.7), [(.1, 1.), (.14, 0.)]); m.to('Base Color', m.mix(c, '#ffb0b8', d)); give(place(egg(R, HH)), m.m)
    st = toy('#7a9a2a'); lf = Mat('#4cc22e', rough=.3, coat=.8); x = lf.math('ABSOLUTE', lf.sep(lf.P(), 0)); lf.to('Base Color', lf.ramp(x, [(.02, '#c8f07a'), (.06, '#3fb32a')]))
    top, n = at_egg(0, .995); give(tube(spline([top - Vector((0, 0, .1)), top + Vector((.05, 0, .35)), top + Vector((.28, 0, .72)), top + Vector((.2, 0, .95))], 8), lambda t: .08 + .05 * t, seg=14), st)
    def leaf(p, rot, s): o = ball(1, sub=4); [setattr(v, 'co', Vector((v.co.x * .42 * (1 - .35 * v.co.z) * max(.02, 1 - abs(v.co.z) ** 3), v.co.y * .1 + .25 * v.co.z ** 2 * .5 - abs(v.co.x) * .18, v.co.z))) for v in o.data.vertices]; return give(put(o, p, rot, s), lf.m)
    leaf(top + Vector((-.55, -.15, .38)), (0, -62, 12), .72)
    m = Mat('#ff7fa8', rough=.12, coat=1); u = m.map(m.uv(), (7, .5, 1)); s = m.noise(m.warp(u, 1.2, .5), 1.7, 3); c = m.ramp(s, [(.3, '#c80a3a'), (.46, '#ff3c66'), (.58, '#ff9dbb'), (.68, '#fff0f4')]); m.to('Base Color', c); give(ribbon(.92, .4, .85), m.m, 'trail')
    ch = Mat('#e8112e', rough=.08, coat=1); z = ch.math('MULTIPLY_ADD', ch.sep(ch.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; ch.to('Base Color', ch.ramp(z, [(.05, '#8a001e'), (.6, '#ff2038'), (.95, '#ff6a5a')])); ch = ch.m
    def pair(x, y, z, s, g):
        T = Vector((x, y, z)); 
        for k, (dx, dz, r) in enumerate(((-.34, -.62, .33), (.3, -.74, .36))): o = ball(r * s, sub=5); [setattr(v.co, 'z', v.co.z - .22 * s * math.exp(-((v.co.x ** 2 + v.co.y ** 2) / (.02 * s * s))) * (v.co.z > 0)) for v in o.data.vertices]; give(put(o, (x + dx * s, y, z + dz * s)), ch, g + str(k)); give(tube(spline([T, T + Vector((dx * .8 * s, 0, -.2 * s)), T + Vector((dx * s, 0, (dz + r * .7) * s))], 7), .05 * s, seg=10), st, g + 'st')
        leaf(T + Vector((.3 * s, -.1, .12 * s)), (0, 62, 0), .46 * s)
    for i, (x, z, s) in enumerate(((-2.05, 1.55, .95), (-1.15, .62, .62), (-1.75, -.12, .8), (-.75, -.42, .6), (-2.3, -1.3, .72), (-1.25, -1.35, .8))): pair(x, -1.0 - .1 * i, z, s, 'c%d' % i)
    def bg():
        b = grad([(0, '#5a0730'), (.3, '#e0457f'), (.62, '#ffc3d8'), (.84, '#d94a80'), (1, '#560a30')]); b = scr(b, '#fff', rays(.7, .45, 20, 2) * .3); rs = np.random.RandomState(4)
        for i in range(16): x, y, r = rs.rand(), rs.uniform(.12, .95), rs.uniform(.012, .035); b = lay(b, '#ffe9f1', np.clip(1.5 - np.hypot((U - x) * W * (1 + .5 * (i % 2)), (V - y) * H + (U - x) * W * .5) / (r * W) * 1.2, 0, 1) * .8)
        return b
    return bg, dict(glow=('#fff0f5', .5), sparks=[(.88, .26, .05)])

def lava():
    studio(W, H, FH, sky='#ffd9a8', ground='#ff3a00', rim='#ff7a2a', key=.7, rimk=1.3, amb=.55)
    def rock(sc, w=.05): m = Mat('#2a1418', rough=.55, coat=.25); v = m.warp(m.P(), 2.2, .22); e = m.vor(v, sc, 'DISTANCE_TO_EDGE'); g = m.ramp(e, [(0, 1.), (w, .9), (w * 2.4, 0.)]); c = m.ramp(e, [(0, '#ffd02a'), (w * .5, '#ff8a0c'), (w * 1.2, '#ff3a06'), (w * 2.2, '#8a0604')]); m.to('Emission Color', c); m.to('Emission Strength', m.math('MULTIPLY', g, 1.05)); n = m.noise(m.P(), 7, 4); m.to('Base Color', m.ramp(n, [(.3, '#1a0b12'), (.7, '#54262a')])); m.to('Normal', m.bump(m.ramp(e, [(w, 0.), (w * 3.4, 1.)]), 1, .22)); return m.m
    give(place(egg(R, HH, wob=lambda P: .035 * np.sin(P[:, 0] * 5 + P[:, 2] * 3) * np.sin(P[:, 2] * 4 + P[:, 1] * 4))), rock(1.05, .05))
    m = Mat('#ff5a10', rough=.3, coat=.6); u = m.warp(m.map(m.uv(), (5, .7, 1)), 1.6, .5); s = m.noise(u, 1.7, 4); c = m.ramp(s, [(.34, '#2a0b10'), (.42, '#c81a08'), (.5, '#ff5a0c'), (.62, '#ffa814'), (.72, '#ffe45a')]); m.to('Base Color', c); m.glow(c, .75); m.to('Normal', m.bump(s, -.6, .15)); give(ribbon(.92, .45, .85, shape=lambda a, t: 1 + .06 * math.sin(a * 19 + t * 14)), m.m, 'trail')
    rk = rock(2.2, .05)
    for i, (t, o, r) in enumerate([(.2, .75, .26), (.42, -.7, .22), (.6, .82, .2), (.1, -.5, .24), (.36, 1.25, .13), (.55, -1.2, .12), (.75, 1.3, .15)]): p, _ = along(t, o, -.7); b = ball(r, sub=2); put(b, p, (i * 40, i * 70, 0), (1.2, 1, .85)); smooth(b, False); give(b, rk)
    dr = toy('#ff7a14', emit='#ff8a10', ek=.9)
    for i in range(9): p, _ = along(.08 + i * .095, (-1) ** i * (1.15 + .5 * (i * .37 % 1)), -.5); give(ball(.04 + .05 * (i * .61 % 1), p, 3), dr)
    def bg():
        b = grad([(0, '#1a0208'), (.35, '#7a0b0a'), (.62, '#f2500c'), (.82, '#8a1a06'), (1, '#1d0306')]); f = fbm(3, 5, 11, 1, 1.6); b = scr(b, '#ffb23a', ss(.52, .8, f) * .6 * ss(.25, .6, V)); b = scr(b, '#ff7a20', halo(.35, .62, .6) * .6); b = np.clip(b, 0, 1) * (1 - .6 * ss(.55, .75, 1 - f)[..., None] * (1 - ss(.3, .7, V))[..., None]); return b
    return bg, dict(glow=('#ff8a1c', 1.0), sparks=[], embers=('#ffd27a', 34), bloom=.4)

def frost():
    studio(W, H, FH, sky='#ffffff', ground='#1f6fe0', rim='#b8f4ff', key=1.0, amb=.7)
    def ice(a='#dffaff', b='#38b2f5', c='#1a62dc'): m = Mat(a, rough=.1, coat=1); n = m.noise(m.P(), 1.6, 5, .6, 1.2); k = m.ramp(n, [(.3, c), (.48, b), (.6, a), (.72, '#ffffff')]); e = m.ramp(m.vor(m.warp(m.P(), 2, .3), 1.7, 'DISTANCE_TO_EDGE'), [(0, 1.), (.035, 0.)]); k = m.mix(k, '#ffffff', m.math('MULTIPLY', e, .8)); m.to('Base Color', k); m.glow(k, .22); return m.m
    e = egg(R, HH, seg=16, rings=11); m = e.modifiers.new('d', 'DECIMATE'); m.ratio = .62; apply_mods(e); smooth(e, False); bev(e, .035, 2, 5); smooth(e, False); give(place(e), ice())
    cr = ice('#f2fdff', '#7fd8fb', '#3a9bf0')
    for th, z, r, L in [(-150, .55, .2, .78), (-168, .1, .15, .55), (-20, .8, .17, .62), (15, .35, .2, .72), (-5, -.3, .14, .5), (-115, .9, .16, .66), (-175, -.45, .2, .62), (-120, -.72, .13, .42), (-60, .93, .1, .36), (8, -.75, .16, .5)]: p, n = at_egg(th, z); give(spike(p, n + Vector((0, .15, 0)), r, L), cr)
    m = Mat('#aef0ff', rough=.1, coat=1); u = m.warp(m.map(m.uv(), (5, .6, 1)), 2, .35); s = m.noise(u, 1.8, 4); c = m.ramp(s, [(.32, '#1c6cf0'), (.46, '#38baff'), (.58, '#b8f4ff'), (.67, '#ffffff')]); m.to('Base Color', c); m.glow(c, .2); give(ribbon(.72, .4, .9), m.m, 'trail')
    for i in range(24): t = i / 23 * .82; s = 1 if i % 2 else -1; p, T = along(t, s * random.uniform(.42, .62), random.uniform(-.3, .1)); n = Vector((T[2] * -s * .8 - T[0] * .9, random.uniform(-.3, .1), T[0] * s * .8 - T[2] * .5)); give(spike(p, n, random.uniform(.12, .2), random.uniform(.5, .95)), cr)
    def bg():
        b = grad([(0, '#0a3f94'), (.3, '#2fa2ee'), (.6, '#d6fbff'), (.82, '#5fb4ea'), (1, '#123f80')]); b = scr(b, '#ffffff', rays(.7, .4, 18, 9) * .3)
        for x, y, r, a in ((.2, .24, .085, 10), (.9, .19, .06, 25), (.08, .4, .04, 0), (.42, .2, .035, 15), (.88, .7, .05, 5), (.1, .86, .06, 20), (.6, .92, .04, 0)): b = lay(b, '#ffffff', flake(x, y, r, a) * .95)
        return b
    return bg, dict(glow=('#ffffff', .75), sparks=[(.82, .3, .05), (.3, .47, .035)])

def storm():
    studio(W, H, FH, sky='#d8e2ff', ground='#241a6a', rim='#8f7dff', key=.85, rimk=1.4)
    def boltmat(k=2.2): return toy('#ffd21a', rough=.2, emit='#ffc40a', ek=k * .35)
    m = Mat('#3a3f8a', rough=.2, coat=1); v = m.warp(m.P(), 1.4, .8); s = m.noise(v, 1.2, 5, .6); c = m.ramp(s, [(.3, '#191650'), (.5, '#3b3fa4'), (.62, '#7a86e0'), (.74, '#d5dcff')]); e = m.vor(m.warp(m.P(), 2.4, .5), 1.1, 'DISTANCE_TO_EDGE'); g = m.ramp(e, [(0, 1.), (.018, 1.), (.04, 0.)]); hc = m.ramp(e, [(0, '#ffee5a'), (.014, '#ffd000'), (.045, '#ff7a00')]); m.to('Base Color', c); m.to('Emission Color', hc); m.to('Emission Strength', m.math('MULTIPLY', g, 1.0)); give(place(egg(R, HH)), m.m)
    w = Mat('#4a4f9e', rough=.8, coat=0); n = w.n('NewGeometry').outputs['Normal']; k = w.math('MULTIPLY_ADD', w.sep(n, 2), .5); [setattr(q.inputs[2], 'default_value', .5) for q in w.nt.nodes if q.type == 'MATH']; w.to('Base Color', w.ramp(k, [(.0, '#1c1858'), (.5, '#5058b8'), (.95, '#b5c0ff')])); b = []
    for i in range(44): t = i / 43 * .9; p, _ = along(t, random.uniform(-.55, .55), random.uniform(0, .4)); b.append(ball(random.uniform(.32, .52), p, 3))
    give(melt(b, .055, 4), w.m, 'trail')
    def zig(path, w, y, g):
        P = [np.array(p) for p in path]; L, Rr = [], []; n = len(P)
        for i, p in enumerate(P): a = P[max(0, i - 1)]; b = P[min(n - 1, i + 1)]; T = b - a; T = T / np.linalg.norm(T); N = np.array([-T[1], T[0]]); k = w * (1 - (i / (n - 1)) * .85) if i else w * .2; L.append(tuple(p + N * k)); Rr.append(tuple(p - N * k))
        return give(plate(L + Rr[::-1], .18, .05, 3, c=(0, y, 0)), boltmat(), g)
    zig([(-2.75, .05), (-2.1, -.35), (-2.25, -.62), (-1.45, -.75), (-1.6, -1.05), (-.75, -.95), (-.85, -.55), (-.1, -.45)][::-1], .17, -1.0, 'z1'); zig([(-2.7, -1.35), (-2.2, -1.12), (-2.15, -1.4), (-1.5, -1.42), (-1.45, -1.7), (-.9, -1.55)], .1, -1.1, 'z2'); zig([(-1.75, .5), (-1.45, .12), (-1.2, .3), (-.75, -.05), (-.6, .15)], .1, -1.0, 'z3')
    b = plate([(.1, 1.0), (-.55, -.12), (-.1, -.12), (-.35, -1.0), (.55, .22), (.08, .22), (.5, 1.0)], .3, .07, 4); p, n = at_egg(-128, .82); give(put(b, (-.55, -1.9, 2.25), (0, -14, 0), .55), boltmat(), 'big')
    def bg():
        b = grad([(0, '#06042c'), (.35, '#2a1a86'), (.62, '#7a4ff0'), (.84, '#2c1880'), (1, '#07042a')]); f = fbm(3, 5, 7, 1, 1.8); b = np.clip(b, 0, 1) * (1 - .75 * ss(.45, .7, f)[..., None] * (1 - ss(.15, .5, V))[..., None]); b = scr(b, '#c8a8ff', ss(.5, .75, f) * ss(.3, .7, V) * .4); g = bolt2d([(.12, .14), (.32, .5)], .014, 5) + bolt2d([(.95, .12), (.8, .4)], .01, 9); b = scr(b, '#9a7cff', blur(np.clip(g, 0, 1), 9 * S) * 1.6); return scr(b, '#fff8c8', g)
    return bg, dict(glow=('#a88cff', .8), sparks=[(.33, .74, .04), (.93, .3, .035)], bloom=.35)

def gold():
    studio(W, H, FH, sky='#fff6d8', ground='#9a4a00', rim='#ffcf5a', key=1.0, amb=.65)
    def g(col='#ffb412', r=.16): m = Mat(col, rough=r, metal=.75, coat=1); m.glow('#ff9a00', .14); return m
    m = g(); z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .28); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH']; m.to('Base Color', m.ramp(z, [(.05, '#c24e00'), (.4, '#ff9a08'), (.68, '#ffcf2e'), (.95, '#fff0a0')])); m.glow('#ffa800', .2); give(place(egg(R, HH)), m.m, 'egg'); m2 = g('#ffd34a', .12).m
    M = Euler((0, math.radians(TILT), 0)).to_matrix().to_4x4()
    def band(z, w=.09):
        pts = [on_egg(a, z + w * math.sin(math.radians(a * 7)) * 1.0, R, HH, .2, .02)[0] for a in range(0, 360, 4)]; o = tube(pts, .062, seg=12, closed=True); o.data.transform(Matrix.Translation(C) @ M); give(o, m2, 'egg2')
    band(.5); band(-.38)
    for i, th in enumerate(range(-170, 0, 34)): p, n = at_egg(th, .06, .03); o = plate(rnd(starpts(.25, .52), .05), .1, .035, 3); rot = (-n).to_track_quat('Y', 'Z').to_matrix().to_4x4(); o.data.transform(Matrix.Translation(p) @ rot); give(o, m2, 's%d' % i)
    m = Mat('#ffb412', rough=.1, metal=.55, coat=1); u = m.warp(m.map(m.uv(), (6, .5, 1)), 1.4, .5); s = m.noise(u, 1.6, 3); c = m.ramp(s, [(.32, '#c25a00'), (.46, '#ff9d08'), (.58, '#ffd23a'), (.68, '#fff6c4')]); m.to('Base Color', c); m.glow(c, .28); m.to('Normal', m.bump(s, .5, .15)); give(ribbon(.9, .42, .85, shape=lambda a, t: 1 + .05 * math.sin(a * 25 + t * 12)), m.m, 'trail')
    for i, (t, o, s) in enumerate([(.13, .62, .3), (.33, -.25, .27), (.5, .5, .24), (.2, -.62, .22), (.62, -.55, .22), (.16, 1.5, .24), (.42, 1.75, .17), (.36, -1.35, .16), (.1, -1.2, .12)]): p, _ = along(t, o, -.75); b = plate(rnd(starpts(1, .52), .15), .42, .14, 4); give(put(b, p, (12 + i * 17 % 30, i * 37, i * 23 % 40 - 20), s), m2)
    def bg():
        b = grad([(0, '#6a3200'), (.3, '#f09a08'), (.6, '#ffe67a'), (.82, '#e07a06'), (1, '#5a2400')]); b = scr(b, '#fff6c0', rays(.66, .46, 26, 6) * .55); return b
    return bg, dict(glow=('#fff6b0', .8), sparks=[(.86, .27, .085), (.48, .56, .055), (.16, .52, .05), (.72, .62, .04)])

BOW = ['#ff2436', '#ff8a14', '#ffdc1e', '#35d84a', '#1fb4ff', '#6a4cff', '#e043e8']
def rainbow():
    studio(W, H, FH, sky='#ffffff', ground='#5a4ae0', rim='#ffc0f4', key=1.05, amb=.65)
    m = Mat('#ffffff', rough=.1, coat=1); v = m.warp(m.map(m.P(), rot=(0, 32, 0)), .8, .55, 1); z = m.math('MULTIPLY_ADD', m.sep(v, 2), .3); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH']; st = [(i / 7 + .005, c) for i, c in enumerate(BOW[::-1])]; m.to('Base Color', m.ramp(z, [(.0, BOW[6])] + [(.07 + i * .135, c) for i, c in enumerate(BOW[::-1])], 'EASE')); give(place(egg(R, HH)), m.m)
    for i, c in enumerate(BOW):
        o = .78 - i * .26; P = [along(t, o * (1.05 - .12 * t), -.12 * math.cos((i - 3) * .5))[0] for t in np.linspace(0, .93, 40)]; mt = toy(c, rough=.1, coat=1, emit=c, ek=.12); give(tube(P, .158, seg=20, cap=False), mt)
    w = toy('#ffffff', rough=.5, coat=.3)
    for g, L in (('c1', [(-2.6, -1.4, -1.55, .5), (-2.0, -1.5, -1.75, .42), (-1.5, -1.4, -1.6, .34), (-2.3, -1.3, -1.25, .36)]), ('c2', [(1.75, -2.4, -1.3, .36), (2.2, -2.4, -1.15, .45), (2.6, -2.4, -1.3, .4)])): give(melt([ball(r, (x, y, z), 3) for x, y, z, r in L], .04, 3), w, g)
    for i, (x, z, s) in enumerate([(-1.5, .95, .2), (-2.05, 1.45, .15), (-.7, 1.75, .17)]): b = plate(rnd(starpts(1, .55), .2), .5, .16, 4); give(put(b, (x, -1.4, z), (0, 20 * i, 15), s), toy([BOW[2], BOW[6], BOW[4]][i], rough=.15))
    def bg():
        b = grad([(0, '#0a5a98'), (.3, '#1fc4f4'), (.6, '#c6b4ff'), (.82, '#e866d8'), (1, '#5a1670')]); b = scr(b, '#ffffff', rays(.7, .45, 20, 12) * .4); return b
    return bg, dict(glow=('#ffffff', .65), sparks=[(.88, .24, .055), (.3, .42, .04), (.1, .62, .035)])

def galaxy():
    studio(W, H, FH, sky='#cfd4ff', ground='#4a12a0', rim='#ff6af0', key=.95, rimk=1.6, amb=.6)
    def neb(m, v, sc=1.0): a = m.noise(m.warp(v, .9 * sc, 1.1, 4), .9 * sc, 5, .62); c = m.ramp(a, [(.3, '#0d0640'), (.43, '#2a16a8'), (.52, '#7a22e0'), (.6, '#ff3ec8'), (.68, '#ffb0f0'), (.76, '#ffffff')]); st = m.ramp(m.vor(v, 9 * sc, 'F1'), [(.035, 1.), (.075, 0.)]); pick = m.ramp(m.noise(v, 4 * sc, 1), [(.5, 0.), (.56, 1.)]); st = m.math('MULTIPLY', st, pick); c = m.mix(c, '#ffffff', st); m.to('Base Color', c); m.glow(c, .6)
    m = Mat('#2a16a8', rough=.08, coat=1); neb(m, m.P()); give(place(egg(R, HH)), m.m)
    r = Mat('#ffd27a', rough=.25, coat=1); q = r.n('VectorMath', {'operation': 'LENGTH'}, _0=r.P()).outputs[1]; r.to('Base Color', r.ramp(r.wave(r.map(r.uv(1, 1), (26, 0, 1)), 1, 0), [(.2, '#ff8ad8'), (.5, '#ffe28a'), (.8, '#fff8d8')])); r.glow('#ff9ad0', .15)
    P = [(math.cos(a) * 1.98, math.sin(a) * 1.98, 0) for a in np.linspace(0, 2 * math.pi, 97)[:-1]]; o = tube(P, .24, .035, seg=16, closed=True, up=(0, 0, 1)); give(put(o, (C[0], C[1], C[2] - .3), (15, 0, 0)), r.m); put(o, (0, 0, 0)); M = Matrix.Translation(Vector(C)) @ Euler((0, math.radians(-33), 0)).to_matrix().to_4x4() @ Matrix.Translation(-Vector(C)); o.data.transform(M)
    m = Mat('#2a16a8', rough=.1, coat=1); neb(m, m.warp(m.map(m.uv(), (4, .55, 1)), 1.2, .4), 1.1); give(ribbon(.9, .42, .85), m.m, 'trail')
    def planet(p, r, a, b, ring=False):
        m = Mat(a, rough=.25, coat=.8); m.to('Base Color', m.ramp(m.wave(m.warp(m.P(), 3, .2), 1.2 / r, 1.5, dr='Z'), [(.3, a), (.6, b)])); give(ball(r, p, 5), m.m)
        if ring: o = torus(r * 1.6, r * .16); put(o, p, (68, 18, 0)); give(o, toy('#ffe08a'))
    planet((-1.75, -1.1, .15), .3, '#ff8a3c', '#ffd27a', True); planet((-2.2, -1.1, -1.15), .2, '#2fd6e8', '#b0fff2'); planet((-.75, -1.2, -1.2), .16, '#ff5fb0', '#ffc0e8')
    def bg():
        b = grad([(0, '#05021c'), (.35, '#250a70'), (.62, '#6a1ad0'), (.84, '#24086a'), (1, '#05021a')]); f = fbm(2.5, 6, 21); b = scr(b, '#ff3ec8', ss(.5, .78, f) * .55); b = scr(b, '#2f7dff', ss(.5, .8, fbm(3, 5, 33)) * .5); rs = np.random.RandomState(3)
        for i in range(90): b = scr(b, '#ffffff', halo(rs.rand(), rs.rand(), rs.uniform(.003, .009), 1.4) * rs.uniform(.4, 1.3))
        return b
    return bg, dict(glow=('#d86aff', .8), sparks=[(.24, .2, .045), (.9, .2, .035), (.09, .4, .03), (.76, .31, .05)], bloom=.25)

def neon():
    studio(W, H, FH, sky='#6a7ab8', ground='#1a0a44', rim='#ff2ad0', key=.55, rimk=1.6, amb=.35)
    give(place(egg(R, HH)), toy('#0c0a26', rough=.08, coat=1), 'egg'); cy, pk, ye = [toy(c, emit=c, ek=k) for c, k in (('#12e6ff', 1.0), ('#ff2ac4', 1.15), ('#fff23a', .9))]
    M = Matrix.Translation(C) @ Euler((0, math.radians(TILT), 0)).to_matrix().to_4x4()
    def ring(f, mt, r=.042, closed=True, n=121): pts = [f(i / (n - 1)) for i in range(n - (1 if closed else 0))]; o = tube([on_egg(a, z, R, HH, .2, .03)[0] for a, z in pts], r, seg=10, closed=closed); o.data.transform(M); give(o, mt, '')
    ring(lambda t: (t * 360, .56), cy); ring(lambda t: (t * 360, -.52), cy); ring(lambda t: (t * 360, .84), pk); ring(lambda t: (t * 360, -.82), pk)
    ring(lambda t: (t * 360, .02 + .34 * (2 / math.pi) * math.asin(math.sin(t * 2 * math.pi * 7))), pk, .06); ring(lambda t: (t * 360, .02 + .34 * (2 / math.pi) * math.asin(math.sin(t * 2 * math.pi * 7 + 1.7))), ye, .035)
    for i, (mt, ph, am, r) in enumerate([(cy, 0, .66, .13), (pk, math.pi, .66, .13), (ye, math.pi / 2, .4, .08)]):
        P = [along(t, am * math.sin(t * 11 + ph) * (1.08 - .2 * t), -.35 * math.cos(t * 11 + ph))[0] for t in np.linspace(0, .97, 110)]; give(tube(P, r, seg=12, cap=False), mt, '')
    def bg():
        b = grad([(0, '#05031c'), (.38, '#1c0a56'), (.6, '#c01a9c'), (.645, '#ff5fd0'), (.655, '#12063a'), (1, '#060218')]); hz = .652; y = np.maximum(V - hz, 1e-4); gx = np.abs(((U - .5) / (y * 3.0 + .06) * 1.6) % 1 - .5); gy = np.abs((.35 / (y + .03)) % 1 - .5); m = (ss(.44, .5, gx) + ss(.43, .5, gy)) * (V > hz) * (1 - ss(.75, 1.05, V) * .5); b = scr(b, '#18e8ff', m * .55); sun = np.hypot((U - .26) * W, (V - .5) * H) / (W * .23); cut_ = ((V - .42) * 42 % 1 > .32 * ss(.42, .62, V) + .0); b = over(b, grad([(.38, '#ffe23a'), (.62, '#ff2a9c')]), (np.clip((1 - sun) * 60, 0, 1) * cut_ * (V < hz))[..., None][..., 0]); b = scr(b, '#ff4ad0', halo(.26, .52, .34) * .35); rs = np.random.RandomState(6)
        for i in range(40): b = scr(b, '#c8f4ff', halo(rs.rand(), rs.rand() * .45, rs.uniform(.003, .007), 1.4) * .9)
        return b
    return bg, dict(glow=('#ff2ac4', .7), sparks=[(.84, .29, .05)], bloom=.55)

def candy():
    studio(W, H, FH, sky='#ffffff', ground='#ff8ad0', rim='#ffe0a8', key=1.0, amb=.7)
    m = Mat('#ffffff', rough=.1, coat=1); g = m.P(); an = m.math('ARCTAN2', m.sep(g, 1), m.sep(g, 0)); w = m.math('SINE', m.math('ADD', m.math('MULTIPLY', an, 7), m.math('MULTIPLY', m.sep(g, 2), 3.4))); m.to('Base Color', m.ramp(m.math('MULTIPLY_ADD', w, .5), [(.0, '#ff3f9a'), (.44, '#ff6ab4'), (.5, '#ffffff'), (1, '#fff4fa')])); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH' and q.operation == 'MULTIPLY_ADD']; give(place(egg(R, HH)), m.m)
    ic = egg(R * 1.045, HH * 1.03, seg=160, rings=110); bm = bmesh.new(); bm.from_mesh(ic.data); dead = [v for v in bm.verts if v.co.z < HH * (.34 + .17 * math.sin(math.atan2(v.co.y, v.co.x) * 6 + 1.0) + .08 * math.sin(math.atan2(v.co.y, v.co.x) * 11))]; bmesh.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(ic.data); bm.free(); q = ic.modifiers.new('s', 'SOLIDIFY'); q.thickness = .12; q.offset = 1; q = ic.modifiers.new('m', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .035; q = ic.modifiers.new('k', 'SMOOTH'); q.iterations = 10; apply_mods(ic); smooth(ic); give(place(ic), toy('#48e0d2', rough=.12, coat=1))
    sc = [toy(c, rough=.2) for c in ('#ffde2e', '#ff4a8a', '#ffffff', '#7a5cff', '#ff8a2a')]
    for i in range(30):
        th, z = random.uniform(-172, -8), random.uniform(.55, .96); p, n = at_egg(th, z, .2); o = tube([(-.09, 0, 0), (.09, 0, 0)], .042, seg=10); o.data.transform(Matrix.Translation(p) @ n.to_track_quat('Y', 'Z').to_matrix().to_4x4() @ Matrix.Rotation(random.uniform(0, 3.1), 4, 'Y')); give(o, sc[i % 5], '')
    m = Mat('#ffffff', rough=.1, coat=1); u = m.n('TexCoord').outputs['UV']; f = m.math('FRACT', m.math('ADD', m.math('MULTIPLY', m.sep(u, 0), 3), m.math('MULTIPLY', m.sep(u, 1), .95))); m.to('Base Color', m.ramp(f, [(0, '#ff3f9a'), (.3, '#ffffff'), (.5, '#ffd63a'), (.64, '#ffffff'), (.84, '#35d6c8'), (.985, '#ff3f9a')], 'CONSTANT')); give(tube(flow(18), lambda t: .8 - .1 * t, .6, seg=60, cap=False, shape=lambda a, t: 1 + .09 * math.cos(a * 2 * math.pi * 3 + t * 0), twist=9), m.m, 'trail')
    for i, (t, o, s) in enumerate([(.16, 1.2, .24), (.4, 1.35, .2), (.3, -1.3, .22), (.56, -1.25, .18), (.62, 1.75, .15)]): p, _ = along(t, o, -.7); g = ball(1, sub=5); [setattr(v.co, 'z', max(v.co.z, -.45)) for v in g.data.vertices]; give(put(g, p, (0, i * 50, 0), s), sc[i % 5])
    def bg():
        b = grad([(0, '#8a1a78'), (.3, '#ff7ac0'), (.6, '#fff0b8'), (.82, '#ff8ab8'), (1, '#7a1a6a')]); a = np.arctan2((V - .46) * H, (U - .68) * W); b = lay(b, '#ffffff', ss(-.12, .12, np.sin(a * 11)) * .28); rs = np.random.RandomState(8)
        for i in range(26): x, y, r = rs.rand(), rs.rand(), rs.uniform(.008, .02); b = lay(b, ['#ffe23a', '#48e0d2', '#ffffff', '#ff4a8a'][i % 4], np.clip((1 - np.hypot((U - x) * W, (V - y) * H) / (r * W)) * 6, 0, 1) * .9)
        return b
    return bg, dict(glow=('#ffffff', .7), sparks=[(.87, .3, .045), (.2, .5, .035)])

def secret():
    studio(W, H, FH, sky='#4a3a8a', ground='#150830', rim='#a83aff', key=.35, rimk=2.2, amb=.25)
    def dark(k=1.4, b=.28): m = Mat('#05020c', rough=.1, coat=1); f = m.math('POWER', m.rim(b), 2.2); m.to('Emission Color', m.ramp(f, [(0, '#1a0440'), (.4, '#7a1aff'), (.9, '#f0a8ff')])); m.to('Emission Strength', m.math('MULTIPLY', f, k * 2)); return m
    give(place(egg(R, HH)), dark(1.5).m); m = dark(1.0); u = m.warp(m.map(m.uv(), (6, .5, 1)), 1.2, .5); s = m.ramp(m.noise(u, 1.5, 3), [(.53, 0.), (.56, 1.), (.59, 0.)]); f = m.math('ADD', m.math('MULTIPLY', m.math('POWER', m.rim(.3), 2.2), 2), m.math('MULTIPLY', s, 1.2)); m.to('Emission Color', '#9a2aff'); m.to('Emission Strength', f); give(ribbon(.92, .42, .85), m.m, 'trail')
    gd = Mat('#ffb818', rough=.14, metal=.5, coat=1); gd.glow('#ff9a00', .55); gd = gd.m
    q = text('?', 2.7, .5, .09, FONT, off=-.06); give(put(q, (C[0] - .06, -3.0, C[2] - .16), (0, 10, -10)), gd, 'q'); bpy.data.lights[0].energy *= 1
    for x, z, s, a in ((-1.55, 1.15, .62, -22), (-2.05, -1.35, .42, 20)): q = text('?', 1.6 * s, .3 * s, .05 * s, FONT, off=-.035 * s); give(put(q, (x, -1.9, z), (0, a, 0)), gd, 'q%s' % x)
    def bg():
        b = grad([(0, '#020108'), (.4, '#1a0638'), (.62, '#4a1290'), (.84, '#13042c'), (1, '#020106')]); f = fbm(3, 5, 13); b = scr(b, '#8a2aff', ss(.5, .8, f) * .5 * ss(.1, .5, V)); b = scr(b, '#b05aff', rays(.68, .46, 18, 15) * .35); return b
    return bg, dict(glow=('#8a1aff', 1.1), sparks=[(.88, .2, .06), (.1, .36, .04), (.3, .24, .03), (.9, .66, .04)], bloom=.4)

# ---------------------------------------------------------------- trails 13 to 20
def slime():
    studio(W, H, FH, sky='#f4ffd8', ground='#0a5a3a', rim='#d8ff6a', key=1.1, amb=.65)
    def goo(k=.2): m = Mat('#6af01e', rough=.05, coat=1, sss=.15); z = m.math('MULTIPLY_ADD', m.sep(m.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; c = m.ramp(z, [(.05, '#0a8a2a'), (.45, '#4fe01a'), (.85, '#d0ff4a')]); m.to('Base Color', c); m.glow(c, k); return m.m
    m = Mat('#b04aff', rough=.1, coat=1); z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .28); z.node.inputs[2].default_value = .5; c = m.ramp(z, [(.05, '#4a0ab0'), (.6, '#b84aff'), (.95, '#f0b0ff')]); d = m.ramp(m.vor(m.P(), 1.5, 'F1', rnd=.6), [(.27, 1.), (.31, 0.)]); m.to('Base Color', m.mix(c, '#ffe23a', d)); give(place(egg(R, HH)), m.m, 'egg')
    ic = egg(R * 1.05, HH * 1.04, seg=160, rings=110); bm = bmesh.new(); bm.from_mesh(ic.data); f = lambda a: .1 + .26 * math.sin(a * 5 + .6) + .12 * math.sin(a * 9 + 1); dead = [v for v in bm.verts if v.co.z < HH * f(math.atan2(v.co.y, v.co.x))]; bmesh.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(ic.data); bm.free(); q = ic.modifiers.new('s', 'SOLIDIFY'); q.thickness = .16; q.offset = 1; apply_mods(ic); q = ic.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .035; q.use_smooth_shade = True; q = ic.modifiers.new('m', 'SMOOTH'); q.factor = .5; q.iterations = 9; give(place(smooth(apply_mods(ic))), goo(), 'goo')
    b = []
    for i in range(30): t = i / 29 * .93; p, _ = along(t, .28 * math.sin(i * 1.7), 0); b.append(ball(.62 + .14 * math.sin(i * 2.3), p, 3))
    for t, L, r in ((.06, 1.5, .2), (.22, 1.95, .17), (.38, 1.4, .16), (.52, 1.75, .19), (.67, 1.25, .13)):
        p, _ = along(t, -.35, -.2)
        for j in range(9): b.append(ball(r * (.75 + .1 * abs(j - 4) if j < 8 else 1.35), (p[0], p[1], p[2] - L * j / 8), 3))
    give(melt(b, .05, 6), goo(), 'trail')
    for i, (x, y, z, r) in enumerate(((-1.5, -1.6, 1.05, .24), (-2.05, -1.5, .75, .13), (-1.0, -1.7, 1.7, .15), (-2.1, -1.5, 1.6, .18), (1.9, -2.0, -1.55, .16), (1.35, -2.1, -1.95, .11))): give(ball(r, (x, y, z), 5), goo(.3), 'b%d' % i)
    def bg():
        b = grad([(0, '#14063a'), (.32, '#5a1aa8'), (.62, '#c06af0'), (.84, '#4a1290'), (1, '#12052e')]); f = fbm(4, 4, 6, 1, 2.4); b = scr(b, '#8aff3a', ss(.52, .62, f) * .3 * ss(.1, .6, V)); b = scr(b, '#ff9aff', rays(.68, .46, 18, 4) * .4); return b
    return bg, dict(glow=('#c8ff5a', .75), sparks=[(.88, .22, .05), (.2, .47, .035)])

def petal(L=.3, w=.2):
    """one cherry petal: a heart-shaped spoon"""
    o = ball(1, sub=4, s=(w, .03, L)); [setattr(v, 'co', Vector((v.co.x * (1.15 + v.co.z / L * .55), v.co.y - .5 * v.co.x ** 2 - .35 * v.co.z ** 2, v.co.z - (max(0, v.co.z) * .55 * max(0, 1 - abs(v.co.x) / (w * .7)))))) for v in o.data.vertices]; return o
def sakura():
    studio(W, H, FH, sky='#fff6fa', ground='#a04a90', rim='#ffd0ea', key=1.05, amb=.7)
    m = Mat('#ffffff', rough=.14, coat=1); z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .28); z.node.inputs[2].default_value = .5; m.to('Base Color', m.ramp(z, [(.05, '#ff8ac0'), (.4, '#ffc8e0'), (.75, '#fff6fa')])); give(place(egg(R, HH)), m.m, 'egg')
    pk = [Mat(c, rough=.45, coat=.3, sss=.1).m for c in ('#ff9ac8', '#ffc4de', '#ff74b0')]; gd = toy('#ffc21f'); hot = toy('#e0307a')
    def bloom(p, n, s, g):
        Q = Vector(n).to_track_quat('-Y', 'Z').to_matrix().to_4x4()
        for i in range(5): o = petal(.5, .36); put(o, (0, 0, .5)); put(o, rot=(12, i * 72, 0)); o.data.transform(Matrix.Translation(p) @ Q @ Matrix.Scale(s, 4)); give(o, pk[i % 2], g + str(i))
        o = ball(.15, (0, -.08, 0), 4); o.data.transform(Matrix.Translation(p) @ Q @ Matrix.Scale(s, 4)); give(o, hot, g + 'c')
        for i in range(5): a = rad(i * 72 + 36); o = ball(.06, (math.sin(a) * .3, -.16, math.cos(a) * .3), 3); o.data.transform(Matrix.Translation(p) @ Q @ Matrix.Scale(s, 4)); give(o, gd, '')
    rad = math.radians
    for i, (th, z, s) in enumerate(((-105, .1, .62), (-60, .62, .44), (-150, .6, .4), (-52, -.38, .42), (-140, -.5, .46))): p, n = at_egg(th, z, .02); bloom(p, n, s, 'eb%d' % i)
    br = Mat('#6a3a34', rough=.6, coat=.2).m; give(tube([along(t, .16 * math.sin(t * 9), .1)[0] for t in np.linspace(0, .96, 40)], lambda t: .15 - .06 * t, seg=14), br, 'branch')
    for i, (t, o, s) in enumerate(((.05, .3, .5), (.2, -.32, .5), (.33, .34, .52), (.48, -.3, .48), (.61, .36, .42), (.76, -.22, .4), (.13, .95, .34), (.36, -1.0, .32))): p, _ = along(t, o, -.55); bloom(Vector(p), (.1 * math.sin(i * 3), -1, .25 * math.cos(i * 2)), s, 'tb%d' % i)
    for i in range(20): t = random.uniform(0, .9); p, _ = along(t, random.choice((-1, 1)) * random.uniform(.6, 2.1), -.9); o = petal(.2, .15); put(o, tuple(p), (random.uniform(-40, 40), random.uniform(0, 360), random.uniform(-50, 50))); give(o, pk[i % 3], 'fp%d' % i)
    def bg():
        b = grad([(0, '#3a6ad8'), (.3, '#8ac8ff'), (.6, '#ffe4f2'), (.82, '#f08ac0'), (1, '#6a1a5a')]); hill = .74 - .1 * np.exp(-((U - .22) * 3.2) ** 2); mt = ss(0, .008, V - hill); snow = ss(.0, .01, .69 - V + .012 * np.sin(U * 60)); b = lay(b, '#b07ad8', mt * .55); b = lay(b, '#ffffff', mt * snow * .8); b = scr(b, '#ffffff', halo(.68, .45, .5) * .5); return b
    return bg, dict(glow=('#ffffff', .75), sparks=[(.9, .22, .05), (.12, .3, .035)])

def pixel():
    studio(W, H, FH, sky='#ffffff', ground='#2a1a90', rim='#8af6ff', key=1.0, amb=.6)
    PAL = {'g': toy('#35e04a', rough=.2), 'd': toy('#0f9a3a', rough=.2), 'w': toy('#f8fff0', rough=.2), 'y': toy('#ffe02a', rough=.18), 'k': toy('#1c1440', rough=.2), 'r': toy('#ff3a5a', rough=.18), 'c': toy('#2ad8ff', rough=.18, emit='#2ad8ff', ek=.15), 'm': toy('#ff4ad8', rough=.18), 'o': toy('#ff9a1a', rough=.18)}
    q = .335; M = Euler((0, math.radians(8), 0)).to_matrix(); vox = {}
    for i in range(-6, 7):
        for j in range(-6, 7):
            for k in range(-7, 8):
                x, y, z = i * q, j * q, k * q; t = z / (HH + .12); w = max(0, 1 - t * t) ** .5 * (1 - .2 * t - .06 * t * t) * (R + .12)
                if abs(t) < 1 and x * x + y * y < w * w: vox[i, j, k] = 1
    by = {}
    for (i, j, k) in vox:
        if all((i + a, j + b, k + c) in vox for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))): continue
        if j > 1: continue
        h = (i * 7 + k * 13 + j * 5) % 11; c = 'w' if k in (1, 0, -1) and (i + k) % 2 == 0 else 'm' if k in (1, 0, -1) else 'y' if k in (3, -3) else ('g' if h % 3 else 'd') if k > 3 or k < -3 else 'c'
        by.setdefault(c, []).append(put(box((q * .97, q * .97, q * .97), b=.035, seg=2), tuple(M @ Vector((i * q, j * q, k * q)) + Vector(C))))
    for c, L in by.items(): give(join(L), PAL[c], 'egg')
    rs = random.Random(3); cols = 'rocygm'; rows = {}
    for a in range(22):
        t = a / 21 * .8; p0, _ = along(t, 0, 0); X = round(p0[0] / q) * q
        for b in range(-3, 4):
            if rs.random() < .12 + (.3 if abs(b) == 3 else 0) + (.18 if t < .15 else 0): continue
            c = cols[(b + 3) % 6]; Z = round((p0[2] - b * q * .92) / q) * q; rows.setdefault(c, []).append(put(box((q * .97, q * 1.6, q * .97), b=.035, seg=2), (X, p0[1] + .1, Z)))
    for c, L in rows.items(): give(join(L), PAL[c], 'trail')
    for i in range(13): s = rs.choice((.13, .18, .24)); give(box((s, s, s), (rs.uniform(-2.5, -.3), -1.5, rs.choice((rs.uniform(1.0, 2.6), rs.uniform(-2.6, -1.9)))), b=.02, seg=2), PAL[rs.choice(cols)], 'q%d' % i)
    def bg():
        b = grad([(0, '#1a1470'), (.34, '#3a5af0'), (.64, '#7ae0ff'), (1, '#1a3ab0')]); n = 26; b = np.stack([b[(np.clip(np.floor(V * n) / n, 0, .999) * H).astype(int), 0, c] for c in range(3)], -1); px = W / 18; ix, iy = np.floor(XX / px).astype(int), np.floor(YY / px).astype(int); rs = np.random.RandomState(7); cl = np.zeros((40, 19))
        for cx, cy, w in ((3, 5, 3), (13, 3, 3), (15, 19, 3), (4, 21, 4)): cl[cy, cx - w:cx + w + 1] = 1; cl[cy - 1, max(0, cx - w + 1):cx + w - 1] = 1; cl[cy + 1, max(0, cx - w + 1):cx + w] = 1
        b = lay(b, '#ffffff', cl[np.clip(iy, 0, 39), np.clip(ix, 0, 18)] * .85); b = scr(b, '#ffffff', halo(.68, .46, .5) * .35); return b
    return bg, dict(glow=('#ffffff', .6), sparks=[])

def toxic():
    studio(W, H, FH, sky='#f0ffb0', ground='#0a3a1a', rim='#8aff2a', key=.85, rimk=1.5, amb=.45)
    m = Mat('#20242e', rough=.25, coat=1); a = m.math('ADD', m.sep(m.P(), 0), m.sep(m.P(), 2)); w = m.math('SINE', m.math('MULTIPLY', a, 5.2)); st = m.ramp(m.math('MULTIPLY_ADD', w, .5), [(.49, '#1a1c26'), (.51, '#ffd800')]); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH' and q.operation == 'MULTIPLY_ADD']; m.to('Base Color', st); give(place(egg(R, HH)), m.m, 'egg')
    gl = Mat('#7dff1a', rough=.06, coat=1); f = gl.vor(gl.warp(gl.P(), 1.5, .3), 2.2, 'F1'); c = gl.ramp(f, [(.1, '#f4ff8a'), (.4, '#9aff1a'), (.75, '#1fc02a')]); gl.to('Base Color', c); gl.glow(c, .55); gl = gl.m; sk = toy('#f4ffe0', rough=.3); dk = toy('#141820', rough=.2)
    MM = Matrix.Translation(C) @ Euler((0, math.radians(TILT), 0)).to_matrix().to_4x4()
    band = tube([on_egg(a, .0, R, HH, .2, .0)[0] for a in range(0, 360, 4)], .5, .1, seg=16, closed=True, up=(0, 0, 1)); 
    o = ball(1, sub=5, s=(.86, .3, .86)); p, n = at_egg(-100, .02, -.05); o.data.transform(Matrix.Translation(p) @ n.to_track_quat('-Y', 'Z').to_matrix().to_4x4()); give(o, gl, 'win'); bpy.data.objects.remove(band, do_unlink=True)
    o = torus(.87, .11); p2, n2 = at_egg(-100, .02, .06); o.data.transform(Matrix.Translation(p2) @ n2.to_track_quat('-Y', 'Z').to_matrix().to_4x4()); give(o, toy('#aab4c8', rough=.2, metal=.3), 'rim')
    def skull(p, s, r=0, g='sk'):
        L = [ball(.5, (0, 0, .16), 4, s=(1.05, .7, .92)), box((.56, .5, .4), (0, 0, -.34), b=.12)]; o = melt(L, .03, 3); put(o, tuple(p), (0, r, 0), s); give(o, sk, g)
        for q in (-1, 1): give(put(ball(.17, (q * .22, -.34, .1), 4, s=(1, .5, 1.1)), tuple(p), (0, r, 0), s), dk, g + 'e')
        give(put(ball(.07, (0, -.36, -.14), 3), tuple(p), (0, r, 0), s), dk, g + 'n'); [give(put(box((.04, .1, .18), (q * .12, -.27, -.42), b=.01), tuple(p), (0, r, 0), s), dk, '') for q in (-1, 0, 1)]
    skull(Vector(p2) + Vector(n2) * .34, .98, 8)
    m = Mat('#7dff1a', rough=.08, coat=1); u = m.warp(m.map(m.uv(), (5, .7, 1)), 1.5, .6); s = m.noise(u, 1.6, 4); c = m.ramp(s, [(.34, '#0a5a1a'), (.45, '#2ad01a'), (.56, '#b0ff2a'), (.68, '#fdffb0')]); m.to('Base Color', c); m.glow(c, .45); give(ribbon(.88, .42, .85, shape=lambda a, t: 1 + .09 * math.sin(a * 19 + t * 14)), m.m, 'trail')
    for i, (t, o, r) in enumerate(((.08, .5, .3), (.24, -.45, .24), (.4, .62, .28), (.55, -.62, .17), (.15, 1.3, .16), (.33, 1.7, .24), (.62, 1.35, .13), (.2, -1.25, .13), (.46, -1.35, .18))): p, _ = along(t, o, -.7); give(ball(r, p, 5), gl, 'bb%d' % i)
    def bg():
        b = grad([(0, '#04140a'), (.35, '#0f5a26'), (.62, '#7ad81a'), (.84, '#12601e'), (1, '#03120a')]); f = fbm(3, 5, 17, 1, 1.4); b = scr(b, '#d8ff4a', ss(.5, .78, f) * .45); st = np.sin((U * W + V * H) / W * 26); hz = (V > .9); b = lay(b, '#ffd800', hz * ss(-.1, .1, st)); b = lay(b, '#14161e', hz * ss(-.1, .1, -st)); return b
    return bg, dict(glow=('#c8ff2a', .9), sparks=[], bloom=.35, embers=('#d8ff6a', 22))

def comet():
    studio(W, H, FH, sky='#dff0ff', ground='#1a1a70', rim='#ffb06a', key=1.0, rimk=1.4, amb=.5)
    m = Mat('#7a86a8', rough=.55, coat=.5); n = m.noise(m.P(), 2.2, 5); ic = m.ramp(m.noise(m.P(), 1.1, 4), [(.46, 0.), (.54, 1.)]); c = m.mix(m.ramp(n, [(.3, '#3a3f66'), (.55, '#7a86b0'), (.75, '#c0cce8')]), m.ramp(n, [(.3, '#3ab0ff'), (.6, '#c8f8ff')]), ic); m.to('Base Color', c); m.to('Emission Color', '#4ac8ff'); m.to('Emission Strength', m.math('MULTIPLY', ic, .3)); m.to('Normal', m.bump(n, .5, .1))
    e = egg(R, HH, seg=160, rings=120); cr = [((-.35, -.85, .35), .3), ((.45, -.82, -.05), .26), ((-.1, -.9, -.35), .22), ((.35, -.6, .65), .2), ((-.7, -.5, -.15), .24), ((.75, -.5, .3), .2)]
    for v in e.data.vertices:
        d0 = Vector((v.co.x / R, v.co.y / R, v.co.z / HH)).normalized()
        for p, r in cr:
            d = (d0 - Vector(p).normalized()).length / r
            if d < 1.5: v.co += v.co.normalized() * (-.16 * max(0, 1 - d * d) + .07 * math.exp(-((d - 1.05) / .18) ** 2))
    e.data.update(); give(place(smooth(e)), m.m, 'egg')
    m = Mat('#4ab8ff', rough=.3, coat=.4); u = m.warp(m.map(m.uv(), (7, .35, 1)), 1.2, .35); s = m.noise(u, 1.8, 4); v = m.sep(m.n('TexCoord').outputs['UV'], 1); hot = m.ramp(m.math('MULTIPLY', v, .19), [(.35, 0.), (.95, 1.)]); c1 = m.ramp(s, [(.34, '#1a3ae0'), (.48, '#2aa8ff'), (.6, '#a0f0ff'), (.7, '#ffffff')]); c2 = m.ramp(s, [(.34, '#ff5a0a'), (.5, '#ffb01a'), (.64, '#fff6b0')]); c = m.mix(c1, c2, hot); m.to('Base Color', c); m.glow(c, .75)
    give(tube(flow(14), lambda t: .4 + .62 * t, lambda t: .3 + .2 * t, seg=60, shape=lambda a, t: 1 + .22 * abs(math.sin(a * 28 + t * 5)) * (1 - t * .6), name='trail', cap=False), m.m, 'trail')
    ice = toy('#d8f8ff', rough=.05, emit='#5cc8ff', ek=.35); rk = Mat('#5a6490', rough=.6, coat=.3).m
    for i, (t, o, r) in enumerate(((.12, 1.2, .2), (.3, 1.6, .14), (.46, -1.25, .2), (.2, -1.15, .13), (.62, 1.45, .16), (.05, -.75, .16), (.72, -1.5, .11))): p, _ = along(t, o, -.7); b = ball(r, sub=1 if i % 2 else 2); put(b, p, (i * 50, i * 70, 0), (1.25, 1, .8)); smooth(b, False); give(b, ice if i % 2 else rk, 'r%d' % i)
    for i, (a, b0, k, w) in enumerate((((-2.9, 1.05), (-.95, 1.35), 0, .05), ((-2.9, -1.75), (-1.0, -1.3), 0, .05), ((-2.9, 1.75), (-1.6, 2.0), 0, .035))): give(tube([(a[0] + (b0[0] - a[0]) * t, -.6, a[1] + (b0[1] - a[1]) * t) for t in np.linspace(0, 1, 12)], lambda t, w=w: w * t + .006, seg=10), toy('#ffffff', emit='#9ae0ff', ek=.9), '')
    def bg():
        b = grad([(0, '#02031c'), (.34, '#0e1f78'), (.62, '#2a6ae0'), (.84, '#10246e'), (1, '#02031a')]); f = fbm(2.6, 5, 41); b = scr(b, '#4a7aff', ss(.5, .8, f) * .5); rs = np.random.RandomState(5)
        for i in range(70): b = scr(b, '#ffffff', halo(rs.rand(), rs.rand(), rs.uniform(.003, .008), 1.4) * rs.uniform(.4, 1.3))
        for i in range(5): x, y = rs.uniform(.0, .9), rs.uniform(.03, .35); q = ((U - x) * W * .94 + (V - y) * H * .34) / W; d = np.abs((U - x) * W * -.34 + (V - y) * H * .94) / W; b = scr(b, '#d8ecff', np.exp(-(d / .0035) ** 2) * ss(-.22, 0, q) * (q < 0) * .8)
        return b
    return bg, dict(glow=('#6ac8ff', .95), sparks=[(.86, .22, .06), (.16, .3, .04), (.92, .6, .04)], bloom=.35)

def phantom():
    studio(W, H, FH, sky='#eafff8', ground='#1a0a50', rim='#5affd8', key=.75, rimk=1.6, amb=.5)
    m = Mat('#d8fff4', rough=.12, coat=1, sss=.2); f = m.math('POWER', m.rim(.35), 1.6); z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .28); z.node.inputs[2].default_value = .5; m.to('Base Color', m.ramp(z, [(.05, '#2ac8b8'), (.45, '#a8fff0'), (.8, '#ffffff')])); m.to('Emission Color', '#3affd8'); m.to('Emission Strength', m.math('MULTIPLY', f, .9)); gh = m.m; give(place(egg(R, HH)), gh, 'egg')
    dk = toy('#160a3a', rough=.08); fl = toy('#ff4ad0', rough=.2, emit='#ff2ac0', ek=.3)
    for i, (th, z_, w, h) in enumerate(((-122, .22, .26, .42), (-72, .22, .26, .42), (-97, -.32, .3, .36))):
        p, n = at_egg(th, z_, -.02); o = ball(1, sub=4, s=(w, .09, h)); o.data.transform(Matrix.Translation(p) @ n.to_track_quat('-Y', 'Z').to_matrix().to_4x4()); give(o, dk, 'f%d' % i)
        if i < 2: o = ball(.08, sub=3); o.data.transform(Matrix.Translation(p + n * .09 + Vector((-.07, -.02, .16)))); give(o, toy('#ffffff', emit='#ffffff', ek=1), '')
    p, n = at_egg(-97, -.4, .03); o = ball(1, sub=4, s=(.19, .09, .17)); o.data.transform(Matrix.Translation(p) @ n.to_track_quat('-Y', 'Z').to_matrix().to_4x4()); give(o, fl, 'tg')
    for s, a in ((-1, -172), (1, -4)): p, n = at_egg(a, .02); give(tube(spline([p, p + n * .32 + Vector((0, -.2, .05)), p + n * .5 + Vector((0, -.35, .32))], 7), lambda t: .24 - .05 * t, seg=16), gh, 'egg')
    m = Mat('#8affea', rough=.15, coat=1); u = m.warp(m.map(m.uv(), (5, .6, 1)), 1.4, .6); q = m.noise(u, 1.5, 4); c = m.ramp(q, [(.33, '#4a1ab0'), (.45, '#2a8ae0'), (.56, '#5affe0'), (.68, '#ffffff')]); m.to('Base Color', c); m.glow(c, .35); mist = m.m
    for i, (o0, r0, ph) in enumerate(((.5, .42, 0), (-.05, .5, 1.6), (-.6, .38, 3.1))): give(tube([along(t, o0 * (1.1 - .35 * t) + .16 * math.sin(t * 9 + ph), .1 * math.cos(t * 9 + ph))[0] for t in np.linspace(.04 + .06 * i, .95, 50)], lambda t, r0=r0: r0 * min(1, (t + .02) * 3.2) ** .7 * (1 - .15 * t) + .02, seg=24), mist, 'trail')
    def boo(p, s, r):
        o = ball(1, sub=5, s=(.72, .6, .9)); 
        for v in o.data.vertices:
            if v.co.z < -.15: k = (-.15 - v.co.z); v.co.x *= 1 + .35 * k; v.co.z = -.62 + .12 * math.sin(math.atan2(v.co.y, v.co.x) * 6) if v.co.z < -.55 else v.co.z
        o.data.update(); put(o, p, (0, r, 0), s); give(o, gh, 'bo%.1f' % p[0]); [give(put(ball(.11, (q * .24, -.55, .16), 4, s=(1, .5, 1.5)), p, (0, r, 0), s), dk, 'be%.1f%d' % (p[0], q)) for q in (-1, 1)]; give(put(ball(.1, (0, -.58, -.12), 4, s=(1.1, .5, 1)), p, (0, r, 0), s), dk, 'bm%.1f' % p[0])
    boo((-1.55, -1.5, 1.35), .44, -14); boo((-2.05, -1.4, -1.55), .32, 16)
    def bg():
        b = grad([(0, '#060420'), (.36, '#221060'), (.62, '#3a4ac0'), (.84, '#180c4c'), (1, '#05031a')]); moon = np.hypot((U - .2) * W, (V - .16) * H) / W; b = scr(b, '#c8fff0', halo(.2, .16, .3) * .5); b = lay(b, '#f4fff0', 1 - ss(.115, .122, moon)); b = lay(b, '#c4e8d8', (1 - ss(.02, .024, np.hypot((U - .17) * W, (V - .15) * H) / W)) + (1 - ss(.028, .032, np.hypot((U - .235) * W, (V - .175) * H) / W))); f = fbm(3, 5, 27, 1, 2.6); b = scr(b, '#5affe0', ss(.5, .75, f) * .4 * ss(.4, .8, V)); return b
    return bg, dict(glow=('#5affe0', .85), sparks=[(.9, .24, .045), (.44, .3, .03)], bloom=.3)

def dragonfire():
    studio(W, H, FH, sky='#ffe8c0', ground='#5a0420', rim='#ffb02a', key=.95, rimk=1.4, amb=.5)
    m = Mat('#d81a2a', rough=.16, coat=1); u = m.n('TexCoord').outputs['UV']; su = m.math('MULTIPLY', m.sep(u, 0), 18); sv = m.math('MULTIPLY', m.sep(u, 1), 14); row = m.math('FLOOR', sv); off = m.math('MULTIPLY', m.math('MODULO', row, 2), .5); fx = m.math('SUBTRACT', m.math('FRACT', m.math('ADD', su, off)), .5); fy = m.math('FRACT', sv); d = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', fx, fx), 3.2), m.math('MULTIPLY', fy, fy)))
    z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .28); z.node.inputs[2].default_value = .5; c = m.ramp(z, [(.05, '#6a0420'), (.45, '#d8182a'), (.9, '#ff5a2a')]); m.to('Base Color', m.mix(c, '#ffc21a', m.ramp(d, [(.74, 0.), (.93, 1.)]))); m.to('Normal', m.bump(m.ramp(d, [(0, 1.), (.98, 0.)]), 1.0, .16)); give(place(egg(R, HH)), m.m, 'egg')
    G_ = Mat('#ffb818', rough=.14, coat=1); z = G_.math('MULTIPLY_ADD', G_.sep(G_.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; G_.to('Base Color', G_.ramp(z, [(.1, '#d85a00'), (.7, '#ffe04a')])); G_ = G_.m; M = Euler((0, math.radians(TILT), 0)).to_matrix(); W_ = lambda x, y, z: M @ Vector((x, y, z)) + Vector(C)
    for s in (-1, 1): give(tube(spline([W_(s * .62, -.35, 1.3), W_(s * 1.12, -.5, 1.62), W_(s * 1.32, -.55, 2.15), W_(s * .98, -.6, 2.5)], 9), lambda t: .29 * (1 - t) ** .8 + .02, seg=18, shape=lambda a, t: 1 + .06 * math.sin(t * 46)), G_, 'h%d' % s)
    ey = toy('#ffe83a', rough=.06, emit='#ffb000', ek=.6); bl = toy('#1a0612', rough=.06)
    for s, th in ((-1, -128), (1, -72)):
        p, n = at_egg(th, .2, .0); Q = n.to_track_quat('-Y', 'Z').to_matrix().to_4x4(); o = ball(1, sub=4, s=(.33, .12, .3)); o.data.transform(Matrix.Translation(p) @ Q); give(o, ey, 'e%d' % s); o = ball(1, (0, -.09, 0), 4, s=(.075, .07, .25)); o.data.transform(Matrix.Translation(p) @ Q); give(o, bl, ''); o = put(ball(1, sub=4, s=(.42, .17, .13)), (0, -.06, .25), (0, s * 22, 0)); o.data.transform(Matrix.Translation(p) @ Q); give(o, G_, 'b%d' % s)
    def fire(pal, k): m = Mat('#ff7a10', rough=.35, coat=.4); u = m.warp(m.map(m.uv(), (5, .6, 1)), 1.7, .55); s = m.noise(u, 1.6, 4); c = m.ramp(s, pal); m.to('Base Color', c); m.glow(c, k); return m.m
    out = fire([(.34, '#b00a18'), (.5, '#ff3a0a'), (.66, '#ff9a10')], .55); inn = fire([(.34, '#ff7a0a'), (.5, '#ffc41a'), (.64, '#fff8b0')], .8); give(ribbon(.82, .4, .9), out, 'trail'); o = ribbon(.46, .3, .9); give(put(o, (0, -.32, 0)), inn, 'core')
    for i in range(16):
        t = .04 + i * .054; s = 1 if i % 2 else -1; p, T = along(t, s * .62, -.05); L = random.uniform(.75, 1.25) * (1.1 - .4 * t); T = Vector(T); N = Vector((-T[2], 0, T[0])) * s; give(tube(spline([Vector(p), Vector(p) + N * .38 * L - T * .15 * L, Vector(p) + N * .5 * L - T * .6 * L, Vector(p) + N * .82 * L - T * .85 * L], 6), lambda t: .3 * (1 - t) ** .75 + .012, seg=14), out if i % 3 else inn, 'trail' if i % 3 else 'core')
    def bg():
        b = grad([(0, '#1a0420'), (.34, '#6a0a4a'), (.6, '#ff6a1a'), (.82, '#7a0a3a'), (1, '#18031c')]); b = scr(b, '#ffd04a', halo(.6, .5, .6) * .55); f = fbm(3, 5, 51, 1, 1.5); b = np.clip(b, 0, 1) * (1 - .55 * ss(.5, .72, f)[..., None] * (1 - ss(.35, .75, V))[..., None]); return b
    return bg, dict(glow=('#ffb02a', 1.0), sparks=[(.92, .3, .04)], embers=('#ffd86a', 36), bloom=.35)

def cosmic():
    studio(W, H, FH, sky='#ffffff', ground='#3a0a90', rim='#8ad8ff', key=1.0, rimk=1.5, amb=.6)
    m = Mat('#ffffff', rough=.05, coat=1); f = m.rim(.5); sw = m.noise(m.warp(m.P(), .9, .9), .9, 4); k = m.math('ADD', m.math('MULTIPLY', f, .55), m.math('MULTIPLY', sw, .7)); c = m.ramp(k, [(.26, '#ffffff'), (.38, '#ffa8e8'), (.5, '#ff4ac8'), (.6, '#8a3aff'), (.72, '#2ab8ff'), (.9, '#eaffff')]); m.to('Base Color', c); m.glow(c, .22); give(place(egg(R * .9, HH * .92)), m.m, 'egg')
    G_ = Mat('#ffc21a', rough=.12, coat=1); z = G_.math('MULTIPLY_ADD', G_.sep(G_.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; G_.to('Base Color', G_.ramp(z, [(.1, '#ff8a00'), (.7, '#ffe45a')])); G_.glow('#ffb000', .4); G_ = G_.m
    for i, (rt, r, w) in enumerate((((74, -28, 0), 1.86, .075), ((68, 42, 0), 1.7, .06))): o = torus(r, w); put(o, (0, 0, 0), rt); put(o, C); give(o, G_, 'rg%d' % i)
    for i, (a, r, rt, rr, c1) in enumerate(((210, 1.86, (74, -28, 0), .24, '#ff5a8a'), (330, 1.86, (74, -28, 0), .17, '#4ae8ff'), (250, 1.7, (68, 42, 0), .18, '#8aff6a'))): p = Euler([math.radians(q) for q in rt]).to_matrix() @ Vector((math.cos(math.radians(a)) * r, 0, math.sin(math.radians(a)) * r)); give(ball(rr, tuple(p + Vector(C)), 5), toy(c1, rough=.1), 'pl%d' % i)
    p, n = at_egg(-100, .05, -.1); give(plate(rnd(starpts(.42, .5, 5), .06), .22, .07, c=tuple(p + n * .12)), G_, 'st')
    cols = [('#ffd23a', '#ff8a1a'), ('#ff5ab8', '#c01a9a'), ('#8a5aff', '#4a1ad8'), ('#3ac8ff', '#1a6af0'), ('#5affc8', '#0aa890')]
    for i, (a, b) in enumerate(cols):
        m = Mat(a, rough=.1, coat=1); z = m.math('MULTIPLY_ADD', m.sep(m.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; c = m.ramp(z, [(.1, b), (.65, a)]); m.to('Base Color', c); m.glow(c, .2); ph = i * 2 * math.pi / 5
        give(tube([along(t, .62 * math.sin(t * 8.5 + ph) * (1.12 - .3 * t), -.42 * math.cos(t * 8.5 + ph))[0] for t in np.linspace(0, .97, 90)], lambda t: .2 + .05 * t, seg=18, cap=False), m.m, 'rb%d' % i)
    for i, (x, z, s) in enumerate(((-1.6, 1.15, .24), (-2.1, 1.7, .16), (-.75, 1.95, .18), (-2.15, -1.85, .2), (-1.2, -1.9, .13))): b = plate(rnd(starpts(1, .5, 4 if i % 2 else 5), .12), .5, .16, 4); give(put(b, (x, -1.5, z), (0, 20 * i, 12), s), G_, 'ss%d' % i)
    def bg():
        b = grad([(0, '#0a0838'), (.3, '#3a1ab8'), (.55, '#c03ae0'), (.72, '#ff9a5a'), (.86, '#5a1a98'), (1, '#0a0530')]); b = scr(b, '#ff9ad8', rays(.68, .46, 26, 19) * .6); f = fbm(2.6, 5, 61); b = scr(b, '#4ad8ff', ss(.52, .8, f) * .45); rs = np.random.RandomState(9)
        for i in range(60): b = scr(b, '#ffffff', halo(rs.rand(), rs.rand(), rs.uniform(.003, .009), 1.4) * rs.uniform(.4, 1.3))
        return b
    return bg, dict(glow=('#fff0c0', .85), sparks=[(.87, .2, .07), (.34, .32, .04), (.92, .62, .045), (.2, .62, .035)], bloom=.3)

ALL = [cloud, ocean, cherry, lava, frost, storm, gold, rainbow, galaxy, neon, candy, secret, slime, sakura, pixel, toxic, comet, phantom, dragonfire, cosmic]
for i, fn in enumerate(ALL):
    if ONLY and fn.__name__ not in ONLY: continue
    reset(i + 5); bg, o = fn(); rgb, a, ids = render(f'{OUT}/card_{i}', SAMP, 3); a = np.clip(a, 0, 1)
    out, inn = ink_masks(ids, 6.5 * S * 1.15, 3.2 * S * 1.15, 3); b = np.clip(bg(), 0, 1); sil = np.maximum(out, a); gc, gk = o['glow']
    b = scr(b, gc, blur(sil, 26 * S) * gk); b = over(b, hexf('#05030c'), blur(np.roll(sil, int(7 * S), 0), 7 * S) * .28)                 # glow, then a soft drop shade
    inkc = hexf('#08050f' if fn is not secret else '#b04aff'); b = over(b, inkc, out); c = over(b, rgb, a); c = over(c, hexf('#08050f'), inn * .85 * np.minimum(1, a * 2))
    if o.get('bloom'): lum = rgb.max(-1) * a; hot = rgb * (a * ss(.72, 1.0, lum))[..., None]; c = 1 - (1 - np.clip(c, 0, 1)) * (1 - np.clip(blur(hot, 9 * S) * o['bloom'] * 1.2 + blur(hot, 26 * S) * o['bloom'], 0, 1))
    if o.get('embers'):
        rs = np.random.RandomState(2); col, n = o['embers']
        for _ in range(n): c = scr(c, col, halo(rs.rand(), rs.uniform(.08, .98), rs.uniform(.005, .014), 1.3) * rs.uniform(.6, 1.6))
    for x, y, r in o['sparks']: m = sparkle(x, y, r); c = scr(c, '#ffffff', blur(m, 7 * S) * .7); c = lay(c, '#ffffff', m)
    c = grade(np.clip(c, 0, 1), 1.24, .88, 1.02); save(np.clip(c, 0, 1), f'{OUT}/card_{i}.png'); print('CARD', i, fn.__name__, flush=True)
