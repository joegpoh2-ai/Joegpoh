"""m.py - measures pictures, to hold our renders against a reference by numbers.
    python3 tools/m.py picture [picture ...]
Per picture: median of the light and dark lawn squares (sRGB), then brightness L, spread sd, saturation S and the 5th / 95th percentile of L for the top, middle and bottom of the frame (the outer sixth on each side is left out: that is where buttons sit).
What the reference park measures: lawn light (90 238 5), dark (39 224 4); top L .51 S .55, middle L .58 S .65, bottom L .60 S .90."""
import sys, numpy as np
from PIL import Image
def px(im, w): return np.asarray(im.convert('RGB').resize((w, max(1, int(w * im.height / im.width)))))
def lawn(im):
    a = px(im, 1600).astype(int); p = a[int(a.shape[0] * .58):].reshape(-1, 3); g = p[(p[:, 1] > 150) & (p[:, 1] > p[:, 0] * 1.6) & (p[:, 1] > p[:, 2] * 3)]
    if len(g) < 500: return 'no lawn'
    m = np.median(g[:, 0]); return 'lawn light %s dark %s' % (np.median(g[g[:, 0] > m], 0).astype(int), np.median(g[g[:, 0] <= m], 0).astype(int))
def bands(im):
    a = px(im, 400).astype(float) / 255; H = a.shape[0]
    for n, y0, y1 in (('top', 0, .35), ('middle', .35, .6), ('bottom', .6, 1)):
        p = a[int(H * y0):int(H * y1), 66:334].reshape(-1, 3); L = p @ [.299, .587, .114]; mx = p.max(1); S = (mx - p.min(1)) / np.maximum(mx, 1e-3)
        yield '%-6s L %.2f sd %.2f S %.2f p5 %.2f p95 %.2f' % (n, L.mean(), L.std(), S.mean(), *np.percentile(L, (5, 95)))
for f in sys.argv[1:]:
    im = Image.open(f); print(f, im.size, lawn(im)); print('\n'.join('   ' + b for b in bands(im)))
