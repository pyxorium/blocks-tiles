// Mandala Blocks: the world generator, mandala/mandala.js made a plain script by make_tile.py (each
// "export " taken off; nothing else changed). Sets window.MandalaGen.
(function () {
'use strict';
// Mandala Blocks: the world generator (stage 1, version 1).
//
// One recipe in, one ClassiCube world (.cw) out:
//   roll({ seed: 4417, choices: { family: 'garden', points: 8, palette: 'jade' } })
// The same recipe always gives the same bytes: in Node, Chrome, Safari and on phones. To keep that promise
// everything here is whole-number maths: its own seeded random numbers (Math.imul only), its own cosine table
// (written out below, never Math.cos), its own square root (corrected to the exact whole number), and its own
// gzip (a small deflate, so the file's bytes don't depend on the platform's compressor).
//
// Every world is symmetric around its centre. Each column is folded back into one wedge (the fundamental
// wedge between an arm and the half-way line) and drawn from where it lands there, so every arm is the
// same. 4 and 8 points: turning a quarter and mirroring are exact on the grid; 6 and 12 points are as
// close as the square grid allows (small stair-steps on some edges).
//
// Geometry, gardens and architecture only (MB3): terraces to a central pavilion, a petal garden with
// water channels, a sunken amphitheatre, a star fort, a lotus pond; and Rivers, a vanilla-looking land whose
// plan is symmetric (a mountain, rivers at even angles) while its ground is its own in every wedge.
//
// Blocks: ClassiCube's own (classic and CPE, ids 0 to 65), so a world opens in plain ClassiCube too.
// Coordinates: x east, z south, y up; the block array is [y][z][x], as ClassiCube stores it.

const GENERATOR = 'mandala';
const VERSION = 1;
const SIZE = { x: 256, y: 64, z: 256 };
const W = 256, H = 64, L = 256;
const G = 24;                 // the ground: the first air block above open ground
const RIM = 118;              // the mandala's outer ring (blocks from the centre); plain ground beyond

// ---- block ids (ClassiCube) ----
const B = {
  AIR: 0, STONE: 1, GRASS: 2, DIRT: 3, COBBLE: 4, PLANKS: 5, BEDROCK: 7, WATER: 9 /* still */,
  SAND: 12, GRAVEL: 13, LOG: 17, LEAVES: 18, GLASS: 20,
  RED: 21, ORANGE: 22, YELLOW: 23, LIME: 24, GREEN: 25, TEAL: 26, AQUA: 27, CYAN: 28, BLUE: 29,
  INDIGO: 30, VIOLET: 31, MAGENTA: 32, PINK: 33, BLACK: 34, GRAY: 35, WHITE: 36,
  DANDELION: 37, ROSE: 38, GOLD: 41, IRON: 42, DSLAB: 43, SLAB: 44, BRICK: 45, MOSSY: 48, OBSIDIAN: 49,
  SANDSTONE: 52, SNOW: 53, LIGHT_PINK: 55, FOREST: 56, BROWN: 57, DEEP_BLUE: 58, TURQUOISE: 59,
  ICE: 60, CERAMIC: 61, PILLAR: 63, CRATE: 64, STONE_BRICK: 65,
  FALL: 80,   // Rivers' falling water: defined in the world's own file (see WATERFALL below)
};
const BLOCKS = B;

// ClassiCube's physics makes water spread into any air beside or below it, even still water (on its random
// ticks), so a waterfall of water blocks would flood the mountain. Rivers' falls are a block of the world's
// own instead: water's look (texture 14), swum through like water, but with no physics, so it stays put.
// The definition travels in the .cw file (CPE BlockDefinitions, as ClassiCube writes them), so the world
// opens the same in Mandala Blocks, Thunderbird Blocks and plain ClassiCube.
const WATERFALL = {
  id: B.FALL, name: 'Waterfall', collide: 5 /* water */, speed: 1, textures: [14, 14, 14, 14, 14, 14],
  transmitsLight: 1, walkSound: 0, fullBright: 0, shape: 16, draw: 3 /* translucent */, fog: [10, 5, 5, 51],
};

// ---- palettes: the blocks a world is built from, and its sky, fog, sunlight and shadow ----
// Roles: ground (open land), under (below it), floor and floor2 (paving), path, wall, cap (wall tops),
// trim, accent, accent2, water, hedge, plantA and plantB (flowers; 0 = none), pillar, roof, roof2, finial,
// cover (a thin layer laid over open land and hedges; 0 = none), edge (the plain beyond the map).
const PALETTES = {
  desert: {
    label: 'Desert stone',
    ground: B.SAND, under: B.SANDSTONE, floor: B.SANDSTONE, floor2: B.CERAMIC, path: B.STONE_BRICK,
    wall: B.SANDSTONE, cap: B.BRICK, trim: B.ORANGE, accent: B.RED, accent2: B.YELLOW, water: B.WATER,
    hedge: B.LEAVES, plantA: B.DANDELION, plantB: B.ROSE, pillar: B.PILLAR, roof: B.BRICK, roof2: B.ORANGE,
    finial: B.GOLD, cover: 0, edge: B.SAND,
    env: { Sky: '#9cc8e8', Fog: '#f3e2bd', Cloud: '#ffffff', Sunlight: '#fff3dc', Ambient: '#9a8466' },
  },
  jade: {
    label: 'Jade',
    ground: B.GRASS, under: B.DIRT, floor: B.STONE_BRICK, floor2: B.MOSSY, path: B.GRAVEL,
    wall: B.STONE_BRICK, cap: B.TURQUOISE, trim: B.TEAL, accent: B.FOREST, accent2: B.TURQUOISE, water: B.WATER,
    hedge: B.LEAVES, plantA: B.DANDELION, plantB: B.ROSE, pillar: B.PILLAR, roof: B.TEAL, roof2: B.FOREST,
    finial: B.GOLD, cover: 0, edge: B.GRASS,
    env: { Sky: '#9fd4c4', Fog: '#dcefe4', Cloud: '#f4fff9', Sunlight: '#f2fff6', Ambient: '#5d7d70' },
  },
  snow: {
    label: 'Snow',
    ground: B.GRASS, under: B.DIRT, floor: B.CERAMIC, floor2: B.WHITE, path: B.GRAVEL,
    wall: B.STONE_BRICK, cap: B.WHITE, trim: B.AQUA, accent: B.DEEP_BLUE, accent2: B.BLUE, water: B.ICE,
    hedge: B.LEAVES, plantA: 0, plantB: 0, pillar: B.PILLAR, roof: B.DEEP_BLUE, roof2: B.BLUE,
    finial: B.GOLD, cover: B.SNOW, edge: B.WHITE,
    env: { Sky: '#b8cde6', Fog: '#eef3f9', Cloud: '#ffffff', Sunlight: '#ffffff', Ambient: '#8c98ad' },
  },
  sunset: {
    label: 'Sunset',
    ground: B.GRASS, under: B.DIRT, floor: B.SANDSTONE, floor2: B.LIGHT_PINK, path: B.SAND,
    wall: B.BRICK, cap: B.ORANGE, trim: B.PINK, accent: B.MAGENTA, accent2: B.ORANGE, water: B.WATER,
    hedge: B.LEAVES, plantA: B.ROSE, plantB: B.DANDELION, pillar: B.PILLAR, roof: B.RED, roof2: B.ORANGE,
    finial: B.GOLD, cover: 0, edge: B.GRASS,
    env: { Sky: '#e7907a', Fog: '#f7c59a', Cloud: '#ffd9c4', Sunlight: '#ffd6ad', Ambient: '#7c5a72' },
  },
};

// ---- families: their names and the points each allows (MB7). The "New world" screen reads this. ----
const FAMILIES = {
  terraces:     { label: 'Terraces',      points: [4, 6, 8] },
  garden:       { label: 'Petal garden',  points: [6, 8, 12] },
  amphitheatre: { label: 'Amphitheatre',  points: [6, 8, 12] },
  starfort:     { label: 'Star fort',     points: [4, 6, 8] },
  lotus:        { label: 'Lotus pond',    points: [6, 8, 12] },
  rivers:       { label: 'Rivers',        points: [4, 6, 8] },
};

// The table MB6's "New world" screen draws its buttons from.
const CHOICES = {
  generator: GENERATOR, version: VERSION,
  choices: [
    { id: 'family', label: 'Family', options: Object.keys(FAMILIES).map((k) => ({ id: k, label: FAMILIES[k].label })) },
    { id: 'points', label: 'Points', dependsOn: 'family' },
    { id: 'palette', label: 'Palette', options: Object.keys(PALETTES).map((k) => ({ id: k, label: PALETTES[k].label })) },
  ],
};

// ---- whole-number maths ----
// Angles: a full turn is 3072 steps (a quarter 768), so 4, 6, 8 and 12 points all divide it exactly.
const TURN = 3072, QTR = 768;
// cos of 0..768 steps (a quarter turn), times 16384, rounded: written out once, never computed here.
const COS = [
  16384, 16384, 16384, 16384, 16383, 16383, 16383, 16382, 16382, 16381, 16381, 16380, 16379, 16378, 16377, 16376, 16375, 16374, 16373, 16372, 16370, 16369, 16367, 16366,
  16364, 16363, 16361, 16359, 16357, 16355, 16353, 16351, 16349, 16347, 16344, 16342, 16340, 16337, 16335, 16332, 16329, 16326, 16324, 16321, 16318, 16315, 16312, 16308,
  16305, 16302, 16298, 16295, 16291, 16288, 16284, 16280, 16277, 16273, 16269, 16265, 16261, 16257, 16252, 16248, 16244, 16239, 16235, 16230, 16226, 16221, 16216, 16212,
  16207, 16202, 16197, 16192, 16186, 16181, 16176, 16171, 16165, 16160, 16154, 16148, 16143, 16137, 16131, 16125, 16119, 16113, 16107, 16101, 16095, 16088, 16082, 16076,
  16069, 16063, 16056, 16049, 16042, 16036, 16029, 16022, 16015, 16008, 16000, 15993, 15986, 15979, 15971, 15964, 15956, 15948, 15941, 15933, 15925, 15917, 15909, 15901,
  15893, 15885, 15877, 15868, 15860, 15851, 15843, 15834, 15826, 15817, 15808, 15799, 15791, 15782, 15772, 15763, 15754, 15745, 15736, 15726, 15717, 15707, 15698, 15688,
  15679, 15669, 15659, 15649, 15639, 15629, 15619, 15609, 15599, 15588, 15578, 15568, 15557, 15547, 15536, 15525, 15515, 15504, 15493, 15482, 15471, 15460, 15449, 15438,
  15426, 15415, 15404, 15392, 15381, 15369, 15357, 15346, 15334, 15322, 15310, 15298, 15286, 15274, 15262, 15250, 15237, 15225, 15213, 15200, 15188, 15175, 15162, 15150,
  15137, 15124, 15111, 15098, 15085, 15072, 15059, 15046, 15032, 15019, 15005, 14992, 14978, 14965, 14951, 14937, 14924, 14910, 14896, 14882, 14868, 14854, 14839, 14825,
  14811, 14797, 14782, 14768, 14753, 14739, 14724, 14709, 14694, 14680, 14665, 14650, 14635, 14619, 14604, 14589, 14574, 14558, 14543, 14528, 14512, 14497, 14481, 14465,
  14449, 14434, 14418, 14402, 14386, 14370, 14354, 14337, 14321, 14305, 14288, 14272, 14256, 14239, 14222, 14206, 14189, 14172, 14155, 14138, 14121, 14104, 14087, 14070,
  14053, 14036, 14018, 14001, 13984, 13966, 13949, 13931, 13913, 13896, 13878, 13860, 13842, 13824, 13806, 13788, 13770, 13752, 13733, 13715, 13697, 13678, 13660, 13641,
  13623, 13604, 13585, 13567, 13548, 13529, 13510, 13491, 13472, 13453, 13434, 13415, 13395, 13376, 13357, 13337, 13318, 13298, 13279, 13259, 13239, 13219, 13200, 13180,
  13160, 13140, 13120, 13100, 13079, 13059, 13039, 13019, 12998, 12978, 12957, 12937, 12916, 12896, 12875, 12854, 12833, 12813, 12792, 12771, 12750, 12729, 12707, 12686,
  12665, 12644, 12622, 12601, 12580, 12558, 12537, 12515, 12493, 12472, 12450, 12428, 12406, 12384, 12362, 12340, 12318, 12296, 12274, 12252, 12229, 12207, 12185, 12162,
  12140, 12117, 12095, 12072, 12049, 12027, 12004, 11981, 11958, 11935, 11912, 11889, 11866, 11843, 11820, 11797, 11773, 11750, 11727, 11703, 11680, 11656, 11633, 11609,
  11585, 11562, 11538, 11514, 11490, 11466, 11442, 11418, 11394, 11370, 11346, 11322, 11297, 11273, 11249, 11224, 11200, 11175, 11151, 11126, 11102, 11077, 11052, 11028,
  11003, 10978, 10953, 10928, 10903, 10878, 10853, 10828, 10803, 10778, 10752, 10727, 10702, 10676, 10651, 10625, 10600, 10574, 10549, 10523, 10497, 10471, 10446, 10420,
  10394, 10368, 10342, 10316, 10290, 10264, 10238, 10212, 10185, 10159, 10133, 10106, 10080, 10054, 10027, 10001, 9974, 9947, 9921, 9894, 9867, 9841, 9814, 9787,
  9760, 9733, 9706, 9679, 9652, 9625, 9598, 9571, 9543, 9516, 9489, 9461, 9434, 9407, 9379, 9352, 9324, 9297, 9269, 9241, 9214, 9186, 9158, 9130,
  9102, 9075, 9047, 9019, 8991, 8963, 8935, 8906, 8878, 8850, 8822, 8794, 8765, 8737, 8709, 8680, 8652, 8623, 8595, 8566, 8538, 8509, 8480, 8452,
  8423, 8394, 8366, 8337, 8308, 8279, 8250, 8221, 8192, 8163, 8134, 8105, 8076, 8046, 8017, 7988, 7959, 7929, 7900, 7871, 7841, 7812, 7782, 7753,
  7723, 7694, 7664, 7635, 7605, 7575, 7545, 7516, 7486, 7456, 7426, 7396, 7366, 7336, 7307, 7276, 7246, 7216, 7186, 7156, 7126, 7096, 7066, 7035,
  7005, 6975, 6944, 6914, 6884, 6853, 6823, 6792, 6762, 6731, 6701, 6670, 6639, 6609, 6578, 6547, 6517, 6486, 6455, 6424, 6394, 6363, 6332, 6301,
  6270, 6239, 6208, 6177, 6146, 6115, 6084, 6053, 6021, 5990, 5959, 5928, 5897, 5865, 5834, 5803, 5771, 5740, 5708, 5677, 5646, 5614, 5583, 5551,
  5520, 5488, 5456, 5425, 5393, 5362, 5330, 5298, 5266, 5235, 5203, 5171, 5139, 5108, 5076, 5044, 5012, 4980, 4948, 4916, 4884, 4852, 4820, 4788,
  4756, 4724, 4692, 4660, 4628, 4595, 4563, 4531, 4499, 4467, 4434, 4402, 4370, 4338, 4305, 4273, 4240, 4208, 4176, 4143, 4111, 4078, 4046, 4013,
  3981, 3948, 3916, 3883, 3851, 3818, 3786, 3753, 3720, 3688, 3655, 3622, 3590, 3557, 3524, 3492, 3459, 3426, 3393, 3361, 3328, 3295, 3262, 3229,
  3196, 3163, 3131, 3098, 3065, 3032, 2999, 2966, 2933, 2900, 2867, 2834, 2801, 2768, 2735, 2702, 2669, 2636, 2603, 2570, 2537, 2503, 2470, 2437,
  2404, 2371, 2338, 2305, 2271, 2238, 2205, 2172, 2139, 2105, 2072, 2039, 2006, 1972, 1939, 1906, 1872, 1839, 1806, 1773, 1739, 1706, 1673, 1639,
  1606, 1573, 1539, 1506, 1472, 1439, 1406, 1372, 1339, 1306, 1272, 1239, 1205, 1172, 1138, 1105, 1072, 1038, 1005, 971, 938, 904, 871, 837,
  804, 770, 737, 704, 670, 637, 603, 570, 536, 503, 469, 436, 402, 369, 335, 302, 268, 235, 201, 168, 134, 101, 67, 34,
  0,
];
function cosT(a) {
  a = ((a % TURN) + TURN) % TURN;
  if (a <= QTR) return COS[a];
  if (a <= 2 * QTR) return -COS[2 * QTR - a];
  if (a <= 3 * QTR) return -COS[a - 2 * QTR];
  return COS[TURN - a];
}
function sinT(a) { return cosT(a - QTR); }

// The angle of (x, y) in steps, 0..3071; exactly symmetric under quarter turns and mirrors.
function iatan2(y, x) {
  let ax = Math.abs(x), ay = Math.abs(y), swap = false;
  if (ay > ax) { const t = ax; ax = ay; ay = t; swap = true; }
  let lo = 0, hi = QTR / 2;
  while (lo < hi) {                           // the largest a with tan(a) <= ay / ax
    const m = (lo + hi + 1) >> 1;
    if (ay * COS[m] >= ax * COS[QTR - m]) lo = m; else hi = m - 1;
  }
  let a = swap ? QTR - lo : lo;
  if (x < 0) a = 2 * QTR - a;
  if (y < 0) a = (TURN - a) % TURN;
  return a;
}

// The exact whole-number square root (floor).
function isqrt(n) {
  if (n <= 0) return 0;
  let s = Math.floor(Math.sqrt(n));
  while (s * s > n) s--;
  while ((s + 1) * (s + 1) <= n) s++;
  return s;
}
function idiv(a, b) { return Math.floor(a / b); }   // whole numbers only; exact for these sizes

// Seeded random numbers (mulberry32) and a hash for decisions tied to a place in the wedge.
function rng(seed) {
  let s = seed >>> 0;
  const next = () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return (t ^ (t >>> 14)) >>> 0;
  };
  return {
    next,
    int(lo, hi) { return lo + (next() % (hi - lo + 1)); },     // lo..hi, both included
    pick(list) { return list[next() % list.length]; },
    chance(n, d) { return next() % d < n; },                   // n in d
  };
}
function hash(...ks) {
  let h = 0x811C9DC5;
  for (const k of ks) { h = Math.imul(h ^ (k | 0), 0x01000193); h ^= h >>> 13; h = Math.imul(h, 0x5BD1E995); h ^= h >>> 15; }
  return h >>> 0;
}
// Smooth noise in whole numbers (for Rivers): a hashed value at each corner of a grid of `cell` blocks,
// blended with a whole-number smoothstep; 0..1023.
function smooth(t, cell) { const u = idiv(t * 1024, cell); return idiv(u * u * (3072 - 2 * u), 1048576); }
function noise2(s, x, z, cell) {
  const i = Math.floor(x / cell), j = Math.floor(z / cell);
  const u = smooth(x - i * cell, cell), v = smooth(z - j * cell, cell);
  const a = hash(s, i, j) & 1023, b = hash(s, i + 1, j) & 1023, c = hash(s, i, j + 1) & 1023, d = hash(s, i + 1, j + 1) & 1023;
  const top = a * (1024 - u) + b * u, bot = c * (1024 - u) + d * u;
  return (top * (1024 - v) + bot * v) >> 20;
}
function fbm(s, x, z, cell) {   // three octaves
  return idiv(noise2(s, x, z, cell) * 4 + noise2(s + 1, x, z, cell >> 1) * 2 + noise2(s + 2, x, z, cell >> 2), 7);
}
function strHash(s) { let h = 0; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193) >>> 0; return h; }

// ---- the world being built ----
function makeWorld() {
  const blocks = new Uint8Array(W * H * L);
  const idx = (x, y, z) => (y * L + z) * W + x;
  const defs = [];
  return {
    blocks, defs,
    uses(def) { if (!defs.includes(def)) defs.push(def); },
    set(x, y, z, b) { if (y >= 0 && y < H) blocks[idx(x, y, z)] = b; },
    get(x, y, z) { return (y >= 0 && y < H) ? blocks[idx(x, y, z)] : 0; },
    // a column of land: bedrock, stone, the under block, and `top` as its top block at y = h - 1
    land(x, z, h, top, under) {
      blocks[idx(x, 0, z)] = B.BEDROCK;
      for (let y = 1; y < h - 4; y++) blocks[idx(x, y, z)] = B.STONE;
      for (let y = Math.max(1, h - 4); y < h - 1; y++) blocks[idx(x, y, z)] = under;
      if (h - 1 >= 1) blocks[idx(x, h - 1, z)] = top;
    },
    fill(x, z, y0, y1, b) { for (let y = Math.max(0, y0); y <= Math.min(H - 1, y1); y++) blocks[idx(x, y, z)] = b; },
  };
}

// Where a column falls in the mandala, all in half-blocks from the centre (the centre sits between
// four columns, at x = z = 127.5, so a quarter turn maps columns exactly onto columns).
//   r: distance; f: angle folded into the half-wedge (0 on an arm, S/2 half-way between arms);
//   A, C: along and across the nearest arm; M, D: along and across the nearest half-way line.
//   M is the polygon distance with corners on the arms; A with corners half-way between them.
function place(x, z, n) {
  const u = 2 * x - 255, v = 2 * z - 255;
  const r = isqrt(u * u + v * v);
  const S = TURN / n;
  const a = iatan2(v, u);
  let f = a % S;
  if (2 * f > S) f = S - f;
  const g = S / 2 - f;
  return {
    r, f, S,
    A: (r * cosT(f)) >> 14, C: (r * sinT(f)) >> 14,
    M: (r * cosT(g)) >> 14, D: (r * sinT(g)) >> 14,
    half: S / 2,
  };
}

// ---- the families: each draws one column from where it falls ----
// p: the palette; q: the column's place; k: the family's rolled settings; w: the world; (x, z): the column.

function plainGround(w, x, z, p) {
  w.land(x, z, G, p.ground, p.under);
  if (p.cover) w.set(x, G, z, p.cover);
}

function ringPath(w, x, z, p, q) {   // the outer ring every mandala sits inside
  if (q.r >= (RIM - 2) * 2 && q.r < RIM * 2) { w.land(x, z, G, p.path, p.under); return true; }
  return false;
}

const FAMILY_DRAW = {
  terraces: {
    roll(R) {
      const levels = R.int(6, 8);
      return {
        levels, step: R.int(8, 11), rise: 2, core: R.int(9, 11), stairs: R.int(2, 3),
        moat: R.chance(1, 2), alternate: R.chance(1, 2), planters: R.chance(2, 3),
      };
    },
    draw(w, x, z, p, q, k, seed) {
      const top = k.core + k.levels * k.step;            // the lowest terrace's outer edge (blocks)
      const pd = q.M;                                     // polygon distance (half-blocks), corners on the arms
      const onStair = q.C <= k.stairs * 2;
      if (pd >= top * 2) {
        if (k.moat && pd < (top + 3) * 2 && !onStair) {
          w.land(x, z, G - 2, p.under, p.under); w.fill(x, z, G - 3, G - 1, p.water); return;
        }
        if (ringPath(w, x, z, p, q)) return;
        if (onStair && q.A < RIM * 2) { w.land(x, z, G, p.path, p.under); return; }
        plainGround(w, x, z, p); return;
      }
      // which terrace: 0 the lowest ... levels the top (the pavilion's floor)
      let lvl = k.levels - idiv(pd - k.core * 2, k.step * 2) - 1;
      if (pd < k.core * 2) lvl = k.levels;
      const h = G + (lvl + 1) * k.rise;
      if (onStair && lvl < k.levels) {
        // a ramp of steps up the arm: one block up every step/rise blocks
        const climb = idiv((top * 2 - pd) * k.rise, k.step * 2);
        const hs = Math.min(G + k.levels * k.rise + k.rise, G + 1 + climb);
        w.land(x, z, hs, p.path, p.wall);
        return;
      }
      const edgeOut = (k.core + (k.levels - lvl) * k.step) * 2;   // this terrace's outer edge
      const atEdge = lvl < k.levels && edgeOut - pd < 2;
      const floor = (k.alternate && lvl % 2) ? p.floor2 : p.floor;
      w.land(x, z, h, atEdge ? p.cap : floor, p.wall);
      if (atEdge) { w.set(x, h, z, p.cap); if (p.cover) w.set(x, h + 1, z, p.cover); return; }
      // planters along the half-way lines on every other terrace
      if (k.planters && lvl < k.levels && lvl % 2 === 0 && q.D <= 2 && edgeOut - pd > 4 && edgeOut - pd < k.step * 2 - 2) {
        w.set(x, h - 1, z, p.ground);
        const plant = ((q.M >> 1) % 2) ? p.plantA : p.plantB;
        if (plant) w.set(x, h, z, plant); else if (p.cover) w.set(x, h, z, p.cover);
        return;
      }
      if (lvl === k.levels) this.pavilion(w, x, z, p, q, k, h);
    },
    pavilion(w, x, z, p, q, k, h) {
      // a pattern of rings on the top floor
      if (((q.r >> 2) & 1) === 0) w.set(x, h - 1, z, p.trim);
      const R0 = 5;                                    // pillars stand on the arms, 5 blocks out
      const roofTop = h + 5;
      if (q.r >= (R0 - 1) * 2 && q.r <= R0 * 2 && q.C <= 1) w.fill(x, z, h, roofTop - 1, p.pillar);
      for (let i = 0; i < 5; i++) {                    // a stepped roof, its corners on the arms
        if (q.M <= (R0 + 2 - i) * 2) w.set(x, roofTop + i, z, i % 2 ? p.roof2 : p.roof);
      }
      if (q.r <= 1) w.fill(x, z, roofTop + 5, roofTop + 6, p.finial);
    },
  },

  garden: {
    roll(R) {
      return {
        fountain: R.int(5, 8), channel: R.int(1, 2), channelEnd: R.int(48, 60),
        petalAt: R.int(34, 44), petalLen: R.int(20, 28), petalWid: R.int(9, 13),
        outerAt: R.int(84, 94), outerLen: R.int(16, 22), outerWid: R.int(8, 11),
        hedgeH: R.int(1, 2), ringAt: R.int(108, 112), topiary: R.chance(1, 2), beds: R.int(0, 2),
      };
    },
    draw(w, x, z, p, q, k, seed) {
      if (q.r >= RIM * 2) { plainGround(w, x, z, p); return; }
      if (ringPath(w, x, z, p, q)) return;
      // the fountain in the middle: a round pool with a rim and a spout
      if (q.r < k.fountain * 2) {
        if (q.r >= (k.fountain - 1) * 2) { w.land(x, z, G + 1, p.cap, p.wall); return; }
        w.land(x, z, G - 2, p.floor2, p.under); w.fill(x, z, G - 2, G - 1, p.water);
        if (q.r <= 1) { w.fill(x, z, G - 2, G + 2, p.pillar); w.set(x, G + 3, z, p.finial); }
        return;
      }
      // a path round the fountain
      if (q.r < (k.fountain + 3) * 2) { w.land(x, z, G, p.path, p.under); return; }
      // water channels along the arms, ending in a small round pool
      const cw = k.channel * 2;
      const pool = (q.A - k.channelEnd * 2) ** 2 + q.C ** 2 < 8 * 8;            // 4 blocks across
      if ((q.C <= cw && q.A < k.channelEnd * 2) || pool) {
        w.land(x, z, G - 2, p.floor2, p.under); w.fill(x, z, G - 2, G - 1, p.water); return;
      }
      if ((q.C <= cw + 2 && q.A < k.channelEnd * 2) || (q.A - k.channelEnd * 2) ** 2 + q.C ** 2 < 36 * 4) {
        w.land(x, z, G, p.path, p.under); return;
      }
      // petals: inner ones half-way between the arms, outer ones on the arms
      const inner = this.petal(q.M - k.petalAt * 2, q.D, k.petalLen * 2, k.petalWid * 2);
      const outer = this.petal(q.A - k.outerAt * 2, q.C, k.outerLen * 2, k.outerWid * 2);
      const e = Math.min(inner, outer);                // 0 at a petal's middle, 1024 at its edge
      if (e <= 1024) {
        if (e > 700) {                                 // the hedge round the petal
          w.land(x, z, G, p.ground, p.under);
          w.fill(x, z, G, G + k.hedgeH - 1, p.hedge);
          if (p.cover) w.set(x, G + k.hedgeH, z, p.cover);
          return;
        }
        // a flower bed: rings of the two flowers, or one kind
        w.land(x, z, G, p.ground, p.under);
        const ring = (e >> 7) & 1;
        const plant = k.beds === 0 ? (ring ? p.plantA : p.plantB) : k.beds === 1 ? p.plantA : (ring ? p.plantB : 0);
        if (plant && e < 640) w.set(x, G, z, plant); else if (p.cover) w.set(x, G, z, p.cover);
        if (e < 120) w.set(x, G - 1, z, p.trim);
        return;
      }
      // a ring of hedge near the edge, open on the arms
      if (q.r >= k.ringAt * 2 && q.r < (k.ringAt + 2) * 2 && q.C > 6) {
        w.land(x, z, G, p.ground, p.under); w.fill(x, z, G, G + k.hedgeH, p.hedge);
        if (p.cover) w.set(x, G + k.hedgeH + 1, z, p.cover);
        return;
      }
      // topiary: a clipped tree half-way between the arms, between the two rings of petals
      if (k.topiary) {
        const tc = (k.petalAt + k.petalLen + k.outerAt - k.outerLen) ;   // twice the midpoint
        const dm = q.M - tc, dd = q.D;
        if (dm * dm + dd * dd <= 3 * 3 * 4) {
          w.land(x, z, G, p.ground, p.under);
          if (dm * dm + dd * dd <= 2) { w.fill(x, z, G, G + 1, B.LOG); }
          w.fill(x, z, G + 2, G + 4, p.hedge);
          if (p.cover) w.set(x, G + 5, z, p.cover);
          return;
        }
      }
      // the lawns: grass, with a paved line along the half-way lines
      if (q.D <= 2) { w.land(x, z, G, p.floor, p.under); return; }
      plainGround(w, x, z, p);
    },
    petal(da, dc, len, wid) {   // an ellipse; returns 0 (middle) .. 1024 (edge), more outside
      const l2 = len * len, w2 = wid * wid;
      return idiv((da * da * w2 + dc * dc * l2) * 1024, l2 * w2);
    },
  },

  amphitheatre: {
    roll(R) {
      return {
        bowl: R.int(52, 70), step: R.int(3, 4), stage: R.int(10, 14), aisle: R.int(1, 2),
        round: R.chance(1, 2), rimH: R.int(2, 3), trees: R.chance(2, 3), stripes: R.chance(1, 2),
      };
    },
    draw(w, x, z, p, q, k, seed) {
      const d = k.round ? q.r : q.M;
      const maxDepth = 14;
      if (d < k.bowl * 2) {
        const steps = Math.min(maxDepth, idiv(k.bowl * 2 - d, k.step * 2) + 1);
        const onAisle = q.C <= k.aisle * 2 + 1;
        if (d < k.stage * 2) {
          // the stage at the bottom: rings and spokes
          const h = G - maxDepth;
          const spoke = q.C <= 2;
          const ring = ((q.r >> 3) & 1) === 0;
          w.land(x, z, h, spoke ? p.trim : ring ? p.floor2 : p.floor, p.under);
          if (q.r <= 1) w.fill(x, z, h, h + 2, p.pillar), w.set(x, h + 3, z, p.finial);
          return;
        }
        const h = G - steps;
        if (onAisle) {   // aisles down the arms: a smooth run of steps
          const hs = G - Math.min(maxDepth, idiv((k.bowl * 2 - d) * 2, k.step * 2 * 2) + 1);
          w.land(x, z, Math.min(h, hs), p.path, p.under); return;
        }
        const stripe = k.stripes && (steps % 2 === 0);
        w.land(x, z, h, stripe ? p.floor2 : p.floor, p.under);
        return;
      }
      // the rim: a low wall with pillars on the arms, open on the aisles
      if (d < (k.bowl + 2) * 2) {
        w.land(x, z, G, p.cap, p.wall);
        if (q.C > k.aisle * 2 + 1) w.fill(x, z, G, G + k.rimH - 2, p.wall), w.set(x, G + k.rimH - 1, z, p.cap);
        if (q.C > k.aisle * 2 + 1 && q.C <= k.aisle * 2 + 5) w.fill(x, z, G, G + k.rimH + 2, p.pillar);
        return;
      }
      if (ringPath(w, x, z, p, q)) return;
      if (q.r >= RIM * 2) { plainGround(w, x, z, p); return; }
      // a paved walk round the rim, paths out along the arms, trees half-way between
      if (d < (k.bowl + 6) * 2 || q.C <= k.aisle * 2 + 1) { w.land(x, z, G, p.path, p.under); return; }
      if (k.trees) {
        const tc = (k.bowl + 14) * 2;
        const dm = q.M - tc, dd = q.D;
        if (dm * dm + dd * dd <= 3 * 3 * 4) {
          w.land(x, z, G, p.ground, p.under);
          if (dm * dm + dd * dd <= 2) w.fill(x, z, G, G + 2, B.LOG);
          w.fill(x, z, G + 3, G + 5, p.hedge);
          if (dm * dm + dd * dd <= 2 * 2 * 4) w.set(x, G + 6, z, p.hedge);
          if (p.cover) w.set(x, G + 7, z, p.cover);
          return;
        }
      }
      plainGround(w, x, z, p);
      if (q.D <= 1 && p.plantA) w.set(x, G, z, p.plantA);
    },
  },

  starfort: {
    roll(R) {
      const tip = R.int(78, 100);
      return {
        tip, inner: idiv(tip * R.int(50, 64), 100), thick: R.int(4, 6), wallH: R.int(5, 7),
        moat: R.int(4, 7), keep: R.int(8, 11), inRing: R.chance(1, 2),
      };
    },
    draw(w, x, z, p, q, k, seed) {
      // signed distance from the star's edge (half-blocks, + inside): the edge runs from the arm's tip
      // (tip, 0) to the half-way line's inner corner (inner cos S/2, inner sin S/2)
      const tx = k.tip * 2, vx = (k.inner * 2 * cosT(q.half)) >> 14, vy = (k.inner * 2 * sinT(q.half)) >> 14;
      const ex = vx - tx, ey = vy;
      const cross = ex * (q.C) - ey * (q.A - tx);
      const e = idiv(cross, isqrt(ex * ex + ey * ey));    // + inside
      const gate = q.D <= 4;                               // gates face half-way between the arms
      if (e < 0) {
        if (-e <= k.moat * 2) {
          if (gate) { w.land(x, z, G - 2, p.under, p.under); w.fill(x, z, G - 4, G - 2, p.water); w.set(x, G - 1, z, B.PLANKS); return; }
          w.land(x, z, G - 4, p.under, p.under); w.fill(x, z, G - 4, G - 1, p.water); return;
        }
        if (ringPath(w, x, z, p, q)) return;
        if (gate && q.r < RIM * 2) { w.land(x, z, G, p.path, p.under); return; }
        plainGround(w, x, z, p); return;
      }
      if (e < k.thick * 2) {
        if (gate) { w.land(x, z, G, p.path, p.under); return; }
        const top = G + k.wallH;
        w.land(x, z, top, p.cap, p.wall);
        // battlements along the outer edge
        if (e < 2 && ((q.A + q.C) >> 2) % 2 === 0) w.set(x, top, z, p.cap);
        // a taller bastion at each arm's tip
        if (q.A > tx - 14 && q.C < 8) w.fill(x, z, top - 1, top + 1, p.wall), w.set(x, top + 2, z, p.cap);
        if (p.cover) w.set(x, top + 1, z, p.cover);
        return;
      }
      // inside: the keep in the middle, paved roads from the gates, a parade ground
      if (q.A <= k.keep * 2) {       // the keep: a polygon, its flat sides facing the arms
        const top = G + k.wallH + 4;
        if (q.A > (k.keep - 2) * 2) {
          w.land(x, z, top, p.cap, p.wall);
          if (((q.M >> 2) & 1) === 0) w.set(x, top, z, p.cap);
          return;
        }
        w.land(x, z, top - 2, ((q.r >> 2) & 1) ? p.floor2 : p.floor, p.wall);
        if (q.r <= 4) { w.fill(x, z, top - 2, top + 4, p.wall); w.fill(x, z, top + 5, top + 6, p.roof); }
        if (q.r <= 1) w.fill(x, z, top + 7, top + 8, p.finial);
        return;
      }
      if (q.D <= 6) { w.land(x, z, G, p.path, p.under); return; }
      if (k.inRing && q.r >= (k.keep + 6) * 2 && q.r < (k.keep + 8) * 2) {
        w.land(x, z, G, p.ground, p.under); w.set(x, G, z, p.hedge); if (p.cover) w.set(x, G + 1, z, p.cover); return;
      }
      if (q.C <= 3) { w.land(x, z, G, p.trim, p.under); return; }
      w.land(x, z, G, ((q.A >> 3) + (q.C >> 3)) % 2 ? p.floor : p.floor2, p.under);
    },
  },

  lotus: {
    roll(R) {
      return {
        pond: R.int(84, 104), island: R.int(9, 13), centre: R.pick(['pavilion', 'tree', 'fountain']),
        p1At: R.int(36, 46), p1Len: R.int(22, 30), p1Wid: R.int(8, 12),
        p2At: R.int(60, 74), p2Len: R.int(12, 18), p2Wid: R.int(5, 8),
        rise: R.int(2, 3), pads: R.int(3, 8),
      };
    },
    draw(w, x, z, p, q, k, seed) {
      if (q.r >= RIM * 2) { plainGround(w, x, z, p); return; }
      if (ringPath(w, x, z, p, q)) return;
      if (q.r >= k.pond * 2) {
        if (q.r < (k.pond + 3) * 2) { w.land(x, z, G, p.floor, p.under); return; }   // the bank
        plainGround(w, x, z, p);
        if (q.D <= 1 && p.plantB) w.set(x, G, z, p.plantB);
        return;
      }
      // the island in the middle
      if (q.r < k.island * 2) {
        const h = G + 1;
        w.land(x, z, h, ((q.r >> 2) & 1) ? p.floor2 : p.floor, p.under);
        if (k.centre === 'pavilion') {
          if (q.r >= 7 && q.r <= 9 && q.C <= 1) w.fill(x, z, h, h + 3, p.pillar);
          for (let i = 0; i < 3; i++) if (q.M <= (6 - i) * 2) w.set(x, h + 4 + i, z, i % 2 ? p.roof2 : p.roof);
          if (q.r <= 1) w.set(x, h + 7, z, p.finial);
        } else if (k.centre === 'tree') {
          if (q.r <= 1) w.fill(x, z, h, h + 4, B.LOG);
          if (q.r <= 10) w.fill(x, z, h + 4, h + 5, p.hedge);
          if (q.r <= 6) w.set(x, h + 6, z, p.hedge);
          if (p.cover && q.r <= 10) w.set(x, h + (q.r <= 6 ? 7 : 6), z, p.cover);
        } else {
          if (q.r <= 9) { w.land(x, z, G - 1, p.floor2, p.under); w.set(x, G - 1, z, p.water); }
          if (q.r <= 1) { w.fill(x, z, G - 1, h + 2, p.pillar); w.set(x, h + 3, z, p.finial); }
        }
        return;
      }
      // petals of land rising from the water: big ones on the arms, small ones half-way between
      const e1 = FAMILY_DRAW.garden.petal(q.A - k.p1At * 2, q.C, k.p1Len * 2, k.p1Wid * 2);
      const e2 = FAMILY_DRAW.garden.petal(q.M - k.p2At * 2, q.D, k.p2Len * 2, k.p2Wid * 2);
      if (e1 <= 1024 || e2 <= 1024) {
        const big = e1 <= 1024;
        const e = big ? e1 : e2;
        const lift = idiv((1024 - e) * (k.rise + (big ? 1 : 0)), 1024);
        const h = G + lift;
        let top = e > 820 ? p.floor : p.ground;
        if (big ? q.C <= 1 : q.D <= 1) top = p.trim;             // the petal's midrib
        if (!big && e < 400) top = p.accent;                     // small petals' bright hearts
        w.land(x, z, h, top, p.under);
        if (top === p.ground && e < 700) {
          const plant = ((e >> 7) & 1) ? p.plantA : p.plantB;
          if (plant) w.set(x, h, z, plant); else if (p.cover) w.set(x, h, z, p.cover);
        }
        return;
      }
      // open water, with lily pads here and there (placed by where they fall in the wedge)
      w.land(x, z, G - 3, p.under, p.under); w.fill(x, z, G - 3, G - 1, p.water);
      if (hash(seed, q.A >> 2, q.C >> 2) % 100 < k.pads && ((q.A >> 1) & 1) && ((q.C >> 1) & 1)) w.set(x, G - 1, z, p.hedge);
    },
  },

  // Rivers: a vanilla-looking land with a symmetric plan. A mountain in the middle holds a crater lake;
  // rivers leave it at even angles, down waterfalls, then each goes its own way: wandering in long bends,
  // widening, some through a pool or basin, stepping down to a lake of its own size at its own distance.
  // Between them, a landscape per wedge (forest, dunes, canyon, hills, meadow), spread out by the seed: all
  // alike (echo), two taking turns (alternate) or each its own (mixed), with pockets and slivers of another
  // landscape inside each. The plan is symmetric; the ground is noise in world coordinates, so every wedge
  // and every river is its own.
  rivers: {
    roll(R, points, palette) {
      const weights = {   // how often each landscape comes up in each palette
        desert: { dunes: 4, canyon: 4, hills: 1, meadow: 1, forest: 0 },
        jade: { forest: 4, meadow: 3, hills: 3, canyon: 1, dunes: 0 },
        snow: { forest: 4, hills: 4, meadow: 1, canyon: 1, dunes: 0 },
        sunset: { forest: 2, meadow: 2, hills: 2, canyon: 2, dunes: 2 },
      }[palette];
      const bag = []; for (const kind of ['forest', 'dunes', 'canyon', 'hills', 'meadow']) for (let i = 0; i < weights[kind]; i++) bag.push(kind);
      const other = (not) => { let kind = R.pick(bag); for (let t = 0; t < 12 && kind === not; t++) kind = R.pick(bag); return kind; };
      const mode = R.pick(['echo', 'alternate', 'alternate', 'mixed', 'mixed']);
      const first = R.pick(bag), second = other(first);
      const wedges = [], pockets = [];
      for (let j = 0; j < points; j++) {
        if (mode === 'echo') wedges.push(first);
        else if (mode === 'alternate') wedges.push(j % 2 ? second : first);
        else { let kind = R.pick(bag); for (let t = 0; t < 8 && (kind === wedges[j - 1] || (j === points - 1 && kind === wedges[0])); t++) kind = R.pick(bag); wedges.push(kind); }
      }
      for (let j = 0; j < points; j++) pockets.push(R.chance(1, 3) ? 'canyon' : other(wedges[j]));   // what shows through in pockets
      const peak = R.int(53, 57), mountain = R.int(30, 36), lakeR = R.int(5, 7);
      // each river its own: length, end lake, pools on the way, and the one-block steps placed around them
      const rivers = [];
      // how wide a lake or basin may be at a distance out, so that, with the river's widest bend, it stays
      // clear of the line half-way to the next arm (sin of half the gap, less the bend's share, less 3 blocks)
      const room = (at) => idiv(at * ((points === 8 ? 38 : points === 6 ? 50 : 70) - (points === 8 ? 22 : points === 6 ? 28 : 36)), 100) - 3;
      for (let i = 0; i < points; i++) {
        let endLake = R.int(5, 14);
        const lakeAt = Math.min(108 - endLake, R.int(mountain + 26, 100));      // the end lake's middle, blocks out
        endLake = Math.max(4, Math.min(endLake, room(lakeAt)));
        const start = mountain + 8, stop = lakeAt - endLake - 8;                  // where steps and basins may go
        const basins = [];
        const nb = stop - start > 40 ? R.pick([0, 1, 1, 2]) : stop - start > 24 ? R.pick([0, 1]) : 0;
        for (let b = 0; b < nb; b++) {
          let r = R.int(4, 9);
          const lo = start + r + 6, hi = stop - r - 6;
          if (hi <= lo) continue;
          const at = lo + idiv((hi - lo) * (b * 2 + 1), nb * 2) + R.int(-4, 4);
          r = Math.max(3, Math.min(r, room(at)));
          if (basins.every((o) => Math.abs(o.at - at) > o.r + r + 14)) basins.push({ at, r });
        }
        // three steps of one block (27 down to 24), evenly spaced, moved clear of any basin
        const drops = [];
        for (let d = 1; d <= 3; d++) {
          let at = start + idiv((stop - start) * d, 4);
          for (const b of basins) if (at > b.at - b.r - 7 && at < b.at + b.r + 7) at = b.at + b.r + 7 <= stop ? b.at + b.r + 7 : b.at - b.r - 7;
          drops.push(Math.max(start, Math.min(stop, at)));
        }
        drops.sort((a, b) => a - b);
        const clear = (at) => basins.every((b) => at <= b.at - b.r - 7 || at >= b.at + b.r + 7);
        for (let d = 1; d < 3; d++) {   // spread out where they bunched, never into a basin
          let at = drops[d - 1] + 6;
          for (const b of basins) if (!clear(at) && at < b.at + b.r + 7) at = b.at + b.r + 7;
          if (drops[d] < drops[d - 1] + 6 && at <= stop && clear(at)) drops[d] = at;
        }
        rivers.push({ lakeAt, endLake, basins, drops });
      }
      const wanderMax = points === 8 ? 22 : points === 6 ? 30 : 38;        // the widest bend (half-blocks), before the cap
      return {
        mode, wedges, pockets, peak, mountain, lakeR, cascades: R.int(4, 6), rivers,
        wander: Math.min(wanderMax, R.int(14, 26) * 2), noise: R.next() & 0x7fffffff,
      };
    },
    // the river's frame: which arm a column belongs to, how far along it and across it (half-blocks)
    frame(x, z, n) {
      const u = 2 * x - 255, v = 2 * z - 255;
      const r = isqrt(u * u + v * v), a = iatan2(v, u), S = TURN / n;
      const i = Math.floor((a + S / 2) / S) % n;
      let d = a - i * S; if (d > TURN / 2) d -= TURN;
      return { r, a, i, sector: Math.floor(a / S), along: (r * cosT(d)) >> 14, across: (r * sinT(d)) >> 14 };
    },
    // where a river's middle runs, across its arm (half-blocks): long bends with a little detail on them,
    // none near the mountain, and never more than a share of the gap to the next arm (so rivers never meet)
    centre(k, i, along, n) {
      const s = k.noise + 101 * i;
      const wob = idiv((noise2(s, along, 1000 + i * 97, 110) - 512) * 3 + (noise2(s + 7, along, 2000 + i * 31, 40) - 512), 4);
      const ramp = Math.min(1024, Math.max(0, (along - k.mountain * 2) * 1024 / 70));
      const cap = idiv(along * (n === 8 ? 22 : n === 6 ? 28 : 36), 100);
      return idiv(wob * Math.min(k.wander, cap) * ramp, 512 * 1024);
    },
    // the water's surface (y of the first air above it) along river i: the crater lake, the cascades down the
    // mountain, then three one-block steps (placed clear of its basins) down to 24 before its end lake
    surface(k, i, along) {
      const top = k.peak - 4, foot = 27;
      if (along <= k.lakeR * 2) return top;
      if (along < k.mountain * 2) {
        const len = idiv((k.mountain - k.lakeR) * 2, k.cascades), drop = Math.ceil((top - foot) / k.cascades);
        return Math.max(foot, top - drop * (idiv(along - k.lakeR * 2, len) + 1));
      }
      let level = foot;
      for (const d of k.rivers[i].drops) if (along >= d * 2) level--;
      return level;
    },
    // the land of a landscape, before the rivers cut it (y of the first air above the ground) and its top block
    land(kind, x, z, k, p) {
      const s = k.noise;
      switch (kind) {
        case 'hills': { const h = 29 + idiv(fbm(s + 1, x, z, 44) * 21, 1024); return { h, top: h > 42 ? B.STONE : p.ground }; }
        case 'forest': { const h = 29 + idiv(fbm(s + 2, x, z, 30) * 9, 1024); return { h, top: p.ground }; }
        case 'meadow': { const h = 28 + idiv(fbm(s + 3, x, z, 48) * 6, 1024); return { h, top: p.ground }; }
        case 'dunes': {
          const ridge = 512 - Math.abs(noise2(s + 4, x, z, 18) - 512);           // sharp crests
          return { h: 28 + idiv(ridge * 7, 512) + idiv(noise2(s + 5, x, z, 50) * 3, 1024), top: B.SAND };
        }
        default: {   // canyon: a plateau cut by winding gorges
          const c = Math.abs(noise2(s + 6, x, z, 34) - 512);
          const plateau = 37 + idiv(noise2(s + 7, x, z, 24) * 4, 1024);
          if (c < 50) return { h: 29, top: B.SAND, gorge: true };
          if (c < 110) return { h: 29 + idiv((c - 50) * (plateau - 29), 60), top: p.under, gorge: true };
          return { h: plateau, top: p.ground === B.SAND ? B.SANDSTONE : p.ground };
        }
      }
    },
    // a wedge's landscape with its pockets: where the pocket noise runs high, the wedge's pocket landscape
    // shows through, blended over a few blocks at the edge
    ground(f, x, z, k, p, n) {
      // the wedge: which side of the nearest river (not of the straight arm), so landscapes meet at the water;
      // past the river's end lake, where no water divides them, the two sides blend over 8 blocks
      const sd = f.across - this.centre(k, f.i, f.along, n);
      const side = sd >= 0 ? f.i : (f.i + n - 1) % n;
      const rv = k.rivers[f.i];
      if (f.along > (rv.lakeAt + rv.endLake) * 2 && sd > -16 && sd < 16) {
        const a = this.wedgeGround(f.i, x, z, k, p), c = this.wedgeGround((f.i + n - 1) % n, x, z, k, p);
        const t = (sd + 16) * 1024 / 32;
        const h = c.h + idiv((a.h - c.h) * t, 1024);
        return sd >= 0 ? { ...a, h } : { ...c, h };
      }
      return this.wedgeGround(side, x, z, k, p);
    },
    wedgeGround(side, x, z, k, p) {
      const main = k.wedges[side], alt = k.pockets[side];
      const pn = noise2(k.noise + 20, x, z, 38);
      const t = Math.max(0, Math.min(1024, (pn - 640) * 1024 / 100));
      const A = this.land(main, x, z, k, p);
      if (t === 0) return { ...A, kind: main };
      const P = this.land(alt, x, z, k, p);
      const h = A.h + idiv((P.h - A.h) * t, 1024);
      return t >= 512 ? { ...P, h, kind: alt } : { ...A, h, kind: main };
    },
    draw(w, x, z, p, q, k, seed, n) {
      const f = this.frame(x, z, n);
      const rb = idiv(f.r, 2);                                        // blocks from the centre
      if (rb >= RIM) { plainGround(w, x, z, p); return; }
      if (ringPath(w, x, z, p, q)) return;
      const Lg = this.ground(f, x, z, k, p, n);
      const kind = Lg.kind;
      let h = Lg.h, top = Lg.top;
      // the mountain rises over the land; a crater lake at its top
      const M = k.mountain * 2;
      if (f.r < M) {
        const rough = idiv(noise2(k.noise + 8, x, z, 9) * 4, 1024) - 2;
        const mh = h + idiv((k.peak - h) * (M * M - f.r * f.r), M * M) + rough;
        if (mh > h) { h = Math.min(62, mh); top = h > 46 ? B.STONE : h > 42 ? B.GRAVEL : p.ground; }
      }
      // ease down to the plain ground before the ring
      if (rb > 104) h = h + idiv((G - h) * (rb - 104), 8);
      if (rb >= 112) { h = G; top = p.ground; }
      // the nearest arm's river: its middle wandering, wider further out, its basins and its end lake
      const rv = k.rivers[f.i], along = f.along, mid = this.centre(k, f.i, along, n);
      const dist = Math.abs(f.across - mid);
      const half = 3 + idiv(Math.max(0, along - M), 16);              // half-width, half-blocks
      const level = this.surface(k, f.i, along);
      const roundEdge = (at, r) => isqrt((along - at * 2) ** 2 + (f.across - this.centre(k, f.i, at * 2, n)) ** 2) - r * 2;
      const lakeEdge = roundEdge(rv.lakeAt, rv.endLake);
      let basinEdge = 1 << 20; for (const b of rv.basins) basinEdge = Math.min(basinEdge, roundEdge(b.at, b.r));
      const crater = f.r < k.lakeR * 2;
      const channel = dist <= half && along > 0 && along <= rv.lakeAt * 2;
      const wide = lakeEdge < 0 || basinEdge < 0;
      if (channel || wide || crater) {
        // a waterfall where the river drops: the pool's water reaches down to the next pool's bed
        const next = this.surface(k, f.i, along + 4);   // two blocks on: rounding can put a lower pool beside this one
        const falls = next < level && !wide && (!crater || dist <= half);
        const bed = falls ? next - 2 : level - (crater || wide ? 3 : 2);
        w.land(x, z, bed, along < M ? B.STONE : B.GRAVEL, B.STONE);
        if (falls) {   // falling water that stays put
          const fall = p.water === B.ICE ? B.ICE : B.FALL;
          w.fill(x, z, bed, level - 1, fall);
          if (fall === B.FALL) w.uses(WATERFALL);
        } else w.fill(x, z, bed, level - 1, p.water);
        return;
      }
      // banks: never lower than the water beside them (this pool or the one just upstream); gorges in the
      // mountain, gentle slopes outside
      const bankD = Math.min(along <= rv.lakeAt * 2 ? dist - half : 1 << 20, lakeEdge, basinEdge);
      const near = this.surface(k, f.i, Math.max(0, along - 6));
      const slope = along < M ? 3 : Lg.gorge ? 2 : 1;
      if (bankD < 24 && h < near + 1) h = near + 1;
      if (bankD < 24 && along > 0) h = Math.min(h, near + 1 + idiv(bankD * slope, 2));
      if (h < near + 1 && bankD < 4) h = near + 1;
      if (bankD < 3 && top === p.ground && along >= M) top = (kind === 'dunes' || p.ground === B.SAND) ? B.SAND : B.GRAVEL;
      // canyon walls in bands
      if (Lg.gorge && h > 30 && top !== B.SAND) top = [p.under, p.wall, B.STONE][h % 3];
      w.land(x, z, h, top, top === B.SAND ? B.SANDSTONE : p.under === B.SANDSTONE ? B.SANDSTONE : B.DIRT);
      if (p.cover && top !== B.SAND) w.set(x, h, z, p.cover);
      else if ((kind === 'meadow' || kind === 'forest' || kind === 'hills') && top === p.ground && rb < 104 && bankD > 2) {
        const hh = hash(seed, x, z) % 1000;
        if (hh < (kind === 'meadow' ? 60 : 12) && p.plantA) w.set(x, h, z, hh % 2 ? p.plantA : p.plantB || p.plantA);
      }
    },
    // trees, after the land: one chance in each 6 x 6 cell, jittered, on open ground away from the water
    after(w, p, k, seed, n) {
      const chance = { forest: 80, meadow: 12, hills: 22, dunes: 0, canyon: 6 };
      for (let cz = 0; cz < L; cz += 6) for (let cx = 0; cx < W; cx += 6) {
        const hv = hash(seed, cx, cz, 0x7EE);
        const x = cx + (hv % 6), z = cz + ((hv >>> 8) % 6);
        const f = this.frame(x, z, n);
        if (idiv(f.r, 2) > 102 || f.r < k.mountain * 2 + 6) continue;
        if (((hv >>> 16) % 100) >= chance[this.ground(f, x, z, k, p, n).kind]) continue;
        let y = H - 2; while (y > 1 && w.get(x, y - 1, z) === 0) y--;
        const ground = w.get(x, y - 1, z);
        if (ground === p.cover && p.cover) { y--; }
        const below = w.get(x, y - 1, z);
        if (below !== p.ground || y > 50) continue;
        let wet = false;
        for (let dz = -3; dz <= 3 && !wet; dz++) for (let dx = -3; dx <= 3; dx++) { const b = w.get(x + dx, y - 1, z + dz); if (b === p.water || b === B.WATER || b === B.FALL) { wet = true; break; } }
        if (wet) continue;
        const tall = 4 + ((hv >>> 24) % 3);
        if (w.get(x, y, z) !== 0 && w.get(x, y, z) !== p.cover && !(w.get(x, y, z) === p.plantA || w.get(x, y, z) === p.plantB)) continue;
        for (let t = 0; t < tall; t++) w.set(x, y + t, z, B.LOG);
        for (let dy = tall - 2; dy <= tall + 1; dy++) {
          const rad = dy >= tall ? 1 : 2;
          for (let dz = -rad; dz <= rad; dz++) for (let dx = -rad; dx <= rad; dx++) {
            if (Math.abs(dx) === rad && Math.abs(dz) === rad && rad === 2) continue;
            const xx = x + dx, zz = z + dz;
            if (xx < 0 || xx >= W || zz < 0 || zz >= L) continue;
            const cur = w.get(xx, y + dy, zz);
            if (cur === 0 || cur === p.cover) w.set(xx, y + dy, zz, p.hedge);
          }
        }
        if (p.cover) for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) if (w.get(x + dx, y + tall + 2, z + dz) === 0) w.set(x + dx, y + tall + 2, z + dz, p.cover);
      }
    },
  },
};

// ---- checking a recipe ----
function normalise(recipe) {
  const c = (recipe && recipe.choices) || {};
  const family = FAMILIES[c.family] ? c.family : 'garden';
  const points = FAMILIES[family].points.includes(c.points) ? c.points : FAMILIES[family].points[1] || FAMILIES[family].points[0];
  const palette = PALETTES[c.palette] ? c.palette : 'jade';
  const seed = (Number.isInteger(recipe && recipe.seed) ? recipe.seed : 1) >>> 0;
  return { generator: GENERATOR, version: VERSION, seed, choices: { family, points, palette } };
}

function title(recipe) {
  const r = normalise(recipe);
  return `${FAMILIES[r.choices.family].label} · ${r.choices.points} points · ${PALETTES[r.choices.palette].label} · seed ${r.seed}`;
}

// ---- building the blocks ----
function build(recipe) {
  const r = normalise(recipe);
  const { family, points, palette } = r.choices;
  const p = PALETTES[palette];
  const fam = FAMILY_DRAW[family];
  const k = fam.roll(rng(hash(r.seed, strHash(family), points)), points, palette);
  const w = makeWorld();
  for (let z = 0; z < L; z++) {
    for (let x = 0; x < W; x++) {
      const q = place(x, z, points);
      fam.draw(w, x, z, p, q, k, r.seed, points);
    }
  }
  if (fam.after) fam.after(w, p, k, r.seed, points);
  // the spawn: at the south end of the ring path, facing the centre (north)
  const sx = 128, sz = 128 + RIM - 1;
  let sy = H - 2;
  while (sy > 1 && w.get(sx, sy - 1, sz) === 0) sy--;
  return { recipe: r, blocks: w.blocks, defs: w.defs, settings: k, spawn: { x: sx, y: sy + 1, z: sz, yaw: 0, pitch: 0 } };
}

// ---- writing the ClassicWorld file (as make_soria_moria.py writes Soria Moria's) ----
function nbtWriter() {
  const parts = []; let len = 0;
  const push = (u8) => { parts.push(u8); len += u8.length; };
  const u8 = (...b) => push(Uint8Array.from(b));
  const be16 = (v) => u8((v >> 8) & 255, v & 255);
  const be32 = (v) => u8((v >>> 24) & 255, (v >>> 16) & 255, (v >>> 8) & 255, v & 255);
  const str = (s) => { const b = utf8(s); be16(b.length); push(b); };
  const name = (t, n) => { u8(t); str(n); };
  return {
    byte(n, v) { name(1, n); u8(v & 255); },
    short(n, v) { name(2, n); be16(v & 0xffff); },
    int(n, v) { name(3, n); be32(v); },
    float(n, v) { name(5, n); be32(floatBits(v)); },
    bytes(n, data) { name(7, n); be32(data.length); push(data); },
    string(n, s) { name(8, n); str(s); },
    open(n) { name(10, n); },
    close() { u8(0); },
    done() { const out = new Uint8Array(len); let o = 0; for (const p of parts) { out.set(p, o); o += p.length; } return out; },
  };
}
function utf8(s) {
  const out = [];
  for (const ch of s) {
    const c = ch.codePointAt(0);
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
    else out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  return Uint8Array.from(out);
}
// float32 bits for the few constants used (exact: 0.25 steps), without typed-array endianness questions
function floatBits(v) {
  const dv = new DataView(new ArrayBuffer(4)); dv.setFloat32(0, v, false); return dv.getUint32(0, false);
}
function colour(n, hex, nb) {
  const h = hex.replace('#', '');
  nb.open(n); nb.short('R', parseInt(h.slice(0, 2), 16)); nb.short('G', parseInt(h.slice(2, 4), 16)); nb.short('B', parseInt(h.slice(4, 6), 16)); nb.close();
}

function toNBT(world) {
  const { recipe, blocks, spawn } = world;
  const p = PALETTES[recipe.choices.palette];
  const R = rng(hash(recipe.seed, 0x55554944));
  const uuid = new Uint8Array(16); for (let i = 0; i < 16; i++) uuid[i] = R.next() & 255;
  const nb = nbtWriter();
  nb.open('ClassicWorld');
  nb.byte('FormatVersion', 1);
  nb.string('Name', title(recipe));
  nb.bytes('UUID', uuid);
  nb.short('X', W); nb.short('Y', H); nb.short('Z', L);
  nb.open('Spawn'); nb.short('X', spawn.x); nb.short('Y', spawn.y); nb.short('Z', spawn.z); nb.byte('H', spawn.yaw); nb.byte('P', spawn.pitch); nb.close();
  nb.bytes('BlockArray', blocks);
  nb.open('Metadata'); nb.open('CPE');
  nb.open('EnvWeatherType'); nb.byte('WeatherType', 0); nb.close();
  nb.open('EnvColors'); for (const key of ['Sky', 'Fog', 'Cloud', 'Sunlight', 'Ambient']) colour(key, p.env[key], nb); nb.close();
  nb.open('EnvMapAspect');
  nb.short('EdgeBlock', p.edge); nb.short('SideBlock', p.under);
  nb.int('EdgeHeight', G); nb.int('CloudsHeight', 96); nb.float('CloudsSpeed', 0.25); nb.byte('ExpFog', 0);
  nb.close();
  if (world.defs && world.defs.length) {   // the world's own blocks, written as ClassiCube writes them
    nb.open('BlockDefinitions');
    for (const d of world.defs) {
      nb.open('Block' + d.id.toString(16).toUpperCase().padStart(4, '0'));
      nb.byte('ID', d.id); nb.short('ID2', d.id); nb.byte('CollideType', d.collide); nb.float('Speed', d.speed);
      nb.bytes('Textures', Uint8Array.from([...d.textures, 0, 0, 0, 0, 0, 0]));
      nb.byte('TransmitsLight', d.transmitsLight); nb.byte('WalkSound', d.walkSound); nb.byte('FullBright', d.fullBright);
      nb.byte('Shape', d.shape); nb.byte('BlockDraw', d.draw);
      nb.bytes('Fog', Uint8Array.from(d.fog)); nb.bytes('Coords', Uint8Array.from([0, 0, 0, 16, 16, 16]));
      nb.string('Name', d.name);
      nb.close();
    }
    nb.close();
  }
  nb.close(); nb.close();
  nb.close();
  return nb.done();
}

// ---- gzip: a small deflate of our own (LZ77 with fixed Huffman codes), so the bytes are the same everywhere ----
const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function crc32(data) { let c = 0xFFFFFFFF; for (let i = 0; i < data.length; i++) c = CRC[(c ^ data[i]) & 255] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; }

const LEN_BASE = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
const LEN_EXTRA = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
const DIST_BASE = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577];
const DIST_EXTRA = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
const LEN_CODE = new Uint16Array(259); { let c = 0; for (let l = 3; l <= 258; l++) { while (c < 28 && LEN_BASE[c + 1] <= l) c++; LEN_CODE[l] = c; } }
function distCode(d) { let lo = 0, hi = 29; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (DIST_BASE[m] <= d) lo = m; else hi = m - 1; } return lo; }

function deflateFixed(data) {
  const out = []; let bitBuf = 0, bitCnt = 0;
  const bits = (v, n) => { bitBuf |= v << bitCnt; bitCnt += n; while (bitCnt >= 8) { out.push(bitBuf & 255); bitBuf >>>= 8; bitCnt -= 8; } };
  const rev = (v, n) => { let r = 0; for (let i = 0; i < n; i++) { r = (r << 1) | (v & 1); v >>= 1; } return r; };
  const lit = (sym) => {   // fixed Huffman codes, sent most significant bit first
    if (sym < 144) bits(rev(0x30 + sym, 8), 8);
    else if (sym < 256) bits(rev(0x190 + sym - 144, 9), 9);
    else if (sym < 280) bits(rev(sym - 256, 7), 7);
    else bits(rev(0xC0 + sym - 280, 8), 8);
  };
  bits(1, 1); bits(1, 2);   // one final block, fixed codes
  const WIN = 32768, HBITS = 15, HSIZE = 1 << HBITS, MAXCHAIN = 24;
  const head = new Int32Array(HSIZE).fill(-1), prev = new Int32Array(WIN);
  const n = data.length;
  const h3 = (i) => ((data[i] << 10) ^ (data[i + 1] << 5) ^ data[i + 2]) & (HSIZE - 1);
  const insert = (i) => { if (i + 2 < n) { const h = h3(i); prev[i & (WIN - 1)] = head[h]; head[h] = i; } };
  let i = 0;
  while (i < n) {
    let bestLen = 0, bestDist = 0;
    if (i + 2 < n) {
      let cand = head[h3(i)], chain = MAXCHAIN;
      const maxLen = Math.min(258, n - i);
      while (cand >= 0 && i - cand <= WIN && chain-- > 0) {
        if (data[cand + bestLen] === data[i + bestLen]) {
          let l = 0; while (l < maxLen && data[cand + l] === data[i + l]) l++;
          if (l > bestLen) { bestLen = l; bestDist = i - cand; if (l === maxLen) break; }
        }
        const nx = prev[cand & (WIN - 1)];
        if (nx >= cand) break;
        cand = nx;
      }
    }
    if (bestLen >= 3) {
      const lc = LEN_CODE[bestLen]; lit(257 + lc); if (LEN_EXTRA[lc]) bits(bestLen - LEN_BASE[lc], LEN_EXTRA[lc]);
      const dc = distCode(bestDist); bits(rev(dc, 5), 5); if (DIST_EXTRA[dc]) bits(bestDist - DIST_BASE[dc], DIST_EXTRA[dc]);
      for (let j = 0; j < bestLen; j++) insert(i + j);
      i += bestLen;
    } else { lit(data[i]); insert(i); i++; }
  }
  lit(256);
  if (bitCnt > 0) out.push(bitBuf & 255);
  return Uint8Array.from(out);
}

function gzip(data) {
  const body = deflateFixed(data);
  const crc = crc32(data), size = data.length >>> 0;
  const out = new Uint8Array(10 + body.length + 8);
  out.set([0x1f, 0x8b, 8, 0, 0, 0, 0, 0, 0, 255], 0);
  out.set(body, 10);
  const t = 10 + body.length;
  out[t] = crc & 255; out[t + 1] = (crc >>> 8) & 255; out[t + 2] = (crc >>> 16) & 255; out[t + 3] = crc >>> 24;
  out[t + 4] = size & 255; out[t + 5] = (size >>> 8) & 255; out[t + 6] = (size >>> 16) & 255; out[t + 7] = size >>> 24;
  return out;
}

// ---- the whole roll: recipe in, .cw bytes out ----
function roll(recipe) {
  const world = build(recipe);
  const nbt = toNBT(world);
  return { recipe: world.recipe, title: title(world.recipe), cw: gzip(nbt), blocks: world.blocks, spawn: world.spawn, settings: world.settings };
}

// ---- where "Walk in" puts the player (stage 3, S3-4; not part of the world: roll() and every world's bytes are
// untouched, so this can change without a new version). Takes roll()'s (or build()'s) result; gives a place in
// ClassiCube's units: x, y (the feet), z in blocks, yaw and pitch in degrees (yaw 0 north, 90 east; pitch below 0
// looks up). Rivers: on dry ground just inside the ring path, on the arm nearest the south, facing the centre, so
// the valley, its river and the mountain's falls lie ahead (owner, Dec 8: spot B on mandala-s3-arrival-r1.png).
// Every other family: the world's own spawn (the ring path at the south, facing the centre), which is open.
function arrival(rolled) {
  const r = normalise(rolled.recipe), sp = rolled.spawn;
  const own = { x: sp.x + 0.5, y: sp.y, z: sp.z + 0.5, yaw: 0, pitch: 0 };
  if (r.choices.family !== 'rivers') return own;
  const n = r.choices.points, S = TURN / n, i = Math.floor((QTR + S / 2 - 1) / S);  // nearest the south (a tie: east of it)
  const a = i * S, b = rolled.blocks;
  const at = (x, y, z) => b[(y * L + z) * W + x];
  const wet = (v) => v === 8 || v === B.WATER || v === B.ICE || v === B.FALL;
  const open = (v) => v === B.AIR || v === B.SNOW;   // snow is a thin layer, walked through
  const tryAt = (along) => {
    const x = (2 * along * cosT(a) + 255 * 16384) >> 15, z = (2 * along * sinT(a) + 255 * 16384) >> 15;
    let y = H - 1; while (y > 0 && open(at(x, y, z))) y--;
    const top = at(x, y, z);
    if (wet(top) || top === B.LEAVES || top === B.LOG || y + 3 >= H) return null;
    if (!open(at(x, y + 1, z)) || !open(at(x, y + 2, z))) return null;
    return { x: x + 0.5, y: y + 1, z: z + 0.5, yaw: (idiv(a * 360, TURN) + 270) % 360, pitch: -8 };
  };
  for (let d = 0; d <= 40; d++) {                                // from 20 blocks inside the ring: out to the ring, then in
    const along = d <= 14 ? RIM - 20 + d : RIM - 20 - (d - 14);
    const got = tryAt(along);
    if (got) return got;
  }
  return own;
}

// For the checks: the folded place of a column.
const _test = { place, iatan2, isqrt, cosT, sinT, TURN, G, RIM, rivers: FAMILY_DRAW.rivers };

window.MandalaGen = { GENERATOR, VERSION, SIZE, BLOCKS, PALETTES, FAMILIES, CHOICES, normalise, title, build, toNBT, gzip, roll, arrival, _test };
})();
