# Mandala Blocks: the world generator (stage 1)

Mandala Blocks is a second blocks tile, still being built ("Mandala Blocks" is a working name). Its worlds are rolled from a recipe and are symmetric around a centre. This folder holds the generator. Since stage 3 the tile's page ships it (as `mandala-gen.js`, made by `build/make_tile.py`), rolls the starting world with it and rolls every world on the "New world" screen.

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
  - **Rivers** (4, 6, 8): a vanilla-looking land with a symmetric plan. A mountain in the middle holds a crater lake, and rivers leave it at even angles down waterfalls. From there each river goes its own way:
    - it wanders in long bends (kept well clear of its neighbours)
    - it widens as it goes, and some pass through one or two pools or basins
    - it steps down one block at a time to an end lake of its own size, at its own distance out

    Between the rivers, each wedge has its own landscape: forest, dunes, a canyon, hills or a meadow, with pockets and slivers of another landscape inside. The landscapes meet along the rivers. The seed spreads them out in one of three ways: all alike (echo), two taking turns (alternate), or each its own (mixed). Only the plan is symmetric; the ground is noise, so every wedge and every river is its own.
- **Palettes**: desert stone, jade, snow, sunset. A palette sets the blocks, and the sky, fog, sunlight and shadow colours stored in the `.cw` file.
- **Worlds** are 256 × 64 × 256 with a plain ground beyond the edge. They use ClassiCube's own blocks (ids 0 to 65), so the same file opens in Thunderbird Blocks and in plain ClassiCube. The one exception is Rivers' waterfalls: they use a block defined in the world's own file (see below), which plain ClassiCube also reads.
- **The water stays put.** ClassiCube's physics spreads any water, even still water, into air beside or below it. So no water block may have air beside or below it (a check makes sure), and Rivers' falls use **Waterfall**, block 80: it has water's look and is swum through like water, but it has no physics. Its definition travels in the `.cw` file (CPE BlockDefinitions, written the way ClassiCube writes them). In the Snow palette the rivers and their falls are ice, so no definition is needed.
- **The same recipe always gives the same bytes**, in Node and in browsers:
  - the maths is whole-number only, with a cosine table written out in the file
  - it makes its own seeded random numbers, with `Math.imul` only
  - its square root is corrected to the exact whole number
  - it uses its own small gzip, so the file doesn't depend on the platform's compressor
  - nothing uses `Math.sin`, `Math.cos`, `Math.random` or the clock
- **Symmetry:** each column is folded back into one wedge and drawn from where it lands there, so every arm is the same. With 4 and 8 points, a quarter turn and both mirrors are exact on the grid. With 6 and 12 points, both mirrors are exact, and the turn from arm to arm is as close as the square grid allows (small stair-steps on some edges). Rivers is the exception: its symmetry is in its plan, not its blocks.

- **Where "Walk in" puts the player** (stage 3): `arrival(rolled)` takes `roll()`'s result and gives `{ x, y, z, yaw, pitch }`. For Rivers that is dry ground just inside the ring path, on the arm nearest the south, facing the centre, so the valley, its river and the mountain's falls lie ahead. Every other family uses the world's own spawn. It isn't part of the world (no world's bytes change), so it can change without a new version.

## Files

| File | What it does |
| --- | --- |
| `mandala.js` | The generator. It also exports `FAMILIES`, `PALETTES` and `CHOICES` (the table the "New world" screen will draw its buttons from), plus `build`, `toNBT` and `gzip`. |
| `test/mandala.test.mjs` | The checks, run with `npm test` directly in `C:\thunderbird-cafe\thunderbird-blocks`. They cover:<br>• the same bytes every run (`test/expected-v1.json`)<br>• the file reads as a ClassicWorld<br>• exact mirrors and quarter turns<br>• how closely 6 and 12 points match<br>• no forbidden maths<br>• the choices table<br>• speed<br>• the water staying put<br>• for Rivers: the rivers at even angles and never dry, the water joined from the crater lake to every river's lake, the wedges' landscapes, and the Waterfall block |
| `test/make-expected.mjs` | Writes `test/expected-v1.json`. Run it only while version 1 is still settling: once the starting mandala is chosen, version 1 is frozen, and a change means version 2. |
| `make_sheets.mjs` | `node make_sheets.mjs OUT_DIR [--seeds=4417,901] [--cw]` rolls every family, point count and palette for each seed. It writes a picture from above of each (`maps/`), the worlds themselves with `--cw` (`worlds/`), and `index.json`. |
| `topview.mjs` | The picture from above: one pixel per block, in the Storybook pack's colours (`storybook-colours.json`, each block's top texture averaged from `make_pack.py`'s Storybook `terrain.png`). |
| `sheets.py` | Lays the pictures out on contact sheets (`mandala-s1-*.png`). |
| `view_world.mjs`, `shots.py` | Pictures in the real game. `shots.py` copies the version 7 tile with a rolled world in place of Soria Moria. From the air, the player stands on one glass block high over the south side, looking down; with the height `foot`, the player stands on a riverbank. `SHOT_WAIT` (milliseconds) waits longer before the picture, so the game's physics has time to run. |
| `check_browser.py` | Rolls every recipe in `test/expected-v1.json` in Chromium and compares the bytes with Node's. |

`sheets.py`, `shots.py` and `check_browser.py` run in a Claude chat's sandbox: they need Python with Pillow and Playwright.

## Cultural care

The generator uses geometry, gardens, architecture and landscape only. It draws no figures, no scripts and no shrines; the centrepieces are pavilions, fountains, trees and keeps. The symmetric designs of many cultures are its inspiration (Indian and Tibetan mandalas, Islamic geometric gardens, rose windows, star forts), without it claiming to be any of them.
