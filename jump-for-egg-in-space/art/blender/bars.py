"""bars.py - the first five weights: bar_hay, bar_churn, bar_pumpkin, bar_tyre, bar_crater.
    $PY art/blender/bars.py [atlas_size] [samples] [only,these]      -> art/build/bars1/{bars1.glb, atlas.png}
The bar lies along X, the grip centre is the origin, hands go at x = -1.05 and +1.05. grip_and_collar() is the shared part: every bar uses it."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shops import *
RX = R_('Y', 90)                                   # turns a lathe's Z axis into +X
def grip_and_collar(x0=1.42, accent=CORAL):
    """Shared by all weights. Steel rod, wrapped hand grips, and a fat yolk collar with egg studs, a cream washer and a quick-release lever. The weight starts at x0 + .42."""
    BR = .135
    def rod(P, N):
        x, y, z = P.T; ax = np.abs(x); a = np.arctan2(y, z) / (2 * np.pi); c = metal(STEEL, STEEL2, 3, brush=(.3, 3, 3))(P, N); c = mx(c, '#ffffff', ss(.3, .8, N[:, 2]) * .4)
        s = (ax * 5.2 + a * np.sign(x)) % 1; g_ = (ax > .60) & (ax < 1.44); w = fill(P, INDIGO); w = mx(w, '#4658c8', ss(.12, .30, s) * (1 - ss(.55, .9, s)) * .9); w = mx(w, '#1b1f66', 1 - ss(.02, .10, np.minimum(s, 1 - s))); w = mx(w, YOLK, np.exp(-((s - .5) / .055) ** 2) * ((a * 9 * 1) % 1 < .55) * .95)
        c = np.where(g_[:, None], w, c); c = mx(c, accent, (np.abs(ax - .565) < .045) * 1.); return mx(c, CREAM, (np.abs(ax - .50) < .02) * 1.)
    xs = [-1.42, -1.05, -.62, -.52, -.48, .48, .52, .62, 1.05, 1.42]
    def rr(x): ax = abs(x); return .158 + .008 * math.cos((ax - 1.05) * 7) if .56 <= ax <= 1.5 else .172 if .5 <= ax < .56 else BR
    P_(loft('rod', [(x, 0, 0, rr(x), rr(x), 2) for x in xs], seg=10, sub=1, cap=(0, 0), ref=(0, 0, 1)), rod, flat=False, texel=1.15, ao=.5, lit=.5)
    M = T_(x0) @ RX
    def drum(P, N):
        x, y, z = P.T; r = np.hypot(y, z); c = enamel(YOLK, 5, '#e07d10', under=.35)(P, N); a = np.arctan2(z, y) / (2 * np.pi) * 16; tr = np.abs((a % 1) - .5) * 2; c = mx(c, '#c9640f', (x > x0 + .305 + .055 * tr) * .9); c = mx(c, '#ffe08a', np.exp(-((x - x0 - .06) / .022) ** 2) * .8); return mx(c, '#c96a12', (np.abs(N[:, 0]) > .8) * (r < .27) * .6)
    P_(lathe('hub', [(.17, -.12), (.225, -.10), (.245, -.03), (.245, .03)], 12, M), lambda P, N: mx(metal(STEEL, STEEL2, 8)(P, N), INDIGO, (P[:, 0] > x0 - .045) * 1.), mirror=True, ao=.8, lit=.5)
    P_(lathe('drum', [(.20, .0), (.385, .0), (.44, .055), (.445, .33), (.40, .38)], 15, M), drum, mirror=True, ao=.9, lit=.5, texel=1.1)
    P_(lathe('washer', [(.36, .35), (.56, .36), (.57, .43), (.52, .48), (.38, .48)], 16, M), lambda P, N: mx(enamel(CREAM, 7, '#e7b98a', under=.35)(P, N), accent, (np.abs(np.hypot(P[:, 1], P[:, 2]) - .47) < .022) * (np.abs(N[:, 0]) > .7) * .9), mirror=True, ao=.9, lit=.5)
    e = blob('stud', lambda a, v: (x0 + .175 + math.cos(a) * (.118 + .022 * math.cos(a)) * [1.06, .82, .0][int(v * 2 + .01)], math.sin(a) * .092 * [1.06, .82, .0][int(v * 2 + .01)], .435 + [-.01, .058, .075][int(v * 2 + .01)]), 8, 2, (False, True))
    P_(e, lambda P, N: mx(fill(P, '#fff3d6'), '#f0a24a', 1 - ss(.44, .475, P[:, 2])), flat=False, clones=[R_('X', 360 / 7 * k) for k in range(1, 7)], mirror=True, texel=.8, ao=.5, lit=.2, hisub=1)
    # quick-release lever: the one bit of space tech
    lv, Q = tube('lever', [(x0 + .02, -.20, -.10), (x0 - .06, -.36, -.12), (x0 - .10, -.50, -.05), (x0 - .10, -.60, .10), (x0 - .12, -.62, .26)], [.06, .06, .055, .062, .07], 5, 1)
    P_(lv, lambda P, N: mx(enamel(TEAL, 2, '#0b7f8c')(P, N), '#8ff5e4', ss(.12, .16, P[:, 2]) * .55), flat=False, mirror=True, ao=.7, lit=.5, texel=.9)

# ================================================================= 1. HAY BALES
def bar_hay():
    grip_and_collar(); CX, HX = 2.36, .56; tw = (2.13, 2.60); n = 5.2; RY, RZ = .80, .92
    se = lambda a, ky, kz: (math.copysign(abs(math.cos(a)) ** (2 / n), math.cos(a)) * ky, math.copysign(abs(math.sin(a)) ** (2 / n), math.sin(a)) * kz - .03)
    VS = [-1, -.93, -.66, -.41, -.16, .18, .43, .68, .93, 1]
    def f(a, v):
        q = VS[int(v * 9 + .01)]; x = CX + HX * q; k = .90 if abs(q) == 1 else 1; pin = sum(math.exp(-((x - t) / .07) ** 2) for t in tw); m = k * (1 - .10 * pin + .030 * math.sin(a * 5 + x * 9) * (1 - pin) + .022 * math.sin(a * 3 - x * 13)); y, z = se(a, RY, RZ); return (x + .03 * math.sin(a * 2) * (abs(q) == 1), y * m, z * m)
    o = blob('bale', f, 24, 9, (False, False)); H = straw(3)
    def paint(P, N):
        x, y, z = P.T; c = H(P, N); side = np.abs(N[:, 0]) < .75; w = (x + .025 * np.sin(y * 7 + z * 5)) / .118; c = mx(c, '#a35c1c', side * (1 - ss(.0, .09, np.abs(w % 1 - .5))) * .5 * (noise(P * 2.5, 4) > .4)); c = mx(c, '#a35c1c', side * sum(np.exp(-((x - t) / .055) ** 2) for t in tw) * .7); c = mx(c, '#fff0b0', ss(.3, .9, N[:, 2]) * .25); return mx(c, '#c5662a', (1 - ss(-.95, -.1, z)) * .35)
    P_(o, paint, flat=False, mirror=True, texel=1.15, hisub=1, lit=.8)
    for k, t in enumerate(tw):
        tb, Q = tube('twine%d' % k, [(t + .014 * math.sin(i * 2.1), *se(2 * math.pi * (i + .5) / 20, RY * .945, RZ * .945)) for i in range(20)], .042, 4, 1, closed=True); P_(tb, rope(Q, CORAL, '#a81f2c', pitch=7), flat=False, mirror=True, texel=.8, ao=.5, hisub=0)
    # a granny knot with two loops and two loose ends
    kx, ky = tw[0], -RY; kn = [ball('k0', (kx, ky - .03, .36), (.095, .07, .085), 2.3, 7, 4)]
    for pts in ([(kx, ky - .03, .36), (kx - .15, ky - .13, .55), (kx - .28, ky - .10, .39), (kx - .02, ky - .04, .35)], [(kx, ky - .03, .36), (kx + .15, ky - .14, .53), (kx + .29, ky - .10, .35), (kx + .02, ky - .04, .35)], [(kx, ky - .04, .35), (kx - .10, ky - .09, .16), (kx - .17, ky - .05, -.02)], [(kx, ky - .04, .35), (kx + .11, ky - .10, .14), (kx + .09, ky - .05, -.10)]): kn.append(tube('k', pts, .042, 5, 2)[0])
    P_(join('knot', kn), lambda P, N: mx(fill(P, CORAL), '#a81f2c', ss(.3, .5, np.abs((P @ V([9, 3, 9.])) % 1 - .5)) * .5), flat=False, mirror=True, texel=.7, ao=.7, hisub=0)
    r = np.random.default_rng(21); it = []
    for i in range(9): # stray straw comes in tufts, not spikes
        a = [.15, .75, 1.25, 1.95, 2.6, 3.6, 4.1, 4.75, 5.5][i]; out = i % 3 != 1; x = CX + (HX * .93 if out else -HX * .75); y, z = se(a, RY * .95, RZ * .95); p = V([x, y, z]); d0 = unit(V([.9 if out else -.1, y * .9, z * .9]))
        for j in range(3): d = unit(d0 + r.uniform(-.55, .55, 3)); L = r.uniform(.20, .38); it.append((p - d * .06 + r.uniform(-.05, .05, 3), p + d * L + V([0, 0, -.10 * L]), r.uniform(.034, .046), V([0, 0, .10]) + r.uniform(-.08, .08, 3)))
    P_(blades('stray', it), lambda P, N: mx(fill(P, HAYL), HAYD, ss(.45, .6, noise(P * 4, 3)) * .7), flat=False, mirror=True, texel=.55, ao=.4, lit=.4, hisub=0, nocull=True)
    # somebody has been sitting on this one: a warm egg in a dent, and the feather she left on the other
    P_(egg('laid', (2.36, -.10, 1.05), .30, 12, 8, Euler((.35, .5, .3))), eggshell('#ffe3c0', '#cf8a58', 3), flat=False, texel=1.1)
    it = [(V([2.36 + math.cos(a) * .20, -.10 + math.sin(a) * .20, .84]), V([2.36 + math.cos(a) * r.uniform(.36, .46), -.10 + math.sin(a) * r.uniform(.34, .44), 1.0 + r.uniform(-.06, .10)]), .055, (0, 0, .05)) for a in np.linspace(0, 6.0, 12)]
    P_(blades('dent', it), lambda P, N: mx(fill(P, HAY), HAYD, ss(.45, .6, noise(P * 5, 3)) * .8), flat=False, texel=.6, ao=.6, hisub=0, nocull=True)
    P_(feather('fe', (-2.50, -.15, .80), (-3.0, -.35, 1.62), .34), featherp, flat=False, texel=.9, ao=.5, nocull=True)
def feather(name, a, b, w):
    F = Frame(a, b, (0, 1, 0)); L = F.L
    def f(an, v): t = v * L; q = (1 - v) ** .6 * min(1, (v - .1) / .25) ** .7 * w * (1 - .16 * (int(v * 9 + .01) % 2)) if v > .12 else .03; c, s = math.cos(an), math.sin(an); return F.a + F.t * t + F.x * (c * q + .10 * L * math.sin(v * 2.4)) + F.y * (s * max(.03, q * .12) + .05 * c * c * q)
    o = blob(name, f, 8, 9); o['f'] = 1; feather.F = F; feather.w = w; return o
def featherp(P, N):
    t, x, y = feather.F.loc(P); L = feather.F.L; x = x - .10 * L * np.sin(t / L * 2.4); c = mx(fill(P, '#ff6a3c'), '#ffb648', 1 - ss(.10, .55, t / L)); c = mx(c, '#d42a34', ss(.62, .85, t / L)); c = mx(c, '#a81f34', (np.abs(((t - np.abs(x) * 1.1) * 8.5) % 1 - .5) < .10) * .6); return mx(c, '#fff0d2', 1 - ss(.022, .034, np.abs(x) + .02 * t / L))
def eggshell(col=CREAM, frek='#d9a06c', seed=0, f=5.5, big=.23):
    def g_(P, N): c = soft(P, fill(P, col), seed, 1.5, .05); c = mx(c, '#ffffff', ss(.2, .9, N[:, 2]) * .4); d, i = cells(P * f, seed); return mx(c, frek, (1 - ss(big * .6, big * .75, d / (i * .9 + .35))) * (i > .35) * .75)
    return g_

# ================================================================= 2. MILK CHURNS
def bar_churn():
    grip_and_collar(accent='#ff8fa8'); M = T_() @ RX; B = 1.86
    prof = [(.50, B), (.88, B), (.95, B + .04), (.95, B + .12), (.895, B + .15), (.905, B + .45), (.895, B + .66), (.80, B + .78), (.60, B + .90), (.49, B + .97), (.47, B + 1.10)]
    dent = [(V([2.30, -.70, -.52]), .26, .065), (V([2.4, .65, -.6]), .30, .07)]
    o = lathe('churn', prof, 22, M); D = lambda P, N: -sum(d * np.exp(-(np.linalg.norm(P - q, axis=1) / r) ** 2) for q, r, d in dent)
    sp = [(V([2.12, -.62, .66]), .30), (V([2.50, -.86, .10]), .17), (V([2.18, -.62, -.66]), .26), (V([2.40, .50, .72]), .34), (V([2.15, .90, -.10]), .28), (V([2.45, .10, -.90]), .32), (V([2.42, -.15, .90]), .17), (V([2.45, .74, -.52]), .16)]
    def cow(P, N):
        x, y, z = P.T; r = np.hypot(y, z); c = enamel('#fff6e6', 4, '#d7a9b8', under=.45)(P, N); n = fbm(P * 2.6, 6, 2) - .5; d = np.min([np.linalg.norm(P - q, axis=1) / s for q, s in sp], 0) + n * .9; k = 1 - ss(.97, 1.03, d); c = mx(c, '#3a2c63', k); c = mx(c, '#5b4a92', k * ss(.1, .9, N[:, 2]) * .55)
        s_ = metal('#aab8e8', '#6c79bb', 5)(P, N); m = np.maximum((x < B + .135) * 1., (r < .52) * 1.); m = np.maximum((r > .885) * (x < B + .135) * 1., (x > B + .70) * 1.); c = mx(c, s_, m); return mx(c, '#7a72ad', np.exp(-((x - B - .145) / .018) ** 2) * .6)
    P_(o, cow, flat=False, fold=D, mirror=True, texel=1.05, lit=.8)
    P_(lathe('hoop', [(.88, B + .615), (.945, B + .625), (.945, B + .70), (.86, B + .72)], 22, M), metal('#a9b8e0', '#6876b4', 9), mirror=True, ao=.9, texel=.8)
    # lid: mushroom cap with a grab loop, sitting crooked because the milk is winning
    L = T_(B + 1.08) @ R_('Y', 7) @ RX
    P_(lathe('lid', [(.42, -.03), (.66, .0), (.69, .07), (.62, .17), (.36, .25), (.0, .27)], 18, L), lambda P, N: mx(metal('#b4c2e8', '#6876b4', 14)(P, N), CORAL, (np.hypot(P[:, 1], P[:, 2]) < .42) * (P[:, 0] > B + 1.10) * 1.), mirror=True, flat=False, texel=.95, hisub=1)
    P_(tube('loop', [(B + 1.27, -.24, .0), (B + 1.40, -.25, .0), (B + 1.48, -.13, .0), (B + 1.48, .13, .0), (B + 1.40, .25, .0), (B + 1.27, .24, .0)], .066, 6, 1)[0], metal(STEEL, STEEL2, 3), flat=False, mirror=True, texel=.7, ao=.8)
    # froth pushing out under the lid and running down the shoulder
    rs = np.random.default_rng(5); dl = rs.uniform(.05, .75, 11); dl[[1, 4, 8]] = (1.35, 1.6, 1.2)
    pf = Path([(p[1], p[0], 0) for p in prof[4:]][::-1], 6); Sx = pf.s
    def onb(s): return np.interp(s, Sx, pf.P[:, 0]), np.interp(s, Sx, pf.P[:, 1])
    def drip(a, v):
        u = a / (2 * math.pi) * 11; i = int(u) % 11; w = 1 - abs((u % 1) * 2 - 1) ** 2.2; ln = .24 + .34 * dl[i] * w; s = v * ln; x, r = onb(s); th = [.05, .13, .13, .0][int(v * 3 + .01)] * (.65 + .45 * w); return (x, math.cos(a) * (r + th), math.sin(a) * (r + th))
    P_(blob('milk', drip, 44, 3, (False, False)), lambda P, N: mx(fill(P, '#fffdf6'), '#d5e2ff', (1 - ss(-.9, .0, N[:, 2])) * .4), flat=False, mirror=True, texel=.6, ao=.30, lit=.25, nocull=True)
    P_(join('drops', [ball('d%d' % i, p, r, 2, 7, 5) for i, (p, r) in enumerate([((B + .86, .15, -.86), (.075, .075, .115))])]), lambda P, N: fill(P, '#ffffff'), flat=False, mirror=True, texel=.5, ao=.4, nocull=True)
    # ear handles, riveted
    h, _ = tube('ear', [(B + .22, 0, .87), (B + .20, 0, 1.10), (B + .29, 0, 1.23), (B + .47, 0, 1.23), (B + .56, 0, 1.10), (B + .54, 0, .87)], .075, 6, 1)
    pl = [ball('b%d' % i, (x, 0, .905), (.115, .13, .045), 2.6, 7, 3) for i, x in enumerate((B + .24, B + .54))]
    P_(join('ears', [h] + pl), metal('#a9b8e0', '#6876b4', 21), flat=False, mirror=True, clones=[R_('X', 180)], texel=.8, ao=.8, lit=.4)
    # enamel plate, front and back, never mirrored
    T1, T2 = Text('FULL'), Text('FAT'); r0 = .992
    def pl_(u, v): a = (v - .5) * .96; x = (u - .5) * .74; k = 1 - .10 * abs(u * 2 - 1) ** 4; return (B + .385 + x, -math.cos(a * k) * r0, -math.sin(a * k) * r0 * 1.0)
    def lab(P, N):
        x = P[:, 0] - B - .395; s = np.arcsin(np.clip(P[:, 2] / r0, -1, 1)) * r0; c = fill(P, '#ff8fa8'); c = mx(c, '#ffb3c2', ss(-.1, .3, s) * .7); e = np.maximum(np.abs(x) / .37, np.abs(s) / .45); c = mx(c, CREAM, (np.abs(e - .90) < .035) * 1.); c = letter(c, T1, x, s - .145, .185, INK); return letter(c, T2, x, s + .145, .185, INK)
    s_ = sheet('plate', pl_, 2, 5, .035, .3); P_(s_, lab, clones=[T_(-2 * (B + .385)), R_('Z', 180), R_('Z', 180) @ T_(-2 * (B + .385))], texel=2.5, ao=.4, lit=.4, nocull=True)

# ================================================================= 3. PRIZE PUMPKINS
def bar_pumpkin():
    grip_and_collar(accent='#4fae3a'); CX, RB = 2.46, 1.14; NR = 9; rs = np.random.default_rng(2); fat = rs.uniform(.93, 1.09, NR)
    def f(a, v):
        u = a / (2 * math.pi) * NR; i = int(u) % NR; k = abs(math.sin((u % 1) * math.pi)) ** .55; q = math.pi * v; r = math.sin(q) ** .72 * RB; x = -math.cos(q); d = .64 * x * (1 - .34 * math.exp(-(r / .33) ** 2)) + .03 * math.sin(a * 2); rib = (.80 + .20 * k) * (1 + (fat[i] - 1) * k); y, z = math.cos(a) * r * rib, math.sin(a) * r * rib; sag = 1 + .07 * (1 if z < 0 else -.4) * min(1, abs(z)); return (CX + d * (1 + .05 * k), y * sag, z * (.95 if z < 0 else .97) - .02)
    o = blob('pumpkin', f, NR * 4, 10)
    def paint(P, N):
        x, y, z = P.T; r = np.hypot(y, z); a = np.arctan2(z, y) % (2 * np.pi); u = a / (2 * np.pi) * NR; k = np.abs(np.sin((u % 1) * np.pi)); c = soft(P, fill(P, '#ff8a1c'), 2, 1.3, .06); c = mx(c, '#ffb32e', ss(.55, .95, k) * .8); c = mx(c, '#d64a14', (1 - ss(.0, .52, k)) * .85); c = mx(c, '#a83018', (1 - ss(.0, .20, k)) * .7)
        t = fbm(np.stack([r * 1.4, u * 3.3, x * 1.2], 1), 5, 2); c = mx(c, '#ffd35a', ss(.60, .68, t) * .55); c = mx(c, '#e8601a', ss(.60, .70, fbm(np.stack([r * 2, u * 5, x], 1), 9, 2)) * .5); d, i = cells(P * 4.2, 6); c = mx(c, '#ffe39a', (1 - ss(.08, .13, d / (i + .4))) * (i > .55) * .8)
        return mx(c, '#7fae3a', np.exp(-(r / .30) ** 2) * (x > CX) * .85)
    P_(o, paint, flat=False, mirror=True, texel=1.0, hisub=1, lit=.85)
    st, Q = tube('stem', [(CX + .30, 0, 0), (CX + .55, .0, .03), (CX + .76, -.03, .10), (CX + .90, -.10, .27), (CX + .84, -.18, .46)], [.31, .20, .16, .155, .20], 8, 2)
    def stem(P, N): s, d = Q.at(P); a = np.arctan2(d[:, 1], d[:, 2]); c = mx(fill(P, '#5da03a'), '#2f6b33', ss(.1, .7, np.sin(a * 4 + s * 3)) * .75); c = mx(c, '#b9c95a', ss(.35, .9, -np.sin(a * 4 + s * 3)) * .5); return mx(c, '#ead9a0', ss(1.02, 1.05, s / Q.s[-1] + .0) + (s > Q.s[-1] - .012) * 1.)
    P_(st, stem, flat=False, mirror=True, texel=.85, fold=lambda P, N: .018 * np.sin(np.arctan2(Q.at(P)[1][:, 1], Q.at(P)[1][:, 2]) * 4))
    # leaf and a corkscrew tendril
    def leaf(u, v): w = math.sin(math.pi * min(1, v * .90 + .08)) ** .6 * (.40 + .09 * math.cos(v * 15.5)); return (CX + .52 + .40 * v - .30 * v * v, .10 + (u - .5) * 2 * w + .10 * v, .16 + .92 * v + .10 * abs(u - .5) * 2 - .20 * v * v)
    P_(sheet('leaf', leaf, 4, 6, .035, .45), lambda P, N: mx(mx(soft(P, fill(P, '#63b53c'), 4, 2, .1), '#a6dc5a', (np.abs(P[:, 1] - .10 - .10 * np.clip((P[:, 2] - .16) / .8, 0, 1)) < .026) * .9), '#3a8238', ss(.55, .66, fbm(P * 5, 8, 2)) * .6), flat=False, mirror=True, texel=.8, ao=.7, nocull=True, hisub=1)
    sp_ = [(CX + .45 + .045 * i, .12 + .10 * math.cos(i * 1.5) + .035 * i, .20 + .10 * math.sin(i * 1.5) + .045 * i) for i in range(10)]
    P_(tube('tendril', sp_, [.035, .034, .03, .028, .024, .018], 5, 2)[0], '#7cc24a', flat=False, mirror=True, texel=.5, ao=.5, nocull=True, hisub=0)
    # rosettes: 1ST on one, 2ND on the other (it is not taking it well)
    for sx, tx, col, dk in ((1, '1ST', '#2f5fe0', '#1c3a9e'), (-1, '2ND', '#e8364a', '#9e1c38')): rosette(sx * CX, -1.13, .10, tx, col, dk)
def rosette(cx, y0, cz, tx, col, dk):
    A = T_(cx, y0, cz) @ R_('X', 6); TX = Text(tx); n = 9
    def ruff(a, v): u = a / (2 * math.pi) * n; w = math.cos(u * 2 * math.pi); r = [.0, .40, .43, .36, .0][int(v * 4 + .01)] * (1 + .07 * w); y = [.10, .05, -.02, -.06, -.07][int(v * 4 + .01)] + (.03 * w if 0 < v < 1 else 0); return (math.cos(a) * r, y, math.sin(a) * r)
    o = blob('ruff', ruff, n * 2, 4); xf(o.data, A); inv = np.array(A.inverted()); L = lambda P: (np.c_[P, np.ones(len(P))] @ inv.T)[:, :3]
    def rp(P, N): Q = L(P); a = np.arctan2(Q[:, 2], Q[:, 0]); r = np.hypot(Q[:, 0], Q[:, 2]); return mx(mx(mx(fill(P, col), dk, (np.cos(a * n) < -.1) * .7), CREAM, (np.abs(r - .385) < .016) * 1.), dk, (r < .30) * .6)
    tails = []
    for s, x1, z1 in ((-1, -.17, -.82), (1, .19, -.76)):
        t = board('tail', [(-.10, .0), (.10, .0), (.13, -.62), (.0, -.50), (-.13, -.62)], .02, .055, .012); t.data.transform(Matrix.Translation((s * .06, .05, -.24)) @ R_('Y', -s * 13) @ R_('X', -9)); xf(t.data, A); tails.append(t)
    cl = [R_('Z', 180)]
    P_(o, rp, flat=False, clones=cl, texel=1., ao=.8, hisub=0, nocull=True)
    P_(join('tails', tails), lambda P, N: mx(fill(P, col), CREAM, (np.abs((L(P)[:, 0] - np.sign(L(P)[:, 0]) * (.06 - .23 * (L(P)[:, 2] + .24)))) < .028) * 1.), clones=cl, texel=.9, ao=.8, nocull=True)
    d = lathe('disc', [(.0, .13), (.24, .13), (.285, .10), (.29, .05)], 14, R_('X', 90)); xf(d.data, A)
    def dp(P, N): Q = L(P); r = np.hypot(Q[:, 0], Q[:, 2]); c = mx(fill(P, '#ffc93c'), '#fff0b8', ss(-.1, .25, Q[:, 2]) * .6); c = mx(c, '#d98512', (np.abs(r - .235) < .014) * 1.); return letter(c, TX, Q[:, 0], Q[:, 2], .175, INK)
    P_(d, dp, clones=cl, texel=2., ao=.6, nocull=True)

# ================================================================= 4. TRACTOR TYRES
def bar_tyre():
    grip_and_collar(accent=CORAL)
    def tyre(tag, x0, W, R, H, n, lug, text, tex):
        M = T_(x0) @ RX; c0 = W / 2; ns = 24 if R > 1.2 else 20
        pr = [(H, .10), (H + .05, .0), (R * .80, -.02), (R * .93, .06), (R * .97, .16), (R * .97, W - .16), (R * .93, W - .06), (R * .80, W + .02), (H + .05, W), (H, W - .10)]
        T = Text(text); rt = (H + .10 + R * .84) / 2; hh = (R * .84 - H - .10) * .52
        def rub(P, N):
            x, y, z = P.T; r = np.hypot(y, z); a = np.arctan2(z, y); c = soft(P, fill(P, '#57507a'), 3, 1.2, .10, '#6b6490'); c = mx(c, '#332b52', (np.abs(N[:, 0]) < .5) * .7); sd = np.abs(N[:, 0]) > .5
            c = mx(c, '#7b739c', sd * (np.abs(r - R * .855) < .020) * 1.); c = mx(c, '#7b739c', sd * (np.abs(r - H - .075) < .018) * .9)
            fc = 1 if tag == 'B' else -1
            for s0 in (0, 1): # brand name, painted by hand: big tyre on the inner wall, small tyre on the outer wall
                b = (a - math.pi / 2 - s0 * math.pi + math.pi) % (2 * math.pi) - math.pi; c = letter(c, T, -b * rt * fc, r - rt, hh, '#ffe9c4', None, None, sd * (N[:, 0] * fc > 0) * (np.abs(b) < 1.45))
            if tag == 'A': c = mx(c, '#ffeacb', sd * (N[:, 0] > 0) * (1 - ss(.040, .052, np.abs(r - 1.125))))
            n_ = fbm(P * 2.4, 8, 3); return mx(c, '#a87a4e', ss(.0, .06, n_ - .40 - .28 * (1 - ss(-R, -R * .35, z)) * 0 - .30 * ss(-R, -R * .35, z)) * .85)
        def rub2(P, N): Q = P.copy(); return rub(Q, N)
        P_(lathe('tyre' + tag, pr, ns, M), rub2, flat=False, clones=[R_('Z', 180)], texel=tex, hisub=1, lit=.55)
        lg = []
        for s in (0, 1): # chevron lugs, one from each shoulder, half a step apart
            xa, xb = (x0 + .02, x0 + W * .56) if s == 0 else (x0 + W - .02, x0 + W * .44); a0 = math.pi / n * s; pts = []
            for q in (0, .28, 1.): a = a0 + (lug * q); r = R * (.93 if q == 0 else .985); pts.append(V([xa + (xb - xa) * q, math.sin(a) * r, math.cos(a) * r]))
            vs = []; hw = math.pi / n * .50 * R; 
            for p, k, h in zip(pts, (1.05, 1., .72), (.10, .085, .075)): rad = unit(V([0, p[1], p[2]])); tn = np.cross(rad, V([1, 0, 0])); vs += [p - tn * hw * k - rad * .06, p + tn * hw * k - rad * .06, p + tn * hw * k * .72 + rad * h, p - tn * hw * k * .72 + rad * h]
            f = []; u = []
            for i in (0, 1):
                for j in range(1, 4): k = (j + 1) % 4; f.append([i * 4 + j, i * 4 + k, i * 4 + 4 + k, i * 4 + 4 + j]); u.append([(j * .2, i * .4), (j * .2 + .2, i * .4), (j * .2 + .2, i * .4 + .4), (j * .2, i * .4 + .4)])
            for e in (0, 8): f.append([e, e + 1, e + 2, e + 3]); u.append([(1 + e * .1, 0), (1.2 + e * .1, 0), (1.2 + e * .1, .15), (1 + e * .1, .15)])
            lg.append(build_mesh('lug', vs, f, u))
        o = join('lugs' + tag, lg); bevel_n(o)
        P_(o, lambda P, N: mx(mx(fill(P, '#5b5382'), '#a097c4', ss(R * 1.0, R * 1.05, np.hypot(P[:, 1], P[:, 2])) * .75), '#332b52', 1 - ss(R * .94, R * 1.0, np.hypot(P[:, 1], P[:, 2]))), clones=[R_('X', 360 / n * k) for k in range(1, n)], mirror=True, texel=1., ao=.7, lit=.15, nocull=True)
    tyre('A', 1.90, .84, 1.40, .66, 10, .31, 'BIG CLUCK', 1.05); tyre('B', 2.68, .50, 1.02, .52, 9, .27, 'HEN-R', 1.0)
    # red rims with a dished centre, eight bolts and a yolk hub cap
    rim = lambda P, N: mx(enamel('#ea3b34', 6, '#8a1c34', chip=.35, under=.5)(P, N), CREAM, (np.abs(np.hypot(P[:, 1], P[:, 2]) - .475) < .022) * (N[:, 0] > .6) * 1.)
    P_(lathe('rimB', [(.56, 2.98), (.56, 3.12), (.51, 3.17), (.455, 3.13), (.42, 3.02), (.18, 3.0), (.10, 2.9)], 20, RX), rim, mirror=True, texel=.9, lit=.5)
    P_(lathe('rimA', [(.40, 1.88), (.70, 1.87), (.72, 1.95), (.40, 2.05)], 20, RX), rim, mirror=True, texel=.5, lit=.5)
    P_(lathe('rimA2', [(.40, 2.6), (.70, 2.60), (.69, 2.76), (.62, 2.78), (.40, 2.72)], 20, RX), rim, mirror=True, texel=.5, lit=.5)
    P_(lathe('cap', [(.215, 2.96), (.21, 3.12), (.16, 3.21), (0, 3.25)], 12, RX), lambda P, N: mx(enamel(YOLK, 3, '#d9790f')(P, N), '#fff3c4', ss(.05, .0, np.hypot(P[:, 1], P[:, 2] - .06)) * .6), flat=False, mirror=True, texel=.9, lit=.5)
    b = lathe('nut', [(.066, 3.0), (.062, 3.10), (0, 3.12)], 5, T_(0, -.02, .325) @ T_(-.02) @ RX); P_(b, metal(STEEL, STEEL2, 2), clones=[R_('X', 72 * k) for k in range(1, 5)], mirror=True, texel=.8, lit=.2, ao=.8, nocull=True)
    r = np.random.default_rng(4); it = [(V([2.25 + r.uniform(-.1, .1), -.35 + r.uniform(-.1, .1), 1.36]), V([2.25 + r.uniform(-.32, .32), -.42 + r.uniform(-.25, .1), 1.36 + r.uniform(.22, .42)]), .035, r.uniform(-.05, .05, 3)) for _ in range(8)]
    P_(blades('sod', it), lambda P, N: mx(fill(P, GRASS), '#b4e65c', ss(1.52, 1.72, P[:, 2])), flat=False, texel=.6, ao=.6, hisub=0, nocull=True); P_(ball('mud', (2.24, -.34, 1.40), (.24, .17, .085), 2.2, 10, 5), lambda P, N: mx(fill(P, '#9c6a3e'), '#6e4630', ss(.5, .62, noise(P * 8)) * .7), flat=False, texel=.7, hisub=0)
    # a lucky daisy stuck in the tread, a sticking plaster on the other side
    P_(patch_((-2.30, -1.025, 1.025), (0, -1, 1), .24, .56), plaster, texel=1.1, ao=.4, nocull=True)
def bevel_n(o): return o
def patch_(c, n, w, l, th=.03):
    n = unit(n); u = unit(np.cross(n, (1, 0, .3))); v = np.cross(n, u); patch_.f = (V(c, float), u, v, n)
    return board('patch', rounded(l, w, w * .42, 3), -th, .02, .012, Matrix([[*(u[i], -n[i], v[i]), c[i]] for i in range(3)] + [[0, 0, 0, 1]]))
def plaster(P, N): c0, u, v, n = patch_.f; x, z = (P - c0) @ u, (P - c0) @ v; c = fill(P, '#ffc79a'); c = mx(c, '#fff0dc', (np.abs(x) < .10) * 1.); d, i = cells(np.stack([x, z, z * 0], 1) * 17, 2); return mx(c, '#e08a62', (np.hypot((x * 14) % 1 - .5, (z * 14) % 1 - .5) < .22) * (np.abs(x) > .12) * .8)

# ================================================================= 5. CRATER EGG
def bar_crater():
    grip_and_collar(accent=TEAL); CX, A_, RB = 2.62, .92, 1.18
    def prof(t): # t = -1 inner (fat end) .. 1 outer (narrow end): radius of the egg
        return RB * math.sqrt(max(0, 1 - t * t)) * (1 - .13 * t)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6, radius=1); m = bpy.context.object; me = m.data; rs = np.random.default_rng(8); cr = []
    for x, a, r in [(.10, -1.7, .30), (-.02, -.55, .24), (.18, .45, .34), (-.05, 1.45, .26), (.12, 2.35, .30), (-.08, 3.3, .24), (.20, 4.0, .20), (-.25, .1, .17), (.27, 2.95, .13), (-.28, -1.12, .10), (.28, -.95, .14), (-.22, 2.0, .14)]: cr.append((unit([x, math.cos(a), math.sin(a)]), r))
    def moon(P0):
        n = P0 / np.linalg.norm(P0, axis=1)[:, None]; h = .05 * (fbm(n * 3.2, 3, 3) - .5) * 2; e = np.zeros(len(n)); w = np.zeros(len(n))
        for q, r in cr: d = np.arccos(np.clip(n @ q, -1, 1)) / r; bowl = np.where(d < 1, -.42 * r * (1 - d ** 2.2), 0); lip = .11 * r * np.exp(-((d - 1.08) / .15) ** 2); h = h + bowl + lip; e = np.maximum(e, 1 - ss(.55, 1.0, d)); w = np.maximum(w, np.exp(-((d - 1.07) / .09) ** 2))
        return n, h, e, w
    P0 = V([v.co for v in me.vertices]); n, h, _, _ = moon(P0); t = n[:, 0]; Q = np.stack([CX + t * .80, n[:, 1] * 1.055, n[:, 2] * 1.055], 1) + n * h[:, None]
    me.vertices.foreach_set('co', Q.astype(np.float32).ravel()); me.update(); smooth(m); hi = link(me.copy(), 'moon_hi'); md = m.modifiers.new('d', 'DECIMATE'); md.ratio = 760 / tris(m); apply_mods(m); smooth(m)
    def rock(P, N):
        D = (P - V([CX, 0, 0])) / V([.80, 1.055, 1.055]); n, h, e, w = moon(D); c = soft(P, fill(P, '#b3a5ec'), 5, 1.4, .10, '#9a88dc'); c = mx(c, '#7d6cc8', ss(.55, .68, fbm(P * 4, 9, 3)) * .55); c = mx(c, '#5d4bab', e * .85); c = mx(c, '#f3efff', w * .75); return mx(c, '#5a4aa0', (1 - ss(-1.1, -.1, P[:, 2])) * .28)
    P_(m, rock, flat=False, hi=hi, uv='smart', mirror=True, texel=.95, lit=.8)
    T_N = 8; r1, r2 = np.random.default_rng(6), np.random.default_rng(15); inn = r1.uniform(.5, 1.2, 2 * T_N); outt = r2.uniform(.5, 1.25, 2 * T_N)
    def edge(a, arr, base, amp): u = a / (2 * math.pi) * 2 * T_N; i = int(round(u)) % (2 * T_N); return base + amp * arr[i] * (1 if i % 2 else -1) if abs(u - round(u)) < 1e-3 else base + amp * .5 * (arr[int(u) % (2 * T_N)] * (1 if int(u) % 2 else -1) + arr[(int(u) + 1) % (2 * T_N)] * (1 if (int(u) + 1) % 2 else -1))
    def shell(sgn, arr, base, amp):
        def f(a, v): # outside skin from the pole to the zigzag, over the lip, a little way back inside
            e = edge(a, arr, base, amp); end = -.985 * sgn if sgn > 0 else .995
            VC = 5 / 6 - 1e-6; k = min(1., v / VC); th0 = math.acos(max(-1, min(1, end))); th1 = math.acos(max(-1, min(1, e))); th = th0 + (th1 - th0) * k; t = math.cos(th); r = prof(t); off = .10
            if v > VC + .01: q = 1.; r, off = r - (.0 if q == 0 else .02), .10 - .115 * q; t -= -.05 * sgn * 0
            return (CX + t * (A_ + off * .9), math.cos(a) * (r + off), math.sin(a) * (r + off))
        return f
    def zz(arr, base, amp, a): return np.array([edge(x, arr, base, amp) for x in np.linspace(0, 2 * math.pi, 721)])[np.clip((a / (2 * np.pi) * 720).astype(int), 0, 720)]
    def paint(arr, base, amp, sgn, seed):
        es = eggshell('#ffe9c6', '#d58f5e', seed, 3.4, .22)
        def f(P, N):
            c = es(P, N); a = np.arctan2(P[:, 2], P[:, 1]) % (2 * np.pi); t = (P[:, 0] - CX) / (A_ + .09); d = (zz(arr, base, amp, a) - t) * sgn; r = np.hypot(P[:, 1], P[:, 2]); c = mx(c, '#ffffff', (1 - ss(.03, .06, np.abs(d))) * .8); u = a / (2 * np.pi) * T_N * 2
            # hairline cracks run on from the notches
            q = (u + (1 if sgn > 0 else 0) + 1) / 2; ii = np.floor(q); hh = noise(np.stack([ii + .5, ii * 0, ii * 0], 1) * 1.7, 3); w = np.abs(q + .10 * (np.abs(((d * 3.4 + hh * 3) % 1) - .5) * 4 - 1) * ss(0, .06, d) - ii - .5); end = .16 + .42 * hh; c = mx(c, '#93556c', (w < .026 * (1 - np.clip(d / end, 0, 1)) + .002) * (d < end) * (d > .0) * 1.); return mx(c, '#e2a87c', (1 - ss(-1.2, .0, P[:, 2])) * .35)
        return f
    P_(blob('shellin', shell(1, inn, -.30, .15), 32, 6, (False, False)), paint(inn, -.30, .15, 1, 3), flat=False, mirror=True, texel=1., hisub=0, lit=.8)
    P_(blob('shellout', shell(-1, outt, .42, -.15), 32, 6, (True, False)), paint(outt, .42, -.15, -1, 7), flat=False, mirror=True, texel=1., hisub=0, lit=.8)
    # crystals grow where the moon got in
    cy = []
    for x, a, L, r in ((-.12, 1.9, .52, .15), (.05, 2.1, .38, .12), (.10, 1.72, .32, .10), (.05, -2.25, .44, .13), (.16, -2.05, .32, .10)):
        d = unit([x * 1.2, math.cos(a), math.sin(a)]); b = V([CX + x, math.cos(a) * .98, math.sin(a) * .98]); q = Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4(); o = lathe('cr', [(r * .8, 0), (r, L * .62), (0, L)], 5, Matrix.Translation(b) @ q); cy.append(o)
    P_(join('crystals', cy), lambda P, N: mx(mx(fill(P, TEAL), '#aefff0', ss(1.12, 1.40, np.hypot(P[:, 1], P[:, 2]))), '#0c8f9a', (N[:, 1] > .2) * .55), mirror=True, texel=.8, ao=.5, nocull=True)
    # a very small flag. A hen was here first
    q0 = V([CX + .10, -.35, 1.02]); q1 = q0 + V([.10, -.10, .92]); pl, Fp = beam('pole', q0, q1, .055, .055, (0, 1, 0), .015); P_(pl, metal('#e8e2f7', STEEL2, 2), texel=.6, nocull=True)
    def fl(u, v): p = q0 + (q1 - q0) * (.97 - .40 * v); return p + V([.56 * u, .05 * math.sin(u * 5), -.03 * u + .03 * math.sin(u * 5 + 1)])
    def fp(P, N):
        x = P[:, 0] - q1[0] + .02 - .3; z = P[:, 2] - (q0[2] + .92 * .77) + .02; c = mx(fill(P, CORAL), '#c4242e', ss(.3, .9, np.sin(x * 9 + 1)) * .5); foot = np.zeros(len(P))
        for a in (-.55, 0, .55, math.pi): t = x * math.sin(a) + z * math.cos(a); s = np.abs(x * math.cos(a) - z * math.sin(a)); foot = np.maximum(foot, (t > -.01) * (t < (.125 if a < 3 else .06)) * (s < .020))
        return mx(c, CREAM, foot)
    P_(sheet('flag', fl, 6, 2, .025, .5), fp, texel=1.5, flat=False, ao=.4, nocull=True, hisub=1)

if __name__ == '__main__': build('bars1', builders=[bar_hay, bar_churn, bar_pumpkin, bar_tyre, bar_crater], ground=False, eps=.012, gain=.85)
