/* pets.js - the pets in the pen and the one that follows you.  window.EGG.pets

   init({ onPay(uid, n, Vector3) })     once, after the world is built and assets.loadPets() is done
   sync(view)                           view = EGG.core's view(). Adds, removes and re-ranks pets. Cheap when nothing changed
   update(dt, hero)                     every frame, before stage.update. hero = EGG.hero object
   build(row, finish, size, { height }) a pet as it looks everywhere in the game -> { pet, mesh, h } (h = height in units, feet on y = 0, faces +Z). Also for the hatch and the menu pictures
   arrive(uid, Vector3)                 call BEFORE sync: this new pet starts at that place and trots to the pen
   heightOf(row, finish, size)          its true height: size table x natural size of the body x up to 12 % either way (always the same for the same pet)
   bodyOf(name)                         the body, or the nearest one that is already loaded
   list, companion                      live actors { uid, id, name, h, mesh, pet, x, z, … }
   Small pets are quick and light, big ones slow and heavy; giants stand at the back or behind the fence and shake the ground */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, V3 = T.Vector3, P = {}, R = Math.random, TAU = Math.PI * 2, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), D = () => EGG.data;
  const NEAR = { duck: 'owl', chub: 'golem', serpent: 'drake', cat: 'pup', puff: 'jelly', raptor: 'drake', stag: 'pup', longtail: 'hopper', fish: 'jelly', bot: 'golem', stalker: 'drake', star: 'jelly' };   // until those bodies are modelled
  const SIZE_K = { golem: 1.16, drake: 1.1, chub: 1.1, stag: 1.12, raptor: 1.06, serpent: 1.05, longtail: .84, hopper: .9, duck: .88, jelly: .94, puff: .9, star: .88, owl: .92 }, STRIDE = { trot: 1.15, hop: 1.3, walk: 1.05, waddle: .7, hover: 1.6, stomp: 1.0 };
  const RC = ['#C9D8F0', '#5CB8FF', '#D07BFF', '#FFC928', '#FF5C86', '#2BF0CF'], RC2 = ['#8FA6CC', '#2A7DF0', '#8B34F0', '#FF8A00', '#D6124E', '#12A8D8'];
  const list = P.list = []; let onPay = () => {}, started = false, clock = 0, sig = '', rate = 0, comp = null, labT = 0; const from = {}, v = new V3(), v2 = new V3();

  const kit = () => EGG.petKit; P.bodyOf = b => { const B = kit() && kit().BODIES || {}, ok = n => B[n] && !(B[n].missing); return ok(b) ? b : ok(NEAR[b]) ? NEAR[b] : Object.keys(B)[0]; };
  P.heightOf = (row, fin, size) => { const S = (D().SIZES || [])[size || 0] || {}, base = S.h || S.height || 2.6 * (S.scale || 1), q = Math.sin((row.id * 31 + (size || 0) * 7 + (fin || 0) * 13 + 5) * 12.9898) * 43758.5453, r = (q - Math.floor(q)) * 2 - 1; return base * (SIZE_K[row.body] || 1) * (1 + r * .12); };
  P.build = (row, fin, size, o) => {
    const k = kit(); if (!k || !EGG.assets.petsReady) return null; const F = (D().FINISHES || [])[fin || 0], parts = (row.parts || []).filter(q => k.PARTS[q]); let pet; try { pet = k.make({ body: P.bodyOf(row.body), colors: row.colors, parts, partColors: row.partColors, eye: row.eye, mouth: row.mouth, iris: row.iris }); } catch (e) { return null; }
    if (F && fin) { let ok = false; try { if (EGG.finishes && EGG.finishes.apply) { EGG.finishes.apply(pet, F.key); ok = true; } else if (EGG.petLook && EGG.petLook.LOOKS.includes(F.key)) { EGG.petLook.apply(pet, F.key); ok = true; } } catch (e) { /* plain colours then */ } if (!ok && F.colors) pet.setColors(F.colors); }
    const g = pet.mesh.geometry; if (!g.boundingBox) g.computeBoundingBox(); const h = o && o.height || P.heightOf(row, fin, size); pet.mesh.scale.setScalar(h / Math.max(.2, g.boundingBox.max.y)); pet.unit = g.boundingBox.max.y; pet.mesh.castShadow = false; pet.mesh.receiveShadow = false; return { pet, mesh: pet.mesh, h };
  };

  /* The same vertices with a coarser index, for pets that are only a few dozen pixels tall: vertices of one small cell and one part of the picture become one. About a third of the triangles */
  function coarse(g, n) {
    const p = g.attributes.position, m = g.attributes.uv, I = g.index.array, cell = g.boundingBox.max.y / n, first = new Map(), to = new Uint32Array(p.count), out = []; for (let i = 0; i < p.count; i++) { const k = Math.floor(p.getX(i) / cell) + '/' + Math.floor(p.getY(i) / cell) + '/' + Math.floor(p.getZ(i) / cell) + (m ? '/' + Math.floor(m.getX(i) * 5) + '/' + Math.floor(m.getY(i) * 5) : ''); if (!first.has(k)) first.set(k, i); to[i] = first.get(k); }
    for (let i = 0; i < I.length; i += 3) { const a = to[I[i]], b = to[I[i + 1]], c = to[I[i + 2]]; if (a !== b && b !== c && a !== c) out.push(a, b, c); } const q = new T.BufferGeometry(); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setIndex(out); q.boundingBox = g.boundingBox; if (!g.boundingSphere) g.computeBoundingSphere(); q.boundingSphere = g.boundingSphere; return q;
  }

  /* ---------- actors ---------- */
  const clipOf = (a, n) => { const c = kit().clip(n) || kit().clip('idle'); return a.acts[n] || (a.acts[n] = a.pet.mixer.clipAction(c)); };
  function play(a, n, fade) { if (a.clip === n) return; const old = a.acts[a.clip], q = clipOf(a, n); q.reset(); q.setLoop(T.LoopRepeat, Infinity); q.play(); if (old) q.crossFadeFrom(old, fade || .18, false); a.clip = n; }
  function spawn(o, where) {
    const b = P.build(o.pet, o.finish, o.size); if (!b) return null; const a = { uid: o.uid, id: o.id, fin: o.finish, r: o.r, name: o.name, inc: o.inc, oneIn: o.oneIn, size: o.size, h: b.h, pet: b.pet, mesh: b.mesh, acts: {}, clip: '', x: 0, z: 0, y: 0, vy: 0, ry: R() * TAU, t: R() * 2, mode: 'idle', tx: 0, tz: 0, path: [], pay: 2 + R() * 6, k: 0, kv: 0, sq: 0, sv: 0, face: 0, rad: Math.max(.5, b.h * .42), out: b.h > 14 };
    a.hi = a.mesh.geometry; a.lo = coarse(a.hi, 11); a.walk = kit().BODIES[a.pet.body].walk || 'walk'; a.speed = clamp(3.3 * Math.pow(2.6 / a.h, .38), 1.5, 6.4); a.len = (STRIDE[a.walk] || 1) * a.h * .62; EGG.stage.hub.add(a.mesh); a.mesh.userData.actor = a;
    a.shadow = EGG.stage.blob({ follow: a.mesh, r: a.h * .34, k: .9 }); a.L = EGG.stage.label({ size: clamp(.30 + a.h * .055, .34, 1.1), minPx: 9, maxPx: 24, far: 74, bias: 2, valign: 'bottom' }, ''); if (a.L) a.L.alpha = 0; place(a, where); say(a); play(a, 'idle'); a.pet.mixer.update(R() * 2); a.mesh.scale.multiplyScalar(1); a.base = a.mesh.scale.x; return a;
  }
  function say(a) {
    if (!a.L) return; const c = a.r, F = (D().FINISHES || [])[a.fin] || {}, big = a.size && D().SIZES[a.size].name, rar = ((D().RARITY || [])[c] || {}).name || '';
    if (a.follow) a.L.set([{ t: EGG.core.fmtOneIn(a.oneIn).toUpperCase() || rar.toUpperCase(), c: RC[c], c2: RC2[c], s: .82 }, { t: a.name, c: '#ffffff', c2: '#e6ecff', s: .8 }]);
    else a.L.set([{ t: big && a.h > 6 ? big + ' ' + rar : rar, c: RC[c], c2: RC2[c], s: .72 }, { t: a.name, c: F.key && F.key !== 'plain' ? F.color : '#ffffff', c2: '#ffffff', s: .86 }, { t: '$' + EGG.core.fmtRate(a.inc) + '/s', c: '#8CFF4A', c2: '#22C40A', s: .92 }]);
  }
  const PEN = () => EGG.world.PEN, BACK = [[13, -41], [24, -41.5], [-8, -41.5], [35, -36]];
  /* where a pet belongs: small ones in front, big ones at the back, titans behind the fence, nobody in the gate */
  function home(a) { const q = PEN(), m = Math.min(5, 1.1 + a.rad); if (a.out) { const s = BACK[a.slot % BACK.length]; return [s[0] + (R() - .5) * 5, s[1] + (R() - .5) * 1.5]; } const d = q.z1 - q.z0 - 2 * m, k = clamp((a.h - 1.2) / 6, 0, 1); let x, z; for (let i = 0; i < 8; i++) { x = q.x0 + m + R() * (q.x1 - q.x0 - 2 * m); z = q.z1 - m - d * clamp(k * .55 + R() * (a.h > 5 ? .45 : .75), 0, 1); if (!(Math.abs(x) < 3.4 && z > q.z1 - 5)) break; } return [x, z]; }
  const next = a => { const q = a.path.shift(); a.tx = q[0]; a.tz = q[1]; a.mode = 'come'; a.t = 14; }, toPen = a => { a.keen = 2.3; a.path = a.out || inPen(a) ? [home(a)] : [[clamp(a.x * .2, -1.5, 1.5), PEN().z1 + 3.5], [0, PEN().z1 - 4], home(a)]; next(a); };
  function place(a, w) { if (w) { a.x = w.x; a.z = w.z; a.k = 1; toPen(a); } else { const h = home(a); a.x = a.tx = h[0]; a.z = a.tz = h[1]; a.k = started ? 0 : 1; } }
  function kill(a, poof) { if (poof && EGG.fx) EGG.fx.puffs(a.x, .2, a.z, { n: 7, r: .8, size: clamp(a.h * .35, .6, 3) }); a.L && a.L.remove(); a.shadow.remove(); a.mesh.parent && a.mesh.parent.remove(a.mesh); a.pet.mixer.stopAllAction(); a.mesh.geometry = a.hi; a.lo.dispose(); a.pet.dispose(); const i = list.indexOf(a); if (i >= 0) list.splice(i, 1); if (comp === a) comp = P.companion = null; }

  P.init = o => { onPay = o && o.onPay || onPay; return P; };
  P.arrive = (uid, p) => { from[uid] = p.clone ? p.clone() : p; };
  P.sync = view => {
    if (!EGG.assets.petsReady) return; const most = [16, 14, 11, 8][EGG.stage.q.level] || 12, pen = (view.bag || []).filter(o => o.inPen), s = pen.map(o => o.uid + ':' + o.finish).join() + '|' + most + '|' + view.pen.slots; if (s !== sig) {
      sig = s; const best = pen.find(o => P.heightOf(o.pet, o.finish, o.size) < 5.6), show = pen.slice(0, most); if (best && !show.includes(best)) show.push(best); const keep = new Set(show.map(o => o.uid)); for (const a of list.slice()) if (!keep.has(a.uid)) kill(a, started);
      let slot = 0; for (const o of show) { let a = list.find(q => q.uid === o.uid); if (!a) { a = spawn(o, from[o.uid]); if (!a) continue; list.push(a); if (started && !from[o.uid] && EGG.fx) EGG.fx.puffs(a.x, .2, a.z, { n: 6, r: .7, size: clamp(a.h * .3, .5, 2.4) }); } delete from[o.uid]; if (a.out) { a.slot = slot++; if (a.mode === 'idle' && !started) { const h = home(a); a.x = h[0]; a.z = h[1]; } } }
      const c = best && list.find(a => a.uid === best.uid) || null; if (c !== comp) { if (comp) { comp.follow = false; toPen(comp); say(comp); } comp = P.companion = c; if (c) { c.follow = true; c.mode = 'follow'; say(c); if (!started) { c.x = 2.6; c.z = 12; } } }
      started = true;
    }
    for (const o of view.bag) { if (!o.inPen) continue; const a = list.find(q => q.uid === o.uid); if (a && a.inc !== o.inc) { a.inc = o.inc; if (!a.follow) say(a); } } rate = view.income;
  };
  const inPen = a => { const q = PEN(); return a.x > q.x0 && a.x < q.x1 && a.z > q.z0 && a.z < q.z1; };
  P.jump = (a, k) => { if (a.y <= 0) { a.vy = Math.sqrt(2 * 30 * a.h * (k || .5)); a.sv += 2.5; if (EGG.sound && a.near < 24) EGG.sound.cue('hop'); } };
  P.cheer = () => { for (const a of list) { a.pet.setFace('joy', 'open'); a.face = 1.2; if (R() < .8) setTimeout(() => list.includes(a) && P.jump(a, .55), R() * 420); } };

  function think(a, h) {
    if (a.follow) return; if (a.path.length) return next(a); a.keen = 1;
    const r = R(); if (a.mode === 'walk' || a.mode === 'come') { a.mode = 'idle'; a.t = 1 + R() * 3.4 + (a.h > 6 ? 2 : 0); if (a.near < 11 && a.h < 9 && r < .7) { a.mode = 'look'; a.t = 1.6 + R() * 2; if (r < .35) { a.pet.setFace('joy', 'smile'); a.face = 1.3; } } else if (r > .8) { a.mode = 'happy'; a.t = 1.7; } } else { a.mode = 'walk'; const t = home(a), far = Math.hypot(t[0] - a.x, t[1] - a.z), k = Math.min(1, (4 + R() * 9 + a.h) / (far || 1)); a.tx = a.x + (t[0] - a.x) * k; a.tz = a.z + (t[1] - a.z) * k; a.t = 9; } void h;
  }
  let calls = 0, stomp = 0;
  P.update = (dt, hero) => {
    if (!list.length || dt <= 0) return; clock += dt; calls -= dt; stomp -= dt; const hp = hero.group.position, cam = EGG.stage.camera; if (comp) { comp.hv = Math.hypot(hp.x - (comp.hx || 0), hp.z - (comp.hz || 0)) / dt; comp.hx = hp.x; comp.hz = hp.z; } const seen = EGG.stage.hub.visible;
    for (const a of list) {
      if (a.follow) a.mesh.visible = !P.hide; a.near = Math.hypot(a.x - hp.x, a.z - hp.z); a.t -= dt; let vx = 0, vz = 0, sp = a.speed, want = a.ry;
      if (a.follow) {   // trots after you, a little to the side, and stops before it is under your feet
        const f = EGG.stage.view.yaw, rx = Math.cos(f), rz = -Math.sin(f), at = (a.x - hp.x) * rx + (a.z - hp.z) * rz; const hf = hero.group.rotation.y, hx = Math.sin(hf) * rx + Math.cos(hf) * rz; if (!a.sd) a.sd = at < 0 ? -1 : 1; if (a.hv > 3 && Math.abs(hx) > .4) a.sd = hx > 0 ? -1 : 1; /* it runs behind you, seen from the camera */ const hb = EGG.bars && EGG.bars.held(), side = Math.max(3.4 + a.rad * .8, hb ? hb.w + a.rad + .4 : 0) * a.sd, gx = hp.x + rx * side - Math.sin(f) * .8, gz = hp.z + rz * side - Math.cos(f) * .8, d = Math.hypot(gx - a.x, gz - a.z); if (d > 60 || (d > 26 && !seen)) { a.x = gx; a.z = gz; }
        if (d > (a.go ? .35 : 1.6)) { a.go = true; sp = clamp(d * 3.1, 1.5, 21); vx = (gx - a.x) / d * sp; vz = (gz - a.z) / d * sp; } else { a.go = false; want = Math.atan2(hp.x - a.x, hp.z - a.z) * 1; }
      } else {
        const dx = a.tx - a.x, dz = a.tz - a.z, d = Math.hypot(dx, dz); if (a.mode === 'walk' || a.mode === 'come') { if (d < .3 + a.rad * .3 || a.t < -4) think(a, hp); else { sp *= a.mode === 'come' ? a.keen || 1.6 : 1; vx = dx / d * sp; vz = dz / d * sp; } } else if (a.t <= 0) think(a, hp); if (a.mode === 'look') want = Math.atan2(hp.x - a.x, hp.z - a.z);
        if (a.near < a.rad + 1.2 && a.h < 8) { const k = (a.rad + 1.2 - a.near) * 5, q = a.near || 1; vx += (a.x - hp.x) / q * k; vz += (a.z - hp.z) / q * k; }                                      // makes way
      }
      for (const b of list) { if (b === a || (a.follow !== b.follow)) continue; const dx = a.x - b.x, dz = a.z - b.z, m = (a.rad + b.rad) * .92, d = Math.hypot(dx, dz); if (d < m && d > 1e-3) { const k = (m - d) * (a.h > b.h ? .8 : 2.6) / d; vx += dx * k; vz += dz * k; } }
      a.x += vx * dt; a.z += vz * dt; if (!a.follow && !a.out && a.mode !== 'come' && inPen(a)) { const q = PEN(), m = Math.min(4, .6 + a.rad); a.x = clamp(a.x, q.x0 + m, q.x1 - m); a.z = clamp(a.z, q.z0 + m, q.z1 - m); }
      const V = Math.hypot(vx, vz), going = V > .5; if (going) want = Math.atan2(vx, vz); let e = (want - a.ry) % TAU; if (e > Math.PI) e -= TAU; if (e < -Math.PI) e += TAU; a.ry += e * (1 - Math.exp(-dt * clamp(9 - a.h * .4, 2, 9)));
      // jump and squash on springs, bigger ones stiffer
      if (a.y > 0 || a.vy > 0) { a.vy -= 30 * dt; a.y += a.vy * dt; if (a.y <= 0) { a.y = 0; a.vy = 0; a.sv -= 5; if (a.h > 5 && EGG.fx) EGG.fx.puffs(a.x, .1, a.z, { n: 6, r: a.rad, size: a.h * .2 }); } } a.sv += (-210 * a.sq - 13 * a.sv) * dt; a.sq = clamp(a.sq + a.sv * dt, -.3, .3); if (a.k < 1) { a.kv += (190 * (1 - a.k) - 15 * a.kv) * dt; a.k += a.kv * dt; if (Math.abs(1 - a.k) < .004 && Math.abs(a.kv) < .05) a.k = 1; }
      const s = a.base * Math.max(.01, a.k); a.mesh.position.set(a.x, (a.follow ? EGG.world.floorAt(a.x, a.z) : 0) + a.y, a.z); a.mesh.rotation.y = a.ry; a.mesh.scale.set(s * (1 - a.sq * .5), s * (1 + a.sq), s * (1 - a.sq * .5));
      if (going) { play(a, a.walk); a.acts[a.walk].timeScale = clamp(V * a.acts[a.walk].getClip().duration / a.len, .35, 3.2); } else play(a, a.mode === 'happy' ? 'happy' : 'idle', .22);
      // heavy feet
      if (a.h > 9 && going) { a.stepT = (a.stepT || 0) + V * dt; if (a.stepT > a.len * .5) { a.stepT = 0; if (EGG.fx) EGG.fx.puffs(a.x + (R() - .5) * a.rad, .1, a.z + (R() - .5) * a.rad, { n: 5, r: a.rad * .5, size: a.h * .1 }); if (stomp <= 0 && seen) { stomp = .3; EGG.stage.shake(clamp(a.h / 20 * .22 * (1 - a.near / 90), 0, .3)); if (EGG.sound) EGG.sound.cue('stomp', clamp(1 - a.near / 70, .1, 1)); } } }
      if (seen || a.follow) a.pet.mixer.update(dt); if (a.pet.bones.wingL) a.pet.flap(clock + a.uid, going ? .4 : .16); if (a.face > 0) { a.face -= dt; if (a.face <= 0) a.pet.setFace(); }
      // pay: a hop, coins and the sum of the last seconds
      a.pay -= dt; if (a.pay <= 0) { const w = 5 + R() * 3; if (seen && calls <= 0 && a.near < 42 && a.y <= 0) { calls = .4; const n = a.inc * w; P.jump(a, a.h > 6 ? .12 : .32); a.pet.setFace('joy', 'open'); a.face = .9; if (EGG.fx) { v.set(a.x, a.h * 1.05, a.z); EGG.fx.coins(a.x, a.h * .9, a.z, a.near < 20 ? 4 : 2); const f = EGG.stage.view.yaw, sd = (a.follow ? a.sd || 1 : R() < .5 ? -1 : 1) * (a.rad * 1.3 + .7); EGG.fx.number(a.x + Math.cos(f) * sd, a.h * .55 + .3, a.z - Math.sin(f) * sd, EGG.core.fmtCash(n), { col: '#a8ff5c', col2: '#1fc20c', size: clamp(.40 + a.h * .045, .46, 1.3), life: .95, up: 2.2 }); } if (EGG.sound && a.near < 26) EGG.sound.cue('pay'); onPay(a.uid, n, v); } a.pay = w; }
    }
    if (calls <= 0 && a0() && R() < dt * .12) { const a = a0(); EGG.sound && EGG.sound.cue('pet', a.h, a.id); calls = .8; }
    labT -= dt; if (labT <= 0) { labT = .12; declutter(cam, hp); } for (const a of list) if (a.L) { if (P.hide && a.follow) { a.L.hidden = true; continue; } a.L.pos.set(a.x, a.y + a.h * 1.04 + .35 + a.h * .03, a.z); a.L.alpha += ((a.show && a.k > .6 ? 1 : 0) - a.L.alpha) * (1 - Math.exp(-dt * 10)); a.L.hidden = a.L.alpha < .02; }
  };
  const a0 = () => list.find(a => a.near < 12 && !a.follow);
  /* names: the nearest and rarest first, none on top of another, none over the gate board seen from outside */
  function declutter(cam, hp) {
    const H = innerHeight, dpr = EGG.stage.renderer.getPixelRatio(), box = [], f = H / 2 / Math.tan(cam.fov * Math.PI / 360), order = list.slice().sort((a, b) => (b.follow ? 1 : 0) - (a.follow ? 1 : 0) || a.d2 - b.d2), out = cam.position.z > PEN().z1; const put = (x, y, w, h) => { const q = [x - w / 2, y - h, x + w / 2, y]; for (const b of box) if (q[0] < b[2] && q[2] > b[0] && q[1] < b[3] && q[3] > b[1]) return false; box.push(q); return true; };
    v2.set(hp.x, hp.y + 6.4, hp.z); { const q = EGG.stage.project(v2), k = f / v2.distanceTo(cam.position); if (q.on) put(q.x, q.y + 4.6 * k, 2.6 * k, 4.6 * k); }                                       // never over the hero
    if (out && EGG.world.labels.gate) { const g = EGG.stage.project(EGG.world.labels.gate.pos); if (g.on) { const d = cam.position.distanceTo(EGG.world.labels.gate.pos), k = f / d; put(g.x, g.y + 1.6 * k, 7.4 * k, 3.4 * k); } } let n = 0, rank = 0;
    for (const a of order) { v2.set(a.x, a.h * 1.07 + .35, a.z); a.d2 = v2.distanceTo(cam.position); const small = !a.follow && a.h * f / a.d2 * dpr < (a.low ? 62 : 54) * (rank++ > 3 ? 1.7 : 1); if (small !== !!a.low) { a.low = small; a.mesh.geometry = small ? a.lo : a.hi; } if (!a.L) continue; const p = EGG.stage.project(v2), px = clamp(a.L.o.size * f / a.d2, a.L.o.minPx, a.L.o.maxPx), w = px * (a.name.length + 2) * .84, h = px * 4.1; a.show = p.on && !(a.follow && EGG.bars && EGG.bars.held()) && a.d2 < (a.follow ? 90 : 60) && n < 9 && put(p.x, p.y, w, h); if (a.show) n++; }
  }
  P.rate = () => rate; EGG.pets = P;
})();
