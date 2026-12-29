// Draws the expression sheet (4 x 2 cells, 256 x 160 each) as SVG and writes face.webp + face.png
import sharp from 'sharp'; import fs from 'fs';
const ink = '#2b1330', brow = '#4a2029', W = 256, H = 160;
const L = 84, R = 172, EY = 70; // eye centres
const eye = (x, o = {}) => { const h = o.h ?? 30, w = o.w ?? 17, dx = o.dx ?? 0, dy = o.dy ?? 0; return `<ellipse cx="${x}" cy="${EY}" rx="${w + 4}" ry="${h + 3}" fill="#fff"/><ellipse cx="${x + dx}" cy="${EY + 2 + dy}" rx="${w}" ry="${h - 2}" fill="${ink}"/><ellipse cx="${x + dx}" cy="${EY + dy + h * .42}" rx="${w * .72}" ry="${h * .42}" fill="url(#ir)"/><ellipse cx="${x + dx + 5}" cy="${EY + dy - h * .38}" rx="6.5" ry="8" fill="#fff"/><circle cx="${x + dx - 6}" cy="${EY + dy + 9}" r="3.2" fill="#fff" opacity=".9"/><path d="M${x - w - 5} ${EY - h * .55} Q${x} ${EY - h * 1.35} ${x + w + 5} ${EY - h * .55}" stroke="${ink}" stroke-width="6" fill="none" stroke-linecap="round"/>`; };
const st = (d, w = 7, c = ink) => `<path d="${d}" stroke="${c}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`;
const brows = (y, t = 0) => st(`M${L - 21} ${y + 3 - t} Q${L} ${y - 7} ${L + 19} ${y + t}`, 9, brow) + st(`M${R + 21} ${y + 3 - t} Q${R} ${y - 7} ${R - 19} ${y + t}`, 9, brow);
const smile = (y, w, d) => st(`M${128 - w} ${y} Q128 ${y + d} ${128 + w} ${y}`);
const open = (y, w, h) => `<path d="M${128 - w} ${y} Q128 ${y + 6} ${128 + w} ${y} Q${128 + w - 2} ${y + h} 128 ${y + h} Q${128 - w + 2} ${y + h} ${128 - w} ${y}Z" fill="#7d1f3d" stroke="${ink}" stroke-width="5" stroke-linejoin="round"/><path d="M${128 - w + 5} ${y + 4} Q128 ${y + 9} ${128 + w - 5} ${y + 4} L${128 + w - 8} ${y + 11} Q128 ${y + 15} ${128 - w + 8} ${y + 11}Z" fill="#fff"/><ellipse cx="128" cy="${y + h - 5}" rx="${w * .5}" ry="6" fill="#ff7d8d"/>`;
const teeth = y => `<rect x="98" y="${y}" width="60" height="22" rx="10" fill="#fff" stroke="${ink}" stroke-width="5"/>${st(`M100 ${y + 11}H156`, 3)}${st(`M113 ${y + 2}V${y + 20}M128 ${y + 2}V${y + 20}M143 ${y + 2}V${y + 20}`, 3)}`;
const cells = [
  eye(L) + eye(R) + brows(26) + smile(122, 22, 20), // 0 neutral
  st(`M${L - 19} 76 Q${L} 90 ${L + 19} 76`) + st(`M${R - 19} 76 Q${R} 90 ${R + 19} 76`) + brows(34) + smile(122, 22, 20), // 1 blink
  st(`M${L - 18} 54 L${L + 14} 70 L${L - 18} 86`, 8) + st(`M${R + 18} 54 L${R - 14} 70 L${R + 18} 86`, 8) + brows(36, 11) + teeth(112), // 2 strain
  st(`M${L - 20} 80 Q${L} 44 ${L + 20} 80`, 8) + st(`M${R - 20} 80 Q${R} 44 ${R + 20} 80`, 8) + brows(24) + open(106, 28, 38), // 3 cheer
  eye(L, { h: 24, dy: 1 }) + eye(R, { h: 24, dy: 1 }) + brows(36, 9) + smile(126, 17, 7), // 4 focus
  eye(L, { h: 33, w: 18, dy: -3 }) + eye(R, { h: 33, w: 18, dy: -3 }) + brows(16) + `<ellipse cx="128" cy="126" rx="13" ry="17" fill="#7d1f3d" stroke="${ink}" stroke-width="5"/>`, // 5 wow (looks up)
  eye(L, { dx: 2 }) + eye(R, { dx: 2 }) + brows(24, -2) + open(108, 25, 34), // 6 happy
  st(`M${L - 14} 58 L${L + 14} 84 M${L + 14} 58 L${L - 14} 84`, 8) + st(`M${R - 14} 58 L${R + 14} 84 M${R + 14} 58 L${R - 14} 84`, 8) + brows(30, -6) + st('M104 128 q8 -12 16 0 t16 0 t16 0', 6), // 7 dizzy
];
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W * 8}" height="${H * 4}" viewBox="0 0 ${W * 4} ${H * 2}"><defs><linearGradient id="ir" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6b3bd6"/><stop offset="1" stop-color="#38d6ff"/></linearGradient></defs>${cells.map((c, i) => `<svg x="${(i % 4) * W}" y="${(i >> 2) * H}" width="${W}" height="${H}">${c}</svg>`).join('')}</svg>`;
const out = process.argv[2]; await sharp(Buffer.from(svg)).resize(W * 4, H * 2).webp({ quality: 88, alphaQuality: 90, exact: false }).toFile(out + '/face.webp'); await sharp(Buffer.from(svg)).resize(W * 4, H * 2).flatten({ background: '#ffc496' }).png().toFile(out + '/face_preview.png'); console.log(fs.statSync(out + '/face.webp').size);
