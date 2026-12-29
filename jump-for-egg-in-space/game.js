// Jump for Egg in Space: lift, time your throw, launch an egg toward space, hatch a pet, earn coins, upgrade, repeat.
// Blocky "simulator" look. Plain JavaScript, no libraries. Works inside YouTube Playables (ytgame SDK) and in any browser.
{
'use strict';

// ---------- Platform ----------
const YT = typeof ytgame !== 'undefined' ? ytgame : null;
const IN_YT = !!(YT && YT.IN_PLAYABLES_ENV);
const $ = id => document.getElementById(id);
const cv = $('c'), cx = cv.getContext('2d');
function ytCall(fn) { try { return fn(); } catch (e) { return undefined; } }
function logWarn() { if (IN_YT) ytCall(() => YT.health.logWarning()); }
function logErr() { if (IN_YT) ytCall(() => YT.health.logError()); }

// ---------- Game data ----------
const ZONES = [
  { n: 'Backyard', h: 0, sky: ['#6fd0ff', '#d4f3ff'] },
  { n: 'Treetops', h: 30, sky: ['#5ec4ff', '#bdeeff'] },
  { n: 'Cloud Nine', h: 150, sky: ['#47aef2', '#a9e1ff'] },
  { n: 'Jet Stream', h: 800, sky: ['#2f8ce0', '#80c8f6'] },
  { n: 'Stratosphere', h: 4e3, sky: ['#1c5bb5', '#5aa2e3'] },
  { n: 'Low Orbit', h: 2e4, sky: ['#0e2766', '#22529f'] },
  { n: 'The Moon', h: 1e5, sky: ['#0a133d', '#19255d'] },
  { n: 'Red Planet', h: 5e5, sky: ['#1a0b2c', '#3d1631'] },
  { n: 'Ring Giant', h: 2.5e6, sky: ['#110a32', '#2c1a53'] },
  { n: 'Nebula', h: 1.2e7, sky: ['#1d0a3c', '#4c1568'] },
  { n: 'Star Nursery', h: 6e7, sky: ['#0a0626', '#2b104f'] },
  { n: 'Edge of the Universe', h: 3e8, sky: ['#03020d', '#150b3e'] },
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
const RAR = [
  { n: 'Common', c: '#9aa3b5', m: 1, w: 70 },
  { n: 'Rare', c: '#2f86ff', m: 3, w: 22 },
  { n: 'Epic', c: '#b04aff', m: 8, w: 6 },
  { n: 'Legendary', c: '#ff9d00', m: 25, w: 2 },
];
const PETS = PET_DATA.flatMap((list, z) => list.map((p, r) => ({ id: z * 4 + r, z, r, n: p[0], s: p[1], c: p[2], inc: 2 * 4 ** z * RAR[r].m })));
const DB = [['Foam', 1, '#ff9ad5'], ['Plastic', 3, '#6fd0ff'], ['Iron', 8, '#6b6b7a'], ['Steel', 20, '#b9c2cf'], ['Gold', 50, '#ffc83d'],
  ['Titanium', 130, '#8fa0b8'], ['Moon Rock', 350, '#c9c6e0'], ['Meteor', 900, '#b0502e'], ['Plasma', 2400, '#4fe8ff'],
  ['Star Metal', 6500, '#fff07a'], ['Nebula', 18000, '#ff7ae0'], ['Black Hole', 50000, '#2a1a4a']];
const ICONS = {
  db: '<svg viewBox="0 0 48 48"><rect x="8" y="21" width="32" height="6" fill="#555" stroke="#111" stroke-width="2"/><rect x="3" y="11" width="9" height="26" fill="#ff5d3a" stroke="#111" stroke-width="3"/><rect x="36" y="11" width="9" height="26" fill="#ff5d3a" stroke="#111" stroke-width="3"/></svg>',
  auto: '<svg viewBox="0 0 48 48"><rect x="8" y="8" width="32" height="32" rx="4" fill="#63c3ff" stroke="#111" stroke-width="3"/><path d="M17 15l16 9-16 9z" fill="#fff" stroke="#111" stroke-width="2.5" stroke-linejoin="round"/></svg>',
  arm: '<svg viewBox="0 0 48 48"><path d="M24 4c8 7 10 17 7 28H17C14 21 16 11 24 4z" fill="#e9eef6" stroke="#111" stroke-width="3"/><rect x="20" y="14" width="8" height="8" fill="#2f86ff" stroke="#111" stroke-width="2"/><path d="M17 32l-6 9 8-3zM31 32l6 9-8-3z" fill="#ff5d3a" stroke="#111" stroke-width="2"/><path d="M20 34h8l-4 10z" fill="#ffc83d"/></svg>',
  slots: '<svg viewBox="0 0 48 48"><rect x="4" y="18" width="40" height="24" fill="#c98a4a" stroke="#111" stroke-width="3"/><path d="M4 26h40M4 34h40" stroke="#111" stroke-width="2"/><rect x="14" y="8" width="20" height="12" fill="#ffb52e" stroke="#111" stroke-width="3"/><rect x="19" y="12" width="3" height="4" fill="#111"/><rect x="26" y="12" width="3" height="4" fill="#111"/></svg>',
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
const INV_MAX = 60;

// ---------- State ----------
const KEY = 'jump-for-egg-in-space-save';
const fresh = () => ({ v: 1, coins: 0, strength: 0, curls: 0, best: 0, throws: 0, perfect: 0,
  up: { db: 0, auto: 0, arm: 0, slots: 0, luck: 0, magnet: 0 }, inv: [], dex: [], t: Date.now(), done: false });
let S = fresh(), TEAM = [], INC = 0;

function parseSave(str) {
  const d = fresh();
  if (!str) return d;
  try {
    const o = JSON.parse(str);
    if (!o || typeof o !== 'object') return d;
    for (const k of ['coins', 'strength', 'curls', 'best', 'throws', 'perfect', 't']) if (Number.isFinite(o[k]) && o[k] >= 0) d[k] = o[k];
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
const gain = () => DB[S.up.db][1];
const armMult = () => 1.3 ** S.up.arm;
const coinMult = () => 1.25 ** S.up.magnet;
const slots = () => 3 + S.up.slots;
const predH = () => Math.max(2, S.strength * 2 * armMult());
function zoneOf(h) { let z = 0; for (let i = 0; i < ZONES.length; i++) if (h >= ZONES[i].h) z = i; return z; }
function refreshTeam() {
  TEAM = [...S.inv].sort((a, b) => PETS[b].inc - PETS[a].inc).slice(0, slots());
  INC = TEAM.reduce((s, id) => s + PETS[id].inc, 0) * coinMult();
}
function rarWeights() { return RAR.map((r, i) => r.w * (1 + 0.3 * S.up.luck) ** i); }
function oddsOf(r) { const w = rarWeights(); return Math.max(1, Math.round(w.reduce((a, b) => a + b, 0) / w[r])); }
function rollPet(z) {
  const w = rarWeights();
  let t = Math.random() * w.reduce((a, b) => a + b, 0);
  for (let i = 0; i < 4; i++) if ((t -= w[i]) < 0) return PETS[z * 4 + i];
  return PETS[z * 4];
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

// ---------- Formatting ----------
const SUF = ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi', 'Sx', 'Sp', 'Oc', 'No', 'Dc'];
function fmt(n) {
  n = Math.floor(n);
  if (n < 1000) return String(n);
  let i = 0;
  while (n >= 1000 && i < SUF.length - 1) { n /= 1000; i++; }
  return (n < 10 ? n.toFixed(2) : n < 100 ? n.toFixed(1) : Math.floor(n)) + SUF[i];
}
const fmtM = h => (h < 1e5 ? Math.round(h).toLocaleString('en-US') : fmt(h)) + ' m';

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
  aim: () => tone(500, 0.08, 'square', 0.03),
  throw: q => { tone(180, 0.7, 'sawtooth', 0.04, 900); if (q === 2) [784, 988, 1319].forEach((f, i) => tone(f, 0.15, 'square', 0.04, 0, i * 0.07)); },
  land: () => tone(220, 0.25, 'square', 0.04, -120),
  crack: () => tone(900, 0.06, 'square', 0.03),
  hatch: r => [523, 659, 784, 1047].slice(0, 2 + Math.min(2, r)).forEach((f, i) => tone(f, 0.25, 'triangle', 0.07, 0, i * 0.09)),
  buy: () => { tone(660, 0.08, 'square', 0.04); tone(990, 0.12, 'square', 0.04, 0, 0.07); },
  no: () => tone(140, 0.15, 'square', 0.04),
};

// ---------- Layout ----------
let W = 0, H = 0, DPR = 1, s = 1, groundY = 0, heroX = 0, padX = 0, PX = 300;
function resize() {
  DPR = Math.min(2, window.devicePixelRatio || 1);
  W = window.innerWidth; H = window.innerHeight;
  cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
  const barH = $('bar').offsetHeight, hudH = $('hud').offsetHeight;
  s = Math.max(0.45, Math.min(1.8, W / 400, (H - barH - hudH - 24) / 190));
  groundY = H - barH - 30 * s - 6;
  heroX = Math.max(96 + 40 * s, W * 0.42);
  padX = Math.min(W - 60 * s, heroX + 120 * s);
  PX = Math.max(160, H * 0.45);
  $('toast').style.top = hudH + 10 + 'px';
}

// ---------- Drawing helpers ----------
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lg = h => Math.log10(Math.max(0, h) + 1);
function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function mix(a, b, t) { const A = hex2rgb(a), B = hex2rgb(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, '0')).join(''); }
function shade(h, t) { return t < 0 ? mix(h, '#000000', -t) : mix(h, '#ffffff', t); }
function poly(c, pts) { c.beginPath(); c.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]); c.closePath(); }
// A block: front face at (x, y, w, h), with a top and right side receding by depth d.
function box(c, x, y, w, h, d, col, lw = 1) {
  const dx = d * 0.7, dy = d * 0.55;
  c.lineJoin = 'round'; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = lw;
  c.fillStyle = shade(col, 0.28); poly(c, [x, y, x + w, y, x + w + dx, y - dy, x + dx, y - dy]); c.fill(); c.stroke();
  c.fillStyle = shade(col, -0.22); poly(c, [x + w, y, x + w + dx, y - dy, x + w + dx, y + h - dy, x + w, y + h]); c.fill(); c.stroke();
  c.fillStyle = col; c.fillRect(x, y, w, h); c.strokeRect(x, y, w, h);
}
// Big outlined text, in the bold simulator style.
function olText(c, txt, x, y, size, fill = '#fff', lw) {
  c.font = `900 ${size}px "Arial Black", "Arial Rounded MT Bold", system-ui, sans-serif`;
  c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
  c.lineWidth = lw || Math.max(3, size * 0.22); c.strokeStyle = '#111'; c.strokeText(txt, x, y);
  c.fillStyle = fill; c.fillText(txt, x, y); c.textBaseline = 'alphabetic';
}

// Blocky pets. opts.sil draws a dark silhouette for pets not found yet.
function drawPet(c, p, x, y, r, t = 0, opts = {}) {
  const sil = !!opts.sil, col = sil ? '#3b3360' : p.c, side = sil ? '#3b3360' : shade(p.c, -0.12), lw = Math.max(1, r * 0.06);
  const w = r * 1.8, h = r * 1.5, d = r * 0.6, bx = -w / 2 - d * 0.35, by = -h / 2 + d * 0.27;
  c.save(); c.translate(x, y);
  const flap = Math.sin(t * 10) * r * 0.12;
  // Parts behind the body
  if (p.s === 'bunny') { box(c, bx + w * 0.12, by - r * 0.95, r * 0.34, r * 0.98, d * 0.5, col, lw); box(c, bx + w * 0.62, by - r * 0.95, r * 0.34, r * 0.98, d * 0.5, col, lw); }
  if (p.s === 'cat') { for (const ex of [bx + w * 0.06, bx + w * 0.7]) { c.fillStyle = col; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = lw; poly(c, [ex, by + 1, ex + r * 0.48, by + 1, ex + r * 0.1, by - r * 0.55]); c.fill(); c.stroke(); } }
  if (p.s === 'bird' || p.s === 'dragon') { box(c, bx - r * 0.5, by + h * 0.2 + flap, r * 0.5, r * 0.75, d * 0.4, side, lw); box(c, bx + w + d * 0.5, by + h * 0.2 - flap, r * 0.5, r * 0.75, d * 0.4, side, lw); }
  if (p.s === 'fish') { box(c, bx + w + d * 0.4, by + h * 0.18, r * 0.55, h * 0.64, d * 0.4, side, lw); box(c, bx + w * 0.35, by - r * 0.35, r * 0.5, r * 0.36, d * 0.4, side, lw); }
  if (p.s === 'alien') { for (const ex of [bx + w * 0.2, bx + w * 0.72]) { c.fillStyle = '#222'; c.fillRect(ex, by - r * 0.6, r * 0.1, r * 0.6); box(c, ex - r * 0.1, by - r * 0.85, r * 0.3, r * 0.3, r * 0.2, sil ? col : '#fff07a', lw); } }
  if (p.s === 'bot') { c.fillStyle = '#222'; c.fillRect(bx + w / 2 - r * 0.05, by - r * 0.55, r * 0.1, r * 0.55); box(c, bx + w / 2 - r * 0.16, by - r * 0.8, r * 0.32, r * 0.3, r * 0.2, sil ? col : '#ff5d3a', lw); }
  if (p.s === 'dragon') { for (const ex of [bx + w * 0.12, bx + w * 0.7]) box(c, ex, by - r * 0.4, r * 0.24, r * 0.42, d * 0.3, sil ? col : '#fff4d6', lw); }
  // Body
  if (p.s === 'star') {
    const st = [];
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rad = i % 2 ? r * 0.55 : r * 1.12; st.push(Math.cos(a) * rad, Math.sin(a) * rad); }
    c.save(); c.translate(d * 0.45, -d * 0.35); c.fillStyle = sil ? col : shade(p.c, -0.3); poly(c, st); c.fill(); c.restore();
    c.fillStyle = col; c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = lw; poly(c, st); c.fill(); c.stroke();
  } else box(c, bx, by, w, h, d, col, lw);
  if (sil) { c.restore(); return; }
  // Face on the front of the block
  const fx = p.s === 'star' ? -r * 0.9 : bx, fy = p.s === 'star' ? -r * 0.75 : by, fw = p.s === 'star' ? r * 1.8 : w;
  if (p.s === 'bot') {
    c.fillStyle = '#1b1340'; c.fillRect(fx + fw * 0.12, fy + h * 0.22, fw * 0.76, h * 0.36);
    c.fillStyle = '#7af0ff'; c.fillRect(fx + fw * 0.25, fy + h * 0.3, r * 0.22, r * 0.22); c.fillRect(fx + fw * 0.6, fy + h * 0.3, r * 0.22, r * 0.22);
  } else {
    const eyes = p.s === 'alien' ? [0.16, 0.42, 0.68] : [0.24, 0.62];
    for (const ex of eyes) {
      c.fillStyle = '#1b1340'; c.fillRect(fx + fw * ex, fy + h * 0.26, r * 0.26, r * 0.36);
      c.fillStyle = '#fff'; c.fillRect(fx + fw * ex + r * 0.04, fy + h * 0.26 + r * 0.04, r * 0.1, r * 0.1);
    }
    c.fillStyle = 'rgba(255,90,120,.45)'; c.fillRect(fx + fw * 0.06, fy + h * 0.6, r * 0.24, r * 0.14); c.fillRect(fx + fw * 0.8, fy + h * 0.6, r * 0.24, r * 0.14);
    if (p.s === 'bird') box(c, fx + fw * 0.4, fy + h * 0.58, r * 0.36, r * 0.24, r * 0.2, '#ff9a1f', lw);
    else { c.fillStyle = '#1b1340'; c.fillRect(fx + fw * 0.4, fy + h * 0.66, r * 0.34, r * 0.1); }
  }
  c.restore();
}

// Low-poly egg.
function drawEgg(x, y, r, rot, crack = 0) {
  cx.save(); cx.translate(x, y); cx.rotate(rot);
  const pts = []; for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; pts.push(Math.cos(a) * r * 0.8, Math.sin(a) * r * (Math.sin(a) < 0 ? 1.08 : 0.92)); }
  cx.fillStyle = '#fff6d6'; cx.strokeStyle = '#111'; cx.lineWidth = Math.max(1.5, r * 0.1); poly(cx, pts); cx.fill();
  cx.save(); poly(cx, pts); cx.clip(); cx.fillStyle = '#f0cf6e'; cx.fillRect(0, -r * 1.2, r, r * 2.4); cx.fillStyle = 'rgba(255,255,255,.7)'; cx.fillRect(-r * 0.55, -r * 0.6, r * 0.25, r * 0.5);
  cx.fillStyle = '#ff6ac1'; cx.fillRect(-r * 0.4, -r * 0.05, r * 0.26, r * 0.26); cx.fillStyle = '#4fc3ff'; cx.fillRect(r * 0.15, -r * 0.5, r * 0.22, r * 0.22); cx.fillStyle = '#7cea5c'; cx.fillRect(r * 0.1, r * 0.35, r * 0.26, r * 0.26);
  cx.restore();
  poly(cx, pts); cx.stroke();
  if (crack > 0) {
    cx.strokeStyle = '#111'; cx.lineWidth = Math.max(1.5, r * 0.08); cx.beginPath(); cx.moveTo(-r * 0.78, 0);
    const n = Math.ceil(crack * 6); for (let i = 1; i <= n; i++) cx.lineTo(-r * 0.78 + i * r * 0.26, i % 2 ? -r * 0.22 : r * 0.06);
    cx.stroke();
  }
  cx.restore();
}

// Blocky avatar. lift is 0..1 (barbell from waist to chest). mode 'lift' or 'raise' (holding the egg up).
function drawHero(x, y, k, lift, mode) {
  cx.save(); cx.translate(x, y); cx.scale(k, k);
  const d = 12, bulk = 1 + Math.min(0.55, lg(S.strength) * 0.055);
  const skin = '#f5c28b', shirt = '#ff6a2b', pants = '#384057';
  const tw = 40 * bulk, sw = 14 * bulk;
  cx.fillStyle = 'rgba(0,0,0,.2)'; cx.beginPath(); cx.ellipse(4, 2, 46, 8, 0, 0, Math.PI * 2); cx.fill();
  box(cx, -19, -46, 18, 46, d, pants); box(cx, 1, -46, 18, 46, d, pants);
  box(cx, -20, -8, 19, 8, d, '#222831'); box(cx, 1, -8, 19, 8, d, '#222831');
  box(cx, -tw / 2, -90, tw, 46, d, shirt);
  // Chest logo: a little egg
  cx.fillStyle = '#fff6d6'; cx.strokeStyle = '#111'; cx.lineWidth = 2; cx.beginPath(); cx.ellipse(0, -68, 7, 9, 0, 0, Math.PI * 2); cx.fill(); cx.stroke();
  // Head
  box(cx, -16, -122, 32, 30, d, skin);
  box(cx, -17, -128, 34, 9, d + 1, '#5a3418');
  cx.fillStyle = '#2f86ff'; cx.fillRect(-16, -119, 32, 5);
  cx.fillStyle = '#111'; cx.fillRect(-10, -110, 5, 8); cx.fillRect(5, -110, 5, 8);
  cx.strokeStyle = '#111'; cx.lineWidth = 2.6; cx.lineCap = 'round'; cx.beginPath();
  if (lift > 0.6 && mode === 'lift') { cx.moveTo(-6, -98); cx.lineTo(6, -98); } else cx.arc(0, -101, 6, 0.15 * Math.PI, 0.85 * Math.PI);
  cx.stroke(); cx.lineCap = 'butt';
  // Arms
  let hand = null, barY = -50;
  for (const sd of [-1, 1]) {
    const ax = sd < 0 ? -tw / 2 - sw : tw / 2;
    if (mode === 'raise' && sd === 1) {
      box(cx, ax, -128, sw, 40, d, skin); box(cx, ax, -100, sw, 12, d, shirt);
      hand = { x: x + (ax + sw / 2) * k, y: y - 132 * k };
    } else {
      const L = mode === 'raise' ? 42 : 42 * (1 - 0.6 * lift);
      box(cx, ax, -90, sw, Math.max(12, L), d, skin);
      box(cx, ax, -90, sw, 12, d, shirt);
      barY = -90 + Math.max(12, L) - 4;
    }
  }
  // Barbell in front (or resting on the ground while throwing)
  const col = DB[S.up.db][2], by = mode === 'raise' ? -10 : barY, half = tw / 2 + sw + 22;
  cx.fillStyle = '#555'; cx.strokeStyle = '#111'; cx.lineWidth = 1.5; cx.fillRect(-half, by - 2.5, half * 2, 5); cx.strokeRect(-half, by - 2.5, half * 2, 5);
  box(cx, -half - 4, by - 14, 10, 28, 8, col); box(cx, half - 6, by - 14, 10, 28, 8, col);
  cx.restore();
  return hand;
}

// ---------- Scenery ----------
const SCN = [
  { L: 1.5, x: 0.9, k: 'tree' }, { L: 1.25, x: 0.06, k: 'tree', sm: 1 }, { L: 1.1, x: 0.75, k: 'tree', sm: 1 },
  { L: 2.0, x: 0.2, k: 'cloud', sz: 1 }, { L: 2.25, x: 0.78, k: 'cloud', sz: 1.3 }, { L: 2.55, x: 0.45, k: 'cloud', sz: 0.9 }, { L: 2.75, x: 0.14, k: 'cloud', sz: 1.1 },
  { L: 2.95, x: 0.7, k: 'plane' }, { L: 3.65, x: 0.25, k: 'balloon' }, { L: 4.35, x: 0.72, k: 'sat' },
  { L: 5.0, x: 0.27, k: 'planet', c: '#d7d6e6', r: 70, cr: 1 }, { L: 5.7, x: 0.74, k: 'planet', c: '#e0603a', r: 58 },
  { L: 6.4, x: 0.3, k: 'ring', c: '#e8c27a', r: 62 }, { L: 7.1, x: 0.55, k: 'neb' }, { L: 7.8, x: 0.68, k: 'burst' }, { L: 8.5, x: 0.4, k: 'galaxy' },
];
const STARS = Array.from({ length: 140 }, () => [Math.random(), Math.random(), Math.random() * 2 + 1, Math.random() * 6]);
function skyAt(camL) {
  const Ls = ZONES.map(z => lg(z.h));
  let i = 0; while (i < Ls.length - 1 && camL >= Ls[i + 1]) i++;
  const f = i < Ls.length - 1 ? clamp((camL - Ls[i]) / (Ls[i + 1] - Ls[i]), 0, 1) : 0;
  const a = ZONES[i].sky, b = ZONES[Math.min(i + 1, ZONES.length - 1)].sky;
  return [mix(a[0], b[0], f), mix(a[1], b[1], f)];
}
function lowPolyPlanet(x, y, r, col, crater) {
  const pts = []; for (let i = 0; i < 14; i++) { const a = i / 14 * Math.PI * 2; pts.push(x + Math.cos(a) * r, y + Math.sin(a) * r); }
  cx.fillStyle = col; poly(cx, pts); cx.fill();
  cx.save(); poly(cx, pts); cx.clip(); cx.fillStyle = shade(col, -0.25); cx.fillRect(x, y - r, r, r * 2); cx.fillStyle = shade(col, 0.2); cx.fillRect(x - r, y - r, r * 0.6, r * 0.8);
  if (crater) { cx.fillStyle = shade(col, -0.18); cx.fillRect(x - r * 0.4, y, r * 0.32, r * 0.25); cx.fillRect(x + r * 0.15, y - r * 0.5, r * 0.25, r * 0.2); cx.fillRect(x - r * 0.1, y + r * 0.45, r * 0.22, r * 0.18); }
  cx.restore(); cx.strokeStyle = 'rgba(0,0,0,.35)'; cx.lineWidth = 2; poly(cx, pts); cx.stroke();
}
function drawScenery(camL, t) {
  const yOf = L => groundY - (L - camL) * PX;
  for (const o of SCN) {
    const y = yOf(o.L), x = o.x * W, k = s;
    if (y < -260 * k || y > H + 300 * k) continue;
    if (o.k === 'tree') {
      const base = yOf(0), sz = (o.sm ? 0.7 : 1) * k;
      box(cx, x - 10 * sz, y, 20 * sz, base - y, 12 * sz, '#8a5a32');
      box(cx, x - 50 * sz, y - 30 * sz, 100 * sz, 70 * sz, 40 * sz, '#3fa34d', 1.5);
      box(cx, x - 30 * sz, y - 70 * sz, 60 * sz, 42 * sz, 30 * sz, '#4cbb58', 1.5);
    } else if (o.k === 'cloud') {
      const cxp = x + Math.sin(t * 0.3 + o.L) * 10 * k, z = o.sz * k * 1.2;
      box(cx, cxp - 55 * z, y, 110 * z, 26 * z, 30 * z, '#ffffff', 1); box(cx, cxp - 25 * z, y - 22 * z, 55 * z, 22 * z, 26 * z, '#ffffff', 1);
    } else if (o.k === 'plane') {
      const px = ((x + t * 40 * k) % (W + 200)) - 100;
      box(cx, px - 40 * k, y - 8 * k, 80 * k, 16 * k, 14 * k, '#f2f4f8'); box(cx, px - 10 * k, y + 2 * k, 26 * k, 8 * k, 40 * k, '#ff5d3a'); box(cx, px - 42 * k, y - 22 * k, 12 * k, 14 * k, 8 * k, '#ff5d3a');
      cx.fillStyle = '#4fc3ff'; for (let i = 0; i < 5; i++) cx.fillRect(px - 14 * k + i * 9 * k, y - 4 * k, 5 * k, 5 * k);
    } else if (o.k === 'balloon') {
      cx.strokeStyle = 'rgba(255,255,255,.8)'; cx.lineWidth = 2; cx.beginPath(); cx.moveTo(x, y + 30 * k); cx.lineTo(x, y + 66 * k); cx.stroke();
      box(cx, x - 24 * k, y - 30 * k, 48 * k, 60 * k, 20 * k, '#ffffff'); box(cx, x - 8 * k, y + 64 * k, 16 * k, 12 * k, 8 * k, '#ffc83d');
    } else if (o.k === 'sat') {
      const bob = Math.sin(t * 0.8) * 6 * k;
      box(cx, x - 66 * k, y - 10 * k + bob, 42 * k, 22 * k, 6 * k, '#2f86ff'); box(cx, x + 24 * k, y - 10 * k + bob, 42 * k, 22 * k, 6 * k, '#2f86ff');
      box(cx, x - 18 * k, y - 18 * k + bob, 36 * k, 36 * k, 20 * k, '#d0d6e0');
    } else if (o.k === 'planet' || o.k === 'ring') {
      const r = o.r * k;
      if (o.k === 'ring') { cx.fillStyle = '#c99a4a'; cx.fillRect(x - r * 1.8, y - 5 * k, r * 3.6, 10 * k); }
      lowPolyPlanet(x, y, r, o.c, o.cr);
      if (o.k === 'ring') { cx.fillStyle = '#f0d08a'; cx.fillRect(x - r * 1.8, y + 2 * k, r * 3.6, 8 * k); cx.strokeStyle = 'rgba(0,0,0,.35)'; cx.strokeRect(x - r * 1.8, y + 2 * k, r * 3.6, 8 * k); }
    } else if (o.k === 'neb') {
      for (const [dx, dy, r, c] of [[-80, 0, 90, 'rgba(255,90,200,.28)'], [40, -30, 110, 'rgba(120,80,255,.28)'], [90, 40, 70, 'rgba(80,220,255,.22)']]) { cx.fillStyle = c; cx.fillRect(x + (dx - r) * k, y + (dy - r * 0.7) * k, r * 2 * k, r * 1.4 * k); }
    } else if (o.k === 'burst') {
      for (let i = 0; i < 7; i++) { const a = i * 0.9, dd = (20 + i * 14) * k, z = (8 - i * 0.6) * k * (1 + 0.3 * Math.sin(t * 3 + i)); box(cx, x + Math.cos(a) * dd - z / 2, y + Math.sin(a) * dd - z / 2, z, z, z * 0.6, i % 2 ? '#fff07a' : '#7af0ff', 1); }
    } else if (o.k === 'galaxy') {
      cx.save(); cx.translate(x, y); cx.rotate(t * 0.15);
      for (let i = 0; i < 120; i++) { const a = i * 0.25, dd = i * 1.05 * k; cx.fillStyle = i % 3 ? 'rgba(200,180,255,.85)' : 'rgba(255,240,180,.95)'; cx.fillRect(Math.cos(a) * dd, Math.sin(a) * dd * 0.55, 4 * k, 4 * k); cx.fillRect(-Math.cos(a) * dd, -Math.sin(a) * dd * 0.55, 4 * k, 4 * k); }
      box(cx, -10 * k, -10 * k, 20 * k, 20 * k, 10 * k, '#fff6d0'); cx.restore();
    }
  }
}
function drawGround(camL) {
  const off = camL * PX;
  if (groundY + off - 220 * s > H) return;
  cx.save(); cx.translate(0, off);
  // Blocky sun
  box(cx, W * 0.56, Math.max(120, groundY - H * 0.6), 50 * s, 50 * s, 18 * s, '#ffe35a', 1.5);
  // Stepped hills
  for (const [x0, w0, hh] of [[0, 0.38, 54], [0.3, 0.32, 34], [0.58, 0.44, 64]]) box(cx, W * x0, groundY - hh * s, W * w0, hh * s, 26 * s, '#7fd86a', 1);
  // Studded baseplate
  cx.fillStyle = '#4cb13c'; cx.fillRect(0, groundY, W, H - groundY + 10);
  cx.fillStyle = '#5fcf4e'; cx.fillRect(0, groundY, W, 7 * s);
  const st = 24 * s;
  let row = 0;
  for (let yy = groundY + 16 * s; yy < H + st; yy += st, row++) for (let xx = (row % 2) * st / 2; xx < W + st; xx += st) {
    cx.fillStyle = 'rgba(0,0,0,.12)'; cx.beginPath(); cx.ellipse(xx, yy + 2 * s, 7 * s, 4 * s, 0, 0, Math.PI * 2); cx.fill();
    cx.fillStyle = '#5fc94e'; cx.beginPath(); cx.ellipse(xx, yy, 7 * s, 4 * s, 0, 0, Math.PI * 2); cx.fill();
  }
  // Barbell rack
  const rx = heroX - 100 * s;
  if (rx > 90) {
    box(cx, rx - 5 * s, groundY - 74 * s, 10 * s, 74 * s, 8 * s, '#3a3f4b'); box(cx, rx - 28 * s, groundY - 8 * s, 56 * s, 8 * s, 18 * s, '#3a3f4b');
    for (let i = 0; i < 3; i++) box(cx, rx - 24 * s, groundY - (64 - i * 18) * s, 48 * s, 9 * s, 10 * s, DB[Math.min(i, S.up.db)][2]);
  }
  // Lift pad and launch pad
  box(cx, heroX - 58 * s, groundY - 5 * s, 116 * s, 7 * s, 22 * s, '#ffd23a');
  box(cx, padX - 36 * s, groundY - 12 * s, 72 * s, 12 * s, 24 * s, '#3a3f4b');
  for (let i = 0; i < 4; i++) { cx.fillStyle = i % 2 ? '#111' : '#ffd23a'; cx.fillRect(padX - 36 * s + i * 18 * s, groundY - 12 * s, 18 * s, 4 * s); }
  cx.restore();
}
function drawPen(camL, t) {
  const off = camL * PX, n = TEAM.length;
  if (groundY + off > H + 60) return;
  const span = Math.min(W - 40, 600 * s), x0 = (W - span) / 2, y = groundY + 22 * s + off;
  // Pen fence behind the pets
  cx.fillStyle = '#b07a44';
  cx.fillRect(x0, y - 16 * s, span, 4 * s); cx.fillRect(x0, y - 6 * s, span, 4 * s);
  for (let i = 0; i <= 8; i++) box(cx, x0 + span * i / 8 - 3 * s, y - 22 * s, 6 * s, 22 * s, 4 * s, '#b07a44');
  for (let i = 0; i < n; i++) {
    const p = PETS[TEAM[i]], x = x0 + span * (i + 0.5) / n, hop = Math.abs(Math.sin(t * 2.6 + i * 1.3)) * 6 * s;
    drawPet(cx, p, x, y - hop, 12 * s, t + i);
  }
}

// ---------- Effects ----------
const floats = [], parts = [];
let banner = null; // big outlined text that pops in the middle
function floatText(x, y, txt, col = '#fff') { floats.push({ x, y, txt, col, life: 1 }); if (floats.length > 30) floats.shift(); }
function confetti(x, y, n, cols) { for (let i = 0; i < n; i++) parts.push({ x, y, vx: (Math.random() - 0.5) * 420, vy: -Math.random() * 420 - 120, life: 1.6, c: cols[i % cols.length], r: 4 + Math.random() * 5 }); }
function showBanner(txt, col, sub) { banner = { txt, col, sub, life: 1.4 }; }

// ---------- Throw sequence ----------
// Phases: aim (power meter) -> raise -> up -> peak -> down -> hatch -> card
let T = null, liftAnim = 0, autoPhase = 0, autoAcc = 0, time = 0;
function startThrow() {
  if (paused || !ready) return;
  if (T && T.ph === 'aim') { lockAim(); return; }
  if (T) return;
  T = { ph: 'aim', t: 0 };
  sfx.aim(); $('toast').classList.remove('on');
  updateButtons();
}
// Needle position 0..1 (1 = top). Top 10% is PERFECT, the next 20% is GREAT.
function needleAt(t) { return 0.5 - 0.5 * Math.cos(t * Math.PI * 1.6); }
function lockAim() {
  const q = needleAt(T.t);
  let mult, grade;
  if (q >= 0.9) { mult = 1.25; grade = 2; showBanner('PERFECT!', '#ffe04a', '+25% height'); S.perfect++; }
  else if (q >= 0.7) { mult = 1.1; grade = 1; showBanner('GREAT!', '#7cea5c', '+10% height'); }
  else { mult = 0.55 + 0.45 * q / 0.7; grade = 0; showBanner('OK', '#ffffff', 'Tap at the top for PERFECT'); }
  const h = Math.max(1, Math.round(predH() * mult * (0.95 + Math.random() * 0.1)));
  T = { ph: 'raise', t: 0, h, z: zoneOf(h), d: 1.5 + 0.38 * lg(h), fast: 1, alt: 0 };
  sfx.throw(grade);
  updateButtons();
}
function phaseLen() {
  switch (T.ph) { case 'raise': return 0.35; case 'up': return T.d; case 'peak': return 1.0; case 'down': return 1.2; case 'hatch': return 1.3; default: return Infinity; }
}
function nextPhase() {
  const order = ['raise', 'up', 'peak', 'down', 'hatch', 'card'];
  T.ph = order[order.indexOf(T.ph) + 1]; T.t = 0;
  if (T.ph === 'peak') { showBanner(ZONES[T.z].n.toUpperCase() + '!', '#ffffff', fmtM(T.h)); tone(880, 0.2, 'triangle', 0.06); }
  if (T.ph === 'hatch') sfx.land();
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
  if (p.r >= 2) confetti(W / 2, H * 0.45, p.r === 3 ? 90 : 45, ['#ffc83d', '#ff5d3a', '#7af0ff', '#b04aff', '#7cea5c']);
  saveGame();
  if (S.best > oldBest && YT) ytCall(() => YT.engagement.sendScore({ value: Math.floor(S.best) }).catch(() => {}));
  showCard(p, isNew, bonus, T.h > oldBest && S.throws > 1);
}

// ---------- Actions ----------
function lift() {
  if (paused || !ready) return;
  if (T) { if (T.ph === 'aim') lockAim(); else if (['up', 'peak', 'down'].includes(T.ph)) T.fast = 3; return; }
  S.strength += gain(); S.curls++;
  liftAnim = 0.0001;
  sfx.lift();
  floatText(heroX + (Math.random() * 60 - 30) * s, groundY - 150 * s, '+' + fmt(gain()), '#ffffff');
  saveSoon();
}
function canBuy(k) { const l = S.up[k]; return l < UP[k].max && S.coins >= UP[k].cost(l); }
function buy(k) {
  if (!canBuy(k)) { sfx.no(); return; }
  S.coins -= UP[k].cost(S.up[k]); S.up[k]++;
  refreshTeam(); sfx.buy(); saveGame();
  renderSheet(); updateButtons(); updateHud();
}

// ---------- UI ----------
const ui = { coins: $('coins'), rate: $('rate'), str: $('str'), best: $('best'), curlsub: $('curlsub'), throwlbl: $('throwlbl'), throwsub: $('throwsub'),
  goaltxt: $('goaltxt'), goalfill: $('goalfill'), upDot: $('upDot'), petDot: $('petDot'), throw: $('throw') };
let toastT = 0, sheetMode = null, hudT = 0, seenDex = 0;
function showToast(msg, ms = 2400) { const el = $('toast'); el.textContent = msg; el.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), ms); }
function updateButtons() {
  const aiming = !!T && T.ph === 'aim', busy = !!T && !aiming;
  ui.throw.disabled = busy || !ready;
  ui.throwlbl.textContent = aiming ? 'TAP!' : 'THROW!';
  ui.curlsub.textContent = aiming ? 'Stop the meter' : busy ? 'Tap to speed up' : `+${fmt(gain())} Strength`;
  const h = predH();
  ui.throwsub.textContent = aiming ? 'Stop at the top!' : busy ? 'Egg in flight…' : `~${fmtM(h)} · ${ZONES[zoneOf(h)].n}`;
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
  if (!T) updateButtons();
  if (sheetMode === 'up') refreshBuyButtons();
}
function upDesc(k, l) {
  switch (k) {
    case 'db': return `${DB[l][0]} barbell: +${fmt(DB[l][1])} per lift` + (l < UP.db.max ? ` → ${DB[l + 1][0]}: +${fmt(DB[l + 1][1])}` : '');
    case 'auto': return l ? `${l} free lift${l > 1 ? 's' : ''} every second` : 'Lifts for you, even when you are not tapping';
    case 'arm': return `Throws ×${(1.3 ** l).toFixed(2)} higher` + (l < UP.arm.max ? ` → ×${(1.3 ** (l + 1)).toFixed(2)}` : '');
    case 'slots': return `${3 + l} pets earn coins in your pen`;
    case 'luck': { const w = rarWeights(); return `${((1 - w[0] / w.reduce((a, b) => a + b, 0)) * 100).toFixed(1)}% chance of Rare or better`; }
    case 'magnet': return `Coins ×${(1.25 ** l).toFixed(2)}` + (l < UP.magnet.max ? ` → ×${(1.25 ** (l + 1)).toFixed(2)}` : '');
  }
  return '';
}
function renderSheet() {
  if (!sheetMode) return;
  const list = $('sheetList'), head = $('sheetHead');
  if (sheetMode === 'up') {
    head.className = 'wh green';
    $('sheetTitle').textContent = 'Shop';
    $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
    list.innerHTML = Object.keys(UP).map(k => {
      const l = S.up[k], max = l >= UP[k].max;
      return `<div class="row">${ICONS[k]}<div><h3>${UP[k].n}<span>Lv ${l}/${UP[k].max}</span></h3><p>${upDesc(k, l)}</p></div>
        <button class="buy chunk green" data-k="${k}" ${max || !canBuy(k) ? 'disabled' : ''}><span class="ol">${max ? 'MAX' : fmt(UP[k].cost(l))}</span></button></div>`;
    }).join('');
  } else {
    seenDex = S.dex.length;
    head.className = 'wh purple';
    $('sheetTitle').textContent = 'Pets';
    $('sheetSub').textContent = `Index ${S.dex.length}/${PETS.length} · pen earns ${fmt(INC)}/s`;
    const counts = {}; S.inv.forEach(id => counts[id] = (counts[id] || 0) + 1);
    const cell = (id, extra = '') => {
      const p = PETS[id], known = S.dex.includes(id);
      return `<div class="pet"><canvas data-p="${id}" data-sil="${known ? 0 : 1}" width="116" height="116"></canvas>${known
        ? `<b>${p.n}</b><i style="color:${RAR[p.r].c}">${RAR[p.r].n}</i>${extra}${counts[id] > 1 ? `<span class="n">×${counts[id]}</span>` : ''}`
        : '<b class="lock">???</b>'}</div>`;
    };
    let html = `<h4>Your pen <span>${TEAM.length}/${slots()} slots</span></h4>`;
    html += TEAM.length ? `<div class="grid">${TEAM.map(id => cell(id, `<i>+${fmt(PETS[id].inc * coinMult())}/s</i>`)).join('')}</div>`
      : '<p style="margin:4px;font:700 14px system-ui;color:#3d4260">Throw your egg to hatch your first pet. Your best pets go in your pen automatically.</p>';
    const reach = zoneOf(S.best);
    ZONES.forEach((z, zi) => {
      html += `<h4>${z.n} <span>${zi <= reach ? `${PETS.filter(p => p.z === zi && S.dex.includes(p.id)).length}/4 found` : `Throw ${fmtM(z.h)} to unlock`}</span></h4>`;
      html += `<div class="grid">${[0, 1, 2, 3].map(r => cell(zi * 4 + r)).join('')}</div>`;
    });
    if (S.dex.length === PETS.length) html = '<p style="margin:4px;color:#e0302a">You found every pet in the universe! Keep training to max out every upgrade.</p>' + html;
    list.innerHTML = html;
    list.querySelectorAll('canvas[data-p]').forEach(c => drawPet(c.getContext('2d'), PETS[+c.dataset.p], 54, 66, 30, 0, { sil: c.dataset.sil === '1' }));
  }
}
function refreshBuyButtons() {
  $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
  document.querySelectorAll('.buy').forEach(b => { b.disabled = S.up[b.dataset.k] >= UP[b.dataset.k].max || !canBuy(b.dataset.k); });
}
function openSheet(mode) { if (T) return; sheetMode = mode; renderSheet(); $('sheet').classList.add('on'); $('closeSheet').focus(); updateHud(); }
function closeSheet() { sheetMode = null; $('sheet').classList.remove('on'); }

let cardOpen = false;
function showCard(p, isNew, bonus, newBest) {
  cardOpen = true;
  $('cardHead').className = 'wh ' + ['blue', 'blue', 'purple', 'orange'][p.r];
  $('cardTitle').textContent = isNew ? 'NEW PET!' : 'You hatched!';
  const g = $('cardPet').getContext('2d');
  g.clearRect(0, 0, 320, 320);
  g.fillStyle = RAR[p.r].c + '44';
  for (let i = 0; i < 12; i++) { g.save(); g.translate(160, 170); g.rotate(i * Math.PI / 6); g.fillRect(-14, 0, 28, 170); g.restore(); }
  drawPet(g, p, 160, 180, 76, 0);
  $('cardName').textContent = p.n;
  const rar = $('cardRar'); rar.textContent = RAR[p.r].n.toUpperCase(); rar.style.color = RAR[p.r].c;
  $('cardOdds').textContent = `${p.r ? `1 in ${oddsOf(p.r)}` : 'Very common'} · from ${ZONES[p.z].n} (${fmtM(T.h)})${newBest ? ' · new best!' : ''}`;
  $('cardInc').textContent = `+${fmt(p.inc * coinMult())} coins/s`;
  $('cardSub').textContent = (bonus ? `Index bonus: +${fmt(bonus)} coins! ` : '') +
    (TEAM.includes(p.id) ? `In your pen · pen earns ${fmt(INC)}/s` : 'Your pen already has stronger pets');
  $('cardwrap').classList.add('on');
  $('collect').focus();
}
function collect() {
  if (!cardOpen) return;
  cardOpen = false; $('cardwrap').classList.remove('on');
  T = null; updateButtons(); updateHud();
  if (S.dex.length === PETS.length && !S.done) {
    S.done = true; saveGame();
    showToast('You found all 48 pets! That is every pet in the game. Keep maxing your upgrades.', 5000);
  } else if (S.throws === 1) showToast('Your pet earns coins every second. Spend them in the Shop!', 3500);
}

// ---------- Update & draw ----------
function update(dt) {
  time += dt;
  if (INC) S.coins += INC * dt;
  if (S.up.auto) {
    autoAcc += S.up.auto * dt;
    if (autoAcc >= 1) {
      const n = Math.floor(autoAcc); autoAcc -= n;
      S.strength += n * gain(); S.curls += n;
      if (!T) floatText(heroX + 50 * s, groundY - 140 * s, '+' + fmt(n * gain()), '#ffe04a');
    }
    autoPhase += dt * Math.min(S.up.auto, 3) * 0.9;
  }
  if (liftAnim > 0) { liftAnim += dt / 0.3; if (liftAnim >= 1) liftAnim = 0; }
  if (T) {
    T.t += dt * (['up', 'peak', 'down'].includes(T.ph) ? T.fast : 1);
    if (T.ph === 'hatch' && Math.floor(T.t * 4) !== Math.floor((T.t - dt) * 4)) sfx.crack();
    if (T.t >= phaseLen()) nextPhase();
    if (T && T.ph === 'up') { const p = clamp(T.t / T.d, 0, 1); T.alt = T.h * (1 - (1 - p) ** 3); }
    else if (T && T.ph === 'peak') T.alt = T.h;
    else if (T && T.ph === 'down') { const p = clamp(T.t / 1.2, 0, 1); T.alt = T.h * (1 - p * p); }
    else if (T) T.alt = 0;
  }
  for (const f of floats) { f.life -= dt; f.y -= 55 * dt; }
  while (floats.length && floats[0].life <= 0) floats.shift();
  for (const p of parts) { p.life -= dt; p.vy += 600 * dt; p.x += p.vx * dt; p.y += p.vy * dt; }
  for (let i = parts.length - 1; i >= 0; i--) if (parts[i].life <= 0) parts.splice(i, 1);
  if (banner) { banner.life -= dt; if (banner.life <= 0) banner = null; }
  hudT -= dt; if (hudT <= 0) { hudT = 0.2; updateHud(); }
}

function drawMeter() {
  const mh = Math.max(90, Math.min(220 * s, groundY - 170)), mw = 30 * s;
  const mx = Math.min(W - mw - 16 * s - 12, padX + 46 * s), my = groundY - 30 * s - mh;
  box(cx, mx - 4, my - 4, mw + 8, mh + 8, 10 * s, '#2b2f45', 2);
  const g = cx.createLinearGradient(0, my + mh, 0, my);
  g.addColorStop(0, '#e0302a'); g.addColorStop(0.55, '#ffd23a'); g.addColorStop(0.7, '#7cea5c'); g.addColorStop(1, '#7cea5c');
  cx.fillStyle = g; cx.fillRect(mx, my, mw, mh);
  cx.fillStyle = '#ffe04a'; cx.fillRect(mx, my, mw, mh * 0.1);
  cx.strokeStyle = '#111'; cx.lineWidth = 2; cx.strokeRect(mx, my, mw, mh); cx.strokeRect(mx, my, mw, mh * 0.1); cx.strokeRect(mx, my, mw, mh * 0.3);
  const q = needleAt(T.t), ny = my + mh * (1 - q);
  cx.fillStyle = '#fff'; cx.strokeStyle = '#111'; cx.lineWidth = 2.5;
  poly(cx, [mx - 14 * s, ny - 9 * s, mx + 2, ny, mx - 14 * s, ny + 9 * s]); cx.fill(); cx.stroke();
  cx.fillRect(mx - 2, ny - 3, mw + 4, 6); cx.strokeRect(mx - 2, ny - 3, mw + 4, 6);
  olText(cx, 'TAP!', mx + mw / 2, my - 22 * s, Math.round(22 * Math.max(0.8, s)), Math.sin(time * 10) > 0 ? '#ffe04a' : '#ffffff');
}

function draw() {
  cx.setTransform(DPR, 0, 0, DPR, 0, 0);
  const flying = !!T && ['up', 'peak', 'down'].includes(T.ph);
  const eggL = flying ? lg(T.alt) : 0, eggBaseY = groundY - 140 * s;
  const camL = flying ? Math.max(0, eggL - (eggBaseY - H * 0.42) / PX) : 0;
  const [top, bot] = skyAt(camL);
  const g = cx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, top); g.addColorStop(1, bot);
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);
  const starA = clamp((camL - 3.4) / 1.2, 0, 1);
  if (starA > 0) {
    cx.fillStyle = '#fff';
    for (const [sx, sy, sr, tw] of STARS) { cx.globalAlpha = starA * (0.6 + 0.4 * Math.sin(time * 2 + tw)); cx.fillRect(sx * W, ((sy * H + camL * PX * 0.15) % H + H) % H, sr, sr); }
    cx.globalAlpha = 1;
  }
  drawScenery(camL, time);
  drawGround(camL);
  const off = camL * PX;
  if (groundY + off - 220 * s < H) {
    let l = liftAnim > 0 ? Math.sin(liftAnim * Math.PI) : 0;
    if (S.up.auto && !T) l = Math.max(l, 0.5 - 0.5 * Math.cos(autoPhase * Math.PI * 2));
    const raise = !!T && (T.ph === 'raise' || T.ph === 'aim');
    const hand = drawHero(heroX, groundY + off, s, T ? 0 : l, raise ? 'raise' : 'lift');
    if (!T) drawEgg(padX, groundY - 34 * s + off + Math.sin(time * 3) * 1.5 * s, 18 * s, Math.sin(time * 2) * 0.05);
    else if (raise && hand) drawEgg(hand.x, hand.y - 12 * s, 18 * s, 0);
    drawPen(camL, time);
  }
  if (T && T.ph === 'aim') drawMeter();
  if (flying) {
    const yRel = (eggL - camL) * PX;
    let ex = heroX + 30 * s, ey = eggBaseY - yRel;
    if (T.ph === 'up') ex = ex + (W / 2 - ex) * clamp(T.t / T.d * 2, 0, 1);
    else if (T.ph === 'peak') ex = W / 2;
    else { const p = clamp(T.t / 1.2, 0, 1); ex = W / 2 + (padX - W / 2) * p; ey = ey + ((groundY - 34 * s) - eggBaseY) * p; }
    if (T.ph !== 'peak') for (let i = 1; i <= 6; i++) { const z = (11 - i * 1.4) * s; cx.fillStyle = T.ph === 'up' ? (i % 2 ? '#ffd23a' : '#ff8a1f') : 'rgba(255,255,255,.6)'; cx.fillRect(ex - z / 2 + Math.sin(time * 20 + i) * 3 * s, ey + (T.ph === 'up' ? 1 : -1) * (i * 13 + 8) * s - z / 2, z, z); }
    drawEgg(ex, ey, 21 * s, time * (T.ph === 'peak' ? 2 : 8));
    olText(cx, fmtM(T.alt), W / 2, H * 0.24, Math.round(34 * Math.max(0.75, Math.min(1.3, s))), '#ffffff');
  }
  if (T && T.ph === 'hatch') {
    const p = T.t / 1.3;
    drawEgg(padX, groundY - 34 * s, 21 * s, Math.sin(T.t * 30) * 0.25 * p, p);
    if (p > 0.85) { cx.fillStyle = `rgba(255,255,255,${(p - 0.85) / 0.15})`; cx.fillRect(0, 0, W, H); }
  }
  const fs = Math.round(22 * Math.max(0.8, Math.min(1.3, s)));
  for (const f of floats) { cx.globalAlpha = clamp(f.life * 1.5, 0, 1); olText(cx, f.txt, f.x, f.y, fs, f.col); }
  cx.globalAlpha = 1;
  for (const p of parts) { cx.globalAlpha = clamp(p.life, 0, 1); cx.fillStyle = p.c; cx.fillRect(p.x, p.y, p.r, p.r); cx.strokeStyle = 'rgba(0,0,0,.4)'; cx.lineWidth = 1; cx.strokeRect(p.x, p.y, p.r, p.r); }
  cx.globalAlpha = 1;
  if (banner) {
    const a = 1.4 - banner.life, sc = a < 0.15 ? 0.6 + a / 0.15 * 0.5 : a < 0.3 ? 1.1 - (a - 0.15) / 0.15 * 0.1 : 1;
    const size = Math.round(Math.min(W / 7, 64) * sc);
    cx.globalAlpha = clamp(banner.life / 0.3, 0, 1);
    olText(cx, banner.txt, W / 2, H * 0.36, size, banner.col, size * 0.2);
    if (banner.sub) olText(cx, banner.sub, W / 2, H * 0.36 + size * 0.85, Math.round(size * 0.36), '#ffffff');
    cx.globalAlpha = 1;
  }
}

// ---------- Loop, pause & resume ----------
let raf = 0, last = 0, paused = false, ready = false;
function frame(now) {
  raf = requestAnimationFrame(frame);
  const dt = last ? Math.min(0.1, (now - last) / 1000) : 0; last = now;
  try { update(dt); draw(); } catch (e) { logErr(); throw e; }
}
function pause() {
  if (paused) return;
  paused = true; cancelAnimationFrame(raf); raf = 0;
  clearInterval(saveIv); saveIv = 0; clearTimeout(saveTimer); saveTimer = 0;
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

// ---------- Input ----------
$('curl').addEventListener('click', lift);
$('throw').addEventListener('click', startThrow);
$('openUp').addEventListener('click', () => openSheet('up'));
$('openPets').addEventListener('click', () => openSheet('pets'));
$('closeSheet').addEventListener('click', closeSheet);
$('sheet').addEventListener('click', e => { if (e.target.id === 'sheet') closeSheet(); });
$('sheetList').addEventListener('click', e => { const b = e.target.closest('.buy'); if (b) buy(b.dataset.k); });
$('collect').addEventListener('click', collect);
cv.addEventListener('pointerdown', e => { if (e.isPrimary) lift(); });
window.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (sheetMode) closeSheet(); return; } // never preventDefault on Escape
  if (e.repeat) return;
  const onButton = e.target instanceof HTMLButtonElement, k = e.key.toLowerCase();
  if (cardOpen) { if ((e.key === 'Enter' || e.key === ' ') && !onButton) { e.preventDefault(); collect(); } return; }
  if (sheetMode) return;
  if ((e.key === ' ' || k === 'c' || k === 'l') && !onButton) { e.preventDefault(); lift(); }
  else if (k === 't' || k === 'e') startThrow();
});
window.addEventListener('resize', resize);

// ---------- Boot ----------
async function boot() {
  resize(); draw();
  if (YT) ytCall(() => YT.game.firstFrameReady());
  S = await loadGame();
  refreshTeam();
  seenDex = S.dex.length;
  const away = clamp((Date.now() - S.t) / 1000, 0, 7200);
  const earned = away > 60 ? INC * away * 0.5 : 0; // half speed while away, up to 2 hours
  if (earned >= 1) S.coins += earned;
  $('loading').classList.add('off');
  resize(); updateHud();
  ready = true;
  if (YT) ytCall(() => YT.game.gameReady());
  if (earned >= 1) showToast(`Welcome back! Your pets earned ${fmt(earned)} coins while you were away.`, 3500);
  else if (S.throws === 0) showToast('Tap LIFT to get stronger, then THROW your egg toward space!', 3500);
  if (!paused) { saveInterval(); raf = requestAnimationFrame(frame); }
}
boot();
}
