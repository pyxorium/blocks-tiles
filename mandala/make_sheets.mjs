// Mandala Blocks, stage 1: roll worlds and draw them from above.
//   node make_sheets.mjs OUT_DIR [--seeds=4417,901] [--cw]
// For every family, every point count it allows and every palette, rolls each seed and writes
// OUT_DIR/maps/<family>-<points>-<palette>-<seed>.png (one pixel per block) and, with --cw, the world
// itself as OUT_DIR/worlds/<same>.cw. OUT_DIR/index.json lists them all with their titles and settings;
// sheets.py lays them out on contact sheets.
import fs from 'node:fs';
import path from 'node:path';
import { roll, FAMILIES, PALETTES } from './mandala.js';
import { topView, png } from './topview.mjs';

const out = process.argv[2];
if (!out) { console.error('usage: node make_sheets.mjs OUT_DIR [--seeds=4417,901] [--cw]'); process.exit(1); }
const seedArg = process.argv.find((a) => a.startsWith('--seeds='));
const seeds = seedArg ? seedArg.slice(8).split(',').map(Number) : [4417, 901, 2026];
const writeCw = process.argv.includes('--cw');
fs.mkdirSync(path.join(out, 'maps'), { recursive: true });
if (writeCw) fs.mkdirSync(path.join(out, 'worlds'), { recursive: true });

const index = [];
for (const family of Object.keys(FAMILIES)) {
  for (const points of FAMILIES[family].points) {
    for (const palette of Object.keys(PALETTES)) {
      for (const seed of seeds) {
        const t0 = Date.now();
        const r = roll({ seed, choices: { family, points, palette } });
        const ms = Date.now() - t0;
        const name = `${family}-${points}-${palette}-${seed}`;
        fs.writeFileSync(path.join(out, 'maps', name + '.png'), png(topView(r.blocks)));
        if (writeCw) fs.writeFileSync(path.join(out, 'worlds', name + '.cw'), r.cw);
        index.push({ name, title: r.title, recipe: r.recipe, settings: r.settings, bytes: r.cw.length, ms });
      }
    }
  }
  console.log(family, 'done');
}
fs.writeFileSync(path.join(out, 'index.json'), JSON.stringify(index, null, 1));
console.log(index.length, 'worlds');
