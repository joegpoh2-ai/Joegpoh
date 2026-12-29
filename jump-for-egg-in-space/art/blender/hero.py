"""hero.py - "the rookie": a regular, athletic teenager in an egg T-shirt, cargo joggers and chunky trainers. Mesh, bake, rig and all clips.
  $PY art/blender/hero.py 1024 16            draft (model + bake + clips + pack)
  $PY art/blender/hero.py 1024 64            final
  $PY art/blender/hero.py --clips            only rewrite the clips into the last baked mesh (seconds)
  $PY art/blender/hero.py --face             only redraw the expression sheet
  --flat skips the light bake, HERO_OUT / HERO_ASSETS redirect the output folders (work on a copy, move it when it is right)
Everything is modelled in metres (hero 1.93 tall with hair); K scales it to game units (5.2) on export.
Animations are computed here as matrices and written straight into the GLB, so key times are exact milliseconds.

RECOLOUR (skin tone, hair): the atlas alpha marks the texels: 250 = skin, 240 = hair, 255 = everything else. Load hero.webp into a canvas once,
for each marked pixel do  rgb = clamp(rgb * wanted / base)  with base skin #ffc496 and base hair #8a4326, set alpha to 255 and use the canvas as the texture.
ARM GROWTH: the upper arms already carry an animated scale (the biceps swells during a curl), so ADD to it: scale.x and .z = animated value + (factor - 1)
for bicepL/R, foreL/R and `bulk` (chest, back, shoulders), and scale handL/R evenly. The vertex weights shape the swelling: round shoulder, tight sleeve end,
full biceps, sturdy wrist. scenes[0].extras.arms holds the five steps { arm, fore, bulk, hand }; src/hero.js keeps the same numbers in GROW.
HANDS: each hand is two solid sculpts, a fist (made round a bar) and an open palm, on the bones fistL/R and palmL/R under handL/R. The clips show one and scale the
other to .001; OPEN in the pack section lists the clips with an open hand, everything else is a fist. There are no finger bones.
JOINTS: deltL/R takes half of the arm's swing so the shoulder stays round, the collarbone lifts from 65 degrees up, kneeL/R turns half way with the shin. The sleeve
hem is sealed onto the arm and shares its growth curve (GROWB), so nothing opens or pokes through at any growth step.
CURLS: lift 700 ms, hit at 330, bar caught at the thighs at 580. pump 360 ms (repeat curl), hit 150, caught 310. mega 1400 ms, hit 700, double biceps 870-1105, caught 1320."""
import sys, os, json, time, math, struct, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.environ.get('TOY', HERE))
from toy import *
from mathutils import Euler, Quaternion
from mathutils.bvhtree import BVHTree
OUT = os.environ.get('HERO_OUT', os.path.join(HERE, '..', 'build', 'hero')); ASSETS = os.environ.get('HERO_ASSETS', os.path.join(HERE, '..', '..', 'assets')); os.makedirs(OUT, exist_ok=True)
nums = [int(a) for a in sys.argv[1:] if a.isdigit()]; SIZE = nums[0] if nums else 1024; SPP = nums[1] if len(nums) > 1 else 16
NM = os.environ.get('NM', '/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/node_modules')
V = np.array; T0 = time.time(); stats = {}
HK, HZ0 = .95, 1.385; hk = lambda p: V(p) * HK + V((0, .018, HZ0)) * (1 - HK)   # the head is sculpted a little too big, then scaled about the top of the neck
K = 5.2 / 1.945

# ================================================================= skeleton landmarks (left side, x > 0 = the hero's left)
SH = V((.248, .008, 1.236)); L_UP, L_FO, L_HA = .270, .242, .098            # upper arm, forearm, wrist to the middle of the fist
_u = lambda *v: V(v) / np.linalg.norm(v)
EL = SH + L_UP * _u(.058, .018, -.282); WR = EL + L_FO * _u(.038, -.028, -.260); GR = WR + L_HA * _u(.012, -.010, -.114)
HI, KN, AN = V((.094, .004, .868)), V((.110, -.012, .485)), V((.119, .022, .118)); BR = .14 / K; NECK = V((0, .018, 1.365)); FT = .0235
HZ, SZ, CZ_ = .885, .985, 1.12                                       # pivots: hips, spine, chest
BONES = [('root', None, (0, 0, 0), (0, 0, .2)), ('hips', 'root', (0, 0, HZ), (0, 0, SZ)), ('spine', 'hips', (0, 0, SZ), (0, 0, CZ_)), ('chest', 'spine', (0, 0, CZ_), (0, 0, 1.30)), ('bulk', 'chest', (0, .005, 1.19), (0, .005, 1.29)), ('head', 'chest', tuple(NECK), (0, .016, 1.60)),
         ('hair', 'head', (0, .06, 1.71), (0, .06, 1.89)), ('headTop', 'head', (0, 0, 1.915), (0, 0, 2.02)), ('back', 'chest', (0, .155, 1.17), (0, .155, 1.29)), ('bar', 'root', (0, GR[1], GR[2]), (0, GR[1], GR[2] + .2))]
FR = BR + FT                                                       # radius of the finger path round a bar
def fpt(th, r=FR): return V((GR[0], GR[1] - math.cos(th) * r, GR[2] - math.sin(th) * r))    # 0 = front of the bar, 90 deg = under it, 180 = behind
APOSE = 44                                                           # the arms are built hanging, then swung out by this angle: clean armpits and a soft shoulder in every pose
ROT = Matrix.Translation(Vector(SH)) @ Matrix.Rotation(math.radians(-APOSE), 4, 'Y') @ Matrix.Translation(-Vector(SH)); rotp = lambda p: V((ROT @ Vector([float(q) for q in p]))[:]); EL2, WR2 = rotp(EL), rotp(WR)
TWI = Matrix.Translation(Vector(WR)) @ Matrix.Rotation(math.pi / 2, 4, Vector(EL - WR).normalized()) @ Matrix.Translation(-Vector(WR)); ROTH = ROT @ TWI; roth = lambda p: V((ROTH @ Vector([float(q) for q in p]))[:])   # hands are built gripping a bar with the palm to the back; they rest turned a quarter, palm to the body, half way between every grip
for s, q in (('L', 1), ('R', -1)):
    m = lambda p: (float(p[0] * q), float(p[1]), float(p[2])); a = lambda p: m(rotp(p)); ah = lambda p: m(roth(p))
    BONES += [('upperArm.' + s, 'chest', a(SH), a(EL)), ('delt.' + s, 'upperArm.' + s, a(SH), a(EL)), ('bicep.' + s, 'upperArm.' + s, a(SH), a(EL)), ('foreArm.' + s, 'upperArm.' + s, a(EL), a(WR)), ('fore.' + s, 'foreArm.' + s, a(EL), a(WR)), ('hand.' + s, 'foreArm.' + s, ah(WR), ah(GR)),
              ('fist.' + s, 'hand.' + s, ah(WR), ah(GR)), ('palm.' + s, 'hand.' + s, ah(WR), ah(GR)),      # two solid hands, one shown at a time: the other is scaled away into the wrist
              ('thigh.' + s, 'hips', m(HI), m(KN)), ('knee.' + s, 'thigh.' + s, m(KN), m(AN)), ('shin.' + s, 'thigh.' + s, m(KN), m(AN)), ('foot.' + s, 'shin.' + s, m(AN), m(AN + V((0, -.14, -.06))))]
PAR = {n: p for n, p, _, _ in BONES}; ORDER = [b[0] for b in BONES]

g = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
lerp = lambda a, b, t: tuple(V(a) + (V(b) - V(a)) * t)
along = lambda a, b, P: ((P - a) @ (b - a)) / ((b - a) @ (b - a))
TEE, TEE_HI, TEE_LO, WHITE, YOLK, YOLK2, NAVY, NAVY2, NAVY3, SKIN, SKIN2, HAIR = '#ff4436', '#ff7a58', '#c01f34', '#fffaf0', '#ffc21f', '#f08a12', '#46456e', '#6f70a6', '#2a2848', '#ffc496', '#ef8a62', '#8a4326'
_mix = mixc
def mixc(b, col, k): return _mix(b, col, np.full(len(b), k, np.float32) if np.isscalar(k) else np.asarray(k, np.float32))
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


def push(o, L):
    """Sculpt with soft pushes: [(centre, radius or (rx, ry, rz), vector, mirror)]."""
    me = o.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); D = np.zeros_like(P)
    for c, r, v, *mm in L:
        for sx in ((1, -1) if (mm and mm[0]) else (1,)):
            c_, v_ = V(c) * V((sx, 1, 1)), V(v) * V((sx, 1, 1)); d = np.linalg.norm((P - c_) / V(r if not np.isscalar(r) else (r, r, r)), axis=1); k = np.clip(1 - d, 0, 1); D += (k * k * (3 - 2 * k))[:, None] * v_
    me.vertices.foreach_set('co', (P + D).astype(np.float32).ravel()); me.update(); return o
def remesh(name, obs, voxel, it, tri, sculpt=None, sym=True, after=2, sliver=.0022):
    """fuse() with a sculpt step (pushes or a function on the mesh) before the light version is made."""
    hi = join(name + '_hi', obs); m = hi.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True; m = hi.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = it; apply_mods(hi); smooth(hi)
    if sculpt:
        for s_ in (sculpt if isinstance(sculpt, tuple) else (sculpt,)): s_(hi) if callable(s_) else push(hi, s_)
        if after: m = hi.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = after; apply_mods(hi); smooth(hi)
    lo = link(hi.data.copy(), name); m = lo.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tri / tris(lo))
    if sym: m.use_symmetry = True; m.symmetry_axis = 'X'
    apply_mods(lo); smooth(lo); no_slivers(lo, sliver); return lo, hi

# ================================================================= hair: a sculpted mop. A base volume plus thick locks that ride on it, all melted into one skin
# th 0 = forehead, 90 = the hero's left, 180 = back of the head; el = height angle; off = distance from the scalp
HC, HR = V((0, .040, 1.676)), V((.194, .210, .178))
def sk(th, el, off=0): t, e = math.radians(th), math.radians(el); n = V((math.sin(t) * math.cos(e), -math.cos(t) * math.cos(e), math.sin(e))); m = n / HR; m /= np.linalg.norm(m); return HC + HR * n + m * off
LOCKS = [
    # (path [(th, el, off)...], half width, half depth)
    # nape: short, hugging the neck, flicks out a little
    ([(180, 6, .004), (181, -18, .012), (183, -38, .018), (190, -54, .034)], .052, .026), ([(152, 6, .004), (150, -16, .012), (146, -36, .018), (137, -50, .036)], .050, .026), ([(208, 6, .004), (210, -16, .012), (214, -36, .018), (224, -51, .038)], .050, .026),
    ([(124, 6, .002), (122, -12, .010), (118, -27, .016), (108, -38, .030)], .046, .024), ([(236, 6, .002), (238, -12, .010), (242, -28, .016), (253, -39, .032)], .046, .024),
    # middle of the back, longer, breaking outwards
    ([(168, 36, .010), (165, 12, .024), (160, -8, .030), (150, -25, .060)], .062, .034), ([(196, 38, .010), (199, 14, .026), (204, -6, .034), (214, -23, .066)], .064, .036), ([(138, 38, .006), (134, 14, .020), (128, -4, .028), (115, -18, .056)], .058, .032), ([(226, 38, .006), (230, 14, .022), (236, -4, .030), (249, -18, .060)], .060, .033),
    ([(110, 36, .004), (106, 16, .016), (101, 2, .026), (91, -9, .050)], .052, .029), ([(252, 38, .004), (256, 16, .016), (260, 2, .026), (270, -10, .052)], .052, .029),
    # upper back: the shelf that gives the silhouette its kick
    ([(184, 66, .014), (182, 46, .034), (178, 28, .044), (168, 13, .088)], .064, .038), ([(148, 64, .010), (144, 44, .030), (138, 28, .040), (124, 15, .082)], .060, .036), ([(214, 64, .012), (219, 44, .032), (226, 27, .044), (242, 13, .092)], .062, .037),
    ([(112, 60, .008), (108, 42, .024), (102, 28, .034), (90, 17, .070)], .056, .032), ([(252, 60, .008), (256, 42, .026), (262, 28, .038), (274, 16, .078)], .056, .033),
    # crown: three tufts that stand up and break backwards
    ([(200, 86, .010), (182, 72, .046), (177, 60, .078), (168, 52, .122)], .056, .036), ([(236, 76, .010), (228, 64, .040), (236, 53, .066), (250, 47, .108)], .054, .034), ([(140, 78, .010), (134, 64, .038), (126, 54, .062), (110, 48, .100)], .052, .033),
    # top: thick locks from the crown forward, high in the middle, falling over the hero's left brow
    ([(200, 80, .020), (345, 80, .062), (0, 58, .084), (14, 38, .080), (30, 23, .060)], .060, .040), ([(215, 76, .020), (305, 74, .044), (326, 54, .060), (340, 36, .060), (354, 21, .046)], .060, .038), ([(165, 76, .020), (55, 80, .048), (40, 58, .068), (44, 40, .068), (58, 25, .050)], .058, .038),
    ([(140, 68, .012), (92, 64, .042), (76, 46, .056), (70, 28, .056), (76, 12, .044)], .052, .032), ([(236, 68, .012), (276, 62, .042), (292, 45, .056), (302, 27, .056), (306, 10, .042)], .052, .032),
    ([(190, 84, .016), (90, 82, .046), (100, 68, .080), (88, 58, .128)], .050, .038), ([(210, 84, .016), (280, 80, .042), (262, 66, .070), (258, 54, .106)], .050, .036),
    # fringe: big pointed locks swept to the hero's left, breaking over the brow
    ([(300, 50, .012), (318, 32, .042), (338, 14, .048), (2, -3, .034)], .048, .029), ([(328, 52, .014), (346, 34, .052), (8, 15, .056), (34, -4, .040)], .050, .030), ([(4, 52, .012), (22, 34, .046), (42, 16, .050), (64, -1, .040)], .049, .029), ([(284, 44, .010), (294, 26, .030), (306, 8, .032), (318, -13, .020)], .043, .025),
    ([(34, 50, .010), (52, 32, .032), (68, 14, .036), (84, -5, .034)], .045, .027),
    # temples and sideburns, over the tops of the ears
    ([(66, 38, .004), (70, 18, .014), (73, -2, .014), (74, -22, .006)], .040, .021), ([(290, 38, .004), (287, 18, .014), (285, -2, .014), (284, -24, .006)], .040, .021), ([(86, 40, .004), (90, 20, .022), (95, 4, .030), (106, -8, .052)], .050, .028), ([(272, 40, .004), (268, 20, .022), (264, 4, .030), (253, -8, .054)], .050, .028),
]
def lock_paths():
    out = []
    for pts, w, d in LOCKS: P = [sk(*p) for p in pts]; mid = pts[len(pts) // 2]; out.append((V(P), w, d, sk(mid[0], mid[1], 1) - sk(mid[0], mid[1], 0)))
    return out

ZONE = {}                                     # part name -> 'skin' | 'hair'
def xform(names, M):
    """Finished parts are moved as a whole (arms: hanging -> A-pose, head: scaled). Paint, weights and folds keep reading the coordinates they were made in."""
    Mi = np.array(M.inverted()); R_ = Mi[:3, :3] / np.linalg.norm(Mi[0, :3]); back = lambda P: P @ Mi[:3, :3].T + Mi[:3, 3]; turn = lambda N: N @ R_.T
    for p in PARTS:
        if p.name in names:
            for o in (p.lo, p.hi): o.data.transform(M)
            if callable(p.paint): p.paint = (lambda f: lambda P, N: f(back(P), turn(N)))(p.paint)
            if callable(p.bone): p.bone = (lambda f: lambda P: f(back(P)))(p.bone)
def model():
    S = reset(); from mathutils import Vector as Vec
    # ------------------------------------------------------------- hand-laid nets: quads with clean loops, pulled onto a sculpted surface
    def bvh(o, M=None): me = o.data; return BVHTree.FromPolygons([(M @ v.co) if M else v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
    def hit(bv, c, d, far=1.): q = bv.ray_cast(Vector([float(q) for q in c]), Vector([float(q) for q in d]).normalized(), far)[0]; return V(q[:]) if q is not None else None      # from the inside outwards
    class Net:
        def __init__(s): s.P, s.k, s.F, s.fix = [], {}, [], set()
        def v(s, key, p=None, fix=False):
            if key not in s.k: s.k[key] = len(s.P); s.P.append(V(p)); 
            if fix: s.fix.add(s.k[key])
            return s.k[key]
        def quad(s, *q):
            q = [i for n, i in enumerate(q) if i != q[n - 1]]
            if len(set(q)) > 2: s.F.append(q)
        def nb(s):
            N = [set() for _ in s.P]
            for f in s.F:
                for a, b in zip(f, f[1:] + f[:1]): N[a].add(b); N[b].add(a)
            return [sorted(n) for n in N]
        def relax(s, bv, it=12, lam=.5, mirror=True, own=None):      # even out, stay on the surface. own = {vertex: function that puts it back on its line}
            N = s.nb(); own = own or {}
            for _ in range(it):
                Q = [p if i in s.fix else p + lam * (np.mean([s.P[j] for j in N[i]], 0) - p) for i, p in enumerate(s.P)]
                for i in range(len(Q)):
                    if i in s.fix: continue
                    q = V(bv.find_nearest(Vector(Q[i]))[0][:]); s.P[i] = own[i](q) if i in own else q
        def mesh(s, name):
            bm = bmesh.new(); vs = [bm.verts.new(tuple(float(q) for q in p)) for p in s.P]; [bm.faces.new([vs[i] for i in f]) for f in s.F]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces: f.smooth = True
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)
    def diffuse(net, known, it=600):              # weights that run evenly from loop to loop between the vertices whose value is known
        N = net.nb(); w = np.array([known.get(i, .5) for i in range(len(net.P))], float); idx = [i for i in range(len(w)) if i not in known]
        for _ in range(it):
            for i in idx: w[i] = sum(w[j] for j in N[i]) / len(N[i])
        return w
    def lookup(o, W):                             # weights by vertex, found again by position
        from mathutils.kdtree import KDTree
        kd = KDTree(len(o.data.vertices)); [kd.insert(v.co, v.index) for v in o.data.vertices]; kd.balance()
        return lambda P: (lambda ix: {b: w[ix] for b, w in W.items()})(np.array([kd.find(Vector([float(q) for q in p]))[1] for p in P]))
    def subd(o, name): h_ = link(o.data.copy(), name); m = h_.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 2; apply_mods(h_); smooth(h_); return h_
    # ------------------------------------------------------------- arms: a full biceps in front, triceps behind, thick forearm, sturdy wrist. The skin starts just inside the sleeve and runs into the hand
    SE = .53                                      # where the sleeve ends, as a share of the upper arm
    GROWB = ([-.30, .0, .25, .42, .53, .68, .82, .95, 1.10], [.20, .40, .62, .74, .79, .85, .92, .94, .72])      # how much of the biceps swelling each ring takes: round shoulder, sleeve and arm always the same, full biceps below the hem
    SKA, SKL = .30, .25                           # every piece of skin gets the same light, so face, neck, arms and hands match
    def armw(P):
        t = along(SH, EL, P); u = along(EL, WR, P); e = ss(.80, 1.20, t); h = ss(.83, 1.0, u); b = np.interp(t, *GROWB); f = np.interp(u, [-.2, .1, .32, .60, .90], [.62, .82, 1, .80, .45])
        return {'bicep.L': b * (1 - e), 'upperArm.L': (1 - b) * (1 - e), 'fore.L': f * e * (1 - h), 'foreArm.L': (1 - f) * e * (1 - h), 'hand.L': e * h}
    def skin0(P, N): return mixc(fill(P, SKIN), '#ffd2ac', ss(0, .9, -N[:, 1]) * .35)
    def skin(P, N):
        c = skin0(P, N); t = along(SH, EL, P); c = mixc(c, SKIN2, g(t, 1.02, .10) * ss(.2, .9, N[:, 1]) * .22); q = np.abs(N[:, 1] + .05)      # the line between biceps and triceps
        return mixc(c, SKIN2, (1 - ss(.0, .34, q)) * g(t, .70, .15) * .28 + g(t, .92, .035) * ss(.45, .9, -N[:, 1]) * .28)
    ZONE['arm'] = 'skin'; UA, FA = (lambda t: lerp(SH, EL, t)), (lambda t: lerp(EL, WR, t)); ea = V(UA(1))
    a_ = loft('arm', [(*UA(SE - .15), .076, .083, 2.1), (*UA(SE - .02), .0865, .0935, 2.1), (*UA(.61), .0885, .0950, 2.1), (*UA(.72), .0822, .0890, 2.1), (*UA(.86), .0672, .0720, 2.1), (*UA(1.0), .0590, .0620, 2.1), (*FA(.14), .0670, .0660, 2.1), (*FA(.30), .0760, .0710, 2.1), (*FA(.52), .0675, .0625, 2.1), (*FA(.76), .0525, .0490, 2.1), (*FA(1.0), .0475, .0440, 2.1), (*FA(1.12), .0400, .0365, 2.1)], seg=16, sub=2, cap=(0, 0))
    push(a_, [(tuple(V(UA(.80)) + (0, -.078, 0)), (.080, .07, .105), (0, -.021, 0)), (tuple(V(UA(.48)) + (.012, .080, 0)), (.08, .06, .11), (.004, .016, 0)), (tuple(ea + (0, .055, .004)), (.040, .045, .040), (0, .008, 0)), (tuple(V(FA(.24)) + (.055, -.030, 0)), (.06, .07, .085), (.010, -.005, 0)), (tuple(V(FA(.26)) + (-.050, .0, 0)), (.05, .06, .09), (-.006, 0, 0))])
    trim(a_, lambda c, n: abs(n.z) > .8 and (c.z > UA(SE - .14)[2] or c.z < FA(1.12)[2])); AB, ABR = bvh(a_), bvh(a_, ROT); Part(a_, armw, skin, mirror=True, ao=SKA, lit=SKL, texel=1.)
    # wrist tape: one closed ring that rides on the forearm, its edges dip under the skin
    FX = (WR - EL) / np.linalg.norm(WR - EL); TU0, TU1, NT = .585, .805, 18; e1 = np.cross((0, 1, 0), FX); e1 /= np.linalg.norm(e1); e2 = np.cross(FX, e1); tn = Net(); TR = [(TU0 - .012, -.0040), (TU0, .0062), (TU0 + .055, .0085), ((TU0 + TU1) / 2, .0085), (TU1 - .055, .0085), (TU1, .0062), (TU1 + .012, -.0040)]
    for r_, (u, d) in enumerate(TR):
        c = V(FA(u))
        for j in range(NT): q = j / NT * 2 * math.pi; dr = e1 * math.cos(q) + e2 * math.sin(q); p = hit(AB, c, dr); tn.v((r_, j), p + dr * d)
        if r_: [tn.quad(tn.k[r_ - 1, j], tn.k[r_ - 1, (j + 1) % NT], tn.k[r_, (j + 1) % NT], tn.k[r_, j]) for j in range(NT)]
    def turns(P): u = along(EL, WR, P); a = np.arctan2((P - V(EL)) @ e2, (P - V(EL)) @ e1) / (2 * math.pi); return ((u - TU0) / (TU1 - TU0) * 3.0 + a) % 1
    def tapep(P, N): q = turns(P); u = along(EL, WR, P); c = mixc(fill(P, '#ffffff'), '#e6dff2', ss(.2, 1, q) * .55); c = mixc(c, '#8f84b4', ((1 - ss(.03, .09, q)) * .75 + ss(.97, 1, q) * .6) * ss(TU0 + .012, TU0 + .03, u) * (1 - ss(TU1 - .03, TU1 - .012, u))); return mixc(c, '#a79dc8', (1 - ss(TU0 - .002, TU0 + .010, u) + ss(TU1 - .010, TU1 + .002, u)) * .6)
    tp = tn.mesh('tape'); charts(tp, lambda c, n: n.y < 0); Part(tp, armw, tapep, mirror=True, ao=.35, lit=.40, texel=1.05)
    # ------------------------------------------------------------- weights of the trunk
    def trunk(P):
        z = P[:, 2]; c = ss(1.00, 1.16, z); h = 1 - ss(.87, 1.01, z); return {'chest': c, 'hips': h, 'spine': np.clip(1 - c - h, 0, 1)}
    def hemw(P, W):                               # the skirt of the shirt lies on the thighs: in front, where they lift, almost completely
        x, y, z = P.T; ax = np.abs(x); f = 1 - ss(-.10, .03, y); hm = np.minimum((.40 + .30 * f) * (1 - ss(.815, .945, z)), W['hips']); l = ss(-.11, .11, x); W['hips'] = W['hips'] - hm; W['thigh.L'] = hm * l; W['thigh.R'] = hm * (1 - l); return W
    def pantsw(P):
        x, y, z = P.T; W = trunk(P); top = .885 - .35 * np.clip(.07 - np.abs(x), 0, 1); leg = 1 - ss(top - .125, top + .015, z); kz = (z - KN[2]) / .085; up, dn = ss(.10, 1, kz), ss(.10, 1, -kz); l = ss(-.022, .022, x); W = {k: v * (1 - leg) for k, v in W.items()}
        for s, q in (('L', l), ('R', 1 - l)): W['thigh.' + s] = leg * up * q; W['shin.' + s] = leg * dn * q; W['knee.' + s] = leg * (1 - up - dn) * q      # the knee bone turns half way, so the knee stays round
        return W
    # ------------------------------------------------------------- T-shirt: sculpt the shape first (chest, shoulders and sleeves melted together), then lay the net over it
    TAX = (EL2 - SH) / np.linalg.norm(EL2 - SH); up_ = np.cross(TAX, (0, 1, 0)); up_ /= np.linalg.norm(up_); fw_ = np.cross(up_, TAX); PT = lambda t, dy=0, dz=0: tuple(SH + TAX * L_UP * t + V((0, dy, dz)))
    def slv(P): Q_ = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1); t = along(SH, EL2, Q_); r = Q_ - SH - np.outer(t * L_UP, TAX); return t, np.arctan2(r[:, 1], r @ up_), np.linalg.norm(r, axis=1), ss(.236, .272, Q_[:, 0] + .22 * (P[:, 2] - 1.25))
    body = [loft('body', [(0, .008, .800, .203, .162, 2.5), (0, .006, .865, .193, .153, 2.5), (0, .001, .965, .171, .134, 2.5), (0, -.003, 1.060, .194, .142, 2.6), (0, -.003, 1.155, .226, .152, 2.6), (0, .004, 1.222, .232, .142, 2.5), (0, .010, 1.272, .214, .124, 2.3), (0, .016, 1.312, .172, .104, 2.2), (0, .019, 1.343, .110, .090, 2.1)], seg=48, sub=4, cap=(.05, 0), capn=2)]
    body += [(lambda o: (o.data.transform(Matrix.Scale(q, 4, (1, 0, 0))), o)[1])(loft('slv', [(*PT(-.66, .012, .008), .058, .072, 2.1), (*PT(-.32, .008, -.010), .078, .092, 2.1), (*PT(-.02, .004, -.012), .092, .101, 2.1), (*PT(.18, .000, -.007), .0970, .1050, 2.15), (*PT(.36, -.003), .0975, .1055, 2.2), (*PT(SE, -.004), .0945, .1025, 2.2), (*PT(SE + .12, -.004), .0930, .1005, 2.2)], seg=40, sub=4, cap=(.3, .03), capn=2)) for q in (1, -1)]
    junk, sh_ = remesh('tee0', body, .0075, 6, 1500, sym=False, sculpt=[((.094, -.150, 1.178), (.105, .11, .080), (0, -.017, 0), 1), ((0, -.155, 1.185), (.020, .09, .08), (0, .008, 0)), ((.095, .135, 1.20), (.095, .09, .12), (0, .014, 0), 1), ((0, .13, 1.12), (.030, .09, .18), (0, -.010, 0)), ((.285, .0, 1.262), (.085, .11, .085), (.009, 0, .006), 1)])
    TB = bvh(sh_); [bpy.data.objects.remove(o, do_unlink=True) for o in (junk, sh_)]
    nF, nB, nU, nT, nS = 6, 4, 5, 5, 7; ZL = [.822, .838, .872, .918, .968, 1.016, 1.058, 1.098]; R0 = len(ZL) - 1; tee_, HOLE, HEMR, RING = Net(), {}, {}, {}
    AF = np.radians(np.r_[np.linspace(0, 58, nF + 1), np.linspace(58, 124, nB + 1)[1:], np.linspace(124, 180, nF + 1)[1:]])      # angles round the body: front, under the arm, back
    for s in (1, -1):
        K_ = lambda *k: k if k[-1] in (0, len(AF) - 1) and k[0] == 'b' else (s,) + k        # the middle line is shared
        S_ = V((s, 1, 1)); put = lambda k, p, fix=False: tee_.v(K_(*k), V(p) * S_, fix)
        def ring(a, z, c=(0, .004)): d = V((math.sin(a), -math.cos(a), 0)); return hit(TB, (c[0], c[1], z), d, .6)
        nc = len(AF)
        for r, z in enumerate(ZL):
            for j, a in enumerate(AF): put(('b', r, j), ring(a, z), fix=False)
        neck = lambda a: V((.1005 * math.sin(a), .017 - .0885 * math.cos(a), 1.337)); NA = lambda i: math.radians(i / 3 * 62)
        for sd in (0, 1):                         # chest and back above the arm hole
            for i in range(nF + 1):
                j = i if sd == 0 else nc - 1 - i; a = AF[j]; ztop = np.interp(i, [0, 3, 4, 5, 6], [1.337, 1.337, 1.326, 1.314, 1.298])
                for r in range(1, nU + 1):
                    z = ZL[-1] + (ztop - ZL[-1]) * r / nU; top = r == nU
                    if top and i <= 3: p = neck(NA(i) if sd == 0 else math.pi - NA(i)); put(('b', R0 + r, j), p, fix=True)
                    else: put(('b', R0 + r, j), ring(a * (1 if r < nU else 1), min(z, 1.330)))
        PT_ = lambda k: tee_.P[tee_.k[K_(*k)]] * S_
        for i in range(3, nF + 1):                # over the shoulder
            for m in range(1, nT):
                f0, f1 = PT_(('b', R0 + nU, i)), PT_(('b', R0 + nU, nc - 1 - i)); w = m / nT
                if i == 3: put(('t', m, i), neck(NA(3) + (math.pi - 2 * NA(3)) * w), fix=True)
                else: q = f0 + (f1 - f0) * w; p = hit(TB, (q[0], q[1], 1.2), (0, 0, 1), .4); put(('t', m, i), p if p is not None else q)
        T_ = lambda m, i: tee_.k[K_('b', R0 + nU, i)] if m == 0 else tee_.k[K_('b', R0 + nU, nc - 1 - i)] if m == nT else tee_.k[K_('t', m, i)]
        for r in range(R0): [tee_.quad(*(tee_.k[K_('b', a, b)] for a, b in ((r, j), (r, j + 1), (r + 1, j + 1), (r + 1, j)))) for j in range(nc - 1)]
        for r in range(R0, R0 + nU): [tee_.quad(*(tee_.k[K_('b', a, b)] for a, b in ((r, j), (r, j + 1), (r + 1, j + 1), (r + 1, j)))) for j in list(range(nF)) + list(range(nc - 1 - nF, nc - 1))]
        for i in range(3, nF): [tee_.quad(T_(m, i), T_(m, i + 1), T_(m + 1, i + 1), T_(m + 1, i)) for m in range(nT)]
        loop = [tee_.k[K_('b', R0 + r, nF)] for r in range(nU)] + [T_(m, nF) for m in range(nT + 1)] + [tee_.k[K_('b', R0 + r, nc - 1 - nF)] for r in range(nU - 1, -1, -1)] + [tee_.k[K_('b', R0, j)] for j in range(nc - 2 - nF, nF, -1)]; HOLE[s] = loop; n = len(loop)
        Q_ = V([tee_.P[i] for i in loop]) * S_; t0, ph, *_ = slv(Q_); ph = np.unwrap(ph); full = 2 * math.pi * np.sign(ph[-1] - ph[0]); even = ph[0] + np.arange(n) / n * full; even += (ph - even).mean(); prev = loop; RING[s] = [loop]
        for k in range(1, nS + 4):                # sleeve rings; the last two are the hem, then the lip that closes on the arm
            if k <= nS - 2: w = k / (nS - 1); t = t0 * (1 - w) + (SE - .105) * w; a = ph * (1 - w) + even * w
            else: t = np.full(n, {nS - 1: SE - .105, nS: SE - .012, nS + 1: SE + .008, nS + 2: SE + .006, nS + 3: SE - .05}[k]); a = even
            cur = []
            for i in range(n):
                c = SH + TAX * L_UP * t[i]; d = up_ * math.cos(a[i]) + V((0, 1, 0)) * math.sin(a[i])
                if k < nS - 1: p = hit(TB, c, d, .35)
                else: ra = np.linalg.norm(hit(ABR, c, d, .35) - c); rt = np.linalg.norm(hit(TB, c, d, .35) - c); p = c + d * {nS - 1: min(max(rt, ra + .0078), ra + .0110), nS: ra + .0072, nS + 1: ra + .0050, nS + 2: ra - .0030, nS + 3: ra - .0090}[k]
                cur.append(tee_.v((s, 's', k, i), p * S_, fix=k >= nS - 1))
            [tee_.quad(prev[i], prev[(i + 1) % n], cur[(i + 1) % n], cur[i]) for i in range(n)]; prev = cur; RING[s].append(cur)
    rows = {r: [i for k, i in tee_.k.items() if (k[0] == 'b' and k[1] == r) or (len(k) == 4 and k[1] == 'b' and k[2] == r)] for r in range(R0 + nU + 1)}; own = {}
    for r in range(R0 + 1):
        for i in rows[r]: own[i] = (lambda z: lambda q: V((q[0], q[1], z)))(ZL[r])
    for k, i in tee_.k.items():
        if k[0] == 'b' and k[2] in (0, len(AF) - 1): own[i] = (lambda f: lambda q: f(q) * V((0, 1, 1)))(own.get(i, lambda q: q))
    tee_.relax(TB, 14, .5, own=own)
    order = sorted(rows[0], key=lambda i: math.atan2(tee_.P[i][0], -tee_.P[i][1])); m = len(order); prev = order      # the hem of the shirt turns in and closes on the trousers
    for r_, (z, k) in enumerate(((.8175, .985), (.8200, .945), (.866, .62))):
        cur = [tee_.v(('lip', r_, i), V((tee_.P[q][0] * k, (tee_.P[q][1] - .006) * k + .006, z))) for i, q in enumerate(order)]; [tee_.quad(prev[i], cur[i], cur[(i + 1) % m], prev[(i + 1) % m]) for i in range(m)]; prev = cur
    TRAP = (.05, .15); known = {}                                    # how much of the arm each vertex follows: 0 on the chest, 1 from the fifth sleeve ring on, evenly spread over the loops between
    for i, p in enumerate(tee_.P):
        if p[2] < 1.03 or abs(p[0]) < .075 + .040 * float(ss(1.18, 1.27, p[2])): known[i] = 0.
    for k, i in tee_.k.items():
        if k[0] == 'b': known[i] = 0.
        if len(k) == 4 and k[1] in 'bt' and (k[3] <= 3 or k[3] >= len(AF) - 4) and i in tee_.fix: known[i] = 0.
        if len(k) == 4 and k[1] == 's' and k[2] >= 5: known[i] = 1.
        c_ = k[3] if len(k) == 4 and k[1] == 't' else min(k[3], len(AF) - 1 - k[3]) if len(k) == 4 and k[1] == 'b' and k[2] >= R0 + 3 else 0
        if c_ >= 4 and i not in tee_.fix: known[i] = {4: 0., 5: TRAP[0], 6: TRAP[1]}[c_] * (1. if k[1] == 't' or k[2] == R0 + nU else .8 + .2 * (k[2] - R0) / nU)      # the strap beside the collar stays with the chest, the bend happens on the sleeve
    AL = diffuse(tee_, known)
    def tee_fold(P, N):
        x, y, z = P.T; ax = np.abs(x); a = np.arctan2(y, x); t, ph, r, s = slv(P); s_ = np.sign(x); out_ = z > .8205
        body = np.sin((z - ax * 1.1) * 78 + 1.5 * np.sin(y * 16)) * g(z, 1.080, .050) * ss(.08, .16, ax) * .0045 + np.sin(z * 62 + 1.8 * np.sin(a * 2 + 1.1) + 2.6 * np.sin(a + .4)) * g(z, .950, .075) * .0070 + np.sin(a * 7 + 3 * np.sin(z * 14)) * (1 - ss(.83, .97, z)) * .0050 * out_ + (1 - ss(.0040, .0080, np.abs(z - .846))) * -.0030
        arm_ = np.sin(t * 24 + 1.6 * np.sin(ph * 2 + s_) + .8 * s_) * g(t, .10, .16) * (.35 + .65 * ss(-.2, .8, -np.cos(ph))) * .0035 - (1 - ss(.012, .026, np.abs(t - SE + .105))) * .0022
        return body * (1 - s) + arm_ * s * (t < SE - .06)
    ED, EW = 1.110, .084                                                    # egg print: centre height, half width
    def eggp(x, z, k=1.):
        u, v = (x * math.cos(.16) + (z - ED) * math.sin(.16)) / EW, (-x * math.sin(.16) + (z - ED) * math.cos(.16)) / EW; return u, v, np.hypot(u / (1 - .17 * np.clip(v / 1.28, -1, 1)), v / 1.28) / k
    def tee(P, N):
        x, y, z = P.T; t, ph, r, s = slv(P); s = np.maximum(s, (t > .42) & (r < .14) & (np.abs(x) > .25)); c = fill(P, TEE); c = mixc(c, TEE_HI, ss(1.05, 1.32, z) * .34 + .05 * noise(P, 22)); c = mixc(c, TEE_LO, (1 - ss(.86, 1.02, z)) * .30); hem = np.abs(z - .842); c = mixc(c, TEE_LO, (1 - ss(.0015, .0035, hem)) * .7 * (1 - s))
        c = mixc(c, TEE_LO, (y < 0) * (g(z, 1.112 + .20 * np.abs(x) ** 1.5, .016) * ss(.07, .11, np.abs(x)) * (1 - ss(.16, .20, np.abs(x))) * .30 + g(x, 0, .012) * g(z, 1.215, .040) * .25) * (1 - s))      # a hint of the chest under the cloth
        u, v, r_ = eggp(x, z); f = y < -.02; zz = .30 + .17 * (np.abs(((u * 1.55 + .25) % 1) - .5) * 4 - 1); gap = np.abs(v - zz)
        c = mixc(c, '#8f0c2a', f * (1 - ss(1.10, 1.14, r_)) * .85); e = f * (1 - ss(.985, 1.015, r_)); w = mixc(fill(P, '#fffdf6'), '#ffdca6', ss(.45, 1.0, np.hypot(u + .32, v * .8 - .35) / 1.55) * .8)
        for a, b, q in ((-.30, -.42, .20), (.34, -.12, .155), (.16, -.78, .17), (-.55, .02, .10)): w = mixc(w, YOLK, 1 - ss(q * .93, q * 1.05, np.hypot(u - a, v - b)))
        c = c * (1 - e[:, None]) + w * e[:, None]; c = mixc(c, '#c81f35', e * (1 - ss(.060, .085, gap)))
        c = mixc(c, TEE_LO, s * (1 - ss(.010, .022, np.abs(t - SE + .105))) * .8); c = mixc(c, WHITE, s * ss(SE - .097, SE - .088, t)); inn = np.stack([np.sign(x) * N[:, 0], N[:, 1], N[:, 2]], 1); c = mixc(c, '#a3122c', s * (t > .4) * (r < .080)); return mixc(c, '#a3122c', (z < .870) * (ss(.75, .95, -N[:, 2]) + ((np.hypot(x / .203, (y - .006) / .162) < .86) * 1.)).clip(0, 1) * (1 - s))
    lo = tee_.mesh('tee'); P0 = V(tee_.P); W0 = hemw(P0, trunk(P0)); z = P0[:, 2]; b = ss(1.04, 1.15, z) * (1 - ss(1.29, 1.335, z)); W0['bulk'] = W0['chest'] * b; W0['chest'] = W0['chest'] * (1 - b); ch_, de_, ar_ = np.clip(1 - 2 * AL, 0, 1), 1 - np.abs(2 * AL - 1), np.clip(2 * AL - 1, 0, 1); gb = np.interp(slv(P0)[0], *GROWB); W0 = {k: v * ch_ for k, v in W0.items()}
    for sd, m_ in (('L', P0[:, 0] > 0), ('R', P0[:, 0] <= 0)): W0['delt.' + sd] = de_ * m_; W0['bicep.' + sd] = ar_ * gb * m_; W0['upperArm.' + sd] = ar_ * (1 - gb) * m_
    hi = subd(lo, 'tee_hi'); displace(hi, tee_fold); displace(lo, tee_fold); teew = lookup(lo, W0)
    def tchart(c, n):
        t, ph, r, s = (q[0] for q in slv(V([c[:]])))
        if abs(c.x) + .22 * (c.z - 1.25) > .252 or (t > .3 and r < .12 and abs(c.x) > .2): return ('l', c.x > 0) if t > SE + .003 or r < .084 else ('s', c.x > 0, c.y < .006)
        return ('h',) if c.z < .8205 or (c.z < .866 and math.hypot(c.x / .203, (c.y - .006) / .162) < .84) else ('b', c.y < .006)
    charts(lo, tchart); Part(lo, teew, tee, hi=hi, texel=1.02, ao=.60, lit=.65)
    Part(torus('collar', (0, .017, 1.340), .088, .081, .0135, .0155, seg=22, ms=6, tilt=-.020), 'chest', lambda P, N: mixc(fill(P, WHITE), '#e8c9c4', ss(.0, .8, np.sin(np.arctan2(P[:, 0], P[:, 1]) * 46)) * .5), ao=.45, lit=.4, texel=.9)
    # ------------------------------------------------------------- hands: two solid sculpts in the same frame (bar along X through GR, palm in front of it, wrist above). FIST: wrapped round the bar and full inside, thumb laid across the first two fingers. PALM: open, slightly cupped
    hx, hy, hz = GR; PF, FW_ = .0325, .0195; TIPA = [150, 156, 153, 143]; FTI = .0205; FRI = .0665        # finger pitch, half width; where each finger ends, degrees round the bar (index first, next to the thumb)
    bx_ = lambda i: hx + (i - 1.5) * PF; at = lambda x, y, z: V((hx + x, hy + y, hz + z)); W_ = lambda k: tuple(WR + (WR - EL) / L_FO * k)
    STUB = [(*W_(-.020), .0415, .0380, 2.1), (*W_(.000), .0455, .0420, 2.1), (*W_(.018), .0490, .0445, 2.15)]      # starts thinner than the wrist and grows out of it
    def fing(i):
        w = FW_ * (1.02, 1.05, 1.0, .92)[i]; ks = []
        for q, rr, k in ((-14, .97, .92), (8, 1.04, 1.05), (TIPA[i] * .28, 1.0, 1.0), (TIPA[i] * .50, 1.03, 1.04), (TIPA[i] * .74, 1.0, 1.0), (TIPA[i], .985, .92)): p = fpt(math.radians(q), FRI * rr); ks.append((bx_(i) + .0012 * (1.5 - i) * max(0, q) / 60, p[1], p[2], w * k, FTI * k, 2.35))
        return loft('f%d' % i, ks, seg=20, sub=4, cap=(.4, 1.), capn=4, ref=(1, 0, 0))
    TF = V([at(-.034, .008, .060), at(-.054, .038, .054), at(-.050, .070, .034), at(-.030, .087, .008), at(-.002, .091, -.012)])
    fist = [fing(i) for i in range(4)] + [ball('core', at(0, .001, -.001), (.0715, .0800, .0790), 2.6, seg=32, rings=18), loft('palm', STUB + [(*at(-.003, -.013, .062), .0535, .0440, 2.2), (*at(0, -.016, .040), .0620, .0560, 2.4), (*at(0, -.012, .010), .0600, .0560, 2.5)], seg=32, sub=4, cap=(0, .5), capn=3, ref=(0, 1, .25)),
            loft('thumb', [(*p, r_, r_ * .95, 2.2) for p, r_ in zip(TF, (.0270, .0280, .0265, .0250, .0215))], seg=20, sub=4, cap=(.7, 1.), capn=4, ref=(1, 0, 0))]
    HD = _u(0, -.40, -.92); HN = _u(0, .92, -.40); HO = lambda x, l, n=0: tuple(WR + V((x + .010 * min(1, l / .09), 0, 0)) + HD * l + HN * n)      # open hand: sideways, along the hand, towards the palm side
    def ofing(i):
        w = (.0195, .0200, .0195, .0180)[i]; L_ = (.053, .059, .055, .044)[i]; x = (i - 1.5) * .0318; sp = (i - 1.5) * .0010
        return loft('o%d' % i, [(*HO(x, .078, -.004), w, .0225, 2.4), (*HO(x + sp, .104, -.006), w * 1.03, .0228, 2.4), (*HO(x + sp * 2, .104 + L_ * .45, -.0025), w, .0212, 2.35), (*HO(x + sp * 2.6, .104 + L_ * .80, .0055), w * .97, .0200, 2.3), (*HO(x + sp * 3, .104 + L_, .0125), w * .90, .0180, 2.2)], seg=20, sub=4, cap=(.4, 1.), capn=4, ref=(1, 0, 0))
    opn = [ofing(i) for i in range(4)] + [loft('palm', STUB + [(*HO(0, .038, -.001), .0555, .0375, 2.3), (*HO(0, .062, -.003), .0650, .0330, 2.5), (*HO(0, .090, -.005), .0655, .0280, 2.6), (*HO(0, .104, -.006), .0630, .0240, 2.6)], seg=32, sub=4, cap=(0, .8), capn=3, ref=(0, 1, .25)),
           ball('mound', HO(-.026, .050, .012), (.036, .030, .036), 2.1, seg=20, rings=12), loft('thumb', [(*HO(-.026, .036, .006), .0290, .0280, 2.2), (*HO(-.056, .056, .010), .0290, .0275, 2.2), (*HO(-.077, .080, .014), .0275, .0262, 2.2), (*HO(-.087, .106, .018), .0235, .0225, 2.2)], seg=20, sub=4, cap=(.7, 1.), capn=4, ref=(0, 1, .3))]
    ang = lambda P: (lambda a: np.where(a > 4.36, a - 2 * np.pi, a))(np.arctan2(-(P[:, 2] - hz), -(P[:, 1] - hy)) % (2 * np.pi))
    def fistp(P, N):                              # soft warm grooves between the fingers and round the thumb; nothing else
        c = skin0(P, N); a = ang(P); r = np.hypot(P[:, 1] - hy, P[:, 2] - hz); th = 1 - ss(.0265, .0325, polyd(P, TF[1:])); fz = ss(-.05, .20, a) * (1 - ss(2.45, 2.75, a)) * (1 - th); u = (P[:, 0] - hx) / PF; gr = np.abs(u - np.round(u)); inside = np.abs(u) < 1.35
        c = mixc(c, SKIN2, fz * inside * (1 - ss(.03, .17, gr)) * ss(.070, .082, r) * .62); rim = np.abs(polyd(P, TF[1:]) - .0290); c = mixc(c, SKIN2, (1 - ss(.0010, .0050, rim)) * (P[:, 1] > hy + .055) * (P[:, 0] > hx - .075) * .50)
        sp = ss(.60, .85, -N[:, 0]); w = np.clip((math.radians(150) - a) / math.radians(260), 0, 1); return mixc(c, SKIN2, sp * (a < math.radians(150)) * (w < 1) * (1 - ss(.0012, .0042, np.abs(r - (.050 - .030 * w)))) * .50 * (1 - w) * (1 - th))      # from the side: the curl of the first finger
    OT = V([HO(-.026, .036, .006), HO(-.056, .056, .010), HO(-.077, .080, .014), HO(-.087, .106, .018)])
    def palmp(P, N):
        c = skin0(P, N); q = P - WR; l = q @ HD; u = (q[:, 0] - .010) / .0318; gr = np.abs(u - np.round(u)); th = 1 - ss(.028, .034, polyd(P, OT[1:])); back = 1 - ss(-.2, .2, N @ HN)
        c = mixc(c, SKIN2, (np.abs(u) < 1.35) * (1 - ss(.03, .16, gr)) * ss(.088, .108, l) * (1 - th) * (.45 + .20 * back)); return mixc(c, '#ffb08c', (1 - back) * ss(.02, .05, l) * (1 - ss(.09, .12, l)) * .18)
    def shear_off(o, c, n): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c, plane_no=n, clear_inner=True); bmesh.ops.dissolve_degenerate(bm, dist=.002, edges=bm.edges[:]); bm.to_mesh(o.data); bm.free(); smooth(o)      # a clean ring inside the wrist
    ZONE['fist'] = ZONE['palm'] = 'skin'
    for nm, obs, tri, pf in (('fist', fist, 560, fistp), ('palm', opn, 600, palmp)):
        lo, hi = remesh(nm, obs, .0042, 6, tri, None, sym=False, sliver=.0016); shear_off(lo, W_(-.004), FX); charts(lo, (lambda c, n: bool(c.y > hy + .012 + .25 * (c.z - hz))) if nm == 'fist' else (lambda c, n: bool(n @ Vector(HN) > 0))); Part(lo, nm + '.L', pf, hi=hi, mirror=True, ao=SKA, lit=SKL, texel=1.1)
    xform(('arm', 'tape'), ROT); xform(('fist', 'palm'), ROTH)
    # ------------------------------------------------------------- cargo joggers: legs and seat melted into one skin
    legs = [loft('leg', [(s * .086, .004, .87, .082, .112, 2.4), (s * .098, .0, .76, .100, .118, 2.35), (s * .106, -.006, .62, .099, .111, 2.3), (s * .112, -.012, .49, .089, .098, 2.3), (s * .117, .004, .37, .089, .102, 2.25), (s * .120, .016, .27, .086, .097, 2.2), (s * .120, .020, .215, .075, .084, 2.2), (s * .119, .021, .182, .054, .060, 2.2)], seg=24, sub=3, cap=(.3, .2)) for s in (1, -1)]
    wa = loft('waist', [(0, .006, .80, .156, .114, 2.6), (0, .004, .87, .158, .118, 2.6), (0, .003, .94, .150, .112, 2.6), (0, .002, .985, .146, .106, 2.6)], seg=40, sub=4, cap=(.6, .3))
    junk, sh_ = remesh('pants0', legs + [wa], .0085, 5, 1180, [((.075, .115, .845), (.09, .08, .09), (0, .012, 0), 1), ((0, .12, .84), (.018, .08, .09), (0, -.010, 0))]); LB = bvh(sh_); [bpy.data.objects.remove(o, do_unlink=True) for o in (junk, sh_)]
    def pants_fold(P, N, k=1.):
        x, y, z = P.T; ax = np.abs(x); a = np.arctan2(y, ax - .11); s_ = np.sign(x)
        return np.sin(z * 118 + 2.0 * np.sin(a * 2 + 1 + s_) + 1.2 * np.sin(a * 3)) * g(z, .275, .060) * .0095 * k + np.sin(z * 82 + 2.2 * np.sin(a + .8 * s_)) * g(z, .460, .060) * (y > -.02) * .0060 * k + np.sin(z * 60 + 2 * np.sin(a + 2)) * g(z, .38, .05) * .0040 * k + np.sin((z + .7 * ax) * 74) * g(z, .795, .050) * (y < .02) * .0060 * k + np.sin((z - .5 * ax) * 64) * g(z, .765, .04) * (y > .03) * .0055 * k
    # the net: 10 columns outside and 8 inside each leg, the inner ones meet under the seat; even loops above, on and below the knee
    pn = Net(); nO, nI = 10, 8; ZP = [.80, .84, .88, .92, .955]; ZG = [.752, .700, .645, .592, .552, .517, .485, .453, .418, .372, .330, .292, .256, .222, .192]
    CL = lambda z: V((np.interp(z, [.19, .27, .37, .49, .62, .76, .87], [.119, .120, .117, .112, .106, .098, .092]), np.interp(z, [.19, .27, .37, .49, .62, .76, .87], [.021, .016, .004, -.012, -.006, .0, .004]), z))
    crotch = []                                   # front to back along the middle line, under the seat
    yf, yb = hit(LB, (0, .004, .80), (0, -1, 0))[1], hit(LB, (0, .004, .80), (0, 1, 0))[1]
    for i in range(1, nI): w = i / nI; crotch.append(pn.v(('c', i), (0, yf + (yb - yf) * (w + .10 * math.sin(2 * math.pi * w)), .80 - .042 * math.sin(math.pi * w) ** .7), fix=True))
    def leg_at(c, a):                             # from the middle of the leg outwards; where the two thighs touch, each keeps its own side
        d = V((math.sin(a), -math.cos(a), 0)); p = hit(LB, c, d, .6)
        if p is None or p[0] < .004: p = c + d * ((.004 - c[0]) / d[0])
        p[1] = min(max(p[1], c[1] - .125), c[1] + .130); return p
    for s in (1, -1):
        S_ = V((s, 1, 1)); prev = None
        for r, z in enumerate(ZP):                # seat and hips, waist open under the shirt
            for j in range(nO + 1):
                a = math.pi * j / nO; key = ('w', r, j) if j in (0, nO) else (s, 'w', r, j); p = hit(LB, (0, .004, z), (math.sin(a), -math.cos(a), 0), .5); pn.v(key, p * S_ * (V((0, 1, 1)) if j in (0, nO) else 1))
        wk = lambda r, j: pn.k[('w', r, j) if j in (0, nO) else (s, 'w', r, j)]
        [pn.quad(wk(r, j), wk(r, j + 1), wk(r + 1, j + 1), wk(r + 1, j)) for r in range(len(ZP) - 1) for j in range(nO)]
        prev = [wk(0, j) for j in range(nO + 1)] + crotch[::-1]; n = len(prev); Q_ = V([pn.P[i] for i in prev]) * S_ - CL(.80); ph = np.unwrap(np.arctan2(Q_[:, 0], -Q_[:, 1])); even = ph[0] + np.arange(n) / n * 2 * math.pi; even += (ph - even).mean()
        for r, z in enumerate(ZG):
            w = [.55, .85, 1][min(r, 2)]; a = ph * (1 - w) + even * w; c = CL(z); cur = [pn.v((s, 'g', r, i), leg_at(c, a[i]) * S_) for i in range(n)]; [pn.quad(prev[i], prev[(i + 1) % n], cur[(i + 1) % n], cur[i]) for i in range(n)]; prev = cur
    own = {}
    for k, i in pn.k.items():
        z = ZP[k[1]] if k[0] == 'w' else ZP[k[2]] if k[1] == 'w' else ZG[k[2]] if k[1] == 'g' else 0
        if k[0] == 'w': own[i] = (lambda z: lambda q: V((0, q[1], z)))(z)
        elif len(k) == 4 and (k[1] == 'w' or k[2] > 0): own[i] = (lambda z, s: lambda q: V((s * max(.004, s * q[0]), q[1], z)))(z, k[0])
    pn.fix |= {i for k, i in pn.k.items() if k[0] == 'w' and k[1] == 0 or len(k) == 4 and k[1] == 'g' and (k[2] == len(ZG) - 1 or abs(pn.P[i][0]) < .03)}; pn.relax(LB, 8, .4, own=own); lo = pn.mesh('pants')
    def pants(P, N):
        x, y, z = P.T; ax = np.abs(x); c = fill(P, NAVY); c = mixc(c, NAVY2, ss(.25, .85, z) * .30 + .10 * noise(P, 30) + g(z, .60, .10) * ss(.2, .9, -N[:, 1]) * .25); c = mixc(c, NAVY3, (1 - ss(.19, .29, z)) * .35)
        sd = np.abs(y - .006 + (z - .5) * .02) ; c = mixc(c, NAVY3, (ax > .10) * (1 - ss(.0014, .0036, sd)) * (z < .87) * .8)                                                     # outside seam
        kn = np.abs(z - .575 + .25 * (ax - .105) ** 2 * 30); return mixc(c, NAVY3, (y < -.02) * (1 - ss(.0014, .0034, kn)) * .65)                                               # panel over the knee
    hi = subd(lo, 'pants_hi'); charts(lo, lambda c, n: c.y < .004); displace(hi, pants_fold); displace(lo, lambda P, N: pants_fold(P, N, .55)); Part(lo, pantsw, pants, hi=hi, texel=1., ao=.75)
    # cargo pocket with a flap and a yolk-coloured pull, bent round the thigh
    def wrap(o, z0=.62):
        for v in o.data.vertices:
            q = v.co.x; out_ = -v.co.y; zz_ = v.co.z; cx = .105 + (z0 - .62) * -.03; a_, b_ = .101 - (.66 - zz_) * .035, .112 - (.66 - zz_) * .045; th = q / .098; v.co.x = cx + (a_ + out_) * math.cos(th) ; v.co.y = -.004 - (b_ + out_) * math.sin(th) * -1
        o.data.update(); return o
    def cargop(P, N): z = P[:, 2]; c = mixc(fill(P, NAVY), NAVY2, .30 + .35 * ss(.2, 1, N[:, 0])); return mixc(c, NAVY3, (1 - ss(.0012, .0032, np.abs(np.abs(P[:, 1] - .002) - .046))) * .6)
    Part(wrap(suv(plate('cargo', [(-.056, .545), (.056, .545), (.060, .552), (.060, .655), (-.060, .655), (-.060, .552)], .034, .010, (0, -.006, 0), seg=1))), 'thigh.L', cargop, mirror=True, ao=.7, texel=.9)
    Part(wrap(suv(plate('flap', [(-.064, .632), (0, .622), (.064, .632), (.066, .690), (-.066, .690)], .024, .007, (0, -.022, 0), seg=1))), 'thigh.L', lambda P, N: mixc(mixc(fill(P, NAVY), NAVY2, .45 + .3 * ss(.2, 1, N[:, 2])), NAVY3, (1 - ss(.0012, .003, np.abs(P[:, 2] - .640 + .10 * np.abs(P[:, 1]) * -1))) * .5), mirror=True, ao=.6, texel=.9)
    Part(loft('pull', [(.240, .002, .632, .0085, .0060, 3), (.242, .002, .612, .0085, .0060, 3), (.240, .002, .590, .0085, .0055, 3)], seg=7, sub=1, cap=(.6, .8), capn=1, ref=(1, 0, 0)), 'thigh.L', lambda P, N: mixc(fill(P, YOLK), YOLK2, (1 - ss(.59, .60, P[:, 2])) * .8), mirror=True, texel=.8)
    # draw cord and ribbed cuffs
    Part(join('cord', [loft('c%d' % i, [(s * .010, -.112, .860, .0062, .0062, 2), (s * .020, -.122, .832, .0062, .0062, 2), (s * .024, -.134, .800, .0060, .0060, 2), (s * .021, -.133, l_, .0068, .0068, 2)], seg=6, sub=1, cap=(.5, .8), capn=1, ref=(1, 0, 0)) for i, (s, l_) in enumerate(((1, .772), (-1, .756)))]), 'hips', lambda P, N: mixc(fill(P, WHITE), YOLK, 1 - ss(.781, .784, P[:, 2] + (P[:, 0] < 0) * .016)), texel=.8, ao=.5)
    def ribp(P, N): return mixc(mixc(fill(P, NAVY), NAVY2, .25), NAVY3, ss(.0, .9, np.sin(np.arctan2(P[:, 1] - .02, P[:, 0] - .119) * 24)) * .7)
    Part(loft('cuff', [(.119, .021, .205, .0645, .0695, 2.2), (.119, .021, .182, .0635, .0685, 2.2), (.119, .022, .155, .057, .062, 2.2)], seg=15, sub=1, cap=(.25, .20), capn=1), 'shin.L', ribp, mirror=True, texel=.9, ao=.6)
    Part(loft('sock', [(.119, .022, .168, .040, .044, 2.1), (.119, .022, .095, .041, .046, 2.1)], seg=11, sub=1, cap=(0, 0)), lambda P: (lambda k: {'foot.L': 1 - k, 'shin.L': k})(ss(.10, .15, P[:, 2])), WHITE, mirror=True, texel=.6, ao=.7)
    # ------------------------------------------------------------- chunky trainers
    up = [loft('body', [(.119, .082, .080, .050, .044, 2.4), (.119, .030, .086, .060, .058, 2.4), (.120, -.040, .080, .063, .056, 2.4), (.122, -.110, .068, .067, .044, 2.4), (.124, -.175, .060, .066, .036, 2.4), (.124, -.215, .055, .056, .029, 2.3)], seg=24, sub=3, cap=(.9, .95), ref=(0, 0, -1)), loft('collar', [(.119, .026, .070, .060, .070, 2.3), (.119, .024, .110, .057, .064, 2.3), (.119, .028, .142, .056, .060, 2.3)], seg=24, sub=3, cap=(.3, .5))]
    lo, hi = remesh('shoe', up, .0062, 4, 470)
    def ytop(P): return np.interp(P[:, 1], [-.22, -.12, -.05, .0, .06, .10], [.055, .110, .135, .15, .15, .15])
    def zig(P): x, y, z = P.T; q = (y + .085) / .036; return z - (.092 + .011 * (np.abs((q % 1) - .5) * 4 - 1)) - (y + .02) * -.10      # our own mark: a cracked-shell zigzag along the side
    ZB = lambda P: (np.abs(P[:, 0] - .121) > .030) * ss(-.128, -.120, P[:, 1]) * (1 - ss(.056, .064, P[:, 1]))
    def shoe_fold(P, N):
        x, y, z = P.T; m1 = ZB(P) * (1 - ss(.0085, .0105, np.abs(zig(P)))); toe = 1 - ss(-.158, -.153, y + .35 * (z - .06)); heel = ss(.066, .071, y); return m1 * .0032 + toe * .0024 + heel * .0030 - g(y, -.120, .004) * (z > .085) * .0025
    def shoe(P, N):
        x, y, z = P.T; c = fill(P, '#fbf8ff'); c = mixc(c, '#cfc6e8', (1 - ss(.055, .10, z)) * .35); toe = 1 - ss(-.158, -.153, y + .35 * (z - .06)); c = mixc(c, '#ffffff', toe); c = mixc(c, '#c9c0e4', toe * (np.abs(x - .124) < .030) * (N[:, 2] > .5) * (np.hypot((x - .124) * 90 % 1 - .5, y * 90 % 1 - .5) < .24) * .8)
        z1 = np.abs(zig(P)); c = mixc(c, '#a99fcd', ZB(P) * (1 - ss(.0095, .0150, z1)) * .6); c = mixc(c, TEE, ZB(P) * (1 - ss(.0080, .0095, z1))); h = ss(.066, .071, y); c = mixc(c, NAVY, h); c = mixc(c, '#a99fcd', (1 - ss(.0012, .003, np.abs(y - .0665))) * .6); lin = ss(.132, .138, z) * (np.hypot((x - .119) / .056, (y - .028) / .060) < .93); c = mixc(c, NAVY3, lin); return c
    trim(lo, lambda c, n: (n.z < -.75 and c.z < .06)); charts(lo, lambda c, n: c.x > .121); displace(hi, shoe_fold); displace(lo, shoe_fold); fw = lambda P: 'foot.L'
    Part(lo, 'foot.L', shoe, hi=hi, mirror=True, texel=1.05, ao=.6)
    Part(loft('tongue', [(.120, -.105, .108, .026, .007, 2.8), (.119, -.070, .132, .028, .010, 2.8), (.119, -.042, .160, .030, .011, 2.8), (.119, -.028, .182, .028, .010, 2.8)], seg=10, sub=1, cap=(.6, .9), capn=1, ref=(0, -.7, .7)), 'foot.L', lambda P, N: mixc(mixc(fill(P, TEE), TEE_HI, .3), WHITE, (1 - ss(.0095, .0105, np.hypot((P[:, 0] - .119), (P[:, 2] - .168) * .8))) * (N[:, 1] < 0)), mirror=True, texel=1., ao=.5)
    Part(join('laces', [loft('la%d' % i, [(.119 - w_, y_ + .016, z_ - .014, .0068, .0050, 2.4), (.119 - w_ * .5, y_, z_, .0072, .0056, 2.4), (.119 + w_ * .5, y_ + .002, z_ + .001, .0072, .0056, 2.4), (.119 + w_, y_ + .016, z_ - .014, .0068, .0050, 2.4)], seg=6, sub=1, cap=(.5, .5), capn=1, ref=(0, -.6, .8)) for i, (y_, z_, w_) in enumerate(((-.104, .118, .036), (-.082, .133, .037), (-.060, .150, .037)))]), 'foot.L', lambda P, N: mixc(fill(P, '#ffffff'), '#d9d0ee', ss(.3, 1, np.sin(P[:, 0] * 420)) * .5), mirror=True, texel=.8, ao=.5)
    def solef(P, N): x, y, z = P.T; side = np.abs(N[:, 2]) < .75; return -((np.abs((y * 22) % 1 - .5) > .36) * (z < .016) * .0050 + (1 - ss(.0016, .0034, np.abs(z - .038 - .010 * ss(.0, .09, y)))) * .0032) * side
    def solep(P, N): x, y, z = P.T; side = np.abs(N[:, 2]) < .8; lv = .038 + .010 * ss(.0, .09, y); c = mixc(fill(P, '#ffffff'), '#ddd4f0', (1 - ss(.018, .045, z)) * .5); c = mixc(c, YOLK, (1 - ss(lv - .001, lv + .0005, z)) * (y > -.02 + .5 * (z - .02)) * side); c = mixc(c, '#8f84b4', (1 - ss(.001, .0026, np.abs(z - lv))) * side * .6); bt = 1 - ss(.0145, .0160, z); tr = ss(.30, .36, np.abs(((y + .9 * np.abs(x - .122)) * 21) % 1 - .5)) * (np.abs(x - .122) < .052) * (np.abs(y + .045) > .012); c = mixc(c, YOLK2, bt); return mixc(c, '#ffd65a', bt * tr * (N[:, 2] < -.5))
    Part(loft('sole', [(.119, .104, .035, .050, .033, 4), (.119, .080, .0322, .064, .0322, 4), (.1195, .030, .031, .0685, .031, 4), (.121, -.045, .0305, .071, .0305, 4), (.123, -.120, .030, .0765, .030, 4), (.125, -.180, .0315, .0765, .0305, 4), (.125, -.225, .035, .064, .030, 3.6)], seg=16, sub=1, cap=(.55, .95), capn=1, ref=(0, 0, 1)), 'foot.L', solep, fold=solef, mirror=True, texel=1., ao=.5)
    def rescale(names, c, k):                      # grow finished parts about a point; paint, weights and folds keep reading their own old coordinates
        c = V(c); M = Matrix.Translation(c) @ Matrix.Scale(k, 4) @ Matrix.Translation(-c)
        for p in PARTS:
            if p.name in names:
                for o in (p.lo, p.hi): o.data.transform(M)
                if callable(p.paint): p.paint = (lambda f: lambda P, N: f((P - c) / k + c, N))(p.paint)
    rescale(('shoe', 'tongue', 'laces', 'sole'), (.119, .022, 0), 1.17)
    # ------------------------------------------------------------- head: a smooth round head, full cheeks, small chin. No sockets, no jaw line; the features are drawn
    def stack(name, rows, seg=64):               # horizontal slices: (z, front y, widest y, back y, half width, squareness front, back)
        R = catmull(np.array(rows, float), 4); a = np.arange(seg) / seg * 2 * math.pi; P = []
        for z, yf, yw, yb, w, nf, nb in R:
            c, q = np.sin(a), -np.cos(a); n = np.where(q < 0, nf, nb); e = (np.abs(c) ** n + np.abs(q) ** n) ** (-1 / n); P.append(np.stack([c * e * w, yw + q * e * np.where(q < 0, yw - yf, yb - yw), np.full(seg, z)], 1))
        return grid(name, V(P), True, False, cap=True)
    HA = [stack('skull', [(1.393, -.096, -.062, -.020, .042, 2, 2), (1.399, -.128, -.052, .020, .080, 2.05, 2), (1.414, -.152, -.036, .060, .117, 2.1, 2), (1.438, -.170, -.018, .096, .148, 2.15, 2), (1.470, -.181, -.004, .134, .171, 2.2, 2), (1.508, -.187, .008, .168, .184, 2.2, 2), (1.550, -.189, .015, .196, .189, 2.2, 2), (1.590, -.189, .020, .214, .189, 2.2, 2), (1.630, -.187, .022, .226, .187, 2.2, 2), (1.668, -.183, .025, .231, .184, 2.2, 2), (1.716, -.168, .028, .224, .173, 2.1, 2), (1.760, -.137, .030, .201, .150, 2, 2), (1.796, -.090, .032, .156, .110, 2, 2), (1.818, -.030, .034, .100, .062, 2, 2)])]
    lo, hi = remesh('head', HA, .0058, 4, 1240, [((.112, -.140, 1.486), (.075, .09, .055), (.003, -.006, 0), 1), ((0, -.188, 1.512), (.034, .07, .030), (0, -.022, .001)), ((0, -.190, 1.560), (.050, .07, .040), (0, .003, 0))])
    def headp(P, N):
        x, y, z = P.T; f = y < -.02; c = skin0(P, N); c = mixc(c, SKIN2, (1 - ss(1.385, 1.440, z)) * .16 * ss(-.9, .3, -N[:, 2]))
        nd = np.hypot(x, (z - 1.513) * 1.05); c = mixc(c, '#ff9a78', f * (1 - ss(.004, .026, nd)) * .34); return mixc(c, '#ffe6cf', f * (1 - ss(.0, .009, np.hypot(x + .004, (z - 1.519) * 1.1))) * .55)
    ZONE['head'] = ZONE['ear'] = ZONE['neck'] = 'skin'
    trim(lo, lambda c, n: c.z > 1.770 and c.y > -.02); charts(lo, lambda c, n: c.y < .02); Part(lo, 'head', headp, hi=hi, texel=1.25, ao=SKA, lit=SKL)
    Part(loft('neck', [(0, .024, 1.280, .096, .090, 2.1), (0, .022, 1.345, .081, .079, 2.1), (0, .016, 1.400, .077, .077, 2.1), (0, .010, 1.445, .078, .078, 2.1)], seg=16, sub=1, cap=(0, 0)), lambda P: (lambda k: {'head': k, 'chest': 1 - k})(ss(1.335, 1.415, P[:, 2])), lambda P, N: mixc(skin0(P, N), SKIN2, .04 + .20 * ss(1.38, 1.42, P[:, 2])), ao=.4, lit=SKL, texel=.8)
    def eardent(P, N): q = np.hypot((P[:, 1] - .020) / .022, (P[:, 2] - 1.552) / .032); return -(1 - ss(.55, 1.0, q)) * .0075 * (N[:, 0] > 0)
    e_ = ball('ear', (0, 0, 0), (.0195, .036, .048), 2.1, seg=12, rings=7); push(e_, [((0, .01, -.045), (.05, .03, .03), (0, -.010, 0))]); e_.data.transform(Matrix.Translation((.192, .022, 1.550)) @ Euler((-.16, .10, -.38)).to_matrix().to_4x4())
    Part(e_, 'head', lambda P, N: mixc(skin0(P, N), SKIN2, (1 - ss(.5, 1.05, np.hypot((P[:, 1] - .020) / .022, (P[:, 2] - 1.552) / .032))) * .65 + .08), fold=eardent, mirror=True, ao=SKA, lit=SKL, texel=1.)
    # ------------------------------------------------------------- hair
    LP = lock_paths(); FL = [(catmull(np.hstack([p, np.zeros((len(p), 3))]), 3)[:, :3], w, n / np.linalg.norm(n)) for p, w, d, n in LP]
    def strand(P):                               # nearest lock: distance along it 0..1, sideways position -1..1, its number
        best = np.full(len(P), 9.); s = np.zeros(len(P)); a = np.zeros(len(P)); idn = np.zeros(len(P))
        for i, (C, w, n) in enumerate(FL):
            m = len(C) - 1; near = np.where(np.linalg.norm(P - C.mean(0), axis=1) < np.linalg.norm(C - C.mean(0), axis=1).max() + .09)[0]
            if not len(near): continue
            Pn = P[near]
            for j in range(m):
                p, q = C[j], C[j + 1]; L2_ = (q - p) @ (q - p); t = np.clip(((Pn - p) @ (q - p)) / L2_, 0, 1); r = Pn - p - t[:, None] * (q - p); tw = 1 - .55 * ss(.65, 1., (j + t) / m); d = np.linalg.norm(r, axis=1) / (w * tw); k = d < best[near]; side = np.cross(n, (q - p) / math.sqrt(L2_)); I_ = near[k]; best[I_] = d[k]; s[I_] = ((j + t) / m)[k]; a[I_] = ((r @ side) / (w * tw))[k]; idn[I_] = i
        return s, a, idn, best
    def hairp(P, N):
        s, a, i, b = strand(P); z = P[:, 2]; c = mixc(fill(P, HAIR), '#5e2718', (1 - ss(.0, .45, s)) * .50); c = mixc(c, '#b5603a', ss(.45, 1, s) * .55); c = mixc(c, '#c9743f', g(s, .42 + .06 * np.sin(i * 2.4), .11) * ss(-.2, .8, N[:, 2]) * .45)
        q = np.sin(a * 7 + i * 1.7 + 1.2 * np.sin(s * 5 + i)); c = mixc(c, '#d5834c', ss(.55, 1, q) * .26 * ss(.1, .5, s)); c = mixc(c, '#4c1e14', ss(.55, 1, -q) * .30); return mixc(c, '#4c1e14', ss(.85, 1.25, b) * .55)
    def hairf(P, N): s, a, i, b = strand(P); return (np.sin(a * 7 + i * 1.7 + 1.2 * np.sin(s * 5 + i)) * .0018 - (1 - ss(.0, .20, np.abs(a - .25 * np.sin(i)))) * .0014) * ss(.0, .3, s) * (1 - ss(.9, 1.2, b))
    def hairw(P): k = ss(1.74, 1.92, P[:, 2] + .25 * np.clip(P[:, 1], 0, 1)); return {'hair': k, 'head': 1 - k}
    ZONE['mop'] = 'hair'
    def lk(i, p, w, d, n):
        q = catmull(np.hstack([p, np.zeros((len(p), 3))]), 3)[:, :3]; u = np.linspace(0, 1, len(q)); return loft('k%d' % i, [(*c, w * np.interp(t, [0, .2, .45, .7, .86, 1], [.70, .95, 1, .86, .58, .15]), d * np.interp(t, [0, .2, .45, .7, .86, 1], [.8, 1, 1, .84, .56, .20]), 1.75) for c, t in zip(q, u)], seg=20, sub=2, cap=(.5, .9), capn=2, ref=tuple(n))
    vol = [ball('v0', (0, .072, 1.672), (.190, .184, .180), 2.05, seg=40, rings=24), ball('v1', (0, .018, 1.756), (.162, .172, .112), 2.1, seg=40, rings=20), ball('v2', (0, .062, 1.742), (.182, .188, .128), 2.2, seg=40, rings=20),
           ball('p0', (.126, -.048, 1.826), (.032, .042, .038), 2, seg=20, rings=12)]      # fills the deep pit between two locks on his left temple, where the sky showed through
    lo, hi = remesh('mop', vol + [lk(i, p, w, d, n) for i, (p, w, d, n) in enumerate(LP)], 0.0062, 2, 2750, None, sym=False, sliver=.0018)
    displace(hi, hairf); trim(lo, lambda c, n: (c.y - .07) ** 2 / .0272 + c.x ** 2 / .0250 + (c.z - 1.655) ** 2 / .0196 < 1)
    def hchart(c, n):
        d = (c - Vector((0, .05, 1.68))).normalized(); a = math.degrees(math.atan2(d.x, -d.y)) % 360
        return ('t', d.y < 0) if d.z > .60 else ('s', a // 60)
    charts(lo, hchart); Part(lo, hairw, hairp, hi=hi, texel=.92, ao=.8, lit=.9)
    # a plain cap of hair under the locks: whatever gap opens between them, there is hair behind it and never the sky
    ZONE['cap'] = 'hair'; cp = ball('cap', (0, .062, 1.690), (.176, .180, .158), 2.05, seg=12, rings=8); trim(cp, lambda c, n: c.z < 1.60); Part(cp, hairw, lambda P, N: fill(P, '#5e2718'), texel=.45, ao=.0, lit=.2)
    xform(('head', 'ear', 'mop', 'cap'), Matrix.Translation(Vector((0, .018, HZ0))) @ Matrix.Scale(HK, 4) @ Matrix.Translation(-Vector((0, .018, HZ0)))); print('top of the hair', round(max(v.co.z for v in lo.data.vertices), 3))
    return S
# ================================================================= expression sheet: 4 x 2 cells (neutral blink strain cheer / focus wow happy dizzy). Simple drawn features: big round eyes, short brows, one clean mouth
CW, CH = 384, 288                                   # one cell; covers FW x FH metres of the head, bottom edge at FZ
FW, FH, FZ = .340, .255, 1.408
def face_sheet():
    W, H = CW, CH; ink, brow, line = '#2a1220', '#5b2a15', '#6e2418'; px = W / FW; EX, EY, M, MY = .081 * px, (FZ + FH - 1.5535) * px, W / 2, (FZ + FH - 1.4660) * px; nid = [0]; f1 = lambda v: f'{v:.1f}'
    def curve(p0, c0, c1, p1, n=18): t = np.linspace(0, 1, n)[:, None]; p0, c0, c1, p1 = map(V, (p0, c0, c1, p1)); return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c0 + 3 * (1 - t) * t * t * c1 + t ** 3 * p1
    def brush(P, w, col=ink, extra=''):           # a stroke with round ends and a changing width
        P = V(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); q = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(w)), w)[:, None] / 2; a = math.atan2(T[-1][1], T[-1][0]); b = math.atan2(T[0][1], T[0][0])
        cap = lambda c, r, a0: [c + r * V((math.cos(a0 + math.pi * k / 6), math.sin(a0 + math.pi * k / 6))) for k in range(1, 6)]
        L = np.vstack([P + N * q, cap(P[-1], q[-1][0], a + math.pi / 2 - math.pi)[::-1], (P - N * q)[::-1], cap(P[0], q[0][0], b + math.pi / 2)[::-1]]); return '<path d="M' + ' L'.join(f1(x) + ' ' + f1(y) for x, y in L) + f'Z" fill="{col}" {extra}/>'
    grp = lambda s, x, y, body, rot=0: f'<g transform="translate({f1(x)} {f1(y)}) scale({s} 1) rotate({rot})">{body}</g>'
    RX, RY = 37, 44                               # half size of an open eye
    def eye(s, open_=1., lid=0., tilt=0, p=1., dx=0, dy=0, big=1., swirl=''):
        """open_: height; lid: how far the upper lid comes down (0..1); tilt: slope of that lid (positive = lower at the nose); p: size of the iris."""
        nid[0] += 1; i = f'e{nid[0]}'; rx, ry = RX * big, RY * big * open_; x, y = M + s * EX, EY; sh = f'<path d="M{-rx} 0 C{-rx} {-ry * .72} {-rx * .62} {-ry} 0 {-ry} C{rx * .62} {-ry} {rx} {-ry * .72} {rx} 0 C{rx} {ry * .70} {rx * .60} {ry} 0 {ry} C{-rx * .60} {ry} {-rx} {ry * .70} {-rx} 0Z"/>'
        top = -ry + lid * 2 * ry; b = f'<clipPath id="{i}">{sh}</clipPath>' + (f'<clipPath id="{i}l"><path d="M-70 {top + 70 * tilt} L70 {top - 70 * tilt} V90 H-70Z"/></clipPath>' if lid else ''); g_ = f' clip-path="url(#{i}l)"' if lid else ''
        b += f'<g{g_}>' + sh.replace('/>', ' fill="#ffffff" stroke="#c4603c" stroke-opacity=".55" stroke-width="4"/>') + sh.replace('/>', ' fill="#ffffff"/>') + f'<g clip-path="url(#{i})">'
        ix, iy = -4 + dx * s, 2 + dy; r1, r2 = 27.5 * p, 32 * p
        if swirl: b += swirl
        else: b += f'<ellipse cx="{ix}" cy="{iy}" rx="{r1}" ry="{r2}" fill="#3b160d"/><ellipse cx="{ix}" cy="{iy + 1}" rx="{r1 - 3.5 * p}" ry="{r2 - 3.5 * p}" fill="url(#ir)"/><ellipse cx="{ix}" cy="{iy - 1}" rx="{14.5 * p}" ry="{17.5 * p}" fill="#1d0a10"/>'
        b += f'<ellipse cx="0" cy="{-ry - 4 + lid * 2 * ry * .9}" rx="{rx * 1.25}" ry="16" fill="#8a7ac8" opacity=".32"/></g></g>'
        if lid: b += brush([(-rx * 1.02, top + rx * 1.02 * tilt), (0, top - 1), (rx * 1.04, top - rx * 1.04 * tilt)], [8, 11, 9])
        else: b += brush(np.vstack([curve((-rx - 1, -ry * .26), (-rx * .92, -ry * .80), (-rx * .56, -ry - 1), (0, -ry - 1)), curve((0, -ry - 1), (rx * .60, -ry - 1), (rx * .96, -ry * .76), (rx + 3, -ry * .16))[1:]]), [4, 9, 11.5, 11.5, 6])
        hx_, hy_ = x + s * ix + 9.5 * p, y + iy - 12 * p; hi = '' if swirl else f'<ellipse cx="{hx_}" cy="{hy_ + (lid * 16)}" rx="{9.6 * p}" ry="{11 * p * (1 - .35 * lid)}" fill="#fff"/><circle cx="{x + s * ix - 10 * p}" cy="{y + iy + 14 * p}" r="{4.4 * p}" fill="#fff" opacity=".95"/>'
        return grp(s, x, y, b) + hi
    def arc(s, up, y0=0, w=36, h=26, th=(7, 12, 12, 7)): k = -1 if up else 1; return grp(s, M + s * EX, EY, brush(np.vstack([curve((-w, y0), (-w * .72, y0 + h * k * .92), (-w * .40, y0 + h * k), (0, y0 + h * k)), curve((0, y0 + h * k), (w * .40, y0 + h * k), (w * .72, y0 + h * k * .92), (w, y0))[1:]]), th))
    def chevron(s): return grp(s, M + s * EX, EY, brush([(34, -27), (8, -12), (-26, 4), (-27, 6), (8, 15), (35, 30)], [9, 12, 13, 13, 12, 9]) + brush([(-34, -14), (-40, 2), (-35, 18)], [2, 5, 2], line, 'opacity=".45"'))      # pressed shut: > <
    def brows(y=0, tilt=0, l=0, r=0, w=1., span=1.): return ''.join(grp(s, M + s * (EX + 1), EY - 66 + y + e, brush(curve((-28 * span, 6), (-14 * span, -6), (10 * span, -9), (29 * span, 3)), [11 * w, 16 * w, 15.5 * w, 10 * w], brow), -tilt) for s, e in ((-1, l), (1, r)))     # tilt > 0: inner ends down
    blush = lambda o=.55, k=1., col='#ff6f5e': ''.join(f'<ellipse cx="{M + s * (EX + 34)}" cy="{EY + 60}" rx="{32 * k}" ry="{20 * k}" fill="url(#bl)" opacity="{o}"/>' for s in (-1, 1))
    def smile(w=30, d=15, y=0, lift=2): return brush(np.vstack([curve((M - w, MY - 3 + y), (M - w * .72, MY + d * .72 + y), (M - w * .40, MY + d + y), (M, MY + d + y)), curve((M, MY + d + y), (M + w * .40, MY + d + y), (M + w * .74, MY + d * .72 + y - lift), (M + w, MY - 3 + y - lift))[1:]]), [6.5, 8, 8.5, 8, 6.5], line)
    def openm(w, h, y=0, teeth=.26, tongue=True):  # a big round-cornered laugh
        nid[0] += 1; i = f'm{nid[0]}'; y = MY + y; d = f'M{M - w} {y} Q{M} {y + 9} {M + w} {y} C{M + w + 5} {y + h * .60} {M + w * .60} {y + h} {M} {y + h} C{M - w * .60} {y + h} {M - w - 5} {y + h * .60} {M - w} {y}Z'
        return f'<clipPath id="{i}"><path d="{d}"/></clipPath><path d="{d}" fill="#7a1430" stroke="{line}" stroke-width="8" stroke-linejoin="round"/><g clip-path="url(#{i})">' + (f'<ellipse cx="{M}" cy="{y + h + 3}" rx="{w * .66}" ry="{h * .44}" fill="#ff7286"/>' if tongue else '') + f'<path d="M{M - w - 6} {y - 10} H{M + w + 6} V{y + h * teeth} Q{M} {y + h * teeth + 9} {M - w - 6} {y + h * teeth}Z" fill="#ffffff"/></g>'
    def clench():                                  # a wide, slightly crooked row of teeth
        w, h, y = 45, 34, MY - 15; d = f'M{M - w + 6} {y + 2} Q{M} {y - 7} {M + w - 4} {y - 1} Q{M + w + 6} {y + 4} {M + w + 2} {y + h * .62} Q{M + w - 4} {y + h + 2} {M + w - 16} {y + h} Q{M} {y + h - 7} {M - w + 16} {y + h + 3} Q{M - w + 2} {y + h + 4} {M - w - 2} {y + h * .60} Q{M - w - 6} {y + 6} {M - w + 6} {y + 2}Z'; nid[0] += 1; i = f'm{nid[0]}'
        return f'<clipPath id="{i}"><path d="{d}"/></clipPath><path d="{d}" fill="#ffffff" stroke="{line}" stroke-width="8.5" stroke-linejoin="round"/><g clip-path="url(#{i})"><path d="M{M - w - 8} {y + h * .52} Q{M} {y + h * .40} {M + w + 8} {y + h * .48}" stroke="{line}" stroke-width="4" fill="none"/>' + ''.join(f'<path d="M{M + k * 18} {y - 8} V{y + h + 8}" stroke="#b79ac0" stroke-width="3"/>' for k in (-2, -1, 0, 1, 2)) + '</g>'
    sweat = lambda x, y, k=1.: f'<g transform="translate({x} {y}) scale({k})"><path d="M0 -17 C5 -7 11 -1 11 6 A11 11 0 0 1 -11 6 C-11 -1 -5 -7 0 -17Z" fill="#a9e4ff" stroke="#3a9be0" stroke-width="3.5"/><ellipse cx="-3.5" cy="6" rx="3" ry="4.5" fill="#fff"/></g>'
    swirl = '<path d="M0 1 c4 -6 12 0 8 8 c-6 9 -21 5 -21 -8 c0 -15 18 -22 30 -12 c14 13 9 33 -8 39 c-19 6 -38 -7 -38 -28" stroke="#4a2350" stroke-width="6" fill="none" stroke-linecap="round"/>'
    red = ''.join(f'<ellipse cx="{M + s * 104}" cy="{EY + 34}" rx="88" ry="92" fill="url(#bl)" opacity=".85"/>' for s in (-1, 1))      # two hot cheeks; the nose is real geometry and stays skin
    cells = [
        blush() + eye(-1) + eye(1) + brows() + smile(),
        blush() + arc(-1, False, 4, h=20) + arc(1, False, 4, h=20) + brows(5) + smile(),
        red + blush(.9, 1.15) + chevron(-1) + chevron(1) + brows(15, 20, w=1.12) + clench() + sweat(350, 46, 1.1) + sweat(28, 78, .8),
        blush(.8, 1.1) + arc(-1, True, 13, w=39, h=34, th=(8, 13, 13, 8)) + arc(1, True, 13, w=39, h=34, th=(8, 13, 13, 8)) + brows(-10, -6) + openm(47, 50, -20),
        blush(.45) + eye(-1, lid=.22, tilt=-.20) + eye(1, lid=.22, tilt=-.20) + brows(16, 15, w=1.15) + brush(curve((M - 24, MY + 7), (M - 6, MY + 13), (M + 14, MY + 9), (M + 29, MY - 6)), [6, 8, 8.5, 7], line),
        blush(.5) + eye(-1, big=1.12, p=.70, dy=-3) + eye(1, big=1.12, p=.70, dy=-3) + brows(-19, -8, span=.95) + f'<ellipse cx="{M}" cy="{MY + 8}" rx="17" ry="22" fill="#7a1430" stroke="{line}" stroke-width="8"/><ellipse cx="{M}" cy="{MY + 21}" rx="10" ry="6" fill="#ff7286"/>',
        blush(.75, 1.08) + eye(-1) + eye(1) + brows(-6, -4, r=-3) + openm(40, 36, -13, teeth=.36),
        blush(.6) + eye(-1, swirl=swirl) + eye(1, swirl=swirl) + brows(-6, -16, l=4, r=-6) + brush(np.stack([np.linspace(M - 36, M + 36, 40), MY + 4 + 7 * np.sin(np.linspace(0, 5 * math.pi, 40))], 1), [7, 8.5, 8.5, 7], line),
    ]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W * 4}" height="{H * 2}" viewBox="0 0 {W * 4} {H * 2}"><defs><linearGradient id="ir" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a2a10"/><stop offset=".45" stop-color="#b45a16"/><stop offset="1" stop-color="#ffb53a"/></linearGradient><radialGradient id="bl"><stop offset="0" stop-color="#ff6b5c" stop-opacity=".85"/><stop offset="1" stop-color="#ff6b5c" stop-opacity="0"/></radialGradient><radialGradient id="rd"><stop offset="0" stop-color="#ff3b28" stop-opacity=".46"/><stop offset=".6" stop-color="#ff3b28" stop-opacity=".34"/><stop offset="1" stop-color="#ff3b28" stop-opacity="0"/></radialGradient></defs>' + ''.join(f'<svg x="{(i % 4) * W}" y="{(i // 4) * H}" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{c}</svg>' for i, c in enumerate(cells)) + '</svg>'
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
def arm_pass(ch, bar, k, s, clav):
    """Everything in 'left arm' space. arm = (raise, spread, elbow, swivel, handtwist, wristbend) degrees; on = share of the hand that is glued to its grip target."""
    ax, az, el, sw, tw, wb = k['arm' + s]; sh = k['shrug' + s] if ('shrug' + s) in k else k['shrug']; root = ch @ (sSH + clav + Vector((0, 0, sh))); Rc = ch.to_3x3(); on = k['on' + s]
    R = Rc @ Matrix.Rotation(ax * D2R, 3, 'X') @ Matrix.Rotation(az * D2R, 3, -Y) @ Matrix.Rotation(-sw * D2R, 3, 'Z'); F = R @ Matrix.Rotation(el * D2R, 3, 'X')
    wr = root + (R @ DOWN) * L1 + (F @ DOWN) * L2; H = F @ Matrix.Rotation(tw * D2R, 3, 'Z') @ Matrix.Rotation((wb + WB0) * D2R, 3, 'X'); H = fr_axis(H @ X, H @ DOWN) @ HAND0.inverted(); pole = R @ Y
    if on > 0:
        base = {'bar': bar, 'world': Matrix.Identity(4), 'chest': ch}[k['base']]; T = base @ A(k['grip' + s]); hd, hn = k.get('hd' + s), k.get('hn' + s); pl = A(k['elbow' + s]) if ('elbow' + s) in k else A(k['elbow']); pl = ch @ A(k['elb']) - root if 'elb' in k else pl
        if hd: d = A(hd).normalized(); n = A(hn); G = fr_axis(d.cross(n), d) @ HAND0.inverted(); w = T - G @ (sGR - sWR)
        else:
            a = base.to_3x3() @ (X * (-1 if k.get('under') else 1)); d = (T - root).normalized()      # under: palms up, the curl grip
            for _ in range(5): G = fr_axis(a, d) @ HAND0.inverted(); w = T - G @ (sGR - sWR); mid = two_bone(root, w, pl, sSH, sEL, sWR, P_ARM, L1, L2)[2]; d = (w - mid).normalized()
        if on < 1: H = H.to_quaternion().slerp(G.to_quaternion(), on).to_matrix(); wr = wr.lerp(w, on); pole = pole.lerp(pl, on)
        else: H, wr, pole = G, w, pl
    U, Fo, _ = two_bone(root, wr, pole, sSH, sEL, sWR, P_ARM, L1, L2); Hd = Matrix.Translation(wr) @ H.to_4x4() @ Matrix.Translation(-sWR); U, Fo, Hd = U @ ROTI, Fo @ ROTI, Hd @ ROTHI
    q = (Fo.to_3x3().inverted() @ Hd.to_3x3()).to_quaternion(); a = 2 * math.atan2(q.x * FAX.x + q.y * FAX.y + q.z * FAX.z, q.w); a = (a + math.pi) % (2 * math.pi) - math.pi
    # the deltoid turns half way with the arm (and takes a third of its twist), so chest, shoulder and sleeve share the bend instead of pinching at one ring
    R_ = Rc.inverted() @ U.to_3x3(); a1 = R_ @ UAX; sw_ = UAX.rotation_difference(a1); tq = sw_.inverted() @ R_.to_quaternion(); tw_ = 2 * math.atan2(tq.x * UAX.x + tq.y * UAX.y + tq.z * UAX.z, tq.w); tw_ = (tw_ + math.pi) % (2 * math.pi) - math.pi
    De = Matrix.Translation(U @ sSH) @ (Rc @ Quaternion().slerp(sw_, .5).to_matrix() @ Matrix.Rotation(tw_ * .35, 3, UAX)).to_4x4() @ Matrix.Translation(-sSH)
    return {'upperArm': U, 'delt': De, 'bicep': U, 'foreArm': Fo, 'fore': Fo @ about(A(WR2), Matrix.Rotation(a * .5, 4, FAX)), 'hand': Hd, 'fist': Hd, 'palm': Hd}, a1      # `fore` takes half of the wrist turn
def solve_arm(ch, bar, k, s):
    """The collar bone lifts and closes in once the arm rises past the shoulder, as a real one does."""
    up = arm_pass(ch, bar, k, s, Vector((0, 0, 0)))[1].angle(DOWN) / D2R; r, d = float(ss(65, 170, up)), 1 - float(ss(20, 70, up))
    return arm_pass(ch, bar, k, s, Vector((-.016 * r - .003 * d, -.004 * r, .058 * r - .013 * d)))[0]
ROTI, ROTHI, FAX, UAX = ROT.inverted(), ROTH.inverted(), A(EL2 - WR2).normalized(), A(EL2 - SH).normalized(); WB0 = 24                              # an empty hand lines up with the forearm (the grip pose has the palm in front of the bar)
BALL, HEEL = Vector((AN[0], -.175, .004)), Vector((AN[0], .105, .008)); SOLE = [Vector((AN[0] + x, y, z)) for x in (-.06, .07) for y, z in ((.150, .008), (.110, 0), (-.235, 0), (-.280, .007), (-.312, .020))]      # what the trainers stand on
def solve_leg(hp, k, s):
    dx, dy, dz, pt, yw = k['foot' + s]; Ft = Matrix.Translation((dx, dy, dz)) @ about(HEEL, Matrix.Rotation(yw * D2R, 4, 'Z')) @ about(BALL if pt > 0 else HEEL, Matrix.Rotation(pt * D2R, 4, 'X')); Ft = Matrix.Translation((0, 0, max(0, -min((Ft @ q).z for q in SOLE)))) @ Ft      # rolls over the toe, never through the ground
    U, Sh, _ = two_bone(hp @ sHI, Ft @ sAN, A(k['knee' + s] if ('knee' + s) in k else k['knee']), sHI, sKN, sAN, P_LEG, T1, T2); q = (U.to_3x3().inverted() @ Sh.to_3x3()).to_quaternion(); Kn = Matrix.Translation(U @ sKN) @ (U.to_3x3() @ Quaternion().slerp(q, .5).to_matrix()).to_4x4() @ Matrix.Translation(-sKN); return {'thigh': U, 'knee': Kn, 'shin': Sh, 'foot': Ft}
BASE = dict(hip=(0, 0, 0), hipr=(0, 0, 0), tor=(0, 0, 0), head=(0, 0, 0), headp=(0, 0, 0), bar=(0, float(GR[1]), .30), barr=(0, 0), shrug=0., armL=(-3, 6, -16, 0, 48, 0), armR=(-3, 6, -16, 0, 48, 0), onL=0., onR=0., gripL=(1.05 / K, 0, 0), gripR=(1.05 / K, 0, 0), elbow=(.5, .8, -.2),
            footL=(.01, 0, 0, 0, 9), footR=(.01, 0, 0, 0, 9), knee=(.35, -1, 0), base='bar')
def chest_of(k): t = k['tor']; return Matrix.Translation(A(k['hip'])) @ about(Vector((0, 0, HZ)), eul(*k['hipr'])) @ about(Vector((0, 0, SZ)), eul(*(q * .45 for q in t))) @ about(Vector((0, 0, CZ_)), eul(*(q * .55 for q in t)))
def pose(k):
    """-> deform matrix (rest space to posed space, metres) for every bone except the hair."""
    k = {**BASE, **k}; D = {'root': Matrix.Identity(4)}; piv = Vector((0, 0, HZ)); D['hips'] = Matrix.Translation(A(k['hip'])) @ about(piv, eul(*k['hipr']))
    t = k['tor']; D['spine'] = D['hips'] @ about(Vector((0, 0, SZ)), eul(*(q * .45 for q in t))); D['chest'] = D['spine'] @ about(Vector((0, 0, CZ_)), eul(*(q * .55 for q in t))); D['bulk'] = D['chest']
    D['head'] = D['chest'] @ Matrix.Translation(A(k['headp'])) @ about(A(NECK), eul(*k['head'])); D['headTop'] = D['head']; bk = k.get('back', (0, 0)); D['back'] = D['chest'] @ about(Vector((0, .13, 1.18)), eul(bk[0], bk[1]))
    b0 = Vector((0, float(GR[1]), float(GR[2]))); D['bar'] = Matrix.Translation(A(k['bar'])) @ Matrix.Rotation(k['barr'][0] * D2R, 4, 'Y') @ Matrix.Rotation(k['barr'][1] * D2R, 4, 'X') @ Matrix.Translation(-b0); barM = D['bar'] @ Matrix.Translation(b0)
    for s, m in (('L', lambda M: M), ('R', lambda M: FLIP @ M @ FLIP)):
        for b, M in {**solve_arm(m(D['chest']), m(barM), k, s), **solve_leg(m(D['hips']), k, s)}.items(): D[b + '.' + s] = m(M)
    b = k.get('bic', 0); D['_S'] = {'bicep.' + s: (1 + .32 * b, 1 + .17 * b) for s in 'LR'} if 'bic' in k else {}      # swelling of the biceps: forwards, sideways
    return D

# ================================================================= clip engine: per-channel keys, eased, each body part lags a little behind the hips
EZ = {'l': lambda t: t, 'oC': lambda t: 1 - (1 - t) ** 3, 'iQ': lambda t: t * t, 'oQ': lambda t: 1 - (1 - t) ** 2, 'iC': lambda t: t ** 3, 'io': lambda t: t * t * (3 - 2 * t), 'oB': lambda t: 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2}
def lagof(c): return {'tor': 15, 'shrug': 25, 'back': 60, 'head': 55, 'headp': 40, 'bar': 0, 'barr': 0}.get(c, 30 if c[:3] == 'arm' else 0)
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
# ---- BICEP CURLS. The bar hangs at the thighs, palms up, elbows pinned to the ribs. One channel drives it all: `cur` = angle of the forearms, 0 hanging, 90 level, 134 at the top: a little in front of the shoulders, so the biceps shows between forearm and sleeve.
# The bar rides on that arc in chest space, so it follows every lean of the body; `rk` (0..1) lays it on the front of the shoulders, `bic` swells the biceps
FA_L, GX = L_FO + L_HA, 1.03 / K; C0, C1 = 32., 134.; ELB0, ELB1 = V((.290, -.012, .972)), V((.300, -.086, .986)); FR_ = math.sqrt(FA_L ** 2 - (GX - .295) ** 2) - .002; RACKP = V((0, -.172, 1.308)); BMIN = 1.80 / K     # the biggest heads are 3.6 units tall and may not dig into the lawn
def thigh_front(k, z):                            # how far forward (y) the thigh reaches at height z, so that the bar always hangs in front of it
    k = {**BASE, **k}; H_ = Matrix.Translation(A(k['hip'])) @ about(Vector((0, 0, HZ)), eul(*k['hipr'])); y = 9.
    for s, M in (('L', H_), ('R', FLIP @ H_ @ FLIP)): h_ = M @ sHI; U = solve_leg(M, k, s)['thigh']; n = U @ sKN; t = max(0, min(1.1, (h_.z - z) / max(h_.z - n.z, .05))); y = min(y, h_.y + (n.y - h_.y) * t - (.122 - .022 * t) / max(.6, (h_.z - n.z) / max((h_ - n).length, .01)))
    return y - BR - .020
def curl(ms, k):
    c = k.pop('cur'); u = (c - C0) / (C1 - C0); u = max(-.1, min(1.05, u)); E_ = ELB0 + (ELB1 - ELB0) * (u * u * (3 - 2 * u) if 0 < u < 1 else u); k['elb'] = tuple(E_); a = math.radians(c); q = V((0, E_[1] - FR_ * math.sin(a), E_[2] - FR_ * math.cos(a))); rk = k.pop('rk', 0.); q = q + (RACKP - q) * rk
    w = chest_of({**BASE, **k}) @ A(q); z = w.z; z = max(z, BMIN) if z < BMIN + .2 else z; y = min(w.y, thigh_front(k, z)) if z < .98 else w.y; k['bar'] = (w.x, y, z)
CURLH = dict(onL=1., onR=1., under=1, gripL=(GX, 0, 0), gripR=(GX, 0, 0), knee=(.38, -1, 0), barr=(0, 0), footL=(.060, 0, 0, 0, 18), footR=(.060, 0, 0, 0, 18))
STAND = dict(hip=(0, -.012, -.008), hipr=(-1, 0, 0), tor=(-3, 0, 0), head=(3, 0, 0), shrug=0., cur=C0, bic=.05)
DIPC = dict(hip=(0, .018, -.024), hipr=(6, 0, 0), tor=(7, 0, 0), head=(-6, 0, 0), shrug=-.032, cur=C0 - 3, bic=.1)
TOPC = dict(hip=(0, -.050, -.006), hipr=(-6, 0, 0), tor=(-11, 0, 0), head=(0, 0, 0), shrug=.030, cur=C1 + 1, bic=1.45)
CATCHC = dict(hip=(0, .028, -.036), hipr=(9, 0, 0), tor=(13, 0, 0), head=(-14, 0, 0), shrug=-.052,      # knees only give a touch: shoulders, back and bar take the weight
              cur=C0 - 2, bic=.15)
def shake(ms, k, a, b, amp=1., hz=15):
    if a < ms < b: w = min(1, (ms - a) / 40, (b - ms) / 40) * amp; s = math.sin(ms / 1000 * hz * 2 * math.pi); c = math.sin(ms / 1000 * hz * 1.37 * 2 * math.pi + 1); plus(k, 'cur', 1.6 * s * w); plus(k, 'barr', 1.3 * c * w, 0); plus(k, 'hip', .004 * c * w, 0, -.003 * abs(s) * w); plus(k, 'head', 0, 1.8 * s * w, 0); plus(k, 'tor', .8 * c * w, 0, 0)
def cclip(name, dur, keys, loop=False, sh=(), lag=.6, base=CURLH, **kw):
    def add(ms, k):
        for q in sh: shake(ms, k, *q)
        curl(ms, k)
    clip(name, dur, keys, loop=loop, add=add, base=base, lag=lag, **kw)
# one curl, 700 ms: breath and dip, a slow start and a fast finish, squeeze (hit at 330), then the weight wins: caught at the thighs at 580
cclip('lift', 700, [(0, STAND), (90, DIPC, 'io'), (155, dict(hip=(0, -.030, -.014), hipr=(-4, 0, 0), tor=(-7, 0, 0), head=(-2, 0, 0), shrug=.020, cur=41, bic=.45), 'io'), (215, dict(hip=(0, -.052, -.010), hipr=(-7, 0, 0), tor=(-13, 0, 0), head=(2, 0, 0), cur=60, bic=.7), 'l'), (275, dict(tor=(-14, 0, 0), cur=94, bic=1.1), 'l'), (330, TOPC, 'l'), (356, dict(cur=C1 - 5, bic=1.62), 'oQ'), (385, dict(TOPC, bic=1.52), 'io'), (430, dict(TOPC, head=(1, 0, 0), bic=1.45), 'l'),
                    (490, dict(hip=(0, -.030, -.010), hipr=(-3, 0, 0), tor=(-7, 0, 0), shrug=.010, cur=105, bic=.7), 'iQ'), (540, dict(hip=(0, .0, -.022), hipr=(2, 0, 0), tor=(0, 0, 0), head=(-2, 0, 0), cur=61, bic=.3), 'l'), (580, CATCHC, 'l'), (612, dict(cur=C0 + 9, hip=(0, .026, -.034), shrug=-.044), 'oQ'), (645, dict(cur=C0 - 1, hip=(0, .012, -.020), hipr=(4, 0, 0), tor=(4, 0, 0), shrug=-.020), 'iQ'), (700, STAND, 'io')], sh=((328, 440, 1.),))
# fast repeats: a loop that starts and ends in the same standing pose
cclip('pump', 360, [(0, STAND), (34, dict(DIPC, hip=(0, .010, -.020), tor=(3, 0, 0)), 'io'), (80, dict(hip=(0, -.040, -.012), hipr=(-5, 0, 0), tor=(-10, 0, 0), shrug=.015, cur=58, bic=.7), 'iQ'), (150, TOPC, 'l'), (172, dict(cur=C1 - 4, bic=1.55), 'oQ'), (205, dict(TOPC, bic=1.4), 'l'), (260, dict(hip=(0, -.010, -.016), hipr=(0, 0, 0), tor=(-3, 0, 0), cur=84, bic=.6), 'iQ'), (310, dict(CATCHC, hip=(0, .020, -.032), tor=(8, 0, 0), hipr=(6, 0, 0), head=(-9, 0, 0)), 'l'), (334, dict(cur=C0 + 5), 'oQ'), (360, STAND, 'io')], loop=True, sh=((148, 208, .8),), lag=.35)
FLEX = dict(hip=(.02, -.015, -.012), hipr=(-2, 3, 0), tor=(-7, -6, 0), head=(2, 5, 26), armL=(4, 82, -112, -92, 60, 0), armR=(4, 82, -112, -92, 60, 0), shrug=.02)
FLEXA = dict(armL=(6, 70, -120, -92, 60, 0), armR=(6, 70, -120, -92, 60, 0)); LETGO = dict(onL=0., onR=0.); GRAB = dict(onL=1., onR=1.)
GRIND = lambda cur, lean, bic, sway=0: dict(hip=(.012 * sway, -.062, -.014), hipr=(-8, 1.5 * sway, 0), tor=(-lean, 2 * sway, 1.5 * sway), head=(4, 5 * sway, 0), shrug=.030, cur=cur, bic=bic)
# mega, 1400 ms: a big wind-up swing, a grinding curl that shakes, explodes to the top (hit at 700), the bar settles on the shoulders, hands off, double biceps and a grin, then it crashes back (1320)
cclip('mega', 1400, [(0, {**STAND, **GRAB, **FLEXA, 'rk': 0.}), (95, dict(hip=(0, .028, -.026), hipr=(10, 0, 0), tor=(12, 0, 0), head=(-12, 0, 0), shrug=-.036, cur=C0 - 4, bic=.1), 'io'), (175, dict(hip=(0, -.055, -.015), hipr=(-7, 0, 0), tor=(-6, 0, 0), head=(2, 0, 0), shrug=.010, cur=49, bic=.35), 'io'), (260, dict(hip=(0, .036, -.050), hipr=(12, 0, 0), tor=(17, 0, 0), head=(-20, 0, 0), shrug=-.052, cur=C0 - 5, bic=.2), 'io'),
                     (330, GRIND(45, 8, .7, .6), 'io'), (420, GRIND(58, 14, .85, -1), 'l'), (510, GRIND(71, 17, 1., 1), 'l'), (585, GRIND(83, 19, 1.1, -1), 'l'), (640, GRIND(88, 21, 1.15, .6), 'l'), (700, dict(TOPC, hip=(0, -.045, .030), hipr=(-4, 0, 0), tor=(-9, 0, 0), head=(-6, 0, 0), shrug=.055, cur=C1 + 4, bic=2.1, footL=(.060, 0, 0, 16, 18), footR=(.060, 0, 0, 16, 18)), 'iQ'), (740, dict(cur=C1 - 2, bic=2.3, hip=(0, -.045, -.012), footL=(.060, 0, 0, 0, 18), footR=(.060, 0, 0, 0, 18)), 'oQ'),
                     (800, dict(TOPC, **GRAB, cur=C1, rk=0., bic=1.7, hip=(0, -.050, -.014), tor=(-11, 0, 0)), 'io'), (850, dict(rk=1., head=(-9, 0, 0)), 'io'), (870, dict(onL=.0, onR=.0), 'l'), (905, dict(LETGO, **FLEXA, bic=2.0, tor=(-9, 5, 0), head=(-6, 5, 0), shrug=.030, hip=(0, -.050, -.030)), 'oB'), (1000, dict(tor=(-10, 5, 0), head=(-7, 7, 0), bic=1.7, hip=(0, -.050, -.012)), 'io'), (1105, dict(LETGO, **FLEXA, bic=2.0, tor=(-10, -4, 0), head=(-7, -6, 0), rk=1.), 'io'),
                     (1165, dict(GRAB, rk=1., tor=(-9, 0, 0), head=(-6, 0, 0), bic=1.), 'io'), (1195, dict(rk=.0, cur=C1, hip=(0, -.040, -.012), hipr=(-5, 0, 0), tor=(-9, 0, 0), shrug=.020, bic=.9), 'io'), (1245, dict(hip=(0, -.020, -.018), hipr=(-1, 0, 0), tor=(-4, 0, 0), shrug=.0, cur=98, bic=.5), 'iQ'), (1285, dict(hip=(0, .010, -.026), hipr=(4, 0, 0), tor=(3, 0, 0), head=(-6, 0, 0), cur=60, bic=.3), 'l'), (1320, dict(CATCHC, hip=(0, .036, -.052), hipr=(11, 0, 0), tor=(18, 0, 0), head=(-20, 0, 0), shrug=-.060), 'l'), (1348, dict(cur=C0 + 9), 'oQ'), (1372, dict(cur=C0 - 1, hip=(0, .016, -.028), hipr=(6, 0, 0), tor=(6, 0, 0), shrug=-.026), 'iQ'), (1400, STAND, 'io')],
      sh=((275, 420, 1.2, 13), (420, 650, 2.6, 13), (690, 800, 1.6)), lag=.5, base={c: v for c, v in CURLH.items()})

# ---- the big egg (2.0 units tall, 1.55 wide) sits on the 'bar' socket: the bone is its centre
EGGH = dict(onL=1., onR=1., gripL=(.232, -.135, -.115), gripR=(.232, -.135, -.115), hdL=(-.66, -.62, -.12), hdR=(-.66, -.62, -.12), hnL=(-.72, .55, .38), hnR=(-.72, .55, .38), elbow=(1, .35, -.45), knee=(.4, -1, 0))
EG0 = {c: v for c, v in EGGH.items() if c not in ('onL', 'onR')}; ON = dict(onL=1., onR=1.); OFF = dict(onL=0., onR=0.)
E0 = (0, -.420, .955)
def f_hold(ms):                                   # heavy: leans back against it, sways, hitches it up once
    t = ms / 2400; b = .5 - .5 * math.cos(4 * math.pi * t); w = sn(t); u = max(0, 1 - abs(ms - 1900) / 170); u = u * u * (3 - 2 * u)
    return dict(EGGH, hip=(.012 * w, -.035, -.040 + .010 * b - .030 * u), hipr=(-7, -1.2 * w, 0), tor=(-6 - 2 * b, 1.6 * w, 0), head=(9 + 2 * b, -2 * w, 6 * sn(t - .1)), bar=(E0[0] + .010 * w, E0[1], E0[2] + .010 * b + .030 * u), barr=(2.2 * w, 0), shrug=.010 + .010 * b + .02 * u, footL=(.045, -.01, 0, 0, 16), footR=(.045, .02, 0, 0, 18))
fclip('hold', 2400, f_hold, wind=(.4, 1.2, .1)); H0 = {c: v for c, v in f_hold(0).items() if c in ('hip', 'hipr', 'tor', 'head', 'bar', 'barr', 'shrug', 'footL', 'footR')}
OUTA = dict(armL=(-166, 12, -6, 80, 95, -12), armR=(-166, 12, -6, 80, 95, -12)); FW2 = dict(footL=(.075, 0, 0, 0, 18), footR=(.075, 0, 0, 0, 18))
WATCH = dict(onR=1., base='chest', gripR=(.150, -.250, 1.665), hdR=(-.94, -.12, .10), hnR=(.12, .30, -1), elbowR=(1, -.35, -.35), hip=(0, -.02, -.014), hipr=(-3, 0, 0), tor=(-9, 0, 0), head=(-24, 0, 0), armR=(-120, 34, -110, 10, 40, 0), armL=(-6, 24, -62, -46, 50, 0), shrug=0., footL=(.05, -.03, 0, 0, 16), footR=(.05, .05, 0, 0, 22))
WEND = {**{c: v for c, v in WATCH.items() if c not in ('onR', 'base', 'gripR', 'hdR', 'hnR', 'elbowR')}, 'footL': (.09, 0, 0, 0, 18), 'footR': (.09, 0, 0, 0, 18)}
def throw_keys(sq, tk, rel, ap, ld, end, H):     # squat end, take-off, release, apex, landing, end (ms) and jump height
    CR = dict(hip=(0, .17, -.345), hipr=(32, 0, 0), tor=(20, 0, 0), head=(-38, 0, 0), bar=(0, -.455, .60), barr=(0, 0), shrug=-.03, **FW2)
    return [(0, dict(H0, **ON, **OUTA)), (sq - 40, CR, 'oC'), (sq, dict(CR, hip=(0, .175, -.360), bar=(0, -.455, .585)), 'l'), (tk, dict(hip=(0, -.04, .075), hipr=(-6, 0, 0), tor=(-10, 0, 0), head=(-24, 0, 0), bar=(0, -.470, 1.22), shrug=.04, footL=(.06, 0, .02, 46, 14), footR=(.06, 0, .02, 46, 14)), 'iQ'),
            (rel, dict(hip=(0, -.02, H * .84), hipr=(-10, 0, 0), tor=(-14, 0, 0), head=(-26, 0, 0), bar=(0, -.300, 2.02 + H * .86), shrug=.10, footL=(.05, .16, H * .86, 58, 10), footR=(.05, .08, H * .80, 50, 10), **ON), 'l'), (rel + 1, OUTA, 'l'), (rel + 55, OFF, 'oQ'), (ap, dict(hip=(0, -.02, H), hipr=(-4, 0, 0), tor=(-12, 0, 0), head=(-34, 0, 0), bar=(0, -.300, 2.02 + H), footL=(.05, .22, H + .12, 46, 10), footR=(.05, -.10, H + .05, 40, 10), armL=(-172, 18, -10, 80, 95, -14), armR=(-172, 18, -10, 80, 95, -14)), 'oQ'),
            (ld - 60, dict(hipr=(4, 0, 0), tor=(-4, 0, 0), armL=(-146, 42, -24, 70, 85, 0), armR=(-146, 42, -24, 70, 85, 0), footL=(.09, 0, .08, 12, 18), footR=(.09, 0, .08, 12, 18), hip=(0, 0, .09)), 'iQ'), (ld, dict(footL=(.09, 0, 0, 0, 18), footR=(.09, 0, 0, 0, 18), hip=(0, .04, -.07)), 'l'), (ld + 75, dict(hip=(0, .11, -.265), hipr=(20, 0, 0), tor=(10, 0, 0), head=(-48, 0, 0), shrug=.02, bar=(0, -.300, 2.02), armL=(-70, 48, -34, 0, 30, 0), armR=(-70, 48, -34, 0, 30, 0)), 'oQ'), (end, WEND, 'io')]
clip('throw', 900, throw_keys(270, 372, 450, 520, 690, 900, .34), base=dict(EG0), lag=.4)
def f_bounce(ms):                                 # springing on the spot with the egg; the game adds the hop
    p = ms / 1250; h = math.sin(math.pi * p); c = max(0, 1 - min(p, 1 - p) / .13); c = c * c * (3 - 2 * c); up = math.cos(math.pi * p); tuck = ss(.62, .98, h); st = (1 - c) * (1 - tuck); pt = 46 * st * (.45 + .55 * up if up > 0 else .45 + .1 * up); fz = .20 * tuck + .02 * st
    return dict(EGGH, hip=(0, .12 * c - .02, -.330 * c - .02 * tuck), hipr=(26 * c + 2 * tuck, 0, 0), tor=(12 * c - 10 * st - 4 * tuck, 0, 0), head=(-26 * c - 6 * st - 4 * tuck - 8 * max(0, up) * st, 3, 6), bar=(0, E0[1] - .02 * c, E0[2] - .34 * c + .08 * tuck - .04 * up * st + .02 * st), barr=(4 * up, 0), shrug=.04 * tuck - .02 * c,
                footL=(.06, -.03 * tuck, fz, pt - 12 * tuck, 16), footR=(.06, .09 * tuck, fz * .6, pt + 16 * tuck, 16))
fclip('bounce', 1250, f_bounce, wind=(0, .6, 0))
def f_watch(ms): t = ms / 2400; k = dict(WATCH); plus(k, 'hip', .014 * sn(t), 0, .006 * sn(2 * t)); plus(k, 'tor', 1.2 * sn(2 * t + .1), 1.5 * sn(t), 0); plus(k, 'head', 1.5 * sn(2 * t + .2), -2 * sn(t + .1), 7 * sn(t + .15)); plus(k, 'gripR', .004 * sn(2 * t), .006 * sn(2 * t + .1), .008 * sn(2 * t + .2) - .010 * sn(t + .15)); return k
fclip('watch', 2400, f_watch, wind=(.3, 1.2, .1))

# ---- landing shock wave, hatch
clip('knockback', 520, [(0, dict(hip=(0, 0, 0), hipr=(0, 0, 0), tor=(-4, 0, 0), head=(-10, 0, 0), armL=(-20, 20, -30, 0, 40, 0), armR=(-20, 20, -30, 0, 40, 0), footL=(.04, 0, 0, 0, 10), footR=(.04, 0, 0, 0, 10))), (90, dict(hip=(0, .16, .10), hipr=(-20, 4, 0), tor=(-14, 0, 0), head=(16, 0, 0), armL=(-96, 34, -14, 0, 30, 0), armR=(-88, 40, -20, 0, 30, 0), footL=(.05, -.32, .24, -30, 8), footR=(.06, -.12, .16, -20, 8)), 'oC'), (220, dict(hip=(0, .16, -.31), hipr=(24, 0, 0), tor=(15, 0, 0), head=(-42, 0, 0), armL=(-30, 62, -26, 0, 30, 0), armR=(-24, 66, -30, 0, 30, 0), footL=(.12, -.03, 0, 0, 20), footR=(.12, .14, 0, 0, 24)), 'iQ'), (300, dict(hip=(0, .17, -.34), hipr=(27, 0, 0), tor=(19, 0, 0)), 'oQ'), (520, dict(hip=(0, 0, -.03), hipr=(2, 0, 0), tor=(2, 0, 0), head=(-4, 0, 0), armL=(-12, 16, -34, 0, 45, 0), armR=(-12, 16, -34, 0, 45, 0), footL=(.05, 0, 0, 0, 14), footR=(.05, .04, 0, 0, 18)), 'io')])
LEAN = dict(hip=(0, .16, -.200), hipr=(28, 0, 0), tor=(20, 0, 0), head=(-32, 0, 0), headp=(0, -.01, 0), onL=1., onR=1., base='world', gripL=(.165, -.165, .560), gripR=(.165, -.165, .560), hdL=(-.20, -.55, -.80), hdR=(-.20, -.55, -.80), hnL=(-.1, .80, -.55), hnR=(-.1, .80, -.55), elbow=(1, .35, .2), footL=(.07, 0, 0, 0, 18), footR=(.07, 0, 0, 0, 18), knee=(.45, -1, 0), shrug=.03)
def f_lean(ms): t = ms / 1800; k = dict(LEAN); plus(k, 'hip', .010 * sn(t), 0, .007 * sn(2 * t)); plus(k, 'tor', 1.5 * sn(2 * t), 0, 0); plus(k, 'head', -1.5 * sn(2 * t + .1), 5 * sn(t + .1), 5 * sn(t)); return k
fclip('leanin', 1800, f_lean)
LK = {c: v for c, v in LEAN.items() if c in ('hip', 'hipr', 'tor', 'head', 'shrug')}
clip('flinch', 300, [(0, LK), (60, dict(hip=(0, .20, -.17), hipr=(20, 0, 0), tor=(10, 0, 0), head=(-14, 6, 0), shrug=.07), 'oC'), (110, dict(hip=(0, .20, -.17), hipr=(20, 0, 0), tor=(10, 0, 0), head=(-14, 6, 0), shrug=.07), 'l'), (300, LK, 'io')], base={c: v for c, v in LEAN.items() if c not in LK}, lag=.5)
CROUCH = dict(hip=(0, .12, -.260), hipr=(20, 0, 0), tor=(8, 0, 0), head=(-20, 0, 0), armL=(-40, 20, -112, 0, 30, 0), armR=(-40, 20, -112, 0, 30, 0), footL=(.07, 0, 0, 0, 16), footR=(.07, 0, 0, 0, 16), shrug=0.)
CHUP = dict(hip=(0, -.02, .42), hipr=(-6, 4, 0), tor=(-9, 6, 0), head=(-10, -9, 0), armL=(-160, 28, -22, 80, 95, 0), armR=(-168, 16, -10, 80, 95, 0), footL=(.08, .30, .62, 66, 8), footR=(.05, .02, .33, 48, 8), shrug=.06)
CH2 = {**CROUCH, 'hip': (0, .07, -.15), 'hipr': (11, 0, 0), 'tor': (4, 0, 0), 'head': (-13, 0, 0)}; TAKE = dict(footL=(.07, 0, 0, 42, 14), footR=(.07, 0, 0, 42, 14))
def hop(t0, up, d=700): return [(t0 + 70, TAKE, 'iQ'), (t0 + 175, {**up}, 'oC'), (t0 + 300, dict(hip=(0, -.02, .46), armL=up['armL'], armR=up['armR']), 'oQ'), (t0 + 440, dict(footL=(.08, 0, .01, 10, 14), footR=(.08, 0, .01, 10, 14), armL=up['armL'], armR=up['armR'], hip=(0, 0, .02)), 'iQ'), (t0 + 530, {**CH2, 'armL': (-110, 38, -80, 40, 70, 0), 'armR': (-110, 38, -80, 40, 70, 0)}, 'oQ'), (t0 + d, CROUCH, 'io')]
clip('cheer', 1400, [(0, CROUCH)] + hop(0, CHUP) + hop(700, mirror(CHUP)), loop=True, wind=(0, .5, 0), lag=.6)

# ---- standing and running
def f_idle(ms):                                   # contrapposto: weight on the right leg, left knee soft, shoulders tipped the other way, chin up
    t = ms / 2600; b = .5 - .5 * math.cos(4 * math.pi * t); w = sn(t)                                     # two breaths, one slow sway
    return dict(hip=(-.030 + .012 * w, -.012, -.012 + .006 * b), hipr=(-3, 4.5 - 1.2 * w, 7 + 2 * w), tor=(-3 - 3 * b, -8 + 2.2 * w, -9 + 1.5 * w), head=(5 + 2 * b, 6 - 2.0 * sn(t - .04), 6 + 5 * sn(t - .08)), shrug=-.004 + .010 * b, armL=(4 + 2 * b + 2 * w, 9 + 2 * b, -26 + 4 * b, -4, 36, 6), armR=(-6 + 2 * b - 2 * w, 13 + 2 * b, -30 + 4 * b, -10, 32, 6), footL=(.050, -.070, 0, 0, 26), footR=(-.012, .030, 0, 0, 16))
fclip('idle', 2600, f_idle, wind=(.5, 1.5, .2))
SPEED = 16 / K; RUN = 420
def legs_run(p, duty=.255):
    """Foot path: on the ground it moves back at exactly the running speed, so it cannot slide."""
    half = SPEED * RUN / 1000 * duty / 2; o = {}
    for s, q in (('L', 0), ('R', .5)):
        u = (p + q) % 1
        if u < duty: y = -half + 2 * half * u / duty; z = 0; pt = -16 * (1 - ss(0, .22, u / duty)) + 46 * ss(.5, 1, u / duty)
        else:
            v = (u - duty) / (1 - duty); pts = [(0, half, .0, 46), (.16, half + .20, .22, 84), (.40, .20, .47, 88), (.64, -.27, .40, 26), (.84, -half - .13, .15, -20), (1, -half, 0, -16)]; y, z, pt = (float(np.interp(v, [a[0] for a in pts], [a[i] for a in pts])) for i in (1, 2, 3))
        o['foot' + s] = (-.055, y - .015, z, pt, 3)
    return o
_leg = [legs_run(i / 240) for i in range(240)]
def smooth_legs(p):                              # round the corners of the swing, keep the contact exact
    out = {}
    for s, q in (('L', 0), ('R', .5)):
        i = int(round(p * 240)); u = (p + q) % 1; w = 10 if .295 < u < .960 else 2 if .27 < u < .985 else 0; out['foot' + s] = tuple(np.mean([_leg[(i + d) % 240]['foot' + s] for d in range(-w, w + 1)], 0).tolist())
    return out
def f_run(ms):
    p = ms / RUN; b = math.cos(4 * math.pi * (p - .125)); w = math.cos(2 * math.pi * (p - .06))             # b: lowest just after each contact. w: +1 when the left foot is in front
    k = dict(hip=(.0, -.03, -.055 - .045 * b), hipr=(12 + 2 * b, -3 * w, -9 * w), tor=(12 + 3 * b, 3 * w, 20 * w), head=(-18 - 4 * b, -1 * w, -10 * w), knee=(.10, -1, 0), shrug=.008 - .010 * b, back=(7 * math.cos(4 * math.pi * (p - .25)), 3 * w), headp=(0, 0, .004 * math.cos(4 * math.pi * (p - .2))))
    k['armL'] = (-14 + 42 * w, 11, -94 + 16 * w, 0, 34, 0); k['armR'] = (-14 - 42 * w, 11, -94 - 16 * w, 0, 34, 0); k.update(smooth_legs(p % 1)); return k
fclip('run', RUN, f_run, wind=(.35, SPEED, .8))
# ---- jump
JB = dict()
JUP = dict(hip=(0, -.03, .035), hipr=(-6, 0, 0), tor=(-10, 0, 0), head=(-12, 0, 0), armL=(-148, 24, -22, 75, 95, 0), armR=(-148, 24, -22, 75, 95, 0), footL=(.0, .10, .02, 60, 8), footR=(.0, .03, .10, 44, 8), shrug=.05)
JTUCK = dict(hip=(0, .02, .02), hipr=(10, 0, 0), tor=(6, 0, 0), head=(-8, 0, 0), armL=(-84, 54, -44, 45, 65, 0), armR=(-60, 60, -44, 35, 55, 0), footL=(.03, -.12, .33, 14, 12), footR=(.03, .24, .22, 50, 12), shrug=.03)
JFALL = dict(hip=(0, 0, .02), hipr=(5, 0, 0), tor=(3, 0, 0), head=(12, 0, 0), armL=(-116, 52, -30, 60, 80, 0), armR=(-116, 52, -30, 60, 80, 0), footL=(.05, -.10, .08, 8, 14), footR=(.05, .10, .10, 26, 14), shrug=.045)
clip('jump', 380, [(0, dict(hip=(0, .13, -.28), hipr=(24, 0, 0), tor=(12, 0, 0), head=(-20, 0, 0), armL=(42, 14, -26, 0, 30, 0), armR=(42, 14, -26, 0, 30, 0), footL=(.04, 0, 0, 0, 12), footR=(.04, 0, 0, 0, 12), shrug=-.02)), (110, JUP, 'oC'), (200, {**JUP, 'hip': (0, -.02, .045)}, 'l'), (380, JTUCK, 'io')], base=JB, wind=(0, .4, -2), lag=.4)
def f_fall(ms):
    t = ms / 420; k = {**JB, **JFALL}; plus(k, 'armL', 10 * sn(t), 9 * sn(t + .25), 0, 0, 0, 0); plus(k, 'armR', 10 * sn(t + .5), 9 * sn(t + .75), 0, 0, 0, 0); plus(k, 'footL', 0, .07 * sn(t), .03 * sn(t + .2), 8 * sn(t), 0); plus(k, 'footR', 0, -.07 * sn(t), .03 * sn(t + .7), -8 * sn(t), 0); plus(k, 'tor', 0, 2 * sn(t), 0); return k
fclip('fall', 420, f_fall, wind=(.2, .3, 3.2))
clip('land', 260, [(0, JFALL), (65, dict(hip=(0, .17, -.37), hipr=(30, 0, 0), tor=(16, 0, 0), head=(-34, 0, 0), armL=(-28, 40, -30, 0, 30, 0), armR=(-28, 40, -30, 0, 30, 0), footL=(.09, 0, 0, 0, 20), footR=(.09, 0, 0, 0, 20), shrug=-.02), 'oC'), (95, dict(hip=(0, .17, -.38), hipr=(30, 0, 0), tor=(17, 0, 0)), 'l'), (260, {c: v for c, v in f_idle(0).items() if c in JFALL}, 'oB')], base=JB, lag=.4)
# ---- standing and running with the bar hanging at the thighs, palms up
def f_carry(ms): t = ms / 2600; b = .5 - .5 * math.cos(4 * math.pi * t); w = sn(t); k = dict(CURLH, **STAND); plus(k, 'hip', .010 * w, 0, .004 * b); plus(k, 'hipr', 0, -1.2 * w, 0); plus(k, 'tor', -2 * b, 1.8 * w, 0); plus(k, 'head', b, -1.5 * w, 5 * sn(t - .08)); plus(k, 'shrug', .008 * b); plus(k, 'cur', 1.5 * b); plus(k, 'barr', 1.0 * w, 0); curl(ms, k); return k
fclip('carry', 2600, f_carry, wind=(.4, 1.2, 0))
def f_crun(ms):                                   # short, heavy steps under the load; the bar is held at the hips, clear of the knees
    k = f_run(ms); p = ms / RUN; b = math.cos(4 * math.pi * (p - .125)); w = math.cos(2 * math.pi * (p - .06)); k.update(CURLH); k.update({'foot' + s: (.0, y, z * .50, pt * (.62 if z > .001 else 1), 6) for s in 'LR' for _, y, z, pt, _ in (smooth_legs(p % 1)['foot' + s],)})
    k.update(hip=(0, -.03, -.060 - .034 * b), hipr=(-1, -2.5 * w, -5 * w), tor=(-5 - 2 * b, 3 * w, 6 * w), head=(4, -1 * w, -2 * w), knee=(.16, -1, 0), shrug=.012 - .014 * b, cur=70 + 5 * math.cos(4 * math.pi * (p - .19)), barr=(2.5 * w, 0), bic=.5); curl(ms, k); return k
fclip('carryrun', RUN, f_crun, wind=(.35, SPEED, .8))
# ---- fidgets start and end in the idle pose
I0 = f_idle(0); IK = {c: I0[c] for c in ('hip', 'hipr', 'tor', 'head', 'armL', 'armR', 'shrug')}
def flexadd(ms, k):
    if 250 < ms < 720: s = math.sin(ms / 1000 * 9 * 2 * math.pi) * min(1, (ms - 250) / 60, (720 - ms) / 60); plus(k, 'armL', 0, 1.5 * s, -4 * s, 0, 0, 0); plus(k, 'armR', 0, 1.5 * s, -4 * s, 0, 0, 0); plus(k, 'shrug', .006 * s)
clip('flex', 900, [(0, IK), (110, dict(hip=(0, .06, -.12), hipr=(10, 0, 0), tor=(8, 0, 0), head=(-10, 0, 0), armL=(-20, 34, -106, -30, 20, 0), armR=(-20, 34, -106, -30, 20, 0)), 'oQ'), (240, {c: v for c, v in FLEX.items() if c in IK}, 'oB'), (470, dict(head=(2, 5, 26)), 'l'), (560, dict(head=(2, -5, -26), tor=(-7, 6, 0)), 'io'), (720, {**{c: v for c, v in FLEX.items() if c in IK}, 'tor': (-7, 6, 0), 'head': (2, -5, -26)}, 'l'), (900, IK, 'io')], base=dict(footL=I0['footL'], footR=I0['footR']), add=flexadd, wind=(.5, 1.5, .2))
WG = dict(base='chest', hdR=(-.90, -.1, .28), hnR=(.1, 1, -.2), elbowR=(1, -.3, -.4))
clip('wipe', 1000, [(0, dict(IK, onR=0., gripR=(.24, -.30, 1.50))), (200, dict(tor=(7, 5, -8), head=(10, -6, -4), onR=1., gripR=(-.075, -.258, 1.628), shrug=.02, hip=(.02, .02, -.055), armR=(-110, 30, -110, 0, 40, 0)), 'io'), (270, dict(gripR=(-.075, -.258, 1.628)), 'l'), (520, dict(gripR=(.150, -.214, 1.640), head=(4, 8, 10), tor=(3, -2, 4), onR=1.), 'io'), (620, dict(gripR=(.46, -.30, 1.38), head=(-2, 5, 6)), 'oQ'), (700, dict(armR=(-80, 50, -50, 0, 40, 0)), 'io'), (720, dict(gripR=(.46, -.26, 1.24), onR=1.), 'io'), (1000, dict(IK, onR=0.), 'io')], base=dict(WG, footL=I0['footL'], footR=I0['footR']), wind=(.5, 1.5, .2))
# ==/CLIPS==
ARMS = [dict(arm=a, fore=f, bulk=b, hand=h) for a, f, b, h in ((1, 1, 1, 1), (1.20, 1.14, 1.05, 1.02), (1.42, 1.30, 1.11, 1.05), (1.66, 1.47, 1.17, 1.08), (1.92, 1.66, 1.24, 1.12))]   # the five growth steps: bicep x/z, fore x/z, bulk x/z, hand all
def quickpack(size):
    import toy
    f = bpy.ops.uv.pack_islands; pack_ = toy.pack
    src = __import__('inspect').getsource(pack_).replace("shape_method='CONCAVE'", "shape_method='AABB'"); ns = dict(toy.__dict__); exec(src, ns); ns['pack'](size)
# ================================================================= hair: the top of the mop is one springy bone that arrives late
def hair_sim(D, dt, loop, wind):
    """A damped spring hung on the head: head acceleration and wind tip the mop over, up to 16 degrees."""
    c0 = Vector((0, .06, 1.83)); piv = Vector((0, .06, 1.70)); n = len(D); sub = 4; h = dt / sub; seq = list(range(n - 1)) * 5 if loop else [0] * int(.8 / dt) + list(range(n)); x = Vector((0, 0, 0)); v = Vector((0, 0, 0)); p0 = p1 = D[seq[0]]['head'] @ c0; res = [None] * n; w = 2 * math.pi * 4.6
    for step, i in enumerate(seq):
        M = D[i]['head']; p = M @ c0; a = (p - 2 * p0 + p1) / (dt * dt); p1, p0 = p0, p
        if step < 2: a = Vector((0, 0, 0))
        if a.length > 60: a *= 60 / a.length
        F = M.to_3x3().inverted() @ (-a * .55 + Vector(wind) * (1.5 + .5 * math.sin(step * dt * 9)))
        for _ in range(sub): v += (F - x * w * w - v * 2 * .22 * w) * h; x += v * h
        q = Vector((x.x, x.y, 0)); q *= min(1, .040 / max(q.length, 1e-6)) if q.length > .040 else 1; z = max(-.03, min(.03, x.z)); res[i] = {'hair': M @ Matrix.Translation(Vector((0, 0, z * .35))) @ about(piv, Matrix.Rotation(-q.y / .14, 4, 'X') @ Matrix.Rotation(q.x / .14, 4, 'Y'))}
    if loop: res[n - 1] = res[0]
    return res

SWELL = {}; OPEN = dict(hold='LR', throw='LR', bounce='LR', leanin='LR', flinch='LR', knockback='LR', watch='R')
def bake_clips(REST, HZ=120):
    """-> {clip: (times s, {bone: (T[n,3], R[n,4 xyzw])})} as local glTF transforms in game units."""
    out = {}
    only_ = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
    for name, (dur, f, loop, wind) in CLIPS.items():
        if only_ and name not in only_: continue
        n = max(2, int(round(dur / 1000 * HZ))) + 1; ts = np.linspace(0, dur, n)
        for m in MUST.get(name, ()): ts[np.abs(ts - m).argmin()] = m                     # hit moments land exactly on their millisecond
        D = [pose(f(float(t) if not (loop and i == n - 1) else 0.)) for i, t in enumerate(ts)]
        for d, s in zip(D, hair_sim(D, dur / 1000 / (n - 1), loop, wind)): d.update(s)
        tr = {}
        for b in ORDER[1:]:
            T, R = [], []
            for d in D: M = (d[PAR[b]] @ REST[PAR[b]]).inverted() @ d[b] @ REST[b]; q = M.to_quaternion(); T.append(M.translation * K); R.append((q.x, q.y, q.z, q.w))
            R = V(R); 
            for i in range(1, n): R[i] *= 1 if R[i] @ R[i - 1] >= 0 else -1
            tr[b] = (V(T), R)
        for s in OPEN.get(name, ''): tr['fist.' + s] += (np.full((n, 3), .001),); tr['palm.' + s] += (np.ones((n, 3)),)      # this clip shows the open hand
        for b in D[0]['_S']: f_ = SWELL[b] if b in SWELL else SWELL.setdefault(b, 0 if abs(REST[b].col[0][1]) > abs(REST[b].col[2][1]) else 2); tr[b] = tr[b] + (V([(d['_S'][b][0 if f_ == 0 else 1], 1, d['_S'][b][0 if f_ == 2 else 1]) for d in D]),)
        out[name] = (ts / 1000, tr)
    return out

MUST = {'lift': (90, 330, 430, 580), 'pump': (150, 310), 'mega': (260, 640, 700, 1320), 'throw': (300, 450)}       # hit moments that always get a key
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
    out = bytearray(); O = dict(asset=dict(version='2.0', generator='hero.py'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=[0], extras=dict(height=5.2, arms=ARMS))], nodes=[], meshes=[], materials=[], skins=[], animations=[], accessors=[], bufferViews=[], buffers=[])
    def view(data, **k):
        while len(out) % 4: out.append(0)
        O['bufferViews'].append(dict(buffer=0, byteOffset=len(out), byteLength=len(data), **k)); out.extend(data); return len(O['bufferViews']) - 1
    def acc(v, ct, n, ty, off=0, **k): d = dict(bufferView=v, componentType=ct, count=int(n), type=ty, **k); d.update(dict(byteOffset=off) if off else {}); O['accessors'].append(d); return len(O['accessors']) - 1
    ms = [(n['name'].strip('_').split('.')[0], J['meshes'][n['mesh']]['primitives'][0]) for n in J['nodes'] if 'mesh' in n]; allp = np.vstack([rd(p['attributes']['POSITION']) for _, p in ms]); lo_, hi_ = allp.min(0), allp.max(0); off, sc = (lo_ + hi_) / 2, float((hi_ - lo_).max() / 2); jn = [J['nodes'][i]['name'] for i in J['skins'][0]['joints']]
    gl = lambda p: V((p[0], p[2], -p[1])) * K; W0_, AX_ = gl(WR2), gl(WR2) - gl(EL2); AX_ = AX_ / np.linalg.norm(AX_)
    def wrist(P, N):                              # forearm and hand are two meshes: round the wrist both get the same normals, so the joint does not show
        for s in (1, -1):
            S_ = V((s, 1, 1)); q = P * S_ - W0_; l = q @ AX_; r = q - l[:, None] * AX_; d = np.linalg.norm(r, axis=1); k = ss(-.032 * K, -.010 * K, l) * (1 - ss(.012 * K, .036 * K, l)) * (d < .080 * K) * (P[:, 0] * s > 0); n = r / np.maximum(d, 1e-6)[:, None] * S_; N = N * (1 - k[:, None]) + n * k[:, None]
        return N / np.linalg.norm(N, axis=1, keepdims=True)
    # nodes: rig > meshes, root > bones
    nid = {}; O['nodes'].append(dict(name='rig', children=[]))
    for b_ in ORDER:
        M = REST[PAR[b_]].inverted() @ REST[b_] if PAR[b_] else Matrix.Rotation(-math.pi / 2, 4, 'X') @ REST[b_]; q = M.to_quaternion(); nid[b_] = len(O['nodes']); O['nodes'].append(dict(name=b_.replace('.', ''), translation=[round(x * K, 5) for x in M.translation], rotation=[round(x, 6) for x in (q.x, q.y, q.z, q.w)])); O['nodes'][nid[PAR[b_]] if PAR[b_] else 0].setdefault('children', []).append(nid[b_]); O['nodes'][nid[b_]].update(dict(scale=[.001] * 3) if b_[:4] == 'palm' else {})
        src_n = [n for n in J['nodes'] if n.get('name') == b_][0]; assert (Vector(src_n.get('translation', (0, 0, 0))) - M.translation * K).length < 1e-3, b_
    IB = rd(J['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1); Q = np.diag([sc, sc, sc, 1.]); Q[:3, 3] = off; ib = {n: IB[i] @ Q for i, n in enumerate(jn)}
    O['skins'].append(dict(skeleton=nid['root'], joints=[nid[b_] for b_ in ORDER], inverseBindMatrices=acc(view(np.stack([ib[b_] for b_ in ORDER]).transpose(0, 2, 1).astype(np.float32).tobytes()), 5126, len(ORDER), 'MAT4')))
    tot = [0, 0]
    for name, p in ms:
        a = {k: rd(v) for k, v in p['attributes'].items()}; n = len(a['POSITION']); X_ = np.zeros(n, np.dtype([('p', '<i2', 4), ('n', 'i1', 4), ('t', '<u2', 2), ('j', 'u1', 4), ('w', 'u1', 4)])); P = np.round((a['POSITION'] - off) / sc * 32767).astype(int); X_['p'][:, :3] = P; X_['n'][:, :3] = np.round((wrist(a['POSITION'], a['NORMAL']) if name != 'face' else a['NORMAL']) * 127); X_['t'] = np.round(np.clip(a['TEXCOORD_0'], 0, 1) * 65535)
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
    tolw = {'hips': .8, 'spine': 1, 'chest': 1, 'thigh': 1.1, 'knee': 3.5, 'shin': 1.3, 'foot': 1.8, 'upperArm': 1, 'foreArm': 1.3, 'hand': 1.8, 'head': 1.6}
    for name, (t, tr) in clips.items():
        ch = []; q_ = 1.0 if CLIPS[name][2] and name not in ('cheer', 'run', 'carryrun') else 1.1 if name == 'run' else 1.5 if 'run' in name else 2.6
        for b_, (T, R, *Sc) in tr.items():
            M = REST[PAR[b_]].inverted() @ REST[b_]; rq = M.to_quaternion(); rq = V((rq.x, rq.y, rq.z, rq.w)); rt = V(M.translation) * K; base = b_.split('.')[0]
            if np.abs(T - rt).max() > (.004 if base in ('hips', 'bar') else .035): ch.append((b_, 'translation', T, (.03 if base in ('hips', 'bar') else .06) * q_, 0))
            if Sc: ch.append((b_, 'scale', Sc[0], .03, 0))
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

def ship(REST): glb(OUT + '/mesh.glb', os.path.abspath(ASSETS + '/hero.glb'), REST, bake_clips(REST)); print({n: round(c[0] / 1000, 2) for n, c in CLIPS.items()}, 'mark', round(time.time() - T0, 1))

# ================================================================= build
def build():
    S = model(); parts = list(PARTS); stats['model_s'] = round(time.time() - T0, 1); h = [p for p in parts if p.name == 'head'][0].lo; bv = BVHTree.FromPolygons([v.co.copy() for v in h.data.vertices], [p.vertices[:] for p in h.data.polygons])
    for p in parts: weld_poles(p.lo) if p.name not in ('pants', 'shoe', 'head', 'tee', 'mop', 'fist', 'palm', 'tape') else None
    whole = {p.name: p.lo.data.copy() for p in parts if p.name in ('cuff', 'tee', 'collar', 'tape', 'sock', 'cap')}; bw = [p.bone for p in parts]
    for p in parts: p.bone = {'mop': 'head', 'tongue': 'foot.L'}.get(p.name, p.bone)       # one group for hidden-face removal
    stats['culled'] = cull(parts)
    for p, b in zip(parts, bw): p.bone = b      # open rims stay whole, a half-culled rim looks torn
    for p in parts: p.lo.data = whole.get(p.name, p.lo.data)
    if '--parts' in sys.argv:
        for p in parts:
            me = p.lo.data; ul = me.uv_layers[0].data; print('%-12s tris %5d  verts %5d' % (p.name, tris(p.lo) * (2 if p.mirror else 1), len({(l.vertex_index, round(ul[l.index].uv.x, 4), round(ul[l.index].uv.y, 4)) for l in me.loops}) * (2 if p.mirror else 1)))
    import toy; only_ = toy.only                      # the fist and the open palm sit in the same place: while one is baked the other must not shade it, and the rest of him sees the fist
    def only1(*o, **k):
        for p in parts:
            if p.name in ('fist', 'palm'):
                for q in (p.hi, getattr(p, 'hiM', None)):
                    if q: q.hide_render = (p.name == 'palm') != (o[0] in [r.hi for r in parts if r.name == 'palm'])
        return only_(*o, **k)
    toy.only = only1
    t = time.time(); (pack if '--flat' not in sys.argv else quickpack)(SIZE); stats['uv_s'] = round(time.time() - t, 1); t = time.time(); B = bake(SIZE, SPP, SPP) if '--flat' not in sys.argv else (lambda o: (o.update(ss=2, ao=np.ones((SIZE, SIZE, 3), np.float32), light=np.ones((SIZE, SIZE, 3), np.float32), hit=np.ones((SIZE, SIZE), bool)), o)[1])(raster(SIZE, 2)); stats['bake_s'] = round(time.time() - t, 1)
    R2_ = B['id'].shape[0] ** 2
    if '--flat' not in sys.argv:                       # no contact shadow where the forearm slips into the hand: that ring would show as a dark line round the wrist
        I_, Q_ = B['id'][::2, ::2], B['pos'][::2, ::2]; d_ = (V(WR2) - V(EL2)) / np.linalg.norm(V(WR2) - V(EL2)); S_ = {p.name: i for i, p in enumerate(parts) if p.name in ('arm', 'fist', 'palm')}; assert len(S_) == 3, S_
        l_ = (Q_ - V(WR2)) @ d_; on = B['hit'] & (I_ == S_['arm']) & (l_ > -.185) & (l_ < -.125); md = {q: np.median(B[q][on], 0) for q in ('ao', 'light')}; print('wrist light from', on.sum(), 'texels of bare forearm', md)
        for i in S_.values():
            m = I_ == i; k = (ss(-.055, -.018, l_[m]) * (1 - ss(.022, .060, l_[m])))[:, None]
            for q in md: B[q][m] = np.maximum(B[q][m], B[q][m] * (1 - k) + md[q] * k)
    for i, p in enumerate(parts):
        me = p.lo.data; me.calc_loop_triangles(); ul = me.uv_layers[0].data; A_ = sum(abs((ul[t.loops[1]].uv - ul[t.loops[0]].uv).cross(ul[t.loops[2]].uv - ul[t.loops[0]].uv)) / 2 for t in me.loop_triangles) * R2_; q = (B['id'] == i).sum() / max(A_, 1)
        if q < .97: print('   uv overlap in', p.name, round(float(q), 3))
    img, mask = compose(B, shadow='#7a3f8a', edge_gain=.35); ids = B['id'][::2, ::2]; al = np.full(ids.shape, 255, np.float32)
    for i, p in enumerate(parts):
        z = ZONE.get(p.name)
        if z: m = np.zeros(B['id'].shape, bool); m |= B['id'] == i; q = m.reshape(ids.shape[0], 2, ids.shape[1], 2).any((1, 3)); q = dilate(q[..., None].astype(np.float32), q, 4)[..., 0] > .5; free = ~((B['id'] >= 0) & (B['id'] != i)).reshape(ids.shape[0], 2, ids.shape[1], 2).any((1, 3)); al[q & (free | m.reshape(ids.shape[0], 2, ids.shape[1], 2).any((1, 3)))] = {'skin': 250, 'hair': 240}[z]
    save_png(img, OUT + '/atlas.png'); from PIL import Image
    rgb = (np.clip(img[::-1], 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(np.dstack([rgb, al[::-1].astype(np.uint8)])).save(ASSETS + '/hero.webp', quality=90, method=6, alpha_quality=100, exact=True)
    stats['paint_s'] = round(time.time() - t, 1); stats['fill'] = round(float(mask.mean()), 3); stats['webp'] = os.path.getsize(ASSETS + '/hero.webp')
    arm, REST = armature(); H = finish('hero', parts, arm); H.name = 'hero_'
    # face plate: a thin patch that hugs the head; the game swaps expressions by moving its UVs
    nx, nz = 18, 13; vs, uv = [], []
    for j in range(nz + 1):
        for i in range(nx + 1): x, _, z = hk(((i / nx - .5) * FW, 0, FZ + FH * j / nz)); q, n, *_ = bv.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))); n = n if q else None; q, n = (q, n) if q else bv.find_nearest(Vector((x, -.12, z)))[:2]; vs.append(q + n * .0022); uv.append((i / nx, j / nz))
    me = bpy.data.meshes.new('face'); me.from_pydata(vs, [], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]); ul = me.uv_layers.new(name='UVMap')
    for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
    face = link(me, 'face'); smooth(face); me.materials.append(bpy.data.materials.new('face')); face.vertex_groups.new(name='head').add(list(range(len(vs))), 1, 'REPLACE'); m = face.modifiers.new('arm', 'ARMATURE'); m.object = arm; face.parent = arm
    stats['tris'] = {o.name: tris(o) for o in (H, face)}
    for o in (H, face, arm): o.data.transform(Matrix.Scale(K, 4))
    if '--blend' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=OUT + '/hero.blend')
    export(OUT + '/mesh.glb', [arm, H, face]); return REST

if __name__ == '__main__':
    if '--face' in sys.argv: face_sheet()
    elif '--clips' in sys.argv: reset(); ship(armature()[1])
    else: R_ = build(); face_sheet(); ship(R_); stats['total_s'] = round(time.time() - T0, 1); print(json.dumps(stats))
