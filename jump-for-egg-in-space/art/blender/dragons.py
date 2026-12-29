"""dragons.py - the dragon that carries the eggs, its six sets of add-ons, the giant's mallet and storm cloud.

  $PY dragons.py 1024 64 --body     final body: writes art/build/dragons/, assets/dragons.glb + .webp, refreshes the tables in src/dragons.js
  $PY dragons.py 1024 64 --parts    final add-ons, horns, mallet and cloud: assets/dragons2.glb + .webp
  $PY dragons.py 512 4 --body --draft      a draft: everything stays in art/build/dragons/ (the tables in src/dragons.js are refreshed too)

One Blender metre = TEN game units (src/dragons.js scales it up). Faces -Y, left is +X. The dragon is built once, on the left side only:
the body is half a tube (mirrored, halves share texels), legs and wings are mirrored copies. Colours are ZONES as in petkit.py: the atlas stores
"how much of colour 1, 2, 3" times painted light, and src/dragons.js mixes in the six palettes.
Spikes, leaves, crystals, flames, gem plates, feathers and hair are single small models; src/dragons.js plants many copies of them along
the SPINE and WING tables that this script writes, so the file stays small and every dragon gets its own outline."""
import types, sys
import petkit as pk
from petkit import *

pk.swap = lambda b: b[:-1] + 'R' if b[-1] == 'L' else b[:-1] + 'L' if b[-1] == 'R' else b      # every bone that ends in L has a twin
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]; SIZE = int(ARGS[0]) if ARGS else 512; SPP = int(ARGS[1]) if len(ARGS) > 1 else 6
DRAFT = '--draft' in sys.argv; PARTS_ONLY = '--parts' in sys.argv; SET = 'dragons2' if PARTS_ONLY else 'dragons'
reset()
A3 = lambda *p: np.array(p, float)
def W(x, f, h): return (x, -f, h)                                 # (left, forward, up) -> Blender
GROUPS = []                                                       # [(node name, skinned?, [parts])]

# ------------------------------------------------------------------ the spine: centre line and thickness, nose end last
#        f      h      half width, up, down
SP = np.array([(-1.42, .250, .010, .011, .011), (-1.32, .115, .021, .023, .023), (-1.18, .005, .036, .039, .039), (-1.00, -.065, .058, .061, .062), (-.80, -.085, .086, .089, .092),
      (-.60, -.062, .120, .120, .126), (-.40, -.022, .152, .146, .164), (-.20, .006, .176, .164, .192), (.00, .004, .182, .162, .200), (.20, .006, .218, .186, .250), (.36, .036, .212, .188, .252),
      (.50, .106, .172, .162, .200), (.62, .206, .138, .134, .150), (.715, .322, .117, .115, .121), (.80, .424, .104, .103, .107), (.895, .486, .097, .097, .094), (1.00, .504, .090, .088, .082)])
CV = catmull(SP, 12); CF, CH, CA, CU, CD = CV.T; SEG = np.hypot(np.diff(CF), np.diff(CH)); S = np.r_[0, np.cumsum(SEG)]; TF, TH = np.gradient(CF, S), np.gradient(CH, S); q = np.hypot(TF, TH); TF /= q; TH /= q
RM = (CU + CD) / 2; TT = np.r_[0, np.cumsum(SEG / (.5 * (RM[1:] + RM[:-1]) * .5 + .5 * .10))]            # scale rows get tighter where the body is thin, but not all the way
s_of = lambda f: float(np.interp(f, CF, S))                       # f grows along the whole line, so it can stand for s
JOINT = [('tail5', -1.20), ('tail4', -1.00), ('tail3', -.80), ('tail2', -.60), ('tail1', -.40), ('hips', -.12), ('body', .12), ('neck1', .38), ('neck2', .60), ('neck3', .80), ('head', 1.02)]
MID = [('tail5', -1.34), ('tail4', -1.10), ('tail3', -.90), ('tail2', -.70), ('tail1', -.48), ('hips', -.22), ('body', .16), ('neck1', .50), ('neck2', .70), ('neck3', .89), ('head', 1.01)]
def spine_w(f):                                                   # every point leans on the two nearest bones: smooth bends
    x = np.array([m for _, m in MID]); out = {}
    for i, (n, m) in enumerate(MID):
        y = np.zeros(len(x)); y[i] = 1; out[n] = np.interp(f, x, y)
    return out
def pt(f): i = [np.interp(f, CF, k) for k in (CH,)]; return i[0]
_g = (np.linspace(-1.6, 1.3, 581), np.linspace(-.5, .8, 261)); _G = np.stack(np.meshgrid(*_g, indexing='ij'), -1).reshape(-1, 2); _I = np.concatenate([np.argmin((c[:, :1] - CF) ** 2 + (c[:, 1:] - CH) ** 2, 1) for c in np.array_split(_G, 60)]).reshape(581, 261)
def spine_uv(P):
    """texel -> (index along the spine (float), angle from the back 0..pi, arc T)"""
    f, h, x = -P[:, 1], P[:, 2], np.abs(P[:, 0]); i = _I[np.clip(np.round((f + 1.6) / .005).astype(int), 0, 580), np.clip(np.round((h + .5) / .005).astype(int), 0, 260)]; i = np.clip(i, 1, len(CF) - 2)
    d = (f - CF[i]) * TF[i] + (h - CH[i]) * TH[i]; ds = (S[i + 1] - S[i - 1]) / 2; k = i + d / ds; up = -(f - CF[i]) * TH[i] + (h - CH[i]) * TF[i]
    return k, np.arctan2(x / np.interp(k, np.arange(len(CA)), CA), up / np.where(up > 0, np.interp(k, np.arange(len(CU)), CU), np.interp(k, np.arange(len(CD)), CD))), np.interp(k, np.arange(len(TT)), TT)

# ------------------------------------------------------------------ scales
def hash2(a, b, s=0): x = np.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453; return x - np.floor(x)
def scales(a, b, L=1.95, seed=0):
    """Overlapping scales. a: around (1 = one scale wide), b: along, growing towards the free tips (1 = one row). Returns v (light), hash per scale, height."""
    done = np.zeros(len(a), bool); v = np.ones(len(a), np.float32); hsh = np.zeros(len(a), np.float32); gap = np.full(len(a), 9.)
    prof = lambda t: .5 * np.sqrt(np.clip(1 - np.clip((t - .28) / .72, 0, 1) ** 2.1, 0, 1))
    j0 = np.floor(b)
    for k in (1, 0):                                              # the scale that starts one row earlier lies on top
        j = j0 - k; aa = a + .5 * (np.mod(j, 2)); c = np.floor(aa); da = aa - c - .5; t = (b - j) / L; w = prof(t); g = np.abs(da) - w; new = ~done & ((g < 0) | (k == 0))
        e = np.clip(-g, 0, .5)                                    # distance from this scale's own edge
        hv = hash2(j, c, seed); vv = .72 + .42 * ss(.10, .95, t) + .13 * (hv - .5)
        vv += .20 * ss(.15, .035, e) * ss(.30, .6, t)             # light catches the free edge
        vv += .07 * np.clip(1 - np.abs(da) / .10, 0, 1) * ss(.9, .5, t)   # keel
        vv = np.where(k == 0, vv * (.50 + .50 * ss(.0, .15, gap)), vv)    # shadow under the scale above
        v[new] = vv[new]; hsh[new] = hv[new]; done |= new; gap = np.minimum(gap, np.maximum(g, 0) + np.where(t > 1, (t - 1) * L * .6, 0) * 0 + np.where(t > 1, 9, 0) * 0)
    return v, hsh
NS = 17.0                                                         # scales round the body
def scaly(c, v, k=1.0): c = c.copy(); c[:, 3] *= 1 + (v - 1) * k; return c

def body_paint(P, N):
    k, th, T = spine_uv(P); f = np.interp(k, np.arange(len(CF)), CF); a = th / math.pi * NS / 2; b = -T * NS / (2 * math.pi) * 1.45 + 400
    v, h = scales(a, b); c = zone(P, 1); c = scaly(c, v)
    back = ss(1.0, .25, th); c = val(c, .80, back)                # deeper colour along the back
    c = to(c, 2, .34 * ss(1.45, 2.1, th) * (.6 + .8 * h), None) if False else c
    # belly plates
    lim = 2.13 + .10 * np.sin(b * .8); pb = b * .62; pf = pb - np.floor(pb); edge = lim + .13 * (np.abs(pf - .5) * 2) ** 2; m = ss(edge - .035, edge + .035, th) * ss(-1.44, -1.30, f)
    pv = (.80 + .30 * ss(.0, .75, pf)) * (1 - .42 * ss(.10, .0, pf)) + .16 * ss(.80, .90, pf) * ss(1.0, .93, pf); q = np.tile(_z2, (len(P), 1)); q[:, 3] = pv * (1 - .10 * ss(2.6, 3.14, th))
    halo = ss(edge - .55, edge, th) * (1 - m); c = c * (1 - .42 * halo[:, None]) + np.c_[np.tile(_z2[:3], (len(P), 1)), c[:, 3] * 1.0] * (.42 * halo[:, None])
    c = val(c, .62, ss(edge - .10, edge - .01, th) * (1 - m)); return c * (1 - m[:, None]) + q * m[:, None]
_z2 = pk._z(2).astype(float)

def curve_proj(P, K):
    """nearest point on a limb: s (0..len), radius there, angle round it (0 = up), K rows (x, f, h, a, b)"""
    C = catmull(np.asarray(K, float), 8); X = np.stack([C[:, 0], -C[:, 1], C[:, 2]], 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; T = np.gradient(X, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; r = (C[:, 3] + C[:, 4]) / 2
    I = np.concatenate([np.argmin(((c[:, None] - X) ** 2).sum(-1), 1) for c in np.array_split(P, max(1, len(P) // 20000))]); d = P - X[I]; al = (d * T[I]).sum(1); d = d - al[:, None] * T[I]
    side = np.cross(T[I], A3(0, 0, 1)); side /= np.linalg.norm(side, axis=1)[:, None] + 1e-9; up = np.cross(side, T[I]); return s[I] + al, r[I], np.arctan2((d * side).sum(1), (d * up).sum(1)), s[-1]
def limb_paint(K, n=13, size=.036, fade=None, z=1, dark=1.0):
    def f(P, N):
        s, r, th, L = curve_proj(P, K); a = th / (2 * math.pi) * n; v, h = scales(a, s / size, seed=3); c = scaly(zone(P, z), v, .95); c = val(c, dark); c = to(c, 2, .22 * ss(-.2, -.9, N[:, 2])); return c
    return f
def horny(z=3, along=None, k=0): return lambda P, N: zone(P, z)

# ------------------------------------------------------------------ meshes
def half_tube(name, fs, seg, cuts=(), wide=lambda f: 1.0, close=False):
    """The left half of the body as clean quads, back to belly. Rings at forward positions fs. cuts: ring numbers where the texture strip is split."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); R = []; ii = [np.interp(f, CF, np.arange(len(CF))) for f in fs]; g = lambda a, i: float(np.interp(i, np.arange(len(a)), a))
    A = np.linspace(0, math.pi, seg + 1)
    for i in ii:
        f, h, a, u, d, tf, th = [g(k, i) for k in (CF, CH, CA, CU, CD, TF, TH)]; L = math.hypot(tf, th); tf /= L; th /= L; row = []
        for q in A: n = 2.25; cx = math.sin(q); cy = math.cos(q); x = abs(cx) ** (2 / n) * a if cx > 1e-6 else 0; y = math.copysign(abs(cy) ** (2 / n), cy) * (u if cy > 0 else d); row.append((x, -(f - y * th), h + y * tf))
        R.append(np.array(row))
    vs = [[bm.verts.new(p) for p in r] for r in R]; along = np.r_[0, np.cumsum([np.linalg.norm(R[i + 1] - R[i], axis=1).mean() for i in range(len(R) - 1)])]; sect = 0
    for i in range(len(R) - 1):
        if i in cuts: sect += 1
        for j in range(seg):
            F = bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j])); F.smooth = True
            for l, (q, w) in zip(F.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                e = np.linalg.norm(np.diff(R[q], axis=0), axis=1); arc = np.r_[0, np.cumsum(e)]; l[uv].uv = ((arc[w] - arc[-1] / 2) * wide(fs[q]) + sect * 3.0, along[q] * wide(fs[min(q, len(fs) - 1)] if q not in cuts else fs[q]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name)
    if sum(p.normal.x * p.area for p in me.polygons) < 0: me.flip_normals()
    smooth(o); return o
def limb(name, K, seg=10, sub=2, cap=(.6, .9), n=2.2, ref=(0, 0, 1)): return loft(name, [(*W(x, f, h), a, b, n) for x, f, h, a, b in K], seg=seg, sub=sub, cap=cap, capn=2, ref=ref)
def cone(name, pts, r, seg=5, sub=1, ref=(0, 0, 1), flat=1.0, rad=None):
    """Lean tapering tube along (x, f, h) points: open at the root, one point at the tip. flat < 1 makes it a blade (thin along ref)."""
    K = catmull(np.asarray(pts, float), sub); r = np.interp(np.linspace(0, 1, len(K)), np.linspace(0, 1, len(r)), r); X = np.stack([K[:, 0], -K[:, 1], K[:, 2]], 1); T = np.gradient(X, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); R = []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
    for i in range(len(X) - 1):
        d = np.array(ref, float); d = d - T[i] * (d @ T[i]); d /= np.linalg.norm(d); w = np.cross(d, T[i]); R.append([bm.verts.new(X[i] + r[i] * (math.cos(a) * w + math.sin(a) * flat * d)) for a in np.arange(seg) * 2 * math.pi / seg - math.pi / 2])
    tip = bm.verts.new(X[-1])
    def face(v, u):
        F = bm.faces.new(v); F.smooth = True
        for l, q in zip(F.loops, u): l[uv].uv = q
    for i in range(len(R) - 1):
        c = 2 * math.pi * r[i]; c1 = 2 * math.pi * r[i + 1]
        for j in range(seg): k = (j + 1) % seg; u = lambda j, c: (j / seg - .5) * c; face([R[i][j], R[i][k], R[i + 1][k], R[i + 1][j]], [(u(j, c), L[i]), (u(j + 1, c), L[i]), (u(j + 1, c1), L[i + 1]), (u(j, c1), L[i + 1])])
    c = 2 * math.pi * r[len(R) - 1]
    for j in range(seg): face([R[-1][j], R[-1][(j + 1) % seg], tip], [((j / seg - .5) * c, L[-2]), (((j + 1) / seg - .5) * c, L[-2]), (0, L[-1])])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)
def part(g, lo, bone, paint, hi=None, mirror=False, half_=False, uv='keep', piece=None, **k):
    if isinstance(lo, tuple): lo, hi = lo; uv = 'smart'
    p = Part(lo, bone, paint, hi=hi, mirror=mirror, uv=uv, **k); p.pet = types.SimpleNamespace(skin_part=p if half_ else None); p.shared = hi is not None and hi in SHARED
    if uv == 'smart': unwrap(p.lo, 74)
    g.append(p); return p
SHARED = []
def group(name, skinned=False): g = []; GROUPS.append((name, skinned, g)); return g
def hat(xs, names):                                               # limb weights: fn(position along limb)
    def w(t):
        o = {}
        for i, n in enumerate(names): y = np.zeros(len(xs)); y[i] = 1; o[n] = o.get(n, 0) + np.interp(t, xs, y)
        return o
    return w
def limb_w(K, xs, names):
    h = hat(xs, names); return lambda P: h(curve_proj(P, K)[0] / curve_proj(P[:1], K)[3])

# ------------------------------------------------------------------ limbs
ARM = [(.100, .285, .060, .108, .140), (.180, .262, -.030, .128, .152), (.236, .180, -.146, .106, .126), (.252, .090, -.250, .076, .090), (.250, .122, -.318, .086, .092), (.232, .200, -.418, .062, .064), (.220, .240, -.484, .047, .048), (.214, .260, -.538, .058, .050)]
LEG = [(.090, -.200, .025, .125, .175), (.158, -.206, -.045, .134, .188), (.202, -.176, -.170, .110, .142), (.220, -.166, -.262, .082, .100), (.218, -.222, -.326, .074, .080), (.208, -.320, -.350, .064, .066), (.200, -.420, -.348, .050, .053), (.194, -.500, -.345, .040, .044), (.190, -.565, -.360, .046, .041), (.190, -.614, -.378, .054, .040)]
PALM, FOOT = A3(.214, .266, -.556), A3(.190, -.620, -.380)
DIH = math.radians(14); SH = A3(.095, .200, .150)
def wp(u, v, l=0): return A3(SH[0] + u * math.cos(DIH) - l * math.sin(DIH), SH[1] + v, SH[2] + u * math.sin(DIH) + l * math.cos(DIH))    # wing plan (out, forward, lift) -> (x, f, h)
E_, W_ = A3(.30, -.10, .015), A3(.66, .10, .030)
FINGERS = [[W_, (.95, .125, .060), (1.20, .030, .055), (1.38, -.165, .010)], [W_, (.90, -.050, .065), (1.08, -.270, .060), (1.16, -.530, .005)], [W_, (.78, -.150, .062), (.85, -.415, .055), (.83, -.700, .000)], [W_, (.655, -.150, .055), (.600, -.420, .048), (.500, -.690, .000)]]
def poly(K, t):                                                   # smooth curve through K at 0..1
    C = catmull(np.asarray(K, float), 10); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return np.stack([np.interp(np.asarray(t) * s[-1], s, C[:, i]) for i in range(3)], -1)
WARM = [(*wp(-.060, .0, -.03), .075, .090), (*wp(.05, -.010, .0), .076, .082), (*wp(.18, -.060, .010), .056, .060), (*wp(*E_), .044, .048), (*wp(.42, -.030, .022), .049, .048), (*wp(.55, .042, .028), .036, .036), (*wp(*W_), .034, .037)]

def toes(palm, kind):
    """4 toes with talons. kind 'hand': an eagle's grip round an egg hanging under the palm. 'foot': trailing in flight, half curled. -> [(name, toe path, talon path, bend axis)]"""
    out = []
    for nm, ang in (('a', 0), ('b', 52), ('c', -52), ('t', 180)):
        r = math.radians(ang); fx, ff = math.sin(r), math.cos(r); ax = A3(math.cos(r), -math.sin(r), 0)
        if kind == 'hand': path = [(.000, .006), (.052, .026), (.104, .004), (.134, -.052), (.140, -.092)]; cl = [(.141, -.080), (.146, -.140), (.128, -.200), (.088, -.244)]; big = 1.06
        else: path = [(.000, .004), (.050, .022), (.100, .006), (.134, -.036), (.142, -.066)]; cl = [(.140, -.056), (.156, -.108), (.150, -.160), (.124, -.200)]; big = 1.0 if nm != 't' else .82
        def turn(v):
            if kind == 'hand': return v
            a = math.radians(112); return A3(v[0], v[1] * math.cos(a) + v[2] * math.sin(a), -v[1] * math.sin(a) + v[2] * math.cos(a))
        at = lambda rr, hh: palm + turn(A3(fx * rr, ff * rr, hh)) * big
        out.append((nm, [at(*q) for q in path], [at(*q) for q in cl], turn(ax)))
    return out

# ================================================================== BODY
if not PARTS_ONLY:
    print('body...', flush=True)
    G = group('dragon', True)
    # one melted "sculpt" of trunk + shoulders + haunches: gives the soft light and the smooth normals across all joints
    def full(o): b = flipx(copy(o)); return [o, b]
    trunk = [loft('tr', [(0, -f, h + (u - d) / 2, a, (u + d) / 2, 2.25) for f, h, a, u, d in CV[::6]], seg=28, sub=1, cap=(.5, .5), ref=(0, 0, 1))]
    trunk += full(limb('ar', ARM, 16, 4)) + full(limb('lg', LEG, 16, 4)) + full(limb('wa', WARM, 14, 4))
    trunk += full(ball('sb', W(.120, .215, .105), (.085, .135, .095))) + full(ball('pec', W(.080, .340, -.065), (.108, .145, .140))) + full(ball('hp', W(.095, -.215, .045), (.088, .150, .108)))
    hi = join('sculpt_hi', trunk); m = hi.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0085; m.use_smooth_shade = True; m = hi.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 7; apply_mods(hi); half(hi); SHARED.append(hi)
    fs = np.r_[np.linspace(-1.42, -1.0, 9), np.linspace(-.95, -.35, 12), np.linspace(-.28, .36, 11), np.linspace(.42, .80, 10), np.linspace(.84, 1.00, 4)]
    body = half_tube('body', fs, 9, cuts=(9, 21, 32), wide=lambda f: 1.0 + .35 * float(ss(.45, .65, np.array(f))) + .5 * float(ss(-.8, -1.2, np.array(f))))
    part(G, body, lambda P: spine_w(-P[:, 1]), body_paint, hi=hi, mirror=True, half_=True, lit=.8)
    part(G, limb('arm', ARM, 11, 2), limb_w(ARM, [.0, .16, .36, .55, .78, .93, 1], ['body', 'armL', 'armL', 'foreL', 'foreL', 'handL', 'handL']), limb_paint(ARM), hi=hi, mirror=True, lit=.6, ao=.7)
    part(G, limb('leg', LEG, 11, 2), limb_w(LEG, [.0, .14, .33, .50, .66, .82, .92, 1], ['hips', 'thighL', 'thighL', 'shinL', 'shinL', 'footL', 'footL', 'footL']), limb_paint(LEG), hi=hi, mirror=True, lit=.6, ao=.7)
    def toe_paint(path):                                          # broad plates over the knuckles
        KK = [(*p, .035, .035) for p in path]
        def f(P, N):
            s, r_, th, L = curve_proj(P, KK); q = s / .030; fr = q - np.floor(q); c = zone(P, 1, .84); c = val(c, .84 + .30 * ss(0, .8, fr)); c = val(c, .66, ss(.16, .02, fr) * ss(2.4, 1.7, np.abs(th))); return val(c, 1.14, ss(.55, .95, np.cos(th)) * ss(.2, .8, fr))
        return f
    def claw_paint(root, tip):
        root, tip = [np.array(W(*q)) for q in (root, tip)]; ax = tip - root; L = ax @ ax
        return lambda P, N: val(val(zone(P, 3), .62, ss(.28, -.05, (P - root) @ ax / L)), 1.22, ss(.45, 1.0, (P - root) @ ax / L))
    for kind, palm, b0, b1, b2 in (('hand', PALM, 'handL', 'toesL', 'thumbL'), ('foot', FOOT, 'footL', 'footL', 'footL')):
        for nm, path, cl, ax_ in toes(palm, kind):
            bn = b2 if nm == 't' else b1
            rf = W(*ax_); near = lambda P, q=palm: ss(.02, .06, np.linalg.norm(P - np.array(W(*q)), axis=1))
            part(G, cone(kind + nm, path, [.040, .043, .036, .035, .026], seg=7, sub=2, ref=rf), (lambda P, b=bn: {b0: 1 - near(P), b: near(P)}) if bn != b0 else b0, toe_paint(path), mirror=True, lit=.5, ao=.8, texel=1.0)
            part(G, cone(kind + 'cl' + nm, cl, [.029, .027, .018, .003], seg=6, sub=2, ref=rf), bn, claw_paint(cl[0], cl[-1]), mirror=True, lit=.5, ao=.4, texel=.8)
    part(G, limb('wingarm', WARM, 10, 2, cap=(.5, .8)), limb_w(WARM, [.0, .10, .24, .40, .52, .85, 1], ['body', 'body', 'wingAL', 'wingAL', 'wingBL', 'wingBL', 'wingBL']), limb_paint(WARM, 9, .038), hi=hi, mirror=True, lit=.4, ao=.6)
    th = wp(*W_); part(G, cone('wclaw', [th, th + A3(.02, .070, .040), th + A3(.015, .140, .034), th + A3(.0, .195, -.010)], [.034, .029, .019, .003], seg=7, sub=2), 'wingBL', claw_paint(th, th + A3(0, .19, 0)), mirror=True, lit=.5, ao=.5)

# ================================================================== HEAD
    print('head...', flush=True)
    HO = A3(0, 1.005, .478)
    def h_(x, p, q): return W(HO[0] + x, HO[1] + p, HO[2] + q)
    def tube(name, K, seg=14, sub=4, n=2.2, ref=(0, 0, 1)): return loft(name, [(*h_(x, p, q), a, b, (r[0] if r else n)) for x, p, q, a, b, *r in K], seg=seg, sub=sub, cap=(.8, .9), ref=ref)
    def lr(fn): a = fn(); return [a, flipx(copy(a))]
    EYE = A3(.080, .152, .060); ER = .043
    up = [ball('cr', h_(0, .035, .036), (.106, .135, .098), 2.2, seg=20, rings=12)]
    up += [tube('sn', [(0, .06, .026, .100, .084, 2.3), (0, .14, .020, .089, .070, 2.5), (0, .22, .008, .075, .054, 2.6), (0, .30, .001, .068, .046, 2.7), (0, .375, -.002, .068, .045, 2.6), (0, .425, -.010, .050, .035, 2.3)], 18)]
    up += [tube('br', [(0, .02, .118, .030, .022), (0, .12, .090, .026, .020), (0, .22, .058, .022, .018), (0, .32, .044, .020, .014), (0, .39, .040, .014, .008)])]
    up += lr(lambda: ball('ns', h_(.037, .390, .036), (.025, .040, .023), seg=12, rings=8))
    up += lr(lambda: tube('bw', [(.062, .262, .052, .010, .009), (.082, .205, .092, .022, .018), (.098, .135, .119, .031, .022), (.108, .045, .134, .031, .022), (.118, -.045, .158, .019, .015), (.126, -.125, .196, .004, .004)]))
    up += lr(lambda: tube('ck', [(.068, .235, .008, .012, .013), (.092, .150, .000, .022, .022), (.108, .070, .000, .030, .030), (.112, -.005, .006, .032, .036), (.104, -.080, .016, .018, .022), (.100, -.130, .030, .005, .006)]))
    up += lr(lambda: ball('jm', h_(.080, .000, -.040), (.044, .080, .056), seg=14, rings=9))
    up += lr(lambda: tube('lp', [(.030, .424, -.032, .015, .014), (.052, .392, -.032, .018, .016), (.060, .310, -.036, .020, .018), (.070, .210, -.040, .022, .019), (.084, .110, -.036, .022, .020), (.096, .030, -.018, .020, .019), (.100, -.04, .006, .010, .010)]))
    up += lr(lambda: tube('fl', [(.050, .300, -.012, .016, .020), (.066, .200, -.012, .020, .024), (.082, .100, -.006, .022, .026)]))          # flank of the muzzle: closes the gap between cheek and lip
    up += [ball('bk', h_(0, .432, -.024), (.030, .024, .024), seg=12, rings=8)]
    def sink(o, c, r, depth):
        c = np.array(c); 
        def f(P): d = np.linalg.norm((P - c) / r, axis=1); k = depth * (1 - ss(.45, 1.0, d)); P = P.copy(); P[:, 0] -= np.sign(c[0] or 1) * k; return P
        return bend(o, f)
    hd = join('headskin_hi', up); m = hd.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0060; m.use_smooth_shade = True; m = hd.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 6; apply_mods(hd); half(hd)
    sink(hd, h_(*(EYE + A3(.018, .004, -.004))), A3(.062, .062, .050), .020)
    def nost(P):                                                  # nostril pits
        c = np.array(h_(.052, .398, .040)); d = np.linalg.norm((P - c) / A3(.018, .018, .012), axis=1); return P - np.array([.6, .3, .5]) * (.010 * (1 - ss(.3, 1, d)))[:, None]
    bend(hd, nost)
    def skin_half(name, hi, n):
        lo = lowhi(hi, n, name=name)[0]; bm = bmesh.new(); bm.from_mesh(lo.data)
        for e in bm.edges:
            if e.is_boundary:
                for v in e.verts: v.co.x = 0
        bm.to_mesh(lo.data); bm.free(); return lo, hi
    def H(P): return np.abs(P[:, 0]), -P[:, 1] - HO[1], P[:, 2] - HO[2]
    lip = lambda p: np.interp(p, [-.02, .04, .11, .21, .31, .395, .43], [-.022, -.040, -.057, -.061, -.056, -.047, -.045])
    def head_paint(P, N):
        x, p, q = H(P); r = np.hypot(x, q - .01); c = zone(P, 1)
        # scales: fine on the crown and cheeks, plates on the snout
        v, h = scales(np.arctan2(x, q - .00) / math.pi * 13, (-p + .6) / .026, seed=9); v2, h2 = scales(np.arctan2(x, q + .01) / math.pi * 6.5, (-p + .6) / .046, seed=5); k = ss(.13, .19, p); c = scaly(c, v * (1 - k) + v2 * k, .80)
        c = val(c, .84, ss(.05, .10, q) * ss(.30, .05, p)); c = to(c, 2, .75 * ss(-.006, -.040, q) * ss(-.02, .06, p) * ss(-.5, .2, -N[:, 2] + .4))       # paler lips
        c = val(c, 1.10, ss(.24, .42, p)); d = np.sqrt(((p - EYE[1]) / .064) ** 2 + ((q - EYE[2] + .002) / .050) ** 2); c = val(c, .42, ss(1.05, .72, d) * (x > .045)); c = val(c, 1.16, np.clip(1 - np.abs(d - 1.22) / .16, 0, 1) * (x > .045) * (q < EYE[2]))
        n = np.sqrt(((p - .402) / .017) ** 2 + ((q - .040) / .0095) ** 2 + ((x - .050) / .02) ** 2); c = val(c, .22, ss(1.15, .8, n)); c = val(c, 1.2, np.clip(1 - np.abs(n - 1.55) / .35, 0, 1) * (q > .03))
        m = ss(-.55, -.8, N[:, 2]) * (p > .0) * (x < .098 - p * .06); return to(c, 3, m, .28)                                                                # the roof of the mouth
    lo, hi2 = skin_half('headskin', hd, 480); part(G, lo, 'head', head_paint, hi=hi2, mirror=True, half_=True, uv='smart', texel=1.7, lit=.6, ao=.8)
    jw = [tube('jw', [(0, -.045, -.058, .070, .034, 2.4), (0, .04, -.086, .086, .036, 2.6), (0, .13, -.094, .078, .032, 2.6), (0, .22, -.093, .067, .030, 2.6), (0, .31, -.086, .058, .028, 2.6), (0, .385, -.076, .044, .026, 2.3)], 18)]
    jw += [ball('ch', h_(0, .362, -.104), (.030, .040, .020), seg=12, rings=8)] + lr(lambda: tube('js', [(.066, .06, -.090, .016, .018), (.086, -.02, -.080, .018, .020), (.098, -.090, -.080, .012, .014), (.108, -.150, -.092, .004, .005)])) + lr(lambda: tube('jl', [(.038, .372, -.064, .009, .009), (.052, .31, -.070, .009, .009), (.062, .22, -.076, .009, .009), (.074, .13, -.076, .009, .009), (.080, .05, -.064, .008, .008)]))
    jh = join('jaw_hi', jw); m = jh.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0060; m.use_smooth_shade = True; m = jh.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 4; apply_mods(jh); half(jh)
    def jaw_paint(P, N):
        x, p, q = H(P); c = zone(P, 2, .98); pb = (p + .3) / .042; pf = pb - np.floor(pb); c = scaly(c, .84 + .24 * ss(0, .8, 1 - pf) - .22 * ss(.12, 0, 1 - pf)); v, h = scales(np.arctan2(x, -q - .05) / math.pi * 9 + 3, (-p + .6) / .030, seed=7)
        side = ss(.35, .75, N[:, 0]) * ss(.12, .02, p); c = c * (1 - side[:, None]) + scaly(zone(P, 1), v, .8) * side[:, None]; m = ss(.55, .8, N[:, 2]) * (x < .088 - p * .1) * (p > -.02); return to(c, 3, m, .30)
    lo, hi3 = skin_half('jaw', jh, 190); part(G, lo, 'jaw', jaw_paint, hi=hi3, mirror=True, half_=True, uv='smart', texel=1.35, lit=.5, ao=.75)
    tongue = tube('tongue', [(0, .06, -.062, .030, .012), (0, .17, -.066, .034, .012), (0, .27, -.062, .028, .010), (0, .335, -.052, .014, .006)], 8, 1); part(G, tongue, 'jaw', lambda P, N: val(zone(P, 2), .8, line(P[:, 0], .006)), texel=.5, lit=.3).node = 'mouth'
    look = A3(.90, -.40, .10); look /= np.linalg.norm(look)      # Blender axes: out and a little forward
    def eye_paint(P, N):                                          # a big jewel: dark rim, bright iris lighter at the bottom, slit pupil, two glints
        c0 = np.array(h_(*EYE)); d = (P - c0) / ER; d /= np.linalg.norm(d, axis=1)[:, None]; az = d @ look; u = d @ np.cross(A3(0, 0, 1), look) ; w = d[:, 2] - look[2] * az; r = np.sqrt(u * u + w * w); f = az > 0; an = np.arctan2(w, u)
        c = zone(P, 1, .22); ir = inside(r / .80, .04) * f; g = .78 + .62 * ss(.45, -.65, w) + .10 * np.sin(an * 22) * ss(.15, .5, r); q = np.tile(_z2, (len(P), 1)); q[:, 3] = g * (1 - .45 * ss(.55, .80, r)); c = c * (1 - ir[:, None]) + q * ir[:, None]
        sl = inside(oval(u, w, .17 * (1 - .15 * np.abs(w)), .62), .09) * f; c = to(c, 1, sl, .10); c = to(c, 3, inside(oval(u + .27, w - .34, .21, .19), .08) * f, 1.45); return to(c, 3, inside(oval(u - .28, w + .36, .10, .09), .12) * f, 1.1)
    ey = ball('eye', h_(*EYE), (ER, ER, ER), seg=14, rings=9); part(G, ey, 'head', eye_paint, mirror=True, uv='smart', texel=2.6, ao=.0, lit=.0).node = 'eye'
    def tooth(x, p, q, l, dirn=-1, r=.0085): return cone('t', [np.array((HO[0] + x, HO[1] + p, HO[2] + q)), np.array((HO[0] + x, HO[1] + p + .003, HO[2] + q + dirn * l * .55)), np.array((HO[0] + x * .97, HO[1] + p - .004, HO[2] + q + dirn * l))], [r, r * .72, 0], seg=4, sub=1, ref=(0, 1, 0))
    TW = lambda P, N: zone(P, 3, 1.0)
    for b, L in (('head', [(.036, .402, -.040, .046, -1, .0135), (.060, .330, -.047, .022, -1, .010), (.066, .275, -.050, .021, -1, .010), (.073, .218, -.052, .020, -1, .010), (.080, .162, -.052, .019, -1, .010)]), ('jaw', [(.040, .362, -.066, .036, 1, .0115), (.058, .245, -.074, .018, 1, .009)])):
        part(G, join('teeth_' + b, [tooth(*t) for t in L]), b, TW, mirror=True, texel=.6, ao=.3, lit=.3).node = 'mouth'
    WK = [h_(.048, .350, .000), h_(.092, .386, -.014), h_(.140, .365, -.070), h_(.165, .270, -.128), h_(.182, .120, -.150), h_(.200, -.050, -.120), h_(.214, -.220, -.085), h_(.225, -.390, -.110), h_(.230, -.520, -.185)]
    WK = [A3(p[0], -p[1], p[2]) for p in WK]; part(G, cone('whisker', WK, [.0110, .0092, .0082, .0072, .0064, .0055, .0044, .0030, .0006], seg=5, sub=2), 'head', lambda P, N: val(zone(P, 3, .95), 1.15, ss(.10, .22, P[:, 0])), mirror=True, texel=.45, ao=.2, lit=.3).node = 'whisker'

# ================================================================== WINGS
    print('wings...', flush=True)
    G2 = group('dragon__wing', True)
    WR = wp(*W_)
    def hand_w(x, f):                                             # wrist, then the outer third bends on its own
        c = ss(.0, .06, np.hypot(x - WR[0], f - WR[1])); u = (x - SH[0]) / math.cos(DIH); d = .92 * ss(.84, 1.34, u); return {'wingBL': 1 - c, 'wingCL': c * (1 - d), 'wingDL': c * d}
    def finger_paint(P, N):
        q = np.hypot(P[:, 0] - WR[0], -P[:, 1] - WR[1]); c = zone(P, 1, 1.02); fr = (q / .052) % 1; c = val(c, .80 + .28 * ss(0, .8, fr)); c = val(c, .70, ss(.14, .02, fr)); return to(val(c, 1.18, ss(.5, .95, N[:, 2])), 3, ss(.50, .95, q) * .7)
    def fcurve(K): return [wp(*p) for p in poly(K, np.linspace(0, 1, 7))]
    for i, K in enumerate(FINGERS):
        pts = fcurve(K); part(G2, cone('fing%d' % i, pts, [.034, .030, .0245, .0205, .0165, .0115, .0045] if i == 0 else [.027, .024, .0200, .0165, .0135, .0100, .0040], seg=7, sub=1), lambda P: hand_w(P[:, 0], -P[:, 1]), finger_paint, mirror=True, texel=.7, ao=.3, lit=.3)
    INNER = [E_, (.255, -.260, .010), (.185, -.430, .000), (.070, -.590, -.030)]; BODY_ = [(-.010, -.020, -.010), (-.022, -.190, -.030), (-.034, -.330, -.050), (-.040, -.440, -.075)]
    lines = FINGERS + [INNER, BODY_]; Wx = [(lambda t, K=K: (lambda p: {k: float(v) for k, v in hand_w(p[0], p[1]).items()})(wp(*poly(K, t)))) for K in FINGERS] + [lambda t: {'wingAL': .5 + .2 * t, 'wingBL': .5 - .35 * t, 'body': .15 * t}, lambda t: {'wingAL': np.zeros_like(t) + .25 * (1 - t), 'body': .75 + .25 * t}]
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); NT, NW = 7, 5; T_ = np.linspace(0, 1, NT + 1) ** .9; WE, XY = {}, {}; vid = {}
    dl = bm.verts.layers.deform.verify()
    def mv(i, a, b):                                              # panel i, along a, across b
        key = (i + 1, a, 0) if b == NW else (i, a, b)
        if key in vid: return vid[key]
        t, w = T_[a], b / NW if b < NW else 0; ii = i if b < NW else i + 1; ww = w; sc = [.13, .15, .16, .20, .12][min(i, 4)] if b < NW else 0; tt = t * (1 - sc * 4 * ww * (1 - ww)) if ww else t
        p = poly(lines[ii], tt); p = p if not ww else p * (1 - ww) + poly(lines[ii + 1], tt) * ww; plan = p[:2].copy(); p[2] -= .070 * 4 * ww * (1 - ww) * tt; v = bm.verts.new(W(*wp(*p))); vid[key] = v; XY[v] = plan
        q = {}; 
        for k, x in Wx[ii](np.array(tt)).items(): q[k] = q.get(k, 0) + float(x) * (1 - ww)
        if ww:
            for k, x in Wx[ii + 1](np.array(tt)).items(): q[k] = q.get(k, 0) + float(x) * ww
        WE[tuple(np.round(v.co, 5))] = q; return v
    for i in range(5):
        for a in range(NT):
            for b in range(NW):
                q = [mv(i, a, b), mv(i, a, b + 1), mv(i, a + 1, b + 1), mv(i, a + 1, b)]; u = []
                for v in q:
                    if v not in u: u.append(v)
                if len(u) < 3 or len({tuple(np.round(v.co, 5)) for v in u}) < 3: continue
                try: F = bm.faces.new(u)
                except ValueError: continue
                F.smooth = True
                for l in F.loops: l[uv].uv = XY[l.vert]
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('membrane'); bm.to_mesh(me); bm.free(); mem = link(me, 'membrane')
    if sum(p.normal.z for p in me.polygons) < 0: me.flip_normals()
    from mathutils.kdtree import KDTree
    kd = KDTree(len(WE)); KE = list(WE); [kd.insert(k, i) for i, k in enumerate(KE)]; kd.balance()
    def mem_w(P):
        out = {}
        for i, p in enumerate(P):
            for k, x in WE[KE[kd.find(p)[1]]].items(): out.setdefault(k, np.zeros(len(P)))[i] = x
        return out
    LP = [np.array([wp(*p) for p in poly(K, np.linspace(0, 1, 90))]) for K in lines]
    def mem_paint(P, N):
        Q = np.stack([P[:, 0], -P[:, 1]], 1); D = []; TN = []
        for L in LP:
            a_, b_ = [], []
            for q_ in np.array_split(Q, max(1, len(Q) // 40000)): d = np.sqrt(((q_[:, None] - L[None, :, :2]) ** 2).sum(-1)); a_.append(d.min(1)); b_.append(d.argmin(1) / 89)
            D.append(np.concatenate(a_)); TN.append(np.concatenate(b_))
        D = np.stack(D, 1); o = np.argsort(D, 1); d1 = np.take_along_axis(D, o[:, :1], 1)[:, 0]; d2 = np.take_along_axis(D, o[:, 1:2], 1)[:, 0]; w = d1 / (d1 + d2 + 1e-6); t = np.take_along_axis(np.stack(TN, 1), o[:, :1], 1)[:, 0]
        r = np.linalg.norm(Q - np.array(wp(*W_))[None, :2], axis=1); c = zone(P, 1); c = to(c, 2, .92 * ss(.10, .46, w) * ss(.05, .75, t)); c = to(c, 3, .80 * ss(.72, 1.0, t + .10 * np.sin(w * 9))) ; c = val(c, .74, ss(.13, .02, w)); c = val(c, 1.12, ss(.30, .5, w))
        sgn = np.where(o[:, 0] < o[:, 1], 1, -1); vein = np.zeros(len(P))                                                      # veins branch off the fingers at a slant
        for f0, sl, a in ((13, 1.05, 1.0), (13, .55, .6)): ph = (t * 1.0 - w * sl * .55 + o[:, 0] * .13 + .02 * np.sin(w * 30)) * f0; vein = np.maximum(vein, a * line((ph % 1) - .5, .045 + .03 * (.5 - w)) * ss(.52, .30, w))
        c = val(c, .72, vein * .9); return val(c, 1.12, line((((t - w * .5775 + o[:, 0] * .13 + .02 * np.sin(w * 30)) * 13) % 1) - .60, .05) * ss(.50, .30, w))
    part(G2, mem, mem_w, mem_paint, mirror=True, texel=.80, ao=.0, lit=.0).node = 'mem'

# ================================================================== ADD-ONS. Each grows out of the origin: up = out of the skin, forward = to the head. Colours 1-3 of its own palette
def solo(name, lo, paint, **k):
    g = group(name); part(g, lo, None, paint, **k); return g
def sheet(name, nt, nu, fn, su=1.0, st=1.0):
    """One-sided skin (the game draws both sides): fn(t 0..1 root to tip, u -1..1) -> (x, f, h). Facing forward."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V_ = [[bm.verts.new(W(*fn(i / nt, j / nu * 2 - 1))) for j in range(nu + 1)] for i in range(nt + 1)]
    X = [[fn(i / nt, j / nu * 2 - 1) for j in range(nu + 1)] for i in range(nt + 1)]
    for i in range(nt):
        for j in range(nu):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; F = bm.faces.new([V_[a][b] for a, b in q]); F.smooth = True
            for l, (a, b) in zip(F.loops, q): l[uv].uv = (X[a][b][0] * su, X[a][b][2] * st)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name)
    if sum(p.normal.y * p.area for p in me.polygons) > 0: me.flip_normals()
    return o
def poly_solid(name, V_, F_):
    me = bpy.data.meshes.new(name); me.from_pydata([W(*v) for v in V_], [], F_); me.update(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return link(me, name)
def fwd(P): return P[:, 0], -P[:, 1], P[:, 2]
def along(K):                                                     # share of the way along a polyline (x, f, h), and angle round it
    KK = [(*p, .03, .03) for p in K]
    def f(P): s, r, th, L = curve_proj(P, KK); return np.clip(s / L, 0, 1), th
    return f

if PARTS_ONLY:
    print('add-ons...', flush=True)
    # ---- horns
    def horn(name, K, r, seg=7, sub=2, rings=9, twist=0, extra=(), tip=.72, texel=1.0):
        L = [cone(name + '_c', K, r, seg=seg, sub=sub, ref=(1, 0, 0))]; fs_ = [along(K)]
        for k2, r2 in extra: L.append(cone(name + 'x', k2, r2, seg=5, sub=2, ref=(1, 0, 0))); fs_.append(along(k2))
        def paint(P, N, f=fs_[0]):
            t, th = f(P); q = t * rings + twist * th / (2 * math.pi); fr = q - np.floor(q); c = zone(P, 1); c = val(c, .70 + .34 * ss(0, .8, fr)); c = val(c, .74, ss(.10, .0, fr) * ss(1, .8, t)); c = to(c, 3, ss(.24, .0, t) * .85); return to(c, 2, ss(tip, tip + .18, t), 1.16)
        def tine(P, N, f=None):
            t, th = f(P); c = zone(P, 1); c = val(c, .82 + .2 * ss(0, .8, (t * 5) % 1)); return to(c, 2, ss(.45, .85, t), 1.16)
        g = group(name); part(g, L[0], None, paint, texel=texel, ao=.5, lit=.5)
        for o, f in zip(L[1:], fs_[1:]): part(g, o, None, lambda P, N, f=f: tine(P, N, f), texel=texel * .8, ao=.5, lit=.5)
    horn('horn_sweep', [(0, .02, -.03), (0, -.05, .070), (0, -.16, .135), (0, -.29, .155), (0, -.41, .185), (0, -.50, .250)], [.040, .040, .033, .025, .016, .002], rings=11)
    horn('horn_bull', [(0, .0, -.03), (.035, -.055, .075), (.075, -.085, .185), (.085, -.050, .300), (.060, .030, .390), (.030, .110, .425)], [.044, .043, .037, .028, .016, .002], rings=9)
    a = np.linspace(0, 1, 13); ram = [(.030 + .165 * t ** 1.15, -.02 - .135 * math.sin(2.55 * math.pi * t) * (1 - .52 * t) - .10 * t * (1 - t), .02 + .030 + .135 * (1 - .50 * t) * -math.cos(2.55 * math.pi * t) + .105) for t in a]; horn('horn_ram', [(0, .0, -.02)] + ram, [.048, .050, .048, .046, .043, .040, .036, .032, .028, .023, .018, .012, .007, .001], seg=7, sub=1, rings=15, tip=.86)
    horn('horn_long', [(0, .02, -.03), (.02, -.09, .070), (.045, -.25, .120), (.055, -.42, .110), (.045, -.58, .150), (.020, -.72, .245)], [.034, .032, .026, .019, .011, .001], seg=6, rings=5, tip=.55)
    horn('horn_antler', [(0, .01, -.03), (.02, -.06, .085), (.05, -.17, .180), (.085, -.27, .300), (.080, -.33, .430)], [.034, .031, .026, .018, .002], rings=6, extra=[([(.02, -.065, .085), (.028, -.010, .170), (.022, .050, .235)], [.024, .017, .001]), ([(.05, -.18, .185), (.085, -.290, .215), (.105, -.390, .290)], [.021, .015, .001]), ([(.082, -.265, .295), (.110, -.215, .370), (.105, -.150, .430)], [.017, .012, .001])])
    horn('horn_spiral', [(0, .02, -.03), (.0, -.045, .090), (.0, -.110, .220), (.0, -.185, .345), (.0, -.275, .460)], [.034, .032, .025, .016, .001], seg=8, sub=2, rings=9, twist=1, tip=.80)
    # ---- jungle
    th_ = [(0, .015, -.02), (0, -.010, .050), (0, -.055, .100), (0, -.115, .125)]; solo('jungle_thorn', cone('thorn', th_, [.046, .034, .018, .001], seg=6, sub=1, ref=(1, 0, 0), flat=.62), lambda P, N: (lambda t: to(to(val(zone(P, 1), .80, ss(.4, 0, t)), 3, ss(.42, .0, t) * .8), 2, ss(.55, 1, t), 1.12))(along(th_)(P)[0]), ao=.5, lit=.5)
    def leafy(wd, lobes=0, depth=.0, fold=.35, curl=.18, L=1.0, sharp=1.0):
        def w_(t): b = math.sin(math.pi * min(1, t * .94 + .045) ** .78) ** .85; q = (t * lobes) % 1 if lobes else 0; return max(0.0, wd * b * (1 - depth * (q ** 1.6 if lobes else 0)) * (1 if t < .999 else 0))
        return lambda t, u: (u * w_(t), -curl * t * t * L + fold * abs(u) * w_(t) * .55, t * L - (abs(u) * w_(t) * .16 if lobes else 0) + (abs(u) * w_(t) * .55 if lobes else 0))
    def leaf_paint(L, veins, sl=.9, seed=0):
        def f(P, N):
            x, g, h = fwd(P); x = np.abs(x); t = h / L; c = zone(P, 1); c = to(c, 2, .75 * ss(.02, .30, x / L * 2.2) * ss(1.1, .2, t) + .25 * ss(.6, 1, t)); c = val(c, .84, ss(.35, 0, t)); mid = line(x, .010 * L * (1.15 - t)); ph = (h - x * sl) / L * veins; fr = np.abs(ph % 1 - .5)
            v = line(fr, .055) * ss(.0, .02, x); shade = ss(.0, .5, (ph % 1)); c = val(c, .84 + .24 * shade); c = to(c, 2, np.clip(v * .8 + mid, 0, 1), 1.18); return to(c, 3, .85 * ss(.10, .02, t))
        return f
    solo('jungle_leaf', sheet('leaf', 6, 4, leafy(.062, 0, 0, .5, .25, .22)), leaf_paint(.22, 6), uv='smart', ao=.0, lit=.0, texel=1.0)
    solo('jungle_blade', sheet('blade', 21, 4, leafy(.155, 7, .34, .35, .10, .86)), leaf_paint(.86, 7, 1.0), uv='smart', ao=.0, lit=.0, texel=.85)
    # ---- frost
    def shard(name, L, r, lean=0, top=.30, n=6, seed=0, off=(0, 0, 0)):
        rg = np.random.default_rng(seed); a = np.arange(n) * 2 * math.pi / n + rg.uniform(0, .4); rr = r * rg.uniform(.82, 1.12, n); hh = L * (1 - top) * rg.uniform(.86, 1.06, n); k = lambda h: lean * h * h / L
        V_ = [(off[0] + rr[i] * .72 * math.sin(a[i]), off[1] + rr[i] * .72 * math.cos(a[i]), off[2] - .03) for i in range(n)] + [(off[0] + rr[i] * math.sin(a[i]), off[1] + rr[i] * math.cos(a[i]) - k(hh[i]), off[2] + hh[i]) for i in range(n)] + [(off[0] + r * .16, off[1] - k(L) , off[2] + L)]
        F_ = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]; return V_, F_
    def solids(name, L): o = 0; V_, F_ = [], []; [(V_.extend(v), F_.extend([tuple(i + len(V_) - len(v) for i in q) for q in f])) for v, f in L]; return poly_solid(name, V_, F_)
    ice = lambda L: (lambda P, N: to(to(val(zone(P, 1), .80 + .22 * hash2(np.round(N[:, 0] * 3), np.round(N[:, 1] * 3 + N[:, 2] * 5))), 3, ss(.22, .0, P[:, 2] / L) * .8), 2, ss(.45, 1, P[:, 2] / L) * .85, 1.15))
    solo('frost_crystal', solids('crystal', [shard('c', .20, .040, .30, seed=3)]), ice(.20), uv='smart', ao=.3, lit=.4, texel=.8)
    solo('frost_cluster', solids('cluster', [shard('c', .21, .036, .25, seed=5), shard('c', .13, .028, -.35, seed=6, off=(.028, .034, .0)), shard('c', .10, .024, .9, seed=7, off=(-.026, -.044, 0)), shard('c', .085, .020, .2, seed=8, off=(-.036, .022, 0))]), ice(.20), uv='smart', ao=.5, lit=.4, texel=.7)
    def seg_horn():                                               # stacked, stepped ice: a horn that broke and froze again
        L = []; p = A3(0, .0, -.02); d = A3(0, -.35, .94)
        for i, (l, r) in enumerate(((.12, .040), (.13, .034), (.13, .026), (.15, .018))):
            n = 6; d = d / np.linalg.norm(d); q = p + d * l; e = np.cross(d, A3(1, 0, 0)); e /= np.linalg.norm(e); s_ = A3(1, 0, 0); an = np.arange(n) * 2 * math.pi / n + i * .5
            V_ = [tuple(p + r * .74 * (math.sin(a) * s_ + math.cos(a) * e)) for a in an] + [tuple(p + d * l * .72 + r * (math.sin(a) * s_ + math.cos(a) * e)) for a in an] + [tuple(q + d * (.022 if i < 3 else .10))]
            L.append((V_, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)])); p = q - d * .012; d = d + [A3(0, -.55, -.10), A3(0, -.45, -.05), A3(0, -.10, .35), A3(0, 0, 0)][i]
        L += [shard('s', .12, .020, .3, seed=11, off=(0, -.085, .115)), shard('s', .10, .016, .3, seed=12, off=(0, -.20, .185))]; return L
    solo('frost_horn', solids('icehorn', seg_horn()), lambda P, N: to(to(val(zone(P, 1), .82 + .2 * hash2(np.round(N[:, 0] * 3), np.round(N[:, 2] * 4))), 3, ss(.10, .0, P[:, 2]) * .8), 2, ss(.16, .32, P[:, 2]) * .85, 1.12), uv='smart', ao=.4, lit=.4, texel=.8)
    # ---- fire: tongues of flame, thick in the middle, curling at the tip
    fl = [(0, .0, -.03), (0, .010, .045), (.004, -.012, .110), (.0, -.060, .170), (-.004, -.090, .240), (0, -.080, .310)]; fr_ = [.030, .052, .046, .030, .015, .001]
    fire_p = lambda P, N: zone(P, 1, 1.0)
    solo('fire_flame', cone('flame', fl, fr_, seg=6, sub=1, ref=(1, 0, 0), flat=.42), fire_p, ao=0, lit=0, texel=.25)
    g = group('fire_fork'); part(g, cone('fork', [(0, .0, -.03), (0, .015, .05), (0, .00, .12), (0, -.045, .19), (0, -.055, .27)], [.034, .060, .046, .024, .001], seg=6, ref=(1, 0, 0), flat=.42), None, fire_p, ao=0, lit=0, texel=.2); part(g, cone('fork2', [(0, -.015, .02), (0, -.075, .070), (0, -.125, .115), (0, -.135, .175)], [.034, .032, .020, .001], seg=5, ref=(1, 0, 0), flat=.45), None, fire_p, ao=0, lit=0, texel=.2)
    # ---- amethyst: a cut gem standing on its edge
    def gem(H, Wd, D):
        o = [(0, .42, -.02), (0, .50, .26), (0, .30, .68), (0, -.12, 1.0), (0, -.50, .56), (0, -.46, .20), (0, -.36, -.02)]; o = [(0, f * Wd, h * H) for _, f, h in o]; c = A3(0, -.02 * Wd, .42 * H); i_ = [tuple(A3(0, *(c[1:] + (np.array(p[1:]) - c[1:]) * .52))) for p in o]; n = len(o)
        V_ = o + [(D, f, h) for _, f, h in i_] + [(-D, f, h) for _, f, h in i_]; F_ = []
        for k in range(n): m = (k + 1) % n; F_ += [(k, m, n + m), (k, n + m, n + k), (m, k, 2 * n + k), (m, 2 * n + k, 2 * n + m)]
        return V_, F_ + [tuple(n + k for k in range(n)), tuple(2 * n + k for k in reversed(range(n)))]
    solo('amethyst_plate', solids('gem', [gem(.26, .17, .036)]), lambda P, N: to(to(val(zone(P, 1), .72 + .40 * hash2(np.round(N[:, 1] * 4), np.round(N[:, 2] * 4))), 2, ss(.90, .98, np.abs(N[:, 0])) * .55, 1.1), 3, ss(.05, -.01, P[:, 2]) * .9), uv='smart', ao=.3, lit=.3, texel=.7)
    # ---- void: a chipped blade of night
    solo('void_shard', solids('blade', [([(.016, .05, -.02), (-.016, .05, -.02), (0, -.05, -.02), (.022, .035, .09), (-.022, .035, .09), (0, .062, .085), (0, -.045, .075), (0, -.018, .125), (.018, .0, .20), (-.018, .0, .20), (0, .022, .19), (0, -.055, .185), (0, -.115, .36)], [(0, 5, 3), (1, 4, 5), (0, 1, 5), (0, 3, 6, 2), (1, 2, 6, 4), (3, 7, 6), (4, 6, 7), (3, 5, 10, 8), (4, 9, 10, 5), (3, 8, 7), (4, 7, 9), (8, 11, 7), (9, 7, 11), (8, 10, 12), (9, 12, 10), (8, 12, 11), (9, 11, 12)])]), lambda P, N: to(to(val(zone(P, 1), .75 + .4 * hash2(np.round(N[:, 0] * 3), np.round(N[:, 2] * 5))), 3, ss(.08, .0, P[:, 2])), 2, ss(.20, .36, P[:, 2]), 1.1), uv='smart', ao=.2, lit=.2, texel=.7)
    # ---- rainbow: a feather and a lock of hair
    def fe(t, u): w = .068 * (math.sin(math.pi * min(1, .10 + t * .82)) ** .55) * (1 if t < .999 else .25) * (.55 + .45 * min(1, t * 4)); return (u * w * (1.12 if u > 0 else .88), .10 * t * t - .016 * (1 - u * u) * -1, t * .62 - .10 * abs(u) ** 1.5 * w * 4)
    def fe_paint(P, N):
        x, g, h = fwd(P); t = h / .62; c = zone(P, 1); b = (h - np.abs(x) * 1.25) * 85; c = val(c, .90 + .12 * ss(.1, .6, b % 1)); c = val(c, .86, line((b % 1) - .05, .10) * ss(.0, .03, np.abs(x))); c = to(c, 3, .85 * ss(.70, .98, t)); c = to(c, 2, line(np.abs(x), .005), 1.25); n = hash2(np.floor(h * 14), x > 0); return val(c, .72, line(np.abs(h * 14 % 1 - .5 - np.abs(x) * 2), .03) * (n > .55) * ss(.02, .05, np.abs(x)))
    solo('rainbow_feather', sheet('feather', 6, 2, fe), fe_paint, uv='smart', ao=.0, lit=.0, texel=.9)
    lk = [(0, .0, -.03), (0, -.02, .040), (.006, -.080, .085), (.0, -.165, .095), (-.008, -.250, .075), (.0, -.335, .085), (.004, -.410, .130)]
    solo('rainbow_lock', cone('lock', lk, [.024, .036, .038, .034, .027, .016, .001], seg=6, sub=1, ref=(1, 0, 0), flat=.55), lambda P, N: (lambda t, th: val(to(val(zone(P, 1), .80 + .26 * np.abs(np.sin(th * 3.5 + t * 3))), 2, .55 * ss(.35, .9, np.sin(th * 2 + t * 5))), .80, ss(.18, 0, t)))(*along(lk)(P)), ao=.0, lit=.3, texel=.7)
    # ---- the giant's things
    rg = np.random.default_rng(4); g = group('giant_mallet')
    bark = lambda P, N, ax=None: zone(P, 1)
    LOGR = lambda a, y: 1 + .035 * np.sin(a * 7 + 3 * np.sin(y * 9)) + .03 * np.sin(a * 3 + 1)
    log = loft('log', [(0, 0, 0, r, r, 2.0) if False else (x, 0, 1.52 + .012 * math.sin(x * 9), r, r * .97, 2.05) for x, r in ((-.52, .295), (-.46, .335), (-.30, .325), (-.10, .315), (.10, .318), (.30, .330), (.46, .340), (.52, .300))], seg=16, sub=1, cap=(0, 0), ref=(0, 0, 1))
    def log_paint(P, N):
        a = np.arctan2(P[:, 1], P[:, 2] - 1.52); r = np.hypot(P[:, 1], P[:, 2] - 1.52); x = P[:, 0]; end = ss(.70, .85, np.abs(N[:, 0])) * (np.abs(x) > .49)
        c = zone(P, 1); rid = a * 9 + 1.6 * np.sin(x * 11 + 2 * np.sin(a * 3)) + .9 * np.sin(x * 27 + a * 5); f = np.abs((rid / math.pi) % 1 - .5) * 2; c = val(c, .52 + .62 * ss(.05, .55, f)); cr = np.abs(((x * 7 + .8 * np.sin(a * 4) + np.floor(rid / math.pi) * .37) % 1) - .5); c = val(c, .60, line(cr, .05)); c = val(c, 1 + .16 * mottle(P, 9))
        ring_ = np.sin(r * 105 + 1.2 * np.sin(a * 3) + .8 * np.sin(a * 5)); e = zone(P, 2); e = val(e, .90 + .14 * ring_); e = val(e, .55, ss(.285, .315, r)); e = val(e, .62, line(np.sin(a * 2.5 + 1) , .05) * ss(.05, .25, r)); return c * (1 - end[:, None]) + e * end[:, None]
    part(g, log, None, log_paint, hisub=1, texel=1.15, ao=.9)
    for x0 in (-.335, .335): part(g, ring('band', (.340, .340), .030, 18, 6, 3.0, squash=1.6), None, lambda P, N: val(val(zone(P, 3), .80 + .1 * mottle(P, 14)), 1.3, ss(.5, .9, N[:, 0] * .2 + N[:, 2]) * .4), texel=.5) if False else None
    hd_ = [(0, 0, -.62, .075, .075, 2), (.012, 0, -.40, .070, .070, 2), (-.010, 0, -.10, .062, .062, 2), (.012, 0, .25, .066, .066, 2), (.0, 0, .60, .064, .064, 2), (-.008, 0, .95, .072, .072, 2), (.0, 0, 1.25, .085, .085, 2)]
    part(g, loft('handle', hd_, seg=9, sub=1, cap=(.5, 0)), None, lambda P, N: (lambda a: val(val(zone(P, 1, 1.05), .66, line(((a * 5 / math.pi + .5 * np.sin(P[:, 2] * 13)) % 1) - .5, .14)), 1.14, line(((a * 5 / math.pi + .5 * np.sin(P[:, 2] * 13)) % 1) - .75, .12)))(np.arctan2(P[:, 1], P[:, 0])), texel=.7)
    for i in range(6): z0 = -.36 + i * .058; part(g, ring('wrap%d' % i, (.083, .083), .028, 9, 5, 2.4), None, lambda P, N, i=i: val(zone(P, (.35, .65, 0, 1)), .80 + .10 * (i % 2)), texel=.35); move(PARTS[-1].lo, (0, 0, z0), rot(8, 6 * (-1) ** i, 0)); move(PARTS[-1].hi, (0, 0, z0), rot(8, 6 * (-1) ** i, 0))
    for x, a, l in ((-.18, 38, .17), (.24, -62, .13), (.06, 150, .12)): ra = math.radians(a); d = A3(0, math.sin(ra), math.cos(ra)); o_ = A3(x, 0, 1.52); part(g, loft('stub', [(*W(*(o_ + d * .28)), .070, .070, 2), (*W(*(o_ + d * (.31 + l * .4) + A3(.02, 0, 0))), .052, .052, 2), (*W(*(o_ + d * (.31 + l) + A3(.05, 0, 0))), .046, .046, 2)], seg=7, sub=1, cap=(0, .0), ref=(1, 0, 0)), None, lambda P, N, o_=o_, l=l: (lambda r: val(zone(P, np.array([1, 0, 0, .9]) * 1.0), 1.0) * (1 - ss(.30 + l, .31 + l, r)[:, None]) + zone(P, 2, .95) * ss(.30 + l, .31 + l, r)[:, None])(np.linalg.norm(P - np.array(W(*o_)), axis=1)), texel=.5)
    ms = [ball('m0', (.0, .02, 1.835), (.26, .17, .040), 2.3, seg=16, rings=7)] + [ball('m%d' % i, (x, y, z), (r, r * .8, .05), 2, seg=10, rings=6) for i, (x, y, z, r) in enumerate(((-.20, -.10, 1.80, .10), (.19, .14, 1.785, .11), (.05, -.19, 1.765, .075), (-.10, .19, 1.76, .08)))] + [loft('mv', [(x, y, 1.79, .036, .032, 2), (x, y * 1.32, 1.70, .032, .026, 2), (x, y * 1.45, 1.70 - l, .018, .016, 2)], seg=8, sub=2, cap=(.5, 1)) for x, y, l in ((-.17, -.215, .12), (.08, -.225, .17), (.20, .22, .10), (-.08, .225, .14))]
    lo, hm = fuse('moss', ms, voxel=.016, smooth_it=4, tris=300); part(g, lo, None, lambda P, N: val(coat(zone(P, 3), P, 1.55, 1.9, .16), .74, chips(P, 5, 60, (.012, .030))), hi=hm, uv='smart', texel=.6)
    cl_ = [ball('p%d' % i, c, (r, r * .92, r * .86), 2, seg=16, rings=10) for i, (c, r) in enumerate((((0, 0, .10), .30), ((-.30, .02, .04), .22), ((.31, -.02, .05), .23), ((-.13, -.14, .20), .20), ((.16, -.10, .24), .21), ((.02, .12, .22), .22), ((-.46, .0, -.04), .13), ((.48, .02, -.02), .14), ((-.05, -.20, .02), .19), ((.22, -.18, .02), .16)))]
    lo, hc = fuse('cloud', cl_, voxel=.020, smooth_it=3, tris=520); solo('giant_cloud', lo, lambda P, N: (lambda t: to(to(val(zone(P, 1), .82 + .25 * t), 2, ss(.45, 1, t) * .8, 1.1), 3, ss(.35, -.05, t) * .7))(ss(-.22, .42, P[:, 2]) * .6 + .4 * ss(-.5, .9, N[:, 2])), hi=hc, uv='smart', texel=.45, ao=1, lit=1)

# ================================================================== BAKE, RIG, EXPORT
BONE = {'root': (None, (0, 0, 0)), 'body': ('root', (0, .12, 0)), 'hips': ('body', (0, -.12, 0))}
for i in range(1, 6): f = dict(JOINT)['tail%d' % i]; BONE['tail%d' % i] = ('tail%d' % (i - 1) if i > 1 else 'hips', (0, f, pt(f)))
for i in range(1, 4): f = dict(JOINT)['neck%d' % i]; BONE['neck%d' % i] = ('neck%d' % (i - 1) if i > 1 else 'body', (0, f, pt(f)))
BONE['head'] = ('neck3', (0, .985, .478)); BONE['jaw'] = ('head', (0, 1.005, .440))
def lrb(n, par, p):
    for s, x in (('L', 1), ('R', -1)): BONE[n + s] = (par if par in ('body', 'hips') else par + s, (p[0] * x, p[1], p[2]))
lrb('arm', 'body', ARM[1]); lrb('fore', 'arm', ARM[3]); lrb('hand', 'fore', ARM[6]); lrb('toes', 'hand', PALM + A3(0, .03, 0)); lrb('thumb', 'hand', PALM + A3(0, -.03, 0)); lrb('claw', 'hand', PALM + A3(0, 0, -.03))
lrb('thigh', 'hips', LEG[1]); lrb('shin', 'thigh', LEG[3]); lrb('foot', 'shin', LEG[7]); lrb('wingA', 'body', wp(0, 0)); lrb('wingB', 'wingA', wp(*E_)); lrb('wingC', 'wingB', wp(*W_)); lrb('wingD', 'wingC', wp(1.02, -.05, .05))
def make_rig():
    arm = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.collection.objects.link(arm); only(arm); bpy.ops.object.mode_set(mode='EDIT')
    for n, (p, h) in BONE.items():
        b = arm.data.edit_bones.new(n); b.head = W(*h); b.tail = Vector(W(*h)) + Vector((0, 0, .1)); b.roll = 0
        if p: b.parent = arm.data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return arm
def bake_groups(size, spp):
    """petkit.bake_apart for our groups. A sculpt that several parts share is only mirrored once."""
    ALL = PARTS[:]; out = None
    for p in ALL: p.lo.hide_render = p.hi.hide_render = True
    done = [G for n, s, G in GROUPS if n != 'dragon__wing']; w = [G for n, s, G in GROUPS if n == 'dragon__wing']
    if w: done[0] = done[0] + w[0]                                # body and wings shade each other
    for g in done:
        PARTS[:] = g; seen = set(); mir = [p.mirror for p in g]
        for p in g: p.hi.hide_render = False
        for p in g:
            if p.mirror and p.hi.name in seen: p.mirror = False
            seen.add(p.hi.name)
        B = bake(size, spp, spp, ao_dist=.22 if g is done[0] else .30, extrude=.035 if g is done[0] else .03)
        for p, m in zip(g, mir):
            p.mirror = m; p.hi.hide_render = True
            if p.hiM: bpy.data.objects.remove(p.hiM, do_unlink=True); p.hiM = None
        for im in [i for i in bpy.data.images if i.name.startswith('bake')]: bpy.data.images.remove(im)
        ix = np.array([ALL.index(p) for p in g] + [-1], np.int32); m = B['id'] >= 0; h = B['hit']
        if out is None: out = B; out['id'] = ix[B['id']]; continue
        for k in ('pos', 'nor', 'edge'): out[k][m] = B[k][m]
        out['id'][m] = ix[B['id'][m]]; out['hit'] |= h
        for k in ('ao', 'light'): out[k][h] = B[k][h]
    PARTS[:] = ALL; return out
rnd = lambda a, k=4: [round(float(x), k) for x in a]
def game(p): return rnd((p[0], p[2], p[1]))                       # (x, forward, up) -> game (x, up, forward)
def js_tables(tr):
    sp = []
    for f in np.r_[np.linspace(-1.42, 1.0, 81)]:
        i = np.interp(f, CF, np.arange(len(CF))); g = lambda a: float(np.interp(i, np.arange(len(a)), a)); w = {k: float(v[0]) for k, v in spine_w(np.array([f])).items() if v[0] > .01}; w = sorted(w.items(), key=lambda q: -q[1])[:2]
        sp.append([rnd((g(CF), g(CH), g(CU), g(CA), g(TF), g(TH), g(CD))), [w[0][0], (w[1] if len(w) > 1 else ('root', 0))[0], round(w[0][1] / (w[0][1] + (w[1][1] if len(w) > 1 else 0)), 3)]])
    wing = dict(arm=[game(wp(*p)) for p in ((0, 0, .02), (.15, -.05, .02), tuple(E_), (.48, .0, .03), tuple(W_))], fingers=[[game(wp(*p)) for p in poly(K, np.linspace(0, 1, 6))] for K in FINGERS])
    return dict(BONE={k: [p, game(h)] for k, (p, h) in BONE.items()}, SPINE=sp, WING=wing, TRIS=tr)
def build():
    t0 = time.time(); BD = os.path.join(GAME, 'art', 'build', 'dragons'); out = os.path.join(BD, SET); os.makedirs(out, exist_ok=True); st = dict(size=SIZE, spp=SPP); pack_tight(SIZE)
    n = {name: sum(tris(p.lo) * (2 if p.mirror else 1) for p in g) for name, _, g in GROUPS}; print(n, 'body', [(p.name, tris(p.lo) * (2 if p.mirror else 1)) for p in GROUPS[0][2]], flush=True)
    if '--uv' in sys.argv: r = raster(1024, 1)['id']; save_png(np.repeat((r % 5 + 1)[..., None] / 5., 3, 2), out + '/uv.png'); print('atlas used', round(float((r >= 0).mean()), 3)); return
    t = time.time(); B = bake_groups(SIZE, SPP); st['bake_s'] = round(time.time() - t); img, mask = compose_zones(B, light_gain=.55, edge_gain=.12); st['fill'] = round(float(mask.mean()), 3); save_png(img, out + '/atlas.png'); save_png(dilate(B['zones'], mask, 4), out + '/zones.png')
    arm = make_rig(); obs = [arm]; tr = {}
    for name, sk, g in GROUPS:
        sub = sorted({getattr(p, 'node', '') for p in g})
        for nm, ps in [(name + ('__' + q if q else ''), [p for p in g if getattr(p, 'node', '') == q]) for q in sub]:
            if ps: o = finish_mesh(nm, ps, arm if sk else None); obs.append(o); tr[nm] = tris(o)
    only(*obs); raw = out + '/raw.glb'
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT', export_vertex_color='NONE', export_animations=False, export_skins=True, export_def_bones=False, export_rest_position_armature=True)
    dst = BD if DRAFT else os.path.join(GAME, 'assets'); js = os.path.join(GAME, 'src', 'dragons.js'); T = js_tables(tr); tj = BD + '/tables.json'; old = json.load(open(tj)) if os.path.exists(tj) else {}; T['TRIS'] = {**old.get('TRIS', {}), **tr}; json.dump(T, open(tj, 'w'))
    if os.path.exists(js):
        s = open(js).read(); a, b = s.index('/*TABLES*/') + 10, s.index('/*END*/'); s2 = s[:a] + '\n  const TB = {\n' + ',\n'.join('    %s: %s' % (k, json.dumps(v, separators=(',', ':'))) for k, v in T.items()) + ' };\n  ' + s[b:]; open(js + '.tmp', 'w').write(s2); os.replace(js + '.tmp', js)
    tmp = out + '/pack.glb'; subprocess.run(['node', os.path.join(HERE, '..', 'web', 'pack.mjs'), raw, tmp], check=True); st['glb'] = shrink_glb(tmp); shutil.move(tmp, dst + '/%s.glb' % SET)
    subprocess.run(['node', '-e', "require(process.argv[1]+'/sharp')(process.argv[2]).webp({nearLossless:true,quality:+process.argv[4],effort:6}).toFile(process.argv[3])", NM, out + '/atlas.png', out + '/pack.webp', '30'], check=True); shutil.move(out + '/pack.webp', dst + '/%s.webp' % SET); st['webp'] = os.path.getsize(dst + '/%s.webp' % SET)
    st['tris'] = tr; st['total_s'] = round(time.time() - t0); json.dump(st, open(out + '/stats.json', 'w'), indent=1); print(json.dumps(st))
build()
