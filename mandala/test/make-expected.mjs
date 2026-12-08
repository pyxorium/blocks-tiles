// Writes test/expected-v1.json: the SHA-256 of each test recipe's .cw. Run only when version 1 is changed on purpose
// (while stage 1 is still settling); once the starting mandala is chosen, version 1 is frozen.
//   node test/make-expected.mjs > test/expected-v1.json
import { roll, FAMILIES, PALETTES } from '../mandala.js';
import crypto from 'node:crypto';
const pal = Object.keys(PALETTES); const out = {}; let i = 0;
for (const f of Object.keys(FAMILIES)) for (const p of FAMILIES[f].points) for (const seed of [4417, 901]) {
  const recipe = { seed, choices: { family: f, points: p, palette: pal[i++ % pal.length] } };
  const r = roll(recipe);
  out[`${f}-${p}-${recipe.choices.palette}-${seed}`] = crypto.createHash('sha256').update(r.cw).digest('hex');
}
console.log(JSON.stringify(out, null, 1));
