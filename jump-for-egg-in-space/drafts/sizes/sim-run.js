// Plays simulated players through the real rules (src/core.js) and prints how the game paces out.
//   node tools/sim/run.js [players=100] [minutes=120]
// The player taps LIFT in bursts, throws, taps some of the 2x buttons, buys what it can and rebirths when it can. Lengths of the flight, the dragon and the hatch
// are the ones the rules hand out (TUNE.time, TUNE.show); walking and aiming are the numbers in WALK.
'use strict';
const core = require('../../src/core.js'), D = require('../../src/data.js');
const N = +process.argv[2] || 100, MIN = +process.argv[3] || 120;
const WALK = { meter: 1.5, jump: 0.8, back: 0.5, shop: 1.5, buy: 1.2, rebirth: 5, quick: 2.6 }; // quick: a hatch hurried with a tap
const KINDS = {
  casual: { note: '2.5 taps a second, taps half the 2x buttons, always throws as high as possible' },
  guided: { note: 'as casual, but aims where the goal card says, and half its other throws go to levels with missing pets', collect: 0.5 },
  idle: { note: 'never taps a 2x button, 1 tap a second, throws at a random moment, never uses a clover', taps: 1, boost: 0, perfect: 0.08, great: 0.22, clover: 0, hurry: 0 },
  nolift: { note: 'never lifts at all and never taps a 2x button, only throws', taps: 0, boost: 0, perfect: 0.05, great: 0.2, clover: 0, hurry: 0 },
  fast: { note: '6 taps a second, half the throws perfect, taps nearly every 2x button', taps: 6, perfect: 0.5, boost: 0.9, hurry: 0.8 },
};

function play(seed, kind, minutes, gift) { // gift(game, S): change something right after the first hatch, for what-if questions
  const o = Object.assign({ taps: 2.5, burst: 20, perfect: 0.2, great: 0.35, boost: 0.5, collect: 0, clover: 0.5, hurry: 0.5 }, kind);
  const dice = core.rng(seed), game = core.create('', 0, { rng: core.rng(seed + 1e6) });
  const S = game.view().save, log = [], marks = [], waits = [], shelf = [], long = [], luck = [];
  let t = 0, tapAcc = 0, nextMark = 0, nextLook = 0;
  let earned = 0, had = 0; const curve = []; // everything earned so far, for tools/sim/tune.js
  const count = () => { if (S.cash > had) earned += S.cash - had; had = S.cash; };
  const note = (k, d) => log.push({ t, k, d });
  const items = () => { const v = game.view(), a = v.shop.filter(r => r.open && r.cost !== null).map(r => ({ key: r.key, cost: r.cost })); if (v.nextTrail >= 0 && v.show.trails) a.push({ key: 'trail', cost: D.TRAILS[v.nextTrail].cost }); return a.sort((x, y) => x.cost - y.cost); };
  function pass(sec, lifting) {
    for (let left = sec; left > 1e-9;) {
      const d = Math.min(0.25, left); left -= d; t += d;
      count(); game.tick(d); count();
      if (lifting) for (tapAcc += o.taps * d; tapAcc >= 1; tapAcc--) game.tapLift();
      if (t >= nextLook) { nextLook += 5; curve.push([earned, game.view().income, game.view().reach]); shelf.push(items().filter(i => i.cost <= S.cash).length); } // every 5 s: how much could be bought
      while (t >= nextMark) {
        const v = game.view(), it = items(), next = it.find(i => i.cost > v.cash);
        marks.push({ strength: v.strength, cash: v.cash, income: v.income, level: v.best.level, pets: v.petCount, throws: v.throws, rebirths: v.rebirths, bar: v.bar, clovers: v.clovers, bag: v.bag.length,
          can: it.filter(i => i.cost <= v.cash).length, wait: next && v.income ? (next.cost - v.cash) / v.income : NaN });
        nextMark += 60;
      }
    }
  }
  function claims() { while (game.view().goalReady) { const g = game.view().goal.text; game.claim('goal'); note('goal', g); } }
  function throwEgg() {
    const v = game.view(), g = v.goal; let at = null;
    if (o.collect && g && g.level !== undefined) at = g.level;
    else if (o.collect && dice() < o.collect) { const some = v.index.flatMap(p => p.levels).filter(l => l.canAim && l.found < 4); if (some.length) at = some[Math.floor(dice() * some.length)].level; }
    game.aim(null); if (at !== null) game.aim(at);
    const from = t;
    if (!game.startThrow().ok) throw new Error('throw refused');
    if (S.clovers > 0 && dice() < o.clover) game.clover(true);
    pass(WALK.meter);
    const u = dice(), r = game.resolveThrow(u < o.perfect ? 0.96 : u < o.perfect + o.great ? 0.8 : 0.7 * dice());
    if (r.newLevel) note('level', r.level);
    if (r.dragon) note(r.dragon.isNew ? 'dragon' : 'dragon again', r.dragon.full);
    pass(WALK.jump + r.time.up + r.time.dragon + r.time.down);
    for (const ph of ['up', 'down']) { r.boosts.forEach(b => { if (b.phase === ph && dice() < o.boost) game.boost(b.i); }); if (ph === 'up') game.dragonLuck(); }
    luck.push([t, S.air.luck * Math.pow(2, S.air.taps) * v.luck]);
    const list = game.hatch(), x0 = list[0];
    pass(x0.hurry && x0.r < 3 && dice() < o.hurry ? WALK.quick : x0.show);
    for (const x of list) { note(x.isNew ? 'pet' : x.better ? 'better' : 'repeat', x.pet.id); note('size', x.size); }
    claims(); pass(WALK.back); long.push(t - from - WALK.meter);
    if (gift && S.throws === 1) gift(game, S);
  }
  function shop() {
    for (let n = 0; n < 6; n++) {
      const can = items().filter(i => i.cost <= S.cash);
      if (!n) waits.push({ t, n: can.length });
      if (!can.length) break;
      if (!n) pass(WALK.shop);
      const it = can[0];
      if (!game.buy(it.key).ok) throw new Error('purchase refused');
      note('buy', it.key); claims(); pass(WALK.buy);
    }
    if (S.bag.length > 60) game.sell();
  }
  pass(1);
  for (let first = true; t < minutes * 60; first = false) {
    const from = game.view().runLevel;
    for (let s = 0; s < (first ? 4 : o.burst) && t < minutes * 60; s++) {
      pass(1, true); claims();
      if (game.view().rebirth.ready || (!first && s >= 5 && core.levelOf(game.view().reach) > from)) break;
    }
    if (game.view().rebirth.ready) { const r = game.rebirth(); note('rebirth', r.n); pass(WALK.rebirth); claims(); } else throwEgg();
    shop();
  }
  return { log, curve, marks, waits, shelf, long, luck, view: game.view(), t };
}

// ---------- Report ----------
const pick = (a, p) => { a = a.slice().sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(a.length * p))]; };
const avg = a => a.reduce((x, y) => x + y, 0) / a.length, med = a => pick(a, 0.5), f1 = x => (isFinite(x) ? x.toFixed(1) : '-');
const first = (runs, k, d) => runs.map(r => { const e = r.log.find(e => e.k === k && (d === undefined || (k === 'level' ? e.d >= d : e.d === d))); return e ? e.t / 60 : Infinity; });
const band = a => `${f1(pick(a, 0.1))} / ${f1(med(a))} / ${f1(pick(a, 0.9))}`;
const OLD_NEWS = ['repeat', 'dragon again', 'size'];
// Longest stretch with nothing new: no purchase, new pet, better finish, level, first dragon, rebirth or goal.
const gapList = (r, a, b) => { const ts = [a * 60, ...r.log.filter(e => !OLD_NEWS.includes(e.k) && e.t >= a * 60 && e.t < b * 60).map(e => e.t), b * 60], g = []; for (let i = 1; i < ts.length; i++) g.push(ts[i] - ts[i - 1]); return g; };
const gaps = (runs, a, b) => runs.map(r => Math.max(...gapList(r, a, b)));
// How often a player has to wait: share of the time spent in stretches longer than sec.
const dull = (runs, a, b, sec) => med(runs.map(r => 100 * gapList(r, a, b).filter(g => g > sec).reduce((x, y) => x + y, 0) / ((b - a) * 60)));
const buys = (runs, a, b) => runs.map(r => r.log.filter(e => e.k === 'buy' && e.t >= a * 60 && e.t < b * 60).length / (b - a));
const shelf = (runs, a, b) => runs.flatMap(r => r.shelf.slice(a * 12, b * 12));
const over = (runs, a, b) => { const x = shelf(runs, a, b); return 100 * x.filter(n => n > 2).length / x.length; };
const visit = (runs, a, b, p) => pick(runs.flatMap(r => r.waits.filter(w => w.t >= a * 60 && w.t < b * 60).map(w => w.n)), p);
const WINDOWS = [[0, 5], [5, 10], [10, 15], [15, 30], [30, 60]];

function report(name, runs, min) {
  console.log(`\n=== ${name}: ${KINDS[name].note} (${runs.length} players)`);
  console.log('Levels, minutes p10 / median / p90'); D.SECTIONS.forEach(s => console.log('  ' + s.name.padEnd(22) + s.levels.map(l => band(first(runs, 'level', l)).padEnd(22)).join('| ')));
  console.log('Rebirths'); for (let n = 1; n <= 10; n++) console.log('  ' + String(n).padEnd(22) + band(first(runs, 'rebirth', n)));
  console.log('Pets found: ' + [15, 30, 60, 90, 120].filter(m => m < min).map(m => `${m} min ${med(runs.map(r => r.marks[m].pets))}`).join(', ') + `; seconds a throw ${band(runs.flatMap(r => r.long))}; clovers left at the end ${med(runs.map(r => r.view.clovers))}`);
  for (const [a, b] of [[0, 10], [10, 30], [30, 90]]) { const L = runs.flatMap(r => r.luck.filter(x => x[0] >= a * 60 && x[0] < b * 60).map(x => x[1])); if (L.length) console.log(`  luck of a throw, min ${a}-${b}: p10 ${core.fmt(pick(L, 0.1))}, median ${core.fmt(med(L))}, p90 ${core.fmt(pick(L, 0.9))}, most ${core.fmt(Math.max(...L))}; titles ` + D.TITLES.map((x, i) => (100 * L.filter(l => core.titleOf(l) === i).length / L.length).toFixed(0)).join(' ') + ' %'); }
  console.log('Dragon book at the end: ' + band(runs.map(r => r.view.dragonCount)) + ' of 64; finishes seen ' + band(runs.map(r => new Set(r.view.save.dex.flatMap((x, i) => D.FINISHES.map((_, f) => (x >> f & 1 ? f : 0)))).size)));
  console.log('Bought first at (minutes): ' + Object.keys(D.UPGRADES).concat('trail').map(k => `${k} ${f1(med(first(runs, 'buy', k)))}`).join(', '));
  console.log('First pet of each size (minutes) and how many of a hundred pets: ' + D.SIZE_ORDER.map(z => { const n = runs.flatMap(r => r.log.filter(e => e.k === 'size')); return `${D.SIZES[z].name || 'normal'} ${f1(med(first(runs, 'size', z)))} (${f1(100 * n.filter(e => e.d === z).length / n.length)}%)`; }).join(', '));
  for (const [a, b] of [...WINDOWS, [60, 90], [90, 120]]) if (b <= min)
    console.log(`  min ${a}-${b}: ${f1(med(buys(runs, a, b)))} purchases a minute; affordable at once: median ${med(shelf(runs, a, b))}, more than 2 for ${over(runs, a, b).toFixed(0)}% of the time, on a shop visit median ${visit(runs, a, b, 0.5)} p90 ${visit(runs, a, b, 0.9)}; longest nothing-new gap ${med(gaps(runs, a, b)).toFixed(0)} s (p90 ${pick(gaps(runs, a, b), 0.9).toFixed(0)}); ${dull(runs, a, b, 45).toFixed(0)}% of the time in gaps over 45 s`);
}
function minutes(runs, min) {
  console.log('\nmin | strength | cash | income | best level | pets | bag | rebirths | bar | throws | clovers | affordable | next item in');
  for (const m of [1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60, 75, 90, 119]) if (m < min) {
    const g = k => med(runs.map(r => r.marks[m][k]));
    console.log([m, core.fmt(g('strength')), core.fmtCash(g('cash')), core.fmtRate(g('income')), D.LEVELS[g('level')].name, g('pets'), g('bag'), g('rebirths'), g('bar') + 1, g('throws'), g('clovers'), g('can'), f1(med(runs.map(r => r.marks[m].wait).filter(x => x === x))) + ' s'].join(' | '));
  }
}
function accept(runs) {
  const c = runs.casual, idle = runs.idle, rows = [
    ['First egg in the air by 0:15 (seconds)', med(c.map(r => r.log.find(e => e.k === 'level').t)), v => v <= 15],
    ['Seconds a throw, tap on the meter to back in the park, average (half the common shows hurried)', avg(c.flatMap(r => r.long)), v => v >= 11.5 && v <= 15],
    ['  hurried', pick(c.flatMap(r => r.long), 0.1), v => v >= 9 && v <= 13],
    ['  watched to the end', med(c.flatMap(r => r.long.filter(x => x > 13.5))), v => v <= 17],
    ['Longest nothing-new gap in the first 15 min, median player, worst 5 minutes', Math.max(...WINDOWS.slice(0, 3).map(([a, b]) => med(gaps(c, a, b)))), v => v <= 45],
    ['Double Throw before the first rebirth (minutes)', med(first(c, 'buy', 'double')), v => v < med(first(c, 'rebirth', 1))],
    ['First rebirth 8-12 min', med(first(c, 'rebirth', 1)), v => v >= 8 && v <= 12],
    ['Triple Throw soon after the first rebirth (minutes)', med(first(c, 'buy', 'triple')), v => v <= med(first(c, 'rebirth', 1)) + 8],
    ['Last section 60-90 min', med(first(c, 'level', 33)), v => v >= 60 && v <= 90],
    ['At most 2 affordable at once (worst window, median)', Math.max(...WINDOWS.map(([a, b]) => med(shelf(c, a, b)))), v => v <= 2],
    ['  % of the time with more than 2 (worst window)', Math.max(...WINDOWS.map(([a, b]) => over(c, a, b))), v => v <= 15],
    ['Under 6 purchases a minute (worst window)', Math.max(...WINDOWS.map(([a, b]) => med(buys(c, a, b)))), v => v < 6],
    ['No 2x taps, 1 lift a second: first rebirth (minutes)', med(first(idle, 'rebirth', 1)), v => v <= 25],
    ['  and its longest nothing-new gap in the first hour (seconds, p90)', pick(gaps(idle, 0, 60), 0.9), v => v <= 240],
    ['Never lifts, only throws: still gets Auto Lift and leaves the city (minutes)', med(first(runs.nolift, 'level', 3)), v => v <= 25],
  ];
  console.log('\nACCEPTANCE'); let ok = true;
  for (const [n, v, t] of rows) { if (!t(v)) ok = false; console.log(`  ${t(v) ? 'PASS' : 'FAIL'}  ${n}: ${f1(v)}`); }
  return ok;
}
module.exports = { play, KINDS, pick, med, first, gaps, shelf, over, buys, visit, WINDOWS, report, minutes, accept };
if (require.main === module) {
  const runs = {};
  for (const k of Object.keys(KINDS)) { const n = k === 'casual' ? N : Math.max(10, Math.round(N * 0.4)); runs[k] = []; for (let i = 0; i < n; i++) runs[k].push(play(1000 + i, KINDS[k], MIN)); }
  minutes(runs.casual, MIN);
  for (const k of Object.keys(KINDS)) report(k, runs[k], MIN);
  if (!accept(runs)) process.exitCode = 1;
}
