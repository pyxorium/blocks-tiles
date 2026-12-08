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
    assert.ok(w.BlockArray.every((b) => b <= 65), f + ': only ClassiCube\'s own blocks (0 to 65), so plain ClassiCube opens it');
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

test('every family is exactly mirror-symmetric (east-west and north-south)', () => {
  for (const f of Object.keys(FAMILIES)) for (const p of FAMILIES[f].points) {
    const { blocks } = build({ seed: 901, choices: { family: f, points: p, palette: 'jade' } });
    assert.equal(sameUnder(blocks, (x, z) => [255 - x, z]), true, `${f} ${p}: east-west`);
    assert.equal(sameUnder(blocks, (x, z) => [x, 255 - z]), true, `${f} ${p}: north-south`);
  }
});

test('4 and 8 points: a quarter turn gives exactly the same world', () => {
  for (const f of Object.keys(FAMILIES)) for (const p of FAMILIES[f].points.filter((n) => n % 4 === 0)) {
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
