// The blocks tiles' ATmosphere Games listings (games.atmosphere.define: Thunderbird Blocks, and Mandala Blocks with
// --tile mandala) and their publish script, against a stand-in account server. The limits checked are the lexicon's (https://tangled.org/atmosphere.games/lexicons, Dec 2 2026);
// copied from Cosmic Junkyard's test (pyxorium/cosmic-junkyard-tile).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runPublish, buildRecord, tidTime, pngSize, tileConfig, tileFromArgs, defineByKey, TILES, ACCOUNT, COLLECTION } from '../scripts/publish-define.mjs';

const TB = tileConfig('thunderbird');
const MB = tileConfig('mandala');
const RKEY = TB.rkey, TILE = TB.tile;

const PDS = 'https://fibercap.us-west.host.bsky.network';
const WORLD = 'cafe.thunderbird.blocks.world';
const ROLES = ['character', 'perk', 'cosmetic', 'interop', 'stats', 'activity', 'leaderboard', 'profile', 'session', 'inventory', 'other'];
const PUBLISHED = { account: { handle: 'thunderbird.cafe', did: ACCOUNT }, lexicons: { [WORLD]: { uri: 'x' } } };
const blob = (n) => ({ $type: 'blob', ref: { $link: `bafkrei${n}` }, mimeType: 'image/png', size: 10 });

test('the first publish date comes from the tile record key (Dec 6 2026)', () => {
  assert.equal(tidTime('3n3zem5m6qktq'), '2026-12-06T17:43:05.186Z');
});

test('Mandala Blocks\' first publish date comes from its record key (Dec 9 2026)', () => {
  assert.equal(tidTime('3n47l4ie3ksmy'), '2026-12-09T04:55:34.207Z');
});

test('each tile\'s pictures: a 1280 x 720 cover and a 256 x 256 icon, within the lexicon limits', () => {
  for (const t of [TB, MB]) {
    const cover = readFileSync(t.coverFile); const icon = readFileSync(t.iconFile);
    assert.deepEqual(pngSize(new Uint8Array(cover)), { width: 1280, height: 720 }, t.coverName);
    assert.deepEqual(pngSize(new Uint8Array(icon)), { width: 256, height: 256 }, t.iconName);
    assert.ok(cover.length <= 4000000 && icon.length <= 512000);
  }
  assert.equal(TB.coverName, 'build\\card\\card.png'); assert.equal(MB.coverName, 'build\\card-mandala\\card.png');
});

test('the switch: no --tile means Thunderbird Blocks; --tile mandala and --tile=mandala; an unknown name stops', () => {
  assert.equal(tileFromArgs(['--dry-run']), 'thunderbird');
  assert.equal(tileFromArgs(['--tile', 'mandala', '--dry-run']), 'mandala');
  assert.equal(tileFromArgs(['--dry-run', '--tile=mandala']), 'mandala');
  assert.throws(() => tileFromArgs(['--tile']), /needs a name/);
  assert.throws(() => tileFromArgs(['--tile', '--dry-run']), /needs a name/);
  assert.throws(() => tileConfig('mandla'), /thunderbird, mandala/);
  assert.deepEqual(Object.keys(TILES), ['thunderbird', 'mandala']);
});

test('the catalogue address uses the developer\'s handle (pyxorium.com), not the publishing account (Dec 11 finding)', () => {
  assert.equal(TB.catalogUrl, 'https://atmosphere.games/pyxorium.com/thunderbird-blocks');
  assert.equal(MB.catalogUrl, 'https://atmosphere.games/pyxorium.com/mandala-blocks');
});

test('the record fits games.atmosphere.define and says what was decided (claude/blocks-together-capture-notes.md, Dec 10)', () => {
  const r = buildRecord({ cover: blob('c'), icon: blob('i'), releasedAt: tidTime('3n3zem5m6qktq'), updatedAt: TB.revisedAt, createdAt: '2026-12-10T00:00:00.000Z' });
  for (const k of ['name', 'url', 'publisher', 'category', 'createdAt']) assert.ok(r[k], `required ${k}`);
  assert.equal(r.publisher, `at://${ACCOUNT}`);                         // must match the record's own repo
  assert.ok(r.name.length <= 100 && r.tagline.length <= 200 && r.description.length <= 2000);
  assert.ok(r.tags.length <= 12 && r.tags.every((t) => t.length <= 32));
  assert.equal(r.category, 'browser'); assert.equal(r.status, 'live');
  assert.equal(r.webtileUri, TILE);
  assert.equal(r.url, 'https://raku.lexicographer.space/#t=at%3A%2F%2Fdid%3Aplc%3A6vxjigxrqizmbo56gojxico3%2Fing.dasl.masl%2F3n3zem5m6qktq&a=0');
  assert.equal(TB.playUrl, r.url);
  assert.equal(r.name, 'Thunderbird Blocks');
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
  assert.deepEqual(r.tags, ['sandbox', 'building', 'multiplayer', 'webtile', 'blocks', 'creative']);
});

const CLASSICUBE = 'Built on ClassiCube by UnknownShadow200 and contributors; an independent project, not affiliated with or endorsed by ClassiCube.';
test('both listings end with the ClassiCube line decided Dec 11 (not "doesn\'t endorse")', () => {
  for (const tile of ['thunderbird', 'mandala']) {
    const r = buildRecord({ tile, cover: blob('c'), icon: blob('i'), releasedAt: 'x', updatedAt: 'y', createdAt: 'z' });
    assert.ok(r.description.endsWith(' ' + CLASSICUBE), tile);
    assert.ok(!/doesn't endorse/.test(r.description), tile);
  }
});

test('Mandala Blocks\' record fits games.atmosphere.define and says what was decided (claude/mandala-together-stage4-notes.md, Dec 11)', () => {
  const r = buildRecord({ tile: 'mandala', cover: blob('c'), icon: blob('i'), releasedAt: tidTime('3n47l4ie3ksmy'), updatedAt: MB.revisedAt, createdAt: '2026-12-11T00:00:00.000Z' });
  for (const k of ['name', 'url', 'publisher', 'category', 'createdAt']) assert.ok(r[k], `required ${k}`);
  assert.equal(r.publisher, `at://${ACCOUNT}`);
  assert.equal(r.name, 'Mandala Blocks');
  assert.ok(r.name.length <= 100 && r.tagline.length <= 200 && r.description.length <= 2000);
  assert.ok(r.tags.length <= 12 && r.tags.every((t) => t.length <= 32));
  assert.deepEqual(r.tags, ['sandbox', 'building', 'multiplayer', 'webtile', 'blocks', 'creative', 'procedural']);
  assert.equal(r.category, 'browser'); assert.equal(r.status, 'live');
  assert.equal(r.webtileUri, 'at://did:plc:6vxjigxrqizmbo56gojxico3/ing.dasl.masl/3n47l4ie3ksmy');
  assert.equal(r.url, 'https://raku.lexicographer.space/#t=at%3A%2F%2Fdid%3Aplc%3A6vxjigxrqizmbo56gojxico3%2Fing.dasl.masl%2F3n47l4ie3ksmy&a=0');
  assert.deepEqual(r.developer, { name: 'Nathan Cassell', did: 'did:plc:rqbqpaaluty5v47jwciowpik' });
  assert.equal(r.releasedAt, '2026-12-09T04:55:34.207Z');
  assert.equal(r.updatedAt, '2026-12-11T20:36:35.461Z');
  assert.ok(/CC0 music and sounds/.test(r.description) && /Storybook and Winter/.test(r.description));
  assert.ok(!/minecraft/i.test(JSON.stringify(r)));
  assert.deepEqual(r.uses.map((u) => [u.role, u.nsid, u.rkey || 'self', u.label]), [['other', WORLD, 'any', 'Saved worlds']]);
  for (const u of r.uses) { assert.ok(ROLES.includes(u.role)); assert.ok(u.purpose.length <= 300, `purpose ${u.purpose.length}`); }
  assert.ok(r.uses[0].purpose.endsWith('and each keeps the recipe it was rolled from.'));
});

test('published.json\'s "define": the single entry from before Dec 11 moves under its key; the keyed shape is kept', () => {
  const old = { uri: `at://${ACCOUNT}/${COLLECTION}/thunderbird-blocks`, cid: 'c', cover: 'v', icon: 'i', publishedAt: 'p' };
  assert.deepEqual(defineByKey(old), { 'thunderbird-blocks': old });
  assert.deepEqual(defineByKey({ 'thunderbird-blocks': old }), { 'thunderbird-blocks': old });
  assert.deepEqual(defineByKey(undefined), {});
});

test('the repo\'s published.json keeps each listing under "define" by its record key (both published Dec 11)', () => {
  const p = JSON.parse(readFileSync(new URL('../published.json', import.meta.url), 'utf8'));
  assert.equal(p.define.uri, undefined);                                  // not the single-entry shape from before Dec 11
  assert.deepEqual(Object.keys(p.define).sort(), ['mandala-blocks', 'thunderbird-blocks']);
  for (const [k, v] of Object.entries(p.define)) {
    assert.equal(v.uri, `at://${ACCOUNT}/${COLLECTION}/${k}`, k);
    for (const f of ['cid', 'cover', 'icon', 'publishedAt']) assert.equal(typeof v[f], 'string', `${k} ${f}`);
  }
  assert.ok(p.lexicons && p.account);                                     // the rest of the file kept
});

function server({ password = 'abcd-efgh-ijkl-mnop', sessionDid = ACCOUNT, existing = null, existingKey = RKEY, tile = true } = {}) {
  const repo = new Map();
  if (existing) repo.set(`${COLLECTION}/${existingKey}`, existing);
  if (tile) for (const t of [TB, MB]) repo.set(`ing.dasl.masl/${t.rkeyOfTile}`, { $type: 'ing.dasl.masl' });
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

test('publishing: two pictures uploaded, one record at thunderbird-blocks, read back, published.json gains "define" by key', async () => {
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
  assert.deepEqual(saved.define, { [RKEY]: { uri: `at://${ACCOUNT}/${COLLECTION}/${RKEY}`, cid: 'bafyreidefine', cover: 'bafkreiblob1', icon: 'bafkreiblob2', publishedAt: '2026-12-02T12:00:00.000Z' } });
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

test('--tile mandala: its own pictures, key mandala-blocks, created fresh; Thunderbird\'s entry kept beside it (old shape moved)', async () => {
  const s = server({ existing: { $type: COLLECTION, name: 'Thunderbird Blocks', createdAt: '2026-12-10T07:29:22.000Z' } });
  const tbEntry = { uri: `at://${ACCOUNT}/${COLLECTION}/thunderbird-blocks`, cid: 'c', cover: 'v', icon: 'i', publishedAt: 'p' };
  let saved = null; const lines = [];
  const r = await runPublish({ tile: 'mandala', fetchImpl: s.fetchImpl, log: (l) => lines.push(l), env, readPublished: () => ({ ...PUBLISHED, define: tbEntry }),
    writePublished: (o) => { saved = o; }, ask: async () => 'y', askHidden: () => '', now: () => '2026-12-11T22:00:00.000Z' });
  assert.equal(r.changed, true);
  const ups = s.calls.filter((c) => c.path.endsWith('uploadBlob'));
  assert.deepEqual(ups.map((c) => c.body.length), [readFileSync(MB.coverFile).length, readFileSync(MB.iconFile).length]);
  const put = s.calls.find((c) => c.path.endsWith('putRecord'));
  assert.equal(put.body.rkey, 'mandala-blocks');
  assert.equal(put.body.swapRecord, undefined);                          // Thunderbird's record isn't touched
  const rec = s.repo.get(`${COLLECTION}/mandala-blocks`);
  assert.equal(rec.name, 'Mandala Blocks'); assert.equal(rec.createdAt, '2026-12-11T22:00:00.000Z');
  assert.equal(s.repo.get(`${COLLECTION}/thunderbird-blocks`).createdAt, '2026-12-10T07:29:22.000Z');
  assert.deepEqual(Object.keys(saved.define), ['thunderbird-blocks', 'mandala-blocks']);
  assert.deepEqual(saved.define['thunderbird-blocks'], tbEntry);
  assert.equal(saved.define['mandala-blocks'].uri, `at://${ACCOUNT}/${COLLECTION}/mandala-blocks`);
  assert.ok(lines.includes('  the catalogue: https://atmosphere.games/pyxorium.com/mandala-blocks'));
  assert.ok(!lines.some((l) => l.includes('atmosphere.games/thunderbird.cafe/')));
});

test('a wrong-sized picture stops before anything is asked or sent', async () => {
  const s = server();
  const small = readFileSync(TB.iconFile);
  await assert.rejects(runPublish({ tile: 'mandala', fetchImpl: s.fetchImpl, log: quiet, env, readCover: () => small,
    ask: () => assert.fail(), askHidden: () => assert.fail() }), /card-mandala\\card\.png is 256 x 256, not 1280 x 720/);
  assert.equal(s.calls.length, 0);
});
