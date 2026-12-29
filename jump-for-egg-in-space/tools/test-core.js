// Tests for src/data.js and src/core.js. Run: node tools/test-core.js   (no packages needed)
'use strict';
const assert = require('assert');
const D = require('../src/data.js'), C = require('../src/core.js');
const T0 = 1.8e12; // a fixed "now"
const tests = []; const test = (name, fn) => tests.push([name, fn]);
const make = (save, seed, now) => C.create(save, now === undefined ? T0 : now, { rng: C.rng(seed || 1) });
const v3 = o => Object.assign({ v: 3, t: T0, coins: 0, strength: 0, lifts: 0, best: 0, runBest: 0, throws: 0, perfect: 0, rebirths: 0, up: {}, trail: 0, trails: [0], pets: {}, paws: [], gifts: [], goal: D.GOALS.length }, o);
const same = (a, b, msg) => assert.deepStrictEqual(a, b, msg);
function egg(g, place, power) { assert(g.startThrow(place).ok, 'throw starts'); const r = g.resolveThrow(power === undefined ? 0.95 : power); return Object.assign({}, r, { egg: g.hatch() }); }

// ---------- Tables ----------
test('tables: 12 places, 12 weights, 12 trails, 78 pets with 18 bodies, none twice in a place', () => {
  same([D.PLACES.length, D.BARS.length, D.TRAILS.length, D.PETS.length], [12, 12, 12, 78]);
  same(new Set(D.PETS.map(p => p.body)).size, 18);
  same(new Set(D.PETS.map(p => p.name)).size, 78);
  D.PETS.forEach((p, i) => { same(p.id, i); same(new Set(p.colors).size, 3, p.name); p.colors.forEach(c => assert(/^#[0-9A-F]{6}$/i.test(c), p.name + c)); });
  for (let z = 0; z < 12; z++) same(new Set(D.PETS.filter(p => p.place === z).map(p => p.body)).size, 6, D.PLACES[z].name);
  same(D.BARS.map(b => b.gain), [1, 3, 8, 20, 50, 130, 350, 900, 2400, 6500, 18000, 50000]);
  same(D.PLACES.map(p => p.h), [0, 100, 1500, 12e3, 1e5, 8e5, 6.5e6, 5e7, 4e8, 3.2e9, 2.5e10, 2e11]);
  same(D.GOALS.length, 20);
});
test('tables: every price list rises', () => {
  for (const [k, u] of Object.entries(D.UPGRADES)) u.costs.forEach((c, i) => assert(!i || c > u.costs[i - 1], k + i));
  D.TRAILS.forEach((t, i) => assert(!i || (t.cost > D.TRAILS[i - 1].cost && t.mult > D.TRAILS[i - 1].mult)));
});
test('tables: saved ids still mean the same pets as in the old game', () => {
  const src = require('fs').readFileSync(require('path').join(__dirname, '../game.js'), 'utf8');
  const a = src.indexOf('const ZONES = ['), b = src.indexOf('const INV_MAX');
  if (a < 0 || b < 0) return; // the old game.js has been removed
  const old = require('vm').runInNewContext(src.slice(a, b) + ';PETS.map(p => p.n)', {});
  // Only these were renamed, on purpose (DESIGN.md milestone 5).
  const renamed = [10, 16, 22, 28, 35, 58, 59, 71];
  same([...old].map((n, i) => (n === D.PETS[i].name ? -1 : i)).filter(i => i >= 0), renamed);
});

// ---------- Numbers ----------
test('fmt: short, rounded down, never NaN', () => {
  const t = { 0: '0', 7.9: '7', 999: '999', 1000: '1K', 1234: '1.23K', 1500: '1.5K', 12345: '12.3K', 999999: '999K', 1e6: '1M', 2.5e10: '25B', 1.3e12: '1.3T', 1e15: '1Qa', 999999999999: '999B', 1e30: '1No', 1e33: '1Dc' };
  for (const k in t) same(C.fmt(+k), t[k], k);
  same(C.fmt(NaN), '0'); same(C.fmt(-5), '0'); same(C.fmt(undefined), '0'); same(C.fmt(Infinity), '∞'); assert(/^\d\.?\d*e\d+$/.test(C.fmt(1e45)));
  same(C.fmtRate(6.66), '6.6'); same(C.fmtRate(2), '2'); same(C.fmtRate(1500), '1.5K');
});
test('fmt: every price shows exactly as it is', () => {
  const back = s => { const m = /^([\d.]+)([A-Za-z]*)$/.exec(s); return +m[1] * 1000 ** ['', 'K', 'M', 'B', 'T', 'Qa'].indexOf(m[2]); };
  const all = [...Object.values(D.UPGRADES).flatMap(u => u.costs), ...D.TRAILS.map(t => t.cost)];
  for (const c of all) assert(Math.abs(back(C.fmt(c)) - c) <= c * 1e-9, c + ' ' + C.fmt(c));
});
test('fmtHeight: metres, then kilometres', () => {
  same([0, 34, 1500, 12e3, 8e5, 6.5e6, 5e7, 2e11].map(C.fmtHeight), ['0 m', '34 m', '1,500 m', '12 km', '800 km', '6,500 km', '50,000 km', '200M km']);
});
test('heights: position and height are each other\'s inverse, places start on whole numbers', () => {
  D.PLACES.forEach((p, z) => { assert(Math.abs(C.heightPos(p.h) - z) < 1e-9, p.name); same(C.placeOf(p.h), z); if (z) same(C.placeOf(p.h - 1), z - 1); });
  for (let p = 0.05; p < 11.95; p += 0.1) { assert(Math.abs(C.heightPos(C.posHeight(p)) - p) < 1e-6, String(p)); same(C.placeOf(C.posHeight(p)), Math.floor(p)); }
  assert(C.heightPos(1e30) < 12); same(C.skyY(D.PLACES[3].h), 126);
});

// ---------- Lifting and buying ----------
test('lift: x2 on the mat, every 10th is a mega lift worth 5', () => {
  const g = make(''); let sum = 0;
  for (let i = 1; i <= 10; i++) { const r = g.tapLift(true); same(r.beat, i); same(r.mega, i === 10); sum += r.gain; }
  same(sum, 9 * 2 + 10); same(g.view().strength, 28); same(g.tapLift(false).gain, 1);
});
test('buy: price is taken, level goes up, and it says why not', () => {
  const g = make(v3({ coins: 460, best: 200, throws: 3 }));
  same(g.buy('bar'), { ok: true, key: 'bar', level: 1, cost: 50 });
  same(g.view().coins, 410); same(g.view().perLift, 3);
  same(g.buy('bar').ok, true); same(g.view().coins, 10);
  same(g.buy('bar').why, 'coins'); same(g.buy('arm').why, 'locked'); same(g.buy('nonsense').why, 'unknown'); same(g.buy('__proto__').why, 'unknown'); same(g.buy('trail', 99).why, 'max');
  same(g.view().coins, 10);
});
test('buy: stops at the last level', () => {
  const g = make(v3({ coins: 1e50, best: 3e11 }));
  for (const [k, u] of Object.entries(D.UPGRADES)) { for (let i = 0; i < u.costs.length; i++) assert(g.buy(k).ok, k); same(g.buy(k).why, 'max'); }
  for (let i = 1; i < 12; i++) assert(g.buy('trail').ok);
  same(g.buy('trail').why, 'max');
  const v = g.view(); assert(v.shop.every(r => r.cost === null && !r.can)); same(v.nextTrail, -1); same(v.perLift, 50000 * 7.5);
});
test('trails: the best owned one gives the power, any owned one can be worn', () => {
  const g = make(v3({ coins: 2000, best: 200, trails: [0] }));
  assert(g.buy('trail').ok && g.buy('trail').ok);
  same(g.view().trail, 2); same(g.view().perLift, 1.45);
  assert(g.equip(0).ok); same(g.view().perLift, 1.45); same(g.equip(7).ok, false); same(g.buy('trail', 1).why, 'owned');
});
test('auto lift: half a lift a second for each level', () => {
  const g = make(v3({ up: { auto: 2 }, best: 2e4 })); let n = 0;
  for (let i = 0; i < 100; i++) { const r = g.tick(0.1); if (r) n += r.n; }
  assert(n === 10 || n === 9, String(n)); same(g.view().strength, n);
});
test('tick: pays income, ignores nonsense', () => {
  const g = make(v3({ pets: { 0: 0 } })); g.tick(1); same(g.view().coins, 2);
  g.tick(-5); g.tick(NaN); g.tick(undefined); same(g.view().coins, 2);
  g.tick(1e9); same(g.view().coins, 12); // one frame can never be a long holiday
});

// ---------- Throwing ----------
test('throw: first egg lands in the Backyard and hatches a new pet', () => {
  const g = make(''); for (let i = 0; i < 12; i++) g.tapLift(true);
  same(g.startThrow(3).ok, false); const r = egg(g, null);
  same(r.place, 0); same(r.egg.isNew, true); same(r.newPlace, true); same(r.egg.full, true); same(g.view().petCount, 1);
  assert(g.view().income > 0 && g.view().coins > 0);
});
test('throw: a better bounce goes higher; perfect and great are named', () => {
  const at = p => { const g = make(v3({ strength: 1e4, throws: 1 }), 5); g.startThrow(); return g.resolveThrow(p); };
  assert(at(0).h < at(0.4).h && at(0.4).h < at(0.75).h && at(0.75).h < at(1).h);
  same([0, 0.69, 0.7, 0.89, 0.9, 1].map(C.grade), [0, 0, 1, 1, 2, 2]);
  assert(at(1).h <= 1e4 * 1.25 * 1.05 && at(0).h >= 1e4 * 0.55 * 0.95);
});
test('throw: order is enforced, a second egg cannot fly', () => {
  const g = make(''); same(g.resolveThrow(1), null); same(g.hatch(), null); same(g.pickup(0), null);
  g.startThrow(); g.cancelThrow(); same(g.resolveThrow(1), null);
  g.startThrow(); g.resolveThrow(1); same(g.startThrow().ok, false); same(g.rebirth().ok, false); assert(g.hatch()); same(g.hatch(), null);
});
test('picker: every reached place can be chosen and the egg always stays inside it', () => {
  const g = make(v3({ best: 3e11, runBest: 3e11, strength: 1e12, throws: 50 }), 9);
  same(g.view().stops.length, 12);
  for (let z = 0; z < 12; z++) for (let i = 0; i < 60; i++) { const r = egg(g, z, i % 6 / 5); same(r.place, z); same(C.placeOf(r.h), z); same(r.egg.pet.place, z); }
  same(g.startThrow(12).ok, false); same(g.startThrow(-1).ok, false);
});
test('picker: only places reached in this run; the default never falls back a place', () => {
  const g = make(v3({ best: 5e7, runBest: 1600, strength: 1600, throws: 20 }), 3);
  same(g.view().stops.length, 3); same(g.startThrow(3).ok, false);
  for (let i = 0; i < 40; i++) assert(egg(g, null, 0).place >= 2);
});
test('pickups: 6-8 feathers, luck stops at x1.5, each counts once, no height from them', () => {
  for (let s = 0; s < 40; s++) {
    const g = make(v3({ pets: { 0: 0 }, strength: 10, throws: 1 }), s); g.startThrow(); const r = g.resolveThrow(0.5), best = g.view().best;
    const f = r.pickups.filter(p => p.kind === 'feather').length, c = r.pickups.filter(p => p.kind === 'coins').length;
    assert(f >= 6 && f <= 8 && c >= 2 && c <= 3, f + ' ' + c); r.pickups.forEach((p, i) => assert(p.t > 0 && p.t < 1 && Math.abs(p.x) <= 1 && (!i || p.t > r.pickups[i - 1].t)));
    let luck = 1; r.pickups.forEach((_, i) => { const q = g.pickup(i); if (q.luck) luck = q.luck; same(g.pickup(i), null); });
    assert(Math.abs(luck - (1 + 0.05 * f)) < 1e-9 && luck <= 1.5); same(g.view().best, best);
  }
});
test('an egg in the air survives closing the game', () => {
  const g = make(v3({ strength: 5000, throws: 9 })); g.startThrow(); const r = g.resolveThrow(1);
  const h = make(g.save(T0), 4); same(h.view().air, true); const e = h.hatch(); same(e.place, r.place); same(h.view().petCount, 1);
});

// ---------- Pets ----------
test('repeat rule: 4 repeats fill the paw prints, the next egg there is always new', () => {
  let checked = 0;
  for (let s = 0; s < 60; s++) {
    const g = make(v3({ best: 50, runBest: 50, strength: 50, throws: 9 }), s); let paws = 0;
    while (g.view().pages[0].found < 6) { const sure = paws === 4, e = egg(g, 0).egg; if (sure) { same(e.isNew, true); checked++; } assert(e.paws <= 4); if (!e.isNew) same(e.paws, Math.min(4, paws + 1)); paws = e.paws; }
    assert(g.view().throws <= 9 + 30, 'six pets in at most 30 eggs'); same(g.view().pages[0].paws, 0);
  }
  assert(checked > 100, String(checked));
});
test('stars: each repeat adds 20%, the 5th turns the pet golden, golden pets make room for others', () => {
  const g = make(v3({ best: 50, runBest: 50, strength: 50, throws: 9, pets: { 0: 4, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 } }), 2);
  let e; do { e = egg(g, 0).egg; } while (e.pet.id !== 0);
  same([e.stars, e.golden, e.full], [5, true, true]); same(g.view().pets[0].golden, true); same(g.view().pages[0].odds[0], 0);
  const m = g.view().pets[0].income / 1.05; assert(Math.abs(m - 4) < 1e-9, String(m)); // 2 a second, doubled, on a full page
  for (let i = 0; i < 25; i++) { const x = egg(g, 0).egg; assert(x.pet.id !== 0); same(x.bonus, 0); }
  same(g.view().pages[0].gold, 6); assert(egg(g, 0).egg.bonus > 0); // all golden: repeats pay coins
});
test('chances: what the album shows is what the dice do', () => {
  const g = make(v3({ best: 50, runBest: 50, strength: 50, throws: 9, up: { luck: 5 } }), 7), want = g.view().pages[0].odds; let secret = 0; const n = 20000, base = v3({ best: 50, runBest: 50, strength: 50, throws: 9, up: { luck: 5 } }), dice = C.rng(11);
  assert(Math.abs(want.reduce((a, b) => a + b) - 1) < 1e-9);
  for (let i = 0; i < n; i++) { const h = C.create(base, T0, { rng: dice }); if (egg(h, 0).egg.pet.r === 5) secret++; }
  assert(Math.abs(secret / n - want[5]) < 0.012, secret / n + ' vs ' + want[5]);
});
test('pen: only the best 3 pets earn until the pen grows', () => {
  const g = make(v3({ pets: { 0: 0, 1: 0, 2: 0, 3: 0 }, coins: 1e6, best: 2e4 }));
  same(g.view().income, 2 * (2 + 4 + 8)); assert(g.buy('slots').ok); same(g.view().income, 30);
});
test('album: 3 of 6 pays once, 6 of 6 lights the lamp and adds 5% coins for good', () => {
  const g = make(v3({ pets: { 0: 0, 1: 0, 2: 0 } })); assert(Math.abs(g.view().pages[0].gift - 14 * 180) < 1e-9);
  same(g.claim('page', 0).ok, true); same(g.claim('page', 0).ok, false); same(g.claim('page', 1).ok, false); same(g.claim('page', 99).ok, false);
  const h = make(v3({ pets: { 0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 } })); same(h.view().pages[0].lamp, true);
  assert(Math.abs(h.view().income - 2 * (40 + 16 + 8) * 1.05) < 1e-9);
});

// ---------- Rebirth ----------
test('rebirth: opens at Low Orbit in this run, keeps and resets the right things', () => {
  const up = { bar: 5, arm: 3, magnet: 2, luck: 2, slots: 1, auto: 1 }, base = { best: 9e5, throws: 30, coins: 5e5, strength: 4e5, up, trails: [0, 1, 2], pets: { 3: 2, 20: 0 } };
  same(make(v3(Object.assign({}, base, { runBest: 7e5 }))).rebirth().why, 'height');
  const g = make(v3(Object.assign({}, base, { runBest: 9e5 }))); same(g.view().rebirth.ready, true);
  const r = g.rebirth(); same([r.ok, r.n, r.pet.name, r.str, r.coin, r.helmet], [true, 1, 'Phoenix Chick', 1.5, 1.5, 1]);
  const s = JSON.parse(g.save(T0));
  same([s.coins, s.strength, s.runBest, s.best], [0, 0, 0, 9e5]); same(s.up, { bar: 0, arm: 0, magnet: 0, luck: 2, slots: 1, auto: 0 });
  same(s.trails, [0, 1, 2]); same(s.pets, { 3: 2, 20: 0, 72: 0 });
  same(g.view().rebirth.place, 6); same(g.view().rebirth.ready, false); same(g.rebirth().ok, false);
});
test('rebirth: one place further each time, pets at 1 2 3 5 7 10, multipliers never fall', () => {
  const g = make(v3({ throws: 5 })), got = []; let str = 1;
  for (let n = 1; n <= 16; n++) {
    const need = g.view().rebirth.need; if (n <= 7) same(need, D.PLACES[4 + n].h); else assert(need >= 4e11);
    const h = make(Object.assign(JSON.parse(g.save(T0)), { runBest: need, best: need })); const r = h.rebirth(); assert(r.ok && r.str > str); str = r.str; if (r.pet) got.push(n);
    Object.assign(g, h);
  }
  same(got, [1, 2, 3, 5, 7, 10]); same(g.view().pets[72].golden, true); // rebirth pets earn a star at each rebirth
});

// ---------- Goals ----------
test('goals: the starter list runs in order and pays when claimed', () => {
  const g = make(''); same(g.view().goal.text, 'Lift 5 times'); same(g.claim('goal').ok, false);
  for (let i = 0; i < 5; i++) g.tapLift(true);
  same(g.view().goalReady, true); same(g.claim('goal'), { ok: true, coins: 10 }); same(g.view().goal.text, 'Throw an egg'); same(g.view().goalReady, false);
});
test('goals: after the list there is always exactly one, and it can be finished', () => {
  const g = make(v3({ best: 3e11, runBest: 3e11, strength: 3e11, throws: 50, rebirths: 9, pets: { 0: 0 } }), 5); const kinds = new Set();
  for (let i = 0; i < 400; i++) { const q = g.view().goal; assert(q && q.text && q.at, 'a goal'); kinds.add(q.text.split(' ')[0]); if (g.view().goalReady) { assert(g.claim('goal').ok); continue; } g.tick(5); for (let k = 0; k < 9; k++) g.tapLift(true); if (g.view().rebirth.ready) g.rebirth(); egg(g, q.place === undefined || q.place >= g.view().stops.length ? null : q.place); while (g.buy('bar').ok); }
  assert(kinds.size >= 3, [...kinds].join());
});
test('goals: everything found and golden still leaves something to do, and says so', () => {
  const pets = {}; for (let i = 0; i < 78; i++) pets[i] = 5;
  const g = make(v3({ best: 1e13, runBest: 0, throws: 999, rebirths: 12, pets, up: { bar: 11, arm: 12, magnet: 12, luck: 10, slots: 7, auto: 6 }, trails: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] }));
  same([g.view().allFound, g.view().allGolden], [true, true]); assert(/high$/.test(g.view().goal.text), g.view().goal.text);
});

// ---------- Time away ----------
test('away: 25% speed, at most 10 minutes of income, shown as a pile, short breaks just paid', () => {
  const o = v3({ pets: { 0: 0, 1: 0, 2: 0 } }), inc = 14, at = s => make(o, 1, T0 + s * 1000).view();
  same(at(30).pile, 0); same(at(30).coins, inc * 30 / 4); same(at(600).pile, inc * 150); same(at(2400).pile, inc * 600); same(at(1e7).pile, inc * 600);
  same(at(-5000).pile, 0); same(at(-5000).coins, 0); // a clock set back
  const g = make(o, 1, T0 + 1e9); same(g.claim('away'), { ok: true, coins: inc * 600 }); same(g.claim('away').ok, false);
  g.leave(T0 + 1e9); same(g.resume(T0 + 1e9 + 6e5), inc * 150); same(g.resume(T0 + 1e9 + 6e5), inc * 150); // coming back twice pays once
});

// ---------- Saves ----------
const oldSave = o => JSON.stringify(Object.assign({ v: 2, rebirths: 0, coins: 0, strength: 0, curls: 0, best: 0, throws: 0, perfect: 0, up: { db: 0, auto: 0, arm: 0, slots: 0, luck: 0, magnet: 0 }, trail: 0, trails: [0], inv: [], dex: [], t: T0, done: false }, o));
const OLD_H = [0, 30, 150, 800, 4e3, 2e4, 1e5, 5e5, 2.5e6, 1.2e7, 6e7, 3e8], oldPlace = h => OLD_H.filter(x => h >= x).length - 1;
function keeps(old) { // the promises of the conversion, for any old save
  const g = make(old), s = JSON.parse(g.save(T0)), o = JSON.parse(old);
  const map = i => (o.v >= 2 ? i : i >= 48 ? 72 + i - 48 : Math.floor(i / 4) * 6 + i % 4);
  for (const i of [...o.inv, ...o.dex]) assert(map(i) in s.pets, 'pet ' + i);
  for (const i of o.trails) assert(s.trails.includes(i), 'trail ' + i);
  same(s.trail, o.trail); same(s.rebirths, o.rebirths); same(s.throws, o.throws); same(s.lifts, o.curls);
  same(C.placeOf(s.best), oldPlace(o.best), 'best place');
  if (o.best) assert(s.strength * 1.3 ** s.up.arm <= s.best * (1 + 1e-9), 'next throw is not above the best');
  assert(s.coins <= 3 * (D.BARS[Math.min(11, s.up.bar + 1)].cost), 'coins');
  for (const k in s.up) assert(s.up[k] <= D.UPGRADES[k].costs.length);
  assert(g.view().goal); assert(Number.isFinite(g.view().income));
  return g;
}
test('old save, brand new', () => { const g = keeps(oldSave({})); same(g.status, 'migrated'); same(g.view().goal.text, 'Lift 5 times'); });
test('old save, middle: same place, copies become stars, passed goals are skipped', () => {
  const g = keeps(oldSave({ coins: 8e8, strength: 9000, curls: 420, best: 5e4, throws: 14, rebirths: 1, up: { db: 4, auto: 9, arm: 5, slots: 1, luck: 2, magnet: 3 }, trail: 2, trails: [0, 1, 2], inv: [12, 12, 12, 13, 24, 24, 30], dex: [12, 13, 24, 30, 7] }));
  const v = g.view(); same([12, 13, 24, 30, 7].map(i => v.pets[i].stars), [2, 0, 1, 0, 0]); same(v.bestPlace, 5); assert(v.petCount === 6); // + Phoenix Chick, owed since rebirth 1
  assert(v.coins <= 3 * D.BARS[5].cost); same(v.shop.find(r => r.key === 'auto').level, 6); assert(v.pages.every(p => !p.gift));
});
test('old save, maxed: nothing lost, levels fit the new limits', () => {
  const dex = [...Array(78).keys()], inv = []; for (let i = 0; i < 60; i++) inv.push(66 + i % 12);
  const g = keeps(oldSave({ coins: 1e22, strength: 1e14, curls: 1e5, best: 4e15, throws: 900, perfect: 90, rebirths: 14, up: { db: 11, auto: 20, arm: 15, slots: 7, luck: 10, magnet: 20 }, trail: 11, trails: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], inv, dex, done: true }));
  same(g.view().petCount, 78); same(g.view().pets[70].stars, 4); same(g.view().shop.map(r => r.level), [11, 12, 12, 10, 7, 6]); same(g.view().bestPlace, 11);
});
test('old save, version 1: 4 pets per place are renumbered, rebirth pets too', () => {
  const o = JSON.parse(oldSave({ best: 2e5, strength: 3e4, throws: 9, rebirths: 2, curls: 99, up: { db: 3, auto: 1, arm: 2, slots: 0, luck: 0, magnet: 1 }, inv: [0, 5, 5, 47, 48], dex: [0, 5, 47, 48, 53] })); delete o.v;
  const g = keeps(JSON.stringify(o)), v = g.view();
  same(v.pets.filter(p => p.found).map(p => p.id), [0, 7, 69, 72, 73, 77]); same(v.pets[7].stars, 1);
});
test('old save: the place is kept at every height, and higher stays higher', () => {
  let last = -1; for (let e = 0; e < 9.5; e += 0.01) { const h = Math.round(10 ** e), n = JSON.parse(make(oldSave({ best: h, throws: 1 })).save(T0)).best; same(C.placeOf(n), oldPlace(h), String(h)); assert(n >= last, String(h)); last = n; }
  OLD_H.forEach((h, z) => { if (z) { same(C.placeOf(JSON.parse(make(oldSave({ best: h })).save(T0)).best), z); same(C.placeOf(JSON.parse(make(oldSave({ best: h - 1 })).save(T0)).best), z - 1); } });
});
test('broken saves: never throw, never NaN, keep whatever is readable', () => {
  for (const s of ['', null, undefined]) same(make(s).status, 'new');
  for (const s of ['{', 'null', '[]', '42', '"x"', 'undefined', '{"v":2,', '\u0000']) { const g = make(s); same(g.status, 'broken', s); same(g.view().goal.text, 'Lift 5 times'); }
  const bad = { v: 3, t: 'x', coins: -5, strength: null, best: 'high', runBest: 1e99, throws: 3.7, rebirths: -2, up: { bar: 99, arm: 'x', magnet: NaN, luck: -4 }, trail: 55, trails: [3, 3, 'a', -1, 99], pets: { 5: 99, x: 1, 400: 2, 7: null, '-1': 3 }, paws: 'no', gifts: [1, 1, 44], goal: 1e9, aim: { kind: 'constructor' }, air: { place: 77 }, look: 5, pile: Infinity };
  const g = make(bad); same(g.status, 'repaired'); const s = JSON.parse(g.save(T0));
  same(s.up.bar, 11); same(s.trails, [0, 3]); same(s.pets, { 5: 5, 7: 0 }); same(s.coins, 0); same(s.gifts, [1]); same(s.air, null); same(s.throws, 3);
  for (const k of ['coins', 'strength', 'best', 'runBest', 'pile', 't']) assert(Number.isFinite(s[k]), k);
  assert(g.view().goal.at && g.view().goal.text, 'a made-up goal kind is replaced');
  for (let i = 0; i < 20; i++) { g.tapLift(true); g.tick(1); egg(g, null, 0.5); if (g.view().goalReady) g.claim('goal'); }
  assert(!/null|NaN/.test(JSON.stringify(JSON.parse(g.save(T0)), (k, v) => (k === 'air' || k === 'aim' ? 0 : v))));
});
test('broken saves: random damage to a real save never crashes', () => {
  const dice = C.rng(99), good = [oldSave({ coins: 5e5, strength: 900, best: 5e4, throws: 14, inv: [12, 13], dex: [12, 13] }), make(v3({ best: 1e6, runBest: 1e6, strength: 1e6, throws: 60, pets: { 0: 1, 8: 3 } })).save(T0)];
  const junk = [null, -1, 'x', [], {}, 1e308, true, 0.5, undefined];
  for (let n = 0; n < 600; n++) { const o = JSON.parse(good[n % 2]), ks = Object.keys(o); for (let i = 0; i < 3; i++) o[ks[Math.floor(dice() * ks.length)]] = junk[Math.floor(dice() * junk.length)]; const g = make(o, n); g.tapLift(true); g.tick(1); if (g.view().air) g.hatch(); egg(g, null, dice()); g.view(); assert(Number.isFinite(g.view().coins) && Number.isFinite(g.view().income)); assert(['loaded', 'repaired', 'migrated'].includes(make(g.save(T0)).status)); }
});
test('save and load again gives exactly the same game', () => {
  const a = make('', 21); for (let i = 0; i < 60; i++) { for (let k = 0; k < 20; k++) a.tapLift(true); a.tick(4); egg(a, null, i % 10 / 10); a.buy('bar'); a.buy('trail'); a.buy('arm'); if (a.view().goalReady) a.claim('goal'); }
  a.setLook({ skin: 2, hair: 5, gentle: true, other: 1 }); const text = a.save(T0), b = make(text); same(b.status, 'loaded'); same(b.save(T0), text); assert(text.length < 3000, String(text.length));
});
test('same dice, same game', () => { const run = () => { const g = make('', 77); for (let i = 0; i < 30; i++) { g.tapLift(true); egg(g, null, 0.8); g.tick(3); } return g.save(T0); }; same(run(), run()); });

// ---------- Pace ----------
test('pace: 12 simulated players rebirth and reach the Edge in time', () => {
  const { play, KINDS } = require('./sim/run.js'), at = (r, k, d) => { const e = r.log.find(e => e.k === k && e.d === d); return e ? e.t / 60 : Infinity; };
  const runs = []; for (let i = 0; i < 12; i++) runs.push(play(500 + i, KINDS.casual, 85)); const med = a => a.sort((x, y) => x - y)[6];
  const rb = med(runs.map(r => at(r, 'rebirth', 1))), edge = med(runs.map(r => at(r, 'place', 11))); assert(rb > 6 && rb < 11 && edge > 50 && edge < 80, rb + ' ' + edge);
});

let bad = 0;
for (const [name, fn] of tests) { try { fn(); console.log('ok    ' + name); } catch (e) { bad++; console.log('FAIL  ' + name + '\n      ' + String(e.stack).split('\n').slice(0, 6).join('\n      ')); } }
console.log(`\n${tests.length - bad} of ${tests.length} passed`);
process.exitCode = bad ? 1 : 0;
