// node bundle.mjs <path to three package> <out dir>
import { build } from 'esbuild'; import path from 'path'; import fs from 'fs'; import zlib from 'zlib';
const three = path.resolve(process.argv[2]), out = path.resolve(process.argv[3]);
// The addons import from 'three'. Point that at the global made by vendor/three.min.js, so there is only ONE copy of three.
const shim = { name: 'three-global', setup(b) {
  b.onResolve({ filter: /^three$/ }, () => ({ path: 'three', namespace: 'g' }));
  b.onLoad({ filter: /.*/, namespace: 'g' }, () => ({ contents: 'module.exports = window.THREE', loader: 'js' }));
  b.onResolve({ filter: /^three\/examples\// }, a => ({ path: path.join(three, a.path.slice(6)) })); } };
const o = { bundle: true, minify: true, format: 'iife', globalName: 'THREEX', target: 'es2019', legalComments: 'inline', logLevel: 'warning' };
await build({ ...o, entryPoints: ['addons.entry.js'], plugins: [shim], outfile: out + '/three-addons.min.js' });
for (const f of [three + '/build/three.min.js', out + '/three-addons.min.js']) { const b = fs.readFileSync(f); console.log(path.basename(f), b.length, 'gzip', zlib.gzipSync(b, { level: 9 }).length); }
