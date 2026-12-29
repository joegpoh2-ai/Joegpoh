"""fx-sprites.py - the sheet of small effect pictures: puffs, clods, notes, coins, sparkles, rings, cracks. Our own shapes, modelled and lit with ui-kit.py (no ink line),
the flat ones drawn with numpy.   $PY art/web/fx-sprites.py <pixels=256> <samples=24> [names]     parts: art/build/fx/<name>.png     sheet: art/build/fx/fx.png, then assets/fx.webp
Sheet: 8 x 4 cells. The order is SHEET below and must match CELL in src/fx.js. White ones are tinted in the game."""
import sys, os, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location('uikit', HERE + '/ui-kit.py'); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
globals().update({k: getattr(K, k) for k in dir(K) if not k.startswith('__')})
OUT = os.environ.get('OUT', HERE + '/../build/fx'); os.makedirs(OUT, exist_ok=True)
PX = int(sys.argv[1]) if len(sys.argv) > 1 else 256; SAMP = int(sys.argv[2]) if len(sys.argv) > 2 else 24; ONLY = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else None
SHEET = ['puff1', 'puff2', 'puff3', 'clod', 'grass', 'chip', 'rock', 'gem',
         'note1', 'note2', 'coin1', 'coin2', 'star', 'drop', 'heart', 'clover',
         'glow', 'sparkle', 'streak', 'ring', 'shock', 'crack', 'bolt', 'flame',
         'curl', 'paper', 'shell', 'bubble', 'tune', 'leaf', 'dust', 'rays']
rad = math.radians; ART = {}
def art(n, tilt=14, pan=0, m=.05, **kw):
    def d(f): ART[n] = (f, dict(tilt=tilt, pan=pan, m=m, **kw)); return f
    return d
def turn(rot):
    for o in bpy.context.scene.objects:
        if o.type == 'MESH': o.data.transform(Euler([rad(a) for a in rot]).to_matrix().to_4x4())
def dome(top, low, **k):
    m = Mat(**{'rough': .22, 'coat': .9, **k}); z = m.math('MULTIPLY_ADD', m.sep(m.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; m.to('Base Color', m.ramp(z, [(.12, low), (.62, top)])); return m.m
GOLD = lambda: dome('#ffd02a', '#ff8000', rough=.14)
SOFT = lambda: dome('#ffffff', '#b8c4ea', rough=.8, coat=0)          # puffs: matte, cool underside

def puff(balls, vox=.045):
    a = [ball(r, (x, y, z), 4) for x, y, z, r in balls]; o = melt(a, vox, 5); give(o, SOFT())
@art('puff1', 8)
def _(): puff([(0, 0, 0, .62), (-.55, .05, -.12, .42), (.56, .05, -.10, .44), (-.25, -.1, .42, .44), (.32, -.08, .38, .42), (.05, -.3, -.28, .46), (-.35, -.15, -.38, .3), (.42, -.1, -.42, .28)])
@art('puff2', 8)
def _(): puff([(-.1, 0, .05, .52), (.48, 0, .02, .40), (-.52, 0, .2, .32), (.12, -.1, .48, .36), (.1, -.2, -.36, .42), (-.44, 0, -.32, .28), (.62, 0, -.42, .17), (-.76, 0, .56, .13)])
@art('puff3', 8)
def _(): puff([(-.42, 0, .28, .34), (.36, 0, .36, .28), (.44, 0, -.28, .33), (-.32, 0, -.38, .26), (.02, 0, .02, .26), (-.8, 0, -.05, .13), (.8, 0, .1, .12), (.05, 0, .72, .12), (.1, 0, -.72, .1)])

@art('clod', 24, 24)
def _():
    a = box((1.5, 1.5, .55), (0, 0, .30), b=.12); give(a, dome('#7cf51e', '#1fb40a', rough=.3), 't')
    for x in (-.36, .36):
        for y in (-.36, .36): give(box((.42, .42, .2), (x, y, .62), b=.08), dome('#9cff3c', '#2cc40e', rough=.3), 's')
    b = [ball(r, c, 3, s=(1, 1, .9)) for r, c in ((.5, (-.35, -.3, -.12)), (.55, (.3, -.25, -.16)), (.48, (.25, .4, -.12)), (.5, (-.3, .35, -.18)), (.34, (0, 0, -.5)))]; give(melt(b, .07, 3), dome('#c07838', '#6a3412', rough=.7, coat=.1), 'd'); turn((18, -22, 0))
@art('grass', 6)
def _():
    for i, (x, h, b) in enumerate(((-.62, .95, -.42), (-.3, 1.45, -.2), (.05, 1.75, .1), (.38, 1.35, .32), (.66, .85, .5))):
        P = [(x * .5 + b * t * t, -.02 * i, h * t) for t in np.linspace(0, 1, 9)]; give(tube([Vector(p) for p in P], lambda t: max(.012, .17 * (1 - t ** 1.7)), lambda t: .05), dome('#8cff2c', '#22b010', rough=.3), 'g%d' % i)
@art('chip', 10, 0)
def _():
    o = plate([(-.95, -.22), (-.55, .16), (-.2, .10), (.15, .30), (.72, .22), (1.0, .02), (.6, -.12), (.2, -.10), (-.3, -.32)], .34, .07); m = Mat('#d08a3c', rough=.5, coat=.3); m.to('Base Color', m.ramp(m.wave(m.map(m.P(), (1, 1, 5)), 1.6, 2.5, dr='Z'), [(.2, '#9a5420'), (.75, '#f0b45c')])); give(o, m, 'c'); turn((24, 18, 0))
def facet(col, low, pts, rough=.35, seed=1, k=.22):
    random.seed(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts: v.co = Vector((v.co.x * pts[0], v.co.y * pts[1], v.co.z * pts[2])) * (1 + random.uniform(-k, k))
    bmesh.ops.convex_hull(bm, input=bm.verts); o = from_bm(bm, 'f', False); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .42; apply_mods(o); bev(o, .035, 2); o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons)); give(o, dome(col, low, rough=rough, coat=.4), 'r')
@art('rock', 16)
def _(): facet('#ffffff', '#8f98bd', (1, .8, .78), seed=4)
@art('gem', 12)
def _(): o = spike((0, 0, -.62), (.18, -.1, 1), .52, 1.9, 6); bev(o, .04, 2); o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons)); give(o, dome('#ffffff', '#9fb4f0', rough=.08, coat=1), 'g'); turn((0, 24, 0))

def note(bend, rot):
    n = 24; bm = bmesh.new(); w, h = 1.0, .52
    def P(u, v, s): x = u * w; return Vector((x, bend * math.sin((u + 1) * math.pi * .75) + s, v * h + .10 * bend * u))
    for s in (-.035, .035):
        g = [[bm.verts.new(P(i / n * 2 - 1, j / 6 * 2 - 1, s)) for j in range(7)] for i in range(n + 1)]
        for i in range(n):
            for j in range(6): bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        if s < 0: g0 = g
    ring = lambda q: [q[i][0] for i in range(n + 1)] + [q[n][j] for j in range(1, 7)] + [q[i][6] for i in range(n - 1, -1, -1)] + [q[0][j] for j in range(5, 0, -1)]
    a, b = ring(g0), ring(g)
    for i in range(len(a)): bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i]))
    o = from_bm(bm, 'n'); m = Mat('#46d94a', rough=.45, coat=.35); X = m.math('ABSOLUTE', m.sep(m.P(), 0)); Z = m.math('ABSOLUTE', m.sep(m.P(), 2)); e = m.math('MAXIMUM', m.math('GREATER_THAN', X, .86), m.math('GREATER_THAN', Z, .42)); r = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', X, X), m.math('MULTIPLY', Z, Z)))
    c = m.math('LESS_THAN', r, .27); c2 = m.math('LESS_THAN', r, .15); base = m.mix('#3fd64a', '#c8ff9e', e); m.to('Base Color', m.mix(m.mix(base, '#d8ffb0', c), '#1e9c38', c2)); give(o, m, 'n'); turn(rot)
@art('note1', 6)
def _(): note(.10, (12, -18, 14))
@art('note2', 6)
def _(): note(.34, (-26, 26, -34))
def coin(rot):
    give(cyl(1, .34, b=.10), GOLD(), 'c'); give(torus(.80, .075, (0, 0, .17), (90, 0, 0)), GOLD(), 'c'); give(torus(.80, .075, (0, 0, -.17), (90, 0, 0)), GOLD(), 'c'); s = plate(starpts(.52, .52), .16, .05); s.data.transform(Euler((rad(90), 0, 0)).to_matrix().to_4x4()); put(s, (0, 0, .19)); give(s, dome('#fff2a0', '#ffb020', rough=.12), 's')
    s2 = plate(starpts(.52, .52), .16, .05); s2.data.transform(Euler((rad(-90), 0, 0)).to_matrix().to_4x4()); put(s2, (0, 0, -.19)); give(s2, dome('#fff2a0', '#ffb020', rough=.12), 's'); turn(rot)
@art('coin1', 0)
def _(): coin((82, 0, 0)); turn((0, -10, 0))
@art('coin2', 0)
def _(): coin((90, 0, 0)); turn((0, 0, 56)); turn((0, 14, 0))
@art('star', 4)
def _(): p = plate(rnd(starpts(1, .56), .14), .42, .17, 5); give(p, dome('#ffffff', '#c9b8ff', rough=.12), 's'); turn((0, 8, 0))
@art('drop', 4)
def _():
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=.62)
    for v in bm.verts: z = v.co.z / .62; k = max(0, z); v.co.z = v.co.z * (1 + 1.05 * k ** 1.6); f = 1 - .80 * k ** 1.5; v.co.x *= f; v.co.y *= f
    o = from_bm(bm, 'd'); give(o, dome('#d9f6ff', '#3fb0ff', rough=.05, coat=1), 'd'); turn((0, 12, 0))
@art('heart', 4)
def _(): p = plate([(0, -.92), (.52, -.40), (.98, .12), (.90, .62), (.48, .82), (.12, .66), (0, .42), (-.12, .66), (-.48, .82), (-.90, .62), (-.98, .12), (-.52, -.40)], .5, .2, 5, sm=5); give(p, dome('#ff5a86', '#d00a48', rough=.12), 'h'); turn((0, -8, 0))
@art('clover', 10)
def _():
    for i in range(4):
        a = rad(45 + i * 90); p = plate([(0, 0), (.42, .30), (.62, .66), (.42, .92), (.14, .90), (0, .74), (-.14, .90), (-.42, .92), (-.62, .66), (-.42, .30)], .26, .10, 4, sm=4); p.data.transform(Euler((0, a, 0)).to_matrix().to_4x4()); give(p, dome('#6cf03a', '#0f9a30', rough=.16), 'l%d' % i)
    give(tube([Vector(q) for q in ((0, .06, 0), (.12, .08, -.55), (.36, .08, -1.05))], lambda t: .065), dome('#4fd02c', '#0c7a26'), 'st')

@art('curl', 4)
def _():
    P = [Vector((.34 * math.cos(t * 7.6), .34 * math.sin(t * 7.6), -1 + 2 * t)) for t in np.linspace(0, 1, 60)]; give(tube(P, .21, .03), dome('#ffffff', '#b4b8ea', rough=.2), 'c'); turn((0, 28, 0))
@art('paper', 6)
def _():
    n = 12; bm = bmesh.new(); g = [[bm.verts.new((x, .5 * math.cos(x * 1.5) * -1, z)) for z in (-.55, .55)] for x in np.linspace(-1, 1, n + 1)]; [bm.faces.new((g[i][0], g[i + 1][0], g[i + 1][1], g[i][1])) for i in range(n)]; o = from_bm(bm, 'p'); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .08; apply_mods(o); give(o, dome('#ffffff', '#b4b8ea', rough=.2), 'p'); turn((20, 24, 18))
@art('shell', 6)
def _():
    o = egg(1, 1.27, .2, 96, 72); cut(o, plate([(-2, -2), (2, -2), (2, .5), (.78, .22), (.42, .62), (.12, .20), (-.22, .66), (-.55, .24), (-.86, .5), (-2, .3)], 4, .01))
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .14; apply_mods(o); give(o, dome('#ffffff', '#d8c0b0', rough=.2), 's'); turn((-24, 0, 24))
@art('tune', 6)
def _():
    m = dome('#ffffff', '#b8a8f0'); a = [ball(.36, (-.52, 0, -.62), 4, s=(1.15, .7, .85)), ball(.36, (.62, 0, -.42), 4, s=(1.15, .7, .85)), cyl(.09, 1.4, (-.2, 0, .02), b=.03), cyl(.09, 1.4, (.94, 0, .22), b=.03), box((1.3, .22, .34), (.37, 0, .82), (0, -10, 0), b=.06)]; [give(o, m, 'n') for o in a]
@art('leaf', 6)
def _():
    p = plate([(0, -1), (.42, -.45), (.52, .10), (.30, .62), (0, 1), (-.30, .62), (-.52, .10), (-.42, -.45)], .16, .06, 3, sm=4); p.data.transform(Matrix.Identity(4)); give(p, dome('#8cf53a', '#1fa81e', rough=.25), 'l'); give(tube([Vector((0, -.09, -1.2)), Vector((0, -.12, 0)), Vector((0, -.09, .8))], lambda t: .05 - .04 * t), dome('#c8ff8a', '#5fd040'), 'v'); turn((0, 28, 0)); turn((0, 0, 20))

# ---------------------------------------------------------------- flat ones, 4 x supersampled
N = PX * 4; Y, X = np.mgrid[0:N, 0:N]; X = (X + .5) / N * 2 - 1; Y = 1 - (Y + .5) / N * 2; RR = np.hypot(X, Y); TH = np.arctan2(Y, X)
cl = lambda v: np.clip(v, 0, 1); st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(cl((x - a) / (b - a)))
def flat(n, a, rgb=None): rgb = np.ones((N, N, 3)) if rgb is None else rgb; q = shrink(a, 4); c = shrink(rgb * a[..., None], 4) / np.maximum(q, 1e-4)[..., None]; c = np.where(q[..., None] > .002, c, 1); save(c, f'{OUT}/{n}.png', q)
def segd(ax, ay, bx, by): px, py, dx, dy = X - ax, Y - ay, bx - ax, by - ay; t = cl((px * dx + py * dy) / (dx * dx + dy * dy)); return np.hypot(px - t * dx, py - t * dy), t
FLAT = {}
FLAT['glow'] = lambda: flat('glow', cl(1 - RR) ** 2.2)
def _s():
    d = np.abs(X) ** .52 + np.abs(Y) ** .52; a = st(1.0, .86, d); a = np.maximum(a, .55 * cl(1 - RR * 1.35) ** 3); flat('sparkle', a)
FLAT['sparkle'] = _s
def _k(): w = .17 * (1 - ((X + .15) / 1.08) ** 2 * (X < -.15) - ((X + .15) / 1.1) ** 2 * (X >= -.15)); a = st(w, w * .45, np.abs(Y)) * (w > .004) * st(-1, -.2, X); flat('streak', a)
FLAT['streak'] = _k
FLAT['ring'] = lambda: flat('ring', st(.93, .90, RR) * st(.70, .89, RR) ** 1.6)
def _q():
    w = .70 + .035 * np.sin(TH * 7 + .5) + .03 * np.sin(TH * 13 + 2) + .02 * np.sin(TH * 23); a = st(.95, .92, RR) * st(w - .10, w + .02, RR); a *= .45 + .55 * st(.72, .90, RR); flat('shock', a)
FLAT['shock'] = _q
def _c():
    random.seed(7); D = np.full((N, N), 9.); L = np.full((N, N), 9.)
    for i in range(9):
        a = i / 9 * 6.283 + random.uniform(-.2, .2); r = .05; x, y = r * math.cos(a), r * math.sin(a); R = random.uniform(.66, .96); k = 0
        while r < R:
            r2 = r + random.uniform(.12, .22); a += random.uniform(-.28, .28); x2, y2 = min(r2, .97) * math.cos(a), min(r2, .97) * math.sin(a); d, t = segd(x, y, x2, y2); w0, w1 = [.058 * (1 - q / R) ** .8 + .006 for q in (r, min(r2, R))]; D = np.minimum(D, d - (w0 + (w1 - w0) * t)); 
            if random.random() < .5: b = a + random.choice((-.8, .8)); q = random.uniform(.08, .16); d, t = segd(x2, y2, x2 + q * math.cos(b), y2 + q * math.sin(b)); D = np.minimum(D, d - .018 * (1 - t))
            x, y, r = x2, y2, r2
    mid = RR - .11 - .03 * np.sin(TH * 5) - .02 * np.sin(TH * 9 + 1); D = np.minimum(D, mid); a = st(.012, -.004, D); lip = st(.040, .010, D) * st(-.004, .010, D); lit = cl(.5 + .9 * (Y - X) * .7); c = np.empty((N, N, 3)); c[:] = (.10, .22, .05); c = c * (1 - lip[..., None]) + np.array((.80, 1., .45)) * lip[..., None] * (.55 + .45 * lit[..., None]); flat('crack', np.maximum(a, lip * .75), c)
FLAT['crack'] = _c
def poly(P):
    ins = np.zeros((N, N), bool); D = np.full((N, N), 9.); j = len(P) - 1
    for i in range(len(P)):
        (xi, yi), (xj, yj) = P[i], P[j]; ins ^= ((yi > Y) != (yj > Y)) & (X < (xj - xi) * (Y - yi) / ((yj - yi) or 1e-9) + xi); D = np.minimum(D, segd(xi, yi, xj, yj)[0]); j = i
    return np.where(ins, -D, D)
def _b(): d = poly([(.18, .95), (-.52, -.10), (-.08, -.06), (-.26, -.95), (.55, .20), (.10, .16), (.42, .92)]); a = st(.03, .0, d); c = np.ones((N, N, 3)); flat('bolt', np.maximum(a, .5 * cl(1 - np.maximum(d, 0) / .22) ** 2.5), c)
FLAT['bolt'] = _b
def _f():
    y = (Y + 1) / 2; w = .62 * np.sqrt(cl(y * 6)) * (1 - y) ** .75; cx = .22 * np.sin(y * 4.2 + .4) * y; d = np.abs(X - cx) - w; a = st(.0, -.07, d) * (y < .985); core = st(-.10, -.38 * (1 - y * .6), d + .25 * y); c = np.array((1., .42, .06)) * (1 - core[..., None]) + np.array((1., .95, .45)) * core[..., None]; flat('flame', a, c)
FLAT['flame'] = _f
def _bb(): e = st(.92, .89, RR); rim = st(.55, .90, RR) ** 2; h = st(.24, .10, np.hypot((X + .38) * 1.0, (Y - .42) * 1.4)); h2 = .7 * st(.12, .04, np.hypot(X - .42, Y + .46)); flat('bubble', e * cl(.10 + .75 * rim + h + h2))
FLAT['bubble'] = _bb
def _d(): n = .5 + .25 * np.sin(TH * 9 + 1) + .15 * np.sin(TH * 17) + .1 * np.sin(TH * 5 + 3); w = .60 + .12 * n; a = st(.98, .80 + .08 * n, RR) * st(w - .32, w + .10, RR); flat('dust', a * .9)
FLAT['dust'] = _d
def _r(): k = .5 + .5 * np.cos(TH * 12); a = st(.30, .75, k + .16 * np.sin(TH * 5)) * cl(1 - RR) ** 1.15 * st(.03, .16, RR); flat('rays', a)
FLAT['rays'] = _r

def main():
    for n in SHEET:
        if ONLY and n not in ONLY: continue
        if n in FLAT: FLAT[n](); continue
        f, o = ART[n]; reset(3); f(); studio(PX, PX, 3, tilt=o['tilt'], pan=o['pan'], sky='#ffffff', ground='#8a80c0', amb=.7, rim='#ffffff', rimk=.7); fit(o['m']); rgb, a, _i = render(f'{OUT}/{n}', SAMP, 1); save(grade(rgb, 1.25, .84, 1.04), f'{OUT}/{n}.png', a); print('ok', n, flush=True)
    C = 128; sheet = Image.new('RGBA', (C * 8, C * 4))
    for i, n in enumerate(SHEET):
        p = f'{OUT}/{n}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGBA'); pad = 4 if n in ART else 2; q = C - pad * 2; x = np.asarray(im).astype(np.float32) / 255; x[..., :3] *= x[..., 3:]; chans = [np.asarray(Image.fromarray(x[..., k]).resize((q, q), Image.LANCZOS)) for k in range(4)]; al = np.clip(chans[3], 0, 1); rgb = np.stack([np.clip(np.where(al > .003, c / np.maximum(al, .003), 0), 0, 1) for c in chans[:3]], -1)
        if n not in FLAT:                                                       # let the colour run out under the clear edge, or the rim turns dark when it is scaled
            w = al.copy(); col = rgb * w[..., None]
            for _ in range(5):
                s = sum(np.roll(col, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))); sw = sum(np.roll(w, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))); fillm = (w < .02) & (sw > .02); col[fillm] = (s / np.maximum(sw, 1e-4)[..., None])[fillm]; w[fillm] = 1
            rgb = np.clip(col / np.maximum(w, 1e-4)[..., None], 0, 1)
        out = np.concatenate([rgb, al[..., None]], -1); cell = Image.fromarray((out * 255 + .5).astype(np.uint8)); sheet.paste(cell, (i % 8 * C + pad, i // 8 * C + pad))
    sheet.save(f'{OUT}/fx.png'); print('sheet', sheet.size)
main()
