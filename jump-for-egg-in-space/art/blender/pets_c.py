"""Pet set C: Fish, Bot, Stalker, Puff, Star, Longtail, 9 add-ons and 6 walks.
$PY art/blender/pets_c.py [atlas] [samples] [--draft] [--only=fish,bot,parts] [--uv] [--anchors] [--nobake]   (flags: see petkit.py; set A is pets.py)
Writes assets/pets_c.glb + .webp and the tables inside src/pets-c.js. --draft keeps everything in art/build/pets_c/ (its own copy of pets-c.js too)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import petkit
from petkit import *
num = [int(a) for a in sys.argv[1:] if a.isdigit()]; SIZE = num[0] if num else 1024; SPP = num[1] if len(num) > 1 else 16
ONLY = next((a[7:].split(',') for a in sys.argv if a.startswith('--only=')), None); want = lambda n: ONLY is None or n in ONLY
reset(); V = np.array
def two(a, b, fn, lo, hi): return lambda P: (lambda k: {a: 1 - k, b: k})(ss(lo, hi, fn(P)))
def dist(P, c): return np.linalg.norm(P - V(c), axis=1)
def tube(name, pts, r, seg=8, sub=2, cap=(.5, .9), capn=2, ref=(0, 1, 0), n=2):
    """Round tube through points; r = one radius per point."""
    return loft(name, [(*q, a, a, n) for q, a in zip(pts, r)], seg=seg, sub=sub, cap=cap, capn=capn, ref=ref)
def along(P, K):
    """Distance to a polyline and how far along it (0..1) the closest place is."""
    K = V(K, float); d = np.full(len(P), 9.); g = np.zeros(len(P)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]
    for i, (a, b) in enumerate(zip(K, K[1:])):
        u = b - a; t = np.clip(((P - a) @ u) / (u @ u), 0, 1); q = np.linalg.norm(P - a - t[:, None] * u, axis=1); g = np.where(q < d, (L[i] + t * (L[i + 1] - L[i])) / L[-1], g); d = np.minimum(d, q)
    return d, g
def facet(name, faces, inset=.0004):
    """Cut-gem look: every face keeps its own flat normal. faces = list of polygons (lists of 3D points). Returns (lo, hi): hi holds each face nine times so petkit's normal transfer only ever finds the face itself."""
    def mesh(nm, copies):
        bm = bmesh.new()
        for F in faces:
            F = V(F, float); c = F.mean(0); n = np.cross(F[1] - F[0], F[2] - F[0]); n /= np.linalg.norm(n) + 1e-12
            G = F + (c - F) / np.maximum(np.linalg.norm(c - F, axis=1, keepdims=True), 1e-6) * inset
            for k in range(copies): bm.faces.new([bm.verts.new(q - n * .00004 * k) for q in G])
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); return link(me, nm)
    lo = mesh(name, 1); m = lo.data; bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(m); bm.free(); return lo, mesh(name + '_hi', 9)
def gem(c, d, r, h, sides=6, tw=0., waist=.62, base=.72, tip=(0, 0)):
    """Faces of one pointed crystal standing at c along d."""
    d = V(d, float); d /= np.linalg.norm(d); t = Vector(d).to_track_quat('Z', 'Y').to_matrix(); t = V(t); ang = [2 * math.pi * (i + .5) / sides + tw for i in range(sides)]
    ringp = lambda k, z: [V(c) + t @ V((r * k * math.cos(a), r * k * math.sin(a), z)) for a in ang]
    A, B = ringp(base, -.02), ringp(1, h * waist); T = V(c) + t @ V((tip[0] * r, tip[1] * r, h)); F = []
    for i in range(sides): j = (i + 1) % sides; F += [[A[i], A[j], B[j], B[i]], [B[i], B[j], T]]
    return F

# =================================================================== FISH: a floating baby whale shark. Wide flat smile, grooved belly, sail fin, tail flukes held up like a flag
if want('fish'):
    p = Pet('fish', dict(body=(0, .02, .38), head=(0, -.08, .40), earL=(.20, -.2, .5), tail1=(0, .24, .43), tail2=(0, .46, .58), limbL=(.255, -.10, .315)), parent=dict(limbL='body', limbR='body'), walk='swim',
        face=dict(eye=(.186, .468, .088), mouth=(.372, .150), cheek=(.262, .372, .046)), mat=dict(gloss=.60, blushAmt=.5))
    SP = [(0, -.345, .405, .235, .185, 2.5), (0, -.225, .400, .318, .262, 2.35), (0, -.04, .392, .338, .285, 2.2), (0, .15, .405, .270, .240, 2.1), (0, .30, .465, .170, .165, 2), (0, .42, .565, .100, .105, 2), (0, .49, .680, .062, .066, 2)]
    def fw(P):
        y = P[:, 1]; h = 1 - ss(-.24, .04, y); a = ss(.16, .32, y); b = ss(.40, .52, y + .3 * (P[:, 2] - .58)); return {'head': h, 'body': (1 - h) * (1 - a), 'tail1': a * (1 - b), 'tail2': a * b}
    p.blob(loft('fish', SP, seg=26, sub=3, cap=(.62, .8), capn=4, ref=(0, 0, 1)), fw); p.blob(ball('chin', (0, -.250, .270), (.225, .150, .110), 2.3), 'head')
    p.pair(lambda: ball('cheek', (.190, -.270, .400), (.135, .105, .105), 2.1), 'head')
    LOB = [(0, .485, .655), (.085, .520, .765), (.190, .575, .865), (.300, .660, .885), (.375, .735, .835)]
    p.pair(lambda: leaf('fluke', LOB, [.050, .098, .112, .086, .022], [.050, .042, .036, .028, .012], seg=12, sub=2, face=(0, -1, .75)), 'tail2')
    p.pair(lambda: leaf('flip', [(.240, -.110, .315), (.345, -.085, .255), (.450, -.030, .190), (.525, .045, .150)], [.078, .098, .086, .024], [.046, .040, .032, .014], seg=12, sub=2, side=(-.25, 1, 0)), 'limbL')
    SPOTS = [(.55, -.02, .030), (.95, -.09, .021), (.95, .07, .026), (1.35, .0, .021), (.42, .13, .020), (.80, .20, .024), (1.25, .17, .018), (.50, .29, .017), (1.1, .30, .016), (.62, -.17, .019), (1.62, -.03, .015)]
    def skin(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .15, .85, .06); cz = np.interp(y, [-.4, -.04, .15, .30, .42], [.405, .392, .405, .465, .565])
        edge = np.interp(y, [-.44, -.30, -.10, .10, .30, .45], [.355, .345, .335, .325, .400, .52]) + .010 * np.sin(y * 34)
        b = (1 - ss(-.004, .004, z - edge)) * (y < .47); fin = np.maximum((ax > .335) * (z < .36) * 1., (z > .665) * (y > .44) * 1.); b = b * (1 - fin); c = to(c, 2, b, 1.02)
        g = np.abs((ax * 15.5) % 1 - .5) * (ax < .27) + 1. * (ax >= .27); c = val(c, .66, b * (1 - ss(.045, .11, g)) * (z < .315) * (y < .12) * (y > -.42))                # throat grooves
        ang = np.arctan2(ax, z - cz)                                                                         # 0 = top of the back
        for a, sy, r in SPOTS: c = to(c, 2, inside(oval((ang - a) * .27, y - sy, r, r), .07) * (1 - fin) * (z > edge + .02), 1.04)
        for i in range(3): c = val(c, .48, inside(oval(y + .085 - i * .050 + .10 * (z - .42), z - .425, .0085, .058 - .010 * i), .22) * (ax > .22) * (1 - fin))              # gills
        c = to(c, 3, ss(.0, .005, ax + .25 * y - .432 - .010 * np.sin(y * 70)) * (z < .30) * (ax > .33), 1.0)                                                              # flipper tips
        c = to(c, 3, ss(.0, .005, ax - .215 + .35 * (z - .85) - .010 * np.sin(z * 60 + ax * 40)) * (z > .70) * (y > .44), 1.0)                                             # fluke tips
        return val(c, .55, inside(oval(ax - .052, z - .530, .014, .009), .2) * (y < -.33))                       # nostrils
    def grooves(P, N): x, y, z = P.T; ax = np.abs(x); g = np.abs((ax * 15.5) % 1 - .5); return -.0065 * (1 - ss(.0, .16, g)) * (ax < .27) * ss(.325, .30, z) * (y < .10) * (y > -.43) * (N[:, 2] < .2)
    p.skin(skin, tris=1450, soft=.045, detail=grooves, smooth_it=6)
    p.add(leaf('sail', [(0, .010, .600), (0, .065, .760), (0, .150, .880), (0, .270, .965)], [.165, .130, .095, .026], [.046, .040, .032, .014], seg=12, sub=2, side=(0, 1, 0)), 'body', lambda P, N: to(val(coat(zone(P, 1), P, .55, .95), .80, line((P[:, 2] * 1.0 - P[:, 1] * .55) * 13 % 1 - .5, .09) * (P[:, 2] > .69) * (P[:, 2] < .86)), 3, ss(.0, .005, P[:, 2] + .42 * P[:, 1] - .925 - .010 * np.sin(P[:, 1] * 60)), 1.0), piece='fin', tris=150)
    p.add(join('nubs', [ball('n%d' % i, (0, y, z), (.020, .036, .028), 2, seg=7, rings=4) for i, (y, z) in enumerate(((.300, .635), (.375, .705)))]), 'tail1', lambda P, N: zone(P, 3, 1.0), piece='fin', texel=.7)
    p.anchor(hat=((0, -.165, .648), (10, 0, 0), 1.0), horn=((.105, -.215, .620), (18, 14, 0), .92), brow=((0, -.150, .560), (-4, 0, 0), (1.22, 1.16, 1.0)), neck=((0, -.030, .400), (90, 0, 0), (2.18, 1.86, 1.5)), back=((0, .085, .660), (72, 0, 0), 1.0), wing=((.12, .06, .60), (0, 0, 0), 1.0), tail=((0, .42, .55), (0, 0, 0), .8),
        body=((0, .070, .400), (0, 0, 0), 1.0), globe=((0, -.170, .410), (0, 0, 0), 1.0), cans=((0, -.120, .420), (0, 0, 0), 1.0), eyes=((0, -.36, .468), (0, 0, 0), 1.0))

# =================================================================== BOT: wind-up toy robot. TV head with a glowing face, hose arms with grabbers, big boots, a key in its back
if want('bot'):
    p = Pet('bot', dict(body=(0, .02, .20), head=(0, .0, .475), earL=(.195, .01, .405), tail1=(0, .20, .36), tail2=(0, .26, .36), limbL=(.105, .02, .215)), parent=dict(earL='body', earR='body'), walk='march',
        face=dict(eye=(.112, .725, .072), mouth=(.632, .062), cheek=(.2, .6, .0)), mat=dict(gloss=.62, blushAmt=0, ink='#74f3ff', iris='#e6ffff', tongue='#ff8fc0', screen=1))
    HZ = .712; SCR = lambda P, a=.236, b=.152, n=4.4: (np.abs(P[:, 0] / a) ** n + np.abs((P[:, 2] - HZ) / b) ** n) ** (1 / n)
    def head(P, N):
        x, y, z = P.T; c = coat(zone(P, 1), P, .45, .95, .03); s = SCR(P); f = y < -.235
        c = to(c, 2, f * inside(SCR(P, .292, .206, 3.9), .02), 1.0); c = to(c, 3, f * (s < 1.0) * (y > -.288), .10); c = val(c, .62, f * line(s - 1.03, .018))
        seam = np.abs(y - .030) < .0055; c = val(c, .55, seam * 1.); c = to(c, 2, (np.abs(y + .075) < .020) * 1., 1.0)
        for a in np.linspace(0, 2 * math.pi, 9)[:-1]: c = val(c, .60, inside(oval(x - .235 * np.cos(a), z - HZ - .155 * np.sin(a), .012, .012), .2) * (y > .165))
        return val(c, .55, (np.abs((z * 34) % 1 - .5) < .17) * (np.abs(x) < .10) * (np.abs(z - HZ) < .065) * (y > .17))                                              # vent at the back of the head
    p.add(loft('head', [(0, .185, HZ, .205, .135, 3.2), (0, .135, HZ, .285, .195, 3.4), (0, .030, HZ, .312, .220, 3.6), (0, -.140, HZ, .316, .224, 3.7), (0, -.235, HZ, .302, .212, 3.8), (0, -.285, HZ, .276, .188, 4), (0, -.292, HZ, .252, .166, 4.2), (0, -.262, HZ, .238, .154, 4.4)], seg=30, sub=1, cap=(.35, .10), capn=2, ref=(0, 0, 1)), 'head', head, face=True, texel=1.12, hisub=1)
    p.add(loft('pod', [(.300, -.040, HZ, .088, .088, 2), (.335, -.040, HZ, .092, .092, 2), (.352, -.040, HZ, .080, .080, 2), (.354, -.040, HZ, .056, .056, 2), (.380, -.040, HZ, .050, .050, 2)], seg=14, sub=1, cap=(0, .35), capn=1, ref=(0, 0, 1)), 'head', lambda P, N: val(to(zone(P, 3, 1.0), 2, (P[:, 0] > .351) * 1., 1.05), .70, line(np.hypot(P[:, 1] + .04, P[:, 2] - HZ) - .058, .006) * (P[:, 0] > .34)), mirror=True, texel=.9)
    p.add(join('aerial', [loft('st', [(.120, .04, .925, .030, .030, 2.4), (.120, .04, .948, .026, .026, 2.4), (.121, .04, .952, .011, .011, 2), (.128, .045, 1.030, .009, .009, 2)], seg=8, sub=1, cap=(0, 0), capn=1), ball('bl', (.130, .046, 1.055), (.034, .034, .034), 2, seg=10, rings=6)]), 'head', lambda P, N: to(zone(P, 2, .9), 3, P[:, 2] > 1.018, 1.25), piece='aerial', texel=.8)
    p.add(loft('neck', [(0, .005, .440, .098, .092, 2), (0, .005, .456, .112, .104, 2), (0, .005, .472, .092, .086, 2), (0, .005, .488, .108, .100, 2), (0, .005, .510, .090, .084, 2)], seg=14, sub=1, cap=(0, 0), capn=1), two('body', 'head', lambda P: P[:, 2], .45, .49), lambda P, N: val(zone(P, 2, .72), .7, line((P[:, 2] - .464) % .032 - .008, .006)), texel=.6)
    BX = lambda P: np.abs(P[:, 0])
    def torso(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .15, .5, .03); f = y < -.02
        d = (np.abs(x / .122) ** 3.4 + np.abs((z - .350) / .085) ** 3.4) ** (1 / 3.4); c = to(c, 2, inside(d, .03) * f, 1.02); c = val(c, .60, line(d - 1.03, .045) * f)     # chest plate
        c = to(c, 3, inside(oval(x + .052, z - .358, .036, .036), .07) * f, 1.18); c = val(c, .62, line(oval(x + .052, z - .358, .043, .043) - 1, .07) * f); c = val(c, 1.55, inside(oval(x + .064, z - .372, .010, .008), .3) * f)       # big button
        for i, h in enumerate((.034, .052, .024)): c = to(c, 3 if i == 1 else 1, (np.abs(x - .025 - i * .026) < .0085) * (z > .322) * (z < .324 + h) * f, 1.0)
        c = val(c, .5, (np.abs(z - .322) < .003) * (np.abs(x - .052) < .042) * f)
        h_ = ((x * 1.0 + z * 1.0 + y * 0) * 13) % 1; bd = (z > .218) * (z < .262); c = to(c, 3, bd * 1., 1.0); c = to(c, 2, bd * (np.abs(((np.arctan2(x, -y) * .19 + z) * 14.7) % 1 - .5) < .25), 1.0); c = val(c, .62, line(z - .264, .0035) + line(z - .216, .0035))
        for sx, sz in ((.150, .425), (.150, .285)): c = val(c, .55, inside(oval(ax - sx, z - sz, .010, .010), .25) * f)
        return c
    p.add(loft('torso', [(0, .02, .165, .120, .105, 2.6), (0, .02, .210, .182, .155, 2.9), (0, .02, .300, .208, .176, 3), (0, .015, .395, .200, .168, 3), (0, .010, .448, .142, .125, 2.7)], seg=22, sub=2, cap=(.2, .3), capn=2), 'body', torso, texel=1.0)
    ARM = [(.185, .010, .405), (.268, .012, .392), (.322, -.022, .328), (.332, -.085, .272)]
    def hose(P, N): d, g = along(P, ARM); return val(zone(P, 2, .80), .60, (np.abs((g * 9) % 1 - .5) > .34) * 1.)
    p.add(tube('arm', ARM, (.046, .043, .041, .043), seg=8, sub=3, cap=(0, 0), capn=1), 'earL', hose, mirror=True, texel=.7, ao=.7)
    p.add(join('cuff', [ball('sh', (.205, .010, .405), (.052, .062, .062), 2.3, seg=10, rings=6), tube('cf', [(.331, -.070, .286), (.334, -.110, .250)], (.064, .068), seg=10, sub=1, cap=(.25, .2), capn=1)]), 'earL', lambda P, N: to(zone(P, 1, 1.0), 3, ((P[:, 1] < -.05) * (dist(P, (.334, -.115, .246)) > .067)), 1.0), mirror=True, texel=.7)
    p.add(join('claw', [tube('c%d' % i, [V((.334, -.112, .246)) + rot(38, 0, -4) @ Vector(q) for q in K], r, seg=7, sub=2, cap=(.3, .9), capn=1) for i, (K, r) in enumerate((([(.028, 0, -.01), (.066, 0, -.055), (.048, 0, -.108), (.014, 0, -.128)], (.030, .032, .030, .022)), ([(-.028, 0, -.01), (-.066, 0, -.055), (-.048, 0, -.108), (-.014, 0, -.128)], (.030, .032, .030, .022))))]), 'earL', lambda P, N: zone(P, 2, .98), mirror=True, texel=.7, ao=.7)
    p.add(tube('leg', [(.105, .02, .235), (.110, .015, .150), (.112, .010, .085)], (.050, .047, .050), seg=8, sub=2, cap=(0, 0), capn=1), 'limbL', lambda P, N: val(zone(P, 2, .80), .6, (np.abs((P[:, 2] * 36) % 1 - .5) > .32) * 1.), mirror=True, texel=.6, ao=.7)
    p.add(loft('boot', [(.118, -.035, .004, .098, .142, 2.7), (.118, -.035, .030, .104, .148, 2.7), (.118, -.030, .040, .098, .140, 2.7), (.118, -.018, .085, .092, .118, 2.6), (.115, .005, .120, .074, .080, 2.3), (.113, .008, .146, .070, .074, 2.2)], seg=16, sub=1, cap=(.0, .2), capn=1), 'limbL', lambda P, N: val(to(to(zone(P, 1, 1.0), 2, 1 - ss(-.002, .002, P[:, 2] - .036), .95), 3, (P[:, 2] > .124) * 1., 1.0), .6, line(P[:, 1] + .100 + .15 * (P[:, 2] - .08), .005) * (P[:, 2] > .042)), mirror=True, texel=.8)
    KY = [tube('ks', [(0, .180, .36), (0, .275, .36)], (.024, .022), seg=8, sub=1, cap=(0, .3), capn=1, ref=(0, 0, 1)), ball('kb', (0, .285, .36), (.034, .026, .034), 2.4, seg=8, rings=4)]
    for s in (1, -1): KY.append(bend(ring('kw%d' % s, (.046, .046), .019, seg=12, rs=6), lambda P, s=s: np.stack([P[:, 0] + s * .066, P[:, 2] + .288, P[:, 1] + .36], 1)))
    p.add(join('key', KY), 'tail1', lambda P, N: zone(P, 3, 1.05), piece='tail', texel=.7)
    p.anchor(hat=((0, -.035, .925), (0, 0, 0), 1.04), horn=((.165, -.035, .915), (0, 14, 0), .98), brow=((0, -.045, .860), (-3, 0, 0), (1.20, 1.10, 1.0)), neck=((0, .005, .462), (4, 0, 0), (.98, .98, 1.0)), back=((0, .185, .360), (0, 0, 0), .92), wing=((.10, .165, .385), (0, 0, 0), .95), tail=((0, .18, .22), (0, 0, 0), .8),
        body=((0, .02, .320), (0, 0, 0), 1.0), globe=((0, -.05, .70), (0, 0, 0), 1.0), cans=((0, -.05, .70), (0, 0, 0), 1.0), eyes=((0, -.3, .725), (0, 0, 0), 1.0))

# =================================================================== STALKER: a tiny alien on tiptoe. Balloon head, matchstick limbs, dangling hands, always sneaking up on you
if want('stalker'):
    p = Pet('stalker', dict(body=(0, .02, .32), head=(0, .0, .545), earL=(.105, .01, .475), tail1=(0, .12, .33), tail2=(0, .20, .30), limbL=(.070, .02, .315)), parent=dict(earL='body', earR='body'), walk='sneak',
        face=dict(eye=(.140, .775, .118), mouth=(.632, .058), cheek=(.222, .668, .042)), mat=dict(gloss=.45, blushAmt=.42, eye='tall', mouth='smile'))
    p.blob(ball('brain', (0, .005, .845), (.312, .262, .228), 2.15, seg=26, rings=14), 'head'); p.blob(ball('face', (0, -.075, .700), (.205, .180, .150), 2.1), 'head'); p.blob(ball('chin', (0, -.095, .612), (.105, .105, .070), 2.1), 'head')
    p.blob(tube('neck', [(0, .02, .44), (0, .005, .58)], (.056, .054), seg=12, sub=2), two('body', 'head', lambda P: P[:, 2], .50, .57))
    p.blob(loft('pear', [(0, .025, .300, .112, .108, 2.1), (0, .015, .365, .138, .132, 2.1), (0, .020, .440, .100, .094, 2), (0, .020, .495, .066, .062, 2)], seg=18, sub=3, cap=(.8, .7)), 'body')
    LEG = [(.066, .020, .310), (.108, -.045, .200), (.100, .030, .085), (.104, .018, .052)]
    p.pair(lambda: tube('leg', LEG, (.056, .044, .036, .040), seg=10, sub=3), 'limbL'); p.pair(lambda: ball('foot', (.112, -.052, .040), (.072, .112, .042), 2.3, rot=rot(0, 0, 8)), 'limbL')
    for i, (dx, dy) in enumerate(((-.040, .012), (.008, -.012), (.054, .012))): p.pair(lambda dx=dx, dy=dy: ball('toe', (.118 + dx, -.142 + dy, .036), (.033, .042, .036), 2.1, seg=10, rings=7), 'limbL')
    ARM = [(.078, .015, .478), (.180, .045, .440), (.262, .020, .372), (.248, -.090, .392), (.205, -.180, .428)]
    p.pair(lambda: tube('arm', ARM, (.042, .036, .036, .036, .040), seg=10, sub=3), 'earL'); p.pair(lambda: ball('palm', (.196, -.208, .422), (.050, .046, .044), 2.1), 'earL')
    FIN = [[(.180, -.225, .412), (.158, -.268, .378), (.150, -.272, .322)], [(.206, -.232, .412), (.208, -.282, .372), (.206, -.286, .305)], [(.228, -.212, .412), (.258, -.250, .378), (.262, -.255, .322)]]
    for K in FIN: p.pair(lambda K=K: tube('fin', K, (.023, .021, .029), seg=8, sub=2, cap=(.5, 1)), 'earL')
    def alien(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .0, 1.05, .06)
        tum = inside(oval(x, z - .385, .088, .098), .05) * (y < -.02) * (z > .28) * (z < .50) * (ax < .1); c = to(c, 2, tum, 1.04)
        for i in range(3): c = val(c, .70, tum * line(z - .345 - i * .036 - .25 * x * x * 8, .0035))
        d, g = along(P, ARM); c = to(c, 2, ((ax > .13) * (y < -.150) * (z < .50)) * ss(-.004, .004, -.158 - y + .008 * np.sin(ax * 90 + z * 60)), 1.02)            # gloves
        c = to(c, 2, 1 - ss(-.003, .003, z - .098 - .008 * np.sin(np.arctan2(ax - .10, y) * 5)), 1.02)                                                              # socks
        tip = np.min([dist(np.stack([ax, y, z], 1), K[2]) for K in FIN], 0); c = to(c, 3, inside(tip / .031, .06), 1.12); c = to(c, 3, (y < -.140) * (z < .085) * 1., 1.05)        # finger pads, toes
        for px, py, pz, r in ((.0, -.02, 1.065, .062), (.118, -.105, 1.015, .040), (.205, .030, .985, .034), (.085, .120, 1.02, .046), (.250, .110, .880, .040), (.130, .225, .905, .050), (.0, .245, .800, .036), (.278, -.060, .880, .020), (.055, -.165, 1.0, .018), (.17, .19, .77, .026)):
            q = np.linalg.norm((np.stack([ax, y, z], 1) - V((px, py, pz))), axis=1) / r + .06 * np.sin(np.arctan2(y - py, ax - px) * 5); c = to(c, 3, inside(q, .05) * (z > .7), 1.02); c = val(c, 1.22, inside(q * 1.9, .1) * (z > .7))
        return c
    p.skin(alien, tris=1800, soft=.035, voxel=.0115, smooth_it=5, texel=1.05)
    EAR = [(.285, .035, .800), (.365, .050, .845), (.450, .060, .880), (.535, .060, .945)]
    p.add(leaf('gill', EAR, [.050, .074, .062, .012], [.030, .026, .022, .009], seg=8, sub=2, face=(-.25, -1, .1)), 'head', lambda P, N: (lambda dg: to(coat(zone(P, 1), P, .7, 1.0), 3, (1 - ss(.028, .032, dg[0] / np.interp(dg[1], [0, .4, 1], [1, 1.25, .3]))) * (N[:, 1] < -.1), .95))(along(P, EAR)), piece='ears', mirror=True, texel=.9, tris=90)
    p.anchor(hat=((0, -.005, 1.050), (0, 0, 0), .98), horn=((.150, -.02, 1.010), (0, 22, 0), .95), brow=((0, -.0, .930), (-6, 0, 0), (1.18, 1.14, 1.0)), neck=((0, .008, .520), (6, 0, 0), (.62, .62, .80)), back=((0, .130, .420), (-6, 0, 0), .74), wing=((.06, .11, .44), (0, 0, 0), .90), tail=((0, .12, .33), (0, 0, 0), .7),
        body=((0, .02, .400), (0, 0, 0), 1.0), globe=((0, -.02, .80), (0, 0, 0), 1.0), cans=((0, 0, .80), (0, 0, 0), 1.0), eyes=((0, -.25, .775), (0, 0, 0), 1.0))

# =================================================================== PUFF: a scoop of cloud with a whipped curl on top, mitten paws, two shiny little boots
if want('puff'):
    p = Pet('puff', dict(body=(0, .0, .12), head=(0, .0, .30), earL=(.285, -.05, .330), tail1=(0, .26, .28), tail2=(0, .36, .30), limbL=(.115, -.02, .13)), parent=dict(earL='body', earR='body'), walk='boing',
        face=dict(eye=(.132, .428, .086), mouth=(.340, .082), cheek=(.222, .340, .054)), mat=dict(gloss=.22, blushAmt=.65, mouth='cat'))
    p.blob(ball('core', (0, .010, .390), (.285, .265, .255), 2.1, seg=24, rings=13), 'head'); p.blob(ball('front', (0, -.175, .400), (.225, .130, .165), 2.3, seg=20, rings=11), 'head')
    rg = np.random.default_rng(4)
    def lobes(n, z, R, r, a0, bone, dz=.018, sk=None):
        for i in range(n):
            a = a0 + 2 * math.pi * (i + .5) / n
            if sk and sk(a): continue
            k = 1 + .10 * math.sin(i * 2.4 + z * 9); p.blob(ball('l', (R[0] * math.sin(a), .010 - R[1] * math.cos(a), z + dz * math.cos(i * 2.9)), (r * k, r * k, r * k * .93), 2, seg=14, rings=8), bone)
    lobes(8, .215, (.225, .205), .125, 0, 'body'); lobes(9, .375, (.270, .245), .122, math.pi / 9, 'head', sk=lambda a: math.cos(a) > .62); lobes(6, .540, (.170, .155), .130, 0, 'head', .012, sk=lambda a: math.cos(a) > .9)
    CR = [(-.075, -.055, .610), (.075, -.045, .650), (.085, .065, .695), (-.035, .080, .735), (-.075, -.020, .775), (.020, -.055, .815), (.070, .010, .860), (.030, .040, .915), (-.040, .020, .960), (-.085, -.030, .955), (-.080, -.060, .915)]
    def coat2(P, N):
        x, y, z = P.T; ax = np.abs(x); a = np.arctan2(x, -y); c = coat(zone(P, 1), P, .10, .80, .05)
        c = to(c, 2, ss(.36, .14, z + .018 * np.sin(a * 8)) * .92, 1.0); c = val(c, .92, ss(.40, .12, z) * .8)                                                          # cloud shade underneath
        fl = np.cos(np.arctan2(z - .40, ax) * 9) * .05                                                         # fluffy bib round the face
        fc = oval(x, z - .388, .238, .150) + fl; c = to(c, 2, inside(fc, .025) * (y < -.12) * (N[:, 1] < -.2), 1.06)
        for q, sz, s in ((1.55, .50, .055), (2.15, .36, .070), (-1.7, .42, .062), (-2.35, .52, .050), (2.75, .53, .045), (-2.9, .33, .060)):                                       # painted curls
            u, w = (a - q) * .27, z - sz; r = np.hypot(u, w) / s; t = np.arctan2(w, u) * (1 if q > 0 else -1); c = to(c, 2, (np.abs(((r * 1.9 - t / 6.283) % 1) - .5) < .11) * (r < 1.0) * (r > .12), .98)
        return c
    p.skin(coat2, tris=1500, mirror=False, soft=.05, smooth_it=4, voxel=.0125)
    def whip(P, N): d, g = along(P, CR); return to(coat(zone(P, 1), P, .5, 1.0, .03), 2, (np.abs((g * 7.0 + .10 * np.arctan2(P[:, 2] - .8, P[:, 0])) % 1 - .5) < .16) * (g > .04), 1.02)
    cr = [loft('whip', [(*q, r, r * .92, 2) for q, r in zip(CR, (.105, .122, .118, .106, .094, .082, .068, .056, .044, .034, .018))], seg=12, sub=3, cap=(.6, .9))]
    p.add(fuse('curl', cr, voxel=.0125, smooth_it=3, tris=420), 'head', whip, piece='curl', texel=.95, ao=.8)
    p.add(fuse('mitt', [ball('m0', (.318, -.105, .300), (.074, .070, .066), 2, seg=12, rings=8), ball('m1', (.290, -.155, .335), (.034, .034, .034), 2, seg=8, rings=6), ball('m2', (.285, -.045, .310), (.070, .066, .062), 2, seg=10, rings=7)], voxel=.011, smooth_it=3, tris=130), 'earL', lambda P, N: coat(zone(P, 1, 1.02), P, .2, .4, .03), mirror=True, texel=.8, ao=.8)
    p.add(loft('boot', [(.118, -.060, .004, .078, .112, 2.5), (.118, -.060, .022, .084, .118, 2.5), (.118, -.058, .030, .080, .112, 2.5), (.118, -.048, .070, .074, .092, 2.3), (.116, -.028, .100, .062, .066, 2), (.115, -.026, .125, .070, .074, 2), (.115, -.026, .150, .060, .064, 2)], seg=14, sub=1, cap=(0, 0), capn=1), 'limbL', lambda P, N: to(to(zone(P, 3, 1.0), 2, (P[:, 2] > .102) * 1., 1.05), 2, 1 - ss(-.002, .002, P[:, 2] - .026), .90), mirror=True, texel=.9)
    p.add(fuse('bob', [ball('b', (x, y, z), (r, r, r), 2, seg=12, rings=8) for x, y, z, r in ((0, .315, .270, .088), (.052, .335, .240, .056), (-.052, .335, .245, .055), (.0, .375, .285, .058), (.02, .335, .330, .050))], voxel=.012, smooth_it=2, tris=130), 'tail1', lambda P, N: zone(P, 2, 1.03), piece='tail', texel=.8)
    p.anchor(hat=((0, -.010, .640), (0, 0, 0), 1.06), horn=((.150, -.05, .610), (4, 24, 0), .92), brow=((0, -.030, .545), (-8, 0, 0), (1.18, 1.18, 1.0)), neck=((0, -.005, .235), (4, 0, 0), (2.20, 2.05, 1.3)), back=((0, .290, .42), (-8, 0, 0), .92), wing=((.16, .24, .44), (0, 0, 0), .95), tail=((0, .29, .22), (0, 0, 0), .85),
        body=((0, .0, .330), (0, 0, 0), 1.0), globe=((0, 0, .42), (0, 0, 0), 1.0), cans=((0, 0, .42), (0, 0, 0), 1.0), eyes=((0, -.3, .428), (0, 0, 0), 1.0))

# =================================================================== STAR: a plump five-pointer on two legs, arms up, little boots, a comet swoosh behind
if want('star'):
    p = Pet('star', dict(body=(0, .0, .34), head=(0, .0, .50), earL=(.215, .0, .610), tail1=(0, .13, .46), tail2=(0, .30, .50), limbL=(.125, .0, .30)), parent=dict(earL='body', earR='body', limbL='body', limbR='body'), walk='strut',
        face=dict(eye=(.112, .560, .084), mouth=(.455, .074), cheek=(.195, .468, .048)), mat=dict(gloss=.70, blushAmt=.6))
    C_ = V((0, 0, .515)); D_ = lambda deg: V((math.sin(math.radians(deg)), 0, math.cos(math.radians(deg))))
    def arm(name, deg, L, r0=.205, dy=0, k=1): d = D_(deg); return loft(name, [(*(C_ + d * L * u + V((0, dy * u * u, 0))), r0 * w * k, r0 * q, nn) for u, w, q, nn in ((.0, 1.14, .84, 1.9), (.32, .98, .76, 1.72), (.62, .66, .60, 1.66), (.86, .385, .44, 1.75), (1.0, .235, .30, 2))], seg=16, sub=3, cap=(.4, .95), capn=3, ref=(0, 1, 0))
    p.blob(ball('mid', tuple(C_), (.245, .188, .235), 2.1, seg=24, rings=13), lambda P: (lambda k: {'head': k, 'body': 1 - k})(ss(.38, .56, P[:, 2])))
    p.blob(ball('pout', (0, -.085, .490), (.180, .125, .135), 2.2, seg=18, rings=10), 'head')
    p.blob(arm('top', 0, .520), 'head'); p.pair(lambda: arm('side', 68, .520, .200, -.03), 'earL'); p.pair(lambda: arm('leg', 146, .440, .205), 'limbL')
    ST = [(-.30, .43, .022), (.155, .73, .030), (-.13, .80, .020), (.27, .60, .018), (-.27, .66, .026), (.06, .885, .016), (.215, .335, .024), (-.17, .30, .018)]
    def starry(P, N):
        x, y, z = P.T; c = coat(zone(P, 1), P, .1, 1.0, .04); q = P[:, [0, 2]] - C_[[0, 2]]; r = np.hypot(*q.T); a = np.arctan2(q[:, 0], q[:, 1])
        near = np.min([np.abs(((a - math.radians(t) + math.pi) % (2 * math.pi)) - math.pi) for t in (0, 68, -68, 146, -146)], 0)
        c = to(c, 2, ss(.300, .470, r) * .92, 1.05)                                                              # points fade to the light colour
        c = val(c, 1.13, (1 - ss(.02, .07, near)) * ss(.20, .27, r) * (np.abs(N[:, 1]) > .2)); c = val(c, .84, (1 - ss(.0, .028, np.abs(y))) * (r > .15) * .55)                          # bright ridge, soft seam round the edge
        for sx, sz, s in ST:                                                                                    # little five-point freckles
            u, w = x - sx, z - sz; ra = np.hypot(u, w); t = np.arctan2(u, w); f = s * (.72 + .28 * np.cos(5 * t)); c = to(c, 3, (1 - ss(-.0015, .0015, ra - f)) * (np.abs(N[:, 1]) > .15), 1.0)
        return c
    p.skin(starry, tris=1500, mirror=False, soft=.045, smooth_it=5)
    LG = C_ + D_(146) * .440
    p.add(loft('boot', [(.262, -.050, .004, .086, .122, 2.5), (.262, -.050, .024, .092, .128, 2.5), (.262, -.048, .033, .087, .121, 2.5), (.258, -.036, .080, .082, .100, 2.3), (.246, -.008, .122, .076, .080, 2.1), (.240, -.004, .150, .088, .090, 2.1), (.232, -.002, .182, .084, .086, 2.1), (.232, -.002, .184, .062, .064, 2.1)], seg=16, sub=1, cap=(0, 0), capn=1), 'limbL', lambda P, N: val(to(to(zone(P, 3, 1.0), 2, (P[:, 2] > .127 - .25 * (P[:, 0] - .24)) * 1., 1.05), 2, 1 - ss(-.002, .002, P[:, 2] - .029), .90), 1.3, inside(oval(P[:, 0] - .235, P[:, 2] - .085, .020, .014), .2) * (P[:, 1] < -.10)), mirror=True, texel=.9)
    def sw(name, pts, w): return leaf(name, pts, w, [q * .5 for q in w], seg=8, sub=3, side=(1, 0, 0))
    TL = [sw('s0', [(0, .10, .500), (0, .26, .470), (.0, .40, .520), (.0, .53, .640), (0, .60, .790)], [.105, .118, .100, .066, .010]), sw('s1', [(.080, .11, .430), (.115, .24, .385), (.150, .36, .410), (.180, .47, .500), (.195, .53, .600)], [.065, .078, .068, .046, .008]), sw('s2', [(-.080, .11, .430), (-.115, .24, .385), (-.150, .36, .410), (-.180, .47, .500), (-.195, .53, .600)], [.065, .078, .068, .046, .008])]
    p.add(join('comet', TL), two('tail1', 'tail2', lambda P: P[:, 1], .26, .40), lambda P, N: to(to(zone(P, 1, 1.05), 3, ss(.26, .46, P[:, 1] + .3 * (P[:, 2] - .45)), 1.0), 2, line(P[:, 0] - .30 * (P[:, 1] - .10) * (np.abs(P[:, 0]) > .058) * np.sign(P[:, 0]) - .050 * (np.abs(P[:, 0]) > .058) * np.sign(P[:, 0]), .013), 1.1), piece='tail', texel=.75, tris=330)
    p.anchor(hat=((0, -.005, .925), (0, 0, 0), .74), horn=((.095, -.005, .850), (0, 34, 0), .80), brow=((0, -.005, .715), (-4, 0, 0), (.82, .84, .95)), neck=((0, .0, .375), (0, 0, 0), (1.52, 1.20, 1.2)), back=((0, .180, .52), (0, 0, 0), .85), wing=((.10, .14, .54), (0, 0, 0), 1.0), tail=((0, .15, .42), (0, 0, 0), .8),
        body=((0, .0, .500), (0, 0, 0), 1.0), globe=((0, 0, .60), (0, 0, 0), 1.0), cans=((0, 0, .60), (0, 0, 0), 1.0), eyes=((0, -.2, .56), (0, 0, 0), 1.0))

# =================================================================== LONGTAIL: half otter, half squirrel. Stands up straight, paws together, a tail bigger than itself
if want('longtail'):
    p = Pet('longtail', dict(body=(0, .04, .14), head=(0, .0, .520), earL=(.140, .015, .800), tail1=(0, .15, .13), tail2=(.10, .46, .36), limbL=(.115, .02, .10)), walk='scurry',
        face=dict(eye=(.110, .700, .074), mouth=(.594, .052), cheek=(.178, .622, .040)), mat=dict(gloss=.14, blushAmt=.5))
    p.blob(loft('trunk', [(0, .045, .100, .150, .150, 2.2), (0, .045, .180, .178, .172, 2.2), (0, .030, .300, .142, .134, 2.1), (0, .010, .420, .118, .110, 2.1), (0, -.005, .535, .108, .102, 2)], seg=22, sub=3, cap=(.6, .5)), 'body')
    p.pair(lambda: ball('hip', (.135, .015, .145), (.092, .125, .125), 2.1), 'limbL'); p.pair(lambda: loft('foot', [(.135, .02, .045, .060, .042, 2.3), (.150, -.10, .044, .070, .044, 2.4), (.160, -.205, .044, .074, .044, 2.3)], seg=12, sub=2, cap=(.8, .9), ref=(0, 0, 1)), 'limbL')
    p.blob(ball('skull', (0, -.030, .690), (.208, .190, .158), 2.2, seg=24, rings=12), 'head'); p.pair(lambda: ball('chk', (.105, -.095, .625), (.112, .110, .085), 2.1), 'head'); p.pair(lambda: ball('muz', (.036, -.205, .620), (.058, .062, .046), 2.1), 'head'); p.blob(ball('brg', (0, -.165, .655), (.062, .090, .052), 2), 'head')
    ARM = [(.105, -.005, .475), (.172, -.045, .400), (.128, -.135, .352), (.055, -.178, .368)]
    p.pair(lambda: tube('arm', ARM, (.050, .048, .045, .046), seg=10, sub=3, cap=(.6, 1)), 'body')
    def fur(P, N):
        x, y, z = P.T; ax = np.abs(x); c = coat(zone(P, 1), P, .02, .85, .08); d, g = along(np.stack([ax, y, z], 1), ARM)
        c = to(c, 2, inside(oval(x, z - .30, .100 + .012 * np.sin(z * 60), .235), .04) * (y < -.02) * (d > .058) * (z < .56) * (z > .03), 1.03)                       # long bib
        c = to(c, 2, inside(oval(ax - .058, z - .612, .098, .062), .04) * (y < -.10), 1.04); c = to(c, 2, inside(oval(ax - .108, z - .796, .044, .026), .08) * (y < -.05), 1.04)     # muzzle, brows
        mk = inside(oval(ax - .118, z - .700, .098, .078) + .04 * np.sin(np.arctan2(z - .70, ax - .118) * 4), .03) * (y < -.05); c = to(c, 3, mk * (1 - inside(oval(ax - .058, z - .612, .098, .062), .04)), .92)       # bandit mask
        c = to(c, 3, (d < .062) * ss(.80, .83, g + .012 * np.sin(z * 90)), .95); c = to(c, 3, (y < -.185) * (z < .10) * 1., .95)                                   # gloves and toes
        toe = (np.minimum(np.abs(ax - .138), np.abs(ax - .180)) < .0055) * (y < -.21) * (z > .030); c = val(c, .55, toe); c = val(c, .55, (np.minimum(np.abs(z - .356), np.abs(z - .380)) < .0035) * (d < .05) * (y < -.205) * (ax < .09))
        for fx, fz in ((.055, .612), (.075, .600), (.062, .588)): c = val(c, .60, inside(oval(ax - fx, z - fz, .0055, .0055), .2) * (y < -.2))
        return c
    p.skin(fur, tris=1450, soft=.04, voxel=.0115, smooth_it=5, texel=1.05)
    p.add(ball('nose', (0, -.268, .648), (.032, .022, .022), 2.4, seg=9, rings=5), 'head', lambda P, N: val(zone(P, 3, .40), 3.0, inside(oval(P[:, 0] + .010, P[:, 2] - .658, .012, .006), .2)), texel=1.3)
    p.add(join('whisk', [tube('w%d' % i, [(.088, -.205, .618 - i * .014), (.165, -.215, .626 - i * .032), (.232, -.190, .628 - i * .048)], (.0045, .004, .0025), seg=4, sub=2, cap=(0, 0), capn=1) for i in range(2)]), 'head', lambda P, N: zone(P, 2, 1.0), mirror=True, texel=.5)
    p.add(leaf('ear', [(.120, .010, .775), (.165, .005, .840), (.200, .0, .905)], [.056, .076, .060], [.034, .030, .024], seg=12, sub=3, face=(-.15, -1, .15)), 'earL', lambda P, N: to(coat(zone(P, 1), P, .7, .95), 3, inside(oval((P[:, 0] - .176) + .0, P[:, 2] - .862, .044, .054), .06) * (N[:, 1] < -.2), 1.0), piece='ears', mirror=True, tris=110)
    TL = [(0, .13, .125), (.02, .27, .095), (.06, .42, .150), (.12, .50, .310), (.165, .475, .500), (.180, .420, .690), (.215, .395, .870), (.285, .420, 1.005), (.370, .455, 1.030), (.420, .470, .960)]
    TR = (.075, .098, .128, .158, .172, .170, .156, .122, .082, .034)
    fl = [loft('tl', [(*q, r, r * .92, 2) for q, r in zip(TL, TR)], seg=16, sub=3, cap=(.5, .95), ref=(1, 0, 0))]
    for i, (k, a, s) in enumerate(((3, 1.2, 1), (3, 3.6, .9), (4, .2, 1), (4, 2.4, 1), (5, 4.4, 1), (5, 1.4, .9), (6, 3.0, 1), (6, 5.3, .85), (7, 2.2, .8))):
        c0 = V(TL[k]); t = V(TL[k + 1]) - V(TL[k - 1]); t /= np.linalg.norm(t); u = np.cross(t, (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(t, u); o = u * math.cos(a) + w * math.sin(a); r = TR[k]
        fl.append(leaf('h%d' % i, [c0 + o * r * .55, c0 + o * r * .98 + t * .055, c0 + o * r * 1.20 + t * .145], [.075 * s, .058 * s, .010], [.055 * s, .042 * s, .010], seg=8, sub=2, face=tuple(o)))
    def brush(P, N):
        d, g = along(P, TL); a = np.arctan2(P[:, 0] - .15, P[:, 1] - .45); q = g + zig(a / 6.283, .016, 7); c = coat(zone(P, 1), P, .1, 1.0, .08)
        for m in (.34, .52, .70): c = to(c, 3, (np.abs(q - m) < .040), .97)
        return to(c, 2, ss(.0, .006, q - .84), 1.04)
    p.add(fuse('tail', fl, voxel=.0135, smooth_it=4, tris=520), two('tail1', 'tail2', lambda P: along(P, TL)[1], .22, .45), brush, piece='tail', texel=.85)
    p.anchor(hat=((0, -.035, .835), (3, 0, 0), .82), horn=((.090, -.05, .825), (6, 12, 0), .72), brow=((0, -.045, .775), (-6, 0, 0), (.80, .80, .85)), neck=((0, -.003, .515), (8, 0, 0), (.84, .84, .85)), back=((0, .145, .360), (-8, 0, 0), .78), wing=((.07, .125, .42), (0, 0, 0), .88), tail=((0, .15, .12), (0, 0, 0), .8),
        body=((0, .03, .260), (0, 0, 0), 1.0), globe=((0, -.05, .69), (0, 0, 0), 1.0), cans=((0, -.03, .69), (0, 0, 0), 1.0), eyes=((0, -.2, .70), (0, 0, 0), 1.0))

# =================================================================== ADD-ONS. Zones 1-3 take the three PART colours (kit.PART_COLORS has good ones for each)
if want('parts'):
    # ---- bubble: socket 'globe' = middle of the head. Zone 2 on this part is GLASS: src/pets-c.js makes it see-through
    a = Addon('bubble', 'globe'); TH = math.radians(140)
    a.add(loft('glass', [(0, 0, .400 * math.cos(q), max(.001, .400 * math.sin(q)), max(.001, .400 * math.sin(q)), 2) for q in np.linspace(TH, .16, 10)], seg=22, sub=1, cap=(0, .12), capn=1), None, lambda P, N: (lambda az, z: val(val(zone(P, 2, .86), 2.0, (np.abs(oval(az + .62, z - .14, .30, .125) - 1.) < .16) * (az < -.55) * (z > .08)), 2.0, inside(oval(az - .62, z + .13, .11, .055), .12)))(np.arctan2(P[:, 0], -P[:, 1]), P[:, 2]), ao=0, lit=.2, texel=.75, hisub=1)
    a.add(loft('collar', [(0, 0, -.372, .262, .262, 2), (0, 0, -.360, .290, .290, 2), (0, 0, -.318, .296, .296, 2), (0, 0, -.300, .282, .282, 2), (0, 0, -.296, .258, .258, 2)], seg=24, sub=1, cap=(0, 0), capn=1), None, lambda P, N: val(to(zone(P, 1, 1.0), 3, (np.abs(P[:, 2] + .338) < .011) * 1., 1.0), 1.0), texel=.75)
    a.add(join('valve', [loft('v', [(.284, 0, -.338, .036, .036, 2), (.318, 0, -.338, .036, .036, 2), (.322, 0, -.338, .022, .022, 2), (.340, 0, -.338, .020, .020, 2)], seg=10, sub=1, cap=(0, .3), capn=1, ref=(0, 0, 1)), loft('v2', [(-.284, 0, -.338, .036, .036, 2), (-.318, 0, -.338, .036, .036, 2), (-.322, 0, -.338, .022, .022, 2), (-.340, 0, -.338, .020, .020, 2)], seg=10, sub=1, cap=(0, .3), capn=1, ref=(0, 0, 1)), ball('dot', (0, -.298, -.338), (.030, .016, .022), 2.6, seg=10, rings=4)]), None, lambda P, N: zone(P, 3, 1.05), texel=.7)
    # ---- antenna: two springs on rubber cups, glowing balls that lean apart
    a = Addon('antenna', 'hat')
    def spring(s, L, lean):
        K = []; B0 = V((s * .062, 0, .016))
        for t in np.linspace(0, 1, 27): q = t * 2 * math.pi * 3.2; ax_ = B0 + V((s * (lean * t + .05 * t * t), -.012 * t, L * t)); r = .025 * (1 - .25 * t); K.append((*(ax_ + V((r * math.cos(q), r * math.sin(q), 0))), .0085, .0085, 2))
        return loft('spr', K, seg=5, sub=1, cap=(0, 0), capn=1, ref=(.3, .2, 1)), B0 + V((s * (lean + .05), -.012, L))
    S1, E1 = spring(1, .205, .060); S2, E2 = spring(-1, .165, .080)
    a.add(join('springs', [S1, S2]), None, lambda P, N: zone(P, 1, 1.0), texel=.6, ao=.6)
    a.add(join('balls', [ball('b1', tuple(E1 + V((0, 0, .030))), (.056, .056, .056), 2, seg=14, rings=9), ball('b2', tuple(E2 + V((0, 0, .026))), (.050, .050, .050), 2, seg=14, rings=9)]), None, lambda P, N: val(zone(P, 2, 1.18), 1.22, ss(.24, .30, P[:, 2]) * (N[:, 0] < .3)), ao=.2, lit=.4, texel=.9)
    a.add(join('cups', [loft('c%d' % i, [(s * .062, 0, -.030, .054, .054, 2), (s * .062, 0, -.004, .050, .050, 2), (s * .062, 0, .014, .036, .036, 2)], seg=11, sub=1, cap=(0, .4), capn=1) for i, s in enumerate((1, -1))]), None, lambda P, N: val(zone(P, 3, 1.0), .7, line(P[:, 2] + .004, .004)), texel=.7)
    # ---- panelwing: two solar panels a side on a folding arm
    a = Addon('panelwing', 'wing', 'wing', pair=True); F = lambda P: V(P) @ V(rot(0, -16, 14)).T            # local x runs outwards
    def pane(nm, x0, x1, z0, z1, th): return slab(nm, [(x0, z0), (x1, z0 + .012 * (x1 > .4)), (x1, z1 - .012 * (x1 > .4)), (x0, z1)], th, .010, 1)
    PN = [(.100, .345), (.375, .600)]; O_ = V(rot(0, -16, 14))
    def sol(P, N):
        q = P @ O_; x, y, z = q.T; c = zone(P, 1, 1.0)
        for x0, x1 in PN:
            u, w = (x - x0 - .016) / (x1 - x0 - .032), (z + .124) / .248; i = (u > 0) * (u < 1) * (w > 0) * (w < 1) * (np.abs(y) > .008); c = to(c, 2, i, 1.0)
            cu, cw = (u * 2) % 1 - .5, (w * 3) % 1 - .5; g = np.maximum(np.abs(cu) * (x1 - x0 - .032) / 2, 0); c = val(c, 1.16, i * ss(.1, -.5, cw + cu * .6)); c = val(c, .72, i * ss(.0, .5, cw + cu * .4))
            c = to(c, 1, i * ((.5 - np.abs(cu) < .042) | (.5 - np.abs(cw) < .055)), .95); c = val(c, 1.75, i * (np.abs(((u * .9 + w * .62) % 1.52) - .98) < .035)); c = val(c, 1.45, i * (np.abs(((u * .9 + w * .62) % 1.52) - .88) < .014))
        return c
    pn = join('panes', [pane('p%d' % i, x0, x1, -.140, .140, .026) for i, (x0, x1) in enumerate(PN)]); bend(pn, lambda P: P @ O_.T); a.add(pn, None, sol, uv='smart', texel=1.25, ao=.5, lit=.6)
    st = join('strut', [tube('t', [(-.02, 0, 0), (.112, 0, 0)], (.024, .020), seg=8, sub=1, cap=(.3, 0), capn=1, ref=(0, 1, 0)), tube('t2', [(.336, 0, .066), (.386, 0, .066)], (.014, .014), seg=6, sub=1, cap=(0, 0), capn=1), tube('t3', [(.336, 0, -.066), (.386, 0, -.066)], (.014, .014), seg=6, sub=1, cap=(0, 0), capn=1), ball('hb', (.036, 0, 0), (.044, .040, .044), 2, seg=10, rings=6)]); bend(st, lambda P: P @ O_.T); a.add(st, None, lambda P, N: to(zone(P, 3, 1.0), 1, (np.linalg.norm(P - V((.036, .009, .010)), axis=1) > .052) * (P[:, 0] < .30), .85), texel=.7, ao=.6)
    # ---- satring: tilted planet ring, one gap, one tiny moon and a few pebbles riding along. Socket 'body' = middle of the body, sized to its width
    a = Addon('satring', 'body', 'body'); TILT = rot(-9, -13, 0)
    rg_ = lambda nm, R, r, sq_: move(ring(nm, (R, R), r, seg=34, rs=6, n=3.2, squash=sq_), (0, 0, 0), TILT)
    def band(P, N): q = P @ V(TILT); r = np.hypot(q[:, 0], q[:, 1]); c = zone(P, 1, 1.0); c = to(c, 2, ((r > .488) & (r < .505)) | (r > .615), 1.05); c = val(c, .80, line(r - .465, .005) + line(r - .522, .004)); c = val(c, 1.18, line(r - .452, .007) + line(r - .600, .006)); an = np.arctan2(q[:, 0], q[:, 1]); return val(c, .93, (np.sin(an * 13 + r * 60) > .3) * .8)
    a.add(join('rings', [rg_('r1', .478, .046, .24), rg_('r2', .598, .047, .22)]), None, band, texel=.8, ao=.3, lit=.6)
    T_ = V(TILT); on = lambda deg, R, h=0: tuple(T_ @ V((R * math.sin(math.radians(deg)), -R * math.cos(math.radians(deg)), h)))
    a.add(join('moon', [ball('m', on(38, .565, .012), (.066, .066, .066), 2, seg=14, rings=9), ball('m2', on(196, .600, .010), (.040, .040, .036), 2, seg=9, rings=6), ball('m3', on(-52, .600, .008), (.030, .030, .028), 2, seg=8, rings=5), ball('m4', on(-64, .500, .010), (.020, .020, .020), 2, seg=7, rings=4)]), None, lambda P, N: val(coat(zone(P, 3, 1.05), P, -.2, .2, .0), .72, chips(P, 3, 14, (.010, .020))), texel=.9, ao=.3)
    # ---- crystals: a crest of cut gems down the back
    a = Addon('crystals', 'back', 'body'); G = []
    for x, z, el, r, h, tw, side in ((0, .158, 62, .044, .175, .2, 0), (.012, .082, 38, .058, .270, .5, 0), (-.008, -.012, 12, .064, .300, .1, 0), (.006, -.100, -14, .052, .220, .7, 0), (0, -.172, -34, .038, .140, .3, 0), (.074, .050, 34, .034, .150, .4, 1), (-.076, .034, 26, .036, .160, .9, -1), (.078, -.052, 4, .036, .150, .2, 1), (-.074, -.075, -6, .032, .130, .6, -1)):
        e = math.radians(el); G.append(gem((x, -.03, z), (side * .55, math.cos(e), math.sin(e)), r, h, 6, tw, .60))
    def gems(P, N): q = N @ V((-.25, -.05, .95)); k = np.floor((np.arctan2(N[:, 0], N[:, 2]) / 6.283 * 6 + 60) % 2); c = zone(P, 1, 1.0); c = val(c, .62, ss(.25, -.7, q)); c = to(c, 2, ss(.35, .75, q) * .85, 1.12); c = val(c, 1.12, k * .6); return val(c, .72, ss(.05, -.01, P[:, 1]))
    fc = facet('gems', [f for g_ in G for f in g_]); a.add(fc, None, gems, ao=.35, lit=.5, texel=.9)
    a.add(fuse('matrix', [ball('q%d' % i, (0, -.010, z), (rx, .040, rz), 2.2, seg=10, rings=6) for i, (z, rx, rz) in enumerate(((.105, .062, .070), (.0, .086, .085), (-.110, .066, .078)))], voxel=.014, smooth_it=3, tris=80), None, lambda P, N: zone(P, 3, .95), texel=.6)
    # ---- headphones: socket 'cans' = middle of the head; half a head is .30 wide and .26 high here
    a = Addon('headphones', 'cans'); arc = lambda R, h, k0, k1, n: [(R * math.sin(q), 0, h * math.cos(q)) for q in np.linspace(k0, k1, n)]
    a.add(loft('hoop', [(*q, w, .020, 3) for q, w in zip(arc(.338, .318, -1.52, 1.52, 9), (.030, .036, .042, .048, .050, .048, .042, .036, .030))], seg=8, sub=2, cap=(0, 0), capn=1, ref=(0, 0, 1)), None, lambda P, N: val(to(zone(P, 1, 1.0), 2, (np.abs(P[:, 1]) < .013) * (np.hypot(P[:, 0] / .338, P[:, 2] / .318) > 1.02), 1.0), 1.0), texel=.75)
    a.add(loft('pad', [(-.150, 0, .262, .046, .020, 2.4), (0, 0, .300, .054, .024, 2.4), (.150, 0, .262, .046, .020, 2.4)], seg=8, sub=2, cap=(.5, .5), capn=1, ref=(0, 0, 1)), None, lambda P, N: val(zone(P, 3, 1.0), .7, (np.abs((P[:, 0] * 22) % 1 - .5) > .38) * 1.), texel=.6)
    CUP = [(.286, .098), (.322, .110), (.330, .084), (.336, .084), (.340, .112), (.384, .116), (.400, .098), (.402, .072), (.392, .066)]
    def cupp(P, N): r = np.hypot(P[:, 1], P[:, 2] + .015); x = P[:, 0]; c = to(zone(P, 1, 1.0), 3, 1 - ss(.328, .332, x), 1.0); f = x > .385; c = to(c, 2, f * (r < .072), 1.10); th = np.arctan2(P[:, 1], P[:, 2] + .015); c = to(c, 1, f * (r < .034), 1.0); c = to(c, 1, f * (np.abs(r - .053) < .005), .9); return val(c, 1.35, f * line(r - .088, .005) * (np.sin(th - .6) > .5))
    a.add(loft('cup', [(x, 0, -.015, r, r, 2) for x, r in CUP], seg=16, sub=1, cap=(0, .12), capn=1, ref=(0, 0, 1)), None, cupp, mirror=True, texel=1.0)
    # ---- cap: captain's cap, tipped a little
    a = Addon('cap', 'hat'); CT = rot(-7, -6, 0)
    top = loft('crown', [(0, 0, .040, .158, .152, 2), (0, .004, .080, .172, .168, 2.1), (0, .008, .120, .222, .212, 2.1), (0, .010, .142, .230, .220, 2.1), (0, .010, .160, .210, .200, 2.1)], seg=22, sub=1, cap=(0, .16), capn=2); bend(top, lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], ss(.10, .16, P[:, 2]) * (.055 * ss(.05, -.22, P[:, 1]) - .020 * ss(.0, .2, P[:, 1]))], 1)); move(top, (0, 0, 0), CT)
    a.add(top, None, lambda P, N: val(val(coat(zone(P, 1, 1.02), P, .0, .2, .03), .80, (line((np.arctan2(P[:, 0], -P[:, 1]) * 8 / 6.283 + .5) % 1 - .5, .018)) * (N[:, 2] > .5) * (np.hypot(P[:, 0], P[:, 1]) > .03)), .72, ss(.0, -.6, N[:, 2])), texel=.8, ao=.8)
    bd = loft('band', [(0, 0, -.018, .160, .154, 2), (0, 0, .000, .165, .159, 2), (0, 0, .046, .165, .159, 2), (0, 0, .058, .160, .154, 2)], seg=22, sub=1, cap=(0, 0), capn=1); move(bd, (0, 0, 0), CT); a.add(bd, None, lambda P, N: to(zone(P, 2, 1.0), 3, (np.abs((P @ V(CT))[:, 2] - .020) < .0085) * (np.abs((np.arctan2(P[:, 0], -P[:, 1]) * 9) % 1 - .5) < .40) * (P[:, 1] < .02), 1.05), texel=.75)
    vz = leaf('visor', [(0, -.105, .022), (0, -.180, .010), (0, -.250, -.026)], [.140, .148, .110], [.012, .012, .010], seg=12, sub=2, side=(1, 0, 0)); bend(vz, lambda P: P - np.stack([0 * P[:, 0], -1.6 * P[:, 0] ** 2, 1.5 * P[:, 0] ** 2], 1)); move(vz, (0, 0, 0), CT); a.add(vz, None, lambda P, N: val(val(zone(P, 2, .72), 1.9, (np.abs(oval(P[:, 0] + .02, P[:, 1] + .13, .125, .085) - 1) < .09) * (P[:, 0] < -.01) * (N[:, 2] > .3)), 1.0), texel=.9)
    w_ = lambda s: leaf('wg', [(s * .018, -.168, .076), (s * .058, -.166, .090), (s * .092, -.156, .108)], [.020, .021, .005], [.010, .009, .005], seg=7, sub=2, face=(0, -1, 0)); bdg = [w_(1), w_(-1), move(star('sb', (0, 0, 0), .040, .026, .55, 5, .006), (0, -.172, .084))]; b_ = join('badge', bdg); bend(b_, lambda P: P + np.stack([0 * P[:, 0], 0 * P[:, 0], .018 + 0 * P[:, 0]], 1)); move(b_, (0, -.022, 0), CT); a.add(b_, None, lambda P, N: val(zone(P, 3, 1.05), .85, (np.abs(P[:, 0]) > .03) * (np.abs((np.abs(P[:, 0]) * 60 + P[:, 2] * 20) % 1 - .5) > .34)), texel=1.1, tris=210, uv='smart')
    # ---- hardhat: miner's helmet with ridges and a lamp
    a = Addon('hardhat', 'hat'); HT = rot(-5, 5, 0)
    sh = loft('shell', [(0, .002, -.040, .196, .206, 2.1), (0, .002, .010, .194, .204, 2.1), (0, .002, .070, .176, .186, 2.1), (0, .002, .125, .128, .138, 2.1), (0, .002, .152, .070, .078, 2)], seg=20, sub=2, cap=(0, .25), capn=1)
    def rid(P): x, y, z = P.T; k = (np.exp(-(x / .026) ** 2) * .024 + (np.exp(-((np.abs(x) - .088) / .020) ** 2)) * .012) * ss(-.01, .05, z); n_ = P / np.maximum(np.linalg.norm(P * V((1, 1, 1.2)), axis=1, keepdims=True), 1e-6); return P + n_ * k[:, None]
    m_ = sh.modifiers.new('s', 'SUBSURF'); m_.levels = m_.render_levels = 1; apply_mods(sh); bend(sh, rid); sh.name = 'shell_hi'; lo, hi = lowhi(sh, 330, name='shell'); move(lo, (0, 0, 0), HT); move(hi, (0, 0, 0), HT)
    a.add((lo, hi), None, lambda P, N: val(coat(zone(P, 1, 1.02), P, -.05, .2, .02), .70, 1 - ss(-.030, -.020, (P @ V(HT))[:, 2])), texel=.85)
    br = loft('brim', [(0, -.020, -.046, .222, .246, 2.1), (0, -.022, -.036, .232, .258, 2.1), (0, -.018, -.022, .222, .246, 2.1), (0, -.004, -.012, .190, .200, 2.1)], seg=22, sub=1, cap=(0, 0), capn=1); move(br, (0, 0, 0), HT); a.add(br, None, lambda P, N: val(zone(P, 1, 1.0), 1.0), texel=.7)
    lm = join('lamp', [loft('lb', [(0, -.165, .050, .046, .042, 2.6), (0, -.215, .050, .058, .054, 2.4), (0, -.246, .050, .062, .058, 2.2), (0, -.250, .050, .046, .043, 2), (0, -.240, .050, .042, .040, 2)], seg=14, sub=1, cap=(0, .3), capn=1, ref=(0, 0, 1)), loft('mt', [(0, -.150, .012, .040, .030, 3), (0, -.200, .012, .036, .020, 3)], seg=8, sub=1, cap=(0, .3), capn=1, ref=(0, 0, 1))]); move(lm, (0, 0, 0), HT)
    a.add(lm, None, lambda P, N: (lambda q: to(zone(P, 3, 1.0), 2, (np.hypot(q[:, 0], q[:, 2] - .050) < .0445) * (q[:, 1] < -.235), 1.45))(P @ V(HT)), texel=1.0)
    st = ring('strap', (.200, .210), .010, seg=20, rs=6, n=3, squash=2.0); move(st, (0, .002, .012), HT); a.add(st, None, lambda P, N: zone(P, 3, .95), texel=.6)
    # ---- shades: socket 'eyes' = between the eyes on the front of the face; lenses sit .142 out, like most eyes
    a = Addon('shades', 'eyes')
    def rim(k, y): return [(q[0] * k + .142, y, q[1] * k) for q in [(-.104, .050), (-.060, .070), (.030, .078), (.112, .078), (.120, .030), (.096, -.046), (.046, -.084), (-.020, -.086), (-.074, -.056), (-.100, .004)]]
    def lens(name, d0, d1, k, bev): o = slab(name, [(x, z) for x, _, z in rim(k, 0)][::-1], d1, bev, 2 if bev > .01 else 1); return move(o, (0, d0, 0))
    curve = lambda P: P + np.stack([0 * P[:, 0], .9 * np.maximum(0, np.abs(P[:, 0]) - .06) ** 2, 0 * P[:, 0]], 1)
    def scaled(o, k): return bend(o, lambda P: np.stack([(P[:, 0] - .142) * k + .142, P[:, 1], P[:, 2] * k], 1))
    fr = lens('frame', -.020, .042, 1.0, .013); a.add(bend(fr, curve), None, lambda P, N: val(zone(P, 1, 1.0), 1.35, line(P[:, 2] - .070, .004) * (P[:, 1] < -.02) * (P[:, 0] > .09) * (P[:, 0] < .22)), mirror=True, texel=1.0, uv='smart', ao=.7)
    ln = lens('lens', -.031, .030, .80, .006); a.add(bend(ln, curve), None, lambda P, N: (lambda u: val(val(val(zone(P, 2, 1.0), .50, ss(-.05, .07, P[:, 2])), 2.6, (np.abs(u - .010) < .0125) * 1.), 2.0, (np.abs(u + .022) < .005) * 1.))((P[:, 0] - .142) * .8 + P[:, 2] * .62), mirror=True, texel=1.15, uv='smart', ao=.4, lit=.5)
    a.add(loft('bridge', [(-.050, -.022, .034, .016, .014, 2.4), (0, -.034, .046, .016, .014, 2.4), (.050, -.022, .034, .016, .014, 2.4)], seg=8, sub=2, cap=(0, 0), capn=1, ref=(0, 0, 1)), None, lambda P, N: zone(P, 1, 1.0), texel=.7)
    a.add(loft('temple', [(.248, .005, .048, .013, .022, 3), (.300, .075, .050, .012, .019, 3), (.318, .200, .044, .010, .014, 3)], seg=6, sub=2, cap=(.3, .5), capn=1, ref=(0, 0, 1)), None, lambda P, N: to(zone(P, 1, 1.0), 3, (P[:, 1] > .028) * (P[:, 1] < .056), 1.1), mirror=True, texel=.6)

# =================================================================== CLIPS: one own walk per body (idle, happy, sleep and hop come with set A). Same axes as in petkit.py
co = lambda t, p=0: math.cos(2 * math.pi * (t + p)); up = lambda v: max(0., v)
def c_swim(t):    # slow S through the air, flukes beat behind
    return {'root': dict(l=(0, .055 + .045 * sn(t, .1), 0), r=(.05 * co(t), .05 * sn(t), .05 * sn(t, .2))), 'body': dict(r=(.07 * sn(t), .10 * sn(t, .05), 0), s=sq(.025 * sn(t * 2))), 'head': dict(r=(-.08 * sn(t, .06), -.13 * sn(t, .02), .03 * sn(t))), 'tail1': dict(r=(.30 * sn(t, -.12), .20 * sn(t, -.10), 0)), 'tail2': dict(r=(.48 * sn(t, -.26), .22 * sn(t, -.22), 0)), 'limbL': dict(r=(-.16 * co(t, -.05), 0, .10 + .34 * sn(t, .06))), 'limbR': dict(r=(-.16 * co(t, -.05), 0, -.10 - .34 * sn(t, .06)))}
def c_march(t):   # tin soldier: knees up, arms swing against the legs, the key keeps winding
    b = abs(sn(t)); return {'root': dict(l=(0, .030 * b, 0), r=(0, .05 * co(t), .045 * sn(t)), s=sq(.05 * (b - .5))), 'body': dict(r=(.02, -.10 * co(t), 0)), 'head': dict(r=(.05 * sn(t * 2, .1), .10 * co(t), -.10 * sn(t, -.03))), 'earL': dict(r=(-.62 * co(t), 0, .10 + .05 * b)), 'earR': dict(r=(.62 * co(t), 0, -.10 - .05 * b)), 'tail1': dict(r=(0, 0, 2 * math.pi * t)), 'tail2': {}, 'limbL': dict(r=(.42 * co(t), 0, 0), l=(0, .095 * up(sn(t)), .02 * -co(t))), 'limbR': dict(r=(-.42 * co(t), 0, 0), l=(0, .095 * up(-sn(t)), .02 * co(t)))}
def c_sneak(t):   # cartoon tiptoe: long high steps, hands up, a look over each shoulder
    return {'root': dict(l=(0, .035 * abs(sn(t, .02)), 0), r=(.10, 0, .05 * sn(t))), 'body': dict(r=(.10 + .05 * sn(t * 2), .10 * co(t), -.05 * sn(t)), s=sq(.05 * (abs(sn(t)) - .5))), 'head': dict(r=(-.17 + .05 * sn(t * 2, .1), -.42 * key(t, [(0, 0), (.14, 1), (.34, 1), (.5, 0), (.64, -1), (.84, -1), (1, 0)]), .08 * sn(t, .1)), l=(0, 0, .01)), 'earL': dict(r=(-.30 - .22 * co(t), .12 * sn(t), .12)), 'earR': dict(r=(-.30 + .22 * co(t), .12 * sn(t), -.12)), 'limbL': dict(r=(-.10 + .52 * co(t), 0, 0), l=(0, .13 * up(sn(t)) ** .8, .03 * -co(t))), 'limbR': dict(r=(-.10 - .52 * co(t), 0, 0), l=(0, .13 * up(-sn(t)) ** .8, .03 * co(t)))}
def c_boing(t):   # rubber-ball hops, tipping to one side, then to the other
    q = (t * 2) % 1; s = 1 if t < .5 else -1; y = key(q, [(0, 0), (.20, 0), (.55, .24), (.88, 0), (1, 0)]); k = key(q, [(0, -.14), (.12, -.24), (.32, .20), (.55, .02), (.82, .16), (.93, -.22), (1, -.14)]); w = s * math.sin(math.pi * min(1, max(0, (q - .15) / .75))); f = key(q, [(0, 0), (.2, -.1), (.42, .8), (.80, -.35), (.9, 0), (1, 0)])
    return {'root': dict(l=(0, y, 0), s=sq(k), r=(.04, .10 * w, .13 * w)), 'body': dict(r=(-.05 * w * s, 0, 0)), 'head': dict(r=(key(q, [(0, .05), (.3, -.12), (.6, .06), (.9, .12), (1, .05)]), 0, .07 * w), s=sq(.5 * key(q, [(0, 0), (.1, -.14), (.30, .16), (.50, -.06), (.70, .05), (.96, -.05), (1, 0)]))), 'earL': dict(r=(0, 0, .15 + 2.4 * y)), 'earR': dict(r=(0, 0, -.15 - 2.4 * y)), 'tail1': dict(r=(-1.6 * y, .2 * w, 0)), 'limbL': dict(r=(f, 0, .10 * y / .24)), 'limbR': dict(r=(f * .8, 0, -.10 * y / .24))}
def c_strut(t):   # rocks from boot to boot with its arms out, a proud half turn each way
    b = abs(sn(t)); return {'root': dict(l=(.035 * sn(t), .05 * b, 0), r=(0, .34 * sn(t, .06), -.17 * sn(t)), s=sq(.07 * (b - .5))), 'body': dict(r=(.03, 0, .06 * sn(t))), 'head': dict(r=(.05 * sn(t * 2), -.16 * sn(t, .05), .12 * sn(t, -.04))), 'earL': dict(r=(-.25 * co(t), 0, .10 + .36 * sn(t, -.05))), 'earR': dict(r=(.25 * co(t), 0, -.10 + .36 * sn(t, -.05))), 'tail1': dict(r=(.12 * sn(t * 2), .30 * sn(t, -.12), 0)), 'tail2': dict(r=(.14 * sn(t * 2, -.1), .34 * sn(t, -.25), 0)), 'limbL': dict(r=(.34 * co(t), 0, .0), l=(0, .085 * up(sn(t)), 0)), 'limbR': dict(r=(-.34 * co(t), 0, .0), l=(0, .085 * up(-sn(t)), 0))}
def c_scurry(t):  # quick little steps, nose first, the tail follows a beat later
    b = abs(sn(t)); return {'root': dict(l=(0, .050 * b, 0), r=(.16, .05 * sn(t), .05 * sn(t)), s=sq(.07 * (b - .5))), 'body': dict(r=(.13 + .05 * sn(t * 2, .1), .12 * sn(t), 0)), 'head': dict(r=(-.24 - .05 * sn(t * 2, .1), -.12 * sn(t), -.06 * sn(t))), 'earL': dict(r=(-.12, 0, .18 * sn(t * 2, .3))), 'earR': dict(r=(-.12, 0, -.18 * sn(t * 2, .3))), 'tail1': dict(r=(.10 * sn(t * 2, -.1) - .12, .24 * sn(t, -.1), .05 * sn(t))), 'tail2': dict(r=(.12 * sn(t * 2, -.3) - .10, .26 * sn(t, -.25), .10 * sn(t, -.2))), 'limbL': dict(r=(.46 * co(t), 0, 0), l=(0, .060 * up(sn(t)), 0)), 'limbR': dict(r=(-.46 * co(t), 0, 0), l=(0, .060 * up(-sn(t)), 0))}
petkit.CLIPS = [('idle', 72, c_idle), ('swim', 42, c_swim), ('march', 24, c_march), ('sneak', 40, c_sneak), ('boing', 36, c_boing), ('strut', 26, c_strut), ('scurry', 12, c_scurry)]      # idle: the same one as in set A, the game keeps whichever comes first

# =================================================================== BUILD
draft = '--draft' in sys.argv; SRCJS = os.path.join(GAME, 'src', 'pets-c.js'); OUT = os.path.join(GAME, 'art', 'build', 'pets_c'); os.makedirs(OUT, exist_ok=True); JS = os.path.join(OUT, 'pets-c.js') if draft else SRCJS
if '--anchors' in sys.argv: petkit.refresh_anchors(SRCJS); sys.exit()
if draft and os.path.exists(SRCJS): shutil.copy(SRCJS, JS)
build_all('pets_c', SIZE, SPP, js=JS, draft=draft)
