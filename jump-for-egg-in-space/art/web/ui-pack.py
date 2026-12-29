"""ui-pack.py - packs the rendered menu pictures and writes the cell tables into src/ui.js.
   $PY art/web/ui-pack.py <folder with icon PNGs> <folder with card_<n>.png> [src/ui.js]      -> assets/icons.webp, assets/cards.webp"""
import sys, os, glob, json, re
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(HERE + '/../..'); IC, CA = sys.argv[1], sys.argv[2]; JS = sys.argv[3] if len(sys.argv) > 3 else ROOT + '/src/ui.js'; OUTD = os.environ.get('OUTD', ROOT + '/assets')
SIZE = [('gem-', 72), ('land-', 132), ('bar-', 168), ('degg-', 136), ('tegg-', 176), ('dragon-', 208), ('up-', 172), ('', 164)]; BIG = {'egg': 200, 'bar': 200, 'auto': 120, 'point': 100, 'cash': 180, 'arm': 180, 'paw': 180, 'gift': 180, 'clover': 180}
W, GAP = 2048, 4; cells = []
for f in sorted(glob.glob(IC + '/*.png')):
    n = os.path.basename(f)[:-4]
    if n.endswith(('_b', '_i')) or n.startswith('bar-'): continue # the weights are photographed from the real models by EGG.ui.studio()
    s = BIG.get(n) or next(s for p, s in SIZE if n.startswith(p)); cells.append((s, n, f))
cells.sort(key=lambda c: (-c[0], c[1])); x = y = h = 0; put = []
for s, n, f in cells:
    if x + s + GAP > W: x, y, h = 0, y + h, 0
    put.append((x + 2, y + 2, s, n, f)); x += s + GAP; h = max(h, s + GAP)
H = y + h; A = Image.new('RGBA', (W, H), (21, 12, 43, 0)); M = {}
def deep(im): # the cut stones are lit too hard for 20 px: more colour, less white
    a = np.asarray(im).astype(float) / 255; l = a[..., :3].min(-1, keepdims=True); c = np.clip((a[..., :3] - l * .55) ** 1.25 * 1.18 + .02, 0, 1); a[..., :3] = c; return Image.fromarray((a * 255).astype('uint8'), 'RGBA')
for X, Y, s, n, f in put: im = Image.open(f).convert('RGBA'); im = deep(im) if n.startswith('gem-') and n != 'gem-plain' else im; A.paste(im.resize((s, s), Image.LANCZOS), (X, Y)); M[re.sub(r'^(gem|land|bar|degg|tegg|dragon|up)-', r'\1/', n)] = [X, Y, s]
tmp = OUTD + '/.icons.tmp.webp'; A.save(tmp, 'WEBP', quality=84, alpha_quality=92, method=6); os.replace(tmp, OUTD + '/icons.webp'); print('icons', W, H, len(M), os.path.getsize(OUTD + '/icons.webp'))
cards = sorted(glob.glob(CA + '/card_*.png'), key=lambda f: int(re.search(r'(\d+)\.png', f)[1])); C = {}
if cards:
    cw, ch, cols = 344, 504, 5; B = Image.new('RGB', (cols * cw, -(-len(cards) // cols) * ch))
    for f in cards: i = int(re.search(r'(\d+)\.png', f)[1]); B.paste(Image.open(f).convert('RGB').resize((cw, ch), Image.LANCZOS), (i % cols * cw, i // cols * ch)); C[i] = 1
    tmp = OUTD + '/.cards.tmp.webp'; B.save(tmp, 'WEBP', quality=80, method=6); os.replace(tmp, OUTD + '/cards.webp'); print('cards', B.size, len(C), os.path.getsize(OUTD + '/cards.webp'))
if os.path.exists(JS):
    s = open(JS).read(); s = re.sub(r'/\*ATLAS\*/.*?/\*END\*/', lambda m: '/*ATLAS*/' + json.dumps({'w': W, 'h': H, 'map': M}, separators=(',', ':')) + '/*END*/', s, flags=re.S); s = re.sub(r'/\*CARDS\*/.*?/\*END\*/', lambda m: '/*CARDS*/' + json.dumps({'n': len(cards), 'cols': 5, 'rows': -(-len(cards) // 5)}) + '/*END*/', s, flags=re.S)
    open(JS + '.tmp', 'w').write(s); os.replace(JS + '.tmp', JS)
