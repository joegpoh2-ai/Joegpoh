// Jump for Egg in Space: a 3D Roblox-style simulator.
// Walk around, lift to build strength, go to the launch pad, time the meter and throw an egg into space.
// It hatches a pet that follows you and earns coins for upgrades. Uses three.js (vendor/three.min.js), no other libraries.
{
'use strict';

// ---------- Platform ----------
const YT = typeof ytgame !== 'undefined' ? ytgame : null;
const IN_YT = !!(YT && YT.IN_PLAYABLES_ENV);
const $ = id => document.getElementById(id);
function ytCall(fn) { try { return fn(); } catch (e) { return undefined; } }
function logWarn() { if (IN_YT) ytCall(() => YT.health.logWarning()); }
function logErr() { if (IN_YT) ytCall(() => YT.health.logError()); }

// ---------- Game data ----------
const ZONES = [
  { n: 'Backyard', h: 0, sky: '#8fdcff' },
  { n: 'Treetops', h: 30, sky: '#45b8ff' },
  { n: 'Cloud Nine', h: 150, sky: '#2ea2ff' },
  { n: 'Jet Stream', h: 800, sky: '#1f7dff' },
  { n: 'Stratosphere', h: 4e3, sky: '#2450f0' },
  { n: 'Low Orbit', h: 2e4, sky: '#3a2ee0' },
  { n: 'The Moon', h: 1e5, sky: '#3a1cc0' },
  { n: 'Red Planet', h: 5e5, sky: '#8a1cae' },
  { n: 'Ring Giant', h: 2.5e6, sky: '#4a1fd0' },
  { n: 'Nebula', h: 1.2e7, sky: '#8a1ad0' },
  { n: 'Star Nursery', h: 6e7, sky: '#3a1cc0' },
  { n: 'Edge of the Universe', h: 3e8, sky: '#2a1290' },
];
const PET_DATA = [
  [['Pebble Pup', 'cat', '#c9a27a'], ['Lawn Bunny', 'bunny', '#f3efe6'], ['Puddle Duck', 'bird', '#ffd84a'], ['Golden Hamster', 'blob', '#ffb52e']],
  [['Leafy Sprout', 'blob', '#7ccf5a'], ['Branch Owl', 'bird', '#a8774e'], ['Canopy Cat', 'cat', '#5fae4a'], ['Sunny Parrot', 'bird', '#ff6a3d']],
  [['Fluff Puff', 'blob', '#ffffff'], ['Drizzle Kitty', 'cat', '#8fb4d9'], ['Rainbow Bun', 'bunny', '#ff9ad5'], ['Storm Hawk', 'bird', '#5b6b8c']],
  [['Jet Pup', 'cat', '#d0d6e0'], ['Gale Fish', 'fish', '#6fe0f0'], ['Turbo Bun', 'bunny', '#ff7a45'], ['Thunder Drake', 'dragon', '#ffd23a']],
  [['Ozone Owl', 'bird', '#7fa8ff'], ['Aurora Fox', 'cat', '#5ff0c0'], ['Frost Jelly', 'blob', '#b8f0ff'], ['Sky Serpent', 'dragon', '#3d7bff']],
  [['Satellite Bot', 'bot', '#c0c8d6'], ['Orbit Otter', 'cat', '#9a6a4a'], ['Comet Kit', 'cat', '#ffb347'], ['Solar Drake', 'dragon', '#ff8a1f']],
  [['Crater Cat', 'cat', '#b9b9c9'], ['Moon Bun', 'bunny', '#e9e6ff'], ['Lunar Bot', 'bot', '#8f9bff'], ['Eclipse Dragon', 'dragon', '#3a2f6b']],
  [['Dust Devil', 'blob', '#d9784a'], ['Rover Pup', 'bot', '#e0a060'], ['Red Alien', 'alien', '#ff4d4d'], ['Mars Phoenix', 'bird', '#ff3b1f']],
  [['Ring Fish', 'fish', '#f0c27a'], ['Gas Blob', 'blob', '#e8a86a'], ['Storm Alien', 'alien', '#c58cff'], ['Ringmaster Drake', 'dragon', '#d4a017']],
  [['Nebula Jelly', 'blob', '#ff7ae0'], ['Cosmic Cat', 'cat', '#8a5cff'], ['Void Alien', 'alien', '#4b2a8a'], ['Starlight Phoenix', 'bird', '#ffe36b']],
  [['Baby Star', 'star', '#fff07a'], ['Pulsar Pup', 'cat', '#7af0ff'], ['Quasar Bot', 'bot', '#ff7aa8'], ['Supernova Dragon', 'dragon', '#ff4fd8']],
  [['Infinity Blob', 'blob', '#9effa8'], ['Galaxy Bun', 'bunny', '#a98bff'], ['Universe Alien', 'alien', '#3fe0d0'], ['Omega Star', 'star', '#ffffff']],
];
// Two rarer pets per place: Mythic and Secret.
const PET_DATA_RARE = [
  [['Hose Hydra', 'dragon', '#4fc3ff'], ['Lucky Clover Cat', 'cat', '#3fd16a']],
  [['Treetop Phoenix', 'bird', '#ff8a3a'], ['Secret Squirrel', 'cat', '#b0703a']],
  [['Thunder Puff', 'blob', '#d8e4ff'], ['Rainbow Pegasus', 'bird', '#ffffff']],
  [['Cyclone Drake', 'dragon', '#9fe8ff'], ['Jet Captain', 'bot', '#ff5d3a']],
  [['Aurora Serpent', 'dragon', '#6affc8'], ['Frozen Sphinx', 'cat', '#d0f4ff']],
  [['Meteor Wolf', 'cat', '#ff6a2b'], ['Astro Corgi', 'cat', '#ffcf80']],
  [['Lunar Phoenix', 'bird', '#e0e4ff'], ['Moon King', 'alien', '#fffbd0']],
  [['Lava Titan', 'bot', '#ff3b1f'], ['Martian Emperor', 'alien', '#ff8a6a']],
  [['Saturn Serpent', 'dragon', '#ffd890'], ['Ring Sovereign', 'star', '#ffe7a0']],
  [['Cosmic Kraken', 'fish', '#c46bff'], ['Nebula Sphinx', 'cat', '#ff7ae0']],
  [['Nova Titan', 'bot', '#fff07a'], ['Big Bang Bunny', 'bunny', '#ffffff']],
  [['Void Emperor', 'alien', '#2a1a4a'], ['The Creator', 'star', '#ffd23a']],
];
PET_DATA.forEach((list, z) => list.push(...PET_DATA_RARE[z]));
const PER_ZONE = 6;
const RAR = [
  { n: 'Common', c: '#9aa3b5', m: 1, w: 70, lp: 0 },
  { n: 'Rare', c: '#2f86ff', m: 3, w: 22, lp: 1 },
  { n: 'Epic', c: '#b04aff', m: 8, w: 6, lp: 2 },
  { n: 'Legendary', c: '#ff9d00', m: 25, w: 2, lp: 3 },
  { n: 'Mythic', c: '#ff2e63', m: 80, w: 0.5, lp: 3.3 },
  { n: 'Secret', c: '#12c9a8', m: 300, w: 0.08, lp: 3.6 },
];
const PETS = PET_DATA.flatMap((list, z) => list.map((p, r) => ({ id: z * PER_ZONE + r, z, r, n: p[0], s: p[1], c: p[2], inc: 2 * 4 ** z * RAR[r].m })));
// Rebirth pets: a free, strong pet at certain rebirth counts.
const REBIRTH_PETS = [
  [1, 'Phoenix Chick', 'bird', '#ffb52e', 4e3], [2, 'Reborn Bunny', 'bunny', '#ffe04a', 6e4], [3, 'Flame Fox', 'cat', '#ff5d3a', 8e5],
  [5, 'Cosmic Cub', 'cat', '#7af0ff', 1e7], [7, 'Eternal Drake', 'dragon', '#ff7ae0', 1.5e8], [10, 'Infinity Phoenix', 'bird', '#ffffff', 3e9],
];
REBIRTH_PETS.forEach(([need, n, sh, c, inc], i) => PETS.push({ id: PETS.length, z: ZONES.length, r: i < 3 ? 4 : 5, n, s: sh, c, inc, rb: need }));
const ZONE_PET_COUNT = ZONES.length * PER_ZONE;
const DB = [['Foam', 1, '#ff9ad5'], ['Plastic', 3, '#6fd0ff'], ['Iron', 8, '#6b6b7a'], ['Steel', 20, '#b9c2cf'], ['Gold', 50, '#ffc83d'],
  ['Titanium', 130, '#8fa0b8'], ['Moon Rock', 350, '#c9c6e0'], ['Meteor', 900, '#b0502e'], ['Plasma', 2400, '#4fe8ff'],
  ['Star Metal', 6500, '#fff07a'], ['Nebula', 18000, '#ff7ae0'], ['Black Hole', 50000, '#2a1a4a']];
const ICONS = {
  db: '<svg viewBox="0 0 48 48"><rect x="8" y="21" width="32" height="6" fill="#555" stroke="#111" stroke-width="2"/><rect x="3" y="11" width="9" height="26" fill="#ff5d3a" stroke="#111" stroke-width="3"/><rect x="36" y="11" width="9" height="26" fill="#ff5d3a" stroke="#111" stroke-width="3"/></svg>',
  auto: '<svg viewBox="0 0 48 48"><rect x="8" y="8" width="32" height="32" rx="4" fill="#63c3ff" stroke="#111" stroke-width="3"/><path d="M17 15l16 9-16 9z" fill="#fff" stroke="#111" stroke-width="2.5" stroke-linejoin="round"/></svg>',
  arm: '<svg viewBox="0 0 48 48"><path d="M24 4c8 7 10 17 7 28H17C14 21 16 11 24 4z" fill="#e9eef6" stroke="#111" stroke-width="3"/><rect x="20" y="14" width="8" height="8" fill="#2f86ff" stroke="#111" stroke-width="2"/><path d="M17 32l-6 9 8-3zM31 32l6 9-8-3z" fill="#ff5d3a" stroke="#111" stroke-width="2"/><path d="M20 34h8l-4 10z" fill="#ffc83d"/></svg>',
  slots: '<svg viewBox="0 0 48 48"><rect x="12" y="16" width="24" height="22" fill="#ffb52e" stroke="#111" stroke-width="3"/><path d="M12 16l3-9 7 9M36 16l-3-9-7 9" fill="#ffb52e" stroke="#111" stroke-width="3"/><rect x="17" y="22" width="4" height="6" fill="#111"/><rect x="27" y="22" width="4" height="6" fill="#111"/></svg>',
  luck: '<svg viewBox="0 0 48 48"><g fill="#3fbf5a" stroke="#111" stroke-width="2.5"><rect x="7" y="7" width="15" height="15" rx="4"/><rect x="26" y="7" width="15" height="15" rx="4"/><rect x="7" y="26" width="15" height="15" rx="4"/><rect x="26" y="26" width="15" height="15" rx="4"/></g></svg>',
  magnet: '<svg viewBox="0 0 48 48"><path d="M10 6v18a14 14 0 0028 0V6h-10v18a4 4 0 01-8 0V6z" fill="#ff5d3a" stroke="#111" stroke-width="3"/><rect x="10" y="6" width="10" height="7" fill="#e9eef6" stroke="#111" stroke-width="2"/><rect x="28" y="6" width="10" height="7" fill="#e9eef6" stroke="#111" stroke-width="2"/></svg>',
};
const UP = {
  db: { n: 'Barbell', max: DB.length - 1, cost: l => 20 * 8 ** l },
  auto: { n: 'Auto lift', max: 20, cost: l => 50 * 3 ** l },
  arm: { n: 'Rocket arm', max: 15, cost: l => 100 * 4 ** l },
  slots: { n: 'Pen slots', max: 7, cost: l => 500 * 10 ** l },
  luck: { n: 'Lucky eggs', max: 10, cost: l => 300 * 5 ** l },
  magnet: { n: 'Coin magnet', max: 20, cost: l => 200 * 3.5 ** l },
};
// Egg trails: each one repaints the egg, changes its trail and multiplies strength per lift. Kept after a rebirth.
const TRAILS = [
  { n: 'Speckled', m: 1, cost: 0, r: 0, p: 'speck', c: ['#fff3cf', '#ffb35c', '#ff7a8a'] },
  { n: 'Leafy', m: 1.3, cost: 150, r: 0, p: 'leaf', c: ['#d8f7a0', '#4fb83d', '#1f7a3a'] },
  { n: 'Bubble', m: 1.7, cost: 4e3, r: 0, p: 'bubble', c: ['#bdf3ff', '#3fb8f0', '#ffffff'] },
  { n: 'Honey', m: 2.2, cost: 6e4, r: 0, p: 'honey', c: ['#ffd65a', '#f09a1a', '#a85a10'] },
  { n: 'Lava Lamp', m: 3, cost: 1e6, r: 1, p: 'blob', c: ['#5a1fa8', '#ff4d7a', '#ffb03a'] },
  { n: 'Snowcone', m: 4, cost: 2e7, r: 1, p: 'stripe', c: ['#ffffff', '#ff6a9a', '#58c8ff'] },
  { n: 'Neon Zap', m: 5.5, cost: 4e8, r: 1, p: 'zig', c: ['#14204a', '#3dffb0', '#f6ff4a'] },
  { n: 'Candy Swirl', m: 7.5, cost: 8e9, r: 2, p: 'swirl', c: ['#ffc2ea', '#ff4fb0', '#8a5cff'] },
  { n: 'Comet', m: 10, cost: 1.5e11, r: 2, p: 'streak', c: ['#12305e', '#7ae0ff', '#ffffff'] },
  { n: 'Aurora', m: 14, cost: 3e12, r: 3, p: 'wave', c: ['#0d2b45', '#4dffb8', '#b06aff'] },
  { n: 'Supernova', m: 20, cost: 6e13, r: 4, p: 'burst', c: ['#7a0f2e', '#ff8a1f', '#fff3a0'] },
  { n: 'Wormhole', m: 30, cost: 1e15, r: 5, p: 'ring', c: ['#0a0818', '#12e0b8', '#d05aff'] },
];
const INV_MAX = 60;

// ---------- State & saving ----------
const KEY = 'jump-for-egg-in-space-save';
const fresh = () => ({ v: 2, rebirths: 0, coins: 0, strength: 0, curls: 0, best: 0, throws: 0, perfect: 0,
  up: { db: 0, auto: 0, arm: 0, slots: 0, luck: 0, magnet: 0 }, trail: 0, trails: [0], inv: [], dex: [], t: Date.now(), done: false });
let S = fresh(), TEAM = [], INC = 0;
function parseSave(str) {
  const d = fresh();
  if (!str) return d;
  try {
    const o = JSON.parse(str);
    if (!o || typeof o !== 'object') return d;
    for (const k of ['coins', 'strength', 'curls', 'best', 'throws', 'perfect', 't']) if (Number.isFinite(o[k]) && o[k] >= 0) d[k] = o[k];
    if (Number.isInteger(o.rebirths) && o.rebirths >= 0) d.rebirths = o.rebirths;
    const old = !(o.v >= 2); // version 1 saves had 4 pets per place
    const mapId = i => (old && Number.isInteger(i) ? Math.floor(i / 4) * PER_ZONE + (i % 4) : i);
    if (Array.isArray(o.inv)) o.inv = o.inv.map(mapId);
    if (Array.isArray(o.dex)) o.dex = o.dex.map(mapId);
    if (old) o.done = false;
    if (o.up && typeof o.up === 'object') for (const k in d.up) if (Number.isFinite(o.up[k])) d.up[k] = Math.min(Math.max(0, Math.floor(o.up[k])), UP[k].max);
    if (Array.isArray(o.inv)) d.inv = o.inv.filter(i => Number.isInteger(i) && PETS[i]).slice(0, INV_MAX);
    if (Array.isArray(o.dex)) d.dex = [...new Set(o.dex.filter(i => Number.isInteger(i) && PETS[i]))];
    if (Array.isArray(o.trails)) d.trails = [...new Set([0, ...o.trails.filter(i => Number.isInteger(i) && TRAILS[i])])];
    if (d.trails.includes(o.trail)) d.trail = o.trail;
    d.done = !!o.done;
  } catch (e) { logWarn(); }
  return d;
}
let loaded = false, saveTimer = 0, saveIv = 0;
async function loadGame() {
  let str = '';
  try { str = IN_YT ? await YT.game.loadData() : (localStorage.getItem(KEY) || ''); } catch (e) { logWarn(); }
  loaded = true;
  return parseSave(str);
}
async function saveGame() {
  if (!loaded) return; // YouTube rejects saves made before loadData finishes.
  clearTimeout(saveTimer); saveTimer = 0;
  S.t = Date.now();
  const str = JSON.stringify(S);
  try { if (IN_YT) await YT.game.saveData(str); else localStorage.setItem(KEY, str); } catch (e) { logWarn(); }
}
function saveSoon() { if (!saveTimer && !paused) saveTimer = setTimeout(saveGame, 1200); }
function saveInterval() { clearInterval(saveIv); saveIv = setInterval(() => { if (!paused && loaded) saveGame(); }, 15000); }

// ---------- Derived values ----------
const rbStrMult = (r = S.rebirths) => 1 + r;          // ×2 strength per lift after 1 rebirth, ×3 after 2…
const rbCoinMult = (r = S.rebirths) => 1 + 0.5 * r;   // +50% coins per rebirth
const rebirthReq = (r = S.rebirths) => 1e4 * 6 ** r;  // strength needed to rebirth
const liftMult = () => rbStrMult() * TRAILS[S.trail].m;
const gain = () => DB[S.up.db][1] * liftMult();
const armMult = () => 1.3 ** S.up.arm;
const coinMult = () => 1.25 ** S.up.magnet * rbCoinMult();
const slots = () => 3 + S.up.slots;
const predH = () => Math.max(2, S.strength * 2 * armMult());
function zoneOf(h) { let z = 0; for (let i = 0; i < ZONES.length; i++) if (h >= ZONES[i].h) z = i; return z; }
function refreshTeam() {
  TEAM = [...S.inv].sort((a, b) => PETS[b].inc - PETS[a].inc).slice(0, slots());
  INC = TEAM.reduce((s, id) => s + PETS[id].inc, 0) * coinMult();
  syncFollowers();
}
function rarWeights() { return RAR.map(r => r.w * (1 + 0.3 * S.up.luck) ** r.lp); }
function oddsOf(r) { const w = rarWeights(); return Math.max(1, Math.round(w.reduce((a, b) => a + b, 0) / w[r])); }
function rollPet(z) {
  const w = rarWeights();
  let t = Math.random() * w.reduce((a, b) => a + b, 0);
  for (let i = 0; i < PER_ZONE; i++) if ((t -= w[i]) < 0) return PETS[z * PER_ZONE + i];
  return PETS[z * PER_ZONE];
}
function addPet(p) {
  S.inv.push(p.id);
  if (S.inv.length > INV_MAX) {
    let wi = 0;
    S.inv.forEach((id, i) => { if (PETS[id].inc < PETS[S.inv[wi]].inc) wi = i; });
    S.inv.splice(wi, 1);
  }
  const isNew = !S.dex.includes(p.id);
  if (isNew) S.dex.push(p.id);
  refreshTeam();
  return isNew;
}

// ---------- Helpers ----------
const SUF = ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi', 'Sx', 'Sp', 'Oc', 'No', 'Dc'];
function fmt(n) {
  n = Math.floor(n);
  if (n < 1000) return String(n);
  let i = 0;
  while (n >= 1000 && i < SUF.length - 1) { n /= 1000; i++; }
  return (n < 10 ? n.toFixed(2) : n < 100 ? n.toFixed(1) : Math.floor(n)) + SUF[i];
}
const fmtM = h => (h < 1e5 ? Math.round(h).toLocaleString('en-US') : fmt(h)) + ' m';
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lg = h => Math.log10(Math.max(0, h) + 1);
const damp = (k, dt) => 1 - Math.exp(-k * dt);
function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function mix(a, b, t) { const A = hex2rgb(a), B = hex2rgb(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, '0')).join(''); }
function shade(h, t) { return t < 0 ? mix(h, '#000000', -t) : mix(h, '#ffffff', t); }

// ---------- Audio (respects YouTube's mute setting) ----------
let AC = null, audioOn = true;
if (YT) { const a = ytCall(() => YT.system.isAudioEnabled()); if (typeof a === 'boolean') audioOn = a; }
function tone(f, d, type = 'sine', v = 0.07, slide = 0, delay = 0) {
  if (!audioOn || paused) return;
  if (!AC) { try { AC = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { return; } }
  if (AC.state === 'suspended') AC.resume().catch(() => {});
  const t0 = AC.currentTime + delay, o = AC.createOscillator(), g = AC.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t0);
  if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, f + slide), t0 + d);
  g.gain.setValueAtTime(v, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
  o.connect(g).connect(audioOut()); o.start(t0); o.stop(t0 + d + 0.02);
}
// One compressor for everything, so stacked sounds stay punchy without crackling.
let outNode = null, noiseBuf = null;
function audioOut() { if (!outNode) { outNode = AC.createDynamicsCompressor(); outNode.threshold.value = -14; outNode.ratio.value = 6; outNode.connect(AC.destination); } return outNode; }
// Filtered noise: whooshes, thuds and cracks. f0 -> f1 is the filter sweep.
function noise(d, v, f0, f1, type = 'lowpass', delay = 0) {
  if (!audioOn || paused || !AC) return;
  if (!noiseBuf) { noiseBuf = AC.createBuffer(1, AC.sampleRate, AC.sampleRate); const a = noiseBuf.getChannelData(0); for (let i = 0; i < a.length; i++) a[i] = Math.random() * 2 - 1; }
  const t0 = AC.currentTime + delay, n = AC.createBufferSource(), f = AC.createBiquadFilter(), g = AC.createGain();
  n.buffer = noiseBuf; n.loop = true; f.type = type; f.frequency.setValueAtTime(f0, t0); f.frequency.exponentialRampToValueAtTime(Math.max(40, f1), t0 + d);
  g.gain.setValueAtTime(v, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
  n.connect(f).connect(g).connect(audioOut()); n.start(t0, Math.random()); n.stop(t0 + d + 0.02);
}
const boom = (f, d, v, delay = 0) => { tone(f, d, 'sine', v, -f * 0.72, delay); noise(d * 0.7, v * 0.7, 900, 80, 'lowpass', delay); };
const NOTES = [523, 587, 659, 784, 880, 1047, 1175, 1319, 1568, 1760, 2093, 2349];
const sfx = {
  lift: (heat = 0) => { boom(150 + heat * 40, 0.16, 0.13); noise(0.16, 0.05, 500, 2600, 'bandpass'); tone(NOTES[Math.min(11, Math.floor(heat * 11))] / 2, 0.12, 'triangle', 0.06, 90); },
  thud: (k = 1) => { boom(105, 0.2 + k * 0.12, 0.11 + k * 0.1); tone(1240, 0.12, 'triangle', 0.02 * k); tone(1870, 0.09, 'triangle', 0.014 * k); },
  mega: () => { boom(85, 0.7, 0.34); noise(0.5, 0.12, 3000, 120); [392, 523, 659, 784].forEach((f, i) => tone(f, 0.35, 'sawtooth', 0.03, 0, i * 0.045)); },
  jump: () => { tone(320, 0.16, 'triangle', 0.07, 420); noise(0.14, 0.03, 500, 2200, 'bandpass'); },
  aim: () => { tone(500, 0.1, 'triangle', 0.06, 300); noise(0.3, 0.03, 300, 1800, 'bandpass'); },
  charge: q => tone(220 + q * 620, 0.07, 'triangle', 0.018 + q * 0.03),
  throw: q => { noise(0.4, 0.09, 200, 2600, 'bandpass'); if (q === 2) [784, 988, 1319, 1568].forEach((f, i) => tone(f, 0.22, 'triangle', 0.07, 0, i * 0.06)); },
  launch: q => { boom(120, 0.6, 0.3); noise(1.5, 0.13, 500, 5200, 'bandpass'); tone(160, 1.1, 'sawtooth', 0.03, 900); if (q === 2) boom(70, 0.9, 0.3, 0.06); },
  gate: i => { tone(NOTES[Math.min(11, i)], 0.24, 'triangle', 0.075); tone(NOTES[Math.min(11, i)] * 1.5, 0.2, 'sine', 0.035, 0, 0.04); noise(0.25, 0.04, 1200, 5000, 'bandpass'); },
  fall: () => { tone(1500, 1.25, 'sine', 0.035, -1250); noise(1.3, 0.09, 700, 3400, 'bandpass'); },
  land: () => { boom(78, 0.9, 0.42); noise(0.6, 0.2, 2600, 90); tone(55, 0.7, 'square', 0.04, -20); },
  crack: (i = 0) => { noise(0.08, 0.13, 3200, 1500, 'highpass'); tone(500 + i * 170, 0.1, 'triangle', 0.07, 220); boom(140, 0.12, 0.09); },
  hatch: r => { boom(95, 0.5, 0.24); noise(0.7, 0.07, 2000, 7000, 'highpass'); const base = [523, 659, 784, 1047, 1319, 1568, 2093]; base.slice(0, 3 + Math.min(4, r)).forEach((f, i) => { tone(f, 0.4, 'triangle', 0.08, 0, i * 0.085); if (r >= 2) tone(f / 2, 0.4, 'sawtooth', 0.02, 0, i * 0.085); }); },
  coin: i => { tone(1175 + i * 45, 0.07, 'square', 0.02); tone(1568 + i * 45, 0.12, 'triangle', 0.035, 0, 0.04); },
  buy: () => { boom(130, 0.2, 0.12); [659, 988, 1319].forEach((f, i) => tone(f, 0.14, 'triangle', 0.07, 0, i * 0.06)); },
  no: () => { tone(150, 0.12, 'square', 0.04); tone(110, 0.16, 'square', 0.04, 0, 0.1); },
};

// ---------- 2D pet pictures (for the Pets list and hatch card) ----------
function poly(c, pts) { c.beginPath(); c.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]); c.closePath(); }
function box2(c, x, y, w, h, d, col, lw = 1) {
  const dx = d * 0.7, dy = d * 0.55;
  c.lineJoin = 'round'; c.strokeStyle = '#1b1036'; c.lineWidth = lw;
  c.fillStyle = shade(col, 0.28); poly(c, [x, y, x + w, y, x + w + dx, y - dy, x + dx, y - dy]); c.fill(); c.stroke();
  c.fillStyle = shade(col, -0.22); poly(c, [x + w, y, x + w + dx, y - dy, x + w + dx, y + h - dy, x + w, y + h]); c.fill(); c.stroke();
  c.fillStyle = col; c.fillRect(x, y, w, h); c.strokeRect(x, y, w, h);
}
function drawFace(c, p, fx, fy, fw, fh, r) {
  const el = (x, y, a, b, col) => { c.fillStyle = col; c.beginPath(); c.ellipse(x, y, a, b, 0, 0, 7); c.fill(); }, cx = fx + fw / 2, ey = fy + fh * 0.42, D = '#1b1036';
  c.save(); c.lineCap = c.lineJoin = 'round';
  if (p.s === 'bot') { // screen face with happy eyes
    c.fillStyle = D; c.beginPath(); c.roundRect(fx + fw * 0.1, fy + fh * 0.16, fw * 0.8, fh * 0.6, r * 0.18); c.fill();
    c.strokeStyle = '#7af0ff'; c.lineWidth = r * 0.11; for (const s of [-1, 1]) { c.beginPath(); c.arc(cx + s * fw * 0.19, ey + r * 0.08, r * 0.17, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); }
    c.beginPath(); c.arc(cx, ey + r * 0.16, r * 0.2, 0.15 * Math.PI, 0.85 * Math.PI); c.stroke(); c.restore(); return;
  }
  const eyes = p.s === 'alien' ? [-0.28, 0, 0.28] : [-0.21, 0.21], k = p.s === 'star' ? 0.8 : 1;
  for (const e of eyes) { // big shiny eyes
    const x = cx + e * fw * k, a = r * (p.s === 'alien' ? 0.17 : 0.2) * k, b = a * 1.3;
    el(x, ey, a, b, D); el(x, ey + b * 0.42, a * 0.62, b * 0.42, p.r >= 3 ? '#ff5ad0' : '#5a4dff'); el(x + a * 0.25, ey - b * 0.4, a * 0.42, b * 0.36, '#ffffff'); el(x - a * 0.35, ey + b * 0.3, a * 0.18, b * 0.16, '#ffffff');
  }
  if (p.s === 'dragon' || p.r >= 4) { c.strokeStyle = D; c.lineWidth = r * 0.09; for (const s of [-1, 1]) { c.beginPath(); c.moveTo(cx + s * fw * 0.09, ey - r * 0.27); c.lineTo(cx + s * fw * 0.33, ey - r * 0.42); c.stroke(); } } // brave brows
  for (const s of [-1, 1]) el(cx + s * fw * 0.36 * k, ey + r * 0.34, r * 0.14, r * 0.09, 'rgba(255,80,130,.6)');
  if (p.s !== 'bird') { // open smile
    const y = ey + r * 0.26, w = r * 0.19 * k, h = r * 0.27 * k; c.fillStyle = '#7a1230'; c.beginPath(); c.moveTo(cx - w, y); c.quadraticCurveTo(cx, y + h * 0.18, cx + w, y); c.quadraticCurveTo(cx + w * 0.85, y + h, cx, y + h); c.quadraticCurveTo(cx - w * 0.85, y + h, cx - w, y); c.fill(); c.strokeStyle = D; c.lineWidth = r * 0.05; c.stroke(); el(cx, y + h * 0.74, w * 0.5, h * 0.2, '#ff7a9a');
  }
  c.restore();
}
function drawPet2D(c, p, x, y, r, opts = {}) {
  const sil = !!opts.sil, col = sil ? '#3b3360' : p.c, side = sil ? '#3b3360' : shade(p.c, -0.12), lw = Math.max(1, r * 0.075);
  const w = r * 1.8, h = r * 1.5, d = r * 0.6, bx = -w / 2 - d * 0.35, by = -h / 2 + d * 0.27;
  c.save(); c.translate(x, y);
  if (!sil && p.r >= 4) {
    const g = c.createRadialGradient(0, 0, r * 0.3, 0, 0, r * 1.6);
    g.addColorStop(0, p.r === 5 ? 'rgba(120,255,230,.7)' : 'rgba(255,60,110,.6)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(-r * 1.7, -r * 1.7, r * 3.4, r * 3.4);
  }
  if (p.s === 'bunny') { box2(c, bx + w * 0.12, by - r * 0.95, r * 0.34, r * 0.98, d * 0.5, col, lw); box2(c, bx + w * 0.62, by - r * 0.95, r * 0.34, r * 0.98, d * 0.5, col, lw); }
  if (p.s === 'cat') for (const ex of [bx + w * 0.06, bx + w * 0.7]) { c.fillStyle = col; c.strokeStyle = '#1b1036'; c.lineWidth = lw; poly(c, [ex, by + 1, ex + r * 0.48, by + 1, ex + r * 0.1, by - r * 0.55]); c.fill(); c.stroke(); }
  if (p.s === 'bird' || p.s === 'dragon') { box2(c, bx - r * 0.5, by + h * 0.2, r * 0.5, r * 0.75, d * 0.4, side, lw); box2(c, bx + w + d * 0.5, by + h * 0.2, r * 0.5, r * 0.75, d * 0.4, side, lw); }
  if (p.s === 'fish') box2(c, bx + w + d * 0.4, by + h * 0.18, r * 0.55, h * 0.64, d * 0.4, side, lw);
  if (p.s === 'alien') for (const ex of [bx + w * 0.2, bx + w * 0.72]) { c.fillStyle = '#222'; c.fillRect(ex, by - r * 0.6, r * 0.1, r * 0.6); box2(c, ex - r * 0.1, by - r * 0.85, r * 0.3, r * 0.3, r * 0.2, sil ? col : '#fff07a', lw); }
  if (p.s === 'bot') { c.fillStyle = '#222'; c.fillRect(bx + w / 2 - r * 0.05, by - r * 0.55, r * 0.1, r * 0.55); box2(c, bx + w / 2 - r * 0.16, by - r * 0.8, r * 0.32, r * 0.3, r * 0.2, sil ? col : '#ff5d3a', lw); }
  if (p.s === 'dragon') for (const ex of [bx + w * 0.12, bx + w * 0.7]) box2(c, ex, by - r * 0.4, r * 0.24, r * 0.42, d * 0.3, sil ? col : '#fff4d6', lw);
  if (p.s === 'star') {
    const st = [];
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rad = i % 2 ? r * 0.55 : r * 1.12; st.push(Math.cos(a) * rad, Math.sin(a) * rad); }
    c.save(); c.translate(d * 0.45, -d * 0.35); c.fillStyle = sil ? col : shade(p.c, -0.3); poly(c, st); c.fill(); c.restore();
    c.fillStyle = col; c.strokeStyle = '#1b1036'; c.lineWidth = lw; poly(c, st); c.fill(); c.stroke();
  } else box2(c, bx, by, w, h, d, col, lw);
  if (!sil) {
    if (p.s === 'star') drawFace(c, p, -r * 0.9, -r * 0.75, r * 1.8, h, r);
    else drawFace(c, p, bx, by, w, h, r);
    if (p.s === 'bird') box2(c, bx + w * 0.4, by + h * 0.58, r * 0.36, r * 0.24, r * 0.2, '#ff9a1f', lw);
  }
  c.restore();
}

// ---------- 3D setup ----------
const T3 = window.THREE;
if (!T3) { $('loadmsg').textContent = 'Could not load the 3D engine.'; throw new Error('three.js missing'); }
// Richer colour: every built-in material gets a small saturation and contrast lift as its last step (no extra render pass).
T3.ShaderChunk.colorspace_fragment += '\n{ vec3 k = gl_FragColor.rgb; float g = dot(k, vec3(0.3, 0.59, 0.11)); k = clamp(mix(vec3(g), k, 1.26), 0.0, 1.0); gl_FragColor.rgb = clamp(mix(k, k * k * (3.0 - 2.0 * k), 0.5), 0.0, 1.0); }\n';
const cv = $('c');
let renderer;
try { renderer = new T3.WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance' }); }
catch (e) { $('loadmsg').textContent = 'This device cannot show 3D graphics.'; logErr(); throw e; }
let pixelRatio = Math.min(2, window.devicePixelRatio || 1); // drops by itself on slow devices, see watchSpeed()
renderer.setPixelRatio(pixelRatio);
const ANISO = Math.min(8, renderer.capabilities.getMaxAnisotropy());
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T3.PCFSoftShadowMap;
const scene = new T3.Scene();
scene.background = new T3.Color(ZONES[0].sky);
scene.fog = new T3.Fog(ZONES[0].sky, 130, 420);
const camera = new T3.PerspectiveCamera(60, 1, 0.1, 3000);
const hemi = new T3.HemisphereLight(0xe8f6ff, 0x9cc48c, 0.95); scene.add(hemi);
const sun = new T3.DirectionalLight(0xfff0cf, 2.35);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.04;
Object.assign(sun.shadow.camera, { left: -42, right: 42, top: 42, bottom: -42, near: 1, far: 180 });
// Gradient sky, always centred on the camera.
const skyU = { top: { value: new T3.Color('#1c86f5') }, low: { value: new T3.Color('#bdeeff') }, t: { value: 0 }, neb: { value: 0 }, ray: { value: 0.05 }, dir: { value: new T3.Vector3(0, 0.3, -1) } };
const skyDome = new T3.Mesh(new T3.SphereGeometry(1000, 32, 20), new T3.ShaderMaterial({ uniforms: skyU, side: T3.BackSide, depthWrite: false, depthTest: false,
  vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 low; uniform vec3 dir; uniform float t; uniform float neb; uniform float ray; varying vec3 vP; void main(){ vec3 d = normalize(vP); float h = clamp(d.y, 0.0, 1.0); vec3 c = mix(low, top, pow(h, 0.55));' +
    // comic-style light rays fanning out from straight ahead
    'vec3 f = normalize(dir); vec3 r = normalize(cross(f, vec3(0.0, 1.0, 0.0))); vec3 u = cross(r, f); float a = atan(dot(d, u), dot(d, r)); c += vec3(0.8, 0.95, 1.0) * ray * smoothstep(-0.25, 0.25, sin(a * 13.0 + t * 0.35)) * smoothstep(-0.2, 0.5, dot(d, f));' +
    // drifting colour clouds in space
    'float n = sin(d.x * 6.0 + sin(d.y * 5.0 + t * 0.12) * 1.6) * sin(d.y * 7.0 + sin(d.z * 5.0) * 1.8 + t * 0.08) + 0.5 * sin(d.x * 13.0 + d.y * 9.0 + sin(d.z * 11.0)); float m = 0.5 + 0.5 * sin(d.x * 3.0 + d.y * 4.0 + 1.0); c += mix(vec3(0.95, 0.1, 0.65), vec3(0.05, 0.55, 1.0), m) * smoothstep(0.0, 1.1, n) * neb; c *= 1.0 - 0.45 * neb * smoothstep(0.1, -0.9, n); gl_FragColor = vec4(c, 1.0);\n#include <colorspace_fragment>\n}' }));
skyDome.renderOrder = -10; skyDome.frustumCulled = false; scene.add(skyDome);
// A small studio sky that shiny surfaces reflect.
{
  const es = new T3.Scene();
  es.add(new T3.Mesh(new T3.SphereGeometry(50, 24, 16), new T3.ShaderMaterial({ side: T3.BackSide, vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'varying vec3 vP; void main(){ vec3 d = normalize(vP); vec3 c = d.y > 0.0 ? mix(vec3(0.75, 0.88, 1.0), vec3(0.28, 0.55, 1.0), pow(d.y, 0.6)) : mix(vec3(0.62, 0.74, 0.66), vec3(0.3, 0.42, 0.28), -d.y); c += vec3(5.0, 4.6, 3.8) * smoothstep(0.9, 0.97, dot(d, normalize(vec3(0.45, 0.8, 0.3)))); gl_FragColor = vec4(c * 0.72, 1.0); }' })));
  const pm = new T3.PMREMGenerator(renderer); scene.environment = pm.fromScene(es, 0.02).texture; pm.dispose();
}
scene.add(sun, sun.target);

const BOXG = new T3.BoxGeometry(1, 1, 1);
const matCache = {};
function mat(col, opts) {
  const key = col + (opts ? JSON.stringify(opts) : '');
  if (!matCache[key]) matCache[key] = new T3.MeshStandardMaterial(Object.assign({ color: col, roughness: 0.42, metalness: 0 }, opts || {}));
  return matCache[key];
}
function block(w, h, d, col, x = 0, y = 0, z = 0, parent) {
  const m = new T3.Mesh(BOXG, typeof col === 'string' ? mat(col) : col);
  m.scale.set(w, h, d); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
  if (parent) parent.add(m);
  return m;
}
const starGeo = (() => { const sh = new T3.Shape(); for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 0.5 : 1.05; if (i) sh.lineTo(Math.cos(a) * r, Math.sin(a) * r); else sh.moveTo(Math.cos(a) * r, Math.sin(a) * r); } const g = new T3.ExtrudeGeometry(sh, { depth: 0.4, bevelEnabled: true, bevelSize: 0.08, bevelThickness: 0.08, bevelSegments: 2 }); g.translate(0, 0, -0.2); g.rotateY(Math.PI / 2); return g; })();
const STAR = starGeo;
// Unit cube with soft, rounded edges (toy-like plastic look).
const RBOX = (() => {
  const g = new T3.BoxGeometry(1, 1, 1, 6, 6, 6), P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, r = 0.17;
  const steps = [0, 0.5 - r, 0.5 - r * 0.38, 0.5];
  const map = v => Math.sign(v) * steps[Math.round(Math.abs(v) * 6)];
  const v = new T3.Vector3(), q = new T3.Vector3(), lim = x => Math.max(-(0.5 - r), Math.min(0.5 - r, x));
  for (let i = 0; i < P.count; i++) {
    v.set(map(P.getX(i)), map(P.getY(i)), map(P.getZ(i))); q.set(lim(v.x), lim(v.y), lim(v.z)); v.sub(q).normalize();
    N.setXYZ(i, v.x, v.y, v.z); P.setXYZ(i, q.x + v.x * r, q.y + v.y * r, q.z + v.z * r);
    U.setXY(i, map(U.getX(i) - 0.5) + 0.5, map(U.getY(i) - 0.5) + 0.5);
  }
  return g;
})();
function rblock(...a) { const m = block(...a); m.geometry = RBOX; return m; }
function mesh(geo, m, x = 0, y = 0, z = 0, parent) {
  const o = new T3.Mesh(geo, typeof m === 'string' ? mat(m) : m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true;
  if (parent) parent.add(o);
  return o;
}
// Dark cartoon outline: a slightly bigger, inside-out copy of a shape, kept about the same width on screen.
const outMats = {}, smoothCache = new WeakMap();
function outMat(w) {
  return outMats[w] || (outMats[w] = new T3.ShaderMaterial({ side: T3.BackSide, uniforms: { w: { value: w } },
    vertexShader: 'uniform float w; void main(){ vec4 p = vec4(position, 1.0); vec3 n = normal;\n#ifdef USE_INSTANCING\n p = instanceMatrix * p; n = mat3(instanceMatrix) * n;\n#endif\n vec4 mv = modelViewMatrix * p; mv.xyz += normalize(normalMatrix * n) * clamp(-mv.z * 0.0048, 0.03, 0.26) * w; gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'void main(){ gl_FragColor = vec4(0.09, 0.05, 0.17, 1.0); }' }));
}
function smoothGeo(geo) { // corners need one shared direction or the outline splits open
  if (smoothCache.has(geo)) return smoothCache.get(geo);
  const g = new T3.BufferGeometry(), P = geo.attributes.position, N = geo.attributes.normal, sum = new Map(), key = i => [P.getX(i), P.getY(i), P.getZ(i)].map(v => Math.round(v * 500)).join();
  for (let i = 0; i < P.count; i++) { const k = key(i), a = sum.get(k) || [0, 0, 0]; a[0] += N.getX(i); a[1] += N.getY(i); a[2] += N.getZ(i); sum.set(k, a); }
  const n = new Float32Array(P.count * 3); for (let i = 0; i < P.count; i++) n.set(sum.get(key(i)), i * 3);
  g.setAttribute('position', P); g.setAttribute('normal', new T3.BufferAttribute(n, 3)); if (geo.index) g.setIndex(geo.index);
  smoothCache.set(geo, g); return g;
}
function outline(root, w = 1, min = 0.12) { // min: skip parts smaller than this
  const list = []; root.updateMatrixWorld(true); const sc = new T3.Vector3();
  root.traverse(o => { if (!o.isMesh || o.isInstancedMesh || o.userData.out) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (!m.isMeshStandardMaterial || m.transparent) return; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); o.getWorldScale(sc); if (o.geometry.boundingSphere.radius * Math.max(Math.abs(sc.x), Math.abs(sc.y), Math.abs(sc.z)) >= min) list.push(o); });
  for (const o of list) { const c = new T3.Mesh(smoothGeo(o.geometry), outMat(w)); c.userData.out = true; o.add(c); }
  return root;
}
// Material painted on a canvas; lit(c) paints the parts that glow.
function paintMat(w, h, draw, lit, opts = {}) {
  const m = new T3.MeshStandardMaterial(Object.assign({ map: canvasTex(w, h, draw), roughness: 0.35 }, opts)); m.map.anisotropy = ANISO;
  if (lit) { m.emissiveMap = canvasTex(w, h, (c) => { c.fillStyle = '#000'; c.fillRect(0, 0, w, h); lit(c); }); m.emissive = new T3.Color('#ffffff'); m.emissiveIntensity = 1.1; }
  return m;
}
const starPath = (c, x, y, r, k = 0.48) => { c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r * k : r; c.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } c.closePath(); };
// Multi-line sign whose text can change. lines: [text, colour, px]. Only redraws when the text changes.
function makeSign(width, flat = false) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 256;
  const tex = new T3.CanvasTexture(c); tex.colorSpace = T3.SRGBColorSpace; tex.anisotropy = 4;
  const obj = flat ? new T3.Mesh(new T3.PlaneGeometry(1, 0.5), new T3.MeshBasicMaterial({ map: tex, transparent: true }))
    : new T3.Sprite(new T3.SpriteMaterial({ map: tex, depthWrite: false }));
  obj.scale.set(width, flat ? width : width / 2, 1);
  let key = '';
  return { obj, set(lines) {
    const k = JSON.stringify(lines); if (k === key) return; key = k;
    const g = c.getContext('2d'); g.clearRect(0, 0, 512, 256); g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.strokeStyle = '#141a33';
    let y = 128 - lines.reduce((a, l) => a + l[2] * 1.12, 0) / 2;
    for (const [t, col, px] of lines) {
      g.font = `${px}px Lilita, "Arial Black", system-ui, sans-serif`; g.lineWidth = px * 0.24; y += px * 0.56;
      g.strokeText(t, 256, y, 490); g.fillStyle = col; g.fillText(t, 256, y, 490); y += px * 0.56;
    }
    tex.needsUpdate = true;
  }, dispose() { tex.dispose(); obj.material.dispose(); } };
}
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new T3.CanvasTexture(c); t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 4;
  return t;
}
// Outlined text label that always faces the camera.
const LABELS = []; // redrawn once the game font has loaded
function label(text, color = '#ffffff', scale = 1) {
  const draw = (c, w, h) => {
    c.clearRect(0, 0, w, h); c.font = '78px Lilita, "Arial Black", system-ui, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.lineJoin = 'round'; c.lineWidth = 20; c.strokeStyle = '#1a1030'; c.strokeText(text, w / 2, h / 2 + 4, w - 24);
    const g = c.createLinearGradient(0, h * 0.2, 0, h * 0.85); g.addColorStop(0, '#ffffff'); g.addColorStop(0.45, color); g.addColorStop(1, shade(color, -0.18)); c.fillStyle = g; c.fillText(text, w / 2, h / 2 + 4, w - 24);
  };
  const tex = canvasTex(512, 128, draw); LABELS.push(() => { draw(tex.image.getContext('2d'), 512, 128); tex.needsUpdate = true; });
  const sp = new T3.Sprite(new T3.SpriteMaterial({ map: tex, depthWrite: false }));
  sp.scale.set(8 * scale, 2 * scale, 1);
  return sp;
}

// ---------- World ----------
const LIFT_PAD = new T3.Vector3(-10, 0, 0), LAUNCH = new T3.Vector3(10, 0, 0), SHOP = new T3.Vector3(-13, 0, -14), TRAILSHOP = new T3.Vector3(13, 0, -14);
const PEN = { x: 16, z0: -41, z1: -21, gate: 2.7 }; // the pet pen: |x| < 16, z between z0 and z1, gate in the front middle
const WORLD_R = 58;
// Lawn: two bright greens in a checker, covered in small studs. One texture tile is 8 x 8 studs of world space.
const studTex = canvasTex(1024, 1024, (c) => {
  const R = 1024 / 8;
  for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { c.fillStyle = (i + j) % 2 ? '#4fdd2e' : '#1f9f1a'; c.fillRect(i * 512, j * 512, 512, 512); }
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    const x = (i + 0.5) * R, y = (j + 0.5) * R, light = ((i >> 2) + (j >> 2)) % 2;
    c.fillStyle = 'rgba(0,60,0,.32)'; c.beginPath(); c.arc(x + 4, y + 6, 33, 0, 7); c.fill();
    c.fillStyle = light ? '#62ee3e' : '#2bb322'; c.beginPath(); c.arc(x, y, 32, 0, 7); c.fill();
    c.strokeStyle = 'rgba(240,255,200,.5)'; c.lineWidth = 5; c.beginPath(); c.arc(x, y, 29, Math.PI * 0.95, Math.PI * 1.6); c.stroke();
  }
});
studTex.wrapS = studTex.wrapT = T3.RepeatWrapping; studTex.repeat.set(75, 75); studTex.anisotropy = ANISO;
const ground = new T3.Mesh(new T3.PlaneGeometry(600, 600), new T3.MeshStandardMaterial({ map: studTex, roughness: 0.75, envMapIntensity: 0.55 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
// Soft dark patch that seats an object on the ground.
const aoTex = canvasTex(128, 128, (c) => { const g = c.createRadialGradient(64, 64, 20, 64, 64, 64); g.addColorStop(0, 'rgba(0,30,10,.55)'); g.addColorStop(1, 'rgba(0,30,10,0)'); c.fillStyle = g; c.fillRect(0, 0, 128, 128); });
const aoMat = new T3.MeshBasicMaterial({ map: aoTex, transparent: true, depthWrite: false });
function seat(x, z, w, d = w) { const m = new T3.Mesh(new T3.PlaneGeometry(w, d), aoMat); m.rotation.x = -Math.PI / 2; m.position.set(x, 0.02, z); m.renderOrder = -1; scene.add(m); return m; }
// Painted planks for the stands.
const plankTex = canvasTex(256, 256, (c) => {
  for (let i = 0; i < 4; i++) { c.fillStyle = ['#ffe2b0', '#ffd99c', '#ffe7bd', '#fbd291'][i]; c.fillRect(0, i * 64, 256, 64); c.fillStyle = 'rgba(150,80,20,.55)'; c.fillRect(0, i * 64 + 60, 256, 4); c.fillStyle = 'rgba(255,255,255,.5)'; c.fillRect(0, i * 64, 256, 4);
    c.strokeStyle = 'rgba(170,100,40,.28)'; c.lineWidth = 2; for (let k = 0; k < 3; k++) { c.beginPath(); c.moveTo(0, i * 64 + 16 + k * 14); c.bezierCurveTo(80, i * 64 + 8 + k * 16, 170, i * 64 + 26 + k * 12, 256, i * 64 + 16 + k * 14); c.stroke(); } }
});
const plankMat = new T3.MeshStandardMaterial({ map: plankTex, roughness: 0.55 });

// Lift zone
const liftPad = new T3.Mesh(new T3.CylinderGeometry(3.6, 3.6, 0.3, 40), [mat('#ff8a1f'), paintMat(512, 512, (c) => {
  const g = c.createRadialGradient(256, 256, 30, 256, 256, 256); g.addColorStop(0, '#fff07a'); g.addColorStop(1, '#ffb400'); c.fillStyle = g; c.fillRect(0, 0, 512, 512); c.translate(256, 256);
  for (let i = 0; i < 24; i++) { c.rotate(Math.PI / 12); c.fillStyle = i % 2 ? '#ff5a1f' : '#ffffff'; c.beginPath(); c.moveTo(-26, -256); c.lineTo(26, -256); c.lineTo(16, -205); c.lineTo(-16, -205); c.fill(); }
  c.fillStyle = 'rgba(200,90,0,.5)'; starPath(c, 6, 10, 165); c.fill(); c.fillStyle = '#ffffff'; starPath(c, 0, 0, 160); c.fill(); c.fillStyle = '#ff5a1f'; starPath(c, 0, 0, 125); c.fill(); c.fillStyle = '#ffe04a'; starPath(c, 0, 0, 72); c.fill();
}), mat('#ff8a1f')]); liftPad.position.copy(LIFT_PAD).setY(0.15); liftPad.receiveShadow = true; scene.add(liftPad); outline(liftPad);
const liftSign = label('LIFT ZONE ×2', '#ffe04a', 1); liftSign.position.copy(LIFT_PAD).setY(9.5); scene.add(liftSign);
// Bar stand: shows the next bar you can buy, with a buy pad in front.
const barStand = new T3.Group(); barStand.position.set(-21, 0, -3); scene.add(barStand);
mesh(new T3.CylinderGeometry(3.6, 4.1, 0.8, 36), '#4a35b8', 0, 0.4, 0, barStand); mesh(new T3.CylinderGeometry(3, 3, 0.2, 36), '#7a5cf0', 0, 0.86, 0, barStand);
mesh(new T3.TorusGeometry(3.3, 0.2, 10, 44), mat('#7af0ff', { emissive: '#1a8aa0' }), 0, 0.82, 0, barStand).rotation.x = Math.PI / 2;
const showBar = new T3.Group(); showBar.position.y = 4.2; barStand.add(showBar); outline(barStand);
const barSign = makeSign(11); barSign.obj.position.y = 9.4; barStand.add(barSign.obj);
// Buy pads: walk on to buy.
const BUYPADS = [];
function buyPad(x, z, k) {
  const g = new T3.Group(); g.position.set(x, 0, z); scene.add(g);
  mesh(new T3.CylinderGeometry(2.1, 2.3, 0.24, 32), '#39406b', 0, 0.12, 0, g);
  const top = mesh(new T3.CylinderGeometry(1.75, 1.75, 0.3, 32), new T3.MeshStandardMaterial({ color: '#8a90a8', roughness: 0.5 }), 0, 0.17, 0, g);
  const sign = makeSign(5); sign.obj.position.y = 2.7; g.add(sign.obj);
  BUYPADS.push({ x, z, k, top, sign, inside: false });
}
buyPad(-20, 7, 'db'); buyPad(8, -17.2, 'slots');
// Launch pad
const launchPad = new T3.Group(); launchPad.position.copy(LAUNCH); scene.add(launchPad);
const lpBase = new T3.Mesh(new T3.CylinderGeometry(3.6, 3.9, 0.8, 40), [paintMat(1024, 64, (c) => { c.fillStyle = '#2a2350'; c.fillRect(0, 0, 1024, 64); c.fillStyle = '#ffc21a'; for (let i = 0; i < 16; i++) { c.beginPath(); c.moveTo(i * 64, 64); c.lineTo(i * 64 + 32, 64); c.lineTo(i * 64 + 56, 0); c.lineTo(i * 64 + 24, 0); c.fill(); } }), paintMat(512, 512, (c) => {
  c.fillStyle = '#352c66'; c.fillRect(0, 0, 512, 512); c.translate(256, 256); for (let i = 0; i < 12; i++) { c.rotate(Math.PI / 6); c.fillStyle = i % 2 ? '#463a86' : '#2a2252'; c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, 256, 0, Math.PI / 6); c.fill(); c.fillStyle = '#7af0ff'; c.beginPath(); c.moveTo(150, -16); c.lineTo(178, 0); c.lineTo(150, 16); c.lineTo(132, 16); c.lineTo(158, 0); c.lineTo(132, -16); c.fill(); }
  c.strokeStyle = '#ffd21f'; c.lineWidth = 10; for (const r of [70, 110]) { c.beginPath(); c.arc(0, 0, r, 0, 7); c.stroke(); } c.fillStyle = '#ff4fa8'; starPath(c, 0, 0, 58); c.fill();
}), mat('#2a2350')]); lpBase.position.y = 0.4; lpBase.receiveShadow = true; lpBase.castShadow = true; launchPad.add(lpBase);
const lpRing = new T3.Mesh(new T3.TorusGeometry(3.0, 0.22, 8, 40), mat('#ffd23a', { emissive: '#7a5a00' })); lpRing.rotation.x = Math.PI / 2; lpRing.position.y = 0.85; launchPad.add(lpRing);
const beam = new T3.Mesh(new T3.CylinderGeometry(2.6, 2.6, 18, 24, 1, true), new T3.MeshBasicMaterial({ color: '#ffe04a', transparent: true, opacity: 0.16, side: T3.DoubleSide, depthWrite: false }));
beam.position.y = 9.8; launchPad.add(beam);
const launchSign = label('LAUNCH PAD', '#ffffff', 1); launchSign.position.set(0, 7, 0); launchPad.add(launchSign);
// Shop stand (upgrades)
function matPad(a, b) { // round floor mat with rings and a star
  return [mat(shade(a, -0.3)), paintMat(256, 256, (c) => { c.fillStyle = a; c.fillRect(0, 0, 256, 256); c.translate(128, 128); c.strokeStyle = b; c.lineWidth = 12; c.beginPath(); c.arc(0, 0, 112, 0, 7); c.stroke(); c.strokeStyle = shade(a, 0.35); c.lineWidth = 8; c.beginPath(); c.arc(0, 0, 88, 0, 7); c.stroke(); c.fillStyle = b; starPath(c, 0, 0, 64); c.fill(); }), mat(a)];
}
const shop = new T3.Group(); shop.position.copy(SHOP); scene.add(shop);
rblock(7, 3, 3, paintMat(512, 256, (c) => { for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? '#ff4fa8' : '#7a3df0'; c.fillRect(i * 64, 0, 64, 256); } c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(0, 210, 512, 46); for (let i = 0; i < 8; i++) { c.fillStyle = '#ffe04a'; starPath(c, i * 64 + 32, 120, 24); c.fill(); } }), 0, 1.5, 0, shop); rblock(7.5, 0.6, 3.5, '#ffd21f', 0, 3.1, 0, shop);
for (const sx of [-3.2, 3.2]) mesh(new T3.CylinderGeometry(0.2, 0.2, 4.4, 12), '#8a5a32', sx, 5, 1.2, shop);
for (let i = 0; i < 7; i++) { const a = rblock(1.08, 0.6, 4.4, i % 2 ? '#ffffff' : '#ff5d3a', -3.1 + i * 1.035, 7.1, 0.5, shop); a.rotation.x = 0.16; }
const shopSign = label('UPGRADES', '#7cea5c', 1); shopSign.position.set(0, 9.4, 0); shop.add(shopSign);
mesh(new T3.CylinderGeometry(2.4, 2.4, 0.2, 32), matPad('#7a3df0', '#ffd21f'), 0, 0.1, 3.8, shop);
// Trail stand: a little observatory with sample eggs on the counter (eggs are added once their skins exist)
const trailShop = new T3.Group(); trailShop.position.copy(TRAILSHOP); scene.add(trailShop);
mesh(new T3.CylinderGeometry(3.7, 3.9, 2.6, 32), '#46508c', 0, 1.3, 0, trailShop);
mesh(new T3.CylinderGeometry(4, 4, 0.4, 32), '#7af0ff', 0, 2.75, 0, trailShop);
for (let i = 0; i < 4; i++) { const a = Math.PI / 4 + i * Math.PI / 2; mesh(new T3.CylinderGeometry(0.2, 0.2, 3.6, 12), '#e9eef6', Math.cos(a) * 3.3, 4.7, Math.sin(a) * 3.3, trailShop); }
mesh(new T3.SphereGeometry(4.1, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2), mat('#ff8ac4', { side: T3.DoubleSide }), 0, 6.4, 0, trailShop);
mesh(new T3.TorusGeometry(4.1, 0.22, 10, 40), '#ffffff', 0, 6.4, 0, trailShop).rotation.x = Math.PI / 2;
const trailSign = label('TRAILS', '#ff9ad5', 1); trailSign.position.set(0, 12, 0); trailShop.add(trailSign);
mesh(new T3.CylinderGeometry(2.4, 2.4, 0.2, 32), matPad('#ff3f9a', '#ffffff'), 0, 0.1, 5.2, trailShop);
// Pet pen
const pen = new T3.Group(); scene.add(pen);
{
  const W2 = PEN.x, za = PEN.z0, zb = PEN.z1, post = (x, z) => { mesh(new T3.CylinderGeometry(0.3, 0.34, 2.3, 12), '#ffffff', x, 1.15, z, pen); mesh(new T3.SphereGeometry(0.42, 14, 10), '#ff8ac4', x, 2.45, z, pen); };
  const lawn = mesh(new T3.PlaneGeometry(W2 * 2, zb - za), new T3.MeshStandardMaterial({ color: '#ffe9a8', transparent: true, opacity: 0.42 }), 0, 0.03, (za + zb) / 2, pen); lawn.rotation.x = -Math.PI / 2; lawn.castShadow = false;
  for (let x = -W2; x <= W2; x += 4) { post(x, za); if (Math.abs(x) > 3) post(x, zb); }
  for (let z = za + 4; z < zb; z += 4) { post(-W2, z); post(W2, z); }
  for (const y of [0.85, 1.65]) {
    rblock(W2 * 2, 0.28, 0.2, '#7ad8e8', 0, y, za, pen);
    for (const s of [-1, 1]) { rblock(W2 - 3.4, 0.28, 0.2, '#7ad8e8', s * (W2 + 3.4) / 2, y, zb, pen); rblock(0.2, 0.28, zb - za, '#7ad8e8', s * W2, y, (za + zb) / 2, pen); }
  }
  for (const s of [-1, 1]) mesh(new T3.CylinderGeometry(0.42, 0.5, 7, 16), '#ffffff', s * 3.4, 3.5, zb, pen);
  const arch = mesh(new T3.TorusGeometry(3.4, 0.42, 12, 28, Math.PI), '#ff8ac4', 0, 7, zb, pen); arch.scale.y = 0.75;
  rblock(7.6, 2.5, 0.4, '#39406b', 0, 6.4, zb + 0.1, pen);
  // Nest, water bowl and bushes
  mesh(new T3.TorusGeometry(1.5, 0.5, 10, 24), '#e0b45a', -10, 0.4, -36, pen).rotation.x = Math.PI / 2;
  for (const [x, z] of [[-10.4, -36], [-9.5, -35.7], [-10, -36.6]]) { const e = mesh(new T3.SphereGeometry(0.45, 14, 10), '#fff6e6', x, 0.75, z, pen); e.scale.y = 1.25; }
  mesh(new T3.CylinderGeometry(1.5, 1.2, 0.6, 24), '#ff8ac4', 10, 0.3, -36, pen); mesh(new T3.CylinderGeometry(1.25, 1.25, 0.1, 24), mat('#58c8ff', { roughness: 0.15 }), 10, 0.58, -36, pen);
  for (const [x, z, r] of [[-13.5, -39, 1.2], [13.5, -39, 1.4], [12, -39.6, 0.9]]) mesh(new T3.IcosahedronGeometry(r, 2), '#3fa34d', x, r * 0.7, z, pen);
}
const penSign = makeSign(7, true); penSign.obj.position.set(0, 6.45, PEN.z1 + 0.34); pen.add(penSign.obj);
const inPen = (x, z) => Math.abs(x) < PEN.x && z > PEN.z0 && z < PEN.z1;
// Trees, hills and a fence ring
const LEAVES = [], TREES = [], LEAF = new T3.IcosahedronGeometry(1, 3);
function tree(x, z, sc = 1) {
  const g = new T3.Group(); g.position.set(x, 0, z); g.scale.setScalar(sc); scene.add(g);
  mesh(new T3.CylinderGeometry(0.6, 0.95, 6, 12), '#a8683a', 0, 3, 0, g);
  for (const [lx, ly, lz, r, c] of [[0, 7.2, 0, 3.3, '#1fae34'], [-2.3, 6.8, 0.6, 2.1, '#16962c'], [2.2, 7, -0.5, 2.2, '#22b53a'], [0.4, 6.7, 2.2, 1.9, '#1a9f30'], [0.2, 9.8, 0, 2.4, '#4bdc4a'], [-1.2, 8.9, 1.4, 1.5, '#3ccb42']]) LEAVES.push([x + lx * sc, ly * sc, z + lz * sc, r * sc, c]);
  outline(g);
  seat(x, z, 9 * sc);
  TREES.push({ x, z, r: 1.6 * sc });
}
[[-24, -18, 1.2], [-30, 8, 1], [22, -22, 1.1], [30, 14, 1.3], [-18, 26, 0.9], [14, 28, 1], [-40, -30, 1.4], [42, -8, 1.2], [0, 40, 1.3], [-46, 18, 1.1], [36, 36, 1], [29, -44, 1.2]].forEach(a => tree(...a));
const LAYERS = []; // [mesh, lowest, highest camera level it can be seen from]
// All leaves in two draw calls (leaves + their outline)
function instanced(geo, material, list, outW = 0, parent = scene, seen = parent === scene ? [-1, 4.5] : null) { // list: [x, y, z, scale | [sx, sy, sz], colour, ry, rx, rz]
  const m = new T3.InstancedMesh(geo, material, list.length), o = new T3.Object3D(), col = new T3.Color();
  list.forEach(([x, y, z, sc, c, ry = 0, rx = 0, rz = 0], i) => { o.position.set(x, y, z); o.rotation.set(rx, ry, rz); if (Array.isArray(sc)) o.scale.set(...sc); else o.scale.setScalar(sc); o.updateMatrix(); m.setMatrixAt(i, o.matrix); if (c) m.setColorAt(i, col.set(c)); });
  m.castShadow = m.receiveShadow = true; m.frustumCulled = false; parent.add(m);
  if (outW) { const k = new T3.InstancedMesh(smoothGeo(geo), outMat(outW), list.length); k.instanceMatrix = m.instanceMatrix; k.frustumCulled = false; parent.add(k); m.userData.outline = k; if (seen) LAYERS.push([k, ...seen]); }
  if (seen) LAYERS.push([m, ...seen]);
  return m;
}
const plain = new T3.MeshStandardMaterial({ roughness: 0.42 });
instanced(LEAF, plain, LEAVES, 1.2);
// Soft hills
for (const [x, z, r, h, c] of [[-95, -70, 38, 0.5, '#3fd04a'], [78, -92, 44, 0.45, '#35c443'], [108, 30, 34, 0.5, '#3fd04a'], [-108, 45, 40, 0.42, '#35c443'], [5, -128, 56, 0.4, '#48d852'], [40, 110, 46, 0.4, '#3fd04a'], [-50, 112, 40, 0.45, '#35c443']]) { const m = mesh(new T3.SphereGeometry(r, 32, 16), c, x, -4, z, scene); m.scale.y = h; m.castShadow = false; }
// Launch town: candy-coloured towers, domes and parked rockets all the way round.
{
  const winTex = canvasTex(128, 256, (c) => { // white walls take the tower's colour; round-topped windows glow a little
    c.fillStyle = '#fff'; c.fillRect(0, 0, 128, 256); c.fillStyle = 'rgba(0,0,40,.12)'; c.fillRect(0, 122, 128, 6); c.fillRect(0, 250, 128, 6);
    for (let j = 0; j < 2; j++) for (let i = 0; i < 2; i++) { const x = 14 + i * 60, y = 26 + j * 128; c.fillStyle = 'rgba(20,30,90,.55)'; c.beginPath(); c.roundRect(x - 4, y - 4, 48, 80, 24); c.fill(); const g = c.createLinearGradient(0, y, 0, y + 72); g.addColorStop(0, '#d9fbff'); g.addColorStop(1, (i + j) % 2 ? '#ffe37a' : '#5fc8ff'); c.fillStyle = g; c.beginPath(); c.roundRect(x, y, 40, 72, 20); c.fill(); }
  });
  winTex.wrapS = winTex.wrapT = T3.RepeatWrapping; winTex.anisotropy = ANISO;
  const cols = ['#ff8ab8', '#5cc8ff', '#ffc94a', '#a98bff', '#52e0c4', '#ff9a5a'], rr = rngOf(11);
  for (let i = 0; i < 30; i++) {
    const a = i / 30 * Math.PI * 2 + rr() * 0.1, d = 76 + rr() * 30, x = Math.sin(a) * d, z = Math.cos(a) * d, col = cols[i % 6], h = 18 + rr() * 34, w = 9 + rr() * 5, kind = i % 5;
    const g = new T3.Group(); g.position.set(x, 0, z); g.rotation.y = a + Math.PI; scene.add(g);
    if (kind === 3) { // rocket on its stand
      mesh(new T3.CylinderGeometry(5, 5.6, 2, 24), '#5b6aa8', 0, 1, 0, g); mesh(new T3.CylinderGeometry(3, 3.4, 20, 24), '#ffffff', 0, 14, 0, g); mesh(new T3.CylinderGeometry(3.45, 3.5, 3, 24), col, 0, 9, 0, g);
      mesh(new T3.ConeGeometry(3, 7, 24), col, 0, 27.5, 0, g); const win = mesh(new T3.SphereGeometry(1.4, 16, 12), mat('#6fe0ff', { roughness: 0.1 }), 0, 19, 2.4, g); win.scale.z = 0.5;
      for (let k = 0; k < 4; k++) { const f = new T3.Group(); f.rotation.y = k * Math.PI / 2 + 0.78; g.add(f); rblock(0.8, 7, 4, col, 0, 6, 4.4, f).rotation.x = -0.35; }
    } else {
      const t = winTex.clone(); t.repeat.set(2, Math.max(2, Math.round(h / 9))); t.needsUpdate = true;
      const m = new T3.MeshStandardMaterial({ color: col, map: t, roughness: 0.3, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.06 });
      if (kind === 1) { mesh(new T3.CylinderGeometry(w * 0.55, w * 0.6, h, 28), m, 0, h / 2, 0, g); mesh(new T3.SphereGeometry(w * 0.56, 28, 12, 0, 7, 0, Math.PI / 2), '#ffffff', 0, h, 0, g); }
      else { mesh(BOXG, m, 0, h / 2, 0, g).scale.set(w, h, w); rblock(w + 1.4, 1.6, w + 1.4, '#ffffff', 0, h + 0.4, 0, g); if (kind === 2) mesh(new T3.ConeGeometry(w * 0.62, 7, 4), shade(col, -0.12), 0, h + 4.6, 0, g).rotation.y = Math.PI / 4; else rblock(w * 0.55, 4, w * 0.55, m, 0, h + 3, 0, g); }
      mesh(new T3.CylinderGeometry(0.15, 0.15, 5, 8), '#ffffff', 0, h + 8, 0, g); mesh(new T3.SphereGeometry(0.6, 12, 8), mat('#ff4d6a', { emissive: '#ff2040' }), 0, h + 10.6, 0, g);
    }
    g.traverse(o => { o.castShadow = o.receiveShadow = false; }); outline(g, 1.1, 1);
  }
}
// Hedge ring with flowers, plus flower patches on the lawn (all instanced: three draw calls).
{
  const rr = rngOf(5), N = 90, o = new T3.Object3D(), col = new T3.Color();
  const hedge = new T3.InstancedMesh(RBOX, mat('#22b338', {}), N), F = 420, petal = new T3.InstancedMesh(new T3.IcosahedronGeometry(0.3, 1), new T3.MeshStandardMaterial({ roughness: 0.5 }), F), leaf = new T3.InstancedMesh(new T3.ConeGeometry(0.16, 0.6, 5), mat('#22b338'), F);
  for (let i = 0; i < N; i++) { const a = i / N * Math.PI * 2; o.position.set(Math.sin(a) * (WORLD_R + 2), 1.2 + (i % 2) * 0.25, Math.cos(a) * (WORLD_R + 2)); o.rotation.set(0, a, 0); o.scale.set(4.6, 3 + (i % 2) * 0.5, 2.6); o.updateMatrix(); hedge.setMatrixAt(i, o.matrix); }
  const fc = ['#ff5fa8', '#ffffff', '#ffd83a', '#b98aff', '#ff7a4a'];
  for (let i = 0; i < F; i++) {
    const a = rr() * Math.PI * 2; let x, y = 0.5, z;
    if (i < 200) { x = Math.sin(a) * (WORLD_R + 0.75); z = Math.cos(a) * (WORLD_R + 0.75); y = 0.6 + rr() * 2; } // on the hedge
    else { const k = Math.floor((i - 200) / 11), A = k * 2.4, D = 21 + (k * 7.3) % 32; x = Math.sin(A) * D + (rr() - 0.5) * 4; z = Math.cos(A) * D + (rr() - 0.5) * 4; if (Math.abs(x) < PEN.x + 1 && z < PEN.z1 + 2) z = PEN.z1 + 60; }
    o.rotation.set(0, a, 0); o.scale.setScalar(0.8 + rr() * 0.6); o.position.set(x, y, z); o.updateMatrix(); petal.setMatrixAt(i, o.matrix); petal.setColorAt(i, col.set(fc[Math.floor(i / 11) % 5]));
    o.position.y = i < 200 ? -5 : 0.22; o.updateMatrix(); leaf.setMatrixAt(i, o.matrix);
  }
  hedge.castShadow = hedge.receiveShadow = petal.castShadow = true; for (const m of [hedge, petal, leaf]) { m.frustumCulled = false; scene.add(m); }
}
// Festival layer: poles with bunting and coloured lights, crystals, giant mushrooms, a golden egg monument and balls to kick
const bulbs = [], flagsL = [], crystals = [];
{
  const rr = rngOf(31), n = 24, D = WORLD_R - 1.5, poles = [], wire = [], cs = ['#ff3d6e', '#ffd21f', '#2fd8ff', '#7dff3a', '#c04dff', '#ff8a1f'];
  for (let i = 0; i < n; i++) {
    const a = i / n * 6.2832, b = (i + 1) / n * 6.2832, A = [Math.sin(a) * D, Math.cos(a) * D], B = [Math.sin(b) * D, Math.cos(b) * D];
    poles.push([A[0], 4.5, A[1], [0.55, 9, 0.55], i % 2 ? '#ffffff' : '#ff5fa8']); poles.push([A[0], 9.3, A[1], [1.3, 1.3, 1.3], cs[i % 6]]);
    for (let k = 0; k <= 12; k++) { const u = k / 12, x = A[0] + (B[0] - A[0]) * u, z = A[1] + (B[1] - A[1]) * u, y = 8.9 - Math.sin(u * Math.PI) * 2.1; if (k) { wire.push(px, py, pz, x, y, z); } var px = x, py = y, pz = z; if (k && k < 12) { if (k % 2) flagsL.push([x, y - 0.75, z, [1.25, 1.5, 0.08], cs[(i + k) % 6], (a + b) / 2, Math.PI]); else bulbs.push([x, y - 0.3, z, 0.42, cs[(i * 2 + k) % 6]]); } }
  }
  instanced(new T3.CylinderGeometry(0.5, 0.5, 1, 14), plain, poles.filter((_, i) => i % 2 === 0), 1); instanced(new T3.SphereGeometry(0.5, 16, 12), plain, poles.filter((_, i) => i % 2), 1);
  instanced(new T3.CylinderGeometry(0.62, 0, 1, 3), plain, flagsL, 0.8); instanced(new T3.SphereGeometry(1, 8, 6), new T3.MeshBasicMaterial(), bulbs, 0.7).castShadow = false;
  const wg = new T3.BufferGeometry(); wg.setAttribute('position', new T3.Float32BufferAttribute(wire, 3)); scene.add(new T3.LineSegments(wg, new T3.LineBasicMaterial({ color: '#2a1a44' })));
  for (let i = 0; i < 13; i++) { const a = i * 2.39996 + 0.5, d = 40 + rr() * 13, x = Math.sin(a) * d, z = Math.cos(a) * d; if (Math.abs(x) < PEN.x + 5 && z < PEN.z1 + 4) continue; const c = ['#ff4fd0', '#35d6ff', '#9a5cff', '#4dffb0'][i % 4]; for (let k = 0; k < 5; k++) { const q = k * 1.26 + rr(), h = k ? 1.6 + rr() * 2 : 5; crystals.push([x + (k ? Math.cos(q) * 1.2 : 0), h * 0.42, z + (k ? Math.sin(q) * 1.2 : 0), [0.75 + (k ? 0 : 0.5), h, 0.75 + (k ? 0 : 0.5)], k % 2 ? shade(c, 0.35) : c, q, k ? Math.sin(q) * 0.42 : 0, k ? -Math.cos(q) * 0.42 : 0]); } seat(x, z, 6); TREES.push({ x, z, r: 1.6 }); }
  const cg = new T3.CylinderGeometry(0.5, 0.62, 0.7, 6).translate(0, -0.05, 0), tip = new T3.ConeGeometry(0.5, 0.35, 6).translate(0, 0.475, 0), cm = new T3.MeshStandardMaterial({ flatShading: true, roughness: 0.12, emissive: '#5a1a90', emissiveIntensity: 0.35 });
  instanced(cg, cm, crystals, 1); instanced(tip, cm, crystals, 1);
  const spot = c => paintMat(256, 128, (g) => { g.fillStyle = c; g.fillRect(0, 0, 256, 128); g.fillStyle = '#fff'; for (let i = 0; i < 16; i++) { g.beginPath(); g.ellipse((i * 67) % 256, 14 + (i * 37) % 58, 11 + (i % 3) * 4, 8 + (i % 3) * 2, 0, 0, 7); g.fill(); } });
  for (const [x, z, k, c] of [[-34, -8, 1.5, '#ff3f5f'], [-37, -12, 0.9, '#ff8a1f'], [33, 2, 1.3, '#a84dff'], [36, 6, 0.8, '#ff4fb0'], [-26, 38, 1.4, '#2fa8ff'], [22, 41, 1.6, '#ff3f5f'], [26, 44, 0.9, '#ffb01f']]) { const g = new T3.Group(); g.position.set(x, 0, z); g.scale.setScalar(k); scene.add(g); mesh(new T3.CylinderGeometry(0.9, 1.3, 4, 18), '#fff3dc', 0, 2, 0, g); mesh(new T3.SphereGeometry(3.2, 28, 14, 0, 6.2832, 0, 1.65), spot(c), 0, 3.6, 0, g).scale.y = 0.85; mesh(new T3.CylinderGeometry(3.1, 0.9, 0.5, 24), '#ffe2bd', 0, 3.4, 0, g); outline(g); seat(x, z, 7 * k); TREES.push({ x, z, r: 1.5 * k }); }
}
const monument = new T3.Group(), monStars = new T3.Group(), monEgg = new T3.Group();
{
  monument.position.set(0, 0, -49); scene.add(monument);
  [[6.4, 1.4, '#6a3df0', 0.7], [5.2, 1.4, '#ff4fa8', 2.1], [4, 1.4, '#ffd21f', 3.5]].forEach(([r, h, c, y]) => mesh(new T3.CylinderGeometry(r, r + 0.4, h, 36), c, 0, y, 0, monument));
  const gold = paintMat(512, 512, (c) => { const g = c.createLinearGradient(0, 0, 0, 512); g.addColorStop(0, '#fff3a0'); g.addColorStop(0.5, '#ffc21a'); g.addColorStop(1, '#ff8a00'); c.fillStyle = g; c.fillRect(0, 0, 512, 512); for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) { const x = (i + (j % 2) / 2) * 85 + 40, y = 90 + j * 110; c.fillStyle = 'rgba(170,80,0,.35)'; starPath(c, x + 3, y + 5, 30); c.fill(); c.fillStyle = ['#ff4fa8', '#ffffff', '#35c8ff', '#8a4dff'][(i + j) % 4]; starPath(c, x, y, 28); c.fill(); } }, null, { metalness: 0.35, roughness: 0.18 });
  monEgg.position.y = 10; monument.add(monEgg); monument.userData.gold = gold;
  for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, m = mesh(STAR, mat(i % 2 ? '#ffe04a' : '#ff6fc8', { emissive: i % 2 ? '#a86a00' : '#8a1050' }), Math.cos(a) * 7.6, Math.sin(i * 2) * 1.3, Math.sin(a) * 7.6, monStars); m.rotation.y = -a; m.scale.setScalar(1.2); }
  monStars.position.y = 9.5; monument.add(monStars); outline(monument); seat(0, -49, 20); TREES.push({ x: 0, z: -49, r: 6.5 });
}
// Balls you can bump into
const BALLS = [[-8, 9, '#ff3f5f'], [26, 22, '#2fa8ff'], [-24, 16, '#ffb01f'], [23, -4, '#8a4dff'], [6, 30, '#ff7a1f']].map(([x, z, c], i) => {
  const m = mesh(new T3.SphereGeometry(1.5, 28, 20), paintMat(256, 128, (g) => { for (let k = 0; k < 6; k++) { g.fillStyle = k % 2 ? '#ffffff' : c; g.fillRect(k * 256 / 6, 0, 43, 128); } g.fillStyle = '#ffe04a'; g.fillRect(0, 0, 256, 14); g.fillRect(0, 114, 256, 14); }, null, { roughness: 0.2 }), x, 1.5, z, scene); outline(m); return { m, v: new T3.Vector3() };
});
function stepProps(dt) {
  monEgg.rotation.y += dt * 0.6; monEgg.position.y = 10 + Math.sin(time * 1.3) * 0.5; monStars.rotation.y -= dt * 0.7;
  for (const b of BALLS) {
    const P = b.m.position, v = b.v, dx = P.x - hero.position.x, dz = P.z - hero.position.z, d = Math.hypot(dx, dz);
    if (d < 2.6 && hero.position.y < 3 && d > 0.01) { const k = 15 / d; v.x = dx * k; v.z = dz * k; v.y = 11; P.x = hero.position.x + dx / d * 2.6; P.z = hero.position.z + dz / d * 2.6; boom(260, 0.18, 0.1); sparkBurst(P, 14, RAINBOW, 10, { up: true, size: 0.7, g: 18, sys: pops }); shock(tmpV.copy(P), '#ffffff', 3.5, 0.3, true); }
    if (P.y <= 1.5 && v.lengthSq() < 0.05) continue;
    v.y -= 34 * dt; P.addScaledVector(v, dt); if (P.y < 1.5) { P.y = 1.5; if (v.y < -3) { v.y *= -0.62; dustPuff(P, 5, 0.6); } else v.y = 0; } const f = Math.exp(-0.9 * dt); v.x *= f; v.z *= f;
    const L = Math.hypot(P.x, P.z); if (L > WORLD_R - 3) { const nx = P.x / L, nz = P.z / L, dot = v.x * nx + v.z * nz; if (dot > 0) { v.x -= 1.8 * dot * nx; v.z -= 1.8 * dot * nz; } P.x = nx * (WORLD_R - 3); P.z = nz * (WORLD_R - 3); }
    for (const t of TREES) { const ex = P.x - t.x, ez = P.z - t.z, e = Math.hypot(ex, ez), r = t.r + 1.5; if (e < r && e > 0) { P.x = t.x + ex / e * r; P.z = t.z + ez / e * r; const dot = (v.x * ex + v.z * ez) / e; if (dot < 0) { v.x -= 1.8 * dot * ex / e; v.z -= 1.8 * dot * ez / e; } } }
    if (inPen(P.x, P.z)) { P.z = PEN.z1 + 0.6; v.z = Math.abs(v.z); }
    b.m.rotation.x += v.z * dt / 1.5; b.m.rotation.z -= v.x * dt / 1.5;
  }
}
// Stepping stones between the places you visit.
for (const [ax, az, bx, bz] of [[0, 5, 0, -20], [-2.6, 0, -6, 0], [2.6, 0, 6, 0], [-2.4, -6, -10, -9.6], [2.4, -6, 10, -8.2]]) { const L = Math.hypot(bx - ax, bz - az), n = Math.round(L / 2.6); for (let i = 0; i <= n; i++) { const m = mesh(new T3.CylinderGeometry(0.72, 0.82, 0.16, 20), '#e6cf9c', ax + (bx - ax) * i / n, 0.05, az + (bz - az) * i / n, scene); m.castShadow = false; m.scale.z = 0.82; } }
seat(SHOP.x, SHOP.z, 12, 7); seat(TRAILSHOP.x, TRAILSHOP.z, 12); seat(LAUNCH.x, LAUNCH.z, 12); seat(-21, -3, 13);
TREES.push({ x: SHOP.x, z: SHOP.z, r: 3 }, { x: TRAILSHOP.x, z: TRAILSHOP.z, r: 3.4 }, { x: -21, z: -3, r: 3.6 });
const sunBlock = mesh(new T3.SphereGeometry(9, 32, 20), new T3.MeshBasicMaterial({ color: '#fff3a0', fog: false }), -120, 130, -260, scene); sunBlock.castShadow = false;

// ---------- Sky layers (placed on a log scale of height) ----------
const softTex = canvasTex(64, 64, (c) => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(0.35, 'rgba(255,255,255,.75)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); });
// Star sparkle: soft dot with a four-point flare.
const twinkleTex = canvasTex(64, 64, (c) => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 14); g.addColorStop(0, '#fff'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); c.fillStyle = 'rgba(255,255,255,.9)'; c.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? 3 : 31; c.lineTo(32 + Math.cos(a) * r, 32 + Math.sin(a) * r); } c.fill(); });
const softGlow = (col, size, op) => { const o = new T3.Sprite(new T3.SpriteMaterial({ map: softTex, color: col, transparent: true, opacity: op, depthWrite: false, blending: T3.AdditiveBlending, fog: false })); o.scale.setScalar(size); return o; };
const WY = L => 6 + 42 * L; // world height for log10(metres + 1)
const altAt = y => Math.max(0, 10 ** ((y - 6) / 42) - 1); // and back again
const cloudMat = new T3.MeshStandardMaterial({ color: '#ffffff', roughness: 1, emissive: '#c8dcf0', emissiveIntensity: 0.35 });
// The pivot turns the whole sky so its scenery is always in front of the camera for a launch.
const skyPivot = new T3.Group(); skyPivot.position.copy(LAUNCH); scene.add(skyPivot);
const sky = new T3.Group(); sky.position.copy(LAUNCH).multiplyScalar(-1); skyPivot.add(sky);
// Floating islands and balloons fill the lower sky. Angles keep clear of the camera side.
for (const [a, d, y, sc, col] of [[2.4, 26, 40, 1, '#7cd65c'], [3.7, 30, 52, 1.3, '#8fe06a'], [4.6, 24, 70, 0.9, '#7cd65c'], [1.7, 27, 82, 1.1, '#ffb0d8'], [3.1, 38, 96, 1.7, '#8fe06a'], [4.2, 25, 112, 1, '#ffb0d8'], [2.1, 30, 126, 1.2, '#c0a0ff'], [3.5, 34, 146, 1.4, '#c0a0ff'], [1.8, 22, 30, 0.7, '#ffd36a'], [4.7, 34, 58, 1.2, '#ffb0d8'], [2.6, 44, 74, 1.9, '#7cd65c'], [3.9, 48, 100, 2, '#ffd36a'], [1.6, 36, 118, 1.3, '#8fe06a'], [4.8, 32, 138, 1.1, '#7ad8e8'], [2.7, 28, 160, 1.2, '#ffb0d8'], [3.9, 40, 172, 1.8, '#7ad8e8']]) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + Math.sin(a) * d, y, Math.cos(a) * d); g.scale.setScalar(sc); sky.add(g);
  rblock(11, 1.8, 9, col, 0, 0, 0, g); mesh(new T3.ConeGeometry(5, 7, 7), mat('#a8623a', { flatShading: true }), 0, -4.2, 0, g).rotation.x = Math.PI; for (const [cx, cz, h, c] of [[-2, 1.5, 3.2, '#ff4fd0'], [1.6, -1, 4, '#35e0ff'], [0.2, 2, 2.4, '#ffe04a']]) { const k = mesh(new T3.ConeGeometry(0.7, h, 6), mat(c, { flatShading: true, roughness: 0.12, emissive: shade(c, -0.55) }), cx, -4.5 - h / 2, cz, g); k.rotation.x = Math.PI; }
  mesh(new T3.CylinderGeometry(0.4, 0.5, 3, 10), '#8a5a32', -2, 2.2, 0, g); mesh(new T3.IcosahedronGeometry(2, 1), shade(col, -0.18), -2, 4.7, 0, g);
  rblock(2.6, 2, 2.4, '#fff6e6', 2.4, 1.8, 0.4, g); mesh(new T3.ConeGeometry(2.1, 1.8, 4), '#ff7a6a', 2.4, 3.6, 0.4, g).rotation.y = Math.PI / 4;
  outline(g); g.traverse(o => { o.castShadow = false; });
}
for (const [a, d, y, c1] of [[2.8, 20, 60, '#ff7a6a'], [4.9, 26, 90, '#7ad8e8'], [2, 22, 104, '#ffd23a'], [3.9, 22, 132, '#c98bff']]) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + Math.sin(a) * d, y, Math.cos(a) * d); sky.add(g);
  mesh(new T3.SphereGeometry(3, 20, 14), c1, 0, 3, 0, g).scale.y = 1.15; mesh(new T3.TorusGeometry(2.95, 0.3, 8, 28), '#ffffff', 0, 3, 0, g).rotation.x = Math.PI / 2;
  mesh(new T3.CylinderGeometry(0.4, 1.3, 1, 14), '#ffffff', 0, -0.4, 0, g); rblock(1.5, 1.2, 1.5, '#a8703a', 0, -2.2, 0, g);
  outline(g); g.traverse(o => { o.castShadow = false; });
}
const PUFFS = [];
function cloud(x, L, z, sc, col = '#ffffff') { for (const [px, py, pz, r] of [[-4.2, 0, 0, 2.6], [-0.8, 1.2, -0.3, 3.7], [3.2, 0.5, 0.4, 3], [6, -0.4, 0, 1.9], [0.8, -0.5, 1.6, 2.7]]) PUFFS.push([LAUNCH.x + x + px * sc, WY(L) + py * sc, z + pz * sc, [r * sc, r * sc * 0.78, r * sc], col]); }
for (const [a, d, y, k] of [[2.5, 190, 62, 3.4], [3.3, 210, 74, 4], [4.1, 185, 58, 3], [1.6, 200, 66, 3.6], [5.2, 200, 70, 3.6], [0.5, 200, 64, 3.6]]) cloud(Math.sin(a) * d, (y - 6) / 42, Math.cos(a) * d, k);
[[-14, 1.95, -6, 1], [12, 2.15, -10, 1.3], [-8, 2.45, 8, 0.9], [16, 2.7, 4, 1.1], [-18, 2.85, -14, 1.2], [6, 2.3, 14, 0.8]].forEach(a => cloud(...a));
{ // layered cloud banks: near, middle and far, tinted pink and lilac higher up
  const rr = rngOf(17); for (let i = 0; i < 46; i++) { const a = 1.35 + rr() * 3.6, d = 17 + (i % 3) * 17 + rr() * 9, L = 0.75 + i / 46 * 3.3; cloud(Math.sin(a) * d, L, Math.cos(a) * d, 0.55 + (i % 3) * 0.45 + rr() * 0.3, ['#ffffff', '#ffe3f4', '#e3dcff', '#ffffff', '#ffeccf'][i % 5]); }
  const m = instanced(new T3.SphereGeometry(1, 12, 7), cloudMat, PUFFS, 0, sky); LAYERS.push([m, -1, 6]); m.castShadow = m.receiveShadow = false;
}
// Rainbows to fly through
for (const [L, yaw, r, x, z] of [[1.05, 0.3, 24, -6, -18], [1.9, -0.5, 30, 8, -26], [2.75, 0.4, 26, -10, -22], [3.5, -0.2, 34, 4, -30]]) { const g = new T3.Group(); g.position.set(LAUNCH.x + x, WY(L), z); g.rotation.y = yaw; sky.add(g); ['#ff3d5a', '#ff9a1f', '#ffe21f', '#3ddc4a', '#2fa8ff', '#9a4dff'].forEach((c, i) => g.add(new T3.Mesh(new T3.TorusGeometry(r - i * 1.05, 0.55, 8, 56, Math.PI), new T3.MeshBasicMaterial({ color: c, transparent: true, opacity: 0.82, fog: false })))); }
// Sky whales, just drifting along
const whales = [[1.45, 3.9, 25, '#4f9bff'], [2.35, 2.3, 27, '#ff7ac0'], [3.2, 3.5, 29, '#8a6cff']].map(([L, a, d, c]) => {
  const g = new T3.Group(); g.position.set(LAUNCH.x + Math.sin(a) * d, WY(L), Math.cos(a) * d); g.rotation.y = 1.2; sky.add(g);
  const b = mesh(new T3.SphereGeometry(4, 28, 20), c, 0, 0, 0, g); b.scale.set(0.95, 0.85, 1.45); const u = mesh(new T3.SphereGeometry(3.8, 28, 20), '#ffffff', 0, -0.75, 0.25, g); u.scale.set(0.93, 0.72, 1.38);
  const tail = new T3.Group(); tail.position.set(0, 0.6, -5.4); g.add(tail); rblock(1.4, 1.2, 3, c, 0, 0, 0, tail); for (const sx of [-1, 1]) { rblock(3.2, 0.5, 1.8, c, sx * 1.6, 0.3, -1.6, tail).rotation.y = sx * 0.4; const e = mesh(new T3.SphereGeometry(0.42, 14, 10), '#1a1030', sx * 3.1, 0.3, 3.2, g); mesh(new T3.SphereGeometry(0.15, 8, 6), new T3.MeshBasicMaterial({ color: '#fff' }), sx * 3.42, 0.5, 3.4, g); const f = rblock(3, 0.4, 1.7, c, sx * 4.2, -1, 0.5, g); f.rotation.z = sx * -0.4; }
  outline(g); g.traverse(o => { o.castShadow = false; }); return { g, tail, y: g.position.y };
});
// Asteroids with crystals, and comets
{ const rr = rngOf(44), a1 = [], a2 = []; for (let i = 0; i < 150; i++) { const a = 1.3 + rr() * 3.7, d = 12 + rr() * 42, L = 3.75 + i / 150 * 10, x = LAUNCH.x + Math.sin(a) * d, z = Math.cos(a) * d, y = WY(L), k = 0.6 + rr() * 1.9; if (i % 3) a1.push([x, y, z, [k, k * 0.8, k * 1.1], ['#8a6cc8', '#6a7ad8', '#b06ab8'][i % 3], rr() * 6, rr() * 6]); else a2.push([x, y, z, [k * 0.6, k * 1.5, k * 0.6], ['#ff4fd0', '#35e0ff', '#ffe04a', '#5affa0'][(i / 3) % 4], rr() * 6, rr() * 2]); }
  instanced(new T3.IcosahedronGeometry(1, 0), new T3.MeshStandardMaterial({ flatShading: true, roughness: 0.5, emissive: '#2a1060' }), a1, 0.8, sky, [2.2, 99]); instanced(new T3.OctahedronGeometry(1), new T3.MeshStandardMaterial({ flatShading: true, roughness: 0.1, emissive: '#6a2090', emissiveIntensity: 0.5 }), a2, 0.8, sky, [2.2, 99]); }
const comets = [[4.5, '#7af0ff'], [5.6, '#ff8ae0'], [6.5, '#ffe04a'], [7.9, '#7dffb0']].map(([L, c], i) => { const g = new T3.Group(); sky.add(g); g.add(new T3.Mesh(new T3.SphereGeometry(0.8, 14, 10), new T3.MeshBasicMaterial({ color: '#fff' })), softGlow(c, 7, 0.9)); const t = new T3.Mesh(new T3.ConeGeometry(0.75, 13, 14, 1, true).translate(0, 6.5, 0), new T3.MeshBasicMaterial({ color: c, transparent: true, opacity: 0.45, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide })); t.rotation.z = -1.05; g.add(t); return { g, L, i }; });
const plane = new T3.Group(); plane.position.set(LAUNCH.x, WY(2.95), -14); sky.add(plane);
rblock(10, 1.9, 1.9, '#f2f4f8', 0, 0, 0, plane); rblock(2.5, 0.3, 9, '#ff5d3a', 0.5, 0, 0, plane); block(1.4, 2.2, 0.3, '#ff5d3a', -4.4, 1.4, 0, plane);
const balloon = new T3.Group(); balloon.position.set(LAUNCH.x - 12, WY(3.65), 6); sky.add(balloon);
{ const b = new T3.Mesh(new T3.SphereGeometry(3, 28, 20), mat('#ff6fa8')); b.position.y = 3; balloon.add(b); block(1.2, 1, 1.2, '#ffc83d', 0, -1.2, 0, balloon); }
const sat = new T3.Group(); sat.position.set(LAUNCH.x + 12, WY(4.35), -6); sky.add(sat);
block(3, 3, 3, '#d0d6e0', 0, 0, 0, sat); block(5, 2, 0.2, '#2f86ff', -4.2, 0, 0, sat); block(5, 2, 0.2, '#2f86ff', 4.2, 0, 0, sat);
function planet(L, x, z, r, col, ring) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + x, WY(L), z); sky.add(g); LAYERS.push([g, L - 2.6, L + 2]);
  const rr = rngOf(Math.round(L * 100)), crater = L < 5.5; // painted surface: craters on the Moon, cloud bands elsewhere
  const tex = canvasTex(512, 256, (c) => {
    c.fillStyle = col; c.fillRect(0, 0, 512, 256);
    if (crater) for (let i = 0; i < 42; i++) { const X = rr() * 512, Y = 30 + rr() * 196, k = 6 + rr() * 20; c.fillStyle = shade(col, -0.2); c.beginPath(); c.arc(X, Y, k, 0, 7); c.fill(); c.fillStyle = shade(col, -0.08); c.beginPath(); c.arc(X + k * 0.15, Y + k * 0.18, k * 0.8, 0, 7); c.fill(); }
    else for (let i = 0; i < 13; i++) { c.strokeStyle = shade(col, [-0.22, 0.3, -0.1, 0.45][i % 4]); c.lineWidth = 5 + rr() * 16; c.beginPath(); const Y = i * 20 + rr() * 8, k = 1 + Math.floor(rr() * 3), A = 3 + rr() * 7; for (let X = 0; X <= 512; X += 8) c.lineTo(X, Y + Math.sin(X / 512 * Math.PI * 2 * k) * A); c.stroke(); }
  });
  const ball = new T3.Mesh(new T3.SphereGeometry(r, 40, 28), new T3.MeshStandardMaterial({ map: tex, roughness: 0.7, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.22 })); ball.rotation.z = 0.3; g.add(ball);
  const halo = softGlow(shade(col, 0.3), r * 3.6, 0.55); g.add(halo);
  if (ring) for (const [a, b, c2, o] of [[['#ffe3a8', '#ffc46b', '#ff9fc8'], ['#a8f6ff', '#4fc8ff', '#b48aff'], ['#ffc0ee', '#ff6fc0', '#ffd86a'], ['#c8ffb0', '#5ae0a0', '#6ad8ff']][Math.round(L * 10) % 4]].flatMap(q => [[1.35, 1.6, q[0], 0.95], [1.64, 1.95, q[1], 0.85], [2, 2.2, q[2], 0.7]])) { const rg = new T3.Mesh(new T3.RingGeometry(r * a, r * b, 72), new T3.MeshBasicMaterial({ color: c2, side: T3.DoubleSide, transparent: true, opacity: o })); rg.rotation.x = Math.PI / 2.4; g.add(rg); }
  return g;
}
planet(4.35, 26, -40, 9, '#4fb8ff'); planet(5.35, 34, -14, 7, '#7dd84a'); planet(6.05, -40, -20, 9, '#c85aff', true); planet(6.75, 30, -44, 13, '#ff5a8a', true); planet(7.4, -34, -30, 9, '#35d8c0'); planet(8.1, 34, -34, 11, '#ff9a2e', true); planet(8.9, -30, -36, 12, '#5a6cff', true); planet(9.7, 32, -40, 13, '#35d8c0', true); planet(10.4, -34, -32, 10, '#ff5a8a'); planet(11.1, 30, -36, 12, '#ffc02e', true); planet(11.9, -32, -40, 14, '#c85aff', true); planet(12.7, 32, -34, 11, '#4fb8ff', true); planet(13.5, -30, -36, 12, '#ff7a3a', true);
const moon = planet(5.0, -22, -26, 12, '#b9b8dc'); planet(5.7, 22, -30, 10, '#e0603a'); planet(6.4, -20, -34, 11, '#e8c27a', true);
// Nebula: overlapping soft clouds of light
{
  const rr = rngOf(21), cs = ['#ff4fc0', '#8a5cff', '#3fc8ff', '#ff7a5c', '#5affd0'];
  for (let i = 0; i < 46; i++) { const n = softGlow(cs[i % 5], 16 + rr() * 26, 0.13 + rr() * 0.1); n.position.set(LAUNCH.x + (rr() - 0.5) * 84, WY(6.85 + rr() * 0.75), -14 - rr() * 34); sky.add(n); }
}
// Star Nursery: a spiral of shiny gold and blue stars
const babyStars = [];
for (let i = 0; i < 26; i++) {
  const a = i * 0.7, d = 9 + (i % 13) * 2, L = 7.55 + i * 0.03, m = mesh(starGeo, mat(i % 3 ? '#ffe04a' : '#7af0ff', { emissive: i % 3 ? '#c87800' : '#0090c8', emissiveIntensity: 0.7 }), LAUNCH.x + Math.cos(a) * d, WY(L), -10 + Math.sin(a) * d, sky);
  m.scale.setScalar(0.9 + (i % 4) * 0.4); m.rotation.y = Math.PI / 2; m.castShadow = false; const h = softGlow(i % 3 ? '#ffb52e' : '#4fc8ff', 4.6, 0.5); m.add(h); babyStars.push(m);
}
const galaxy = (() => {
  const n = 2600, pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const arm = i % 2, t = Math.random() * 6, a = t * 1.2 + arm * Math.PI, r = t * 4 + (Math.random() + Math.random() - 1) * 4;
    pos.set([Math.cos(a) * r, (Math.random() - 0.5) * 1.5, Math.sin(a) * r], i * 3);
    const c = new T3.Color(r < 8 ? '#ffe2a0' : ['#c89bff', '#7ab8ff', '#ff9ad8'][i % 3]); col.set([c.r, c.g, c.b], i * 3);
  }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.BufferAttribute(pos, 3)); g.setAttribute('color', new T3.BufferAttribute(col, 3));
  const p = new T3.Points(g, new T3.PointsMaterial({ size: 1.1, vertexColors: true, map: softTex, transparent: true, opacity: 0.42, depthWrite: false, blending: T3.AdditiveBlending, fog: false })); p.position.set(LAUNCH.x, WY(8.5), -22); p.rotation.x = 0.5; sky.add(p); { const core = softGlow('#ffe9c0', 16, 0.9); core.position.copy(p.position); sky.add(core); }
  return p;
})();
const stars = (() => {
  const n = 700, pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const v = new T3.Vector3().randomDirection().multiplyScalar(180 + Math.random() * 60); pos.set([v.x, v.y, v.z], i * 3); }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.BufferAttribute(pos, 3));
  const p = new T3.Points(g, new T3.PointsMaterial({ size: 4.2, color: '#ffffff', map: twinkleTex, transparent: true, opacity: 0, fog: false, depthWrite: false }));
  scene.add(p); return p;
})();

// ---------- Avatar ----------
const SKIN = '#f5c28b', SHIRT = '#ff6a2b', PANTS = '#384057';
const hero = new T3.Group(); hero.position.set(0, 0, 8); scene.add(hero);
const body = new T3.Group(); hero.add(body);
const torso = rblock(2, 2, 1, SHIRT, 0, 3, 0, body);
const eggLogo = new T3.Mesh(new T3.SphereGeometry(0.32, 12, 8), mat('#fff6d6')); eggLogo.scale.set(0.8, 1, 0.3); eggLogo.position.set(0, 3.1, 0.52); body.add(eggLogo);
function limb(x, y, col, len = 2) { const p = new T3.Group(); p.position.set(x, y, 0); body.add(p); rblock(1, len, 1, col, 0, -len / 2, 0, p); return p; }
const legL = limb(-0.5, 2, PANTS), legR = limb(0.5, 2, PANTS);
const armL = limb(-1.5, 3.9, SKIN), armR = limb(1.5, 3.9, SKIN);
rblock(1.08, 0.9, 1.08, SHIRT, 0, -0.4, 0, armL); rblock(1.08, 0.9, 1.08, SHIRT, 0, -0.4, 0, armR);
const head = new T3.Group(); head.position.set(0, 4.65, 0); body.add(head);
const headMesh = new T3.Mesh(new T3.CylinderGeometry(0.62, 0.62, 1.2, 20), mat(SKIN)); headMesh.castShadow = true; head.add(headMesh);
rblock(1.4, 0.55, 1.4, '#5a3418', 0, 0.6, -0.04, head);
const band = new T3.Mesh(new T3.CylinderGeometry(0.66, 0.66, 0.2, 20), mat('#2f86ff')); band.position.y = 0.28; head.add(band);
const faceDraw = kind => canvasTex(256, 256, (c) => {
  c.scale(2, 2); c.lineCap = c.lineJoin = 'round'; c.strokeStyle = c.fillStyle = '#1a1020'; c.lineWidth = 7;
  const eye = (x, y) => { c.fillStyle = '#1a1020'; c.beginPath(); c.ellipse(x, y, 10, 15, 0, 0, 7); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.arc(x + 3, y - 6, 4, 0, 7); c.fill(); };
  if (kind === 'push') { // straining: > < eyes, gritted teeth
    for (const [x, d] of [[42, 1], [86, -1]]) { c.beginPath(); c.moveTo(x - 9 * d, 40); c.lineTo(x + 8 * d, 50); c.lineTo(x - 9 * d, 60); c.stroke(); }
    c.fillStyle = '#fff'; c.beginPath(); c.roundRect(42, 76, 44, 18, 7); c.fill(); c.lineWidth = 5; c.stroke(); c.lineWidth = 3; for (const x of [53, 64, 75]) { c.beginPath(); c.moveTo(x, 77); c.lineTo(x, 93); c.stroke(); }
  } else {
    eye(42, 50); eye(86, 50); c.fillStyle = 'rgba(255,110,120,.55)'; for (const x of [24, 104]) { c.beginPath(); c.ellipse(x, 72, 9, 6, 0, 0, 7); c.fill(); }
    if (kind === 'wow') { c.fillStyle = '#7a1424'; c.beginPath(); c.moveTo(42, 74); c.quadraticCurveTo(64, 78, 86, 74); c.quadraticCurveTo(84, 104, 64, 104); c.quadraticCurveTo(44, 104, 42, 74); c.fill(); c.strokeStyle = '#1a1020'; c.lineWidth = 5; c.stroke(); c.fillStyle = '#ff7a8a'; c.beginPath(); c.ellipse(64, 97, 11, 6, 0, 0, 7); c.fill(); }
    else { c.strokeStyle = '#1a1020'; c.lineWidth = 7; c.beginPath(); c.arc(64, 68, 22, 0.15 * Math.PI, 0.85 * Math.PI); c.stroke(); }
  }
});
const FACES = { smile: faceDraw('smile'), push: faceDraw('push'), wow: faceDraw('wow') };
const face = new T3.Mesh(new T3.PlaneGeometry(1.12, 1.12), new T3.MeshBasicMaterial({ map: FACES.smile, transparent: true }));
face.position.set(0, -0.08, 0.63); head.add(face);
// Rebirth halo and aura: colour changes with the rebirth count.
const RB_COLS = ['#ffd23a', '#7af0ff', '#ff7ae0', '#7cea5c', '#ff5d3a', '#b04aff', '#ffffff'];
const rbColor = () => RB_COLS[Math.max(0, S.rebirths - 1) % RB_COLS.length];
const halo = new T3.Mesh(new T3.TorusGeometry(0.6, 0.09, 8, 28), new T3.MeshBasicMaterial({ color: '#ffd23a' }));
halo.rotation.x = Math.PI / 2; halo.position.y = 1.25; halo.visible = false; head.add(halo);
const auraRing = new T3.Mesh(new T3.RingGeometry(1.6, 2.1, 40), new T3.MeshBasicMaterial({ color: '#ffd23a', transparent: true, opacity: 0.5, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide }));
auraRing.rotation.x = -Math.PI / 2; auraRing.position.y = 0.06; auraRing.visible = false; hero.add(auraRing);
let rbPillar = 0;
function updateHalo() { const on = S.rebirths > 0; halo.visible = auraRing.visible = on; halo.material.color.set(rbColor()); auraRing.material.color.set(rbColor()); }
// Barbell
const barbell = new T3.Group(); hero.add(barbell);
// One 3D model per bar. add(sx) builds the weight on one end; every bar shares the same grip size.
const cylX = (r, len, seg = 28, r2 = r) => { const g = new T3.CylinderGeometry(r, r2, len, seg); g.rotateZ(Math.PI / 2); return g; };
const ringX = (r, t) => { const g = new T3.TorusGeometry(r, t, 10, 32); g.rotateY(Math.PI / 2); return g; };
const metal = (c, r = 0.3) => mat(c, { metalness: 0.45, roughness: r });
// Painted skins for the weights.
const WS = {};
const wskin = (k, f) => WS[k] || (WS[k] = f());
const rivets = (c, w, h, n, col = '#fff') => { for (let i = 0; i < n; i++) for (const y of [18, h - 18]) { const x = (i + 0.5) * w / n; c.fillStyle = 'rgba(0,0,0,.45)'; c.beginPath(); c.arc(x + 2, y + 3, 8, 0, 7); c.fill(); c.fillStyle = col; c.beginPath(); c.arc(x, y, 7, 0, 7); c.fill(); } };
const hotLines = (c, col, w, n, seed) => { const r = rngOf(seed); c.strokeStyle = col; c.lineCap = 'round'; for (let i = 0; i < n; i++) { let x = r() * 512, y = r() * 256, a = r() * 6.3; for (let k = 0; k < 7; k++) { const nx = x + Math.cos(a) * 26, ny = y + Math.sin(a) * 20; c.lineWidth = w * (0.4 + r()); for (const o of [-512, 0, 512]) { c.beginPath(); c.moveTo(x + o, y); c.lineTo(nx + o, ny); c.stroke(); } x = nx; y = ny; a += (r() - 0.5) * 1.8; } } };
const SK = {
  foam: () => wskin('foam', () => paintMat(512, 256, (c) => { c.fillStyle = '#ff6fb8'; c.fillRect(0, 0, 512, 256); for (let i = 0; i < 40; i++) { c.fillStyle = i % 3 ? '#ffc2e2' : '#ffffff'; c.beginPath(); c.arc((i * 73) % 512, (i * 47) % 256, 10 + (i % 4) * 5, 0, 7); c.fill(); } }, null, { roughness: 0.7 })),
  plastic: () => wskin('plastic', () => paintMat(512, 256, (c) => { for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? '#ffd21f' : '#1f8cff'; c.fillRect(i * 64, 0, 64, 256); } c.fillStyle = '#fff'; c.fillRect(0, 104, 512, 48); for (let i = 0; i < 8; i++) { c.fillStyle = '#ff3f5f'; starPath(c, i * 64 + 32, 128, 21); c.fill(); } }, null, { roughness: 0.12 })),
  iron: () => wskin('iron', () => paintMat(512, 128, (c) => { c.fillStyle = '#3b3f58'; c.fillRect(0, 0, 512, 128); c.fillStyle = '#ff8a1f'; for (let i = 0; i < 16; i++) { c.beginPath(); c.moveTo(i * 32, 100); c.lineTo(i * 32 + 16, 100); c.lineTo(i * 32 + 32, 28); c.lineTo(i * 32 + 16, 28); c.fill(); } rivets(c, 512, 128, 16, '#c8cde0'); }, null, { metalness: 0.3 })),
  steel: () => wskin('steel', () => paintMat(512, 128, (c) => { c.fillStyle = '#cfd9ea'; c.fillRect(0, 0, 512, 128); c.fillStyle = '#8c9ab8'; for (let i = 0; i < 6; i++) c.fillRect(i * 85.3 - 3, 0, 7, 128); rivets(c, 512, 128, 12, '#fff'); c.fillStyle = '#12e6ff'; c.fillRect(0, 54, 512, 20); }, (c) => { c.fillStyle = '#12c8ff'; c.fillRect(0, 54, 512, 20); }, { metalness: 0.4, roughness: 0.22 })),
  gold: () => wskin('gold', () => paintMat(256, 256, (c) => { const g = c.createLinearGradient(0, 0, 0, 256); g.addColorStop(0, '#fff1a0'); g.addColorStop(0.5, '#ffc21a'); g.addColorStop(1, '#ff9500'); c.fillStyle = g; c.fillRect(0, 0, 256, 256); c.strokeStyle = 'rgba(160,80,0,.55)'; c.lineWidth = 12; c.strokeRect(22, 22, 212, 212); c.fillStyle = 'rgba(160,80,0,.5)'; starPath(c, 132, 136, 74); c.fill(); c.fillStyle = '#fff6c0'; starPath(c, 128, 128, 70); c.fill(); }, null, { metalness: 0.35, roughness: 0.15 })),
  moon: () => wskin('moon', () => paintMat(512, 256, (c) => { c.fillStyle = '#dcd6f5'; c.fillRect(0, 0, 512, 256); const r = rngOf(4); for (let i = 0; i < 46; i++) { const x = r() * 512, y = 20 + r() * 216, k = 7 + r() * 20; c.fillStyle = '#9a90c8'; c.beginPath(); c.arc(x, y, k, 0, 7); c.fill(); c.fillStyle = '#c0b8e6'; c.beginPath(); c.arc(x + k * 0.18, y + k * 0.2, k * 0.78, 0, 7); c.fill(); } }, null, { roughness: 0.6 })),
  meteor: () => wskin('meteor', () => paintMat(512, 256, (c) => { c.fillStyle = '#4a221c'; c.fillRect(0, 0, 512, 256); hotLines(c, '#ff7a1f', 15, 16, 8); hotLines(c, '#ffe04a', 6, 16, 8); }, (c) => { hotLines(c, '#ff5a10', 13, 16, 8); hotLines(c, '#ffc02a', 5, 16, 8); }, { roughness: 0.6 })),
  plasma: () => wskin('plasma', () => paintMat(512, 256, (c) => { c.fillStyle = '#0a5cff'; c.fillRect(0, 0, 512, 256); hotLines(c, '#3df0ff', 13, 18, 5); hotLines(c, '#ffffff', 5, 18, 5); }, (c) => { c.fillStyle = '#0a40c0'; c.fillRect(0, 0, 512, 256); hotLines(c, '#3df0ff', 13, 18, 5); hotLines(c, '#ffffff', 5, 18, 5); }, { roughness: 0.1 })),
  nebula: () => wskin('nebula', () => { const d = (c) => { c.fillStyle = '#4a12a8'; c.fillRect(0, 0, 512, 256); const r = rngOf(6); for (let i = 0; i < 40; i++) { const x = r() * 512, y = r() * 256, k = 30 + r() * 50, g = c.createRadialGradient(x, y, 0, x, y, k); const q = ['255,79,200', '60,200,255', '255,140,90'][i % 3]; g.addColorStop(0, `rgba(${q},.75)`); g.addColorStop(1, `rgba(${q},0)`); c.fillStyle = g; c.fillRect(0, 0, 512, 256); } c.fillStyle = '#fff'; for (let i = 0; i < 70; i++) { c.beginPath(); c.arc(r() * 512, r() * 256, 1 + r() * 3, 0, 7); c.fill(); } }; return paintMat(512, 256, d, d, { roughness: 0.15, emissiveIntensity: 0.45 }); }),
};
// spin(object, axis, speed) keeps parts moving. Every head is original, chunky and about as wide as your body.
const spin = (g, o, ax = 'x', sp = 2) => { o.userData.ax = ax; o.userData.sp = sp; g.userData.spin.push(o); return o; };
const cap = (g, col, r = 0.5, x = 0.55) => { const m = mesh(starGeo, mat(col, { emissive: shade(col, -0.6) }), x, 0, 0, g); m.scale.setScalar(r); return m; };
const BAR_ENDS = [
  g => { const m = SK.foam(); mesh(ringX(0.62, 0.36), m, 0.3, 0, 0, g); mesh(ringX(0.62, 0.36), '#ffffff', -0.1, 0, 0, g); mesh(ringX(0.62, 0.36), m, -0.5, 0, 0, g); cap(g, '#ffd21f', 0.45, 0.62); },
  g => { mesh(new T3.SphereGeometry(0.98, 32, 22), SK.plastic(), 0, 0, 0, g); mesh(ringX(0.98, 0.1), '#ffffff', 0.05, 0, 0, g); },
  g => { [[1.05, -0.35], [0.98, 0], [0.8, 0.33]].forEach(([r, x]) => mesh(cylX(r, 0.32), SK.iron(), x, 0, 0, g)); mesh(ringX(1.02, 0.09), '#ff8a1f', -0.35, 0, 0, g); cap(g, '#ff8a1f', 0.6, 0.56); },
  g => { for (const [x, r] of [[-0.35, 1.08], [0.12, 1], [0.56, 0.8]]) mesh(cylX(r, 0.42, 6), SK.steel(), x, 0, 0, g); spin(g, mesh(ringX(1.12, 0.08), mat('#12e6ff', { emissive: '#0aa0ff' }), -0.12, 0, 0, g)); cap(g, '#ff3f5f', 0.5, 0.82); },
  g => { const m = SK.gold(); rblock(1, 0.72, 1.95, m, 0, -0.68, 0, g); rblock(1, 0.72, 1.55, m, 0, 0.02, 0, g); rblock(1, 0.72, 1.1, m, 0, 0.72, 0, g); const k = new T3.Group(); g.add(k); spin(g, k, 'y', 1.6); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2, d = mesh(new T3.OctahedronGeometry(0.2), mat(['#ff3f8a', '#35d6ff', '#7dff3a', '#c04dff'][i], { emissive: '#301040', flatShading: true, roughness: 0.1 }), Math.cos(a) * 0.95, 1.3, Math.sin(a) * 0.95, k); d.scale.y = 1.4; } },
  g => { mesh(new T3.OctahedronGeometry(1.2), mat('#a8c4f5', { flatShading: true, metalness: 0.45, roughness: 0.12 }), 0, 0, 0, g); const k = new T3.Group(); g.add(k); spin(g, k, 'x', 2.2); for (let i = 0; i < 5; i++) { const a = i * 1.2566; mesh(new T3.OctahedronGeometry(0.3), mat(i % 2 ? '#35e0ff' : '#5a7cff', { flatShading: true, roughness: 0.1, emissive: '#0a3090' }), 0, Math.cos(a) * 1.15, Math.sin(a) * 1.15, k); } },
  g => { mesh(new T3.SphereGeometry(1.05, 32, 22), SK.moon(), 0, 0, 0, g); const k = new T3.Group(); g.add(k); spin(g, k, 'x', 1.4); mesh(new T3.SphereGeometry(0.22, 14, 10), '#ffe04a', 0, 1.35, 0, k); mesh(new T3.SphereGeometry(0.16, 14, 10), '#7af0ff', 0, -1.3, 0, k); g.add(glow('#c8b8ff', 3.4, 0.35)); },
  g => { mesh(new T3.IcosahedronGeometry(1.08, 1), SK.meteor(), 0, 0, 0, g); const hot = mat('#ff9a2a', { emissive: '#ff5a10', emissiveIntensity: 0.9, flatShading: true }); for (const [x, y, z] of [[0.7, 0.6, 0.45], [-0.45, 0.75, 0.55], [0.2, -0.8, 0.65], [0.6, 0, -0.9], [-0.4, -0.4, -0.9], [0.1, 1, -0.4]]) { const c = mesh(new T3.ConeGeometry(0.24, 0.75, 5), hot, x, y, z, g); c.quaternion.setFromUnitVectors(new T3.Vector3(0, 1, 0), new T3.Vector3(x, y, z).normalize()); } g.add(glow('#ff6a1f', 4, 0.5)); },
  g => { spin(g, mesh(new T3.SphereGeometry(0.86, 28, 20), SK.plasma(), 0, 0, 0, g), 'x', 3); for (const [ax, sp] of [['y', 3], ['z', 2.4]]) spin(g, mesh(ringX(1.18, 0.1), '#3a2f7a', 0, 0, 0, g), ax, sp); g.add(glow('#4fe8ff', 4.6, 0.6)); },
  g => { for (const [x, k, c, e] of [[-0.3, 1.25, '#ffb01f', '#8a4a00'], [0.12, 1.05, '#fff07a', '#a88a00'], [0.5, 0.65, '#ffffff', '#8a8a40']]) spin(g, mesh(starGeo, mat(c, { emissive: e }), x, 0, 0, g), 'x', x < 0 ? 1.6 : -1.6).scale.setScalar(k); g.add(glow('#fff07a', 4.4, 0.55)); },
  g => { spin(g, mesh(new T3.SphereGeometry(0.92, 30, 22), SK.nebula(), 0, 0, 0, g), 'y', 1.2); const k = new T3.Group(); k.rotation.z = 0.5; g.add(k); const r = mesh(new T3.TorusGeometry(1.35, 0.14, 10, 44), mat('#ffd21f', { emissive: '#8a4a00' }), 0, 0, 0, k); r.rotation.x = 1.35; const o = new T3.Group(); g.add(o); spin(g, o, 'x', 1.8); mesh(new T3.SphereGeometry(0.25, 14, 10), mat('#35e0ff', { emissive: '#0a5a90' }), 0.2, 1.3, 0, o); mesh(new T3.SphereGeometry(0.18, 14, 10), mat('#7dff3a', { emissive: '#2a7a00' }), -0.2, -1.3, 0, o); g.add(glow('#ff6ae0', 4.6, 0.5)); },
  g => { mesh(new T3.SphereGeometry(0.88, 28, 20), new T3.MeshBasicMaterial({ color: '#05020c' }), 0, 0, 0, g); const k = new T3.Group(); k.rotation.set(1.25, 0, 0.25); g.add(k); for (const [a, b, c] of [[0.98, 1.16, '#ffffff'], [1.16, 1.4, '#ffb02e'], [1.4, 1.62, '#ff3f8a'], [1.62, 1.75, '#8a3dff']]) mesh(new T3.RingGeometry(a, b, 44), new T3.MeshBasicMaterial({ color: c, side: T3.DoubleSide }), 0, 0, 0, k); spin(g, mesh(ringX(1, 0.07), new T3.MeshBasicMaterial({ color: '#c86aff' }), 0, 0, 0, g), 'y', 2.5); g.add(glow('#b04aff', 5, 0.65)); },
];
const GRIPS = ['#ffffff', '#ff3f5f', '#7a4a2a', '#2a2f5a', '#7a2a2a', '#2a2f5a', '#6a4fc8', '#2a1a1a', '#e9eef6', '#8a5cff', '#2a1a6a', '#ffb35c'];
function makeBar(i) {
  const g = new T3.Group(), t = DB[i]; g.userData.spin = [];
  mesh(cylX(0.17, 6.2, 16), metal('#c3cbe0', 0.18), 0, 0, 0, g); mesh(cylX(0.24, 1.7, 16), GRIPS[i], 0, 0, 0, g); for (const x of [-0.5, 0, 0.5]) mesh(cylX(0.27, 0.12, 16), shade(GRIPS[i], GRIPS[i] === '#ffffff' ? -0.25 : 0.3), x, 0, 0, g);
  for (const s of [-1, 1]) { const e = new T3.Group(); e.userData.spin = []; e.position.x = s * 3.75; e.scale.set(s * 1.5, 1.5, 1.5); g.add(e); BAR_ENDS[i](e); g.userData.spin.push(...e.userData.spin); mesh(cylX(0.42, 0.26, 18), t[2], s * 2.3, 0, 0, g); }
  return outline(g, 1.1);
}
for (const o of [hero, shop, trailShop]) outline(o);
const barCache = {};
const barOf = (i, where) => barCache[where + i] || (barCache[where + i] = makeBar(i));
function applyBar() { // bar in your hands, and the next one on the stand
  const l = S.up.db, n = Math.min(l + 1, DB.length - 1);
  barbell.clear(); barbell.add(barOf(l, 'hand'));
  showBar.clear(); showBar.add(barOf(n, 'show'));
}
// ---------- Egg and trail skins ----------
function rngOf(seed) { return () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }; }
// Paints a wrap-around egg skin; also used for the shop pictures.
function paintSkin(c, w, h, tr) {
  const [a, b, d] = tr.c, R = rngOf(77), g = c.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, a); g.addColorStop(1, mix(a, b, 0.45)); c.fillStyle = g; c.fillRect(0, 0, w, h);
  c.lineCap = c.lineJoin = 'round';
  const each = (n, fn) => { for (let i = 0; i < n; i++) { const x = R() * w, y = h * (0.12 + R() * 0.76), k = R(); for (const o of [-w, 0, w]) { c.save(); c.translate(x + o, y); fn(k, i); c.restore(); } } };
  const lines = (n, fn, lw) => { for (let i = 0; i < n; i++) { c.beginPath(); for (let x = 0; x <= w; x += 4) { const y = fn(x / w, i); if (x) c.lineTo(x, y); else c.moveTo(x, y); } c.lineWidth = lw; c.strokeStyle = i % 2 ? d : b; c.stroke(); } };
  const tau = Math.PI * 2;
  switch (tr.p) {
    case 'speck': each(26, (k, i) => { c.fillStyle = i % 2 ? b : d; c.beginPath(); c.ellipse(0, 0, 4 + k * 8, 3 + k * 6, k * 3, 0, tau); c.fill(); }); break;
    case 'leaf': each(22, (k, i) => { c.rotate(k * 6); c.fillStyle = i % 2 ? b : d; c.beginPath(); c.moveTo(-17, 0); c.quadraticCurveTo(0, -15, 17, 0); c.quadraticCurveTo(0, 15, -17, 0); c.fill(); c.strokeStyle = a; c.lineWidth = 2; c.beginPath(); c.moveTo(-14, 0); c.lineTo(14, 0); c.stroke(); }); break;
    case 'bubble': each(24, k => { const r = 6 + k * 15; c.fillStyle = 'rgba(63,184,240,.4)'; c.beginPath(); c.arc(0, 0, r, 0, tau); c.fill(); c.strokeStyle = d; c.lineWidth = 3; c.stroke(); c.fillStyle = d; c.beginPath(); c.arc(-r * 0.35, -r * 0.35, r * 0.22, 0, tau); c.fill(); }); break;
    case 'honey': for (let row = 0; row < 10; row++) for (let q = 0; q <= 8; q++) { const x = (q + (row % 2) / 2) * w / 8, y = row * h / 9; c.beginPath(); for (let i = 0; i < 6; i++) { const t = i * Math.PI / 3 + Math.PI / 6; c.lineTo(x + Math.cos(t) * w / 14.5, y + Math.sin(t) * w / 14.5); } c.closePath(); c.fillStyle = (row * 3 + q % 8) % 4 ? 'rgba(240,154,26,.55)' : b; c.fill(); c.strokeStyle = d; c.lineWidth = 3; c.stroke(); } break;
    case 'blob': each(18, (k, i) => { c.fillStyle = i % 2 ? b : d; c.beginPath(); c.ellipse(0, 0, 9 + k * 14, 14 + k * 24, 0, 0, tau); c.fill(); }); break;
    case 'stripe': for (let i = -4; i < 12; i++) { c.fillStyle = [a, b, a, d][(i + 4) % 4]; c.beginPath(); const x = i * w / 8; c.moveTo(x, 0); c.lineTo(x + w / 8, 0); c.lineTo(x + w / 8 + w / 2, h); c.lineTo(x + w / 2, h); c.fill(); } break;
    case 'zig': lines(7, (x, i) => h * (i + 0.6) / 7 + (Math.abs((x * 6 + i * 0.5) % 1 - 0.5) * 4 - 1) * 13, 6); break;
    case 'swirl': each(11, (k, i) => { c.strokeStyle = i % 2 ? b : d; c.lineWidth = 6; c.beginPath(); for (let t = 0; t < 13; t += 0.3) { const r = t * 1.9; c.lineTo(Math.cos(t + k * 6) * r, Math.sin(t + k * 6) * r); } c.stroke(); }); break;
    case 'streak': each(24, (k, i) => { c.strokeStyle = i % 3 ? b : d; c.lineWidth = 2 + k * 3; c.beginPath(); c.moveTo(0, 0); c.lineTo(14, 26 + k * 34); c.stroke(); c.fillStyle = d; c.beginPath(); c.arc(0, 0, 4 + k * 3, 0, tau); c.fill(); }); break;
    case 'wave': c.globalAlpha = 0.75; lines(8, (x, i) => h * (i + 0.7) / 8 + Math.sin(x * tau * 2 + i) * 13, 13); c.globalAlpha = 1; break;
    case 'burst': each(12, (k, i) => { c.fillStyle = i % 2 ? b : d; c.beginPath(); for (let j = 0; j < 16; j++) { const r = j % 2 ? 7 : 20 + k * 10, t = j * Math.PI / 8; c.lineTo(Math.cos(t) * r, Math.sin(t) * r); } c.fill(); }); break;
    case 'ring': each(9, (k, i) => { for (let r = 30; r > 3; r -= 8) { c.strokeStyle = (r / 8 | 0) % 2 ? b : d; c.lineWidth = 3.5; c.beginPath(); c.ellipse(0, 0, r, r * 0.7, k * 3, 0, tau); c.stroke(); } }); break;
  }
}
const skinCanvas = {}, skinMats = {};
function skinOf(i) { if (!skinCanvas[i]) { const c = document.createElement('canvas'); c.width = c.height = 256; paintSkin(c.getContext('2d'), 256, 256, TRAILS[i]); skinCanvas[i] = c; } return skinCanvas[i]; }
function skinMat(i) {
  if (!skinMats[i]) { const t = new T3.CanvasTexture(skinOf(i)); t.colorSpace = T3.SRGBColorSpace; t.wrapS = T3.RepeatWrapping; t.anisotropy = 4; skinMats[i] = new T3.MeshStandardMaterial({ map: t, roughness: 0.22, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: 0.18 }); }
  return skinMats[i];
}
// Smooth egg: fatter at the bottom.
const eggGeo = (() => { const pts = []; for (let i = 0; i <= 22; i++) { const a = Math.PI * i / 22, y = -Math.cos(a); pts.push(new T3.Vector2(Math.max(0.0001, Math.sin(a) * (0.78 - 0.13 * y)), y)); } return new T3.LatheGeometry(pts, 30); })();
const egg = new T3.Mesh(eggGeo, skinMat(0));
egg.castShadow = true; scene.add(egg); outline(egg, 1.3); { const e = mesh(eggGeo, monument.userData.gold, 0, 0, 0, monEgg); e.scale.setScalar(5); outline(monEgg, 1.2); }
[2, 7, 9].forEach((i, k) => { const e = mesh(eggGeo, skinMat(i), (k - 1) * 1.9, 3.75, k === 1 ? 2.9 : 2.3, trailShop); e.scale.setScalar(0.72); outline(e); });
// Ribbon streaming behind the egg in the trail's colours.
const ribbon = new T3.Mesh(new T3.CylinderGeometry(1, 0.35, 1, 18, 24, true).translate(0, -0.5, 0), new T3.ShaderMaterial({
  uniforms: { time: { value: 0 }, c1: { value: new T3.Color() }, c2: { value: new T3.Color() }, c3: { value: new T3.Color() }, op: { value: 1 } },
  vertexShader: 'uniform float time; varying float vT; varying float vU; void main(){ vT = -position.y; vU = uv.x; vec3 p = position; p.x += sin(vT * 7.0 - time * 11.0) * 0.55 * vT; p.z += cos(vT * 6.0 - time * 9.0) * 0.55 * vT; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }',
  fragmentShader: 'uniform float time; uniform vec3 c1; uniform vec3 c2; uniform vec3 c3; uniform float op; varying float vT; varying float vU; void main(){ float b = fract(vU * 3.0 + vT * 1.6 - time * 1.4) * 3.0; vec3 c = mix(c1, c2, smoothstep(0.8, 1.0, b)); c = mix(c, c3, smoothstep(1.8, 2.0, b)); c = mix(c, c1, smoothstep(2.8, 3.0, b)); gl_FragColor = vec4(c, op * pow(1.0 - vT, 1.3) * 0.9);\n#include <colorspace_fragment>\n}',
  transparent: true, depthWrite: false, side: T3.DoubleSide }));
ribbon.visible = false; ribbon.frustumCulled = false; scene.add(ribbon);
function applyTrail() { const t = TRAILS[S.trail], u = ribbon.material.uniforms; egg.material = skinMat(S.trail); u.c1.value.set(t.c[1]); u.c2.value.set(t.c[2]); u.c3.value.set(t.c[0]); }
// Your best height, shown as a ring in the sky.
const bestRing = new T3.Group(); scene.add(bestRing); bestRing.visible = false;
mesh(new T3.TorusGeometry(7, 0.22, 10, 64), new T3.MeshBasicMaterial({ color: '#ffe04a' }), 0, 0, 0, bestRing).rotation.x = Math.PI / 2;
const bestSign = makeSign(9); bestSign.obj.position.set(0, 2.2, 0); bestRing.add(bestSign.obj);

// ---------- Pets in 3D ----------
const petFaceCache = {};
function petFaceMat(p) {
  if (!petFaceCache[p.id]) {
    const tex = canvasTex(256, 256, (c) => { c.fillStyle = p.c; c.fillRect(0, 0, 256, 256); drawFace(c, p, 0, 0, 256, 256, 150); });
    petFaceCache[p.id] = new T3.MeshStandardMaterial({ map: tex, roughness: 0.6 });
  }
  return petFaceCache[p.id];
}
function makePet3D(p) {
  const g = new T3.Group(), inner = new T3.Group(); g.add(inner);
  const c = p.c, side = shade(c, -0.12), m = mat(c), wings = [];
  if (p.s === 'star') {
    const sh = new T3.Shape();
    for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 0.42 : 0.9; if (i) sh.lineTo(Math.cos(a) * r, Math.sin(a) * r); else sh.moveTo(Math.cos(a) * r, Math.sin(a) * r); }
    const st = new T3.Mesh(new T3.ExtrudeGeometry(sh, { depth: 0.45, bevelEnabled: false }), mat(c, { emissive: shade(c, -0.6) }));
    st.position.set(0, 0.85, -0.22); st.castShadow = true; inner.add(st);
    const fp = new T3.Mesh(new T3.PlaneGeometry(0.7, 0.7), petFaceMat(p)); fp.position.set(0, 0.8, 0.24); inner.add(fp);
  } else {
    const bodyM = new T3.Mesh(RBOX, [m, m, m, m, petFaceMat(p), m]);
    const bs = p.s === 'blob' ? [1.3, 0.95, 1.15] : p.s === 'bot' ? [1.15, 1.1, 1] : [1.2, 1, 1];
    bodyM.scale.set(bs[0], bs[1], bs[2]); bodyM.position.y = bs[1] / 2 + 0.05; bodyM.castShadow = true; inner.add(bodyM);
  }
  if (['cat', 'bunny', 'blob', 'bot', 'alien'].includes(p.s)) for (const sx of [-0.34, 0.34]) for (const sz of [-0.28, 0.3]) rblock(0.32, 0.3, 0.36, side, sx, 0.05, sz, inner);
  if (p.s === 'cat') { const t = rblock(0.2, 0.75, 0.2, side, 0, 0.75, -0.62, inner); t.rotation.x = -0.5; }
  if (p.s === 'bunny') mesh(new T3.SphereGeometry(0.22, 12, 8), '#ffffff', 0, 0.4, -0.58, inner);
  if (p.s === 'dragon') { const t = mesh(new T3.ConeGeometry(0.26, 0.9, 8), side, 0, 0.4, -0.85, inner); t.rotation.x = -Math.PI / 2; }
  if (p.s === 'bunny') { rblock(0.27, 0.85, 0.22, c, -0.3, 1.42, 0, inner); rblock(0.27, 0.85, 0.22, c, 0.3, 1.42, 0, inner); }
  if (p.s === 'cat') for (const sx of [-0.38, 0.38]) { const e = new T3.Mesh(new T3.ConeGeometry(0.24, 0.45, 4), m); e.position.set(sx, 1.25, 0); e.rotation.y = Math.PI / 4; e.castShadow = true; inner.add(e); }
  if (p.s === 'bird' || p.s === 'dragon') for (const sx of [-1, 1]) { const w = new T3.Group(); w.position.set(sx * 0.6, 0.75, 0); inner.add(w); rblock(0.8, 0.2, 0.65, side, sx * 0.35, 0, 0, w); wings.push(w); }
  if (p.s === 'bird') rblock(0.32, 0.2, 0.3, '#ff9a1f', 0, 0.45, 0.6, inner);
  if (p.s === 'fish') { block(0.15, 0.7, 0.5, side, 0, 0.55, -0.7, inner); block(0.12, 0.35, 0.45, side, 0, 1.15, 0, inner); }
  if (p.s === 'alien') for (const sx of [-0.3, 0.3]) { block(0.07, 0.5, 0.07, '#222222', sx, 1.25, 0, inner); block(0.24, 0.24, 0.24, mat('#fff07a', { emissive: '#887700' }), sx, 1.55, 0, inner); }
  if (p.s === 'bot') { block(0.08, 0.45, 0.08, '#222222', 0, 1.35, 0, inner); block(0.26, 0.26, 0.26, mat('#ff5d3a', { emissive: '#661100' }), 0, 1.62, 0, inner); }
  if (p.s === 'dragon') for (const sx of [-0.32, 0.32]) { const h = new T3.Mesh(new T3.ConeGeometry(0.12, 0.4, 4), mat('#fff4d6')); h.position.set(sx, 1.25, 0.1); inner.add(h); }
  if (p.r >= 4) {
    const halo = new T3.Mesh(new T3.TorusGeometry(0.42, 0.07, 6, 20), new T3.MeshBasicMaterial({ color: p.r === 5 ? '#7affe0' : '#ffe04a' }));
    halo.rotation.x = Math.PI / 2; halo.position.y = 2.05; inner.add(halo);
    const gl = glow(RAR[p.r].c, 3.2, 0.5); gl.position.y = 0.8; inner.add(gl);
  }
  if (p.r >= 3) { const ring = new T3.Mesh(new T3.TorusGeometry(0.95, 0.06, 6, 24), new T3.MeshBasicMaterial({ color: '#ffd23a' })); ring.rotation.x = Math.PI / 2; ring.position.y = 0.05; inner.add(ring); }
  g.userData = { inner, wings, flies: p.s === 'bird' || p.s === 'dragon' || p.s === 'star' || p.s === 'fish' };
  return g;
}
// Every pet that earns coins lives in the pen. When you have two or more, the best one walks with you.
let followers = [];
const penSpot = () => [(Math.random() * 2 - 1) * (PEN.x - 2.5), PEN.z0 + 2.5 + Math.random() * (PEN.z1 - PEN.z0 - 5)];
function syncFollowers() {
  const old = followers.slice();
  followers = TEAM.map(id => {
    const i = old.findIndex(f => f.id === id);
    if (i >= 0) return old.splice(i, 1)[0];
    const m = outline(makePet3D(PETS[id]), 0.9, 0.3), [x, z] = penSpot(), sign = makeSign(3.6);
    m.position.set(x, 0, z); m.scale.setScalar(0.01); scene.add(m);
    sign.obj.position.y = PETS[id].r >= 4 || PETS[id].s === 'bunny' || PETS[id].s === 'bot' ? 2.9 : 2.3; m.add(sign.obj);
    return { id, m, sign, x, z, dir: 0, wait: Math.random() * 3, ph: Math.random() * 6, pop: 0, size: 1.55 + PETS[id].r * 0.14 };
  });
  for (const f of old) { scene.remove(f.m); f.sign.dispose(); }
  for (const f of followers) { const p = PETS[f.id]; f.sign.set([[RAR[p.r].n, shade(RAR[p.r].c, 0.25), 40], [p.n, '#ffffff', 50], [`+${fmt(p.inc * coinMult())}/s`, '#8dff6a', 48]]); }
  penSign.set([['PET PEN', '#ffffff', 74], [`${TEAM.length}/${slots()} pets · +${fmt(INC)}/s`, '#8dff6a', 40]]);
}
function stepPets(dt, moving) {
  followers.forEach((f, i) => {
    const ud = f.m.userData, P = f.m.position; let hop;
    f.sign.obj.visible = f.hold || i > 0 || followers.length < 2;
    if (f.hold) { hop = Math.abs(Math.sin(time * 5)) * 0.8; f.dir = camState.yaw; }
    else if (i === 0 && followers.length > 1) { // companion
      const ang = facing + Math.PI - 0.5, tx = hero.position.x + Math.sin(ang) * 4, tz = hero.position.z + Math.cos(ang) * 4;
      P.x += (tx - P.x) * damp(5, dt); P.z += (tz - P.z) * damp(5, dt);
      hop = moving ? Math.abs(Math.sin(time * 9 + f.ph)) * 0.9 : Math.abs(Math.sin(time * 2.5 + f.ph)) * 0.2;
      f.dir = moving ? facing : Math.atan2(hero.position.x - P.x, hero.position.z - P.z);
    } else { // wander in the pen; run home if outside it
      const dx = f.x - P.x, dz = f.z - P.z, d = Math.hypot(dx, dz), home = inPen(P.x, P.z), sp = (home ? 2.6 : 20) * dt;
      if (f.wait > 0 && home) { f.wait -= dt; hop = Math.abs(Math.sin(time * 2 + f.ph)) * 0.12; }
      else if (d < sp + 0.05) { [f.x, f.z] = penSpot(); f.wait = 1 + Math.random() * 4; hop = 0; }
      else { P.x += dx / d * sp; P.z += dz / d * sp; f.dir = Math.atan2(dx, dz); hop = Math.abs(Math.sin(time * 8 + f.ph)) * (home ? 0.4 : 2.2); }
      if (f.wait > 0) f.dir += clamp(-f.dir, -1, 1) * damp(3, dt); // turn to face the gate while resting
    }
    P.y = (ud.flies ? 1.5 + Math.sin(time * 3 + f.ph) * 0.3 : 0.12) + hop;
    let turn = (f.dir - f.m.rotation.y) % (Math.PI * 2); if (turn > Math.PI) turn -= Math.PI * 2; if (turn < -Math.PI) turn += Math.PI * 2;
    f.m.rotation.y += turn * damp(8, dt);
    if (f.pop < 1) { f.pop = Math.min(1, f.pop + dt * 2.5); const k = f.pop, e = 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2; f.m.scale.setScalar(Math.max(0.01, e) * f.size); }
    ud.wings.forEach((w, j) => { w.rotation.z = Math.sin(time * 14 + f.ph) * 0.6 * (j ? -1 : 1); });
  });
}
// Text and colour of the bar stand and buy pads.
function updateSigns() {
  const l = S.up.db, next = DB[l + 1];
  barSign.set(next ? [['NEXT BAR', '#7af0ff', 40], [next[0], '#ffffff', 76], [`+${fmt(next[1] * liftMult())} per lift`, '#ffe04a', 50]] : [['BEST BAR', '#7af0ff', 40], [DB[l][0], '#ffffff', 76], [`+${fmt(gain())} per lift`, '#ffe04a', 50]]);
  for (const b of BUYPADS) {
    const lv = S.up[b.k], max = lv >= UP[b.k].max, ok = canBuy(b.k);
    b.sign.set([[b.k === 'db' ? 'BUY BAR' : max ? 'PEN FULL SIZE' : `PEN ${slots()} → ${slots() + 1}`, '#ffffff', 52], [max ? 'MAX' : fmt(UP[b.k].cost(lv)) + ' coins', max ? '#ffe04a' : ok ? '#8dff6a' : '#ff9a9a', 62]]);
    b.top.material.color.set(max ? '#ffd23a' : ok ? '#4fd84a' : '#8a90a8');
  }
}

// ---------- Effects ----------
function floatText(txt, worldPos, col = '#fff', size = 1) {
  const v = worldPos.clone().project(camera);
  if (v.z > 1) return;
  const el = document.createElement('div');
  el.className = 'float ol'; el.textContent = txt; el.style.color = col; el.style.fontSize = Math.round(24 * size) + 'px'; el.style.setProperty('--r', (Math.random() * 24 - 12).toFixed(1) + 'deg');
  el.style.left = ((v.x + 1) / 2 * W + (Math.random() * 40 - 20)) + 'px'; el.style.top = ((1 - v.y) / 2 * H) + 'px';
  const box = $('floats'); box.appendChild(el);
  if (box.children.length > 14) box.firstChild.remove();
  setTimeout(() => el.remove(), 1000);
}
let bannerT = 0;
function showBanner(t, col, sub) {
  const b = $('banner'); $('bannerT').textContent = t; $('bannerT').style.color = col; $('bannerS').textContent = sub || '';
  b.classList.remove('on'); void b.offsetWidth; b.classList.add('on');
  clearTimeout(bannerT); bannerT = setTimeout(() => b.classList.remove('on'), 1400);
}
let toastT = 0;
function showToast(msg, ms = 2600) { const el = $('toast'); el.textContent = msg; el.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), ms); }

// ---------- VFX ----------
// Glow texture shared by sprites (sun, egg, pads, hatch rays).
const glowTex = canvasTex(64, 64, (c) => {
  const g = c.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.3, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  c.fillStyle = g; c.fillRect(0, 0, 64, 64);
});
const raysTex = canvasTex(256, 256, (c) => {
  c.translate(128, 128);
  for (let i = 0; i < 16; i++) {
    c.rotate(Math.PI / 8);
    const g = c.createLinearGradient(0, 0, 0, 128); g.addColorStop(0, 'rgba(255,255,255,.9)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.beginPath(); c.moveTo(-4, 0); c.lineTo(-(i % 2 ? 10 : 18), 128); c.lineTo(i % 2 ? 10 : 18, 128); c.lineTo(4, 0); c.fill();
  }
});
const beamTex = canvasTex(4, 128, (c) => {
  const g = c.createLinearGradient(0, 0, 0, 128); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.7, 'rgba(255,255,255,.5)'); g.addColorStop(1, 'rgba(255,255,255,1)');
  c.fillStyle = g; c.fillRect(0, 0, 4, 128);
});
function glow(col, size, opacity = 1) {
  const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowTex, color: col, blending: T3.AdditiveBlending, transparent: true, depthWrite: false, opacity }));
  s.scale.setScalar(size); return s;
}
// GPU particle system: one draw call, soft round points.
function makeParticles(max, additive) {
  const geo = new T3.BufferGeometry();
  const pos = new Float32Array(max * 3), col = new Float32Array(max * 3), size = new Float32Array(max), alpha = new Float32Array(max);
  geo.setAttribute('position', new T3.BufferAttribute(pos, 3).setUsage(T3.DynamicDrawUsage));
  geo.setAttribute('pcolor', new T3.BufferAttribute(col, 3).setUsage(T3.DynamicDrawUsage));
  geo.setAttribute('psize', new T3.BufferAttribute(size, 1).setUsage(T3.DynamicDrawUsage));
  geo.setAttribute('palpha', new T3.BufferAttribute(alpha, 1).setUsage(T3.DynamicDrawUsage));
  const m = new T3.ShaderMaterial({
    uniforms: { uScale: { value: 400 } },
    vertexShader: 'attribute vec3 pcolor; attribute float psize; attribute float palpha; uniform float uScale; varying vec3 vC; varying float vA;' +
      'void main(){ vC = pcolor; vA = palpha; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = psize * uScale / max(0.1, -mv.z); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'varying vec3 vC; varying float vA; void main(){ float r = length(gl_PointCoord - 0.5); if (r > 0.5) discard;' +
      (additive === true ? 'float a = pow(1.0 - r * 2.0, 1.6); gl_FragColor = vec4(vC * (1.0 + (1.0 - r * 2.0)), vA * a);'
        : additive === 'pop' ? 'vec3 c = r > 0.4 ? vC * 0.45 : mix(vec3(1.0), vC, smoothstep(0.0, 0.22, length(gl_PointCoord - vec2(0.38)))); gl_FragColor = vec4(c, vA);'
        : 'float a = smoothstep(0.5, 0.3, r); gl_FragColor = vec4(vC, vA * a);') + '}',
    transparent: true, depthWrite: additive === 'pop', blending: additive === true ? T3.AdditiveBlending : T3.NormalBlending,
  });
  const pts = new T3.Points(geo, m); pts.frustumCulled = false; scene.add(pts);
  const P = Array.from({ length: max }, () => ({ life: 0 }));
  return { geo, m, pos, col, size, alpha, P, max, next: 0 };
}
const sparks = makeParticles(1400, true), dust = makeParticles(300, false), pops = makeParticles(500, 'pop');
const tmpC = new T3.Color();
// o: {x,y,z, vx,vy,vz, life, size, size1, color, g (gravity), drag, home (Vector3 to fly to), spin}
function emit(sys, o) {
  const i = sys.next; sys.next = (i + 1) % sys.max;
  const p = sys.P[i];
  p.x = o.x; p.y = o.y; p.z = o.z; p.vx = o.vx || 0; p.vy = o.vy || 0; p.vz = o.vz || 0;
  p.life = p.max = o.life || 1; p.s0 = o.size || 0.5; p.s1 = o.size1 ?? p.s0 * 0.2; p.g = o.g || 0; p.drag = o.drag || 0; p.home = o.home || null; p.a = o.alpha ?? 1;
  tmpC.set(o.color || '#ffffff'); sys.col[i * 3] = tmpC.r; sys.col[i * 3 + 1] = tmpC.g; sys.col[i * 3 + 2] = tmpC.b;
}
function stepParticles(sys, dt) {
  for (let i = 0; i < sys.max; i++) {
    const p = sys.P[i];
    if (p.life <= 0) { sys.alpha[i] = 0; continue; }
    p.life -= dt;
    if (p.home) {
      const dx = p.home.x - p.x, dy = p.home.y - p.y, dz = p.home.z - p.z, d = Math.hypot(dx, dy, dz);
      const k = 14 * dt; p.vx += (dx / d * 22 - p.vx) * k; p.vy += (dy / d * 22 - p.vy) * k; p.vz += (dz / d * 22 - p.vz) * k;
      if (d < 0.8) p.life = 0;
    }
    p.vy -= p.g * dt;
    if (p.drag) { const f = Math.exp(-p.drag * dt); p.vx *= f; p.vy *= f; p.vz *= f; }
    p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
    if (p.g && p.y < 0.05) { p.y = 0.05; p.vy *= -0.4; p.vx *= 0.7; p.vz *= 0.7; }
    const t = 1 - p.life / p.max;
    sys.pos[i * 3] = p.x; sys.pos[i * 3 + 1] = p.y; sys.pos[i * 3 + 2] = p.z;
    sys.size[i] = p.s0 + (p.s1 - p.s0) * t;
    sys.alpha[i] = p.life > 0 ? p.a * Math.min(1, t * 10) * Math.min(1, p.life / p.max * 3) : 0;
  }
  const a = sys.geo.attributes;
  a.position.needsUpdate = a.pcolor.needsUpdate = a.psize.needsUpdate = a.palpha.needsUpdate = true;
}
const rnd = (a = 1) => (Math.random() - 0.5) * 2 * a;
function sparkBurst(pos, n, cols, speed = 12, opts = {}) {
  for (let i = 0; i < n; i++) {
    const v = new T3.Vector3().randomDirection().multiplyScalar(speed * (0.4 + Math.random() * 0.6));
    if (opts.up) v.y = Math.abs(v.y) * 1.4;
    emit(opts.sys || sparks, { x: pos.x, y: pos.y, z: pos.z, vx: v.x, vy: v.y, vz: v.z, life: (opts.life || 0.9) * (0.6 + Math.random() * 0.6), size: opts.size || 0.7, size1: 0, color: cols[i % cols.length], g: opts.g ?? 10, drag: opts.drag ?? 2.5 });
  }
}
function dustPuff(pos, n, spread = 1, col = '#f4f8e8') {
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2, s = (2 + Math.random() * 3) * spread;
    emit(dust, { x: pos.x + Math.cos(a) * 0.3, y: 0.3, z: pos.z + Math.sin(a) * 0.3, vx: Math.cos(a) * s, vy: 1 + Math.random() * 2, vz: Math.sin(a) * s, life: 0.6 + Math.random() * 0.4, size: 0.9 * spread, size1: 2 * spread, color: col, drag: 4, alpha: 0.75 });
  }
}
// Cube debris: one instanced mesh.
const DEB_MAX = 220;
const debris = new T3.InstancedMesh(BOXG, new T3.MeshStandardMaterial({ roughness: 0.4, emissive: '#222222' }), DEB_MAX);
debris.instanceMatrix.setUsage(T3.DynamicDrawUsage); debris.castShadow = true; debris.frustumCulled = false; scene.add(debris);
const DEB = Array.from({ length: DEB_MAX }, () => ({ life: 0, p: new T3.Vector3(), v: new T3.Vector3(), r: new T3.Euler(), s: 0.4 }));
let debNext = 0;
const _m4 = new T3.Matrix4(), _q = new T3.Quaternion(), _s = new T3.Vector3();
for (let i = 0; i < DEB_MAX; i++) { debris.setMatrixAt(i, _m4.makeScale(0, 0, 0)); debris.setColorAt(i, tmpC.set('#ffffff')); }
function debrisBurst(pos, n, cols, speed = 14, size = 0.4) {
  for (let i = 0; i < n; i++) {
    const d = DEB[debNext]; debris.setColorAt(debNext, tmpC.set(cols[i % cols.length])); debNext = (debNext + 1) % DEB_MAX;
    d.p.copy(pos); d.v.set(rnd(1), 0.6 + Math.random(), rnd(1)).normalize().multiplyScalar(speed * (0.5 + Math.random() * 0.5));
    d.r.set(Math.random() * 6, Math.random() * 6, 0); d.life = 1.6 + Math.random() * 0.6; d.s = size * (0.6 + Math.random() * 0.8);
  }
  debris.instanceColor.needsUpdate = true;
}
function stepDebris(dt) {
  for (let i = 0; i < DEB_MAX; i++) {
    const d = DEB[i];
    if (d.life <= 0) continue;
    d.life -= dt; d.v.y -= 32 * dt; d.p.addScaledVector(d.v, dt);
    if (d.p.y < d.s / 2) { d.p.y = d.s / 2; d.v.y *= -0.35; d.v.x *= 0.6; d.v.z *= 0.6; } else { d.r.x += dt * 6; d.r.y += dt * 4; }
    const sc = d.life > 0 ? d.s * Math.min(1, d.life * 2) : 0;
    debris.setMatrixAt(i, _m4.compose(d.p, _q.setFromEuler(d.r), _s.setScalar(sc)));
  }
  debris.instanceMatrix.needsUpdate = true;
}
// Shockwave rings.
const ringGeo = new T3.RingGeometry(0.82, 1, 48);
const RINGS = Array.from({ length: 18 }, () => {
  const m = new T3.Mesh(ringGeo, new T3.MeshBasicMaterial({ color: '#ffffff', transparent: true, depthWrite: false, side: T3.DoubleSide }));
  m.visible = false; scene.add(m); return { m, t: 1, dur: 1, r: 1, face: false };
});
let ringNext = 0;
function shock(pos, col, r = 8, dur = 0.6, face = false) {
  const R = RINGS[ringNext]; ringNext = (ringNext + 1) % RINGS.length;
  R.m.position.copy(pos); R.m.material.color.set(col); R.t = 0; R.dur = dur; R.r = r; R.face = face; R.m.visible = true;
  if (!face) R.m.rotation.set(-Math.PI / 2, 0, 0);
}
function stepRings(dt) {
  for (const R of RINGS) {
    if (!R.m.visible) continue;
    R.t += dt / R.dur;
    if (R.t >= 1) { R.m.visible = false; continue; }
    const e = 1 - (1 - R.t) ** 3;
    R.m.scale.setScalar(0.5 + e * R.r);
    R.m.material.opacity = (1 - R.t) * 0.9;
    if (R.face) R.m.quaternion.copy(camera.quaternion);
  }
}
// Speed lines while the egg flies.
const LINES = 46;
const lineGeo = new T3.BufferGeometry(); lineGeo.setAttribute('position', new T3.BufferAttribute(new Float32Array(LINES * 6), 3).setUsage(T3.DynamicDrawUsage));
const speedLines = new T3.LineSegments(lineGeo, new T3.LineBasicMaterial({ color: '#ffffff', vertexColors: true, transparent: true, opacity: 0, blending: T3.AdditiveBlending, depthWrite: false }));
{ const a = new Float32Array(LINES * 6), c = new T3.Color(); for (let i = 0; i < LINES; i++) { c.set(['#ffffff', '#7af0ff', '#ff9ae0', '#ffe88a'][i % 4]); a.set([c.r, c.g, c.b, c.r, c.g, c.b], i * 6); } lineGeo.setAttribute('color', new T3.BufferAttribute(a, 3)); }
speedLines.frustumCulled = false; scene.add(speedLines);
const lineSeeds = Array.from({ length: LINES }, () => ({ a: Math.random() * Math.PI * 2, r: 3 + Math.random() * 9, y: rnd(20), len: 2 + Math.random() * 5 }));
function stepSpeedLines(dt, on, dir, speed) {
  const mt = speedLines.material;
  mt.opacity += ((on ? Math.min(0.7, speed) : 0) - mt.opacity) * damp(6, dt);
  speedLines.visible = mt.opacity > 0.01;
  if (!speedLines.visible) return;
  const a = lineGeo.attributes.position.array;
  lineSeeds.forEach((s, i) => {
    s.y -= dir * dt * 90 * (0.6 + speed);
    if (s.y < -22) s.y += 44; if (s.y > 22) s.y -= 44;
    const x = egg.position.x + Math.cos(s.a) * s.r, z = egg.position.z + Math.sin(s.a) * s.r, y = egg.position.y + s.y, l = s.len * (1 + speed * 2) * dir;
    a.set([x, y, z, x, y + l, z], i * 6);
  });
  lineGeo.attributes.position.needsUpdate = true;
}
// Hatch beam and rays, coloured by rarity.
const hatchBeam = new T3.Mesh(new T3.CylinderGeometry(1.6, 2.6, 70, 24, 1, true), new T3.MeshBasicMaterial({ map: beamTex, color: '#ffffff', transparent: true, opacity: 0, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide }));
hatchBeam.position.set(LAUNCH.x, 35, LAUNCH.z); hatchBeam.visible = false; scene.add(hatchBeam);
const hatchRays = new T3.Sprite(new T3.SpriteMaterial({ map: raysTex, color: '#ffffff', transparent: true, opacity: 0, blending: T3.AdditiveBlending, depthWrite: false }));
hatchRays.position.set(LAUNCH.x, 2.4, LAUNCH.z); hatchRays.scale.setScalar(12); scene.add(hatchRays);
let beamLevel = 0, beamWant = 0;
const LAND = LAUNCH.clone(); // where the egg comes down: just in front of you
const rbBeam = new T3.Mesh(new T3.CylinderGeometry(2.4, 3, 80, 20, 1, true), new T3.MeshBasicMaterial({ map: beamTex, color: '#ffd23a', transparent: true, opacity: 0, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide }));
rbBeam.visible = false; scene.add(rbBeam);
function stepHatchFx(dt) {
  beamLevel += (beamWant - beamLevel) * damp(beamWant > beamLevel ? 6 : 2.5, dt);
  hatchBeam.visible = hatchRays.visible = beamLevel > 0.01;
  hatchBeam.material.opacity = beamLevel * 0.2; hatchBeam.rotation.y += dt;
  const pulse = 1 + Math.sin(time * 6) * 0.06; hatchBeam.scale.set(pulse, 1, pulse);
  hatchRays.material.opacity = beamLevel * 0.45; hatchRays.material.rotation += dt * 0.6;
  if (beamLevel > 0.3 && Math.random() < dt * 40) {
    emit(sparks, { x: LAND.x + rnd(2.5), y: 1 + Math.random() * 2, z: LAND.z + rnd(2.5), vy: 6 + Math.random() * 8, life: 1.4, size: 0.6, size1: 0, color: hatchBeam.material.color.getHexString ? '#' + hatchBeam.material.color.getHexString() : '#fff', drag: 0.5 });
  }
}
// Glows on the world.
const sunGlow = glow('#fff2a0', 90, 0.8); sunGlow.position.copy(sunBlock.position); scene.add(sunGlow);
const eggGlow = glow('#ffe7a0', 4.5, 0.7); scene.add(eggGlow);
const liftGlow = glow('#ffe04a', 10, 0.35); liftGlow.position.copy(LIFT_PAD).setY(0.6); scene.add(liftGlow);
const padGlow = glow('#ffb52e', 11, 0.45); padGlow.position.copy(LAUNCH).setY(1.2); scene.add(padGlow);
moon.add(glow('#c8c8ff', 40, 0.35));
// Camera shake.
let shake = 0;
const addShake = v => { shake = Math.max(shake, calm ? v * 0.2 : v); };
let lastFlash = -9;
function flashScreen(col = '#ffffff', a = 0.9) { // soft and never more than two a second
  if (time - lastFlash < 0.5) return; lastFlash = time; a = Math.min(a, calm ? 0.15 : 0.5);
  const fl = $('flash'); fl.style.background = col; fl.style.transition = 'none'; fl.style.opacity = String(a); void fl.offsetWidth; fl.style.transition = 'opacity .55s'; fl.style.opacity = '0';
}
const RAR_FX = [['#7dff6a', '#d8ffb0', '#ffe04a'], ['#2f8cff', '#5ad8ff', '#8ab0ff', '#ffffff'], ['#c46bff', '#ff7ae0', '#ffffff'], ['#ffd23a', '#ff9d00', '#fff4b0', '#ffffff'], ['#ff2e63', '#ff9ab0', '#ffe04a', '#ffffff'], ['#12e0b8', '#7af0ff', '#ff7ae0', '#ffe04a', '#ffffff']];
const RAINBOW = ['#ff5d5d', '#ffb52e', '#ffe04a', '#7cea5c', '#4fc3ff', '#b04aff'];
let ambientT = 0, stepT = 0, wasAir = false;
function stepAmbient(dt, moving) {
  ambientT += dt;
  // Rising motes on the pads and the shop mat.
  if (Math.random() < dt * 14) { const a = Math.random() * Math.PI * 2, r = Math.random() * 3.3; emit(sparks, { x: LIFT_PAD.x + Math.cos(a) * r, y: 0.4, z: LIFT_PAD.z + Math.sin(a) * r, vy: 2 + Math.random() * 3, life: 1.6, size: 0.45, size1: 0, color: '#ffe04a' }); }
  if (Math.random() < dt * 18) { const a = Math.random() * Math.PI * 2, r = Math.random() * 2.6; emit(sparks, { x: LAUNCH.x + Math.cos(a) * r, y: 1, z: LAUNCH.z + Math.sin(a) * r, vy: 4 + Math.random() * 6, life: 2, size: 0.5, size1: 0, color: Math.random() < 0.5 ? '#ffd23a' : '#ff8a1f' }); }
  if (Math.random() < dt * 6) { const a = Math.random() * Math.PI * 2, r = Math.random() * 2.2; emit(sparks, { x: SHOP.x + Math.cos(a) * r, y: 0.3, z: SHOP.z + 3.8 + Math.sin(a) * r, vy: 1.5 + Math.random() * 2, life: 1.4, size: 0.4, size1: 0, color: '#7cea5c' }); }
  if (Math.random() < dt * 6) { const a = Math.random() * Math.PI * 2, r = Math.random() * 2.2; emit(sparks, { x: TRAILSHOP.x + Math.cos(a) * r, y: 0.3, z: TRAILSHOP.z + 5.2 + Math.sin(a) * r, vy: 1.5 + Math.random() * 2, life: 1.4, size: 0.4, size1: 0, color: '#ff9ad5' }); }
  // Floating sparkles around the player.
  if (Math.random() < dt * 5) emit(sparks, { x: hero.position.x + rnd(22), y: 1 + Math.random() * 8, z: hero.position.z + rnd(22), vx: rnd(0.4), vy: 0.3, vz: rnd(0.4), life: 3.5, size: 0.3, size1: 0.3, color: '#fffbe0', alpha: 0.8 });
  // Footstep dust and landing puff.
  const air = hero.position.y > 0.05;
  if (moving && !air) { stepT -= dt; if (stepT <= 0) { stepT = 0.14; dustPuff(hero.position, 2, 0.5); } }
  if (wasAir && !air) { dustPuff(hero.position, 12, 0.9); shock(tmpV.copy(hero.position).setY(0.1), '#ffffff', 5, 0.35); squash(-6); sfx.thud(0.5); }
  wasAir = air;
  // Pets: rarity sparkles and a coin stream to the player.
  followers.forEach((f, i) => {
    const p = PETS[f.id];
    if (p.r >= 2 && Math.random() < dt * (p.r >= 3 ? 6 + p.r * 2 : 4)) emit(sparks, { x: f.m.position.x + rnd(0.8), y: f.m.position.y + 0.5 + Math.random(), z: f.m.position.z + rnd(0.8), vy: 1.5, life: 0.9, size: 0.45, size1: 0, color: p.r === 5 ? RAINBOW[(Math.random() * 6) | 0] : RAR[p.r].c });
    f.coinT = (f.coinT ?? i * 0.4) - dt;
    if (f.coinT <= 0) {
      f.coinT = 2.4 + Math.random() * 0.6;
      const near = Math.hypot(f.m.position.x - hero.position.x, f.m.position.z - hero.position.z) < 24; // coins fly to you when you are close
      emit(pops, { x: f.m.position.x, y: f.m.position.y + 1.2, z: f.m.position.z, vx: rnd(3), vy: 8, vz: rnd(3), life: near ? 1.6 : 0.9, g: near ? 0 : 18, size: 0.7, size1: 0.5, color: '#ffc21a', home: near ? heroChest : null });
    }
  });
}
const heroChest = new T3.Vector3();
let fovCur = 60;
function updateVfx(dt, moving, flying) {
  heroChest.set(hero.position.x, hero.position.y + 3, hero.position.z);
  stepAmbient(dt, moving);
  // Egg trail and glow.
  if (flying && T.ph !== 'peak') {
    const n = Math.ceil(dt * 120), cols = T.grade === 2 ? [...TRAILS[S.trail].c, ...RAINBOW] : TRAILS[S.trail].c;
    for (let i = 0; i < n; i++) emit(sparks, { x: egg.position.x + rnd(0.4), y: egg.position.y + rnd(0.4), z: egg.position.z + rnd(0.4), vx: rnd(1.5), vy: T.ph === 'up' ? -4 : 4, vz: rnd(1.5), life: 0.7, size: 1.3, size1: 0, color: cols[(Math.random() * cols.length) | 0], drag: 1 });
  }
  eggGlow.position.copy(egg.position); eggGlow.visible = egg.visible;
  const falling = flying && T.ph === 'down', charge = T && T.ph === 'aim' ? needleAt(T.t) : 0;
  if (falling) for (let i = 0, n = Math.ceil(dt * 150); i < n; i++) emit(sparks, { x: egg.position.x + rnd(1.2), y: egg.position.y + rnd(1), z: egg.position.z + rnd(1.2), vx: rnd(2), vy: 8 + Math.random() * 10, vz: rnd(2), life: 0.5, size: 2.6, size1: 0, color: ['#ff4a1f', '#ff8a1f', '#ffd23a'][i % 3] });
  eggGlow.material.color.set(falling ? '#ff7a1f' : T && T.ph === 'hatch' ? mix('#ffffff', RAR_FX[T.pet.r][0], T.hop / 3) : flying || charge ? TRAILS[S.trail].c[1] : '#ffe7a0');
  eggGlow.scale.setScalar((falling ? 13 : flying ? 9 : T && T.ph === 'hatch' ? 5 + T.hop * 2.5 : 3.6 + charge * 6) + Math.sin(time * 5) * 0.4);
  padGlow.material.opacity = 0.35 + Math.sin(time * 3) * 0.12;
  liftGlow.material.opacity = 0.25 + Math.sin(time * 2.4 + 1) * 0.1;
  const speed = flying ? (T.ph === 'up' ? clamp(1 - T.t / T.d, 0, 1) * 1.2 : T.ph === 'down' ? clamp(T.t / 1.3, 0, 1) : 0) * T.fast : 0;
  // Ribbon: streams below the egg on the way up and above it on the way down
  const ru = ribbon.material.uniforms; ru.time.value = time;
  ru.op.value += ((flying && T.ph !== 'peak' ? 1 : 0) - ru.op.value) * damp(6, dt);
  ribbon.visible = ru.op.value > 0.02 && flying;
  if (ribbon.visible) { const w = T.ph === 'peak' ? 0.8 : 1.15; ribbon.position.copy(egg.position); ribbon.scale.set(w, (7 + speed * 9) * (T.ph === 'down' ? -1 : 1), w); }
  stepSpeedLines(dt, flying && T.ph !== 'peak', T && T.ph === 'down' ? -1 : 1, speed);
  $('vignette').style.opacity = String(flying ? 0.15 + speed * 0.35 : 0);
  const fovBase = W / H < 0.75 ? 72 : 60, fov = fovBase + speed * 12;
  fovCur += (fov - fovCur) * damp(6, dt); if (Math.abs(camera.fov - (fovCur - JU.kick)) > 0.03) { camera.fov = fovCur - JU.kick; camera.updateProjectionMatrix(); }
  // Rebirth pillar, aura ring and sparkles
  rbPillar = Math.max(0, rbPillar - dt * 0.5);
  rbBeam.visible = rbPillar > 0.01;
  if (rbBeam.visible) { rbBeam.position.set(hero.position.x, 40, hero.position.z); rbBeam.material.color.set(rbColor()); rbBeam.material.opacity = rbPillar * 0.7; rbBeam.rotation.y += dt * 2; }
  if (S.rebirths > 0) {
    auraRing.rotation.z += dt * 1.5; auraRing.scale.setScalar(1 + Math.sin(time * 3) * 0.08); auraRing.material.opacity = 0.35 + Math.sin(time * 3) * 0.12;
    halo.position.y = 1.25 + Math.sin(time * 2.5) * 0.08;
    if (Math.random() < dt * (3 + Math.min(S.rebirths, 10))) { const a = Math.random() * Math.PI * 2; emit(sparks, { x: hero.position.x + Math.cos(a) * 1.8, y: hero.position.y + 0.2, z: hero.position.z + Math.sin(a) * 1.8, vy: 2.5 + Math.random() * 2, life: 1.1, size: 0.45, size1: 0, color: rbColor() }); }
  }
  stepParticles(sparks, dt); stepParticles(dust, dt); stepParticles(pops, dt); stepDebris(dt); stepRings(dt); stepHatchFx(dt);
  shake *= Math.exp(-5 * dt);
}

// ---------- Impact feel: freezes, slow motion, squash, zoom, cracks ----------
const calm = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); // gentler effects when the device asks for it
const JU = { stop: 0, slow: 0, slowK: 1, kick: 0, sq: 0, sqV: 0, combo: 0, comboT: 0, reps: 0, bloom: 0, zoom: 0, drop: 0, dropWait: false, arm: 0, mega: false, tick: 0 };
const hitStop = t => { if (!calm) JU.stop = Math.max(JU.stop, t); };
const slowMo = (t, k) => { if (!calm) { JU.slow = t; JU.slowK = k; } };
const punch = v => { if (!calm) JU.kick = Math.abs(v) > Math.abs(JU.kick) ? v : JU.kick; }; // + zooms in, - pulls wide (degrees)
const squash = v => { JU.sqV += v; };                                                     // - squashes down, + stretches up
const glowUp = (b, z = 0) => { JU.bloom = Math.max(JU.bloom, b); if (!calm) JU.zoom = Math.max(JU.zoom, z); };
const heat = () => Math.min(1, JU.combo / 24);
function warpTime(dt) { // real seconds in, game seconds out
  if (JU.stop > 0) { JU.stop -= dt; return dt * 0.03; }
  if (JU.slow > 0) { JU.slow -= dt; return dt * JU.slowK; }
  return dt;
}
function stepJuice(dt) {
  for (let i = 0, h = Math.min(dt, 0.1) / 4; i < 4; i++) { JU.sqV += (-330 * JU.sq - 15 * JU.sqV) * h; JU.sq = clamp(JU.sq + JU.sqV * h, -0.38, 0.34); } // damped spring: about 3 bounces a second, settles in 0.4 s
  body.scale.set(1 - JU.sq * 0.55, 1 + JU.sq, 1 - JU.sq * 0.55);
  JU.kick *= Math.exp(-7 * dt); JU.bloom *= Math.exp(-3 * dt); JU.zoom *= Math.exp(-5 * dt);
  if (JU.comboT > 0 && (JU.comboT -= dt) <= 0) JU.combo = 0;
  const on = JU.combo >= 3 && !T && !sheetMode && !cardOpen, c = $('combo');
  c.classList.toggle('on', on);
  if (on) { $('comboN').textContent = JU.combo; $('comboF').style.transform = `scaleX(${clamp(JU.comboT / 1.4, 0, 1)})`; }
  // Heat: the faster you lift, the more fire around you
  const h = heat();
  if (h > 0.1 && Math.random() < dt * h * 90) { const a = Math.random() * 6.3, r = 1 + Math.random() * 1.2; emit(sparks, { x: hero.position.x + Math.cos(a) * r, y: hero.position.y + 0.2, z: hero.position.z + Math.sin(a) * r, vy: 5 + h * 7, life: 0.7, size: 1 + h, size1: 0, color: ['#ff5a1f', '#ffb02e', '#ff3d8a', '#ffe04a'][(Math.random() * 4) | 0] }); }
  for (const k of CRACKS) if (k.t > 0) { k.t -= dt; k.m.material.opacity = Math.min(1, k.t); k.g.material.opacity = Math.max(0, k.t - 1.6) * 0.8; if (k.t <= 0) k.m.visible = k.g.visible = false; }
}
// Ground cracks with a hot core that cools down.
const crackDraw = (col, w0) => canvasTex(256, 256, (c) => {
  const rr = rngOf(9); c.translate(128, 128); c.strokeStyle = col; c.lineCap = 'round';
  for (let i = 0; i < 11; i++) { let a = i / 11 * 6.283 + rr() * 0.3, x = 0, y = 0; const L = 5 + Math.floor(rr() * 3); for (let k = 0; k < L; k++) { const nx = x + Math.cos(a) * (13 + rr() * 9), ny = y + Math.sin(a) * (13 + rr() * 9); c.lineWidth = w0 * (1 - k / L) + 1.5; c.beginPath(); c.moveTo(x, y); c.lineTo(nx, ny); c.stroke(); if (rr() < 0.45) { const b = a + (rr() - 0.5) * 2; c.lineWidth = w0 * 0.4; c.beginPath(); c.moveTo(nx, ny); c.lineTo(nx + Math.cos(b) * 15, ny + Math.sin(b) * 15); c.stroke(); } x = nx; y = ny; a += (rr() - 0.5) * 0.9; } }
});
const crackA = crackDraw('rgba(20,40,20,.85)', 11), crackB = crackDraw('#ffffff', 5);
const CRACKS = Array.from({ length: 4 }, () => {
  const mk = (map, add) => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1), new T3.MeshBasicMaterial({ map, transparent: true, depthWrite: false, blending: add ? T3.AdditiveBlending : T3.NormalBlending, polygonOffset: true, polygonOffsetFactor: -4 })); m.rotation.x = -Math.PI / 2; m.visible = false; scene.add(m); return m; };
  return { m: mk(crackA), g: mk(crackB, true), t: 0 };
});
let crackNext = 0;
function crackAt(x, y, z, size, col) {
  const k = CRACKS[crackNext]; crackNext = (crackNext + 1) % CRACKS.length; k.t = 3.4;
  for (const [o, dy] of [[k.m, 0.05], [k.g, 0.07]]) { o.position.set(x, y + dy, z); o.scale.setScalar(size); o.visible = true; } k.g.rotation.z = k.m.rotation.z = Math.random() * 6; k.g.material.color.set(col);
}
// Coins that fly from a spot on the screen into the coin counter.
function coinFly(n, x, y) {
  if (calm) return;
  const to = $('coins').getBoundingClientRect(), box = $('floats');
  for (let i = 0; i < n; i++) {
    const e = document.createElement('i'); e.className = 'fcoin'; e.style.left = x + 'px'; e.style.top = y + 'px'; box.appendChild(e);
    const a = Math.random() * 6.3, r = 40 + Math.random() * 90, mx = Math.cos(a) * r, my = Math.sin(a) * r, dx = to.left + 10 - x, dy = to.top + 12 - y;
    const an = e.animate([{ transform: 'translate(-50%,-50%) scale(.3)' }, { transform: `translate(calc(-50% + ${mx}px),calc(-50% + ${my}px)) scale(1.25)`, offset: 0.35, easing: 'ease-in' }, { transform: `translate(calc(-50% + ${dx}px),calc(-50% + ${dy}px)) scale(.6)` }], { duration: 620 + i * 45, easing: 'ease-out' });
    an.onfinish = () => { e.remove(); bump('coins'); sfx.coin(i % 12); };
  }
}
function bump(id) { if (!calm) $(id).animate([{ transform: 'scale(1)' }, { transform: 'scale(1.35)' }, { transform: 'scale(1)' }], { duration: 160 }); }

// ---------- Input ----------
const keys = {};
const joy = { x: 0, y: 0, id: null };
const camState = { yaw: 0, pitch: 0.38, dist: 17, dragId: null, lx: 0, ly: 0, moved: 0, t0: 0 };
let autoTarget = null;
{
  const el = $('joy'), knob = $('knob');
  const set = (e) => {
    const r = el.getBoundingClientRect(), R = r.width / 2;
    let dx = e.clientX - (r.left + R), dy = e.clientY - (r.top + R);
    const len = Math.hypot(dx, dy), max = R * 0.62;
    if (len > max) { dx *= max / len; dy *= max / len; }
    joy.x = dx / max; joy.y = dy / max;
    knob.style.transform = `translate(${dx}px, ${dy}px)`;
  };
  el.addEventListener('pointerdown', e => { joy.id = e.pointerId; el.setPointerCapture(e.pointerId); set(e); autoTarget = null; });
  el.addEventListener('pointermove', e => { if (e.pointerId === joy.id) set(e); });
  const end = e => { if (e.pointerId !== joy.id) return; joy.id = null; joy.x = joy.y = 0; knob.style.transform = ''; };
  el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
}
cv.addEventListener('pointerdown', e => {
  if (camState.dragId !== null) return;
  camState.dragId = e.pointerId; camState.lx = e.clientX; camState.ly = e.clientY; camState.moved = 0; camState.t0 = performance.now();
  cv.setPointerCapture(e.pointerId);
});
cv.addEventListener('pointermove', e => {
  if (e.pointerId !== camState.dragId) return;
  const dx = e.clientX - camState.lx, dy = e.clientY - camState.ly;
  camState.lx = e.clientX; camState.ly = e.clientY; camState.moved += Math.abs(dx) + Math.abs(dy);
  camState.yaw -= dx * 0.008; camState.pitch = clamp(camState.pitch + dy * 0.006, 0.05, 1.25);
});
const camEnd = e => {
  if (e.pointerId !== camState.dragId) return;
  camState.dragId = null;
  if (camState.moved < 8 && performance.now() - camState.t0 < 350) onTap();
};
cv.addEventListener('pointerup', camEnd); cv.addEventListener('pointercancel', camEnd);
cv.addEventListener('wheel', e => { camState.dist = clamp(camState.dist + Math.sign(e.deltaY) * 1.5, 8, 30); }, { passive: true });
window.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (sheetMode) closeSheet(); return; } // never preventDefault on Escape
  const k = e.key.toLowerCase(), onButton = e.target instanceof HTMLButtonElement;
  if (cardOpen) { if ((e.key === 'Enter' || e.key === ' ') && !onButton) { e.preventDefault(); collect(); } return; }
  if (sheetMode) return;
  keys[k] = true;
  if (k.startsWith('arrow')) e.preventDefault();
  if (e.repeat) return;
  if (k === ' ' && !onButton) { e.preventDefault(); if (T && T.ph === 'aim') lockAim(); else jump(); }
  else if (k === 'q' || k === 'f') lift();
  else if (k === 'e') throwPressed();
});
window.addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });
window.addEventListener('blur', () => { for (const k in keys) keys[k] = false; });

// ---------- Player ----------
let vy = 0, facing = 0, walkPh = 0, walkAmt = 0, liftAnim = 0, autoPhase = 0, autoAcc = 0, inShop = false;
// Distance to the nearest fence of the pen (the gate gap counts as open).
function wallDist(x, z) {
  const seg = (ax, az, bx, bz) => Math.hypot(Math.max(ax - x, 0, x - bx), Math.max(az - z, 0, z - bz)), { x: w, z0, z1 } = PEN;
  return Math.min(seg(-w, z0, w, z0), seg(-w, z0, -w, z1), seg(w, z0, w, z1), seg(-w, z1, -3.4, z1), seg(3.4, z1, w, z1));
}
const onPad = (pt, r = 3.4) => Math.hypot(hero.position.x - pt.x, hero.position.z - pt.z) < r;
function jump() { if (paused || !ready || T || hero.position.y > 0.01) return; vy = 22; sfx.jump(); squash(7); shock(tmpV.copy(hero.position).setY(0.1), '#ffffff', 4, 0.35); dustPuff(hero.position, 8, 0.8); }
function onTap() { if (T && T.ph === 'aim') lockAim(); else if (T && ['up', 'peak', 'down'].includes(T.ph)) T.fast = 3; }

// ---------- Throw sequence ----------
// Phases: aim (power meter) -> raise -> up -> peak -> down -> hatch -> card
let T = null;
const LANDED = ['hatch', 'reveal', 'card'];
function throwPressed() {
  if (paused || !ready) return;
  if (T && T.ph === 'aim') { lockAim(); return; }
  if (T) return;
  if (!onPad(LAUNCH)) { autoTarget = LAUNCH.clone(); showToast('Walking to the launch pad…', 1500); return; }
  startAim();
}
const setMode = m => { document.body.className = m; }; // '', 'aim', 'fly' or 'busy': decides which controls show
function startAim() {
  autoTarget = null;
  hero.position.set(LAUNCH.x, 0, LAUNCH.z); vy = 0;
  joy.id = null; joy.x = joy.y = 0; $('knob').style.transform = '';
  T = { ph: 'aim', t: 0, best0: S.best };
  facing = camState.yaw - 0.3; // turn to face the camera, holding the egg
  LAND.set(LAUNCH.x + Math.sin(camState.yaw) * 3.6, 0, LAUNCH.z + Math.cos(camState.yaw) * 3.6);
  hatchBeam.position.set(LAND.x, 35, LAND.z); hatchRays.position.set(LAND.x, 2.4, LAND.z);
  bestRing.position.set(LAUNCH.x, WY(lg(S.best)), LAUNCH.z);
  if (S.best > 0) bestSign.set([['YOUR BEST', '#ffe04a', 56], [fmtM(S.best), '#ffffff', 64]]);
  $('ladBest').style.display = S.best > 0 ? 'block' : 'none'; $('ladBest').style.bottom = ladderPos(S.best) * 100 + '%';
  $('luck').textContent = `Luck Lv ${S.up.luck} · Trail ×${TRAILS[S.trail].m}`;
  sfx.aim(); setMode('aim'); $('toast').classList.remove('on');
  updateButtons();
}
// 0..1 position on the ladder: every place gets the same amount of room.
function ladderPos(h) {
  const z = zoneOf(h), n = ZONES.length - 1;
  if (z >= n) return 1;
  const a = lg(ZONES[z].h), b = lg(ZONES[z + 1].h);
  return (z + clamp((lg(h) - a) / (b - a), 0, 1)) / n;
}
function needleAt(t) { return 0.5 - 0.5 * Math.cos(t * Math.PI * 1.6); }
function lockAim() {
  const q = needleAt(T.t);
  let mult, grade;
  if (q >= 0.9) { mult = 1.25; grade = 2; showBanner('PERFECT!', '#ffe04a', '+25% height'); S.perfect++; }
  else if (q >= 0.7) { mult = 1.1; grade = 1; showBanner('GREAT!', '#7cea5c', '+10% height'); }
  else { mult = 0.55 + 0.45 * q / 0.7; grade = 0; showBanner('OK', '#ffffff', 'Stop at the star for PERFECT'); }
  setMode('fly');
  const h = Math.max(1, Math.round(predH() * mult * (0.95 + Math.random() * 0.1)));
  T = { ph: 'raise', t: 0, h, z: zoneOf(h), d: 1.9 + 0.5 * lg(h), fast: 1, alt: 0, y: 1.9, grade, best0: T.best0 };
  sfx.throw(grade); squash(-7); if (grade === 2) { slowMo(0.55, 0.4); glowUp(0.8, 0.4); }
  updateButtons();
}
const PHASE_LEN = { raise: 0.4, peak: 1.1, down: 1.3, hatch: 2, reveal: 1.25 };
let showPet = null; // the new pet, spinning big in front of you
function phaseLen() { return T.ph === 'up' ? T.d : (PHASE_LEN[T.ph] || Infinity); }
function nextPhase() {
  const order = ['raise', 'up', 'peak', 'down', 'hatch', 'reveal', 'card'];
  T.ph = order[order.indexOf(T.ph) + 1]; T.t = 0;
  if (T.ph === 'up') {
    const base = tmpV.copy(LAUNCH).setY(1), top = T.grade === 2, tc = TRAILS[S.trail].c;
    sfx.launch(T.grade); hitStop(top ? 0.13 : 0.08); squash(10); vy = 12; punch(top ? -16 : -11); glowUp(top ? 1 : 0.7, top ? 1 : 0.7); crackAt(LAUNCH.x, 0.84, LAUNCH.z, 6.6, tc[1]); crackAt(LAUNCH.x, 0, LAUNCH.z, 17, tc[1]);
    shock(base, top ? '#ffe04a' : '#ff8a1f', 20, 0.8); shock(base, tc[1], 13, 0.6); shock(base, '#ffffff', 8, 0.4); shock(tmpV.copy(base).setY(5), '#ffffff', 9, 0.5, true);
    debrisBurst(base, 46, ['#3a3f4b', '#ffd23a', '#48dd31', tc[1]], 22, 0.5); dustPuff(LAUNCH, 34, 2.2);
    sparkBurst(base, top ? 150 : 80, top ? ['#ffe04a', '#ffffff', ...RAINBOW] : ['#ffb52e', '#ffffff', ...tc], 24, { up: true, size: 1 });
    addShake(top ? 1.3 : 0.9); flashScreen('#fff4c0', 0.4);
  }
  if (T.ph === 'peak') {
    showBanner(ZONES[T.z].n.toUpperCase() + '!', '#ffffff', fmtM(T.h)); sfx.gate(T.z); squash(5); glowUp(0.6, 0.3); punch(6); slowMo(0.35, 0.5);
    for (const [i, c] of RAINBOW.entries()) shock(egg.position, c, 8 + i * 3, 0.6 + i * 0.09, true);
    sparkBurst(egg.position, 70, ['#ffffff', '#ffe04a', '#7af0ff', '#ff7ae0'], 18, { g: 0, drag: 2, size: 1, life: 1.2 });
    shock(egg.position, '#ffffff', 10, 0.7, true);
  }
  if (T.ph === 'down') { $('banner').classList.remove('on'); sfx.fall(); punch(-5); }
  if (T.ph === 'hatch') {
    sfx.land(); setMode('busy'); T.pet = rollPet(T.z); T.hop = 0;
    hitStop(0.14); punch(-14); glowUp(0.9, 1); vy = 15; squash(-6); crackAt(LAND.x, 0, LAND.z, 19, '#ff8a2a'); flashScreen('#ffe0a0', 0.4);
    shock(tmpV.copy(LAND).setY(0.4), '#ff8a1f', 22, 0.85); shock(tmpV.copy(LAND).setY(0.4), '#ffe04a', 15, 0.6); sparkBurst(tmpV.copy(LAND).setY(1.4), 110, ['#ff5a1f', '#ffb02e', '#ffe04a', '#ffffff'], 24, { up: true, size: 1.1 });
    debrisBurst(tmpV.copy(LAND).setY(1), 44, ['#48dd31', '#2fba24', '#8a5a32', '#ffd23a'], 20, 0.55);
    shock(tmpV.copy(LAND).setY(1), '#ffffff', 12, 0.6); dustPuff(LAND, 24, 1.8); debrisBurst(tmpV.copy(LAND).setY(1.5), 16, ['#3a3f4b', '#ffd23a'], 12, 0.35);
    addShake(1.5);
  }
  if (T.ph === 'reveal') T.card = finishThrow();
  if (T.ph === 'card') T.card();
}
function finishThrow() {
  const p = T.pet, oldBest = S.best;
  S.throws++;
  if (T.h > S.best) S.best = T.h;
  const isNew = addPet(p);
  const bonus = isNew ? p.inc * coinMult() * 30 : 0; // pet index bonus: 30 seconds of that pet's earnings
  S.coins += bonus;
  sfx.hatch(p.r);
  const fx = RAR_FX[p.r];
  debrisBurst(egg.position, 26 + p.r * 14, ['#fff6d6', '#ff6ac1', '#4fc3ff', '#7cea5c'], 13, 0.45);
  sparkBurst(egg.position, 60 + p.r * 50, fx, 14 + p.r * 4, { size: 0.9, life: 1.2 });
  sparkBurst(egg.position, 40 + p.r * 20, ['#ff5d5d', '#ffd23a', '#7cea5c', '#4fc3ff', '#b04aff'], 16, { up: true, size: 0.7, life: 1.8, g: 16, sys: pops });
  shock(tmpV.copy(egg.position).setY(0.2), fx[0], 10 + p.r * 5, 0.8);
  shock(egg.position, fx[0], 6 + p.r * 3, 0.6, true);
  hatchBeam.material.color.set(fx[0]); hatchRays.material.color.set(fx[0]); beamWant = 1;
  flashScreen(p.r >= 2 ? fx[0] : '#ffffff', p.r >= 2 ? 0.85 : 0.7);
  addShake(0.5 + p.r * 0.2); hitStop(0.08 + p.r * 0.02); punch(-9 - p.r); glowUp(1, 0.8); squash(8); vy = 16;
  for (const [i, c] of fx.entries()) shock(tmpV.copy(egg.position).setY(1.5), c, 9 + i * 4, 0.5 + i * 0.14, i % 2 === 1);
  showPet = makePet3D(p); outline(showPet, 1.2); showPet.position.set(LAND.x, 0.2, LAND.z); showPet.scale.setScalar(0.01); showPet.userData.t = 0; scene.add(showPet);
  const f = followers.find(x => x.id === p.id); if (f) { f.m.position.set(LAND.x, 1, LAND.z); f.hold = true; f.pop = 0; f.m.visible = false; } // the new pet pops out of the egg
  saveGame();
  if (S.best > oldBest && YT) ytCall(() => YT.engagement.sendScore({ value: Math.floor(S.best) }).catch(() => {}));
  const newBest = T.h > oldBest && S.throws > 1;
  const text = `${p.r ? `1 in ${fmt(oddsOf(p.r))}` : 'Very common'} · from ${ZONES[p.z].n} (${fmtM(T.h)})${newBest ? ' · new best!' : ''}`;
  return () => showCard(p, isNew, bonus, text);
}

// ---------- Actions ----------
function lift() {
  if (paused || !ready) return;
  if (T) { onTap(); return; }
  if (JU.drop > 0) return;
  const onLift = onPad(LIFT_PAD, 3.8), tier = DB[S.up.db][2];
  JU.combo++; JU.comboT = 1.4; JU.reps++;
  const mega = JU.reps % 10 === 0, h = heat(), g = gain() * (onLift ? 2 : 1) * (mega ? 5 : 1); // every 10th lift is a MEGA LIFT worth 5
  S.strength += g; S.curls++;
  $('lift').style.setProperty('--p', (JU.reps % 10) * 10 + '%');
  if (!(JU.mega && liftAnim > 0)) { if (liftAnim > 0.42) thud(0.5); liftAnim = liftAnim > 0 ? 0.12 : 0.0001; JU.mega = mega; } // a new tap restarts the push, never the wind-up
  sfx.lift(h); squash(mega ? -5 : -2.6); punch(mega ? 5 : 1.6 + h * 1.6); bump('str');
  floatText('+' + fmt(g), tmpV.copy(hero.position).setY(hero.position.y + 6.5), mega ? '#ffe04a' : ['#ffffff', '#fff07a', '#ffb52e', '#ff7ac8', '#7af0ff'][Math.min(4, Math.floor(h * 5))], mega ? 2.4 : 1.1 + h * 0.8);
  tmpV.set(0, 4.5, 1.2); hero.localToWorld(tmpV);
  sparkBurst(tmpV, (onLift ? 18 : 12) + Math.round(h * 12), [tier, '#ffe04a', '#ffffff', '#ff7ae0'], 12 + h * 6, { size: 0.85 + h * 0.4, life: 0.7, g: 18, sys: pops });
  shock(tmpV, tier, 3.5 + h * 2, 0.3, true);
  if (onLift) shock(tmpV.copy(hero.position).setY(0.35), '#ffe04a', 5 + h * 3, 0.4);
  saveSoon();
}
// The bar comes back down: k = how heavy it feels
function thud(k) {
  sfx.thud(k); squash(-2.2 * k); addShake(0.1 * k + S.up.db * 0.012); dustPuff(hero.position, Math.round(6 * k + 4), 0.7 + k * 0.4);
  shock(tmpV.copy(hero.position).setY(0.12), '#ffffff', 2.5 + 2.5 * k, 0.32);
}
function megaSlam() {
  const t = DB[S.up.db][2], P = hero.position;
  sfx.mega(); hitStop(0.09); addShake(0.8); punch(-7); squash(-8); glowUp(0.7, 0.5); vy = 13;
  crackAt(P.x, 0, P.z, 13, t); flashScreen('#fff4c0', 0.25); showBanner('MEGA LIFT!', '#ffe04a', `+${fmt(gain() * 5 * (onPad(LIFT_PAD, 3.8) ? 2 : 1))} strength`);
  const b = new T3.Vector3(P.x, 0.4, P.z); shock(b, t, 17, 0.7); shock(b, '#ffffff', 10, 0.45); debrisBurst(b, 26, ['#48dd31', '#2fba24', '#e6cf9c', t], 17, 0.5); dustPuff(P, 26, 1.8);
  sparkBurst(b.setY(3), 70, RAINBOW, 20, { up: true, size: 1, life: 1.3, g: 18, sys: pops });
}
const canTrail = i => !S.trails.includes(i) && S.coins >= TRAILS[i].cost;
function pickTrail(i) { // buy it, or equip it if you already own it
  if (!S.trails.includes(i)) {
    if (!canTrail(i)) { sfx.no(); return; }
    S.coins -= TRAILS[i].cost; S.trails.push(i); sfx.buy();
  } else tone(660, 0.1, 'triangle', 0.06);
  S.trail = i; applyTrail(); saveGame();
  sparkBurst(heroChest, 30, TRAILS[i].c, 12, { up: true, size: 0.7, g: 18, sys: pops });
  renderSheet(); updateButtons(); updateHud();
}
// Coins leap out of you when you spend them.
function coinSpend() { bump('coins'); for (let i = 0; i < 16; i++) emit(pops, { x: heroChest.x, y: heroChest.y, z: heroChest.z, vx: rnd(8), vy: 9 + Math.random() * 8, vz: rnd(8), life: 1.1, g: 26, size: 0.8, size1: 0.6, color: '#ffc21a' }); squash(4); }
function canBuy(k) { const l = S.up[k]; return l < UP[k].max && S.coins >= UP[k].cost(l); }
function buy(k) {
  if (!canBuy(k)) { sfx.no(); return; }
  S.coins -= UP[k].cost(S.up[k]); S.up[k]++;
  refreshTeam(); sfx.buy(); saveGame(); if (k === 'db') { JU.dropWait = true; showBar.scale.setScalar(0.01); } else applyBar();
  coinSpend();
  sparkBurst(heroChest, 30, ['#7cea5c', '#ffe04a', '#4fc3ff'], 12, { up: true, size: 0.7, g: 18, sys: pops }); shock(tmpV.copy(hero.position).setY(0.3), '#7cea5c', 6, 0.6);
  renderSheet(); updateButtons(); updateHud();
}
let pendingCard = null;
function rebirth() {
  if (T || cardOpen || S.strength < rebirthReq()) { sfx.no(); return; }
  S.rebirths++;
  S.coins = 0; S.strength = 0;
  for (const k of ['db', 'auto', 'arm', 'magnet']) S.up[k] = 0;
  closeSheet();
  applyBar(); refreshTeam();
  // Big effect on the player
  const c = rbColor();
  heroChest.set(hero.position.x, hero.position.y + 3, hero.position.z);
  sparkBurst(heroChest, 160, [c, '#ffffff', '#ffe04a'], 20, { up: true, size: 1, life: 1.4 });
  sparkBurst(heroChest, 60, RAINBOW, 16, { up: true, size: 0.8, life: 2, g: 16, sys: pops });
  shock(tmpV.copy(hero.position).setY(0.2), c, 18, 0.9); shock(tmpV.copy(hero.position).setY(0.2), '#ffffff', 10, 0.6); shock(heroChest, c, 9, 0.7, true);
  rbPillar = 1; flashScreen(c, 0.9); addShake(1);
  [392, 523, 659, 784, 1047].forEach((f, i) => tone(f, 0.3, 'triangle', 0.07, 0, i * 0.08));
  showBanner('REBIRTH ' + S.rebirths + '!', '#ffe04a', `Strength ×${rbStrMult()} · Coins ×${rbCoinMult().toFixed(1)}`);
  updateHalo();
  const reward = PETS.find(p => p.rb === S.rebirths);
  if (reward) pendingCard = { at: time + 1.3, p: reward, isNew: addPet(reward) }; // the pet is saved right away; only its card waits
  saveGame();
  updateHud();
}

// ---------- UI ----------
const ui = { coins: $('coins'), rate: $('rate'), str: $('str'), best: $('best'), liftsub: $('liftsub'), throwlbl: $('throwlbl'), throwsub: $('throwsub'),
  goaltxt: $('goaltxt'), goalfill: $('goalfill'), upDot: $('upDot'), petDot: $('petDot'), throw: $('throw'), jump: $('jump') };
const roll = { coins: { v: null, t: '' }, str: { v: null, t: '' } };
let sheetMode = null, hudT = 0, seenDex = 0, cardOpen = false;
function updateButtons() {
  const aiming = !!T && T.ph === 'aim', busy = !!T && !aiming, atPad = onPad(LAUNCH);
  ui.throw.disabled = busy || !ready;
  ui.throw.className = 'big chunk ' + (atPad || aiming ? 'orange' : 'gray');
  ui.throwlbl.textContent = aiming ? 'TAP TO LAUNCH!' : 'THROW!';
  ui.throwsub.textContent = aiming ? 'Fill the rocket to the star' : busy ? 'Egg in flight…' : atPad ? `~${fmtM(predH())}` : 'Go to pad';
  const x2 = onPad(LIFT_PAD, 3.8);
  ui.liftsub.textContent = aiming ? 'Stop meter' : busy ? 'Speed up' : `+${fmt(gain() * (x2 ? 2 : 1))}${x2 ? ' (×2)' : ''}`;
  ui.jump.disabled = !!T;
}
function updateHud() {
  ui.rate.textContent = '+' + fmt(INC) + '/s';
  ui.best.textContent = fmtM(S.best);
  const h = predH(), z = zoneOf(h);
  if (z < ZONES.length - 1) {
    const a = lg(ZONES[z].h), b = lg(ZONES[z + 1].h);
    ui.goaltxt.textContent = `Next: ${ZONES[z + 1].n} (${fmtM(ZONES[z + 1].h)})`;
    ui.goalfill.style.width = clamp((lg(h) - a) / (b - a), 0, 1) * 100 + '%';
  } else {
    ui.goaltxt.textContent = S.done ? 'Every pet found!' : 'Edge of the Universe!';
    ui.goalfill.style.width = '100%';
  }
  ui.upDot.classList.toggle('on', Object.keys(UP).some(canBuy) || TRAILS.some((t, i) => canTrail(i)));
  ui.petDot.classList.toggle('on', S.dex.length > seenDex);
  $('rbDot').classList.toggle('on', S.strength >= rebirthReq());
  if (!T) updateButtons();
  updateSigns();
  if (sheetMode === 'up' || sheetMode === 'tr') refreshBuyButtons();
  if (sheetMode === 'rb' && (S.strength >= rebirthReq()) !== !$('rbGo').disabled) renderSheet();
}
function upDesc(k, l) {
  switch (k) {
    case 'db': return `${DB[l][0]} barbell: +${fmt(DB[l][1])} per lift` + (l < UP.db.max ? ` → ${DB[l + 1][0]}: +${fmt(DB[l + 1][1])}` : '');
    case 'auto': return l ? `${l} free lift${l > 1 ? 's' : ''} every second` : 'Lifts for you, even when you are not tapping';
    case 'arm': return `Throws ×${(1.3 ** l).toFixed(2)} higher` + (l < UP.arm.max ? ` → ×${(1.3 ** (l + 1)).toFixed(2)}` : '');
    case 'slots': return `Your pen has room for ${3 + l} earning pets`;
    case 'luck': { const w = rarWeights(); return `${((1 - w[0] / w.reduce((a, b) => a + b, 0)) * 100).toFixed(1)}% chance of Rare or better`; }
    case 'magnet': return `Coins ×${(1.25 ** l).toFixed(2)}` + (l < UP.magnet.max ? ` → ×${(1.25 ** (l + 1)).toFixed(2)}` : '');
  }
  return '';
}
const ROWCOL = { db: ['#ff9d3a', '#ff4f5e'], auto: ['#5ad8ff', '#2f6cff'], arm: ['#ff7ac8', '#c02fe0'], slots: ['#9dff5a', '#17b06a'], luck: ['#ffe92e', '#ff9d1f'], magnet: ['#b98aff', '#6a35f0'] };
function renderSheet() {
  if (!sheetMode) return;
  const list = $('sheetList'), headEl = $('sheetHead');
  const shopTab = sheetMode === 'up' || sheetMode === 'tr';
  $('tabs').style.display = shopTab ? 'grid' : 'none';
  $('tabUp').className = 'chunk ' + (sheetMode === 'up' ? 'green' : 'gray'); $('tabTr').className = 'chunk ' + (sheetMode === 'tr' ? 'blue' : 'gray');
  list.classList.toggle('stars', sheetMode === 'tr');
  if (sheetMode === 'tr') {
    headEl.className = 'wh blue';
    $('sheetTitle').textContent = 'Egg Trails';
    $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
    list.innerHTML = '<p class="tip">A trail repaints your egg and makes every lift stronger. You keep trails after a rebirth.</p><div class="tgrid">' + TRAILS.map((t, i) => {
      const own = S.trails.includes(i), on = S.trail === i;
      return `<div class="tcard${on ? ' on' : ''}" style="--a:${mix(t.c[1], '#ffffff', 0.12)};--b:${mix(t.c[2], '#2a1a70', 0.45)}"><canvas width="560" height="440" data-a="${i}"></canvas><b class="ol">${t.n}</b><i class="ol" style="color:${shade(RAR[t.r].c, 0.25)}">${RAR[t.r].n}</i>
        <span class="mul">×${t.m} strength</span><button class="tbuy chunk ${on ? 'gray' : own ? 'blue' : 'green'}" data-t="${i}" ${on || (!own && !canTrail(i)) ? 'disabled' : ''}><span class="ol">${on ? 'Equipped' : own ? 'Equip' : fmt(t.cost)}</span></button></div>`;
    }).join('') + '</div>';
    list.querySelectorAll('canvas[data-a]').forEach(c => { const g = c.getContext('2d'); g.scale(2, 2); drawTrailArt(g, 280, 220, +c.dataset.a); });
  } else if (sheetMode === 'up') {
    headEl.className = 'wh green';
    $('sheetTitle').textContent = 'Shop';
    $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
    list.innerHTML = Object.keys(UP).map(k => {
      const l = S.up[k], max = l >= UP[k].max;
      return `<div class="row" style="--a:${ROWCOL[k][0]};--b:${ROWCOL[k][1]}"><span class="upico">${ICONS[k]}</span><div><h3>${UP[k].n}<span>Lv ${l}/${UP[k].max}</span></h3><p>${upDesc(k, l)}</p></div>
        <button class="buy chunk green" data-k="${k}" ${max || !canBuy(k) ? 'disabled' : ''}><span class="ol">${max ? 'MAX' : fmt(UP[k].cost(l))}</span></button></div>`;
    }).join('');
  } else if (sheetMode === 'rb') {
    const r = S.rebirths, need = rebirthReq(), can = S.strength >= need, next = PETS.find(p => p.rb && p.rb > r);
    headEl.className = 'wh red';
    $('sheetTitle').textContent = 'Rebirth';
    $('sheetSub').textContent = `Rebirths: ${r}`;
    list.innerHTML = `<div class="rbinfo">Reach <b>${fmt(need)} strength</b> to rebirth.
        <div class="track"><div class="fill" style="width:${clamp(S.strength / need, 0, 1) * 100}%"></div></div>${fmt(S.strength)} / ${fmt(need)}</div>
      <div class="rbinfo">After rebirth ${r + 1}:<br>💪 Strength per lift <b>×${rbStrMult(r)} → ×${rbStrMult(r + 1)}</b><br>🪙 Coins <b>×${rbCoinMult(r).toFixed(1)} → ×${rbCoinMult(r + 1).toFixed(1)}</b>
        ${next ? `<br>🥚 ${next.rb === r + 1 ? 'Free pet now' : `Free pet at rebirth ${next.rb}`}: <b>${next.n}</b> (+${fmt(next.inc * rbCoinMult(r + 1))}/s)` : ''}</div>
      <div class="rbinfo">Resets: coins, strength, Barbell, Auto lift, Rocket arm, Coin magnet.<br>Keeps: all pets, trails, Pen slots, Lucky eggs, best height.</div>
      <button id="rbGo" class="rbgo chunk ${can ? 'red' : 'gray'}" ${can ? '' : 'disabled'}><span class="ol">${can ? 'REBIRTH!' : 'Keep training'}</span></button>`;
  } else {
    seenDex = S.dex.length;
    headEl.className = 'wh purple';
    $('sheetTitle').textContent = 'Pets';
    $('sheetSub').textContent = `Index ${S.dex.length}/${PETS.length} · team earns ${fmt(INC)}/s`;
    const counts = {}; S.inv.forEach(id => { counts[id] = (counts[id] || 0) + 1; });
    const cell = (id, extra = '') => {
      const p = PETS[id], known = S.dex.includes(id);
      return `<div class="pet"${known ? ` style="--a:${shade(RAR[p.r].c, 0.75)};--b:${shade(RAR[p.r].c, 0.2)}"` : ''}><canvas data-p="${id}" data-sil="${known ? 0 : 1}" width="116" height="116"></canvas>${known
        ? `<b>${p.n}</b><i style="color:${shade(RAR[p.r].c, -0.35)}">${RAR[p.r].n}</i>${extra}${counts[id] > 1 ? `<span class="n">×${counts[id]}</span>` : ''}`
        : `<b class="lock">???</b>${extra}`}</div>`;
    };
    let html = `<h4>In your pen <span>${TEAM.length}/${slots()} slots</span></h4>`;
    html += TEAM.length ? `<div class="grid">${TEAM.map(id => cell(id, `<i>+${fmt(PETS[id].inc * coinMult())}/s</i>`)).join('')}</div>`
      : '<p style="margin:4px;font:700 14px system-ui;color:#3d4260">Throw your egg from the launch pad to hatch your first pet. Your best pets move into the pen automatically.</p>';
    const reach = zoneOf(S.best);
    ZONES.forEach((z, zi) => {
      html += `<h4>${z.n} <span>${zi <= reach ? `${PETS.filter(p => p.z === zi && S.dex.includes(p.id)).length}/${PER_ZONE} found` : `Throw ${fmtM(z.h)} to unlock`}</span></h4>`;
      html += `<div class="grid">${PETS.filter(p => p.z === zi).map(p => cell(p.id)).join('')}</div>`;
    });
    html += `<h4>Rebirth pets <span>${PETS.filter(p => p.rb && S.dex.includes(p.id)).length}/${REBIRTH_PETS.length} · rebirth to unlock</span></h4>`;
    html += `<div class="grid">${PETS.filter(p => p.rb).map(p => cell(p.id, S.dex.includes(p.id) ? '' : `<i>Rebirth ${p.rb}</i>`)).join('')}</div>`;
    if (S.dex.length === PETS.length) html = '<p style="margin:4px;color:#e0302a">You found every pet in the universe! Keep rebirthing to grow even stronger.</p>' + html;
    list.innerHTML = html;
    list.querySelectorAll('canvas[data-p]').forEach(c => drawPet2D(c.getContext('2d'), PETS[+c.dataset.p], 54, 66, 30, { sil: c.dataset.sil === '1' }));
  }
}
// Shop picture: the egg in its skin with the trail streaming behind it.
function drawTrailArt(c, w, h, i) {
  const t = TRAILS[i], ex = w * 0.64, ey = h * 0.4;
  // Backdrop in the trail's colours with a glow, light rays and stars
  const bg = c.createLinearGradient(0, 0, w, h); bg.addColorStop(0, mix(t.c[1], '#10143a', 0.5)); bg.addColorStop(1, mix(t.c[2], '#10143a', 0.72)); c.fillStyle = bg; c.fillRect(0, 0, w, h);
  c.save(); c.translate(ex, ey); c.fillStyle = 'rgba(255,255,255,.07)'; for (let k = 0; k < 10; k++) { c.rotate(Math.PI / 5); c.beginPath(); c.moveTo(0, 0); c.lineTo(-26, 300); c.lineTo(26, 300); c.fill(); } c.restore();
  const gl = c.createRadialGradient(ex, ey, 20, ex, ey, 130); gl.addColorStop(0, 'rgba(255,255,255,.65)'); gl.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = gl; c.fillRect(0, 0, w, h);
  const sr = rngOf(i * 97 + 13); c.fillStyle = '#fff';
  for (let k = 0; k < 9; k++) { const x = sr() * w, y = sr() * h, r = 3 + sr() * 5; c.beginPath(); for (let q = 0; q < 8; q++) { const a = q * Math.PI / 4, l = q % 2 ? r * 0.25 : r; c.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); } c.fill(); }
  c.lineCap = 'round';
  // dark outline under the ribbon
  { const g = c.createLinearGradient(0, h, ex, ey); g.addColorStop(0.12, 'rgba(17,17,17,0)'); g.addColorStop(0.42, '#111'); c.strokeStyle = g; c.lineWidth = 82; c.beginPath(); for (let q = 0; q <= 1.001; q += 0.05) { const o = Math.sin(q * 8 + 1) * 11 * (1 - q); c.lineTo(ex - (1 - q) * w * 0.62 + o * 0.6, ey + (1 - q) * h * 0.62 + o * 0.75); } c.stroke(); }
  for (let k = 0; k < 3; k++) {
    const g = c.createLinearGradient(0, h, ex, ey); g.addColorStop(0.08, t.c[(k + 1) % 3] + '00'); g.addColorStop(0.4, t.c[(k + 1) % 3]);
    c.strokeStyle = g; c.lineWidth = 25;
    c.beginPath();
    for (let q = 0; q <= 1.001; q += 0.05) { const o = (k - 1) * 23 + Math.sin(q * 8 + 1) * 11 * (1 - q); c.lineTo(ex - (1 - q) * w * 0.62 + o * 0.6, ey + (1 - q) * h * 0.62 + o * 0.75); }
    c.stroke();
  }
  c.save(); c.translate(ex, ey); c.rotate(0.55);
  const shell = new Path2D('M0 -76C38 -76 60 -18 60 16C60 50 34 72 0 72C-34 72 -60 50 -60 16C-60 -18 -38 -76 0 -76Z');
  c.save(); c.clip(shell); c.drawImage(skinOf(i), 0, 0, 190, 256, -60, -78, 120, 154);
  const sh = c.createRadialGradient(-20, -26, 8, 0, 0, 90); sh.addColorStop(0, 'rgba(255,255,255,.45)'); sh.addColorStop(0.35, 'rgba(255,255,255,0)'); sh.addColorStop(1, 'rgba(10,5,40,.5)');
  c.fillStyle = sh; c.fillRect(-80, -90, 160, 180);
  c.fillStyle = 'rgba(255,255,255,.8)'; c.beginPath(); c.ellipse(-24, -34, 9, 19, 0.45, 0, 7); c.fill(); c.beginPath(); c.arc(-34, -6, 5, 0, 7); c.fill(); c.restore();
  c.lineWidth = 6; c.strokeStyle = '#111'; c.stroke(shell); c.restore();
}
function refreshBuyButtons() {
  document.querySelectorAll('.tbuy').forEach(b => { const i = +b.dataset.t; b.disabled = i === S.trail || (!S.trails.includes(i) && !canTrail(i)); });
  $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
  document.querySelectorAll('.buy').forEach(b => { b.disabled = S.up[b.dataset.k] >= UP[b.dataset.k].max || !canBuy(b.dataset.k); });
}
function openSheet(mode) { if (T) return; sheetMode = mode; renderSheet(); $('sheet').classList.add('on'); $('closeSheet').focus(); updateHud(); }
function closeSheet() { sheetMode = null; $('sheet').classList.remove('on'); }
function showCard(p, isNew, bonus, oddsText) {
  cardOpen = true;
  $('cardHead').className = 'wh ' + ['blue', 'blue', 'purple', 'orange', 'red', 'green'][p.r];
  $('cardTitle').textContent = isNew ? 'NEW PET!' : 'You hatched!';
  const g = $('cardPet').getContext('2d');
  g.clearRect(0, 0, 300, 300);
  g.fillStyle = RAR[p.r].c + '44';
  for (let i = 0; i < 12; i++) { g.save(); g.translate(150, 160); g.rotate(i * Math.PI / 6); g.fillRect(-13, 0, 26, 160); g.restore(); }
  drawPet2D(g, p, 150, 170, 72);
  $('cardName').textContent = p.n;
  const rar = $('cardRar'); rar.textContent = RAR[p.r].n.toUpperCase(); rar.style.color = RAR[p.r].c;
  $('cardOdds').textContent = oddsText;
  $('cardInc').textContent = `+${fmt(p.inc * coinMult())} coins/s`;
  $('cardSub').textContent = (bonus ? `Index bonus: +${fmt(bonus)} coins! ` : '') +
    (TEAM.includes(p.id) ? `Now in your pen · pets earn ${fmt(INC)}/s` : 'Your pen is full of stronger pets');
  $('cardwrap').classList.add('on');
  $('collect').focus();
}
function collect() {
  if (!cardOpen) return;
  cardOpen = false; $('cardwrap').classList.remove('on'); beamWant = 0;
  if (T) coinFly(12, W / 2, H * 0.6);
  if (showPet) { sparkBurst(showPet.position, 30, RAINBOW, 12, { up: true, size: 0.8, g: 18, sys: pops }); scene.remove(showPet); showPet = null; }
  T = null; setMode(''); followers.forEach(f => { f.hold = false; f.m.visible = true; }); updateButtons(); updateHud();
  if (S.dex.length === PETS.length && !S.done) {
    S.done = true; saveGame();
    showToast(`You found all ${PETS.length} pets! That is every pet in the game. Keep rebirthing to grow even stronger.`, 5000);
  } else if (S.throws === 1) showToast('Your pet lives in the PET PEN and earns coins every second. Spend them on bars, upgrades and trails!', 4200);
}

// ---------- Update ----------
let W = 0, H = 0, time = 0;
const tmpV = new T3.Vector3(), focusV = new T3.Vector3(), camTarget = new T3.Vector3(0, 3, 8), camPos = new T3.Vector3(), eggC = new T3.Vector3(), view = { pitch: 0.38, dist: 17 };
// Height ladder shown during the flight: one stop per place.
const ladStops = ZONES.map((z, i) => { const e = document.createElement('i'); e.className = 'stop'; e.style.bottom = i / (ZONES.length - 1) * 100 + '%'; const b = document.createElement('b'); b.className = 'ol'; b.textContent = z.n; e.appendChild(b); $('ladder').appendChild(e); return e; });
function resize() {
  W = window.innerWidth; H = window.innerHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  camera.fov = fovCur = W / H < 0.75 ? 72 : 60;
  camera.updateProjectionMatrix();
  const ps = H * renderer.getPixelRatio() / (2 * Math.tan(T3.MathUtils.degToRad(camera.fov) / 2));
  sparks.m.uniforms.uScale.value = dust.m.uniforms.uScale.value = pops.m.uniforms.uScale.value = ps;
  $('toast').style.top = $('hud').offsetHeight + 10 + 'px';
}
function update(dt) {
  time += dt;
  if (INC) S.coins += INC * dt;
  if (S.up.auto) {
    autoAcc += S.up.auto * dt;
    if (autoAcc >= 1) {
      const n = Math.floor(autoAcc); autoAcc -= n;
      const g = n * gain() * (onPad(LIFT_PAD, 3.8) ? 2 : 1);
      S.strength += g; S.curls += n;
      if (!T) floatText('+' + fmt(g), hero.position.clone().add(new T3.Vector3(1.5, 6, 0)), '#ffe04a');
    }
    autoPhase += dt * Math.min(S.up.auto, 3) * 0.9;
  }
  if (liftAnim > 0) {
    const was = liftAnim; liftAnim += dt / (JU.mega ? 0.95 : 0.52);
    if (was < 0.8 && liftAnim >= 0.8) { if (JU.mega) megaSlam(); else thud(1); }
    if (liftAnim >= 1) { liftAnim = 0; JU.mega = false; }
  }
  if (JU.dropWait && !sheetMode && !T && !cardOpen) { JU.dropWait = false; JU.drop = 1; liftAnim = 0; applyBar(); noise(0.5, 0.08, 3000, 500, 'bandpass'); }
  if (JU.drop > 0 && (JU.drop -= dt / 0.55) <= 0) { // new bar lands in your hands
    JU.drop = 0; const t = DB[S.up.db], P = hero.position; sfx.mega(); hitStop(0.1); addShake(0.9); squash(-9); punch(-8); glowUp(0.8, 0.6); crackAt(P.x, 0, P.z, 12, t[2]); dustPuff(P, 26, 1.8);
    const b = new T3.Vector3(P.x, 1, P.z); shock(b, t[2], 16, 0.7); shock(b, '#ffffff', 9, 0.4); sparkBurst(b.setY(2.5), 80, [t[2], '#ffffff', '#ffe04a'], 20, { up: true, size: 1, life: 1.2, g: 18, sys: pops }); showBanner(t[0].toUpperCase() + ' BAR!', '#ffe04a', `+${fmt(gain())} per lift`);
  }
  showBar.scale.lerp(tmpV.set(1, 1, 1), damp(7, dt));

  // Movement relative to the camera, blocked during a throw or menu
  let mx = 0, mz = 0, moving = false;
  if (!T && !sheetMode && !cardOpen) {
    mx = joy.x + ((keys.d || keys.arrowright) ? 1 : 0) - ((keys.a || keys.arrowleft) ? 1 : 0);
    mz = joy.y + ((keys.s || keys.arrowdown) ? 1 : 0) - ((keys.w || keys.arrowup) ? 1 : 0);
  }
  const mlen = Math.hypot(mx, mz);
  const ox = hero.position.x, oz = hero.position.z;
  if (mlen > 0.08) {
    autoTarget = null; moving = true;
    const n = Math.min(1, mlen), sy = Math.sin(camState.yaw), cy = Math.cos(camState.yaw);
    // Screen up (-mz) moves away from the camera.
    const wx = (mx * cy + mz * sy) / mlen, wz = (-mx * sy + mz * cy) / mlen;
    hero.position.x += wx * 16 * n * dt; hero.position.z += wz * 16 * n * dt;
    const target = Math.atan2(wx, wz);
    const diff = ((target - facing + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
    facing += diff * damp(14, dt);
  } else if (autoTarget && !T) {
    const dx = autoTarget.x - hero.position.x, dz = autoTarget.z - hero.position.z, d = Math.hypot(dx, dz);
    if (d < 0.6) startAim();
    else { moving = true; hero.position.x += dx / d * Math.min(d, 18 * dt); hero.position.z += dz / d * Math.min(d, 18 * dt); facing = Math.atan2(dx, dz); }
  }
  walkAmt += ((moving ? 1 : 0) - walkAmt) * damp(10, dt);
  walkPh += dt * 11 * walkAmt;
  const r = Math.hypot(hero.position.x, hero.position.z);
  if (r > WORLD_R) { hero.position.x *= WORLD_R / r; hero.position.z *= WORLD_R / r; }
  for (const t of TREES) {
    const dx = hero.position.x - t.x, dz = hero.position.z - t.z, d = Math.hypot(dx, dz), R = t.r + 0.8;
    if (d >= R || d === 0) continue;
    hero.position.x = t.x + dx / d * R; hero.position.z = t.z + dz / d * R;
    if (autoTarget) { // slide around it, on the shorter side
      const side = dx * (autoTarget.z - hero.position.z) - dz * (autoTarget.x - hero.position.x) >= 0 ? 1 : -1;
      hero.position.x -= dz / d * side * 14 * dt; hero.position.z += dx / d * side * 14 * dt;
    }
  }
  // Pen fence: blocks walking, but you can jump over it (auto-walk hops over by itself)
  const P = hero.position, wall = wallDist(P.x, P.z);
  if (autoTarget) { if (wall < 2.4 && P.y === 0) vy = 20; }
  else if (wall < 0.8 && P.y < 1.9 && wallDist(ox, oz) >= 0.8) { if (wallDist(P.x, oz) >= 0.8) P.z = oz; else if (wallDist(ox, P.z) >= 0.8) P.x = ox; else { P.x = ox; P.z = oz; } }
  vy -= 60 * dt; hero.position.y = Math.max(0, hero.position.y + vy * dt); if (hero.position.y === 0) vy = 0;
  const nearShop = Math.hypot(hero.position.x - SHOP.x, hero.position.z - (SHOP.z + 3.8)) < 2.6;
  const nearTrails = Math.hypot(hero.position.x - TRAILSHOP.x, hero.position.z - (TRAILSHOP.z + 5.2)) < 2.6, atShop = nearShop || nearTrails;
  if (atShop && !inShop && !T && !cardOpen && !autoTarget) openSheet(nearShop ? 'up' : 'tr');
  inShop = atShop;
  for (const b of BUYPADS) {
    const on = Math.hypot(hero.position.x - b.x, hero.position.z - b.z) < 2 && hero.position.y < 0.5;
    if (on && !b.inside && !T && !cardOpen && !sheetMode && !autoTarget) {
      const lv = S.up[b.k];
      if (lv >= UP[b.k].max) showToast(b.k === 'db' ? 'You have the best bar!' : 'Your pen is as big as it gets!', 1800);
      else if (canBuy(b.k)) { buy(b.k); if (b.k === 'db') { /* the bar's own landing shows its banner */ } else showBanner('+1 PEN SLOT!', '#8dff6a', `Room for ${slots()} pets`); }
      else { sfx.no(); showToast(`You need ${fmt(UP[b.k].cost(lv) - S.coins)} more coins`, 1800); }
    }
    b.inside = on;
  }
  if (pendingCard && time > pendingCard.at && !T && !cardOpen && !sheetMode) { const c = pendingCard; pendingCard = null; showCard(c.p, c.isNew, 0, `Rebirth ${c.p.rb} reward`); }

  // Avatar pose
  hero.rotation.y = facing;
  const bulk = 1 + Math.min(0.45, lg(S.strength) * 0.045);
  torso.scale.x = 2 * bulk;
  armL.position.x = -(bulk + 0.5); armR.position.x = bulk + 0.5;
  armL.scale.set(bulk, 1, bulk); armR.scale.set(bulk, 1, bulk);
  const swing = Math.sin(walkPh) * 0.8 * walkAmt;
  legL.rotation.x = swing; legR.rotation.x = -swing;
  let l = 0;
  if (liftAnim > 0) { // wind up, explode, shake at the top, slam down
    const t = liftAnim; l = t < 0.12 ? -0.22 * t / 0.12 : t < 0.42 ? -0.22 + 1.22 * (1 + 2.6 * ((t - 0.12) / 0.3 - 1) ** 3 + 1.6 * ((t - 0.12) / 0.3 - 1) ** 2) : t < 0.66 ? 1 + Math.sin(time * 60) * 0.03 : t < 0.8 ? 1 - ((t - 0.66) / 0.14) ** 2 : -0.05;
  }
  if (S.up.auto && !T && !moving) l = Math.max(l, 0.5 - 0.5 * Math.cos(autoPhase * Math.PI * 2));
  JU.arm += (l - JU.arm) * damp(34, dt); l = JU.arm;
  body.rotation.x = walkAmt * 0.13 - l * 0.12; body.position.y = Math.abs(Math.sin(walkPh)) * 0.16 * walkAmt; body.position.x = 0; head.rotation.x = -l * 0.25;
  face.material.map = T ? (T.ph === 'aim' || T.ph === 'raise' ? FACES.push : FACES.wow) : l > 0.3 || JU.drop > 0 ? FACES.push : JU.combo > 8 ? FACES.wow : FACES.smile;
  const raising = !!T && (T.ph === 'aim' || T.ph === 'raise');
  barbell.visible = !T;
  armL.rotation.z = armR.rotation.z = 0;
  let holdA = 0;
  if (raising) { // both hands on the egg: at the chest while aiming, then up over the head
    { const u = clamp(T.t / 0.4, 0, 1); holdA = T.ph === 'raise' ? 1.35 + (u < 0.45 ? -0.75 * Math.sin(u / 0.45 * Math.PI / 2) : -0.75 + 2.45 * ((u - 0.45) / 0.55) ** 0.6) : 1.35 + Math.sin(T.t * 5) * 0.06; }
    if (T.ph === 'aim') body.position.x = rnd(needleAt(T.t) * 0.07);
    armL.rotation.x = armR.rotation.x = -holdA; armL.rotation.z = 0.35; armR.rotation.z = -0.35;
  } else if (T) { // cheer while the egg flies and lands
    const c = LANDED.includes(T.ph) ? 2.6 + Math.sin(time * 9) * 0.3 : 2.95; armL.rotation.x = armR.rotation.x = -c; armL.rotation.z = -0.3; armR.rotation.z = 0.3;
  } else {
    const a = JU.drop > 0 ? 2.2 : l < 0 ? l * 1.2 : Math.max(l * (JU.mega ? 2.95 : 2.05), 0.25 * walkAmt);
    armL.rotation.x = -a - (l < 0.01 ? swing * 0.3 : 0); armR.rotation.x = -a + (l < 0.01 ? swing * 0.3 : 0);
    barbell.rotation.set(0, 0, 0);
    barbell.position.set(0, 4 - 2 * Math.cos(a), 2 * Math.sin(a) + 0.35 + Math.max(0, l) * 0.25);
    if (JU.drop > 0) { const d = JU.drop; barbell.position.y += 26 * d * d; barbell.rotation.set(d * 5, d * 3, 0); }
    else barbell.rotation.z = Math.sin(time * 38) * 0.05 * clamp(l, 0, 1) + swing * 0.06;
  }
  stepPets(dt, moving); stepProps(dt); for (const g of [barbell, showBar]) for (const b of g.children) for (const o of b.userData.spin || []) o.rotation[o.userData.ax || 'x'] += dt * (o.userData.sp || 2);
  showBar.rotation.y += dt * 0.7; showBar.position.y = 4.4 + Math.sin(time * 1.6) * 0.2;

  // Throw sequence
  if (T) {
    T.t += dt * (['up', 'peak', 'down'].includes(T.ph) ? T.fast : 1);
    if (T.ph === 'hatch') { // three hops, each one bigger and closer to the pet's rarity colour
      const n = [0.3, 0.9, 1.45].filter(x => T.t > x).length;
      if (n > T.hop) { T.hop = n; const c = mix('#ffffff', RAR_FX[T.pet.r][0], n / 3); sfx.crack(n); addShake(0.2 + n * 0.12); punch(2 + n * 1.5); glowUp(0.25 * n); shock(tmpV.copy(LAND).setY(0.3), c, 4 + n * 3, 0.45); shock(egg.position, c, 3 + n * 2, 0.4, true); sparkBurst(egg.position, 20 * n, [c, '#ffffff', '#fff6d6'], 9 + n * 4, { size: 0.8 }); debrisBurst(egg.position, 5 * n, [TRAILS[S.trail].c[0], '#fff6d6'], 9, 0.25); beamWant = n * 0.22; hatchBeam.material.color.set(c); hatchRays.material.color.set(c); }
    }
    if (T.t >= phaseLen()) nextPhase();
    if (T && T.ph === 'up') { const p = clamp(T.t / T.d, 0, 1); T.y = 1.9 + (WY(lg(T.h)) - 1.9) * (1 - (1 - p) ** 1.9); T.alt = Math.min(T.h, altAt(T.y)); }
    else if (T && T.ph === 'peak') T.alt = T.h;
    if (T && T.ph === 'up' && T.best0 > 0 && !T.passed && T.alt > T.best0) { // flew past the old record
      T.passed = true; shock(bestRing.position, '#ffe04a', 16, 0.8); sparkBurst(bestRing.position, 80, ['#ffe04a', '#ffffff', ...TRAILS[S.trail].c], 20, { g: 0, drag: 2 });
      tone(1047, 0.25, 'triangle', 0.07); floatText('NEW BEST!', egg.position, '#ffe04a');
    }
    if (T && T.ph === 'down') { const p = clamp(T.t / 1.3, 0, 1); T.y = 1.9 + (WY(lg(T.h)) - 1.9) * (1 - p ** 1.8); T.alt = Math.min(T.h, altAt(T.y)); }
    else if (T && !['up', 'peak'].includes(T.ph)) T.alt = 0;
  }
  if (T && T.ph === 'aim') { // energy pours into the egg while the gauge fills
    const q = needleAt(T.t), tc = TRAILS[S.trail].c; eggC.copy(egg.position);
    for (let i = 0, n = dt * (25 + q * 130); i < n && (n >= 1 || Math.random() < n); i++) { const v = tmpV.randomDirection().multiplyScalar(4 + Math.random() * 3); emit(sparks, { x: eggC.x + v.x, y: Math.max(0.3, eggC.y + v.y), z: eggC.z + v.z, life: 0.45, size: 0.6 + q * 0.6, size1: 0.2, color: q > 0.85 ? RAINBOW[(Math.random() * 6) | 0] : tc[1 + ((Math.random() * 2) | 0)], home: eggC }); }
    JU.bloom = Math.max(JU.bloom, q * 0.35); JU.tick -= dt; if (JU.tick <= 0) { JU.tick = 0.1; sfx.charge(q); if (q > 0.6) { shock(tmpV.copy(LAUNCH).setY(0.95), q > 0.88 ? '#ffe04a' : tc[1], 3 + q * 5, 0.35); if (Math.random() < 0.5) debrisBurst(tmpV.copy(LAUNCH).setY(1), 1, ['#ffd23a', tc[1]], 8, 0.22); } }
  }
  if (T && T.ph === 'down') addShake(0.3 * clamp(T.t / 1.3, 0, 1));
  if (showPet) { const u = showPet.userData; u.t += dt; const e = u.t < 0.6 ? 1 + 2.9 * (u.t / 0.6 - 1) ** 3 + 1.9 * (u.t / 0.6 - 1) ** 2 : 1; showPet.scale.setScalar(Math.max(0.01, e * (T && T.pet.r >= 3 ? 2.7 : 2.3))); showPet.position.y = 0.4 + Math.abs(Math.sin(u.t * 5)) * 0.9; showPet.rotation.y = camState.yaw + (u.t < 0.9 ? (1 - u.t / 0.9) ** 2 * 14 : Math.sin(u.t * 3) * 0.3); u.wings.forEach((w, j) => { w.rotation.z = Math.sin(time * 16) * 0.6 * (j ? -1 : 1); }); }
  if (T && T.ph === 'aim') { // rocket gauge: 200 units tall inside its picture
    const q = needleAt(T.t), y = 212 - q * 200;
    $('fuel').setAttribute('y', y); $('needle').setAttribute('transform', `translate(0 ${y})`);
    $('fire').setAttribute('transform', `translate(50 226) scale(${0.7 + q * 0.4 + Math.sin(time * 40) * 0.05} ${0.35 + q * 0.9 + Math.sin(time * 33) * 0.08})`);
    $('rkstar').setAttribute('fill', q >= 0.9 ? '#ffffff' : '#ffe04a');
  }
  if (T) { let d = (camState.yaw - skyPivot.rotation.y) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; skyPivot.rotation.y += d * damp(5, dt); }
  launchSign.visible = !T; bestRing.visible = !!T && T.best0 > 0 && (T.ph === 'up' || T.ph === 'peak') && !T.passed;
  const flying = !!T && ['up', 'peak', 'down'].includes(T.ph);
  if (flying) {
    const y = T.ph === 'peak' ? WY(lg(T.h)) : T.y;
    const p = T.ph === 'down' ? clamp(T.t / 1.3, 0, 1) : 0;
    egg.position.set(LAUNCH.x + (LAND.x - LAUNCH.x) * p, T.ph === 'up' ? y + 1.8 * (1 - clamp(T.t * 3, 0, 1)) : y, LAUNCH.z + (LAND.z - LAUNCH.z) * p);
    egg.rotation.set(Math.sin(time * 7) * 0.12, egg.rotation.y + dt * (T.ph === 'peak' ? 2 : 7), Math.sin(time * 5) * 0.16);
    egg.scale.setScalar(1.15 + 0.85 * (T.ph === 'up' ? clamp(T.t * 2.5, 0, 1) : 1 - p * p * 0.7));
    const z = zoneOf(T.alt);
    $('altH').textContent = fmtM(T.alt); $('altZ').textContent = ZONES[z].n; $('ladEgg').style.bottom = ladderPos(T.alt) * 100 + '%';
    if (T.zi !== z && T.ph === 'up' && z > 0 && T.t > 0.12) { // burst through into a new place
      const c = [...RAINBOW, '#7af0ff'][z % 7]; sfx.gate(z); punch(-6); glowUp(0.45, 0.35); shock(egg.position, c, 17, 0.6); shock(egg.position, '#ffffff', 9, 0.45); shock(egg.position, c, 11, 0.5, true); sparkBurst(egg.position, 34, [c, '#ffffff', ...TRAILS[S.trail].c], 22, { g: 0, drag: 2, size: 1.1 });
      if (!calm) $('altZ').animate([{ transform: 'scale(2.1) rotate(-5deg)' }, { transform: 'scale(.9)' }, { transform: 'scale(1)' }], { duration: 320, easing: 'ease-out' });
    }
    if (T.zi !== z) { T.zi = z; ladStops.forEach((e, i) => e.classList.toggle('on', i <= z)); }
  } else {
    if (raising) { hero.updateMatrixWorld(true); const r = T.ph === 'raise' ? 2.5 + clamp(T.t / 0.4, 0, 1) * 1.3 : 2.5; tmpV.set(0, 3.9 - r * Math.cos(holdA), r * Math.sin(holdA)); body.localToWorld(tmpV); egg.position.copy(tmpV); egg.rotation.set(0, egg.rotation.y + dt * 1.5, 0); const q = T.ph === 'aim' ? needleAt(T.t) : 0.4; egg.scale.setScalar(1.15 + q * 0.28 + Math.sin(time * 40) * q * 0.03); egg.position.x += rnd(q * 0.05); }
    else if (T && T.ph === 'hatch') { // hop, wobble, swell
      const p = T.t / 2, h = [[0.3, 0.42], [0.9, 0.42], [1.45, 0.42]].reduce((a, [s0, d], i) => { const u = (T.t - s0) / d; return u > 0 && u < 1 ? 4 * u * (1 - u) * (1 + i * 0.6) : a; }, 0), k = 1.35 + T.hop * 0.16 + (T.t > 1.75 ? (T.t - 1.75) * 1.6 : 0);
      egg.position.set(LAND.x, 1.5 + h, LAND.z); egg.rotation.set(0, egg.rotation.y + dt * 2, Math.sin(T.t * 34) * (0.1 + 0.3 * p)); const s0 = h > 0.05 ? 0.12 : -0.08 * Math.sin(T.t * 20); egg.scale.set(k * (1 - s0 * 0.6), k * (1 + s0), k * (1 - s0 * 0.6)); }
    else { egg.position.set(LAUNCH.x, 1.9 + Math.sin(time * 2.5) * 0.15, LAUNCH.z); egg.rotation.set(0, egg.rotation.y + dt, 0); egg.scale.setScalar(1.15); }
    egg.visible = T ? T.ph !== 'card' && T.ph !== 'reveal' : !onPad(LAUNCH, 2.6);
  }
  lpRing.rotation.z += dt * 0.8; beam.material.opacity = 0.12 + Math.sin(time * 3) * 0.05;
  plane.position.x = LAUNCH.x + ((time * 6) % 80) - 40; sat.rotation.y += dt * 0.3; moon.rotation.y += dt * 0.05; galaxy.rotation.y += dt * 0.08;
  for (const w of whales) { w.g.position.y = w.y + Math.sin(time * 0.9 + w.y) * 1.2; w.tail.rotation.x = Math.sin(time * 2 + w.y) * 0.35; w.g.rotation.y = 1.2 + Math.sin(time * 0.25 + w.y) * 0.5; }
  for (const c of comets) { const u = (time * 0.16 + c.i * 0.27) % 1; c.g.position.set(LAUNCH.x + 62 - u * 124, WY(c.L) + 16 - u * 34, -22 - c.i * 5); } for (const b of babyStars) b.rotation.y += dt * 0.9;
  for (const o of [launchSign, liftSign, shopSign, trailSign, barSign.obj]) { o.getWorldPosition(tmpV); o.material.opacity = clamp((tmpV.distanceTo(camera.position) - 9) / 5, 0, 1); } // signs fade when the camera is right next to them
  updateVfx(dt, moving, flying);

  // Camera: third person on the player, or chase the egg while it flies
  if (flying) focusV.copy(egg.position); else focusV.set(hero.position.x, hero.position.y + 3, hero.position.z);
  if (T && T.ph === 'aim' && W / H < 0.75) { focusV.x += Math.cos(camState.yaw) * 1.7; focusV.z -= Math.sin(camState.yaw) * 1.7; } // make room for the rocket gauge on phones
  if (T && LANDED.includes(T.ph)) focusV.set(LAND.x + (hero.position.x - LAND.x) * 0.25, T.ph === 'hatch' ? 3 : 2.8, LAND.z + (hero.position.z - LAND.z) * 0.25);
  if (T && T.ph === 'hatch' && T.t < 0.05) { camTarget.copy(focusV); view.dist = Math.min(view.dist, 16); } // be there for the crash
  camTarget.lerp(focusV, damp(!flying ? 10 : T.ph === 'down' ? 16 + 40 * clamp(T.t / 1.3, 0, 1) : 16, dt));
  // Aim and hatch use a low front view; the flight looks up at the egg.
  const tall = W / H < 0.75, ph = T && T.ph, vp = !T ? camState.pitch : ph === 'up' || ph === 'peak' ? -0.22 : ph === 'down' ? 0.05 : ph === 'hatch' ? 0.17 : ph === 'reveal' || ph === 'card' ? 0.14 : 0.1;
  const vd = !T ? camState.dist : ph === 'down' ? 22 - 7 * clamp(T.t / 1.3, 0, 1) : flying ? 22 : ph === 'hatch' ? 14 - T.hop * 1.3 : ph === 'reveal' || ph === 'card' ? (tall ? 12 : 10) : (tall ? 15 : 12) - (ph === 'aim' ? needleAt(T.t) * 1.6 : 0);
  view.pitch += (vp - view.pitch) * damp(T ? 5 : 16, dt); view.dist += (vd - view.dist) * damp(T ? 5 : 12, dt);
  const pitch = view.pitch, dist = view.dist;
  camPos.set(Math.sin(camState.yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist, Math.cos(camState.yaw) * Math.cos(pitch) * dist).add(camTarget);
  if (!flying) camPos.y = Math.max(1, camPos.y);
  camera.position.copy(camPos); camera.lookAt(camTarget);
  if (shake > 0.01) { camera.position.x += rnd(shake); camera.position.y += rnd(shake); camera.position.z += rnd(shake * 0.5); }
  // Sky colour and stars by height
  const camL = Math.max(0, (camera.position.y - 6) / 42);
  for (const [m, a, b] of LAYERS) m.visible = camL >= a && camL <= b;
  const Ls = ZONES.map(z => lg(z.h)); let zi = 0; while (zi < Ls.length - 1 && camL >= Ls[zi + 1]) zi++;
  const f = zi < Ls.length - 1 ? clamp((camL - Ls[zi]) / (Ls[zi + 1] - Ls[zi]), 0, 1) : 0;
  const skyCol = mix(ZONES[zi].sky, ZONES[Math.min(zi + 1, ZONES.length - 1)].sky, f);
  const deep = clamp((camL - 1.5) / 3, 0, 1), low = mix(shade(skyCol, 0.35), shade(skyCol, 0.06), deep);
  skyU.low.value.set(low); skyU.top.value.set(mix(mix(skyCol, '#0a6cf0', 0.72), skyCol, deep)); skyDome.position.copy(camera.position);
  skyU.t.value = time; skyU.neb.value = clamp((camL - 3.6) / 1.2, 0, 1) * 0.75; skyU.ray.value += ((flying ? 0.13 * (1 - deep * 0.55) : 0.045) - skyU.ray.value) * damp(4, dt); skyU.dir.value.set(-Math.sin(camState.yaw), 0.35, -Math.cos(camState.yaw));
  scene.background.set(low); scene.fog.color.set(low);
  scene.fog.far = camL > 2.5 ? 2500 : 420;
  stars.position.copy(camera.position); stars.material.opacity = clamp((camL - 3.4) / 1.2, 0, 1);
  hemi.intensity = camL > 4 ? 0.8 : 0.95;
  { const f = flying ? egg.position : hero.position, sx = Math.round(f.x), sz = Math.round(f.z), sy = flying ? f.y : 0; sun.position.set(sx + 30, sy + 62, sz + 22); sun.target.position.set(sx, sy, sz); }

  // Numbers roll towards their real value
  for (const [k, v] of [['coins', S.coins], ['str', S.strength]]) { const o = roll[k]; o.v = Math.abs(v - o.v) < Math.max(0.6, v * 0.0005) || o.v === null ? v : o.v + (v - o.v) * damp(9, dt); const t = fmt(o.v); if (t !== o.t) ui[k].textContent = o.t = t; }
  hudT -= dt; if (hudT <= 0) { hudT = 0.2; updateHud(); }
}

// ---------- Glow pass: bright parts bleed light, and big hits streak outwards ----------
const post = { on: true, w: 0, h: 0, tex: null, a: null, b: null, ok: true };
const fsq = new T3.Mesh(new T3.PlaneGeometry(2, 2)); fsq.frustumCulled = false; const fsScene = new T3.Scene(); fsScene.add(fsq); const fsCam = new T3.Camera();
const fsMat = (frag, uniforms, extra) => new T3.ShaderMaterial(Object.assign({ uniforms, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', fragmentShader: 'varying vec2 v; ' + frag }, extra || {}));
const mBright = fsMat('uniform sampler2D t; uniform vec2 px; void main(){ vec3 c = (texture2D(t, v + px * vec2(-1.0, -1.0)).rgb + texture2D(t, v + px * vec2(1.0, -1.0)).rgb + texture2D(t, v + px * vec2(-1.0, 1.0)).rgb + texture2D(t, v + px).rgb) * 0.25; float l = dot(c, vec3(0.35, 0.4, 0.25)); gl_FragColor = vec4(c * smoothstep(0.78, 1.0, l) * (0.35 + 0.65 * smoothstep(0.05, 0.4, max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b)))), 1.0); }', { t: { value: null }, px: { value: new T3.Vector2() } });
const mBlur = fsMat('uniform sampler2D t; uniform vec2 d; void main(){ vec3 c = texture2D(t, v).rgb * 0.227; c += (texture2D(t, v + d * 1.385).rgb + texture2D(t, v - d * 1.385).rgb) * 0.316; c += (texture2D(t, v + d * 3.231).rgb + texture2D(t, v - d * 3.231).rgb) * 0.0703; gl_FragColor = vec4(c, 1.0); }', { t: { value: null }, d: { value: new T3.Vector2() } });
const mMix = fsMat('uniform sampler2D t; uniform float k; uniform float z; void main(){ vec3 c = texture2D(t, v).rgb * k; if (z > 0.01) { vec2 d = (v - 0.5); vec3 s = vec3(0.0); for (int i = 1; i <= 10; i++) s += texture2D(t, v - d * float(i) * 0.05 * z).rgb; c += s * 0.12 * z * smoothstep(0.05, 0.5, length(d)); } gl_FragColor = vec4(c, 1.0); }', { t: { value: null }, k: { value: 0.3 }, z: { value: 0 } }, { blending: T3.CustomBlending, blendSrc: T3.OneFactor, blendDst: T3.OneMinusSrcColorFactor, transparent: true }); // screen blend: never burns out to flat white
const v0 = new T3.Vector2();
function drawFrame() {
  renderer.setRenderTarget(null); renderer.render(scene, camera);
  if (!post.on) return;
  const w = cv.width, h = cv.height;
  if (post.w !== w || post.h !== h) {
    for (const k of ['tex', 'a', 'b']) if (post[k]) post[k].dispose();
    post.w = w; post.h = h; post.tex = new T3.FramebufferTexture(w, h); post.tex.minFilter = post.tex.magFilter = T3.LinearFilter;
    const o = { depthBuffer: false }, q = 5; post.a = new T3.WebGLRenderTarget(Math.ceil(w / q), Math.ceil(h / q), o); post.b = new T3.WebGLRenderTarget(Math.ceil(w / q), Math.ceil(h / q), o);
  }
  const pass = (m, to) => { fsq.material = m; renderer.setRenderTarget(to); renderer.render(fsScene, fsCam); }, A = post.a, B = post.b;
  renderer.copyFramebufferToTexture(v0, post.tex);
  mBright.uniforms.t.value = post.tex; mBright.uniforms.px.value.set(1.25 / w, 1.25 / h); pass(mBright, A);
  for (const r of [1, 2.2]) { mBlur.uniforms.t.value = A.texture; mBlur.uniforms.d.value.set(r / A.width, 0); pass(mBlur, B); mBlur.uniforms.t.value = B.texture; mBlur.uniforms.d.value.set(0, r / A.height); pass(mBlur, A); }
  mMix.uniforms.t.value = A.texture; mMix.uniforms.k.value = 0.2 + JU.bloom * 0.32; mMix.uniforms.z.value = JU.zoom;
  renderer.autoClear = false; pass(mMix, null); renderer.autoClear = true;
}

// ---------- Loop, pause & resume ----------
// Keeps the picture as sharp as the device can manage: lowers the resolution a step when frames are slow.
let slowT = 0, slowN = 0;
const qualityLock = { on: false };
function watchSpeed(dt) {
  if (qualityLock.on || document.hidden) return;
  slowT += dt; slowN++;
  if (slowT < 2) return;
  if (slowT / slowN > 1 / 36 && post.on) { post.on = false; pixelRatio = Math.min(pixelRatio, 1.5); renderer.setPixelRatio(pixelRatio); resize(); } // first drop the glow pass, then resolution
  else if (slowT / slowN > 1 / 36 && pixelRatio > 0.85) { pixelRatio = Math.max(0.85, pixelRatio * 0.8); renderer.setPixelRatio(pixelRatio); resize(); }
  else if (slowT / slowN > 1 / 24 && sun.castShadow) sun.castShadow = false; // last resort on very slow devices
  slowT = slowN = 0;
}
let raf = 0, last = 0, paused = false, ready = false;
function frame(now) {
  raf = requestAnimationFrame(frame);
  const dt = last ? Math.min(0.1, (now - last) / 1000) : 0; last = now;
  if (dt) watchSpeed(dt);
  try { if (dt) stepJuice(dt); update(warpTime(dt)); drawFrame(); } catch (e) { logErr(); throw e; }
}
function pause() {
  if (paused) return;
  paused = true; cancelAnimationFrame(raf); raf = 0;
  clearInterval(saveIv); saveIv = 0; clearTimeout(saveTimer); saveTimer = 0;
  for (const k in keys) keys[k] = false;
  if (loaded) saveGame();
  if (AC) AC.suspend().catch(() => {});
}
function resume() {
  if (!paused) return;
  paused = false; last = 0;
  if (AC && audioOn) AC.resume().catch(() => {});
  if (ready && !raf) { raf = requestAnimationFrame(frame); saveInterval(); }
}
if (YT) {
  ytCall(() => YT.system.onPause(pause));
  ytCall(() => YT.system.onResume(resume));
  ytCall(() => YT.system.onAudioEnabledChange(on => { audioOn = on; if (AC) (on && !paused ? AC.resume() : AC.suspend()).catch(() => {}); }));
}
if (!IN_YT) document.addEventListener('visibilitychange', () => (document.hidden ? pause() : resume()));

// ---------- Buttons ----------
$('lift').addEventListener('click', lift);
$('throw').addEventListener('click', throwPressed);
$('jump').addEventListener('click', jump);
$('openUp').addEventListener('click', () => openSheet('up'));
$('openPets').addEventListener('click', () => openSheet('pets'));
$('closeSheet').addEventListener('click', closeSheet);
$('sheet').addEventListener('click', e => { if (e.target.id === 'sheet') closeSheet(); });
$('sheetList').addEventListener('click', e => { const b = e.target.closest('.buy'); if (b) buy(b.dataset.k); const t = e.target.closest('.tbuy'); if (t) pickTrail(+t.dataset.t); if (e.target.closest('#rbGo')) rebirth(); });
$('tabUp').addEventListener('click', () => openSheet('up'));
$('tabTr').addEventListener('click', () => openSheet('tr'));
$('openRb').addEventListener('click', () => openSheet('rb'));
$('collect').addEventListener('click', collect);
window.addEventListener('resize', resize);

// ---------- Boot ----------
async function boot() {
  resize();
  camera.position.set(0, 9, 25); camera.lookAt(0, 3, 8);
  renderer.render(scene, camera);
  if (YT) ytCall(() => YT.game.firstFrameReady());
  try { await Promise.race([document.fonts.load('40px Lilita'), new Promise(r => setTimeout(r, 1500))]); } catch (e) { /* the fallback font is fine */ }
  for (const f of LABELS) f();
  S = await loadGame();
  for (const p of PETS) if (p.rb && p.rb <= S.rebirths && !S.dex.includes(p.id)) addPet(p); // hand back any rebirth pet an older version lost
  refreshTeam(); applyBar(); applyTrail(); updateHalo();
  followers.forEach(f => { f.pop = 0.99; });
  seenDex = S.dex.length;
  const away = clamp((Date.now() - S.t) / 1000, 0, 7200);
  const earned = away > 60 ? INC * away * 0.5 : 0; // half speed while away, up to 2 hours
  if (earned >= 1) S.coins += earned;
  $('loading').classList.add('off');
  updateHud();
  ready = true;
  if (YT) ytCall(() => YT.game.gameReady());
  if (earned >= 1) showToast(`Welcome back! Your pets earned ${fmt(earned)} coins while you were away.`, 3500);
  else if (S.throws === 0) showToast('Tap LIFT to get stronger (×2 on the yellow pad). Then walk to the LAUNCH PAD and THROW!', 5000);
  if (!paused) { saveInterval(); raf = requestAnimationFrame(frame); }
}
boot();
}
