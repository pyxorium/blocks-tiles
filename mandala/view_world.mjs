// Mandala Blocks, stage 1: a copy of a rolled world for a picture from the air (shots.py). The player stands
// on a small glass platform high over the south side, facing the centre and looking down.
//   node view_world.mjs OUT.cw family points palette seed [height] [pitch] [distance]
import fs from 'node:fs';
import { build, toNBT, gzip } from './mandala.js';
const [out, family, points, palette, seed, height = '58', pitch = '24', dist = '120'] = process.argv.slice(2);
const w = build({ seed: Number(seed), choices: { family, points: Number(points), palette } });
const y = Number(height), z = 128 + Number(dist);
w.blocks[((y - 2) * 256 + z) * 256 + 128] = 20;   // one glass block underfoot, out of sight
w.spawn = { x: 128, y: y + 1, z, yaw: 0, pitch: Number(pitch) };
fs.writeFileSync(out, gzip(toNBT(w)));
