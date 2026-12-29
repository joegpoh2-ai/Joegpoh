// node pack.mjs <raw.glb> <out.glb> [<atlas.png> <out.webp> [quality]]
// Quantises a Blender GLB (no meshopt: that needs WebAssembly) and turns its atlas into WebP. Needs gltfpack and sharp (npm i gltfpack sharp).
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { createRequire } from 'module';
const NM = process.env.NM || '/tmp/claude-0/s/693399703448/scratchpad/research/tech/web/node_modules', sharp = createRequire(NM + '/x.js')('sharp');
const [,, I, O, A, W, Q = '88'] = process.argv;
// -kn/-km keep names, -kv keeps UVs (the GLB has no texture of its own), -vtf float UVs, -vp/-vn/-at/-ar precision
execFileSync('node', [NM + '/gltfpack/cli.js', '-i', path.resolve(I), '-o', path.resolve(O), '-kn', '-km', '-kv', '-vp', '14', '-vtf', '-vn', '8', '-at', '14', '-ar', '12', '-af', '30'], { stdio: 'inherit' });
console.log(O, fs.statSync(O).size, 'bytes from', fs.statSync(I).size);
if (A) { await sharp(A).webp({ quality: +Q, smartSubsample: true, effort: 6 }).toFile(W); console.log(W, fs.statSync(W).size, 'bytes'); }
