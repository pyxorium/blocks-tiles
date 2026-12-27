# Dango Blocks: the world generator

Small cosy worlds (192 x 64 x 192) with a little house in the middle, for a third blocks tile. Three
lands: the Meadow, the Woods and the Cove. Nothing is published, and version 1 is not frozen until round 2 is approved.

- `dango.js`: `roll({ seed, choices: { land: 'meadow', colour: 'mint' } }, house)` gives a ClassiCube world (`.cw`). The land
  comes from the recipe; the house is a second input (the tea room, or a pet's room), so a rearranged room leaves the land alone.
  The same input gives the same bytes in Node and browsers. The furniture's block numbers (100 to 138) are saved in every world:
  add to the end, never renumber.
- `test/`: `node --test dango/test/*.test.mjs` (also part of `npm test`). `node dango/test/prove.mjs` breaks the generator in
  24 ways and shows each one is caught (about twenty minutes; the checks alone take about three). `make-expected.mjs` records the worlds' checksums again after a
  change on purpose. `python3 dango/check_browser.py` compares Chromium's bytes with Node's.
- Pictures: `topview.mjs` (from above, with `pack_colours.py`), `shots.py` and `view_world.mjs` (in the real game), `sheets.py`.

The pack is `build/make_dango.py`. The checks also run the generator over the rules the game's physics needs: no water beside
air, no grass in the shade, and no classic flowers, mushrooms or saplings.

The Woods' and the Cove's leaves are blocks of our own, with a lighter picture underneath (the game darkens bottom faces to
half). The Meadow keeps the game's own leaves, so its worlds are as round 1 left them. The ladder is climbed by holding jump.
