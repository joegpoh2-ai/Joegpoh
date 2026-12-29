/* bars.js - the twelve weights as actors.  window.EGG.bars
   LIST                     [{ key, kind }] in tier order: timber boulder iron tyre gold crystal magma thunder moon planet star hole.
                            `kind` is the landing flavour for fx: chips rocks clang bounce coins shards lava sparks dust chime glitter pull
   has(i)                   is there art for tier i (0-based)?  best(i): the nearest tier at or below i that has art, or -1
   create(i)                -> bar { i, obj, w, r, kind, update(dt), impact(k), lit(k), dispose() } or null
                            obj: Group, bar along X, origin = grip centre, true game size. w: half width. r: distance from grip to the ground when it lies on the grass.
   impact(k 0..1)           whips the two ends (up to .35 units) and sets loose parts swinging
   hold(hero, i)            puts tier i in the hero's hands (replaces the old one); returns the bar. hold(hero, -1) empties the hands. held() -> bar
   next(i)                  shows tier i over the dashed ring: floats and sways slowly from side to side. next(-1) clears it. world.setLive({ nextBar }) calls it.  onRing() -> bar
   pop()                    the weight on the ring jumps and flashes (call when it is bought, before the close-up)
   dropIn(i, { hero, x, z, onHit(n, bar), done(bar) })   the bought weight falls from the sky to the hero's feet (or to x, z): n = 1 big hit, n = 2 small bounce. It stays there until hold()
   update(dt)               every frame, after hero.update */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, V3 = T.Vector3;
  const LIST = [['timber', 'chips'], ['boulder', 'rocks'], ['iron', 'clang'], ['tyre', 'bounce'], ['gold', 'coins'], ['crystal', 'shards'], ['magma', 'lava'], ['thunder', 'sparks'], ['moon', 'dust'], ['planet', 'chime'], ['star', 'glitter'], ['hole', 'pull']].map(([key, kind]) => ({ key, kind }));
  const GROW = .03;                                         // each weight is also this much larger than it was modelled: the last one looms
  const find = i => LIST[i] ? EGG.assets.first('bar_' + LIST[i].key) : null, has = i => !!find(i), best = i => { for (; i >= 0; i--) if (has(i)) return i; return -1; };
  const live = new Set(); let inHand = null, ring = null, falling = null, clock = 0;

  function create(i) {
    const n = find(i); if (!n) return null; const obj = new T.Group(), g = EGG.assets.prop(n), set = g.userData.set; obj.name = n; g.scale.multiplyScalar(1 + i * GROW); obj.add(g); g.updateMatrixWorld(true); const bb = new T.Box3().setFromObject(g), w = Math.max(-bb.min.x, bb.max.x), U = [];
    // each bar gets its own material so its two ends can bend on their own
    const m = toyMaterial(Object.assign({ map: EGG.assets.store[set].map }, EGG.assets.SETS[set].mat, { bend: true })), inv = new T.Matrix4();
    const GLOW = /__glow|__bolt|__disc|bar_star__spin/, glowing = o => GLOW.test(o.name) || (o.parent && GLOW.test(o.parent.name)); g.traverse(o => { if (!o.isMesh || (!glowing(o) && (/__/.test(o.name) || (o.parent && /__/.test(o.parent.name))))) return; let mm = m; if (U.length || glowing(o)) { mm = toyMaterial(Object.assign({ map: EGG.assets.store[set].map }, EGG.assets.SETS[set].mat, { bend: true }, glowing(o) ? { gloss: 0, rimAmt: 0 } : null)); if (glowing(o)) mm.userData.u.uGlow.value = .7; } o.material = mm; const u = mm.userData.u; u.uHalf.value = w; u.uBarM.value.copy(o.matrixWorld); inv.copy(o.matrixWorld).invert(); u.uBarDown.value.set(0, -1, 0).transformDirection(inv).multiplyScalar(1 / new V3().setFromMatrixScale(o.matrixWorld).y); U.push(u); });
    const loose = []; g.traverse(o => { if (/__/.test(o.name) && !/__glow/.test(o.name) && !(o.parent && /__/.test(o.parent.name))) loose.push({ o, q: o.quaternion.clone(), p: o.position.clone(), kind: /ring|spin|halo|disc|swirl|orbit|moon/i.test(o.name) ? 'spin' : /star|rattle|chick/i.test(o.name) ? 'rattle' : /bolt|spark|light/i.test(o.name) ? 'flicker' : 'swing', a: 0, v: 0, t: o.position.x * 3 }); });
    const b = { i, obj, w, r: Math.max(.3, -bb.min.y), kind: LIST[i].kind, x: 0, v: 0, py: null, pv: 0 }; const wp = new V3();
    b.impact = k => { b.v += 9 * k; loose.forEach(l => { l.v += (4 + 5 * Math.random()) * k; }); };
    b.lit = k => { g.traverse(o => { if (o.isMesh && o.material.userData.u) o.material.userData.u.uFlash.value = k; }); };
    b.update = dt => {
      if (!obj.parent || dt <= 0) return; obj.getWorldPosition(wp); let acc = 0; if (b.py !== null) { const vy = (wp.y - b.py) / dt; acc = Math.max(-260, Math.min(260, (vy - b.pv) / dt)); b.pv = vy; } b.py = wp.y; const W = 2 * Math.PI * 6, n2 = Math.max(1, Math.ceil(dt / .008)), h = dt / n2; // 6 Hz, lightly damped: the ends arrive late
      for (let s = 0; s < n2; s++) { b.v += (-W * W * b.x - 2 * .3 * W * b.v + acc * 1.6) * h; b.x += b.v * h; } b.x = Math.max(-.35, Math.min(.35, b.x)); U.forEach(u => { u.uBend.value = b.x  * (w / 3); });
      if (b.held) { const f = EGG.world && EGG.world.floorAt ? EGG.world.floorAt(b.held.position.x, b.held.position.z) : 0, k = b.held.scale.y * obj.scale.y, base = wp.y - obj.position.y; b.lift = Math.max(0, f + b.r - .18 - base); obj.position.y = b.lift; void k; } // big weights rest ON the ground, not in it
      for (const l of loose) { l.t += dt; if (l.kind === 'spin') { l.o.rotateY(dt * (1.1 + Math.abs(b.v) * .2)); continue; } l.v += (-90 * l.a - 2.6 * l.v + acc * .05) * dt; l.a = Math.max(-.7, Math.min(.7, l.a + l.v * dt)); if (l.kind === 'swing') { l.o.quaternion.copy(l.q); l.o.rotateX(l.a + Math.sin(l.t * 2) * .03); } else if (l.kind === 'rattle') { l.o.position.copy(l.p); l.o.position.y += Math.abs(Math.sin(l.t * 2.2)) * .05 + Math.abs(l.a) * .25; l.o.quaternion.copy(l.q); l.o.rotateZ(Math.sin(l.t * 1.6) * .16 + l.a); } else { l.o.visible = Math.sin(l.t * 3.1) + Math.sin(l.t * 7.7) > -.9; } }
    };
    b.dispose = () => { obj.parent && obj.parent.remove(obj); live.delete(b); b.blobs && b.blobs.forEach(s => s.remove()); }; live.add(b); return b;
  }
  const shadows = b => { if (b.blobs) return; b.blobs = [-1, 1].map(s => { const p = new T.Object3D(); p.position.x = s * b.w * .72; b.obj.add(p); return EGG.stage.blob({ follow: p, r: b.r * .8, y: 0 }); }); };

  function hold(hero, i) { if (inHand && inHand.i === i) return inHand; if (inHand) { inHand.dispose(); inHand = null; } if (i < 0) return null; if (falling && falling.b.i === i) { inHand = falling.b; falling = null; } else inHand = create(i); if (!inHand) return null; hero.attach(inHand.obj, 'bar'); inHand.held = hero.group; inHand.py = null; inHand.pv = 0; inHand.x = inHand.v = 0; shadows(inHand); return inHand; }
  /* over the ring: true size, but never lost in it and never wider than it */
  function next(i) {
    if (ring && ring.i === i) return ring; if (ring) { ring.dispose(); ring = null; } if (i === null || i === undefined || i < 0 || !has(i)) return null; const s = EGG.world.stations.ring; if (!s) return null; const b = ring = create(i); EGG.stage.hub.add(b.obj); b.k = Math.max(.9, Math.min(1.7, 4.8 / b.w)); b.obj.scale.setScalar(b.k); b.home = Math.max(2.6, b.r * b.k + 1.1); b.obj.position.set(s.x, b.home, s.z); b.obj.rotation.y = .5; b.popT = 0; b.py = null;
    b.blobs = [EGG.stage.blob({ x: s.x, z: s.z, r: b.w * b.k * .5, d: b.w * b.k * .42, k: .55 })]; b.obj.traverse(o => { if (o.isMesh) o.castShadow = false; }); if (EGG.world.labels.bar) EGG.world.labels.bar.pos.y = b.home + b.r * b.k + .9; return b;
  }
  let showYaw = null; const show = y => { showYaw = y; if (y === null && ring) ring.turn = 0; };                                // show(yaw): turns its broad side to a camera at that yaw, show(null): swings freely again
  const pop = () => { if (ring) ring.popT = 1; };
  function dropIn(i, o) { o = o || {}; const b = create(i); if (!b) { o.done && o.done(null); return null; } let x = o.x || 0, z = o.z || 0, ry = 0; if (o.hero) { const g = o.hero.group || o.hero; ry = g.rotation.y; x = g.position.x + Math.sin(ry) * 1.6; z = g.position.z + Math.cos(ry) * 1.6; } EGG.stage.hub.add(b.obj); b.floor = EGG.world.floorAt(x, z) + b.r; b.obj.position.set(x, b.floor + 26, z); b.obj.rotation.set(0, ry + .12, .10); shadows(b); falling = { b, vy: -6, hits: 0, o }; return b; }
  function update(dt) {
    clock += dt; for (const b of live) b.update(dt); if (ring) { ring.popT = Math.max(0, ring.popT - dt * 1.6); const p = Math.sin(ring.popT * Math.PI); ring.turn = (ring.turn || 0) + dt * p * 9; { const free = .30 + Math.sin(clock * .55) * .75 + ring.turn; if (showYaw === null) ring.obj.rotation.y = free; else { const w = Math.round((ring.obj.rotation.y - showYaw) / Math.PI) * Math.PI + showYaw + .30 + Math.sin(clock * 2.1) * .12; ring.obj.rotation.y += (w - ring.obj.rotation.y) * (1 - Math.exp(-dt * 9)); } } ring.obj.position.y = ring.home + Math.sin(clock * 1.7) * .22 + p * 1.6; ring.obj.scale.setScalar(ring.k * (1 + p * .12)); ring.lit(p * p * .55); }
    if (falling && falling.hits < 9) { const f = falling, p = f.b.obj; f.vy -= 62 * dt; p.position.y += f.vy * dt; if (p.position.y <= f.b.floor) { p.position.y = f.b.floor; f.hits++; f.b.impact(f.hits === 1 ? 1 : .4); f.o.onHit && f.o.onHit(f.hits, f.b); if (f.hits >= 2) { p.rotation.z = 0; f.hits = 9; f.o.done && f.o.done(f.b); } else { f.vy = f.b.kind === 'bounce' ? 17 : 10; } } else if (f.hits === 1) p.rotation.z *= Math.exp(-dt * 9); }
  }
  EGG.bars = { show, LIST, has, best, create, hold, held: () => inHand, next, pop, onRing: () => ring, dropIn, update };
})();
