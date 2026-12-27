# Blocks tiles

Block-building web tiles built on [ClassiCube](https://github.com/ClassiCube/ClassiCube), with our own art, music and sounds.

**Thunderbird Blocks** (Tbird Blocks) is the first. It's a little world to wander and build in. You start on a dark hill in Soria Moria, and far away on the last ridge something gold is glittering. Worlds can be saved as `cafe.thunderbird.blocks.world` records on the player's own account, and joined by gateways made of portal panes.

- The tile: `at://did:plc:6vxjigxrqizmbo56gojxico3/ing.dasl.masl/3n3zem5m6qktq` (version 7, republished in place for each version)
- Plays on [Raku](https://raku.lexicographer.space/), [mu.social](https://mu.social/) and [appmosphe.re](https://appmosphe.re/)
- Written up on [thunderbird.cafe](https://thunderbird.cafe/)

A second tile, **Mandala Blocks** (`at://did:plc:6vxjigxrqizmbo56gojxico3/ing.dasl.masl/3n47l4ie3ksmy`, published Dec 2026 and republished in place for each version), is built here too. Its worlds are rolled from a recipe and are symmetric around a centre, seen from above before you walk in. Both tiles build from the same patch: Mandala Blocks with one more build flag, `CC_TILE_ROLL`.

## What's here

| Folder | What it holds |
| --- | --- |
| `tiles/thunderbird/` | Thunderbird Blocks exactly as published: the page, the game (`ClassiCube.js`, `static/ClassiCube.wasm.bin`), the packs, the Soria Moria world, the music and sounds, `manifest.json`. Only a folder in `tiles/` is published (each holds only its tile's files). |
| `build/` | Everything the tiles are made from: our patch to ClassiCube, the Python scripts that draw the packs, build the world and make the music and sounds, the page's source, the card pictures, and the checks. **`build/README.md` is the full guide.** |
| `lexicons/` | `cafe.thunderbird.blocks.world`, published from thunderbird.cafe (since Mandala Blocks stage 4 with an optional `recipe`: where a rolled world came from). |
| `scripts/`, `test/` | The lexicon publish script, the [ATmosphere Games](https://atmosphere.games/) listing script (`publish-define.mjs`: Thunderbird Blocks, or Mandala Blocks with `--tile mandala`; listed under the developer, https://atmosphere.games/pyxorium.com/thunderbird-blocks and `/mandala-blocks`), and their tests. |
| `tiles/mandala/` | Mandala Blocks as built at stage 3 (not published yet): the page with its generator, the game built with `CC_TILE_ROLL`, the Mandala, Storybook and Winter packs, the music and sounds, `manifest.json`. |
| `mandala/` | Mandala Blocks' world generator (the page ships it as `mandala-gen.js`): `mandala/README.md`. |
| `tiles/dango/` | Dango Blocks as built at stage 3 (not published): the page with its generator, the game built with `CC_TILE_DANGO` and `CC_TILE_PET`, the Dango pack in eight colours beside Storybook, Winter and Mandala, three tunes, `manifest.json`. |
| `dango/` | Dango Blocks' world generator (in progress, nothing published): small cosy worlds with a house in the middle: `dango/README.md`. |
| `published.json` | What has been published: the lexicon's record and CID, and each listing under `define` by its record key. |

## ClassiCube

The game is ClassiCube by UnknownShadow200, with our changes as one patch (`build/thunderbird-blocks-classicube.patch`). These tiles are an independent project, not affiliated with or endorsed by ClassiCube. ClassiCube is under the BSD 3-clause licence. Its notice ships with the tile as `tiles/thunderbird/LICENSE-ClassiCube.txt`, and it begins:

> Copyright (c) 2014 - 2024, UnknownShadow200. All rights reserved.

See that file for the full terms and the licences of the code ClassiCube includes.

The ClassiCube source isn't in this repo. To rebuild the game (on Linux, with Ubuntu's `emscripten`):

```sh
git clone https://github.com/ClassiCube/ClassiCube.git
cd ClassiCube
git checkout ed047e7f1bb79f7fed197028dc0ebe8b72cd7a64
git apply ../build/thunderbird-blocks-classicube.patch
sudo apt-get update && sudo apt-get install -y emscripten
make -f misc/makefiles/webtile.mk RELEASE=1
```

This writes `ClassiCube.js` and `ClassiCube.wasm`. Every change in the patch is marked "Block sandbox tile" or "Thunderbird Blocks tile", and each one is described in `build/README.md`.

## Rebuilding the tile and running the checks

Everything else is made by the scripts in `build/`, and they give the same bytes every time:

- `make_pack.py` makes the Storybook and Winter packs (drawn by `make_terrain.py`)
- `make_soria_moria.py` makes the world
- `make_music.py` and `make_sounds.py` make the music and sounds
- `portal_worlds.py` makes the gateway test worlds
- `make_tile.py` puts the tile folder together

The checks are `check_blocks.py`, `check_chains.py`, `check_round8.py` and `check_round9.py`, and for building together (version 8, in progress: stages 1 to 3; Raku answers the tile in a room since stage 3) `check_together.py` with the test room (`serve_room.py`, `page/test-room.html`). `make_pack.py OUT --builders` draws the six Builders a session's players choose from. `build/README.md` gives each command in full.

The lexicon's tests run with Node 22 or later, directly in this folder:

```sh
npm test
```

To publish the lexicon (thunderbird.cafe only; the app password comes from `$env:BSKY_APP_PASSWORD` or is asked for, never stored):

```sh
npm run publish-lexicons
```

## The art, music and sounds: CC0

The Storybook and Winter texture packs, the Soria Moria world, the six music pieces and the footsteps and block sounds are by Thunderbird Cafe. They're all generated from code for this tile, with no samples, and dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (`tiles/thunderbird/ART-LICENSE.txt`). The Soria Moria view is inspired by Theodor Kittelsen's painting "Far, far away he saw something bright and glittering" (1900, public domain).

## Not in this repo

- Earlier versions of the tile (versions 4 to 6)
- The music and sound drafts. `make_music.py --round 1` and `make_sounds.py --style a` remake them.
- Any ClassiCube checkout
