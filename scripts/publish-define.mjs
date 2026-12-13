// Publishes a blocks tile's listing for ATmosphere Games: one games.atmosphere.define record in thunderbird.cafe's
// repo, naming the tile in webtileUri (the lexicon: https://tangled.org/atmosphere.games/lexicons, docs
// https://atmosphere.games/docs). Copied from Cosmic Junkyard's (pyxorium/cosmic-junkyard-tile, Dec 2 2026);
// Thunderbird Blocks' since Dec 10 2026, Mandala Blocks' too since Dec 11 (the --tile switch).
// Run from C:\thunderbird-cafe\thunderbird-blocks (Node 22, no packages needed):
//
//   node scripts/publish-define.mjs --dry-run                  Thunderbird Blocks: show the record; ask nothing, write nothing
//   node scripts/publish-define.mjs                            Thunderbird Blocks: publish it (or update it in place, same key)
//   node scripts/publish-define.mjs --tile mandala --dry-run   Mandala Blocks, the same way
//   node scripts/publish-define.mjs --tile mandala
//
// Each tile's words, record key, address, pictures and revision date are in TILES below. The pictures are the tile's
// own card and icon (build\card\ or build\card-mandala\: card.png 1280 x 720, icon.png 256 x 256), read where they are.
// releasedAt is the tile's first publish (the time in its record key); updatedAt is its last republish (revisedAt
// below: change it when the tile is republished, then run this again to update the listing in place).
// It takes the app password from $env:BSKY_APP_PASSWORD (or asks, hidden), asks once more before writing, uploads
// the two pictures, writes the record, reads it back to check, and notes it in published.json under "define",
// by record key. The catalogue shows a listing under its developer's handle: https://atmosphere.games/pyxorium.com/<key>.
import readline from 'node:readline';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = resolve(fileURLToPath(new URL('..', import.meta.url)));
export const ACCOUNT = 'did:plc:6vxjigxrqizmbo56gojxico3';     // thunderbird.cafe: publishes the tiles and the listings
export const COLLECTION = 'games.atmosphere.define';
export const DEVELOPER = { name: 'Nathan Cassell', did: 'did:plc:rqbqpaaluty5v47jwciowpik' };   // pyxorium.com
export const DEVELOPER_HANDLE = 'pyxorium.com';                // the catalogue's address uses the developer's handle
export const PUBLISHED_FILE = join(ROOT, 'published.json');
export const DEFAULT_TILE = 'thunderbird';
const WORLD = 'cafe.thunderbird.blocks.world';
const CLASSICUBE = 'Built on ClassiCube by UnknownShadow200 and contributors; an independent project, not affiliated with or endorsed by ClassiCube.';

export const TILES = {
  thunderbird: {
    rkey: 'thunderbird-blocks',
    tile: `at://${ACCOUNT}/ing.dasl.masl/3n3zem5m6qktq`,
    revisedAt: '2026-12-13T18:20:31.490Z',   // version 9 (building together on private worlds), with its PNG card
    cardDir: 'card',
    name: 'Thunderbird Blocks',
    tagline: 'Build block worlds alone or with friends in a Raku room, and keep each world in your own account.',
    description: 'Thunderbird Blocks is a block-building game in a web tile, with its own CC0 art, music and sounds. '
      + 'Start in Soria Moria, or generate a fresh world, and build. '
      + 'In Raku, each world you save becomes a record in your own account, after you say yes; '
      + 'others can open it and save a credited copy where its license allows. '
      + 'Doorways of portal panes link your worlds to each other and to other web tiles. '
      + 'In a Raku room, up to six people build one world together, and each person saves only to their own account. '
      + CLASSICUBE,
    tags: ['sandbox', 'building', 'multiplayer', 'webtile', 'blocks', 'creative'],
    worldsPurpose: 'Each world you build and save is a record in your own account; others can open it, and save a credited copy where its license allows.',
  },
  mandala: {
    rkey: 'mandala-blocks',
    tile: `at://${ACCOUNT}/ing.dasl.masl/3n47l4ie3ksmy`,
    revisedAt: '2026-12-13T19:14:21.060Z',   // version 4 (building together on private worlds), with its PNG card
    cardDir: 'card-mandala',
    name: 'Mandala Blocks',
    tagline: 'Roll a symmetric block world from a recipe, see it from above, then walk in and build, alone or with friends in a Raku room.',
    description: 'Mandala Blocks is a calm block-building game in a web tile, with its own CC0 Mandala pack beside the Storybook and Winter packs, and CC0 music and sounds. '
      + 'Each world is rolled from a recipe (a family of shapes, a number of points, a palette and a seed), symmetric around a centre, '
      + 'and you see it from above before you walk in. '
      + 'In Raku, each world you save becomes a record in your own account, after you say yes, and keeps the recipe it was rolled from; '
      + 'others can open it and save a credited copy where its license allows. '
      + 'Doorways of portal panes link your worlds to each other and to other block worlds. '
      + 'In a Raku room, up to six people build one world together, and each person saves only to their own account. '
      + CLASSICUBE,
    tags: ['sandbox', 'building', 'multiplayer', 'webtile', 'blocks', 'creative', 'procedural'],
    worldsPurpose: 'Each world you build and save is a record in your own account; others can open it, and save a credited copy where its license allows, and each keeps the recipe it was rolled from.',
  },
};

/** One tile's settings with the paths and links worked out; throws for a name not in TILES. */
export function tileConfig(name = DEFAULT_TILE) {
  const t = TILES[name];
  if (!t) throw new Error(`No tile called "${name}"; the tiles are: ${Object.keys(TILES).join(', ')}.`);
  return {
    ...t,
    id: name,
    rkeyOfTile: t.tile.split('/').pop(),
    playUrl: 'https://raku.lexicographer.space/#t=' + encodeURIComponent(t.tile) + '&a=0',
    coverFile: join(ROOT, 'build', t.cardDir, 'card.png'),
    iconFile: join(ROOT, 'build', t.cardDir, 'icon.png'),
    coverName: `build\\${t.cardDir}\\card.png`,
    iconName: `build\\${t.cardDir}\\icon.png`,
    catalogUrl: `https://atmosphere.games/${DEVELOPER_HANDLE}/${t.rkey}`,
  };
}

/** The tile named by --tile (--tile mandala or --tile=mandala); Thunderbird Blocks without it. */
export function tileFromArgs(args) {
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--tile') { if (!args[i + 1] || args[i + 1].startsWith('--')) throw new Error('--tile needs a name, e.g. --tile mandala.'); return args[i + 1]; }
    if (args[i].startsWith('--tile=')) return args[i].slice(7);
  }
  return DEFAULT_TILE;
}

/** The time a TID record key was made (its first 53 bits are microseconds since 1970). */
export function tidTime(rkey) {
  const ALPHA = '234567abcdefghijklmnopqrstuvwxyz';
  if (!/^[2-7a-z]{13}$/.test(rkey)) throw new Error(`${rkey} isn't a TID.`);
  let n = 0n;
  for (const c of rkey) n = n * 32n + BigInt(ALPHA.indexOf(c));
  return new Date(Number((n >> 10n) / 1000n)).toISOString();
}

/** A PNG's width and height, from its header; throws if it isn't a PNG. */
export function pngSize(bytes) {
  const sig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (bytes.length < 24 || sig.some((b, i) => bytes[i] !== b)) throw new Error('not a PNG');
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  return { width: v.getUint32(16), height: v.getUint32(20) };
}

/** Checks a picture against what the listing needs (the lexicon's limits, and the sizes chosen). */
export function checkPicture(bytes, { name, width, height, maxSize }) {
  const s = pngSize(bytes);
  if (s.width !== width || s.height !== height) throw new Error(`${name} is ${s.width} x ${s.height}, not ${width} x ${height}.`);
  if (bytes.length > maxSize) throw new Error(`${name} is ${bytes.length} bytes, over the lexicon's ${maxSize}.`);
  return s;
}

/** A tile's listing. cover and icon are blob objects (from uploadBlob), or placeholders for a dry run. */
export function buildRecord({ tile = DEFAULT_TILE, cover, icon, releasedAt, updatedAt, createdAt }) {
  const t = tileConfig(tile);
  return {
    $type: COLLECTION,
    name: t.name,
    tagline: t.tagline,
    description: t.description,
    url: t.playUrl,
    webtileUri: t.tile,
    publisher: `at://${ACCOUNT}`,
    category: 'browser',
    tags: [...t.tags],
    cover,
    icon,
    developer: { ...DEVELOPER },
    status: 'live',
    releasedAt,
    uses: [
      { role: 'other', nsid: WORLD, rkey: 'any', label: 'Saved worlds', purpose: t.worldsPurpose },
    ],
    createdAt,
    updatedAt,
  };
}

/** published.json's "define", keyed by record key. A single entry in the shape before Dec 11 is moved under its own key. */
export function defineByKey(define) {
  if (!define || typeof define !== 'object') return {};
  if (typeof define.uri === 'string') return { [define.uri.split('/').pop()]: define };
  return { ...define };
}

async function getJson(fetchImpl, url, init) {
  const res = await fetchImpl(url, init);
  const text = await res.text();
  let body = null;
  try { body = text ? JSON.parse(text) : null; } catch { body = null; }
  if (!res.ok) {
    const err = new Error((body && (body.message || body.error)) || `Request failed (${res.status})`);
    err.status = res.status; err.error = body && body.error;
    throw err;
  }
  return body;
}
async function getRecordOrNull(fetchImpl, pds, collection, rkey) {
  try {
    return await getJson(fetchImpl, `${pds}/xrpc/com.atproto.repo.getRecord?repo=${encodeURIComponent(ACCOUNT)}&collection=${collection}&rkey=${encodeURIComponent(rkey)}`);
  } catch (err) {
    if (err.error === 'RecordNotFound' || err.status === 404) return null;
    throw err;
  }
}
const canon = (v) => (Array.isArray(v) ? v.map(canon) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, canon(v[k])])) : v);
const same = (a, b) => JSON.stringify(canon(a)) === JSON.stringify(canon(b));

export async function runPublish({ tile = DEFAULT_TILE, fetchImpl = fetch, ask, askHidden, log = console.log, dryRun = false, env = process.env,
  readPublished = () => (existsSync(PUBLISHED_FILE) ? JSON.parse(readFileSync(PUBLISHED_FILE, 'utf8')) : {}),
  writePublished = (o) => writeFileSync(PUBLISHED_FILE, JSON.stringify(o, null, 2) + '\n'),
  readCover, readIcon,
  now = () => new Date().toISOString() } = {}) {
  const t = tileConfig(tile);
  const coverBytes = new Uint8Array((readCover || (() => readFileSync(t.coverFile)))());
  const iconBytes = new Uint8Array((readIcon || (() => readFileSync(t.iconFile)))());
  checkPicture(coverBytes, { name: t.coverName, width: 1280, height: 720, maxSize: 4000000 });
  checkPicture(iconBytes, { name: t.iconName, width: 256, height: 256, maxSize: 512000 });

  const published = readPublished() || {};
  const updatedAt = t.revisedAt;
  const releasedAt = tidTime(t.rkeyOfTile);

  const doc = await getJson(fetchImpl, `https://plc.directory/${ACCOUNT}`);
  const svc = (doc.service || []).find((s) => s.type === 'AtprotoPersonalDataServer' || String(s.id).endsWith('#atproto_pds'));
  if (!svc) throw new Error("Could not find thunderbird.cafe's server.");
  const pds = String(svc.serviceEndpoint).replace(/\/+$/, '');
  const aka = (doc.alsoKnownAs || []).find((a) => a.startsWith('at://'));
  const handle = aka ? aka.slice(5) : ACCOUNT;

  const tileRecord = await getRecordOrNull(fetchImpl, pds, 'ing.dasl.masl', t.rkeyOfTile);
  if (!tileRecord) throw new Error(`The tile ${t.tile} wasn't found; nothing was published.`);
  const existing = await getRecordOrNull(fetchImpl, pds, COLLECTION, t.rkey);
  const createdAt = (existing && existing.value && existing.value.createdAt) || now();

  const place = (name, bytes) => ({ $type: 'blob', ref: { $link: `(uploaded on publish: ${name})` }, mimeType: 'image/png', size: bytes.length });
  const preview = buildRecord({ tile, cover: place('card.png', coverBytes), icon: place('icon.png', iconBytes), releasedAt, updatedAt, createdAt });

  log(`\n${t.name}: the listing at ${COLLECTION}/${t.rkey}`);
  log(`Account: @${handle} (${ACCOUNT}), server ${pds}`);
  log(`The tile: ${t.tile} (found)`);
  log(`\nThis will ${existing ? 'update' : 'create'} ${COLLECTION}/${t.rkey}${existing ? ' in place (same key)' : ''}:\n`);
  log(JSON.stringify(preview, null, 2));
  log(`\nPictures: ${t.coverName} (1280 x 720, ${coverBytes.length} bytes), ${t.iconName} (256 x 256, ${iconBytes.length} bytes).`);
  log('It is public. Nothing else in the account is touched.');
  if (dryRun) { log('\nDry run: nothing was written.'); return { changed: false, record: preview, existing: !!existing }; }

  let password = (env.BSKY_APP_PASSWORD || '').trim();
  if (password) log(`\nUsing the app password in $env:BSKY_APP_PASSWORD (${password.length} characters).`);
  else password = await askHidden(`\nApp password for @${handle} (hidden): `);
  if (!password) throw new Error('No app password given; nothing was published.');
  const session = await getJson(fetchImpl, `${pds}/xrpc/com.atproto.server.createSession`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ identifier: ACCOUNT, password }),
  });
  if (session.did !== ACCOUNT) throw new Error('That app password belongs to a different account; nothing was published.');
  const ok = (await ask(`Publish ${t.name}'s listing now? [y/N] `)).trim().toLowerCase();
  if (ok !== 'y' && ok !== 'yes') { log('Stopped; nothing was published.'); return { changed: false, record: preview }; }

  const auth = { Authorization: `Bearer ${session.accessJwt}` };
  const upload = async (bytes) => (await getJson(fetchImpl, `${pds}/xrpc/com.atproto.repo.uploadBlob`, {
    method: 'POST', headers: { 'Content-Type': 'image/png', ...auth }, body: bytes,
  })).blob;
  log('\nUploading the cover and the icon…');
  const cover = await upload(coverBytes);
  const icon = await upload(iconBytes);
  const record = buildRecord({ tile, cover, icon, releasedAt, updatedAt, createdAt });

  log(`Writing ${COLLECTION}/${t.rkey}…`);
  const body = { repo: ACCOUNT, collection: COLLECTION, rkey: t.rkey, record };
  if (existing && existing.cid) body.swapRecord = existing.cid;
  const put = await getJson(fetchImpl, `${pds}/xrpc/com.atproto.repo.putRecord`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', ...auth }, body: JSON.stringify(body),
  });
  const back = await getRecordOrNull(fetchImpl, pds, COLLECTION, t.rkey);
  if (!back || !same(back.value, record)) throw new Error(`${COLLECTION}/${t.rkey} didn't read back as written.`);

  const define = defineByKey(published.define);
  define[t.rkey] = { uri: put.uri, cid: put.cid, cover: cover.ref.$link, icon: icon.ref.$link, publishedAt: now() };
  writePublished({ ...published, define });
  log(`  done: ${put.uri}`);
  log(`  look: https://pdsls.dev/${put.uri}`);
  log(`  the catalogue: ${t.catalogUrl}`);
  log('\nPublished, and read back to check. Commit published.json.');
  log('Delete this app password once you are done with it (Bluesky: Settings > Privacy and security > App passwords).');
  return { changed: true, record, uri: put.uri };
}

function makeAsk() {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout, terminal: true });
  let muted = false;
  const write = rl._writeToOutput.bind(rl);
  rl._writeToOutput = (s) => { if (!muted || s.includes('\n')) write(muted ? '\n' : s); };
  const ask = (q) => new Promise((r) => rl.question(q, r));
  const askHidden = (q) => new Promise((r) => { process.stdout.write(q); muted = true; rl.question('', (a) => { muted = false; r(a.trim()); }); });
  return { ask, askHidden, close: () => rl.close() };
}

if (process.argv[1] && resolve(process.argv[1]).toLowerCase() === fileURLToPath(import.meta.url).toLowerCase()) {
  const args = process.argv.slice(2);
  let io = null;
  Promise.resolve()
    .then(() => { const tile = tileFromArgs(args); tileConfig(tile); io = makeAsk(); return runPublish({ tile, ask: io.ask, askHidden: io.askHidden, dryRun: args.includes('--dry-run') }); })
    .catch((err) => { console.error(`\n${err.message}`); process.exitCode = 1; })
    .finally(() => io && io.close());
}
