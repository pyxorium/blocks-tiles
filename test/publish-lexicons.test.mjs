// The world lexicon and its publish script (claude/classicube-round7-notes.md, W8, W9), against a stand-in account server. After video-tracks' test.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { runPublish, readLexicons, ACCOUNT, SCHEMA, PUBLISHED_FILE, TXT } from '../scripts/publish-lexicons.mjs';

const PDS = 'https://fibercap.us-west.host.bsky.network';
const ID = 'cafe.thunderbird.blocks.world';
// Private worlds (claude/blocks-private-worlds-notes.md, PW1 to PW9; stage 1, Dec 2026): two space types and the two
// records of the list space, published before Raku's grown permission set (cafe.thunderbird.authRaku).
const WORLD_SPACE = 'cafe.thunderbird.blocks.privateWorld';
const INDEX_SPACE = 'cafe.thunderbird.blocks.worldIndex';
const WORLD_REF = 'cafe.thunderbird.blocks.worldRef';
const SHARED_REF = 'cafe.thunderbird.blocks.sharedWorldRef';
const IDS = [WORLD_SPACE, SHARED_REF, ID, INDEX_SPACE, WORLD_REF];   // sorted by file name, the order they're published in
const lex = (id) => readLexicons().find((l) => l.id === id);

test('the lexicons: the world, and since private worlds the two space types and the list\'s two records, from thunderbird.cafe', () => {
  assert.deepEqual(readLexicons().map((l) => l.id), IDS);
  assert.equal(TXT, '_lexicon.blocks');
  assert.equal(ACCOUNT, 'did:plc:6vxjigxrqizmbo56gojxico3');
});

test('the lexicon: W8 (claude/classicube-round7-notes.md)', () => {
  const l = lex(ID);
  const m = l.defs.main;
  assert.equal(m.type, 'record');
  assert.equal(m.key, 'tid');
  assert.deepEqual(m.record.required, ['title', 'world', 'size', 'contentRights', 'createdAt']);
  const p = m.record.properties;
  assert.deepEqual(Object.keys(p).sort(), ['basedOn', 'contentRights', 'createdAt', 'gateways', 'home', 'lastGateway', 'pack', 'poster', 'recipe', 'size', 'tile', 'title', 'updatedAt', 'world']);
  assert.deepEqual([p.title.minLength, p.title.maxGraphemes], [1, 100], 'a title of up to 100 characters');
  // the .cw file as it is, up to 5 MB; application/gzip is what Bluesky's PDS stores it as (it sniffs uploads)
  assert.equal(p.world.type, 'blob');
  assert.deepEqual(p.world.accept, ['application/gzip', 'application/octet-stream']);
  assert.equal(p.world.maxSize, 5000000);
  assert.deepEqual(p.poster, { type: 'ref', ref: '#poster' });
  assert.deepEqual(l.defs.poster.required, ['image', 'aspectRatio']);
  assert.ok(l.defs.poster.properties.image.accept.includes('image/jpeg'));
  assert.ok(l.defs.poster.properties.alt, 'an optional alt');
  assert.deepEqual(l.defs.aspectRatio.required, ['width', 'height']);
  assert.deepEqual(l.defs.size.required, ['x', 'y', 'z']);
  for (const k of ['x', 'y', 'z']) assert.deepEqual([l.defs.size.properties[k].type, l.defs.size.properties[k].minimum], ['integer', 1]);
  for (const k of ['basedOn', 'tile']) assert.equal(p[k].ref, 'com.atproto.repo.strongRef', k);
  for (const k of ['createdAt', 'updatedAt']) assert.equal(p[k].format, 'datetime', k);
  // the licence: Streamplace's values exactly as cafe.thunderbird.video.track has them, and required here
  const cr = l.defs.contentRights;
  assert.deepEqual(Object.keys(cr.properties).sort(), ['copyrightNotice', 'copyrightYear', 'creator', 'creditLine', 'license']);
  assert.deepEqual(cr.required, ['license']);
  assert.deepEqual(cr.properties.license.knownValues, ['all-rights-reserved', 'cc0_1__0', 'cc-by_4__0', 'cc-by-sa_4__0', 'cc-by-nc_4__0', 'cc-by-nc-sa_4__0', 'cc-by-nd_4__0', 'cc-by-nc-nd_4__0']
    .map((t) => `place.stream.metadata.contentRights#${t}`), "Streamplace's license values, word for word");
  // every ref points at a def that exists
  const refs = JSON.stringify(l).match(/"ref":"#[a-zA-Z]+"/g).map((r) => r.slice(8, -1));
  for (const r of refs) assert.ok(l.defs[r], r);
});

test("the world's pack (round 8, claude/classicube-round8-notes.md, Open: DECIDED): one optional field, an open union", () => {
  const l = lex(ID);
  const pack = l.defs.main.record.properties.pack;
  assert.ok(!l.defs.main.record.required.includes('pack'), 'optional: worlds saved before round 8 stay valid');
  assert.equal(pack.type, 'union');
  assert.deepEqual(pack.refs, ['#builtInPack'], 'one member for now; a strongRef to a pack record joins later');
  assert.notEqual(pack.closed, true, 'open, so a later member can be added');
  for (const r of pack.refs) assert.ok(l.defs[r.slice(1)], r);
  const b = l.defs.builtInPack;
  assert.equal(b.type, 'object');
  assert.deepEqual(b.required, ['name']);
  assert.deepEqual(Object.keys(b.properties), ['name']);
  assert.equal(b.properties.name.type, 'string');
  assert.deepEqual(b.properties.name.knownValues, ['storybook', 'winter', 'mandala', ...['dango', 'lavender', 'mint', 'peach', 'sky', 'butter', 'rose', 'ink'].map((c) => `dango-${c}`)],
    "the tiles' names (pack-chosen, world-saved); mandala: Mandala Blocks' pack (claude/mandala-blocks-notes.md, S4-2); dango-…: Dango Blocks' eight colours (claude/dango-blocks-plan.md, DG42)");
  assert.equal(b.properties.name.enum, undefined, 'knownValues, not a closed list');
});

test("the world's gateways (round 9, claude/classicube-round9-notes.md, G2): optional, at most 64, named, with a box and a kind", () => {
  const l = lex(ID);
  const rec = l.defs.main.record;
  for (const k of ['gateways', 'lastGateway']) assert.ok(!rec.required.includes(k), `${k} optional: worlds saved before round 9 stay valid`);
  const g = rec.properties.gateways;
  assert.equal(g.type, 'array');
  assert.equal(g.maxLength, 64, 'the tile reports at most 64 (owner, Dec 8)');
  assert.deepEqual(g.items, { type: 'ref', ref: '#gateway' });
  assert.deepEqual([rec.properties.lastGateway.type, rec.properties.lastGateway.minimum], ['integer', 0], 'the highest number given, so a name is never reused');
  const gw = l.defs.gateway;
  assert.deepEqual(gw.required, ['id', 'box', 'axis']);
  assert.deepEqual(Object.keys(gw.properties), ['id', 'box', 'axis', 'label']);
  assert.equal(gw.properties.id.maxLength, 32);
  assert.deepEqual(gw.properties.box, { type: 'ref', ref: '#box' });
  assert.deepEqual(gw.properties.axis.knownValues, ['ns', 'we'], "the tile's two kinds of pane");
  assert.equal(gw.properties.label.maxGraphemes, 100);
  const box = l.defs.box;
  assert.deepEqual(box.required, ['min', 'max']);
  for (const k of ['min', 'max']) {
    const c = box.properties[k];
    assert.deepEqual([c.type, c.minLength, c.maxLength, c.items.type, c.items.minimum, c.items.maximum], ['array', 3, 3, 'integer', 0, 32767], k);
  }
});

test("the world's recipe (Mandala Blocks stage 4, claude/mandala-blocks-notes.md, S4-1): optional, generic, the generator's own choices", () => {
  const l = lex(ID);
  const rec = l.defs.main.record;
  assert.ok(!rec.required.includes('recipe'), 'optional: every world saved so far stays valid');
  assert.deepEqual([rec.properties.recipe.type, rec.properties.recipe.ref], ['ref', '#recipe']);
  const r = l.defs.recipe;
  assert.equal(r.type, 'object');
  assert.deepEqual(r.required, ['generator', 'version'], 'a recipe always names its generator and version');
  assert.deepEqual(Object.keys(r.properties), ['generator', 'version', 'seed', 'choices']);
  const g = r.properties.generator;
  assert.deepEqual([g.type, g.minLength, g.maxLength], ['string', 1, 64]);
  assert.deepEqual(g.knownValues, ['mandala', 'dango'], 'knownValues: other generators may come');
  assert.equal(g.enum, undefined, 'knownValues, not a closed list');
  const v = r.properties.version;
  assert.deepEqual([v.type, v.minimum], ['integer', 1], "the generator's version");
  const seed = r.properties.seed;
  assert.deepEqual([seed.type, seed.minimum, seed.maximum], ['integer', 0, 2147483647], "the tile's seeds: 0 to 2147483647");
  assert.equal(r.properties.choices.type, 'unknown', 'each generator names its own keys');
  // the starting world's recipe (MB8) fits: every key is a property, every required key present, numbers in range
  const start = { generator: 'mandala', version: 1, seed: 4422, choices: { family: 'rivers', points: 8, palette: 'desert' } };
  for (const k of Object.keys(start)) assert.ok(r.properties[k], k);
  for (const k of r.required) assert.ok(k in start, k);
  assert.ok(start.seed >= seed.minimum && start.seed <= seed.maximum);
});

test('the private-world space (PW1, PW5, PW8): one per world, keyed by a TID, holding the world, its signposts and a tile', () => {
  const l = lex(WORLD_SPACE);
  const m = l.defs.main;
  assert.equal(m.type, 'space');
  assert.equal(m.key, 'tid', 'one space per world (PW2)');
  assert.equal(m.title, 'Private block world', 'what the sign-in screen shows');
  assert.ok(m.title.length <= 64);
  assert.deepEqual(m.collections, [ID, 'cafe.thunderbird.way.signpost', 'ing.dasl.masl']);
  assert.deepEqual(Object.keys(m).sort(), ['collections', 'description', 'key', 'title', 'type'], "a space type's fields only (the policy is chosen when Raku makes the space)");
  assert.ok(/Private, not secret/.test(l.description), "PW7's line");
});

test("the list space (PW2, PW9): one per account, key self, holding your worlds' entries and the ones shared with you", () => {
  const m = lex(INDEX_SPACE).defs.main;
  assert.equal(m.type, 'space');
  assert.equal(m.key, 'literal:self');
  assert.ok(m.title && m.title.length <= 64);
  assert.deepEqual(m.collections, [WORLD_REF, SHARED_REF]);
});

test("the pet's home (Dango Blocks stage 4, claude/dango-blocks-plan.md, DG18): one optional yes or no, on the world and on its private list entry", () => {
  for (const id of [ID, WORLD_REF]) {
    const rec = lex(id).defs.main.record;
    assert.equal(rec.properties.home.type, 'boolean', id);
    assert.ok(!rec.required.includes('home'), `${id}: worlds saved so far stay valid`);
  }
});

test("a world's entry in your list (worldRef): the world's address, a copy of its title, picture and tile", () => {
  const l = lex(WORLD_REF);
  const m = l.defs.main;
  assert.deepEqual([m.type, m.key], ['record', 'tid'], "its key the world's space key");
  assert.deepEqual(m.record.required, ['world', 'title', 'createdAt']);
  const p = m.record.properties;
  assert.deepEqual(Object.keys(p), ['world', 'title', 'poster', 'tile', 'home', 'createdAt', 'updatedAt']);
  assert.deepEqual([p.world.type, p.world.format], ['string', 'at-uri'], 'an at:space/… address');
  const w = lex(ID).defs.main.record.properties;
  assert.deepEqual([p.title.minLength, p.title.maxLength, p.title.maxGraphemes], [w.title.minLength, w.title.maxLength, w.title.maxGraphemes], "the world record's title limits");
  assert.equal(p.poster.ref, `${ID}#poster`, "the world's own picture def");
  assert.ok(lex(ID).defs.poster, 'which exists');
  assert.equal(p.tile.ref, 'com.atproto.repo.strongRef');
  for (const k of ['createdAt', 'updatedAt']) assert.equal(p[k].format, 'datetime', k);
});

test("a shared world's entry (sharedWorldRef, PW9): the address the Copy link carried, who shared it, when first opened", () => {
  const m = lex(SHARED_REF).defs.main;
  assert.deepEqual([m.type, m.key], ['record', 'tid']);
  assert.deepEqual(m.record.required, ['world', 'sharedBy', 'firstOpenedAt']);
  const p = m.record.properties;
  assert.deepEqual(Object.keys(p), ['world', 'sharedBy', 'title', 'firstOpenedAt', 'lastOpenedAt']);
  assert.equal(p.world.format, 'at-uri');
  assert.equal(p.sharedBy.format, 'did', 'the authority: DIDs only in space addresses');
  assert.equal(p.poster, undefined, "no picture: a blob from someone else's account can't be named here");
  for (const k of ['firstOpenedAt', 'lastOpenedAt']) assert.equal(p[k].format, 'datetime', k);
});

test("an at:space/… address fits the entries' world field, and every collection a space declares is a lexicon here or a known one", () => {
  const did = 'did:plc:rqbqpaaluty5v47jwciowpik';
  const addr = `at:space/${did}/${WORLD_SPACE}/3n4cxyzabcd22/${did}/${ID}/3n4cxyzabcd22`;
  // the shape stage 0 (d) found (atproto.com/specs/space): authority, space type, space key, author, collection, record key
  assert.match(addr, /^at:space\/did:[a-z]+:[^/]+\/[a-zA-Z.]+\/[A-Za-z0-9._:~-]+\/did:[a-z]+:[^/]+\/[a-zA-Z.]+\/[A-Za-z0-9._:~-]+$/);
  const known = new Set([...IDS, 'cafe.thunderbird.way.signpost', 'ing.dasl.masl']);
  for (const id of [WORLD_SPACE, INDEX_SPACE]) for (const c of lex(id).defs.main.collections) assert.ok(known.has(c), `${id}: ${c}`);
});

test('a lexicon outside the blocks family is refused', () => {
  const dir = mkdtempSync(join(tmpdir(), 'lex-'));
  writeFileSync(join(dir, 'cafe.thunderbird.audio.track.json'), JSON.stringify({ lexicon: 1, id: 'cafe.thunderbird.audio.track', defs: { main: {} } }));
  assert.throws(() => readLexicons(dir), /isn't in the cafe.thunderbird.blocks family \(the _lexicon.blocks TXT record/);
});

function server({ password = 'abcd-efgh-ijkl-mnop', sessionDid = ACCOUNT, mangle = false } = {}) {
  const repo = new Map();
  const calls = [];
  const json = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
  const fetchImpl = async (url, init = {}) => {
    const u = new URL(url);
    calls.push({ path: u.pathname, method: init.method || 'GET', body: init.body ? JSON.parse(init.body) : null, auth: init.headers?.Authorization });
    if (u.host === 'plc.directory') return json({ id: ACCOUNT, alsoKnownAs: ['at://thunderbird.cafe'], service: [{ id: '#atproto_pds', type: 'AtprotoPersonalDataServer', serviceEndpoint: PDS }] });
    if (u.pathname.endsWith('createSession')) {
      const b = JSON.parse(init.body);
      if (b.password !== password) return json({ error: 'AuthenticationRequired', message: 'Invalid identifier or password' }, 401);
      return json({ did: sessionDid, accessJwt: 'jwt' });
    }
    if (u.pathname.endsWith('putRecord')) {
      const b = JSON.parse(init.body);
      repo.set(`${b.collection}/${b.rkey}`, mangle ? { ...b.record, defs: {} } : b.record);
      return json({ uri: `at://${b.repo}/${b.collection}/${b.rkey}`, cid: 'bafyreilexicon' });
    }
    if (u.pathname.endsWith('getRecord')) {
      const v = repo.get(`${u.searchParams.get('collection')}/${u.searchParams.get('rkey')}`);
      if (!v) return json({ error: 'RecordNotFound' }, 400);
      // keys in another order, as a server may hand them back
      return json({ uri: 'x', cid: 'bafyreilexicon', value: Object.fromEntries(Object.entries(v).reverse()) });
    }
    return json({ error: 'NotFound' }, 404);
  };
  return { fetchImpl, calls, repo };
}
const quiet = () => {};

test('a dry run shows what would be published and writes nothing', async () => {
  const s = server();
  let wrote = false;
  const r = await runPublish({ fetchImpl: s.fetchImpl, log: quiet, dryRun: true, env: {}, readPublished: () => ({}), writePublished: () => { wrote = true; },
    ask: () => assert.fail('no questions in a dry run'), askHidden: () => assert.fail('no password in a dry run') });
  assert.deepEqual(r.due, IDS);
  assert.equal(wrote, false);
  assert.ok(!s.calls.some((c) => c.method === 'POST'));
});

test('publishing: the password from $env:BSKY_APP_PASSWORD, one record keyed by the NSID, read back, published.json written', async () => {
  const s = server();
  let saved = null;
  const lines = [];
  const r = await runPublish({ fetchImpl: s.fetchImpl, log: (l) => lines.push(l), env: { BSKY_APP_PASSWORD: 'abcd-efgh-ijkl-mnop' }, readPublished: () => ({}),
    writePublished: (o) => { saved = o; }, ask: async () => 'y', askHidden: () => assert.fail('the password came from the environment'), now: () => '2026-11-28T12:00:00.000Z' });
  assert.equal(r.changed, true);
  const puts = s.calls.filter((c) => c.path.endsWith('putRecord'));
  assert.deepEqual(puts.map((c) => c.body.rkey), IDS, 'each lexicon once, keyed by its NSID');
  const put = puts.find((c) => c.body.rkey === ID);
  assert.equal(put.body.rkey, ID);
  assert.equal(put.body.collection, SCHEMA);
  assert.equal(put.body.repo, ACCOUNT);
  assert.equal(put.body.record.$type, SCHEMA);
  assert.equal(put.auth, 'Bearer jwt');
  const entry = saved.lexicons[ID];
  assert.equal(entry.uri, `at://${ACCOUNT}/${SCHEMA}/${ID}`);
  assert.equal(entry.text, JSON.stringify(lex(ID)));
  assert.ok(lines.some((l) => l.includes('_lexicon.blocks')), 'it reminds about the TXT record');

  // again, unchanged: nothing to do, no password asked
  const r2 = await runPublish({ fetchImpl: server().fetchImpl, log: quiet, env: {}, readPublished: () => saved, writePublished: () => assert.fail('nothing to write'),
    ask: () => assert.fail('nothing to ask'), askHidden: () => assert.fail('nothing to ask') });
  assert.equal(r2.changed, false);
  // a changed text is published again
  const old = { lexicons: { ...saved.lexicons, [ID]: { ...entry, text: '{"old":1}' } } };
  const r3 = await runPublish({ fetchImpl: server().fetchImpl, log: quiet, dryRun: true, env: {}, readPublished: () => old, ask: quiet, askHidden: quiet });
  assert.deepEqual(r3.due, [ID]);
});

// Before the first publish there is no published.json; once the owner publishes and commits it, it must match.
test('the committed published.json (once there is one) matches the lexicons on disk: nothing due', async (t) => {
  if (!existsSync(PUBLISHED_FILE)) { t.skip('not published yet: no published.json'); return; }
  const committed = JSON.parse(readFileSync(PUBLISHED_FILE, 'utf8'));
  const r = await runPublish({ fetchImpl: server().fetchImpl, log: quiet, dryRun: true, env: {}, readPublished: () => committed, ask: quiet, askHidden: quiet });
  assert.deepEqual(r.due, [], 'a lexicon changed or was added since it was last published: publish it, then commit published.json');
});

test('the password asked for (hidden) when the environment has none; "no" stops before writing', async () => {
  const s = server();
  let asked = 0;
  const r = await runPublish({ fetchImpl: s.fetchImpl, log: quiet, env: {}, readPublished: () => ({}), writePublished: () => assert.fail('stopped'),
    askHidden: async () => { asked++; return 'abcd-efgh-ijkl-mnop'; }, ask: async () => 'n' });
  assert.equal(asked, 1);
  assert.equal(r.changed, false);
  assert.ok(!s.calls.some((c) => c.path.endsWith('putRecord')));
});

test("another account's app password, or a record that doesn't read back, stops it", async () => {
  await assert.rejects(runPublish({ fetchImpl: server({ sessionDid: 'did:plc:rqbqpaaluty5v47jwciowpik' }).fetchImpl, log: quiet, env: { BSKY_APP_PASSWORD: 'abcd-efgh-ijkl-mnop' },
    readPublished: () => ({}), writePublished: () => {}, ask: async () => 'y', askHidden: quiet }), /different account/);
  await assert.rejects(runPublish({ fetchImpl: server({ mangle: true }).fetchImpl, log: quiet, env: { BSKY_APP_PASSWORD: 'abcd-efgh-ijkl-mnop' },
    readPublished: () => ({}), writePublished: () => {}, ask: async () => 'y', askHidden: quiet }), /didn't read back/);
  await assert.rejects(runPublish({ fetchImpl: server().fetchImpl, log: quiet, env: { BSKY_APP_PASSWORD: 'wrong' },
    readPublished: () => ({}), writePublished: () => {}, ask: async () => 'y', askHidden: quiet }), /Invalid identifier or password/);
});
