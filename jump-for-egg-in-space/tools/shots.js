#!/usr/bin/env node
/* shots.js - named screenshots with frozen time, plus draw calls and triangles.

   NODE_PATH=$(npm root -g) nice -n 10 node tools/shots.js [options] [shot ...]
     no shots          the engine set (all of ENGINE below)
     --game            open next.html instead of the built-in stage page, and drive EGG.main (see GAME below)
     --size=both       both | desktop (1600x900) | phone (412x915) | WxH
     --out=DIR         default <scratch>/shots or art/build/shots
     --dpr=1           device pixel ratio (phone defaults to 2)
     --draft           missing assets/x.glb and x.webp are taken from the art/build folders (x.glb and x.png: art that is not packed yet)
     --extra=DIR       files in DIR win over assets/ (try out one new GLB + webp/png). A pair called x_anything.glb is loaded as one more set
     --proof=DIR       missing hero comes from the tech proof folder (hero.quant.glb, atlas.webp, face.webp, moonbar.quant.glb, drake.quant.glb)
     --report          also lists the heaviest meshes in view
     --pick=x,y        prints which mesh is under that pixel, and where
     --grey            also saves <shot>-grey.png, a blurred grey copy (does the eye land on the right thing?)
     --serve[=8080]    only serve the folder, so you can play:  node tools/shots.js --serve   then open http://127.0.0.1:8080/next.html
                       (GLB files need http, a double-clicked file:// page cannot load them)

   Pages are served with a Playables-like content policy: no eval, no WebAssembly, no outside requests.
   GAME: every page gets a virtual clock before its own scripts run (performance.now, Date.now, requestAnimationFrame, setTimeout, Math.random with a fixed seed),
   so a picture is the same every time. next.html may define  EGG.main.shot = async (name) => ms  : set up the named state and return how many ms to run before the picture. */
const http = require('http'), fs = require('fs'), path = require('path'); const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..'), args = process.argv.slice(2), opt = {}, names = []; for (const a of args) { const m = a.match(/^--([\w-]+)(?:=(.*))?$/); if (m) opt[m[1]] = m[2] === undefined ? true : m[2]; else names.push(a); }
const OUT = path.resolve(opt.out || path.join(ROOT, 'art/build/shots')), mime = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2', '.json': 'application/json', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav' };
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; font-src 'self' data:; media-src 'self' blob: data:";

/* the built-in page: only the engine files, no game rules, no interface */
const FILES = ['vendor/three.min.js', 'vendor/three-addons.min.js', 'src/toy-material.js', 'src/data.js', 'src/core.js', 'src/assets.js', 'src/stage.js', 'src/world.js', 'src/hero.js', 'src/pets-material.js', 'src/pets-look.js', 'src/bars.js'];
const PAGE = `<!doctype html><meta charset="utf-8"><style>html,body{margin:0;height:100%;background:#1b1440;overflow:hidden}canvas{display:block;width:100vw;height:100vh}</style><canvas id="c"></canvas>${FILES.map(f => `<script src="/${f}"></script>`).join('')}<script>(${function () {
  const E = window.EGG; window.X = { async boot() { const t = performance.now(); E.stage.fixedDpr = window.DPR || 1; E.stage.init(document.getElementById('c'), { preserve: true }); for (const n of window.EXTRA || []) E.assets.SETS[n] = { map: n + '.webp', mat: E.assets.SETS.bars1.mat }; const [r] = await Promise.all([E.assets.load(), E.assets.loadPets(['pets_a']), E.stage.ready]); E.assets.warm(E.stage.renderer); E.world.build(); X.hero = E.hero.create(); E.stage.scene.updateMatrixWorld(true); E.world.setLive({ income: 9, slots: 7, slotCost: 1000, cash: 4160, nextBar: E.bars.best(2), best: 67 }); X.load = Math.round(performance.now() - t); X.sets = r; },
    step(ms, dt) { dt = dt || 1000 / 60; for (let t = 0; t < ms; t += dt) { const d = dt / 1000, h = X.hero; h.update(d); E.bars.update(d); E.world.update(d, h.group.position); E.stage.view.target.copy(h.group.position); E.stage.update(d); } },
    at(x, z, deg) { X.hero.group.position.set(x, E.world.floorAt(x, z), z); X.hero.group.rotation.y = deg * Math.PI / 180; }, };
}.toString()})();X.boot().then(()=>document.title='ready',e=>{console.error(e.stack||e);document.title='fail'})</script>`;

/* engine shots: (E = EGG, X = page helpers). Time only moves through X.step, so they are frozen by construction. */
const look = deg => `function(E,X){X.at(0,6,${180 + deg});E.stage.view.yaw=${-deg}*Math.PI/180;E.stage.snap();X.step(500)}`;
const ENGINE = {
  start(E, X) { X.at(0, 3, 180); E.world.setGoal({ x: E.world.AT.pad[0], z: E.world.AT.pad[1], arrow: false }); E.stage.snap(); X.step(1900); },
  first(E, X) { X.at(0, 10, 180); E.stage.snap(); X.step(600); },
  goal(E, X) { X.at(1, 2, 150); E.world.setGoal({ x: E.world.AT.pad[0], z: E.world.AT.pad[1] }); E.stage.view.pitch = .56; E.stage.snap(); X.step(1900); },
  wide(E, X) { X.at(0, -3, 180); E.stage.shot('wide', 0); E.stage.snap(); X.step(600); },
  bare(E, X) { X.at(0, 9, 180); X.hero.group.visible = false; E.stage.snap(); X.step(500); },
  lift(E, X) { X.at(0, 4, 180); E.bars.hold(X.hero, E.bars.best(4)); E.stage.shot('lift', 0); E.stage.snap(); X.step(600); X.hero.play('lift', { cues: {} }); X.step(380); },
  lift12(E, X) { X.at(0, 4, 180); E.bars.hold(X.hero, 9); X.hero.arms(4); E.stage.shot('lift', 0); E.stage.snap(); X.step(600); X.hero.play('lift', { cues: {} }); X.step(380); },
  mega(E, X) { X.at(0, 4, 25); E.bars.hold(X.hero, 11); X.hero.arms(4); E.stage.shot({ base: 'lift', yaw: .1 }, 0); E.stage.snap(); X.step(600); X.hero.play('mega', { cues: {} }); X.step(520); },
  liftfront(E, X) { X.at(0, 4, 0); E.bars.hold(X.hero, E.bars.best(4)); E.stage.shot({ base: 'liftfront', yaw: .35 }, 0); E.stage.snap(); X.step(600); X.hero.play('lift', { cues: {} }); X.step(380); },
  ready(E, X) { X.at(0, 4, 20); E.bars.hold(X.hero, E.bars.best(4)); X.hero.arms(4); X.hero.ready(true); E.stage.shot({ base: 'lift', yaw: .1 }, 0); E.stage.snap(); X.step(900); },
  meter(E, X) { X.at(0, 9, 0); if (E.assets.has('egg')) X.hero.holdEgg(E.assets.egg('lucky')); X.hero.play('hold', { loop: true }); E.stage.meter(X.hero.group, 0); E.stage.snap(); X.step(900); },
  buy(E, X) { X.at(E.world.AT.pad[0], E.world.AT.pad[1], 160); E.stage.buy(0); E.stage.snap(); X.step(900); },
  pad(E, X) { X.at(E.world.AT.pad[0] - 6, E.world.AT.pad[1] + 4, 140); E.world.setGoal({ x: E.world.AT.pad[0], z: E.world.AT.pad[1] }); E.stage.view.yaw = -.6; E.stage.snap(); X.step(900); },
  trails(E, X) { const s = E.world.stations.trail; X.at(s.stand.x, s.stand.z, s.stand.ry * 57.3); E.stage.shot({ base: 'shop', yaw: s.cam }, 0); E.stage.snap(); X.step(600); },
  shop(E, X) { const s = E.world.stations.shop; X.at(s.stand.x, s.stand.z, s.stand.ry * 57.3); E.stage.shot({ base: 'shop', yaw: s.cam }, 0); E.stage.snap(); X.step(600); },
  slots(E, X) { const s = E.world.stations.slots; X.at(s.stand.x, s.stand.z, s.stand.ry * 57.3); E.stage.shot({ base: 'shop', yaw: s.cam }, 0); E.stage.snap(); X.step(600); },
  portal(E, X) { const s = E.world.stations.portal; E.world.setLive({ portal: 1 }); X.at(s.stand.x, s.stand.z, s.stand.ry * 57.3); E.stage.shot({ base: 'shop', yaw: s.cam, dist: 20 }, 0); E.stage.snap(); X.step(600); },
  pen(E, X) { X.at(0, -14, 180); E.stage.shot('pen', 0); E.stage.snap(); X.step(600); },
  giants(E, X) { X.at(-12, 6, 200); E.stage.shot({ base: 'follow', yaw: .55, dist: 20, pitch: .02, lookY: 7 }, 0); E.stage.snap(); X.step(600); },
  grass(E, X) { X.at(1, 8, 180); E.stage.shot({ base: 'lift', dist: 9, pitch: .3, lookY: 1.5 }, 0); E.stage.snap(); X.step(300); },
  back: look(180), left: look(-90), right: look(90), corner: look(45),
  run(E, X) { X.at(0, 8, 90); E.stage.shot({ dist: 17, fov: 50, pitch: .16, lookY: 3 }, 0); E.stage.snap(); X.hero.lookAt(null); for (let i = 0; i < 70; i++) { X.hero.move(16); X.hero.group.position.x = -12 + i * 16 / 60; X.step(16); } },
  'lift-strip'(E, X) { const n = 8; X.hero.group.visible = false; for (let i = 0; i < n; i++) { const h = E.hero.create(); h.group.position.set((i - (n - 1) / 2) * 7.6, 0, 4); h.arms(i % 5);  const b = E.bars.create(E.bars.best(4)); if (b) { h.attach(b.obj); b.held = h.group; b.obj.position.y = 0; } h.pose('lift', [0, .09, .18, .25, .43, .62, .66, .9][i]); h.face('strain'); h.update(.016); E.stage.scene.updateMatrixWorld(true); if (b) b.update(.016); } E.stage.shot({ dist: 62, fov: 34, pitch: .05, lookY: 4 }, 0); X.at(0, 4, 0); E.stage.snap(); E.stage.update(.016); },
  arms(E, X) { X.hero.group.visible = false; for (let i = 0; i < 5; i++) { const h = E.hero.create(); h.group.position.set((i - 2) * 4.4, 0, 6); h.arms(i); for (let k = 0; k < 60; k++) h.update(.05); } X.at(0, 6, 0); E.stage.shot({ dist: 24, fov: 36, pitch: .04, lookY: 2.8 }, 0); E.stage.snap(); E.stage.update(.016); },
  bars(E, X) { X.hero.group.visible = false; E.world.root.children.forEach(o => { if (!/static_city/.test(o.name)) o.visible = false; }); E.world.setLive({ nextBar: -1, best: '' }); for (const k in E.world.labels) E.world.labels[k].hidden = true; const S0 = E.stage.onRender; E.stage.onRender = null; void S0; for (let i = 0; i < 12; i++) { const b = E.bars.create(i); if (!b) continue; E.stage.hub.add(b.obj); b.obj.position.set((i % 4 - 1.5) * 10.4, 2 + (2 - (i / 4 | 0)) * 5.6, -26); b.obj.rotation.y = .42; } E.stage.director(c => { c.position.set(0, 9, 22); c.fov = 33; c.updateProjectionMatrix(); c.lookAt(0, 7.8, -26); }); X.step(60); },
  clips(E, X) { const L = X.hero.clips.filter(c => !/\+|tpose/i.test(c)), per = 10; X.hero.group.visible = false; L.forEach((c, i) => { const h = E.hero.create(); h.group.position.set((i % per - (per - 1) / 2) * 5.4, 0, 6 - (i / per | 0) * 9); h.group.rotation.y = .3; h.pose(c, .45); h.update(.016); }); E.stage.shot({ dist: 46, fov: 36, pitch: .34, lookY: 2 }, 0); X.at(0, 2, 0); E.stage.snap(); E.stage.update(.016); },
  face(E, X) { X.at(0, 9, 18); E.stage.shot({ dist: 9, fov: 34, pitch: .06, lookY: 3 }, 0); E.stage.snap(); X.step(1200); },
  finishes(E, X) { X.hero.group.visible = false; const K = E.petKit; const L = [null, 'gold', 'crystal', 'rainbow', 'flame']; L.forEach((l, i) => ['pup', 'owl', 'drake'].forEach((b, j) => { const p = K.make({ body: b, colors: [['#c98a4b', '#fff0d2', '#5b3a2e'], ['#6E94F0', '#E9F1FF', '#FFCB47'], ['#E8361F', '#FFB02E', '#5E1D3A']][j], eye: 'glossy', mouth: 'smile', scale: 3.4 }); p.mesh.position.set((i - 2) * 4.6, 0, 8 - j * 5.2); p.mesh.rotation.y = .25; if (l) E.petLook.apply(p, l); E.stage.hub.add(p.mesh); })); X.at(0, 4, 0); E.stage.shot({ dist: 25, fov: 38, pitch: .42, lookY: 1.6 }, 0); E.stage.snap(); X.step(400); },
  'finish-close'(E, X) { X.hero.group.visible = false; const K = E.petKit; [null, 'gold', 'crystal', 'rainbow', 'flame'].forEach((l, i) => [['pup', ['#c98a4b', '#fff0d2', '#5b3a2e']], ['drake', ['#E8361F', '#FFB02E', '#5E1D3A']]].forEach(([b, c], j) => { const p = K.make({ body: b, colors: c, eye: 'glossy', mouth: 'smile', scale: 3.4 }); p.mesh.position.set((i - 2) * 4.1, j * 4.6, 6); p.mesh.rotation.y = .35; if (l) E.petLook.apply(p, l); E.stage.hub.add(p.mesh); })); E.stage.director(c => { c.position.set(0, 4.6, 26); c.fov = 27; c.updateProjectionMatrix(); c.lookAt(0, 4.4, 6); }); X.step(400); },
  eggs(E, X) { X.hero.group.visible = false; const L = E.assets.EGG_LOOKS; L.forEach((l, i) => { const g = E.assets.egg(l); if (!g) return; g.scale.setScalar(1.9); g.position.set((i % 6 - 2.5) * 3.6, i < 6 ? 5 : .6, 10); g.rotation.y = .3; E.stage.hub.add(g); }); E.stage.director(c => { c.position.set(0, 5, 30); c.fov = 31; c.updateProjectionMatrix(); c.lookAt(0, 4.6, 10); }); X.step(50); },
  penfull(E, X) { const K = E.petKit, B = ['pup', 'owl', 'drake', 'hopper'], C = [['#c98a4b', '#fff0d2', '#5b3a2e'], ['#6E94F0', '#E9F1FF', '#FFCB47'], ['#E8361F', '#FFB02E', '#5E1D3A'], ['#FF8FC8', '#FFF0F8', '#B14BE0']], L = [null, 'gold', null, 'crystal', 'rainbow', null, 'gold', null, null, 'crystal'], names = ['Pebble Pup', 'Dusk Owl', 'Ember Drake', 'Clover Hopper'], R = [['COMMON', '#ffffff'], ['RARE', '#5CC8FF'], ['EPIC', '#D88BFF'], ['LEGENDARY', '#FFC93A']];
    L.forEach((l, i) => { const p = K.make({ body: B[i % 4], colors: C[i % 4], eye: 'glossy', mouth: 'smile', scale: i === 4 ? 6.4 : 3.6 }); p.mesh.position.set([-14, -8, -2.5, 4, 11, 15, -15, -6, 8, 1][i], 0, i < 6 ? -13 - i % 2 * 3 : -23 - i % 3 * 3); p.mesh.rotation.y = (i % 3 - 1) * .4; if (l) E.petLook.apply(p, l); E.stage.hub.add(p.mesh); const r = R[i % 4]; E.stage.label({ pos: { x: p.mesh.position.x, y: i === 4 ? 7.6 : 4.6, z: p.mesh.position.z }, size: .42, minPx: 6, far: 70 }, [{ t: r[0], c: r[1], s: .8 }, { t: (l && l !== 'x' ? l[0].toUpperCase() + l.slice(1) + ' ' : '') + names[i % 4], c: '#fff' }, { t: '$' + (5 + i * 7) + '/s', c: '#7DFF3C', c2: '#22C40A' }]); });
    X.at(-1, -2, 180); E.stage.snap(); X.step(600); },
  top(E, X) { X.hero.group.visible = false; E.stage.director(c => { c.position.set(0, 92, 0); c.up.set(0, 0, -1); c.fov = 62; c.updateProjectionMatrix(); c.lookAt(0, 0, -.01); }); X.step(50); },
  city(E, X) { X.at(0, 9, 180); E.stage.director(c => { c.position.set(0, 62, 70); c.fov = 64; c.updateProjectionMatrix(); c.lookAt(0, 26, -30); }); X.step(50); },
  sky(E, X) { X.at(0, 9, 180); E.stage.director(c => { c.position.set(0, 6, 34); c.fov = 60; c.updateProjectionMatrix(); c.lookAt(-6, 40, -10); }); X.step(50); },
  sun(E, X) { X.at(0, 9, 180); E.stage.director(c => { c.position.set(0, 6, 0); c.fov = 60; c.updateProjectionMatrix(); c.lookAt(-52, 60, 43); }); X.step(50); },
  hatch(E, X) { X.at(1.6, 3, -20); E.stage.dim(.45, 1, { x: 0, z: 2, r: 5 }); E.stage.shot('hatch', 0); E.stage.snap(); X.step(500); },
  dropin(E, X) { X.at(0, 5, 200); E.stage.shot({ base: 'lift', yaw: .3 }, 0); E.stage.snap(); E.bars.dropIn(E.bars.best(4), { hero: X.hero }); X.step(760); }
};
const GAME = ['start', 'lift-lock', 'mega-slam', 'aim', 'launch', ...Array.from({ length: 12 }, (_, i) => 'place-' + String(i + 1).padStart(2, '0')), 'land', 'hatch-still', 'reveal', 'shop', 'trails', 'album', 'rebirth', 'pen', 'weights-lineup', 'weights-black', 'pets-colour', 'pets-black'];

/* virtual clock for the real game page */
const CLOCK = `(()=>{let now=1000,id=1,raf=[],tm=[];const P=Object.getPrototypeOf(performance);let seed=7;Math.random=()=>(seed=(seed*16807)%2147483647)/2147483647;P.now=()=>now;const D0=1767225600000;Date.now=()=>D0+now;window.requestAnimationFrame=f=>{raf.push([id,f]);return id++};window.cancelAnimationFrame=i=>{raf=raf.filter(r=>r[0]!==i)};
window.setTimeout=(f,ms,...a)=>{tm.push({i:id,t:now+(+ms||0),f,a});return id++};window.setInterval=(f,ms,...a)=>{tm.push({i:id,t:now+(+ms||0),f,a,e:Math.max(4,+ms||0)});return id++};window.clearTimeout=window.clearInterval=i=>{tm=tm.filter(q=>q.i!==i)};
window.__run=ms=>{const end=now+ms;while(now<end){now+=1000/60;for(let g=0;g<200;g++){tm.sort((a,b)=>a.t-b.t);const q=tm[0];if(!q||q.t>now)break;if(q.e){q.t+=q.e}else tm.shift();typeof q.f==='function'&&q.f(...q.a)}const r=raf;raf=[];r.forEach(x=>x[1](now))}}})();`;

const walk = d => fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]) : [];
const props = f => { try { const b = fs.readFileSync(f), j = JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12))); return j.scenes[0].nodes.length; } catch (e) { return 0; } };   // top-level nodes of a GLB
function locate(url) {
  let f = path.join(ROOT, url); if (!f.startsWith(ROOT)) return null; if (opt.extra && /^\/?assets\//.test(url)) { const e = path.join(path.resolve(opt.extra), path.basename(url)), q = [e, e.replace(/\.webp$/, '.png')].find(x => fs.existsSync(x)); if (q) return q; } if (fs.existsSync(f) && fs.statSync(f).isFile()) return f; const m = url.match(/^\/?assets\/(.+)\.(glb|webp)$/);
  if (m && opt.draft) { // exact name first, then the test bake called name_tag.glb with the most props in it (a half set must not win just because it is newer), with a picture of the same name
    const all = walk(path.join(ROOT, 'art/build')).filter(x => /\.(glb|png)$/.test(x)), g = all.filter(x => x.endsWith('.glb') && (path.basename(x) === m[1] + '.glb' || path.basename(x).startsWith(m[1] + '_'))).map(x => [x, [x.replace(/\.glb$/, '.png'), path.join(path.dirname(x), 'atlas.png')].find(p => all.includes(p))]).filter(q => q[1]); g.sort((a, b) => (path.basename(b[0]) === m[1] + '.glb') - (path.basename(a[0]) === m[1] + '.glb') || props(b[0]) - props(a[0]) || fs.statSync(b[0]).mtimeMs - fs.statSync(a[0]).mtimeMs); if (g[0]) return g[0][m[2] === 'glb' ? 0 : 1]; }
  if (m && opt.draft && m[2] === 'webp') { const q = walk(path.join(ROOT, 'art/build')).find(x => path.basename(x) === m[1] + '.png'); if (q) return q; }   // a sheet without a model
  if (m && opt.proof) { const k = { 'hero.glb': 'hero.quant.glb', 'hero.webp': 'atlas.webp', 'hero_face.webp': 'face.webp' }[m[1] + '.' + m[2]]; if (k) return path.join(opt.proof, k); } return null;
}
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/__engine') { r.writeHead(200, { 'content-type': 'text/html', 'content-security-policy': CSP }); return r.end(PAGE); } const f = locate(u === '/' ? '/next.html' : u); if (!f) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream', 'content-security-policy': CSP, 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(r); });

(async () => {
  await new Promise(k => srv.listen(opt.serve ? (+opt.serve || 8080) : 0, '127.0.0.1', k)); const base = 'http://127.0.0.1:' + srv.address().port; if (opt.serve) { console.log('serving ' + ROOT + ' at ' + base + '/next.html   (stage only: ' + base + '/__engine)'); return; }
  fs.mkdirSync(OUT, { recursive: true }); const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }); const s = opt.size || 'both', sizes = s === 'both' ? [['', 1600, 900, 1], ['-phone', 412, 915, 2]] : s === 'desktop' ? [['', 1600, 900, 1]] : s === 'phone' ? [['-phone', 412, 915, 2]] : [['-' + s, ...s.split('x').map(Number), 1]];
  const list = names.length ? names : opt.game ? GAME : Object.keys(ENGINE), rows = []; let bad = 0;
  for (const n of list) for (const [tag, w, h, d] of sizes) {
    const dpr = +opt.dpr || d, p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: dpr }), errs = []; p.on('console', m => m.type() === 'error' && !/404/.test(m.text()) && errs.push(m.text().slice(0, 900))); p.on('pageerror', e => errs.push('page: ' + e.message)); p.on('request', q => { if (!q.url().startsWith(base) && !/^(blob|data):/.test(q.url())) errs.push('OUTSIDE REQUEST ' + q.url()); });
    try {
      let info; if (opt.game) { await p.addInitScript(CLOCK); await p.goto(base + '/next.html?shot=' + n); for (let i = 0; i < 400; i++) { const ok = await p.evaluate(() => { window.__run(34); return !!(window.EGG && EGG.main && (EGG.main.ready || document.title === 'ready')); }); if (ok) break; await new Promise(k => setTimeout(k, 60)); } const ms = await p.evaluate(n => EGG.main && EGG.main.shot ? EGG.main.shot(n) : 1000, n); await p.evaluate(ms => window.__run(ms || 0), ms); info = await p.evaluate(() => EGG.stage && EGG.stage.info()); }
      else { if (!ENGINE[n]) { console.log('no engine shot "' + n + '". Known: ' + Object.keys(ENGINE).join(' ')); await p.close(); continue; } await p.addInitScript(`window.DPR=${dpr};window.EXTRA=${JSON.stringify(opt.extra ? fs.readdirSync(opt.extra).filter(x => /^x_.*\.glb$/.test(x)).map(x => x.slice(0, -4)) : [])}`); await p.goto(base + '/__engine'); for (let i = 0; i < 900; i++) { const t = await p.title(); if (/ready|fail/.test(t)) break; await new Promise(k => setTimeout(k, 100)); } const src = typeof ENGINE[n] === 'string' ? ENGINE[n] : ENGINE[n].toString().replace(/^(['"\w-]+)\(/, 'function('); info = await p.evaluate(`(async()=>{await (${src})(EGG,X);EGG.stage.render();return Object.assign({load:X.load,missing:X.sets.missing.join(' '),clips:X.hero.clips.length},EGG.stage.info())})()`); }
      const f = path.join(OUT, n + tag + '.png'); await p.screenshot({ path: f }); rows.push({ shot: n + tag, calls: info && info.calls, triangles: info && info.tris, textures: info && info.tex, loadMs: info && info.load, missing: info && info.missing });
      if (opt.report) console.log(n + tag + ': ' + (await p.evaluate(() => EGG.stage.report().slice(0, 24).map(r => r[0] + ' ' + Math.round(r[1]) + (r[2] > 1 ? ' (' + r[2] + ' meshes)' : '')).join(' | '))));
      if (opt.pick) console.log('pick: ' + await p.evaluate(q => { const [x, y] = q.split(',').map(Number), r = new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), EGG.stage.camera); return r.intersectObjects(EGG.stage.hub.children, true).slice(0, 4).map(h => h.object.name + ' ' + h.point.toArray().map(v => v.toFixed(1)) + ' d ' + h.distance.toFixed(1)).join(' | '); }, opt.pick));
      if (opt.grey) { const q = await b.newPage({ viewport: { width: w, height: h } }); await q.setContent(`<style>body{margin:0}img{width:100vw;filter:grayscale(1) blur(9px)}</style><img src="data:image/png;base64,${fs.readFileSync(f).toString('base64')}">`); await q.screenshot({ path: f.replace('.png', '-grey.png') }); await q.close(); }
    } catch (e) { errs.push(String(e.message).slice(0, 900)); }
    if (errs.length) { bad++; console.log('!! ' + n + tag + '\n   ' + [...new Set(errs)].join('\n   ')); } await p.close();
  }
  console.table(rows); if (rows.some(r => r.calls > 100 || r.triangles > 180000)) console.log('OVER BUDGET (100 draw calls, 180000 triangles): ' + rows.filter(r => r.calls > 100 || r.triangles > 180000).map(r => r.shot).join(', '));
  console.log('pictures: ' + OUT); await b.close(); srv.close(); process.exitCode = bad ? 1 : 0;
})();
