/* world.js - puts the farm together from the loaded art and answers "where is what".  window.EGG.world
   A model that is not in assets/ is simply absent (its collider and station still exist, so the game keeps working).

   AT                         position table: [x, z, turn in degrees, radius]. Change the layout here (and PATHS / PADS in stage.js).
                              Two changes from the first plan, made by looking: the mast stands left of the gate, so it no longer hides the bus and balances the silo;
                              bar stand, cart and bus moved 2 units outwards, so nothing overlaps from the start view
   build()                    after assets.load(). Merges everything static (one draw per atlas and sector), bakes ground shade
   update(dt, heroPos)        windmills, dish, hens, flag, springs, chalk arrows
   stations                   id -> { id, x, z, ry, r, floor, stand:{x,z,ry}, top:Vector3, obj }  ids: mat barstand nest mast shop trail gate pen slots silo
                              `stand` = where the hero should stand and look, `cam` = good camera yaw while there (stage.shot({ base: 'shop', yaw: s.cam })), `top` = where a floating label belongs, `r` = trigger radius
   near(x, z)                 the station whose trigger the point is in, or null
   floorAt(x, z)              height to stand on (lift mat, nest bowl, slab…), 0 on grass
   tallAt(x, z)               height of what stands there (camera uses it)
   colliders                  [{ t:'c', x, z, r, h } | { t:'b', x, z, hx, hz, ry, h }]
   collide(pos, r)            pushes a Vector3 out of colliders and keeps it inside the wall. Returns true if it touched something
   addCollider(c) -> remove()
   PEN                        { x0, x1, z0, z1, pond:{x,z,r}, rock:{x,z,y}, coop:{x,z} }  walkable pet area
   setNest(k)                 -1 stretched … 0 rest … 1 fully pressed. Returns the bowl height; floorAt(nest) follows it
   setRecord(k, instant)      flag height on the mast, 0..1
   setPortholes(n | [bool…])  how many places are reached: that many portholes light up
   openGate(k)                0 closed … 1 open
   setGoal({x,z} | null, from) chalk arrows on the grass from the hero to the goal
   hens                       [{ obj, x, z }] living hens; hop(i) makes one jump (reaction to a mega lift: world.startle()) */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, D = Math.PI / 180, V3 = T.Vector3, W = {};
  const AT = W.AT = { start: [0, 9, 0, 1], mat: [-7, 0, 0, 3.6], barstand: [-15.5, -4.5, 24, 2.8], nest: [7, -7, 0, 3.4], mast: [-7.4, -19.2, 14, 1.1], shop: [-14, -15.5, 35, 3.6], trail: [15, -17, -40, 3.8], gate: [0, -21, 0, 2.6], slots: [5, -18.5, -8, 1.8], silo: [8, -49, -8, 5], pond: [-8, -34, 0, 4.2], rock: [6, -36, 0, 2.6], coop: [11, -29, -35, 2.6] };
  const PEN = W.PEN = { x0: -16, x1: 16, z0: -41, z1: -21, pond: { x: -8, z: -34, r: 4.2 }, rock: { x: 6, z: -36, y: 2.2 }, coop: { x: 11, z: -29 } };
  const NAME = { // our id -> accepted model names, first hit wins
    mat: ['liftmat', 'lift_mat', 'mat'], barstand: ['barstand', 'bar_stand'], nest: ['nest'], mast: ['mast'], shop: ['feedcart', 'shop'], trail: ['bus', 'eggbus'], gate: ['gate'], slots: ['slotsign', 'slot_sign'], silo: ['silo'], pond: ['pondrim', 'pond'], rock: ['champrock', 'champ_rock', 'rock'], coop: ['coop'],
    wall: ['wall_plain'], wall2: ['wall_plain_b', 'wall_plain'], post: ['fence_post'], slab: ['slab'], mural: ['wall_mural'], door: ['wall_door'], fence: ['fence_a', 'fence'], fence2: ['fence_b', 'fence2', 'fence_a'], fence3: ['fence_c', 'fence3', 'fence_b', 'fence_a'], tree: ['tree_a', 'tree'], tree2: ['tree_b', 'tree2', 'tree_a'], bush: ['bush'], hen: ['hen'],
    churn: ['churn', 'milk_churn'], tyre: ['tyre', 'tire'], crate: ['crate_eggs', 'crate', 'egg_crate', 'eggcrate'], barrow: ['barrow', 'wheelbarrow'], hay: ['hay', 'haybale', 'hay_bale'], drum: ['drum', 'oildrum', 'oil_drum'],
    silos: ['sky_silos', 'twinsilos', 'twin_silos', 'skyline_silos'], tower: ['sky_tower', 'watertower', 'water_tower', 'skyline_tower'], mill: ['sky_mill', 'windmill', 'skyline_windmill'], barn: ['sky_barn', 'domebarn', 'domed_barn', 'dome_barn', 'skyline_barn', 'skyline_dome'], dish: ['sky_dish', 'dish', 'radio_dish', 'radiodish', 'skyline_dish'] };
  const A = () => EGG.assets, S = () => EGG.stage, find = k => A().first(NAME[k] || k);
  const colliders = W.colliders = [], stations = W.stations = {}, movers = [], placed = [], hens = W.hens = []; let root, penned = [], nest = { k: 0, v: 0, y: 0 }, flag = null, gate = null, ports = null, arrows = null, clock = 0;
  const az = (deg, r) => [Math.sin(deg * D) * r, -Math.cos(deg * D) * r];

  /* place one model. Static parts are collected for merging; `__` parts stay separate objects when `live` is set */
  function put(key, x, z, turn, scale, o) {
    o = o || {}; const n = find(key); if (!n) return null; const g = A().prop(n); g.position.set(x, o.y || 0, z); g.rotation.set(o.tilt || 0, (turn || 0) * D, o.roll || 0); if (scale) typeof scale === 'number' ? g.scale.setScalar(scale) : g.scale.set(...scale); g.updateMatrixWorld(true);
    const e = { key, g, set: g.userData.set, sector: o.sector || 0, tint: o.tint || null, live: o.live || null, shade: o.shade !== false }; placed.push(e); return e;
  }
  const box = e => new T.Box3().setFromObject(e.g);

  const SIDE = { shop: 'left', barstand: 'left', trail: 'right', slots: 'pen', coop: 'pen', rock: 'pen', pond: 'pen', mast: 'mast', silo: 'silo' };   // merged apart, so a close-up skips what is off screen
  function station(id, extra) {
    const [x, z, t, r] = AT[id], ry = t * D, e = extra && extra.obj !== undefined ? extra.obj : put(id, x, z, t, 0, Object.assign({ sector: SIDE[id] || 0 }, extra)); const b = e ? box(e) : null, h = b ? b.max.y : 3, f = extra && extra.front || 0;
    return stations[id] = { id, x, z, ry, r, floor: 0, obj: e && e.g, e, top: new V3(x, h + .8, z), stand: { x: x + Math.sin(ry) * f, z: z + Math.cos(ry) * f, ry: ry + Math.PI } };
  }
  /* height of a surface: straight ray from above, `within` picks the highest hit below that height */
  const ray = new T.Raycaster(); function surface(e, x, z, below) { if (!e) return 0; ray.set(new V3(x, 60, z), new V3(0, -1, 0)); const h = ray.intersectObject(e.g, true).filter(q => q.point.y < (below || 99)); return h.length ? h[0].point.y : 0; }

  function build() {
    root = W.root = new T.Group(); root.name = 'world'; S().hub.add(root);
    // ---- stations
    station('mat', { live: /__/ }); stations.mat.floor = surface(stations.mat.e, AT.mat[0], AT.mat[1], 1.2); stations.mat.stand = { x: AT.mat[0], z: AT.mat[1], ry: 0 };
    station('barstand', { front: 3 }); station('nest', { live: /__/ }); stations.nest.stand = { x: AT.nest[0], z: AT.nest[1], ry: 0 }; stations.nest.rest = stations.nest.floor = surface(stations.nest.e, AT.nest[0], AT.nest[1], 4);
    station('mast', { live: /__flag/ }); station('shop', { front: 4.2, live: /__/ }); station('trail', { front: 4.4, live: /__/ }); station('gate', { live: /__/ }); station('slots', { front: 1.9 }); station('silo', { live: /__/ }); station('pond'); station('rock'); station('coop', { live: /__/ });
    stations.pen = { id: 'pen', x: 0, z: -31, ry: 0, r: 9, floor: 0, top: new V3(0, 6, -31), stand: { x: 0, z: -24, ry: Math.PI } }; stations.shop.r = 3; stations.trail.r = 3; const rk = surface(stations.rock.e, AT.rock[0], AT.rock[1]); if (rk) PEN.rock.y = rk;
    // the thing you walk up to is the counter, not the middle of the cart
    for (const id of ['shop', 'trail', 'barstand', 'slots']) { const s = stations[id]; s.tx = s.stand.x; s.tz = s.stand.z; }
    // clear camera angles for menus: none of them looks through the mirror or the nest
    stations.shop.cam = stations.shop.ry + .5; stations.trail.cam = stations.trail.ry + .95; stations.barstand.cam = stations.barstand.ry + .2; stations.slots.cam = .2;
    ring(); pen(); dressing(); skyline(); henhouse(); solid(); for (const k in stations) { const q = stations[k].stand; if (q && k !== 'mat' && k !== 'nest') { const v = new V3(q.x, 0, q.z); for (let i = 0; i < 4 && collide(v, .95); i++); q.x = v.x; q.z = v.z; } } merge(); arrowMesh(); S().bakeGround(shadeList()); return W;
  }

  /* 5-unit barn wall around the farm: plain bays, one mural, one half-open door */
  function ring() {
    const n = find('wall'); if (!n) return; const g = A().prop(n), b = new T.Box3().setFromObject(g), w = b.max.x - b.min.x, R = S().RADIUS, N = Math.max(12, Math.round(2 * Math.PI * R / (w * 1.2))), k = 2 * R * Math.tan(Math.PI / N) / w * 1.004;
    const special = {}; const at = (deg, key) => { special[((Math.round(deg / 360 * N) % N) + N) % N] = key; }; if (find('mural')) at(-24, 'mural'); if (find('door')) at(33, 'door'); if (find('mural')) at(180, 'mural');
    for (let i = 0; i < N; i++) { const a = i / N * 360, [x, z] = az(a, R); put(special[i] || (i % 2 ? 'wall' : 'wall2'), x, z, -a, [k, 1 + ((i * 7) % 5 - 2) * .006, 1], { sector: 1 + Math.floor(((a + 30) % 360) / 60) }); }
  }
  /* pen fence: three different pieces, never the same twice in a row, each a little crooked */
  function pen() {
    if (!find('fence')) return; const w = k => { const q = find(k), b = new T.Box3().setFromObject(A().prop(q)); return b.max.x - b.min.x; }, L = ['fence', 'fence2', 'fence', 'fence3']; let i = 0;
    const run = (x0, z0, x1, z1) => { const len = Math.hypot(x1 - x0, z1 - z0), ww = w('fence') * 1.3, n = Math.max(1, Math.round(len / ww)), k = len / n / ww * 1.34, a = Math.atan2(-(z1 - z0), x1 - x0) / D; for (let j = 0; j < n; j++) { const t = (j + .5) / n; put(L[i % 4], x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, a + ((i * 37) % 7 - 3) * .5, [k, 1 + ((i * 13) % 5 - 2) * .02, 1], { roll: ((i * 17) % 5 - 2) * .008 }); i++; } };
    const gx = stations.gate.e ? Math.min(5, (box(stations.gate.e).max.x - box(stations.gate.e).min.x) / 2 - .25) : 3.4; W.gateHalf = gx;
    run(PEN.x0, PEN.z1, -gx, PEN.z1); run(gx, PEN.z1, PEN.x1, PEN.z1); run(PEN.x1, PEN.z1, PEN.x1, PEN.z0); run(PEN.x1, PEN.z0, PEN.x0, PEN.z0); run(PEN.x0, PEN.z0, PEN.x0, PEN.z1);
  }
  /* six groups against the wall: one large, one medium, one small. Everything else stays empty lawn */
  function dressing() {
    const G = [ // azimuth, [key, sideways, inwards, turn, scale]
      [-52, ['tree', 0, 5, 20, 1.05], ['hay', 4.4, 6.4, 15, 1], ['churn', 6.9, 7.6, -30, 1]], [50, ['tree2', 0, 5.4, -40, 1.12], ['drum', -4.2, 6.6, 10, 1], ['tyre', -6.2, 8, 25, 1]], [-86, ['tree2', 1, 5, 100, .95], ['barrow', -4.6, 7.6, 60, 1], ['crate', -1.8, 9, -15, 1]], [98, ['tree', 0, 5, 160, 1.15], ['crate', 4.4, 6.8, 30, 1], ['bush', 7, 5, 0, 1]],
      [-150, ['tree', 0, 5.2, 70, 1], ['tyre', 4.2, 7, -40, 1.1], ['drum', 6.2, 8, 0, 1]], [146, ['tree2', 0, 5.2, 10, 1.05], ['barrow', -4.6, 7.6, -120, 1], ['bush', 4.6, 5.4, 60, 1.1]], [-32, ['bush', 0, 3.4, 40, 1.1]], [24, ['bush', 0, 3.6, -70, 1.25]], [-14, ['bush', 0, 3.2, 10, .95]], [120, ['bush', 0, 3.4, 5, 1.2]], [-118, ['bush', 0, 3.4, 95, 1.15]], [178, ['hay', -5, 5, 12, 1.05], ['churn', -8, 6, 80, 1]]];
    for (const [a, ...items] of G) for (const [k, side, inn, turn, s] of items) { const [x, z] = az(a, S().RADIUS - inn), c = Math.cos(a * D), q = Math.sin(a * D), e = put(k, x + c * side, z + q * side, turn, s, { sector: 1 + Math.floor(((a + 390) % 360) / 60) }); if (e) { const b = box(e), r = k.startsWith('tree') ? 1.2 : Math.min(b.max.x - b.min.x, b.max.z - b.min.z) * .5; colliders.push({ t: 'c', x: x + c * side, z: z + q * side, r, h: 3 }); } }
  }
  /* one indigo family, hand placed in front (azimuth -60..60), loosely filled behind. The sky right behind the silo stays free */
  function skyline() {
    const L = [['silos', -49, 84, 1.05], ['barn', -36, 92, 1.1], ['mill', -28, 80, 1], ['tower', -18, 98, 1.05], ['dish', -3, 104, 1], ['silos', 19, 98, 1.05], ['mill', 29, 86, 1.1], ['barn', 40, 84, 1], ['tower', 51, 88, 1.15], ['dish', 63, 92, 1], ['silos', 78, 86, 1.1], ['barn', 94, 96, 1.1], ['mill', 110, 84, 1], ['tower', 128, 92, 1], ['silos', 146, 88, 1], ['dish', 163, 96, 1.1], ['barn', 180, 86, 1], ['tower', -162, 90, 1.1], ['mill', -146, 84, 1.05], ['silos', -128, 94, 1.1], ['barn', -110, 86, 1], ['dish', -94, 92, 1], ['tower', -78, 88, 1.05], ['mill', -63, 98, 1.1]];
    L.forEach(([k, a, r, s], i) => { const [x, z] = az(a, r); put(k, x, z, -a + ((i * 53) % 41 - 20), s * (1 + ((i * 29) % 7 - 3) * .025), { y: S().hillY(x, z) - 1.3, sector: 1 + Math.floor(((a + 390) % 360) / 60), live: k === 'mill' || k === 'dish' ? /__/ : null, shade: false }); });
  }
  /* a hen got there first: by the nest, near the cart, in the pen, on the way to the bus. All hens together are two instanced draws. */
  let flock = null; const HENS = [[3.2, -14.6, -40, .95], [12.2, -3.8, -120, 1]];
  function henhouse() {
    const n = find('hen'); if (!n) return; const g = A().prop(n); g.updateMatrixWorld(true); const hd = A().part(g, 'head'), all = A().meshes(g, /__head/), H = hd ? A().meshes(hd, null, hd) : []; const mk = l => { const m = new T.InstancedMesh(A().merge(l), A().mat(g.userData.set), HENS.length); m.frustumCulled = false; m.receiveShadow = true; root.add(m); m.name = 'flock'; return m; };
    flock = { body: mk(all), head: hd ? mk(H) : null, piv: hd ? hd.getWorldPosition(new V3()) : null }; HENS.forEach(([x, z, t, s]) => { const o = new T.Object3D(); o.position.set(x, 0, z); o.rotation.y = t * D; o.scale.setScalar(s); root.add(o); hens.push({ obj: o, x, z, s, ry: t * D, t: x * 1.7 + 9, hop: 0, blob: S().blob({ follow: o, r: .75 * s }) }); });
  }
  const fm = new T.Matrix4(), fq = new T.Quaternion(), fe = new T.Euler(), one = new V3(1, 1, 1);
  /* everything you cannot walk through */
  function solid() {
    const c = (x, z, r, h) => colliders.push({ t: 'c', x, z, r, h: h || 9 }), b = (x, z, hx, hz, ry, h) => colliders.push({ t: 'b', x, z, hx, hz, ry: ry || 0, h: h || 9 });
    const local = (id, dx, dz) => { const [x, z, t] = AT[id], q = t * D; return [x + Math.cos(q) * dx + Math.sin(q) * dz, z - Math.sin(q) * dx + Math.cos(q) * dz]; };
    const ext = (id, hx, hz) => { const e = stations[id].e; if (!e) return [hx, hz, 0, 0]; const r = e.g.rotation.y; e.g.rotation.y = 0; e.g.updateMatrixWorld(true); const q = box(e); e.g.rotation.y = r; e.g.updateMatrixWorld(true); return [(q.max.x - q.min.x) / 2, (q.max.z - q.min.z) / 2, (q.max.x + q.min.x) / 2 - AT[id][0], (q.max.z + q.min.z) / 2 - AT[id][1]]; };
    for (const [id, hx, hz] of [['shop', 3.6, 2], ['trail', 4.4, 2.2], ['barstand', 2.6, 1.3], ['coop', 2.4, 2.2]]) { const [w, d, ox, oz] = ext(id, hx, hz), p = local(id, ox, oz); b(p[0], p[1], w * .92, d * .86, AT[id][2] * D, stations[id].e ? stations[id].top.y - .8 : 6); }
    c(AT.mast[0], AT.mast[1], 1.1, 14); c(AT.slots[0], AT.slots[1], .8); c(AT.silo[0], AT.silo[1], 5.4, 24); c(AT.rock[0], AT.rock[1], 2.5, 2); const g = W.gateHalf || 3.4; c(-g + .3, PEN.z1, .75); c(g - .3, PEN.z1, .75);
    b(AT.mat[0], AT.mat[1] - 3.9, 2, .45, 0, 6);                                                     // the cracked mirror behind the lift mat
    b((PEN.x0 - g) / 2, PEN.z1, (-g - PEN.x0) / 2, .35, 0, 2.4); b((PEN.x1 + g) / 2, PEN.z1, (PEN.x1 - g) / 2, .35, 0, 2.4); b(PEN.x1, -31, .35, 10, 0, 2.4); b(PEN.x0, -31, .35, 10, 0, 2.4); b(0, PEN.z0, 16, .35, 0, 2.4);
  }
  const loc = new V3();
  function collide(p, r) {
    let hit = false; const y = p.y || 0; for (let pass = 0; pass < 2; pass++) for (const c of colliders) { if (y > c.h) continue;
      if (c.t === 'c') { const dx = p.x - c.x, dz = p.z - c.z, q = c.r + r, d = dx * dx + dz * dz; if (d < q * q) { const l = Math.sqrt(d) || 1e-4; p.x = c.x + dx / l * q; p.z = c.z + dz / l * q; hit = true; } }
      else { const s = Math.sin(c.ry), k = Math.cos(c.ry), dx = p.x - c.x, dz = p.z - c.z, lx = dx * k - dz * s, lz = dx * s + dz * k, qx = Math.max(-c.hx, Math.min(c.hx, lx)), qz = Math.max(-c.hz, Math.min(c.hz, lz)); let nx = lx - qx, nz = lz - qz, d = Math.hypot(nx, nz); if (d < r) { let ox, oz; if (d > 1e-5) { ox = qx + nx / d * r; oz = qz + nz / d * r; } else { const ex = c.hx - Math.abs(lx), ez = c.hz - Math.abs(lz); if (ex < ez) { ox = Math.sign(lx || 1) * (c.hx + r); oz = lz; } else { ox = lx; oz = Math.sign(lz || 1) * (c.hz + r); } } p.x = c.x + ox * k + oz * s; p.z = c.z - ox * s + oz * k; hit = true; } } }
    const R = S().RADIUS - 1.4 - r, d = Math.hypot(p.x, p.z); if (d > R) { p.x *= R / d; p.z *= R / d; hit = true; } return hit;
  }
  function tallAt(x, z) { let h = 0; for (const c of colliders) { if (c.h <= h || c.h > 13) continue; const dx = x - c.x, dz = z - c.z; if (c.t === 'c' ? dx * dx + dz * dz < c.r * c.r : (() => { const s = Math.sin(c.ry), k = Math.cos(c.ry); return Math.abs(dx * k - dz * s) < c.hx && Math.abs(dx * s + dz * k) < c.hz; })()) h = c.h; } return h; }
  function floorAt(x, z) { for (const id of ['mat', 'nest']) { const s = stations[id]; if (s && s.floor && Math.hypot(x - s.x, z - s.z) < s.r * (id === 'nest' ? .8 : 1)) return s.floor; } return 0; }
  function near(x, z) { let best = null, bd = 1e9; for (const id of ['mat', 'nest', 'shop', 'trail', 'barstand', 'slots', 'gate']) { const s = stations[id]; if (!s) continue; const d = Math.hypot(x - (s.tx === undefined ? s.x : s.tx), z - (s.tz === undefined ? s.z : s.tz)); if (d < s.r && d < bd) { bd = d; best = s; } } return best; }

  /* ---- one mesh per atlas and sector */
  let statics = [];
  function merge() {
    const bins = {};
    for (const e of placed) { const skip = e.live; for (const m of A().meshes(e.g, skip, null)) { const k = e.set + '|' + e.sector; (bins[k] || (bins[k] = [])).push({ geo: m.geo, matrix: new T.Matrix4().multiplyMatrices(e.g.matrixWorld, m.matrix), tint: e.tint }); } if (skip) lift(e); }
    for (const k in bins) { const [set, sec] = k.split('|'), m = new T.Mesh(A().merge(bins[k]), A().mat(set)); m.name = 'static_' + set + '_' + sec; m.receiveShadow = true; m.castShadow = false; m.matrixAutoUpdate = false; root.add(m); statics.push(m); }
  }
  function lift(e) { // moving parts leave the merged mesh and keep their place
    const parts = []; e.g.traverse(o => { if (o !== e.g && e.live.test(o.name) && !(o.parent && e.live.test(o.parent.name))) parts.push(o); }); e.parts = {};
    if (e.key === 'silo') { portholes(e, parts.filter(p => /port/i.test(p.name))); parts.splice(0, parts.length, ...parts.filter(p => !/port/i.test(p.name))); }
    for (const p of parts) { root.attach(p); p.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = true; } }); const n = p.name.split('__')[1].toLowerCase(); (e.parts[n] = p).userData.rest = { p: p.position.clone(), q: p.quaternion.clone(), s: p.scale.clone() }; }
    const P = e.parts, any = re => Object.keys(P).filter(k => re.test(k)).map(k => P[k]);
    if (e.key === 'mill') any(/blade|sail|rotor|fan/).forEach(o => movers.push(dt => o.rotateZ(dt * .55)));
    if (e.key === 'dish') any(/./).forEach(o => { let t = o.position.x; movers.push(dt => { t += dt * .22; o.quaternion.copy(o.userData.rest.q); o.rotateY(Math.sin(t) * .6); }); });
    if (e.key === 'nest') nest.parts = { bowl: any(/bowl|top|nest/)[0], spring: any(/spring/) };
    if (e.key === 'mast') flag = any(/flag/)[0] ? { o: any(/flag/)[0], y: 0, to: 0, v: 0 } : null;
    if (e.key === 'gate') gate = any(/door/);
    if (e.key === 'shop' || e.key === 'trail' || e.key === 'coop') any(/sign|lamp|vane|cock|fan|propeller|brush/).forEach((o, i) => { let t = i * 2; movers.push(dt => { t += dt; o.quaternion.copy(o.userData.rest.q); o.rotateZ(Math.sin(t * 1.3) * .05); }); });
  }
  /* 12 portholes in one draw: brightness is a vertex colour */
  function portholes(e, list) {
    if (!list.length) return; list.sort((a, b) => +a.name.match(/(\d+)\D*$/)[1] - +b.name.match(/(\d+)\D*$/)[1]); const L = [], span = []; let n = 0; for (const p of list) { const c = p.isMesh ? 0 : 0; void c; const from = n; for (const m of A().meshes(p, null, e.g)) { L.push({ geo: m.geo, matrix: new T.Matrix4().multiplyMatrices(e.g.matrixWorld, m.matrix), tint: new T.Color(1, 1, 1) }); n += m.geo.attributes.position.count; } span.push([from, n]); p.visible = false; p.parent.remove(p); }
    const m = new T.Mesh(A().merge(L), A().matVariant(e.set, { vertexColors: true, gloss: .5 }, 'ports')); m.name = 'portholes'; root.add(m); ports = { m, span, lit: span.map(() => 0), to: span.map(() => 0) }; m.material.userData.u.uGlow.value = .42; paintPorts();
  }
  function paintPorts() { const c = ports.m.geometry.attributes.color; ports.span.forEach(([a, b], i) => { const k = ports.lit[i], r = .20 + k * .86, g = .22 + k * .74, bl = .42 + k * .42; for (let j = a; j < b; j++) c.setXYZ(j, r, g, bl); }); c.needsUpdate = true; }
  const shadeList = () => root.children.filter(o => o.name !== 'chalk' && o.name !== 'flock');   // statics, moving parts at rest

  /* ---- chalk arrows to the goal */
  let goal = null; const am = new T.Matrix4(), aq = new T.Quaternion(), up = new V3(0, 1, 0);
  function arrowMesh() {
    const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.lineCap = x.lineJoin = 'round'; let s = 5; const r = () => (s = s * 16807 % 2147483647) / 2147483647; for (const [w, a] of [[21, .92], [10, .5]]) { x.strokeStyle = `rgba(255,248,226,${a})`; x.lineWidth = w; x.beginPath(); x.moveTo(24, 88); x.lineTo(63, 38); x.lineTo(105, 85); x.stroke(); }
    x.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 420; i++) { x.fillStyle = `rgba(0,0,0,${.25 + r() * .6})`; x.beginPath(); x.ellipse(r() * 128, r() * 128, .8 + r() * 2.6, .8 + r() * 1.3, r() * 3, 0, 7); x.fill(); }
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; arrows = new T.InstancedMesh(new T.PlaneGeometry(1.15, 1.15).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }), 24); arrows.count = 0; arrows.frustumCulled = false; arrows.renderOrder = 1; arrows.name = 'chalk'; root.add(arrows);
  }
  function stepArrows(h) { if (!arrows) return; if (!goal || !h) { arrows.count = 0; return; } const dx = goal.x - h.x, dz = goal.z - h.z, d = Math.hypot(dx, dz), stop = goal.r || 3.2; let n = 0; if (d > stop + 2) { aq.setFromAxisAngle(up, Math.atan2(-dx, -dz)); for (let s = 2.2 + (clock * 1.1 % 1.9); s < d - stop && n < 24; s += 1.9) { const k = Math.min(1, (s - 2) / 1.2, (d - stop - s) / 1.2), px = h.x + dx / d * s, pz = h.z + dz / d * s; if (k <= 0) continue; const w = Math.sin(s * 2.1) * .12; am.compose(loc.set(px + dz / d * w, floorAt(px, pz) + .035, pz - dx / d * w), aq, new V3(k, 1, k)); arrows.setMatrixAt(n++, am); } } arrows.count = n; arrows.instanceMatrix.needsUpdate = true; }

  function applyNest() { const P = nest.parts, dy = -nest.k * (nest.k > 0 ? .95 : .7); const s = stations.nest; if (s) s.floor = s.rest + dy; if (!P) return; if (P.bowl) P.bowl.position.y = P.bowl.userData.rest.p.y + dy; P.spring.forEach(o => { const h = P.bowl ? Math.max(.5, P.bowl.userData.rest.p.y - o.userData.rest.p.y) : 1.2; o.scale.y = o.userData.rest.s.y * Math.max(.2, 1 + dy / h); }); }
  function update(dt, h) {
    clock += dt; for (const m of movers) m(dt); stepArrows(h);
    if (nest.free) { const w = 2 * Math.PI * 2.6; nest.v += (-w * w * nest.k - 2 * .16 * w * nest.v) * Math.min(dt, .033); nest.k += nest.v * Math.min(dt, .033); if (Math.abs(nest.k) + Math.abs(nest.v) < .002) { nest.k = nest.v = 0; nest.free = false; } applyNest(); }
    if (flag) { flag.y += (flag.to - flag.y) * (1 - Math.exp(-dt * 3)); flag.o.position.y = flag.o.userData.rest.p.y + flag.y; flag.o.quaternion.copy(flag.o.userData.rest.q); flag.o.rotateY(Math.sin(clock * 1.7) * .16 + Math.sin(clock * 4.3) * .05); }
    if (ports) { let ch = false; ports.to.forEach((t, i) => { if (Math.abs(ports.lit[i] - t) > .01) { ports.lit[i] += (t - ports.lit[i]) * (1 - Math.exp(-dt * 5)); ch = true; } }); if (ch) paintPorts(); }
    for (const q of hens) { q.t += dt; const c = q.t % 5.2, peck = c < 1.5 ? Math.max(0, Math.sin(c * 12.5)) * (c < 1.1 ? 1 : 0) : 0, o = q.obj; if (q.hop > 0) { q.hop = Math.max(0, q.hop - dt * 2.6); } const y = Math.sin(q.hop * Math.PI) * 1.1; o.position.y = y; o.scale.set(q.s * (1 - y * .06), q.s * (1 + y * .1), q.s * (1 - y * .06)); const turn = q.ry + Math.sin(q.t * .37) * .5; o.rotation.y = turn; q.yaw = (q.yaw || 0) + ((c > 2 ? Math.sign(Math.sin(q.t * 1.9)) * .45 : 0) - (q.yaw || 0)) * (1 - Math.exp(-dt * 22)); o.rotation.x = peck * .28; o.updateMatrix(); const i = hens.indexOf(q); flock.body.setMatrixAt(i, o.matrix); if (flock.head) { fm.compose(flock.piv, fq.setFromEuler(fe.set(peck * .75, q.yaw, 0, 'YXZ')), one); flock.head.setMatrixAt(i, fm.premultiply(o.matrix)); } } if (flock) { flock.body.instanceMatrix.needsUpdate = true; if (flock.head) flock.head.instanceMatrix.needsUpdate = true; }
  }
  Object.assign(W, { build, update, collide, floorAt, tallAt, near, addCollider(c) { colliders.push(c); return () => { const i = colliders.indexOf(c); if (i >= 0) colliders.splice(i, 1); }; },
    setNest(k) { nest.free = false; nest.v = (k - nest.k) * 20; nest.k = k; applyNest(); return stations.nest.floor; }, releaseNest() { nest.free = true; },
    setRecord(k, instant) { if (!flag) return; const h = Math.max(0, (stations.mast.top.y - 1.4) - flag.o.userData.rest.p.y); flag.to = h * Math.max(0, Math.min(1, k)); if (instant) flag.y = flag.to; },
    setPortholes(n) { if (!ports) return; ports.to = ports.to.map((_, i) => Array.isArray(n) ? +!!n[i] : +(i < n)); if (arguments[1]) { ports.lit = ports.to.slice(); paintPorts(); } },
    openGate(k) { if (gate) gate.forEach((o, i) => { o.quaternion.copy(o.userData.rest.q); o.rotateY((i ? 1 : -1) * k * 1.5); }); }, setGoal(g) { goal = g || null; }, startle() { hens.forEach((q, i) => { q.hop = 1 + i * .12; }); }, find, NAME });
  EGG.world = W;
})();
