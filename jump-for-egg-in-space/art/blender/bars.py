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
def node(name, M=None): global NODE; NODE = name; SPECS[name] = {'M': M or Matrix(), 'parent': ASSET}   # M = resting place of the moving part; its spin axis is its own Z here (Y in the game)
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
    P = V(pts, float); N_ = V([unit(n) for n in nrm]); n = len(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); vs = []; W = w if hasattr(w, '__len__') else [w] * n; sec = lambda w: [(-w / 2, 0), (-w / 2, t - ch), (-w / 2 + ch, t), (w / 2 - ch, t), (w / 2, t - ch), (w / 2, 0)]; m = 6
    for i in range(n): b = unit(np.cross(unit(T[i]), N_[i])) if side is None else V(side, float); vs += [P[i] + b * x + N_[i] * y for x, y in sec(W[i])]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]; d = np.r_[0, np.cumsum([t - ch, ch * 1.4, max(W) - 2 * ch, ch * 1.4, t - ch])]; fc, uv = [], []
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(m - 1): fc.append([i * m + k, i * m + k + 1, j * m + k + 1, j * m + k]); uv.append([(d[k], s[i]), (d[k + 1], s[i]), (d[k + 1], s[i + 1]), (d[k], s[i + 1])])
    if not closed and caps:
        for i, o in ((0, -.3), (n - 1, s[-1] + .3)): fc.append([i * m + k for k in range(m)]); uv.append([(x + max(W) / 2, o + y * (1 if i else -1)) for x, y in sec(W[i])])
    o = build_mesh(name, vs, fc, uv, out=lambda c: N_[((P - c) ** 2).sum(1).argmin()]); return o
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
                if p.node != nd: continue
                gl = gl or p.glow; Ms = [Matrix()] + p.clones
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
    o = lathe('log', prof, 13, M, wob=wob); hi = sculpt(o, lambda P, N: (bark(P) - .8) * .05 * side(P, N), 3)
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
    rp = [(.15, 1.40)] + [q for i in range(3) for q in ((.245 + .02 * i, 1.425 + .105 * i), (.255 + .02 * i, 1.47 + .105 * i), (.195, 1.505 + .105 * i))] + [(.15, 1.74)]
    def ropep(P, N): a, r = polar(P); s = ((a / TAU * 9 + P[:, 0] * 10) % 1); c = mx(fill(P, '#f2dca6'), '#a9763c', 1 - ss(.05, .30, np.minimum(s, 1 - s))); c = mx(c, '#fff6d6', np.exp(-((s - .5) / .14) ** 2) * .5); return mx(c, '#6e431f', (1 - ss(.19, .225, r)) * .8)
    P_(lathe('rope', rp, 12, RX), ropep, flat=False, both=True, texel=.8, shine=.04, lit=.4, hisub=1)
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
        P_(lathe('cap%d' % i, [(.04, .12), (.17, .11), (.185, .15), (.14, .25), (0, .30)], 10, Mt), cap, flat=False, texel=1.1, nocull=True, shine=.45)

# ################################################################# 2. BOULDER: two cracked rocks stapled together with iron, moss on top
def bar_boulder():
    ST = dict(shine=.62, lit=.4, ao=.85); irn = metal('#5b6490', '#2c2f56', 7)
    def rodp(P, N): c = metal('#7d88b8', '#3f4678', 3, brush=(.5, 4, 4))(P, N); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); return np.where(g_[:, None], wrap(P, '#a5612f', '#54270f', '#dc9a56', 5.5), c)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .15, .65))
    C = V([2.52, 0, 0]); rs = np.random.default_rng(12); D = fib(27, 5, .10); PT = C + D * (.99 * rs.uniform(.93, 1.09, len(D)))[:, None] * V([.98, .97, .97]); o, F = hull('rock', PT, .075, 2, 9); bv = bvh(o); tone = rs.uniform(0, 1, len(F))
    CR = [[(-.55, -.62, .75), (-.25, -.80, .48), (.05, -.88, .42), (.12, -1, .08), (.42, -.92, -.10), (.50, -.85, -.42)], [(.05, -.88, .42), (.35, -.80, .55), (.62, -.60, .52)], [(.6, .62, .72), (.30, .85, .42), (.02, .95, .28), (-.12, 1., -.12), (-.42, .9, -.28)], [(.02, .95, .28), (-.35, .82, .45), (-.6, .6, .55)]]
    dirs = lambda P: (P - C) / np.linalg.norm(P - C, axis=1)[:, None]; ck = lambda P: np.min([seam(dirs(P), q, w, .004) for q, w in zip(CR, (.050, .03, .050, .03))], 0)
    # a spiral sea shell in the front of the stone, a carved egg on the back
    FS = [unit((-.18, -.80, -.42)), unit((.42, .86, -.12))]
    def shellh(P):
        d = dirs(P) - FS[0]; u = unit(np.cross(FS[0], (0, 0, 1.))); w = np.cross(u, FS[0]); x, z = d @ u, d @ w; r = np.hypot(x, z) + 9 * (dirs(P) @ FS[0] < 0); a = np.arctan2(z, x); t = (np.log(np.maximum(r, .012) / .30) / .42 - a / TAU) % 1; tube_ = np.sin(np.pi * t) ** .7; return (r < .32) * (r > .015) * (tube_ * .035 + .010 * tube_ * np.sin(a * 22 + r * 14)), r
    def eggc(P): d = dirs(P) - FS[1]; u = unit(np.cross(FS[1], (0, 0, 1.))); w = np.cross(u, FS[1]); x, z = d @ u, d @ w; return np.hypot(x / (.17 * (1 - .22 * z / .24)), z / .235) - 1 + 9 * (dirs(P) @ FS[1] < 0), z, x
    def H(P): n = fbm(P * 3.2, 4, 3); e, z, x = eggc(P); zz_ = np.abs(z + .02 - .055 * (np.abs(((x * 9) % 1) - .5) * 4 - 1)); return .03 * n - .055 * (1 - ss(-.004, .022, ck(P))) + shellh(P)[0] - .025 * (np.abs(e) < .10) - .022 * (zz_ < .016) * (e < 0)
    def rock(P, N):
        i = (N @ F.T).argmax(1); t = tone[i]; c = mx(fill(P, '#8fa6d6'), '#c3d8f7', ss(.45, .95, t)); c = mx(c, '#6c82b8', ss(.55, .05, t) * .9); n = fbm(P * 2.1, 8, 3); c = mx(c, '#dbe9ff', ss(.56, .70, n) * .4); c = mx(c, '#5d70a6', ss(.55, .70, 1 - n) * .4); d, j = cells(P * 6.5, 3); c = mx(c, '#46507c', (1 - ss(.10, .16, d / (.4 + j))) * (j > .5) * .55); c = mx(c, '#e4edff', (1 - ss(.08, .13, d / (.4 + j))) * (j < .22) * .7)
        s_, r = shellh(P); c = mx(c, '#ecd6a8', (r < .315) * .9); c = mx(c, '#a97b4c', (r < .315) * (1 - ss(.0, .016, s_)) * .9); e, z, x = eggc(P); c = carve(c, relief(P, N, H, .022) * .8, .55, .62); k = ck(P); c = mx(c, '#262544', 1 - ss(-.006, .008, k)); c = mx(c, '#dbe6ff', np.exp(-((k - .017) / .008) ** 2) * .55); return mx(c, '#4a5aa0', (1 - ss(-1.0, .1, P[:, 2])) * .25)
    P_(o, rock, hi=sculpt(o, lambda P, N: H(P) - .02, 3), uv='smart', both=True, texel=1.12, lit=.9, shine=.2, flat=True)
    # moss cap with drips and daisies
    ed = lambda a: .74 + .20 * math.sin(a * 5 + 1) * (1 if math.sin(a * 5 + 1) > 0 else .35) + .13 * math.sin(a * 2 + .4) + .10 * math.sin(a * 8 + 2)
    mo = cloak('moss', bv, C, (-.12, -.05, 1), ed, 26, 5, .11, .03)
    def mossp(P, N): n = fbm(P * 5, 3, 3); c = mx(fill(P, '#4fc92a'), '#a5f04a', ss(.50, .68, n) * .8); c = mx(c, '#1f8c30', ss(.52, .70, 1 - n) * .8); d, j = cells(P * 9, 8); c = mx(c, '#dcff86', (1 - ss(.10, .2, d)) * (j > .45) * .7); t = np.linalg.norm(P - C - V([-.12, 0, .98]), axis=1); return mx(c, '#157a35', ss(.55, .95, t) * .5)
    P_(mo, mossp, flat=False, both=True, texel=.95, ao=.75, lit=.7, shine=.08, nocull=True)
    for i, (dx, dy, k) in enumerate(((-.38, -.42, 1.), (.02, -.30, .72), (.33, .36, 1.), (-.05, .42, .75))):
        p, n = surf(bv, C, (dx, dy, 1)); p = V(p) + V(n) * .10; Md = place(p, V(n) + V([0, 0, .5])) @ S_(k); fl = lathe('dy%d' % i, [(.15, .0), (.155, .02), (.05, .035), (0, .03)], 12, Md, wob=lambda a, j: (1.12 if int(round(a / TAU * 12)) % 2 else .62) if j < 2 else 1)
        P_(fl, lambda P, N, p=p, k=k: mx(fill(P, '#ffffff'), '#ffc21e', 1 - ss(.055 * k, .062 * k, np.linalg.norm(P - p, axis=1) - .0)), flat=False, both=True, texel=.9, ao=.4, lit=.3, nocull=True, shine=.1, hisub=0)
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
        pr = [(.34, 0), (R * .60, 0), (R * .65, -.055), (R - .07, -.055), (R, .015), (R, w - .05), (R - .06, w), (.82, w)]
        if out: pr = [(r, w - x) for r, x in pr][::-1]
        big = {i for i, (r, x) in enumerate(pr) if r >= R - .071}; return lathe(name, [(r, x0 + x) for r, x in pr], 5, RX, wob=lambda a, i: 1 + .15 * TO[min(range(6), key=lambda q: abs(CO[q] - a / TAU * n))] * (i in big), arc=1 / n, cols=CO)
    def plate(P, N):
        a, r = polar(P); s = (a / TAU * n) % 1; f = np.abs(N[:, 0]) > .6; c = soft(P, fill(P, '#4d5b8f'), 4, 1.4, .10); c = mx(c, '#7f92cf', ss(.55, .75, fbm(P * 1.6, 7, 2)) * .35); c = mx(c, '#2a2f58', f * (r < R * .63) * .75)
        H = lambda q: ((np.abs(polar(q)[1] - .81) < .055) * (np.abs((polar(q)[0] / TAU * n) % 1 - .5) < .20)) * .02; k = H(P) > .01; c = mx(c, '#8fa3e0', f * k * .55); c = carve(c, relief(P, N, H, .016) * f, .5, .7)
        side = np.abs(N[:, 0]) < .5; ln = np.abs(((P[:, 0] - 1.72) % .80) - .25); c = mx(c, '#2a2f58', side * (np.abs(ln - .155) < .012) * .8); c = mx(c, '#aebdf0', side * (np.abs(ln - .173) < .007) * .8)
        return mx(c, '#ff9d3a', (1 - ss(.0, .17, np.abs(P[:, 0] - 2.37))) * .75 * (r > .5))
    W1 = .50; A0 = 1.72; B0 = A0 + W1 + .30
    for nm, x0, ou in (('plA', A0, False), ('plB', B0, True)): P_(gear(nm, x0, W1, ou), plate, clones=spin(n), both=True, weld=True, texel=1.0, shine=.6, lit=.12, ao=.9)
    # hot core between the plates
    node('bar_iron__glow'); hot = lambda P, N: mx(mx(fill(P, '#ff6a0a'), '#ffd23a', ss(.35, .65, fbm(P * 3.4, 2, 3))), '#fff6b8', ss(.62, .78, fbm(P * 3.4, 2, 3)))
    P_(lathe('core', [(.86, A0 + W1 - .03), (.86, B0 + .03)], 24, RX), hot, flat=False, both=True, glow=True, texel=.45, hisub=0)
    sl = [board('slot', [(-.035, -.10), (.035, -.10), (.035, .10), (-.035, .10)], -.012, .01, .008, R_('X', 22.5) @ place((B0 + W1 + .0, 0, .70), (0, 0, 1), (0, 1, 0)))]; P_(sl[0], hot, clones=spin(8), both=True, glow=True, texel=.5, hisub=0); main_node()
    # chain lying in the groove
    m = 5; pr = join('links', [chainlink('l', R_('X', 36 * k) @ T_(A0 + W1 + .15, 0, 1.0) @ R_('Z', 90) @ R_('X', 40 if k else -40), .125, .15, .056, 6, 4) for k in (0, 1)])
    P_(pr, metal('#e3ebff', '#707eb4', 5), flat=False, clones=spin(m), both=True, texel=.8, shine=.72, lit=.2, nocull=True, hisub=1)
    # face plate: yellow and black hazard ring, raised words
    X = B0 + W1; T1 = Text('HEAVY'); T2 = Text('IRON')
    def facep(P, N):
        a, r = polar(P); c = metal('#333a63', '#191b38', 6)(P, N); f = N[:, 0] > .6; hz = ((a / TAU * 16 + r * 1.2) % 1) < .5; y = mx(enamel('#ffc414', 3, '#c97a00')(P, N), '#1a1730', hz * 1.); rim = r > .60; c = np.where(rim[:, None], y, c)
        th_ = lambda q: ringtext(q, T1, .435, .165, 0.) + ringtext(q, T2, .435, .165, math.pi); k = th_(P) * f; c = mx(c, '#dfe8ff', k); rl = relief(P, N, lambda q: th_(q) * .02, .02); c = carve(c, rl * f * (r < .58), .4, .7); return mx(c, '#ff9a1f', np.exp(-((r - .575) / .012) ** 2) * f)
    P_(lathe('face', [(.72, X - .02), (.76, X + .03), (.76, X + .15), (.71, X + .20), (.62, X + .20), (.585, X + .17), (.26, X + .17)], 22, RX), facep, both=True, texel=1.5, shine=.4, lit=.3)
    P_(lathe('hexnut', [(.27, X + .15), (.27, X + .33), (.22, X + .38), (.15, X + .38), (.13, X + .44), (0, X + .47)], 6, RX), metal('#dfe8ff', '#6b79b2', 8), both=True, texel=.9, shine=.75, lit=.3)
    P_(lathe('collar', [(.16, 1.36), (.24, 1.37), (.26, 1.42), (.26, 1.50), (.40, 1.53), (.44, 1.58), (.44, 1.74)], 16, RX), lambda P, N: mx(metal('#dfe8ff', '#6b79b2', 8)(P, N), '#ffc414', (np.abs(P[:, 0] - 1.46) < .035) * 1.), both=True, texel=.8, shine=.7, lit=.3)
    bt = lathe('bolt', [(.062, X + .16), (.058, X + .235), (0, X + .25)], 6, T_(0, 0, .0) @ T_(0, 0, 0) @ RX); bt.data.transform(T_(0, .665, 0)); P_(bt, metal('#eef3ff', '#6b79b2', 1), clones=spin(8), both=True, texel=.6, shine=.75, lit=.2, nocull=True)

# ################################################################# 4. MONSTER TYRE: huge lugs, red rims, chrome spikes, a traffic cone it ran over
def bar_tyre():
    def rodp(P, N):
        a, r = polar(P); g_ = (np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47); c = metal('#d3dcf6', '#6a78b0', 3, brush=(.3, 5, 5))(P, N); x = np.abs(P[:, 0]); rb = np.abs(((x * 11) % 1) - .5); k = mx(fill(P, '#2b2744'), '#5b5486', ss(.18, .34, rb)); c = np.where(g_[:, None], k, c); return mx(c, '#f2332c', ((np.abs(x - .60) < .03) | (np.abs(x - 1.47) < .03)) * 1.)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .25, .72))
    X0, W, R, H = 1.80, 1.16, 1.20, .74; n = 11; X1 = X0 + W; T1, T2 = Text('MEGA'), Text('GRIP'); rt = .985
    pr = [(H - .02, X0 + .10), (H + .03, X0 + .02), (R * .80, X0 - .035), (R * .93, X0 + .04), (R * .99, X0 + .20), (R * .99, X1 - .20), (R * .93, X1 - .04), (R * .80, X1 + .035), (H + .03, X1 - .02), (H - .02, X1 - .10)]
    def rub(P, N):
        a, r = polar(P); x = P[:, 0]; sd = np.abs(N[:, 0]) > .55; c = soft(P, fill(P, '#4a4470'), 3, 1.2, .10); c = mx(c, '#2c2748', (~sd) * .75); c = mx(c, '#6d659c', sd * (np.abs(r - H - .075) < .016) * .9); c = mx(c, '#2c2748', sd * (np.abs(r - H - .045) < .012) * .8); c = mx(c, '#6d659c', sd * (np.abs(r - R * .955) < .012) * .8)
        f = N[:, 0] > .5; h = .175; th_ = lambda q: ringtext(q, T1, rt, h, 0.) + ringtext(q, T2, rt, h, math.pi); k = th_(P) * f; c = mx(c, '#ffffff', k); c = carve(c, relief(P, N, lambda q: th_(q) * .025, .018) * f, .4, .75)
        b = (a - math.pi / 2 + math.pi) % TAU - math.pi; sk = np.minimum(np.abs(np.abs(b) - math.pi / 2), 9); c = mx(c, '#ffcf1e', f * (sk < .42) * (np.abs(r - rt) < .045) * ((((np.abs(b) - math.pi / 2) * 5.2 + (r - rt) * 3) % 1) < .55) * (~(k > .1)))
        m_ = fbm(P * 2.3, 8, 3); return mx(c, '#a8713f', ss(.0, .05, m_ - .44 - .17 * ss(-R * 1.05, -R * .1, P[:, 2]) - .16 * (r < R * .72)) * .9)
    P_(lathe('tyre', pr, 26, RX), rub, flat=False, both=True, texel=1.15, hisub=1, lit=.45, shine=.22)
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
    def lugp(P, N): a, r = polar(P); c = mx(fill(P, '#3c3660'), '#7d74ac', ss(R * 1.03, R * 1.10, r) * .9); c = mx(c, '#a39ad0', ss(R * 1.09, R * 1.15, r) * .35); return mx(c, '#2a2546', 1 - ss(R * .94, R * 1.03, r) * ((N[:, 0] ** 2 < .5) * 1.) - 0) if False else c
    P_(join('lugs', [lug(0), lug(1)]), lugp, clones=spin(n), both=True, texel=1., ao=.85, lit=.12, nocull=True, shine=.28)
    # rim: dished red wheel, bead ring with bolts, five spokes with holes, chrome spikes
    red = enamel('#f2291f', 6, '#9a1030', under=.45); s5 = 5
    def rimp(P, N):
        a, r = polar(P); c = red(P, N); f = N[:, 0] > .4; s = (a / TAU * s5 + .25) % 1 - .5; xh, yh = s * TAU / s5 * r, r - .46; hole = np.hypot(xh / .105, yh / .135) - 1; hole = np.maximum(hole, 0) if False else hole
        c = mx(c, '#ffd23c', f * (np.abs(hole - .16) < .09) * (X1 - .22 > P[:, 0]) * 1.); c = mx(c, '#1b1433', f * (hole < 0) * (X1 - .22 > P[:, 0]) * 1.); c = mx(c, '#ffffff', f * np.exp(-((r - .635) / .012) ** 2) * .8); return c
    P_(lathe('rim', [(H - .05, X1 - .12), (H + .01, X1 - .02), (H - .02, X1 + .05), (.66, X1 + .06), (.62, X1 - .02), (.59, X1 - .27), (.30, X1 - .22), (.24, X1 - .05)], 22, RX), rimp, both=True, texel=1.25, shine=.5, lit=.3)
    P_(lathe('rimin', [(.15, X0 + .12), (.60, X0 + .16), (.66, X0 + .02), (H - .02, X0 - .01), (H + .01, X0 + .06), (H - .05, X0 + .14)], 20, RX), rimp, both=True, texel=.7, shine=.5, lit=.3)
    chrome = metal('#eef3ff', '#6672ad', 8, scr=.2)
    P_(lathe('hub', [(.27, X1 - .10), (.27, X1 + .0), (.22, X1 + .05), (.21, X1 + .13), (.12, X1 + .42), (0, X1 + .60)], 10, RX), lambda P, N: mx(chrome(P, N), '#ffcf1e', (np.abs(P[:, 0] - X1 - .025) < .035) * (polar(P)[1] > .2) * 1.), both=True, texel=1., shine=.85, lit=.3)
    P_(lathe('spk', [(.075, X1 + .03), (.07, X1 + .09), (.045, X1 + .11), (0, X1 + .27)], 6, T_(0, 0, .69) @ RX), chrome, clones=spin(10), both=True, texel=.6, shine=.85, lit=.15, nocull=True)
    P_(lathe('collar', [(.15, 1.36), (.25, 1.37), (.27, 1.43), (.27, 1.54), (.20, 1.58), (.20, 1.64), (.30, 1.68), (.33, 1.74), (.33, 1.95)], 14, RX), lambda P, N: mx(chrome(P, N), '#f2291f', (P[:, 0] < 1.55) * 1.), both=True, texel=.8, shine=.6, lit=.3)
    # what it ran over last: a traffic cone, wedged in the tread of the right one
    A = place((2.52, -.42, 1.20), (.30, -.34, 1.), (1, 0, 0)) @ S_(1.12)
    def conep(P, N): z = (P - V(A.translation)) @ unit((.30, -.34, 1.)) / 1.12; c = enamel('#ff6a12', 3, '#c23a08')(P, N); return mx(c, '#ffffff', ((z > .28) & (z < .42)) * 1. + ((z > .54) & (z < .63)) * 1.)
    P_(lathe('cone', [(.225, .05), (.20, .10), (.075, .76), (.045, .80), (0, .80)], 12, A), conep, flat=False, texel=1.15, shine=.35, nocull=True)
    P_(beam('foot', tuple(A @ Vector((0, 0, -.01))), tuple(A @ Vector((0, 0, .07))), .56, .56, tuple(A.to_3x3() @ Vector((1, .3, 0))), .04)[0], enamel('#ff6a12', 3, '#c23a08'), texel=.9, shine=.3, nocull=True)

# ################################################################# 5. GOLD: two royal crowns
def bar_gold():
    AU, AUD, AUL = '#ffb400', '#d86a00', '#fff2a0'
    au = lambda s=0, br=0.: (lambda P, N: studio(P, N, AU, AUD, AUL, s, br=br))
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); c = au(2)(P, N); tw = np.sin(a * 3 + P[:, 0] * 16); c = np.where((x < .56)[:, None], mx(mx(c, AUD, ss(.2, .9, -tw) * .8), AUL, ss(.6, 1, tw) * .8), c); v = mx(fill(P, '#c4122f'), '#ff4d5e', ss(.35, .8, np.abs(((a / TAU * 5 + x * 1.2) % 1) - .5) * 2) * .7); q = np.minimum(np.abs((a / TAU * 5 + x * 5) % 1 - .5), np.abs((a / TAU * 5 - x * 5) % 1 - .5)); v = mx(v, '#ffc93c', (q < .06) * 1.); return np.where(g_[:, None], v, c)
    grip(rodp, shine=lambda P, N: np.where((np.abs(P[:, 0]) > .60) & (np.abs(P[:, 0]) < 1.47), .12, .8))
    P_(lathe('collar', [(.15, 1.36), (.22, 1.37), (.26, 1.42), (.22, 1.48), (.20, 1.52), (.30, 1.56), (.34, 1.62), (.30, 1.68), (.50, 1.72), (.70, 1.74), (.92, 1.80)], 20, RX), au(5), flat=False, both=True, texel=.9, shine=.85, lit=.3, hisub=1)
    # white fur round the foot of the crown, with black tails
    def fur(a, v): q = TAU * v; b = 1 + .05 * math.sin(a * 13) + .04 * math.sin(a * 7 + q * 2); return (1.93 + math.cos(q) * .185 * b, math.cos(a) * (1.02 + math.sin(q) * .165 * b), math.sin(a) * (1.02 + math.sin(q) * .165 * b))
    nu, nv = 26, 7; vs = [fur(TAU * i / nu, j / nv) for j in range(nv) for i in range(nu)]; f = [[j * nu + i, j * nu + (i + 1) % nu, ((j + 1) % nv) * nu + (i + 1) % nu, ((j + 1) % nv) * nu + i] for j in range(nv) for i in range(nu)]; u = [[(i * .24, j * .16), (i * .24 + .24, j * .16), (i * .24 + .24, j * .16 + .16), (i * .24, j * .16 + .16)] for j in range(nv) for i in range(nu)]
    def furp(P, N):
        a, r = polar(P); q = np.arctan2(r - 1.02, P[:, 0] - 1.93); s = np.stack([a * 1.0 * 8, q * 1.5, a * 0], 1); n = fbm(np.stack([a * 22, q * 2.2 + np.sin(a * 9), a * 0], 1), 3, 2); c = mx(fill(P, '#ffffff'), '#cfd8f4', ss(.48, .62, n) * .8); u_ = a / TAU * 13; k = np.floor(u_); d = np.hypot(((u_ % 1) - .5) * .42, (q - 1.45 - .55 * (k % 2)) * .15); t = (q - 1.45 - .55 * (k % 2)); return mx(c, '#241b3a', (np.abs((u_ % 1) - .5) * .5 < .075 * np.clip(.65 - np.abs(t + .1), 0, 1) ** .5) * (np.abs(t) < .55) * 1.)
    P_(build_mesh('fur', vs, f, u), furp, flat=False, both=True, texel=1.0, lit=.35, ao=.8, shine=.03, hisub=2)
    # band and points: one of eight slices; points alternate tall and short, so four pairs
    m = 4; C8 = [0, .0625, .125, .1875, .25, .3125, .375, .4375, .5, .5625, .625, .6875, .75, .8125, .875, .9375, 1]
    def flare(x): return 1.03 + .30 * max(0., (x - 2.05) / 1.35) ** 1.7
    tall = lambda s: (1 - abs(s * 4 - 1)) if s < .5 else (1 - abs(s * 4 - 3)); XE = lambda s: 2.62 + (1.02 if s < .5 else .72) * max(0, tall(s)) ** 1.35
    def crown(th):
        o_, rows = [], []; ns = 17; 
        for j in range(8):
            for i in range(ns):
                s = i / (ns - 1); e = XE(s); xs = [2.02, 2.10, 2.42, 2.50, 2.50 + (e - 2.5) * .5, e, e - .02, 2.40]; ro = [.0, .055, .055, .0, .0, -.01, -th, -th]; x = xs[j]; a = TAU / m * s; r = flare(x) + ro[j]; o_.append((x, math.sin(a) * r, math.cos(a) * r))
        f, u = [], []
        for j in range(7):
            for i in range(ns - 1): f.append([j * ns + i, j * ns + i + 1, (j + 1) * ns + i + 1, (j + 1) * ns + i]); u.append([(q % ns / (ns - 1) * 1.75 * (1 + .10 * jj), o_[jj * ns + q][0] - 2 if jj < 6 else 3.4 + 1.6 - (o_[jj * ns + q][0] - 2)) for jj, q in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))])
        def out(c): r = math.hypot(c[1], c[2]); return V([0, c[1], c[2]]) * (1 if r > flare(c[0]) - th * .5 else -1)
        return build_mesh('crown', o_, f, u, out=out)
    def crownp(P, N):
        a, r = polar(P); an = (np.arctan2(P[:, 1], P[:, 2]) % TAU) / TAU * m % 1; x = P[:, 0]; c = au(4)(P, N); out = (N[:, 1] * P[:, 1] + N[:, 2] * P[:, 2]) > 0
        e = V([2.62 + np.where(an < .5, 1.02, .72) * np.clip(np.where(an < .5, 1 - np.abs(an * 4 - 1), 1 - np.abs(an * 4 - 3)), 0, 1) ** 1.35])[0]; d = e - x; c = mx(c, AUD, out * np.exp(-((d - .155) / .022) ** 2) * (x > 2.5) * .9); c = mx(c, AUL, out * np.exp(-((d - .115) / .018) ** 2) * (x > 2.5) * .9)
        bd = np.abs((an * 28) % 1 - .5) * TAU / m / 28 * r; H = lambda q: 0; pearl = np.minimum(np.hypot(bd, x - 2.075), np.hypot(bd, x - 2.45)); c = mx(c, AUD, out * ((np.abs(x - 2.075) < .034) | (np.abs(x - 2.45) < .034)) * .8); c = mx(c, AUL, out * (1 - ss(.012, .026, pearl)) * 1.); c = mx(c, AUD, (~out) * .45); return c
    P_(crown(.075), crownp, clones=spin(m), both=True, weld=True, texel=1.15, shine=.85, lit=.12, ao=.9, nocull=True)
    # jewels: big ones on the band, small ones up the points, pearls on the tips
    def gem(nm, x, a, w, l, h, col, lt, dk, seg=8, lift=0.):
        r = flare(x) + .05 + lift; M = place((x, math.sin(a) * r, math.cos(a) * r), (-.12, math.sin(a), math.cos(a)), (1, 0, 0)); o = lathe(nm, [(1.0, 0), (1.0, h * .35), (.60, h), (0, h)], seg, None, phase=.5); o.data.transform(M @ Matrix.Diagonal((l, w, 1, 1))); Mi = np.array(M.inverted())
        def p(P, N): L = (np.c_[P, np.ones(len(P))] @ Mi.T)[:, :3]; Nl = N @ np.array(M.to_3x3()); c = fill(P, col); c = mx(c, dk, ss(.1, .7, -Nl[:, 0] * .5 + Nl[:, 1] * .5 + .1)); c = mx(c, lt, ss(.25, .75, Nl[:, 0] * .6 - Nl[:, 1] * .5)); c = mx(c, lt, (Nl[:, 2] > .97) * ss(-.3, .9, (L[:, 0] / l - L[:, 1] / w)) * .8); return mx(c, '#ffffff', (Nl[:, 2] > .97) * (np.hypot(L[:, 0] / l - .22, L[:, 1] / w + .22) < .13) * .9)
        ring_ = lathe(nm + 's', [(1.28, -.02), (1.26, h * .30), (1.0, h * .34)], seg, None, phase=.5); ring_.data.transform(M @ Matrix.Diagonal((l, w, 1, 1))); P_(ring_, au(1), clones=spin(m), both=True, texel=.6, shine=.85, lit=.1, nocull=True); P_(o, p, clones=spin(m), both=True, texel=1.7, shine=.55, lit=.1, ao=.3, nocull=True)
    q = TAU / m; gem('ruby', 2.265, q * .25, .185, .145, .13, '#f01038', '#ff8fa0', '#8a0028'); gem('saph', 2.265, q * .75, .15, .12, .11, '#1566ff', '#8fd0ff', '#0a2a9a'); gem('emer', 2.98, q * .25, .085, .13, .07, '#12c95a', '#a8ffb8', '#057038', 6); gem('ame', 2.86, q * .75, .07, .10, .06, '#a437ff', '#e8b8ff', '#5a10a8', 6)
    pe = [ball('p%d' % i, (e + .03, math.sin(a) * flare(e), math.cos(a) * flare(e)), (k, k, k), 2, 8, 5) for i, (a, e, k) in enumerate(((q * .25, 3.64, .115), (q * .75, 3.34, .095)))]
    P_(join('pearls', pe), lambda P, N: mx(mx(fill(P, '#fff8ee'), '#ffc9da', ss(-.2, .8, -N[:, 0])), '#ffffff', ss(.4, .9, N[:, 0])), flat=False, clones=spin(m), both=True, texel=.7, shine=.5, lit=.2, ao=.4, nocull=True, hisub=1)
    # velvet cap, two gold hoops and an egg on top
    def vel(a, v): r = 1.01 * math.sin(math.pi / 2 * min(1, 1.0 - v)) ** .62 if v < 1 else 0; k = abs(math.cos(a * 2)); return (2.36 + .98 * math.sin(math.pi / 2 * v) ** .9 * (1 - .06 * (1 - k)), math.cos(a) * r * (.93 + .07 * (1 - k)), math.sin(a) * r * (.93 + .07 * (1 - k)))
    P_(blob('velvet', vel, 24, 6, (False, True)), lambda P, N: mx(mx(soft(P, fill(P, '#c8102e'), 2, 1.6, .1), '#ff5264', ss(.25, .8, N[:, 0]) * .55), '#6e0424', (1 - ss(.0, .10, np.abs(np.sin(polar(P)[0] * 2)))) * .7), flat=False, both=True, texel=.9, shine=.10, lit=.2, hisub=1)
    ar = [(2.42, 1.0), (2.80, .94), (3.16, .70), (3.34, .38), (3.40, .0)]; P_(strap('hoop', [(x + .02, 0, r) for x, r in ar], [(.1, 0, 1), (.35, 0, .9), (.8, 0, .65), (1, 0, .25), (1, 0, 0)], [.17, .17, .16, .15, .14], .06, ch=.02, side=(0, 1, 0), caps=False), lambda P, N: mx(au(3)(P, N), AUL, (np.abs(((np.hypot(P[:, 2], P[:, 0] - 2.5) * 0 + np.arctan2(P[:, 0] - 2.4, polar(P)[1]) * 9) % 1) - .5) < .16) * (np.abs(np.where(np.abs(P[:, 1]) < .5, P[:, 1], P[:, 2])) < .035) * .9), clones=[R_('X', 90), R_('X', 180), R_('X', 270)], both=True, texel=1., shine=.85, lit=.2, nocull=True)
    P_(lathe('seat', [(.20, 3.40), (.21, 3.47), (.13, 3.52), (.15, 3.56)], 10, RX), au(6), both=True, texel=.7, shine=.85, lit=.2)
    eg = ball('egg', (0, 0, 0), (.155, .155, .205), 2, 12, 8); [setattr(v.co, a, getattr(v.co, a) * (1 - .8 * v.co.z)) for v in eg.data.vertices for a in ('x', 'y')]; eg.data.transform(T_(3.72, 0, 0) @ RX); P_(eg, lambda P, N: mx(au(7)(P, N), '#ffffff', ss(.3, .9, N[:, 0]) * .4), flat=False, both=True, texel=1.1, shine=.95, lit=.2, nocull=True)

# ################################################################# 6. CRYSTAL: a burst of long gems, magenta at the root and ice blue at the tips
def bar_crystal():
    C = V([2.55, 0, 0])
    def rodp(P, N):
        a, r = polar(P); x = np.abs(P[:, 0]); g_ = (x > .60) & (x < 1.47); c = metal('#f3f0ff', '#9a86e0', 3, brush=(.3, 5, 5), scr=.3)(P, N); u, v = x * 6 + a / TAU * 5, x * 6 - a / TAU * 5; k = np.maximum(np.abs(u % 1 - .5), np.abs(v % 1 - .5)); f = noise(np.stack([np.floor(u), np.floor(v), u * 0], 1) + .5, 3); g = mx(fill(P, '#7a2be0'), '#e86bff', f); g = mx(g, '#ffffff', ss(.40, .48, k) * .8); return np.where(g_[:, None], g, c)
    grip(rodp, shine=.6)
    sl = metal('#e6e4ff', '#8274d0', 8, scr=.3)
    P_(lathe('collar', [(.15, 1.36), (.24, 1.37), (.26, 1.42), (.26, 1.49), (.38, 1.53), (.42, 1.58), (.42, 1.64), (.34, 1.68), (.46, 1.80)], 12, RX), sl, both=True, texel=.8, shine=.75, lit=.3)
    # claws of the setting, and the rough stone inside
    cl = strap('claw', [(1.62, 0, .40), (1.78, 0, .56), (2.02, 0, .72), (2.24, 0, .70)], [(-.4, 0, 1), (-.7, 0, .8), (-.2, 0, 1), (.3, 0, 1)], [.24, .22, .17, .09], .085, ch=.03, side=(0, 1, 0)); P_(cl, sl, clones=spin(5), both=True, texel=.8, shine=.75, lit=.3, nocull=True)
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
            c = mx(fill(P, '#c018e8'), '#7a4bff', ss(.10, .42, t)); c = mx(c, '#22b8ff', ss(.34, .72, t)); c = mx(c, '#c8fbff', ss(.72, 1.02, t)); c = mx(c, '#ffffff', ss(.55, 1, hh) * .38); c = mx(c, '#3a22c8', ss(.45, .0, hh) * .42)
            st = np.abs(((Q[:, 2] * 2.1 + (u - .5) * (1.4 if k % 2 else -1.7) + hh * 3) % 1) - .5); c = mx(c, '#ffffff', (st < .045 + .05 * hh) * .40 * (t < .7)); c = mx(c, '#ffd0ff', (np.abs(st - .22) < .02) * .5 * (t < .8)); e = np.minimum(u, 1 - u); c = mx(c, '#ffffff', (1 - ss(.02, .075, e)) * .85); return mx(c, '#ffffff', np.exp(-((t - (.70 if k % 2 else .76)) / .014) ** 2) * .8)
        return o, p
    for k, (d, L, r) in enumerate(G): o, p = one('gem%d' % k, d, L, r, k); P_(o, p, both=True, texel=.95 if k < 8 else .8, shine=.55, lit=.25, ao=.55, nocull=False)
    # glow: small bright shoots between the big ones, and splinters that hang in the air
    node('bar_crystal__glow')
    for k, (d, L, r) in enumerate((((.90, .45, .30), 1.02, .13), ((.35, -.10, .95), 1.10, .13), ((.45, -.95, -.10), 1.02, .13), ((-.30, .15, .95), 1.0, .12), ((.80, -.15, -.62), 1.05, .13), ((-.20, -.90, -.35), .92, .12), ((.4, .85, -.4), 1.0, .12))): o, p = one('shoot%d' % k, d, L, r, k * 2); P_(o, lambda P, N, p=p: mx(p(P, N), '#ff9cff', .55), both=True, glow=True, texel=.7, hisub=0)
    sp = [lathe('sp', [(0, -.13 * k), (.055 * k, 0), (0, .13 * k)], 4, place(C + unit(d) * q, V(d) + V([.3, .2, .4]))) for d, q, k in (((.9, -.5, .75), 1.62, 1.2), ((.3, -.8, 1.), 1.68, .9), ((.9, -.8, -.6), 1.6, 1.), ((-.1, .7, 1.1), 1.6, 1.1), ((.7, .9, -.2), 1.62, 1.))]
    P_(join('splinters', sp), lambda P, N: mx(fill(P, '#8ff6ff'), '#ffffff', ss(-.2, .8, N[:, 2])), both=True, glow=True, texel=.5, hisub=0); main_node()

BARS1 = ['timber', 'boulder', 'iron', 'tyre', 'gold', 'crystal']; BARS2 = ['magma', 'thunder', 'moon', 'planet', 'star', 'hole']
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['slim']: [slim(p) for p in a[1:]]
    else:
        want = a[0] if a else 'bars1'; size, spp = int(a[1]) if len(a) > 1 else 1024, int(a[2]) if len(a) > 2 else 16; L = {'bars1': BARS1, 'bars2': BARS2}.get(want)
        if L: build(want, [globals()['bar_' + k] for k in L], size=size, spp=spp)
        else: build('bars_dev/' + want.replace(',', '+'), [globals()[k] for k in want.split(',')], size=size, spp=spp)
