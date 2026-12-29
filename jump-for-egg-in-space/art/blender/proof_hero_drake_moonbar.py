"""Builds hero + pet + weight, bakes ONE shared atlas, exports GLBs.  python build.py [atlas_size] [samples]"""
import sys, os, json, time, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toy import *
from mathutils import Euler, Quaternion
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out'); SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 48
T0 = time.time(); S = reset(); stats = {'size': SIZE, 'spp': SPP, 'cores': os.cpu_count()}
V = np.array
SKIN, SKIN2, ORANGE, CREAM, NAVY, TEAL, HAIR, HAIR2 = '#ffc496', '#f2906a', '#ff7a1c', '#fff1d6', '#2f3a78', '#17c3b2', '#5b2a35', '#a8523f'
rng = np.random.default_rng(4)

# ================================================================= HERO
hero = len(PARTS)
SH, EL, WR, GR = V((.355, .0, 1.105)), V((.44, .015, .835)), V((.495, -.018, .595)), V((.51, -.034, .490)); DZ = GR[2] - .555
along = lambda a, b, P: ((P - a) @ (b - a)) / ((b - a) @ (b - a))   # 0..1 position along a limb
HI, KN, AN = V((.14, 0, .70)), V((.15, -.01, .42)), V((.155, .015, .14))
g = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
lerp = lambda a, b, t: tuple(V(a) + (V(b) - V(a)) * t)
def two(a, b, z, w): # blend from bone a (above) to b (below) around height z
    def f(P): k = ss(z - w, z + w, P[:, 2]); return {a: k, b: 1 - k}
    return f
def trunk(P):
    c = ss(.86, 1.04, P[:, 2]); h = 1 - ss(.70, .84, P[:, 2]); return {'chest': c, 'hips': h, 'spine': np.clip(1 - c - h, 0, 1)}

# --- torso / shirt
def shirt_fold(P, N):
    x, y, z = P.T; ax = np.abs(x)
    waist = np.sin(z * 95 + 3.2 * np.sin(x * 9 + y * 6) + y * 8) * g(z, .87, .055) * .0065
    arm = np.sin((z - ax * .9) * 80 + 1.5 * np.sin(y * 14)) * g(z, 1.02, .09) * g(ax, .27, .11) * .0055
    return waist + arm
def egg(u, v, r): return np.sqrt((u / (r * (.80 - .16 * np.clip(v / r, -1, 1)))) ** 2 + (v / r) ** 2)
def shirt(P, N):
    c = fill(P, ORANGE); x, y, z = P.T
    c = mixc(c, '#ffa733', ss(1.0, 1.2, z) * .6); c = mixc(c, '#e8450f', (1 - ss(.80, .95, z)) * .55)
    f = (N[:, 1] < -.2)
    side = np.abs(x) - (.215 + .03 * np.sin(z * 6)); c = mixc(c, CREAM, ss(-.004, .004, side) * (1 - ss(.034, .042, side)) * (np.abs(N[:, 0]) < .97))  # piping
    e = egg(x, z - 1.035, .098); c = mixc(c, '#8a2408', f * (1 - ss(1.10, 1.16, e))); c = mixc(c, CREAM, f * (1 - ss(.98, 1.03, e)))
    zz = np.abs(((x * 26) % 1) - .5) * .034; b = z - 1.022 - zz; c = mixc(c, TEAL, f * (e < .98) * ss(-.004, .0, b) * (1 - ss(.026, .030, b)))
    return c
Part(loft('torso', [(0, .005, .74, .235, .165, 2.9), (0, .0, .84, .245, .17, 2.9), (0, -.005, .97, .288, .188, 3), (0, 0, 1.09, .315, .185, 3), (0, .005, 1.18, .25, .15, 2.7), (0, .005, 1.235, .15, .11, 2.3)], seg=26, sub=3, cap=(.3, .5)), trunk, shirt, fold=shirt_fold, texel=1.15)
Part(loft('collar', [(0, 0, 1.205, .172, .135, 2.3), (0, -.002, 1.245, .155, .122, 2.2)], seg=20, sub=1, cap=(.25, .25), capn=2), 'chest', CREAM, ao=.55)
# --- sleeves with a thick hem
def sleeve_fold(P, N): x, y, z = P.T; return np.sin((z + x * .5) * 110 + 2 * np.sin(y * 22)) * g(z, 1.02, .05) * .005
Part(loft('sleeve', [(.285, .005, 1.135, .085, .10, 2.4), (*lerp(SH, EL, .05), .118, .125, 2.4), (*lerp(SH, EL, .42), .122, .124, 2.5), (*lerp(SH, EL, .62), .124, .126, 2.5)], seg=18, sub=3, cap=(.8, .12)), 'upperArm.L', lambda P, N: mixc(fill(P, ORANGE), '#ffa733', ss(1.0, 1.2, P[:, 2]) * .6), fold=sleeve_fold, mirror=True, ao=.3, lit=.45)
Part(loft('hem', [(*lerp(SH, EL, .60), .131, .133, 2.5), (*lerp(SH, EL, .74), .131, .133, 2.5)], seg=18, sub=1, cap=(.16, .16), capn=2), 'upperArm.L', lambda P, N: mixc(fill(P, CREAM), '#ff9b3d', (np.abs(along(SH, EL, P) - .67) < .016) * 1.), mirror=True, ao=.35, lit=.4)
# --- arm: one skin from under the sleeve to the wrist, bulging forearm
def skin(P, N): return mixc(fill(P, SKIN), SKIN2, (1 - ss(.60, .9, P[:, 2])) * .22)
Part(loft('arm', [(*lerp(SH, EL, .45), .088, .092, 2.3), (*lerp(SH, EL, .8), .086, .09, 2.3), (*EL, .083, .087, 2.3), (*lerp(EL, WR, .35), .098, .10, 2.4), (*lerp(EL, WR, .7), .092, .094, 2.4), (*WR, .074, .078, 2.4)], seg=16, sub=2, cap=(0, 0)), two('upperArm.L', 'foreArm.L', .835, .05), skin, mirror=True, ao=.6, lit=.4)
Part(loft('band', [(*lerp(EL, WR, .72), .102, .104, 2.6), (*lerp(EL, WR, 1.02), .096, .098, 2.6)], seg=18, sub=1, cap=(.22, .22), capn=2), 'foreArm.L', lambda P, N: mixc(fill(P, TEAL), '#ffffff', (np.abs(along(EL, WR, P) - .87) < .05) * 1.), fold=lambda P, N: np.sin(P[:, 2] * 420) * .0016, mirror=True, lit=.5)
# --- hand closed round a bar that runs along X
BR = .034; fx = GR[0]
def fing(name, x, w, a0, a1, rad, th):   # tube wrapped round the bar; angle 0 = up, grows to the front
    ks = []
    for i, t in enumerate(np.linspace(a0, a1, 6)): ks.append((x, GR[1] - math.sin(t) * rad, GR[2] + math.cos(t) * rad, th * (1 - .12 * i / 5), w * (1 - .1 * i / 5), 2.6))
    return loft(name, ks, seg=10, sub=1, cap=(.7, .9), capn=2, ref=(1, 0, 0))
palm = loft('palm', [(*lerp(EL, WR, .95), .062, .066, 2.4), (fx - .006, WR[1] + .012, .615 + DZ, .082, .062, 2.8), (fx, GR[1] + .035, .57 + DZ, .092, .05, 3), (fx, GR[1] + .045, .515 + DZ, .082, .036, 3)], seg=16, sub=2, cap=(0, .8), capn=2)
Part(palm, 'hand.L', lambda P, N: mixc(fill(P, '#27305f'), TEAL, ((np.abs(P[:, 2] - .618 - DZ) < .008)) * 1.), mirror=True)
F = [fing('f%d' % i, fx - .066 + i * .044, .0215, -.15 + .05 * abs(i - 1), 4.15, BR + .026, .0245) for i in range(4)]
Part(join('fingers', F), 'hand.L', lambda P, N: mixc(fill(P, SKIN), '#27305f', (np.arctan2(-(P[:, 1] - GR[1]), P[:, 2] - GR[2]) % (2 * np.pi) < 1.15) * 1.), mirror=True, texel=1.1)
Part(loft('thumb', [(fx - .062, GR[1] + .035, .60 + DZ, .028, .03, 2.4), (fx - .088, GR[1] - .005, .612 + DZ, .029, .031, 2.4), (fx - .082, GR[1] - .052, .592 + DZ, .028, .029, 2.4), (fx - .05, GR[1] - .088, .562 + DZ, .025, .026, 2.4)], seg=10, sub=1, cap=(.7, .9), capn=2, ref=(1, 0, 0)), 'hand.L', SKIN, mirror=True)
# --- trousers
def pants_fold(P, N):
    x, y, z = P.T; a = np.arctan2(y, np.abs(x) - .15)
    return np.sin(z * 120 + 2.2 * np.sin(a * 2 + 1)) * g(z, .235, .05) * .0085 + np.sin(z * 90 + 2 * np.sin(a + .6)) * g(z, .43, .06) * .0055 + np.sin(z * 70 + np.abs(x) * 60) * g(z, .66, .05) * .004
def pants(P, N):
    x, y, z = P.T; c = fill(P, NAVY); c = mixc(c, '#4a5cc0', ss(.35, .75, z) * .5)
    k = np.abs(y + .0) ; s = (np.abs(x) > .17) * (N[:, 0] * np.sign(x) > .2); c = mixc(c, CREAM, s * (1 - ss(.030, .034, k))); return mixc(c, ORANGE, s * (1 - ss(.012, .016, k)))
Part(loft('pelvis', [(0, .005, .79, .24, .168, 2.9), (0, .005, .70, .262, .175, 3), (0, .005, .615, .25, .168, 2.7)], seg=24, sub=2, cap=(.2, .55)), 'hips', pants, fold=pants_fold, ao=lambda P: ss(.60, .72, P[:, 2]) * .75 + .15)
Part(loft('leg', [(.135, .005, .70, .120, .15, 2.6), (.142, 0, .58, .130, .148, 2.6), (*KN, .124, .132, 2.6), (.153, .005, .30, .126, .130, 2.6), (.155, .012, .215, .118, .120, 2.5)], seg=20, sub=3, cap=(.5, .2), capn=2), two('thigh.L', 'shin.L', .42, .06), pants, fold=pants_fold, mirror=True, ao=lambda P: 1 - ss(.50, .62, P[:, 2]) * .85)
Part(loft('cuff', [(.155, .013, .212, .108, .110, 2.5), (.156, .014, .165, .102, .104, 2.5)], seg=18, sub=1, cap=(.2, .2), capn=2), 'shin.L', '#232b5c', fold=lambda P, N: np.sin(np.arctan2(P[:, 1] - .013, np.abs(P[:, 0]) - .155) * 26) * .0022, mirror=True)
# --- lifting belt and buckle
Part(loft('belt', [(0, .004, .845, .262, .187, 2.9), (0, .004, .755, .264, .188, 2.9)], seg=26, sub=1, cap=(.10, .10), capn=2), 'hips', lambda P, N: mixc(mixc(fill(P, '#8a3b1e'), '#5d2412', (np.abs(np.abs(P[:, 2] - .80) - .044) < .010) * 1.), '#ffd58a', (np.abs(np.abs(P[:, 2] - .80) - .031) < .0032) * ((np.arctan2(P[:, 1], P[:, 0]) * 22 % 1) < .6)), fold=lambda P, N: g(P[:, 1], .19, .05) * .012)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.195, .80)); bk = bpy.context.object; bk.name = 'buckle'; bk.scale = (.15, .035, .115); bpy.ops.object.transform_apply(scale=True, location=True)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.215, .80)); ct = bpy.context.object; ct.scale = (.095, .035, .06); bpy.ops.object.transform_apply(scale=True, location=True)
cut(bk, [ct]); bevel(bk, .009, 2); hb = link(bk.data.copy(), 'bhi'); Part(bk, 'hips', lambda P, N: mixc(fill(P, '#ffc928'), '#c86a10', (np.abs(P[:, 0]) < .046) * (np.abs(P[:, 2] - .80) < .029) * 1.), hi=hb, uv='smart')
# --- shoes
Part(loft('shoe', [(.157, .10, .098, .088, .062, 2.7), (.157, .04, .115, .100, .085, 2.7), (.158, -.05, .110, .104, .078, 2.7), (.160, -.14, .092, .114, .058, 2.8), (.161, -.225, .080, .104, .042, 2.8)], seg=18, sub=2, cap=(.9, 1), capn=3, ref=(0, 0, -1)), 'foot.L',
     lambda P, N: (lambda x, y, z: mixc(mixc(mixc(fill(P, '#ff5a36'), CREAM, (y < -.165) * 1.), TEAL, (np.abs(y - .02 - (z - .1) * .8) < .022) * (np.abs(N[:, 0]) > .35)), '#ffffff', (y > .115) * 1.))(*P.T), mirror=True)
Part(loft('sole', [(.158, .125, .034, .092, .034, 4), (.158, -.02, .034, .108, .034, 4), (.161, -.16, .034, .122, .034, 4), (.162, -.245, .036, .108, .032, 4)], seg=18, sub=2, cap=(1.4, 1.6), capn=3, ref=(0, 0, 1)), 'foot.L', lambda P, N: mixc(fill(P, '#ffffff'), TEAL, (P[:, 2] < .026) * 1.), mirror=True)
Part(join('laces', [loft('l%d' % i, [(.158 - .058, y + .012, z - .014, .011, .014, 2), (.158, y, z + .006, .012, .015, 2), (.158 + .058, y + .012, z - .014, .011, .014, 2)], seg=6, sub=1, cap=(.8, .8), capn=1, ref=(0, 1, 0)) for i, (y, z) in enumerate([(-.045, .187), (-.092, .170), (-.137, .150)])]), 'foot.L', '#ffffff', mirror=True)
# --- head
HC = V((0, -.005, 1.545)); HR = V((.330, .295, .310))
def face_paint(P, N):
    x, y, z = P.T; c = fill(P, SKIN); c = mixc(c, '#ffd6b0', ss(1.5, 1.75, z) * .5); c = mixc(c, SKIN2, (1 - ss(1.26, 1.42, z)) * .35)
    d = np.sqrt((np.abs(x) - .205) ** 2 + ((z - 1.452) * 1.25) ** 2); return mixc(c, '#ff7d6b', (y < 0) * (1 - ss(.02, .068, d)) * .62)
Part(ball('head', HC, HR, 2.75, seg=28, rings=15), 'head', face_paint, texel=1.25)
Part(ball('nose', (0, -.305, 1.482), (.030, .026, .024), 2, seg=10, rings=5), 'head', '#ffa27c', texel=.9)
Part(ball('ear', (.325, .015, 1.50), (.040, .052, .068), 2.2, seg=12, rings=6), 'head', lambda P, N: mixc(fill(P, SKIN), SKIN2, (1 - ss(.012, .036, np.sqrt((P[:, 1] - .0) ** 2 + (P[:, 2] - 1.5) ** 2))) * .8), mirror=True)
Part(loft('headband', [(0, -.004, 1.728, .325, .292, 2.7), (0, -.006, 1.652, .343, .310, 2.7)], seg=28, sub=1, cap=(.07, .07), capn=2), 'head', lambda P, N: mixc(mixc(fill(P, TEAL), '#0b9d96', (P[:, 2] < 1.672) * .8), '#ffffff', (np.abs(P[:, 2] - 1.692) < .011) * 1.), fold=lambda P, N: np.sin(np.arctan2(P[:, 1], P[:, 0]) * 90) * .0012)
Part(star('hbstar', (.105, -.312, 1.69), .062, .035, .56, 5, .008, Euler((0.05, 0, .25)).to_matrix()), 'head', '#ffd02e', uv='smart')
def hair(P, N):
    x, y, z = P.T; c = fill(P, HAIR); c = mixc(c, HAIR2, ss(1.68, 1.98, z) * .85); s = .5 + .5 * np.sin(x * 60 + 14 * np.sin(y * 5 + z * 3)); return mixc(c, '#d9785a', ss(.82, 1, s) * ss(1.70, 1.9, z) * .35)
Part(ball('hairback', (0, .050, 1.535), (.349, .285, .150), 3.0, seg=24, rings=9), 'head', hair)
Part(ball('haircrown', (0, -.002, 1.755), (.334, .300, .135), 2.7, seg=22, rings=7), 'head', hair, ao=.6)
def clump(n, a, b, c, w, d): # root, belly, tip
    return loft(n, [(*a, w * .75, d * .8, 2.5), (*lerp(a, b, .55), w, d, 2.6), (*b, w * .92, d * .9, 2.5), (*lerp(b, c, .6), w * .55, d * .6, 2.3), (*c, .012, .012, 2)], seg=10, sub=2, cap=(.8, .8), capn=2, ref=(0, .35, 1))
CL = [((.02, .10, 1.80), (-.10, -.20, 1.93), (-.27, -.40, 1.80), .105, .080), ((.13, .08, 1.80), (.07, -.22, 1.95), (-.08, -.45, 1.86), .110, .085), ((.20, .10, 1.78), (.24, -.17, 1.91), (.17, -.41, 1.86), .100, .078),
      ((-.12, .10, 1.80), (-.25, -.08, 1.90), (-.41, -.20, 1.79), .100, .075), ((.22, .14, 1.76), (.33, .02, 1.85), (.43, -.10, 1.80), .085, .068), ((.03, .10, 1.80), (.05, .20, 1.93), (.10, .37, 1.90), .125, .080),
      ((-.14, .12, 1.78), (-.22, .20, 1.86), (-.33, .33, 1.78), .105, .072), ((.17, .14, 1.77), (.25, .21, 1.84), (.35, .31, 1.75), .095, .07), ((0, .0, 1.84), (.02, -.04, 1.97), (.06, -.14, 2.05), .10, .07)]
Part(join('hairtop', [clump('c%d' % i, *c) for i, c in enumerate(CL)]), 'head', hair)
hero_parts = PARTS[hero:]
from mathutils.bvhtree import BVHTree
_h = [p for p in hero_parts if p.name == 'head'][0].lo; FACE_BVH = BVHTree.FromPolygons([v.co.copy() for v in _h.data.vertices], [p.vertices[:] for p in _h.data.polygons])

# ================================================================= PET: chubby star-tail drake
pet = len(PARTS)
bl = [ball('b0', (0, .02, .30), (.215, .20, .20), 2.2), ball('b1', (0, -.045, .60), (.275, .235, .215), 2.5), ball('b2', (0, -.235, .535), (.150, .075, .092), 2.4)]
for s in (-1, 1): bl += [ball('b', (s * .125, -.03, .115), (.092, .105, .11), 2.2), ball('b', (s * .215, -.10, .335), (.062, .07, .095), 2.1, rot=Euler((.5, s * .55, 0)).to_matrix()), ball('b', (s * .13, -.115, .05), (.085, .10, .05), 2.6)]
bl.append(loft('tail', [(0, .14, .24, .13, .13, 2), (.03, .28, .20, .095, .095, 2), (.09, .39, .25, .066, .066, 2), (.12, .43, .36, .044, .044, 2)], seg=12, sub=3, cap=(.8, .8)))
lo, hi = fuse('drake', bl, voxel=.013, smooth_it=9, tris=2200)
def drake(P, N):
    x, y, z = P.T; c = fill(P, '#7b5cff'); c = mixc(c, '#b49bff', ss(.45, .82, z) * .75); c = mixc(c, '#5a35dd', (1 - ss(.05, .30, z)) * .5)
    belly = np.sqrt((x / .15) ** 2 + ((z - .29) / .185) ** 2); f = (y < -.06); k = f * (1 - ss(.94, 1.0, belly)); c = mixc(c, '#ffe9b8', k); c = mixc(c, '#f5b963', k * (np.abs((z * 17) % 1 - .5) > .43) * .7)
    mz = np.sqrt((x / .150) ** 2 + ((z - .53) / .088) ** 2); c = mixc(c, '#ffe9b8', (y < -.2) * (1 - ss(.96, 1.04, mz)))
    ch = np.sqrt((np.abs(x) - .205) ** 2 + (z - .535) ** 2); c = mixc(c, '#ff6fae', (y < -.1) * (1 - ss(.030, .046, ch)) * .9)
    for (sx, sz, r) in ((.05, .775, .036), (-.09, .755, .026), (.0, .70, .0), (.17, .72, .022)): c = mixc(c, '#ffd84a', (y > -.2) * (z > .6) * (1 - ss(r * .85, r + .001, np.hypot(x - sx, (y + .05) * 0 + z - sz))) * (r > 0))
    for (sy, sz, r) in ((.10, .36, .032), (.02, .26, .022), (.13, .22, .02)): c = mixc(c, '#4a24c4', (np.abs(x) > .12) * (1 - ss(r * .85, r, np.hypot(y - sy, z - sz))))
    mouth = np.abs(z - (.497 + 2.2 * x * x)); return mixc(c, '#5b1f55', (y < -.25) * (np.abs(x) < .085) * (1 - ss(.0055, .0085, mouth)))
Part(lo, 'root', drake, hi=hi, uv='smart', texel=1.2)
def eye(P, N):
    x, z = np.abs(P[:, 0]) - .128, P[:, 2] - .640; c = fill(P, '#1b1140'); d = np.hypot(x, (z + .034) * 1.1); c = mixc(c, '#1fb6ff', (1 - ss(.034, .044, d))); c = mixc(c, '#7ff3ff', (1 - ss(.014, .028, np.hypot(x, z + .05))))
    c = mixc(c, '#ffffff', 1 - ss(.0185, .021, np.hypot(x - .016, z - .027))); return mixc(c, '#ffffff', 1 - ss(.008, .010, np.hypot(x + .02, z + .004)))
Part(ball('peye', (.128, -.248, .640), (.058, .034, .070), 2.1, seg=16, rings=8, rot=Euler((0, 0, .30)).to_matrix()), 'root', eye, mirror=True, texel=1.7)
Part(loft('horn', [(.115, .02, .775, .052, .052, 2), (.150, .03, .865, .042, .042, 2), (.205, .06, .940, .012, .012, 2)], seg=10, sub=2, cap=(.4, .9), capn=2), 'root', lambda P, N: mixc(mixc(fill(P, '#ffb52e'), '#fff0b0', ss(.86, .94, P[:, 2])), '#e07a12', (np.abs((P[:, 2] * 28) % 1 - .5) > .38) * .6), mirror=True)
Part(join('spikes', [loft('sp%d' % i, [(0, y, z, .020, r, 2.2), (0, y + r * .5, z + r * 1.1, .013, r * .5, 2), (0, y + r * .8, z + r * 1.7, .006, .008, 2)], seg=8, sub=1, cap=(.5, .8), capn=1) for i, (y, z, r) in enumerate([(.03, .795, .055), (.135, .725, .058), (.175, .60, .05), (.19, .38, .052), (.255, .26, .042)])]), 'root', lambda P, N: fill(P, '#ff5fa2'), texel=.8)
def wing_hi(seg, sub): # leaf-shaped, three scallops
    return join('wing', [loft('w%d' % i, [(.13, .165, .44, .024, .03, 2.2), (.13 + dx * .5, .20 + .03 * i, .44 + dz * .5, .024, w, 2.3), (.13 + dx, .24 + .03 * i, .44 + dz, .009, .02, 2)], seg=seg, sub=sub, cap=(.6, .9), capn=2, ref=(-dz, 0, dx)) for i, (dx, dz, w) in enumerate([(.20, .33, .088), (.33, .21, .092), (.32, .04, .080)])])
Part(wing_hi(10, 3), 'root', lambda P, N: mixc(fill(P, '#ff5fa2'), '#ffc2dc', ss(.28, .46, np.abs(P[:, 0]))), mirror=True)
Part(star('tailstar', (.125, .44, .455), .105, .07, .55, 5, .018, Euler((.1, .15, .1)).to_matrix()), 'root', lambda P, N: mixc(fill(P, '#ffd02e'), '#fff3a8', ss(.42, .55, P[:, 2])), uv='smart')
pet_parts = PARTS[pet:]

# ================================================================= WEIGHT: crater-moon barbell (booleans + bevels). Bar along X, centre at origin
wt = len(PARTS); MX = .98
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=.30, location=(MX, 0, 0)); moon = bpy.context.object; moon.name = 'moon'; bpy.ops.object.transform_apply(location=True)
CR = []; k = 0
for d, r in [((.2, -1, .35), .125), ((.75, -.55, -.45), .10), ((1, .1, .35), .135), ((-.25, -.75, -.75), .085), ((.35, .2, 1), .115), ((.4, 1, .1), .13), ((-.35, .6, .75), .09), ((.6, .45, -.8), .11), ((-.3, -.5, .8), .08), ((.1, .6, -.8), .07), ((-.45, .9, -.3), .08), ((.75, -.45, .55), .06)]:
    n = Vector(d).normalized(); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=V((MX, 0, 0)) + V(n) * (.30 + r * .52)); CR.append((V((MX, 0, 0)) + V(n) * .30, r * .87)); c = bpy.context.object; c.name = 'c%d' % k; k += 1
cut(moon, [o for o in bpy.data.objects if o.name.startswith('c') and o.name[1:].isdigit()]); bevel(moon, .012, 2, 25)
mhi = link(moon.data.copy(), 'moonhi'); displace(mhi, lambda P, N: .0035 * np.sin(P[:, 0] * 41 + 3 * np.sin(P[:, 1] * 17)) * np.sin(P[:, 1] * 37 + P[:, 2] * 29))
m = moon.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, 1300 / tris(moon)); apply_mods(moon); smooth(moon)
def moonp(P, N):
    c = fill(P, '#d9dcf5'); c = mixc(c, '#a9a5dd', (1 - ss(-.28, .2, P[:, 2])) * .7)
    for q, r in CR: d = np.linalg.norm(P - q, axis=1) / r; c = mixc(c, '#7f78c4', (1 - ss(.55, .98, d)) * .85); c = mixc(c, '#ffffff', ss(.94, 1.0, d) * (1 - ss(1.10, 1.24, d)) * .9)
    return c
Part(moon, 'root', moonp, hi=mhi, uv='smart', mirror=True, texel=.9)
Part(loft('collarA', [(.665, 0, 0, .125, .125, 2), (.755, 0, 0, .155, .155, 2)], seg=20, sub=1, cap=(.22, .22), capn=2, ref=(0, 1, 0)), 'root', lambda P, N: mixc(fill(P, '#ff7a1c'), '#ffd02e', (np.abs(P[:, 0] - .71) < .018) * 1.), mirror=True)
Part(join('bolts', [ball('bo%d' % i, (.675, math.cos(i * math.pi / 3) * .098, math.sin(i * math.pi / 3) * .098), (.030, .021, .021), 2.4, seg=8, rings=4) for i in range(6)]), 'root', '#fff1d6', mirror=True, texel=.8)
Part(loft('collarB', [(.575, 0, 0, .075, .075, 2), (.650, 0, 0, .085, .085, 2)], seg=16, sub=1, cap=(.3, .3), capn=2, ref=(0, 1, 0)), 'root', '#5a63a8', mirror=True)
def tape(P, N): x = P[:, 0]; a = np.arctan2(P[:, 1], P[:, 2]) / (2 * np.pi); s = (x * 22 + a) % 1; g_ = np.abs(np.abs(x) - .49) < .20; return mixc(mixc(fill(P, '#c9d0ee'), '#30335f', g_ * 1.), '#17c3b2', g_ * (s < .16))
Part(loft('rod', [(x, 0, 0, BR, BR, 2) for x in np.linspace(-.66, .66, 13)], seg=12, sub=1, cap=(0, 0), ref=(0, 1, 0)), 'root', tape, fold=lambda P, N: (np.abs(np.abs(P[:, 0]) - .49) < .2) * .004 * (np.abs(((P[:, 0] * 22 + np.arctan2(P[:, 1], P[:, 2]) / (2 * np.pi)) % 1) - .5) * 2 - .5), texel=.8)
wt_parts = PARTS[wt:]; stats['model_s'] = round(time.time() - T0, 1)

# ================================================================= atlas. The three assets are baked apart, far from each other, so they do not shade one another
t = time.time(); stats['culled'] = [cull(ps) for ps in (hero_parts, pet_parts, wt_parts)]; stats['cull_s'] = round(time.time() - t, 1)
t = time.time(); pack(SIZE); stats['uv_s'] = round(time.time() - t, 1)
OFF = {id(p): Vector((0, 0, 0)) for p in PARTS}
def shift(sign):
    for ps, d in ((pet_parts, 6), (wt_parts, 12)):
        for p in ps:
            if p.mirror and sign > 0: pass
            for o in (p.lo, p.hi): o.data.transform(Matrix.Translation((0, sign * d, 0)))
shift(1)
for ps, d in ((pet_parts, 6), (wt_parts, 12)): # painting works in local space
    for p in ps:
        f = p.paint
        if not isinstance(f, str): p.paint = (lambda f, d: lambda P, N: f(P - V((0, d, 0), np.float32), N))(f, d)
t = time.time(); B = bake(SIZE, SPP, SPP); stats['bake_s'] = round(time.time() - t, 1); stats['bake_pass_s'] = {k: round(v, 1) for k, v in B['time'].items()}
shift(-1)
t = time.time(); img, mask = compose(B); save_png(img, OUT + '/atlas.png'); save_png(np.repeat(B['ao'][..., :1], 3, 2), OUT + '/dbg_ao.png'); save_png(dilate(B['albedo'], mask, 6), OUT + '/dbg_albedo.png'); save_png(B['light'], OUT + '/dbg_light.png')
stats['paint_s'] = round(time.time() - t, 1); stats['atlas_fill'] = round(float(mask.mean()), 3)

# ================================================================= rig + clips
BONES = [('root', None, (0, 0, 0), (0, 0, .2)), ('hips', 'root', (0, 0, .70), (0, 0, .82)), ('spine', 'hips', (0, 0, .82), (0, 0, .98)), ('chest', 'spine', (0, 0, .98), (0, 0, 1.24)), ('head', 'chest', (0, 0, 1.24), (0, 0, 1.6)), ('bar', 'root', tuple(GR * V((0, 1, 1))), tuple(GR * V((0, 1, 1)) + V((0, 0, .2))))]
for s, q in (('L', 1), ('R', -1)):
    m = lambda p: (p[0] * q, p[1], p[2])
    BONES += [('upperArm.' + s, 'chest', m(SH), m(EL)), ('foreArm.' + s, 'upperArm.' + s, m(EL), m(WR)), ('hand.' + s, 'foreArm.' + s, m(WR), m(GR)), ('thigh.' + s, 'hips', m(HI), m(KN)), ('shin.' + s, 'thigh.' + s, m(KN), m(AN)), ('foot.' + s, 'shin.' + s, m(AN), m(AN + V((0, -.18, -.08))))]
arm = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.collection.objects.link(arm); only(arm); bpy.ops.object.mode_set(mode='EDIT')
for n, p, h, tl in BONES:
    b = arm.data.edit_bones.new(n); b.head = h; b.tail = tl
    if p: b.parent = arm.data.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT'); REST = {b.name: b.matrix_local.copy() for b in arm.data.bones}; PAR = {n: p for n, p, _, _ in BONES}
A = lambda v: Vector(tuple(float(x) for x in v))
def frame(d, pole): # orthonormal frame: y along the limb, z towards the pole
    y = d.normalized(); z = (pole - y * pole.dot(y)).normalized(); x = y.cross(z); return Matrix((x, y, z)).transposed()
def limb(P, up, lo_, end, root, target, pole, rest_pole, fixed_end=None):
    """Closed-form two-bone IK. `end` is carried rigidly by the lower bone when fixed_end is None."""
    r0, r1 = REST[up].translation, REST[lo_].translation; r2 = A(rest_pole[1]); l1, l2 = (r1 - r0).length, (r2 - r1).length
    v = target - root; st = max(1, min(1.45, v.length / (l1 + l2 - .006))); l1 *= st; l2 *= st; d = min(max(v.length, abs(l1 - l2) + .01), l1 + l2 - .004); u = v.normalized(); w = (pole - u * pole.dot(u)).normalized()
    ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); mid = root + u * (l1 * ca) + w * (l1 * math.sqrt(max(0, 1 - ca * ca))); tip = root + u * d
    Rp = A(rest_pole[0])
    for b, a0, a1, q0, q1 in ((up, r0, r1, root, mid), (lo_, r1, r2, mid, tip)):
        ax = (a1 - a0).normalized(); SC = Matrix.Identity(3) + (st - 1) * Matrix([[ax[i] * ax[j] for j in range(3)] for i in range(3)])
        R = frame(q1 - q0, w) @ frame(a1 - a0, Rp).inverted() @ SC; P[b] = Matrix.Translation(q0) @ R.to_4x4() @ Matrix.Translation(-a0) @ REST[b]
    if fixed_end is None: R = frame(tip - mid, w) @ frame(r2 - r1, Rp).inverted(); hp = REST[end].translation; k = (hp - r1).length * st; P[end] = Matrix.Translation(mid + (tip - mid).normalized() * k) @ R.to_4x4() @ Matrix.Translation(-hp) @ REST[end]
    else: P[end] = Matrix.Translation(tip) @ fixed_end.to_4x4() @ Matrix.Translation(-REST[end].translation) @ REST[end]
def pose(k):
    """k: hip=(x,y,z) offset, hipr/spine/chest/head = euler, grip.L/R = target of the fist centre, bar=(y,z), foot.L/R=(dy,dz,pitch)"""
    P = {}; E = lambda n: Euler(k.get(n, (0, 0, 0))).to_matrix().to_4x4()
    P['root'] = REST['root'].copy(); piv = REST['hips'].translation; P['hips'] = Matrix.Translation(A(k.get('hip', (0, 0, 0))) + piv) @ E('hipr') @ Matrix.Translation(-piv) @ REST['hips']
    for b in ('spine', 'chest', 'head'): pv = REST[b].translation; P[b] = P[PAR[b]] @ REST[PAR[b]].inverted() @ Matrix.Translation(pv) @ E(b) @ Matrix.Translation(-pv) @ REST[b]
    by = k.get('bar', (GR[1], GR[2])); P['bar'] = Matrix.Translation((0, by[0], by[1])) @ Euler((0, k.get('tilt', 0), 0)).to_matrix().to_4x4() @ Matrix.Translation(-REST['bar'].translation) @ REST['bar']
    for s, q in (('L', 1), ('R', -1)):
        cm = P['chest'] @ REST['chest'].inverted(); f = lambda v: Vector((v[0] * q, v[1], v[2]))
        sh = Vector(k.get('shrug', (0, 0, 0))); root = cm @ (f(SH) + Vector((sh.x * q, sh.y, sh.z)))
        tgt = k.get('grip.' + s); tgt = f(tgt) if tgt is not None else P['bar'] @ REST['bar'].inverted() @ f(GR)
        limb(P, 'upperArm.' + s, 'foreArm.' + s, 'hand.' + s, root, tgt, f(k.get('elbow', (.5, .8, -.2))), (f((.25, 1, 0)), f(GR)))
        hp = (P['hips'] @ REST['hips'].inverted()) @ f(HI); dx, dy, dz, pt = k.get('foot.' + s, (0, 0, 0, 0)); limb(P, 'thigh.' + s, 'shin.' + s, 'foot.' + s, hp, f(AN) + Vector((dx * q, dy, dz)), f(k.get('knee', (.35, -1, 0))), (f((0, -1, 0)), f(AN)), Euler((pt, 0, 0)).to_matrix())
    return P
def clip(name, frames, fn, step=2):
    act = bpy.data.actions.new(name); arm.animation_data_create(); arm.animation_data.action = act
    for f in list(range(0, frames, step)) + [frames]:
        P = pose(fn(f / frames))
        for b, M in P.items():
            pb = arm.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; p = PAR[b]; base = (P[p] @ REST[p].inverted() @ REST[b]) if p else REST[b]
            pb.matrix_basis = base.inverted() @ M; pb.keyframe_insert('rotation_quaternion', frame=f)
            if b in ('hips', 'bar') or b.startswith('upperArm') : pb.keyframe_insert('location', frame=f)
            if 'Arm' in b or 'hand' in b: pb.keyframe_insert('scale', frame=f)
    act.use_fake_user = True; return act
def track(t, keys): # eased keys [(time, value)], value = number or tuple
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b: q = max(0, min(1, (t - a) / (b - a))); q = q * q * (3 - 2 * q); return tuple(x + (y - x) * q for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * q
    return keys[-1][1]
sn = lambda t, p=0: math.sin(2 * math.pi * (t + p))
def f_idle(t): return {'hip': (.006 * sn(t), 0, -.012 + .008 * sn(t * 2 % 1)), 'chest': (.02 * sn(t), 0, .03 * sn(t)), 'head': (-.03 * sn(t, .1), .04 * sn(t, .2), .10 * sn(t)), 'grip.L': (.55, -.07 + .01 * sn(t), .51 + .01 * sn(t, .2)), 'grip.R': (.55, -.07 - .01 * sn(t), .51 + .01 * sn(t, .2)), 'foot.L': (.02, 0, 0, 0), 'foot.R': (.02, 0, 0, 0)}
def f_run(t):
    k = {'hip': (0, 0, -.03 + .045 * abs(sn(t))), 'hipr': (.10, 0, .16 * sn(t)), 'chest': (.12, 0, -.38 * sn(t)), 'head': (-.16, 0, .16 * sn(t)), 'elbow': (.55, 1, -.1)}
    for s, p in (('L', 0), ('R', .5)):
        a = 2 * math.pi * (t + p); k['foot.' + s] = (-.04, -.27 * math.cos(a), max(0, math.sin(a)) * .24, .7 * max(0, math.sin(a)) - .35 * max(0, math.cos(a)) * (math.sin(a) > -.3)); w = math.cos(a); k['grip.' + s] = (.42 - .10 * abs(w), -.06 + .30 * w * -1 * -1, .80 + .10 * abs(w))
    return k
def f_lift(t): # dip, explode overhead, shake, drop, absorb
    z = track(t, [(0, .52), (.16, .31), (.24, .31), (.38, 1.25), (.47, 2.12), (.72, 2.08), (.82, 1.1), (.90, .42), (1, .52)]); y = track(t, [(0, -.23), (.16, -.34), (.24, -.34), (.38, -.44), (.47, -.06), (.72, -.05), (.82, -.46), (.90, -.27), (1, -.23)])
    h = track(t, [(0, 0.), (.16, -.27), (.24, -.28), (.36, .02), (.47, -.10), (.56, -.02), (.72, -.03), (.90, -.13), (1, 0.)]); q = track(t, [(0, 0.), (.16, .62), (.24, .60), (.36, -.10), (.47, 0.), (.80, 0.), (.90, .22), (1, 0.)]); sh = .012 * math.sin(t * 160) * (.50 < t < .72)
    return {'bar': (y, z + sh), 'tilt': .02 * math.sin(t * 95) * (.5 < t < .72), 'hip': (0, -h * -.35 * -1 if h < 0 else 0, h), 'hipr': (q * .6, 0, 0), 'chest': (q * .4, 0, 0), 'head': (-q * .75 + track(t, [(0, 0.), (.40, 0.), (.50, -.25), (.70, -.25), (.82, 0.), (1, 0.)]), 0, 0), 'shrug': (0, 0, track(t, [(0, 0.), (.40, 0.), (.47, .07), (.72, .07), (.82, 0.), (1, 0.)])), 'elbow': track(t, [(0, (.5, .8, -.2)), (.24, (.6, .6, -.2)), (.40, (1., -.1, -.6)), (.47, (1., .1, -.3)), (.72, (1., .1, -.3)), (.82, (1., -.1, -.6)), (1, (.5, .8, -.2))]), 'foot.L': (.05, 0, 0, 0), 'foot.R': (.05, 0, 0, 0), 'knee': (.5, -1, 0)}
def f_throw(t): # crouch with the egg, spring, both arms fling up
    z = track(t, [(0, .75), (.30, .42), (.38, .42), (.52, 1.95), (.75, 1.90), (1, .75)]); y = track(t, [(0, -.32), (.30, -.34), (.38, -.34), (.46, -.46), (.52, -.12), (.75, -.05), (1, -.32)]); h = track(t, [(0, 0.), (.30, -.26), (.38, -.27), (.50, .06), (.62, .0), (1, 0.)]); q = track(t, [(0, 0.), (.30, .45), (.38, .45), (.52, -.22), (.75, -.12), (1, 0.)])
    up = max(0, track(t, [(0, 0.), (.40, 0.), (.52, .16), (.64, 0.), (1, 0.)])); return {'bar': (y - .0, z + .1), 'hip': (0, 0, h + up), 'hipr': (q * .5, 0, 0), 'chest': (q * .6, 0, 0), 'head': (-q * .9 + (-.35 if .5 < t < .8 else 0) * 0, 0, 0), 'grip.L': (.22, y, z + up * .5), 'grip.R': (.22, y, z + up * .5), 'elbow': (1, .1, -.4), 'foot.L': (.05, 0, up, .5 * up / .16), 'foot.R': (.05, 0, up, .5 * up / .16), 'knee': (.5, -1, 0)}
S.render.fps = 30
for n, fr, fn in (('idle', 60, f_idle), ('run', 18, f_run), ('lift', 42, f_lift), ('throw', 36, f_throw)): clip(n, fr, fn)
S.frame_set(0)

# ---- face plate: a thin patch that hugs the head; the game swaps expressions by moving its UVs
bv = FACE_BVH; nx, nz = 12, 8; vs, uv = [], []
for j in range(nz + 1):
    for i in range(nx + 1):
        x, z = (i / nx - .5) * .50, 1.345 + .305 * j / nz; h, n, *_ = bv.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0))); vs.append(h + n * .003); uv.append((i / nx, j / nz))
fc = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]
me = bpy.data.meshes.new('face'); me.from_pydata(vs, [], fc); ul = me.uv_layers.new(name='UVMap')
for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
face = link(me, 'face'); smooth(face); fm = bpy.data.materials.new('face'); me.materials.append(fm); face.vertex_groups.new(name='head').add(list(range(len(vs))), 1, 'REPLACE'); m = face.modifiers.new('arm', 'ARMATURE'); m.object = arm; face.parent = arm

H = finish('hero', hero_parts, arm); D = finish('drake', pet_parts); M_ = finish('moonbar', wt_parts)
stats['tris'] = {'hero': tris(H), 'face': tris(face), 'pet': tris(D), 'weight': tris(M_)}
stats['glb'] = {'hero': export(OUT + '/hero.glb', [arm, H, face], True)[0], 'pet': export(OUT + '/drake.glb', [D])[0], 'weight': export(OUT + '/moonbar.glb', [M_])[0]}
stats['total_s'] = round(time.time() - T0, 1); json.dump(stats, open(OUT + '/stats.json', 'w'), indent=1); print(json.dumps(stats))
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/proof.blend') if '--blend' in sys.argv else None
