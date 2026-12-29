"""hero.py - "the rookie": egg-thrower of a space programme run by hens. Mesh, bake, rig and all clips.
  $PY art/blender/hero.py 1024 16            draft (model + bake + clips + pack)
  $PY art/blender/hero.py 1024 64            final
  $PY art/blender/hero.py --clips            only rewrite the clips into the last baked mesh (seconds)
  $PY art/blender/hero.py --face             only redraw the expression sheet
Everything is modelled in metres (hero 1.92 tall); K scales it to game units (5.2) on export.
Animations are computed here as matrices and written straight into the GLB, so key times are exact milliseconds.

RECOLOUR (skin tone, hair): the atlas alpha marks the texels: 250 = skin, 240 = hair, 255 = everything else. Load hero.webp into a canvas once,
for each marked pixel do  rgb = clamp(rgb * wanted / base)  with base skin #ffcfa6 and base hair #8a4326, set alpha to 255 and use the canvas as the texture."""
import sys, os, json, time, math, struct, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from toy import *
from mathutils import Euler, Quaternion
from mathutils.bvhtree import BVHTree
OUT = os.path.join(HERE, '..', 'build', 'hero'); ASSETS = os.path.join(HERE, '..', '..', 'assets'); os.makedirs(OUT, exist_ok=True)
nums = [int(a) for a in sys.argv[1:] if a.isdigit()]; SIZE = nums[0] if nums else 1024; SPP = nums[1] if len(nums) > 1 else 16
NM = os.environ.get('NM', '/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/node_modules')
V = np.array; T0 = time.time(); stats = {}
K = 5.2 / 1.92

# ================================================================= skeleton landmarks (left side, x > 0 = the hero's left)
SH, EL, WR, GR = V((.335, .0, 1.035)), V((.425, .02, .775)), V((.490, -.012, .505)), V((.515, -.02, .372))
HI, KN, AN = V((.128, 0, .600)), V((.148, -.012, .405)), V((.160, .02, .200)); BR = .056; NECK = V((0, .01, 1.135))
BONES = [('root', None, (0, 0, 0), (0, 0, .2)), ('hips', 'root', (0, 0, .62), (0, 0, .74)), ('spine', 'hips', (0, 0, .74), (0, 0, .90)), ('chest', 'spine', (0, 0, .90), (0, 0, 1.10)), ('head', 'chest', tuple(NECK), (0, .01, 1.45)),
         ('headTop', 'head', (0, 0, 1.915), (0, 0, 2.02)), ('back', 'chest', (0, .30, 1.0), (0, .30, 1.12)), ('bar', 'root', (0, GR[1], GR[2]), (0, GR[1], GR[2] + .2))]
SC = [V(p) for p in ((.17, .13, 1.135), (.33, .33, 1.135), (.50, .52, 1.045), (.64, .72, .94))]
BONES += [('scarf%d' % (i + 1), 'chest' if i == 0 else 'scarf%d' % i, tuple(SC[i]), tuple(SC[i + 1])) for i in range(3)]
FR = BR + .034                                                       # radius of the finger path round a bar
def fpt(th, r=FR): return V((GR[0], GR[1] - math.cos(th) * r, GR[2] - math.sin(th) * r))    # 0 = front of the bar, 90 deg = under it, 180 = behind
K1, K2 = math.radians(28), math.radians(128)
for s, q in (('L', 1), ('R', -1)):
    m = lambda p: (float(p[0] * q), float(p[1]), float(p[2]))
    BONES += [('upperArm.' + s, 'chest', m(SH), m(EL)), ('bicep.' + s, 'upperArm.' + s, m(SH), m(EL)), ('foreArm.' + s, 'upperArm.' + s, m(EL), m(WR)), ('fore.' + s, 'foreArm.' + s, m(EL), m(WR)), ('hand.' + s, 'foreArm.' + s, m(WR), m(GR)),
              ('fing.' + s, 'hand.' + s, m(fpt(K1)), m(fpt(K2))), ('tip.' + s, 'fing.' + s, m(fpt(K2)), m(fpt(K2) + V((0, 0, .06)))), ('thumb.' + s, 'hand.' + s, m(V((GR[0] - .09, GR[1] - .045, GR[2] + .065))), m(V((GR[0] - .14, GR[1], GR[2] + .065)))),
              ('thigh.' + s, 'hips', m(HI), m(KN)), ('shin.' + s, 'thigh.' + s, m(KN), m(AN)), ('foot.' + s, 'shin.' + s, m(AN), m(AN + V((0, -.18, -.08))))]
PAR = {n: p for n, p, _, _ in BONES}; ORDER = [b[0] for b in BONES]

g = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
lerp = lambda a, b, t: tuple(V(a) + (V(b) - V(a)) * t)
along = lambda a, b, P: ((P - a) @ (b - a)) / ((b - a) @ (b - a))
INDIGO, INDIGO2, CREAM, SCARF, SCARF2, YOLK, YOLK2, TEAL, BRASS, SKIN, SKIN2, HAIR = '#2b3a9e', '#4d63d6', '#fff0d2', '#ff4b2e', '#c4202c', '#ffb81c', '#f08a12', '#18bfae', '#e8a22a', '#ffcfa6', '#f08f6c', '#8a4326'

# ================================================================= mesh helpers
def grid(name, P, closed_u=True, closed_v=False, cap=False):
    """Quad sheet from P[i][j] (i = v rows, j = u columns) with one UV strip."""
    P = np.asarray(P, float); nv, nu = P.shape[:2]; bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in P]; ul = bm.loops.layers.uv.new('UVMap')
    du = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); circ = du.sum(1).max(); dv = np.linalg.norm(np.roll(P, -1, 0) - P, axis=2).mean(1); vv = np.r_[0, np.cumsum(dv)]
    for i in range(nv if closed_v else nv - 1):
        for j in range(nu if closed_u else nu - 1):
            i2, j2 = (i + 1) % nv, (j + 1) % nu; f = bm.faces.new([vs[i][j], vs[i][j2], vs[i2][j2], vs[i2][j]]); f.smooth = True
            for l, (a, b) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))): l[ul].uv = (a / nu * circ, vv[b])
    if cap: 
        for r in (vs[0], vs[-1]): bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)

def torus(name, c, a, b, ra, rz, seg=22, ms=9, n=2.0, tilt=0, wob=None):
    """Fat ring round Z. a, b = ring half-axes, ra/rz = roll thickness sideways / upwards."""
    P = []
    for i in range(ms):
        t = 2 * math.pi * i / ms; r = []
        for j in range(seg):
            q = 2 * math.pi * j / seg; cx, sy = math.sin(q), -math.cos(q); e = (abs(cx) ** n + abs(sy) ** n) ** (-1 / n); w = wob(q) if wob else 1
            r.append((cx * e * (a + ra * w * math.cos(t)), sy * e * (b + ra * w * math.cos(t)), rz * w * math.sin(t) + tilt * sy))
        P.append(r)
    return grid(name, V(P) + V(c), True, True)

def plate(name, pts, depth, w, c, rot=None, seg=2):
    """Bevelled slab cut from a 2D outline in the XZ plane, front face towards -Y."""
    bm = bmesh.new(); vs = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]; f = bm.faces.new(vs); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[x for x in e['geom'] if isinstance(x, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=w, segments=seg, affect='EDGES', profile=.6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation(c) @ (rot.to_4x4() if rot else Matrix())); o = link(me, name); smooth(o); return o

def polyd(P, pts):
    """Distance from each P to a 3D polyline."""
    d = np.full(len(P), 9.)
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b); t = np.clip(((P - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * (b - a), axis=1))
    return d
def sew(P, pts, w=.004, dash=.026):      # dashed stitches along a polyline
    d = np.full(len(P), 9.); s0 = 0; on = np.zeros(len(P))
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b); L = np.linalg.norm(b - a); t = np.clip(((P - a) @ (b - a)) / (L * L), 0, 1); e = np.linalg.norm(P - a - t[:, None] * (b - a), axis=1); m = e < d; d = np.where(m, e, d); on = np.where(m, ((s0 + t * L) / dash % 1) < .62, on); s0 += L
    return (1 - ss(w * .7, w, d)) * on
def noise(P, f, s=0): x, y, z = P.T * f; return (np.sin(x + 1.7 * np.sin(y * .9 + s) + s) + np.sin(y * 1.1 + 1.3 * np.sin(z * 1.2 + 2 * s)) + np.sin(z * .95 + 1.5 * np.sin(x * .8 - s))) / 3

def suv(o, ang=88):
    only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=0.0); bpy.ops.object.mode_set(mode='OBJECT'); return o
def charts(o, key):
    """Unwrap into a few large pieces: key(face centre, normal) names the piece. Fewer seams = fewer split vertices in the file."""
    bm = bmesh.new(); bm.from_mesh(o.data); ks = {f.index: key(f.calc_center_median(), f.normal) for f in bm.faces}
    for e in bm.edges: e.seam = len(e.link_faces) != 2 or ks[e.link_faces[0].index] != ks[e.link_faces[1].index]
    bm.to_mesh(o.data); bm.free(); 
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap'); only(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.0); bpy.ops.object.mode_set(mode='OBJECT'); return o

def trim(o, dead):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if dead(f.calc_center_median(), f.normal)], context='FACES'); bm.to_mesh(o.data); bm.free(); return o
def weld_poles(o):
    """A loft tip has one UV per side; give it a single one (saves about a thousand vertices over the whole hero)."""
    bm = bmesh.new(); bm.from_mesh(o.data); ul = bm.loops.layers.uv[0]
    for v in bm.verts:
        if len(v.link_faces) > 5 and all(len(f.verts) == 3 for f in v.link_faces):
            m = sum((l[ul].uv for l in v.link_loops), Vector((0, 0))) / len(v.link_loops)
            for l in v.link_loops: l[ul].uv = m
    bm.to_mesh(o.data); bm.free()
front = lambda c, n: n.y < -.35

def no_slivers(o, h=.0035):
    """Decimation leaves needle triangles that show as a white scratch: collapse their shortest edge, flip the rest."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    for _ in range(4):
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.verts.ensure_lookup_table(); bad = [f for f in bm.faces if 2 * f.calc_area() / max(e.calc_length() for e in f.edges) < h]
        if not bad: break
        for f in bad:
            if not f.is_valid: continue
            e = min(f.edges, key=lambda e: e.calc_length()); L = max(f.edges, key=lambda e: e.calc_length())
            if e.calc_length() < .018: bmesh.ops.pointmerge(bm, verts=list(e.verts), merge_co=(e.verts[0].co + e.verts[1].co) / 2)
            elif len(L.link_faces) == 2: bmesh.utils.edge_rotate(L)
    print('   slivers left', len(bad)); bm.to_mesh(o.data); bm.free(); return o

ZONE = {}                                     # part name -> 'skin' | 'hair'
def model():
    S = reset(); from mathutils import Vector as Vec
    # ------------------------------------------------------------- weights
    def two(a, b, z, w): return lambda P: (lambda k: {a: k, b: 1 - k})(ss(z - w, z + w, P[:, 2]))
    def trunk(P): c = ss(.82, .98, P[:, 2]); h = 1 - ss(.68, .82, P[:, 2]); return {'chest': c, 'hips': h, 'spine': np.clip(1 - c - h, 0, 1)}
    def pantsw(P):
        x, y, z = P.T; W = trunk(P); leg = 1 - ss(.49, .665, z + .25 * np.clip(.07 - np.abs(x), 0, 1)); sh = 1 - ss(KN[2] - .06, KN[2] + .06, z); l = ss(-.03, .03, x)
        W = {k: v * (1 - leg) for k, v in W.items()}
        for s, q in (('L', l), ('R', 1 - l)): W['thigh.' + s] = leg * (1 - sh) * q; W['shin.' + s] = leg * sh * q
        return W
    def armw(P):
        t = along(SH, EL, P); u = along(EL, WR, P); e = ss(.80, 1.20, t); h = ss(.45, 1.0, u); return {'bicep.L': 1 - e, 'fore.L': e * (1 - h), 'hand.L': e * h}
    # ------------------------------------------------------------- cream tee
    def tee_fold(P, N): x, y, z = P.T; ax = np.abs(x); return np.sin((z - ax * .8) * 75 + 1.6 * np.sin(y * 13)) * g(z, .98, .10) * g(ax, .22, .09) * .006
    def tee(P, N): c = fill(P, CREAM); c = mixc(c, '#f2c795', (1 - ss(.80, 1.0, P[:, 2])) * .45); return mixc(c, '#ffffff', ss(1.0, 1.1, P[:, 2]) * .5)
    Part(loft('tee', [(0, .005, .80, .212, .130, 2.8), (0, .003, .90, .238, .152, 2.8), (0, .003, 1.00, .268, .165, 2.8), (0, .005, 1.07, .235, .145, 2.6), (0, .008, 1.115, .15, .115, 2.3)], seg=18, sub=1, cap=(.2, .4), capn=1), trunk, tee, fold=tee_fold, texel=.7, ao=.35, lit=.5)
    def slv(P, N): return np.sin((z_ := P[:, 2]) * 105 + P[:, 0] * 40 + 2 * np.sin(P[:, 1] * 20)) * g(z_, .97, .045) * .0055
    Part(loft('sleeve', [(.245, .003, 1.035, .085, .098, 2.3), (*lerp(SH, EL, .02), .112, .118, 2.3), (*lerp(SH, EL, .40), .112, .116, 2.4), (*lerp(SH, EL, .62), .114, .117, 2.4)], seg=12, sub=2, cap=(.95, 0), capn=2), 'bicep.L', lambda P, N: mixc(fill(P, CREAM), '#ffffff', ss(.95, 1.1, P[:, 2]) * .5), fold=slv, mirror=True, ao=.3, lit=.35, texel=.85)
    Part(loft('hem', [(*lerp(SH, EL, .57), .117, .120, 2.4), (*lerp(SH, EL, .74), .119, .122, 2.4)], seg=14, sub=1, cap=(.17, .17), capn=1), 'bicep.L', lambda P, N: mixc(fill(P, '#ffe3b0'), '#d99a55', (np.abs(along(SH, EL, P) - .60) < .012) * .7), mirror=True, ao=.35, lit=.35, texel=.85)
    # ------------------------------------------------------------- bare arm with one sticking plaster
    def skin(P, N): return mixc(fill(P, SKIN), SKIN2, (1 - ss(.55, .8, P[:, 2])) * .18)
    ZONE['arm'] = 'skin'
    Part(loft('arm', [(*lerp(SH, EL, .55), .080, .083, 2.2), (*lerp(SH, EL, .85), .078, .081, 2.2), (*lerp(EL, WR, .02), .078, .081, 2.2), (*lerp(EL, WR, .35), .090, .092, 2.3), (*lerp(EL, WR, .68), .086, .088, 2.3), (*WR, .066, .068, 2.3)], seg=12, sub=1, cap=(0, 0)), armw, skin, mirror=True, ao=.45, lit=.3, texel=.9)
    # ------------------------------------------------------------- glove: hanging hand, knuckles forward, fingers wrap UNDER the bar and up behind it
    hx, hy, hz = GR
    def glove(P, N): c = fill(P, YOLK); c = mixc(c, '#ffd65a', ss(.0, .8, -N[:, 1]) * .45); return mixc(c, YOLK2, ss(.2, .9, N[:, 1]) * .35)
    def palmp(P, N):
        c = glove(P, N); f = N[:, 1] < -.25
        for i in range(3): x0 = hx + (-1 + i) * .052; c = mixc(c, '#d9780c', f * (1 - ss(.003, .0055, np.abs(P[:, 0] - x0 - (P[:, 2] - hz) * .12))) * (P[:, 2] > hz - .015) * (P[:, 2] < hz + .075))
        return c
    Part(loft('palm', [(WR[0], WR[1] - .004, WR[2] + .012, .074, .070, 2.4), (hx - .010, WR[1] - .030, WR[2] - .050, .108, .060, 2.7), (hx, hy - FR + .006, hz + .030, .134, .046, 3), (hx, hy - FR + .008, hz - .030, .130, .040, 3)], seg=12, sub=2, cap=(0, .85), capn=1), 'hand.L', palmp, fold=lambda P, N: (N[:, 1] < 0) * g(P[:, 2], hz - .035, .022) * np.maximum(0, np.cos((P[:, 0] - hx) / .066 * 2 * math.pi + math.pi)) * .008, mirror=True, lit=.5, ao=.55)
    def fing(i):
        x = hx + (i - 1.5) * .0655; w = .0325 * (1 - .06 * abs(i - 1)); ks = []; a1 = math.radians(262 - 10 * abs(i - 1.2))
        for j, t in enumerate(np.linspace(math.radians(4), a1, 6)): p = fpt(t, FR + .002 - .004 * j / 5); ks.append((x, p[1], p[2], .0335 * (1.0 + .06 * math.cos(j * 2.5)) * (1 - .10 * j / 5), w * (1 - .08 * j / 5), 2.5))
        return loft('f%d' % i, ks, seg=7, sub=1, cap=(.6, .9), capn=1, ref=(1, 0, 0))
    ang = lambda P: np.arctan2(-(P[:, 2] - hz), -(P[:, 1] - hy)) % (2 * np.pi)
    def fingw(P): a = ang(P); a = np.where(a > 5.3, 0, a); t = ss(K2 - .35, K2 + .35, a); b = ss(K1 - .3, K1 + .3, a); return {'hand.L': 1 - b, 'fing.L': b * (1 - t), 'tip.L': b * t}
    def fingp(P, N):
        c = fill(P, YOLK); a = ang(P); r = np.hypot(P[:, 1] - hy, P[:, 2] - hz); c = mixc(c, '#ffd65a', ss(FR, FR + .03, r) * .4); c = mixc(c, YOLK2, (1 - ss(FR - .03, FR, r)) * .35)
        for q in (K1 + .35, K2): c = mixc(c, '#d9780c', (1 - ss(.03, .06, np.abs(a - q))) * ss(FR - .01, FR + .01, r) * .55)
        return c
    Part(join('fingers', [fing(i) for i in range(4)]), fingw, fingp, mirror=True, texel=.9, lit=.5, ao=.55)
    Part(loft('thumb', [(hx - .070, hy - .060, hz + .085, .036, .040, 2.4), (hx - .112, hy - .036, hz + .078, .040, .042, 2.4), (hx - .130, hy + .014, hz + .066, .038, .039, 2.4), (hx - .112, hy + .062, hz + .050, .034, .035, 2.4), (hx - .075, hy + .088, hz + .040, .030, .032, 2.4)], seg=8, sub=1, cap=(.7, .9), capn=1, ref=(0, 0, 1)), 'thumb.L', glove, mirror=True, lit=.5, ao=.55, texel=.9)
    def cuffp(P, N): t = along(EL, WR, P); c = fill(P, YOLK2); c = mixc(c, YOLK, ss(.72, .95, t)); c = mixc(c, INDIGO, (1 - ss(.63, .645, t))); return mixc(c, CREAM, (np.abs(t - .70) < .011) * ((np.arctan2(P[:, 1], P[:, 0] - WR[0]) * 2.4 % 1) < .6))
    Part(loft('cuff', [(*lerp(EL, WR, .56), .113, .115, 2.3), (*lerp(EL, WR, .70), .108, .110, 2.3), (*lerp(EL, WR, .90), .091, .092, 2.3), (*lerp(EL, WR, 1.03), .080, .080, 2.3)], seg=14, sub=1, cap=(.16, 0), capn=1), lambda P: (lambda k: {'hand.L': k, 'fore.L': 1 - k})(ss(.60, 1.0, along(EL, WR, P))), cuffp, fold=lambda P, N: g(along(EL, WR, P), .97, .05) * -.008, mirror=True, lit=.45, ao=.7)
    # ------------------------------------------------------------- indigo dungarees: trousers, waist and bib melted into ONE skin (no trouser seam)
    legs = []
    for s in (1, -1): legs.append(loft('leg', [(s * .118, .003, .70, .118, .148, 2.5), (s * .128, 0, .58, .130, .150, 2.5), (s * .143, -.004, .44, .131, .142, 2.4), (s * .152, .008, .392, .142, .146, 2.3), (s * .156, .016, .340, .112, .116, 2.2), (s * .157, .018, .26, .092, .096, 2.2)], seg=24, sub=3, cap=(.3, .3)))
    wa = loft('waist', [(0, .004, .60, .240, .165, 2.6), (0, .000, .69, .282, .196, 2.6), (0, -.002, .80, .284, .202, 2.6), (0, .002, .91, .270, .190, 2.7), (0, .004, 1.02, .274, .184, 2.8), (0, .004, 1.10, .262, .176, 2.7)], seg=48, sub=5, cap=(.4, .05))
    def cutter(pts, y): c = plate('c', pts, .5, .004, (0, y, 0), seg=1); return c
    cut(wa, [cutter([(-.6, .845), (-.265, .845), (-.205, .875), (-.170, .965), (-.150, 1.010), (-.06, 1.003), (.06, 1.006), (.152, 1.022), (.172, .965), (.205, .875), (.265, .848), (.6, .845), (.6, 1.4), (-.6, 1.4)], -.25), cutter([(-.6, .845), (-.19, .85), (-.12, .90), (-.09, .955), (.09, .955), (.12, .90), (.19, .85), (.6, .845), (.6, 1.4), (-.6, 1.4)], .25)])
    lo, hi = fuse('pants', legs + [wa], voxel=.0105, smooth_it=5, tris=1240)
    def pants_fold(P, N):
        x, y, z = P.T; a = np.arctan2(y, np.abs(x) - .145)
        return np.sin(z * 105 + 2.2 * np.sin(a * 2 + 1 + np.sign(x))) * g(z, .400, .035) * .0095 + np.sin(z * 80 + 2 * np.sin(a + .6 * np.sign(x))) * g(z, .44, .05) * .006 * (1 - knee(P)) + np.sin((z + .55 * np.abs(x)) * 62) * g(z, .585, .05) * .0045 + knee(P) * .007
    def knee(P): x, y, z = P.T; q = np.maximum(np.abs((x - .155) * .97 + (z - .445) * .22) / .070, np.abs((z - .445) * .97 - (x - .155) * .22) / .066); return (y < 0) * (1 - ss(.90, 1.02, q))
    KP = lambda s: [V((.155 + (u * .97 - w * .22) * s, -.146, .445 + (w * .97 + u * .22) * s)) for u, w in ((-.07, -.066), (.07, -.066), (.07, .066), (-.07, .066), (-.07, -.066))]
    def flat(P): Q = P.copy(); Q[:, 1] = 0; return Q
    def pants(P, N):
        x, y, z = P.T; c = fill(P, INDIGO); c = mixc(c, INDIGO2, ss(.30, .95, z) * .38 + .10 * noise(P, 26)); c = mixc(c, '#1d2470', (1 - ss(.24, .36, z)) * .5)
        c = mixc(c, INDIGO2, g(z, .52, .05) * (y < -.05) * .35)
        k = knee(P); c = mixc(c, TEAL, k); c = mixc(c, '#0f8f86', k * ((np.abs((x * .9 + z * .5) * 46 % 1 - .5) > .40)) * .45); kp = [V((p[0], 0, p[2])) for p in KP(.80)]; c = mixc(c, CREAM, k * sew(flat(P), kp, .0065, .030))
        f = (y < -.05); top = np.interp(x, [-.205, -.170, -.150, -.06, .06, .152, .172, .205], [.875, .965, 1.010, 1.003, 1.006, 1.022, .965, .875]); inb = f * (np.abs(x) < .21)
        c = mixc(c, INDIGO2, inb * (1 - ss(.018, .024, np.abs(top - .024 - z))) * .55 * (z > .86)); c = mixc(c, '#ffc45e', inb * (1 - ss(.0022, .0038, np.abs(top - .036 - z))) * ((x * 38 % 1) < .62) * (z > .86) * .95)
        c = mixc(c, '#ffc45e', (1 - ss(.0025, .0042, np.abs(z - .748))) * (z < .8) * ((np.arctan2(y, x) * 9 % 1) < .62) * .8)   # waist seam
        c = mixc(c, '#1d2470', (1 - ss(.003, .007, np.abs(z - .757))) * .7)
        s = (np.abs(np.abs(x) - .280) * 1 < .02) * (np.abs(y - .004) < .0045) * (z < .72); return mixc(c, '#1d2470', s * .7)
    no_slivers(lo); trim(lo, lambda c, n: c.z < .285 or (n.z > .85 and c.z > .8 and abs(c.x) < .15 and abs(c.y) < .08)); charts(lo, lambda c, n: c.y < .004); displace(hi, pants_fold); Part(lo, pantsw, pants, hi=hi, texel=1.0, ao=lambda P: 1 - .45 * g(P[:, 2], .55, .06))
    # bib pocket with a shell-crack lip, and a mission patch (an egg in orbit)
    def bend(o, a=.276, b=.186, off=0):          # wrap a flat plate round the belly
        for v in o.data.vertices: x = v.co.x; z = v.co.z; b = float(np.interp(z, [.70, .80, .91, 1.02], [.198, .204, .189, .181])); v.co.y += .186 - b * (max(0, 1 - abs(x / a) ** 2.7)) ** (1 / 2.7)
        o.data.update(); return o
    zz = [(-.098, .895), (-.074, .880), (-.050, .899), (-.024, .882), (0, .901), (.026, .883), (.052, .900), (.076, .881), (.100, .898)]
    pk = bend(plate('pocket', [(-.086, .765), (.088, .762), (.100, .778)] + zz[::-1] + [(-.098, .782)], .030, .007, (0, -.190, 0), seg=1))
    def pocketp(P, N): x, y, z = P.T; c = mixc(fill(P, INDIGO2), INDIGO, (1 - ss(.76, .86, z)) * .7); l = np.interp(x, [p[0] for p in zz], [p[1] for p in zz]); c = mixc(c, CREAM, ss(l - .019, l - .016, z)); return mixc(c, '#ffc45e', (1 - ss(.0022, .0038, np.abs(z - .782))) * ((x * 38 % 1) < .6))
    Part(charts(pk, front), trunk, pocketp, texel=1.1)
    def egg2(u, v, r): return np.sqrt((u / (r * (.80 - .16 * np.clip(v / r, -1, 1)))) ** 2 + (v / r) ** 2)
    ba = bend(plate('badge', [(math.cos(t) * .052, math.sin(t) * .052) for t in np.linspace(0, 2 * math.pi, 19)[:-1]], .022, .006, (-.004, -.192, .948), seg=1))
    def badgep(P, N):
        u, v = P[:, 0] + .004, P[:, 2] - .948; r = np.hypot(u, v); c = fill(P, '#ffb81c'); c = mixc(c, '#221a66', 1 - ss(.040, .042, r)); ca, sa = math.cos(-.5), math.sin(-.5); p, q = u * ca - v * sa, u * sa + v * ca; o = np.abs(np.hypot(p / .038, q / .013) - 1)
        c = mixc(c, TEAL, (1 - ss(.16, .24, o)) * (r < .040)); e = egg2(u, v, .024); c = mixc(c, CREAM, 1 - ss(.94, 1.04, e)); c = mixc(c, '#e08a4a', (e < .95) * (1 - ss(.0014, .0028, np.abs(v - .002 - np.abs((u * 110 % 1) - .5) * .008))))
        return mixc(c, TEAL, (1 - ss(.16, .24, o)) * (r < .040) * (q < 0))
    Part(charts(ba, front), 'chest', badgep, texel=1.9)
    # one strap up (over the hero's left shoulder), one strap down
    def denim(P, N): return mixc(fill(P, INDIGO), INDIGO2, ss(.6, 1.1, P[:, 2]) * .5)
    Part(loft('strapUp', [(.112, -.198, .962, .036, .013, 3), (.116, -.193, 1.03, .036, .013, 3), (.122, -.150, 1.10, .036, .013, 3), (.128, -.03, 1.155, .036, .013, 3), (.120, .10, 1.12, .036, .013, 3), (.105, .175, 1.02, .036, .013, 3), (.09, .200, .93, .036, .013, 3)], seg=8, sub=1, cap=(.6, .6), capn=1, ref=(0, -.6, 1)), 'chest', denim, ao=.6)
    Part(loft('strapDown', [(-.075, .190, .925, .034, .012, 3), (-.160, .225, .845, .034, .012, 3), (-.255, .185, .765, .034, .012, 3), (-.318, .085, .690, .034, .012, 3), (-.325, -.015, .635, .034, .012, 3), (-.305, -.095, .580, .034, .012, 3)], seg=8, sub=1, cap=(.6, .6), capn=1, ref=(-.6, .5, .5)), 'hips', denim, ao=.6)
    def brassp(P, N): return mixc(fill(P, BRASS), '#fff0a8', ss(.2, .9, N[:, 2]) * .6)
    clip_ = plate('clip', [(-.040, -.034), (.040, -.034), (.044, .030), (-.044, .030)], .024, .008, (-.302, -.112, .556), Euler((-.35, .12, -1.05)).to_matrix())
    Part(join('brass', [charts(clip_, lambda c, n: n.x < -.2), ball('btn', (.112, -.222, .985), (.026, .014, .026), 2.2, seg=8, rings=3), ball('btn2', (-.122, -.200, .985), (.026, .014, .026), 2.2, seg=8, rings=3)]), lambda P: {'hips': (P[:, 2] < .8) * 1., 'chest': (P[:, 2] >= .8) * 1.}, brassp)
    # ------------------------------------------------------------- fat moon boots
    def bootshape(vx):
        b = [loft('shaft', [(.160, .024, .325, .138, .142, 2.2), (.161, .022, .25, .146, .152, 2.2), (.162, .012, .16, .142, .152, 2.3), (.163, .0, .10, .130, .146, 2.4)], seg=22, sub=3, cap=(.25, .6)), loft('toe', [(.163, .09, .108, .114, .085, 2.5), (.164, -.05, .114, .134, .096, 2.5), (.168, -.17, .108, .146, .093, 2.5), (.170, -.245, .096, .128, .074, 2.4)], seg=22, sub=3, cap=(1, .95), ref=(0, 0, -1))]
        return fuse('boot', b, voxel=vx, smooth_it=5, tris=430)
    lo, hi = bootshape(.0095); 
    lo.data.transform(Matrix.Translation((0, 0, 0)))
    band = lambda P: np.abs((P[:, 1] + .128) * .80 + (P[:, 2] - .225) * .60) + .2 * (P[:, 2] < .075)
    bootw = lambda P: (lambda k: {'foot.L': 1 - k, 'shin.L': k})(ss(.14, .30, P[:, 2]) * .85)
    def boot_fold(P, N):
        x, y, z = P.T; up = ss(.15, .19, z); s = np.abs(np.sin((z - .195) / .062 * math.pi)); f = 1 - up; a = np.abs(np.sin((y + .045) / .088 * math.pi)); return up * (np.sqrt(s) - .75) * .024 * (z < .33) + f * (z > .07) * (np.sqrt(a) - .8) * .014 * (y > -.22) + (1 - ss(.026, .032, band(P))) * .010
    def boot(P, N):
        x, y, z = P.T; c = fill(P, '#f1ecf7'); c = mixc(c, '#cfc3ea', (1 - ss(.05, .20, z)) * .45); toe = 1 - ss(-.168, -.160, y - .12 * (z - .1)); c = mixc(c, SCARF, toe); c = mixc(c, '#ff8a5e', toe * ss(.10, .17, z) * .6)
        up = ss(.15, .19, z); gr = 1 - np.abs(np.sin((z - .195) / .062 * math.pi)) ** .5; c = mixc(c, '#a99bd0', up * gr * .55 * (z < .31)); gy = 1 - np.abs(np.sin((y + .045) / .088 * math.pi)) ** .5; c = mixc(c, '#a99bd0', (1 - up) * gy * .5 * (y > -.14)); q = band(P); c = mixc(c, '#8d7cc0', (1 - ss(.030, .046, q)) * .5); c = mixc(c, INDIGO, 1 - ss(.026, .030, q)); return mixc(c, '#ffc45e', (1 - ss(.0025, .0045, np.abs(q - .018))) * (((np.abs(x - .163) - y * .3 + z * .7) * 34 % 1) < .6) * .9)
    no_slivers(lo); trim(lo, lambda c, n: (n.z > .8 and c.z > .29) or (n.z < -.8 and c.z < .06)); charts(lo, lambda c, n: c.x > .163); displace(hi, boot_fold); Part(lo, bootw, boot, hi=hi, mirror=True, texel=.95, ao=.7)
    Part(torus('boottop', (.160, .024, .335), .126, .130, .030, .034, seg=13, ms=4), 'shin.L', lambda P, N: mixc(fill(P, TEAL), '#6fe8d8', ss(.3, 1, N[:, 2]) * .6), fold=lambda P, N: np.sin(np.arctan2(P[:, 1] - .02, P[:, 0] - .160) * 18) * .0022, mirror=True, texel=.8)
    def solef(P, N): x, y, z = P.T; side = np.abs(N[:, 2]) < .7; return -1.0 * (np.abs((y * 15.5) % 1 - .5) > .33) * (z < .040) * side * .010
    def solep(P, N): x, y, z = P.T; c = fill(P, '#4a3f9a'); c = mixc(c, '#2a2168', (1 - ss(.036, .042, z))); return mixc(c, '#c9f6ef', (np.abs(z - .058) < .006) * (np.abs(N[:, 2]) < .8) * 1.)
    Part(loft('sole', [(.163, .120, .042, .108, .042, 3.6), (.163, .02, .042, .132, .042, 3.6), (.168, -.14, .042, .156, .042, 3.6), (.170, -.245, .045, .136, .042, 3.4)], seg=14, sub=1, cap=(1.4, 1.7), capn=2, ref=(0, 0, 1)), 'foot.L', solep, fold=solef, mirror=True)
    Part(charts(plate('buckle', [(-.044, -.036), (.044, -.036), (.048, .036), (-.048, .036)], .036, .010, (.163, -.146, .232), Euler((-.92, 0, 0)).to_matrix(), seg=1), lambda c, n: n.z - n.y > .4), bootw, lambda P, N: mixc(mixc(fill(P, BRASS), '#fff0a8', ss(.2, .9, N[:, 2]) * .6), '#a85a18', (np.abs(P[:, 0] - .163) < .026) * (np.abs(P[:, 1] + .160) < .012) * 1.), mirror=True)
    # ------------------------------------------------------------- head
    hd = loft('head', [(0, -.002, 1.185, .185, .165, 2.3), (0, -.004, 1.245, .283, .252, 2.45), (0, -.006, 1.335, .331, .293, 2.6), (0, -.006, 1.440, .338, .300, 2.7), (0, -.002, 1.560, .318, .284, 2.6), (0, .0, 1.680, .23, .21, 2.4)], seg=24, sub=2, cap=(.42, .6), capn=2)
    FRE = [(-.222, 1.338), (-.246, 1.322), (-.226, 1.306), (-.205, 1.320), (.220, 1.336), (.245, 1.320), (.224, 1.304)]
    def headp(P, N):
        x, y, z = P.T; c = fill(P, SKIN); c = mixc(c, '#ffd9b6', ss(1.36, 1.52, z) * .5); c = mixc(c, SKIN2, (1 - ss(1.16, 1.28, z)) * .30); d = np.hypot(np.abs(x) - .205, (z - 1.300) * 1.2); c = mixc(c, '#ff7a63', (y < 0) * (1 - ss(.015, .070, d)) * .62)
        for a, b in FRE: c = mixc(c, '#c9663f', (y < 0) * (1 - ss(.0042, .0070, np.hypot(x - a, (z - b) * 1.1))) * .85)
        return c
    ZONE['head'] = ZONE['nose'] = ZONE['ear'] = 'skin'
    Part(hd, 'head', headp, texel=1.25, ao=.20, lit=.10)
    Part(ball('nose', (.0, -.312, 1.350), (.040, .036, .032), 2.1, seg=10, rings=5), 'head', lambda P, N: mixc(mixc(fill(P, '#ffb183'), '#f77f5c', (1 - ss(1.323, 1.353, P[:, 2])) * .7), '#ffe2c4', ss(.45, .95, N[:, 2]) * .5), ao=.35, texel=1)
    Part(ball('ear', (.338, .030, 1.392), (.040, .055, .072), 2.2, seg=10, rings=5), 'head', lambda P, N: mixc(fill(P, SKIN), SKIN2, (1 - ss(.014, .040, np.hypot(P[:, 1] - .015, P[:, 2] - 1.394))) * .85), mirror=True, ao=.5)
    # ------------------------------------------------------------- hair: nape, side locks and the tuft through the crack
    def hair(P, N):
        x, y, z = P.T; c = fill(P, HAIR); c = mixc(c, '#b8623a', ss(1.88, 2.12, z) * .75); s = np.sin(x * 62 + 9 * np.sin(y * 9 + z * 5) + y * 38); c = mixc(c, '#c9733f', ss(.55, 1, s) * .38); return mixc(c, '#5e2718', ss(.6, 1, -s) * .35)
    for n in ('hairback', 'locks', 'tuft'): ZONE[n] = 'hair'
    Part(ball('hairback', (0, .055, 1.425), (.352, .283, .165), 2.6, seg=22, rings=8), 'head', hair, texel=.85, ao=.8)
    def lock(n, a, b, c, w, d, ref=(0, .35, 1), seg=7, sub=1): return loft(n, [(*a, w * .8, d * .85, 2.3), (*lerp(a, b, .55), w, d, 2.4), (*b, w * .95, d * .92, 2.3), (*lerp(b, c, .55), w * .62, d * .66, 2.2), (*c, w * .16, d * .2, 2)], seg=seg, sub=sub, cap=(.8, 1), capn=1, ref=ref)
    Part(join('locks', [lock('l0', (.325, -.075, 1.50), (.352, -.100, 1.40), (.330, -.135, 1.315), .050, .030, (1, -.3, 0)), lock('l1', (-.325, -.075, 1.50), (-.352, -.100, 1.40), (-.330, -.135, 1.315), .050, .030, (-1, -.3, 0)),
                        lock('n0', (.17, .27, 1.38), (.18, .325, 1.29), (.225, .345, 1.21), .075, .042, (0, 1, .3)), lock('n1', (0, .29, 1.38), (0, .345, 1.28), (-.02, .365, 1.185), .080, .044, (0, 1, .3)), lock('n2', (-.17, .27, 1.38), (-.185, .32, 1.29), (-.225, .345, 1.215), .072, .042, (0, 1, .3))]), 'head', hair, texel=.8, ao=.8)
    TX, TY = -.035, -.010
    def curl(n, pts, w, d, ref): return loft(n, [(TX + x, TY + y, z, w * a, d * a, 2.1) for (x, y, z), a in zip(pts, (.66, .95, 1.0, .84, .58, .26))], seg=8, sub=2, cap=(.5, 1.1), capn=1, ref=ref)
    Part(join('tuft', [curl('t0', [(-.04, .0, 1.83), (-.095, -.005, 1.95), (-.07, -.01, 2.065), (.035, -.02, 2.135), (.165, -.03, 2.115), (.265, -.035, 2.02)], .100, .080, (0, 1, 0)),
                       curl('t1', [(.0, -.05, 1.83), (-.03, -.075, 1.92), (.0, -.095, 1.995), (.08, -.11, 2.03), (.165, -.115, 1.99), (.225, -.115, 1.915)], .074, .058, (.2, 1, 0)),
                       curl('t2', [(-.055, .03, 1.83), (-.125, .04, 1.91), (-.180, .045, 1.985), (-.205, .05, 2.06), (-.195, .05, 2.12), (-.165, .05, 2.165)], .058, .048, (.2, 1, 0)),
                       curl('t3', [(.03, .05, 1.83), (.02, .085, 1.92), (.05, .11, 1.995), (.125, .12, 2.02), (.205, .125, 1.98), (.260, .12, 1.905)], .070, .056, (-.2, 1, 0))]), 'head', hair, texel=.95, ao=.5)
    # ------------------------------------------------------------- helmet: top half of a giant egg, zigzag rim, real thickness, a hole and cracks
    HA, HB, HH, HZ = .408, .388, .418, 1.500
    def surf(th, ph, off=0):
        r = math.cos(ph) * (1 - .075 * math.sin(max(ph, 0))); return V(((HA + off) * math.sin(th) * r, -(HB + off) * math.cos(th) * r + .012, HZ + (HH + off) * math.sin(ph)))
    TEETH = 12; amp = [.80, 1.15, .75, 1.2, .9, 1.1, .8, 1.15, 1.0, 1.25, .8, 1.05]; hi_ = [1.0, .7, 1.25, .8, 1.1, .8, 1.0, .75, 1.2, .9, 2.0, .8]
    def rimz(th):
        u = (th / (2 * math.pi) * TEETH) % TEETH; i = int(u); f = u - i; v = 1 - abs(2 * f - 1); base = 1.478 + .078 * math.cos(th) - .014 * math.cos(2 * th); h = lerpf(hi_[i], hi_[(i + (1 if f > .5 else -1)) % TEETH], 0) if v > 0 else 0; pk = (hi_[(i - 1) % TEETH] if f < .5 else hi_[i]); return base + (1 - v) * .046 * pk - v * .050 * amp[i] 
    lerpf = lambda a, b, t: a + (b - a) * t
    def helm(seg, r1, r2, tk=.036):
        th = [2 * math.pi * j / seg for j in range(seg)]; ph = [math.asin(max(-.6, (rimz(t) - HZ) / HH)) for t in th]; R = []; top = math.pi / 2 * .93
        e = lambda s: s ** .9; fl = lambda s: .042 * max(0, 1 - s * 1.7) ** 1.6                    # the broken rim flares out, so the points show in the outline
        for i in range(r1 + 1): R.append([surf(t, p + (top - p) * (1 - e(i / r1)) , fl(i / r1) + .006 * g(i / r1, 1, .12)) for t, p in zip(th, ph)])
        for i in ((1, 2, 3) if r1 > 10 else (2,)): q = i / 4 * math.pi; R.append([(surf(t, p, fl(0) + .006 - tk / 2 + tk / 2 * math.cos(q)) - V((0, 0, .013 * math.sin(q)))) for t, p in zip(th, ph)])
        for i in range(r2 + 1): R.append([surf(t, p + (top - p) * e(i / r2), fl(i / r2) - tk) for t, p in zip(th, ph)])
        return grid('helmet', R, True, False, cap=True)
    HOLE = [(-.175, .040), (-.110, .085), (-.095, .140), (-.020, .110), (.045, .150), (.060, .080), (.135, .055), (.090, -.005), (.120, -.075), (.040, -.075), (-.010, -.150), (-.050, -.085), (-.125, -.100), (-.110, -.030)]
    def holecut(): bm = bmesh.new(); vs = [bm.verts.new((TX + x, TY + y, 1.72)) for x, y in HOLE]; f = bm.faces.new(vs); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, .4), verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('hc'); bm.to_mesh(me); bm.free(); return link(me, 'hc')
    def on(th, z): return surf(math.radians(th), math.asin((z - HZ) / HH), .0)
    CR = [[on(-38, 1.80), on(-50, 1.765), on(-40, 1.725), on(-60, 1.690), on(-52, 1.645), on(-68, 1.600), on(-60, 1.555)], [on(-50, 1.765), on(-68, 1.76), on(-76, 1.725)], [on(75, 1.82), on(62, 1.785), on(76, 1.745), on(58, 1.70), on(70, 1.66), on(61, 1.62)], [on(62, 1.785), on(48, 1.765), on(42, 1.785)], [on(180, 1.80), on(196, 1.755), on(178, 1.710), on(200, 1.655), on(188, 1.61), on(208, 1.555)], [on(178, 1.710), on(162, 1.69), on(152, 1.65)], [on(-128, 1.52), on(-118, 1.56), on(-130, 1.60), on(-120, 1.645)]]
    def crackd(P): return np.min([polyd(P, c) for c in CR], 0)
    SP = [V(surf(a, b)) for a, b in zip(np.random.default_rng(5).uniform(0, 6.28, 30), np.random.default_rng(6).uniform(.02, 1.2, 30))]; SR = np.random.default_rng(7).uniform(.009, .021, 30)
    def helmp(P, N):
        x, y, z = P.T; c = fill(P, '#ffefd0'); c = mixc(c, '#f8d3a0', (1 - ss(1.42, 1.60, z)) * .50); c = mixc(c, '#fff9ec', ss(1.66, 1.88, z) * .8)
        for p, r in zip(SP, SR): d = np.linalg.norm((P - p) * V((1, 1, .8)), axis=1); c = mixc(c, '#dca66c', (1 - ss(r * .75, r, d)) * .75)
        d = crackd(P); c = mixc(c, '#e2b27c', (1 - ss(.006, .016, d)) * .55); c = mixc(c, '#8a5536', 1 - ss(.0045, .0075, d))
        rr = np.sqrt((x / HA) ** 2 + ((y - .012) / HB) ** 2 + ((z - HZ) / HH) ** 2); inner = 1 - ss(.955, .985, rr); c = mixc(c, '#e6b98a', inner * .8)      # broken edge shows the thick inside
        return c
    lo = cut(helm(48, 5, 1), [holecut()]); hi = cut(helm(192, 24, 8), [holecut()]); bevel(hi, .005, 2, 40)
    charts(lo, lambda c, n: (n.dot(Vec(((c.x) / HA ** 2, (c.y - .012) / HB ** 2, (c.z - HZ) / HH ** 2)).normalized()) > .55, c.y < 0))
    bmn = bmesh.new(); bmn.from_mesh(lo.data)
    for e in bmn.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(46))
    bmn.to_mesh(lo.data); bmn.free()
    Part(lo, 'head', helmp, hi=hi, fold=lambda P, N: -(1 - ss(.001, .009, crackd(P))) * .007, texel=1.05, ao=.5, lit=.6)
    # a strip of teal farm tape over the worst crack
    tp = grid('tape', [[surf(math.radians(a), math.asin((z + .0009 * (a + 47) - HZ) / HH), o) for a, o in [(-66, .001), (-65, .008), (-57, .009), (-49, .009), (-41, .009), (-34, .008), (-33, .001)]] for z in (1.722, 1.728, 1.752, 1.770, 1.776)], False)
    Part(tp, 'head', lambda P, N: mixc(fill(P, TEAL), '#7ff0df', ((P[:, 0] * 60 + P[:, 2] * 20) % 1 < .22) * .5), uv='keep', ao=.5)
    # ------------------------------------------------------------- brass goggles pushed up on the shell
    def strapz(t): return 1.690 - .075 * (1 - math.cos(t)) / 2
    def bnd(seg, o):  return grid('gstrap', [[surf(t, math.asin((strapz(t) + dz * w - HZ) / HH), o + d) for t in np.linspace(math.radians(24), math.radians(336), seg)] for dz, d in ((-.028, -.004), (-.024, .011), (.024, .011), (.028, -.004)) for w in (1,)], False)
    Part(bnd(22, .0), 'head', lambda P, N: mixc(mixc(fill(P, '#7a3f22'), '#a5602f', ss(.2, .9, N[:, 2]) * .6), '#ffd58a', (np.abs(P[:, 2] - (1.690 - .075 * (1 + (P[:, 1] - .012) / HB) / 2) - .014) < .003) * ((np.arctan2(P[:, 0], P[:, 1]) * 11 % 1) < .55)), uv='keep', texel=.8)
    cups, lens = [], []; ph = math.asin((1.715 - HZ) / HH)
    for s in (1, -1):
        p = surf(math.radians(21.5) * s, ph); n = V((.30 * s, -.88, .42)); n /= np.linalg.norm(n); q = lambda d: tuple(p + n * d)
        cups.append(loft('cup', [(*q(-.035), .090, .090, 2), (*q(.030), .096, .096, 2), (*q(.040), .110, .110, 2), (*q(.066), .110, .110, 2)], seg=14, sub=1, cap=(.0, .16), capn=2, ref=(0, .5, 1))); c = loft('lc', [(*q(.045), .078, .078, 2), (*q(.2), .078, .078, 2)], seg=14, sub=1, cap=(0, 0), ref=(0, .5, 1)); cut(cups[-1], [c])
        cups += [ball('bolt', tuple(p + n * .060 + V((s * .118, 0, .004))), (.022, .022, .022), 2.4, seg=7, rings=3)]
        lens.append(ball('lens', tuple(p + n * .042), (.082, .082, .026), 2, seg=14, rings=5, rot=Vec(n).to_track_quat('Z', 'Y').to_matrix())); lens[-1]['p'] = 0
    cups.append(loft('bridge', [(-.050, -.395, 1.728, .020, .018, 2.4), (0, -.408, 1.742, .020, .018, 2.4), (.050, -.395, 1.728, .020, .018, 2.4)], seg=8, sub=2, cap=(.2, .2), capn=1, ref=(0, 0, 1)))
    LC = [surf(math.radians(21.5) * s, ph) for s in (1, -1)]
    def gogp(P, N): c = fill(P, BRASS); c = mixc(c, '#ffe487', ss(.1, .9, N[:, 2]) * .75); c = mixc(c, '#b5651d', ss(.0, .9, -N[:, 2]) * .65); return c
    Part(join('goggles', cups), 'head', gogp, texel=1.0)
    def lensp(P, N):
        c = fill(P, '#0f5f78'); q = P - V(LC[0]) if False else P; u = np.where(P[:, 0] > 0, P[:, 0] - LC[0][0], P[:, 0] - LC[1][0]); v = P[:, 2] - 1.735; c = mixc(c, '#17b7c4', 1 - ss(-.07, .03, v)); c = mixc(c, '#7ff3e4', (1 - ss(-.075, -.035, v)) * .8)
        d = u * .8 + v * .6; w = -u * .6 + v * .8; c = mixc(c, '#ffffff', (1 - ss(.007, .010, np.abs(w - .012))) * (np.abs(d - .005) < .048) * .9); return mixc(c, '#ffffff', (1 - ss(.0035, .006, np.abs(w + .008))) * (np.abs(d - .005) < .034) * .85)
    Part(join('lenses', lens), 'head', lensp, uv='smart', texel=1.5, ao=.6)
    # ------------------------------------------------------------- long red scarf
    def knit(P, N): return np.sin(np.arctan2(P[:, 0], -P[:, 1]) * 9 + P[:, 2] * 34 + 1.5 * np.sin(P[:, 2] * 20)) * .0060
    def rollp(P, N): x, y, z = P.T; c = fill(P, SCARF); c = mixc(c, '#ff7a4a', ss(.2, .95, N[:, 2]) * .55); c = mixc(c, SCARF2, ss(.05, .9, -N[:, 2]) * .55); s = np.sin(np.arctan2(x, -y) * 9 + z * 34 + 1.5 * np.sin(z * 20)); return mixc(c, SCARF2, ss(.45, 1, -s) * .45)
    Part(torus('scarfroll', (0, .012, 1.105), .205, .178, .066, .058, seg=24, ms=8, n=2.3, tilt=.018, wob=lambda q: 1 + .10 * math.sin(3 * q + 1)), 'chest', rollp, fold=knit, ao=.38, lit=.5)
    Part(torus('scarfroll2', (0, .010, 1.168), .188, .160, .052, .042, seg=22, ms=7, n=2.3, tilt=-.022, wob=lambda q: 1 + .12 * math.sin(2 * q + 4)), lambda P: {'chest': np.full(len(P), .55), 'head': np.full(len(P), .45)}, rollp, fold=knit, ao=.32, lit=.4)
    arc = [np.linalg.norm(SC[i + 1] - SC[i]) for i in range(3)]; AL = np.r_[0, np.cumsum(arc)]
    def sarc(P):
        best = np.full(len(P), 9.); s = np.zeros(len(P))
        for i in range(3): a, b = SC[i], SC[i + 1]; t = ((P - a) @ (b - a)) / arc[i] ** 2; t = np.clip(t, 0 if i else -.5, 1 if i < 2 else 1.6); d = np.linalg.norm(P - a - t[:, None] * (b - a), axis=1); m = d < best; best = np.where(m, d, best); s = np.where(m, AL[i] + t * arc[i], s)
        return s
    def tailw(P): s = sarc(P); a = ss(AL[1] - .07, AL[1] + .07, s); b = ss(AL[2] - .07, AL[2] + .07, s); r = 1 - ss(-.05, .03, s); return {'chest': r, 'scarf1': (1 - a) * (1 - r), 'scarf2': a * (1 - b), 'scarf3': b}
    def tailp(P, N):
        s = sarc(P); c = fill(P, SCARF); c = mixc(c, SCARF2, ss(.3, 1, np.sin(s * 62 + P[:, 2] * 30)) * .40)
        for q in (AL[3] - .175, AL[3] - .105): c = mixc(c, CREAM, 1 - ss(.018, .022, np.abs(s - q)))
        return mixc(c, SCARF2, (s > AL[3] - .012) * .35)
    W_ = [.070, .080, .088, .094, .100, .102]; tp_ = [SC[0], (SC[0] + SC[1]) / 2 + V((0, 0, .02)), SC[1], SC[2] + V((0, 0, .008)), (SC[2] + SC[3]) / 2, SC[3]]
    Part(loft('tail', [(*p, w, .020, 2.6) for p, w in zip(tp_, W_)], seg=8, sub=3, cap=(.5, .4), capn=1, ref=(.62, -.55, .56)), tailw, tailp, fold=lambda P, N: np.sin(sarc(P) * 62 + P[:, 2] * 30) * .004, ao=.3, lit=.4)
    e = SC[3] - SC[2]; e /= np.linalg.norm(e); wd = np.cross(V((.62, -.55, .56)), e); wd /= np.linalg.norm(wd)
    Part(join('tassels', [loft('ts%d' % i, [(*(SC[3] + wd * o * .9), .020, .016, 2), (*(SC[3] + wd * o * 1.02 + e * .055), .028, .021, 2), (*(SC[3] + wd * o * 1.08 + e * .105 + V((0, 0, -.008 * (i % 2)))), .017, .014, 2)], seg=6, sub=1, cap=(.5, .8), capn=1, ref=(.62, -.55, .56)) for i, o in enumerate((-.076, -.026, .026, .076))]), 'scarf3', lambda P, N: mixc(fill(P, CREAM), '#f0b98a', ss(.02, .10, (P - SC[3]) @ e) * .5), ao=.4, lit=.5, texel=.8)
    Part(ball('knot', (.165, .098, 1.135), (.070, .062, .066), 2.3, seg=12, rings=7, rot=Euler((.2, .5, .6)).to_matrix()), 'chest', rollp, fold=lambda P, N: np.sin(P[:, 0] * 110 + P[:, 2] * 60) * .004, ao=.6)
    # ------------------------------------------------------------- wicker egg basket with eggs, straw and one red feather
    BY = .345
    def wz(P): x, y, z = P.T; a = np.arctan2(x, -(y - BY)); return a, (z - .60) / .0365
    def weave(P, N): a, r = wz(P); k = np.sin(a * 13 + math.pi * np.floor(r)); return (np.abs(np.sin(r * math.pi)) ** .6 * (.55 + .45 * k) - .5) * .0165
    def wick(P, N):
        a, r = wz(P); k = np.sin(a * 13 + math.pi * np.floor(r)); h = np.abs(np.sin(r * math.pi)) ** .6 * (.55 + .45 * k); c = fill(P, '#c9853f'); c = mixc(c, '#f3c272', ss(.4, .95, h)); return mixc(c, '#7d4420', (1 - ss(.05, .34, h)) * .85)
    Part(loft('basket', [(0, BY - .005, .590, .165, .125, 2.4), (0, BY, .665, .228, .165, 2.5), (0, BY + .010, .765, .272, .186, 2.5), (0, BY + .008, .880, .258, .174, 2.5), (0, BY + .005, .985, .246, .166, 2.5)], seg=22, sub=2, cap=(.4, .06), capn=1), 'back', wick, fold=weave, texel=1.0)
    Part(torus('rim', (0, BY + .003, 1.000), .232, .154, .032, .032, seg=22, ms=6, n=2.5), 'back', lambda P, N: (lambda s: mixc(mixc(fill(P, '#d9964a'), '#ffd68c', ss(.3, 1, s) * .7), '#7d4420', ss(.55, 1, -s) * .7))(np.sin(np.arctan2(P[:, 0], P[:, 1] - BY) * 22 + (P[:, 2] - 1.0) * 60)), fold=lambda P, N: np.sin(np.arctan2(P[:, 0], P[:, 1] - BY) * 22 + (P[:, 2] - 1.0) * 60) * .005)
    def eggs(P, N): x, y, z = P.T; c = np.where((x > .03)[:, None], hexc('#ffe2ba'), np.where((x < -.085)[:, None], hexc('#8fe0d4'), hexc('#fff6e4'))).astype(np.float32); s = noise(P, 95, 2); return mixc(c, '#c98b56', ss(.52, .60, s) * .6 * (np.abs(x + .03) > .05))
    def eg(n, c, r, e): o = ball(n, (0, 0, 0), (r, r, r * 1.27), 2, seg=10, rings=6); o.data.transform(Matrix.Translation(c) @ Euler(e).to_matrix().to_4x4()); return o
    Part(join('eggs', [eg('e1', (.105, BY - .01, 1.045), .083, (.2, .35, 0)), eg('e2', (-.025, BY + .055, 1.055), .078, (-.25, -.05, 0)), eg('e3', (-.135, BY - .02, 1.03), .076, (.15, -.5, 0))]), 'back', eggs, texel=.8, ao=.45, lit=.5)
    rg = np.random.default_rng(11); st = []
    for i in range(5): a = i / 5 * 6.28 + rg.uniform(-.2, .2); p = V((math.sin(a) * .195, BY - math.cos(a) * .125, 1.0)); q = p + V((math.sin(a) * rg.uniform(.03, .08), -math.cos(a) * rg.uniform(.03, .07), rg.uniform(.02, .06))); st.append(loft('s%d' % i, [(*lerp(p, (0, BY, .99), .3), .012, .010, 2), (*p, .012, .010, 2), (*q, .009, .008, 2)], seg=4, sub=1, cap=(.3, .5), capn=1, ref=(0, .3, 1)))
    Part(join('straw', st), 'back', lambda P, N: mixc(fill(P, '#ffd65a'), '#e09a2a', (1 - ss(.98, 1.05, P[:, 2])) * .7), texel=.6, ao=.6)
    fd = [V((-.175, BY + .05, .98)), V((-.245, BY + .075, 1.16)), V((-.315, BY + .085, 1.34)), V((-.405, BY + .075, 1.52)), V((-.500, BY + .04, 1.635))]
    vane = loft('vane', [(*lerp(fd[1], fd[2], -.25), .012, .010, 2), (*fd[1], .058, .017, 2.1), (*fd[2], .088, .020, 2.1), (*fd[3], .076, .018, 2.1), (*fd[4], .014, .008, 2)], seg=8, sub=3, cap=(.8, .8), capn=1, ref=(.25, -1, .0))
    ax = lambda P: np.interp(P[:, 2], [p[2] for p in fd], [p[0] for p in fd])
    for zc, sd in ((1.235, 1), (1.385, -1), (1.475, 1)): pt = ax(V([[0, 0, zc]]))[0]; o = suv(plate('nt', [(0, .0), (.10 * sd, .055), (.10 * sd, .012)], .2, .002, (pt + .028 * sd, BY + .08, zc), seg=1)); cut(vane, [o])
    quill = loft('quill', [(*p, r, r, 2) for p, r in zip(fd[:4], (.013, .012, .010, .006))], seg=6, sub=2, cap=(.4, .6), capn=1, ref=(0, 1, 0))
    def fea(P, N): d = P[:, 0] - ax(P); c = fill(P, '#f03a2e'); c = mixc(c, '#ff8a5a', ss(1.42, 1.62, P[:, 2]) * .7); c = mixc(c, '#a81830', ss(.3, 1, np.sin((P[:, 2] - np.abs(d) * 1.1) * 190)) * .38); c = mixc(c, '#a81830', (1 - ss(1.10, 1.26, P[:, 2])) * .5); return mixc(c, '#ffe9c4', (1 - ss(.007, .011, np.abs(d))) * (P[:, 2] < 1.56))
    Part(join('feather', [vane, quill]), 'back', fea, texel=1.0, ao=.4)
    # leather shoulder straps of the basket
    Part(loft('bstrap', [(.200, .190, 1.000, .030, .014, 3), (.212, .110, 1.085, .030, .014, 3), (.218, .0, 1.105, .030, .014, 3), (.222, -.115, 1.060, .030, .014, 3), (.232, -.158, .960, .030, .014, 3), (.264, -.135, .860, .030, .014, 3), (.296, -.01, .805, .030, .014, 3), (.270, .14, .790, .030, .014, 3)], seg=6, sub=1, cap=(.4, .4), capn=1, ref=(.5, -.6, .6)), 'chest', lambda P, N: mixc(mixc(fill(P, '#8a4a26'), '#b87238', ss(.95, 1.1, P[:, 2]) * .5), '#5c2c16', (np.abs(((P[:, 2] * 1.0 + P[:, 1] * .5) * 11) % 1 - .5) < .07) * .6), mirror=True, ao=.5, texel=.75)
    return S

HELMET = {'helmet', 'tape'}
# ================================================================= expression sheet: 4 x 2 cells, same order as before
CW, CH = 360, 220                                   # one cell; covers 0.54 x 0.33 m of the head
def face_sheet():
    ink, brow, W, H = '#2a1545', '#6b3320', CW, CH; L, R, EY = 180 - 78, 180 + 78, 103
    path = lambda d, w=7, c=ink, f='none': f'<path d="{d}" stroke="{c}" stroke-width="{w}" fill="{f}" stroke-linecap="round" stroke-linejoin="round"/>'
    def egg(x, y, rx, ry, f, extra=''): return f'<path d="M{x} {y - ry} C{x + rx * .72} {y - ry} {x + rx} {y - ry * .12} {x + rx} {y + ry * .28} C{x + rx} {y + ry * .78} {x + rx * .56} {y + ry} {x} {y + ry} C{x - rx * .56} {y + ry} {x - rx} {y + ry * .78} {x - rx} {y + ry * .28} C{x - rx} {y - ry * .12} {x - rx * .72} {y - ry} {x} {y - ry}Z" fill="{f}" {extra}/>'
    def eye(x, o=None):                             # egg-shaped eye, yolk-ringed pupil, one round glint and one shell-shaped glint
        o = o or {}; s = 1 if x > 180 else -1; rx, ry = o.get('w', 41), o.get('h', 53); dx, dy, p = o.get('dx', 0) - 4 * s, o.get('dy', 0), o.get('p', 1); y = EY + o.get('y', 0); cid = f'c{int(x)}{int(ry)}{int(dx * 9 + 400)}{int(dy * 9 + 400)}'
        a = f'<clipPath id="{cid}">' + egg(x, y, rx, ry, '#000') + '</clipPath>' + egg(x, y, rx, ry, '#fff', f'stroke="{ink}" stroke-width="6"') + f'<g clip-path="url(#{cid})">' + f'<ellipse cx="{x}" cy="{y - ry}" rx="{rx * 1.1}" ry="{ry * .52}" fill="#c9bdf0" opacity=".75"/>'
        px, py = x + dx, y + 5 + dy; a += egg(px, py, 31 * p, 39 * p, ink) + egg(px, py + 7 * p, 24 * p, 28 * p, 'url(#ir)') + egg(px, py + 1, 16 * p, 21 * p, ink) + '</g>'
        a += f'<ellipse cx="{px + 9 * p}" cy="{py - 15 * p}" rx="{10.5 * p}" ry="{13 * p}" fill="#fff"/><circle cx="{px - 10 * p}" cy="{py + 14 * p}" r="{4.6 * p}" fill="#fff" opacity=".95"/>'
        lid = o.get('lid', 0)
        if lid: a += f'<g clip-path="url(#{cid})"><path d="M{x - rx - 9} {y - ry - 9} H{x + rx + 9} V{y - ry + lid * 2 * ry + (10 if s < 0 else -10) * o.get("ang", 0)} L{x - rx - 9} {y - ry + lid * 2 * ry + (-10 if s < 0 else 10) * o.get("ang", 0)}Z" fill="url(#lid)" stroke="{ink}" stroke-width="6"/></g>' + egg(x, y, rx, ry, 'none', f'stroke="{ink}" stroke-width="6"')
        else: a += path(f'M{x - rx * .92} {y - ry * .42} C{x - rx * .7} {y - ry * 1.02} {x + rx * .7} {y - ry * 1.02} {x + rx * .92} {y - ry * .42}', 10)
        return a
    def brows(y, t=0, l=0, r=0, w=15):              # chunky, wonky: left one has a nick
        a = path(f'M{L - 30} {y + 7 - t + l} Q{L - 4} {y - 11 + l} {L + 27} {y + 2 + t + l}', w, brow) + path(f'M{R + 30} {y + 7 - t + r} Q{R + 4} {y - 11 + r} {R - 27} {y + 2 + t + r}', w, brow)
        return a + f'<path d="M{R + 13} {y - 16 + r} l-9 24" stroke="#ffcfa6" stroke-width="4.5"/>'
    M = 180
    def grin(y, w, h, gap=True, tongue=True):       # open mouth, gap tooth, tongue
        cid = f'm{y}{w}{h}'; d = f'M{M - w} {y} Q{M} {y + 9} {M + w} {y} C{M + w + 1} {y + h * .72} {M + w * .55} {y + h} {M} {y + h} C{M - w * .55} {y + h} {M - w - 1} {y + h * .72} {M - w} {y}Z'
        a = f'<clipPath id="{cid}"><path d="{d}"/></clipPath><path d="{d}" fill="#7c1838"/><g clip-path="url(#{cid})">' + (f'<ellipse cx="{M + 3}" cy="{y + h}" rx="{w * .6}" ry="{h * .40}" fill="#ff7387"/>' if tongue else '')
        tx = [(M - w - 4, w + 1 - 3.5), (M + 3.5, w)] if gap else [(M - w - 4, 2 * w + 8)]; a += ''.join(f'<rect x="{x0}" y="{y - 12}" width="{ww}" height="{h * .30 + 14}" rx="5" fill="#fff"/>' for x0, ww in tx) + '</g>'
        return a + path(d, 6.5) + path(f'M{M - w - 7} {y - 5} q5 7 9 6 M{M + w + 7} {y - 5} q-5 7 -9 6', 6)
    def smile(y, w, d, sk=0): return path(f'M{M - w} {y + sk} Q{M + 2} {y + d} {M + w} {y - sk}', 7.5) + path(f'M{M + w + 3} {y - sk - 7} q6 5 3 12', 5.5)
    teeth2 = lambda y: f'<path d="M{M - 11} {y + 4} v6 q0 5 5 5 q5 0 5 -5 v-5Z M{M + 2} {y + 5} v6 q0 5 5 5 q5 0 5 -5 v-7Z" fill="#fff" stroke="{ink}" stroke-width="4" stroke-linejoin="round"/>'
    arcs = lambda up, y: ''.join(path(f'M{x - 33} {y} Q{x} {y - 46 if up else y + 34} {x + 33} {y}', 10) + path(f'M{x + s * 31} {y - 1} l{s * 13} {-7 if up else 5}', 7) for x, s in ((L, -1), (R, 1)))
    squint = lambda y: path(f'M{L - 30} {y - 24} L{L + 22} {y + 2} L{L - 30} {y + 25}', 11) + path(f'M{R + 30} {y - 24} L{R - 22} {y + 2} L{R + 30} {y + 25}', 11)
    clench = lambda y: f'<rect x="{M - 45}" y="{y}" width="90" height="34" rx="14" fill="#fff" stroke="{ink}" stroke-width="7"/>' + path(f'M{M - 40} {y + 18} Q{M} {y + 14} {M + 40} {y + 18}', 4) + path(f'M{M - 22} {y + 4} V{y + 30} M{M} {y + 4} V{y + 30} M{M + 22} {y + 4} V{y + 30}', 4)
    cells = [
        eye(L) + eye(R) + brows(33, 0, 3, -5) + grin(168, 31, 25),
        arcs(False, 100) + brows(44, 0, 2, -2) + grin(168, 31, 25),
        squint(100) + brows(50, 14, 0, 0, 17) + clench(162) + path('M30 62 q-9 14 0 20 q9 -6 0 -20', 4, '#4aa3f0', '#bfe8ff'),
        arcs(True, 118) + brows(38, -3, 0, -4) + grin(156, 46, 52),
        eye(L, {'lid': .30, 'ang': 1, 'dy': 3}) + eye(R, {'lid': .30, 'ang': 1, 'dy': 3}) + brows(48, 13, 0, 0, 16) + path(f'M{M - 20} 178 Q{M + 2} 171 {M + 24} 172', 7.5) + f'<path d="M{M + 4} 175 q2 20 14 18 q11 -2 9 -20" fill="#ff7387" stroke="{ink}" stroke-width="5.5" stroke-linejoin="round"/>',
        eye(L, {'h': 57, 'w': 44, 'dy': -9, 'p': .82}) + eye(R, {'h': 57, 'w': 44, 'dy': -9, 'p': .82}) + brows(20, -4, 0, -3) + egg(M, 178, 17, 23, '#7c1838', f'stroke="{ink}" stroke-width="7"') + f'<ellipse cx="{M}" cy="193" rx="10" ry="6" fill="#ff7387"/>',
        eye(L, {'dy': 1}) + eye(R, {'dy': 1}) + brows(28, -2, 0, -7) + grin(160, 38, 44),
        ''.join(path(f'M{x} {EY} m0 0 c6 -8 16 2 10 12 c-8 12 -28 6 -28 -10 c0 -20 26 -30 42 -16 c18 16 12 46 -10 54', 7.5) for x in (L - 2, R - 2)) + brows(28, -9, 6, -6) + path(f'M{M - 32} 182 q11 -17 21 0 t21 0 t21 0', 7.5) + f'<path d="M{M - 6} 184 q1 17 11 16 q9 -2 8 -17" fill="#ff7387" stroke="{ink}" stroke-width="5"/>',
    ]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 4}" height="{H * 2}" viewBox="0 0 {W * 4} {H * 2}"><defs><linearGradient id="ir" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a3a16"/><stop offset=".55" stop-color="#f08a12"/><stop offset="1" stop-color="#ffd84a"/></linearGradient><linearGradient id="lid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc9a0"/><stop offset="1" stop-color="#f3a57a"/></linearGradient></defs>' + ''.join(f'<svg x="{(i % 4) * W}" y="{(i // 4) * H}" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{c}</svg>' for i, c in enumerate(cells)) + '</svg>'
    open(OUT + '/face.svg', 'w').write(svg)
    subprocess.run(['node', '-e', f"""const s=require({json.dumps(NM + '/sharp')});const b=require('fs').readFileSync({json.dumps(OUT + '/face.svg')});(async()=>{{await s(b).webp({{quality:90,alphaQuality:95}}).toFile({json.dumps(ASSETS + '/hero_face.webp')});await s(b).flatten({{background:'#ffc496'}}).png().toFile({json.dumps(OUT + '/face_preview.png')});}})()"""], check=True)
    print('face', os.path.getsize(ASSETS + '/hero_face.webp'))

# ================================================================= rig, solver
def armature():
    a = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.collection.objects.link(a); only(a); bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, tl in BONES:
        b = a.data.edit_bones.new(n); b.head = h; b.tail = tl
        if p: b.parent = a.data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return a, {b.name: b.matrix_local.copy() for b in a.data.bones}

A = lambda v: Vector(tuple(float(x) for x in v)); D2R = math.pi / 180; X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); FLIP = Matrix.Scale(-1, 4, (1, 0, 0))
def eul(p, r=0, y=0): return Matrix.Rotation(y * D2R, 4, 'Z') @ Matrix.Rotation(r * D2R, 4, 'Y') @ Matrix.Rotation(p * D2R, 4, 'X')      # degrees: lean forward, lean to his left, turn to his left
def about(p, R): return Matrix.Translation(p) @ R @ Matrix.Translation(-p)
def fr_pole(d, pole): y = d.normalized(); z = (pole - y * pole.dot(y)).normalized(); return Matrix((y.cross(z), y, z)).transposed()
def fr_axis(a, d): x = a.normalized(); y = (d - x * d.dot(x)).normalized(); return Matrix((x, y, x.cross(y))).transposed()
sSH, sEL, sWR, sGR, sHI, sKN, sAN = (A(p) for p in (SH, EL, WR, GR, HI, KN, AN)); HAND0 = fr_axis(X, sGR - sWR); L1, L2 = (sEL - sSH).length, (sWR - sEL).length; T1, T2 = (sKN - sHI).length, (sAN - sKN).length
P_ARM = Vector((.2, 1, 0)); P_LEG = Vector((0, -1, 0))
def two_bone(root, tip, pole, a0, a1, a2, restpole, l1, l2):
    """Closed-form two-bone solve. Length that is missing is added by sliding the joints apart (skin stretches, no scale, no shear). Returns the two deform matrices and the joint."""
    v = tip - root; d = v.length; mx = (l1 + l2) * .9995
    if d > mx: x = d - mx; l1 += x * .42; l2 += x * .58
    d = max(d, abs(l1 - l2) + .01); u = v.normalized(); w = (pole - u * pole.dot(u)).normalized(); ca = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))); mid = root + u * (l1 * ca) + w * (l1 * math.sqrt(max(0, 1 - ca * ca)))
    out = []
    for p0, p1, q0, q1 in ((a0, a1, root, mid), (a1, a2, mid, tip)): R = fr_pole(q1 - q0, w) @ fr_pole(p1 - p0, restpole).inverted(); out.append(Matrix.Translation(q0) @ R.to_4x4() @ Matrix.Translation(-p0))
    return out[0], out[1], mid
DOWN = Vector((0, 0, -1))
def solve_arm(ch, bar, k, s):
    """Everything in 'left arm' space. arm = (raise, spread, elbow, swivel, handtwist, wristbend) degrees; on = share of the hand that is glued to its grip target."""
    ax, az, el, sw, tw, wb = k['arm' + s]; sh = k['shrug' + s] if ('shrug' + s) in k else k['shrug']; root = ch @ (sSH + Vector((0, 0, sh))); Rc = ch.to_3x3(); on = k['on' + s]
    R = Rc @ Matrix.Rotation(ax * D2R, 3, 'X') @ Matrix.Rotation(az * D2R, 3, -Y) @ Matrix.Rotation(-sw * D2R, 3, 'Z'); F = R @ Matrix.Rotation(el * D2R, 3, 'X')
    wr = root + (R @ DOWN) * L1 + (F @ DOWN) * L2; H = F @ Matrix.Rotation(tw * D2R, 3, 'Z') @ Matrix.Rotation(wb * D2R, 3, 'X'); H = fr_axis(H @ X, H @ DOWN) @ HAND0.inverted(); pole = R @ Y
    if on > 0:
        base = {'bar': bar, 'world': Matrix.Identity(4), 'chest': ch}[k['base']]; T = base @ A(k['grip' + s]); hd, hn = k.get('hd' + s), k.get('hn' + s); pl = A(k['elbow' + s]) if ('elbow' + s) in k else A(k['elbow'])
        if hd: d = A(hd).normalized(); n = A(hn); G = fr_axis(d.cross(n), d) @ HAND0.inverted(); w = T - G @ (sGR - sWR)
        else:
            a = base.to_3x3() @ X; d = (T - root).normalized()
            for _ in range(5): G = fr_axis(a, d) @ HAND0.inverted(); w = T - G @ (sGR - sWR); mid = two_bone(root, w, pl, sSH, sEL, sWR, P_ARM, L1, L2)[2]; d = (w - mid).normalized()
        if on < 1: H = H.to_quaternion().slerp(G.to_quaternion(), on).to_matrix(); wr = wr.lerp(w, on); pole = pole.lerp(pl, on)
        else: H, wr, pole = G, w, pl
    U, Fo, _ = two_bone(root, wr, pole, sSH, sEL, sWR, P_ARM, L1, L2); Hd = Matrix.Translation(wr) @ H.to_4x4() @ Matrix.Translation(-sWR); o = k['open' + s]; rx = lambda a: Matrix.Rotation(-a * D2R, 4, 'X')
    Fi = Hd @ about(A(fpt(K1)), rx((72 if o > 0 else 12) * o)); Ti = Fi @ about(A(fpt(K2)), rx((96 if o > 0 else 125) * o)); th = A((GR[0] - .09, GR[1] - .045, GR[2] + .065)); Th = Hd @ about(th, Matrix.Rotation(k['thumb' + s] * 58 * D2R, 4, 'Z'))
    return {'upperArm': U, 'bicep': U, 'foreArm': Fo, 'fore': Fo, 'hand': Hd, 'fing': Fi, 'tip': Ti, 'thumb': Th}
BALL, HEEL = Vector((AN[0], -.17, .01)), Vector((AN[0], .12, .01))
def solve_leg(hp, k, s):
    dx, dy, dz, pt, yw = k['foot' + s]; R = Matrix.Rotation(yw * D2R, 4, 'Z') @ Matrix.Rotation(pt * D2R, 4, 'X'); piv = BALL if pt > 0 else HEEL; Ft = Matrix.Translation((dx, dy, dz)) @ about(piv, R)
    U, Sh, _ = two_bone(hp @ sHI, Ft @ sAN, A(k['knee' + s] if ('knee' + s) in k else k['knee']), sHI, sKN, sAN, P_LEG, T1, T2); return {'thigh': U, 'shin': Sh, 'foot': Ft}
BASE = dict(hip=(0, 0, 0), hipr=(0, 0, 0), tor=(0, 0, 0), head=(0, 0, 0), headp=(0, 0, 0), bar=(0, float(GR[1]), .30), barr=(0, 0), shrug=0., armL=(-6, 12, -22, 0, 55, 0), armR=(-6, 12, -22, 0, 55, 0), onL=0., onR=0., gripL=(.400, 0, 0), gripR=(.400, 0, 0), elbow=(.5, .8, -.2),
            openL=-.42, openR=-.42, thumbL=0., thumbR=0., footL=(.02, 0, 0, 0, 8), footR=(.02, 0, 0, 0, 8), knee=(.35, -1, 0), base='bar')
def pose(k):
    """-> deform matrix (rest space to posed space, metres) for every bone except the scarf."""
    k = {**BASE, **k}; D = {'root': Matrix.Identity(4)}; piv = Vector((0, 0, .62)); D['hips'] = Matrix.Translation(A(k['hip'])) @ about(piv, eul(*k['hipr']))
    t = k['tor']; D['spine'] = D['hips'] @ about(Vector((0, 0, .74)), eul(*(q * .4 for q in t))); D['chest'] = D['spine'] @ about(Vector((0, 0, .90)), eul(*(q * .6 for q in t)))
    D['head'] = D['chest'] @ Matrix.Translation(A(k['headp'])) @ about(A(NECK), eul(*k['head'])); D['headTop'] = D['head']; bk = k.get('back', (0, 0)); D['back'] = D['chest'] @ about(Vector((0, .20, 1.03)), eul(bk[0], bk[1]))
    b0 = Vector((0, float(GR[1]), float(GR[2]))); D['bar'] = Matrix.Translation(A(k['bar'])) @ Matrix.Rotation(k['barr'][0] * D2R, 4, 'Y') @ Matrix.Rotation(k['barr'][1] * D2R, 4, 'X') @ Matrix.Translation(-b0); barM = D['bar'] @ Matrix.Translation(b0)
    for s, m in (('L', lambda M: M), ('R', lambda M: FLIP @ M @ FLIP)):
        for b, M in {**solve_arm(m(D['chest']), m(barM), k, s), **solve_leg(m(D['hips']), k, s)}.items(): D[b + '.' + s] = m(M)
    return D

# ================================================================= clip engine: per-channel keys, eased, each body part lags a little behind the hips
EZ = {'l': lambda t: t, 'oC': lambda t: 1 - (1 - t) ** 3, 'iQ': lambda t: t * t, 'oQ': lambda t: 1 - (1 - t) ** 2, 'iC': lambda t: t ** 3, 'io': lambda t: t * t * (3 - 2 * t), 'oB': lambda t: 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2}
def lagof(c): return {'tor': 15, 'shrug': 25, 'back': 60, 'head': 55, 'headp': 40, 'bar': 0, 'barr': 0}.get(c, 30 if c[:3] == 'arm' else 25 if c[:4] == 'open' or c[:5] == 'thumb' else 0)
CLIPS = {}
def clip(name, dur, keys, loop=False, add=None, base=None, wind=(0, 0, 0), lag=1.):
    """keys = [(ms, {channel: value}, ease)]. A channel only has keys where it is named. add(ms, pose) adds tremble and other noise."""
    tr = {}
    for ms, d, *e in keys:
        for c, v in d.items(): tr.setdefault(c, []).append((ms, v, e[0] if e else 'io'))
    def f(ms):
        out = dict(base or {})
        for c, ks in tr.items():
            t = ms - lagof(c) * lag
            if loop: t %= dur
            else: t = max(0, t) if ms < dur else ms
            v = ks[0][1] if t <= ks[0][0] else ks[-1][1]
            for (a, va, _), (b, vb, ez) in zip(ks, ks[1:]):
                if a < t <= b: u = EZ[ez]((t - a) / (b - a)); v = tuple(p + (q - p) * u for p, q in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * u; break
            out[c] = v
        if add: add(ms, out)
        return out
    CLIPS[name] = (dur, f, loop, wind)
def fclip(name, dur, f, loop=True, wind=(0, 0, 0)): CLIPS[name] = (dur, f, loop, wind)
def plus(k, c, *v): b = k.get(c, BASE.get(c)); k[c] = tuple(p + q for p, q in zip(b, v)) if isinstance(b, tuple) else b + v[0]
sn = lambda t: math.sin(2 * math.pi * t)
mirror = lambda d: {(c[:-1] + ('R' if c[-1] == 'L' else 'L') if c[-1] in 'LR' else c): ((v[0], -v[1], -v[2]) if c in ('hipr', 'tor', 'head') else (-v[0], v[1], v[2]) if c in ('hip', 'bar', 'headp') else (-v[0], v[1]) if c == 'barr' else v) for c, v in d.items()}

# ==CLIPS== all timings in milliseconds, lengths in metres (x K = game units)
GX = .400; GROUND = .30                                                      # bar centre when the weight stands on the grass: 0.84 game units
W1 = dict(footL=(.05, 0, 0, 0, 14), footR=(.05, 0, 0, 0, 14)); W2 = dict(footL=(.10, .0, 0, 0, 20), footR=(.10, .0, 0, 0, 20))
BARH = dict(onL=1., onR=1., openL=0., openR=0., thumbL=0., thumbR=0., knee=(.55, -1, 0))
READY = dict(hip=(0, .10, -.07), hipr=(26, 0, 0), tor=(18, 0, 0), head=(-34, 0, 0), bar=(0, -.33, GROUND), barr=(0, 0), shrug=0., elbow=(.5, .8, .1), **W1)
DIP = dict(hip=(0, .15, -.235), hipr=(30, 0, 0), tor=(18, 0, 0), head=(-38, 0, 0), bar=(0, -.33, GROUND), shrug=-.01, elbow=(.5, .8, .1), **W1)
DRIVE = dict(hip=(0, -.05, .065), hipr=(-6, 0, 0), tor=(-10, 0, 0), head=(-6, 0, 0), bar=(0, -.38, 1.06), shrug=.07, elbow=(1, .25, .35), footL=(.05, 0, 0, 38, 14), footR=(.05, 0, 0, 38, 14))
CATCH = dict(hip=(0, .05, -.21), hipr=(9, 0, 0), tor=(3, 0, 0), head=(-12, 0, 0), bar=(0, -.19, 1.775), shrug=.05, elbow=(1, .1, -.3), **W2)
LOCK = dict(hip=(0, -.01, -.004), hipr=(-1, 0, 0), tor=(-4, 0, 0), head=(-9, 0, 0), bar=(0, -.15, 2.015), shrug=.095, elbow=(1, .1, -.3), footL=(.08, 0, 0, 0, 18), footR=(.08, 0, 0, 0, 18))
RACK = dict(hip=(0, .01, -.085), hipr=(2, 0, 0), tor=(-8, 0, 0), head=(4, 0, 0), bar=(0, -.37, 1.17), shrug=.03, elbow=(.9, -.25, -.7))
SLAM = dict(hip=(0, .17, -.275), hipr=(32, 0, 0), tor=(22, 0, 0), head=(-50, 0, 0), bar=(0, -.36, GROUND), shrug=-.03, elbow=(.6, .7, .1), **W2)

def tremble(a, b, amp=1., hz=14):
    def f(ms, k):
        if a < ms < b:
            w = min(1, (ms - a) / 40, (b - ms) / 40) * amp; s = math.sin(ms / 1000 * hz * 2 * math.pi); c = math.sin(ms / 1000 * hz * 1.37 * 2 * math.pi + 1)
            plus(k, 'bar', 0, 0, .010 * s * w); plus(k, 'barr', 1.6 * c * w, 0); plus(k, 'hip', .004 * c * w, 0, -.006 * abs(s) * w); plus(k, 'head', 0, 1.6 * s * w, 0); plus(k, 'tor', .8 * c * w, 0, 0)
    return f
clip('lift', 820, [(0, READY), (70, DIP, 'oC'), (92, DIP, 'l'), (150, DRIVE, 'iQ'), (180, dict(bar=(0, -.47, 1.45)), 'l'), (205, CATCH, 'oC'), (300, LOCK, 'oB'), (420, LOCK, 'l'), (478, dict(bar=(0, -.52, 1.22)), 'iQ'), (530, SLAM, 'iC'), (568, dict(bar=(0, -.36, GROUND + .035)), 'oQ'), (606, dict(bar=(0, -.36, GROUND)), 'iQ'), (625, SLAM, 'l'), (820, READY, 'io')], base=BARH, add=tremble(290, 425))
clip('pump', 200, [(0, LOCK), (80, RACK, 'iQ'), (110, RACK, 'l'), (180, LOCK, 'oB'), (200, LOCK, 'l')], base=BARH, lag=.45)
FIST = -.42                                       # a little tighter than the bar grip, so that an empty fist shows no hole
FLEX = dict(hip=(.015, -.01, -.01), hipr=(-2, 2, 0), tor=(-7, -5, 0), head=(0, 4, 24), armL=(0, 80, -96, -90, 85, 0), armR=(0, 80, -96, -90, 85, 0), shrug=.03, openL=FIST, openR=FIST, thumbL=0., thumbR=0.)
def megaadd(ms, k):
    if 250 < ms < 425: s = math.sin(ms / 1000 * 16 * 2 * math.pi); u = (ms - 250) / 175; plus(k, 'bar', 0, 0, .05 * u + .008 * s * u); plus(k, 'hip', .006 * s, 0, .014 * u); plus(k, 'head', 0, 2.5 * s * u, 0); plus(k, 'tor', -2 * u, 0, 1.5 * s * u); plus(k, 'barr', 2.2 * math.sin(ms * .13) * u, 0)
    tremble(560, 1075, 1.5, 13)(ms, k)
clip('mega', 1500, [(0, READY), (260, {**DIP, 'hip': (0, .16, -.262), 'tor': (22, 0, 0)}, 'oC'), (420, {**DIP, 'hip': (0, .17, -.262), 'tor': (16, 0, 0)}, 'io'), (482, DRIVE, 'iQ'), (512, dict(bar=(0, -.47, 1.40)), 'l'), (545, {**CATCH, 'hip': (0, .07, -.262), 'bar': (0, -.21, 1.72)}, 'oC'), (620, {**CATCH, 'hip': (0, .07, -.268), 'bar': (0, -.21, 1.71)}, 'l'), (900, {**LOCK, 'tor': (-6, 0, 0)}, 'io'), (1075, {**LOCK, 'tor': (-11, 0, 0), 'head': (-2, 0, 0), 'bar': (0, -.15, 2.03)}, 'io'), (1138, dict(bar=(0, -.52, 1.22)), 'iQ'),
     (1190, dict(SLAM, onL=1., onR=1.), 'iC'), (1225, dict(bar=(0, -.36, GROUND + .055)), 'oQ'), (1262, dict(bar=(0, -.36, GROUND)), 'iQ'), (1275, SLAM, 'l'), (1290, dict(onL=1., onR=1., openL=0., openR=0.), 'l'), (1330, dict(openL=.7, openR=.7, onL=.5, onR=.5), 'l'), (1390, dict(onL=0., onR=0.), 'oQ'), (1440, {c: v for c, v in FLEX.items()}, 'oB'), (1500, {**FLEX, 'tor': (-9, -5, 0)}, 'io')],
     base={**{c: v for c, v in BARH.items() if c not in ('onL', 'onR', 'openL', 'openR', 'thumbL', 'thumbR')}, 'armL': FLEX['armL'], 'armR': FLEX['armR'], 'thumbL': 0., 'thumbR': 0.}, add=megaadd)

# ---- the egg is carried on the same 'bar' socket: its centre is the bone, radius about .30 (0.84 units)
EGGH = dict(onL=1., onR=1., gripL=(.245, .06, -.13), gripR=(.245, .06, -.13), hdL=(.10, -.62, .55), hdR=(.10, -.62, .55), hnL=(-.85, -.2, .55), hnR=(-.85, -.2, .55), elbow=(.8, .5, -.6), openL=.82, openR=.82, thumbL=.5, thumbR=.5, knee=(.5, -1, 0))
E0 = (.35, -.33, .90)
def f_bounce(ms):
    p = ms / 1250; h = math.sin(math.pi * p); c = max(0, 1 - min(p, 1 - p) / .13); c = c * c * (3 - 2 * c); up = math.cos(math.pi * p)           # c = squashed into the nest, h = height, up = +1 rising .. -1 falling
    tuck = ss(.62, .98, h); st = (1 - c) * (1 - tuck); d = -.225 * c - .02 * tuck; pt = 46 * st * (.45 + .55 * up if up > 0 else .45 + .1 * up); fz = .13 * tuck + .02 * st
    return dict(EGGH, hip=(0, .10 * c, d), hipr=(24 * c + 6 * tuck, 0, -5), tor=(12 * c - 9 * st + 2 * tuck, -4, -8), head=(-26 * c - 6 * st - 6 * tuck - 8 * max(0, up) * st, 3, 14), bar=(E0[0] + .02 * up, E0[1] - .05 * c, E0[2] - .24 * c + .10 * tuck - .05 * up * st + .02 * st), barr=(-10 + 5 * up, 0), shrug=.05 * tuck - .02 * c, back=(-10 * up * (1 - c), 0),
                footL=(.07, -.02 * tuck, fz, pt - 12 * tuck, 16), footR=(.07, .06 * tuck, fz * .55, pt + 16 * tuck, 16))
fclip('bounce', 1250, f_bounce, wind=(0, .6, 0))
HOLD = f_bounce(625); HOLD = {c: HOLD[c] for c in ('hip', 'hipr', 'tor', 'head', 'bar', 'barr', 'shrug', 'footL', 'footR')}; EG0 = {c: v for c, v in EGGH.items() if c not in ('onL', 'onR', 'openL', 'openR', 'thumbL', 'thumbR')}
OUTA = dict(armL=(-172, 6, -2, 0, 20, -10), armR=(-172, 6, -2, 0, 20, -10))
WATCH = dict(onR=1., base='chest', gripR=(.185, -.435, 1.545), hdR=(-.93, -.05, .20), hnR=(.12, .30, -1), elbowR=(1, -.35, -.35), hip=(0, -.015, -.012), hipr=(-3, 0, 0), tor=(-8, 0, 0), head=(-24, 0, 0), armR=(-128, 34, -92, 10, 40, 0), armL=(-8, 30, -70, -42, 60, 0), shrug=0., openR=1., openL=.15, thumbR=.0, thumbL=.1, footL=(.05, -.03, 0, 0, 16), footR=(.05, .05, 0, 0, 22))
clip('throw', 900, [(0, dict(HOLD, onL=1., onR=1., openL=.82, openR=.82, thumbL=.5, thumbR=.5, **OUTA)), (250, dict(hip=(0, .12, -.235), hipr=(24, 0, -8), tor=(16, 0, -10), head=(-30, 0, 14), bar=(.05, -.42, .53), barr=(0, 0), shrug=-.03, footL=(.08, 0, 0, 0, 16), footR=(.08, 0, 0, 0, 16)), 'oC'), (300, dict(hip=(0, .125, -.245), hipr=(25, 0, -8), tor=(17, 0, -10), head=(-30, 0, 14), bar=(.05, -.42, .51), shrug=-.03, footL=(.08, 0, 0, 0, 16), footR=(.08, 0, 0, 0, 16)), 'l'),
     (390, dict(hip=(0, -.06, .05), hipr=(-8, 0, 2), tor=(-10, 0, 4), head=(-20, 0, 0), bar=(.04, -.56, 1.12), shrug=.04, footL=(.07, 0, .02, 42, 14), footR=(.07, 0, .02, 42, 14)), 'iQ'), (438, dict(hip=(0, -.04, .30), hipr=(-6, 0, 0), tor=(-8, 0, 0), head=(-26, 0, 0), bar=(0, -.46, 2.12), shrug=.10, footL=(.06, 0, .25, 52, 10), footR=(.06, .04, .25, 56, 10)), 'l'),
     (440, dict(onL=1., onR=1., openL=.82, openR=.82, thumbL=.5, thumbR=.5), 'l'), (500, dict(onL=0., onR=0., openL=1., openR=1., thumbL=1., thumbR=1.), 'oQ'), (450, OUTA, 'l'), (560, dict(hip=(0, -.02, .34), tor=(-10, 0, 0), head=(-30, 0, 0), footL=(.07, .10, .36, 40, 10), footR=(.07, -.05, .34, 52, 10), armL=(-178, 14, -6, 0, 20, -14), armR=(-178, 14, -6, 0, 20, -14)), 'oQ'), (690, dict(footL=(.09, 0, 0, 0, 18), footR=(.09, 0, 0, 0, 18)), 'iQ'), (700, dict(hip=(0, .02, -.02)), 'iQ'),
     (775, dict(hip=(0, .06, -.17), hipr=(10, 0, 0), tor=(6, 0, 0), head=(-34, 0, 0), shrug=.02, bar=(0, -.46, 2.12), armL=(-120, 44, -30, 0, 30, 0), armR=(-120, 44, -30, 0, 30, 0), openL=1., openR=1.), 'oQ'), (900, {**{c: v for c, v in WATCH.items() if c not in ('onR', 'base', 'gripR', 'hdR', 'hnR', 'elbowR')}, 'footL': (.09, 0, 0, 0, 18), 'footR': (.09, 0, 0, 0, 18)}, 'io')], base=dict(EG0, thumbL=.5, thumbR=.5), lag=.4)
def f_watch(ms): t = ms / 2400; k = dict(WATCH); plus(k, 'hip', .014 * sn(t), 0, .006 * sn(2 * t)); plus(k, 'tor', 1.2 * sn(2 * t + .1), 1.5 * sn(t), 0); plus(k, 'head', 1.5 * sn(2 * t + .2), -2 * sn(t + .1), 7 * sn(t + .15)); plus(k, 'gripR', .004 * sn(2 * t), .010 * sn(2 * t + .1), .012 * sn(2 * t + .2) - .02 * sn(t + .15)); return k
fclip('watch', 2400, f_watch, wind=(.3, 1.2, .1))

# ---- landing shock wave, hatch
clip('knockback', 520, [(0, dict(hip=(0, 0, 0), hipr=(0, 0, 0), tor=(-4, 0, 0), head=(-10, 0, 0), armL=(-20, 20, -30, 0, 40, 0), armR=(-20, 20, -30, 0, 40, 0), footL=(.04, 0, 0, 0, 10), footR=(.04, 0, 0, 0, 10), openL=.4, openR=.4)), (90, dict(hip=(0, .10, .10), hipr=(-20, 4, 0), tor=(-14, 0, 0), head=(16, 0, 0), armL=(-96, 34, -14, 0, 30, 0), armR=(-88, 40, -20, 0, 30, 0), openL=1., openR=1., footL=(.05, -.20, .15, -30, 8), footR=(.06, -.08, .10, -20, 8)), 'oC'), (220, dict(hip=(0, .13, -.20), hipr=(24, 0, 0), tor=(15, 0, 0), head=(-46, 0, 0), armL=(-30, 62, -26, 0, 30, 0), armR=(-24, 66, -30, 0, 30, 0), footL=(.10, -.02, 0, 0, 20), footR=(.10, .10, 0, 0, 24)), 'iQ'), (300, dict(hip=(0, .14, -.22), hipr=(27, 0, 0), tor=(19, 0, 0)), 'oQ'), (520, dict(hip=(0, 0, -.02), hipr=(2, 0, 0), tor=(2, 0, 0), head=(-4, 0, 0), armL=(-14, 24, -34, 0, 45, 0), armR=(-14, 24, -34, 0, 45, 0), openL=.5, openR=.5, footL=(.05, 0, 0, 0, 14), footR=(.05, .04, 0, 0, 18)), 'io')])
LEAN = dict(hip=(0, .13, -.115), hipr=(27, 0, 0), tor=(15, 0, 0), head=(-30, 0, 0), headp=(0, -.02, 0), onL=1., onR=1., base='world', gripL=(.225, -.165, .505), gripR=(.225, -.165, .505), hdL=(-.12, -.62, -.72), hdR=(-.12, -.62, -.72), hnL=(-.1, .72, -.62), hnR=(-.1, .72, -.62), elbow=(1, .35, .2), openL=.62, openR=.62, thumbL=.4, thumbR=.4, footL=(.07, 0, 0, 0, 18), footR=(.07, 0, 0, 0, 18), knee=(.45, -1, 0), shrug=.04)
def f_lean(ms): t = ms / 1800; k = dict(LEAN); plus(k, 'hip', .010 * sn(t), 0, .007 * sn(2 * t)); plus(k, 'tor', 1.5 * sn(2 * t), 0, 0); plus(k, 'head', -1.5 * sn(2 * t + .1), 5 * sn(t + .1), 5 * sn(t)); return k
fclip('leanin', 1800, f_lean)
LK = {c: v for c, v in LEAN.items() if c in ('hip', 'hipr', 'tor', 'head', 'shrug')}
clip('flinch', 300, [(0, LK), (60, dict(hip=(0, .17, -.10), hipr=(20, 0, 0), tor=(8, 0, 0), head=(-16, 6, 0), shrug=.09), 'oC'), (110, dict(hip=(0, .17, -.10), hipr=(20, 0, 0), tor=(8, 0, 0), head=(-16, 6, 0), shrug=.09), 'l'), (300, LK, 'io')], base={c: v for c, v in LEAN.items() if c not in LK}, lag=.5)
CROUCH = dict(hip=(0, .10, -.185), hipr=(18, 0, 0), tor=(8, 0, 0), head=(-20, 0, 0), armL=(-52, 26, -118, 0, 30, 0), armR=(-52, 26, -118, 0, 30, 0), footL=(.07, 0, 0, 0, 16), footR=(.07, 0, 0, 0, 16), openL=FIST, openR=FIST, thumbL=0., thumbR=0., shrug=0.)
CHUP = dict(hip=(0, -.02, .34), hipr=(-6, 4, 0), tor=(-8, 6, 0), head=(-10, -9, 0), armL=(-170, 24, -16, 0, 20, 0), armR=(-176, 14, -4, 0, 20, 0), footL=(.10, .22, .45, 62, 8), footR=(.05, .02, .27, 48, 8), shrug=.08)
CH2 = {**CROUCH, 'hip': (0, .06, -.11), 'hipr': (11, 0, 0), 'tor': (4, 0, 0), 'head': (-13, 0, 0)}; TAKE = dict(footL=(.07, 0, 0, 40, 14), footR=(.07, 0, 0, 40, 14))
def hop(t0, up, d=700): return [(t0 + 70, TAKE, 'iQ'), (t0 + 175, {**up}, 'oC'), (t0 + 300, dict(hip=(0, -.02, .37), armL=up['armL'], armR=up['armR']), 'oQ'), (t0 + 440, dict(footL=(.08, 0, .01, 10, 14), footR=(.08, 0, .01, 10, 14), armL=up['armL'], armR=up['armR'], hip=(0, 0, .03)), 'iQ'), (t0 + 530, {**CH2, 'armL': (-120, 34, -70, 0, 30, 0), 'armR': (-120, 34, -70, 0, 30, 0)}, 'oQ'), (t0 + d, CROUCH, 'io')]
clip('cheer', 1400, [(0, CROUCH)] + hop(0, CHUP) + hop(700, mirror(CHUP)), loop=True, wind=(0, .5, 0), lag=.6)

# ---- standing and running
def f_idle(ms):
    t = ms / 2600; b = .5 - .5 * math.cos(4 * math.pi * t); w = sn(t)                                     # two breaths, one slow shift of weight from leg to leg
    return dict(hip=(.030 * w, .0, -.022 + .012 * b - .008 * abs(w)), hipr=(0, -2.2 * w, 2 * w), tor=(3 - 4.5 * b, 3.2 * w, 1.5 * w), head=(-1 + 3 * b, -3.6 * sn(t - .04), 5 * sn(t - .08)), shrug=.004 + .013 * b, armL=(-10 + 3 * b + 2 * w, 15 + 4 * b, -30 + 5 * b, 0, 14, 0), armR=(-10 + 3 * b - 2 * w, 15 + 4 * b, -30 + 5 * b, 0, 14, 0), footL=(.03, -.02, 0, 0, 14), footR=(.03, .03, 0, 0, 20))
fclip('idle', 2600, f_idle, wind=(.5, 1.5, .2))
SPEED = 16 / K; RUN = 420
def legs_run(p, half=.30, duty=.255):
    """Foot path: on the ground it moves back at exactly the running speed, so it cannot slide."""
    half = SPEED * RUN / 1000 * duty / 2; o = {}
    for s, q in (('L', 0), ('R', .5)):
        u = (p + q) % 1
        if u < duty: y = -half + 2 * half * u / duty; z = 0; pt = -14 * (1 - ss(0, .22, u / duty)) + 44 * ss(.5, 1, u / duty)
        else:
            v = (u - duty) / (1 - duty); pts = [(0, half, .0, 44), (.18, half + .15, .17, 80), (.42, .13, .29, 70), (.66, -.23, .235, 20), (.86, -half - .08, .08, -20), (1, -half, 0, -14)]; y, z, pt = (float(np.interp(v, [a[0] for a in pts], [a[i] for a in pts])) for i in (1, 2, 3))
        o['foot' + s] = (-.045, y - .01, z, pt, 4)
    return o
from functools import lru_cache
_leg = [legs_run(i / 240) for i in range(240)]
def smooth_legs(p):                              # round the corners of the swing, keep the contact exact
    out = {}
    for s, q in (('L', 0), ('R', .5)):
        i = int(round(p * 240)); u = (p + q) % 1; w = 9 if .29 < u < .965 else 2 if .27 < u < .985 else 0; out['foot' + s] = tuple(np.mean([_leg[(i + d) % 240]['foot' + s] for d in range(-w, w + 1)], 0).tolist())
    return out
def f_run(ms):
    p = ms / RUN; b = math.cos(4 * math.pi * (p - .125)); w = math.cos(2 * math.pi * (p - .06))             # b: lowest just after each contact. w: +1 when the left foot is in front
    k = dict(hip=(.0, -.02, -.022 - .056 * b), hipr=(14 + 2 * b, -3 * w, -9 * w), tor=(8 + 3 * b, 3 * w, 20 * w), head=(-16 - 4 * b, -1 * w, -10 * w), knee=(.12, -1, 0), openL=FIST, openR=FIST, thumbL=0., thumbR=0., shrug=.012 - .012 * b, back=(7 * math.cos(4 * math.pi * (p - .25)), 3 * w), headp=(0, 0, .006 * math.cos(4 * math.pi * (p - .2))))
    k['armL'] = (-4 + 56 * w, 13, -92 - 16 * -w, 0, 40, 0); k['armR'] = (-4 - 56 * w, 13, -92 - 16 * w, 0, 40, 0); k.update(smooth_legs(p % 1)); return k
fclip('run', RUN, f_run, wind=(.35, SPEED, .8))
# ---- jump
JB = dict(openL=1., openR=1., thumbL=.8, thumbR=.8)
JUP = dict(hip=(0, -.03, .035), hipr=(-6, 0, 0), tor=(-9, 0, 0), head=(-12, 0, 0), armL=(-158, 18, -10, 0, 20, 0), armR=(-158, 18, -10, 0, 20, 0), footL=(.02, .06, 0, 58, 8), footR=(.02, .02, .06, 44, 8), shrug=.07)
JTUCK = dict(hip=(0, .02, .02), hipr=(8, 0, 0), tor=(4, 0, 0), head=(-6, 0, 0), armL=(-84, 62, -34, 0, 20, 0), armR=(-84, 62, -34, 0, 20, 0), footL=(.06, -.06, .20, 14, 12), footR=(.06, .16, .15, 42, 12), shrug=.04)
JFALL = dict(hip=(0, 0, .03), hipr=(4, 0, 0), tor=(3, 0, 0), head=(12, 0, 0), armL=(-126, 48, -18, 0, 20, 0), armR=(-126, 48, -18, 0, 20, 0), footL=(.06, -.08, .02, 8, 14), footR=(.06, .06, .03, 22, 14), shrug=.06)
clip('jump', 380, [(0, dict(hip=(0, .10, -.20), hipr=(20, 0, 0), tor=(12, 0, 0), head=(-20, 0, 0), armL=(42, 16, -22, 0, 30, 0), armR=(42, 16, -22, 0, 30, 0), footL=(.04, 0, 0, 0, 12), footR=(.04, 0, 0, 0, 12), shrug=-.02)), (110, JUP, 'oC'), (200, {**JUP, 'hip': (0, -.02, .045)}, 'l'), (380, JTUCK, 'io')], base=JB, wind=(0, .4, -2), lag=.4)
def f_fall(ms):
    t = ms / 420; k = {**JB, **JFALL}; plus(k, 'armL', 10 * sn(t), 9 * sn(t + .25), 0, 0, 0, 0); plus(k, 'armR', 10 * sn(t + .5), 9 * sn(t + .75), 0, 0, 0, 0); plus(k, 'footL', 0, .05 * sn(t), .02 * sn(t + .2), 8 * sn(t), 0); plus(k, 'footR', 0, -.05 * sn(t), .02 * sn(t + .7), -8 * sn(t), 0); plus(k, 'tor', 0, 2 * sn(t), 0); return k
fclip('fall', 420, f_fall, wind=(.2, .3, 3.2))
clip('land', 260, [(0, JFALL), (65, dict(hip=(0, .13, -.265), hipr=(26, 0, 0), tor=(16, 0, 0), head=(-34, 0, 0), armL=(-34, 44, -24, 0, 30, 0), armR=(-34, 44, -24, 0, 30, 0), footL=(.09, 0, 0, 0, 20), footR=(.09, 0, 0, 0, 20), shrug=-.03), 'oC'), (95, dict(hip=(0, .13, -.27), hipr=(26, 0, 0), tor=(17, 0, 0)), 'l'), (260, {c: v for c, v in f_idle(0).items() if c in JFALL}, 'oB')], base=JB, lag=.4)
# ---- carry a pet overhead: palms up, the pet stands on the 'bar' bone
CARRY = dict(onL=1., onR=1., gripL=(.255, -.02, .06), gripR=(.255, -.02, .06), hdL=(-.30, -.22, .90), hdR=(-.30, -.22, .90), hnL=(-1, 0, -.1), hnR=(-1, 0, -.1), elbow=(1, .1, -.3), openL=.62, openR=.62, thumbL=.8, thumbR=.8, shrug=.085)
CZ = 2.02
def f_carry(ms): t = ms / 1300; w = sn(t); b = sn(2 * t); return dict(CARRY, hip=(.022 * w, 0, -.03 + .010 * b), hipr=(0, -2 * w, 0), tor=(-3, 3 * w, 3 * w), head=(2, -3 * w, 5 * w), bar=(.012 * w, -.12, CZ + .014 * sn(2 * t - .1)), barr=(3 * w, 0), footL=(.06, 0, 0, 0, 16), footR=(.06, 0, 0, 0, 16))
fclip('carry', 1300, f_carry, wind=(.4, 1.2, 0))
def f_crun(ms):
    k = f_run(ms); p = ms / RUN; b = math.cos(4 * math.pi * (p - .125)); w = math.cos(2 * math.pi * (p - .06)); k.update(CARRY); k.update(hipr=(8, -3 * w, -7 * w), tor=(0, 3 * w, 7 * w), head=(-6 - 3 * b, 0, 0), bar=(0, -.13, CZ - .012 - .040 * math.cos(4 * math.pi * (p - .16))), barr=(4 * w, 0), shrug=.085); return k
fclip('carryrun', RUN, f_crun, wind=(.35, SPEED, .8))
# ---- fidgets start and end in the idle pose
I0 = f_idle(0); I0.update(openL=FIST, openR=FIST); IK = {c: I0[c] for c in ('hip', 'hipr', 'tor', 'head', 'armL', 'armR', 'openL', 'openR', 'shrug')}
def flexadd(ms, k):
    if 250 < ms < 720: s = math.sin(ms / 1000 * 9 * 2 * math.pi) * min(1, (ms - 250) / 60, (720 - ms) / 60); plus(k, 'armL', 0, 1.5 * s, -4 * s, 0, 0, 0); plus(k, 'armR', 0, 1.5 * s, -4 * s, 0, 0, 0); plus(k, 'shrug', .006 * s)
clip('flex', 900, [(0, IK), (110, dict(hip=(0, .05, -.10), hipr=(10, 0, 0), tor=(8, 0, 0), head=(-10, 0, 0), armL=(-20, 40, -100, -30, 20, 0), armR=(-20, 40, -100, -30, 20, 0), openL=FIST, openR=FIST), 'oQ'), (240, {c: v for c, v in FLEX.items() if c in IK}, 'oB'), (470, dict(head=(0, 4, 24)), 'l'), (560, dict(head=(0, -4, -24), tor=(-7, 5, 0)), 'io'), (720, {**{c: v for c, v in FLEX.items() if c in IK}, 'tor': (-7, 5, 0), 'head': (0, -4, -24)}, 'l'), (900, IK, 'io')], base=dict(thumbL=0., thumbR=0., footL=I0['footL'], footR=I0['footR']), add=flexadd, wind=(.5, 1.5, .2))
WG = dict(base='chest', hdR=(-.90, -.1, .28), hnR=(.1, -1, -.2), elbowR=(1, -.3, -.4))
clip('wipe', 1000, [(0, dict(IK, onR=0., gripR=(.30, -.42, 1.36))), (200, dict(tor=(7, 5, -8), head=(10, -6, -4), onR=1., gripR=(-.10, -.42, 1.49), shrug=.02, hip=(.02, .02, -.045), armR=(-120, 30, -100, 0, 40, 0)), 'io'), (270, dict(gripR=(-.10, -.42, 1.49)), 'l'), (520, dict(gripR=(.30, -.38, 1.52), head=(4, 8, 10), tor=(3, -2, 4), onR=1.), 'io'), (620, dict(gripR=(.62, -.40, 1.30), openR=1., head=(-2, 5, 6)), 'oQ'), (700, dict(armR=(-80, 50, -50, 0, 40, 0)), 'io'), (720, dict(gripR=(.60, -.34, 1.16), onR=1., openR=.8), 'io'), (1000, dict(IK, onR=0.), 'io')], base=dict(WG, footL=I0['footL'], footR=I0['footR']), wind=(.5, 1.5, .2))
# ==/CLIPS==

# ================================================================= scarf: three links dragged through the air, then solved into bones
def scarf_sim(D, dt, loop, wind):
    rest = [A(p) for p in SC]; L = [(rest[i + 1] - rest[i]).length for i in range(3)]; n = len(D); sub = 4; h = dt / sub; pts = [D[0]['chest'] @ p for p in rest]; old = [p.copy() for p in pts]; res = [None] * n
    seq = (list(range(n - 1)) * (4 if loop else 1)) if loop else [0] * int(1.2 / dt) + list(range(n)); prev = D[seq[0]]['chest']
    for step, i in enumerate(seq):
        C = D[i]['chest']; T = step * dt
        for q in range(sub):
            M = prev.lerp(C, (q + 1) / sub); R = M.to_3x3(); gust = 1 + .35 * math.sin(T * 2 * math.pi * (1 / (n - 1) / dt if loop else 1.1) * 2) ; W = Vector(wind) * gust
            for j in (1, 2, 3):
                v = (pts[j] - old[j]) / h; want = R @ (rest[j] - rest[j - 1]).normalized(); cur = (pts[j] - pts[j - 1]).normalized(); acc = Vector((0, 0, -4.2)) + (W - v) * 5.0 + (want - cur) * (30 - 6 * j); new = pts[j] + (pts[j] - old[j]) * .995 + acc * h * h; old[j] = pts[j]; pts[j] = new
            pts[0] = M @ rest[0]; old[0] = pts[0]; Mi = M.inverted()
            for j in (1, 2, 3):
                pts[j] = pts[j - 1] + (pts[j] - pts[j - 1]).normalized() * L[j - 1]; c = Mi @ pts[j]; lim = (.30, .42, .46)[j - 1]
                if c.x < lim: c.x = lim; pts[j] = M @ c
                if c.y < .16: c.y = .16; pts[j] = M @ c
                if c.z > 1.26: c.z = 1.26; pts[j] = M @ c
        prev = C; out = {}; Rp = C.to_3x3()
        for j in range(3): e0 = Rp @ (rest[j + 1] - rest[j]); R = e0.rotation_difference(pts[j + 1] - pts[j]).to_matrix() @ Rp; base = out['scarf%d' % j] @ rest[j] if j else C @ rest[0]; out['scarf%d' % (j + 1)] = Matrix.Translation(base) @ R.to_4x4() @ Matrix.Translation(-rest[j]); Rp = R
        res[i] = out
    if loop: res[n - 1] = res[0]
    return res

def bake_clips(REST, HZ=120):
    """-> {clip: (times s, {bone: (T[n,3], R[n,4 xyzw])})} as local glTF transforms in game units."""
    out = {}
    for name, (dur, f, loop, wind) in CLIPS.items():
        n = max(2, int(round(dur / 1000 * HZ))) + 1; ts = np.linspace(0, dur, n)
        for m in MUST.get(name, ()): ts[np.abs(ts - m).argmin()] = m                     # hit moments land exactly on their millisecond
        D = [pose(f(float(t) if not (loop and i == n - 1) else 0.)) for i, t in enumerate(ts)]
        for d, s in zip(D, scarf_sim(D, dur / 1000 / (n - 1), loop, wind)): d.update(s)
        tr = {}
        for b in ORDER[1:]:
            T, R = [], []
            for d in D: M = (d[PAR[b]] @ REST[PAR[b]]).inverted() @ d[b] @ REST[b]; q = M.to_quaternion(); T.append(M.translation * K); R.append((q.x, q.y, q.z, q.w))
            R = V(R); 
            for i in range(1, n): R[i] *= 1 if R[i] @ R[i - 1] >= 0 else -1
            tr[b] = (V(T), R)
        out[name] = (ts / 1000, tr)
    return out

MUST = {'lift': (92, 300, 420, 530), 'pump': (80, 180), 'mega': (420, 900, 1190), 'throw': (300, 450)}       # hit moments that always get a key
def pick_keys(t, chans, gap=.016, must=()):
    """One shared list of key times per clip: split where any channel is furthest outside its own tolerance."""
    keep = {0, len(t) - 1} | {int(np.abs(t - m / 1000).argmin()) for m in must}; q = sorted(keep); st = list(zip(q, q[1:]))
    while st:
        a, b = st.pop()
        if b - a < 2 or t[b] - t[a] < 2 * gap: continue
        u = ((t[a + 1:b] - t[a]) / (t[b] - t[a]))[:, None]; E = np.zeros(b - a - 1)
        for X_, tol, quat in chans:
            Y_ = X_[a] * (1 - u) + X_[b] * u
            if quat: Y_ /= np.linalg.norm(Y_, axis=1)[:, None]; e = 2 * np.arccos(np.clip(np.abs((Y_ * X_[a + 1:b]).sum(1)), 0, 1))
            else: e = np.linalg.norm(Y_ - X_[a + 1:b], axis=1)
            E = np.maximum(E, e / tol)
        E[(t[a + 1:b] - t[a] < gap) | (t[b] - t[a + 1:b] < gap)] = 0; i = int(E.argmax())
        if E[i] > 1: keep.add(a + 1 + i); st += [(a, a + 1 + i), (a + 1 + i, b)]
    return sorted(keep)

def glb(src, dst, REST, clips):
    """Own packer (gltfpack writes far too much JSON for 19 clips): 24 bytes a vertex (KHR_mesh_quantization), one skin, shared key times, 16-bit rotations. No compression, no WebAssembly."""
    b = open(src, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + jl]); BIN = b[28 + jl:]; CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
    def rd(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; n = NC[a['type']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); x = np.frombuffer(BIN, CT[a['componentType']], a['count'] * n, o).reshape(-1, n); return x / np.iinfo(x.dtype).max if a.get('normalized') else x
    out = bytearray(); O = dict(asset=dict(version='2.0', generator='hero.py'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=[0], extras=dict(height=5.2))], nodes=[], meshes=[], materials=[], skins=[], animations=[], accessors=[], bufferViews=[], buffers=[])
    def view(data, **k):
        while len(out) % 4: out.append(0)
        O['bufferViews'].append(dict(buffer=0, byteOffset=len(out), byteLength=len(data), **k)); out.extend(data); return len(O['bufferViews']) - 1
    def acc(v, ct, n, ty, off=0, **k): d = dict(bufferView=v, componentType=ct, count=int(n), type=ty, **k); d.update(dict(byteOffset=off) if off else {}); O['accessors'].append(d); return len(O['accessors']) - 1
    ms = [(n['name'].strip('_').split('.')[0], J['meshes'][n['mesh']]['primitives'][0]) for n in J['nodes'] if 'mesh' in n]; allp = np.vstack([rd(p['attributes']['POSITION']) for _, p in ms]); lo_, hi_ = allp.min(0), allp.max(0); off, sc = (lo_ + hi_) / 2, float((hi_ - lo_).max() / 2); jn = [J['nodes'][i]['name'] for i in J['skins'][0]['joints']]
    # nodes: rig > meshes, root > bones
    nid = {}; O['nodes'].append(dict(name='rig', children=[]))
    for b_ in ORDER:
        M = REST[PAR[b_]].inverted() @ REST[b_] if PAR[b_] else Matrix.Rotation(-math.pi / 2, 4, 'X') @ REST[b_]; q = M.to_quaternion(); nid[b_] = len(O['nodes']); O['nodes'].append(dict(name=b_.replace('.', ''), translation=[round(x * K, 5) for x in M.translation], rotation=[round(x, 6) for x in (q.x, q.y, q.z, q.w)])); O['nodes'][nid[PAR[b_]] if PAR[b_] else 0].setdefault('children', []).append(nid[b_])
        src_n = [n for n in J['nodes'] if n.get('name') == b_][0]; assert (Vector(src_n.get('translation', (0, 0, 0))) - M.translation * K).length < 1e-3, b_
    IB = rd(J['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); Q = np.diag([sc, sc, sc, 1.]); Q[:3, 3] = off; ib = {n: IB[i] @ Q for i, n in enumerate(jn)}
    O['skins'].append(dict(skeleton=nid['root'], joints=[nid[b_] for b_ in ORDER], inverseBindMatrices=acc(view(np.stack([ib[b_] for b_ in ORDER]).transpose(0, 2, 1).astype(np.float32).tobytes()), 5126, len(ORDER), 'MAT4')))
    tot = [0, 0]
    for name, p in ms:
        a = {k: rd(v) for k, v in p['attributes'].items()}; n = len(a['POSITION']); X_ = np.zeros(n, np.dtype([('p', '<i2', 4), ('n', 'i1', 4), ('t', '<u2', 2), ('j', 'u1', 4), ('w', 'u1', 4)])); P = np.round((a['POSITION'] - off) / sc * 32767).astype(int); X_['p'][:, :3] = P; X_['n'][:, :3] = np.round(a['NORMAL'] * 127); X_['t'] = np.round(np.clip(a['TEXCOORD_0'], 0, 1) * 65535)
        w = a['WEIGHTS_0'] / a['WEIGHTS_0'].sum(1, keepdims=True); wi = np.floor(w * 255).astype(int); wi[np.arange(n), w.argmax(1)] += 255 - wi.sum(1); remap = np.array([ORDER.index(x) for x in jn]); X_['w'] = wi; X_['j'] = np.where(wi > 0, remap[a['JOINTS_0'].astype(int)], 0)
        v = view(X_.tobytes(), byteStride=24, target=34962); ix = rd(p['indices']).ravel(); mn = J['materials'][p['material']]['name'].split('.')[0] if 'material' in p else 'atlas'
        if mn not in [m['name'] for m in O['materials']]: O['materials'].append(dict(name=mn))
        pr = dict(attributes=dict(POSITION=acc(v, 5122, n, 'VEC3', 0, normalized=True, min=(P.min(0)).tolist(), max=(P.max(0)).tolist()), NORMAL=acc(v, 5120, n, 'VEC3', 8, normalized=True), TEXCOORD_0=acc(v, 5123, n, 'VEC2', 12, normalized=True), JOINTS_0=acc(v, 5121, n, 'VEC4', 16), WEIGHTS_0=acc(v, 5121, n, 'VEC4', 20, normalized=True)), indices=acc(view(ix.astype('<u2').tobytes(), target=34963), 5123, len(ix), 'SCALAR'), material=[m['name'] for m in O['materials']].index(mn))
        O['meshes'].append(dict(name=name, primitives=[pr])); O['nodes'][0]['children'].append(len(O['nodes'])); O['nodes'].append(dict(name=name, mesh=len(O['meshes']) - 1, skin=0)); tot[0] += n; tot[1] += len(ix) // 3
    msz = len(out); anim = bytearray(); vi = len(O['bufferViews']); O['bufferViews'].append({}); seen = {}; nk = 0
    def data(x, ct, ty, **k):
        by = x.tobytes()
        if (by, ty) not in seen: seen[by, ty] = acc(vi, ct, len(x), ty, len(anim), **k); anim.extend(by)
        return seen[by, ty]
    tolw = {'hips': .8, 'spine': 1, 'chest': 1, 'thigh': 1.1, 'shin': 1.3, 'foot': 1.8, 'upperArm': 1, 'foreArm': 1.3, 'hand': 1.8, 'head': 1.6}
    for name, (t, tr) in clips.items():
        ch = []; q_ = 1.0 if CLIPS[name][2] and name not in ('cheer', 'run', 'carryrun') else 1.1 if name == 'run' else 1.5 if 'run' in name else 2.6
        for b_, (T, R) in tr.items():
            M = REST[PAR[b_]].inverted() @ REST[b_]; rq = M.to_quaternion(); rq = V((rq.x, rq.y, rq.z, rq.w)); rt = V(M.translation) * K; base = b_.split('.')[0]
            if np.abs(T - rt).max() > (.004 if base in ('hips', 'bar') else .035): ch.append((b_, 'translation', T, (.03 if base in ('hips', 'bar') else .06) * q_, 0))
            if min(np.abs(R - rq).max(), np.abs(R + rq).max()) > .006: ch.append((b_, 'rotation', R, math.radians(1.4) * tolw.get(base, 3.0) * q_, 1))
        k = pick_keys(t, [c[2:] for c in ch], must=MUST.get(name, ())); nk += len(k); an = dict(name=name, channels=[], samplers=[]); tk = t[k].astype(np.float32); ti = data(tk, 5126, 'SCALAR', min=[0.], max=[float(tk[-1])]); t0 = data(np.zeros(1, np.float32), 5126, 'SCALAR', min=[0.], max=[0.])
        for b_, path, X_, tol, q in ch:
            Y_ = X_[k]; const = np.abs(X_ - X_[0]).max() < (.003 if q else .006); Y_ = Y_[:1] if const else Y_
            o = data(np.round(np.clip(Y_, -1, 1) * 32767).astype('<i2'), 5122, 'VEC4', normalized=True) if q else data(Y_.astype('<f4'), 5126, 'VEC3')
            an['samplers'].append(dict(input=t0 if const else ti, output=o)); an['channels'].append(dict(sampler=len(an['samplers']) - 1, target=dict(node=nid[b_], path=path)))
        print('  %-10s keys %3d channels %3d' % (name, len(k), len(ch))); O['animations'].append(an)
    while len(out) % 4: out.append(0)
    O['bufferViews'][vi] = dict(buffer=0, byteOffset=len(out), byteLength=len(anim)); out += anim
    while len(out) % 4: out.append(0)
    O['buffers'] = [dict(byteLength=len(out))]; js = json.dumps(O, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
    print('hero.glb', os.path.getsize(dst), 'json', len(js), 'mesh', msz, 'anim', len(anim), 'keys/clip', round(nk / len(clips), 1), 'verts', tot[0], 'tris', tot[1])

def ship(REST): glb(OUT + '/mesh.glb', os.path.abspath(ASSETS + '/hero.glb'), REST, bake_clips(REST)); print({n: round(c[0] / 1000, 2) for n, c in CLIPS.items()})

# ================================================================= build
def build():
    S = model(); parts = list(PARTS); stats['model_s'] = round(time.time() - T0, 1); h = [p for p in parts if p.name == 'head'][0].lo; bv = BVHTree.FromPolygons([v.co.copy() for v in h.data.vertices], [p.vertices[:] for p in h.data.polygons])
    for p in parts: weld_poles(p.lo) if p.name not in ('pants', 'boot', 'helmet') else None
    whole = {p.name: p.lo.data.copy() for p in parts if p.name in ('cuff', 'hem', 'sleeve')}; stats['culled'] = cull(parts)      # open rims stay whole, a half-culled rim looks torn
    for p in parts: p.lo.data = whole.get(p.name, p.lo.data)
    if '--parts' in sys.argv:
        for p in parts:
            me = p.lo.data; ul = me.uv_layers[0].data; print('%-12s tris %5d  verts %5d' % (p.name, tris(p.lo) * (2 if p.mirror else 1), len({(l.vertex_index, round(ul[l.index].uv.x, 4), round(ul[l.index].uv.y, 4)) for l in me.loops}) * (2 if p.mirror else 1)))
    t = time.time(); pack(SIZE); stats['uv_s'] = round(time.time() - t, 1); t = time.time(); B = bake(SIZE, SPP, SPP) if '--flat' not in sys.argv else (lambda o: (o.update(ss=2, ao=np.ones((SIZE, SIZE, 3), np.float32), light=np.ones((SIZE, SIZE, 3), np.float32), hit=np.ones((SIZE, SIZE), bool)), o)[1])(raster(SIZE, 2)); stats['bake_s'] = round(time.time() - t, 1)
    img, mask = compose(B); ids = B['id'][::2, ::2]; al = np.full(ids.shape, 255, np.float32)
    for i, p in enumerate(parts):
        z = ZONE.get(p.name)
        if z: m = np.zeros(B['id'].shape, bool); m |= B['id'] == i; q = m.reshape(ids.shape[0], 2, ids.shape[1], 2).any((1, 3)); q = dilate(q[..., None].astype(np.float32), q, 4)[..., 0] > .5; free = ~((B['id'] >= 0) & (B['id'] != i)).reshape(ids.shape[0], 2, ids.shape[1], 2).any((1, 3)); al[q & (free | m.reshape(ids.shape[0], 2, ids.shape[1], 2).any((1, 3)))] = {'skin': 250, 'hair': 240}[z]
    save_png(img, OUT + '/atlas.png'); from PIL import Image
    rgb = (np.clip(img[::-1], 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(np.dstack([rgb, al[::-1].astype(np.uint8)])).save(ASSETS + '/hero.webp', quality=90, method=6, alpha_quality=100, exact=True)
    stats['fill'] = round(float(mask.mean()), 3); stats['webp'] = os.path.getsize(ASSETS + '/hero.webp')
    arm, REST = armature(); hel = [p for p in parts if p.name in HELMET]; H = finish('hero', [p for p in parts if p.name not in HELMET], arm); He = finish('helmet', hel, arm); H.name, He.name = 'hero_', 'helmet_'
    # face plate: a thin patch that hugs the head; the game swaps expressions by moving its UVs
    nx, nz = 14, 9; vs, uv = [], []
    for j in range(nz + 1):
        for i in range(nx + 1): x, z = (i / nx - .5) * .54, 1.195 + .33 * j / nz; q, n, *_ = bv.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))); n = n if q else None; q, n = (q, n) if q else bv.find_nearest(Vector((x, -.12, z)))[:2]; vs.append(q + n * .004); uv.append((i / nx, j / nz))
    me = bpy.data.meshes.new('face'); me.from_pydata(vs, [], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]); ul = me.uv_layers.new(name='UVMap')
    for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
    face = link(me, 'face'); smooth(face); me.materials.append(bpy.data.materials.new('face')); face.vertex_groups.new(name='head').add(list(range(len(vs))), 1, 'REPLACE'); m = face.modifiers.new('arm', 'ARMATURE'); m.object = arm; face.parent = arm
    stats['tris'] = {o.name: tris(o) for o in (H, He, face)}
    for o in (H, He, face, arm): o.data.transform(Matrix.Scale(K, 4))
    if '--blend' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/hero.blend')
    export(OUT + '/mesh.glb', [arm, H, He, face]); return REST

if __name__ == '__main__':
    if '--face' in sys.argv: face_sheet()
    elif '--clips' in sys.argv: reset(); ship(armature()[1])
    else: R_ = build(); face_sheet(); ship(R_); stats['total_s'] = round(time.time() - T0, 1); print(json.dumps(stats))
