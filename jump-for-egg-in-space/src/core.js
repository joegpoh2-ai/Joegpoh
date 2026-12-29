// EGG.core: the rules of the game. No DOM, no three.js, no timers: the caller passes the time in. Runs in node too.
//
//   const game = EGG.core.create(saveText, Date.now(), { rng })   saveText: string from storage (any version), '' for a new game
//   game.status                 'new' | 'loaded' | 'migrated' | 'repaired' | 'broken' (unreadable, started fresh: keep the old text)
//   game.tick(dt, onMat)        every frame. Pays pet income, runs auto lift. Returns null or { n, gain } when the hen lifted
//   game.tapLift(onMat)         -> { gain, mega, beat }           beat 1..10, the 10th lift is the MEGA one
//   game.startThrow(place)      -> { ok, place, expect }          null = as high as you can; 0..stops-1 = stay in that place
//   game.cancelThrow()          only before resolveThrow
//   game.resolveThrow(power)    -> { h, place, grade, newBest, newPlace, pickups: [{ kind, t, x }] }   power 0..1 from the bounce
//   game.pickup(i)              -> { kind, luck } or { kind, coins }, once for each pickup the player steers into
//   game.hatch()                -> { pet, isNew, stars, golden, bonus, paws, page, full, place, h }      full: play the long show
//   game.buy(key, i)            key: bar arm magnet luck slots auto trail    -> { ok, key, level, cost } or { ok: false, why: 'coins' | 'max' | 'owned' | 'locked' }
//   game.equip(i)               wear a trail you own (looks only, the best owned trail always gives the power)
//   game.rebirth()              -> { ok, n, pet, helmet, str, coin }
//   game.claim(what, place)     'goal' | 'page' (3 of 6 found on that page) | 'away'   -> { ok, coins }
//   game.setLook(look)          any of { skin, hair, gentle }
//   game.leave(now), game.resume(now)    pause and return: time away fills the coin pile
//   game.save(now)              -> string for storage
//   game.view()                 everything the menus need, see buildView(). The same object each time: read it, never change it
//
// Helpers without a game: fmt, fmtRate, fmtHeight, placeOf, heightPos, posHeight, skyY, grade, rng, migrate.
(function (root) {
  'use strict';
  const EGG = root.EGG = root.EGG || {};
  const D = EGG.data || require('./data.js');
  const { PLACES, RARITY, PETS, PER_PLACE, PLACE_PETS, BARS, UPGRADES, TRAILS, TRAILS_FROM, REBIRTH, GOALS, TUNE } = D;
  const VERSION = 3, TOP = PLACES.length - 1, BIG = 1e60, MAX_REBIRTH = 200;
  const KEYS = Object.keys(UPGRADES);
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const isObj = o => !!o && typeof o === 'object' && !Array.isArray(o);

  // ---------- Numbers as text ----------
  const SUF = ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi', 'Sx', 'Sp', 'Oc', 'No', 'Dc'];
  // Rounds down, so the screen never shows more than you have. 1234 -> 1.23K, 1500 -> 1.5K, 2000000 -> 2M
  function fmt(n) {
    if (!(n > 0)) return '0';
    if (n === Infinity) return '∞';
    if (n < 1e6) n = Math.floor(n + 1e-7); // 2999.99999999 is 3000 that went through a few sums
    if (n < 1000) return String(n);
    const i = Math.floor((Number(n).toExponential(15).split('e')[1]) / 3);
    if (i >= SUF.length) return n.toExponential(2).replace('e+', 'e');
    const v = n / Math.pow(1000, i), d = v < 10 ? 100 : v < 100 ? 10 : 1;
    const t = Math.floor(v * d * (1 + 1e-13)) / d;
    return t >= 1000 && i + 1 < SUF.length ? '1' + SUF[i + 1] : t + SUF[i];
  }
  const fmtRate = n => (n > 0 && n < 100 ? String(Math.floor(n * 10 + 1e-7) / 10) : fmt(n));
  // Metres, then kilometres from 10 km up: 1500 -> 1,500 m, 12000 -> 12 km, 8e5 -> 800 km, 2e11 -> 200M km
  function fmtHeight(h) {
    if (!(h > 0)) return '0 m';
    if (h < 1e4) return Math.floor(h).toLocaleString('en-US') + ' m';
    const km = h / 1000;
    return (km < 1e5 ? (km < 100 ? Math.floor(km * 10 + 1e-7) / 10 : Math.floor(km)).toLocaleString('en-US') : fmt(km)) + ' km';
  }

  // ---------- Heights ----------
  const NEW_H = PLACES.map(p => p.h);
  function indexIn(H, h) { let z = 0; while (z < H.length - 1 && h >= H[z + 1]) z++; return z; }
  const placeOf = h => indexIn(NEW_H, h);
  // Place number plus the part of the way to the next one: 0 = ground, 5.5 = half way through Low Orbit. Used for ladder and scenery.
  function posIn(H, h) {
    h = Math.max(0, h || 0);
    const z = indexIn(H, h), a = Math.log10(H[z] + 1);
    if (z === H.length - 1) return z + 1 - 1 / (1 + (Math.log10(h + 1) - a)); // the Edge never ends: creeps towards 12
    return z + clamp((Math.log10(h + 1) - a) / (Math.log10(H[z + 1] + 1) - a), 0, 0.999999);
  }
  const heightPos = h => posIn(NEW_H, h);
  function posHeight(p) {
    p = clamp(p, 0, TOP + 0.98);
    const z = Math.min(TOP, Math.floor(p)), f = p - z, a = Math.log10(NEW_H[z] + 1);
    const e = z === TOP ? a + f / (1 - f) : a + f * (Math.log10(NEW_H[z + 1] + 1) - a);
    const h = Math.pow(10, e) - 1;
    return z === TOP ? Math.max(NEW_H[z], h) : clamp(h, NEW_H[z], NEW_H[z + 1] * (1 - 1e-7));
  }
  const skyY = h => heightPos(h) * TUNE.unitsPerPlace;

  // ---------- Dice ----------
  function rng(seed) { // small repeatable random source for tests
    let s = seed | 0;
    return () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }
  const grade = p => (p >= TUNE.perfect.at ? 2 : p >= TUNE.great.at ? 1 : 0);
  function powerMult(p) {
    const k = grade(p);
    return k === 2 ? TUNE.perfect.mult : k === 1 ? TUNE.great.mult : TUNE.okLow + (1 - TUNE.okLow) * clamp(p, 0, 1) / TUNE.great.at;
  }

  // ---------- Save, version 3 ----------
  // pets: { id: stars }. paws: repeats per place since the last sure thing. gifts: pages whose half-way gift is taken.
  // best: highest throw ever. runBest: highest since the last rebirth. air: an egg that was thrown but not hatched yet.
  const fresh = now => ({
    v: VERSION, t: now, coins: 0, strength: 0, lifts: 0, best: 0, runBest: 0, throws: 0, perfect: 0, rebirths: 0,
    up: { bar: 0, arm: 0, magnet: 0, luck: 0, slots: 0, auto: 0 }, trail: 0, trails: [0],
    pets: {}, paws: PLACES.map(() => 0), gifts: [], goal: 0, aim: null, pile: 0, air: null,
    look: { skin: 0, hair: 0, gentle: false },
  });
  const num = (v, d) => (typeof v === 'number' && v >= 0 && v < Infinity ? Math.min(v, BIG) : d);
  const int = (v, lo, hi, d) => (typeof v === 'number' && isFinite(v) ? clamp(Math.floor(v), lo, hi) : d);
  const list = (a, ok) => (Array.isArray(a) ? [...new Set(a.filter(i => Number.isInteger(i) && ok(i)))] : []);

  // Reads a version 3 save field by field: anything odd falls back to a safe value, everything else is kept.
  function readV3(o, now) {
    const s = fresh(now);
    for (const k of ['t', 'coins', 'strength', 'best', 'runBest', 'pile']) s[k] = num(o[k], s[k]);
    for (const k of ['lifts', 'throws', 'perfect', 'rebirths']) s[k] = int(o[k], 0, 1e15, 0);
    s.rebirths = Math.min(s.rebirths, MAX_REBIRTH);
    s.runBest = Math.min(s.runBest, s.best);
    if (isObj(o.up)) for (const k of KEYS) s.up[k] = int(o.up[k], 0, UPGRADES[k].costs.length, 0);
    s.trails = [...new Set([0, ...list(o.trails, i => !!TRAILS[i])])].sort((a, b) => a - b);
    if (s.trails.includes(o.trail)) s.trail = o.trail;
    if (isObj(o.pets)) for (const k of Object.keys(o.pets)) if (/^\d{1,3}$/.test(k) && PETS[+k]) s.pets[+k] = int(o.pets[k], 0, TUNE.stars, 0);
    if (Array.isArray(o.paws)) s.paws = s.paws.map((_, i) => int(o.paws[i], 0, TUNE.paws, 0));
    s.gifts = list(o.gifts, i => !!PLACES[i]);
    s.goal = int(o.goal, 0, GOALS.length, 0);
    if (isObj(o.aim) && typeof o.aim.kind === 'string') s.aim = { kind: o.aim.kind, n: int(o.aim.n, 0, 1e6, 0), place: int(o.aim.place, 0, TOP, 0) };
    if (isObj(o.air) && PLACES[o.air.place]) s.air = { h: num(o.air.h, 1), place: o.air.place, luck: clamp(num(o.air.luck, 1), 1, TUNE.featherMax), np: !!o.air.np };
    if (isObj(o.look)) s.look = { skin: int(o.look.skin, 0, 99, 0), hair: int(o.look.hair, 0, 99, 0), gentle: !!o.look.gentle };
    return s;
  }

  // Versions 1 and 2 (the old game.js). Heights grew, so a best throw keeps its place and how far through it was, not its metres.
  const OLD_H = [0, 30, 150, 800, 4e3, 2e4, 1e5, 5e5, 2.5e6, 1.2e7, 6e7, 3e8];
  function oldHeight(h) {
    if (!(h > 0)) return 0;
    if (h >= OLD_H[TOP]) return NEW_H[TOP] * Math.min(h / OLD_H[TOP], 1e6);
    return Math.max(1, posHeight(posIn(OLD_H, h)));
  }
  function readOld(o, now) {
    const s = fresh(now), v1 = !(o.v >= 2);
    // Version 1 had 4 pets for each place, then the rebirth pets.
    const mapId = i => (!v1 ? i : i >= 48 ? PLACE_PETS + (i - 48) : Math.floor(i / 4) * PER_PLACE + (i % 4));
    s.t = num(o.t, now);
    s.lifts = int(o.curls, 0, 1e15, 0);
    for (const k of ['throws', 'perfect', 'rebirths']) s[k] = int(o[k], 0, 1e15, 0);
    s.rebirths = Math.min(s.rebirths, MAX_REBIRTH);
    const up = isObj(o.up) ? o.up : {};
    for (const [k, old] of [['bar', 'db'], ['arm', 'arm'], ['magnet', 'magnet'], ['luck', 'luck'], ['slots', 'slots'], ['auto', 'auto']])
      s.up[k] = int(up[old], 0, UPGRADES[k].costs.length, 0);
    s.trails = [...new Set([0, ...list(o.trails, i => !!TRAILS[i])])].sort((a, b) => a - b);
    if (s.trails.includes(o.trail)) s.trail = o.trail;
    // Every pet ever found counts as owned, also those the old 60-pet bag threw out. Extra copies become stars.
    const seen = a => (Array.isArray(a) ? a : []).filter(i => Number.isInteger(i) && i >= 0).map(mapId).filter(i => PETS[i]);
    const copies = {};
    for (const id of seen(o.inv)) copies[id] = (copies[id] || 0) + 1;
    for (const id of [...seen(o.dex), ...seen(o.inv)]) s.pets[id] = Math.min(TUNE.stars, Math.max(0, (copies[id] || 0) - 1));
    s.best = oldHeight(num(o.best, 0));
    // The next throw keeps its place too, but never beats the best one.
    const oldPred = num(o.strength, 0) * 2 * Math.pow(1.3, int(up.arm, 0, 15, 0));
    const cap = s.best > 0 ? s.best : NEW_H[2] - 1;
    s.strength = Math.min(oldHeight(oldPred), cap) / Math.pow(TUNE.armStep, s.up.arm);
    s.runBest = s.best > 0 ? Math.min(s.best, oldHeight(oldPred)) : 0;
    const next = UPGRADES.bar.costs[Math.min(s.up.bar, UPGRADES.bar.costs.length - 1)];
    s.coins = Math.min(num(o.coins, 0), 3 * next);
    for (let z = 0; z <= TOP; z++) if (pageCount(s, z) * 2 >= PER_PLACE) s.gifts.push(z); // no pile of old gifts
    return s;
  }
  const pageCount = (s, z) => { let n = 0; for (let r = 0; r < PER_PLACE; r++) if (z * PER_PLACE + r in s.pets) n++; return n; };

  function migrate(text, now) {
    now = num(now, 0);
    if (text == null || text === '') return { save: fresh(now), status: 'new' };
    let o = text;
    if (typeof text === 'string') { try { o = JSON.parse(text); } catch (e) { return { save: fresh(now), status: 'broken' }; } }
    if (!isObj(o)) return { save: fresh(now), status: 'broken' };
    const old = !(o.v >= 3), save = old ? readOld(o, now) : readV3(o, now);
    if (save.t > now) save.t = now; // a clock set back must not freeze or gift anything
    for (const p of PETS) if (p.need && save.rebirths >= p.need && !(p.id in save.pets)) save.pets[p.id] = 0;
    let status = old ? 'migrated' : 'loaded';
    if (!old) for (const k of ['coins', 'strength', 'best', 'pets', 'up', 'trails']) if (o[k] == null || typeof o[k] !== typeof save[k]) status = 'repaired';
    return { save, status };
  }

  // ---------- The game ----------
  function create(text, now, opt) {
    const dice = (opt && opt.rng) || Math.random;
    const { save: S, status } = migrate(text, now);
    let income = 0, team = [], pending = null, flight = null, autoAcc = 0, dirty = true, view = null, goalReady = false;

    // ----- Derived values -----
    const rowAt = (row, grow, n) => (n < row.length ? row[n] : row[row.length - 1] * Math.pow(grow, n - row.length + 1));
    const strMult = n => rowAt(REBIRTH.str, REBIRTH.strGrow, n);
    const coinRebirth = n => rowAt(REBIRTH.coin, REBIRTH.coinGrow, n);
    const has = id => id in S.pets;
    const golden = id => S.pets[id] >= TUNE.stars;
    const fullPages = () => { let n = 0; for (let z = 0; z <= TOP; z++) if (pageCount(S, z) === PER_PLACE) n++; return n; };
    const coinMult = () => Math.pow(TUNE.magnetStep, S.up.magnet) * coinRebirth(S.rebirths) * (1 + TUNE.pageFull * fullPages());
    const petIncome = id => PETS[id].inc * (1 + TUNE.starInc * (S.pets[id] || 0));
    const liftGain = () => BARS[S.up.bar].gain * strMult(S.rebirths) * TRAILS[S.trails[S.trails.length - 1]].mult;
    const armMult = () => Math.pow(TUNE.armStep, S.up.arm);
    const reach = () => Math.max(2, S.strength * armMult());
    const best = () => placeOf(S.best);
    const runTop = () => placeOf(S.runBest);
    const petCount = () => Object.keys(S.pets).length;
    const needHeight = n => { const z = REBIRTH.first + n; return z <= TOP ? NEW_H[z] : NEW_H[TOP] * Math.pow(REBIRTH.past, z - TOP); };
    const costOf = k => UPGRADES[k].costs[S.up[k]];
    const onSale = k => best() >= UPGRADES[k].from || S.up[k] > 0 || S.rebirths > 0;
    const trailsOpen = () => best() >= TRAILS_FROM || S.trails.length > 1;
    const nextTrail = () => { for (let i = 1; i < TRAILS.length; i++) if (!S.trails.includes(i)) return i; return -1; };
    const liftsPerSec = () => 3 * (1 + (TUNE.megaMult - 1) / TUNE.megaEvery) + S.up.auto * TUNE.autoRate; // a casual tapper, for estimates only

    function refresh() {
      team = Object.keys(S.pets).map(Number).sort((a, b) => petIncome(b) - petIncome(a) || a - b).slice(0, TUNE.slots + S.up.slots);
      const m = coinMult();
      income = team.reduce((sum, id) => sum + petIncome(id), 0) * m;
      changed();
    }
    function changed() { dirty = true; checkGoal(); }
    const earn = n => { S.coins = Math.min(BIG, S.coins + n); };

    // Chances for one place. A golden pet steps aside so the others get their turn, until all six are golden.
    function chances(z, luck) {
      const boost = (1 + TUNE.luckStep * S.up.luck) * (luck || 1);
      let w = RARITY.map((r, i) => (golden(z * PER_PLACE + i) ? 0 : r.w * Math.pow(boost, r.lp)));
      if (!w.some(x => x > 0)) w = RARITY.map(r => r.w * Math.pow(boost, r.lp));
      if (S.paws[z] >= TUNE.paws) { const only = w.map((x, i) => (has(z * PER_PLACE + i) ? 0 : x)); if (only.some(x => x > 0)) w = only; }
      const sum = w.reduce((a, b) => a + b, 0);
      return w.map(x => x / sum);
    }
    function roll(z, luck) {
      const w = chances(z, luck);
      let t = dice(), last = 0;
      for (let i = 0; i < PER_PLACE; i++) { if (w[i] > 0) { last = i; if ((t -= w[i]) < 0) break; } }
      return z * PER_PLACE + last;
    }

    // ----- Goals: the starter list, then the nearest thing worth doing -----
    const have = { lifts: () => S.lifts, throws: () => S.throws, bar: () => S.up.bar, arm: () => S.up.arm, slots: () => S.up.slots, auto: () => S.up.auto,
      place: () => best(), trails: () => S.trails.length, pets: () => petCount(), rebirths: () => S.rebirths };
    // The kinds of later goal: how far along, what to say, where to go. place: the stop the picker should offer.
    const later = {
      rebirth: a => ({ at: 'rocket', text: 'Do a rebirth', now: S.rebirths, need: a.n }),
      bar: a => ({ at: 'bars', text: `Get the ${BARS[a.n].name}`, now: S.up.bar, need: a.n, part: clamp(S.coins / (costOf('bar') || 1), 0, 1) }),
      climb: a => ({ at: 'nest', text: `Throw an egg ${fmtHeight(needHeight(a.n - 1))} high`, now: S.runBest >= needHeight(a.n - 1) || S.rebirths >= a.n ? 1 : 0, need: 1, part: clamp(heightPos(reach()) / heightPos(needHeight(a.n - 1)), 0, 1) }),
      place: a => ({ at: 'nest', text: `Reach ${PLACES[a.n].to}`, now: best(), need: a.n, part: heightPos(reach()) / a.n }),
      pets: a => ({ at: 'nest', text: `Find a new pet: ${PLACES[a.place].name}`, now: pageCount(S, a.place), need: a.n, place: a.place }),
      stars: a => ({ at: 'nest', text: `Turn ${PETS[a.n].name} golden`, now: S.pets[a.n] || 0, need: TUNE.stars, place: a.place }),
    };
    const goalNow = () => (S.goal < GOALS.length ? GOALS[S.goal] : null);
    function goalInfo() {
      const q = goalNow();
      if (q) return { text: q.text, at: q.at, now: Math.min(q.need[1], have[q.need[0]]()), need: q.need[1] };
      return S.aim ? later[S.aim.kind](S.aim) : null;
    }
    const goalPay = () => { const q = goalNow(); return q ? Math.max(q.pay, income * q.sec) : Math.max(100, income * TUNE.goalSec); };
    function pickAim() {
      const c = [], z0 = runTop();
      if (S.runBest >= needHeight(S.rebirths)) return { kind: 'rebirth', n: S.rebirths + 1 };
      if (S.up.bar < BARS.length - 1) {
        // Aim past the weights that are pocket money by now, as they are right after a rebirth.
        let n = S.up.bar + 1, sum = BARS[n].cost;
        while (n < BARS.length - 1 && sum + BARS[n + 1].cost <= S.coins + 30 * income) sum += BARS[++n].cost;
        c.push({ kind: 'bar', n, eta: income ? Math.max(0, sum - S.coins) / income : 1e9 });
      }
      // Upwards: the next new place, or the height that opens the next rebirth if that comes first.
      const need = needHeight(S.rebirths), up = best() < TOP && NEW_H[best() + 1] <= need ? NEW_H[best() + 1] : need;
      const known = best() === TOP || placeOf(up) <= best();
      c.push({ kind: known ? 'climb' : 'place', n: known ? S.rebirths + 1 : best() + 1,
        eta: 12 + Math.max(0, up / armMult() - S.strength) / (liftGain() * TUNE.matBonus * liftsPerSec()) });
      let near = Infinity, nearAt = 0, star = null, starEta = Infinity;
      for (let z = 0; z <= z0; z++) {
        const w = chances(z, 1); let miss = 0;
        for (let r = 0; r < PER_PLACE; r++) {
          const id = z * PER_PLACE + r;
          if (!has(id)) miss += w[r];
          else if (!golden(id) && w[r] > 0) { const e = 12 * (TUNE.stars - S.pets[id]) / w[r]; if (e < starEta) { starEta = e; star = id; } }
        }
        const e = miss > 0 ? 12 * Math.min(1 / miss, TUNE.paws + 1 - S.paws[z]) : Infinity;
        if (e <= near && e < Infinity) { near = e; nearAt = z; }
      }
      if (near < Infinity) c.push({ kind: 'pets', n: pageCount(S, nearAt) + 1, place: nearAt, eta: near });
      if (star != null) c.push({ kind: 'stars', n: star, place: Math.floor(star / PER_PLACE), eta: 3 * starEta }); // new pets first
      c.sort((a, b) => a.eta - b.eta);
      return { kind: c[0].kind, n: c[0].n, place: c[0].place || 0 };
    }
    function checkGoal() {
      if (S.goal >= GOALS.length && (!S.aim || !validAim(S.aim))) S.aim = pickAim();
      const q = goalInfo();
      goalReady = !!q && q.now >= q.need;
      // An open rebirth is always the nearest goal.
      if (!goalReady && !goalNow() && S.aim.kind !== 'rebirth' && S.runBest >= needHeight(S.rebirths)) S.aim = pickAim();
    }
    const validAim = a => Object.keys(later).includes(a.kind) && (a.kind === 'bar' ? !!BARS[a.n] : a.kind === 'place' ? !!PLACES[a.n] : a.kind === 'stars' ? a.n < PLACE_PETS && has(a.n) : a.kind !== 'pets' || a.n <= PER_PLACE);

    // ----- Actions -----
    function tick(dt, onMat) {
      dt = clamp(dt || 0, 0, 5);
      earn(income * dt);
      if (!S.up.auto) return null;
      autoAcc += S.up.auto * TUNE.autoRate * dt;
      if (autoAcc < 1) return null;
      const n = Math.floor(autoAcc), gain = n * liftGain() * (onMat ? TUNE.matBonus : 1);
      autoAcc -= n; S.strength = Math.min(BIG, S.strength + gain);
      return { n, gain };
    }
    function tapLift(onMat) {
      S.lifts++;
      const beat = (S.lifts - 1) % TUNE.megaEvery + 1, mega = beat === TUNE.megaEvery;
      const gain = liftGain() * (onMat ? TUNE.matBonus : 1) * (mega ? TUNE.megaMult : 1);
      S.strength = Math.min(BIG, S.strength + gain);
      if (S.goal === 0) changed();
      return { gain, mega, beat };
    }
    function startThrow(place) {
      if (S.air) return { ok: false, why: 'egg in the air' };
      const pick = Number.isInteger(place) ? place : null;
      if (pick !== null && (pick < 0 || pick > runTop() || S.throws === 0)) return { ok: false, why: 'not reached yet' };
      pending = { place: pick };
      return { ok: true, place: pick, expect: pick === null ? Math.max(runTop(), placeOf(reach())) : pick };
    }
    function cancelThrow() { pending = null; }
    function resolveThrow(power) {
      if (!pending) return null;
      power = clamp(power || 0, 0, 1);
      const pick = pending.place, k = grade(power);
      const wobble = 1 - TUNE.spread + 2 * TUNE.spread * dice();
      let h = Math.max(1, reach() * powerMult(power) * wobble);
      if (pick === null) {
        // Never lands below a place already reached in this run: a bad bounce costs height, not the place.
        const floor = NEW_H[runTop()];
        if (h < floor) h = floor * (1 + 0.05 * dice());
      } else { // a chosen place: the bounce decides how high inside it, and that is all
        const top = pick === TOP ? pick + 0.5 : pick + 0.9;
        h = Math.max(1, posHeight(pick + 0.05 + (top - pick - 0.05) * power * wobble / (1 + TUNE.spread)));
      }
      h = Math.round(h); pending = null;
      const place = pick === null ? placeOf(h) : pick, oldBest = S.best;
      const newPlace = S.throws > 0 ? place > best() : true;
      if (k === 2) S.perfect++;
      S.throws++;
      S.best = Math.max(S.best, h); S.runBest = Math.max(S.runBest, h);
      S.air = { h, place, luck: 1, np: newPlace };
      const pickups = [], span = (a) => a[0] + Math.floor(dice() * (a[1] - a[0] + 1));
      const nf = span(TUNE.feathers), nb = span(TUNE.bags), all = nf + nb;
      for (let i = 0; i < all; i++) pickups.push({ kind: 'feather', t: 0.12 + 0.8 * (i + 0.2 + 0.6 * dice()) / all, x: dice() * 2 - 1 });
      for (let i = 0; i < nb; i++) pickups[Math.floor((i + 0.5) * all / nb)].kind = 'coins';
      flight = { pickups, got: new Set() };
      changed();
      return { h, place, grade: k, newBest: h > oldBest, newPlace, pickups: pickups.map(p => ({ ...p })) };
    }
    // What a flying egg steers into. t: 0..1 of the climb, x: -1..1 across.
    function pickup(i) {
      if (!S.air || !flight || !flight.pickups[i] || flight.got.has(i)) return null;
      flight.got.add(i);
      if (flight.pickups[i].kind === 'feather') { S.air.luck = Math.min(TUNE.featherMax, S.air.luck + TUNE.featherLuck); return { kind: 'feather', luck: S.air.luck }; }
      const coins = Math.max(2, income * TUNE.bagSec); earn(coins);
      return { kind: 'coins', coins };
    }
    // A repeat adds a star. Once golden, all further repeats only pay a few coins.
    function addPet(id) {
      const isNew = !has(id), was = !isNew && golden(id);
      S.pets[id] = isNew ? 0 : Math.min(TUNE.stars, S.pets[id] + 1);
      return { isNew, justGolden: !was && golden(id), was };
    }
    function hatch() {
      if (!S.air) return null;
      const { h, place, luck, np } = S.air, id = roll(place, luck), before = pageCount(S, place);
      const a = addPet(id), sure = S.paws[place] >= TUNE.paws;
      const bonus = a.isNew ? petIncome(id) * coinMult() * TUNE.newPetSec : a.was ? income * TUNE.goldSec : 0;
      const after = pageCount(S, place);
      // Paw prints fill on repeats only, and are used up only by the promised new pet: luck never takes one away.
      if (after === PER_PLACE) S.paws[place] = 0;
      else if (a.isNew) { if (sure) S.paws[place] = 0; } else S.paws[place] = Math.min(TUNE.paws, S.paws[place] + 1);
      S.air = null; flight = null;
      earn(bonus); refresh();
      return { pet: PETS[id], isNew: a.isNew, stars: S.pets[id], golden: a.justGolden, bonus, paws: S.paws[place], place, h,
        page: !a.isNew ? null : after === PER_PLACE ? 'full' : before * 2 < PER_PLACE && after * 2 >= PER_PLACE ? 'half' : null,
        full: a.isNew || a.justGolden || np || S.throws <= TUNE.fullShows || PETS[id].r >= 3 };
    }
    function buy(key, i) {
      if (key === 'trail') {
        if (i === undefined) i = nextTrail();
        if (!TRAILS[i]) return { ok: false, why: 'max' };
        if (S.trails.includes(i)) return { ok: false, why: 'owned' };
        if (!trailsOpen()) return { ok: false, why: 'locked' };
        if (S.coins < TRAILS[i].cost) return { ok: false, why: 'coins' };
        S.coins -= TRAILS[i].cost;
        S.trails.push(i); S.trails.sort((a, b) => a - b); S.trail = i;
        changed();
        return { ok: true, key, level: i, cost: TRAILS[i].cost };
      }
      if (!KEYS.includes(key)) return { ok: false, why: 'unknown' };
      if (!onSale(key)) return { ok: false, why: 'locked' };
      const cost = costOf(key);
      if (cost === undefined) return { ok: false, why: 'max' };
      if (S.coins < cost) return { ok: false, why: 'coins' };
      S.coins -= cost; S.up[key]++;
      refresh();
      return { ok: true, key, level: S.up[key], cost };
    }
    function equip(i) {
      if (!S.trails.includes(i)) return { ok: false, why: 'not owned' };
      S.trail = i; changed();
      return { ok: true };
    }
    function rebirth() {
      if (S.air || pending) return { ok: false, why: 'egg in the air' };
      if (S.runBest < needHeight(S.rebirths)) return { ok: false, why: 'height' };
      S.rebirths++;
      S.coins = 0; S.strength = 0; S.runBest = 0; S.aim = null; autoAcc = 0;
      for (const k of KEYS) if (!UPGRADES[k].keep) S.up[k] = 0;
      for (const p of PETS) if (p.need && has(p.id)) S.pets[p.id] = Math.min(TUNE.stars, S.pets[p.id] + 1); // rebirth pets earn a star each time
      const gift = PETS.find(p => p.need === S.rebirths) || null;
      if (gift && !has(gift.id)) S.pets[gift.id] = 0;
      refresh();
      return { ok: true, n: S.rebirths, pet: gift, helmet: helmetOf(S.rebirths), str: strMult(S.rebirths), coin: coinRebirth(S.rebirths) };
    }
    const helmetOf = n => { let h = 0; for (const k of Object.keys(REBIRTH.helmets)) if (n >= +k) h = Math.max(h, +k); return h; };
    const giftOpen = z => !S.gifts.includes(z) && pageCount(S, z) * 2 >= PER_PLACE;
    // Three minutes of what this page's own pets earn, so an old page is a treat and a new one is a real push.
    const pageGift = z => { let sum = 0; for (let r = 0; r < PER_PLACE; r++) if (has(z * PER_PLACE + r)) sum += petIncome(z * PER_PLACE + r); return sum * coinMult() * TUNE.pageHalfSec; };
    function claim(what, place) {
      let coins = 0;
      if (what === 'away') { if (!(S.pile > 0)) return { ok: false }; coins = S.pile; S.pile = 0; }
      else if (what === 'page') { if (!PLACES[place] || !giftOpen(place)) return { ok: false }; coins = pageGift(place); S.gifts.push(place); }
      else {
        checkGoal();
        if (!goalReady) return { ok: false };
        coins = goalPay();
        if (S.goal < GOALS.length) S.goal++;
        S.aim = null;
      }
      earn(coins); changed();
      return { ok: true, coins };
    }
    function setLook(o) { for (const k in S.look) if (o && k in o) S.look[k] = k === 'gentle' ? !!o[k] : int(o[k], 0, 99, S.look[k]); changed(); }

    // ----- Time away -----
    function leave(now) { S.t = num(now, S.t); }
    function resume(now) {
      const gone = clamp((num(now, S.t) - S.t) / 1000, 0, 1e9);
      S.t = num(now, S.t);
      const cap = income * TUNE.awayCapSec, coins = Math.min(cap, gone * TUNE.awaySpeed * income);
      if (gone < 60) earn(coins); else S.pile = Math.max(S.pile, Math.min(cap, S.pile + coins)); // short breaks need no pile
      changed();
      return S.pile;
    }

    // ----- What the menus show -----
    function buildView() {
      const n = S.rebirths, need = needHeight(n), z1 = best(), nt = nextTrail();
      const row = k => ({ key: k, name: k === 'bar' && BARS[S.up.bar + 1] ? BARS[S.up.bar + 1].name : UPGRADES[k].name, line: UPGRADES[k].line, at: UPGRADES[k].at,
        level: S.up[k], max: UPGRADES[k].costs.length, cost: costOf(k) === undefined ? null : costOf(k), open: onSale(k), from: UPGRADES[k].from });
      const pages = PLACES.map((p, z) => ({ place: z, name: p.name, found: pageCount(S, z), total: PER_PLACE, seen: z <= z1, // seen: show silhouettes
        lamp: pageCount(S, z) === PER_PLACE, gold: [0, 1, 2, 3, 4, 5].filter(r => golden(z * PER_PLACE + r)).length,
        paws: S.paws[z], gift: giftOpen(z) ? pageGift(z) : 0, odds: chances(z, 1) }));
      const pets = PETS.map(p => ({ id: p.id, found: has(p.id), stars: S.pets[p.id] || 0, golden: golden(p.id), income: petIncome(p.id) * coinMult(), working: team.includes(p.id) }));
      return {
        save: S, status,
        coins: 0, strength: 0, reach: 0, expect: 0, income, // refreshed on every call
        perLift: liftGain(), bar: S.up.bar, trail: S.trail, trailMult: TRAILS[S.trails[S.trails.length - 1]].mult,
        best: S.best, bestPlace: z1, runPlace: runTop(), throws: S.throws, rebirths: n, arms: 0, helmet: helmetOf(n), petCount: petCount(),
        // The picker on the nest. Default is null (as high as you can); stops can be aimed at exactly.
        stops: S.throws ? pages.slice(0, runTop() + 1) : [],
        shop: KEYS.map(row), nextTrail: nt,
        trails: TRAILS.map((t, i) => ({ i, name: t.name, mult: t.mult, cost: t.cost, owned: S.trails.includes(i), worn: S.trail === i })),
        pets, pages, team, slots: TUNE.slots + S.up.slots,
        goal: goalInfo(), goalPay: goalPay(), goalReady,
        rebirth: { ready: S.runBest >= need && !S.air, need, // height to throw in this run
          place: Math.min(TOP, REBIRTH.first + n), part: clamp(heightPos(S.runBest) / heightPos(need), 0, 1),
          near: false, // true when strong enough: one good throw away
          next: n + 1, str: strMult(n), strNext: strMult(n + 1), coin: coinRebirth(n), coinNext: coinRebirth(n + 1),
          pet: PETS.find(p => p.need === n + 1) || null, helmet: REBIRTH.helmets[n + 1] || null,
          loses: ['coins', 'strength', ...KEYS.filter(k => !UPGRADES[k].keep)], keeps: ['pets', 'trails', ...KEYS.filter(k => UPGRADES[k].keep)] },
        // Buttons stay hidden until they are of use.
        show: { shop: S.throws > 0, trails: trailsOpen(), pets: petCount() > 1, picker: S.throws > 0 && z1 > 0, rebirth: n > 0 || runTop() >= REBIRTH.first - 1 },
        dots: null, pile: 0, air: false, allFound: petCount() === PETS.length, allGolden: petCount() === PETS.length && PETS.every(p => golden(p.id)),
        stats: { lifts: S.lifts, throws: S.throws, perfect: S.perfect },
      };
    }
    function getView() {
      if (dirty || !view) { view = buildView(); dirty = false; }
      const v = view;
      v.coins = S.coins; v.strength = S.strength; v.reach = reach(); v.expect = Math.max(runTop(), placeOf(v.reach)); v.arms = Math.min(4, Math.floor(heightPos(S.strength) / 2)); // arm size 0..4
      v.rebirth.near = S.runBest < v.rebirth.need && v.reach >= v.rebirth.need;
      v.pile = S.pile; v.air = !!S.air; v.stats.lifts = S.lifts;
      for (const r of v.shop) r.can = r.open && r.cost !== null && S.coins >= r.cost;
      for (const t of v.trails) t.can = !t.owned && v.show.trails && S.coins >= t.cost;
      if (!goalNow() && S.aim) v.goal = goalInfo(); // its bar moves with coins and strength
      v.dots = { shop: v.shop.filter(r => r.can).length, trails: v.trails.filter(t => t.can).length, pets: v.pages.filter(p => p.gift > 0).length, rebirth: v.rebirth.ready ? 1 : 0 };
      return v;
    }

    // Goals an older save has already passed are skipped quietly.
    if (status === 'migrated') while (S.goal < GOALS.length && have[GOALS[S.goal].need[0]]() >= GOALS[S.goal].need[1]) S.goal++;
    refresh();
    resume(num(now, S.t));

    return { status, tick, tapLift, startThrow, cancelThrow, resolveThrow, pickup, hatch, buy, equip, rebirth, claim, setLook, leave, resume, view: getView,
      save(t) { if (t !== undefined) S.t = num(t, S.t); return JSON.stringify(S); } };
  }

  EGG.core = { VERSION, SAVE_KEY: 'jump-for-egg-in-space-save-3', OLD_SAVE_KEY: 'jump-for-egg-in-space-save',
    create, migrate: (text, now) => migrate(text, now), rng, fmt, fmtRate, fmtHeight, placeOf, heightPos, posHeight, skyY, grade };
  if (typeof module !== 'undefined' && module.exports) module.exports = EGG.core;
})(typeof globalThis !== 'undefined' ? globalThis : this);
