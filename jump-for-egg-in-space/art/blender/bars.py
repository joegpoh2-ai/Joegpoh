"""bars.py - the twelve weights. bars1: timber boulder iron tyre gold crystal. bars2: magma thunder moon planet star hole.
    $PY art/blender/bars.py bars1 [atlas_size] [samples]          -> art/build/bars1/{bars1.glb, atlas.png}      (bars2 the same)
    $PY art/blender/bars.py bar_gold,bar_star 512 8               -> art/build/bars_dev/... drafts of single weights
    node art/web/pack.mjs art/build/bars1/bars1.glb assets/bars1.glb art/build/bars1/atlas.png assets/bars1.webp 86
    $PY art/blender/bars.py slim assets/bars1.glb                 (16-bit UVs: keeps the file small)
The bar lies along X, the grip centre is the origin, hands go at x = -1.05 and +1.05. Blender space: Z up, front faces -Y.
Nodes: bar_<key>, child bar_<key>__glow (own material called "glow": light it with uGlow), and a few movers with their pivot in place.
The atlas alpha is a finish mask: alpha = 1 - shine / 2 (shine 0 matte, .3 satin, .5 wet gloss, over .55 polished metal). It is never see-through and may be ignored.
First part: a small shape and paint kit (self-contained). Second part: one function per weight."""
import sys, os, math, time, json, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, bmesh
import toy
from toy import *
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); FONT = os.path.join(ROOT, 'vendor', 'fonts', 'montserrat-900.woff2')
V = np.array; TAU = 2 * math.pi
CREAM, INK, STEEL, STEEL2 = '#fff0d2', '#1d1638', '#c9d3ec', '#6f7cb4'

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
def build_mesh(name, verts, faces, uvs, sm=True, out=None):
    """faces = vertex index lists, uvs = matching uv lists. Normals point outward: guessed, or given by out (one direction per face, or fn(face centre))."""
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, v))) for v in verts]; l = bm.loops.layers.uv.new('UVMap')
    for n, (f, u) in enumerate(zip(faces, uvs)):
        if len(set(f)) < 3: continue
        try: q = bm.faces.new([vs[i] for i in f])
        except ValueError: continue
        q.smooth = sm
        for lp, p in zip(q.loops, u): lp[l].uv = (float(p[0]), float(p[1]))
        if out is not None:
            q.normal_update(); d = out(V(q.calc_center_median())) if callable(out) else out[n]
            if q.normal.dot(Vector(d)) < 0: q.normal_flip()
    if out is None: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return link(me, name)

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
# ================================================================= painted text (Montserrat Black, OFL)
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
ASSET, NODE = None, None; SPECS = {}
def T_(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R_(ax, deg): return Matrix.Rotation(math.radians(deg), 4, ax)
def S_(k): return Matrix.Diagonal((k, k, k, 1))
FLIP = Matrix.Scale(-1, 4, (1, 0, 0))
def asset(name): global ASSET, NODE; ASSET = NODE = name; SPECS[name] = {}
def node(name, M=None, twin=None):
    """Following parts belong to a child node. M = its resting place; it spins about its own Z here (Y in the game). twin = name of a second node that takes the left head's copies (parts must be both=True)."""
    global NODE; NODE = name; SPECS[name] = {'M': M or Matrix(), 'parent': ASSET, 'twin': twin}
    if twin: SPECS[twin] = {'M': R_('Z', 180) @ (M or Matrix()), 'parent': ASSET}
def main_node(): global NODE; NODE = ASSET
def xf(me, M):
    me.transform(M)
    if M.determinant() < 0: me.flip_normals()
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
# ================================================================= kit added for the weights
RX = R_('Y', 90)                                   # turns a lathe's Z axis into +X
Z180 = R_('Z', 180)                                # the left head = the right head turned round: same texels, but the front shows the other side
def lathe(name, prof, seg=20, M=None, phase=0., wob=None, arc=1., cols=None):
    """Revolve [(radius, height)...] about Z, listed from the low end over the outside to the high end (that decides which side is out). radius 0 closes the end. arc = 1/n makes one slice for n clones (use weld). wob(ang, i) -> radius factor. cols = fractions 0..1 of the arc where the columns stand, when they are not even."""
    if cols: seg = len(cols) - 1
    vs, idx = [], []; full = arc > .999; nv = seg if full else seg + 1; A = (lambda j: TAU * arc * (float(np.interp(j, range(seg + 1), cols)) + phase / seg)) if cols else (lambda j: TAU * arc * (j + phase) / seg); J = lambda q: (q + 1) % seg if full else q + 1
    for i, (r, h) in enumerate(prof):
        if r < 1e-5: idx.append([len(vs)] * nv); vs.append((0, 0, h))
        else:
            idx.append(list(range(len(vs), len(vs) + nv)))
            for j in range(nv): k = r * (wob(A(j), i) if wob else 1); vs.append((math.cos(A(j)) * k, math.sin(A(j)) * k, h))
    fc, uv, ns = [], [], []; off = 0.; R = max(p[0] for p in prof); i = 0; en = lambda k, q: (math.cos(A(q + .5)) * (prof[k + 1][1] - prof[k][1]), math.sin(A(q + .5)) * (prof[k + 1][1] - prof[k][1]), prof[k][0] - prof[k + 1][0]); N = len(prof) - 1; kind = [abs(prof[k + 1][0] - prof[k][0]) > 1.3 * abs(prof[k + 1][1] - prof[k][1]) or min(prof[k][0], prof[k + 1][0]) < 1e-5 for k in range(N)]
    while i < N:
        j = i
        while j < N and kind[j] == kind[i] and (not kind[i] or j == i or (prof[j + 1][0] - prof[j][0]) * (prof[i + 1][0] - prof[i][0]) >= 0): j += 1
        if kind[i]:
            for k in range(i, j):
                for q in range(seg):
                    p = J(q); f = [idx[k][q], idx[k][p], idx[k + 1][p], idx[k + 1][q]]; co = []
                    for kk, qq in zip((k, k, k + 1, k + 1), (q, q + 1, q + 1, q)): co.append((off + R + math.cos(A(qq)) * prof[kk][0], math.sin(A(qq)) * prof[kk][0]))
                    if f[0] == f[1]: f, co = f[1:], co[1:]
                    elif f[2] == f[3]: f, co = f[:3], co[:3]
                    fc.append(f); uv.append(co); ns.append(en(k, q))
            off += 2 * R + .2
        else:
            s = [0.]
            for k in range(i, j): s.append(s[-1] + math.hypot(prof[k + 1][0] - prof[k][0], prof[k + 1][1] - prof[k][1]))
            W = TAU * arc * max(p[0] for p in prof[i:j + 1])
            for k in range(i, j):
                for q in range(seg): p = J(q); ns.append(en(k, q)); fc.append([idx[k][q], idx[k][p], idx[k + 1][p], idx[k + 1][q]]); u0, u1 = (off + W * (A(z) - A(0)) / (TAU * arc) for z in (q, q + 1)); uv.append([(u0, s[k - i]), (u1, s[k - i]), (u1, s[k + 1 - i]), (u0, s[k + 1 - i])])
            off += W + .2
        i = j
    o = build_mesh(name, vs, fc, uv, out=ns)
    if M is not None: o.data.transform(M)
    return o
def spin(n, ax='X', a0=0): return [R_(ax, a0 + 360 / n * k) for k in range(1, n)]   # the other n - 1 copies of a slice
def strap(name, pts, nrm, w, t, closed=False, ch=.02, side=None, caps=True):
    """Flat metal strip along pts; nrm = outward direction per point, w wide, t thick, chamfered on top."""
    P = V(pts, float); N_ = V([unit(n) for n in nrm]); n = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); vs = []; W = w if hasattr(w, '__len__') else [w] * n; H_ = t if hasattr(t, '__len__') else [t] * n; t = max(H_); sec = lambda w, t=t: [(-w / 2, 0), (-w / 2, max(t - ch, t * .5)), (-w / 2 + min(ch, w * .3), t), (w / 2 - min(ch, w * .3), t), (w / 2, max(t - ch, t * .5)), (w / 2, 0)]; m = 6
    for i in range(n): b = unit(np.cross(unit(T[i]), N_[i])) if side is None else V(side, float); vs += [P[i] + b * x + N_[i] * y for x, y in sec(W[i], H_[i])]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]; d = np.r_[0, np.cumsum([t - ch, ch * 1.4, max(W) - 2 * ch, ch * 1.4, t - ch])]; fc, uv = [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(m - 1): fc.append([i * m + k, i * m + k + 1, j * m + k + 1, j * m + k]); uv.append([(d[k], s[i]), (d[k + 1], s[i]), (d[k + 1], s[i + 1]), (d[k], s[i + 1])])
    if not closed and caps:
        for i, o in ((0, -.3), (n - 1, s[-1] + .3)): fc.append([i * m + k for k in range(m)]); uv.append([(x + max(W) / 2, o + y * (1 if i else -1)) for x, y in sec(W[i])])
    seg_ = n if closed else n - 1; ns = []
    for i in range(seg_): g_ = unit(T[i] + T[(i + 1) % n]) if closed or i < n - 1 else unit(T[i]); q = N_[i] + N_[(i + 1) % n]; b = unit(np.cross(g_, q)) if side is None else V(side, float); q = unit(q - g_ * (q @ g_)); ns += [-b, q - b, q, q + b, b]
    if not closed and caps: ns += [-T[0], T[n - 1]]
    o = build_mesh(name, vs, fc, uv, out=ns); return o
def hull(name, pts, bev=.06, seg=2, flat=8):
    """Convex chunk with rounded edges. Returns (object, facet normals)."""
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in pts]; r = bmesh.ops.convex_hull(bm, input=vs); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(flat), verts=bm.verts[:], edges=bm.edges[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.normal_update(); F = V([tuple(f.normal) for f in bm.faces])
    if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=seg, affect='EDGES', profile=.6, clamp_overlap=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(me, name); smooth(o); return o, F
def fib(n, seed=0, jit=.0):
    k = np.arange(n) + .5; ph = np.arccos(1 - 2 * k / n); th = math.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
    if jit: D = D + np.random.default_rng(seed).normal(0, jit, D.shape); D /= np.linalg.norm(D, axis=1)[:, None]
    return D
def ico(name, sub, r=1., c=(0, 0, 0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r); o = bpy.context.object; o.name = name; o.data.transform(Matrix.Translation(c)); smooth(o); return o
def sculpt(o, fn, sub=2, smooth_=False):
    """High-detail twin of a low piece: subdivided, then pushed along the normal by fn(P, N). Only used for baking."""
    h = link(o.data.copy(), o.name + '_hi'); m = h.modifiers.new('s', 'SUBSURF'); m.subdivision_type = 'CATMULL_CLARK' if smooth_ else 'SIMPLE'; m.levels = m.render_levels = sub; apply_mods(h); smooth(h); displace(h, fn); return h
def bvh(o): return BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons])
def surf(bv, c, d, far=6.): d = Vector(d).normalized(); h = bv.ray_cast(Vector(c) + d * far, -d); return h[0], h[1]   # point and normal of a skin seen from direction d
def cloak(name, bv, c, axis, edge, nu=18, nv=5, th=.08, tuck=.04):
    """Moss, snow, icing: a soft layer that follows another skin. edge(angle) = how far down it reaches, radians."""
    ax = unit(axis); u = unit(np.cross(ax, (0, 1, .1))); w = np.cross(ax, u)
    def f(a, v):
        q = min(1., v / (1 - 1 / nv)) if v < .999 else 1.; t = edge(a) * q; d = math.cos(t) * ax + math.sin(t) * (math.cos(a) * u + math.sin(a) * w); p, n = surf(bv, c, d); k = th * (1 - .55 * q ** 3) if v < .999 else -tuck
        return V(p) + V(n) * k * .5 + d * k * .5
    return blob(name, f, nu, nv, (True, False))
def leaf(name, a, d, up, L, W, curl=.35, nu=2, nv=5, th=.035, fold=.10):
    a, d = V(a, float), unit(d); up = V(up, float); up = unit(up - d * (up @ d)); s = np.cross(d, up)
    def f(u, v): w = W * math.sin(math.pi * min(1., v * .86 + .10)) ** .8 * (1 if v < .99 else .15); x = (u - .5) * 2; return a + d * L * v + up * (L * curl * (v - v * v * 1.6) + fold * abs(x) * w / W) + s * x * w
    leaf.at = (a, d, s); return sheet(name, f, nu, nv, th, .4)
def leafp(col, light, dark, a, d, s, L):
    def f(P, N): t = (P - a) @ d / L; x = (P - a) @ s; c = soft(P, fill(P, col), 3, 2.5, .10); c = mx(c, dark, (1 - ss(.0, .5, t)) * .45); vein = np.abs(((t * 5 - np.abs(x) * 5.5 / L) % 1) - .5); c = mx(c, light, (vein < .07) * .45); c = mx(c, light, (np.abs(x) < .022) * .9); return mx(c, '#ffffff', ss(.5, 1, N[:, 2]) * .15)
    return f
def chainlink(name, M, r=.17, l=.12, t=.055, seg=6, sec=4):
    """One oval link, long axis X."""
    P = []; [P.append((math.cos(a) * r + (l if math.cos(a) > 1e-6 else -l if math.cos(a) < -1e-6 else 0), math.sin(a) * r, 0)) for a in np.linspace(0, TAU, seg, endpoint=False) + TAU / seg / 2]; o, Q = tube(name, P, t, sec, 1, closed=True); o.data.transform(M); return o
def place(p, z, x=None):
    """Matrix that puts a shape made around the origin (up = Z) on point p with its Z along z."""
    z = unit(z); x = V((1, 0, 0) if abs(z[0]) < .9 else (0, 1, 0), float) if x is None else V(x, float); x = unit(x - z * (x @ z)); y = np.cross(z, x); return Matrix([[x[i], y[i], z[i], p[i]] for i in range(3)] + [[0, 0, 0, 1]])
def relief(P, N, H, e=.025, up=(-.35, -.35, 1.)):
    """Painted bump: how much a height field H(P) leans towards the light at each texel, -1..1 for a slope of 1."""
    u = V(up, float); t = u - N * (N @ u)[:, None]; t /= np.maximum(np.linalg.norm(t, axis=1), 1e-4)[:, None]; return np.clip((H(P - t * e * .5) - H(P + t * e * .5)) / e, -1.5, 1.5)
def carve(c, r, hi=.5, lo=.6, light='#ffffff', dark=None):
    c = mx(c, light, np.clip(r, 0, 1) * hi); k = np.clip(-r, 0, 1)[:, None] * lo; return c * (1 - k) + (c * c * .45 if dark is None else hexc(dark)) * k
def polar(P, cy=0., cz=0.): return np.arctan2(P[:, 2] - cz, P[:, 1] - cy), np.hypot(P[:, 1] - cy, P[:, 2] - cz)
def seam(D, pts, w0=.05, w1=.012):
    """Distance field of a jagged line through pts (unit directions), minus a tapering width: < 0 inside the crack."""
    Q = V([unit(p) for p in pts]); best = np.full(len(D), 9.); n = len(Q) - 1
    for i in range(n): a, b = Q[i], Q[i + 1]; ab = b - a; t = np.clip(((D - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(D - a - t[:, None] * ab, axis=1); w = w0 + (w1 - w0) * (i + t) / n; best = np.minimum(best, d - w)
    return best
def vor(D, S):
    """Voronoi on a sphere: distance to the nearest cell border, and the cell's index."""
    A = D @ S.T; i = A.argmax(1); a1 = np.take_along_axis(A, i[:, None], 1)[:, 0]; best = np.full(len(D), 9.)
    for j in range(len(S)): m = i != j; g_ = S[i[m]] - S[j]; best[m] = np.minimum(best[m], (a1[m] - A[m, j]) / np.maximum(np.linalg.norm(g_, axis=1), 1e-6))
    return best, i
def ringtext(P, T, r0, h, a0=0., ax=-1.):
    """Coverage 0..1 of a word bent round the X axis, read from outside the right head. a0 = where its middle sits, 0 = up."""
    b, r = polar(P); d = (b - math.pi / 2 - a0 + math.pi) % TAU - math.pi; return T(d * r0 * ax, r - r0, h)
def wrap(P, col, dark, light, pitch=6., tilt=1., seam_=.12):
    """Tape or leather wound round the grip."""
    a, r = polar(P); s = (np.abs(P[:, 0]) * pitch + a / TAU * tilt * np.sign(P[:, 0])) % 1; c = mx(fill(P, col), light, ss(.12, .35, s) * (1 - ss(.45, .85, s)) * .6); return mx(c, dark, 1 - ss(.02, seam_, np.minimum(s, 1 - s)))
def studio(P, N, col, dark, light, seed=0, ax=0, br=0.):
    """Polished metal that looks right from every side: bands by how far the skin leans along the bar, so turned copies agree."""
    n = np.abs(N[:, ax]); c = fill(P, col); c = mx(c, dark, np.exp(-((n - .38) / .16) ** 2) * .55); c = mx(c, light, np.exp(-((n - .72) / .13) ** 2) * .75); c = mx(c, light, np.exp(-((n - .08) / .10) ** 2) * .35); q = fbm(P * 2.2, seed, 2); c = mx(c, dark, ss(.55, .75, q) * .22); c = mx(c, light, ss(.55, .75, 1 - q) * .22)
    return c * (1 + (noise(P * V([3, 40, 40.]), seed + 2) - .5)[:, None] * br) if br else c
def grip(paint, r=.13, g=.155, x1=1.62, seg=10, lit=.5, **k):
    """The rod with its two thicker hand places; everything about its look is in paint."""
    xs = [-x1, -1.46, -1.05, -.64, -.56, 0, .56, .64, 1.05, 1.46, x1]; rr = lambda x: g if .6 < abs(x) < 1.5 else r
    return P_(loft('rod', [(x, 0, 0, rr(x), rr(x), 2) for x in xs], seg=seg, sub=1, cap=(0, 0), ref=(0, 0, 1)), paint, flat=False, ao=.7, lit=lit, **k)
def mir(*M): return [Z180 @ m for m in M]

# ================================================================= parts and build
def P_(o, paint, flat=True, clones=(), both=False, mirror=False, texel=1., ao=1., lit=1., hi=None, uv='keep', hisub=1, nocull=False, shine=.25, glow=False, weld=False):
    """One painted piece of the current weight. clones = extra copies (matrices) on the same texels; both = and all of that again on the left head, turned round
    (mirror = mirrored instead). flat = planed faces with crisp bevels. weld = clones are slices of one body: their seams are sewn shut."""
    if hi is None and flat: hi = link(o.data.copy(), o.name + '_hi')
    p = Part(o, 'root', paint, hi=hi, mirror=False, texel=texel, ao=0. if glow else ao, lit=0. if glow else lit, uv=uv, hisub=hisub)
    cl = list(clones); p.sew = len(cl) + 1 if weld else 1; F = Z180 if both else FLIP if mirror else None; cl = cl + [F] + [F @ m for m in cl] if F else cl; p.clones = cl; p.asset, p.node, p.flat, p.nocull, p.shine, p.glow = ASSET, NODE, flat, nocull or glow, shine, glow; return p
def wn(o, ang=52):
    o.data.set_sharp_from_angle(angle=math.radians(ang)); m = o.modifiers.new('w', 'WEIGHTED_NORMAL'); m.mode = 'FACE_AREA'; m.weight = 60; m.keep_sharp = True; apply_mods(o)
def sew(o, flat):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); bm.to_mesh(o.data); bm.free(); smooth(o)
    if flat: wn(o)
    return o
def build(setname, builders, dist=.6, gain=.88, shadow='#5a3fae', eps=.012, size=1024, spp=16):
    """model -> cull -> pack -> grouped bake -> paint -> one GLB with named nodes."""
    out = os.path.join(ROOT, 'art', 'build', setname); os.makedirs(out, exist_ok=True); t0 = time.time(); reset(); st = {}
    for f in builders: asset(f.__name__); f(); st[f.__name__] = 0
    print('model', round(time.time() - t0, 1), 'parts', len(PARTS), flush=True); names = list(st)
    for n in names: print(n, 'cull', cull2([p for p in PARTS if p.asset == n], ground=False, dist=dist, eps=eps), flush=True)
    PARTS[:] = [p for p in PARTS if len(p.lo.data.polygons)]
    for p in PARTS:
        if p.flat: wn(p.lo); wn(p.hi)
    pack(size, 2.6 if size >= 1024 else 1.6); print('packed', round(time.time() - t0, 1), flush=True); fine = list(PARTS); R = raster(size, 2); fill_ = float((R['id'] >= 0).mean()); overlap_check(fine, R)
    white = bpy.data.materials.new('occ'); groups = []; gap = 60
    for k, n in enumerate(names):
        ps = [p for p in fine if p.asset == n and not p.glow]; off = Matrix.Translation((0, k * gap, 0))
        for p in ps:
            for M in p.clones: me = p.hi.data.copy(); xf(me, M); me.transform(off); o = link(me, 'occ'); o.data.materials.clear(); o.data.materials.append(white)
        for fl in (True, False):
            q = [p for p in ps if p.flat == fl]
            if not q: continue
            a, b = [], []
            for p in q:
                for src, dst in ((p.lo, a), (p.hi, b)): me = src.data.copy(); me.transform(off); dst.append(link(me, 'g'))
            groups.append(types.SimpleNamespace(lo=join('glo', a), hi=join('ghi', b), mirror=False, name='g', hiM=None))
    for p in fine: p.lo.hide_render = p.hi.hide_render = True; p.hi.hide_set(True); p.lo.hide_set(True)
    PARTS[:] = groups; old = toy.raster; toy.raster = lambda *a: {}; B = bake(size, spp, spp, ao_dist=1.0, extrude=.05); toy.raster = old; PARTS[:] = fine; B.update(R); B['ss'] = 2; print('baked', round(time.time() - t0, 1), flush=True)
    img, mask = compose(B, shadow=shadow, ao_gain=gain, light_gain=.55, edge_gain=.55); ids = B['id']; sh = np.zeros(ids.shape + (1,), np.float32)
    for i, p in enumerate(fine): m = ids == i; sh[m, 0] = 0 if p.glow else np.clip(p.shine(B['pos'][m], B['nor'][m]) if callable(p.shine) else p.shine, 0, 1)
    s1, _ = down(sh, ids >= 0, 2); a = 1 - .5 * dilate(s1, mask); save_png(np.concatenate([img, a], 2), out + '/atlas.png'); save_png(np.repeat(B['ao'][..., :1], 3, 2), out + '/dbg_ao.png'); save_png(dilate(B['albedo'], mask, 3), out + '/dbg_albedo.png')
    obs = []; mats = {g: bpy.data.materials.new(g) for g in ('atlas', 'glow')}
    for n in names:
        base = None; tot = 0
        for nd in [n] + [k for k, v in SPECS.items() if v.get('parent') == n]:
            cp = []; gl = False
            for p in fine:
                tw = SPECS[p.node].get('twin'); Ms = [Matrix()] + p.clones; hf = len(Ms) // 2
                if p.node == nd: Ms = Ms[:hf] if tw else Ms
                elif tw == nd: Ms = Ms[hf:]
                else: continue
                gl = gl or p.glow
                for h in range(0, len(Ms), p.sew):
                    g_ = []
                    for M in Ms[h:h + p.sew]: me = p.lo.data.copy(); xf(me, M); me.materials.clear(); me.materials.append(mats['glow' if p.glow else 'atlas']); g_.append(link(me, 'c'))
                    cp.append(sew(join('c', g_), p.flat) if p.sew > 1 else g_[0])
            if not cp: continue
            o = join(nd, cp); st[nd] = tris(o); tot += st[nd]; M = SPECS[nd].get('M')
            if nd == n: base = o; bb = V([v.co for v in o.data.vertices]); st[nd + '_box'] = [[round(float(x), 2) for x in bb.min(0)], [round(float(x), 2) for x in bb.max(0)]]
            else: o.data.transform(M.inverted()); o.matrix_world = M; o.parent = base
            obs.append(o)
        st[n + '_all'] = tot
    for o in bpy.context.view_layer.objects: o.hide_set(False)
    st['glb'] = export(out + '/bars.glb' if setname.startswith('bars_dev') else out + '/' + setname + '.glb', obs)[0]; st['fill'] = round(fill_, 3); st['seconds'] = round(time.time() - t0, 1); json.dump(st, open(out + '/stats.json', 'w'), indent=1); print(json.dumps(st), flush=True)
def slim(path):
    """Last step after pack.mjs: float UVs -> normalised 16-bit. Plain core glTF, needs no decoder."""
    import struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[20 + n + 8:]; uv = {j['accessors'][p['attributes']['TEXCOORD_0']]['bufferView'] for m in j['meshes'] for p in m['primitives']}; out = b''
    for i, v in enumerate(j['bufferViews']):
        d = bin_[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if i in uv:
            if v.get('byteStride') != 8: return print('already slim', path)
            f = np.frombuffer(d, np.float32); assert f.min() >= -1e-4 and f.max() <= 1.0001; d = (np.clip(f, 0, 1) * 65535 + .5).astype(np.uint16).tobytes(); v['byteStride'] = 4
        v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d + b'\0' * (-len(d) % 4)
    for a in j['accessors']:
        if a.get('bufferView') in uv: a['componentType'] = 5123; a['normalized'] = True; a['byteOffset'] = a.get('byteOffset', 0) // 2; [a.pop(k, None) for k in ('min', 'max')]
    j['buffers'] = [{'byteLength': len(out)}]; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546c67, 2, 28 + len(t) + len(out)) + struct.pack('<II', len(t), 0x4e4f534a) + t + struct.pack('<II', len(out), 0x4e4942) + out); print(path, os.path.getsize(path))

# ################################################################# 1. TIMBER: three sawn logs in iron bands, an axe in one, a shoot on the other
def bar_timber():
    def rodp(P, N):
        a, r = polar(P); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); F = V([1.2, 7, 7.]); G = fbm(P * F, 3, 3); c = mx(fill(P, '#c98a4c'), '#8d5228', ss(.50, .68, G) * .8); c = mx(c, '#f0c488', ss(.55, .75, fbm(P * F * 1.4, 8, 2)) * .5)
        return np.where(g_[:, None], wrap(P, '#d94f30', '#7d1f1c', '#ff8a5a', 5.5), c)
    grip(rodp, shine=.2); D, R = .565, .505; X0, X1 = 1.72, 3.06
    # one log, pointing up from the middle of the bundle; the other five are copies of it
    M = T_(0, 0, D) @ RX; wob = lambda a, i: 1 + (.030 * math.sin(2 * a + .6) + .022 * math.sin(5 * a)) * (1 if 1 < i < 10 else .5)
    prof = [(0, X0), (.385, X0), (.415, X0 + .03), (.42, X0 + .075), (R - .02, X0 + .07), (R + .015, X0 + .12), (R, (X0 + X1) / 2), (R + .015, X1 - .12), (R - .02, X1 - .07), (.42, X1 - .075), (.415, X1 - .03), (.385, X1), (0, X1)]
    def bark(P):
        a, r = polar(P, 0, D); u = np.stack([P[:, 0] * 1.5, np.cos(a) * 3.6, np.sin(a) * 3.6], 1); w = noise(u * .8, 4) * 1.4; n = np.abs(noise(np.stack([P[:, 0] * 1.1 + w, np.cos(a) * 3.1, np.sin(a) * 3.1], 1), 11) - .5) * 2; m = np.abs(noise(np.stack([P[:, 0] * 3.2, np.cos(a) * 2.2 + w, np.sin(a) * 2.2], 1), 6) - .5) * 2; return np.minimum(ss(.0, .20, n), .25 + .75 * ss(.0, .13, m))
    side = lambda P, N: (np.abs(N[:, 0]) < .8) & (polar(P, 0, D)[1] > .43)
    def logp(P, N):
        a, r = polar(P, 0, D); x = P[:, 0]; h = bark(P); s_ = side(P, N); rl = carve(fill(P, '#ffffff'), relief(P, N, lambda q: bark(q) * .055, .035), .75, .75)
        b = mx(fill(P, '#6a3820'), '#b26a38', ss(.15, .9, h)); q2 = fbm(np.stack([P[:, 0] * 2.2, P[:, 1] * 9, P[:, 2] * 9], 1), 5, 2); b = mx(b, '#dc9c5c', ss(.75, 1., h) * ss(.48, .66, q2) * .8); b = mx(b, '#8a4c28', ss(.75, 1., h) * ss(.54, .70, 1 - q2) * .7); b = b * (.5 + .5 * rl); b = mx(b, '#7fae3a', ss(.60, .72, fbm(P * 1.7, 21, 3)) * .55 * ss(.2, .9, N[:, 2]))
        # sawn end: rings that drift off centre, a warm heart, sun cracks, saw strokes
        q = V([np.cos(a), np.sin(a)]).T; rr = np.hypot(P[:, 1] + .05, P[:, 2] - D - .04) * (1 + .10 * (noise(np.c_[q * 1.5, r * 2], 2) - .5)); k = rr * 15 + noise(np.c_[q * 2., rr * 3], 7) * .8; e = mx(fill(P, '#f8d79c'), '#d59b55', ss(.62, .92, np.abs(k % 1 - .5) * 2) * .95); e = mx(e, '#c47b3c', (1 - ss(.05, .17, rr)) * .7); e = mx(e, '#fff0c6', ss(.33, .40, r) * .7)
        e = mx(e, '#fff3d2', ss(.60, .70, noise(np.stack([P[:, 1] * 3 + P[:, 2] * 22, P[:, 2] * 2, x * 0], 1), 5)) * .30)
        for a0, l0, wd in ((.7, .36, .03), (2.9, .30, .024), (4.6, .40, .032), (5.5, .2, .016)): da = np.abs((a - a0 + math.pi + .16 * np.sin(rr * 26)) % TAU - math.pi) * rr; ck = da < wd * (1 - rr / l0) * ss(0, .05, rr) + .001; c0 = (rr < l0) & ck; e = mx(e, '#7c4522', c0 * 1.)
        c = np.where(s_[:, None], b, e); return mx(c, '#6e3a20', np.exp(-((r - .423) / .016) ** 2) * .85)
    o = lathe('log', prof, 12, M, wob=wob); hi = sculpt(o, lambda P, N: (bark(P) - .8) * .05 * side(P, N), 3)
    P_(o, logp, flat=False, hi=hi, clones=spin(3), both=True, texel=1.15, lit=.25, shine=.06)
    # iron bands: one third each, round the outside of the three logs
    th = np.linspace(-60, 60, 6) * math.pi / 180; rb = R + .012; pts = [(math.sin(t) * rb, D + math.cos(t) * rb) for t in th]; mp = D * .5 + rb; e_ = math.sin(math.pi / 3); pts = [(-mp * e_, mp * .5)] + pts + [(mp * e_, mp * .5)]; tn = [th[0]] + list(th) + [th[-1]]
    def iron(P, N):
        a, r = polar(P); c = metal('#5f6a9a', '#30345c', 4, scr=.2)(P, N); c = mx(c, '#ff9a4a', np.exp(-((np.linalg.norm(P[:, None, :] * V([1, 0, 0]) - V([[2.02, 0, 0], [2.76, 0, 0]])[None], axis=2).min(1) - .062) / .015) ** 2) * .0); return c
    for k, x in enumerate((2.02, 2.76)):
        o = strap('band%d' % k, [(x, y, z) for y, z in pts], [(0, math.sin(t), math.cos(t)) for t in tn], .20, .055, side=(1, 0, 0), caps=False); P_(o, iron, flat=True, clones=spin(3), both=True, weld=True, shine=.62, lit=.4, ao=.8)
    rv = [lathe('rv', [(.05, 0), (.045, .025), (0, .042)], 6, place((x, math.sin(t) * (rb + .05), D + math.cos(t) * (rb + .05)), (0, math.sin(t), math.cos(t)))) for x in (2.02, 2.76) for t in (-.62, .62)]
    P_(join('rivets', rv), metal('#c3cdf0', '#5d679c', 2), flat=False, clones=spin(3), both=True, texel=.6, shine=.7, lit=.3, nocull=True, hisub=0)
    # rope where the rod goes in, a big nut and washer where it comes out
    rp = [(.15, 1.40)] + [q for i in range(3) for q in ((.25 + .02 * i, 1.445 + .105 * i), (.195, 1.505 + .105 * i))] + [(.15, 1.74)]
    def ropep(P, N): a, r = polar(P); s = ((a / TAU * 9 + P[:, 0] * 10) % 1); c = mx(fill(P, '#f2dca6'), '#a9763c', 1 - ss(.05, .30, np.minimum(s, 1 - s))); c = mx(c, '#fff6d6', np.exp(-((s - .5) / .14) ** 2) * .5); return mx(c, '#6e431f', (1 - ss(.19, .225, r)) * .8)
    P_(lathe('rope', rp, 10, RX), ropep, flat=False, both=True, texel=.8, shine=.04, lit=.4, hisub=1)
    P_(lathe('nut', [(.30, X1 + .005), (.29, X1 + .05), (.19, X1 + .055), (.19, X1 + .16), (.15, X1 + .20), (0, X1 + .20)], 6, RX), iron, both=True, texel=.7, shine=.65, lit=.4)
    # the axe somebody left in the right-hand log
    A = place((2.42, -.20, 1.10), unit((.10, -.26, 1.)), (1, 0, 0)) @ R_('Y', -24)
    bl = board('axe', [(-.19, -.17), (.20, -.17), (.17, .10), (.13, .30), (.15, .52), (-.15, .52), (-.13, .30), (-.15, .10)], -.09, .09, .05)
    for v in bl.data.vertices: v.co.y *= .30 + .85 * max(0, min(1, (v.co.z + .17) / .55))
    bl.data.transform(A); Ai = np.array(A.inverted()); loc = lambda P: (np.c_[P, np.ones(len(P))] @ Ai.T)[:, :3]
    P_(bl, lambda P, N: mx(mx(metal('#dfe7fb', '#7583b8', 3)(P, N), '#e8392f', ss(.02, .06, loc(P)[:, 2])), '#ffffff', np.exp(-((loc(P)[:, 2] - .02) / .02) ** 2) * .6), shine=.6, texel=1.2, ao=.8, nocull=True)
    hd, Q = tube('haft', [tuple(A @ Vector(q)) for q in ((-.24, 0, .42), (.1, 0, .43), (.55, 0, .50), (.98, 0, .47), (1.16, 0, .36))], [.062, .058, .05, .055, .072], 6, 2)
    P_(hd, lambda P, N: mx(mx(fill(P, '#eab56c'), '#b06f34', ss(.5, .7, fbm(P * V([3, 14, 14.]), 5, 2)) * .7), '#ffd23c', ss(.86, .88, Q.at(P)[0] / Q.s[-1])), flat=False, shine=.2, texel=1., nocull=True)
    # a cut knot on the left-hand log with a fresh shoot, and two toadstools
    L0 = V([-2.36, -.22, 1.03]); kn = lathe('knot', [(.19, -.12), (.165, .10), (.13, .15), (0, .15)], 9, place(L0, (-.08, -.34, 1)))
    P_(kn, lambda P, N: np.where((np.linalg.norm(P - L0, axis=1) > .125)[:, None] & (N @ unit((-.08, -.34, 1)) > .6)[:, None], mx(fill(P, '#f8d79c'), '#d59b55', ss(.3, .8, np.sin(np.linalg.norm(P - L0 - V([-.01, -.05, .14]), axis=1) * 90))), fill(P, '#7c4626')), flat=False, texel=1., nocull=True, shine=.05)
    s0 = L0 + V([-.01, -.04, .13]); P_(tube('stalk', [s0, s0 + V([-.03, -.02, .18]), s0 + V([.02, -.03, .36])], [.040, .030, .024], 5, 2)[0], '#6fc22e', flat=False, texel=.6, nocull=True, hisub=0)
    tp = s0 + V([.02, -.03, .34])
    for i, (d, L, wd) in enumerate((((-1, -.35, .75), .66, .25), ((1, -.25, .85), .58, .23), ((.05, -.9, .75), .38, .16))):
        o = leaf('leaf%d' % i, tp, d, (0, 0, 1), L, wd, .32, 2, 5, .03, .06); a, dd, s = leaf.at; P_(o, leafp('#58d42a', '#c8ff6a', '#1f8f2a', a, dd, s, L), flat=False, texel=1.1, ao=.5, lit=.5, nocull=True, shine=.3, hisub=1)
    for i, (p, k) in enumerate((((-2.42, -.98, -.02), 1.), ((-2.18, -.99, -.14), .68))):
        Mt = place(p, (0, -.62, .8)) @ S_(k); P_(lathe('stem%d' % i, [(.055, -.06), (.05, .16)], 6, Mt), '#fff3da', flat=False, texel=.6, nocull=True, hisub=0); c0 = V(p); zz = unit((0, -.62, .8))
        def cap(P, N, c0=c0 + zz * .16 * k, k=k): d = (P - c0) / k; t = d @ zz; sp = np.min([np.linalg.norm(d / np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None] - unit(q), axis=1) for q in (zz + V([.1, 0, 0]), zz * .5 + V([.9, 0, 0]), zz * .5 + V([-.6, -.5, -.4]), zz * .5 + V([-.4, .5, .5]), zz * .55 + V([.3, -.55, -.5]))], 0); c = mx(fill(P, '#f0322c'), '#a8121e', (1 - ss(.0, .12, t)) * .6); c = mx(c, '#fff6e8', (1 - ss(.17, .20, sp)) * 1.); return mx(c, '#ffe9cf', (t < .02) * (N @ zz < -.3) * 1.)
        P_(lathe('cap%d' % i, [(.04, .12), (.17, .11), (.185, .15), (.14, .25), (0, .30)], 8, Mt), cap, flat=False, texel=1.1, nocull=True, shine=.45)

# ################################################################# 2. BOULDER: two cracked rocks stapled together with iron, moss on top
def bar_boulder():
    ST = dict(shine=.62, lit=.4, ao=.85); irn = metal('#5b6490', '#2c2f56', 7)
    def rodp(P, N): c = metal('#7d88b8', '#3f4678', 3, brush=(.5, 4, 4))(P, N); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); return np.where(g_[:, None], wrap(P, '#a5612f', '#54270f', '#dc9a56', 5.5), c)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .15, .65))
    C = V([2.52, 0, 0]); rs = np.random.default_rng(12); D = fib(27, 5, .10); PT = C + D * (.99 * rs.uniform(.93, 1.09, len(D)))[:, None] * V([.98, .97, .97]); o, F = hull('rock', PT, .075, 2, 9); bv = bvh(o); tone = rs.uniform(0, 1, len(F))
    CR = [[(-.55, -.62, .75), (-.25, -.80, .48), (.05, -.88, .42), (.12, -1, .08), (.42, -.92, -.10), (.50, -.85, -.42)], [(.05, -.88, .42), (.35, -.80, .55), (.62, -.60, .52)], [(.6, .62, .72), (.30, .85, .42), (.02, .95, .28), (-.12, 1., -.12), (-.42, .9, -.28)], [(.02, .95, .28), (-.35, .82, .45), (-.6, .6, .55)]]
    dirs = lambda P: (P - C) / np.linalg.norm(P - C, axis=1)[:, None]; ck = lambda P: np.min([seam(dirs(P), q, w, .004) for q, w in zip(CR, (.050, .03, .050, .03))], 0)
    # an egg carved into the stone
    FS = [None, unit((.42, .86, -.12))]
    def eggc(P): d = dirs(P) - FS[1]; u = unit(np.cross(FS[1], (0, 0, 1.))); w = np.cross(u, FS[1]); x, z = d @ u, d @ w; return np.hypot(x / (.17 * (1 - .22 * z / .24)), z / .235) - 1 + 9 * (dirs(P) @ FS[1] < 0), z, x
    def H(P): n = fbm(P * 3.2, 4, 3); e, z, x = eggc(P); zz_ = np.abs(z + .02 - .055 * (np.abs(((x * 9) % 1) - .5) * 4 - 1)); return .03 * n - .055 * (1 - ss(-.004, .022, ck(P))) - .025 * (np.abs(e) < .10) - .022 * (zz_ < .016) * (e < 0)
    def rock(P, N):
        i = (N @ F.T).argmax(1); t = tone[i]; c = mx(fill(P, '#8fb0ea'), '#d3e8ff', ss(.42, .85, t)); c = mx(c, '#5f7fd0', ss(.50, .05, t) * .95); n = fbm(P * 2.1, 8, 3); c = mx(c, '#e6f2ff', ss(.56, .70, n) * .35); c = mx(c, '#5872c0', ss(.55, .70, 1 - n) * .30); d, j = cells(P * 6.5, 3); c = mx(c, '#46507c', (1 - ss(.10, .16, d / (.4 + j))) * (j > .5) * .55); c = mx(c, '#e4edff', (1 - ss(.08, .13, d / (.4 + j))) * (j < .22) * .7)
        e, z, x = eggc(P); c = carve(c, relief(P, N, H, .022) * .8, .55, .62); k = ck(P); c = mx(c, '#262544', 1 - ss(-.006, .008, k)); c = mx(c, '#dbe6ff', np.exp(-((k - .017) / .008) ** 2) * .55); return mx(c, '#4a5aa0', (1 - ss(-1.0, .1, P[:, 2])) * .25)
    P_(o, rock, hi=sculpt(o, lambda P, N: H(P) - .02, 3), uv='smart', both=True, texel=1.12, lit=.7, shine=.3, flat=True)
    # moss cap with drips and daisies
    ed = lambda a: .74 + .20 * math.sin(a * 5 + 1) * (1 if math.sin(a * 5 + 1) > 0 else .35) + .13 * math.sin(a * 2 + .4) + .10 * math.sin(a * 8 + 2)
    mo = cloak('moss', bv, C, (-.12, -.05, 1), ed, 26, 5, .11, .03)
    def mossp(P, N): n = fbm(P * 5, 3, 3); c = mx(fill(P, '#4fc92a'), '#a5f04a', ss(.50, .68, n) * .8); c = mx(c, '#1f8c30', ss(.52, .70, 1 - n) * .8); d, j = cells(P * 9, 8); c = mx(c, '#dcff86', (1 - ss(.10, .2, d)) * (j > .45) * .7); t = np.linalg.norm(P - C - V([-.12, 0, .98]), axis=1); return mx(c, '#157a35', ss(.55, .95, t) * .5)
    P_(mo, mossp, flat=False, both=True, texel=.95, ao=.75, lit=.7, shine=.08, nocull=True)
    for i, (dx, dy, k) in enumerate(((-.42, -.46, 1.), (.40, .44, 1.))):
        p, n = surf(bv, C, (dx, dy, 1)); p = V(p) + V(n) * .10; Md = place(p, V(n) + V([0, 0, .5])) @ S_(k); fl = lathe('dy%d' % i, [(.15, .0), (.155, .02), (.05, .035), (0, .03)], 12, Md @ S_(1.15), wob=lambda a, j: (1.12 if int(round(a / TAU * 12)) % 2 else .62) if j < 2 else 1)
        P_(fl, lambda P, N, p=p, k=k: mx(fill(P, '#ffffff'), '#ffc21e', 1 - ss(.055 * k, .062 * k, np.linalg.norm(P - p, axis=1) - .0)), flat=False, both=True, texel=.9, ao=.4, lit=.3, nocull=True, shine=.1, hisub=0)
    # right: a snail with a big swirl of a house, in no hurry. Left: a bird's nest with three eggs
    p, n = surf(bv, C, (.10, -.10, 1)); S_n = place(V(p) + V(n) * .07, V(n) * .5 + V([0, -.25, .8]), (.9, -.45, 0)) @ S_(1.12); Si = np.array(S_n.inverted()); sl_ = lambda P: (np.c_[P, np.ones(len(P))] @ Si.T)[:, :3]
    body = [tube('sb', [tuple(S_n @ Vector(q)) for q in ((-.36, 0, .02), (-.16, 0, .06), (.12, 0, .07), (.28, 0, .13), (.33, 0, .30))], [.03, .085, .10, .085, .10], 7, 1, flat=1.)[0]] + [tube('ho', [tuple(S_n @ Vector(q)) for q in ((.35, y, .34), (.40, y * 1.9, .52))], [.024, .036], 4, 1)[0] for y in (-.045, .045)]
    P_(join('snail', body), lambda P, N: (lambda L: mx(mx(mx(fill(P, '#ffc27a'), '#fff0c8', ss(.0, .06, .05 - L[:, 2]) * .8), '#1a1030', (L[:, 2] > .50) * 1.), '#1a1030', (np.hypot(L[:, 0] - .40, L[:, 2] - .30) < .022) * (np.abs(L[:, 1]) > .03) * 1.))(sl_(P)), flat=False, texel=1.2, ao=.5, lit=.6, nocull=True, shine=.4, hisub=1)
    sh_ = ball('sh', (0, 0, 0), (.265, .15, .265), 2, 14, 7); sh_.data.transform(S_n @ T_(-.05, 0, .31))
    def shp(P, N): L = sl_(P); x, z = L[:, 0] + .05, L[:, 2] - .31; r = np.hypot(x, z); a = np.arctan2(z, x) * np.where(L[:, 1] < 0, 1, -1); t = (r / .088 - a / TAU) % 1; c = mx(fill(P, '#ff5f8f'), '#ffd0a0', ss(.35, .5, t) * (1 - ss(.75, .9, t))); c = mx(c, '#a81f5e', (1 - ss(.03, .12, np.minimum(t, 1 - t))) * .9); return mx(c, '#ffffff', ss(.45, .95, N[:, 2]) * .25)
    P_(sh_, shp, flat=False, texel=1.5, ao=.5, lit=.6, nocull=True, shine=.55, hisub=1)
    p, n = surf(bv, C, (.08, .08, 1)); Mn = Z180 @ place(V(p) + V(n) * .06, V(n) * .6 + V([0, .12, .8])) @ S_(1.05); Ni = np.array(Mn.inverted()); nl_ = lambda P: (np.c_[P, np.ones(len(P))] @ Ni.T)[:, :3]
    P_(lathe('nest', [(.27, .0), (.41, .10), (.44, .20), (.34, .27), (.22, .17), (0, .12)], 13, Mn, wob=lambda a, i: 1 + .05 * math.sin(a * 5 + i * 2) + .04 * math.sin(a * 9 + i)), lambda P, N: (lambda L, a: mx(mx(mx(fill(P, '#c98a45'), '#7a431c', ss(.52, .62, noise(np.stack([a * 5, L[:, 2] * 26 + np.sin(a * 6) * 1.2, a * 0], 1), 4))), '#ffdc92', ss(.62, .72, noise(np.stack([a * 6 + 9, L[:, 2] * 30 - np.sin(a * 5) * 1.5, a * 0], 1), 8))), '#4c2510', (1 - ss(.20, .30, np.hypot(L[:, 0], L[:, 1]))) * .6))(nl_(P), np.arctan2(nl_(P)[:, 1], nl_(P)[:, 0])), flat=False, texel=1.1, ao=.8, lit=.7, nocull=True, shine=.05, hisub=2)
    for i, (x, y, col, sp_) in enumerate(((-.12, -.08, '#ffffff', '#ff6aa8'), (.13, -.07, '#8fe6ff', '#1f8fe0'), (.0, .13, '#ffe98a', '#ff9a2a'))): e_ = ball('eg', (0, 0, 0), (.115, .115, .155), 2, 8, 5); e_.data.transform(Mn @ T_(x, y, .25) @ R_('Y', x * 160) @ R_('X', -y * 160)); P_(e_, lambda P, N, col=col, sp_=sp_, i=i: mx(fill(P, col), sp_, (lambda e, j: (e < .24) * 1.)(*cells(P * 7.5, 9 + i))), flat=False, texel=1., ao=.6, lit=.5, nocull=True, shine=.5, hisub=0)
    # staples across the cracks
    for i, (q, t, s) in enumerate(((0, .22, .30), (0, .62, .30), (2, .18, .30), (2, .60, .30))):
        Q = V([unit(v) for v in CR[q]]); f = t * (len(Q) - 1); j = int(f); m = unit(Q[j] * (1 - f + j) + Q[j + 1] * (f - j)); tg = unit(Q[j + 1] - Q[j]); sd = unit(np.cross(tg, m)); A_, B_ = (V(surf(bv, C, m + sd * s * z)[0]) for z in (.85, -.85)); mid = V(surf(bv, C, m)[0]); u = unit(mid - C)
        pts = [A_ - u * .04, A_ + u * .055, mid + u * .075, B_ + u * .055, B_ - u * .04]; o_ = strap('staple%d' % i, pts, [unit(A_ - B_) + u * .2, u + unit(A_ - B_) * .7, u, u - unit(A_ - B_) * .7, unit(B_ - A_) + u * .2], .125, .055, ch=.018, side=tg); P_(o_, irn, both=True, texel=.9, nocull=True, **ST)
        nl = [lathe('nl', [(.045, .04), (.04, .085), (0, .10)], 6, place(p + u * .055, u)) for p in (A_ * .93 + mid * .07, B_ * .93 + mid * .07)]; P_(join('nail%d' % i, nl), metal('#cdd7f5', '#5d679c', 2), flat=False, both=True, texel=.6, nocull=True, shine=.7, hisub=0)
    # iron claw that holds the stone to the rod
    P_(lathe('cup', [(.15, 1.33), (.25, 1.35), (.27, 1.40), (.27, 1.47), (.36, 1.50), (.40, 1.56), (.40, 1.68), (.2, 1.70)], 14, RX), irn, both=True, texel=.8, **ST)
    T0 = [(-.86, .52), (-.66, .75), (-.30, .96)]
    for k, an in enumerate((.35, 2.45, 4.55)): # each prong is bent to the stone it lies on
        P3 = [surf(bv, C, (cx, cr * math.cos(an), cr * math.sin(an))) for cx, cr in T0]; pts = [V([1.60, .32 * math.cos(an), .32 * math.sin(an)])] + [V(p) + V(n) * .01 for p, n in P3]; nn = [unit(p - C) for p in pts]; o_ = strap('prong%d' % k, pts, nn, [.30, .29, .26, .15], .085, ch=.03); P_(o_, irn, both=True, texel=.8, nocull=True, **ST)
        b = pts[2] + nn[2] * .08; P_(lathe('bolt%d' % k, [(.075, -.02), (.07, .045), (.04, .065), (0, .065)], 6, place(b, nn[2])), metal('#ffcf3a', '#c4731a', 2), both=True, texel=.7, nocull=True, shine=.7, lit=.3)

# ################################################################# 3. IRON: notched plates, a fat chain in the groove, heat glowing between them
def bar_iron():
    G0, G1, G2 = '#56628f', '#262a4c', '#b7c6f2'
    def rodp(P, N):
        a, r = polar(P); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); c = metal('#cfdaf6', '#6a78b0', 3, brush=(.3, 5, 5))(P, N); u, v = np.abs(P[:, 0]) * 13 + a / TAU * 8, np.abs(P[:, 0]) * 13 - a / TAU * 8; k = np.maximum(np.abs(u % 1 - .5), np.abs(v % 1 - .5)); kn = mx(fill(P, '#6c78a8'), '#20264a', ss(.36, .46, k)); kn = mx(kn, '#cfdcff', (1 - ss(.08, .30, k)) * .6)
        c = np.where(g_[:, None], kn, c); return mx(c, '#ff8a14', (np.abs(np.abs(P[:, 0]) - .575) < .022) * 1.)
    grip(rodp, shine=.68)
    n = 8; R = 1.0; TO = [0, 0, 1, 1, 0, 0]; CO = [0, .20, .29, .71, .80, 1]
    # big plates: eight blunt teeth. One slice, turned eight times. The side in the groove is plain, nobody sees it
    def gear(name, x0, w, out):
        pr = [(.34, 0), (R * .60, 0), (R * .65, -.055), (R - .07, -.055), (R, .015), (R, w), (.84, w)]
        if out: pr = [(r, w - x) for r, x in pr][::-1]
        big = {i for i, (r, x) in enumerate(pr) if r >= R - .071}; return lathe(name, [(r, x0 + x) for r, x in pr], 5, RX, wob=lambda a, i: 1 + .15 * TO[min(range(6), key=lambda q: abs(CO[q] - a / TAU * n))] * (i in big), arc=1 / n, cols=CO)
    def plate(P, N):
        a, r = polar(P); s = (a / TAU * n) % 1; f = np.abs(N[:, 0]) > .6; c = soft(P, fill(P, '#4d5b8f'), 4, 1.4, .10); c = mx(c, '#7f92cf', ss(.55, .75, fbm(P * 1.6, 7, 2)) * .35); c = mx(c, '#2a2f58', f * (r < R * .63) * .75); tt = (r > R * 1.055) & (np.abs(N[:, 0]) < .9); wr = fbm(P * V([5, 7, 7.]), 13, 3); c = np.where(tt[:, None], mx(enamel('#ff3a22', 3, '#b01030')(P, N), '#c9d6ff', ss(.69, .72, wr) * .85), c); c = mx(c, '#aebdf0', np.exp(-((r - R * 1.055) / .012) ** 2) * (N[:, 0] ** 2 < .3) * 1.)
        H = lambda q: ((np.abs(polar(q)[1] - .81) < .055) * (np.abs((polar(q)[0] / TAU * n) % 1 - .5) < .20)) * .02; k = H(P) > .01; c = mx(c, '#8fa3e0', f * k * .55); c = carve(c, relief(P, N, H, .016) * f, .5, .7)
        side = np.abs(N[:, 0]) < .5; ln = np.abs(((P[:, 0] - 1.72) % .80) - .25); c = mx(c, '#2a2f58', side * (np.abs(ln - .155) < .012) * .8); c = mx(c, '#aebdf0', side * (np.abs(ln - .173) < .007) * .8)
        return mx(c, '#ff9d3a', (1 - ss(.0, .17, np.abs(P[:, 0] - 2.37))) * .75 * (r > .5))
    W1 = .50; A0 = 1.72; B0 = A0 + W1 + .30
    for nm, x0, ou in (('plA', A0, False), ('plB', B0, True)): P_(gear(nm, x0, W1, ou), plate, clones=spin(n), both=True, weld=True, texel=1.0, shine=.6, lit=.12, ao=.9)
    # hot core between the plates
    node('bar_iron__glow'); hot = lambda P, N: mx(mx(fill(P, '#ff6a0a'), '#ffd23a', ss(.35, .65, fbm(P * 3.4, 2, 3))), '#fff6b8', ss(.62, .78, fbm(P * 3.4, 2, 3)))
    P_(lathe('core', [(.88, A0 + W1 - .03), (.88, B0 + .03)], 20, RX), hot, flat=False, both=True, glow=True, texel=.45, hisub=0)
    main_node()
    # chain lying in the groove
    m = 4; pr = join('links', [chainlink('l', R_('X', 45 * k) @ T_(A0 + W1 + .15, 0, 1.0) @ R_('Z', 90) @ R_('X', 40 if k else -40), .14, .20, .062, 6, 4) for k in (0, 1)])
    P_(pr, metal('#e3ebff', '#707eb4', 5), flat=False, clones=spin(m), both=True, texel=.8, shine=.72, lit=.2, nocull=True, hisub=1)
    # face plate: yellow and black hazard ring, raised words
    X = B0 + W1; T1 = Text('HEAVY'); T2 = Text('IRON')
    def facep(P, N):
        a, r = polar(P); c = metal('#333a63', '#191b38', 6)(P, N); f = N[:, 0] > .6; hz = ((a / TAU * 16 + r * 1.2) % 1) < .5; y = mx(enamel('#ffc414', 3, '#c97a00')(P, N), '#1a1730', hz * 1.); rim = r > .60; c = np.where(rim[:, None], y, c)
        th_ = lambda q: ringtext(q, T1, .435, .165, 0.) + ringtext(q, T2, .435, .165, math.pi); k = th_(P) * f; c = mx(c, '#dfe8ff', k); rl = relief(P, N, lambda q: th_(q) * .02, .02); c = carve(c, rl * f * (r < .58), .4, .7); return mx(c, '#ff9a1f', np.exp(-((r - .575) / .012) ** 2) * f)
    P_(lathe('face', [(.76, X - .02), (.76, X + .15), (.71, X + .20), (.60, X + .20), (.585, X + .17), (.26, X + .17)], 18, RX), facep, both=True, texel=1.5, shine=.4, lit=.3)
    P_(lathe('hexnut', [(.27, X + .15), (.27, X + .33), (.21, X + .39), (.12, X + .39), (0, X + .47)], 6, RX), metal('#dfe8ff', '#6b79b2', 8), both=True, texel=.9, shine=.75, lit=.3)
    P_(lathe('collar', [(.16, 1.36), (.24, 1.37), (.26, 1.42), (.26, 1.50), (.40, 1.53), (.44, 1.58), (.44, 1.74)], 13, RX), lambda P, N: mx(metal('#dfe8ff', '#6b79b2', 8)(P, N), '#ffc414', (np.abs(P[:, 0] - 1.46) < .035) * 1.), both=True, texel=.8, shine=.7, lit=.3)
    bt = lathe('bolt', [(.064, X + .18), (.045, X + .245), (0, X + .245)], 5, T_(0, 0, .0) @ T_(0, 0, 0) @ RX); bt.data.transform(T_(0, .665, 0)); P_(bt, metal('#eef3ff', '#6b79b2', 1), clones=spin(8), both=True, texel=.6, shine=.75, lit=.2, nocull=True)

# ################################################################# 4. MONSTER TYRE: huge lugs, red rims, chrome spikes, a traffic cone it ran over
def bar_tyre():
    def rodp(P, N):
        a, r = polar(P); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); c = metal('#d3dcf6', '#6a78b0', 3, brush=(.3, 5, 5))(P, N); x = np.abs(P[:, 0]); rb = np.abs(((x * 11) % 1) - .5); k = mx(fill(P, '#2b2744'), '#5b5486', ss(.18, .34, rb)); c = np.where(g_[:, None], k, c); return mx(c, '#f2332c', ((np.abs(x - .60) < .03) | (np.abs(x - 1.47) < .03)) * 1.)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .25, .72))
    X0, W, R, H = 1.80, 1.16, 1.20, .74; n = 11; X1 = X0 + W; T1, T2 = Text('MEGA'), Text('GRIP'); rt = .985
    pr = [(H - .02, X0 + .10), (H + .03, X0 + .02), (R * .80, X0 - .035), (R * .93, X0 + .04), (R * .99, X0 + .20), (R * .99, X1 - .20), (R * .93, X1 - .04), (R * .80, X1 + .035), (H + .03, X1 - .02), (H - .02, X1 - .10)]
    def rub(P, N):
        a, r = polar(P); x = P[:, 0]; sd = np.abs(N[:, 0]) > .55; c = soft(P, fill(P, '#3d3a66'), 3, 1.2, .10); c = mx(c, '#2c2748', (~sd) * .75); c = mx(c, '#6d659c', sd * (np.abs(r - H - .075) < .016) * .9); c = mx(c, '#2c2748', sd * (np.abs(r - H - .045) < .012) * .8); c = mx(c, '#6d659c', sd * (np.abs(r - R * .955) < .012) * .8)
        f = N[:, 0] > .5; h = .175; th_ = lambda q: ringtext(q, T1, rt, h, 0.) + ringtext(q, T2, rt, h, math.pi); k = th_(P) * f; c = mx(c, '#ffffff', k); c = carve(c, relief(P, N, lambda q: th_(q) * .025, .018) * f, .4, .75)
        b = (a - math.pi / 2 + math.pi) % TAU - math.pi; sk = np.minimum(np.abs(np.abs(b) - math.pi / 2), 9); c = mx(c, '#ffcf1e', f * (sk < .42) * (np.abs(r - rt) < .045) * ((((np.abs(b) - math.pi / 2) * 5.2 + (r - rt) * 3) % 1) < .55) * (~(k > .1)))
        m_ = fbm(P * 2.3, 8, 3); return mx(c, '#a8713f', ss(.0, .05, m_ - .44 - .17 * ss(-R * 1.05, -R * .1, P[:, 2]) - .16 * (r < R * .72)) * .9)
    P_(lathe('tyre', pr[1:-1], 22, RX), rub, flat=False, both=True, texel=1.15, hisub=1, lit=.45, shine=.22)
    # lugs: a big paddle from each shoulder, half a step apart, hooked over the side wall
    def lug(s):
        xa, xb = (X0 - .02, X0 + W * .60) if s == 0 else (X1 + .02, X0 + W * .40); a0 = math.pi / n * s; sg = 1 if s == 0 else -1; vs, f, u = [], [], []; hw = TAU / n * .5 * R * .60
        for x, a, r, h, k in ((xa + sg * .02, -.0, R * .80, .075, .82), (xa - sg * .015, .0, R * .96, .13, 1.0), (xa + sg * .20, .06, R * .99, .185, 1.), (xb, .30, R * .99, .165, .72)):
            A_ = a0 + a; rd = V([0, math.sin(A_), math.cos(A_)]); tn = V([0, math.cos(A_), -math.sin(A_)]); nn = V([-sg, 0, 0]) if r < R * .9 else unit(rd + V([-sg * .9, 0, 0])) if r < R * .97 else rd; b = V([x, 0, 0]) + rd * r; vs += [b - tn * hw * k - nn * .05, b - tn * hw * k * .98 + nn * h * .55, b - tn * hw * k * .70 + nn * h, b + tn * hw * k * .70 + nn * h, b + tn * hw * k * .98 + nn * h * .55, b + tn * hw * k - nn * .05]
        c = [np.mean(vs[i * 6:i * 6 + 6], 0) for i in range(4)]
        for i in range(3):
            for j in range(5): f.append([i * 6 + j, i * 6 + j + 1, i * 6 + 7 + j, i * 6 + 6 + j]); u.append([(j * .16, i * .35), (j * .16 + .16, i * .35), (j * .16 + .16, i * .35 + .35), (j * .16, i * .35 + .35)])
        for e in (0, 18): f.append([e + j for j in range(6)]); u.append([(1.2 + e * .03 + [0, .0, .08, .32, .4, .4][j], [0, .08, .14, .14, .08, 0][j]) for j in range(6)])
        return build_mesh('lug', vs, f, u, out=lambda q: q - V([X0 + W / 2, 0, 0]) * 1. if False else q - c[int(np.argmin([np.linalg.norm(q - k_) for k_ in c]))])
    def lugp(P, N): a, r = polar(P); c = mx(fill(P, '#322e58'), '#625b96', ss(R * 1.03, R * 1.10, r) * .85); c = mx(c, '#9a92cc', ss(R * 1.10, R * 1.15, r) * .35); return mx(c, '#2a2546', 1 - ss(R * .94, R * 1.03, r) * ((N[:, 0] ** 2 < .5) * 1.) - 0) if False else c
    P_(join('lugs', [lug(0), lug(1)]), lugp, clones=spin(n), both=True, texel=1., ao=.85, lit=.12, nocull=True, shine=.28)
    # rim: dished red wheel, bead ring with bolts, five spokes with holes, chrome spikes
    red = enamel('#f2291f', 6, '#9a1030', under=.45); s5 = 5
    def rimp(P, N):
        a, r = polar(P); c = red(P, N); f = N[:, 0] > .4; s = (a / TAU * s5 + .25) % 1 - .5; xh, yh = s * TAU / s5 * r, r - .46; hole = np.hypot(xh / .105, yh / .135) - 1; hole = np.maximum(hole, 0) if False else hole
        c = mx(c, '#ffd23c', f * (np.abs(hole - .16) < .09) * (X1 - .22 > P[:, 0]) * 1.); c = mx(c, '#1b1433', f * (hole < 0) * (X1 - .22 > P[:, 0]) * 1.); c = mx(c, '#ffffff', f * np.exp(-((r - .635) / .012) ** 2) * .8); return c
    P_(lathe('rim', [(H + .01, X1 - .02), (H - .02, X1 + .05), (.66, X1 + .06), (.59, X1 - .27), (.24, X1 - .20)], 20, RX), rimp, both=True, texel=1.25, shine=.5, lit=.3)
    P_(lathe('rimin', [(.15, X0 + .12), (.60, X0 + .21), (.66, X0 + .02), (H - .02, X0 - .01), (H + .01, X0 + .06)], 16, RX), rimp, both=True, texel=.7, shine=.5, lit=.3)
    chrome = metal('#eef3ff', '#6672ad', 8, scr=.2)
    P_(lathe('hub', [(.27, X1 - .16), (.27, X1 + .0), (.21, X1 + .08), (.12, X1 + .42), (0, X1 + .60)], 10, RX), lambda P, N: mx(chrome(P, N), '#ffcf1e', (np.abs(P[:, 0] - X1 - .025) < .035) * (polar(P)[1] > .2) * 1.), both=True, texel=1., shine=.85, lit=.3)
    P_(lathe('spk', [(.078, X1 + .03), (.066, X1 + .10), (0, X1 + .28)], 5, T_(0, 0, .69) @ RX), chrome, clones=spin(10), both=True, texel=.6, shine=.85, lit=.15, nocull=True)
    P_(lathe('collar', [(.15, 1.36), (.26, 1.38), (.26, 1.54), (.20, 1.60), (.32, 1.69), (.32, 1.95)], 12, RX), lambda P, N: mx(chrome(P, N), '#f2291f', (P[:, 0] < 1.55) * 1.), both=True, texel=.8, shine=.6, lit=.3)
    # what it ran over last: a traffic cone, wedged in the tread of the right one
    A = place((2.52, -.42, 1.20), (.30, -.34, 1.), (1, 0, 0)) @ S_(1.12)
    def conep(P, N): z = (P - V(A.translation)) @ unit((.30, -.34, 1.)) / 1.12; c = enamel('#ff6a12', 3, '#c23a08')(P, N); return mx(c, '#ffffff', ((z > .28) & (z < .42)) * 1. + ((z > .54) & (z < .63)) * 1.)
    P_(lathe('cone', [(.225, .05), (.20, .10), (.075, .76), (.045, .80), (0, .80)], 12, A), conep, flat=False, texel=1.15, shine=.35, nocull=True)
    P_(beam('foot', tuple(A @ Vector((0, 0, -.01))), tuple(A @ Vector((0, 0, .07))), .56, .56, tuple(A.to_3x3() @ Vector((1, .3, 0))), .04)[0], enamel('#ff6a12', 3, '#c23a08'), texel=.9, shine=.3, nocull=True)

# ################################################################# 5. GOLD: two royal crowns
def bar_gold():
    AU, AUD, AUL = '#ffa50f', '#d65a00', '#ffe68c'
    au = lambda s=0, br=0.: (lambda P, N: studio(P, N, AU, AUD, AUL, s, br=br))
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); c = au(2)(P, N); tw = np.sin(a * 3 + P[:, 0] * 16); c = np.where((x < .56)[:, None], mx(mx(c, AUD, ss(.2, .9, -tw) * .8), AUL, ss(.6, 1, tw) * .8), c); v = mx(fill(P, '#c4122f'), '#ff4d5e', ss(.35, .8, np.abs(((a / TAU * 5 + x * 1.2) % 1) - .5) * 2) * .7); q = np.minimum(np.abs((a / TAU * 5 + x * 5) % 1 - .5), np.abs((a / TAU * 5 - x * 5) % 1 - .5)); v = mx(v, '#ffc93c', (q < .06) * 1.); return np.where(g_[:, None], v, c)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .12, .8))
    P_(lathe('collar', [(.15, 1.36), (.26, 1.41), (.20, 1.50), (.34, 1.61), (.31, 1.69), (.92, 1.79)], 14, RX), lambda P, N: (lambda a, r: mx(mx(mx(au(5)(P, N), AUD, (P[:, 0] > 1.66) * (np.exp(-((r - .50) / .016) ** 2) + np.exp(-((r - .80) / .016) ** 2)) * .9), AUL, (P[:, 0] > 1.66) * (np.exp(-((r - .535) / .02) ** 2) + np.exp(-((r - .765) / .02) ** 2)) * .9), '#e01038', (P[:, 0] > 1.66) * (np.hypot(((a / TAU * 14) % 1 - .5) * TAU / 14 * r, (r - .65) * 1.1) < .052) * 1.))(*polar(P)), flat=False, both=True, texel=1., shine=.85, lit=.3, hisub=1)
    # white fur round the foot of the crown, with black tails
    def fur(a, v): q = TAU * v; b = 1 + .05 * math.sin(a * 13) + .04 * math.sin(a * 7 + q * 2); return (1.93 + math.cos(q) * .185 * b, math.cos(a) * (1.02 + math.sin(q) * .165 * b), math.sin(a) * (1.02 + math.sin(q) * .165 * b))
    nu, nv = 18, 5; vs = [fur(TAU * i / nu, j / nv) for j in range(nv) for i in range(nu)]; f = [[j * nu + i, j * nu + (i + 1) % nu, ((j + 1) % nv) * nu + (i + 1) % nu, ((j + 1) % nv) * nu + i] for j in range(nv) for i in range(nu)]; u = [[(i * .34, j * .21), (i * .34 + .34, j * .21), (i * .34 + .34, j * .21 + .21), (i * .34, j * .21 + .21)] for j in range(nv) for i in range(nu)]
    def furp(P, N):
        a, r = polar(P); q = np.arctan2(r - 1.02, P[:, 0] - 1.93); s = np.stack([a * 1.0 * 8, q * 1.5, a * 0], 1); n = fbm(np.stack([a * 22, q * 2.2 + np.sin(a * 9), a * 0], 1), 3, 2); c = mx(fill(P, '#ffffff'), '#cfd8f4', ss(.48, .62, n) * .8); u_ = a / TAU * 13; k = np.floor(u_); d = np.hypot(((u_ % 1) - .5) * .42, (q - 1.45 - .55 * (k % 2)) * .15); t = (q - 1.45 - .55 * (k % 2)); return mx(c, '#241b3a', (np.abs((u_ % 1) - .5) * .5 < .075 * np.clip(.65 - np.abs(t + .1), 0, 1) ** .5) * (np.abs(t) < .55) * 1.)
    P_(build_mesh('fur', vs, f, u), furp, flat=False, both=True, texel=1.0, lit=.35, ao=.8, shine=.03, hisub=2)
    # band and points: one of eight slices; points alternate tall and short, so four pairs
    m = 4; C8 = [0, .0625, .125, .1875, .25, .3125, .375, .4375, .5, .5625, .625, .6875, .75, .8125, .875, .9375, 1]
    def flare(x): return 1.03 + .30 * max(0., (x - 2.05) / 1.35) ** 1.7
    tall = lambda s: (1 - abs(s * 4 - 1)) if s < .5 else (1 - abs(s * 4 - 3)); XE = lambda s: 2.62 + (1.02 if s < .5 else .72) * max(0, tall(s)) ** 1.35
    def crown(th):
        o_, rows = [], []; ns = 13; 
        for j in range(6):
            for i in range(ns):
                s = i / (ns - 1); e = XE(s); xs = [2.09, 2.43, 2.50, e, e - .02, 2.40]; ro = [.055, .055, .0, -.01, -th, -th]; x = xs[j]; a = TAU / m * s; r = flare(x) + ro[j]; o_.append((x, math.sin(a) * r, math.cos(a) * r))
        f, u = [], []
        for j in range(5):
            for i in range(ns - 1): f.append([j * ns + i, j * ns + i + 1, (j + 1) * ns + i + 1, (j + 1) * ns + i]); u.append([(q % ns / (ns - 1) * 1.75 * (1 + .10 * jj), o_[jj * ns + q][0] - 2 if jj < 4 else 3.4 + 1.6 - (o_[jj * ns + q][0] - 2)) for jj, q in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))])
        def out(c): r = math.hypot(c[1], c[2]); return V([0, c[1], c[2]]) * (1 if r > flare(c[0]) - th * .5 else -1)
        return build_mesh('crown', o_, f, u, out=out)
    def crownp(P, N):
        a, r = polar(P); an = (np.arctan2(P[:, 1], P[:, 2]) % TAU) / TAU * m % 1; x = P[:, 0]; c = au(4)(P, N); out = (N[:, 1] * P[:, 1] + N[:, 2] * P[:, 2]) > 0
        e = V([2.62 + np.where(an < .5, 1.02, .72) * np.clip(np.where(an < .5, 1 - np.abs(an * 4 - 1), 1 - np.abs(an * 4 - 3)), 0, 1) ** 1.35])[0]; d = e - x; c = mx(c, AUD, out * np.exp(-((d - .155) / .022) ** 2) * (x > 2.5) * .9); c = mx(c, AUL, out * np.exp(-((d - .115) / .018) ** 2) * (x > 2.5) * .9)
        bd = np.abs((an * 28) % 1 - .5) * TAU / m / 28 * r; H = lambda q: 0; pearl = np.minimum(np.hypot(bd, x - 2.075), np.hypot(bd, x - 2.45)); c = mx(c, AUD, out * ((np.abs(x - 2.075) < .034) | (np.abs(x - 2.45) < .034)) * .8); c = mx(c, AUL, out * (1 - ss(.012, .026, pearl)) * 1.); c = mx(c, AUD, (~out) * .45); return c
    P_(crown(.075), crownp, clones=spin(m), both=True, weld=True, texel=1.15, shine=.85, lit=.12, ao=.9, nocull=True)
    # jewels: big ones on the band, small ones up the points, pearls on the tips
    def gem(nm, x, a, w, l, h, col, lt, dk, seg=6, lift=0., st=True):
        r = flare(x) + .05 + lift; M = place((x, math.sin(a) * r, math.cos(a) * r), (-.12, math.sin(a), math.cos(a)), (1, 0, 0)); o = lathe(nm, [(1.0, h * .1), (.60, h), (0, h)], seg, None, phase=.5); o.data.transform(M @ Matrix.Diagonal((l, w, 1, 1))); Mi = np.array(M.inverted())
        def p(P, N): L = (np.c_[P, np.ones(len(P))] @ Mi.T)[:, :3]; Nl = N @ np.array(M.to_3x3()); c = fill(P, col); c = mx(c, dk, ss(.1, .7, -Nl[:, 0] * .5 + Nl[:, 1] * .5 + .1)); c = mx(c, lt, ss(.25, .75, Nl[:, 0] * .6 - Nl[:, 1] * .5)); c = mx(c, lt, (Nl[:, 2] > .97) * ss(-.3, .9, (L[:, 0] / l - L[:, 1] / w)) * .8); return mx(c, '#ffffff', (Nl[:, 2] > .97) * (np.hypot(L[:, 0] / l - .22, L[:, 1] / w + .22) < .13) * .9)
        ring_ = lathe(nm + 's', [(1.32, -.02), (1.02, h * .36)], seg, None, phase=.5); ring_.data.transform(M @ Matrix.Diagonal((l, w, 1, 1))); st and P_(ring_, au(1), clones=spin(m), both=True, texel=.6, shine=.85, lit=.1, nocull=True); P_(o, p, clones=spin(m), both=True, texel=1.7, shine=.55, lit=.1, ao=.3, nocull=True)
    q = TAU / m; gem('ruby', 2.265, q * .25, .185, .145, .13, '#f01038', '#ff8fa0', '#8a0028'); gem('saph', 2.265, q * .75, .15, .12, .11, '#1566ff', '#8fd0ff', '#0a2a9a'); gem('emer', 2.98, q * .25, .085, .13, .07, '#12c95a', '#a8ffb8', '#057038', 6, st=False); gem('ame', 2.86, q * .75, .07, .10, .06, '#a437ff', '#e8b8ff', '#5a10a8', 6, st=False)
    pe = [ball('p%d' % i, (e + .03, math.sin(a) * flare(e), math.cos(a) * flare(e)), (k, k, k), 2, 5, 4) for i, (a, e, k) in enumerate(((q * .25, 3.64, .115), (q * .75, 3.34, .095)))]
    P_(join('pearls', pe), lambda P, N: mx(mx(fill(P, '#fff8ee'), '#ffc9da', ss(-.2, .8, -N[:, 0])), '#ffffff', ss(.4, .9, N[:, 0])), flat=False, clones=spin(m), both=True, texel=.7, shine=.5, lit=.2, ao=.4, nocull=True, hisub=1)
    # velvet cap, two gold hoops and an egg on top
    def vel(a, v): r = 1.01 * math.sin(math.pi / 2 * min(1, 1.0 - v)) ** .62 if v < 1 else 0; k = abs(math.cos(a * 2)); return (2.36 + .98 * math.sin(math.pi / 2 * v) ** .9 * (1 - .06 * (1 - k)), math.cos(a) * r * (.93 + .07 * (1 - k)), math.sin(a) * r * (.93 + .07 * (1 - k)))
    P_(blob('velvet', vel, 16, 5, (False, True)), lambda P, N: mx(mx(soft(P, fill(P, '#c8102e'), 2, 1.6, .1), '#ff5264', ss(.25, .8, N[:, 0]) * .55), '#6e0424', (1 - ss(.0, .10, np.abs(np.sin(polar(P)[0] * 2)))) * .7), flat=False, both=True, texel=.9, shine=.10, lit=.2, hisub=1)
    ar = [(2.42, 1.0), (2.80, .94), (3.16, .70), (3.34, .38), (3.40, .0)]; P_(strap('hoop', [(x + .02, 0, r) for x, r in ar], [(.1, 0, 1), (.35, 0, .9), (.8, 0, .65), (1, 0, .25), (1, 0, 0)], [.17, .17, .16, .15, .14], .06, ch=.02, side=(0, 1, 0), caps=False), lambda P, N: mx(au(3)(P, N), AUL, (np.abs(((np.hypot(P[:, 2], P[:, 0] - 2.5) * 0 + np.arctan2(P[:, 0] - 2.4, polar(P)[1]) * 9) % 1) - .5) < .16) * (np.abs(np.where(np.abs(P[:, 1]) < .5, P[:, 1], P[:, 2])) < .035) * .9), clones=[R_('X', 90), R_('X', 180), R_('X', 270)], both=True, texel=1., shine=.85, lit=.2, nocull=True)
    P_(lathe('seat', [(.21, 3.44), (.14, 3.52)], 8, RX), au(6), both=True, texel=.7, shine=.85, lit=.2)
    eg = ball('egg', (0, 0, 0), (.165, .165, .22), 2, 8, 6); [setattr(v.co, a, getattr(v.co, a) * (1 - .8 * v.co.z)) for v in eg.data.vertices for a in ('x', 'y')]; eg.data.transform(T_(3.72, 0, 0) @ RX); P_(eg, lambda P, N: mx(au(7)(P, N), '#ffffff', ss(.3, .9, N[:, 0]) * .4), flat=False, both=True, texel=1.1, shine=.95, lit=.2, nocull=True)

# ################################################################# 6. CRYSTAL: a burst of long gems, magenta at the root and ice blue at the tips
def bar_crystal():
    C = V([2.55, 0, 0])
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); c = metal('#f3f0ff', '#9a86e0', 3, brush=(.3, 5, 5), scr=.3)(P, N); u, v = x * 6 + a / TAU * 5, x * 6 - a / TAU * 5; k = np.maximum(np.abs(u % 1 - .5), np.abs(v % 1 - .5)); f = noise(np.stack([np.floor(u), np.floor(v), u * 0], 1) + .5, 3); g = mx(fill(P, '#7a2be0'), '#e86bff', f); g = mx(g, '#ffffff', ss(.40, .48, k) * .8); return np.where(g_[:, None], g, c)
    grip(rodp, shine=.6)
    sl = metal('#cdb8ff', '#6a3ad0', 8, scr=.2)
    P_(lathe('collar', [(.15, 1.36), (.24, 1.37), (.26, 1.42), (.26, 1.49), (.38, 1.53), (.42, 1.58), (.42, 1.64), (.34, 1.70)], 12, RX), sl, both=True, texel=.8, shine=.75, lit=.3)
    # claws of the setting, and the rough stone inside
    P_(lathe('cup', [(.34, 1.68), (.52, 1.84), (.74, 2.10), (.80, 2.12), (.72, 2.16), (.5, 2.05)], 20, RX, wob=lambda a, i: 1 + (.10 * math.cos(a * 5) if i > 1 else 0)), lambda P, N: mx(sl(P, N), '#b06bff', (np.abs(np.cos(polar(P)[0] * 2.5)) < .10) * .8), flat=False, both=True, texel=.8, shine=.75, lit=.35, nocull=True)
    PT = C + V([-.12, 0, 0]) + fib(16, 3, .12) * .62; o, F = hull('core', PT, .05, 1, 8); P_(o, lambda P, N: mx(mx(fill(P, '#5a1fb0'), '#8f3df0', ss(.4, .7, fbm(P * 3, 3, 2))), '#ff7af0', ss(.6, .72, fbm(P * 5, 7, 2)) * .7), uv='smart', both=True, texel=.6, shine=.5)
    # the gems: (direction, length, radius, start, squash)
    rs = np.random.default_rng(3); G = [((1, -.12, .10), 1.62, .34), ((.62, -.55, .72), 1.55, .27), ((-.05, -.35, 1), 1.50, .29), ((.55, .62, .62), 1.38, .25), ((.70, -.62, -.42), 1.42, .27), ((.05, -.95, .22), 1.30, .25), ((-.38, -.62, .62), 1.10, .18), ((.10, -.55, -.92), 1.42, .27), ((.62, .35, -.70), 1.35, .25), ((-.10, .55, .85), 1.30, .23), ((.10, .98, .10), 1.32, .26), ((-.12, .60, -.80), 1.28, .24), ((-.42, .72, .22), 1.02, .17), ((-.40, -.45, -.72), 1.02, .17)]
    def one(nm, d, L, r, k):
        d = unit(d); M = place(C + V([-.12, 0, 0]) + d * .30, d, rs.normal(0, 1, 3)); l_ = L - .30; pr = [(r * .80, 0), (r * 1.04, l_ * .62), (r * .92, l_ * .70), (r * .40, l_ * .95), (0, l_)] if k % 2 else [(r * .84, 0), (r, l_ * .70), (r * .90, l_ * .76), (0, l_)]
        off = rs.uniform(-.3, .3, 2); o = lathe(nm, pr, 6, None); 
        for v in o.data.vertices: # tips are cut slanted
            t = max(0, v.co.z / l_ - .72) / .28; v.co.x += off[0] * r * t; v.co.y += off[1] * r * t
        o.data.transform(M); bevel(o, r * .055, 1, 25) if False else None; Mi = np.array(M.inverted()); R3 = np.array(M.to_3x3())
        def p(P, N):
            Q = (np.c_[P, np.ones(len(P))] @ Mi.T)[:, :3]; Nl = N @ R3; t = Q[:, 2] / l_; a = np.arctan2(Q[:, 1], Q[:, 0]); fi = np.floor(a / TAU * 6); u = (a / TAU * 6) % 1; hh = _h(np.stack([fi, fi * 0 + k, fi * 0], 1).astype(np.int64) + 50, 4)
            c = mx(fill(P, '#e010e0'), '#8a3cff', ss(.10, .42, t)); c = mx(c, '#0fa6ff', ss(.34, .72, t)); c = mx(c, '#7df3ff', ss(.72, 1.02, t)); c = mx(c, '#ffffff', ss(.62, 1, hh) * .34); c = mx(c, '#3414d8', ss(.45, .0, hh) * .40)
            st = np.abs(((Q[:, 2] * 2.1 + (u - .5) * (1.4 if k % 2 else -1.7) + hh * 3) % 1) - .5); c = mx(c, '#ffffff', (st < .045 + .05 * hh) * .40 * (t < .7)); c = mx(c, '#ffd0ff', (np.abs(st - .22) < .02) * .5 * (t < .8)); e = np.minimum(u, 1 - u); c = mx(c, '#ffffff', (1 - ss(.02, .075, e)) * .85); return mx(c, '#ffffff', np.exp(-((t - (.70 if k % 2 else .76)) / .014) ** 2) * .8)
        return o, p
    for k, (d, L, r) in enumerate(G): o, p = one('gem%d' % k, d, L, r, k); P_(o, p, both=True, texel=.95 if k < 8 else .8, shine=.55, lit=.25, ao=.55, nocull=False)
    # glow: small bright shoots between the big ones, and splinters that hang in the air
    node('bar_crystal__glow')
    for k, (d, L, r) in enumerate((((.90, .45, .30), 1.02, .13), ((.35, -.10, .95), 1.10, .13), ((.45, -.95, -.10), 1.02, .13), ((-.30, .15, .95), 1.0, .12), ((.80, -.15, -.62), 1.05, .13), ((-.20, -.90, -.35), .92, .12), ((.4, .85, -.4), 1.0, .12))): o, p = one('shoot%d' % k, d, L, r, k * 2); P_(o, lambda P, N, p=p: mx(p(P, N), '#ff9cff', .55), both=True, glow=True, texel=.7, hisub=0)
    sp = [lathe('sp', [(0, -.13 * k), (.055 * k, 0), (0, .13 * k)], 4, place(C + unit(d) * q, V(d) + V([.3, .2, .4]))) for d, q, k in (((.9, -.5, .75), 1.62, 1.2), ((.3, -.8, 1.), 1.68, .9), ((.9, -.8, -.6), 1.6, 1.), ((-.1, .7, 1.1), 1.6, 1.1), ((.7, .9, -.2), 1.62, 1.))]
    P_(join('splinters', sp), lambda P, N: mx(fill(P, '#8ff6ff'), '#ffffff', ss(-.2, .8, N[:, 2])), both=True, glow=True, texel=.5, hisub=0); main_node()

# ################################################################# 7. MAGMA: two little volcano worlds, black crust afloat on lava, somebody toasting a marshmallow
def vcells(S):
    """Voronoi cells of unit points S on a sphere: for each point its corner directions in order."""
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in S]; bm.verts.index_update(); bmesh.ops.convex_hull(bm, input=vs); bm.normal_update(); out = []
    for v, s in zip(vs, S):
        Q = V([tuple(f.normal) for f in v.link_faces]); u = unit(np.cross(s, (.3, .2, .9))); w = np.cross(s, u); d = Q - np.outer(Q @ s, s); out.append(Q[np.argsort(np.arctan2(d @ w, d @ u))])
    bm.free(); return out
def slab(name, C, s, Q, prof, jag=.05, seed=0):
    """One crust plate over cell Q of a sphere: prof = [(inset, radius)...] from the foot to the top, then a middle point at the last radius + a bit."""
    rs = np.random.default_rng(seed); u = unit(np.cross(s, (.3, .2, .9))); w = np.cross(s, u); K = []
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]; K.append(a); L = np.linalg.norm(b - a)
        if L > .30: K.append(unit((a + b) / 2 - (unit((a + b) / 2) - s) * rs.uniform(-jag, jag) * 2.2))
    K = V(K); m = len(K); vs, f, uv = [], [], []; per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(K, -1, 0) - K, axis=1))] * prof[0][1]; tl = lambda p: ((p - C) @ u, (p - C) @ w)
    for ins, r in prof:
        for k in K: d = np.linalg.norm(k - s); q = unit(s + (k - s) * max(.15, 1 - ins / d)); vs.append(C + q * r)
    top = len(vs); vs.append(C + s * (prof[-1][1] + .035)); h = np.r_[0, np.cumsum([abs(prof[i + 1][1] - prof[i][1]) + .02 for i in range(len(prof) - 1)])]; nw = len(prof) - 2; y0 = -2.2 * prof[-1][1]
    for i in range(len(prof) - 1):
        for j in range(m):
            l = (j + 1) % m; f.append([i * m + j, i * m + l, (i + 1) * m + l, (i + 1) * m + j]); uv.append([(per[j], y0 + h[i]), (per[j + 1], y0 + h[i]), (per[j + 1], y0 + h[i + 1]), (per[j], y0 + h[i + 1])] if i < nw else [tl(vs[q]) for q in f[-1]])
    for j in range(m): l = (j + 1) % m; f.append([(len(prof) - 1) * m + j, (len(prof) - 1) * m + l, top]); uv.append([tl(vs[q]) for q in f[-1]])
    return build_mesh(name, vs, f, uv, out=lambda c: c - C if (c - C) @ s < .3 else (c - C) + s * .3 + ((c - C) - s * ((c - C) @ s)) * 2.)
HOT = lambda P, s=2, f=2.6, a='#ff4a00', b='#ffb013', c='#fff3a0': mx(mx(fill(P, a), b, ss(.36, .60, fbm(P * f, s, 3))), c, ss(.58, .74, fbm(P * f, s, 3)))
def bar_magma():
    C = V([2.72, 0, 0]); R = 1.27
    vein = lambda P, f, s: np.abs(fbm(P * f, s, 2) - .5)
    def rodp(P, N): c = wrap(P, '#47304e', '#ff7a10', '#7d5578', 5.); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); k = vein(P * V([1, 2, 2.]), 3.2, 5); b = mx(mx(fill(P, '#3a2740'), '#765270', ss(.5, .7, fbm(P * 4, 3, 2)) * .8), '#ff7d12', 1 - ss(.02, .05, k)); b = mx(b, '#ffe27a', 1 - ss(.0, .018, k)); return np.where(g_[:, None], c, b)
    grip(rodp, shine=.3)
    vd = unit((.50, 0, .866)); S = np.vstack([[vd], [unit((-1, 0, 0))], [d for d in fib(15, 9, .10) if d @ vd < .80 and d[0] > -.86]]); Q = vcells(S); rs = np.random.default_rng(4); hot0 = '#ff8a14'
    rough = lambda P: fbm(P * 3.4, 6, 3) * .10 + np.abs(noise(P * 6.0, 9) - .5) * .05
    def crust(P, N):
        r = np.linalg.norm(P - C, axis=1); n = fbm(P * 1.9, 5, 2); c = mx(fill(P, '#3f2b48'), '#6e4d6c', ss(.45, .70, n)); c = mx(c, '#281a33', ss(.50, .70, 1 - n) * .85); c = carve(c, relief(P, N, rough, .03), .30, .55, '#ffc9b0'); c = mx(c, '#a8809c', ss(.62, .74, fbm(P * 6, 12, 2)) * .45)
        k = vein(P, 1.9, 21) + .05 * ss(.52, .46, noise(P * 1.3, 40)); c = mx(c, '#ff5a08', (1 - ss(.004, .020, k)) * (r > R * 1.05) * .95); c = mx(c, '#ffd65a', (1 - ss(.0, .007, k)) * (r > R * 1.05)); t = 1 - ss(R * .99, R * 1.10, r); c = mx(c, '#c22a10', t * .95); return mx(c, '#ffab2a', ss(.45, 1., t))
    for i, (s, q) in enumerate(zip(S, Q)):
        if i < 1: continue
        k = rs.uniform(1.0, 1.06) if i > 1 else .98; o = slab('plate%d' % i, C, s, q, [(.055, R * .97), (.065, R * 1.06 * k), (.15, R * 1.125 * k)], .05, i); P_(o, crust, hi=sculpt(o, lambda P, N: rough(P) - .07, 2), both=True, texel=1.0, lit=.6, ao=.55, shine=.18, nocull=i > 1)
    # the volcano on top, lava running over its lip
    Mv = place(C, vd); wv = lambda a, i: 1 + (.07 * math.sin(3 * a + 1) + .05 * math.sin(7 * a)) * (1 if i > 1 else .4); lip = lambda a: .06 * math.sin(3 * a + .5) + .04 * math.sin(5 * a)
    cone = lathe('cone', [(.94, R * .88), (.76, R * 1.05), (.585, R * 1.24), (.55, R * 1.50), (.60, R * 1.62), (.47, R * 1.625), (.38, R * 1.45)], 14, None, wob=wv)
    for v in cone.data.vertices: a = math.atan2(v.co.y, v.co.x); v.co.z += lip(a) * ss(R * 1.1, R * 1.45, V([v.co.z]))[0]
    cone.data.transform(Mv); Mi = np.array(Mv.inverted()); loc = lambda P: (np.c_[P, np.ones(len(P))] @ Mi.T)[:, :3]
    def conep(P, N): c = crust(P, N); L = loc(P); r = np.hypot(L[:, 0], L[:, 1]); a = np.arctan2(L[:, 1], L[:, 0]); c = mx(c, '#8d5a6a', ss(.55, .8, np.abs(noise(np.stack([a * 2.2, L[:, 2] * .7, a * 0], 1), 4) - .5) * 2.4) * .45); return mx(mx(c, '#d8340c', ss(R * 1.38, R * 1.60, L[:, 2]) * .9), '#ffb42e', ((r < .50) & (L[:, 2] > R * 1.36)) * .9)
    P_(cone, conep, hi=sculpt(cone, lambda P, N: rough(P) - .07, 2), both=True, texel=1.0, lit=.6, ao=.6, shine=.18, nocull=True)
    # basalt columns that grip the rod
    cr = np.random.default_rng(2)
    for i in range(6): an = TAU * (i + .5) / 6; M = place((1.36 + .10 * (i % 2), .20 * math.cos(an), .20 * math.sin(an)), (1, .42 * math.cos(an), .42 * math.sin(an))) ; P_(lathe('col%d' % i, [(0, 0), (.115, 0), (.145, .03), (.165, .62)], 6, M, phase=.5), lambda P, N: mx(crust(P, N), '#c98fa0', (N[:, 0] < -.7) * .35), both=True, texel=.8, shine=.25)
    P_(lathe('cuff', [(.15, 1.28), (.21, 1.29), (.24, 1.34), (.24, 1.46), (.20, 1.50)], 12, RX), metal('#ff9a2e', '#b53c0c', 3, scr=.2), both=True, texel=.8, shine=.7, lit=.3)
    # glow: the lava sea, the vent, streams with fat drops, and sparks thrown up
    node('bar_magma__glow'); hot = lambda P, N: HOT(P)
    P_(blob('sea', lambda a, v: C + V([-math.cos(math.pi * v), math.sin(math.pi * v) * math.cos(a), math.sin(math.pi * v) * math.sin(a)]) * R * 1.005, 16, 8), hot, flat=False, both=True, glow=True, texel=.55, hisub=0)
    P_(lathe('vent', [(.52, R * 1.50), (.34, R * 1.55), (.0, R * 1.62)], 10, Mv), hot, flat=False, both=True, glow=True, texel=.6, hisub=0)
    def stream(nm, an, L, w):
        zs = [(.24, 1.55), (.54, 1.66), (.68, 1.60), (.65, 1.38), (.72, 1.18), (.90, 1.05), (1.06, .90), (1.18, .70)]; n = max(4, L); pts = [Mv @ Vector((r * math.cos(an + .10 * i), r * math.sin(an + .10 * i), z * R + (lip(an) if i in (1, 2) else 0) + .015)) for i, (r, z) in enumerate(zs[:n])]
        rr = [w * .8, w * 1.1, w, w * .84, w * .76, w * .84, w, w][:n - 2] + [w * 1.30, w * .85]; return tube(nm, [tuple(p) for p in pts], rr, 6, 1, flat=.62)[0]
    for i, (an, L, w) in enumerate(((-1.35, 8, .165), (.45, 6, .125), (-2.6, 7, .14), (1.75, 8, .155), (-.40, 5, .12))): P_(stream('run%d' % i, an, L, w), lambda P, N: mx(HOT(P, 4, 3.2), '#fff6b8', ss(.35, .95, N[:, 2]) * .55), flat=False, both=True, glow=True, texel=.7, hisub=0)
    dr = [ball('dr', tuple(Mv @ Vector(p)), (k, k, k * 1.25), 2, 6, 4) for p, k in (((.12, .10, R * 1.80), .15), ((-.24, .06, R * 1.94), .10), ((.38, .02, R * 1.76), .085))]
    P_(join('drops', dr), hot, flat=False, both=True, glow=True, texel=.7, hisub=0); main_node()
    # a twig with a marshmallow on it, toasting over the right-hand vent
    b = V(tuple(Mv @ Vector((.10, -1.02, R * .80)))); m = V(tuple(Mv @ Vector((.06, -.16, R * 2.02)))); tw = tube('twig', [b, b + V([-.05, -.20, .50]), (b + m) / 2 + V([.0, -.14, .34]), m, m + (m - b) * .16], [.05, .042, .036, .034, .026], 5, 1)[0]; P_(tw, lambda P, N: mx(fill(P, '#a8683a'), '#5c3018', ss(.5, .7, fbm(P * V([9, 9, 3.]), 4, 2)) * .8), flat=False, texel=.7, nocull=True, shine=.05)
    td = unit(unit(m - b) + V([0, -.1, .1])); Mm = place(m - td * .04, td)
    def mal(P, N): t = -(P - m)[:, 2] * 2.2 + fbm(P * 5, 3, 2) * 1.1 - .55; c = mx(fill(P, '#fff8ee'), '#f0b86a', ss(-.25, .20, t)); return mx(c, '#8a4316', ss(.16, .52, t))
    P_(lathe('mallow', [(0, -.18), (.15, -.18), (.195, -.13), (.205, 0), (.195, .13), (.15, .18), (0, .18)], 11, Mm), mal, flat=False, texel=1.2, ao=.4, lit=.5, nocull=True, shine=.2)

# ################################################################# 8. THUNDER: a grumpy storm cloud locked in a cage, bolts bursting out
def bar_thunder():
    C = V([2.82, 0, 0]); CU, CUD = '#ff9a4c', '#a23c1a'; cop = metal(CU, CUD, 4, scr=.3); sil = metal('#eaf0ff', '#6b7ac0', 8, scr=.35)
    def rodp(P, N): a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); u = x * 5.5 + np.abs(((a / TAU * 4) % 1) - .5) * 1.1; z = np.abs(u % 1 - .5); k = mx(mx(fill(P, '#3a2fa8'), '#5b4de0', ss(.0, .2, z)), '#ffe23c', 1 - ss(.05, .09, z)); return np.where(g_[:, None], k, sil(P, N))
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .3, .75))
    # the cloud: fat puffs melted together
    B = fib(14, 3, .10); rb = np.random.default_rng(6).uniform(.42, .60, len(B)); BC = B * .74
    def rad(d): bb = BC @ d; disc = bb ** 2 - (BC ** 2).sum(1) + rb ** 2; t = np.where(disc > 0, bb + np.sqrt(np.maximum(disc, 0)), .45); k = 20.; return float(np.log(np.exp(t * k).sum()) / k)
    def cl(a, v): d = V([-math.cos(math.pi * v), math.sin(math.pi * v) * math.cos(a), math.sin(math.pi * v) * math.sin(a)]); return C + d * rad(d) * 1.0
    o = blob('cloud', cl, 26, 12); fine_ = lambda P: np.array([rad(q) for q in unit_rows(P - C)])
    def cloudp(P, N):
        d = unit_rows(P - C); r = np.linalg.norm(P - C, axis=1); j = (d @ B.T).argmax(1); u = np.einsum('ij,ij->i', P - C - BC[j], V([0, 0, 1.])[None]) / rb[j]; u = .55 * u + .60 * (P[:, 2] - C[2]) / 1.1; c = mx(fill(P, '#5a40e6'), '#ab98ff', ss(-.20, .45, u) * .95); c = mx(c, '#ffffff', ss(.35, .95, u) * .85); c = mx(c, '#23127a', ss(.1, .95, -u) * .85); c = mx(c, '#1c0f66', (1 - ss(.80, 1.00, r)) * .7)
        e = np.exp(-((np.abs(d[:, 1]) - 1.0) / .20) ** 2); k = np.abs(fbm(P * 1.7, 31, 2) - .5); c = mx(c, '#7de8ff', (1 - ss(.0, .035, k)) * ss(-.2, .5, -u) * .55); return mx(c, '#2a1590', e * .35)
    P_(o, cloudp, flat=False, both=True, texel=1.0, lit=.45, ao=.55, shine=.12, hisub=2)
    # cage: six bars, two crowns
    rs_ = [(1.62, .52), (1.80, .98), (2.22, 1.40), (2.82, 1.57), (3.42, 1.40), (3.84, .98), (4.02, .52)]; P0 = V([(x, 0, r) for x, r in rs_]); nr = [unit((x - 2.82, 0, r * .95)) for x, r in rs_]
    barp = lambda P, N: mx(sil(P, N), '#ffffff', np.exp(-((polar(P, 0, 0)[1] * 0 + np.abs(P[:, 0] - 2.82) - .02) / .03) ** 2) * .0)
    P_(strap('cbar', P0, nr, .20, .12, ch=.035, side=(0, 1, 0), caps=False), barp, clones=spin(6), both=True, texel=.8, shine=.75, lit=.3, nocull=True)
    P_(lathe('stud', [(.105, 0), (.065, .08), (0, .08)], 5, place((2.82, 0, 1.68), (0, 0, 1))), cop, clones=spin(6), both=True, texel=.7, shine=.75, lit=.2, nocull=True, hisub=0)
    P_(lathe('neck', [(.15, 1.33), (.28, 1.36), (.28, 1.53), (.62, 1.57), (.64, 1.70), (.30, 1.78)], 14, RX), lambda P, N: mx(cop(P, N), CUD, (np.abs(((P[:, 0] - 1.34) / .08) % 1 - .5) > .36) * (P[:, 0] < 1.55) * .7), both=True, texel=.85, shine=.75, lit=.3)
    P_(lathe('crown', [(.30, 3.86), (.62, 3.90), (.64, 4.03), (.26, 4.10)], 14, RX), cop, both=True, texel=.85, shine=.75, lit=.3)
    # a stack of porcelain and a copper ball on the end
    P_(lathe('coil', [(.20, 4.08), (.38, 4.135), (.20, 4.19), (.31, 4.245), (.16, 4.30)], 12, RX), lambda P, N: mx(fill(P, '#ffffff'), '#a9b6ea', (1 - ss(.20, .30, polar(P)[1])) * .7), both=True, texel=.8, shine=.6, lit=.4, flat=False)
    P_(ball('knob', (4.42, 0, 0), (.20, .20, .20), 2, 10, 6), cop, flat=False, both=True, texel=.7, shine=.9, lit=.3, hisub=1)
    # padlock
    lk = V([3.98, -.46, -.60]); Ml = place(lk + V([.02, -.06, -.30]), (0, .1, 1), (1, 0, 0)) @ S_(1.15)
    P_(board('lock', [(-.20, -.18), (-.10, -.24), (.10, -.24), (.20, -.18), (.20, .12), (-.20, .12)], -.09, .09, .035, Ml, back=1), lambda P, N: (lambda L: mx(mx(metal('#ffc832', '#b8641a', 2)(P, N), '#ffffff', (np.abs(L[:, 2] - .07) < .018) * .5), '#3a1a10', ((np.hypot(L[:, 0], L[:, 2] + .03) < .050) | ((np.abs(L[:, 0]) < .022) & (L[:, 2] < -.03) & (L[:, 2] > -.14))) * 1.))((np.c_[P, np.ones(len(P))] @ np.array(Ml.inverted()).T)[:, :3]), both=True, texel=1.2, shine=.7, lit=.4, nocull=True)
    P_(tube('shackle', [tuple(Ml @ Vector(q)) for q in ((-.12, 0, .10), (-.12, 0, .24), (0, 0, .33), (.12, 0, .24), (.12, 0, .10))], .035, 5, 2, cap=False)[0], sil, flat=False, both=True, texel=.6, shine=.8, lit=.3, nocull=True, hisub=0)
    # glow: angry eyes between the bars, front and back
    bv = bvh(o); node('bar_thunder__glow')
    for sy in (-1, 1):
        for sx in (-1, 1):
            ey = [(-.17, -.02), (-.10, -.13), (.05, -.165), (.17, -.09), (.20, .12)]; ey = ey if sx * -sy > 0 else [(-x, z) for x, z in ey]
            p, n = surf(bv, C, (sx * .235, sy, .02)); M = Matrix.Translation(V(p)) @ (R_('Z', 180) if sy > 0 else Matrix())
            e_ = board('eye', [(x * 1.45, z * 1.45) for x, z in ey], -.13, .10, .025, M); P_(e_, lambda P, N, q=V(p): mx(fill(P, '#ffd91c'), '#ffffff', 1 - ss(.06, .20, np.hypot(P[:, 0] - q[0], (P[:, 2] - q[2] + .06) * 1.3))), both=True, glow=True, texel=.8, hisub=0)
    node('bar_thunder__bolt')
    BO = [(-.10, 0), (-.20, .52), (-.02, .50), (-.10, 1.12), (.26, .42), (.07, .44), (.17, 0)]
    def boltp(M):
        Mi = np.array(M.inverted())
        def f(P, N): L = (np.c_[P, np.ones(len(P))] @ Mi.T)[:, :3]; c = mx(fill(P, '#ffb400'), '#ffe83a', ss(.6, .95, np.abs(N @ np.array(M.to_3x3())[:, 1]))); c = mx(c, '#ff7a10', ss(.3, .8, N @ np.array(M.to_3x3())[:, 0]) * .8); return mx(c, '#fffbd8', (1 - ss(.0, .5, L[:, 2])) * .7)
        return f
    for i, (p, d, k, fl) in enumerate((((-.42, -.25, .92), (-.45, -.10, 1), 1.0, 1), ((.62, .10, .92), (.62, .0, .9), 1.12, -1), ((.95, -.15, .35), (1, -.12, .30), .92, 1), ((.50, -.15, -.92), (.55, 0, -1), 1.05, 1), ((-.50, .15, -.95), (-.45, .1, -1), .85, -1))):
        d = unit(d); x = unit(V([d[2], 0, -d[0]])) * fl; M = place(C + V(p) * 1.08 - d * .12, d, x) @ S_(k); y = V(tuple(M.to_3x3() @ Vector((0, 1, 0)))); P_(board('bolt%d' % i, BO, -.085, .085, .035, M, back=1), boltp(M), both=True, glow=True, texel=.75, hisub=0)
    main_node()
def unit_rows(P): return P / np.maximum(np.linalg.norm(P, axis=1), 1e-6)[:, None]

# ################################################################# 9. MOON: it is cracking like an egg and something bright is inside; a flag on one, a crashed toy rocket in the other
def bar_moon():
    C = V([2.86, 0, 0]); R = 1.50; rs = np.random.default_rng(8); nu = 24
    gold = metal('#ffac22', '#cc5a0c', 3, scr=.2)
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); c = metal('#e6ecff', '#7683c0', 3, brush=(.3, 5, 5))(P, N); u, v = x * 6.2, a / TAU * 6 + np.floor(x * 6.2) * .5; q = np.stack([np.floor(u), np.floor(v), u * 0], 1); lx, ly = u % 1 - .5, v % 1 - .5; th = np.arctan2(ly, lx); st = np.hypot(lx, ly) < .17 * (1 + .55 * np.cos(5 * th)) + .06
        k = mx(mx(fill(P, '#1f2f9e'), '#3f5be0', ss(.4, .7, fbm(P * 3, 2, 2))), '#ffd84a', st * 1.); return np.where(g_[:, None], k, c)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .2, .75))
    # one jagged crack line all the way round, seen from the X axis
    zg = np.array([(1 if i % 2 else -1) * rs.uniform(.35, 1.) for i in range(nu)]) * .125; TE = lambda a: 1.86 + float(np.interp(a / TAU * nu, range(nu + 1), list(zg) + [zg[0]])) + .08 * math.sin(a * 2 + .5)
    CR = [((.10, -.86, .50), .40), ((-.45, -.62, -.62), .30), ((.02, .92, .30), .42), ((-.45, .45, .75), .26), ((-.2, .55, -.80), .34), ((-.62, -.70, .30), .20)]; CS = [((.18, -.95, -.25), .16), ((-.10, -.60, .80), .13), ((-.05, -.55, -.85), .15), ((-.70, -.30, -.62), .12), ((.2, .9, -.38), .17), ((-.55, .82, -.10), .13), ((.16, -.62, .78), .10), ((-.42, -.90, -.02), .11), ((-.75, .1, .65), .12), ((.8, -.5, .35), .26), ((.75, .3, -.62), .22), ((.86, .35, .35), .17), ((.7, -.35, -.62), .14)]
    D1, D2 = [(unit(d), r) for d, r in CR], [(unit(d), r) for d, r in CS]
    def H(P, small=True):
        d = unit_rows(P - C); h = (fbm(P * 1.6, 4, 3) - .5) * .06
        for q, r in (D1 + D2 if small else D1): k = np.arccos(np.clip(d @ q, -1, 1)) / r; h = h + r * (np.where(k < 1.02, -.26 + .44 * np.clip(k, 0, 1.02) ** 5, .20 * np.exp(-((k - 1.02) / .22) ** 2))) * (k < 1.9)
        return h
    def skin(P, N, off=0.):
        P = P - V([off, 0, 0]); d = unit_rows(P - C); n = fbm(P * 1.5, 9, 3); c = mx(fill(P, '#ffe9ae'), '#fff8dc', ss(.48, .68, n)); c = mx(c, '#dcc0f2', ss(.56, .70, 1 - n) * .8); c = carve(c, relief(P, N, H, .03) * 1.5, .7, .6, dark='#7a5cc4')
        for q, r in D1 + D2: k = np.arccos(np.clip(d @ q, -1, 1)) / r; c = mx(c, '#a57fe8', (1 - ss(.70, .97, k)) * .8); c = mx(c, '#7d5ed0', np.exp(-((k - .90) / .09) ** 2) * .55); c = mx(c, '#ffffff', np.exp(-((k - 1.06) / .08) ** 2) * .85)
        e, j = cells(P * 5.5, 3); c = mx(c, '#a994d8', (1 - ss(.10, .17, e / (.4 + j))) * (j > .55) * .6)
        return c
    def edge(P, N, off=0.): # broken face of the shell and the light that spills over the crack
        d = unit_rows(P - C - V([off, 0, 0])); r = np.linalg.norm(P - C - V([off, 0, 0]), axis=1); return d, r
    def shell(side):
        def f(a, v):
            q = min(1., v / .84); te = TE(a); th = q * te if side < 0 else math.pi - q * (math.pi - te); d = V([-math.cos(th), math.sin(th) * math.cos(a), math.sin(th) * math.sin(a)]); rr = R + (float(H((C + d * R)[None], False)[0]) if q < .98 else 0)
            return C + d * (rr if v <= .85 else R * (.90 if v < .95 else .80))
        return f
    nr = 9; far = ('#ffffff', '#7ff6ff')
    def moonp(off=0.):
        def p(P, N):
            c = skin(P, N, off); d, r = edge(P, N, off); a = np.arctan2(d[:, 2], d[:, 1]) % TAU; te = np.interp(a / TAU * nu, range(nu + 1), list(zg) + [zg[0]]) + 1.86 + .08 * np.sin(a * 2 + .5); th = np.arccos(np.clip(-d[:, 0], -1, 1)); inn = ss(R * .975, R * .93, r) * (np.abs(th - te) < .11); c = mx(c, '#6fe9ff', inn); c = mx(c, '#ffffff', ss(R * .88, R * .82, r) * .8 * (np.abs(th - te) < .3)); g = np.exp(-(np.abs(th - te) / .05) ** 1.3) * (1 - inn); return mx(c, '#5fd9ff', g * .8)
        return p
    for side, nm, off in ((-1, 'body', 0.), (1, 'cap', .36)):
        o = blob(nm, shell(side), nu, nr if side < 0 else 7, (True, False)); [setattr(v.co, 'x', v.co.x) for v in o.data.vertices]
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 8], context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
        hi = sculpt(o, lambda P, N: (H(P) - H(P, False)) * (np.linalg.norm(P - C, axis=1) > R * .93), 2); M = T_(off, 0, 0); 
        for z in (o, hi): z.data.transform(M)
        P_(o, moonp(off), flat=False, hi=hi, both=True, texel=1.0, lit=.5, ao=.75, shine=.15, nocull=True)
    # neck: a gold crescent cradles each moon
    P_(lathe('collar', [(.15, 1.24), (.24, 1.25), (.27, 1.29), (.27, 1.36), (.40, 1.39), (.46, 1.44), (.46, 1.52)], 14, RX), lambda P, N: mx(gold(P, N), '#1f2f9e', (np.abs(P[:, 0] - 1.325) < .03) * 1.), both=True, texel=.85, shine=.8, lit=.3)
    ot, inn_ = np.linspace(-118, 118, 13) * math.pi / 180, np.linspace(104, -104, 11) * math.pi / 180; ol = [(C[0] - .13 - math.cos(t) * 1.80, math.sin(t) * 1.78) for t in ot] + [(C[0] - math.cos(t) * (R + .02), math.sin(t) * (R + .02)) for t in inn_]
    def cresp(P, N): r = np.hypot(P[:, 0] - C[0], P[:, 2]); c = gold(P, N); e, j = np.abs(np.arctan2(P[:, 2], C[0] - P[:, 0])), 0; st = np.min([np.hypot(P[:, 0] - x, P[:, 2] - z) for x, z in [(C[0] - math.cos(t) * 1.69, math.sin(t) * 1.69) for t in (-.95, -.62, -.30, .30, .62, .95)]], 0); return mx(c, '#2a3fc4', (np.abs(N[:, 1]) > .8) * (st < .060) * 1.)
    P_(board('crescent', ol, -.21, .21, .05, None, back=1), cresp, both=True, texel=.85, shine=.85, lit=.4, ao=.7, nocull=True)
    # the light inside, and crystals of it poking out of the crack
    node('bar_moon__glow'); P_(blob('light', lambda a, v: C + V([-math.cos(math.pi * v) * 1.05 + .16, math.sin(math.pi * v) * math.cos(a) * 1.14, math.sin(math.pi * v) * math.sin(a) * 1.14]), 14, 7), lambda P, N: mx(mx(fill(P, '#28c8ff'), '#9ff6ff', ss(.4, .6, fbm(P * 3, 2, 3))), '#ffffff', ss(.55, .72, fbm(P * 3, 2, 3))), flat=False, both=True, glow=True, texel=.45, hisub=0)
    sh = []
    for i in range(7): a = TAU * i / 7 + .35; k = rs.uniform(.8, 1.15); p = C + V([.44 + .05 * math.sin(i * 2.1), math.cos(a) * 1.05, math.sin(a) * 1.05]); sh.append(lathe('sh', [(.10 * k, 0), (.13 * k, .28 * k), (0, .56 * k)], 5, place(p, (.12 * math.sin(i * 3), math.cos(a), math.sin(a)))))
    P_(join('shards', sh), lambda P, N: mx(fill(P, '#36d6ff'), '#ffffff', ss(1.1, 1.62, np.hypot(P[:, 1], P[:, 2]))), both=True, glow=True, texel=.6, hisub=0)
    node('bar_moon__spin', place((0, 0, 0), (1, 0, 0))); pb = []
    for i, (a, r, k) in enumerate(((.5, 1.78, .12), (1.9, 1.86, .08), (3.0, 1.76, .14), (4.25, 1.88, .09), (5.4, 1.80, .11))): pb.append(hull('pb', V([3.36 + .10 * math.sin(i * 2), math.cos(a) * r, math.sin(a) * r]) + fib(9, i, .2) * k, 0)[0])
    P_(join('pebbles', pb), lambda P, N: mx(fill(P, '#e9dcf6'), '#a78fdc', ss(-.2, .6, -N[:, 2])), both=True, texel=.7, nocull=True, shine=.1); main_node()
    # right: a toy rocket that came down nose first
    d = unit((-.10, -.34, 1.)); A = place(C + d * (R - .16), unit((.16, -.50, 1.)), (1, 0, 0)) @ S_(1.12); Ai = np.array(A.inverted()); loc = lambda P: (np.c_[P, np.ones(len(P))] @ Ai.T)[:, :3]
    def rockp(P, N): L = loc(P); z = L[:, 2]; a = np.arctan2(L[:, 1], L[:, 0]); c = fill(P, '#ffffff'); c = mx(c, '#ff3b30', (z < .16) * 1. + ((z > .66) & (z < .76)) * 1.); c = mx(c, '#c9d4f4', (z > .90) * 1.); w = np.hypot((a + 1.35) * .20, z - .47); c = mx(c, '#ffc52e', (w < .115) * 1.); c = mx(c, '#2a9bff', (w < .080) * 1.); return mx(c, '#d9f6ff', (np.hypot((a + 1.35) * .20 + .025, z - .50) < .025) * 1.)
    P_(lathe('rocket', [(.13, 0), (.20, .20), (.235, .45), (.20, .74), (.14, .90), (.17, .92), (.20, 1.04), (.13, 1.03), (0, .94)], 12, A), rockp, flat=False, texel=1.3, shine=.55, lit=.5, nocull=True)
    fn = board('fin', [(.14, .52), (.42, .86), (.44, 1.10), (.36, 1.12), (.15, .86)], -.04, .04, .02, None, back=1); P_(fn_ := (fn.data.transform(A), fn)[1], lambda P, N: mx(enamel('#ff3b30', 3, '#a8102a')(P, N), '#ffffff', ss(.6, 1, N[:, 2]) * .3), clones=[A @ R_('Z', z) @ A.inverted() for z in (120, 240)], texel=.9, shine=.5, nocull=True)
    # left: a flag with an egg on it and boot prints
    q = unit((-.30, -.42, .90)); b = V([-C[0], 0, 0]) + q * (R - .04); up = unit(q + V([0, 0, .8])); tp = b + up * 1.02; P_(tube('pole', [b, tp], .035, 6, 1)[0], sil_ := metal('#eef2ff', '#7683c0', 5), flat=False, texel=.6, shine=.7, nocull=True, hisub=0)
    P_(ball('ball', tuple(tp), (.065, .065, .065), 2, 7, 5), gold, flat=False, texel=.5, shine=.8, nocull=True, hisub=0); W, Hh = .92, .58; hx = V([-1, -.10, 0]); wave = lambda u: .10 * math.sin(u * 6.0) * u
    P_(sheet('flag', lambda u, v: tp - up * (.05 + Hh * v) + unit(hx) * (u * W) + V([0, -1, 0]) * wave(u) + V([0, 0, -.06]) * u * u, 7, 2, .035, .5), lambda P, N: (lambda u, z: mx(mx(mx(mx(fill(P, '#ff3f6e'), '#c41c58', ss(.0, .5, -np.cos(u * 6.0)) * .45), '#ffffff', (np.hypot((u - .52) * W / (.17 * (1 - .9 * (z - .0) * .8)), z / .21) < 1) * 1.), '#29c4ff', ((np.hypot((u - .47) * W + .02, z + .05) < .042) | (np.hypot((u - .57) * W, z - .04) < .035) | (np.hypot((u - .56) * W, z + .11) < .028)) * 1.), '#ffffff', ((np.abs(z) > Hh / 2 - .045)) * .9))((P - tp) @ unit(hx) / W, (P - tp) @ V([0, 0, 1.]) + .05 + Hh / 2 + .02), flat=False, texel=1.3, shine=.2, ao=.4, lit=.6, nocull=True, hisub=1)

# ################################################################# 10. PLANET: a ringed giant on one side, a tiny living world on the other, each in a brass globe stand
def bar_planet():
    X = 2.84; C = V([X, 0, 0]); R = 1.27; brass = metal('#ffae36', '#b8561a', 3, scr=.2); nR = unit((.60, -.40, .69)); cold = metal('#f4f7ff', '#7d8bd0', 6, scr=.2)
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); u = (x - .6) / .87; c = cold(P, N); k = mx(fill(P, '#12b5a5'), '#0b7d86', (np.abs((x * 9 + 0 * a) % 1 - .5) > .36) * .8); k = mx(k, '#ff7a3c', ((np.abs(u - .04) < .05) | (np.abs(u - .96) < .05)) * 1.); return np.where(g_[:, None], k, mx(c, '#ff7a3c', (x < .10) * (x > .05) * 1.))
    grip(rodp, shine=.55)
    # the stand: a flat brass hoop from pole to pole on the bar side, with a pin at each pole
    t0, t1 = np.linspace(-106, 106, 13) * math.pi / 180, np.linspace(106, -106, 13) * math.pi / 180; ol = [(X - math.cos(t) * 1.50, math.sin(t) * 1.50) for t in t0] + [(X - math.cos(t) * 1.345, math.sin(t) * 1.345) for t in t1]
    tick = lambda P, N: mx(brass(P, N), '#7a3a10', (np.abs(N[:, 1]) > .8) * (np.abs((np.arctan2(P[:, 2], X - P[:, 0]) * 9) % 1 - .5) < .10) * (np.hypot(P[:, 0] - X, P[:, 2]) > 1.42) * .9)
    P_(board('stand', ol, -.15, .15, .035, None, back=1), tick, both=True, texel=.85, shine=.85, lit=.4, ao=.7, nocull=True)
    P_(join('pins', [lathe('pin', [(.07, 1.20), (.07, 1.44), (.13, 1.47), (.13, 1.56), (.07, 1.62), (0, 1.64)], 9, T_(X, 0, 0) @ (Matrix() if s > 0 else R_('X', 180))) for s in (1, -1)]), brass, both=True, texel=.6, shine=.85, lit=.3, nocull=True, hisub=1)
    P_(lathe('collar', [(.15, 1.14), (.23, 1.15), (.26, 1.19), (.26, 1.27), (.33, 1.30), (.36, 1.34), (.36, 1.42)], 12, RX), lambda P, N: mx(brass(P, N), '#ff7a3c', (np.abs(P[:, 0] - 1.23) < .03) * 1.), both=True, texel=.8, shine=.8, lit=.3)
    ball_ = lambda nm, c, seg=20, rg=10, r=R: blob(nm, lambda a, v: c + V([math.sin(math.pi * v) * math.cos(a), math.sin(math.pi * v) * math.sin(a), math.cos(math.pi * v)]) * r, seg, rg)
    # right: gas giant. Everything is measured along the ring's axis
    e1 = unit(np.cross(nR, (0, 0, 1.))); e2 = np.cross(nR, e1); spot = unit(-.18 * nR + e1 * .15 + V([.12, -1, 0]) * .9)
    def gas(P, N):
        d = unit_rows(P - C); la = d @ nR; lo = np.arctan2(d @ e2, d @ e1); q = np.stack([np.cos(lo) * 1.3, np.sin(lo) * 1.3, la * 4.5], 1); w = (fbm(q, 3, 3) - .5); k = d - spot; sr = np.hypot((d @ unit(np.cross(nR, spot))) / 1.7, (d - spot) @ unit(nR - spot * (nR @ spot))) / .165 + 9 * (d @ spot < 0); la = la + .06 * w + .05 * np.exp(-(sr - 1.2) ** 2 * 2) * np.sign(la - spot @ nR)
        B_ = [(-1., '#7a2aa8'), (-.80, '#b13bd0'), (-.62, '#ff5f9e'), (-.46, '#ffd9b0'), (-.32, '#ff8a4a'), (-.16, '#ffe9c4'), (-.02, '#ff6a4f'), (.14, '#ffb35c'), (.28, '#fff0d2'), (.42, '#ff7a5a'), (.58, '#ff4f92'), (.74, '#c742c8'), (.88, '#7f2fb8')]; c = fill(P, B_[0][1])
        for z, col in B_[1:]: c = mx(c, col, ss(-.022, .022, la - z + .035 * np.sin(lo * 9 + z * 40) * 1.))
        st = noise(np.stack([np.cos(lo) * 2.2, np.sin(lo) * 2.2, la * 30], 1), 7); c = mx(c, '#ffffff', ss(.62, .8, st) * .35); c = mx(c, '#a8265e', ss(.62, .8, 1 - st) * .28)
        an = np.arctan2((d - spot) @ unit(nR - spot * (nR @ spot)), (d @ unit(np.cross(nR, spot))) / 1.7); sw = .5 + .5 * np.sin(an * 2 + sr * 7); s_ = mx(mx(fill(P, '#e0262e'), '#ff9a3c', ss(.4, .8, sw)), '#fff2c8', 1 - ss(.10, .32, sr)); c = np.where((sr < 1)[:, None], s_, c); c = mx(c, '#fff6e0', np.exp(-((sr - 1.12) / .10) ** 2) * .95); sh = d @ nR; return c
    P_(ball_('gas', C), gas, flat=False, texel=1.15, lit=.75, ao=.75, shine=.42, hisub=1)
    # left: a small world of its own. Land is lifted, the sea is glossy
    L0 = -C
    land = lambda d: fbm(d * 1.25 + V([.3, .1, .2]), 14, 4) - .505 + .22 * ss(.72, 1., d[:, 2]) - .30 * ss(.75, .95, -d[:, 2])
    o = ball_('world', L0, 24, 11); [setattr(v, 'co', Vector(L0 + (V(v.co) - L0) * (1 + .055 * float(ss(-.012, .03, land(unit_rows(V(v.co)[None] - L0)))[0])))) for v in o.data.vertices]
    def world(P, N):
        d = unit_rows(P - L0); h = land(d); n = fbm(d * 5, 4, 2); c = mx(fill(P, '#1273f2'), '#26d3ff', ss(-.075, -.012, h)); c = mx(c, '#0b46c8', ss(.10, .30, -h)); c = mx(c, '#ffffff', np.exp(-((h + .022) / .005) ** 2) * .7); c = mx(c, '#ffe08a', ss(-.012, -.006, h)); c = mx(c, '#58d62c', ss(.006, .012, h)); c = mx(c, '#1fa53c', ss(.05, .09, h + (n - .5) * .05)); c = mx(c, '#a8ee4a', ss(.52, .62, n) * (h > .012) * .6); return mx(c, '#ffffff', ss(.90, .915, -d[:, 2] + (n - .5) * .08))
    P_(o, world, flat=False, hi=sculpt(o, lambda P, N: ss(-.012, .02, land(unit_rows(P - L0))) * .03, 2), texel=1.15, lit=.75, ao=.75, shine=lambda P, N: np.where(land(unit_rows(P - L0)) < -.012, .55, .12), nocull=False)
    # on it: a house with a smoking chimney, trees and drifting clouds
    def on(d, lift=1.05, s=1., tw=0): d = unit(d); return place(L0 + d * R * lift, d, (1, .2, 0)) @ R_('Z', tw) @ S_(s)
    H_ = on((-.10, -.42, .90), 1.03, 1.05, 20); P_(beam('house', tuple(H_ @ Vector((-.21, 0, .12))), tuple(H_ @ Vector((.21, 0, .12))), .34, .34, tuple(H_.to_3x3() @ Vector((0, 0, 1))), .02)[0], lambda P, N: (lambda L: mx(mx(mx(fill(P, '#fff4dc'), '#8a4a24', ((np.abs(L[:, 0]) < .055) & (L[:, 2] < .19)) * 1.), '#ffd23c', ((np.abs(np.abs(L[:, 0]) - .135) < .035) & (np.abs(L[:, 2] - .16) < .04)) * 1.), '#d9b98a', (1 - ss(.0, .06, L[:, 2])) * .6))((np.c_[P, np.ones(len(P))] @ np.array(H_.inverted()).T)[:, :3]), texel=1.1, ao=.6, lit=.5, shine=.1, nocull=True)
    rf = lathe('roof', [(.36, .27), (.35, .31), (.10, .52), (0, .52)], 4, H_ @ Matrix.Diagonal((1.0, .86, 1, 1)), phase=.5); P_(rf, lambda P, N: mx(enamel('#ff4636', 3, '#a81a30')(P, N), '#a81a30', (np.abs(((P[:, 2]) * 13) % 1 - .5) > .38) * .45), texel=.9, ao=.6, lit=.5, shine=.3, nocull=True)
    P_(beam('chim', tuple(H_ @ Vector((.13, .03, .36))), tuple(H_ @ Vector((.13, .03, .60))), .10, .10, tuple(H_.to_3x3() @ Vector((1, 0, 0))), .015)[0], '#c9704a', texel=.6, ao=.5, nocull=True)
    tr, tk = [], []
    for i, (d, s) in enumerate((((-.52, -.45, .72), 1.), ((.30, -.55, .78), .85), ((-.72, -.55, .30), .8), ((.10, .50, .86), 1.), ((-.45, .62, .62), .9))): M = on(d, 1.03, s * 1.15); tk.append(lathe('tk', [(.045, -.05), (.035, .16)], 5, M)); tr.append(lathe('tr', [(.05, .10), (.17, .13), (.18, .20), (.09, .34), (.125, .35), (.0, .58)] if i % 2 else [(.08, .12), (.18, .20), (.19, .32), (.12, .43), (0, .47)], 7, M))
    P_(join('trees', tr), lambda P, N: mx(mx(fill(P, '#1fae3c'), '#8fe83c', ss(.2, .9, N[:, 2]) * .8), '#0c6f3a', ss(.2, .9, -N[:, 2]) * .7), flat=False, texel=.7, ao=.5, lit=.5, nocull=True, shine=.12, hisub=0); P_(join('trunks', tk), '#8a4f2a', flat=False, texel=.4, nocull=True, hisub=0)
    cl = []
    for d, s in (((-.42, -.90, .10), 1.), ((.45, -.80, -.36), .85), ((-.2, .95, .1), 1.)): M = on(d, 1.13, s * 1.15); cl += [(lambda b_: (b_.data.transform(M), b_)[1])(ball('c', (x, y, 0), (k * 1.25, k * .85, k * .55), 2, 7, 4, None)) for x, y, k in ((-.15, .0, .15), (.05, .05, .20), (.24, .0, .13))]
    P_(join('clouds', cl), lambda P, N: mx(fill(P, '#ffffff'), '#b9cdf6', ss(.0, .9, -N[:, 2]) * .8), flat=False, texel=.7, ao=.35, lit=.5, nocull=True, shine=.15, hisub=0)
    # rings: own nodes, they spin about their axis
    A = place(C, nR, (1, 0, 0)); Z = Z180; Ai = np.array(A.inverted()); pal = lambda P, M: np.linalg.norm(P - V(M.translation), axis=1)
    def ringp(M, cols, spk):
        def f(P, N):
            r = pal(P, M); t = (r - 1.55) / .55; c = fill(P, cols[0])
            for z, col in cols[1:]: c = mx(c, col, ss(-.012, .012, t - z))
            g_ = noise(np.stack([r * 38, r * 0, r * 0], 1), 5); c = mx(c, '#ffffff', ss(.6, .8, g_) * .35); L = np.array(M.inverted()); q = (np.c_[P, np.ones(len(P))] @ L.T)[:, :3]; e, j = cells(q * 9, 3); c = mx(c, spk, (1 - ss(.12, .2, e / (.4 + j))) * (j > .6) * .8); un = ss(.1, .5, -(N @ V(np.array(M.to_3x3())[:, 2]))); return mx(np.clip(c * (1 + un[:, None] * .7), 0, 1), '#ffffff', un * .10)
        return f
    pr1, pr2 = [(1.55, -.045), (1.87, -.045), (1.87, .045), (1.55, .045), (1.55, -.045)], [(1.95, 0), (2.03, -.04), (2.10, 0), (2.03, .04), (1.95, 0)]
    for nm, M, cols, spk in (('ringR', A, ['#ffd27a', (.12, '#ff9a5c'), (.24, '#fff0cf'), (.36, '#e85f9e'), (.48, '#ffc46a'), (.62, '#8a45d6'), (.80, '#ffe6b8'), (.92, '#ff8a5c')], '#ffffff'), ('ringL', Z @ A, ['#a8f4ff', (.15, '#4fb8ff'), (.30, '#f0fdff'), (.44, '#6fe4ff'), (.62, '#4f86ff'), (.80, '#e4faff'), (.92, '#9fd0ff')], '#ffffff')):
        node('bar_planet__' + nm, M); rp = ringp(M, cols, spk)
        for k, pr in enumerate((pr1, pr2)): P_(lathe(nm + str(k), pr, 24, M), rp, flat=False, texel=.85 if k == 0 else .7, ao=.1, lit=.1, shine=.3, nocull=True, hisub=0)
        ch = [hull('ice', V(M @ Vector((math.cos(a) * r, math.sin(a) * r, z))) + fib(9, i, .2) * k, 0)[0] for i, (a, r, z, k) in enumerate(((.4, 1.92, .10, .09), (2.2, 1.74, .11, .08), (3.3, 2.06, -.08, .10), (5.1, 1.90, .10, .11), (4.2, 1.70, .09, .06)))]; P_(join('ices', ch), lambda P, N, nm=nm: mx(fill(P, '#ffe2c0' if nm == 'ringR' else '#ffffff'), '#c07ad8' if nm == 'ringR' else '#7fb0ff', ss(-.2, .7, -N[:, 2])), texel=.6, nocull=True, shine=.4, ao=.3, hisub=0)
        # one tiny moon per ring
        m = V(M @ Vector((-1.20, -1.72, .10) if nm == 'ringR' else (1.3, -1.62, .08))); P_(ball('moon' + nm, tuple(m), (.21, .21, .21), 2, 8, 5), lambda P, N, m=m, nm=nm: (lambda e, j: mx(mx(fill(P, '#c9b6ff' if nm == 'ringR' else '#ffe7a8'), '#7a5cd0' if nm == 'ringR' else '#d99a4a', (1 - ss(.2, .3, e)) * .8), '#ffffff', np.exp(-((e - .33) / .04) ** 2) * .6))(*cells((P - m) * 7, 5)), flat=False, texel=1., nocull=True, shine=.2, ao=.3, lit=.6, hisub=0)
    main_node()

# ################################################################# 11. STAR: two fat golden stars with a little sun burning in the middle, flames licking out between the points
def bar_star():
    C = V([2.80, 0, 0]); RO, RI, DP = 1.86, .98, .60; rose = metal('#ff9ad0', '#b03a8c', 4, scr=.2)
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); c = metal('#fff3d6', '#e09a5a', 3, brush=(.3, 5, 5), scr=.2)(P, N); u = (x * 3.2 + a / TAU * 2 * np.sign(P[:, 0])) % 1; H_ = ['#ff3f6e', '#ff8a2a', '#ffdf3a', '#45d64a', '#2aa8ff', '#9a4dff']; k = fill(P, H_[0]); q = u * 6
        for i in range(1, 6): k = mx(k, H_[i], ss(i - .06, i + .06, q))
        return np.where(g_[:, None], mx(k, '#ffffff', np.exp(-((q % 1 - .3) / .10) ** 2) * .25), c)
    grip(rodp, shine=.6)
    # outline of a star with round tips and soft valleys, points at 0, 72 ... degrees: one points straight out, a valley takes the rod
    def rho(a):
        s = (a / TAU * 5) % 1; t = min(s, 1 - s) * 2; L = math.hypot(RO - RI * math.cos(TAU / 10), RI * math.sin(TAU / 10)); th = t * TAU / 10; p = RO * RI * math.sin(TAU / 10) / (RO * math.sin(th) + RI * math.sin(TAU / 10 - th)); return min(p, RO * .945 / math.cos(th) if t < .3 else 9)
    cols = [0, .10, .32, .5, .68, .90]; AN = [TAU / 5 * (k + c) for k in range(5) for c in cols]; nu = len(AN)
    PR = [(.60, .92), (.72, 1.16), (.92, .60), (1.0, .24), (1.0, -.24), (.92, -.60), (.72, -1.16), (.60, -.92)] # (how far out, how deep): a dish in the middle for the sun, a fat rolled border
    vs, f, u = [], [], []
    for k, d in PR:
        for a in AN: tip = (rho(a) - RI) / (RO - RI); r = rho(a) * k if k > .8 else k; dd = DP * d * (1 - .42 * tip * (k ** 2) * (k > .8)) ; vs.append(C + V([math.cos(a) * r, -dd, math.sin(a) * r]))
    for j in range(len(PR) - 1):
        for i in range(nu):
            l = (i + 1) % nu; q = [j * nu + i, j * nu + l, (j + 1) * nu + l, (j + 1) * nu + i]; f.append(q)
            if j < 3: u.append([(vs[z][0] - C[0], vs[z][2]) for z in q])
            elif j > 3: u.append([(vs[z][0] - C[0] + 4, vs[z][2]) for z in q])
            else: u.append([((i + e) * .33, 2.4 + (0 if y else .30)) for e, y in ((0, 0), (1, 0), (1, 1), (0, 1))])
    o = build_mesh('star', vs, f, u, out=lambda c: V([c[0] - C[0], (c[1]) * 2.2, c[2]]) if np.hypot(c[0] - C[0], c[2]) > .72 else V([C[0] - c[0], c[1] * 1.5, -c[2]]))
    def starp(P, N):
        q = P - C; a = np.arctan2(q[:, 2], q[:, 0]) % TAU; r = np.hypot(q[:, 0], q[:, 2]); s = (a / TAU * 5) % 1; t = np.minimum(s, 1 - s) * 2; th = t * TAU / 10; p = RO * RI * math.sin(TAU / 10) / (RO * np.sin(th) + RI * np.sin(TAU / 10 - th)); k = r / p; tip = ss(.55, 1.75, r)
        c = mx(fill(P, '#ffdc34'), '#ffb912', ss(1.0, 1.6, r)); c = mx(c, '#fff4b0', (1 - ss(.70, 1.05, r)) * .9); c = mx(c, '#fff3a8', np.exp(-((r - .72) / .03) ** 2) * .9); c = mx(c, '#fff0a0', ss(.45, .95, N[:, 2]) * .55); c = mx(c, '#ff8e1c', ss(.05, .85, -N[:, 2]) * .85); c = mx(c, '#ffab1a', (1 - ss(.25, .55, np.abs(N[:, 1]))) * (N[:, 2] < .3) * .5); f = np.abs(N[:, 1]) > .30
        c = mx(c, '#ff8a00', f * np.exp(-((k - .84) / .025) ** 2) * .85); c = mx(c, '#fffbd0', f * np.exp(-((k - .895) / .025) ** 2) * .9); rd = np.abs(s - .5) * 2; ln = np.minimum(s, 1 - s) * TAU / 5 * r; c = mx(c, '#fffbe0', f * (1 - ss(.010, .035, ln)) * (r > .76) * (k < .80) * .9)
        for rr, w in ((1.02, .070), (1.27, .050), (1.46, .034)): c = mx(c, '#ff5f2a', f * (np.hypot(ln - .15 * (1.75 - rr) / .9, r - rr) < w) * 0.)
        return c
    P_(o, starp, flat=False, both=True, texel=1.15, shine=.50, lit=.25, ao=.6, hisub=2)
    P_(lathe('neck', [(.15, 1.28), (.24, 1.29), (.27, 1.33), (.27, 1.42), (.36, 1.45), (.40, 1.50), (.40, 1.62), (.30, 1.72), (.36, 1.95)], 14, RX), lambda P, N: mx(rose(P, N), '#ffffff', (np.abs(P[:, 0] - 1.375) < .03) * .9), both=True, texel=.85, shine=.75, lit=.35)
    # a rosy collar that hugs the valley, and rivets shaped like tiny stars
    # glow: the sun itself, front and back, with flares; flames in the valleys
    node('bar_star__glow')
    def sunp(P, N): r = np.hypot(P[:, 0] - C[0], P[:, 2]); c = HOT(P, 7, 3.4, '#ff7a00', '#ffc31a', '#fff7b0'); c = mx(c, '#fffde0', (1 - ss(.0, .48, r)) * .75); return mx(c, '#ff4d00', ss(.48, .66, r) * .8)
    P_(blob('sun', lambda a, v: C + V([math.sin(math.pi * v) * math.cos(a) * .80, -math.cos(math.pi * v) * 1.0, math.sin(math.pi * v) * math.sin(a) * .80]), 16, 9), sunp, flat=False, both=True, glow=True, texel=.7, hisub=0)
    def flame(nm, a0, L, w, bend): # a fat curling tongue in the XZ plane
        c0 = V([math.cos(a0), 0, math.sin(a0)]); s0 = V([-math.sin(a0), 0, math.cos(a0)]); K = [C + c0 * (.72 + L * t) + s0 * bend * (math.sin(t * 3.6) * .34 + t * t * .10) for t in (0, .30, .56, .80, 1.)]; return tube(nm, K, [w * .9, w * 1.15, w * .92, w * .50, w * .05], 6, 1, cap=False, flat=.75)[0]
    def flp(P, N): r = np.hypot(P[:, 0] - C[0], P[:, 2]); c = mx(fill(P, '#ffe04a'), '#ff8a10', ss(.95, 1.35, r)); c = mx(c, '#ff3d16', ss(1.35, 1.85, r)); return mx(c, '#fff8c8', (1 - ss(.85, 1.10, r)))
    k = 0
    for i, an in enumerate((36, 108, 252, 324)):
        for da, L, w, b in ((0, 1.12, .30, 1 if i % 2 else -1), (-15, .80, .20, -1), (15, .84, .20, 1)): P_(flame('fl%d' % k, math.radians(an + da), L, w, b), flp, flat=False, both=True, glow=True, texel=.65, hisub=0); k += 1
    # little stars that keep it company: they circle the bar
    node('bar_star__spin', place((0, 0, 0), (1, 0, 0))); ms = []
    for x, r, a, k in ((2.05, 1.62, .5, .20), (3.75, 1.50, 2.6, .24), (2.35, 1.75, 4.4, .17)): m = [(math.cos(TAU * j / 10 + math.pi / 2) * (k if j % 2 == 0 else k * .52), math.sin(TAU * j / 10 + math.pi / 2) * (k if j % 2 == 0 else k * .52)) for j in range(10)]; ms.append(board('ms', m, -.06, .06, .04, T_(x, -math.sin(a) * r, math.cos(a) * r) @ R_('Y', a * 40), back=1))
    P_(join('ministars', ms), lambda P, N: mx(mx(fill(P, '#fff27a'), '#ffffff', ss(.5, 1, np.abs(N[:, 1])) * .4), '#ffb21a', (np.abs(N[:, 1]) < .5) * .8), both=True, glow=True, texel=.7, hisub=0, uv='smart'); main_node()

# ################################################################# 12. BLACK HOLE: pure dark ball, bent ring of light, a whirling disc and the things that fell in
def bar_hole():
    C = V([2.86, 0, 0]); R = 1.12; nD = unit((.60, -.34, .72)); dk = metal('#4a3d8c', '#1a1240', 3, scr=.2); neon = '#3df5ff'
    def rodp(P, N): # the metal itself is being pulled in: streaks wind faster towards the heads
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); s = np.sin(a * 2 + np.sign(P[:, 0]) * x * x * 5.); c = mx(mx(dk(P, N), '#8f6bff', ss(.2, .9, s) * .7), neon, ss(.90, .98, s)); u, v = x * 7 + a / TAU * 5, x * 7 - a / TAU * 5; k = np.maximum(np.abs(u % 1 - .5), np.abs(v % 1 - .5)); q = mx(fill(P, '#1d1440'), '#5a35c8', 1 - ss(.1, .4, k)); q = mx(q, '#ff4fd8', ss(.43, .47, k)); return np.where(g_[:, None], q, c)
    grip(rodp, shine=.6)
    # neck: a trumpet of metal stretched towards the hole, held by three curved claws with neon edges
    pr = [(.15, 1.18), (.23, 1.19), (.26, 1.24), (.26, 1.33), (.21, 1.38), (.24, 1.50), (.36, 1.66), (.56, 1.80), (.52, 1.88)]
    def neckp(P, N): a, r = polar(P); s = np.sin(a * 5 + P[:, 0] * 9); c = mx(dk(P, N), '#9a78ff', ss(.1, .9, s) * .7); c = mx(c, neon, ss(.86, .97, s) * (P[:, 0] > 1.42)); return mx(c, '#ff4fd8', (np.abs(P[:, 0] - 1.285) < .03) * 1.)
    P_(lathe('neck', pr, 16, RX), neckp, flat=False, both=True, texel=.9, shine=.7, lit=.35, hisub=1)
    th = np.linspace(28, 116, 7) * math.pi / 180; Rc = [1.42, 1.60, 1.74, 1.84, 1.90, 1.93, 1.98]; w = [.32, .42, .42, .36, .28, .18, .04]; tk = [.14, .15, .16, .15, .13, .10, .07, .02]
    pts = [C + V([-math.cos(t) * r, 0, math.sin(t) * r]) for t, r in zip(th, Rc)]; nn = [V([-math.cos(t), 0, math.sin(t)]) for t in th]; pts = [V([1.62, 0, .34])] + pts; nn = [V([-.6, 0, .8])] + nn; w = [.26] + w
    def clawp(P, N): c = dk(P, N); c = mx(c, '#8a6bff', ss(.3, .9, N[:, 2]) * .4); y = np.min([np.abs((P @ V(np.array(R_('X', a).to_3x3())))[:, 1]) + 9 * ((P @ V(np.array(R_('X', a).to_3x3())))[:, 2] < 0) for a in (0,)], 0); wd = np.interp(P[:, 0], [p[0] for p in pts], [z / 2 for z in w]) if True else 0; return mx(c, neon, (np.abs(y - wd + .035) < .018) * 1.)
    P_(strap('claw', pts, nn, w, tk, ch=.035, side=(0, 1, 0)), clawp, clones=[R_('X', 120), R_('X', 240)], both=True, texel=.9, shine=.7, lit=.35, nocull=True)
    # the hole: nothing comes back from it, not even a highlight, so it lives with the glow parts. Then light bent round it, thicker above
    node('bar_hole__glow')
    P_(blob('hole', lambda a, v: C + V([math.sin(math.pi * v) * math.cos(a), math.sin(math.pi * v) * math.sin(a), math.cos(math.pi * v)]) * R, 20, 11), lambda P, N: fill(P, '#040110'), flat=False, both=True, texel=.2, glow=True, hisub=0)
    def halo(nm, y, ri, ro, seg=28): # ring in the XZ plane, wider at the top, open where the neck comes in
        vs, f, u = [], [], []
        for i in range(seg):
            a = TAU * i / seg; k = .5 + .5 * math.sin(a); ro_ = ri + (ro - ri) * (.38 + .62 * k ** 1.3) * (1 + .05 * math.sin(a * 5 + 1)); 
            for r, yy in ((ri, -.045), (ro_, -.0), (ri, .045)): vs.append(C + V([math.cos(a) * r, y + yy, math.sin(a) * r]))
        for i in range(seg):
            l = (i + 1) % seg
            for j in range(3): p = (j + 1) % 3; f.append([i * 3 + j, l * 3 + j, l * 3 + p, i * 3 + p]); u.append([(i * .22, j * .7), (i * .22 + .22, j * .7), (i * .22 + .22, j * .7 + (.6 if j < 2 else .1)), (i * .22, j * .7 + (.6 if j < 2 else .1))])
        return build_mesh(nm, vs, f, u)
    def fire(t, a, s, tw=2.2, fr=3.): # t 0 inside .. 1 outside, wound-up streaks
        q = a + tw * t; n = fbm(np.stack([np.cos(q) * fr, np.sin(q) * fr, t * 9], 1), s, 3); n2 = noise(np.stack([np.cos(q) * 2, np.sin(q) * 2, t * 26], 1), s + 5); c = np.tile(hexc('#fffbe6'), (len(t), 1))
        for z, col in ((.10, '#ffe27a'), (.28, '#ff9d2e'), (.50, '#ff4a4a'), (.70, '#e02ac8'), (.90, '#7a2cff')): c = mx(c, col, ss(z - .09, z + .09, t + (n - .5) * .34))
        c = mx(c, '#ffffff', ss(.62, .85, n2) * .55 * (1 - t * .6)); return mx(c, '#8a1a9a', ss(.62, .82, 1 - n2) * .45 * ss(.2, .6, t))
    def halop(P, N): q = P - C; r = np.hypot(q[:, 0], q[:, 2]); a = np.arctan2(q[:, 2], q[:, 0]); return fire(np.clip((r - R * 1.06) / .55, 0, 1), a, 3, .6, 2.)
    P_(halo('halo', 0., R * 1.05, 1.74), halop, flat=False, both=True, glow=True, texel=.9, hisub=0)
    # the disc: three trailing arms, own node, spins
    A = place(C, nD, (1, 0, 0)); node('bar_hole__discR', A, twin='bar_hole__discL'); seg = 36; Ai = np.array(A.inverted()); loc = lambda P: (np.c_[P, np.ones(len(P))] @ Ai.T)[:, :3]
    ro = lambda a: 1.74 + .46 * ((a / TAU * 3) % 1) ** 1.6; rows = [(0, 1.24, .02), (1, .25, .075), (1, .62, .06), (1, 1., .0), (1, .62, -.06), (1, .25, -.075)]; vs, f, u = [], [], []
    AA = [TAU * (k + s) / 3 for k in range(3) for s in (0, .12, .24, .36, .48, .60, .72, .84, .93, .985)]; seg = len(AA)
    for a in AA:
        for m, r, z in rows: rr = r if m == 0 else 1.24 + (ro(a) - 1.24) * r; a_ = a + (0 if m == 0 else .42 * r * r * ((a / TAU * 3) % 1) ** 3); vs.append(V(A @ Vector((math.cos(a_) * rr, math.sin(a_) * rr, z + .05 * math.sin(a * 3) * (rr - 1.2)))))
    m = len(rows); L_ = [V(A.inverted() @ Vector(v)) for v in vs]
    for i in range(seg):
        l = (i + 1) % seg
        for j in range(m): p = (j + 1) % m; q = [i * m + j, l * m + j, l * m + p, i * m + p]; f.append(q); u.append([(L_[z][0] + (5 if j >= 3 else 0), L_[z][1]) for z in q])
    def discp(P, N): L = loc(P); r = np.hypot(L[:, 0], L[:, 1]); a = np.arctan2(L[:, 1], L[:, 0]) % TAU; return fire(np.clip((r - 1.24) / (1.92 - 1.24), 0, 1), -a, 11, 2.4, 3.2)
    P_(build_mesh('disc', vs, f, u), discp, flat=False, both=True, glow=True, texel=1.0, hisub=0)
    main_node()
    # what fell in: a rubber duck, an egg and the traffic cone from the tyre; they circle on the disc's own node
    node('bar_hole__spinR', A, twin='bar_hole__spinL'); at = lambda a, r, z, s, tilt=(0, 0, 0): A @ T_(math.cos(a) * r, math.sin(a) * r, z) @ R_('Z', math.degrees(a) + 90) @ Euler(tilt).to_matrix().to_4x4() @ S_(s)
    D_ = at(-2.05, 1.92, .20, 1.25, (.25, -.15, 0)); du = [ball('b', (0, 0, 0), (.21, .15, .13), 2, 8, 6), ball('h', (.13, 0, .19), (.115, .11, .11), 2, 8, 5)]; tl = lathe('t', [(.07, 0), (0, .16)], 5, place((-.17, 0, .05), (-1, 0, .7))); bk = lathe('bk', [(.055, 0), (.045, .06), (0, .085)], 6, place((.225, 0, .175), (1, 0, -.1))); duck = join('duck', du + [tl, bk]); duck.data.transform(D_); Di = np.array(D_.inverted())
    def duckp(P, N): L = (np.c_[P, np.ones(len(P))] @ Di.T)[:, :3]; c = mx(fill(P, '#ffd91c'), '#ff9d12', ss(.1, .9, -N @ V(np.array(D_.to_3x3())[:, 2]) / 1.25) * .7); c = mx(c, '#ff5a1c', (L[:, 0] > .232) * (L[:, 2] > .08) * 1.); return mx(c, '#1a1030', (np.hypot(L[:, 0] - .19, L[:, 2] - .225) < .028) * 1.)
    P_(duck, duckp, flat=False, both=True, texel=1.3, shine=.5, ao=.4, lit=.4, nocull=True, hisub=1)
    E_ = at(.15, 2.02, .14, 1., (.9, .5, 0)); eg = ball('egg', (0, 0, 0), (.13, .13, .26), 2, 9, 7); eg.data.transform(E_); P_(eg, lambda P, N: mx(fill(P, '#fff4e2'), '#ff6aa8', (lambda e, j: (e < .22) * 1.)(*cells(P * 6.5, 9))), flat=False, both=True, texel=1.1, shine=.45, ao=.4, lit=.5, nocull=True, hisub=1)
    K_ = at(1.9, 1.98, .02, .62, (.5, .3, 0)); cn = lathe('cone', [(.30, 0), (.30, .06), (.20, .07), (.05, .62), (0, .62)], 9, K_); Ki = np.array(K_.inverted()); P_(cn, lambda P, N: (lambda z: mx(fill(P, '#ff6a12'), '#ffffff', ((z > .20) & (z < .34)) * 1. + ((z > .45) & (z < .54)) * 1.))((np.c_[P, np.ones(len(P))] @ Ki.T)[:, 2]), both=True, texel=1.0, shine=.35, ao=.4, lit=.5, nocull=True)
    main_node()

BARS1 = ['timber', 'boulder', 'iron', 'tyre', 'gold', 'crystal']; BARS2 = ['magma', 'thunder', 'moon', 'planet', 'star', 'hole']
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['slim']: [slim(p) for p in a[1:]]
    else:
        want = a[0] if a else 'bars1'; size, spp = int(a[1]) if len(a) > 1 else 1024, int(a[2]) if len(a) > 2 else 16; L = {'bars1': BARS1, 'bars2': BARS2}.get(want)
        if L: build(want, [globals()['bar_' + k] for k in L], size=size, spp=spp)
        else: build('bars_dev/' + want.replace(',', '+'), [globals()[k] for k in want.split(',')], size=size, spp=spp)
