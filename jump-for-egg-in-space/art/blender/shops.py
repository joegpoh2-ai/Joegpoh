"""shops.py - stalls and pen props: feedcart, bus, barstand, slotsign, coop, pondrim, champrock.
    $PY art/blender/shops.py [atlas_size] [samples] [only,these,assets]      -> art/build/shops/{shops.glb, atlas.png}
    node art/web/pack.mjs art/build/shops/shops.glb assets/shops.glb art/build/shops/atlas.png assets/shops.webp
    $PY art/blender/shops.py slim assets/shops.glb           (16-bit UVs: keeps the file under 512 KB)
The first half is a small add-on kit (beams, boards, lathes, tubes, painted text, clones, grouped bake); bars.py imports it.
Blender space: Z up, fronts face -Y (+Z in the game), stands on z = 0, 1 unit = 1 game unit."""
import sys, os, math, time, json, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import toy
from toy import *
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); FONT = os.path.join(ROOT, 'vendor', 'fonts', 'titan-one.woff2')
V = np.array
# ---- palette (DESIGN.md)
WOOD, WOOD2, WOODL, BARN, BARN2, CREAM, INDIGO, INK, YOLK, CORAL, TEAL, STEEL, STEEL2, GO = '#d0904c', '#8f5a33', '#ecbd7c', '#c23c34', '#8a2a30', '#fff0d2', '#2b3a9e', '#2a2168', '#ffb81c', '#ff4b2e', '#18bfae', '#c9d3ec', '#7f8cc0', '#ff8a1e'
HAY, HAYD, HAYL, ROCK, ROCK2, GRASS, GRASS2, NIGHT, RUBBER = '#f7c844', '#cf8a26', '#ffe588', '#b4accf', '#7d74ab', '#6cc63c', '#3f9a35', '#2c2358', '#3b3560'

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

# ================================================================= painted text (Titan One, OFL)
class Text:
    def __init__(s, text, px=110):
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        f = ImageFont.truetype(FONT, px); b = f.getbbox(text); cap = f.getbbox('H'); s.cap = cap[3] - cap[1]; pad = px // 2; s.pad = pad; s.w = b[2] - b[0]
        def im(st): i = Image.new('L', (s.w + 2 * pad, s.cap + 2 * pad)); ImageDraw.Draw(i).text((pad - b[0], pad - cap[1]), text, 255, font=f, stroke_width=st, stroke_fill=255); return np.asarray(i, np.float32) / 255
        s.fill, s.fat = im(0), im(int(px * .10)); s.aspect = s.w / s.cap
    def __call__(s, x, z, h, img=None):
        """x, z measured from the text centre in units, h = capital height -> coverage 0..1"""
        A = s.fill if img is None else img; k = s.cap / h; u = np.clip(x * k + A.shape[1] / 2, 0, A.shape[1] - 1.01); v = np.clip(-z * k + A.shape[0] / 2, 0, A.shape[0] - 1.01); i, j = v.astype(int), u.astype(int); a, b = v - i, u - j
        return A[i, j] * (1 - a) * (1 - b) + A[i, j + 1] * (1 - a) * b + A[i + 1, j] * a * (1 - b) + A[i + 1, j + 1] * a * b
def letter(c, T, x, z, h, col, line=None, shade=None, on=None, d=(.055, -.075)):
    """Signwriter lettering: dropped shade, thick outline, fill with a lighter upper half."""
    on = 1. if on is None else on
    if shade: c = mx(c, shade, T(x - d[0], z - d[1], h, T.fat) * on)
    if line: c = mx(c, line, T(x, z, h, T.fat) * on)
    k = T(x, z, h) * on; return mx(mx(c, col, k), '#ffffff', k * ss(.02, .10, z / h) * .28)

# ================================================================= paint
def wood(F, col=WOOD, dark=WOOD2, seed=0, nails=None, coat=None, wear=.42, grain=1., W=.6, gs=1.):
    """Planed plank: bold grain strokes along F, a knot or two, ringed ends, nail heads; coat = paint colour that has chipped at the ends."""
    r = np.random.default_rng(seed); ti = r.uniform(-1, 1); kn = [(r.uniform(.15, .85) * F.L, r.uniform(-.3, .3) * W) for _ in range(int(r.integers(0, 3)) if F.L > 1.4 else 0)]; off = r.uniform(0, 50)
    def f(P, N):
        t, x, y = F.loc(P); wob = .10 * np.sin(t * 1.7 + off); c = fill(P, col) * (1 + .09 * ti); G = np.stack([t * .55 / gs + off, (x + wob * .5) * 6.5 / gs, y * 6.5 / gs], 1); g1 = fbm(G, seed, 2); g2 = fbm(G * V([1.3, 2.2, 2.2]) + 9, seed + 5, 2)
        c = mx(c, dark, ss(.55, .70, g1) * .50 * grain); c = mx(c, WOODL, ss(.56, .72, g2) * .42 * grain); c = mx(c, dark, (np.abs(((x + wob * .4) * 4.2 + off) % 1 - .5) < .035) * .28 * grain * (g2 > .45))
        for kt, kx in kn: d = np.hypot((t - kt) / 1.9, x - kx) / .075; c = mx(c, dark, (1 - ss(.6, 1.5, d)) * .75); c = mx(c, '#6b3a26', (1 - ss(.35, .55, d)) * .7)
        e = np.abs(N @ F.t); d = np.hypot(x, y + .04); c = mx(c, WOODL, ss(.6, .85, e) * .75); c = mx(c, dark, ss(.6, .85, e) * (np.sin(d * 62) > .35) * .38)
        if coat is not None:
            base = coat(P, N) if callable(coat) else soft(P, fill(P, coat) * (1 + .05 * ti), seed, .8, .07); n = fbm(np.stack([t * 1.1, x * 4, y * 4], 1) + off, seed + 9, 3); m = np.minimum(t, F.L - t); lim = wear + .16 * np.exp(-m / .22) + .05 * np.exp(-np.maximum(W / 2 - np.abs(x), 0) / .05)
            k = ss(lim - .015, lim + .015, 1 - n + .0); c = c * (1 - k[:, None]) + base * k[:, None]
            c = mx(c, WOOD2, np.exp(-((1 - n - lim) / .012) ** 2) * .35)
        if nails is not None:
            for nt, nx in nails: d = np.hypot(t - nt, x - nx); c = mx(c, '#4a3558', (1 - ss(.045, .058, d))); c = mx(c, '#e9e6ff', (1 - ss(.012, .024, np.hypot(t - nt - .014, x - nx + .014))) * .9); c = mx(c, '#7a4a2c', np.exp(-((d - .07) / .022) ** 2) * .4)
        return c
    return f
def ends(L, W, i=.13): return [(i, -W * .27), (i, W * .27), (L - i, -W * .27), (L - i, W * .27)]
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
def straw(seed=0, f=2.6, w=9., col=HAY):
    """Hay the way a sign painter does it: patches of parallel stalks, every patch lying its own way."""
    def g_(P, N):
        A = np.abs(N); k = A.argmax(1); p = np.where(k == 0, P[:, 1], P[:, 0]); q = np.where(k == 2, P[:, 1], P[:, 2]); wob = noise(P * 2.2, seed + 1) * .5; d, i = cells(P * f + wob[:, None], seed); th = i * np.pi * 2.6
        s = (p * np.cos(th) + q * np.sin(th)) * w + wob * 2 + i * 7; t = -p * np.sin(th) + q * np.cos(th); j = np.floor(s); e = np.abs(s - j - .5) * 2; h = _h(np.stack([j, np.round(i * 997), j * 0 + np.floor(t * 2.3 + i * 5)], 1).astype(np.int64), seed)
        c = soft(P, fill(P, col), seed, 1.1, .07, '#f2a83a'); c = mx(c, HAYL, (h > .52) * .75); c = mx(c, HAYD, (h < .24) * .62); c = mx(c, '#fff6c8', (h > .86) * (1 - ss(.2, .6, e)) * .8); c = mx(c, '#a35c1c', ss(.70, .98, e) * .62); return mx(c, '#9a5216', ss(.62, .85, d) * .55)
    return g_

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
def build(setname, only_=None, ground=True, builders=None, dist=.6, gain=.92, shadow='#8f4392', eps=.03):
    """model -> cull -> pack -> grouped bake -> paint -> one GLB with named nodes. Returns stats."""
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 16; want = sys.argv[3].split(',') if len(sys.argv) > 3 and not sys.argv[3].startswith('-') else None
    out = os.path.join(ROOT, 'art', 'build', setname); os.makedirs(out, exist_ok=True); t0 = time.time(); S = reset(); st = {}
    for f in builders:
        n = f.__name__
        if want and n not in want: continue
        asset(n); f(); st[n] = 0
    print('model', round(time.time() - t0, 1), 'parts', len(PARTS), flush=True); names = list(st)
    for n in names: print(n, 'cull', cull2([p for p in PARTS if p.asset == n], ground=ground, dist=dist, eps=eps), flush=True)
    PARTS[:] = [p for p in PARTS if len(p.lo.data.polygons)]
    for p in PARTS:
        if p.flat: wn(p.lo); wn(p.hi)
    pack(size, 2.6 if size >= 1024 else 1.6); print('packed', round(time.time() - t0, 1), flush=True); fine = list(PARTS); R = raster(size, 2); fill_ = float((R['id'] >= 0).mean()); overlap_check(fine, R)
    # ---- bake: pieces are merged per asset (flat ones together, round ones together); every copy still casts shade
    white = bpy.data.materials.new('occ'); groups = []; gap = 60
    for k, n in enumerate(names):
        ps = [p for p in fine if p.asset == n]; off = Matrix.Translation((0, k * gap, 0))
        for p in ps:
            for M in p.clones: me = p.hi.data.copy(); xf(me, M); me.transform(off); o = link(me, 'occ'); o.data.materials.clear(); o.data.materials.append(white)
        if ground: bpy.ops.mesh.primitive_plane_add(size=gap * .9, location=(0, k * gap, -.01)); bpy.context.object.data.materials.append(white)
        for fl in (True, False):
            q = [p for p in ps if p.flat == fl]
            if not q: continue
            a, b = [], []
            for p in q:
                for src, dst in ((p.lo, a), (p.hi, b)): me = src.data.copy(); me.transform(off); dst.append(link(me, 'g'))
            groups.append(types.SimpleNamespace(lo=join('glo', a), hi=join('ghi', b), mirror=False, name='g', hiM=None))
        for p in ps: p.lo.hide_render = p.hi.hide_render = True; p.hi.hide_set(True); p.lo.hide_set(True)
    PARTS[:] = groups; old = toy.raster; toy.raster = lambda *a: {}; B = bake(size, spp, spp, ao_dist=1.1, extrude=.05); toy.raster = old; PARTS[:] = fine; B.update(R); B['ss'] = 2; print('baked', round(time.time() - t0, 1), flush=True)
    img, mask = compose(B, shadow=shadow, ao_gain=gain, light_gain=.50, edge_gain=.55); save_png(img, out + '/atlas.png'); save_png(np.repeat(B['ao'][..., :1], 3, 2), out + '/dbg_ao.png'); save_png(dilate(B['albedo'], mask, 3), out + '/dbg_albedo.png')
    obs = []; mat = bpy.data.materials.get('atlas') or bpy.data.materials.new('atlas')
    for n in names:
        base = None
        for nd in [n] + [k for k, v in SPECS.items() if v.get('parent') == n]:
            cp = []
            for p in fine:
                if p.node != nd: continue
                for M in [Matrix()] + p.clones: me = p.lo.data.copy(); xf(me, M); me.materials.clear(); me.materials.append(mat); cp.append(link(me, 'c'))
            if not cp: continue
            o = join(nd, cp); st[nd] = tris(o); pv = SPECS[nd].get('pivot')
            if pv: o.data.transform(Matrix.Translation(-Vector(pv))); o.location = pv; o.parent = base
            else: base = o; bb = V([v.co for v in o.data.vertices]); st[nd + '_box'] = [[round(float(x), 2) for x in bb.min(0)], [round(float(x), 2) for x in bb.max(0)]]
            obs.append(o)
    for o in bpy.context.view_layer.objects: o.hide_set(False)
    st['glb'] = export(out + '/' + setname + '.glb', obs)[0]; st['fill'] = round(fill_, 3); st['seconds'] = round(time.time() - t0, 1); json.dump(st, open(out + '/stats.json', 'w'), indent=1); print(json.dumps(st), flush=True)

# ################################################################# shared props
def plank(name, a, b, w, h, up=(0, 0, 1), coat=None, seed=0, nail=True, ch=.045, taper=1., bow=0., n=1, col=WOOD, dark=WOOD2, wear=.42, texel=1., clones=(), mirror=False, end=True, side=0., ao=1., lit=1., grain=1., gs=1.):
    o, F = beam(name, a, b, w, h, up, ch, taper, bow, n, end, side); P_(o, wood(F, col, dark, seed, ends(F.L, w) if nail else None, coat, wear, grain, w, gs), clones=clones, mirror=mirror, texel=texel, ao=ao, lit=lit); return F
def cartwheel(name, M, R=1.25, clones=(), col=CORAL, texel=.8, spokes=6, w=.34, seg=16, hub=9):
    """Heavy wooden wheel: iron tyre, painted felloe, fat spokes, turned hub. Axis = local Z."""
    IM = np.array(M.inverted()); L = lambda P: (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]; cl = list(clones)
    def rim(P, N):
        Q = L(P); r = np.hypot(Q[:, 0], Q[:, 1]); a = np.arctan2(Q[:, 1], Q[:, 0]); c = wood(Frame((0, 0, 0), (0, 0, 1), (0, 1, 0)), seed=4, grain=0)(P, N) * 1.0; n_ = fbm(np.stack([r * 9, a * 1.6, Q[:, 2] * 5], 1), 4, 2); c = mx(c, WOOD2, ss(.54, .66, n_) * .55); c = mx(c, WOODL, ss(.60, .74, 1 - n_) * .5)
        c = mx(c, '#5b3324', (1 - ss(.012, .026, np.abs(((a / (2 * np.pi) * 6 + .5) % 1) - .5) * R)) * .8); return mx(c, metal('#8f93bd', '#4d4a7c', 3)(P, N), (r > R * .985) * 1.)
    P_(lathe(name + 'rim', [(R * .74, -w / 2), (R * .97, -w / 2), (R, -w / 2 + .03), (R, w / 2 - .03), (R * .97, w / 2), (R * .74, w / 2), (R * .74, -w / 2)], seg, M), rim, clones=cl, texel=texel)
    a, F = beam(name + 'sp', (0, .20, 0), (0, R * .80, 0), .30, .20, (0, 0, 1), .05, .72, end=False); xf(a.data, M); g_ = wood(F, seed=8, W=.3, coat=col, wear=.36); rot = [M @ R_('Z', 360 / spokes * k) @ M.inverted() for k in range(1, spokes)]
    P_(a, lambda P, N: g_(L(P), N @ np.array(M.to_3x3())), clones=rot + [c @ m for c in cl for m in [Matrix()] + rot], texel=texel, lit=.4)
    P_(lathe(name + 'hub', [(.34, -.10), (.34, .20), (.27, .27), (.27, .34), (.18, .40), (0, .42)], hub, M), lambda P, N: mx(enamel(col, 3)(P, N), YOLK, (np.hypot(L(P)[:, 0], L(P)[:, 1]) < .285) * (L(P)[:, 2] > .24) * 1.), clones=cl, texel=texel)
def sack(name, c, w, h, seed=0, open_=False, label=None, yaw=0., lean=0., col='#e8c48e', heap=YOLK, texel=1.1, stripe=CORAL, clones=()):
    """Stuffed burlap sack, slumped at the bottom. open_ = rolled lip with a heap of corn, else a tied neck."""
    rs = np.random.default_rng(seed); M = T_(*c) @ R_('Z', yaw) @ R_('X', lean); IM = np.array(M.inverted()); L = lambda P: (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]; d = w * .74
    prof = [(.0, .84), (.06, 1.0), (.28, 1.07), (.55, 1.0), (.78, .86), (.90, .80), (.98, .90), (1.03, .92), (1.04, .80), (.95, .74)] if open_ else [(.0, .84), (.06, 1.), (.30, 1.07), (.58, 1.0), (.78, .74), (.87, .30), (.91, .26), (.97, .40), (1.06, .50), (1.07, .30)]
    ph = rs.uniform(0, 6, 4)
    def f(a, v): z, r = prof[int(round(v * 9))]; n = 2.9; q = 1 + .035 * math.sin(3 * a + ph[0] + z * 3) + .025 * math.sin(5 * a + ph[1]) + (.12 * math.sin(7 * a + ph[2]) if not open_ and z > .84 else 0); x = math.copysign(abs(math.cos(a)) ** (2 / n), math.cos(a)); y = math.copysign(abs(math.sin(a)) ** (2 / n), math.sin(a)); return (x * w / 2 * r * q, y * d / 2 * r * q, z * h + .04 * h * math.sin(2 * a + ph[3]) * z)
    o = blob(name, f, 16, 9, (False, False)); xf(o.data, M); T1 = [Text(t) for t in label] if label else None
    def paint(P, N):
        Q = L(P); x, y, z = Q.T; c = soft(P, fill(P, col), seed, 1.2, .08, '#f4dcae'); c = mx(c, '#b98550', (np.maximum(np.sin(x * 62 + y * 62), np.sin(z * 62)) > .86) * .20); c = mx(c, '#a06a40', ss(.52, .68, fbm(Q * V([5, 5, 1.6]), seed + 3, 2)) * .24); c = mx(c, '#b07846', (1 - ss(0, h * .16, z)) * .5)
        fr = (y < 0) * (np.abs(N @ np.array(M.to_3x3())[:, 1]) > .5)
        c = mx(c, stripe, (np.abs(np.abs(z / h - .50) - .27) < .025) * .9) if label or stripe else c
        if T1:
            hh = min(h * .19, w * .74 / max(t.aspect for t in T1))
            for i, t in enumerate(T1): c = mx(c, '#4a2f6e', t(x, z - h * .50 + (i - (len(T1) - 1) / 2) * hh * 1.35, hh) * fr)
        if not open_: c = mx(c, CORAL, (np.abs(z / h - .885) < .035) * 1.)
        return c
    P_(o, paint, flat=False, texel=texel, hisub=1, clones=clones)
    if open_:
        g_ = ball(name + 'heap', (0, 0, h * .95), (w * .42, d * .42, h * .24), 2.1, 14, 7); xf(g_.data, M)
        def corn(P, N): d_, i = cells(P * 9.5, 5); c = mx(fill(P, heap), '#ffe27a', (i > .55) * .8); c = mx(c, '#ff9a2a', (i < .25) * .6); return mx(mx(c, '#a85a14', ss(.42, .62, d_) * .85), '#fffbe0', (1 - ss(.10, .2, d_)) * .6)
        P_(g_, corn, flat=False, texel=texel, hisub=1, clones=clones)
def dish(name, M, R=.72, clones=()):
    """Satellite dish: a dented frying pan with a teal bulb on a bent spoon."""
    IM = np.array(M.inverted()); L = lambda P: (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]
    P_(lathe(name, [(0, .0), (R * .55, .07), (R * .90, .26), (R, .36), (R * 1.03, .33), (R * .95, .20), (R * .58, -.03), (0, -.10)], 16, M), lambda P, N: mx(mx(mx(metal('#dfe6ff', STEEL2, 5)(P, N), '#8b90c4', (np.abs(np.hypot(*L(P)[:, :2].T) / R - .55) < .03) * .8), '#4b4684', ((N * np.array(M.to_3x3())[:, 2]).sum(1) < -.2) * .75), CORAL, (np.hypot(*L(P)[:, :2].T) / R > .965) * 1.), flat=False, texel=.9)
    a, _ = tube(name + 'arm', [(0, 0, .0), (.02, 0, .30), (.0, .03, .62)], [.06, .05, .055], 6, 1); xf(a.data, M); P_(a, metal(), flat=False, texel=.6, nocull=True)
    b = egg(name + 'bulb', (0, .03, .76), .19, 10, 7); xf(b.data, M); P_(b, enamel('#25e0c8', 1, '#0b8f98'), flat=False, texel=.8, nocull=True)
def eggpaint(kind, C, r, a, b, c_):
    """Painted eggs: every one a different trail"""
    C = V(C, float)
    def f(P, N):
        Q = (P - C) / r; x, y, z = Q.T; an = np.arctan2(y, x); c = fill(P, a)
        if kind == 'zig': q = z * 2.6 + .28 * (np.abs((an / (2 * np.pi) * 9) % 1 - .5) * 4 - 1); k = np.floor(q) % 3; c = mx(mx(c, b, (k == 1) * 1.), c_, (k == 2) * 1.)
        if kind == 'dots': d, i = cells(Q * 2.3, 4); c = mx(mx(c, b, (d < .33) * 1.), c_, (d < .17) * 1.)
        if kind == 'swirl': s = (an / (2 * np.pi) * 2 + z * 1.1) % 1; c = mx(mx(c, b, (s < .36) * 1.), c_, (np.abs(s - .62) < .07) * 1.)
        if kind == 'flame': h = .05 + .30 * np.abs((an / (2 * np.pi) * 7) % 1 - .5) * 2 + .1 * np.sin(an * 3); c = mx(mx(c, b, (z < h) * 1.), c_, (z < h - .38) * 1.)
        if kind == 'star': n_ = fbm(Q * 1.6, 5, 3); c = mx(c, b, ss(.45, .62, n_)); d, i = cells(Q * 3.4, 8); c = mx(c, c_, (d < .15 * (i + .3)) * 1.)
        if kind == 'rain': k = np.clip(((z + .8) / 1.6 * 6 + .25 * np.sin(an * 2)).astype(int), 0, 5); c = np.stack([hexc(h) for h in ('#7b4be0', '#2f7df0', '#22c46a', '#ffd23a', '#ff8a1e', '#ff3f4e')])[k]
        d = np.linalg.norm(Q - V([-.38, -.55, .45]), axis=1); return mx(mx(c, '#ffffff', ss(-.1, .9, N[:, 2]) * .22), '#ffffff', (1 - ss(.12, .17, d * 1.0)) * .8)
    return f

# ################################################################# FEED & SEED: a hay wagon that sells rocket fuel (corn)
def feedcart():
    r = np.random.default_rng(3)
    for y in (-1.55, 1.45): plank('bed', (-4.5, y, 1.02), (4.45, y, 1.10), .5, .46, seed=int(y * 3 + 9), texel=.7, nail=False, col='#b8763d')
    xs = np.linspace(-3.95, 3.95, 8)
    for i, x in enumerate(xs[:-1]): w = xs[1] - xs[0]; xm = x + w / 2; plank('fp%d' % i, (xm + r.uniform(-.03, .03), -1.62 + r.uniform(-.03, .03), 1.12 + r.uniform(-.08, .05)), (xm + r.uniform(-.03, .03), -1.62, 2.85), w - .05, .20, (0, -1, 0), coat=BARN if i % 3 != 1 else '#cf4a3c', seed=20 + i, wear=.36, ch=.05, texel=.85, end=False)
    plank('rail', (-4.0, -1.80, 2.36), (4.05, -1.80, 2.30), .30, .14, (0, -1, 0), coat=CREAM, seed=31, wear=.36, texel=.8)
    cF = plank('counter', (-4.75, -1.98, 3.02), (4.72, -1.98, 2.98), 1.42, .40, seed=44, bow=-.07, n=3, ch=.09, col='#e2a862', dark='#b87a42', nail=False, texel=1.)
    o = board('wallback', [(-4.1, 1.0), (4.1, 1.0), (4.15, 6.7), (-4.05, 6.7)], 1.45, 1.65, .03, back=1.); H1, H2 = Text('STAFF HENS'), Text('ONLY')
    def back(P, N):
        x, z = P[:, 0], P[:, 2]; gap = (np.abs((x * 1.05) % 1 - .5) > .465); g_ = ss(.58, .7, fbm(P * V([6, 1, .8]), 3, 2)); c = mx(mx(mx(soft(P, fill(P, '#d98a4a'), 2, .8, .10), '#ffcf7a', ss(3., 5.2, z) * .5), '#8a4a3a', gap * .6), '#ffc27a', g_ * .4)
        r_ = mx(mx(soft(P, fill(P, BARN), 2, .8, .10), '#6e1c30', gap * .8), '#e4574a', g_ * .5); q = z - 5.75 - .22 * (np.abs((x * .9) % 1 - .5) * 4 - 1); r_ = mx(r_, CREAM, np.abs(q) < .11); r_ = letter(r_, H1, -x, z - 4.35, .78, '#fff0d2', None, '#6e1c30', None, d=(.08, -.09)); r_ = letter(r_, H2, -x, z - 3.15, .78, '#fff0d2', None, '#6e1c30', None, d=(.08, -.09)); return np.where((N[:, 1] > .3)[:, None], r_, c)
    P_(o, back, texel=.55, ao=lambda P: np.where(P[:, 1] < 1.6, .30, .8), lit=.4)
    for k, (z, L) in enumerate(((4.02, 3.72),)): plank('shelf%d' % k, (-L, 1.05, z), (L, 1.05, z + .05), .75, .18, seed=50 + k, texel=.5, nail=False, end=False)
    for i, (x, k, c1, c2) in enumerate(((-3.2, 1.0, '#22b86a', '#ffd23a'), (-1.15, 1.12, '#ff8a1e', '#fff0d2'), (-.25, .9, '#3f8fe8', '#fff0d2'), (.62, 1.05, '#ffd23a', '#ff4b2e'), (2.75, .95, '#8a56e0', '#ffd23a'), (3.5, 1.1, '#ff6f91', '#fff0d2'))): # jars of seed on the back shelf
        P_(lathe('jar%d' % i, [(.33, 0), (.36, .55), (.25, .70), (.31, .71), (.29, .89), (0, .89)], 8, T_(x, .95, 4.12) @ S_(k)), (lambda c1, c2, k: lambda P, N: mx(mx(mx(fill(P, c1), c2, (cells(P * 6, 3)[0] < .3) * .8), '#e8f6ff', ((P[:, 2] - 4.12) / k > .44) * .75), CORAL, ((P[:, 2] - 4.12) / k > .705) * 1.))(c1, c2, k), texel=.6, ao=.3, lit=.3)
    # posts: none the same height, none straight
    for i, (x0, x1, y, z1) in enumerate(((-4.18, -4.36, -1.42, 6.60), (4.20, 4.30, -1.42, 6.48), (-4.15, -4.05, 1.72, 7.42), (4.15, 4.22, 1.72, 7.36))): plank('post%d' % i, (x0, y, .72), (x1, y - (.05 if y < 0 else 0), z1), .66, .62, (0, -1, 0), seed=60 + i, ch=.10, taper=.86, nail=False, texel=.85, bow=.05, n=2, col='#c98548')
    # canvas roof with the shell-crack hem
    nx = 22; hem = np.random.default_rng(8).uniform(.55, 1.25, nx + 1); Z = lambda x, y: 7.85 + .0 * x + (y - 2.3) * .30
    def aw(u, v):
        x = (u - .5) * 10.3; i = int(round(u * nx)); sag = -.16 * math.sin(u * math.pi * 2) ** 2; j = int(round(v * 5))
        if j <= 3: y = 2.35 - 5.35 * j / 3; return (x * (1 - .02 * (3 - j)), y, Z(x, y) + sag * math.sin(math.pi * (j + .6) / 3.6) + .05 * math.sin(u * 9 + j))
        d = [.0, .40, .80][j - 3]; d = d if j < 5 else .62 + (.34 * hem[i] if i % 2 else -.24 * hem[i]); return (x * 1.005, -3.0 - .05 * d - (.05 if i % 2 else 0), Z(x, -3.0) + sag * .6 - d - (.22 if i in (0, nx) and j == 5 else 0))
    def awp(P, N):
        i = np.floor((P[:, 0] / 10.35 + .5) * nx / 2 + 0.0).astype(int); c = np.where((i % 2 == 0)[:, None], fill(P, CORAL), fill(P, CREAM)); c = soft(P, c, 6, .6, .06); un = N[:, 2] < -.2; c = mx(c, '#8a3d5a', un * .45)
        low = P[:, 2] < Z(0, -3.0) - .02; c = mx(c, '#ffffff', (np.abs(P[:, 2] - Z(0, -3.0) + .10) < .03) * (P[:, 1] < -2.9) * .55); c = mx(c, '#c23a4a', (np.sin(P[:, 1] * 2.2 + P[:, 0]) > .93) * .18); st = np.abs(P[:, 1] + 2.86) < .02; return mx(c, '#ffd9a0', st * ((P[:, 0] * 5) % 1 < .6) * .8)
    P_(sheet('awning', aw, nx, 5, .10, .35), awp, texel=.80, ao=.8, flat=False, hisub=0)
    pt = board('patch', rounded(.95, .80, .06, 1, 0, 0, .05, 4), -.13, -.02, .02, T_(2.75, -1.35, Z(0, -1.35) + .0) @ R_('X', -73) @ R_('Y', 12)); P_(pt, lambda P, N: mx(mx(fill(P, '#3f56c8'), '#6f86f0', (np.abs((P[:, 0] * 4) % 1 - .5) < .1) * .8), CREAM, (np.maximum(np.abs(P[:, 0] - 2.75) / .40, np.abs(P[:, 1] + 1.35) / .33) > .92) * ((P[:, 0] * 5 + P[:, 1] * 5) % 1 < .5) * .9), nocull=True, texel=1.0)
    # sign
    signboard('sign', 'FEED & SEED', 0, -2.55, 7.98, 7.8, 1.72, .80, tilt=-1.6, seed=5)
    for x, k in ((-2.7, 0), (2.8, 1)): plank('sp%d' % k, (x, -2.25, 6.3), (x + .1, -2.2, 8.2 + .1 * k), .42, .26, (0, -1, 0), seed=70 + k, nail=False, texel=.5)
    # wheels, tow bar
    cartwheel('wh', T_(-3.05, -2.12, 1.24) @ R_('X', 90), 1.24, [T_(6.15, 0, 0)])
    cartwheel('whb', T_(-3.05, 2.15, 1.24) @ R_('X', -90), 1.24, [T_(6.15, 0, 0)], texel=.35, spokes=3, seg=12, hub=6)
    plank('tow', (-4.3, -.1, 1.05), (-6.35, -.25, .20), .42, .34, seed=80, nail=False, texel=.6, taper=.8); plank('towt', (-6.32, -.95, .22), (-6.30, .50, .26), .30, .28, seed=81, nail=False, coat=TEAL, texel=.6)
    # on the counter: open corn sack, scoop, scale with an egg on it
    sack('corn', (-2.65, -1.95, 3.14), 1.55, 1.15, 3, True, yaw=8, texel=1.0)
    sc, _ = tube('scoop', [(-2.35, -2.10, 4.32), (-2.05, -2.32, 4.62), (-1.85, -2.45, 4.92)], [.085, .075, .10], 6, 1); P_(sc, enamel(TEAL, 2, '#0b7f8c'), flat=False, texel=.7, nocull=True)
    scale_((1.55, -1.98, 3.17))
    # delivery: moon mix
    sack('mm', (5.35, -1.75, 0), 2.1, 2.45, 7, False, ('MOON', 'MIX'), yaw=-14, lean=-7, texel=1.75)
    sack('mm2', (5.55, .25, 0), 2.0, 2.3, 9, False, None, yaw=20, texel=.7)
    dish('dish', T_(4.35, .9, 7.95) @ R_('Z', 25) @ R_('X', 42), .85); plank('dishpole', (4.3, 1.1, 6.9), (4.33, 1.02, 8.0), .22, .22, seed=88, nail=False, texel=.4)
def scale_(p):
    M = T_(*p) @ S_(.84); P_(lathe('scb', [(.62, 0), (.64, .10), (.50, .20), (.24, .32), (.20, .60)], 14, M), enamel('#2f5fe0', 4, '#1c2f8e'), texel=.9); P_(lathe('scd', [(0, -.20), (.50, -.20), (.56, -.14), (.56, .12), (.50, .17), (.45, .13), (0, .13)], 18, M @ T_(0, 0, .92) @ R_('X', 90)), scalepaint(p), texel=1.6)
    P_(lathe('scp', [(.10, 1.40), (.12, 1.52), (.55, 1.58), (.78, 1.74), (.82, 1.72), (.60, 1.50), (.12, 1.42)], 16, M), metal('#e4e9ff', STEEL2, 6), texel=.7, flat=False); P_(egg('sce', (p[0] + .02, p[1], p[2] + 1.78), .46, 12, 8, Euler((.1, .25, 0))), eggshell_(3), flat=False, texel=1.0)
def eggshell_(seed): 
    def f(P, N): c = soft(P, fill(P, '#ffe9cb'), seed, 1.5, .05); c = mx(c, '#ffffff', ss(.2, .9, N[:, 2]) * .4); d, i = cells(P * 4.2, seed); return mx(c, '#d9955e', (1 - ss(.14, .18, d / (i * .9 + .35))) * (i > .35) * .8)
    return f
def scalepaint(p):
    def f(P, N):
        x, z = (P[:, 0] - p[0]) / .84, (P[:, 2] - p[2]) / .84 - .92; r = np.hypot(x, z); a = np.arctan2(x, z); c = fill(P, '#ffc93c'); face = (r < .455) * (N[:, 1] < -.5); c = mx(c, '#fffaf0', face * 1.); tick = (np.abs((a / (2 * np.pi) * 12 + .5) % 1 - .5) * r < .03) * (r > .34) * (r < .43); c = mx(c, INK, face * tick); c = mx(c, '#ff4b2e', face * (a > 1.2) * (a < 2.5) * (r > .34) * (r < .43) * .8)
        q = a - 2.1; c = mx(c, CORAL, face * (np.abs(r * np.sin(q)) < .032 * (1 - r / .45)) * (np.cos(q) > 0) * 1.); return mx(c, INK, face * (r < .06) * 1.)
    return f
def signboard(name, text, cx, y, cz, w, h, th, tilt=0., seed=0, face=INDIGO, col='#fff6e2', shade=INK, edge=YOLK, clones=(), texel=1.75, lines=None, arch=.10, frame=True):
    """Thick, hand-sawn board: yolk edge, painted lettering, a crack line under the words, four fat bolts."""
    r = np.random.default_rng(seed); n = 9; top = [(cx + w * (.5 - i / (n - 1)) * (1 + r.uniform(-.005, .005)), cz + h * .5 + arch * h * math.sin(math.pi * i / (n - 1)) + r.uniform(-.03, .03)) for i in range(n)]; bot = [(cx - w * .485, cz - h * .5 + r.uniform(-.04, .04)), (cx - w * .15, cz - h * .5 - .04), (cx + w * .2, cz - h * .5 + .03), (cx + w * .49, cz - h * .47)]
    M = T_(cx, 0, cz) @ R_('Y', tilt) @ T_(-cx, 0, -cz); IM = np.array(M.inverted()); o = board(name, bot + top, y - .16, y + .16, .07, M); ls = lines or [(text, th, 0.)]; TT = [(Text(t), k, dz) for t, k, dz in ls]; O = V(bot + top)
    e = np.roll(O, -1, 0) - O; L_ = np.linalg.norm(e, axis=1); e = e / L_[:, None]
    def f(P, N):
        Q = (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]; x, z = Q[:, 0], Q[:, 2]; d = np.full(len(P), 9.)
        for i in range(len(O)): a = ((V([x, z]).T - O[i]) @ e[i]).clip(0, L_[i]); d = np.minimum(d, np.hypot(x - O[i][0] - a * e[i][0], z - O[i][1] - a * e[i][1]))
        fr = N[:, 1] < -.6; c = soft(P, fill(P, face), seed, .7, .10); c = mx(c, '#ffffff', ss(.55, .68, fbm(np.stack([x * .7, y + z * 7, z * 0], 1), seed, 2)) * .10); c = mx(c, INK, (np.abs((z - cz) / h * 3 % 1 - .5) > .478) * .35)
        k = 1 - ss(.115, .135, d + .02 * np.sin(x * 5)); c = mx(c, edge, np.maximum(k * fr, (~fr) * 1.)); c = mx(c, '#c4700f', (~fr) * (N[:, 2] < .3) * .5); c = mx(c, WOOD, (N[:, 1] > .5) * 1.)
        for T, hh, dz in TT: c = letter(c, T, x - cx, z - cz - dz - .03 * h, hh, col, None, shade, fr, d=(.07, -.085))
        for sx in (-1, 1):
            for sz in (-1, 1): q = np.hypot(x - cx - sx * (w / 2 - .30), z - cz - sz * (h / 2 - .30)); c = mx(c, INK, fr * (1 - ss(.10, .12, q)) * .8); c = mx(c, '#dfe5ff', fr * (1 - ss(.075, .09, q))); c = mx(c, '#7f8cc0', fr * (np.abs((x - cx - sx * (w / 2 - .30)) * .8 + (z - cz - sz * (h / 2 - .30))) < .016) * (q < .07))
        return c
    P_(o, f, texel=texel, clones=clones, ao=.8)
    return M

# ################################################################# TRAIL PAINT: a retired bus where hens paint eggs
RAIN = ('#ff4b3e', '#ff9a1e', '#ffd02e', '#3cc65a', '#2f8df0', '#8a56e8', '#ff6fa8')
def bus():
    body = loft('body', [(-3.75, 0, 3.55, 1.90, 2.05, 4.2), (-3.0, 0, 3.52, 2.06, 2.22, 4.6), (0, 0, 3.50, 2.12, 2.28, 4.8), (3.2, 0, 3.52, 2.10, 2.26, 4.8), (4.55, 0, 3.55, 1.95, 2.08, 4.2)], seg=32, sub=1, cap=(.22, .24), capn=2, ref=(0, 0, 1))
    HX0, HX1, HZ0, HZ1 = -1.75, 3.45, 2.95, 5.0; bpy.ops.mesh.primitive_cube_add(size=1, location=((HX0 + HX1) / 2, -1.35, (HZ0 + HZ1) / 2)); ct = bpy.context.object; ct.scale = (HX1 - HX0, 2.5, HZ1 - HZ0); bpy.ops.object.transform_apply(scale=True, location=True); bevel(ct, .22, 2); cut(body, [ct])
    dr = np.random.default_rng(6); dx = np.linspace(-4.2, 5.0, 24); dl = dr.uniform(.05, .85, 24) * dr.choice([.35, 1.], 24); dc = dr.integers(0, 7, 24)
    BY, BYD = '#ffc02a', '#e8850f'
    def paint(P, N):
        x, y, z = P.T; c = soft(P, fill(P, BY), 3, .6, .05); c = mx(c, BYD, (1 - ss(1.0, 2.0, z)) * .35); c = mx(c, CREAM, ss(4.62, 4.66, z + .02 * np.sin(x * 3))); c = mx(c, '#c9540f', (np.abs(z - 4.62) < .035) * .8); c = mx(c, CORAL, (np.abs(z - 2.55) < .13) * 1.); c = mx(c, CREAM, (np.abs(z - 2.55 - .20) < .030) * 1.)
        # paint has been running down from the roof rack for years
        s = np.sign(y); xx = x + (y > 0) * 1.7; i = np.clip(np.round((xx + 4.2) / (9.2 / 23)).astype(int), 0, 23); h = 5.05 - dl[i]; w = .13 + .05 * np.sin(i * 2.); dd = np.where(z > h, np.abs(xx - dx[i]), np.hypot(xx - dx[i], (z - h) * .8)); m = (dd < w) * (z < 5.75) * (dl[i] > .22); m = np.maximum(m, (z > 5.45 + .10 * np.sin(xx * 5) + .05 * np.sin(xx * 11)) * (np.abs(y) > 1.2)); col = np.stack([hexc(k) for k in RAIN])[dc[i]]; m = m * (np.abs(N[:, 0]) < .7) * (y < 9); c = mx(c, col, m); c = mx(c, '#ffffff', m * (np.abs(xx - dx[i] + .05) < .022) * (z < 5.4) * .7)
        for px, pz, pr, pc in ((-1.2, 1.75, .30, 0), (-.45, 2.15, .17, 4), (.25, 1.62, .26, 5), (1.15, 2.02, .33, 3), (2.0, 1.65, .20, 6), (2.55, 2.12, .22, 1), (4.35, 3.1, .34, 4), (4.45, 2.0, .24, 0), (4.0, 3.75, .18, 3)): # splats where somebody missed
            q = np.hypot(x - px * s * -1, z - pz); t_ = np.arctan2(z - pz, x - px * s * -1); k = pr * (1 + .28 * np.sin(t_ * 5 + px) + .16 * np.sin(t_ * 8 + pz)); c = mx(c, RAIN[pc], (q < k) * (np.abs(N[:, 0]) < .75) * 1.); c = mx(c, '#ffffff', (np.hypot(x - px * s * -1 + pr * .3, z - pz - pr * .3) < pr * .16) * .7)
        ins = (y > -1.93) * (y < 0) * (x > HX0 - .02) * (x < HX1 + .02) * (z > HZ0 - .02) * (z < HZ1 + .02); c = np.where((ins > 0)[:, None], mx(mx(soft(P, fill(P, '#ff94b4'), 5, .8, .08), '#ffd2c4', ss(3.2, 5.0, z) * .7), '#c2527e', (np.abs((x * 1.1) % 1 - .5) > .46) * .35), c); return c
    P_(body, paint, flat=False, hi=link(body.data.copy(), 'bhi'), uv='smart', texel=.88, ao=lambda P: np.where((P[:, 1] > -1.9) & (P[:, 1] < .2) & (P[:, 0] > HX0 - .1) & (P[:, 0] < HX1 + .1) & (P[:, 2] > 2.8), .35, .55))
    # bonnet, grille, lamps, bumper
    nose = loft('nose', [(-5.55, 0, 2.02, 1.50, .92, 3.4), (-5.2, 0, 2.12, 1.66, 1.08, 3.6), (-4.3, 0, 2.28, 1.78, 1.24, 3.8), (-3.5, 0, 2.40, 1.84, 1.32, 4)], seg=22, sub=1, cap=(.30, .1), capn=2, ref=(0, 0, 1))
    def np_(P, N): x, y, z = P.T; c = soft(P, fill(P, BY), 3, .6, .05); c = mx(c, BYD, (1 - ss(1.0, 2.0, z)) * .6); c = mx(c, CORAL, (np.abs(z - 2.36) < .10) * (x > -5.35) * 1.); g_ = (N[:, 0] < -.6) * (np.abs(y) < .92) * (np.abs(z - 1.95) < .50); c = mx(c, '#3a2c63', g_ * 1.); return mx(c, '#dfe5ff', g_ * (np.abs((z * 5.2) % 1 - .5) < .24))
    P_(nose, np_, flat=False, texel=.8)
    P_(lathe('lamp', [(.44, -.35), (.46, .02), (.42, .10), (.36, .08), (0, .20)], 14, T_(-5.70, -1.22, 2.62) @ R_('Y', -90)), lambda P, N: mx(mx(metal(STEEL, STEEL2, 2)(P, N), '#fff3b8', (np.hypot(P[:, 1] + 1.22, P[:, 2] - 2.62) < .37) * (P[:, 0] < -5.73) * 1.), '#ffffff', (np.hypot(P[:, 1] + 1.32, P[:, 2] - 2.74) < .10) * 1.), clones=[T_(0, 2.44, 0)], flat=False, texel=.8)
    plank('bumper', (-5.88, -1.95, 1.18), (-5.88, 1.95, 1.22), .44, .26, (-1, 0, 0), seed=3, nail=False, texel=.6, coat=CREAM)
    for s in (0,): P_(board('screen', rounded(3.0, 1.35, .30, 3), -.06, .10, .05, T_(-4.16, 0, 4.55) @ R_('Z', -90) @ R_('X', -3)), lambda P, N: mx(mx(fill(P, '#7fd0f4'), '#d9f6ff', (np.abs((P[:, 1] + P[:, 2] * .8 + 9) % 1.9 - .9) < .22) * .9), '#4a3f8a', (np.maximum(np.abs(P[:, 1]) / 1.5, np.abs(P[:, 2] - 4.55) / .67) > .92) * 1.), texel=.7, nocull=True)
    # porthole with the night-shift hen
    P_(lathe('port', [(.40, .0), (.70, .0), (.72, .10), (.64, .16), (.54, .12), (0, .10)], 15, T_(-2.72, -2.06, 4.02) @ R_('X', 90)), portpaint(-2.72, 4.02, .54), texel=1.3, nocull=True)
    # hatch: shelf, props, striped flap with the crack hem
    plank('shelf', (-2.05, -2.55, 2.86), (3.80, -2.55, 2.80), 1.25, .32, seed=12, nail=False, ch=.08, col='#e2a862', dark='#b87a42', texel=1.)
    for x in (-1.5, 3.2): plank('brk', (x, -2.0, 1.95), (x, -2.85, 2.72), .30, .24, (1, 0, 0), seed=int(x * 3 + 20), nail=False, texel=.5, end=False)
    hx = 14; hr = np.random.default_rng(4).uniform(.6, 1.2, hx + 1)
    def flap(u, v):
        j = int(round(v * 4)); i = int(round(u * hx)); x = .85 + (u - .5) * 6.1; y = [-1.85, -2.9, -3.9, -4.0, -4.04][j]; z = [5.30, 5.66, 5.78, 5.52, 5.52][j] + .05 * math.sin(u * 7); return (x, y, z - (0 if j < 4 else .22 + (.26 * hr[i] if i % 2 else -.10 * hr[i])))
    P_(sheet('flap', flap, hx, 4, .09, .4), lambda P, N: mx(mx(soft(P, np.where((np.floor((P[:, 0] - .85) / 6.1 * hx / 2 + 50).astype(int) % 2 == 0)[:, None], fill(P, TEAL), fill(P, CREAM)), 3, .6, .06), '#4a3f8a', (N[:, 2] < -.2) * .45), '#ffffff', (np.abs(P[:, 2] - 5.45) < .025) * (P[:, 1] < -3.8) * .6), texel=.90, ao=.8, flat=False, hisub=0)
    for x in (-1.95, 3.65): P_(tube('prop', [(x, -2.12, 3.6), (x, -3.75, 5.55)], .085, 6, 1)[0], metal(), flat=False, texel=.5, nocull=True)
    # eggs drying inside
    plank('inshelf', (-1.7, -.55, 3.72), (3.4, -.55, 3.72), .7, .14, seed=15, nail=False, texel=.5, end=False)
    PAL = [('zig', '#ff5a7a', '#ffd23a', '#ffffff'), ('swirl', '#2f8df0', '#aeeaff', '#ffffff'), ('flame', '#ffd23a', '#ff7a1c', '#e8283c'), ('star', '#2c2a7e', '#8a4be0', '#ffffff'), ('rain', CREAM, CREAM, CREAM), ('dots', '#3cc65a', '#fff0d2', '#ff8a1e')]
    for i, (x, k) in enumerate(((-1.0, 5), (.1, 1), (1.2, 0), (2.3, 3))): P_(egg('ie%d' % i, (x, -.60, 4.20), .42, 9, 6), eggpaint(PAL[k][0], (x, -.60, 4.20), .42, *PAL[k][1:]), flat=False, texel=.7, hisub=1, ao=.35, lit=.3)
    # roof rack: the giants
    for y in (-.55, .95): plank('rk', (-3.1, y, 6.30), (4.15, y, 6.34), .26, .26, seed=int(y * 5 + 40), nail=False, texel=.5)
    for x in (-2.7, .55, 3.8): plank('rkl', (x, -.75, 6.02), (x + .02, 1.2, 6.04), .30, .36, seed=int(x * 4 + 60), nail=False, texel=.4)
    for i, x in enumerate((-2.35, -.85, .62, 2.12, 3.55)):
        R = (.86, .92, 1.0, .90, .84)[i]; C = (x, .20, 6.24 + R * .98); k = (0, 1, 4, 3, 2)[i]; P_(egg('eg%d' % i, C, R, 13, 8, Euler((0, (-.10, .06, -.03, .10, -.08)[i], 0))), eggpaint(PAL[k][0], C, R, *PAL[k][1:]), flat=False, texel=.9, hisub=1)
        P_(lathe('cup%d' % i, [(R * .55, 6.26), (R * .76, 6.54), (R * .64, 6.54)], 9, T_(x, .20, 0)), straw(4), texel=.5)
    signboard('bsign', 'TRAIL PAINT',     .85, -2.16, 6.34, 6.4, 1.42, .66, tilt=1.4, seed=9, face='#e83a5c', col='#fff6e2', shade='#6e1440', edge=CREAM, arch=.14)
    # paint pots
    for i, (x, c) in enumerate(((-1.35, RAIN[0]), (-.42, RAIN[4]), (2.95, RAIN[2]))): pot('pot%d' % i, (x, -2.62, 3.01), .36, .58, c)
    pot('big', (-4.35, -2.95, 0), .66, 1.05, RAIN[5]); P_(lathe('puddle', [(0, .05), (.75, .05), (.95, .0)], 14, T_(-3.55, -3.35, 0) @ Matrix.Diagonal((1.25, .75, 1, 1)), wob=lambda a, i: 1 + .16 * math.sin(3 * a) + .1 * math.sin(5 * a + 1)), lambda P, N: mx(fill(P, RAIN[5]), '#c9a6ff', (np.hypot((P[:, 0] + 3.8) / 1.6, P[:, 1] + 3.2) < .16) * .8), flat=False, texel=.5)
    b, Q = tube('brush', [(1.55, -2.66, 2.98), (1.75, -2.68, 3.55), (2.10, -2.72, 4.45)], [.16, .10, .075], 7, 2); P_(b, lambda P, N: mx(mx(mx(fill(P, '#c98a4b'), '#dfe5ff', (P[:, 2] < 3.62) * 1.), '#5b3a6e', (P[:, 2] < 3.42) * 1.), RAIN[3], (P[:, 2] < 3.22) * 1.), flat=False, texel=.6, nocull=True)
    # wheels: three tyres left, the fourth corner stands on a bale
    M = T_(-3.05, -1.75, 1.0) @ R_('X', 90); pr = [(.52, .42), (.80, .46), (.98, .36), (1.02, .22), (1.02, -.1), (.52, -.1)]
    P_(lathe('tyre', pr, 18, M), lambda P, N: mx(mx(soft(P, fill(P, '#4b4468'), 3, 1.5, .1), '#7b739c', (np.abs(np.hypot(P[:, 0] + 3.05, P[:, 2] - 1.) - .84) < .03) * (N[:, 1] < -.4) * 1.), '#a87a4e', (P[:, 2] < .35 + .15 * np.sin(P[:, 0] * 9)) * .6), flat=False, clones=[Matrix.Scale(-1, 4, (0, 1, 0))], texel=.8)
    P_(lathe('cap', [(.60, .30), (.56, .38), (.46, .30), (.30, .34), (.22, .48), (0, .52)], 16, M), lambda P, N: mx(enamel(CREAM, 2, '#d9a07c')(P, N), CORAL, (np.hypot(P[:, 0] + 3.05, P[:, 2] - 1.) < .27) * 1.), flat=False, texel=.9, clones=[Matrix.Scale(-1, 4, (0, 1, 0))])
    arch_ = [(-3.05 + math.cos(a) * 1.28, -2.02 - .03 * math.sin(a), 1.02 + math.sin(a) * 1.28) for a in np.linspace(math.pi * 1.0, 0, 7)]; P_(tube('arch', arch_, .17, 6, 1)[0], enamel(CORAL, 3), flat=False, texel=.6, clones=[Matrix.Scale(-1, 4, (0, 1, 0))])
    P_(blob('bale', lambda a, v: (3.35 + (v - .5) * 1.75 * 1.0, math.copysign(abs(math.cos(a)) ** .42, math.cos(a)) * 2.0 * (.95 if v in (0, 1) else 1), .68 + math.copysign(abs(math.sin(a)) ** .42, math.sin(a)) * .72 * (.95 if v in (0, 1) else 1)), 16, 5, (False, False)), straw(9), flat=False, texel=.6, ao=.45, lit=.4)
    for x in (2.95, 3.75): P_(tube('tw', [(x, math.copysign(abs(math.cos(a)) ** .42, math.cos(a)) * 2.03, .68 + math.copysign(abs(math.sin(a)) ** .42, math.sin(a)) * .74) for a in np.linspace(.2, .2 + 2 * math.pi, 13)[:-1]], .05, 5, 1, closed=True)[0], CORAL, flat=False, texel=.4, hisub=0)
    # the booster: a milk churn, some fins, great optimism
    B = T_(4.95, -.15, 3.0) @ R_('Y', 90); P_(lathe('boost', [(.0, -.6), (.95, -.5), (1.0, -.38), (1.0, .55), (.95, .66), (.62, .86), (.50, .95), (.56, 1.05), (.95, 1.50), (.86, 1.50), (.40, 1.05), (0, 1.0)], 18, B), lambda P, N: mx(mx(mx(metal('#cdd6f2', '#6876b4', 5)(P, N), '#5d5a92', (np.abs(P[:, 0] - 4.70) < .05) * .8), '#4a3558', ss(6.05, 6.45, P[:, 0]) * .75), '#ff8a1e', (P[:, 0] > 5.9) * (np.hypot(P[:, 1] + .15, P[:, 2] - 3) < .55) * 1.), flat=False, texel=.8)
    for k in range(3):
        an = math.radians((90, -30, 210)[k]); fM = B @ R_('Z', (180, 60, -60)[k]); fo = board('fin', [(.80, -.45), (1.45, .0), (2.05, 1.10), (1.95, 1.55), (.80, .80)], -.11, .11, .04, None); xf(fo.data, fM); P_(fo, enamel(CORAL, 3, '#9e1c38'), texel=.6)
def portpaint(cx, cz, R):
    def f(P, N):
        x, z = (P[:, 0] - cx) / R, (P[:, 2] - cz) / R; r = np.hypot(x, z); c = metal(STEEL, STEEL2, 4)(P, N); g_ = (r < 1.) * (N[:, 1] < -.5); c = mx(c, '#ffe08a', g_ * 1.); c = mx(c, '#ffc04a', g_ * ss(-.2, -1., z)); h = np.minimum(np.hypot((x - .12) / .42, (z + .75) / .62), np.hypot((x + .02) / .30, (z + .02) / .30)); c = mx(c, '#4a2a5e', g_ * (h < 1)); beak = (x < -.25) * (x > -.62) * (np.abs(z + .02) < .16 * (1 + (x + .25) / .37)); c = mx(c, '#ff7a1c', g_ * beak)
        for qx, qz in ((-.10, .32), (.05, .40), (.18, .30)): c = mx(c, CORAL, g_ * (np.hypot(x - qx, z - qz) < .12))
        c = mx(c, '#ffffff', g_ * (np.hypot(x + .10, z - .06) < .065)); 
        for k in range(8): a = k * math.pi / 4 + .39; c = mx(c, '#4a4684', (np.hypot(x - 1.17 * math.cos(a), z - 1.17 * math.sin(a)) < .085) * 1.)
        return c
    return f
def pot(name, p, r, h, col):
    P_(lathe(name, [(r * .90, 0), (r, .04), (r, h * .94), (r * 1.07, h), (r * .95, h), (r * .92, h * .90), (0, h * .90)], 11, T_(*p)), lambda P, N: (lambda a, z, R: mx(mx(metal('#dfe5ff', STEEL2, 3)(P, N), CREAM, (z > h * .22) * (z < h * .66) * 1.), col, np.maximum((z > h * (.80 - .30 * np.abs(np.sin(a * 2.5 + 1)) * (np.sin(a * 5) > -.2))) * 1., (z > h * .3) * (z < h * .58) * (np.hypot((a + 1.57) * R, (z - h * .44)) < h * .13))))(np.arctan2(P[:, 1] - p[1], P[:, 0] - p[0]), P[:, 2] - p[2], r), texel=.8, flat=False)

# ################################################################# NEXT-BAR STAND: hay cart with two pitchforks to hold the prize
def barstand():
    r = np.random.default_rng(5)
    for i, y in enumerate((-1.18, -.40, .40, 1.18)): plank('deck%d' % i, (-3.75 + r.uniform(-.12, .12), y, 1.42), (3.75 + r.uniform(-.12, .12), y, 1.42 + r.uniform(-.03, .03)), .74, .26, seed=10 + i, ch=.06, texel=.9, bow=-.03, n=1)
    for x in (-2.4, 2.4): plank('und', (x, -1.45, 1.16), (x, 1.45, 1.16), .36, .30, seed=int(x + 20), nail=False, texel=.5, end=False)
    plank('axle', (0, -1.7, .98), (0, 1.7, .98), .30, .30, seed=30, nail=False, texel=.4)
    cartwheel('bw', T_(0, -1.78, 1.12) @ R_('X', 90), 1.12, [R_('Z', 180)], col=TEAL, texel=.9)
    for x in (-3.3, 3.3): plank('leg%d' % x, (x, -.95, 1.25), (x * 1.05, -1.0, 0), .40, .36, (0, -1, 0), seed=int(x * 3 + 40), nail=False, texel=.5, clones=[Matrix.Scale(-1, 4, (0, 1, 0))])
    # sides: two crooked rails with a crack-edge board along the front, painted cream on barn red
    n = 11; z = crack(-3.72, 3.72, n, 1.86, .13, 5); o = board('skirt', [(-3.72, 1.24), (3.72, 1.20)] + z[::-1], -1.72, -1.56, .04)
    T = Text('NEXT!')
    def sk(P, N):
        x, zz_ = P[:, 0], P[:, 2]; c = soft(P, fill(P, BARN), 3, .9, .08); c = mx(c, '#e4574a', ss(.56, .7, fbm(P * V([1, 1, 7]), 4, 2)) * .4); d = zig(x, z) - zz_; return mx(c, CREAM, (d < .10) * (N[:, 1] < -.3) * 1.)
    P_(o, sk, texel=.9, clones=[R_('Z', 180)])
    # hay bed
    def hay(u, v): x = (u - .5) * 7.1; y = (v - .5) * 2.6; e = min(1, (1 - abs(2 * u - 1)) * 7) * min(1, (1 - abs(2 * v - 1)) * 3.5); return (x, y * (1 + .05 * math.sin(x * 2)), 1.62 + (.46 + .16 * math.sin(x * 1.9 + 1) + .10 * math.sin(y * 3 + x * 3)) * e ** .6)
    P_(sheet('hay', lambda u, v: hay(u, v), 14, 6, .06, .1), straw(12, 1.7, 6), flat=False, texel=.95, hisub=0, ao=.6)
    it = []
    for i in range(26):
        s = r.choice([-1, 1]); a = r.uniform(-3.3, 3.3); p = V([a, s * 1.28, 1.85]) if i < 16 else V([r.choice([-1, 1]) * 3.5, r.uniform(-1, 1), 1.85]); d = unit(V([r.uniform(-.6, .6), s * .8, r.uniform(-.7, .5)]) if i < 16 else V([np.sign(p[0]), r.uniform(-.4, .4), r.uniform(-.7, .4)])); it.append((p, p + d * r.uniform(.4, .75), .05, V([0, 0, .16])))
    P_(blades('tufts', it), lambda P, N: mx(fill(P, HAYL), HAYD, ss(.45, .6, noise(P * 4, 3)) * .7), flat=False, texel=.5, ao=.5, hisub=0, nocull=True)
    # the pitchforks: handle down through the deck, three tines bent into a cradle, rubber hose on the tips. Bar centre sits at z = 4.05
    for s, le in ((-1, .06), (1, -.04)):
        x = .98 * s; F = plank('pole', (x + le, .0, 1.3), (x, 0, 3.18), .34, .34, (0, -1, 0), seed=60 + s, nail=False, ch=.09, texel=.9, col='#dca05a')
        P_(lathe('ferr', [(.21, 2.72), (.26, 2.76), (.25, 3.14), (.17, 3.24)], 10, T_(x, 0, 0)), enamel(CORAL, 3, '#9e1c38'), texel=.8)
        t = [tube('t%d%d' % (q, g_), [(x + g_ * .10, 0, 3.10), (x + g_ * .24, q * .20, 3.40), (x + g_ * .27, q * .35, 3.75), (x + g_ * .27, q * .41, 4.15), (x + g_ * .29, q * .55, 4.62)], [.115, .115, .105, .10, .085], 6, 1)[0] for q in (-1, 1) for g_ in (-1, 1)] + [loft('seat', [(x, -.38, 3.84, .36, .10, 3), (x, -.19, 3.74, .38, .11, 3), (x, .19, 3.74, .38, .11, 3), (x, .38, 3.84, .36, .10, 3)], seg=10, sub=1, cap=(.5, .5), capn=1, ref=(0, 0, 1))]
        P_(join('tines', t), lambda P, N: mx(mx(metal('#c3cdf0', '#6470ae', 4)(P, N), '#3a3266', (np.abs(P[:, 1]) < .46) * (P[:, 2] > 3.61) * (P[:, 2] < 3.96) * 1.), YOLK, (P[:, 2] > 4.18) * 1.), flat=False, texel=.8)
    # the sign, hung on two hooks, and a price slate the game can write on
    M = signboard('nsign', 'NEXT!', 2.25, -1.98, 1.30, 2.9, 1.30, .52, tilt=-4.5, seed=12, face=INDIGO, col='#fff6e2', edge=YOLK, arch=.12)
    # tow bar with a bucket under it, because the ground is muddy
    plank('tow', (3.5, 0, 1.25), (5.0, .1, .92), .34, .30, seed=70, nail=False, texel=.6, taper=.85); pot('bucket', (4.75, .08, 0), .42, .72, TEAL)

# ################################################################# PEN-SLOT SIGN
def slotsign():
    plank('post', (-.10, .10, -.02), (.12, .10, 3.70), .50, .42, (0, -1, 0), seed=3, ch=.09, taper=.88, nail=False, bow=.05, n=2)
    plank('post2', (1.28, .14, -.02), (1.12, .12, 2.9), .36, .32, (0, -1, 0), seed=5, ch=.07, taper=.88, nail=False, texel=.7)
    r = np.random.default_rng(2); O = [(-1.72, 1.30), (-.2, 1.22), (1.65, 1.34), (1.82, 2.3), (1.68, 3.30), (.5, 3.46), (-.7, 3.38), (-1.78, 3.54), (-1.88, 2.4)]; o = board('b', O, -.30, -.04, .06, R_('Y', -2)); T1, T2 = Text('ROOM FOR'), Text('ONE MORE')
    def f(P, N):
        x, y, z = P.T; fr = N[:, 1] < -.6; c = soft(P, fill(P, '#fff0d2'), 3, .8, .05, '#ffe0a8'); c = mx(c, '#d9a56a', (np.abs((z - 1.30) / .72 % 1 - .5) > .475) * .8); c = mx(c, '#d9a56a', ss(.6, .72, fbm(np.stack([x * .8, z * 7, z * 0], 1), 4, 2)) * .35); c = mx(c, '#a8683a', (~fr) * .85)
        c = letter(c, T1, x + .02, z - 3.05 + x * .035, .33, CORAL, None, '#8a2a30', fr, d=(.03, -.04)); c = letter(c, T2, x + .02, z - 2.58 + x * .035, .33, CORAL, None, '#8a2a30', fr, d=(.03, -.04))
        # nest, one egg, and a gap with a dashed egg
        nx = (np.abs(x) < 1.22) * (z < 1.72 + .035 * np.sin(x * 9)) * (z > 1.44 + .10 * x ** 2)
        for ex, full in ((-.62, 1), (.0, 1), (.62, 0)):
            q = np.hypot((x - ex) / (.20 - .05 * (z - 1.90) / .27), (z - 1.90) / .27)
            if full: c = mx(c, '#ffb81c' if ex < 0 else '#4aa3f0', fr * (q < 1)); c = mx(c, '#ffffff', fr * (np.hypot(x - ex + .06, z - 1.99) < .045)); c = mx(c, INK, fr * (np.abs(q - 1) < .07))
            else: c = mx(c, INK, fr * (np.abs(q - 1) < .08) * ((np.arctan2(z - 1.90, x - ex) * 7 / np.pi) % 1 < .6))
        c = mx(c, '#c98a3b', fr * nx); c = mx(c, '#8f5a26', fr * nx * (np.sin(x * 26 + z * 40 * np.sign(np.sin(x * 9))) > .35)); return c
    P_(o, f, texel=2.0)
    for i, (x, z) in enumerate(((-1.60, 3.28), (1.48, 3.10), (-1.52, 1.52), (1.50, 1.54))): P_(lathe('bolt%d' % i, [(.13, 0), (.12, .06), (.06, .10), (0, .105)], 10, T_(x, -.29, z) @ R_('X', 90)), metal(STEEL, STEEL2, i), texel=.6, nocull=True)
    P_(join('rope', [tube('rp%d' % k, [(-.02 + math.cos(a) * .32, .10 + math.sin(a) * .29, 1.10 + k * .10 + .02 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]], .058, 5, 1, closed=True)[0] for k in (0, 1)]), lambda P, N: mx(fill(P, '#f0cf96'), '#a8703c', (np.sin(P[:, 0] * 40 + P[:, 2] * 40 + P[:, 1] * 30) > .3) * .7), flat=False, texel=.6, hisub=0)
    it = [((.0 + math.cos(a) * .3, .1 + math.sin(a) * .28, -.02), (.0 + math.cos(a) * .62, .1 + math.sin(a) * .55, .55 + .2 * math.sin(a * 3)), .07, (0, 0, .12)) for a in np.linspace(0, 6, 9)] + [((1.28 + math.cos(a) * .2, .1 + math.sin(a) * .2, -.02), (1.28 + math.cos(a) * .45, .1 + math.sin(a) * .4, .4), .06, (0, 0, .1)) for a in np.linspace(0, 5.5, 6)]
    P_(blades('gr', it), lambda P, N: mx(fill(P, GRASS2), '#9be04c', ss(.1, .5, P[:, 2])), flat=False, texel=.6, hisub=0, ao=.6, nocull=True)
    P_(egg('top', (.12, .10, 4.02), .36, 12, 8), eggpaint('zig', (.12, .10, 4.02), .36, '#fff0d2', CORAL, TEAL), flat=False, texel=1.)

# ################################################################# COOP CONTROL: mission control on stilts
def coop():
    r = np.random.default_rng(7)
    for i, (x, y) in enumerate(((-1.95, -1.5), (1.95, -1.5), (-1.95, 1.5), (1.95, 1.5))): plank('st%d' % i, (x * 1.12, y * 1.1, 0), (x, y, 1.75), .58, .54, (0, -1, 0), seed=i, ch=.09, nail=False, texel=.6)
    O = [(-2.55, 1.45), (2.55, 1.45), (2.36, 4.15), (0.06, 6.10), (-2.40, 4.25)]; o = board('house', O, -1.95, 1.95, .10); DX, DZ = -.92, 2.72
    def wall(P, N):
        x, y, z = P.T; s = np.where(np.abs(N[:, 0]) > .6, y, x); k = np.floor(s / .62 + .5); h = _h(np.stack([k, k * 0, k * 0], 1).astype(np.int64), 3); c = soft(P, fill(P, BARN), 3, .7, .08); c = c * (1 + (h - .5) * .18)[:, None]; c = mx(c, '#e4574a', ss(.56, .70, fbm(np.stack([s * 7, z * .8, y * 0], 1), 4, 2)) * .45); c = mx(c, '#6e1c30', (1 - ss(.012, .03, np.abs((s / .62 + .5) % 1 - .5) * -1 * .62 + .31)) * .9)
        n = fbm(np.stack([s * 3.2, z * 1.3, k * 3], 1), 9, 3); c = mx(c, WOOD, ss(.655, .665, n)); return mx(c, '#6e1c30', (1 - ss(1.4, 2.3, z)) * .45)
    P_(o, wall, texel=.80)
    # cream corner boards and gable trim
    for i, (a, b) in enumerate((((-2.50, -2.0, 1.5), (-2.33, -2.0, 4.25)), ((2.50, -2.0, 1.5), (2.30, -2.0, 4.15)))): plank('cn%d' % i, a, b, .40, .20, (0, -1, 0), coat=CREAM, seed=20 + i, wear=.36, texel=.7)
    plank('sill', (-2.75, -2.05, 1.46), (2.72, -2.05, 1.42), .42, .30, (0, -1, 0), coat=CREAM, seed=25, wear=.38, texel=.7)
    # roof: overlapping boards, one swapped for a road sign, one for tin
    cols = ['#3b4fc0', '#3444ab', '#4358cc', '#3b4fc0']; e = [(2.36, 4.15), (.06, 6.10), (-2.40, 4.25)]
    for sd in (0, 1):
        A, Bp = (V(e[0]), V(e[1])) if sd == 0 else (V(e[2]), V(e[1])); d = unit(Bp - A); nn = V([-d[1], d[0]]) * (-1 if sd == 0 else 1); nn = nn if nn[1] > 0 else -nn; LL = np.linalg.norm(Bp - A) + .85
        for k in range(4):
            t = -.75 + LL * (k + .5) / 4; p = A + d * t + nn * (.17 + .03 * (k % 2)); ty = r.uniform(-.10, .10); q = V([d[0], 0, d[1]]) ; nrm = V([nn[0], 0, nn[1]]) + q * -.13; sp = (sd, k) == (0, 1)
            plank('rf%d%d' % (sd, k), (p[0], -2.62 + ty, p[1]), (p[0], 2.55 + ty, p[1]), LL / 4 + .22, .20, tuple(nrm), coat=cols[(k + sd) % 4] if not sp else YOLK, seed=30 + sd * 8 + k, wear=.33, texel=.72, ch=.06, nail=sp)
    plank('ridge', (.06, -2.72, 6.42), (.06, 2.62, 6.38), .55, .30, coat=CREAM, seed=50, wear=.36, texel=.6, ch=.10)
    # egg-shaped door, straw, ramp
    door = [(DX + math.cos(a) * (.80 - .10 * math.sin(a)), DZ + math.sin(a) * 1.02) for a in np.linspace(0, 2 * math.pi, 19)[:-1]]; ring = [(DX + math.cos(a) * (.80 - .10 * math.sin(a)) * 1.0, -2.05, DZ + math.sin(a) * 1.02) for a in np.linspace(0, 2 * math.pi, 19)[:-1]]
    P_(board('hole', door, -2.03, -1.9, .02), lambda P, N: mx(fill(P, '#3a2358'), '#ffb648', (1 - ss(.0, 1.1, np.hypot(P[:, 0] - DX - .1, P[:, 2] - DZ + .9))) * .75), texel=.7, ao=.4)
    P_(tube('frame', ring, .15, 7, 1, closed=True)[0], enamel(CREAM, 4, '#d9a07c'), flat=False, texel=.8)
    P_(blades('dstraw', [(V([DX + x, -2.0, DZ - .92]), V([DX + x * 1.4 + r.uniform(-.1, .1), -2.45 - r.uniform(0, .25), DZ - 1.0 + r.uniform(-.15, .25)]), .055, (0, 0, .1)) for x in np.linspace(-.5, .5, 9)]), lambda P, N: mx(fill(P, HAYL), HAYD, ss(.45, .6, noise(P * 4, 3)) * .7), flat=False, texel=.5, hisub=0, ao=.5, nocull=True)
    RA, RB_ = V([DX, -2.05, 1.62]), V([DX - .25, -4.35, .08]); plank('ramp', RA, RB_, 1.35, .20, seed=60, texel=.85, ch=.05)
    for k in range(4): q = RA + (RB_ - RA) * (.18 + .21 * k); plank('cl%d' % k, q + V([-.62, -.05, .12]), q + V([.62, -.05, .14]), .17, .13, (0, -.5, .8), seed=65 + k, nail=False, texel=.5, coat=YOLK, end=False)
    # porthole with someone on shift, sign, nest boxes, aerials
    P_(lathe('port', [(.40, .0), (.74, .0), (.76, .10), (.68, .17), (.57, .12), (0, .10)], 15, T_(1.22, -1.95, 3.35) @ R_('X', 90)), portpaint(1.22, 3.35, .57), texel=1.3, nocull=True)
    signboard('csign', '', .06, -2.42, 4.78, 3.55, 1.22, .3, tilt=2.2, seed=14, arch=.22, lines=[('COOP', .42, .27), ('CONTROL', .36, -.26)], texel=1.9)
    nb = blob('nestbox', lambda a, v: (2.42 + .62 + [-.6, -.55, .5, .58][int(v * 3 + .01)], math.copysign(abs(math.cos(a)) ** .35, math.cos(a)) * 1.35, 2.55 + math.copysign(abs(math.sin(a)) ** .35, math.sin(a)) * (.62 - .10 * v)), 16, 3, (False, False)); P_(nb, lambda P, N: mx(soft(P, fill(P, '#e0a45a'), 3, 1, .1), WOOD2, ((np.abs((P[:, 2] * 2.4) % 1 - .5) > .455) * .8 + ss(.55, .7, fbm(P * V([1, 1, 7]), 3, 2)) * .4).clip(0, 1)), texel=.6)
    plank('nblid', (2.95, -1.55, 3.28), (2.95, 1.55, 3.24), 1.55, .18, (.35, 0, 1), coat='#3b4fc0', seed=70, texel=.6, wear=.33)
    dish_node((.35, .55, 6.55)); P_(tube('aer', [(-1.35, .9, 5.1), (-1.42, .9, 6.6), (-1.36, .9, 7.35)], [.085, .07, .06], 6, 1)[0], metal(), flat=False, texel=.4, nocull=True)
    for k, (z, L) in enumerate(((6.55, .52), (6.95, .36))): P_(tube('ab%d' % k, [(-1.40 - L, .9, z + .03), (-1.40 + L, .9, z - .03)], .055, 6, 1)[0], metal(), flat=False, texel=.4, nocull=True)
    P_(egg('aeb', (-1.36, .9, 7.48), .17, 10, 7), enamel(CORAL, 1), flat=False, texel=.7, nocull=True)
def dish_node(p):
    P_(lathe('dbase', [(.34, -.25), (.36, .0), (.20, .12), (.16, .45)], 12, T_(*p)), metal(STEEL2, '#4d4a7c', 2), texel=.5); node(ASSET + '__dish', (p[0], p[1], p[2] + .45)); dish('dish', T_(p[0], p[1], p[2] + .62) @ R_('X', 48), 1.0); main_node()

# ################################################################# POND: the splashdown zone
def pondrim():
    A, B = 4.35, 3.35; r = np.random.default_rng(11)
    def bank(a, v):
        k = [.80, .97, 1.10, 1.22][int(v * 3 + .01)]; w = 1 + (.03 * math.sin(3 * a + 1) + .02 * math.sin(5 * a) + .035 * (1 if int(round(a / (2 * math.pi) * 40)) % 2 else -1) * (v > .9)); return (math.cos(a) * A * k * w, math.sin(a) * B * k * w, [-.02, .26, .24, -.02][int(v * 3 + .01)])
    P_(lathe_like('bank', bank, 40, 3), lambda P, N: (lambda q: mx(mx(soft(P, fill(P, '#e0b06a'), 3, 1, .08), '#f4d294', ss(.60, .7, fbm(P * 2.5, 4, 2)) * .6), '#9a6a45', (1 - ss(.86, .98, q)) * .7))(np.hypot(P[:, 0] / A, P[:, 1] / B)), flat=False, texel=.5, ao=.6, hisub=0)
    # five hand-shaped stones, used round and round at different angles and sizes
    shapes = [((.74, .56, .56), 1), ((.98, .66, .50), 2), ((.64, .58, .78), 3), ((.86, .56, .64), 4), ((.50, .46, .42), 5)]; place = [[] for _ in shapes]; a = .15; k = 0
    while a < 2 * math.pi + .02:
        i = [1, 0, 3, 4, 2, 0, 1, 4, 3][k % 9]; L = shapes[i][0][0]; rad = math.hypot(A * math.sin(a), B * math.cos(a)); s = r.uniform(.92, 1.14)
        if not (-1.90 < a - 2 * math.pi * (a > math.pi) < -1.24): t = math.atan2(B * math.cos(a), -A * math.sin(a)); place[i].append(T_(math.cos(a) * A * 1.05, math.sin(a) * B * 1.05, .16) @ R_('Z', math.degrees(t) + r.choice([0, 180]) + r.uniform(-9, 9)) @ S_(s))
        a += (L * 2 * s * .90) / rad; k += 1
    for i, ((x, y, z), sd) in enumerate(shapes):
        if not place[i]: continue
        o = rock('stone%d' % i, (x, y, z), sd); M = place[i][0]; xf(o.data, M); I = M.inverted(); P_(o, stonep(sd), flat=False, clones=[m @ I for m in place[i][1:]], texel=.9, lit=.7)
    # diving board on two logs, with a towel
    F = plank('dive', (.0, -4.85, .62), (.10, -1.55, .95), 1.15, .20, seed=5, ch=.05, coat='#4aa3f0', wear=.38, n=2, bow=.06); P_(board('towel', rounded(1.32, .85, .1, 2), -.06, .05, .02, T_(.02, -4.05, .84) @ R_('X', -84.5)), lambda P, N: mx(fill(P, CREAM), CORAL, (np.abs((P[:, 1] * 3.6) % 1 - .5) < .25) * 1.), texel=.8, nocull=True)
    for k, y in enumerate((-4.35, -3.35)): P_(loft('log%d' % k, [(-.85, y, .30, .27, .27, 2.2), (.0, y, .33, .30, .30, 2.2), (.90, y, .31, .27, .27, 2.2)], seg=10, sub=1, cap=(.1, .1), capn=1, ref=(0, 0, 1)), lambda P, N: mx(mx(fill(P, '#a8683a'), '#6e4630', ss(.5, .62, fbm(P * V([1, 7, 7]), 3, 2)) * .7), WOODL, (np.abs(N[:, 0]) > .6) * 1.), flat=False, texel=.6)
    # cattails
    for sgn, (cx, cy) in ((0, (-3.65, 2.05)), (1, (3.35, 2.35))):
        g_ = np.random.default_rng(30 + sgn); st = [((cx + g_.uniform(-.45, .45), cy + g_.uniform(-.35, .35), .1), g_.uniform(1.7, 2.9)) for _ in range(4)]; tb, hd = [], []
        for (p, h) in st: q = V(p) + V([g_.uniform(-.25, .25), g_.uniform(-.1, .1), h]); tb.append(tube('s', [p, (V(p) + q) / 2 + V([.05, 0, 0]), q], .05, 5, 1)[0]); hd.append(loft('h', [(*(q - V([0, 0, .55])), .13, .13, 2), (*(q - V([0, 0, .30])), .16, .16, 2), (*(q - V([0, 0, .05])), .13, .13, 2)], seg=8, sub=1, cap=(.7, .7), capn=1))
        P_(join('stems', tb), '#5aa83a', flat=False, texel=.4, nocull=True, hisub=0); P_(join('heads', hd), lambda P, N: mx(fill(P, '#8f4f30'), '#c07a44', ss(-.2, .8, N[:, 2] - N[:, 0]) * .6), flat=False, texel=.7, nocull=True)
        P_(blades('reed', [((cx + g_.uniform(-.6, .6), cy + g_.uniform(-.4, .4), .1), (cx + g_.uniform(-1.2, 1.2), cy + g_.uniform(-.7, .7), g_.uniform(1.0, 1.9)), .09, (0, 0, .35)) for _ in range(9)]), lambda P, N: mx(fill(P, '#3f9a35'), '#a8e052', ss(.3, 1.6, P[:, 2])), flat=False, texel=.5, hisub=0, nocull=True)
    # life ring on a stake
    P_(tube('ring', [(3.55 + math.cos(a) * .52, -2.42, 1.0 + math.sin(a) * .52) for a in np.linspace(0, 2 * math.pi, 17)[:-1]], .19, 7, 1, closed=True)[0], lambda P, N: mx(fill(P, '#fff6e6'), CORAL, (((np.arctan2(P[:, 2] - 1., P[:, 0] - 3.55) / (np.pi / 2)) % 1) < .46) * 1.), flat=False, texel=.8); plank('stake', (3.60, -2.15, 0), (3.52, -2.12, 1.85), .30, .28, (0, -1, 0), seed=77, nail=False, texel=.6, ch=.07)
    # water, as its own node so the game can swap or animate it
    node('pondrim__water', (0, 0, .14))
    def water(P, N):
        q = np.hypot(P[:, 0] / A, P[:, 1] / B); a = np.arctan2(P[:, 1], P[:, 0]); c = mx(fill(P, '#2fa7e6'), '#1f7fd0', 1 - ss(.0, .62, q + .05 * np.sin(a * 3))); c = mx(c, '#62d3f2', ss(.62, .66, q + .035 * np.sin(a * 5 + 1))); c = mx(c, '#ffffff', (np.abs(q - .865 + .025 * np.sin(a * 7)) < .022) * .9)
        for wx, wy, w in ((-1.2, .5, 1.1), (1.0, 1.2, .8), (.8, -.9, .9), (-1.6, -1.2, .6)): c = mx(c, '#d8f7ff', (np.abs(P[:, 1] - wy - .06 * np.sin(P[:, 0] * 5)) < .045 * (1 - ((P[:, 0] - wx) / w) ** 2).clip(0)) * .9)
        return c
    o = blob('water', lambda a, v: (math.cos(a) * A * .96, math.sin(a) * B * .96, .14 - .02 * v), 32, 1, (False, False)); P_(o, water, texel=.6, ao=.5)
    pads = []
    for x, y, s, ro in ((-1.9, 1.3, .62, .4), (-2.7, .55, .45, 2.0), (2.1, .9, .55, 4.2)):
        P_(board('pad', [(math.cos(t) * s, math.sin(t) * s) for t in np.linspace(.28, 2 * math.pi - .28, 11)] + [(s * .12, 0)], -.05, .02, .02, T_(x, y, .15) @ R_('Z', math.degrees(ro)) @ R_('X', -90)), lambda P, N, x=x, y=y, s=s: mx(mx(fill(P, '#4bb045'), '#8fdc54', 1 - ss(.2, .9, np.hypot(P[:, 0] - x, P[:, 1] - y) / s)), '#2f8a3a', (np.abs((np.arctan2(P[:, 1] - y, P[:, 0] - x) * 9 / (2 * np.pi)) % 1 - .5) < .05) * .7), texel=.7, nocull=True)
    main_node()
def lathe_like(name, fn, nu, nv): return blob(name, fn, nu, nv, (False, False))
def rock(name, s, seed, tri_=104):
    """Boulder: planed off by a few big cuts, so it reads as stone and not as a ball."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); o = bpy.context.object; o.name = name; g_ = np.random.default_rng(seed); me = o.data; P = V([v.co for v in me.vertices])
    for _ in range(11): n = unit(g_.normal(size=3) * V([1, 1, .8])); d = g_.uniform(.70, .86); P = P - np.maximum(P @ n - d, 0)[:, None] * n * .92
    P = P * (1 + .06 * (fbm(P * 1.6, seed, 2) - .5)[:, None] * 2) * V(s); P[:, 2] = np.where(P[:, 2] < 0, P[:, 2] * .8, P[:, 2]); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.update(); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tri_ / tris(o); apply_mods(o); smooth(o); uv_smart(o); return o
def uv_smart(o):
    for l in list(o.data.uv_layers): o.data.uv_layers.remove(l)
def stonep(seed, col='#b9b1d6', dark='#7f76ae', moss=True):
    def f(P, N):
        c = soft(P, fill(P, col), seed, 1.0, .10, '#d8cbe6'); c = mx(c, dark, ss(.55, .67, fbm(P * 2.2, seed, 3)) * .55); c = mx(c, '#efe9ff', ss(.35, .95, N[:, 2]) * .45); c = mx(c, dark, (1 - ss(.0, .35, P[:, 2])) * .5); return mx(c, '#6fbf45', ss(.66, .69, fbm(P * 1.5, seed + 4, 3) + .13 * N[:, 2]) * (N[:, 2] > .3) * .95) if moss else c
    return f

# ################################################################# CHAMPION ROCK: a boulder the hens carved into a podium
def champrock():
    seg = 26; g_ = np.random.default_rng(4); w1, w2 = g_.uniform(-.06, .06, seg), g_.uniform(-.05, .05, seg)
    prof = [(3.95, -.05), (3.90, .55), (3.55, 1.05), (3.05, 1.18), (2.98, 1.30), (3.02, 2.10), (2.86, 2.72)]
    def f(a, v): i = int(round(v * 6)); r, z = prof[i]; k = int(round(a / (2 * math.pi) * seg)) % seg; q = 1 + (w1[k] if i < 4 else w2[k]) + .035 * math.sin(3 * a + 1 + i * .3); return (math.cos(a) * r * q * 1.04, math.sin(a) * r * q * .90, z + .06 * math.sin(a * 4 + i))
    P_(blob('rock', f, seg, 6, (False, False)), rockp, flat=False, texel=.75, hisub=2, fold=None)
    # turf cap with a dripping edge
    dl = g_.uniform(.15, .75, seg)
    def cap(a, v): j = int(round(v * 4)); k = int(round(a / (2 * math.pi) * seg)) % seg; r = [0, 2.35, 2.92, 3.02, 2.90][j]; z = [3.02, 3.02, 2.90, 2.72, 2.62 - dl[k] * .7][j]; q = 1 + w2[k] * (j > 1) + .02 * math.sin(3 * a + 2); return (math.cos(a) * r * q * 1.04, math.sin(a) * r * q * .90, z)
    P_(blob('turf', cap, seg, 4, (True, False)), lambda P, N: mx(mx(mx(soft(P, fill(P, GRASS), 3, .8, .07), '#8edb4c', ss(.5, .62, fbm(P * 3, 5, 2)) * .5), '#3f9a35', (1 - ss(2.2, 2.85, P[:, 2])) * .7), '#a8683a', 0 * P[:, 2]), flat=False, texel=.8)
    # worn egg-shaped deck where the champion stands
    P_(lathe('deck', [(0, 3.13), (1.70, 3.13), (1.84, 3.08), (1.88, 2.95)], 22, T_() @ Matrix.Diagonal((1.12, .92, 1, 1))), deckp, texel=.9)
    P_(egg('stud', (0, 0, 0), .2, 8, 5), CREAM, flat=False, texel=.4, clones=[]) if 0 else None
    # steps, boulders at the foot
    for k, (x, y, z, w, d, h) in enumerate(((-1.75, -3.75, .30, 1.9, 1.15, .62), (-1.55, -3.05, .95, 1.7, 1.1, .62), (-1.30, -2.65, 1.62, 1.55, 1.1, .75), (-1.1, -2.30, 2.28, 1.4, 1.0, .72))): plank('step%d' % k, (x - w / 2, y, z), (x + w / 2, y + .03, z + .03), d, h, seed=k, texel=.7, ch=.10, nail=False, grain=0, coat=stonec, wear=.0)
    for k, (p, s, sd, ro) in enumerate((((3.45, -2.35, .35), (1.05, .85, .80), 6, 20), ((-3.55, -2.0, .28), (.85, .75, .62), 7, 70), ((2.35, -3.05, .18), (.55, .5, .42), 5, 0), ((3.3, 2.2, .4), (1.2, .9, .85), 8, 40))): o = rock('bd%d' % k, s, sd, 130); xf(o.data, T_(*p) @ R_('Z', ro)); P_(o, stonep(sd), flat=False, texel=.75)
    # winner's plaque: a big painted egg with a 1, bolted on, with laurel made of hay
    C = (1.05, -2.98, 1.62); PM = T_(*C) @ R_('Z', 11) @ R_('X', -9); IM = np.array(PM.inverted()); o = board('plaque', [(math.cos(a) * (.88 - .14 * math.sin(a)), math.sin(a) * 1.10) for a in np.linspace(0, 2 * math.pi, 21)[:-1]], -.20, .15, .08, PM); T1 = Text('1')
    def pq(P, N):
        Q = (np.c_[P, np.ones(len(P))] @ IM.T)[:, :3]; x, z = Q[:, 0], Q[:, 2]; q = np.hypot(x / (.88 - .14 * z / 1.1), z / 1.10); c = mx(soft(P, fill(P, '#ffc42a'), 3, 1, .05), '#ffe27a', ss(-.6, .9, z) * .6); fr = q < .93; c = mx(c, '#d97a10', (np.abs(q - .84) < .025) * 1.); c = mx(c, '#d97a10', (q > .97) * .7); return letter(c, T1, x, z + .02, .95, '#fff8e6', None, '#c2500f', fr * 1., d=(.07, -.08))
    P_(o, pq, texel=1.5, nocull=True)
    lv = []
    for s in (-1, 1):
        for i in range(6): a = math.radians(-78 + 27 * i); p = V([s * math.cos(a) * .98, -.06, math.sin(a) * 1.17]); t = unit(V([-s * math.sin(a), 0, math.cos(a)]) + V([s * .55 * math.cos(a), 0, .55 * math.sin(a)])); b = ball('lf', (0, 0, 0), (.17, .08, .31), 2, 6, 4, Vector(t).to_track_quat('Z', 'Y').to_matrix()); xf(b.data, PM @ T_(*(p + t * .05))); lv.append(b)
    P_(join('laurel', lv), lambda P, N: mx(fill(P, '#3faa4a'), '#a6e25a', ss(.0, .9, N[:, 2]) * .8), flat=False, texel=.6, hisub=0, nocull=True)
    # two crooked flags made from tea towels
    for s, (x, y), c1 in ((0, (-2.55, .55), CORAL), (1, (2.62, .35), '#2f5fe0')):
        plank('fp%d' % s, (x, y, 2.5), (x + (-.18 if s == 0 else .14), y, 6.1 + .3 * s), .24, .24, seed=90 + s, nail=False, texel=.5, ch=.06); top = V([x + (-.17 if s == 0 else .13), y, 5.95 + .3 * s])
        def fl(u, v, top=top): return top + V([1.75 * u * (1 - .0 * v) + .1, .16 * math.sin(u * 5.5 + v), -1.15 * v * (1 - .22 * u) - .10 * u + (.0 if u < .99 else (.14 if int(round(v * 4)) % 2 else -.0))]) + V([-.22 if (u > .99 and int(round(v * 4)) % 2) else 0, 0, 0])
        P_(sheet('fl%d' % s, fl, 7, 4, .05, .8), lambda P, N, c1=c1, top=top: (lambda x, z: mx(mx(fill(P, c1), CREAM, (np.hypot((x - .72) / (.30 - .06 * z / .4), z / .38) < 1) * 1.), c1, (np.abs(z - .07 * (np.abs((x * 7) % 1 - .5) * 4 - 1)) < .045) * (np.hypot((x - .72) / .30, z / .38) < 1.0) * 1.))(P[:, 0] - top[0], P[:, 2] - top[2] + .55 + .07 * (P[:, 0] - top[0])), flat=False, texel=1.0, ao=.6, nocull=True, hisub=0)
        P_(egg('kn%d' % s, tuple(top + V([0, 0, .26])), .22, 10, 7), enamel(YOLK, 2, '#d9790f'), flat=False, texel=.6)
def stonec(P, N): return stonep(3, '#c6bedd', moss=False)(P, N)
def rockp(P, N):
    x, y, z = P.T; a = np.arctan2(y, x); c = soft(P, fill(P, '#b3aad4'), 5, .7, .12, '#d0c4e4'); k = (z * 1.9 + .25 * np.sin(a * 3) + .5 * noise(P * .8, 4)); c = mx(c, '#8a80b8', ss(.80, .97, k % 1) * .55); c = mx(c, '#776ca8', ss(.56, .66, fbm(P * V([1.3, 1.3, 2.4]), 6, 3)) * .5); c = mx(c, '#ece6fb', ss(.25, .8, N[:, 2]) * .5); c = mx(c, '#6b60a0', (1 - ss(.0, 1.0, z)) * .5)
    # one big eggshell crack runs round the rock, filled with cream
    q = z - 2.05 - .20 * (np.abs(((a / (2 * np.pi)) * 13) % 1 - .5) * 4 - 1) - .10 * np.sin(a * 5); c = mx(c, '#6b60a0', (np.abs(q + .05) < .10) * .8); c = mx(c, '#fff0d2', np.abs(q) < .055); return mx(c, '#6fbf45', ss(.66, .69, fbm(P * 1.1, 9, 3) + .16 * N[:, 2]) * (N[:, 2] > .25) * (z < 1.6) * .9)
def deckp(P, N): x, y = P[:, 0] / 1.12, P[:, 1] / .92; r = np.hypot(x, y); c = wood(Frame((-3, 0, 0), (3, 0, 0)), seed=5, W=4)(P, N); c = mx(c, '#6b4028', (np.abs((P[:, 1] / .52) % 1 - .5) > .465) * .9); return mx(c, YOLK, (np.abs(r - 1.60) < .07) * .95)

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

if __name__ == '__main__' and sys.argv[1:2] == ['slim']: [slim(p) for p in sys.argv[2:]]
elif __name__ == '__main__': build('shops', builders=[feedcart, bus, barstand, slotsign, coop, pondrim, champrock], dist=.9, gain=.80, shadow='#a84c7c')
