// EGG.core: the rules of the game. No DOM, no three.js, no timers: the caller passes the time in. Runs in node too.
//
//   const game = EGG.core.create(saveText, Date.now(), { rng })   saveText: string from storage (any version), '' for a new game
//   game.status               'new' | 'loaded' | 'migrated' | 'repaired' | 'broken' (unreadable, started fresh: keep the old text)
//   game.tick(dt)             every frame. Pays pet cash, runs Auto Lift (not while a throw is on). Returns null or { n, gain, mega, beat } when it lifted
//   game.tapLift()            -> { gain, mega, beat }, null during a throw.   beat 1..10, the 10th lift is the MEGA one
//
// A throw, start to finish (works anywhere):
//   game.startThrow()         -> { ok, aim, eggs, expect, luck, title }     the meter starts. eggs 1..3. Uses the aim set with game.aim(level)
//   game.clover(on)           while the meter runs: use one Lucky Clover for this throw, or take it back -> { ok, on, left, luck, title }
//   game.cancelThrow()        only before resolveThrow; the clover is given back
//   game.resolveThrow(meter)  meter 0..1, 1 = top of the bar -> { level, section, tier, name, pos, h, grade 0 1 2 (2 = PERFECT), blitz: [levels it tears through],
//                               firsts: [levels reached for the first time ever, the landing one too], newLevel, newSection, newBest, clovers (won just now), eggs,
//                               clover (one was used), luck and title (as the egg leaves the hands: without the dragon),
//                               dragon: null | { i, key, name, finish 0..3, full 'Golden Frost Dragon', oneIn (of exactly this one), luck (finish counted), color, egg, body,
//                                 isNew (not in the dragon book yet), firstEver (first of its kind in any finish), pay (cash the book just paid) },
//                               boosts: [{ i, phase 'up' | 'down', at (seconds into that phase), life, x -1..1, y 0..1 from the bottom }], time: { up, dragon, down } }
//   game.boost(i)             one call for each 2x button tapped in time -> { ok, luck, title 0..9, name 'MEGA LUCKY', up (the title just changed) }
//   game.dragonLuck()         when the luck number under the dragon starts to climb -> { ok, was, luck, title, name, up }. Luck and title before that never give the dragon away
//   game.hatch()              -> list of 1 to 3, left to right: { uid, pet, finish 0..9, size (row of SIZES), name 'HUGE Gold Pebble Pup', r, rarity, oneIn, inc, capped, cash, isNew, better, sure,
//                               height, scale, kg, weight '640 t', newSize (first time you hatch this pet TEENY, Tiny, Big .. TITANIC),
//                               order: [pet ids to flick through as silhouettes, the real one last], stop (second it stops on), show (length of the whole show),
//                               hurry (a tap may shorten it), clovers (won for a finished index page), pageDone,
//                               sold: null | { n, cash, self } (the bag was full; self: the new pet itself went, because everything else is locked) }
//   An egg that was thrown but not hatched survives closing the game: view().air is then { level, eggs }, call hatch().
//
//   game.aim(level | null)    keep throwing to one level you have ever reached; null = as high as you can. An aimed throw always lands there and never counts as a new height.
//                             Clears itself when its last missing pet is found, and when nothing is missing there and a new level or the next rebirth is in reach
//   game.buy(key, i)          key: bar power cash luck slots auto double triple trail -> { ok, key, level, cost } or { ok: false, why: 'cash' 'max' 'owned' 'locked' }
//   game.wear(i)              wear a trail you own (looks only: the best trail you own always gives the power)
//   game.rebirth()            -> { ok, n, pet, str, cash }
//   game.claim(what)          'goal' | 'away' -> { ok, cash, clovers }
//   game.setLook(o)           any of { skin, hair, gentle, auto, multi }     auto: Auto Lift on or off. multi: Double and Triple Throw on or off
//
// My Pets. A pet is known by its uid (a number, new each time the game loads). The pen fills itself with the best pets.
//   game.putIn(uid)           always in the pen -> { ok }         game.takeOut(uid)   never in the pen
//   game.equipBest()          forget both, the best pets earn again
//   game.lock(uid, on)        a locked pet is never sold
//   game.sell(uid)            one pet, or game.sell() for every spare (not in the pen, not locked) -> { ok, n, cash }
//
//   game.leave(now), game.resume(now)    pause and return: time away fills a small pile of cash
// How big a pet is. Every pet in hatch(), view().bag and view().companion has, the same for as long as you own it:
//   size (row of SIZES, never in order of size: use SIZES[size].order), sizeName '' 'TEENY' .. 'TITANIC', height in park units (feet to top, the hero is 5.2), scale (height / a normal pet's 2.6),
//   kg, weight '12 g' '24 kg' '640 t'. Build the model to height and write weight as it is. petHeight(o), petKg(o), fmtWeight(kg) give the same for any { id, size, tall }.
//
//   game.save(now)            -> string for storage
//   game.view()               everything the menus need, see buildView(). The same object each time: read it, never change it
//
// The true chances: petOdds(level, luck), finishOdds(luck), sizeOdds(luck) -> lists that add up to 1. dragonOdds() -> chance of each dragon in one throw.
// Every '1 in N' counts only what is special: '1 in 12' for a Gold pet means Gold in any size. Text: fmt '4.16K', fmtCash '$4.16K', fmtRate '231' or '1.5', fmtPerSec '$231/s',
// fmtHeight '12 km', fmtWeight '640 t', fmtOneIn '1 in 4,000'. Also: levelOf, posOf, powerAt, heightAt, petName, dragonName, grade, titleOf, rng, migrate, setPower (only for tools/sim/tune.js).
// pos: place on the ladder of 36 levels, 0 = ground, 9.5 = half way through level 9. Move it smoothly in the flight and show fmtHeight(heightAt(pos)).
(function (root) {
  'use strict';
  const EGG = root.EGG = root.EGG || {};
  const D = EGG.data || require('./data.js');
  const { commonInc, SECTIONS, LEVELS, RARITY, TIERS, LUCK_POW, FINISHES, SIZES, TITLES, DRAGONS, DRAGON_FINISHES, CLOVER, PETS, SKY_PETS, BARS, UPGRADES, TRAILS, TRAIL_ORDER, REBIRTH, GOALS, TUNE, LY } = D;
  const VERSION = 4, TOP = LEVELS.length - 1, BIG = 1e60, MAX_REBIRTH = 200;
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
  const fmtCash = n => '$' + fmt(n);
  const fmtRate = n => (n > 0 && n < 10 ? String(Math.floor(n * 10 + 1e-7) / 10) : fmt(n)), fmtPerSec = n => '$' + fmtRate(n) + '/s';
  const whole = n => Math.floor(n + 1e-7).toLocaleString('en-US');
  // 150 -> 150 m, 12000 -> 12 km, 5.5e10 -> 55M km, 2.6e4 light years -> 26,000 light years
  function fmtHeight(h) {
    if (!(h > 0)) return '0 m';
    if (h < 1e4) return whole(h) + ' m';
    if (h < 1e9) return whole(h / 1000) + ' km';
    if (h < 0.1 * LY) return fmt(h / 1000) + ' km';
    const y = h / LY;
    return (y < 10 ? Math.floor(y * 10 + 1e-7) / 10 : y < 1e6 ? whole(Number(y.toPrecision(3))) : fmt(y)) + ' light years';
  }
  // 1.47 -> 1 in 1.4, 199.6 -> 1 in 200, 20833 -> 1 in 20,800. Nothing for a pet that is not a matter of luck
  const fmtOneIn = n => (!(n > 0) ? '' : '1 in ' + (n < 5 ? Math.floor(n * 10 + 1e-7) / 10 : n < 1e6 ? Math.round(Number((+n).toPrecision(3))).toLocaleString('en-US') : fmt(n)));

  // 0.0118 -> 11.8 g... shown with at most three digits: 0.3 g, 12 g, 2.4 kg, 238 kg, 640 t, 8,140 t
  function fmtWeight(kg) {
    if (!(kg > 0)) return '0 g';
    const digits = n => (n < 1 ? Number(n.toPrecision(1)) : n < 10 ? Math.round(n * 10) / 10 : Number(n.toPrecision(3)));
    for (const [unit, k] of [['g', 1000], ['kg', 1]]) if (digits(kg * k) < 1000) return digits(kg * k) + ' ' + unit;
    const t = digits(kg / 1000); return (t < 1e6 ? t.toLocaleString('en-US') : fmt(t)) + ' t';
  }

  // ---------- Power, ladder and height ----------
  const P = LEVELS.map(l => l.power), M = LEVELS.map(l => l.m);
  function levelOf(p) { let i = 0; while (i < TOP && p >= P[i + 1]) i++; return i; }
  const ease = 60; // softens the start of the logarithm on the ground level
  function posOf(p) {
    p = Math.max(0, p || 0);
    const i = levelOf(p), a = Math.log(P[i] + ease);
    if (i === TOP) return TOP + 1 - 1 / (1 + Math.log10(p / P[TOP])); // the last level never ends: creeps towards 36
    return i + clamp((Math.log(p + ease) - a) / (Math.log(P[i + 1] + ease) - a), 0, 0.999999);
  }
  function powerAt(pos) {
    pos = clamp(pos || 0, 0, TOP + 0.98);
    const i = Math.min(TOP, Math.floor(pos)), f = pos - i;
    if (i === TOP) return P[TOP] * Math.pow(10, f / (1 - f));
    const a = Math.log(P[i] + ease);
    return clamp(Math.exp(a + f * (Math.log(P[i + 1] + ease) - a)) - ease, P[i], P[i + 1] * (1 - 1e-9));
  }
  function heightAt(pos) { // metres, for show: the rules only use power
    pos = clamp(pos || 0, 0, TOP + 0.98);
    const i = Math.min(TOP, Math.floor(pos)), f = pos - i;
    if (i === TOP) return M[TOP] * Math.pow(10, 0.3 * f / (1 - f));
    return i === 0 ? M[1] * f : M[i] * Math.pow(M[i + 1] / M[i], f);
  }

  // ---------- Dice ----------
  function rng(seed) { // small repeatable random source for tests
    let s = seed | 0;
    return () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }
  const grade = m => (m >= TUNE.perfect.at ? 2 : m >= TUNE.great.at ? 1 : 0);
  function meterMult(m) {
    const k = grade(m);
    return k === 2 ? TUNE.perfect.mult : k === 1 ? TUNE.great.mult : TUNE.meterLow + (1 - TUNE.meterLow) * clamp(m, 0, 1) / TUNE.great.at;
  }
  // Chances of the four pets of a level. Luck lifts the rare ones, the rarest the most.
  const share = w => { const sum = w.reduce((a, b) => a + b, 0); return w.map(x => x / sum); };
  const petOdds = (level, luck) => share(TIERS[LEVELS[level].tier].p.map((p, k) => p * Math.pow(Math.max(1, luck || 1), LUCK_POW[k])));
  // Finishes and sizes: row 0 is the plain one and gets what the others leave. With luck every other row grows by luck ^ pow.
  function specialOdds(rows, luck) {
    const L = Math.max(1, luck || 1), plain = 1 - rows.reduce((n, f) => n + (f.oneIn ? 1 / f.oneIn : 0), 0);
    return share(rows.map(f => (f.oneIn ? Math.pow(L, f.pow || 0) / f.oneIn : plain)));
  }
  const finishOdds = luck => specialOdds(FINISHES, luck), sizeOdds = luck => specialOdds(SIZES, luck), dragonFinishOdds = specialOdds(DRAGON_FINISHES, 1);
  const dragonOdds = () => DRAGONS.map(d => 1 / d.oneIn);
  const titleOf = luck => { let t = 0; while (t + 1 < TITLES.length && luck >= TITLES[t + 1].at * (1 - 1e-9)) t++; return t; };
  function draw(w, dice) { let t = dice() * w.reduce((a, b) => a + b, 0), last = 0; for (let i = 0; i < w.length; i++) if (w[i] > 0) { last = i; if ((t -= w[i]) < 0) break; } return last; }

  // ---------- A pet in the bag ----------
  // { id, finish, size, tall, lock, choice }   tall: 1..127, how tall it is for its size, 64 is the middle. choice: 0 the game decides, 1 always in the pen, 2 never. Saved as one number.
  const fullInc = o => PETS[o.id].inc * FINISHES[o.finish].x * SIZES[o.size].x;
  // Chance of this pet, this finish and this size from one plain egg that lands on its level. Rebirth pets are not a matter of luck: 0.
  const oneInOf = o => PETS[o.id].oneIn * (FINISHES[o.finish].oneIn || 1) * (SIZES[o.size].oneIn || 1);
  const petName = o => [SIZES[o.size].name, FINISHES[o.finish].name, PETS[o.id].name].filter(Boolean).join(' ');
  const dragonOneIn = (d, f) => DRAGONS[d].oneIn * (DRAGON_FINISHES[f].oneIn || 1), dragonLuckOf = (d, f) => DRAGONS[d].luck * DRAGON_FINISHES[f].luck;
  const dragonName = (d, f) => (DRAGON_FINISHES[f || 0].name + ' ' + DRAGONS[d].name).trim();
  const TALL = 127, tallDice = dice => 1 + Math.min(TALL - 1, Math.floor(dice() * TALL)), tallFor = (id, n) => 1 + (id * 73 + n * 41 + 17) % TALL; // tallFor: for pets that never rolled one (older saves, rebirth pets)
  const petTall = o => 1 + TUNE.heightSpread * ((o.tall || 64) - 64) / 63;
  const petHeight = o => SIZES[o.size || 0].h * PETS[o.id].natural * petTall(o);
  const petKg = o => PETS[o.id].kg * Math.pow(SIZES[o.size || 0].h / SIZES[0].h * petTall(o), TUNE.weightPow);
  const measure = o => { const height = petHeight(o), kg = petKg(o); return { sizeName: SIZES[o.size].name, height, scale: height / SIZES[0].h, kg, weight: fmtWeight(kg) }; };
  // Bits from the right: 8 id, 4 finish, 2 size, 1 lock, 2 choice (as in the first version 4 saves), then 2 more for the size and 7 for tall.
  const pack = o => o.id + 256 * (o.finish + 16 * ((o.size & 3) + 4 * ((o.lock ? 1 : 0) + 2 * (o.choice + 4 * ((o.size >> 2) + 4 * (o.tall || 0))))));
  function unpack(n) {
    if (!Number.isInteger(n) || n < 0 || n >= 1 << 26) return null;
    const o = { id: n & 255, finish: n >> 8 & 15, size: n >> 12 & 3 | (n >> 17 & 3) << 2, tall: n >> 19 & 127, lock: !!(n >> 14 & 1), choice: (n >> 15 & 3) % 3 };
    return PETS[o.id] && FINISHES[o.finish] && SIZES[o.size] ? o : null;
  }
  // The index remembers for every pet which finishes and sizes were ever hatched: bit f for finish f (bit 0: found at all), bit 16 + s for size s.
  const mark = (dex, id, finish, size) => { dex[id] |= 1 | 1 << finish | (size ? 1 << 16 + size : 0); };
  const hadSize = (x, k) => (k ? !!(x >> 16 + k & 1) : !!x);
  const bestFinish = x => 31 - Math.clz32(x & 0xFFFF), bestSizeX = x => SIZES.reduce((b, z, k) => (hadSize(x, k) ? Math.max(b, z.x) : b), 1);
  const bits = x => { let n = 0; for (; x; x &= x - 1) n++; return n; };

  // ---------- Save, version 4 ----------
  // best and run: highest throw ever and since the last rebirth, in throw power. dry: throws in a row at a level without anything new.
  const fresh = now => ({
    v: VERSION, t: now, cash: 0, strength: 0, lifts: 0, throws: 0, perfect: 0, rebirths: 0, best: 0, run: 0,
    up: KEYS.reduce((o, k) => { o[k] = 0; return o; }, {}), trail: -1, trails: [], bag: [], dex: PETS.map(() => 0), dry: LEVELS.map(() => 0),
    topBar: 0, clovers: 0, met: DRAGONS.map(() => 0), pages: [], goal: 0, next: null, aim: null, pile: 0, air: null,
    look: { skin: 0, hair: 0, gentle: false, auto: true, multi: true },
  });
  const num = (v, d) => (typeof v === 'number' && v >= 0 && v < Infinity ? Math.min(v, BIG) : d);
  const int = (v, lo, hi, d) => (typeof v === 'number' && isFinite(v) ? clamp(Math.floor(v), lo, hi) : d);
  const list = (a, ok) => (Array.isArray(a) ? [...new Set(a.filter(i => Number.isInteger(i) && ok(i)))] : []);
  const pageDone = (dex, z) => SECTIONS[z].levels.every(l => LEVELS[l].pets.every(id => dex[id]));

  // Reads a version 4 save field by field: anything odd falls back to a safe value, everything else is kept.
  function readV4(o, now) {
    const s = fresh(now);
    for (const k of ['t', 'cash', 'strength', 'best', 'run', 'pile']) s[k] = num(o[k], s[k]);
    for (const k of ['lifts', 'throws', 'perfect', 'clovers']) s[k] = int(o[k], 0, 1e15, 0);
    s.rebirths = int(o.rebirths, 0, MAX_REBIRTH, 0);
    s.run = Math.min(s.run, s.best);
    if (isObj(o.up)) for (const k of KEYS) s.up[k] = int(o.up[k], 0, UPGRADES[k].costs.length, 0);
    s.topBar = Math.max(s.up.bar, int(o.topBar, 0, BARS.length - 1, 0));
    s.trails = list(o.trails, i => !!TRAILS[i]).sort((a, b) => a - b);
    s.trail = s.trails.includes(o.trail) ? o.trail : bestTrail(s.trails);
    // Four letters a pet, and one more in dex2 for the sizes added later. One letter a dragon.
    if (typeof o.dex === 'string') s.dex = s.dex.map((_, i) => { const n = parseInt(o.dex.slice(4 * i, 4 * i + 4), 36); return n > 0 && n < 1 << 20 ? n | 1 | (typeof o.dex2 === 'string' ? (parseInt(o.dex2[i] || '0', 36) || 0) << 20 : 0) & (1 << 16 + SIZES.length) - 1 : 0; });
    if (typeof o.met === 'string') s.met = s.met.map((_, i) => (parseInt(o.met[i] || '0', 36) || 0) & (1 << DRAGON_FINISHES.length) - 1);
    if (Array.isArray(o.bag)) s.bag = o.bag.map(unpack).filter(Boolean).slice(0, TUNE.bag + 10); // rebirth pets may overfill it
    s.bag.forEach(b => mark(s.dex, b.id, b.finish, b.size));
    if (typeof o.dry === 'string') s.dry = s.dry.map((_, i) => int(+o.dry[i], 0, TUNE.dry, 0));
    s.pages = list(o.pages, i => !!SECTIONS[i]).sort((a, b) => a - b);
    s.goal = int(o.goal, 0, GOALS.length, 0);
    if (isObj(o.next) && typeof o.next.kind === 'string') s.next = { kind: o.next.kind, n: int(o.next.n, 0, 1e6, 0), level: int(o.next.level, 0, TOP, 0) };
    if (LEVELS[o.aim] && o.aim <= levelOf(s.best)) s.aim = o.aim;
    if (isObj(o.air) && LEVELS[o.air.level]) s.air = { level: o.air.level, eggs: int(o.air.eggs, 1, 3, 1), luck: clamp(num(o.air.luck, 1), 1, 1e6), taps: int(o.air.taps, 0, 9, 0) };
    if (isObj(o.look)) s.look = readLook(o.look);
    return s;
  }
  const bestTrail = a => a.reduce((b, i) => (b < 0 || TRAILS[i].mult > TRAILS[b].mult ? i : b), -1);
  const readLook = o => ({ skin: int(o.skin, 0, 99, 0), hair: int(o.hair, 0, 99, 0), gentle: !!o.gentle, auto: o.auto !== false, multi: o.multi !== false });

  // ----- Older saves. Their 12 places became 36 levels: a best throw keeps its place in the sky, never its number -----
  // First level of each old place (Backyard and Treetops share Big City, Cloud Nine and Jet Stream share Clouds) and how many levels it covers.
  const OLD_AT = [0, 1.5, 3, 4.5, 6, 9, 12, 15, 21, 24, 27, 33], OLD_SPAN = [1.5, 1.5, 1.5, 1.5, 3, 3, 3, 3, 3, 3, 3, 3];
  const V2_H = [0, 30, 150, 800, 4e3, 2e4, 1e5, 5e5, 2.5e6, 1.2e7, 6e7, 3e8];                // heights of the old game.js
  const V3_H = [0, 100, 1500, 12e3, 1e5, 8e5, 6.5e6, 5e7, 4e8, 3.2e9, 2.5e10, 2e11];       // heights of save version 3
  function oldPower(H, h) {
    if (!(h > 0)) return 0;
    let z = 0; while (z < 11 && h >= H[z + 1]) z++;
    const a = Math.log10(H[z] + 1), f = z === 11 ? 1 - 1 / (1 + Math.log10(h / H[z])) : (Math.log10(h + 1) - a) / (Math.log10(H[z + 1] + 1) - a);
    return Math.max(1, powerAt(Math.min(OLD_AT[z] + OLD_SPAN[z] * clamp(f, 0, z === 11 ? 0.99 : 0.9999), TOP + 0.97)));
  }
  // What versions 1, 2 and 3 have in common, once their names are lined up.
  function convert(o, now, H, pred, copies) {
    const s = fresh(now), up = isObj(o.up) ? o.up : {};
    s.t = num(o.t, now);
    for (const k of ['throws', 'perfect']) s[k] = int(o[k], 0, 1e15, 0);
    s.rebirths = int(o.rebirths, 0, MAX_REBIRTH, 0);
    for (const [k, old] of [['bar', up.bar], ['power', up.arm], ['cash', up.magnet], ['luck', up.luck]]) s.up[k] = int(old, 0, UPGRADES[k].costs.length, 0);
    s.up.slots = Math.max(0, int(up.slots, 0, 7, 0) + 3 - TUNE.slots); // the pen used to start with 3 places
    s.up.auto = int(up.auto, 0, 1, 0);
    s.trails = [...new Set([0, ...list(o.trails, i => !!TRAILS[i])])].sort((a, b) => a - b);
    s.trail = s.trails.includes(o.trail) ? o.trail : 0;
    s.best = oldPower(H, num(o.best, 0));
    // The next throw keeps its place too, but never beats the best one.
    const reach = s.best > 0 ? Math.min(oldPower(H, pred), s.best) : Math.min(oldPower(H, pred), P[1]);
    s.strength = reach / Math.pow(TUNE.powerStep, s.up.power);
    s.run = s.best > 0 ? reach : 0;
    s.cash = Math.min(num(o.coins, 0), 3 * UPGRADES.bar.costs[Math.min(s.up.bar, UPGRADES.bar.costs.length - 1)]);
    for (const id of Object.keys(copies)) mark(s.dex, +id, copies[id].gold ? 1 : 0, 0);
    // One of every kind first, then the extra copies, best first, until the bag is full.
    const all = Object.keys(copies).map(id => ({ id: +id, finish: copies[id].gold ? 1 : 0, size: 0, lock: false, choice: 0 })), more = [];
    for (const id of Object.keys(copies)) for (let i = 1; i < copies[id].n; i++) more.push({ id: +id, finish: 0, size: 0, lock: false, choice: 0 });
    s.bag = all.concat(more.sort((a, b) => fullInc(b) - fullInc(a))).slice(0, TUNE.bag);
    return s;
  }
  // Version 3 kept one pet of each kind with up to 5 stars. Three stars or more become a Gold one.
  function readV3(o, now) {
    const copies = {};
    if (isObj(o.pets)) for (const k of Object.keys(o.pets)) if (/^\d{1,2}$/.test(k) && +k < 78) copies[+k] = { n: 1, gold: o.pets[k] >= 3 };
    const s = convert(o, now, V3_H, num(o.strength, 0) * Math.pow(1.3, int(isObj(o.up) ? o.up.arm : 0, 0, 12, 0)), copies);
    s.lifts = int(o.lifts, 0, 1e15, 0);
    if (num(o.runBest, 0) > 0) s.run = Math.max(s.run, Math.min(s.best, oldPower(V3_H, num(o.runBest, 0)))); // since the last rebirth
    if (isObj(o.look)) s.look = readLook(o.look);
    if (isObj(o.air) && Number.isInteger(o.air.place) && o.air.place >= 0 && o.air.place < 12) s.air = { level: Math.floor(OLD_AT[o.air.place]), eggs: 1, luck: 1, taps: 0 };
    return s;
  }
  // Versions 1 and 2 (the old game.js) kept a list of pets, and dex: every kind ever found.
  function readV12(o, now) {
    const v1 = !(o.v >= 2), copies = {};
    const mapId = i => (!v1 ? i : i >= 48 ? 72 + (i - 48) : Math.floor(i / 4) * 6 + (i % 4)); // version 1 had 4 pets for each place, then the rebirth pets
    const seen = a => (Array.isArray(a) ? a : []).filter(i => Number.isInteger(i) && i >= 0).map(mapId).filter(i => i < 78);
    for (const id of seen(o.inv)) (copies[id] = copies[id] || { n: 0 }).n++;
    for (const id of seen(o.dex)) if (!copies[id]) copies[id] = { n: 1 };
    const s = convert(o, now, V2_H, num(o.strength, 0) * 2 * Math.pow(1.3, int(isObj(o.up) ? o.up.arm : 0, 0, 15, 0)), copies);
    if (isObj(o.up)) s.up.bar = int(o.up.db, 0, BARS.length - 1, 0);
    s.cash = Math.min(num(o.coins, 0), 3 * UPGRADES.bar.costs[Math.min(s.up.bar, UPGRADES.bar.costs.length - 1)]);
    s.lifts = int(o.curls, 0, 1e15, 0);
    return s;
  }

  function migrate(text, now) {
    now = num(now, 0);
    if (text == null || text === '') return { save: fresh(now), status: 'new' };
    let o = text;
    if (typeof text === 'string') { try { o = JSON.parse(text); } catch (e) { return { save: fresh(now), status: 'broken' }; } }
    if (!isObj(o)) return { save: fresh(now), status: 'broken' };
    const old = !(o.v >= 4), save = !old ? readV4(o, now) : o.v >= 3 ? readV3(o, now) : readV12(o, now);
    if (save.t > now) save.t = now; // a clock set back must not freeze or gift anything
    for (const n of Object.keys(REBIRTH.pets)) if (save.rebirths >= n && !save.dex[REBIRTH.pets[n]]) giveRebirthPet(save, +n);
    save.topBar = Math.max(save.topBar, save.up.bar);
    if (old) SECTIONS.forEach((_, z) => { if (pageDone(save.dex, z)) save.pages.push(z); });
    let status = old ? 'migrated' : 'loaded';
    if (!old) for (const k of ['cash', 'strength', 'best', 'up', 'trails', 'bag']) if (o[k] == null || typeof o[k] !== typeof save[k]) status = 'repaired';
    return { save, status };
  }
  function giveRebirthPet(s, n) { // locked, and it always fits
    const id = REBIRTH.pets[n]; mark(s.dex, id, 0, 0);
    const o = { id, finish: 0, size: 0, tall: tallFor(id, n), lock: true, choice: 0 }; s.bag.push(o); return o;
  }

  // ---------- The game ----------
  function create(text, now, opt) {
    const dice = (opt && opt.rng) || Math.random;
    const { save: S, status } = migrate(text, now);
    let income = 0, cap = Infinity, team = [], pending = null, flight = null, autoAcc = 0, dirty = true, view = null, goalReady = false, lastUid = 0;
    S.bag.forEach((o, i) => { o.uid = ++lastUid; if (!o.tall) o.tall = tallFor(o.id, i); });

    // ----- Derived values -----
    const rowAt = (row, grow, n) => (n < row.length ? row[n] : row[row.length - 1] * Math.pow(grow, n - row.length + 1));
    const strMult = n => rowAt(REBIRTH.str, REBIRTH.strGrow, n);
    const cashRebirth = n => rowAt(REBIRTH.cash, REBIRTH.cashGrow, n);
    const cashMult = () => Math.pow(TUNE.cashStep, S.up.cash) * cashRebirth(S.rebirths);
    const trailMult = () => (S.trails.length ? TRAILS[bestTrail(S.trails)].mult : 1);
    const liftGain = () => BARS[S.up.bar].gain * strMult(S.rebirths) * trailMult();
    const powerMult = () => Math.pow(TUNE.powerStep, S.up.power);
    const reach = () => Math.max(2, S.strength * powerMult());
    const bestLevel = () => levelOf(S.best);
    const runLevel = () => levelOf(S.run);
    const petCount = () => S.dex.reduce((n, x) => n + (x ? 1 : 0), 0);
    const missing = l => LEVELS[l].pets.filter(id => !S.dex[id]).length;
    const needPower = n => { const l = REBIRTH.first + REBIRTH.step * n; return l < TOP ? P[l] : P[TOP - 2] * Math.pow(REBIRTH.past, n - (TOP - 2 - REBIRTH.first) / REBIRTH.step); };
    // The weight on the pad: the next one. After a rebirth it skips ahead to the best one you can pay for, up to those you had before.
    function padBar() { let i = S.up.bar + 1; while (i < S.topBar && S.cash >= BARS[i + 1].cost) i++; return i; }
    const costOf = k => (k === 'bar' ? (BARS[padBar()] || {}).cost : UPGRADES[k].costs[S.up[k]]);
    const onSale = k => S.up[k] > 0 || ((!UPGRADES[k].after || S.up[UPGRADES[k].after] > 0) && S.throws > 0 && (bestLevel() >= UPGRADES[k].from || S.throws >= (UPGRADES[k].orThrows || Infinity)));
    const trailsOpen = () => S.throws > 0 || S.trails.length > 0;
    const nextTrail = () => { const i = TRAIL_ORDER.findIndex(j => !S.trails.includes(j)); return i < 0 ? -1 : TRAIL_ORDER[i]; }; // the cheapest one you do not own
    const eggsNow = () => (S.look.multi ? 1 + S.up.double + (S.up.double ? S.up.triple : 0) : 1);
    const baseLuck = () => 1 + TUNE.luckStep * S.up.luck;
    const autoOn = () => S.up.auto > 0 && S.look.auto;
    const liftsPerSec = () => (2.5 + (autoOn() ? TUNE.autoRate : 0)) * (1 + (TUNE.megaMult - 1) / TUNE.megaEvery); // a casual tapper, for estimates only
    const find = uid => S.bag.find(o => o.uid === uid);
    const busy = () => !!(pending || S.air);

    // What a pet earns now: never more than the cap for the highest level reached, so one very lucky egg does not finish the game (TUNE.petCap).
    const incOf = o => Math.min(fullInc(o), cap);
    const byBest = (a, b) => fullInc(b) - fullInc(a) || a.uid - b.uid;
    // The pen: pets the player put in, then the best of the others.
    function refresh() {
      const [lo, hi, at] = TUNE.petCap, b = bestLevel();
      cap = commonInc(b) * (lo + (hi - lo) * Math.min(1, b / at));
      const by = (a, b) => (b.choice === 1) - (a.choice === 1) || byBest(a, b);
      team = S.bag.filter(o => o.choice !== 2).sort(by).slice(0, TUNE.slots + S.up.slots);
      income = team.reduce((sum, o) => sum + incOf(o), 0) * cashMult();
      changed();
    }
    function changed() { dirty = true; checkGoal(); }
    const earn = n => { S.cash = Math.min(BIG, S.cash + n); };
    const worth = o => incOf(o) * cashMult() * TUNE.sellSec;
    const spares = () => { const a = S.bag.filter(o => !o.lock && !team.includes(o)); return a.length < S.bag.length ? a : a.sort(byBest).slice(1); }; // never the last pet

    // ----- Goals: the starter list, then the nearest thing worth doing -----
    const have = { lifts: () => S.lifts, throws: () => S.throws, trails: () => S.trails.length, pets: () => petCount(), dragons: () => S.met.reduce((n, x) => n + bits(x), 0), level: () => bestLevel(), rebirths: () => S.rebirths };
    for (const k of KEYS) have[k] = () => S.up[k];
    const later = {
      rebirth: a => ({ pic: 'rebirth', at: 'portal', text: 'Do a Rebirth', now: S.rebirths, need: a.n }),
      bar: a => ({ pic: 'bar:' + a.n, at: 'pad', text: `Buy the ${BARS[a.n].name}`, now: S.up.bar, need: a.n, part: clamp(S.cash / (BARS[a.n].cost || 1), 0, 1) }),
      climb: a => ({ pic: 'height', at: 'throw', text: `Throw ${fmtHeight(heightAt(posOf(needPower(a.n - 1))))} high`, now: S.run >= needPower(a.n - 1) || S.rebirths >= a.n ? 1 : 0, need: 1, part: clamp(reach() / needPower(a.n - 1), 0, 1) }),
      level: a => ({ pic: 'level:' + a.n, at: 'throw', text: `Reach ${LEVELS[a.n].name}`, now: bestLevel(), need: a.n, part: clamp((posOf(reach()) - a.n + 1), 0, 1) }),
      pets: a => ({ pic: 'pets', at: 'throw', text: `New pet in ${LEVELS[a.level].name}`, now: 4 - missing(a.level), need: a.n, level: a.level }),
    };
    const goalNow = () => (S.goal < GOALS.length ? GOALS[S.goal] : null);
    function goalInfo() {
      const q = goalNow();
      let o;
      if (q) { const at = Math.min(q.need[1], have[q.need[0]]()); o = { pic: q.pic, at: q.at, text: q.text, now: at, need: q.need[1], clovers: q.clover };
        if (q.need[0] === 'level') o.part = clamp(posOf(Math.max(S.best, reach())) - q.need[1] + 1, 0, 1); }
      else { if (!S.next) return null; o = later[S.next.kind](S.next); o.clovers = S.next.kind === 'rebirth' ? 1 : 0; }
      // A height that is still out of reach needs strength first: point at the LIFT button.
      const wants = q ? (q.need[0] === 'level' ? P[q.need[1]] : 0) : S.next.kind === 'level' ? P[S.next.n] : S.next.kind === 'climb' ? needPower(S.next.n - 1) : 0;
      if (o.now < o.need && wants > reach() * TUNE.great.mult) o.at = 'lift';
      if (o.now >= o.need) o.part = 1; else if (o.part === undefined) o.part = o.need > 1 ? o.now / o.need : 0;
      return o;
    }
    const goalPay = () => { const q = goalNow(); return q ? Math.max(q.pay, income * q.sec) : Math.max(100, income * TUNE.goalSec); };
    function pickNext() {
      const c = [], z = runLevel(), need = needPower(S.rebirths);
      if (S.run >= need) return { kind: 'rebirth', n: S.rebirths + 1, level: 0 };
      if (S.up.bar < BARS.length - 1) {
        const n = Math.min(BARS.length - 1, Math.max(S.up.bar + 1, S.topBar)); // after a rebirth: the best one you had before
        c.push({ kind: 'bar', n, eta: income ? Math.max(0, BARS[n].cost - S.cash) / income : 1e9 });
      }
      // Upwards: the next new level, or the height that opens the next rebirth if that comes first.
      const b = bestLevel(), up = b < TOP && P[b + 1] <= need ? P[b + 1] : need, known = b === TOP || levelOf(up) <= b;
      c.push({ kind: known ? 'climb' : 'level', n: known ? S.rebirths + 1 : b + 1, eta: 14 + Math.max(0, up / powerMult() - S.strength) / (liftGain() * liftsPerSec()) });
      let near = Infinity, at = 0;
      for (let l = 0; l <= z; l++) {
        const w = petOdds(l, 8); let miss = 0;
        LEVELS[l].pets.forEach((id, k) => { if (!S.dex[id]) miss += w[k]; });
        const e = miss > 0 ? 16 * Math.min(1 / miss, TUNE.dry + 1 - S.dry[l]) / Math.sqrt(eggsNow()) : Infinity;
        if (e <= near && e < Infinity) { near = e; at = l; }
      }
      if (near < Infinity) c.push({ kind: 'pets', n: 5 - missing(at), level: at, eta: near });
      c.sort((x, y) => x.eta - y.eta);
      return { kind: c[0].kind, n: c[0].n, level: c[0].level || 0 };
    }
    const validNext = a => !!a && Object.keys(later).includes(a.kind) && (a.kind === 'bar' ? !!BARS[a.n] : a.kind === 'level' ? !!LEVELS[a.n] : a.kind !== 'pets' || (a.n >= 1 && a.n <= 4));
    function checkGoal() {
      if (S.goal >= GOALS.length && !validNext(S.next)) S.next = pickNext();
      const q = goalInfo();
      goalReady = !!q && q.now >= q.need;
      // An open rebirth is always the nearest goal.
      if (!goalReady && !goalNow() && S.next.kind !== 'rebirth' && S.run >= needPower(S.rebirths)) S.next = pickNext();
    }

    // ----- Lifting -----
    function lift(n) {
      let gain = 0, mega = false;
      for (let i = 0; i < n; i++) { S.lifts++; const m = S.lifts % TUNE.megaEvery === 0; mega = mega || m; gain += liftGain() * (m ? TUNE.megaMult : 1); }
      S.strength = Math.min(BIG, S.strength + gain);
      if (S.goal === 0) changed();
      return { gain, mega, beat: (S.lifts - 1) % TUNE.megaEvery + 1 };
    }
    function tick(dt) {
      dt = clamp(dt || 0, 0, 5);
      dropAim();
      earn(income * dt);
      if (!autoOn() || busy()) { autoAcc = 0; return null; }
      autoAcc += TUNE.autoRate * dt;
      if (autoAcc < 1) return null;
      const n = Math.floor(autoAcc); autoAcc -= n;
      return Object.assign({ n }, lift(n));
    }
    const tapLift = () => (busy() ? null : lift(1));

    // ----- The throw -----
    const shownLuck = extra => { const luck = extra * baseLuck(), title = titleOf(luck); return { luck, title, name: TITLES[title].name }; };
    // An aim with nothing left to find gives way as soon as a new level or the next rebirth is in reach.
    function dropAim() {
      if (S.aim === null || missing(S.aim)) return;
      const p = reach(), need = needPower(S.rebirths);
      if (levelOf(p) > bestLevel() || (p >= need && S.run < need)) { S.aim = null; changed(); }
    }
    const expect = () => (S.aim === null ? Math.max(runLevel(), levelOf(reach())) : S.aim);
    function startThrow() {
      if (S.air) return { ok: false, why: 'egg in the air' };
      dropAim();
      pending = { clover: false };
      return Object.assign({ ok: true, aim: S.aim, eggs: eggsNow(), expect: expect() }, shownLuck(1));
    }
    function cancelThrow() { pending = null; return { ok: true }; }
    function clover(on) {
      if (!pending || (on && S.clovers < 1)) return { ok: false, on: false, left: S.clovers };
      pending.clover = !!on;
      return Object.assign({ ok: true, on: pending.clover, left: S.clovers - (pending.clover ? 1 : 0) }, shownLuck(on ? CLOVER.luck : 1));
    }
    function aim(level) {
      if (level === null || level === undefined) S.aim = null;
      else { if (!LEVELS[level] || S.throws === 0 || level > bestLevel()) return { ok: false, why: 'not reached yet' }; S.aim = level; }
      changed(); return { ok: true, aim: S.aim };
    }
    // When and where the 2x buttons show. Each gets its shortest life; the time left over is dealt out at random as waits and longer lives, so two can never be there at once.
    function planBoosts() {
      const B = TUNE.boost, T = TUNE.time, out = [], time = {};
      const upN = 2 + (dice() < B.more ? 1 : 0), downN = Math.min(B.max - upN, 2 + (dice() < B.more ? 1 : 0));
      for (const [phase, n, len] of [['up', upN, upN > 2 ? T.upMore : T.up], ['down', downN, downN > 2 ? T.downMore : T.down]]) {
        time[phase] = len;
        const spare = Math.max(0, len - B.gap * (n + 1) - B.life[0] * n), cut = []; for (let i = 0; i <= 2 * n; i++) cut.push(dice() * dice()); // some big, some small
        const all = cut.reduce((a, b) => a + b, 1e-9); let t = B.gap;
        for (let i = 0; i < n; i++) {
          const at = t + spare * cut[2 * i] / all, life = Math.min(B.life[1], B.life[0] + spare * cut[2 * i + 1] / all); t = at + life + B.gap;
          let x = B.x * (2 * dice() - 1); const last = out[out.length - 1];
          if (last && Math.abs(x - last.x) < 0.5) x = x > 0 ? x - 0.8 : x + 0.8; // never twice in the same spot
          out.push({ i: out.length, phase, at: round(at), life: round(life), x: round(x), y: round(B.y[0] + (B.y[1] - B.y[0]) * dice()) });
        }
      }
      return { boosts: out, time };
    }
    const round = v => Math.round(v * 1000) / 1000;
    function rollDragon() { // -> [dragon, finish] or null
      if (S.rebirths === 0 && S.throws <= TUNE.jungleThrow) return S.throws < TUNE.jungleThrow ? null : [0, 0]; // the only scripted throws of the game
      let t = dice();
      for (let i = 0; i < DRAGONS.length; i++) if ((t -= 1 / DRAGONS[i].oneIn) < 0) return [i, draw(dragonFinishOdds, dice)];
      return null;
    }
    const totalLuck = () => baseLuck() * S.air.luck * Math.pow(2, S.air.taps);
    function resolveThrow(meter) {
      if (!pending) return null;
      meter = clamp(meter || 0, 0, 1);
      const pick = S.aim, k = grade(meter), used = pending.clover && S.clovers > 0, eggs = eggsNow();
      const wobble = 1 - TUNE.spread + 2 * TUNE.spread * dice(), oldRun = runLevel(), oldBest = S.best, oldLevel = S.throws ? bestLevel() : -1;
      let p;
      if (pick === null) {
        p = reach() * meterMult(meter) * wobble;
        if (levelOf(p) < oldRun) p = powerAt(oldRun + 0.02 + 0.1 * dice()); // a bad throw costs height, never a level
      } else p = powerAt(pick + 0.08 + 0.8 * meter * wobble); // an aimed throw: the meter decides how high inside the level. It never counts as a new height
      pending = null;
      const level = pick === null ? levelOf(p) : pick, L = LEVELS[level];
      if (k === 2) S.perfect++;
      S.throws++;
      if (pick === null) { S.best = Math.max(S.best, p); S.run = Math.max(S.run, p); }
      const firsts = []; for (let i = oldLevel + 1; i <= level; i++) firsts.push(i); // empty for an aimed throw
      const oldSection = oldLevel < 0 ? 0 : LEVELS[oldLevel].section, clovers = Math.max(0, L.section - oldSection) * CLOVER.section;
      if (used) S.clovers--;
      S.clovers += clovers;
      const extra = used ? CLOVER.luck : 1, roll = rollDragon(); let dragon = null;
      if (roll) {
        const [d, f] = roll, isNew = !(S.met[d] >> f & 1), one = dragonOneIn(d, f), pay = isNew ? Math.max(TUNE.book[2], income * (TUNE.book[0] + TUNE.book[1] * Math.log2(one))) : 0;
        dragon = Object.assign({}, DRAGONS[d], { i: d, finish: f, full: dragonName(d, f), oneIn: one, luck: dragonLuckOf(d, f), color: DRAGON_FINISHES[f].color || DRAGONS[d].color, isNew, firstEver: !S.met[d], pay });
        S.met[d] |= 1 << f; earn(pay);
      }
      S.air = { level, eggs, luck: extra * (dragon ? dragon.luck : 1), taps: 0 };
      const plan = planBoosts(), L0 = shownLuck(extra);
      flight = { got: new Set(), boosts: plan.boosts, dragon: dragon ? dragon.luck : 1, met: !dragon, title: L0.title };
      const pos = posOf(p), out = { level, section: L.section, tier: L.tier, name: L.name, pos: levelOf(p) === level ? pos : level + 0.99, h: 0, grade: k,
        blitz: LEVELS.slice(0, level).map(l => l.i), firsts, newLevel: firsts.length > 0, newSection: L.section > oldSection || oldLevel < 0, newBest: pick === null && p > oldBest, clovers,
        eggs, clover: used, luck: L0.luck, title: L0.title, dragon,
        boosts: plan.boosts, time: { up: plan.time.up, dragon: !dragon ? 0 : dragon.firstEver ? TUNE.time.dragonFirst : TUNE.time.dragon, down: plan.time.down } };
      out.h = heightAt(out.pos);
      changed();
      return out;
    }
    // Luck as the player may know it by now: the dragon counts once it has been met.
    function luckNow() { const o = shownLuck(S.air.luck / (flight.met ? 1 : flight.dragon) * Math.pow(2, S.air.taps)); o.up = o.title > flight.title; flight.title = o.title; return o; }
    function boost(i) {
      if (!S.air || !flight || !flight.boosts[i] || flight.got.has(i)) return { ok: false };
      flight.got.add(i); S.air.taps++;
      if (flight.boosts[i].phase === 'down') flight.met = true;
      return Object.assign({ ok: true }, luckNow());
    }
    function dragonLuck() {
      if (!S.air || !flight || flight.met) return { ok: false };
      const was = totalLuck() / flight.dragon; flight.met = true;
      return Object.assign({ ok: true, was }, luckNow());
    }

    // ----- The hatch -----
    // Silhouettes: fair shuffles of the four, never the same twice running, the real one last. The one just before it is always the most common of the others,
    // so the show never stops next to something rarer to tease.
    function silhouettes(level, id) {
      const ids = LEVELS[level].pets, back = [id, ids[0] === id ? ids[1] : ids[0]]; // built from the end
      for (let n = 0; n < 3; n++) {
        const four = ids.slice();
        for (let i = 3; i > 0; i--) { const j = Math.floor(dice() * (i + 1)); [four[i], four[j]] = [four[j], four[i]]; }
        if (four[0] === back[back.length - 1]) four.push(four.shift());
        back.push(...four);
      }
      return back.reverse();
    }
    function add(o) { // into the bag. When it is full the weakest spares make room, never a locked pet or one from the pen
      o.uid = ++lastUid; let sold = null; S.bag.push(o);
      while (S.bag.length > TUNE.bag) {
        const weak = S.bag.filter(b => b !== o && !b.lock && !team.includes(b)).sort(byBest).pop() || o; // everything else is locked: the new one goes
        const cash = worth(weak); earn(cash); sold = { n: (sold ? sold.n : 0) + 1, cash: (sold ? sold.cash : 0) + cash, self: weak === o };
        S.bag.splice(S.bag.indexOf(weak), 1);
        if (weak === o) break;
      }
      return sold;
    }
    function hatch() {
      if (!S.air) return null;
      const { level, eggs } = S.air, L = LEVELS[level], luck = totalLuck(), w = petOdds(level, luck), wf = finishOdds(luck), ws = sizeOdds(luck), was = missing(level), out = [];
      const sure = was > 0 && S.dry[level] >= TUNE.dry; let news = false;
      for (let e = 0; e < eggs; e++) {
        const forced = sure && e === 0;
        const k = draw(forced ? w.map((x, i) => (S.dex[L.pets[i]] ? 0 : x)) : w, dice), id = L.pets[k];
        const o = { id, finish: draw(wf, dice), size: draw(ws, dice), tall: tallDice(dice), lock: false, choice: 0 }, old = S.dex[id];
        const isNew = !old, better = !isNew && (o.finish > bestFinish(old) || SIZES[o.size].x > bestSizeX(old)), newSize = SIZES[o.size].x > 1 && !hadSize(old, o.size);
        mark(S.dex, id, o.finish, o.size);
        news = news || isNew || better;
        const cash = isNew ? incOf(o) * cashMult() * TUNE.newPetSec : 0; earn(cash);
        const sold = add(o), r = PETS[id].r;
        out.push(Object.assign({ uid: o.uid, pet: PETS[id], finish: o.finish, size: o.size, name: petName(o), r, rarity: RARITY[r].name, oneIn: oneInOf(o), inc: incOf(o) * cashMult(), capped: fullInc(o) > cap, cash, isNew, better, newSize, sure: forced,
          order: silhouettes(level, id), stop: 0, show: 0, hurry: S.throws > TUNE.show.hurryAfter, clovers: 0, pageDone: false, sold }, measure(o)));
      }
      // Length of the show: the rarest egg decides. Each egg stops a little later than the one on its left; the last one stops where a single egg would, so three eggs take no longer than one.
      // Giants need time to grow and a teeny one to be found, so the time after the stop is longer for them, whatever their rarity.
      const T = TUNE.show, base = Math.max(...out.map(x => T.stop[x.r])) - T.step * (eggs - 1), long = round(base + T.step * (eggs - 1) + Math.max(...out.map(x => Math.max((x.isNew || x.better ? T.after : T.again)[x.r], T.size[SIZES[x.size].key] || 0))));
      out.forEach((x, e) => { x.show = long; x.stop = round(base + T.step * e); });
      const left = missing(level);
      S.dry[level] = news || !left ? 0 : S.dry[level] + 1;
      if (!left && S.aim === level && was) S.aim = null;
      if (!S.pages.includes(L.section) && pageDone(S.dex, L.section)) { S.pages.push(L.section); S.clovers += CLOVER.page; const x = out[out.length - 1]; x.pageDone = true; x.clovers = CLOVER.page; }
      S.air = null; flight = null;
      refresh();
      return out;
    }

    // ----- Shops -----
    function buy(key, i) {
      if (key === 'trail') {
        if (i === undefined) i = nextTrail();
        if (!TRAILS[i]) return { ok: false, why: 'max' };
        if (S.trails.includes(i)) return { ok: false, why: 'owned' };
        if (!trailsOpen()) return { ok: false, why: 'locked' };
        if (S.cash < TRAILS[i].cost) return { ok: false, why: 'cash' };
        S.cash -= TRAILS[i].cost;
        S.trails.push(i); S.trails.sort((a, b) => a - b); if (TRAILS[i].mult >= trailMult()) S.trail = i;
        changed();
        return { ok: true, key, level: i, cost: TRAILS[i].cost };
      }
      if (!KEYS.includes(key)) return { ok: false, why: 'unknown' };
      if (!onSale(key)) return { ok: false, why: 'locked' };
      const cost = costOf(key);
      if (cost === undefined) return { ok: false, why: 'max' };
      if (S.cash < cost) return { ok: false, why: 'cash' };
      const i2 = padBar(); S.cash -= cost;
      if (key === 'bar') { S.up.bar = i2; S.topBar = Math.max(S.topBar, i2); } else S.up[key]++;
      refresh();
      return { ok: true, key, level: S.up[key], cost };
    }
    function wear(i) { if (!S.trails.includes(i)) return { ok: false, why: 'not owned' }; S.trail = i; changed(); return { ok: true }; }
    function rebirth() {
      if (busy()) return { ok: false, why: 'egg in the air' };
      if (S.run < needPower(S.rebirths)) return { ok: false, why: 'height' };
      S.rebirths++;
      S.cash = 0; S.strength = 0; S.run = 0; S.next = null; S.aim = null; autoAcc = 0;
      for (const k of KEYS) if (!UPGRADES[k].keep) S.up[k] = 0;
      let gift = null;
      if (REBIRTH.pets[S.rebirths] !== undefined) { const o = giveRebirthPet(S, S.rebirths); o.uid = ++lastUid; gift = PETS[o.id]; }
      refresh();
      return { ok: true, n: S.rebirths, pet: gift, str: strMult(S.rebirths), cash: cashRebirth(S.rebirths) };
    }
    function claim(what) {
      let cash = 0, clovers = 0;
      if (what === 'away') { if (!(S.pile > 0)) return { ok: false }; cash = S.pile; S.pile = 0; }
      else {
        checkGoal();
        if (!goalReady) return { ok: false };
        cash = goalPay(); clovers = goalInfo().clovers;
        if (S.goal < GOALS.length) S.goal++;
        S.next = null;
      }
      earn(cash); S.clovers += clovers; changed();
      return { ok: true, cash, clovers };
    }
    function setLook(o) { if (isObj(o)) S.look = readLook(Object.assign({}, S.look, o)); changed(); return S.look; }

    // ----- My Pets -----
    function putIn(uid) {
      const o = find(uid); if (!o) return { ok: false };
      // A pen full of hand-picked pets: the weakest of them makes room.
      const picked = S.bag.filter(b => b.choice === 1 && b !== o).sort((a, b) => byBest(b, a));
      if (picked.length >= TUNE.slots + S.up.slots) picked[0].choice = 0;
      o.choice = 1; refresh(); return { ok: true };
    }
    function takeOut(uid) { const o = find(uid); if (!o) return { ok: false }; o.choice = 2; refresh(); return { ok: true }; }
    function equipBest() { S.bag.forEach(o => { o.choice = 0; }); refresh(); return { ok: true }; }
    function lock(uid, on) { const o = find(uid); if (!o) return { ok: false }; o.lock = on === undefined ? !o.lock : !!on; changed(); return { ok: true, lock: o.lock }; }
    function sell(uid) {
      const out = uid === undefined ? spares() : S.bag.filter(o => o.uid === uid && !o.lock);
      if (!out.length || S.bag.length - out.length < 1) return { ok: false, n: 0, cash: 0 }; // never the last pet
      const cash = out.reduce((n, o) => n + worth(o), 0);
      S.bag = S.bag.filter(o => !out.includes(o)); earn(cash); refresh();
      return { ok: true, n: out.length, cash };
    }

    // ----- Time away -----
    function leave(now) { S.t = num(now, S.t); }
    function resume(now) {
      const gone = clamp((num(now, S.t) - S.t) / 1000, 0, 1e9);
      S.t = num(now, S.t);
      const most = income * TUNE.awayCapSec, cash = Math.min(most, gone * TUNE.awaySpeed * income);
      if (gone < 60) earn(cash); else S.pile = Math.max(S.pile, Math.min(most, S.pile + cash)); // short breaks need no pile
      changed();
      return S.pile;
    }

    // ----- What the menus show -----
    // What an upgrade does at level n, for 'now -> then' on its card.
    const EFFECT = { bar: n => (BARS[n] ? '+' + fmt(BARS[n].gain * strMult(S.rebirths) * trailMult()) : ''), power: n => '+' + fmt(100 * Math.pow(TUNE.powerStep, n) - 100) + '%', cash: n => '+' + fmt(100 * Math.pow(TUNE.cashStep, n) - 100) + '%',
      luck: n => 'x' + (1 + TUNE.luckStep * n), slots: n => String(TUNE.slots + n), auto: n => (n ? TUNE.autoRate + ' a second' : 'off'), double: n => (n ? '2 eggs' : '1 egg'), triple: n => (n ? '3 eggs' : '2 eggs') };
    function buildView() {
      const n = S.rebirths, need = needPower(n), b = bestLevel(), z = runLevel(), seen = S.throws > 0, m = cashMult();
      const shop = KEYS.map(k => ({ key: k, at: UPGRADES[k].at, name: UPGRADES[k].name, line: UPGRADES[k].line,
        level: S.up[k], max: UPGRADES[k].costs.length, cost: costOf(k) === undefined ? null : costOf(k), open: onSale(k), from: UPGRADES[k].from, can: false,
        now: EFFECT[k](S.up[k]), then: S.up[k] < UPGRADES[k].costs.length ? EFFECT[k](k === 'bar' ? padBar() : S.up[k] + 1) : null }));
      const bag = S.bag.slice().sort(byBest).map(o => Object.assign({ uid: o.uid, id: o.id, pet: PETS[o.id], name: petName(o), finish: o.finish, size: o.size, r: PETS[o.id].r,
        rarity: RARITY[PETS[o.id].r].name, oneIn: oneInOf(o), inc: incOf(o) * m, capped: fullInc(o) > cap, full: fullInc(o) * m, lock: o.lock, inPen: team.includes(o), choice: o.choice }, measure(o)));
      const sp = spares();
      return {
        save: S, status,
        cash: 0, strength: 0, reach: 0, expect: 0, income, clovers: 0,                 // cash, strength, reach, expect, clovers, air, pile: fresh on every call
        perLift: liftGain(), bar: S.up.bar, trail: S.trail, trailMult: trailMult(), luck: baseLuck(), eggs: eggsNow(),
        nextBar: null, // the weight over the ring: { i, key, name, cost, perLift, can }
        best: { power: S.best, pos: posOf(S.best), h: heightAt(posOf(S.best)), level: b }, runLevel: z, aim: S.aim, throws: S.throws, rebirths: n, arms: 0,
        nextLevel: z < TOP ? { level: z + 1, name: LEVELS[z + 1].name, strength: P[z + 1] / powerMult() } : null,   // strength that reaches it with a normal throw
        shop, nextTrail: nextTrail(),
        trails: TRAIL_ORDER.map(i => { const t = TRAILS[i]; return { i, key: t.key, name: t.name, r: t.r, mult: t.mult, cost: t.cost, owned: S.trails.includes(i), worn: S.trail === i, can: false }; }), // sorted by price: use .i with buy and wear
        // gain: what the best spare pet would add if the pen had one more place.
        // My Pets, best first. inc: what it earns now; capped: it will earn more (full) as you climb. pen: how many earn and how many fit. slot: price of one more place.
        bag, bagMax: TUNE.bag, pen: { used: team.length, slots: TUNE.slots + S.up.slots, next: costOf('slots') === undefined ? null : costOf('slots'), open: onSale('slots'), gain: sp.length ? incOf(sp.slice().sort(byBest)[0]) * m : 0, byHand: S.bag.some(o => o.choice) },
        spares: { n: sp.length, cash: sp.reduce((a, o) => a + worth(o), 0) }, companion: bag[0] || null,
        // The index. A level: found by the player? pets with chances, sure: a new one comes within this many throws.
        petCount: petCount(), petTotal: PETS.length, allFound: petCount() === PETS.length,
        index: SECTIONS.map((s, zz) => { const levels = s.levels.map(l => ({ level: l, name: LEVELS[l].name, look: LEVELS[l].look, reached: seen && l <= b, canAim: seen && l <= b, aimed: S.aim === l,
          found: 4 - missing(l), sure: missing(l) ? TUNE.dry + 1 - S.dry[l] : 0, pets: LEVELS[l].pets.map((id, k) => dexRow(id, petOdds(l, baseLuck())[k])) }));
          return { section: zz, key: s.key, name: s.name, seen: seen && LEVELS[b].section >= zz, found: levels.reduce((a, l) => a + l.found, 0), total: 12, done: S.pages.includes(zz), levels }; }),
        rebirthPets: Object.keys(REBIRTH.pets).map(k => Object.assign({ need: +k }, dexRow(REBIRTH.pets[k], 0))),
        // The dragon book: a row for each dragon with its finishes.
        dragons: DRAGONS.map((d, i) => ({ i, key: d.key, name: d.name, line: d.line, color: d.color, met: S.met[i] > 0,
          finishes: DRAGON_FINISHES.map((f, k) => ({ finish: k, name: dragonName(i, k), oneIn: dragonOneIn(i, k), luck: dragonLuckOf(i, k), met: !!(S.met[i] >> k & 1) })) })),
        dragonCount: have.dragons(), dragonTotal: DRAGONS.length * DRAGON_FINISHES.length,
        goal: null, goalPay: goalPay(), goalReady,
        rebirth: { ready: S.run >= need && !S.air, need, level: levelOf(need), h: heightAt(posOf(need)), name: need <= P[TOP - 2] ? LEVELS[levelOf(need)].name : fmtHeight(heightAt(posOf(need))),
          part: 0, near: false, next: n + 1, str: strMult(n), strNext: strMult(n + 1), cash: cashRebirth(n), cashNext: cashRebirth(n + 1), pet: PETS[REBIRTH.pets[n + 1]] || null,
          loses: ['cash', 'strength', ...KEYS.filter(k => !UPGRADES[k].keep)], keeps: ['pets', 'trails', ...KEYS.filter(k => UPGRADES[k].keep)] }, // near: strong enough, one good throw away
        // Buttons stay hidden until they are of use.
        show: { throw: S.throws > 0 || S.lifts >= 3, shop: shop.some(r => r.open && r.at === 'upgrades'), trails: trailsOpen(), pad: S.throws > 0, slots: onSale('slots'), pets: S.bag.length > 0, index: petCount() > 1, auto: onSale('auto'),
          multi: S.up.double > 0, clover: S.clovers > 0, rebirth: n > 0 || b >= REBIRTH.first - 2 },
        look: S.look, air: null, pile: 0, badge: null, next: null,
        stats: { lifts: S.lifts, throws: S.throws, perfect: S.perfect },
      };
    }
    // finishes, sizes: rows ever hatched, for the small gems (0 is the plain one). now: chance with the Luck you bought.
    const dexRow = (id, now) => { const x = S.dex[id], p = PETS[id]; return { id, pet: p, found: !!x, finishes: FINISHES.map((_, f) => !!(x >> f & 1)), sizes: SIZES.map((_, k) => hadSize(x, k)), oneIn: p.oneIn, now }; };
    function getView() {
      if (dirty || !view) { view = buildView(); dirty = false; }
      const v = view, R = v.rebirth;
      v.cash = S.cash; v.strength = S.strength; v.reach = reach(); v.expect = expect(); v.aim = S.aim; v.clovers = S.clovers;
      v.arms = Math.min(4, Math.floor(posOf(S.strength) / 6)); // arm size 0..4
      R.part = clamp(posOf(Math.max(S.run, reach())) / posOf(R.need), 0, 1); R.near = S.run < R.need && v.reach >= R.need;
      v.pile = S.pile; v.air = S.air ? { level: S.air.level, eggs: S.air.eggs } : null; v.stats.lifts = S.lifts;
      if (!v.show.throw && S.lifts >= 3) v.show.throw = true;
      const nb = padBar(), B = BARS[nb];
      v.nextBar = B ? { i: nb, key: B.key, name: B.name, cost: B.cost, perLift: B.gain * strMult(S.rebirths) * trailMult(), can: S.throws > 0 && S.cash >= B.cost } : null;
      v.shop[0].cost = B ? B.cost : null; v.shop[0].then = B ? '+' + fmt(v.nextBar.perLift) : null; v.shop[0].name = B ? B.name : UPGRADES.bar.name;
      for (const r of v.shop) r.can = r.open && r.cost !== null && S.cash >= r.cost;
      for (const t of v.trails) t.can = !t.owned && v.show.trails && S.cash >= t.cost;
      v.goal = goalInfo();
      const ups = v.shop.filter(r => r.can && r.at === 'upgrades').length;
      v.badge = { shop: ups, trails: v.nextTrail >= 0 && v.show.trails && S.cash >= TRAILS[v.nextTrail].cost ? 1 : 0, pad: v.shop[0].can ? 1 : 0, slots: v.shop.find(r => r.key === 'slots').can ? 1 : 0, rebirth: R.ready ? 1 : 0 };
      // Where the white arrows on the grass lead: the first place with something you can buy.
      v.next = R.ready ? 'portal' : v.badge.pad ? 'pad' : v.badge.trails ? 'trails' : v.badge.slots ? 'slots' : v.badge.shop ? 'upgrades' : null;
      return v;
    }

    // Goals an older save has already passed are skipped quietly.
    if (status === 'migrated') while (S.goal < GOALS.length && have[GOALS[S.goal].need[0]]() >= GOALS[S.goal].need[1]) S.goal++;
    refresh();
    resume(num(now, S.t));

    function save(t) {
      if (t !== undefined) S.t = num(t, S.t);
      const o = Object.assign({}, S, { bag: S.bag.map(pack), dex: S.dex.map(n => (n & 0xFFFFF).toString(36).padStart(4, '0')).join(''), dex2: S.dex.map(n => (n >> 20).toString(36)).join('').replace(/0+$/, ''), met: S.met.map(n => n.toString(36)).join(''), dry: S.dry.join('') });
      for (const k of ['strength', 'best', 'run', 'cash', 'pile']) o[k] = Number(o[k].toPrecision(12));
      return JSON.stringify(o);
    }
    return { status, tick, tapLift, startThrow, cancelThrow, clover, aim, resolveThrow, boost, dragonLuck, hatch, buy, wear, rebirth, claim, setLook, putIn, takeOut, equipBest, lock, sell, leave, resume, view: getView, save };
  }

  EGG.core = { VERSION, SAVE_KEY: 'jump-for-egg-in-space-save-4', OLD_SAVE_KEYS: ['jump-for-egg-in-space-save-3', 'jump-for-egg-in-space-save'],
    create, migrate, rng, fmt, fmtCash, fmtRate, fmtPerSec, fmtHeight, fmtWeight, fmtOneIn, levelOf, posOf, powerAt, heightAt, petName, petHeight, petKg, dragonName, titleOf, grade, petOdds, finishOdds, sizeOdds, dragonOdds,
    setPower: a => a.forEach((v, i) => { P[i] = v; }) };
  if (typeof module !== 'undefined' && module.exports) module.exports = EGG.core;
})(typeof globalThis !== 'undefined' ? globalThis : this);
