/* bars.js - the twelve weights as actors.  window.EGG.bars
   LIST                     [{ key, names, kind }] in tier order. `kind` is the landing flavour for fx: straw milk seeds bounce bell cough dust ember spark chime giggle pull
   has(i)                   is there art for tier i (0-based)?  best(i): the nearest tier at or below i that has art, or -1
   create(i)                -> bar { i, obj, w, r, kind, update(dt), impact(k), lit(k), dispose() } or null
                            obj: Group, bar along X, origin = grip centre, true game size. w: half width. r: distance from grip to the ground when it lies on the grass.
   impact(k 0..1)           whips the two ends (up to .35 units) and sets loose parts swinging
   hold(hero, i)            puts tier i in the hero's hands (replaces the old one); returns the bar. hold(hero, -1) empties the hands. held() -> bar
   stand(i)                 shows tier i on the next-bar stand (slow proud wobble). stand(-1) clears it
   dropIn(i, { onHit(n, bar), done(bar) })   the bought bar falls onto the lift mat: n = 1 big hit, n = 2 small bounce. The bar stays there until hold()
   update(dt)               every frame, after hero.update */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, V3 = T.Vector3;
  const LIST = [['hay', 'straw'], ['churn', 'milk'], ['pumpkin', 'seeds'], ['tyre', 'bounce', 'tractor'], ['cowbell', 'bell', 'bell', 'cowbells'], ['rocket', 'cough', 'booster', 'rockets'], ['crater', 'dust', 'moon', 'moonbar'], ['meteor', 'ember'], ['storm', 'spark', 'stormjar', 'jar', 'lightning'], ['planet', 'chime', 'ringed', 'planets', 'ring'], ['star', 'giggle', 'starcage', 'cage', 'stars'], ['blackhole', 'pull', 'hole', 'black_hole']].map(([k, kind, ...alt]) => ({ key: k, kind, names: [k, ...alt].flatMap(n => ['bar_' + n, n]) }));
  /* only props called bar_*: a bar that is not there yet must not turn into a loose tyre or churn */
  const find = i => LIST[i] ? EGG.assets.first(LIST[i].names.filter(n => /^bar_/.test(n))) : null, has = i => !!find(i), best = i => { for (; i >= 0; i--) if (has(i)) return i; return -1; };
  const live = new Set(); let inHand = null, onStand = null, falling = null, clock = 0;

  function create(i) {
    const n = find(i); if (!n) return null; const obj = new T.Group(), g = EGG.assets.prop(n), set = g.userData.set; obj.name = n; obj.add(g); g.updateMatrixWorld(true); const bb = new T.Box3().setFromObject(g), w = Math.max(-bb.min.x, bb.max.x), U = [];
    // each bar gets its own material so its two ends can bend on their own
    const m = toyMaterial(Object.assign({ map: EGG.assets.store[set].map }, EGG.assets.SETS[set].mat, { bend: true })), inv = new T.Matrix4();
    g.traverse(o => { if (!o.isMesh || /__/.test(o.name) || (o.parent && /__/.test(o.parent.name))) return; let mm = m; if (U.length) { mm = toyMaterial(Object.assign({ map: EGG.assets.store[set].map }, EGG.assets.SETS[set].mat, { bend: true })); } o.material = mm; const u = mm.userData.u; u.uHalf.value = w; u.uBarM.value.copy(o.matrixWorld); inv.copy(o.matrixWorld).invert(); u.uBarDown.value.set(0, -1, 0).transformDirection(inv).multiplyScalar(1 / new V3().setFromMatrixScale(o.matrixWorld).y); U.push(u); });
    const loose = []; g.traverse(o => { if (/__/.test(o.name) && !(o.parent && /__/.test(o.parent.name))) loose.push({ o, q: o.quaternion.clone(), p: o.position.clone(), kind: /ring|spin|halo|disc|swirl/i.test(o.name) ? 'spin' : /star|rattle|chick/i.test(o.name) ? 'rattle' : /bolt|spark|light/i.test(o.name) ? 'flicker' : 'swing', a: 0, v: 0, t: o.position.x * 3 }); });
    const b = { i, obj, w, r: Math.max(.3, -bb.min.y), kind: LIST[i].kind, x: 0, v: 0, py: null, pv: 0 }; const wp = new V3();
    b.impact = k => { b.v += 9 * k; loose.forEach(l => { l.v += (4 + 5 * Math.random()) * k; }); };
    b.lit = k => { g.traverse(o => { if (o.isMesh && o.material.userData.u) o.material.userData.u.uFlash.value = k; }); };
    b.update = dt => {
      if (!obj.parent || dt <= 0) return; obj.getWorldPosition(wp); let acc = 0; if (b.py !== null) { const vy = (wp.y - b.py) / dt; acc = Math.max(-260, Math.min(260, (vy - b.pv) / dt)); b.pv = vy; } b.py = wp.y; const W = 2 * Math.PI * 6, n2 = Math.max(1, Math.ceil(dt / .008)), h = dt / n2; // 6 Hz, lightly damped: the ends arrive late
      for (let s = 0; s < n2; s++) { b.v += (-W * W * b.x - 2 * .3 * W * b.v + acc * 1.6) * h; b.x += b.v * h; } b.x = Math.max(-.35, Math.min(.35, b.x)); U.forEach(u => { u.uBend.value = b.x  * (w / 3); });
      if (b.held) { const f = EGG.world && EGG.world.stations.mat ? EGG.world.floorAt(b.held.position.x, b.held.position.z) : 0, k = b.held.scale.y * obj.scale.y, base = wp.y - obj.position.y; b.lift = Math.max(0, f + b.r - .18 - base); obj.position.y = b.lift; void k; } // big weights rest ON the ground, not in it
      for (const l of loose) { l.t += dt; if (l.kind === 'spin') { l.o.rotateY(dt * (1.1 + Math.abs(b.v) * .2)); continue; } l.v += (-90 * l.a - 2.6 * l.v + acc * .05) * dt; l.a = Math.max(-.7, Math.min(.7, l.a + l.v * dt)); if (l.kind === 'swing') { l.o.quaternion.copy(l.q); l.o.rotateX(l.a + Math.sin(l.t * 2) * .03); } else if (l.kind === 'rattle') { l.o.position.copy(l.p); l.o.position.y += Math.abs(Math.sin(l.t * 2.2)) * .05 + Math.abs(l.a) * .25; l.o.quaternion.copy(l.q); l.o.rotateZ(Math.sin(l.t * 1.6) * .16 + l.a); } else { l.o.visible = Math.sin(l.t * 3.1) + Math.sin(l.t * 7.7) > -.9; } }
    };
    b.dispose = () => { obj.parent && obj.parent.remove(obj); live.delete(b); b.blobs && b.blobs.forEach(s => s.remove()); }; live.add(b); return b;
  }
  const shadows = b => { if (b.blobs) return; b.blobs = [-1, 1].map(s => { const p = new T.Object3D(); p.position.x = s * b.w * .72; b.obj.add(p); return EGG.stage.blob({ follow: p, r: b.r * .8, y: 0 }); }); };

  function hold(hero, i) { if (inHand && inHand.i === i) return inHand; if (inHand) { inHand.dispose(); inHand = null; } if (i < 0) return null; if (falling && falling.b.i === i) { inHand = falling.b; falling = null; } else inHand = create(i); if (!inHand) return null; hero.attach(inHand.obj, 'bar'); inHand.held = hero.group; inHand.py = null; inHand.pv = 0; inHand.x = inHand.v = 0; shadows(inHand); return inHand; }
  function stand(i) { if (onStand) { if (onStand.i === i) return onStand; onStand.dispose(); onStand = null; } if (i < 0 || !has(i)) return null; const s = EGG.world.stations.barstand; onStand = create(i); const b = onStand; EGG.stage.hub.add(b.obj); const top = s.e ? s.top.y - .8 : 0; b.obj.position.set(s.x, (EGG.world.standTop || top) + b.r * .86, s.z); b.obj.rotation.y = s.ry; b.home = b.obj.position.clone(); b.obj.traverse(o => { o.castShadow = false; }); return b; }
  function dropIn(i, o) { o = o || {}; const b = create(i); if (!b) { o.done && o.done(null); return null; } const s = EGG.world.stations.mat; EGG.stage.hub.add(b.obj); b.floor = s.floor + b.r; b.obj.position.set(s.x, b.floor + 26, s.z); b.obj.rotation.set(0, .12, .10); shadows(b); falling = { b, vy: -6, hits: 0, o }; return b; }
  function update(dt) {
    clock += dt; for (const b of live) b.update(dt); if (onStand) { onStand.obj.rotation.z = Math.sin(clock * 1.1) * .018; onStand.obj.position.y = onStand.home.y + Math.max(0, Math.sin(clock * 1.1)) * .04; }
    if (falling && falling.hits < 9) { const f = falling, p = f.b.obj; f.vy -= 62 * dt; p.position.y += f.vy * dt; if (p.position.y <= f.b.floor) { p.position.y = f.b.floor; f.hits++; f.b.impact(f.hits === 1 ? 1 : .4); f.o.onHit && f.o.onHit(f.hits, f.b); if (f.hits >= 2) { p.rotation.z = 0; f.hits = 9; f.o.done && f.o.done(f.b); } else { f.vy = f.b.kind === 'bounce' ? 17 : 10; } } else if (f.hits === 1) p.rotation.z *= Math.exp(-dt * 9); }
  }
  EGG.bars = { LIST, has, best, create, hold, held: () => inHand, stand, dropIn, update };
})();
