// Dango Blocks: a rolled world with the player put somewhere for a picture in the game (shots.py).
//   node view_world.mjs OUT.cw '{"seed":4417,"colour":"mint","house":{…},"view":"arrive"}'
// view: "arrive" (the world's own spot), or [x, y, z, yaw, pitch] with y the feet, yaw 0 north 64 east 128 south 192 west,
// pitch in 256ths (positive looks down). High up, one glass block holds the player. Prints what the world is.
import fs from 'node:fs';
import { build, toNBT, gzip, title, seedFromHatchDate, passable, BLOCKS as B } from './dango.js';
const [out, spec] = process.argv.slice(2), j = JSON.parse(spec);
const w = build({ seed: j.hatched ? seedFromHatchDate(j.hatched) : j.seed, choices: { land: j.land || 'meadow', colour: j.colour } }, j.house);
let v = j.view || 'arrive';
if (v === 'feature') {            // from the path side, looking at the special feature
  const { spot, reach } = w.settings; const dx = 96 - spot.x, dz = 100 - spot.z, d = Math.hypot(dx, dz), far = j.far || 15;
  v = [Math.round(spot.x + dx / d * far), 0, Math.round(spot.z + dz / d * far), Math.round((Math.atan2(-dx, dz) / Math.PI * 128 + 256)) & 255, j.pitch ?? 6];
  v[1] = j.up ? 24 + j.up : 0;
}
if (v !== 'arrive') {
  let [x, y, z, yaw, pitch] = v;
  if (!y) { y = 63; while (y > 1 && passable(w.get(x, y - 1, z))) y--; }
  else if (passable(w.get(x, y - 1, z))) w.blocks[((y - 1) * 192 + z) * 192 + x] = B.GLASS;
  w.spawn = { x, y, z, yaw: yaw & 255, pitch: pitch & 255 };
}
fs.writeFileSync(out, gzip(toNBT(w)));
console.log(title(w.recipe), JSON.stringify({ spawn: w.spawn, ...w.settings }));
