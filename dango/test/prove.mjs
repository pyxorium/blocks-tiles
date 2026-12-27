// Proves the checks: breaks a copy of the generator one way at a time; each break must fail the check that guards it.
//   node dango/test/prove.mjs
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
const src = fs.readFileSync(fileURLToPath(new URL('../dango.js', import.meta.url)), 'utf8'), test = fileURLToPath(new URL('./dango.test.mjs', import.meta.url));
const NEVER = [['if (tries < 40 && !passes(w, m, spawn)) continue;', '']];
const BREAKS = [
  ['water stays put', 'a pond dug beside open air', [['for (let y = G - 1; y >= G - deep; y--) w.set(x, y, z, B.WATER);', 'for (let y = G; y >= G - deep; y--) w.set(x, y, z, B.WATER);']]],
  ['natural ground steps', 'no smoothing of the hills', [['h[c] = Math.min(h[c], h[z * W + px] + 1);', ';'], ['h[c] = Math.min(h[c], h[pz * W + x] + 1);', ';'], ['* k.rise * m, 560 * 1024)', '* k.rise * 6 * m, 560 * 1024)'], ...NEVER]],
  ['nothing fades', 'shaded grass left as it is', [["if (dark && b === B.GRASS) w.set(x, y, z, H_.LAWN);", '']]],
  ['you arrive on the path', 'trees allowed in the view', [['if (toSegment(x, z, gate, start) < (big ? 22 : 19) || dist2(x, z, start.x, start.z) < 90) continue;', ''], ['stood.length < k.trees', 'stood.length < 400'], ['(r > 62 && v < 62) || (n < 540 && v < 88)', 'r > 40'], ...NEVER]],
  ['you arrive on the path', 'facing away from the house', [['+ QTR) % TURN + 6, 12) & 255', '+ 3 * QTR) % TURN + 6, 12) & 255']]],
  ['can walk in through the door', 'a lamp post of logs in the doorway', [["put(8, 1, Z1, B.AIR);", "put(8, 1, Z1, B.LOG);"], ...NEVER]],
  ['can walk in through the door', 'the lookout without its stairs', [['for (let i = 0; i < 12; i++) {                    // stairs', 'for (let i = 0; i < 0; i++) {                    // stairs'], ...NEVER]],
  ['no home is a dud', 'no big tree', [['bigTree(w, spot.x', 'if (0) bigTree(w, spot.x']]],
  ['the house is a second input', 'a room that moves the land', [["const m = makeLand(w, k, { kind: 'tea' });", "if (hs.kind === 'room') k.scatter++; const m = makeLand(w, k, { kind: 'tea' });"]]],
  ['the colour changes the haze', 'a tinted sun', [["Sunlight: '#fffefa'", "Sunlight: mixHex('#fffefa', a, 10)"]]],
  ['as recorded', 'one tree fewer', [['trees: S.int(34, 48)', 'trees: S.int(33, 47)']]],
  // round 2: the Woods and the Cove
  ['water stays put', 'dry hollows below the sea', [['if (coast[i] > 0 && h[i] < SEA) h[i] = SEA;', ';']]],
  ['the Woods: you arrive', 'you arrive deep in the wood', [['arriveFar: S.int(17, 19)', 'arriveFar: S.int(30, 34)'], ...NEVER]],
  ['the Woods: a proper wood', 'an all-blossom wood', [['(c >> 8) & 1 ? H_.BLOSSOM : H_.GREEN', 'H_.BLOSSOM']]],
  ['the Woods: a proper wood', 'trees on the paths', [['|| at(x, z) || nearPath[z * W + x] < 46', ''], ['if (wetFoot) continue;', '']]],
  ['the Woods and the Cove: you', 'a gap in the ladder', [['for (let y = g; y <= deck; y++) for (const z of [-1, 0])', 'for (let y = g + 1; y <= deck; y++) for (const z of [-1, 0])']]],
  ['the Woods and the Cove: you', 'a shut cabin', [['put(2, deck + 1, 2, B.AIR);', '']]],
  ['the Woods and the Cove: you', 'a stream without its bridge', [["w.set(p.x, G, p.z, end ? B.SLAB : B.PLANKS);", '']]],
  ['the Woods and the Cove: you', 'a jetty the wrong way round', [['X = (i) => x + side * i', 'X = (i) => x - side * i'], ...NEVER]],
  ['the Cove: you arrive', 'always the same bank', [['side = R.chance(1, 2) ? 1 : -1', 'side = R.chance(1, 2) ? 1 : 1']]],
  ['the Cove: sea on every side', 'a plain beyond the map', [["const sea = recipe.choices.land === 'cove';", 'const sea = false;']]],
  ['the Cove: sea on every side', 'a ledge in the sea floor', [['Math.min(4, 1 + (-e >> 5))', 'Math.min(Math.min(x, z, W - 1 - x, L - 1 - z) < 8 ? 2 : 4, 1 + (-e >> 5))']]],
  ['the Cove: beach, dunes', 'an arch with no way through', [['outside <= 0 && inside > 0', 'outside <= 0']]],
  ['defines every block', 'a block left out of the file', [['.filter((d) => own[d.id])', '.filter((d) => own[d.id] && d.id !== 117)']]],
  // stage 3: rooms from their records
  ['a room from its record: its paper', 'room: paper by kind only', [["starPaper: { '*': 'stars' }", "starPaper: { night: 'stars' }"]]],
  ['a room from its record: its paper', 'room: a bare shelf kept', [['if (!spot || !used)', 'if (!spot)']]],
  ['a room from its record: its paper', 'room: names not checked', [["nearest = (table, s) => { const t = s && Object.hasOwn(table, s.item) ? table[s.item] : {}; return Object.hasOwn(t, s && s.variant) ? t[s.variant] : t['*']; }", "nearest = (table, s) => { const t = (s && table[s.item]) || {}; return t[s && s.variant] || t['*'] || (s && t.name); }"]]],
  ['a room from its record: you can', 'room: things in the way in', [['(X === 8 && z > 5) || ', '']]],
  ['a room from its record: you can', 'room: a bookcase before the picture', [['((X > 6 && X < 10) || !free(X, 2, 4))', '(!free(X, 2, 4))']]],
];
const clean = spawnSync('node', ['--test', '--test-reporter=tap', test], { encoding: 'utf8' });
if (clean.status !== 0) { console.log('the generator itself must pass every check first'); process.exit(1); }
let bad = 0;
for (const [guard, what, changes] of BREAKS.filter((b) => !process.argv[2] || b[1].includes(process.argv[2]))) {      // one break: node prove.mjs 'a jetty'
  let s = src; for (const [a, b] of changes) { if (!s.includes(a)) throw new Error('not found: ' + a); s = s.replace(a, () => b); }
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'dango-')), 'dango.mjs'); fs.writeFileSync(f, s);
  const out = spawnSync('node', ['--test', '--test-reporter=tap', '--test-name-pattern', guard, test], { env: { ...process.env, DANGO: pathToFileURL(f).href }, encoding: 'utf8' }).stdout;
  const failed = [...out.matchAll(/^not ok \d+ - (.*)$/gm)].map((m) => m[1]), caught = failed.some((n) => n.includes(guard));
  if (!caught) bad++; console.log(caught ? 'caught' : 'MISSED', '-', what, caught ? '' : failed.join(' | '));
}
process.exit(bad ? 1 : 0);
