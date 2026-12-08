// Mandala Blocks, stage 1: a copy of a rolled world for a picture in the game (shots.py).
//   node view_world.mjs OUT.cw family points palette seed [height] [pitch] [distance]
// From the air: the player stands on one glass block high over the south side (out of sight), facing the
// centre and looking down. With height "foot": on the ground beside the water, that distance south of the
// centre, facing the centre (for Rivers with 4 or 8 points, whose river runs south). With "shore": on the far shore
// of the south river's end lake, looking back up the river to the mountain (Rivers, 4 or 8 points).
import fs from 'node:fs';
import { build, toNBT, gzip, _test } from './mandala.js';
const [out, family, points, palette, seed, height = '58', pitch = '24', dist = '120'] = process.argv.slice(2);
const w = build({ seed: Number(seed), choices: { family, points: Number(points), palette } });
const at = (x, y, z) => w.blocks[(y * 256 + z) * 256 + x];
const z = 128 + Number(dist);
if (height === 'shore') {
  const k = w.settings, n = Number(points), i = (768 * n) / 3072, rv = k.rivers[i];
  const along = (rv.lakeAt + rv.endLake + 3) * 2, x = 128 + Math.round(_test.rivers.centre(k, i, along, n) / 2) * -1;
  const zz = 128 + along / 2;
  let y = 63; while (y > 0 && (at(x, y, zz) === 0 || at(x, y, zz) === 53)) y--;
  w.spawn = { x, y: y + 2, z: zz, yaw: 0, pitch: Number(pitch) };
} else if (height === 'foot') {
  const top = (x) => { let y = 63; while (y > 0 && (at(x, y, z) === 0 || at(x, y, z) === 53)) y--; return y; };
  const water = (b) => b === 9 || b === 60;
  let x = 128; while (x < 200 && !water(at(x, top(x), z))) x++;     // find the river
  while (x < 200 && water(at(x, top(x), z))) x++;                    // and its east bank
  x += 3;                                                            // a few steps up the bank
  w.spawn = { x, y: top(x) + 2, z, yaw: 0, pitch: Number(pitch) };
} else {
  const y = Number(height);
  w.blocks[((y - 2) * 256 + z) * 256 + 128] = 20;   // one glass block underfoot, out of sight
  w.spawn = { x: 128, y: y + 1, z, yaw: 0, pitch: Number(pitch) };
}
fs.writeFileSync(out, gzip(toNBT(w)));
