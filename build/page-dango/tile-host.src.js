// Dango Blocks (stage 3): the page side of ClassiCube's connection points. A copy of Mandala Blocks' page
// (build/page-mandala/tile-host.src.js); what is Dango's own is marked "Dango Blocks": the worlds come from dango-gen.js
// (dango/dango.js), the game is built with CC_TILE_DANGO (the glide, the furniture in the block list, three tunes) and
// CC_TILE_PET (the pet and the framed picture, Tile_Pet.c), the pack follows the world's colour, and a signed-in player's
// Atmochi pet, handed over by the host, rolls their own home and walks beside them. Loaded before ClassiCube.js. With no
// host answering, or no pet, the game starts on the fixed Meadow with the tea room, seen from above.
// Building together: section 6 is build/together.js, stitched in by build/stitch_pages.py (edit together.js or this
// file, page-dango/tile-host.src.js, never tile-host.js).
//
// Dango Blocks: the pet's messages (DG82; tried on page-dango/test-raku.html, which stands in for Raku until stage 4):
//   host -> tile  welcome gains  pet?: { name, color, hatchedAt, sheet: { bytes, columns, rows, frameWidth, frameHeight,
//                                animationSpeed }, room: { slots: [{ place, item, variant }] }, picture?: { bytes } }
//                              (the signed-in player's own pet, from dev.arigonzalez.atmochi.pet/self and .room/self:
//                              color, hatchedAt, spriteSheet as recorded; sheet.bytes: the PNG itself; room.slots: each
//                              slot's place with the item and variant its `owned` id has in the pet's inventory;
//                              picture: the picture of the room in the player's published Atmochi tile, any image type.
//                              No pet, or signed out: left out)
//                                petOn?: false     (the player turned the pet off last time: the host remembers it)
//                                world.home?: true (the world is the player's saved home, DG18: it opens from above, and
//                              Walk in ends where the file says they stood; without it a world opens on the ground)
//                                world.picture?: { bytes } (the framed picture for THAT world: its owner's room, DG30;
//                              left out, our own dango picture hangs there. For the player's own home, pet.picture is used)
//                              With a pet and no world, the tile rolls the pet's home itself (DG9, DG19).
//   host -> tile  world-load gains  home?, picture?   (as in the welcome's world)
//   tile -> host  pet-switched  { on }     (the player used "Pet: on / off"; the host may remember it)
//   tile -> host  world-saved gains home?: true   (the world is the pet's home, rolled here or handed over as one: the
//                              host can mark the record, DG18). recipe: { generator: 'dango', version: 1, seed,
//                              choices: { land, colour } }; pack: 'dango-<colour>' for a world in its own colour (DG42)
//
// Host messages: the shared layer (CC6), so the name is neutral ("blocks"), not branded.
// DRAFT, not a standard yet; to line up later with the Game Host Kit or a Tiles Protocols module.
// They travel the way the tile loaders pass messages between a tile and its host (as Raku's ways,
// sprite games and renderers do): { action: 'tiles-protocol-up-blocks-payload', payload } going up,
// { action: 'tiles-protocol-down-blocks-payload', payload } coming down. payload.kind says which:
//
//   tile -> host  hello        { v: 1 }
//   host -> tile  welcome      { host?, username?, signedIn?, builder?, server?: { mppass, ip, port },
//                                world?: { name, bytes, pack?, uri?, arrive?, own? }, worlds?: true, pack? }
//                              (host: who the host is, e.g. 'raku'; the tile then leaves out "Open in Raku";
//                              pack: the pack the player chose last time, a pack's id (PACKS below), remembered by the host
//                              because a tile's own storage may not last (in Raku it starts empty on every load);
//                              world.pack: the pack that world names, which wins over the remembered one;
//                              world.uri: the world's address, if the host keeps it as a record (round 9);
//                              world.arrive: the gateway a traveller arrives through, see "Gateways" below;
//                              building together (stage 2, BT22): signedIn: true when username is a signed-in handle's
//                              first part (shown white; a typed name is grey); builder: the Builder (1 to 6) this
//                              player picked last, remembered by the host per browser; world.own: true when the
//                              world is the player's own record (Save and join saves it in place))
//   tile -> host  net-open     { id, url }          (only after a welcome with server)
//   tile -> host  net-send     { id, bytes }
//   tile -> host  net-close    { id }
//   host -> tile  net-opened   { id }
//   host -> tile  net-data     { id, bytes }
//   host -> tile  net-closed   { id }
//   tile -> host  world-saved  { name, bytes, size: { x, y, z }, poster?: { bytes, type, width, height }, pack?,
//                                gateways, recipe? }
//                              (only after a welcome with worlds: true; bytes: the .cw file as the game wrote it;
//                              size: the world in blocks, x and z across, y up; poster: a JPEG of the view when it
//                              was saved, without the menus or the held block, at most POSTER_MAX pixels a side;
//                              left out if the game drew no frame in time, e.g. the tile had lost focus;
//                              recipe (rolled worlds, MB5, MB12): where a world the tile rolled came from,
//                              { generator: 'dango', version: 1, seed, choices: { land, colour } },
//                              kept after the player builds on it (S3-6); left out for a world the host handed in,
//                              whose record keeps its own, and for any world the player loaded or generated; in a
//                              session, the session's: the starter's recipe when its world was rolled, MT4)
//   host -> tile  world-load   { name, bytes, pack?, uri?, arrive?, own? } (any time after welcome; the game loads it, and
//                              saving it again later offers the same name; pack: the pack the world names, switched
//                              to first; uri and arrive as in the welcome's world)
//   tile -> host  pack-chosen  { pack }             (after any welcome: the player picked a pack in "Change texture
//                              pack"; pack: a pack's id (PACKS below), or null for a pack of their own (its name isn't
//                              sent). world-saved's pack: the pack in use when the world was saved, left out for a
//                              pack of the player's own; gateways: the world's gateways as saved, see below)
//
// Gateways (round 9). A gateway is a group of touching portal panes of one kind; box: { min: [x, y, z], max: [x, y, z] }
// (block coordinates, both ends included); axis: 'ns' (panes spanning north-south: the way through runs west-east)
// or 'we'. The tile finds them; the host names them (gate-1, ...) and decides where they lead. The rules (which
// blocks are panes, which panes join, the order, where a traveller arrives) are in build/portal_worlds.py.
//   tile -> host  gateways         { list: [{ box, axis }] }   (after a world opens, in the shared order, at most 64)
//   tile -> host  gateway-entered  { box, axis, at: [x, y, z], facing, yaw, changed, uri? }
//                              (only with a host that said host: 'raku'; at: the pane block walked into; facing:
//                              'north', 'east', 'south' or 'west'; changed: blocks placed or broken since the world
//                              opened or was last saved; uri: the world's address as the host gave it, if any.
//                              Arriving never sends it: only walking into a gateway's panes does)
//   host -> tile  note             { text }        (one line in the game's chat, e.g. "This doesn't lead anywhere yet.")
//   host -> tile  step-out         { box, axis? }  (put the player one step out from that gateway in the world open
//                              now, facing away: "Stay")
//   host -> tile  save-world       { }             ("Save and go", G7: the game saves the world it has open under its own
//                              name, as Save level does; world-saved follows as for any save, or world-save-failed)
//   tile -> host  world-save-failed { }
//   tile -> host  arrived          { placed }      (after an arrive or a step-out: false when the gateway was gone or
//                              had no room on either side; the player is then left where they were: after a trip,
//                              the start point)
// arrive (in the welcome's world and in world-load): { box, axis? }; the traveller stands one block out from that
// gateway on a side with room (the side nearer the start point if both), facing away; none: the start point.
// With no host, or a host that isn't Raku, walking into a gateway shows "Gateways lead to other worlds in Raku."
// (once per visit).
//
// Building together, stage 2 (the tile's side; Raku answers these in stage 3):
//   tile -> host  builder-picked   { builder }      (1 to 6: the player picked a Builder; the host may remember it)
//   tile -> host  save-quietly     { }              (Save and join: save the open world in place, without a sheet, as
//                              Save and go does; the host may send save-world for it)
//   host -> tile  saved-quietly    { ok }           (the answer; ok false: it couldn't, and the player stays alone)
//   tile -> host  gateway-entered  gains session: true when the session's owner walks into a gateway (BT10); the
//                              host then answers session-trip, or a note as for any trip (its own Save and go first)
//   host -> tile  session-trip     { uri, name, arrive? }  (where the session goes: a world record's address, its title,
//                              the gateway arrived through; the tile then gives everyone 5 seconds' warning)
//   tile -> host  world-fetch      { uri }          (each copy asks its own host for the session's next world, BT2)
//   host -> tile  world-fetched    { uri, name, bytes, pack?, note? } / world-fetch-failed { uri }
//                              (note: one yellow line to show on arriving, e.g. "You can build here, but only Robin
//                              can save this world.")
// A host's world-load during a session is ignored (BT25): only the owner's gateway trip changes the session's world.
// Stage 3 (Raku and rooms, BT26 and BT27):
//   tile -> host  world-saved      gains uri: the address of the world saved (in a session, the session's world; else
//                              the open world's, as the host gave it), so a host can tell whose world it is
//   host -> tile  world-recorded   { uri, title, inPlace }  (the host wrote the world just saved to a record: inPlace when
//                              it updated the record the world came from. In a session, a save in place of the session's
//                              own world is told to everyone: the event { t: 'saved', w, uri, title }; alone, the record
//                              becomes the open world's address, so a session started from it carries it)
//   tile -> host  session-saved    { uri, title, who, signed }  (someone in the room saved the session's world in place:
//                              the host may show a link to it)
//   tile -> host  session-state    { in }   (this copy went into a session or came out of one: a host greys what a
//                              session ignores, e.g. opening another world)

// Music and sounds (round 7) ship in the tile and never touch the host: see "5. Music and sounds" below.
//
// Building together (version 3, as Thunderbird Blocks' version 8): in a Raku room that shares the tile live, the copies
// build in one world. The tile speaks the rooms' `live` envelope ('tiles-protocol-up-live-payload' / '…-down-live-payload',
// live-talk.js's wire) beside these messages; its game connects to a small server inside this page. See "6. Building
// together" below.
//
// The tile's three binary files carry an 8-byte label in front ("TBLOCKS1"), so a PDS that
// sniffs uploads doesn't take them for wasm, zip or gzip; the page strips it before use.
(function () {
  'use strict';
  var UP = 'tiles-protocol-up-blocks-payload';
  var DOWN = 'tiles-protocol-down-blocks-payload';
  var WELCOME_WAIT_MS = 600;   // how long to wait for a host before starting offline
  var DEFAULT_NAME = 'Builder';
  var LABEL = 'TBLOCKS1';
  var FILES = {
    wasm:  'static/ClassiCube.wasm.bin'
  };
  // Dango Blocks: the Meadow everyone without a pet starts in (DG65), rolled when the tile opens (no world file ships)
  var START_RECIPE = window.DangoGen.START_RECIPE;
  // The packs that ship in the tile, in "Change texture pack" by their file names (shown without ".zip"). The first is
  // also the base every pack is laid over. Dango comes in eight colours, a pack each (DG29): a world names its own, so a
  // visitor sees its owner's colour (DG42).
  var PACKS = ['dango', 'lavender', 'mint', 'peach', 'sky', 'butter', 'rose', 'ink'].map(function (c) {
    var name = c === 'dango' ? 'Dango' : 'Dango ' + c.charAt(0).toUpperCase() + c.slice(1);
    return { id: 'dango-' + c, file: name + '.zip', path: 'static/packs/dango-' + c + '.zip.bin' };
  }).concat([
    { id: 'storybook', file: 'Storybook.zip', path: 'static/packs/storybook.zip.bin' },
    { id: 'winter',    file: 'Winter.zip',    path: 'static/packs/winter.zip.bin' },
    { id: 'mandala',   file: 'Mandala.zip',   path: 'static/packs/mandala.zip.bin' }
  ]);
  function packById(id)     { for (var i = 0; i < PACKS.length; i++) if (PACKS[i].id === id) return PACKS[i]; return null; }
  function packByFile(file) {
    for (var i = 0; i < PACKS.length; i++) if (PACKS[i].file.toLowerCase() === String(file || '').toLowerCase()) return PACKS[i];
    return null;
  }
  var currentPack = PACKS[0].id;   // the pack in use: an id above, or null for a pack of the player's own
  // Music (DG49): three tunes, a kind each, as the game counts them (1, 2, 4: Tile_Web.c). Fetched only when the game asks
  // for that piece (never before the player's first click or key).
  var MUSIC = { 1: ['static/music/little-hops.ogg.bin'], 2: ['static/music/lullaby.ogg.bin'], 4: ['static/music/tea-room.ogg.bin'] };
  // The footsteps and block sounds: one labelled file holding them all (see make_tile.py), read after the first click.
  var SOUNDS_FILE = 'static/sounds.bin';
  // building together (stage 2, BT12): the six Builders' skins, one labelled file in the same shape as the sounds
  var BUILDERS_FILE = 'static/builders.bin';
  var FADE_S = 2;              // fading out on pause, and back in
  // The arrow keys look around: tile hosts refuse pointer lock, so the game turns the view only while the right
  // button is held and dragged (the patch, Window_Web.c); the arrows turn too.
  // Round 8: Fancy lighting, so the torch, the lantern and the portal pane light what's around them.
  var DEFAULT_OPTIONS = 'viewdist=400\ngui-showfps=False\ngfx-lightingmode=Fancy\n' +
    'key-LookUp=Up\nkey-LookDown=Down\nkey-LookLeft=Left\nkey-LookRight=Right\n';

  // Play in Raku (About screen): the tile's own address, opened in Raku in a new tab. Not offered inside Raku:
  // its loading server puts each tile on a name under tiles.lexicographer.space (or tile1 to tile5 under
  // tiles.thunderbird.cafe, the older entry point), and later Raku's welcome will say host: 'raku'.
  // Dango Blocks: no address until it is published (stage 5), so About doesn't offer Raku yet
  var TILE_URI = null;
  var RAKU_LINK = TILE_URI ? 'https://raku.lexicographer.space/#t=' + encodeURIComponent(TILE_URI) + '&a=0' : null;
  var RAKU_TILE_HOSTS = /\.tiles\.(lexicographer\.space|thunderbird\.cafe)$/i;

  var NOTE_NO_HOST = 'Gateways lead to other worlds in Raku.';
  var NOTE_CLOSED = 'The gateway was closed; you arrive at the start.';
  var NOTE_MAX = 120;
  var NOTE_COLOUR = '&e';      // yellow            // a chat line holds 128 characters

  var host = window.parent !== window ? window.parent : null;
  var welcome = null;          // the host's welcome, if any
  var started = false;
  var running = false;         // true once the game's main loop has settled
  var pendingWorld = null;     // a world-load that arrived before the game was ready
  var worldUri = null;         // the open world's address, as the host gave it (round 9)
  var worldOwn = false;        // the open world is the player's own record (the host says; Save and join, stage 2)

  function post(kind, fields) {
    if (!host) return;
    var payload = { kind: kind };
    for (var k in fields) payload[k] = fields[k];
    try { host.postMessage({ action: UP, payload: payload }, '*'); } catch (e) { }
  }
  function copyBytes(b) {
    var u = b instanceof Uint8Array ? b : new Uint8Array(b);
    return u.slice().buffer;   // a fresh ArrayBuffer we can transfer
  }
  function setStatus(t) { var el = document.getElementById('status'); if (el) el.textContent = t || ''; }

  // ---- The tile's own files: fetch, check the label, strip it ----
  function fetchLabelled(path) {
    return fetch(path).then(function (r) {
      if (!r.ok) throw new Error(path + ': ' + r.status);
      return r.arrayBuffer();
    }).then(function (buf) {
      var u = new Uint8Array(buf);
      for (var i = 0; i < LABEL.length; i++) {
        if (u[i] !== LABEL.charCodeAt(i)) throw new Error(path + ': missing label');
      }
      return u.subarray(LABEL.length);
    });
  }
  var filesReady = Promise.all([fetchLabelled(FILES.wasm)].concat(PACKS.map(function (p) { return fetchLabelled(p.path); })));
  // Dango Blocks: the generator (dango-gen.js, loaded before this file)
  var Gen = window.DangoGen;

  // ---- 1. Downloads: only the tile's own files; everything else is refused quietly ----
  function sameOrigin(url) {
    // compare with the page's own URL (location.origin is "null" in a sandboxed frame)
    try { return new URL(url, location.href).origin === new URL(location.href).origin; } catch (e) { return false; }
  }
  function tileHttp(url) {
    if (sameOrigin(url)) return null;               // let the game fetch its own files
    var skin = together.skin(url);                  // building together: one of the tile's own Builders (BT12)
    if (skin) return skin;
    return Promise.resolve({ status: 0 });          // skins, updates etc.: refused without touching the network
  }

  // ---- 2. Connections: WebSocket-shaped objects, offline or relayed by the host ----
  var CONNECTING = 0, OPEN = 1, CLOSING = 2, CLOSED = 3;
  var sockets = {};
  var nextId = 1;

  function FakeSocket() {
    this.CONNECTING = CONNECTING; this.OPEN = OPEN; this.CLOSING = CLOSING; this.CLOSED = CLOSED;
    this.readyState = CONNECTING;
    this.binaryType = 'arraybuffer';
    this.onopen = this.onclose = this.onmessage = this.onerror = null;
  }
  FakeSocket.prototype._fail = function () {
    this.readyState = CLOSED;
    if (this.onerror) this.onerror({});
    if (this.onclose) this.onclose({});
  };

  function openOffline() {
    var s = new FakeSocket();
    s.send = function () { throw new Error('offline'); };
    s.close = function () { s.readyState = CLOSED; };
    setTimeout(function () { s._fail(); }, 0);
    return s;
  }

  function openViaHost(url) {
    var s = new FakeSocket();
    var id = nextId++;
    sockets[id] = s;
    s.send = function (data) {
      if (s.readyState !== OPEN) throw new Error('not open');
      var buf = copyBytes(data);
      post('net-send', { id: id, bytes: buf });
    };
    s.close = function () {
      if (s.readyState === CLOSED) return;
      s.readyState = CLOSED;
      delete sockets[id];
      post('net-close', { id: id });
    };
    post('net-open', { id: id, url: url });
    return s;
  }

  var tileNet = {
    open: function (url) {
      // building together (section 6): the game connects to this page's own server
      if (together.isLocal(url)) return together.open();
      return (welcome && welcome.server) ? openViaHost(url) : openOffline();
    }
  };

  // ---- 3. Worlds as plain bytes ----
  function safeWorldPath(name) {
    var safe = String(name || 'world.cw').replace(/[^A-Za-z0-9 _.-]/g, '_');
    if (!/\.(cw|dat|lvl|fcm|mine|mclevel)$/i.test(safe)) safe += '.cw';
    return 'maps/' + safe;
  }
  function withCString(str, fn) {
    var len = str.length * 4 + 1, ptr = _malloc(len);
    stringToUTF8(str, ptr, len);
    try { return fn(ptr); } finally { _free(ptr); }
  }
  // The poster (round 7, stage 3): the page asks the game for one (Tile_RequestPoster); the game's next frame draws
  // the 3D view without the held block and calls tileWorlds.poster() before drawing the menus over it (the patch,
  // Game.c), so the copy is the view, not the save screen. The copy is made at that moment (a WebGL canvas keeps its
  // picture only until the frame ends), shrunk to at most POSTER_MAX a side, and made a JPEG.
  var POSTER_MAX = 1200, POSTER_QUALITY = 0.85, POSTER_BYTES = 900000, POSTER_WAIT_MS = 2000;
  var posterWaiters = [];
  function toJpeg(c, q) {
    return new Promise(function (resolve) { c.toBlob(resolve, 'image/jpeg', q); }).then(function (blob) {
      return blob ? blob.arrayBuffer() : null;
    });
  }
  function takePoster() {
    var waiters = posterWaiters; posterWaiters = [];
    if (!waiters.length) return;
    var done = function (p) { waiters.forEach(function (w) { w(p); }); };
    try {
      var src = Module.canvas, s = Math.min(1, POSTER_MAX / Math.max(src.width, src.height));
      var w = Math.max(1, Math.round(src.width * s)), h = Math.max(1, Math.round(src.height * s));
      var c = document.createElement('canvas'); c.width = w; c.height = h;
      var g = c.getContext('2d');
      g.imageSmoothingQuality = 'high';
      g.drawImage(src, 0, 0, w, h);
      toJpeg(c, POSTER_QUALITY).then(function (b) {
        return b && b.byteLength > POSTER_BYTES ? toJpeg(c, 0.6) : b;
      }).then(function (b) {
        done(b && b.byteLength <= POSTER_BYTES ? { bytes: b, type: 'image/jpeg', width: w, height: h } : null);
      }, function () { done(null); });
    } catch (e) { console.warn('poster: ' + e); done(null); }
  }
  function askPoster() {
    return new Promise(function (resolve) {
      var settled = false;
      var finish = function (p) { if (!settled) { settled = true; resolve(p); } };
      posterWaiters.push(finish);
      setTimeout(function () { finish(null); }, POSTER_WAIT_MS);
      try { _Tile_RequestPoster(); } catch (e) { finish(null); }
    });
  }
  function worldSize() {
    try { return { x: _Tile_WorldSizeX(), y: _Tile_WorldSizeY(), z: _Tile_WorldSizeZ() }; } catch (e) { return null; }
  }
  var tileWorlds = {
    saved: function (name, bytes) {
      try { _Tile_ClearChanged(); } catch (e) { }       // saved: no unsaved changes now (round 9)
      if (!welcome || !welcome.worlds) return;
      var buf = copyBytes(bytes), size = worldSize();   // the world just saved is the one in the game now
      var gateways = gatewaysNow();
      askPoster().then(function (poster) {
        var m = { name: name, bytes: buf, size: size, gateways: gateways };
        var u = together.worldUri();   // stage 3: whose world it is (in a session, the session's)
        if (u) m.uri = u;
        if (poster) m.poster = poster;
        if (currentPack) m.pack = currentPack;
        // the recipe: in a session the session's (the starter's, MT4), alone the world this page rolled
        var r = together.active() ? together.recipe() : roll.recipe;
        if (r) m.recipe = r;
        if (roll.home && !together.active()) m.home = true;   // Dango Blocks: the pet's home (DG18)
        post('world-saved', m);
      });
    },
    poster: takePoster,
    load: function (name, bytes, pack, uri, arrive, own, more) {
      if (!running) { pendingWorld = { name: name, bytes: bytes, pack: pack, uri: uri, arrive: arrive, own: own, more: more }; return; }
      if (together.active()) return;   // in a session the session's world stays: only the owner's gateway trip changes it (BT25)
      worldOwn = own === true;
      together.worldOpened(name);
      if (packById(pack) && pack !== currentPack) setPack(packById(pack));
      // a host's world wins over the start or "New world" (CC10); it has no recipe from the tile
      try { _Tile_RollClose(); } catch (e) { }
      roll.recipe = null; roll.hostLoading = true; roll.before = null;
      pet.world(more && more.home === true, more && more.picture);
      if (roll.home) { homeStart(name, bytes, pack); _Tile_RollStart(); }
      var path = safeWorldPath(name);
      window.CCFS.writeFile(path, new Uint8Array(bytes));
      worldUri = typeof uri === 'string' ? uri : null;
      setArrival(arrive, true);
      withCString(path, function (p) { _Tile_LoadWorld(p); });
      roll.hostLoading = false;
    }
  };

  // ---- Gateways (round 9) ----
  var lastGateways = [], quietGateways = false, arrivalNotes = false, noHostNoted = false;
  function cleanBox(box) {
    if (!box || !box.min || !box.max) return null;
    var out = { min: [], max: [] };
    for (var i = 0; i < 3; i++) {
      var a = Math.floor(Number(box.min[i])), b = Math.floor(Number(box.max[i]));
      if (!isFinite(a) || !isFinite(b) || Math.abs(a) > 65535 || Math.abs(b) > 65535) return null;
      out.min.push(Math.min(a, b)); out.max.push(Math.max(a, b));
    }
    return out;
  }
  // tell the game which gateway the player arrives through (applied once the world is in place); notes: whether a
  // failed arrival shows "The gateway was closed..." (a trip) or nothing (a step-out)
  function setArrival(arrive, notes) {
    var box = arrive && cleanBox(arrive.box);
    if (!box) return false;
    var axis = arrive.axis === 'ns' ? 1 : arrive.axis === 'we' ? 2 : 0;
    arrivalNotes = !!notes;
    try { _Tile_SetArrival(box.min[0], box.min[1], box.min[2], box.max[0], box.max[1], box.max[2], axis); return true; }
    catch (e) { return false; }
  }
  // a note is one chat line in yellow (owner, Dec 8: white vanished over Winter's snow), as ClassiCube's own system
  // lines; any colour codes in the text ("&" and a letter or digit) are taken out so a host can't change it
  function note(text) {
    text = String(text || '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/&(?=[0-9A-Za-z])/g, '').slice(0, NOTE_MAX);
    if (!text) return;
    try { withCString(NOTE_COLOUR + text, function (p) { _Tile_Note(p); }); } catch (e) { }
  }
  function gatewaysNow() {
    quietGateways = true;
    try { _Tile_ReportGateways(); } catch (e) { }
    quietGateways = false;
    return lastGateways;
  }
  function compass(yaw) {
    yaw = ((yaw % 360) + 360) % 360;
    return yaw >= 45 && yaw < 135 ? 'east' : yaw >= 135 && yaw < 225 ? 'south' : yaw >= 225 && yaw < 315 ? 'west' : 'north';
  }
  var tilePortals = {
    found: function (list) {
      lastGateways = list;
      if (!quietGateways && welcome && !together.active()) post('gateways', { list: list });
      if (!quietGateways) together.opened();   // a gateway trip's world has opened: arrive at its gateway
    },
    entered: function (g) {
      // building together: in a session only the owner's walk counts, and takes everyone (BT10)
      if (together.active()) { together.gateway(g); return; }
      if (welcome && welcome.host === 'raku') {
        var m = { box: g.box, axis: g.axis, at: g.at, facing: compass(g.yaw), yaw: Math.round(g.yaw), changed: g.changed };
        if (worldUri) m.uri = worldUri;
        post('gateway-entered', m);
      } else if (!noHostNoted) {
        noHostNoted = true;
        note(NOTE_NO_HOST);
      }
    },
    arrived: function (placed) {
      if (!placed && arrivalNotes) note(NOTE_CLOSED);
      arrivalNotes = false;
      if (welcome) post('arrived', { placed: placed });
    }
  };

  // ---- Packs (round 8) ----
  // The game tells the page when the player picks a pack (Tile_Web.c, CC_TILE_PACKS); the page tells the host, which
  // may remember it. The page can also switch the pack itself (a world that names its pack).
  var currentFile = PACKS[0].file;   // the pack in use by its file (also a player's own)
  function setPackFile(file) {
    if (!file || file === currentFile) return;
    var p = packByFile(file);
    currentPack = p ? p.id : null; currentFile = file;
    withCString(file, function (c) { _Tile_SetPack(c); });
  }
  function setPack(p) { setPackFile(p.file); }
  function packChosen(file) {
    var p = packByFile(file);
    currentPack = p ? p.id : null; currentFile = String(file || '');
    if (welcome) post('pack-chosen', { pack: currentPack });
  }
  // options.txt holds one "key=value" per line; the game reads it as it starts
  function setOptionText(text, key, value) {
    var lines = text.split('\n').filter(function (l) { return l.indexOf(key + '=') !== 0; });
    if (lines.length && lines[lines.length - 1] === '') lines.pop();
    lines.push(key + '=' + value);
    return lines.join('\n') + '\n';
  }
  function getOptionText(text, key) {
    var lines = text.split('\n');
    for (var i = 0; i < lines.length; i++) if (lines[i].indexOf(key + '=') === 0) return lines[i].slice(key.length + 1).replace(/\r$/, '');
    return null;
  }

  // ---- 4. Play in Raku ----
  function inRaku() {
    if (welcome && welcome.host === 'raku') return true;
    return RAKU_TILE_HOSTS.test(location.hostname);
  }
  var tileRaku = {
    state: function () { return inRaku() || !RAKU_LINK ? 0 : 1; },   // 0: say nothing, 1: offer Raku
    open: function () {
      // no 'noopener' in the features: with it the browser answers null even when the tab opened
      var w = null;
      try { w = window.open(RAKU_LINK, '_blank'); } catch (e) { w = null; }
      if (!w) return false;   // refused (tile hosts without allow-popups, or a pop-up blocker)
      try { w.opener = null; } catch (e) { }
      return true;
    }
  };

  // ---- 5. Music and sounds ----
  // The game decides what plays and when (Tile_Web.c); this only plays it. Browsers allow sound only after the
  // player's first click or key in the tile, so nothing happens before that ("unlocked").
  var unlocked = false, actx = null, volGain = null, volume = 0.6, gamePaused = false;
  var piece = null, pieceToken = 0;   // { kind, index, state: loading|playing|paused|done, buffer, source, fade, startedAt, offset }
  var soundsPack = null;

  function pausedNow() { return gamePaused || document.hidden; }
  function startPiece(p, offset, fadeIn) {
    var t = actx.currentTime;
    var src = actx.createBufferSource();
    src.buffer = p.buffer;
    p.fade = actx.createGain();
    p.fade.gain.setValueAtTime(0, t);
    p.fade.gain.linearRampToValueAtTime(1, t + fadeIn);
    src.connect(p.fade); p.fade.connect(volGain);
    src.onended = function () { if (piece === p && p.source === src && p.state === 'playing') p.state = 'done'; };
    src.start(t, offset);
    p.source = src; p.startedAt = t - offset; p.state = 'playing';
  }
  function fadeOutPiece(p, keepPlace) {
    var t = actx.currentTime;
    p.fade.gain.cancelScheduledValues(t);
    p.fade.gain.setValueAtTime(p.fade.gain.value, t);
    p.fade.gain.linearRampToValueAtTime(0, t + FADE_S);
    try { p.source.stop(t + FADE_S); } catch (e) { }
    p.offset = keepPlace ? Math.min(p.buffer.duration, t + FADE_S - p.startedAt) : 0;
    p.state = keepPlace ? 'paused' : 'done';
  }
  function applyPause() {
    var p = piece;
    if (!p || !actx) return;
    if (pausedNow() && p.state === 'playing') fadeOutPiece(p, true);
    else if (!pausedNow() && p.state === 'paused') {
      if (p.offset >= p.buffer.duration - 0.5) p.state = 'done';
      else startPiece(p, p.offset, p.offset > 0 ? FADE_S : 0.05);
    }
  }
  var tileMusic = {
    unlocked: function () { return unlocked; },
    count: function (kind) { return (MUSIC[kind] || []).length; },
    play: function (kind, index) {
      if (!unlocked || !MUSIC[kind] || !MUSIC[kind][index]) return;
      if (piece && piece.state === 'playing') fadeOutPiece(piece, false);
      var p = { kind: kind, index: index, state: 'loading', offset: 0 }, token = ++pieceToken;
      piece = p;
      fetchLabelled(MUSIC[kind][index]).then(function (bytes) {
        return actx.decodeAudioData(bytes.slice().buffer);
      }).then(function (buffer) {
        if (token !== pieceToken || p.state !== 'loading') return;
        p.buffer = buffer;
        if (pausedNow()) p.state = 'paused';     // starts from the beginning when play resumes
        else startPiece(p, 0, 0.05);
      }).catch(function (e) {
        console.warn('music: ' + e);            // e.g. a browser that can't play Ogg: no music, the game carries on
        if (token === pieceToken) p.state = 'done';
      });
    },
    playing: function () { return !!piece && piece.state !== 'done'; },
    stop: function () {
      if (!piece) return;
      if (piece.state === 'playing') fadeOutPiece(piece, false); else piece.state = 'done';
    },
    paused: function (p) { gamePaused = !!p; applyPause(); },
    volume: function (v) {
      volume = Math.max(0, Math.min(100, v | 0)) / 100;
      if (volGain) volGain.gain.setTargetAtTime(volume, actx.currentTime, 0.05);
    },
    // for the checks: where things stand
    state: function () {
      var p = piece;
      return { unlocked: unlocked, volume: volume, paused: pausedNow(),
        piece: p ? { kind: p.kind, index: p.index, state: p.state,
          position: p.state === 'playing' ? actx.currentTime - p.startedAt : p.offset,
          fade: p.fade ? p.fade.gain.value : 0, duration: p.buffer ? p.buffer.duration : 0 } : null };
    }
  };
  document.addEventListener('visibilitychange', applyPause);

  // The sounds file: "TBLOCKS1", a 4-byte length, a JSON index { name: [offset, length] }, then the WAV files.
  function loadSounds() {
    if (!soundsPack) {
      soundsPack = fetchLabelled(SOUNDS_FILE).then(function (u) {
        var n = u[0] | (u[1] << 8) | (u[2] << 16) | (u[3] << 24);
        var index = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + n)));
        return { index: index, data: u.subarray(4 + n) };
      }).catch(function (e) { console.warn('sounds: ' + e); return null; });
    }
    return soundsPack;
  }
  function soundBytes(pack, name) {
    var at = pack && pack.index[name];
    return at ? pack.data.slice(at[0], at[0] + at[1]).buffer : null;
  }
  // Asked by the game the first time a sound is wanted (interop_web.js). Before the first click nothing can be
  // heard anyway, so nothing is fetched: the first click readies every sound (unlock, below).
  function tileSounds(name, done) {
    if (!unlocked) return;
    loadSounds().then(function (pack) { done(soundBytes(pack, name)); });
  }

  function unlock() {
    if (unlocked) return;
    try {
      actx = new (window.AudioContext || window.webkitAudioContext)();
      volGain = actx.createGain();
      volGain.gain.value = volume;
      volGain.connect(actx.destination);
      if (actx.resume) actx.resume();
    } catch (e) { console.warn('music: ' + e); return; }
    unlocked = true;
    // the game's own sound player was made before the click: wake it, and have every sound ready for its first use
    var A = window.AUDIO;
    if (A && A.context && A.context.resume) { try { A.context.resume(); } catch (e) { } }
    loadSounds().then(function (pack) {
      var A = window.AUDIO;
      if (!pack || !A || !A.context) return;
      Object.keys(pack.index).forEach(function (name) {
        if (A.buffers[name]) return;
        A.seen[name] = true;
        A.context.decodeAudioData(soundBytes(pack, name), function (b) { A.buffers[name] = b; }, function () { });
      });
    });
  }
  window.addEventListener('pointerdown', unlock, true);
  window.addEventListener('keydown', unlock, true);
  window.addEventListener('touchend', unlock, true);

  // @@ together.js @@ (build/together.js is stitched in here by build/stitch_pages.py)

  // ---- 7. Rolled worlds, homes and the pet (Dango Blocks) ----
  // The game (CC_TILE_ROLL) shows the view from above, the start ("Walk in" / "New world...") and the "New world"
  // screen; this rolls the worlds (dango-gen.js) and gives those screens their words, as Mandala Blocks' page does:
  //   text(i)   the words on choice i's button ("Land: Meadow"); 10 "Seed: 64"; 11 the world in a line (the start's
  //             chip); 12 the seed alone
  //   cycle(i, dir), roll(), seed(text), walkIn(), back(), enter(), opened()   what the buttons do; enter: "New world"
  //             opened (the game has kept the world the player was in); opened: any world opened in the game
  //   busy(), version()   a roll in progress (Roll says "Rolling..."); a number that changes when the words do
  // Dango's own: a home (the pet's, rolled here, or a saved one the host hands over) starts from above too; the pack
  // follows the colour picked; Back puts the pack and the framed picture back as well.
  var SEED_MAX = 2147483647;      // the typed box takes up to this (the game's whole-number box); Roll stays below it
  var roll = {
    recipe: null,                 // the recipe of the world the player is in, if the tile rolled it (S3-6)
    choices: null, seed: 0,       // what the "New world" screen shows now
    shown: null,                  // the roll shown behind the screens
    home: null,                   // the player is in (or looking down on) the pet's home: { name, bytes, pack }
    atHome: false,                // the start screen shows that home (not a roll)
    before: null,                 // "New world" opened: the world the player was in, for Back
    busy: false, ver: 1, own: 0, startPending: false, hostLoading: false,
    afterSession: null,           // { recipe } while the world a session leaves behind is opening (MT4)
    lastMs: 0, times: []
  };
  function choiceDefs() { return Gen.CHOICES.choices; }
  function recipeNow() { return Gen.normalise({ seed: roll.seed, choices: roll.choices }); }
  function useRecipe(r) {
    r = Gen.normalise(r);
    roll.choices = { land: r.choices.land, colour: r.choices.colour };
    roll.seed = r.seed;
  }
  function packFor(r) { return 'dango-' + r.choices.colour; }
  function showPack(id) { var p = packById(id); if (p && id !== currentPack) setPack(p); }
  // a file name the game keeps (and offers in Save level): the recipe in plain words, "Meadow - Ink - seed 64.cw"
  function worldName(r) { return Gen.title(r).replace(/ · /g, ' - ') + '.cw'; }
  function rollNow(r, house) {
    var t0 = performance.now();
    var got = Gen.roll(r, house);
    roll.lastMs = Math.round(performance.now() - t0);
    roll.times.push(roll.lastMs);
    if (roll.times.length > 20) roll.times.shift();
    return got;
  }
  // open a world's bytes behind the screens, the view from above kept
  function openBehind(name, bytes) {
    var path = safeWorldPath(name);
    window.CCFS.writeFile(path, new Uint8Array(bytes));
    roll.own++;
    try { withCString(path, function (p) { _Tile_RollShow(p); }); } finally { roll.own--; }
  }
  // (a moment later, so "Rolling..." shows first)
  function later(what) {
    roll.busy = true; roll.ver++;
    setTimeout(function () {
      try { what(); } catch (e) { console.warn('roll: ' + e); }
      roll.busy = false; roll.ver++;
    }, 30);
  }
  function showRoll() {
    later(function () {
      var got = rollNow(recipeNow());      // the tea room stands in it, also for someone with a pet (DG51)
      roll.shown = got; roll.atHome = false;
      showPack(packFor(got.recipe));
      pet.picture(null);
      openBehind(worldName(got.recipe), got.cw);
    });
  }
  function showHome() {
    later(function () {
      roll.atHome = true; showPack(roll.home.pack);
      pet.picture(roll.home.picture);
      openBehind(roll.home.name, roll.home.bytes);
    });
  }
  function homeStart(name, bytes, pack) { roll.home = { name: name, bytes: bytes, pack: pack, picture: pet.own }; roll.atHome = true; }
  function homeName() { return pet.name ? 'Home of ' + pet.name : 'Home'; }
  function homeRecipe() { return Gen.normalise({ seed: Gen.seedFromHatchDate(pet.hatchedAt), choices: { land: 'meadow', colour: pet.colour } }); }
  function rollHome() { return rollNow(homeRecipe(), { kind: 'room', slots: pet.slots }); }
  function randomSeed() {
    var u = new Uint32Array(1);
    try { crypto.getRandomValues(u); } catch (e) { u[0] = Math.floor(Math.random() * 4294967296); }
    return u[0] % SEED_MAX;
  }
  var tileRoll = {
    count: function () { return choiceDefs().length; },
    text: function (i) {
      if (i === 11) return roll.atHome && roll.home ? roll.home.name.replace(/\.cw$/i, '') : roll.shown ? Gen.title(roll.shown.recipe) : '';
      if (!roll.choices) return '';
      if (i === 10) return 'Seed: ' + roll.seed;
      if (i === 12) return String(roll.seed);
      var c = choiceDefs()[i];
      if (!c) return '';
      var v = roll.choices[c.id], label = String(v);
      for (var k = 0; k < c.options.length; k++) if (c.options[k].id === v) label = c.options[k].label;
      return c.label + ': ' + label;
    },
    cycle: function (i, dir) {
      var c = choiceDefs()[i];
      if (!c || roll.busy) return;
      var opts = c.options, at = 0;
      for (var k = 0; k < opts.length; k++) if (opts[k].id === roll.choices[c.id]) at = k;
      roll.choices[c.id] = opts[(at + (dir < 0 ? opts.length - 1 : 1)) % opts.length].id;
      showRoll();
    },
    roll: function () { if (roll.busy) return; roll.seed = randomSeed(); showRoll(); },
    seed: function (text) {
      var digits = String(text || '').replace(/[^0-9]/g, '');
      if (!digits || roll.busy) return;
      var n = Number(digits);
      if (!(n >= 0 && n <= SEED_MAX)) return;
      roll.seed = n; showRoll();
    },
    // building together (MT3): New world rests in a session; the game greys its button from this, the page refuses anyway
    blocked: function () { return together.active() ? 1 : 0; },
    enter: function () {
      if (together.active()) return;
      roll.before = { recipe: roll.recipe, uri: worldUri, home: roll.home, atHome: roll.atHome, shown: roll.shown, file: currentFile, picture: pet.showing };
      // it starts on the world's own recipe; a saved home has none here: the pet's colour, then (DG25)
      useRecipe(roll.recipe || (pet.has() ? homeRecipe() : START_RECIPE));
      showRoll();
    },
    walkIn: function () {
      if (together.active() || roll.busy) return;
      try {
        if (roll.atHome) { roll.before = null; _Tile_RollHere(); }      // where its file says: the arrival, or where they last stood
        else {
          var w = roll.shown;
          if (!w) return;
          roll.recipe = w.recipe; roll.before = null; roll.home = null; worldUri = null; worldOwn = false;
          _Tile_RollPlace(w.spawn.x + 0.5, w.spawn.y, w.spawn.z + 0.5, w.spawn.yaw * 360 / 256, w.spawn.pitch * 360 / 256);
        }
      } catch (e) { console.warn(e); }
      roll.ver++;
    },
    back: function () {
      var b = roll.before, res = 1;
      roll.before = null;
      if (b) { roll.recipe = b.recipe; worldUri = b.uri; roll.home = b.home; roll.atHome = b.atHome; roll.shown = b.shown; }
      roll.own++;
      try { res = _Tile_RollBack(); } finally { roll.own--; }
      if (b && res === 0) { setPackFile(b.file); pet.picture(b.picture); }
      // opened from the start: back to the start, showing the world it showed
      if (res === 2) {
        if (roll.atHome && roll.home) showHome();
        else { useRecipe((b && b.recipe) || START_RECIPE); showRoll(); }
      }
      roll.ver++;
    },
    opened: function () {
      pet.hang();                                                     // is there a wall for the framed picture?
      // back alone after a session (BT24): the world kept is the session's, with the session's recipe (MT4)
      if (roll.afterSession) { roll.recipe = roll.afterSession.recipe; roll.afterSession = null; return; }
      // a world the page didn't open itself (Load level, Generate new level, an uploaded file): no recipe
      if (roll.startPending) { roll.startPending = false; return; }
      if (roll.own || roll.hostLoading) return;
      roll.recipe = null; roll.home = null; roll.atHome = false;
      pet.picture(null);
    },
    busy: function () { return roll.busy; },
    version: function () { return roll.ver; },
    // for the checks: where things stand
    state: function () {
      return { recipe: roll.recipe, choices: roll.choices, seed: roll.seed, busy: roll.busy, home: roll.home ? roll.home.name : null, atHome: roll.atHome,
        shown: roll.shown ? roll.shown.recipe : null, pack: currentPack, lastMs: roll.lastMs, times: roll.times.slice(), picture: pet.showing ? 'room' : 'dango' };
    }
  };

  // The house's walls, floors and furniture, for the block list in every world (Tile_Web.c, Tile_AddPageBlocks): id, draw,
  // sprite?, six faces (top, bottom, west, east, north, south), box, light, sound, collide + lets light through + nudge.
  // Left out of the list: the game's own Dandelion, Rose and two mushrooms (DG66: ours stay as planted), and all but one of
  // each piece that comes in four directions (the game picks the one that suits the way you face).
  var tileBlocks = {
    list: Gen.HOUSE_BLOCKS.map(function (d) {
      var sprite = d.draw === 5;
      return { name: d.name, data: [d.id, d.draw, sprite ? 1 : 0].concat(d.faces, d.box, [d.light, d.sound, d.collide | (d.shades ? 16 : 0) | (d.nudge << 5)]) };
    }),
    unlisted: [37, 38, 39, 40].concat(Gen.HOUSE_BLOCKS.filter(function (d) { return /-[SWE]$/.test(d.name); }).map(function (d) { return d.id; }))
  };

  // The pet and the framed picture (Tile_Pet.c draws them; nothing here is saved into the world)
  var ATLAS = 128, FRAME = 256;
  var HEART = ['.##...##.', '####.####', '#########', '#########', '.#######.', '..#####..', '...###...', '....#....'];
  // our own picture, three happy dango on a stick (claude/dango-pack-tools/tea_art.py): 64 x 48, a letter a pixel
  var DANGO_ART = {
    colours: ['#fdf3e2', '#f9bdd0', '#fff6cf', '#dd8aa2', '#dccdb8', '#83b974', '#f9a9bf', '#fffaf0', '#a9dc93', '#ffd3de', '#ffffff', '#d3f0c4', '#5a4458', '#d9a878', '#f48fa8', '#a0506f', '#b5dda4', '#cfeac0'],
    rows: [
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaabaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabcbaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaabcbaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaabaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabaaaaaaaaaaa',
      'aaaaaabaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabcbaaaaaaaaaa',
      'aaaaabcbaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabaaaaaaaaaaa',
      'aaaaaabaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabcbaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabaaaaa',
      'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
      'aaaaaaaaaaaaadddddaaaaaaaaaaaeeeeeaaaaaaaaaaafffffaaaaaaaaaaaaaa',
      'aaaabaaaaaaddgggggddaaaaaaaeehhhhheeaaaaaaaffiiiiiffaaaaaaaaaaaa',
      'aaabcbaaaddgggggggggddaaaeehhhhhhhhheeaaaffiiiiiiiiiffaaaaaaaaaa',
      'aaaabaaaddgggggggggggddaeehhhhhhhhhhheeaffiiiiiiiiiiiffaaaaaaaaa',
      'aaaaaaaadgjjjgggggggggdaehkkkhhhhhhhhheafillliiiiiiiiifaaaaaaaaa',
      'aaaaaaadggjjjggggggggggehhkkkhhhhhhhhhhfiillliiiiiiiiiifaaaaaaaa',
      'aaaaaaadgggggggggggggggehhhhhhhhhhhhhhhfiiiiiiiiiiiiiiifaaaaaaaa',
      'aaaaaadgggggggggggggggehhhhhhhhhhhhhhhfiiiiiiiiiiiiiiiiifaaaaaaa',
      'aaaaaadggggmgggggggmggehhhhmhhhhhhhmhhfiiiimiiiiiiimiiiifaaaaaaa',
      'aaannndggggmgggggggmggehhhhmhhhhhhhmhhfiiiimiiiiiiimiiiifnnnnaaa',
      'aaannndgggggggggggggggehhhhhhhhhhhhhhhfiiiiiiiiiiiiiiiiifnnnnaaa',
      'aaaaaadgooogggpppgggooehooohhhppphhhoofioooiiipppiiioooifaaaaaaa',
      'aaaaaaddggggggggggggggeehhhhhhhhhhhhhhffiiiiiiiiiiiiiiiffaaaaaaa',
      'aaaaaaadgggggggggggggggehhhhhhhhhhhhhhhfiiiiiiiiiiiiiiifaaaaaaaa',
      'aaaaaaaddgggggggggggggdeehhhhhhhhhhhhheffiiiiiiiiiiiiiffaaaaaaaa',
      'aaaaaaaaddgggggggggggddaeehhhhhhhhhhheeaffiiiiiiiiiiiffaaaaaaaaa',
      'aaaaaaaadddgggggggggdddaeeehhhhhhhhheeeafffiiiiiiiiifffaaaaaaaaa',
      'aaaaaaaaaddddgggggddddaaaeeeehhhhheeeeaaaffffiiiiiffffaaaaaaaaaa',
      'qqqqqqqqqqqdddddddddqqqqqqqeeeeeeeeeqqqqqqqfffffffffqqqqqqqqqqqq',
      'rrrrrrrrrrrrrdddddrrrrrrrrrrreeeeerrrrrrrrrrrfffffrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr',
      'rrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrrr'
    ]
  };
  // where the frame hangs in every Dango world: the middle of the house's back wall (the lower row's middle block)
  var WALL_AT = { x: 96, y: 25, z: 92 };
  function newCanvas(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function pictureOf(what) {      // { bytes } or bytes: any image the browser reads; null when it can't, or it is absurd
    var b = what && (what.bytes || what);
    if (!(b instanceof ArrayBuffer || ArrayBuffer.isView(b)) || !b.byteLength || b.byteLength > 4000000) return Promise.resolve(null);
    return createImageBitmap(new Blob([b])).then(function (i) { return i.width && i.height && i.width <= 4096 && i.height <= 4096 ? i : null; }, function () { return null; });
  }
  function dangoArt() {
    var c = newCanvas(64, 48), g = c.getContext('2d');
    DANGO_ART.rows.forEach(function (row, y) { for (var x = 0; x < 64; x++) { g.fillStyle = DANGO_ART.colours[row.charCodeAt(x) - 97]; g.fillRect(x, y, 1, 1); } });
    return c;
  }
  // a picture in its wooden frame, 256 x 256 stretched over 2.14 x 1.64 blocks: cut to 4 by 3 round its middle
  function inFrame(img) {
    var c = newCanvas(FRAME, FRAME), g = c.getContext('2d', { willReadFrequently: true });
    g.fillStyle = '#d9a878'; g.fillRect(0, 0, FRAME, FRAME);
    g.fillStyle = '#c0946d'; g.fillRect(6, 8, FRAME - 12, FRAME - 16);
    var w = img.width, h = img.height, cw = Math.min(w, h * 4 / 3), ch = cw * 3 / 4;
    g.imageSmoothingEnabled = cw > FRAME; g.imageSmoothingQuality = 'high';
    g.drawImage(img, (w - cw) / 2, (h - ch) / 2, cw, ch, 8, 11, FRAME - 16, FRAME - 22);
    return g.getImageData(0, 0, FRAME, FRAME).data;
  }
  // the sheet's twelve frames (three columns; rows: down, left, right, up), cut to the part any of them uses, 24 apart
  function petAtlas(img, sheet) {
    var fw = sheet.frameWidth | 0 || Math.floor(img.width / 3), fh = sheet.frameHeight | 0 || Math.floor(img.height / 4);
    if (fw < 4 || fh < 4 || fw * 3 > img.width || fh * 4 > img.height || fw > 256 || fh > 256) return null;
    var whole = newCanvas(fw * 3, fh * 4), wg = whole.getContext('2d', { willReadFrequently: true });
    wg.drawImage(img, 0, 0);
    var a = wg.getImageData(0, 0, fw * 3, fh * 4).data, l = fw, t = fh, r = -1, b = -1;
    for (var y = 0; y < fh * 4; y++) for (var x = 0; x < fw * 3; x++) if (a[(y * fw * 3 + x) * 4 + 3] > 127) {
      var px = x % fw, py = y % fh; if (px < l) l = px; if (px > r) r = px; if (py < t) t = py; if (py > b) b = py;
    }
    if (r < 0) return null;
    var w = r - l + 1, h = b - t + 1, s = Math.min(1, 24 / w, 24 / h), W = Math.max(1, Math.round(w * s)), H = Math.max(1, Math.round(h * s));
    var c = newCanvas(ATLAS, ATLAS), g = c.getContext('2d', { willReadFrequently: true });
    g.imageSmoothingEnabled = false;
    for (var row = 0; row < 4; row++) for (var col = 0; col < 3; col++) g.drawImage(whole, col * fw + l, row * fh + t, w, h, col * 24, row * 24, W, H);
    HEART.forEach(function (line, y) { for (var x = 0; x < 9; x++) if (line[x] === '#') { g.fillStyle = y < 2 && x > 0 && x < 3 ? '#ffd3de' : '#f2789a'; g.fillRect(80 + x, y, 1, 1); } });
    var out = g.getImageData(0, 0, ATLAS, ATLAS);
    for (y = 0; y < 24; y++) for (x = 0; x < 24; x++) {           // the shadow: soft-edged, written straight in
      var d = Math.hypot(x - 11.5, y - 11.5) / 12, k = d < 0.7 ? 1 : d < 1 ? (1 - d) / 0.3 : 0, o = ((24 + y) * ATLAS + 80 + x) * 4;
      out.data[o] = 44; out.data[o + 1] = 58; out.data[o + 2] = 69; out.data[o + 3] = Math.round(66 * k);
    }
    return { px: out.data, w: W, h: H };
  }
  function withBytes(u, fn) {
    var p = _malloc(u.length);
    try { HEAPU8.set(u, p); fn(p); } finally { _free(p); }
  }
  var pet = {
    name: '', colour: 'dango', hatchedAt: '', slots: [], atlas: null, speed: 200, on: true,
    own: null,          // the picture of the pet's own room, in its frame (null: none published)
    dango: null,        // our own picture, in its frame
    showing: null,      // the room picture the world open now should show (null: the dango)
    alive: false,
    has: function () { return !!pet.atlas; },
    // before the game starts: read what the host handed over (a pet we can't read is no pet)
    ready: function (w) {
      pet.dango = inFrame(dangoArt());
      var p = w && w.pet, sheet = p && p.sheet;
      pet.on = !(w && w.petOn === false);
      return Promise.all([pictureOf(sheet), pictureOf(p && p.picture), pictureOf(w && w.world && w.world.picture)]).then(function (got) {
        try { if (got[0]) pet.atlas = petAtlas(got[0], sheet); } catch (e) { console.warn('pet: ' + e); }
        if (got[1] && pet.atlas) pet.own = inFrame(got[1]);
        if (got[2]) pet.first = inFrame(got[2]);
        if (!pet.atlas) return;
        pet.name = String(p.name || '').replace(/[^A-Za-z0-9 _.-]/g, '').trim().slice(0, 40);
        pet.colour = Gen.normalise({ choices: { colour: String(p.color || p.colour || '') } }).choices.colour;
        pet.hatchedAt = String(p.hatchedAt || '');
        pet.slots = p.room && Array.isArray(p.room.slots) ? p.room.slots : [];
        var ms = Number(sheet.animationSpeed); if (ms >= 50 && ms <= 1000) pet.speed = ms;
      }).catch(function (e) { console.warn('pet: ' + e); });
    },
    // the game is up: hand it the pictures
    give: function () {
      pet.alive = true;
      if (pet.atlas) withBytes(pet.atlas.px, function (p) { _Tile_PetSet(p, pet.atlas.w, pet.atlas.h, pet.speed); });
      _Tile_PetShow(pet.on ? 1 : 0);
      pet.hang();
    },
    // a host's world, or the pet's own home: whose room hangs on its wall (DG23, DG30)
    world: function (home, picture) {
      if (!home) roll.home = null;
      roll.atHome = false;
      if (home) { roll.home = {}; pet.picture(pet.own); return; }
      pet.picture(started && !pet.alive ? pet.first || null : null);
      if (pet.alive && picture) { var mine = pet.token = {}; pictureOf(picture).then(function (i) { if (i && pet.token === mine) pet.picture(inFrame(i), mine); }); }
    },
    picture: function (px, token) { pet.token = token || null; pet.showing = px || null; pet.hang(); },
    // only in a world with our house: its size, and a house wall where the frame goes
    hang: function () {
      if (!pet.alive) return;
      var ok = false;
      try {
        ok = _Tile_WorldSizeX() === Gen.SIZE.x && _Tile_WorldSizeY() === Gen.SIZE.y && _Tile_WorldSizeZ() === Gen.SIZE.z;
        for (var dx = -1; ok && dx <= 1; dx++) { var b = _Tile_TestGetBlock(WALL_AT.x + dx, WALL_AT.y, WALL_AT.z); ok = (b >= 100 && b <= 107) || (b >= 178 && b <= 213); }
      } catch (e) { ok = false; }
      if (!ok) { _Tile_FrameSet(0, 0, 0, 0); return; }
      withBytes(pet.showing || pet.dango, function (p) { _Tile_FrameSet(p, WALL_AT.x, WALL_AT.y, WALL_AT.z); });
    },
    game: { switched: function (on) { pet.on = on; if (welcome) post('pet-switched', { on: on }); }, state: function () { return { has: pet.has(), on: pet.on, name: pet.name, colour: pet.colour }; } }
  };

  // Dango's part in building together (section 6 reads it, as Mandala Blocks', MT1):
  //   recipe()     the recipe of the world this copy has open, sent in `start` when it starts a session (MT4)
  //   entering()   this copy's game is going into a session: the view from above, the start or "New world" close
  //                (View from above can be opened again in the session, for this player alone: MT3)
  //   left(r)      back alone in the world the session leaves behind (BT24): r, the session's recipe, is that world's
  var togetherPage = {
    recipe: function () { return roll.recipe; },
    entering: function () {
      roll.before = null; roll.startPending = false; roll.home = null;
      try { _Tile_RollClose(); } catch (e) { }
    },
    left: function (r) { roll.afterSession = { recipe: r || null }; }
  };

  // ---- Messages from the host ----
  window.addEventListener('message', function (ev) {
    if (!host || ev.source !== host) return;
    var d = ev.data;
    if (!d || d.action !== DOWN || !d.payload || typeof d.payload.kind !== 'string') return;
    var m = d.payload, kind = m.kind;

    if (kind === 'welcome') {
      if (started || welcome) return;            // too late, or already welcomed
      welcome = m;
      together.setBuilder(m.builder);   // the Builder this player picked last (the host remembers it, BT22)
      start();
      return;
    }
    if (!welcome) return;
    var s = sockets[m.id];
    if (kind === 'net-opened' && s) { s.readyState = OPEN; if (s.onopen) s.onopen({}); }
    else if (kind === 'net-data' && s && m.bytes) { if (s.onmessage) s.onmessage({ data: m.bytes }); }
    else if ((kind === 'net-closed' || kind === 'net-error') && s) { delete sockets[m.id]; s._fail(); }
    else if (kind === 'world-load' && m.bytes) { tileWorlds.load(m.name, m.bytes, m.pack, m.uri, m.arrive, m.own, { home: m.home, picture: m.picture }); }
    else if (together.host(kind, m)) { }
    else if (kind === 'note' && typeof m.text === 'string') { note(m.text); }
    else if (kind === 'step-out' && running) { setArrival({ box: m.box, axis: m.axis }, false); }
    else if (kind === 'save-world' && running) {
      var failed = true;
      // in a session the game's world came from this page's server and has no name of its own, so the page writes it
      // (stage 3: the session owner's Save and go before a gateway trip)
      if (together.active()) failed = !together.saveWorld();
      else { try { failed = _Tile_SaveWorld() !== 0; } catch (e) { } }
      if (failed) post('world-save-failed', {});
    }
  });

  // ---- Starting the game ----
  function cleanName(n) {
    n = String(n || '').replace(/[^A-Za-z0-9_.]/g, '').slice(0, 16);
    return n || DEFAULT_NAME;
  }

  function start() {
    if (started) return;
    started = true;
    var name = cleanName(welcome && welcome.username);
    var args = [name];
    var online = !!(welcome && welcome.server && welcome.server.ip);
    if (online) {
      var sv = welcome.server;
      args = [name, String(sv.mppass || ''), String(sv.ip), String(sv.port || 25565)];
    }

    Promise.all([filesReady, pet.ready(welcome)]).then(function (all) {
      var got = all[0], wasm = got[0], packBytes = got.slice(1);
      // the starting world: the host's, else the pet's own home, else the fixed Meadow; all but a host's ordinary world
      // seen from above first (DG59, DG80; singleplayer only)
      var start = null;
      if (!online) {
        var ww = welcome && welcome.world;
        if (ww && ww.bytes) {
          start = { name: ww.name, bytes: ww.bytes, pack: ww.pack, arrive: ww.arrive, above: ww.home === true };
          worldUri = typeof ww.uri === 'string' ? ww.uri : null;
          worldOwn = ww.own === true;
          pet.world(ww.home === true, ww.picture);
          if (roll.home) homeStart(ww.name, ww.bytes, ww.pack);
        } else {
          try {
            var first = pet.has() ? rollHome() : rollNow(Gen.normalise(START_RECIPE));
            useRecipe(first.recipe);
            pet.world(pet.has(), null);
            roll.shown = first; roll.recipe = first.recipe;
            if (roll.home) homeStart(homeName() + '.cw', first.cw, packFor(first.recipe));
            start = { name: roll.home ? homeName() + '.cw' : worldName(first.recipe), bytes: first.cw, pack: packFor(first.recipe), above: true };
          } catch (e) { console.warn('roll: ' + e); }
        }
      }

      window.Module = {
        arguments: args,
        canvas: document.getElementById('canvas'),
        wasmBinary: wasm,
        tilePack: packBytes[0],
        tilePacks: PACKS.map(function (p, i) { return { file: p.file, bytes: packBytes[i] }; }),
        tilePackChosen: packChosen,
        tileHttp: tileHttp,
        tileNet: tileNet,
        tileWorlds: tileWorlds,
        tileRaku: tileRaku,
        tileMusic: tileMusic,
        tilePortals: tilePortals,
        tileRoll: tileRoll,
        tileBlocks: tileBlocks,
        tilePet: pet.game,
        tileTogether: together.ui,
        tileSounds: tileSounds,
        tileBeforeStart: function () {
          // first visit on this origin: the tile's own defaults (a nearer horizon so the ridges fade
          // into haze, no frame counter); a player's own changes later are kept in options.txt
          var opts;
          try { opts = new TextDecoder().decode(window.CCFS.readFile('options.txt')); }
          catch (e) { opts = DEFAULT_OPTIONS; window.CCFS.writeFile('options.txt', new TextEncoder().encode(opts)); }
          // round 9 (version 7): a player from before round 8 has options.txt without a lighting line (the game
          // writes one only when the player picks a mode), so they never got Fancy; give it to them once. A player
          // who picked a mode (either, any case, with or without the gfx- prefix, as the game reads it) keeps it.
          if (!/^\s*(gfx-)?lightingmode\s*=/im.test(opts)) {
            opts = setOptionText(opts, 'gfx-lightingmode', 'Fancy');
            window.CCFS.writeFile('options.txt', new TextEncoder().encode(opts));
          }
          // the pack to start in: the starting world's own, else the host's remembered choice, else the game's own
          // remembered choice (options.txt), else Storybook
          var want = packById(start && start.pack) || packById(welcome && welcome.pack);
          if (want) {
            opts = setOptionText(opts, 'defaulttexpack', want.file);
            window.CCFS.writeFile('options.txt', new TextEncoder().encode(opts));
          }
          var file = getOptionText(opts, 'defaulttexpack');
          currentPack = file ? (packByFile(file) ? packByFile(file).id : null) : PACKS[0].id;
          currentFile = file || PACKS[0].file;
          // does the host keep the worlds it is handed? (if not, the save screen says saves last this visit only)
          _Tile_SetHostKeepsWorlds(welcome && welcome.worlds ? 1 : 0);
          if (!start) return;
          var path = safeWorldPath(start.name);
          together.worldOpened(start.name, start.bytes);
          window.CCFS.writeFile(path, new Uint8Array(start.bytes));
          withCString(path, function (p) { _Tile_SetStartWorld(p); });
          setArrival(start.arrive, true);
          // the start: the view from above with "Walk in" and "New world..." once it has opened
          if (start.above) { roll.startPending = true; _Tile_RollStart(); }
        },
        print: function (t) { console.log(t); },
        printErr: function (t) { console.warn(t); },
        setStatus: setStatus,
        monitorRunDependencies: function () { },
        postRun: [function () {
          pet.give();
          // main loop is up; let the first world settle before loading any world the host sends later
          setTimeout(function () {
            running = true;
            if (pendingWorld) { var w = pendingWorld; pendingWorld = null; tileWorlds.load(w.name, w.bytes, w.pack, w.uri, w.arrive, w.own, w.more); }
          }, 1500);
        }]
      };
      // The game's Download tries the browser's "Save as" picker first; Chrome refuses that picker in a
      // cross-origin frame (every tile is one) and the game then gives up. Hidden when framed, the game
      // makes an ordinary download instead (hosts that allow downloads let it through).
      if (host) { try { window.showSaveFilePicker = undefined; } catch (e) { } }
      var sc = document.createElement('script');
      sc.src = 'ClassiCube.js';
      document.body.appendChild(sc);
    }, function (e) {
      console.error(e);
      setStatus('Could not load the game files.');
    });
  }

  // ---- Responsive: the canvas fills whatever box the tile is given (CC8) ----
  // The game lays out its menus in canvas pixels, scaled by the screen's density, and maps the mouse and
  // touches from the shown size to the canvas size itself. So the canvas gets:
  //   shown size x screen density (sharp on high-density screens, menus in proportion), and
  //   x k, just enough that the game has at least 640 x 360 to lay its menus out in (small boxes: the
  //   picture is drawn larger and shrunk to fit, so nothing overflows).
  var MIN_W = 640, MIN_H = 360, MAX_SIDE = 4096;
  function fitCanvas() {
    var c = document.getElementById('canvas');
    var cw = Math.max(48, c.clientWidth), ch = Math.max(48, c.clientHeight);
    var dpr = window.devicePixelRatio || 1;
    var k = Math.max(1, MIN_W / cw, MIN_H / ch);
    var s = Math.min(dpr * k, MAX_SIDE / cw, MAX_SIDE / ch);
    var w = Math.round(cw * s), h = Math.round(ch * s);
    if (c.width !== w) c.width = w;
    if (c.height !== h) c.height = h;
  }
  window.__tileCanvasScale = function () { var c = document.getElementById('canvas'); return c.width / c.clientWidth; };
  window.resizeGameCanvas = fitCanvas;            // the game calls this when it handles a resize
  fitCanvas();
  window.addEventListener('resize', fitCanvas);   // registered before the game's own resize listener
  try { new ResizeObserver(function () { fitCanvas(); window.dispatchEvent(new Event('resize')); }).observe(document.getElementById('canvas')); } catch (e) { }
  // right-click places blocks in the game, so keep the browser's menu away (no inline handlers: script-src-attr 'none')
  document.getElementById('canvas').addEventListener('contextmenu', function (e) { e.preventDefault(); });
  // Drag to look (right button): keep the drag's moves coming when the pointer leaves the box
  // the left button too, so a drag that turns the view from above and is let go outside the box still
  // ends there (the game hears the release; the view isn't left held)
  document.getElementById('canvas').addEventListener('pointerdown', function (e) {
    if (e.pointerType === 'mouse') { try { e.target.setPointerCapture(e.pointerId); } catch (x) { } }
  });
  // In a framed tile, a press doesn't move the keyboard into the frame (the game cancels the press's default
  // action), so the keys would never reach the game: take the focus ourselves on every press.
  function takeFocus() { try { window.focus(); document.getElementById('canvas').focus({ preventScroll: true }); } catch (e) { } }
  window.addEventListener('pointerdown', takeFocus, true);
  window.addEventListener('touchstart', takeFocus, { capture: true, passive: true });

  // Say hello; start offline if nobody answers in time.
  post('hello', { v: 1, together: 2 });   // together: 2: this page keeps private worlds' gate (private worlds stage 3)
  setTimeout(start, host ? WELCOME_WAIT_MS : 0);
})();
