/* ui.js - the "enamel farm sign" interface. A pure view: it draws the state it is given and reports taps. No game rules.

   EGG.ui.init({ root, base, on })     build the DOM once. base = path to the game folder ('' in the game). on = callbacks, see NOOP.
   EGG.ui.render(patch)                merge a patch into the state and draw what changed (cheap when nothing changed)
   EGG.ui.tick({ bounce, flight, arrow }) per-frame values, transforms only, no layout
   EGG.ui.say({ kind, ... })           one message at a time: number > counter > banner. EGG.ui.busy(true) holds the queue during a body action
   EGG.ui.pump(total, streak)          the one growing number of a lift streak
   EGG.ui.loading(0..1, text)          opening picture; loading(false) removes it
   EGG.ui.addPics(sheet) / setPic(name, url)   swap any picture for a render later; everything on screen updates
   The state shape is documented by art/web/ui-mock.js, which feeds every screen. */
(function () {
  const EGG = window.EGG = window.EGG || {};
  const ATLAS = /*ATLAS*/{"w":2048,"h":2352,"map":{"egg":[2,2,200],"bar":[206,2,200],"pet":[410,2,200],"coin":[614,2,200],"glove":[818,2,200],"helmet":[1022,2,200],"feather":[1226,2,200],"magnet":[1430,2,200],"arm":[1634,2,200],"pen":[1838,2,200],"auto":[2,206,200],"trail":[206,206,200],"lock":[410,206,200],"tick":[614,206,200],"close":[818,206,200],"map":[1022,206,200],"shop":[1226,206,200],"boot":[1430,206,200],"star":[1634,206,200],"paw":[1838,206,200],"gear":[2,410,200],"sound":[206,410,200],"mute":[410,410,200],"flag":[614,410,200],"white":[818,410,200],"yolk":[1022,410,200],"reborn":[1226,410,200],"note":[1430,410,200],"sack":[1634,410,200],"bar/0":[2,614,252],"bar/1":[258,614,252],"bar/2":[514,614,252],"bar/3":[770,614,252],"bar/4":[1026,614,252],"bar/5":[1282,614,252],"bar/6":[1538,614,252],"bar/7":[1794,614,252],"bar/8":[2,870,252],"bar/9":[258,870,252],"bar/10":[514,870,252],"bar/11":[770,870,252],"hen/0":[1026,870,252],"hen/1":[1282,870,252],"hen/2":[1538,870,252],"hen/3":[1794,870,252],"hen/4":[2,1126,252],"hen/5":[258,1126,252],"hen/6":[514,1126,252],"hen/7":[770,1126,252],"hen/8":[1026,1126,252],"hen/9":[1282,1126,252],"hen/10":[1538,1126,252],"hen/11":[1794,1126,252],"trail/0":[2,1382,336],"trail/1":[342,1382,336],"trail/2":[682,1382,336],"trail/3":[1022,1382,336],"trail/4":[1362,1382,336],"trail/5":[1702,1382,336],"trail/6":[2,1722,336],"trail/7":[342,1722,336],"trail/8":[682,1722,336],"trail/9":[1022,1722,336],"trail/10":[1362,1722,336],"trail/11":[1702,1722,336],"helmet/0":[2,2062,288],"helmet/1":[294,2062,288],"helmet/2":[586,2062,288],"helmet/3":[878,2062,288],"helmet/4":[1170,2062,288],"helmet/5":[1462,2062,288],"helmet/6":[1754,2062,288]}}/*END*/;
  const INK = '#1B1440';
  const NOOP = { main() {}, jump() {}, stick() {}, open() {}, close() {}, buy() {}, trail() {}, page() {}, place() {}, throwAt() {}, rebirth() {}, hatchOk() {}, skip() {}, set() {}, tab() {}, rest() {}, sound() {} };
  const doc = document, S = { mode: 'hub', sheet: null }, sig = {}, pics = {};
  let on = NOOP, root, base = '', el = {}, held = false, lastFocus = null;

  // ---------- small helpers ----------
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const UNIT = ['', 'K', 'M', 'B', 'T', 'Qa', 'Qi', 'Sx', 'Sp', 'Oc', 'No'];
  function fmt(n) { if (typeof n !== 'number') return n == null ? '' : String(n); if (n < 0) return '-' + fmt(-n); if (n < 1000) return n < 10 && n % 1 ? n.toFixed(1).replace(/\.0$/, '') : String(Math.floor(n)); let i = 0; while (n >= 999.5 && i < UNIT.length - 1) { n /= 1000; i++; } return (n < 9.995 ? n.toFixed(2) : n < 99.95 ? n.toFixed(1) : n.toFixed(0)).replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '') + UNIT[i]; }
  const pct = v => Math.max(0, Math.min(1, v || 0));
  const h = (html) => { const t = doc.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
  const same = (k, v) => { const s = JSON.stringify(v); if (sig[k] === s) return true; sig[k] = s; return false; };
  const text = (n, v) => { if (n && n.textContent !== v) n.textContent = v; };
  const show = (n, v) => { if (n && n.hidden === !!v) n.hidden = !v; };
  const pop = (n, c = 'pop') => { if (!n) return; n.classList.remove(c); void n.offsetWidth; n.classList.add(c); };

  // ---------- pictures: every icon, weight, trail, hen, helmet and pet goes through here ----------
  function addPics(s, src) { const u = src || base + s.src; for (const k in s.map) { const [x, y, w, hh = w] = s.map[k]; pics[k] = { u, bs: `${s.w / w * 100}% ${s.h / hh * 100}%`, bp: `${s.w > w ? x / (s.w - w) * 100 : 0}% ${s.h > hh ? y / (s.h - hh) * 100 : 0}%` }; } repaint(); }
  function setPic(name, u) { pics[name] = { u, bs: 'contain', bp: '50% 50%' }; repaint(); }
  const picStyle = n => { const q = pics[n] || pics.egg; return q ? `--im:url('${q.u}');--bs:${q.bs};--bp:${q.bp}` : ''; };
  const pic = (n, c = '') => `<i class="pic ${c}${pics[n] ? '' : ' none'}" data-p="${esc(n)}" style="${picStyle(n)}"></i>`;
  const setP = (n, name) => { if (n && n.dataset.p !== name) { n.dataset.p = name; n.style.cssText = picStyle(name); } };
  function repaint() { if (root) root.querySelectorAll('.pic').forEach(n => { n.style.cssText = picStyle(n.dataset.p); n.classList.toggle('none', !pics[n.dataset.p]); }); }

  // ---------- enamel plates: hand-cut shapes used as 9-slice frames, so nothing is a CSS rounded box ----------
  const uri = (w, hh, body, fit = '') => `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${hh}" viewBox="0 0 ${w} ${hh}"${fit}>${body}</svg>`)}")`;
  // a slab with four slightly different corners; q = [tl, tr, br, bl]
  const slab = (x, y, X, Y, q) => `M${x + q[0]} ${y}L${X - q[1]} ${y + .6}Q${X - 1} ${y + 1} ${X} ${y + q[1]}L${X} ${Y - q[2]}Q${X - 1} ${Y} ${X - q[2]} ${Y}L${x + q[3]} ${Y}Q${x} ${Y - 1} ${x} ${Y - q[3]}L${x + .8} ${y + q[0]}Q${x + 1} ${y} ${x + q[0]} ${y}Z`;
  const chip = (x, y, k = 1, a = 0) => `<g transform="translate(${x} ${y}) rotate(${a}) scale(${k})"><path d="M-6-1L-2-5L3-4L6 0L3 4L-1 3L-4 5Z" fill="#fff" opacity=".55"/><path d="M-4-1L-1-3L2-3L4 0L2 2L-1 2L-3 3Z" fill="${INK}"/></g>`;
  function button(face, band, lip, down) { // 64 x 64, slice 22
    const y = down ? 4 : 0, q = [16, 17, 12, 13];
    return uri(64, 64, `<path d="${slab(0, y, 64, 64, [18, 19, 14, 15])}" fill="${INK}"/><path d="${slab(3, 8 + y * .8, 61, 61, q)}" fill="${lip}"/><path d="${slab(3, 3 + y, 61, down ? 59 : 54, q)}" fill="${face}"/><path d="M9 ${12 + y}Q10 ${7 + y} 18 ${6.4 + y}L45 ${6.6 + y}L43.500 ${12.6 + y}L20 ${12.4 + y}Q14 ${13 + y} 12.500 ${19 + y}Q8.500 ${18 + y} 9 ${12 + y}Z" fill="${band}"/><path d="M49 ${6.8 + y}Q57 ${8 + y} 57.400 ${17 + y}L52.500 ${17.500 + y}Q52 ${13 + y} 47.600 ${12.600 + y}Z" fill="${band}"/>`);
  }
  const card = (face, edge = INK, lip = '#211850') => uri(64, 64, `<path d="${slab(0, 0, 64, 64, [17, 16, 14, 15])}" fill="${edge}"/><path d="${slab(3, 8, 61, 61, [14, 13, 11, 12])}" fill="${lip}"/><path d="${slab(3, 3, 61, 56, [14, 13, 12, 13])}" fill="${face}"/>`);
  const tag = () => uri(64, 48, `<path d="${slab(0, 0, 64, 48, [15, 14, 13, 12])}" fill="${INK}"/><path d="${slab(3, 7, 61, 45, [12, 11, 10, 9])}" fill="#D3A878"/><path d="${slab(3, 3, 61, 41, [12, 11, 10, 9])}" fill="#FFF0D2"/>`);
  const body = () => uri(120, 120, `<path d="${slab(0, 0, 120, 120, [24, 22, 26, 20])}" fill="${INK}"/><path d="${slab(4, 4, 116, 112, [21, 19, 22, 17])}" fill="#2C2358"/><path d="${slab(4, 104, 116, 116, [2, 2, 21, 16])}" fill="#1F1747"/><path d="M4 90L4 97Q5 112 20 111.500L95 111.500Q115 111 116 94L116 90Z" fill="#2C2358"/><path d="${slab(12, 12, 108, 103, [15, 13, 16, 12])}" fill="none" stroke="#4A3F8E" stroke-width="2.500"/>${chip(110, 98, 1.1, 30)}`);
  // the shell crack: one irregular run of teeth, repeats every 160 px
  const TEETH = [[0, 5], [13, 19], [31, 4], [47, 21], [61, 9], [79, 17], [95, 2], [112, 20], [127, 7], [145, 17]];
  const crackEdge = (y, off = 0) => TEETH.map(([x, t]) => [30 + x, y + t + off]).concat([[190, y + 5 + off]]);
  function header(V) { // cream sign with a red painted line that follows the cracked edge; V = turned for landscape phones
    const P = a => a.map(([x, y]) => V ? `${y.toFixed(1)} ${x.toFixed(1)}` : `${x.toFixed(1)} ${y.toFixed(1)}`), y = 62, sw = V ? 0 : 1;
    const shape = (i, top, d, r) => { const e = [[i, y - 3 + d], [16, y + 15 + d], ...crackEdge(y, d), [205, y + 18 + d], [220 - i, y - 4 + d]]; const [a, b, c, f] = [P([[i, top + r]])[0], P([[i + r, top]])[0], P([[220 - i - r, top + .5]])[0], P([[220 - i, top + r]])[0]]; return `M${a}Q${P([[i, top]])[0]} ${b}L${c}Q${P([[220 - i, top]])[0]} ${f}L${P(e.reverse()).join('L')}Z`; };
    const o = `<path d="${shape(4, 4, 7, 15)}" fill="#D3A878" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/><path d="${shape(4, 4, 0, 15)}" fill="#FFF0D2" stroke="${INK}" stroke-width="7" stroke-linejoin="round"/><path d="${shape(4, 11, 7, 15)}" fill="#D3A878"/><path d="${shape(4, 4, 0, 15)}" fill="#FFF0D2"/><path d="${shape(12, 11, -10, 11)}" fill="none" stroke="#C8362F" stroke-width="3.500" stroke-linejoin="round"/>`;
    return V ? uri(100, 220, o) : uri(220, 100, o);
  }
  const strip = (face, line = INK) => { const e = a => 'M0 ' + (9 + a) + TEETH.map(([x, t]) => `L${x} ${4 + t * .8 + a}`).join('') + `L160 ${8 + a}`; return uri(160, 26, `<path d="${e(0)}V26H0Z" fill="${face}" stroke="${line}" stroke-width="6" stroke-linejoin="round" transform="translate(0 1)"/><path d="${e(1)}V26H0Z" fill="${face}"/>`); };
  const BIG = (face, band, lip) => { const o = 'M22 7L296 4Q314 4 315 22L318 78Q318 102 296 102L26 104Q3 104 2 82L5 26Q6 8 22 7Z'; return uri(320, 108, `<path d="${o}" fill="${INK}"/><path d="M24 15L294 12Q306 13 308 25L313 80Q313 97 295 97L27 99Q8 99 7 82L10 28Q11 16 24 15Z" fill="${lip}"/><path d="M24 12L294 9Q309 9 310 23L313 68Q313 85 295 85L27 87Q8 87 7 70L10 26Q11 13 24 12Z" fill="${face}"/><path d="M24 12L294 9Q309 9 310 23L311 37L297 45L283 32L266 48L249 34L234 44L216 30L199 47L180 33L166 45L147 31L131 48L112 34L97 45L78 32L62 48L45 35L30 46L9 38L10 26Q11 13 24 12Z" fill="${band}"/><g fill="${lip}"><ellipse cx="19" cy="74" rx="4.500" ry="5.500"/><ellipse cx="301" cy="72" rx="4.500" ry="5.500"/></g><g fill="#fff" opacity=".55"><ellipse cx="18" cy="72" rx="1.800" ry="2"/><ellipse cx="300" cy="70" rx="1.800" ry="2"/></g>${chip(286, 82, 1.1, 12)}`); };
  const round = (face, band, lip) => uri(72, 76, `<path d="M36 0C58 0 72 18 72 41C72 63 58 76 36 76C14 76 0 63 0 41C0 18 14 0 36 0Z" fill="${INK}"/><path d="M36 8C56 8 68 24 68 43C68 61 55 72 36 72C17 72 4 61 4 43C4 24 16 8 36 8Z" fill="${lip}"/><path d="M36 4C56 4 68 20 68 37C68 55 55 65 36 65C17 65 4 55 4 37C4 20 16 4 36 4Z" fill="${face}"/><path d="M12 30C14 16 24 9 35 9L34 15C25 15 20 21 18 31Z" fill="${band}"/>`);
  const burst = (a, b) => { const z = (R, r2, n, rot) => { let d = ''; for (let i = 0; i < n * 2; i++) { const t = (i * 180 / n + rot) * Math.PI / 180, k = (i & 1 ? r2 : R) * (1 + .05 * Math.sin(i * 2.7)); d += (i ? 'L' : 'M') + (150 + Math.cos(t) * k).toFixed(1) + ' ' + (150 + Math.sin(t) * k).toFixed(1); } return d + 'Z'; }; return uri(300, 300, `<path d="${z(140, 112, 15, 4)}" fill="${INK}" stroke="${INK}" stroke-width="10" stroke-linejoin="round"/><path d="${z(140, 112, 15, 4)}" fill="${a}"/><path d="${z(112, 88, 13, 12)}" fill="${b}"/>`); };
  const cup = () => uri(200, 100, `<path d="M-4 10C8 2 16 6 28 16C46 32 74 37 100 37C126 37 154 32 172 16C184 6 192 2 204 10V104H-4Z" fill="${INK}"/><path d="M-4 15C8 7 15 11 26 21C45 37 74 42 100 42C126 42 155 37 174 21C185 11 192 7 204 15V104H-4Z" fill="#EBD3A8"/><path d="M-4 21C8 14 14 18 24 27C43 43 74 48 100 48C126 48 157 43 176 27C186 18 192 14 204 21V104H-4Z" fill="#D2B384"/>`, ' preserveAspectRatio="none"');
  const PLATES = {
    go: button('#FF8A1E', '#FFC063', '#C4481A'), 'go-d': button('#F57C12', '#FFB04A', '#C4481A', 1), buy: button('#35B84A', '#86E36C', '#127058'), 'buy-d': button('#2CA843', '#6ED95E', '#127058', 1),
    lock: button('#7A7696', '#9D99B8', '#4D4775'), 'lock-d': button('#726E8E', '#918DAE', '#4D4775', 1), dark: button('#4A3E92', '#6A5DB8', '#2A2060'), 'dark-d': button('#43378A', '#5F52AC', '#2A2060', 1), cream: button('#FFF0D2', '#FFFFFF', '#D3A878'), 'cream-d': button('#FBE6C0', '#FFFFFF', '#D3A878', 1),
    card: card('#3E3378'), cardlit: card('#4F4397'), cardcream: card('#FFF0D2', INK, '#D3A878'), tag: tag(), body: body(), head: header(false), headv: header(true), crack: strip('#FFF0D2'), crackdark: strip('#2C2358'), maingo: BIG('#FF8A1E', '#FFAA3F', '#C4481A'), mainlock: BIG('#7A7696', '#918DAE', '#4D4775'), jump: round('#FFF0D2', '#FFFFFF', '#D3A878'), burst: burst('#FF8A1E', '#FFC021'), cup: cup(),
  };

  // ---------- sheets ----------
  const btn = (c, act, inner, extra = '') => `<button class="btn ${c}" data-act="${act}" ${extra}>${inner}</button>`;
  const price = (o, act) => o.state === 'max' ? `<span class="done">${pic('tick')}<b>${esc(o.maxText || 'Full')}</b></span>` : btn(o.can ? 'buy' : 'lock', act, `${pic('coin')}<b class="t">${fmt(o.price)}</b>`, `aria-label="Buy ${esc(o.name)} for ${fmt(o.price)} coins"${o.can ? '' : ' aria-disabled="true"'}`);
  const pips = o => o.max ? `<span class="pips" aria-label="Level ${o.level} of ${o.max}">${Array.from({ length: Math.min(o.max, 15) }, (_, i) => `<i${i < Math.round(o.level / o.max * Math.min(o.max, 15)) ? ' class="on"' : ''}></i>`).join('')}</span>` : '';
  const TABS = (a, tr) => `<div class="tabs">${[['shop', 'Weights'], ['trails', 'Egg paint']].map(([k, n]) => `<button data-act="tab:${k}" class="${k === a ? 'on' : ''}" aria-pressed="${k === a}"><b>${n}</b></button>`).join('')}</div>`;
  const starRow = (n, gold) => `<span class="stars${gold ? ' gold' : ''}" aria-label="${n} of 5 stars">${[0, 1, 2, 3, 4].map(i => pic('star', i < n ? '' : 'shade')).join('')}</span>`;
  const RARE = ['Common', 'Rare', 'Epic', 'Legendary', 'Mythic', 'Secret'];
  const TRAIL_BG = ['#7A5CC8', '#C9A2F0', '#2B4FB0', '#FFE9B0', '#FFC02E', '#2B4FB0', '#FF6A9A', '#7FE0C0', '#FFA23A', '#FFB0D8', '#FFD94A', '#FF7A4A'];

  const SHEETS = {
    shop: { title: 'Feed & Seed', pic: 'shop', wallet: true, draw(d) {
      return { top: TABS('shop'), list: d.rows.map(o => [o.id, `<article class="row${o.big ? ' big' : ''}${o.state === 'max' ? ' full' : ''}">${pic(o.pic)}<div class="tx">${o.tag ? `<em>${esc(o.tag)}</em>` : ''}<h3>${esc(o.name)}</h3><p>${esc(o.line)}</p>${pips(o)}</div>${price(o, 'buy:' + o.id)}</article>`]), cls: 'rows' }; } },
    trails: { title: 'Egg Paint', pic: 'trail', wallet: true, draw(d) {
      return { top: TABS('trails'), list: d.cards.map((o, i) => [o.id, `<article class="paint ${o.state}" style="--bg:${o.bg || TRAIL_BG[i % 12]}">${pic(o.pic || 'trail/' + i)}${o.state === 'locked' ? pic('lock', 'lk') : ''}<div class="lab"><h3>${esc(o.name)}</h3><p>${esc(o.line)}</p>${o.state === 'on' ? `<span class="done">${pic('tick')}<b>In use</b></span>` : o.state === 'own' ? btn('go', 'trail:' + o.id, '<b class="t">Use</b>') : price(o, 'trail:' + o.id)}</div></article>`]), cls: 'paints' }; } },
    album: { title: d => d.pages[d.page].name, sub: d => `Page ${d.page + 1} of ${d.pages.length}`, pic: d => d.pages[d.page].pic, draw(d) {
      const g = d.pages[d.page], n = g.pets.filter(p => p.found).length;
      return { list: g.pets.map((p, i) => [d.page + ':' + i, `<article class="pet r${p.rarity}${p.found ? '' : ' miss'}${p.golden ? ' golden' : ''}"><em>${RARE[p.rarity]}</em>${pic('pet/' + p.id, p.found ? '' : 'shade')}<div class="cup"><h3>${p.found ? esc(p.name) : '? ? ?'}</h3>${p.found ? starRow(p.stars, p.golden) : `<p>${esc(p.odds)}</p>`}</div></article>`]), cls: 'carton',
        foot: `${g.half || g.full ? `<div class="reward">${[[3, g.half], [6, g.full]].filter(x => x[1]).map(([k, r]) => `<span class="${n >= k ? 'got' : ''}">${n >= k ? pic('tick') : `<b class="n">${Math.min(n, k)}/${k}</b>`}<p>${esc(r)}</p></span>`).join('')}</div>` : ''}<nav class="pager">${btn('dark arw', 'page:' + (d.page - 1), '<i class="tri l"></i>', `aria-label="Previous page"${d.page ? '' : ' disabled'}`)}<div class="dots">${d.pages.map((q, i) => { const c = q.pets.filter(p => p.found).length; return `<button data-act="page:${i}" class="${i === d.page ? 'on' : ''} ${c === 6 ? 'all' : c ? 'some' : ''}" aria-label="${esc(q.name)}, ${c} of 6"><i></i></button>`; }).join('')}</div>${btn('dark arw', 'page:' + (d.page + 1), '<i class="tri r"></i>', `aria-label="Next page"${d.page < d.pages.length - 1 ? '' : ' disabled'}`)}</nav>` }; } },
    rebirth: { title: 'Rebirth', pic: 'reborn', draw(d) {
      const side = (t, c, a) => `<section class="${c}"><h3>${t}</h3><ul>${a.map(([p, n]) => `<li>${pic(p)}<span>${esc(n)}</span></li>`).join('')}</ul></section>`;
      return { html: `<div class="reb"><div class="prize"><i class="ray"></i>${pic(d.pic)}<h2 class="t">${esc(d.name)}</h2></div><div class="mult"><span>${pic('glove')}<b>x${d.str[0]}</b><i class="tri r"></i><b class="up">x${d.str[1]}</b></span><span>${pic('coin')}<b>x${d.coin[0]}</b><i class="tri r"></i><b class="up">x${d.coin[1]}</b></span></div><div class="two">${side('You keep', 'keep', d.keep)}${side('Starts again', 'reset', d.reset)}</div></div>`,
        foot: d.can ? btn('go wide', 'rebirth', `${pic('helmet')}<b class="t">Rebirth</b>`) : `<div class="need"><p>${esc(d.need)}</p>${bar(d.frac)}</div>${btn('lock wide', 'rebirth', `${pic('lock')}<b class="t">Not yet</b>`, 'aria-disabled="true"')}` }; } },
    places: { title: 'Sky Map', pic: 'map', draw(d) {
      const o = d.list.find(p => p.sel) || d.list[0];
      return { list: d.list.map((p, i) => ({ p, i })).reverse().map(({ p, i }) => [i, `<button class="band z${i}${p.sel ? ' sel' : ''}${p.open ? '' : ' shut'}" data-act="place:${i}" aria-label="${esc(p.name)}, ${p.open ? p.found + ' of 6 pets' : 'not reached'}"${p.sel ? ' aria-current="true"' : ''}>${pic('hen/' + i, p.open ? '' : 'shade')}<span class="nm"><b>${esc(p.name)}</b><small>${esc(p.height)}</small></span><span class="ct">${p.open ? p.found === 6 ? pic('tick') : `<b>${p.found}/6</b>` : pic('lock')}</span></button>`]), cls: 'sky',
        foot: `<div class="spot"><div class="six">${o.pets.map(p => pic('pet/' + p.id, p.found ? '' : 'shade')).join('')}</div><div class="paws"><span>${[0, 1, 2, 3].map(i => pic('paw', i < o.paws ? '' : 'shade')).join('')}</span><p>${esc(o.hint)}</p></div>${o.open ? btn('go wide', 'throwAt', `${pic('egg')}<b class="t">Throw here</b>`) : btn('lock wide', 'none', `${pic('lock')}<b class="t">Throw higher</b>`, 'aria-disabled="true"')}</div>` }; } },
    settings: { title: 'Settings', pic: 'gear', small: true, draw(d) {
      return { html: `<div class="opts">${d.rows.map(o => `<button class="opt${o.on ? ' on' : ''}" role="switch" aria-checked="${!!o.on}" data-act="set:${o.id}">${pic(o.pic)}<span><b>${esc(o.name)}</b><small>${esc(o.line)}</small></span><i class="sw"><i></i></i></button>`).join('')}</div>` }; } },
    rest: { title: 'All saved!', pic: 'hen/10', small: true, draw(d) {
      return { html: `<div class="rest">${pic(d.pic || 'helmet/1')}<h2 class="t">${esc(d.name)}</h2><p>${esc(d.line)}</p></div>`, foot: `<div class="pair">${btn('dark wide', 'rest:stop', '<b class="t">Take a break</b>')}${btn('go wide', 'rest:go', '<b class="t">Keep playing</b>')}</div>` }; } },
  };
  const bar = v => `<span class="bar"><i style="width:${(pct(v) * 100).toFixed(1)}%"></i></span>`;

  function drawSheet() {
    const k = S.sheet, w = el.sheet;
    if (!k) { if (!w.hidden) { w.hidden = true; w.dataset.k = ''; root.classList.remove('open'); if (lastFocus && lastFocus.isConnected) lastFocus.focus({ preventScroll: true }); } return; }
    const def = SHEETS[k], d = S[k]; if (!def || !d) return; const fresh = w.dataset.k !== k;
    const f = v => typeof v === 'function' ? v(d) : v;
    if (fresh) { for (const q in sig) if (q[0] === '#') delete sig[q]; w.dataset.k = k; w.className = 'sheet s-' + k + (def.small ? ' small' : ''); if (w.hidden) lastFocus = doc.activeElement; w.hidden = false; root.classList.add('open'); el.list.replaceChildren(); el.list.scrollTop = 0; pop(el.panel, 'drop'); }
    const t = f(def.title), long = t.length; text(el.title, t); el.title.dataset.len = long > 16 ? 'xl' : long > 11 ? 'l' : long > 8 ? 'm' : ''; text(el.sub, f(def.sub) || ''); setP(el.hpic, f(def.pic)); show(el.wallet, def.wallet); el.wallet.lastElementChild.textContent = fmt(S.coins);
    const key = '#' + k + (k === 'album' ? d.page : ''), turned = k === 'album' && !fresh && sig['#pg'] !== undefined && sig['#pg'] !== d.page; sig['#pg'] = d.page;
    const o = def.draw(d);
    if (!same('#top', o.top || '')) { el.top.innerHTML = o.top || ''; show(el.top, o.top); }
    if (!same('#foot', o.foot || '')) { const a = doc.activeElement && el.foot.contains(doc.activeElement) ? doc.activeElement.dataset.act : null; el.foot.innerHTML = o.foot || ''; show(el.foot, o.foot); if (a) { const n = el.foot.querySelector(`[data-act="${a}"]:not([disabled])`); if (n) n.focus({ preventScroll: true }); } }
    el.list.className = 'list ' + (o.cls || '');
    if (o.html != null) { if (!same(key, o.html)) el.list.innerHTML = o.html; }
    else { // keyed list: only rows whose text changed are replaced, so scroll, focus and press states survive
      const kids = el.list.children, focus = doc.activeElement && el.list.contains(doc.activeElement) ? doc.activeElement.dataset.act : null;
      o.list.forEach(([id, html], i) => { const old = kids[i]; if (old && old._h === html) return; const n = h(html); n._h = html; n._id = id; if (old) { const grew = old._id === id; old.replaceWith(n); if (grew && !fresh && k !== 'places') pop(n, 'bought'); } else el.list.append(n); });
      while (kids.length > o.list.length) kids[kids.length - 1].remove();
      if (focus) { const n = el.list.querySelector(`[data-act="${focus}"]`); if (n) n.focus({ preventScroll: true }); }
      if (k === 'places' && (fresh || sig['#sel'] !== d.list.findIndex(p => p.sel))) { sig['#sel'] = d.list.findIndex(p => p.sel); const n = el.list.querySelector('.sel'); if (n) el.list.scrollTop = n.offsetTop - (el.list.clientHeight - n.offsetHeight) / 2; }
    }
    if (turned) { pop(el.list, 'turn'); el.list.scrollTop = 0; }
    if (fresh) el.close.focus({ preventScroll: true });
  }

  // ---------- HUD ----------
  function drawHud() {
    root.dataset.mode = S.mode;
    if (!same('coins', S.coins)) { const t = fmt(S.coins); if (el.coins.textContent !== t) text(el.coins, t); }
    if (!same('str', S.strength)) text(el.str, fmt(S.strength));
    if (!same('rate', S.rate)) { text(el.rate, S.rate ? `+${fmt(S.rate)}/s` : ''); show(el.rate, S.rate); }
    if (!same('menu', S.menu)) for (const k of ['shop', 'album', 'rebirth']) { const m = (S.menu || {})[k] || {}, n = el['m_' + k]; show(n, m.show !== false); const b = n.querySelector('.badge'); show(b, m.badge); text(b, m.badge === true ? '!' : String(m.badge || '')); }
    if (!same('goal', S.goal)) { const g = S.goal; show(el.goal, g); if (g) { setP(el.gpic, g.pic || 'flag'); text(el.gtext, g.text); text(el.gnum, g.num || (g.max ? `${fmt(g.now)} / ${fmt(g.max)}` : '')); const v = g.max ? pct(g.now / g.max) : g.frac; show(el.gbar, v != null); el.gbar.firstElementChild.style.width = pct(v) * 100 + '%'; el.goal.classList.toggle('full', v >= 1); if (el.goal._t !== g.text) { el.goal._t = g.text; pop(el.goal, 'swing'); } } }
    if (!same('main', S.main)) { const m = S.main || {}; show(el.main, S.main); el.main.classList.toggle('off', !!m.off); el.main.dataset.kind = m.kind || ''; text(el.mlabel, m.label || ''); text(el.msub, m.sub || ''); setP(el.mpic, m.pic || 'bar'); el.main.setAttribute('aria-label', [m.label, m.sub].filter(Boolean).join(', ')); text(el.mkey, m.key || ''); show(el.mkey, m.key); }
    if (!same('jump', S.jump)) { show(el.jump, S.jump !== false); text(el.jkey, (S.jump && S.jump.key) || ''); show(el.jkey, S.jump && S.jump.key); }
    if (!same('stick', S.stick)) show(el.stick, S.stick !== false);
    if (!same('gear', S.gear)) show(el.gear, S.gear !== false);
    if (!same('labels', S.labels)) { const a = (S.labels || []).slice(0, 2); el.labels.innerHTML = a.map(o => `<div class="wl"><b class="t">${esc(o.text)}</b>${o.sub ? `<small class="t">${esc(o.sub)}</small>` : ''}</div>`).join(''); }
    (S.labels || []).slice(0, 2).forEach((o, i) => { const n = el.labels.children[i]; if (n) n.style.transform = `translate(${o.x}px,${o.y}px) translate(-50%,-100%)`; });
    if (!same('hint', S.hint)) { text(el.hint, S.hint || ''); show(el.hint, S.hint); }
    if (!same('hatch', S.hatch)) drawHatch(S.hatch);
    if (!same('fl', S.flight && [S.flight.place, S.flight.names, S.flight.bestAt, S.flight.luck, S.flight.skip])) drawLadder(S.flight);
  }
  function drawHatch(o) {
    show(el.hatch, o); if (!o) return;
    el.hatch.className = `hatch r${o.rarity}${o.repeat ? ' repeat' : ''}${o.golden ? ' golden' : ''}`;
    el.hatch.innerHTML = `<div class="plate"><div class="in"><em class="kind"><b class="t">${o.golden ? 'Golden!' : o.repeat ? 'Star up' : 'New pet'}</b></em><h2 class="t">${esc(o.name)}</h2><p class="meta"><b class="rar">${RARE[o.rarity]}</b><span>${esc(o.odds)}</span><span class="inc">${pic('coin')}+${fmt(o.income)}/s</span></p>${o.repeat ? starRow(o.stars, o.golden) : ''}${o.line ? `<p class="ln">${esc(o.line)}</p>` : ''}${o.repeat ? '' : btn('go wide', 'hatchOk', `<b class="t">${esc(o.button || 'Into the pen')}</b>`)}</div></div>`;
    if (o.repeat) { const s = el.hatch.querySelectorAll('.stars .pic')[o.stars - 1]; if (s) s.classList.add('new'); }
    pop(el.hatch, 'rise');
  }
  function drawLadder(f) {
    if (!f) return; const L = f.names || [];
    el.ladder.innerHTML = `<i class="pole"><i></i></i>` + L.map((n, i) => `<span class="st z${i}${i < f.place ? ' past' : i === f.place ? ' now' : i === f.place + 1 ? ' next' : ''}" style="bottom:${i / (L.length - 1) * 100}%"><i class="disc">${pic('hen/' + i, i <= f.place ? '' : 'shade')}</i>${i === f.place || i === f.place + 1 ? `<b>${esc(n)}</b>` : ''}</span>`).join('') + (f.bestAt != null ? `<span class="fbest" style="bottom:${pct(f.bestAt) * 100}%">${pic('flag')}</span>` : '') + `<span class="fegg">${pic(f.egg || 'egg')}</span>`;
    el.fegg = el.ladder.querySelector('.fegg'); el.fill = el.ladder.querySelector('.pole i'); show(el.luck, f.luck); text(el.luck.lastElementChild, f.luck || ''); show(el.skip, f.skip); text(el.skip, f.skip || '');
  }
  // per-frame values
  function tick(o) {
    const b = o.bounce, f = o.flight, a = o.arrow;
    if (b) { const v = pct(b.v); el.gfill.style.transform = `scaleY(${v.toFixed(3)})`; el.gegg.style.transform = `translateY(${(-v * el.tube.clientHeight).toFixed(1)}px)`; const z = v >= (b.perfect || .9) ? 'perfect' : v >= (b.great || .7) ? 'great' : ''; if (el.gauge.dataset.z !== z) el.gauge.dataset.z = z; if (!same('gz', [b.perfect, b.great])) { el.gauge.style.setProperty('--pf', b.perfect || .9); el.gauge.style.setProperty('--gr', b.great || .7); } }
    if (f && el.fegg) { const y = pct(f.frac); el.fegg.style.transform = `translateY(${(-y * el.ladder.clientHeight).toFixed(1)}px)`; el.fill.style.transform = `scaleY(${y.toFixed(4)})`; const t = typeof f.h === 'number' ? fmt(f.h) + ' m' : f.h; if (t !== el.alt.textContent) text(el.alt, t); }
    if ('arrow' in o) { show(el.arrow, a); if (a) el.arrow.style.transform = `translate(${a.x}px,${a.y}px) translate(-50%,-50%) rotate(${a.angle || 0}rad)`; }
  }

  // ---------- one message at a time ----------
  const RANK = { number: 0, counter: 1, banner: 2 }, queue = []; let now = null, timer = 0;
  function say(o) { o = typeof o === 'string' ? { text: o } : o; o.kind = o.kind || 'banner'; if (o.key) { const i = queue.findIndex(q => q.key === o.key); if (i >= 0) { queue[i] = o; return; } if (now && now.key === o.key) { now = null; queue.unshift(o); return next(); } } queue.push(o); queue.sort((a, b) => RANK[a.kind] - RANK[b.kind]); if (!now) next(); }
  function next() {
    clearTimeout(timer); if (held && !queue.some(q => q.force)) { timer = setTimeout(next, 90); return; }
    now = queue.shift(); if (!now) { el.say.replaceChildren(); root.classList.remove('signed'); return; } const o = now, n = h(o.kind === 'banner' && (o.sign || o.pic) ? `<div class="sign${o.pic ? '' : ' nopic'}"><div class="face">${o.pic ? pic(o.pic) : ''}<div><b>${esc(o.text)}</b>${o.sub ? `<small>${esc(o.sub)}</small>` : ''}</div></div></div>` : `<div class="shout ${o.kind} ${o.tone || ''}"><b class="t">${esc(o.text)}</b>${o.sub ? `<small class="t">${esc(o.sub)}</small>` : ''}</div>`);
    if (o.x != null) { n.style.left = o.x + 'px'; n.style.top = o.y + 'px'; n.classList.add('at'); }
    el.say.replaceChildren(n); root.classList.toggle('signed', n.className.startsWith('sign')); const ms = o.ms || (o.kind === 'number' ? 650 : o.kind === 'counter' ? 900 : 1900);
    timer = setTimeout(() => { n.classList.add('out'); timer = setTimeout(() => { now = null; next(); }, 160); }, ms);
  }
  let pumpT = 0;
  function pump(total, streak = 1, at) { el.pump.hidden = false; text(el.pump.firstElementChild, '+' + fmt(total)); el.pump.style.setProperty('--g', Math.min(1.7, 1 + streak * .035).toFixed(2)); if (at) { el.pump.style.left = at.x + 'px'; el.pump.style.top = at.y + 'px'; } pop(el.pump, 'hit'); clearTimeout(pumpT); pumpT = setTimeout(() => { el.pump.hidden = true; }, 900); }

  // ---------- build ----------
  function init(o = {}) {
    on = Object.assign({}, NOOP, o.on); base = o.base || ''; const st = doc.documentElement.style; for (const k in PLATES) st.setProperty('--p-' + k, PLATES[k]);
    addPics(ATLAS, base + 'assets/icons.webp'); (o.sheets || []).forEach(s => addPics(s));
    const m = (k, n) => `<button class="menu" data-act="open:${k}" data-r="m_${k}" aria-label="${n}">${pic({ shop: 'shop', album: 'pet', rebirth: 'helmet' }[k])}<b class="t">${n}</b><em class="badge" hidden></em></button>`;
    root = o.root || doc.getElementById('ui'); root.innerHTML = `
<div class="hud">
  <div class="stats"><div class="stat coins" data-r="coinbox">${pic('coin')}<b data-r="coins">0</b><small data-r="rate" hidden></small></div><div class="stat str" data-r="strbox">${pic('glove')}<b data-r="str">0</b></div></div>
  <div class="goal" data-r="goal" hidden>${pic('flag').replace('<i', '<i data-r="gpic"')}<div><b data-r="gtext"></b><span class="gl"><span class="bar" data-r="gbar"><i></i></span><small data-r="gnum"></small></span></div></div>
  <nav class="menus">${m('shop', 'Shop')}${m('album', 'Pets')}${m('rebirth', 'Rebirth')}</nav>
  <button class="cog" data-act="open:settings" data-r="gear" aria-label="Settings">${pic('gear')}</button>
  <div class="stick" data-r="stick" aria-label="Move">${pic('white')}<i class="yolk" data-r="yolk">${pic('yolk')}</i></div>
  <button class="jump" data-r="jump" aria-label="Jump">${pic('boot')}<kbd data-r="jkey" hidden></kbd></button>
  <button class="main" data-r="main" hidden><span class="mt"><b class="t" data-r="mlabel"></b><small class="t" data-r="msub"></small></span>${pic('bar').replace('<i', '<i data-r="mpic"')}<kbd data-r="mkey" hidden></kbd></button>
</div>
<div class="labels" data-r="labels"></div><i class="arrow" data-r="arrow" hidden></i>
<div class="gauge" data-r="gauge"><div class="scale"><b>Perfect</b></div><div class="tube" data-r="tube"><i class="fill" data-r="gfill"></i><i class="zone"></i></div><span class="gegg" data-r="gegg">${pic('egg')}</span></div>
<b class="hint t" data-r="hint" hidden></b>
<div class="flight"><b class="alt t" data-r="alt"></b><div class="luck" data-r="luck" hidden>${pic('feather')}<b></b></div><div class="ladder" data-r="ladder"></div><b class="skip t" data-r="skip" hidden></b></div>
<div class="pump" data-r="pump" hidden><b class="t"></b></div>
<div class="say" data-r="say" role="status" aria-live="polite"></div>
<div class="hatch" data-r="hatch" hidden></div>
<div class="sheet" data-r="sheet" role="dialog" aria-modal="true" aria-labelledby="ui-title" hidden><div class="panel" data-r="panel"><header>${pic('shop').replace('<i', '<i data-r="hpic"')}<div class="hd"><h1 class="t" id="ui-title" data-r="title"></h1><p data-r="sub"></p><span class="wallet" data-r="wallet">${pic('coin')}<b></b></span></div>${btn('dark close', 'close', pic('close'), 'data-r="close" aria-label="Close"')}</header><div class="top" data-r="top" hidden></div><div class="list" data-r="list" tabindex="-1"></div><footer data-r="foot" hidden></footer></div></div>`;
    root.querySelectorAll('[data-r]').forEach(n => { el[n.dataset.r] = n; });
    wire(); return EGG.ui;
  }
  function act(a) {
    const i = a.indexOf(':'), k = i < 0 ? a : a.slice(0, i), v = i < 0 ? '' : a.slice(i + 1), num = v !== '' && !isNaN(v) ? +v : v;
    if (k === 'close') on.close(S.sheet); else if (k === 'open') on.open(v); else if (k === 'tab') on.tab(v); else if (k === 'set') on.set(v); else if (k === 'throwAt') on.throwAt(S.places.list.findIndex(p => p.sel)); else if (NOOP[k]) on[k](num);
  }
  function wire() {
    root.addEventListener('click', e => { const n = e.target.closest('[data-act]'); if (n && !n.disabled) { if (n.getAttribute('aria-disabled') === 'true') pop(n, 'no'); act(n.dataset.act); } else if (e.target === el.sheet) on.close(S.sheet); else if (e.target.closest('.hatch.repeat')) on.skip(); });
    root.addEventListener('contextmenu', e => e.preventDefault());
    // the main and jump buttons answer on touch-down; keyboard "click" has detail 0
    const hold = (n, f) => { let d = 0; n.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault(); d = 1; n.classList.add('down'); try { n.setPointerCapture(e.pointerId); } catch (x) {} f(true); }); const up = () => { if (d) { d = 0; n.classList.remove('down'); f(false); } }; n.addEventListener('pointerup', up); n.addEventListener('pointercancel', up); n.addEventListener('lostpointercapture', up); n.addEventListener('click', e => { if (!e.detail) { f(true); f(false); } }); };
    hold(el.main, v => on.main(v)); hold(el.jump, v => { if (v) on.jump(); });
    // fried-egg stick: the yolk follows the thumb
    let id = null; const st = el.stick, mv = e => { const r = st.getBoundingClientRect(), R = r.width * .36; let x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height / 2; const l = Math.hypot(x, y), k = l > R ? R / l : 1; x *= k; y *= k; el.yolk.style.transform = `translate(${x}px,${y}px)`; on.stick(x / R, y / R); };
    st.addEventListener('pointerdown', e => { id = e.pointerId; try { st.setPointerCapture(id); } catch (x) {} st.classList.add('down'); mv(e); }); st.addEventListener('pointermove', e => { if (e.pointerId === id) mv(e); });
    const end = e => { if (e.pointerId !== id) return; id = null; st.classList.remove('down'); el.yolk.style.transform = ''; on.stick(0, 0); }; st.addEventListener('pointerup', end); st.addEventListener('pointercancel', end);
    // album swipe
    let sx = null, sy = 0; el.list.addEventListener('pointerdown', e => { sx = S.sheet === 'album' ? e.clientX : null; sy = e.clientY; }); el.list.addEventListener('pointerup', e => { if (sx == null) return; const d = e.clientX - sx; sx = null; if (Math.abs(d) > 50 && Math.abs(d) > Math.abs(e.clientY - sy) * 1.5) turn(d < 0 ? 1 : -1); });
    doc.addEventListener('keydown', e => {
      if (!S.sheet) return; const k = e.key;
      if (k === 'Escape') { e.preventDefault(); on.close(S.sheet); } else if (S.sheet === 'album' && (k === 'ArrowLeft' || k === 'ArrowRight')) { e.preventDefault(); turn(k === 'ArrowRight' ? 1 : -1); }
      else if (S.sheet === 'places' && (k === 'ArrowUp' || k === 'ArrowDown')) { e.preventDefault(); const i = S.places.list.findIndex(p => p.sel) + (k === 'ArrowUp' ? 1 : -1); if (S.places.list[i]) on.place(i); }
      else if (k === 'Tab') { const a = [...el.panel.querySelectorAll('button:not([disabled])')].filter(n => n.offsetParent); if (!a.length) return; const i = a.indexOf(doc.activeElement); if (e.shiftKey ? i <= 0 : i === a.length - 1) { e.preventDefault(); a[e.shiftKey ? a.length - 1 : 0].focus(); } }
    });
  }
  function turn(d) { const p = S.album.page + d; if (p >= 0 && p < S.album.pages.length) on.page(p); }
  function render(p) { Object.assign(S, p); if (!root) return; drawHud(); drawSheet(); }
  // the opening picture lives in next.html so it shows before anything has loaded; p = 0..1, then loading(false) lifts it away
  function loading(p, msg) { const b = doc.getElementById('boot'); if (!b) return; if (p === false) { b.classList.add('off'); setTimeout(() => b.remove(), 500); return; } const i = b.querySelector('.bar i'); i.style.width = pct(p) * 100 + '%'; if (msg != null) text(b.querySelector('small'), msg); }
  // where flying coins should land, in screen pixels
  function target(k) { const n = k === 'strength' ? el.strbox : el.coinbox, r = n.firstElementChild.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }

  EGG.ui = { init, render, tick, say, pump, busy(v) { held = !!v; }, hush() { queue.length = 0; now = null; clearTimeout(timer); el.say.replaceChildren(); root.classList.remove('signed'); }, bump(k) { pop(k === 'strength' ? el.strbox : el.coinbox); }, target, loading, addPics, setPic, pic, fmt, isOpen: () => !!S.sheet || !!S.hatch, state: S, RARE };
})();
