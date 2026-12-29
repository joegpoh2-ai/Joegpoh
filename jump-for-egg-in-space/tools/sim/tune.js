// Finds prices and level heights from a wish list of times: "this should be bought about here, this level reached about there".
//   node tools/sim/tune.js [rounds=20] [players=24]     prints the tables. With --write as the last word it puts them into src/data.js.
// How: play the casual player, read the income curve, and price every item at what is earned between it and the item before it. The level heights move up or
// down until each level is reached on time. Then again with the new numbers.
'use strict';
const D = require('../../src/data.js'), { play, KINDS, med, first } = require('./run.js');
const ROUNDS = +process.argv[2] || 20, PLAYERS = +process.argv[3] || 24, END = 95;
// Minutes at which a casual player should reach the 36 levels.
const LEVEL_AT = [0.15, 0.6, 1.1, 1.9, 2.7, 3.5, 4.6, 5.8, 7.2, 9, 12, 13.8, 15.6, 18.4, 20.2, 22, 25, 26.8, 28.8, 32, 34, 36.2, 39.6, 41.7, 44, 47.6, 49.8, 52, 56, 58.5, 61, 65.5, 68.5, 72, 78, 85];
const BUY_AT = {
  bar: [0.9, 2.4, 4.8, 7.5, 12.6, 19, 27, 36, 46, 57, 68],
  trail: [0.6, 1.7, 3.3, 5.1, 7.1, 9.8, 13.1, 16.8, 20.6, 24.5, 28.6, 33.5, 38, 42.5, 48, 53.5, 59, 65, 72, 80], // in order of price
  power: [3.1, 5.9, 10.3, 14.8, 20, 26, 33, 41.5, 50, 60, 71, 83],
  cash: [3.6, 6.4, 11.8, 16, 22, 28.5, 35, 43, 51, 61.5, 72.5, 84],
  luck: [5.3, 8.7, 14.2, 21, 30, 40, 53, 65, 74, 86],
  slots: [2.8, 7.9, 13.6, 18, 25, 34, 45, 55, 66, 78],
  auto: [5.6], double: [8.3], triple: [13.1],
};
const FIRST_TRAIL = 50; // the very first thing to buy: the money of the first hatch is enough
const nice = n => { const e = Math.pow(10, Math.floor(Math.log10(n)) - (n < 1000 ? 0 : 1)); return n < 100 ? Math.round(n / 5) * 5 : Math.round(n / e) * e; };
const all = Object.entries(BUY_AT).flatMap(([k, a]) => a.map((t, i) => ({ k, i, t }))).sort((a, b) => a.t - b.t);
const TR = D.TRAIL_ORDER.slice();
const get = x => (x.k === 'trail' ? D.TRAILS[TR[x.i]].cost : D.UPGRADES[x.k].costs[x.i]);
const set = (x, v) => { if (x.k === 'trail') D.TRAILS[TR[x.i]].cost = v; else D.UPGRADES[x.k].costs[x.i] = v; if (x.k === 'bar') D.BARS[x.i + 1].cost = v; };
const POWER = D.LEVELS; // the table core.js copied: change both
const P = require('../../src/core.js');
function round(n) {
  const runs = []; for (let i = 0; i < PLAYERS; i++) runs.push(play(5000 + 100 * n + i, KINDS.casual, END));
  const at = m => Math.min(runs[0].curve.length - 1, Math.max(0, Math.round(m * 12) - 1)), E = m => med(runs.map(r => (r.curve[at(m)] || [1])[0]));
  let last = 0, worst = 0;
  const k = n < ROUNDS * 0.6 ? 0.7 : 0.35, off = LEVEL_AT.map((t, l) => med(first(runs, 'level', l)) - t);
  for (let i = 0; i < all.length; i++) {
    // Earnings between the middle of the gap before and the gap after, so prices rise smoothly.
    const a = all[Math.max(0, i - 2)].t, b = all[Math.min(all.length - 1, i + 1)].t, gapN = Math.min(all.length - 1, i + 1) - Math.max(0, i - 2);
    let v = Math.max(5, (E(b) - E(i < 2 ? 0 : a)) / (i < 2 ? i + 2 : gapN)); v *= 0.92;
    const x = all[i], old = get(x); set(x, Math.exp(Math.log(old) * (1 - k) + Math.log(v) * k)); last = v;
  }
  // Smooth the prices along the order they should be bought in, each a clear step above the one before, so things do not become affordable in heaps.
  const lg = all.map(x => Math.log(get(x))), soft = lg.map((v, i) => (i && i < lg.length - 1 ? (lg[i - 1] + 2 * v + lg[i + 1]) / 4 : v));
  all.forEach((x, i) => { if (i) soft[i] = Math.max(soft[i], soft[i - 1] + Math.log(1.18)); set(x, Math.exp(soft[i])); });
  set({ k: 'trail', i: 0 }, FIRST_TRAIL);
  for (const t of Object.keys(BUY_AT)) for (let i = 1; i < BUY_AT[t].length; i++) { const x = { k: t, i }, p = get({ k: t, i: i - 1 }); if (get(x) < p * 1.6) set(x, p * 1.6); }
  for (let l = 1; l < 36; l++) {
    const slope = (Math.log(POWER[Math.min(35, l + 1)].power) - Math.log(Math.max(30, POWER[l - 1].power))) / (LEVEL_AT[Math.min(35, l + 1)] - LEVEL_AT[l - 1]);
    const miss = Math.max(-3, Math.min(3, isFinite(off[l]) ? off[l] : 3)); worst = Math.max(worst, Math.abs(miss));
    POWER[l].power *= Math.exp(-0.6 * k * miss * slope);
  }
  for (let l = 1; l < 36; l++) POWER[l].power = Math.max(POWER[l].power, l === 1 ? 60 : POWER[l - 1].power * 1.35);
  P.setPower(POWER.map(l => l.power));
  console.error(`round ${n}: levels off by at most ${worst.toFixed(1)} min; ` + [3, 6, 9, 12, 18, 24, 30, 33, 35].map(l => `${l}:${off[l].toFixed(1)}`).join(' '));
}
for (let n = 0; n < ROUNDS; n++) round(n);
const text = v => { v = nice(v); return v >= 1e4 ? v.toExponential().replace('e+', 'e') : String(v); };
if (process.argv.includes('--write')) {
  const fs = require('fs'), file = require('path').join(__dirname, '../../src/data.js'); let src = fs.readFileSync(file, 'utf8');
  const w = POWER.map(l => (l.i ? text(l.power) : '0')); src = src.replace(/const POWER = \[[^\]]*\]/, `const POWER = [\n    ${w.slice(0, 12).join(', ')},\n    ${w.slice(12, 24).join(', ')},\n    ${w.slice(24).join(', ')},\n  ]`);
  for (const [name, rows] of [['BARS', D.BARS], ['TRAILS', D.TRAILS]]) { const i = src.indexOf(`const ${name} = [`), j = src.indexOf('];', i); let part = src.slice(i, j);
    for (const t of rows) if (t.cost) part = part.replace(new RegExp(`(key: '${t.key}',.*?cost: )[^,} ]+`), `$1${text(t.cost)}`); src = src.slice(0, i) + part + src.slice(j); }
  for (const k of Object.keys(D.UPGRADES)) if (k !== 'bar') src = src.replace(new RegExp(`(\\n    ${k}: \\{.*?costs: )\\[[^\\]]*\\]`), `$1[${D.UPGRADES[k].costs.map(text).join(', ')}]`);
  fs.writeFileSync(file, src);
}
const show = a => '[' + a.map(nice).map(v => (v >= 1e4 ? v.toExponential().replace('e+', 'e') : v)).join(', ') + ']';
console.log('POWER ' + show(POWER.map(l => l.power).map(x => x || 1)).replace('[1,', '[0,').replace('[0,', '[0,'));
console.log('TRAILS (order of price) ' + show(TR.map(i => D.TRAILS[i].cost)));
for (const k of Object.keys(D.UPGRADES)) console.log(k + ' ' + show(D.UPGRADES[k].costs));
