// Jump for Egg in Space: curl, throw an egg toward space, hatch a pet, earn coins, upgrade, repeat.
// Plain JavaScript, no libraries. Works inside YouTube Playables (via the ytgame SDK) and in any browser.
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
// Each place has a height (metres) the egg must reach, and sky colours (top, bottom).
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

// Four pets per place: common, rare, epic, legendary. [name, body shape, colour]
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
  { n: 'Common', c: '#7d879b', m: 1, w: 70 },
  { n: 'Rare', c: '#2f86ff', m: 3, w: 22 },
  { n: 'Epic', c: '#a443ff', m: 8, w: 6 },
  { n: 'Legendary', c: '#ff8a00', m: 25, w: 2 },
];
const PETS = PET_DATA.flatMap((list, z) => list.map((p, r) => ({ id: z * 4 + r, z, r, n: p[0], s: p[1], c: p[2], inc: 2 * 4 ** z * RAR[r].m })));

const DB = [['Foam', 1, '#ff9ad5'], ['Plastic', 3, '#6fd0ff'], ['Iron', 8, '#6b6b7a'], ['Steel', 20, '#b9c2cf'], ['Gold', 50, '#ffc83d'],
  ['Titanium', 130, '#8fa0b8'], ['Moon Rock', 350, '#c9c6e0'], ['Meteor', 900, '#b0502e'], ['Plasma', 2400, '#4fe8ff'],
  ['Star Metal', 6500, '#fff07a'], ['Nebula', 18000, '#ff7ae0'], ['Black Hole', 50000, '#2a1a4a']];

const ICONS = {
  db: '<svg viewBox="0 0 44 44"><rect x="8" y="20" width="28" height="4" rx="2" fill="#1b1340"/><rect x="4" y="12" width="7" height="20" rx="3" fill="#ff5d3a"/><rect x="33" y="12" width="7" height="20" rx="3" fill="#ff5d3a"/></svg>',
  auto: '<svg viewBox="0 0 44 44"><circle cx="22" cy="22" r="14" fill="none" stroke="#2f86ff" stroke-width="5"/><path d="M30 6l6 10-11 1z" fill="#2f86ff"/><circle cx="22" cy="22" r="4" fill="#1b1340"/></svg>',
  arm: '<svg viewBox="0 0 44 44"><path d="M22 4c7 6 9 15 6 26H16C13 19 15 10 22 4z" fill="#e9eef6" stroke="#1b1340" stroke-width="2"/><circle cx="22" cy="17" r="4" fill="#2f86ff"/><path d="M16 30l-5 8 7-3zM28 30l5 8-7-3z" fill="#ff5d3a"/><path d="M19 32h6l-3 9z" fill="#ffc83d"/></svg>',
  slots: '<svg viewBox="0 0 44 44"><ellipse cx="22" cy="29" rx="9" ry="8" fill="#a443ff"/><circle cx="11" cy="18" r="4.5" fill="#a443ff"/><circle cx="18" cy="11" r="4.5" fill="#a443ff"/><circle cx="26" cy="11" r="4.5" fill="#a443ff"/><circle cx="33" cy="18" r="4.5" fill="#a443ff"/></svg>',
  luck: '<svg viewBox="0 0 44 44"><g fill="#3fbf5a"><circle cx="16" cy="16" r="8"/><circle cx="28" cy="16" r="8"/><circle cx="16" cy="28" r="8"/><circle cx="28" cy="28" r="8"/></g><path d="M22 22l8 18" stroke="#2a8a3e" stroke-width="3"/></svg>',
  magnet: '<svg viewBox="0 0 44 44"><path d="M10 8v14a12 12 0 0024 0V8h-8v14a4 4 0 01-8 0V8z" fill="#ff5d3a"/><rect x="10" y="8" width="8" height="6" fill="#e9eef6"/><rect x="26" y="8" width="8" height="6" fill="#e9eef6"/></svg>',
};

const UP = {
  db: { n: 'Dumbbell', max: DB.length - 1, cost: l => 20 * 8 ** l },
  auto: { n: 'Auto curl', max: 20, cost: l => 50 * 3 ** l },
  arm: { n: 'Rocket arm', max: 15, cost: l => 100 * 4 ** l },
  slots: { n: 'Pet slots', max: 7, cost: l => 500 * 10 ** l },
  luck: { n: 'Lucky eggs', max: 10, cost: l => 300 * 5 ** l },
  magnet: { n: 'Coin magnet', max: 20, cost: l => 200 * 3.5 ** l },
};
const INV_MAX = 60;

// ---------- State ----------
const KEY = 'jump-for-egg-in-space-save';
const fresh = () => ({ v: 1, coins: 0, strength: 0, curls: 0, best: 0, throws: 0,
  up: { db: 0, auto: 0, arm: 0, slots: 0, luck: 0, magnet: 0 }, inv: [], dex: [], t: Date.now(), done: false });
let S = fresh();
let TEAM = [], INC = 0;

function parseSave(str) {
  const d = fresh();
  if (!str) return d;
  try {
    const o = JSON.parse(str);
    if (!o || typeof o !== 'object') return d;
    for (const k of ['coins', 'strength', 'curls', 'best', 'throws', 't']) if (Number.isFinite(o[k]) && o[k] >= 0) d[k] = o[k];
    if (o.up && typeof o.up === 'object') for (const k in d.up) if (Number.isFinite(o.up[k])) d.up[k] = Math.min(Math.max(0, Math.floor(o.up[k])), UP[k].max);
    if (Array.isArray(o.inv)) d.inv = o.inv.filter(i => Number.isInteger(i) && PETS[i]).slice(0, INV_MAX);
    if (Array.isArray(o.dex)) d.dex = [...new Set(o.dex.filter(i => Number.isInteger(i) && PETS[i]))];
    d.done = !!o.done;
  } catch (e) { logWarn(); }
  return d;
}

let loaded = false, saveTimer = 0;
async function loadGame() {
  let str = '';
  try {
    if (IN_YT) str = await YT.game.loadData();
    else str = localStorage.getItem(KEY) || '';
  } catch (e) { logWarn(); }
  loaded = true;
  return parseSave(str);
}
async function saveGame() {
  if (!loaded) return; // YouTube rejects saves made before loadData finishes.
  clearTimeout(saveTimer); saveTimer = 0;
  S.t = Date.now();
  const str = JSON.stringify(S);
  try {
    if (IN_YT) await YT.game.saveData(str);
    else localStorage.setItem(KEY, str);
  } catch (e) { logWarn(); }
}
function saveSoon() { if (!saveTimer && !paused) saveTimer = setTimeout(saveGame, 1200); }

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
  curl: () => tone(320 + Math.random() * 60, 0.09, 'triangle', 0.06, 120),
  throw: () => tone(180, 0.7, 'sawtooth', 0.04, 900),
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
  s = Math.max(0.45, Math.min(1.7, W / 430, (H - barH - hudH - 20) / 230));
  groundY = H - barH - 30 * s - 6;
  heroX = W * (W > H * 1.2 ? 0.42 : 0.38);
  padX = Math.min(W - 50 * s, heroX + 125 * s);
  PX = Math.max(160, H * 0.45);
  $('toast').style.top = hudH + 8 + 'px';
}

// ---------- Drawing helpers ----------
function rr(x, y, w, h, r) {
  cx.beginPath(); cx.moveTo(x + r, y); cx.arcTo(x + w, y, x + w, y + h, r); cx.arcTo(x + w, y + h, x, y + h, r);
  cx.arcTo(x, y + h, x, y, r); cx.arcTo(x, y, x + w, y, r); cx.closePath();
}
function circ(c, x, y, r) { c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); }
function ell(c, x, y, rx, ry, rot = 0) { c.beginPath(); c.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2); c.fill(); }
function hex2rgb(h) { const n = parseInt(h.slice(1), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; }
function mix(a, b, t) { const A = hex2rgb(a), B = hex2rgb(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`; }
function shade(h, t) { return t < 0 ? mix(h, '#000000', -t) : mix(h, '#ffffff', t); }
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lg = h => Math.log10(Math.max(0, h) + 1);

// Pet drawing. opts.sil draws a dark silhouette for undiscovered pets.
function drawPet(c, p, x, y, r, t = 0, opts = {}) {
  const col = opts.sil ? '#3b3360' : p.c, dk = opts.sil ? '#2a2347' : shade(p.c, -0.35);
  c.save(); c.translate(x, y);
  c.lineWidth = Math.max(1, r * 0.09); c.strokeStyle = dk; c.fillStyle = col;
  const sq = 1 + Math.sin(t * 6) * 0.04;
  // Parts behind the body
  if (p.s === 'bunny') { for (const sd of [-1, 1]) { c.fillStyle = col; ell(c, sd * r * 0.38, -r * 1.15, r * 0.22, r * 0.62, sd * 0.15); c.stroke(); if (!opts.sil) { c.fillStyle = '#ffb3c7'; ell(c, sd * r * 0.38, -r * 1.12, r * 0.1, r * 0.4, sd * 0.15); } } }
  if (p.s === 'cat') { c.fillStyle = col; for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * r * 0.85, -r * 0.35); c.lineTo(sd * r * 0.6, -r * 1.15); c.lineTo(sd * r * 0.1, -r * 0.75); c.closePath(); c.fill(); c.stroke(); } }
  if (p.s === 'bird' || p.s === 'dragon') { c.fillStyle = opts.sil ? col : shade(p.c, -0.12); const fl = Math.sin(t * 10) * 0.35; for (const sd of [-1, 1]) { ell(c, sd * r * 0.95, -r * 0.1, r * 0.55, r * 0.3, sd * (0.5 + fl)); c.stroke(); } }
  if (p.s === 'fish') { c.fillStyle = col; c.beginPath(); c.moveTo(r * 0.8, 0); c.lineTo(r * 1.45, -r * 0.55); c.lineTo(r * 1.45, r * 0.55); c.closePath(); c.fill(); c.stroke(); c.beginPath(); c.moveTo(-r * 0.3, -r * 0.8); c.lineTo(r * 0.2, -r * 1.3); c.lineTo(r * 0.4, -r * 0.75); c.fill(); c.stroke(); }
  if (p.s === 'alien') { c.fillStyle = col; for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * r * 0.3, -r * 0.8); c.lineTo(sd * r * 0.55, -r * 1.4); c.stroke(); circ(c, sd * r * 0.55, -r * 1.45, r * 0.16); } }
  if (p.s === 'bot') { c.beginPath(); c.moveTo(0, -r * 0.85); c.lineTo(0, -r * 1.35); c.stroke(); c.fillStyle = opts.sil ? col : '#ff5d3a'; circ(c, 0, -r * 1.4, r * 0.16); }
  if (p.s === 'dragon') { c.fillStyle = opts.sil ? col : '#fff4d6'; for (const sd of [-1, 1]) { c.beginPath(); c.moveTo(sd * r * 0.25, -r * 0.85); c.lineTo(sd * r * 0.5, -r * 1.35); c.lineTo(sd * r * 0.6, -r * 0.75); c.closePath(); c.fill(); c.stroke(); } }
  // Body
  c.fillStyle = col;
  if (p.s === 'star') {
    c.beginPath();
    for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rad = i % 2 ? r * 0.55 : r * 1.1; c.lineTo(Math.cos(a) * rad, Math.sin(a) * rad); }
    c.closePath(); c.fill(); c.stroke();
  } else if (p.s === 'bot') {
    c.beginPath(); const w = r * 1.7, h = r * 1.6; c.roundRect ? c.roundRect(-w / 2, -h / 2, w, h, r * 0.35) : c.rect(-w / 2, -h / 2, w, h); c.fill(); c.stroke();
  } else if (p.s === 'blob') {
    c.beginPath(); c.ellipse(0, r * 0.1, r * 1.05 * sq, r * 0.9 / sq, 0, 0, Math.PI * 2); c.fill(); c.stroke();
  } else {
    c.beginPath(); c.arc(0, 0, r, 0, Math.PI * 2); c.fill(); c.stroke();
  }
  if (opts.sil) { c.restore(); return; }
  // Shine
  c.fillStyle = 'rgba(255,255,255,.35)'; ell(c, -r * 0.35, -r * 0.4, r * 0.28, r * 0.17, -0.6);
  // Face
  const ey = p.s === 'star' ? -r * 0.05 : -r * 0.1;
  if (p.s === 'bot') {
    c.fillStyle = '#1b1340'; c.beginPath(); c.roundRect ? c.roundRect(-r * 0.6, -r * 0.4, r * 1.2, r * 0.5, r * 0.15) : c.rect(-r * 0.6, -r * 0.4, r * 1.2, r * 0.5); c.fill();
    c.fillStyle = '#7af0ff'; circ(c, -r * 0.28, -r * 0.15, r * 0.12); circ(c, r * 0.28, -r * 0.15, r * 0.12);
  } else {
    const eyes = p.s === 'alien' ? [-0.38, 0, 0.38] : [-0.33, 0.33];
    for (const ex of eyes) {
      c.fillStyle = '#fff'; circ(c, ex * r, ey, r * 0.2);
      c.fillStyle = '#1b1340'; circ(c, ex * r + r * 0.03, ey + r * 0.02, r * 0.11);
      c.fillStyle = '#fff'; circ(c, ex * r - r * 0.02, ey - r * 0.04, r * 0.04);
    }
    c.fillStyle = 'rgba(255,90,120,.35)'; circ(c, -r * 0.55, r * 0.22, r * 0.12); circ(c, r * 0.55, r * 0.22, r * 0.12);
  }
  if (p.s === 'bird') { c.fillStyle = '#ff9a1f'; c.beginPath(); c.moveTo(-r * 0.16, r * 0.12); c.lineTo(r * 0.16, r * 0.12); c.lineTo(0, r * 0.38); c.closePath(); c.fill(); }
  else if (p.s !== 'bot') { c.strokeStyle = '#1b1340'; c.lineWidth = Math.max(1, r * 0.07); c.beginPath(); c.arc(0, r * 0.15, r * 0.18, 0.15 * Math.PI, 0.85 * Math.PI); c.stroke(); }
  c.restore();
}

function drawEgg(x, y, r, rot, crack = 0) {
  cx.save(); cx.translate(x, y); cx.rotate(rot);
  const g = cx.createRadialGradient(-r * 0.3, -r * 0.5, r * 0.1, 0, 0, r * 1.3);
  g.addColorStop(0, '#ffffff'); g.addColorStop(0.6, '#fff3c4'); g.addColorStop(1, '#f0c45a');
  cx.fillStyle = g; cx.strokeStyle = '#b8862a'; cx.lineWidth = Math.max(1, r * 0.08);
  cx.beginPath(); cx.ellipse(0, 0, r * 0.8, r, 0, 0, Math.PI * 2); cx.fill(); cx.stroke();
  cx.fillStyle = '#ff9ad5'; circ(cx, -r * 0.3, -r * 0.2, r * 0.13); circ(cx, r * 0.3, r * 0.25, r * 0.16);
  cx.fillStyle = '#6fd0ff'; circ(cx, r * 0.25, -r * 0.45, r * 0.1); circ(cx, -r * 0.25, r * 0.5, r * 0.11);
  if (crack > 0) {
    cx.strokeStyle = '#6b4a10'; cx.lineWidth = Math.max(1.5, r * 0.07); cx.beginPath();
    const n = Math.ceil(crack * 6);
    cx.moveTo(-r * 0.75, -r * 0.05);
    for (let i = 1; i <= n; i++) cx.lineTo(-r * 0.75 + i * r * 0.25, i % 2 ? -r * 0.25 : r * 0.05);
    cx.stroke();
  }
  cx.restore();
}

// Hero: curl is 0..1. mode 'curl' or 'raise' (holding the egg up).
function drawHero(x, y, k, curl, mode) {
  cx.save(); cx.translate(x, y); cx.scale(k, k);
  const bulk = 1 + Math.min(0.9, lg(S.strength) * 0.09);
  const skin = '#ffcf9e', skinD = '#d99a62', top = '#ff5d3a';
  cx.lineJoin = 'round'; cx.lineCap = 'round';
  cx.fillStyle = 'rgba(0,0,0,.18)'; ell(cx, 0, 2, 42, 7);
  // Legs and shoes
  cx.fillStyle = skin; rr(-20, -50, 14, 46, 6); cx.fill(); rr(6, -50, 14, 46, 6); cx.fill();
  cx.fillStyle = '#ffffff'; rr(-25, -9, 23, 11, 5); cx.fill(); rr(2, -9, 23, 11, 5); cx.fill();
  cx.fillStyle = '#2b2d42'; rr(-25, -2, 23, 4, 2); cx.fill(); rr(2, -2, 23, 4, 2); cx.fill();
  // Shorts
  cx.fillStyle = '#2b3a8f'; rr(-24, -64, 48, 28, 9); cx.fill();
  cx.fillStyle = '#ffc83d'; cx.fillRect(-24, -60, 48, 4);
  // Torso
  cx.fillStyle = top; cx.beginPath();
  cx.moveTo(-21 * bulk, -60); cx.quadraticCurveTo(-31 * bulk, -98, -27 * bulk, -114);
  cx.lineTo(27 * bulk, -114); cx.quadraticCurveTo(31 * bulk, -98, 21 * bulk, -60); cx.closePath(); cx.fill();
  cx.fillStyle = 'rgba(255,255,255,.9)'; cx.font = 'bold 13px ui-rounded, system-ui, sans-serif'; cx.textAlign = 'center'; cx.fillText('EGG', 0, -86);
  // Head
  cx.fillStyle = skin; rr(-7, -126, 14, 14, 4); cx.fill();
  circ(cx, 0, -136, 21);
  cx.fillStyle = '#5a3418'; cx.beginPath(); cx.arc(0, -140, 21, Math.PI * 1.05, Math.PI * 1.95); cx.fill();
  cx.fillStyle = '#2f86ff'; rr(-21, -147, 42, 8, 4); cx.fill();
  cx.fillStyle = '#1b1340'; circ(cx, -7, -134, 2.8); circ(cx, 7, -134, 2.8);
  cx.strokeStyle = '#1b1340'; cx.lineWidth = 2.4; cx.beginPath();
  if (curl > 0.5 && mode === 'curl') { cx.moveTo(-6, -124); cx.lineTo(6, -124); } else cx.arc(0, -128, 6, 0.15 * Math.PI, 0.85 * Math.PI);
  cx.stroke();
  // Arms
  for (const sd of [-1, 1]) {
    const shX = sd * 26 * bulk, shY = -108;
    let elX, elY, th;
    const raising = mode === 'raise' && sd === 1;
    if (raising) { elX = shX + 8; elY = shY - 26; th = -Math.PI / 2 - 0.1; }
    else { elX = sd * 31 * bulk; elY = -80; th = Math.PI / 2 - sd * curl * Math.PI * 0.82; }
    const flex = raising ? 0.2 : curl;
    // Upper arm with bicep
    cx.strokeStyle = skin; cx.lineWidth = 15 * bulk; cx.beginPath(); cx.moveTo(shX, shY); cx.lineTo(elX, elY); cx.stroke();
    cx.fillStyle = skin; ell(cx, (shX + elX) / 2 + sd * 3, (shY + elY) / 2, 9 * bulk * (1 + 0.4 * flex), 12 * bulk, 0);
    cx.strokeStyle = skinD; cx.lineWidth = 1.5; cx.beginPath(); cx.ellipse((shX + elX) / 2 + sd * 3, (shY + elY) / 2, 9 * bulk * (1 + 0.4 * flex), 12 * bulk, 0, Math.PI * 1.2, Math.PI * 1.8); cx.stroke();
    // Forearm
    const hx = elX + Math.cos(th) * 27, hy = elY + Math.sin(th) * 27;
    cx.strokeStyle = skin; cx.lineWidth = 12 * Math.sqrt(bulk); cx.beginPath(); cx.moveTo(elX, elY); cx.lineTo(hx, hy); cx.stroke();
    cx.fillStyle = skin; circ(cx, hx, hy, 7);
    // Dumbbell in each hand unless holding the egg
    if (!raising) {
      const col = DB[S.up.db][2];
      cx.save(); cx.translate(hx, hy); cx.rotate(th + Math.PI / 2);
      cx.fillStyle = '#3a3a48'; rr(-12, -2.5, 24, 5, 2); cx.fill();
      cx.fillStyle = col; cx.strokeStyle = shade(col, -0.4); cx.lineWidth = 1.5;
      rr(-15, -10, 7, 20, 3); cx.fill(); cx.stroke(); rr(8, -10, 7, 20, 3); cx.fill(); cx.stroke();
      cx.restore();
    }
  }
  cx.restore();
  return { hx: x + (26 * bulk + 8) * k, hy: y + (-108 - 26 - 27) * k };
}

// ---------- Scenery ----------
const SCN = [
  { L: 1.5, x: 0.07, k: 'tree' }, { L: 1.3, x: 0.94, k: 'tree' }, { L: 1.15, x: 0.2, k: 'tree', sm: 1 },
  { L: 2.0, x: 0.18, k: 'cloud', sz: 1 }, { L: 2.25, x: 0.8, k: 'cloud', sz: 1.3 }, { L: 2.55, x: 0.42, k: 'cloud', sz: 0.9 }, { L: 2.75, x: 0.12, k: 'cloud', sz: 1.1 },
  { L: 2.95, x: 0.72, k: 'plane' }, { L: 3.65, x: 0.24, k: 'balloon' }, { L: 4.35, x: 0.74, k: 'sat' },
  { L: 5.0, x: 0.26, k: 'planet', c: '#d7d6e6', r: 70, cr: 1 }, { L: 5.7, x: 0.74, k: 'planet', c: '#e0603a', r: 58 },
  { L: 6.4, x: 0.28, k: 'ring', c: '#e8c27a', r: 62 }, { L: 7.1, x: 0.55, k: 'neb' }, { L: 7.8, x: 0.7, k: 'burst' }, { L: 8.5, x: 0.4, k: 'galaxy' },
];
const STARS = Array.from({ length: 140 }, () => [Math.random(), Math.random(), Math.random() * 1.4 + 0.4, Math.random() * 6]);

function skyAt(camL) {
  // Fractional zone index from the camera's log height.
  const Ls = ZONES.map(z => lg(z.h));
  let i = 0; while (i < Ls.length - 1 && camL >= Ls[i + 1]) i++;
  const f = i < Ls.length - 1 ? clamp((camL - Ls[i]) / (Ls[i + 1] - Ls[i]), 0, 1) : 0;
  const a = ZONES[i].sky, b = ZONES[Math.min(i + 1, ZONES.length - 1)].sky;
  return [mix(a[0], b[0], f), mix(a[1], b[1], f)];
}

function drawCloud(x, y, k) {
  cx.fillStyle = 'rgba(255,255,255,.92)';
  circ(cx, x, y, 26 * k); circ(cx, x + 28 * k, y + 6 * k, 22 * k); circ(cx, x - 28 * k, y + 8 * k, 18 * k); circ(cx, x + 8 * k, y - 14 * k, 20 * k);
  rr(x - 44 * k, y + 4 * k, 92 * k, 22 * k, 11 * k); cx.fill();
}

function drawScenery(camL, t) {
  const yOf = L => groundY - (L - camL) * PX;
  for (const o of SCN) {
    const y = yOf(o.L), x = o.x * W, k = s;
    if (y < -260 * k || y > H + 260 * k) continue;
    if (o.k === 'tree') {
      const base = yOf(0), sz = (o.sm ? 0.7 : 1) * k;
      cx.fillStyle = '#7a4a2a'; cx.fillRect(x - 9 * sz, y, 18 * sz, base - y);
      cx.fillStyle = '#3fa34d'; circ(cx, x, y, 48 * sz); circ(cx, x - 34 * sz, y + 24 * sz, 34 * sz); circ(cx, x + 34 * sz, y + 24 * sz, 34 * sz);
      cx.fillStyle = '#56c262'; circ(cx, x - 12 * sz, y - 12 * sz, 26 * sz);
    } else if (o.k === 'cloud') drawCloud(x + Math.sin(t * 0.3 + o.L) * 10 * k, y, o.sz * k * 1.2);
    else if (o.k === 'plane') {
      const px = ((x + t * 40 * k) % (W + 200)) - 100;
      cx.fillStyle = '#ffffff'; rr(px - 40 * k, y - 7 * k, 80 * k, 14 * k, 7 * k); cx.fill();
      cx.fillStyle = '#ff5d3a'; cx.beginPath(); cx.moveTo(px - 5 * k, y); cx.lineTo(px - 25 * k, y + 26 * k); cx.lineTo(px + 5 * k, y); cx.fill();
      cx.beginPath(); cx.moveTo(px - 32 * k, y); cx.lineTo(px - 44 * k, y - 18 * k); cx.lineTo(px - 26 * k, y); cx.fill();
      cx.fillStyle = '#6fd0ff'; for (let i = 0; i < 5; i++) circ(cx, px - 10 * k + i * 9 * k, y - 1 * k, 2.4 * k);
    } else if (o.k === 'balloon') {
      cx.strokeStyle = 'rgba(255,255,255,.7)'; cx.lineWidth = 1.5; cx.beginPath(); cx.moveTo(x, y + 30 * k); cx.lineTo(x, y + 70 * k); cx.stroke();
      cx.fillStyle = '#ffffff'; ell(cx, x, y, 24 * k, 30 * k); cx.fillStyle = '#ffc83d'; rr(x - 7 * k, y + 68 * k, 14 * k, 10 * k, 2 * k); cx.fill();
    } else if (o.k === 'sat') {
      cx.save(); cx.translate(x, y); cx.rotate(Math.sin(t * 0.5) * 0.3);
      cx.fillStyle = '#2f86ff'; cx.fillRect(-62 * k, -10 * k, 40 * k, 20 * k); cx.fillRect(22 * k, -10 * k, 40 * k, 20 * k);
      cx.fillStyle = '#d0d6e0'; rr(-18 * k, -16 * k, 36 * k, 32 * k, 5 * k); cx.fill();
      cx.fillStyle = '#ffc83d'; circ(cx, 0, 0, 6 * k); cx.restore();
    } else if (o.k === 'planet' || o.k === 'ring') {
      const r = o.r * k;
      if (o.k === 'ring') { cx.strokeStyle = 'rgba(255,230,170,.8)'; cx.lineWidth = 7 * k; cx.beginPath(); cx.ellipse(x, y, r * 1.8, r * 0.45, -0.25, Math.PI, Math.PI * 2); cx.stroke(); }
      const g = cx.createRadialGradient(x - r * 0.4, y - r * 0.4, r * 0.1, x, y, r);
      g.addColorStop(0, shade(o.c, 0.35)); g.addColorStop(1, shade(o.c, -0.3)); cx.fillStyle = g; circ(cx, x, y, r);
      if (o.cr) { cx.fillStyle = 'rgba(0,0,0,.12)'; circ(cx, x - r * 0.3, y + r * 0.1, r * 0.2); circ(cx, x + r * 0.35, y - r * 0.3, r * 0.14); circ(cx, x + r * 0.2, y + r * 0.45, r * 0.1); }
      if (o.k === 'ring') { cx.strokeStyle = 'rgba(255,230,170,.9)'; cx.lineWidth = 7 * k; cx.beginPath(); cx.ellipse(x, y, r * 1.8, r * 0.45, -0.25, 0, Math.PI); cx.stroke(); }
    } else if (o.k === 'neb') {
      for (const [dx, dy, r, c] of [[-80, 0, 90, 'rgba(255,90,200,.28)'], [40, -30, 110, 'rgba(120,80,255,.28)'], [90, 40, 70, 'rgba(80,220,255,.22)']]) { cx.fillStyle = c; circ(cx, x + dx * k, y + dy * k, r * k); }
    } else if (o.k === 'burst') {
      for (let i = 0; i < 7; i++) { const a = i * 0.9, d = (20 + i * 14) * k; cx.fillStyle = i % 2 ? '#fff07a' : '#7af0ff'; circ(cx, x + Math.cos(a) * d, y + Math.sin(a) * d, (5 - i * 0.4) * k * (1 + 0.3 * Math.sin(t * 3 + i))); }
    } else if (o.k === 'galaxy') {
      cx.save(); cx.translate(x, y); cx.rotate(t * 0.15);
      for (let i = 0; i < 160; i++) { const a = i * 0.25, d = i * 0.8 * k; cx.fillStyle = i % 3 ? 'rgba(200,180,255,.8)' : 'rgba(255,240,180,.9)'; circ(cx, Math.cos(a) * d, Math.sin(a) * d * 0.55, 2 * k); circ(cx, -Math.cos(a) * d, -Math.sin(a) * d * 0.55, 2 * k); }
      cx.fillStyle = '#fff6d0'; circ(cx, 0, 0, 10 * k); cx.restore();
    }
  }
}

function drawGround(camL, t) {
  const off = camL * PX;
  if (groundY + off - 200 * s > H) return;
  cx.save(); cx.translate(0, off);
  // Sun
  cx.fillStyle = 'rgba(255,230,120,.9)'; circ(cx, W * 0.84, Math.max(110, groundY - H * 0.5), 30 * s);
  // Hills
  cx.fillStyle = '#8fdc7a'; ell(cx, W * 0.2, groundY + 10, W * 0.45, 70 * s); ell(cx, W * 0.85, groundY + 10, W * 0.4, 55 * s);
  // Grass
  cx.fillStyle = '#5cc14d'; cx.fillRect(0, groundY, W, H - groundY + 10);
  cx.fillStyle = '#4aab3e'; cx.fillRect(0, groundY, W, 6 * s);
  // Weight rack on the left
  const rx = heroX - 110 * s;
  if (rx > 10) {
    cx.fillStyle = '#3a3a48'; cx.fillRect(rx - 4 * s, groundY - 70 * s, 8 * s, 70 * s); cx.fillRect(rx - 26 * s, groundY - 6 * s, 52 * s, 6 * s);
    for (let i = 0; i < 3; i++) { cx.fillStyle = DB[Math.min(i, S.up.db)][2]; rr(rx - 22 * s, groundY - (60 - i * 18) * s, 44 * s, 9 * s, 4 * s); cx.fill(); }
  }
  // Mat
  cx.fillStyle = '#2f86ff'; rr(heroX - 55 * s, groundY - 4 * s, 110 * s, 10 * s, 5 * s); cx.fill();
  // Launch pad
  cx.fillStyle = '#3a3a48'; rr(padX - 34 * s, groundY - 10 * s, 68 * s, 14 * s, 6 * s); cx.fill();
  cx.fillStyle = '#ffc83d'; for (let i = 0; i < 4; i++) cx.fillRect(padX - 28 * s + i * 16 * s, groundY - 8 * s, 8 * s, 4 * s);
  cx.restore();
}

function drawTeamPets(camL, t) {
  const off = camL * PX;
  const n = TEAM.length;
  if (!n) return;
  const span = Math.min(W - 40, 560 * s), x0 = (W - span) / 2;
  for (let i = 0; i < n; i++) {
    const p = PETS[TEAM[i]], x = x0 + span * (i + 0.5) / n, hop = Math.abs(Math.sin(t * 2.6 + i * 1.3)) * 6 * s;
    drawPet(cx, p, x, groundY + 18 * s + off - hop, 11 * s, t + i);
  }
}

// ---------- Effects ----------
const floats = [], parts = [];
function floatText(x, y, txt, col = '#fff') { floats.push({ x, y, txt, col, life: 1 }); if (floats.length > 30) floats.shift(); }
function confetti(x, y, n, cols) { for (let i = 0; i < n; i++) parts.push({ x, y, vx: (Math.random() - 0.5) * 420, vy: -Math.random() * 420 - 120, life: 1.6, c: cols[i % cols.length], r: 3 + Math.random() * 4 }); }

// ---------- Throw sequence ----------
// Phases: raise -> up -> peak -> down -> hatch -> card
let T = null, curlAnim = 0, autoPhase = 0, autoAcc = 0, time = 0;
function startThrow() {
  if (T || paused || !ready) return;
  const h = Math.round(predH() * (0.9 + Math.random() * 0.2));
  const z = zoneOf(h);
  T = { ph: 'raise', t: 0, h, z, d: 1.5 + 0.38 * lg(h), fast: 1, alt: 0 };
  sfx.throw();
  $('toast').classList.remove('on');
  updateButtons();
}
function phaseLen() {
  switch (T.ph) { case 'raise': return 0.35; case 'up': return T.d; case 'peak': return 1.0; case 'down': return 1.2; case 'hatch': return 1.3; default: return Infinity; }
}
function nextPhase() {
  const order = ['raise', 'up', 'peak', 'down', 'hatch', 'card'];
  T.ph = order[order.indexOf(T.ph) + 1]; T.t = 0;
  if (T.ph === 'peak') { showToast(`${ZONES[T.z].n}! ${fmtM(T.h)}`, 1400); tone(880, 0.2, 'triangle', 0.06); }
  if (T.ph === 'hatch') sfx.land();
  if (T.ph === 'card') finishThrow();
}
function finishThrow() {
  const p = rollPet(T.z);
  const oldBest = S.best;
  S.throws++;
  if (T.h > S.best) S.best = T.h;
  const isNew = addPet(p);
  sfx.hatch(p.r);
  if (p.r >= 2) confetti(W / 2, H * 0.45, p.r === 3 ? 80 : 40, ['#ffc83d', '#ff5d3a', '#7af0ff', '#a443ff', '#ffffff']);
  saveGame();
  if (S.best > oldBest && YT) ytCall(() => YT.engagement.sendScore({ value: Math.floor(S.best) }).catch(() => {}));
  showCard(p, isNew, oldBest);
}

// ---------- Actions ----------
function curl() {
  if (paused || !ready) return;
  if (T) { if (['up', 'peak', 'down'].includes(T.ph)) T.fast = 3; return; }
  S.strength += gain(); S.curls++;
  curlAnim = 0.0001;
  sfx.curl();
  floatText(heroX + (Math.random() * 60 - 30) * s, groundY - 175 * s, '+' + fmt(gain()), '#ffffff');
  saveSoon();
}
function canBuy(k) { const l = S.up[k]; return l < UP[k].max && S.coins >= UP[k].cost(l); }
function buy(k) {
  if (!canBuy(k)) { sfx.no(); return; }
  S.coins -= UP[k].cost(S.up[k]); S.up[k]++;
  refreshTeam(); sfx.buy(); saveGame();
  renderSheet(); updateButtons(); updateHud(true);
}

// ---------- UI ----------
const ui = { coins: $('coins'), rate: $('rate'), str: $('str'), best: $('best'), curlsub: $('curlsub'), throwsub: $('throwsub'),
  goaltxt: $('goaltxt'), goalfill: $('goalfill'), upDot: $('upDot'), petDot: $('petDot'), curl: $('curl'), throw: $('throw') };
let toastT = 0, sheetMode = null, hudT = 0, seenDex = 0;
function showToast(msg, ms = 2200) { const el = $('toast'); el.textContent = msg; el.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove('on'), ms); }
function updateButtons() {
  const busy = !!T;
  ui.throw.disabled = busy || !ready;
  ui.curlsub.textContent = busy ? 'Tap to speed up' : `+${fmt(gain())} strength`;
  const h = predH();
  ui.throwsub.textContent = busy ? 'Egg in flight…' : `~${fmtM(h)} · ${ZONES[zoneOf(h)].n}`;
}
function updateHud(force) {
  ui.coins.textContent = fmt(S.coins);
  ui.rate.textContent = fmt(INC) + '/sec';
  ui.str.textContent = fmt(S.strength);
  ui.best.textContent = fmtM(S.best);
  const h = predH(), z = zoneOf(h);
  if (z < ZONES.length - 1) {
    const a = lg(ZONES[z].h), b = lg(ZONES[z + 1].h);
    ui.goaltxt.textContent = `Next place: ${ZONES[z + 1].n} at ${fmtM(ZONES[z + 1].h)}`;
    ui.goalfill.style.width = clamp((lg(h) - a) / (b - a), 0, 1) * 100 + '%';
  } else {
    ui.goaltxt.textContent = S.done ? 'Every pet found. You conquered the universe!' : 'You can reach the Edge of the Universe!';
    ui.goalfill.style.width = '100%';
  }
  ui.upDot.classList.toggle('on', Object.keys(UP).some(canBuy));
  ui.petDot.classList.toggle('on', S.dex.length > seenDex);
  if (!T) updateButtons();
  if (sheetMode === 'up') refreshBuyButtons();
}

function upDesc(k, l) {
  switch (k) {
    case 'db': return `${DB[l][0]}: +${fmt(DB[l][1])} per curl` + (l < UP.db.max ? ` → ${DB[l + 1][0]}: +${fmt(DB[l + 1][1])}` : '');
    case 'auto': return l ? `${l} free curl${l > 1 ? 's' : ''} every second` : 'Curls for you, even while you rest';
    case 'arm': return `Throws ×${(1.3 ** l).toFixed(2)} higher` + (l < UP.arm.max ? ` → ×${(1.3 ** (l + 1)).toFixed(2)}` : '');
    case 'slots': return `${3 + l} pets earn coins at once`;
    case 'luck': { const w = rarWeights(); return `${((1 - w[0] / w.reduce((a, b) => a + b, 0)) * 100).toFixed(1)}% chance of Rare or better`; }
    case 'magnet': return `Coins ×${(1.25 ** l).toFixed(2)}` + (l < UP.magnet.max ? ` → ×${(1.25 ** (l + 1)).toFixed(2)}` : '');
  }
  return '';
}
function renderSheet() {
  if (!sheetMode) return;
  const list = $('sheetList');
  if (sheetMode === 'up') {
    $('sheetTitle').textContent = 'Upgrades';
    $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
    list.innerHTML = Object.keys(UP).map(k => {
      const l = S.up[k], max = l >= UP[k].max;
      return `<div class="row">${ICONS[k]}<div><h3>${UP[k].n}<span>Lv ${l}/${UP[k].max}</span></h3><p>${upDesc(k, l)}</p></div>
        <button class="buy" data-k="${k}" ${max || !canBuy(k) ? 'disabled' : ''}>${max ? 'Maxed' : `<span class="coin"></span>${fmt(UP[k].cost(l))}`}</button></div>`;
    }).join('');
  } else {
    seenDex = S.dex.length;
    $('sheetTitle').textContent = 'Pets';
    $('sheetSub').textContent = `Found ${S.dex.length} of ${PETS.length} · team earns ${fmt(INC)}/sec`;
    const counts = {}; S.inv.forEach(id => counts[id] = (counts[id] || 0) + 1);
    const cell = (id, extra = '') => {
      const p = PETS[id], known = S.dex.includes(id);
      return `<div class="pet"><canvas data-p="${id}" data-sil="${known ? 0 : 1}" width="112" height="112"></canvas>${known
        ? `<b>${p.n}</b><i style="color:${RAR[p.r].c}">${RAR[p.r].n}</i>${extra}${counts[id] > 1 ? `<span class="n">×${counts[id]}</span>` : ''}`
        : '<b class="lock">???</b>'}</div>`;
    };
    let html = `<h4>Your team <span>${TEAM.length}/${slots()} slots</span></h4>`;
    html += TEAM.length ? `<div class="grid">${TEAM.map(id => cell(id, `<i>+${fmt(PETS[id].inc * coinMult())}/s</i>`)).join('')}</div>`
      : '<p style="margin:4px;font-weight:600;color:#5a5180">Throw your egg to hatch your first pet. Your best pets join the team automatically.</p>';
    const reach = zoneOf(S.best);
    ZONES.forEach((z, zi) => {
      html += `<h4>${z.n} <span>${zi <= reach ? `${PETS.filter(p => p.z === zi && S.dex.includes(p.id)).length}/4 found` : `Throw ${fmtM(z.h)} to unlock`}</span></h4>`;
      html += `<div class="grid">${[0, 1, 2, 3].map(r => cell(zi * 4 + r)).join('')}</div>`;
    });
    if (S.dex.length === PETS.length) html = `<p style="margin:4px;font-weight:700;color:#ff5d3a">You found every pet in the universe! Keep training to max out every upgrade.</p>` + html;
    list.innerHTML = html;
    list.querySelectorAll('canvas[data-p]').forEach(c => {
      const g = c.getContext('2d'); drawPet(g, PETS[+c.dataset.p], 56, 64, 30, 0, { sil: c.dataset.sil === '1' });
    });
  }
}
function refreshBuyButtons() {
  $('sheetSub').textContent = `You have ${fmt(S.coins)} coins`;
  document.querySelectorAll('.buy').forEach(b => { b.disabled = S.up[b.dataset.k] >= UP[b.dataset.k].max || !canBuy(b.dataset.k); });
}
function openSheet(mode) { sheetMode = mode; renderSheet(); $('sheet').classList.add('on'); $('closeSheet').focus(); updateHud(); }
function closeSheet() { sheetMode = null; $('sheet').classList.remove('on'); }

let cardOpen = false;
function showCard(p, isNew, oldBest) {
  cardOpen = true;
  $('cardWhere').textContent = `From ${ZONES[p.z].n} · ${fmtM(T.h)}${T.h > oldBest && S.throws > 1 ? ' · new best!' : ''}`;
  $('cardNew').style.display = isNew ? '' : 'none';
  const g = $('cardPet').getContext('2d');
  g.clearRect(0, 0, 300, 300);
  const glow = g.createRadialGradient(150, 160, 10, 150, 160, 140);
  glow.addColorStop(0, RAR[p.r].c + 'aa'); glow.addColorStop(1, RAR[p.r].c + '00');
  g.fillStyle = glow; g.fillRect(0, 0, 300, 300);
  drawPet(g, p, 150, 170, 72, 0);
  $('cardName').textContent = p.n;
  $('cardRar').textContent = RAR[p.r].n; $('cardRar').style.background = RAR[p.r].c;
  $('cardInc').textContent = `Earns ${fmt(p.inc * coinMult())} coins/sec`;
  $('cardTeam').textContent = TEAM.includes(p.id) ? `Joined your team · team earns ${fmt(INC)}/sec` : 'Your team is stronger, so this one rests in your collection';
  $('cardwrap').classList.add('on');
  $('collect').focus();
}
function collect() {
  if (!cardOpen) return;
  cardOpen = false; $('cardwrap').classList.remove('on');
  T = null; updateButtons(); updateHud(true);
  if (S.dex.length === PETS.length && !S.done) {
    S.done = true; saveGame();
    showToast('You found all 48 pets in the universe! That is every pet in the game. Keep maxing your upgrades.', 5000);
  } else if (S.throws === 1) showToast('Your pet earns coins every second. Spend them on Upgrades!', 3500);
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
      if (!T) floatText(heroX + 40 * s, groundY - 160 * s, '+' + fmt(n * gain()), '#ffe27a');
    }
    autoPhase += dt * Math.min(S.up.auto, 3) * 0.9;
  }
  if (curlAnim > 0) { curlAnim += dt / 0.28; if (curlAnim >= 1) curlAnim = 0; }
  if (T) {
    T.t += dt * (['up', 'peak', 'down'].includes(T.ph) ? T.fast : 1);
    if (T.ph === 'hatch' && Math.floor(T.t * 4) !== Math.floor((T.t - dt) * 4)) sfx.crack();
    if (T.t >= phaseLen()) nextPhase();
    if (T && T.ph === 'up') { const p = clamp(T.t / T.d, 0, 1); T.alt = T.h * (1 - (1 - p) ** 3); }
    else if (T && T.ph === 'peak') T.alt = T.h;
    else if (T && T.ph === 'down') { const p = clamp(T.t / 1.2, 0, 1); T.alt = T.h * (1 - p * p); }
    else if (T) T.alt = 0;
  }
  for (const f of floats) { f.life -= dt; f.y -= 50 * dt; }
  while (floats.length && floats[0].life <= 0) floats.shift();
  for (const p of parts) { p.life -= dt; p.vy += 600 * dt; p.x += p.vx * dt; p.y += p.vy * dt; }
  for (let i = parts.length - 1; i >= 0; i--) if (parts[i].life <= 0) parts.splice(i, 1);
  hudT -= dt; if (hudT <= 0) { hudT = 0.2; updateHud(); }
}

function draw() {
  cx.setTransform(DPR, 0, 0, DPR, 0, 0);
  const flying = T && ['up', 'peak', 'down'].includes(T.ph);
  const eggL = flying ? lg(T.alt) : 0;
  const eggBaseY = groundY - 160 * s;
  const camL = flying ? Math.max(0, eggL - (eggBaseY - H * 0.42) / PX) : 0;
  // Sky
  const [top, bot] = skyAt(camL);
  const g = cx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, top); g.addColorStop(1, bot);
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);
  const starA = clamp((camL - 3.4) / 1.2, 0, 1);
  if (starA > 0) {
    for (const [sx, sy, sr, tw] of STARS) {
      cx.globalAlpha = starA * (0.6 + 0.4 * Math.sin(time * 2 + tw));
      cx.fillStyle = '#fff'; circ(cx, sx * W, ((sy * H + camL * PX * 0.15) % H + H) % H, sr);
    }
    cx.globalAlpha = 1;
  }
  drawScenery(camL, time);
  drawGround(camL, time);
  // Hero and pets
  const off = camL * PX;
  if (groundY + off - 220 * s < H) {
    drawTeamPets(camL, time);
    let c = curlAnim > 0 ? Math.sin(curlAnim * Math.PI) : 0;
    if (S.up.auto && !T) c = Math.max(c, 0.5 - 0.5 * Math.cos(autoPhase * Math.PI * 2));
    const raise = T && T.ph === 'raise';
    const hand = drawHero(heroX, groundY + off, s, T ? 0 : c, raise ? 'raise' : 'curl');
    // Egg on the pad (waiting) or in the hand
    if (!T) drawEgg(padX, groundY - 26 * s + off + Math.sin(time * 3) * 1.5 * s, 17 * s, Math.sin(time * 2) * 0.05);
    else if (raise) drawEgg(hand.hx, hand.hy - 8 * s, 17 * s, 0);
  }
  // Flying egg
  if (flying) {
    const yRel = (eggL - camL) * PX;
    let ex = heroX + 34 * s, ey = eggBaseY - yRel;
    if (T.ph === 'up') ex = ex + (W / 2 - ex) * clamp(T.t / T.d * 2, 0, 1);
    else if (T.ph === 'peak') ex = W / 2;
    else { const p = clamp(T.t / 1.2, 0, 1); ex = W / 2 + (padX - W / 2) * p; ey = ey + ((groundY - 26 * s) - eggBaseY) * p; }
    if (T.ph !== 'peak') {
      cx.fillStyle = T.ph === 'up' ? 'rgba(255,200,61,.55)' : 'rgba(255,255,255,.4)';
      for (let i = 1; i <= 5; i++) circ(cx, ex + Math.sin(time * 20 + i) * 3 * s, ey + (T.ph === 'up' ? 1 : -1) * i * 12 * s, (9 - i) * s);
    }
    drawEgg(ex, ey, 20 * s, time * (T.ph === 'peak' ? 2 : 8));
    // Height readout
    cx.fillStyle = 'rgba(20,11,61,.8)'; rr(W / 2 - 90, H * 0.2 - 22, 180, 44, 22); cx.fill();
    cx.fillStyle = '#fff'; cx.font = 'bold 22px ui-rounded, system-ui, sans-serif'; cx.textAlign = 'center'; cx.textBaseline = 'middle';
    cx.fillText(fmtM(T.alt), W / 2, H * 0.2 + 1); cx.textBaseline = 'alphabetic';
  }
  // Hatching on the pad
  if (T && T.ph === 'hatch') {
    const p = T.t / 1.3, wob = Math.sin(T.t * 30) * 0.25 * p;
    drawEgg(padX, groundY - 26 * s, 20 * s, wob, p);
    if (p > 0.85) { cx.fillStyle = `rgba(255,255,255,${(p - 0.85) / 0.15})`; cx.fillRect(0, 0, W, H); }
  }
  // Floating text and confetti
  cx.textAlign = 'center'; cx.font = `bold ${Math.round(18 * Math.max(0.8, s))}px ui-rounded, system-ui, sans-serif`;
  for (const f of floats) { cx.globalAlpha = clamp(f.life, 0, 1); cx.fillStyle = 'rgba(20,11,61,.6)'; cx.fillText(f.txt, f.x + 1.5, f.y + 1.5); cx.fillStyle = f.col; cx.fillText(f.txt, f.x, f.y); }
  cx.globalAlpha = 1;
  for (const p of parts) { cx.globalAlpha = clamp(p.life, 0, 1); cx.fillStyle = p.c; cx.fillRect(p.x, p.y, p.r, p.r * 1.6); }
  cx.globalAlpha = 1;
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
$('curl').addEventListener('click', curl);
$('throw').addEventListener('click', startThrow);
$('openUp').addEventListener('click', () => openSheet('up'));
$('openPets').addEventListener('click', () => openSheet('pets'));
$('closeSheet').addEventListener('click', closeSheet);
$('sheet').addEventListener('click', e => { if (e.target.id === 'sheet') closeSheet(); });
$('sheetList').addEventListener('click', e => { const b = e.target.closest('.buy'); if (b) buy(b.dataset.k); });
$('collect').addEventListener('click', collect);
cv.addEventListener('pointerdown', e => { if (e.isPrimary) curl(); });
window.addEventListener('keydown', e => {
  if (e.key === 'Escape') { if (sheetMode) closeSheet(); return; } // never preventDefault on Escape
  if (e.repeat) return;
  const onButton = e.target instanceof HTMLButtonElement;
  if (cardOpen) { if ((e.key === 'Enter' || e.key === ' ') && !onButton) { e.preventDefault(); collect(); } return; }
  if (sheetMode) return;
  if ((e.key === ' ' || e.key.toLowerCase() === 'c') && !onButton) { e.preventDefault(); curl(); }
  else if (e.key.toLowerCase() === 't') startThrow();
});
window.addEventListener('resize', resize);

// ---------- Boot ----------
async function boot() {
  resize(); draw();
  if (YT) ytCall(() => YT.game.firstFrameReady());
  S = await loadGame();
  refreshTeam();
  seenDex = S.dex.length;
  // Coins earned while away: half speed, up to 2 hours.
  const away = clamp((Date.now() - S.t) / 1000, 0, 7200);
  const earned = away > 60 ? INC * away * 0.5 : 0;
  if (earned >= 1) S.coins += earned;
  $('loading').classList.add('off');
  resize(); updateHud(true);
  ready = true;
  if (YT) ytCall(() => YT.game.gameReady());
  if (earned >= 1) showToast(`Welcome back! Your pets earned ${fmt(earned)} coins while you were away.`, 3500);
  else if (S.throws === 0) showToast('Tap Curl to get stronger, then throw your egg toward space!', 3500);
  if (!paused) { saveInterval(); raf = requestAnimationFrame(frame); }
}
// Periodic save while playing (coins keep climbing).
let saveIv = 0;
function saveInterval() { clearInterval(saveIv); saveIv = setInterval(() => { if (!paused && loaded) saveGame(); }, 15000); }
boot();
}
