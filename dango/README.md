# Dango Blocks: the world generator

Small cosy worlds (192 x 64 x 192) with a little house in the middle, for a third blocks tile. In progress: the Meadow is
here; Woods and Shore come next. Nothing is published, and version 1 is not frozen yet.

- `dango.js`: `roll({ seed, choices: { land: 'meadow', colour: 'mint' } }, house)` gives a ClassiCube world (`.cw`). The land
  comes from the recipe; the house is a second input (the tea room, or a pet's room), so a rearranged room leaves the land alone.
  The same input gives the same bytes in Node and browsers. The furniture's block numbers (100 to 130) are saved in every world:
  add to the end, never renumber.
- `test/`: `node --test dango/test/*.test.mjs` (also part of `npm test`). `node dango/test/prove.mjs` breaks the generator in
  twelve ways and shows each one is caught (about four minutes). `make-expected.mjs` records the worlds' checksums again after a
  change on purpose. `python3 dango/check_browser.py` compares Chromium's bytes with Node's.
- Pictures: `topview.mjs` (from above, with `pack_colours.py`), `shots.py` and `view_world.mjs` (in the real game), `sheets.py`.

The pack is `build/make_dango.py`. The checks also run the generator over the rules the game's physics needs: no water beside
air, no grass or flowers in the shade, and no classic mushrooms or saplings.
