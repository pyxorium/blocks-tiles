// Dango Blocks, stage 2: checks for the world generator.   node --test dango/test/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const { roll, build, normalise, normaliseHouse, title, walk, clearView, passable, skyOf, seedFromHatchDate, START_RECIPE, FRONT, FEATURES, CHOICES, HOUSE_BLOCKS, SLOTS, SIZE, BLOCKS: B, VERSION, _test } =
  await import(process.env.DANGO || '../dango.js');           // DANGO: a broken copy, to prove the checks (prove.mjs)
import { RECIPES, ROOM } from './recipes.mjs';

const { G, C, W, H, L, COLOURS, TURN, iatan2 } = _test;
const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const SEEDS = Array.from({ length: 120 }, (_, i) => i + 1).concat(1732643716, 4417, 2147483647, 0);
const worlds = SEEDS.map((seed) => build({ seed, choices: { land: 'meadow', colour: 'dango' } }));
const each = (f) => worlds.forEach((w) => f(w, `seed ${w.recipe.seed} (${w.settings.feature})`));

function readNBT(buf) {
  let i = 1;
  const u16 = () => { const v = buf.readUInt16BE(i); i += 2; return v; };
  const str = () => { const n = u16(), s = buf.toString('utf8', i, i + n); i += n; return s; };
  const val = (t) => {
    if (t === 1) return buf[i++];
    if (t === 2) { i += 2; return buf.readInt16BE(i - 2); }
    if (t === 3) { i += 4; return buf.readInt32BE(i - 4); }
    if (t === 5) { i += 4; return buf.readFloatBE(i - 4); }
    if (t === 7) { const n = buf.readInt32BE(i); i += 4 + n; return buf.subarray(i - n, i); }
    if (t === 8) return str();
    const o = {}; for (;;) { const tt = buf[i++]; if (!tt) return o; const n = str(); o[n] = val(tt); }
  };
  const name = str(); return { name, root: val(10), end: i };
}

test('the same recipe and house give the same bytes, as recorded', () => {
  const expected = JSON.parse(fs.readFileSync(here('./expected-v1.json'), 'utf8'));
  assert.deepEqual(Object.keys(RECIPES), Object.keys(expected));
  for (const [k, r] of Object.entries(RECIPES)) {
    const a = roll(r.recipe, r.house); assert.equal(sha(a.cw), expected[k], k); assert.deepEqual(roll(r.recipe, r.house).cw, a.cw, k);
  }
});

test('nothing but whole-number maths decides a world', () => {
  const code = fs.readFileSync(here('../dango.js'), 'utf8').replace(/\/\/.*$/gm, '');
  assert.doesNotMatch(code, /Math\.(sin|cos|tan|atan2?|pow|exp|log|random|hypot)\b|\bDate\b|performance/);
});

test('the file is a ClassicWorld the game can read, and defines every block of its own', () => {
  for (const house of [undefined, ROOM]) {
    const r = roll({ seed: 5, choices: { land: 'meadow', colour: 'mint' } }, house), raw = zlib.gunzipSync(Buffer.from(r.cw)), { name, root: w, end } = readNBT(raw);
    assert.equal(name, 'ClassicWorld'); assert.equal(end, raw.length); assert.deepEqual([w.X, w.Y, w.Z], [192, 64, 192]); assert.equal(w.BlockArray.length, 192 * 64 * 192);
    const defs = Object.values(w.Metadata.CPE.BlockDefinitions), own = new Map(defs.map((d) => [d.ID2, d]));
    assert.ok(w.BlockArray.every((b) => b <= 65 || own.has(b)));
    for (const d of defs) { assert.equal(d.ID, d.ID2); assert.equal(d.Textures.length, 12); assert.equal(d.Coords.length, 6); assert.ok(d.Name.length > 0 && d.Name.length <= 64); }
    assert.equal(own.get(B.POT) ? own.get(B.POT).Shape : 0, 0, 'a sprite has shape 0, as the game writes it');
    assert.equal(w.Metadata.CPE.EnvMapAspect.EdgeHeight, G); assert.equal(w.Name, 'Meadow · Mint · seed 5');
    assert.ok(r.cw.length < 80_000, `${r.cw.length} bytes`);
  }
});

test('the blocks of its own: fixed numbers, clear of the other tiles\' (66 to 68, 80), pictures in the pack\'s free slots', () => {
  assert.deepEqual(HOUSE_BLOCKS.map((d) => d.id), Array.from({ length: 33 }, (_, i) => 100 + i));
  assert.equal(new Set(HOUSE_BLOCKS.map((d) => d.name)).size, 33);
  const py = fs.readFileSync(here('../../build/make_dango.py'), 'utf8'), names = [...py.slice(py.indexOf('SLOTS = {'), py.indexOf('PAL = {')).matchAll(/'(\w+)'/g)].map((m) => m[1]);
  assert.deepEqual(Object.keys(SLOTS), names, 'the same slots, in the same order, as the pack'); assert.equal(SLOTS.wall, 112); assert.equal(SLOTS.ct2, 144);
  for (const d of HOUSE_BLOCKS) for (const f of d.faces) assert.ok(f <= 86 || (f >= 112 && f <= 144), d.name);
});

test('water stays put: no water has air (or a plant) beside or below it', () => each((w, n) => {
  for (let i = 0; i < w.blocks.length; i++) if (w.blocks[i] === B.WATER) {
    const x = i % W, z = Math.floor(i / W) % L, y = Math.floor(i / (W * L));
    for (const [a, b, c] of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]]) assert.ok(!passable(w.get(x + a, y + b, z + c)), `${n}: water at ${x},${y},${z}`);
  }
}));

test('natural ground steps one block at a time, and meets the plain beyond the map level', () => each((w, n) => {
  const natural = (b) => b === B.MOSSY || b === B.GRASS || b === B.LAWN || b === B.SAND || b === B.GRAVEL || b === B.STONE_BRICK;
  const h = (x, z) => { let y = H - 1; while (y > 0 && !natural(w.get(x, y, z))) { if (w.get(x, y, z) === B.BRICK || w.get(x, y, z) === B.PLANKS || w.get(x, y, z) === B.WATER || w.get(x, y, z) === B.STONE) return -1; y--; } return y; };
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const a = h(x, z); if (a < 0) continue;
    if (x === 0 || z === 0 || x === W - 1 || z === L - 1) assert.equal(a, G - 1, `${n}: the edge at ${x},${z}`);
    for (const [p, q] of [[x + 1, z], [x, z + 1]]) if (p < W && q < L && h(p, q) >= 0) assert.ok(Math.abs(a - h(p, q)) <= 1, `${n}: a step of more than one at ${x},${z}`);
  }
}));

test('nothing fades in the game\'s physics: no grass in the shade, no classic flower, mushroom or sapling', () => {
  const lets = new Set([B.AIR, B.GLASS, B.LEAVES, B.WATER, B.LAMP, ...HOUSE_BLOCKS.filter((d) => !d.shades).map((d) => d.id)]);
  each((w, n) => {
    for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) for (let y = H - 1, dark = false; y > 0; y--) {
      const b = w.get(x, y, z);
      assert.ok(b !== 6 && (b < 37 || b > 40), `${n}: a classic plant at ${x},${y},${z}`);
      if (b === B.GRASS) assert.ok(!dark, `${n}: shaded grass at ${x},${y},${z}`);
      if (b === B.FLOWER || b === B.SMALL) assert.ok([B.GRASS, B.LAWN].includes(w.get(x, y - 1, z)), `${n}: a flower off the grass at ${x},${y},${z}`);
      if (b === B.SAND || b === B.GRAVEL) assert.ok(!passable(w.get(x, y - 1, z)) && w.get(x, y - 1, z) !== B.WATER, `${n}: loose ground at ${x},${y},${z}`);
      if (!lets.has(b)) dark = true;
    }
  });
});

test('you arrive on the path outside, not too close, on a little rise, with the house in clear view a little to one side (DG57, DG58, DG64)', () => each((w, n) => {
  const s = w.spawn, d = Math.hypot(s.x - C, s.z - (C + 4));
  assert.ok(d >= 21 && d <= 27, `${n}: ${d} blocks from the door`); assert.ok(s.z > C + 12, `${n}: in front of the house`);
  assert.ok([B.GRAVEL, B.STONE_BRICK, B.SLAB].includes(w.get(s.x, s.y - 1, s.z)), `${n}: on the path`);
  assert.ok(passable(w.get(s.x, s.y, s.z)) && passable(w.get(s.x, s.y + 1, s.z)), `${n}: room to stand`);
  assert.ok(clearView(w, s, FRONT), `${n}: something hides the house`);
  const want = Math.atan2(C - s.x, -(C + 3 - s.z)) / Math.PI * 128, off = ((s.yaw - want + 640) % 256) - 128;
  assert.ok(Math.abs(off) >= 10 && Math.abs(off) <= 14, `${n}: facing ${s.yaw}, the door is at ${want}`);
  assert.ok(s.y >= G + 2, `${n}: on the rise, not at ${s.y - G}`); assert.ok(Math.abs(s.x - C) >= 4, `${n}: not straight out of the door`);
}));

test('you (and the pet) can walk in through the door, to the pond and to the special feature', () => each((w, n) => {
  const go = walk(w, w.spawn), { pond, reach, feature } = w.settings;
  assert.ok(go.has(C, G, C + 3) && go.has(C, G, C), `${n}: the door`);
  let bank = false; for (let z = pond.z - 16; z <= pond.z + 16; z++) for (let x = pond.x - 16; x <= pond.x + 16; x++) if (w.get(x, G - 1, z) === B.WATER && (go.has(x + 1, G, z) || go.has(x - 1, G, z) || go.has(x, G, z + 1) || go.has(x, G, z - 1))) bank = true;
  assert.ok(bank, `${n}: the pond`);
  assert.ok(feature === 'lookout' ? go.has(reach.x, reach.y, reach.z) : go.near(reach.x, reach.z, 1), `${n}: the feature`);
}));

test('no home is a dud: each has a pond, trees, flowers, lamps, and its feature; the five features all turn up', () => {
  const seen = {};
  each((w, n) => {
    const c = {}; for (const b of w.blocks) c[b] = (c[b] || 0) + 1; seen[w.settings.feature] = (seen[w.settings.feature] || 0) + 1;
    assert.ok(c[B.WATER] >= 90, `${n}: a pond of ${c[B.WATER]}`); assert.ok(c[B.LEAVES] >= 700, `${n}: leaves ${c[B.LEAVES]}`);
    assert.ok((c[B.FLOWER] || 0) + (c[B.SMALL] || 0) >= 200, `${n}: flowers`); assert.ok(c[B.LAMP] >= 6, `${n}: lamps`);
    const f = w.settings.feature, s = w.settings.spot;
    const count = (list, r, y0 = 0, y1 = H) => { let k = 0; for (let y = y0; y < y1; y++) for (let z = s.z - r; z <= s.z + r; z++) for (let x = s.x - r; x <= s.x + r; x++) if (list.includes(w.get(x, y, z))) k++; return k; };
    if (f === 'ring') assert.ok(count([B.TOADSTOOL, B.MUSHROOM], 7) >= 20, `${n}: the ring`);
    if (f === 'field') assert.ok(count([B.FLOWER, B.SMALL], 15) >= 90, `${n}: the field has ${count([B.FLOWER, B.SMALL], 15)}`);
    if (f === 'blossom') assert.ok(count([B.LEAVES], 9) >= 800, `${n}: the big tree`);
    if (f === 'lookout') assert.ok(count([B.PLANKS], 2) >= 21, `${n}: the deck`);
    if (f === 'stones') { const p = w.settings.pond; let k = 0; for (let z = p.z - 16; z <= p.z + 16; z++) for (let x = p.x - 16; x <= p.x + 16; x++) if ([B.STONE, B.MOSSY].includes(w.get(x, G - 1, z))) k++; assert.ok(k >= 16, `${n}: ${k} stones`); }
  });
  assert.deepEqual(Object.keys(seen).sort(), Object.keys(FEATURES).sort());
  assert.ok(worlds.every((w) => w.settings.tries < 40), 'every seed passes within forty tries');
});

test('the house is a second input: a pet\'s room changes nothing outside the house (DG19)', () => {
  for (const seed of [1, 7, 16, 1732643716]) {
    const recipe = { seed, choices: { land: 'meadow', colour: 'ink' } }, tea = build(recipe), room = build(recipe, ROOM), moved = build(recipe, { kind: 'room', things: { 'floor-mid': 'tv', 'desk-1': 'hat' } });
    for (const other of [room, moved]) for (let i = 0; i < tea.blocks.length; i++) if (tea.blocks[i] !== other.blocks[i]) {
      const x = i % W, z = Math.floor(i / W) % L; assert.ok(x > C - 4 && x < C + 4 && z >= C - 4 && z <= C + 3, `seed ${seed}: ${x},${z}`);
    }
    assert.deepEqual(tea.spawn, room.spawn);
    const has = (w, b) => w.blocks.includes(b);
    assert.ok(has(room, B.TV) && has(room, B.COMICS) && has(room, B.PAD) && !has(room, B.POT)); assert.ok(has(tea, B.POT) && !has(tea, B.TV));
    assert.equal(moved.get(C, G, C - 3), B.TV); assert.ok(!has(moved, B.COMICS));
  }
  assert.equal(build({ seed: 1 }, { kind: 'room', things: { 'floor-left': 'spaceship' } }).get(C - 3, G, C - 3), 64, 'an item we have not drawn is a plain box');
  assert.deepEqual(normaliseHouse({ kind: 'room', things: { 'floor-left': 7, nowhere: 'tv' } }), { kind: 'room', things: {} }); assert.deepEqual(normaliseHouse({ kind: 'castle' }), { kind: 'tea' });
});

test('the colour changes the haze and the clouds only (DG55)', () => {
  const base = roll({ seed: 9, choices: { colour: 'dango' } }), skies = Object.keys(COLOURS).map(skyOf);
  for (const c of Object.keys(COLOURS)) assert.deepEqual(build({ seed: 9, choices: { colour: c } }).blocks, base.blocks);
  for (const k of ['Sky', 'Sunlight', 'Ambient']) assert.equal(new Set(skies.map((s) => s[k])).size, 1, k);
  for (const k of ['Fog', 'Cloud']) assert.equal(new Set(skies.map((s) => s[k])).size, 8, k);
});

test('recipes: made whole, a hatch date gives a seed, and the choices table matches', () => {
  assert.deepEqual(normalise({ seed: 7, choices: { land: 'moon', colour: 'plaid' } }), { generator: 'dango', version: VERSION, seed: 7, choices: { land: 'meadow', colour: 'dango' } });
  assert.deepEqual(normalise(null).choices, { land: 'meadow', colour: 'dango' }); assert.equal(normalise({ seed: 1.5 }).seed, 1);
  assert.equal(seedFromHatchDate('2026-11-23T15:39:06.585Z'), 1732643716); assert.notEqual(seedFromHatchDate('2026-11-23T15:39:06.586Z'), 1732643716);
  assert.deepEqual(CHOICES.choices.map((c) => c.id), ['land', 'colour']); assert.equal(CHOICES.choices[1].options.length, 8); assert.equal(title({ seed: 3, choices: { colour: 'ink' } }), 'Meadow · Ink · seed 3');
});

test('the Meadow for people with no pet is the one the owner picked (DG65): the big blossom tree, the tea room', () => {
  assert.deepEqual(normalise(START_RECIPE), START_RECIPE); assert.equal(START_RECIPE.seed, 64);
  const w = build(START_RECIPE); assert.equal(w.settings.feature, 'blossom'); assert.deepEqual(w.house, { kind: 'tea' });
});
