// Dango Blocks, stage 2: checks for the world generator.   node --test dango/test/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
const { roll, build, normalise, normaliseHouse, title, walk, clearView, passable, skyOf, seedFromHatchDate, START_RECIPE, FRONT, FEATURES, LANDS, CHOICES, HOUSE_BLOCKS, SLOTS, SIZE, BLOCKS: B, VERSION, planRoom, _test } =
  await import(process.env.DANGO || '../dango.js');           // DANGO: a broken copy, to prove the checks (prove.mjs)
import { RECIPES, ROOM } from './recipes.mjs';

const { G, C, W, H, L, COLOURS, SEA } = _test;
const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const SEEDS = Array.from({ length: 120 }, (_, i) => i + 1).concat(1732643716, 4417, 2147483647, 0);
const worlds = SEEDS.map((seed) => build({ seed, choices: { land: 'meadow', colour: 'dango' } }));
const FEWER = SEEDS.slice(0, 56).concat(SEEDS.slice(-4));
const WOODS = FEWER.map((seed) => build({ seed, choices: { land: 'woods', colour: 'dango' } })), COVES = FEWER.map((seed) => build({ seed, choices: { land: 'cove', colour: 'dango' } }));
const eachOf = (list, f) => list.forEach((w) => f(w, `${w.recipe.choices.land}, seed ${w.recipe.seed} (${w.settings.feature})`));
const each = (f) => eachOf(worlds, f), every = (f) => { each(f); eachOf(WOODS, f); eachOf(COVES, f); };
const tally = (w) => { const c = {}; for (const b of w.blocks) c[b] = (c[b] || 0) + 1; return (b) => c[b] || 0; };
const around = (w, s, list, r, y0 = 0, y1 = H) => { let k = 0; for (let y = y0; y < y1; y++) for (let z = s.z - r; z <= s.z + r; z++) for (let x = s.x - r; x <= s.x + r; x++) if (list.includes(w.get(x, y, z))) k++; return k; };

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
  assert.deepEqual(HOUSE_BLOCKS.map((d) => d.id), Array.from({ length: 114 }, (_, i) => 100 + i));
  assert.equal(new Set(HOUSE_BLOCKS.map((d) => d.name)).size, 114);
  const py = fs.readFileSync(here('../../build/make_dango.py'), 'utf8'), names = [...py.slice(py.indexOf('SLOTS = {'), py.indexOf('PAL = {')).matchAll(/'(\w+)'/g)].map((m) => m[1]);
  assert.deepEqual(Object.keys(SLOTS), names, 'the same slots, in the same order, as the pack'); assert.equal(SLOTS.wall, 112); assert.equal(SLOTS.ct2, 144); assert.equal(SLOTS.ladder, 148); assert.equal(SLOTS.hearts, 200);
  for (const d of HOUSE_BLOCKS) for (const f of d.faces) assert.ok(f <= 86 || (f >= 112 && f <= 200), d.name);
});

test('water stays put: no water has air (or a plant) beside or below it', () => every((w, n) => {
  for (let i = 0; i < w.blocks.length; i++) if (w.blocks[i] === B.WATER) {
    const x = i % W, z = Math.floor(i / W) % L, y = Math.floor(i / (W * L));
    for (const [a, b, c] of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]]) if (x + a >= 0 && x + a < W && z + c >= 0 && z + c < L) assert.ok(!passable(w.get(x + a, y + b, z + c)), `${n}: water at ${x},${y},${z}`);
  }
}));

test('natural ground steps one block at a time, and meets the plain beyond the map level', () => every((w, n) => {
  const cove = w.recipe.choices.land === 'cove';      // its rocks are not ground
  const natural = (b) => (b === B.MOSSY && !cove) || b === B.GRASS || b === B.LAWN || b === B.SAND || b === B.GRAVEL || b === B.STONE_BRICK;
  const h = (x, z) => { let y = H - 1; while (y > 0 && !natural(w.get(x, y, z))) { if (cove && w.get(x, y, z) === B.MOSSY) return -1; if (w.get(x, y, z) === B.BRICK || w.get(x, y, z) === B.PLANKS || w.get(x, y, z) === B.WATER || w.get(x, y, z) === B.STONE) return -1; y--; } return y; };
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const a = h(x, z); if (a < 0) continue;
    if (!cove) if (x === 0 || z === 0 || x === W - 1 || z === L - 1) assert.equal(a, G - 1, `${n}: the edge at ${x},${z}`);
    for (const [p, q] of [[x + 1, z], [x, z + 1]]) if (p < W && q < L && h(p, q) >= 0) assert.ok(Math.abs(a - h(p, q)) <= 1, `${n}: a step of more than one at ${x},${z}`);
  }
}));

test('nothing fades in the game\'s physics: no grass in the shade, no classic flower, mushroom or sapling', () => {
  const lets = new Set([B.AIR, B.GLASS, B.LEAVES, B.WATER, B.LAMP, ...HOUSE_BLOCKS.filter((d) => !d.shades).map((d) => d.id)]);
  every((w, n) => {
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
  assert.deepEqual(Object.keys(seen).sort(), [...LANDS.meadow.features].sort());
  assert.ok(worlds.every((w) => w.settings.tries < 40), 'every seed passes within forty tries');
});

test('the house is a second input: a pet\'s room changes nothing outside the house (DG19)', () => {
  for (const [seed, land] of [[1, 'meadow'], [7, 'meadow'], [16, 'meadow'], [1732643716, 'meadow'], [3, 'woods'], [2, 'cove']]) {
    const recipe = { seed, choices: { land, colour: 'ink' } }, tea = build(recipe), room = build(recipe, ROOM), moved = build(recipe, { kind: 'room', things: { 'floor-mid': 'tv', 'desk-1': 'hat' } });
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
  for (const land of ['woods', 'cove']) assert.deepEqual(build({ seed: 9, choices: { land, colour: 'ink' } }).blocks, build({ seed: 9, choices: { land, colour: 'mint' } }).blocks);
  for (const k of ['Sky', 'Sunlight', 'Ambient']) assert.equal(new Set(skies.map((s) => s[k])).size, 1, k);
  for (const k of ['Fog', 'Cloud']) assert.equal(new Set(skies.map((s) => s[k])).size, 8, k);
});

test('recipes: made whole, a hatch date gives a seed, and the choices table matches', () => {
  assert.deepEqual(normalise({ seed: 7, choices: { land: 'moon', colour: 'plaid' } }), { generator: 'dango', version: VERSION, seed: 7, choices: { land: 'meadow', colour: 'dango' } });
  assert.deepEqual(normalise(null).choices, { land: 'meadow', colour: 'dango' }); assert.equal(normalise({ seed: 1.5 }).seed, 1);
  assert.equal(seedFromHatchDate('2026-11-23T15:39:06.585Z'), 1732643716); assert.notEqual(seedFromHatchDate('2026-11-23T15:39:06.586Z'), 1732643716);
  assert.deepEqual(CHOICES.choices.map((c) => c.id), ['land', 'colour']); assert.deepEqual(CHOICES.choices[0].options.map((o) => o.label), ['Meadow', 'Woods', 'Cove']); assert.equal(CHOICES.choices[1].options.length, 8);
  assert.deepEqual(Object.values(LANDS).flatMap((l) => l.features).sort(), [...Object.keys(FEATURES), 'ring'].sort()); assert.equal(title({ seed: 3, choices: { colour: 'ink' } }), 'Meadow · Ink · seed 3');
});

test('the Meadow for people with no pet is the one the owner picked (DG65): the big blossom tree, the tea room', () => {
  assert.deepEqual(normalise(START_RECIPE), START_RECIPE); assert.equal(START_RECIPE.seed, 64);
  const w = build(START_RECIPE); assert.equal(w.settings.feature, 'blossom'); assert.deepEqual(w.house, { kind: 'tea' });
});

// ---- the Woods and the Cove (round 2) ----
const onPath = (w, s) => [B.GRAVEL, B.STONE_BRICK, B.SLAB].includes(w.get(s.x, s.y - 1, s.z)) && passable(w.get(s.x, s.y, s.z)) && passable(w.get(s.x, s.y + 1, s.z));
const offDoor = (s) => { const want = Math.atan2(C - s.x, -(C + 3 - s.z)) / Math.PI * 128; return ((s.yaw - want + 640) % 256) - 128; };
test('the Woods: you arrive on the path at the edge of the clearing, trees close behind you, the house in clear view (DG71)', () => eachOf(WOODS, (w, n) => {
  const s = w.spawn, d = Math.hypot(s.x - C, s.z - (C + 4)); assert.ok(d >= 16 && d <= 20, `${n}: ${d} blocks from the door`);
  assert.ok(onPath(w, s), `${n}: on the path`); assert.ok(clearView(w, s, FRONT), `${n}: something hides the house`);
  assert.ok(Math.abs(offDoor(s)) >= 10 && Math.abs(offDoor(s)) <= 14, `${n}: facing the house`);
  assert.ok(around(w, s, [B.LOG], 12) >= 12, `${n}: trees near you`);
}));
test('the Cove: you arrive on a bank to the side, the water and the house in view (DG73)', () => {
  const sides = new Set();
  eachOf(COVES, (w, n) => {
    const s = w.spawn, d = Math.hypot(s.x - C, s.z - (C + 4)); assert.ok(d >= 34 && d <= 56, `${n}: ${d} blocks from the door`); sides.add(Math.sign(s.x - C));
    assert.ok(Math.abs(s.x - C) >= 20 && s.y >= SEA + 3, `${n}: on a bank to the side`); assert.ok(onPath(w, s), `${n}: on the path`); assert.ok(clearView(w, s, FRONT), `${n}: something hides the house`);
    assert.ok(Math.abs(offDoor(s)) >= 10 && Math.abs(offDoor(s)) <= 14, `${n}: facing the house`);
    const { bay } = w.settings; assert.equal(w.get(bay.x, SEA - 1, bay.z), B.WATER, n); assert.ok(clearView(w, s, [[bay.x * 16, SEA * 16 + 4, bay.z * 16]]), `${n}: the water is hidden`);
  });
  assert.equal(sides.size, 2, 'from the east bank in some, the west in others');
});
test('the Cove: sea on every side, four deep over sand right to the edge of the map; no pond (DG52, DG76)', () => {
  eachOf(COVES, (w, n) => {
    for (let i = 0; i < W; i++) for (const [x, z] of [[i, 0], [i, L - 1], [0, i], [W - 1, i]]) assert.deepEqual([0, 1, 2, 3, 4, 5].map((d) => w.get(x, SEA - d, z)), [B.AIR, B.WATER, B.WATER, B.WATER, B.WATER, B.SAND], `${n}: the edge at ${x},${z}`);
    for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) if (w.settings.feature !== 'pools') assert.notEqual(w.get(x, SEA, z), B.WATER, `${n}: water above the sea at ${x},${z}`);
  });
  for (const [land, edge, side, height] of [['cove', B.WATER, B.SAND, SEA], ['woods', B.GRASS, B.DIRT, G], ['meadow', B.GRASS, B.DIRT, G]]) {
    const m = readNBT(zlib.gunzipSync(Buffer.from(roll({ seed: 6, choices: { land } }).cw))).root.Metadata.CPE.EnvMapAspect; assert.deepEqual([m.EdgeBlock, m.SideBlock, m.EdgeHeight], [edge, side, height], land);
  }
});
test('the Woods and the Cove: you (and the pet) can walk to the door, the water and the special feature', () => {
  for (const list of [WOODS, COVES]) eachOf(list, (w, n) => {
    const go = walk(w, w.spawn), { feature: f, reach, spot, pond, climb, bridge, jetty, isle } = w.settings, level = list === COVES ? SEA : G;
    assert.ok(go.has(C, G, C + 3) && go.has(C, G, C), `${n}: the door`);
    let bank = false; for (let z = pond.z - 26; z <= pond.z + 26; z++) for (let x = pond.x - 26; x <= pond.x + 26; x++) if (w.get(x, level - 1, z) === B.WATER && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => go.has(x + a, level, z + b))) bank = true;
    assert.ok(bank, `${n}: the water's edge`);
    if (f === 'arch' || f === 'island') { const p = f === 'arch' ? spot : isle, t = [p.x * 16 + 8, (SEA + 8) * 16, (p.z - (f === 'arch' ? 3 : 5)) * 16]; assert.ok(clearView(w, { x: C, y: G, z: C + 5 }, f === 'arch' ? [t] : [[t[0], (SEA + 10) * 16, t[2]]]), `${n}: seen from the door`); }
    else if (f === 'jetty') assert.ok(jetty.over && go.has(reach.x, SEA + 1, reach.z), `${n}: the jetty's end`);
    else if (f === 'pools') assert.ok(go.near(reach.x, reach.z, 5), `${n}: the pools`);
    else if (f === 'stream') { assert.ok(go.has(bridge.mid.x, G + 1, bridge.mid.z) && go.has(bridge.far.x, G, bridge.far.z), `${n}: over the bridge`); assert.ok(bridge.length >= 4, n); }
    else assert.ok(go.near(reach.x, reach.z, 1), `${n}: the feature`);
    if (f === 'treehouse') {
      for (let y = climb.from; y < climb.deck; y++) assert.equal(w.get(climb.x, y, climb.z), B.LADDER_W, `${n}: the ladder at ${y}`);
      assert.ok(passable(w.get(climb.x, climb.deck, climb.z)) && passable(w.get(climb.x, climb.deck + 1, climb.z)), `${n}: headroom at the top`);
      const s = Math.sign(climb.door.z - climb.z); assert.ok(walk(w, { x: climb.x + 1, y: climb.deck, z: climb.z }).has(climb.door.x, climb.deck, climb.door.z + s), `${n}: into the cabin`);
    }
  });
});
test('the Woods: a proper wood, half green and half blossom, leaves above your head, never on a path (DG56, DG67)', () => {
  const seen = {}; let fourth = 0;
  eachOf(WOODS, (w, n) => {
    const c = tally(w), f = w.settings.feature, s = w.settings.spot; seen[f] = 1; fourth += w.settings.glade ? 1 : 0;
    assert.ok(w.settings.trees >= 380, `${n}: ${w.settings.trees} trees`); assert.equal(c(B.LEAVES), 0, n);
    const green = c(B.GREEN) / (c(B.GREEN) + c(B.BLOSSOM)); assert.ok(green > .36 && green < .6, `${n}: ${green} green`);
    assert.ok(c(B.LAMP) >= 9 && c(B.WATER) >= 90 && c(B.FLOWER) + c(B.SMALL) >= 200 && c(B.MUSHROOM) + c(B.TOADSTOOL) >= 30, `${n}: lamps, pond, flowers, mushrooms`);
    for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) for (let y = H - 2; y > G; y--) if ([B.GRAVEL, B.STONE_BRICK].includes(w.get(x, y - 1, z))) { for (let q = 0; q < 3; q++) assert.ok(![B.GREEN, B.BLOSSOM, B.LOG].includes(w.get(x, y + q, z)), `${n}: the path is blocked at ${x},${y + q},${z}`); break; }
    if (f === 'ring') assert.ok(around(w, s, [B.TOADSTOOL, B.MUSHROOM], 7) >= 20, `${n}: the ring`);
    if (f === 'lanterns') assert.ok(around(w, s, [B.LAMP], 9) >= 14, `${n}: ${around(w, s, [B.LAMP], 9)} lanterns`);
    if (f === 'treehouse') assert.ok(around(w, s, [B.BRICK], 8) >= 35 && around(w, s, [B.BLOSSOM], 9, G + 10) >= 600, `${n}: the cabin and its tree`);
    if (f === 'stream') assert.ok(around(w, s, [B.WATER], 26) >= 200, `${n}: the stream`);
  });
  assert.deepEqual(Object.keys(seen).sort(), [...LANDS.woods.features].sort()); assert.ok(fourth > 12 && fourth < 50, `${fourth} with a fourth clearing`);
  assert.ok(WOODS.every((w) => w.settings.tries < 40), 'every seed passes within forty tries');
});
test('the Cove: beach, dunes, a few blossom trees, flowers, and its feature (DG74, DG75)', () => {
  const seen = {};
  eachOf(COVES, (w, n) => {
    const c = tally(w), f = w.settings.feature, { spot, isle } = w.settings; seen[f] = 1; let land = 0, sand = 0;
    for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) if (w.get(x, SEA - 1, z) !== B.WATER) { land++; if (w.get(x, SEA - 1, z) === B.SAND && w.get(x, SEA, z) === B.AIR) sand++; }
    assert.ok(land > 10_000 && land < 22_000, `${n}: ${land} columns of land`); assert.ok(sand > 150, `${n}: ${sand} of beach at the water`);
    assert.ok(w.settings.trees >= 10 && w.settings.trees <= 28, `${n}: ${w.settings.trees} trees`); assert.ok(c(B.FLOWER) + c(B.SMALL) >= 120, `${n}: flowers`); assert.ok(c(B.LAMP) >= 5, `${n}: lamps`);
    if (f === 'pools') assert.ok(w.settings.pools >= 3 && around(w, spot, [B.WATER], 8, SEA) >= 12, `${n}: ${w.settings.pools} pools`);
    if (f === 'arch') assert.ok(around(w, spot, [B.STONE, B.MOSSY, B.COBBLE], 8, SEA) >= 90 && w.get(spot.x, SEA, spot.z) === B.AIR && w.get(spot.x, SEA - 1, spot.z) === B.WATER, `${n}: the arch, open underneath`);
    if (f === 'island') { assert.ok(around(w, isle, [B.BLOSSOM], 4) >= 40, `${n}: its tree`); let shut = 0; for (let a = 0; a < 64; a++) if (w.get(isle.x + Math.round(9 * Math.cos(a / 32 * Math.PI)), SEA - 1, isle.z + Math.round(9 * Math.sin(a / 32 * Math.PI))) !== B.WATER) shut++; assert.equal(shut, 0, `${n}: water all round it`); }
  });
  assert.deepEqual(Object.keys(seen).sort(), [...LANDS.cove.features].sort()); assert.ok(COVES.every((w) => w.settings.tries < 40), 'every seed passes within forty tries');
});

// ---- stage 3: rooms from their records ----
const slotsOf = (o) => Object.entries(o).map(([place, v]) => { const [item, variant] = v.split('/'); return { place, item, variant }; });
const FULL = slotsOf({ wallpaper: 'starPaper/midnight', flooring: 'cabinFloor/walnut', 'rear:64': 'fireplace/brick', 'wall:64,32': 'snowyWindow/warm', 'wall:104,52': 'wallLedge/oak',
  'wall:104,52/1': 'quill/butter', 'wall:104,52/2': 'recordPlayer/mint', 'wall:16,30': 'wallShelf/oak', 'wall:16,30/1': 'gingerbreadHouse/classic', 'rear:20': 'tv/peach', 'front:36': 'longLowTable/oak',
  'front:36/1': 'cookieJar/sky', 'front:36/3': 'typewriter/rose', 'rug:64,80': 'snowflakeRug/red', 'back:64': 'floorCushion/sky', 'rear:104': 'bookcase/walnut', 'rear:112': 'floorLamp/butter',
  'back:28': 'grandTree/evergreen', 'front:100': 'guitar/mint', 'front:64': 'couch/rose' });
const houseAt = (w, x, y, z) => w.get(88 + x, 23 + y, 88 + z);

test('a room from its record: its paper and floor, what we have drawn, and nothing else', () => {
  const p = planRoom(FULL), names = p.blocks.map((b) => HOUSE_BLOCKS.find((d) => d.id === b[3])?.name);
  assert.equal(p.paper, 'stars'); assert.equal(p.floor, 'walnut');
  for (const n of ['Fireplace', 'Window', 'Quill and ink', 'Record player', 'Television', 'Long table, left', 'Cookie jar', 'Typewriter', 'Rug, back left', 'Floor cushion', 'Bookcase, top', 'Tall lamp, shade', 'Guitar']) assert.ok(names.includes(n), n);
  assert.deepEqual(p.left.sort(), ['couch', 'gingerbreadHouse', 'grandTree', 'wallShelf']);
  assert.ok(!names.includes('Wall shelf-W'), 'a shelf with nothing on it stays out');
  assert.equal(new Set(p.blocks.map((b) => b.slice(0, 3).join())).size, p.blocks.length, 'one block a cell');
  assert.ok(planRoom([{ place: 'constructor', item: 'toString', variant: '__proto__' }, { place: 'wallpaper', item: 'constructor', variant: 'x' }]).paper === undefined);
});

test('a room from its record: you can walk in to the back, the picture\'s place is clear, and the land is the same', () => {
  const recipe = { seed: 1732643716, choices: { land: 'meadow', colour: 'ink' } }, plain = build(recipe);
  const crowd = []; for (const row of ['rear', 'back', 'front']) for (let x = 4; x < 128; x += 8) crowd.push({ place: `${row}:${x}`, item: ['longLowTable', 'bookcase', 'sunflower', 'tv', 'desk'][crowd.length % 5], variant: '' });
  const middle = slotsOf({ 'rear:64': 'bookcase/oak', 'rear:50': 'floorLamp/mint', 'rear:78': 'tv/mint' });      // all want the picture's place
  for (const slots of [FULL, crowd, middle, []]) {
    const w = build(recipe, { kind: 'room', slots });
    for (let z = 6; z <= 11; z++) for (const y of [1, 2]) assert.equal(houseAt(w, 8, y, z), B.AIR);
    for (const x of [7, 8, 9]) for (const y of [2, 3]) assert.equal(houseAt(w, x, y, 5), B.AIR, `before the picture: ${x},${y}`);
    assert.ok(walk(w, w.spawn).has(96, 24, 94), 'to the middle of the room');
    for (let i = 0; i < w.blocks.length; i++) if (w.blocks[i] !== plain.blocks[i]) {
      const x = i % 192, z = ((i / 192) | 0) % 192; assert.ok(x >= 92 && x <= 100 && z >= 92 && z <= 99, 'only inside the house');
    }
    assert.ok(roll(recipe, { kind: 'room', slots }).cw.length < 80_000);
  }
});

test('Atmochi\'s floor-right place is against the back wall, on the right, beside a bookcase in the corner (DG90, changed Dec 26)', () => {
  const at = (slots) => planRoom(slotsOf(slots)).blocks.filter((b) => b[3] === B.TV || b[3] === B.ANT);
  assert.deepEqual(at({ 'floor-right': 'tv/mint' }), [[11, 1, 5, B.TV], [11, 2, 5, B.ANT]], 'alone: in the corner');
  assert.deepEqual(at({ 'floor-left': 'fireplace/stone', 'floor-right': 'tv/mint', 'floor-back': 'bookcase/oak', 'on-floor-back-1': 'cookieJar/sky', 'wall-left': 'snowyWindow/warm' }),
    [[10, 1, 5, B.TV], [10, 2, 5, B.ANT]], 'a bookcase in the corner: beside it');
});
