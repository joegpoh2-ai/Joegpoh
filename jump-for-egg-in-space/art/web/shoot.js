// node shoot.js <www dir> <out dir> shot[:w:h[:query]] ...
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const [,, www, out, ...shots] = process.argv, mime = { '.html': 'text/html', '.js': 'text/javascript', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary' };
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob: data:; worker-src 'self' blob:"; // same shape as the Playables test policy
const srv = http.createServer((q, r) => { const f = path.join(www, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream', 'content-security-policy': CSP }); r.end(b); }); }).listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const s of shots) { const [n, w = 1200, h = 750, q = ''] = s.split(':'); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 }); p.on('console', m => m.type() === 'error' && console.log('ERR', m.text().slice(0, 600))); p.on('pageerror', e => console.log('PAGEERR', e.message));
    await p.goto(`http://127.0.0.1:${srv.address().port}/?shot=${n}&dpr=${w > 900 ? 1.5 : 2}&${q}`); await p.waitForFunction(() => /ready|fail/.test(document.title), null, { timeout: 60000 }); console.log(JSON.stringify(await p.evaluate(() => window.INFO)));
    await p.screenshot({ path: `${out}/${n}${q ? '-' + q.replace(/\W+/g, '_') : ''}.png` }); await p.close(); }
  await b.close(); srv.close(); });
