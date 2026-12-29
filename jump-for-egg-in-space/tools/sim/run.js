// Plays simulated casual players through the real rules (src/core.js) and prints how the game paces out.
//   node tools/sim/run.js [players=100] [minutes=120]
// The player: 3 taps a second on the lift mat in bursts of up to 20 s, throws, buys what it can, rebirths when it can.
// Times for walking, aiming, the flight and the hatch are the ones in DESIGN.md (long show for firsts, short for repeats).
'use strict';
const core = require('../../src/core.js'), D = require('../../src/data.js');
const N = +process.argv[2] || 100, MIN = +process.argv[3] || 120;
const KINDS = {
  casual: { note: '3 taps a second, always throws as high as possible', taps: 3 },
  guided: { note: 'as casual, but throws to the place the goal card names, and half its other throws go to pages with missing pets', taps: 3, collect: 0.5 },
  slow: { note: '2 taps a second, never on the mat, catches little', taps: 2, mat: false, catch: 0.25 },
  fast: { note: '6 taps a second, half the throws perfect, catches nearly all', taps: 6, perfect: 0.5, catch: 0.9 },
};

function play(seed, kind, minutes) {
  const o = Object.assign({ mat: true, burst: 20, perfect: 0.2, great: 0.35, catch: 0.5, collect: 0 }, kind);
  const dice = core.rng(seed), game = core.create('', 0, { rng: core.rng(seed + 1e6) });
  const S = game.view().save, log = [], marks = [], waits = [], shelf = [];
  let t = 0, tapAcc = 0, nextMark = 0, nextLook = 0;
  const note = (k, d) => log.push({ t, k, d });
  const items = () => { const v = game.view(); const a = v.shop.filter(r => r.open && r.cost !== null).map(r => ({ key: r.key, cost: r.cost })); if (v.nextTrail > 0 && v.show.trails) a.push({ key: 'trail', cost: v.trails[v.nextTrail].cost }); return a.sort((x, y) => x.cost - y.cost); };
  function pass(sec, lifting, onMat) {
    for (let left = sec; left > 1e-9;) {
      const d = Math.min(0.25, left); left -= d; t += d;
      game.tick(d, !!onMat);
      if (lifting) for (tapAcc += o.taps * d; tapAcc >= 1; tapAcc--) game.tapLift(!!onMat);
      if (t >= nextLook) { nextLook += 5; shelf.push(items().filter(i => i.cost <= S.coins).length); } // every 5 s: how much could be bought
      while (t >= nextMark) {
        const v = game.view(), it = items(), next = it.find(i => i.cost > v.coins);
        marks.push({ strength: v.strength, coins: v.coins, income: v.income, place: v.bestPlace, pets: v.petCount, throws: v.throws, rebirths: v.rebirths, bar: v.bar,
          can: it.filter(i => i.cost <= v.coins).length, wait: next && v.income ? (next.cost - v.coins) / v.income : NaN, gold: v.pages.reduce((a, p) => a + p.gold, 0) });
        nextMark += 60;
      }
    }
  }
  function claims() {
    while (game.view().goalReady) { const g = game.view().goal.text; game.claim('goal'); note('goal', g); }
    for (const p of game.view().pages) if (p.gift) { game.claim('page', p.place); note('gift', p.place); }
  }
  function throwEgg() {
    let place = null;
    const g = game.view().goal;
    if (o.collect && g && g.place !== undefined && g.place < game.view().stops.length) place = g.place;
    else if (o.collect && dice() < o.collect) { const st = game.view().stops.filter(p => p.found < p.total); if (st.length) place = st[Math.floor(dice() * st.length)].place; }
    pass(1.1); if (!game.startThrow(place).ok) throw new Error('throw refused');
    pass(1);
    const u = dice(), r = game.resolveThrow(u < o.perfect ? 0.95 : u < o.perfect + o.great ? 0.8 : 0.7 * dice());
    r.pickups.forEach((_, i) => { if (dice() < o.catch) game.pickup(i); });
    if (r.newPlace) note('place', r.place);
    pass(4);
    const h = game.hatch();
    pass(h.full ? 7.2 : 4.2);
    note(h.isNew ? 'pet' : h.golden ? 'golden' : 'repeat', h.pet.id);
    if (h.page) note('page', h.page + h.place);
    claims();
  }
  function shop() {
    for (let n = 0; n < 6; n++) {
      const can = items().filter(i => i.cost <= S.coins);
      if (!n) waits.push({ t, n: can.length });
      if (!can.length) break;
      if (!n) pass(1.5);
      const it = can.find(i => i.key === 'bar') || can.find(i => i.key === 'trail') || can[0];
      if (!game.buy(it.key).ok) throw new Error('purchase refused');
      note('buy', it.key); claims(); pass(1.2);
      if (!items().some(i => i.cost <= S.coins)) { pass(1); break; }
    }
  }
  pass(1.5);
  for (let first = true; t < minutes * 60; first = false) {
    const from = game.view().runPlace;
    for (let s = 0; s < (first ? 4 : o.burst) && t < minutes * 60; s++) {
      pass(1, true, o.mat); claims();
      if (game.view().rebirth.ready || (!first && s >= 5 && core.placeOf(game.view().reach) > from)) break;
    }
    if (game.view().rebirth.ready) { const r = game.rebirth(); note('rebirth', r.n); pass(4); claims(); } else throwEgg();
    shop();
  }
  return { log, marks, waits, shelf, view: game.view(), t };
}

// ---------- Report ----------
const pick = (a, p) => { a = a.slice().sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(a.length * p))]; };
const med = a => pick(a, 0.5), f1 = x => (isFinite(x) ? x.toFixed(1) : '-');
const first = (runs, k, d) => runs.map(r => { const e = r.log.find(e => e.k === k && (d === undefined || (k === 'place' ? e.d >= d : e.d === d))); return e ? e.t / 60 : Infinity; });
const band = a => `${f1(pick(a, 0.1))} / ${f1(med(a))} / ${f1(pick(a, 0.9))}`;
// Longest stretch with nothing new: no purchase, new pet, place, rebirth, golden pet or goal. stars: also count the star a repeat gives.
function gaps(runs, a, b, stars) {
  return runs.map(r => { const ts = [a * 60, ...r.log.filter(e => (stars || e.k !== 'repeat') && e.t >= a * 60 && e.t < b * 60).map(e => e.t), b * 60]; let g = 0; for (let i = 1; i < ts.length; i++) g = Math.max(g, ts[i] - ts[i - 1]); return g; });
}
const buys = (runs, a, b) => runs.map(r => r.log.filter(e => e.k === 'buy' && e.t >= a * 60 && e.t < b * 60).length / (b - a));
const shelf = (runs, a, b) => runs.flatMap(r => r.shelf.slice(a * 12, b * 12));
const over = (runs, a, b) => { const x = shelf(runs, a, b); return 100 * x.filter(n => n > 2).length / x.length; };
const visit = (runs, a, b, p) => pick(runs.flatMap(r => r.waits.filter(w => w.t >= a * 60 && w.t < b * 60).map(w => w.n)), p);

const WINDOWS = [[0, 5], [5, 10], [10, 15], [15, 30], [30, 60]];

function report(name, runs) {
  console.log(`\n=== ${name}: ${KINDS[name].note} (${runs.length} players)`);
  console.log('Places, minutes p10 / median / p90'); D.PLACES.forEach((p, z) => console.log('  ' + p.name.padEnd(22) + band(first(runs, 'place', z))));
  console.log('Rebirths'); for (let n = 1; n <= 10; n++) console.log('  ' + String(n).padEnd(22) + band(first(runs, 'rebirth', n)));
  console.log('Pets found: ' + [15, 30, 60, 90, 120].filter(m => m < MIN).map(m => `${m} min ${med(runs.map(r => r.marks[m].pets))}`).join(', ') + '; golden at the end ' + med(runs.map(r => r.view.pages.reduce((a, p) => a + p.gold, 0))));
  for (const [a, b] of [...WINDOWS, [60, 90], [90, 120]]) if (b <= MIN)
    console.log(`  min ${a}-${b}: ${f1(med(buys(runs, a, b)))} purchases a minute; affordable at once: median ${med(shelf(runs, a, b))}, more than 2 for ${over(runs, a, b).toFixed(0)}% of the time; on a shop visit median ${visit(runs, a, b, 0.5)} p90 ${visit(runs, a, b, 0.9)}; longest nothing-new gap ${med(gaps(runs, a, b)).toFixed(0)} s (p90 ${pick(gaps(runs, a, b), 0.9).toFixed(0)})`);
}
function minutes(runs) {
  console.log('\nmin | strength | coins | income/s | best place | pets | golden | rebirths | bar | throws | affordable | next item in');
  for (const m of [1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60, 90, 119]) if (m < MIN) {
    const g = k => med(runs.map(r => r.marks[m][k]));
    console.log([m, core.fmt(g('strength')), core.fmt(g('coins')), core.fmtRate(g('income')), D.PLACES[g('place')].name, g('pets'), g('gold'), g('rebirths'), g('bar') + 1, g('throws'), g('can'), f1(med(runs.map(r => r.marks[m].wait).filter(x => x === x))) + ' s'].join(' | '));
  }
}
function accept(runs) {
  const rows = [
    ['First rebirth 7-10 min', med(first(runs, 'rebirth', 1)), v => v >= 7 && v <= 10],
    ['Edge of the Universe 55-75 min', med(first(runs, 'place', 11)), v => v >= 55 && v <= 75],
    ['At most 2 affordable at once (worst window median)', Math.max(...WINDOWS.map(([a, b]) => med(shelf(runs, a, b)))), v => v <= 2],
    ['Under 6 purchases a minute (worst window)', Math.max(...WINDOWS.map(([a, b]) => med(buys(runs, a, b)))), v => v < 6],
    // Same measure that gave the design its 37-38 s: the median player's longest gap in each 5-minute window.
    ['Longest nothing-new gap to 15 min under 60 s (worst window)', Math.max(...WINDOWS.slice(0, 3).map(([a, b]) => med(gaps(runs, a, b)))), v => v < 60],
    ['  the same over all 15 min, counting stars', med(gaps(runs, 0, 15, true)), v => v < 60],
    ['First egg thrown by 0:15 (seconds)', med(runs.map(r => r.log.find(e => e.k === 'place').t)), v => v <= 15],
  ];
  console.log('\nACCEPTANCE'); let ok = true;
  for (const [n, v, t] of rows) { if (!t(v)) ok = false; console.log(`  ${t(v) ? 'PASS' : 'FAIL'}  ${n}: ${f1(v)}`); }
  console.log(`  note  stricter, all 15 min in one piece and stars not counted: ${f1(med(gaps(runs, 0, 15)))} s (two repeat eggs in a row with no purchase)`);
  return ok;
}
module.exports = { play, KINDS };
if (require.main === module) {
  const runs = {};
  for (const k of Object.keys(KINDS)) { const n = k === 'casual' ? N : Math.max(10, Math.round(N * 0.4)); runs[k] = []; for (let i = 0; i < n; i++) runs[k].push(play(1000 + i, KINDS[k], MIN)); }
  minutes(runs.casual);
  for (const k of Object.keys(KINDS)) report(k, runs[k]);
  if (!accept(runs.casual)) process.exitCode = 1;
}
