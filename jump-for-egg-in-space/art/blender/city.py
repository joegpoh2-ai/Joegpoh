"""city.py - CITY AND WALL set: glass towers, lattice tower, blocks, crane, billboard, arena wall, lights, trees.
  $PY art/blender/city.py sheets              paints the two trim sheets only (numpy, 20 s)      -> art/build/city/city1.png city2.png
  $PY art/blender/city.py [only=tower_glass_a,wall] [samples]     sheets if missing, meshes, shade, GLB -> art/build/city/city1.glb city2.glb
  $PY art/blender/city.py board 64            renders the billboard picture with Cycles (then: sheets sheet=2) -> art/build/city/board.png
  into the game:  for f in city1 city2: node art/web/pack.mjs art/build/city/$f.glb assets/$f.glb art/build/city/$f.png assets/$f.webp;  then  $PY art/blender/city.py slim assets/city1.glb assets/city2.glb

HOW IT WORKS
  Nothing here has its own unwrapped texture. Each atlas is a TRIM SHEET: long strips of windows, studded panels, ledges, bricks,
  modelled as relief (height map), then lit once (occlusion, soft cast shadow, bevel light, gloss) by lit(). The strips keep one scale
  (city1: 51.2 px per game unit, city2: 42.67) however tall the building is, so a 110-unit tower is as sharp as a door.
  Meshes are built from quads that pick strips. Every floor of glass picks one of 4 strips, a start window and a direction: no visible repeat.
  All UVs stay inside 0..1 (long walls are split), so no repeat wrapping is needed.
  Shade between parts (under ledges, behind braces, street level) is ray cast per corner and stored as VERTEX COLOUR: use toyMaterial({ map, vertexColors: true }).

Coordinates in this file are GAME coordinates: x right, y up, z towards the viewer. Front = +z, floor = y 0, 1 unit = 1 game unit.
HOW EACH PIECE TILES: see TILING at the end of this file."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, '..', 'build', 'city'); pi = math.pi; V = np.array

# ================================================================ 1. RELIEF PAINTER
def hexc(h): h = h.lstrip('#'); return V([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def rgb(c): return hexc(c) if isinstance(c, str) else np.asarray(c, np.float32)
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def h1(n): s = np.sin(np.asarray(n, float) * 127.1 + 311.7) * 43758.5453; return s - np.floor(s)

class Tr:
    """One strip. w x h game units. Row 0 is the top. tile=True: its left and right edges fit together."""
    def __init__(s, w, h, ppu, col='#808080', tile=True, seed=1):
        s.w, s.h, s.P, s.tile = w, h, ppu * 2, tile; s.nx, s.ny = int(round(w * s.P)), int(round(h * s.P))
        s.X, s.Y = np.meshgrid((np.arange(s.nx) + .5) / s.P, h - (np.arange(s.ny) + .5) / s.P); s.X = s.X.astype(np.float32); s.Y = s.Y.astype(np.float32)
        s.H = np.zeros((s.ny, s.nx), np.float32); s.A = np.broadcast_to(rgb(col), (s.ny, s.nx, 3)).copy(); s.E = np.zeros((s.ny, s.nx), np.float32); s.G = np.full((s.ny, s.nx), .35, np.float32); s.W = np.zeros((s.ny, s.nx), np.float32); s.r = np.random.RandomState(seed)
    def dx(s, cx): d = s.X - cx; return ((d + s.w / 2) % s.w) - s.w / 2 if s.tile else d
    def sd(s, cx, cy, hw, hh, r=0., rot=0.):
        x, y = s.dx(cx), s.Y - cy
        if rot: c, q = math.cos(rot), math.sin(rot); x, y = x * c + y * q, -x * q + y * c
        qx, qy = np.abs(x) - hw + r, np.abs(y) - hh + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    def put(s, sd, h=0., bev=.05, col=None, k=1., gloss=None, emit=None, round_=True, glow=0.):
        """Raise (h > 0) or sink (h < 0) the area sd < 0 with a rounded edge, and colour it. col: hex, rgb, or an array like A."""
        m = np.clip(.5 - sd * s.P, 0, 1) * k
        if h: t = np.clip(-sd / bev, 0, 1); s.H += h * (np.sqrt(np.maximum(0, 1 - (1 - t) ** 2)) if round_ else t)
        if col is not None: c = rgb(col) if not (isinstance(col, np.ndarray) and col.ndim == 3) else col; s.A += (c - s.A) * m[..., None]; s.W += (glow - s.W) * m
        if gloss is not None: s.G += (gloss - s.G) * m
        if emit is not None: s.E += (emit - s.E) * m
        return m
    def box(s, x0, y0, x1, y1, r=.05, **kw): return s.put(s.sd((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, r), **kw)
    def flat(s, sd, z=0.):
        """Levels the ground under a window, so that the bricks behind it do not show through."""
        m = np.clip(.5 - sd * s.P, 0, 1); s.H += (z - s.H) * m; return m
    def noise(s, f, seed=0, oct=2):
        """Soft noise 0..1 that repeats over the width when tile=True."""
        out = np.zeros_like(s.H); amp = .65
        for o in range(oct):
            r = np.random.RandomState(seed + o * 7); nx = max(2, int(round(s.w * f * 2 ** o))); ny = int(s.h * f * 2 ** o) + 3; g = r.rand(ny, nx).astype(np.float32)
            u, v = s.X / s.w * nx, s.Y * f * 2 ** o; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); i1 = (i + 1) % nx; i = i % nx; j1 = np.minimum(j + 1, ny - 1)
            out += amp * lerp(lerp(g[j, i], g[j, i1], a), lerp(g[j1, i], g[j1, i1], a), b); amp *= .54
        return out / (.65 * (1 + (.54 if oct > 1 else 0) + (.29 if oct > 2 else 0)))
    def tint(s, k): s.A = np.clip(np.where((k > 0)[..., None], s.A + (1 - s.A) * k[..., None], s.A * (1 + k[..., None])), 0, 1)
    def lit(s, ao_d=.5, ao=1., sun=.55, spec=.55, shadow_len=.8, tint=(.52, .60, .95)):
        """The baked light: horizon occlusion, a soft shadow from a sun at the upper left, bevel light, gloss. A flat bare area comes out exactly as its colour."""
        P = s.P; D = int(shadow_len * P) + 2; pad = lambda a: np.pad(a, ((D, D), (0, 0) if s.tile else (D, D)), mode='edge')
        H = pad(s.H); sl = (slice(D, -D), slice(None) if s.tile else slice(D, -D)); sh = lambda ox, oy: np.roll(H, (oy, -ox), (0, 1))     # value at (x + ox, up oy)
        gx = (sh(1, 0) - sh(-1, 0)) * P / 2; gy = (sh(0, 1) - sh(0, -1)) * P / 2; nz = 1 / np.sqrt(1 + gx * gx + gy * gy); nx, ny = -gx * nz, -gy * nz
        occ = np.zeros_like(H); nd = 12; steps = [q for q in (1, 2, 4, 7, 12, 20, 33, 54, 80) if q <= ao_d * P]
        for i in range(nd):
            c, q = math.cos(i / nd * 2 * pi), math.sin(i / nd * 2 * pi); hi = np.zeros_like(H)
            for t in steps:
                ox, oy = int(round(c * t)), int(round(q * t)); d = math.hypot(ox, oy) / P
                if ox or oy: hi = np.maximum(hi, (sh(ox, oy) - H) / d * (1 - .5 * t / (ao_d * P)))
            occ += hi / np.sqrt(1 + hi * hi)
        A = np.clip(1 - occ / nd * 1.35 * ao, 0, 1); L = V([-.42, .70, .58]); L = L / np.linalg.norm(L); k = L[2] / math.hypot(L[0], L[1]); lx, ly = L[0] / math.hypot(L[0], L[1]), L[1] / math.hypot(L[0], L[1])
        shd = np.ones_like(H); t = 1.5
        while t < shadow_len * P: shd = np.minimum(shd, np.clip(.5 + (H + t / P * k + .004 - sh(int(round(lx * t)), int(round(ly * t)))) / (.012 + .16 * t / P), 0, 1)); t *= 1.35
        dif = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / L[2], 0, 1.7); e = (1 - sun) * A * (1 + .38 * ny) + sun * dif * lerp(.12, 1, shd) * lerp(.6, 1, A)
        Hh = L + V([0, 0, 1]); Hh = Hh / np.linalg.norm(Hh); sp = np.clip(nx * Hh[0] + ny * Hh[1] + nz * Hh[2], 0, 1) ** 26; sp = np.maximum(0, sp - Hh[2] ** 26 * 1.05) * shd
        e, sp = e[sl], sp[sl]; c = s.A; dk = np.clip(1 - e, 0, 1)[..., None]; deep = c * c * V(tint, np.float32) * .55 + c * V(tint, np.float32) * .12
        o = c * (1 - dk) + deep * dk; o = o + (1 - o) * np.clip(e - 1, 0, 1)[..., None] * .55; o = o + (1 - o) * (sp * s.G * spec)[..., None]; o = lerp(o, c, s.E[..., None]); return np.dstack([np.clip(o, 0, 1), 1 - .5 * np.clip(s.W, 0, 1)]).astype(np.float32)

def halve(a): n, m = a.shape[0] // 2, a.shape[1] // 2; return a[:n * 2, :m * 2].reshape(n, 2, m, 2, -1).mean((1, 3))

# ================================================================ 2. SHEET 1: GLASS
P1 = 51.2; WM, FH = 2.0, 3.2                                         # window module, floor height. A strip is 10 windows = 20 units
NAVY, FRAME, PALE, CREAM = '#07318a', '#073292', '#f1f5ff', '#fff3cc'
T1, T2 = {}, {}                                                       # trim name -> (x0, y0, x1, y1) in pixels from the top left, and its size in units

def pane(s, x0, y0, x1, y1, kind, seed):
    """One sheet of glass, sunk behind its frame, with a painted sky in it. Its alpha says: this shines by itself (see MATERIAL)."""
    r = np.random.RandomState(seed); w, h = x1 - x0, y1 - y0; X, Y = s.dx(x0) if s.tile else s.X - x0, s.Y - y0; v = np.clip(Y / h, 0, 1); v3 = v[..., None]
    b = r.rand(); top, mid, bot = lerp(rgb('#3cb6ff'), rgb('#66d2ff'), b), lerp(rgb('#0f80ff'), rgb('#1f9dff'), b), lerp(rgb('#0448e4'), rgb('#0560fb'), b); c = lerp(lerp(bot, mid, sst(0, .55, v3)), top, sst(.45, 1, v3))
    def add(col, k): nonlocal c; c = c + (rgb(col) - c) * np.clip(k, 0, 1)[..., None]
    d = X * .92 + (h - Y) * .36                                       # diagonal axis of the light streaks
    if kind in 'sS':
        o = r.uniform(.55, 1.15) * w; edge = lambda a, q: sst(a, a + .03, d) * (1 - sst(a + q, a + q + .03, d)); fade = sst(.0, .55, v) * .8 + .2
        add('#a6e4ff', (edge(o, .30 * w) * .50 + edge(o + .40 * w, .11 * w) * .40) * fade)
        if kind == 'S': add('#d8f5ff', edge(o - .32 * w, .05 * w) * .5 * fade)
    if kind in 'cC':                                                  # a fat toy cloud, mirrored across two windows
        cx = w * 1.06 if kind == 'c' else -w * .06; q = Y - h * .40; k = np.zeros_like(c[..., 0]); hi = k.copy()
        for ox, oy, R in ((-.62, .10, .30), (-.22, .34, .46), (.34, .26, .40), (.74, .08, .26), (0, .06, .34)): dd = np.hypot(X - cx - ox, q - oy) / R; k = np.maximum(k, np.clip((1 - dd) * R * 26, 0, 1)); hi = np.maximum(hi, np.clip((1 - np.hypot(X - cx - ox + .06, q - oy - .08) / R) * R * 9, 0, 1))
        k = k * np.clip((q + .10) * 26, 0, 1); add('#9fdcff', k * .95); add('#ffffff', k * hi * .92)
    if kind in 'pscS' and r.rand() < .45:                             # the skyline opposite, low in the glass
        for i in range(3): bx, bw, bh = r.uniform(0, w), r.uniform(.25, .5), r.uniform(.2, .6); add('#0a3fc8', (np.abs(X - bx) < bw / 2) * (Y < bh) * (.22 + .10 * i))
    m = np.clip(.5 - s.sd((x0 + x1) / 2, (y0 + y1) / 2, w / 2, h / 2, .07) * s.P, 0, 1); em, gl = .45, 1.
    if kind in 'bB':                                                  # half drawn blind
        q = h * (r.uniform(.42, .62) if kind == 'b' else .80); bl = Y > h - q; sl = .5 + .5 * np.cos((h - Y) / .155 * 2 * pi); bc = lerp(rgb('#8fc9fb'), rgb('#d4ecff'), v3) * (1 - .08 * sl[..., None]); c = np.where(bl[..., None], bc, c); add('#5f8fd0', (np.abs(Y - h + q) < .05) * .9); c = np.where(((Y < h - q) & (Y > h - q - .22))[..., None], c * .78, c)
    if kind in 'lLPO':                                                # somebody is home
        g = lerp(rgb('#ffe28a'), rgb('#fff6cf'), sst(.1, .85, v3)); c = g; add('#fffdf0', (1 - sst(.0, .55, np.hypot((X - w / 2) / w, (Y - h * .92) / h * 1.4))) * .9)
        add('#eab45c', (1 - sst(.09, .13, v)) * .95); add('#ffd98c', (np.abs(v - .135) < .016) * .8)     # sill and shelf
        if kind == 'L': add('#f0bd62', (np.abs(X - w * .22) < .04) * (Y > h * .13) * .4 + ((X < w * .20) | (X > w * .84)) * (Y > h * .13) * .50)      # curtains
        if kind == 'P':                                               # a pot plant
            z = Y - h * .14; add('#f0613a', (np.abs(X - w * .62) < .20 - .06 * (1 - z / .3)) * (z > 0) * (z < .32) * 1.)
            for a, l in ((-.7, .62), (-.25, .85), (.2, .9), (.65, .66), (0, 1.0)): px, py = X - w * .62 - math.sin(a) * l * .55, z - .32 - math.cos(a) * l * .5; aa, bb = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a); add('#22a94e', np.clip((1 - np.hypot(aa / .10, bb / (l * .5))) * 8, 0, 1))
        if kind == 'O':                                               # a cat looks out
            z = Y - h * .14; X0 = X - w * .46; body = np.hypot(X0 / .30, (z - .28) / .42); head = np.hypot(X0 / .23, (z - .78) / .20); ear = lambda sx: (np.abs(X0 - sx * .13) < (1.10 - z) * .42) * (z > .85) * (z < 1.10); k = np.clip(np.maximum(1 - body, 1 - head) * 9, 0, 1); add('#7b4a34', np.maximum(k * (z > 0), np.maximum(ear(-1), ear(1))))
            for sx in (-1, 1): add('#fff3b8', np.clip((1 - np.hypot((X0 - sx * .09) / .045, (z - .80) / .055)) * 6, 0, 1))
        em, gl = .8, 1.
    edge_ = np.clip(1 - np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y)) / .09, 0, 1)
    if kind not in 'lLPO': add('#0838b4', edge_ * .35)
    s.A += (c.astype(np.float32) - s.A) * m[..., None]; s.G += (.9 - s.G) * m; s.E += (em - s.E) * m; s.W += (gl - s.W) * m

def glass_row(kinds, seed):
    s = Tr(10 * WM, FH, P1, FRAME, seed=seed); s.G[:] = .5
    s.box(-1, 0, 21, .42, r=0, h=.05, bev=.04); 
    for i, k in enumerate(kinds): x = i * WM; s.box(x + .09, .46, x + WM - .09, FH - .05, r=.07, h=-.14, bev=.035, col='#082f86'); pane(s, x + .13, .50, x + WM - .13, FH - .09, k, seed * 31 + i)
    s.put(np.abs(s.Y - .30) - .085, h=.10, bev=.05, col='#2f74d8', gloss=.8)                                                                         # sill rail, catches the sun
    for i in range(10): s.put(np.abs(s.dx(i * WM)) - .045, h=.06, bev=.04, col='#0d42a0', gloss=.7)
    return s.lit(ao=.8, tint=(.42, .55, .98))

def ribbon_row(seed):
    s = Tr(20, 2.2, P1, NAVY, seed=seed); s.A[:] = rgb('#083084'); K = 'pspplpbpsppcplpbpspp'
    for i in range(20): s.box(i + .28, .22, i + .72, .66, r=.09, h=.055, bev=.06, col='#0e429c')
    s.box(-1, .90, 21, 2.14, r=0, h=-.16, bev=.04, col='#07286e')
    for i, k in enumerate(K): pane(s, i + .05, .95, i + .95, 2.08, k, seed * 17 + i)
    s.put(np.abs(s.Y - .84) - .07, h=.12, bev=.05, col='#3a80e2', gloss=.8); 
    for i in range(20): s.put(np.maximum(np.abs(s.dx(i)) - .04, .9 - s.Y), h=.08, bev=.04, col='#1450b4')
    return s.lit(ao=.8, tint=(.42, .55, .98))

def panel(w, col, stud, joint, seed, gap=.9, size=.46, amt=.035):
    """Long moulded panel with rounded square studs; used upright for columns and flat for fascias."""
    s = Tr(w, 1.2, P1, col, seed=seed); s.G[:] = .6; s.tint((s.noise(1.2, seed, 2) - .5) * amt * 2)
    n = int(round(w / gap)); g = w / n
    s.put(np.abs(s.Y - .6) - .58, h=.10, bev=.10)
    for i in range(int(n / 5) + 1): s.put(np.abs(s.dx(i * 5 * g)) - .035, h=-.07, bev=.03, col=joint, k=.6)
    for i in range(n): s.box((i + .5) * g - size / 2, .6 - size / 2, (i + .5) * g + size / 2, .6 + size / 2, r=.10, h=.10, bev=.09, col=stud)
    s.W[:] = .34 if col == PALE else .10; return s.lit(ao=1.1)

def cream(w):
    s = Tr(w, .4, P1, CREAM); s.E[:] = .55; s.W[:] = .9; v = s.Y / .4; s.tint(-(1 - sst(0, .6, v)) * .10)
    for i in range(int(w / 1.25)): s.put(np.abs(s.dx(i * 1.25)) - .05, h=.04, bev=.03, col='#e5b873')
    s.put(.06 - np.abs(s.Y - .2) + .10, h=.05, bev=.04, col='#f3d08c'); return s.lit(ao=.5)

def deck(w, h, P, col='#c2cfec'):
    s = Tr(w, h, P, col); s.W[:] = .22; n = int(round(w / .75)); g = w / n; m = int(round(h / .75)); q = h / m
    for i in range(n):
        for j in range(m): c = rgb(col) * (.94 + .12 * h1(i * 7 + j * 13 + 3)); s.box(i * g + .04, j * q + .04, (i + 1) * g - .04, (j + 1) * q - .04, r=.10, h=.07, bev=.07, col=c, glow=.22); s.box(i * g + g * .3, j * q + q * .3, i * g + g * .7, j * q + q * .7, r=.07, h=.05, bev=.05)
    return s.lit()

def foliage(w, h, P, cols, seed=3, size=.46, n=None):
    """Fat rounded leaf studs, overlapping, close in tone so that the big shade of the clump reads first. Tiles left to right."""
    dark, mid, light = map(rgb, cols); s = Tr(w, h, P, lerp(dark, mid, .35), seed=seed); r = s.r; n = n or int(w * h / (size * size) * 7.5)
    G = [(r.rand() * w, r.rand() * (h + .3) - .15, r.rand()) for _ in range(n)]
    for i, (x, y, q) in enumerate(G):
        k = i / n; z = size * (.80 + .42 * r.rand()); a = r.uniform(-.35, .35); d = s.sd(x, y, z * .5, z * .47, z * .34, rot=a); m = np.clip(.5 - d * s.P, 0, 1); hh = k * .22
        dm = np.clip(-d / (z * .46), 0, 1); H = hh + .10 * np.sqrt(np.maximum(0, 1 - (1 - dm) ** 2)) + .035 * np.sqrt(np.maximum(0, 1 - (1 - np.clip(-s.sd(x, y + z * .02, z * .16, z * .16, z * .09, rot=a) / .05, 0, 1)) ** 2)); c = lerp(lerp(dark, mid, sst(.0, .45, k) * .8 + .2), light, sst(.35, 1., k) * (.20 + .60 * q))
        c = c[None, None] * (1 + .13 * np.clip((s.Y - y) / z * 2, -1, 1))[..., None]; use = m > .5; s.H = np.where(use, H, s.H); s.A = s.A + (np.clip(c, 0, 1) - s.A) * m[..., None]
    s.G[:] = .5; return s.lit(ao_d=.4, ao=.85, sun=.45, tint=(.30, .74, .60))

def patch_row1():
    """Small parts, 2.2 high."""
    out = []; h = 2.2
    out.append(('deck', 3.0, deck(3.0, h, P1)))
    out.append(('leaf', 3.4, foliage(3.4, h, P1, ('#1a9a34', '#35c832', '#86ee3c'))))
    s = Tr(2.0, h, P1, PALE, tile=False); s.put(s.sd(1, 1.1, .97, 1.07, .10), h=.10, bev=.08); s.box(.2, .2, 1.8, 2.0, r=.08, h=-.14, bev=.04, col='#24386e')
    for i in range(7): s.box(.24, .26 + i * .245, 1.76, .26 + i * .245 + .165, r=.03, h=.13, bev=.09, col='#93a6cc')
    out.append(('louvre', 2.0, s.lit()))
    s = Tr(2.2, h, P1, PALE, tile=False); s.put(s.sd(1.1, 1.1, 1.07, 1.07, .14), h=.10, bev=.08); R = np.hypot(s.X - 1.1, s.Y - 1.1); a = np.arctan2(s.Y - 1.1, s.X - 1.1); s.put(R - .92, h=.06, bev=.05, col='#a9b9d8'); s.put(R - .82, h=-.22, bev=.05, col='#16255a')
    k = ((a + R * .9) / (2 * pi) * 5) % 1; s.put(np.maximum(np.maximum(R - .76, .16 - R), (np.abs(k - .5) - .30) * R * 1.2), h=.14, bev=.10, col='#7c90c4'); s.put(R - .20, h=.2, bev=.10, col='#ffcf3a')
    out.append(('fan', 2.2, s.lit()))
    s = Tr(2.2, h, P1, '#b4c1dc', tile=False); s.put(s.sd(1.1, 1.1, 1.07, 1.07, .10), h=.08, bev=.07); s.box(.18, 1.05, 1.35, 2.0, r=.08, h=.06, bev=.05); s.box(.28, 1.15, 1.25, 1.9, r=.05, h=-.05, bev=.03, col='#3b4f8a'); 
    for i in range(4): s.box(.32, 1.2 + i * .17, 1.21, 1.30 + i * .17, r=.02, h=.05, bev=.04, col='#8296c4')
    for i in range(3): s.box(1.52, 1.72 - i * .32, 1.98, 1.92 - i * .32, r=.05, h=.05, bev=.04, col=('#ffcf3a', '#ff5a3c', '#38d06a')[i], emit=.3)
    s.box(.18, .2, 2.0, .85, r=.08, h=.05, bev=.05, col='#a3b3d4'); out.append(('acbox', 2.2, s.lit()))
    s = Tr(3.0, h, P1, '#12347c', tile=False); s.box(.08, 0, 2.92, 2.12, r=.06, h=-.12, bev=.04, col='#0a245c')                                 # lobby: warm glass doors
    for i in range(3):
        x0 = .16 + i * .92; v = np.clip(s.Y / 2.0, 0, 1)[..., None]; c = lerp(rgb('#ffcf7a'), rgb('#fff4cf'), v); c = c + (rgb('#ffffff') - c) * (sst(.0, .05, (s.X - x0) * .8 + (2 - s.Y) * .4 - .5) * (1 - sst(.2, .25, (s.X - x0) * .8 + (2 - s.Y) * .4 - .5)) * .7)[..., None]
        s.box(x0, .08, x0 + .84, 2.02, r=.05, h=.03, bev=.03, col=c.astype(np.float32), emit=.7, gloss=.9, glow=.8); s.box(x0 + (.62 if i < 2 else .12), .8, x0 + (.70 if i < 2 else .20), 1.35, r=.03, h=.08, bev=.03, col='#b9793a')
    out.append(('lobby', 3.0, s.lit()))
    for n, c, e in (('navyfin', '#0b3e9c', 0), ('palefin', PALE, 0.), ('steel', '#a9badf', 0), ('red', '#ff3b30', .6), ('amber', '#ffd34a', .6)):
        s = Tr(.84, h, P1, c, tile=False); s.put(np.abs(s.X - .42) - .42, h=.10, bev=.12); s.E[:] = e; s.G[:] = .8; s.W[:] = max(e, .34 if n == 'palefin' else .15); out.append((n, .84, s.lit()))
    return out

def sheet1():
    A = np.zeros((1024, 1024, 4), np.float32); A[..., 3] = 1; y = 0
    def row(name, img, w, h):
        nonlocal y; img = halve(img); A[y:y + img.shape[0], :img.shape[1]] = img[:, :1024]; T1[name] = (0, y, img.shape[1], y + img.shape[0], w, h); y += img.shape[0]
    if not DRY:
        row('g0', glass_row('pspppSppsp', 3), 20, FH); row('g1', glass_row('plsbpcCLsb', 5), 20, FH); row('g2', glass_row('sBpLlLbpsp', 8), 20, FH); row('g3', glass_row('cCsPpObpSp', 11), 20, FH)
        row('navy', panel(20, NAVY, '#0f48ac', '#031d58', 2), 20, 1.2); row('pale', panel(20, PALE, '#f8fbff', '#a9b9dc', 4), 20, 1.2); row('cream', cream(20), 20, .4); row('rib', ribbon_row(6), 20, 2.2)
        x = 0
        for n, w, img in patch_row1(): img = halve(img); hh = min(img.shape[0], 1024 - y); ww = min(img.shape[1], 1024 - x); A[y:y + hh, x:x + ww] = img[:hh, :ww]; T1[n] = (x, y, x + ww, y + hh, w, 2.2); x += ww
        print('sheet1 used', x, y + hh)
    return A
DRY = False

# ================================================================ 2b. SHEET 2: STONE, BRICK, WALL, LEAVES
P2 = 128 / 3                                                          # px per unit: 1024 px = 24 units
STONE, REDB, BROWN = '#dbe3f5', '#e0393f', '#c67a50'

def studs(s, x0, x1, y0, y1, col, gap=.75, size=.36, h=.09, skip=None):
    n, m = max(1, int(round((x1 - x0) / gap))), max(1, int(round((y1 - y0) / gap)))
    for i in range(n):
        for j in range(m):
            x, y = x0 + (i + .5) * (x1 - x0) / n, y0 + (j + .5) * (y1 - y0) / m
            if skip is None or not skip(x, y): s.box(x - size / 2, y - size / 2, x + size / 2, y + size / 2, r=.08, h=h, bev=.07, col=col)

def bricks(s, bw, bh, col, var=.09, seed=1, stud=(3, .30), gap=.05, y0=0., y1=None):
    """Courses of moulded bricks, rounded, each with a row of little studs. The bond closes over the width."""
    n = int(round(s.w / bw)); m = int(round(((y1 or s.h) - y0) / bh)); c0 = rgb(col)
    for j in range(m):
        for i in range(n):
            x = (i + .5 * (j % 2) + .5) * bw; y = y0 + (j + .5) * bh; q = h1(i * 5.3 + j * 17.7 + seed); c = np.clip(c0 * (1 + var * (2 * q - 1)) + V([.02, 0, -.015]) * (h1(i * 9 + j + seed) - .5) * 2, 0, 1); s.box(x - bw / 2 + gap, y - bh / 2 + gap, x + bw / 2 - gap, y + bh / 2 - gap, r=.13, h=.12 + .02 * q, bev=.10, col=c)
            for k in range(stud[0]): z = stud[1]; xx = x + ((k + .5) / stud[0] - .5) * (bw - .3); s.box(xx - z / 2, y - z / 2, xx + z / 2, y + z / 2, r=.08, h=.07, bev=.07, col=np.clip(c * 1.08, 0, 1))

def window(s, cx, y0, w, h, kind, seed, frame, sill, two=False, lintel=None):
    """Deep window with a moulded surround, sill and lintel."""
    s.flat(s.sd(cx, y0 + h / 2, w / 2 + .22, h / 2 + .22, .08), .12)
    s.box(cx - w / 2 - .20, y0 - .1, cx + w / 2 + .20, y0 + h + .20, r=.08, h=.10, bev=.07, col=frame); s.box(cx - w / 2, y0, cx + w / 2, y0 + h, r=.05, h=-.26, bev=.03, col='#0c3a94')
    pane(s, cx - w / 2 + .07, y0 + .07, cx + w / 2 - .07, y0 + h - .07, kind, seed)
    if two: s.box(cx - .07, y0, cx + .07, y0 + h, r=.02, h=.13, bev=.04, col=frame); s.box(cx - w / 2, y0 + h * .66, cx + w / 2, y0 + h * .66 + .11, r=.02, h=.12, bev=.04, col=frame)
    s.box(cx - w / 2 - .32, y0 - .34, cx + w / 2 + .32, y0 - .02, r=.07, h=.22, bev=.08, col=sill, gloss=.6)
    if lintel: s.box(cx - w / 2 - .30, y0 + h + .06, cx + w / 2 + .30, y0 + h + .50, r=.07, h=.20, bev=.08, col=lintel, gloss=.6)

def sheet2():
    A = np.zeros((1024, 1024, 4), np.float32); A[..., 3] = 1; y = 0
    def put_(name, img, x, y, w, h): img = halve(img) if img.shape[0] > 0 else img; hh, ww = min(img.shape[0], 1024 - y), min(img.shape[1], 1024 - x); A[y:y + hh, x:x + ww] = img[:hh, :ww]; T2[name] = (x, y, x + ww, y + hh, w, h); return ww, hh
    # A  wall bricks, billboard picture
    s = Tr(12, 6.5625, P2, '#7e4327'); bricks(s, 2.4, 6.5625 / 6, BROWN, .10, 3); s.tint((s.noise(.3, 4, 2) - .5) * .10); s.W[:] = .10; put_('brick', s.lit(ao=1.1, tint=(.62, .46, .62)), 0, 0, 12, 6.5625)
    b = OUT + '/board.png'
    from PIL import Image
    img = np.asarray(Image.open(b).convert('RGB').resize((512, 280), Image.LANCZOS), np.float32) / 255 if os.path.exists(b) else np.full((280, 512, 3), .5, np.float32); A[0:280, 512:1024, :3] = img; A[0:280, 512:1024, 3] = .72; T2['board'] = (512, 0, 1024, 280, 12, 6.5625); y = 280
    # B  checkered cap, plain studded brick and stone
    h = 2.8125; s = Tr(12, h, P2, '#eef3ff'); s.G[:] = .7; W_ = .32
    for i in range(8):
        for j in range(2): s.box(i * 1.5 + .012, j * h / 2 + .012, (i + 1) * 1.5 - .012, (j + 1) * h / 2 - .012, r=.05, h=.06, bev=.07, col='#f6f8ff' if (i + j) % 2 else '#cfdcf2')
    s.W[:] = W_; put_('cap', s.lit(), 0, y, 12, h); s = Tr(6, h, P2, '#a02730'); bricks(s, 1.5, h / 4, REDB, .08, 5, (2, .26), .04); s.W[:] = .14; put_('red', s.lit(tint=(.62, .40, .60)), 512, y, 6, h)
    s = Tr(6, h, P2, STONE); s.tint((s.noise(.8, 8) - .5) * .08)
    for j in range(2):
        for i in range(2): s.box(i * 3 + j * 1.5 + .04, j * h / 2 + .04, i * 3 + j * 1.5 + 2.96, (j + 1) * h / 2 - .04, r=.10, h=.09, bev=.09, col=np.clip(rgb(STONE) * (.97 + .06 * h1(i + j * 3)), 0, 1)); studs(s, i * 3 + j * 1.5 + .1, i * 3 + j * 1.5 + 2.9, j * h / 2 + .1, (j + 1) * h / 2 - .1, '#f6f8ff', .72, .40, .10)
    s.W[:] = .24; put_('stone', s.lit(tint=(.50, .60, .95)), 768, y, 6, h); y += 120
    # C  one floor of the stone house, 8 windows
    s = Tr(24, 3.75, P2, STONE, seed=4); s.tint((s.noise(.7, 3) - .5) * .06)
    for i in range(8):
        s.box(i * 3 - .62, .06, i * 3 + .62, 3.69, r=.10, h=.10, bev=.09, col='#bccae8')
        for j in range(4): s.box(i * 3 - .22, .32 + j * .92, i * 3 + .22, .76 + j * .92, r=.10, h=.11, bev=.09, col='#fbfcff')
        window(s, i * 3 + 1.5, .78, 1.42, 2.25, 'pslpbpSp'[i], 40 + i, '#f6f9ff', '#ffffff', two=i % 3 == 2)
    s.W = np.maximum(s.W, .24); put_('stonef', s.lit(tint=(.50, .60, .95)), 0, y, 24, 3.75); y += 160
    # D  one floor of the red house, 4 pairs
    s = Tr(24, 3.75, P2, '#a02730', seed=5); bricks(s, 1.5, 3.75 / 5, REDB, .08, 9, (2, .28), .04)
    for i in range(4):
        for q in (-1, 1): window(s, i * 6 + 3 + q * 1.12, .80, 1.86, 2.0, 'pbsplpSp'[i * 2 + (q > 0)], 60 + i * 2 + q, '#fbf4ea', '#ffffff')
        s.box(i * 6 + .62, 2.92, i * 6 + 5.38, 3.40, r=.08, h=.24, bev=.09, col='#fff7ec', gloss=.6); s.box(i * 6 + 2.72, 2.86, i * 6 + 3.28, 3.52, r=.08, h=.30, bev=.09, col='#ffd45a', gloss=.6)
    s.W = np.maximum(s.W, .14); put_('redf', s.lit(tint=(.62, .40, .60)), 0, y, 24, 3.75); y += 160
    # E  shop fronts, 6 units each: big window with goods, door
    h = 150 / P2; s = Tr(24, h, P2, '#1b2f6e', seed=6); egg = lambda cx, cy, r: s.sd(cx, cy, r * .80, r, r * .80) * (1 + .0 * s.Y) + .12 * r * np.clip((s.Y - cy) / r, -1, 1)
    for i, (c1, c2, goods) in enumerate((('#12b5a6', '#0b7f86', ('#ff7a3d', '#fff2d8', '#4ab0ff')), ('#ff8a2a', '#c9531a', ('#ffd84a', '#ff5d8f', '#8be04e')), ('#8a4dff', '#5a27c4', ('#7af0e0', '#ffd84a', '#ff8fd0')), ('#ff4d6d', '#c22247', ('#ffffff', '#62c8ff', '#ffb03a')))):
        X0 = i * 6; s.box(X0 + .05, 0, X0 + 5.95, h - .03, r=.06, h=.10, bev=.08, col=c1, gloss=.8); s.box(X0 + .35, .72, X0 + 3.95, 2.95, r=.10, h=-.24, bev=.05, col=c2); v = np.clip((s.Y - .8) / 2.1, 0, 1)[..., None]
        s.box(X0 + .45, .82, X0 + 3.85, 2.86, r=.08, col=lerp(rgb('#ffd98a'), rgb('#fffbea'), v).astype(np.float32), emit=.6, gloss=.9, glow=.7); s.box(X0 + .45, .82, X0 + 3.85, 1.06, r=.02, h=.05, bev=.04, col='#b86f3a', emit=.3)
        for k, g in enumerate(goods):
            ex, ey, r_ = X0 + 1.0 + k * 1.14, 1.62, .54; s.box(ex - .34, 1.02, ex + .34, 1.16, r=.05, h=.10, bev=.05, col='#8a4a28'); d = egg(ex, ey, r_); s.put(d, h=.20, bev=.42, col=g, gloss=1.2, emit=0.)
            for a, q in ((.4, .2), (-.35, -.1), (.1, -.5)): s.put(np.maximum(s.sd(ex + a * r_, ey + q * r_, .09, .09, .09), d + .04), col='#ffffff', k=.75)
        s.put(np.maximum(np.maximum(np.abs((s.dx(X0 + 2.15) + s.Y * .45) - 1.1) - .16, s.sd(X0 + 2.15, 1.84, 1.7, 1.02, .08)), 0) if 0 else np.maximum(np.abs((s.dx(X0 + 2.15) - s.Y * .45) + .9) - .18, s.sd(X0 + 2.15, 1.84, 1.68, 1.0, .08)), col='#ffffff', k=.30)
        s.box(X0 + 4.25, .02, X0 + 5.65, 2.92, r=.08, h=.10, bev=.07, col='#fff4e2'); s.box(X0 + 4.40, .06, X0 + 5.50, 2.78, r=.06, h=-.12, bev=.05, col=c2); s.box(X0 + 4.55, .85, X0 + 5.35, 2.62, r=.10, h=-.04, bev=.04, col='#5cc6ff', gloss=1., emit=.2); s.box(X0 + 5.16, .55, X0 + 5.30, 1.02, r=.05, h=.10, bev=.05, col='#ffd84a')
        s.box(X0 + .15, 3.06, X0 + 5.85, 3.44, r=.08, h=.08, bev=.06, col='#fffaf0')
        for k in range(9): s.put(s.sd(X0 + .62 + k * .595, 3.25, .11, .11, .11), h=.07, bev=.08, col='#ffd84a' if k % 2 else '#ffffff', emit=.3)
    s.W = np.maximum(s.W, .26); put_('shop', s.lit(), 0, y, 24, h); y += 150
    # F  leaves and small stuff
    x = 0; h = (1024 - y) / P2
    def add(name, img, w): nonlocal x; x += put_(name, img, x, y, w, h)[0]
    add('leaf', foliage(4.5, h, P2, ('#1c9c30', '#4fd53a', '#b2f746'), 3, .66), 4.5); add('lime', foliage(3.0, h, P2, ('#58bd1e', '#9be62e', '#e2fb62'), 5, .66), 3.0)
    s = Tr(1.5, h, P2, '#a3603a', seed=7); u = s.X / 1.5 * 2 * pi; g = np.sin(u * 4 + 1.4 * np.sin(s.Y * 2.2) + 1.2 * np.sin(u + s.Y)); s.H += .06 * g; s.tint(g * .10 + (s.noise(1.4, 2) - .5) * .14); add('bark', s.lit(tint=(.6, .45, .6)), 1.5)
    s = Tr(3.0, h, P2, '#ffc21f', tile=True); s.G[:] = .9; s.put(np.abs(s.Y - h / 2) - h / 2 + .02, h=.08, bev=.12)
    for i in range(4): s.box(i * .75 + .20, h / 2 - .18, i * .75 + .55, h / 2 + .18, r=.09, h=.09, bev=.08, col='#ffd75a'); s.W[:] = .22
    s.put(np.abs(s.Y - .62) - .05, h=-.05, bev=.03, col='#e08a10'); s.put(np.abs(s.Y - h + .62) - .05, h=-.05, bev=.03, col='#e08a10'); add('yellow', s.lit(tint=(.85, .55, .45)), 3.0)
    g_ = 5; hg = h - 2 * g_ / P2; s = Tr(3.0, hg, P2, '#39c41f', seed=9); s.tint((s.noise(1.0, 4) - .5) * .20); studs(s, 0, 3, 0, hg, '#58de2c', .75, .40, .10); im = np.pad(s.lit(tint=(.35, .62, .5)), ((2 * g_, 2 * g_), (2 * g_, 2 * g_), (0, 0)), 'wrap'); x0g = x; add('grass', im, 3.0); T2['grass'] = (x0g + g_, y + g_, x0g + g_ + 128, 1024 - g_, 3.0, hg)          # with a gutter, it tiles over whole roofs
    s = Tr(2.25, h, P2, '#fffaf0', tile=True); s.G[:] = .5
    for i in range(3): s.put(np.abs(s.dx(i * .75 + .19)) - .185, col='#ffb51f')
    s.H += .05 * np.abs(np.sin(s.X / .375 * pi)); add('awning', s.lit(), 2.25)
    s = Tr(1.5, h, P2, '#b9773f', seed=3)
    for i in range(3): s.box(i * .5 + .02, 0, i * .5 + .48, h, r=.05, h=.08, bev=.07, col=('#c98a4c', '#b9773f', '#d39a5c')[i])
    s.tint(np.sin(s.X * 40 + np.sin(s.Y * 3) * 2) * .05); add('wood', s.lit(tint=(.6, .45, .6)), 1.5)
    s = Tr(34 / P2, h, P2, '#1fc3ff', tile=False); s.W[:] = .8; s.E[:] = .5; Yq = s.Y * 1.35                                   # water: net of light lines
    r = np.random.RandomState(8); C_ = r.rand(16, 2) * [34 / P2, h]; dd = np.sort(np.stack([np.hypot((s.X - a) * 1.0, s.Y - b) for a, b in C_]), 0); s.A = lerp(rgb('#0fb0ff'), rgb('#4fe0ff'), (s.Y / h)[..., None]).astype(np.float32); s.A += (1 - s.A) * (.75 * (1 - sst(.0, .09, dd[1] - dd[0])))[..., None]; add('water', s.lit(), 34 / P2)
    for n, c, e in (('dark', '#26356e', 0), ('white', '#f3f7ff', 0), ('red2', '#ff3b30', .35), ('gold', '#ffc928', .25), ('blue', '#2b8cff', .25), ('green', '#2fd45a', .25), ('pink', '#ff5fae', .25), ('orange', '#ff8a1f', .25), ('wire', '#14502c', 0)):
        s = Tr(20 / P2 + 1e-4, h, P2, c, tile=False); s.E[:] = e; s.W[:] = .34 if n == 'white' else .2; s.tint((s.Y / h - .5) * .36); add(n, s.lit(), 20 / P2)
    print('sheet2 used', x, y + h * P2); return A


# ================================================================ 3. MESH KIT
UP = V([0., 1, 0]); X_, Z_ = V([1., 0, 0]), V([0., 0, 1])
def nrm(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-9)

class Mesh:
    """A list of quads. sheet: the trim table it draws from. Corner order: bottom left, bottom right, top right, top left, seen from outside."""
    ALL = {}
    def __init__(s, name, sheet, parent=None, at=(0, 0, 0), mat='atlas', ground=True):
        s.deck = 'deck'; s.name, s.T, s.parent, s.at, s.mat, s.ground = name, sheet, parent, V(at, float), mat, ground; s.P, s.UV, s.N, s.K, s.G = [], [], [], [], {}; Mesh.ALL[name] = s; s.r = np.random.RandomState(abs(hash_(name)) % 9999)
    # --- raw
    def quad(s, P, uv, n=None, k=1.):
        """k: how strongly baked shade shows here (glass .6, glowing things .15)."""
        P = np.asarray(P, float); s.P.append(P); s.UV.append(np.asarray(uv, float)); c = np.cross(P[2] - P[0], P[3] - P[1]); s.N.append(np.tile(nrm(c), (4, 1)) if n is None else np.asarray(n, float)); s.K.append(k)
    def rect(s, trim, u0=0., u1=None, v0=0., v1=None):
        """UV corners of a piece of a strip. u, v in units from its bottom left."""
        x0, y0, x1, y1, w, h = s.T[trim]; u1 = w if u1 is None else u1; v1 = h if v1 is None else v1; e = .7; S = 1024.; ex = 7. if x1 - x0 < 24 else e          # plain colour strips: stay far from the neighbours, or they bleed in from afar
        fx = lambda u: (min(max(x0 + u / w * (x1 - x0), x0 + ex), x1 - ex)) / S; fy = lambda v: (min(max(y1 - v / h * (y1 - y0), y0 + e), y1 - e)) / S
        return V([(fx(u0), fy(v0)), (fx(u1), fy(v0)), (fx(u1), fy(v1)), (fx(u0), fy(v1))])
    def face(s, O, du, dv, w, h, trim, k=1., **kw): O, du, dv = V(O, float), V(du, float), V(dv, float); s.quad([O, O + du * w, O + du * w + dv * h, O + dv * h], s.rect(trim, **kw), k=k)
    def run(s, O, du, dv, L, h, trim, start=0., v0=0., v1=None, k=1., gap=None, scale=1.):
        """A strip laid along du for L units at its true scale; starts anywhere, is split where the strip ends."""
        W = s.T[trim][4] * scale; O, du, dv = V(O, float), V(du, float), V(dv, float); a, u = 0., start % W
        while a < L - 1e-6: b = min(L - a, W - u); s.quad([O + du * a, O + du * (a + b), O + du * (a + b) + dv * h, O + du * a + dv * h], s.rect(trim, u / scale, (u + b) / scale, v0, v1), k=k); a += b; u = 0.
    def post(s, bl, right, w, y0, y1, trim, start=0., k=1.):
        """Upright strip: bl = bottom left corner (x, z are used), right = direction to the right seen from outside."""
        O = V([bl[0], y1, bl[2]], float); s.run(O, -UP, right, y1 - y0, w, trim, start, k=k)
    # --- parts
    def box(s, x0, x1, y0, y1, z0, z1, side='pale', top=None, bot=None, faces='fblrtu', start=0., v=(0., None), k=1., fit=False):
        """Plain box. side strip runs round it; fit=True stretches one patch over each face instead."""
        w, d, h = x1 - x0, z1 - z0, y1 - y0; q = {'f': ((x0, y0, z1), X_, w), 'b': ((x1, y0, z0), -X_, w), 'l': ((x0, y0, z0), Z_, d), 'r': ((x1, y0, z1), -Z_, d)}
        for f in 'fblr':
            if f in faces:
                O, D, L = q[f]
                if fit: s.face(O, D, UP, L, h, side, k=k)
                else: s.run(O, D, UP, L, h, side, start, *v, k=k)
        if 't' in faces: s.lid(x0, x1, z0, z1, y1, top or side, k=k)
        if 'u' in faces: s.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], s.rect(bot or 'palefin' if 'palefin' in s.T else bot or side, .2, .6, .5, 1.5), k=k)
    def lid(s, x0, x1, z0, z1, y, trim, scale=2., k=1.):
        """Flat top. Tiled with the patch, never more than 5 x 5 pieces."""
        tw, th = s.T[trim][4:]; w, d = x1 - x0, z1 - z0; n = max(1, min(6, int(round(w / tw / scale)))); m = max(1, min(6, int(round(d / th / scale))))
        for i in range(n):
            for j in range(m): a, b = x0 + w * i / n, x0 + w * (i + 1) / n; c, e = z1 - d * j / m, z1 - d * (j + 1) / m; s.quad([(a, y, c), (b, y, c), (b, y, e), (a, y, e)], s.rect(trim), k=k)
    def corner(s, x, z, sx, sz, w, y0, y1, trim='pale', c=.35, ret=.6, fin='palefin', start=0.):
        """Corner column of a tower: two broad faces, a chamfer on the outer edge, two short returns to the glass. (x, z) = its OUTER corner."""
        F = (x - sx * w if sx > 0 else x + c, z) if sx > 0 else (x + c, z)
        if sz > 0: s.post((x - w if sx > 0 else x + c, 0, z), X_, w - c, y0, y1, trim, start)
        else: s.post((x - c if sx > 0 else x + w, 0, z), -X_, w - c, y0, y1, trim, start)
        if sx > 0: s.post((x, 0, z - c if sz > 0 else z + w), -Z_, w - c, y0, y1, trim, start + 7)
        else: s.post((x, 0, z - w if sz > 0 else z + c), Z_, w - c, y0, y1, trim, start + 7)
        a, b = V([x - sx * c, 0, z]), V([x, 0, z - sz * c]); a, b = (a, b) if sx * sz > 0 else (b, a); s.quad([a + UP * y0, b + UP * y0, b + UP * y1, a + UP * y1], s.rect(fin, .25, .60))
        for p, d, o in ((V([x - sx * w, 0, z]), V([0, 0, -sz]), -sx), (V([x, 0, z - sz * w]), V([-sx, 0, 0]), -sz)):
            q = p + d * ret; n = V([o, 0, 0]) if d[0] == 0 else V([0, 0, o]); A, B = (p, q) if np.cross(q - p, UP) @ n > 0 else (q, p); s.quad([A + UP * y0, B + UP * y0, B + UP * y1, A + UP * y1], s.rect(fin, .1, .3))
    def fin(s, p, right, out, w, d, y0, y1, trim='navyfin', strip=None, start=0., caps=False):
        """Pilaster on a wall. p = foot on the wall, middle. Front is a studded strip, or one stretched patch."""
        p, right, out = V(p, float), V(right, float), V(out, float); a = p - right * w / 2 + out * d; a[1] = 0
        if strip: s.post(a, right, w, y0, y1, strip, start)
        else: s.quad([a + UP * y0, a + right * w + UP * y0, a + right * w + UP * y1, a + UP * y1], s.rect(trim))
        b = a - out * d; c = a + right * w; e = c - out * d; s.quad([b + UP * y0, a + UP * y0, a + UP * y1, b + UP * y1], s.rect(trim, .0, .3)); s.quad([c + UP * y0, e + UP * y0, e + UP * y1, c + UP * y1], s.rect(trim, .5, .84))
        if caps: s.quad([a + UP * y1, c + UP * y1, e + UP * y1, b + UP * y1], s.rect(trim, .2, .6))
    def glass(s, O, right, n, y0, nf, strips=('g0', 'g1', 'g2', 'g3'), p=(.42, .26, .18, .14), fh=FH, wm=WM, k=.6, per=10):
        """nf floors of n windows. Every floor takes another strip, another start window and sometimes runs backwards."""
        O, right = V(O, float), V(right, float); last = None
        for f in range(nf):
            a = 0
            while a < n:
                m = min(per, n - a); key = None
                while key is None or key == last: key = (s.r.choice(len(strips), p=p), s.r.randint(0, per - m + 1), s.r.rand() < .5)
                last = key; g, u, fl = key; uv = s.rect(strips[g], u * WM, (u + m) * WM); uv = uv[[1, 0, 3, 2]] if fl else uv
                q = O + right * (a * wm); q[1] = y0 + f * fh; s.quad([q, q + right * m * wm, q + right * m * wm + UP * fh, q + UP * fh], uv, k=k); a += m
    def ledge(s, x0, x1, z0, z1, y, h=1.0, out=1.1, glow=True, top=True, trim='pale'):
        """White floor slab that sticks out all round, warm light strip tucked under it."""
        a, b, c, d = x0 - out, x1 + out, z0 - out, z1 + out; s.box(a, b, y, y + h, c, d, side=trim, faces='fblr', start=s.r.randint(0, 9) * .9)
        if top: 
            for O, D, L in (((a, y + h, d), X_, b - a), ((b, y + h, d), -Z_, d - c), ((b, y + h, c), -X_, b - a), ((a, y + h, c), Z_, d - c)): s.run(O, D, nrm(np.cross(UP, D)), L, 1.1, trim, 3.)
            m_ = 1.1; s.lid(a + m_, b - m_, c + m_, d - m_, y + h, s.deck)
        s.quad([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], s.rect('palefin' if 'palefin' in s.T else trim, .2, .6, .3, 1.6))
        if glow: e = .35; s.box(a + e, b - e, y - .4, y, c + e, d - e, side='cream', faces='fblr', k=.25); s.quad([(a + e, y - .4, c + e), (b - e, y - .4, c + e), (b - e, y - .4, d - e), (a + e, y - .4, d - e)], s.rect('cream', 1.4, 2.4), k=.25)
    def clump(s, c, r, seg=8, rings=3, n=2.7, trim='leaf', wob=.10, flat=0., turn=None, u=1, k=1., open_=False):
        """Rounded leaf mass with a studded leaf skin. flat: how much of the underside is cut off."""
        c, r = V(c, float), V(r, float) * np.ones(3); th0 = s.r.rand() * 6 if turn is None else turn; w, h = s.T[trim][4:]; rows = np.linspace(pi / 2, -pi / 2 * (1 - flat), rings + 2); R = []
        for ri, ph in enumerate(rows):
            cz, sz = abs(math.cos(ph)) ** (2 / n), math.copysign(abs(math.sin(ph)) ** (2 / n), math.sin(ph)); a = []
            for j in range(seg): t = th0 + 2 * pi * j / seg; q = 1 + (wob * (h1(ri * 31 + j * 7 + c[0] + c[2] * 3 + c[1]) * 2 - 1) if 0 < ri < rings + 1 else 0); ct, st = math.cos(t), math.sin(t); f = (abs(ct) ** n + abs(st) ** n) ** (-1 / n) * .5 + .5; a.append(V([ct * cz * f * q, sz, st * cz * f * q]) * r)
            R.append(V(a))
        R = V(R); nn = R / r ** 2; nn = nn / np.linalg.norm(nn, axis=-1, keepdims=True); base = (s.r.rand() * w) % w
        for i in range(rings + 1 - open_):                             # open_: no bottom, it stands on something
            for j in range(seg):
                e = (j + 1) % seg; u0, u1 = j / seg * w * u % w, (j / seg * w * u % w) + w * u / seg; u1 = min(u1, w); v0, v1 = (1 - (i + 1) / (rings + 1)) * h, (1 - i / (rings + 1)) * h
                s.quad(V([R[i + 1, e], R[i + 1, j], R[i, j], R[i, e]]) + c, s.rect(trim, u0, u1, v0, v1), V([nn[i + 1, e], nn[i + 1, j], nn[i, j], nn[i, e]]), k)
    def puffs(s, L, trim='leaf', knobs=0, y0=0., y1=10., n=3, sq=2.5, low=(.34, .66, .60), wob=.06, flowers=0, cols=('white', 'pink'), knob=(.55, .85)):
        """Crown of a tree: fat rounded leaf masses [(centre, radii), ...]. What one hides of another is left out. Light on top, cool green below."""
        w, h = s.T[trim][4:]; L = [(V(c, float), V(r, float) * np.ones(3)) for c, r in L]; ph = s.r.rand(len(L), 3) * 6
        inside = lambda p, skip, k: any(j != skip and (np.abs((p - c) / r) ** 2.3).sum() < k for j, (c, r) in enumerate(L))
        def tint(p, nn): t = np.clip(.62 * (nn[1] * .5 + .5) + .46 * (p[1] - y0) / (y1 - y0), 0, 1); return lerp(lerp(V(low), V([.72, .94, .80]), sst(.02, .55, t)), V([1., 1, 1]), sst(.50, .95, t))
        def pt(i, d):
            c, r = L[i]; d = d / np.linalg.norm(d); k = (np.abs(d) ** sq).sum() ** (-1 / sq); q = 1 + wob * (math.sin(d[0] * 3.1 + ph[i, 0]) + math.sin(d[1] * 3.7 + ph[i, 1]) + math.sin(d[2] * 3.3 + ph[i, 2])); nn = np.sign(d) * np.abs(d * k) ** (sq - 1) / r; return c + d * k * r * q, nrm(nn * .7 + nrm(d) * .3 / r.mean())
        big = len(L); spots = []
        def spot(gap, k0):                                            # a free place on the outside of the crown
            for _ in range(400):
                i = s.r.randint(0, big); q, nn = pt(i, nrm(s.r.normal(size=3)))
                if not inside(q, i, k0) and q[1] > y0 and nn[1] > -.55 and all(np.linalg.norm(q - o) > gap for o in spots): spots.append(q); return q, nn, i
            return None
        K_ = [spot(1.3, 1.0) for _ in range(knobs)]; K_ = [k for k in K_ if k]; ph = np.r_[ph, s.r.rand(len(K_), 3) * 6]; L += [(q - nn * .12, np.ones(3) * s.r.uniform(*knob) * V([1.1, .92, 1.1])) for q, nn, i in K_]
        for i, (c, r) in enumerate(L):
            m = 2 if i >= big else n + (r.max() > 2.4)
            for ax in range(3):
                for sg in (-1, 1):
                    a, b = V(np.eye(3)[(ax + 1) % 3]), V(np.eye(3)[(ax + 2) % 3]); o = np.eye(3)[ax] * sg; a = a * sg
                    if ax == 1: a, b = b, a * 1.
                    if np.cross(a, b) @ o < 0: a = -a
                    if abs(b[1]) < .5 and abs(a[1]) > .5: a, b = -b if np.cross(-b, a) @ o > 0 else b, a
                    lw, lh = (np.abs(a) @ r) * 1.6, (np.abs(b) @ r) * 1.6; z = max(lw / w, lh / h, .75); u0, v0 = s.r.rand() * (w - lw / z), s.r.rand() * (h - lh / z); g = lambda t: math.tan((t / m * 2 - 1) * pi / 4)
                    for e in range(m):
                        for f in range(m):
                            Q = [pt(i, o + a * g(e + x) + b * g(f + y)) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
                            if all(inside(q[0], i, .92) for q in Q): continue
                            s.G[len(s.P)] = V([tint(*q) for q in Q]); s.quad([q[0] for q in Q], s.rect(trim, u0 + lw / z * e / m, u0 + lw / z * (e + 1) / m, v0 + lh / z * f / m, v0 + lh / z * (f + 1) / m), [q[1] for q in Q], .75)
        big = len(L); spots = []
        for f in range(flowers):                                      # five fat petals round a golden button
            hit = spot(1.5, 1.08)
            if not hit: break
            q, nn, i = hit; a = nrm(np.cross(nn, [.3, .2, 1.])); b = np.cross(nn, a); z = s.r.uniform(.26, .36); g = tint(q, nn); col = s.rect(cols[f % len(cols)], .1, .35, 2.4, 3.3)
            for j in range(5):
                t = j / 5 * 2 * pi; d = a * math.cos(t) + b * math.sin(t); e = -a * math.sin(t) + b * math.cos(t); o = q + nn * .06; Q = [o, o + d * z * .75 - e * z * .52 + nn * .05, o + d * z * 1.25 - nn * .03, o + d * z * .75 + e * z * .52 + nn * .05]; s.G[len(s.P)] = np.tile(g, (4, 1)); s.quad(Q, col[[0, 1, 2, 3]], np.tile(nrm(nn + d * .25), (4, 1)), .2)
            h_ = .40 * z; o = q + nn * .11; H6 = [o + (a * math.cos(t) + b * math.sin(t)) * h_ for t in np.arange(8) / 8 * 2 * pi]; [s.quad([H6[0], H6[j], H6[j + 1], H6[j + 2]], s.rect('gold', .1, .35, 2.4, 3.2), np.tile(nn, (4, 1)), .2) for j in (1, 3, 5)]
    def tube(s, a, b, r0, r1=None, seg=6, trim='steel', cap=False, smooth_=True, uv=None, k=1., sq=False):
        """Round rod or cone from a to b."""
        a, b = V(a, float), V(b, float); r1 = r0 if r1 is None else r1; d = nrm(b - a); ref = UP if abs(d[1]) < .9 else X_; w = nrm(np.cross(ref, d)); q = np.cross(d, w); uv = s.rect(trim) if uv is None else uv; W = uv[1, 0] - uv[0, 0]; off = pi / seg if sq else 0
        ring = lambda c, r: [c + (w * math.cos(t) + q * math.sin(t)) * r for t in np.arange(seg) / seg * 2 * pi + off]; A, B = ring(a, r0), ring(b, r1)
        for j in range(seg):
            e = (j + 1) % seg; n = [nrm(A[j] - a) if r0 > 1e-6 else nrm(B[j] - b), nrm(A[e] - a) if r0 > 1e-6 else nrm(B[e] - b)]; U = uv.copy(); U[:, 0] = [uv[0, 0] + W * j / seg, uv[0, 0] + W * (j + 1) / seg, uv[0, 0] + W * (j + 1) / seg, uv[0, 0] + W * j / seg]
            s.quad([A[j], A[e], B[e], B[j]], U, [n[0], n[1], n[1], n[0]] if smooth_ else None, k)
        if cap:
            for j in range(0, seg - 2, 2) if seg % 2 == 0 else range(0): i0, i1, i2, i3 = 0, j + 1, j + 2, (j + 3) % seg; s.quad([B[i0], B[i1], B[i2], B[i3]], uv, k=k)
    def beam(s, a, b, w, d, face, trim='pale', sides='fblr', start=0., k=1., fin='palefin', v=(0., None)):
        """Straight girder from a to b, square section, front towards `face`. Front and back carry the studded strip."""
        a, b, n = V(a, float), V(b, float), nrm(face); t = nrm(b - a); L = np.linalg.norm(b - a); r = nrm(np.cross(t, n)); n = np.cross(r, t)
        if 'f' in sides: s.run(a - r * w / 2 * 1 + n * d / 2, t, r, L, w, trim, start, *v, k=k) if np.cross(t, r) @ n > 0 else s.run(a + r * w / 2 + n * d / 2, t, -r, L, w, trim, start, *v, k=k)
        if 'b' in sides: s.run(a - r * w / 2 - n * d / 2, t, r, L, w, trim, start, *v, k=k) if np.cross(t, r) @ -n > 0 else s.run(a + r * w / 2 - n * d / 2, t, -r, L, w, trim, start, *v, k=k)
        for c, sg in (('l', -1), ('r', 1)):
            if c in sides:
                o = r * sg; p = a + o * w / 2; q = n * d / 2; Q = [p - q, p + q, p + q + t * L, p - q + t * L]; Q = Q if np.cross(Q[1] - Q[0], Q[3] - Q[0]) @ o > 0 else [Q[1], Q[0], Q[3], Q[2]]; s.quad(Q, s.rect(fin, .0, .84), k=k)
    def grow(s, M, src):
        """Copies another mesh in, moved by a 4x4."""
        for i, g in src.G.items(): s.G[len(s.P) + i] = g
        for P, U, N, K in zip(src.P, src.UV, src.N, src.K): s.quad(P @ M[:3, :3].T + M[:3, 3], U, [nrm(n @ M[:3, :3].T) for n in N], K)
    def tris(s): return sum(1 if (np.linalg.norm(P[0] - P[1]) < 1e-6 or np.linalg.norm(P[2] - P[3]) < 1e-6 or np.linalg.norm(P[1] - P[2]) < 1e-6 or np.linalg.norm(P[3] - P[0]) < 1e-6) else 2 for P in s.P)
def hash_(n): return sum((i + 1) * ord(c) for i, c in enumerate(n)) * 7919

# ---------------------------------------------------------------- shade: rays from every corner
def shade(m, others=(), rays=40, dist=7., strength=1., low=.40, tint=(.42, .50, .86), up=.0):
    """Occlusion per corner -> vertex colour (linear multiplier). others: meshes that also cast."""
    import bpy; from mathutils.bvhtree import BVHTree; from mathutils import Vector
    vs, fs = [], []
    for o in (m, *others):
        off = o.at - m.at if o is not m else 0.
        for P in o.P: b = len(vs); vs += [tuple(p + off) for p in P]; fs.append((b, b + 1, b + 2, b + 3))
    if m.ground: b = len(vs); R = 400.; y = -m.at[1]; vs += [(-R, y, R), (R, y, R), (R, y, -R), (-R, y, -R)]; fs.append((b, b + 1, b + 2, b + 3))
    bv = BVHTree.FromPolygons(vs, fs); i = np.arange(rays) + .5; ph = np.arccos(np.sqrt(1 - i / rays)); th = pi * (1 + 5 ** .5) * i; H = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); out = []; memo = {}
    for P, N, K in zip(m.P, m.N, m.K):
        c = P.mean(0); fn = nrm(np.cross(P[2] - P[0], P[3] - P[1])); a = nrm(np.cross(fn, [.31, .77, .56])); b = np.cross(fn, a); D = H[:, :1] * a + H[:, 1:2] * b + H[:, 2:] * fn; C = []
        for p in P:
            d = c - p; q = p + d * min(.30, .35 / max(np.linalg.norm(d), 1e-6)) + fn * .02; key = (*np.round(q, 2), *np.round(fn, 2))
            if key not in memo:
                o = 0.
                for r in D:
                    h = bv.ray_cast(Vector(q), Vector(r), dist)
                    if h[0] is not None: o += (1 - (h[3] / dist) ** 1.5) * (.6 if h[2] == len(fs) - 1 and m.ground else 1.)
                memo[key] = 1 - o / rays
            ao = memo[key]; ao = 1 - (1 - np.clip(ao * 1.08, 0, 1)) * K * strength; C.append(ao)
        C = V(C)[:, None]; C = low + (1 - low) * C; t = V(tint); out.append(t * (1 - C) * C + C * C)
    for i, g in m.G.items(): out[i] = out[i] * g
    m.C = V(out)

# ---------------------------------------------------------------- GLB writer (float; gltfpack quantises it later)
def write_glb(path, meshes):
    import json, struct
    J = dict(asset=dict(version='2.0', generator='city.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], buffers=[]); B = bytearray(); mats = {}
    def acc(a, typ, ct, tgt, mm=False):
        while len(B) % 4: B.append(0)
        o = len(B); B.extend(a.tobytes()); J['bufferViews'].append(dict(buffer=0, byteOffset=o, byteLength=a.nbytes, target=tgt)); d = dict(bufferView=len(J['bufferViews']) - 1, componentType=ct, count=len(a), type=typ)
        if mm: d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    ids = {}
    for m in meshes:
        P = V(m.P, np.float32).reshape(-1, 3); N = V(m.N, np.float32).reshape(-1, 3); U = V(m.UV, np.float32).reshape(-1, 2); C = np.c_[m.C.reshape(-1, 3), np.ones(len(P))].astype(np.float32); I = []
        for i, p in enumerate(m.P):                                    # cut each quad along the diagonal that keeps the shade smooth, drop empty halves
            c = m.C[i].sum(1); a = i * 4; T = [(0, 1, 2), (0, 2, 3)] if abs(c[0] - c[2]) <= abs(c[1] - c[3]) + 1e-6 else [(0, 1, 3), (1, 2, 3)]
            if min(np.linalg.norm(p[j] - p[(j + 1) % 4]) for j in range(4)) < 1e-6: T = [(0, 1, 2), (0, 2, 3)]
            for t in T:
                if np.linalg.norm(np.cross(p[t[1]] - p[t[0]], p[t[2]] - p[t[0]])) > 1e-9: I += [a + j for j in t]
        if m.mat not in mats: mats[m.mat] = len(J['materials']); J['materials'].append(dict(name=m.mat, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.6)))
        J['meshes'].append(dict(name=m.name, primitives=[dict(attributes=dict(POSITION=acc(P, 'VEC3', 5126, 34962, True), NORMAL=acc(N, 'VEC3', 5126, 34962), TEXCOORD_0=acc(U, 'VEC2', 5126, 34962), COLOR_0=acc(C, 'VEC4', 5126, 34962)), indices=acc(V(I, np.uint32), 'SCALAR', 5125, 34963), material=mats[m.mat])]))
        nd = dict(name=m.name, mesh=len(J['meshes']) - 1); 
        if m.parent: nd['translation'] = (m.at - Mesh.ALL[m.parent].at).tolist()
        J['nodes'].append(nd); ids[m.name] = len(J['nodes']) - 1; m.ntri = len(I) // 3
    for m in meshes:
        if m.parent: J['nodes'][ids[m.parent]].setdefault('children', []).append(ids[m.name])
        else: J['scenes'][0]['nodes'].append(ids[m.name])
    J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J).encode(); j += b' ' * (-len(j) % 4); B.extend(b'\0' * (-len(B) % 4))
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + B)
    return len(B)

def slim(path):
    """After gltfpack: the UVs all lie inside 0..1, so they fit in 2 x 16 bits instead of 2 floats. Saves a sixth of the file."""
    import json, struct
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B = d[28 + n:]; uv = {p['attributes']['TEXCOORD_0'] for m in J['meshes'] for p in m['primitives']}; out = bytearray(); views = []
    for i, a in enumerate(J['accessors']):
        v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); size = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a['type']] * {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[a['componentType']]; st = v.get('byteStride', size); raw = B[o:o + st * a['count']]
        if i in uv and a['componentType'] == 5126: raw = (np.clip(np.frombuffer(raw, np.float32).reshape(-1, 2), 0, 1) * 65535 + .5).astype('<u2').tobytes(); a['componentType'] = 5123; a['normalized'] = True; a.pop('min', None); a.pop('max', None); st = 4
        while len(out) % 4: out.append(0)
        w = dict(buffer=0, byteOffset=len(out), byteLength=len(raw)); w.update({k: v[k] for k in ('target',) if k in v})
        if 'byteStride' in v: w['byteStride'] = st
        out += raw; views.append(w); a['bufferView'] = len(views) - 1; a.pop('byteOffset', None)
    while len(out) % 4: out.append(0)
    J['bufferViews'] = views; J['buffers'] = [dict(byteLength=len(out))]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(out)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + out); print(path, len(d), '->', 28 + len(j) + len(out))

# ================================================================ 4. CITY 1: GLASS
SIDES = (('f', X_, Z_), ('r', -Z_, X_), ('b', -X_, -Z_), ('l', Z_, -X_))   # name, right, out

def shaft(m, nx, nz, y0, nf, cw=1.6, trim='pale', fin='palefin', inset=.6, fins=0, fd=.35, fw=.26, cx=0., cz=0., c=.35, fh=FH, wm=WM, **kw):
    """One tower volume: glass on four sides between four corner columns. Returns its outline (x0, x1, z0, z1) and its top."""
    hx, hz = nx * wm / 2 + cw, nz * wm / 2 + cw; y1 = y0 + nf * fh
    for sx in (-1, 1):
        for sz in (-1, 1): m.corner(cx + sx * hx, cz + sz * hz, sx, sz, cw, y0, y1, trim, c, inset, fin, m.r.randint(0, 20) * .9)
    for name, r, o in SIDES:
        n, half, dep = (nx, hx, hz) if name in 'fb' else (nz, hz, hx); C = V([cx, 0, cz]) + o * (dep - inset); m.glass(C - r * (n * wm / 2), r, n, y0, nf, fh=fh, wm=wm, **kw)
        if fins:
            for i in range(fins, n, fins): m.fin(C + r * (i * wm - n * wm / 2), r, o, fw, fd, y0, y1, fin)
    return (cx - hx, cx + hx, cz - hz, cz + hz), y1

def ac(m, x, y, z, w=2.6, h=1.9, d=2.2): m.box(x - w / 2, x + w / 2, y, y + h, z - d / 2, z + d / 2, side='acbox', top='fan', faces='fblrt', fit=True)
def ventbox(m, x, y, z, w=3., h=2.4, d=3.): m.box(x - w / 2, x + w / 2, y, y + h, z - d / 2, z + d / 2, side='louvre', top='deck', faces='fblrt', fit=True); m.box(x - w / 2 - .2, x + w / 2 + .2, y + h, y + h + .3, z - d / 2 - .2, z + d / 2 + .2, side='palefin', faces='fblrt', fit=True)
def mast(m, x, y, z, h, r=.28): m.tube((x, y, z), (x, y + h * .55, z), r * 1.5, r, 6, 'palefin'); m.tube((x, y + h * .55, z), (x, y + h, z), r * .8, r * .3, 5, 'steel'); [m.tube((x, y + h * q, z), (x, y + h * q + .3, z), r * 2.4, r * 2.4, 6, 'steel') for q in (.18, .55)]; m.clump((x, y + h + .25, z), .5, 6, 2, 2, trim='red', wob=0, k=.1)
def hedge(m, x0, x1, y, z, n, r=.95, sz=0.):
    """A clipped hedge along x (or along z when sz is given) with rounded shoulders, a few fat bushes growing out of it."""
    A, B = V([x0, y, z], float), V([x0 if sz else x1, y, sz if sz else z], float); L = np.linalg.norm(B - A); D = (B - A) / L; S = nrm(np.cross(D, UP)); h, w, c = r * 1.15, r * .85, r * .42; k = len(m.P); st = m.r.rand() * 3; hv = m.T['leaf'][5]
    for sg in (1, -1):
        O, d = (A, D) if sg > 0 else (B, -D); o = S * sg; q = m.r.rand() * (hv - h)
        m.run(O + o * w, d, UP, L, h - c, 'leaf', st, q, q + h - c); m.run(O + o * w + UP * (h - c), d, nrm(UP - o), L, c * 1.414, 'leaf', st, q + h - c, q + h)
    m.run(A + S * (w - c) + UP * h, D, -S, L, 2 * (w - c), 'leaf', st, .2, .2 + 2 * (w - c))
    for O, sg in ((A, -1), (B, 1)): o = D * sg; e = S if sg > 0 else -S; P = [O + e * w, O - e * w, O - e * w + UP * (h - c), O + e * w + UP * (h - c)]; m.quad(P, m.rect('leaf', .2, .2 + 2 * w, .1, .1 + h - c)); m.quad([P[3], P[2], O - e * (w - c) + UP * h, O + e * (w - c) + UP * h], m.rect('leaf', .2, .2 + 2 * w, .1 + h - c, .1 + h))
    for i in range(k, len(m.P)): m.N[i] = V([nrm((lambda v: v - D * (v @ D) + (D * (.6 if (p - A) @ D > L - .01 else -.6) if min((p - A) @ D, L - (p - A) @ D) < .01 else 0))(p - A - UP * h * .30)) for p in m.P[i]])
    j = n // 3
    for i in range(j): t = (i + .25 + .5 * m.r.rand()) / j; q = r * (1.05 + .3 * m.r.rand()); m.clump(lerp(A, B, t) + UP * q * .62, (q * 1.2, q, q * 1.2), 7, 2, 2.6, flat=.35, open_=True)
def roof(m, R, y, rim=.9, trim='pale', green=0.):
    """Deck with a parapet round it."""
    x0, x1, z0, z1 = R; t = .7; m.lid(x0 + t, x1 - t, z0 + t, z1 - t, y + .05, 'leaf' if green else 'deck')
    m.box(x0, x1, y, y + rim, z0, z1, side=trim, faces='fblr', start=1.8)
    for O, D, L in (((x0, y + rim, z1), X_, x1 - x0), ((x1, y + rim, z1), -Z_, z1 - z0), ((x1, y + rim, z0), -X_, x1 - x0), ((x0, y + rim, z0), Z_, z1 - z0)):
        n = nrm(np.cross(UP, D)); O = V(O, float); m.quad([O, O + D * L, O + D * (L - t) + n * t, O + D * t + n * t], m.rect('palefin' if trim == 'pale' else 'navyfin', .1, .7, .2, 2.)); a, b = O + D * (L - t) + n * t, O + D * t + n * t; m.quad([a - UP * rim, b - UP * rim, b, a], m.rect('palefin' if trim == 'pale' else 'navyfin', .1, .7))

def lobby(m, x0, x1, z0, z1, y, h, sides='fblr', n=3):
    """Street level: warm doors between navy piers under a canopy."""
    for name, r, o in SIDES:
        if name not in sides: continue
        L, dep = ((x1 - x0), z1 if name == 'f' else -z0) if name in 'fb' else ((z1 - z0), x1 if name == 'r' else -x0); C = V([(x0 + x1) / 2 if name in 'fb' else 0, 0, (z0 + z1) / 2 if name in 'lr' else 0]) + o * dep; k = max(1, int(round(L / 4.2))); w = L / k
        for i in range(k): O = C - r * (L / 2 - i * w); O[1] = y; m.face(O - o * .4, r, UP, w, h, 'lobby', k=.45)
        for i in range(k + 1): m.fin(C - r * (L / 2 - i * w) - o * .4, r, o, .8, .6, y, y + h, 'navyfin')

def build_tower_a():
    """Navy: four tall columns of glass between studded piers, sky garden, stepped crown."""
    m = Mesh('tower_glass_a', T1); W = 4.0
    def body(n, nz, y0, nf, cw):                                      # one bay = one window + one pier
        hx, hz = (n * W - 2.2) / 2 + cw, (nz * W - 2.2) / 2 + cw; y1 = y0 + nf * FH
        for sx in (-1, 1):
            for sz in (-1, 1): m.corner(sx * hx, sz * hz, sx, sz, cw, y0, y1, 'navy', .4, .7, 'navyfin', m.r.randint(0, 20) * .9)
        for name, r, o in SIDES:
            q, half, dep = (n, hx, hz) if name in 'fb' else (nz, hz, hx); C = o * (dep - .7); m.glass(C - r * (q * W - 2) / 2, r, 2 * q - 1, y0, nf)
            for i in range(1, q): m.fin(C + r * ((i - q / 2) * W), r, o, 1.85, .5, y0, y1, 'navyfin', strip='navy', start=m.r.randint(0, 20) * .9)
        return (-hx, hx, -hz, hz), y1
    m.box(-11.2, 11.2, 0, .5, -11.2, 11.2, side='pale', top='deck', faces='fblrt')
    lobby(m, -9.6, 9.6, -9.6, 9.6, .5, 4.7); m.ledge(-9.8, 9.8, -9.8, 9.8, 5.2, 1.1, 1.3)
    R, y = body(4, 4, 6.3, 13, 2.2); m.ledge(*R, y, 1.0, .9); hedge(m, R[0] + 1, R[1] - 1, y + 1, R[3] + .3, 5, .8); y += 1.0
    R2 = [v * .985 for v in R]; R, y = body(4, 4, y, 7, 1.9); m.ledge(*R, y, .9, .5, trim='navy', glow=False); y += .9
    hedge(m, -7.2, -7.2, y, -6, 3, .85, sz=6); R, y = body(3, 3, y, 4, 1.7); m.ledge(*R, y, .8, .5, trim='navy', glow=True); y += .8; R = (R[0], R[1], R[2], R[3]); roof(m, R, y, .8, 'navy')
    m.box(-3, 3, y, y + 3.2, -3, 3, side='louvre', faces='fblr', fit=True); m.ledge(-3, 3, -3, 3, y + 3.2, .5, .3, glow=False); mast(m, 0, y + 3.7, 0, 10); ac(m, 3.9, y, 3.6, 1.7, 1.2, 1.6); return m

def build_tower_b():
    """Pale frame and curtain wall, three stacked blocks, wide white slabs, planted terraces, glass penthouse."""
    m = Mesh('tower_glass_b', T1); m.box(-15.6, 15.6, 0, .5, -11.6, 11.6, side='pale', top='deck', faces='fblrt'); lobby(m, -13.6, 13.6, -9.6, 9.6, .5, 4.7); m.ledge(-13.8, 13.8, -9.8, 9.8, 5.2, 1.1, 1.5)
    R, y = shaft(m, 12, 8, 6.3, 6, fins=3); m.ledge(*R, y, 1.1, 1.3); y += 1.1; hedge(m, -12, 4, y, 9.2, 6, .9)
    R, y = shaft(m, 10, 7, y, 7, fins=2, cx=1.6, cz=-.8); m.ledge(*R, y, 1.1, 1.3); y += 1.1; hedge(m, -7, 10, y, 6.9, 6, .8)
    R, y = shaft(m, 7, 6, y, 5, fins=0, cx=2.6, cz=-1.4); m.ledge(*R, y, 1.0, 1.2); y += 1.0; roof(m, R, y, .8)
    ventbox(m, 5.5, y, -3, 4., 2.8, 3.4); ac(m, .4, y, .6); ac(m, .4, y, -3.6); m.tube((-3, y, -4), (-3, y + 2.6, -4), 1.5, 1.5, 10, 'palefin'); m.tube((-3, y + 2.6, -4), (-3, y + 3.5, -4), 1.7, .1, 10, 'steel'); mast(m, 7.6, y, 1.6, 6.5, .2); return m

def build_tower_c():
    """The tallest: midnight blue, thin ribbon windows, cut corners, four setbacks, needle."""
    m = Mesh('tower_glass_c', T1); y = 0.; h = 2.2
    def oct_(w, y0, nf, c):
        n = int(round((2 * w - 2 * c))); y1 = y0 + nf * h
        for name, r, o in SIDES:
            m.glass(o * w - r * (w - c), r, n / 1., y0, nf, ('rib',), (1.,), h, 1., .7, 20) if 0 else rib(o * w - r * (w - c), r, 2 * (w - c), y0, nf)
            d = nrm(r + o); rr = nrm(r - o); p = o * w + r * (w - c); rib(p, rr, c * math.sqrt(2), y0, nf); m.fin(o * w, r, o, 1.5, .5, y0, y1, 'navyfin', strip='navy', start=m.r.randint(0, 20))
            for sg in (-1, 1): m.fin(o * w + r * sg * (w - c), r, o, .5, .35, y0, y1, 'navyfin')
        return y1
    def rib(O, r, L, y0, nf):
        for f in range(nf):
            u = m.r.randint(0, int(20 - math.ceil(L)) + 1); fl = m.r.rand() < .5; q = V(O, float); q[1] = y0 + f * h; uv = m.rect('rib', u, u + L); m.quad([q, q + r * L, q + r * L + UP * h, q + UP * h], uv[[1, 0, 3, 2]] if fl else uv, k=.7)
    def octring(w, c, y0, hh, out, trim='navy', top=True):
        P = []
        for name, r, o in SIDES: P += [o * (w + out) - r * (w + out - c), o * (w + out) + r * (w + out - c)]
        for i in range(8): a, b = P[i], P[(i + 1) % 8]; L = np.linalg.norm(b - a); m.run(a + UP * y0, nrm(b - a), UP, L, hh, trim, i * 1.8)
        q = [p * ((w + out - .55) / (w + out)) for p in P]             # rim, then a deck of slabs cut to the eight corners
        for i in range(8): a, b, c_, d = P[i], P[(i + 1) % 8], q[(i + 1) % 8], q[i]; m.quad([a + UP * (y0 + hh), b + UP * (y0 + hh), c_ + UP * (y0 + hh), d + UP * (y0 + hh)], m.rect('palefin' if trim == 'pale' else 'steel', .1, .7, .2, 2.)); 
        e = w + out - .55; g = lambda x, z: V([x, y0 + hh, z]); z0 = q[1][0]                                              # q[1] = right end of the front side
        for f in ('f', 'b', 'c'):
            for xa, xb in ((-e, -z0), (-z0, 0), (0, z0), (z0, e)): lo = lambda x: min(e, z0 + (e - abs(x))); T_ = (lambda x: (z0, lo(x))) if f == 'f' else (lambda x: (-lo(x), -z0)) if f == 'b' else (lambda x: (-z0, z0)); (a0, a1), (b0, b1) = T_(xa), T_(xb); m.quad([g(xa, a1), g(xb, b1), g(xb, b0), g(xa, a0)], m.rect('deck', 0, 3., 0, 2.2 if f == 'c' else 1.47))
        for i in range(0, 6, 2): m.quad([P[0] + UP * (y0 + hh), P[i + 1] + UP * (y0 + hh), P[i + 2] + UP * (y0 + hh), P[(i + 3) % 8] + UP * (y0 + hh)], m.rect('navyfin', .2, .6)) if 0 else None; m.quad([P[(i + 3) % 8] + UP * y0, P[i + 2] + UP * y0, P[i + 1] + UP * y0, P[0] + UP * y0], m.rect('navyfin', .2, .6))
        return y0 + hh
    m.box(-12.2, 12.2, 0, .5, -12.2, 12.2, side='pale', top='deck', faces='fblrt'); lobby(m, -9.4, 9.4, -9.4, 9.4, .5, 4.7); m.ledge(-9.6, 9.6, -9.6, 9.6, 5.2, 1.2, 1.4)
    y = oct_(10, 6.4, 19, 3.0); y = octring(10, 3.0, y, 1.2, .5, 'pale'); y = oct_(8.4, y, 11, 2.6); y = octring(8.4, 2.6, y, 1.2, .5, 'navy'); y = oct_(6.4, y, 6, 2.0); y = octring(6.4, 2.0, y, 1.2, .5, 'pale'); y = oct_(4.2, y, 3, 1.4); y = octring(4.2, 1.4, y, .9, .4, 'navy')
    m.tube((0, y, 0), (0, y + 3, 0), 3.2, 1.2, 8, 'palefin', smooth_=False); mast(m, 0, y + 3, 0, 13, .42); return m

def build_lattice():
    """White braced tower with a glass heart. On top, instead of a flat roof, an egg you can look out of."""
    m = Mesh('tower_lattice', T1); H, n = 72., 4; B, Tt = 11.5, 7.2; f = lambda y: lerp(B, Tt, (y / H) ** .8)
    m.box(-14, 14, 0, .6, -14, 14, side='pale', top='deck', faces='fblrt'); ys = [.6 + (H - .6) * q for q in (0, .28, .54, .78, 1.)]
    R, y = shaft(m, 5, 5, .6, 22, cw=1.0, trim='navy', fin='navyfin', inset=.4, c=.3)
    for a, b in zip(ys[:-1], ys[1:]):
        wa, wb = f(a), f(b)
        for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            m.beam((sx * wa, a, sz * wa), (sx * wb, b, sz * wb), 2.0, 2.0, (0, 0, sz), start=m.r.randint(0, 9)); k = len(m.P)
        for name, r, o in SIDES:
            A0, A1, B0, B1 = o * wa - r * wa + UP * a, o * wa + r * wa + UP * a, o * wb - r * wb + UP * b, o * wb + r * wb + UP * b
            m.beam(A0, B1, 1.15, .8, o, start=2.); m.beam(A1 + o * .02, B0 + o * .02, 1.15, .7, o, start=5.); m.beam(B0, B1, 1.3, 1.2, o, start=8.)
            c = (A0 + A1 + B0 + B1) / 4 + o * .55; e = 1.5; m.quad([c - UP * e, c + r * e, c + UP * e, c - r * e], m.rect('palefin', .1, .74, .1, 2.1))
    m.ledge(-Tt, Tt, -Tt, Tt, H, 1.3, 1.6); y = H + 1.3                                    # the egg pod: white shell, a belt of windows, gold rim
    prof = [(3.6, 0.), (5.2, 1.3), (6.2, 3.2), (6.45, 5.2), (6.2, 7.6), (5.3, 10.2), (3.9, 12.4), (2.0, 13.9), (.0, 14.5)]; seg = 12; tr = ['pale', 'pale', 'gold?', 'win', 'pale', 'pale', 'pale', 'pale']
    for i in range(8):
        (r0, z0), (r1, z1) = prof[i], prof[i + 1]
        for j in range(seg):
            t0, t1 = j / seg * 2 * pi, (j + 1) / seg * 2 * pi; d0, d1 = V([math.sin(t0), 0, math.cos(t0)]), V([math.sin(t1), 0, math.cos(t1)]); q = [d0 * r0 + UP * (y + z0), d1 * r0 + UP * (y + z0), d1 * r1 + UP * (y + z1), d0 * r1 + UP * (y + z1)]
            slope = lambda k: nrm(V([prof[min(k + 1, 8)][1] - prof[max(k - 1, 0)][1], prof[max(k - 1, 0)][0] - prof[min(k + 1, 8)][0]])); nn = lambda d, k: nrm(d * slope(k)[0] + UP * slope(k)[1]); N = [nn(d0, i), nn(d1, i), nn(d1, i + 1), nn(d0, i + 1)]
            if i in (2, 3): g = 'g1' if i == 3 else 'g0'; u = (j % 10) * WM; m.quad(q, m.rect(g, u + .02, u + WM - .02, 0, FH), N, .5)
            else: u = (j * 1.8) % 18; m.quad(q, m.rect('pale', u, u + 1.8), N)
    for z, r, tz in ((3.05, 6.35, 'amber'), (7.7, 6.4, 'amber')): m.tube((0, y + z - .3, 0), (0, y + z + .3, 0), r + .12, r + .12, 12, tz, k=.5)
    mast(m, 0, y + 14.2, 0, 5, .24); return m

def build_step():
    """White terraced block, planted like a hill."""
    m = Mesh('block_step', T1); m.box(-17, 17, 0, .5, -11.5, 11.5, side='pale', top='deck', faces='fblrt'); lobby(m, -15.4, 15.4, -10, 10, .5, 4.2); m.ledge(-15.4, 15.4, -10, 10, 4.7, 1.2, 1.2); y = 5.9
    for i, (nx, nz, nf, cx, cz) in enumerate(((14, 8, 2, 0, 0), (12, 7, 2, -1.6, -1.2), (9, 6, 2, -4.2, -2.2), (6, 5, 3, -6.6, -3.0))):
        R, y = shaft(m, nx, nz, y, nf, cw=1.3, cx=cx, cz=cz, fins=0 if i else 2, inset=.5); m.ledge(*R, y, 1.2, 1.3); y += 1.2
        if i < 3: x1 = R[1]; hedge(m, x1 - 4.6 + i * .6, x1 - .2, y - .1, R[3] + .1, 2, 1.05); hedge(m, x1 - .2, x1 - .2, y - .1, R[2] + 1, 3, .95, sz=R[3] - 1); hedge(m, R[0] + .5, x1 - 5.4, y - .1, R[3] + .55, 4 - i, .7)
    roof(m, R, y, .8); ventbox(m, -8.6, y, -4.6, 3.2, 2.2, 3.); ac(m, -4.2, y, -4.4); m.clump((-4.6, y + 1.3, .4), (1.7, 1.5, 1.4), 8, 3); return m
CITY1 = dict(tower_glass_a=build_tower_a, tower_glass_b=build_tower_b, tower_glass_c=build_tower_c, tower_lattice=build_lattice, block_step=build_step)

# ================================================================ 5. CITY 2
WALL_L, WALL_H = 12., 9.
def cap_part(m, x0, x1, zf=.5, zb=-2.9, back=True, u0=0.):
    """Pale checkered cap with teeth, front at zf."""
    y0, y1 = 6.1875, 9.0; c = .16; m.run((x0, y0, zf), X_, UP, x1 - x0, y1 - y0 - c, 'cap', x0 - u0, 0, 2.8125 - c); m.run((x0, y1 - c, zf), X_, nrm((0, 1, -1)), x1 - x0, c * 1.414, 'cap', x0 - u0, 2.6, 2.75)
    n = int(round((x1 - x0) / 6)) or 1
    for i in range(n): a, b = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n); m.quad([(a, y1, zf - c), (b, y1, zf - c), (b, y1, zb), (a, y1, zb)], m.rect('cap', (a - u0) % 6, (a - u0) % 6 + b - a, 0, 2.8125))
    m.run((x1, y0, zb), -X_, UP, x1 - x0, y1 - y0, 'cap', 0) if back else None
    m.quad([(x0, y0, 0), (x1, y0, 0), (x1, y0, zf), (x0, y0, zf)], m.rect('cap', .1, .7, .1, .3))
def tooth(m, x, zf=.5, w=1.5, h=1.2, u=0):
    y1 = 6.1875; y0 = y1 - h; c = .12; a, b = x - w / 2, x + w / 2; m.quad([(a, y0 + c, zf), (b, y0 + c, zf), (b, y1, zf), (a, y1, zf)], m.rect('cap', u * 1.5, u * 1.5 + 1.5, 1.41 + .1, 2.75)); m.quad([(a, y0, zf - c), (b, y0, zf - c), (b, y0 + c, zf), (a, y0 + c, zf)], m.rect('cap', u * 1.5 + .1, u * 1.5 + 1.4, 1.42, 1.5))
    m.quad([(b, y0, zf - c), (b, y0, 0), (b, y1, 0), (b, y1, zf)], m.rect('cap', 1.6, 2.1, .1, 1.3)); m.quad([(a, y0, 0), (a, y0, zf - c), (a, y1, zf), (a, y1, 0)], m.rect('cap', 1.6, 2.1, .1, 1.3)); m.quad([(a, y0, 0), (b, y0, 0), (b, y0, zf - c), (a, y0, zf - c)], m.rect('cap', .1, .7, .1, .3))
def plinth(m, x0, x1, z=.45, h=.85, back=-2.5):
    m.run((x0, 0, z), X_, UP, x1 - x0, h - .2, 'stone', x0 % 6, .05, 1.36); m.run((x0, h - .2, z), X_, nrm((0, .2, -.2)), x1 - x0, .29, 'stone', x0 % 6, 1.18, 1.38); m.quad([(x0, h, z - .2), (x1, h, z - .2), (x1, h, 0), (x0, h, 0)], m.rect('stone', .2, 2.8, 1.0, 1.3))
def build_wall():
    """12 long, 9 high. Inner face on z = 0, thickness goes back to z = -2.9."""
    m = Mesh('wall', T2)
    for a, b in ((-6, -2), (-2, 2), (2, 6)):
        for y0, y1 in ((0, 3.28), (3.28, 6.5625)): m.quad([(a, y0, 0), (b, y0, 0), (b, y1, 0), (a, y1, 0)], m.rect('brick', a + 6, b + 6, y0, y1))
    plinth(m, -6, 6); cap_part(m, -6, 6, u0=-6)
    for i in range(4): tooth(m, -6 + .75 + 3 * i, u=(0, 2, 4, 6)[i])
    m.quad([(6, 0, -2.5), (-6, 0, -2.5), (-6, 6.2, -2.5), (6, 6.2, -2.5)], m.rect('brick', 0, 12, 0, 6.2)); return m
def build_corner():
    """Inside corner of the arena. Origin = where the two inner faces meet, the arena lies towards -x and +z. Covers 4 units of both walls."""
    m = Mesh('wall_corner', T2); p = 1.6; H = 9.9
    for f in (0, 1):                                                  # stub walls: along x (front +z) and along z (front +x)
        s = Mesh('_t', T2); s.quad([(p, 0, 0), (4, 0, 0), (4, 6.5625, 0), (p, 6.5625, 0)], s.rect('brick', 9.6, 12, 0, 6.5625)); plinth(s, p, 4); cap_part(s, p, 4, u0=4, back=False); tooth(s, 3.25, u=6); del Mesh.ALL['_t']
        garland(s, 4., p + .1, 0) if 0 else None
        if f == 0: m.grow(np.eye(4), s)
        else:                                                         # mirror x <-> z
            for P, U, N, K in zip(s.P, s.UV, s.N, s.K): m.quad(P[[1, 0, 3, 2]][:, [2, 1, 0]], U[[1, 0, 3, 2]], N[[1, 0, 3, 2]][:, [2, 1, 0]], K)
    a, b = -3.3, p; W = b - a                                         # the corner pier
    m.box(a, b, 0, 1.2, a, b, side='stone', faces='fblr', v=(.05, 1.38)); m.lid(a, b, a, b, 1.2, 'stone', 1.)
    e = .25; m.box(a + e, b - e, 1.2, 7.7, a + e, b - e, side='brick', faces='fblr', v=(0, 6.5)); 
    m.box(a - .2, b + .2, 7.6, H - .2, a - .2, b + .2, side='cap', faces='fblr', v=(.1, 2.3)); m.quad([(a - .2, 7.6, a - .2), (b + .2, 7.6, a - .2), (b + .2, 7.6, b + .2), (a - .2, 7.6, b + .2)], m.rect('cap', .1, .7, .1, .3)); A, B, y = a - .2, b + .2, H - .2
    for O, D, L in (((A, y, B), X_, B - A), ((B, y, B), -Z_, B - A), ((B, y, A), -X_, B - A), ((A, y, A), Z_, B - A)): n = nrm(np.cross(UP, D)); O = V(O, float); m.quad([O, O + D * L, O + D * (L - .3) + n * .3 + UP * .3, O + D * .3 + n * .3 + UP * .3], m.rect('cap', .2, 5.8, 1.5, 1.7))
    m.lid(A + .3, B - .3, A + .3, B - .3, y + .3, 'cap', 2.)
    c = (a + b) / 2; m.tube((c, H, c), (c, H + .5, c), 1.0, .8, 8, 'white'); m.tube((c, H + .5, c), (c, H + 6.4, c), .16, .12, 6, 'white'); m.clump((c, H + 6.7, c), (.36, .45, .36), 6, 2, 2, 'gold', 0)
    y0 = H + 3.6                                                      # a waving pennant with an egg on it
    P = [(c + .15 + t * 3.4, y0 + 2.3 - t * .62 - k * (2.0 - 1.2 * t), c + .35 * math.sin(t * 4.2) * t) for t in (0, .33, .66, 1.) for k in (0, 1)]
    for i in range(3): A_, B_, C_, D_ = P[i * 2 + 1], P[i * 2 + 3], P[i * 2 + 2], P[i * 2]; m.quad([A_, B_, C_, D_], m.rect('blue')); m.quad([B_, A_, D_, C_], m.rect('blue'))
    for sg in (1, -1): q = V([c + 1.05, y0 + 1.15, c + .18 + .05 * sg]); ring = [q + V([math.sin(t) * .42 * sg, math.cos(t) * (.58 if math.cos(t) > 0 else .48), 0]) for t in np.arange(8) / 8 * 2 * pi]; [m.quad([ring[0], ring[(8 - 1 - j) % 8], ring[(8 - 2 - j) % 8], ring[0]], m.rect('white', .1, .3, 2.4, 2.8), np.tile(V([0., 0, sg]), (4, 1)), k=.1) for j in range(0, 6)]
    F = V([-1., 1, 1]); m.P = [P[[1, 0, 3, 2]] * F for P in m.P]; m.N = [N[[1, 0, 3, 2]] * F for N in m.N]; m.UV = [U[[1, 0, 3, 2]] for U in m.UV]; m.G = {k: g[[1, 0, 3, 2]] for k, g in m.G.items()}      # turned over: it is the back right corner
    return m

BULBS = ('gold', 'red2', 'blue', 'green', 'pink', 'orange')
def swag(f, gl, x0, x1, Y=6.35, sag=1.35, z=.86, seed=0, k0=0):
    """Half or whole garland from x0 to x1; pegs stand at odd multiples of 3."""
    r = np.random.RandomState(seed); n = max(2, int(round(abs(x1 - x0) / .75))); h = lambda x, s: Y - s * (1 - (((x + 3) % 6 - 3) / 3) ** 2); xs = np.linspace(x0, x1, n + 1); up = 1.
    rad = lambda i: .34 + .06 * math.sin(i * 2.3); R = [[V([x, h(x, sag), z]) + V([0, math.cos(t), math.sin(t)]) * rad(i) for t in np.arange(5) / 5 * 2 * pi] for i, x in enumerate(xs)]
    for i in range(n):
        for j in range(5):
            e = (j + 1) % 5; c0, c1 = V([xs[i], h(xs[i], sag), z]), V([xs[i + 1], h(xs[i + 1], sag), z]); Q = [R[i][e], R[i + 1][e], R[i + 1][j], R[i][j]]; N = [nrm(R[i][e] - c0), nrm(R[i + 1][e] - c1), nrm(R[i + 1][j] - c1), nrm(R[i][j] - c0)]; f.quad(Q, f.rect('leaf', (i * .75) % 4.5, (i * .75) % 4.5 + .75, j * .66, j * .66 + .66), N)
    for i in range(int(abs(x1 - x0) * 2.7)):                             # loose leaves
        x = lerp(x0, x1, r.rand()); t = r.uniform(-2.6, .9); d = nrm([r.uniform(-.6, .6), math.sin(-t) if 0 else math.cos(t + 1.2), abs(math.sin(t + 1.2)) + .25]); c = V([x, h(x, sag), z]) + d * .26; a = nrm(np.cross(d, [r.uniform(-1, 1), .3, .4])); b = np.cross(d, a); L, w = .62, .24; nn = nrm(np.cross(a, d)); nn = nn if nn[2] + nn[1] * .5 > 0 else -nn; u = r.uniform(0, 3.4)
        tip, l, rr = c + d * L, c + d * L * .45 + a * w, c + d * L * .45 - a * w; Q = [c, rr, tip, l]; Q = Q if np.cross(Q[1] - Q[0], Q[2] - Q[0]) @ nn > 0 else [c, l, tip, rr]; N = nrm(nn + d * .5 + UP * .25); f.quad(Q, f.rect(r.choice(('leaf', 'lime', 'lime')), u % 2.2, u % 2.2 + .55, 1., 1.55), np.tile(N, (4, 1)), .5)
    for i in range(int(round(abs(x1 - x0) * .67))):                   # daisies
        x = lerp(x0, x1, (i + .5) / round(abs(x1 - x0) * .67)) + r.uniform(-.2, .2); c = V([x, h(x, sag) + r.uniform(-.15, .2), z + .36]); q = r.uniform(.24, .31); ring = [c + V([math.sin(t) * q, math.cos(t) * q, 0]) for t in np.arange(6) / 6 * 2 * pi]
        for j in range(3): f.quad([c + Z_ * .10, ring[(j * 2 + 2) % 6], ring[(j * 2 + 1) % 6], ring[j * 2]], f.rect('white', .1, .3, 2., 3.4), k=.3)
        f.quad([c + V([-.1, 0, .13]), c + V([0, -.1, .13]), c + V([.1, 0, .13]), c + V([0, .1, .13])], f.rect('gold'), k=.2)
    wy = lambda x: h(x, sag * 1.42) - .30; xs = np.linspace(x0, x1, n + 1)
    for i in range(n): f.tube((xs[i], wy(xs[i]), z + .10), (xs[i + 1], wy(xs[i + 1]), z + .10), .05, None, 3, 'wire', k=.5)
    nb = int(round(abs(x1 - x0) / .75))
    for i in range(nb):                                               # egg shaped lamps
        x = lerp(x0, x1, (i + .5) / nb); c = V([x, wy(x) - .12, z + .10]); col = BULBS[(i + k0) % 6]; f.tube(c + UP * .02, c + UP * .16, .13, .10, 5, 'wire', k=.4); P = [(.17, 0), (.25, -.17), (.23, -.36), (.0, -.56)]; T_ = np.arange(6) / 6 * 2 * pi; G = lambda q, t: V([math.sin(t) * q[0], q[1], math.cos(t) * q[0]])
        for a in range(3):
            for j in range(6): t0, t1 = T_[j], T_[(j + 1) % 6]; Q = [G(P[a + 1], t0), G(P[a + 1], t1), G(P[a], t1), G(P[a], t0)]; N = [nrm(V([v[0], (v[1] + .24) * .8, v[2]]) + 1e-6) for v in Q]; gl.quad(V(Q) + c, gl.rect(col, .05, .4, 3.0 - a * 1.0, 3.5 - a * .8), N, .12)
def rosette(m, x, y=6.35, z=1.02):
    """A puffy ribbon bow round a golden egg."""
    c = V([x, y, z])
    for sg in (-1, 1):
        t = Mesh('_t', T2); t.clump((0, 0, 0), (.62, .40, .26), 8, 3, 2.1, 'blue', 0, turn=0, k=.6); del Mesh.ALL['_t']; an = .42 * sg; M = np.eye(4); M[:3, :3] = [[math.cos(an), -math.sin(an), 0], [math.sin(an), math.cos(an), 0], [0, 0, 1]]
        t.P = [P * [1, .62 + .62 * abs(1), 1] if 0 else V([[p[0], p[1] * (.55 + .75 * np.clip(p[0] * sg / .62 * .5 + .5, 0, 1)), p[2] * (1 + .25 * p[0] * sg)] for p in P]) for P in t.P]; M[:3, 3] = c + V([.60 * sg, .20, .20]); m.grow(M, t)
        for (px, w0), (qx, qy, w1), zz in (((.14, .16), (.62, -1.45, .24), .20),):
            n = 3; L = [(lerp(px, qx, (i / n) ** .7), lerp(-.10, qy, i / n), lerp(w0, w1, i / n), zz + .16 * math.sin(i / n * pi)) for i in range(n + 1)]
            for i in range(n):
                (x0, y0, a0, z0), (x1, y1, a1, z1) = L[i], L[i + 1]; Q = [V([(x1 - a1) * sg, y1, z1]), V([(x1 + a1) * sg, y1, z1]), V([(x0 + a0) * sg, y0, z0]), V([(x0 - a0) * sg, y0, z0])]
                if i == n - 1: Q[0][1] -= .16; Q[1][1] += .12
                N = [nrm([-.45 * sg, .1, 1]), nrm([.45 * sg, .1, 1]), nrm([.45 * sg, .1, 1]), nrm([-.45 * sg, .1, 1])]; I = [0, 1, 2, 3] if sg > 0 else [1, 0, 3, 2]; m.quad(V(Q)[I] + c, m.rect('blue', .05, .42, 2.6 - i * .7, 3.3 - i * .7), V(N)[I], k=.7)
    m.clump(c + V([0, .04, .36]), (.36, .46, .24), 8, 3, 2., 'gold', 0, k=.3)
def build_lights():
    """One 12 unit swag section for in front of `wall` (same origin). Lowest at both ends, so sections meet without a seam."""
    m = Mesh('lights', T2, ground=False); g = Mesh('lights__bulbs', T2, parent='lights', mat='glow', ground=False); swag(m, g, -6, 6, seed=4)
    for x in (-3, 3): rosette(m, x)
    return m

def tree_trunk(m, h, r, lean=.25): m.tube((0, -.1, 0), (lean * .3, h * .35, 0), r * 1.45, r, 8, 'bark'); m.tube((lean * .3, h * .35, 0), (lean, h, 0), r, r * .8, 8, 'bark'); [m.tube((math.cos(a) * r * 2.3, -.05, math.sin(a) * r * 2.3), (math.cos(a) * r * .6, r * 1.6, math.sin(a) * r * .6), r * .55, r * .3, 5, 'bark') for a in (.4, 2.5, 4.5)]
def build_tree_a():
    m = Mesh('tree_a', T2); tree_trunk(m, 4.4, .62); m.tube((.2, 3.0, 0), (2.0, 4.8, .4), .34, .2, 6, 'bark'); m.tube((0, 3.2, 0), (-1.7, 4.7, .5), .28, .18, 6, 'bark')
    m.puffs([((0, 7.0, 0), (3.0, 2.3, 2.8)), ((-2.4, 5.8, .6), (1.9, 1.5, 1.8)), ((2.5, 6.0, .4), (1.9, 1.6, 1.8)), ((.5, 5.4, 1.9), (1.8, 1.35, 1.5)), ((-.4, 5.6, -2.0), (2.0, 1.5, 1.5)), ((.5, 8.9, .1), (1.9, 1.45, 1.8)), ((-1.3, 8.1, .9), (1.3, 1.1, 1.2))], knobs=9, y0=4.4, y1=10.)
    return m
def build_tree_b():
    m = Mesh('tree_b', T2); tree_trunk(m, 3.2, .5, -.12)
    m.puffs([((0, 4.4, 0), (2.5, 1.55, 2.4)), ((.15, 6.6, .1), (2.1, 1.6, 2.0)), ((-.1, 8.7, 0), (1.65, 1.5, 1.6)), ((.1, 10.6, 0), (1.05, 1.2, 1.0)), ((1.5, 5.3, 1.1), (1.1, .95, 1.0)), ((-1.4, 5.4, .9), (1.0, .85, .9))], 'lime', knobs=6, y0=3.2, y1=11.4, low=(.30, .66, .40), flowers=16)
    return m
def build_bush():
    m = Mesh('bush', T2); m.puffs([((0, .95, 0), (1.5, 1.2, 1.3)), ((1.35, .65, .3), (1.0, .85, .95)), ((-1.3, .7, .2), (1.05, .9, 1.0))], knobs=3, y0=.3, y1=2.2, flowers=9, cols=('white', 'pink', 'white'), knob=(.45, .6)); return m

def slab2(m, x0, x1, z0, z1, y, h, out, trim='white', bar='stone'): m.deck = 'stone'; a, b, c, d = x0 - out, x1 + out, z0 - out, z1 + out; m.box(a, b, y, y + h, c, d, side=trim, faces='fblr', v=(.05, 1.38) if trim == 'stone' else (0., None), fit=trim == 'white'); m.quad([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], m.rect('white', .1, .3, .5, 1.)); m.quad([(a, y + h, d), (b, y + h, d), (b, y + h, c), (a, y + h, c)], m.rect('white', .1, .3, 2.6, 3.2))
def houses(m, nx, nz, w, y, h, trim, x, z):
    """One floor round a block of nx by nz bays. Alternate floors and sides start at another bay."""
    q = int(24 / w); c = m.floors = getattr(m, 'floors', -1) + 1; sh = (0, 3, 1, 2, 5, 2, 7, 4)                         # every floor starts elsewhere, so lit rooms never stack up
    for si, (name, r, o) in enumerate(SIDES):
        at = (sh[c % 8] + si * 3) % q
        n, dep = (nx, z) if name in 'fb' else (nz, x); a = 0; O = o * dep - r * (n * w / 2)
        while a < n: st = at; k = min(n - a, q - st); at = (st + k) % q; p = O + r * a * w; p[1] = y; m.quad([p, p + r * k * w, p + r * k * w + UP * h, p + UP * h], m.rect(trim, st * w, (st + k) * w), k=.8); a += k
def wcrown(m, R, y, h=1.6, trim='stone', green=True):
    x0, x1, z0, z1 = R; t = .7; m.box(x0, x1, y, y + h, z0, z1, side=trim, faces='fblr', v=(.02, 1.39)); m.lid(x0 + t, x1 - t, z0 + t, z1 - t, y + h - .5, 'grass' if green else 'stone', 1.6)
    for O, D, L in (((x0, y + h, z1), X_, x1 - x0), ((x1, y + h, z1), -Z_, z1 - z0), ((x1, y + h, z0), -X_, x1 - x0), ((x0, y + h, z0), Z_, z1 - z0)): n = nrm(np.cross(UP, D)); O = V(O, float); m.quad([O, O + D * L, O + D * (L - t) + n * t, O + D * t + n * t], m.rect('white', .1, .3, 2., 3.4)); a, b = O + D * (L - t) + n * t, O + D * t + n * t; m.quad([a - UP * .5, b - UP * .5, b, a], m.rect('white', .1, .3, .4, 1.))
def build_stone():
    m = Mesh('block_stone', T2); X, Z = 15., 9.; F = 3.75; m.box(-X - .8, X + .8, 0, .5, -Z - .8, Z + .8, side='stone', top='stone', faces='fblrt', v=(.05, .5)); y = .5
    for i in range(7):
        houses(m, 10, 6, 3., y, F, 'stonef', X, Z); y += F
        if i in (0, 4): slab2(m, -X, X, -Z, Z, y, .55, .7 if i else 1.0); y += .55
    for sx in (-1, 1):
        for sz in (-1, 1): e = .35; x1, z1 = sx * (X + e), sz * (Z + e); a, b = sorted((x1, x1 - sx * 1.5)); c, d = sorted((z1, z1 - sz * 1.5)); [m.post((a, 0, d), X_, 1.5, .5, y, 'stone', 1.), m.post((b, 0, d), -Z_, 1.5, .5, y, 'stone', 2.), m.post((b, 0, c), -X_, 1.5, .5, y, 'stone', 3.), m.post((a, 0, c), Z_, 1.5, .5, y, 'stone', 4.)]
    slab2(m, -X, X, -Z, Z, y, .7, .9, 'stone'); slab2(m, -X, X, -Z, Z, y + .7, .55, 1.5); R = (-X - .4, X + .4, -Z - .4, Z + .4); wcrown(m, R, y + 1.25, 1.5); t = y + 2.3
    for i, x in enumerate((-12.4, -9.6, -.6, 5.6, 12.2)): q = (1.5, 1.1, 1.1, 1.2, 1.6)[i]; m.clump((x, t + q * .5, 7.2 - (i % 2) * .5), (q * 1.3, q, q * 1.1), 8, 3, 2.7, 'leaf' if i % 2 else 'lime', flat=.35)
    c = V([1.0, t - .45, 2.2]); m.tube(c, c + UP * 3.4, .1, .1, 5, 'white')                                       # parasol, two loungers, a plunge pool
    for i in range(8): a0, a1 = i / 8 * 2 * pi, (i + 1) / 8 * 2 * pi; e = lambda q, rr, yy: c + V([math.sin(q) * rr, yy, math.cos(q) * rr]); m.quad([e(a0, 2.2, 2.75), e(a1, 2.2, 2.75), e(a1, .0, 3.65), e(a0, .0, 3.65)], m.rect('red2' if i % 2 else 'white', .1, .35, 1.2, 3.)); m.quad([e(a0, 2.2, 2.45), e(a1, 2.2, 2.45), e(a1, 2.2, 2.75), e(a0, 2.2, 2.75)], m.rect('red2' if i % 2 else 'white', .1, .35, .8, 1.1))
    for sg, q in ((-1, 'orange'), (1, 'blue')): m.box(c[0] + sg * 1.5 - .55, c[0] + sg * 1.5 + .55, c[1] + .25, c[1] + .5, c[2] - .3, c[2] + 2.6, side='white', top=q, faces='fblrt', fit=True); m.quad([(c[0] + sg * 1.5 - .55, c[1] + .5, c[2] - .1), (c[0] + sg * 1.5 + .55, c[1] + .5, c[2] - .1), (c[0] + sg * 1.5 + .55, c[1] + 1.5, c[2] - .8), (c[0] + sg * 1.5 - .55, c[1] + 1.5, c[2] - .8)], m.rect(q))
    m.box(-7.5, -1.6, t - .5, t + .1, 1.4, 5.2, side='white', faces='fblr', fit=True); m.quad([(-7.5, t + .1, 5.2), (-1.6, t + .1, 5.2), (-1.6, t + .1, 1.4), (-7.5, t + .1, 1.4)], m.rect('white', .1, .3, 2.6, 3.2)); m.quad([(-7.05, t + .13, 4.75), (-2.05, t + .13, 4.75), (-2.05, t + .13, 1.85), (-7.05, t + .13, 1.85)], m.rect('water'), k=.2)
    m.box(5, 10.5, t - .1, t + 3.2, -6, -1.5, side='red', faces='fblr'); m.box(4.7, 10.8, t + 3.2, t + 3.6, -6.3, -1.2, side='white', faces='fblrt', fit=True); m.face((6.9, t, -1.45), X_, UP, 1.5, 2.6, 'shop', u0=4.3, u1=5.6, v0=0, v1=2.9)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): m.tube((-9 + sx * 1.5, t - .1, -3.5 + sz * 1.5), (-9 + sx * 1.2, t + 2.7, -3.5 + sz * 1.2), .16, .16, 4, 'dark')       # water tank
    m.tube((-9, t + 2.6, -3.5), (-9, t + 6.4, -3.5), 2.2, 2.05, 10, 'wood'); m.tube((-9, t + 6.4, -3.5), (-9, t + 8.0, -3.5), 2.45, .1, 10, 'red2', smooth_=False); [m.tube((-9, t + q, -3.5), (-9, t + q + .2, -3.5), 2.28, 2.28, 10, 'dark') for q in (3.3, 5.2)]
    for x, yy in ((-7.5, 8.55), (4.5, 12.3), (10.5, 19.8), (-1.5, 20.9)): m.box(x - .72, x + .72, yy + .1, yy + 1.0, Z, Z + .7, side='white', top='white', faces='flrtu', bot='dark', fit=True); m.quad([(x - .55, yy + .22, Z + .72), (x + .55, yy + .22, Z + .72), (x + .55, yy + .88, Z + .72), (x - .55, yy + .88, Z + .72)], m.rect('dark'))
    return m
def awning(m, x0, x1, y, z, d=1.9, h=1.0, out=Z_, right=X_):
    """Sloped striped awning with a hanging scalloped edge (cut as pointed flaps)."""
    a, b = V([0, y + h, 0]) + right * x0 + out * z, V([0, y + h, 0]) + right * x1 + out * z; f = out * d - UP * h; L = x1 - x0; n = max(1, int(round(L / 2.25)))
    for i in range(n):
        p, q = lerp(a, b, i / n), lerp(a, b, (i + 1) / n); m.quad([p + f, q + f, q, p], m.rect('awning', 0, 2.25, .5, 3.4)); m.quad([p + f - UP * .05, p - UP * .05, q - UP * .05, q + f - UP * .05], m.rect('awning', 0, 2.25, .5, 3.4), k=1.)
        for j in range(3): u, v = lerp(p, q, j / 3) + f, lerp(p, q, (j + 1) / 3) + f; m.quad([lerp(u, v, .22) - UP * .62, lerp(u, v, .78) - UP * .62, v - UP * 0, u], m.rect('awning', j * .75, j * .75 + .75, .0, .5)); m.quad([lerp(u, v, .78) - UP * .62, lerp(u, v, .22) - UP * .62, u, v], m.rect('awning', j * .75, j * .75 + .75, .0, .5))
    m.quad([a + f, a, a - UP * h * 1.0, a + f], m.rect('awning', .05, .3, 1, 2)); m.quad([b, b + f, b + f, b - UP * h * 1.0], m.rect('awning', .05, .3, 1, 2))
def build_brick():
    m = Mesh('block_brick', T2); X, Z = 12., 9.; F = 3.75; S = 150 / P2; m.box(-X - 1.4, X + 1.4, 0, .4, -Z - 1.4, Z + 1.4, side='stone', top='stone', faces='fblrt', v=(.05, .45)); y = .4
    houses(m, 4, 3, 6., y, S, 'shop', X, Z); m.r = np.random.RandomState(5); y += S; slab2(m, -X, X, -Z, Z, y, .5, .55); y += .5
    awning(m, -11.6, -6.4, 2.75, Z + .02); awning(m, -5.6, -.4, 2.75, Z + .02); awning(m, .4, 5.6, 2.75, Z + .02); awning(m, 6.4, 11.6, 2.75, Z + .02); awning(m, -8.6, -.4, 2.75, X + .02, out=X_, right=-Z_); awning(m, .4, 8.6, 2.75, X + .02, out=-X_, right=Z_)
    for i in range(4): houses(m, 4, 3, 6., y, F, 'redf', X, Z); y += F
    for sx in (-1, 1):
        for sz in (-1, 1): e = .3; x1, z1 = sx * (X + e), sz * (Z + e); a, b = sorted((x1, x1 - sx * .85)); c, d = sorted((z1, z1 - sz * .85)); y0 = .4 + S + .5; [m.post((a, 0, d), X_, .85, y0, y, 'white') if 0 else m.quad([(a, y0, d), (b, y0, d), (b, y, d), (a, y, d)], m.rect('white')), m.quad([(b, y0, d), (b, y0, c), (b, y, c), (b, y, d)], m.rect('white')), m.quad([(b, y0, c), (a, y0, c), (a, y, c), (b, y, c)], m.rect('white')), m.quad([(a, y0, c), (a, y0, d), (a, y, d), (a, y, c)], m.rect('white'))]
    slab2(m, -X, X, -Z, Z, y, .7, .8); wcrown(m, (-X - .1, X + .1, -Z - .1, Z + .1), y + .7, 1.5, 'red'); t = y + 1.7
    for x, z in ((-9.6, -5.5), (-7.4, -5.5), (8.8, -6)): m.box(x - .8, x + .8, t, t + 2.4, z - .8, z + .8, side='red', faces='fblr', v=(0, 2.4)); m.box(x - 1., x + 1., t + 2.4, t + 2.8, z - 1., z + 1., side='white', faces='fblrt', fit=True); m.tube((x, t + 2.8, z), (x, t + 3.5, z), .42, .5, 7, 'orange')
    for i, x in enumerate((-10, -6.6, 6.4, 9.8)): q = (1.3, 1.0, 1.1, 1.4)[i]; m.clump((x, t + q * .5, 6.7 - (i % 2) * .7), (q * 1.3, q, q * 1.1), 8, 3, 2.7, 'lime' if i % 2 else 'leaf', flat=.35)
    c = V([0, t, 1.5]); m.tube(c, c + UP * .5, 2.7, 2.5, 12, 'white', cap=True); m.tube(c + UP * .5, c + UP * 1.5, .9, .7, 10, 'gold'); m.tube(c + UP * 1.5, c + UP * 3.0, .9, 2.0, 12, 'gold'); m.tube(c + UP * 3.0, c + UP * 2.9, 2.02, 1.7, 12, 'white')      # the egg in its cup
    prof = [(1.7, 2.7), (2.05, 3.5), (2.2, 4.4), (2.1, 5.5), (1.72, 6.6), (1.0, 7.45), (0, 7.85)]; sg = 12
    for i in range(6):
        for j in range(sg):
            G = lambda k, t: V([math.sin(t) * prof[k][0], prof[k][1], math.cos(t) * prof[k][0]]); t0, t1 = j / sg * 2 * pi, (j + 1) / sg * 2 * pi; Q = [G(i, t0), G(i, t1), G(i + 1, t1), G(i + 1, t0)]; m.quad(V(Q) + c, m.rect(('white', 'orange', 'white', 'blue', 'white', 'white')[i], .05, .42, 1.2 + i * .35, 1.5 + i * .35), [nrm(V([v[0], (v[1] - 4.9) * .62, v[2]])) for v in Q], .6)
    return m

def lattice(m, a, b, w, face, n, trim='yellow', leg=.42, br=.24, k0=0):
    """Square lattice girder from a to b with n crossings per side."""
    a, b = V(a, float), V(b, float); d = nrm(b - a); f = nrm(face); r = nrm(np.cross(f, d)); h = w / 2; C = [(r + f) * h, (r - f) * h, (-r - f) * h, (-r + f) * h]; yl = lambda P, Q, ww, nn, sd_: m.beam(P, Q, ww, ww, nn, trim=trim, sides=sd_, fin=trim, v=(1.2, 1.2 + ww * 2), k=.45)
    for c in C: yl(a + c, b + c, leg, f, 'fblr')
    for i in range(4):
        p, q = C[i], C[(i + 1) % 4]; o = nrm(p + q)
        for j in range(n): t0, t1 = j / n, (j + 1) / n; s0, s1 = (p, q) if (i + j) % 2 else (q, p); yl(lerp(a, b, t0) + s0, lerp(a, b, t1) + s1, br, o, 'fb')
def build_crane():
    H = 58.; m = Mesh('crane', T2); m.box(-3.4, 3.4, 0, 1.4, -3.4, 3.4, side='stone', top='stone', faces='fblrt', v=(.05, 1.38)); lattice(m, (0, 1.4, 0), (0, H - 1, 0), 2.6, Z_, 14, leg=.5, br=.26); m.box(-1.7, 1.7, H - 1, H, -1.7, 1.7, side='dark', faces='fblrtu', fit=True)
    j = Mesh('crane__jib', T2, parent='crane', at=(0, H, 0), ground=False); j.tube((0, 0, 0), (0, .9, 0), 1.9, 1.9, 10, 'yellow', smooth_=True); j.box(-1.6, 1.6, .9, 2.2, -1.6, 1.6, side='yellow', top='yellow', faces='fblrt', fit=True); y = 2.6
    lattice(j, (0, 2.2, 0), (0, 9.5, 0), 1.7, Z_, 3, leg=.34, br=.2); lattice(j, (1.2, y + .8, 0), (34, y + .8, 0), 1.7, UP, 15, leg=.32, br=.18); lattice(j, (-1.2, y + .8, 0), (-12.5, y + .8, 0), 1.7, UP, 5, leg=.32, br=.18)
    for x in (24, 12, -11.5): j.tube((0, 9.4, 0), (x, y + 1.6, 0), .09, None, 4, 'dark', k=.5)
    for x in (-11.4, -9.6, -7.8): j.box(x - .75, x + .75, y - 2.6, y + 1.2, -1.3, 1.3, side='stone', top='stone', faces='fblrtu', bot='white', v=(.05, 2.8), start=x + 12)
    j.box(1.4, 3.6, -1.6, 1.4, 1.2, 3.3, side='white', top='white', faces='fblrtu', bot='white', fit=True)      # cab, big window
    for O, D, L in (((1.6, -.9, 3.34), X_, 1.8), ((3.64, -.9, 3.1), -Z_, 1.7)): j.quad([V(O, float), V(O) + D * L, V(O) + D * L + UP * 1.9, V(O) + UP * 1.9], j.rect('stonef', 1.0, 2.0, 1.0, 2.9), k=.4)
    x = 25.; j.box(x - 1, x + 1, y - .5, y, -.9, .9, side='dark', top='dark', faces='fblrtu', bot='dark', fit=True); L = 17.; [j.tube((x + q, y - .5, 0), (x + q * .4, y - L, 0), .07, None, 4, 'dark') for q in (-.5, .5)]; c = V([x, y - L, 0])
    j.box(x - .6, x + .6, c[1] - 1.1, c[1] + .2, -.45, .45, side='red2', top='red2', faces='fblrtu', bot='red2', fit=True); e = c - UP * 5.4         # and what it lifts: a big spotted egg in a sling
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)): j.tube(c - UP * 1.1, e + V([sx * 1.55, -.1, sz * 1.55]), .08, None, 4, 'dark')
    j.box(e[0] - 2.1, e[0] + 2.1, e[1] - 3.0, e[1] - 2.6, -2.1, 2.1, side='wood', top='wood', faces='fblrtu', bot='wood', fit=True); [j.tube(e + V([sx * 1.55, -.1, sz * 1.55]), e + V([sx * 1.95, -2.7, sz * 1.95]), .08, None, 4, 'dark') for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    prof = [(.0, -2.6), (1.2, -2.3), (1.95, -1.2), (2.05, -.1), (1.75, 1.2), (1.1, 2.3), (.5, 2.8), (0, 2.95)]; sg = 12
    for i in range(7):
        for q in range(sg): G = lambda k, t: V([math.sin(t) * prof[k][0], prof[k][1], math.cos(t) * prof[k][0]]); t0, t1 = q / sg * 2 * pi, (q + 1) / sg * 2 * pi; Q = [G(i, t0), G(i, t1), G(i + 1, t1), G(i + 1, t0)]; col = 'pink' if i == 3 else 'white'; j.quad(V(Q) + e, j.rect(col, .05, .42, .8 + i * .35, 1.2 + i * .35), [nrm(V([v[0], (v[1] - .1) * .6, v[2]]) + 1e-9) for v in Q], .7)
    return m
def lamp(m, p, d, r=.62):
    """Shade like a bell with a bright bulb in it. d: from the neck to the mouth."""
    p, d = V(p, float), V(d, float); u = m.rect('yellow', .3, 2.7, .8, 1.4); m.tube(p, p + d * .25, .16, .24, 8, uv=u); m.tube(p + d * .25, p + d, .24, r, 8, uv=u); t = nrm(d); a = nrm(np.cross(t, X_)); b = np.cross(t, a); R_ = [p + d + (a * math.cos(q) + b * math.sin(q)) * r for q in np.arange(8) / 8 * 2 * pi]; c = p + d * .72; [m.quad([R_[(j + 1) % 8], R_[j], c, c], m.rect('dark', .1, .3, 2.6, 3.2), k=.6) for j in range(8)]; m.clump(p + d * .92, .30, 6, 1, 2, 'white', 0, k=.05)
def build_billboard():
    """Board 16 x 8.75 on two studded posts, frame, catwalk, lamps. The picture is ours: art/build/city/board.png."""
    m = Mesh('billboard', T2); y0, W, H = 8.5, 16., 8.75; 
    for x in (-5, 5): m.box(x - 1.3, x + 1.3, 0, .9, -1.9, .7, side='stone', top='stone', faces='fblrt', v=(.05, .95)); m.tube((x, .9, -.6), (x, y0 + H - 1, -.6), .55, .5, 10, uv=m.rect('yellow', .3, 2.7, .8, 1.4), k=.6); m.tube((x, .9, -.6), (x, 1.5, -.6), .85, .75, 10, 'dark'); m.tube((x, 1, -3.4), (x, y0 + 4, -.8), .28, .28, 6, 'dark')
    m.quad([(-W / 2, y0, .3), (0, y0, .3), (0, y0 + H, .3), (-W / 2, y0 + H, .3)], m.rect('board', 0, 6), k=.35); m.quad([(0, y0, .3), (W / 2, y0, .3), (W / 2, y0 + H, .3), (0, y0 + H, .3)], m.rect('board', 6, 12), k=.35)
    e = .75; X, Y0, Y1 = W / 2 + e, y0 - e, y0 + H + e
    for x0, x1, a, b in ((-X, X, Y0, y0), (-X, X, y0 + H, Y1), (-X, -W / 2, y0, y0 + H), (W / 2, X, y0, y0 + H)):
        c = .16; F = [(x0 + c * (x0 == -X), a + c * (a == Y0), .65), (x1 - c * (x1 == X), a + c * (a == Y0), .65), (x1 - c * (x1 == X), b - c * (b == Y1), .65), (x0 + c * (x0 == -X), b - c * (b == Y1), .65)]; m.quad(F, m.rect('yellow', 0, 3, 1.0, 2.6) if x1 - x0 > 3 else m.rect('yellow', 0, 3, 1.0, 2.6)[[3, 0, 1, 2]])
    for O, D, L in (((-X, Y0, -.3), X_, 2 * X),): m.quad([(-X, Y0, -.3), (X, Y0, -.3), (X, Y0, .5), (-X, Y0, .5)], m.rect('yellow', .2, 2, .1, .5))
    m.quad([(-X, Y1, .5), (X, Y1, .5), (X, Y1, -.3), (-X, Y1, -.3)], m.rect('yellow', .2, 2, 3, 3.5)); m.quad([(X, Y0, .5), (X, Y0, -.3), (X, Y1, -.3), (X, Y1, .5)], m.rect('yellow', .2, 2, .1, .5)); m.quad([(-X, Y0, -.3), (-X, Y0, .5), (-X, Y1, .5), (-X, Y1, -.3)], m.rect('yellow', .2, 2, .1, .5))
    for a, b, nn in (((-X, Y1, .5), (X, Y1, .5), 'u'), ((-X, Y0, .5), (X, Y0, .5), 'd')): s_ = 1 if nn == 'u' else -1; Q = [(-X, Y1 - .16, .65) if s_ > 0 else (-X, Y0, .5), (X, Y1 - .16, .65) if s_ > 0 else (X, Y0, .5), (X, Y1, .5) if s_ > 0 else (X, Y0 + .16, .65), (-X, Y1, .5) if s_ > 0 else (-X, Y0 + .16, .65)]; m.quad(Q, m.rect('yellow', 0, 3, 3.1, 3.5))
    for (x0, y_, z0), (x1, y1_, z1), sgn in (((-W / 2, 0, .65), (-W / 2, 0, .3), 1), ((W / 2, 0, .3), (W / 2, 0, .65), 1)): m.quad([(x0, y0, z0), (x1, y0, z1), (x1, y0 + H, z1), (x0, y0 + H, z0)], m.rect('dark'))
    m.quad([(-W / 2, y0 + H, .3), (W / 2, y0 + H, .3), (W / 2, y0 + H, .65), (-W / 2, y0 + H, .65)], m.rect('dark')); m.quad([(-W / 2, y0, .65), (W / 2, y0, .65), (W / 2, y0, .3), (-W / 2, y0, .3)], m.rect('dark'))
    n = 11                                                            # bulbs round the frame
    for i in range(n): [m.clump((lerp(-X + .4, X - .4, i / (n - 1)), y, .70), .21, 7, 1, 2, 'gold' if i % 2 else 'white', 0, k=.1) for y in (Y0 + .38, Y1 - .38)]
    m.quad([(X, Y0, -.3), (-X, Y0, -.3), (-X, Y1, -.3), (X, Y1, -.3)], m.rect('dark')); [m.box(x - .2, x + .2, Y0, Y1, -.62, -.3, side='dark', faces='blr', fit=True) for x in (-7, -2.5, 2.5, 7)]
    m.box(-X, X, Y0 - 1.05, Y0 - .8, .2, 2.0, side='dark', top='dark', bot='dark', faces='fblrtu', fit=True)                                       # catwalk and lamps
    for i in range(9): x = lerp(-X + .1, X - .1, i / 8); m.tube((x, Y0 - .8, 1.92), (x, Y0 + .35, 1.92), .06, None, 4, 'yellow')
    m.tube((-X, Y0 + .35, 1.92), (X, Y0 + .35, 1.92), .07, None, 4, 'yellow')
    for x in (-5.4, 0, 5.4): m.tube((x, Y1 - .1, .2), (x, Y1 + .9, 1.5), .09, None, 5, 'dark'); m.tube((x, Y1 + .9, 1.5), (x, Y1 + .75, 2.3), .09, None, 5, 'dark'); lamp(m, (x, Y1 + 1.05, 1.95), (0, -.72, .22))
    return m
CITY2 = dict(wall=build_wall, wall_corner=build_corner, lights=build_lights, block_stone=build_stone, block_brick=build_brick, crane=build_crane, billboard=build_billboard, tree_a=build_tree_a, tree_b=build_tree_b, bush=build_bush)

# ================================================================ 5b. THE BILLBOARD PICTURE (ours: an egg racing past the moon, "UP!")
def board(samples=48):
    import bpy; from mathutils import Vector, Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.render.resolution_x, sc.render.resolution_y = 768, 420; sc.view_settings.view_transform = 'Standard'; sc.render.film_transparent = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
    lin = lambda c: tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in hexc(c)) + (1,)
    def mat(col, rough=.25, em=0., attr=False):
        m = bpy.data.materials.new('m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = .5; b.inputs['Coat Roughness'].default_value = .06
        if em: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = em
        if attr: a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'c'; m.node_tree.links.new(a.outputs[0], b.inputs['Base Color']); m.node_tree.links.new(a.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = em or .12
        return m
    def add(vs, fs, m, smooth=True, cols=None):
        me = bpy.data.meshes.new('o'); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); o = bpy.data.objects.new('o', me); sc.collection.objects.link(o); me.materials.append(m); [setattr(f, 'use_smooth', smooth) for f in me.polygons]
        if cols is not None: a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[cols, np.ones(len(cols))].astype(np.float32).ravel())
        return o
    def ball(c, r, m, n=40, f=None, cols=None, M=np.eye(3)):
        T, P = np.meshgrid(np.arange(n) / n * 2 * pi, np.linspace(0, pi, n // 2 + 1)); D = np.stack([np.sin(P) * np.cos(T), np.sin(P) * np.sin(T), np.cos(P)], -1).reshape(-1, 3); k = f(D) if f else np.ones(len(D)); vs = (D * k[:, None]) @ np.asarray(M).T * r + V(c); fs = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(n // 2) for j in range(n)]; return add(vs, fs, m, cols=cols(D) if cols else None)
    def slab(P, z, th, m, bev=.05, holes=()):                             # flat shape with a fat rounded edge. P in x, y
        cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = th; cu.bevel_depth = bev; cu.bevel_resolution = 4
        for Q in (P, *holes): sp = cu.splines.new('POLY'); sp.points.add(len(Q) - 1); [setattr(sp.points[i], 'co', (x, y, 0, 1)) for i, (x, y) in enumerate(Q)]; sp.use_cyclic_u = True
        o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); o.location = (0, 0, z); cu.materials.append(m); return o
    # looking down -z at the x, y plane; the board is 16 x 8.75
    g = bpy.data.materials.new('bg'); g.use_nodes = True; nt = g.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'c'; nt.links.new(at.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0]); n = 60; xs, ys = np.meshgrid(np.linspace(-11, 11, n), np.linspace(-7, 7, n)); t = np.clip((ys + 4.6) / 9.2, 0, 1).ravel()[:, None]; f = lambda c: V(lin(c)[:3]); col = np.where(t < .35, lerp(f('#ff8fd0'), f('#a94dff'), t / .35), lerp(f('#a94dff'), f('#2d1bb8'), (t - .35) / .65)); a = np.arctan2(ys.ravel() + 6.0, xs.ravel() + 5.6); ray = (np.sin(a * 22) > 0) * .10; col = col * (1 + ray[:, None] * 1.6)
    n2 = 240; xs, ys = np.meshgrid(np.linspace(-11, 11, n2), np.linspace(-7, 7, n2)); t = np.clip((ys + 4.6) / 9.2, 0, 1).ravel()[:, None]; col = np.where(t < .4, lerp(f('#ff9ad2'), f('#9a45f5'), t / .4), lerp(f('#9a45f5'), f('#2a22c4'), (t - .4) / .6)); a = np.arctan2(ys.ravel() + 6.5, xs.ravel() + 6.); col = col * (1 + .16 * sst(-.1, .1, np.sin(a * 26))[:, None]); add(np.stack([xs.ravel(), ys.ravel(), np.full(n2 * n2, -3.2)], 1), [(i * n2 + j, i * n2 + j + 1, (i + 1) * n2 + j + 1, (i + 1) * n2 + j) for i in range(n2 - 1) for j in range(n2 - 1)], g, cols=col)
    # moon with bowls in it
    R_ = np.random.RandomState(4); C = R_.normal(size=(26, 3)); C /= np.linalg.norm(C, axis=1, keepdims=True); W = R_.uniform(.12, .42, 26); bowl = lambda D: 1 - .42 * sum(.055 * w / .3 * (1 - sst(.55, 1., np.arccos(np.clip(D @ c, -1, 1)) / w)) - .026 * np.exp(-((np.arccos(np.clip(D @ c, -1, 1)) / w - 1.05) / .16) ** 2) * w / .3 for c, w in zip(C, W))
    ball((5.4, 2.5, -1.9), 2.35, mat('#ffe68a', .6, .16), 150, bowl)
    # the egg: orange zigzag, teal belt
    def ecol(D):
        th = np.arctan2(D[:, 0], D[:, 1]); y = D[:, 2] + .10 * np.abs(((th / (2 * pi) * 9) % 1) * 2 - 1); c = np.tile(f('#fffaf0'), (len(D), 1)); c[(y > .22) & (y < .50)] = f('#ff6a00'); c[(y > -.22) & (y < .02)] = f('#00c2c8'); c[(y > -.60) & (y < -.38)] = f('#ffc21a'); return c
    an = -.88; ax = V([-math.sin(an), math.cos(an), 0.]); e1 = nrm(np.cross(ax, [.25, .1, 1.])); e2 = np.cross(ax, e1); M = np.stack([e1, e2, ax], 1) @ np.diag([1.0, 1.0, 1.32]); taper = lambda D: 1 - .13 * np.clip(D[:, 2], 0, 1) ** 1.4
    egg = V([1.1, .15, 1.3]); ball(egg, 1.80, mat('#ffffff', .14, .22, True), 320, taper, ecol, M)
    # rainbow it draws behind it
    for i, c in enumerate(('#ff3b4e', '#ff9a1f', '#ffe11f', '#33d94c', '#22b8ff', '#a24bff')):
        k = (i - 2.5) * .46; P = []; N_ = 46
        for j in range(N_ + 1): t = j / N_; p_ = lerp(V([-10.2, -4.6, -.3]), egg - ax * 1.6, t) + V([0, 0, 0]) + V([1.1, -1.9, 0]) * math.sin(t * pi) * .75; nn = nrm(V([-.55, 1, 0]) * (1 - t) + V([-ax[1], ax[0], 0]) * t); P.append(p_ + nn * k * (1.12 - .32 * t) * -1)
        cu = bpy.data.curves.new('r', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .27; cu.bevel_resolution = 6; sp = cu.splines.new('POLY'); sp.points.add(N_); [setattr(sp.points[j], 'co', (*P[j], 1)) for j in range(N_ + 1)]; [setattr(sp.points[j], 'radius', 1.15 - .35 * j / N_) for j in range(N_ + 1)]; o = bpy.data.objects.new('r', cu); sc.collection.objects.link(o); cu.materials.append(mat(c, .2, .22))
    white = mat('#ffffff', .5, .12); r = np.random.RandomState(2)
    for x in np.linspace(-9, 9, 24): q = r.uniform(.8, 1.35); ball((x, -4.75 + .5 * r.rand() + .35 * abs(x) / 9, 1.4 + r.rand()), q, white, 28)
    for cx, cy, q in ((6.9, -1.3, .52), (-1.9, 3.3, .42)): [ball((cx + ox * q, cy + oy * q, .3), rr * q, white, 26) for ox, oy, rr in ((-1.1, 0, .75), (0, .3, 1.05), (1.1, .05, .8), (1.9, -.15, .5), (-1.9, -.15, .5))]
    gold = mat('#ffc81a', .18, .25)
    for x, y, q, a in ((3.6, -2.0, .62, .2), (-.6, 2.7, .42, -.3), (7.2, .6 - 1.0, .0, 0), (2.7, 3.3, .46, .5), (-6.9, 3.4, .36, .1), (7.1, -2.7, .4, .4)):
        if q: o = slab([(math.sin(k / 10 * 2 * pi) * q * (1 if k % 2 == 0 else .55), math.cos(k / 10 * 2 * pi) * q * (1 if k % 2 == 0 else .55)) for k in range(10)], .9, q * .12, gold, q * .20); o.location = (x, y, .9); o.rotation_euler = (.15, -.2, a)
    # UP!
    arc = lambda cx, cy, r0, a, b, n=20: [(cx + r0 * math.cos(lerp(a, b, i / n)), cy + r0 * math.sin(lerp(a, b, i / n))) for i in range(n + 1)]
    U = [(-.95, 1.25), (-.95, -.35)] + arc(0, -.35, .95, pi, 2 * pi)[1:] + [(.95, 1.25), (.32, 1.25), (.32, -.35)] + arc(0, -.35, .32, 0, -pi)[1:] + [(-.32, 1.25)]; P = [(-.85, -1.3), (-.85, 1.25), (.10, 1.25)] + arc(.10, .42, .83, pi / 2, -pi / 2)[1:] + [(-.22, -.41), (-.22, -1.3)]; H_ = [(-.22, .72), (-.22, .13), (.06, .13)] + arc(.06, .425, .295, -pi / 2, pi / 2)[1:]; Xc = [(-.40, 1.25), (-.24, -.30), (.24, -.30), (.40, 1.25)]
    ink, yel = mat('#150C2B', .5), mat('#ffd91c', .15, .32)
    for Q, hl, dx, dy, ro in ((U, (), -6.05, .75, .10), (P, (H_,), -3.85, .95, -.04), (Xc, (), -2.15, 1.15, -.16)):
        for m_, z_, bv, th in ((ink, 1.55, .27, .16), (yel, 2.05, .09, .22)): o = slab(Q, 0, th, m_, bv, hl if m_ is yel else ()); o.location = (dx, dy, z_); o.rotation_euler = (0, 0, ro); o.scale = (1.12, 1.12, 1)
    for m_, z_, q in ((ink, 1.45, .56), (mat('#ffffff', .15, .3), 1.9, .37)): ball((-2.32, .05, z_), q, m_, 40, None, None, np.diag([1, 1.22, .6 if m_ is not ink else .4]))
    for p_, e, sz, c in (((-7, 9, 12), 1500, 6, (1, .96, .9)), ((9, -3, 9), 420, 8, (.75, .8, 1)), ((3, 7, -1), 500, 3, (1, .7, .95))): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = sz; l.color = c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = p_; o.rotation_euler = (Vector((0, 0, 0)) - Vector(p_)).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .70, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 16; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = (0, 0, 20); sc.camera = o; sc.render.filepath = OUT + '/board.png'; bpy.ops.render.render(write_still=True)

# ================================================================ 6. RUN
def make(names, table, sheet, path):
    import time; done = []
    for n in names:
        t = time.time(); before = set(Mesh.ALL); table[n](); new = [Mesh.ALL[k] for k in Mesh.ALL if k not in before]
        for m in new: shade(m, [o for o in new if o is not m])
        done += new; print(n, [(m.name, m.tris()) for m in new], 'size', np.round(np.ptp(np.concatenate([V(m.P).reshape(-1, 3) + (m.at - new[0].at) for m in new]), 0), 1), f'{time.time() - t:.1f}s', flush=True)
    print(path, write_glb(path, done), 'bytes raw')

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); from PIL import Image; import json; J = OUT + '/trims.json'
    if 'slim' in sys.argv: [slim(a) for a in sys.argv if a.endswith('.glb')]; sys.exit()
    if 'board' in sys.argv: board(int(next((a for a in sys.argv[1:] if a.isdigit()), 48))); sys.exit()
    save = lambda a, n: Image.fromarray((a * 255 + .5).astype(np.uint8)).save(OUT + '/' + n)
    arg = dict(a.split('=') for a in sys.argv[1:] if '=' in a); do = arg.get('sheet', '12')
    if 'sheets' in sys.argv or not os.path.exists(J):
        if '1' in do: save(sheet1(), 'city1.png')
        if '2' in do: save(sheet2(), 'city2.png')
        old = json.load(open(J)) if os.path.exists(J) else {}; json.dump({'1': T1 or old.get('1', {}), '2': T2 or old.get('2', {})}, open(J, 'w'))
    if 'sheets' not in sys.argv:
        d = json.load(open(J)); T1.update(d['1']); T2.update(d['2']); import bpy; only = arg.get('only', '').split(',') if arg.get('only') else None
        for table, sheet, f in ((CITY1, T1, 'city1'), (CITY2, T2, 'city2')):
            names = [n for n in table if not only or n in only]
            if names: make(names, table, sheet, f'{OUT}/{f}{arg.get("tag", "")}.glb')

# ================================================================ TILING, SIZES, MATERIAL
# TILING. All pieces stand on y = 0, face +z, and are placed with instancing (one mesh each; a few have a child, see below).
#   wall         12 long (x -6..6), 9 high. Inner face on z = 0, body goes back to z = -2.9, cap sticks out to z = .5, stone foot to z = .45.
#                Repeat every 12 units along x: bricks, checks and the hanging teeth (every 3 units) all meet. Stretching x by up to 5 per cent does not show.
#                Around the square, 46 from the middle: rotate by 0 / -90 / 180 / 90 degrees, so that +z looks at the lawn.
#   wall_corner  origin = where the two inner faces meet, the arena lies towards -x and +z (back right corner; rotate by -90, 180, 90 for the next ones). Has 4 units of wall on both sides,
#                a pier 3.3 out and 1.6 in, 9.9 high, and a flag to y 17. So the runs of `wall` between two corners measure 2 x 46 - 8 = 84 = 7 pieces. It may also simply overlap.
#   lights       one 12 unit section with 2 bows and 16 lamps, SAME origin as `wall`: put it at the same spot and rotation. Child `lights__bulbs` has the material name "glow".
#   towers       tower_glass_a 22 x 100 x 22, _b 31 x 74 x 23, _c 24 x 114 x 24, tower_lattice 28 x 93 x 28, block_step 34 x 42 x 23, block_stone 33 x 38 x 21, block_brick 28 x 29 x 21.
#                Finished on all four sides and on top. Free to scale between .8 and 1.4 and to turn by 90 degrees: each turn shows another pattern of lit windows.
#   crane        stands on y 0, mast to y 58; child `crane__jib` turns round y at (0, 58, 0), reaches 34 to +x and lifts a big egg.
#   billboard    board 16 x 8.75 with our "UP!" picture (city.py board), stands on two posts, faces +z.
#   tree_a 9 wide 11 high, tree_b 6 wide 12 high (blossoms), bush 5 wide 2.5 high: turn and scale freely.
# MATERIAL. toyMaterial({ map, vertexColors: true }). Baked shade between the parts is in the vertex colours.
#   The atlas alpha is 1 - shine / 2: 1 = plain plastic, .5 = glass, lit rooms, lamps. It never makes anything see-through (keep transparent: false).
#   To use it, pass this hook, which keeps glass and lit rooms bright in the shade, turns glass sky-pale at a flat angle and slides light streaks over it as the camera moves:
#   key: 'win', frag: `{ float w = saturate( ( 1.0 - sampledDiffuseColor.a ) * 2.0 ); vec3 V0 = normalize( vViewPosition ), N0 = normalize( vNormal ), r = ( vec4( reflect( -V0, N0 ), 0.0 ) * viewMatrix ).xyz;
#     float f = pow( 1.0 - saturate( dot( N0, V0 ) ), 3.0 ), q = fract( r.y * 1.25 + ( r.x + r.z ) * 0.6 ), b = smoothstep( 0.0, 0.03, q ) * smoothstep( 0.20, 0.17, q ) + 0.6 * smoothstep( 0.25, 0.27, q ) * smoothstep( 0.32, 0.30, q );
#     totalEmissiveRadiance += w * ( diffuseColor.rgb * 0.80 + vec3( 0.16, 0.42, 0.62 ) * ( 0.75 * f + 0.20 * b ) ); diffuseColor.rgb *= 1.0 - 0.62 * w; }`
