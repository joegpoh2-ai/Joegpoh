/* main.js - joins everything: loading, saving, input, walking, lifting, buying, the throw, and the order in which screens appear.  window.EGG.main
   The rules live in core.js, the pictures in stage/world/hero/bars/pets/fx/ui. This file only decides WHEN.

   boot()            next.html calls it once
   ready             true when the player can play          mode   'boot' 'hub' 'buy' 'meter' 'throw' 'flight' 'hatch' 'rebirth'
   shot(name)        for tools/shots.js --game: puts the game into a named state, returns how many ms to run before the picture (see SHOTS)
   dbg               { game, hero, view(), step(dt) } for tests

   THE THROW, and the seam to flight.js and hatch.js (their headers have the full contract):
     press THROW! -> game.startThrow, mode 'meter' -> tap -> game.resolveThrow -> jump and throw -> EGG.flight.start({ …, done }) -> game.hatch -> EGG.hatch.start({ …, born, done }) -> hub
   KEYS  WASD or arrows walk, Space jumps (or throws, or taps a 2x button), E lifts, T throws, mouse drag looks around, click lifts. Esc is never touched */
(function () {
  const EGG = window.EGG = window.EGG || {}, M = { ready: false, mode: 'boot' }, T = window.THREE, V3 = T && T.Vector3, $ = id => document.getElementById(id), clamp = (v, a, b) => Math.min(b, Math.max(a, v)), PI2 = Math.PI * 2, R = Math.random;
  const YT = typeof ytgame !== 'undefined' ? ytgame : null, IN_YT = !!(YT && YT.IN_PLAYABLES_ENV), yt = f => { try { return f(); } catch (e) { return undefined; } }, warn = () => { if (IN_YT) yt(() => YT.health.logWarning()); }, cue = (...a) => EGG.sound && EGG.sound.cue(...a);
  const SKINS = ['#ffc496', '#ffd9b8', '#e8a878', '#c98a5a', '#94603c', '#5e3a26'], HAIRS = ['#8a4326', '#1d1720', '#4a2a1a', '#e8b43a', '#d8472a', '#3a7aff', '#ff5ac8', '#e8ecf5'];
  let core, ui, stage, world, fx, bars, pets, game, view, hero, raf = 0, last = 0, paused = false, clock = 0, dirty = true, uiT = 0;

  /* ================= saving, the way YouTube wants it ================= */
  let loadedSave = false, saveT = 0, sinceSave = 0;
  async function readSave() { let s = ''; try { if (IN_YT) s = await YT.game.loadData(); else { s = localStorage.getItem(core.SAVE_KEY) || ''; for (const k of core.OLD_SAVE_KEYS || []) if (!s) s = localStorage.getItem(k) || ''; } } catch (e) { warn(); } loadedSave = true; return s || ''; }
  async function save() { if (!loadedSave || !game) return; clearTimeout(saveT); saveT = 0; sinceSave = 0; const s = game.save(Date.now()); try { if (IN_YT) await YT.game.saveData(s); else localStorage.setItem(core.SAVE_KEY, s); } catch (e) { warn(); } }
  const saveSoon = () => { if (!saveT && !paused) saveT = setTimeout(save, 1200); };
  const score = h => { if (IN_YT) yt(() => { const p = YT.engagement.sendScore({ value: Math.min(Number.MAX_SAFE_INTEGER, Math.floor(h)) }); p && p.catch && p.catch(() => {}); }); };

  /* ================= boot ================= */
  M.boot = async () => {
    core = EGG.core; ui = EGG.ui; stage = EGG.stage; world = EGG.world; fx = EGG.fx; bars = EGG.bars; pets = EGG.pets; EGG.sound.init({ allowed: YT ? yt(() => YT.system.isAudioEnabled()) !== false : true });
    ui.init({ root: $('ui'), base: '', on: ON }); ui.render({ mode: 'off', sheet: null }); ui.loading(.03); requestAnimationFrame(() => requestAnimationFrame(() => { if (YT) yt(() => YT.game.firstFrameReady()); })); platform();
    try {
      const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches; stage.init($('c'), { reducedMotion: reduced, preserve: /[?&]shot/.test(location.search) }); let a = 0, b = 0; const bar = () => ui.loading(.05 + .75 * a + .15 * b), job = readSave();
      await Promise.all([EGG.assets.load(EGG.assets.PARK_SETS, k => { a = k; bar(); }), EGG.assets.loadPets(['pets_a']).then(() => { b = 1; bar(); }), stage.ready, fx.init({ base: '' })]);
      EGG.assets.warm(stage.renderer); const text = await job; game = core.create(text, Date.now()); if (game.status === 'broken' && !IN_YT) yt(() => localStorage.setItem(core.SAVE_KEY + '_unreadable', text)); view = game.view();
      world.build(); hero = EGG.hero.create(); hero.group.position.set(world.AT.start[0], 0, world.AT.start[1]); hero.group.rotation.y = Math.PI; look(); pets.init({}); pets.sync(view); signs(true); stage.view.target.copy(hero.group.position); stage.view.yaw = 0; stage.shot('follow', 0); stage.snap(); stage.autoQuality(true);
      ui.studio({ renderer: stage.renderer, make: (id, key) => { const p = EGG.data.PETS[id], f = key ? EGG.data.FINISHES.findIndex(q => q.key === key) : 0, o = pets.build(p, Math.max(0, f), 0, { height: 2.4 }); return o && Object.assign(o.pet, { mesh: o.mesh }); } });
      ui.loading(.97); hud(true); for (let i = 0; i < 40 && ui.waiting() > 0; i++) await new Promise(k => requestAnimationFrame(k)); await new Promise(k => setTimeout(k, 160)); tick(.016); stage.update(.016); stage.render(); await new Promise(k => requestAnimationFrame(k)); M.ready = true; M.mode = 'hub'; dirty = true; hud(true); ui.loading(false); if (YT) yt(() => YT.game.gameReady());
      EGG.sound.music('park'); if (view.air) hatchNow(); else if (view.pile > 0) ON.open('away'); if (!paused) go(); document.title = 'Jump for Egg in Space';
      EGG.assets.more(); EGG.assets.load(['bars2']).then(() => { signs(true); ui.render({ bar: null }); hud(true); });                                       // the later weights follow while you play
    } catch (e) { if (IN_YT) yt(() => YT.health.logError()); console.error(e); ui.loading(.5, 'Could not load. Please try again.'); }
  };
  const go = () => { if (!raf) { last = 0; raf = requestAnimationFrame(frame); } };
  function frame(now) { raf = requestAnimationFrame(frame); const dt = last ? Math.min(.05, (now - last) / 1000) : 1 / 60; last = now; if (paused) return; tick(dt); stage.update(dt); stage.render(); }
  function platform() {
    const pause = () => { if (paused) return; paused = true; cancelAnimationFrame(raf); raf = 0; EGG.sound.pause(); keys.clear(); stick.x = stick.y = 0; if (game) { game.leave(Date.now()); save(); } }, resume = () => { if (!paused) return; paused = false; EGG.sound.resume(); if (game) { game.resume(Date.now()); view = game.view(); dirty = true; if (view.pile > 0 && M.mode === 'hub') ON.open('away'); } if (M.ready) go(); };
    if (YT) { yt(() => YT.system.onPause(pause)); yt(() => YT.system.onResume(resume)); yt(() => YT.system.onAudioEnabledChange(v => EGG.sound.allow(v))); } if (!IN_YT) document.addEventListener('visibilitychange', () => (document.hidden ? pause() : resume())); addEventListener('blur', () => { keys.clear(); });
  }

  /* ================= input ================= */
  const keys = new Set(), stick = { x: 0, y: 0 }; let touchLook = null, free = 0;
  const KEY = { KeyW: 'u', ArrowUp: 'u', KeyS: 'd', ArrowDown: 'd', KeyA: 'l', ArrowLeft: 'l', KeyD: 'r', ArrowRight: 'r' };
  const wake = () => EGG.sound.unlock(), menu = () => ui && ui.isOpen();
  addEventListener('pointerdown', wake, true); addEventListener('keydown', wake, true);
  addEventListener('keydown', e => {
    if (!M.ready || e.ctrlKey || e.metaKey || e.altKey || menu()) return; const k = KEY[e.code], b = e.target && e.target.closest && e.target.closest('button'); if (k) { keys.add(k); e.preventDefault(); return; } if (e.repeat) { if (e.code === 'Space') e.preventDefault(); return; }
    if (e.code === 'Space' || e.code === 'Enter') { if (b && M.mode === 'hub') return; e.preventDefault(); if (M.mode === 'hub') { if (e.code === 'Space') jump(); else throwIt(); } else if (M.mode === 'meter') release(); else if (M.mode === 'flight') EGG.flight.key(); else if (M.mode === 'hatch') EGG.hatch.hurry(); } else if (e.code === 'KeyE' || e.code === 'KeyF') lift(); else if (e.code === 'KeyT') throwIt();
  }); addEventListener('keyup', e => { const k = KEY[e.code]; if (k) keys.delete(k); });
  function pointer() {
    const c = $('c'); c.style.touchAction = 'none'; c.addEventListener('contextmenu', e => e.preventDefault());
    c.addEventListener('pointerdown', e => {
      if (!M.ready || e.button > 1) return; const p = { id: e.pointerId, x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: clock, far: 0, stick: false }; if (e.pointerType !== 'mouse' && e.clientX < innerWidth * .46 && e.clientY > innerHeight * .28 && M.mode === 'hub' && ui.stickAt(e)) p.stick = true;
      const move = q => { if (q.pointerId !== p.id) return; const dx = q.clientX - p.x, dy = q.clientY - p.y; p.x = q.clientX; p.y = q.clientY; p.far = Math.max(p.far, Math.hypot(p.x - p.x0, p.y - p.y0)); if (!p.stick && p.far > 6 && M.mode === 'hub') { yawTo = null; free = 2.2; const s = e.pointerType === 'mouse' ? .0052 : .0078; stage.view.yaw -= dx * s; const v = stage.view; v.pitch = clamp((v.pitch === null ? base() : v.pitch) + dy * s * .7, -.02, .85); } };
      const end = q => { if (q.pointerId !== p.id) return; removeEventListener('pointermove', move); removeEventListener('pointerup', end); removeEventListener('pointercancel', end); if (q.type === 'pointerup' && p.far < 9 && clock - p.t < .35) tapWorld(); }; addEventListener('pointermove', move); addEventListener('pointerup', end); addEventListener('pointercancel', end);
    });
  }
  const base = () => { const S = stage.SHOTS.follow; return stage.portrait ? S[2].pitch : S[1].pitch; }, tapWorld = () => { if (M.mode === 'hub' && !menu()) lift(); };

  /* what the menus report */
  const ON = {
    lift: d => { if (d) lift(); }, throw: () => throwIt(), auto: v => { game.setLook({ auto: v }); changed(); }, jump: () => jump(), stick: (x, y) => { stick.x = x; stick.y = y; }, tap: () => { if (M.mode === 'meter') release(); }, cancel: () => cancel(), skip: () => { if (M.mode === 'flight') EGG.flight.hurry(); else if (M.mode === 'hatch') EGG.hatch.hurry(); },
    clover: v => { const r = game.clover(v); if (r.ok) { M.clover = !!v; cue(v ? 'up' : 'close'); if (egg) { EGG.assets.eggLook(egg, r.title); fx.sparkle(egg0().x, egg0().y + 1, egg0().z, { n: 12, col: ['#a8ff6a', '#fff6a0'] }); } } changed(); }, multi: v => { game.setLook({ multi: v }); changed(); },
    open: k => { if (M.mode !== 'hub') return; openAt = null; sheet(k); }, close: () => sheet(null), sound: n => cue(n),
    buy: k => { if (k === 'bar') { sheet(null); return buyBar(); } const r = game.buy(k); if (!r.ok) return deny(r, k === 'slots' ? 'paw' : 'cash'); cue('up'); if (k === 'slots') slotFx(); if (k === 'auto') ui.say({ text: 'Auto Lift is on!', pic: 'auto', tone: 'good' }); changed(); saveSoon(); }, trail: i => { const own = view.trails.find(q => q.i === i); const r = own && own.owned ? game.wear(i) : game.buy('trail', i); if (r && r.ok === false) return deny(r, 'cash'); if (!(own && own.owned)) { cue('up'); ui.say({ text: EGG.data.TRAILS[i].name + ' Trail', sub: 'x' + view.trailMult + ' strength', pic: 'trail', tone: 'good' }); if (hero) hero.face('happy', 1500); } changed(); saveSoon(); },
    aim: l => { game.aim(l); changed(); }, putIn: u => { game.putIn(u); cue('ok'); changed(); }, takeOut: u => { game.takeOut(u); cue('ok'); changed(); }, lock: (u, v) => { game.lock(u, v); cue('tap'); changed(); }, equipBest: () => { game.equipBest(); cue('up'); changed(); }, sell: u => { const r = game.sell(u); if (r.ok) { cue('cash'); fx.flyCash(6, null); } changed(); saveSoon(); },
    claim: what => { const n = $('ui').querySelector(what === 'goal' ? '.goal' : '.away'), b = n && n.getBoundingClientRect(), r = game.claim(what); if (!r.ok) return; fx.flyCash(what === 'goal' ? 7 : 12, b ? { x: b.left + b.width / 2, y: b.top + b.height / 2 } : null); cue('goal'); if (r.clovers) ui.say({ text: `+${r.clovers} Lucky Clover${r.clovers > 1 ? 's' : ''}`, pic: 'clover', tone: 'good' }); if (what === 'away') sheet(null); if (hero && M.mode === 'hub' && !hero.busy && !moving) hero.play('cheer', { loop: false, dur: 900 }); changed(); saveSoon(); },
    rebirth: () => rebirth(), set: (k, i) => { const o = {}; if (k === 'gentle') o.gentle = !view.look.gentle; else o[k] = i; game.setLook(o); changed(); look(); saveSoon(); }
  };
  const deny = (r, pic) => { cue('no'); if (r && r.why === 'cash') ui.say({ text: 'Not enough cash yet', pic: pic || 'cash', ms: 1100, key: 'no' }); };
  function look() { const L = game.view().look; hero.look({ skin: SKINS[L.skin] || SKINS[0], hair: HAIRS[L.hair] || HAIRS[0] }); stage.reduced = !!L.gentle || matchMedia('(prefers-reduced-motion: reduce)').matches; hero.arms(view.arms); }
  const settings = () => [{ id: 'gentle', pic: 'calm', name: 'Less shaking', on: view.look.gentle }, { id: 'hair', pic: 'star', name: 'Hair', pick: HAIRS, at: view.look.hair }, { id: 'skin', pic: 'arm', name: 'Skin', pick: SKINS, at: view.look.skin }];

  /* ================= the view on the rules ================= */
  let shut = null, openAt = null, liveSig = '', seen = { arms: 0 }, tease = 0;
  const changed = () => { view = game.view(); dirty = true; signs(); pets.sync(view); if (view.arms !== hero.armStage) hero.arms(view.arms); };
  function sheet(k) { if (k === (ui.state.sheet || null)) return; stage.renderer && ui.render(Object.assign(ui.fromView(view, { sheet: k }), k === 'settings' ? { settings: settings() } : null, { sheet: k })); keys.clear(); stick.x = stick.y = 0; if (!k) { if (openAt) { shut = openAt; openAt = null; yawTo = camYaw; stage.shot('follow', 520); } dirty = true; } else putAway(); }
  const goalAt = { pad: 'pad', trails: 'trail', slots: 'slots', upgrades: 'shop', portal: 'portal' };
  function hud(force) {
    if (!dirty && !force) return; dirty = false; view = game.view(); const p = ui.fromView(view, { cloverOn: M.clover }); p.strength = Math.max(0, view.strength - owed); const early = view.throws < 3; p.point = menu() || M.mode !== 'hub' ? null : view.goalReady ? 'goal' : early && view.goal && view.goal.at === 'lift' ? 'lift' : early && view.goal && view.goal.at === 'throw' && !reps.length ? 'throw' : null;
    if (ui.state.sheet === 'settings') p.settings = settings(); if (M.mode === 'hub') p.mode = 'hub'; if (M.mode !== 'hub' && M.mode !== 'buy') { delete p.goal; } ui.render(p);
  }
  function signs(force) { if (!view || !world.labels.gate || (M.hold && !force)) return; const n = view.nextBar, o = { income: view.income, slots: view.pen.slots, slotCost: view.pen.next, cash: view.cash, nextBar: n ? n.i : -1, gain: n ? n.perLift : 0, price: n ? n.cost : 0, best: view.best.h || '', portal: view.rebirth.ready || view.rebirths > 0 ? 1 : 0 }, s = [o.income, o.slots, o.slotCost, o.nextBar, o.gain, o.price, o.best, o.portal, n && view.cash >= n.cost, view.cash >= view.pen.next].join(); if (s === liveSig && !force) return; liveSig = s; world.setLive(o); }

  /* ================= one frame ================= */
  let moving = false, penCam = false, vel = null, air = false, vy = 0, stepD = 0, yawTo = null, camYaw = 0, landed = false, onPad = false, dwell = 0, told = {};
  function tick(dt) {
    clock += dt; sinceSave += dt; const ev = game.tick(dt); view = game.view(); if (ev) autoLift(ev); if (view.cash !== seen.cash || view.strength !== seen.str) { seen.cash = view.cash; seen.str = view.strength; dirty = true; signs(); } if (sinceSave > 15) { sinceSave = 0; saveSoon(); }
    if (M.mode === 'hub') walk(dt); else if (M.mode === 'meter') meter(dt); else { moving = false; } if (M.mode === 'throw') throwing(dt); stepSeq(dt); stepBar(dt); if (EGG.flight.on) EGG.flight.update(dt); if (EGG.hatch.on) EGG.hatch.update(dt);
    hero.update(dt); bars.update(dt); pets.update(dt, hero); if (M.mode === 'hub' || M.mode === 'buy') stage.view.target.copy(hero.group.position); if (yawTo !== null) { let e = (yawTo - stage.view.yaw) % PI2; if (e > Math.PI) e -= PI2; if (e < -Math.PI) e += PI2; stage.view.yaw += e * (1 - Math.exp(-dt * 5)); if (Math.abs(e) < .01) yawTo = null; }
    world.update(dt, hero.group.position); fx.update(dt); uiT += dt; if (uiT > .08) { uiT = 0; hud(); }
  }

  /* ---------- walking ---------- */
  const RUN = 16; vel = { x: 0, z: 0 };
  function walk(dt) {
    let x = stick.x, y = stick.y; if (keys.size) { x = (keys.has('r') ? 1 : 0) - (keys.has('l') ? 1 : 0); y = (keys.has('d') ? 1 : 0) - (keys.has('u') ? 1 : 0); const l = Math.hypot(x, y) || 1; x /= l; y /= l; } if (menu() || seq.length) x = y = 0; const m = Math.min(1, Math.hypot(x, y)), g = hero.group, p = g.position, yaw = stage.view.yaw; let tx = 0, tz = 0;
    if (m > .12) { const s = RUN * (m > .85 ? 1 : m), c = Math.cos(yaw), q = Math.sin(yaw); tx = (x * c + y * q) * s; tz = (-x * q + y * c) * s; if (!moving) { moving = true; walked(); } } else moving = false;
    const a = 1 - Math.exp(-dt * (air ? 4 : m > .12 ? 13 : 18)); vel.x += (tx - vel.x) * a; vel.z += (tz - vel.z) * a; const sp = Math.hypot(vel.x, vel.z); if (sp > .05) { p.x += vel.x * dt; p.z += vel.z * dt; if (world.collide(p, .95) && sp > 4) { /* slides along */ } }
    if (sp > .8) { let e = (Math.atan2(vel.x, vel.z) - g.rotation.y) % PI2; if (e > Math.PI) e -= PI2; if (e < -Math.PI) e += PI2; g.rotation.y += e * (1 - Math.exp(-dt * 13)); if (free > 0) free -= dt; else if (m > .3 && !keysLook) { const s = Math.sin(Math.atan2(vel.x, vel.z) - (yaw + Math.PI)); stage.view.yaw += s * dt * .95 * m; } }                 // the camera drifts round behind you
    if (stage.view.pitch !== null && m > .3 && free <= 0) { stage.view.pitch += (base() - stage.view.pitch) * (1 - Math.exp(-dt * 1.5)); if (Math.abs(stage.view.pitch - base()) < .005) stage.view.pitch = null; }
    const f = world.floorAt(p.x, p.z); landed = false; if (air) { vy -= 62 * dt; p.y += vy * dt; if (p.y <= f && vy < 0) { p.y = f; air = false; landed = true; const k = clamp(-vy / 30, 0, 1); vy = 0; fx.puffs(p.x, f, p.z, { n: 7, r: .9, size: .8 + k * .3 }); fx.ring(p.x, f, p.z, { r1: 2.6, c: 'dust', a: .6 }); cue('land', k); stage.kick(.5); } } else p.y += (f - p.y) * (1 - Math.exp(-dt * 24));
    hero.move(sp, { air: air ? (vy > 0 ? 1 : -1) : 0, land: landed }); if (!air && sp > 5) { stepD += sp * dt; if (stepD > EGG.hero.RUN_STRIDE / 2) { stepD = 0; cue('step', .9 + R() * .3); fx.step(p.x - vel.x * .03, p.z - vel.z * .03, sp / RUN); } }
    // the next thing you can have: white arrows lead to it
    const st = !reps.length && !menu() && view.next && world.stations[goalAt[view.next]]; world.setGoal(st ? { x: st.x, z: st.z, r: view.next === 'pad' ? 1.4 : 2.2, y: view.next === 'pad' ? 5.4 : 5, arrow: true } : null);
    if (!liftCam && !menu() && !openAt) { const q = world.PEN, inp = p.z < q.z1 - (penCam ? 7.5 : 10.5) && p.z > q.z0 && Math.abs(p.x) < q.x1; if (inp !== penCam) { penCam = inp; stage.shot(inp ? { base: 'pen', dist: stage.portrait ? 21 : 16, pitch: .86, lookY: 2 } : 'follow', 800); } }        // in the pen: look over the fence
    if (!menu()) near(dt, p); hero.lookAt(moving || reps.length ? null : pets.companion && pets.companion.near < 9 && clock % 9 < 4 ? pets.companion.mesh : null);
  }
  const keysLook = false;
  function near(dt, p) {
    const s = world.near(p.x, p.z), id = s && s.id; if (shut && id !== shut) shut = null; if (!id || id === 'gate') { onPad = false; dwell = 0; tease = Math.max(0, tease - dt); return; } if (air || shut === id) return;
    if (id === 'trail' || id === 'shop') { openAt = id; camYaw = stage.view.yaw; const S = s.stand; vel.x = vel.z = 0; void S; stage.shot({ base: 'shop', yaw: s.cam }, 520); sheet(id === 'trail' ? 'trails' : 'shop'); }
    else if (id === 'pad') { if (!view.nextBar) return; if (view.nextBar.can) buyBar(); else if (!onPad) { onPad = true; cue('no'); stage.kick(.4); ui.say({ text: `Need ${core.fmtCash(view.nextBar.cost)}`, sub: view.nextBar.name, pic: 'cash', ms: 1300, key: 'need' }); } }
    else if (id === 'slots') { if (view.pen.next === null) return; if (view.pen.open && view.cash >= view.pen.next) { dwell += dt; if (dwell > .45) { dwell = -.35; const r = game.buy('slots'); if (r.ok) { onPad = true; slotFx(); changed(); saveSoon(); } } } else if (!onPad) { onPad = true; cue('no'); ui.say(view.pen.open ? { text: `Need ${core.fmtCash(view.pen.next)}`, sub: 'One more pen slot', pic: 'paw', ms: 1300, key: 'need' } : { text: 'Fill your pen first', pic: 'paw', ms: 1300, key: 'need' }); } }
    else if (id === 'portal') { if (view.show.rebirth || view.rebirth.ready) { openAt = id; camYaw = stage.view.yaw; stage.shot({ base: 'shop', yaw: s.cam, dist: 20 }, 520); sheet('rebirth'); } else if (!onPad) { onPad = true; cue('no'); ui.say({ text: `Reach ${view.rebirth.name}`, sub: 'to wake the portal', pic: 'reborn', ms: 1800, key: 'need' }); } }
  }
  function slotFx() { cue('slot'); const s = world.stations.slots, q = s.top; fx.burst(q.x, 4, q.z + .6, { c: ['star', 'sparkle'], n: 14, speed: 6, up: 7, size: .7, col: ['#ffe86b', '#8cff5c', '#ffffff'] }); fx.number(q.x, 5.4, q.z + .6, '+1 SLOT', { col: '#c6ff5c', col2: '#5fe01e', size: 1.1 }); stage.punch(.05); }
  function jump() { if (M.mode !== 'hub' || air || menu() || seq.length) return; if (cur) stopLift(); putAway(); air = true; vy = 22.5; cue('jump'); const p = hero.group.position; fx.puffs(p.x, p.y, p.z, { n: 5, r: .6, size: .6 }); }

  /* ================= lifting: the rules pay at every tap, the hero shows it at the top of the curl ================= */
  const reps = []; let cur = null, owed = 0, hold = null, idle = 0, run = 0, megaOn = false, byHand = -9, barK = null, liftCam = false, sumT = 0;
  function lift() {
    if (M.mode !== 'hub' || menu() || seq.length || air) return; if (moving) { stick.x = stick.y = 0; } const r = game.tapLift(); if (!r) return; push(r);
  }
  function autoLift(e) { if (M.mode !== 'hub') return; if (moving || air || menu() || seq.length) { if (!menu() && M.mode === 'hub') { const p = hero.group.position; fx.number(p.x + (R() - .5) * 2, p.y + 5.6, p.z, '+' + core.fmt(e.gain), { size: .7, life: .7 }); } return; } push(e, true); }
  function push(r, auto) { if (!auto) byHand = clock; owed += r.gain; reps.push(r); dirty = true; if (!cur) curl(); else if (reps.length > 6) { const a = reps.shift(); reps[0].gain += a.gain; reps[0].mega = reps[0].mega || a.mega; } }
  function take() { const r = { gain: 0, mega: false, beat: 0 }; let n = 0; while (reps.length && n < 3) { const q = reps[0]; if (q.mega && n) break; reps.shift(); r.gain += q.gain; r.mega = q.mega; r.beat = q.beat; n++; if (q.mega) break; } return r; }
  function curl() {
    if (!reps.length || cur) return; const fresh = !hold; vel.x = vel.z = 0; if (fresh) { run = 0; hold = bars.hold(hero, bars.best(view.bar)); if (hold) { barK = { b: hold, k: 0, v: 0, s: hold.obj.scale.clone(), to: 1 }; } cue('ready'); }
    if (!liftCam && clock - byHand < 1) { liftCam = true; stage.shot('lift', 620); }                  // close up for your own lifts; Auto Lift keeps the wide view
    const r = take(), i = view.bar, k = i / 11, mega = r.mega, name = mega ? 'mega' : fresh || run === 0 ? 'lift' : 'pump', fast = reps.length > 1, p = hero.group.position, kind = hold ? hold.kind : 'chips', C = hero.CUE[name], len = EGG.hero.DUR[name], dur = name === 'pump' ? (fast ? 250 : 345) + k * 70 : name === 'lift' ? 560 + k * 140 : 1400, q = dur / len; run++; idle = 0; hold && bars.has(i) && hold.i !== i && (hold = bars.hold(hero, i));
    const cues = { [C.drive * q]: () => { cue(mega ? 'windup' : 'heave', i, k); }, [C.lock * q]: () => top(r, i, k, kind), [C.slam * q]: () => { cue('catch', kind, .7 + k * .8 + (mega ? .5 : 0)); hold && hold.impact(mega ? 1.1 : .55 + k * .4); fx.puffs(p.x, p.y, p.z, { n: mega ? 9 : 4 + k * 4, r: .8 + k * .8, size: .5 + k * .45, up: .8 }); stage.kick(.35 + k * .6 + (mega ? 1.2 : 0)); if (name === 'pump' && reps.length) { cur = null; curl(); } } };
    if (mega) { cues[C.flex * q] = () => { hero.face('cheer', 500); fx.sparkle(p.x, p.y + 5.6, p.z, { n: 10, r: 3, col: ['#ffe86b', '#ffffff'] }); }; }
    megaOn = mega; cur = hero.play(name, { dur, cues, fade: name === 'pump' ? 40 : 90, done: () => { cur = null; if (reps.length) curl(); else { hero.ready(true); idle = 0; } } });
  }
  function top(r, i, k, kind) {
    const p = hero.group.position, f = hero.group.rotation.y, x = p.x + Math.sin(f) * .9, z = p.z + Math.cos(f) * .9, y = p.y + 4.3, mega = r.mega; owed = Math.max(0, owed - r.gain); if (!reps.length) owed = 0; dirty = true; ui.bump('strength'); cue('top', r.beat - 1, i, mega); hero.freeze(mega ? 95 : 28 + k * 22); hold && hold.impact(mega ? .9 : .35);
    fx.hit(kind, x, y, z, mega ? 1.8 : .35 + k * .75); fx.sweat(p.x, p.y + 5, p.z, R() * PI2); const side = (run % 2 ? 1 : -1) * (2.3 + R() * .8), c = Math.cos(stage.view.yaw), s = Math.sin(stage.view.yaw); fx.number(p.x + c * side * (mega ? 1.9 : 1), p.y + (mega ? 4.6 : 5.3), p.z - s * side * (mega ? 1.9 : 1), '+' + core.fmt(r.gain), mega ? { col: '#fff3a0', col2: '#ff9a1a', size: 1.35, life: 1.25, up: 1.1, sub: 'MEGA' } : { size: (liftCam ? .7 : .66) + r.beat * .035 + k * .12, life: .68, dx: c * side * .8 });
    stage.kick(mega ? 3.2 : .5 + k * .9); if (mega) { stage.shake(.55); stage.punch(.13); fx.crack(p.x, p.z, 3.2 + k * 2, 1.8); fx.ring(p.x, p.y, p.z, { r1: 9, c: 'shock', life: .5 }); fx.ring(p.x, p.y, p.z, { r1: 6, c: 'dust', life: .6 }); fx.puffs(p.x, p.y, p.z, { n: 14, r: 1.8, size: 1.3 }); fx.burst(p.x, p.y, p.z, { c: ['clod', 'grass'], n: 9, speed: 8, up: 12, size: .8, floor: true }); pets.cheer(); saveSoon(); } else if (k > .3) stage.shake(.1 + k * .15);
  }
  function stopLift() { if (cur) { cur.stop(110); cur = null; } while (reps.length) reps.shift(); owed = 0; hero.busy = false; dirty = true; }
  function putAway() { if (cur) stopLift(); if (hold && barK && barK.to === 1) barK.to = 0; hero.ready(false); if (liftCam) { liftCam = false; penCam = false; if (M.mode === 'hub' && !openAt) stage.shot('follow', 620); } }
  const walked = () => { if (hold || cur) putAway(); };
  function stepBar(dt) {
    if (!barK) return; const b = barK; if (!b.b.obj.parent) { barK = null; hold = null; return; } b.v += (420 * (b.to - b.k) - 26 * b.v) * dt; b.k += b.v * dt; b.b.obj.scale.copy(b.s).multiplyScalar(Math.max(.001, b.k)); if (b.to === 0 && b.k < .12) { const q = new V3(); b.b.obj.getWorldPosition(q); fx.puffs(q.x, Math.max(0, q.y - .6), q.z, { n: 6, r: 1.1, size: .8, up: 2 }); bars.hold(hero, -1); hold = null; barK = null; run = 0; return; }
    if (b.to === 1 && !cur) { idle += dt; if (idle > 2.4 && M.mode === 'hub') putAway(); }
  }

  /* ================= little sequences: a list of [ms, function] ================= */
  let seq = [], seqT = 0; const play = L => { seq = L.slice().sort((a, b) => a[0] - b[0]); seqT = 0; stepSeq(0); }; function stepSeq(dt) { if (!seq.length) return; seqT += dt * 1000; while (seq.length && seqT >= seq[0][0]) seq.shift()[1](); }

  /* ---------- the next weight ---------- */
  function buyBar() {
    if (M.mode !== 'hub' || seq.length) return; const r = game.buy('bar'); if (!r.ok) return deny(r); stopLift(); if (hold) { bars.hold(hero, -1); hold = null; barK = null; } liftCam = false; penCam = false; M.mode = 'buy'; M.hold = true; pets.hide = true; world.setGoal(null); keys.clear(); stick.x = stick.y = 0; vel.x = vel.z = 0; hero.move(0); view = game.view(); dirty = true; saveSoon(); const i = view.bar, B = EGG.data.BARS[i], g = hero.group, pad = world.stations.pad, ring = world.stations.ring, c = (world.labels.bar.lines[0] || { runs: [{}] }).runs[0].c || '#ffd23a', kind = bars.LIST[i].kind;
    cue('buy'); fx.notes(pad.x, 1.2, pad.z, 7); fx.ring(pad.x, .4, pad.z, { r1: 4.4, col: '#ffe86b' }); bars.pop(); bars.show(ring.cam); const gx = pad.x - 8.6, gz = pad.z + 2.4, yaw0 = stage.view.yaw;
    play([[60, () => { stage.buy(430); world.labels.bar.hidden = world.labels.price.hidden = true; }], [430, () => { ui.slam({ text: B.name.toUpperCase(), sub: `+${core.fmt(view.perLift)} per lift`, style: 'bar', color: c, ms: 1350 }); const q = bars.onRing(); if (q) { const p = q.obj.position; fx.sparkle(p.x, p.y, p.z, { n: 22, r: 4, size: 1.1, delay: .9, col: ['#ffffff', c] }); fx.hit(kind, p.x, p.y, p.z, 1.6); } stage.punch(.1); }],
      [1750, () => { M.hold = false; bars.show(null); signs(true); const p = g.position; p.set(gx, 0, gz); g.rotation.y = .25; stage.view.target.copy(p); stage.shot({ base: 'liftfront', yaw: .42 }, 0); stage.snap(); hero.face('wow', 1200); bars.dropIn(i, { hero, onHit: (n, b) => { const q = b.obj.position; fx.impact(kind, q.x, 0, q.z, n === 1 ? 1.35 : .5); if (n === 1) fx.crack(q.x, q.z, 3.4, 2); stage.shake(n === 1 ? .8 : .25); stage.kick(n === 1 ? 4 : 1); cue('impact', kind, n === 1 ? 1.1 : .45); if (n === 1) hero.play('flinch', { quiet: true }); pets.cheer(); } }); cue('drop'); }],
      [2950, () => { hold = bars.hold(hero, i); if (hold) barK = { b: hold, k: 1, v: 0, s: hold.obj.scale.clone(), to: 1 }; hero.play('lift', { dur: 640, cues: { [hero.CUE.lift.lock * .914]: () => { cue('top', 4, i, false); fx.hit(kind, g.position.x, 4.4, g.position.z + .6, 1.4); stage.kick(1.4); hero.face('cheer', 900); fx.confetti(g.position.x, 6, g.position.z, 22); } }, done: () => hero.ready(true) }); }],
      [3850, () => { M.mode = 'hub'; pets.hide = false; idle = 0; yawTo = Math.abs(yaw0) < 1.2 ? yaw0 : 0; liftCam = false; stage.shot('follow', 700); shut = 'pad'; dirty = true; signs(true); }]]);
  }

  /* ---------- rebirth ---------- */
  function rebirth() {
    if (!view.rebirth.ready || M.mode !== 'hub') return; openAt = null; sheet(null); M.mode = 'rebirth'; M.hold = true; pets.hide = true; world.setGoal(null); putAway(); const g = hero.group, s = world.stations.portal, p = g.position, r = game.rebirth(); if (!r.ok) { M.mode = 'hub'; M.hold = false; return; } p.set(s.x, 0, s.z); g.rotation.y = s.cam; stage.view.target.copy(p); stage.shot({ base: 'hatch', yaw: s.cam, dist: 15, lookY: 4 }, 420); ui.render({ mode: 'off' }); cue('rebirth'); stage.dim(.4, 900, { x: p.x, z: p.z, r: 8, color: '#c07aff' }); hero.play('mega', { dur: 1700, hold: true, quiet: true }); hero.face('focus');
    const up = k => [200 + k * 170, () => { fx.ring(p.x, k * .7, p.z, { r0: 4.5, r1: .8, life: .5, col: ['#c07aff', '#ff9ff0', '#7ad4ff'][k % 3], add: .7 }); fx.sparkle(p.x, 1 + k * .6, p.z, { n: 6, r: 3, col: ['#ffd0ff', '#c9f0ff'] }); stage.shake(.08 + k * .02); }];
    play([...Array.from({ length: 8 }, (_, k) => up(k)), [1650, () => { stage.dim(1, 160); stage.punch(.2); stage.shake(1); stage.kick(4); fx.ring(p.x, 0, p.z, { r1: 14, c: 'shock', life: .6, col: '#ffd0ff' }); fx.confetti(p.x, 5, p.z, 60, 14); fx.puffs(p.x, 0, p.z, { n: 18, r: 2.4, size: 1.8 }); fx.emit({ c: 'rays', x: p.x, y: 4, z: p.z, s0: 6, s1: 26, life: 1.8, add: .8, spin: .7, col: '#ffd0ff' }); ui.slam({ text: `REBIRTH ${r.n}`, sub: `x${r.str} strength, x${r.cash} cash`, style: 'title/8', ms: 2100 }); hero.play('flex', { dur: 1300 }); }], [3500, () => { M.hold = false; M.mode = 'hub'; pets.hide = false; fx.puffs(p.x, 0, p.z, { n: 9 }); p.set(0, 0, 5); g.rotation.y = 0; stage.view.target.copy(p); fx.puffs(0, 0, 5, { n: 9 }); if (r.pet && view) { const o = game.view().bag.find(q => q.id === r.pet.id); if (o) { pets.arrive(o.uid, new V3(4, 0, 6)); ui.say({ text: r.pet.name, sub: 'A new rebirth pet!', pic: 'pet/' + r.pet.id, tone: 'good', ms: 2600 }); } } changed(); signs(true); shut = null; stage.view.yaw = 0; stage.shot('follow', 0); stage.snap(); save(); }]]);
  }

  /* ================= the throw ================= */
  let egg = null, freeEgg = null, mt = 0, mv = 0, mTick = 0, spot = null, thrown = null, tt = 0, results = null; const egg0 = () => { const v = new V3(); egg.getWorldPosition(v); return v; };
  const EGG_K = 1.12;
  function throwIt() {
    if (M.mode !== 'hub' || menu() || seq.length || air || !view.show.throw) return; const s = game.startThrow(); if (!s.ok) return; stopLift(); if (hold) { bars.hold(hero, -1); hold = null; barK = null; } liftCam = false; hero.ready(false); keys.clear(); stick.x = stick.y = 0; vel.x = vel.z = 0; hero.move(0); M.mode = 'meter'; pets.hide = true; penCam = false; M.clover = false; mt = 0; ui.hush(); world.setGoal(null);
    egg = EGG.assets.egg(s.title) || new T.Group(); freeEgg = hero.holdEgg(egg, { scale: EGG_K, y: 1.42, z: 1.12 }); hero.play('hold', { loop: true }); spot = { yaw: stage.meter(hero.group, 430).yaw }; hero.group.position.y = 0; stage.view.target.copy(hero.group.position); stage.view.pitch = null; egg.userData.k = 0; cue('ready'); const p = hero.group.position; fx.puffs(p.x, .1, p.z, { n: 6, r: .8, size: .7 }); dirty = true; hud(true); ui.render({ mode: 'meter', flight: null, dragon: null });
  }
  const SWEEP = .92;
  function meter(dt) { mt += dt; if (egg) { const k = egg.userData.k = Math.min(1, egg.userData.k + dt * 5); egg.scale.setScalar(EGG_K * (1 + Math.sin(k * Math.PI) * .22) * k); egg.rotation.z = Math.sin(clock * 3.1) * .045; } const q = (mt / SWEEP) % 2, t = q < 1 ? q : 2 - q; mv = t; const c = Math.floor(t * 12); if (c !== mTick) { mTick = c; cue('tick', t); } ui.tick({ meter: mv }); hero.move(0); }
  function cancel() { if (M.mode !== 'meter') return; game.cancelThrow(); const p = egg0(); fx.puffs(p.x, p.y, p.z, { n: 7, r: .7, size: .7 }); freeEgg(); egg.parent && egg.parent.parent && egg.parent.parent.remove(egg.parent); egg = null; back(); }
  function release() {
    if (M.mode !== 'meter' || mt < .22) return; thrown = game.resolveThrow(mv); if (!thrown) return; M.mode = 'throw'; tt = 0; results = null; cue('aim', thrown.grade); if (thrown.grade > 1) { ui.slam({ text: 'PERFECT!', style: 'title/9', ms: 430 }); stage.punch(.06); } else if (thrown.grade === 1) ui.say({ text: 'GREAT!', ms: 650, tone: 'good' }); fx.sparkle(egg0().x, egg0().y + .6, egg0().z, { n: thrown.grade * 9, r: 2.2, col: ['#fff6a0', '#8ff2ff'], delay: .1 });
    hero.play('throw', { cues: { [hero.CUE.throw.whip]: () => { cue('whip'); fx.puffs(hero.group.position.x, 0, hero.group.position.z, { n: 9, r: 1, size: .9 }); }, [hero.CUE.throw.release]: () => letGo() }, done: () => { if (M.mode !== 'hub') hero.play('watch', { loop: true }); } }); hero.face('focus'); dirty = true;
  }
  function throwing(dt) { tt += dt; jumpArc(); stage.view.target.y = hero.group.position.y * 1.15; if (tt > .16 && !thrown.off) { thrown.off = 1; ui.render({ mode: 'off' }); } }
  const jumpArc = () => { const a = .20, b = .45, c = .56, d = .84, t = tt, H = 2.9; hero.group.position.y = t < a ? 0 : t < b ? H * (1 - Math.pow(1 - (t - a) / (b - a), 2)) : t < c ? H : t < d ? H * (1 - Math.pow((t - c) / (d - c), 2)) : 0; if (t >= d && !thrown.down) { thrown.down = 1; const p = hero.group.position; fx.puffs(p.x, 0, p.z, { n: 9, r: 1, size: .9 }); cue('land', .6); } };
  function letGo() {
    const p = hero.group.position, r = thrown, h = new V3(); cue('throw'); hero.freeze(55); egg.getWorldPosition(h); const q = freeEgg(); q.remove(egg); q.parent && q.parent.remove(q); const list = []; for (let i = 0; i < r.eggs; i++) { const e = i ? EGG.assets.egg(r.title) || new T.Group() : egg; e.scale.setScalar(EGG_K); e.position.set(h.x, h.y + 1.2, h.z); e.rotation.set(0, 0, 0); stage.hub.add(e); list.push(e); } egg = null;
    stage.kick(5); stage.shake(.6); stage.punch(.12); fx.ring(p.x, 0, p.z, { r1: 7, c: 'dust', life: .5 }); fx.burst(h.x, h.y + 1, h.z, { c: 'streak', n: 14, speed: 5, up: 34, spread: 1.5, size: .9, mode: 2, stretch: 1.1, g: 0, life: .3, add: .5 }); fx.puffs(h.x, h.y + .6, h.z, { n: 9, r: 1.1, size: .8, up: 3 });
    const s = Math.sin(spot.yaw), c = Math.cos(spot.yaw), n = r.eggs, spots = list.map((e, i) => new V3(p.x + s * 3.2 + c * (2.4 + (i - (n - 1) / 2) * 3.6), 0, p.z + c * 3.2 - s * (2.4 + (i - (n - 1) / 2) * 3.6))); M.mode = 'flight'; const w = view.trail >= 0 ? EGG.data.TRAILS[view.trail] : null;
    EGG.flight.start({ throw: r, eggs: list, speed: 60, hero, spots, yaw: spot.yaw, trail: w && w.colors, boost: i => game.boost(i), dragonLuck: () => game.dragonLuck(), done: () => hatchNow(list, spots) }); thrown.arc = 1;
  }
  /* also used for an egg that was still in the air when the game was closed */
  function hatchNow(eggs, spots) {
    M.mode = 'hatch'; const L = results = game.hatch(); view = game.view(); if (!L.length) return back(); const p = hero.group.position; p.y = 0; if (!eggs) { spot = { yaw: 0 }; hero.group.rotation.y = .15; pets.hide = true; const n = L.length; eggs = L.map(() => EGG.assets.egg(0) || new T.Group()); spots = L.map((_, i) => new V3(p.x + 2.4 + (i - (n - 1) / 2) * 3.6, 0, p.z + 3.2)); eggs.forEach((e, i) => { e.scale.setScalar(EGG_K); e.position.copy(spots[i]); stage.hub.add(e); }); }
    hero.play('flinch', { quiet: true }); hero.face('wow', 1600); hero.lookAt(eggs[(eggs.length - 1) >> 1]); EGG.hatch.start({ list: L, eggs, spots, yaw: spot.yaw, hero, born: (i, v) => { pets.arrive(L[i].uid, v); }, done: () => after(L) }); save();
  }
  function after(L) {
    const r = thrown; thrown = null; back(); pets.sync(view); if (r) { if (r.newBest) score(r.h); if (r.newSection && r.section) ui.slam({ text: EGG.data.SECTIONS[r.section].name.toUpperCase(), sub: 'New place!', style: 'place', color: EGG.data.SECTIONS[r.section].hue, ms: 1700 }); else if (r.newBest && r.level) ui.say({ text: 'New best!', sub: core.fmtHeight(r.h), pic: 'trophy', tone: 'good' }); if (r.clovers) ui.say({ text: `+${r.clovers} Lucky Clover${r.clovers > 1 ? 's' : ''}`, pic: 'clover', tone: 'good' }); if (r.dragon && r.dragon.pay) { ui.say({ text: r.dragon.full, sub: '+' + core.fmtCash(r.dragon.pay), pic: 'dragon/' + r.dragon.key, tone: 'good' }); fx.flyCash(6, null); } }
    for (const q of L) if (q.cash) { const a = pets.list.find(z => z.uid === q.uid); fx.flyCash(4, a ? a.mesh.position.clone().setY(a.h) : null, { sound: false }); break; } hero.play('cheer', { loop: false, dur: 900 }); saveSoon();
  }
  function back() { M.mode = 'hub'; pets.hide = false; M.clover = false; hero.group.position.y = 0; if (!hero.busy || egg === null) { const a = hero.play('idle', { quiet: true, loop: false, dur: 60 }); void a; } stage.director(null, 0); stage.shot('follow', 650); const y = stage.view.yaw; void y; yawTo = 0; air = false; vy = 0; ui.render({ mode: 'hub', flight: null, dragon: null }); changed(); hud(true); }

  /* ================= named states for pictures ================= */
  M.dbg = { get game() { return game; }, get hero() { return hero; }, view: () => game.view(), step: d => tick(d), changed: () => changed(), hold: () => hold, buyBar, get reps() { return reps; }, get megaNow() { return !!cur && megaOn; } };
  M.shot = n => { if (n === 'shop' || n === 'trails' || n === 'index' || n === 'pets' || n === 'rebirth' || n === 'settings') { ON.open(n); return 900; } if (n === 'lift-lock') { lift(); return 300; } if (n === 'aim') { throwIt(); return 900; } return 600; };
  if (typeof document !== 'undefined') pointer0(); function pointer0() { if ($('c')) pointer(); } EGG.main = M;
})();
