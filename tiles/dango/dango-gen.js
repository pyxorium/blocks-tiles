// Dango Blocks: the world generator, dango/dango.js made a plain script by make_tile.py (each
// "export " taken off; nothing else changed). Sets window.MandalaGen.
(function () {
'use strict';
// Dango Blocks: the world generator (stage 2: the Meadow, the Woods, the Cove, and both houses).
//
//   roll({ seed: 4417, choices: { land: 'meadow', colour: 'mint' } })                      the tea room in the middle (DG51)
//   roll({ seed: seedFromHatchDate('2026-11-23T15:39:06.585Z'), choices: { … } }, house)     a pet's home: its room's house
//
// Two parts. The LAND comes from the recipe alone (seed, land, colour). The HOUSE is a second input, set into the land:
//   { kind: 'tea' }                                                       the tea room (the default)
//   { kind: 'room', things: { 'floor-left': 'tv', 'desk-1': 'comicStack', 'desk-2': 'controller' } }
//                                                                         a pet's room: Atmochi's place names and item names
// so a room rearranged in Atmochi leaves the land as it was, block for block, outside the house's own plot.
// The colour changes the haze and clouds only (DG55); which pack is shown (dango-mint…) follows it.
//
// The same input always gives the same bytes: in Node, Chrome, Safari and on phones. Whole-number maths only, as in
// mandala/mandala.js, whose number helpers, file writer and gzip are copied here word for word (that file's version 1 is
// frozen and stays untouched). VERSION 1 HERE IS FROZEN TOO (Dec 26 2026, ccdacda): any change to a land, colour or number is a version 2.
//
// Rules the land keeps (dango/test/dango.test.mjs checks them):
//   - no water block has air beside or below it (the game's physics would spread it);
//   - natural ground steps one block at a time, so the pet can hop up all of it;
//   - from where you arrive, the house is in clear view; you can walk from there through the door, to the pond (the Cove: to
//     the water's edge) and to the world's special feature (the Cove's arch and island are in the sea: in view from the door). build() rolls the details again (never the seed's look: side, size, feature) until so;
//   - nothing fades while you play: the game turns shaded grass to dirt, removes shaded flowers and sunlit mushrooms, and
//     grows saplings, so shaded lawn (and the hills' steps), wild flowers, toadstools and the potted sapling are blocks of the world's own, without physics.
// Coordinates: x east, z south, y up; the block array is [y][z][x], as ClassiCube stores it.

const GENERATOR = 'dango';
const VERSION = 1;
const SIZE = { x: 192, y: 64, z: 192 };   // DG24
const W = 192, H = 64, L = 192;
const G = 24;                 // the ground: the first air block above open, level ground
const C = 96;                 // the house stands in the middle
const RISE = 2;               // you arrive on a little rise, this many blocks up, looking down at the house
const DOOR = { x: C, z: C + 3 };                    // the doorway's column; it faces south

// ---- block ids: ClassiCube's own (0 to 65) ----
const B = {
  AIR: 0, STONE: 1, GRASS: 2, DIRT: 3, COBBLE: 4, PLANKS: 5, SAPLING: 6, BEDROCK: 7, WATER: 9 /* still */,
  SAND: 12, GRAVEL: 13, LOG: 17, LEAVES: 18, GLASS: 20, DANDELION: 37, ROSE: 38, SLAB: 44, BRICK: 45, BOOKSHELF: 47,
  MOSSY: 48, CRATE: 64, STONE_BRICK: 65,
  LAMP: 66,                   // Thunderbird Blocks' own light block (the pack's skewer): the same definition as the game's
};

// ---- the world's own blocks, defined in its file (CPE BlockDefinitions) so they travel with it (DG53) ----
// ids 100 to 213; no other tile uses them (Thunderbird Blocks 66 to 68, Mandala Blocks 80). The pictures are the Dango
// pack's slots 112 to 200 (build/make_dango.py, SLOTS), empty in the other packs. THESE NUMBERS ARE SAVED IN EVERY WORLD:
// add to the end, never renumber. faces: [top, bottom, west, east, north, south]. nudge 6: the game draws each plant up to
// three pixels off the middle of its block, so wild flowers don't stand in rows.
const SLOT = {}; ['wall', 'skirt', 'floor', 'tvf', 'tvs', 'tvt', 'ant', 'dlf', 'dt', 'ds', 'drf', 'cs', 'ct', 'gt', 'gs', 'ceil',
  'boards', 'mat', 'mside', 'cushA', 'cushB', 'tt', 'tl', 'tm', 'tr', 'te', 'pot', 'ps', 'pt', 'vs', 'vt', 'cs2', 'ct2', 'leafu', 'green', 'greenu', 'ladder',
  'fire1', 'fire2', 'fire3', 'win', 'stain', 'rug1', 'rug2', 'rug3', 'rug4', 'rug5', 'rug6', 'bk1', 'bk2', 'bk3', 'shelf',
  'lamp1', 'lamp2', 'lamp3', 'quill', 'rec1', 'rec2', 'type1', 'type2', 'type3', 'jar1', 'jar2', 'mug1', 'mug2', 'mug3',
  'plant', 'sunny', 'guitar', 'pad1', 'pad2', 'walnut', 'chkMint', 'chkRose', 'chkDiner', 'plaidNavy', 'plaidRed', 'carpet', 'comb', 'weave',
  'panel', 'strPeach', 'strButter', 'strLilac', 'knit', 'tileWhite', 'tileSky', 'stars', 'hearts'].forEach((k, i) => { SLOT[k] = 112 + i; });
const SLOTS = SLOT;
const PLANK = 4;
const OPAQUE = 0, CUTOUT = 1, LEAFY = 2, SPRITE = 5, SOLID = 2, NONE = 0, CLIMB = 7;
const WOOD = 1, GRASSY = 3, STONY = 4, CLOTH = 7;
const D = (id, name, faces, o = {}) => ({
  id, name, faces: faces.length === 1 ? Array(6).fill(faces[0]) : faces, box: o.box || [0, 0, 0, 16, 16, 16],
  draw: o.draw ?? OPAQUE, collide: o.collide ?? SOLID, light: o.light || 0, nudge: o.nudge || 0, sound: o.sound ?? WOOD,
  shades: o.shades ?? ((o.draw ?? OPAQUE) === OPAQUE && !o.box),
});
// wood outside, `inside` in the room; the edges (seen at the door and windows) are wallpaper, as on the approved mockup
const wallFaces = (inside, side) => { const f = Array(6).fill(SLOT.wall); f[side] = inside; f[side ^ 1] = PLANK; return f; };
const front = (top, side, face) => [top, top, side, side, side, face];     // furniture faces south, into the room
const FLOORS = [['walnut', 'Walnut boards'], ['chkMint', 'Mint checks'], ['chkRose', 'Lilac checks'], ['chkDiner', 'Diner checks'], ['plaidNavy', 'Navy plaid'],
  ['plaidRed', 'Red plaid'], ['carpet', 'Rose carpet'], ['comb', 'Honeycomb tiles'], ['weave', 'Straw matting']];
const PAPERS = [['panel', 'Panelling'], ['strPeach', 'Peach stripes'], ['strButter', 'Butter stripes'], ['strLilac', 'Lilac stripes'], ['knit', 'Red knit'],
  ['tileWhite', 'White tiles'], ['tileSky', 'Sky tiles'], ['stars', 'Night stars'], ['hearts', 'Pink hearts']];
const WAYS = ['N', 'S', 'W', 'E'];
const HOUSE_BLOCKS = [
  // walls: wood outside, wallpaper inside; -N is the wall you see looking north (the game's auto-rotate picks by facing)
  D(100, 'House wall-N', wallFaces(SLOT.wall, 5)), D(101, 'House wall-S', wallFaces(SLOT.wall, 4)),
  D(102, 'House wall-W', wallFaces(SLOT.wall, 3)), D(103, 'House wall-E', wallFaces(SLOT.wall, 2)),
  D(104, 'House wall, skirting-N', wallFaces(SLOT.skirt, 5)), D(105, 'House wall, skirting-S', wallFaces(SLOT.skirt, 4)),
  D(106, 'House wall, skirting-W', wallFaces(SLOT.skirt, 3)), D(107, 'House wall, skirting-E', wallFaces(SLOT.skirt, 2)),
  D(108, 'Cream floor', [SLOT.floor]), D(109, 'Pale boards', [SLOT.boards]),
  D(110, 'Paper ceiling', [SLOT.ceil], { light: 0x80 | 0x40 | 15 }),        // a soft white light (snag: rooms are gloomy)
  D(111, 'Television', front(SLOT.tvt, SLOT.tvs, SLOT.tvf), { box: [1, 0, 1, 15, 16, 15], draw: CUTOUT }),
  D(112, 'Antennas', [SLOT.ant], { box: [0, 0, 8, 16, 16, 9], draw: CUTOUT, collide: NONE }),
  D(113, 'Desk, left', front(SLOT.dt, SLOT.ds, SLOT.dlf), { box: [0, 0, 1, 16, 16, 15], draw: CUTOUT }),
  D(114, 'Desk, right', front(SLOT.dt, SLOT.ds, SLOT.drf), { box: [0, 0, 1, 15, 16, 15], draw: CUTOUT }),
  D(115, 'Comics', front(SLOT.ct, SLOT.cs, SLOT.cs), { box: [4, 0, 4, 12, 6, 12], draw: CUTOUT, sound: CLOTH }),
  D(116, 'Game controller', front(SLOT.gt, SLOT.gs, SLOT.gs), { box: [3, 0, 5, 13, 3, 11], draw: CUTOUT }),
  D(117, 'Tatami', [SLOT.mat, SLOT.mside, SLOT.mside, SLOT.mside, SLOT.mside, SLOT.mside], { box: [0, 0, 0, 16, 8, 16], sound: CLOTH }),
  D(118, 'Round cushion', [SLOT.cushA, SLOT.mside, SLOT.mside, SLOT.mside, SLOT.mside, SLOT.mside], { box: [0, 0, 0, 16, 9, 16], sound: CLOTH }),
  D(119, 'Round cushion, second', [SLOT.cushB, SLOT.mside, SLOT.mside, SLOT.mside, SLOT.mside, SLOT.mside], { box: [0, 0, 0, 16, 9, 16], sound: CLOTH }),
  D(120, 'Low table, left', [SLOT.tt, SLOT.tt, SLOT.te, SLOT.te, SLOT.tl, SLOT.tl], { box: [0, 0, 1, 16, 16, 15], draw: CUTOUT }),
  D(121, 'Low table, middle', [SLOT.tt, SLOT.tt, SLOT.te, SLOT.te, SLOT.tm, SLOT.tm], { box: [0, 0, 1, 16, 16, 15], draw: CUTOUT }),
  D(122, 'Low table, right', [SLOT.tt, SLOT.tt, SLOT.te, SLOT.te, SLOT.tr, SLOT.tr], { box: [0, 0, 1, 16, 16, 15], draw: CUTOUT }),
  D(123, 'Teapot', [SLOT.pot], { draw: SPRITE, collide: NONE, sound: STONY }),
  D(124, 'Plate of dango', front(SLOT.pt, SLOT.ps, SLOT.ps), { box: [1, 0, 1, 15, 2, 15], draw: CUTOUT, sound: STONY }),
  D(125, 'Tea cup', front(SLOT.ct2, SLOT.cs2, SLOT.cs2), { box: [5, 0, 5, 10, 4, 10], draw: CUTOUT, sound: STONY }),
  D(126, 'Planter', front(SLOT.vt, SLOT.vs, SLOT.vs), { box: [2, 0, 2, 14, 16, 14], draw: CUTOUT, sound: STONY }),
  // plants and lawn that stay as they are (no physics)
  D(127, 'Potted blossom', [15], { draw: SPRITE, collide: NONE, sound: GRASSY }),
  D(128, 'Toadstool', [28], { draw: SPRITE, collide: NONE, sound: GRASSY, nudge: 6 }),
  D(129, 'Little mushroom', [29], { draw: SPRITE, collide: NONE, sound: GRASSY, nudge: 6 }),
  D(130, 'Soft lawn', [0, 2, 0, 0, 0, 0], { sound: GRASSY }),        // green on its sides too: the steps of the hills
  D(131, 'Meadow flower', [12], { draw: SPRITE, collide: NONE, sound: GRASSY, nudge: 6 }),
  D(132, 'Little meadow flower', [13], { draw: SPRITE, collide: NONE, sound: GRASSY, nudge: 6 }),
  // round 2: leaves with a lighter underside (the game darkens bottom faces; DG69), and a ladder (hold jump to climb).
  // -N is the ladder you see looking north, as for the walls
  D(133, 'Blossom leaves', [22, SLOT.leafu, 22, 22, 22, 22], { draw: LEAFY, sound: GRASSY }),
  D(134, 'Green leaves', [SLOT.green, SLOT.greenu, SLOT.green, SLOT.green, SLOT.green, SLOT.green], { draw: LEAFY, sound: GRASSY }),
  ...[['N', [0, 0, 0, 16, 16, 2]], ['S', [0, 0, 14, 16, 16, 16]], ['W', [0, 0, 0, 2, 16, 16]], ['E', [14, 0, 0, 16, 16, 16]]].map(([way, box], i) =>
    D(135 + i, 'Ladder-' + way, [SLOT.ladder], { box, draw: CUTOUT, collide: CLIMB })),
  // stage 3 (DG83): more furniture. A rug is laid into the floor, so things can stand on it
  D(139, 'Fireplace', [SLOT.fire3, SLOT.fire3, SLOT.fire2, SLOT.fire2, SLOT.fire2, SLOT.fire1], { box: [0, 0, 0, 16, 16, 12], light: 0x80 | 12, sound: STONY }),
  D(140, 'Window', [SLOT.shelf, SLOT.shelf, SLOT.win, SLOT.win, SLOT.win, SLOT.win], { draw: CUTOUT }),
  D(141, 'Coloured glass', [SLOT.stain], { light: 0x80 | 6, shades: false }),
  ...['back left', 'back middle', 'back right', 'front left', 'front middle', 'front right'].map((n, i) =>
    D(142 + i, `Rug, ${n}`, [SLOT.rug1 + i, PLANK, PLANK, PLANK, PLANK, PLANK], { sound: CLOTH })),
  D(148, 'Bookcase, top', front(SLOT.bk3, SLOT.bk3, SLOT.bk1), { box: [0, 0, 0, 16, 16, 11] }),
  D(149, 'Bookcase, bottom', front(SLOT.bk3, SLOT.bk3, SLOT.bk2), { box: [0, 0, 0, 16, 16, 11] }),
  ...[[0, 13, 0, 16, 16, 9], [0, 13, 7, 16, 16, 16], [0, 13, 0, 9, 16, 16], [7, 13, 0, 16, 16, 16]].map((box, i) => D(150 + i, 'Wall shelf-' + WAYS[i], [SLOT.shelf], { box })),
  D(154, 'Tall lamp, foot', [SLOT.lamp1], { draw: SPRITE, collide: NONE }), D(155, 'Tall lamp, shade', [SLOT.lamp2], { draw: SPRITE, collide: NONE, light: 0x80 | 13 }),
  D(156, 'Table lamp', [SLOT.lamp3], { draw: SPRITE, collide: NONE, light: 0x80 | 11 }),
  D(157, 'Quill and ink', [SLOT.quill], { draw: SPRITE, collide: NONE }),
  D(158, 'Record player', front(SLOT.rec1, SLOT.rec2, SLOT.rec2), { box: [2, 0, 2, 14, 5, 14], draw: CUTOUT }),
  D(159, 'Typewriter', front(SLOT.type2, SLOT.type3, SLOT.type1), { box: [2, 0, 3, 14, 8, 13], draw: CUTOUT }),
  D(160, 'Cookie jar', front(SLOT.jar2, SLOT.jar1, SLOT.jar1), { box: [4, 0, 4, 12, 10, 12], draw: CUTOUT, sound: STONY }),
  D(161, 'Mug', front(SLOT.mug2, SLOT.mug3, SLOT.mug1), { box: [5, 0, 5, 12, 6, 10], draw: CUTOUT, sound: STONY }),
  D(162, 'Potted plant', [SLOT.plant], { draw: SPRITE, collide: NONE, sound: GRASSY }), D(163, 'Potted sunflower', [SLOT.sunny], { draw: SPRITE, collide: NONE, sound: GRASSY }),
  D(164, 'Guitar', [SLOT.guitar], { box: [0, 0, 8, 16, 16, 9], draw: CUTOUT, collide: NONE }),
  D(165, 'Floor cushion', [SLOT.pad1, SLOT.pad1, SLOT.pad2, SLOT.pad2, SLOT.pad2, SLOT.pad2], { box: [1, 0, 1, 15, 5, 15], sound: CLOTH }),
  D(166, 'Small table', [SLOT.fire3, SLOT.fire3, SLOT.ds, SLOT.ds, SLOT.ds, SLOT.ds], { box: [1, 0, 1, 15, 16, 15], draw: CUTOUT }),
  D(167, 'Long table, left', front(SLOT.dt, SLOT.ds, SLOT.ds), { box: [0, 0, 1, 16, 16, 15], draw: CUTOUT }),
  D(168, 'Long table, right', front(SLOT.dt, SLOT.ds, SLOT.drf), { box: [0, 0, 1, 15, 16, 15], draw: CUTOUT }),
  // floors and wall patterns (DG85): 169 to 177, then four ways of each paper from 178
  ...FLOORS.map(([k, n], i) => D(169 + i, n, [SLOT[k]], { sound: k === 'walnut' ? WOOD : k.startsWith('plaid') || k === 'carpet' || k === 'weave' ? CLOTH : STONY })),
  ...PAPERS.flatMap(([k, n], i) => WAYS.map((way, j) => {
    const f = Array(6).fill(SLOT[k]); f[5 - j] = SLOT[k]; f[(5 - j) ^ 1] = PLANK; return D(178 + i * 4 + j, `${n}-${way}`, f); })),
];
const FLOOR_ID = Object.fromEntries(FLOORS.map(([k], i) => [k, 169 + i]));
const PAPER_ID = Object.fromEntries(PAPERS.map(([k], i) => [k, Object.fromEntries(WAYS.map((way, j) => [way, 178 + i * 4 + j]))]));
const LAMP_BLOCK = D(66, 'Torch', [96], { draw: SPRITE, collide: NONE, light: 0x80 | 14 });   // as the game defines it itself
const H_ = { WALL: { N: 100, S: 101, W: 102, E: 103 }, SKIRT: { N: 104, S: 105, W: 106, E: 107 }, FLOOR: 108, BOARDS: 109, CEIL: 110,
  TV: 111, ANT: 112, DESK_L: 113, DESK_R: 114, COMICS: 115, PAD: 116, MAT: 117, CUSH_A: 118, CUSH_B: 119, TABLE_L: 120, TABLE_M: 121,
  TABLE_R: 122, POT: 123, PLATE: 124, CUP: 125, PLANTER: 126, POTTED: 127, TOADSTOOL: 128, MUSHROOM: 129, LAWN: 130, FLOWER: 131, SMALL: 132, BLOSSOM: 133, GREEN: 134, LADDER_N: 135, LADDER_S: 136, LADDER_W: 137, LADDER_E: 138 };
const BLOCKS = { ...B, ...H_ };
const DEF = new Map([...HOUSE_BLOCKS, LAMP_BLOCK].map((d) => [d.id, d]));
const PLANTS = new Set([B.SAPLING, B.DANDELION, B.ROSE]);
const passable = (b) => b === B.AIR || PLANTS.has(b) || (DEF.has(b) && DEF.get(b).collide === NONE);
const shades = (b) => (DEF.has(b) ? DEF.get(b).shades : b !== B.AIR && b !== B.GLASS && b !== B.LEAVES && b !== B.WATER && !PLANTS.has(b));

// ---- the colours (Atmochi's seven, and the dango's own) and the sky ----
const COLOURS = {
  dango: { label: 'Dango', accent: '#f9bdd0' }, lavender: { label: 'Lavender', accent: '#cdb6f4' }, mint: { label: 'Mint', accent: '#97dfc6' },
  peach: { label: 'Peach', accent: '#fdbd98' }, sky: { label: 'Sky', accent: '#a3d1f8' }, butter: { label: 'Butter', accent: '#f9dc85' },
  rose: { label: 'Rose', accent: '#f698ad' }, ink: { label: 'Ink', accent: '#9d8dd8' },
};
function mixHex(a, b, n) {      // n hundredths of the way from a to b, in whole numbers
  let out = '#';
  for (let i = 1; i < 7; i += 2) { const p = parseInt(a.slice(i, i + 2), 16), q = parseInt(b.slice(i, i + 2), 16); out += idiv(p * (100 - n) + q * n + 50, 100).toString(16).padStart(2, '0'); }
  return out;
}
// One soft sky for all; the haze and clouds lean towards the colour; the sunlight and shade are the same for everyone (DG55).
function skyOf(colour) {
  const a = COLOURS[colour].accent;
  return { Sky: '#bcdff6', Fog: mixHex('#f3f3f0', a, 34), Cloud: mixHex('#ffffff', a, 30), Sunlight: '#fffefa', Ambient: '#a09dab' };
}

// ---- the lands and their special features (DG25, DG54, DG70, DG74) ----
const FEATURES = {
  ring: 'a mushroom ring', field: 'a flower field', blossom: 'a big blossom tree on a hill', stones: 'stepping stones across the pond', lookout: 'a lookout',
  treehouse: 'a treehouse', stream: 'a stream with a bridge', lanterns: 'a lantern glade',
  jetty: 'a jetty', pools: 'rock pools', arch: 'a rock arch in the sea', island: 'a tiny island',
};
const LANDS = {
  meadow: { label: 'Meadow', features: ['ring', 'field', 'blossom', 'stones', 'lookout'] },
  woods: { label: 'Woods', features: ['ring', 'treehouse', 'stream', 'lanterns'] },
  cove: { label: 'Cove', features: ['jetty', 'pools', 'arch', 'island'] },
};
const SEA = G - 2;            // the Cove's sea: the first air block above the water

// The table the "New world" screen draws its buttons from (as Mandala Blocks' CHOICES).
const CHOICES = {
  generator: GENERATOR, version: VERSION,
  choices: [
    { id: 'land', label: 'Land', options: Object.keys(LANDS).map((k) => ({ id: k, label: LANDS[k].label })) },
    { id: 'colour', label: 'Colour', options: Object.keys(COLOURS).map((k) => ({ id: k, label: COLOURS[k].label })) },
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

// The one Meadow everyone without a pet starts in (owner, Dec 26: A of six, the pond beside the path and the big blossom tree).
const START_RECIPE = { generator: GENERATOR, version: VERSION, seed: 64, choices: { land: 'meadow', colour: 'dango' } };

// A pet's own seed: its hatch date, letter by letter (DG9). 0 to 2147483647, as a typed seed.
function seedFromHatchDate(iso) { return hash(strHash(String(iso)), 0x44414e47) & 0x7fffffff; }

// ---- checking a recipe and a house ----
function normalise(recipe) {
  const c = (recipe && recipe.choices) || {};
  const land = Object.hasOwn(LANDS, c.land) ? c.land : 'meadow';
  const colour = Object.hasOwn(COLOURS, c.colour) ? c.colour : 'dango';
  const seed = Number.isInteger(recipe && recipe.seed) ? recipe.seed & 0x7fffffff : 1;
  return { generator: GENERATOR, version: VERSION, seed, choices: { land, colour } };
}
function title(recipe) {
  const r = normalise(recipe);
  return `${LANDS[r.choices.land].label} · ${COLOURS[r.choices.colour].label} · seed ${r.seed}`;
}

// ---- the world being built ----
function makeWorld() {
  const blocks = new Uint8Array(W * H * L);
  const idx = (x, y, z) => (y * L + z) * W + x;
  const inside = (x, y, z) => x >= 0 && x < W && y >= 0 && y < H && z >= 0 && z < L;
  return {
    blocks,
    set(x, y, z, b) { if (inside(x, y, z)) blocks[idx(x, y, z)] = b; },
    get(x, y, z) { return inside(x, y, z) ? blocks[idx(x, y, z)] : 0; },
  };
}
const dist2 = (x, z, a, b) => (x - a) * (x - a) + (z - b) * (z - b);
const away = (a, b) => { const d = Math.abs(a - b) % TURN; return Math.min(d, TURN - d); };      // between two angles, in steps
const along = (from, angle, d) => ({ x: from.x + ((d * cosT(angle) + 8192) >> 14), z: from.z + ((d * sinT(angle) + 8192) >> 14) });
function toSegment(x, z, p, q) {                    // distance from a column to a line between two, in half-blocks
  const ux = q.x - p.x, uz = q.z - p.z, l2 = ux * ux + uz * uz;
  let t = l2 ? idiv(((x - p.x) * ux + (z - p.z) * uz) * 1024, l2) : 0; t = Math.max(0, Math.min(1024, t));
  const dx = (x - p.x) * 1024 - ux * t, dz = (z - p.z) * 1024 - uz * t;
  return isqrt(idiv(dx * dx + dz * dz, 262144));
}
const ramp = (v, lo, hi) => (v <= lo ? 0 : v >= hi ? 1024 : idiv((v - lo) * 1024, hi - lo));   // 0 at lo, 1024 at hi
function bend(a, b, c, step) {                      // points along a curve from a to c, pulled towards b
  const n = Math.max(8, 2 * (Math.abs(a.x - b.x) + Math.abs(a.z - b.z) + Math.abs(c.x - b.x) + Math.abs(c.z - b.z))), out = [];
  for (let t = 0; t <= n; t++) {
    const u = n - t, f = (k) => idiv(2 * (u * u * a[k] + 2 * t * u * b[k] + t * t * c[k]) + n * n, 2 * n * n);
    const p = { x: f('x'), z: f('z') }, last = out[out.length - 1];
    if (!last || last.x !== p.x || last.z !== p.z) out.push(p);
  }
  return out;
}

// ---- what the seed decides (DG54): the same ingredients, arranged differently ----
const SOUTH = QTR;
function rollMeadow(seed, tries) {
  const R = rng(hash(seed, strHash('meadow')));     // the look: never changes with tries
  const feature = R.pick(LANDS.meadow.features);
  const lean = R.int(-280, 280);                    // you come from one side, never straight at the door: 14 to 33 degrees
  const arriveAt = SOUTH + (lean < 0 ? -1 : 1) * (120 + idiv(Math.abs(lean) * 160, 280));
  const sides = [0, 384, 1152, 1536, 1920, 2688].filter((a) => away(a, arriveAt) >= 460);     // E, SE, SW, W, NW, NE
  const pondAt = R.pick(sides) + R.int(-70, 70);
  const pondSize = feature === 'stones' ? R.int(9, 11) : R.int(6, 10);
  const roll_ = R.int(0, 3);                        // how much the hills roll: nearly flat, soft, rolling, proper hills
  const rise = [R.int(2, 3), R.int(5, 6), R.int(8, 9), R.int(12, 14)][roll_];
  const S = rng(hash(seed, strHash('meadow'), 77, tries));   // the details: rolled again if the world doesn't pass
  const spots = []; for (let a = 0; a < TURN; a += 128) if (away(a, pondAt) >= 620 && away(a, arriveAt) >= 420) spots.push(a);
  return {
    feature, arriveAt, pondAt, pondSize, rise,
    arriveFar: S.int(22, 26), pondFar: pondSize + S.int(13, 17),
    pondLong: S.int(60, 230), pondTurn: S.int(0, TURN - 1), pondWob: S.int(40, 130), pondWobTurn: S.int(0, TURN - 1),
    featureAt: S.pick(spots) + S.int(-50, 50),
    featureFar: feature === 'ring' ? S.int(24, 32) : feature === 'field' ? S.int(28, 38) : S.int(38, 48),
    sway: S.int(-9, 9), sway2: S.int(-10, 10), trees: S.int(34, 48), land: S.next(), scatter: S.next(),
  };
}

// ---- the Meadow ----
function meadow(w, k, house) {
  const home = { x: C, z: C }, gate = { x: DOOR.x, z: DOOR.z + 1 };
  const start = along(gate, k.arriveAt, k.arriveFar), pond = along(home, k.pondAt, k.pondFar);
  const isStones = k.feature === 'stones';
  const spot = isStones ? along(home, k.pondAt, k.pondFar + k.pondSize + 6) : along(home, k.featureAt, k.featureFar);
  const pondEdge = (x, z) => {                      // how far inside the pond, in 1/16 blocks (below 0: outside)
    const dx = x - pond.x, dz = z - pond.z, r = isqrt((dx * dx + dz * dz) * 256);
    if (r > k.pondSize * 22 + 280) return -999;     // well away from it
    const a = iatan2(dz, dx);
    return k.pondSize * 16 + ((k.pondSize * (k.pondLong * cosT(2 * a - k.pondTurn) + k.pondWob * cosT(3 * a + k.pondWobTurn))) >> 20) - r;
  };

  // the ground: soft hills, level round the house, the pond, the way in and the map's edge
  const h = new Int16Array(W * L);
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const wx = x + ((noise2(k.land + 20, x, z, 34) - 512) >> 5), wz = z + ((noise2(k.land + 21, x, z, 34) - 512) >> 5);   // bent a little, so
    const n = idiv(noise2(k.land, wx, wz, 46) * 3 + noise2(k.land + 9, wx, wz, 23), 4);                              // no hill has a straight side
    const edge = Math.min(x, z, W - 1 - x, L - 1 - z), far = isqrt(dist2(wx, wz, C, C));
    let m = Math.min(ramp(isqrt(dist2(x, z, home.x, home.z) * 4), 34, 100), ramp(edge, 3, 12), ramp(96 - far + ((wx - x) >> 1), 4, 34), ramp(toSegment(x, z, gate, start), 12, 44), ramp(-pondEdge(x, z), 40, 256));
    if (k.feature === 'ring') m = Math.min(m, ramp(isqrt(dist2(x, z, spot.x, spot.z) * 4), 14, 40));
    let up = idiv(Math.max(0, n - 330) * k.rise * m, 560 * 1024);
    if (k.feature === 'blossom' || k.feature === 'lookout') {   // a hill of its own
      const tree = k.feature === 'blossom', d = isqrt(dist2(x, z, spot.x, spot.z) * 256);
      up = Math.max(up, (tree ? 8 : 5) - idiv(Math.max(0, d - (tree ? 52 : 140)), tree ? 31 : 26));
    }
    up = Math.max(up, RISE - idiv(Math.max(0, isqrt(dist2(x, z, start.x, start.z) * 256) - 44), 40));    // the little rise you arrive on
    h[z * W + x] = G + Math.max(0, Math.min(18, up));
  }
  for (const [from, step] of [[0, 1], [W * L - 1, -1]]) {        // no step higher than one block (two sweeps are enough)
    for (let i = 0, c = from; i < W * L; i++, c += step) {
      const x = c % W, z = idiv(c, W), px = x - step, pz = z - step;
      if (px >= 0 && px < W) h[c] = Math.min(h[c], h[z * W + px] + 1);
      if (pz >= 0 && pz < L) h[c] = Math.min(h[c], h[pz * W + x] + 1);
    }
  }
  const top = (x, z) => h[z * W + x];

  const used = new Uint8Array(W * L);               // 1 path, 2 pond and its bank, 3 the house's plot, 4 the feature
  const mark = (x, z, v) => { if (x >= 0 && x < W && z >= 0 && z < L) used[z * W + x] = v; };
  const at = (x, z) => (x >= 0 && x < W && z >= 0 && z < L ? used[z * W + x] : 9);
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const t = top(x, z);
    w.set(x, 0, z, B.BEDROCK);
    for (let y = 1; y < t - 4; y++) w.set(x, y, z, B.STONE);
    for (let y = t - 4; y < t - 1; y++) w.set(x, y, z, B.DIRT);
    w.set(x, t - 1, z, B.GRASS);
    const e = pondEdge(x, z);
    if (e > 0) {
      const deep = Math.min(3, 1 + (e >> 5));
      for (let y = G - 1; y >= G - deep; y--) w.set(x, y, z, B.WATER);
      w.set(x, G - deep - 1, z, B.SAND); mark(x, z, 2);
    } else if (e > -30 && noise2(k.land + 5, x, z, 7) > 420) { w.set(x, t - 1, z, B.SAND); mark(x, z, 2); }
    else if (e > -30) mark(x, z, 2);
  }

  // the hills' steps are green on their sides (the pack's grass block shows its dirt, which makes far hills look brown)
  for (let z = 1; z < L - 1; z++) for (let x = 1; x < W - 1; x++) {
    const t = top(x, z); if (w.get(x, t - 1, z) !== B.GRASS) continue;
    if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => top(x + a, z + b) < t || w.get(x + a, t - 1, z + b) === B.WATER)) w.set(x, t - 1, z, H_.LAWN);
  }

  // the house's plot
  for (let z = C - 10; z <= C + 5; z++) for (let x = C - 7; x <= C + 7; x++) mark(x, z, 3);

  // the paths
  const pave = (pts, wide, fade) => pts.forEach((p, i) => {
    for (let dz = -2; dz <= 2; dz++) for (let dx = -2; dx <= 2; dx++) {
      const x = p.x + dx, z = p.z + dz, d = dx * dx + dz * dz, v = hash(k.scatter, x, z) % 100;
      if (d > wide || (d === wide && v < 45) || at(x, z) === 9) continue;
      if (fade && v < idiv(100 * i, pts.length)) continue;
      const t = top(x, z), was = w.get(x, t - 1, z);
      if (was !== B.GRASS && was !== B.SAND && was !== H_.LAWN) continue;
      w.set(x, t - 1, z, v % 7 === 0 ? B.STONE_BRICK : B.GRAVEL); mark(x, z, 1);
    }
  });
  const way = bend(gate, { x: gate.x + k.sway, z: gate.z + idiv(k.arriveFar * 6, 10) }, start);
  pave(way, 2);
  const beyond = along(start, k.arriveAt, 30), side = along(start, k.arriveAt, 15);
  pave(bend(start, { x: side.x + k.sway2, z: side.z }, { x: beyond.x - k.sway2, z: beyond.z }), 2, true);
  const shore = (() => {                            // the pond's bank nearest the way in
    let best = null;
    for (const p of way.slice(6)) { const d = dist2(p.x, p.z, pond.x, pond.z); if (!best || d < best.d) best = { d, p }; }
    return best.p;
  })();
  const nearShore = isStones ? along(home, k.pondAt, k.pondFar - k.pondSize - 1) : pond;
  const mid = (a, b, s) => ({ x: idiv(a.x + b.x, 2) + s, z: idiv(a.z + b.z, 2) + s });
  const beside = Math.sign(cosT(k.pondAt)) || 1;    // which side of the house the pond is on
  const round = (to) => ({ x: C + (to.x >= C ? 13 : -13), z: C + 2 });
  const lane = (to, from) => {                      // a lane from the front of the house, round its corner if need be
    if (to.z > C + 6) return bend(from, mid(from, to, k.sway >> 1), to);
    const r = round(to);
    return [...bend(gate, { x: idiv(gate.x + r.x, 2), z: gate.z + 4 }, r), ...bend(r, { x: r.x + (to.x >= C ? 3 : -3), z: idiv(r.z + to.z, 2) }, to)];
  };
  pave(lane(nearShore, shore.z > C + 10 && pond.z > C + 6 ? shore : gate), 1);
  const foot = k.feature === 'lookout' ? { x: spot.x, z: spot.z + (spot.z > C ? -10 : 10) } : spot;      // the lookout: the foot of its stairs
  if (!isStones) pave(lane(foot, gate), 1);

  buildHouse(w, house);

  // the special feature
  const claim = (r) => { for (let z = spot.z - r; z <= spot.z + r; z++) for (let x = spot.x - r; x <= spot.x + r; x++) if (dist2(x, z, spot.x, spot.z) <= r * r && at(x, z) === 0) mark(x, z, 4); };
  const plant = (x, z, b) => { const t = top(x, z); const g = w.get(x, t - 1, z); if ((g === B.GRASS || g === H_.LAWN) && w.get(x, t, z) === B.AIR) w.set(x, t, z, b); };
  const lamp = (x, z) => { const t = top(x, z), g = w.get(x, t - 1, z); if (w.get(x, t, z) === B.AIR && g !== B.WATER && g !== B.AIR) w.set(x, t, z, B.LAMP); };
  let reach = { x: spot.x, z: spot.z };             // where the feature is reached (for the walking check)
  if (k.feature === 'ring') {
    claim(8);
    mushroomRing(w, spot, top, k.scatter);
    reach = { x: spot.x + 1, z: spot.z + 1 };
  } else if (k.feature === 'field') {
    claim(15);
    for (let z = -11; z <= 11; z++) for (let x = -15; x <= 15; x++) {
      const e = x * x * 121 + z * z * 225, X = spot.x + x, Z = spot.z + z;
      if (e > 27225 || at(X, Z) === 9 || at(X, Z) === 2) continue;
      const band = noise2(k.scatter, X, Z, 9), v = hash(k.scatter, X, Z, 5) % 100;
      if (v < (noise2(k.scatter + 8, X, Z, 5) >> 5) + (e < 16000 ? 20 : 4)) plant(X, Z, band > 512 ? H_.FLOWER : H_.SMALL);
    }
    lamp(spot.x - 1, spot.z); lamp(spot.x + 7, spot.z + 3); lamp(spot.x - 8, spot.z - 3);
  } else if (k.feature === 'blossom') {
    claim(9);
    bigTree(w, spot.x, top(spot.x, spot.z), spot.z, k.scatter, top);
    for (let i = 0; i < 26; i++) { const v = hash(k.scatter, 41, i); plant(spot.x + (v % 17) - 8, spot.z + ((v >> 8) % 17) - 8, (v >> 16) % 3 ? H_.FLOWER : H_.SMALL); }
    reach = { x: spot.x + 3, z: spot.z + 3 };
    lamp(spot.x + 3, spot.z - 2); lamp(spot.x - 2, spot.z + 3);
  } else if (k.feature === 'lookout') {
    claim(9);
    reach = lookout(w, spot, top);
  } else {                                          // stepping stones, from the near bank to the far one
    claim(5);
    const far = k.pondFar + k.pondSize * 2;
    for (let d = k.pondFar - k.pondSize * 2, last = -9; d <= far; d++) {
      const p = along(home, k.pondAt, d);
      if (w.get(p.x, G - 1, p.z) !== B.WATER || d - last < 3) continue;
      last = d;
      for (const [x, z] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
        if (w.get(p.x + x, G - 1, p.z + z) !== B.WATER) continue;
        for (let y = G - 1; w.get(p.x + x, y, p.z + z) === B.WATER; y--) w.set(p.x + x, y, p.z + z, y === G - 1 && hash(k.scatter, p.x + x, p.z + z) % 3 === 0 ? B.MOSSY : B.STONE);
      }
    }
    for (let i = 0; i < 22; i++) { const v = hash(k.scatter, 43, i); plant(spot.x + (v % 9) - 4, spot.z + ((v >> 8) % 9) - 4, (v >> 16) % 2 ? H_.FLOWER : H_.SMALL); }
    lamp(spot.x, spot.z);
    reach = nearShore;
  }

  // steps in the paths become half-steps, so you walk up them without a jump
  for (let z = 1; z < L - 1; z++) for (let x = 1; x < W - 1; x++) {
    if (used[z * W + x] !== 1 || w.get(x, top(x, z), z) !== B.AIR) continue;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (used[(z + dz) * W + x + dx] === 1 && top(x + dx, z + dz) === top(x, z) + 1) { w.set(x, top(x, z), z, B.SLAB); break; }
  }

  // the lamps: beside the door, along the way in, by the pond
  lamp(C - 1, DOOR.z + 1); lamp(C + 1, DOOR.z + 1);
  for (let i = 9, s = 1; i < way.length - 5; i += 9, s = -s) {
    const p = way[i], q = way[i - 2], dx = p.x - q.x, dz = p.z - q.z;
    for (let r = 2; r <= 4; r++) { const x = p.x + (Math.abs(dz) >= Math.abs(dx) ? s * r : 0), z = p.z + (Math.abs(dz) >= Math.abs(dx) ? 0 : s * r); if (at(x, z) === 0) { lamp(x, z); mark(x, z, 5); break; } }
  }
  for (const a of [k.pondAt + QTR, k.pondAt - QTR]) for (let d = 3; d < 20; d++) { const p = along(pond, a, d); if (pondEdge(p.x, p.z) < -20) { if (at(p.x, p.z) !== 1) lamp(p.x, p.z); break; } }

  // the garden round the house (as on the approved mockup), then flowers in drifts, thicker near home
  for (const [x, z, b] of [[-2, 5, H_.FLOWER], [-3, 4, H_.SMALL], [-5, 7, H_.FLOWER], [3, 5, H_.FLOWER], [4, 4, H_.SMALL], [5, 8, H_.FLOWER], [-5, 3, H_.FLOWER], [6, 2, H_.SMALL],
    [-6, -2, H_.SMALL], [6, -4, H_.FLOWER], [-4, 9, H_.SMALL], [7, 5, H_.SMALL]]) if (at(C + x, C + z) !== 1) plant(C + x, C + z, b);
  for (let z = 2; z < L - 2; z++) for (let x = 2; x < W - 2; x++) {
    if (at(x, z) === 1 || at(x, z) === 3 || at(x, z) === 4 || at(x, z) === 5) continue;
    const near = idiv(isqrt(dist2(x, z, C, C)), 2), n = noise2(k.scatter + 3, x, z, 11), v = hash(k.scatter, x, z, 9) % 1000;
    if (v < (n > 640 ? Math.max(45, 170 - near * 3) : n > 480 ? 16 : 5)) plant(x, z, noise2(k.scatter + 4, x, z, 17) > 512 ? H_.FLOWER : H_.SMALL);
  }

  // the trees: blossom in loose groves, never on a path, in the pond, or between you and the house as you arrive
  const R = rng(k.scatter), stood = [];
  for (let i = 0; i < 1400 && stood.length < k.trees; i++) {
    const x = R.int(6, W - 7), z = R.int(6, L - 7), big = R.chance(1, 3), v = R.next() % 100;
    const r = isqrt(dist2(x, z, C, C)), n = noise2(k.scatter + 6, x, z, 28);
    if (r < 15 || (r > 62 && v < 62) || (n < 540 && v < 88)) continue;
    if (toSegment(x, z, gate, start) < (big ? 22 : 19) || dist2(x, z, start.x, start.z) < 90) continue;
    if (stood.some((t) => dist2(x, z, t.x, t.z) < (big || t.big ? 42 : 26))) continue;
    let ok = true;
    for (let dz = -3; dz <= 3 && ok; dz++) for (let dx = -3; dx <= 3; dx++) { const u = at(x + dx, z + dz); if (u === 3 || u === 4 || (dx * dx + dz * dz <= 5 && u !== 0)) { ok = false; break; } }
    if (!ok) continue;
    tree(w, x, top(x, z), z, big, hash(k.scatter, x, z)); stood.push({ x, z, big });
  }
  for (let i = 0; i < 40; i++) {                    // a few little mushrooms under the trees
    const t = stood[R.next() % Math.max(1, stood.length)]; if (!t) break;
    const x = t.x + R.int(-2, 2), z = t.z + R.int(-2, 2);
    if ((x !== t.x || z !== t.z) && i % 3 === 0 && at(x, z) === 0 && w.get(x, top(x, z), z) !== B.LOG) { w.set(x, top(x, z), z, i % 2 ? H_.TOADSTOOL : H_.MUSHROOM); }
  }
  return { start, pond, spot, reach, top, shore: nearShore, pondEdge };
}

function mushroomRing(w, spot, top, scatter) {
  for (let z = -6; z <= 6; z++) for (let x = -6; x <= 6; x++) {
    const d = x * x + z * z, v = hash(scatter, 31, x, z) % 10;
    if (d >= 22 && d <= 31) { w.set(spot.x + x, top(spot.x + x, spot.z + z) - 1, spot.z + z, B.GRASS); w.set(spot.x + x, G, spot.z + z, v < 6 ? H_.TOADSTOOL : H_.MUSHROOM); }
    else if (d < 22) { w.set(spot.x + x, G - 1, spot.z + z, B.GRASS); if (d > 4 && v < 2) w.set(spot.x + x, G, spot.z + z, H_.SMALL); }
  }
  for (const [x, z] of [[0, 0], [1, 0], [0, 1], [1, 1]]) w.set(spot.x + x, G - 1, spot.z + z, B.MOSSY);
  w.set(spot.x, G, spot.z, B.LAMP);
  // a gap in the ring, on the side towards the house
  const gx = Math.sign(C - spot.x), gz = Math.sign(C - spot.z);
  for (let i = 3; i <= 6; i++) for (const s of [0, 1]) { const x = spot.x + gx * i * (Math.abs(C - spot.x) >= Math.abs(C - spot.z) ? 1 : 0) + (Math.abs(C - spot.x) >= Math.abs(C - spot.z) ? 0 : s), z = spot.z + gz * i * (Math.abs(C - spot.x) >= Math.abs(C - spot.z) ? 0 : 1) + (Math.abs(C - spot.x) >= Math.abs(C - spot.z) ? s : 0); w.set(x, G, z, B.AIR); }
}
function tree(w, x, y, z, big, s) {
  const tall = big ? 6 + (s % 2) : 5 + (s % 2);
  const radii = big ? [2, 3, 3, 2, 1] : [2, 2, 1, 1], from = y + tall - (big ? 3 : 2);
  for (let i = 0; i < tall; i++) w.set(x, y + i, z, B.LOG);
  radii.forEach((r, i) => {
    for (let dz = -r; dz <= r; dz++) for (let dx = -r; dx <= r; dx++) {
      const cx = Math.abs(dx), cz = Math.abs(dz), v = hash(s, dx, i, dz) % 4;
      if (cx === r && cz === r && (r === 1 ? i === radii.length - 1 || v === 0 : r === 3 || v !== 0)) continue;
      if (r === 3 && cx + cz === 5 && v === 0) continue;
      if (w.get(x + dx, from + i, z + dz) === B.AIR) w.set(x + dx, from + i, z + dz, B.LEAVES);
    }
  });
}
function bigTree(w, x, y, z, s, top) {              // a trunk two by two, and a wide round crown
  for (const [dx, dz] of [[0, 0], [1, 0], [0, 1], [1, 1]]) for (let i = top(x + dx, z + dz) - y; i < 10; i++) w.set(x + dx, y + i, z + dz, B.LOG);
  for (const [dx, dz] of [[-1, 0], [2, 1], [0, 2], [1, -1]]) w.set(x + dx, top(x + dx, z + dz), z + dz, B.LOG);    // roots
  for (let j = -3; j <= 5; j++) for (let dz = -8; dz <= 9; dz++) for (let dx = -8; dx <= 9; dx++) {
    const u = 2 * dx - 1, v = 2 * dz - 1, e = (u * u + v * v) * 25 + j * j * (j < 0 ? 400 : 196) , n = noise2(s + j * 7, x + dx, z + dz, 4);
    if (e + n * 2 < 6100 && w.get(x + dx, y + 9 + j, z + dz) === B.AIR) w.set(x + dx, y + 9 + j, z + dz, B.LEAVES);
  }
}
function lookout(w, spot, top) {                     // a small deck on its hill, with stairs towards the house and two lamps
  const y = top(spot.x, spot.z) + 3, s = spot.z > C ? -1 : 1;
  for (let dz = -2; dz <= 2; dz++) for (let dx = -2; dx <= 2; dx++) {
    const x = spot.x + dx, z = spot.z + dz, corner = Math.abs(dx) === 2 && Math.abs(dz) === 2;
    w.set(x, y - 1, z, B.PLANKS);
    if (corner) { for (let i = top(x, z); i <= y; i++) w.set(x, i, z, B.LOG); w.set(x, y + 1, z, B.LAMP); }
  }
  for (let i = 0; i < 12; i++) {                    // stairs, half a block at a time, down to the hillside
    const z = spot.z + s * (3 + i), half = 2 * y - 1 - i;        // the step's top, in half-blocks
    let onGround = true;
    for (let dx = -1; dx <= 1; dx++) {
      const x = spot.x + dx, t = top(x, z), full = half >> 1;
      if (2 * t >= half) continue;
      onGround = false;
      for (let q = t; q < full; q++) w.set(x, q, z, B.PLANKS);
      w.set(x, full, z, half & 1 ? B.SLAB : B.AIR);
    }
    if (onGround) break;
  }
  return { x: spot.x, z: spot.z, y };
}

// ---- what the Woods and the Cove share ----
function smoothSteps(h) {                           // no step higher than one block (two sweeps are enough)
  for (const [from, step] of [[0, 1], [W * L - 1, -1]]) for (let i = 0, c = from; i < W * L; i++, c += step) {
    const x = c % W, z = idiv(c, W), px = x - step, pz = z - step;
    if (px >= 0 && px < W) h[c] = Math.min(h[c], h[z * W + px] + 1);
    if (pz >= 0 && pz < L) h[c] = Math.min(h[c], h[pz * W + x] + 1);
  }
}
function field(points, reach) {                     // how far each column is from a line of points, in 1/16 blocks (at most reach blocks)
  const out = new Int16Array(W * L).fill(9999);
  for (const p of points) for (let dz = -reach; dz <= reach; dz++) for (let dx = -reach; dx <= reach; dx++) {
    const x = p.x + dx, z = p.z + dz; if (x < 0 || z < 0 || x >= W || z >= L) continue;
    const d = isqrt((dx * dx + dz * dz) * 256); if (d < out[z * W + x]) out[z * W + x] = d;
  }
  return out;
}
function landTools(w, h, scatter) {
  const used = new Uint8Array(W * L);               // 1 path, 2 water and its bank, 3 the house's plot, 4 the feature, 5 a lamp
  const top = (x, z) => (x >= 0 && x < W && z >= 0 && z < L ? h[z * W + x] : G);
  const at = (x, z) => (x >= 0 && x < W && z >= 0 && z < L ? used[z * W + x] : 9);
  const mark = (x, z, v) => { if (at(x, z) !== 9) used[z * W + x] = v; };
  const lawn = (b) => b === B.GRASS || b === H_.LAWN;
  const lamp = (x, z) => { const t = top(x, z), g = w.get(x, t - 1, z); if (w.get(x, t, z) === B.AIR && g !== B.WATER && g !== B.AIR) { w.set(x, t, z, B.LAMP); if (at(x, z) === 0) mark(x, z, 5); } };
  return {
    used, top, at, mark, lamp,
    pave(pts, wide, fade) {                         // wide 2: about three blocks; 1: about two
      pts.forEach((p, i) => {
        for (let dz = -2; dz <= 2; dz++) for (let dx = -2; dx <= 2; dx++) {
          const x = p.x + dx, z = p.z + dz, d = dx * dx + dz * dz, v = hash(scatter, x, z) % 100;
          if (d > wide || (d === wide && v < 45) || at(x, z) === 9) continue;
          if (fade && v < idiv(100 * i, pts.length)) continue;
          const t = top(x, z), was = w.get(x, t - 1, z);
          if ((!lawn(was) && was !== B.SAND) || w.get(x, t, z) !== B.AIR) continue;
          w.set(x, t - 1, z, v % 7 === 0 ? B.STONE_BRICK : B.GRAVEL); mark(x, z, 1);
        }
      });
    },
    plant(x, z, b) { const t = top(x, z); if (lawn(w.get(x, t - 1, z)) && w.get(x, t, z) === B.AIR) w.set(x, t, z, b); },
    claim(p, r) { for (let z = p.z - r; z <= p.z + r; z++) for (let x = p.x - r; x <= p.x + r; x++) if (dist2(x, z, p.x, p.z) <= r * r && at(x, z) === 0) mark(x, z, 4); },
    greenSteps() {                                  // the hills' steps are green on their sides
      for (let z = 1; z < L - 1; z++) for (let x = 1; x < W - 1; x++) {
        const t = top(x, z); if (w.get(x, t - 1, z) !== B.GRASS) continue;
        if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => top(x + a, z + b) < t || w.get(x + a, t - 1, z + b) === B.WATER)) w.set(x, t - 1, z, H_.LAWN);
      }
    },
    halfSteps() {                                   // steps in the paths become half-steps, so you walk up them without a jump
      for (let z = 1; z < L - 1; z++) for (let x = 1; x < W - 1; x++) {
        if (at(x, z) !== 1 || w.get(x, top(x, z), z) !== B.AIR) continue;
        for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (at(x + dx, z + dz) === 1 && top(x + dx, z + dz) === top(x, z) + 1) { w.set(x, top(x, z), z, B.SLAB); break; }
      }
    },
    lampsAlong(pts, first, every, end) {            // skewer lamps beside a path, now on one side, now on the other
      for (let i = first, s = 1; i < pts.length - end; i += every, s = -s) {
        const p = pts[i], q = pts[Math.max(0, i - 2)], dx = p.x - q.x, dz = p.z - q.z, flat = Math.abs(dz) >= Math.abs(dx);
        for (let r = 2; r <= 4; r++) { const x = p.x + (flat ? s * r : 0), z = p.z + (flat ? 0 : s * r); if (at(x, z) === 0) { lamp(x, z); break; } }
      }
    },
    garden() {                                      // round the house, as on the approved mockup
      for (const [x, z, b] of [[-2, 5, H_.FLOWER], [-3, 4, H_.SMALL], [-5, 7, H_.FLOWER], [3, 5, H_.FLOWER], [4, 4, H_.SMALL], [5, 8, H_.FLOWER], [-5, 3, H_.FLOWER], [6, 2, H_.SMALL],
        [-6, -2, H_.SMALL], [6, -4, H_.FLOWER], [-4, 9, H_.SMALL], [7, 5, H_.SMALL]]) if (at(C + x, C + z) !== 1) this.plant(C + x, C + z, b);
    },
  };
}
const HOME = { x: C, z: C }, GATE = { x: DOOR.x, z: DOOR.z + 1 };
function laneFromDoor(to, sway) {                   // a lane from the front of the house, round its corner if need be
  if (to.z > C + 6) return bend(GATE, { x: idiv(GATE.x + to.x, 2) + sway, z: idiv(GATE.z + to.z, 2) + sway }, to);
  const s = to.x >= C ? 1 : -1, r = { x: C + 13 * s, z: C + 2 };
  return [...bend(GATE, { x: idiv(GATE.x + r.x, 2), z: GATE.z + 4 }, r), ...bend(r, { x: r.x + 3 * s + sway, z: idiv(r.z + to.z, 2) }, to)];
}
function leafyTree(w, x, y, z, big, s, leaf) {      // the Woods' and the Cove's tree: leaves start four blocks up, clear of your head
  const tall = (big ? 7 : 6) + s % 3, radii = big ? [2, 3, 3, 2, 1] : [2, 3, 2, 1], from = y + tall - (big ? 3 : 2);
  for (let i = 0; i < tall; i++) w.set(x, y + i, z, B.LOG);
  radii.forEach((r, i) => {
    for (let dz = -r; dz <= r; dz++) for (let dx = -r; dx <= r; dx++) {
      const cx = Math.abs(dx), cz = Math.abs(dz), v = hash(s, dx, i, dz) % 4;
      if (cx === r && cz === r && (r > 2 || v !== 0)) continue;
      if (r === 3 && cx + cz === 5 && v === 0) continue;
      if (w.get(x + dx, from + i, z + dz) === B.AIR) w.set(x + dx, from + i, z + dz, leaf);
    }
  });
}

// ---- the Woods (DG56, DG67 to DG71): a proper wood, half green and half blossom, with three or four clearings ----
function rollWoods(seed, tries) {
  const R = rng(hash(seed, strHash('woods')));      // the look: never changes with tries
  const feature = R.pick(LANDS.woods.features), lean = R.int(-280, 280);
  const arriveAt = SOUTH + (lean < 0 ? -1 : 1) * (120 + idiv(Math.abs(lean) * 160, 280));
  const pondAt = R.pick([0, 384, 1152, 1536, 1920, 2688].filter((a) => away(a, arriveAt) >= 460)) + R.int(-70, 70);
  const pondSize = R.int(6, 8), rise = R.int(3, 8), fourth = R.chance(3, 5);
  const S = rng(hash(seed, strHash('woods'), 77, tries));      // the details: rolled again if the world doesn't pass
  const spots = []; for (let a = 0; a < TURN; a += 128) if (away(a, pondAt) >= 720 && away(a, arriveAt) >= 420) spots.push(a);
  const featureAt = S.pick(spots) + S.int(-50, 50);
  const free = []; for (let a = 0; a < TURN; a += 64) if (away(a, pondAt) >= 520 && away(a, featureAt) >= 560 && away(a, arriveAt) >= 330) free.push(a);
  return {
    feature, arriveAt, pondAt, pondSize, rise, featureAt, arriveFar: S.int(17, 19), pondFar: S.int(40, 48),
    pondLong: S.int(60, 200), pondTurn: S.int(0, TURN - 1), pondWob: S.int(40, 120), pondWobTurn: S.int(0, TURN - 1),
    featureFar: S.int(42, 50), glade: fourth && free.length ? { at: S.pick(free), far: S.int(46, 58) } : null,
    sway: S.int(6, 12) * (S.chance(1, 2) ? 1 : -1), sway2: S.int(6, 12) * (S.chance(1, 2) ? 1 : -1), land: S.next(), scatter: S.next(),
  };
}
function woods(w, k, house) {
  const start = along(GATE, k.arriveAt, k.arriveFar), pond = along(HOME, k.pondAt, k.pondFar), spot = along(HOME, k.featureAt, k.featureFar);
  const glade = k.glade && along(HOME, k.glade.at, k.glade.far), is = (f) => k.feature === f;
  const pondEdge = (x, z) => {                      // how far inside the pond, in 1/16 blocks (below 0: outside)
    const dx = x - pond.x, dz = z - pond.z, r = isqrt((dx * dx + dz * dz) * 256);
    if (r > k.pondSize * 22 + 280) return -999;
    const a = iatan2(dz, dx);
    return k.pondSize * 16 + ((k.pondSize * (k.pondLong * cosT(2 * a - k.pondTurn) + k.pondWob * cosT(3 * a + k.pondWobTurn))) >> 20) - r;
  };
  const clearings = [{ x: C, z: C + 6, r: 18 }, { ...pond, r: k.pondSize + 8 }, { ...spot, r: is('treehouse') ? 14 : 13 }, ...(glade ? [{ ...glade, r: 10 }] : [])];
  const inClearing = (x, z) => {                    // half-blocks from the nearest clearing's rim (below 0: inside)
    let best = 999; for (const c of clearings) best = Math.min(best, isqrt(dist2(x, z, c.x, c.z) * 4) - 2 * c.r);
    return best + ((noise2(k.land + 30, x, z, 12) - 512) >> 7);
  };

  // the stream: across the feature's clearing, square to the way you come, with a small pool at each end
  const across = k.featureAt + QTR, course = [];
  if (is('stream')) for (let i = -25; i <= 25; i++) { const p = along(spot, across, i); course.push(along(p, k.featureAt, (4 * cosT(QTR + i * 58 + (k.pondTurn & 255) * (Math.abs(i) > 5 ? 1 : 0))) >> 14)); }
  const wet = field(course, 12), ends = course.length ? [course[0], course[course.length - 1]] : [];
  const inStream = (x, z) => { let d = 38 - wet[z * W + x]; for (const p of ends) d = Math.max(d, 64 - isqrt(dist2(x, z, p.x, p.z) * 256)); return d + ((noise2(k.land + 7, x, z, 5) - 512) >> 6); };

  // the paths
  const bank = along(HOME, k.pondAt, k.pondFar - k.pondSize - 2);
  const s = spot.z > C ? -1 : 1;                    // the treehouse's front, towards the house
  const foot = is('treehouse') ? { x: spot.x + 3, z: spot.z } : along(HOME, k.featureAt, k.featureFar - (is('stream') ? 6 : 4));
  const way = bend(GATE, { x: GATE.x + idiv(k.sway, 3), z: GATE.z + idiv(k.arriveFar * 6, 10) }, start);
  const far1 = along(start, k.arriveAt, 17), far2 = along(start, k.arriveAt, 46);
  const behind = bend(start, { x: far1.x + k.sway2, z: far1.z }, { x: far2.x - k.sway2, z: Math.min(L - 4, far2.z) });
  const lanes = [laneFromDoor(bank, k.sway), laneFromDoor(foot, k.sway2)];
  if (glade) {                                      // on from the pond or the feature, whichever is nearer, the long way round
    const from = away(k.glade.at, k.pondAt) <= away(k.glade.at, k.featureAt) || is('stream') ? { p: bank, a: k.pondAt } : { p: foot, a: k.featureAt };
    const half = ((k.glade.at - from.a + 3 * TURN + TURN / 2) % TURN) - TURN / 2;
    lanes.push(bend(from.p, along(HOME, from.a + (half >> 1), Math.max(k.glade.far, 46)), glade));
  }
  if (is('stream')) lanes.push(bend(foot, spot, along(HOME, k.featureAt, k.featureFar + 9)));
  const nearPath = field([...way, ...behind, ...lanes.flat()], 6);

  // the ground: gentle, level in the clearings that need it and beside the water
  const h = new Int16Array(W * L);
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const wx = x + ((noise2(k.land + 20, x, z, 34) - 512) >> 5), wz = z + ((noise2(k.land + 21, x, z, 34) - 512) >> 5);
    const n = idiv(noise2(k.land, wx, wz, 40) * 3 + noise2(k.land + 9, wx, wz, 21), 4), edge = Math.min(x, z, W - 1 - x, L - 1 - z);
    const m = Math.min(ramp(isqrt(dist2(x, z, C, C + 2) * 4), 34, 84), ramp(edge, 3, 12), ramp(-pondEdge(x, z), 40, 240), ramp(isqrt(dist2(x, z, spot.x, spot.z) * 4), 22, 50), ramp(-inStream(x, z), 24, 130));
    let up = idiv(Math.max(0, n - 330) * k.rise * m, 560 * 1024);
    up = Math.max(up, RISE - idiv(Math.max(0, isqrt(dist2(x, z, start.x, start.z) * 256) - 44), 40));
    h[z * W + x] = G + Math.max(0, Math.min(10, up));
  }
  smoothSteps(h);
  const T = landTools(w, h, k.scatter), { top, at, mark, lamp, plant } = T;
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const t = top(x, z), e = Math.max(pondEdge(x, z), is('stream') ? inStream(x, z) : -999), v = noise2(k.land + 5, x, z, 7);
    w.set(x, 0, z, B.BEDROCK);
    for (let y = 1; y < t - 4; y++) w.set(x, y, z, B.STONE);
    for (let y = t - 4; y < t - 1; y++) w.set(x, y, z, B.DIRT);
    w.set(x, t - 1, z, B.GRASS);
    if (e > 0) {
      const deep = Math.min(3, 1 + (e >> 5));
      for (let y = G - 1; y >= G - deep; y--) w.set(x, y, z, B.WATER);
      w.set(x, G - deep - 1, z, B.SAND); mark(x, z, 2);
    } else if (e > -26) { if (v > 440) w.set(x, t - 1, z, B.SAND); mark(x, z, 2); }
  }
  T.greenSteps();
  for (let z = C - 10; z <= C + 5; z++) for (let x = C - 7; x <= C + 7; x++) mark(x, z, 3);
  T.pave(way, 2); T.pave(behind, 2, true); lanes.forEach((l) => T.pave(l, 2));
  buildHouse(w, house);

  // the special feature
  let reach = { x: spot.x, z: spot.z }, more = {};
  if (is('ring')) { T.claim(spot, 8); mushroomRing(w, spot, top, k.scatter); reach = { x: spot.x + 1, z: spot.z + 1 }; }
  else if (is('treehouse')) { T.claim(spot, 9); more = { climb: treehouse(w, spot, top, s, k.scatter) }; reach = { x: spot.x + 2, z: spot.z }; }
  else if (is('lanterns')) { T.claim(spot, 9); lanternGlade(w, spot, k.scatter); reach = { x: spot.x + 3, z: spot.z + 3 }; }
  else { more = { bridge: bridge(w, T, spot, k.featureAt, inStream) }; reach = more.bridge.far; }
  T.halfSteps();

  // the lamps: beside the door, along the paths, by the pond, in the glade
  lamp(C - 1, DOOR.z + 1); lamp(C + 1, DOOR.z + 1);
  T.lampsAlong(way, 7, 9, 4); T.lampsAlong(behind, 8, 13, 6); lanes.forEach((l) => T.lampsAlong(l, 14, 14, 3));
  for (const a of [k.pondAt + QTR, k.pondAt - QTR]) for (let d = 3; d < 20; d++) { const p = along(pond, a, d); if (pondEdge(p.x, p.z) < -20) { if (at(p.x, p.z) !== 1) lamp(p.x, p.z); break; } }

  // the trees: as close as they will stand, but never on a path or in a clearing, and thinning out towards the map's edge
  const R = rng(k.scatter), taken = new Uint8Array(W * L), stood = [];
  for (let i = 0; i < 24000; i++) {
    const x = R.int(4, W - 5), z = R.int(4, L - 5), big = R.chance(3, 5), v = R.next() % 100;
    const rim = 88 + ((noise2(k.scatter + 6, x, z, 30) - 512) >> 5) - isqrt(dist2(x, z, C, C));       // the wood's own rough outline
    if (taken[z * W + x] || at(x, z) || nearPath[z * W + x] < 46 || inClearing(x, z) < 2 || dist2(x, z, start.x, start.z) < 16) continue;
    if (rim < 12 && v > rim * 8) { taken[z * W + x] = 1; continue; }
    let wetFoot = false; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (at(x + a, z + b) === 2 || at(x + a, z + b) === 1) wetFoot = true;
    if (wetFoot) continue;
    const c = hash(k.scatter, x, z);
    leafyTree(w, x, top(x, z), z, big, c, (c >> 8) & 1 ? H_.BLOSSOM : H_.GREEN); stood.push({ x, z });     // half and half (DG67)
    for (let dz = -4; dz <= 4; dz++) for (let dx = -4; dx <= 4; dx++) if (dx * dx + dz * dz < 21) taken[(z + dz) * W + x + dx] = 1;
  }

  // flowers in the clearings, a few between the trees; toadstools and little mushrooms in the shade
  T.garden();
  for (let z = 2; z < L - 2; z++) for (let x = 2; x < W - 2; x++) {
    if (at(x, z) === 1 || at(x, z) >= 3) continue;
    const c = inClearing(x, z), n = noise2(k.scatter + 3, x, z, 9), v = hash(k.scatter, x, z, 9) % 1000;
    if (c < 0 ? v < (n > 600 ? 130 : 26) : v < (n > 660 ? 45 : 9)) plant(x, z, noise2(k.scatter + 4, x, z, 17) > 512 ? H_.FLOWER : H_.SMALL);
    else if (c > 3 && v > 988) plant(x, z, v % 3 ? H_.MUSHROOM : H_.TOADSTOOL);
  }
  return { start, pond, spot, reach, top, shore: bank, pondEdge, more: { ...more, trees: stood.length, glade, clearings } };
}

function treehouse(w, spot, top, s, scatter) {      // a big old tree with a cabin on a deck; s: the side its window looks to
  const g = top(spot.x, spot.z), deck = g + 6, put = (x, y, z, b) => w.set(spot.x + x, y, spot.z + z * s, b);
  const at = (x, y, z) => w.get(spot.x + x, y, spot.z + z * s);
  const crown = g + 17;
  for (let j = -4; j <= 5; j++) for (let z = -9; z <= 9; z++) for (let x = -9; x <= 9; x++) {
    const e = (x * x + z * z) * 100 + j * j * (j < 0 ? 520 : 270), n = noise2(scatter + j * 7 + 90, spot.x + x, spot.z + z, 4);
    if (e + n * 2 < 8300) put(x, crown + j, z, H_.BLOSSOM);
  }
  for (let y = g; y < crown + 2; y++) for (let x = -1; x <= 1; x++) for (let z = -1; z <= 1; z++) if (y < crown - 2 || (x === 0 && z === 0)) put(x, y, z, B.LOG);
  for (const [x, z] of [[-2, 0], [0, -2], [-1, -2], [-2, 1]]) put(x, g, z, B.LOG);           // roots
  for (let x = -3; x <= 3; x++) for (let z = -2; z <= 6; z++) if (at(x, deck, z) !== B.LOG) put(x, deck, z, B.PLANKS);
  for (const x of [-3, 3]) { for (let y = g; y < deck; y++) put(x, y, 6, B.LOG); put(x, deck + 1, -2, B.LAMP); }
  for (let x = -3; x <= 3; x++) for (let z = 2; z <= 6; z++) {                                  // the cabin: five wide, three deep inside
    const wall = Math.abs(x) === 3 || z === 2 || z === 6, corner = Math.abs(x) === 3 && (z === 2 || z === 6);
    for (let y = 1; y <= 3; y++) put(x, deck + y, z, !wall ? B.AIR : corner ? B.LOG : B.PLANKS);
    put(x, deck + 4, z, B.PLANKS);
  }
  for (let q = 0; q < 3; q++) for (let x = -4; x <= 4; x++) for (const z of [2 + q, 6 - q]) put(x, deck + 4 + q, z, B.BRICK);
  for (const x of [-3, 3]) { put(x, deck + 5, 4, B.PLANKS); put(x, deck + 2, 4, B.GLASS); }
  for (const x of [-1, 0, 1]) put(x, deck + 2, 6, B.GLASS);
  put(2, deck + 1, 2, B.AIR); put(2, deck + 2, 2, B.AIR);                                       // its doorway, by the ladder
  put(-2, deck + 1, 5, B.LAMP); put(-2, deck + 1, 3, H_.CUSH_A); put(0, deck + 1, 5, H_.CUSH_B); put(2, deck + 1, 5, B.BOOKSHELF);
  for (let y = g; y <= deck; y++) for (const z of [-1, 0]) put(2, y, z, H_.LADDER_W);          // two wide, up the trunk's east side, through the deck
  return { x: spot.x + 2, z: spot.z, from: g, deck: deck + 1, door: { x: spot.x + 2, z: spot.z + 2 * s } };
}
function lanternGlade(w, spot, scatter) {           // two rings of skewer lamps, some on posts, round a mossy floor with log seats
  const set = (x, y, z, b) => w.set(spot.x + x, y, spot.z + z, b);
  for (let z = -3; z <= 3; z++) for (let x = -3; x <= 3; x++) { const d = x * x + z * z, v = hash(scatter, 61, x, z) % 5; if (d <= 10) { set(x, G, z, B.AIR); set(x, G - 1, z, d <= 1 || v < 2 ? B.MOSSY : v < 4 ? B.STONE_BRICK : B.GRASS); } }
  for (let i = 0; i < 16; i++) {
    const p = along({ x: 0, z: 0 }, i * 192 + 96, 8), post = i % 2 === 0 ? 1 + (hash(scatter, 62, i) % 2) : 0;
    for (let y = 0; y < post; y++) set(p.x, G + y, p.z, B.LOG);
    set(p.x, G + post, p.z, B.LAMP);
  }
  for (let i = 0; i < 4; i++) { const p = along({ x: 0, z: 0 }, i * QTR + 384, 5); set(p.x, G, p.z, B.LOG); }
  set(0, G, 0, B.LOG); set(0, G + 1, 0, B.LAMP);
}
function bridge(w, T, spot, dir, inStream) {        // straight over the stream, north to south or east to west, with a half-step at each end
  const ns = Math.abs(sinT(dir)) >= Math.abs(cosT(dir)), s = Math.sign(ns ? sinT(dir) : cosT(dir));
  const at = (i, j) => (ns ? { x: spot.x + j, z: spot.z + i * s } : { x: spot.x + i * s, z: spot.z + j });
  const over = (i) => [-1, 0, 1].some((j) => { const p = at(i, j); return inStream(p.x, p.z) > -10; });
  let a = 0, b = 0; while (a > -9 && over(a - 1)) a--; while (b < 9 && over(b + 1)) b++;
  a--; b++;
  for (let i = a - 1; i <= b + 1; i++) for (let j = -1; j <= 1; j++) {
    const p = at(i, j), end = i < a || i > b; T.mark(p.x, p.z, 4);
    w.set(p.x, G, p.z, end ? B.SLAB : B.PLANKS); w.set(p.x, G + 1, p.z, B.AIR);
    if (end) w.set(p.x, G - 1, p.z, B.GRAVEL);
  }
  for (const i of [a, b]) for (const j of [-2, 2]) { const p = at(i, j); if (w.get(p.x, G - 1, p.z) !== B.WATER) { w.set(p.x, G, p.z, B.LOG); w.set(p.x, G + 1, p.z, B.LAMP); T.mark(p.x, p.z, 4); } }
  const far = at(b + 3, 0), mid = at(idiv(a + b, 2), 0), link = [];
  for (const i of [a - 2, a - 3, a - 4, b + 2, b + 3, b + 4]) link.push(at(i, 0));
  T.pave(link, 2);
  return { far, mid: { ...mid, y: G + 1 }, length: b - a + 1 };
}

// ---- the Cove (DG52, DG72 to DG76): sea all round, a curved beach cut into the land, the tea room at its head ----
function rollCove(seed, tries) {
  const R = rng(hash(seed, strHash('cove')));       // the look: never changes with tries
  const feature = R.pick(LANDS.cove.features), side = R.chance(1, 2) ? 1 : -1;      // the bank you arrive on: 1 east, -1 west
  const size = R.int(17, 21), mouth = R.int(10, 14), rise = R.int(1, 3);
  const S = rng(hash(seed, strHash('cove'), 77, tries));       // the details: rolled again if the world doesn't pass
  return {
    feature, side, size, mouth, rise, sand: S.int(9, 11), shift: S.int(-3, 3), drift: S.int(-14, 14), radius: S.int(70, 75),
    long: S.int(40, 110), longTurn: S.int(0, TURN - 1), wob: S.int(30, 90), wobTurn: S.int(0, TURN - 1),
    back: S.int(4, 9), far: S.int(9, 11), row: S.int(-7, 1), poolAt: S.int(330, 560), trees: S.int(18, 28), sway: S.int(-8, 8), land: S.next(), scatter: S.next(),
  };
}
function cove(w, k, house) {
  const is = (f) => k.feature === f, bay = { x: C + k.shift, z: GATE.z + k.sand + k.size }, out = { x: bay.x + k.drift, z: L + 10 };
  const start = { x: bay.x + k.side * (k.size + k.far), z: bay.z + k.back };
  const isle = along(bay, SOUTH, k.size + 15);      // where the arch and the island stand: off the mouth, straight out from the door
  isle.x += (k.drift * (k.size + 15)) >> 6;
  const spot = is('jetty') ? { x: bay.x - k.side * k.size, z: bay.z + k.row } : is('pools') ? along(bay, 3 * QTR - k.side * k.poolAt, k.size + 6) : is('arch') ? { x: isle.x, z: isle.z - 9 } : isle;
  // the coast, in 1/16 blocks: above 0 is land. inner: from the cove's water; outer: from the open sea
  const inner = (x, z) => {
    let d = Math.min(isqrt(dist2(x, z, bay.x, bay.z) * 256) - k.size * 16, z > bay.z ? toSegment(x, z, bay, out) * 8 - k.mouth * 16 - Math.max(0, z - bay.z - k.size) * 5 : 9999);
    if (is('island')) d = Math.min(d, isqrt(dist2(x, z, isle.x, isle.z) * 256) - 14 * 16);
    return d + ((noise2(k.land + 2, x, z, 11) - 512) >> 5) + ((noise2(k.land + 12, x, z, 24) - 512) >> 3);
  };
  const outer = (x, z) => {
    const dx = x - C, dz = z - (C - 4), a = iatan2(dz, dx), edge = Math.min(x, z, W - 1 - x, L - 1 - z);
    const r = k.radius * 16 + ((k.radius * (k.long * cosT(2 * a - k.longTurn) + k.wob * cosT(3 * a + k.wobTurn))) >> 20) + ((noise2(k.land + 3, x, z, 26) - 512) >> 2);
    return Math.min(r - isqrt((dx * dx + dz * dz) * 256), (edge - 8) * 16 + ((noise2(k.land + 13, x, z, 17) - 512) >> 4));
  };
  const h = new Int16Array(W * L), coast = new Int16Array(W * L), ground = new Uint8Array(W * L);      // ground: 1 sand
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const i = z * W + x, a = inner(x, z), b = outer(x, z);
    let e = Math.min(a, b), up;
    if (e <= 0) { up = -Math.min(4, 1 + (-e >> 5)); ground[i] = 1; }      // four deep right to the map's edge: a ledge would show from high up
    else {
      const n = noise2(k.land, x, z, 30), calm = Math.min(ramp(isqrt(dist2(x, z, C, C) * 4), 26, 60), ramp(toSegment(x, z, GATE, start), 4, 24));
      const dune = a > 118 && a < 270 && noise2(k.land + 6, x, z, 8) > 560;        // sandy humps where the grass meets the beach (DG75)
      up = Math.min(a >= 128 ? 2 : a >= 60 ? 1 : 0, b >= 72 ? 2 : b >= 26 ? 1 : 0);
      if (up === 2) up += idiv(Math.max(0, n - 380) * k.rise * Math.min(calm, ramp(e, 128, 420)), 500 * 1024);
      if (dune && calm > 700 && up >= 2) up += 1;
      if ((a < 134 + ((noise2(k.land + 8, x, z, 9) - 512) >> 4)) || b < 34 || dune) ground[i] = 1;
      if (is('pools') && dist2(x, z, spot.x, spot.z) <= 49 && a > 40) { up = 1; ground[i] = 1; }
      up = Math.max(up, 2 + RISE - idiv(Math.max(0, isqrt(dist2(x, z, start.x, start.z) * 256) - 52), 44));      // the bank you arrive on
      if (x >= C - 6 && x <= C + 6 && z >= C - 7 && z <= C + 4) { up = 2; ground[i] = 0; }
    }
    if (is('island')) { const d = isqrt(dist2(x, z, isle.x, isle.z) * 256) + ((noise2(k.land + 4, x, z, 5) - 512) >> 5); if (d < 92) { e = 92 - d; up = d < 34 ? 2 : d < 64 ? 1 : 0; ground[i] = d < 52 ? 0 : 1; } }
    coast[i] = Math.max(-30000, Math.min(30000, e)); h[i] = SEA + up;
  }
  smoothSteps(h);
  for (let i = 0; i < W * L; i++) if (coast[i] > 0 && h[i] < SEA) h[i] = SEA;       // no dry hollows below the sea beside a deep place
  const T = landTools(w, h, k.scatter), { top, at, mark, lamp, plant } = T, dry = (x, z) => x >= 0 && x < W && z >= 0 && z < L && coast[z * W + x] > 0;
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    const i = z * W + x, t = top(x, z), sand = ground[i] === 1 || t < SEA;
    w.set(x, 0, z, B.BEDROCK);
    for (let y = 1; y < t - 4; y++) w.set(x, y, z, B.STONE);
    for (let y = t - 4; y < t; y++) w.set(x, y, z, sand ? B.SAND : y === t - 1 ? B.GRASS : B.DIRT);
    if (coast[i] <= 0) { h[i] = Math.min(t, SEA - 1); for (let y = SEA - 1; y >= h[i]; y--) w.set(x, y, z, B.WATER); mark(x, z, 2); }
  }
  T.greenSteps();
  for (let z = C - 8; z <= C + 5; z++) for (let x = C - 7; x <= C + 7; x++) mark(x, z, 3);

  // the paths: from the bank round the head of the beach to the door, and on along the bank; down to the water
  const way = bend(GATE, { x: idiv(GATE.x + start.x, 2) + k.side * 7, z: GATE.z + 6 }, start);
  T.pave(way, 2);
  T.pave(bend(start, { x: start.x + k.side * 6, z: start.z + 8 }, { x: start.x + k.side * (12 + k.sway), z: start.z + 22 }), 2, true);
  T.pave(bend(GATE, { x: GATE.x + idiv(k.shift, 2), z: GATE.z + 3 }, { x: bay.x, z: GATE.z + k.sand - 3 }), 1);
  const up = { x: C - k.side * 13, z: C + 2 }, hill = { x: C - k.side * (30 + k.sway), z: C - 34 };
  T.pave([...bend(GATE, { x: idiv(GATE.x + up.x, 2), z: GATE.z + 4 }, up), ...bend(up, { x: up.x - k.side * 3, z: C - 14 }, hill)], 1, true);
  buildHouse(w, house);

  // the special feature
  let reach = { x: spot.x, z: spot.z }, sight = null, more = {};
  if (is('jetty')) { more = { jetty: jetty(w, T, spot, k.side, dry) }; reach = more.jetty.end; }
  else if (is('pools')) { T.claim(spot, 8); more = { pools: rockPools(w, T, spot, k.scatter) }; }
  else if (is('arch')) { rockArch(w, spot, top, k.scatter); sight = [[spot.x * 16 + 8, (SEA + 8) * 16, (spot.z - 3) * 16]]; }
  else { T.claim(isle, 7); leafyTree(w, isle.x, top(isle.x, isle.z), isle.z, true, 3 + (k.scatter & 7) * 3 + 2, H_.BLOSSOM); sight = [[isle.x * 16 + 8, (top(isle.x, isle.z) + 8) * 16, (isle.z - 5) * 16]];
    for (let i = 0; i < 14; i++) { const v = hash(k.scatter, 45, i); plant(isle.x + (v % 7) - 3, isle.z + ((v >> 8) % 7) - 3, (v >> 16) % 2 ? H_.FLOWER : H_.SMALL); } }
  T.halfSteps();
  lamp(C - 1, DOOR.z + 1); lamp(C + 1, DOOR.z + 1); T.lampsAlong(way, 8, 11, 5);

  // a few blossom trees, away from the beach and out of the view; flowers in drifts
  const R = rng(k.scatter), stood = [];
  for (let i = 0; i < 1500 && stood.length < k.trees; i++) {
    const x = R.int(10, W - 11), z = R.int(10, L - 11), big = R.chance(2, 5), a = inner(x, z), r = isqrt(dist2(x, z, C, C)), n = noise2(k.scatter + 6, x, z, 26), v = R.next() % 100;
    if (a < 210 || outer(x, z) < 120 || ground[z * W + x] || r < 14 || (n < 520 && v < 80)) continue;
    if (toSegment(x, z, GATE, start) < 20 || dist2(x, z, start.x, start.z) < 100 || (z > C && dist2(x, z, isle.x, isle.z) < 100)) continue;
    if (stood.some((t) => dist2(x, z, t.x, t.z) < 40)) continue;
    let ok = true; for (let dz = -2; dz <= 2 && ok; dz++) for (let dx = -2; dx <= 2; dx++) if (at(x + dx, z + dz)) { ok = false; break; }
    if (!ok) continue;
    leafyTree(w, x, top(x, z), z, big, hash(k.scatter, x, z), H_.BLOSSOM); stood.push({ x, z });
  }
  T.garden();
  for (let z = 2; z < L - 2; z++) for (let x = 2; x < W - 2; x++) {
    if (at(x, z) || !dry(x, z)) continue;
    const near = idiv(isqrt(dist2(x, z, C, C)), 2), n = noise2(k.scatter + 3, x, z, 11), v = hash(k.scatter, x, z, 9) % 1000;
    if (v < (n > 640 ? Math.max(45, 150 - near * 3) : n > 480 ? 14 : 5)) plant(x, z, noise2(k.scatter + 4, x, z, 17) > 512 ? H_.FLOWER : H_.SMALL);
  }
  const beach = [];
  for (let z = C; z < bay.z; z++) for (let x = bay.x - k.size; x <= bay.x + k.size; x++) if (dry(x, z) && top(x, z) === SEA && [[1, 0], [-1, 0], [0, 1]].some(([a, b]) => !dry(x + a, z + b))) beach.push({ x, z });
  return { start, pond: bay, spot, reach, near: is('pools') ? 5 : 1, sight, beach, top, more: { ...more, trees: stood.length, bay, isle, side: k.side } };
}
function jetty(w, T, spot, side, dry) {             // planks one block above the water, on posts, with a wider end and two lamps
  let x = spot.x; while (!dry(x, spot.z)) x -= side; while (dry(x + side, spot.z)) x += side;
  const y = SEA, n = 12, X = (i) => x + side * i, over = (a, z) => w.get(a, SEA - 1, z) === B.WATER;
  for (let i = -2; i <= n; i++) for (let j = -2; j <= 2; j++) {
    const wide = i > n - 5, a = X(i), z = spot.z + j; if (!wide && Math.abs(j) > 1) continue;
    if (i < 1 && T.top(a, z) > SEA) continue;
    w.set(a, y, z, i === -2 ? B.SLAB : B.PLANKS); T.mark(a, z, 4);
  }
  for (const [i, j] of [[2, -1], [2, 1], [6, -1], [6, 1], [n - 4, -2], [n - 4, 2], [n, -2], [n, 2]]) for (let q = SEA - 1; w.get(X(i), q, spot.z + j) === B.WATER; q--) w.set(X(i), q, spot.z + j, B.LOG);
  for (const j of [-2, 2]) { w.set(X(n), y + 1, spot.z + j, B.LOG); w.set(X(n), y + 2, spot.z + j, B.LAMP); }
  return { end: { x: X(n - 1), y: y + 1, z: spot.z }, over: over(X(n - 1), spot.z), foot: { x, z: spot.z } };
}
function rockPools(w, T, spot, scatter) {           // five small pools sunk in a level stretch of the beach, with rocks round them
  const y = SEA + 1, level = (x, z) => T.top(x, z) >= y; let pools = 0;
  for (const [cx, cz, r] of [[0, 0, 9], [-4, 2, 5], [4, -1, 6], [1, 4, 4], [-2, -4, 5]]) {
    let wetted = 0;
    for (let dz = -4; dz <= 4; dz++) for (let dx = -4; dx <= 4; dx++) {
      const x = spot.x + cx + dx, z = spot.z + cz + dz, d = dx * dx + dz * dz, v = hash(scatter, 71, x, z) % 10; if (d > r + 5 || T.top(x, z) !== y) continue;
      if (d < r - 2) { if ([[1, 0], [-1, 0], [0, 1], [0, -1]].every(([a, b]) => level(x + a, z + b))) { w.set(x, y - 1, z, B.WATER); w.set(x, y, z, B.AIR); T.mark(x, z, 2); wetted++; } }
      else if (w.get(x, y - 1, z) !== B.WATER) { w.set(x, y - 1, z, v < 6 ? B.STONE : B.MOSSY); if (d > r && v < 3 && w.get(x, y, z) === B.AIR) w.set(x, y, z, v ? B.STONE : B.MOSSY); }
    }
    if (wetted) pools++;
  }
  return pools;
}
function rockArch(w, spot, top, scatter) {          // two rough legs in the water and a rounded span you could swim through
  for (let x = -8; x <= 8; x++) for (let z = -3; z <= 3; z++) {
    const X = spot.x + x, Z = spot.z + z;
    for (let y = -5; y <= 9; y++) {
      const n = (noise2(scatter + (y >> 2) + 200, X, Z, 4) - 512) >> 1, up = Math.max(0, y);        // rough by up to a block
      const outside = x * x * 81 + up * up * 49 - 3969 - n * 2, inside = x * x * 49 + up * up * 16 - 784 - n;      // 7 wide and 9 high, round a hole 4 wide and 7 high
      const body = outside <= 0 && inside > 0 && z * z * 512 <= 2100 + n;
      if (!body || (y < 0 && w.get(X, SEA + y, Z) !== B.WATER)) continue;
      const v = hash(scatter, 81, X, y, Z) % 10; w.set(X, SEA + y, Z, v < 2 ? B.MOSSY : v < 4 ? B.COBBLE : B.STONE);
    }
  }
}

// ---- the house (DG44 to DG48): 7 wide, 6 deep and 3 high inside; laid out exactly as the approved mockups ----
function normaliseHouse(house) {
  if (!house || house.kind !== 'room') return { kind: 'tea' };
  if (Array.isArray(house.slots)) {                 // the room as its record has it: [{ place, item, variant }, …]
    const word = (v) => (typeof v === 'string' ? v.slice(0, 64) : '');
    return { kind: 'room', slots: house.slots.slice(0, 64).filter((s) => s && typeof s.place === 'string' && typeof s.item === 'string')
      .map((s) => ({ place: word(s.place), item: word(s.item), variant: word(s.variant) })) };
  }
  const things = {};
  for (const k of Object.keys(PLACES)) if (house.things && typeof house.things[k] === 'string') things[k] = house.things[k];
  return { kind: 'room', things };
}
// Atmochi's place names, and where each is in the house (block x, height, z in the mockups' numbers). Others are left out.
const PLACES = { 'floor-left': [5, 1, 5], 'floor-mid': [8, 1, 5], 'desk-1': [10, 2, 5], 'desk-2': [11, 2, 5] };
// The items we have drawn; anything else on the floor is a plain box, and on the desk is left out (DG22).
const ITEMS = { tv: [H_.TV, H_.ANT], comicStack: [H_.COMICS], controller: [H_.PAD] };

// ---- a room from its record (stage 3, DG83, DG85) ----
// Things: the block, or blocks from the bottom up; `wide`: two blocks side by side. Whatever isn't here is left out.
const THINGS = {
  tv: { up: [H_.TV, H_.ANT] }, fireplace: { up: [139] }, bookcase: { up: [149, 148], tall: true }, bookshelf: { up: [149, 148], tall: true },
  desk: { wide: [H_.DESK_L, H_.DESK_R] }, longLowTable: { wide: [167, 168] },
  lowTable: { up: [166] }, sideTable: { up: [166] }, nightstand: { up: [166] },
  floorLamp: { up: [154, 155], tall: true }, floorCushion: { up: [165] }, guitar: { up: [164] },
  comicStack: { up: [H_.COMICS], small: true }, bookPile: { up: [H_.COMICS], small: true }, controller: { up: [H_.PAD], small: true }, teapot: { up: [H_.POT], small: true },
  quill: { up: [157], small: true }, recordPlayer: { up: [158], small: true }, typewriter: { up: [159], small: true }, cookieJar: { up: [160], small: true },
  coffeeMug: { up: [161], small: true }, cocoaMug: { up: [161], small: true }, sunflower: { up: [163], small: true },
  ...Object.fromEntries(['plant', 'monstera', 'cactus', 'succulents'].map((k) => [k, { up: [162], small: true }])),
  ...Object.fromEntries(['bedside', 'piano', 'sweetheart', 'notebook', 'circuit', 'picnic', 'mystery'].map((k) => [k + 'Lamp', { up: [156], small: true }])),
};
// The nearest of our papers and floors, by kind, then by the colour's name; '*' is any other colour.
const PAPER_FOR = {
  stripePaper: { peach: 'strPeach', rose: 'strPeach', pink: 'strPeach', blush: 'strPeach', red: 'strPeach', butter: 'strButter', honey: 'strButter', '*': 'strLilac' },
  knitPaper: { '*': 'knit' }, hollyPaper: { '*': 'knit' }, tilePaper: { sky: 'tileSky', mint: 'tileSky', aqua: 'tileSky', '*': 'tileWhite' },
  starPaper: { '*': 'stars' }, splatterPaper: { night: 'stars' }, heartPaper: { '*': 'hearts' },
};
const FLOOR_FOR = {
  cabinFloor: { birch: 'boards', oak: 'boards', '*': 'walnut' }, stageFloor: { '*': 'walnut' }, flooring: { cherry: 'walnut', walnut: 'walnut' },
  checkerFloor: { mint: 'chkMint', sky: 'chkMint', diner: 'chkDiner', '*': 'chkRose' },
  plaidCarpet: { navy: 'plaidNavy', sky: 'plaidNavy', '*': 'plaidRed' }, tartanFloor: { '*': 'plaidRed' }, libraryCarpet: { '*': 'carpet' }, heartCarpet: { '*': 'carpet' },
  honeycombFloor: { teal: 'chkMint', '*': 'comb' }, weaveFloor: { '*': 'weave' },
};
const nearest = (table, s) => { const t = s && Object.hasOwn(table, s.item) ? table[s.item] : {}; return Object.hasOwn(t, s && s.variant) ? t[s.variant] : t['*']; };
const thingFor = (item) => (Object.hasOwn(THINGS, item) ? THINGS[item] : null);
// Atmochi's named places on its 128-wide picture; the others say where they are (rear:64, wall:104,52). floor-back is the
// desk's place, on the right.
const NAMED = { 'floor-left': ['rear', 16], 'floor-mid': ['rear', 64], 'floor-right': ['rear', 112], 'floor-back': ['rear', 112],
  'wall-left': ['wall', 24], 'wall-mid': ['wall', 64], 'wall-right': ['wall', 104], rug: ['rug', 64, 84] };
const ROW = { rear: 5, back: 7, front: 9 };
function whereIs(place) {
  if (Object.hasOwn(NAMED, place)) return NAMED[place];
  const m = /^(rear|back|front|wall|rug):(\d{1,3})(?:,(\d{1,3}))?$/.exec(place); return m && [m[1], +m[2], +(m[3] || 80)];
}
const cellOf = (x) => 5 + Math.min(6, idiv(Math.max(0, x) * 7, 128));
// Returns what the room is: paper, floor, and a list of [x, y, z, block] in the house's own numbers. The middle of the room
// (x 8, from the door to the back row) always stays free, and so does the back wall's middle, for the framed picture (DG23).
function planRoom(slots) {
  const at = new Map(), key = (x, y, z) => `${x},${y},${z}`, tops = new Map(), left = [];
  const free = (x, y, z) => !at.has(key(x, y, z)), put = (x, y, z, b) => at.set(key(x, y, z), [x, y, z, b]);
  const by = (n) => slots.find((s) => s.place === n);
  const parent = (p) => { let m = /^on-(.+)-(\d+)$/.exec(p) || /^(.+)\/(\d+)$/.exec(p); if (m) return [m[1], +m[2]]; m = /^shelf-(left|mid|right)-(\d+)$/.exec(p); if (m) return ['wall-' + m[1], +m[2]]; m = /^desk-(\d+)$/.exec(p); return m && ['floor-back', +m[1]]; };
  put(5, 1, 10, B.LAMP); put(11, 1, 10, B.LAMP);
  const order = (list, x) => list.slice().sort((a, b) => Math.abs(a - x) - Math.abs(b - x) || a - b);
  const isWindow = (s) => /Window$/.test(s.item), isShelf = (s) => s.item === 'wallShelf' || s.item === 'wallLedge';
  const onWall = [], onFloor = [], rugs = [], things = [];
  for (const s of slots) {
    if (s.place === 'wallpaper' || s.place === 'flooring') continue;
    if (parent(s.place)) { things.push(s); continue; }
    const p = whereIs(s.place), rug = /[rR]ug$/.test(s.item);
    if (!p) left.push(s); else if (p[0] === 'rug' || rug) (rug ? rugs : left).push([s, p]);
    else if (p[0] === 'wall') (isWindow(s) || isShelf(s) ? onWall : left).push([s, p]); else (thingFor(s.item) ? onFloor : left).push([s, p]);
  }
  // windows go in the back wall, beside the picture; shelves on the side walls, two blocks long
  for (const [s, p] of onWall.filter(([s]) => isWindow(s))) {
    const x = order([5, 6, 10, 11], cellOf(p[1])).find((c) => free(c, 2, 4)); if (x === undefined) { left.push(s); continue; }
    put(x, 2, 4, s.item === 'stainedGlassWindow' ? 141 : 140);
  }
  for (const [s, p] of onWall.filter(([s]) => isShelf(s))) {
    const sides = p[1] <= 64 ? [5, 11] : [11, 5], spot = [[sides[0], 9], [sides[0], 5], [sides[1], 9], [sides[1], 5]].find(([x, z]) => free(x, 2, z));
    const used = things.some((q) => parent(q.place)[0] === s.place && thingFor(q.item) && thingFor(q.item).small);
    if (!spot || !used) { left.push(s); continue; }     // a shelf with nothing we have drawn would only look bare
    const [x, z] = spot; for (const d of [0, 1]) put(x, 2, z + d, x === 5 ? 152 : 153);
    tops.set(s.place, [[x, 3, z + 1], [x, 3, z]]);
  }
  // the floor: as near as can be to where the room has it, in the same row, then in another
  const stand = (s, [row, px]) => {
    const t = thingFor(s.item), n = t.wide ? 2 : 1, up = t.up || [t.wide[0]], x0 = cellOf(px) - (n - 1);
    const rows = [ROW[row], ...[5, 9, 7, 6].filter((z) => z !== ROW[row])];
    for (const z of rows) for (const x of order([5, 6, 7, 8, 9, 10, 11], x0)) {
      let ok = true;
      for (let i = 0; i < n; i++) {
        const X = x + i; if (X > 11 || (X === 8 && z > 5) || (z > 5 && z < 9 && t.tall)) ok = false;
        for (let y = 0; y < up.length; y++) if (!free(X, 1 + y, z)) ok = false;
        if (up.length > 1 && z === 5 && ((X > 6 && X < 10) || !free(X, 2, 4))) ok = false;     // not before the picture or a window
      }
      if (!ok) continue;
      if (t.wide) t.wide.forEach((b, i) => put(x + i, 1, z, b)); else up.forEach((b, y) => put(x, 1 + y, z, b));
      if (!t.small && s.item !== 'tv' && s.item !== 'floorLamp' && s.item !== 'floorCushion' && s.item !== 'guitar') tops.set(s.place, Array.from({ length: n }, (_, i) => [x + i, 1 + up.length, z]));
      return;
    }
    left.push(s);
  };
  const size = ([s]) => { const t = thingFor(s.item); return t.wide ? 0 : t.tall ? 1 : t.small ? 3 : 2; };
  onFloor.map((e, i) => [e, i]).sort((a, b) => size(a[0]) - size(b[0]) || a[1] - b[1]).forEach(([[s, p]]) => stand(s, p));
  // the small things on tables and shelves, in the room's order
  things.map((s) => [s, parent(s.place)]).sort((a, b) => a[1][1] - b[1][1]).forEach(([s, [on]]) => {
    const t = thingFor(s.item), spot = t && t.small && (tops.get(on) || []).find(([x, y, z]) => y <= 3 && free(x, y, z));
    if (spot) put(...spot, t.up[0]); else left.push(s);
  });
  // rugs, three blocks by two, in the floor
  for (const [s, p] of rugs) {
    const x = Math.max(5, Math.min(9, cellOf(p[1]) - 1)), want = Math.max(6, Math.min(9, 6 + idiv(Math.max(0, p[2] - 64) * 4, 40)));
    const z = order([6, 7, 8, 9], want).find((q) => [0, 1, 2, 3, 4, 5].every((i) => free(x + i % 3, 0, q + (i > 2 ? 1 : 0))));
    if (z === undefined) { left.push(s); continue; }
    for (let i = 0; i < 6; i++) put(x + i % 3, 0, z + (i > 2 ? 1 : 0), 142 + i);
  }
  return { paper: nearest(PAPER_FOR, by('wallpaper')), floor: nearest(FLOOR_FOR, by('flooring')), blocks: [...at.values()], left: left.map((s) => (Array.isArray(s) ? s[0] : s).item) };
}

function buildHouse(w, house) {
  const X0 = 4, X1 = 12, Z0 = 4, Z1 = 11, tea = house.kind === 'tea', room = house.slots && planRoom(house.slots);
  const FLOOR = tea ? H_.BOARDS : room && room.floor ? (room.floor === 'boards' ? H_.BOARDS : FLOOR_ID[room.floor]) : H_.FLOOR;
  const [LOW, HIGH] = room && room.paper ? [PAPER_ID.panel, PAPER_ID[room.paper]] : [H_.SKIRT, H_.WALL];
  const put = (x, y, z, b) => w.set(C - 8 + x, G - 1 + y, C - 8 + z, b);
  for (let x = X0; x <= X1; x++) for (let z = Z0; z <= Z1; z++) {
    const wall = x === X0 || x === X1 || z === Z0 || z === Z1, corner = (x === X0 || x === X1) && (z === Z0 || z === Z1);
    const way = z === Z0 ? 'N' : z === Z1 ? 'S' : x === X0 ? 'W' : 'E';
    put(x, 0, z, wall ? B.PLANKS : FLOOR);
    for (let y = 1; y <= 3; y++) put(x, y, z, !wall ? B.AIR : corner ? B.LOG : (y === 1 ? LOW : HIGH)[way]);
    put(x, 4, z, wall ? B.PLANKS : H_.CEIL);
  }
  put(8, 1, Z1, B.AIR); put(8, 2, Z1, B.AIR); put(8, 0, Z1, FLOOR);
  for (const x of [6, 10]) put(x, 2, Z1, B.GLASS);
  for (const z of [7, 8]) { put(X0, 2, z, B.GLASS); put(X1, 2, z, B.GLASS); }
  for (let k = 0; k < 4; k++) for (let x = X0 - 1; x <= X1 + 1; x++) {        // the roof, in steps
    put(x, 4 + k, Z0 + k, B.BRICK); put(x, 4 + k, Z1 - k, B.BRICK);
    if ((x === X0 || x === X1) && k) for (let z = Z0 + 1 + k; z <= Z1 - 1 - k; z++) put(x, 4 + k, z, B.PLANKS);
  }
  put(5, 1, 10, B.LAMP); put(11, 1, 10, B.LAMP);
  if (tea) {
    for (let x = 6; x <= 10; x++) for (let z = 5; z <= 7; z++) put(x, 1, z, H_.MAT);
    put(6, 1, 6, H_.CUSH_A); put(10, 1, 6, H_.CUSH_B);
    put(7, 1, 6, H_.TABLE_L); put(8, 1, 6, H_.TABLE_M); put(9, 1, 6, H_.TABLE_R);
    put(7, 2, 6, H_.POT); put(8, 2, 6, H_.PLATE); put(9, 2, 6, H_.CUP);
    put(5, 1, 5, H_.PLANTER); put(5, 2, 5, H_.POTTED); put(11, 1, 5, B.BOOKSHELF); put(11, 2, 5, B.LAMP);
    return;
  }
  if (room) { for (const b of room.blocks) put(...b); return; }
  put(10, 1, 5, H_.DESK_L); put(11, 1, 5, H_.DESK_R);
  for (const [place, [x, y, z]] of Object.entries(PLACES)) {
    const item = house.things[place]; if (!item) continue;
    const parts = Object.hasOwn(ITEMS, item) ? ITEMS[item] : place.startsWith('floor') ? [B.CRATE] : [];
    parts.forEach((b, i) => put(x, y + i, z, b));
  }
}

// ---- nothing fades: shaded grass becomes soft lawn ----
function settle(w) {
  for (let z = 0; z < L; z++) for (let x = 0; x < W; x++) {
    let dark = false;
    for (let y = H - 1; y > 0; y--) {
      const b = w.blocks[(y * L + z) * W + x];
      if (b === B.AIR || (dark && b < B.WATER && b !== B.GRASS)) continue;
      if (dark && b === B.GRASS) w.set(x, y, z, H_.LAWN);
      if (shades(b)) dark = true;
    }
  }
}

// ---- does the world pass? The view on arriving, and the walks (the pet hops one block up, and can drop three) ----
const EYE = 26;                                     // eye height in 1/16 blocks (1.625, as in the game)
function clearView(world, from, targets) {   // targets in 1/16 blocks
  const ex = from.x * 16 + 8, ey = from.y * 16 + EYE, ez = from.z * 16 + 8;
  return targets.every(([tx, ty, tz]) => {
    const n = 4 * Math.max(Math.abs(tx - ex), Math.abs(ty - ey), Math.abs(tz - ez)) >> 2;
    for (let i = 1; i < n; i++) {
      const b = world.get((ex + idiv((tx - ex) * i, n)) >> 4, (ey + idiv((ty - ey) * i, n)) >> 4, (ez + idiv((tz - ez) * i, n)) >> 4);
      if (!passable(b)) return false;
    }
    return true;
  });
}
// The doorway, the two front windows, and both ends of the roof, each just in front of the house.
const FRONT = [[C * 16 + 8, (G + 1) * 16, (DOOR.z + 1) * 16], [(C - 2) * 16 + 8, (G + 1) * 16 + 8, (DOOR.z + 1) * 16], [(C + 2) * 16 + 8, (G + 1) * 16 + 8, (DOOR.z + 1) * 16],
  [(C - 5) * 16 + 8, (G + 5) * 16, (DOOR.z + 1) * 16], [(C + 5) * 16 + 8, (G + 5) * 16, (DOOR.z + 1) * 16]];
function walk(world, from) {                 // every place you can walk to, marked at the feet
  const seen = new Uint8Array(W * H * L), key = (x, y, z) => (y * L + z) * W + x, stack = [[from.x, from.y, from.z]];
  const free = (x, y, z) => passable(world.get(x, y, z)) && passable(world.get(x, y + 1, z));
  const firm = (x, y, z) => { const b = world.get(x, y, z); return !passable(b) && b !== B.WATER; };
  let size = 1; seen[key(from.x, from.y, from.z)] = 1;
  while (stack.length) {
    const [x, y, z] = stack.pop();
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const X = x + dx, Z = z + dz; if (X < 0 || X >= W || Z < 0 || Z >= L) continue;
      for (let Y = y + 1; Y >= y - 3; Y--) {
        if (!free(X, Y, Z)) { if (Y <= y) break; continue; }
        if (Y > y && !passable(world.get(x, y + 2, z))) continue;       // no head room to hop
        if (!firm(X, Y - 1, Z)) continue;
        if (!seen[key(X, Y, Z)]) { seen[key(X, Y, Z)] = 1; size++; stack.push([X, Y, Z]); }
        break;
      }
    }
  }
  return { size, has: (x, y, z) => seen[key(x, y, z)] === 1, near: (x, z, r) => { for (let q = 0; q < H; q++) for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) if (seen[key(x + a, q, z + b)]) return true; return false; } };
}
function yawTo(from, tx, tz) { return idiv((iatan2(tz - from.z, tx - from.x) + QTR) % TURN + 6, 12) & 255; }    // the game's 256ths: 0 north, 64 east

const MAKERS = { meadow: [rollMeadow, meadow], woods: [rollWoods, woods], cove: [rollCove, cove] };
function passes(w, m, spawn) {
  if (!clearView(w, spawn, FRONT)) return false;
  const go = walk(w, spawn);
  if (!go.has(C, G, C)) return false;                                   // through the door, onto the floor
  if (m.sight) { if (!clearView(w, { x: C, y: G, z: DOOR.z + 2 }, m.sight)) return false; }      // out at sea: seen from the door
  else if (m.reach.y ? !go.has(m.reach.x, m.reach.y, m.reach.z) : !go.near(m.reach.x, m.reach.z, m.near || 1)) return false;
  if (m.beach) return m.beach.some((p) => go.has(p.x, SEA, p.z));       // the water's edge
  for (let d = 0; d < 6; d++) for (let a = 0; a < TURN; a += 192) {      // some of the pond's bank
    const p = along(m.pond, a, 5 + d * 2);
    if (go.has(p.x, G, p.z) && m.pondEdge(p.x, p.z) > -48) return true;
  }
  return false;
}

// ---- building the blocks ----
function build(recipe, house) {
  const r = normalise(recipe), hs = normaliseHouse(house), [rollLand, makeLand] = MAKERS[r.choices.land];
  for (let tries = 0; ; tries++) {
    const k = rollLand(r.seed, tries), w = makeWorld();
    const m = makeLand(w, k, { kind: 'tea' });        // the land is judged with the tea room, so a pet's room never changes it
    settle(w);
    const spawn = { x: m.start.x, y: 0, z: m.start.z, yaw: 0, pitch: 0 };
    spawn.y = m.top(spawn.x, spawn.z);
    while (w.get(spawn.x, spawn.y, spawn.z) !== B.AIR && w.get(spawn.x, spawn.y, spawn.z) === B.SLAB) spawn.y++;
    // the house a little to one side (about 17 degrees), so the pond (the Cove: the water) comes into the picture; the eyes a little down
    const side = Math.sign((C - spawn.x) * (m.pond.z - spawn.z) - (DOOR.z - spawn.z) * (m.pond.x - spawn.x)) || 1;
    spawn.yaw = (yawTo(spawn, C, DOOR.z) + side * 12) & 255; spawn.pitch = 4;
    if (tries < 40 && !passes(w, m, spawn)) continue;
    if (hs.kind !== 'tea') buildHouse(w, hs);
    const own = new Uint8Array(256); for (let i = 0; i < w.blocks.length; i++) own[w.blocks[i]] = 1;
    const defs = [LAMP_BLOCK, ...HOUSE_BLOCKS].filter((d) => own[d.id]);
    return {
      recipe: r, house: hs, blocks: w.blocks, defs, spawn, get: w.get,
      settings: { ...k, tries, featureLabel: FEATURES[k.feature], start: m.start, pond: m.pond, spot: m.spot, reach: m.reach, ...(m.more || {}) },
    };
  }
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
  const { recipe, blocks, spawn } = world, env = skyOf(recipe.choices.colour);
  const R = rng(hash(recipe.seed, 0x55554944, strHash(recipe.choices.land)));
  const uuid = new Uint8Array(16); for (let i = 0; i < 16; i++) uuid[i] = R.next() & 255;
  const nb = nbtWriter();
  nb.open('ClassicWorld');
  nb.byte('FormatVersion', 1);
  nb.string('Name', title(recipe));
  nb.bytes('UUID', uuid);
  nb.short('X', W); nb.short('Y', H); nb.short('Z', L);
  nb.open('Spawn'); nb.short('X', spawn.x); nb.short('Y', spawn.y + 1); nb.short('Z', spawn.z); nb.byte('H', spawn.yaw); nb.byte('P', spawn.pitch); nb.close();
  nb.bytes('BlockArray', blocks);
  nb.open('Metadata'); nb.open('CPE');
  nb.open('EnvWeatherType'); nb.byte('WeatherType', 0); nb.close();
  nb.open('EnvColors'); for (const key of ['Sky', 'Fog', 'Cloud', 'Sunlight', 'Ambient']) colour(key, env[key], nb); nb.close();
  nb.open('EnvMapAspect');
  const sea = recipe.choices.land === 'cove';
  nb.short('EdgeBlock', sea ? B.WATER : B.GRASS); nb.short('SideBlock', sea ? B.SAND : B.DIRT);
  nb.int('EdgeHeight', sea ? SEA : G); nb.int('CloudsHeight', 96); nb.float('CloudsSpeed', 0.25); nb.byte('ExpFog', 0);
  nb.close();
  nb.open('BlockDefinitions');   // written as ClassiCube writes them
  for (const d of world.defs) {
    const sprite = d.draw === SPRITE;
    nb.open('Block' + d.id.toString(16).toUpperCase().padStart(4, '0'));
    nb.byte('ID', d.id); nb.short('ID2', d.id); nb.byte('CollideType', d.collide); nb.float('Speed', 1);
    nb.bytes('Textures', Uint8Array.from([...d.faces, 0, 0, 0, 0, 0, 0]));
    nb.byte('TransmitsLight', d.shades ? 0 : 1); nb.byte('WalkSound', d.sound); nb.byte('FullBright', d.light);
    nb.byte('Shape', sprite ? 0 : d.box[4]); nb.byte('BlockDraw', sprite ? d.nudge : d.draw);
    nb.bytes('Fog', Uint8Array.from([255, 0, 0, 0])); nb.bytes('Coords', Uint8Array.from(d.box));
    nb.string('Name', d.name);
    nb.close();
  }
  nb.close();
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

// ---- the whole roll: recipe (and house) in, .cw bytes out ----
function roll(recipe, house) {
  const world = build(recipe, house);
  return { recipe: world.recipe, house: world.house, title: title(world.recipe), cw: gzip(toNBT(world)), blocks: world.blocks, spawn: world.spawn, settings: world.settings };
}

// For the checks and the picture tools.
const _test = { G, C, DOOR, W, H, L, iatan2, cosT, sinT, TURN, COLOURS, PLACES, DEF, SEA };

window.DangoGen = { GENERATOR, VERSION, SIZE, SLOTS, HOUSE_BLOCKS, BLOCKS, passable, skyOf, FEATURES, LANDS, CHOICES, START_RECIPE, seedFromHatchDate, normalise, title, normaliseHouse, planRoom, clearView, FRONT, walk, build, toNBT, gzip, roll, _test };
})();
