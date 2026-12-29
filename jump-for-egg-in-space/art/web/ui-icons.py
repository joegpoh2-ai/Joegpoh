"""ui-icons.py - every menu picture that is not a trail card: modelled, lit, rendered and inked. Our own shapes throughout.
   $PY art/web/ui-icons.py <pixels> <samples> [names]     PNGs with alpha go to art/build/ui/<name>.png ("/" becomes "-"); ui-pack.mjs puts them in assets/icons.webp
Picture plane X/Z, camera towards +Y. One function per picture; `st` sets the camera and light."""
import sys, os, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location('uikit', HERE + '/ui-kit.py'); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
globals().update({k: getattr(K, k) for k in dir(K) if not k.startswith('__')})
OUT = os.environ.get('OUT', HERE + '/../build/ui'); os.makedirs(OUT, exist_ok=True); FONT = os.environ.get('FONT')
PX = int(sys.argv[1]) if len(sys.argv) > 1 else 200; SAMP = int(sys.argv[2]) if len(sys.argv) > 2 else 12; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
ART = {}
def art(name, scale=2.6, tilt=14, pan=0, **kw):
    def d(f): ART[name] = (f, dict(scale=scale, tilt=tilt, pan=pan, **kw)); return f
    return d
rad = math.radians
def turn(o, rot=(0, 0, 0), c=(0, 0, 0)): o.data.transform(Matrix.Translation(c) @ Euler([rad(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Translation(-Vector(c))); return o
def turnall(rot, c=(0, 0, 0)): [turn(o, rot, c) for o in bpy.context.scene.objects if o.type == 'MESH']
def zcol(stops, sc=.5, off=.5, **k):
    """colour by height"""
    m = Mat(**k); z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), sc); z.node.inputs[2].default_value = off; m.to('Base Color', m.ramp(z, stops)); return m.m
def dome(top, low, **k):
    """lighter where it faces up, richer below"""
    m = Mat(**{'rough': .22, 'coat': .9, **k}); z = m.math('MULTIPLY_ADD', m.sep(m.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; m.to('Base Color', m.ramp(z, [(.12, low), (.62, top)])); return m.m
GOLD = lambda: dome('#ffc81a', '#ff7a00', rough=.14)
STEEL = lambda: dome('#eef4ff', '#7f8fc0', rough=.2, metal=.35)
WHITE = lambda: dome('#ffffff', '#b9c2ec', rough=.3)
DARK = lambda: dome('#4a5078', '#1c1d3e', rough=.3)
RED = lambda: dome('#ff2436', '#a80028')
GREEN = lambda: dome('#5fe03a', '#0f9a34')

# ---------------------------------------------------------------- everyday things
def spotty(base, low, spot, k=2.1, sz=.17, seed=0, **kw):
    m = Mat(**{'rough': .2, 'coat': 1, **kw}); z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .45); z.node.inputs[2].default_value = .55; c = m.ramp(z, [(.0, low), (.55, base)]); d = m.vor(m.map(m.warp(m.P(), 3, .12), loc=(seed, 0, seed)), k, 'F1', rnd=.75); m.to('Base Color', m.mix(c, spot, m.ramp(d, [(sz, 1.), (sz + .03, 0.)]))); return m.m
@art('egg', 2.75, 6)
def _(): give(turn(egg(.96, 1.2), (0, -9, 0)), spotty('#fff6e2', '#f2b98a', '#e8925c', 2.0, .16))
@art('bar', 3.0, 16, 24)
def _():
    give(cyl(.12, 2.5, rot=(0, 90, 0), b=.04), STEEL(), 'rod'); give(cyl(.165, .72, rot=(0, 90, 0), b=.05), dome('#ff5a3c', '#b01a2a', rough=.6), 'grip')
    for s in (-1, 1):
        give(cyl(.86, .3, (s * .72, 0, 0), (0, 90, 0), b=.09), DARK(), 'p%d' % s); give(cyl(.66, .34, (s * .72, 0, 0), (0, 90, 0), b=.05), dome('#5b628e', '#2b2d58'), 'pr%d' % s); give(cyl(.62, .26, (s * 1.02, 0, 0), (0, 90, 0), b=.08), dome('#ffb81c', '#e06a00'), 'q%d' % s); give(cyl(.24, .2, (s * 1.22, 0, 0), (0, 90, 0), b=.06), STEEL(), 'c%d' % s)
    turnall((0, -24, 0))
@art('shop', 2.75, 16, -20)
def _():
    o = box((1.7, .95, 1.5), (0, 0, -.28), b=.12); [setattr(v.co, 'x', v.co.x * (1 + .1 * (v.co.z + .28))) for v in o.data.vertices]; give(o, dome('#ff3f6e', '#c00a4a'), 'bag')
    give(box((1.92, 1.06, .22), (0, 0, .44), b=.09), dome('#ff86a4', '#e02a62'), 'lip')
    for y in (-.3, .3): give(tube(spline([(-.42, y, .45), (-.44, y, .9), (0, y, 1.18), (.44, y, .9), (.42, y, .45)], 10), .085, seg=16), WHITE(), 'h%.1f' % y)
    up = plate(rnd([(0, .56), (.5, .02), (.24, .02), (.24, -.5), (-.24, -.5), (-.24, .02), (-.5, .02)], .07), .34, .1); give(put(up, (0, -.6, -.36)), dome('#ffe24a', '#ff9a00'), 'up')
@art('index', 2.8, 28, 24)
def _():
    P = dome('#fff6dc', '#dcb27a', rough=.5, coat=.2); C = dome('#1f86ff', '#0638c0'); W, D = 1.62, 2.05
    give(box((W, .1, D), (0, -.27, 0), b=.045), C, 'c1'); give(box((W, .1, D), (0, .27, 0), b=.045), C, 'c1b'); give(box((W - .16, .46, D - .16), (.05, 0, 0), b=.03), P, 'pg'); give(tube([(-W / 2 + .02, 0, -D / 2 + .02), (-W / 2 + .02, 0, D / 2 - .02)], .3, seg=24), dome('#2f86f5', '#0a3fc0'), 'sp')
    for z in (-.7, .7): give(box((.2, .72, .16), (-W / 2 + .02, 0, z), b=.05), GOLD(), 'b%.1f' % z)
    y = -.36; mt = dome('#ffd23a', '#f09000'); pad = [ball(.27, (.08, y, -.18), 4, s=(1.05, .3, .85))] + [ball(r, (.08 + x, y, z), 4, s=(.8, .4, 1)) for x, z, r in ((-.32, .17, .14), (-.115, .36, .15), (.12, .36, .15), (.33, .17, .14))]
    for i, o in enumerate(pad): put(o, (0, -y * .0, 0)); give(o, mt, 'paw%d' % i)
    give(plate([(-.13, .5), (.13, .5), (.13, -.42), (0, -.24), (-.13, -.42)], .06, .02, c=(.42, -.02, -1.15)), RED(), 'bm'); turnall((0, 14, 0)); turnall((-46, 0, 0))
def ringarrow(R, a0, a1, r, mt, g, head=2.1, L=.62):
    P = [(math.cos(rad(a)) * R, 0, math.sin(rad(a)) * R) for a in np.linspace(a0, a1, 40)]; give(tube(P, r, seg=24), mt, g); a = rad(a1); d = 1 if a1 > a0 else -1; T = Vector((-math.sin(a) * d, 0, math.cos(a) * d)); N = Vector((math.cos(a), 0, math.sin(a))); c = Vector(P[-1]); w = r * head
    q = plate(rnd([(0, L), (w, -.06), (-w, -.06)], .1), r * 2.0, r * .7, 4); M = Matrix((N, (0, 1, 0), T)).transposed().to_4x4(); q.data.transform(Matrix.Translation(c) @ M); give(q, mt, g)
@art('reborn', 2.75, 10)
def _(): ringarrow(.88, 200, 20, .19, dome('#5cf08a', '#0c9a5c'), 'a'); ringarrow(.88, 20, -160, .19, dome('#5ce0ff', '#0a72e8'), 'b'); give(put(plate(rnd(starpts(.62, .52), .1), .42, .14), (0, -.15, -.02), (0, 0, 0)), GOLD(), 's')
@art('auto', 2.6, 6)
def _(): w = dome('#ffffff', '#cfd6f4', rough=.35); ringarrow(.8, 165, 25, .2, w, 'a'); ringarrow(.8, -15, -155, .2, w, 'b')
def flower(o): return o
@art('paw', 2.5, 10)
def _():
    m = dome('#ff9a4a', '#b8431c'); a = [ball(.56, (0, 0, -.42), 4, s=(1.02, .5, .8)), ball(.36, (-.36, 0, -.62), 4, s=(1, .62, .9)), ball(.36, (.36, 0, -.62), 4, s=(1, .62, .9))]; give(melt(a, .035, 5), m, 'pad')
    for x, z, r, t in ((-.84, .08, .29, 24), (-.33, .56, .32, 8), (.33, .56, .32, -8), (.84, .08, .29, -24)): give(put(ball(r, sub=5, s=(.84, .72, 1.16)), (x, 0, z), (0, -t, 0)), m, 't%.2f' % x)
@art('arm', 2.65, 6)
def _():
    m = dome('#ffb23e', '#f0701a', rough=.3, sss=.05)
    a = [tube(spline([(1.0, 0, -.62), (.5, 0, -.72), (-.05, 0, -.72)], 8), lambda t: .34 + .05 * math.sin(t * 3), seg=20), ball(.47, (.22, 0, -.36), 4, s=(1.1, .85, .92)), tube(spline([(-.18, 0, -.72), (-.52, 0, -.35), (-.6, 0, .2), (-.5, 0, .55)], 8), lambda t: .38 - .15 * t, seg=20), ball(.36, (-.36, 0, -.68), 4)]
    give(melt(a, .035, 7), m, 'arm'); give(put(ball(1, sub=5, s=(.45, .4, .42)), (-.42, 0, .8), (0, 12, 0)), m, 'fist')
    for i in range(4): give(put(ball(1, sub=4, s=(.25, .13, .125)), (-.2, -.3, 1.04 - i * .17), (0, 8, 0)), m, 'f%d' % i)
    give(put(ball(1, sub=4, s=(.13, .13, .28)), (-.62, -.32, .82), (0, 28, 0)), m, 'th'); give(cyl(.42, .24, (1.0, 0, -.6), (0, 84, 0), b=.09), dome('#ffffff', '#c2ccf0'), 'band'); [turn(o, (0, 0, 0)) for o in ()]
@art('cash', 2.75, 34, 30)
def _():
    for i in range(3):
        z = -.42 + i * .36; o = box((2.05, 1.12, .32), (0, 0, z), b=.05); give(put(o, rot=(0, 0, (-3, 2, -1)[i])), dome('#4be04a', '#0c8a2e', rough=.35), 'n%d' % i)
    give(box((.46, 1.2, 1.14), (0, 0, -.06), b=.06), dome('#ffe04a', '#ffa21a'), 'band'); e = cyl(.33, .05, (.0, 0, .55), b=.02); 
    for x in (-.66, .66): give(cyl(.26, .06, (x, 0, .47), b=.025), dome('#c8ff9a', '#4fd05a'), 'e%.1f' % x)
    bpy.data.objects.remove(e)
@art('coin', 2.5, 8, 22)
def _():
    give(cyl(1.02, .3, rot=(90, 0, 0), b=.1), GOLD(), 'c'); o = torus(.8, .07, (0, -.15, 0)); give(o, dome('#ffe67a', '#ffb000'), 'r'); y = -.2; mt = dome('#fff2a8', '#ffb81c')
    for i, (x, z, r, sx) in enumerate(((0, -.17, .29, 1.1), (-.38, .14, .135, .85), (-.14, .36, .145, .85), (.14, .36, .145, .85), (.38, .14, .135, .85))): give(ball(r, (x, y, z), 4, s=(sx, .5, 1)), mt, 'p%d' % i)
def eyes(x, y, z, r=.085, dx=.24, sh=True):
    for s in (-1, 1): give(ball(r, (x + s * dx, y, z), 4, s=(.85, .5, 1.1)), toy('#1a1030', rough=.1), 'e%.2f%d' % (x, s)); give(ball(r * .36, (x + s * dx - r * .25, y - r * .5, z + r * .42), 3), toy('#ffffff', emit='#ffffff', ek=1), '')
@art('pals', 2.75, 8)
def _():
    b = dome('#ffffff', '#c0c4f0', sss=.05); give(ball(.6, (.48, .35, .06), 5, s=(1, .9, .92)), b, 'h1')
    for s, t in ((-1, -8), (1, 16)): give(put(ball(1, sub=5, s=(.17, .12, .5)), (.48 + s * .25, .4, .86), (0, t, 0)), b, 'ear%d' % s); give(put(ball(1, sub=4, s=(.085, .06, .34)), (.48 + s * .25 + .01, .29, .86), (0, t, 0)), toy('#ff8fb4'), '')
    eyes(.56, -.2, .1, .08, .2); give(ball(.055, (.56, -.24, -.06), 3), toy('#ff6a94'), '')
    o = dome('#ffa63a', '#e0601a', sss=.05); give(ball(.68, (-.42, -.25, -.3), 5, s=(1.02, .9, .9)), o, 'h2')
    for s in (-1, 1): give(put(ball(1, sub=5, s=(.2, .16, .4)), (-.42 + s * .62, -.3, -.12), (0, s * 28, 0)), dome('#a8501e', '#6a2a14'), 'pe%d' % s)
    give(ball(.3, (-.42, -.72, -.5), 4, s=(1.15, .7, .75)), dome('#fff2dc', '#e8c090'), ''); give(ball(.1, (-.42, -.95, -.4), 4, s=(1.2, .7, .85)), toy('#1a1030'), ''); eyes(-.42, -.8, -.2, .095, .26)
@art('up', 2.4, 0)
def _(): give(plate(rnd([(0, 1.0), (.95, .02), (.45, .02), (.45, -.5), (-.45, -.5), (-.45, .02), (-.95, .02)], .1), .4, .14), dome('#7dff4a', '#22c23a')); give(box((.9, .4, .22), (0, 0, -.86), b=.1), dome('#7dff4a', '#22c23a'), 'b')
@art('point', 2.4, 0)
def _(): give(plate(rnd([(0, -1.05), (.92, -.12), (.42, -.12), (.42, .95), (-.42, .95), (-.42, -.12), (-.92, -.12)], .05), .3, .06), dome('#ffffff', '#dfe4fa', rough=.5))
def heart(s): return [(s * 16 * math.sin(t) ** 3 / 16, s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16) for t in np.linspace(0, 2 * math.pi, 41)[:-1]]
def clover_(mt, s=1, c=(0, 0, 0), g='l', stem=True):
    L = []
    for i in range(4):
        o = plate([(x, y + .98) for x, y in heart(.66)], .42, .19, 5); [setattr(v.co, 'y', v.co.y + .16 * max(0, 1 - abs(v.co.x) * 4) * (v.co.y < 0)) for v in o.data.vertices]; put(o, rot=(0, 45 + i * 90, 0)); put(o, c, s=s * .72); give(o, mt, g + str(i)); L.append(o)
    if stem: give(put(tube(spline([(0, .1, 0), (.16, .1, -.7), (.1, .1, -1.15), (.42, .1, -1.6)], 8), lambda t: .09 + .06 * t, seg=14), c, s=s * .8), mt, g + 's')
@art('clover', 2.7, 6)
def _(): clover_(dome('#5ef03e', '#089a3a', rough=.16), 1.06, (0, 0, .12)); turnall((0, 8, 0))
@art('gift', 2.75, 18, 24)
def _():
    give(box((1.5, 1.5, 1.2), (0, 0, -.42), b=.1), dome('#ff4a5c', '#b8082e'), 'b'); give(box((1.72, 1.72, .36), (0, 0, .28), b=.1), dome('#ff6a72', '#d0143c'), 'lid')
    for s in ((.36, 1.56, 1.24), (1.56, .36, 1.24)): give(box(s, (0, 0, -.42), b=.04), GOLD(), 'r')
    for s in ((.38, 1.78, .4), (1.78, .38, .4)): give(box(s, (0, 0, .28), b=.05), GOLD(), 'r2')
    clover_(dome('#6cf040', '#0a9a38', rough=.16), .6, (0, -.2, .86), 'c', False); turnall((0, 0, 0))
@art('trail', 2.8, 8)
def _():
    for i, c in enumerate(('#ff3a5a', '#ffb81c', '#2fc4ff', '#a05aff')): o = .42 - i * .28; give(tube(spline([(-1.32 + .05 * i, .3, -.92 + o * .62), (-.75, .3, -.72 + o * .8), (-.1, .2, -.2 + o * .95), (.3, .1, .2 + o)], 10), lambda t: .1 + .06 * t, seg=16), dome(c, c, emit=c, ek=.08), 't%d' % i)
    give(put(plate(rnd(starpts(1, .54), .14), .56, .18), (.34, -.25, .26), (0, 14, 0), .86), GOLD(), 's')
@art('star', 2.5, 6)
def _(): give(turn(plate(rnd(starpts(1.1, .54), .16), .6, .2), (0, 8, 0)), GOLD(), 's')
@art('lock', 2.6, 10, 16)
def _(): give(tube(spline([(-.46, 0, -.1), (-.48, 0, .5), (0, 0, 1.02), (.48, 0, .5), (.46, 0, -.1)], 10), .135, seg=20), STEEL(), 'h'); give(box((1.55, .7, 1.2), (0, 0, -.45), b=.2, seg=6), dome('#ffc62a', '#ec8200'), 'b'); give(cyl(.17, .1, (0, -.36, -.36), (90, 0, 0), b=.03), toy('#3a1c10'), 'k'); give(box((.15, .1, .34), (0, -.36, -.56), b=.04), toy('#3a1c10'), 'k')
@art('unlock', 2.6, 10, 16)
def _(): give(turn(tube(spline([(-.46, 0, .0), (-.48, 0, .5), (0, 0, 1.02), (.48, 0, .5), (.46, 0, .3)], 10), .135, seg=20), (0, 0, 28), (-.46, 0, 0)), STEEL(), 'h'); give(box((1.55, .7, 1.2), (0, 0, -.45), b=.2, seg=6), dome('#b9c4ea', '#6470a8'), 'b'); give(cyl(.17, .1, (0, -.36, -.36), (90, 0, 0), b=.03), toy('#2a2350'), 'k'); give(box((.15, .1, .34), (0, -.36, -.56), b=.04), toy('#2a2350'), 'k')
@art('tick', 2.5, 6)
def _(): give(plate(rnd([(-1.02, .02), (-.66, .4), (-.24, .0), (.66, .92), (1.04, .54), (-.24, -.78)], .12), .5, .18), GREEN())
@art('quest', 2.6, 6)
def _(): give(turn(text('?', 2.75, .46, .09, FONT, off=-.06), (0, 8, 0)), GOLD())
@art('gear', 2.5, 10, 14)
def _():
    pts = []
    for i in range(8): a = i * 45; pts += [(math.cos(rad(a + d)) * r, math.sin(rad(a + d)) * r) for d, r in ((-15, .78), (-10, 1.06), (10, 1.06), (15, .78))]
    o = plate(rnd(pts, .09), .5, .1); c = cyl(.3, 1, rot=(90, 0, 0)); give(cut(o, c), STEEL(), 'g'); give(torus(.45, .11, (0, -.24, 0)), dome('#6fc6ff', '#1f6fe8'), 'r')
@art('sound', 2.6, 6)
def _(): 
    give(plate(rnd([(-1.0, .36), (-.55, .36), (.05, .92), (.05, -.92), (-.55, -.36), (-1.0, -.36)], .12), .5, .16), WHITE(), 's')
    for r in (.42, .82): give(torus(r, .1, (.22, 0, 0), arc=100, rot=(0, 50, 0)), dome('#6ff0ff', '#1fa0f0'), 'w%.1f' % r)
@art('mute', 2.6, 6)
def _():
    give(plate(rnd([(-1.0, .36), (-.55, .36), (.05, .92), (.05, -.92), (-.55, -.36), (-1.0, -.36)], .12), .5, .16), dome('#c4c8e4', '#7a80ae'), 's')
    for a in (45, -45): give(box((.95, .3, .24), (.72, 0, 0), (0, a, 0), b=.09), RED(), 'x')
@art('note', 2.6, 6)
def _():
    m = dome('#ff7ae0', '#b01ac0'); a = [ball(.36, (-.52, 0, -.62), 4, s=(1.15, .7, .85)), ball(.36, (.62, 0, -.42), 4, s=(1.15, .7, .85))]; [give(o, m, 'n') for o in a]
    give(tube([(-.2, 0, -.6), (-.2, 0, .7)], .11, seg=16), m, 'n'); give(tube([(.94, 0, -.4), (.94, 0, .9)], .11, seg=16), m, 'n'); give(plate(rnd([(-.31, .5), (1.05, .72), (1.05, 1.12), (-.31, .9)], .06), .26, .08), m, 'n')
@art('calm', 2.6, 6)
def _():
    m = Mat(rough=.4, coat=.6); x = m.sep(m.P(), 2); m.to('Base Color', m.ramp(m.math('MULTIPLY_ADD', x, .45), [(.1, '#2fb8ff'), (.5, '#a8f0ff'), (.9, '#ffffff')])); [setattr(q.inputs[2], 'default_value', .5) for q in m.nt.nodes if q.type == 'MATH']
    o = plate(spl2([(0, 1.15), (.42, .8), (.55, .2), (.42, -.4), (.1, -.72), (-.12, -.72), (-.46, -.3), (-.5, .3), (-.3, .85)]), .16, .07); give(o, m.m, 'f'); give(tube(spline([(.02, -.1, .85), (-.02, -.12, .1), (.0, -.08, -.6), (.1, 0, -1.2)], 8), .06, seg=12), WHITE(), 'q'); turnall((0, 32, 0))
def spl2(p): return [(q[0], q[1]) for q in spline([(x, y, 0) for x, y in p], 6, True)]
@art('flag', 2.7, 8)
def _(): give(tube([(-.7, 0, -1.15), (-.7, 0, 1.1)], .09, seg=14), WHITE(), 'p'); give(ball(.17, (-.7, 0, 1.15), 4), GOLD(), 'k'); o = plate([(-.62, .95), (0, 1.02), (.55, .86), (1.1, .95), (.82, .45), (1.1, -.1), (.5, -.2), (0, -.06), (-.62, -.12)], .16, .06); give(o, RED(), 'f'); give(put(egg(.24, .3), (.1, -.14, .42), s=(1, .4, 1)), toy('#fff6e2'), 'e')
@art('trophy', 2.7, 12)
def _():
    g = GOLD(); c = tube([(0, 0, -.25), (0, 0, -.05), (0, 0, .35), (0, 0, .95)], lambda t: (.2 + .55 * min(1, t * 2.2) ** .5), seg=48, cap=True); give(c, g, 'c'); give(torus(.74, .09, (0, 0, .95), (90, 0, 0)), dome('#ffe67a', '#ffb000'), 'r'); give(cyl(.13, .5, (0, 0, -.5), b=.02), g, 'n'); give(box((.95, .8, .3), (0, 0, -.9), b=.09), dome('#7a4ae0', '#3a1a90'), 'b')
    for s in (-1, 1): give(turn(torus(.34, .085, (s * .82, 0, .5)), (0, 0, 0)), g, 'h%d' % s)
    give(put(egg(.26, .33), (0, -.66, .42), s=(1, .5, 1)), toy('#fff6e2'), 'e')
@art('bag', 2.7, 10, -18)
def _():
    m = dome('#ff9a2e', '#d0520c'); give(box((1.6, .9, 1.7), (0, 0, -.2), b=.38, seg=8), m, 'b'); give(box((1.16, .3, .72), (0, -.5, -.56), b=.14, seg=5), dome('#ffb84a', '#e8701a'), 'p'); give(box((1.66, .98, .5), (0, -.02, .42), b=.2, seg=6), dome('#b4562a', '#74300f'), 'f'); give(box((.3, .16, .34), (0, -.56, .2), b=.07), GOLD(), 'k'); give(torus(.24, .08, (0, 0, .78)), dome('#b4562a', '#74300f'), 'h')
@art('sell', 2.75, 30, 26)
def _(): ART['cash'][0](); turnall((0, 0, 0)); c = cyl(.62, .2, (.85, -.75, .1), (64, 0, 0), b=.07); give(c, GOLD(), 'cn')
@art('skip', 2.5, 6)
def _():
    for x in (-.55, .35): give(plate(rnd([(-.35, .82), (.65, 0), (-.35, -.82)], .16), .4, .14, c=(x, 0, 0)), WHITE(), 'k%.1f' % x)

# ---------------------------------------------------------------- upgrades
@art('up/power', 3.0, 10)
def _():
    r = dome('#ff4a4a', '#b80a2a'); give(tube([(0, 0, z) for z in np.linspace(-.75, .35, 12)], lambda t: .46 + .14 * math.sin(t * 2.6 + .3), seg=40), dome('#ffffff', '#b8c2ee'), 'b'); give(torus(.6, .08, (0, 0, .28), (90, 0, 0)), r, 'rg'); give(put(egg(.6, .82), (0, 0, .62)), spotty('#fff6e2', '#f2b98a', '#e8925c', 2.6, .13), 'egg'); give(cyl(.22, .16, (0, -.55, -.12), (90, 0, 0), b=.05), dome('#6fe0ff', '#0a80e8'), 'w'); give(torus(.24, .06, (0, -.56, -.12)), GOLD(), 'wr')
    for a in (-125, -55, 90): o = plate(rnd([(.35, .1), (.95, -.5), (.95, -1.0), (.35, -.72)], .1), .16, .06); give(put(o, rot=(0, 0, a + (0 if a < 0 else 0))), r, 'f%d' % a)
    give(cyl(.34, .22, (0, 0, -.86), r2=.42, b=.05), DARK(), 'n')
    for k, (c, s, L) in enumerate((('#ff5a10', 1, 1), ('#ffc21a', .66, .74), ('#fff6b0', .34, .5))): give(put(tube(spline([(0, 0, -.9), (.02, 0, -1.15), (-.03, 0, -1.4), (0, 0, -1.4 - .4 * L)], 6), lambda t, s=s: (.36 * s) * (1 - t) ** .7 + .01, seg=20), (0, -.3 * k, 0)), toy(c, emit=c, ek=.7, rough=.5), 'fl%d' % k)
    turnall((0, 26, 0)); [put(o, (0, 0, .18)) for o in bpy.context.scene.objects if o.type == 'MESH']
@art('up/cash', 2.9, 8)
def _():
    p = dome('#ff9ac0', '#e0447e', sss=.05); a = [ball(.82, (0, 0, -.02), 5, s=(1.08, .95, .9))]; [give(o, p, 'b') for o in a]
    for s in (-1, 1): give(cyl(.19, .4, (s * .42, -.25, -.78), b=.08), p, 'l%d' % s); give(put(plate(rnd([(-.22, 0), (0, .42), (.22, 0)], .1), .18, .07), (s * .48, -.35, .58), (0, s * 18, 0)), dome('#ff7aa8', '#d03a70'), 'e%d' % s)
    give(cyl(.3, .28, (0, -.84, -.05), (90, 0, 0), b=.08), dome('#ffb4d0', '#f06a9c'), 'sn')
    for s in (-1, 1): give(ball(.06, (s * .1, -1.0, -.05), 3, s=(.8, .5, 1.3)), toy('#8a2050'), '')
    eyes(0, -.76, .24, .1, .38); give(box((.5, .14, .07), (0, -.1, .74), b=.03), toy('#7a1a48'), 'slot'); c = cyl(.42, .13, rot=(90, 0, 0), b=.045); give(put(c, (.02, -.1, 1.02), (0, 0, 24)), GOLD(), 'coin'); c = cyl(.36, .12, rot=(90, 0, 0), b=.045); give(put(c, (.92, -.6, -.68), (0, 0, -30)), GOLD(), 'c2'); c = cyl(.3, .12, rot=(90, 0, 0), b=.045); give(put(c, (-1.0, -.5, -.76), (0, 0, 24)), GOLD(), 'c3')
@art('up/luck', 2.8, 6)
def _(): clover_(dome('#6cff3e', '#0a9a3a', rough=.14), 1.02, (0, 0, .14)); turnall((0, 10, 0)); [give(put(plate(rnd(starpts(.3, .42, 4), .03), .14, .05), (x, -.6, z), (0, a, 0), s), GOLD(), 'k%.1f' % x) for x, z, a, s in ((-1.05, .92, 10, 1), (1.08, -.5, -12, .8), (1.0, 1.05, 0, .6))]
@art('up/auto', 3.05, 12, 0)
def _():
    ringarrow(1.12, 158, 32, .15, dome('#7dff5a', '#12a83a'), 'a', 2.0, .5); ringarrow(1.12, -22, -148, .15, dome('#7dff5a', '#12a83a'), 'b', 2.0, .5); n = [o.name for o in bpy.context.scene.objects]
    give(cyl(.1, 1.75, (0, -.3, 0), (0, 90, 0), b=.03), STEEL(), 'rod')
    for s in (-1, 1): give(cyl(.56, .22, (s * .5, -.3, 0), (0, 90, 0), b=.07), DARK(), 'p%d' % s); give(cyl(.4, .18, (s * .71, -.3, 0), (0, 90, 0), b=.06), dome('#ffb81c', '#e06a00'), 'q%d' % s)
    [turn(o, (0, -20, 22)) for o in bpy.context.scene.objects if o.type == 'MESH' and o.name not in n]
def eggs(L):
    for i, (x, y, z, s, a, c) in enumerate(L): give(put(egg(.62 * s, .8 * s), (x, y, z), (0, a, 0)), spotty(*c, 2.6, .13, i * 3.1), 'e%d' % i)
E1, E2, E3 = ('#fff6e2', '#f2b98a', '#e8925c'), ('#b8f0ff', '#3a9af0', '#ffffff'), ('#ffd0ea', '#e85ab0', '#ffffff')
@art('up/double', 2.75, 6)
def _(): eggs([(.44, .3, .16, 1.12, 14, E2), (-.4, -.4, -.12, 1.16, -10, E1)])
@art('up/triple', 2.85, 6)
def _(): eggs([(-.72, .3, .12, 1.0, -18, E2), (.72, .3, .12, 1.0, 18, E3), (0, -.5, -.14, 1.2, 0, E1)])

# ---------------------------------------------------------------- the 12 landmarks
def tower(x, y, w, h, c, l, z0=-1.0, win='#ffe98a', d=None, n=3):
    d = d or w; give(box((w, d, h), (x, y, z0 + h / 2), b=.05), dome(c, l, rough=.25), 't%.2f%.2f' % (x, y)); cols = 2 if w < .5 else 3
    for i in range(int(h / .3) - 1):
        for j in range(cols):
            if (i * 5 + j * 3 + int(x * 10)) % 4: give(box((w / cols * .55, .05, .15), (x - w / 2 + w / cols * (j + .5), y - d / 2, z0 + h - .28 - i * .3), b=.015, seg=2), toy(win, emit=win, ek=.35), '')
@art('land/0', 2.75, 14, 16)
def _():
    g = ball(1.2, (0, 0, -1.16), 5, s=(1.02, .8, .3)); give(g, dome('#6ce83a', '#159a2e', rough=.5), 'g'); tower(-.62, .1, .5, 1.25, '#ff7ac0', '#c02a8a'); tower(.62, .1, .48, 1.45, '#ffb43a', '#e0660c'); tower(.02, .2, .56, 2.05, '#5ab8ff', '#1a4ae0'); give(tube([(.02, .2, 1.05), (.02, .2, 1.4)], .035, seg=8), STEEL(), 'an'); give(ball(.07, (.02, .2, 1.42), 3), RED(), 'an2'); tower(-.24, -.45, .4, .85, '#b07aff', '#5a1ad0'); tower(.36, -.45, .4, .7, '#5af0d0', '#0a9a8a')
def puff(L, mt, g): return give(melt([ball(r, (x, y, z), 3) for x, y, z, r in L], .045, 4), mt, g)
@art('land/1', 2.75, 6)
def _(): puff([(-.72, 0, -.3, .42), (-.25, 0, .02, .56), (.35, 0, .1, .52), (.82, 0, -.24, .4), (.0, 0, -.38, .5), (.45, 0, -.4, .42), (-.4, 0, -.42, .42)], dome('#ffffff', '#8ab8ff', rough=.6, coat=.1), 'c'); give(tube([(.1, .2, .3), (.1, .2, 1.0)], .16, seg=20, cap=False), dome('#ffe8f4', '#e08ac0'), 'tw'); give(cyl(.26, .46, (.1, .2, 1.12), r2=.01), dome('#ff7ab8', '#c02a80'), 'rf')
@art('land/2', 2.8, 4)
def _():
    m = Mat(rough=.25, coat=.8); a = m.math('ARCTAN2', m.sep(m.P(), 1), m.sep(m.P(), 0)); w = m.math('SINE', m.math('MULTIPLY', a, 6)); m.to('Base Color', m.ramp(w, [(.45, '#ff4a6a'), (.55, '#fff4d0')])); give(put(egg(.8, .92, -.24), (0, 0, .34)), m.m, 'b'); give(torus(.42, .06, (0, 0, -.5), (90, 0, 0)), GOLD(), 'r')
    for x in (-.24, .24): give(tube([(x * 1.3, -.1, -.5), (x, -.1, -.92)], .03, seg=8), WHITE(), 'l%.1f' % x)
    give(box((.6, .5, .38), (0, 0, -1.08), b=.1), dome('#d08a4a', '#8a4a1c'), 'k'); puff([(-.95, .3, -.5, .22), (-.68, .3, -.42, .28), (-.42, .3, -.55, .2)], dome('#ffffff', '#9ac4ff', rough=.6, coat=.1), 'c'); puff([(.62, .3, .82, .18), (.88, .3, .86, .24), (1.08, .3, .76, .17)], dome('#ffffff', '#9ac4ff', rough=.6, coat=.1), 'c2')
@art('land/3', 2.9, 10, 14)
def _():
    give(box((.62, .62, .82), b=.12), dome('#ffc83a', '#e07a00'), 'b'); give(box((.68, .68, .2), (0, 0, .12), b=.05), WHITE(), 'b2'); give(tube([(-1.0, 0, 0), (1.0, 0, 0)], .06, seg=10), STEEL(), 'rod')
    for s in (-1, 1):
        for k in (0, 1): give(box((.42, .1, .84), (s * (.62 + k * .46), 0, 0), b=.04), dome('#4a9aff', '#0a2fc0', rough=.12), 'p%d%d' % (s, k)); [give(box((.4, .03, .03), (s * (.62 + k * .46), -.06, z), b=.01, seg=1), toy('#c8e4ff'), '') for z in (-.2, .2)]
    d = ball(.42, sub=5); [setattr(v.co, 'z', max(v.co.z, -.02) * .5 if v.co.z > -.02 else v.co.z * .5) for v in d.data.vertices]; give(put(d, (0, -.2, .78), (200, 0, 0)), dome('#ffffff', '#b0bce8'), 'd'); give(tube([(0, -.1, .4), (0, -.16, .78)], .06, seg=8), STEEL(), 'st'); give(ball(.09, (0, -.4, 1.0), 3), RED(), 'k'); turnall((0, -30, 0))
@art('land/4', 2.6, 4)
def _():
    m = dome('#ffffff', '#a4aede', rough=.6, coat=.15); o = ball(1.0, sub=6); cr = [((-.42, -.8, .35), .26), ((.35, -.88, -.28), .32), ((.42, -.75, .55), .18), ((-.5, -.75, -.5), .2), ((-.02, -.98, .08), .13), ((.78, -.55, .1), .17), ((-.85, -.4, -.05), .17), ((.05, -.78, -.72), .16)]
    for v in o.data.vertices:
        for p, r in cr:
            q = Vector(p).normalized(); d = (v.co.normalized() - q).length / r
            if d < 1.35: k = -.09 * max(0, 1 - d * d) + .03 * math.exp(-((d - 1.05) / .16) ** 2); v.co += v.co.normalized() * k * (r / .26) ** .5
    o.data.update(); give(o, m, 'm'); give(tube([(.28, -.3, .8), (.42, -.3, 1.28)], .04, seg=8), STEEL(), 'p'); give(put(plate([(0, 0), (.5, -.08), (.4, .16), (.5, .38), (0, .34)], .06, .02), (.36, -.32, .98), (0, 14, 0)), RED(), 'f')
@art('land/5', 2.6, 6)
def _():
    m = Mat(rough=.45, coat=.4); n = m.math('ADD', m.math('MULTIPLY', m.sep(m.warp(m.P(), 1.6, .5), 2), .9), .5); m.to('Base Color', m.ramp(n, [(.1, '#a02414'), (.35, '#e8502a'), (.5, '#ff8a4a'), (.62, '#d83c1c'), (.9, '#ffb070')])); give(ball(.98, (0, 0, -.14), 6), m.m, 'p')
    v = tube([(0, 0, 0), (0, 0, .2), (0, 0, .5)], lambda t: .56 - .34 * t, seg=24, cap=False); give(put(v, (-.12, -.25, .62)), dome('#c0381c', '#6a140c', rough=.6), 'v'); give(torus(.2, .06, (-.12, -.25, 1.12), (90, 0, 0)), dome('#e05a30', '#8a200c'), 'vr'); give(puff([(-.12, -.2, 1.2, .17), (.02, -.2, 1.32, .13), (-.24, -.2, 1.34, .1)], toy('#ffb81c', emit='#ff8a10', ek=.8), 'l'), toy('#ffb81c', emit='#ff8a10', ek=.8), 'l')
    give(ball(.14, (-.98, -.3, .52), 4), dome('#ffd0a0', '#c07a50'), 'mm')
def rock(c, r, seed, mt, g): o = ball(r, sub=4); P = np.array([v.co for v in o.data.vertices]); rs = np.random.RandomState(seed); D = rs.randn(9, 3); D /= np.linalg.norm(D, axis=1)[:, None]; k = np.ones(len(P)); 
def _rock(c, r, seed, mt, g, flat=True):
    o = ball(1, sub=5); rs = np.random.RandomState(seed); D = rs.randn(16, 3); D /= np.linalg.norm(D, axis=1)[:, None]; h = rs.uniform(.72, .95, 16); P = np.array([v.co for v in o.data.vertices]); d = P @ D.T; k = np.min(np.where(d > .05, h / np.maximum(d, .05), 9), 1); P = P * np.minimum(k, 1.0)[:, None] * r * np.array([1.15, 1, .95]); o.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); o.data.update(); return give(put(o, c), mt, g)
@art('land/6', 2.7, 6)
def _():
    m = lambda: dome('#d8a878', '#6a3f5a', rough=.6, coat=.2); _rock((-.1, 0, -.06), .92, 3, m(), 'a'); _rock((.92, -.3, .78), .36, 5, m(), 'b'); _rock((-.98, -.3, -.78), .3, 8, m(), 'c'); _rock((1.0, -.2, -.72), .24, 11, m(), 'd')
    for x, z, r in ((-.4, .25, .17), (.25, -.3, .2), (.22, .42, .11)): give(torus(r, .05, (x, -.86, z), (0, 0, 0)), dome('#8a5a5a', '#4a2a44'), ''); give(ball(r, (x, -.8, z), 3, s=(1, .3, 1)), toy('#5a3550', rough=.7, coat=0), '')
    for x, z, a in ((-.5, -.42, 20), (.55, .1, -20)): give(spike(Vector((x, -.75, z)), Vector((a / 60, -.6, .5)), .1, .4), toy('#5af0ff', emit='#1fc0ff', ek=.3), 'g%.1f' % x)
@art('land/7', 3.1, 6)
def _():
    m = Mat(rough=.25, coat=.8); w = m.wave(m.map(m.warp(m.P(), 2, .1), rot=(0, 20, 0)), 1.15, .6, dr='Z'); m.to('Base Color', m.ramp(w, [(.15, '#e08a2a'), (.4, '#ffd27a'), (.65, '#fff0c0'), (.9, '#f0a04a')])); give(ball(.8, sub=6), m.m, 'p')
    for R, r, c in ((1.16, .13, '#ffe08a'), (1.43, .1, '#c08aff')): o = tube([(math.cos(a) * R, math.sin(a) * R, 0) for a in np.linspace(0, 2 * math.pi, 97)[:-1]], r, .025, seg=12, closed=True, up=(0, 0, 1)); give(turn(o, (17, -20, 0)), dome(c, c, rough=.3), 'r%.1f' % R)
@art('land/8', 2.8, 4)
def _():
    m = Mat(rough=.5, coat=.4); s = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .55); s.node.inputs[2].default_value = .5; c = m.ramp(s, [(.1, '#5a1ad8'), (.45, '#e83ac8'), (.8, '#ffb0f0')]); m.to('Base Color', c); m.glow(c, .15); puff([(-.7, 0, -.25, .4), (-.35, 0, .2, .52), (.2, 0, .45, .5), (.62, 0, .05, .5), (.1, 0, -.3, .55), (.75, 0, -.42, .34), (-.4, 0, -.55, .38), (.25, 0, -.7, .34)], m.m, 'n')
    [give(put(plate(rnd(starpts(1, .4, 4), .06), .3, .1), (x, -.75, z), (0, 0, 0), s_), toy('#fff6b0', emit='#fff0a0', ek=.6), 's%.1f' % x) for x, z, s_ in ((-.22, .22, .3), (.42, -.08, .2), (-.55, -.4, .16), (.95, .85, .2), (-1.02, .62, .16))]
@art('land/9', 2.75, 4)
def _():
    give(plate(rnd(starpts(1.05, .6), .26, 7), .75, .3, c=(0, 0, .08)), dome('#ffec5a', '#ffae1a', emit='#ffc02a', ek=.12), 's'); eyes(0, -.42, .1, .12, .26)
    for s in (-1, 1): give(ball(.1, (s * .44, -.38, -.1), 3, s=(1.2, .4, .8)), toy('#ff8a7a'), '')
    give(torus(.13, .05, (0, -.5, -.2)), dome('#5ae0ff', '#1a90f0'), 'dm'); give(ball(.1, (0, -.52, -.2), 4, s=(1, .6, 1)), dome('#5ae0ff', '#1a90f0'), 'dm2'); puff([(-.8, -.2, -.86, .28), (-.4, -.25, -.92, .34), (.05, -.3, -.96, .34), (.5, -.25, -.92, .33), (.86, -.2, -.86, .25)], dome('#ffffff', '#a8c0ff', rough=.6, coat=.1), 'c')
@art('land/10', 3.0, 8)
def _():
    give(ball(.62, sub=6), toy('#050308', rough=.1), 'h'); m = Mat(rough=.4, coat=.2); q = m.n('VectorMath', {'operation': 'LENGTH'}, _0=m.P()).outputs[1]; c = m.ramp(m.math('MULTIPLY', q, .62), [(.42, '#fff6c0'), (.55, '#ffb01a'), (.72, '#ff4a1a'), (.9, '#a01ad0')]); m.to('Base Color', c); m.glow(c, .7); o = tube([(math.cos(a) * 1.04, math.sin(a) * 1.04, 0) for a in np.linspace(0, 2 * math.pi, 97)[:-1]], .36, .04, seg=16, closed=True, up=(0, 0, 1)); give(turn(o, (18, -16, 0)), m.m, 'd'); give(turn(torus(.66, .055), (0, 0, 0)), toy('#ffd27a', emit='#ffb84a', ek=1), '')
@art('land/11', 2.75, 10, 16)
def _():
    g = GOLD(); arch = lambda w, h: [(-w, -1.0), (-w, h - w)] + [(math.cos(a) * w, h - w + math.sin(a) * w) for a in np.linspace(math.pi, 0, 16)][1:-1] + [(w, h - w), (w, -1.0)]
    give(plate(arch(.86, 1.12), .36, .1), g, 'f'); give(plate(arch(.62, .88), .3, .02, c=(0, -.08, 0)), toy('#ffffff', emit='#eafaff', ek=1.2), 'w')
    for s in (-1, 1): d = plate([(x * .5 - .3 * 0, z) for x, z in arch(.6, .86) if (x <= .01)], .12, .03); 
    [bpy.data.objects.remove(o) for o in list(bpy.context.scene.objects) if o.type == 'MESH' and 'ink' not in o]
    for s in (-1, 1): give(turn(box((.58, .12, 1.45), (s * (.62 + .29), -.2, -.28), b=.05), (0, 0, s * -52), (s * .62, -.2, 0)), dome('#ffdf6a', '#f09a10', rough=.16, metal=.2), 'd%d' % s)
    give(box((2.1, .8, .2), (0, 0, -1.06), b=.07), dome('#b48aff', '#5a22c8'), 'st')

# ---------------------------------------------------------------- dragon eggs, one per dragon; and the six egg titles
def scales(base, low, line, **kw):
    m = Mat(**{'rough': .2, 'coat': 1, **kw}); u = m.n('TexCoord').outputs['UV']; su = m.math('MULTIPLY', m.sep(u, 0), 16); sv = m.math('MULTIPLY', m.sep(u, 1), 13); row = m.math('FLOOR', sv); off = m.math('MULTIPLY', m.math('MODULO', row, 2), .5); fx = m.math('SUBTRACT', m.math('FRACT', m.math('ADD', su, off)), .5); fy = m.math('FRACT', sv); d = m.math('SQRT', m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', fx, fx), 3.2), m.math('MULTIPLY', fy, fy)))
    z = m.math('MULTIPLY_ADD', m.sep(m.P(), 2), .45); z.node.inputs[2].default_value = .55; c = m.ramp(z, [(0, low), (.6, base)]); edge = m.ramp(d, [(.7, 0.), (.95, 1.)]); m.to('Base Color', m.mix(c, line, edge)); m.to('Normal', m.bump(m.ramp(d, [(.0, 1.), (.98, 0.)]), .9, .12)); return m
def degg(base, low, line, horn, extra=None, emit=None, **kw):
    m = scales(base, low, line, **kw); 
    if emit: m.glow(emit, .25)
    give(egg(.86, 1.06, c=(0, 0, -.12)), m.m, 'egg'); h = dome(*horn)
    for s in (-1, 1): give(tube(spline([(s * .42, -.1, .62), (s * .78, -.12, .82), (s * .95, -.14, 1.16), (s * .74, -.18, 1.4)], 8), lambda t: .19 * (1 - t) ** .8 + .015, seg=14), h, 'h%d' % s)
    if extra: extra()
def thorns(mt, n=5, L=.34, r=.1):
    for i in range(n): a = -90 + (i - (n - 1) / 2) * 0; z = .9 - i * .38; p, q = on_egg(-90, max(-.9, z), .86, 1.06); give(spike(p + Vector((0, 0, -.12)), q + Vector((0, 0, .5)), r * (1 - i * .08), L * (1 - i * .1), 5), mt, 'th%d' % i)
@art('degg/jungle', 2.9, 4)
def _():
    lf = dome('#a8f04a', '#2f9a1c')
    def ex():
        for s, a in ((-1, -58), (1, 58)): o = ball(1, sub=4, s=(.2, .06, .46)); [setattr(v.co, 'x', v.co.x * (1 - v.co.z * 1.2)) for v in o.data.vertices]; give(put(o, (s * .98, .1, .1), (0, a, 0)), lf, 'lf%d' % s)
        thorns(dome('#ffb43a', '#e0700c'), 3, .3)
    degg('#4fd83a', '#0c7a2e', '#0b5a24', ('#ffc85a', '#d0700c'), ex)
@art('degg/frost', 2.9, 4)
def _():
    ic = toy('#d8faff', rough=.08, emit='#6fd8ff', ek=.2)
    def ex(): [give(spike(Vector((x, y, z)), Vector(n), r, L), ic, 'k%.2f' % x) for x, y, z, n, r, L in ((-.2, -.15, .85, (-.3, 0, 1), .13, .55), (.14, -.2, .88, (.25, 0, 1), .15, .68), (-.86, -.1, -.2, (-1, -.1, .35), .13, .4), (.88, -.1, -.3, (1, -.1, .3), .14, .42))]
    degg('#8fe6ff', '#1a7ae8', '#ffffff', ('#ffffff', '#7ac8ff'), ex)
@art('degg/fire', 2.9, 4)
def _():
    fl = toy('#ffb01a', emit='#ff7a10', ek=.8, rough=.4)
    def ex(): [give(tube(spline([(x, 0, .72), (x * 1.2 - .04, 0, 1.0), (x * 1.1 + .06, 0, 1.2 + h * .5), (x, 0, 1.2 + h)], 6), lambda t, w=w: w * (1 - t) ** .75 + .01, seg=14), fl, 'f%.2f' % x) for x, h, w in ((-.2, .1, .16), (.04, .32, .2), (.27, .08, .14))]
    degg('#ff5a2a', '#a80a1c', '#ffc21a', ('#ffd24a', '#e07a00'), ex)
@art('degg/amethyst', 2.9, 4)
def _():
    gm = toy('#f0a8ff', rough=.06, emit='#c03aff', ek=.35)
    def ex(): [give(spike(Vector((x, y, z)), Vector(n), r, L, 4), gm, 'g%.2f' % x) for x, y, z, n, r, L in ((0, -.6, .55, (0, -.7, .6), .16, .34), (-.4, -.72, .05, (-.5, -.9, .3), .14, .28), (.42, -.72, -.05, (.5, -.9, .3), .14, .28), (0, -.8, -.45, (0, -1, 0), .15, .28))]
    degg('#b05aff', '#4a0ab8', '#e8b8ff', ('#ffb8f8', '#a02ae0'), ex)
@art('degg/void', 2.9, 4)
def _():
    sm = dome('#6a2ae8', '#1a0650', emit='#7a2aff', ek=.35)
    def ex(): [give(tube(spline([(x, 0, .74), (x * 1.5, 0, 1.0), (x * .9, 0, 1.24), (x * 1.6, 0, 1.45)], 6), lambda t: .13 * (1 - t) + .01, seg=12), sm, 'w%.2f' % x) for x in (-.14, .16)]; [give(ball(.12, (s * .28, -.78, .06), 4, s=(1.3, .4, .6)), toy('#ffffff', emit='#d88aff', ek=1.8), 'ey%d' % s) for s in (-1, 1)]
    degg('#4a2a90', '#0c0420', '#a04aff', ('#8a4aff', '#200a50'), ex)
@art('degg/rainbow', 2.9, 4)
def _():
    m = Mat(rough=.12, coat=1); z = m.math('MULTIPLY_ADD', m.sep(m.warp(m.P(), 1.2, .5), 2), .42); z.node.inputs[2].default_value = .52; m.to('Base Color', m.ramp(z, [(.08, '#c08aff'), (.28, '#7ac8ff'), (.45, '#8affc0'), (.6, '#fff08a'), (.76, '#ffb48a'), (.95, '#ff9ae0')])); give(egg(.86, 1.06, c=(0, 0, -.12)), m.m, 'egg'); h = GOLD()
    for s in (-1, 1):
        give(tube(spline([(s * .42, -.1, .62), (s * .78, -.12, .82), (s * .95, -.14, 1.16), (s * .74, -.18, 1.4)], 8), lambda t: .19 * (1 - t) ** .8 + .015, seg=14), h, 'h%d' % s)
        for k in range(3): give(put(ball(1, sub=4, s=(.42, .08, .14)), (s * (.98 + .05 * k), .15, .12 - k * .22), (0, s * (28 - k * 22) * -1, 0)), WHITE(), 'w%d%d' % (s, k))
    [give(put(plate(rnd(starpts(1, .5), .1), .3, .1), (x, -.86, zz), (12, 0, 0), .17), toy('#ffffff', emit='#ffffff', ek=.4), 's%.1f' % x) for x, zz in ((-.34, .2), (.3, .42), (.1, -.24), (-.3, -.55), (.48, -.5))]
def tegg(k):
    B = [('#fff6e2', '#f2b98a', '#e8925c'), ('#b8ff8a', '#2fb82e', '#ffffff'), ('#8af0ff', '#1a80f0', '#ffffff'), ('#e0a8ff', '#8a2af0', '#ffe24a'), ('#ffb0d0', '#ff2a6a', '#ffe24a'), ('#fff0a0', '#ff9a0a', '#ffffff')][k]
    if k < 5: give(turn(egg(.94, 1.17), (0, -9, 0)), spotty(*B, 2.0 + .12 * k, .16 + .01 * k, k * 2.3), 'e')
    else: m = Mat(rough=.1, coat=1); z = m.math('MULTIPLY_ADD', m.sep(m.warp(m.P(), 1.2, .6), 2), .4); z.node.inputs[2].default_value = .5; c = m.ramp(z, [(.05, '#a03aff'), (.24, '#2fa8ff'), (.42, '#3ae87a'), (.58, '#ffe62a'), (.74, '#ff8a2a'), (.92, '#ff3a8a')]); m.to('Base Color', c); m.glow(c, .15); give(turn(egg(.94, 1.17), (0, -9, 0)), m.m, 'e')
    if k: clover_(dome('#5ef03e', '#089a3a', rough=.16) if k in (0, 2, 3, 4, 5) else dome('#fff27a', '#f0a000'), .4 + .03 * k, (-.05, -1.05, -.06), 'c', False)
for _k in range(6): ART['tegg/%d' % _k] = ((lambda k=_k: tegg(k)), dict(scale=2.75, tilt=6, pan=0))

# ---------------------------------------------------------------- the 12 weights: stand-ins until ui-shots.mjs renders the real models
def weight(head, rod=None, grip=None, x=.98):
    give(cyl(.13, 2.3, rot=(0, 90, 0), b=.04), rod or STEEL(), 'rod'); give(cyl(.18, .62, rot=(0, 90, 0), b=.05), grip or DARK(), 'grip')
    for s in (-1, 1): head(s, s * x)
    turnall((0, -16, 0))
def W(name): return art('bar/%d' % name, 3.55, 14, 24)
@W(0)
def _():
    def h(s, x): m = Mat(rough=.55, coat=.3); m.to('Base Color', m.ramp(m.noise(m.map(m.P(), (.6, 6, 6)), 2, 4), [(.35, '#7a3f1a'), (.65, '#b8682e')])); give(cyl(.68, .78, (x, 0, 0), (0, 90, 0), b=.08), m.m, 'l%d' % s); r = Mat(rough=.5, coat=.3); q = r.n('VectorMath', {'operation': 'LENGTH'}, _0=r.map(r.P(), (0, 1, 1))).outputs[1]; r.to('Base Color', r.ramp(r.math('FRACT', r.math('MULTIPLY', q, 5)), [(.2, '#ffe2ac'), (.8, '#e8b06a')])); give(cyl(.56, .82, (x, 0, 0), (0, 90, 0), b=.03), r.m, 'e%d' % s); give(torus(.7, .07, (x, 0, 0), (0, 0, 90)), STEEL(), 'b%d' % s)
    weight(h, dome('#c08040', '#6a3a18'), dome('#5a3a28', '#2a1810'))
@W(1)
def _(): weight(lambda s, x: (_rock((x, 0, 0), .76, 4 + s, dome('#c0c8e0', '#5a6090', rough=.6, coat=.2), 'r%d' % s), give(torus(.76, .07, (x, 0, 0), (0, 0, 90)), dome('#e8c890', '#a07a40', rough=.7), 'rp%d' % s)), dome('#c08040', '#6a3a18'), dome('#e8c890', '#a07a40', rough=.7))
@W(2)
def _(): weight(lambda s, x: [give(cyl(r, .24, (s * (.72 + i * .25), 0, 0), (0, 90, 0), b=.07), dome(*c), 'p%d%d' % (s, i)) for i, (r, c) in enumerate(((.84, ('#6a7090', '#2a2c4c')), (.7, ('#ff5a4a', '#a81a2a')), (.52, ('#6a7090', '#2a2c4c'))))])
def tread(s, x, R=.62, r=.3): give(torus(R, r, (x, 0, 0), (0, 0, 90)), dome('#4a4c66', '#16172a', rough=.55), 'ty%d' % s); [give(turn(box((.62, .2, .13), (x, 0, R + r - .02), b=.04), (a, 0, 0), (x, 0, 0)), dome('#5a5c78', '#1c1d34', rough=.5), 'k%d%d' % (s, a)) for a in range(0, 360, 30)]; give(cyl(.42, .4, (x, 0, 0), (0, 90, 0), b=.08), dome('#ffcf2e', '#e88a00'), 'hub%d' % s); give(cyl(.18, .5, (x, 0, 0), (0, 90, 0), b=.05), STEEL(), 'hb%d' % s)
@W(3)
def _(): weight(tread)
@W(4)
def _(): weight(lambda s, x: [give(cyl(r, .24, (s * (.72 + i * .25), 0, 0), (0, 90, 0), b=.08), dome('#ffdc3a', '#f08a00', metal=.35, rough=.14), 'p%d%d' % (s, i)) for i, r in enumerate((.86, .72, .52))] and give(ball(.2, (s * 1.36, 0, 0), 4), RED(), 'g%d' % s), dome('#ffdc3a', '#f08a00', metal=.35), RED())
@W(5)
def _():
    def h(s, x):
        m = toy('#7af0ff', rough=.05, emit='#2ab8ff', ek=.3); o = ball(.66, (x, 0, 0), 1); smooth(o, False); give(o, m, 'c%d' % s)
        for i in range(7): a = i * 51; give(spike(Vector((x, 0, 0)) + Vector((s * .1, math.cos(rad(a)) * .45, math.sin(rad(a)) * .45)), Vector((s * .35, math.cos(rad(a)), math.sin(rad(a)))), .17, .62), m, 's%d%d' % (s, i))
    weight(h, dome('#ffffff', '#8ab8ff'), dome('#c08aff', '#5a1ad0'))
def crack(base, glow, k=1.6, sc=1.5): m = Mat(base, rough=.5, coat=.3); e = m.vor(m.warp(m.P(), 2, .25), sc, 'DISTANCE_TO_EDGE'); g = m.ramp(e, [(0, 1.), (.05, 1.), (.11, 0.)]); m.to('Emission Color', glow); m.to('Emission Strength', m.math('MULTIPLY', g, k)); return m.m
@W(6)
def _(): weight(lambda s, x: _rock((x, 0, 0), .84, 7 + s, crack('#3a1a20', '#ff7a14', 1.7), 'r%d' % s), dome('#7a4a4a', '#2a1420'), crack('#3a1a20', '#ffb01a', 1))
def zap(mt, c, s=1, rot=0, g='z'): return give(put(plate([(.12, 1.0), (-.55, -.12), (-.1, -.12), (-.35, -1.0), (.55, .22), (.08, .22), (.5, 1.0)], .3, .08), c, (0, rot, 0), s), mt, g)
@W(7)
def _():
    y = toy('#ffe21a', emit='#ffc400', ek=.45)
    def h(s, x): give(cyl(.76, .62, (x, 0, 0), (0, 90, 0), b=.12), dome('#6a5aff', '#1e1278', rough=.2), 'd%d' % s); give(torus(.77, .08, (x - .22, 0, 0), (0, 0, 90)), y, 'r%d' % s); give(torus(.77, .08, (x + .22, 0, 0), (0, 0, 90)), y, 'q%d' % s); zap(y, (x, -.82, 0), .5, 0, 'z%d' % s)
    weight(h, STEEL(), dome('#ffe21a', '#e09000'))
@W(8)
def _():
    def h(s, x):
        o = ball(.8, sub=5); cr = [((-.3, -.8, .4), .3), ((.4, -.85, -.2), .34), ((.3, -.7, .65), .2), ((-.5, -.7, -.5), .24), ((.9, -.2, .3), .3), ((-.9, -.3, .1), .28), ((.9, .1, -.4), .3)]
        for v in o.data.vertices:
            for p, r in cr:
                d = (v.co.normalized() - Vector(p).normalized()).length / r
                if d < 1.4: v.co += v.co.normalized() * (-.09 * max(0, 1 - d * d) + .03 * math.exp(-((d - 1.05) / .16) ** 2))
        o.data.update(); give(put(o, (x, 0, 0)), dome('#ffffff', '#98a2dc', rough=.6, coat=.1), 'm%d' % s)
    weight(h, STEEL(), dome('#5a62a0', '#22264e'))
@W(9)
def _():
    def h(s, x):
        m = Mat(rough=.2, coat=.9); n = m.noise(m.map(m.P(), loc=(s, 0, 0)), 1.7, 4); m.to('Base Color', m.ramp(n, [(.44, '#1a6af0'), (.5, '#2fa8ff'), (.52, '#ffe08a'), (.55, '#5ad83a'), (.7, '#169a3a')])); give(ball(.74, (x, 0, 0), 5), m.m, 'p%d' % s); o = tube([(math.cos(a) * 1.02, math.sin(a) * 1.02, 0) for a in np.linspace(0, 2 * math.pi, 73)[:-1]], .13, .03, seg=10, closed=True, up=(0, 0, 1)); give(put(o, (x, 0, 0), (16, 24, 0)), dome('#ffd27a', '#ff8a5a'), 'r%d' % s)
    weight(h, STEEL(), dome('#ffffff', '#8ab8ff'))
@W(10)
def _(): weight(lambda s, x: give(plate(rnd(starpts(.98, .58), .2, 6), .62, .24, c=(x, 0, .02)), dome('#ffe94a', '#ff9a0a', emit='#ffb01a', ek=.3), 's%d' % s), dome('#ffffff', '#ffb0f0'), dome('#ff7ad8', '#a01ac0'))
@W(11)
def _():
    def h(s, x):
        give(ball(.62, (x, 0, 0), 5), toy('#060310', rough=.1), 'h%d' % s); m = Mat(rough=.4, coat=.2); q = m.n('VectorMath', {'operation': 'LENGTH'}, _0=m.map(m.P(), loc=(0, 0, 0))).outputs[1]; c = m.ramp(m.noise(m.P(), 2, 3), [(.35, '#ff3ac0'), (.5, '#ff9a2a'), (.65, '#ffe67a')]); m.to('Base Color', c); m.glow(c, .6); o = tube([(math.cos(a) * .92, math.sin(a) * .92, 0) for a in np.linspace(0, 2 * math.pi, 73)[:-1]], .24, .035, seg=12, closed=True, up=(0, 0, 1)); give(put(o, (x, 0, 0), (18, 14, 0)), m.m, 'r%d' % s); give(torus(.65, .05, (x, 0, 0)), toy('#e0a8ff', emit='#b04aff', ek=1), '')
    weight(h, dome('#8a5aff', '#2a0a70'), dome('#ff7ad8', '#7a1ab0'))

# ---------------------------------------------------------------- dragon portraits for the Index: one head, three builds, sixteen skins
def skin(top, low, line=None, sc=5.5, k=.35, **kw):
    """scaly hide: colour by the way it faces, small plates pressed in"""
    m = Mat(**{'rough': .2, 'coat': 1, **kw}); z = m.math('MULTIPLY_ADD', m.sep(m.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; c = m.ramp(z, [(.1, low), (.62, top)]); d = m.vor(m.map(m.P(), (1, 1, 1.25)), sc, 'DISTANCE_TO_EDGE', rnd=.55); e = m.ramp(d, [(.0, 1.), (.1, 0.)])
    if line: c = m.mix(c, line, m.math('MULTIPLY', e, .75))
    m.to('Base Color', c); m.to('Normal', m.bump(m.ramp(d, [(0, 0.), (.16, 1.)]), k, .06)); return m
def dhead(hide, belly, horn, eye='#ffd21a', build='long', horns=True, ears=None, spikes=None, neck=True, extra=None, teeth=True, pupil='#140a28', glow=0, whisk=None, turnz=-38):
    H = hide.m if isinstance(hide, Mat) else hide; W = {'long': (1.0, .32, .8), 'serp': (1.16, .26, .72), 'wyv': (.74, .42, 1.0)}[build]; sx, sr, jk = W
    b = [ball(.54, (-.02, 0, .32), 4, s=(1.1, .98, .92)), ball(.42, (.36 * sx + .02, 0, .22), 4, s=(1.1, .92, .8)), ball(sr + .04, (.72 * sx + .06, 0, .14), 4, s=(1.1, 1.02, .8)), ball(sr, (1.0 * sx + .1, 0, .12), 4, s=(.95, 1.08, .82))]
    for s in (-1, 1): b += [ball(.2, (.3, s * .33, .62), 3, s=(1.5, .75, .7)), ball(.12, (1.12 * sx + .1, s * .17, .3), 3, s=(1.1, 1, 1)), ball(.3, (.02, s * .36, .12), 3, s=(1, .7, 1))]
    if neck:
        N = [(-.08, 0, .2), (-.36, 0, -.06), (-.42, 0, -.4), (-.26, 0, -.74)] if build != 'serp' else [(-.08, 0, .2), (-.48, 0, .06), (-.6, 0, -.3), (-.3, 0, -.6), (-.1, 0, -.86)]; NP = spline(N, 8); b.append(tube(NP, lambda t: .4 + .06 * t, seg=24))
    give(melt(b, .035, 5), H, 'head')
    J = give(melt([ball(.3 * jk + .06, (.12, 0, -.2), 4, s=(1.1, 1.1, .7)), ball(.22 * jk + .08, (.5 * sx, 0, -.31), 4, s=(1.5, 1.12, .6)), ball(.18 * jk + .08, (.86 * sx + .02, 0, -.33), 4, s=(1.1, 1.12, .62))], .035, 4), belly, 'jaw')
    give(ball(.3, (.45 * sx, 0, -.06), 4, s=(1.7, .95, .42)), toy('#a01038', rough=.3), ''); give(ball(.17, (.62 * sx, 0, -.17), 4, s=(1.9, .95, .4)), toy('#ff5a7a', rough=.2), '')
    if neck: # front plates
        for i in range(4): t = .4 + i * .19; p = np.array(NP[int(t * (len(NP) - 1))]); q = np.array(NP[min(len(NP) - 1, int(t * (len(NP) - 1)) + 1)]); T = (q - p) / (np.linalg.norm(q - p) + 1e-6); F = np.array([-T[2], 0, T[0]]); F = F * np.sign(F[0] + 1e-6); o = ball(1, sub=4, s=(.2, .36, .13)); put(o, tuple(p + F * (.33 + .1 * t)), (0, 90 - math.degrees(math.atan2(-F[2], F[0])) - 90, 0)); give(o, belly, 'pl%d' % i)
    for s in (-1, 1):
        give(ball(.27, (.34, s * .34, .42), 5, s=(1, .62, 1.05)), toy(eye, rough=.08, **(dict(emit=eye, ek=glow) if glow else {})), 'ey%d' % s); give(ball(.14, (.42, s * .47, .41), 4, s=(.66, .4, 1.3)), toy(pupil, rough=.08), ''); give(ball(.065, (.36, s * .53, .54), 3), toy('#ffffff', emit='#ffffff', ek=1.2), '')
        o = ball(.29, (.32, s * .33, .6), 4, s=(1.12, .72, .5)); turn(o, (0, 14, 0), (.32, s * .33, .6)); give(o, H, 'head')
        give(ball(.045, (1.2 * sx + .12, s * .17, .3), 3, s=(.6, 1, 1)), toy('#1a0a20'), '')
        if teeth:
            for i, x in enumerate((.42, .68, .94)): give(cyl(.055, .2 if i < 2 else .26, (x * sx + .08, s * (sr * .95 - .02 * i), -.13), (180, 0, 0), r2=.006, seg=12), WHITE(), ''); 
            for i, x in enumerate((.55, .84)): give(cyl(.05, .17, (x * sx + .02, s * (sr * .82), -.14), r2=.006, seg=12), WHITE(), '')
        if horns:
            q = horns if callable(horns) else None
            if q: q(s)
            else:
                P = [(-.12, s * .3, .66), (-.42, s * .42, .98), (-.86, s * .52, 1.1), (-1.18, s * .56, 1.42)] if build != 'wyv' else [(-.05, s * .34, .66), (-.2, s * .56, .95), (-.12, s * .66, 1.28), (.12, s * .62, 1.46)]; r0 = .17 if build != 'serp' else .11
                give(tube(spline(P, 8), lambda t: r0 * (1 - t) ** .8 + .012, seg=14, shape=lambda a, t: 1 + .07 * math.sin(t * 44)), horn, 'hn%d' % s)
        if ears: ears(s)
        if whisk: give(tube(spline([(1.1 * sx, s * .26, .14), (1.12 * sx, s * .62, .2), (.7, s * .92, -.12), (.5, s * 1.0, -.5), (.72, s * 1.02, -.72)], 8), lambda t: .07 * (1 - .7 * t), seg=10), whisk, 'wh%d' % s)
    if spikes and neck:
        for i in range(5): t = .02 + i * .19; j = int(t * (len(NP) - 1)); p = np.array(NP[j]); q = np.array(NP[j + 1]); T = (q - p) / (np.linalg.norm(q - p) + 1e-6); F = np.array([T[2], 0, -T[0]]); F = F * -np.sign(F[0] + 1e-6); spikes(i, Vector(tuple(p + F * (.36 + .06 * t))), Vector(tuple(F)) + Vector((0, 0, .5)))
    if extra: extra()
    turnall((0, 0, turnz))
def ear(mt, L=.62, n=4, w=.8, z0=.12, g='ea'):
    """a fan of webbing behind the cheek"""
    def f(s):
        pts = [(0, -.12)]; k = 2 * n + 1
        for i in range(k): a = math.radians(205 - i * (105 / (k - 1))); r = L * (1 if i % 2 == 0 else .74) * (.82 + .3 * math.sin(i / (k - 1) * math.pi)); pts.append((math.cos(a) * r, math.sin(a) * r * w))
        o = plate(rnd(pts, .06, 3), .1, .03); put(o, (0, 0, 0), (0, 0, s * -30)); give(put(o, (-.02, s * .34, z0)), mt, g + str(s))
    return f
def cone_spikes(mt, r=.1, L=.42, seg=16): return lambda i, p, n: give(spike(p, n, r * (1 - i * .08), L * (1 - .08 * i), seg), mt, 'sp%d' % i)
def D(key): return art('dragon/' + key, 2.9, 10)
@D('jungle')
def _():
    lf = dome('#b8f552', '#3aa81e'); 
    def leafear(s): 
        for j, a in enumerate((-10, 28)): o = ball(1, sub=4, s=(.42, .05, .2)); [setattr(v.co, 'z', v.co.z * (1 + v.co.x * 1.1)) for v in o.data.vertices]; put(o, (-.42, 0, 0)); put(o, rot=(0, a, 0)); put(o, rot=(0, 0, s * -34)); give(put(o, (-.1, s * .46, .2)), lf, 'le%d%d' % (s, j))
    dhead(skin('#3fd634', '#0a7a34', '#0b5a28'), dome('#fff07a', '#e0a01a'), dome('#ffc84a', '#d8700a'), '#ffd21a', ears=leafear, spikes=cone_spikes(dome('#ffb02a', '#e0660a')))
@D('frost')
def _():
    ic = toy('#dcfbff', rough=.06, emit='#5cc8ff', ek=.28)
    def ch(s): [give(spike(Vector((-.14 - .1 * i, s * (.3 + .08 * i), .62 - .12 * i)), Vector((-.8 - .1 * i, s * .35, .75 - .3 * i)), .15 - .02 * i, 1.0 - .24 * i, 6), ic, 'ch%d%d' % (s, i)) for i in range(3)]
    dhead(skin('#58c4ff', '#0f56d8', '#1450c0'), dome('#ffffff', '#9fd4ff'), ic, '#3df6ff', horns=ch, ears=ear(toy('#c8f4ff', rough=.1, emit='#3aa8ff', ek=.2), .5, 3), spikes=cone_spikes(ic, .12, .5, 6))
@D('ocean')
def _():
    fin = zcol([(.2, '#ff7a5a'), (.6, '#ffc04a'), (.95, '#fff0a0')], rough=.2)
    def fr(i, p, n): o = ball(1, sub=4, s=(.2, .04, .44)); [setattr(v.co, 'x', v.co.x * (1.1 - v.co.z * .6)) for v in o.data.vertices]; o.data.transform(Matrix.Translation(p) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4()); give(o, fin, 'fr%d' % i)
    dhead(skin('#1fe0d0', '#0458a8', '#046a90'), dome('#eafff4', '#7adcc8'), dome('#ff9a72', '#e0402a'), '#ffe23a', build='serp', ears=ear(fin, .72, 5, 1.0), spikes=fr, whisk=dome('#ffb04a', '#f0601a'))
@D('fire')
def _():
    def flame(p, h, w, g, bend=-.3): give(tube(spline([p, (p[0] + bend * .5, p[1], p[2] + h * .45), (p[0] + bend * .5, p[1] * 1.1, p[2] + h * .75), (p[0] + bend * 1.3, p[1] * 1.1, p[2] + h)], 7), lambda t: w * (1 - t) ** .7 + .012, seg=14), zcol([(.3, '#ff3a0a'), (.62, '#ff8a10'), (.95, '#ffe84a')], .42, .35, emit='#ff6a00', ek=.45, rough=.35), g)
    def ex(): [flame((x, y, z), h, w, 'fl%d' % i, b) for i, (x, y, z, h, w, b) in enumerate(((-.1, 0, .72, .75, .24, -.4), (-.36, .14, .52, .7, .22, -.55), (-.36, -.18, .5, .66, .2, -.5), (-.62, 0, .12, .62, .22, -.55), (-.74, 0, -.32, .5, .2, -.5)))]
    dhead(skin('#ff3a24', '#a0061e', '#8a0818'), dome('#ffd84a', '#f08a10'), dome('#ffe08a', '#e08a10'), '#fff23a', extra=ex, glow=.4)
@D('sand')
def _():
    hd = zcol([(.1, '#c06a14'), (.5, '#ffc24a'), (.9, '#fff0b0')], rough=.3)
    def ex():
        o = ball(1, sub=5, s=(.16, 1.02, .98)); [setattr(v.co, 'x', v.co.x - .25 * v.co.y ** 2 * (1 if 1 else 0)) for v in o.data.vertices]; give(put(o, (-.32, 0, .1)), hd, 'hood')
        for s in (-1, 1): give(put(ball(1, sub=4, s=(.05, .2, .28)), (-.18, s * .66, .3), (0, 0, s * 26)), dome('#1fb8c8', '#0a6a90'), 'sp%d' % s); give(put(ball(1, sub=4, s=(.05, .1, .15)), (-.12, s * .68, .3), (0, 0, s * 26)), dome('#ffe45a', '#f0a010'), 'sq%d' % s)
    dhead(skin('#ffc642', '#c06a10', '#a0580e'), dome('#fff4d0', '#e8b870'), dome('#8a5a3a', '#4a2a1c'), '#3df0d8', build='wyv', horns=False, extra=ex)
@D('stone')
def _():
    r = Mat('#8f9ab4', rough=.6, coat=.2); n = r.noise(r.P(), 3.2, 5); z = r.sep(r.n('NewGeometry').outputs['Normal'], 2); ms = r.math('MULTIPLY', r.ramp(z, [(.35, 0.), (.6, 1.)]), r.ramp(r.noise(r.P(), 2.4, 3), [(.42, 0.), (.5, 1.)])); r.to('Base Color', r.mix(r.ramp(n, [(.3, '#4e5878'), (.55, '#8d99b8'), (.75, '#c4cde2')]), '#5fc82e', ms)); r.to('Normal', r.bump(r.vor(r.P(), 3.2, 'DISTANCE_TO_EDGE'), .7, .1)); st = dome('#aab4cf', '#56607f', rough=.6, coat=.2)
    def ex():
        rn = toy('#7dfff0', emit='#2af0ff', ek=1.6)
        for i, (x, y, z_, a) in enumerate(((-.12, -.5, .4, 0), (-.45, -.5, -.2, 20), (-.3, -.48, -.72, -20))): give(put(plate([(-.09, .16), (.09, .16), (.0, .02), (.1, -.02), (-.02, -.18), (.0, -.05), (-.1, .0)], .08, .015), (x, y, z_), (0, a, 0), 1.25), rn, '')
    def sp(i, p, n): o = box((.34, .3, .26), b=.06); o.data.transform(Matrix.Translation(p) @ Vector(n).to_track_quat('Z', 'Y').to_matrix().to_4x4()); give(o, st, 'bk%d' % i)
    dhead(r, dome('#c9b592', '#7a6a58', rough=.6, coat=.2), st, '#6affea', build='wyv', spikes=sp, extra=ex, glow=.8)
@D('amethyst')
def _():
    gm = toy('#f29cff', rough=.05, emit='#c02aff', ek=.35)
    def curl(s): give(tube([(-.18 - .3 * math.sin(a) - .16, s * (.42 + a * .055), .62 + .32 * (1 - math.cos(a)) - .02 * a) for a in np.linspace(0, 5.0, 40)], lambda t: .16 * (1 - t) ** .7 + .015, seg=14, shape=lambda a, t: 1 + .08 * math.sin(t * 60)), dome('#ffd23a', '#e08a00'), 'cu%d' % s)
    def ex(): [give(spike(Vector((x, y, z)), Vector((x * .6 + .2, y, .9)), .12, .36, 4), gm, 'gm%d' % i) for i, (x, y, z) in enumerate(((.02, 0, .8), (.55, 0, .52), (.1, -.42, .7), (.1, .42, .7)))]
    dhead(skin('#a848ff', '#4a0cb4', '#3a0a90'), dome('#ffd8ff', '#c880f0'), None, '#ff5ad8', horns=curl, spikes=cone_spikes(gm, .14, .5, 4), extra=ex)
@D('storm')
def _():
    zp = toy('#fff04a', emit='#ffc400', ek=.7); cl = dome('#8a94d8', '#2a2c70', rough=.7, coat=0)
    def ex(): give(melt([ball(r, (x, y, z), 3) for x, y, z, r in ((-.42, 0, .5, .36), (-.6, .2, .16, .34), (-.62, -.24, .12, .34), (-.74, 0, -.24, .34), (-.6, -.22, -.52, .32), (-.62, .2, -.5, .3), (-.2, 0, .8, .26))], .04, 4), cl, 'cl'); zap(zp, (-.95, -.3, .62), .42, -20, 'zz')
    def wh(s): P = [(1.2, s * .3, .14), (1.42, s * .62, .3), (1.34, s * .86, .02), (1.62, s * 1.1, .12), (1.5, s * 1.3, -.3)]; give(tube(P, lambda t: .06 * (1 - .7 * t), seg=8), zp, 'bw%d' % s)
    def hn(s): give(tube([(-.1, s * .28, .7), (-.3, s * .4, 1.1), (-.12, s * .46, 1.16), (-.42, s * .6, 1.6)], lambda t: .1 * (1 - .85 * t), seg=8), zp, 'hz%d' % s)
    dhead(skin('#5a68e8', '#1a1668', '#14104a'), dome('#d8e0ff', '#8a94e0'), zp, '#fff04a', build='serp', horns=hn, extra=ex, glow=.6, whisk=zp)
@D('candy')
def _():
    sw = Mat(rough=.12, coat=1); w = sw.math('SINE', sw.math('MULTIPLY', sw.sep(sw.map(sw.P(), rot=(0, 40, 0)), 2), 26)); sw.to('Base Color', sw.ramp(sw.math('MULTIPLY_ADD', w, .5), [(.46, '#ff3a8a'), (.54, '#ffffff')])); sw.nt.nodes; [setattr(q.inputs[2], 'default_value', .5) for q in sw.nt.nodes if q.type == 'MATH' and q.operation == 'MULTIPLY_ADD']
    mint = dome('#7dffd8', '#18b89a'); wf = dome('#ffcf8a', '#d08030', rough=.5)
    def ex():
        give(ball(.2, (.0, 0, 1.02), 4), toy('#ff2a4a', rough=.08), 'chy'); give(tube(spline([(0, 0, 1.18), (.06, 0, 1.36), (.2, 0, 1.44)], 6), .03, seg=8), dome('#6ad83a', '#2a8a1a'), 'stm'); give(melt([ball(r, (x, y, z), 3) for x, y, z, r in ((0, 0, .82, .3), (-.2, .2, .74, .24), (-.2, -.22, .74, .24), (.22, .16, .74, .2), (.22, -.18, .74, .2), (-.42, 0, .62, .22))], .035, 3), dome('#ffffff', '#ffd0e8'), 'crm')
        rs = random.Random(4); cs = [toy(c) for c in ('#ffe03a', '#3ad8ff', '#ff4a9a', '#7dff5a')]
        for i in range(12): a = rs.uniform(0, 6.28); r = rs.uniform(.1, .32); give(put(cyl(.03, .13, rot=(90, 0, 0), b=.02), (-.05 + math.cos(a) * r, math.sin(a) * r - .02, .99 - r * .5), (rs.uniform(-40, 40), 0, rs.uniform(0, 180))), cs[i % 4], '')
    dhead(skin('#ff8ad0', '#e0308a', '#d83a92', k=.2), dome('#fff4d8', '#ffc0a0'), sw, '#3df0d8', build='wyv', ears=ear(mint, .55, 3), spikes=lambda i, p, n: give(put(cyl(.17, .1, rot=(90, 0, 0), b=.03), tuple(p + n * .12)), wf if i % 2 else mint, 'wf%d' % i), extra=ex)
@D('royal')
def _():
    G_ = dome('#ffd21a', '#f08000', rough=.12); R_ = dome('#ff2440', '#96001e')
    def ex():
        o = give(cyl(.36, .2, (-.02, 0, .86), b=.05), G_, 'cr'); 
        for i in range(7): a = i * 51.4; p = Vector((-.02 + math.cos(rad(a)) * .32, math.sin(rad(a)) * .32, .92)); give(spike(p, Vector((math.cos(rad(a)) * .28, math.sin(rad(a)) * .28, 1)), .1, .4, 4), G_, 'cr'); give(ball(.06, tuple(p + Vector((math.cos(rad(a)) * .12, math.sin(rad(a)) * .12, .42))), 3), R_, 'j%d' % i)
        give(torus(.55, .12, (-.45, 0, -.35), (70, -10, 0)), G_, 'co'); give(ball(.13, (-.0, -.2, -.62), 4), R_, 'gem')
    dhead(skin('#ffffff', '#b0b8e8', '#c0c8f0', k=.25), dome('#ff4a5a', '#b0062a'), G_, '#ff3a5a', ears=ear(R_, .62, 4), spikes=cone_spikes(R_, .12, .4), whisk=dome('#ffffff', '#c0c8f0'), extra=ex)
@D('void')
def _():
    v = Mat('#0c0620', rough=.1, coat=1); f = v.math('POWER', v.rim(.4), 1.8); st = v.ramp(v.vor(v.P(), 6, 'F1'), [(.06, 1.), (.12, 0.)]); v.to('Base Color', v.ramp(v.noise(v.P(), 1.6, 4), [(.4, '#0a0418'), (.55, '#2a0e6a'), (.7, '#5a1ec0')])); v.to('Emission Color', v.mix('#8a3aff', '#ffffff', st)); v.to('Emission Strength', v.math('ADD', v.math('MULTIPLY', f, .9), v.math('MULTIPLY', st, 1.4)))
    sm = dome('#7a3aff', '#160440', emit='#7a2aff', ek=.45)
    dhead(v, dome('#5a2ab8', '#1a0648'), sm, '#e8a8ff', ears=ear(sm, .7, 3, 1.1), spikes=cone_spikes(sm, .13, .55), glow=1.6, pupil='#ffffff')
@D('robot')
def _():
    ste = Mat('#c8d4ea', rough=.18, metal=.3, coat=1); z = ste.math('MULTIPLY_ADD', ste.sep(ste.n('NewGeometry').outputs['Normal'], 2), .5); z.node.inputs[2].default_value = .5; b = ste.vor(ste.P(), 1.7, 'DISTANCE_TO_EDGE', rnd=.3); ste.to('Base Color', ste.mix(ste.ramp(z, [(.1, '#4a5a86'), (.65, '#dfe8fa')]), '#22284a', ste.ramp(b, [(0, 1.), (.025, 0.)]))); ne = toy('#2af6ff', emit='#1ae0ff', ek=1.5); org = dome('#ff9a1a', '#e04a00'); dk = DARK()
    def ex():
        give(cyl(.05, .55, (-.12, 0, 1.05), b=.01), STEEL(), 'an'); give(ball(.11, (-.12, 0, 1.36), 4), toy('#ff3a4a', emit='#ff2a3a', ek=.8), 'anb')
        for s in (-1, 1): give(cyl(.26, .16, (-.12, s * .56, .22), (90, 0, 0), b=.05), org, 'd%d' % s); give(cyl(.13, .2, (-.12, s * .58, .22), (90, 0, 0), b=.04), dk, 'dd%d' % s)
        for i, (x, zz) in enumerate(((-.5, -.3), (-.52, -.6), (-.42, -.9))): give(torus(.47 + .03 * i, .05, (x, 0, zz), (90 + 0, 0, 0)), ne, 'ring%d' % i)
    def bh(s): give(cyl(.1, .6, (-.42, s * .4, .88), (0, -56, 0), b=.03), org, 'bh%d' % s); give(cyl(.07, .3, (-.72, s * .4, 1.08), (0, -56, 0), r2=.01), ne, 'bt%d' % s)
    dhead(ste, dome('#8a96b8', '#3a4468', metal=.2), org, '#2af6ff', build='wyv', horns=bh, extra=ex, glow=1.5, pupil='#ffffff')
@D('bone')
def _():
    bn = dome('#fffbe8', '#b8a88a', rough=.45, coat=.4); gf = zcol([(.2, '#0a8a3a'), (.55, '#2aff6a'), (.9, '#d8ffb0')], .5, .5, emit='#1aff5a', ek=.7, rough=.5)
    def ex():
        for s in (-1, 1): give(ball(.23, (.34, s * .36, .4), 4, s=(1, .7, 1)), toy('#0c1a14'), 'so%d' % s); give(ball(.13, (.38, s * .5, .39), 4, s=(1, .6, 1)), toy('#8aff9a', emit='#2aff5a', ek=2), '')
        for i, (x, z) in enumerate(((-.36, -.05), (-.52, -.4), (-.5, -.76), (-.36, -1.1))): give(melt([ball(.2, (x, 0, z), 3), ball(.12, (x - .26, 0, z + .06), 3), ball(.12, (x, .2, z), 3), ball(.12, (x, -.2, z), 3)], .03, 3), bn, 'v%d' % i)
        for i, (x, y, z, h, w) in enumerate(((-.42, 0, .62, .8, .2), (-.2, .1, .78, .62, .16), (-.62, -.05, .2, .7, .2), (-.72, .1, -.3, .55, .17))): give(tube(spline([(x, y, z), (x - .22, y, z + h * .4), (x - .14, y, z + h * .7), (x - .36, y, z + h)], 6), lambda t, w=w: w * (1 - t) ** .7 + .01, seg=12), gf, 'gf%d' % i)
    dhead(bn, bn, bn, '#2aff6a', neck=False, extra=ex, glow=1.2)
@D('shadow')
def _():
    sh = Mat('#0a0610', rough=.12, coat=1); f = sh.math('POWER', sh.rim(.35), 2.); sh.to('Emission Color', '#ff1a3a'); sh.to('Emission Strength', sh.math('MULTIPLY', f, 1.0)); rd = dome('#ff2a44', '#6a0018', emit='#ff0a2a', ek=.3)
    def ex(): [give(tube(spline([(x, y, z), (x + .02, y, z - .22), (x - .02, y, z - .44)], 5), lambda t, r=r: r * (.75 + .5 * t) if t < .8 else r * 1.15, seg=12), sh.m, 'head') for x, y, z, r in ((.5, -.2, -.44, .08), (.2, -.25, -.42, .1))]
    def tear(i, p, n): give(tube(spline([p, p + n * .3, p + n * .4 + Vector((-.15, 0, .2)), p + n * .6 + Vector((-.1, 0, .4))], 5), lambda t: .15 * (1 - t) + .01, seg=10), sh.m, 'head')
    dhead(sh, dome('#3a0a1a', '#14040c'), rd, '#ff2a3a', build='serp', spikes=tear, extra=ex, glow=1.8, pupil='#ffe0e0', whisk=rd)
@D('rainbow')
def _():
    pearl = Mat('#ffffff', rough=.1, coat=1); q = pearl.math('MULTIPLY_ADD', pearl.sep(pearl.warp(pearl.P(), 1.4, .6), 2), .6); q.node.inputs[2].default_value = .5; pearl.to('Base Color', pearl.ramp(q, [(0, '#f0d0ff'), (.3, '#d8ecff'), (.55, '#ffffff'), (.8, '#fff0f8'), (1, '#e8fff4')]))
    BO = ['#ff2a44', '#ff8a14', '#ffd81a', '#2fd84a', '#1fa8ff', '#8a4aff', '#f04ae0']
    def ex():
        for i, c in enumerate(BO): y = (i - 3) * .06; a = .55 + i * .0; z = .84 - i * .15; x = -.12 - i * .1; give(tube(spline([(x, y, z), (x - .4, y, z + .3 - i * .03), (x - .78, y * 2, z + .1), (x - 1.0 + i * .05, y * 2, z + .34)], 7), lambda t: .15 * (1 - t) ** .6 + .02, .12, seg=14), toy(c, rough=.12, emit=c, ek=.12), 'm%d' % i)
    dhead(pearl, dome('#ffe8a0', '#f0a83a'), GOLD(), '#ff4ad0', extra=ex, ears=ear(dome('#ffffff', '#c8d8ff'), .55, 4))
@D('galaxy')
def _():
    m = Mat('#2a16a8', rough=.08, coat=1); a = m.noise(m.warp(m.P(), 1.1, 1.0, 3), 1.1, 5, .62); c = m.ramp(a, [(.3, '#0a0538'), (.44, '#2a16b8'), (.53, '#8a22e8'), (.61, '#ff3ec8'), (.72, '#ffc0f4')]); st = m.ramp(m.vor(m.P(), 5.5, 'F1'), [(.06, 1.), (.11, 0.)]); c = m.mix(c, '#ffffff', st); m.to('Base Color', c); m.glow(c, .35)
    def ex():
        P = [(math.cos(t) * .62, math.sin(t) * .62, 0) for t in np.linspace(0, 6.283, 61)[:-1]]; give(put(ball(.27, sub=4), (-.8, .1, .78)), dome('#ffb03a', '#e0501a'), 'pl'); o = tube([(math.cos(t) * .44, math.sin(t) * .44, 0) for t in np.linspace(0, 6.283, 61)[:-1]], .08, .02, seg=8, closed=True, up=(0, 0, 1)); give(put(o, (-.8, .1, .78), (18, 24, 0)), dome('#ffe89a', '#ff8ad0'), 'plr'); give(ball(.13, (-.1, -.2, 1.22), 4), dome('#4ae8ff', '#1a7ae0'), 'p2')
    dhead(m, dome('#6a3af0', '#1a0a70'), dome('#ffe08a', '#f08a3a'), '#fff6a0', build='serp', ears=ear(dome('#ff6ae0', '#6a1ad0', emit='#c02ae0', ek=.2), .66, 4), spikes=cone_spikes(dome('#ff8ae8', '#7a2ae0'), .12, .46), extra=ex, glow=1.0, whisk=dome('#ffb0f4', '#a03ae0'))

# ---------------------------------------------------------------- the other ten dragon eggs, the ten egg titles, the finish gems
def fan(s, mt, x=.92, z=.1, L=.44, g='fn'):
    pts = [(0, -.14)] + [(math.cos(rad(80 - i * 32)) * L * (1 if i % 2 == 0 else .72), math.sin(rad(80 - i * 32)) * L * (1 if i % 2 == 0 else .72)) for i in range(6)] ; o = plate(rnd(pts, .05, 3), .12, .035)
    if s < 0: put(o, s=(-1, 1, 1)); o.data.flip_normals()
    give(put(o, (s * (x - .1), .12, z)), mt, g + str(s))
def deg(key, *a, **k):
    ex = k.pop('ex', None)
    @art('degg/' + key, 2.9, 4)
    def _(): degg(*a, extra=(lambda: ex()) if ex else None, **k)
deg('ocean', '#2ae8d8', '#0452a4', '#c8fff4', ('#ffb08a', '#e0482a'), ex=lambda: [fan(s, zcol([(.3, '#ff7a5a'), (.7, '#ffd05a')])) for s in (-1, 1)])
deg('sand', '#ffd05a', '#b8620e', '#fff0c0', ('#8a5a3a', '#4a2a1c'), ex=lambda: [give(ball(.16, (0, -.8, .08), 4, s=(1, .4, 1.3)), toy('#1fd0d8', emit='#1fd0d8', ek=.3), 'g1'), give(torus(.2, .05, (0, -.82, .08)), GOLD(), 'g2')])
deg('stone', '#a4b0cc', '#4a5474', '#2e3654', ('#c4cde2', '#5a6484'), rough=.6, ex=lambda: [give(melt([ball(r, (x, y, z), 3) for x, y, z, r in ((-.2, -.1, .84, .22), (.12, -.14, .88, .24), (.36, -.1, .72, .18), (-.42, -.2, .66, .16))], .03, 2), dome('#8af04a', '#2a8a1a', rough=.7, coat=0), 'ms')] + [give(put(plate([(-.09, .16), (.09, .16), (.0, .02), (.1, -.02), (-.02, -.18), (.0, -.05), (-.1, .0)], .08, .015), (x, -.84, z), (0, a, 0), 1.3), toy('#7dfff0', emit='#2af0ff', ek=1.5), '') for x, z, a in ((-.3, .1, 0), (.14, -.24, 24), (.36, .24, -16))])
deg('storm', '#6a78f0', '#1a1668', '#aab4ff', ('#fff04a', '#f0a000'), ex=lambda: [zap(toy('#fff04a', emit='#ffc400', ek=.6), (.02, -.9, -.1), .52, 0, 'zz'), give(melt([ball(r, (x, y, z), 3) for x, y, z, r in ((-.6, -.4, -.84, .26), (-.2, -.6, -.92, .3), (.24, -.6, -.9, .28), (.62, -.4, -.82, .24))], .035, 3), dome('#c8d0ff', '#5a62b0', rough=.7, coat=0), 'cl')])
deg('candy', '#ff9ad8', '#e0308a', '#ffffff', ('#7dffd8', '#18b89a'), ex=lambda: [give(ball(.2, (0, -.05, 1.1), 4), RED(), 'ch'), give(melt([ball(r, (x, y, z), 3) for x, y, z, r in ((0, 0, .86, .32), (-.34, -.1, .72, .24), (.34, -.1, .72, .24), (0, -.4, .72, .22))], .035, 3), dome('#ffffff', '#ffd0e8'), 'cr')])
deg('royal', '#ffffff', '#a8b0e4', '#ff4a5a', ('#ffd21a', '#f08000'), ex=lambda: [give(torus(.66, .1, (0, 0, .56), (90, 0, 0)), GOLD(), 'cr')] + [give(ball(.09, (math.cos(rad(a)) * .7, math.sin(rad(a)) * .7, .56), 3), RED(), 'j%d' % a) for a in (-150, -120, -90, -60, -30)])
deg('robot', '#c8d4ee', '#4a5a86', '#2a3258', ('#ff9a1a', '#e04a00'), ex=lambda: [give(torus(.875, .045, (0, 0, -.1), (90, 0, 0)), toy('#2af6ff', emit='#1ae0ff', ek=1.4), 'r'), give(cyl(.2, .16, (0, -.84, -.1), (90, 0, 0), b=.04), DARK(), 'b'), give(cyl(.12, .18, (0, -.87, -.1), (90, 0, 0), b=.03), toy('#ff3a4a', emit='#ff2a3a', ek=.8), 'c')])
deg('bone', '#fffbe8', '#b09c78', '#6a5a48', ('#fffbe8', '#b09c78'), rough=.45, ex=lambda: [give(ball(.17, (s * .27, -.76, .02), 4, s=(1, .4, 1.15)), toy('#0c1a14'), 'so%d' % s) for s in (-1, 1)] + [give(ball(.09, (s * .27, -.83, .0), 4), toy('#8aff9a', emit='#2aff5a', ek=2), '') for s in (-1, 1)])
deg('shadow', '#3a1420', '#08030a', '#ff2a44', ('#ff2a44', '#6a0018'), ex=lambda: [give(put(ball(.17, sub=4, s=(1.3, .4, .55)), (s * .3, -.78, .1), (0, s * 20, 0)), toy('#ff5a6a', emit='#ff1a3a', ek=1.8), 'e%d' % s) for s in (-1, 1)])
deg('galaxy', '#6a3af0', '#140640', '#ff8ae8', ('#ffe08a', '#f08a3a'), ex=lambda: [give(put(tube([(math.cos(t) * 1.16, math.sin(t) * 1.16, 0) for t in np.linspace(0, 6.283, 73)[:-1]], .16, .03, seg=10, closed=True, up=(0, 0, 1)), (0, 0, -.12), (14, -18, 0)), dome('#ffe89a', '#ff8ad0'), 'rg')])
# egg titles: every step a richer shell. The colours follow EGG.data.EGGS
def tegg(i, fn): art('tegg/%d' % i, 2.75, 6)(fn)
def spots(top, low, spot, r=(.16, .22), n=11, seed=1, mt=None, star=False):
    give(egg(.96, 1.2), dome(top, low, rough=.14), 'egg'); rs = random.Random(seed); mt = mt or dome(spot, spot); P = []
    for _ in range(400):
        a, z = rs.uniform(-175, -5), rs.uniform(-.85, .85); p, q = on_egg(a, z, .96, 1.2)
        if all((p - o).length > .46 for o in P):
            P.append(p); s = rs.uniform(*r); o = plate(rnd(starpts(s * 1.35, .5), .05, 3), .09, .03) if star else ball(1, sub=4, s=(s, .035, s * 1.1)); o.data.transform(Matrix.Translation(p) @ (-q).to_track_quat('Y', 'Z').to_matrix().to_4x4()); give(o, mt, 'sp%d' % len(P))
        if len(P) >= n: break
def zigband(z, amp, mt, r=.07, n=8, g='bd', ph=0): give(tube([on_egg(a, z + amp * (2 / math.pi) * math.asin(math.sin(rad(a * n) + ph)), .96, 1.2, .2, .01)[0] for a in range(0, 360, 3)], r, seg=10, closed=True), mt, g)
tegg(0, lambda: spots('#fff4e2', '#ffb98a', '#f0a070'))
def _t1(): spots('#8cf26b', '#129a44', '#d8ffb0', n=0); [clover_(dome('#e8ffc0', '#6adc4a'), .34, c, 'c%d' % i, False) for i, c in enumerate(((0, -1.02, -.1),))]; zigband(.5, .07, dome('#ffffff', '#c8f0b0'), .06); zigband(-.55, .07, dome('#ffffff', '#c8f0b0'), .06, ph=1)
tegg(1, _t1)
def _t2(): spots('#5cd6ff', '#1458e0', '#ffffff', n=9, star=True, mt=dome('#ffffff', '#a8e8ff'))
tegg(2, _t2)
def _t3(): spots('#c77bff', '#5a18d0', '#fff', n=0); zigband(.42, .16, GOLD(), .07); zigband(-.42, .16, GOLD(), .07); [give(o, toy('#5cf0ff', emit='#2ad0ff', ek=.3), 'g%d' % i) for i, o in enumerate([put(ball(.15, sub=2, s=(1, .6, 1.1)), tuple(on_egg(a, 0, .98, 1.2)[0])) for a in (-150, -120, -90, -60, -30)])]
tegg(3, _t3)
def _t4():
    give(egg(.96, 1.2), zcol([(.05, '#ff3a0a'), (.45, '#ff9a10'), (.9, '#ffe84a')], .42, .5, rough=.12), 'egg'); h = GOLD()
    for s in (-1, 1): give(put(plate(rnd([(0, -.2), (.55, .1), (.82, .5), (.56, .4), (.6, .72), (.34, .5), (.26, .74), (.06, .3)], .05, 3), .12, .035), (s * .82, .05, -.05), s=(s, 1, 1)), dome('#ffffff', '#ffd0a0'), 'w%d' % s)
    zigband(.2, .1, dome('#ffffff', '#ffe0a0'), .06); give(plate(rnd(starpts(.36, .52), .06), .16, .05, c=(0, -.98, -.2)), h, 'st')
tegg(4, _t4)
def _t5():
    m = Mat(rough=.1, coat=1); z = m.math('MULTIPLY_ADD', m.sep(m.warp(m.P(), 1.3, .5), 2), .42); z.node.inputs[2].default_value = .5; m.to('Base Color', m.ramp(z, [(.05, '#8a3aff'), (.3, '#ff3ec8'), (.55, '#ff9ae0'), (.75, '#6af0ff'), (.95, '#d8ffff')])); give(egg(.96, 1.2), m.m, 'egg'); y = toy('#fff04a', emit='#ffd000', ek=.4); zap(y, (0, -1.0, -.05), .62, 0, 'z'); zigband(.62, .06, dome('#fff', '#ffd0f0'), .06); zigband(-.66, .06, dome('#fff', '#ffd0f0'), .06, ph=1)
tegg(5, _t5)
def _t6():
    gm = toy('#ff9aff', rough=.05, emit='#d02aff', ek=.35); give(egg(.9, 1.12, c=(0, 0, -.06)), dome('#a030ff', '#3a0a9a', rough=.1), 'egg')
    for i, (a, z, r, L) in enumerate(((-170, .3, .15, .5), (-10, .3, .15, .5), (-150, .8, .15, .5), (-30, .8, .15, .5), (-90, .97, .17, .6), (178, -.3, .13, .4), (2, -.3, .13, .4))): p, q = on_egg(a, z, .9, 1.12); give(spike(p + Vector((0, 0, -.06)), q + Vector((0, 0, .2)), r, L), gm, 'k%d' % i)
    zigband(-.2, .14, GOLD(), .06); give(plate(rnd([(0, .36), (.26, 0), (0, -.36), (-.26, 0)], .03, 3), .22, .08, c=(0, -.96, -.02)), gm, 'gm')
tegg(6, _t6)
def _t7():
    give(egg(.92, 1.14, c=(0, 0, -.1)), dome('#ffd21a', '#ff7a00', rough=.1), 'egg'); G_ = dome('#fff0a0', '#ffb000', rough=.1)
    give(torus(.5, .09, (0, 0, .82), (90, 0, 0)), G_, 'cr'); [give(spike(Vector((math.cos(rad(a)) * .5, math.sin(rad(a)) * .5, .84)), Vector((math.cos(rad(a)) * .3, math.sin(rad(a)) * .3, 1)), .12, .46, 4), G_, 'cr') for a in range(0, 360, 45)]
    [give(put(plate(rnd([(0, -.16), (.5, .12), (.78, .56), (.5, .46), (.5, .78), (.28, .54), (.18, .74), (.04, .3)], .05, 3), .12, .035), (s * .8, .05, -.2), s=(s, 1, 1)), dome('#ffffff', '#ffe08a'), 'w%d' % s) for s in (-1, 1)]; give(ball(.2, (0, -.9, .0), 4, s=(1, .5, 1.1)), RED(), 'gm'); give(torus(.24, .06, (0, -.88, .0)), G_, 'gr'); zigband(-.5, .08, G_, .06)
tegg(7, _t7)
def _t8():
    give(egg(.94, 1.16, c=(0, 0, -.06)), Mat('#2a0610').m, 'egg'); m = Mat('#30060e', rough=.3, coat=.8); e = m.vor(m.warp(m.P(), 1.8, .3), 1.3, 'DISTANCE_TO_EDGE'); m.to('Base Color', m.ramp(e, [(.1, '#ff2a5a'), (.5, '#8a0438')])); m.to('Emission Color', m.ramp(e, [(0, '#fff0a0'), (.06, '#ff5a3a')])); m.to('Emission Strength', m.ramp(e, [(.03, 1.), (.1, 0.)])); bpy.data.objects['egg'].data.materials.clear(); bpy.data.objects['egg'].data.materials.append(m.m)
    for i, (x, h, w) in enumerate(((-.34, .3, .15), (-.1, .56, .2), (.18, .44, .17), (.4, .2, .12))): give(tube(spline([(x, 0, .8), (x * 1.2 - .06, 0, 1.0), (x * 1.1 + .06, 0, 1.05 + h * .5), (x, 0, 1.05 + h)], 6), lambda t, w=w: w * (1 - t) ** .75 + .01, seg=14), zcol([(.55, '#ff2a6a'), (.95, '#ffb0e0')], .42, .35, emit='#ff2a6a', ek=.5), 'f%d' % i)
tegg(8, _t8)
def _t9():
    m = Mat('#2a16a8', rough=.06, coat=1); a = m.noise(m.warp(m.P(), .9, 1.1, 4), .9, 5, .62); c = m.ramp(a, [(.3, '#0a0538'), (.44, '#2a16b8'), (.53, '#8a22e8'), (.61, '#ff3ec8'), (.72, '#fff0ff')]); c = m.mix(c, '#ffffff', m.ramp(m.vor(m.P(), 6, 'F1'), [(.06, 1.), (.1, 0.)])); m.to('Base Color', c); m.glow(c, .35); give(egg(.84, 1.06), m.m, 'egg')
    for i, (rt, c1, c2) in enumerate((((16, -24, 0), '#ffe89a', '#ff8ad0'), ((16, 30, 0), '#8af6ff', '#4a7aff'))): give(put(tube([(math.cos(t) * 1.2, math.sin(t) * 1.2, 0) for t in np.linspace(0, 6.283, 73)[:-1]], .12, .03, seg=10, closed=True, up=(0, 0, 1)), (0, 0, 0), rt), dome(c1, c2), 'rg%d' % i)
tegg(9, _t9)
# finish gems: one cut stone each, the shape says "rare", the colour says which
def cutstone(hi, mid, lo, tex=None, ek=.1):
    """flat facets with a painter's light: bright top left, deep bottom right"""
    m = Mat(rough=.12, coat=.6); n = m.n('NewGeometry').outputs['True Normal']; d = m.n('VectorMath', {'operation': 'DOT_PRODUCT'}, _0=n, _1=(-.62, -.42, .66)).outputs['Value']; c = m.ramp(m.math('MULTIPLY_ADD', d, .5), [(.02, lo), (.3, mid), (.66, mid), (.8, hi), (.98, '#ffffff')]); c.node.inputs[0].links[0].from_node.inputs[2].default_value = .5
    if tex: c = m.mix(c, tex(m), .72); q = m.ramp(m.math('MULTIPLY_ADD', d, .5), [(.05, .35), (.45, .8), (.85, 1.)]); q.node.inputs[0].links[0].from_node.inputs[2].default_value = .5; c = m.mix(c, q, 1., 'MULTIPLY')
    m.to('Base Color', c); m.glow(c, ek + .25); return m.m
def gem(key, fn, n=8):
    @art('gem/' + key, 2.2, 0, m=.06)
    def _():
        bm = bmesh.new(); pt = lambda a, r, y: bm.verts.new((math.cos(rad(a)) * r, y, math.sin(rad(a)) * r * .96)); s_ = 360 / n; T = [pt(i * s_, .5, -.5) for i in range(n)]; G1 = [pt(i * s_ + s_ / 2, .78, -.34) for i in range(n)]; G2 = [pt(i * s_, 1, -.08) for i in range(n)]; B = [pt(i * s_, 1, .06) for i in range(n)]; bt = bm.verts.new((0, .7, 0)); bm.faces.new(T)
        for i in range(n): k = (i + 1) % n; bm.faces.new((T[i], T[k], G1[i])); bm.faces.new((G1[i], T[k], G1[k], G2[k])) ; bm.faces.new((G1[i], G2[k], G2[i])); bm.faces.new((G2[i], G2[k], B[k], B[i])); bm.faces.new((B[i], B[k], bt))
        o = from_bm(bm, 'gem', False); give(o, fn(), 'g'); give(put(plate([(0, .34), (.06, .06), (.34, 0), (.06, -.06), (0, -.34), (-.06, -.06), (-.34, 0), (-.06, .06)], .06, .015), (-.42, -.8, .42)), toy('#ffffff', emit='#ffffff', ek=1), '')
gem('plain', lambda: cutstone('#ffffff', '#c8cee4', '#7c86ac')); gem('gold', lambda: cutstone('#fff08a', '#ffb400', '#c85a00')); gem('frozen', lambda: cutstone('#e8fdff', '#5cd0ff', '#1a78e0')); gem('candy', lambda: cutstone('#ffd8f0', '#ff5ab4', '#c81a80')); gem('neon', lambda: cutstone('#d8ffb0', '#1aff8a', '#0a9a6a', ek=.4)); gem('crystal', lambda: cutstone('#ffffff', '#a8c8ff', '#8a5aff')); gem('shadow', lambda: cutstone('#a86aff', '#2a0a52', '#0a0216')); gem('cosmic', lambda: cutstone('#ffd0ff', '#8a3aff', '#2a0aa0'))
def _nz(stops, sc=1.7): return lambda m: m.ramp(m.noise(m.warp(m.P(), 1.2, .8), sc, 4, .6), stops)
gem('lava', lambda: cutstone('#ffe04a', '#ff5a0c', '#5a0612', _nz([(.4, '#3a0a10'), (.46, '#d81a08'), (.52, '#ff7a10'), (.6, '#ffe04a')], 1.9), .3)); gem('galaxy', lambda: cutstone('#ff9af0', '#5a22d8', '#0a0538', _nz([(.34, '#1a0a68'), (.44, '#3a1ae0'), (.53, '#a02af0'), (.61, '#ff4ed0'), (.7, '#ffffff')], 1.5), .25))
def _rbt(m): z = m.math('MULTIPLY_ADD', m.sep(m.map(m.P(), rot=(0, 40, 0)), 2), .45); z.node.inputs[2].default_value = .5; return m.ramp(z, [(.06, '#8a4aff'), (.24, '#1fa8ff'), (.42, '#2fd84a'), (.58, '#ffd81a'), (.74, '#ff8a14'), (.92, '#ff2a44')])
gem('rainbow', lambda: cutstone('#ffffff', '#ff9ad0', '#6a2ad0', _rbt, .2))

# ---------------------------------------------------------------- run
k = PX / 256
for name, (fn, o) in ART.items():
    if ONLY and not any(name == q or (q.endswith('/') and name.startswith(q)) for q in ONLY): continue
    reset(3); studio(PX, PX, o['scale'], sky='#ffffff', ground='#7a5ab8', tilt=o['tilt'], pan=o['pan'], key=o.get('key', 1), rim=o.get('rim', '#ffd8f4'), rimk=o.get('rimk', 1.0), amb=o.get('amb', .72))
    fn(); fit(o.get('m', .085)); f = f"{OUT}/{name.replace('/', '-')}"; rgb, a = ink_picture(f, SAMP, 8.5 * k, 4.2 * k); save(rgb, f + '.png', a); print('ICON', name, flush=True)
