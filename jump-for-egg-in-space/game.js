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
  { n: 'Low Orbit', h: 2e4, sky: '#123072' },
  { n: 'The Moon', h: 1e5, sky: '#0b1645' },
  { n: 'Red Planet', h: 5e5, sky: '#220e32' },
  { n: 'Ring Giant', h: 2.5e6, sky: '#160c3a' },
  { n: 'Nebula', h: 1.2e7, sky: '#2a0d4a' },
  { n: 'Star Nursery', h: 6e7, sky: '#0d0830' },
  { n: 'Edge of the Universe', h: 3e8, sky: '#04030f' },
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
  slots: { n: 'Pet slots', max: 7, cost: l => 500 * 10 ** l },
  luck: { n: 'Lucky eggs', max: 10, cost: l => 300 * 5 ** l },
  magnet: { n: 'Coin magnet', max: 20, cost: l => 200 * 3.5 ** l },
};
const INV_MAX = 60;

// ---------- State & saving ----------
const KEY = 'jump-for-egg-in-space-save';
const fresh = () => ({ v: 2, rebirths: 0, coins: 0, strength: 0, curls: 0, best: 0, throws: 0, perfect: 0,
  up: { db: 0, auto: 0, arm: 0, slots: 0, luck: 0, magnet: 0 }, inv: [], dex: [], t: Date.now(), done: false });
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
const gain = () => DB[S.up.db][1] * rbStrMult();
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
const cv = $('c');
let renderer;
try { renderer = new T3.WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance' }); }
catch (e) { $('loadmsg').textContent = 'This device cannot show 3D graphics.'; logErr(); throw e; }
renderer.setPixelRatio(Math.min(1.75, window.devicePixelRatio || 1));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T3.PCFSoftShadowMap;
const scene = new T3.Scene();
scene.background = new T3.Color(ZONES[0].sky);
scene.fog = new T3.Fog(ZONES[0].sky, 90, 260);
const camera = new T3.PerspectiveCamera(60, 1, 0.1, 3000);
const hemi = new T3.HemisphereLight(0xffffff, 0x4a7a3a, 2.1); scene.add(hemi);
const sun = new T3.DirectionalLight(0xfff2d6, 2.6);
sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024);
Object.assign(sun.shadow.camera, { left: -35, right: 35, top: 35, bottom: -35, near: 1, far: 160 });
scene.add(sun, sun.target);

const BOXG = new T3.BoxGeometry(1, 1, 1);
const matCache = {};
function mat(col, opts) {
  const key = col + (opts ? JSON.stringify(opts) : '');
  if (!matCache[key]) matCache[key] = new T3.MeshStandardMaterial(Object.assign({ color: col, roughness: 0.62, metalness: 0 }, opts || {}));
  return matCache[key];
}
function block(w, h, d, col, x = 0, y = 0, z = 0, parent) {
  const m = new T3.Mesh(BOXG, typeof col === 'string' ? mat(col) : col);
  m.scale.set(w, h, d); m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true;
  if (parent) parent.add(m);
  return m;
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
const LIFT_PAD = new T3.Vector3(-10, 0, 0), LAUNCH = new T3.Vector3(10, 0, 0), SHOP = new T3.Vector3(0, 0, -15);
const WORLD_R = 58;
// Studded baseplate
const studTex = canvasTex(64, 64, (c) => {
  c.fillStyle = '#4caf3a'; c.fillRect(0, 0, 64, 64);
  c.fillStyle = 'rgba(0,0,0,.18)'; c.beginPath(); c.arc(33, 35, 17, 0, Math.PI * 2); c.fill();
  c.fillStyle = '#5cc449'; c.beginPath(); c.arc(32, 32, 17, 0, Math.PI * 2); c.fill();
  c.fillStyle = 'rgba(255,255,255,.18)'; c.beginPath(); c.arc(27, 27, 7, 0, Math.PI * 2); c.fill();
  c.strokeStyle = 'rgba(0,0,0,.1)'; c.strokeRect(0, 0, 64, 64);
});
studTex.wrapS = studTex.wrapT = T3.RepeatWrapping; studTex.repeat.set(70, 70);
const ground = new T3.Mesh(new T3.PlaneGeometry(280, 280), new T3.MeshStandardMaterial({ map: studTex, roughness: 0.8 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
block(280, 4, 280, '#3f8f31', 0, -2.05, 0, scene).castShadow = false;

// Lift zone
const liftPad = new T3.Mesh(new T3.CylinderGeometry(3.6, 3.6, 0.3, 32), mat('#ffd23a')); liftPad.position.copy(LIFT_PAD).setY(0.15); liftPad.receiveShadow = true; scene.add(liftPad);
const liftSign = label('LIFT ZONE ×2', '#ffe04a', 1); liftSign.position.copy(LIFT_PAD).setY(9.5); scene.add(liftSign);
// Weight rack beside the lift zone
const rack = new T3.Group(); rack.position.set(-16, 0, -2); scene.add(rack);
block(0.5, 5, 0.5, '#3a3f4b', -2, 2.5, 0, rack); block(0.5, 5, 0.5, '#3a3f4b', 2, 2.5, 0, rack); block(5, 0.4, 1.4, '#3a3f4b', 0, 0.2, 0, rack);
const rackPlates = [0, 1, 2].map(i => block(3.6, 0.5, 1.2, DB[0][2], 0, 1.4 + i * 1.3, 0, rack));
// Launch pad
const launchPad = new T3.Group(); launchPad.position.copy(LAUNCH); scene.add(launchPad);
const lpBase = new T3.Mesh(new T3.CylinderGeometry(3.6, 3.9, 0.8, 32), mat('#3a3f4b')); lpBase.position.y = 0.4; lpBase.receiveShadow = true; lpBase.castShadow = true; launchPad.add(lpBase);
const lpRing = new T3.Mesh(new T3.TorusGeometry(3.0, 0.22, 8, 40), mat('#ffd23a', { emissive: '#7a5a00' })); lpRing.rotation.x = Math.PI / 2; lpRing.position.y = 0.85; launchPad.add(lpRing);
const beam = new T3.Mesh(new T3.CylinderGeometry(2.6, 2.6, 18, 24, 1, true), new T3.MeshBasicMaterial({ color: '#ffe04a', transparent: true, opacity: 0.16, side: T3.DoubleSide, depthWrite: false }));
beam.position.y = 9.8; launchPad.add(beam);
const launchSign = label('LAUNCH PAD', '#ffffff', 1); launchSign.position.set(0, 10.5, 0); launchPad.add(launchSign);
// Shop stand
const shop = new T3.Group(); shop.position.copy(SHOP); scene.add(shop);
block(7, 3, 3, '#ffffff', 0, 1.5, 0, shop); block(7.4, 0.4, 3.4, '#2aa52a', 0, 3.1, 0, shop);
block(0.4, 4, 0.4, '#8a5a32', -3.3, 5, 1.2, shop); block(0.4, 4, 0.4, '#8a5a32', 3.3, 5, 1.2, shop);
for (let i = 0; i < 7; i++) block(1, 0.5, 4, i % 2 ? '#ffffff' : '#ff5d3a', -3 + i, 7.1, 0.5, shop);
const shopSign = label('SHOP', '#7cea5c', 1); shopSign.position.set(0, 9.6, 0); shop.add(shopSign);
const shopMat = new T3.Mesh(new T3.CylinderGeometry(2.4, 2.4, 0.2, 24), mat('#2aa52a', { emissive: '#0d3a0d' })); shopMat.position.set(0, 0.1, 3.8); shop.add(shopMat);
// Trees, hills and a fence ring
const TREES = [];
function tree(x, z, sc = 1) {
  const g = new T3.Group(); g.position.set(x, 0, z); g.scale.setScalar(sc); scene.add(g);
  block(1.4, 6, 1.4, '#8a5a32', 0, 3, 0, g);
  block(6, 4, 6, '#3fa34d', 0, 7.5, 0, g); block(4, 3, 4, '#4cbb58', 0, 10.5, 0, g);
  TREES.push({ x, z, r: 1.6 * sc });
}
[[-24, -18, 1.2], [-30, 8, 1], [22, -22, 1.1], [30, 14, 1.3], [-18, 26, 0.9], [14, 28, 1], [-40, -30, 1.4], [42, -8, 1.2], [0, 40, 1.3], [-46, 18, 1.1], [36, 36, 1], [-8, -36, 1.2]].forEach(a => tree(...a));
[[-70, -60, 40, 14, 30, '#6fd35c'], [60, -70, 50, 20, 30, '#78d865'], [80, 30, 30, 12, 50, '#6fd35c'], [-80, 40, 34, 18, 40, '#78d865'], [10, -95, 60, 26, 24, '#6fd35c']].forEach(([x, z, w, h, d, c]) => block(w, h, d, c, x, h / 2, z, scene));
for (let i = 0; i < 48; i++) { const a = i / 48 * Math.PI * 2; block(0.5, 2, 0.5, '#b07a44', Math.cos(a) * (WORLD_R + 1), 1, Math.sin(a) * (WORLD_R + 1), scene); }
const sunBlock = block(10, 10, 10, mat('#ffe35a', { emissive: '#ffcc00', emissiveIntensity: 0.6 }), -60, 90, -150, scene); sunBlock.castShadow = false;

// ---------- Sky layers (placed on a log scale of height) ----------
const WY = L => 6 + 42 * L; // world height for log10(metres + 1)
const sky = new T3.Group(); scene.add(sky);
function cloud(x, L, z, sc) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + x, WY(L), z); g.scale.setScalar(sc);
  block(12, 3, 7, '#ffffff', 0, 0, 0, g); block(7, 3, 5, '#ffffff', -1, 2.5, 0, g); block(5, 2, 4, '#ffffff', 3, 1.8, 1, g);
  g.traverse(o => { o.castShadow = false; }); sky.add(g);
}
[[-14, 1.95, -6, 1], [12, 2.15, -10, 1.3], [-8, 2.45, 8, 0.9], [16, 2.7, 4, 1.1], [-18, 2.85, -14, 1.2], [6, 2.3, 14, 0.8]].forEach(a => cloud(...a));
const plane = new T3.Group(); plane.position.set(LAUNCH.x, WY(2.95), -14); sky.add(plane);
block(10, 1.6, 1.6, '#f2f4f8', 0, 0, 0, plane); block(2.5, 0.3, 9, '#ff5d3a', 0.5, 0, 0, plane); block(1.4, 2.2, 0.3, '#ff5d3a', -4.4, 1.4, 0, plane);
const balloon = new T3.Group(); balloon.position.set(LAUNCH.x - 12, WY(3.65), 6); sky.add(balloon);
{ const b = new T3.Mesh(new T3.IcosahedronGeometry(3, 1), mat('#ffffff', { flatShading: true })); b.position.y = 3; balloon.add(b); block(1.2, 1, 1.2, '#ffc83d', 0, -1.2, 0, balloon); }
const sat = new T3.Group(); sat.position.set(LAUNCH.x + 12, WY(4.35), -6); sky.add(sat);
block(3, 3, 3, '#d0d6e0', 0, 0, 0, sat); block(5, 2, 0.2, '#2f86ff', -4.2, 0, 0, sat); block(5, 2, 0.2, '#2f86ff', 4.2, 0, 0, sat);
function planet(L, x, z, r, col, ring) {
  const g = new T3.Group(); g.position.set(LAUNCH.x + x, WY(L), z); sky.add(g);
  g.add(new T3.Mesh(new T3.IcosahedronGeometry(r, 1), mat(col, { flatShading: true })));
  if (ring) { const rg = new T3.Mesh(new T3.RingGeometry(r * 1.4, r * 2.1, 32), new T3.MeshBasicMaterial({ color: '#e9c98a', side: T3.DoubleSide })); rg.rotation.x = Math.PI / 2.4; g.add(rg); }
  return g;
}
const moon = planet(5.0, -22, -26, 12, '#d7d6e6'); planet(5.7, 22, -30, 10, '#e0603a'); planet(6.4, -20, -34, 11, '#e8c27a', true);
for (const [x, z, r, c] of [[-14, -20, 14, '#ff5ac8'], [10, -26, 18, '#7850ff'], [18, -12, 11, '#50dcff']]) {
  const n = new T3.Mesh(new T3.IcosahedronGeometry(r, 1), new T3.MeshBasicMaterial({ color: c, transparent: true, opacity: 0.22, depthWrite: false }));
  n.position.set(LAUNCH.x + x, WY(7.1), z); sky.add(n);
}
for (let i = 0; i < 10; i++) { const a = i * 0.7, d = 6 + i * 2.2; block(1.4, 1.4, 1.4, mat(i % 2 ? '#fff07a' : '#7af0ff', { emissive: i % 2 ? '#aa9a00' : '#00a0b0' }), LAUNCH.x + Math.cos(a) * d, WY(7.8) + Math.sin(a * 1.7) * 4, -12 + Math.sin(a) * d, sky).castShadow = false; }
const galaxy = (() => {
  const n = 900, pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const arm = i % 2, t = Math.random() * 6, a = t * 1.2 + arm * Math.PI, r = t * 4 + Math.random() * 2;
    pos.set([Math.cos(a) * r, (Math.random() - 0.5) * 1.5, Math.sin(a) * r], i * 3);
    const c = new T3.Color(Math.random() < 0.3 ? '#fff0b4' : '#c8b4ff'); col.set([c.r, c.g, c.b], i * 3);
  }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.BufferAttribute(pos, 3)); g.setAttribute('color', new T3.BufferAttribute(col, 3));
  const p = new T3.Points(g, new T3.PointsMaterial({ size: 0.9, vertexColors: true })); p.position.set(LAUNCH.x, WY(8.5), -22); p.rotation.x = 0.5; sky.add(p);
  return p;
})();
const stars = (() => {
  const n = 700, pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const v = new T3.Vector3().randomDirection().multiplyScalar(180 + Math.random() * 60); pos.set([v.x, v.y, v.z], i * 3); }
  const g = new T3.BufferGeometry(); g.setAttribute('position', new T3.BufferAttribute(pos, 3));
  const p = new T3.Points(g, new T3.PointsMaterial({ size: 1.6, color: '#ffffff', transparent: true, opacity: 0, fog: false, depthWrite: false }));
  scene.add(p); return p;
})();

// ---------- Avatar ----------
const SKIN = '#f5c28b', SHIRT = '#ff6a2b', PANTS = '#384057';
const hero = new T3.Group(); hero.position.set(0, 0, 8); scene.add(hero);
const body = new T3.Group(); hero.add(body);
const torso = block(2, 2, 1, SHIRT, 0, 3, 0, body);
const eggLogo = new T3.Mesh(new T3.SphereGeometry(0.32, 12, 8), mat('#fff6d6')); eggLogo.scale.set(0.8, 1, 0.3); eggLogo.position.set(0, 3.1, 0.52); body.add(eggLogo);
function limb(x, y, col, len = 2) { const p = new T3.Group(); p.position.set(x, y, 0); body.add(p); block(1, len, 1, col, 0, -len / 2, 0, p); return p; }
const legL = limb(-0.5, 2, PANTS), legR = limb(0.5, 2, PANTS);
const armL = limb(-1.5, 3.9, SKIN), armR = limb(1.5, 3.9, SKIN);
block(1.04, 0.7, 1.04, SHIRT, 0, -0.35, 0, armL); block(1.04, 0.7, 1.04, SHIRT, 0, -0.35, 0, armR);
const head = new T3.Group(); head.position.set(0, 4.65, 0); body.add(head);
const headMesh = new T3.Mesh(new T3.CylinderGeometry(0.62, 0.62, 1.2, 20), mat(SKIN)); headMesh.castShadow = true; head.add(headMesh);
block(1.36, 0.38, 1.36, '#5a3418', 0, 0.62, -0.02, head);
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
const barMat = new T3.MeshStandardMaterial({ color: DB[0][2], roughness: 0.5 });
{
  const bar = new T3.Mesh(new T3.CylinderGeometry(0.09, 0.09, 4.6, 8), mat('#555b66', { metalness: 0.5, roughness: 0.4 })); bar.rotation.z = Math.PI / 2; bar.castShadow = true; barbell.add(bar);
  for (const sx of [-1.95, 1.95]) { const pl = new T3.Mesh(new T3.CylinderGeometry(0.62, 0.62, 0.32, 16), barMat); pl.rotation.z = Math.PI / 2; pl.position.x = sx; pl.castShadow = true; barbell.add(pl); }
}
// Egg (low poly)
const eggTex = canvasTex(128, 64, (c) => {
  c.fillStyle = '#fff6d6'; c.fillRect(0, 0, 128, 64);
  for (const [col, x, y] of [['#ff6ac1', 20, 30], ['#4fc3ff', 52, 18], ['#7cea5c', 84, 40], ['#ff6ac1', 108, 22], ['#4fc3ff', 70, 50], ['#7cea5c', 36, 48]]) { c.fillStyle = col; c.fillRect(x - 5, y - 5, 10, 10); }
});
const egg = new T3.Mesh(new T3.SphereGeometry(0.9, 10, 8), new T3.MeshStandardMaterial({ map: eggTex, roughness: 0.5, flatShading: true }));
egg.castShadow = true; scene.add(egg);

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
    const bodyM = new T3.Mesh(BOXG, [m, m, m, m, petFaceMat(p), m]);
    const bs = p.s === 'blob' ? [1.3, 0.95, 1.15] : p.s === 'bot' ? [1.15, 1.1, 1] : [1.2, 1, 1];
    bodyM.scale.set(bs[0], bs[1], bs[2]); bodyM.position.y = bs[1] / 2 + 0.05; bodyM.castShadow = true; inner.add(bodyM);
  }
  if (p.s === 'bunny') { block(0.25, 0.8, 0.2, c, -0.3, 1.45, 0, inner); block(0.25, 0.8, 0.2, c, 0.3, 1.45, 0, inner); }
  if (p.s === 'cat') for (const sx of [-0.38, 0.38]) { const e = new T3.Mesh(new T3.ConeGeometry(0.24, 0.45, 4), m); e.position.set(sx, 1.25, 0); e.rotation.y = Math.PI / 4; e.castShadow = true; inner.add(e); }
  if (p.s === 'bird' || p.s === 'dragon') for (const sx of [-1, 1]) { const w = new T3.Group(); w.position.set(sx * 0.6, 0.75, 0); inner.add(w); block(0.7, 0.15, 0.6, side, sx * 0.35, 0, 0, w); wings.push(w); }
  if (p.s === 'bird') block(0.32, 0.2, 0.3, '#ff9a1f', 0, 0.45, 0.6, inner);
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
let followers = [], followKey = '';
function syncFollowers() {
  const want = TEAM.join(',');
  if (followKey === want) return;
  followKey = want;
  const old = followers.slice();
  followers = TEAM.map(id => {
    const i = old.findIndex(f => f.id === id);
    if (i >= 0) return old.splice(i, 1)[0];
    const m = makePet3D(PETS[id]);
    m.position.set(hero.position.x + (Math.random() - 0.5) * 4, 0, hero.position.z + (Math.random() - 0.5) * 4); scene.add(m);
    m.scale.setScalar(0.01);
    return { id, m, ph: Math.random() * 6, pop: 0 };
  });
  for (const f of old) scene.remove(f.m);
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
const rbBeam = new T3.Mesh(new T3.CylinderGeometry(2.4, 3, 80, 20, 1, true), new T3.MeshBasicMaterial({ map: beamTex, color: '#ffd23a', transparent: true, opacity: 0, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide }));
rbBeam.visible = false; scene.add(rbBeam);
function stepHatchFx(dt) {
  beamLevel += (beamWant - beamLevel) * damp(beamWant > beamLevel ? 6 : 2.5, dt);
  hatchBeam.visible = hatchRays.visible = beamLevel > 0.01;
  hatchBeam.material.opacity = beamLevel * 0.32; hatchBeam.rotation.y += dt;
  const pulse = 1 + Math.sin(time * 6) * 0.06; hatchBeam.scale.set(pulse, 1, pulse);
  hatchRays.material.opacity = beamLevel * 0.9; hatchRays.material.rotation += dt * 0.6;
  if (beamLevel > 0.3 && Math.random() < dt * 40) {
    emit(sparks, { x: LAUNCH.x + rnd(2.5), y: 1 + Math.random() * 2, z: LAUNCH.z + rnd(2.5), vy: 6 + Math.random() * 8, life: 1.4, size: 0.6, size1: 0, color: hatchBeam.material.color.getHexString ? '#' + hatchBeam.material.color.getHexString() : '#fff', drag: 0.5 });
  }
}
// Glows on the world.
const sunGlow = glow('#fff2a0', 70, 0.8); sunGlow.position.copy(sunBlock.position); scene.add(sunGlow);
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
      emit(pops, { x: f.m.position.x, y: f.m.position.y + 1.2, z: f.m.position.z, vx: rnd(3), vy: 8, vz: rnd(3), life: 1.6, size: 0.7, size1: 0.5, color: '#ffc21a', home: heroChest });
    }
  });
}
const heroChest = new T3.Vector3();
function updateVfx(dt, moving, flying) {
  heroChest.set(hero.position.x, hero.position.y + 3, hero.position.z);
  stepAmbient(dt, moving);
  // Egg trail and glow.
  if (flying && T.ph !== 'peak') {
    const n = Math.ceil(dt * 120), cols = T.grade === 2 ? ['#ff5d5d', '#ffb52e', '#ffe04a', '#7cea5c', '#4fc3ff', '#b04aff'] : ['#ffe04a', '#ff8a1f', '#fff4b0'];
    for (let i = 0; i < n; i++) emit(sparks, { x: egg.position.x + rnd(0.4), y: egg.position.y + rnd(0.4), z: egg.position.z + rnd(0.4), vx: rnd(1.5), vy: T.ph === 'up' ? -4 : 4, vz: rnd(1.5), life: 0.7, size: 1.3, size1: 0, color: cols[(Math.random() * cols.length) | 0], drag: 1 });
  }
  eggGlow.position.copy(egg.position); eggGlow.visible = egg.visible;
  eggGlow.scale.setScalar((flying ? 6 : 3.6) + Math.sin(time * 5) * 0.4);
  padGlow.material.opacity = 0.35 + Math.sin(time * 3) * 0.12;
  liftGlow.material.opacity = 0.25 + Math.sin(time * 2.4 + 1) * 0.1;
  const speed = flying ? (T.ph === 'up' ? clamp(1 - T.t / T.d, 0, 1) * 1.2 : T.ph === 'down' ? clamp(T.t / 1.3, 0, 1) : 0) * T.fast : 0;
  stepSpeedLines(dt, flying && T.ph !== 'peak', T && T.ph === 'down' ? -1 : 1, speed);
  $('vignette').style.opacity = String(flying ? 0.5 + speed * 0.5 : 0);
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
function startAim() {
  autoTarget = null;
  T = { ph: 'aim', t: 0 };
  facing = camState.yaw + Math.PI; // face away from the camera so the throw reads clearly
  sfx.aim(); $('meter').classList.add('on'); $('toast').classList.remove('on');
  updateButtons();
}
function needleAt(t) { return 0.5 - 0.5 * Math.cos(t * Math.PI * 1.6); }
function lockAim() {
  const q = needleAt(T.t);
  let mult, grade;
  if (q >= 0.9) { mult = 1.25; grade = 2; showBanner('PERFECT!', '#ffe04a', '+25% height'); S.perfect++; }
  else if (q >= 0.7) { mult = 1.1; grade = 1; showBanner('GREAT!', '#7cea5c', '+10% height'); }
  else { mult = 0.55 + 0.45 * q / 0.7; grade = 0; showBanner('OK', '#ffffff', 'Stop at the top for PERFECT'); }
  $('meter').classList.remove('on');
  const h = Math.max(1, Math.round(predH() * mult * (0.95 + Math.random() * 0.1)));
  T = { ph: 'raise', t: 0, h, z: zoneOf(h), d: 1.6 + 0.4 * lg(h), fast: 1, alt: 0, grade };
  sfx.throw(grade);
  updateButtons();
}
const PHASE_LEN = { raise: 0.4, peak: 1.1, down: 1.3, hatch: 1.4 };
function phaseLen() { return T.ph === 'up' ? T.d : (PHASE_LEN[T.ph] || Infinity); }
function nextPhase() {
  const order = ['raise', 'up', 'peak', 'down', 'hatch', 'card'];
  T.ph = order[order.indexOf(T.ph) + 1]; T.t = 0;
  if (T.ph === 'up') {
    $('alt').style.display = 'block';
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
    sfx.land(); $('alt').style.display = 'none';
    shock(tmpV.copy(LAUNCH).setY(1), '#ffffff', 12, 0.6); dustPuff(LAUNCH, 24, 1.8); debrisBurst(tmpV.copy(LAUNCH).setY(1.5), 16, ['#3a3f4b', '#ffd23a'], 12, 0.35);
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
  const f = followers.find(x => x.id === p.id); if (f) f.m.position.set(LAUNCH.x, 1, LAUNCH.z); // the new pet pops out of the egg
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
function canBuy(k) { const l = S.up[k]; return l < UP[k].max && S.coins >= UP[k].cost(l); }
function buy(k) {
  if (!canBuy(k)) { sfx.no(); return; }
  S.coins -= UP[k].cost(S.up[k]); S.up[k]++;
  refreshTeam(); sfx.buy(); saveGame(); applyBarbellColor();
  sparkBurst(heroChest, 30, ['#7cea5c', '#ffe04a', '#4fc3ff'], 12, { up: true, size: 0.7, g: 18, sys: pops }); shock(tmpV.copy(hero.position).setY(0.3), '#7cea5c', 6, 0.6);
  renderSheet(); updateButtons(); updateHud();
}
function rebirth() {
  if (T || cardOpen || S.strength < rebirthReq()) { sfx.no(); return; }
  S.rebirths++;
  S.coins = 0; S.strength = 0;
  for (const k of ['db', 'auto', 'arm', 'magnet']) S.up[k] = 0;
  closeSheet();
  applyBarbellColor(); refreshTeam();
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
  saveGame();
  if (reward) setTimeout(() => {
    if (cardOpen) return;
    const isNew = addPet(reward); saveGame();
    showCard(reward, isNew, 0, `Rebirth ${reward.rb} reward`);
  }, 1300);
  updateHud();
}
function applyBarbellColor() { barMat.color.set(DB[S.up.db][2]); rackPlates.forEach((p, i) => { p.material = mat(DB[Math.min(i, S.up.db)][2]); }); }

// ---------- UI ----------
const ui = { coins: $('coins'), rate: $('rate'), str: $('str'), best: $('best'), liftsub: $('liftsub'), throwlbl: $('throwlbl'), throwsub: $('throwsub'),
  goaltxt: $('goaltxt'), goalfill: $('goalfill'), upDot: $('upDot'), petDot: $('petDot'), throw: $('throw'), jump: $('jump') };
let sheetMode = null, hudT = 0, seenDex = 0, cardOpen = false;
function updateButtons() {
  const aiming = !!T && T.ph === 'aim', busy = !!T && !aiming, atPad = onPad(LAUNCH);
  ui.throw.disabled = busy || !ready;
  ui.throw.className = 'big chunk ' + (atPad || aiming ? 'orange' : 'gray');
  ui.throwlbl.textContent = aiming ? 'TAP!' : 'THROW!';
  ui.throwsub.textContent = aiming ? 'Stop at the top!' : busy ? 'Egg in flight…' : atPad ? `~${fmtM(predH())}` : 'Go to pad';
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
  ui.upDot.classList.toggle('on', Object.keys(UP).some(canBuy));
  ui.petDot.classList.toggle('on', S.dex.length > seenDex);
  $('rbDot').classList.toggle('on', S.strength >= rebirthReq());
  if (!T) updateButtons();
  if (sheetMode === 'up') refreshBuyButtons();
  if (sheetMode === 'rb' && (S.strength >= rebirthReq()) !== !$('rbGo').disabled) renderSheet();
}
function upDesc(k, l) {
  switch (k) {
    case 'db': return `${DB[l][0]} barbell: +${fmt(DB[l][1])} per lift` + (l < UP.db.max ? ` → ${DB[l + 1][0]}: +${fmt(DB[l + 1][1])}` : '');
    case 'auto': return l ? `${l} free lift${l > 1 ? 's' : ''} every second` : 'Lifts for you, even when you are not tapping';
    case 'arm': return `Throws ×${(1.3 ** l).toFixed(2)} higher` + (l < UP.arm.max ? ` → ×${(1.3 ** (l + 1)).toFixed(2)}` : '');
    case 'slots': return `${3 + l} pets follow you and earn coins`;
    case 'luck': { const w = rarWeights(); return `${((1 - w[0] / w.reduce((a, b) => a + b, 0)) * 100).toFixed(1)}% chance of Rare or better`; }
    case 'magnet': return `Coins ×${(1.25 ** l).toFixed(2)}` + (l < UP.magnet.max ? ` → ×${(1.25 ** (l + 1)).toFixed(2)}` : '');
  }
  return '';
}
function renderSheet() {
  if (!sheetMode) return;
  const list = $('sheetList'), headEl = $('sheetHead');
  if (sheetMode === 'up') {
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
      <div class="rbinfo">Resets: coins, strength, Barbell, Auto lift, Rocket arm, Coin magnet.<br>Keeps: all pets, Pet slots, Lucky eggs, best height.</div>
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
    let html = `<h4>Following you <span>${TEAM.length}/${slots()} slots</span></h4>`;
    html += TEAM.length ? `<div class="grid">${TEAM.map(id => cell(id, `<i>+${fmt(PETS[id].inc * coinMult())}/s</i>`)).join('')}</div>`
      : '<p style="margin:4px;font:700 14px system-ui;color:#3d4260">Throw your egg from the launch pad to hatch your first pet. Your best pets follow you automatically.</p>';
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
function refreshBuyButtons() {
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
    (TEAM.includes(p.id) ? `Now following you · team earns ${fmt(INC)}/s` : 'Your team already has stronger pets');
  $('cardwrap').classList.add('on');
  $('collect').focus();
}
function collect() {
  if (!cardOpen) return;
  cardOpen = false; $('cardwrap').classList.remove('on'); beamWant = 0;
  T = null; updateButtons(); updateHud();
  if (S.dex.length === PETS.length && !S.done) {
    S.done = true; saveGame();
    showToast(`You found all ${PETS.length} pets! That is every pet in the game. Keep rebirthing to grow even stronger.`, 5000);
  } else if (S.throws === 1) showToast('Your pet follows you and earns coins every second. Spend them at the Shop!', 3800);
}

// ---------- Update ----------
let W = 0, H = 0, time = 0;
const tmpV = new T3.Vector3(), focusV = new T3.Vector3(), camTarget = new T3.Vector3(0, 3, 8), camPos = new T3.Vector3();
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
  for (const t of TREES) { const dx = hero.position.x - t.x, dz = hero.position.z - t.z, d = Math.hypot(dx, dz); if (d < t.r + 0.8 && d > 0) { hero.position.x = t.x + dx / d * (t.r + 0.8); hero.position.z = t.z + dz / d * (t.r + 0.8); } }
  vy -= 60 * dt; hero.position.y = Math.max(0, hero.position.y + vy * dt); if (hero.position.y === 0) vy = 0;
  const nearShop = Math.hypot(hero.position.x - SHOP.x, hero.position.z - (SHOP.z + 3.8)) < 2.6;
  if (nearShop && !inShop && !T && !cardOpen) openSheet('up');
  inShop = nearShop;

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
  if (raising) {
    armR.rotation.x = -Math.PI * (T.ph === 'raise' ? 0.95 - T.t / 0.4 * 0.35 : 0.95); armL.rotation.x = 0;
    barbell.position.set(-2.6, 0.62, 0.8); barbell.rotation.set(0, Math.PI / 2, 0);
  } else {
    const a = Math.max(l * 1.9, 0.25 * walkAmt);
    armL.rotation.x = -a - (l < 0.01 ? swing * 0.3 : 0); armR.rotation.x = -a + (l < 0.01 ? swing * 0.3 : 0);
    barbell.rotation.set(0, 0, 0);
    barbell.position.set(0, 3.9 - 2 * Math.cos(a), 2 * Math.sin(a) + 0.2);
  }
  // Pets follow behind the player
  followers.forEach((f, i) => {
    const n = followers.length, row = Math.floor(i / 5), inRow = Math.min(5, n - row * 5), k = i % 5;
    const ang = facing + Math.PI + (k - (inRow - 1) / 2) * 0.55, rad = 4 + row * 2.4;
    const tx = hero.position.x + Math.sin(ang) * rad, tz = hero.position.z + Math.cos(ang) * rad;
    f.m.position.x += (tx - f.m.position.x) * damp(5, dt); f.m.position.z += (tz - f.m.position.z) * damp(5, dt);
    const ud = f.m.userData, hop = moving ? Math.abs(Math.sin(time * 9 + f.ph)) * 0.9 : Math.abs(Math.sin(time * 2.5 + f.ph)) * 0.2;
    f.m.position.y = (ud.flies ? 1.6 + Math.sin(time * 3 + f.ph) * 0.3 : 0) + hop;
    f.m.rotation.y = moving ? facing : Math.atan2(hero.position.x - f.m.position.x, hero.position.z - f.m.position.z);
    if (f.pop < 1) { f.pop = Math.min(1, f.pop + dt * 2.5); const k = f.pop, e = 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2; f.m.scale.setScalar(Math.max(0.01, e)); }
    ud.wings.forEach((w, j) => { w.rotation.z = Math.sin(time * 14 + f.ph) * 0.6 * (j ? -1 : 1); });
  });

  // Throw sequence
  if (T) {
    T.t += dt * (['up', 'peak', 'down'].includes(T.ph) ? T.fast : 1);
    if (T.ph === 'hatch' && Math.floor(T.t * 4) !== Math.floor((T.t - dt) * 4)) sfx.crack();
    if (T.t >= phaseLen()) nextPhase();
    if (T && T.ph === 'up') { const p = clamp(T.t / T.d, 0, 1); T.alt = T.h * (1 - (1 - p) ** 3); }
    else if (T && T.ph === 'peak') T.alt = T.h;
    else if (T && T.ph === 'down') { const p = clamp(T.t / 1.3, 0, 1); T.alt = T.h * (1 - p * p); }
    else if (T) T.alt = 0;
  }
  if (T && T.ph === 'aim') $('needle').style.top = (1 - needleAt(T.t)) * 100 + '%';
  const flying = !!T && ['up', 'peak', 'down'].includes(T.ph);
  if (flying) {
    let y = WY(lg(T.alt));
    if (T.ph === 'down') y = Math.max(1.9, y - 4.1 * clamp(T.t / 1.3, 0, 1) ** 2);
    egg.position.set(LAUNCH.x, y, LAUNCH.z);
    egg.rotation.x += dt * (T.ph === 'peak' ? 2 : 9); egg.rotation.z += dt * 4;
    $('alt').textContent = fmtM(T.alt);
  } else {
    if (raising) { hero.updateMatrixWorld(true); tmpV.set(0, -2.35, 0); armR.localToWorld(tmpV); egg.position.copy(tmpV); egg.rotation.set(0, 0, 0); egg.scale.set(0.75, 0.95, 0.75); }
    else if (T && T.ph === 'hatch') { const p = T.t / 1.4; egg.position.set(LAUNCH.x, 1.9, LAUNCH.z); egg.rotation.set(0, 0, Math.sin(T.t * 30) * 0.3 * p); egg.scale.set(0.9 + p * 0.3, 1.15 + p * 0.3, 0.9 + p * 0.3); }
    else { egg.position.set(LAUNCH.x, 1.9 + Math.sin(time * 2.5) * 0.15, LAUNCH.z); egg.rotation.set(0, egg.rotation.y + dt, 0); egg.scale.set(0.9, 1.15, 0.9); }
    egg.visible = !(T && T.ph === 'card');
  }
  lpRing.rotation.z += dt * 0.8; beam.material.opacity = 0.12 + Math.sin(time * 3) * 0.05;
  plane.position.x = LAUNCH.x + ((time * 6) % 80) - 40; sat.rotation.y += dt * 0.3; moon.rotation.y += dt * 0.05; galaxy.rotation.y += dt * 0.08;
  updateVfx(dt, moving, flying);

  // Camera: third person on the player, or chase the egg while it flies
  if (flying) focusV.copy(egg.position); else focusV.set(hero.position.x, hero.position.y + 3, hero.position.z);
  camTarget.lerp(focusV, damp(flying ? 9 : 10, dt));
  const pitch = flying ? (T.ph === 'down' ? 0.05 : -0.22) : camState.pitch, dist = flying ? 22 : camState.dist;
  camPos.set(Math.sin(camState.yaw) * Math.cos(pitch) * dist, Math.sin(pitch) * dist, Math.cos(camState.yaw) * Math.cos(pitch) * dist).add(camTarget);
  if (!flying) camPos.y = Math.max(1, camPos.y);
  camera.position.copy(camPos); camera.lookAt(camTarget);
  if (shake > 0.01) { camera.position.x += rnd(shake); camera.position.y += rnd(shake); camera.position.z += rnd(shake * 0.5); }
  // Sky colour and stars by height
  const camL = Math.max(0, (camera.position.y - 6) / 42);
  const Ls = ZONES.map(z => lg(z.h)); let zi = 0; while (zi < Ls.length - 1 && camL >= Ls[zi + 1]) zi++;
  const f = zi < Ls.length - 1 ? clamp((camL - Ls[zi]) / (Ls[zi + 1] - Ls[zi]), 0, 1) : 0;
  const skyCol = mix(ZONES[zi].sky, ZONES[Math.min(zi + 1, ZONES.length - 1)].sky, f);
  scene.background.set(skyCol); scene.fog.color.set(skyCol);
  scene.fog.far = camL > 2.5 ? 2500 : 260;
  stars.position.copy(camera.position); stars.material.opacity = clamp((camL - 3.4) / 1.2, 0, 1);
  hemi.intensity = camL > 4 ? 1.5 : 2.1;
  sun.position.set(hero.position.x + 30, 60, hero.position.z + 20); sun.target.position.copy(hero.position);

  hudT -= dt; if (hudT <= 0) { hudT = 0.2; updateHud(); }
}

// ---------- Loop, pause & resume ----------
let raf = 0, last = 0, paused = false, ready = false;
function frame(now) {
  raf = requestAnimationFrame(frame);
  const dt = last ? Math.min(0.1, (now - last) / 1000) : 0; last = now;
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
$('sheetList').addEventListener('click', e => { const b = e.target.closest('.buy'); if (b) buy(b.dataset.k); if (e.target.closest('#rbGo')) rebirth(); });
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
  refreshTeam(); applyBarbellColor(); updateHalo();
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
