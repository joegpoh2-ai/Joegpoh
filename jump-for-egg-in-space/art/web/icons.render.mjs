// Turns flat SVG shapes into soft, lit "vinyl toy" pictures so menu art matches the baked 3D models.
// A picture is a list of layers, back to front. Each layer is inflated into a height field, lit by the same
// front-left sun as the game, and drops a violet contact shadow on the layers under it. One ink edge goes round the whole.
import { createRequire } from 'module';
import { existsSync } from 'fs';
const TOOLS = process.env.ART_TOOLS || '/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/x.js';
const req = createRequire(existsSync(new URL('./node_modules/sharp', import.meta.url)) ? import.meta.url : TOOLS);
export const sharp = req('sharp');
export const N = 512;                       // working size; art is drawn in a 256 x 256 box
const INK = [27, 20, 64];
const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v;
const sm = (a, b, v) => { v = clamp((v - a) / (b - a)); return v * v * (3 - 2 * v); };

export async function raster(svg, n = N) {
  const s = `<svg xmlns="http://www.w3.org/2000/svg" width="${n}" height="${n}" viewBox="0 0 256 256">${svg}</svg>`;
  return sharp(Buffer.from(s)).ensureAlpha().raw().toBuffer();
}
// distance to the nearest pixel outside the mask (inside = true) or to the mask (inside = false), Felzenszwalb
function edt(a, n, inside) {
  const INF = 1e9, g = new Float32Array(n * n), f = new Float32Array(n), v = new Int32Array(n), z = new Float32Array(n + 1), d = new Float32Array(n);
  for (let i = 0; i < n * n; i++) { const c = a[i] / 255, k = inside ? c : 1 - c; g[i] = k <= 0 ? 0 : k >= 1 ? INF : k * k * .25; }
  const line = (get, set) => {
    for (let q = 0; q < n; q++) f[q] = get(q);
    let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
    for (let q = 1; q < n; q++) { let s; do { const r = v[k]; s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r); } while (s <= z[k] && --k > -1); k++; v[k] = q; z[k] = s; z[k + 1] = INF; }
    k = 0; for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; const r = v[k]; d[q] = (q - r) * (q - r) + f[r]; }
    for (let q = 0; q < n; q++) set(q, d[q]);
  };
  for (let x = 0; x < n; x++) line(q => g[q * n + x], (q, w) => { g[q * n + x] = w; });
  for (let y = 0; y < n; y++) line(q => g[y * n + q], (q, w) => { g[y * n + q] = w; });
  for (let i = 0; i < n * n; i++) g[i] = Math.sqrt(g[i]);
  return g;
}
function blur(src, n, r) {                  // three box passes, close enough to a gaussian
  let a = src, b = new Float32Array(n * n); const w = Math.max(1, Math.round(r)), k = 1 / (2 * w + 1);
  for (let pass = 0; pass < 3; pass++) for (let dir = 0; dir < 2; dir++) {
    const o = new Float32Array(n * n), st = dir ? n : 1, ln = dir ? 1 : n;
    for (let j = 0; j < n; j++) { const s = j * ln; let acc = 0;
      for (let q = -w; q <= w; q++) acc += a[s + clamp(q, 0, n - 1) * st];
      for (let q = 0; q < n; q++) { o[s + q * st] = acc * k; acc += a[s + Math.min(n - 1, q + w + 1) * st] - a[s + Math.max(0, q - w) * st]; } }
    a = o; }
  return a;
}
// balloon height: solve a small Poisson problem inside the mask, coarse to fine
function balloon(a, n) {
  let h = null, m = 0;
  for (const s of [32, 64, 128, 256]) {
    const f = n / s, mk = new Float32Array(s * s), u = new Float32Array(s * s);
    for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) { let t = 0; for (let j = 0; j < f; j += Math.max(1, f >> 2)) for (let i = 0; i < f; i += Math.max(1, f >> 2)) t += a[(y * f + j) * n + x * f + i]; const c = Math.ceil(f / Math.max(1, f >> 2)); mk[y * s + x] = t / (c * c) > 127 ? 1 : 0; if (h) u[y * s + x] = h[(y >> 1) * m + (x >> 1)] * mk[y * s + x]; }
    const rhs = 4 / (s * s) * 4, it = s === 32 ? 120 : s === 256 ? 24 : 50, w = 1.7;
    for (let k = 0; k < it; k++) { const ww = k < it - 4 ? w : 1; for (let y = 1; y < s - 1; y++) for (let x = 1 + ((y + k) & 1); x < s - 1; x += 1) { const i = y * s + x; if (mk[i]) u[i] += ww * ((u[i - 1] + u[i + 1] + u[i - s] + u[i + s] + rhs) * .25 - u[i]); } }
    h = u; m = s;
  }
  const o = new Float32Array(n * n), f = m / n;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const X = clamp((x + .5) * f - .5, 0, m - 1.001), Y = clamp((y + .5) * f - .5, 0, m - 1.001), i = X | 0, j = Y | 0, p = X - i, q = Y - j, k = j * m + i;
    o[y * n + x] = Math.sqrt(Math.max(0, (h[k] * (1 - p) + h[k + 1] * p) * (1 - q) + (h[k + m] * (1 - p) + h[k + m + 1] * p) * q)) * n * .5; }
  return o;
}
/* layer: { svg, puff: 0..1.4 roundness of the whole shape, bev: rounded edge in 256-px units, gloss: 0..1, drop: 0..1 contact shadow,
            glow: true for unlit shapes, tex: 0..1 painterly mottling } */
export async function picture(layers, { ink = 8, n = N, fit = true } = {}) {
  if (fit) { // scale the drawing so it fills its cell and the ink edge is never cut
    const q = 200, d = await sharp(Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${q}" height="${q}" viewBox="-172 -172 600 600">${layers.map(x => x.svg).join('')}</svg>`)).ensureAlpha().raw().toBuffer();
    let x0 = q, x1 = 0, y0 = q, y1 = 0; for (let y = 0; y < q; y++) for (let x = 0; x < q; x++) if (d[(y * q + x) * 4 + 3] > 40) { x0 = Math.min(x0, x); x1 = Math.max(x1, x + 1); y0 = Math.min(y0, y); y1 = Math.max(y1, y + 1); }
    const box = [x0 * 3 - 172, y0 * 3 - 172, (x1 - x0) * 3, (y1 - y0) * 3], k = Math.min(1.25, (256 - 2 * ink - 6) / Math.max(box[2], box[3]));
    layers = layers.map(x => ({ ...x, svg: `<g transform="translate(${128 - (box[0] + box[2] / 2) * k} ${128 - (box[1] + box[3] / 2) * k}) scale(${k})">${x.svg}</g>` }));
  }
  const C = new Float32Array(n * n * 3), A = new Float32Array(n * n), px = n / 256;
  const L = (() => { const v = [-.46, -.66, .60], l = Math.hypot(...v); return v.map(x => x / l); })();
  const H = (() => { const v = [L[0], L[1], L[2] + 1], l = Math.hypot(...v); return v.map(x => x / l); })();
  for (const ly of layers) {
    const { svg, puff = .9, bev = 6, gloss = .5, drop = .55, glow = false, tex = .5 } = ly, d = await raster(svg, n), a = new Float32Array(n * n);
    for (let i = 0; i < n * n; i++) a[i] = d[i * 4 + 3];
    if (drop) { // contact shadow on what is already painted
      const s = blur(a, n, 7 * px), ox = Math.round(4 * px), oy = Math.round(7 * px);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * n + x; if (!A[i]) continue; const X = x - ox, Y = y - oy; if (X < 0 || Y < 0) continue; const t = s[Y * n + X] / 255 * drop; C[i * 3] *= 1 - t * .72; C[i * 3 + 1] *= 1 - t * .80; C[i * 3 + 2] *= 1 - t * .52; } }
    let h = null;
    if (!glow) {
      h = puff ? balloon(a, n) : new Float32Array(n * n); const e = edt(a, n, true), R = bev * px;
      for (let i = 0; i < n * n; i++) { const k = Math.min(1, e[i] / R); h[i] = h[i] * puff + (R ? Math.sqrt(1 - (1 - k) * (1 - k)) * R : 0); }
      h = blur(h, n, 1.6 * px);
    }
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const i = y * n + x, al = a[i] / 255; if (!al) continue; let r = d[i * 4] / 255, g = d[i * 4 + 1] / 255, b = d[i * 4 + 2] / 255;
      if (!glow) {
        const x0 = Math.max(0, x - 1), x1 = Math.min(n - 1, x + 1), y0 = Math.max(0, y - 1), y1 = Math.min(n - 1, y + 1);
        let nx = -(h[y * n + x1] - h[y * n + x0]) / 2, ny = -(h[y1 * n + x] - h[y0 * n + x]) / 2, nz = 1; const l = 1 / Math.hypot(nx, ny, nz); nx *= l; ny *= l; nz *= l;
        const mott = tex * .035 * (Math.sin(x / px * .11 + Math.sin(y / px * .07) * 2) + Math.sin(y / px * .13 + x / px * .05 + 1.7));
        const nl = nx * L[0] + ny * L[1] + nz * L[2], k = sm(-.35, .72, nl + mott);
        // shadow turns violet, light turns warm, a cool rim from the lower right keeps the dark side alive
        const sr = .43 + .57 * k, sg = .34 + .66 * k, sb = .60 + .40 * k, w = sm(.62, 1, nl) * .10;
        const rim = sm(.45, .95, nx * .62 + ny * .55 + (1 - nz) * .35) * .22;
        r = r * sr; g = g * sg; b = b * sb;
        r += (1 - r) * w + rim * .45 * (1 - r); g += (1 - g) * w * .9 + rim * .70 * (1 - g); b += (1 - b) * w * .55 + rim * (1 - b);
        const s = Math.max(0, nx * H[0] + ny * H[1] + nz * H[2]), sp = sm(.965, .992, s) * gloss * .85 * (nz < .985 ? 1 : 0);
        r += (1 - r) * sp; g += (1 - g) * sp; b += (1 - b) * sp;
      }
      const o = A[i], t = al + o * (1 - al);
      C[i * 3] = (r * al + C[i * 3] * o * (1 - al)) / t; C[i * 3 + 1] = (g * al + C[i * 3 + 1] * o * (1 - al)) / t; C[i * 3 + 2] = (b * al + C[i * 3 + 2] * o * (1 - al)) / t; A[i] = t;
    }
  }
  const o = Buffer.alloc(n * n * 4);
  for (let i = 0; i < n * n; i++) { for (let c = 0; c < 3; c++) o[i * 4 + c] = clamp(C[i * 3 + c]) * 255; o[i * 4 + 3] = A[i] * 255; }
  return edge(o, n, ink);
}
// the shared ink edge; also used for renders of the real models (transparent PNG in, inked RGBA out)
export function edge(o, n, ink) {
  if (!ink) return o; const a = new Float32Array(n * n); for (let i = 0; i < n * n; i++) a[i] = o[i * 4 + 3];
  const e = edt(a, n, false), R = ink * n / 256;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * n + x, w = R * (1 + .14 * Math.sin(x / n * 9 + y / n * 7)), k = a[i] / 255, m = clamp(w - e[i] + .5), t = Math.max(k, m); if (!t) continue; for (let c = 0; c < 3; c++) o[i * 4 + c] = o[i * 4 + c] * k + INK[c] * (1 - k); o[i * 4 + 3] = t * 255; }
  return o;
}
