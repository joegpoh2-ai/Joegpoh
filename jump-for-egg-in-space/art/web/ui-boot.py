"""ui-boot.py - the title and the opening picture.
   $PY art/web/ui-boot.py title <width px> <samples>      renders the title (letters, rainbow trail, flying egg) -> art/build/ui/title.png, with alpha
   $PY art/web/ui-boot.py sky <px> <samples>             the air, clouds and planets behind it -> art/build/ui/sky.png
   $PY art/web/ui-boot.py pack <title.png> <sky.png> <hero.png> <pet.png> <pet.png> <pet.png> [next.html]     -> puts title, heroes and sky into next.html as small WebP pictures (data: links, so the first picture needs no request)"""
import sys, os, importlib.util, math, io, base64, re
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(HERE + '/../..'); OUT = os.environ.get('OUT', HERE + '/../build/ui'); MODE = sys.argv[1]
if MODE in ('title', 'sky'):
    sp = importlib.util.spec_from_file_location('uikit', HERE + '/ui-kit.py'); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K); globals().update({k: getattr(K, k) for k in dir(K) if not k.startswith('__')})
    PX, SAMP, FONT = int(sys.argv[2]), int(sys.argv[3]), os.environ.get('FONT'); reset(4)
    if MODE == 'sky': # clouds below, planets above, painted air between
        studio(PX, PX, 12, sky='#ffffff', ground='#5a8aff', rim='#ffd0f0', amb=.95, key=1.0); rs = np.random.RandomState(5); w = shaded('#ffffff', '#7ab8ff', rough=.7, coat=0)
        for k in range(9):
            x0 = -6.4 + k * 1.6; b = [ball(.62 + rs.rand() * .62, (x0 + rs.randn() * .8, rs.rand() * 1.5 + (k % 2) * 1.4, -5.5 + rs.rand() * .9 + .55 * abs(x0 / 6)), 3) for _ in range(6)]; give(melt(b, .09, 5), w, 'c%d' % k)
        for i, (x, z, k) in enumerate(((-5.2, -.3, .62), (5.3, .6, .7), (4.6, -2.2, .5))): give(melt([ball(.75 * k, (x, 2, z), 3), ball(.95 * k, (x + .8 * k, 2, z + .3 * k), 3), ball(.7 * k, (x + 1.7 * k, 2, z), 3), ball(.55 * k, (x - .75 * k, 2, z - .1), 3)], .05, 5), w, 'f%d' % i)
        m = Mat('#ff8ad0', rough=.35, coat=.4); m.to('Base Color', m.ramp(m.noise(m.map(m.P(), sc=(.5, .5, 3.4)), 1.6, 3, .5), [(.35, '#ff5ab8'), (.5, '#ffa8dc'), (.62, '#ffd84a')])); give(ball(1.02, (-3.9, 3, 4.1), 5), m.m); give(put(torus(1.62, .15), (-3.9, 3, 4.1), (72, 20, 0)), toy('#ffe27a', rough=.3)); give(ball(.62, (4.4, 3, 4.5), 5), shaded('#8affea', '#1a8ae0', rough=.4)); give(ball(.3, (1.0, 3, 5.4), 4), shaded('#ffe9a0', '#ff8a3a', rough=.4))
        rgb, a, ids = render(OUT + '/sky', SAMP, 1); rgb = grade(rgb, 1.25, .9); H = W = PX; V, U = np.mgrid[0:H, 0:W] / H; st = [(0, '#1b0a66'), (.24, '#3a22c8'), (.46, '#1f78f4'), (.72, '#38c8ff'), (.9, '#c8f4ff'), (1, '#ffffff')]; b = np.stack([np.interp(V, [q[0] for q in st], [hexf(q[1])[i] for q in st]) for i in range(3)], -1)
        an = np.arctan2(V - .56, U - .5); ray = np.clip(np.cos(an * 18) * 2.2 + .5, 0, 1) * np.clip(np.hypot(U - .5, V - .56) * 2.2, 0, 1); b = b + (1 - b) * (ray * .16 * (V > -1))[..., None]; g = np.exp(-(np.hypot((U - .5), (V - .56)) / .3) ** 2); b = b + (1 - b) * (g * .45)[..., None]
        for i in range(150): x, y = rs.rand(), rs.rand() ** 1.7 * .5; r_ = (.0009 + rs.rand() ** 4 * .0042); d = np.hypot(U - x, V - y) / r_; b += (np.exp(-d ** 1.5) * (1 - y * 1.7))[..., None]
        save(over(np.clip(b, 0, 1), rgb, np.clip(a, 0, 1)), OUT + '/sky.png'); print('SKY'); sys.exit()
    studio(PX, int(PX * .74), 12, sky='#ffffff', ground='#7a5ab8', tilt=-13, rim='#ffc0f4', rimk=.45, amb=.7, key=1.1)
    def face(z0, z1, stops, low): # painted from light at the top to rich at the foot, undersides deep
        m = Mat('#ffffff', rough=.16, coat=1); z = m.math('DIVIDE', m.math('SUBTRACT', m.sep(m.P(), 2), z0), z1 - z0); c = m.ramp(z, stops); n = m.sep(m.n('NewGeometry').outputs['Normal'], 2); k = m.ramp(m.math('ADD', m.math('MULTIPLY', n, .5), .5), [(.12, 1.), (.42, 0.)]); m.to('Base Color', m.mix(c, low, k)); m.glow(c, .1); return m.m
    def word(s, size, d, b, mat, cx, z, arch=0, turn=0, hop=(), gap=.1, y=-1, grow=0):
        L = []
        for ch in s:
            if ch == ' ': L.append((None, size * .3)); continue
            o = text(ch, size, d, b, FONT, off=-.25 * b); P = np.array([v.co for v in o.data.vertices]); put(o, (-(P[:, 0].min() + P[:, 0].max()) / 2, 0, 0)); L.append((o, P[:, 0].max() - P[:, 0].min()))
        W = sum(w for _, w in L) + gap * (len(L) - 1); x = cx - W / 2; n = 0
        for o, w in L:
            u = (x + w / 2 - cx) / (W / 2)
            if o: k = 1 + grow * (abs(u) - .5); put(o, (0, 0, 0), (0, turn * u, 0), float(k)); put(o, (x + w / 2, y - .02 * n, z - arch * u * u + (hop[n] if n < len(hop) else 0))); give(o, mat); n += 1
            x += w + gap
        return W
    word('JUMP FOR', 1.62, .5, .07, face(2.5, 4.6, [(.12, '#7cc4ff'), (.5, '#e4f4ff'), (.8, '#ffffff')], '#3a78e0'), -.35, 3.62, .55, 13, (0, .06, -.02, .05, .02, -.04, .04))
    word('EGG', 4.3, .95, .16, face(-.9, 2.8, [(.02, '#ff6a00'), (.34, '#ffa80a'), (.64, '#ffdf1f'), (.95, '#fff79a')], '#c83c00'), 0, .95, .16, 6, (0, .1, 0), .16, -1.5, .06)
    word('IN SPACE', 1.75, .5, .07, face(-3.3, -1.1, [(.1, '#8a2cff'), (.5, '#e45aff'), (.85, '#ffb8fa')], '#4a10b8'), .1, -1.9, -.42, -9, (0, .05, .04, -.02, .03, 0, .03), y=-2)
    BOW = ['#ff2a44', '#ff8a14', '#ffd81a', '#2fd84a', '#1fa8ff', '#8a4aff']; TR = spline([(-6.9, 2.2, -3.3), (-4.9, 2.2, -1.7), (-1.5, 2.2, .3), (2.6, 2.2, 1.7), (4.9, 1.6, 3.1)], 16); T = np.array(TR); N = np.gradient(T, axis=0); N /= np.linalg.norm(N, axis=1)[:, None]; N = np.stack([-N[:, 2], N[:, 1] * 0, N[:, 0]], 1)
    for i, c in enumerate(BOW): o = 1.02 - i * .41; w = np.linspace(1.12, .8, len(T))[:, None]; give(tube(list(T + N * o * w), lambda t, i=i: .24 * (1.12 - .3 * t) * min(1, .1 + max(0, t - .025 * abs(i - 2.5)) * 3.4) ** .8, seg=20, cap=False), toy(c, rough=.1, coat=1, emit=c, ek=.14))
    m = Mat('#ffffff', rough=.16, coat=1); give(put(egg(1.36, 1.72), (5.55, .6, 3.55), (0, 48, 0)), shaded('#ffffff', '#ffc9a0', rough=.14, coat=1), 'e')
    for th, z, r in ((-62, .35, .3), (-118, .62, .22), (-100, -.02, .36), (-38, -.12, .24), (-146, -.2, .26), (-76, -.58, .26), (-84, 1.05, .17), (-150, .45, .2)):
        p, n = on_egg(th, z, 1.36, 1.72, .2, .01); b = ball(r, sub=4, s=(1, 1, .16)); q = n.to_track_quat('Z', 'Y').to_matrix().to_4x4(); M = Euler((0, math.radians(48), 0)).to_matrix().to_4x4(); b.data.transform(Matrix.Translation((5.55, .6, 3.55)) @ M @ Matrix.Translation(p) @ q); give(b, toy('#ff5a4a', rough=.2, coat=1), 'e')
    for x, z, s, c, a in ((-5.3, 2.4, .62, '#ffd21f', 14), (-4.5, 4.35, .34, '#ff8ae0', -10), (5.6, -.6, .5, '#5ae0ff', 20), (3.3, 4.6, .3, '#ffe45a', 0), (-5.5, .35, .3, '#8affa0', 30)): give(put(plate(rnd(starpts(1, .55), .2), .5, .16, 4), (x, -1.2, z), (0, a, 0), s), toy(c, rough=.14, coat=1))
    fit(.03); s_ = bpy.context.scene; k = PX / 1200; rgb, a = ink_picture(OUT + '/title', SAMP, 17 * k, 6 * k); save(rgb, OUT + '/title.png', a); print('TITLE'); sys.exit()

T_, SKY, HERO, PETS = sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:8]; HTML = sys.argv[8] if len(sys.argv) > 8 else ROOT + '/next.html'
def b64(im, q, aq=88): f = io.BytesIO(); im.save(f, 'WEBP', quality=q, alpha_quality=aq, method=6); print(im.size, f.tell()); return 'data:image/webp;base64,' + base64.b64encode(f.getvalue()).decode()
def trim(im): return im.crop(im.getchannel('A').getbbox())
def edge(im, w): # the thick dark edge, for pictures from the game's own renderer
    im = trim(im); P = w + 3; c = Image.new('RGBA', (im.width + 2 * P, im.height + 2 * P)); c.paste(im, (P, P)); a = np.asarray(c.getchannel('A')).astype(np.float32) / 255; y, x = np.mgrid[-w - 1:w + 2, -w - 1:w + 2]; out = np.zeros_like(a)
    for dy, dx, d in zip(y.ravel(), x.ravel(), np.hypot(x, y).ravel()):
        if w - 1.5 <= d <= w + 1: out = np.maximum(out, np.roll(np.roll(a, dy, 0), dx, 1) * min(1, w + 1 - d))
    out = np.maximum(out, a); base = np.zeros((*a.shape, 4), np.uint8); base[..., :3] = (21, 12, 43); base[..., 3] = (out * 255).astype(np.uint8); b = Image.fromarray(base, 'RGBA'); return Image.alpha_composite(b, c)
W, H = 900, 760; cast = Image.new('RGBA', (W, H)); hero = Image.open(HERO).convert('RGBA'); hero = trim(hero); hero = hero.resize((int(hero.width * 720 / hero.height), 720), Image.LANCZOS); hero = edge(hero, 6)
pl = [(.0, .985, 300), (1., .985, 310), (.93, .46, 230)]
for i in (2, 0, 1):
    im = trim(Image.open(PETS[i]).convert('RGBA')); x, y, h = pl[i]; w = int(im.width * h / im.height); im = im.resize((w, h), Image.LANCZOS); im = im.transpose(Image.FLIP_LEFT_RIGHT) if i else im; cast.alpha_composite(edge(im, 5), (int((W - w - 20) * x) + 2, max(0, int(H * y) - h - 16)))
cast.alpha_composite(hero, ((W - hero.width) // 2, H - hero.height - 2))
title = trim(Image.open(T_).convert('RGBA')); title = title.resize((980, int(title.height * 980 / title.width)), Image.LANCZOS)
s = open(HTML).read()
for k, v in (('SKY', b64(Image.open(SKY).convert('RGB').resize((900, 900), Image.LANCZOS), 72)), ('CAST', b64(cast, 78)), ('TITLE', b64(title, 80))): s, n = re.subn(r'(<img[^>]*data-k="%s"[^>]*? src=")[^"]*"' % k, lambda m: m[1] + v + '"', s); assert n == 1, k
open(HTML + '.tmp', 'w').write(s); os.replace(HTML + '.tmp', HTML); title.save(OUT + '/_title.png'); cast.save(OUT + '/_cast.png'); print(len(s))
