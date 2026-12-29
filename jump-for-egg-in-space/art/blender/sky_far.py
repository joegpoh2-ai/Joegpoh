"""sky_far.py - paints the far skies of the flight with numpy only (no Blender): one tall picture per section, three levels from bottom to top, plus the storm, the dragon sky and the sheet of cloud cards.
    $PY art/blender/sky_far.py clouds [size]      -> art/build/sky/far_clouds.png       (all = every picture; size = width, 1024 final, 512 draft)
    $PY art/blender/sky_far.py webp [quality]     -> assets/sky_far_*.webp, sky_fx.webp
Pictures are W wide and 2 W tall. On a 16:9 screen a level's middle sits at y = .52, 1.0, 1.48 W from the bottom and shows .56 W.
Everything is lit by hand: cumulus are heaps of balls with their own light, nebulae are noise fields read as relief, planets are real balls with real bumps, the black hole is traced through bent space."""
import sys, os, math, numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..'); OUT = os.path.join(ROOT, 'art', 'build', 'sky'); F = np.float32
def hx(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, F); return v / np.linalg.norm(v)
def ramp(x, stops):
    """stops = [(position, colour)...], smooth between them"""
    X = [s[0] for s in stops]; C = np.stack([hx(s[1]) for s in stops]); x = np.clip(x, X[0], X[-1]); return np.stack([np.interp(x, X, C[:, k]) for k in range(3)], -1).astype(F)
def rs(a, w, h, f=Image.BICUBIC): return np.asarray(Image.fromarray(a.astype(F), 'F').resize((w, h), f), F)
def blur(a, r):
    """gaussian, any channels"""
    if a.ndim == 3: return np.stack([blur(a[..., k], r) for k in range(a.shape[2])], -1)
    k = max(1, int(r / 3)); h, w = a.shape
    if k > 1: s = rs(a, max(2, w // k), max(2, h // k), Image.BOX); return rs(blur(s, r / k), w, h)
    n = int(math.ceil(r * 2.5)); g = np.exp(-.5 * (np.arange(-n, n + 1) / max(r, .01)) ** 2); g /= g.sum(); p = np.pad(a, n, 'edge'); p = np.apply_along_axis(lambda v: np.convolve(v, g, 'valid'), 1, p); return np.apply_along_axis(lambda v: np.convolve(v, g, 'valid'), 0, p).astype(F)
class Pic:
    def __init__(s, w, h): s.w, s.h = w, h; s.a = np.zeros((h, w, 3), F); s.Y, s.X = np.mgrid[0:h, 0:w].astype(F); s.x = (s.X + .5) / w; s.y = (h - s.Y - .5) / w     # x 0..1, y 0..h/w from the bottom
    def noise(s, f, seed, o=4, ax=1., ay=1., gain=.5):
        r = np.zeros((s.h, s.w), F); t = 0
        for k in range(o):
            q = f * 2 ** k; nx, ny = max(2, int(q * ax) + 3), max(2, int(q * ay * s.h / s.w) + 3); g = np.random.default_rng(seed * 101 + k).random((ny, nx)); r += rs(g, s.w, s.h) * gain ** k; t += gain ** k
        r /= t; return np.clip((r - .5) * 1.55 + .5, 0, 1)
    def at(s, a, dx, dy):
        """a sampled at a shifted place (bilinear), shifts in widths"""
        x = np.clip(s.X + dx * s.w, 0, s.w - 1.001); y = np.clip(s.Y - dy * s.w, 0, s.h - 1.001); i, j = y.astype(np.int32), x.astype(np.int32); u, v = x - j, y - i
        if a.ndim == 3: u, v = u[..., None], v[..., None]
        return a[i, j] * (1 - v) * (1 - u) + a[i, j + 1] * (1 - v) * u + a[i + 1, j] * v * (1 - u) + a[i + 1, j + 1] * v * u
    def over(s, c, a): a = np.clip(a, 0, 1)[..., None]; s.a = s.a * (1 - a) + (hx(c) if isinstance(c, str) else c) * a
    def add(s, c, a): s.a = s.a + (hx(c) if isinstance(c, str) else c) * np.clip(a, 0, None)[..., None]
    def screen(s, c, a): s.a = 1 - (1 - np.clip(s.a, 0, 1)) * (1 - np.clip((hx(c) if isinstance(c, str) else c) * np.clip(a, 0, 1)[..., None], 0, 1))
    def glow(s, x, y, r, c, k=1., p=2.): d = np.hypot(s.x - x, s.y - y) / r; s.screen(c, k * np.exp(-d ** p))
    def rays(s, x, y, r, c, k=.4, n=26, seed=1):
        a = np.arctan2(s.y - y, s.x - x); d = np.hypot(s.x - x, s.y - y) / r; g = np.random.default_rng(seed); v = sum(np.cos(a * m + p) * w for m, p, w in ((int(g.integers(5, n)), g.uniform(0, 6.28), 1.) for _ in range(6))); s.screen(c, k * ss(.5, 3.2, v) * np.exp(-d * 1.6) * ss(0, .08, d))
    def stars(s, n, seed=1, k=1., y0=0, y1=9, mask=None, size=1.):
        g = np.random.default_rng(seed); L = np.zeros((s.h, s.w, 3), F); u = s.w / 1024
        for _ in range(n):
            x, y = int(g.uniform(2, s.w - 3)), int(s.h - g.uniform(max(y0, .003) * s.w, min(y1, s.h / s.w - .003) * s.w)); y = min(max(y, 2), s.h - 3); m = g.random() ** 5; r = (.55 + 1.5 * m) * size * max(u, .6); b = (.35 + .65 * g.random()) * k * (1 if mask is None else mask[y, x]); c = hx(g.choice(['#ffffff', '#dfe9ff', '#ffe9c4', '#ffd4ee', '#c9f6ff'])); q = int(r * 4) + 1; y0_, y1_, x0_, x1_ = max(0, y - q), min(s.h, y + q + 1), max(0, x - q), min(s.w, x + q + 1); d = np.hypot(s.Y[y0_:y1_, x0_:x1_] - y, s.X[y0_:y1_, x0_:x1_] - x); L[y0_:y1_, x0_:x1_] += (np.exp(-(d / r) ** 2) + .18 * np.exp(-d / (r * 1.6)))[..., None] * c * b
        s.a = 1 - (1 - np.clip(s.a, 0, 1)) * (1 - np.clip(L, 0, 1))
    def save(s, name, alpha=None):
        os.makedirs(OUT, exist_ok=True); a = np.clip(s.a, 0, 1); a = a + (np.random.default_rng(1).random(a.shape) - .5) / 255 * 1.2; a = a if alpha is None else np.concatenate([a, alpha[..., None]], 2); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT + '/%s.png' % name); print('painted', name, a.shape, flush=True)

# ================================================================= cumulus: heaps of balls, each a little sun-lit ball of its own
class Heap:
    def __init__(s, P): s.P = P; h, w = P.h, P.w; s.H = np.full((h, w), -1e9, F); s.n = np.zeros((h, w, 3), F); s.a = np.zeros((h, w), F); s.t = np.zeros((h, w), F); s.k = 0
    def ball(s, x, y, r, z, pn=(0, 0, 1), own=.62, tone=0.):
        P = s.P; W = P.w; X, Y, R = x * W, P.h - y * W, r * W; x0, x1, y0, y1 = int(max(0, X - R - 1)), int(min(P.w, X + R + 2)), int(max(0, Y - R - 1)), int(min(P.h, Y + R + 2))
        if x1 <= x0 or y1 <= y0: return
        dx, dy = (P.X[y0:y1, x0:x1] - X) / R, -(P.Y[y0:y1, x0:x1] - Y) / R; q = dx * dx + dy * dy; m = q < 1; nz = np.sqrt(np.maximum(1 - q, 0)); Z = z + r * nz; H = s.H[y0:y1, x0:x1]; m &= Z > H; A = np.clip((1 - np.sqrt(q)) * R * .7, 0, 1); s.a[y0:y1, x0:x1] = np.maximum(s.a[y0:y1, x0:x1], np.where(q < 1, A, 0))
        n = np.stack([dx, dy, nz], -1) * own + np.asarray(pn, F) * (1 - own); s.n[y0:y1, x0:x1][m] = n[m]; H[m] = Z[m]; s.t[y0:y1, x0:x1][m] = tone
    def cloud(s, x, y, w, h, seed=1, n=None, flat=.35, kids=11, grand=5, z=0., lean=0., tone=0.):
        """one cumulus: middle of its foot x, y, half width w, height h (in widths of the picture)"""
        g = np.random.default_rng(seed); n = n or 16; big = []
        for i in range(n):
            u = (i + .5) / n * 2 - 1 + g.uniform(-.06, .06); top = h * (1 - abs(u) ** 2.4) * (.45 + .55 * (.5 + .5 * math.sin(u * 5.2 + seed * 1.7)) * g.uniform(.75, 1.1)); r = (.16 + .16 * (1 - u * u)) * w * g.uniform(.8, 1.15); r = min(r, .34 * w); yy = y + r * .15; k = 0
            while True:
                big.append((x + u * w + lean * (yy - y) + g.uniform(-.03, .03) * w, yy, r, z + g.uniform(0, .10) * w - .10 * w * abs(u))); yy += r * g.uniform(.55, .8); r *= g.uniform(.74, .92); k += 1
                if yy + r * .6 > y + top or k > 9: break
        L = unit((-.4, .8, .45))
        for bx, by, br, bz in big:
            c = unit((bx - x, (by - y - h * .35) * 1.3, w * .9)); s.ball(bx, by, br, bz, c, .55, tone)
            for i in range(kids):
                a = g.uniform(0, 2 * math.pi); q = g.uniform(.45, .98); dx, dy = math.cos(a) * q, math.sin(a) * q
                if dy < -flat * 1.5: continue
                r1 = br * g.uniform(.24, .46); px, py = bx + dx * br, by + dy * br; pz = bz + br * math.sqrt(max(0, 1 - q * q)) - r1 * .45; nn = unit(unit((dx, dy, math.sqrt(max(.02, 1 - q * q)))) * .6 + c * .4); s.ball(px, py, r1, pz, nn, .42, tone)
                for j in range(grand):
                    a2 = g.uniform(0, 2 * math.pi); q2 = g.uniform(.4, .95); ex, ey = math.cos(a2) * q2, math.sin(a2) * q2
                    if ey < -.35: continue
                    r2 = r1 * g.uniform(.25, .45); s.ball(px + ex * r1, py + ey * r1, r2, pz + r1 * math.sqrt(max(0, 1 - q2 * q2)) - r2 * .45, unit(nn + unit((ex, ey, .5)) * .35), .30, tone)
    def paint(s, stops, L=(-.5, .75, .42), base=None, soft=1.6, alpha=1., rim=0., rimc='#ffffff', cav=.5, ret=False, fade=0.):
        """stops: colour ramp from shade to light. base = (y of the foot, height, colour): lower parts sink into this colour. fade: how high above that foot the cloud melts into the sky"""
        P = s.P; k = P.w / 1024; n = blur(s.n, soft * k); n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-5); l = n @ unit(L); l = l * .5 + .5; H = np.where(s.H > -1e8, s.H, np.nan); fl = np.where(np.isnan(H), 0, H); w = (~np.isnan(H)).astype(F)
        for r, g in ((5, .5), (22, .5)): b = blur(fl, r * k) / np.maximum(blur(w, r * k), 1e-3); l = l + np.clip((fl - b) / (r * k * 1.1), -1, 1) * .16 * g * 2 * cav * w
        c = ramp(l, stops); a = blur(s.a, .7 * k)
        if rim: e = np.clip(1 - n[..., 2], 0, 1) ** 2 * np.clip(n @ unit((L[0], L[1], 0)), 0, 1); c = c + (hx(rimc) - c) * (e * rim)[..., None]
        if base is not None: q = (1 - ss(base[0], base[0] + base[1], P.y))[..., None]; c = c * (1 - q) + hx(base[2]) * q
        if fade: a = a * ss(base[0] - .01, base[0] + fade, P.y + (P.noise(7, 77, 3, 1, 2) - .5) * fade * 1.2)
        if ret: return c, a
        P.over(c, a * alpha)
WHITE = [(.12, '#6f9cf2'), (.36, '#92bcfa'), (.56, '#c6e0ff'), (.74, '#f4faff'), (.90, '#ffffff'), (1, '#fffbee')]
def bank(P, y, seed, n=5, w=.26, h=.16, stops=WHITE, base=None, **k):
    """a row of cumulus right across the picture"""
    H = Heap(P); g = np.random.default_rng(seed)
    for i in range(n): H.cloud((i + .5) / n + g.uniform(-.06, .06), y + g.uniform(-.02, .02), w * g.uniform(.75, 1.25), h * g.uniform(.6, 1.3), seed * 10 + i, z=g.uniform(0, .05))
    H.paint(stops, base=base, fade=k.pop('fade', .10), **k)
def lone(P, L_, stops=WHITE, base='#bfe2ff', **k):
    """single clouds: (x, y, half width, height, seed)"""
    for x, y, w, h, s in L_: H = Heap(P); H.cloud(x, y, w, h, s, 13); H.paint(stops, base=(y - .1 * w, .5 * w, base), fade=.35 * w, **k)

# ================================================================= nebula: noise read as relief
def nebula(P, seed, f=3., warp=.12, ax=1., ay=1., o=6, y0=0, y1=9):
    a = P.noise(f * .7, seed + 1, 3) - .5; b = P.noise(f * .7, seed + 2, 3) - .5; n = P.noise(f, seed, o, ax, ay, .55); n = P.at(n, a * warp * 2, b * warp * 2); r = 1 - np.abs(P.at(P.noise(f * 1.3, seed + 5, o, ax, ay, .55), b * warp * 3, a * warp * 3) - .5) * 2; return np.clip(n, 0, 1), np.clip(r, 0, 1)
def relief(P, n, L=(-.5, .7), k=9., b=1.): n = blur(n, b * P.w / 1024); gy, gx = np.gradient(n); s = P.w / 1024.; return np.clip(-(gx * L[0] - gy * L[1]) * k * 14 * s, -1, 1)
def cloudy(P, n, dens, stops, lit, dark, L=(-.5, .7), k=1.):
    """gas: density n -> colour ramp, lit on one side, dark on the other"""
    c = ramp(n, stops); r = relief(P, n, L); a = np.clip(dens, 0, 1); P.over(c, a * k); P.screen(lit, np.clip(r, 0, 1) * a * .55 * k); P.over(dark, np.clip(-r, 0, 1) * a * .45 * k)

# ================================================================= balls in space
def planet(P, x, y, r, paint, L=(-.6, .5, .62), air=None, airw=.06, shade='#0a0a3a', bump=None, amb=.05, term=.35, clip=None):
    """paint(p, n) gets unit-ball coordinates (N x 3, y up, z to us) -> colours. bump(p) -> height. air = colour of the thin glow round it"""
    dx, dy = (P.x - x) / r, (P.y - y) / r; q = dx * dx + dy * dy; m = q < 1.0; pz = np.sqrt(np.maximum(1 - q, 0)); p = np.stack([dx, dy, pz], -1)[m]; L = unit(L); n = p.copy()
    if bump is not None:
        e = .004; b0 = bump(p); t1 = np.stack([p[:, 2], p[:, 1] * 0, -p[:, 0]], 1); t1 /= np.maximum(np.linalg.norm(t1, axis=1, keepdims=True), 1e-4); t2 = np.cross(p, t1); n = p - t1 * ((bump(p + t1 * e) - b0) / e)[:, None] - t2 * ((bump(p + t2 * e) - b0) / e)[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True)
    l = ss(-term * .5, .9, n @ L); c = paint(p, n); c = c * (hx(shade) * (1 - l[:, None]) + l[:, None] * 1.08 + amb)
    if air: f = np.clip(1 - p[:, 2], 0, 1) ** 2.2; c = 1 - (1 - np.clip(c, 0, 1)) * (1 - hx(air) * (f * ss(-.5, .5, p @ L))[:, None] * .95)
    A = np.clip((1 - np.sqrt(q)) * r * P.w, 0, 1); img = np.zeros_like(P.a); img[m] = c; A = A if clip is None else A * clip
    if air: d = np.sqrt(q) - 1; s = ss(-.6, .7, (dx * L[0] + dy * L[1])); P.screen(air, np.where(d > -.01, np.exp(-np.maximum(d, 0) / airw), 0) * (.25 + .75 * s) * .9 * (1 if clip is None else clip))
    P.over(img, A)
def _hh(i, s): n = (i[:, 0] * 374761393 + i[:, 1] * 668265263 + i[:, 2] * 1274126177 + s * 362437) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n = ((n ^ (n >> 16)) * 2246822519) & 0xffffffff; return (((n ^ (n >> 15)) & 0xffff) / 65535.).astype(F)
def n3(P, s=0):
    i = np.floor(P); f = (P - i).astype(F); i = i.astype(np.int64); f = f * f * (3 - 2 * f); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + _hh(i + np.array([a, b, c]), s) * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
    return r
def f3(P, s=0, o=5): return sum(n3(P * 2 ** k, s + k) / 2 ** k for k in range(o)) / sum(1 / 2 ** k for k in range(o))
def rot(ax, ay): ca, sa, cb, sb = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay); return np.array([[cb, 0, sb], [sa * sb, ca, -sa * cb], [-ca * sb, sa, ca * cb]], F)
def craters(n, seed, r0=.05, r1=.22): g = np.random.default_rng(seed); d = g.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; return [(d[i].astype(F), r0 + (r1 - r0) * g.random() ** 3) for i in range(n)]
def crat(p, C):
    """height and dark floors of a list of craters"""
    h = np.zeros(len(p), F); d_ = np.zeros(len(p), F); ray = np.zeros(len(p), F)
    for c, r in C: d = np.linalg.norm(p - c, axis=1) / r; m = d < 2.2; q = d[m]; h[m] += r * (.16 * np.exp(-((q - 1) / .16) ** 2) - .20 * (1 - ss(.55, .98, q))); d_[m] = np.maximum(d_[m], 1 - ss(.7, 1., q)); ray[m] += np.exp(-((q - 1.05) / .3) ** 2)
    return h, d_, ray
def ridge(P, y, amp, seed, col, col2, f=5., rough=.5, top=None, step=0., alpha=1., depth=.25):
    """mountains or mesas as a paper-cut layer with light from the upper left. step > 0 flattens the tops"""
    g = P.noise(f, seed, 6, 1, .01, rough)[P.h // 2]; h = (g - .5) * 2
    if step: h = np.round(h / step + .0) * step * .8 + h * .2; h = np.convolve(np.pad(h, 4, 'edge'), np.ones(9) / 9, 'valid')
    H = y + amp * h; a = np.clip((H[None] - P.y) * P.w, 0, 1); sl = np.gradient(H) * P.w; n = P.noise(26, seed + 3, 4, 1, .5); d = (H[None] - P.y) / depth; c = ramp(np.clip(d + (n - .5) * .35 * ss(0, .2, d), 0, 1), [(0, col), (1, col2)]); l = np.clip(-(-sl[None]) * 1.2, -1, 1) * np.exp(-np.maximum(d, 0) * 5); c = np.clip(c * (1 + l[..., None] * .22), 0, 1); c += (np.exp(-np.maximum(d, 0) * 60) * .25)[..., None]; P.over(c, a * alpha); return H
#PAINTINGS
S_ = 1024
def new(): return Pic(S_, S_ * 2)
def lv(t): return (t + .5) / 3 * (2 - .5625) + .28125          # middle of level t (0, 1, 2)

def city():
    P = new(); P.a = ramp(P.y, [(0, '#b9f0ff'), (.25, '#7fd9ff'), (.62, '#2f9ef8'), (1.2, '#0f74ea'), (2, '#0a55d0')]); P.glow(.18, 1.74, .50, '#fff6d0', .45); P.glow(.18, 1.74, .07, '#ffffff', 1.)
    lone(P, [(.80, 1.60, .22, .16, 3), (.12, 1.40, .16, .09, 4), (.55, 1.86, .12, .06, 8), (.30, 1.13, .26, .20, 5), (.92, 1.06, .20, .15, 6), (.62, .86, .16, .09, 7)]); bank(P, .60, 5, 4, .26, .20, base=(.58, .16, '#a9dcff'))
    # far skyline, three depths
    g = np.random.default_rng(4)
    for k, (y, lo, hi, c0, c1, wn_) in enumerate(((.30, .22, .52, '#8fd4ff', '#a9e4ff', 0), (.18, .20, .50, '#5fb4fa', '#8fd2ff', .4), (.02, .20, .52, '#3c93ec', '#66b8fb', .7))):
        x = -.03
        while x < 1.02:
            w = g.uniform(.035, .085); h = y + g.uniform(lo, hi) * (.75 + .25 * math.sin(x * 9 + k)); st = g.random(); X0, X1 = x, x + w; top = np.full(P.w, h, F); u = (P.x[0] - x) / w
            if st < .3: top = h - .07 * (np.abs(u - .5) > .30) - .06 * (np.abs(u - .5) > .42)
            elif st < .5: top = h + .05 * np.clip(1 - np.abs(u - .5) * 6, 0, 1)
            m = (P.x >= X0) & (P.x < X1) & (P.y < top[None]); c = ramp(P.y, [(y - .1, c1), (h, c0)]) * (1 + .10 * ((P.x - X0) / w < .45))[..., None]; a = np.where(m, 1., 0)
            if wn_: wx, wy = (P.x * 150) % 1, (P.y * 110) % 1; win = (wx > .25) & (wx < .8) & (wy > .3) & (wy < .75); rr = np.random.default_rng(k * 99 + int(x * 1000)).random((400, 200)); lit = rr[(P.y * 110).astype(int) % 400, (P.x * 150).astype(int) % 200]; c = c * (1 - .16 * win * wn_)[..., None]; c = np.where((win & (lit > .86))[..., None], hx('#ffeeb0') * .5 + c * .5, c)
            P.over(np.clip(c, 0, 1), a); x += w * g.uniform(.82, 1.15)
    P.over('#c9f2ff', .55 * np.exp(-((P.y - .02) / .22) ** 2)); P.save('far_city')

def clouds():
    P = new(); P.a = ramp(P.y, [(0, '#c4f1ff'), (.30, '#7fd8ff'), (.66, '#2fa4ff'), (.92, '#6fb0ff'), (1.12, '#8f9cfa'), (1.34, '#4f4fc8'), (2, '#262480')])
    lone(P, [(.22, .66, .15, .09, 12), (.80, .70, .19, .13, 13)]); bank(P, .34, 3, 4, .25, .22, base=(.32, .16, '#a8e2ff')); bank(P, .06, 4, 4, .30, .22, base=(.02, .16, '#d2f4ff'))
    P.glow(.62, 1.02, .55, '#ffe2b0', .85); P.glow(.62, 1.02, .11, '#fffbe8', 1.); P.rays(.62, 1.02, .8, '#fff2c8', .55)
    PINK = [(.10, '#8a7cf0'), (.34, '#b79af8'), (.54, '#ffb8dc'), (.72, '#ffe6dc'), (.90, '#fffaf0'), (1, '#ffffff')]
    for x, y, w, h, s, L in ((.06, .96, .26, .50, 21, (.6, .6, .4)), (.96, .92, .24, .40, 22, (-.6, .6, .4))): H = Heap(P); H.cloud(x, y, w, h, s, 13); H.paint(PINK, L=L, base=(y - .02, .20, '#f2ccf2'), rim=.8, rimc='#fff6c8', fade=.10)
    bank(P, .78, 9, 4, .28, .13, PINK, base=(.74, .12, '#e4d6ff'), rim=.6, rimc='#fff6c8')
    ST = [(.10, '#211d6e'), (.34, '#3a36a4'), (.55, '#5a62d8'), (.74, '#93a6ff'), (.92, '#dfe8ff'), (1, '#ffffff')]
    for y, s, n, w, h, b in ((1.80, 31, 3, .30, .22, '#38369c'), (1.50, 32, 3, .28, .30, '#34329a'), (1.24, 33, 4, .28, .20, '#6468d6')): bank(P, y, s, n, w, h, ST, base=(y - .02, .14, b))
    for x, y, r, c, k in ((.30, 1.56, .15, '#ffd86a', .9), (.31, 1.55, .05, '#ffffff', .9), (.82, 1.82, .13, '#8fe8ff', .7), (.72, 1.33, .12, '#d49aff', .6)): P.glow(x, y, r, c, k)
    P.save('far_clouds')
ALL = ['city', 'clouds']
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) > 1: S_ = int(a[1])
    if a[0] == 'webp':
        q = int(a[1]) if len(a) > 1 else 78
        for f in sorted(os.listdir(OUT)):
            if f.startswith('far_') and f.endswith('.png'): p = os.path.join(ROOT, 'assets', 'sky_' + f[:-4] + '.webp'); Image.open(OUT + '/' + f).save(p, quality=q, method=6); print(p, os.path.getsize(p))
    else:
        for k in (ALL if a[0] == 'all' else a[0].split(',')): globals()[k]()
