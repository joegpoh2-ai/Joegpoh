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
  { n: 'Treetops', h: 30, sky: '#74ccff' },
  { n: 'Cloud Nine', h: 150, sky: '#5ab8f5' },
  { n: 'Jet Stream', h: 800, sky: '#3d98e4' },
  { n: 'Stratosphere', h: 4e3, sky: '#2466c0' },
  { n: 'Low Orbit', h: 2e4, sky: '#1c46b0' },
  { n: 'The Moon', h: 1e5, sky: '#1a2f8c' },
  { n: 'Red Planet', h: 5e5, sky: '#5a1f7a' },
  { n: 'Ring Giant', h: 2.5e6, sky: '#3c2298' },
  { n: 'Nebula', h: 1.2e7, sky: '#6a1fa8' },
  { n: 'Star Nursery', h: 6e7, sky: '#2c1c8a' },
  { n: 'Edge of the Universe', h: 3e8, sky: '#1c1060' },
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
  o.connect(g).connect(AC.destination); o.start(t0); o.stop(t0 + d + 0.02);
}
const sfx = {
  lift: () => tone(300 + Math.random() * 60, 0.09, 'triangle', 0.06, 140),
  jump: () => tone(400, 0.12, 'square', 0.03, 300),
  aim: () => tone(500, 0.08, 'square', 0.03),
  throw: q => { tone(180, 0.7, 'sawtooth', 0.04, 900); if (q === 2) [784, 988, 1319].forEach((f, i) => tone(f, 0.15, 'square', 0.04, 0, i * 0.07)); },
  land: () => tone(220, 0.25, 'square', 0.04, -120),
  crack: () => tone(900, 0.06, 'square', 0.03),
  hatch: r => [523, 659, 784, 1047].slice(0, 2 + Math.min(2, r)).forEach((f, i) => tone(f, 0.25, 'triangle', 0.07, 0, i * 0.09)),
  buy: () => { tone(660, 0.08, 'square', 0.04); tone(990, 0.12, 'square', 0.04, 0, 0.07); },
  no: () => tone(140, 0.15, 'square', 0.04),
};

// ---------- 2D pet pictures (for the Pets list and hatch card) ----------
function poly(c, pts) { c.beginPath(); c.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]); c.closePath(); }
function box2(c, x, y, w, h, d, col, lw = 1) {
  const dx = d * 0.7, dy = d * 0.55;
  c.lineJoin = 'round'; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = lw;
  c.fillStyle = shade(col, 0.28); poly(c, [x, y, x + w, y, x + w + dx, y - dy, x + dx, y - dy]); c.fill(); c.stroke();
  c.fillStyle = shade(col, -0.22); poly(c, [x + w, y, x + w + dx, y - dy, x + w + dx, y + h - dy, x + w, y + h]); c.fill(); c.stroke();
  c.fillStyle = col; c.fillRect(x, y, w, h); c.strokeRect(x, y, w, h);
}
function drawFace(c, p, fx, fy, fw, fh, r) {
  if (p.s === 'bot') {
    c.fillStyle = '#1b1340'; c.fillRect(fx + fw * 0.12, fy + fh * 0.22, fw * 0.76, fh * 0.36);
    c.fillStyle = '#7af0ff'; c.fillRect(fx + fw * 0.25, fy + fh * 0.3, r * 0.22, r * 0.22); c.fillRect(fx + fw * 0.6, fy + fh * 0.3, r * 0.22, r * 0.22);
    return;
  }
  const eyes = p.s === 'alien' ? [0.16, 0.42, 0.68] : [0.24, 0.62];
  for (const ex of eyes) {
    c.fillStyle = '#1b1340'; c.fillRect(fx + fw * ex, fy + fh * 0.26, r * 0.26, r * 0.36);
    c.fillStyle = '#fff'; c.fillRect(fx + fw * ex + r * 0.04, fy + fh * 0.26 + r * 0.04, r * 0.1, r * 0.1);
  }
  c.fillStyle = 'rgba(255,90,120,.45)'; c.fillRect(fx + fw * 0.06, fy + fh * 0.6, r * 0.24, r * 0.14); c.fillRect(fx + fw * 0.8, fy + fh * 0.6, r * 0.24, r * 0.14);
  if (p.s !== 'bird') { c.fillStyle = '#1b1340'; c.fillRect(fx + fw * 0.4, fy + fh * 0.66, r * 0.34, r * 0.1); }
}
function drawPet2D(c, p, x, y, r, opts = {}) {
  const sil = !!opts.sil, col = sil ? '#3b3360' : p.c, side = sil ? '#3b3360' : shade(p.c, -0.12), lw = Math.max(1, r * 0.06);
  const w = r * 1.8, h = r * 1.5, d = r * 0.6, bx = -w / 2 - d * 0.35, by = -h / 2 + d * 0.27;
  c.save(); c.translate(x, y);
  if (!sil && p.r >= 4) {
    const g = c.createRadialGradient(0, 0, r * 0.3, 0, 0, r * 1.6);
    g.addColorStop(0, p.r === 5 ? 'rgba(120,255,230,.7)' : 'rgba(255,60,110,.6)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    c.fillStyle = g; c.fillRect(-r * 1.7, -r * 1.7, r * 3.4, r * 3.4);
  }
  if (p.s === 'bunny') { box2(c, bx + w * 0.12, by - r * 0.95, r * 0.34, r * 0.98, d * 0.5, col, lw); box2(c, bx + w * 0.62, by - r * 0.95, r * 0.34, r * 0.98, d * 0.5, col, lw); }
  if (p.s === 'cat') for (const ex of [bx + w * 0.06, bx + w * 0.7]) { c.fillStyle = col; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = lw; poly(c, [ex, by + 1, ex + r * 0.48, by + 1, ex + r * 0.1, by - r * 0.55]); c.fill(); c.stroke(); }
  if (p.s === 'bird' || p.s === 'dragon') { box2(c, bx - r * 0.5, by + h * 0.2, r * 0.5, r * 0.75, d * 0.4, side, lw); box2(c, bx + w + d * 0.5, by + h * 0.2, r * 0.5, r * 0.75, d * 0.4, side, lw); }
  if (p.s === 'fish') box2(c, bx + w + d * 0.4, by + h * 0.18, r * 0.55, h * 0.64, d * 0.4, side, lw);
  if (p.s === 'alien') for (const ex of [bx + w * 0.2, bx + w * 0.72]) { c.fillStyle = '#222'; c.fillRect(ex, by - r * 0.6, r * 0.1, r * 0.6); box2(c, ex - r * 0.1, by - r * 0.85, r * 0.3, r * 0.3, r * 0.2, sil ? col : '#fff07a', lw); }
  if (p.s === 'bot') { c.fillStyle = '#222'; c.fillRect(bx + w / 2 - r * 0.05, by - r * 0.55, r * 0.1, r * 0.55); box2(c, bx + w / 2 - r * 0.16, by - r * 0.8, r * 0.32, r * 0.3, r * 0.2, sil ? col : '#ff5d3a', lw); }
  if (p.s === 'dragon') for (const ex of [bx + w * 0.12, bx + w * 0.7]) box2(c, ex, by - r * 0.4, r * 0.24, r * 0.42, d * 0.3, sil ? col : '#fff4d6', lw);
  if (p.s === 'star') {
    const st = [];
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rad = i % 2 ? r * 0.55 : r * 1.12; st.push(Math.cos(a) * rad, Math.sin(a) * rad); }
    c.save(); c.translate(d * 0.45, -d * 0.35); c.fillStyle = sil ? col : shade(p.c, -0.3); poly(c, st); c.fill(); c.restore();
    c.fillStyle = col; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = lw; poly(c, st); c.fill(); c.stroke();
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
T3.ShaderChunk.colorspace_fragment += '\n{ vec3 k = gl_FragColor.rgb; float g = dot(k, vec3(0.3, 0.59, 0.11)); k = mix(vec3(g), k, 1.22); gl_FragColor.rgb = clamp(mix(k, k * k * (3.0 - 2.0 * k), 0.18), 0.0, 1.0); }\n';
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
const skyU = { top: { value: new T3.Color('#1c86f5') }, low: { value: new T3.Color('#bdeeff') } };
const skyDome = new T3.Mesh(new T3.SphereGeometry(1000, 32, 20), new T3.ShaderMaterial({ uniforms: skyU, side: T3.BackSide, depthWrite: false, depthTest: false,
  vertexShader: 'varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform vec3 top; uniform vec3 low; varying vec3 vP; void main(){ float h = clamp(normalize(vP).y, 0.0, 1.0); gl_FragColor = vec4(mix(low, top, pow(h, 0.55)), 1.0);\n#include <colorspace_fragment>\n}' }));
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
      g.font = `900 ${px}px "Arial Black", system-ui, sans-serif`; g.lineWidth = px * 0.24; y += px * 0.56;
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
function label(text, color = '#ffffff', scale = 1) {
  const tex = canvasTex(512, 128, (c, w, h) => {
    c.font = '900 64px "Arial Black", system-ui, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.lineJoin = 'round'; c.lineWidth = 16; c.strokeStyle = '#111'; c.strokeText(text, w / 2, h / 2 + 4);
    c.fillStyle = color; c.fillText(text, w / 2, h / 2 + 4);
  });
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
  for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) { c.fillStyle = (i + j) % 2 ? '#4be02c' : '#26ae1c'; c.fillRect(i * 512, j * 512, 512, 512); }
  for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) {
    const x = (i + 0.5) * R, y = (j + 0.5) * R, light = ((i >> 2) + (j >> 2)) % 2;
    c.fillStyle = 'rgba(0,70,0,.2)'; c.beginPath(); c.arc(x + 4, y + 6, 33, 0, 7); c.fill();
    c.fillStyle = light ? '#55e836' : '#2fba24'; c.beginPath(); c.arc(x, y, 32, 0, 7); c.fill();
    c.strokeStyle = 'rgba(235,255,190,.3)'; c.lineWidth = 4; c.beginPath(); c.arc(x, y, 29, Math.PI * 0.95, Math.PI * 1.6); c.stroke();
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
const liftPad = new T3.Mesh(new T3.CylinderGeometry(3.6, 3.6, 0.3, 32), mat('#ffd23a')); liftPad.position.copy(LIFT_PAD).setY(0.15); liftPad.receiveShadow = true; scene.add(liftPad);
const liftSign = label('LIFT ZONE ×2', '#ffe04a', 1); liftSign.position.copy(LIFT_PAD).setY(9.5); scene.add(liftSign);
// Bar stand: shows the next bar you can buy, with a buy pad in front.
const barStand = new T3.Group(); barStand.position.set(-20, 0, -2); scene.add(barStand);
mesh(new T3.CylinderGeometry(2.6, 3, 0.8, 32), '#39406b', 0, 0.4, 0, barStand);
mesh(new T3.TorusGeometry(2.6, 0.14, 8, 40), mat('#7af0ff', { emissive: '#1a8aa0' }), 0, 0.82, 0, barStand).rotation.x = Math.PI / 2;
const showBar = new T3.Group(); showBar.position.y = 3.6; barStand.add(showBar);
const barSign = makeSign(9); barSign.obj.position.y = 7.6; barStand.add(barSign.obj);
// Buy pads: walk on to buy.
const BUYPADS = [];
function buyPad(x, z, k) {
  const g = new T3.Group(); g.position.set(x, 0, z); scene.add(g);
  mesh(new T3.CylinderGeometry(2.1, 2.3, 0.24, 32), '#39406b', 0, 0.12, 0, g);
  const top = mesh(new T3.CylinderGeometry(1.75, 1.75, 0.3, 32), new T3.MeshStandardMaterial({ color: '#8a90a8', roughness: 0.5 }), 0, 0.17, 0, g);
  const sign = makeSign(5); sign.obj.position.y = 2.7; g.add(sign.obj);
  BUYPADS.push({ x, z, k, top, sign, inside: false });
}
buyPad(-19, 6, 'db'); buyPad(8, -17.2, 'slots');
// Launch pad
const launchPad = new T3.Group(); launchPad.position.copy(LAUNCH); scene.add(launchPad);
const lpBase = new T3.Mesh(new T3.CylinderGeometry(3.6, 3.9, 0.8, 32), mat('#3a3f4b')); lpBase.position.y = 0.4; lpBase.receiveShadow = true; lpBase.castShadow = true; launchPad.add(lpBase);
const lpRing = new T3.Mesh(new T3.TorusGeometry(3.0, 0.22, 8, 40), mat('#ffd23a', { emissive: '#7a5a00' })); lpRing.rotation.x = Math.PI / 2; lpRing.position.y = 0.85; launchPad.add(lpRing);
const beam = new T3.Mesh(new T3.CylinderGeometry(2.6, 2.6, 18, 24, 1, true), new T3.MeshBasicMaterial({ color: '#ffe04a', transparent: true, opacity: 0.16, side: T3.DoubleSide, depthWrite: false }));
beam.position.y = 9.8; launchPad.add(beam);
const launchSign = label('LAUNCH PAD', '#ffffff', 1); launchSign.position.set(0, 7, 0); launchPad.add(launchSign);
// Shop stand (upgrades)
const shop = new T3.Group(); shop.position.copy(SHOP); scene.add(shop);
rblock(7, 3, 3, plankMat, 0, 1.5, 0, shop); rblock(7.5, 0.6, 3.5, '#2aa52a', 0, 3.1, 0, shop);
for (const sx of [-3.2, 3.2]) mesh(new T3.CylinderGeometry(0.2, 0.2, 4.4, 12), '#8a5a32', sx, 5, 1.2, shop);
for (let i = 0; i < 7; i++) { const a = rblock(1.08, 0.6, 4.4, i % 2 ? '#ffffff' : '#ff5d3a', -3.1 + i * 1.035, 7.1, 0.5, shop); a.rotation.x = 0.16; }
const shopSign = label('UPGRADES', '#7cea5c', 1); shopSign.position.set(0, 9.4, 0); shop.add(shopSign);
mesh(new T3.CylinderGeometry(2.4, 2.4, 0.2, 32), mat('#2aa52a', { emissive: '#0d3a0d' }), 0, 0.1, 3.8, shop);
// Trail stand: a little observatory with sample eggs on the counter (eggs are added once their skins exist)
const trailShop = new T3.Group(); trailShop.position.copy(TRAILSHOP); scene.add(trailShop);
mesh(new T3.CylinderGeometry(3.7, 3.9, 2.6, 32), '#46508c', 0, 1.3, 0, trailShop);
mesh(new T3.CylinderGeometry(4, 4, 0.4, 32), '#7af0ff', 0, 2.75, 0, trailShop);
for (let i = 0; i < 4; i++) { const a = Math.PI / 4 + i * Math.PI / 2; mesh(new T3.CylinderGeometry(0.2, 0.2, 3.6, 12), '#e9eef6', Math.cos(a) * 3.3, 4.7, Math.sin(a) * 3.3, trailShop); }
mesh(new T3.SphereGeometry(4.1, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2), mat('#ff8ac4', { side: T3.DoubleSide }), 0, 6.4, 0, trailShop);
mesh(new T3.TorusGeometry(4.1, 0.22, 10, 40), '#ffffff', 0, 6.4, 0, trailShop).rotation.x = Math.PI / 2;
const trailSign = label('TRAILS', '#ff9ad5', 1); trailSign.position.set(0, 12, 0); trailShop.add(trailSign);
mesh(new T3.CylinderGeometry(2.4, 2.4, 0.2, 32), mat('#e0559a', { emissive: '#4a1030' }), 0, 0.1, 5.2, trailShop);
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
const TREES = [], LEAF = new T3.IcosahedronGeometry(1, 3);
function tree(x, z, sc = 1) {
  const g = new T3.Group(); g.position.set(x, 0, z); g.scale.setScalar(sc); scene.add(g);
  mesh(new T3.CylinderGeometry(0.6, 0.95, 6, 12), '#a8683a', 0, 3, 0, g);
  for (const [lx, ly, lz, r, c] of [[0, 7.2, 0, 3.3, '#27b83a'], [-2.3, 6.8, 0.6, 2.1, '#1fa535'], [2.2, 7, -0.5, 2.2, '#2cc241'], [0.4, 6.7, 2.2, 1.9, '#23ad38'], [0.2, 9.8, 0, 2.4, '#4fdc4f'], [-1.2, 8.9, 1.4, 1.5, '#43d048']]) mesh(LEAF, c, lx, ly, lz, g).scale.setScalar(r);
  seat(x, z, 9 * sc);
  TREES.push({ x, z, r: 1.6 * sc });
}
[[-24, -18, 1.2], [-30, 8, 1], [22, -22, 1.1], [30, 14, 1.3], [-18, 26, 0.9], [14, 28, 1], [-40, -30, 1.4], [42, -8, 1.2], [0, 40, 1.3], [-46, 18, 1.1], [36, 36, 1], [29, -44, 1.2]].forEach(a => tree(...a));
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
    g.traverse(o => { o.castShadow = o.receiveShadow = false; });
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
// Stepping stones between the places you visit.
for (const [ax, az, bx, bz] of [[0, 5, 0, -20], [-2.6, 0, -6, 0], [2.6, 0, 6, 0], [-2.4, -6, -10, -9.6], [2.4, -6, 10, -8.2]]) { const L = Math.hypot(bx - ax, bz - az), n = Math.round(L / 2.6); for (let i = 0; i <= n; i++) { const m = mesh(new T3.CylinderGeometry(0.72, 0.82, 0.16, 20), '#e6cf9c', ax + (bx - ax) * i / n, 0.05, az + (bz - az) * i / n, scene); m.castShadow = false; m.scale.z = 0.82; } }
seat(SHOP.x, SHOP.z, 12, 7); seat(TRAILSHOP.x, TRAILSHOP.z, 12); seat(LAUNCH.x, LAUNCH.z, 12); seat(-20, -2, 9);
TREES.push({ x: SHOP.x, z: SHOP.z, r: 3 }, { x: TRAILSHOP.x, z: TRAILSHOP.z, r: 3.4 }, { x: -20, z: -2, r: 2.4 });
const sunBlock = mesh(new T3.SphereGeometry(9, 32, 20), new T3.MeshBasicMaterial({ color: '#fff3a0', fog: false }), -120, 130, -260, scene); sunBlock.castShadow = false;

// ---------- Sky layers (placed on a log scale of height) ----------
const starGeo = (() => { const sh = new T3.Shape(); for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 0.5 : 1.05; if (i) sh.lineTo(Math.cos(a) * r, Math.sin(a) * r); else sh.moveTo(Math.cos(a) * r, Math.sin(a) * r); } const g = new T3.ExtrudeGeometry(sh, { depth: 0.4, bevelEnabled: true, bevelSize: 0.08, bevelThickness: 0.08, bevelSegments: 2 }); g.translate(0, 0, -0.2); g.rotateY(Math.PI / 2); return g; })();
const softTex = canvasTex(64, 64, (c) => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, '#fff'); g.addColorStop(0.35, 'rgba(255,255,255,.75)'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); });
// Star sparkle: soft dot with a four-point flare.
const twinkleTex = canvasTex(64, 64, (c) => { const g = c.createRadialGradient(32, 32, 0, 32, 32, 14); g.addColorStop(0, '#fff'); g.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64); c.fillStyle = 'rgba(255,255,255,.9)'; c.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, r = i % 2 ? 3 : 31; c.lineTo(32 + Math.cos(a) * r, 32 + Math.sin(a) * r); } c.fill(); });
const softGlow = (col, size, op) => { const o = new T3.Sprite(new T3.SpriteMaterial({ map: softTex, color: col, transparent: true, opacity: op, depthWrite: false, blending: T3.AdditiveBlending, fog: false })); o.scale.setScalar(size); return o; };
const WY = L => 6 + 42 * L; // world height for log10(metres + 1)
const cloudMat = new T3.MeshStandardMaterial({ color: '#ffffff', roughness: 1, emissive: '#c8dcf0', emissiveIntensity: 0.35 });
// The pivot turns the whole sky so its scenery is always in front of the camera for a launch.
const skyPivot = new T3.Group(); skyPivot.position.copy(LAUNCH); scene.add(skyPivot);
const sky = new T3.Group(); sky.position.copy(LAUNCH).multiplyScalar(-1); skyPivot.add(sky);
// Floating islands and balloons fill the lower sky. Angles keep clear of the camera side.
for (const [a, d, y, sc, col] of [[2.4, 26, 40, 1, '#7cd65c'], [3.7, 30, 52, 1.3, '#8fe06a'], [4.6, 24, 70, 0.9, '#7cd65c'], [1.7, 27, 82, 1.1, '#ffb0d8'], [3.1, 38, 96, 1.7, '#8fe06a'], [4.2, 25, 112, 1, '#ffb0d8'], [2.1, 30, 126, 1.2, '#c0a0ff'], [3.5, 34, 146, 1.4, '#c0a0ff']]) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + Math.sin(a) * d, y, Math.cos(a) * d); g.scale.setScalar(sc); sky.add(g);
  rblock(11, 1.8, 9, col, 0, 0, 0, g); mesh(new T3.ConeGeometry(5, 7, 7), mat('#a87a58', { flatShading: true }), 0, -4.2, 0, g).rotation.x = Math.PI;
  mesh(new T3.CylinderGeometry(0.4, 0.5, 3, 10), '#8a5a32', -2, 2.2, 0, g); mesh(new T3.IcosahedronGeometry(2, 1), shade(col, -0.18), -2, 4.7, 0, g);
  rblock(2.6, 2, 2.4, '#fff6e6', 2.4, 1.8, 0.4, g); mesh(new T3.ConeGeometry(2.1, 1.8, 4), '#ff7a6a', 2.4, 3.6, 0.4, g).rotation.y = Math.PI / 4;
  g.traverse(o => { o.castShadow = false; });
}
for (const [a, d, y, c1] of [[2.8, 20, 60, '#ff7a6a'], [4.9, 26, 90, '#7ad8e8'], [2, 22, 104, '#ffd23a'], [3.9, 22, 132, '#c98bff']]) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + Math.sin(a) * d, y, Math.cos(a) * d); sky.add(g);
  mesh(new T3.SphereGeometry(3, 20, 14), c1, 0, 3, 0, g).scale.y = 1.15; mesh(new T3.TorusGeometry(2.95, 0.3, 8, 28), '#ffffff', 0, 3, 0, g).rotation.x = Math.PI / 2;
  mesh(new T3.CylinderGeometry(0.4, 1.3, 1, 14), '#ffffff', 0, -0.4, 0, g); rblock(1.5, 1.2, 1.5, '#a8703a', 0, -2.2, 0, g);
  g.traverse(o => { o.castShadow = false; });
}
function cloud(x, L, z, sc) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + x, WY(L), z); g.scale.setScalar(sc);
  for (const [x, y, z, r] of [[-4.2, 0, 0, 2.6], [-0.8, 1.2, -0.3, 3.7], [3.2, 0.5, 0.4, 3], [6, -0.4, 0, 1.9], [0.8, -0.5, 1.6, 2.7]]) mesh(new T3.SphereGeometry(r, 18, 12), cloudMat, x, y, z, g).scale.y = 0.78;
  g.traverse(o => { o.castShadow = false; }); sky.add(g);
}
for (const [a, d, y, k] of [[2.5, 190, 62, 3.4], [3.3, 210, 74, 4], [4.1, 185, 58, 3], [1.6, 200, 66, 3.6], [5.2, 200, 70, 3.6], [0.5, 200, 64, 3.6]]) cloud(Math.sin(a) * d, (y - 6) / 42, Math.cos(a) * d, k);
[[-14, 1.95, -6, 1], [12, 2.15, -10, 1.3], [-8, 2.45, 8, 0.9], [16, 2.7, 4, 1.1], [-18, 2.85, -14, 1.2], [6, 2.3, 14, 0.8]].forEach(a => cloud(...a));
const plane = new T3.Group(); plane.position.set(LAUNCH.x, WY(2.95), -14); sky.add(plane);
rblock(10, 1.9, 1.9, '#f2f4f8', 0, 0, 0, plane); rblock(2.5, 0.3, 9, '#ff5d3a', 0.5, 0, 0, plane); block(1.4, 2.2, 0.3, '#ff5d3a', -4.4, 1.4, 0, plane);
const balloon = new T3.Group(); balloon.position.set(LAUNCH.x - 12, WY(3.65), 6); sky.add(balloon);
{ const b = new T3.Mesh(new T3.SphereGeometry(3, 28, 20), mat('#ff6fa8')); b.position.y = 3; balloon.add(b); block(1.2, 1, 1.2, '#ffc83d', 0, -1.2, 0, balloon); }
const sat = new T3.Group(); sat.position.set(LAUNCH.x + 12, WY(4.35), -6); sky.add(sat);
block(3, 3, 3, '#d0d6e0', 0, 0, 0, sat); block(5, 2, 0.2, '#2f86ff', -4.2, 0, 0, sat); block(5, 2, 0.2, '#2f86ff', 4.2, 0, 0, sat);
function planet(L, x, z, r, col, ring) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + x, WY(L), z); sky.add(g);
  const rr = rngOf(Math.round(L * 100)), crater = L < 5.5; // painted surface: craters on the Moon, cloud bands elsewhere
  const tex = canvasTex(512, 256, (c) => {
    c.fillStyle = col; c.fillRect(0, 0, 512, 256);
    if (crater) for (let i = 0; i < 42; i++) { const X = rr() * 512, Y = 30 + rr() * 196, k = 6 + rr() * 20; c.fillStyle = shade(col, -0.2); c.beginPath(); c.arc(X, Y, k, 0, 7); c.fill(); c.fillStyle = shade(col, -0.08); c.beginPath(); c.arc(X + k * 0.15, Y + k * 0.18, k * 0.8, 0, 7); c.fill(); }
    else for (let i = 0; i < 13; i++) { c.strokeStyle = shade(col, [-0.22, 0.3, -0.1, 0.45][i % 4]); c.lineWidth = 5 + rr() * 16; c.beginPath(); const Y = i * 20 + rr() * 8, k = 1 + Math.floor(rr() * 3), A = 3 + rr() * 7; for (let X = 0; X <= 512; X += 8) c.lineTo(X, Y + Math.sin(X / 512 * Math.PI * 2 * k) * A); c.stroke(); }
  });
  const ball = new T3.Mesh(new T3.SphereGeometry(r, 40, 28), new T3.MeshStandardMaterial({ map: tex, roughness: 0.7, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.22 })); ball.rotation.z = 0.3; g.add(ball);
  const halo = softGlow(shade(col, 0.3), r * 3.6, 0.55); g.add(halo);
  if (ring) for (const [a, b, c2, o] of [[1.35, 1.6, '#ffe3a8', 0.95], [1.64, 1.95, '#ffc46b', 0.85], [2, 2.2, '#ff9fc8', 0.7]]) { const rg = new T3.Mesh(new T3.RingGeometry(r * a, r * b, 72), new T3.MeshBasicMaterial({ color: c2, side: T3.DoubleSide, transparent: true, opacity: o })); rg.rotation.x = Math.PI / 2.4; g.add(rg); }
  return g;
}
const moon = planet(5.0, -22, -26, 12, '#e6e4f5'); planet(5.7, 22, -30, 10, '#e0603a'); planet(6.4, -20, -34, 11, '#e8c27a', true);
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
const faceTex = canvasTex(128, 128, (c) => {
  c.fillStyle = '#111'; c.beginPath(); c.ellipse(42, 52, 8, 12, 0, 0, Math.PI * 2); c.fill(); c.beginPath(); c.ellipse(86, 52, 8, 12, 0, 0, Math.PI * 2); c.fill();
  c.lineWidth = 7; c.lineCap = 'round'; c.strokeStyle = '#111'; c.beginPath(); c.arc(64, 70, 24, 0.2 * Math.PI, 0.8 * Math.PI); c.stroke();
});
const face = new T3.Mesh(new T3.PlaneGeometry(1.0, 1.0), new T3.MeshBasicMaterial({ map: faceTex, transparent: true }));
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
const BAR_ENDS = [
  g => { mesh(cylX(0.85, 0.55), '#ff9ad5', 0, 0, 0, g); mesh(ringX(0.62, 0.28), '#ffd0ec', 0.3, 0, 0, g); mesh(ringX(0.62, 0.28), '#ffd0ec', -0.3, 0, 0, g); },
  g => { mesh(new T3.SphereGeometry(0.88, 24, 18), mat('#46b4ff', { roughness: 0.15 }), 0, 0, 0, g); mesh(ringX(0.86, 0.13), '#ffffff', 0, 0, 0, g); },
  g => { [[0.95, 0], [0.75, 0.32], [0.55, 0.6]].forEach(([r, x]) => mesh(cylX(r, 0.28), metal('#5a5d70'), x - 0.15, 0, 0, g)); mesh(ringX(0.6, 0.08), '#ff7a3a', -0.3, 0, 0, g); },
  g => { for (const x of [-0.3, 0.12, 0.54]) mesh(cylX(0.98 - x * 0.2, 0.3, 6), metal('#c3ccd9', 0.22), x, 0, 0, g); for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; mesh(new T3.SphereGeometry(0.1, 8, 6), '#39406b', -0.46, Math.cos(a) * 0.68, Math.sin(a) * 0.68, g); } },
  g => { const m = metal('#ffc42e', 0.18); rblock(0.8, 0.55, 1.7, m, 0, -0.5, 0, g); rblock(0.8, 0.55, 1.4, m, 0, 0.05, 0, g); rblock(0.8, 0.55, 1.0, m, 0, 0.6, 0, g); },
  g => { mesh(new T3.OctahedronGeometry(1.1), mat('#9db4d6', { flatShading: true, metalness: 0.5, roughness: 0.25 }), 0, 0, 0, g); mesh(ringX(0.85, 0.12), metal('#5a7ab0'), 0, 0, 0, g); },
  g => { mesh(new T3.SphereGeometry(0.98, 20, 14), '#cfcbe6', 0, 0, 0, g); for (const [x, y, z, r] of [[0.5, 0.6, 0.45, 0.3], [-0.3, -0.5, 0.72, 0.26], [0.35, -0.3, -0.8, 0.32], [0.1, 0.9, -0.3, 0.22], [0.85, -0.2, 0.3, 0.24]]) mesh(new T3.SphereGeometry(r, 12, 8), '#9a94bd', x, y, z, g); },
  g => { mesh(new T3.IcosahedronGeometry(1, 0), mat('#5e3226', { flatShading: true }), 0, 0, 0, g); const hot = mat('#ff8a2a', { emissive: '#ff5a10', emissiveIntensity: 0.8 }); for (const [x, y, z] of [[0.6, 0.5, 0.4], [-0.4, 0.6, 0.5], [0.2, -0.7, 0.5], [0.5, 0, -0.75], [-0.3, -0.3, -0.8]]) mesh(new T3.OctahedronGeometry(0.34), hot, x, y, z, g); g.add(glow('#ff6a1f', 3, 0.35)); },
  g => { mesh(new T3.SphereGeometry(0.7, 20, 14), mat('#b8fbff', { emissive: '#2ad0ff', emissiveIntensity: 0.8 }), 0, 0, 0, g); mesh(ringX(1, 0.09), '#39406b', 0, 0, 0, g); mesh(ringX(1, 0.09), '#39406b', 0, 0, 0, g).rotation.y = Math.PI / 2; g.add(glow('#4fe8ff', 3.4, 0.5)); },
  g => { mesh(starGeo, mat('#fff07a', { emissive: '#8a7000' }), 0.15, 0, 0, g); mesh(starGeo, mat('#ffb52e', { emissive: '#6a3a00' }), -0.3, 0, 0, g).scale.setScalar(0.7); g.add(glow('#fff07a', 3, 0.35)); },
  g => { mesh(new T3.SphereGeometry(0.78, 22, 16), mat('#ff7ae0', { emissive: '#5a1a70' }), 0, 0, 0, g); const r = mesh(new T3.TorusGeometry(1.15, 0.14, 8, 36), mat('#a98bff', { emissive: '#3a1a80' }), 0, 0, 0, g); r.scale.z = 0.4; r.rotation.x = 1.2; mesh(new T3.SphereGeometry(0.2, 10, 8), '#7af0ff', 0.5, 0.95, 0.3, g); mesh(new T3.SphereGeometry(0.14, 10, 8), '#ffe04a', -0.4, -0.95, 0.4, g); },
  g => { mesh(new T3.SphereGeometry(0.8, 22, 16), new T3.MeshBasicMaterial({ color: '#07040f' }), 0, 0, 0, g); const r = mesh(new T3.RingGeometry(0.95, 1.45, 40), new T3.MeshBasicMaterial({ color: '#ffb35c', side: T3.DoubleSide }), 0, 0, 0, g); r.rotation.x = 1.25; mesh(ringX(0.9, 0.06), new T3.MeshBasicMaterial({ color: '#b06aff' }), 0, 0, 0, g); g.add(glow('#b06aff', 3.6, 0.45)); },
];
const GRIPS = ['#ffffff', '#ffd23a', '#7a4a2a', '#39406b', '#7a2a2a', '#39406b', '#6a648f', '#2a1a1a', '#e9eef6', '#8a5cff', '#39406b', '#ffb35c'];
function makeBar(i) {
  const g = new T3.Group(), t = DB[i];
  mesh(cylX(0.12, 5.2, 14), metal('#8f97a8'), 0, 0, 0, g); mesh(cylX(0.17, 1.5, 14), GRIPS[i], 0, 0, 0, g);
  for (const s of [-1, 1]) { const e = new T3.Group(); e.position.x = s * 2.95; e.scale.x = s < 0 ? -1 : 1; g.add(e); BAR_ENDS[i](e); mesh(cylX(0.24, 0.18, 14), t[2], s * 2, 0, 0, g); }
  return g;
}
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
egg.castShadow = true; scene.add(egg);
[2, 7, 9].forEach((i, k) => { const e = mesh(eggGeo, skinMat(i), (k - 1) * 1.9, 3.75, k === 1 ? 2.9 : 2.3, trailShop); e.scale.setScalar(0.72); });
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
    const tex = canvasTex(64, 64, (c) => { c.fillStyle = p.c; c.fillRect(0, 0, 64, 64); drawFace(c, p, 0, 0, 64, 64, 36); });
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
    const m = makePet3D(PETS[id]), [x, z] = penSpot(), sign = makeSign(3.6);
    m.position.set(x, 0, z); m.scale.setScalar(0.01); scene.add(m);
    sign.obj.position.y = PETS[id].r >= 4 || PETS[id].s === 'bunny' || PETS[id].s === 'bot' ? 2.9 : 2.3; m.add(sign.obj);
    return { id, m, sign, x, z, dir: 0, wait: Math.random() * 3, ph: Math.random() * 6, pop: 0, size: 1.3 + PETS[id].r * 0.12 };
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
function floatText(txt, worldPos, col = '#fff') {
  const v = worldPos.clone().project(camera);
  if (v.z > 1) return;
  const el = document.createElement('div');
  el.className = 'float ol'; el.textContent = txt; el.style.color = col;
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
const RINGS = Array.from({ length: 8 }, () => {
  const m = new T3.Mesh(ringGeo, new T3.MeshBasicMaterial({ color: '#ffffff', transparent: true, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide }));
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
const speedLines = new T3.LineSegments(lineGeo, new T3.LineBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0, blending: T3.AdditiveBlending, depthWrite: false }));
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
  hatchBeam.material.opacity = beamLevel * 0.32; hatchBeam.rotation.y += dt;
  const pulse = 1 + Math.sin(time * 6) * 0.06; hatchBeam.scale.set(pulse, 1, pulse);
  hatchRays.material.opacity = beamLevel * 0.9; hatchRays.material.rotation += dt * 0.6;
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
const addShake = v => { shake = Math.max(shake, v); };
function flashScreen(col = '#ffffff', a = 0.9) {
  const fl = $('flash'); fl.style.background = col; fl.style.transition = 'none'; fl.style.opacity = String(a); void fl.offsetWidth; fl.style.transition = 'opacity .55s'; fl.style.opacity = '0';
}
const RAR_FX = [['#bfe3ff', '#ffffff'], ['#4fa8ff', '#9fd0ff', '#ffffff'], ['#c46bff', '#ff7ae0', '#ffffff'], ['#ffd23a', '#ff9d00', '#fff4b0', '#ffffff'], ['#ff2e63', '#ff9ab0', '#ffe04a', '#ffffff'], ['#12e0b8', '#7af0ff', '#ff7ae0', '#ffe04a', '#ffffff']];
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
  if (wasAir && !air) { dustPuff(hero.position, 12, 0.9); shock(tmpV.copy(hero.position).setY(0.1), '#ffffff', 3, 0.35); }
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
function updateVfx(dt, moving, flying) {
  heroChest.set(hero.position.x, hero.position.y + 3, hero.position.z);
  stepAmbient(dt, moving);
  // Egg trail and glow.
  if (flying && T.ph !== 'peak') {
    const n = Math.ceil(dt * 120), cols = T.grade === 2 ? [...TRAILS[S.trail].c, ...RAINBOW] : TRAILS[S.trail].c;
    for (let i = 0; i < n; i++) emit(sparks, { x: egg.position.x + rnd(0.4), y: egg.position.y + rnd(0.4), z: egg.position.z + rnd(0.4), vx: rnd(1.5), vy: T.ph === 'up' ? -4 : 4, vz: rnd(1.5), life: 0.7, size: 1.3, size1: 0, color: cols[(Math.random() * cols.length) | 0], drag: 1 });
  }
  eggGlow.position.copy(egg.position); eggGlow.visible = egg.visible;
  eggGlow.material.color.set(flying ? TRAILS[S.trail].c[1] : '#ffe7a0');
  eggGlow.scale.setScalar((flying ? 9 : 3.6) + Math.sin(time * 5) * 0.4);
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
  if (Math.abs(camera.fov - fov) > 0.05) { camera.fov += (fov - camera.fov) * damp(6, dt); camera.updateProjectionMatrix(); }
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
function jump() { if (paused || !ready || T || hero.position.y > 0.01) return; vy = 22; sfx.jump(); }
function onTap() { if (T && T.ph === 'aim') lockAim(); else if (T && ['up', 'peak', 'down'].includes(T.ph)) T.fast = 3; }

// ---------- Throw sequence ----------
// Phases: aim (power meter) -> raise -> up -> peak -> down -> hatch -> card
let T = null;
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
  T = { ph: 'raise', t: 0, h, z: zoneOf(h), d: 1.6 + 0.4 * lg(h), fast: 1, alt: 0, grade, best0: T.best0 };
  sfx.throw(grade);
  updateButtons();
}
const PHASE_LEN = { raise: 0.4, peak: 1.1, down: 1.3, hatch: 1.4 };
function phaseLen() { return T.ph === 'up' ? T.d : (PHASE_LEN[T.ph] || Infinity); }
function nextPhase() {
  const order = ['raise', 'up', 'peak', 'down', 'hatch', 'card'];
  T.ph = order[order.indexOf(T.ph) + 1]; T.t = 0;
  if (T.ph === 'up') {
    const base = tmpV.copy(LAUNCH).setY(1);
    shock(base, T.grade === 2 ? '#ffe04a' : '#ff8a1f', 14, 0.7); shock(base, '#ffffff', 8, 0.45);
    debrisBurst(base, 24, ['#3a3f4b', '#ffd23a', '#5cc449'], 16, 0.4); dustPuff(LAUNCH, 18, 1.6);
    sparkBurst(base, T.grade === 2 ? 90 : 40, T.grade === 2 ? ['#ffe04a', '#ffffff', '#ff8a1f'] : ['#ffb52e', '#ffffff'], 16, { up: true });
    addShake(T.grade === 2 ? 0.9 : 0.5); flashScreen('#fff4c0', T.grade === 2 ? 0.6 : 0.3);
  }
  if (T.ph === 'peak') {
    showBanner(ZONES[T.z].n.toUpperCase() + '!', '#ffffff', fmtM(T.h)); tone(880, 0.2, 'triangle', 0.06);
    sparkBurst(egg.position, 70, ['#ffffff', '#ffe04a', '#7af0ff', '#ff7ae0'], 18, { g: 0, drag: 2, size: 1, life: 1.2 });
    shock(egg.position, '#ffffff', 10, 0.7, true);
  }
  if (T.ph === 'hatch') {
    sfx.land(); setMode('busy');
    shock(tmpV.copy(LAND).setY(1), '#ffffff', 12, 0.6); dustPuff(LAND, 24, 1.8); debrisBurst(tmpV.copy(LAND).setY(1.5), 16, ['#3a3f4b', '#ffd23a'], 12, 0.35);
    addShake(0.7);
  }
  if (T.ph === 'card') finishThrow();
}
function finishThrow() {
  const p = rollPet(T.z), oldBest = S.best;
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
  addShake(0.25 + p.r * 0.2);
  const f = followers.find(x => x.id === p.id); if (f) { f.m.position.set(LAND.x, 1, LAND.z); f.hold = true; f.pop = 0; } // the new pet pops out of the egg
  saveGame();
  if (S.best > oldBest && YT) ytCall(() => YT.engagement.sendScore({ value: Math.floor(S.best) }).catch(() => {}));
  const newBest = T.h > oldBest && S.throws > 1;
  showCard(p, isNew, bonus, `${p.r ? `1 in ${fmt(oddsOf(p.r))}` : 'Very common'} · from ${ZONES[p.z].n} (${fmtM(T.h)})${newBest ? ' · new best!' : ''}`);
}

// ---------- Actions ----------
function lift() {
  if (paused || !ready) return;
  if (T) { onTap(); return; }
  const g = gain() * (onPad(LIFT_PAD, 3.8) ? 2 : 1);
  S.strength += g; S.curls++;
  liftAnim = 0.0001;
  sfx.lift();
  floatText('+' + fmt(g), hero.position.clone().add(new T3.Vector3(0, 6.5, 0)));
  const onLift = onPad(LIFT_PAD, 3.8), tier = DB[S.up.db][2];
  tmpV.set(0, 4.5, 1.2); hero.localToWorld(tmpV);
  sparkBurst(tmpV, onLift ? 16 : 9, [tier, '#ffe04a', '#ffffff'], 10, { size: 0.75, life: 0.7, g: 18, sys: pops });
  if (onLift) shock(tmpV.copy(hero.position).setY(0.35), '#ffe04a', 4.5, 0.4);
  saveSoon();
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
function canBuy(k) { const l = S.up[k]; return l < UP[k].max && S.coins >= UP[k].cost(l); }
function buy(k) {
  if (!canBuy(k)) { sfx.no(); return; }
  S.coins -= UP[k].cost(S.up[k]); S.up[k]++;
  refreshTeam(); sfx.buy(); saveGame(); applyBar();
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
  ui.coins.textContent = fmt(S.coins);
  ui.rate.textContent = '+' + fmt(INC) + '/s';
  ui.str.textContent = fmt(S.strength);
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
      return `<div class="tcard${on ? ' on' : ''}"><canvas width="560" height="440" data-a="${i}"></canvas><b class="ol">${t.n}</b><i class="ol" style="color:${shade(RAR[t.r].c, 0.25)}">${RAR[t.r].n}</i>
        <span class="mul">×${t.m} strength</span><button class="tbuy chunk ${on ? 'gray' : own ? 'blue' : 'green'}" data-t="${i}" ${on || (!own && !canTrail(i)) ? 'disabled' : ''}><span class="ol">${on ? 'Equipped' : own ? 'Equip' : fmt(t.cost)}</span></button></div>`;
    }).join('') + '</div>';
    list.querySelectorAll('canvas[data-a]').forEach(c => { const g = c.getContext('2d'); g.scale(2, 2); drawTrailArt(g, 280, 220, +c.dataset.a); });
  } else if (sheetMode === 'up') {
    headEl.className = 'wh green';
    $('sheetTitle').textContent = 'Shop';
    $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
    list.innerHTML = Object.keys(UP).map(k => {
      const l = S.up[k], max = l >= UP[k].max;
      return `<div class="row">${ICONS[k]}<div><h3>${UP[k].n}<span>Lv ${l}/${UP[k].max}</span></h3><p>${upDesc(k, l)}</p></div>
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
      return `<div class="pet"><canvas data-p="${id}" data-sil="${known ? 0 : 1}" width="116" height="116"></canvas>${known
        ? `<b>${p.n}</b><i style="color:${RAR[p.r].c}">${RAR[p.r].n}</i>${extra}${counts[id] > 1 ? `<span class="n">×${counts[id]}</span>` : ''}`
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
  T = null; setMode(''); followers.forEach(f => { f.hold = false; }); updateButtons(); updateHud();
  if (S.dex.length === PETS.length && !S.done) {
    S.done = true; saveGame();
    showToast(`You found all ${PETS.length} pets! That is every pet in the game. Keep rebirthing to grow even stronger.`, 5000);
  } else if (S.throws === 1) showToast('Your pet lives in the PET PEN and earns coins every second. Spend them on bars, upgrades and trails!', 4200);
}

// ---------- Update ----------
let W = 0, H = 0, time = 0;
const tmpV = new T3.Vector3(), focusV = new T3.Vector3(), camTarget = new T3.Vector3(0, 3, 8), camPos = new T3.Vector3(), view = { pitch: 0.38, dist: 17 };
// Height ladder shown during the flight: one stop per place.
const ladStops = ZONES.map((z, i) => { const e = document.createElement('i'); e.className = 'stop'; e.style.bottom = i / (ZONES.length - 1) * 100 + '%'; const b = document.createElement('b'); b.className = 'ol'; b.textContent = z.n; e.appendChild(b); $('ladder').appendChild(e); return e; });
function resize() {
  W = window.innerWidth; H = window.innerHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  camera.fov = W / H < 0.75 ? 72 : 60;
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
  if (liftAnim > 0) { liftAnim += dt / 0.32; if (liftAnim >= 1) liftAnim = 0; }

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
      else if (canBuy(b.k)) { buy(b.k); if (b.k === 'db') showBanner(DB[lv + 1][0].toUpperCase() + ' BAR!', '#ffe04a', `+${fmt(gain())} per lift`); else showBanner('+1 PEN SLOT!', '#8dff6a', `Room for ${slots()} pets`); }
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
  let l = liftAnim > 0 ? Math.sin(liftAnim * Math.PI) : 0;
  if (S.up.auto && !T && !moving) l = Math.max(l, 0.5 - 0.5 * Math.cos(autoPhase * Math.PI * 2));
  const raising = !!T && (T.ph === 'aim' || T.ph === 'raise');
  barbell.visible = !T;
  armL.rotation.z = armR.rotation.z = 0;
  let holdA = 0;
  if (raising) { // both hands on the egg: at the chest while aiming, then up over the head
    holdA = T.ph === 'raise' ? 1.35 + clamp(T.t / 0.4, 0, 1) * 1.7 : 1.35 + Math.sin(T.t * 5) * 0.06;
    armL.rotation.x = armR.rotation.x = -holdA; armL.rotation.z = 0.35; armR.rotation.z = -0.35;
  } else if (T) { // cheer while the egg flies and lands
    const c = T.ph === 'hatch' || T.ph === 'card' ? 2.6 + Math.sin(time * 9) * 0.3 : 2.95; armL.rotation.x = armR.rotation.x = -c; armL.rotation.z = -0.3; armR.rotation.z = 0.3;
  } else {
    const a = Math.max(l * 1.9, 0.25 * walkAmt);
    armL.rotation.x = -a - (l < 0.01 ? swing * 0.3 : 0); armR.rotation.x = -a + (l < 0.01 ? swing * 0.3 : 0);
    barbell.rotation.set(0, 0, 0);
    barbell.position.set(0, 3.9 - 2 * Math.cos(a), 2 * Math.sin(a) + 0.35);
  }
  stepPets(dt, moving);
  showBar.rotation.y += dt * 0.7; showBar.position.y = 3.6 + Math.sin(time * 1.6) * 0.2;

  // Throw sequence
  if (T) {
    T.t += dt * (['up', 'peak', 'down'].includes(T.ph) ? T.fast : 1);
    if (T.ph === 'hatch' && Math.floor(T.t * 4) !== Math.floor((T.t - dt) * 4)) sfx.crack();
    if (T.t >= phaseLen()) nextPhase();
    if (T && T.ph === 'up') { const p = clamp(T.t / T.d, 0, 1); T.alt = T.h * (1 - (1 - p) ** 3); }
    else if (T && T.ph === 'peak') T.alt = T.h;
    if (T && T.ph === 'up' && T.best0 > 0 && !T.passed && T.alt > T.best0) { // flew past the old record
      T.passed = true; shock(bestRing.position, '#ffe04a', 16, 0.8); sparkBurst(bestRing.position, 80, ['#ffe04a', '#ffffff', ...TRAILS[S.trail].c], 20, { g: 0, drag: 2 });
      tone(1047, 0.25, 'triangle', 0.07); floatText('NEW BEST!', egg.position, '#ffe04a');
    }
    if (T && T.ph === 'down') { const p = clamp(T.t / 1.3, 0, 1); T.alt = T.h * (1 - p * p); }
    else if (T && !['up', 'peak'].includes(T.ph)) T.alt = 0;
  }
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
    let y = WY(lg(T.alt));
    if (T.ph === 'down') y = Math.max(1.9, y - 4.1 * clamp(T.t / 1.3, 0, 1) ** 2);
    const p = T.ph === 'down' ? clamp(T.t / 1.3, 0, 1) : 0;
    egg.position.set(LAUNCH.x + (LAND.x - LAUNCH.x) * p, T.ph === 'up' ? y + 1.8 * (1 - clamp(T.t * 3, 0, 1)) : y, LAUNCH.z + (LAND.z - LAUNCH.z) * p);
    egg.rotation.set(Math.sin(time * 7) * 0.12, egg.rotation.y + dt * (T.ph === 'peak' ? 2 : 7), Math.sin(time * 5) * 0.16);
    egg.scale.setScalar(1.15 + 0.85 * (T.ph === 'up' ? clamp(T.t * 2.5, 0, 1) : 1 - p * p * 0.7));
    const z = zoneOf(T.alt);
    $('altH').textContent = fmtM(T.alt); $('altZ').textContent = ZONES[z].n; $('ladEgg').style.bottom = ladderPos(T.alt) * 100 + '%';
    if (T.zi !== z) { T.zi = z; ladStops.forEach((e, i) => e.classList.toggle('on', i <= z)); }
  } else {
    if (raising) { hero.updateMatrixWorld(true); const r = T.ph === 'raise' ? 2.5 + clamp(T.t / 0.4, 0, 1) * 1.3 : 2.5; tmpV.set(0, 3.9 - r * Math.cos(holdA), r * Math.sin(holdA)); body.localToWorld(tmpV); egg.position.copy(tmpV); egg.rotation.set(0, egg.rotation.y + dt * 1.5, 0); egg.scale.setScalar(1.15); }
    else if (T && T.ph === 'hatch') { const p = T.t / 1.4; egg.position.set(LAND.x, 1.9, LAND.z); egg.rotation.set(0, 0, Math.sin(T.t * 30) * 0.3 * p); egg.scale.setScalar(1.3 + p * 0.35); }
    else { egg.position.set(LAUNCH.x, 1.9 + Math.sin(time * 2.5) * 0.15, LAUNCH.z); egg.rotation.set(0, egg.rotation.y + dt, 0); egg.scale.setScalar(1.15); }
    egg.visible = T ? T.ph !== 'card' : !onPad(LAUNCH, 2.6);
  }
  lpRing.rotation.z += dt * 0.8; beam.material.opacity = 0.12 + Math.sin(time * 3) * 0.05;
  plane.position.x = LAUNCH.x + ((time * 6) % 80) - 40; sat.rotation.y += dt * 0.3; moon.rotation.y += dt * 0.05; galaxy.rotation.y += dt * 0.08; for (const b of babyStars) b.rotation.y += dt * 0.9;
  for (const o of [launchSign, liftSign, shopSign, trailSign, barSign.obj]) { o.getWorldPosition(tmpV); o.material.opacity = clamp((tmpV.distanceTo(camera.position) - 9) / 5, 0, 1); } // signs fade when the camera is right next to them
  updateVfx(dt, moving, flying);

  // Camera: third person on the player, or chase the egg while it flies
  if (flying) focusV.copy(egg.position); else focusV.set(hero.position.x, hero.position.y + 3, hero.position.z);
  if (T && T.ph === 'aim' && W / H < 0.75) { focusV.x += Math.cos(camState.yaw) * 1.7; focusV.z -= Math.sin(camState.yaw) * 1.7; } // make room for the rocket gauge on phones
  camTarget.lerp(focusV, damp(flying ? 9 : 10, dt));
  // Aim and hatch use a low front view; the flight looks up at the egg.
  const tall = W / H < 0.75, ph = T && T.ph, vp = !T ? camState.pitch : ph === 'up' || ph === 'peak' ? -0.22 : ph === 'down' ? 0.05 : ph === 'hatch' || ph === 'card' ? 0.2 : 0.1;
  const vd = !T ? camState.dist : flying ? 22 : ph === 'hatch' || ph === 'card' ? 15 : tall ? 15 : 12;
  view.pitch += (vp - view.pitch) * damp(T ? 5 : 16, dt); view.dist += (vd - view.dist) * damp(T ? 5 : 12, dt);
  const pitch = view.pitch, dist = view.dist;
  camPos.set(Math.sin(camState.yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist, Math.cos(camState.yaw) * Math.cos(pitch) * dist).add(camTarget);
  if (!flying) camPos.y = Math.max(1, camPos.y);
  camera.position.copy(camPos); camera.lookAt(camTarget);
  if (shake > 0.01) { camera.position.x += rnd(shake); camera.position.y += rnd(shake); camera.position.z += rnd(shake * 0.5); }
  // Sky colour and stars by height
  const camL = Math.max(0, (camera.position.y - 6) / 42);
  const Ls = ZONES.map(z => lg(z.h)); let zi = 0; while (zi < Ls.length - 1 && camL >= Ls[zi + 1]) zi++;
  const f = zi < Ls.length - 1 ? clamp((camL - Ls[zi]) / (Ls[zi + 1] - Ls[zi]), 0, 1) : 0;
  const skyCol = mix(ZONES[zi].sky, ZONES[Math.min(zi + 1, ZONES.length - 1)].sky, f);
  const deep = clamp((camL - 1.5) / 3, 0, 1), low = mix(shade(skyCol, 0.35), shade(skyCol, 0.06), deep);
  skyU.low.value.set(low); skyU.top.value.set(mix(mix(skyCol, '#0a6cf0', 0.72), skyCol, deep)); skyDome.position.copy(camera.position);
  scene.background.set(low); scene.fog.color.set(low);
  scene.fog.far = camL > 2.5 ? 2500 : 420;
  stars.position.copy(camera.position); stars.material.opacity = clamp((camL - 3.4) / 1.2, 0, 1);
  hemi.intensity = camL > 4 ? 0.8 : 0.95;
  { const f = flying ? egg.position : hero.position, sx = Math.round(f.x), sz = Math.round(f.z), sy = flying ? f.y : 0; sun.position.set(sx + 30, sy + 62, sz + 22); sun.target.position.set(sx, sy, sz); }

  hudT -= dt; if (hudT <= 0) { hudT = 0.2; updateHud(); }
}

// ---------- Loop, pause & resume ----------
// Keeps the picture as sharp as the device can manage: lowers the resolution a step when frames are slow.
let slowT = 0, slowN = 0;
const qualityLock = { on: false };
function watchSpeed(dt) {
  if (qualityLock.on || document.hidden) return;
  slowT += dt; slowN++;
  if (slowT < 2) return;
  if (slowT / slowN > 1 / 36 && pixelRatio > 0.85) { pixelRatio = Math.max(0.85, pixelRatio * 0.8); renderer.setPixelRatio(pixelRatio); resize(); }
  slowT = slowN = 0;
}
let raf = 0, last = 0, paused = false, ready = false;
function frame(now) {
  raf = requestAnimationFrame(frame);
  const dt = last ? Math.min(0.1, (now - last) / 1000) : 0; last = now;
  if (dt) watchSpeed(dt);
  try { update(dt); renderer.render(scene, camera); } catch (e) { logErr(); throw e; }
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
