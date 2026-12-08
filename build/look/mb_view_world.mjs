// Mandala Blocks, stage 2: mandala/view_world.mjs's views, plus "spawn" (the world's own start, unchanged) and
// "fall" (on the bank of the south river near the mountain, looking up at its waterfalls) and "at" (stand at a column:
// the next three numbers are x, z, yaw (0 north, 64 east, 128 south, 192 west), then the pitch).
//   node mb_view_world.mjs MANDALA_DIR OUT.cw family points palette seed [height] [pitch] [distance]
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';
const [dir, out, family, points, palette, seed, height = '58', pitch = '24', dist = '120'] = process.argv.slice(2);
if (height !== 'spawn' && height !== 'fall' && height !== 'at') {
  const r = spawnSync('node', [path.join(dir, 'view_world.mjs'), out, family, points, palette, seed, height, pitch, dist], { stdio: 'inherit' });
  process.exit(r.status);
}
const { build, toNBT, gzip } = await import(pathToFileURL(path.join(dir, 'mandala.js')).href);
const w = build({ seed: Number(seed), choices: { family, points: Number(points), palette } });
if (height === 'fall') {
  const at = (x, y, z) => w.blocks[(y * 256 + z) * 256 + x];
  const z = 128 + Number(dist);
  const top = (x) => { let y = 63; while (y > 0 && (at(x, y, z) === 0 || at(x, y, z) === 53)) y--; return y; };
  const water = (b) => b === 9 || b === 60 || b === 80;
  let x = 128; while (x < 200 && !water(at(x, top(x), z))) x++;
  while (x < 200 && water(at(x, top(x), z))) x++;
  x += 2;
  w.spawn = { x, y: top(x) + 2, z, yaw: 0, pitch: Number(pitch) };
}
if (height === 'at') {
  const [x, z, yaw, pt] = process.argv.slice(11).map(Number);
  const at = (xx, y, zz) => w.blocks[(y * 256 + zz) * 256 + xx];
  let y = 63; while (y > 0 && (at(x, y, z) === 0 || at(x, y, z) === 53)) y--;
  w.spawn = { x, y: y + 2, z, yaw, pitch: pt };
}
fs.writeFileSync(out, gzip(toNBT(w)));
