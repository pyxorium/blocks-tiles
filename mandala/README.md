# Mandala Blocks: the world generator (stage 1)

Mandala Blocks is a second blocks tile, still being built ("Mandala Blocks" is a working name). Its worlds are rolled from a recipe and are symmetric around a centre. This folder holds the generator, and for now it runs outside the game: stage 3 puts it in the tile's page, beside `tile-host.js`.

A recipe is a family, a number of points, a palette and a seed:

```js
import { roll } from './mandala.js';
const r = roll({ seed: 4417, choices: { family: 'garden', points: 8, palette: 'jade' } });
// r.cw: the world as a ClassiCube .cw file (Uint8Array); r.title: "Petal garden · 8 points · Jade · seed 4417"
// r.recipe: { generator: 'mandala', version: 1, seed, choices } (the shape the world record will carry)
```

- **Families** and the points each allows:
  - terraces to a central pavilion (4, 6, 8)
  - a petal garden with water channels (6, 8, 12)
  - a sunken amphitheatre (6, 8, 12)
  - a star fort (4, 6, 8)
  - a lotus pond (6, 8, 12)
- **Palettes**: desert stone, jade, snow, sunset. A palette sets the blocks, and the sky, fog, sunlight and shadow colours stored in the `.cw` file.
- **Worlds** are 256 × 64 × 256 with a plain ground beyond the edge. They use ClassiCube's own blocks only (ids 0 to 65), so the same file opens in Thunderbird Blocks and in plain ClassiCube.
- **The same recipe always gives the same bytes**, in Node and in browsers:
  - the maths is whole-number only, with a cosine table written out in the file
  - it makes its own seeded random numbers, with `Math.imul` only
  - its square root is corrected to the exact whole number
  - it uses its own small gzip, so the file doesn't depend on the platform's compressor
  - nothing uses `Math.sin`, `Math.cos`, `Math.random` or the clock
- **Symmetry:** each column is folded back into one wedge and drawn from where it lands there, so every arm is the same. With 4 and 8 points, a quarter turn and both mirrors are exact on the grid. With 6 and 12 points, both mirrors are exact, and the turn from arm to arm is as close as the square grid allows (small stair-steps on some edges).

## Files

| File | What it does |
| --- | --- |
| `mandala.js` | The generator. It also exports `FAMILIES`, `PALETTES` and `CHOICES` (the table the "New world" screen will draw its buttons from), plus `build`, `toNBT` and `gzip`. |
| `test/mandala.test.mjs` | The checks, run with `npm test` directly in `C:\thunderbird-cafe\thunderbird-blocks`. They cover:<br>• the same bytes every run (`test/expected-v1.json`)<br>• the file reads as a ClassicWorld<br>• exact mirrors and quarter turns<br>• how closely 6 and 12 points match<br>• no forbidden maths<br>• the choices table<br>• speed |
| `test/make-expected.mjs` | Writes `test/expected-v1.json`. Run it only while version 1 is still settling: once the starting mandala is chosen, version 1 is frozen, and a change means version 2. |
| `make_sheets.mjs` | `node make_sheets.mjs OUT_DIR [--seeds=4417,901] [--cw]` rolls every family, point count and palette for each seed. It writes a picture from above of each (`maps/`), the worlds themselves with `--cw` (`worlds/`), and `index.json`. |
| `topview.mjs` | The picture from above: one pixel per block, in the Storybook pack's colours (`storybook-colours.json`, each block's top texture averaged from `make_pack.py`'s Storybook `terrain.png`). |
| `sheets.py` | Lays the pictures out on contact sheets (`mandala-s1-*.png`). |
| `view_world.mjs`, `shots.py` | Pictures from the air in the real game. `shots.py` copies the version 7 tile with a rolled world in place of Soria Moria, and stands the player on one glass block high over the south side, looking down. |
| `check_browser.py` | Rolls every recipe in `test/expected-v1.json` in Chromium and compares the bytes with Node's. |

`sheets.py`, `shots.py` and `check_browser.py` run in a Claude chat's sandbox: they need Python with Pillow and Playwright.

## Cultural care

The generator uses geometry, gardens and architecture only. It draws no figures, no scripts and no shrines; the centrepieces are pavilions, fountains, trees and keeps. The symmetric designs of many cultures are its inspiration (Indian and Tibetan mandalas, Islamic geometric gardens, rose windows, star forts), without it claiming to be any of them.
