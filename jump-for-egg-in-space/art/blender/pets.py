"""Pet set A: Pup, Hopper, Drake, Owl, Jelly, Golem and 13 add-ons.   $PY art/blender/pets.py [atlas] [samples] [--draft] [--only=pup,owl] [--face] [--uv: pack test] [--anchors: only refresh add-on sockets] [--nobake: new clips on the old atlas]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from petkit import *
num = [int(a) for a in sys.argv[1:] if a.isdigit()]; SIZE = num[0] if num else 1024; SPP = num[1] if len(num) > 1 else 16
ONLY = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None); want = lambda n: ONLY is None or n in ONLY
reset(); V = np.array
def two(a, b, fn, lo, hi): return lambda P: (lambda k: {a: 1 - k, b: k})(ss(lo, hi, fn(P)))
def dist(P, c): return np.linalg.norm(P - V(c), axis=1)

# =================================================================== PUP: farm puppy. Low, four-legged, big floppy ears, one always half up, eye patch, sickle tail
if want('pup'):
    p = Pet('pup', dict(body=(0, .10, .24), head=(0, -.10, .46), earL=(.225, -.16, .85), earR=(-.185, -.15, .87), tail1=(0, .30, .37), tail2=(0, .41, .50), limbL=(.12, .03, .22)),
        face=dict(eye=(.142, .650, .086), mouth=(.462, .078), cheek=(.245, .535, .050)), walk='trot', mat=dict(gloss=.14, blushAmt=.5))
    p.blob(loft('torso', [(0, -.12, .285, .165, .160, 2.2), (0, .05, .275, .172, .150, 2.3), (0, .205, .295, .182, .165, 2.2)], seg=20, sub=3, cap=(.7, .8), ref=(0, 0, 1)), 'body')
    for s, b in ((1, 'limbL'), (-1, 'limbR')):
        for y, x in ((-.145, .118), (.215, .128)):
            p.blob(loft('leg', [(s * x, y + .01, .24, .085, .090, 2), (s * x, y, .12, .076, .080, 2), (s * x, y - .008, .06, .082, .086, 2.2)], seg=12, sub=2, cap=(.5, .5)), b); p.blob(ball('paw', (s * x * 1.03, y - .046, .054), (.096, .116, .056), 2.4), b)
    p.blob(ball('neck', (0, -.13, .42), (.160, .15, .13)), 'body')
    p.blob(ball('skull', (0, -.20, .690), (.315, .260, .235), 2.4, seg=24, rings=13), 'head'); p.blob(ball('jowlL', (.150, -.275, .555), (.175, .150, .125)), 'head'); p.blob(ball('jowlR', (-.150, -.275, .555), (.175, .150, .125)), 'head')
    p.blob(ball('muz', (0, -.430, .515), (.135, .095, .085), 2.3), 'head')
    def fur(P, N):
        x, y, z = P.T; c = coat(zone(P, 1), P, .05, .95)
        chest = inside(oval(x, z - .25, .125, .205) + .05 * np.sin(np.arctan2(x, z - .25) * 11), .04) * (y < -.16) * (z < .50); c = to(c, 2, chest)
        blaze = (1 - ss(.0, .008, np.abs(x) - (.020 + .095 * ss(.74, .50, z)) - .006 * np.sin(z * 90))) * (z > .5) * (y < -.12) * (1 - ss(.885, .895, z)); c = to(c, 2, blaze)
        c = to(c, 2, inside(oval(x, z - .510, .205, .105), .03) * (y < -.28))                       # muzzle
        patch = inside(np.linalg.norm((P - V((-.185, -.36, .680))) / V((.150, .175, .165)), axis=1) + .035 * np.sin(np.arctan2(z - .68, x + .185) * 5), .02); c = to(c, 3, patch)      # her right eye
        c = to(c, 3, inside(oval(y - .10, z - .40, .12, .12) + .06 * np.sin(np.arctan2(z - .40, y - .10) * 3), .03) * (z > .33) * (x > -.09)); c = to(c, 3, inside(oval(y - .26, z - .30, .055, .05), .05) * (x < -.1))
        c = to(c, 2, 1 - ss(.0, .008, z - .098 - zig(np.arctan2(x - np.sign(x) * .12, -(y - np.where(y < .04, -.15, .21))) / 6.283, .012, 6)))                                       # socks
        tl = (np.abs(np.abs(np.abs(x) - .121) - .030) < .0065) * (z < .074) * ((np.abs(y + .275) < .06) | (np.abs(y - .08) < .05)); c = val(c, .50, tl)
        return c
    p.skin(fur, tris=1400, mirror=False, soft=.05)
    p.add(ball('nose', (0, -.523, .562), (.056, .038, .040), 2.4, seg=10, rings=5), 'head', lambda P, N: val(zone(P, 3, .42), 2.8, inside(oval(P[:, 0] + .016, P[:, 2] - .582, .022, .010), .2)), texel=1.2)
    ear = lambda P, N: val(to(coat(zone(P, 3), P, .4, 1.1), 2, inside(oval(0 * P[:, 0], 0 * P[:, 0] + 1, 1, 1), .1) * 0), .86, ss(.1, .5, -N[:, 1]) * 1.)
    p.add(leaf('earL', [(.170, -.150, .880), (.285, -.185, .925), (.385, -.235, .840), (.425, -.265, .690), (.425, -.275, .540)], [.085, .115, .125, .135, .090], [.045, .038, .034, .034, .028], seg=10, sub=2, face=(.35, -1, .15)), 'earL', ear, piece='ears', tris=150)
    p.add(leaf('earR', [(-.145, -.145, .885), (-.215, -.130, 1.030), (-.320, -.170, 1.130), (-.435, -.245, 1.080), (-.480, -.290, .950)], [.085, .110, .115, .120, .075], [.045, .040, .034, .032, .026], seg=10, sub=2, face=(-.2, -1, .25)), 'earR', ear, piece='ears', tris=150)
    p.add(leaf('tail', [(0, .315, .340), (0, .400, .430), (.01, .440, .560), (.02, .385, .670), (.03, .300, .700)], [.060, .080, .088, .070, .034], [.060, .078, .084, .066, .032], seg=10, sub=2), two('tail1', 'tail2', lambda P: P[:, 2], .43, .55), lambda P, N: to(coat(zone(P, 1), P, .3, .8), 2, ss(.0, .008, P[:, 2] - P[:, 1] * .5 - .355 - zig(np.arctan2(P[:, 0], P[:, 1] - .42) / 6.28, .025, 5))), piece='tail', tris=130)
    p.add(join('tuft', [leaf('t%d' % i, [(x * .3, -.19, .900), (x * .8, -.235, .955 + h * .4), (x * 1.6, -.290, .970 + h)], [.034, .036, .012], [.026, .022, .009], seg=6, sub=1) for i, (x, h) in enumerate([(-.04, .015), (.0, .05), (.05, .01)])]), 'head', lambda P, N: zone(P, 1, 1.05), texel=.8, tris=90)
    p.anchor(hat=((.02, -.18, .915), (6, 0, 0), 1.08), horn=((.090, -.285, .880), (10, 0, 0), 1.0), brow=((0, -.205, .815), (-8, 0, 0), (1.24, 1.12, 1.1)), neck=((0, -.150, .420), (24, 0, 0), (1.14, 1.08, 1.1)), back=((0, .05, .425), (80, 0, 0), 1.15), wing=((.115, .02, .415), (0, 0, 0), .95), tail=((0, .300, .345), (0, 0, 0), .95))

# =================================================================== HOPPER: bottom-heavy sitting bunny. One pear mass, enormous feet, tall ears, one folded
if want('hopper'):
    p = Pet('hopper', dict(body=(0, .05, .10), head=(0, .0, .42), earL=(.095, .02, .80), earR=(-.095, .02, .80), tail1=(0, .26, .17), tail2=(0, .34, .19), limbL=(.17, .06, .08)),
        face=dict(eye=(.142, .645, .082), mouth=(.503, .076), cheek=(.215, .525, .050)), walk='hop', mat=dict(gloss=.12, blushAmt=.45))
    p.blob(ball('belly', (0, .045, .225), (.235, .250, .215), 2.15, seg=24, rings=13), 'body'); p.pair(lambda: ball('haunch', (.195, .075, .160), (.115, .165, .150), 2.2), 'limbL')
    p.pair(lambda: loft('foot', [(.180, .06, .054, .078, .050, 2.4), (.188, -.10, .060, .096, .058, 2.5), (.198, -.255, .076, .110, .072, 2.4)], seg=14, sub=3, cap=(.8, .9), ref=(0, 0, 1)), 'limbL')
    p.blob(ball('head', (0, -.055, .655), (.245, .220, .205), 2.25, seg=22, rings=12), 'head'); p.pair(lambda: ball('cheek', (.125, -.135, .540), (.165, .148, .125), 2.1), 'head'); p.blob(ball('muz', (0, -.268, .518), (.100, .070, .066), 2.3), 'head')
    p.pair(lambda: loft('arm', [(.170, -.110, .345, .052, .052, 2), (.155, -.215, .300, .058, .056, 2), (.105, -.262, .270, .056, .054, 2)], seg=10, sub=2, cap=(.6, .9)), 'body')
    def fur(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .02, .85)
        c = to(c, 2, inside(oval(x, z - .185, .160, .165), .04) * (y < -.05) * (z > .02)); c = to(c, 2, inside(oval(ax - .046, z - .512, .078, .066), .04) * (y < -.2))
        c = to(c, 2, (y < -.285) * (z < .14) * ss(-.30, -.310, y + zig(ax, .012, 22)))                       # toe caps
        toe = (np.minimum(np.abs(ax - .165), np.abs(ax - .232)) < .0065) * (y < -.285) * (z > .055) * (z < .140); c = val(c, .50, toe)
        c = to(c, 2, inside(oval(ax - .095, z - .765, .040, .030), .1) * (y < -.1), 1.05)
        for fx, fz in ((.080, .520), (.105, .500)): c = val(c, .66, inside(oval(ax - fx, z - fz, .0070, .0070), .2) * (y < -.2))
        return c
    p.skin(fur, tris=1380, soft=.05)
    p.add(ball('nose', (0, -.340, .566), (.036, .020, .024), 2.6, seg=8, rings=4), 'head', lambda P, N: val(zone(P, 3, .95), 1.3, P[:, 2] > .576), texel=1.3)
    def inner(cx):                                         # pink inside follows the ear's own middle line
        def f(P, N):
            c = coat(zone(P, 1), P, .75, 1.35, .06); K = V(cx); d = np.full(len(P), 9.); g_ = np.zeros(len(P))
            for i, (a, b) in enumerate(zip(K, K[1:])): u = b - a; t = np.clip(((P - a) @ u) / (u @ u), 0, 1); q = np.linalg.norm((P - a - t[:, None] * u) * V([1, .15, 1]), axis=1); g_ = np.where(q < d, (i + t) / (len(K) - 1), g_); d = np.minimum(d, q)
            w = .062 * np.sin(np.clip(.12 + g_ * .86, 0, 1) * math.pi) ** .6; return to(c, 3, (1 - ss(w - .004, w, d)) * (N[:, 1] < -.1), .80 + .2 * 1)
        return f
    L = [(.090, .015, .800), (.125, .025, .960), (.155, .030, 1.140), (.165, .010, 1.310)]
    p.add(leaf('earL', L, [.058, .100, .108, .066], [.040, .038, .034, .026], seg=12, sub=3), 'earL', inner(L), piece='ears', tris=150)
    R = [(-.090, .015, .800), (-.140, .020, .955), (-.200, -.010, 1.085), (-.300, -.085, 1.105), (-.375, -.150, 1.000), (-.395, -.185, .880)]
    p.add(leaf('earR', R, [.058, .098, .108, .108, .096, .058], [.040, .038, .035, .034, .030, .024], seg=12, sub=2, face=(-.1, -1, .35)), 'earR', inner(V(R) + V([0, -.03, .0])), piece='ears', tris=170)
    p.add(fuse('fluff', [ball('f', (x, y, z), (r, r, r), 2) for x, y, z, r in ((0, .305, .195, .100), (.070, .325, .165, .062), (-.070, .325, .165, .062), (.035, .345, .265, .060), (-.045, .345, .255, .058), (.0, .385, .185, .064), (.0, .340, .120, .055))], voxel=.012, smooth_it=2, tris=220), 'tail1', lambda P, N: zone(P, 2, 1.04), piece='tail', texel=.9)
    p.add(join('fringe', [leaf('t%d' % i, [(x * .3, -.130, .850), (x * .9, -.185, .890 + h * .4), (x * 1.9, -.245, .880 + h)], [.032, .034, .012], [.024, .022, .009], seg=6, sub=1) for i, (x, h) in enumerate([(-.035, .0), (.012, .03), (.05, .0)])]), 'head', lambda P, N: zone(P, 1, 1.08), texel=.8, tris=90, ao=.4)
    p.anchor(hat=((0, -.090, .868), (6, 0, 0), .90), horn=((.062, -.150, .835), (18, 6, 0), .78), brow=((0, -.070, .770), (-6, 0, 0), (.98, .95, .95)), neck=((0, -.045, .415), (10, 0, 0), (1.30, 1.30, 1.05)), back=((0, .240, .380), (-14, 0, 0), .9), wing=((.105, .190, .380), (0, 0, 0), .95), tail=((0, .265, .130), (0, 0, 0), .9))

# =================================================================== DRAKE: upright baby dragon. Long snout, eyes on bumps, pot belly, thick tail with a leaf tip, plates down the back
if want('drake'):
    p = Pet('drake', dict(body=(0, .06, .18), head=(0, .0, .48), earL=(.095, .175, .43), tail1=(0, .22, .18), tail2=(.05, .47, .15), limbL=(.14, .02, .13)), parent=dict(earL='body', earR='body'),
        face=dict(eye=(.142, .800, .090), mouth=(.590, .125), cheek=(.2, .66, .0)), mat=dict(gloss=.30, blushAmt=0))
    p.blob(ball('belly', (0, .045, .250), (.225, .215, .215), 2.2, seg=24, rings=13), 'body'); p.blob(loft('neck', [(0, .05, .36, .165, .165, 2), (0, .02, .52, .145, .145, 2)], seg=16, sub=2), 'body')
    p.blob(ball('skull', (0, -.020, .675), (.240, .215, .185), 2.25, seg=22, rings=12), 'head'); p.pair(lambda: ball('eyeb', (.142, -.150, .790), (.112, .100, .115), 2.1), 'head')
    p.blob(loft('snout', [(0, -.08, .630, .195, .140, 2.4), (0, -.27, .600, .178, .112, 2.5), (0, -.375, .598, .182, .110, 2.5)], seg=20, sub=3, cap=(.4, .75), ref=(0, 0, 1)), 'head'); p.pair(lambda: ball('nost', (.092, -.395, .692), (.054, .052, .040)), 'head')
    p.pair(lambda: loft('leg', [(.125, .03, .18, .108, .115, 2), (.152, -.02, .085, .092, .096, 2.2)], seg=12, sub=2), 'limbL'); p.pair(lambda: ball('foot', (.160, -.080, .058), (.108, .145, .060), 2.4), 'limbL')
    p.pair(lambda: loft('arm', [(.165, -.03, .420, .058, .060, 2), (.235, -.120, .360, .056, .056, 2), (.195, -.205, .345, .060, .056, 2)], seg=10, sub=2, cap=(.6, .9)), 'body')
    TL = [(0, .16, .18), (0, .32, .140), (.03, .47, .115), (.085, .60, .165), (.13, .665, .275)]
    p.blob(loft('tail', [(*q, r, r * .95, 2) for q, r in zip(TL, (.165, .130, .096, .066, .044))], seg=14, sub=3, cap=(.5, .8)), two('tail1', 'tail2', lambda P: P[:, 1], .36, .54))
    BW = lambda z: .150 - .040 * ss(.28, .48, z)
    def scale(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .0, .95)
        b = inside(ax / BW(z), .04) * (y < .0) * (z < .53) * (z > .045) * (N[:, 1] < -.2) * (N[:, 2] > -.97); c = to(c, 2, b)
        g_ = (z * 14) % 1; c = val(c, .66, b * (1 - ss(.0, .14, g_))); c = val(c, 1.08, b * ss(.55, .9, g_))
        jaw = (y < -.15) * (1 - ss(.0, .006, z - .572 - .10 * ss(.10, .0, -(y + .15)))) * (z > .46); c = to(c, 2, jaw)
        c = val(c, .30, inside(oval(ax - .092, z - .702, .020, .013), .15) * (y < -.41))
        for sy, sz, r in ((.035, .315, .028), (.165, .30, .026), (.10, .225, .034), (.02, .18, .020)): c = to(c, 3, inside(oval(y - sy, z - sz, r, r * 1.1), .06) * (ax > .13), .95)
        for fy, fz, r in ((-.235, .660, .015), (-.190, .690, .010), (-.195, .635, .010)): c = to(c, 3, inside(oval(y - fy, z - fz, r, r), .1) * (ax > .15), .95)
        return c
    def rib(P, N): x, y, z = P.T; b = (np.abs(x) < BW(z)) * (y < 0) * (z < .53) * (z > .05); g_ = (z * 14) % 1; return b * (.008 * ss(0, .25, g_) * (1 - .4 * g_))
    p.skin(scale, tris=1330, mirror=False, soft=.045, detail=rib, ao=.8)
    p.add(join('claws', [ball('c%d%d' % (s, i), (s * (.160 + dx), -.215 + abs(dx) * .30, .038), (.023, .032, .026), 2.2, seg=6, rings=3) for s in (1, -1) for i, dx in enumerate((-.060, 0, .060))]), lambda P: {'limbL': (P[:, 0] > 0) * 1., 'limbR': (P[:, 0] < 0) * 1.}, lambda P, N: zone(P, 2, 1.05), texel=.8)
    horn = lambda P, N: val(zone(P, 2), .66, (np.abs((dist(P, (.10, .0, .74)) * 21) % 1 - .5) > .36) * .8)
    p.add(loft('horn', [(.120, .045, .820, .052, .052, 2), (.165, .100, .920, .045, .045, 2), (.185, .185, .990, .029, .029, 2), (.170, .250, 1.030, .013, .013, 2)], seg=8, sub=2, cap=(.3, .8), capn=1), 'head', horn, piece='horns', mirror=True)
    pl = []
    for i, (y, z, r, a) in enumerate(((.085, .855, .066, 15), (.200, .720, .076, 52), (.220, .545, .080, 80), (.258, .380, .076, 72), (.360, .262, .064, 35), (.480, .200, .048, 10))):
        o = slab('pl%d' % i, [(-r * .95, -.03), (-r * .72, r * .62), (r * .10, r * 1.28), (r * .62, r * .62), (r * .95, -.03)], .044, .015, 1); move(o, (0.02 * (i == 5), y, z), rot(-a, 0, 0) @ rot(0, 0, 90)); pl.append((o, 'head' if i < 2 else 'body' if i < 4 else 'tail1'))
    for b in ('head', 'body', 'tail1'): p.add(join('plates_' + b, [o for o, q in pl if q == b]), b, lambda P, N: zone(P, 3, 1.0), texel=.8, tris=70)
    lf = slab('leaf', [(0, -.045), (.045, -.02), (.105, .035), (.090, .085), (.045, .125), (0, .185), (-.045, .125), (-.090, .085), (-.105, .035), (-.045, -.02)], .050, .018, 1); move(lf, (.145, .69, .315), rot(-10, 14, 20))
    p.add(lf, 'tail2', lambda P, N: val(zone(P, 3, 1.05), .75, line((P - V((.145, .69, .315))) @ V(rot(-10, 14, 20) @ Vector((1, 0, 0))), .008)), uv='smart')
    def webwing(name, k=1.0):                              # three fingers with a plump scalloped web between them
        tips = [V(q) * k for q in ((.24, .06, .32), (.42, .09, .16), (.38, .07, -.08))]; O_ = V((0, 0, 0)); out = [O_, tips[0]]
        for a, b in ((0, 1), (1, 2)): m = (tips[a] + tips[b]) / 2 * .76; out += [m * .3 + tips[a] * .52 + tips[b] * .10, m, m * .3 + tips[b] * .52 + tips[a] * .10, tips[b]]
        out += [tips[2] * .5 + V((0, .0, -.045)) * k]
        cv = lambda x: x * .22 + .30 * x * x; o = slab(name, [(q[0], q[2]) for q in out], .024, .008, 1); bend(o, lambda P: P + np.stack([0 * P[:, 0], cv(P[:, 0]), 0 * P[:, 0]], 1))
        f = lambda q: V((q[0], cv(q[0]), q[2])); fin = [loft(name + 'f%d' % i, [(*f(O_ + (t - O_) * u), r * k, r * k, 2) for u, r in ((-.02, .040), (.45, .030), (1.03, .020))], seg=6, sub=1, cap=(0, .9), capn=1) for i, t in enumerate(tips)]
        return o, join(name + '_fingers', fin)
    web, fin = webwing('web', .92); [move(o, (.095, .175, .430)) for o in (web, fin)]
    p.add(web, 'earL', lambda P, N: coat(zone(P, 3, 1.02), P, .4, .7), piece='wings', mirror=True, uv='smart', texel=.8, ao=.7); p.add(fin, 'earL', lambda P, N: zone(P, 1, 1.0), piece='wings', mirror=True, texel=.7, ao=.6)
    p.anchor(hat=((0, .005, .850), (-6, 0, 0), .92), horn=((.120, .045, .820), (-14, 12, 0), 1.0), brow=((0, -.030, .890), (-16, 0, 0), (1.04, 1.04, .9)), neck=((0, .020, .465), (6, 0, 0), (1.05, 1.05, .95)), back=((0, .270, .400), (-14, 0, 0), .9), wing=((.090, .185, .420), (0, 0, 0), 1.0), tail=((0, .30, .15), (0, 0, 0), .8))

# =================================================================== OWL: an egg that stares. Giant face discs, brow tufts, stubby folded wings, tiny feet
if want('owl'):
    p = Pet('owl', dict(body=(0, .02, .10), head=(0, .02, .44), earL=(.105, -.13, .80), tail1=(0, .27, .17), tail2=(0, .36, .13), limbL=(.300, .03, .500)), parent=dict(limbL='body', limbR='body'), walk='waddle',
        face=dict(eye=(.158, .580, .128), mouth=(.36, .001), cheek=(.262, .5, .0)), mat=dict(gloss=.10, blushAmt=0))
    p.blob(loft('egg', [(0, .025, .095, .205, .190, 2.1), (0, .030, .210, .318, .285, 2.15), (0, .025, .365, .345, .305, 2.2), (0, .015, .530, .330, .285, 2.25), (0, .010, .675, .280, .242, 2.2), (0, .010, .770, .195, .175, 2.1)], seg=26, sub=3, cap=(.55, .55), capn=4), lambda P: (lambda k: {'head': k, 'body': 1 - k})(ss(.33, .53, P[:, 2]))); p.blob(ball('crown', (0, .005, .690), (.285, .250, .190), 2.05, seg=22, rings=11), 'head')
    p.pair(lambda: ball('disc', (.150, -.225, .572), (.186, .072, .186), 2.0, seg=20, rings=10, rot=rot(-6, 0, 17)), 'head'); p.pair(lambda: loft('brow', [(.018, -.300, .675, .038, .036, 2), (.120, -.270, .765, .046, .042, 2), (.215, -.180, .800, .040, .038, 2)], seg=10, sub=2), 'head')
    def feath(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .05, .9)
        bib = inside(oval(x, z - .215, .225, .195), .04) * (y < -.02) * (N[:, 1] < -.1) * (N[:, 2] > -.93); c = to(c, 2, bib)
        row = z * 14; i = np.floor(row); u = (x * 10.5 + .5 * (i % 2)) % 1 - .5; v = row - i; sc = np.abs(v - (.30 + 1.5 * u * u)) < .10; c = to(c, 1, bib * sc * (z < .385) * (z > .08), .95)
        dc = oval((ax - .150), z - .572, .172, .174); f = (y < -.09) * (N[:, 1] < -.04); c = to(c, 2, inside(dc, .02) * f, 1.03)
        ray = np.sin(np.arctan2(z - .572, ax - .150) * 20); c = val(c, .84, inside(dc, .03) * f * ss(.80, .86, dc) * (ray > .2)); c = to(c, 3, (np.abs(dc - 1.05) < .045) * f, .92)
        for a, sz, r in ((.35, .68, .024), (.95, .74, .019), (1.45, .64, .025), (.75, .57, .020), (1.25, .49, .024), (.25, .48, .021), (.6, .40, .022), (1.0, .34, .018)): c = to(c, 2, inside(oval(np.arctan2(ax, y) - a, z - sz, r / .27, r * 1.3), .08) * (y > -.05), .97)
        return c
    p.skin(feath, tris=1060, soft=.05)
    p.add(leaf('tuft', [(.055, -.255, .745), (.150, -.190, .855), (.245, -.115, .930), (.325, -.070, 1.010)], [.046, .066, .056, .016], [.036, .040, .032, .012], seg=8, sub=2, side=(1, 0, -.8)), 'earL', lambda P, N: to(coat(zone(P, 1), P, .7, 1.1), 3, ss(.0, .006, P[:, 2] + P[:, 0] * .5 - 1.085 + zig(P[:, 0] - P[:, 2], .012, 14)), .98), piece='ears', mirror=True, tris=90)
    p.add(loft('beak', [(0, -.290, .560, .050, .036, 2.2), (0, -.358, .522, .046, .042, 2.1), (0, -.362, .456, .017, .017, 2)], seg=10, sub=2, cap=(.5, .9), capn=2, ref=(0, -1, .2)), 'head', lambda P, N: val(zone(P, 3, 1.1), .6, line(P[:, 2] - .500 - 1.8 * P[:, 0] ** 2, .006) * (P[:, 1] < -.30)), texel=1.2, tris=90)
    wg = [leaf('w0', [(.285, .015, .545), (.370, .030, .430), (.400, .055, .285), (.375, .085, .170)], [.075, .160, .165, .070], [.045, .060, .055, .030], seg=12, sub=2, face=(1, 0, .1))] + [ball('s%d' % i, (.400 - .010 * abs(i), y, z), (.036, .062, .070), 2.1, seg=8, rings=5) for i, (y, z) in enumerate(((-.060, .235), (.035, .185), (.125, .180)))]
    def wing(P, N):
        x, y, z = P.T; c = coat(zone(P, 1, .84), P, .1, .6); a = np.sqrt((y - .03) ** 2 + (z - .52) ** 2) - zig(np.arctan2(y - .03, .52 - z), .012, 3.2)
        for r in (.18, .26, .34): c = val(c, .62, (np.abs(a - r) < .0055))
        return to(c, 2, (np.abs(a - .215) < .016) * 1., .98)
    p.add(join('wing', wg), 'limbL', wing, mirror=True, texel=.8, ao=.7, tris=230)
    p.add(join('feet', [ball('t%d' % i, (.115 + dx, -.165 + abs(dx) * .5, .032), (.032, .066, .034), 2.2, seg=6, rings=3, rot=rot(0, 0, -dx * 260)) for i, dx in enumerate((-.060, 0, .060))] + [loft('shank', [(.115, -.05, .13, .044, .044, 2), (.115, -.09, .04, .040, .040, 2)], seg=6, sub=1, capn=1)]), 'root', lambda P, N: val(zone(P, 3, 1.1), .62, (np.abs((P[:, 1] * 38) % 1 - .5) > .38) * (P[:, 2] > .035)), mirror=True, texel=.7)
    p.add(join('tail', [leaf('q%d' % i, [(dx * .5, .24, .22), (dx, .345, .150), (dx * 1.7, .430, .105 - abs(dx) * .1 + .02)], [.050, .070, .040], [.032, .030, .018], seg=8, sub=1) for i, dx in enumerate((-.075, .075, 0))]), 'tail1', lambda P, N: to(zone(P, 1, .92), 2, (np.abs(P[:, 1] - .39) < .014) * 1., .98), piece='tail', texel=.7, tris=120)
    p.anchor(hat=((0, -.005, .835), (3, 0, 0), 1.05), horn=((.130, -.040, .795), (0, 22, 0), .95), brow=((0, -.02, .775), (-10, 0, 0), (1.12, 1.14, 1.0)), neck=((0, .015, .390), (4, 0, 0), (2.20, 1.98, 1.4)), back=((0, .310, .40), (-4, 0, 0), .95), wing=((.12, .26, .46), (0, 0, 0), .95), tail=((0, .27, .16), (0, 0, 0), .9))

# =================================================================== JELLY: floating bell with a frilled skirt, pigtail ribbons and curly legs
if want('jelly'):
    p = Pet('jelly', dict(body=(0, 0, .46), head=(0, 0, .52), earL=(.300, .02, .475), tail1=(0, .13, .40), tail2=(0, .19, .22), limbL=(.12, -.08, .41)), parent=dict(limbL='body', limbR='body', earL='body', earR='body'), walk='hover',
        face=dict(eye=(.150, .655, .094), mouth=(.560, .092), cheek=(.250, .555, .050)), mat=dict(gloss=.75, jelly=.5, blushAmt=.6))
    p.blob(ball('bell', (0, 0, .600), (.355, .340, .330), 2.15, seg=26, rings=15), 'head'); n = 10
    p.blob(ball('fill', (0, 0, .47), (.29, .28, .06), 2.4, seg=22, rings=7), 'head')
    for i in range(n): a = 2 * math.pi * (i + .5) / n; p.blob(ball('frill', (.300 * math.sin(a), -.288 * math.cos(a), .432 + .014 * (i % 2)), (.104, .104, .072), 2.1, seg=12, rings=7), 'head')
    def jel(P, N):
        x, y, z = P.T; an = np.arctan2(x, -y); c = zone(P, 1); c = to(c, 2, ss(.62, .42, z) * .40); c = coat(c, P, .35, .95, .05); r = np.hypot(x, y)
        q = (an - math.pi / 4) / (math.pi / 2); ca = np.round(q) * math.pi / 2 + math.pi / 4                    # four moons in the crown, like a real moon jelly
        px, py = x - .150 * np.sin(ca), y + .145 * np.cos(ca); d = oval(px * np.cos(ca) + py * np.sin(ca), px * np.sin(ca) - py * np.cos(ca), .088, .070); c = to(c, 3, (np.abs(d - .80) < .24) * (z > .74), 1.08)
        rays = np.abs(((an * n / (2 * math.pi)) % 1) - .5); c = val(c, .80, (1 - ss(.03, .05, rays)) * (z > .475) * (z < .56 - .02 * np.abs(np.sin(an * 5))) * (1 - (y < -.12) * (np.abs(x) < .30)))
        e = z - .452 - .018 * np.cos(an * n + math.pi); c = to(c, 3, (np.abs(e) < .013) * (N[:, 2] < .75), 1.0); c = to(c, 2, 1 - ss(-.004, .004, e + .013), 1.02); c = val(c, .50, (N[:, 2] < -.72) * (r < .28) * 1.)
        for a, sz, s in ((1.9, .69, .024), (2.25, .61, .033), (2.7, .71, .020), (-2.0, .64, .028), (-2.5, .70, .024), (-2.75, .58, .018)): c = to(c, 2, inside(oval((an - a) * .33, z - sz, s, s), .06), 1.06)
        return c
    p.skin(jel, tris=1250, mirror=False, soft=.05, smooth_it=5)
    def curl(name, x, y, z0, sx, L=.36, r=.050, ph=0): return loft(name, [(x + sx * .070 * math.sin(ph + t * 5.0) * (.35 + t), y + .045 * math.sin(ph + 1 + t * 5.6), z0 - L * t, r * (1.0 - .45 * t), r * (1.0 - .45 * t), 2) for t in np.linspace(0, 1, 7)], seg=6, sub=1, cap=(0, 1), capn=1)
    leg = lambda P, N: to(coat(zone(P, 2, .98), P, .1, .5, .04), 3, (np.abs((P[:, 2] * 11) % 1 - .5) < .13) * (P[:, 2] < .34), 1.0)
    p.add(join('legs', [curl('a', .125, -.140, .43, 1, .33, .064, .4), curl('b', .185, .080, .43, 1, .27, .058, 1.6)]), 'limbL', leg, texel=.8, ao=.6); p.add(join('legsR', [curl('c', -.115, -.140, .43, -1, .29, .064, 1.2), curl('d', -.185, .080, .43, -1, .30, .058, .3)]), 'limbR', leg, texel=.8, ao=.6)
    p.add(curl('tail', .0, .150, .43, 1, .38, .070, 0), two('tail1', 'tail2', lambda P: -P[:, 2], -.30, -.18), leg, texel=.8, ao=.6)
    def rib_(s):                                               # frilly pigtail ribbon
        o = leaf('rib', [(s * .310, .010, .480), (s * .400, .015, .410), (s * .425, .02, .310), (s * .380, .03, .220), (s * .425, .03, .140), (s * .490, .02, .105)], [.036, .066, .080, .074, .060, .022], [.030, .032, .030, .028, .026, .016], seg=8, sub=3, face=(.35, -1, 0)); return bend(o, lambda P: P + np.stack([0 * P[:, 0], .022 * np.sin(P[:, 2] * 44), 0 * P[:, 0]], 1))
    rc = lambda z: np.interp(z, (.105, .140, .220, .310, .410, .480), (.490, .425, .380, .425, .400, .310))
    p.add(rib_(1), 'earL', lambda P, N: to(coat(zone(P, 3, 1.02), P, .1, .55, .04), 2, np.abs(P[:, 0] - rc(P[:, 2])) > .042, 1.05), piece='ribbons', mirror=True, texel=.8, ao=.6, tris=150)
    p.anchor(hat=((0, 0, .925), (0, 0, 0), 1.0), horn=((.165, -.02, .870), (0, 26, 0), .95), brow=((0, -.0, .800), (-8, 0, 0), (1.24, 1.28, 1.0)), neck=((0, 0, .425), (0, 0, 0), (2.15, 2.08, 1.2)), back=((0, .340, .60), (0, 0, 0), .9), wing=((.17, .28, .60), (0, 0, 0), .95), tail=((0, .15, .40), (0, 0, 0), .8))

# =================================================================== GOLEM: a walking stone wall. Head sunk between boulder shoulders, fists on the floor, moss cap with a sprout, pebbles for a tail
if want('golem'):
    p = Pet('golem', dict(body=(0, .05, .20), head=(0, -.10, .56), earL=(.02, -.03, .98), earR=(-.02, -.03, .98), tail1=(0, .30, .22), tail2=(0, .44, .15), limbL=(.33, .02, .62)), walk='stomp', parent=dict(limbL='body', limbR='body'),
        face=dict(eye=(.132, .765, .092), mouth=(.590, .125), cheek=(.165, .640, .0)), mat=dict(gloss=.0, blushAmt=0))
    def seg_d(P, K):
        d = np.full(len(P), 9.)
        for ch in K:
            for a, b in zip(V(ch), V(ch)[1:]): u = b - a; t = np.clip(((P[:, [0, 2]] - a) @ u) / (u @ u), 0, 1); d = np.minimum(d, np.linalg.norm(P[:, [0, 2]] - a - t[:, None] * u, axis=1))
        return d
    def stone(seed, z0=0, z1=.9):
        def f(P, N):
            c = coat(zone(P, 1), P, z0, z1, .14); f1 = N @ V((.35, -.45, .82)); c = val(c, 1.14, ss(.55, .95, f1)); c = val(c, .84, ss(.1, -.6, N[:, 2]))
            c = val(c, .70, chips(P, seed, 15, (.012, .030))); return val(c, 1.18, chips(P, seed + 50, 9, (.010, .022)))
        return f
    def cracked(base, front, back=()):
        def f(P, N):
            c = base(P, N); d = np.where(P[:, 1] < .03, seg_d(P, front), seg_d(P, back) if back else 9.); w = .0150 * (1 + .35 * np.sin(P[:, 2] * 70)); c = val(c, .55, 1 - ss(w * 1.2, w * 2.0, d)); return to(c, 3, 1 - ss(w * .85, w * 1.05, d), 1.25)
        return f
    p.add(rock('torso', (0, .045, .400), (.315, .275, .290), 3, cuts=16, n=250, planes=[((0, -1, .05), .80)]), 'body', cracked(stone(1), [((.12, .49), (.05, .42), (.10, .34), (.02, .25)), ((.10, .34), (.20, .30), (.22, .22)), ((.05, .42), (-.05, .40), (-.09, .33))], [((-.16, .55), (-.06, .45), (-.12, .36), (.0, .28)), ((-.06, .45), (.08, .42), (.13, .33))]), texel=1.0)
    p.add(rock('head', (0, -.125, .765), (.310, .280, .225), 8, cuts=13, n=230, planes=[((0, -1, 0), .64)]), 'head', (lambda P, N: val(cracked(stone(2), [((.275, .96), (.225, .88), (.262, .80))])(P, N), 1.14, inside(oval(np.abs(P[:, 0]) - .13, P[:, 2] - .765, .125, .120), .25) * (P[:, 1] < -.2))), face=True, texel=1.15)
    p.add(rock('jaw', (0, -.185, .590), (.245, .225, .100), 12, cuts=10, n=170, planes=[((0, -1, .1), .84)]), 'head', lambda P, N: val(stone(3)(P, N), .93), face=True, texel=1.1)
    p.add(rock('browL', (.130, -.300, .890), (.120, .075, .042), 21, cuts=10, n=70, r_=rot(-8, 12, 12)), 'head', lambda P, N: val(stone(4)(P, N), 1.06), texel=.9); p.add(rock('browR', (-.130, -.300, .905), (.120, .075, .046), 25, cuts=10, n=70, r_=rot(-8, 4, -12)), 'head', lambda P, N: val(stone(4)(P, N), 1.06), texel=.9)
    p.add(rock('shL', (.335, .035, .590), (.170, .160, .150), 5, cuts=13, n=112, r_=rot(0, 16, 0)), 'limbL', stone(5), texel=.8); p.add(rock('shR', (-.340, .035, .605), (.180, .165, .160), 15, cuts=13, n=112, r_=rot(0, -12, 0)), 'limbR', stone(6), texel=.8)
    p.add(rock('elL', (.405, .005, .420), (.105, .105, .100), 6, cuts=9, n=70), 'limbL', lambda P, N: val(stone(7)(P, N), .80), texel=.7); p.add(rock('elR', (-.410, .005, .425), (.105, .105, .100), 16, cuts=9, n=70), 'limbR', lambda P, N: val(stone(8)(P, N), .80), texel=.7)
    for s, b in ((1, 'L'), (-1, 'R')):
        K_ = [((.36, .30), (.42, .23), (.38, .15), (.44, .08))] if s > 0 else [((-.47, .27), (-.41, .20), (-.46, .13))]
        p.add(rock('fist' + b, (s * .420, -.060, .200), (.175, .195, .205), 7 if s > 0 else 17, cuts=13, n=160, planes=[((0, 0, -1), .92), ((0, -1, .1), .84)]), 'limb' + b, cracked(stone(9 + s), K_), texel=.85)
        p.add(rock('foot' + b, (s * .150, -.065, .085), (.130, .165, .092), 9 if s > 0 else 19, cuts=10, n=84, planes=[((0, 0, -1), .88)]), 'root', lambda P, N: val(stone(11)(P, N), .92), texel=.7)
    def drape(name, c, r, dr, tris_):                       # moss: a soft lid with drips
        L = [ball('m', c, r, 2.4, seg=18, rings=9)]
        for a, l in dr: x, y = c[0] + r[0] * .93 * math.sin(a), c[1] - r[1] * .93 * math.cos(a); L.append(loft('d', [(x * .96, y * .96 + c[1] * .04, c[2] + .01, .046, .040, 2), (x * 1.01, y * 1.01, c[2] - l * .6, .040, .032, 2), (x * 1.01, y, c[2] - l, .031, .026, 2)], seg=8, sub=2, cap=(.5, 1)))
        return fuse(name, L, voxel=.012, smooth_it=4, tris=tris_)
    moss = lambda P, N: val(coat(zone(P, 2), P, .7, 1.0, .12), .76, chips(P, 5, 30, (.014, .032)))
    p.add(drape('cap', (0, -.105, .952), (.262, .225, .062), ((.75, .10), (1.75, .085), (2.6, .12), (-.35, .055), (-1.15, .11), (-1.9, .12), (-2.8, .08)), 220), 'head', moss, texel=.8)
    p.add(drape('pad', (.350, .035, .720), (.135, .130, .042), ((.3, .06), (1.4, .10), (2.8, .06)), 100), 'limbL', moss, texel=.7)
    p.add(leaf('st', [(0, -.06, .985), (.005, -.05, 1.070)], [.022, .018], [.022, .018], seg=6, sub=1), 'head', lambda P, N: zone(P, 2, .8), piece='sprout', texel=.6)
    for s, b in ((1, 'earL'), (-1, 'earR')): p.add(leaf('lf' + b, [(s * .004, -.05, 1.055), (s * .075, -.070, 1.120 + .02 * s), (s * .155, -.095, 1.130 + .03 * s), (s * .215, -.120, 1.080 + .035 * s)], [.016, .062, .066, .014], [.014, .019, .016, .009], seg=8, sub=2, side=(0, 1, 0)), b, lambda P, N: val(zone(P, 2, 1.18), .74, line(P[:, 1] + .05 + .3 * np.abs(P[:, 0]), .007)), piece='sprout', texel=.7, tris=60)
    for i, (y, z, r, b) in enumerate(((.355, .215, .092, 'tail1'), (.475, .150, .070, 'tail2'), (.565, .105, .050, 'tail2'))): p.add(rock('peb%d' % i, (.015 * i, y, z), (r, r, r * .92), 30 + i, cuts=9, n=50), b, stone(20 + i), piece='tail', texel=.6)
    p.anchor(hat=((0, -.110, .990), (0, 0, 0), 1.0), horn=((.170, -.100, .940), (0, 26, 0), 1.05), brow=((0, -.110, .860), (-6, 0, 0), (1.18, 1.20, 1.0)), neck=((0, -.02, .520), (14, 0, 0), (1.82, 1.65, 1.15)), back=((0, .320, .46), (-4, 0, 0), 1.0), wing=((.14, .28, .56), (0, 0, 0), 1.05), tail=((0, .30, .20), (0, 0, 0), .9))

# =================================================================== ADD-ONS. Modelled round the origin of their anchor; zones 1-3 take the pet's three PART colours
if want('parts'):
    a = Addon('shellhat', 'hat')                              # half an eggshell with the crack rim
    bm = bmesh.new(); S_, R_ = 24, 4; vs = []
    for j in range(R_ + 1):
        for i in range(S_):
            an = 2 * math.pi * i / S_; t = j / R_; zr = -.045 + (.034 if i % 4 in (0, 1) else -.018) * (1 if i % 8 < 4 else .7); z = zr * (1 - t) + .21 * math.sin(t * math.pi / 2) * (t > 0) * 1.0 + zr * 0; w = math.cos(max(0, t) * math.pi / 2 * .97); vs.append(bm.verts.new((.205 * w * math.sin(an), -.195 * w * math.cos(an), z)))
    for j in range(R_):
        for i in range(S_): bm.faces.new((vs[j * S_ + i], vs[j * S_ + (i + 1) % S_], vs[(j + 1) * S_ + (i + 1) % S_], vs[(j + 1) * S_ + i]))
    bm.faces.new(vs[R_ * S_:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('shellhat'); bm.to_mesh(me); bm.free(); o = link(me, 'shellhat'); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .020; m.offset = -1; apply_mods(o); smooth(o); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free(); move(o, (0, 0, .0), rot(-8, 7, 0))
    def shell(P, N):
        x, y, z = P.T; an = np.arctan2(x, -y); c = zone(P, 1, 1.02)
        for q, sz, r in ((.5, .10, .016), (1.3, .05, .011), (-.4, .15, .013), (-1.1, .07, .018), (2.2, .10, .02), (2.9, .05, .012), (-2.2, .13, .014), (-2.8, .06, .017), (.1, .04, .010)): c = to(c, 2, inside(oval((an - q) * .19, z - sz, r, r * 1.25), .1), 1.0)
        ck = line(an - .95 - zig(z, .09, 14), .022) * (z > .0) * (z < .13); return val(c, .45, ck)
    a.add(o, None, shell, tris=260)
    a = Addon('crown', 'hat'); pts = 5; UP = .012                        # hand-beaten crown on a velvet pad
    o = ring('band', (.130, .126), .026, seg=22, rs=7, n=3, squash=1.7); move(o, (0, 0, UP)); o2 = [leaf('p%d' % i, [(.134 * math.sin(q), -.130 * math.cos(q), .00), (.150 * math.sin(q), -.146 * math.cos(q), .066), (.166 * math.sin(q), -.162 * math.cos(q), .126 + .022 * (i % 2))], [.082, .066, .024], [.024, .024, .018], seg=8, sub=1, side=(math.cos(q), math.sin(q), 0)) for i in range(pts) for q in [2 * math.pi * i / pts]]
    a.add(join('crown', [o] + o2), None, lambda P, N: val(zone(P, 1, 1.02), 1.12, ss(.09, .14, P[:, 2])), tris=240); a.add(join('gems', [ball('g%d' % i, (.170 * math.sin(q), -.166 * math.cos(q), 0.156 + .022 * (i % 2)), (.032, .032, .032), 2, seg=8, rings=5) for i in range(pts) for q in [2 * math.pi * i / pts]] + [ball('j%d' % i, (.158 * math.sin(q), -.154 * math.cos(q), .016), (.024, .022, .028), 2.6, seg=8, rings=4) for i in range(pts) for q in [2 * math.pi * i / pts]]), None, lambda P, N: zone(P, 2, 1.1), texel=.8, tris=140)
    a.add(ball('velvet', (0, 0, .045), (.118, .114, .070), 2.2, seg=12, rings=5), None, lambda P, N: val(zone(P, 3), .8, line((np.arctan2(P[:, 0], P[:, 1]) * 6 / 6.283) % 1 - .5, .05)), texel=.8)
    a = Addon('strawhat', 'hat')                              # sun-worn, one bite missing
    def brim(P): r = np.hypot(P[:, 0], P[:, 1]); an = np.arctan2(P[:, 0], -P[:, 1]); P = P.copy(); P[:, 2] += (.030 * np.sin(an * 2 + .5) + .018 * np.sin(an * 3)) * ss(.12, .27, r) - .02 * ss(.12, .27, r); k = 1 - .20 * np.exp(-((an - 1.9) / .16) ** 2) * ss(.17, .27, r); P[:, 0] *= k; P[:, 1] *= k; return P
    o = loft('hat', [(0, 0, -.012, .272, .262, 2), (0, 0, .006, .276, .266, 2), (0, 0, .016, .160, .154, 2.1), (0, 0, .075, .146, .140, 2.2), (0, 0, .135, .118, .112, 2.2)], seg=26, sub=1, cap=(0, .35), capn=2); bend(o, brim)
    def weave(P, N): r = np.hypot(P[:, 0], P[:, 1]); an = np.arctan2(P[:, 0], P[:, 1]); u = np.where(P[:, 2] > .03, P[:, 2] * 1.4, r); k = np.floor(u * 42); c = zone(P, 1, 1.0); c = val(c, .80, (np.abs((u * 42) % 1 - .5) > .36)); c = val(c, 1.12, np.sin(an * 34 + k * 3.14) > .2); return to(c, 2, (np.abs(P[:, 2] - .050 - .004 * np.sin(an * 2)) < .024) * (r < .17) * 1., 1.0)
    a.add(o, None, weave, texel=.9); a.add(join('straws', [loft('s%d' % i, [(.150 * math.sin(q), -.145 * math.cos(q), .055, .008, .008, 2), (.185 * math.sin(q), -.180 * math.cos(q), .11 + h, .007, .007, 2), (.225 * math.sin(q + .1), -.215 * math.cos(q + .1), .135 + h * 1.6, .005, .005, 2)], seg=5, sub=1, cap=(.5, .5), capn=1) for i, (q, h) in enumerate(((.85, .02), (1.0, .045), (1.12, .005)))]), None, lambda P, N: zone(P, 3, 1.0), texel=.6)
    a = Addon('sprout', 'hat')
    a.add(loft('stem', [(0, 0, -.03, .020, .020, 2), (.012, 0, .05, .016, .016, 2), (0, -.01, .125, .014, .014, 2)], seg=7, sub=2), None, lambda P, N: zone(P, 2, .85), texel=.6)
    a.add(join('leaves', [leaf('l%d' % i, [(0, -.01, .115), (s * .075, -.02, .185 + h), (s * .165, -.035, .200 + h), (s * .235, -.055, .145 + h)], [.016, .062, .066, .010], [.014, .018, .016, .008], seg=8, sub=2, side=(0, 1, 0)) for i, (s, h) in enumerate(((1, .02), (-.85, -.01)))]), None, lambda P, N: val(coat(zone(P, 1, 1.05), P, .1, .22), .74, np.maximum(line(P[:, 1] + .01 + .16 * np.abs(P[:, 0]), .006), line((np.abs(P[:, 0]) * 20 + np.abs(P[:, 1] + .02) * 14) % 1 - .5, .07) * .7)), texel=.9, tris=130)
    a.add(ball('mound', (0, 0, -.018), (.055, .055, .032), 2.2, seg=10, rings=5), None, lambda P, N: zone(P, 3, .9), texel=.6)
    a = Addon('ramhorn', 'horn', pair=True)                   # one and a quarter turns, ridged
    K = []
    for t in np.linspace(0, 1, 9): q = -.5 + t * 6.6; r = .105 * (1 - .52 * t); K.append((.045 + .115 * t + .02, .055 - r * math.cos(q) * 1.0 + .03, -.005 + r * math.sin(q) * 1.05 + .035, .054 * (1 - .74 * t), .054 * (1 - .74 * t), 2.2))
    K[0] = (.000, .0, -.025, .056, .056, 2.2)
    o = loft('ram', K, seg=9, sub=2, cap=(.2, .9), capn=2, ref=(1, 0, 0)); uvv = lambda P: np.arctan2(P[:, 2] - .03, P[:, 1] - .085)
    a.add(o, None, lambda P, N: val(zone(P, 1, 1.0), .70, (np.abs((uvv(P) * 3.2) % 1 - .5) > .36) * 1.), hisub=2, fold=None)
    a = Addon('bolthorn', 'horn', pair=True); o = slab('bolt', [(-.055, -.04), (.055, -.04), (.080, .085), (.150, .078), (.105, .320), (.010, .140), (.030, .135), (-.040, .130)], .070, .014, 2); move(o, (0, 0, 0), rot(-6, 8, 0)); a.add(o, None, lambda P, N: to(zone(P, 1, 1.05), 2, ss(.180, .188, P[:, 2] + .3 * P[:, 0]), 1.1), uv='smart')
    a = Addon('antler', 'horn', pair=True); B_ = lambda n, k, r: loft(n, [(*q, a_, a_, 2) for q, a_ in zip(k, r)], seg=7, sub=2, cap=(.4, .9), capn=1)
    a.add(join('ant', [B_('m', [(0, 0, -.03), (.05, .02, .07), (.125, .02, .165), (.130, .0, .285)], (.032, .028, .025, .013)), B_('n', [(.105, .02, .135), (.190, .01, .175), (.225, -.01, .245)], (.022, .019, .010)), B_('o', [(.03, .015, .035), (.010, -.05, .105), (.0, -.065, .160)], (.021, .017, .010))]), None, lambda P, N: val(to(zone(P, 1), 2, ss(.20, .27, P[:, 2]), 1.0), .78, (np.sin(P[:, 2] * 110 + 2 * np.sin(P[:, 0] * 60)) > .75)), texel=.8)
    a.add(join('antl', [leaf('al%d' % i, [q, V(q) + V((dx * .5, -.01, .03)), V(q) + V((dx, -.015, .02))], [.008, .030, .006], [.007, .009, .005], seg=6, sub=1, side=(0, 1, 0)) for i, (q, dx) in enumerate((((.132, 0, .235), -.085), ((.205, 0, .20), .085), ((.05, .02, .09), .08)))]), None, lambda P, N: zone(P, 3, 1.05), texel=.6, tris=50)
    a = Addon('featherwing', 'wing', 'wing', pair=True)       # three overlapping rows
    F = []
    for i, (an, L) in enumerate(((62, .40), (40, .43), (18, .40), (-6, .33), (-30, .25))): q = math.radians(an); d = V((math.cos(q), .30, math.sin(q))); s_ = (-math.sin(q), 0, math.cos(q)); F.append(leaf('f%d' % i, [V((.03, .012 * i, .02)) + d * L * u for u in (.12, .5, .85, 1.0)], [.040, .062, .056, .022], [.020, .020, .015, .009], seg=8, sub=1, side=s_))
    for i, (an, L) in enumerate(((70, .235), (42, .25), (12, .235), (-22, .19))): q = math.radians(an); d = V((math.cos(q), .22, math.sin(q))); s_ = (-math.sin(q), 0, math.cos(q)); F.append(leaf('g%d' % i, [V((.02, -.034, .02)) + d * L * u for u in (.0, .55, 1.0)], [.040, .062, .028], [.022, .022, .012], seg=8, sub=1, side=s_))
    def fw(P, N): r = np.linalg.norm(P - V((.03, 0, .02)), axis=1); c = zone(P, 1, 1.02); c = to(c, 2, ss(.29, .37, r) * 1.0, 1.0); c = val(c, .88, ss(.17, .02, r)); return c
    a.add(join('fw', F), None, fw, texel=.75, ao=.8, tris=280); a.add(ball('knob', (.015, -.005, .02), (.055, .045, .060), 2.2, seg=10, rings=6), None, lambda P, N: zone(P, 1, 1.0), texel=.6)
    a = Addon('collar', 'neck', 'body')                       # leather strap, buckle, cowbell
    a.add(ring('strap', (.152, .150), .021, seg=26, rs=8, n=3.2, squash=1.5), None, lambda P, N: val(val(zone(P, 1), .62, (np.abs(np.abs(P[:, 2]) - .0215) < .0035) * (np.abs((np.arctan2(P[:, 0], P[:, 1]) * 11) % 1 - .5) < .3)), 1.1, ss(.02, .03, P[:, 2])), texel=.8, tris=190)
    bell = loft('bell', [(0, -.190, -.034, .026, .022, 3), (0, -.194, -.060, .036, .028, 3.2), (0, -.200, -.115, .052, .040, 3.2), (0, -.201, -.124, .058, .045, 3.2)], seg=14, sub=1, cap=(.35, 0), capn=2)
    a.add(bell, None, lambda P, N: val(val(zone(P, 2, 1.02), .74, line(P[:, 2] + .100, .005)), .30, (N[:, 2] < -.8) * 1.), texel=1.0, tris=110); a.add(join('clap', [ball('cl', (0, -.200, -.136), (.017, .017, .019), 2, seg=8, rings=5), loft('hoop', [(-.020, -.188, -.030, .008, .008, 2), (0, -.192, -.004, .008, .008, 2), (.020, -.188, -.030, .008, .008, 2)], seg=6, sub=2, ref=(0, 1, 0))]), None, lambda P, N: zone(P, 3, .95), texel=.7)
    a = Addon('scarf', 'neck', 'body')
    sw = lambda P, N: to(zone(P, 1, 1.0), 2, (np.abs((np.arctan2(P[:, 0], -P[:, 1]) * 1.43 + P[:, 2] * 3) % 1 - .5) < .16) * (P[:, 2] > -.075), 1.0)
    a.add(ring('wrap', (.150, .148), .043, seg=24, rs=9, squash=1.05, wob=lambda q: (.006 * math.sin(q * 5), .008 * math.sin(q * 2 + .6))), None, sw, texel=.9, tris=230)
    tl = lambda n, x, L, y: leaf(n, [(x, -.195, -.005), (x * 1.35, y, -.075), (x * 1.5, y - .005, -.075 - L)], [.030, .046, .052], [.022, .020, .016], seg=8, sub=2)
    a.add(join('ends', [tl('e1', .050, .13, -.225), tl('e2', .105, .085, -.215), ball('knot', (.055, -.200, -.012), (.045, .036, .042), 2.4, seg=10, rings=6)]), None, lambda P, N: to(zone(P, 1, 1.0), 2, ((P[:, 2] < -.10) & (P[:, 2] > -.125)) | ((P[:, 2] < -.150) & (P[:, 2] > -.168)), 1.0), texel=.9, tris=180)
    a = Addon('goggles', 'brow')                              # welding goggles, strap goes round the head
    a.add(ring('strap', (.262, .235), .013, seg=28, rs=6, n=3.5, squash=2.2), None, lambda P, N: zone(P, 3, .9), texel=.6, tris=170)
    cup = lambda s: loft('cup', [(s * .098, -.225, .0, .078, .078, 2.2), (s * .100, -.262, .0, .088, .088, 2.2), (s * .102, -.292, .0, .082, .082, 2.2), (s * .102, -.294, .0, .064, .064, 2.1), (s * .102, -.280, .0, .060, .060, 2)], seg=13, sub=1, cap=(0, .12), capn=1, ref=(0, 0, 1))
    def lens(P, N): r = np.hypot(np.abs(P[:, 0]) - .102, P[:, 2]); c = to(zone(P, 1, 1.0), 2, (r < .0635) * (P[:, 1] < -.276), .95); g = (r < .06) * (P[:, 1] < -.27); u = np.abs(P[:, 0]) - .102 + P[:, 2]; c = val(c, 1.7, g * ((np.abs(u - .022) < .012) | (np.abs(u + .008) < .005))); return val(c, .7, line(P[:, 1] + .262, .004) * (r > .07))
    a.add(cup(1), None, lens, mirror=True); a.add(loft('bridge', [(-.03, -.268, .0, .018, .016, 2.4), (.03, -.268, .0, .018, .016, 2.4)], seg=8, sub=1, ref=(0, 0, 1)), None, lambda P, N: zone(P, 1, .8), texel=.7)
    a = Addon('rocketpack', 'back', 'body')                   # two milk churns, a strap and a scorched bottom
    ch = loft('churn', [(.082, .070, -.165, .050, .050, 2), (.082, .070, -.140, .066, .066, 2), (.082, .070, -.105, .056, .056, 2), (.082, .070, -.095, .074, .074, 2.2), (.082, .070, .055, .076, .076, 2.2), (.082, .070, .098, .050, .050, 2), (.082, .070, .118, .046, .046, 2), (.082, .070, .124, .060, .060, 2), (.082, .070, .146, .058, .058, 2)], seg=12, sub=1, cap=(0, .45), capn=1)
    a.add(ch, None, lambda P, N: val(val(to(to(zone(P, 1, 1.0), 2, (np.abs(P[:, 2] + .020) < .026) * 1., 1.0), 2, P[:, 2] > .121, 1.0), .72, (np.abs(np.abs(P[:, 2] + .020) - .062) < .005) * 1.), .30, 1 - ss(-.15, -.115, P[:, 2] + zig(P[:, 0], .006, 30))), mirror=True)
    a.add(join('frame', [loft('bar', [(-.09, .035, z, .014, .022, 3), (.09, .035, z, .014, .022, 3)], seg=8, sub=1, ref=(0, 1, 0)) for z in (-.045, .045)] + [ball('dial', (0, .055, .0), (.036, .034, .040), 2.6, seg=10, rings=5)]), None, lambda P, N: to(zone(P, 3, .9), 2, (P[:, 1] > .075) * (np.hypot(P[:, 0], P[:, 2]) < .025), 1.1), texel=.7)
    a = Addon('brushtail', 'tail', 'tail')                    # big fox brush: bone 'tail' = tail1 then tail2
    fl = [loft('c', [(0, .0, .0, .045, .045, 2), (0, .10, .055, .085, .080, 2), (0, .185, .180, .125, .115, 2), (0, .185, .340, .110, .100, 2), (0, .125, .460, .050, .045, 2), (0, .080, .505, .014, .014, 2)], seg=14, sub=3, cap=(.4, .9))] + [leaf('h%d' % i, [(x * .5, y, z), (x, y + .03, z + .07), (x * 1.35, y + .04, z + .14)], [.05, .042, .010], [.045, .035, .010], seg=8, sub=2) for i, (x, y, z) in enumerate(((.085, .16, .10), (-.085, .16, .13), (.09, .19, .24), (-.09, .18, .26), (.0, .26, .16)))]
    a.add(fuse('brush', fl, voxel=.013, smooth_it=4, tris=330), None, lambda P, N: to(coat(zone(P, 1), P, .0, .5), 2, ss(.0, .008, P[:, 2] - .315 - zig(np.arctan2(P[:, 0], P[:, 1] - .17) / 6.283, .030, 7)), 1.04), uv='smart')

draft = '--draft' in sys.argv
build_all('pets_a', SIZE, SPP, js=None if draft and ONLY and '--js' not in sys.argv else os.path.join(GAME, 'src', 'pets-material.js'), face='--face' in sys.argv, draft=draft)
