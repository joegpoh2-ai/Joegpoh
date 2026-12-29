/* world.js - puts the park together from the loaded art and answers "where is what".  window.EGG.world
   A model that is not in assets/ is simply absent (its collider and station still exist, so the game keeps working).

   AT                         position table: [x, z, turn in degrees]. Change the layout here
   build()                    after assets.load(). Merges everything static (one draw per atlas and side), places the colossal pets, writes the signs, bakes ground shade
   update(dt, heroPos)        rings, guide arrows, portal, colossal pets, signs
   setLive({ income, slots, slotCost, cash, nextBar, gain, price, best, portal })   live text. Any subset; numbers are formatted here (EGG.core.fmt), strings are shown as they are
        income    cash per second            -> "$9/s" on the gate
        slots     pen slots now              -> "7 > 8" on the slot board;  slotCost: its price, null = no more slots
        cash      what the player has        -> prices turn green (enough) or red (not yet)
        nextBar   index of the weight on sale (0-based), -1 or null = none left -> name and "+N per lift" over the ring, the weight itself, the price over the pad
        gain, price   override what EGG.data.BARS[nextBar] says
        best      best height (text or metres) -> record sign.   portal: 0 closed (dark, no label) … 1 open
   stations                   id -> { id, x, z, ry, r, cam, stand:{x,z,ry}, top:Vector3, obj }
        ids: trail (Trail Shop)  shop (Upgrades)  slots  ring (next weight)  pad (buy it)  gate  pen  portal  record  start
        x, z = where to walk to trigger it, r = trigger radius, stand = where the hero stands and looks, cam = good camera yaw (stage.shot({ base: 'shop', yaw: s.cam })), top = where a floating label belongs
   near(x, z)                 the station whose trigger the point is in, or null
   floorAt(x, z)              height to stand on (the pad), 0 on grass.   tallAt(x, z)  height of what stands there (camera uses it)
   colliders                  [{ t:'c', x, z, r, h } | { t:'b', x, z, hx, hz, ry, h }]
   collide(pos, r)            pushes a Vector3 out of colliders and keeps it inside the wall. Returns true if it touched something
   addCollider(c) -> remove()
   PEN                        { x0, x1, z0, z1 }  walkable pet area
   throwSpot(pos)             -> { x, z, yaw }  where the throw is filmed from there: hero turns to rotation.y = yaw, the camera looks from yaw, colossal pets behind (stage.meter uses it)
   setGoal({x, z, r, y, arrow} | null)   white arrows on the grass from the hero to the goal, and a bouncing arrow over it (arrow: false = without)
   ring(opts) -> R            a ring painted on the grass: { x, z, r, color, dashes, width, fill, glow, spin }; R.k 0..1 strength, R.remove()
   COLOSSI, colossi           the three giants behind the pen: change species, finish and place in COLOSSI */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, D = Math.PI / 180, V3 = T.Vector3, W = {}, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const AT = W.AT = { start: [0, 10, 180], gate: [0, -8, 0], trail: [-13.4, -2.6, 16], shop: [29.5, -1, -54], slots: [8.6, -7.2, -6], ring: [14.6, -1.2, 0], pad: [13.6, 7, 0], portal: [29, -29, -36], record: [0, -48.4, 0] };
  W.WALL_H = 17.5;                                                                    // about 1.4 times the gate, as in the reference picture
  const PEN = W.PEN = { x0: -19, x1: 19, z0: -36, z1: -8 }, RING_R = 4.7;
  const COLOSSI = W.COLOSSI = [
    { x: -34, z: -13, turn: 46, h: 29, look: 'crystal', facet: 5, make: { body: 'drake', colors: ['#2EB8FF', '#BFF3FF', '#0F7BE8'], eye: 'fierce', mouth: 'fang', iris: '#37E4FF', parts: ['antler'], partColors: ['#9FEFFF', '#FFFFFF', '#2FA8F5'] } },
    { x: -34, z: -38, turn: 36, h: 37, look: 'gold', facet: 4.5, make: { body: 'hopper', colors: ['#FFC21F', '#FFF0A8', '#F08A00'], eye: 'fierce', mouth: 'smirk', iris: '#ff5a1e', parts: ['crown', 'collar'], partColors: [['#FFE27A', '#E23A4E', '#FFB300'], ['#E23A4E', '#FFE27A', '#FFB300']] } },
    { x: -20, z: -41, turn: 20, h: 28, look: 'flame', facet: 5, make: { body: 'owl', colors: ['#FF5A1E', '#FFD23A', '#C8102E'], eye: 'fierce', mouth: 'none', iris: '#ffe14a', parts: ['featherwing', 'antler'], partColors: ['#FF7A1E', '#FFE24A', '#E8201E'] } }];
  const BAR_TINT = [['#FFB26B', '#F07A1E'], ['#E9E6F5', '#A9A6CC'], ['#FF8A5C', '#E8452E'], ['#C9D2E6', '#7C89AC'], ['#FFE86B', '#FFB300'], ['#8FF4FF', '#22B8F2'], ['#FFB03A', '#FF4A1E'], ['#FFF06B', '#FFC400'], ['#F1F3FF', '#A9B4E8'], ['#8CF0B0', '#2AB5F0'], ['#FFF6A0', '#FFC21F'], ['#D9A6FF', '#8B3DFF']];
  const BAR_NAME = ['Timber', 'Boulder', 'Iron', 'Monster Tyre', 'Gold', 'Crystal', 'Magma', 'Thunder', 'Moon', 'Planet', 'Star', 'Black Hole'];
  const A = () => EGG.assets, S = () => EGG.stage, find = k => A().first(k);
  const colliders = W.colliders = [], stations = W.stations = {}, placed = []; let root, clock = 0;
  const fmt = n => typeof n === 'string' ? n : EGG.core && EGG.core.fmt ? EGG.core.fmt(n) : n < 1000 ? String(Math.floor(n)) : (n / Math.pow(1000, Math.floor(Math.log10(n) / 3))).toPrecision(3).replace(/\.?0+$/, '') + ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi'][Math.floor(Math.log10(n) / 3)];

  /* place one model. Static parts are collected for merging; `__` parts and `solo` props stay separate objects */
  function put(key, x, z, turn, scale, o) {
    o = o || {}; const n = find(key); if (!n) return null; const g = A().prop(n); g.position.set(x, o.y || 0, z); g.rotation.set(0, (turn || 0) * D, 0); if (scale) typeof scale === 'number' ? g.scale.setScalar(scale) : g.scale.set(...scale); g.updateMatrixWorld(true);
    const e = { key, g, set: g.userData.set, sector: o.sector || 0, tint: o.tint || null, live: o.live || null, solo: !!o.solo, shade: o.shade !== false, x, z, turn: (turn || 0) * D }; placed.push(e); return e;
  }
  const box = e => new T.Box3().setFromObject(e.g), dims = {};
  const size = n => dims[n] || (dims[n] = (() => { const k = find(n); if (!k) return null; const b = new T.Box3().setFromObject(A().prop(k)); return { w: b.max.x - b.min.x, h: b.max.y, d: b.max.z - b.min.z, b }; })());
  const out = (x, z, ry, f, side) => ({ x: x + Math.sin(ry) * f + Math.cos(ry) * (side || 0), z: z + Math.cos(ry) * f - Math.sin(ry) * (side || 0) });

  function station(id, o) {
    const [x, z, t] = AT[id], ry = t * D, e = o.e, top = e ? box(e).max.y : o.h || 5, f = o.front || 0, p = out(x, z, ry, f);
    return stations[id] = { id, x: p.x, z: p.z, ry, r: o.r, obj: e ? e.g : null, e, top: new V3(x, top + .9, z), stand: { x: p.x, z: p.z, ry: ry + Math.PI }, cam: ry + (o.cam || 0) };
  }

  function build() {
    root = W.root = new T.Group(); root.name = 'world'; S().hub.add(root);
    ringMesh(); arrowMesh(); wall(); city(); pen(); stalls(); trees(); solid(); merge(); giants(); signs(); shade(); W.setLive({}); return W;
  }

  /* ---- square wall, 46 from the middle: bays, corners, swags of lights */
  function wall() {
    const H = S().HALF_PARK, w = size('wall'); if (!w) return; const n = Math.max(3, Math.round(2 * H / (w.w * W.WALL_H / w.h))), k = 2 * H / (n * w.w), up = k; W.wallH = w.h * up;   // scaled as a whole, so bricks and studs grow with it
    const L = size('lights');
    for (let s = 0; s < 4; s++) { const a = [0, -90, 180, 90][s], c = Math.cos(a * D), q = Math.sin(a * D); // s: 0 behind the pen, 1 right, 2 behind the start, 3 left
      const pos = (u, v) => { const x = u, z = -v; return [x * c + z * q, -x * q + z * c]; };
      for (let i = 0; i < n; i++) { const [x, z] = pos(-H + (i + .5) * 2 * H / n, H); put('wall', x, z, a, k, { sector: 1 + s, shade: false }); if (L) { const m = Math.max(1, Math.round(2 * H / n / (L.w * k))); for (let j = 0; j < m; j++) { const [lx, lz] = pos(-H + (i + (j + .5) / m) * 2 * H / n, H); put('lights', lx, lz, a, [2 * H / n / m / L.w, k, k], { sector: 1 + s, shade: false, y: W.lightsY === undefined ? 0 : W.lightsY }); } } }
      if (find('wall_corner')) { const [x, z] = pos(H, H); put('wall_corner', x, z, a, k, { sector: 1 + s, shade: false }); } }
  }
  /* ---- the city: huge towers all round, close behind the wall. [name, along the side, out from the wall, turn, scale] */
  const CITY = W.CITY = {
    0: [['tower_glass_b', -58, 26, 8, 1.05], ['tower_glass_a', -33, 20, 0, 1], ['block_stone', 6, 15, 0, 1], ['tower_glass_c', -11, 34, -4, 1.12], ['tower_lattice', 34, 24, -8, 1.05], ['tower_glass_b', 60, 30, -14, 1.1], ['block_brick', -78, 16, 0, 1], ['crane', 46, 52, 20, 1.1]],
    1: [['billboard', 5, 5, -4, 1.9], ['block_brick', -34, 15, 0, 1], ['tower_glass_c', -10, 26, 6, 1.1], ['tower_lattice', 18, 28, 0, 1.1], ['block_step', 40, 18, 0, 1], ['tower_glass_a', 62, 34, -6, 1.1], ['tower_glass_b', -54, 38, 0, 1.15]],
    2: [['block_stone', -26, 15, 0, 1], ['tower_glass_a', 0, 28, 4, 1.15], ['tower_glass_b', 28, 22, 0, 1.05], ['block_step', -52, 18, 0, 1], ['tower_lattice', 52, 30, 0, 1.05]],
    3: [['block_step', 30, 16, 0, 1], ['tower_glass_b', 6, 26, -6, 1.1], ['tower_glass_a', -22, 30, 6, 1.1], ['block_brick', -46, 16, 0, 1], ['tower_glass_c', 54, 34, 0, 1.15], ['tower_lattice', -68, 40, 0, 1.05]] };
  function city() {
    const H = S().HALF_PARK; for (let s = 0; s < 4; s++) { const a = [0, -90, 180, 90][s], c = Math.cos(a * D), q = Math.sin(a * D); for (const [n, u, v, t, k] of CITY[s]) { const X = u, Z = -(H + v), x = X * c + Z * q, z = -X * q + Z * c; put(n, x, z, a + t, k, { sector: 'c' + ((Math.atan2(x, -z) / (Math.PI / 6) + 12.5 | 0) % 12), shade: false }); } }   // twelve slices, so that only the towers in view are drawn
  }
  /* ---- pen: rails and posts, gate in the middle of the front */
  function pen() {
    const g = put('gate', AT.gate[0], AT.gate[1], AT.gate[2], 0, { sector: 0 }); station('gate', { e: g, r: 3, h: 10 }); const b = g ? box(g) : null; W.gateHalf = b ? Math.min(6, (b.max.x - b.min.x) / 2) : 4.8;
    stations.pen = { id: 'pen', x: 0, z: -22, ry: 0, r: 8, obj: null, top: new V3(0, 6, -22), stand: { x: 0, z: -14, ry: Math.PI }, cam: 0 };
    const f = size('fence'); if (!f) return; const p = size('fence_post');
    const run = (x0, z0, x1, z1, sec) => { const len = Math.hypot(x1 - x0, z1 - z0), n = Math.max(1, Math.round(len / f.w)), k = len / n / f.w, a = Math.atan2(-(z1 - z0), x1 - x0) / D; for (let j = 0; j < n; j++) { const t = (j + .5) / n; put('fence', x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, a, [k, 1, 1], { sector: sec }); } if (p) for (let j = 0; j <= n; j++) { const x = x0 + (x1 - x0) * j / n, z = z0 + (z1 - z0) * j / n; if (Math.abs(x) < W.gateHalf + .6 && z > PEN.z1 - 1) continue; const key = x.toFixed(1) + z.toFixed(1); if (done[key]) continue; done[key] = 1; put('fence_post', x, z, a, 0, { sector: sec }); } }, done = {}, gx = W.gateHalf - .3;
    run(PEN.x0, PEN.z1, -gx, PEN.z1, 0); run(gx, PEN.z1, PEN.x1, PEN.z1, 0); run(PEN.x1, PEN.z1, PEN.x1, PEN.z0, 5); run(PEN.x1, PEN.z0, PEN.x0, PEN.z0, 5); run(PEN.x0, PEN.z0, PEN.x0, PEN.z1, 5);
  }
  function stalls() {
    const st = (id, prop, o) => { const [x, z, t] = AT[id], e = put(prop, x, z, t, o.scale || 0, { sector: o.sector || 0, live: /__/, solo: o.solo, y: o.y, shade: id !== 'record' }); return station(id, Object.assign({ e }, o)); };
    st('trail', 'trailstall', { scale: 1.15, front: 6.3, r: 3.4, cam: .22, h: 9 }); st('shop', 'upstall', { scale: 1.15, front: 6.3, r: 3.4, cam: .3, sector: 6, h: 9 }); st('slots', 'slotboard', { front: 2.4, r: 2.3, cam: .1, h: 4.4 });
    st('ring', 'none', { r: RING_R, h: 6 }); st('pad', 'pad', { r: 2.1, solo: true, h: .4 }); st('portal', 'portal', { front: 4, r: 3.2, cam: .15, sector: 7, h: 12 }); st('record', 'recordsign', { r: 0, sector: 1, h: 14, y: (W.wallH || 9) - .4, scale: 1.75 });
    stations.ring.cam = .14; stations.pad.stand = { x: AT.pad[0], z: AT.pad[1], ry: Math.atan2(AT.ring[0] - AT.pad[0], AT.ring[1] - AT.pad[1]) }; stations.start = { id: 'start', x: AT.start[0], z: AT.start[1], ry: AT.start[2] * D, r: 0, obj: null, top: new V3(AT.start[0], 6, AT.start[1]), stand: { x: AT.start[0], z: AT.start[1], ry: AT.start[2] * D }, cam: 0 };
    const pe = stations.pad.e; W.padH = pe ? box(pe).max.y : 0;
    const t = stations.trail, s = stations.shop, c = (q, color) => W.ring({ x: q.x, z: q.z, r: 3.4, color, dashes: 12, width: .5, fill: 1, glow: 5, spin: .12 }); t.ring = c(t, '#12E6FF'); s.ring = c(s, '#FFC814'); stations.ring.ring = W.ring({ x: AT.ring[0], z: AT.ring[1], r: RING_R, color: '#ffffff', dashes: 18, width: .34, fill: .04, glow: 0, spin: .1 });
  }
  /* few trees, by the wall, in groups of different sizes */
  const TREES = W.TREES = [['tree_a', -40, 22, 20, 1.65], ['bush', -41, 16, 0, 1.62], ['tree_b', 41, -17, 40, 1.65], ['bush', 41, -10, 10, 1.35], ['tree_a', 38, -40, 0, 1.88], ['bush', 32.5, -41.5, 60, 1.62], ['tree_b', 40, 26, 110, 1.5], ['tree_a', -39, 40, 200, 1.72], ['bush', -33, 42, 30, 1.62], ['tree_b', 24, 41, 80, 1.65], ['bush', 29.5, 42, 0, 1.35], ['tree_b', -10, 42, 10, 1.42], ['bush', 9, -42.5, 0, 1.49], ['bush', -4, -42.8, 90, 1.22]];
  const crowns = [];
  function trees() { for (const [k, x, z, t, s] of TREES) { const e = put(k, x, z, t, s, { sector: Math.abs(z) > Math.abs(x) ? (z < 0 ? 1 : 3) : x > 0 ? 2 : 4 }); if (e) { colliders.push({ t: 'c', x, z, r: k === 'bush' ? 1.6 * s : 1.3 * s, h: 3 }); e.g.updateMatrixWorld(true); crowns.push(box(e)); } } }

  /* everything you cannot walk through */
  function solid() {
    const b = (x, z, hx, hz, ry, h) => colliders.push({ t: 'b', x, z, hx, hz, ry: ry || 0, h: h || 9 });
    for (const [id, hx, hz, h] of [['trail', 5, 2.6, 9], ['shop', 5, 2.6, 9], ['slots', 2.6, .5, 4], ['portal', 5, 1.6, 11]]) { const [x, z, t] = AT[id], e = stations[id].e; let w = hx, d = hz, ox = 0, oz = 0, H = h; if (e) { const r = e.g.rotation.y; e.g.rotation.y = 0; e.g.updateMatrixWorld(true); const q = box(e); e.g.rotation.y = r; e.g.updateMatrixWorld(true); w = (q.max.x - q.min.x) / 2 * .9; d = (q.max.z - q.min.z) / 2 * .82; ox = (q.max.x + q.min.x) / 2 - x; oz = (q.max.z + q.min.z) / 2 - z; H = q.max.y; } const p = out(x, z, t * D, oz, ox); b(p.x, p.z, w, d, t * D, id === 'trail' || id === 'shop' ? Math.min(H, 11) : H); }
    const g = W.gateHalf || 4.8; for (const s of [-1, 1]) colliders.push({ t: 'c', x: s * (g - .5), z: PEN.z1, r: .8, h: 9 });
    b((PEN.x0 - g) / 2, PEN.z1, (-g - PEN.x0) / 2, .4, 0, 2.6); b((PEN.x1 + g) / 2, PEN.z1, (PEN.x1 - g) / 2, .4, 0, 2.6); b(PEN.x1, -22, .4, 14, 0, 2.6); b(PEN.x0, -22, .4, 14, 0, 2.6); b(0, PEN.z0, 19, .4, 0, 2.6);
    COLOSSI.forEach(c => colliders.push({ t: 'c', x: c.x, z: c.z, r: c.h * .36, h: c.h }));
  }
  function collide(p, r) {
    let hit = false; const y = p.y || 0; for (let pass = 0; pass < 2; pass++) for (const c of colliders) { if (y > c.h) continue;
      if (c.t === 'c') { const dx = p.x - c.x, dz = p.z - c.z, q = c.r + r, d = dx * dx + dz * dz; if (d < q * q) { const l = Math.sqrt(d) || 1e-4; p.x = c.x + dx / l * q; p.z = c.z + dz / l * q; hit = true; } }
      else { const s = Math.sin(c.ry), k = Math.cos(c.ry), dx = p.x - c.x, dz = p.z - c.z, lx = dx * k - dz * s, lz = dx * s + dz * k, qx = clamp(lx, -c.hx, c.hx), qz = clamp(lz, -c.hz, c.hz), nx = lx - qx, nz = lz - qz, d = Math.hypot(nx, nz); if (d < r) { let ox, oz; if (d > 1e-5) { ox = qx + nx / d * r; oz = qz + nz / d * r; } else { const ex = c.hx - Math.abs(lx), ez = c.hz - Math.abs(lz); if (ex < ez) { ox = Math.sign(lx || 1) * (c.hx + r); oz = lz; } else { ox = lx; oz = Math.sign(lz || 1) * (c.hz + r); } } p.x = c.x + ox * k + oz * s; p.z = c.z - ox * s + oz * k; hit = true; } } }
    const R = S().HALF_PARK - 1.3 - r; for (const k of ['x', 'z']) if (Math.abs(p[k]) > R) { p[k] = Math.sign(p[k]) * R; hit = true; } return hit;
  }
  const inside = (c, x, z, m) => { const dx = x - c.x, dz = z - c.z; if (c.t === 'c') return dx * dx + dz * dz < (c.r + m) * (c.r + m); const s = Math.sin(c.ry), k = Math.cos(c.ry); return Math.abs(dx * k - dz * s) < c.hx + m && Math.abs(dx * s + dz * k) < c.hz + m; };
  /* is this point inside a tree, a bush or a giant? The camera asks before it goes there */
  function solidAt(x, y, z) { const q = 1.5; for (const b of crowns) if (x > b.min.x - q && x < b.max.x + q && y < b.max.y + 1 && y > b.min.y - 1 && z > b.min.z - q && z < b.max.z + q) return true; for (const c of COLOSSI) if (y < c.h * 1.05 && Math.hypot(x - c.x, z - c.z) < c.h * .46) return true; return false; }
  function tallAt(x, z) { let h = 0; for (const c of colliders) if (c.h > h && c.h < 13 && inside(c, x, z, 0)) h = c.h; return h; }
  function floorAt(x, z) { const p = AT.pad; return W.padH && Math.hypot(x - p[0], z - p[1]) < 2.1 ? W.padH + padY : 0; }
  function near(x, z) { let best = null, bd = 1e9; for (const id of ['pad', 'trail', 'shop', 'slots', 'portal', 'gate']) { const s = stations[id]; if (!s) continue; const d = Math.hypot(x - s.x, z - s.z); if (d < s.r && d < bd) { bd = d; best = s; } } return best; }
  /* the throw is filmed from here: towards the giants, with room for the lens */
  function throwSpot(p) {
    const C = [-30, -27], yaw = (x, z) => { const az = Math.atan2(C[0] - x, -(C[1] - z)); return -(az - 15 * D); }, R = S().HALF_PARK - 3;
    const ok = (x, z) => { const y = yaw(x, z), sx = Math.sin(y), cz = Math.cos(y); if ((x < -9 && z < 4) || (z < -5 && Math.abs(x) < 21)) return false; for (const c of colliders) { if (inside(c, x, z, 1.6)) return false; for (let d = 3; d <= 15; d += 2) if (inside(c, x + sx * d, z + cz * d, .8) && c.h > 2) return false; } return Math.abs(x + sx * 15) < R && Math.abs(z + cz * 15) < R; };
    let x = p.x, z = p.z; if (!ok(x, z)) { let bd = 1e9; for (const [a, b] of [[0, 10], [6, 13], [-5, 14], [12, 14], [2, 20], [18, 12], [24, 4], [-12, 20]]) { if (!ok(a, b)) continue; const d = Math.hypot(a - p.x, b - p.z); if (d < bd) { bd = d; x = a; z = b; } } } return { x, z, yaw: yaw(x, z) };
  }

  /* ---- one mesh per atlas and side; moving parts and solo props stay objects */
  function merge() {
    const bins = {};
    for (const e of placed) { if (e.solo) { root.add(e.g); e.g.traverse(o => { if (o.isMesh) o.castShadow = false; }); continue; } const skip = e.live; for (const m of A().meshes(e.g, skip, null)) { const k = e.set + '|' + e.sector + (m.mesh.material === A().mat(e.set) ? '' : '|glow'); (bins[k] || (bins[k] = { mat: m.mesh.material, list: [] })).list.push({ geo: m.geo, matrix: new T.Matrix4().multiplyMatrices(e.g.matrixWorld, m.matrix), tint: e.tint }); } if (skip) lift(e); }
    for (const k in bins) { const m = new T.Mesh(A().merge(bins[k].list), bins[k].mat); m.name = 'static_' + k.replace(/\|/g, '_'); m.receiveShadow = !/city/.test(k); m.castShadow = false; m.matrixAutoUpdate = false; m.frustumCulled = false; m.geometry.computeBoundingBox(); statics.push(m); root.add(m); }
    S().onRender = cull;
  }
  /* tighter than three's bounding spheres: a tall tower beside the camera is not drawn */
  const statics = [], fru = new T.Frustum(), fm = new T.Matrix4(); function cull(cam) { if (!S().hub.visible) return; fru.setFromProjectionMatrix(fm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); for (const m of statics) m.visible = fru.intersectsBox(m.geometry.boundingBox); }
  function lift(e) { const L = []; e.g.traverse(o => { if (o !== e.g && e.live.test(o.name) && !(o.parent && e.live.test(o.parent.name))) L.push(o); }); e.parts = {}; for (const p of L) { root.attach(p); p.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = true; } }); (e.parts[p.name.split('__')[1].toLowerCase()] = p).userData.rest = { p: p.position.clone(), q: p.quaternion.clone(), s: p.scale.clone() }; } }
  /* the ground shade is drawn from the props themselves, before they are gone into the merged meshes */
  function shade() { const g = new T.Group(), L = placed.filter(e => e.shade); L.forEach(e => { if (!e.g.parent) g.add(e.g); }); S().hub.add(g); g.updateMatrixWorld(true); S().bakeGround([g, ...L.filter(e => e.solo).map(e => e.g)]); S().hub.remove(g); }

  /* ---- the giants */
  const colossi = W.colossi = [];
  function giants() {
    const kit = EGG.petKit; if (!kit || !A().petsReady) return;
    COLOSSI.forEach((c, i) => { let pet; try { pet = kit.make(Object.assign({ scale: 1 }, c.make)); } catch (e) { return; } const g = pet.mesh.geometry; g.computeBoundingBox(); pet.mesh.scale.setScalar(c.h / g.boundingBox.max.y); pet.mesh.position.set(c.x, 0, c.z); pet.mesh.rotation.y = c.turn * D; if (EGG.petLook) EGG.petLook.apply(pet, c.look, { facet: c.facet || 7, big: true }); pet.mesh.frustumCulled = true; pet.mesh.castShadow = false; pet.mesh.receiveShadow = false; pet.mesh.name = 'colossus'; root.add(pet.mesh); const clip = kit.clip('idle'); if (clip) { const a = pet.mixer.clipAction(clip); a.play(); a.time = i * .7; } colossi.push({ pet, c }); S().blob({ x: c.x, z: c.z, r: c.h * .32, d: c.h * .3, k: .7 }); });
  }

  /* ---- rings on the grass: every ring in one draw */
  const rings = []; let ringM = null; const MAXR = 12;
  function ringMesh() {
    const pos = [], kind = [], ix = []; pos.push(-1.35, 0, -1.35, 1.35, 0, -1.35, -1.35, 0, 1.35, 1.35, 0, 1.35); kind.push(0, 0, 0, 0); ix.push(0, 2, 1, 1, 2, 3); const n = 40; for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2; for (const y of [0, 1]) { pos.push(Math.cos(a), y, Math.sin(a)); kind.push(1); } } for (let i = 0; i < n; i++) { const b = 4 + i * 2; ix.push(b, b + 1, b + 2, b + 2, b + 1, b + 3); }
    const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('aKind', new T.Float32BufferAttribute(kind, 1)); g.setIndex(ix); for (const [k, s] of [['aP', 4], ['aC', 4], ['aD', 4]]) { const a = new T.InstancedBufferAttribute(new Float32Array(MAXR * s), s); a.setUsage(T.DynamicDrawUsage); g.setAttribute(k, a); } g.instanceCount = 0;
    ringM = new T.Mesh(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3, uniforms: { uTime: toyMaterial.time },
      vertexShader: 'attribute float aKind; attribute vec4 aP, aC, aD; varying vec3 vL; varying float vKind, vF; varying vec4 vC, vD; uniform float uTime; void main(){ vKind = aKind; vF = 1.0; vC = aC; vD = aD; vL = position; vec3 p = position; p.xz *= aP.z; float h = floor( aD.w ) * 0.1; p.y = aKind > 0.5 ? p.y * h : 0.035; if ( aKind > 0.5 && h < 0.05 ) p *= 0.0; p.xz += aP.xy; vL.y = position.y; if ( aKind > 0.5 ) vF = abs( dot( position.xz, normalize( cameraPosition.xz - p.xz ) ) ); gl_Position = projectionMatrix * viewMatrix * vec4( p, 1.0 ); }',
      fragmentShader: `varying vec3 vL; varying float vKind, vF; varying vec4 vC, vD; uniform float uTime; void main(){ vec3 c = vC.rgb; float a;
	if ( vKind > 0.5 ) { float t = vL.y; a = pow( 1.0 - t, 1.55 ) * ( 0.9 + 0.1 * sin( uTime * 2.2 + t * 5.0 ) ); c = mix( c, vec3( 1.0 ), 0.28 * ( 1.0 - t ) ); if ( !gl_FrontFacing ) a *= 0.7; a *= smoothstep( 0.0, 0.75, vF ); }
	else { float r = length( vL.xz ), w = vD.y, ang = atan( vL.z, vL.x ) / 6.28318 + uTime * fract( vD.w ) * 0.1, seg = fract( ang * vD.x ), arc = 6.28318 / vD.x; vec2 q = vec2( max( 0.0, ( abs( seg - 0.5 ) - 0.31 ) * arc ), abs( r - 1.0 ) ); float d = length( q ) - w * 0.5, aa = fwidth( r ) * 0.9; float dash = 1.0 - smoothstep( -aa, aa, d );
		float inner = smoothstep( 1.0, 0.2, r ) * 0.55 + smoothstep( 0.45, 1.0, r ) * step( r, 1.0 ) * 0.9, halo = exp( -max( 0.0, r - 1.0 ) * 9.0 ) * step( 1.0, r ) * 0.9; a = max( vD.z * ( r < 1.0 ? inner : halo ), dash ); c = mix( c, vec3( 1.0 ), max( dash * 0.30, vD.z * 0.25 * smoothstep( 1.0, 0.2, r ) ) ); }
	gl_FragColor = vec4( c, a * vC.a ); if ( gl_FragColor.a < 0.003 ) discard; 
	#include <colorspace_fragment>
}` })); ringM.frustumCulled = false; ringM.renderOrder = 2; ringM.name = 'rings'; root.add(ringM);
  }
  W.ring = o => { const R = Object.assign({ x: 0, z: 0, r: 3, color: '#ffffff', dashes: 12, width: .25, fill: .2, glow: 0, spin: .1, k: 1 }, o); R.col = new T.Color(R.color); R.remove = () => { const i = rings.indexOf(R); if (i >= 0) rings.splice(i, 1); }; rings.push(R); return R; };
  function stepRings() { const a = ringM.geometry.attributes; let n = 0; for (const R of rings) { if (R.k <= .001 || n >= MAXR) continue; a.aP.setXYZW(n, R.x, R.z, R.r, 0); a.aC.setXYZW(n, R.col.r, R.col.g, R.col.b, R.k); a.aD.setXYZW(n, R.dashes, R.width / R.r, R.fill, Math.round(R.glow * 10) + clamp(R.spin, 0, .99)); n++; } ringM.geometry.instanceCount = n; ringM.visible = n > 0; a.aP.needsUpdate = a.aC.needsUpdate = a.aD.needsUpdate = true; }

  /* ---- white arrows on the grass to the goal: fat moulded chevrons that run towards it */
  let goal = null, arrows = null, over = null; const am = new T.Matrix4(), aq = new T.Quaternion(), Y = new V3(0, 1, 0), tv = new V3();
  function arrowMesh() {
    const s = new T.Shape(); s.moveTo(-.62, -.5); s.lineTo(-.2, -.5); s.lineTo(.42, 0); s.lineTo(-.2, .5); s.lineTo(-.62, .5); s.lineTo(-.06, 0); s.closePath(); const g = new T.ExtrudeGeometry(s, { depth: .1, bevelEnabled: true, bevelThickness: .06, bevelSize: .07, bevelSegments: 2, curveSegments: 1 }); g.rotateX(-Math.PI / 2); g.rotateY(Math.PI / 2); // points to -z
    const m = toyMaterial({ color: '#ffffff', gloss: .35, rimAmt: .1, shade: '#9fd0ff', shadeAmt: .4 }); m.userData.u.uGlow.value = .35; arrows = new T.InstancedMesh(g, m, 20); arrows.count = 0; arrows.frustumCulled = false; arrows.name = 'arrows'; root.add(arrows);
    over = S().label({ size: 2.1, minPx: 26, maxPx: 90, hidden: true, bias: 2 }, [{ t: S().ICON.down, c: '#ffffff', c2: '#e3ecff' }]);
  }
  function stepArrows(h) {
    if (!goal || !h) { arrows.count = 0; if (over) over.hidden = true; return; } const dx = goal.x - h.x, dz = goal.z - h.z, d = Math.hypot(dx, dz), stop = goal.r === undefined ? 1.6 : goal.r; let n = 0; if (d > stop + 2.4) { aq.setFromAxisAngle(Y, Math.atan2(-dx, -dz)); const gap = 2.7; for (let s = 2 + (clock * 2.4 % gap); s < d - stop + .4 && n < 20; s += gap) { const k = clamp(Math.min((s - 1.8) / 2.6, (d - stop + .9 - s) / 1.2), 0, 1); if (k <= .02) continue; const q = .85 + .7 * Math.min(1, s / Math.max(6, d)); am.compose(tv.set(h.x + dx / d * s, .06 + floorAt(h.x + dx / d * s, h.z + dz / d * s), h.z + dz / d * s), aq, new V3(q * k, 1, q * k)); arrows.setMatrixAt(n++, am); } } arrows.count = n; arrows.instanceMatrix.needsUpdate = true;
    if (over) { over.hidden = goal.arrow === false || d < stop + .6; over.pos.set(goal.x, (goal.y === undefined ? 4.6 : goal.y) + Math.abs(Math.sin(clock * 3.6)) * .8, goal.z); }
  }

  /* ---- signs: everything written in the park */
  const L = W.labels = {}, live = W.live = { income: 0, slots: 1, slotCost: null, cash: Infinity, nextBar: null, best: '', portal: 0 };
  const local = (id, x, y, z) => { const [ax, az, t] = AT[id], p = out(ax, az, t * D, z, x); return new V3(p.x, y, p.z); };
  function signs() {
    const lab = S().label, t = stations;
    L.trail = lab({ pos: local('trail', 0, t.trail.top.y + .1, 0), size: 1.0, minPx: 11, maxPx: 46, bias: 5 }, [{ t: 'Trail Shop', c: '#5CF1FF', c2: '#0FB4F5' }]);
    L.shop = lab({ pos: local('shop', 0, t.shop.top.y + .1, 0), size: 1.0, minPx: 11, maxPx: 46, bias: 5 }, [{ t: 'Upgrades', c: '#FFF06B', c2: '#FF9A1E' }]);
    const G = W.GATE_BOARD, B = W.SLOT_BOARD;
    L.gate = lab({ pos: local('gate', G.x, G.y, G.z), size: G.size, yaw: AT.gate[2] * D, valign: 'middle', bias: .25 }, ''); L.slots = lab({ pos: local('slots', B.x, B.y, B.z), size: B.size, yaw: AT.slots[2] * D, valign: 'middle', bias: .2 }, ''); L.slotPrice = lab({ pos: local('slots', B.px, B.py, B.pz), size: B.psize, yaw: AT.slots[2] * D, valign: 'middle', bias: .2 }, '');
    L.bar = lab({ pos: new V3(AT.ring[0], 9, AT.ring[1]), size: .95, minPx: 10, maxPx: 58, bias: 3 }, ''); L.price = lab({ pos: new V3(AT.pad[0], 2.1, AT.pad[1]), size: .95, minPx: 12, maxPx: 54, bias: 2 }, '');
    L.portal = lab({ pos: local('portal', 0, t.portal.top.y, 0), size: 1.3, minPx: 11, maxPx: 60, bias: 3, hidden: true }, [{ t: 'Rebirth', c: '#FFC2FF', c2: '#C457FF' }]); const R = W.RECORD; const rk = 1.75, ry0 = t.record.e ? (W.wallH || 9) - .4 : 8; L.record = lab({ pos: local('record', R.x * rk, ry0 + R.y * rk, R.z * rk), size: R.size * rk, yaw: AT.record[2] * D, valign: 'middle', bias: 1 }, '');
  }
  W.GATE_BOARD = { x: 0, y: 7.35, z: .42, size: .68 }; W.SLOT_BOARD = { x: .72, y: 3.92, z: .42, size: .84, px: 0, py: 2.62, pz: .62, psize: .56 };   // where the blank panels are on the models
  W.RECORD = { x: .55, y: 4.35, z: .35, size: 1.3 }   // on the sign, in its own units;
  W.barName = i => { const b = EGG.data && EGG.data.BARS && EGG.data.BARS[i]; return b && b.name && !/hay|churn|pumpkin/i.test(EGG.data.BARS[0].key || '') ? b.name : BAR_NAME[i] + ' Bar'; };
  function setLive(o) {
    Object.assign(live, o || {}); if (!L.gate) return; const v = live, green = ['#7DFF3C', '#22C40A'], red = ['#FF6A5C', '#E3141E'], ok = c => v.cash >= c || typeof c === 'string';
    L.gate.set([{ t: v.title || 'YOUR PEN', c: '#ffffff', c2: '#ffffff' }, { t: '$' + (typeof v.income === 'number' && EGG.core && EGG.core.fmtRate ? EGG.core.fmtRate(v.income) : fmt(v.income)) + '/s', c: green[0], c2: green[1] }]);
    const full = v.slotCost === null || v.slotCost === undefined; L.slots.set([full ? [{ t: v.slots, c: '#ffffff' }] : [{ t: v.slots + ' ', c: '#ffffff' }, { t: '> ' + (v.slots + 1), c: '#C6FF5C', c2: '#5FE01E' }]]); L.slotPrice.set(full ? 'MAX' : [{ t: '$' + fmt(v.slotCost), c: '#ffffff', c2: ok(v.slotCost) ? '#ffffff' : '#FFC9C4' }]);
    const i = v.nextBar, none = i === null || i === undefined || i < 0, b = !none && EGG.data && EGG.data.BARS && EGG.data.BARS[i] || {}, tint = BAR_TINT[i] || BAR_TINT[0]; W.price = none ? 0 : v.price !== undefined ? v.price : b.cost || 0;
    L.bar.hidden = L.price.hidden = none; if (!none) { const gain = v.gain !== undefined ? v.gain : b.gain || 1; L.bar.set([{ t: W.barName(i), c: tint[0], c2: tint[1] }, { t: '+' + fmt(gain) + ' per lift', c: '#5CEBFF', c2: '#18B9F2', s: .72 }]); const y = ok(W.price); L.price.set([{ t: '$' + fmt(W.price), c: (y ? green : red)[0], c2: (y ? green : red)[1] }]); }
    if (EGG.bars && EGG.bars.next) EGG.bars.next(none ? -1 : i); stations.ring.ring.k = none ? .4 : 1;
    const best = typeof v.best === 'number' ? (EGG.core && EGG.core.fmtHeight ? EGG.core.fmtHeight(v.best) : v.best + ' m') : v.best; L.record.set(best ? [{ t: 'BEST', c: '#BFD8FF', c2: '#8FB6FF', s: .62 }, { t: best, c: '#FFE86B', c2: '#FFB300' }] : ''); L.portal.hidden = !v.portal; portalOpen(!!v.portal);
  }

  /* closed: the whirl sleeps, dark and still, and the lights on the arch are off */
  let isOpen = null, spinV = 0; function portalOpen(on) { const p = stations.portal && stations.portal.e; if (isOpen === on || !p || !p.parts) return; isOpen = on; const w = p.parts.swirl, g = p.parts.glow; if (g) g.visible = on; if (w) w.traverse(o => { if (!o.isMesh) return; const q = o.userData.lit = o.userData.lit || o.material; o.material = on ? q : A().matVariant(p.set, { gloss: 0, color: '#3a3474' }, 'asleep'); }); }
  let padY = 0, swirl = null, gateBack = false;
  function update(dt, h) {
    clock += dt; stepRings(); stepArrows(h);
    for (const q of colossi) { q.pet.mixer.update(dt * .55); q.pet.flap && q.pet.flap(clock * .12, .16); }
    const gl = W.labels.gate, gb = S().view && S().camera ? S().camera.position.z < AT.gate[1] : false; if (gl && gb !== gateBack) { gateBack = gb; gl.pos.copy(local('gate', gb ? -W.GATE_BOARD.x : W.GATE_BOARD.x, W.GATE_BOARD.y, gb ? -W.GATE_BOARD.z : W.GATE_BOARD.z)); gl.o.yaw = AT.gate[2] * D + (gb ? Math.PI : 0); }   // the board can be read from inside the pen too
    const p = stations.portal; if (p.e && p.e.parts) { swirl = swirl || p.e.parts.swirl; if (swirl) { swirl.quaternion.copy(swirl.userData.rest.q); spinV += dt * (isOpen ? .7 : .04); swirl.rotateZ(-spinV); } }
    const on = h && Math.hypot(h.x - AT.pad[0], h.z - AT.pad[1]) < 2.1, pe = stations.pad.e; padY += ((on ? -.14 : 0) - padY) * (1 - Math.exp(-dt * 16)); if (pe) pe.g.position.y = padY;
    for (const id of ['trail', 'shop']) { const s = stations[id]; if (!s.ring) continue; const d = h ? Math.hypot(h.x - s.x, h.z - s.z) : 99; s.ring.r = 3.4 * (1 + .03 * Math.sin(clock * 2.4)); s.ring.glow = 4.8 + (d < s.r ? 1.4 : 0); }
  }
  Object.assign(W, { build, update, collide, floorAt, tallAt, solidAt, near, throwSpot, setLive, addCollider(c) { colliders.push(c); return () => { const i = colliders.indexOf(c); if (i >= 0) colliders.splice(i, 1); }; }, setGoal(g) { goal = g || null; }, find });
  EGG.world = W;
})();
