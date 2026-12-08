// Mandala Blocks, stage 1: checks for the generator.   node --test mandala/test/
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { roll, build, normalise, FAMILIES, PALETTES, CHOICES, VERSION, _test } from '../mandala.js';

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const EXPECTED = JSON.parse(fs.readFileSync(here('./expected-v1.json'), 'utf8'));
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');

// a small reader for the file's NBT
function readNBT(buf) {
  let i = 0;
  const u16 = () => { const v = buf.readUInt16BE(i); i += 2; return v; };
  const str = () => { const n = u16(); const s = buf.toString('utf8', i, i + n); i += n; return s; };
  const val = (t) => {
    switch (t) {
      case 1: return buf[i++];
      case 2: { const v = buf.readInt16BE(i); i += 2; return v; }
      case 3: { const v = buf.readInt32BE(i); i += 4; return v; }
      case 5: { const v = buf.readFloatBE(i); i += 4; return v; }
      case 7: { const n = buf.readInt32BE(i); i += 4; const v = buf.subarray(i, i + n); i += n; return v; }
      case 8: return str();
      case 10: { const o = {}; for (;;) { const tt = buf[i++]; if (tt === 0) return o; const name = str(); o[name] = val(tt); } }
      default: throw new Error('tag ' + t);
    }
  };
  assert.equal(buf[i++], 10);
  const name = str();
  return { name, root: val(10), end: i };
}

test('the same recipe gives the same bytes, run after run (version 1\'s recorded hashes)', () => {
  const pal = Object.keys(PALETTES); let n = 0;
  for (const f of Object.keys(FAMILIES)) for (const p of FAMILIES[f].points) for (const seed of [4417, 901]) {
    const palette = pal[n++ % pal.length];
    const key = `${f}-${p}-${palette}-${seed}`;
    const a = roll({ seed, choices: { family: f, points: p, palette } });
    const b = roll({ seed, choices: { family: f, points: p, palette } });
    assert.deepEqual(a.cw, b.cw, key + ': twice in one run');
    assert.equal(sha(a.cw), EXPECTED[key], key + ': as recorded');
  }
  assert.equal(n, Object.keys(EXPECTED).length);
});

test('different seeds give different worlds', () => {
  const a = roll({ seed: 1, choices: { family: 'garden', points: 8, palette: 'jade' } });
  const b = roll({ seed: 2, choices: { family: 'garden', points: 8, palette: 'jade' } });
  assert.notEqual(sha(a.cw), sha(b.cw));
});

test('the file is a ClassicWorld .cw the game can read: gzip, sizes, blocks, spawn, sky and fog colours', () => {
  for (const f of Object.keys(FAMILIES)) {
    const r = roll({ seed: 4417, choices: { family: f, points: FAMILIES[f].points[0], palette: 'sunset' } });
    const raw = zlib.gunzipSync(Buffer.from(r.cw));          // checks the CRC and length too
    const { name, root: w, end } = readNBT(raw);
    assert.equal(name, 'ClassicWorld'); assert.equal(end, raw.length);
    assert.equal(w.FormatVersion, 1);
    assert.deepEqual([w.X, w.Y, w.Z], [256, 64, 256]);
    assert.equal(w.BlockArray.length, 256 * 64 * 256);
    assert.equal(w.UUID.length, 16);
    assert.ok(w.Spawn.X >= 0 && w.Spawn.X < 256 && w.Spawn.Z >= 0 && w.Spawn.Z < 256 && w.Spawn.Y > 1 && w.Spawn.Y < 64);
    assert.equal(w.BlockArray[(0 * 256 + 10) * 256 + 10], 7, 'bedrock at the bottom');
    const own = new Set(Object.values((w.Metadata.CPE.BlockDefinitions) || {}).map((d) => d.ID2));
    assert.ok(w.BlockArray.every((b) => b <= 65 || own.has(b)), f + ': only ClassiCube\'s own blocks (0 to 65) or blocks the file defines, so plain ClassiCube opens it');
    const env = w.Metadata.CPE.EnvColors;
    for (const k of ['Sky', 'Fog', 'Cloud', 'Sunlight', 'Ambient']) assert.ok(env[k] && 'R' in env[k], k);
    assert.equal(w.Metadata.CPE.EnvMapAspect.EdgeHeight, _test.G);
    assert.ok(w.Name.includes(FAMILIES[f].label));
    assert.ok(r.cw.length < 5_000_000 && r.cw.length < 200_000, `${f}: ${r.cw.length} bytes`);
  }
});

const at = (bl, x, y, z) => bl[(y * 256 + z) * 256 + x];
function sameUnder(bl, map) {
  for (let y = 0; y < 64; y++) for (let z = 0; z < 256; z++) for (let x = 0; x < 256; x++) {
    const [x2, z2] = map(x, z);
    if (at(bl, x, y, z) !== at(bl, x2, y, z2)) return `differs at ${x},${y},${z}`;
  }
  return true;
}

const EXACT = Object.keys(FAMILIES).filter((f) => f !== 'rivers');   // Rivers' symmetry is in its plan, not its blocks

test('every family but Rivers is exactly mirror-symmetric (east-west and north-south)', () => {
  for (const f of EXACT) for (const p of FAMILIES[f].points) {
    const { blocks } = build({ seed: 901, choices: { family: f, points: p, palette: 'jade' } });
    assert.equal(sameUnder(blocks, (x, z) => [255 - x, z]), true, `${f} ${p}: east-west`);
    assert.equal(sameUnder(blocks, (x, z) => [x, 255 - z]), true, `${f} ${p}: north-south`);
  }
});

test('4 and 8 points: a quarter turn gives exactly the same world (all but Rivers)', () => {
  for (const f of EXACT) for (const p of FAMILIES[f].points.filter((n) => n % 4 === 0)) {
    const { blocks } = build({ seed: 4417, choices: { family: f, points: p, palette: 'desert' } });
    assert.equal(sameUnder(blocks, (x, z) => [255 - z, x]), true, `${f} ${p}`);
  }
});

test('6 and 12 points: the arms match as closely as the square grid allows (under 15% of tops differ one arm round; 8 points\' 45° arms differ as much)', () => {
  const { cosT, sinT } = _test;
  const surface = (bl) => { const s = new Int32Array(65536); for (let z = 0; z < 256; z++) for (let x = 0; x < 256; x++) { let y = 63; while (y > 0 && at(bl, x, y, z) === 0) y--; s[z * 256 + x] = y * 256 + at(bl, x, y, z); } return s; };
  const mismatch = (bl, n) => {          // share of columns whose top differs from the column one arm round
    const s = surface(bl), a = 3072 / n; let diff = 0, all = 0;
    for (let z = 0; z < 256; z++) for (let x = 0; x < 256; x++) {
      const u = 2 * x - 255, v = 2 * z - 255; if (u * u + v * v > 232 * 232) continue;
      const ru = Math.round((u * cosT(a) - v * sinT(a)) / 16384), rv = Math.round((u * sinT(a) + v * cosT(a)) / 16384);
      const x2 = Math.round((ru + 255) / 2), z2 = Math.round((rv + 255) / 2);
      all++; if (s[z * 256 + x] !== s[z2 * 256 + x2]) diff++;
    }
    return diff / all;
  };
  for (const f of ['garden', 'amphitheatre', 'lotus']) {
    const m8 = mismatch(build({ seed: 4417, choices: { family: f, points: 8, palette: 'jade' } }).blocks, 8);
    for (const p of [6, 12]) {
      const m = mismatch(build({ seed: 4417, choices: { family: f, points: p, palette: 'jade' } }).blocks, p);
      assert.ok(m < 0.15, `${f} ${p}: ${(m * 100).toFixed(1)}% (8 points: ${(m8 * 100).toFixed(1)}%)`);
      console.log(`  ${f} ${p}: ${(m * 100).toFixed(1)}% of tops differ one arm round (8 points: ${(m8 * 100).toFixed(1)}%)`);
    }
  }
});

test('whole-number maths: the angle and square root helpers', () => {
  const { iatan2, isqrt } = _test;
  for (let n = 0; n < 300000; n += 7) { const s = isqrt(n); assert.ok(s * s <= n && (s + 1) * (s + 1) > n); }
  assert.equal(iatan2(0, 5), 0); assert.equal(iatan2(5, 0), 768); assert.equal(iatan2(0, -5), 1536); assert.equal(iatan2(-5, 0), 2304);
  assert.equal(iatan2(7, 7), 384);
  for (const [y, x] of [[3, 11], [-9, 4], [101, -37], [-255, -1]]) {
    assert.equal(iatan2(x, y), (768 - iatan2(y, x) + 3072) % 3072, 'mirror across the diagonal');
    assert.equal(iatan2(x, -y), (iatan2(y, x) + 768) % 3072, 'a quarter turn');
  }
});

test('no results browsers don\'t promise to be identical: no Math.sin, cos, tan, atan, pow, exp, log, random', () => {
  const src = fs.readFileSync(here('../mandala.js'), 'utf8').replace(/\/\/.*$/gm, '');
  assert.equal(/Math\.(sin|cos|tan|atan2?|asin|acos|pow|exp|log\w*|random|hypot|cbrt|fround)\b/.test(src), false);
  assert.equal(/Date\.|performance\./.test(src), false, 'no clock');
});

test('the choices table and the recipe\'s shape (MB5, MB6)', () => {
  assert.deepEqual(CHOICES.choices.map((c) => c.id), ['family', 'points', 'palette']);
  for (const f of Object.keys(FAMILIES)) assert.ok(FAMILIES[f].points.length >= 2);
  assert.deepEqual(normalise({ seed: 4417, choices: { family: 'garden', points: 8, palette: 'jade' } }),
    { generator: 'mandala', version: VERSION, seed: 4417, choices: { family: 'garden', points: 8, palette: 'jade' } });
  // points a family doesn't allow fall back to one it does
  assert.ok(FAMILIES.starfort.points.includes(normalise({ seed: 1, choices: { family: 'starfort', points: 12, palette: 'snow' } }).choices.points));
  assert.equal(normalise({ seed: 1, choices: { family: 'nope', points: 8, palette: 'nope' } }).choices.family, 'garden');
});

test('quick enough to roll on a phone (here: under 1.5 s each)', () => {
  for (const f of Object.keys(FAMILIES)) {
    const t = process.hrtime.bigint();
    roll({ seed: 77, choices: { family: f, points: FAMILIES[f].points[0], palette: 'snow' } });
    const ms = Number(process.hrtime.bigint() - t) / 1e6;
    assert.ok(ms < 1500, `${f}: ${ms.toFixed(0)} ms`);
  }
});

// ---- Rivers ----
function riverWorld(seed, points, palette) {
  const r = roll({ seed, choices: { family: 'rivers', points, palette } });
  return { r, k: r.settings, water: PALETTES[palette].water };
}
function armXZ(i, n, along, across) {           // half-blocks along and across arm i → a column
  const { cosT, sinT } = _test; const a = i * 3072 / n;
  const u = (along * cosT(a) - across * sinT(a)) >> 14, v = (along * sinT(a) + across * cosT(a)) >> 14;
  return [Math.round((u + 255) / 2), Math.round((v + 255) / 2)];
}
const isWater = (b, water) => b === water || b === 80;     // the river's water, or its falls
const wet = (bl, x, z, water) => { for (let y = 63; y > 0; y--) { const b = at(bl, x, y, z); if (isWater(b, water)) return true; if (b !== 0 && b !== 53) return false; } return false; };

test('Rivers: the rivers leave the centre at even angles and never run dry on the way to their lakes', () => {
  for (const [seed, n, pal] of [[4417, 4, 'jade'], [901, 6, 'desert'], [2026, 8, 'snow'], [77, 6, 'sunset']]) {
    const { r, k, water } = riverWorld(seed, n, pal);
    for (let i = 0; i < n; i++) {
      // on the mountain the river runs straight down its arm
      for (let along = (k.lakeR + 2) * 2; along < (k.mountain - 1) * 2; along += 4) {
        const [x, z] = armXZ(i, n, along, 0);
        assert.ok(wet(r.blocks, x, z, water), `seed ${seed}, ${n} rivers: river ${i} dry on the mountain at ${along / 2} blocks`);
      }
      // further out it wanders, but there is always water across its arm, all the way to its lake
      for (let along = k.mountain * 2; along <= k.rivers[i].lakeAt * 2; along += 4) {
        let found = false;
        for (let across = -60; across <= 60 && !found; across += 1) { const [x, z] = armXZ(i, n, along, across); found = wet(r.blocks, x, z, water); }
        assert.ok(found, `seed ${seed}, ${n} rivers: river ${i} dry at ${along / 2} blocks`);
      }
    }
  }
});

test('Rivers: the water joins up from the crater lake, down every waterfall, through every basin, to every river\'s lake', () => {
  for (const [seed, n, pal] of [[4417, 4, 'jade'], [901, 6, 'snow'], [2026, 8, 'sunset'], [4417, 8, 'desert'], [1234, 6, 'jade']]) {
    const { r, k, water } = riverWorld(seed, n, pal);
    const bl = r.blocks, seen = new Uint8Array(bl.length), idx = (x, y, z) => (y * 256 + z) * 256 + x;
    let y0 = 63; while (y0 > 0 && !isWater(at(bl, 128, y0, 128), water)) y0--;
    assert.ok(y0 > 40, 'a crater lake high on the mountain');
    const stack = [[128, y0, 128]]; seen[idx(128, y0, 128)] = 1;
    while (stack.length) {
      const [x, y, z] = stack.pop();
      for (const [dx, dy, dz] of [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
        const X = x + dx, Y = y + dy, Z = z + dz;
        if (X < 0 || X > 255 || Z < 0 || Z > 255 || Y < 0 || Y > 63) continue;
        const j = idx(X, Y, Z); if (seen[j] || !isWater(bl[j], water)) continue;
        seen[j] = 1; stack.push([X, Y, Z]);
      }
    }
    const R = _test.rivers;
    for (let i = 0; i < n; i++) {
      const joined = (at) => { const [x, z] = armXZ(i, n, at * 2, R.centre(k, i, at * 2, n)); for (let y = 20; y < 30; y++) if (seen[idx(x, y, z)]) return true; return false; };
      assert.ok(joined(k.rivers[i].lakeAt), `seed ${seed}, ${n} rivers: river ${i}'s lake isn't joined to the crater lake`);
      for (const b of k.rivers[i].basins) assert.ok(joined(b.at), `seed ${seed}, ${n} rivers: river ${i}'s basin at ${b.at} blocks isn't joined`);
    }
  }
});

test('Rivers: each wedge\'s landscape follows the spread the seed chose (echo, alternate or mixed)', () => {
  for (let seed = 1; seed <= 40; seed++) for (const n of [4, 6, 8]) {
    const k = build({ seed, choices: { family: 'rivers', points: n, palette: 'sunset' } }).settings;
    assert.equal(k.wedges.length, n);
    if (k.mode === 'echo') assert.equal(new Set(k.wedges).size, 1);
    if (k.mode === 'alternate') for (let j = 0; j < n; j++) assert.equal(k.wedges[j], k.wedges[j % 2]);
  }
});

test('the water stays put in ClassiCube: no water block has air beside or below it (its physics would spread it)', () => {
  for (const f of Object.keys(FAMILIES)) for (const n of FAMILIES[f].points) for (const [seed, pal] of [[4417, 'jade'], [901, 'desert'], [2026, 'sunset']]) {
    const bl = build({ seed, choices: { family: f, points: n, palette: pal } }).blocks;
    const get = (x, y, z) => (x < 0 || x > 255 || z < 0 || z > 255 || y < 0) ? 7 : bl[(y * 256 + z) * 256 + x];
    let leaks = 0, first = '';
    for (let y = 1; y < 64; y++) for (let z = 0; z < 256; z++) for (let x = 0; x < 256; x++) {
      const b = bl[(y * 256 + z) * 256 + x]; if (b !== 8 && b !== 9) continue;
      for (const [dx, dy, dz] of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]]) if (get(x + dx, y + dy, z + dz) === 0) { leaks++; first = first || `${x},${y},${z}`; }
    }
    assert.equal(leaks, 0, `${f} ${n} ${pal} seed ${seed}: water beside air at ${first}`);
  }
});

test('Rivers: the falls are the world\'s own block (water\'s look, swum through, no physics), defined in the file', () => {
  const r = roll({ seed: 4417, choices: { family: 'rivers', points: 6, palette: 'jade' } });
  const w = readNBT(zlib.gunzipSync(Buffer.from(r.cw))).root;
  const d = w.Metadata.CPE.BlockDefinitions.Block0050;
  assert.ok(d, 'Block0050 defined');
  assert.equal(d.ID2, 80); assert.equal(d.Name, 'Waterfall'); assert.equal(d.CollideType, 5); assert.equal(d.BlockDraw, 3); assert.equal(d.Shape, 16);
  assert.deepEqual(Array.from(d.Textures.subarray(0, 6)), [14, 14, 14, 14, 14, 14]);
  assert.ok(w.BlockArray.includes(80), 'and used');
  // snow's rivers are ice, falls too: nothing to define; the other families define nothing
  const snow = readNBT(zlib.gunzipSync(Buffer.from(roll({ seed: 4417, choices: { family: 'rivers', points: 6, palette: 'snow' } }).cw))).root;
  assert.equal(snow.Metadata.CPE.BlockDefinitions, undefined);
  const garden = readNBT(zlib.gunzipSync(Buffer.from(roll({ seed: 4417, choices: { family: 'garden', points: 6, palette: 'jade' } }).cw))).root;
  assert.equal(garden.Metadata.CPE.BlockDefinitions, undefined);
});

test('Rivers: each river goes its own way: lengths, end lakes and basins vary, and rivers never meet', () => {
  let worldsWithBasins = 0, worldsVaried = 0, all = 0;
  const R = _test.rivers;
  for (let seed = 1; seed <= 30; seed++) for (const n of [4, 6, 8]) {
    const k = build({ seed, choices: { family: 'rivers', points: n, palette: 'desert' } }).settings;
    all++;
    if (k.rivers.some((rv) => rv.basins.length)) worldsWithBasins++;
    if (new Set(k.rivers.map((rv) => rv.lakeAt)).size > 1 && new Set(k.rivers.map((rv) => rv.endLake)).size > 1) worldsVaried++;
    for (const rv of k.rivers) {
      assert.ok(rv.lakeAt + rv.endLake <= 108, 'the end lake stays inside the ring');
      assert.ok(rv.drops.every((d) => rv.basins.every((b) => d <= b.at - b.r - 7 || d >= b.at + b.r + 7)), 'no step inside a basin');
    }
    // the widest bend stays well inside the gap to the next arm (under 60% of the half-gap)
    for (let i = 0; i < n; i++) for (let along = 0; along <= 216; along += 8) {
      const halfGap = Math.floor(along * (n === 8 ? 38 : n === 6 ? 50 : 70) / 100);
      assert.ok(Math.abs(R.centre(k, i, along, n)) <= halfGap * 0.6 + 1, `seed ${seed}, ${n}: river ${i} bends too far at ${along / 2} blocks`);
    }
  }
  assert.ok(worldsWithBasins > all / 2, `basins in ${worldsWithBasins} of ${all} worlds`);
  assert.ok(worldsVaried > all * 0.9, `lengths and lakes vary in ${worldsVaried} of ${all} worlds`);
});

// ---- where "Walk in" puts the player (stage 3, S3-4): beside the world, never part of it ----
test('arrival: spot B in the starting world, dry ground in every Rivers world, the spawn for the other families', async () => {
  const { arrival } = await import('../mandala.js');
  const start = roll({ seed: 4422, choices: { family: 'rivers', points: 8, palette: 'desert' } });
  assert.deepEqual(arrival(start), { x: 127.5, y: 33, z: 225.5, yaw: 0, pitch: -8 });   // mandala-s3-arrival-r1.png, B
  const fall = new Set([8, 9, 60, 80, 17, 18]);
  for (const n of [4, 6, 8]) for (const palette of ['desert', 'jade', 'snow', 'sunset']) for (const seed of [4417, 901, 4422]) {
    const r = roll({ seed, choices: { family: 'rivers', points: n, palette } });
    const a = arrival(r), x = Math.floor(a.x), z = Math.floor(a.z);
    const below = at(r.blocks, x, a.y - 1, z), feet = at(r.blocks, x, a.y, z), head = at(r.blocks, x, a.y + 1, z);
    assert.ok(!fall.has(below) && below !== 0 && below !== 53, `${n} ${palette} ${seed}: stands on ${below}`);
    assert.ok((feet === 0 || feet === 53) && head === 0, `${n} ${palette} ${seed}: room to stand`);
    const r2 = Math.hypot(a.x - 128, a.z - 128);
    assert.ok(r2 > 70 && r2 < 118, `${n} ${palette} ${seed}: inside the ring (${r2.toFixed(0)})`);
    // facing the centre: the yaw points from the spot toward the middle (ClassiCube: 0 north, 90 east)
    const want = (Math.atan2(128 - a.x, a.z - 128) * 180 / Math.PI + 360) % 360;
    const off = Math.abs(((a.yaw - want) + 540) % 360 - 180);
    assert.ok(off < 3, `${n} ${palette} ${seed}: yaw ${a.yaw}, the centre at ${want.toFixed(1)}`);
  }
  const g = roll({ seed: 4417, choices: { family: 'garden', points: 8, palette: 'jade' } });
  assert.deepEqual(arrival(g), { x: g.spawn.x + 0.5, y: g.spawn.y, z: g.spawn.z + 0.5, yaw: 0, pitch: 0 });
});
