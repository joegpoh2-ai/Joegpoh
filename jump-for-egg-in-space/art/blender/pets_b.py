"""Pet set B: Cat, Chub, Duck, Raptor, Serpent, Stag and 9 add-ons (flametail mane unihorn batwing halo tophat bowtie nightcap cape).
$PY art/blender/pets_b.py [atlas] [samples] [--draft] [--only=cat,duck] [--uv] [--anchors] [--nobake]      how a recipe works: petkit.py.   LOOK=<file.py>: run that instead of the bake (quick preview)
Sockets used here on top of petkit's seven: uni (one horn, middle of the forehead), bow (throat), cape (nape), body (middle, for rings). src/pets-b.js holds them for set A and works them out for any body that lacks them."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import petkit
from petkit import *
num = [int(a) for a in sys.argv[1:] if a.isdigit()]; SIZE = num[0] if num else 1024; SPP = num[1] if len(num) > 1 else 16
ONLY = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None); want = lambda n: ONLY is None or n in ONLY
reset(); V = np.array
def two(a, b, fn, lo, hi): return lambda P: (lambda k: {a: 1 - k, b: k})(ss(lo, hi, fn(P)))
def dist(P, c): return np.linalg.norm(P - V(c), axis=1)
def curve(K, m=14):                                         # dense smooth curve through key rows (x, y, z, r...) and its arc length
    C = catmull(V(K, float), m); return C, np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[:, :3], axis=0), axis=1))]
def near(P, C, S):                                          # nearest point of the curve: index, arc length
    i = np.empty(len(P), int)
    for a in range(0, len(P), 20000): i[a:a + 20000] = np.argmin(((P[a:a + 20000, None] - C[None, :, :3]) ** 2).sum(-1), axis=1)
    return i, S[i]
class Grow:                                                 # makes a head bigger without retyping it: shapes, paint, face and sockets all follow the same map
    def __init__(s, c, k, z0, z1): s.c, s.k, s.z = V(c), k, (z0, z1)
    def __call__(s, o): return move(o, Vector(s.c * (1 - s.k)), None, s.k)
    def P(s, P): return s.c + (P - s.c) / (1 + (s.k - 1) * ss(*s.z, P[:, 2]))[:, None]
    def paint(s, f): return lambda P, N: f(s.c + (P - s.c) / s.k, N)
    def a(s, q, e=(0, 0, 0), sc=1.0): return tuple(s.c + (V(q) - s.c) * s.k), e, tuple(V(sc) * s.k) if not np.isscalar(sc) else sc * s.k
    def face(s, eye, mouth, cheek): X = lambda x, z: (x * s.k, s.c[2] + (z - s.c[2]) * s.k); return dict(eye=(*X(*eye[:2]), eye[2] * s.k), mouth=(X(0, mouth[0])[1], mouth[1] * s.k), cheek=(*X(*cheek[:2]), cheek[2] * s.k))
def tuft(name, L, seg=7, sub=2): return join(name, [leaf('t%d' % i, *a, seg=seg, sub=sub, **k) for i, (a, k) in enumerate(L)])

# =================================================================== CAT: light-footed, wide cheeky head, tall ears, question-mark tail held high
if want('cat'):
    p = Pet('cat', dict(body=(0, .10, .26), head=(0, -.10, .47), earL=(.185, -.12, .85), tail1=(-.02, .27, .38), tail2=(-.19, .43, .62), limbL=(.10, .04, .24)),
        face=dict(eye=(.158, .650, .094), mouth=(.522, .070), cheek=(.268, .548, .046)), walk='trot', mat=dict(gloss=.22, blushAmt=.5, eye='slit', mouth='cat', iris='#7fd13b'))
    p.blob(loft('torso', [(0, -.115, .300, .140, .145, 2.1), (0, .04, .305, .132, .125, 2.1), (0, .190, .330, .152, .150, 2.1)], seg=20, sub=3, cap=(.8, .9), ref=(0, 0, 1)), 'body')
    for s, b in ((1, 'limbL'), (-1, 'limbR')):
        for y, x in ((-.135, .088), (.205, .104)):
            p.blob(loft('leg', [(s * x, y + .012, .28, .070, .080, 2), (s * x, y, .15, .056, .060, 2), (s * x, y - .006, .06, .058, .062, 2.1)], seg=12, sub=2, cap=(.5, .5)), b); p.blob(ball('paw', (s * x * 1.04, y - .034, .046), (.074, .090, .048), 2.3), b)
    p.blob(ball('neck', (0, -.125, .43), (.125, .125, .13)), 'body')
    p.blob(ball('skull', (0, -.165, .690), (.315, .250, .215), 2.25, seg=26, rings=14), 'head'); p.pair(lambda: ball('cheek', (.180, -.225, .580), (.180, .155, .118), 2.1), 'head')
    p.pair(lambda: ball('pad', (.052, -.388, .545), (.080, .060, .056), 2.0), 'head'); p.blob(ball('chin', (0, -.365, .500), (.070, .055, .040), 2), 'head')
    p.pair(lambda: loft('earr', [(.172, -.115, .790, .130, .066, 2.0), (.218, -.105, .895, .104, .052, 2.0), (.262, -.095, .995, .066, .038, 2), (.288, -.090, 1.050, .034, .026, 2)], seg=14, sub=3, cap=(.3, .9)), lambda P: (lambda k: {'head': 1 - k, 'earL': k})(ss(.84, .90, P[:, 2])))
    def fur(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .05, .95)
        c = to(c, 2, inside(oval(x, z - .27, .085, .19) + .05 * np.sin(np.arctan2(x, z - .27) * 9), .05) * (y < -.14) * (z < .52))                           # bib
        c = to(c, 2, inside(oval(ax - .045, z - .528, .098, .070), .03) * (y < -.25)); c = to(c, 2, inside(oval(ax - .115, z - .795, .034, .020), .12) * (y < -.2), 1.04)
        t = lambda x0, z0, w, h, k: 1 - ss(.85, 1.05, np.maximum(np.abs(ax - x0 - k * (z - z0)) / (w * np.clip(1 - np.abs(z - z0) / h, 0, 1) ** .5 + 1e-4), np.abs(z - z0) / h))
        top = (y < -.02) * (z > .72); c = to(c, 3, np.maximum(t(0, .855, .024, .080, 0), t(.074, .862, .020, .062, .25)) * top, .98)                          # tabby M
        for z0, k in ((.615, .10), (.555, -.16)): c = to(c, 3, (1 - ss(.75, 1.05, np.maximum(np.abs(z - z0 - k * (ax - .31)) / (.017 * np.clip((ax - .235) / .07, 0, 1) + 1e-4), 0))) * (ax > .235) * (y > -.36) * (y < -.05), .98)
        for y0, d in ((-.02, .150), (.095, .130), (.205, .115)): w = .026 * np.clip((z - .30 + .02) / d, 0, 1) ** .7; c = to(c, 3, (1 - ss(w * .8, w * 1.2 + 1e-3, np.abs(y - y0 + .10 * np.abs(ax)))) * (z > .285) * (z < .50) * (N[:, 2] > -.4), .98)
        c = to(c, 2, 1 - ss(.0, .008, z - .088 - .010 * np.sin(np.arctan2(x - np.sign(x) * .1, -(y - np.where(y < .04, -.14, .2))) * 5)))                     # socks
        toe = (np.abs(np.abs(ax - np.where(y < .04, .092, .108)) - .024) < .0055) * (z < .062) * ((np.abs(y + .235) < .05) | (np.abs(y - .10) < .05)); c = val(c, .50, toe)
        for fx, fz in ((.082, .548), (.108, .532), (.078, .520)): c = val(c, .62, inside(oval(ax - fx, z - fz, .0065, .0065), .2) * (y < -.3))
        ex, eh = .172 + .43 * (z - .79), (z - .815) / .270; c = to(c, 2, (1 - ss(.86, 1.0, np.abs(ax - ex - .008) / (.088 * np.clip(1 - eh, 0, 1) ** .85 + 1e-3))) * (N[:, 1] < -.20) * (z > .840) * (y > -.24), .84)      # inner ear
        return c
    def catform(P, N): x, y, z = P.T; ax = np.abs(x); ex, eh = .172 + .43 * (z - .79), (z - .815) / .270; return -.026 * (1 - ss(.55, 1.0, np.abs(ax - ex - .008) / (.094 * np.clip(1 - eh, 0, 1) ** .85 + 1e-3))) * (N[:, 1] < -.25) * (z > .83) * (y > -.24)
    p.skin(fur, tris=1560, soft=.045, detail=catform)
    p.add(ball('nose', (0, -.452, .580), (.034, .020, .022), 2.3, seg=10, rings=5), 'head', lambda P, N: val(zone(P, 3, .95), 1.35, P[:, 2] > .588), texel=1.3)
    p.add(tuft('ruff', [(([(.295, -.215, .600 + h), (.365, -.215, .585 + h * 1.3), (.430 + e, -.200, .560 + h * 1.9)], [.048, .040, .008], [.036, .028, .008]), dict(side=(0, .1, 1))) for h, e in ((.030, .0), (-.035, -.02))]), 'head', lambda P, N: coat(zone(P, 1, 1.02), P, .4, .8), mirror=True, texel=.8, tris=76, ao=.5)
    TC = [(0, .245, .375, .062), (-.045, .345, .420, .060), (-.120, .425, .545, .060), (-.170, .455, .720, .062), (-.185, .440, .890, .064), (-.225, .395, 1.005, .066), (-.310, .350, 1.030, .066), (-.360, .320, .965, .060), (-.345, .310, .900, .046)]
    C, S = curve(TC)
    def tail(P, N): i, s = near(P, C, S); q = s / S[-1]; c = coat(zone(P, 1), P, .3, 1.1); k = (q * 6.6) % 1; c = to(c, 3, (1 - ss(.15, .18, np.abs(k - .5))) * (q > .10) * (q < .80), .98); return to(c, 2, ss(-.004, .004, q - .815 - zig(np.arctan2(N[:, 0], N[:, 1]) / 6.283, .012, 5)), 1.03)
    p.add(loft('tail', [(*q[:3], q[3], q[3], 2) for q in TC], seg=11, sub=3, cap=(.4, .95), capn=2, ref=(1, 0, 0)), lambda P: (lambda k: {'tail1': 1 - k, 'tail2': k})(ss(.30, .52, near(P, C, S)[1] / S[-1])), tail, piece='tail', texel=.85)
    p.anchor(hat=((0, -.140, .892), (3, 0, 0), .86), horn=((.075, -.225, .868), (14, 0, 0), .85), brow=((0, -.160, .800), (-6, 0, 0), (1.18, 1.10, 1.0)), neck=((0, -.140, .415), (22, 0, 0), (.98, .98, 1.05)), back=((0, .05, .440), (80, 0, 0), 1.05), wing=((.090, .02, .425), (0, 0, 0), .92), tail=((0, .260, .375), (0, 0, 0), .90),
        uni=((0, -.275, .862), (30, 0, 0), .95), bow=((0, -.285, .405), (-14, 0, 0), .95), cape=((0, -.110, .425), (52, 0, 0), .95), body=((0, .05, .32), (12, 0, 0), .95))

# =================================================================== CHUB: a ball that eats. Hamster or bear cub: cheeks wider than the hips, dish ears, tiny hands on the tummy
if want('chub'):
    p = Pet('chub', dict(body=(0, .04, .12), head=(0, .0, .46), earL=(.245, .015, .84), tail1=(0, .37, .26), tail2=(0, .43, .28), limbL=(.330, -.120, .420)), parent=dict(limbL='body', limbR='body'),
        face=dict(eye=(.158, .660, .078), mouth=(.505, .072), cheek=(.292, .545, .056)), walk='waddle', mat=dict(gloss=.18, blushAmt=.6, eye='glossy', mouth='cat', iris='#8a4a1e'))
    p.blob(ball('belly', (0, .030, .330), (.415, .365, .325), 2.15, seg=26, rings=15), 'body'); p.blob(ball('head', (0, -.015, .620), (.335, .300, .270), 2.2, seg=26, rings=15), 'head')
    p.pair(lambda: ball('pouch', (.215, -.170, .520), (.200, .185, .150), 2.05, seg=20, rings=11), 'head'); p.blob(ball('muz', (0, -.338, .535), (.110, .070, .068), 2.1), 'head')
    p.pair(lambda: loft('arm', [(.350, -.100, .430, .070, .070, 2), (.300, -.285, .355, .062, .060, 2), (.170, -.385, .345, .058, .054, 2)], seg=12, sub=3, cap=(.6, .9)), 'limbL')
    p.pair(lambda: ball('foot', (.180, -.265, .062), (.112, .135, .062), 2.4), 'root')
    def dish(P): d = np.hypot((P[:, 0] - .262) / .085, (P[:, 2] - .905) / .082); P = P.copy(); P[:, 1] += .050 * np.clip(1 - d * d, 0, 1) * (P[:, 1] < .02); return P
    p.pair(lambda: bend(ball('ear', (.262, .020, .905), (.118, .052, .112), 2.0, seg=22, rings=15), dish), 'earL')
    def fur(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .02, .95); fr = N[:, 1] < .15
        c = to(c, 2, inside(oval(x, z - .270, .270, .245) + .02 * np.sin(np.arctan2(x, z - .27) * 14), .03) * (y < -.05) * fr)                                 # tummy
        c = to(c, 2, inside(oval(ax - .165, z - .512, .205, .112) + .02 * np.sin(np.arctan2(ax - .165, z - .51) * 11), .03) * (y < -.10) * (z > .40)); c = to(c, 2, inside(oval(x, z - .580, .090, .110), .06) * (y < -.2))      # cheeks and muzzle
        c = to(c, 2, inside(oval(ax - .120, z - .800, .044, .026), .1) * (y < -.1), 1.04)
        w = .072 * np.clip((z - .15) / .12, 0, 1) ** .5 + .006 * np.sin(z * 40); st = ((y > -.02) | (z > .80)) * (z > .16); c = to(c, 3, (1 - ss(w - .006, w + .006, ax)) * st * (1 - (y < -.150) * 1.), .98)          # one broad stripe down the back
        w2 = .034 * np.clip(1 - ((z - .43) / .19) ** 2, 0, 1) ** .6; c = to(c, 3, (1 - ss(w2 * .85, w2 * 1.1 + 1e-3, np.abs(ax - .200 - .010 * np.sin(z * 30)))) * (y > .06), .98)
        c = to(c, 2, (dist(np.stack([ax, y * 0, z], 1), (.262, 0, .905)) < .088) * (y < .035) * (N[:, 1] < .1) * (z > .825), .84)                                             # ear dish
        c = to(c, 2, inside(oval(ax - .160, z - .345, .058, .060), .08) * (y < -.345), 1.04); fg = (np.abs(ax - .142 - .0) < .0055) | (np.abs(ax - .170) < .0055); c = val(c, .55, fg * (y < -.42) * (z < .345) * (z > .29))      # hands
        so = (y < -.345) * (z < .13); c = to(c, 2, so * inside(oval(ax - .180, z - .062, .098, .056), .05)); c = to(c, 3, so * inside(oval(ax - .180, z - .050, .048, .028), .1), .9)
        for dx in (-.058, 0, .058): c = to(c, 3, so * inside(oval(ax - .180 - dx, z - .096 + dx * dx * 5, .0165, .0150), .12), .9)                               # paw pads
        return c
    p.skin(fur, tris=1720, soft=.055)
    p.add(ball('nose', (0, -.402, .580), (.037, .024, .026), 2.4, seg=10, rings=5), 'head', lambda P, N: val(zone(P, 3, .55), 2.2, inside(oval(P[:, 0] + .010, P[:, 2] - .594, .014, .007), .2)), texel=1.3)
    p.add(fuse('puff', [ball('f', (x, y, z), (r, r, r), 2) for x, y, z, r in ((0, .395, .270, .075), (.045, .415, .250, .048), (-.045, .415, .250, .048), (.0, .420, .315, .046), (.0, .450, .275, .046))], voxel=.011, smooth_it=2, tris=130), 'tail1', lambda P, N: zone(P, 2, 1.04), piece='tail', texel=.8)
    p.add(tuft('fringe', [(([(x * .3, -.075, .868), (x * .8, -.130, .925 + h * .4), (x * 1.7, -.195, .930 + h)], [.034, .036, .012], [.026, .022, .009]), {}) for x, h in ((-.040, .010), (.002, .045), (.048, .005))], seg=6, sub=2), 'head', lambda P, N: zone(P, 1, 1.05), texel=.8, tris=100, ao=.4)
    p.anchor(hat=((0, -.020, .862), (3, 0, 0), 1.10), horn=((.115, -.080, .842), (6, 14, 0), 1.0), brow=((0, -.015, .775), (-8, 0, 0), (1.18, 1.20, 1.0)), neck=((0, .000, .430), (8, 0, 0), (2.62, 2.32, 1.35)), back=((0, .390, .42), (-4, 0, 0), 1.1), wing=((.16, .33, .50), (0, 0, 0), 1.05), tail=((0, .36, .20), (0, 0, 0), .95),
        uni=((0, -.165, .850), (22, 0, 0), 1.0), bow=((0, -.385, .405), (-10, 0, 0), 1.12), cape=((0, .040, .500), (4, 0, 0), (2.05, 1.95, 1.15)), body=((0, .03, .33), (14, 0, 0), 1.6))

# =================================================================== DUCK: a bath toy come alive. Boat body, tail in the air, round head on a neck, broad smiling bill
if want('duck'):
    p = Pet('duck', dict(body=(0, .06, .16), head=(0, -.13, .52), earL=(.02, -.10, .96), tail1=(0, .36, .32), tail2=(0, .45, .42), limbL=(.225, -.040, .370)), parent=dict(limbL='body', limbR='body'),
        face=dict(eye=(.118, .775, .078), mouth=(.60, .001), cheek=(.188, .668, .040)), walk='waddle', mat=dict(gloss=.50, blushAmt=.55, eye='glossy', mouth='none', iris='#3a6cf0'))
    G = Grow((0, -.13, .60), 1.17, .52, .60); p.face = G.face((.118, .775, .080), (.60, .001), (.180, .672, .040))
    p.blob(ball('hull', (0, .060, .268), (.275, .290, .215), 2.2, seg=26, rings=14), 'body'); p.blob(ball('chest', (0, -.095, .290), (.240, .195, .205), 2.05, seg=22, rings=12), 'body')
    p.blob(loft('stern', [(0, .21, .315, .170, .130, 2.1), (0, .325, .395, .108, .085, 2.1), (0, .385, .485, .050, .045, 2)], seg=16, sub=3, cap=(.5, .9), ref=(0, 0, 1)), two('body', 'tail1', lambda P: P[:, 1], .24, .36))
    p.blob(loft('neck', [(0, -.090, .38, .165, .155, 2), (0, -.115, .49, .138, .132, 2), (0, -.130, .60, .150, .145, 2)], seg=16, sub=2), two('body', 'head', lambda P: P[:, 2], .43, .57))
    p.blob(G(ball('skull', (0, -.150, .745), (.232, .215, .205), 2.1, seg=24, rings=14)), 'head'); p.pair(lambda: G(ball('cheek', (.115, -.205, .685), (.132, .122, .108), 2)), 'head')
    def down_(P, N):
        z0 = P[:, 2]; P = G.P(P); x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .05, .95)
        c = to(c, 2, inside(oval(x, z - .235, .200, .190), .03) * (N[:, 1] < .0) * (y < .0) * (z < .46)); row = z * 15; i = np.floor(row); u = (x * 11 + .5 * (i % 2)) % 1 - .5; v = row - i
        c = val(c, .82, inside(oval(x, z - .235, .185, .175), .05) * (np.abs(v - (.30 + 1.4 * u * u)) < .08) * (y < -.05) * (N[:, 1] < 0) * (z < .40) * (z > .10))
        c = to(c, 2, (np.abs(z0 - .500 - .012 * np.sin(np.arctan2(x, -y - .11) * 7)) < .019) * (y < .12), 1.03)                                              # collar ring
        c = to(c, 2, ss(-.004, .004, z + y * .75 - .725 - zig(np.arctan2(x, .1), .012, 9)) * (y > .24), 1.02); c = to(c, 2, inside(oval(ax - .100, z - .885, .030, .018), .15) * (y < -.15), 1.05)
        return c
    p.skin(down_, tris=1240, soft=.05)
    def bill(P, N):
        x, y, z = P.T; c = zone(P, 3, 1.03); c = val(c, 1.10, ss(.4, .9, N[:, 2])); c = val(c, .40, inside(oval(np.abs(x) - .034, y + .425, .010, .017), .2) * (N[:, 2] > .3)); return val(c, .72, 0 * z)
    up = loft('bill', [(0, -.310, .708, .100, .064, 2.2), (0, -.370, .695, .112, .050, 2.3), (0, -.430, .676, .132, .034, 2.4), (0, -.485, .680, .124, .027, 2.4), (0, -.522, .694, .084, .019, 2.2)], seg=16, sub=2, cap=(.2, .8), capn=2, ref=(0, 0, 1)); p.add(G(move(up, (0, 0, -.012))), 'head', G.paint(lambda P, N: bill(P + V((0, 0, .012)), N)), texel=1.15)
    p.add(G(loft('billlow', [(0, -.310, .640, .074, .030, 2.2), (0, -.390, .622, .092, .022, 2.3), (0, -.440, .624, .076, .014, 2.3)], seg=12, sub=2, cap=(.2, .8), capn=1, ref=(0, 0, 1))), 'head', G.paint(lambda P, N: val(zone(P, 3, .88), .5, (N[:, 2] > .3) * 1.)), texel=.9)
    wg = [leaf('w0', [(.225, -.120, .325), (.288, -.010, .355), (.300, .100, .360), (.280, .200, .385)], [.075, .118, .112, .050], [.036, .046, .040, .024], seg=12, sub=2, face=(1, 0, .15))] + [leaf('w%d' % i, [(.275, .090, z), (.302, .190, z + .010 + e * .3), (.306 + .01 * i, .285 - .03 * i, z + .035 + e)], [.045, .050, .018], [.030, .026, .012], seg=8, sub=2, face=(1, 0, .15)) for i, (z, e) in enumerate(((.420, .045), (.360, .030), (.300, .015)))]
    p.add(join('wing', wg), 'limbL', lambda P, N: (lambda a: to(val(coat(zone(P, 1, .97), P, .1, .6), .80, np.abs(a - .175 - .3 * np.abs((P[:, 2] * 7.5) % 1 - .5) ** 2) < .006), 2, ss(-.004, .004, a - .300 - zig(P[:, 2], .010, 14)), 1.02))(P[:, 1] + .12), mirror=True, texel=.8, ao=.75, tris=260)
    ft = [leaf('toe%d' % i, [(.105, .015, .030), (.105 + dx * .6, -.060, .030), (.105 + dx * 1.15, -.150 + abs(dx) * .35, .026)], [.024, .034, .026], [.026, .026, .022], seg=8, sub=1, side=(1, 0, 0)) for i, dx in enumerate((-.070, 0, .070))]
    p.add(fuse('foot', ft + [slab('web', [(.085, .0), (.125, .0), (.175, .125), (.105, .150), (.035, .125)], .024, .006, 1) if False else ball('web', (.105, -.075, .024), (.070, .070, .018), 2.4), loft('shank', [(.105, .030, .15, .032, .032, 2), (.105, .020, .03, .034, .034, 2)], seg=8, sub=1)], voxel=.009, smooth_it=3, tris=120), 'root', lambda P, N: val(zone(P, 3, 1.0), .74, line(np.abs(P[:, 0] - .105) - .045 * ss(.03, -.14, P[:, 1]), .006) * (N[:, 2] > .3) * (P[:, 1] < -.02)), mirror=True, texel=.7)
    p.add(tuft('quiff', [(([(x * .2, -.120, .990), (x * .7, -.105, 1.060 + h * .5), (x * 1.5, -.165 - h * .4, 1.095 + h)], [.030, .034, .010], [.026, .022, .009]), {}) for x, h in ((-.045, -.012), (.006, .030), (.050, -.022))], seg=7, sub=2), 'head', lambda P, N: zone(P, 1, 1.05), texel=.8, tris=110, ao=.4)
    p.add(tuft('tailf', [(([(x * .3, .330, .435), (x, .410, .505 + h * .5), (x * 1.4, .420 - h, .580 + h)], [.044, .044, .012], [.026, .022, .010]), {}) for x, h in ((-.055, .0), (.055, .0), (0, .035))], seg=8, sub=2), 'tail1', lambda P, N: zone(P, 2, 1.03), piece='tail', texel=.7, tris=130)
    p.anchor(hat=G.a((0, -.140, .930), (3, 0, 0), .82), horn=G.a((.070, -.180, .905), (12, 10, 0), .76), brow=G.a((0, -.145, .855), (-8, 0, 0), (.84, .90, .85)), neck=((0, -.105, .470), (4, 0, 0), (1.08, 1.08, 1.0)), back=((0, .190, .480), (62, 0, 0), .95), wing=((.120, .060, .440), (0, 0, 0), .95), tail=((0, .320, .360), (0, 0, 0), .80),
        uni=G.a((0, -.240, .905), (24, 0, 0), .8), bow=((0, -.255, .455), (-16, 0, 0), .92), cape=((0, -.080, .480), (38, 0, 0), 1.06), body=((0, .04, .29), (10, 0, 0), 1.2))

# =================================================================== RAPTOR: king of the perch. Wings thrown open, chest out, swept crest, hooked beak, big talons, long plume
if want('raptor'):
    p = Pet('raptor', dict(body=(0, .06, .26), head=(0, -.05, .62), earL=(.03, -.02, .93), tail1=(0, .20, .28), tail2=(0, .44, .16), limbL=(.165, .060, .560)), parent=dict(limbL='body', limbR='body'),
        face=dict(eye=(.112, .800, .074), mouth=(.60, .001), cheek=(.18, .70, .0)), walk='swoop', mat=dict(gloss=.24, blushAmt=0, eye='fierce', mouth='none', iris='#ffb020'))
    G = Grow((0, -.05, .66), 1.17, .60, .70); p.face = G.face((.112, .800, .078), (.60, .001), (.18, .70, .0))
    p.blob(loft('chest', [(0, .130, .225, .115, .110, 2), (0, .060, .320, .188, .178, 2.1), (0, -.005, .450, .224, .205, 2.1), (0, -.020, .580, .185, .170, 2.05), (0, -.040, .680, .150, .145, 2)], seg=22, sub=3, cap=(.7, .6)), 'body')
    p.blob(G(ball('skull', (0, -.080, .800), (.205, .205, .175), 2.15, seg=22, rings=13)), 'head'); p.pair(lambda: G(loft('brow', [(.020, -.268, .842, .030, .030, 2), (.100, -.240, .892, .038, .036, 2), (.185, -.135, .925, .028, .026, 2)], seg=10, sub=2)), 'head')
    p.pair(lambda: loft('thigh', [(.112, .060, .330, .105, .115, 2), (.125, .015, .215, .092, .098, 2), (.120, .0, .130, .050, .052, 2)], seg=12, sub=2, cap=(.7, .7)), 'root')
    def feath(P, N):
        P = G.P(P); x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .1, .95)
        bib = inside(oval(x, z - .450, .165, .205), .04) * (N[:, 1] < -.15) * (y < .02) * (z < .69); c = to(c, 2, bib); row = z * 17; i = np.floor(row); u = (x * 13 + .5 * (i % 2)) % 1 - .5; v = row - i
        c = to(c, 1, bib * (np.abs(v - (.28 + 1.5 * u * u)) < .095) * (z < .62), .94)
        m = inside(oval(ax - .108, z - .790, .112, .100), .04) * (y < -.12) * (N[:, 1] < -.1); c = to(c, 2, m, 1.03); c = to(c, 2, (np.abs(ax) < .055) * (z < .80) * (z > .66) * (y < -.15), 1.03)
        c = to(c, 3, (1 - ss(.80, 1.0, oval(ax - .200, z - .765 + .35 * (ax - .2), .030, .012))) * (y < -.05), .95); cf = z + .02 * np.sin(np.arctan2(x - np.sign(x) * .12, -y) * 8); c = val(c, .80, (np.abs(cf - .235) < .008) * (ax > .05) * (z < .30)); c = val(c, .84, (np.abs(cf - .295) < .007) * (ax > .09) * (z < .32))
        return c
    p.skin(feath, tris=1080, soft=.04)
    bk = lambda P, N: val(val(zone(P, 3, 1.06), .55, line(P[:, 2] - .742 + 1.6 * P[:, 0] ** 2 - .25 * (P[:, 1] + .30), .005) * (P[:, 1] < -.27) * (N[:, 2] < .4)), .45, inside(oval(np.abs(P[:, 0]) - .036, P[:, 2] - .785, .010, .008), .2) * (P[:, 1] < -.29))
    p.add(G(loft('beak', [(0, -.240, .770, .086, .070, 2.2), (0, -.320, .772, .078, .066, 2.1), (0, -.385, .742, .058, .054, 2.1), (0, -.415, .690, .034, .036, 2), (0, -.420, .645, .010, .012, 2)], seg=13, sub=3, cap=(.3, .9), capn=2, ref=(0, -1, .6))), 'head', G.paint(bk), texel=1.2, tris=200)
    p.add(G(loft('beaklow', [(0, -.250, .700, .060, .030, 2.2), (0, -.320, .688, .050, .026, 2.1), (0, -.362, .684, .026, .016, 2)], seg=9, sub=1, cap=(.3, .8), capn=1, ref=(0, 0, 1))), 'head', lambda P, N: zone(P, 3, .84), texel=.8)
    crest = [([(.018 + k * .020, -.120 + k * .030, .955 - k * .010), (.030 + k * .040, .000 + k * .03, 1.050 + .050 * (1 - k)), (.040 + k * .070, .150 + k * .02, 1.090 + .070 * (1 - k)), (.040 + k * .085, .270, 1.040 + .080 * (1 - k))], [.034, .054, .054, .012], [.026, .024, .020, .008]) for k in (0, .55, 1.15)]
    p.add(G(tuft('crest', [(a, dict(side=(.9, 0, .25))) for a in crest], seg=8, sub=2)), 'earL', G.paint(lambda P, N: to(coat(zone(P, 1, 1.03), P, .9, 1.2), 3, ss(-.004, .004, P[:, 1] - .125 + zig(P[:, 0], .012, 26)), 1.02)), piece='crest', mirror=True, tris=170, ao=.6)
    S0, W0 = V((.150, .060, .560)), V((.355, .105, .690)); F = []
    for i, (an, L) in enumerate(((86, .42), (66, .50), (46, .54), (26, .52), (6, .46), (-16, .40), (-40, .32))): q = math.radians(an); d = V((math.cos(q), .16, math.sin(q))); s_ = (-math.sin(q), 0, math.cos(q)); b0 = S0 + (W0 - S0) * (1 - .14 * i) + V((0, .010 * i, 0)); F.append(leaf('p%d' % i, [b0 + d * L * u + V((0, .10 * u * u, .045 * u * u)) for u in (0, .45, .80, 1.0)], [.040, .074, .070, .022], [.020, .021, .016, .009], seg=8, sub=2, side=s_))
    for i, (an, L) in enumerate(((78, .24), (52, .28), (26, .29), (0, .27), (-28, .24), (-54, .19))): q = math.radians(an); d = V((math.cos(q), .06, math.sin(q))); s_ = (-math.sin(q), 0, math.cos(q)); b0 = S0 + (W0 - S0) * (.94 - .17 * i) + V((0, -.030, 0)); F.append(leaf('c%d' % i, [b0 + d * L * u + V((0, .06 * u * u, 0)) for u in (0, .55, 1.0)], [.050, .074, .034], [.026, .024, .012], seg=8, sub=2, side=s_))
    F.append(loft('spar', [(.120, .030, .535, .080, .066, 2), (.240, .055, .630, .070, .056, 2), (.345, .080, .715, .054, .046, 2), (.372, .090, .765, .034, .030, 2)], seg=11, sub=2, cap=(.6, .9), ref=(0, 1, 0)))
    def wing(P, N):
        u = W0 - S0; t = np.clip(((P - S0) @ u) / (u @ u), 0, 1.0); r = np.linalg.norm((P - S0 - t[:, None] * u) * V([1, .3, 1]), axis=1); an = np.arctan2(P[:, 2] - .62, P[:, 0] - .24); r = r + .012 * np.sin(an * 21); c = coat(zone(P, 1, 1.0), P, .4, 1.2)
        c = to(c, 2, ss(.185, .193, r), 1.02); c = to(c, 3, ss(.350, .358, r), 1.02); return val(c, .84, (np.abs(r - .100) < .006))
    p.add(join('wing', F), 'limbL', wing, piece='wings', mirror=True, texel=.80, ao=.75, tris=560)
    T_ = [leaf('q%d' % i, [(x * .25, .165, .275 - abs(x) * .1), (x * .6, .300, .165), (x, .470 + e, .110 + abs(x) * .16), (x * 1.30, .620 + e, .165 + abs(x) * .25), (x * 1.45, .690 + e * .8, .290 + e + abs(x) * .1)], [.046, .056, .068, .086, .030], [.032, .028, .022, .020, .012], seg=8, sub=3) for i, (x, e) in enumerate(((0, .07), (.125, .0), (-.125, .0)))]
    def plume(P, N): x, y, z = P.T; c = coat(zone(P, 1, 1.0), P, .0, .5); m = np.abs(x) < .068; q = np.where(m, y - .07, y); c = to(c, 2, ss(.445, .453, q + zig(x, .008, 24)), 1.02); w = q * .72 + z * .70; xe = np.where(m, 0, np.sign(x) * .170); return to(c, 3, inside(oval(x - xe, w - np.where(m, .625, .580), .046, .062), .06) * (q > .5), 1.0)
    p.add(join('plume', T_), two('tail1', 'tail2', lambda P: P[:, 1], .30, .50), plume, piece='tail', texel=.8, tris=300, ao=.8)
    def talon(s): return [loft('sh', [(.120, .010, .165, .034, .034, 2), (.120, .000, .055, .030, .032, 2)], seg=8, sub=1, capn=1)] + [loft('t%d' % i, [(.120, -.005, .048, .032, .030, 2), (.120 + dx, dy * .75, .040, .028, .027, 2), (.120 + dx * 1.35, dy * 1.15, .030, .026, .026, 2)], seg=7, sub=1, cap=(.4, .9), capn=1, ref=(0, 0, 1)) for i, (dx, dy) in enumerate(((-.062, -.095), (0, -.125), (.062, -.095), (0, .085)))]
    p.add(join('feet', talon(1)), 'root', lambda P, N: val(zone(P, 3, 1.05), .66, (np.abs((dist(P, (.12, 0, .05)) * 34) % 1 - .5) > .39) * (N[:, 2] > -.2)), mirror=True, texel=.7)
    p.add(join('claws', [loft('k%d' % i, [(.120 + dx, dy, .036, .019, .019, 2), (.120 + dx * 1.25, dy * 1.22, .030, .015, .016, 2), (.120 + dx * 1.42, dy * 1.40, .006, .004, .004, 2)], seg=6, sub=1, cap=(.3, .8), capn=1, ref=(0, 0, 1)) for i, (dx, dy) in enumerate(((-.084, -.108), (0, -.142), (.084, -.108), (0, .100)))]), 'root', lambda P, N: zone(P, 2, .92), mirror=True, texel=.6)
    p.anchor(hat=G.a((0, -.075, .958), (2, 0, 0), .80), horn=G.a((.090, -.120, .935), (4, 14, 0), .76), brow=G.a((0, -.075, .895), (-8, 0, 0), (.80, .88, .85)), neck=((0, -.030, .640), (10, 0, 0), (1.14, 1.12, 1.05)), back=((0, .215, .470), (-12, 0, 0), .85), wing=((.10, .150, .560), (0, 0, 0), .95), tail=((0, .185, .270), (0, 0, 0), .90),
        uni=G.a((0, -.200, .930), (26, 0, 0), .8), bow=((0, -.225, .600), (-6, 0, 0), .90), cape=((0, -.010, .640), (6, 0, 0), (1.20, 1.16, 1.05)), body=((0, .02, .42), (14, 0, 0), .95))

# =================================================================== SERPENT: a coil with a curious head on top. S-shaped neck, frilled ear fins, crest, tail tip raised beside it
if want('serpent'):
    K = [(-.570, -.105, .430, .020), (-.590, -.150, .330, .044), (-.545, -.225, .205, .066), (-.420, -.265, .115, .086)]; O_ = (0, .055)
    ring_ = lambda a, R, z, r: (O_[0] + R * math.sin(math.radians(a)), O_[1] - R * math.cos(math.radians(a)), z, r)
    K += [ring_(-28, .325, .100, .100), ring_(20, .310, .104, .106), ring_(70, .305, .106, .110), ring_(120, .305, .108, .112), ring_(170, .300, .110, .112), ring_(220, .295, .112, .112), ring_(268, .280, .125, .112), ring_(312, .235, .175, .112), ring_(355, .195, .245, .112), ring_(402, .175, .290, .112), ring_(450, .165, .305, .112), ring_(500, .165, .330, .112)]
    K += [(-.020, .205, .410, .112), (-.015, .160, .530, .108), (0, .060, .630, .104), (0, -.030, .720, .102), (0, -.080, .800, .110)]
    C, S = curve(K, 10); L_ = S[-1]; ln = lambda i: S[i * 10]; TIP, UP = ln(3), ln(16)
    p = Pet('serpent', dict(body=(0, .16, .34), head=(0, -.030, .70), earL=(.195, -.045, .850), tail1=(-.400, -.255, .115), tail2=(-.555, -.200, .230), limbL=(.1, 0, .2)), parent=dict(tail1='root'),
        face=dict(eye=(.150, .845, .086), mouth=(.690, .110), cheek=(.205, .735, .044)), walk='slither', mat=dict(gloss=.50, blushAmt=.45, eye='slit', mouth='fang', iris='#ffd23a'))
    def wt(P):
        i, s = near(P, C, S); b = ss(ln(12), ln(17), s); h = ss(ln(19), ln(20.6 if False else 20), s); t = ss(ln(4), ln(2), s); t2 = ss(ln(2.6 if False else 3), ln(1), s); return {'root': (1 - b) * (1 - t), 'body': b * (1 - h), 'head': h, 'tail1': t * (1 - t2), 'tail2': t * t2}
    p.blob(loft('coil', [(*q[:3], q[3], q[3], 2) for q in K], seg=16, sub=5, cap=(.9, .5), ref=(.05, 0, 1)), wt)
    G = Grow((0, -.06, .78), 1.18, .70, .78); p.face = G.face((.150, .845, .086), (.690, .110), (.205, .735, .044))
    p.blob(G(ball('skull', (0, -.115, .845), (.235, .220, .165), 2.2, seg=24, rings=13)), 'head'); p.blob(G(loft('snout', [(0, -.16, .800, .205, .115, 2.3), (0, -.300, .770, .185, .092, 2.35), (0, -.365, .762, .150, .074, 2.3)], seg=20, sub=3, cap=(.4, .85), ref=(0, 0, 1))), 'head')
    p.pair(lambda: G(ball('jowl', (.150, -.130, .755), (.110, .130, .085), 2)), 'head'); p.pair(lambda: G(ball('eyeb', (.148, -.215, .860), (.092, .080, .092), 2.05)), 'head')
    def skin_(P, N):
        i, s = near(P, C, S); P = G.P(P); x, y, z = P.T; ax = np.abs(x); hd = (z > .69) & (y < .02); c = coat(zone(P, 1), P, .0, 1.0); k = ss(ln(14), ln(18), s)[:, None]; T = np.gradient(C[:, :3], axis=0)[i]; T /= np.linalg.norm(T, axis=1)[:, None]
        out = np.stack([x, y - O_[1], 0 * x], 1); out /= np.maximum(np.linalg.norm(out, axis=1), 1e-4)[:, None]; b = (out * .42 + V((0, 0, -.90))) * (1 - k) + V((0, -.95, -.28)) * k; b = b - T * (b * T).sum(1, keepdims=True); b /= np.maximum(np.linalg.norm(b, axis=1), 1e-4)[:, None]; f = (N * b).sum(1)
        be = ss(.42, .47, f) * ~hd; c = to(c, 2, be, 1.02); g_ = (s * 17) % 1; c = val(c, .66, be * (1 - ss(.0, .16, g_))); c = val(c, 1.07, be * ss(.55, .9, g_))
        q = (s * 5.2) % 1; w = .19 * np.clip(.55 - f, 0, 1.2) ** .7; c = to(c, 3, (1 - ss(w - .02, w + .02, np.abs(q - .5))) * (f < .36) * ~hd, .98); c = to(c, 1, (1 - ss(w * .42 - .02, w * .42 + .02, np.abs(q - .5))) * (f < .05) * ~hd, 1.06)      # bands with a light heart
        c = to(c, 3, ss(ln(2) + .01, ln(2) - .0, s) * ~hd, 1.0)
        jaw = (1 - ss(.0, .006, z - .722 - .06 * ss(.05, .23, ax) + .02 * ss(-.2, -.4, y))) * (y < .0) * (z > .62) * hd; c = to(c, 2, jaw, 1.02)
        c = val(c, .35, inside(oval(ax - .058, z - .800, .013, .010), .15) * (y < -.38)); c = to(c, 3, inside(oval(ax - .0, y + .16, .036, .085), .08) * (N[:, 2] > .55) * hd, .98); c = to(c, 3, inside(oval(ax - .090, y + .10, .026, .044), .1) * (N[:, 2] > .4) * hd, .98)
        for fy, fz, r in ((-.150, .770, .014), (-.110, .795, .010), (-.105, .755, .010)): c = to(c, 3, inside(oval(y - fy, z - fz, r, r), .1) * (ax > .17) * hd, .95)
        return c
    p.skin(skin_, tris=2050, mirror=False, soft=.05, smooth_it=6, voxel=.0125)
    def finweb(tips, dep=.022, sc=.80):                     # spines with a plump scalloped web between them
        Q = [V(q) for q in tips]; o = V((0, 0)); out = [o + V((0, .045)), Q[0]]
        for a, b in zip(Q, Q[1:]): m = (a + b) / 2 * sc; out += [m * .35 + a * .55 + b * .07, m, m * .35 + b * .55 + a * .07, b]
        out += [o + V((0, -.045))]; return slab('web', out, dep, .008, 1), [loft('sp%d' % i, [(q[0] * u, 0, q[1] * u, r, r, 2) for u, r in ((-.02, .026), (.5, .020), (1.03, .012))], seg=6, sub=1, cap=(0, .9), capn=1) for i, q in enumerate(Q)]
    web, sp = finweb(((.150, .235), (.250, .150), (.275, .030), (.200, -.075))); R_ = rot(0, 0, -34) @ rot(-14, 0, 0); [G(move(o, (.190, -.050, .850), R_)) for o in (web, *sp)]
    p.add(web, 'earL', G.paint(lambda P, N: val(coat(zone(P, 3, 1.03), P, .7, 1.1), .90, ss(.16, .02, dist(P, (.19, -.05, .85))))), piece='fins', mirror=True, uv='smart', texel=.8, ao=.7); p.add(join('spines', sp), 'earL', lambda P, N: zone(P, 1, 1.04), piece='fins', mirror=True, texel=.6, ao=.6)
    pl = []
    for i, (y, z, r, a) in enumerate(((-.060, .985, .056, 2), (.065, .955, .062, 28), (.135, .815, .058, 62), (.205, .660, .052, 66))):
        o = slab('pl%d' % i, [(-r * .95, -.035), (-r * .55, r * .75), (r * .45, r * 1.55), (r * .55, r * .70), (r * .95, -.035)], .040, .013, 1); move(o, (0, y, z), rot(-a, 0, 0) @ rot(0, 0, 90)); pl.append((G(o) if i < 2 else o, 'head' if i < 2 else 'body'))
    for b in ('head', 'body'): p.add(join('crest_' + b, [o for o, q in pl if q == b]), b, lambda P, N: zone(P, 3, 1.0), piece='crest', texel=.8, tris=56)
    lf = slab('leaf', [(0, -.05), (.040, -.025), (.095, .030), (.085, .085), (.035, .115), (0, .185), (-.035, .115), (-.085, .085), (-.095, .030), (-.040, -.025)], .040, .014, 1); M_ = rot(-14, 6, 22); move(lf, (-.566, -.095, .460), M_)
    p.add(lf, 'tail2', lambda P, N: val(zone(P, 3, 1.05), .75, line((P - V((-.566, -.095, .460))) @ V(M_ @ Vector((1, 0, 0))), .008)), piece='tail', uv='smart')
    p.anchor(hat=G.a((0, -.105, 1.000), (2, 0, 0), .84), horn=G.a((.105, -.130, .985), (4, 14, 0), .80), brow=G.a((0, -.120, .945), (-8, 0, 0), (.94, .96, .9)), neck=((0, .040, .640), (40, 0, 0), (.80, .80, .95)), back=((0, .245, .560), (-24, 0, 0), .72), wing=((.085, .200, .520), (0, 0, 0), .90), tail=((-.545, -.190, .230), (0, 0, 118), .62),
        uni=G.a((0, -.235, .975), (28, 0, 0), .85), bow=((0, -.075, .610), (-14, 0, 0), .78), cape=((0, .080, .630), (26, 0, 0), .86), body=((0, .05, .30), (10, 0, 0), 1.25))

# =================================================================== STAG: tall and proud. Long legs, neck up, leaf ears, velvet antlers, chest fluff, flicked tail
if want('stag'):
    p = Pet('stag', dict(body=(0, .10, .50), head=(0, -.23, .78), earL=(.165, -.245, 1.035), tail1=(0, .28, .60), tail2=(0, .34, .68), limbL=(.085, .03, .50)),
        face=dict(eye=(.148, .965, .088), mouth=(.838, .050), cheek=(.170, .870, .036)), walk='prance', mat=dict(gloss=.20, blushAmt=.45, eye='tall', mouth='smile', iris='#8a5a2e'))
    G = Grow((0, -.24, .84), 1.16, .78, .86); p.face = G.face((.148, .965, .088), (.838, .050), (.170, .870, .036))
    p.blob(loft('torso', [(0, -.140, .560, .132, .145, 2.1), (0, .030, .535, .124, .125, 2.1), (0, .195, .555, .138, .140, 2.1)], seg=20, sub=3, cap=(.8, .9), ref=(0, 0, 1)), 'body')
    for s, b in ((1, 'limbL'), (-1, 'limbR')):
        for y, x, bk_ in ((-.150, .078, 0), (.205, .088, .03)):
            p.blob(loft('leg', [(s * x, y, .520, .080, .098, 2), (s * x, y + bk_ * .3, .375, .055, .066, 2), (s * x, y + bk_, .235, .036, .041, 2), (s * x, y + bk_ * .4, .125, .035, .039, 2), (s * x, y + .005, .070, .043, .046, 2)], seg=12, sub=2, cap=(.6, .3)), b)
    p.blob(loft('neck', [(0, -.140, .590, .118, .130, 2), (0, -.205, .710, .098, .104, 2), (0, -.235, .820, .108, .112, 2)], seg=16, sub=3), two('body', 'head', lambda P: P[:, 2], .66, .84))
    p.blob(G(ball('skull', (0, -.270, .975), (.222, .205, .185), 2.15, seg=24, rings=13)), 'head'); p.pair(lambda: G(ball('cheek', (.095, -.330, .890), (.122, .120, .095), 2)), 'head')
    p.blob(G(loft('muz', [(0, -.360, .885, .112, .090, 2.1), (0, -.460, .868, .096, .076, 2.2), (0, -.505, .866, .086, .068, 2.2)], seg=16, sub=2, cap=(.4, .9), ref=(0, 0, 1))), 'head')
    def fur(P, N):
        P = G.P(P)
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .2, 1.1)
        c = to(c, 2, inside(oval(x, z - .600, .078, .135) + .06 * np.sin(np.arctan2(x, z - .6) * 9), .05) * (y < -.16) * (z < .80)); c = to(c, 2, (N[:, 2] < -.55) * (z > .36) * (z < .52) * (np.abs(y - .03) < .16) * 1.)      # chest, tummy
        c = to(c, 2, inside(oval(x, z - .865, .118, .078), .04) * (y < -.42)); c = to(c, 2, inside(oval(ax - .150, z - 1.075, .046, .024), .12) * (y < -.25), 1.04)
        for a, b_, r in ((-.055, .635, .026), (.035, .655, .022), (.115, .640, .027), (.200, .665, .022), (-.005, .590, .018), (.075, .580, .021), (.165, .590, .020)): c = to(c, 2, inside(oval(y - a, z - b_, r, r * .85), .08) * (ax > .04), 1.05)      # fawn spots
        c = to(c, 2, inside(oval(x, z - .600, .070, .075), .06) * (y > .26)); c = val(c, .88, (1 - ss(.018, .026, ax)) * (y > -.12) * (z > .60) * (y < .30)); c = val(c, .84, 1 - ss(.10, .22, z)); return c
    p.skin(fur, tris=1560, soft=.04)
    p.add(join('hoof', [loft('h%d' % i, [(x, y - .000, .082, .047, .049, 2.1), (x, y - .006, .055, .053, .056, 2.2), (x, y - .016, .004, .060, .070, 2.4)], seg=11, sub=1, cap=(.1, .10), capn=1) for i, (x, y) in enumerate(((.078, -.150), (.088, .213)))]), 'limbL', lambda P, N: val(val(zone(P, 3, .92), .45, (np.abs(P[:, 0] - np.where(P[:, 1] < .03, .078, .088)) < .006) * (P[:, 1] < np.where(P[:, 1] < .03, -.19, .175))), 1.2, line(P[:, 2] - .074, .006)), mirror=True, texel=.8)
    p.add(G(ball('nose', (0, -.557, .898), (.044, .026, .028), 2.4, seg=10, rings=5)), 'head', G.paint(lambda P, N: val(zone(P, 3, .62), 2.0, inside(oval(P[:, 0] + .012, P[:, 2] - .912, .016, .008), .2))), texel=1.3)
    L = [(.160, -.255, 1.030), (.260, -.245, 1.085), (.370, -.255, 1.100), (.480, -.285, 1.060)]
    def ear(P, N): c = coat(zone(P, 1), P, .9, 1.2); A = V(L); t = np.clip((P[:, 0] - .16) / .32, 0, 1); zc = np.interp(P[:, 0], A[:, 0], A[:, 2]); return to(c, 2, (1 - ss(.85, 1.0, np.abs(P[:, 2] - zc) / (.052 * np.sin(np.clip(t * .9 + .08, 0, 1) * math.pi) ** .7 + 1e-3))) * (N[:, 1] < -.15), .84)
    e_ = leaf('ear', L, [.044, .078, .072, .012], [.034, .030, .026, .010], seg=12, sub=3, face=(-.15, -1, .25)); p.add(G(e_), 'earL', G.paint(ear), piece='ears', mirror=True, tris=170, ao=.6)
    B_ = lambda n, k, r: loft(n, [(*q, a_, a_, 2) for q, a_ in zip(k, r)], seg=9, sub=3, cap=(.4, .95), capn=2)
    p.add(tuple(G(o) for o in fuse('antler', [B_('m', [(.080, -.215, 1.110), (.120, -.180, 1.215), (.205, -.170, 1.310), (.235, -.200, 1.430)], (.036, .034, .031, .023)), B_('n', [(.110, -.190, 1.190), (.100, -.260, 1.265), (.090, -.290, 1.340)], (.030, .026, .020)), B_('o', [(.200, -.172, 1.300), (.290, -.150, 1.345), (.335, -.160, 1.420)], (.028, .025, .019))], voxel=.010, smooth_it=3, tris=220)), 'head', G.paint(lambda P, N: to(coat(zone(P, 2, .98), P, 1.0, 1.4), 3, ss(-.004, .004, np.maximum(P[:, 2] - 1.372, np.where(P[:, 1] < -.245, P[:, 2] - 1.285, -1)) + zig(P[:, 0] + P[:, 1], .008, 22)), 1.02)), piece='antlers', mirror=True, texel=.9)
    p.add(tuft('fluff', [(([(x * .8, -.255 + abs(x) * .55, .705 + h), (x * 1.05, -.318 + abs(x) * .75, .655 + h), (x * 1.18, -.325 + abs(x) * .85, .580 + h)], [.044, .050, .010], [.030, .030, .009]), {}) for x, h in ((-.110, .040), (.110, .040), (-.055, .000), (.055, .000), (0, -.045), (0, .040))], seg=8, sub=2), 'body', lambda P, N: coat(zone(P, 2, 1.03), P, .5, .8), piece='fluff', texel=.8, tris=170, ao=.5)
    p.add(leaf('tail', [(0, .285, .590), (0, .355, .655), (0, .385, .745), (0, .350, .815)], [.050, .066, .060, .014], [.046, .048, .036, .010], seg=10, sub=2), two('tail1', 'tail2', lambda P: P[:, 2], .62, .72), lambda P, N: to(coat(zone(P, 1), P, .5, .9), 2, ss(-.05, .05, N[:, 1] * .8 + (P[:, 2] - .74) * 6) , 1.03), piece='tail', texel=.8, tris=130)
    p.anchor(hat=G.a((0, -.250, 1.148), (2, 0, 0), .84), horn=G.a((.085, -.225, 1.120), (4, 8, 0), .90), brow=G.a((0, -.265, 1.060), (-6, 0, 0), (.90, .92, .9)), neck=((0, -.190, .690), (24, 0, 0), (.80, .84, .95)), back=((0, .06, .680), (80, 0, 0), 1.0), wing=((.085, .02, .660), (0, 0, 0), 1.05), tail=((0, .275, .590), (0, 0, 0), .85),
        uni=G.a((0, -.375, 1.115), (30, 0, 0), 1.0), bow=((0, -.305, .680), (-20, 0, 0), .86), cape=((0, -.150, .690), (50, 0, 0), .92), body=((0, .04, .55), (12, 0, 0), .95))
# =================================================================== ADD-ONS. Zones 1-3 take the pet's three PART colours
def sheet(name, fn, nu, nv, thick):                          # cloth: fn(u, v) -> (x, y, z), u and v in 0..1, given a real thickness
    bm = bmesh.new(); G_ = [[bm.verts.new(fn(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu): bm.faces.new((G_[j][i], G_[j][i + 1], G_[j + 1][i + 1], G_[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = thick; m.offset = 0; m.use_even_offset = True; apply_mods(o); smooth(o); return o
if want('parts'):
    a = Addon('tophat', 'hat')                                # tall, a little crumpled, curled brim, wide band with a buckle
    K = [(0, 0, -.020, .160, .152, 2.1), (0, 0, .060, .150, .143, 2.1), (.002, .004, .135, .146, .139, 2.1), (.010, .012, .225, .160, .152, 2.1), (.018, .020, .292, .176, .167, 2.1), (.019, .021, .304, .168, .159, 2.1), (.019, .021, .300, .145, .137, 2.1), (.018, .020, .286, .120, .113, 2.1)]
    C1, S1 = curve(K[:5], 10)
    a.add(loft('crown', K, seg=18, sub=2, cap=(0, .02), capn=1), None, lambda P, N: (lambda ax: val(to(coat(zone(P, 1, 1.02), P, .0, .3, .06), 2, (1 - ss(-.004, .004, P[:, 2] - .076)) * 1.), .72, line(P[:, 2] - .080, .005) + (np.hypot(P[:, 0] - .018, P[:, 1] - .02) < .135) * (P[:, 2] > .27) * .7))(0), texel=.9)
    br = loft('brim', [(0, 0, -.034, .235, .222, 2.05), (0, 0, -.022, .252, .238, 2.05), (0, 0, -.006, .246, .232, 2.05), (0, 0, -.004, .160, .150, 2.05)], seg=22, sub=1, cap=(.15, 0), capn=1); bend(br, lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], .085 * np.abs(P[:, 0] / .25) ** 2.6 - .030 * np.abs(P[:, 1] / .24) ** 2.2], 1))
    a.add(br, None, lambda P, N: to(zone(P, 1, 1.0), 3, (np.hypot(P[:, 0] / .252, P[:, 1] / .238) > .955) * 1., .98), texel=.8)
    bk = slab('buckle', [(-.042, .004), (.042, .004), (.042, .076), (-.042, .076)], .026, .009, 2); move(bk, (0, -.152, 0), rot(-3, 0, 0)); a.add(bk, None, lambda P, N: to(zone(P, 3, 1.08), 2, inside(np.maximum(np.abs(P[:, 0]) / .025, np.abs(P[:, 2] - .040) / .021), .06), .72), uv='smart', texel=.9)

    a = Addon('nightcap', 'hat')                              # sleeping cap: knitted cuff, tip flopped over the ear, pompom
    K = [(0, 0, -.010, .182, .172, 2), (-.004, .006, .085, .168, .160, 2), (-.030, .014, .180, .132, .128, 2), (-.095, .018, .258, .094, .094, 2), (-.190, .010, .272, .068, .068, 2), (-.272, -.008, .205, .050, .050, 2), (-.300, -.020, .110, .034, .034, 2)]
    CN, SN = curve(K, 14)
    def stars(P, N):
        i, s = near(P, CN, SN); c = coat(zone(P, 1, 1.0), P, .0, .3, .06); T = np.gradient(CN[:, :3], axis=0)[i]; T /= np.linalg.norm(T, axis=1)[:, None]; d = P - CN[i, :3]; e1 = np.cross(T, V((0, 1., 0))); e1 /= np.maximum(np.linalg.norm(e1, axis=1), 1e-4)[:, None]; an = np.arctan2((d * e1).sum(1), -d[:, 1]) ; r = np.interp(s, SN, CN[:, 3])
        for s0, a0, q in ((.075, -.55, .034), (.080, .75, .026), (.150, .15, .030), (.165, 1.5, .028), (.070, 2.1, .032), (.155, -1.5, .030), (.240, -.6, .022), (.250, .9, .020), (.150, 3.0, .030), (.330, .2, .016), (.080, -2.2, .030)):
            u, v = ((an - a0 + math.pi) % (2 * math.pi) - math.pi) * r, s - s0; rr = np.hypot(u, v); th = np.arctan2(v, u); c = to(c, 3, 1 - ss(.92, 1.06, rr / (q * (.70 + .30 * np.cos(5 * th - 1.57)))), 1.06)
        return c
    a.add(loft('cap', K, seg=14, sub=3, cap=(0, .5), capn=1), None, stars, texel=1.0, tris=250)
    a.add(ring('cuff', (.178, .168), .046, seg=26, rs=8, n=2.4, squash=1.05), None, lambda P, N: (lambda q: val(zone(P, 2, 1.02), .80, ss(.30, .46, np.abs(q % 1 - .5))))(np.arctan2(P[:, 0], P[:, 1]) * 5.41), texel=.9, tris=230)
    a.add(fuse('pom', [ball('b', (-.302, -.024, .040), (.060, .060, .058), 2)] + [ball('b%d' % i, (-.302 + .040 * math.sin(i * 2.4) * math.sin(.5 + i * .32), -.024 + .040 * math.cos(i * 2.4) * math.sin(.5 + i * .32), .040 + .040 * math.cos(.5 + i * .32)), (.031, .031, .031), 2, seg=9, rings=6) for i in range(9)], voxel=.010, smooth_it=1, tris=110), None, lambda P, N: zone(P, 3, 1.04), texel=.8)

    a = Addon('halo', 'hat')                                  # hovering hoop with a bright core and three riding sparks
    hr = lambda n, R, r, z, sq, sg, rs: move(ring(n, R, r, seg=sg, rs=rs, squash=sq), (0, .010, z), rot(-9, 5, 0))
    a.add(hr('hoop', (.186, .178), .029, .190, .92, 30, 8), None, lambda P, N: to(zone(P, 1, 1.16), 2, ss(.55, .85, np.hypot(P[:, 0], P[:, 1] - .01) / .182 - 0 + N[:, 2] * .0 - (np.abs(N[:, 2]) < .55) * .0) * (N[:, 0] * P[:, 0] + N[:, 1] * (P[:, 1] - .01) < -.06), 1.25), texel=.8, ao=.2, lit=.2)
    a.add(join('sparks', [move(star('k%d' % i, (0, 0, 0), r, .030, .42, 4, .007), (.188 * math.sin(q), .010 - .180 * math.cos(q), .190 + .188 * math.sin(q) * -.087 + .180 * math.cos(q) * .158), rot(0, 0, math.degrees(q))) for i, (q, r) in enumerate(((.45, .062), (2.55, .050), (-1.65, .054)))]), None, lambda P, N: zone(P, 2, 1.22), texel=.6, ao=.2, lit=.2, uv='smart')

    a = Addon('unihorn', 'uni')                               # twisted horn, leans the way the brow does
    hz = [(0, .010 * (t ** 2), -.035 + .375 * t, (.056 * (1 - t) ** .92 + .007), (.056 * (1 - t) ** .92 + .007), 2) for t in np.linspace(0, 1, 9)]; tw = lambda P: np.sin((np.arctan2(P[:, 0], P[:, 1] - .010 * np.clip((P[:, 2] + .035) / .375, 0, 1) ** 2) + P[:, 2] * 46) * 1.0)
    hn = loft('uni', hz, seg=14, sub=5, cap=(0, .9), capn=1); hb = np.array([(q[2], q[3]) for q in hz]); displace(hn, lambda P, N: -np.interp(P[:, 2], hb[:, 0], hb[:, 1]) * .24 * np.clip(-tw(P) - .1, 0, 1) ** 1.2); hn.name = 'uni_hi'
    a.add(lowhi(hn, 230), None, lambda P, N: to(val(coat(zone(P, 1, 1.08), P, -.02, .3), .90, ss(-.2, -.5, tw(P))), 2, ss(-.62, -.80, tw(P)), .92), texel=1.2)

    a = Addon('batwing', 'wing', 'wing', pair=True)           # arm, thumb claw, four fingers, plump scalloped web
    R0, WR = V((.0, -.03)), V((.170, .215)); TP = [V(q) for q in ((.355, .400), (.520, .215), (.500, -.030), (.310, -.195))]; out = [R0 + V((-.01, .05)), WR]
    out += [TP[0]]
    for q, w in zip(TP, TP[1:]): m = WR + ((q + w) / 2 - WR) * .70; out += [m * .42 + q * .50 + w * .08, m, m * .42 + w * .50 + q * .08, w]
    m = (TP[3] + R0) * .5 + V((-.02, .055)); out += [m * .4 + TP[3] * .6, m, R0 + V((.0, -.05))]
    cy = lambda x: .02 + .16 * x + .42 * x * x
    wb = slab('web', [tuple(q) for q in out], .020, .007, 1); bend(wb, lambda P: P + np.stack([0 * P[:, 0], cy(P[:, 0]) + .028 * np.sin(np.arctan2(P[:, 2] - WR[1], P[:, 0] - WR[0]) * 4.4 + .6) * np.clip(np.hypot(P[:, 0] - WR[0], P[:, 2] - WR[1]) / .3, 0, 1), 0 * P[:, 0]], 1))
    f3 = lambda q: (q[0], cy(q[0]), q[1]); ray = lambda P: np.min([np.abs((P[:, 0] - WR[0]) * (q - WR)[1] - (P[:, 2] - WR[1]) * (q - WR)[0]) / np.linalg.norm(q - WR) + 9. * (((P[:, 0] - WR[0]) * (q - WR)[0] + (P[:, 2] - WR[1]) * (q - WR)[1]) < 0) for q in TP], axis=0)
    a.add(wb, None, lambda P, N: val(val(zone(P, 2, 1.02), .74, ss(.045, .012, ray(P))), .88, ss(.16, .40, np.hypot(P[:, 0] - WR[0], P[:, 2] - WR[1]))), uv='smart', texel=.75, ao=.6)
    bn = [loft('arm', [(*f3(R0), .044, .040, 2), (*f3((R0 + WR) / 2 + V((.012, -.012))), .034, .032, 2), (*f3(WR), .036, .034, 2)], seg=8, sub=2, cap=(.5, .8), capn=1)] + [loft('g%d' % i, [(*(V(f3(WR + (q - WR) * u + V((-(q - WR)[1], (q - WR)[0])) * .10 * math.sin(u * math.pi)))), r, r, 2) for u, r in ((0, .028), (.5, .021), (1.0, .014))], seg=6, sub=2, cap=(.3, .6), capn=1) for i, q in enumerate(TP)]
    a.add(join('bones', bn), None, lambda P, N: zone(P, 1, 1.02), texel=.7, ao=.6, tris=230)
    cl = [loft('th', [(*f3(WR + V((-.01, .02))), .020, .020, 2), (*f3(WR + V((-.006, .065))), .014, .014, 2), (*f3(WR + V((.022, .098))), .004, .004, 2)], seg=6, sub=2, cap=(.3, .8), capn=1)] + [loft('n%d' % i, [(*f3(q - (q - WR) * .02), .016, .016, 2), (*f3(q + (q - WR) / np.linalg.norm(q - WR) * .045), .004, .004, 2)], seg=6, sub=1, cap=(.3, .8), capn=1) for i, q in enumerate(TP)]
    a.add(join('claws', cl), None, lambda P, N: zone(P, 3, 1.05), texel=.6)

    a = Addon('flametail', 'tail', 'tail')                    # one fat curling flame with licks. Bright at the root, hot tips
    T4 = lambda n, k, r: loft(n, [(*q, a_, a_ * .92, 2) for q, a_ in zip(k, r)], seg=14, sub=4, cap=(.5, .9))
    fl = [T4('f0', [(0, .0, .0), (0, .095, .020), (0, .190, .110), (0, .215, .235), (0, .170, .350), (0, .120, .440), (0, .125, .530), (0, .165, .600)], (.042, .066, .108, .112, .086, .054, .028, .007)),
          T4('f1', [(.050, .190, .110), (.118, .215, .200), (.140, .205, .295), (.118, .195, .365), (.140, .210, .435)], (.066, .062, .044, .026, .006)), T4('f2', [(-.050, .190, .080), (-.122, .205, .150), (-.150, .200, .235), (-.130, .200, .300), (-.158, .215, .365)], (.066, .060, .042, .025, .006)),
          T4('f3', [(0, .225, .110), (.010, .312, .185), (.016, .335, .280), (.006, .315, .350), (.014, .345, .425)], (.076, .062, .042, .025, .006)), T4('f4', [(.02, .140, .150), (.022, .098, .240), (.028, .070, .315), (.026, .085, .380)], (.060, .044, .026, .006))]
    fw_ = lambda P: P[:, 2] + .045 * np.sin(np.arctan2(P[:, 0], P[:, 1] - .19) * 5 + 1.2) + .020 * np.sin(np.arctan2(P[:, 0], P[:, 1] - .19) * 9)
    a.add(fuse('flame', fl, voxel=.0115, smooth_it=3, tris=430), None, lambda P, N: val(to(to(zone(P, 1, 1.05), 2, 1 - ss(.170, .188, fw_(P)), 1.16), 3, ss(.335, .352, fw_(P) - .12 * np.clip(.16 - np.hypot(P[:, 0], P[:, 1] - .17), 0, .1)), 1.02), 1.10, line(fw_(P) - .200, .010)), texel=1.0, ao=.45, lit=.35)

    a = Addon('mane', 'neck', 'body')                         # two rows of fat wavy locks all the way round
    F = []
    for row, (n_, r0, r1, z0, dz, w) in enumerate(((13, .115, .330, -.005, -.135, .066), (11, .105, .262, .060, -.045, .058))):
        for i in range(n_):
            q = 2 * math.pi * (i + .5 * row) / n_ + .06 * math.sin(i * 2.6); L = 1 + .13 * math.sin(i * 2.4 + row) + .10 * math.cos(q); sp = .20 * (1 if i % 2 else -.6); at_ = lambda r, z, t: (r * math.sin(q + t), -r * math.cos(q + t), z)
            F.append(leaf('m%d%d' % (row, i), [at_(r0, z0 + .012, 0), at_(r0 + (r1 - r0) * .42 * L, z0 + .030, sp * .35), at_(r0 + (r1 - r0) * .80 * L, z0 + dz * .40, sp * .4), at_(r0 + (r1 - r0) * 1.02 * L, z0 + dz * L, sp * 1.0)], [w * .80, w * 1.08, w * .82, .010], [.044, .044, .034, .010], seg=8, sub=2, side=(math.cos(q), math.sin(q), 0)))
    rr = lambda P: np.hypot(P[:, 0], P[:, 1]) - .5 * np.clip(-P[:, 2], 0, .2) * -1
    a.add(join('locks', F), None, lambda P, N: val(to(to(coat(zone(P, 1, 1.0), P, -.14, .10, .06), 2, ss(-.004, .004, P[:, 2] - .026 + .10 * (np.hypot(P[:, 0], P[:, 1]) - .2)), 1.04), 3, ss(.318, .328, rr(P) + .010 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 39)), 1.0), .84, (N[:, 2] < -.3) * 1.), texel=.62, ao=.85, tris=760)

    a = Addon('bowtie', 'bow', 'body')                        # two plump lobes with pinched folds, round knot, dots
    lb = loft('lobe', [(.016, 0, .002, .032, .026, 2.2), (.065, -.004, .004, .056, .042, 2.4), (.125, -.004, .006, .086, .046, 2.6), (.172, .002, .006, .096, .036, 2.6), (.188, .006, .006, .084, .022, 2.4)], seg=14, sub=2, cap=(.2, .8), capn=2, ref=(0, 1, 0))
    def dots(P, N):
        x, y, z = P.T; c = zone(P, 1, 1.02); t = np.arctan2(z, x + .02); c = val(c, .70, (np.minimum(np.abs(t - .16), np.abs(t + .14)) < .035) * (x < .105 + .02 * np.sin(z * 90)) * (y < .01)); 
        for a0, b0 in ((.098, .046), (.140, -.004), (.098, -.044), (.158, .062), (.156, -.060), (.062, .004)): c = to(c, 2, inside(oval(x - a0, z - b0, .0135, .0135), .12), 1.06)
        return c
    a.add(lb, None, dots, mirror=True, texel=1.0, fold=None, tris=130); a.add(ball('knot', (0, -.012, .002), (.038, .038, .044), 2.7, seg=12, rings=7), None, lambda P, N: val(zone(P, 3, 1.0), .72, (np.abs(np.abs(P[:, 0]) - .013) < .003) * (P[:, 1] < -.02)), texel=.8)

    a = Addon('cape', 'cape', 'body')                         # stand-up collar, brooch, and cloth caught by the wind
    D2 = math.pi / 180
    def cp(u, v): q = (u * 2 - 1) * (118 - 44 * v ** .7) * D2; R = .152 + .175 * v ** 1.15 + .026 * v * math.sin(q * 6.5 + .4); return (R * math.sin(q) * (1 + .10 * v), R * math.cos(q) * (.96 - .10 * v) + .17 * v * v, .016 - .50 * v + .10 * v ** 3 + .020 * v * math.cos(q * 6.5) + .050 * (1 - math.cos(q)) * v)
    def cl_(u, v): q = (u * 2 - 1) * 128 * D2; h = .150 * (1 - .30 * math.cos(q * 1.5) ** 2) * (1 - max(0, abs(q) / D2 - 78) / 50 * .92); R = .150 + .085 * v ** 1.2 * (1 + .25 * math.sin(abs(q))); return (R * math.sin(q), R * math.cos(q) * .97, -.004 + h * v)
    vv = lambda P: (.016 - P[:, 2]) / .43; outw = lambda P, N: (N[:, 0] * P[:, 0] + N[:, 1] * (P[:, 1] - .6 * np.clip(vv(P), 0, 1) ** 2 * .17)) > 0
    a.add(sheet('cloth', cp, 14, 7, .018), None, lambda P, N: (lambda o_: to(to(coat(zone(P, 1, 1.02), P, -.45, .1, .06), 2, (~o_) * 1., .92), 3, (vv(P) > .90 + .02 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 12)) * o_ * 1., 1.0))(outw(P, N)), uv='smart', texel=.72, ao=.75)
    a.add(sheet('collar', cl_, 12, 2, .020), None, lambda P, N: (lambda o_: to(to(zone(P, 1, 1.02), 2, (~o_) * 1., 1.0), 3, (P[:, 2] > .400) * 1.))((N[:, 0] * P[:, 0] + N[:, 1] * P[:, 1]) > 0), uv='smart', texel=.8, ao=.7)
    a.add(move(star('brooch', (0, 0, 0), .052, .034, .56, 5, .010), (0, -.166, -.004), rot(8, 0, 0)), None, lambda P, N: val(zone(P, 3, 1.10), 1.2, (N[:, 1] < -.8) * .5), uv='smart', texel=.8)
    a.add(loft('cord', [(-.140, -.074, .004, .011, .011, 2), (-.075, -.138, -.006, .011, .011, 2), (0, -.158, -.010, .011, .011, 2), (.075, -.138, -.006, .011, .011, 2), (.140, -.074, .004, .011, .011, 2)], seg=6, sub=2, ref=(0, 0, 1)), None, lambda P, N: zone(P, 3, .92), texel=.5)


draft = '--draft' in sys.argv
if os.environ.get('LOOK'): exec(open(os.environ['LOOK']).read())
else: build_all('pets_b', SIZE, SPP, js=None if draft and ONLY and '--js' not in sys.argv else os.path.join(GAME, 'src', 'pets-b.js'), draft=draft)
