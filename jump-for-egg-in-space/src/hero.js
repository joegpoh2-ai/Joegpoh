/* hero.js - the rookie: clips, faces, scarf, look-at, holding things.  window.EGG.hero
   const h = EGG.hero.create({ parent })      parent defaults to stage.hub. Without hero.glb you get the same API around an empty Group.

   MOVING     h.group (position = feet, rotation.y = facing, model faces +Z)
              h.move(speed, { air: 0|1|-1, land: bool })   every frame: picks idle / run / jump / fall / land. Run phase follows real distance.
              h.carry(true|false)        locomotion uses carry / carryrun (the bar hangs at the thighs, palms up)
              h.ready(true|false)        standing still means upright with the bar hanging at the thighs, ready to curl. play() ends it, so call it again after each lift
   ACTIONS    h.play(name, { dur, loop, fade, hold, from, cues: { 530: fn }, done }) -> handle { stop(fade), time, on }
                                         dur in ms (default = the clip's own length). cues fire on the clip's own clock, so a freeze delays them too.
                                         hold: stay on the last frame until stop(). Missing clips fall back through ALT.
              h.pose(name, k)            freeze a clip at k = 0..1 (screenshots, scrubbing the nest bounce); h.pose(null) releases
              h.freeze(ms)               hit-stop for the body only. h.busy: an action is playing (idle fidgets do not count).  CUE: named impact times in ms
   FACE       h.face(name | 0..7, ms)    neutral blink strain cheer focus wow happy dizzy; ms = then back to h.mood. Blinks by itself
   LOOK       h.lookAt(Vector3 | Object3D | null)   head turns up to 50 / 20 degrees, on a spring
   HANDS      h.attach(obj, slot)        slot 'bar' (default), 'back', 'headTop'. obj keeps its own world size. Returns detach()
   STYLE      h.arms(0..4)               five growth steps for arms, shoulders and chest.  h.look({ skin: '#ffc496', hair: '#8a4326' })  repaints this hero.  h.helmet(n) rebirth helmet variant
   update(dt)                            call every frame, before stage.update
   EGG.hero.Spring(bones, opts)          the scarf's spring chain; pets may reuse it for ears and tails */
(function () {
  const EGG = window.EGG = window.EGG || {}, T = window.THREE, V3 = T.Vector3, Q = T.Quaternion, D = Math.PI / 180, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const FACES = ['neutral', 'blink', 'strain', 'cheer', 'focus', 'wow', 'happy', 'dizzy'];
  const DUR = { idle: 2600, run: 420, jump: 260, fall: 500, land: 250, lift: 700, pump: 360, mega: 1400, bounce: 1250, throw: 900, watch: 1400, knockback: 520, leanin: 500, flinch: 220, cheer: 700, carry: 2600, carryrun: 460, flex: 900, wipe: 1000, hold: 1600 };
  const LOOP = { idle: 1, run: 1, fall: 1, bounce: 1, watch: 1, leanin: 0, carry: 1, carryrun: 1, cheer: 1, hold: 1 };
  const ALT = { pump: ['lift'], mega: ['lift'], jump: ['idle'], fall: ['jump', 'idle'], land: ['idle'], bounce: ['jump', 'idle'], watch: ['idle'], knockback: ['land', 'idle'], leanin: ['idle'], flinch: ['idle'], cheer: ['flex', 'idle'], carry: ['idle'], carryrun: ['run'], flex: ['cheer', 'idle'], wipe: ['idle'], hold: ['carry', 'idle'], run: ['idle'], throw: ['lift'] };
  const CUE = { lift: { drive: 90, lock: 330, slam: 580 }, pump: { drive: 60, lock: 150, slam: 310 }, mega: { drive: 260, lock: 700, flex: 870, slam: 1320 }, throw: { whip: 270, release: 450 } };   // curls: lock = the hit at the top, slam = the bar is caught at the thighs
  const MOODS = { lift: 'strain', pump: 'strain', mega: 'strain', throw: 'focus', bounce: 'focus', watch: 'wow', knockback: 'dizzy', flinch: 'wow', cheer: 'cheer', carry: 'happy', carryrun: 'happy', flex: 'happy', fall: 'wow' };
  const RUN_STRIDE = 6.72;                                                                              // world units per full run cycle (420 ms at speed 16)

  /* A chain of bones that hangs, trails and settles. Pure angles: links never stretch.
     opts: freq Hz, damp ratio, hang 0..1 (how much the rest pose sags towards the ground), limit radians from the rest pose, gravity, wind, collide(point) */
  function Spring(bones, o) {
    o = Object.assign({ freq: 2.6, damp: .32, gravity: 5, drag: 1.4, limit: 1.25, wind: .5, hang: 0, collide: null }, o); const n = bones.length, L = bones.map((b, i) => { const c = b.children.find(q => q.isBone) || null, ax = c ? c.position.clone() : new V3(0, i ? bones[i - 1].userData.sl : .2, 0); b.userData.sl = ax.length() || .2; return { b, rest: b.quaternion.clone(), ax: ax.clone().normalize(), len: ax.length() || .2, p: new V3(), v: new V3(), init: false }; });
    const a = new V3(), t = new V3(), d = new V3(), q = new Q(), pq = new Q(), rq = new Q(), sc = new V3(), im = new Q(), r0 = new V3(); let time = 0;
    return { links: L, reset() { L.forEach(l => { l.init = false; l.b.quaternion.copy(l.rest); }); }, update(dt) {
      dt = Math.min(dt, .05); time += dt; const steps = Math.max(1, Math.ceil(dt / .012)), h = dt / steps; if (!n) return;
      for (let i = 0; i < n; i++) { const l = L[i], b = l.b, par = b.parent; b.quaternion.copy(l.rest); if (i === 0) par.updateWorldMatrix(true, false); par.matrixWorld.decompose(t, pq, sc); const s = sc.y; a.copy(b.position).applyMatrix4(par.matrixWorld); rq.copy(pq).multiply(l.rest); d.copy(l.ax).applyQuaternion(rq); r0.copy(d); if (o.hang) { const k = Math.min(.95, o.hang * (1 + i * .22)); d.multiplyScalar(1 - k); d.y -= k; d.normalize(); } const len = l.len * s; t.copy(a).addScaledVector(d, len);
        if (!l.init) { l.p.copy(t); l.v.set(0, 0, 0); l.init = true; } if (l.p.distanceToSquared(t) > 400) { l.p.copy(t); l.v.set(0, 0, 0); }
        const w = 2 * Math.PI * o.freq * (1 - i * .12), kk = w * w, dd = 2 * o.damp * w; for (let k = 0; k < steps && dt > 0; k++) { l.v.x += ((t.x - l.p.x) * kk - l.v.x * dd + Math.sin(time * 2.1 + i) * o.wind) * h; l.v.y += ((t.y - l.p.y) * kk - l.v.y * dd - o.gravity) * h; l.v.z += ((t.z - l.p.z) * kk - l.v.z * dd + Math.cos(time * 1.7 + i * 1.4) * o.wind) * h; l.p.addScaledVector(l.v, h); if (o.collide) o.collide(l.p); d.copy(l.p).sub(a); const m = d.length() || 1; l.p.copy(a).addScaledVector(d, len / m); }
        d.copy(l.p).sub(a).normalize(); const r = r0, ang = r.angleTo(d); if (ang > o.limit) { d.lerp(r, 1 - o.limit / ang).normalize(); l.p.copy(a).addScaledVector(d, len); }
        q.setFromUnitVectors(r, d); im.copy(pq).invert(); b.quaternion.copy(im.multiply(q).multiply(rq)); b.updateMatrixWorld(true); }
    } };
  }

  function create(o) {
    o = o || {}; const group = new T.Group(); group.name = 'hero'; (o.parent || EGG.stage.hub).add(group); const H = EGG.assets.hero(), h = { group, ok: !!H, mood: 'neutral', busy: false, armStage: 0, CUE }; let bones = {}, mixer = null, acts = {};
    const find = (...n) => { for (const k of n) { const b = bones[k.toLowerCase()]; if (b) return b; } return null; };
    if (H) {
      H.root.scale.setScalar(H.scale); group.add(H.root); H.root.traverse(q => { if (q.name) bones[q.name.replace(/[._]/g, '').toLowerCase()] = q; }); mixer = new T.AnimationMixer(H.root);
      // the mixer re-reads a bone's rest value whenever a clip starts; this silent clip holds on to the biceps from the first moment, so arm growth can never leak into it
      const hold = mixer.clipAction(new T.AnimationClip('armRest', 1, ['bicepL', 'bicepR'].filter(n => bones[n.toLowerCase()]).map(n => new T.VectorKeyframeTrack(n + '.scale', [0], [1, 1, 1])))); hold.setEffectiveWeight(0); hold.play();
      for (const c of H.clips) { const n = c.name.toLowerCase().replace(/^.*\|/, ''); acts[n] = mixer.clipAction(c); acts[n].enabled = true; }
    }
    h.height = H ? H.height : 5.2; h.scale = H ? H.scale : 1; h.bones = bones; h.mixer = mixer; h.clips = Object.keys(acts);
    const get = n => { if (acts[n]) return acts[n]; for (const a of ALT[n] || []) if (acts[a]) return acts[a]; return null; }, clipSec = a => a.getClip().duration;

    /* --- locomotion: two weights that always add up to 1, the action layer covers them --- */
    const lay = {}; let carrying = false, readying = false, airT = 0, landT = 0, spd = 0, cover = 0, act = null, posed = null, frozen = 0;
    const setW = (a, w) => { if (!a) return; if (w > .001 && !a.isRunning()) { a.play(); } a.paused = false; a.setEffectiveWeight(w); };
    h.move = (speed, m) => { m = m || {}; spd = speed; h.air = m.air || 0; if (m.land) landT = .25; };
    h.carry = v => { carrying = v; }; h.ready = v => { if (readying === !!v) return; readying = !!v; if (!acts.ready) { if (readying) { h.pose('lift', 0); posed.soft = true; posed.w = 0; } else if (posed && posed.soft) h.pose(null); } };   // without a ready clip: the first frame of lift
    h.play = (name, p) => {
      p = p || {}; const a = get(name), same = posed && posed.a === a; if (posed) h.pose(null); if (act) act.stop(p.fade === undefined ? 60 : p.fade); const loop = p.loop === undefined ? !!LOOP[name] : p.loop, dur = (p.dur || (acts[name] ? clipSec(acts[name]) * 1000 : DUR[name]) || 600) / 1000;
      const n = { name, a, t: 0, dur, loop, w: a ? 0 : 1, fade: Math.max(.001, (same ? 0 : p.fade === undefined ? 70 : p.fade) / 1000), cues: Object.entries(Object.assign(name === 'mega' && !p.quiet ? { 780: () => h.face('cheer', 620) } : {}, p.cues)).map(([k, f]) => [+k / 1000, f]).sort((x, y) => x[0] - y[0]), ci: 0, hold: !!p.hold, done: p.done, live: true, out: 0,
        stop(f) { if (!n.live) return; n.live = false; n.out = Math.max(.001, (f === undefined ? 120 : f) / 1000); if (act === n) act = null; if (!olds.includes(n)) olds.push(n); }, get time() { return n.t * 1000; } };
      if (a) { a.reset(); a.setLoop(T.LoopRepeat, Infinity); a.timeScale = 0; a.setEffectiveWeight(0); a.play(); a.time = (p.from || 0) * clipSec(a); } n.t = (p.from || 0) * dur; act = n; h.busy = true; readying = false; if (!p.quiet && MOODS[name]) h.face(MOODS[name], loop || p.hold ? 0 : p.dur || DUR[name]); return n;
    };
    const olds = [];
    h.pose = (name, k) => { if (!name) { if (posed) { posed.a && posed.a.setEffectiveWeight(0); posed = null; } return; } const a = get(name); if (posed && posed.a !== a && posed.a) posed.a.setEffectiveWeight(0); if (act) act.stop(0); posed = { a, k, w: 1 }; if (a) { a.reset(); a.timeScale = 0; a.play(); a.time = clamp(k, 0, .9999) * clipSec(a); } };
    h.freeze = ms => { frozen = Math.max(frozen, ms / 1000); };
    function animate(dt) {
      if (!mixer) { if (act) stepAct(act, dt); return; }
      const run = clamp((spd - .4) / 5, 0, 1), I = carrying ? get('carry') : readying && acts.ready ? acts.ready : get('idle'), Rn = carrying ? get('carryrun') : get('run'); airT = h.air ? airT + dt : 0; landT = Math.max(0, landT - dt); const want = {};
      const loco = airT > .05 ? (h.air > 0 ? 'jump' : 'fall') : landT > 0 && spd < 3 ? 'land' : null;
      for (const n in lay) want[n] = 0; if (loco && !carrying) want[loco] = 1; else { want.I = 1 - run; want.R = run; }
      const pick = { I, R: Rn, jump: get('jump'), fall: get('fall'), land: get('land') }; let sum = 0; for (const n in want) { lay[n] = (lay[n] || 0) + (want[n] - (lay[n] || 0)) * (1 - Math.exp(-dt * (n === 'land' || n === 'jump' ? 26 : 14))); sum += lay[n]; }
      // action layer: fades in over the locomotion, which keeps its own time underneath
      if (act) stepAct(act, dt); for (let i = olds.length - 1; i >= 0; i--) { const q = olds[i]; q.w = Math.max(0, q.w - dt / q.out); if (q.a && !(act && act.a === q.a) && !(posed && posed.a === q.a)) q.a.setEffectiveWeight(q.w); if (q.w <= 0) { if (q.a && !(act && act.a === q.a) && !(posed && posed.a === q.a) && !Object.values(pick).includes(q.a)) q.a.stop(); olds.splice(i, 1); } }
      if (posed) posed.w = Math.min(1, posed.w + dt / .14);
      cover = posed ? posed.w : clamp((act ? act.w : 0) + olds.reduce((s, q) => s + q.w, 0), 0, 1);
      const by = new Map(); for (const n in lay) { const a = pick[n]; if (!a) continue; by.set(a, (by.get(a) || 0) + lay[n] / (sum || 1) * (1 - cover)); }
      for (const [a, w] of by) { if ((act && act.a === a) || (posed && posed.a === a) || olds.some(q => q.a === a)) continue; if (!a.isRunning() && !a.paused) { a.play(); } setW(a, w); const c = clipSec(a); a.timeScale = a === Rn && Rn !== I ? c * Math.max(1.2, spd) / RUN_STRIDE : 1; if (a === pick.jump && a !== I && airT > c * .9) a.timeScale = 0; }
      if (act && act.a) { act.a.setEffectiveWeight(act.w); act.a.time = act.loop ? (act.t % act.dur) / act.dur * clipSec(act.a) : clamp(act.t / act.dur, 0, .9999) * clipSec(act.a); } if (posed && posed.a) { posed.a.setEffectiveWeight(posed.w); }
      h.busy = !!(act && !act.fidget) || !!(posed && !posed.soft);
    }
    function stepAct(n, dt) { n.w = Math.min(1, n.w + dt / n.fade); n.t += dt; while (n.ci < n.cues.length && n.t >= n.cues[n.ci][0]) { n.cues[n.ci++][1](n); if (!n.live) return; } if (!n.loop && n.t >= n.dur) { if (n.hold) n.t = n.dur; else { const f = n.done; n.stop(130); h.busy = false; f && f(); } } }

    /* --- face sheet, 4 x 2 --- */
    let fc = 0, fBack = 0, blinkT = 2, blinkN = 0; const cell = n => { if (H && H.face) H.face.offset.set((n % 4) / 4, (n >> 2) / 2); };
    h.face = (f, ms) => { fc = typeof f === 'number' ? f : Math.max(0, FACES.indexOf(f)); fBack = (ms || 0) / 1000; blinkN = 0; cell(fc); };
    function stepFace(dt) { if (fBack > 0) { fBack -= dt; if (fBack <= 0) { fc = Math.max(0, FACES.indexOf(h.mood)); cell(fc); } } else if (!act && !posed && fc !== FACES.indexOf(h.mood) && fBack <= 0 && !h.faceLock) { fc = Math.max(0, FACES.indexOf(h.mood)); cell(fc); }
      blinkT -= dt; if (blinkN > 0) { blinkN -= dt; if (blinkN <= 0) cell(fc); } else if (blinkT <= 0) { blinkT = Math.random() < .15 ? .24 : 2.4 + Math.random() * 2.6; if (fc === 0 || fc === 4 || fc === 6) { blinkN = .11; cell(1); } } }

    /* --- head follows the interesting thing; bones changed after the mixer are put back before it runs again --- */
    const head = find('head'), saved = new Map(); let target = null, yaw = 0, pit = 0, vy = 0, vp = 0; const tw = new V3(), hq = new Q(), pw = new Q(), gq = new Q(), e = new T.Euler(0, 0, 0, 'YXZ');
    h.lookAt = t => { target = t; };
    function stepLook(dt) {
      if (!head) return; let ty = 0, tp = 0; const on = target && cover < .5; if (on) { if (target.isObject3D) target.getWorldPosition(tw); else tw.copy(target); head.getWorldPosition(hp); tw.sub(hp); const f = group.rotation.y, lx = tw.x * Math.cos(f) - tw.z * Math.sin(f), lz = tw.x * Math.sin(f) + tw.z * Math.cos(f); ty = Math.atan2(lx, lz); if (Math.abs(ty) > 2.1) ty = 0; ty = clamp(ty, -50 * D, 50 * D); tp = clamp(-Math.atan2(tw.y, Math.hypot(lx, lz)), -20 * D, 20 * D); }
      const w = 2 * Math.PI * 1.6, k = Math.min(dt, .033); vy += ((ty - yaw) * w * w - 1.7 * w * vy) * k; yaw += vy * k; vp += ((tp - pit) * w * w - 1.7 * w * vp) * k; pit += vp * k; if (Math.abs(yaw) + Math.abs(pit) < .002) return;
      group.getWorldQuaternion(gq); head.parent.updateWorldMatrix(true, false); head.parent.getWorldQuaternion(pw); saved.set(head, head.quaternion.clone()); e.set(pit * (1 - cover), yaw * (1 - cover), 0); hq.copy(gq).multiply(new Q().setFromEuler(e)).multiply(gq.invert()); // turn in the hero's own frame
      head.quaternion.premultiply(pw.clone().invert().multiply(hq).multiply(pw)); }
    const hp = new V3();
    const scarfB = [1, 2, 3, 4].map(i => find('scarf' + i)).filter(Boolean); scarfB.forEach(b => { b.updateMatrixWorld(true); });
    const chest = find('chest', 'spine'), cw = new V3(), sr = h.scale; const scarf = Spring(scarfB, { hang: .62, limit: 2.2, freq: 2.1, damp: .3, collide: p => { if (!chest) return; p.y = Math.max(p.y, group.position.y + .25); const r = .30 * (h.height / 2.05); const dx = p.x - cw.x, dy = (p.y - cw.y) * .55, dz = p.z - cw.z, d = Math.hypot(dx, dy, dz); if (d < r && d > 1e-4) { const k = r / d; p.x = cw.x + dx * k; p.z = cw.z + dz * k; } } }); h.scarf = scarf; void sr;

    /* --- holding things --- */
    const SLOT = { bar: ['bar'], back: ['back', 'chest'], headtop: ['headtop', 'head'] };
    h.socket = s => find(...(SLOT[String(s || 'bar').toLowerCase()] || [s])) || group;
    h.attach = (obj, slot) => { const b = h.socket(slot); if (!obj.userData.ws) obj.userData.ws = obj.scale.clone(); b.updateWorldMatrix(true, false); const s = new V3().setFromMatrixScale(b.matrixWorld), g = new V3().setFromMatrixScale(group.matrixWorld); obj.scale.copy(obj.userData.ws).multiplyScalar(g.x / s.x); obj.position.set(0, 0, 0); obj.quaternion.identity(); b.add(obj); return () => { if (obj.parent === b) { (EGG.stage.hub).attach(obj); obj.scale.copy(obj.userData.ws); } }; };

    /* the egg for the throw: held in front of the belly by both hands (clip hold), later thrown from the same spot */
    h.holdEgg = (obj, o) => { o = o || {}; const p = new T.Group(); p.name = 'eggHold'; p.add(obj); group.add(p); p.position.set(0, o.y === undefined ? 1.7 : o.y, o.z === undefined ? 1.25 : o.z); if (o.scale) obj.scale.setScalar(o.scale); h.egg = p; return () => { if (p.parent === group) { EGG.stage.hub.attach(p); } if (h.egg === p) h.egg = null; return p; }; };

    /* --- style --- */
    // growth is added on top of the clip's own biceps swell, so a curl still pumps. Columns: upper arm, forearm, chest and shoulders, hands
    const GROW = [[0, 0, 0, 0], [.20, .14, .05, .02], [.42, .30, .11, .05], [.66, .47, .17, .08], [.92, .66, .24, .12]], armB = Object.entries({ bicepl: 0, bicepr: 0, forel: 1, forer: 1, bulk: 2, handl: 3, handr: 3 }).map(([k, i]) => [find(k), i]).filter(q => q[0]), armK = [0, 0, 0, 0]; let armTo = GROW[0];
    h.arms = n => { h.armStage = clamp(n | 0, 0, 4); armTo = GROW[h.armStage]; };
    function stepArms(dt) { armTo.forEach((v, i) => { armK[i] += (v - armK[i]) * (1 - Math.exp(-dt * 6)); }); if (armK[0] < .002) return; armB.forEach(([b, i]) => { if (!saved.has(b)) saved.set(b, null); const s = (b.userData.s0 = b.userData.s0 || new V3()).copy(b.scale), g = armK[i]; b.scale.set(s.x + g, i === 3 ? s.y + g : s.y, s.z + g); }); }
    h.look = v => EGG.assets.recolour(H, v);
    // the art may ship several helmets (helmet0, helmet1…); one ring of the wardrobe is visible at a time
    const helmets = Object.keys(bones).filter(k => /^helmet\d$/.test(k)).map(k => [+k.slice(6), bones[k]]).sort((a, b) => a[0] - b[0]);
    h.helmet = n => { if (helmets.length < 2) return; let u = helmets[0]; for (const q of helmets) if (q[0] <= n) u = q; helmets.forEach(q => { q[1].visible = q === u; }); }; h.helmet(0);

    const flashM = []; if (H) H.root.traverse(q => { if (q.isMesh && q.material.userData.u) flashM.push(q.material); });
    let idleT = 4, lastF = ''; h.fidgets = true;
    h.update = dt => {
      const body = frozen > 0 ? 0 : dt; frozen = Math.max(0, frozen - dt); for (const [b, q] of saved) { if (q) b.quaternion.copy(q); if (b.userData.s0) b.scale.copy(b.userData.s0); } saved.clear();
      animate(body); if (mixer) mixer.update(body); if (posed && posed.a) { mixer.update(0); } stepArms(body); stepLook(body); if (chest) { group.updateMatrixWorld(true); chest.getWorldPosition(cw); } scarf.update(body); stepFace(dt);
      if (h.fidgets && !act && !posed && spd < .2 && !h.air && !carrying && !readying) { idleT -= dt; if (idleT <= 0) { idleT = 6 + Math.random() * 4; const L = ['flex', 'wipe'].filter(n => acts[n] && n !== lastF); if (L.length) { lastF = L[Math.random() * L.length | 0]; h.play(lastF, { fade: 160, loop: false }); if (act) { act.fidget = true; h.busy = false; } } } } else if ((spd > .2 || readying || carrying || h.air) && act && act.fidget) act.stop(100);
    };
    h.dispose = () => { group.parent && group.parent.remove(group); mixer && mixer.stopAllAction(); };
    h.shadow = EGG.stage.blob({ follow: group, r: 1.05, d: .9 }); cell(0); return h;
  }
  EGG.hero = { create, Spring, FACES, DUR, CUE, ALT, RUN_STRIDE };
})();
