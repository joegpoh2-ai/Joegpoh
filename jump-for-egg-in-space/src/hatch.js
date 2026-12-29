/* hatch.js - STAND-IN for the hatch, until the real show (silhouettes, light through the cracks, all eggs one after the other) replaces this whole file. Keep the contract.
   window.EGG.hatch

   start(o)      called by main.js when the eggs hit the ground. o = {
                   list      what game.hatch() returned, left to right: [{ uid, pet, finish, size, name, r, rarity, inc, isNew, order, stop, show, hurry, … }]
                   eggs      [Object3D] the same eggs that flew, standing on the grass. The hatch owns them now and removes them
                   spots     [Vector3], yaw   where they stand and the camera yaw they are filmed from
                   hero      the hero object
                   born(i, Vector3)   call it when pet i has been shown and should walk home from that place (main.js puts it in the pen)
                   done()    call it once, when everything has been shown }
   update(dt), hurry() (a tap), stop() (end at once, no callbacks), on */
(function () {
  const EGG = window.EGG = window.EGG || {}, H = { on: false }; let S = null; const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), cue = (...a) => EGG.sound && EGG.sound.cue(...a);
  H.start = o => {
    S = { o, t: 0, sp: 1, it: o.list.map((q, i) => ({ q, i, egg: o.eggs[i], p: o.spots[i], n: 0, cr: [], at: i * .35 })) }; H.on = true; EGG.ui.render({ mode: 'show' }); EGG.stage.shake(.75); EGG.stage.kick(3); cue('crash');
    const m = o.spots[(o.spots.length - 1) >> 1], big = Math.max(...o.list.map(q => EGG.pets.heightOf(q.pet, q.finish, q.size))); S.big = big; EGG.stage.view.target.copy(m); EGG.stage.director(null, 380); EGG.stage.shot({ base: 'hatch', yaw: o.yaw, dist: 12.5 + o.spots.length * 1.5 + (innerWidth < innerHeight ? 5 : 0), lookY: 3.1 }, 0); EGG.stage.dim(.72, 400, { x: m.x, z: m.z, r: 9 });
    for (const p of o.spots) { EGG.fx.impact('dust', p.x, 0, p.z, 1.3); EGG.fx.crack(p.x, p.z, 2.6, 5); }
  };
  H.hurry = () => { if (S) S.sp = 2.6; };
  const crack = (e, i) => { const m = EGG.assets.egg(0, 'egg_crack_' + i); if (!m) return; m.scale.setScalar(1); m.position.set(0, 0, 0); e.add(m); m.traverse(q => { if (q.isMesh && q.material.userData.u) { q.material = q.material.clone(); q.material.userData.u && (q.material.userData.u.uGlow.value = 1); } }); };
  H.update = dt => {
    if (!H.on) return; dt *= S.sp; S.t += dt; let busy = false;
    for (const a of S.it) {
      const t = S.t - a.at, e = a.egg, p = a.p; if (t < 0) { busy = true; continue; } if (a.n < 4) { const w = t < .5 ? 0 : t < 1.1 ? .5 : 1; e.rotation.z = Math.sin(t * (16 + a.n * 7)) * .07 * w * (1 + a.n * .5); const land = clamp(t / .35, 0, 1), sq = Math.sin(land * Math.PI) * .22; e.scale.set(a.s = (a.s0 = a.s0 || e.scale.x) * (1 + sq * .6), a.s0 * (1 - sq), a.s); if (t > [.95, 1.5, 1.95, 2.4][a.n]) { a.n++; EGG.stage.shake(.22 + a.n * .06); cue('crack', a.n); if (a.n < 4) { crack(e, a.n); EGG.fx.burst(p.x, 1.6 * a.s0, p.z, { c: 'shell', n: 5, speed: 5, up: 6, size: .5, floor: true }); } else born(a); } busy = true; continue; }
      const u = t - a.b0; if (u < 2.1) { busy = true; if (a.m) { a.kv = (a.kv || 0) + (230 * (1 - (a.k || 0)) - 14 * (a.kv || 0)) * Math.min(dt, .03); a.k = (a.k || 0) + a.kv * Math.min(dt, .03); a.m.mesh.scale.setScalar(a.base * Math.max(.02, a.k)); a.m.mesh.position.y = Math.max(0, Math.sin(Math.min(1, u / .5) * Math.PI) * 1.6); a.m.mesh.rotation.y = S.o.yaw + Math.sin(u * 2) * .25; a.m.pet.mixer.update(dt); } }
      else if (!a.out) { a.out = 1; if (a.L) a.L.remove(); if (a.m) { a.m.mesh.parent.remove(a.m.mesh); a.m.pet.dispose(); } S.o.born(a.i, p.clone()); }
    }
    if (!busy) { const d = S.o.done; tidy(); d(); }
  };
  function born(a) {
    const q = a.q, p = a.p, x = p.x, z = p.z; a.b0 = S.t - a.at; a.egg.parent && a.egg.parent.remove(a.egg); EGG.fx.burst(x, 1.5, z, { c: 'shell', n: 16, speed: 9, up: 11, size: .8, floor: true, life: 1 }); EGG.fx.confetti(x, 2, z, 12 + q.r * 8); EGG.fx.ring(x, 2.4, z, { face: true, r1: 7, c: 'shock', col: '#fff6c0', life: .4 }); EGG.fx.emit({ c: 'rays', x, y: 2.6, z, s0: 3, s1: 13, life: 1.6, col: ['#ffffff', '#6cc4ff', '#d99aff', '#ffd650', '#ff7a9c', '#4af4da'][q.r], add: .7, spin: .6, a: .8 });
    cue('burst', q.r); EGG.stage.punch(.12); EGG.stage.shake(.4); const m = a.m = EGG.pets.build(q.pet, q.finish, q.size); if (m) { m.mesh.position.copy(p); EGG.stage.hub.add(m.mesh); a.base = m.mesh.scale.x; const c = EGG.petKit.clip('happy') || EGG.petKit.clip('idle'); m.pet.mixer.clipAction(c).play(); m.pet.setFace('joy', 'open'); cue('pet', m.h, q.pet.id); }
    const D = EGG.data, h = m ? m.h : 2.6; a.L = EGG.stage.label({ pos: { x, y: h * 1.05 + 1.5 + (S.it.length > 1 && a.i % 2 ? 2.1 : 0), z }, size: S.it.length > 1 ? .46 : .62, minPx: 12, maxPx: 44, bias: 4 }, [{ t: q.name, c: '#ffffff', c2: '#e6ecff' }, { t: '+$' + EGG.core.fmtRate(q.inc) + '/s', c: '#A8FF5C', c2: '#22C40A', s: .9 }]); if (a.i === S.it.length - 1 || q.r > 1) EGG.ui.slam({ text: q.rarity.toUpperCase(), sub: q.isNew ? 'NEW!' : D.SIZES[q.size].name || '', style: 'rar/' + q.r, ms: 1500 }); S.o.hero.play('cheer', { loop: false, dur: 1000 }); if (m) S.o.hero.lookAt(m.mesh);
  }
  function tidy() { S = null; H.on = false; EGG.stage.dim(1, 400); } H.stop = () => { if (!S) return; S.it.forEach(a => { a.egg.parent && a.egg.parent.remove(a.egg); a.L && a.L.remove(); a.m && a.m.mesh.parent && a.m.mesh.parent.remove(a.m.mesh); }); tidy(); EGG.stage.director(null); }; EGG.hatch = H;
})();
