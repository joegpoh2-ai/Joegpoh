// Builds assets/icons.webp (everything the menus draw) and writes the cell table into src/ui.js.
//   node art/web/icons.mjs            icons, weights, trails, hens, helmets -> assets/icons.webp
//   node art/web/icons.mjs boot       the opening picture, inlined into next.html
//   node art/web/icons.mjs pets       placeholder pets -> art/web/icons.pets.webp (dev page only)
// SWAP IN REAL RENDERS: put a square transparent PNG (512 px, no outline) at art/build/ui-icons/<name>.png, for
// example bar-3.png, hen-0.png, coin.png, pet-12.png, and run again. It replaces the drawing and gets the same ink edge.
import { readFileSync, writeFileSync, existsSync } from 'fs';
import { picture, edge, sharp, N } from './icons.render.mjs';
import * as art from './icons.art.mjs';
const here = p => new URL(p, import.meta.url).pathname, OVER = here('../build/ui-icons/');
async function cell(name, layers, size, opt = {}) {
  const f = OVER + name.replace('/', '-') + '.png'; let raw;
  if (existsSync(f)) { const pad = 20; raw = edge(await sharp(f).ensureAlpha().trim().resize(N - 2 * pad, N - 2 * pad, { fit: 'contain', background: '#0000' }).extend({ top: pad, bottom: pad, left: pad, right: pad, background: '#0000' }).raw().toBuffer(), N, 8); console.log('render', name); }
  else raw = await picture(layers, opt);
  return sharp(raw, { raw: { width: N, height: N, channels: 4 } }).resize(size, size, { kernel: 'lanczos3' }).png().toBuffer();
}
async function sheet(groups, W, out, quality) {
  const put = [], map = {}; let y = 0;
  for (const { items, size, opt } of groups) { const cols = Math.floor(W / (size + 4)); let i = 0;
    for (const [name, ly] of items) { const x = (i % cols) * (size + 4) + 2, Y = y + Math.floor(i / cols) * (size + 4) + 2; put.push({ input: await cell(name, ly, size, opt), left: x, top: Y }); map[name] = [x, Y, size]; i++; }
    y += Math.ceil(i / cols) * (size + 4); }
  await sharp({ create: { width: W, height: y, channels: 4, background: '#0000' } }).composite(put).webp({ quality, alphaQuality: 90, effort: 6, smartSubsample: true }).toFile(out);
  return { w: W, h: y, map };
}
const list = (k, a) => a.map((v, i) => [`${k}/${i}`, v]);
if (process.argv[2] === 'pets') {
  const { PETS } = await import('./icons.pets.mjs'), m = await sheet([{ items: list('pet', PETS), size: 200 }], 2040, here('icons.pets.webp'), 80);
  writeFileSync(here('icons.pets.js'), `// made by icons.mjs pets\nwindow.PET_PICS = ${JSON.stringify(m)};\n`); console.log(m.w, m.h);
} else if (process.argv[2] === 'boot') { // the opening picture goes straight into next.html
  const b = await sharp(await sharp(await picture(art.BOOT, { fit: true, ink: 5 }), { raw: { width: N, height: N, channels: 4 } }).trim().png().toBuffer()).webp({ quality: 74, effort: 6 }).toBuffer(), f = here('../../next.html');
  writeFileSync(f, readFileSync(f, 'utf8').replace(/data:image\/webp;base64,[^"]*/, 'data:image/webp;base64,' + b.toString('base64'))); console.log('boot', b.length);
} else {
  const m = await sheet([{ items: Object.entries(art.ICONS), size: 200 }, { items: [...list('bar', art.BARS), ...list('hen', art.HENS)], size: 252 }, { items: list('trail', art.TRAILS), size: 336, opt: { fit: false } }, { items: list('helmet', art.HELMETS), size: 288 }], 2048, here('../../assets/icons.webp'), 72);
  const f = here('../../src/ui.js'), txt = `/*ATLAS*/${JSON.stringify(m)}/*END*/`;
  if (existsSync(f)) writeFileSync(f, readFileSync(f, 'utf8').replace(/\/\*ATLAS\*\/[\s\S]*?\/\*END\*\//, () => txt));
  writeFileSync(here('icons.json'), JSON.stringify(m)); console.log(m.w, m.h);
}
