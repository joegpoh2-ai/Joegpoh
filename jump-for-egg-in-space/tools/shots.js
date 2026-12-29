#!/usr/bin/env node
/* shots.js - named screenshots with frozen time, plus draw calls and triangles.

   NODE_PATH=$(npm root -g) nice -n 10 node tools/shots.js [options] [shot ...]
     no shots          the engine set (all of ENGINE below)
     --game            open next.html instead of the built-in stage page, and drive EGG.main (see GAME below)
     --size=both       both | desktop (1600x900) | phone (412x915) | WxH
     --out=DIR         default <scratch>/shots or art/build/shots
     --dpr=1           device pixel ratio (phone defaults to 2)
     --draft           missing assets/x.glb and x.webp are taken from the art/build folders (x.glb and x.png: art that is not packed yet)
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
const FILES = ['vendor/three.min.js', 'vendor/three-addons.min.js', 'src/toy-material.js', 'src/assets.js', 'src/stage.js', 'src/world.js', 'src/hero.js', 'src/bars.js'];
const PAGE = `<!doctype html><meta charset="utf-8"><style>html,body{margin:0;height:100%;background:#1b1440;overflow:hidden}canvas{display:block;width:100vw;height:100vh}</style><canvas id="c"></canvas>${FILES.map(f => `<script src="/${f}"></script>`).join('')}<script>(${function () {
  const E = window.EGG; window.X = { async boot() { const t = performance.now(); E.stage.fixedDpr = window.DPR || 1; E.stage.init(document.getElementById('c'), { preserve: true }); const r = await E.assets.load(); E.assets.warm(E.stage.renderer); E.world.build(); X.hero = E.hero.create(); E.stage.scene.updateMatrixWorld(true); X.load = Math.round(performance.now() - t); X.sets = r; },
    step(ms, dt) { dt = dt || 1000 / 60; for (let t = 0; t < ms; t += dt) { const d = dt / 1000, h = X.hero; h.update(d); E.bars.update(d); E.world.update(d, X.goalFrom || null); E.stage.view.target.copy(h.group.position); E.stage.update(d); } },
    at(x, z, deg) { X.hero.group.position.set(x, E.world.floorAt(x, z), z); X.hero.group.rotation.y = deg * Math.PI / 180; }, };
}.toString()})();X.boot().then(()=>document.title='ready',e=>{console.error(e.stack||e);document.title='fail'})</script>`;

/* engine shots: (E = EGG, X = page helpers). Time only moves through X.step, so they are frozen by construction. */
const ENGINE = {
  start(E, X) { X.at(0, 9, 28); E.world.setPortholes(3, true); E.world.setRecord(.45, true); const s = E.stage.shot('walk', 0); void s; E.bars.stand(E.bars.best(2)); X.goalFrom = X.hero.group.position; E.world.setGoal({ x: -7, z: 0, r: 4.4 }); E.stage.snap(); X.step(1900); },
  bare(E, X) { X.at(0, 9, 180); X.hero.group.visible = false; E.stage.snap(); X.step(500); },
  'lift-lock'(E, X) { X.at(-7, 0, 0); E.bars.hold(X.hero, E.bars.best(4)); E.stage.shot('lift', 0); E.stage.snap(); X.step(600); X.hero.play('lift', { cues: {} }); X.step(380); },
  ready(E, X) { X.at(-7, 0, 20); E.bars.hold(X.hero, E.bars.best(4)); X.hero.arms(4); X.hero.ready(true); E.stage.shot('lift', 0); E.stage.snap(); X.step(900); },
  'lift-strip'(E, X) { const n = 8; X.hero.group.visible = false; for (let i = 0; i < n; i++) { const h = E.hero.create(); h.group.position.set((i - (n - 1) / 2) * 7.6, 0, 4); h.arms(i % 5);  const b = E.bars.create(E.bars.best(4)); if (b) { h.attach(b.obj); b.held = h.group; b.obj.position.y = 0; } h.pose('lift', [0, .09, .18, .25, .43, .62, .66, .9][i]); h.face('strain'); h.update(.016); E.stage.scene.updateMatrixWorld(true); if (b) b.update(.016); } E.stage.shot({ dist: 62, fov: 34, pitch: .05, lookY: 4 }, 0); X.at(0, 4, 0); E.stage.snap(); E.stage.update(.016); },
  run(E, X) { X.at(0, 8, 90); E.stage.shot({ dist: 17, fov: 50, pitch: .16, lookY: 3 }, 0); E.stage.snap(); X.hero.lookAt(null); for (let i = 0; i < 70; i++) { X.hero.move(16); X.hero.group.position.x = -12 + i * 16 / 60; X.step(16); } },
  launch(E, X) { X.at(7, -7, 0); X.hero.group.position.y = E.world.floorAt(7, -7) + 4.2; E.world.setNest(-.6); X.hero.play('bounce', { from: .5 }); E.stage.shot('nest', 0); E.stage.snap(); X.step(100); },
  shop(E, X) { const s = E.world.stations.shop.stand; X.at(s.x, s.z, E.world.stations.shop.ry * 57.3 + 180); E.stage.shot({ base: 'shop', yaw: E.world.stations.shop.cam }, 0); E.stage.snap(); X.step(600); },
  trails(E, X) { const s = E.world.stations.trail.stand; X.at(s.x, s.z, E.world.stations.trail.ry * 57.3 + 180); E.stage.shot({ base: 'shop', yaw: E.world.stations.trail.cam }, 0); E.stage.snap(); X.step(600); },
  pen(E, X) { X.at(0, -24, 180); E.stage.shot('pen', 0); E.stage.snap(); X.step(600); },
  clips(E, X) { const L = X.hero.clips.filter(c => !/\+|tpose/i.test(c)), per = 10; X.hero.group.visible = false; L.forEach((c, i) => { const h = E.hero.create(); h.group.position.set((i % per - (per - 1) / 2) * 5.4, 0, 6 - (i / per | 0) * 9); h.group.rotation.y = .3; h.pose(c, .45); h.update(.016); }); E.stage.shot({ dist: 46, fov: 36, pitch: .34, lookY: 2 }, 0); X.at(0, 2, 0); E.stage.snap(); E.stage.update(.016); },
  behind(E, X) { X.at(-9, -8.5, 180); E.stage.snap(); X.step(900); },
  back(E, X) { X.at(0, -10, 0); E.stage.view.yaw = Math.PI; E.stage.snap(); X.step(600); },
  left(E, X) { X.at(0, 0, -90); E.stage.view.yaw = Math.PI / 2; E.stage.snap(); X.step(600); },
  right(E, X) { X.at(0, 0, 90); E.stage.view.yaw = -Math.PI / 2; E.stage.snap(); X.step(600); },
  face(E, X) { X.at(0, 9, 18); E.stage.shot({ dist: 9, fov: 34, pitch: .06, lookY: 3 }, 0); E.stage.snap(); X.step(1200); },
  faceback(E, X) { X.at(0, 9, 205); E.stage.shot({ dist: 9, fov: 34, pitch: .06, lookY: 3 }, 0); E.stage.snap(); X.step(1200); },
  top(E, X) { X.hero.group.visible = false; E.stage.director(c => { c.position.set(0, 74, -8); c.up.set(0, 0, -1); c.fov = 62; c.updateProjectionMatrix(); c.lookAt(0, 0, -8.01); }); X.step(50); },
  sky(E, X) { X.at(0, 9, 180); E.stage.director(c => { c.position.set(0, 6, 34); c.fov = 60; c.updateProjectionMatrix(); c.lookAt(0, 26, -30); }); X.step(50); },
  hatch(E, X) { X.at(1.6, 3, -20); E.stage.dim(.45, 1, { x: 0, z: 2, r: 5 }); E.stage.shot('hatch', 0); E.stage.snap(); X.step(500); },
  dropin(E, X) { X.at(-2, 3, -60); E.stage.shot({ dist: 17, fov: 50, pitch: .14, lookY: 3.5 }, 0); E.stage.snap(); E.bars.dropIn(E.bars.best(4)); X.step(760); }
};
const GAME = ['start', 'lift-lock', 'mega-slam', 'aim', 'launch', ...Array.from({ length: 12 }, (_, i) => 'place-' + String(i + 1).padStart(2, '0')), 'land', 'hatch-still', 'reveal', 'shop', 'trails', 'album', 'rebirth', 'pen', 'weights-lineup', 'weights-black', 'pets-colour', 'pets-black'];

/* virtual clock for the real game page */
const CLOCK = `(()=>{let now=1000,id=1,raf=[],tm=[];const P=Object.getPrototypeOf(performance);let seed=7;Math.random=()=>(seed=(seed*16807)%2147483647)/2147483647;P.now=()=>now;const D0=1767225600000;Date.now=()=>D0+now;window.requestAnimationFrame=f=>{raf.push([id,f]);return id++};window.cancelAnimationFrame=i=>{raf=raf.filter(r=>r[0]!==i)};
window.setTimeout=(f,ms,...a)=>{tm.push({i:id,t:now+(+ms||0),f,a});return id++};window.setInterval=(f,ms,...a)=>{tm.push({i:id,t:now+(+ms||0),f,a,e:Math.max(4,+ms||0)});return id++};window.clearTimeout=window.clearInterval=i=>{tm=tm.filter(q=>q.i!==i)};
window.__run=ms=>{const end=now+ms;while(now<end){now+=1000/60;for(let g=0;g<200;g++){tm.sort((a,b)=>a.t-b.t);const q=tm[0];if(!q||q.t>now)break;if(q.e){q.t+=q.e}else tm.shift();typeof q.f==='function'&&q.f(...q.a)}const r=raf;raf=[];r.forEach(x=>x[1](now))}}})();`;

const walk = d => fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name)]) : [];
const props = f => { try { const b = fs.readFileSync(f), j = JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12))); return j.scenes[0].nodes.length; } catch (e) { return 0; } };   // top-level nodes of a GLB
function locate(url) {
  let f = path.join(ROOT, url); if (!f.startsWith(ROOT)) return null; if (fs.existsSync(f) && fs.statSync(f).isFile()) return f; const m = url.match(/^\/?assets\/(.+)\.(glb|webp)$/);
  if (m && opt.draft) { // exact name first, then the test bake called name_tag.glb with the most props in it (a half set must not win just because it is newer), with a picture of the same name
    const all = walk(path.join(ROOT, 'art/build')).filter(x => /\.(glb|png)$/.test(x)), g = all.filter(x => x.endsWith('.glb') && (path.basename(x) === m[1] + '.glb' || path.basename(x).startsWith(m[1] + '_'))).map(x => [x, [x.replace(/\.glb$/, '.png'), path.join(path.dirname(x), 'atlas.png')].find(p => all.includes(p))]).filter(q => q[1]); g.sort((a, b) => (path.basename(b[0]) === m[1] + '.glb') - (path.basename(a[0]) === m[1] + '.glb') || props(b[0]) - props(a[0]) || fs.statSync(b[0]).mtimeMs - fs.statSync(a[0]).mtimeMs); if (g[0]) return g[0][m[2] === 'glb' ? 0 : 1]; }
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
      else { if (!ENGINE[n]) { console.log('no engine shot "' + n + '". Known: ' + Object.keys(ENGINE).join(' ')); await p.close(); continue; } await p.addInitScript(`window.DPR=${dpr}`); await p.goto(base + '/__engine'); for (let i = 0; i < 900; i++) { const t = await p.title(); if (/ready|fail/.test(t)) break; await new Promise(k => setTimeout(k, 100)); } const src = ENGINE[n].toString().replace(/^(['"\w-]+)\(/, 'function('); info = await p.evaluate(`(async()=>{await (${src})(EGG,X);EGG.stage.render();return Object.assign({load:X.load,missing:X.sets.missing.join(' '),clips:X.hero.clips.length},EGG.stage.info())})()`); }
      const f = path.join(OUT, n + tag + '.png'); await p.screenshot({ path: f }); rows.push({ shot: n + tag, calls: info && info.calls, triangles: info && info.tris, textures: info && info.tex, loadMs: info && info.load, missing: info && info.missing });
      if (opt.report) console.log(n + tag + ': ' + (await p.evaluate(() => EGG.stage.report().slice(0, 24).map(r => r[0] + ' ' + Math.round(r[1]) + (r[2] > 1 ? ' (' + r[2] + ' meshes)' : '')).join(' | '))));
      if (opt.pick) console.log('pick: ' + await p.evaluate(q => { const [x, y] = q.split(',').map(Number), r = new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), EGG.stage.camera); return r.intersectObjects(EGG.stage.hub.children, true).slice(0, 4).map(h => h.object.name + ' ' + h.point.toArray().map(v => v.toFixed(1)) + ' d ' + h.distance.toFixed(1)).join(' | '); }, opt.pick));
      if (opt.grey) { const q = await b.newPage({ viewport: { width: w, height: h } }); await q.setContent(`<style>body{margin:0}img{width:100vw;filter:grayscale(1) blur(9px)}</style><img src="data:image/png;base64,${fs.readFileSync(f).toString('base64')}">`); await q.screenshot({ path: f.replace('.png', '-grey.png') }); await q.close(); }
    } catch (e) { errs.push(String(e.message).slice(0, 900)); }
    if (errs.length) { bad++; console.log('!! ' + n + tag + '\n   ' + [...new Set(errs)].join('\n   ')); } await p.close();
  }
  console.table(rows); if (rows.some(r => r.calls > 100 || r.triangles > 150000)) console.log('OVER BUDGET (100 draw calls, 150000 triangles): ' + rows.filter(r => r.calls > 100 || r.triangles > 150000).map(r => r.shot).join(', '));
  console.log('pictures: ' + OUT); await b.close(); srv.close(); process.exitCode = bad ? 1 : 0;
})();
