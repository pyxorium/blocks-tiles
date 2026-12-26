// Dango Blocks: a world from straight above, in the Dango pack's own colours (the picture sheets).
//   node topview.mjs OUT.png PACK_COLOURS.json seed land colour [scale]
// Each column shows its top block's average colour, lighter the higher it stands, lit softly from the north-west.
import fs from 'node:fs';
import { png } from '../mandala/topview.mjs';
import { build, SIZE, BLOCKS as B, passable } from './dango.js';

export function topView(world, colours, scale = 1) {
  const { x: W, y: H, z: L } = SIZE, high = new Int16Array(W * L), rgb = new Uint8Array(W * L * 3 * scale * scale);
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) { let y = H - 1; while (y > 0 && world.get(x, y, z) === 0) y--; high[z * W + x] = y; }
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    let y = high[z * W + x], b = world.get(x, y, z), over = null;
    if (passable(b)) { over = colours[b]; y--; b = world.get(x, y, z); }
    let c = colours[b] || [255, 0, 255];
    if (b === B.WATER) { let d = y; while (world.get(x, d, z) === B.WATER) d--; const m = .62 + Math.min(3, y - d) * .09, f = colours[B.SAND]; c = c.map((v, i) => v * m + f[i] * (1 - m)); }
    if (over) c = c.map((v, i) => v * .35 + over[i] * .65);
    const ground = high[z * W + x], hn = high[Math.max(0, z - 1) * W + Math.max(0, x - 1)];
    let f = .92 + (ground - 24) * .008; if (hn > ground) f *= .86; else if (hn < ground) f *= 1.07;
    for (let j = 0; j < scale; j++) for (let k = 0; k < scale; k++) { const o = ((z * scale + j) * W * scale + x * scale + k) * 3; for (let i = 0; i < 3; i++) rgb[o + i] = Math.max(0, Math.min(255, Math.round(c[i] * f))); }
  }
  return { width: W * scale, height: L * scale, rgb };
}
if (process.argv[1] && import.meta.url.endsWith(process.argv[1].split(/[\\/]/).pop())) {
  const [out, cols, seed, land, colour, scale = '3'] = process.argv.slice(2);
  fs.writeFileSync(out, png(topView(build({ seed: Number(seed), choices: { land, colour } }), JSON.parse(fs.readFileSync(cols, 'utf8')), Number(scale))));
}
