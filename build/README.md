# Thunderbird Blocks, Mandala Blocks and Dango Blocks: how the tiles are made

Everything in `..\tiles\thunderbird\` (Thunderbird Blocks) is made from what is in this folder. Only a tile's folder in `..\tiles\` is published (appmosphe.re's
Publish uploads every file in the folder it's given, so nothing from here goes in there).

The ClassiCube build runs on Linux (it was made in a Claude chat's sandbox; Ubuntu's `emscripten` 3.1.6).
Nothing here needs to run on Windows unless the tile is rebuilt.

## The game

1. `git clone https://github.com/ClassiCube/ClassiCube.git` and `git checkout ed047e7f1bb79f7fed197028dc0ebe8b72cd7a64`
2. `git apply thunderbird-blocks-classicube.patch` (17 files; stages 1 to 5, the Dec 6 round (L1, L2, L4, L5), version 4 (C1, C2),
   round 7's music and sounds, round 7's worlds as records, round 8's packs and new blocks, round 9's gateways, Mandala Blocks'
   rolled worlds, and building together's stages 1 and 2, version 8)
3. `sudo apt-get install -y emscripten` (after `sudo apt-get update` on a fresh machine)
4. `make -f misc/makefiles/webtile.mk RELEASE=1` writes `ClassiCube.js` and `ClassiCube.wasm` (Thunderbird Blocks; since
   building together's stage 1 with `CC_TILE_TOGETHER`, for version 8: built without that flag, the game is version 7 byte for
   byte, checked Dec 9)
5. `make -f misc/makefiles/webtile-roll.mk RELEASE=1` writes `ClassiCube-roll.js` and `ClassiCube-roll.wasm` (Mandala Blocks:
   the same flags plus `CC_TILE_ROLL`, in its own `build/webtile-roll` folder; since its building together round, stage 2,
   with `CC_TILE_TOGETHER` too, for version 3). Thunderbird Blocks' game from the same patch is still version 8 byte for
   byte (checked Dec 10).
6. `make -f misc/makefiles/webtile-dango.mk RELEASE=1` writes `ClassiCube-dango.js` and `.wasm` (Dango Blocks: Mandala Blocks'
   flags plus `CC_TILE_DANGO` and `CC_TILE_PET`). The other two games from the same patch are still byte for byte Thunderbird
   Blocks version 10's and Mandala Blocks version 5's (checked Dec 26, from a fresh checkout).

What the patch changes (every change is marked "Block sandbox tile" or "Thunderbird Blocks tile"):
- `misc/makefiles/webtile.mk` (new): the tile's build (`-DCC_TILE_SYSFONT -DCC_TILE_ABOUT -DCC_TILE_INPUT -DCC_TILE_MUSIC -DCC_TILE_WORLDS
  -DCC_TILE_BLOCKS -DCC_TILE_PACKS -DCC_TILE_PORTALS -DCC_TILE_TOGETHER`, no `.html`). `misc/makefiles/webtile-roll.mk` (new,
  Mandala Blocks): the same nine flags with `-DCC_TILE_ROLL` (`CC_TILE_TOGETHER` added in Mandala Blocks' building together
  round, stage 2, Dec 10).
- Dango Blocks, stage 3 (Dec 26; `claude/dango-blocks-plan.md`, DG2 to DG91). Two flags, so the pet could be switched on in the
  other tiles later (DG1):
  - `CC_TILE_DANGO`, the world side. `Tile_Web.c`: Walk in is a **glide** (`Tile_OverviewGlide`, 3.2 s, from the view from above
    down to the player's eyes; the clouds and the haze come back on the way; a click, Escape, Enter or Space goes straight
    down), also from "View from above..."; the view turns **from the first frame** and again a second after letting go.
    (Found: Mandala Blocks' pause at opening is its start screen letting go of a drag nobody made, which starts the
    four-second wait. For its next rebuild.) Three tunes in place of folk and ambient; the page's table of **house blocks
    defined in every world** (`Module.tileBlocks`), one of each four-way piece in the block list, the game's own Dandelion,
    Rose and mushrooms left out; `Tile_RollHere()` (Walk in where a saved home's file says). `Formats.c`: a saved world keeps
    the way you were facing (upstream keeps only the place). `Menus.c`: the glide's own empty screen; About's words.
  - `CC_TILE_PET`, `Tile_Pet.c` (new): the pet and the framed picture. The walking is the approved mockups', on real blocks:
    it hops one up, drops three, goes round furniture, floats, finds the door (a search over the blocks round you), waits
    while you fly or dive, pops back when left behind or shut in. `Game.c`: drawn after the players, its shadow and hearts
    after the world. `InputHandler.c`: a breaking click on it is a pat, and nothing breaks until the button is let go; a
    quick tap on a phone pats it under the finger. `Menus.c`: "Pet: on / off" under the New world row. `Tile_TestPet`,
    `Tile_TestPetAt` and `Tile_TestPetRun` are for the checks.
- Mandala Blocks gets building together, stage 2 (`CC_TILE_ROLL` and `CC_TILE_TOGETHER` together; `claude/mandala-together-notes.md`,
  MT2, MT3, MT7): `Menus.c`: **in a room, Build together's wide button just below the "New world..." / "View from above..." row,
  above Back to game** (the five rows 50 apart, or 45 in a box under 440 high so Back to game stays clear; in a narrow, tall
  box the column's rows 41 apart; stepping order: title, the six, the row, the button, Back to game, About); outside a room
  the menu is version 2's. **New world greyed in a session** (`Tile_RollBlocked()` in `Tile_Web.c`, from the page's
  `Module.tileRoll.blocked()`; a click on it does nothing, Left and Right across the row skip it); View from above still
  opens, for that player alone. The touch "..." screen's button needed nothing new (`TouchUI.c` is shared). **The tap after
  a pinch** (stage 5's Android finding): when the tile loses focus, ClassiCube forgets every touch without lifting it
  (`Input_Clear`), so the grab kept a finger that never lifted (the view stayed held; the next touch in that finger's
  place carried on from where it was last seen and could snap the tilt); now the grab forgets its fingers then too
  (`Tile_GrabInit`, called from `Tile_RollInit`), and a press for a pointer it still holds starts afresh there. **The
  right stick slower:** `GRAB_PAD_DEG` 1.20 to 0.77 (a gentle push, 0.15, turns about 45 degrees a second instead of 72;
  the web build scales the stick by 8, so a full push is much faster than the old comment's "about 70 a second").
- Private worlds stage 3 (Raku's, Dec 13; `claude/blocks-private-worlds-stage3-scope.md`, S3-1 to S3-8; the page only, in
  `together.js`, both tiles; no game rebuild): **a session on a private world** (its address an `at:space/…` one): before
  joining, the copy asks its own host (`may-join { uri }` → `{ uri, ok, by }`); until it says yes the world isn't named
  ("pyxorium is building in a private world", no "Esc > Join" line), the Join screen says "This world is private" with
  Join greyed, and "Sam saved …" passes that copy by; opening the Join screen asks again (added meanwhile). A gateway trip
  into a private world names it only for copies let in, and a copy whose host can't fetch it (`world-fetch-failed` with
  `reason: 'private'`) plays on alone: "The session went into a private world you weren't added to. You're building alone
  here now." `session-info { in, uri, starter, lead, members }` to the host when it changes; `session-remove { name }` from
  the host: the session's owner removes a signed-in builder of that name. The hello says `together: 2`. **The
  session-address fix** (Mandala's stage 3 finding): a session started on a world never saved learns its address when its
  owner first saves it (`saved` with `first: true`; never a private address). `check_together.py`: parts `private` (three
  copies) and `address`, breakages `no-gate`, `no-private-trip`, `no-ask-again`, `no-address`; the test room answers
  `may-join` from `window.roomAccess`. **The 200 ms arrival race** (BT19; seen in the full runs since stage 2, "Ada too
  arrives apart … not where Robin stands"): someone who joined just before may not have said where they stand yet, so a
  newcomer works out their spot as their copy did, in the order they joined (`arrivalFor`); part 2 at 200 ms passes on
  both tiles. Rode along (Thunderbird Blocks version 9, page-only): the Mandala pack (`check_blocks.py` expects its file),
  the iOS long-press CSS, and the ClassiCube line "an independent project, not affiliated with or endorsed by ClassiCube"
  (Mandala's `index.html` too).
- Building together, stage 3 (Raku and rooms, BT26 and BT27; Dec 9; the page only, the patch unchanged): `world-saved`
  gains `uri` (in a session, the session's world); `world-recorded { uri, title, inPlace }` from the host: a save in place
  of the session's own world becomes the event `{ t: 'saved', w, uri, title }`, a yellow "Sam saved Storybook Cove" in every
  game and `session-saved` to each copy's own host (Raku's link under the card); alone, the record becomes the open
  world's address; `session-state { in }` to the host when a copy goes into a session or comes out; `save-world` in a
  session saves the session's world through the page (the game's world there has no name of its own); and a fix found by
  Raku's room check: no movement message while a gateway trip's level loads (the page threw on a missing position).
- Building together, stage 4 (Dec 9; a finding from the owner's local check in Raku): **in a session, Save level's box
  came up blank** (a level from a server leaves the game's world without a name, so the player had to type one). The patch
  adds `Tile_TogetherSetName(name)` in `Tile_Web.c`: each level that arrives while in a session takes that name (World.Name,
  what Save level's box shows); the page names the session's world as `saveWorld` names its file, on joining and after a
  gateway trip, and clears it on leaving. Test export `Tile_TestWorldName`. `check_together.py`: three new checks (parts 2
  and 3) and the breakage `no-name`; they fail on the stage 3 page.
- Building together, stage 2 (`CC_TILE_TOGETHER`, BT20 to BT23; owner, Dec 9: the mockup approved as drawn): **the session's
  controls, drawn by the game from what the page says** (`Module.tileTogether`, `page/tile-host.js`). `Menus.c`: in a room,
  one wide button under the pause menu's six (the six a row higher, where Mandala Blocks has its row; its words from the
  page: "Build together...", "Join sam...", "Building together..."; outside a room the menu is version 7's), and the
  **TogetherScreen**: a title, a line, "Your Builder" and the six Builders (pictures from the page, the chosen one framed,
  names under those in use), up to six rows of people (a small Builder, the name white or grey, Remove), up to three
  buttons, Back to game; built again in place when the page's version changes, closed when its title is empty.
  `TouchUI.c`: the same button in the touch "..." screen, between Chat/Fog and Controls. `Protocol.c`: no "Server software"
  line for the page's own server (a real server's still shows). `Tile_Web.c`: the bridge (`Tile_TogText`, `Tile_TogNum`,
  `Tile_TogDo`, `Tile_TogPicture`), `Tile_TogetherMessage(type, text)` (a line of one of ClassiCube's message types: the
  top-right status lines, the announcement), and for the checks `Tile_TestStatus`, `Tile_TestTogetherScreen`,
  `Tile_TestTogetherPress`, `Tile_TestPauseTogether`, `Tile_TestOtherName`, `Tile_TestChanged`, `Tile_TestShowMenu`.
- Building together, stage 1 (`CC_TILE_TOGETHER`, BT16; every change marked "building together"): **switching the running
  game between playing alone and a session.** ClassiCube picks single-player or multiplayer once, as it starts (`Server.c`,
  `OnInit`). `Server.c`: `Tile_ServerToMulti(address, port)` (single-player's physics freed, the multiplayer handlers, the game
  reset as after a disconnect, then "Connecting to..") and `Tile_ServerToSingle()` (the connection closed, the other players
  removed, single-player's handlers and physics again, the blocks' own permissions and definitions back; the page then opens
  a world). `Tile_Web.c`: `Tile_TogetherJoin(address, port)`, `Tile_TogetherLeave()`, `Tile_TogetherState()` (1 in a
  session), `Tile_TogetherWriteWorld(path)` (the world a session starts from, written quietly outside `maps/`, through
  `Menus.c`'s `Tile_SaveWorldTo`, now shared with Mandala Blocks); for the checks `Tile_TestPlace(x, y, z, block)` (as the
  player's click: the server hears it), `Tile_TestSay(text)`, `Tile_TestOther(entity, which)`, `Tile_TestWorldSum()`,
  `Tile_TestEnv(which)`. In a session the game speaks ClassiCube's Classic protocol, unchanged, to a small server in the page
  (`page/tile-host.js`, section 6), so a real server could take its place later (option 2).
- Mandala Blocks, stage 3 (`CC_TILE_ROLL`; every change marked "Mandala Blocks tile"): **rolled worlds.** The page rolls them
  (the generator) and hands them over as files; the game only shows them, so the C code knows nothing of mandalas.
  `Tile_Web.c`: the **view from above** (a camera of its own, turning once in two minutes round the world's middle, 50 degrees
  down, as far out as the whole world needs to fit the box; no player, hotbar, crosshair or held block; the clouds lifted and
  the player's view distance at 1024 while it shows, both put back after); **keeping the world the player was in** when
  "New world" opens (saved quietly as `tile-keep.cw`, outside `maps/`, so the page hears nothing; with where they stood and
  whether it had unsaved changes), for Back; and the page's side, `Module.tileRoll` (text, count, cycle, roll, seed, walkIn,
  back, enter, opened, busy, version). For the page: `Tile_RollStart()` (open on the start once the starting world has
  opened), `Tile_RollShow(path)` (a rolled world behind the screens), `Tile_RollPlace(x, y, z, yaw, pitch)` (Walk in),
  `Tile_RollBack()` (0 back in the kept world; 2 back to the start), `Tile_RollClose()` (a host's world arrives). For the
  checks: `Tile_TestRoll(which)` and `Tile_TestRollEnter()`. `Menus.c`: the **start** (the recipe's line at the top,
  "Walk in" and "New world..." low down; Escape does nothing) and the **"New world" screen** (one cycling button per choice:
  a click or Right is next, a right click or Left is back; the Seed line, which becomes a typed box in place: Enter rolls the
  number, Escape leaves it; Roll and Walk in; Back, also Escape; a lighter shade than the other menus, so each roll shows);
  **"New world..."** and **"View from above..."** side by side under the pause menu's six (the six move a row up); "View from
  above" shows the world the player is in, as it is, turning from above, and "Walk in" or Escape puts them back exactly where
  they stood (only the camera changes). **Grabbing the view** (round 2) on all three screens: a drag on empty space (mouse or
  one finger) turns it the way the pointer goes and tilts it (25 to 90 degrees, 90 truly straight down), two fingers pinch
  to zoom, the wheel zooms
  (from a quarter of the whole-world distance out to half again beyond it; that distance is the same at every tilt, so
  tilting only tilts: a fix from the owner's preview, Dec 9), the right stick turns and tilts, the triggers zoom (LT out, RT
  in). It aims at the ground (the edge's height) and the picture is lifted 3% of the box (a lens shift in the projection),
  so the world sits in the middle of the room between the recipe line and the buttons at every tilt and zoom (owner's
  screenshot, Dec 9: at 80 degrees the ring sat about 40 px low). Left and right (the arrow keys, the D-pad, the left
  stick) move between buttons side by side: the start's two, New world's Roll and Walk in, the pause menu's new row (on a
  choice button they step its options); the pause menu steps from the six into the new row, then Back to game and About;
  these screens and the pause menu open with nothing highlighted. The slow turn stops
  while held and eases back in 4 s after; a new roll keeps the angle and zoom. Every pointer is tracked by its id: the view
  turns only with exactly one down, and when one of two lifts the other carries on from where it is (the dice tiles' pinch
  fix). The page captures the mouse on a press, so a drag let go outside the box still ends. The About screen's title and
  lines (stage 3's words, final at stage 5), and its typed address for when the page can't open Raku
  (`@thunderbird.cafe/3n47l4ie3ksmy`, Mandala Blocks' own, since stage 5; Thunderbird Blocks' under `#else`); `Tile_SaveWorldTo(path)`. `Game.c`: `Tile_RollInit()`. Screens are swapped with the new one opened before
  the old one closes, so the mouse is never left without a screen holding it (found at stage 3: otherwise the game could
  ask for pointer lock in between and the next clicks go astray).
- `src/webclient/interop_web.js`: downloads, connections and saved worlds go through the page; the page can hand
  over the texture pack (`Module.tilePack`) and set the starting world before the game starts (`Module.tileBeforeStart`);
  the footsteps and block sounds come from the page (`Module.tileSounds`) instead of requests to `/static/sounds/`.
- `src/webclient/Tile_Web.c` (new): `Tile_LoadWorld(path)`, `Tile_SetStartWorld(path)` and `Tile_SetHostKeepsWorlds(0|1)` for the page;
  `Tile_RakuState()` and `Tile_OpenRaku()`, which ask the page (`Module.tileRaku`) whether to offer Raku and to open it;
  the music (`CC_TILE_MUSIC`): the game decides, the page plays (`Module.tileMusic`). Nothing before the player's first click
  or key; the first piece 20 to 40 s after it, then 2 to 7 minutes apart (`music-mindelay`, `music-maxdelay`); never the
  same piece twice in a row; a menu open or the tile left: the page fades the piece out where it is and back in on return.
  `Tile_MusicTestTimes` and `Tile_MusicSetChoice` are exported for the checks.
  Worlds as records (`CC_TILE_WORLDS`): `Tile_RequestPoster()` (the page asks for a poster when a world is saved) and
  `Tile_WorldSizeX/Y/Z()` (the world's size in blocks, sent with it).
- Round 8 (`CC_TILE_BLOCKS`, `Tile_Web.c`, started from `Game.c`): **our own blocks, added to every single-player world as it
  opens** (Soria Moria, a generated level, a world uploaded or handed in) unless the world already defines them or uses those
  ids for blocks of its own: 66 the light block (`Torch`; a sprite, terrain slot 96, each pack draws its own: Storybook a torch,
  Winter a lantern; walk-through; warm "lava" light, level 14, in Fancy lighting), 67 and 68 the portal pane (`Portal pane-NS`,
  `Portal pane-WE`: thin, 2 of 16; see-through; walk-through; faces slot 97, edges 98; a soft white glow, level 6; one entry in
  the inventory, the game's auto-rotate places the one that suits the way the player faces). Saving writes them into the
  world's own file, so they travel with it (Raku, copies, plain ClassiCube).
- Round 8 (`CC_TILE_PACKS`, `Menus.c`, `Tile_Web.c`, `interop_web.js`): the page writes the packs that ship in the tile into
  `texpacks/` (`Storybook.zip`, `Winter.zip`; Storybook also as `default.zip`, the base every pack is laid over); "Change
  texture pack" hides `default.zip` and shows names without ".zip"; a choice (or an uploaded pack) is passed to the page
  (`Module.tilePackChosen`); `Tile_SetPack(file)` lets the page switch the pack.
- Round 9 (`CC_TILE_PORTALS`, `Tile_Web.c`, started from `Game.c`; `Block.c`): **gateways.** Touching portal panes of one kind form
  a gateway (the rules: `portal_worlds.py`); the game lists them for the page (`Module.tilePortals.found`) when a world opens and when
  it's saved, tells the page when the player walks into one (`entered`, with whether the world has changed since it opened or was
  saved; only by moving into a pane, so a pane placed where the player stands sets nothing off), and puts the player one step out from a gateway on request (`Tile_SetArrival`: arriving through it, or staying), facing
  away, on a side with room (`arrived` says whether it could). `Tile_Note(text)` writes a line in the game's chat. **The pane follows
  what the player clicks** (`Tile_PaneRotate`, called from `AutoRotate_RotateBlock` in `Block.c`): an existing pane gives the same
  kind, a block's west or east side the west-east pane, its north or south side the north-south pane, a top or bottom the way the
  player faces (as before). **"Save and go"** (G7): `Tile_SaveWorld()` (`Tile_SaveOpenWorld` in `Menus.c`) saves the open world under
  its own name as Save level does, without its screen; the page answers the host's `save-world` with it. `Tile_Test…` exports
  are for the checks (`Tile_TestMenu`: whether the pause menu is open, and shut it).
- `src/Game.c` (`CC_TILE_WORLDS`): the poster frame: after the page asks, the next frame draws the 3D view without the
  held block or the picked block's outline, and the page copies the canvas before the menus are drawn over it.
- `src/Audio.c`, `src/Audio.h` (`CC_TILE_MUSIC`): ClassiCube's web build has no music (it needs a thread); the tile's music
  goes through `Tile_Web.c` instead. Defaults: Music volume 60, Sounds volume 100 (upstream's web build: both 0).
- `src/MenuOptions.c` (`CC_TILE_MUSIC`): **Music: Both / Folk / Ambient / Off** on Options > Misc options, under the two
  volume sliders (saved as `tile-music`).
- `src/Drawer2D.c`: the browser's own font by default (the pack has no bitmap font), scaled by the screen's density.
- `src/Menus.c`: "Quit game" becomes **About** (credits and licences, and "Play it bigger, with saving and downloads, in Raku."
  with **Open in Raku**; if the page can't open a new tab, the typed address instead; nothing inside Raku); a one-column pause menu in narrow, tall boxes;
  the save screen says "Saved for this visit only. Use Download to keep a copy." when the host doesn't keep worlds.
- `src/Screens.c`: no dead "Quit game" on the disconnect screen.
- `src/webclient/Window_Web.c` (`CC_TILE_INPUT`): when pointer lock is refused, the view turns only while the right button is
  held and dragged; a right click without dragging places on release. Where pointer lock is granted, as upstream.
- `src/TouchUI.c` (`CC_TILE_INPUT`): the touch "..." menu without Screenshot and Fullscreen; the walking pad 20 layout units
  above the hotbar (upstream 5).
- `src/Input.c` (`CC_TILE_INPUT`): a controller's triggers as in Minecraft, RT breaks and LT places (upstream the reverse;
  players can rebind under Controls > Gamepad/Controller).
- `src/Camera.c` (`CC_TILE_INPUT`): looking with a controller's stick 1.25 times upstream's speed (`TILE_PAD_LOOK`); the mouse unchanged.

## The art and the world (CC0)

- `python3 make_pack.py OUT_DIR [storybook|winter|mandala|dango-COLOUR] [--no-round8] [--no-anims]` writes a pack's `default.zip` (the blocks drawn by
  `make_terrain.py`; includes `touch.png`, the phone's walking pad). **Every colour and sprite of a pack is in
  `make_pack.py`'s `THEMES` table** (since round 8; Winter is Storybook with changes, `WINTER_CHANGES`), so a theme name
  changes the blocks too. `make_terrain.py` holds only the drawing (`python3 make_terrain.py OUT_DIR [theme]` writes just
  `terrain.png`). Round 8's own textures sit after ClassiCube's blocks: slot 96 the light block (Storybook a torch,
  Winter a lantern), 97 the portal pane's face, 98 its edge. `--no-round8` leaves those three out: Storybook then gives
  version 5's `default.zip` byte for byte (the zip keeps the published files' dates; other packs use one fixed date).
- `make_dango.py` holds Dango Blocks' pack (`make_pack.py OUT dango-mint`, or `-dango` (no pet), `-lavender`, `-peach`, `-sky`, `-butter`,
  `-rose`, `-ink`): one land for all, the special things in the colour, the furniture in slots 112 to 144, and the skewer lamp's
  movement. The other packs come out byte for byte as before.
- **Pack animations** (Dec 15; `claude/blocks-pack-animations-plan.md`): every pack also carries `animations.png` and
  `animations.txt`, ClassiCube's own texture-pack animation (the game copies frame after frame over a slot, 20 ticks a
  second, every block of that slot in step). Each theme's `anims` list in `THEMES` says which slots move, how many frames
  and how long each is held (`delay` = ticks after a frame is drawn, so delay 4 = 0.25 s): water 14 (16 frames, 0.25 s),
  the light 96 (Storybook's torch 8 x 0.15 s; Winter's lantern and Mandala's garden lamp 8 x 0.2 s), the pane's face 97
  (12 x 0.25 s; its edge 98 stays still), lava 30 (16 x 0.3 s), fire 38 (8 x 0.1 s). `make_anims.py` draws the frames from
  each slot's still picture: the first frame IS the still picture (the build stops if a pixel differs) and the loop
  joins up; water shimmers in place with no direction. The two files carry one fixed date, so packs rebuild byte for byte.
  **`--no-anims`** leaves them out: each pack is then byte for byte as published in Thunderbird Blocks version 9 and
  Mandala Blocks version 4 (`--no-round8` leaves them out too).
- `python3 check_anims.py PACK [PACK ...]` (a zip or a tile's `.zip.bin`) checks the animations by ClassiCube's rules
  (seven numbers a line, the slot in the 16 x 16 grid, frame size 16, at least two frames, every frame inside
  `animations.png`, no slot twice) and the plan's (the first frame equal to the still slot, the loop joining up, no frame
  more than 12 brightness points from the first). `--none` expects no animations (for `--no-anims` packs);
  `--prove PACK` breaks the pack 11 ways and shows each break is caught.
- `python3 look/anim_page.py PACKS_DIR OUT.html "round N"` writes the moving comparison page (one self-contained file; the
  packs side by side on the game's clock; pause, one tick, half and double speed). Round 1 was approved as built:
  `C:\thunderbird-cafe\docs\mockups\blocks-anim-r1.html`.
- **Stage 4 (Dec 16): the animated packs are in both tiles** (`tiles\thunderbird\static\packs\` and
  `tiles\mandala\static\packs\`, each `TBLOCKS1` + the zip from `make_pack.py OUT THEME`; every other file of both tiles
  unchanged). `python3 -I check_pack_anims.py TILE page/test-host.html OUT_PREFIX` checks them in the real game, either
  tile: a test world (still water on the left, a field of light blocks on the right) handed in by the test host; for each
  pack the water's and the light block's pixels differ between screenshots about a second apart (a third and a fourth a
  little later, so a loop that comes round exactly in the gap can't hide the flame) while the stone floor doesn't; no red line in
  the game's chat; Winter, Mandala and Storybook picked in turn in "Change texture pack" (pack-chosen each time); a
  player's own pack without animation files, uploaded with Upload, stays still (headless Chromium shows no file picker in a
  frame, so after clicking Upload the check writes the file and calls `Window_OnFileUploaded`, as the game's own upload
  handler does); Storybook again moves again; and, as a self-test, a broken pack's red line is seen. On version 9's still
  packs it fails (the water and the light block don't move). `check_round8.py` now expects version 9's three packs
  (Mandala, Storybook, Winter; Winter the third row).
- **The Mandala pack** (Mandala Blocks, stage 2; chosen after look round 1, Dec 8): `MANDALA_SET` (one small
  shared set of colours, so any block sits well beside any other) and `MANDALA_CHANGES` (Storybook with changes, as Winter):
  quiet painted ground, calm and low in contrast; the built blocks as cut paving and tilework (stone brick in slabs, sandstone's
  top in slabs and its side in soft bands, ceramic a jade diamond lattice, pillar fluted); water calm blue-teal with ripples
  turned every which way (it is Rivers' Waterfall too: block 80 uses slot 14); the torch a brass garden lamp, the pane pearl
  white with a gold edge; menus, the Builder and weather as Storybook's. `make_terrain.py`'s switches for it (`calm`,
  `grass_blades`, `dirt_specks`, `leaf_holes`, `crack`, `water_style`, `wool_style`, `built`) each default to the drawing as
  before, so Storybook and Winter come out byte for byte the same. Stage 3 puts it in the Mandala Blocks tile.
- `look\`: round 8's look-round tools (run in a Claude chat's sandbox): `r8_world.py` (a Soria Moria copy with the new
  blocks as block definitions, a test scene and the spawn moved), `r8_shots.py` (screenshots of test tiles in Fancy
  lighting), `r8_sheet.py` (the every-block sheet, Storybook beside Winter), `r8_scenes_sheet.py` (the scenes sheet).
  Mandala Blocks' stage 2 tools: `mb_palette_sheet.py` (the blocks each palette uses, Storybook beside Mandala),
  `mb_shots.py` and `mb_view_world.mjs` (rolled worlds in the version 7 tile in a chosen pack; views from the air, `spawn`,
  `foot`, `shore`, `fall`, and `at` a given column), `mb_scenes_sheet.py` (two packs side by side at real size).
- `python3 portal_worlds.py OUT_DIR` (round 9) writes the shared portal test worlds and `expected.json` (the gateways each must
  show, in order, and where a traveller arrives through each): the tile (`check_round9.py`) and Raku are checked against the same
  file. Its docstring holds the rules (which blocks are panes, which panes join, the order, the arrival).
- `python3 make_soria_moria.py OUT.cw` writes the Soria Moria world (`--yaw=247` makes the card's turned view).
- `python3 make_music.py OUT_DIR --round 2` writes the six pieces the tile ships (`folk-1.ogg` to `ambient-3.ogg`; Vorbis,
  about 80 kbit/s; every instrument synthesised in the script, no samples). `--round 1` writes the six 30-second sketches;
  `--wav` keeps WAV copies; `--only folk-2` renders one.
- `python3 make_sounds.py OUT_DIR` writes the 59 footsteps and block sounds ClassiCube's web build plays (`step_*`, `dig_*`).
  Round 9 (version 7): the placing and breaking sounds (`dig_*`) as the owner chose them on `sounds-r9\listen.html`
  (glass and cloth as before; wood, grass and gravel crisper; stone, sand and snow softer); footsteps unchanged.
  `--style a` gives version 6's sounds byte for byte.
- `music\listen.html`: a page to hear them all (double-click it; `music\round2\` the pieces in the tile, `music\round1\` the
  sketches and the sounds).
All of these give the same bytes every time.

## The tile folders

Each tile's folder is in `..\tiles\` and holds only that tile's files (appmosphe.re's Publish uploads the whole folder):
`..\tiles\thunderbird\` (Thunderbird Blocks, published) and `..\tiles\mandala\` (Mandala Blocks, not published yet).

Mandala Blocks (since stage 3; the card and icon since stage 5; the Builders since building together, version 3):

`python3 make_tile.py ../tiles/mandala --tile mandala --cc CLASSICUBE_DIR --game ClassiCube-roll --mandala-pack MANDALA_PACK_DIR --pack STORYBOOK_PACK_DIR --winter WINTER_PACK_DIR --generator ../mandala/mandala.js --page page-mandala --music MUSIC_DIR --sounds SOUNDS_DIR --card card-mandala/card.png --icon card-mandala/icon.png --builders BUILDERS_DIR`

(Version 3, Dec 10: built from version 2's packs, music and sounds, every file the same as version 2's except the game,
`tile-host.js`, the manifest (one more file) and the new `static/builders.bin`, the same six Builders as Thunderbird
Blocks' (MT5). The packs list in the page's `PACKS` fills the game's own scrolling "Change texture pack" list, so a
pack more needs a line there and its file, no new buttons (MT6).)

(`make_pack.py OUT mandala` makes the Mandala pack. No world file: the page rolls the starting mandala, Rivers, 8 points,
Desert stone, seed 4422, as the tile opens. `card-mandala\`: the card (1280 x 720, wrapped in `screenshot.svg`), the icon
(256 x 256, `icon.svg`) and `screenshot.png` (1200 x 630, the PNG card set after publishing with the Foundry's
`scripts/set-tile-screenshot.mjs`). All three are views of 4422 from above, taken in a sandbox-only build of the game with
its screens hidden and the view set (stage 5, chosen Dec 9: the card tilted 50 degrees like the start, the ring raised to
the middle; the icon the centre straight down); they are pictures, so a rebuild keeps these files rather than retaking
them. The JPEG inside each SVG comes from Pillow, so a rebuild elsewhere may give other bytes for the same picture.) `page-mandala\` is a copy of `page\` with the
changes marked "Mandala Blocks" in `tile-host.js` (its section 7, rolled worlds, and `togetherPage`; a change to the other
shared parts goes into both copies; building together's section 6 is shared, see below) and `index.html` loading `mandala-gen.js` first: `make_tile.py` makes that from `..\mandala\mandala.js`, the same
text with each "export " taken off, as a plain script (a tile's frame may refuse a module's request).

**Building together's page code, held once (Mandala Blocks' round, `claude/mandala-together-notes.md`, MT1).** Section 6
of each page (the local server, the room's events, the snapshot, the controls, arriving apart, the gateway trip) lives in
`together.js`. Each page is kept as `page*\tile-host.src.js` with one marker line where section 6 goes, and
`python3 -I stitch_pages.py` writes `page*\tile-host.js` from them (byte for byte; `--check` says whether they're in
step: run it before committing). **Edit `together.js` or `tile-host.src.js`, never `tile-host.js`.** `make_tile.py`,
the test pages and the checks use `tile-host.js` as before. Every blocks tile from now on builds together: a new one gets
the marker and a line in `PAGES`. A page may offer `togetherPage` (Mandala's: `recipe()`, `entering()`, `left(recipe)`);
without one (Thunderbird Blocks) section 6 works as in version 8. When the split was made (Dec 10), Thunderbird's
stitched page was byte for byte version 8's `tiles/thunderbird/tile-host.js`; since then `page\tile-host.js` carries this
round's shared additions (spreading arrivals, the lead note, the recipe in `start` and `here`) for Thunderbird Blocks'
version 9, and `tiles/thunderbird/` stays version 8 until then.

Thunderbird Blocks:

`python3 make_tile.py OUT_DIR --cc CLASSICUBE_DIR --pack STORYBOOK_PACK_DIR --winter WINTER_PACK_DIR --world soria-moria.cw --page page --music MUSIC_DIR --sounds SOUNDS_DIR --card card/card.png --icon card/icon.png --builders BUILDERS_DIR`

(Version 8, building together's stage 2: `--builders` takes `make_pack.py BUILDERS_DIR --builders`' six PNGs, shipped
together as `static/builders.bin` in the sounds file's shape. Rebuilt Dec 9 from version 7's own packs, world, music and
sounds: every file the same as `tiles/thunderbird/` except the game, `tile-host.js`, `index.html` (the touch fix), the
new `static/builders.bin` and the manifest (one more file); the card and icon SVGs are copied from `tiles/thunderbird/`.)

(Since round 8 the packs ship as `static/packs/storybook.zip.bin` and `static/packs/winter.zip.bin`, from `make_pack.py OUT storybook`
and `make_pack.py OUT winter`; `static/default.zip.bin` is gone.)

(Round 7 kept the published `static/default.zip.bin`, `screenshot.svg` and `icon.svg`: a rebuild gave other bytes with
the same contents, zip dates and the JPEG encoder. Since round 8 the pack's zip rebuilds byte for byte.)

It copies the page and the game, puts the 8-byte label `TBLOCKS1` in front of the binary files (the game, the pack, the
world, each music file as `static/music/<id>.ogg.bin`, and the sounds together as `static/sounds.bin`) (so a PDS
sniffing uploads doesn't take them for wasm, zip or gzip; the page strips it), wraps the card and icon in SVG
(appmosphe.re's Publish fails on PNG files), and writes `manifest.json`.

`card/card.png` and `card/icon.png` are the plain pictures, for the other route: publish, then set a PNG card with
the Foundry's `scripts/set-tile-screenshot.mjs`.

## Checks

- `check_blocks.py TILE robin-csp.txt page/test-host.html OUT` (Robin's required policy, files labelled
  octet-stream, size limits, four box shapes, About, and a test host's `#offline`, `#gift`, `#worlds`, `#net`, `#raku`;
  the phone's "..." menu and pad; Open in Raku with and without pop-ups, and hidden in Raku; drag to look, in a
  walled test world made by `walls_world.py`; a simulated controller: LT places, RT breaks, the right stick's speed;
  round 7: nothing before the first click, then all 59 sounds ready and footsteps while walking, a piece starting and
  playing on, the fade out on the menu and back in from the same spot, Options > Misc options > Music cycled to Off,
  Folk only and never the same piece twice, a switch to Ambient; round 7, stage 3: `#worlds`' saved world carries its size
  and a JPEG poster of the view (not the save screen, no hotbar or held block), and a world the host hands in
  (`world-load`) opens and, saved again, keeps its name and sends its size).
- `check_about_mandala.py TILE OUT` (Mandala Blocks, stage 5): About offers Raku on the tile's own page and Open in Raku
  opens Mandala Blocks' own link (`3n47l4ie3ksmy`); framed without pop-ups, the typed address (three lines) and Back;
  inside Raku (a name under tiles.lexicographer.space), no Raku line. Proved to fail on the tile as first published
  (no address: 2 of 7).
- `check_chains.py OUT [GIFT.cw]` with `loaders/servers.mjs` running (run it from a folder whose `node_modules` has
  `express`, `@dasl/tile-server` 4.4.0 and `@dasl/tile-loader`, with `LOADER_REPLICA` = maze-tiles'
  `test/browser/loader-replica.mjs` and `HOST_DIR` = a folder with `page.html` and the two esbuild bundles of `host-src.js`): Robin's current loader (tile-loader 5.1.0,
  tile-server 4.4.0) and Raku's loading server (its `public\` files, tile-loader 2.0.0 as Raku frames tiles);
  pointer lock, fullscreen, keyboard, arrows, drag to look; music and the 59 sounds after the first click; loading a world
  from a file; Download; Open in Raku; with `worlds=1` on the host page (it answers the hello with `worlds: true`), a
  saved world's size and poster reach the host through each loader. The two host bundles: esbuild `host-src.js` once with `@dasl/tile-loader` 5.1.0
  (`host-a.js`) and once with 2.0.0 (`host-b.js`); both are on npm.
  Raku's loading server's files are `C:\thunderbird-cafe\tiles-loading-server\public\` (not Raku's own `public\`).
- `check_round8.py TILE page/test-host.html OUT` (round 8: first-visit Fancy lighting; both packs in `texpacks/`; the pack
  list (Storybook and Winter only); picking Winter (white land, `pack-chosen`, kept as `defaulttexpack`, remembered on the same
  origin); a saved world carries ids 66 to 68 with their names, textures, shapes and brightness, and `world-saved` its pack;
  the welcome's `pack`, a world's own pack winning over it, `world-load` with a pack; a world that already carries the blocks,
  one using id 66 for its own block, and a generated level).
- `check_round9.py TILE page/test-host.html WORLDS_DIR OUT` (round 9; `WORLDS_DIR` from `portal_worlds.py`): every test world's
  gateways as expected; arriving through each one (or the start point and its note); no trip on arriving; walking in with the keys
  sends `gateway-entered` (again after walking out and in); `changed` after a block is placed, cleared by a save; `world-saved`
  carries the gateways; `step-out`; a host's `note` in the chat; with another host, the Raku note once and nothing sent; the welcome's
  world with `arrive`; placing panes (open ground in four directions, a pillar's side, an existing pane) and one pane in the inventory;
  Fancy lighting for returning players (an `options.txt` with no lighting line gets `gfx-lightingmode=Fancy`, the rest kept;
  a player's own choice, in any letter case, kept).
- Mandala Blocks, stage 3: `check_roll.py TILE page/test-host.html ../mandala/test/expected-v1.json OUT` (the tile's files and
  Robin's limits; the page's generator gives every recorded version 1 world byte for byte; the start; Walk in to spot B; the
  pause menu's "New world..."; the choices by click, right click and the arrow keys; Points; Roll; the typed seed; Back to the
  world as it was, and from the start to the start; world-saved's recipe, also after building; a host's world closing the
  screens and having no recipe; a host's world in the welcome with no start; the roll times; round 2: grabbing by mouse,
  touch (touches made in the page, so which finger lifts is exact) and a simulated controller, the slow turn coming back,
  the zoom's limits, a roll keeping the view, "View from above" and back; since building together's round, stage 2: a
  gentle push on the right stick turns about 45 degrees a second, version 2's about 72). `check_chains_roll.py OUT [a|b]`
  with `loaders/servers.mjs` running on the Mandala Blocks tile (as for `check_chains.py`): through each loader, the hello,
  the generator in the tile's frame, 4422 byte for byte, the start, a roll, world-saved's recipe.
- `phone-check.html` (Mandala Blocks, for the phones, MB9 and MB10): rolls the 36 recorded worlds and 4422 with
  `../tiles/mandala/mandala-gen.js`, checks each file's length and checksum against Node's (written into the page) and
  times each roll. Serve the repo's folder over the home network and open `build/phone-check.html` on the phone.
- `check_touch_scroll.py TILE_FOLDER [TILE_FOLDER ...]` (both tiles, since Mandala Blocks stage 4): a phone-sized Chromium
  (390 x 844, touch) opens a tall page framing the tile, as a blog post does, and swipes on the game with real touches
  (up, down, sideways, a two-finger pinch): the page neither scrolls nor zooms, the game still turns, and a swipe on the
  page's own words still scrolls it. The fix is in each page's CSS (`touch-action: none` on html, body and the canvas,
  `overscroll-behavior: none` on html and body), because ClassiCube's touch listeners are on the window and phones
  treat them as passive. Mandala Blocks also (building together's round, stage 2, MT7): **the tap after a pinch**, in an
  Android phone's browser (touch mode) with touches made in the page: a pinch, both up, a tap; and a pinch, one up, the
  tile losing focus, the other up, a tap: the view neither turns nor tilts and is let go (version 2's game failed the
  second: it turned and tilted to a limit and stayed held). **`build/page/index.html` has the fix but the published Thunderbird Blocks (`tiles/thunderbird/`,
  version 7) doesn't yet:** a rebuild from these sources gives version 7 byte for byte except `index.html`, until
  Thunderbird Blocks is republished with it (version 8).
- `check_long_press.py TILE_FOLDER [TILE_FOLDER ...]` (Mandala Blocks version 3, Dec 11; himmel's report: on iOS a tap
  and hold brought up the copy/paste bubble and selected the whole tile): the page's CSS makes html, body and the canvas
  unselectable with no callout (`user-select: none`, `-webkit-touch-callout: none`), and leaves `input` and `textarea`
  selectable (the game's phone keyboard box), checked phone-sized and in a desktop window; version 2's page fails it.
  iOS itself can't run here: the iPhone, or himmel, confirms. **`build/page-mandala/index.html` has the fix;
  `build/page/index.html` (Thunderbird Blocks) doesn't yet: its version 9.**
- **Building together (version 8, stages 1 and 2):** `check_together.py TILE OUT [--overlay DIR] [--delays 0,50,100,200]
  [--worlds WORLDS_DIR] [--parts 1,2,3,spread,lead,recipe,cap] [--cap-delays 0,100] [--break NAME]`: copies of the tile in the test room (below).
  **Mandala Blocks' round, stage 2 (Mandala Blocks only; the check tells the tiles apart by `mandala-gen.js`):** `mandala`
  (MT2, MT3: the pause menu's buttons clicked where they are drawn in the test room's 640 x 360 copies: Build together
  under the New world row opens its screen; alone in a room New world and View from above open; in a session New world
  rests in both copies, a click on it does nothing and the page refuses it too, View from above still opens for that
  player alone while the other builds on, Escape back where he stood; the touch "..." screen's button; New world back
  after leaving); `recipe` runs with Mandala's own `togetherPage` instead of the stand-in (the starting world walked into,
  its recipe in `start`, to a joiner from the start screen and a late arrival, in `world-saved` from the session, kept by
  a player leaving and in his save afterwards). Breakage `no-blocked` (the page never says New world rests). Part 1
  builds at height 90, or just under the top of a lower world (Mandala's are 64 high), and the order's answer must be a
  real block. The test room's frames refuse pointer lock, so that message from a real click isn't counted as an error.
  **Mandala Blocks' round, stage 1 (MT7, MT4; any tile whose game builds together):** `spread` (three through a gateway:
  the leader one step out where the game put him, every two at least about 1.5 blocks apart, nobody in the glass or on the
  far side, all facing away; on version 8's page Robin and Ada stood 0.01 apart and Sam inside the glass), `lead` ("You
  lead the session now" / "Robin leads the session now" when the starter leaves, "Sam leads the session again" and "You
  came back to one-door and lead the session again" when he rejoins, nothing on joins or others leaving), `recipe` (a
  stand-in `togetherPage`: the recipe in `start`, in every copy, to a late arrival through `here`, back to the page in
  `left`, gone after a gateway trip); breakages `no-spread`, `no-lead`, `no-recipe`. Part 2's trip now expects Robin a
  little apart from Sam.
  **Stage 2's part (`2`, three copies, needs `--worlds`):** the pause menu's button ("Build together...", then "Join Sam...",
  "Building together..."; none outside a room); the Build together screen (the six Builders' pictures, each different; a click
  picks one; Start); builder-picked to the host; no "Server software" line, "You started building together in one-door"; the
  others' top-right lines ("Sam is building in one-door", "Esc > Join Sam") and a yellow line once; the Join screen (Save and
  join / Join without saving / Cancel when your own world changed; the next free Builder picked, the others' names under
  theirs); Save and join through the host's save-quietly; "You joined Sam in one-door"; **arriving at least about four
  blocks from Sam, facing him, a third not where the second stands (BT19)**; names over heads white (signed in) and grey
  (typed), each player's Builder (`tbuilder-N`, the skins answered from the tile's own files), chat lines with coloured names;
  "Ada joined"; the session screen (Remove only for the owner); Change Builder seen by the others; Remove (the removed player
  told, the others told, can't join again, a tampered copy's blocks and joins ignored by every copy); the gateway trip (a
  non-owner meets the closed door, nothing sent; the owner's gateway-entered with session: true; everyone's warning in the
  middle and a yellow line; the trip about 5 s later; each copy fetching the world from its own host; everyone one step out
  of the matching gateway; building on there); Leave session (alone in the session's world as it stood; "Robin left"); a
  host's world-load ignored in a session. **The cap (`cap`, seven copies):** six join, the seventh sees "This session is full
  (6 building)" with Join greyed, a join sent anyway is ignored by every copy, movement every 400 ms with six (about 2.5 a
  second each), nothing refused. Stage 2's breakages, each caught: no-apart, no-colour, no-remove, no-trip-wait,
  no-closed-door, no-skin, no-status, no-cap, no-step.
  **Stage 3's part (`3`, two copies, needs `--worlds`):** Sam's world opened with its address; session-state told to each
  host (out, in, out again after Leave); the session carries the world's address; Sam's save in the session (the page's
  `__blocksTogether.save()`, standing in for Save level) names the session's world in `world-saved`; the host's
  `world-recorded` in place tells everyone ("Sam saved Storybook Cove" in Robin's game, "You saved Storybook Cove" in Sam's)
  and each copy's `session-saved` goes to its own host; Robin's credited copy (not in place) tells nobody; `save-world` in a
  session saves the session's world (no `world-save-failed`). Stage 3's breakages, each caught: no-saved, no-save-uri,
  no-state.
  **Stage 1's part (`1`), one full run per delay:** two copies
  load and play alone; Sam starts a session (the game switched to the page's server, the same world, the world's colours and
  edge kept); Robin joins and gets the world in pieces from one copy (the torch and one pane in his inventory: the block
  definitions came from the server); blocks both ways, breaking, the same block changed by both at once (both games and both
  servers settle on the order's answer); a guest's round trip two hops longer than the host's; Sam's Builder moving in
  Robin's game; movement thinned to about 5 a second; chat both ways in the order; 1500 blocks at once; a third copy hears
  of the session, joins late while Sam keeps building, and gets the world with everything built meanwhile, from one copy,
  the pieces within half the room's budget; every message under 16 KB and nothing refused; leaving (back to playing alone
  in the session's world as it stood; the Builder gone from the others' games); a copy leaving the room. With
  `--worlds` (from `portal_worlds.py`): a world without our blocks gets the torch and both panes, Soria Moria's colours are
  read, a world file read and written back byte for byte, SHA-256. `--break` runs it on deliberately broken code (eight
  breakages, each caught: the newcomer's events, the order, the block definitions, every offer sending, the pieces' pace,
  movement's pace, our blocks, the test room's delay knob). The version 7 checks (`check_blocks.py`, `check_round8.py`,
  `check_round9.py`) pass on the new game: playing alone is unchanged.
- `serve_room.py TILE_DIR [OVERLAY_DIR] [--port 8095] [--worlds WORLDS_DIR]` with `page/test-room.html`: **the test room**, standing in for a Raku
  room (never in a tile folder). It serves the tile and the room page on one origin (the room's buttons press the tile's
  stage 1 hook, `window.__blocksTogether`), relays the rooms' `live` envelope in one order with the L6 limits (16 KB, 10 a
  second per copy with bursts of 30, the room's 60 a second and 128 KB a second; refusals told to the sender), answers each
  copy's hello with a welcome naming the player (Sam, Robin, Ada, ...), and has a delay knob (`?delay=100`: copy 1 plays the
  room's host, the others are a hop away each way). `?copies=2` to start with (up to 8); "Add a copy" for a late arrival;
  "Leave the room" for someone leaving. Stage 2: the welcome says `host: 'raku'`, `signedIn` (false for the copies in
  `?typed=`, by number from 1; Ada, the third, by default) and the Builder each copy picked last; it answers
  `save-quietly` (`window.roomSaveOk`), the owner's `gateway-entered` in a session (`session-trip` to `window.roomTrip`) and
  `world-fetch` (`window.roomWorlds`: an address to a file in `--worlds`, served at `/room-worlds/`); `roomBlocks` logs what
  the copies sent up. Stage 3: the welcome says `worlds: true` (as Raku's), and `world-saved` is answered with
  `world-recorded` from `window.roomRecorded` (`{ uri, title, inPlace }`; null: no answer). The game's own buttons (the pause menu, Esc) start, join and leave now; the room's buttons still
  press the stage 1 hook. Try it: directly in `C:\thunderbird-cafe\thunderbird-blocks`, `py build\serve_room.py
  tiles\thunderbird tile-test-together`, then http://127.0.0.1:8095/test-room.html?copies=2 (`tile-test-together\` holds the
  four changed files, not committed).
- `page/test-host.html?tile=http://…/#worlds`: a host to try by hand (`#raku` sends a welcome saying `host: 'raku'`;
  `?allow=…` sets what the frame allows; `?world=…` names the world `#gift` hands over; round 8: `?pack=winter` puts a remembered
  pack in the welcome, `?worldpack=…` names #gift's world's pack, `sendWorld(name, bytes, pack)` from the console; round 9: `#portals`
  (as `#gift` with `host: 'raku'`), `?uri=…`, `?arrive=…` (JSON), `sendWorld(name, bytes, pack, { uri, arrive })`, `send(kind, fields)`,
  and `portalLog`; put `tile=` last).

Messages to a host (draft, the shared layer): see the top of `page/tile-host.js`.

## Dango Blocks (stage 3)
- `page-dango/`: `index.html`, `tile-host.src.js` (edit this one) and `tile-host.js` (stitched). The pet's messages are written
  down at the top of `tile-host.src.js`. **`test-raku.html` stands in for Raku** until its side is built: in the repo's top folder
  `py -m http.server 8095 --bind 127.0.0.1`, then http://127.0.0.1:8095/build/page-dango/test-raku.html. It reads the two
  test pets live from their public records; `test-pets.js` beside it (not in the repo: the pictures are Atmochi's) is a kept
  copy for when they can't be reached.
- The packs: `make_pack.py OUT/dango-<colour> dango-<colour>` for the eight. The tunes: `claude/dango-pack-tools/dango_music.py`
  in the project; the approved renders are in `tiles/dango/static/music/`, which `--music` also accepts.
- `python3 make_tile.py ../tiles/dango --tile dango --game ClassiCube-dango --cc CC --pack STORYBOOK --winter WINTER
  --mandala-pack MANDALA --dango-packs DIR --generator ../dango/dango.js --page page-dango --music ../tiles/dango/static/music
  --sounds SOUNDS --builders BUILDERS --card card-dango/card.png --icon card-dango/icon.png` (copy the tunes elsewhere first:
  the output folder is emptied).
- `card-dango\` (stage 4, chosen Dec 26): the card (1280 x 720, wrapped in `screenshot.svg`) and `screenshot.png` (1200 x 630, the
  PNG card set after publishing with the Foundry's `scripts/set-tile-screenshot.mjs`), the fixed Meadow (seed 64) from the path,
  photographed in the shipped game with its interface hidden (F1); the icon (256 x 256), the skewer lamp. All our own drawings:
  no Atmochi pet is shown. Pictures, so a rebuild keeps them; the JPEG inside each SVG may come out in other bytes elsewhere.
- Raku's side (stage 4): `src\companion.js` in pyxorium/raku; it knows this tile by `/dango-gen.js` and the publishing account, so
  that file must keep its name.
- `check_dango.py ../tiles/dango ../dango/test/expected-v1.json OUT [part ...]`; `prove_dango.py` breaks the tile and shows it is
  caught. Also run on it: `check_together.py`, `check_touch_scroll.py`, `check_long_press.py`, `check_chains_roll.py OUT a dango`.
