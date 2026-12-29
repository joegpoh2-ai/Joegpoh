"""park.py - the park props and the egg.
    $PY art/blender/park.py 1 [atlas_size] [samples] [only,these]   -> art/build/park/park1.{glb,png}   trailstall upstall gate fence fence_post slotboard
    $PY art/blender/park.py 2 [atlas_size] [samples] [only,these]   -> art/build/park/park2.{glb,png}   ring pad portal recordsign egg egg_top egg_bottom + bonus nodes
    $PY art/blender/park.py skins                                   -> art/build/park/park2_eggs.png    six egg looks, one cell each (2 columns, 3 rows)
    $PY art/blender/park.py slim assets/park1.glb assets/park2.glb  16-bit UVs after art/web/pack.mjs
Blender space: Z up, fronts face -Y (+Z in the game), stands on z = 0, 1 unit = 1 game unit.
House style: chunky chamfered timber and moulded parts covered in raised square studs. A stud is real geometry (8 corners, 10 triangles) and all studs of one colour share the same few texels.
First part: the modelling kit (noise, beams, boards, lathes, cloth, tubes, blobs), then studs and wood, then the build, then the props."""
import sys, os, math, time, json, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import toy
from toy import *
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
V = np.array
STEEL, STEEL2, CREAM = '#c9d3ec', '#7f8cc0', '#fff0d2'

# ================================================================= noise (vectorised, deterministic)
def _h(i, s):
    n = (i[:, 0].astype(np.int64) * 374761393 + i[:, 1].astype(np.int64) * 668265263 + i[:, 2].astype(np.int64) * 1274126177 + int(s) * 362437) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff; return ((n ^ (n >> 15)) & 0xffff) / 65535.
def noise(P, s=0):
    P = np.asarray(P, np.float64); i = np.floor(P); f = P - i; i = i.astype(np.int64); f = f * f * (3 - 2 * f); r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                r = r + _h(i + V([dx, dy, dz]), s) * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return r
def fbm(P, s=0, o=3): P = np.asarray(P, float); return sum(noise(P * 2 ** k, s + k) / 2 ** k for k in range(o)) / sum(1 / 2 ** k for k in range(o))
def cells(P, s=0):
    """Distance to the nearest random point, and that cell's random number."""
    P = np.asarray(P, np.float64); i = np.floor(P).astype(np.int64); best = np.full(len(P), 9.); idv = np.zeros(len(P))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                j = i + V([dx, dy, dz]); q = j + np.stack([_h(j, s), _h(j, s + 1), _h(j, s + 2)], 1); d = np.linalg.norm(P - q, axis=1); m = d < best; best[m] = d[m]; idv[m] = _h(j, s + 3)[m]
    return best, idv
def mx(c, col, k): return mixc(c, col, np.clip(np.asarray(k, np.float32), 0, 1))
def soft(P, c, s=0, f=.7, a=.10, col2=None):
    """large, lazy, hand-painted colour drift: every surface gets some"""
    n = fbm(P * f, s, 2); c = c * (1 + (n - .5)[:, None] * 2 * a); return mx(c, col2, ss(.52, .75, n) * .35) if col2 else c

# ================================================================= frames and shapes
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
class Frame:
    """origin a, t along the length, x across the width, y through the thickness"""
    def __init__(s, a, b, up=(0, 0, 1)):
        s.a = V(a, float); b = V(b, float); s.L = np.linalg.norm(b - s.a); s.t = unit(b - s.a); u = V(up, float); u = u - s.t * (u @ s.t); s.y = unit(u); s.x = np.cross(s.y, s.t)
    def loc(s, P): d = P - s.a; return d @ s.t, d @ s.x, d @ s.y
def build_mesh(name, verts, faces, uvs, sm=True):
    """faces = vertex index lists, uvs = matching uv lists. Normals are made to point outward."""
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, v))) for v in verts]; l = bm.loops.layers.uv.new('UVMap')
    for f, u in zip(faces, uvs):
        if len(set(f)) < 3: continue
        try: q = bm.faces.new([vs[i] for i in f])
        except ValueError: continue
        q.smooth = sm
        for lp, p in zip(q.loops, u): lp[l].uv = (float(p[0]), float(p[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)

def beam(name, a, b, w, h, up=(0, 0, 1), ch=.045, taper=1., bow=0., n=1, end=True, side=0.):
    """Chamfered plank or post from a to b (w across, h thick). taper = size at b, bow = sag/crown, side = sideways bend. One UV strip and two caps."""
    F = Frame(a, b, up); L = F.L; ch = min(ch, w * .35, h * .35)
    ts = [0.] + ([ch] if end else []) + [L * k / n for k in range(1, n)] + ([L - ch] if end else []) + [L]; V_, rings = [], []
    for q in ts:
        k = 1 + (taper - 1) * q / L; e = ch if end and q in (0., L) else 0; W, H = w / 2 * k - e, h / 2 * k - e; c = max(ch * k - e * .6, .004)
        pr = [(-W + c, -H), (W - c, -H), (W, -H + c), (W, H - c), (W - c, H), (-W + c, H), (-W, H - c), (-W, -H + c)]; z = 4 * (q / L) * (1 - q / L)
        rings.append(len(V_)); V_ += [F.a + F.t * q + F.x * (x + side * z) + F.y * (y + bow * z) for x, y in pr]
    fc, uv = [], []; P0 = V(V_[rings[1]:rings[1] + 8]); d = [0] + list(np.cumsum([np.linalg.norm(P0[(i + 1) % 8] - P0[i]) for i in range(8)]))
    for r in range(len(ts) - 1):
        for i in range(8): j = (i + 1) % 8; A, B = rings[r], rings[r + 1]; fc.append([A + i, A + j, B + j, B + i]); uv.append([(d[i], ts[r]), (d[i + 1], ts[r]), (d[i + 1], ts[r + 1]), (d[i], ts[r + 1])])
    for r, o in ((rings[0], -h - .1), (rings[-1], L + .1)): fc.append([r + i for i in range(8)]); uv.append([((V_[r + i] - F.a) @ F.x, o + (V_[r + i] - F.a) @ F.y) for i in range(8)])
    return build_mesh(name, V_, fc, uv), F

def board(name, outline, y0, y1, ch=.05, M=None, back=.5):
    """Flat cut-out: outline = [(x, z)...] seen from the front (-Y), front face at y0, back at y1, front edge chamfered."""
    O = V(outline, float); n = len(O); area = .5 * sum(O[i][0] * O[(i + 1) % n][1] - O[(i + 1) % n][0] * O[i][1] for i in range(n)); O = O if area > 0 else O[::-1]
    e = np.roll(O, -1, 0) - O; e /= np.linalg.norm(e, axis=1)[:, None]; nr = np.stack([e[:, 1], -e[:, 0]], 1); m = nr + np.roll(nr, 1, 0); m /= np.maximum((m * nr).sum(1), .35)[:, None]; I = O - m * ch
    vs = [(x, y0, z) for x, z in I] + [(x, y0 + ch, z) for x, z in O] + [(x, y1, z) for x, z in O]; s = np.r_[0, np.cumsum(np.linalg.norm(np.roll(O, -1, 0) - O, axis=1))]; top = O[:, 1].max() + .1
    fc = [list(range(n)), list(range(2 * n, 3 * n))]; x0, z0 = O.min(0); uv = [[tuple(p) for p in I], [(x0 + (p[0] - x0) * back, top + 1 + (p[1] - z0) * back) for p in O]]; T = y1 - y0
    for i in range(n):
        j = (i + 1) % n; fc += [[i, j, n + j, n + i], [n + i, n + j, 2 * n + j, 2 * n + i]]; uv += [[(s[i], top + ch * 1.4), (s[i + 1], top + ch * 1.4), (s[i + 1], top + ch * .4), (s[i], top + ch * .4)], [(s[i], top + ch * .4), (s[i + 1], top + ch * .4), (s[i + 1], top - T), (s[i], top - T)]]
    # the edge strip and the back get their own places so nothing overlaps
    k = top - T; uv = [uv[0], [(p[0], p[1] + 9) for p in uv[1]]] + [[(p[0], p[1] - k + top + 20) for p in q] for q in uv[2:]]
    o = build_mesh(name, vs, fc, uv)
    if M is not None: o.data.transform(M)
    return o

def lathe(name, prof, seg=20, M=None, phase=0., wob=None):
    """Revolve [(radius, height)...] about Z. radius 0 closes the end. Sleeves unwrap as strips, discs as discs. wob(ang, i) -> radius factor."""
    vs, idx = [], []
    for i, (r, h) in enumerate(prof):
        if r < 1e-5: idx.append([len(vs)] * seg); vs.append((0, 0, h))
        else:
            idx.append(list(range(len(vs), len(vs) + seg)))
            for j in range(seg): a = 2 * math.pi * (j + phase) / seg; k = r * (wob(a, i) if wob else 1); vs.append((math.cos(a) * k, math.sin(a) * k, h))
    fc, uv = [], []; off = 0.; R = max(p[0] for p in prof); i = 0; N = len(prof) - 1; kind = [abs(prof[k + 1][0] - prof[k][0]) > 1.3 * abs(prof[k + 1][1] - prof[k][1]) or min(prof[k][0], prof[k + 1][0]) < 1e-5 for k in range(N)]
    while i < N:
        j = i
        while j < N and kind[j] == kind[i] and (not kind[i] or j == i or (prof[j + 1][0] - prof[j][0]) * (prof[i + 1][0] - prof[i][0]) >= 0): j += 1
        if kind[i]:
            for k in range(i, j):
                for q in range(seg):
                    p = (q + 1) % seg; f = [idx[k][q], idx[k][p], idx[k + 1][p], idx[k + 1][q]]; co = []
                    for g_, kk, qq in zip(f, (k, k, k + 1, k + 1), (q, p, p, q)): a = 2 * math.pi * (qq + phase) / seg; co.append((off + R + math.cos(a) * prof[kk][0], math.sin(a) * prof[kk][0]))
                    if f[0] == f[1]: f, co = f[1:], co[1:]
                    elif f[2] == f[3]: f, co = f[:3], co[:3]
                    fc.append(f); uv.append(co)
            off += 2 * R + .2
        else:
            s = [0.]
            for k in range(i, j): s.append(s[-1] + math.hypot(prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]))
            rm = max(p[0] for p in prof[i:j + 1]); W = 2 * math.pi * rm
            for k in range(i, j):
                for q in range(seg): p = (q + 1) % seg; fc.append([idx[k][q], idx[k][p], idx[k + 1][p], idx[k + 1][q]]); uv.append([(off + W * q / seg, s[k - i]), (off + W * (q + 1) / seg, s[k - i]), (off + W * (q + 1) / seg, s[k + 1 - i]), (off + W * q / seg, s[k + 1 - i])])
            off += W + .2
        i = j
    o = build_mesh(name, vs, fc, uv)
    if M is not None: o.data.transform(M)
    return o

def sheet(name, fn, nu, nv, thick=.08, under=.5):
    """Cloth or tin: fn(u, v) -> point, 0..1. Closed: top skin, rim and a cheaper underside. Rows may end in teeth because fn sets every point."""
    P = V([[fn(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], float); du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2)[..., None] + 1e-9; N = -N if (N @ V([0, -.6, 1.])).mean() < 0 else N   # the good side faces up or forward
    Q = P - N * thick; w = nu + 1; vs = list(P.reshape(-1, 3)) + list(Q.reshape(-1, 3)); o = w * (nv + 1); fc, uv = [], []
    U = np.concatenate([np.zeros((nv + 1, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1); Vv = np.concatenate([np.zeros((1, w)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)], 0)
    U = np.tile(U.mean(0), (nv + 1, 1)); mu, mv = U.max(), Vv.max(); I = lambda i, j: j * w + i
    for j in range(nv):
        for i in range(nu):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; fc.append([I(*c) for c in q]); uv.append([(U[b, a], Vv[b, a]) for a, b in q]); fc.append([o + I(*c) for c in q]); uv.append([(mu + .3 + U[b, a] * under, Vv[b, a] * under) for a, b in q])
    rim = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]; s = 0.
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]; d = np.linalg.norm(P[b[1], b[0]] - P[a[1], a[0]]); fc.append([I(*a), I(*b), o + I(*b), o + I(*a)]); uv.append([(s, mv + .3), (s + d, mv + .3), (s + d, mv + .3 + thick), (s, mv + .3 + thick)]); s += d
    return build_mesh(name, vs, fc, uv)

class Path:
    """Smooth curve with a nearest-point lookup, so ropes and stripes can be painted along it."""
    def __init__(s, pts, m=4, closed=False):
        K = V(pts, float); s.closed = closed; Q = catmull(np.vstack([K[-2:], K, K[:2]]), m)[2 * m:-2 * m] if closed else catmull(K, m); s.P = Q[:-1] if closed and np.linalg.norm(Q[0] - Q[-1]) < 1e-6 else Q
        s.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))]
    def at(s, P): d = ((P[:, None] - s.P[None]) ** 2).sum(2); i = d.argmin(1); T = np.gradient(s.P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; return s.s[i] + ((P - s.P[i]) * T[i]).sum(1), P - s.P[i]
def tube(name, pts, r, seg=6, m=4, closed=False, cap=True, flat=1.):
    """Rope, wire, pipe or handle. r = number or list along the points."""
    Q = Path(pts, m, closed); P = Q.P; n = len(P); R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r) if isinstance(r, (list, tuple)) else np.full(n, r)
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = unit(np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .8 else (1, 0, 0))); vs = []; 
    for i in range(n):
        u = unit(u - T[i] * (u @ T[i])); w = np.cross(T[i], u); vs += [P[i] + R[i] * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * w * flat) for k in range(seg)]
    fc, uv = [], []; C = 2 * math.pi * R.max(); S = Q.s
    for i in range(n if closed else n - 1):
        j = (i + 1) % n; s0, s1 = S[i], S[i + 1] if i + 1 < n else S[-1] + np.linalg.norm(P[0] - P[-1])
        for k in range(seg): l = (k + 1) % seg; fc.append([i * seg + k, i * seg + l, j * seg + l, j * seg + k]); uv.append([(C * k / seg, s0), (C * (k + 1) / seg, s0), (C * (k + 1) / seg, s1), (C * k / seg, s1)])
    if cap and not closed:
        for i, o, d in ((0, -C / 2, -1), (n - 1, S[-1] + C / 2, 1)):
            c = len(vs); vs.append(P[i] + T[i] * d * R[i] * .6)
            for k in range(seg): l = (k + 1) % seg; fc.append([i * seg + k, i * seg + l, c]); uv.append([(C * k / seg, S[i]), (C * (k + 1) / seg, S[i]), (C * (k + .5) / seg, S[i] + d * R[i])])
    o = build_mesh(name, vs, fc, uv); o['len'] = float(S[-1]); return o, Q

def blob(name, fn, nu, nv, poles=(True, True)):
    """Closed skin from fn(angle, v) -> point, v 0..1; ends collapse to a point when poles is set, else stay as flat caps."""
    vs, row = [], []
    for j in range(nv + 1):
        if (j == 0 and poles[0]) or (j == nv and poles[1]): row.append([len(vs)] * nu); vs.append(np.mean([fn(2 * math.pi * i / nu, j / nv) for i in range(nu)], 0))
        else: row.append(list(range(len(vs), len(vs) + nu))); vs += [V(fn(2 * math.pi * i / nu, j / nv), float) for i in range(nu)]
    vs = V(vs, float); C = max(np.linalg.norm(np.roll(vs[r], -1, 0) - vs[r], axis=1).sum() for r in row); s = np.r_[0, np.cumsum([np.linalg.norm(vs[row[j + 1]] - vs[row[j]], axis=1).mean() for j in range(nv)])]; fc, uv = [], []
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % nu; f = [row[j][i], row[j][k], row[j + 1][k], row[j + 1][i]]; q = [(C * i / nu, s[j]), (C * (i + 1) / nu, s[j]), (C * (i + 1) / nu, s[j + 1]), (C * i / nu, s[j + 1])]
            if f[0] == f[1]: f, q = f[1:], [(C * (i + .5) / nu, s[j])] + q[2:]
            elif f[2] == f[3]: f, q = f[:3], q[:2] + [(C * (i + .5) / nu, s[j + 1])]
            fc.append(f); uv.append(q)
    for e, j in ((0, 0), (1, nv)):
        if not poles[e]: c = vs[row[j]].mean(0); u = unit(vs[row[j][0]] - c); w = unit(np.cross(unit(np.cross(u, vs[row[j][nu // 4]] - c)), u)); fc.append(row[j]); uv.append([(C + .8 + C / 3 + (vs[i] - c) @ u, e * C * .7 + (vs[i] - c) @ w) for i in row[j]])
    return build_mesh(name, vs, fc, uv)

def egg(name, c, r, seg=14, rings=9, rot=None, fat=.15):
    """A real egg: fat at the bottom. r = half height."""
    o = ball(name, (0, 0, 0), (r * .77, r * .77, r), 2, seg=seg, rings=rings); me = o.data
    for v in me.vertices: k = 1 - fat * v.co.z / r - .03; v.co.x *= k; v.co.y *= k
    me.transform(Matrix.Translation(c) @ (rot.to_matrix().to_4x4() if isinstance(rot, Euler) else rot.to_4x4() if rot else Matrix())); return o
def blades(name, items, seg=3, m=2):
    """Straw, grass, reeds: items = [(root, tip, radius, bend vector)...] merged in one mesh."""
    vs, fc, uv = [], [], []; off = 0
    for a, b, r, bend in items:
        a, b, bend = V(a, float), V(b, float), V(bend, float); t = unit(b - a); u = unit(np.cross(t, (0, 0, 1) if abs(t[2]) < .85 else (1, 0, 0))); w = np.cross(t, u); o = len(vs); L = np.linalg.norm(b - a); C = 2 * math.pi * r
        for i in range(m): q = i / m; k = r * (1 - .35 * q); c = a + (b - a) * q + bend * 4 * q * (1 - q) * .5; vs += [c + k * (math.cos(2 * math.pi * j / seg) * u + math.sin(2 * math.pi * j / seg) * w) for j in range(seg)]
        vs.append(b)
        for i in range(m - 1):
            for j in range(seg): l = (j + 1) % seg; fc.append([o + i * seg + j, o + i * seg + l, o + (i + 1) * seg + l, o + (i + 1) * seg + j]); uv.append([(off + C * j / seg, L * i / m), (off + C * (j + 1) / seg, L * i / m), (off + C * (j + 1) / seg, L * (i + 1) / m), (off + C * j / seg, L * (i + 1) / m)])
        for j in range(seg): l = (j + 1) % seg; i = m - 1; fc.append([o + i * seg + j, o + i * seg + l, len(vs) - 1]); uv.append([(off + C * j / seg, L * i / m), (off + C * (j + 1) / seg, L * i / m), (off + C * (j + .5) / seg, L)])
        off += C + .05
    return build_mesh(name, vs, fc, uv)
def rounded(w, h, r, n=3, cx=0, cz=0, wonk=0, seed=1):
    """Rounded rectangle outline, optionally hand-cut."""
    g_ = np.random.default_rng(seed); o = []
    for sx, sz, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        j = g_.uniform(-wonk, wonk, 2) if wonk else (0, 0)
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); o.append((cx + sx * (w / 2 - r) + math.cos(a) * r + j[0], cz + sz * (h / 2 - r) + math.sin(a) * r + j[1]))
    return o
def crack(x0, x1, n, z, amp, seed=3, jag=.35):
    """The one motif: an uneven eggshell zigzag from x0 to x1."""
    g_ = np.random.default_rng(seed); xs = np.linspace(x0, x1, 2 * n + 1); xs[1:-1] += g_.uniform(-1, 1, 2 * n - 1) * (x1 - x0) / (2 * n) * jag; return [(float(x), float(z + (amp if i % 2 else -amp) * g_.uniform(.6, 1.25))) for i, x in enumerate(xs)]
def zig(x, pts): P = V(pts); return np.interp(x, P[:, 0], P[:, 1])

# ================================================================= paint basics
def metal(col=STEEL, dark=STEEL2, seed=0, rust=.0, brush=(1, 1, 1), scr=.5):
    def f(P, N):
        c = soft(P, fill(P, col), seed, 1.6, .08, '#ffffff'); c = mx(c, dark, (1 - ss(-.75, .55, N[:, 2])) * .55); c = mx(c, '#ffffff', ss(.55, .72, fbm(P * V(brush) * 7, seed + 3, 2)) * .35 * scr); c = mx(c, dark, ss(.60, .70, fbm(P * 3.1, seed + 7, 3)) * .35)
        return mx(c, '#b8683a', ss(.60, .66, fbm(P * 2.3, seed + 11, 3)) * rust) if rust else c
    return f
def enamel(col, seed=0, dark=None, chip=0., a=.07, under=.5):
    """Thick glossy paint: lighter on top, richer below, a few chips down to steel."""
    d = hexc(col) ** 1.5 if dark is None else hexc(dark)
    def f(P, N):
        c = soft(P, fill(P, col), seed, .9, a); c = mx(c, d.astype(np.float32), (1 - ss(-.9, .4, N[:, 2])) * under); c = mx(c, '#ffffff', ss(.55, 1, N[:, 2]) * .14)
        if chip: n = fbm(P * 3.2, seed + 3, 3); c = mx(c, '#5d5a86', ss(.69 - chip * .1, .70 - chip * .1, n)); c = mx(c, '#ffffff', np.exp(-((n - .685 + chip * .1) / .006) ** 2) * .5)
        return c
    return f
def rope(Q, col, dark, r=.05, pitch=9.):
    def f(P, N): s, d = Q.at(P); a = np.arctan2(d[:, 2], d[:, 0] + d[:, 1]) / (2 * np.pi); return mx(fill(P, col), dark, ss(.35, .5, np.abs((s * pitch + a) % 1 - .5)) * .75)
    return f
# ================================================================= parts, clones, build
ASSET, NODE = None, None; META = {}; SPECS = {}
def T_(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R_(ax, deg): return Matrix.Rotation(math.radians(deg), 4, ax)
def S_(k): return Matrix.Diagonal((k, k, k, 1))
FLIP = Matrix.Scale(-1, 4, (1, 0, 0))
def P_(o, paint, flat=True, clones=(), mirror=False, texel=1., ao=1., lit=1., fold=None, hi=None, uv='keep', hisub=1, nocull=False):
    """One painted piece of the current asset. clones = extra copies (matrices) that share the same texels. flat = planed faces with crisp bevels."""
    if hi is None and flat: hi = link(o.data.copy(), o.name + '_hi')
    p = Part(o, 'root', paint, hi=hi, fold=fold, mirror=False, texel=texel, ao=ao, lit=lit, uv=uv, hisub=hisub)
    cl = list(clones); cl = cl + [FLIP] + [FLIP @ m for m in cl] if mirror else cl; p.clones = cl; p.asset, p.node, p.flat, p.nocull = ASSET, NODE, flat, nocull; return p
def asset(name): global ASSET, NODE; ASSET = NODE = name; SPECS[name] = {}
def node(name, pivot): global NODE; NODE = name; SPECS[name] = {'pivot': pivot, 'parent': ASSET}
def main_node(): global NODE; NODE = ASSET
def xf(me, M):
    me.transform(M)
    if M.determinant() < 0: me.flip_normals()
def wn(o):
    o.data.set_sharp_from_angle(angle=math.radians(52))
    m = o.modifiers.new('w', 'WEIGHTED_NORMAL'); m.mode = 'FACE_AREA'; m.weight = 60; m.keep_sharp = True; apply_mods(o)
def cull2(parts, dist=.6, rays=22, ground=True, eps=.03):
    """Remove faces nobody can see: buried in other pieces, or lying on the ground."""
    from mathutils.bvhtree import BVHTree
    k = np.arange(rays) + .5; ph = np.arccos(1 - k / rays); th = math.pi * (1 + 5 ** .5) * k; H = [Vector(h) for h in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)]; vs, fs, n0, n1 = [], [], 0, 0
    for p in parts:
        for M in [Matrix()] + p.clones: o = len(vs); vs += [M @ v.co for v in p.lo.data.vertices]; fs += [[i + o for i in f.vertices] for f in p.lo.data.polygons]
    if ground: o = len(vs); vs += [Vector(v) for v in ((-90, -90, -.02), (90, -90, -.02), (90, 90, -.02), (-90, 90, -.02))]; fs.append([o, o + 1, o + 2, o + 3])
    bv = BVHTree.FromPolygons(vs, fs)
    for p in parts:
        me = p.lo.data; dead = []; n0 += len(me.polygons)
        if p.nocull: continue
        for f in me.polygons:
            N = f.normal
            if ground and N.z < -.8 and max(me.vertices[i].co.z for i in f.vertices) < .06: dead.append(f.index); continue
            q = N.to_track_quat('Z', 'Y'); D = [q @ h for h in H]; pts = [f.center] + [f.center.lerp(me.vertices[i].co, .88) for i in f.vertices]
            if len(pts) > 7: pts = pts[:1] + pts[1::max(1, len(pts) // 8)]
            if all(bv.ray_cast(c + N * eps, d, dist)[0] is not None for c in pts for d in D): dead.append(f.index)
        if dead:
            n1 += len(dead); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context='FACES'); bm.to_mesh(me); bm.free()
    return n1, n0

def overlap_check(ps, R):
    """Names every piece whose texels were partly overwritten by another (or by itself): its paint would be wrong."""
    n = R['id'].shape[0]; cnt = np.bincount(R['id'][R['id'] >= 0], minlength=len(ps)); bad = []
    for i, p in enumerate(ps):
        me = p.lo.data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * n; me.calc_loop_triangles(); T = np.array([t.loops[:] for t in me.loop_triangles]); a, b, c = uv[T[:, 0]], uv[T[:, 1]], uv[T[:, 2]]; d1, d2 = b - a, c - a; A = 0.5 * np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum()
        if cnt[i] < A * .93 and A > 60: bad.append((p.asset, p.name, round(float(cnt[i] / A), 2), int(A)))
    print('overlaps', bad, flush=True)

# ================================================================= our timber and our studs
WD, WDD, WDX, WDL, WDT, PANEL = '#e8974a', '#d0702c', '#a04a20', '#ffcb58', '#f2a640', '#ffe9b4'      # post, beam and top slab, foot, honey plank, rail, blank panel
SLATE, SLATED, GOLD, GOLDD, NAVY = '#5566a8', '#38437c', '#ffc31a', '#e07c08', '#1d2a78'
BLUE, RED, WHITE, PINK, LIME, VIOLET, CYAN, GREEN = '#12a8ff', '#ff3340', '#ffffff', '#ff43a6', '#a4f01c', '#8b47ff', '#25d8ff', '#33d63c'
def tint(c, k):
    """k > 0 lighter and warmer, k < 0 deeper and richer (never grey)"""
    c = hexc(c) if isinstance(c, str) else c
    return np.clip(c + (V([1., .97, .86], np.float32) - c) * k if k > 0 else c ** (1 - k * 1.1) * (1 + k * .25), 0, 1).astype(np.float32)
def blob_noise(P, s, f): return fbm(np.asarray(P) * f, s, 2)
def timber(F, col, w, h, seed=0, ch=.07, grain=1.):
    """Moulded wood: a clean bright colour, long lazy light and dark streaks, two or three carved grain lines, pale worn edges, ringed ends."""
    r = np.random.default_rng(seed + 7); off = r.uniform(0, 40); lines = [(r.uniform(-.36, .36) * w, r.uniform(.05, .11) * w, r.uniform(0, 6), r.uniform(.7, 1.3)) for _ in range(3 if w > .7 else 2)]
    dk, lt, dp = tint(col, -.42), tint(col, .30), tint(col, -.95)
    def f(P, N):
        t, x, y = F.loc(P); c = fill(P, col) if isinstance(col, str) else np.tile(col, (len(P), 1)); g1 = fbm(np.stack([t * .32 + off, x * 2.6 / max(w, .5) + off, y * 2.2], 1), seed, 2); g2 = fbm(np.stack([t * .5 + off, x * 5 / max(w, .5), y * 4 + off], 1), seed + 3, 2)
        c = mx(c, lt, ss(.50, .70, g1) * .55 * grain); c = mx(c, dk, ss(.54, .72, g2) * .40 * grain)
        for x0, a, ph, f_ in lines:
            d = x - x0 - a * np.sin(t * 1.15 * f_ + ph); on = ss(.32, .48, noise(np.stack([t * .8 + ph * 3, x * 0 + x0 * 9, t * 0], 1), seed + 5)); wd = .016 + .012 * on; c = mx(c, dp, (1 - ss(wd * .5, wd * 1.5, np.abs(d))) * .55 * on * grain); c = mx(c, lt, (1 - ss(wd * .5, wd * 1.4, np.abs(d + wd * 2))) * .55 * on * grain)
        e = np.minimum(np.abs(np.abs(x) - w / 2), np.abs(np.abs(y) - h / 2)); q = (np.abs(N @ F.x) > .25) & (np.abs(N @ F.y) > .25) if ch else np.zeros(len(P), bool)
        c = mx(c, lt, q * .85); en = np.abs(N @ F.t); d = np.hypot(x + .05 * w, y - .04 * h) / max(w, h); c = mx(c, tint(col, .38), ss(.6, .85, en) * .8); return mx(c, dk, ss(.6, .85, en) * (np.sin(d * 34 + np.sin(np.arctan2(y, x) * 3) * .5) > .25) * .55)
    return f

STUDS = {}                                         # (colour, size) -> list of matrices, flushed once per node
STUD = dict(sz=.33, ht=.085, inset=.066)
def stud_on(col, mats, sz=None, key=''):
    if mats: STUDS.setdefault((col, sz or STUD['sz'], key), []).extend(mats)
def frame_mat(o, along, n):
    n = unit(n); a = unit(V(along, float) - n * (V(along, float) @ n)); b = np.cross(n, a); return Matrix(((a[0], b[0], n[0], o[0]), (a[1], b[1], n[1], o[1]), (a[2], b[2], n[2], o[2]), (0, 0, 0, 1)))
def face_mats(F, w, h, face, pitch=.56, cols=None, t0=.35, t1=None, off=0.):
    """rows and columns of stud places on one long face of a beam: face = '+x' '-x' '+y' '-y' in the beam's own frame"""
    s = 1 if face[0] == '+' else -1; n, a, W, D = (F.y * s, F.x, w, h / 2) if face[1] == 'y' else (F.x * s, F.y, h, w / 2); t1 = F.L - t0 if t1 is None else t1; cols = cols or max(1, int(round(W / pitch))); rows = max(1, int(round((t1 - t0) / pitch)) + 1)
    if cols * STUD['sz'] > W * .92: cols = max(1, cols - 1)
    out = []
    for i in range(rows):
        for j in range(cols): t = (t0 + t1) / 2 if rows == 1 else t0 + (t1 - t0) * i / (rows - 1); out.append(frame_mat(F.a + F.t * t + a * ((j - (cols - 1) / 2) * (W / cols) + off) + n * D, F.t, n))
    return out
def stud_mesh(sz, ht, inset):
    s, q = sz / 2, sz / 2 - inset; v = [(-s, -s, -.012), (s, -s, -.012), (s, s, -.012), (-s, s, -.012), (-q, -q, ht), (q, -q, ht), (q, q, ht), (-q, q, ht)]
    f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; k = .30; nb = [unit((a * .72, b * .72, .62)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; nt = [unit((a * k, b * k, 1)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return v, f, V(nb + nt), [(p[0], p[1]) for p in v]
def multi(name, verts, faces, normals, uvs, mats):
    """many placed copies of one little mesh in a single object, with explicit soft normals"""
    vs, fs, ns = [], [], []; Vv = V(verts, float); n = len(Vv)
    for k, M in enumerate(mats): A = np.array(M); vs.append(Vv @ A[:3, :3].T + A[:3, 3]); R = np.array(M.to_3x3().inverted().transposed()); q = normals @ R.T; ns.append(q / np.linalg.norm(q, axis=1)[:, None]); fs += [tuple(i + k * n for i in f) for f in faces]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in np.vstack(vs)], [], fs); l = me.uv_layers.new(name='UVMap'); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv); U = V(uvs, np.float32)[lv % n]; l.data.foreach_set('uv', U.ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices([tuple(p) for p in np.vstack(ns)]); me.update(); return link(me, name)
def flush_studs(texel=1.5):
    """turns the collected stud places of the current node into one part per colour"""
    for (col, sz, key), mats in STUDS.items():
        k = sz / STUD['sz']; k2 = max(.8, min(1.25, k)); v, f, n, uv = stud_mesh(sz, STUD['ht'] * k2, STUD['inset'] * k2); o = multi('stud', v, f, n, uv, [mats[0]]); IM = np.array(mats[0].inverted()); q = sz / 2 - STUD['inset'] * k2
        def paint(P, N, col=col, IM=IM, q=q, sz=sz):
            Q = (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]; r = np.maximum(np.abs(Q[:, 0]), np.abs(Q[:, 1])); c = np.tile(tint(col, .07), (len(P), 1)); c = mx(c, tint(col, .45), np.exp(-((r - q) / (sz * .06)) ** 2) * .8); return mx(c, tint(col, -.55), ss(q * 1.12, sz / 2, r) * .85)
        p = P_(o, paint, flat=False, texel=texel, ao=.0, lit=.0, nocull=True, hisub=0); p.studs = (v, f, n, uv, mats)
    STUDS.clear()

def wd(name, a, b, w, h, up=(0, 0, 1), col=WD, studs=(), seed=0, ch=.085, clones=(), pitch=.56, cols=None, t0=.35, sz=None, sc=None, texel=1., bow=0., n=1, taper=1., ao=1., lit=1., grain=1., paint=None, end=True, side=0.):
    """One timber: chamfered beam + its paint + its studs. studs = faces that carry them. clones repeat both."""
    o, F = beam(name, a, b, w, h, up, ch, taper, bow, n, end, side); P_(o, paint or timber(F, col, w, h, seed, ch, grain), clones=clones, texel=texel, ao=ao, lit=lit)
    M0 = [m for fc in studs for m in face_mats(F, w, h, fc, pitch, cols, t0)]
    stud_on(sc or col, [m for C in [Matrix()] + list(clones) for m in ([C @ q for q in M0])], sz); return F
def mirrored(L): return list(L) + [FLIP @ m for m in L]
def fixrot(mats):
    """studs are symmetric, so a mirrored place is turned into a proper rotation"""
    out = []
    for m in mats: out.append(m if m.determinant() > 0 else m @ Matrix.Diagonal((-1, 1, 1, 1)))
    return out
def gloss(col, seed=0, top=.22, low=.45, a=.04):
    """Moulded plastic or enamel: pure colour, lighter towards the sky, deeper and richer below."""
    d, l = tint(col, -.6), tint(col, .45)
    def f(P, N): c = soft(P, np.tile(hexc(col) if isinstance(col, str) else col, (len(P), 1)), seed, .8, a); c = mx(c, d, (1 - ss(-.95, .25, N[:, 2])) * low); return mx(c, l, ss(.35, 1, N[:, 2]) * top * 1.6)
    return f
def gold(seed=0):
    def f(P, N): c = fill(P, GOLD); c = mx(c, GOLDD, (1 - ss(-.8, .35, N[:, 2])) * .75); c = mx(c, '#fff3a0', ss(.45, .95, N[:, 2]) * .75); return mx(c, '#ffe05a', ss(.5, .7, fbm(P * 1.7, seed, 2)) * .35)
    return f
def local(M): IM = np.array(M.inverted()); return lambda P: (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]
def strip(name, pts, wid, th, across=(1, 0, 0), seg=8, n=3.2, m=3, caps=True):
    """Thick ribbon along a path: always flat towards `across`. wid = width at each point. Used for flowing paint and rainbow bands."""
    C = catmull(V([list(p) + [w, th if np.isscalar(th) else 0] for p, w in zip(pts, wid)], float), m) if m > 1 else V([list(p) + [w, th] for p, w in zip(pts, wid)], float); P = C[:, :3]; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; A = V(across, float); vs = []; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; N_ = len(P)
    for i in range(N_): x = unit(A - T[i] * (A @ T[i])); y = np.cross(T[i], x); r = superellipse(max(C[i, 3], .02) / 2, max(C[i, 4], .02) / 2, n, seg); vs += [P[i] + x * p[0] + y * p[1] for p in r]
    W = 2 * (C[:, 3].max() + C[:, 4].max()); fc, uv = [], []
    for i in range(N_ - 1):
        for k in range(seg): l = (k + 1) % seg; fc.append([i * seg + k, i * seg + l, (i + 1) * seg + l, (i + 1) * seg + k]); uv.append([(W * k / seg, s[i]), (W * (k + 1) / seg, s[i]), (W * (k + 1) / seg, s[i + 1]), (W * k / seg, s[i + 1])])
    if caps:
        for i, d in ((0, -1), (N_ - 1, 1)):
            c = len(vs); vs.append(P[i] + T[i] * d * C[i, 4] * .35)
            for k in range(seg): l = (k + 1) % seg; fc.append([i * seg + k, i * seg + l, c]); uv.append([(W * k / seg, s[i]), (W * (k + 1) / seg, s[i]), (W * (k + .5) / seg, s[i] + d * W * .12)])
    return build_mesh(name, vs, fc, uv)
def hexa(name, C, ch=.1):
    """Chamfered block from its 8 corners (bottom ring of 4, top ring of 4)."""
    bm = bmesh.new(); v = [bm.verts.new(tuple(map(float, c))) for c in C]
    for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=ch, segments=1, affect='EDGES', profile=.5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); smooth(o); return o
def gem(name, c, r, h, sides=6, lean=(0, 0), top=.45, seed=0):
    """Crystal: a leaning prism with a cut point"""
    g_ = np.random.default_rng(seed); k = [(1 + g_.uniform(-.14, .14)) for _ in range(sides)]; vs, fc = [], []; c = V(c, float); ax = V([lean[0], lean[1], 1.])
    for z, q in ((0., .78), (h * (1 - top), 1.), (h, 0)):
        if q: vs += [c + ax * z + V([math.cos(2 * math.pi * i / sides + .3) * r * q * k[i], math.sin(2 * math.pi * i / sides + .3) * r * q * k[i], 0]) for i in range(sides)]
        else: vs.append(c + ax * z)
    C = 2 * math.pi * r; uv = []
    for i in range(sides): j = (i + 1) % sides; fc.append([i, j, sides + j, sides + i]); uv.append([(C * i / sides, 0), (C * (i + 1) / sides, 0), (C * (i + 1) / sides, h * (1 - top)), (C * i / sides, h * (1 - top))])
    for i in range(sides): j = (i + 1) % sides; fc.append([sides + i, sides + j, 2 * sides]); uv.append([(C * i / sides, h * (1 - top)), (C * (i + 1) / sides, h * (1 - top)), (C * (i + .5) / sides, h)])
    o = build_mesh(name, vs, fc, uv, False); return o
def gemp(col, hi='#ffffff', c0=0., h=1.):
    def f(P, N): c = np.tile(tint(col, -.25), (len(P), 1)); c = mx(c, col, ss(c0, c0 + h * .6, P[:, 2])); k = N @ unit(V([-.5, -.6, .55])); c = mx(c, tint(col, .55), ss(.1, .8, k)); c = mx(c, tint(col, -.6), ss(.1, .8, -k) * .7); return mx(c, hi, ss(c0 + h * .55, c0 + h * 1.05, P[:, 2]) * .45)
    return f

# ================================================================= build
def copies(p, src, which):
    """all placed copies of one part, as few objects as possible"""
    if getattr(p, 'studs', None):
        v, f, n, uv, mats = p.studs; me = p.lo.data; uv = [None] * len(v)
        for l in me.loops: uv[l.vertex_index] = tuple(me.uv_layers[0].data[l.index].uv)
        return [multi('s', v, f, n, uv, fixrot(mats))]
    out = []
    for M in [Matrix()] + p.clones: me = src.data.copy(); xf(me, M); out.append(link(me, which))
    return out
def build(setname, builders, size, spp, want=None, shadow='#c8562c', gain=.55, dist=.7, eps=.03, after=None):
    """model -> cull -> pack -> one grouped bake -> paint -> one GLB with named nodes."""
    out = os.path.join(ROOT, 'art', 'build', 'park'); os.makedirs(out, exist_ok=True); t0 = time.time(); reset(); st = {}; SPECS.clear()
    for f in builders:
        n = f.__name__
        if want and n not in want: continue
        asset(n); f(); flush_studs(); st[n] = 0
    names = list(st); print('model', round(time.time() - t0, 1), 'parts', len(PARTS), flush=True)
    for p in PARTS: p.studs = getattr(p, 'studs', None); p.mat = getattr(p, 'mat', 'atlas')
    for n in names: print(n, 'cull', cull2([p for p in PARTS if p.asset == n and not p.studs], ground=n not in NOGROUND, dist=dist, eps=eps), flush=True)
    PARTS[:] = [p for p in PARTS if len(p.lo.data.polygons)]
    for p in PARTS:
        if p.flat: wn(p.lo); wn(p.hi)
    pack(size, 2.4 if size >= 1024 else 1.4)
    rects = after.place(size) if after else {}
    print('packed', round(time.time() - t0, 1), flush=True); fine = list(PARTS); R = raster(size, 2); fill_ = float((R['id'] >= 0).mean()); overlap_check(fine, R)
    white = bpy.data.materials.new('occ'); groups = []; gap = 60
    for k, n in enumerate(names):
        ps = [p for p in fine if p.asset == n]; off = Matrix.Translation((0, k * gap, 0))
        for p in ps:
            for o in copies(p, p.hi, 'occ'): o.data.transform(off); o.data.materials.clear(); o.data.materials.append(white)
        if n not in NOGROUND: bpy.ops.mesh.primitive_plane_add(size=gap * .9, location=(0, k * gap, -.01)); bpy.context.object.data.materials.append(white)
        for fl in (True, False):
            q = [p for p in ps if bool(p.flat) == fl and not p.studs]
            if not q: continue
            a, b = [], []
            for p in q:
                for src, dst in ((p.lo, a), (p.hi, b)): me = src.data.copy(); me.transform(off); dst.append(link(me, 'g'))
            groups.append(types.SimpleNamespace(lo=join('glo', a), hi=join('ghi', b), mirror=False, name='g', hiM=None))
        for p in ps: p.lo.hide_render = p.hi.hide_render = True; p.hi.hide_set(True); p.lo.hide_set(True)
    PARTS[:] = groups; old = toy.raster; toy.raster = lambda *a: {}; B = bake(size, spp, spp, ao_dist=1.2, extrude=.05); toy.raster = old; PARTS[:] = fine; B.update(R); B['ss'] = 2; print('baked', round(time.time() - t0, 1), flush=True)
    sm = np.zeros((size, size), bool)                    # studs are not baked: they get full light
    for i, p in enumerate(fine):
        if p.studs: sm |= (down(np.ones(R['id'].shape + (1,), np.float32), R['id'] == i, 2)[1])
    ref = np.median(B['light'][B['hit']]) if B['hit'].any() else 1; B['ao'][sm] = 1; B['light'][sm] = ref; B['hit'] = B['hit'] | sm
    B['ao'] = np.clip(B['ao'] / .78, 0, 1)
    img, mask = compose(B, shadow=shadow, ao_gain=gain, light_gain=.24, edge_gain=.35)
    if after: img = after.paint(img, size)
    save_png(img, '%s/%s.png' % (out, setname)); save_png(np.repeat(B['ao'][..., :1], 3, 2), '%s/%s_ao.png' % (out, setname))
    mats = {}; obs = []
    def mat(k):
        if k not in mats: mats[k] = bpy.data.materials.get(k) or bpy.data.materials.new(k)
        return mats[k]
    for n in names:
        base = None
        for nd in [n] + [k for k, v in SPECS.items() if v.get('parent') == n]:
            cp = []
            for p in fine:
                if p.node != nd: continue
                for o in copies(p, p.lo, 'c'): o.data.materials.clear(); o.data.materials.append(mat(p.mat)); cp.append(o)
            if not cp: continue
            o = join(nd, cp); st[nd] = tris(o); pv = SPECS[nd].get('pivot'); bb = V([v.co for v in o.data.vertices]); st[nd + '_box'] = [[round(float(x), 2) for x in bb.min(0)], [round(float(x), 2) for x in bb.max(0)]]
            if pv: o.data.transform(Matrix.Translation(-Vector(pv))); o.location = pv; o.parent = base
            else: base = o
            obs.append(o)
    cnt = sorted(((tris(p.lo) * (1 + len(p.clones)) if not p.studs else 10 * len(p.studs[4]), p.node, p.name) for p in fine), reverse=True); print('heavy', [(a, b[:8], c) for a, b, c in cnt[:60]], flush=True)
    for o in bpy.context.view_layer.objects: o.hide_set(False)
    st['glb'] = export('%s/%s.glb' % (out, setname), obs)[0]; st['fill'] = round(fill_, 3); st['rects'] = rects; st['seconds'] = round(time.time() - t0, 1); json.dump(st, open('%s/%s.json' % (out, setname), 'w'), indent=1); print(json.dumps(st), flush=True)
NOGROUND = ()
def node(name, pivot): global NODE; flush_studs(); NODE = name; SPECS[name] = {'pivot': pivot, 'parent': ASSET}
def main_node(): global NODE; flush_studs(); NODE = ASSET
def smooth_part(o, paint, **k): return P_(o, paint, flat=False, **k)

# ################################################################# SET 1: STALLS, GATE, FENCE, SLOT BOARD
SX, SF, SB = 3.75, -2.45, 2.45                     # stall: post centres (x, front y, back y)
AWN = dict(X=4.75, yf=-3.75, zf=6.55, yb=3.15, zb=9.55, n=9, th=.24)
def awn_z(y): k = (AWN['yb'] - y) / (AWN['yb'] - AWN['yf']); return AWN['zb'] + (AWN['zf'] - AWN['zb']) * k - .30 * math.sin(math.pi * k)
def awning(c1, c2, piping):
    A = AWN; n = A['n']; X = A['X']; TW = 2 * X / n
    def fn(u, v):
        x = (u * 2 - 1) * X; y = A['yb'] + (A['yf'] - A['yb']) * v; k = 1. if abs((u * n) % 1 - .5) < .2 else 0.; q = .5 * (1 if abs((u * n) % 1 - .5) < .2 else 0); return (x, y, awn_z(y) + .10 * k)
    def stripes(P, N):
        i = np.floor((P[:, 0] + X) / TW).astype(int).clip(0, n - 1); a, b = fill(P, c1), fill(P, c2); d = np.abs(((P[:, 0] + X) / TW) % 1 - .5) * 2; v = (A['yb'] - P[:, 1]) / (A['yb'] - A['yf'])
        a = mx(a, tint(c1, .35), (1 - ss(0, .7, d)) * .45); a = mx(a, tint(c1, -.45), ss(.80, 1, d) * .55); b = mx(b, tint(c1, .72), ss(.72, 1, d) * .55); c = np.where((i % 2 == 0)[:, None], a, b); return mx(c, tint(c1, -.3), ss(.90, 1, v) * .06)
    smooth_part(sheet('awn', fn, n * 3, 5, A['th'], .35), stripes, texel=.92, ao=.8, lit=.4, hisub=1)
    m = [[], []]
    for i in range(n):
        for v in (.13, .33, .53, .73, .92): y = A['yb'] + (A['yf'] - A['yb']) * v; dz = (awn_z(y - .1) - awn_z(y + .1)) / -.2; m[i % 2].append(frame_mat((-X + TW * (i + .5), y, awn_z(y) + .10), (1, 0, 0), (0, -dz, 1)))
    stud_on(c1, m[0], .42); stud_on(c2, m[1], .42)
    # valance: fat rounded tongues, front and both sides
    w = TW * .97; h = .52; O = [(-w / 2, .22), (-w / 2, -h)] + [(math.cos(a) * w / 2, -h + math.sin(a) * w / 2) for a in np.linspace(math.pi, 2 * math.pi, 7)[1:-1]] + [(w / 2, -h), (w / 2, .22)]
    def tongue(col, k, mats):
        def pt(P, N): Q = local(mats[0])(P); z = Q[:, 2]; c = fill(P, col); c = mx(c, tint(c1, -.35) if col == c1 else tint(c1, .62), (1 - ss(-1.10, -.45, z)) * .45); return mx(c, tint(col, .5) if col == c1 else '#ffffff', np.exp(-((np.hypot(Q[:, 0], np.minimum(z + h, 0)) - w * .40) / .035) ** 2) * (N @ np.array(mats[0])[:3, 1] < -.5) * .5)
        o = board('tg', O, -.12, .12, .055); xf(o.data, mats[0]); P_(o, pt, clones=[q @ mats[0].inverted() for q in mats[1:]], texel=.9, ao=.45, lit=.3, nocull=True); stud_on(col, [q @ frame_mat((0, -.12, -.52), (0, 0, 1), (0, -1, 0)) for q in mats], .40)
    front = [T_(-X + TW * (i + .5), A['yf'] + .10, A['zf'] - .16) for i in range(n)]; ns = 6; side = []
    for i in range(ns): y = A['yf'] + (A['yb'] - A['yf']) * (i + .5) / ns; side += [(i, T_(s * (X - .10), y, awn_z(y) - .20) @ R_('Z', 90 * s)) for s in (1, -1)]
    tongue(c1, 0, [front[i] for i in range(0, n, 2)] + [q for i, q in side if i % 2]); tongue(c2, 1, [front[i] for i in range(1, n, 2)] + [q for i, q in side if i % 2 == 0])
    # ridge pole with turned gold ends
    wd('ridge', (-X - .28, A['yb'] - .02, A['zb'] + .10), (X + .28, A['yb'] - .02, A['zb'] + .10), .72, .60, col=WDD, studs=('-x',), seed=3, pitch=.95, cols=1, ch=.14)
    k = lathe('knob', [(.0, .52), (.20, .47), (.31, .30), (.31, .14), (.20, .02), (.36, -.02), (.36, -.12)], 12, T_(X + .36, A['yb'] - .02, A['zb'] + .10) @ R_('Y', 90)); smooth_part(k, gold(3), clones=[FLIP], texel=1.1, ao=.7, lit=.4, nocull=True)
def stall_body():
    """posts, feet, counter, half walls, back wall. Same family for both stalls."""
    pw = 1.12; F2 = [FLIP]
    wd('pf', (SX, SF, .45), (SX, SF, 6.45), pw, pw, (0, -1, 0), WD, ('-x', '+y'), 1, .10, F2, .72, 2, .55); stud_on(WD, [C @ q for C in [Matrix()] + F2 for f_ in ('+x', '-y') for q in face_mats(Frame((SX, SF, .45), (SX, SF, 6.45), (0, -1, 0)), pw, pw, f_, .9, 1, .6)])
    wd('pb', (SX, SB, .45), (SX, SB, 8.45), pw * .92, pw * .92, (0, -1, 0), WD, ('-x', '+x', '-y'), 2, .10, F2, .86, 1, .5)
    for y, nm in ((SF, 'ff'), (SB, 'fb')): wd(nm, (SX, y, -.02), (SX, y, .62), pw + .46, pw + .46, (0, -1, 0), WDX, ('-x', '+x', '+y') if y < 0 else ('-x', '+x'), 4, .13, F2, .62, 2, .32)
    # sloping side rafters
    wd('raf', (SX, AWN['yf'] + .5, awn_z(AWN['yf'] + .5) - .62), (SX, 2.2, awn_z(2.2) - .72), .55, .5, (0, 0, 1), WDD, (), 5, .08, F2, bow=-.42, n=3)
    # counter: fat top slab, honey planks below with dark gaps
    wd('top', (-SX + .35, SF - .38, 2.98), (SX - .35, SF - .38, 2.98), 1.95, .50, (0, 0, 1), WDD, ('-x',), 6, .12, (), .62, 1, .5)
    wd('gap', (-SX + .3, SF + .06, 1.42), (SX - .3, SF + .06, 1.42), 2.5, .3, (0, -1, 0), WDX, (), 7, 0, texel=.4)
    for i in range(3): wd('fp%d' % i, (-SX + .45, SF - .12, .52 + i * .83), (SX - .45, SF - .12, .52 + i * .83), .74, .34, (0, -1, 0), WDL, ('+y',), 10 + i, .09, (), .74, 1, .45, texel=.95)
    # side half walls with a rail
    wd('sr', (SX, SF + .4, 3.02), (SX, SB - .4, 3.02), .86, .44, (0, 0, 1), WDD, ('-x',), 8, .11, F2, .62, 1)
    for i in range(3): wd('sp%d' % i, (SX + .02, SF + .45, .52 + i * .83), (SX + .02, SB - .45, .52 + i * .83), .76, .34, (1, 0, 0), WDL, ('+y',), 14 + i, .09, F2, .74, 1, .45, texel=.8)
    wd('sm', (SX, SF + .4, 5.35), (SX, SB - .4, 5.35), .42, .42, (0, 0, 1), WDT, (), 9, .08, F2, texel=.8)
    # back wall and the shelf where goods stand
    for i in range(5): wd('bp%d' % i, (-SX + .4, SB, .55 + i * 1.02), (SX - .4, SB, .55 + i * 1.02), .96, .26, (0, -1, 0), WDT if i % 2 else WDL, ('-y',) if i < 5 else (), 20 + i, .08, (), 1.1, 1, .6, texel=.62)
    wd('shelf', (-SX + .35, SB - .72, 3.55), (SX - .35, SB - .72, 3.55), 1.25, .26, (0, 0, 1), WDD, (), 30, .07, texel=.7)

def paintpot(name, x, y, z, r, h, col, over, seed=0, path=None, wid=None, yaw=0.):
    """fat enamel tin, white lip, brim-full of paint that has run over, across the counter and down the front"""
    M = T_(x, y, z) @ R_('Z', yaw); L = local(M)
    smooth_part(lathe(name, [(r * .80, .0), (r * .86, .05), (r * .97, h * .82), (r * 1.10, h * .84), (r * 1.13, h * .92), (r * 1.10, h), (r * .92, h * 1.0), (r * .90, h * .90)], 15, M), lambda P, N: (lambda Q: mx(mx(gloss(col, seed, low=.5)(P, N), '#ffffff', (Q[:, 2] > h * .83) * 1.), tint(col, -.5), (np.abs(Q[:, 2] - h * .14) < .035) * .7))(L(P)), texel=1.25, ao=.8, lit=.5)
    w = np.random.default_rng(seed); ph = w.uniform(0, 6, 2)
    def top(a, v): j = int(round(v * 4)); rr = [0, .55, .88, .97, .93][j] * r; q = 1 + (.05 * math.sin(3 * a + ph[0]) if j == 4 else 0); zz = [h * 1.16, h * 1.13, h * 1.04, h * .95, h * .92][j]; return (math.cos(a) * rr * q, math.sin(a) * rr * q, zz)
    o = blob(name + 'p', top, 14, 4, (True, False)); xf(o.data, M); smooth_part(o, lambda P, N: mx(gloss(col, 2, .5, .2)(P, N), tint(col, .6), (np.abs(np.hypot(L(P)[:, 0] + .1 * r, L(P)[:, 1] - .05) / r - .48) < .07) * .55), texel=1.2, ao=.4, lit=.3, nocull=True)
    # wire handle with a wooden grip, lying back
    t, _ = tube(name + 'h', [(math.cos(a) * r * 1.12, .12 + .55 * math.sin(a) * r, h * .90 + math.sin(a) * r * .78) for a in np.linspace(0, math.pi, 7)], .045, 5, 1); xf(t.data, M); smooth_part(t, metal('#dfe6ff', '#7f8cc0'), texel=.7, ao=.4, nocull=True, hisub=0)
    if path:
        o = strip(name + 'run', path, wid, .20, m=2, seg=6); smooth_part(o, lambda P, N: mx(gloss(col, 4, .35, .30)(P, N), tint(col, .62), (np.abs(P[:, 0] - x + .16 - .05 * np.sin(P[:, 2] * 3)) < .045) * (np.abs(N[:, 0]) < .8) * .8), texel=1.0, ao=.35, lit=.3, nocull=True)
        e = path[-1]; b = ball(name + 'drop', (e[0], e[1] - .02, e[2] + .03), (wid[-1] * .62, .20, wid[-1] * .74), 2, 10, 6); smooth_part(b, gloss(col, 4, .5, .35), texel=1.1, ao=.3, lit=.3, nocull=True)
EGGP = {}
def eggpaint(M, r, a, b, c_, kind):
    L = local(M)
    def f(P, N):
        Q = L(P); z = Q[:, 2] / r; an = np.arctan2(Q[:, 1], Q[:, 0]) / (2 * np.pi); c = fill(P, a); tri = np.abs((an * 8) % 1 - .5) * 4 - 1
        if kind == 'zig': c = mx(c, b, (np.abs(z - .16 * tri) < .20) * 1.); c = mx(c, c_, (np.abs(z - .16 * tri) < .07) * 1.); c = mx(c, c_, (np.abs(np.abs(z) - .62) < .05) * 1.)
        if kind == 'dots': d, i = cells(Q / r * 2.7, 4); c = mx(c, b, (1 - ss(.27, .31, d)) * 1.); c = mx(c, c_, (np.abs(z) < .09) * 1.)
        if kind == 'swirl': s = (z * 1.7 + an * 3) % 1; c = mx(c, b, (np.abs(s - .5) < .20) * 1.); c = mx(c, c_, (np.abs(s - .5) < .06) * 1.)
        if kind == 'bands': s = (z * 2.6 + .12 * tri + 9) % 3; c = mx(c, b, (s < 1) * 1.); c = mx(c, c_, (s > 2) * 1.)
        c = mx(c, tint(a, -.6), (1 - ss(-1, .1, z)) * .35); return mx(c, '#ffffff', ss(.25, 1, N[:, 2]) * .30)
    return f
def trailstall():
    """Trail Shop: sky-blue awning, three brimming paint tins, sample eggs, and a comet egg with its rainbow on the roof."""
    stall_body(); awning(BLUE, WHITE, None); cz = 3.23; yy = SF - .30
    for i, (x, c, z1, wob) in enumerate(((-2.05, PINK, 1.15, .10), (0.05, LIME, .72, -.12), (2.10, VIOLET, 1.35, .10))):
        pth = [(x - .02, yy - .52, cz + .98), (x - .02, yy - .80, cz + .50), (x + wob * .5, yy - .84, cz + .10), (x + wob, SF - 1.30, cz + .07), (x + wob, SF - 1.46, cz - .18), (x + wob * .6, SF - 1.46, cz - .75), (x - wob * .4, SF - 1.44, (cz + z1) / 2 - .2), (x - wob * .2, SF - 1.44, z1)]
        paintpot('pot%d' % i, x, yy, cz, .66, 1.10, c, 1, i * 3, pth, [.56, .62, .84, .84, .78, .70, .62, .52], yaw=(-8, 5, 12)[i])
    # brush leaning in the middle tin
    F = beam('br', (.32, yy + .15, cz + .7), (.85, yy + .55, cz + 2.15), .17, .17, ch=.05, taper=.7); P_(F[0], lambda P, N: mx(gloss('#ff7a1a')(P, N), '#ffffff', (np.abs(P[:, 2] - cz - 1.95) < .05) * 1.), texel=1., ao=.4, lit=.3, nocull=True)
    # sample eggs: on the shelf and in a crate on the grass
    looks = [(('#ffffff', PINK, '#ffd21a'), 'zig'), (('#22c4ff', '#ffffff', '#ffd21a'), 'swirl'), ((VIOLET, LIME, '#ffffff'), 'dots')]; cx, cy = 5.72, -2.75
    spot = [((-2.1, SB - .78, 4.42), .74, (4.95, -3.05, 1.62), (8, -14, 20)), ((.0, SB - .78, 4.42), .74, (6.10, -3.10, 1.58), (-6, 12, 60)), ((2.1, SB - .78, 4.42), .74, (5.62, -2.05, 1.72), (14, 6, 130))]
    for i, ((cols, kind), (p, r, q, ro)) in enumerate(zip(looks, spot)):
        M = T_(*q) @ R_('X', ro[0]) @ R_('Y', ro[1]) @ R_('Z', ro[2]); o = egg('se%d' % i, (0, 0, 0), .92, 12, 8); xf(o.data, M); smooth_part(o, eggpaint(M, .92, *cols, kind), clones=[T_(*p) @ S_(r / .92) @ R_('Z', 40 * i) @ M.inverted()], texel=1.35, ao=.7, lit=.4, nocull=True)
    crate(cx, cy, 2.55, 2.1, 1.25)
    comet()
def crate(cx, cy, w, d, h):
    for s in (-1, 1):
        for k in range(2): wd('cr%d%d' % (s, k), (cx - w / 2, cy + s * d / 2, .34 + k * .62), (cx + w / 2, cy + s * d / 2, .34 + k * .62), .54, .20, (0, s, 0), WDL, ('+y',) if s < 0 else (), 40 + k, .06, (), .62, 1, .55, texel=.7) if s < 0 or k == 1 else None
        for k in range(2): wd('ce%d%d' % (s, k), (cx + s * w / 2, cy - d / 2, .34 + k * .62), (cx + s * w / 2, cy + d / 2, .34 + k * .62), .54, .20, (s, 0, 0), WDL, ('+y',), 44 + k, .06, (), .8, 1, .5, texel=.6)
        for t in (-1, 1): wd('cc%d%d' % (s, t), (cx + s * w / 2, cy + t * d / 2, 0), (cx + s * w / 2, cy + t * d / 2, h + .14), .36, .36, (0, -1, 0), WDD, (), 48, .07, texel=.6)
    P_(board('hay', rounded(w - .2, d - .2, .2, 2), -.05, .05, .02, T_(cx, cy, h - .42) @ R_('X', -90)), lambda P, N: mx(fill(P, '#ffd75a'), '#c98a1c', ss(.45, .7, noise(P * V([9, 9, 9]), 3)) * .7), texel=.6, ao=1)
RAIN = ['#ff3a4c', '#ff9a1a', '#ffe11a', '#3fe04a', '#22b4ff', '#9a4dff']
def comet():
    """roof sign: an egg tearing along on a six-band rainbow. Reads as "trails" from across the park."""
    y = AWN['yb'] - .02; z0 = AWN['zb'] + .45; n = len(RAIN); arc = [(-3.6, y, z0 + .02), (-2.6, y, z0 + .62), (-1.4, y, z0 + 1.02), (-.1, y, z0 + 1.30), (1.35, y, z0 + 1.75)]; C = catmull(V(arc), 5); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; W = .40
    for i, c in enumerate(RAIN):
        off = (n - 1) / 2 - i; k0 = [2, 0, 4, 1, 5, 3][i]; pts = []
        for k in range(k0, len(C), 2): s = 1 - .28 * k / (len(C) - 1) * 0; nrm = V([-T[k][2], 0, T[k][0]]); pts.append(C[k] + nrm * off * W * (1.12 - .28 * k / len(C)))
        th = .42; o = strip('rb%d' % i, [tuple(p) for p in pts], [W * (1.16 - .28 * k / len(C)) for k in range(k0, len(C), 2)], .62, across=(0, 1, 0), m=1, n=3.4); smooth_part(o, lambda P, N, c=c: mx(gloss(c, 3, .4, .35)(P, N), tint(c, .7), 0 * P[:, 0]), texel=.95, ao=.45, lit=.3, nocull=True)
    M = T_(1.95, y - .05, z0 + 2.05) @ R_('Y', 52) @ R_('Z', 25); o = egg('hero', (0, 0, 0), 1.42, 16, 10); xf(o.data, M); smooth_part(o, eggpaint(M, 1.42, '#fff6e2', '#ff4a5c', '#ffd21a', 'zig'), texel=1.35, ao=.3, lit=.3, nocull=True)
    for x, h in ((-1.9, .75), (.35, 1.05)): wd('cs%d' % h, (x, y, z0 - .3), (x, y, z0 + h), .34, .34, (0, -1, 0), WDD, (), 60, .07, texel=.6)

def upstall():
    """Upgrades: red awning, dumbbells, kettlebell, coin stacks, two real turning gears, and a green arrow over a barbell on the roof."""
    stall_body(); awning(RED, WHITE, None); cz = 3.23; y = SF - .42
    dumbbell('db', T_(-1.95, y, cz + .52) @ R_('Z', 14), 1., '#3a4bd0', '#ffc31a'); dumbbell('dc', T_(4.98, -3.55, .55) @ R_('Z', 62) , 1.25, '#ff7a1a', '#ffffff')
    kettle('kb', (.15, y + .05, cz), .62, '#9a3dff')
    coins([(1.72, y - .30, cz, 2), (2.62, y - .10, cz, 4), (2.05, y + .58, cz, 3)])
    # gears on the front panel
    gear('upstall__gear_a', (-1.35, SF - .42, 1.45), 1.0, 10, '#ffc31a', 0.); gear('upstall__gear_b', (.62, SF - .42, 1.62), .72, 7, '#7fb4ff', 13.); main_node()
    # goods on the back shelf
    coins([(-2.4, SB - .72, 3.68, 2), (-1.4, SB - .72, 3.68, 3), (2.5, SB - .72, 3.68, 4)], 1)
    o = star('st', (.4, SB - .72, 4.75), 1.0, .42, .5, 5, .09); smooth_part(o, gold(4), uv='smart', texel=1.1, ao=.5, lit=.3, nocull=True)
    # crate of plates outside
    for i, (c, r) in enumerate((('#2f52e8', 1.12), ('#ff3a4c', 1.0), ('#ffc31a', .86))): plate('pl%d' % i, T_(5.55, -1.55 + .0 * i, .20 + i * .36) @ R_('Z', 30 * i), r, .34, c)
    y = AWN['yb'] - .02; z0 = AWN['zb'] + .45
    for x in (-1.75, 1.75): wd('us%d' % x, (x, y, z0 - .3), (x, y, z0 + .75), .42, .5, (0, -1, 0), WDD, (), 60, .08, texel=.6)
    dumbbell('sign', T_(0, y, z0 + 1.15), 1.9, '#2f52e8', '#ffc31a', long=1.35)
    O = [(-.62, -1.5), (.62, -1.5), (.62, .05), (1.42, .05), (0, 1.65), (-1.42, .05), (-.62, .05)]; M = T_(0, y - .62, z0 + 1.75); L = local(M)
    def arr(P, N): Q = L(P); c = mx(fill(P, '#23c52e'), '#7dff3a', ss(-1.4, 1.5, Q[:, 2]) * .9); fr = N[:, 1] < -.4; return mx(c, tint('#23c52e', -.7), (1 - fr) * .55 * (N[:, 2] < .6))
    P_(board('arrow', O, -.34, .34, .15, M), arr, texel=1.05, ao=.35, lit=.3, nocull=True)
    O2 = [(x * .62, z * .70 + .02) for x, z in O]; P_(board('arrow2', O2, -.40, -.2, .07, M), lambda P, N: mx(fill(P, '#f4ffe0'), '#b8ff7a', (1 - ss(-1, .8, L(P)[:, 2])) * .5), texel=1., ao=.3, lit=.3, nocull=True)
def dumbbell(name, M, k, c1, c2, long=1.):
    """hex dumbbell: ribbed steel grip, fat hexagon heads with a coloured cap"""
    K = M @ S_(k); L = local(K); X = K @ R_('Y', 90); g_ = .50 * long; steel = metal('#dbe5ff', '#7d8cc8', 3)
    smooth_part(lathe(name + 'g', [(.13, -g_), (.17, -g_ * .55), (.18, 0), (.17, g_ * .55), (.13, g_)], 10, X), lambda P, N: mx(steel(P, N), '#5b68a4', (np.abs((L(P)[:, 0] * 9) % 1 - .5) < .16) * .7), texel=1., ao=.6, lit=.3)
    F2 = [K @ R_('Z', 180) @ K.inverted()]
    P_(lathe(name + 'h', [(.40, g_), (.52, g_ + .09), (.52, g_ + .53), (.38, g_ + .65)], 6, X, .5), lambda P, N: mx(gloss(c1, 2, .25, .5)(P, N), tint(c1, .5), (np.abs(L(P)[:, 0] - g_ - .31) > .2) * .25), clones=F2, texel=1.15, ao=.7, lit=.4)
    P_(lathe(name + 'c', [(.40, g_ + .62), (.36, g_ + .72), (.20, g_ + .74), (.15, g_ + .67), (0, g_ + .67)], 12, X), lambda P, N: mx(gloss(c2, 5, .3, .4)(P, N), tint(c2, -.6), (np.hypot(L(P)[:, 1], L(P)[:, 2]) < .17) * .8), clones=F2, texel=1.2, ao=.5, lit=.3)
def kettle(name, c, r, col):
    b = ball(name, (c[0], c[1], c[2] + r * .86), (r, r, r * .92), 2.1, 16, 10); smooth_part(b, lambda P, N: mx(mx(gloss(col, 2, .3, .5)(P, N), '#ffffff', (np.hypot(P[:, 0] - c[0], P[:, 2] - c[2] - r * .86) < r * .52) * (N[:, 1] < 0) * 1.), col, starmask(P[:, 0] - c[0], P[:, 2] - c[2] - r * .86, r * .42) * (N[:, 1] < 0)), texel=1.3, ao=.8, lit=.4)
    t, _ = tube(name + 'h', [(c[0] + x * r, c[1], c[2] + z * r) for x, z in ((-.58, 1.35), (-.66, 1.95), (-.42, 2.35), (0, 2.45), (.42, 2.35), (.66, 1.95), (.58, 1.35))], r * .19, 8, 2); smooth_part(t, gloss(col, 2, .35, .4), texel=1., ao=.7, lit=.4)
def starmask(x, z, r, pts=5, k=.5):
    """1 inside a five-pointed star of radius r"""
    a = np.arctan2(x, z) / (2 * np.pi) * pts; f = np.abs((a + .5) % 1 - .5) * 2; d = np.hypot(x, z); q = np.pi / pts; # straight edges between tip (r) and notch (r*k)
    th = f * q; R = r * k * math.sin(q) / (np.sin(th) * (1 - k * math.cos(q)) + k * math.sin(q) * np.cos(th)); return 1 - ss(R - r * .03, R + r * .03, d)
def coins(stacks, seed=0):
    """stacks of fat gold coins: each piece is two or three coins thick, the edges between them are painted; every stack sits a little crooked"""
    r, h = .44, .20; g_ = np.random.default_rng(seed + 5); ms = []
    for x, y, z, n in stacks: ms += [T_(x + g_.uniform(-.07, .07), y + g_.uniform(-.07, .07), z + i * h * 2) @ R_('Z', g_.uniform(0, 360)) for i in range(n)]
    L = local(ms[0]); o = lathe('coin%d' % seed, [(0, h * 2), (r * .90, h * 2), (r, h * 1.80), (r, .02)], 12, ms[0])
    def f(P, N):
        Q = L(P); d = np.hypot(Q[:, 0], Q[:, 1]); a = np.arctan2(Q[:, 1], Q[:, 0]); up = N[:, 2] > .6; c = mx(fill(P, '#ffc81f'), '#fff08a', (Q[:, 2] / h) % 1 * .5); c = mx(c, '#d97a08', (np.abs((a * 20 / (2 * np.pi)) % 1 - .5) < .2) * ~up * .45); c = mx(c, '#a84e06', (np.abs(Q[:, 2] / h - 1) < .09) * ~up * .9)
        c = np.where(up[:, None], mx(fill(P, '#ffd43a'), '#fff3a0', ss(-.3, .3, Q[:, 1]) * .5), c); c = mx(c, '#e07c08', (np.abs(d - r * .74) < .03) * up * .8); return mx(c, '#ff9412', starmask(Q[:, 0], Q[:, 1], r * .60) * up * .9)
    P_(o, f, clones=[m @ ms[0].inverted() for m in ms[1:]], texel=1.4, ao=.35, lit=.3, nocull=True)
def gear(name, c, r, teeth, col, turn):
    """a real gear: square teeth, raised hub, five holes painted deep. Turns about its own local Z in the game (the axis that points at you)."""
    node(name, c); O = []; q = 2 * math.pi / teeth; t0 = math.radians(turn)
    for i in range(teeth): a = i * q + t0; O += [(math.cos(a + d * q) * rr, math.sin(a + d * q) * rr) for d, rr in ((-.30, r * .80), (-.17, r), (.17, r), (.30, r * .80))]
    M = T_(*c); L = local(M)
    def f(P, N):
        Q = L(P); d = np.hypot(Q[:, 0], Q[:, 2]) / r; a = np.arctan2(Q[:, 2], Q[:, 0]); s = gold(3)(P, N) if col == '#ffc31a' else gloss(col, 3, .35, .35)(P, N); hol = np.hypot((a / (2 * np.pi) * 5 % 1 - .5) * 2 * np.pi / 5 * .50 * r, (d - .50) * r); fr = N[:, 1] < -.5
        s = mx(s, tint(col, .55), (np.abs(d - .74) < .035) * fr * .8); s = mx(s, tint(col, -1.1), (1 - ss(.115 * r, .135 * r, hol)) * fr * .95); return mx(s, tint(col, .6), np.exp(-((hol / r - .155) / .018) ** 2) * fr * .8)
    P_(board(name + 'b', O, -.20, .14, .07, M), f, texel=1.15, ao=.6, lit=.3, nocull=True)
    P_(lathe(name + 'h', [(0, .36), (r * .15, .36), (r * .24, .28), (r * .26, .18)], 10, M @ R_('X', 90)), gloss('#ff4a3a' if col == '#ffc31a' else '#ffc31a', 2, .4, .3), texel=1.2, ao=.4, lit=.3, nocull=True)
def plate(name, M, r, h, col):
    L = local(M); smooth_part(lathe(name, [(0, h * .62), (r * .22, h * .62), (r * .26, h * .92), (r * .36, h * .92), (r * .42, h * .62), (r * .74, h * .62), (r * .80, h), (r * .95, h), (r, h * .80), (r, h * .1), (r * .95, 0)], 20, M), lambda P, N: (lambda Q, d: mx(mx(gloss(col, 2, .3, .4)(P, N), tint(col, .6), (np.abs(d - .87) < .03) * (N[:, 2] > .5) * .9), '#eaf0ff', (d < .24) * 1.))(L(P), np.hypot(L(P)[:, 0], L(P)[:, 1]) / r), texel=1.0, ao=.8, lit=.4, hisub=1)

# ================================================================= pen
PAWP = [((0, -.30), (.46, .38)), ((-.52, .12), (.19, .26)), ((-.19, .44), (.20, .28)), ((.19, .44), (.20, .28)), ((.52, .12), (.19, .26))]
def paw(name, M, s, col, th=.16, clones=(), texel=1.2):
    """fat glossy paw in relief, facing the front of M"""
    obs = [ball(name + str(i), (x * s, 0, z * s), (a * s, th, b * s), 2.3, 12 if i == 0 else 8, 5 if i == 0 else 4) for i, ((x, z), (a, b)) in enumerate(PAWP)]
    obs[0].data.transform(Matrix.Diagonal((1.06, 1, .86, 1))); o = join(name, obs); xf(o.data, M); smooth_part(o, gloss(col, 2, .5, .35), clones=clones, texel=texel, ao=.4, lit=.3, nocull=True)
GP = dict(cx=0., cz=7.35, w=6.5, h=2.35)                # gate panel, Blender x/z; face at y = GY
def gate():
    """Pen gate: two fat posts, a bowed arch beam with a gold paw medal, the board hanging from it, two picket leaves standing open."""
    X = 5.05; F2 = [FLIP]; w = 1.18
    wd('gp', (X, 0, .5), (X, 0, 10.35), w, w, (0, -1, 0), WD, ('-x', '+x', '+y', '-y'), 1, .11, F2, .78)
    wd('gf', (X, 0, -.02), (X, 0, .70), w + .55, w + .55, (0, -1, 0), WDX, ('-x', '+x', '+y', '-y'), 2, .14, F2, .7, 2, .36)
    wd('gc', (X, 0, 10.25), (X, 0, 10.72), w + .42, w + .42, (0, -1, 0), WDX, (), 3, .13, F2)
    o = lathe('gk', [(0, .62), (.24, .58), (.40, .40), (.42, .22), (.28, .06), (.48, 0), (.50, -.10)], 14, T_(X, 0, 10.80)); smooth_part(o, gold(3), clones=F2, texel=1., ao=.6, lit=.4, nocull=True)
    # arch beam: planks round a shallow bow
    pts = [(-X - .25, 9.40), (-3.45, 9.92), (-1.75, 10.26), (0, 10.38)]; Z = lambda x: 10.38 - .98 * (abs(x) / (X + .25)) ** 2
    n = 5; xs = np.linspace(-X + .25, X - .25, n + 1)
    for i in range(3): a, b = xs[i], xs[i + 1]; wd('ga%d' % i, (a - .04, 0, Z(a) - .15), (b + .04, 0, Z(b) - .15), 1.0, .92 + .06 * (i == 2), (0, -1, 0), WDD, ('+y', '-y'), 5 + i, .12, F2 if i < 2 else (), .62, 1, .42)
    # hanging board
    G = GP; cz, bw, bh = G['cz'], G['w'], G['h']; y = -.12
    pan = board('gpan', rounded(bw + .3, bh + .3, .12, 1, 0, cz), y - .10, y + .10, .02); P_(pan, panelp(PANEL, 0, cz, bw, bh), texel=.62, ao=.8, lit=.4)
    for s, z in ((1, cz + bh / 2 + .22), (-1, cz - bh / 2 - .22)): wd('gh%d' % s, (-bw / 2 - .62, y, z), (bw / 2 + .62, y, z), .56, .62, (0, -1, 0), WD, ('+y',), 10 + s, .10, (), .72, 1, .45)
    wd('gv', (bw / 2 + .26, y, cz - bh / 2 + .02), (bw / 2 + .26, y, cz + bh / 2 - .02), .54, .52, (0, -1, 0), WD, ('+y',), 12, .09, F2, .72, 1, .4)
    # ropes: fat, with a gold ring at the board
    for x in (2.55,):
        t, Q = tube('rope', [(x, y, cz + bh / 2 + .3), (x + .03, y, cz + bh / 2 + .8), (x, y, Z(x) - .3)], .17, 8, 2); smooth_part(t, rope_(Q, '#ffe7b0', '#d08a3a', 2.2), clones=F2, texel=.9, ao=.4, lit=.4, nocull=True)
        t, _ = tube('ring', [(x + math.cos(a) * .30, y - .05, cz + bh / 2 + .62 + math.sin(a) * .30) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], .085, 6, 1, closed=True); smooth_part(t, gold(1), clones=F2, texel=.9, ao=.3, lit=.3, nocull=True)
    # medal
    M = T_(0, -.52, 10.62); L = local(M)
    P_(lathe('medal', [(0, .30), (.86, .30), (.96, .42), (1.14, .42), (1.24, .30), (1.24, -.20), (1.10, -.34), (0, -.34)], 22, M @ R_('X', 90)), lambda P, N: (lambda r: mx(gold(5)(P, N), '#e8433a', (r < .88) * (N[:, 1] < -.5) * 1.))(np.hypot(L(P)[:, 0], L(P)[:, 2])), texel=1., ao=.6, lit=.4, nocull=True)
    paw('gpaw', M @ T_(0, -.32, -.04), .92, '#fff3d6', .15)
    # leaves: three pickets each, standing open towards the pen (+Y)
    H = T_(X - .62, .35, 0) @ R_('Z', 118); L_ = 3.0
    def leaf(name, a, b, w_, h_, col, studs, seed, **k): o, F = beam(name, a, b, w_, h_, (0, -1, 0), k.pop('ch', .07)); xf(o.data, H); G_ = Frame(tuple(H @ Vector(a)), tuple(H @ Vector(b)), tuple(H.to_3x3() @ Vector((0, -1, 0)))); P_(o, timber(G_, col, w_, h_, seed, .07), clones=F2, texel=.75); q = [m for fc in studs for m in face_mats(G_, w_, h_, fc, .80, 1, .5)]; stud_on(col, q + [FLIP @ m for m in q])
    for i in range(4): h = 2.55 + (.55, .30, .15, .10)[i]; x = .42 + i * .72; leaf('lp%d' % i, (x, 0, .22), (x, 0, h), .62, .26, WDL, ('+y', '-y'), 20 + i)
    for z in (.78, 1.92): leaf('lr%d' % z, (0, -.24, z), (L_, -.24, z), .40, .24, WDT, (), 30)
    for i in range(4): h = 2.55 + (.55, .30, .15, .10)[i]; x = .42 + i * .72; o = hexa('tip', [(x - .27, -.10, h - .1), (x + .27, -.10, h - .1), (x + .27, .10, h - .1), (x - .27, .10, h - .1), (x - .05, -.10, h + .26), (x + .05, -.10, h + .26), (x + .05, .10, h + .26), (x - .05, .10, h + .26)], .03); xf(o.data, H); P_(o, tint(WDL, -.1) if 0 else '#e59a26', clones=F2, uv='smart', texel=.6, ao=.5)
def rope_(Q, a, b, pitch):
    def f(P, N): s, d = Q.at(P); an = np.arctan2(d[:, 1], d[:, 0]) / (2 * np.pi); k = np.abs((s * pitch + an) % 1 - .5) * 2; return mx(fill(P, a), b, ss(.55, 1, k) * .85)
    return f
def panelp(col, cx, cz, w, h):
    """blank writing panel: pale wood, soft planks, a darker worn border. Kept calm so live text reads."""
    def f(P, N): x, z = P[:, 0] - cx, P[:, 2] - cz; c = fill(P, col); n = fbm(np.stack([x * .5, z * 3.2, x * 0], 1), 3, 2); c = mx(c, tint(col, -.18), ss(.5, .72, n) * .5); c = mx(c, '#fff4d2', ss(.5, .75, 1 - n) * .5); c = mx(c, tint(col, -.6), (np.abs(((z + h / 2) / (h / 3)) % 1 - .5) > .482) * (np.abs(z) < h * .45) * .5); e = np.minimum(w / 2 - np.abs(x), h / 2 - np.abs(z)); return mx(c, tint(col, -.45), (1 - ss(.0, .22, e)) * .55)
    return f
FL = 4.6
def fence():
    """One rail section, 4.6 long, centred: two rails and a crossed brace. Set it between two fence_posts."""
    x = FL / 2
    for i, z in enumerate((.72, 2.42)): wd('r%d' % i, (-x, 0, z), (x, 0, z), .60, .42, (0, -1, 0), WDT, ('+y', '-y'), 3 + i, .085, (), .92, 1, .72, texel=1.1)
    for i, s in enumerate((1, -1)): wd('b%d' % i, (-s * (x - .1), .10 * s, .92), (s * (x - .1), .10 * s, 2.22), .46, .20, (0, -1, 0), WDL, ('+y',) if s < 0 else ('-y',), 6 + i, .06, (), 1.0, 1, .85, texel=1., sz=.27)
def fence_post():
    wd('p', (0, 0, .3), (0, 0, 3.10), .96, .96, (0, -1, 0), WD, ('-x', '+x', '+y', '-y'), 1, .10, (), .66, 1, .42, texel=1.3)
    wd('f', (0, 0, -.02), (0, 0, .46), 1.30, 1.30, (0, -1, 0), WDX, (), 2, .11, texel=1.1); wd('c', (0, 0, 3.02), (0, 0, 3.40), 1.30, 1.30, (0, -1, 0), WDD, (), 3, .13, texel=1.2)
    stud_on(WDD, [frame_mat((0, 0, 3.40), (1, 0, 0), (0, 0, 1))], .62)
SBP = dict(cx=.0, cz=3.42, w=5.3, h=2.75)
def slotboard():
    """Pen slot board: honey planks, dark cap and legs, a fat red paw at the left, and a price plate (own child node) below the numbers."""
    B = SBP; F2 = [FLIP]
    for i in range(3): wd('b%d' % i, (-B['w'] / 2 - .2, 0, B['cz'] + (i - 1) * .95), (B['w'] / 2 + .2, 0, B['cz'] + (i - 1) * .95), .93, .46, (0, -1, 0), WDL, ('-y',), 3 + i, .07, (), 1., 1, .6, texel=1.05)
    wd('cap', (-3.35, -.02, 5.10), (3.35, -.02, 5.10), .62, .98, (0, -1, 0), WDD, ('+y', '-y'), 8, .13, (), .70, 1, .5)
    wd('leg', (2.05, .34, -.02), (2.05, .34, 4.9), .86, .62, (0, -1, 0), WD, ('+y', '-y'), 9, .11, F2, .62, 1, .4)
    wd('foot', (2.05, .34, -.02), (2.05, .34, .45), 1.22, 1.02, (0, -1, 0), WDX, (), 10, .12, F2)
    for s in (-1, 1): stud_on(WDL, [frame_mat((s * 2.52, -.23, B['cz'] + (i - 1) * .95), (0, 0, 1), (0, -1, 0)) for i in range(3)])
    paw('sp', T_(-1.55, -.30, 3.95), 1.12, '#e2402c', .20, texel=1.4)
    node('slotboard__plate', (.0, -.34, 2.62)); O = rounded(3.9, 1.05, .20, 3, 0, 2.62); M = Matrix()
    P_(board('plate', O, -.46, -.18, .10), lambda P, N: (lambda z: mx(mx(fill(P, '#2fc71f'), '#8cf52a', ss(-.45, .5, z) * .85), '#168a1c', (N[:, 1] > -.8) * .55))(P[:, 2] - 2.62), texel=1.1, ao=.3, lit=.3, nocull=True); main_node()
def slim(path):
    """Last step after pack.mjs: float UVs -> normalised 16-bit (they are all inside 0..1), about 15 % off the file. Plain core glTF, needs no decoder."""
    import struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[20 + n + 8:]; uv = {a['bufferView'] for m in j['meshes'] for p in m['primitives'] for a in [j['accessors'][p['attributes']['TEXCOORD_0']]]}; out = b''
    for i, v in enumerate(j['bufferViews']):
        d = bin_[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if i in uv:
            if v.get('byteStride') != 8: return print('already slim', path)
            f = np.frombuffer(d, np.float32); assert f.min() >= -1e-4 and f.max() <= 1.0001; d = (np.clip(f, 0, 1) * 65535 + .5).astype(np.uint16).tobytes(); v['byteStride'] = 4
        v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d + b'\0' * (-len(d) % 4)
    for a in j['accessors']:
        if a.get('bufferView') in uv: a['componentType'] = 5123; a['normalized'] = True; a['byteOffset'] = a.get('byteOffset', 0) // 2; [a.pop(k, None) for k in ('min', 'max')]
    j['buffers'] = [{'byteLength': len(out)}]; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546c67, 2, 28 + len(t) + len(out)) + struct.pack('<II', len(t), 0x4e4f534a) + t + struct.pack('<II', len(out), 0x4e4942) + out); print(path, os.path.getsize(path))


SETS = {'1': ('park1', [trailstall, upstall, gate, fence, fence_post, slotboard])}
if __name__ == '__main__':
    a = sys.argv[1:] or ['1']
    if a[0] == 'slim': [slim(p) for p in a[1:]]
    else: nm, bl = SETS[a[0]]; build(nm, bl, int(a[1]) if len(a) > 1 else 1024, int(a[2]) if len(a) > 2 else 16, a[3].split(',') if len(a) > 3 else None, after=None)
