// Thunderbird Blocks' ATmosphere Games listing (games.atmosphere.define) and its publish script, against a stand-in
// account server. The limits checked are the lexicon's (https://tangled.org/atmosphere.games/lexicons, Dec 2 2026);
// copied from Cosmic Junkyard's test (pyxorium/cosmic-junkyard-tile).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runPublish, buildRecord, tidTime, pngSize, ACCOUNT, COLLECTION, RKEY, TILE, TILE_REVISED_AT, PLAY_URL, COVER_FILE, ICON_FILE } from '../scripts/publish-define.mjs';

const PDS = 'https://fibercap.us-west.host.bsky.network';
const WORLD = 'cafe.thunderbird.blocks.world';
const ROLES = ['character', 'perk', 'cosmetic', 'interop', 'stats', 'activity', 'leaderboard', 'profile', 'session', 'inventory', 'other'];
const PUBLISHED = { account: { handle: 'thunderbird.cafe', did: ACCOUNT }, lexicons: { [WORLD]: { uri: 'x' } } };
const blob = (n) => ({ $type: 'blob', ref: { $link: `bafkrei${n}` }, mimeType: 'image/png', size: 10 });

test('the first publish date comes from the tile record key (Dec 6 2026)', () => {
  assert.equal(tidTime('3n3zem5m6qktq'), '2026-12-06T17:43:05.186Z');
});

test('the pictures: a 1280 x 720 cover and a 256 x 256 icon, within the lexicon limits', () => {
  const cover = readFileSync(COVER_FILE); const icon = readFileSync(ICON_FILE);
  assert.deepEqual(pngSize(new Uint8Array(cover)), { width: 1280, height: 720 });
  assert.deepEqual(pngSize(new Uint8Array(icon)), { width: 256, height: 256 });
  assert.ok(cover.length <= 4000000 && icon.length <= 512000);
});

test('the record fits games.atmosphere.define and says what was decided (claude/blocks-together-capture-notes.md, Dec 10)', () => {
  const r = buildRecord({ cover: blob('c'), icon: blob('i'), releasedAt: tidTime('3n3zem5m6qktq'), updatedAt: TILE_REVISED_AT, createdAt: '2026-12-10T00:00:00.000Z' });
  for (const k of ['name', 'url', 'publisher', 'category', 'createdAt']) assert.ok(r[k], `required ${k}`);
  assert.equal(r.publisher, `at://${ACCOUNT}`);                         // must match the record's own repo
  assert.ok(r.name.length <= 100 && r.tagline.length <= 200 && r.description.length <= 2000);
  assert.ok(r.tags.length <= 12 && r.tags.every((t) => t.length <= 32));
  assert.equal(r.category, 'browser'); assert.equal(r.status, 'live');
  assert.equal(r.webtileUri, TILE);
  assert.equal(r.url, 'https://raku.lexicographer.space/#t=at%3A%2F%2Fdid%3Aplc%3A6vxjigxrqizmbo56gojxico3%2Fing.dasl.masl%2F3n3zem5m6qktq&a=0');
  assert.equal(PLAY_URL, r.url);
  assert.deepEqual(r.developer, { name: 'Nathan Cassell', did: 'did:plc:rqbqpaaluty5v47jwciowpik' });
  assert.equal(r.releasedAt, '2026-12-06T17:43:05.186Z');
  assert.equal(r.updatedAt, '2026-12-10T00:57:16.519Z');
  assert.ok(!/minecraft/i.test(JSON.stringify(r)));                       // kept out, as in the posts
  assert.ok(r.uses.length <= 32);
  for (const u of r.uses) {
    assert.ok(ROLES.includes(u.role), u.role);
    assert.ok(u.nsid);
    assert.ok(!u.label || u.label.length <= 120);
    assert.ok(!u.purpose || u.purpose.length <= 300, `${u.role} purpose ${u.purpose.length}`);
  }
  assert.deepEqual(r.uses.map((u) => [u.role, u.nsid, u.rkey || 'self', u.label]), [['other', WORLD, 'any', 'Saved worlds']]);
});

function server({ password = 'abcd-efgh-ijkl-mnop', sessionDid = ACCOUNT, existing = null, tile = true } = {}) {
  const repo = new Map();
  if (existing) repo.set(`${COLLECTION}/${RKEY}`, existing);
  if (tile) repo.set(`ing.dasl.masl/${TILE.split('/').pop()}`, { $type: 'ing.dasl.masl' });
  const calls = []; let blobs = 0;
  const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
  const fetchImpl = async (url, init = {}) => {
    const u = new URL(url);
    const isJson = init.headers && init.headers['Content-Type'] === 'application/json';
    calls.push({ path: u.pathname, method: init.method || 'GET', body: init.body && isJson ? JSON.parse(init.body) : init.body, headers: init.headers });
    if (u.host === 'plc.directory') return json({ id: ACCOUNT, alsoKnownAs: ['at://thunderbird.cafe'], service: [{ id: '#atproto_pds', type: 'AtprotoPersonalDataServer', serviceEndpoint: PDS }] });
    if (u.pathname.endsWith('createSession')) {
      if (JSON.parse(init.body).password !== password) return json({ error: 'AuthenticationRequired' }, 401);
      return json({ did: sessionDid, accessJwt: 'jwt' });
    }
    if (u.pathname.endsWith('uploadBlob')) { blobs += 1; return json({ blob: { $type: 'blob', ref: { $link: `bafkreiblob${blobs}` }, mimeType: 'image/png', size: init.body.length } }); }
    if (u.pathname.endsWith('putRecord')) {
      const b = JSON.parse(init.body);
      repo.set(`${b.collection}/${b.rkey}`, b.record);
      return json({ uri: `at://${b.repo}/${b.collection}/${b.rkey}`, cid: 'bafyreidefine' });
    }
    if (u.pathname.endsWith('getRecord')) {
      const v = repo.get(`${u.searchParams.get('collection')}/${u.searchParams.get('rkey')}`);
      if (!v) return json({ error: 'RecordNotFound' }, 400);
      return json({ uri: 'x', cid: 'bafyreiold', value: Object.fromEntries(Object.entries(v).reverse()) });   // keys reordered, as a real server may
    }
    return json({ error: 'NotFound' }, 404);
  };
  return { fetchImpl, calls, repo };
}
const quiet = () => {};
const env = { BSKY_APP_PASSWORD: 'abcd-efgh-ijkl-mnop' };

test('a dry run shows the record and writes nothing', async () => {
  const s = server();
  let wrote = false;
  const r = await runPublish({ fetchImpl: s.fetchImpl, log: quiet, dryRun: true, env: {}, readPublished: () => PUBLISHED, writePublished: () => { wrote = true; },
    ask: () => assert.fail('no questions in a dry run'), askHidden: () => assert.fail('no password in a dry run') });
  assert.equal(r.existing, false);
  assert.equal(r.record.webtileUri, TILE);
  assert.equal(wrote, false);
  assert.ok(!s.calls.some((c) => c.method === 'POST'));
});

test('publishing: two pictures uploaded, one record at thunderbird-blocks, read back, published.json gains "define"', async () => {
  const s = server();
  let saved = null;
  const r = await runPublish({ fetchImpl: s.fetchImpl, log: quiet, env, readPublished: () => PUBLISHED, writePublished: (o) => { saved = o; },
    ask: async () => 'y', askHidden: () => assert.fail('the password came from the environment'), now: () => '2026-12-02T12:00:00.000Z' });
  assert.equal(r.changed, true);
  const ups = s.calls.filter((c) => c.path.endsWith('uploadBlob'));
  assert.equal(ups.length, 2);
  assert.ok(ups.every((c) => c.headers['Content-Type'] === 'image/png'));
  const puts = s.calls.filter((c) => c.path.endsWith('putRecord'));
  assert.equal(puts.length, 1);
  assert.deepEqual([puts[0].body.repo, puts[0].body.collection, puts[0].body.rkey], [ACCOUNT, COLLECTION, RKEY]);
  assert.equal(puts[0].body.swapRecord, undefined);
  const rec = s.repo.get(`${COLLECTION}/${RKEY}`);
  assert.equal(rec.cover.ref.$link, 'bafkreiblob1'); assert.equal(rec.icon.ref.$link, 'bafkreiblob2');
  assert.equal(rec.createdAt, '2026-12-02T12:00:00.000Z');
  assert.deepEqual(saved.define, { uri: `at://${ACCOUNT}/${COLLECTION}/${RKEY}`, cid: 'bafyreidefine', cover: 'bafkreiblob1', icon: 'bafkreiblob2', publishedAt: '2026-12-02T12:00:00.000Z' });
  assert.deepEqual(saved.lexicons, PUBLISHED.lexicons);                   // everything else in published.json kept
  assert.deepEqual(saved.account, PUBLISHED.account);
});

test('publishing again updates in place: same key, swapRecord, the first createdAt kept', async () => {
  const s = server({ existing: { $type: COLLECTION, name: 'Thunderbird Blocks', createdAt: '2026-12-02T12:00:00.000Z' } });
  await runPublish({ fetchImpl: s.fetchImpl, log: quiet, env, readPublished: () => PUBLISHED, writePublished: () => {},
    ask: async () => 'y', askHidden: () => '', now: () => '2026-12-09T09:00:00.000Z' });
  const put = s.calls.find((c) => c.path.endsWith('putRecord'));
  assert.equal(put.body.swapRecord, 'bafyreiold');
  assert.equal(s.repo.get(`${COLLECTION}/${RKEY}`).createdAt, '2026-12-02T12:00:00.000Z');
});

test('stops without writing: another account, a "no", a missing tile', async () => {
  for (const [opts, answer, published, msg] of [
    [{ sessionDid: 'did:plc:someoneelse' }, 'y', PUBLISHED, /different account/],
    [{}, 'n', PUBLISHED, null],
    [{ tile: false }, 'y', PUBLISHED, /wasn't found/],
  ]) {
    const s = server(opts);
    const p = runPublish({ fetchImpl: s.fetchImpl, log: quiet, env, readPublished: () => published, writePublished: () => assert.fail('nothing written'),
      ask: async () => answer, askHidden: () => '' });
    if (msg) await assert.rejects(p, msg); else assert.equal((await p).changed, false);
    assert.ok(!s.calls.some((c) => c.path.endsWith('putRecord') || c.path.endsWith('uploadBlob')));
  }
});
