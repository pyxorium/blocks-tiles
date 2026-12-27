# Dango Blocks: the world generator

Small cosy worlds (192 x 64 x 192) with a little house in the middle, for a third blocks tile. Three
lands: the Meadow, the Woods and the Cove. Nothing is published. Version 1 is frozen (Dec 26 2026, `ccdacda`): its worlds must
stay byte for byte the same, so any change to a land, a colour or a block number is a version 2.

- `dango.js`: `roll({ seed, choices: { land: 'meadow', colour: 'mint' } }, house)` gives a ClassiCube world (`.cw`). The land
  comes from the recipe; the house is a second input (the tea room, or a pet's room), so a rearranged room leaves the land alone.
  The same input gives the same bytes in Node and browsers. The furniture's block numbers (100 to 213) are saved in every world:
  add to the end, never renumber.
- `test/`: `node --test dango/test/*.test.mjs` (also part of `npm test`). `node dango/test/prove.mjs` breaks the generator in
  29 ways and shows each one is caught (about twenty minutes; the checks alone take about three). `make-expected.mjs` records the worlds' checksums again after a
  change on purpose. `python3 dango/check_browser.py` compares Chromium's bytes with Node's.
- Pictures: `topview.mjs` (from above, with `pack_colours.py`), `shots.py` and `view_world.mjs` (in the real game), `sheets.py`.

The pack is `build/make_dango.py`. The checks also run the generator over the rules the game's physics needs: no water beside
air, no grass in the shade, and no classic flowers, mushrooms or saplings.

The Woods' and the Cove's leaves are blocks of our own, with a lighter picture underneath (the game darkens bottom faces to
half). The Meadow keeps the game's own leaves, so its worlds are as round 1 left them. The ladder is climbed by holding jump.

A pet's room can be given as its record has it: `{ kind: 'room', slots: [{ place: 'rear:64', item: 'fireplace', variant: 'brick' }, …] }`.
`planRoom` finds each thing's place in the house (7 wide, 6 deep), the nearest of our wall patterns and floors, and lists what it
left out. Things we haven't drawn are left out, never a plain box. The older form (`things`, with `desk-1`) still gives the same bytes.

Dec 26, stage 3: Atmochi's `floor-right` is against the back wall, on the right (it was in the middle row). No recorded world has it.
