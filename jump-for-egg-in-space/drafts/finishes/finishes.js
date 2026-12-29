/* finishes.js - the ten pet finishes, for any pet made with EGG.petKit.  window.EGG.finishes   (load after pets-material.js; replaces pets-look.js)

   EGG.finishes.apply(pet, key, opts)   pet from EGG.petKit.make(). key: a FINISHES key of EGG.data ('gold' 'frozen' 'candy' 'lava' 'neon' 'crystal' 'shadow' 'rainbow' 'galaxy'), 'plain' / null
                                        for the normal look, or 'flame' (only for the giants). Can be called again at any time; face, colours and clips stay as they are
        opts.big      true for giants of 10 units and more: finer pattern, more facets, slower movement
   EGG.finishes.remove(pet)             back to the plain pet. pet.dispose() cleans up by itself
   EGG.finishes.colossal(pet, key)      the same as apply with { big: true }
   EGG.finishes.update(dt, camera)      once a frame: glints, embers, cold mist, smoke, little stars. ONE draw call for all pets together. Without it the finishes still look right, only these are missing
   EGG.finishes.css(key)                { name, color, light, dark, glow, grad, edge } for menus. grad is a ready CSS background
   EGG.finishes.warm(renderer, scene, camera)   compiles all programs in small steps while the start screen is up -> Promise, so that the first Galaxy pet does not stutter
   EGG.finishes.KEYS, pet.finish        names; what a pet wears now
   EGG.finishes.quality                 1 full, .5 half the glints, 0 none

   Draw calls: 1 for each pet, 2 for frozen (ice shell) and shadow (smoke shell). Bodies are opaque, so nothing has to be sorted.
   Crystal and Neon wear a cut-gem version of the body (about 500 big flat facets instead of 2,000 triangles), made here once for each body. pets.js must not thin it out again: geometry.userData.lo is ready. */
(function () {
  const T = window.THREE, EGG = window.EGG = window.EGG || {}, V3 = T.Vector3, F = {}, TAU = Math.PI * 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const rnd = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const TIME = { get value() { return window.toyMaterial.time.value; } };     // the game's one clock, moved on by stage.update

  /* ---------- a small block of noise that tiles in 3D: r and a = big soft clouds, g = finer clouds, b = bubbles ---------- */
  let NOISE = null;
  function noise() {
    if (NOISE) return NOISE; const N = 32, d = new Uint8Array(N * N * N * 4), r = rnd(77);
    const lattice = f => { const L = new Float32Array(f * f * f); for (let i = 0; i < L.length; i++) L[i] = r(); return (x, y, z) => { x *= f / N; y *= f / N; z *= f / N; const X = x | 0, Y = y | 0, Z = z | 0, s = t => t * t * (3 - 2 * t), a = s(x - X), b = s(y - Y), c = s(z - Z), q = (i, j, k) => L[(X + i) % f + ((Y + j) % f) * f + ((Z + k) % f) * f * f], m = (p, w, t) => p + (w - p) * t; return m(m(m(q(0, 0, 0), q(1, 0, 0), a), m(q(0, 1, 0), q(1, 1, 0), a), b), m(m(q(0, 0, 1), q(1, 0, 1), a), m(q(0, 1, 1), q(1, 1, 1), a), b), c); }; };
    const A = lattice(4), A2 = lattice(8), B = lattice(8), B2 = lattice(16), C = lattice(4), C2 = lattice(8); let i = 0; const u = v => clamp(Math.round((v - .5) * 1.7 * 255 + 127), 0, 255);
    for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const b = B(x, y, z) * .65 + B2(x, y, z) * .35; d[i++] = u(A(x, y, z) * .72 + A2(x, y, z) * .28); d[i++] = u(b); d[i++] = u(1 - Math.abs(B(y, z, x) * 2 - 1)); d[i++] = u(C(x, y, z) * .75 + C2(x, y, z) * .25); }
    NOISE = new T.Data3DTexture(d, N, N, N); NOISE.format = T.RGBAFormat; NOISE.type = T.UnsignedByteType; NOISE.minFilter = NOISE.magFilter = T.LinearFilter; NOISE.wrapS = NOISE.wrapT = NOISE.wrapR = T.RepeatWrapping; NOISE.unpackAlignment = 1; NOISE.needsUpdate = true; return NOISE;
  }

  /* ---------- geometry ---------- */
  const ATLAS = new WeakMap(); function pixels(tex) { let a = ATLAS.get(tex); if (a) return a; const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const x = c.getContext('2d', { willReadFrequently: true }); try { x.drawImage(tex.image, 0, 0, N, N); a = x.getImageData(0, 0, N, N).data; } catch (e) { a = new Uint8ClampedArray(N * N * 4).fill(150); } ATLAS.set(tex, a); return a; }
  /* the pet as plain welded triangles: P positions, N smooth normals, I triangles, src = one original vertex for each welded one */
  function weld(g) {
    const p = g.attributes.position, n = g.attributes.normal, ix = g.index.array, m = new Map(), to = new Int32Array(p.count), P = [], N = [], src = [];
    for (let i = 0; i < p.count; i++) { const k = ((Math.round(p.getX(i) * 4000) + 32768) * 65536 + Math.round(p.getY(i) * 4000) + 32768) * 65536 + Math.round(p.getZ(i) * 4000) + 32768; let j = m.get(k); if (j === undefined) { j = src.length; m.set(k, j); src.push(i); P.push(p.getX(i), p.getY(i), p.getZ(i)); N.push(0, 0, 0); } to[i] = j; N[j * 3] += n.getX(i); N[j * 3 + 1] += n.getY(i); N[j * 3 + 2] += n.getZ(i); }
    const I = [], O = []; for (let i = 0; i < ix.length; i += 3) { const a = to[ix[i]], b = to[ix[i + 1]], c = to[ix[i + 2]]; if (a !== b && b !== c && a !== c) { I.push(a, b, c); O.push(i); } }
    for (let i = 0; i < N.length; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; N[i] /= l; N[i + 1] /= l; N[i + 2] /= l; } return { P, N, I, O, src };
  }
  /* fewer, bigger, flatter triangles (quadric edge collapse). The result is a real cut stone, not a pattern painted on a round one */
  function cut(W, target) {
    const P = Float64Array.from(W.P), I = Int32Array.from(W.I), nv = P.length / 3, nt = I.length / 3, Q = new Float64Array(nv * 10), VT = Array.from({ length: nv }, () => []), live = new Uint8Array(nt).fill(1), stamp = new Int32Array(nv), dead = new Uint8Array(nv), q = new Float64Array(10), best = new Float64Array(3), m = new Float64Array(3), mark = new Int32Array(nv); let tick = 0;
    const plane = (v, a, b, c, d, w) => { v *= 10; Q[v] += a * a * w; Q[v + 1] += a * b * w; Q[v + 2] += a * c * w; Q[v + 3] += a * d * w; Q[v + 4] += b * b * w; Q[v + 5] += b * c * w; Q[v + 6] += b * d * w; Q[v + 7] += c * c * w; Q[v + 8] += c * d * w; Q[v + 9] += d * d * w; };
    const nrm = (a, b, c) => { a *= 3; b *= 3; c *= 3; const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2]; m[0] = uy * vz - uz * vy; m[1] = uz * vx - ux * vz; m[2] = ux * vy - uy * vx; return Math.hypot(m[0], m[1], m[2]); };
    const E = new Map(); for (let t = 0; t < nt; t++) { const a = I[t * 3], b = I[t * 3 + 1], c = I[t * 3 + 2], l = nrm(a, b, c) || 1e-12, x = m[0] / l, y = m[1] / l, z = m[2] / l, d = -(x * P[a * 3] + y * P[a * 3 + 1] + z * P[a * 3 + 2]); for (let j = 0; j < 3; j++) { const v = I[t * 3 + j], u = I[t * 3 + (j + 1) % 3], k = v < u ? v * nv + u : u * nv + v; VT[v].push(t); plane(v, x, y, z, d, l); E.set(k, (E.get(k) || 0) + 1); } }
    let cap = 8192, hn = 0, hk = new Float64Array(cap), hs = new Int32Array(cap); const ea = [], eb = [], es = [], et = [], ex = [];       // heap of edges, cheapest first; an edge is out of date when the stamp of an end has moved on
    const push = (k, id) => { if (hn === cap) { cap *= 2; const a = new Float64Array(cap), b = new Int32Array(cap); a.set(hk); b.set(hs); hk = a; hs = b; } let i = hn++; while (i) { const p = i - 1 >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hs[i] = hs[p]; i = p; } hk[i] = k; hs[i] = id; };
    const pop = () => { const r = hs[0], k = hk[--hn], id = hs[hn]; let i = 0; for (;;) { let c = i * 2 + 1; if (c >= hn) break; if (c + 1 < hn && hk[c + 1] < hk[c]) c++; if (k <= hk[c]) break; hk[i] = hk[c]; hs[i] = hs[c]; i = c; } hk[i] = k; hs[i] = id; return r; };
    let be = 0; const err = (x, y, z) => q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9], attempt = (x, y, z) => { const e = err(x, y, z); if (e < be) { be = e; best[0] = x; best[1] = y; best[2] = z; } };
    const edge = (a, b) => { for (let i = 0; i < 10; i++) q[i] = Q[a * 10 + i] + Q[b * 10 + i]; const A = a * 3, B = b * 3, mx = (P[A] + P[B]) / 2, my = (P[A + 1] + P[B + 1]) / 2, mz = (P[A + 2] + P[B + 2]) / 2, L = Math.hypot(P[A] - P[B], P[A + 1] - P[B + 1], P[A + 2] - P[B + 2]); be = 1e9; attempt(mx, my, mz); attempt(P[A], P[A + 1], P[A + 2]); attempt(P[B], P[B + 1], P[B + 2]);
      const c0 = q[4] * q[7] - q[5] * q[5], c1 = q[1] * q[7] - q[5] * q[2], c2 = q[1] * q[5] - q[4] * q[2], det = q[0] * c0 - q[1] * c1 + q[2] * c2; if (Math.abs(det) > 1e-9) { const bx = -q[3], by = -q[6], bz = -q[8], x = (bx * c0 - q[1] * (by * q[7] - q[5] * bz) + q[2] * (by * q[5] - q[4] * bz)) / det, y = (q[0] * (by * q[7] - q[5] * bz) - bx * c1 + q[2] * (q[1] * bz - by * q[2])) / det, z = (q[0] * (q[4] * bz - by * q[5]) - q[1] * (q[1] * bz - by * q[2]) + bx * c2) / det; if (Math.hypot(x - mx, y - my, z - mz) < L * .9) attempt(x, y, z); }
      const id = ea.length; ea.push(a); eb.push(b); es.push(stamp[a]); et.push(stamp[b]); ex.push(best[0], best[1], best[2]); push(Math.max(0, be) + L * L * L * L * .02, id); };
    for (const [k, n] of E) if (n === 1) { const a = Math.floor(k / nv), b = k % nv, t = VT[a].find(t => VT[b].includes(t)), lx = P[b * 3] - P[a * 3], ly = P[b * 3 + 1] - P[a * 3 + 1], lz = P[b * 3 + 2] - P[a * 3 + 2], w = nrm(I[t * 3], I[t * 3 + 1], I[t * 3 + 2]) * 3, x = ly * m[2] - lz * m[1], y = lz * m[0] - lx * m[2], z = lx * m[1] - ly * m[0], l = Math.hypot(x, y, z) || 1e-12, d = -(x * P[a * 3] + y * P[a * 3 + 1] + z * P[a * 3 + 2]) / l; plane(a, x / l, y / l, z / l, d, w); plane(b, x / l, y / l, z / l, d, w); }
    for (const k of E.keys()) edge(Math.floor(k / nv), k % nv);
    const has = (t, v) => I[t * 3] === v || I[t * 3 + 1] === v || I[t * 3 + 2] === v, old = []; let count = nt;
    while (count > target && hn) {
      const id = pop(), a = ea[id], b = eb[id]; if (dead[a] || dead[b] || stamp[a] !== es[id] || stamp[b] !== et[id]) continue; const Ta = VT[a], Tb = VT[b]; let shared = 0, common = 0; tick += 2; for (const t of Ta) { if (has(t, b)) shared++; for (let j = 0; j < 3; j++) mark[I[t * 3 + j]] = tick; } for (const t of Tb) for (let j = 0; j < 3; j++) { const v = I[t * 3 + j]; if (v !== a && v !== b && mark[v] === tick) { mark[v] = tick + 1; common++; } } if (common > 2 || common !== shared) { tick++; continue; } tick++;
      old.length = 0; for (const T of [Ta, Tb]) for (const t of T) if (!(has(t, a) && has(t, b))) { const l = nrm(I[t * 3], I[t * 3 + 1], I[t * 3 + 2]); old.push(t, m[0], m[1], m[2], l); }
      const A = a * 3, B = b * 3, k0 = P[A], k1 = P[A + 1], k2 = P[A + 2], k3 = P[B], k4 = P[B + 1], k5 = P[B + 2]; P[A] = P[B] = ex[id * 3]; P[A + 1] = P[B + 1] = ex[id * 3 + 1]; P[A + 2] = P[B + 2] = ex[id * 3 + 2]; let bad = false; for (let i = 0; i < old.length && !bad; i += 5) { const t = old[i], l = nrm(I[t * 3], I[t * 3 + 1], I[t * 3 + 2]) * old[i + 4]; bad = l < 1e-14 || m[0] * old[i + 1] + m[1] * old[i + 2] + m[2] * old[i + 3] < .25 * l; } if (bad) { P[A] = k0; P[A + 1] = k1; P[A + 2] = k2; P[B] = k3; P[B + 1] = k4; P[B + 2] = k5; continue; }
      const keep = []; for (const t of Ta) if (has(t, b)) { live[t] = 0; count--; for (let j = 0; j < 3; j++) { const v = I[t * 3 + j]; if (v !== a && v !== b) VT[v].splice(VT[v].indexOf(t), 1); } } else keep.push(t); for (const t of Tb) if (live[t]) { for (let j = 0; j < 3; j++) if (I[t * 3 + j] === b) I[t * 3 + j] = a; keep.push(t); } VT[a] = keep; VT[b] = []; dead[b] = 1; stamp[a]++; for (let i = 0; i < 10; i++) Q[a * 10 + i] += Q[b * 10 + i];
      tick += 2; for (const t of keep) for (let j = 0; j < 3; j++) { const v = I[t * 3 + j]; if (v !== a && mark[v] !== tick) { mark[v] = tick; edge(a, v); } } }
    const out = []; for (let t = 0; t < nt; t++) if (live[t]) out.push(I[t * 3], I[t * 3 + 1], I[t * 3 + 2]); return { P, I: out };
  }
  const near = (P, x, y, z) => { let b = 1e9, j = 0; for (let i = 0; i < P.length; i += 3) { const u = P[i] - x, v = P[i + 1] - y, w = P[i + 2] - z, d = u * u + v * v + w * w; if (d < b) { b = d; j = i; } } return j / 3; };
  /* collects corners that carry everything a pet vertex has; `v` = the original vertex that lends skin, colour table and face flag */
  function Sink(g) {
    const A = g.attributes, o = { p: [], n: [], v: [], pv: [], z: [], e: [], grow: [], count: 0, add(x, y, z, nx, ny, nz, v, zone, edge, grow, pv) { o.p.push(x, y, z); o.n.push(nx * 127, ny * 127, nz * 127, 0); o.v.push(v); o.pv.push(pv === undefined ? v : pv); o.z.push(...(zone || [0, 0, 0, 0])); o.e.push(...(edge || [9, 9, 9])); o.grow.push(...(grow || [0, 0, 0, 0])); return o.count++; },
      build(index) { const q = new T.BufferGeometry(), n = o.count, pick = (a, k, C, w) => { const r = new C(n * k); for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) r[i * k + j] = a.array[(w || o.v)[i] * k + j]; return r; }; q.setAttribute('position', new T.BufferAttribute(new Float32Array(o.p), 3)); q.setAttribute('normal', new T.BufferAttribute(new Int8Array(o.n), 4, true)); q.setAttribute('uv', new T.BufferAttribute(pick(A.uv, 2, Float32Array), 2)); q.setAttribute('aPal', new T.BufferAttribute(pick(A.aPal, 1, Uint8Array, o.pv), 1)); const f = pick(A.aFace, 1, Uint8Array, o.pv); for (let i = 0; i < n; i++) if (o.grow[i * 4]) f[i] = 0; q.setAttribute('aFace', new T.BufferAttribute(f, 1)); q.setAttribute('skinIndex', new T.BufferAttribute(pick(A.skinIndex, 4, Uint8Array), 4)); q.setAttribute('skinWeight', new T.BufferAttribute(pick(A.skinWeight, 4, Float32Array), 4)); q.setAttribute('aZone', new T.BufferAttribute(new Uint8Array(o.z), 4, true)); q.setAttribute('aEdge', new T.BufferAttribute(new Float32Array(o.e), 3)); q.setAttribute('aGrow', new T.BufferAttribute(new Uint8Array(o.grow), 4, true)); const ix = index || Array.from({ length: n }, (_, i) => i); q.setIndex(new T.BufferAttribute(new Uint16Array(ix), 1)); q.computeBoundingBox(); q.computeBoundingSphere(); q.boundingSphere.radius *= 1.35; return q; } }; return o;
  }
  const flatN = (a, b, c) => { const x = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), y = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), z = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), l = Math.hypot(x, y, z) || 1e-9; return [x / l, y / l, z / l, l / 2]; };
  /* flat facets with their own colour share, random number and the distance to each edge (only edges with a real corner count) */
  function facets(g, S, W, C, o) {
    const nt = C.I.length / 3, P = C.P, at = i => [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], N = [], M = [], E = new Map(), px = pixels(o.atlas), A = g.attributes, uv = A.uv, ix = g.index.array, sum = new Float32Array(nt * 4), srcOf = new Map(), r = rnd(5);
    for (let t = 0; t < nt; t++) { const a = at(C.I[t * 3]), b = at(C.I[t * 3 + 1]), c = at(C.I[t * 3 + 2]), n = flatN(a, b, c); N.push(n); M.push([(a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3]); for (let j = 0; j < 3; j++) { const p = C.I[t * 3 + j], q = C.I[t * 3 + (j + 1) % 3], k = p < q ? p * 65536 + q : q * 65536 + p; (E.get(k) || E.set(k, []).get(k)).push(t); } }
    const texel = v => { const x = clamp(uv.getX(v) * 256 | 0, 0, 255), y = clamp(uv.getY(v) * 256 | 0, 0, 255), i = (y * 256 + x) * 4; return [px[i], px[i + 1], px[i + 2]]; }, best = new Float32Array(nt).fill(1e9), who = new Int32Array(nt), F6 = new Float32Array(nt * 6); for (let t = 0; t < nt; t++) for (let j = 0; j < 3; j++) { F6[t * 6 + j] = M[t][j]; F6[t * 6 + 3 + j] = N[t][j]; }
    W.O.forEach((i0, k) => { const a = ix[i0], b = ix[i0 + 1], c = ix[i0 + 2], i = W.I[k * 3] * 3, j = W.I[k * 3 + 1] * 3, l = W.I[k * 3 + 2] * 3, x = (W.P[i] + W.P[j] + W.P[l]) / 3, y = (W.P[i + 1] + W.P[j + 1] + W.P[l + 1]) / 3, z = (W.P[i + 2] + W.P[j + 2] + W.P[l + 2]) / 3, n = flatN([W.P[i], W.P[i + 1], W.P[i + 2]], [W.P[j], W.P[j + 1], W.P[j + 2]], [W.P[l], W.P[l + 1], W.P[l + 2]]); let bd = 1e9, bt = 0;
      for (let t = 0, f = 0; t < nt; t++, f += 6) { const dx = F6[f] - x, dy = F6[f + 1] - y, dz = F6[f + 2] - z, d = dx * dx + dy * dy + dz * dz + .012 * (1 - n[0] * F6[f + 3] - n[1] * F6[f + 4] - n[2] * F6[f + 5]); if (d < bd) { bd = d; bt = t; } if (d < best[t]) { best[t] = d; who[t] = k; } }
      const w = n[3], ca = texel(a), cb = texel(b), cc = texel(c); for (let h = 0; h < 3; h++) sum[bt * 4 + h] += (ca[h] + cb[h] + cc[h]) / 3 * w; sum[bt * 4 + 3] += w; });
    const cosE = Math.cos((o.angle || 14) * Math.PI / 180), owner = new Int32Array(P.length / 3).fill(-1);
    for (let t = 0; t < nt; t++) { const id = [C.I[t * 3], C.I[t * 3 + 1], C.I[t * 3 + 2]], q = id.map(at), n = N[t], w = sum[t * 4 + 3], i0 = W.O[who[t]], lend = ix[i0], z = w > 0 ? [0, 1, 2].map(h => sum[t * 4 + h] / w) : texel(lend); z.push(o.fine ? clamp(n[3] * 2 / Math.max(...[0, 1, 2].map(j => Math.hypot(...[0, 1, 2].map(c => q[j][c] - q[(j + 1) % 3][c])))) / .11, .3, 1) * 255 : r() * 255);
      const len = j => Math.hypot(q[(j + 1) % 3][0] - q[(j + 2) % 3][0], q[(j + 1) % 3][1] - q[(j + 2) % 3][1], q[(j + 1) % 3][2] - q[(j + 2) % 3][2]), h = [0, 1, 2].map(j => { const p = id[(j + 1) % 3], s = id[(j + 2) % 3], L = E.get(p < s ? p * 65536 + s : s * 65536 + p), u = L.find(x => x !== t); return u === undefined || N[u][0] * n[0] + N[u][1] * n[1] + N[u][2] * n[2] < cosE ? 2 * n[3] / (len(j) || 1e-6) : 0; });
      for (let j = 0; j < 3; j++) { let v = owner[id[j]]; if (v < 0) v = owner[id[j]] = W.src[near(W.P, q[j][0], q[j][1], q[j][2])]; const e = [0, 1, 2].map(k => h[k] ? (k === j ? h[k] : 0) : 9); S.add(q[j][0], q[j][1], q[j][2], n[0], n[1], n[2], v, z, e, null, lend); } }
  }
  /* well spread places on the body. ok(i, x, y, z, nx, ny, nz) says where; returns original vertex numbers */
  function spots(g, n, ok, seed, gap) {
    const p = g.attributes.position, q = g.attributes.normal, L = [], out = [], r = rnd(seed || 3), a = new V3(), b = new V3(); for (let i = 0; i < p.count; i++) if (ok(i, p.getX(i), p.getY(i), p.getZ(i), q.getX(i), q.getY(i), q.getZ(i))) L.push(i); if (!L.length) return out;
    let tries = n * 14; while (out.length < n && tries-- > 0) { const i = L[r() * L.length | 0]; a.fromBufferAttribute(p, i); if (out.every(j => b.fromBufferAttribute(p, j).distanceTo(a) > gap)) out.push(i); } return out;
  }
  /* one crystal or icicle: a six-sided (n) stick with a cut point, flat sides */
  function spike(S, v, at, dir, len, rad, n, kind, tone, turn, base) {
    const d = dir.clone().normalize(), u = new V3(Math.abs(d.y) > .9 ? 1 : 0, Math.abs(d.y) > .9 ? 0 : 1, 0).cross(d).normalize(), w = d.clone().cross(u), ring = (h, r) => Array.from({ length: n }, (_, i) => { const a = (i + turn) / n * TAU, q = at.clone().addScaledVector(d, h).addScaledVector(u, Math.cos(a) * r).addScaledVector(w, Math.sin(a) * r); return [q.x, q.y, q.z]; }), R0 = ring(-rad * 1.6, rad * (base || .8)), R1 = ring(len * (kind === 3 ? .35 : .68), rad * (kind === 3 ? .62 : 1)), tip = at.clone().addScaledVector(d, len), t = [tip.x + u.x * rad * .25, tip.y + u.y * rad * .25, tip.z + u.z * rad * .25];
    const tri = (a, b, c, hs, zv) => { const m = flatN(a, b, c), K = [a, b, c], ar = m[3] * 2, L = j => Math.hypot(K[(j + 1) % 3][0] - K[(j + 2) % 3][0], K[(j + 1) % 3][1] - K[(j + 2) % 3][1], K[(j + 1) % 3][2] - K[(j + 2) % 3][2]) || 1e-6; K.forEach((k, j) => S.add(k[0], k[1], k[2], m[0], m[1], m[2], v, [178, 0, 0, (tone * 255 + zv * 90) % 255], [0, 1, 2].map(e => hs[e] ? (e === j ? ar / L(e) : 0) : 9), [kind * 40, 0, 0, clamp(((k[0] - at.x) * d.x + (k[1] - at.y) * d.y + (k[2] - at.z) * d.z) / len, 0, 1) * 255])); };
    for (let i = 0; i < n; i++) { const j = (i + 1) % n; tri(R0[i], R0[j], R1[j], [1, 0, 0], i); tri(R0[i], R1[j], R1[i], [1, 1, 0], i); tri(R1[i], R1[j], t, [1, 1, 1], i + 2.4); }
  }
  const faceFree = body => { const B = EGG.petKit.BODIES[body], e = B.face.eye, m = B.face.mouth; return (x, y, z) => z < B.front || (Math.hypot(Math.abs(x) - e[0], y - e[1]) > e[2] * 1.55 && Math.hypot(x, (y - m[0]) * 1.3) > Math.max(.09, m[1] * 1.6) && !(Math.abs(x) < e[0] + e[2] && y > m[0] - .06 && y < e[1] + e[2])); };
  const BUILD = {
    /* cut stone. Crystal grows shards along the back, Neon stays bare */
    gem(pet, o) {
      const g = pet.fin.geo, W = weld(g), S = Sink(g), n = W.I.length / 3; facets(g, S, W, cut(W, Math.round(clamp(n * (o.big ? .30 : .19), 240, o.big ? 1300 : 760))), { atlas: pet.material.map, angle: o.angle, fine: o.fine });
      if (o.shards) { const h = g.boundingBox.max.y, r = rnd(11), v = new V3(), d = new V3(), nn = g.attributes.normal, F1 = EGG.petKit.BODIES[pet.body].front, si = g.attributes.skinIndex, P = g.attributes.position, pal = g.attributes.aPal, lim = pet.bones.head.position.y + pet.bones.body.position.y, top = EGG.petKit.BODIES[pet.body].at.hat[0][1] - .01, ears = i => si.getX(i) > 2;
        const L = spots(g, 8, (i, x, y, z, nx, ny, nz) => !pal.getX(i) && !ears(i) && y < top && z < F1 * .1 && nz < .1 && ny > -.25 && y > lim * .45 && Math.abs(x) < .26, 9, .1); L.forEach((i, k) => { v.fromBufferAttribute(P, i); d.set(nn.getX(i), nn.getY(i) + .5, nn.getZ(i) - .15); d.x += (r() - .5) * .3; const b = (k % 3 === 0 ? 1.25 : .7) + r() * .25; spike(S, i, v, d, .23 * b * Math.min(1.1, h), .052 * b, 6, 1, r(), r()); if (k % 2) { d.x += r() - .5; d.y += .3 * r(); v.x += (r() - .5) * .06; spike(S, i, v, d, .12 * b, .032 * b, 5, 1, r(), r()); } }); }
      return S.build();
    },
    /* the smooth body plus real little sugar sticks lying on it */
    candy(pet) {
      const g = pet.fin.geo, A = g.attributes, S = Sink(g), I = Array.from(g.index.array), free = faceFree(pet.body), v = new V3(), n = new V3(), a = new V3(), b = new V3(), q = new V3(), r = rnd(21), P = A.position, N = A.normal; for (let i = 0; i < P.count; i++) S.add(P.getX(i), P.getY(i), P.getZ(i), N.getX(i), N.getY(i), N.getZ(i), i);
      spots(g, 54, (i, x, y, z, nx, ny) => free(x, y, z) && y > .1 && ny > -.35, 5, .095).forEach((i, k) => { v.fromBufferAttribute(P, i); n.fromBufferAttribute(N, i).normalize(); a.set(r() - .5, r() - .5, r() - .5).cross(n).normalize(); b.copy(n).cross(a); const R = .0165, L = .026, c = k % 5, z0 = S.count, put = (t, w, e, tip) => { q.copy(v).addScaledVector(n, R * .55 + e * n.length() * R).addScaledVector(a, t).addScaledVector(b, w * R); const m = b.clone().multiplyScalar(w).addScaledVector(n, e).addScaledVector(a, tip); m.normalize(); S.add(q.x, q.y, q.z, m.x, m.y, m.z, i, null, null, [120, c * 50, 0, 0]); };
        put(-L - R, 0, 0, -1); for (const s of [-1, 1]) for (let j = 0; j < 5; j++) { const w = j / 5 * TAU + .3; put(s * L, Math.cos(w), Math.sin(w), s * .35); } put(L + R, 0, 0, 1); for (let j = 0; j < 5; j++) { const k1 = z0 + 1 + j, k2 = z0 + 1 + (j + 1) % 5; I.push(z0, k2, k1, k1, k2, k1 + 5, k2, k2 + 5, k1 + 5, k1 + 5, k2 + 5, z0 + 11); } });
      return S.build(I);
    },
    /* a chunk of clear ice round the pet, thicker on top, icicles below */
    ice(pet) {
      const g = pet.fin.geo, W = weld(g), C = cut(W, Math.round(clamp(W.I.length / 3 * .2, 260, 700))), P = C.P, N = new Float32Array(P.length), I = C.I; for (let t = 0; t < I.length; t += 3) { const p = [0, 1, 2].map(j => [P[I[t + j] * 3], P[I[t + j] * 3 + 1], P[I[t + j] * 3 + 2]]), n = flatN(...p); for (let j = 0; j < 3; j++) for (let k = 0; k < 3; k++) N[I[t + j] * 3 + k] += n[k] * n[3]; }
      const r = rnd(8); for (let i = 0; i < P.length; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1, y = N[i + 1] / l, t = .026 + .012 * r() + .03 * Math.max(0, y); P[i] += N[i] / l * t; P[i + 1] = Math.max(.004, P[i + 1] + N[i + 1] / l * t); P[i + 2] += N[i + 2] / l * t; }
      const S = Sink(g); facets(g, S, W, C, { atlas: pet.material.map, angle: 20 }); const v = new V3(), nn = g.attributes.normal, d = new V3(0, -1, 0), free = faceFree(pet.body);
      spots(g, 13, (i, x, y, z, nx, ny, nz) => y > .2 && ny < -.15 && ny > -.95 && free(x, y, z), 4, .08).forEach((i, k) => { v.fromBufferAttribute(g.attributes.position, i); v.x += nn.getX(i) * .02; v.z += nn.getZ(i) * .02; const L = Math.min(v.y * .7, .07 + .1 * r()); spike(S, i, v, d, L, .02 + L * .06, 5, 3, r(), r(), 1); }); return S.build();
    },
    /* soft ink puffs that grow out of the skin and rise. They stand a little behind it, so they fray the outline and never cover the face */
    smoke(pet) {
      const g = pet.fin.geo, S = Sink(g), A = g.attributes, I = [], r = rnd(31), F1 = EGG.petKit.BODIES[pet.body].front;
      spots(g, 84, (i, x, y, z, nx, ny) => y > .05 && (z < F1 * .7 || y < .3) && ny > -.8, 13, .06).forEach(i => { const z0 = S.count, a = r() * 255, b = r() * 255; for (const [x, y] of [[0, 0], [255, 0], [255, 255], [0, 255]]) S.add(A.position.getX(i), A.position.getY(i), A.position.getZ(i), A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i), i, null, null, [x, y, a, b]); I.push(z0, z0 + 1, z0 + 2, z0, z0 + 2, z0 + 3); }); return S.build(I);
    }
  };
  const MADE = new WeakMap(); function shape(pet, kind, o) { let m = MADE.get(pet.fin.geo); if (!m) { MADE.set(pet.fin.geo, m = {}); pet.fin.geo.addEventListener('dispose', () => { for (const k in m) m[k].dispose(); MADE.delete(pet.fin.geo); }); } const k = kind + JSON.stringify(o || {}); return m[k] || (m[k] = BUILD[kind](pet, o || {})); }

  /* ---------- shaders ---------- */
  const VP = `varying vec3 vVO, vNO;
#ifdef FN_CUT
attribute vec4 aZone, aGrow; attribute vec3 aEdge; varying vec4 vZone, vGrow; varying vec3 vEdge;
#endif
#ifdef FN_CANDY
attribute vec4 aGrow; varying vec4 vGrow;
#endif
`;
  const VC = `
	vVO = ( -mvPosition.xyz * mat3( modelViewMatrix ) );
	#ifdef USE_SKINNING
	vVO = vVO * mat3( skinMatrix );                               // where the eye is, seen from the pet at rest: for looking INTO the body
	#endif
	vNO = normal;
	#ifdef FN_CUT
	vZone = aZone; vGrow = aGrow; vEdge = aEdge;
	#endif
	#ifdef FN_CANDY
	vGrow = aGrow;
	#endif
`;
  const PARS = `precision mediump sampler3D; uniform sampler3D fnNoise; uniform float fnTime, fnBig, fnSeed; uniform vec3 fnLip; varying vec3 vVO, vNO; float fnKeep = 0.0, fnCheek = 0.0, fnHalo = 0.0, fnA = 0.0, fnB = 0.0, fnAO = 1.0; vec3 fnC = vec3( 0.0 ), fnTilt = vec3( 0.0 );
#ifdef FN_CUT
varying vec4 vZone, vGrow; varying vec3 vEdge;
#endif
#ifdef FN_CANDY
varying vec4 vGrow;
#endif
#define N3( p ) texture( fnNoise, p )
vec3 fnHue( float h ) { return saturate( abs( fract( h + vec3( 0.0, 0.6667, 0.3333 ) ) * 6.0 - 3.0 ) - 1.0 ); }
vec3 fnBow( float h ) { const vec3 C[ 6 ] = vec3[ 6 ]( vec3( 1.0, 0.13, 0.24 ), vec3( 1.0, 0.50, 0.05 ), vec3( 1.0, 0.88, 0.10 ), vec3( 0.18, 0.86, 0.26 ), vec3( 0.06, 0.58, 1.0 ), vec3( 0.64, 0.24, 1.0 ) ); float q = fract( h ) * 6.0; int i = int( q ); return mix( C[ i % 6 ], C[ ( i + 1 ) % 6 ], smoothstep( 0.36, 0.64, fract( q ) ) ); }
vec3 fnHash( vec3 p ) { p = fract( p * vec3( 0.1031, 0.1030, 0.0973 ) ); p += dot( p, p.yxz + 33.33 ); return fract( ( p.xxy + p.yxx ) * p.zyx ); }
vec3 fnRefl( vec3 n, vec3 V ) { return ( vec4( reflect( -V, n ), 0.0 ) * viewMatrix ).xyz; }
/* plates: distance to the next plate, and a random vector for this one */
float fnPlates( vec3 p, out vec3 id ) { vec3 b = floor( p - 0.5 ), m1 = vec3( 9.0 ), m2 = m1; float d1 = 1e3, d2 = 1e3; id = vec3( 0.0 );
	for ( int i = 0; i < 8; i ++ ) { vec3 c = b + vec3( float( i & 1 ), float( ( i >> 1 ) & 1 ), float( i >> 2 ) ), h = fnHash( c + 7.3 ), r = c + 0.5 + ( h - 0.5 ) * 0.62 - p; float d = dot( r, r ); if ( d < d1 ) { d2 = d1; m2 = m1; d1 = d; m1 = r; id = h; } else if ( d < d2 ) { d2 = d; m2 = r; } }
	return dot( 0.5 * ( m1 + m2 ), normalize( m2 - m1 + 1e-5 ) ); }
/* one layer of round stars, at most one in each cell */
float fnStars( vec3 p, float many, float size, out float id ) { vec3 c = floor( p ), h = fnHash( c + 3.1 ); id = h.y; float d = length( fract( p ) - 0.25 - h * 0.5 ), w = max( length( fwidth( p ) ), 0.02 ); return step( 1.0 - many, h.z ) * ( 1.0 - smoothstep( size * h.x, size * h.x + w, d ) ); }
/* what polished metal mirrors: a warm hall with a dark skyline, two soft windows and a light strip. It turns slowly, so the shine wanders */
float fnHall( vec3 r ) { float a = 0.45 * sin( fnTime * 0.45 + fnSeed ), s = sin( a ), c = cos( a ); r = vec3( r.x * c - r.z * s, r.y, r.x * s + r.z * c ); float y = r.y;
	float v = 0.24 + 0.30 * smoothstep( 0.0, 0.55, y ) + 0.10 * smoothstep( 0.5, 1.0, y ) * sin( r.x * 5.0 + 1.0 ) - 0.24 * exp( - pow( ( y + 0.05 ) * 4.6, 2.0 ) ) + 0.42 * smoothstep( -0.22, -0.85, y );
	vec3 key = vec3( -0.505, 0.54, 0.673 ); vec2 w = vec2( dot( r, vec3( 0.80, 0.0, 0.60 ) ), dot( r, vec3( -0.32, 0.84, 0.43 ) ) ); float up = smoothstep( 0.15, 0.4, dot( r, key ) );
	v += 0.70 * up * smoothstep( 0.44, 0.38, abs( w.x ) ) * smoothstep( 0.36, 0.30, abs( w.y ) ) * ( 0.75 + 0.25 * smoothstep( 0.012, 0.03, abs( w.x ) ) ); v += 0.30 * smoothstep( 0.70, 1.0, dot( r, key ) );
	v += 0.55 * smoothstep( 0.94, 0.965, dot( r, normalize( vec3( 0.80, 0.42, 0.42 ) ) ) ) + 0.28 * smoothstep( 0.10, 0.06, abs( y - 0.16 - 0.25 * r.x ) ) * smoothstep( 0.0, 0.5, -r.z + r.x * 0.4 );
	return v; }
`;
  const ALB = {
    gold: `fnAO = mix( 0.40, 1.04, smoothstep( 0.06, 0.95, k ) ); fnC = vec3( 1.0, 0.74, 0.07 ) * w.r + vec3( 1.0, 0.87, 0.34 ) * w.g + vec3( 1.0, 0.58, 0.05 ) * w.b; col = mix( fnC * fnAO, col, fnKeep );`,
    frozen: `float g = dot( col, vec3( 0.3, 0.59, 0.11 ) ); vec4 n = N3( vFace.xyz * 1.3 + 0.2 ), n2 = N3( vFace.xyz * vec3( 3.1, 2.3, 3.1 ) ); vec3 ice = mix( vec3( 0.03, 0.34, 0.92 ), vec3( 0.40, 0.86, 1.0 ), smoothstep( 0.05, 0.85, g ) ); ice = mix( ice, col * vec3( 0.75, 1.0, 1.1 ), 0.22 );
	float up = smoothstep( 0.18, 0.46, vNO.y + ( n.r - 0.5 ) * 0.9 ), vein = ( 1.0 - smoothstep( 0.0, 0.05, abs( n2.g - 0.5 ) ) ) * smoothstep( 0.45, 0.7, n.a ); fnA = up; ice = mix( ice, vec3( 0.80, 0.97, 1.0 ), vein * 0.55 ); ice = mix( ice, vec3( 0.95, 0.995, 1.0 ) * mix( 0.8, 1.0, k ), up * 0.92 ); ice = mix( ice, vec3( 1.0, 0.45, 0.62 ), fnCheek * 0.40 ); col = mix( ice, col, fnKeep );`,
    candy: `vec3 p = vFace.xyz; float turn = atan( p.x, p.z ) / 6.28318, wob = ( N3( p * 0.55 ).r - 0.5 ) * 0.5, s = fract( turn * 3.0 + p.y * 2.1 + wob ), aw = max( fwidth( p.y * 2.1 + wob ) + length( fwidth( p.xz ) ) * 0.7, 0.012 ), tri = abs( s - 0.5 ) * 2.0;
	vec3 pink = vec3( 1.0, 0.30, 0.62 ), white = vec3( 1.0, 0.97, 0.95 ), mint = vec3( 0.25, 0.92, 0.78 ); vec3 sw = mix( pink, white, smoothstep( 0.50 - aw * 2.0, 0.50 + aw * 2.0, tri ) ); sw = mix( sw, vec3( 0.86, 0.08, 0.42 ), smoothstep( 0.16 + aw * 2.0, 0.16 - aw * 2.0, tri ) );
	vec3 ic = mix( sw, vec3( 1.0, 0.94, 0.90 ), w.g ); ic = mix( ic, mint, smoothstep( 0.3, 0.7, w.b ) ); fnAO = mix( 0.62, 1.0, smoothstep( 0.05, 0.75, k ) ); ic *= mix( vec3( 0.86, 0.42, 0.72 ), vec3( 1.0 ), fnAO ) * mix( 0.8, 1.0, fnAO );
	if ( vGrow.r > 0.2 ) { float c = vGrow.g * 5.1; ic = c < 0.5 ? vec3( 1.0, 0.84, 0.10 ) : c < 1.5 ? vec3( 0.15, 0.72, 1.0 ) : c < 2.5 ? vec3( 0.42, 0.90, 0.20 ) : c < 3.5 ? vec3( 0.62, 0.30, 1.0 ) : vec3( 1.0, 0.36, 0.16 ); fnAO = 1.0; } ic = mix( ic, vec3( 1.0, 0.42, 0.60 ), fnCheek * 0.6 ); col = mix( ic, col, fnKeep );`,
    lava: `vec3 p = vFace.xyz, q = p * ( 3.0 + fnBig * 1.4 ), id; vec4 n = N3( p * 1.1 ); q += ( vec3( n.r, n.a, 1.0 - n.r ) - 0.5 ) * 0.85; float e = fnPlates( q, id ), aw = min( fwidth( e ), 0.08 ), breathe = 0.5 + 0.5 * sin( fnTime * 1.5 + n.a * 9.0 + p.y * 2.0 ), wide = 0.050 + 0.035 * breathe + 0.05 * w.g + 0.03 * ( 1.0 - smoothstep( 0.1, 0.6, k ) ); fnA = 1.0 - smoothstep( wide * 0.55 - aw, wide * 0.55 + aw + 0.02, e ); fnB = exp( -e * 9.0 ) * ( 0.45 + 0.55 * breathe );
	float fine = N3( p * 3.7 ).g; fnTilt = ( id - 0.5 ) * 0.55 + ( vec3( fine, N3( p * 3.7 + 0.37 ).g, n.g ) - 0.5 ) * 0.5; vec3 rock = mix( vec3( 0.085, 0.066, 0.090 ), vec3( 0.265, 0.205, 0.225 ), 0.55 * id.y + 0.45 * fine ) * mix( 0.55, 1.15, smoothstep( 0.05, 0.9, k ) ); fnC = vec3( e, breathe, id.x ); col = mix( rock, col, fnKeep );`,
    neon: `vec3 nb = mix( vec3( 0.085, 0.055, 0.20 ), vec3( 0.13, 0.08, 0.32 ), w.g ); nb = mix( nb, vec3( 0.20, 0.05, 0.28 ), w.b ); col = mix( nb * mix( 0.5, 1.1, smoothstep( 0.1, 0.8, k ) ), col, fnKeep );`,
    crystal: `vec3 own = mix( vec3( 0.06, 0.66, 1.0 ), vec3( 0.42, 0.28, 1.0 ), smoothstep( 0.25, 0.75, w.b + 0.6 * step( 0.74, vZone.a ) ) ); own = mix( own, vec3( 0.50, 0.95, 1.0 ), smoothstep( 0.2, 0.8, w.g ) * 0.75 ); own = mix( own, vec3( 1.0, 0.38, 0.88 ), step( 0.86, fract( vZone.a * 7.0 ) ) * 0.60 ); if ( vGrow.r > 0.1 ) own = mix( vec3( 0.36, 0.22, 1.0 ), vec3( 0.40, 0.95, 1.0 ), vGrow.a ); fnAO = mix( 0.62, 1.0, smoothstep( 0.08, 0.8, k ) ); fnC = own; col = mix( own * fnAO, col, fnKeep );`,
    shadow: `float g = dot( col, vec3( 0.3, 0.59, 0.11 ) ); vec4 n = N3( vFace.xyz * 1.2 - vec3( 0.0, fnTime * 0.05, 0.0 ) ); col = mix( mix( vec3( 0.030, 0.018, 0.055 ), vec3( 0.17, 0.09, 0.30 ), smoothstep( 0.25, 1.0, g ) * 0.7 + 0.25 * smoothstep( 0.5, 0.8, n.r ) ), col, fnKeep );`,
    rainbow: `vec3 p = vFace.xyz; float h = p.y * 1.12 - p.z * 0.38 + 0.045 * sin( p.x * 8.0 + fnTime * 0.7 ) + ( N3( p * 0.6 ).r - 0.5 ) * 0.16 - fnTime * 0.11, sid; fnA = h; vec3 rb = fnBow( h ); rb = mix( rb, vec3( 1.0 ), 0.04 + 0.34 * w.g ); fnB = fnStars( p * 15.0, 0.30, 0.16, sid ) * pow( 0.5 + 0.5 * sin( fnTime * 1.7 + sid * 60.0 ), 3.0 ); fnAO = mix( 0.55, 1.0, smoothstep( 0.05, 0.85, k ) ); rb = mix( rb, vec3( 1.0, 0.45, 0.65 ), fnCheek * 0.35 ); col = mix( rb * mix( vec3( 0.75, 0.55, 0.95 ), vec3( 1.0 ), fnAO ), col, fnKeep );`,
    galaxy: `fnAO = mix( 0.5, 1.0, smoothstep( 0.05, 0.8, k ) ); fnC = w; col = mix( vec3( 0.06, 0.03, 0.16 ), col, fnKeep );`,
    flame: `vec3 p = vFace.xyz; vec4 n = N3( p * vec3( 0.9, 0.6, 0.9 ) - vec3( 0.0, fnTime * 0.09, 0.0 ) ), m = N3( p * vec3( 2.2, 1.3, 2.2 ) - vec3( 0.0, fnTime * 0.22, 0.0 ) + n.a * 0.3 ); float t = saturate( p.y * 0.50 + ( n.r - 0.5 ) * 0.7 + ( m.g - 0.5 ) * 0.75 + w.g * 0.28 - w.b * 0.18 + 0.12 ); vec3 f = mix( vec3( 0.66, 0.03, 0.05 ), vec3( 1.0, 0.25, 0.02 ), smoothstep( 0.05, 0.40, t ) ); f = mix( f, vec3( 1.0, 0.66, 0.05 ), smoothstep( 0.40, 0.70, t ) ); f = mix( f, vec3( 1.0, 0.95, 0.50 ), smoothstep( 0.72, 1.0, t ) ); fnA = t; fnB = 1.0 - smoothstep( 0.0, 0.06, abs( m.g - 0.5 ) ); col = mix( f * mix( 0.7, 1.05, smoothstep( 0.05, 0.8, k ) ), col, fnKeep );`
  };
  const SLIV = 'float fnSl = 1.0 - smoothstep( 0.22, 0.65, length( fwidth( normal ) ) );';                 // hair-thin triangles where two parts of a body meet must not light up
  const TILT = '\nnormal = normalize( normal + ( viewMatrix * vec4( fnTilt, 0.0 ) ).xyz * ( 1.0 - fnKeep ) );';
  const NRM = { lava: TILT, crystal: `
	{ float d = min( vEdge.x, min( vEdge.y, vEdge.z ) ); vec3 tE = vec3( dFdx( d ), dFdy( d ), 0.0 ); fnA = 1.0 - smoothstep( 0.0, 0.0065 - fnBig * 0.002 + fwidth( d ) * 0.8, d ); fnTilt = normalize( tE + 1e-6 ); normal = normalize( mix( normal, normalize( normal - fnTilt * 0.75 ), fnA * ( 1.0 - fnKeep ) ) ); }` };
  const HEAD = 'vec3 V3 = normalize( vViewPosition ), VO = normalize( vVO ); float nv = saturate( dot( normal, V3 ) ); vec3 rf = fnRefl( normal, V3 );\n';
  const OUT = {
    gold: `float v = fnHall( rf ), fr = fnSl * pow( 1.0 - nv, 3.0 ); vec3 t = pow( fnC, vec3( 2.2 ) ), au = mix( vec3( 0.17, 0.040, 0.0 ), t * 0.86, smoothstep( 0.02, 0.42, v ) ); au = mix( au, t * 1.12 + vec3( 0.0, 0.05, 0.0 ), smoothstep( 0.40, 0.72, v ) ); au = mix( au, vec3( 1.12, 1.02, 0.62 ), smoothstep( 0.78, 1.15, v ) ); au *= mix( vec3( 0.60, 0.34, 0.20 ), vec3( 1.0 ), fnAO ) * ( 0.84 + 0.24 * saturate( toySun * 2.0 ) ); au += vec3( 1.0, 0.62, 0.06 ) * fr * 0.35;
	float sweep = abs( dot( vFace.xyz, vec3( 0.42, 0.80, 0.30 ) ) - mix( -0.7, 6.0, fract( fnTime * 0.11 + fnSeed ) ) ); au += vec3( 1.0, 0.90, 0.55 ) * smoothstep( 0.13, 0.0, sweep ) * 0.42; outgoingLight = mix( au, outgoingLight, fnKeep );`,
    frozen: `float fr = fnSl * pow( 1.0 - nv, 2.4 ); outgoingLight += ( 1.0 - fnKeep ) * ( vec3( 0.18, 0.55, 0.95 ) * fr * 0.8 + diffuseColor.rgb * 0.16 + vec3( 0.10, 0.16, 0.2 ) * fnA );`,
    candy: `float fr = fnSl * pow( 1.0 - nv, 3.0 ); vec3 e = toyEnv( rf ); float win = smoothstep( 0.80, 0.86, dot( rf, normalize( vec3( -0.50, 0.66, 0.56 ) ) ) ); outgoingLight = mix( outgoingLight, outgoingLight * 0.80 + diffuseColor.rgb * 0.36, 1.0 - fnKeep ); outgoingLight += ( 1.0 - fnKeep * 0.6 ) * ( e * ( 0.035 + 0.42 * fr ) + win * 0.40 + vec3( 1.0, 0.35, 0.65 ) * fr * 0.22 );`,
    lava: `float fr = fnSl * pow( 1.0 - nv, 2.6 ), hot = fnA; vec3 mg = mix( vec3( 1.0, 0.10, 0.0 ), vec3( 1.0, 0.42, 0.02 ), smoothstep( 0.0, 0.7, hot ) ); mg = mix( mg, vec3( 1.15, 0.86, 0.22 ), smoothstep( 0.55, 1.0, hot ) * ( 0.55 + 0.45 * fnC.y ) ); vec3 rk = dot( outgoingLight, vec3( 0.34 ) ) * vec3( 1.02, 0.93, 1.08 ) + vec3( 1.0, 0.13, 0.01 ) * fnB * 0.50 + vec3( 1.0, 0.28, 0.05 ) * fr * 0.34; outgoingLight = mix( mix( rk, mg, hot ), diffuseColor.rgb * 1.15, fnKeep );`,
    neon: `vec3 e = vEdge; float d = min( e.x, min( e.y, e.z ) ), px = min( fwidth( d ), 0.05 ), wd = 0.0072 * vZone.a, ln = ( 1.0 - smoothstep( wd, wd + px * 1.3, d ) ) * mix( 0.35, 1.0, smoothstep( 0.3, 0.75, vZone.a ) ), gl = exp( -d * 26.0 ) * vZone.a, fr = fnSl * pow( 1.0 - nv, 2.4 ), h = vFace.y * 1.6 + vFace.x * 0.8 - fnTime * 0.22, m = 0.5 + 0.5 * sin( h * 3.1416 ), run = pow( 0.5 + 0.5 * sin( dot( vFace.xyz, vec3( 3.0, 7.0, 4.0 ) ) - fnTime * 2.4 ), 5.0 );
	if ( vFace.z > pFront && length( vec2( vFace.x, vFace.y - pCells.w ) ) < pCells.z * 1.25 ) { ln = 0.0; gl *= 0.3; } vec3 nc = mix( vec3( 0.0, 1.0, 0.60 ), vec3( 1.0, 0.02, 0.66 ), smoothstep( 0.30, 0.72, m ) ); nc = mix( nc, vec3( 0.03, 0.35, 1.0 ), 0.60 * ( 1.0 - abs( m * 2.0 - 1.0 ) ) ); vec3 on = outgoingLight * 0.70 + nc * ( gl * ( 0.26 + 0.35 * run ) + fr * 0.55 ); on = mix( on, mix( nc, vec3( 1.0 ), 0.08 + 0.50 * run ) * 1.10, ln ); on = mix( on, nc * 1.1, fnHalo ); outgoingLight = mix( on, diffuseColor.rgb * 1.2, fnKeep );`,
    crystal: `vec3 rt = ( vec4( refract( -V3, normal, 0.72 ), 0.0 ) * viewMatrix ).xyz, e = toyEnv( rf ), th = toyEnv( vec3( rt.x, -rt.y, rt.z ) ), c = pow( fnC, vec3( 2.2 ) ); vec3 deep = vFace.xyz - VO * 0.24, id; float back = fnPlates( deep * 4.4, id ), inner = fract( id.x * 3.0 + dot( rt, vec3( 1.7, 2.3, 1.1 ) ) );      // the facets on the far side, seen through the stone
	float fr = pow( 1.0 - nv, 3.0 ) * fnSl, face = saturate( dot( normal, normalize( vec3( -0.35, 0.75, 0.56 ) ) ) * 0.5 + 0.5 ); face *= face; vec3 cr = c * ( 0.20 + 1.05 * face ) * ( 0.45 + 0.95 * inner * inner ) + c * th * 0.40; cr += mix( c, vec3( 0.6, 0.95, 1.0 ), 0.5 ) * smoothstep( 0.045, 0.0, back ) * 0.16; cr *= mix( 0.70, 1.0, fnAO );
	cr += e * ( 0.05 + 0.75 * fr ) + fnHue( dot( rf, vec3( 0.5, 0.9, 0.3 ) ) + vZone.a ) * fr * 0.32; float key = pow( saturate( dot( rf, normalize( vec3( -0.50, 0.66, 0.56 ) ) ) ), 22.0 ); cr += vec3( 0.95, 1.0, 1.0 ) * key * 1.0; cr = mix( cr, vec3( 0.80, 1.0, 1.0 ), fnA * ( 0.06 + 0.62 * face ) ); float tw = pow( saturate( sin( fnTime * 1.1 + vZone.a * 60.0 ) ), 20.0 ) * step( 0.62, fract( vZone.a * 5.0 ) ); cr += vec3( 0.55, 0.80, 0.9 ) * tw * 0.45; outgoingLight = mix( cr, outgoingLight, fnKeep );`,
    shadow: `float fr = fnSl * pow( 1.0 - nv, 2.0 ); vec4 n = N3( vFace.xyz * 1.7 - vec3( 0.0, fnTime * 0.12, 0.0 ) ); outgoingLight = mix( diffuseColor.rgb * ( 0.6 + 0.5 * toySun ) + vec3( 0.20, 0.05, 0.62 ) * fr * ( 0.35 + 1.2 * n.r ), diffuseColor.rgb * 1.25, fnKeep );`,
    rainbow: `float fr = fnSl * pow( 1.0 - nv, 2.2 ); vec3 e = toyEnv( rf ); float win = smoothstep( 0.78, 0.86, dot( rf, normalize( vec3( -0.50, 0.66, 0.56 ) ) ) ); outgoingLight = mix( outgoingLight * 0.72 + diffuseColor.rgb * 0.46, outgoingLight, fnKeep ); outgoingLight += ( 1.0 - fnKeep ) * ( e * ( 0.03 + 0.30 * fr ) + win * 0.30 + fnB * 0.75 + pow( fnBow( fnA + 0.33 ), vec3( 2.2 ) ) * fr * 0.8 );`,
    galaxy: `vec3 p = vFace.xyz; float t = fnTime * 0.02, i1, i2, i3; vec3 q1 = p - VO * 0.09, q2 = p - VO * 0.24, q3 = p - VO * 0.46; vec4 a = N3( q2 * 0.62 + vec3( t, t * 0.6, 0.0 ) ), b = N3( q3 * 0.9 - vec3( 0.0, t, t * 0.7 ) + a.r * 0.35 ), f = N3( q2 * 2.3 + b.r * 0.5 + t ); float cl = smoothstep( 0.50, 0.98, a.r * 0.55 + b.g * 0.35 + f.g * 0.32 ), cl2 = smoothstep( 0.52, 0.98, b.r * 0.55 + a.a * 0.35 + f.b * 0.22 );      // three depths, each one slides behind the other when the pet turns
	vec3 g = mix( vec3( 0.006, 0.003, 0.040 ), vec3( 0.045, 0.015, 0.26 ), smoothstep( 0.25, 0.8, b.a ) ); g = mix( g, vec3( 0.52, 0.02, 0.62 ), cl * 0.85 ); g = mix( g, vec3( 0.01, 0.30, 0.90 ), cl2 * 0.70 ); g += vec3( 1.0, 0.36, 0.58 ) * pow( cl, 4.0 ) * 0.65 + vec3( 0.25, 0.9, 1.0 ) * pow( cl2, 4.0 ) * 0.30; g *= mix( 0.80, 1.25, saturate( fnC.g + 0.3 ) );
	float s1 = fnStars( q1 * 8.0, 0.30, 0.13, i1 ), s2 = fnStars( q2 * 13.0, 0.36, 0.13, i2 ), s3 = fnStars( q3 * 21.0, 0.40, 0.14, i3 ); g += mix( vec3( 0.75, 0.90, 1.0 ), vec3( 1.0, 0.85, 0.70 ), i1 ) * s1 * ( 0.85 + 0.35 * sin( fnTime * 1.6 + i1 * 40.0 ) ) + vec3( 0.75, 0.80, 1.0 ) * s2 * 0.75 + vec3( 0.70, 0.65, 1.0 ) * s3 * 0.40;
	float fr = fnSl * pow( 1.0 - nv, 2.4 ); vec3 rim = mix( vec3( 0.12, 0.30, 1.0 ), vec3( 0.95, 0.12, 1.0 ), 0.5 + 0.5 * sin( p.y * 5.0 + fnTime * 0.5 ) ); g = g * ( 0.9 + 0.3 * fnAO ) + rim * fr * 1.05 + toyEnv( rf ) * 0.03 + smoothstep( 0.90, 0.97, dot( rf, normalize( vec3( -0.50, 0.66, 0.56 ) ) ) ) * vec3( 0.60, 0.70, 1.0 ) * 0.55; g = mix( g, vec3( 0.55, 0.80, 1.0 ), fnHalo * 0.95 ); outgoingLight = mix( g, diffuseColor.rgb * 1.1, fnKeep );`,
    flame: `float fr = fnSl * pow( 1.0 - nv, 2.2 ); outgoingLight = mix( mix( outgoingLight, diffuseColor.rgb * 1.12, 0.62 ) + vec3( 1.0, 0.42, 0.04 ) * fr * 0.75 + vec3( 1.0, 0.72, 0.18 ) * fnB * 0.24 * smoothstep( 0.3, 0.8, fnA ), outgoingLight, fnKeep );`
  };
  const RING = 'fnHalo = max( fnHalo, petCell( e * m * 0.84, cell, 1.0, fx * m / pEye.z, fy * m / pEye.z ).a );';
  const LIN = 'diffuseColor.rgb = pow( max( col, vec3( 0.0 ) ), vec3( 2.2 ) );', MOUTH = 'col = mix( col, petInk( t ) * lit, t.a );', EYE = 'col = mix( col, ec * lit, t.a );', ZONE = 'vec3 z = texture2D( map, vMapUv ).rgb;', BLUSH = 'col = mix( col, pBlush, ';
  /* what each finish needs besides its shader: cut or grown body, second draw, gloss, colours of the eyes (a dark body needs eyes that glow) */
  const SPEC = {
    gold: { gloss: .3 }, frozen: { gloss: .8, shell: 'ice' }, candy: { gloss: .9, body: 'candy', def: 'FN_CANDY' },
    lava: { gloss: .12, ink: '#ffd92e', iris: '#ff6a12', tongue: '#ff3a10' }, neon: { gloss: .5, body: 'gem', def: 'FN_CUT', opt: { angle: 21, fine: true }, ring: 1, lip: '#7dffe0', ink: '#0c0526', iris: '#12e8ff', tongue: '#ff4fc8' }, crystal: { gloss: .5, body: 'gem', def: 'FN_CUT', opt: { angle: 9, shards: true } },
    shadow: { gloss: .12, shell: 'smoke', ink: '#ff2f62', iris: '#ffd9a0', tongue: '#ff8aa0' }, rainbow: { gloss: .8 }, galaxy: { gloss: .25, ring: 1, lip: '#dcecff', ink: '#0a0424', iris: '#58c8ff', tongue: '#ff8ae8' }, flame: { gloss: .15 }
  };
  const SV = `#include <common>
#include <fog_pars_vertex>
#include <skinning_pars_vertex>
attribute vec4 aZone, aGrow; attribute vec3 aEdge; varying vec4 vZone, vGrow; varying vec3 vEdge, vP, vN, vNO, vW, vVP; uniform float fnTime, fnSeed; precision mediump sampler3D; uniform sampler3D fnNoise;
void main() {
	vec3 objectNormal = normal, transformed = position; vZone = aZone; vGrow = aGrow; vEdge = aEdge; vP = position; vNO = normal;
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#ifdef SMOKE
	float k = fract( fnTime * ( 0.16 + 0.10 * aGrow.z ) + aGrow.w * 7.0 + fnSeed ), sz = 0.060 + 0.070 * sqrt( k ) * ( 0.6 + 0.8 * aGrow.z ); transformed += normal * ( 0.01 + 0.05 * k ) + vec3( 0.035 * sin( fnTime * 0.8 + aGrow.w * 20.0 ) * k, 0.26 * k * k, -0.03 * k );
	#endif
	#include <skinning_vertex>
	vN = normalize( normalMatrix * objectNormal );
	#include <project_vertex>
	#ifdef SMOKE
	{ float w = sz * length( modelViewMatrix[ 0 ].xyz ), an = aGrow.w * 6.28 + k * 0.8; vec2 co = aGrow.xy * 2.0 - 1.0; mvPosition.xy += mat2( cos( an ), sin( an ), - sin( an ), cos( an ) ) * co * w; mvPosition.z -= w * 0.55; gl_Position = projectionMatrix * mvPosition; vZone = vec4( ( vec2( 1.0, 0.0 ) + 0.5 + co * 0.485 ) * vec2( 0.25, 0.5 ), pow( sin( k * 3.1416 ), 0.6 ), k ); }
	#endif
	vVP = -mvPosition.xyz;
	#include <fog_vertex>
}`;
  const SF = `#include <common>
#include <fog_pars_fragment>
precision mediump sampler3D; uniform sampler3D fnNoise; uniform sampler2D map; uniform float fnTime, fnSeed, uFlash; uniform vec3 uFlashCol; uniform vec4 pEye; uniform vec2 fnMouth; uniform float pFront; varying vec4 vZone, vGrow; varying vec3 vEdge, vP, vN, vNO, vVP;
void main() {
	vec3 V = normalize( vVP ), n = normalize( vN ); float nv = saturate( dot( n, V ) ), a; vec3 c;
	#ifdef SMOKE
	a = min( 1.0, texture2D( map, vZone.xy ).a * vZone.z * 1.25 ); c = mix( vec3( 0.022, 0.005, 0.070 ), vec3( 0.20, 0.04, 0.66 ), smoothstep( 0.15, 1.0, vGrow.z * 0.45 + vZone.w * 0.75 ) ); c = mix( c * 1.5, c, smoothstep( 0.2, 0.8, a ) );
	#else
	vec3 rf = ( vec4( reflect( -V, n ), 0.0 ) * viewMatrix ).xyz, e = toyEnv( rf ); vec4 q = texture( fnNoise, vP * 1.6 ), q2 = texture( fnNoise, vP * 5.0 ); float fr = pow( 1.0 - nv, 2.2 ), ed = min( vEdge.x, min( vEdge.y, vEdge.z ) ), line = 1.0 - smoothstep( 0.0, 0.009 + fwidth( ed ), ed );
	float snow = smoothstep( 0.42, 0.60, vNO.y + ( q.r - 0.5 ) * 0.7 + ( q2.g - 0.5 ) * 0.3 ), key = pow( saturate( dot( rf, normalize( vec3( -0.50, 0.66, 0.56 ) ) ) ), 18.0 );
	c = mix( vec3( 0.20, 0.62, 1.0 ), vec3( 0.72, 0.95, 1.0 ), 0.25 + 0.75 * fr ); c += e * ( 0.08 + 0.35 * fr ); a = 0.13 + 0.55 * fr + 0.20 * line + 0.16 * smoothstep( 0.55, 0.8, q2.g ); c = mix( c, vec3( 0.95, 1.0, 1.0 ), max( line * 0.6, key ) ); a = max( a, key * 0.85 );
	if ( vGrow.r > 0.3 ) { a = 0.80; c = mix( vec3( 0.80, 0.96, 1.0 ), vec3( 0.36, 0.76, 1.0 ), vGrow.a ) * ( 0.62 + 0.5 * nv ) + key * 0.6; snow = 0.0; }
	vec2 ey = ( vec2( abs( vP.x ), vP.y ) - pEye.xy ) / ( pEye.z * 1.75 ), mo = ( vP.xy - vec2( 0.0, fnMouth.x ) ) / max( 0.10, fnMouth.y * 1.7 ); float face = vP.z > pFront - 0.05 ? max( 1.0 - smoothstep( 0.75, 1.1, length( ey ) ), 1.0 - smoothstep( 0.7, 1.1, length( mo ) ) ) : 0.0;
	c = mix( c, vec3( 0.95, 0.99, 1.0 ) * ( 0.80 + 0.30 * saturate( n.y * 0.5 + 0.7 ) ), snow ); a = mix( a, 0.97, snow ); a *= 1.0 - face * 0.88;
	#endif
	gl_FragColor = vec4( mix( c, uFlashCol, uFlash ), a );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`;
  const PROTO = {}; function shellMat(kind, pet) {
    const d = pet.material.userData, f = pet.fin, m = new T.ShaderMaterial({ defines: kind === 'smoke' ? { SMOKE: '' } : {}, vertexShader: SV, fragmentShader: SF.replace('void main()', window.toyMaterial.ENV + 'void main()'), transparent: true, depthWrite: false, fog: true, uniforms: Object.assign(T.UniformsUtils.clone(T.UniformsLib.fog), { map: { value: kind === 'smoke' ? sprites() : null }, fnNoise: { value: noise() }, fnTime: TIME, fnSeed: f.u.fnSeed, uFlash: d.u.uFlash, uFlashCol: d.u.uFlashCol, pEye: d.p.pEye, pFront: d.p.pFront, fnMouth: { value: new T.Vector2(...EGG.petKit.BODIES[pet.body].face.mouth) } }) }); m.name = 'pet-' + kind; return m;
  }
  const LIVE = new Set();
  function remove(pet) {
    const f = pet.fin; if (!f) return pet; const m = pet.material, p = m.userData.p; LIVE.delete(pet); if (f.shell) { pet.mesh.remove(f.shell); f.shell.material.dispose(); f.shell = null; } m.onBeforeCompile = f.obc; m.customProgramCacheKey = f.key0; m.defines = f.def0; m.userData.u.uGloss.value = f.gloss0; p.pInk.value.copy(f.ink); p.pIris.value.copy(f.iris); p.pTongue.value.copy(f.tongue); pet.mesh.geometry = f.geo; m.needsUpdate = true; pet.finish = pet.lookName = null; return pet;
  }
  function apply(pet, key, o) {
    o = o || {}; if (typeof key === 'number') key = (EGG.data.FINISHES[key] || {}).key; const Z = SPEC[key], m = pet.material, d = m.userData, p = d.p; remove(pet); if (!Z) { if (key && key !== 'plain' && key !== 'normal') console.warn('finishes: no finish called', key); return pet; }
    if (!pet.fin) { const f = pet.fin = { geo: pet.mesh.geometry, obc: m.onBeforeCompile, key0: m.customProgramCacheKey, def0: m.defines, gloss0: d.u.uGloss.value, ink: p.pInk.value.clone(), iris: p.pIris.value.clone(), tongue: p.pTongue.value.clone(), u: { fnNoise: { value: noise() }, fnTime: TIME, fnBig: { value: 0 }, fnSeed: { value: 0 }, fnLip: { value: new V3() } } }, end = pet.dispose; if (!f.geo.boundingBox) f.geo.computeBoundingBox(); pet.dispose = () => { remove(pet); end(); }; }
    const f = pet.fin; f.u.fnBig.value = o.big ? 1 : 0; f.u.fnSeed.value = (Math.sin((f.id = f.id || ++count) * 12.9898) * 43758.5) % 1 + 1; d.u.uGloss.value = Z.gloss; const hex = (c, v) => { const h = parseInt(c.slice(1), 16); v.set((h >> 16) / 255, (h >> 8 & 255) / 255, (h & 255) / 255); }; if (Z.lip) hex(Z.lip, f.u.fnLip.value); if (Z.ink) { hex(Z.ink, p.pInk.value); hex(Z.iris, p.pIris.value); hex(Z.tongue, p.pTongue.value); }
    if (Z.body) { pet.mesh.geometry = shape(pet, Z.body, Object.assign({ big: !!o.big }, Z.opt)); if (Z.body === 'gem') pet.mesh.geometry.userData.lo = pet.mesh.geometry; } m.defines = Z.def ? { [Z.def]: '' } : f.def0;
    m.onBeforeCompile = (s, r) => { f.obc(s, r); Object.assign(s.uniforms, f.u); let q = s.fragmentShader; if (![LIN, MOUTH, EYE, ZONE, BLUSH].every(x => q.includes(x))) { console.warn('finishes: pets-material.js changed, finish "' + key + '" is off'); return; }
      s.vertexShader = VP + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n' + VC); if (Z.def === 'FN_CUT') q = q.replace(ZONE, 'vec3 z = vZone.rgb;');
      q = q.split(MOUTH).join((Z.lip ? 'col = mix( col, petInk( t ) + ( fnLip - pInk ) * max( 0.0, 1.0 - t.r - t.g - t.b ), t.a );' : MOUTH) + ' fnKeep = max( fnKeep, t.a );').split(EYE).join(EYE + ' fnKeep = max( fnKeep, t.a );' + (Z.ring ? RING : '')).replace(BLUSH, 'fnCheek = ( 1.0 - smoothstep( .55, 1.05, ck ) ) * step( 1e-3, pEye.w ); ' + BLUSH).replace(LIN, '{ ' + ALB[key] + ' }\n' + LIN).replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + SLIV + '\n' + (NRM[key] || '')); const i = q.lastIndexOf('#include <opaque_fragment>');
      s.fragmentShader = window.toyMaterial.ENV + PARS + q.slice(0, i) + '{ ' + HEAD + OUT[key] + ' }\n' + q.slice(i); };
    m.customProgramCacheKey = () => 'fin-' + key; m.needsUpdate = true; pet.finish = pet.lookName = key;
    if (Z.shell) { const s = f.shell = new T.SkinnedMesh(shape(pet, Z.shell), shellMat(Z.shell, pet)); s.name = 'fin-' + Z.shell; s.bind(pet.mesh.skeleton, new T.Matrix4()); s.frustumCulled = pet.mesh.frustumCulled; s.renderOrder = 2; pet.mesh.add(s); }
    f.at = null; LIVE.add(pet); return pet;
  }
  let count = 0;

  /* ---------- glints, embers, mist, smoke, stars: one instanced draw for every pet in a scene ---------- */
  const MAX = 160, POOLS = new WeakMap(); let SPR = null;
  function sprites() { // 4 x 2 little pictures: star, puff, ember, flake, planet, spark, heart-shaped sugar, ring
    if (SPR) return SPR; const N = 64, c = document.createElement('canvas'); c.width = N * 4; c.height = N * 2; const x = c.getContext('2d'), cell = (i, f) => { x.save(); x.translate((i % 4 + .5) * N, ((i / 4 | 0) + .5) * N); x.beginPath(); x.rect(-N / 2 + 1, -N / 2 + 1, N - 2, N - 2); x.clip(); f(); x.restore(); }, rad = (r, S) => { const g = x.createRadialGradient(0, 0, 0, 0, 0, r); S.forEach(q => g.addColorStop(q[0], `rgba(255,255,255,${q[1]})`)); x.fillStyle = g; x.fillRect(-r, -r, r * 2, r * 2); };
    cell(0, () => { rad(26, [[0, .75], [.3, .22], [1, 0]]); x.fillStyle = '#fff'; for (const [a, b] of [[30, 5.2], [17, 4.4]]) { x.beginPath(); for (let i = 0; i < 4; i++) { const t = i * Math.PI / 2 + (a < 20 ? Math.PI / 4 : 0); x.lineTo(Math.cos(t) * a, Math.sin(t) * a); x.quadraticCurveTo(0, 0, Math.cos(t + Math.PI / 4) * b, Math.sin(t + Math.PI / 4) * b); x.quadraticCurveTo(0, 0, Math.cos(t + Math.PI / 2) * a, Math.sin(t + Math.PI / 2) * a); } x.fill(); } });
    cell(1, () => { const r = rnd(4); rad(30, [[0, .5], [.5, .26], [1, 0]]); for (let i = 0; i < 16; i++) { x.save(); const a = i * 2.4, d = 4 + i * .75; x.translate(Math.cos(a) * d, Math.sin(a) * d); rad(9 + r() * 5, [[0, .22], [.5, .13], [1, 0]]); x.restore(); } });
    cell(2, () => rad(30, [[0, 1], [.16, .95], [.3, .42], [.6, .12], [1, 0]]));
    cell(3, () => { x.strokeStyle = '#fff'; x.lineCap = 'round'; for (let i = 0; i < 6; i++) { x.rotate(Math.PI / 3); x.lineWidth = 4; x.beginPath(); x.moveTo(0, 0); x.lineTo(0, -25); x.stroke(); x.lineWidth = 3; x.beginPath(); x.moveTo(-8, -23); x.lineTo(0, -14); x.lineTo(8, -23); x.stroke(); } });
    cell(4, () => { x.rotate(-.4); const g = x.createRadialGradient(-4, -6, 1, 0, 0, 13); g.addColorStop(0, '#fff'); g.addColorStop(.55, '#d8d8d8'); g.addColorStop(1, '#6a6a6a'); x.fillStyle = g; x.beginPath(); x.arc(0, 0, 12.5, 0, TAU); x.fill(); x.lineWidth = 3.4; x.strokeStyle = 'rgba(255,255,255,.95)'; x.beginPath(); x.ellipse(0, 0, 26, 8, 0, -.35, Math.PI + .35); x.stroke(); });
    SPR = new T.CanvasTexture(c); SPR.flipY = false; SPR.colorSpace = T.NoColorSpace; return SPR;
  }
  function pool(scene) {
    let p = POOLS.get(scene); if (p) return p; const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const A = new T.InstancedBufferAttribute(new Float32Array(MAX * 4), 4), B = new T.InstancedBufferAttribute(new Float32Array(MAX * 4), 4), C = new T.InstancedBufferAttribute(new Float32Array(MAX * 4), 4); [A, B, C].forEach(a => a.setUsage(T.DynamicDrawUsage)); g.setAttribute('aAt', A); g.setAttribute('aCol', B); g.setAttribute('aHow', C); g.instanceCount = 0;
    const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, blendEquation: T.AddEquation, uniforms: { map: { value: sprites() } },
      vertexShader: 'attribute vec4 aAt, aCol, aHow; varying vec2 vU; varying vec4 vC; varying float vS; void main() { vec4 p = viewMatrix * vec4( aAt.xyz, 1.0 ); float s = sin( aHow.y ), c = cos( aHow.y ); p.xy += mat2( c, s, -s, c ) * position.xy * aAt.w; p.z += aAt.w * 0.6; gl_Position = projectionMatrix * p; vU = ( vec2( mod( aHow.x, 4.0 ), floor( aHow.x / 4.0 ) ) + vec2( position.x, -position.y ) * 0.485 + 0.5 ) * vec2( 0.25, 0.5 ); vC = aCol; vS = aHow.z; }',
      fragmentShader: 'uniform sampler2D map; varying vec2 vU; varying vec4 vC; varying float vS; void main() { vec4 t = texture2D( map, vU ); float a = t.a * vC.a; vec3 c = mix( vC.rgb * t.r, vec3( 1.0 ), smoothstep( 0.72, 1.0, a ) * ( 1.0 - vS ) * 0.8 ); gl_FragColor = vec4( c * a, a * mix( 0.35, 1.0, vS ) ); }' });     // vS 1: covers (mist, smoke). 0: adds light
    const q = new T.Mesh(g, m); q.name = 'finish-motes'; q.frustumCulled = false; q.renderOrder = 4; scene.add(q); POOLS.set(scene, p = { q, g, A, B, C, n: 0 }); return p;
  }
  /* k = phase 0..1 of one mote, i = its number, s = its own random number. at(): a place on the body; free: [x, y, z] in pet heights round the feet */
  const rgb = h => { const n = parseInt(h.slice(1), 16); return [(n >> 16) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; }, pulse = (k, w) => Math.max(0, Math.sin(clamp(k / w, 0, 1) * Math.PI));
  const glint = (n, cols, size, rate) => { const C = cols.map(rgb); return { n, rate: rate || .3, on: true, f: (k, i, s, m) => { m.kind = 0; m.size = size * (.65 + .6 * s) * pulse(k, .45); m.rot = k * .9 - .3; m.c = C[i % C.length]; m.a = 1; m.cover = .15; m.push = .03; } }; };
  const MOTES = {
    gold: glint(4, ['#fff3b8', '#ffe27a'], .15, .26), crystal: glint(6, ['#ffffff', '#c8fbff', '#ffc4f6'], .15, .30), candy: glint(3, ['#ffffff'], .10, .22), rainbow: { n: 6, rate: .22, on: true, f: (k, i, s, m) => { const h = i / 6 * TAU; m.kind = 0; m.size = .085 * (.7 + .6 * s) * pulse(k, 1); m.rot = k * 2; m.c = [.6 + .4 * Math.cos(h), .6 + .4 * Math.cos(h - 2.1), .6 + .4 * Math.cos(h + 2.1)]; m.a = .95; m.cover = .3; m.y += k * .22; m.push = .05 + k * .08; } },
    frozen: { n: 8, rate: .13, f: (k, i, s, m, t) => { const a = i * 2.4 + s * 6 + t * .1; if (i < 5) { m.kind = 1; m.x = Math.cos(a) * (.30 + k * .26); m.z = Math.sin(a) * (.30 + k * .26); m.size = .10 + .11 * k; m.y = m.size * .82; m.a = .42 * Math.sin(k * Math.PI); m.c = [.86, .97, 1]; m.cover = 1; m.rot = a + k * .6; } else { m.kind = 3; m.x = Math.cos(a) * .42; m.z = Math.sin(a) * .42; m.y = 1.05 - k * .95; m.size = .05; m.a = Math.min(1, 5 * k * (1 - k)); m.c = [.92, .99, 1]; m.cover = .8; m.rot = k * 3 + s * 6; } } },
    lava: { n: 7, rate: .34, f: (k, i, s, m, t) => { const a = i * 2.4 + s * 5; m.kind = 2; m.x = Math.cos(a) * (.22 + .12 * s) + .05 * Math.sin(k * 7 + i); m.z = Math.sin(a) * (.22 + .12 * s); m.y = .25 + k * .95; m.size = .042 * (1 - k * .65) * (.7 + .7 * s); m.a = Math.min(1, k * 8) * (1 - k * k); m.c = [1, .66 - .4 * k, .06]; m.cover = .55; } },
    neon: { n: 5, rate: .3, f: (k, i, s, m, t) => { const a = i * 1.257 + t * .5; m.kind = 2; m.x = Math.cos(a) * .46; m.z = Math.sin(a) * .46; m.y = .18 + i * .17 + .05 * Math.sin(t * .9 + i * 2); m.size = .042; m.a = .9; m.c = i & 1 ? [1, .15, .8] : [.1, 1, .8]; m.cover = .4; } },
    shadow: { n: 4, rate: .2, f: (k, i, s, m, t) => { const a = i * 2.4 + s * 6; m.kind = 1; m.x = Math.cos(a) * (.27 + .08 * s) * (1 - k * .4); m.z = Math.sin(a) * (.27 + .08 * s) * (1 - k * .4) - .04; m.y = .1 + .5 * s + k * .55; m.size = .10 + .13 * k; m.a = .62 * Math.sin(Math.pow(k, .7) * Math.PI); m.c = i % 3 ? [.10, .04, .22] : [.32, .12, .75]; m.cover = 1; m.rot = a + k; } },
    galaxy: { n: 9, rate: .3, f: (k, i, s, m, t) => { if (i < 5) { const a = i * 1.257 + t * .55, y = .5 + .13 * Math.sin(a + .6); m.x = Math.cos(a) * .56; m.z = Math.sin(a) * .56; m.y = y; m.kind = i === 0 ? 4 : i === 2 ? 2 : 0; m.size = i === 0 ? .085 : i === 2 ? .06 : .055 + .02 * Math.sin(t * 2 + i); m.a = 1; m.c = [[1, .72, .35], [.8, .92, 1], [.35, .85, 1], [1, .8, .95], [.9, .85, 1]][i]; m.cover = i === 0 ? 1 : .2; m.rot = 0; } else { m.kind = 0; m.size = .13 * pulse(k, .45); m.a = 1; m.c = [.85, .9, 1]; m.cover = .1; m.push = .03; m.on = true; } } }
  };
  const M = {}, v = new V3(), W4 = new T.Matrix4(), cam = new V3();
  function update(dt, camera) {
    const t = TIME.value, used = new Set(); camera = camera || (EGG.stage && EGG.stage.camera) || null; if (camera) camera.getWorldPosition(cam);
    for (const pet of LIVE) { const f = pet.fin, mesh = pet.mesh; if (f.shell) f.shell.visible = mesh.material === pet.material; const Z = MOTES[pet.finish]; if (!Z || !api.quality || mesh.material !== pet.material) continue; let r = mesh, vis = true; while (r) { if (!r.visible) vis = false; if (!r.parent) break; r = r.parent; } if (!r.isScene || !vis) continue;
      const P = pool(r); if (!used.has(P)) { used.add(P); P.n = 0; } const box = f.geo.boundingBox, H = box.max.y, q = mesh.matrixWorld, sc = q.getMaxScaleOnAxis(), h = H * sc, far = camera ? cam.distanceTo(v.setFromMatrixPosition(q)) / h : 5, share = api.quality * clamp(26 / far, .34, 1), n = Math.ceil(Z.n * share); if (far > 60) continue;
      if (!f.at) { const L = spots(f.geo, 24, (i, x, y, z, nx, ny, nz) => ny > -.3 && y > H * .12 && faceFree(pet.body)(x, y, z), 17 + f.id, .06), A = f.geo.attributes; f.at = L.map(i => [A.position.getX(i), A.position.getY(i), A.position.getZ(i), A.normal.getX(i), A.normal.getY(i), A.normal.getZ(i)]); }
      for (let i = 0; i < n && P.n < MAX; i++) { const s = (Math.sin((i + 1) * 78.233 + f.id * 3.7) * 43758.5 % 1 + 1) % 1, ph = t * Z.rate * (.8 + .4 * s) + s * 7 + i / Z.n, k = ph % 1, turn = Math.floor(ph); M.kind = 0; M.x = M.y = M.z = 0; M.size = 0; M.a = 1; M.rot = 0; M.cover = 0; M.push = 0; M.on = !!Z.on; Z.f(k, i, s, M, t + f.id * 1.7); if (M.size < .004 || M.a < .01) continue;
        if (M.on) { const a = f.at[(turn * 7 + i * 5 + (s * 24 | 0)) % f.at.length]; if (!a) continue; v.set(a[0] + a[3] * M.push, a[1] + a[4] * M.push + M.y * H, a[2] + a[5] * M.push); } else v.set(M.x * H, M.y * H, M.z * H); v.applyMatrix4(q);
        const j = P.n++ * 4; P.A.array[j] = v.x; P.A.array[j + 1] = v.y; P.A.array[j + 2] = v.z; P.A.array[j + 3] = M.size * h; P.B.array.set(M.c, j); P.B.array[j + 3] = M.a; P.C.array[j] = M.kind; P.C.array[j + 1] = M.rot; P.C.array[j + 2] = M.cover; } }
    for (const P of used) { P.A.needsUpdate = P.B.needsUpdate = P.C.needsUpdate = true; P.g.instanceCount = P.n; P.q.visible = P.n > 0; ON.add(P); } for (const P of ON) if (!used.has(P)) { P.g.instanceCount = 0; P.q.visible = false; ON.delete(P); }
  }
  const ON = new Set();

  /* ---------- menus ---------- */
  const CSS = {
    plain: ['', '#FFFFFF', '#FFFFFF', '#8FA6CC', 'linear-gradient(180deg,#FFFFFF,#C9D8F0)'], gold: ['Gold', '#FFC928', '#FFF3B0', '#8A4A00', 'linear-gradient(155deg,#FFF6C2 0%,#FFC928 34%,#D98300 58%,#FFE27A 74%,#F0A000 100%)'],
    frozen: ['Frozen', '#9FE8FF', '#FFFFFF', '#1E6FC8', 'linear-gradient(170deg,#FFFFFF 0%,#DDF7FF 30%,#7FD4FF 62%,#3E9BEE 100%)'], candy: ['Candy', '#FF7FC4', '#FFF3F8', '#B0125E', 'repeating-linear-gradient(135deg,#FF5FB0 0 9px,#FFF6F2 9px 18px)'],
    lava: ['Lava', '#FF6A2B', '#FFD92E', '#4A0E08', 'radial-gradient(circle at 50% 115%,#FFE25A 0%,#FF7A1A 34%,#B81E0A 62%,#2B1216 100%)'], neon: ['Neon', '#3BFFC0', '#D8FFF6', '#1A0F3D', 'linear-gradient(135deg,#17103A 0%,#2A1460 45%,#0BE8B4 46%,#0BE8B4 52%,#2A1460 53%,#F024C0 100%)'],
    crystal: ['Crystal', '#6FE9FF', '#F2FFFF', '#3A3FC8', 'conic-gradient(from 20deg at 45% 40%,#E8FFFF,#5CD8FF,#8A78FF,#C8F6FF,#FF9CF0,#49C4FF,#E8FFFF)'], shadow: ['Shadow', '#A06BFF', '#FF5C8A', '#0B0714', 'radial-gradient(circle at 50% 45%,#0B0714 0%,#1B0D38 48%,#5A23B8 100%)'],
    rainbow: ['Rainbow', '#FF6FD0', '#FFFFFF', '#5A1E9A', 'linear-gradient(115deg,#FF4058,#FF9A1E 20%,#FFE62E 38%,#3FE05A 56%,#22B8FF 74%,#A54DFF)'], galaxy: ['Galaxy', '#A58BFF', '#FFC8F6', '#120A3A', 'radial-gradient(circle at 30% 28%,#FF9FF0 0%,#9A3FF0 26%,#2A4FE8 52%,#150B45 100%)'], flame: ['Flame', '#FF7A1E', '#FFF0A0', '#A01808', 'linear-gradient(0deg,#FFE65A,#FF8A1E 45%,#E0281A)']
  };
  const css = key => { if (typeof key === 'number') key = (EGG.data.FINISHES[key] || {}).key; const c = CSS[key] || CSS.plain; return { name: c[0], color: c[1], light: c[2], dark: c[3], edge: c[3], glow: c[1] + '88', grad: c[4] }; };

  function warm(renderer, scene, camera, keys) { // one finish at a time, with a rest between, so the start screen keeps moving
    const L = (keys || KEYS).slice(), kit = EGG.petKit, body = Object.keys(kit.BODIES)[0]; return new Promise(done => { const next = () => { const k = L.shift(); if (!k) return done(); let pet; try { pet = apply(kit.make({ body, colors: ['#ffffff', '#ffffff', '#ffffff'] }), k); renderer.compile(pet.mesh, camera, scene); } catch (e) { console.warn('finishes.warm', k, e); } setTimeout(() => { if (pet) pet.dispose(); next(); }, 30); }; next(); });
  }
  const KEYS = Object.keys(SPEC).filter(k => k !== 'flame'), api = EGG.finishes = { KEYS, apply, remove, update, css, warm, quality: 1, colossal: (pet, key, o) => apply(pet, key, Object.assign({ big: true }, o)), shape: (pet, kind, o) => shape(pet, kind, o) };
  EGG.petLook = { LOOKS: Object.keys(SPEC), apply };      // the older name, still used by world.js for the giants
})();
