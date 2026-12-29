// Tests for src/data.js and src/core.js. Run: node tools/test-core.js [word]   (no packages needed; with a word: only the tests with it in their name)
'use strict';
const assert = require('assert');
const D = require('../src/data.js'), C = require('../src/core.js');
const T0 = 1.8e12, ROLLS = 300000; // a fixed "now"; eggs, throws or dragons for every check of a shown chance
const tests = []; const test = (name, fn) => tests.push([name, fn]);
const make = (save, seed, now) => C.create(save, now === undefined ? T0 : now, { rng: C.rng(seed || 1) });
const same = (a, b, msg) => assert.deepStrictEqual(a, b, msg);
const near = (a, b, part, msg) => assert(Math.abs(a - b) <= Math.abs(b) * part + 1e-9, `${msg || ''} ${a} is not near ${b}`);
const S = g => g.view().save;
const pet = (id, finish, size) => ({ id, finish: finish || 0, size: size || 0, lock: false, choice: 0 });
// A game that is already somewhere: change its save by hand, load it again.
function at(change, seed) { const o = JSON.parse(make('').save(T0)); o.throws = 50; o.lifts = 99; o.goal = D.GOALS.length; change(o); return make(o, seed); }
const strong = (level, seed, change) => at(o => { o.best = o.run = o.strength = D.LEVELS[level].power * 1.05 + 1; if (change) change(o); }, seed);
function toss(g, meter) { assert(g.startThrow().ok, 'throw starts'); return g.resolveThrow(meter === undefined ? 0.95 : meter); }
function egg(g, meter) { const r = toss(g, meter); return Object.assign({}, r, { eggs: g.hatch() }); }
// How far may a count be off? Five standard deviations: a true chance fails about once in two million runs.
function chance(hits, n, p, what) { const want = n * p; assert(Math.abs(hits - want) <= 5 * Math.sqrt(want * (1 - p)) + 1, `${what}: ${hits} of ${n}, expected ${want.toFixed(1)}`); }

// ---------- Tables ----------
test('tables: 12 sections of 3 levels, 144 sky pets + 6 rebirth pets, 12 weights, 20 trails, 16 dragons in 4 finishes, 10 titles, 10 finishes, 8 sizes', () => {
  same([D.SECTIONS, D.LEVELS, D.PETS, D.BARS, D.TRAILS, D.DRAGONS, D.DRAGON_FINISHES, D.TITLES, D.FINISHES, D.SIZES, D.RARITY].map(a => a.length), [12, 36, 150, 12, 20, 16, 4, 10, 10, 8, 6]);
  D.LEVELS.forEach((l, i) => { same(l.i, i); same(l.name, D.SECTIONS[l.section].name + ' ' + ['I', 'II', 'III'][l.tier]); same(new Set(l.pets).size, 4); });
  same(D.LEVELS.flatMap(l => l.pets).sort((a, b) => a - b), D.PETS.filter(p => !p.need).map(p => p.id), 'every sky pet has exactly one home');
  same(D.PETS.filter(p => p.need).map(p => p.id), [72, 73, 74, 75, 76, 77]);
});
test('tables: every pet is its own: names, colours, bodies, add-ons, short lines', () => {
  same(new Set(D.PETS.map(p => p.name)).size, 150); same(new Set(D.PETS.map(p => p.line)).size, 150); same(new Set(D.PETS.map(p => p.body)).size, 18);
  const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), far = (a, b) => Math.hypot(...rgb(a).map((x, i) => x - rgb(b)[i]));
  D.PETS.forEach((p, i) => { same(p.id, i); same(new Set(p.colors).size, 3, p.name); p.colors.forEach(c => assert(/^#[0-9A-F]{6}$/i.test(c), p.name + c)); assert(p.name.length <= 18 && p.line.length <= 45, p.name);
    p.parts.forEach(a => assert(D.ADDONS[a], p.name + ' ' + a)); assert(p.inc > 0, p.name); assert(!/\b(hens?|farm\w*|barn|coop)\b/i.test(p.name + p.line), p.name); });
  D.LEVELS.forEach(l => same(new Set(l.pets.map(id => D.PETS[id].body)).size, 4, l.name + ': a body twice in a level'));
  D.SECTIONS.forEach((s, z) => { const P = D.PETS.filter(p => p.section === z); same(P.length, 12);
    P.forEach(p => { const twins = P.filter(q => q.body === p.body && q !== p); assert(twins.length < 2, s.name + p.body); twins.forEach(q => { assert(far(p.colors[0], q.colors[0]) > 90, p.name + ' looks like ' + q.name); assert.notDeepStrictEqual(p.parts, q.parts); }); }); });
});
test('tables: saved ids still mean the same pets as in the old game', () => {
  const src = require('fs').readFileSync(process.env.OLD_GAME || require('path').join(__dirname, '../game.js'), 'utf8'), a = src.indexOf('const ZONES = ['), b = src.indexOf('const INV_MAX');
  if (a < 0 || b < 0) return; // the old game.js has been removed
  const old = [...require('vm').runInNewContext(src.slice(a, b) + ';PETS.map(p => p.n)', {})], renamed = [10, 16, 22, 28, 35, 58, 59, 71]; // renamed on purpose
  same(old.length, 78); same(old.map((n, i) => (n === D.PETS[i].name ? -1 : i)).filter(i => i >= 0), renamed);
  // The old Backyard and Treetops are Big City, Cloud Nine and Jet Stream are Clouds.
  for (let i = 0; i < 12; i++) same([D.PETS[i].section, D.PETS[i + 12].section], [0, 1]);
});
test('tables: every price list and every level rises; a dearer trail is a better trail', () => {
  const up = (a, what) => a.forEach((x, i) => i && assert(x > a[i - 1], what + ' ' + i));
  for (const k of Object.keys(D.UPGRADES)) up(D.UPGRADES[k].costs, k);
  up(D.LEVELS.map(l => l.power), 'power'); up(D.LEVELS.map(l => l.m), 'height'); up(D.BARS.map(b => b.gain), 'gain'); up(D.TITLES.map(t => t.at), 'titles');
  up(D.TRAIL_ORDER.map(i => D.TRAILS[i].cost), 'trail price'); up(D.TRAIL_ORDER.map(i => D.TRAILS[i].mult), 'trail strength');
  same(D.TRAILS.slice(0, 12).map(t => t.key), ['cloud', 'ocean', 'cherry', 'lava', 'frost', 'storm', 'gold', 'rainbow', 'galaxy', 'neon', 'candy', 'secret'], 'saved trail numbers');
  for (const rows of [D.FINISHES, D.DRAGONS, D.DRAGON_FINISHES]) { const r = rows.filter(f => f.oneIn); up(r.map(f => f.oneIn), 'rarer'); up(r.map(f => f.x || f.luck), 'better'); assert(r.reduce((n, f) => n + 1 / f.oneIn, 0) < 1); }
  same(D.TITLES.map(t => t.at), [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]);
});
test('tables: 8 sizes from TEENY to TITANIC; saved rows keep their place; the rarer a size, the more it earns', () => {
  same(D.SIZES.map(z => z.key), ['normal', 'big', 'huge', 'titanic', 'teeny', 'tiny', 'small', 'giant'], 'saved size numbers');
  same(D.SIZE_ORDER.map(i => D.SIZES[i].name), ['TEENY', 'Tiny', 'Small', '', 'Big', 'HUGE', 'GIANT', 'TITANIC']); D.SIZE_ORDER.forEach((i, n) => same(D.SIZES[i].order, n));
  same(D.SIZE_ORDER.map(i => D.SIZES[i].h), [0.6, 1.1, 1.8, 2.6, 4, 6.5, 11, 20]); same(D.SIZE_ORDER.map(i => D.SIZES[i].x), [4, 1.5, 1, 1, 1.5, 3, 6, 15]); same(D.SIZE_ORDER.map(i => D.SIZES[i].oneIn), [60, 12, 5, 0, 6, 30, 150, 1000]);
  const r = D.SIZES.filter(z => z.oneIn).sort((a, b) => a.oneIn - b.oneIn); r.forEach((z, i) => i && assert(z.x >= r[i - 1].x && z.pow >= r[i - 1].pow, z.key)); assert(r.reduce((n, z) => n + 1 / z.oneIn, 0) < 0.55, 'about half of all pets are normal');
  D.SIZES.forEach(z => { near(z.scale, z.h / 2.6, 0.001); assert(z.colors.length === 2 && /^#[0-9A-F]{6}$/i.test(z.color), z.key); });
  D.PETS.forEach(p => assert(p.natural >= 0.8 && p.natural <= 1.25 && p.kg > 0, p.name)); assert(D.PETS[3].natural < 0.85 && D.PETS[58].natural === 1.25 && D.PETS[46].natural > 1.15, 'hamster small, whale and golem large');
});
test('tables: goals are short and can be reached', () => D.GOALS.forEach(q => assert(q.text.length <= 24 && q.need[1] > 0 && q.at, q.text)));

// ---------- Text ----------
test('text: short, rounded down, never NaN', () => {
  same([0, 5, 999, 1000, 1234, 1500, 2e6, 4160, 999999, 1e15, -3, NaN].map(C.fmt), ['0', '5', '999', '1K', '1.23K', '1.5K', '2M', '4.16K', '999K', '1Qa', '0', '0']);
  same([C.fmtCash(4160), C.fmtRate(231), C.fmtRate(1.55), C.fmtPerSec(9)], ['$4.16K', '231', '1.5', '$9/s']);
  same([1, 1.4667, 4, 199.6, 4000, 20833, 1.5e6, 0].map(C.fmtOneIn), ['1 in 1', '1 in 1.4', '1 in 4', '1 in 200', '1 in 4,000', '1 in 20,800', '1 in 1.5M', '']);
  same([0, 150, 12000, 5.5e10, 1300 * D.LY].map(C.fmtHeight), ['0 m', '150 m', '12 km', '55M km', '1,300 light years']);
});
test('text: weights from a crumb to a mountain, three digits at most', () => {
  same([0, NaN, 3e-5, 0.0003, 0.0012, 0.012, 0.1284, 0.9996, 1, 2.44, 23.8, 237.6, 999.4, 999.6, 2340, 64e4, 8.1442e6, 3e9].map(C.fmtWeight), ['0 g', '0 g', '0.03 g', '0.3 g', '1.2 g', '12 g', '128 g', '1 kg', '1 kg', '2.4 kg', '23.8 kg', '238 kg', '999 kg', '1 t', '2.3 t', '640 t', '8,140 t', '3M t']);
  let last = 0; const val = t => { const m = /^([\d.,]+)(M?) (g|kg|t)$/.exec(t); assert(m, t); return +m[1].replace(/,/g, '') * (m[2] ? 1e6 : 1) * { g: 1e-3, kg: 1, t: 1e3 }[m[3]]; }; for (let e = -5; e < 8; e += 0.003) { const v = val(C.fmtWeight(10 ** e)); assert(v >= last * (1 - 1e-12)); if (e > -2.9) near(v, 10 ** e, 0.05); last = v; }
});
test('text: every price shows exactly as it is', () => {
  const val = t => { const m = /^([\d.]+)(\D*)$/.exec(t); return +m[1] * 1000 ** ['', 'K', 'M', 'B', 'T', 'Qa'].indexOf(m[2]); };
  for (const c of [...D.TRAILS.map(t => t.cost), ...Object.values(D.UPGRADES).flatMap(u => u.costs)]) near(val(C.fmt(c)), c, 1e-9);
});
test('names: size, finish, pet; dragons with their finish', () => {
  same(D.SIZE_ORDER.map(i => C.petName(pet(0, 1, i))), ['TEENY Gold Pebble Pup', 'Tiny Gold Pebble Pup', 'Small Gold Pebble Pup', 'Gold Pebble Pup', 'Big Gold Pebble Pup', 'HUGE Gold Pebble Pup', 'GIANT Gold Pebble Pup', 'TITANIC Gold Pebble Pup']);
  same([C.petName(pet(0)), C.petName(pet(0, 1)), C.petName(pet(0, 9, 3)), C.dragonName(1, 0), C.dragonName(1, 1)], ['Pebble Pup', 'Gold Pebble Pup', 'TITANIC Galaxy Pebble Pup', 'Frost Dragon', 'Golden Frost Dragon']);
});
test('ladder: place and power are each other\'s inverse, levels start on whole numbers, height never falls', () => {
  D.LEVELS.forEach((l, i) => { near(C.posOf(l.power), i, 1e-6); same(C.levelOf(l.power), i); if (i) same(C.levelOf(l.power * 0.999), i - 1); });
  let h = -1; for (let x = 0; x < 35.9; x += 0.01) { near(C.posOf(C.powerAt(x)), x, 0.002); const y = C.heightAt(x); assert(y >= h && isFinite(y)); h = y; }
});

// ---------- Lifting, buying ----------
test('lift: every 10th is a mega lift worth 5, none during a throw', () => {
  const g = make(''); let sum = 0; for (let i = 1; i <= 20; i++) { const r = g.tapLift(); same([r.beat, r.mega], [(i - 1) % 10 + 1, i % 10 === 0]); sum += r.gain; }
  same(sum, 5 * 28); same(g.view().strength, sum); g.startThrow(); same(g.tapLift(), null); g.cancelThrow(); assert(g.tapLift());
});
test('buy: price is taken, level goes up, and it says why not', () => {
  const g = strong(12, 1, o => { o.cash = 1e6; }), cost = D.UPGRADES.power.costs[0]; same(g.buy('power'), { ok: true, key: 'power', level: 1, cost }); same(S(g).cash, 1e6 - cost);
  same(g.buy('nonsense').why, 'unknown'); same(g.buy('triple').why, 'locked'); S(g).cash = 0; same(g.buy('bar').why, 'cash'); same(make('').buy('luck').why, 'locked');
  S(g).cash = 1e60; for (let i = 0; i < 30; i++) for (const k of Object.keys(D.UPGRADES)) g.buy(k); for (const k of Object.keys(D.UPGRADES)) { same(S(g).up[k], D.UPGRADES[k].costs.length, k); same(g.buy(k).why, 'max'); }
  same(g.view().nextBar, null); same(g.view().eggs, 3); same(g.view().pen.slots, 5 + D.UPGRADES.slots.costs.length);
});
test('trails: the shop goes up by price, the best owned one gives the power, any owned one can be worn', () => {
  const g = strong(3, 1, o => { o.cash = 1e60; }); let last = 0;
  for (let n = 0; n < 20; n++) { const i = g.view().nextTrail, r = g.buy('trail'); same([r.ok, r.level], [true, i]); assert(r.cost > last); last = r.cost; same(g.view().trailMult, D.TRAILS[i].mult); same(S(g).trail, i); }
  same([g.view().nextTrail, g.buy('trail').why, g.buy('trail', 3).why], [-1, 'max', 'owned']); assert(g.wear(12).ok); same([S(g).trail, g.view().trailMult], [12, 30]);
  const h = strong(3, 1, o => { o.cash = 1e60; o.trails = [11]; }); h.buy('trail', 0); same([S(h).trail, h.view().trailMult], [11, 30], 'a weaker trail bought later is not put on');
  same(g.view().trails.map(t => t.i), D.TRAIL_ORDER);
});
test('auto lift: 2 a second once bought, can be switched off, stops during a throw', () => {
  const g = strong(8, 1, o => { o.up.auto = 1; }); let n = 0; for (let i = 0; i < 100; i++) { const r = g.tick(0.1); if (r) n += r.n; } assert(n >= 19 && n <= 20, String(n));
  g.setLook({ auto: false }); same(g.tick(5), null); g.setLook({ auto: true }); g.startThrow(); same(g.tick(5), null);
});
test('tick: pays income, ignores nonsense', () => {
  const g = strong(5, 1, o => { o.bag = [0]; }), inc = g.view().income; same(inc, D.PETS[0].inc); g.tick(2); near(S(g).cash, 2 * inc, 1e-9); for (const x of [NaN, -5, undefined]) g.tick(x); near(S(g).cash, 2 * inc, 1e-9); g.tick(1e9); near(S(g).cash, 7 * inc, 1e-9);
});

// ---------- The throw ----------
test('throw: works at once in a new game, lands in Big City I, hatches a new pet', () => {
  const g = make(''); for (let i = 0; i < 5; i++) g.tapLift(); const r = egg(g, 1);
  same([r.level, r.name, r.grade, r.blitz, r.firsts, r.newLevel, r.newSection, r.newBest], [0, 'Big City I', 2, [], [0], true, true, true]); same(r.eggs.length, 1); assert(r.eggs[0].isNew && r.eggs[0].pet.level === 0); assert(r.h > 0);
});
test('throw: a better meter goes higher; PERFECT is named; odd meters are harmless', () => {
  const h = m => { let sum = 0; for (let i = 0; i < 40; i++) sum += toss(strong(20, i + 1, o => { o.run = 0; }), m).pos; return sum; };
  const a = [0, 0.3, 0.69, 0.75, 1].map(h); a.forEach((x, i) => i && assert(x > a[i - 1], a.join()));
  same([0.1, 0.75, 0.95].map(C.grade), [0, 1, 2]); for (const m of [NaN, undefined, -4, 99]) assert(isFinite(toss(strong(5), m).pos));
});
test('throw: order is enforced, cancel gives the clover back', () => {
  const g = strong(5, 1, o => { o.clovers = 2; }); same(g.resolveThrow(1), null); same(g.hatch(), null); same(g.boost(0).ok, false);
  g.startThrow(); same(g.clover(true).left, 1); g.cancelThrow(); same(g.view().clovers, 2); same(g.resolveThrow(1), null);
  toss(g); same(g.startThrow().ok, false); same(g.resolveThrow(1), null); assert(g.hatch()); same(g.hatch(), null); assert(g.startThrow().ok);
});
test('blitz: tears through every level below, and lists the ones reached for the first time', () => {
  const g = strong(14, 3, o => { o.best = o.run = D.LEVELS[11].power * 1.01; }), r = toss(g, 1); assert(r.level >= 14); same(r.blitz, [...Array(r.level).keys()]); same(r.firsts[0], 12); same(r.firsts[r.firsts.length - 1], r.level); same(r.clovers, 1, 'one new section, one clover');
});
test('throw: a bad throw never falls below the level you had', () => { for (let i = 0; i < 300; i++) assert(toss(strong(17, i + 1), 0).level >= 17); });
test('aim: any level ever reached, always lands there, never counts as a new height', () => {
  for (let i = 0; i < 300; i++) { const l = i % 21, g = strong(20, i + 1, o => { o.strength = 1; o.run = 0; }), best = S(g).best; assert(g.aim(l).ok); same(g.view().expect, l); const r = toss(g, (i % 11) / 10); same([r.level, r.newBest, r.firsts.length, S(g).best, S(g).run], [l, false, 0, best, 0]); assert(Math.floor(r.pos) === l); same(g.hatch()[0].pet.level, l); }
  const g = strong(10); same([g.aim(11).ok, g.aim(-1).ok, g.aim('x').ok, make('').aim(0).ok], [false, false, false, false]); assert(g.aim(null).ok);
});
test('aim: ends when its last pet is found; an empty aim gives way to a new level, a hunt does not', () => {
  const all = o => { o.dex = [...o.dex].join(''); const d = o.dex.match(/.{4}/g); D.LEVELS[2].pets.forEach(id => { d[id] = '0001'; }); o.dex = d.join(''); };
  let g = strong(10, 1, o => { all(o); o.strength = D.LEVELS[12].power; }); g.aim(2); same(g.startThrow().aim, null);
  g = strong(10, 1, o => { o.strength = D.LEVELS[12].power; }); g.aim(2); same(g.startThrow().aim, 2);
  g = strong(10, 1, all); g.aim(2); same(g.startThrow().aim, 2, 'nothing new in reach: keep collecting finishes');
  g = strong(10, 5); g.aim(4); let n = 0; while (S(g).aim === 4 && n < 200) { egg(g); n++; } same(g.view().index[1].levels[1].found, 4); assert(n <= 24, String(n));
});
test('2x buttons: 2 or 3 up and 2 or 3 down, 1.2 to 1.6 seconds, never two at once, inside the picture', () => {
  const seen = new Set(), lives = [];
  for (let i = 0; i < 3000; i++) { const r = toss(strong(5, i + 1)); for (const ph of ['up', 'down']) { const b = r.boosts.filter(x => x.phase === ph); seen.add(ph + b.length); assert(b.length === 2 || b.length === 3); let end = 0;
    b.forEach(x => { lives.push(x.life); assert(x.at >= end + 0.05, 'overlap'); end = x.at + x.life; assert(x.life >= 1.2 && x.life <= 1.6 && Math.abs(x.x) <= 1 && x.y > 0 && x.y < 1); }); assert(end <= r.time[ph] + 1e-9); } same(r.boosts.map(x => x.i), r.boosts.map((_, k) => k)); assert(r.time.up + 0.8 <= 5 && r.time.dragon <= 4.2); }
  same(seen.size, 4); assert(new Set(lives).size > 150 && Math.max(...lives) > 1.45, 'the lives differ');
});
test('luck: every tapped button doubles it once, the title follows, and nothing gives the dragon away early', () => {
  let withDragon = 0;
  for (let i = 0; i < 300; i++) {
    const g = strong(9, i + 1, o => { o.clovers = 1; o.up.luck = i % 3; }), base = 1 + 0.25 * (i % 3); let L = base; same(g.startThrow().luck, base); if (i % 2) { L *= 10; same(g.clover(true).luck, L); }
    const r = g.resolveThrow(0.9); same(r.luck, L); same(r.title, C.titleOf(L)); let title = r.title;
    const tap = b => { const x = g.boost(b.i); L *= 2; near(x.luck, L, 1e-9); same([x.title, x.name, x.up], [C.titleOf(L), D.TITLES[C.titleOf(L)].name, C.titleOf(L) > title]); title = x.title; same(g.boost(b.i).ok, false); };
    r.boosts.filter(b => b.phase === 'up').forEach(tap);
    if (r.dragon) { withDragon++; const x = g.dragonLuck(); near(x.was, L, 1e-9); L *= r.dragon.luck; near(x.luck, L, 1e-9); title = x.title; } same(g.dragonLuck().ok, false);
    r.boosts.filter(b => b.phase === 'down').forEach(tap); near(S(g).air.luck * 2 ** S(g).air.taps * base, L, 1e-9); same(g.boost(99).ok, false);
  }
  assert(withDragon > 250); same([1, 1.99, 2, 511, 512, 1e9].map(C.titleOf), [0, 0, 1, 8, 9, 9]);
});
test('eggs: 1, 2 or 3 at a time, Double and Triple can be switched off and survive a rebirth', () => {
  const g = strong(12, 1, o => { o.cash = 1e12; }); same(g.startThrow().eggs, 1); g.cancelThrow(); g.buy('double'); same(g.view().eggs, 2); g.buy('triple'); same(egg(g).eggs.length, 3);
  g.setLook({ multi: false }); same(egg(g).eggs.length, 1); g.setLook({ multi: true }); assert(g.rebirth().ok); same(g.view().eggs, 3);
});
test('an egg in the air survives closing the game', () => {
  const g = strong(9, 4, o => { o.up.double = 1; }), r = toss(g); g.boost(0); const h = make(g.save(T0), 7); same(h.view().air, { level: r.level, eggs: 2 }); same(h.boost(0).ok, false); same(h.dragonLuck().ok, false); same(h.startThrow().ok, false); same(h.hatch().length, 2); same(h.view().air, null);
});

// ---------- Dragons ----------
test('dragons: the third throw of a new game always meets the Jungle Dragon, first meetings pay', () => {
  for (let i = 1; i < 60; i++) { const g = make('', i); let r; for (let n = 1; n <= 3; n++) { r = toss(g, 0.5); if (n < 3) same(r.dragon, null, 'the first two throws stay simple'); g.hatch(); } same([r.dragon.key, r.dragon.finish, r.dragon.isNew], ['jungle', 0, true]); assert(r.dragon.pay >= 15); }
});
test('dragons: the book counts each finish once, and the row says what the slam shows', () => {
  const g = strong(9, 8); let paid = 0, news = 0; for (let i = 0; i < 4000; i++) { const cash = S(g).cash, d = toss(g).dragon; if (d) { same(d.full, C.dragonName(d.i, d.finish)); same(d.oneIn, D.DRAGONS[d.i].oneIn * (D.DRAGON_FINISHES[d.finish].oneIn || 1)); near(d.luck, D.DRAGONS[d.i].luck * D.DRAGON_FINISHES[d.finish].luck, 1e-9); assert(d.isNew === d.pay > 0); near(S(g).cash - cash, d.pay, 1e-6); if (d.isNew) news++; } S(g).air = null; }
  const v = g.view(); same([v.dragonCount, v.dragonTotal], [news, 64]); same(v.dragons.flatMap(d => d.finishes).filter(f => f.met).length, news); assert(news > 25); const h = make(g.save(T0)); same(h.view().dragonCount, news);
});
test(`chances: dragons and their finishes, ${ROLLS} throws`, () => {
  const g = strong(9, 21), s = S(g), n = D.DRAGONS.map(() => 0), f = D.DRAGON_FINISHES.map(() => 0); let any = 0;
  for (let i = 0; i < ROLLS; i++) { g.startThrow(); const d = g.resolveThrow(0.5).dragon; s.air = null; if (d) { n[d.i]++; f[d.finish]++; any++; } }
  D.DRAGONS.forEach((d, i) => chance(n[i], ROLLS, 1 / d.oneIn, d.name)); D.DRAGON_FINISHES.forEach((x, i) => i && chance(f[i], any, 1 / x.oneIn, x.name)); near(C.dragonOdds().reduce((a, b) => a + b, 0), any / ROLLS, 0.01);
});

// ---------- The hatch ----------
function roll(level, luck, seed, eggs) { // hatches ROLLS eggs through the real hatch() -> counts
  const g = strong(level, seed), s = S(g), out = { pet: D.PETS.map(() => 0), finish: D.FINISHES.map(() => 0), size: D.SIZES.map(() => 0) }; s.dex.fill(1); // everything found, so the promise of a new pet stays out of it
  for (let i = 0; i < eggs; i += 3) { s.air = { level, eggs: 3, luck, taps: 0 }; s.bag.length = 0; for (const x of g.hatch()) { out.pet[x.pet.id]++; out.finish[x.finish]++; out.size[x.size]++; } }
  return out;
}
test(`chances: what the index shows for pets, finishes and sizes, ${ROLLS} plain eggs in each kind of level`, () => {
  for (const level of [0, 16, 35]) { const c = roll(level, 1, 31 + level, ROLLS); D.LEVELS[level].pets.forEach(id => chance(c.pet[id], ROLLS, 1 / D.PETS[id].oneIn, D.PETS[id].name)); same(c.pet.reduce((a, b) => a + b, 0), ROLLS);
    D.FINISHES.forEach((f, i) => i && chance(c.finish[i], ROLLS, 1 / f.oneIn, f.name)); D.SIZES.forEach((f, i) => i && chance(c.size[i], ROLLS, 1 / f.oneIn, f.name)); }
});
test(`chances: every one of the 144 sky pets against its own '1 in N', ${ROLLS} plain eggs over the 36 levels`, () => {
  const n = Math.floor(ROLLS / 108) * 3; D.LEVELS.forEach(l => { const c = roll(l.i, 1, 900 + l.i, n); l.pets.forEach(id => chance(c.pet[id], n, 1 / D.PETS[id].oneIn, D.PETS[id].name)); });
});
test(`chances: with luck x32 and x5,000 the dice do what petOdds, finishOdds and sizeOdds say, ${ROLLS} eggs each`, () => {
  for (const [level, luck] of [[4, 32], [2, 5000]]) { const c = roll(level, luck, 77 + luck, ROLLS); D.LEVELS[level].pets.forEach((id, k) => chance(c.pet[id], ROLLS, C.petOdds(level, luck)[k], D.PETS[id].name)); C.finishOdds(luck).forEach((p, i) => chance(c.finish[i], ROLLS, p, 'finish ' + i)); C.sizeOdds(luck).forEach((p, i) => chance(c.size[i], ROLLS, p, 'size ' + i)); }
});
test('luck: never lowers the chance of a rarer pet, finish or size; 2x luck is close to 2x the rarest pet', () => {
  for (const f of [l => C.petOdds(0, l), l => C.petOdds(1, l), l => C.petOdds(2, l), C.finishOdds, l => { const p = C.sizeOdds(l); return D.SIZES.map((_, i) => i).sort((a, b) => D.SIZES[a].oneIn - D.SIZES[b].oneIn).map(i => p[i]); }]) { let old = f(1); near(old.reduce((a, b) => a + b, 0), 1, 1e-9); for (let l = 2; l < 1e6; l *= 2) { const p = f(l), top = p.length - 1; assert(p[top] > old[top] && p[0] < old[0]); let a = 0, b = 0; for (let k = top; k > 0; k--) { a += p[k]; b += old[k]; assert(a >= b - 1e-12); } old = p; } }
  near(C.petOdds(0, 2)[3], 2 * C.petOdds(0, 1)[3], 0.2);
});
test('chances: \'1 in N\' of a pet in the bag is pet x finish x size; rebirth pets have none', () => {
  const g = strong(9, 1, o => { o.bag = [0 + 256 * (1 + 16 * 1), 72]; }), b = g.view().bag; const a = b.find(x => x.id === 0); near(a.oneIn, D.PETS[0].oneIn * 12 * 6, 1e-9); same(a.name, 'Big Gold Pebble Pup'); same(b.find(x => x.id === 72).oneIn, 0);
  same(D.TIERS.map(t => t.oneIn.slice(1)), [[4, 15, 1000], [3, 15, 100], [5, 20, 2000]]);
});
test('size: every hatched pet has its own height and weight, sizes of one kind never overlap, and the bag shows the same', () => {
  const g = strong(4, 8), s = S(g), seen = D.PETS.map(() => D.SIZES.map(() => [Infinity, 0])), tall = [], texts = new Set();
  for (let i = 0; i < 40000; i++) { s.air = { level: i % 36, eggs: 3, luck: 500, taps: 0 }; s.bag.length = 0; const e = g.hatch(), bag = i % 100 ? null : g.view().bag;
    for (const x of e) { const Z = D.SIZES[x.size], p = x.pet, r = x.height / (Z.h * p.natural); assert(r >= 0.88 - 1e-9 && r <= 1.12 + 1e-9, String(r)); near(x.scale, x.height / 2.6, 1e-9); near(x.kg, p.kg * (x.height / (2.6 * p.natural)) ** 5, 1e-6); same(x.weight, C.fmtWeight(x.kg)); same(x.sizeName, Z.name); assert(!Z.name || x.name.startsWith(Z.name + ' '), x.name);
      tall.push(r); const q = seen[p.id][x.size]; q[0] = Math.min(q[0], x.height); q[1] = Math.max(q[1], x.height); if (p.id === 58) texts.add(x.weight); if (bag) { const b = bag.find(y => y.uid === x.uid); same([b.size, b.height, b.scale, b.kg, b.weight, b.sizeName], [x.size, x.height, x.scale, x.kg, x.weight, x.sizeName]); } } }
  for (const row of seen) { let top = 0; for (const i of D.SIZE_ORDER) if (row[i][1]) { assert(row[i][0] > top, 'overlap'); top = row[i][1]; } }
  assert(Math.min(...tall.slice(0, 1e5)) < 0.8811 && Math.max(...tall.slice(0, 1e5)) > 1.1189); near(tall.reduce((a, b) => a + b, 0) / tall.length, 1, 0.002); assert(texts.size > 100, 'whales differ: ' + texts.size);
  near(C.petHeight({ id: 0, size: 3 }), 20, 1e-9); same(C.fmtWeight(C.petKg({ id: 0, size: 3 })), '646 t'); same(C.fmtWeight(C.petKg({ id: 0, size: 4 })), '15.7 g');
});
test('size: news and time to look at it', () => {
  const g = strong(0, 4), s = S(g), had = D.PETS.map(() => new Set()); let n = 0;
  for (let i = 0; i < 6000; i++) { s.air = { level: 0, eggs: 1, luck: 200, taps: 0 }; s.bag.length = 0; const [x] = g.hatch(), Z = D.SIZES[x.size], best = Math.max(1, ...[...had[x.pet.id]].map(k => D.SIZES[k].x)); same(x.newSize, Z.x > 1 && !had[x.pet.id].has(x.size)); if (!x.isNew && Z.x > best) { assert(x.better); n++; } had[x.pet.id].add(x.size); assert(x.show - x.stop >= (D.TUNE.show.size[Z.key] || 0) - 1e-9 && x.show <= 8); }
  assert(n > 6); const row = g.view().index[0].levels[0].pets[0]; same(row.sizes, D.SIZES.map((_, k) => k === 0 || had[row.id].has(k)));
});
test('silhouettes: only pets of that level, the real one last, never stops next to a rarer one; the show stays short', () => {
  for (let i = 0; i < 1500; i++) { const l = i % 36, g = strong(l, i + 1, o => { o.up.double = i % 3 ? 1 : 0; o.up.triple = i % 3 > 1 ? 1 : 0; }), ids = D.LEVELS[l].pets; g.aim(l); const e = egg(g).eggs;
    e.forEach((x, k) => { same(x.order[x.order.length - 1], x.pet.id); assert(x.order.every(id => ids.includes(id)) && x.order.length >= 12); same(new Set(x.order).size, 4); x.order.forEach((id, n) => n && assert(id !== x.order[n - 1])); const prev = x.order[x.order.length - 2]; same(prev, x.pet.id === ids[0] ? ids[1] : ids[0]);
      if (k) assert(x.stop > e[k - 1].stop); assert(x.show > x.stop && x.show <= 8 && x.show >= 4 && x.show === e[0].show, String(x.show)); }); }
});
test('promise: never more than 5 throws in a row at a level with missing pets without a new pet or a better look', () => {
  let worst = 0; for (let s = 1; s <= 60; s++) { const l = s % 36, g = strong(l, s); g.aim(l); let dry = 0; for (let n = 0; n < 200 && S(g).aim === l; n++) { const sure = g.view().index[Math.floor(l / 3)].levels[l % 3].sure, e = egg(g).eggs; dry = e.some(x => x.isNew || x.better) ? 0 : dry + 1; assert(sure >= 1 && (sure > 1 || dry === 0), 'the index says how many throws at most'); worst = Math.max(worst, dry); } same(S(g).aim, null, 'all four found'); }
  assert(worst <= 5 && worst >= 4, String(worst));
});
test('cap: a freak early egg helps a lot, earns more as you climb, and never earns past the cap', () => {
  const id = D.LEVELS[0].pets[3], full = D.PETS[id].inc * 30 * 15, code = id + 256 * (9 + 16 * 3), g = level => strong(level, 1, o => { o.bag = [code]; }).view(); // TITANIC Galaxy Secret from the ground
  let last = 0; for (let l = 0; l < 36; l++) { const v = g(l), inc = v.income; assert(inc >= last && inc <= full + 1e-6, String(l)); same(v.bag[0].capped, inc < full - 1e-6); near(v.bag[0].full, full, 1e-9); near(v.bag[0].inc, Math.min(full, D.commonInc(l) * (30 + 30 * Math.min(1, l / 9))), 1e-9); last = inc; } near(last, full, 1e-9);
});

// ---------- My Pets ----------
test('pen: starts with 5 places, fills itself with the best pets', () => {
  const g = strong(9, 1, o => { o.bag = [0, 1, 2, 5, 6, 7, 8]; }), v = g.view(); same([v.pen.slots, v.pen.used], [5, 5]); const inc = v.bag.map(b => b.inc); assert(inc.every((x, i) => !i || x <= inc[i - 1])); same(v.bag.map(b => b.inPen), [true, true, true, true, true, false, false]); same(v.pen.gain, inc[5]); near(v.income, inc.slice(0, 5).reduce((a, b) => a + b), 1e-9); same(v.companion.uid, v.bag[0].uid);
});
test('pen: put in, take out, equip best; hand-picked pets never overfill it', () => {
  const g = strong(9, 1, o => { o.bag = [0, 1, 2, 5, 6, 7, 8]; }), id = () => g.view().bag; const worst = id()[6].uid, best = id()[0].uid; g.putIn(worst); same(g.view().bag.find(b => b.uid === worst).inPen, true); same(g.view().pen.used, 5); g.takeOut(best); same(g.view().bag.find(b => b.uid === best).inPen, false); assert(g.view().pen.byHand);
  for (const b of id()) g.putIn(b.uid); same(g.view().pen.used, 5); const h = make(g.save(T0)); same(h.view().bag.map(b => [b.id, b.inPen, b.choice]), g.view().bag.map(b => [b.id, b.inPen, b.choice])); g.equipBest(); same(g.view().bag.slice(0, 5).every(b => b.inPen), true); same(g.view().pen.byHand, false); same(g.putIn(9999).ok, false);
});
test('sell: spares only, never a locked one, one from the pen by mistake, or the last pet', () => {
  const g = strong(9, 1, o => { o.bag = [0, 1, 2, 5, 6, 7, 8, 9]; }), v = g.view(), safe = v.bag[7].uid; g.lock(safe, true); same(g.sell(safe).ok, false); const want = g.view().spares; same(want.n, 2); const cash = S(g).cash, r = g.sell(); same([r.n, g.view().bag.length], [2, 6]); near(S(g).cash - cash, r.cash, 1e-9); near(r.cash, want.cash, 1e-9); same(g.view().petCount, 8, 'the index remembers');
  same(g.sell().ok, false); g.lock(safe, false); g.view().bag.forEach(b => g.takeOut(b.uid)); same(g.view().spares.n, 5); g.sell(); same(g.view().bag.length, 1, 'the best one stays'); const one = strong(9, 1, o => { o.bag = [0]; }); same(one.sell(one.view().bag[0].uid).ok, false);
});
test('full bag: the weakest unlocked spare goes, locked pets and the pen stay, rebirth pets always fit', () => {
  const g = strong(1, 9, o => { o.bag = Array(100).fill(5); o.bag[50] = 0; o.bag[51] = 0 + (1 << 14); }); g.aim(0); const r = egg(g).eggs[0]; same(g.view().bag.length, 100); same([r.sold.n, r.sold.cash], [1, D.PETS[0].inc * 20]); assert(g.view().bag.some(b => b.id === 0 && b.lock)); assert(g.view().bag.some(b => b.uid === r.uid));
  const h = strong(1, 9, o => { o.bag = Array(100).fill(5 + (1 << 14)); }); h.aim(0); same(egg(h).eggs[0].sold.self, true); same(h.view().bag.length, 100);
  const k = strong(9, 9, o => { o.bag = Array(100).fill(5 + (1 << 14)); }); assert(k.rebirth().ok); same(k.view().bag.length, 101); assert(k.view().bag.some(b => b.id === 72 && b.lock)); const back = make(k.save(T0)); same(back.view().bag.length, 101);
});
test('index: 12 pages of 3 levels, gems for finishes and sizes, a finished page gives clovers once', () => {
  const g = strong(9, 1, o => { o.bag = [0, 0 + 256 * 3, 0 + 256 * 16 * 2]; }), row = g.view().index[0].levels[0].pets[0]; same(row.finishes.map(Number).join(''), '1001000000'); same(row.sizes, [true, false, true, false, false, false, false, false]); same(g.view().index.map(p => p.levels.length).join(''), '333333333333'); same(g.view().index[0].levels[0].canAim, true); same(g.view().index[4].levels[0].reached, false);
  const h = strong(9, 3); let won = 0; for (const l of [0, 1, 2]) { h.aim(l); for (let n = 0; n < 30 && S(h).aim === l; n++) egg(h).eggs.forEach(x => { won += x.clovers; if (x.clovers) assert(x.pageDone); }); } same(won, 3); same(h.view().index[0].done, true);
});

// ---------- Clover, goals, rebirth, away ----------
test('clover: x10 for one throw, at most one, spent only when the egg flies', () => {
  const g = strong(9, 2, o => { o.clovers = 1; }); g.startThrow(); same(g.clover(true), { ok: true, on: true, left: 0, luck: 10, title: 3, name: 'MEGA LUCKY' }); g.clover(false); same(g.view().clovers, 1); g.clover(true); same(g.resolveThrow(0.5).clover, true); same(g.view().clovers, 0); g.hatch(); g.startThrow(); same(g.clover(true).ok, false); same(g.resolveThrow(0.5).luck, 1);
});
test('goals: the starter list runs in order and pays when claimed', () => {
  const g = make(''); same(g.view().goal.text, 'Lift 5 times'); same(g.claim('goal').ok, false); for (let i = 0; i < 5; i++) g.tapLift(); assert(g.view().goalReady); const c = S(g).cash, r = g.claim('goal'); assert(r.ok && S(g).cash === c + r.cash); same(g.view().goal.text, 'Throw an egg');
});
test('goals: after the list there is always exactly one with a picture, and it can be finished', () => {
  let done = 0; const kinds = new Set();
  for (const seed of [1, 5, 8]) { const g = strong(3, seed, o => { o.cash = 1e6; }); for (let i = 0; i < 250; i++) { const q = g.view().goal; assert(q && q.text && q.pic && q.at, 'a goal'); assert(q.part >= 0 && q.part <= 1); kinds.add(q.pic.split(':')[0]); for (let k = 0; k < 40; k++) g.tapLift(); g.tick(5); if (g.view().rebirth.ready) g.rebirth(); else egg(g, 0.95); if (q.level !== undefined) { g.aim(q.level); egg(g); g.aim(null); } g.buy('bar'); g.buy('trail'); g.buy('power'); if (g.view().goalReady) { g.claim('goal'); done++; } } }
  assert(done > 110, String(done)); assert(kinds.size >= 4, [...kinds].join());
});
test('rebirth: opens at Low Orbit in this run, keeps and resets the right things', () => {
  same(strong(8).rebirth().why, 'height'); const g = strong(9, 1, o => { o.cash = 5e5; o.trails = [0, 1]; o.up.bar = 4; o.up.power = 2; o.up.slots = 1; o.up.double = 1; o.up.auto = 1; o.bag = [0, 1]; o.clovers = 3; });
  assert(g.view().rebirth.ready); const r = g.rebirth(), s = S(g); same([r.ok, r.n, r.pet.name], [true, 1, 'Phoenix Chick']); same([s.cash, s.strength, s.up.bar, s.run], [0, 0, 0, 0]); same([s.up.power, s.up.slots, s.up.double, s.up.auto, s.clovers, s.trails.length, s.bag.length], [2, 1, 1, 1, 3, 2, 3]); same(g.view().best.level, 9); assert(r.str > 1 && r.cash > 1); same(g.rebirth().ok, false);
  assert(g.aim(9).ok, 'places reached before stay open'); toss(g); assert(!g.view().rebirth.ready, 'an aimed throw does not open the next rebirth');
});
test('rebirth: one section further each time, pets at 1 2 3 5 7 10, multipliers never fall', () => {
  const g = strong(35, 1, o => { o.strength = 1e50; }), got = []; let str = 1, need = 0; for (let n = 1; n <= 14; n++) { const a = g.view().rebirth; assert(a.need > need); need = a.need; S(g).run = need; const r = g.rebirth(); assert(r.ok && r.str > str); str = r.str; if (r.pet) got.push(n); } same(got, [1, 2, 3, 5, 7, 10]);
});
test('away: 25% speed, at most 10 minutes of income, shown as a pile, short breaks just paid', () => {
  const o = JSON.parse(strong(9, 1, x => { x.bag = [0]; }).save(T0)), inc = D.PETS[0].inc, away = s => make(o, 1, T0 + s * 1000).view(); same([away(30).pile, away(600).pile, away(2400).pile, away(1e7).pile, away(-5000).pile], [0, inc * 150, inc * 600, inc * 600, 0]); near(away(30).cash, inc * 7.5, 1e-9);
  const g = make(o, 1, T0 + 1e9); same(g.claim('away'), { ok: true, cash: inc * 600, clovers: 0 }); same(g.claim('away').ok, false);
});

// ---------- Saves ----------
const oldSave = o => JSON.stringify(Object.assign({ v: 2, rebirths: 0, coins: 0, strength: 0, curls: 0, best: 0, throws: 0, perfect: 0, up: { db: 0, auto: 0, arm: 0, slots: 0, luck: 0, magnet: 0 }, trail: 0, trails: [0], inv: [], dex: [], t: T0, done: false }, o));
const OLD_H = [0, 30, 150, 800, 4e3, 2e4, 1e5, 5e5, 2.5e6, 1.2e7, 6e7, 3e8], V3_H = [0, 100, 1500, 12e3, 1e5, 8e5, 6.5e6, 5e7, 4e8, 3.2e9, 2.5e10, 2e11], HOME = [0, 0, 1, 1, 2, 3, 4, 5, 7, 8, 9, 11]; // section that an old place became
const place = (H, h) => H.filter(x => h >= x).length - 1, sectionOf = p => D.LEVELS[C.levelOf(p)].section;
function keeps(old) { // the promises of the conversion, for any old save
  const g = make(old), s = S(g), o = JSON.parse(old), map = i => (o.v >= 2 ? i : i >= 48 ? 72 + i - 48 : Math.floor(i / 4) * 6 + i % 4), ids = [...new Set([...o.inv, ...o.dex].map(map))];
  same(g.status, 'migrated'); for (const id of ids) { assert(s.dex[id], 'pet ' + id); assert(s.bag.some(b => b.id === id), 'pet in the bag ' + id); } for (const i of o.trails) assert(s.trails.includes(i), 'trail ' + i);
  same([s.trail, s.rebirths, s.throws, s.lifts], [o.trail, o.rebirths, o.throws, o.curls]); same(sectionOf(s.best), HOME[place(OLD_H, o.best)], 'best place'); if (o.best) assert(g.view().reach <= s.best * (1 + 1e-9) + 2, 'the next throw is not above the best');
  assert(s.cash <= 3 * D.BARS[Math.min(11, s.up.bar + 1)].cost); for (const k in s.up) assert(s.up[k] <= D.UPGRADES[k].costs.length); assert(g.view().goal); assert(Number.isFinite(g.view().income)); return g;
}
test('old save, brand new', () => same(keeps(oldSave({})).view().goal.text, 'Lift 5 times'));
test('old save, middle: same place, every copy kept, passed goals are skipped', () => {
  const g = keeps(oldSave({ coins: 8e8, strength: 9000, curls: 420, best: 5e4, throws: 14, rebirths: 1, up: { db: 4, auto: 9, arm: 5, slots: 1, luck: 2, magnet: 3 }, trail: 2, trails: [0, 1, 2], inv: [12, 12, 12, 13, 24, 24, 30], dex: [12, 13, 24, 30, 7] })), v = g.view();
  same(v.bag.map(b => b.id).sort((a, b) => a - b), [7, 12, 12, 12, 13, 24, 24, 30, 72]); same([v.petCount, v.bar, v.best.level >= 9], [6, 4, true]); assert(v.pen.slots >= 5);
});
test('old save, maxed: nothing lost, levels fit the new limits', () => {
  const dex = [...Array(78).keys()], inv = []; for (let i = 0; i < 60; i++) inv.push(66 + i % 12);
  const g = keeps(oldSave({ coins: 1e22, strength: 1e14, curls: 1e5, best: 4e15, throws: 900, perfect: 90, rebirths: 14, up: { db: 11, auto: 20, arm: 15, slots: 7, luck: 10, magnet: 20 }, trail: 11, trails: [...Array(12).keys()], inv, dex, done: true })); same([g.view().petCount, g.view().best.level >= 33, g.view().bag.length], [78, true, 100]);
});
test('old save, version 1: 4 pets per place are renumbered, rebirth pets too', () => {
  const o = JSON.parse(oldSave({ best: 2e5, strength: 3e4, throws: 9, rebirths: 2, curls: 99, up: { db: 3, auto: 1, arm: 2, slots: 0, luck: 0, magnet: 1 }, inv: [0, 5, 5, 47, 48], dex: [0, 5, 47, 48, 53] })); delete o.v;
  same([...new Set(keeps(JSON.stringify(o)).view().bag.map(b => b.id))].sort((a, b) => a - b), [0, 7, 69, 72, 73, 77]);
});
test('old save, version 3: stars become Gold, height and pets stay', () => {
  const o = { v: 3, t: T0, coins: 900, strength: 5e4, lifts: 300, best: 9e5, runBest: 2e4, throws: 60, perfect: 4, rebirths: 1, up: { bar: 3, arm: 2, magnet: 1, luck: 1, slots: 2, auto: 3 }, trail: 1, trails: [0, 1], pets: { 0: 0, 8: 3, 77: 5 }, paws: [], gifts: [], goal: 5, look: { skin: 2, hair: 3 } }, g = make(JSON.stringify(o)), v = g.view();
  same(g.status, 'migrated'); same(v.bag.map(b => [b.id, b.finish]).sort((a, b) => a[0] - b[0]), [[0, 0], [8, 1], [72, 0], [77, 1]]); same(sectionOf(S(g).best), 3); same([v.look.skin, v.look.hair, S(g).up.auto, S(g).trail], [2, 3, 1, 1]); assert(S(g).run <= S(g).best);
  for (let e = 0; e < 13; e += 0.05) { const h = 10 ** e; same(sectionOf(S(make(Object.assign({}, o, { best: h }))).best), HOME[place(V3_H, h)], 'v3 ' + h); }
});
test('old save: the place is kept at every height, and higher stays higher', () => {
  let last = -1; for (let e = 0; e < 9.5; e += 0.02) { const h = Math.round(10 ** e), n = S(make(oldSave({ best: h, throws: 1 }))).best; same(sectionOf(n), HOME[place(OLD_H, h)], String(h)); assert(n >= last, String(h)); last = n; }
});
test('old save, 4 sizes: Big, HUGE and Colossal (now TITANIC) stay, every pet gets a height once and keeps it, no gem is lost', () => {
  const old = JSON.parse(strong(9, 1).save(T0)); delete old.dex2; const code = (id, fin, size, lock, choice) => id + 256 * (fin + 16 * (size + 4 * ((lock ? 1 : 0) + 2 * (choice || 0)))); // as it was written before the eight sizes
  old.bag = [code(0, 0, 0), code(1, 9, 1, true, 1), code(2, 1, 2, false, 2), code(3, 0, 3), code(0, 0, 0)]; const gem = [1, 1 << 9 | 1 | 1 << 17, 3 | 1 << 18, 1 | 1 << 19 | 1 << 17]; old.dex = D.PETS.map((_, i) => (gem[i] || 0).toString(36).padStart(4, '0')).join('');
  const g = make(JSON.stringify(old)), v = g.view(), by = id => v.bag.find(b => b.id === id); same(g.status, 'loaded'); same([0, 1, 2, 3].map(id => by(id).name), ['Pebble Pup', 'Big Galaxy Lawn Bunny', 'HUGE Gold Puddle Duck', 'TITANIC Golden Hamster']); same([by(1).lock, by(1).choice, by(2).choice], [true, 1, 2]);
  assert(by(3).inc >= D.PETS[3].inc * 8, 'nobody earns less'); same(v.index[0].levels[0].pets.concat(v.index[0].levels[1].pets, v.index[0].levels[2].pets).find(p => p.id === 3).sizes, [true, true, false, true, false, false, false, false]);
  v.bag.forEach(b => assert(b.height > 0 && b.weight)); const twins = v.bag.filter(b => b.id === 0); assert(twins[0].height !== twins[1].height, 'twins differ'); const h = v.bag.map(b => b.height), again = make(g.save(T0)); same(again.view().bag.map(b => b.height), h); assert(JSON.parse(g.save(T0)).bag.every(n => Number.isInteger(n) && n < 2 ** 26));
  // Every number a pet can have goes through the save unchanged.
  for (let i = 0; i < 3000; i++) { const o = { id: i % 150, finish: i % 10, size: i % 8, tall: 1 + i % 127, lock: i % 2 > 0, choice: i % 3 }, h2 = strong(35, 1, q => { q.bag = [0]; }); S(h2).bag[0] = Object.assign({ uid: 1 }, o); const b = S(make(h2.save(T0))).bag[0]; delete b.uid; same(b, o); if (i > 400) i += 6; }
});
test('broken saves: never throw, never NaN, keep whatever is readable', () => {
  for (const s of ['', null, undefined]) same(make(s).status, 'new'); for (const s of ['{', 'null', '[]', '42', '"x"', 'undefined', '{"v":2,', '\u0000']) { const g = make(s); same(g.status, 'broken', s); same(g.view().goal.text, 'Lift 5 times'); }
  const bad = { v: 4, t: 'x', cash: -5, strength: null, best: 'high', run: 1e99, throws: 3.7, rebirths: -2, up: { bar: 99, power: 'x', cash: NaN, luck: -4 }, trail: 55, trails: [3, 3, 'a', -1, 99], bag: [5, -1, 'x', 1e9, 255, null, 3.5, 7], dex: 'zzzz!!', met: 'z?1', dry: 'x9', pages: [1, 1, 44], goal: 1e9, next: { kind: 'constructor' }, air: { level: 77 }, aim: 40, look: 5, pile: Infinity };
  const g = make(bad), s = S(g); same(g.status, 'repaired'); same([s.up.bar, s.trails, s.bag.map(b => b.id), s.cash, s.pages, s.air, s.throws, s.aim], [11, [3], [5, 7], 0, [1], null, 3, null]); assert(g.view().goal.at && g.view().goal.text, 'a made-up goal kind is replaced');
  for (let i = 0; i < 20; i++) { g.tapLift(); g.tick(1); egg(g, 0.5); if (g.view().goalReady) g.claim('goal'); } assert(!/NaN/.test(g.save(T0))); for (const k of ['cash', 'strength', 'best', 'run', 'pile', 't']) assert(Number.isFinite(JSON.parse(g.save(T0))[k]), k);
});
test('broken saves: random damage to a real save never crashes', () => {
  const dice = C.rng(99), good = [oldSave({ coins: 5e5, strength: 900, best: 5e4, throws: 14, inv: [12, 13], dex: [12, 13] }), strong(14, 1, o => { o.bag = [0, 8, 300, 9000]; }).save(T0)], junk = [null, -1, 'x', [], {}, 1e308, true, 0.5, undefined];
  for (let n = 0; n < 800; n++) { const o = JSON.parse(good[n % 2]), ks = Object.keys(o); for (let i = 0; i < 3; i++) o[ks[Math.floor(dice() * ks.length)]] = junk[Math.floor(dice() * junk.length)]; const g = make(o, n + 1); g.tapLift(); g.tick(1); if (g.view().air) g.hatch(); egg(g, dice()); assert(Number.isFinite(g.view().cash) && Number.isFinite(g.view().income)); assert(['loaded', 'repaired', 'migrated', 'broken'].includes(g.status)); make(g.save(T0)); }
});
test('save and load again gives exactly the same game, and stays small', () => {
  const a = make('', 21); for (let i = 0; i < 400; i++) { for (let k = 0; k < 20; k++) a.tapLift(); a.tick(4); if (a.view().rebirth.ready) a.rebirth(); egg(a, i % 10 / 10); a.buy('bar'); a.buy('trail'); a.buy('power'); a.buy('double'); a.buy('triple'); if (a.view().goalReady) a.claim('goal'); }
  a.lock(a.view().bag[3].uid, true); a.takeOut(a.view().bag[1].uid); a.setLook({ skin: 2, hair: 5, gentle: true, other: 1 }); const text = a.save(T0), b = make(text); same(b.status, 'loaded'); same(b.save(T0), text); same(b.view().income, a.view().income); same(b.view().bag.length, 100); assert(text.length < 3000, String(text.length)); same(b.view().bag.map(x => [x.uid > 0, x.height, x.weight]), a.view().bag.map(x => [x.uid > 0, x.height, x.weight]), 'every pet is as tall as before'); same(b.view().index.flatMap(p => p.levels.flatMap(l => l.pets.map(q => q.sizes.map(Number).join('')))), a.view().index.flatMap(p => p.levels.flatMap(l => l.pets.map(q => q.sizes.map(Number).join('')))));
});
test('same dice, same game', () => { const run = () => { const g = make('', 77); for (let i = 0; i < 30; i++) { g.tapLift(); egg(g, 0.8); g.tick(3); } return g.save(T0); }; same(run(), run()); });
test('view: numbers are fresh, badges and arrow agree', () => {
  const g = strong(9, 1, o => { o.cash = 1e5; o.bag = [0]; }), v = g.view(); same(v.shop.filter(r => r.key === 'power' || r.key === 'slots').map(r => [r.now, r.then]), [['+0%', '+30%'], ['5', '6']]); assert(v.nextBar.can && v.badge.pad && v.badge.trails); same(v.next, 'portal'); g.tick(1); assert(g.view().cash > 1e5); const w = make('').view(); same([w.show.throw, w.show.shop, w.show.trails, w.show.auto, w.show.index, w.next], [false, false, false, false, false, null]);
});

test('goals: a height out of reach points at the LIFT button; Auto Lift is offered even to somebody who never lifts', () => {
  const g = strong(5, 1, o => { o.goal = D.GOALS.findIndex(q => q.need[0] === 'level' && q.need[1] === 6); }); same(g.view().goal.at, 'lift'); S(g).strength = D.LEVELS[6].power; same(g.view().goal.at, 'throw');
  const h = make('', 3); for (let i = 0; i < 12; i++) { assert(!h.view().show.auto); egg(h, 0.5); } assert(h.view().show.auto);
});
test('random buttons in any order: nothing breaks, nothing turns negative, the save always loads', () => {
  for (let s = 1; s <= 40; s++) {
    let g = s % 2 ? make('', s) : strong(s % 36, s, o => { o.cash = 10 ** (s % 12); o.bag = Array.from({ length: s * 2 }, (_, i) => i * 3 % 150 + 256 * (i % 10)); o.clovers = 3; }); const dice = C.rng(s * 7), any = n => Math.floor(dice() * n), uid = () => { const b = g.view().bag; return b.length ? b[any(b.length)].uid : 1; };
    const keys = [...Object.keys(D.UPGRADES), 'trail', 'x'], acts = [() => g.tapLift(), () => g.tick(dice() * 3), () => g.startThrow(), () => g.clover(dice() < 0.5), () => g.cancelThrow(), () => g.resolveThrow(dice()), () => g.boost(any(7)), () => g.dragonLuck(), () => g.hatch(), () => g.aim(dice() < 0.3 ? null : any(40) - 2), () => g.buy(keys[any(keys.length)]), () => g.buy('trail', any(22)), () => g.wear(any(20)), () => g.rebirth(), () => g.claim(dice() < 0.5 ? 'goal' : 'away'), () => g.putIn(uid()), () => g.takeOut(uid()), () => g.equipBest(), () => g.lock(uid()), () => g.sell(uid()), () => dice() < 0.1 && g.sell(), () => g.setLook({ auto: dice() < 0.5, multi: dice() < 0.5 }), () => { g.leave(T0); g.resume(T0 + dice() * 1e6); }, () => { g = make(g.save(T0), s + 1); assert(g.status === 'loaded', g.status); }];
    for (let i = 0; i < 1500; i++) { const k = any(acts.length); acts[k](); if (i % 5 === 0) { const v = g.view(), z = v.save; for (const x of [v.cash, v.strength, v.income, v.clovers, v.pile, v.reach, z.best, z.run, v.goalPay]) assert(Number.isFinite(x) && x >= 0, `button ${k}: ${x}`); assert(v.pen.used <= v.pen.slots && v.bag.length <= 106 && v.goal && z.run <= z.best); same(v.bag.filter(b => b.inPen).length, v.pen.used); } }
  }
});

// ---------- Pace ----------
test('pace: 14 simulated players: Double, first rebirth, Triple, last section on time; a lucky start does not finish the game', () => {
  const { play, KINDS, first, med } = require('./sim/run.js'), many = (n, gift, m) => { const a = []; for (let i = 0; i < n; i++) a.push(play(500 + i, KINDS.casual, m || 95, gift)); return a; };
  const r = many(14), t = [first(r, 'buy', 'double'), first(r, 'rebirth', 1), first(r, 'buy', 'triple'), first(r, 'level', 33)].map(med), text = t.map(x => x.toFixed(1)).join(' '); assert(t[0] < t[1] && t[1] >= 7.5 && t[1] <= 12 && t[2] < t[1] + 8 && t[3] >= 58 && t[3] <= 90, text);
  const lucky = med(first(many(8, (g, s) => { for (let i = 0; i < 3; i++) s.bag.push(Object.assign(pet(D.LEVELS[0].pets[3], 9, 3), { uid: 1e4 + i })); g.equipBest(); }), 'level', 33)); assert(lucky > 0.75 * t[3], `lucky start: ${lucky.toFixed(1)} against ${t[3].toFixed(1)} minutes`);
});

let bad = 0, n = 0;
for (const [name, fn] of tests) { if (process.argv[2] && !name.includes(process.argv[2])) continue; n++; const t = Date.now(); try { fn(); console.log('ok    ' + name + (Date.now() - t > 1500 ? `  (${((Date.now() - t) / 1000).toFixed(1)} s)` : '')); } catch (e) { bad++; console.log('FAIL  ' + name + '\n      ' + String(e.stack).split('\n').slice(0, 9).join('\n      ')); } }
console.log(`\n${n - bad} of ${n} passed`);
process.exitCode = bad ? 1 : 0;
